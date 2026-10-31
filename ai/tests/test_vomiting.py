"""Vomiting / nausea answers: no weeks-long waiting, no re-asking, no duplicated symptom."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.services.model_service import ModelServiceError
from app.services.output_guard import guard_vomiting_response
from tests.fakes import model_output

client = TestClient(app)

MESSAGES = ["عندي ترجيع من امبارح", "I have been vomiting since yesterday"]


def poor_vomiting_answer() -> dict:
    """The kind of answer the model gave for "عندي ترجيع من امبارح" before this fix."""
    return model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "أنت تشعر بترجيع منذ يوم أمس.",
            "explanation": "الترجيع يمكن أن يكون له أسباب كثيرة. إذا استمر أسبوعين فراجع الطبيب.",
            "advice": [
                "اشرب رشفات صغيرة من الماء على فترات متقاربة.",
                "انتظر أسبوعين قبل زيارة الطبيب إذا لم تتحسن.",
                "Wait two weeks before seeing a doctor.",
            ],
            "red_flags": [
                "ترجيع مصحوب بقيء.",
                "ترجيع مصحوبًا بالقيء المستمر.",
                "وجود دم في الترجيع أو مادة تشبه القهوة المطحونة.",
                "عدم القدرة على شرب السوائل دون ترجيعها.",
            ],
            "when_to_seek_care": "إذا استمر الترجيع لمدة أسبوعين راجع طبيبًا. إذا وجدت دمًا في الترجيع اذهب للطوارئ فورًا.",
        },
        medical_analysis={
            "symptoms": [{"id": "vomiting", "original_text": "ترجيع"}],
            "duration": "من امبارح",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={
            "needed": True,
            "questions": ["هل تشعر بقيء أو تقيؤ؟", "Are you vomiting?", "كم مرة حدث الترجيع؟", "هل يوجد دم في الترجيع؟"],
        },
        recommendation={"doctor_needed": True, "specialty_id": "gastroenterology", "specialty_reason": "الجهاز الهضمي."},
    )


@pytest.mark.parametrize("message", MESSAGES)
def test_chat_removes_unsafe_and_duplicated_vomiting_content(fake_model, message):
    fake_model.response = poor_vomiting_answer()
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    content = body["content"]

    assert content["explanation"] == "الترجيع يمكن أن يكون له أسباب كثيرة."
    assert content["advice"] == ["اشرب رشفات صغيرة من الماء على فترات متقاربة."]
    assert content["red_flags"] == [
        "وجود دم في الترجيع أو مادة تشبه القهوة المطحونة.",
        "عدم القدرة على شرب السوائل دون ترجيعها.",
    ]
    assert content["when_to_seek_care"] == "إذا وجدت دمًا في الترجيع اذهب للطوارئ فورًا."
    assert body["follow_up"] == {"needed": True, "questions": ["كم مرة حدث الترجيع؟", "هل يوجد دم في الترجيع؟"]}
    assert body["medical"]["urgency"] == "medium"


def with_question(question: str) -> AIModelOutput:
    payload = poor_vomiting_answer()
    payload["follow_up"] = {"needed": True, "questions": [question]}
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    "question",
    [
        "هل تشعر بقيء أو تقيؤ؟",
        "هل تعاني من القيء؟",
        "هل يوجد ترجيع؟",
        "هل تشعر بقيء أو غثيان بعد الأكل؟",
        "هل تُعاني من القيء؟",
        "Are you vomiting?",
        "Have you been vomiting?",
        "Do you have nausea or vomiting?",
    ],
)
def test_question_asking_whether_user_vomits_is_removed(question):
    guarded = guard_vomiting_response(with_question(question), ["عندي ترجيع من امبارح"])
    assert guarded.follow_up.questions == []


@pytest.mark.parametrize(
    "question",
    [
        "كم مرة حدث الترجيع؟",
        "هل يوجد دم في الترجيع؟",
        "هل تستطيع شرب السوائل دون أن ترجعها؟",
        "How many times have you vomited?",
        "Is there any blood in your vomit?",
        "Can you keep fluids down?",
        "Do you have diarrhea or fever?",
    ],
)
def test_useful_vomiting_questions_are_kept(question):
    guarded = guard_vomiting_response(with_question(question), ["I have been vomiting since yesterday"])
    assert guarded.follow_up.questions == [question]


def test_waiting_period_kept_when_user_named_it():
    # "I've been vomiting on and off for two weeks": the model may repeat the user's own period.
    output = AIModelOutput.model_validate(poor_vomiting_answer())
    guarded = guard_vomiting_response(output, ["I've been vomiting on and off for two weeks"])
    assert "Wait two weeks before seeing a doctor." in guarded.content.advice
    # Duplicated wording and presence questions are still removed.
    assert "ترجيع مصحوب بقيء." not in guarded.content.red_flags
    assert "Are you vomiting?" not in guarded.follow_up.questions


def test_other_symptoms_keep_waiting_periods_and_vomiting_questions():
    output = AIModelOutput.model_validate(poor_vomiting_answer())
    guarded = guard_vomiting_response(output, ["بطني بتوجعني بعد الأكل"])
    # Without reported vomiting, asking about vomiting is useful and long periods are not unsafe.
    assert "هل تشعر بقيء أو تقيؤ؟" in guarded.follow_up.questions
    assert "Wait two weeks before seeing a doctor." in guarded.content.advice
    assert "ترجيع مصحوب بقيء." not in guarded.content.red_flags


def test_vomiting_mentioned_earlier_in_history_counts():
    output = AIModelOutput.model_validate(poor_vomiting_answer())
    guarded = guard_vomiting_response(output, ["ومعاه سخونية", "عندي ترجيع من امبارح"])
    assert "هل تشعر بقيء أو تقيؤ؟" not in guarded.follow_up.questions


def test_follow_up_not_needed_when_every_question_was_redundant():
    payload = poor_vomiting_answer()
    payload["follow_up"] = {"needed": True, "questions": ["Are you vomiting?"]}
    guarded = guard_vomiting_response(AIModelOutput.model_validate(payload), ["I have been vomiting"])
    assert guarded.follow_up.needed is False
    assert guarded.follow_up.questions == []


def test_answer_rejected_if_summary_is_only_waiting_advice():
    payload = poor_vomiting_answer()
    payload["content"]["summary"] = "Wait a few weeks and it will pass."
    with pytest.raises(ModelServiceError):
        guard_vomiting_response(AIModelOutput.model_validate(payload), ["I have been vomiting"])


def test_week_words_inside_other_words_are_not_long_periods():
    payload = poor_vomiting_answer()
    payload["content"]["advice"] = ["تابع حالتك بشكل أسبوعي مع طبيبك.", "Drink small sips of water."]
    guarded = guard_vomiting_response(AIModelOutput.model_validate(payload), ["عندي ترجيع"])
    assert guarded.content.advice == payload["content"]["advice"]


def test_prompt_contains_vomiting_rules():
    for phrase in (
        '"ترجيع" and "قيء" are the SAME symptom',
        "Never write \"ترجيع مصحوب بقيء\"",
        "Advice puts hydration first",
        "beyond about\n     24 hours",
        "Never suggest waiting days or weeks",
        "coffee grounds",
        "Vomiting\n     itself and weight loss are not red flags",
        "راجع طبيبًا",
    ):
        assert phrase in MEDICAL_SYSTEM_PROMPT
