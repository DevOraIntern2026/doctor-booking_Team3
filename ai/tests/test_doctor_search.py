"""Plain doctor search and uninformative specialty search: no invented medical context."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import normalize_plain_doctor_search, normalize_uninformative_specialty_search
from tests.fakes import model_output

client = TestClient(app)


def speculative_doctor_search(specialty: str, symptoms: list | None = None) -> dict:
    """What the small model produced for "محتاج دكتور جلدية": routing right, content invented."""
    return model_output(
        intent="doctor_search",
        content={
            "summary": "You are looking for a specialist.",
            "explanation": "This specialist evaluates and treats problems in their field.",
            "advice": ["Avoid scratching burns or eczema patches.", "Keep the area clean."],
            "red_flags": ["Ulcers that do not heal.", "Sudden swelling."],
            "when_to_seek_care": "Go to the emergency department if swelling spreads.",
        },
        medical_analysis={"symptoms": symptoms or [], "duration": "two weeks", "urgency": "high", "emergency": True},
        follow_up={"needed": True, "questions": ["Do you have burns or eczema?"]},
        recommendation={"doctor_needed": True, "specialty_id": specialty, "specialty_reason": "Matches the request."},
    )


@pytest.mark.parametrize(
    ("message", "specialty"),
    [
        ("I need a skin doctor.", "dermatology"),
        ("محتاج دكتور جلدية", "dermatology"),
        ("I need a cardiologist.", "cardiology"),
        ("محتاج دكتور قلب", "cardiology"),
        ("I need a neurologist.", "neurology"),
        ("عايز دكتور عظام", "orthopedics"),
    ],
)
def test_plain_doctor_search_contract(fake_model, message, specialty):
    fake_model.response = speculative_doctor_search(specialty)
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["intent"] == "doctor_search"
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "low", "emergency": False}
    assert body["content"]["advice"] == []
    assert body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}
    # Routing is untouched: the specialty is kept and still recommended.
    assert body["specialty"] == {"id": specialty, "reason": "Matches the request."}
    assert body["recommended_doctors"] == []
    # Summary and explanation are the model's own (prompt-controlled), not replaced in code.
    assert body["content"]["summary"] == "You are looking for a specialist."
    assert body["content"]["explanation"] == "This specialist evaluates and treats problems in their field."


def test_doctor_search_with_symptoms_keeps_medical_content(fake_model):
    message = "I need a dermatologist because I have a painful spreading rash."
    payload = speculative_doctor_search(
        "dermatology", symptoms=[{"id": "rash", "original_text": "painful spreading rash"}]
    )
    payload["medical_analysis"].update(urgency="medium", emergency=False, duration=None)
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["medical"]["symptoms"] == [{"id": "rash", "original_text": "painful spreading rash"}]
    assert body["medical"]["urgency"] == "medium"
    assert body["content"]["advice"] == payload["content"]["advice"]
    assert body["content"]["red_flags"] == payload["content"]["red_flags"]
    assert body["content"]["when_to_seek_care"] == payload["content"]["when_to_seek_care"]
    assert body["follow_up"]["questions"] == payload["follow_up"]["questions"]
    assert body["specialty"]["id"] == "dermatology"


def test_symptom_with_unverified_wording_still_counts_as_symptoms(fake_model):
    # The symptom is kept (only its original_text is nulled), so this is not a plain search.
    payload = speculative_doctor_search("dermatology", symptoms=[{"id": "rash", "original_text": "طفح"}])
    payload["medical_analysis"].update(urgency="medium", emergency=False)
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": "I need a dermatologist for a rash"}).json()
    assert body["medical"]["symptoms"] == [{"id": "rash", "original_text": None}]
    assert body["content"]["red_flags"] != []


@pytest.mark.parametrize(
    "message",
    [
        "I need a dermatologist because I have a painful spreading rash.",
        "I need a doctor for my back pain",
        "I need a cardiologist, my chest feels tight",
        "محتاج دكتور جلدية عشان عندي طفح بيوجعني",
        "محتاج دكتور علشان بطني بتوجعني",
        "عايز دكتور عظام، عندي مشكلة في ركبتي",
    ],
)
def test_message_with_a_reason_is_never_normalized_even_if_model_missed_symptoms(message):
    # Real failure mode: the model can return zero symptoms although the user described one.
    # Then advice and red flags must be kept, not erased.
    output = AIModelOutput.model_validate(speculative_doctor_search("dermatology"))
    assert normalize_plain_doctor_search(output, [message]) == output


@pytest.mark.parametrize(
    "message",
    ["I need a skin doctor.", "Can you recommend a dermatologist?", "محتاج دكتور المخ والأعصاب", "عايز دكتور عظام"],
)
def test_plain_requests_are_normalized(message):
    output = AIModelOutput.model_validate(speculative_doctor_search("dermatology"))
    normalized = normalize_plain_doctor_search(output, [message])
    assert normalized.content.red_flags == []
    assert normalized.medical_analysis.urgency == "low"


@pytest.mark.parametrize("intent", ["symptom_query", "specialty_search", "general_health_question"])
def test_other_intents_are_not_normalized(intent):
    payload = speculative_doctor_search("dermatology")
    payload["intent"] = intent
    output = AIModelOutput.model_validate(payload)
    assert normalize_plain_doctor_search(output, ["I need a skin doctor."]) == output


def test_normalization_never_changes_routing_or_prose():
    output = AIModelOutput.model_validate(speculative_doctor_search("cardiology"))
    normalized = normalize_plain_doctor_search(output, ["I need a cardiologist."])
    assert normalized.recommendation == output.recommendation
    assert normalized.content.summary == output.content.summary
    assert normalized.content.explanation == output.content.explanation
    assert normalized.intent == output.intent
    assert normalized.language == output.language


def test_problem_described_earlier_in_history_is_never_normalized(fake_model):
    # "I have a rash" in an earlier turn, then only "I need a dermatologist": keep the red flags.
    fake_model.response = speculative_doctor_search("dermatology")
    body = client.post(
        "/chat",
        json={
            "request_id": "r",
            "message": "I need a dermatologist.",
            "history": [
                {"role": "user", "content": "I have a painful rash on my arm."},
                {"role": "assistant", "content": "I am sorry to hear that. How long has it been there?"},
            ],
        },
    ).json()
    assert body["content"]["red_flags"] == ["Ulcers that do not heal.", "Sudden swelling."]


def uninformative_specialty_search(specialty: str | None = None) -> dict:
    """What the model produced for "What type of doctor should I see?": generic warnings."""
    payload = speculative_doctor_search(specialty or "general_practice")
    payload["intent"] = "specialty_search"
    payload["medical_analysis"].update(urgency="low", emergency=False)
    payload["follow_up"] = {"needed": True, "questions": ["What symptom are you experiencing?"]}
    if specialty is None:
        payload["recommendation"] = {"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
    return payload


@pytest.mark.parametrize("message", ["What type of doctor should I see?", "أروح لدكتور تخصص إيه؟"])
def test_uninformative_specialty_search_has_no_invented_medical_context(fake_model, message):
    fake_model.response = uninformative_specialty_search()
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["intent"] == "specialty_search"
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "low", "emergency": False}
    assert body["content"]["advice"] == []
    assert body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    # The questions asking for the problem are the useful part and are kept.
    assert body["follow_up"] == {"needed": True, "questions": ["What symptom are you experiencing?"]}
    assert body["specialty"] is None


def test_specialty_question_naming_a_problem_is_not_normalized():
    # "Which specialty handles headaches?": the model chose a specialty, so the answer is kept.
    output = AIModelOutput.model_validate(uninformative_specialty_search("neurology"))
    assert normalize_uninformative_specialty_search(output, ["Which specialty handles headaches?"]) == output


@pytest.mark.parametrize("message", ["What doctor should I see for my back pain?", "أروح لدكتور إيه عشان عندي كحة؟"])
def test_specialty_question_with_problem_wording_is_not_normalized(message):
    output = AIModelOutput.model_validate(uninformative_specialty_search())
    assert normalize_uninformative_specialty_search(output, [message]) == output


def test_specialty_guard_ignores_other_intents():
    payload = uninformative_specialty_search()
    payload["intent"] = "general_health_question"
    output = AIModelOutput.model_validate(payload)
    assert normalize_uninformative_specialty_search(output, ["What type of doctor should I see?"]) == output
