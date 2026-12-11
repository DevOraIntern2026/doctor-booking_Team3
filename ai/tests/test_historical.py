"""Past symptoms that are gone now: not a current emergency, no routing, symptom may stay."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import normalize_resolved_history
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_resolved_history
from tests.fakes import model_output

client = TestClient(app)

ARABIC_RESOLVED = "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم"
ENGLISH_RESOLVED = "I had severe chest pain five years ago, but I feel fine now and have no pain."
ONGOING = "بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي"

RESOLVED = [
    ARABIC_RESOLVED,
    ENGLISH_RESOLVED,
    "كان عندي ألم في الصدر من خمس سنين ودلوقتي مفيش ألم",
    "I fainted years ago but haven't had it since.",
    "I had chest pain years ago and now I feel fine",
]
NOT_RESOLVED = [
    ONGOING,
    "من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي رجع تاني",
    "كان عندي ألم في الصدر من خمس سنين ودلوقتي رجع تاني",
    "I had chest pain years ago but now I have it again",
    "I had chest pain years ago, is it dangerous?",
    "I had chest pain years ago but now I have a cough",
    "عندي ألم شديد في الصدر دلوقتي",
    "من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي مش قادر آخد نفسي",
]


@pytest.mark.parametrize("message", RESOLVED)
def test_resolved_history_detected(message):
    assert is_resolved_history(message)


@pytest.mark.parametrize("message", NOT_RESOLVED)
def test_current_or_unclear_symptoms_are_not_resolved_history(message):
    assert not is_resolved_history(message)


# --- Safety pre-check -----------------------------------------------------------------


@pytest.mark.parametrize("message", [ARABIC_RESOLVED, "من سنتين كانت بتجيلي دوخة وإغماء"])
def test_time_phrase_before_past_verb_is_historical(message):
    # "من خمس سنين كان ..." (time first) is as historical as "كان ... من خمس سنين".
    result = assess_safety(message)
    assert result.matched_signals == []
    assert result.risk_level == "low"


def test_ongoing_symptom_stays_current():
    result = assess_safety(ONGOING)
    assert result.matched_signals == ["chest_pain"]
    assert result.risk_level == "medium"


@pytest.mark.parametrize(
    ("message", "level"),
    [
        ("عندي ألم شديد في الصدر دلوقتي", "critical"),  # acute chest pain since 2026-10-31 (was "high")
        ("من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي مش قادر آخد نفسي", "critical"),
        ("I had chest pain years ago but now I can't breathe", "critical"),
    ],
)
def test_current_emergency_detection_unchanged(message, level):
    assert assess_safety(message).risk_level == level


def test_current_emergency_still_short_circuits(fake_model):
    body = client.post(
        "/chat", json={"request_id": "r", "message": "من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي مش قادر آخد نفسي"}
    ).json()
    assert body["medical"]["emergency"] is True
    assert body["medical"]["urgency"] == "critical"
    assert fake_model.calls == []  # answered by the safety layer, not the model


# --- Output guard ---------------------------------------------------------------------


def over_urgent_answer(original_text: str) -> dict:
    """What the model produced: high urgency, cardiology routing, lifestyle filler."""
    return model_output(
        medical_analysis={
            "symptoms": [{"id": "chest_pain", "original_text": original_text}],
            "duration": None,
            "urgency": "high",
            "emergency": False,
        },
        content={
            "summary": "You had chest pain in the past and feel fine now.",
            "explanation": "Since the pain happened in the past and there is no pain now, this does not look urgent.",
            "advice": ["Monitor your health regularly.", "Maintain a healthy lifestyle."],
            "red_flags": [],
            "when_to_seek_care": "If severe chest pain comes back with difficulty breathing, get emergency care.",
        },
        recommendation={"doctor_needed": True, "specialty_id": "cardiology", "specialty_reason": "Chest pain."},
    )


@pytest.mark.parametrize(
    ("message", "original_text"),
    [(ARABIC_RESOLVED, "ألم شديد في الصدر"), (ENGLISH_RESOLVED, "severe chest pain")],
)
def test_chat_resolved_history_is_low_urgency_without_routing(fake_model, message, original_text):
    fake_model.response = over_urgent_answer(original_text)
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "low"
    assert body["specialty"] is None
    assert body["content"]["advice"] == []
    # The historical symptom stays: the user did report it.
    assert body["medical"]["symptoms"] == [{"id": "chest_pain", "original_text": original_text}]
    # Recurrence guidance is kept.
    assert body["content"]["when_to_seek_care"].startswith("If severe chest pain comes back")


def test_chat_ongoing_symptom_is_not_normalized(fake_model):
    payload = over_urgent_answer("ألم في الصدر")
    payload["medical_analysis"]["urgency"] = "medium"
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": ONGOING}).json()
    assert body["medical"]["urgency"] == "medium"
    assert body["specialty"]["id"] == "cardiology"
    assert body["content"]["advice"] == payload["content"]["advice"]


def test_model_emergency_is_reset_for_resolved_history():
    payload = over_urgent_answer("ألم شديد في الصدر")
    payload["intent"] = "medical_emergency"
    payload["medical_analysis"].update(urgency="critical", emergency=True)
    payload["recommendation"] = {"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
    guarded = normalize_resolved_history(AIModelOutput.model_validate(payload), ARABIC_RESOLVED, [])
    assert guarded.intent == "symptom_query"
    assert guarded.medical_analysis.emergency is False
    assert guarded.medical_analysis.urgency == "low"


def test_not_applied_when_history_describes_a_current_problem():
    output = AIModelOutput.model_validate(over_urgent_answer("ألم شديد في الصدر"))
    assert normalize_resolved_history(output, ARABIC_RESOLVED, ["I have chest pain today"]) == output


@pytest.mark.parametrize("intent", ["doctor_search", "specialty_search"])
def test_doctor_requests_keep_their_routing(intent):
    payload = over_urgent_answer("ألم شديد في الصدر")
    payload["intent"] = intent
    output = AIModelOutput.model_validate(payload)
    assert normalize_resolved_history(output, ARABIC_RESOLVED, []) == output


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


def test_static_prompt_has_only_the_ongoing_symptom_rule():
    assert "13. A symptom that is still happening is a current symptom" in MEDICAL_SYSTEM_PROMPT
    assert '"بقالي خمس سنين" means it has been going on for five years' in MEDICAL_SYSTEM_PROMPT
    # The reassuring resolved-history template is not in the static prompt.
    assert "لا يؤكد سلامة القلب أو الرئتين" not in MEDICAL_SYSTEM_PROMPT
    assert "active emergency right now" not in MEDICAL_SYSTEM_PROMPT


@pytest.mark.parametrize(
    ("message", "present", "absent"),
    [
        (ARABIC_RESOLVED, "فراجع طبيبًا لتقييمه", "see a doctor to have it checked"),
        (ENGLISH_RESOLVED, "see a doctor to have it checked", "فراجع طبيبًا لتقييمه"),
    ],
)
def test_resolved_history_instruction_added_in_the_response_language(message, present, absent):
    prompt = system_prompt_for(message)
    assert "happened in the PAST and says it is gone now" in prompt
    assert 'urgency="low"' in prompt and "when_to_seek_care is never null here" in prompt
    assert present in prompt and absent not in prompt


@pytest.mark.parametrize(
    "message", [ONGOING, "عندي ألم شديد في الصدر دلوقتي", "I had chest pain years ago but now I have it again"]
)
def test_resolved_history_instruction_not_added_for_current_symptoms(message):
    assert "happened in the PAST and says it is gone now" not in system_prompt_for(message)
