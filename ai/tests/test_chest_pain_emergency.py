"""Current chest pain with warning signs is a deterministic emergency: the model is never called.

Every short-circuit test checks two independent spies, not only the returned JSON:
- ``generate_medical_response`` (the model service) is wrapped and must have 0 calls;
- the fake Ollama client must have received 0 chat requests.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.services.safety_service import assess_safety
from tests.fakes import model_output

client = TestClient(app)

MUST_SHORT_CIRCUIT = [
    # Required matrix 1-6
    ("عندي ألم شديد في الصدر دلوقتي ونازل على دراعي الشمال", "ar"),
    ("صدري واجعني جامد والوجع رايح لدراعي", "ar"),
    ("عندي ضغط شديد في الصدر وواصل للفك", "ar"),
    ("عندي ألم في الصدر وضيق نفس دلوقتي", "ar"),
    ("I have severe chest pain right now and it is spreading to my left arm", "en"),
    ("Chest pressure with shortness of breath", "en"),
    # Further examples from the specification
    ("صدري واجعني جامد دلوقتي والوجع رايح لدراعي", "ar"),
    ("عندي ضغط جامد على صدري وواصل للفك", "ar"),
    ("ألم الصدر شديد ومعاه ضيق نفس", "ar"),
    ("حاسس بألم قوي في صدري وعرق بارد", "ar"),
    ("صدري واجعني جامد ونازل على دراعي", "ar"),  # active without "دلوقتي"
    ("I have severe chest pain right now and it is going down my left arm.", "en"),
    ("My chest hurts badly and the pain is spreading to my arm.", "en"),
    ("I have chest pressure with shortness of breath.", "en"),
    ("Severe chest pain radiating to my jaw.", "en"),
    # Egyptian radiation forms and other warning signs
    ("عندي ألم في الصدر بينزل على دراعي", "ar"),
    ("وجع صدري جامد ورايح للكتف", "ar"),
    ("عندي ألم شديد في صدري ممتد للظهر", "ar"),
    ("ألم في صدري طالع للرقبة", "ar"),
    ("عندي ألم في صدري بيروح لدراعي اليمين", "ar"),
    ("عندي ألم جامد في صدري وحاسس إني هيغمى عليا", "ar"),
    ("عندي ألم شديد في الصدر ومعاه ترجيع", "ar"),
    ("I have chest pain and I feel like I'm going to faint", "en"),
    ("Severe chest pain with nausea", "en"),
    ("Chest pain that spreads to my back", "en"),
]

NOT_EMERGENCY = [
    # Required matrix 7-10
    "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي مفيش ألم",
    "معنديش ألم في الصدر",
    "بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي",
    "بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي",
    # Further contrast cases from the specification
    "من خمس سنين كان عندي ألم في الصدر لكن دلوقتي مفيش ألم",
    "كان صدري بيوجعني زمان وراح",
    "I had severe chest pain five years ago but I feel fine now.",
    # Radiation words without current chest pain, negated, or asked about in general
    "عندي ألم في دراعي",
    "My arm hurts and I'm going back to work",
    "I don't have chest pain and it is not spreading to my arm",
    "What does it mean if chest pain spreads to the arm?",
    "كان عندي ألم في الصدر نازل على دراعي من سنتين ودلوقتي مفيش حاجة",
    # Long-standing mild chest pain with nausea is not the warning-sign emergency. (Since 2026-10-31,
    # NEW mild chest pain with nausea is acute chest pain: see test_acute_chest_pain.py.)
    "بقالي شهرين عندي ألم خفيف في الصدر وغثيان",
]


@pytest.fixture
def model_spy(monkeypatch):
    """Counts calls to the model service used by /chat."""
    calls = []
    real = main.generate_medical_response

    def spy(messages, client):
        calls.append(messages)
        return real(messages, client)

    monkeypatch.setattr(main, "generate_medical_response", spy)
    return calls


# --- Deterministic safety layer -------------------------------------------------------


@pytest.mark.parametrize(("message", "_"), MUST_SHORT_CIRCUIT)
def test_current_chest_pain_with_warning_signs_is_critical(message, _):
    result = assess_safety(message)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"
    assert "chest_pain_with_warning_signs" in result.matched_signals


@pytest.mark.parametrize("message", NOT_EMERGENCY)
def test_contrast_cases_are_not_emergencies(message):
    result = assess_safety(message)
    assert result.emergency_detected is False
    assert "chest_pain_with_warning_signs" not in result.matched_signals


@pytest.mark.parametrize(
    ("message", "level"),
    [
        ("بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي", "medium"),
        ("بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي", "medium"),
        ("عندي ألم شديد في الصدر دلوقتي", "critical"),  # acute chest pain since 2026-10-31 (was "high")
        ("معنديش ألم في الصدر", "low"),
        ("من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي مفيش ألم", "low"),
    ],
)
def test_existing_chest_pain_levels_are_unchanged(message, level):
    assert assess_safety(message).risk_level == level


# --- /chat: the model is provably not called ------------------------------------------


@pytest.mark.parametrize(("message", "language"), MUST_SHORT_CIRCUIT)
def test_emergency_short_circuits_before_the_model(fake_model, model_spy, message, language):
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    # Proof that inference never started.
    assert model_spy == []
    assert fake_model.calls == []
    # The fixed emergency response.
    assert body["intent"] == "medical_emergency"
    assert body["language"] == language
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["content"]["advice"] == []


@pytest.mark.parametrize(
    "message",
    [
        "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي مفيش ألم",
        "معنديش ألم في الصدر",
        "بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي",
        "بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي",
        "عندي ألم شديد في صدري لما بضغط عليه من ساعة ما اتخبطت",  # severe with a chest-wall cause
    ],
)
def test_contrast_cases_call_the_model_exactly_once(fake_model, model_spy, message):
    fake_model.response = model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "ملخص.",
            "explanation": "شرح.",
            "advice": [],
            "red_flags": [],
            "when_to_seek_care": None,
        },
    )
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert len(model_spy) == 1
    assert len(fake_model.calls) == 1
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] != "critical"
