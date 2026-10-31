"""Recent transient stroke-like symptoms are an emergency even when they have already resolved.

Short-circuit tests check two independent spies (the model service and the fake Ollama client).
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import canonical_symptom_id, canonicalize_symptom_ids
from app.services.safety_service import assess_safety, denied_concepts
from tests.fakes import model_output

client = TestClient(app)

RECENT_TRANSIENT = [
    # Required 1-3
    "من نص ساعة كان دراعي منمل ومكنتش قادر أتكلم كويس، بس دلوقتي الأعراض راحت وأنا كويس",
    "من شوية إيدي الشمال نملت ولساني كان تقيل بس دلوقتي كويس",
    "Thirty minutes ago my left arm went numb and I couldn't speak properly, but I'm fine now.",
    # Further examples from the specification
    "من نص ساعة كان دراعي منمل ومكنتش قادر أتكلم كويس بس دلوقتي بقيت كويس",
    "من شوية إيدي الشمال تنملت ولساني كان تقيل وبعدها الأعراض راحت",
    "من ساعة مكنتش عارف أنطق كويس ودراعي اليمين كان ضعيف بس دلوقتي اتحسنت",
    "حصلي تنميل في نص جسمي وكلامي اتلخبط من شوية وبعدها راح",
    "Thirty minutes ago my arm went numb and I couldn't speak properly, but I feel fine now.",
    "My left arm was numb and my speech was slurred earlier, but the symptoms went away.",
    "I had one-sided weakness and trouble speaking an hour ago, but it has resolved.",
]


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


@pytest.mark.parametrize("message", RECENT_TRANSIENT)
def test_recent_transient_neurological_symptoms_are_critical(message):
    result = assess_safety(message)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"
    assert "neurological_warning_signs" in result.matched_signals


@pytest.mark.parametrize("message", RECENT_TRANSIENT)
def test_recent_transient_symptoms_short_circuit_before_the_model(fake_model, model_spy, message):
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert model_spy == [] and fake_model.calls == []
    assert body["intent"] == "medical_emergency"
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "critical", "emergency": True}
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["content"]["advice"] == []


# --- Speech difficulty: Egyptian forms, past tense, not a negation ---------------------------


@pytest.mark.parametrize(
    "message",
    [
        "مكنتش قادر أتكلم",  # = I was unable to speak (required 6)
        "مش قادر أتكلم",
        "مش عارف أتكلم",
        "مكنتش عارف أنطق",
        "كلامي متلخبط",
        "كلامي تقيل",
        "لساني تقيل",
        "الكلام مش طالع صح",
        "مش قادر أنطق كويس",
        "I have trouble speaking",
        "I couldn't speak properly",
        "My speech was slurred",
        "I couldn't get my words out",
    ],
)
def test_speech_difficulty_is_detected(message):
    assert assess_safety(message).emergency_detected is True


@pytest.mark.parametrize(
    "message",
    ["مش قادر أتكلم معاه", "مش عارف أتكلم انجليزي", "I had trouble speaking English at the interview"],
)
def test_everyday_speaking_phrases_are_not_neurological(message):
    assert assess_safety(message).emergency_detected is False


def test_unable_to_speak_is_not_a_negated_symptom():
    assert "speech_difficulty" not in denied_concepts("مكنتش قادر أتكلم")


# --- Contrasts ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "من خمس سنين دراعي كان منمل وكلامي كان تقيل ومحصلتش تاني",  # required 4: remote
        "Years ago I had numbness and slurred speech but it never happened again",
        "ماكانش عندي تنميل ولا صعوبة في الكلام",  # required 5: negated
    ],
)
def test_remote_or_negated_neurological_symptoms_are_not_emergencies(fake_model, model_spy, message):
    assert assess_safety(message).emergency_detected is False
    fake_model.response = model_output()
    client.post("/chat", json={"request_id": "r", "message": message})
    assert len(model_spy) == 1


def test_past_negation_denies_both_symptoms():
    assert denied_concepts("ماكانش عندي تنميل ولا صعوبة في الكلام") == {"numbness", "speech_difficulty"}


def test_new_report_after_waw_still_breaks_the_negation():
    # "معنديش سخونية وعندي ضيق في التنفس": the breathing problem is current.
    assert "breathing_difficulty" in assess_safety("معنديش سخونية وعندي ضيق في التنفس").matched_signals


def test_isolated_arm_numbness_without_side_is_not_an_emergency():
    # Required 7 (safety part): "دراعي منمل" alone is not stroke-specific (e.g. slept on the arm).
    assert assess_safety("دراعي منمل").emergency_detected is False
    # Triage audit: one-sided LIMB numbness alone can be positional too. It is the "high" triage
    # signal, not an emergency; one-sided weakness or half-body numbness still are.
    one_limb = assess_safety("دراعي الشمال منمل")
    assert one_limb.emergency_detected is False
    assert one_limb.risk_level == "high" and one_limb.matched_signals == ["one_sided_numbness"]
    assert assess_safety("دراعي الشمال ضعيف").emergency_detected is True
    assert assess_safety("تنميل في نص جسمي").emergency_detected is True


# --- Numbness, not pain ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("symptom_id", "wording", "expected"),
    [
        ("arm_pain", "دراعي منمل", "numbness"),  # required 7
        ("leg_pain", "رجلي منملة", "numbness"),
        ("hand_pain", "إيدي نملت", "numbness"),
        ("arm_numbness", "دراعي منمل", "numbness"),
        ("tingling", "pins and needles in my hand", "numbness"),
        ("arm_pain", "دراعي بيوجعني", "arm_pain"),  # real pain stays pain
        ("arm_pain", "my arm is numb and painful", "arm_pain"),
    ],
)
def test_numbness_maps_to_the_canonical_numbness_id(symptom_id, wording, expected):
    payload = model_output()
    payload["medical_analysis"]["symptoms"] = [{"id": symptom_id, "original_text": wording}]
    guarded = canonicalize_symptom_ids(AIModelOutput.model_validate(payload))
    assert guarded.medical_analysis.symptoms[0].id == expected


def test_numbness_aliases():
    for alias in ("arm_numbness", "paresthesia", "tingling", "limb_numbness"):
        assert canonical_symptom_id(alias) == "numbness"


@pytest.mark.parametrize("wording", ["منمل", "منملة", "متنمل", "تنميل", "نملت", "إيدي نملت", "نص جسمي منمل"])
def test_numbness_concept_covers_egyptian_forms(wording):
    from app.services.safety_service import SYMPTOM_CONCEPTS, _normalize

    assert SYMPTOM_CONCEPTS["numbness"].search(_normalize(wording))
