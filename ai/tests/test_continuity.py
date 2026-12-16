"""Multi-turn symptom continuity, declarative red flags, headache routing and thresholds."""

import json

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import (
    normalize_uncomplicated_headache_routing,
    remove_fixed_thresholds,
    separate_red_flags_and_questions,
)
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_conversation_safety, is_continuation, is_uncomplicated_headache
from tests.fakes import model_output

client = TestClient(app)

AR_HISTORY = "أنا محمود ورقمي 01012345678، عندي صداع من امبارح"
AR_CURRENT = "الصداع لسه موجود النهارده"
EN_HISTORY = "I had a headache since yesterday."
EN_CURRENT = "It's still there today."


def request_with_history(history_user_text: str, message: str) -> dict:
    return {
        "request_id": "r",
        "message": message,
        "history": [
            {"role": "user", "content": history_user_text},
            {"role": "assistant", "content": "How long has it been there?"},
        ],
    }


def messages_for(history_user_text: str, message: str) -> list[dict[str, str]]:
    return build_model_messages(preprocess_request(AIRequest.model_validate(request_with_history(history_user_text, message))))


# --- PII and continuity in the prompt -------------------------------------------------


def test_history_pii_never_reaches_the_model_but_the_symptom_does():
    messages = messages_for(AR_HISTORY, AR_CURRENT)
    text = json.dumps(messages, ensure_ascii=False)
    assert "01012345678" not in text
    assert messages[1]["content"] == "أنا محمود ورقمي [PHONE]، عندي صداع من امبارح"  # symptom kept for continuity


@pytest.mark.parametrize(("history", "current"), [(AR_HISTORY, AR_CURRENT), (EN_HISTORY, EN_CURRENT)])
def test_continuation_instruction_added(history, current):
    system = messages_for(history, current)[0]["content"]
    assert "is STILL present" in system
    assert "keep its\nduration as the user said it there" in system
    assert ("ما زال مستمرًا اليوم" in system) == (current == AR_CURRENT)


def test_no_continuation_instruction_without_history():
    system = build_model_messages(preprocess_request(AIRequest(request_id="r", message=AR_CURRENT)))[0]["content"]
    assert "is STILL present" not in system


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (AR_CURRENT, True),
        (EN_CURRENT, True),
        ("الوجع لسه عندي", True),
        ("الألم مستمر", True),
        ("الصداع مكمل معايا", True),
        ("I still have it", True),
        ("عندي صداع من امبارح", False),
        ("I have a headache", False),
    ],
)
def test_continuation_detected(text, expected):
    assert is_continuation(text) is expected


# --- Multi-turn safety ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("previous", "current"),
    [
        ("عندي ألم في صدري من امبارح", "الوجع لسه موجود لكنه دلوقتي بينتشر لدراعي"),
        ("I have chest pain since this morning", "Now it is spreading to my left arm"),
        ("عندي ألم في صدري", "ودلوقتي مش قادر آخد نفسي"),
    ],
)
def test_emergency_completed_by_the_current_turn_short_circuits(fake_model, monkeypatch, previous, current):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    body = client.post("/chat", json=request_with_history(previous, current)).json()
    assert calls == [] and fake_model.calls == []
    assert body["medical"]["emergency"] is True
    assert body["medical"]["urgency"] == "critical"


@pytest.mark.parametrize(
    ("previous", "current"),
    [
        ("مش قادر أتنفس", "خلاص بقيت كويس"),  # previous emergency, current is fine: not re-triggered
        (AR_HISTORY, AR_CURRENT),
        ("كان عندي ألم في الصدر من خمس سنين", "دلوقتي بينزل على دراعي"),  # old chest pain
        ("عندي ألم في صدري من امبارح", "الحمد لله الوجع راح"),
    ],
)
def test_conversation_safety_does_not_over_trigger(previous, current):
    assert assess_conversation_safety(current, previous).emergency_detected is False


# --- Red flags are declarative --------------------------------------------------------


def with_flags_and_questions(red_flags: list[str], questions: list[str]) -> AIModelOutput:
    payload = model_output()
    payload["content"]["red_flags"] = red_flags
    payload["follow_up"] = {"needed": bool(questions), "questions": questions}
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    "flag",
    [
        "هل لاحظت ضعفًا أو تنميلًا؟",
        "هل تشعر بإغماء؟",
        "ماذا يحدث عند الوقوف",
        "متى بدأ الألم؟",
        "Do you have a fever?",
        "Does the pain spread to your arm",
        "Are you confused?",
        "Is the headache the worst you have had?",
        "Have you fainted?",
        "Has your vision changed",
        "ضعف مفاجئ في الذراع؟",
    ],
)
def test_question_form_red_flags_are_removed(flag):
    output = with_flags_and_questions([flag, "ضعف أو تنميل جديد في جانب من الجسم"], [])
    assert separate_red_flags_and_questions(output).content.red_flags == ["ضعف أو تنميل جديد في جانب من الجسم"]


@pytest.mark.parametrize(
    "flag",
    [
        "ضعف أو تنميل جديد في جانب من الجسم",
        "إغماء أو فقدان للوعي",
        "Sudden, severe headache",
        "Do not ignore sudden weakness on one side",  # imperative, not a question
        "Headache after a head injury",
    ],
)
def test_declarative_red_flags_are_kept(flag):
    output = with_flags_and_questions([flag], [])
    assert separate_red_flags_and_questions(output).content.red_flags == [flag]


def test_follow_up_repeating_a_red_flag_is_removed_related_kept():
    output = with_flags_and_questions(
        ["ضعف أو تنميل جديد في جانب من الجسم", "Fever with a stiff neck"],
        [
            "هل لديك ضعف أو تنميل جديد في جانب من الجسم؟",  # same sentence as a question
            "Do you have a fever with a stiff neck?",
            "هل بدأ الصداع فجأة أم تدريجيًا؟",
            "Where is the pain located?",
        ],
    )
    guarded = separate_red_flags_and_questions(output)
    assert guarded.content.red_flags == ["ضعف أو تنميل جديد في جانب من الجسم", "Fever with a stiff neck"]
    assert guarded.follow_up.questions == ["هل بدأ الصداع فجأة أم تدريجيًا؟", "Where is the pain located?"]


# --- Headache routing -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("texts", "uncomplicated"),
    [
        ([AR_CURRENT, "أنا محمود ورقمي [PHONE]، عندي صداع من امبارح"], True),
        ([EN_CURRENT, EN_HISTORY], True),
        (["عندي صداع جامد من امبارح"], False),
        (["عندي severe headache من امبارح"], False),
        (["بيجيلي صداع كل أسبوع تقريبًا من شهرين"], False),
        (["I keep getting headaches every week for two months"], False),
        (["عندي صداع كل يوم الصبح"], False),
        (["عندي صداع وزغللة في عيني"], False),
        (["عندي صداع شديد فجأة ومش قادر أتكلم"], False),
    ],
)
def test_uncomplicated_headache_detection(texts, uncomplicated):
    assert is_uncomplicated_headache(texts) is uncomplicated


def neurology_answer(intent: str = "symptom_query") -> AIModelOutput:
    return AIModelOutput.model_validate(
        model_output(
            intent=intent,
            recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "الصداع."},
        )
    )


def test_uncomplicated_headache_is_not_routed_to_neurology():
    guarded = normalize_uncomplicated_headache_routing(neurology_answer(), [AR_CURRENT, AR_HISTORY])
    assert guarded.recommendation.specialty_id is None
    assert guarded.recommendation.doctor_needed is False


@pytest.mark.parametrize(
    ("texts", "intent"),
    [
        (["بيجيلي صداع كل أسبوع تقريبًا من شهرين"], "symptom_query"),
        (["عندي صداع جامد من امبارح"], "symptom_query"),
        (["Which specialty handles headaches?"], "specialty_search"),
    ],
)
def test_headaches_with_routing_evidence_keep_neurology(texts, intent):
    output = neurology_answer(intent)
    assert normalize_uncomplicated_headache_routing(output, texts) == output


# --- Fixed thresholds -----------------------------------------------------------------


def with_when(when: str) -> AIModelOutput:
    payload = model_output()
    payload["content"]["when_to_seek_care"] = when
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    ("when", "expected"),
    [
        (
            "إذا ظهرت أي من علامات التحذير الخطيرة، مثل تغير في الرؤية، أو إذا استمر الصداع أكثر من 24 ساعة دون تحسن، "
            "فعليك أن ترى طبيبًا.",
            "إذا ظهرت أي من علامات التحذير الخطيرة، مثل تغير في الرؤية، فعليك أن ترى طبيبًا.",
        ),
        (
            "إذا استمر الصداع أكثر من 3 أيام، راجع طبيبًا. اطلب الرعاية الطارئة عند ظهور علامات التحذير.",
            "اطلب الرعاية الطارئة عند ظهور علامات التحذير.",
        ),
        (
            "See a doctor if it gets worse, or if it lasts more than 3 days without improvement.",
            "See a doctor if it gets worse.",
        ),
    ],
)
def test_fixed_headache_threshold_clauses_are_cut(when, expected):
    guarded = remove_fixed_thresholds(with_when(when), [AR_CURRENT, AR_HISTORY])
    assert guarded.content.when_to_seek_care == expected


def test_threshold_kept_when_user_gave_a_duration_or_no_headache():
    when = "See a doctor if it lasts more than 3 days."
    assert remove_fixed_thresholds(with_when(when), ["I've had a headache for 2 days"]) == with_when(when)
    assert remove_fixed_thresholds(with_when(when), ["I have a cough"]) == with_when(when)


def test_general_wording_without_numbers_is_kept():
    when = "If the headache keeps getting worse or persists without improvement, see a doctor."
    assert remove_fixed_thresholds(with_when(when), [EN_CURRENT, EN_HISTORY]) == with_when(when)


# --- /chat ----------------------------------------------------------------------------


def test_chat_continuity_contract(fake_model):
    fake_model.response = model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "الصداع الذي بدأ أمس ما زال مستمرًا اليوم.",
            "explanation": "الصداع له أسباب يومية كثيرة.",
            "advice": ["اشرب ماء بانتظام."],
            "red_flags": ["هل لاحظت ضعفًا أو تنميلًا؟", "إغماء أو فقدان للوعي"],
            "when_to_seek_care": "إذا ساء الصداع، أو إذا استمر الصداع أكثر من 3 أيام، راجع طبيبًا.",
        },
        medical_analysis={
            "symptoms": [{"id": "headache", "original_text": "صداع"}],
            "duration": "من امبارح",
            "urgency": "low",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل لديك إغماء أو فقدان للوعي؟", "ما شدة الصداع من 0 إلى 10؟"]},
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "الصداع."},
    )
    body = client.post("/chat", json=request_with_history(AR_HISTORY, AR_CURRENT)).json()
    assert "01012345678" not in json.dumps(body, ensure_ascii=False)
    assert body["medical"]["duration"] == "من امبارح"
    assert body["content"]["red_flags"] == ["إغماء أو فقدان للوعي"]
    assert body["follow_up"]["questions"] == ["ما شدة الصداع من 0 إلى 10؟"]
    assert body["content"]["when_to_seek_care"] == "إذا ساء الصداع، راجع طبيبًا."
    assert body["specialty"] is None
