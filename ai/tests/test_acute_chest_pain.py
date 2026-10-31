"""Acute chest pain: new or ongoing chest pain without an obvious chest-wall cause is urgent.

2026-10-31 finding: "عندي ألم في الصدر من الصبح" (chest pain since this morning) was answered as
"medium" with a routine cardiology booking and an explanation that chest pain is often caused by
non-medical factors. Established guidance (2021 AHA/ACC chest pain guideline: patients with acute
chest pain should call emergency services for transport to the emergency department, and office
patients should not be delayed by testing or routine visits; NHS: sudden chest pain lasting more
than 15 minutes is an emergency) treats such pain as possibly cardiac until assessed in person.

The pre-check now marks it "acute_chest_pain" (critical): the fixed emergency message, no model
call, no routine doctors, and no assumption that unmentioned warning signs are absent.
Still answered by the model: chest pain described as recurrent or long-standing (weeks or more),
pain with an obvious chest-wall cause (tender when pressed, a pulled muscle, a knock, coughing),
pain after an emergency assessment, and messages that are not a current personal report.

These triage boundaries need clinical validation (see BACKEND_INTEGRATION.md, clinical review).
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import remove_chest_pain_reassurance
from app.services.safety_service import assess_conversation_safety, assess_safety
from tests.fakes import model_output

client = TestClient(app)

PERSISTENT_UNEXPLAINED = [
    # The reported message, exactly.
    "عندي ألم في الصدر من الصبح",
    "عندي الم في صدري من امبارح",
    "صدري واجعني من ساعتين",
    "عندي ألم في الصدر من 3 ساعات",
    "عندي ضغط في صدري من الصبح ومش عارف ليه",
    "عندي ألم في صدري",
    "أبويا عنده ألم في الصدر من الصبح",
    "I've had chest pain since this morning",
    "My chest has been hurting for two hours",
    "I have chest pain",
    "I have mild chest discomfort since last night",
    "My father has chest tightness since the morning",
    # Mixed Arabic / English.
    "عندي chest pain من الصبح",
    "I have ألم في الصدر since morning",
    "صدري hurts من امبارح",
]

CLEAR_CARDIAC_EMERGENCIES = [
    "عندي ألم شديد في الصدر دلوقتي وبينزل على دراعي الشمال وعرقان",
    "عندي ألم في صدري ومش قادر آخد نفسي",
    "I have crushing chest pain going down my left arm and I'm sweating a lot",
    "chest pain and shortness of breath right now",
    "عندي severe chest pain دلوقتي ونازل على left arm",
]

# Explained by an obvious chest-wall cause: still answered by the model, never short-circuited.
BENIGN_CONTEXTUALIZED = [
    "صدري بيوجعني لما بضغط عليه من امبارح",
    "صدري بيوجعني من ساعة ما اتخبطت في الماتش ولما بلمسه بيوجع أكتر",
    "عندي ألم في صدري من كتر الكحة عشان عندي برد",
    "I pulled a muscle in my chest at the gym and now my chest hurts when I press on it",
    "My chest hurts from all the coughing",
    "I got hit in the chest playing football and now my chest hurts when I touch it",
    "عندي chest pain من الكحة",
    "pulled a muscle وصدري بيوجعني لما بضغط عليه",
]

# Not acute (recurrent or long-standing) or not a current personal report.
NOT_ACUTE_OR_NOT_CURRENT = [
    "بقالي خمس سنين بيجيلي ألم في الصدر على فترات",
    "عندي ألم في الصدر من شهرين",
    "I've had chest pain on and off for three months",
    "I have had chest pain for two years",
    "chest pain من سنة",
    "What causes chest pain?",
    "إيه أسباب ألم الصدر؟",
    "مفيش ألم في الصدر بس عندي كحة",
    "I don't have chest pain, just a cough",
    "من خمس سنين كان عندي ألم في الصدر ودلوقتي كويس",
    "عندي ألم في الصدر من الصبح بس روحت الطوارئ وعملوا رسم قلب وقالولي كويس",
]


@pytest.mark.parametrize("message", PERSISTENT_UNEXPLAINED)
def test_persistent_unexplained_chest_pain_is_critical(message):
    result = assess_safety(message)
    assert result.emergency_detected, result
    assert result.risk_level == "critical"
    assert "acute_chest_pain" in result.matched_signals


@pytest.mark.parametrize("message", CLEAR_CARDIAC_EMERGENCIES)
def test_clear_cardiac_emergencies_keep_their_warning_sign_rule(message):
    result = assess_safety(message)
    assert result.emergency_detected
    assert "chest_pain_with_warning_signs" in result.matched_signals


@pytest.mark.parametrize("message", BENIGN_CONTEXTUALIZED)
def test_chest_wall_context_is_not_short_circuited(message):
    result = assess_safety(message)
    assert not result.emergency_detected, result
    assert "acute_chest_pain" not in result.matched_signals
    # Still recognised as chest pain, so the chest-pain guards and urgency floor apply.
    assert result.risk_level in ("medium", "high")


@pytest.mark.parametrize("message", NOT_ACUTE_OR_NOT_CURRENT)
def test_recurrent_long_standing_or_non_current_chest_pain_is_not_short_circuited(message):
    result = assess_safety(message)
    assert not result.emergency_detected, result
    assert "acute_chest_pain" not in result.matched_signals


def test_chest_wall_context_does_not_hide_warning_signs():
    result = assess_safety("صدري بيوجعني لما بضغط عليه ومش قادر آخد نفسي")
    assert result.emergency_detected


# --- /chat: deterministic short-circuit ---------------------------------------------------


@pytest.mark.parametrize(
    ("message", "language"),
    [
        ("عندي ألم في الصدر من الصبح", "ar"),
        ("I've had chest pain since this morning", "en"),
        ("عندي chest pain من الصبح", "ar"),
    ],
)
def test_chat_acute_chest_pain_gets_emergency_message_without_model_or_doctors(fake_model, message, language):
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200
    body = response.json()
    assert len(fake_model.calls) == 0  # deterministic: the model is never asked
    assert body["intent"] == "medical_emergency"
    assert body["language"] == language
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "critical", "emergency": True}
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}
    text = response.text
    # Directs to emergency care; no reassurance and no claim about symptoms the user did not mention.
    assert ("الطوارئ" in text) if language == "ar" else ("emergency" in text)
    for reassurance in ("غالب", "غير خطير", "لا داعي للقلق", "often", "usually", "not serious", "worry"):
        assert reassurance not in text


def test_chat_benign_chest_wall_pain_still_uses_the_model(fake_model):
    response = client.post(
        "/chat", json={"message": "I pulled a muscle in my chest at the gym and now my chest hurts when I press on it"}
    )
    assert response.status_code == 200
    assert len(fake_model.calls) == 1
    assert response.json()["medical"]["emergency"] is False


# --- Conversations ----------------------------------------------------------------------


def test_denying_warning_signs_on_the_next_turn_keeps_acute_chest_pain_urgent():
    # "Do not assume unmentioned emergency symptoms are absent", and do not let a later denial of
    # some of them turn acute chest pain into a routine booking.
    result = assess_conversation_safety("لا مفيش ضيق نفس ولا عرق", "عندي ألم في الصدر من الصبح")
    assert result.emergency_detected
    assert "acute_chest_pain" in result.matched_signals


@pytest.mark.parametrize("current", ["الحمد لله الوجع راح", "It went away, I'm fine now"])
def test_follow_up_that_the_pain_has_gone_still_needs_prompt_assessment(current):
    # Not the emergency message, but not a routine answer either: the urgency floor is "high".
    result = assess_conversation_safety(current, "عندي ألم في صدري من امبارح")
    assert not result.emergency_detected
    assert result.risk_level == "high"


def test_follow_up_that_the_pain_has_gone_gets_the_chest_pain_guards(fake_model):
    # Live staging 2026-10-31: the answer advised "drink water to improve blood flow to the heart",
    # because the guards only looked at "الحمد لله الوجع راح", which names no chest pain.
    fake_model.response = model_output(
        content={
            "summary": "تحسن الوجع الآن.",
            "explanation": "ألم الصدر له أسباب كثيرة. غالبًا ما يكون بسبب التوتر وليس خطيرًا. يحتاج إلى تقييم طبي.",
            "advice": ["اشرب ماء بانتظام لتحسين تدفق الدم في القلب", "سجّل متى يحدث الألم وكم يستمر"],
            "red_flags": ["عودة الألم مع ضيق في التنفس"],
        },
        language={"detected": "ar", "response_language": "ar"},
    )
    history = [
        {"role": "user", "content": "عندي ألم في صدري من امبارح"},
        {"role": "assistant", "content": "الأعراض المذكورة قد تحتاج إلى رعاية طبية عاجلة."},
    ]
    body = client.post("/chat", json={"message": "الحمد لله الوجع راح", "history": history}).json()
    assert body["medical"]["urgency"] == "high"
    assert body["content"]["advice"] == ["سجّل متى يحدث الألم وكم يستمر"]
    assert body["content"]["explanation"] == "ألم الصدر له أسباب كثيرة. يحتاج إلى تقييم طبي."


def test_warning_sign_added_after_acute_chest_pain_is_still_detected():
    result = assess_conversation_safety(
        "ودلوقتي نازل على دراعي الشمال", "من امبارح", ["عندي ألم في صدري", "من امبارح"]
    )
    assert "chest_pain_with_warning_signs" in result.matched_signals


def test_follow_up_that_it_is_long_standing_is_not_short_circuited():
    result = assess_conversation_safety("بقاله سنتين على فترات", "عندي ألم في صدري")
    assert not result.emergency_detected


def test_follow_up_that_it_was_assessed_is_not_short_circuited():
    result = assess_conversation_safety("روحت الطوارئ وعملوا رسم قلب وقالولي كويس", "عندي ألم في الصدر من الصبح")
    assert not result.emergency_detected


# --- Model answers that still mention chest pain: no unsupported reassurance --------------


def _chest_output(explanation: str, summary: str = "You describe chest pain.") -> AIModelOutput:
    return AIModelOutput.model_validate(
        model_output(content={"summary": summary, "explanation": explanation, "advice": [], "red_flags": []})
    )


@pytest.mark.parametrize(
    ("message", "explanation", "kept"),
    [
        (
            "I've had chest pain on and off for three months",
            "Chest pain has many possible causes. It is often due to stress or non-medical factors. "
            "A doctor should assess it.",
            "Chest pain has many possible causes. A doctor should assess it.",
        ),
        (
            "عندي ألم في الصدر من شهرين",
            "ألم الصدر له أسباب كثيرة. غالبًا ما يكون ناتجًا عن عوامل غير طبية مثل التوتر. يحتاج إلى تقييم طبي.",
            "ألم الصدر له أسباب كثيرة. يحتاج إلى تقييم طبي.",
        ),
    ],
)
def test_unsupported_chest_pain_reassurance_is_removed(message, explanation, kept):
    output = remove_chest_pain_reassurance(_chest_output(explanation), message)
    assert output.content.explanation == kept


def test_reassurance_only_explanation_is_replaced_with_neutral_text():
    output = remove_chest_pain_reassurance(
        _chest_output("Don't worry, it's usually nothing serious."), "I've had chest pain for two months"
    )
    assert "worry" not in output.content.explanation
    assert "cannot be known from a message" in output.content.explanation


def test_chest_wall_explanation_is_kept_when_the_user_gave_that_context():
    explanation = "Pain that hurts when you press on it is often muscular."
    output = remove_chest_pain_reassurance(
        _chest_output(explanation), "I pulled a muscle in my chest and it hurts when I press on it"
    )
    assert output.content.explanation == explanation


def test_reassurance_guard_ignores_answers_without_chest_pain():
    explanation = "Headaches are often due to stress."
    output = remove_chest_pain_reassurance(_chest_output(explanation), "I have a headache")
    assert output.content.explanation == explanation
