"""Evidence grounding: a symptom the user did not mention is not absent (manual_test_052).

"نمت على دراعي وصحيت لقيته منمل وبعد دقيقتين بدأ يفك" says: a position trigger, numbness, improving
within minutes. It does NOT say "no weakness" or "no speech difficulty". The answer stated "ولا توجد
أعراض أخرى" and "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام"; those claims are now removed unless
the user denied the symptoms. The triage itself (low urgency, no emergency, no specialty) is unchanged.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import remove_unsupported_absence_claims
from app.services.safety_service import denied_concepts, numbness_triage, states_no_other_symptoms, triage_facts
from tests.fakes import model_output

client = TestClient(app)

MANUAL_TEST_052 = "نمت على دراعي وصحيت لقيته منمل وبعد دقيقتين بدأ يفك"
# What the model wrote for manual_test_052.
CLAIMING_SUMMARY = "ذكرت أن التنميل بدأ بعد النوم على الذراع وأنه بدأ يتحسن، ولا توجد أعراض أخرى."
CLAIMING_EXPLANATION = (
    "التنميل الذي يظهر عند النوم على الذراع يمكن أن يكون نتيجة لضغط على الأعصاب. "
    "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام، مما يقلل من احتمال وجود مشكلة عصبية خطيرة."
)
UNSUPPORTED_NEGATIVE = re.compile(
    r"لا\s+(?:توجد|يوجد)\s+(?:أعراض|ضعف|صعوبة)|عدم\s+وجود\s+(?:أعراض|ضعف|صعوبة)|ليس\s+لديك\s+(?:أعراض|ضعف)"
    r"|no other symptoms|there is no weakness|you (?:do not|don't) have (?:any )?(?:weakness|trouble)",
    re.IGNORECASE,
)


def claiming_answer(**content) -> dict:
    return model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": CLAIMING_SUMMARY,
            "explanation": CLAIMING_EXPLANATION,
            "advice": ["حرّك الذراع وغيّر وضعك برفق.", "لا يوجد ضعف في الذراع، لذلك يكفي تغيير الوضع."],
            "red_flags": ["ضعف مفاجئ في جانب من الجسم."],
            "when_to_seek_care": None,
            **content,
        },
        medical_analysis={"symptoms": [{"id": "numbness", "original_text": "منمل"}], "duration": None, "urgency": "low", "emergency": False},
    )


def guard(message: str) -> AIModelOutput:
    return remove_unsupported_absence_claims(AIModelOutput.model_validate(claiming_answer()), [message])


def prose(output: AIModelOutput) -> str:
    return " ".join([output.content.summary, output.content.explanation, *output.content.advice])


# --- Required 1-4 ---------------------------------------------------------------------------


@pytest.mark.parametrize("message", ["دراعي منمل", MANUAL_TEST_052])
def test_unmentioned_symptoms_are_not_claimed_absent(message):
    # Required 1 and 3.
    output = guard(message)
    assert not UNSUPPORTED_NEGATIVE.search(prose(output)), prose(output)
    # The supported part of each sentence stays.
    assert output.content.summary == "ذكرت أن التنميل بدأ بعد النوم على الذراع وأنه بدأ يتحسن."
    assert output.content.explanation == "التنميل الذي يظهر عند النوم على الذراع يمكن أن يكون نتيجة لضغط على الأعصاب."
    assert output.content.advice == ["حرّك الذراع وغيّر وضعك برفق."]


def test_explicitly_denied_weakness_may_be_stated():
    # Required 2: weakness denied, speech not.
    output = guard("دراعي منمل ومفيش ضعف")
    assert "لا يوجد ضعف في الذراع، لذلك يكفي تغيير الوضع." in output.content.advice
    # Still no claim about speech, which the user did not deny.
    assert "صعوبة في الكلام" not in output.content.explanation


def test_explicitly_denied_weakness_and_speech_may_be_stated():
    # Required 4.
    output = guard("نمت على دراعي وصحيت منمل ومفيش ضعف ولا مشكلة في الكلام")
    assert "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام، مما يقلل من احتمال وجود مشكلة عصبية خطيرة." in output.content.explanation
    assert "لا يوجد ضعف في الذراع، لذلك يكفي تغيير الوضع." in output.content.advice


def test_general_denial_supports_no_other_symptoms():
    assert states_no_other_symptoms(["دراعي منمل ومفيش أعراض تانية"]) is True
    output = guard("دراعي منمل ومفيش أعراض تانية")
    assert output.content.summary == CLAIMING_SUMMARY


@pytest.mark.parametrize(
    "sentence",
    [
        "إذا لم توجد أعراض أخرى مثل الضعف أو صعوبة الكلام، وكان التنميل مستمرًا في التحسن، فهذا يدعم أكثر السبب المؤقت المرتبط بالضغط.",
        "إذا ظهر ضعف أو صعوبة في الكلام أو اعوجاج في الوجه أو تغير في الرؤية، اطلب تقييمًا عاجلًا.",
        "If there is no weakness or trouble speaking and it keeps improving, pressure is the more likely cause.",
    ],
)
def test_conditional_wording_is_kept(sentence):
    output = remove_unsupported_absence_claims(
        AIModelOutput.model_validate(claiming_answer(explanation=sentence)), [MANUAL_TEST_052]
    )
    assert output.content.explanation == sentence


def test_english_unsupported_claim_is_removed():
    payload = claiming_answer(
        summary="You said the numbness started after sleeping on your arm. There is no weakness or trouble speaking.",
        explanation="Pressure on a nerve can cause this.",
        advice=[],
    )
    payload["language"] = {"detected": "en", "response_language": "en"}
    output = remove_unsupported_absence_claims(AIModelOutput.model_validate(payload), ["I slept on my arm and it is getting better"])
    assert output.content.summary == "You said the numbness started after sleeping on your arm."


# --- Structured data: no negative state from silence ------------------------------------------


@pytest.mark.parametrize("message", ["دراعي منمل", MANUAL_TEST_052])
def test_no_negated_state_without_an_explicit_denial(message):
    assert denied_concepts(message) == set()
    assert "warning_signs_denied" not in triage_facts([message])


def test_explicit_denial_creates_negated_state():
    assert denied_concepts("دراعي منمل ومفيش ضعف") == {"weakness"}
    assert "warning_signs_denied" in triage_facts(["نمت على دراعي وصحيت منمل ومفيش ضعف ولا مشكلة في الكلام"])


# --- /chat: triage unchanged ----------------------------------------------------------------


def test_manual_test_052_triage_is_unchanged_and_grounded(fake_model):
    fake_model.response = claiming_answer()
    body = client.post("/chat", json={"request_id": "r", "message": MANUAL_TEST_052}).json()
    assert numbness_triage([MANUAL_TEST_052]) == "benign_positional"
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "low"
    assert body["specialty"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["numbness"]
    text = " ".join([body["content"]["summary"], body["content"]["explanation"], *body["content"]["advice"]])
    assert not UNSUPPORTED_NEGATIVE.search(text), text
    # Positional and improving context is kept.
    assert "النوم على الذراع" in body["content"]["summary"] and "يتحسن" in body["content"]["summary"]
    # Warning signs stay as conditional guidance.
    assert body["content"]["when_to_seek_care"].startswith("إذا لم يختفِ التنميل")
