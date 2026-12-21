"""Greetings: a short friendly reply, no medical content."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import normalize_greeting
from tests.fakes import model_output

client = TestClient(app)

GREETINGS = {
    "ar": ["أهلا، عامل إيه؟", "ازيك", "السلام عليكم"],
    "en": ["Hello", "Hi, how are you?", "Good morning!"],
}
REPLY = {
    "ar": ("أهلاً وسهلاً! أنا هنا لمساعدتك في أي سؤال صحي.", "يمكنك أن تسألني عن أعراض، معلومات صحية عامة، أو نوع الطبيب المناسب."),
    "en": ("Hello! I'm here to help with any health question.", "You can ask me about symptoms, general health information, or the right type of doctor."),
}


def filler_greeting(language: str) -> dict:
    """What the model produced for greetings: instructions in advice, a stray when_to_seek_care."""
    summary, explanation = REPLY[language]
    advice = (
        ["اكتب لي أي أعراض تشعر بها.", "إذا كنت محتاج دكتور، اذكر لي التخصص."]
        if language == "ar"
        else ["Feel free to ask about any symptoms.", "I can help guide you to the right doctor."]
    )
    return model_output(
        intent="greeting",
        language={"detected": language, "response_language": language},
        content={
            "summary": summary,
            "explanation": explanation,
            "advice": advice,
            "red_flags": ["صداع شديد." if language == "ar" else "Severe headache."],
            "when_to_seek_care": "اطلب مساعدة طبية فورًا عند الأعراض الخطيرة." if language == "ar" else "Seek help for severe symptoms.",
        },
        medical_analysis={"symptoms": [], "duration": None, "urgency": "medium", "emergency": False},
        follow_up={"needed": True, "questions": ["هل عندك أعراض؟" if language == "ar" else "Do you have any symptoms?"]},
        recommendation={"doctor_needed": True, "specialty_id": "general_practice", "specialty_reason": "General."},
    )


@pytest.mark.parametrize(
    ("message", "language"), [(m, lang) for lang, messages in GREETINGS.items() for m in messages]
)
def test_greeting_contract(fake_model, message, language):
    fake_model.response = filler_greeting(language)
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()

    assert body["intent"] == "greeting"
    assert body["language"] == language
    assert body["content"]["advice"] == []
    assert body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "low", "emergency": False}
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    # The friendly reply itself is kept (prompt-controlled).
    assert (body["content"]["summary"], body["content"]["explanation"]) == REPLY[language]


@pytest.mark.parametrize("message", ["Hi, I have a headache since yesterday", "أهلا، عندي صداع من امبارح"])
def test_greeting_with_a_health_problem_is_not_normalized(message):
    payload = filler_greeting("en")
    payload["medical_analysis"]["symptoms"] = [{"id": "headache", "original_text": None}]
    output = AIModelOutput.model_validate(payload)
    assert normalize_greeting(output, message) == output


def test_problem_wording_alone_keeps_the_answer():
    # Even if the model missed the symptom, "I have ..." means it is not only a greeting.
    output = AIModelOutput.model_validate(filler_greeting("en"))
    assert normalize_greeting(output, "Hello, I have a question about my medicine") == output


@pytest.mark.parametrize("intent", ["symptom_query", "general_health_question", "non_medical"])
def test_other_intents_are_not_normalized(intent):
    payload = filler_greeting("en")
    payload["intent"] = intent
    output = AIModelOutput.model_validate(payload)
    assert normalize_greeting(output, "Hello") == output


def test_prompt_has_greeting_examples():
    for phrase in (
        "أهلاً وسهلاً! أنا هنا لمساعدتك في أي سؤال صحي.",
        "Hello! I'm here to help with any health\n   question.",
        "If the greeting also contains a health question or symptom, answer that normally",
    ):
        assert phrase in MEDICAL_SYSTEM_PROMPT
