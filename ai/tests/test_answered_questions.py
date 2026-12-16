"""Follow-up questions never re-ask what the user already stated (this message or earlier turns)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import remove_already_answered_questions
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_recurrent_chest_pain, stated_facts
from tests.fakes import model_output

client = TestClient(app)

EN_RECURRENT_ABSENT = (
    "I've been getting chest pain on and off for five years. It still happens, but I don't have any pain right now."
)
AR_RECURRENT_ABSENT = "بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي"
AR_PAINFUL_RASH = "عندي طفح جلدي مؤلم"


# --- Stated facts -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("texts", "facts"),
    [
        ([EN_RECURRENT_ABSENT], {"currently_absent", "recurrent"}),
        ([AR_RECURRENT_ABSENT], {"currently_absent", "recurrent"}),
        (["I don't have chest pain right now."], {"currently_absent"}),
        (["الصداع لسه موجود النهارده"], {"currently_present"}),
        (["الوجع بيجي ويروح"], {"recurrent"}),
        ([AR_PAINFUL_RASH], {"painful"}),
        (["The rash is painful."], {"painful"}),
        (["عندي طفح مش بيوجعني"], set()),  # denied, not stated
        # "لسه بيجيلي" = still RECURS: the current state stays unknown.
        (["بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي"], {"recurrent"}),
        (["I have a headache"], set()),
    ],
)
def test_stated_facts(texts, facts):
    assert stated_facts(texts) == facts


@pytest.mark.parametrize("message", [EN_RECURRENT_ABSENT, AR_RECURRENT_ABSENT])
def test_recurrent_absent_chest_pain_is_not_an_emergency(message):
    assert is_recurrent_chest_pain(message)
    assert assess_safety(message).emergency_detected is False


# --- Guard --------------------------------------------------------------------------------


def with_questions(questions: list[str]) -> AIModelOutput:
    payload = model_output()
    payload["follow_up"] = {"needed": True, "questions": questions}
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    ("texts", "questions", "expected"),
    [
        (
            [EN_RECURRENT_ABSENT],
            [
                "Is the pain happening right now, or does it come and go?",
                "Is the pain constant or does it come and go?",
                "How long does each episode last?",
                "Does it happen with physical activity or while resting?",
            ],
            ["How long does each episode last?", "Does it happen with physical activity or while resting?"],
        ),
        (
            [AR_RECURRENT_ABSENT],
            ["هل الألم موجود دلوقتي، أم يأتي على فترات؟", "كم تستمر كل نوبة ألم؟", "هل يمتد الألم إلى الذراع أو الكتف؟"],
            ["كم تستمر كل نوبة ألم؟", "هل يمتد الألم إلى الذراع أو الكتف؟"],
        ),
        (
            ["I don't have chest pain right now."],
            ["Do you have chest pain right now?", "Have you had chest pain with exertion before?"],
            ["Have you had chest pain with exertion before?"],
        ),
        (
            [AR_PAINFUL_RASH],
            ["هل الطفح مؤلم؟", "هل الطفح يسبب حكة أو ألمًا؟", "متى ظهر الطفح؟", "هل الألم حاد أم خفيف؟"],
            ["هل الطفح يسبب حكة؟", "متى ظهر الطفح؟", "هل الألم حاد أم خفيف؟"],
        ),
        (
            ["The rash is painful."],
            ["Is the rash painful?", "Is the rash itchy or painful?", "When did it start?"],
            ["Is the rash itchy?", "When did it start?"],
        ),
        (
            ["الصداع لسه موجود النهارده"],
            ["هل الصداع ما زال موجودًا؟", "Is the headache still there?", "ما شدة الصداع من 0 إلى 10؟"],
            ["ما شدة الصداع من 0 إلى 10؟"],
        ),
        # Still recurs, current state unknown: asking about right now is still useful.
        (
            ["بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي"],
            ["هل الألم موجود دلوقتي، أم يأتي على فترات؟", "هل الألم مستمر أم على فترات؟"],
            ["هل الألم موجود دلوقتي، أم يأتي على فترات؟"],
        ),
    ],
)
def test_already_answered_questions_are_removed(texts, questions, expected):
    guarded = remove_already_answered_questions(with_questions(questions), texts)
    assert guarded.follow_up.questions == expected


def test_history_fact_applies_to_a_later_message():
    # History: still present. Current message asks something else.
    texts = ["أعمل إيه؟", "عندي صداع من امبارح", "الصداع لسه موجود النهارده"]
    guarded = remove_already_answered_questions(
        with_questions(["هل الصداع ما زال موجودًا؟", "هل بدأ الصداع فجأة أم تدريجيًا؟"]), texts
    )
    assert guarded.follow_up.questions == ["هل بدأ الصداع فجأة أم تدريجيًا؟"]


def test_nothing_removed_without_stated_facts():
    output = with_questions(["Is the pain happening right now?", "Is the rash painful?"])
    assert remove_already_answered_questions(output, ["I have chest pain"]) == output


def test_follow_up_not_needed_when_every_question_was_answered():
    guarded = remove_already_answered_questions(with_questions(["هل الطفح مؤلم؟"]), [AR_PAINFUL_RASH])
    assert guarded.follow_up.questions == [] and guarded.follow_up.needed is False


# --- Prompt -------------------------------------------------------------------------------


def system_prompt(message: str, history: list[str] = ()) -> str:
    data = {"request_id": "r", "message": message, "history": [{"role": "user", "content": h} for h in history]}
    return build_model_messages(preprocess_request(AIRequest.model_validate(data)))[0]["content"]


@pytest.mark.parametrize("message", [EN_RECURRENT_ABSENT, AR_RECURRENT_ABSENT])
def test_recurrent_instruction_skips_the_now_question_when_state_is_known(message):
    prompt = system_prompt(message)
    assert "Already stated by the user" in prompt and "not present right now" in prompt
    assert "Is the pain happening right now" not in prompt and "هل الألم موجود دلوقتي" not in prompt
    assert "What does the pain feel like" in prompt or "ما طبيعة الألم" in prompt


def test_recurrent_instruction_keeps_the_now_question_when_state_is_unknown():
    prompt = system_prompt("بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي")
    assert "هل الألم موجود دلوقتي، أم يأتي على فترات؟" in prompt


def test_facts_from_history_reach_the_instruction():
    prompt = system_prompt("أعمل إيه؟", history=["عندي صداع من امبارح", "الصداع لسه موجود النهارده"])
    assert "the symptom is still present" in prompt


# --- /chat --------------------------------------------------------------------------------


def test_chat_removes_the_redundant_now_question(fake_model):
    payload = model_output()
    payload["follow_up"] = {
        "needed": True,
        "questions": ["Is the pain happening right now, or does it come and go?", "How long does each episode last?"],
    }
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": EN_RECURRENT_ABSENT}).json()
    assert body["follow_up"]["questions"] == ["How long does each episode last?"]
    assert body["medical"]["emergency"] is False
