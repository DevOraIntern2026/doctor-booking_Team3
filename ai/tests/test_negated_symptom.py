"""Negated symptom only ("معنديش ضيق في التنفس"): nothing to advise on, warn about or route."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import (
    is_negated_symptom_only,
    normalize_negated_symptom_only,
    remove_negated_symptoms,
)
from tests.fakes import model_output

client = TestClient(app)

NEGATED_ONLY = [
    "معنديش ضيق في التنفس",
    "مش عندي سخونية",
    "ما عنديش كحة",
    "ليس لدي ألم في الصدر",
    "لا أعاني من الصداع",
    "I don't have shortness of breath.",
    "I do not have a fever",
    "I have no chest pain.",
    "No fever.",
]
NOT_NEGATED_ONLY = [
    "I don't have chest pain but I have a cough since 3 days",
    "معنديش سخونية بس عندي كحة من 3 أيام",
    "مش عندي سخونية لكن بطني بتوجعني",
    "I don't feel well",
    "مش حاسس إني كويس",
    "I don't know what this rash is",
    "لا أعرف أروح لأنهي دكتور",
    "No idea which doctor I should see",
    "No",
    "I have shortness of breath",
    "عندي ضيق في التنفس",
]


@pytest.mark.parametrize("message", NEGATED_ONLY)
def test_negated_symptom_only_detected(message):
    assert is_negated_symptom_only(message)


@pytest.mark.parametrize("message", NOT_NEGATED_ONLY)
def test_other_messages_are_not_negated_only(message):
    assert not is_negated_symptom_only(message)


def filler_answer(**overrides) -> dict:
    """What the model produced for "معنديش ضيق في التنفس": filler advice, invented reassurance."""
    payload = model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "أنت ذكرت أنك لا تعاني حاليًا من ضيق في التنفس.",
            "explanation": "عدم وجود ضيق في التنفس أمر مطمئن بخصوص هذا العرض تحديدًا، لكنه وحده لا يكفي لتقييم الحالة الصحية بشكل كامل.",
            "advice": ["حاول أن تبقى في بيئة مريحة.", "تجنب الأماكن المليئة بالغبار."],
            "red_flags": ["صعوبة شديدة في التنفس."],
            "when_to_seek_care": "إذا شعرت بضيق في التنفس لاحقًا، راجع طبيبًا.",
        },
        medical_analysis={
            "symptoms": [{"id": "shortness_of_breath", "original_text": "ضيق في التنفس"}],
            "duration": "حاليًا",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل لديك أي عرض آخر أو سؤال تريد المساعدة فيه؟"]},
        recommendation={"doctor_needed": True, "specialty_id": "pulmonology", "specialty_reason": "الجهاز التنفسي."},
    )
    payload.update(overrides)
    return payload


@pytest.mark.parametrize("message", ["معنديش ضيق في التنفس", "I don't have shortness of breath."])
def test_chat_negated_symptom_only_contract(fake_model, message):
    fake_model.response = filler_answer()
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "low", "emergency": False}
    assert body["content"]["advice"] == []
    assert body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    # Prose stays as generated (prompt-controlled); nothing is asked about a denied symptom.
    assert body["content"]["summary"] == "أنت ذكرت أنك لا تعاني حاليًا من ضيق في التنفس."
    assert body["follow_up"] == {"needed": False, "questions": []}


def test_negation_with_a_real_symptom_keeps_the_answer(fake_model):
    payload = filler_answer(
        medical_analysis={
            "symptoms": [{"id": "cough", "original_text": "cough"}],
            "duration": "3 days",
            "urgency": "medium",
            "emergency": False,
        }
    )
    fake_model.response = payload
    message = "I don't have chest pain but I have a cough since 3 days"
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert body["medical"]["symptoms"] == [{"id": "cough", "original_text": "cough"}]
    assert body["content"]["red_flags"] == payload["content"]["red_flags"]
    assert body["specialty"]["id"] == "pulmonology"


def test_answer_to_a_follow_up_question_is_not_normalized():
    # "معنديش سخونية" answering "Do you have a fever?" about an earlier headache keeps the answer.
    output = AIModelOutput.model_validate(filler_answer())
    assert normalize_negated_symptom_only(output, "معنديش سخونية", ["عندي صداع جامد من امبارح"]) == output


@pytest.mark.parametrize("intent", ["doctor_search", "specialty_search", "medication_question", "medical_emergency"])
def test_other_intents_are_not_normalized(intent):
    payload = filler_answer(intent=intent)
    if intent == "medical_emergency":
        payload["medical_analysis"].update(urgency="critical", emergency=True)
        payload["recommendation"] = {"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
    output = AIModelOutput.model_validate(payload)
    assert normalize_negated_symptom_only(output, "I don't have shortness of breath.", []) == output


@pytest.mark.parametrize(
    ("message", "symptoms", "kept"),
    [
        ("معنديش سخونية بس عندي كحة من 3 أيام", [("fever", "سخونية"), ("cough", "كحة")], ["cough"]),
        ("معنديش سخونية وعندي كحة", [("fever", "سخونية"), ("cough", "كحة")], ["cough"]),
        ("I have a headache but no fever", [("headache", "headache"), ("fever", "fever")], ["headache"]),
        ("I don't have chest pain but I have a cough", [("chest_pain", "chest pain"), ("cough", "cough")], ["cough"]),
        # Same wording both negated and affirmed: kept.
        ("No fever yesterday, but today I have a fever", [("fever", "fever")], ["fever"]),
        ("I don't know why I have a headache", [("headache", "headache")], ["headache"]),
    ],
)
def test_negated_symptoms_removed_affirmed_kept(message, symptoms, kept):
    payload = filler_answer()
    payload["medical_analysis"]["symptoms"] = [{"id": i, "original_text": t} for i, t in symptoms]
    guarded = remove_negated_symptoms(AIModelOutput.model_validate(payload), message)
    assert [s.id for s in guarded.medical_analysis.symptoms] == kept


def test_symptom_without_verified_wording_is_kept():
    payload = filler_answer()
    payload["medical_analysis"]["symptoms"] = [{"id": "fever", "original_text": None}]
    guarded = remove_negated_symptoms(AIModelOutput.model_validate(payload), "معنديش سخونية بس عندي كحة")
    assert [s.id for s in guarded.medical_analysis.symptoms] == ["fever"]


def test_prompt_contains_negated_symptom_rule():
    for phrase in (
        "12. Negated symptom only",
        "never greeting",
        "Never claim that the person is\n   healthy",
        "أنت ذكرت أنك لا تعاني حاليًا من ضيق\n   في التنفس.",
        "If the message ALSO describes a symptom",
    ):
        assert phrase in MEDICAL_SYSTEM_PROMPT
