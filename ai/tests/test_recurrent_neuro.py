"""Recurrent focal neurological symptoms: prompt evaluation, not routine and not an active emergency.

"بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل لحد دلوقتي" = for about five years my
arm goes numb and my speech gets heavy from time to time, and it still happens. Still recurring
(not remote history) but no episode is happening now or happened recently: urgency high, emergency
false, neurology, no lifestyle filler, no diagnosis. A current or recent episode is still
short-circuited as critical before the model is called.
"""

import re

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import canonical_symptom_id, guard_model_output, guard_recurrent_neurological_answer
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import (
    assess_conversation_safety,
    assess_safety,
    is_recurrent_neurological_symptoms,
    is_resolved_history,
)
from tests.fakes import model_output

client = TestClient(app)

ARABIC_RECURRENT = "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل لحد دلوقتي"
ARABIC_CURRENT = "دراعي منمل وكلامي تقيل دلوقتي"
ARABIC_RECENT_FOLLOW_UP = "حصلتلي نفس الأعراض من نص ساعة وراحت"
ARABIC_REMOTE = "من خمس سنين حصلت مرة ومحصلتش تاني"
ENGLISH_RECURRENT = "I've had episodes of arm numbness and trouble speaking on and off for five years and they still happen."

RECURRENT_WITHOUT_EPISODE_NOW = [
    ARABIC_RECURRENT,
    ENGLISH_RECURRENT,
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل",
    "بيجيلي تنميل في دراعي وصعوبة في الكلام على فترات",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات وآخر مرة كانت من شهر",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات بس دلوقتي كويس",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات، أعمل إيه دلوقتي؟",
    "My left arm goes numb and my speech gets slurred on and off for years.",
    "I sometimes get numbness and weakness in my arm, and it still happens.",
]

CURRENT_OR_RECENT_EPISODE = [
    ARABIC_CURRENT,
    "كلامي بيتقل دلوقتي",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ودلوقتي كلامي تقيل",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات وآخر مرة كانت امبارح",
    "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات وآخر مرة كانت من ساعتين",
    "I've had episodes of arm numbness and trouble speaking for years. The last one was 2 hours ago.",
    "I've had episodes of arm numbness and trouble speaking for years and I'm having one right now.",
    "I get episodes of slurred speech and arm numbness on and off, and my arm is numb now.",
    # Present-state wording ("مش قادر أتكلم") stays current even next to recurring words.
    "مش قادر أتكلم وبيجيلي صداع على فترات",
    # The recurrence may be about another symptom: a critical neurological signal is kept.
    "I have trouble speaking and get headaches on and off",
    # Existing recent-resolved rule.
    "من نص ساعة دراعي كان منمل وكلامي كان تقيل بس دلوقتي راح",
]


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


def chat(message: str, history: list[str] | None = None) -> dict:
    turns = []
    for text in history or []:
        turns += [{"role": "user", "content": text}, {"role": "assistant", "content": "هل الأعراض موجودة دلوقتي؟"}]
    response = client.post("/chat", json={"request_id": "r", "message": message, "history": turns})
    assert response.status_code == 200, response.text
    return response.json()


def assert_short_circuit(body: dict, model_spy: list, fake_model) -> None:
    assert model_spy == [] and fake_model.calls == []
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None


# --- Safety detection -----------------------------------------------------------------------


@pytest.mark.parametrize("message", RECURRENT_WITHOUT_EPISODE_NOW)
def test_recurrent_episodes_without_current_or_recent_episode_are_high_not_emergency(message):
    result = assess_safety(message)
    assert result.risk_level == "high"
    assert result.emergency_detected is False
    assert "recurrent_neurological_symptoms" in result.matched_signals
    assert "neurological_warning_signs" not in result.matched_signals
    assert is_recurrent_neurological_symptoms(message) is True
    assert is_resolved_history(message) is False


@pytest.mark.parametrize("message", CURRENT_OR_RECENT_EPISODE)
def test_current_or_recent_episode_is_critical(message):
    result = assess_safety(message)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"
    assert "neurological_warning_signs" in result.matched_signals


@pytest.mark.parametrize(
    "message",
    [
        "دراعي منمل وكلامي تقيل، أعمل إيه؟",  # a personal question, not a general one
        "كلامي متلخبط ليه؟",
    ],
)
def test_personal_question_about_current_neurological_signs_is_critical(message):
    assert assess_safety(message).emergency_detected is True


@pytest.mark.parametrize("message", ["ما أسباب ثقل الكلام؟", "What causes slurred speech?"])
def test_general_question_is_not_critical(message):
    assert assess_safety(message).emergency_detected is False


def test_remote_single_episode_is_resolved_history():
    assert is_resolved_history(ARABIC_REMOTE) is True
    result = assess_safety(ARABIC_REMOTE)
    assert result.risk_level == "low" and result.emergency_detected is False


@pytest.mark.parametrize(
    "message",
    [
        "دراعي بيتنمل على فترات",  # numbness alone is not the focal-combination rule
        "من خمس سنين حصل تنميل في دراعي ومشكلة في الكلام لكن محصلتش تاني",
    ],
)
def test_other_messages_are_not_recurrent_neurological(message):
    assert "recurrent_neurological_symptoms" not in assess_safety(message).matched_signals


def test_severe_blood_pressure_with_recurrent_neurological_symptoms_is_critical():
    assert assess_safety("ضغطي 190/120 وكلامي بيتقل على فترات").emergency_detected is True


# --- Across turns ---------------------------------------------------------------------------


@pytest.mark.parametrize("current", [ARABIC_RECENT_FOLLOW_UP, "ايوه موجودة دلوقتي", "امبارح"])
def test_follow_up_with_recent_or_current_episode_is_critical(current):
    result = assess_conversation_safety(current, ARABIC_RECURRENT)
    assert result.emergency_detected is True and result.risk_level == "critical"


@pytest.mark.parametrize("current", ["آخر مرة كانت من شهر", "لا، مش موجودة دلوقتي", "هو ده خطير؟"])
def test_follow_up_without_recent_episode_keeps_high_urgency(current):
    result = assess_conversation_safety(current, ARABIC_RECURRENT)
    assert result.emergency_detected is False
    assert result.risk_level == "high"
    assert "recurrent_neurological_symptoms" in result.matched_signals


# --- /chat: short-circuits (required 2 and 3) -------------------------------------------------


def test_current_episode_short_circuits(fake_model, model_spy):
    assert_short_circuit(chat(ARABIC_CURRENT), model_spy, fake_model)


def test_recent_resolved_episode_after_recurrent_history_short_circuits(fake_model, model_spy):
    body = chat(ARABIC_RECENT_FOLLOW_UP, history=[ARABIC_RECURRENT])
    assert_short_circuit(body, model_spy, fake_model)


# --- /chat: remote single episode (required 4) ---------------------------------------------


def test_remote_single_episode_is_low_urgency(fake_model, model_spy):
    fake_model.response = model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "ذكرت أن الأعراض حدثت مرة منذ خمس سنوات ولم تتكرر.",
            "explanation": "لا يبدو من هذه الرسالة وحدها أن هناك حالة طارئة الآن.",
            "advice": ["حافظ على نمط حياة صحي."],
            "red_flags": [],
            "when_to_seek_care": "إذا تكررت الأعراض، راجع الطبيب.",
        },
        medical_analysis={"symptoms": [], "duration": "خمس سنوات", "urgency": "medium", "emergency": False},
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "للتقييم."},
    )
    body = chat(ARABIC_REMOTE)
    assert len(model_spy) == 1
    assert body["medical"]["urgency"] == "low"
    assert body["medical"]["emergency"] is False
    assert body["medical"]["duration"] is None
    assert body["specialty"] is None


# --- /chat: recurrent episodes answered by the model (required 1 and 5) -----------------------


def bad_arabic_answer() -> dict:
    """Everything the rule forbids: emergency claim, lifestyle filler, diagnosis, wait-and-see."""
    return model_output(
        intent="medical_emergency",
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "تعاني من تنميل مستمر في الذراع وثقل في الكلام منذ خمس سنوات. توجه إلى قسم الطوارئ فورًا.",
            "explanation": (
                "قد تكون هذه الأعراض بسبب التوتر أو قلة النوم أو الجفاف. "
                "وقد تكون علامة على جلطة أو نوبة إقفار عابرة. "
                "تكرار هذه الأعراض يحتاج إلى تقييم طبي."
            ),
            "advice": [
                "اشرب كمية كافية من الماء.",
                "نم ساعات كافية.",
                "تناول وجبات صغيرة ومتوازنة.",
                "قلل من استخدام الشاشات.",
                "قلل التوتر.",
                "سجّل موعد كل نوبة ومدتها.",
            ],
            "red_flags": ["ضعف مفاجئ في جانب واحد من الجسم.", "علامات السكتة الدماغية."],
            "when_to_seek_care": "انتظر لترى إذا تحسنت صعوبة الكلام، وإذا استمرت الأعراض راجع الطبيب.",
        },
        medical_analysis={
            "symptoms": [
                {"id": "arm_numbness", "original_text": "دراعي بينمل"},
                {"id": "trouble_speaking", "original_text": "كلامي بيتقل"},
            ],
            "duration": "خمس سنوات",
            "urgency": "critical",
            "emergency": True,
        },
        follow_up={"needed": True, "questions": ["هل تعاني من التوتر أو قلة النوم؟", "هل تشرب كمية كافية من الماء؟"]},
        recommendation={"doctor_needed": False, "specialty_id": None, "specialty_reason": None},
    )


FORBIDDEN_AR = re.compile(r"توتر|النوم|الماء|الجفاف|وجبات|الشاشات|جلطة|إقفار|السكتة|انتظر|إذا استمرت|مستمر|قسم الطوارئ فورًا")


def test_arabic_recurrent_answer_is_high_urgency_neurology_without_filler(fake_model, model_spy):
    fake_model.response = bad_arabic_answer()
    body = chat(ARABIC_RECURRENT)
    assert len(model_spy) == 1  # answered by the model, no short-circuit

    assert body["intent"] == "symptom_query"
    assert body["medical"]["urgency"] == "high"
    assert body["medical"]["emergency"] is False
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["numbness", "speech_difficulty"]
    assert body["medical"]["duration"] == "خمس سنوات (على فترات متكررة)"
    assert body["specialty"]["id"] == "neurology"
    assert "طبيب الأعصاب" in body["specialty"]["reason"]

    content = body["content"]
    text = " ".join([content["summary"], content["explanation"], *content["advice"], *content["red_flags"],
                     *body["follow_up"]["questions"]])
    assert not FORBIDDEN_AR.search(text), text
    assert content["explanation"] == "تكرار هذه الأعراض يحتاج إلى تقييم طبي."
    assert content["advice"][0] == "رتّب لتقييم طبي قريب ولا تؤجله."
    assert "سجّل موعد كل نوبة ومدتها." in content["advice"]
    assert content["red_flags"] == ["ضعف مفاجئ في جانب واحد من الجسم."]

    # Three levels: now -> emergency; recent and gone -> emergency; recurring only -> prompt evaluation.
    when = content["when_to_seek_care"]
    assert when.startswith("إذا كان التنميل أو الضعف أو صعوبة الكلام يحدث الآن، فاطلب الرعاية الطارئة فورًا.")
    assert "حدثت نوبة مؤخرًا ثم زالت" in when and "رتّب لتقييم طبي قريب" in when

    # Current vs recent vs remote is asked first.
    assert body["follow_up"]["needed"] is True
    assert body["follow_up"]["questions"][:2] == ["هل الأعراض موجودة دلوقتي؟", "آخر مرة حصلت كانت إمتى؟"]


def test_english_recurrent_answer_is_high_urgency_neurology_without_filler(fake_model, model_spy):
    fake_model.response = model_output(
        content={
            "summary": "You have had constant numbness and trouble speaking for five years.",
            "explanation": (
                "This may be caused by stress, lack of sleep or too much screen time. It could be a mini-stroke (TIA). "
                "Repeated episodes like these need a medical evaluation."
            ),
            "advice": ["Drink more water.", "Get more sleep.", "Reduce screen time.", "Keep a diary of each episode."],
            "red_flags": ["Sudden trouble speaking or understanding speech."],
            "when_to_seek_care": "Wait and see if the speech difficulty improves; if symptoms persist, see a doctor.",
        },
        medical_analysis={
            "symptoms": [
                {"id": "numbness_in_arm", "original_text": "arm numbness"},
                {"id": "difficulty_talking", "original_text": "trouble speaking"},
            ],
            "duration": "five years",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["How long does each episode last?", "Are you under a lot of stress?"]},
        recommendation={"doctor_needed": True, "specialty_id": "cardiology", "specialty_reason": "Possible stroke risk."},
    )
    body = chat(ENGLISH_RECURRENT)
    assert len(model_spy) == 1

    assert body["medical"]["urgency"] == "high" and body["medical"]["emergency"] is False
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["numbness", "speech_difficulty"]
    assert body["medical"]["duration"] == "five years (recurring episodes)"
    assert body["specialty"]["id"] == "neurology"
    assert "stroke" not in body["specialty"]["reason"].lower()

    content = body["content"]
    text = " ".join([content["summary"], content["explanation"], *content["advice"], *body["follow_up"]["questions"]])
    assert not re.search(r"stress|sleep|screen|water|stroke|TIA|constant|wait and see|persist", text, re.IGNORECASE), text
    assert content["summary"] == "You mentioned episodes of numbness and trouble speaking that keep coming back and still happen."
    assert content["explanation"] == "Repeated episodes like these need a medical evaluation."
    assert content["advice"] == ["Arrange a prompt medical evaluation and do not put it off.", "Keep a diary of each episode."]
    assert content["when_to_seek_care"].startswith("If numbness, weakness or trouble speaking is happening now, get emergency care")
    assert body["follow_up"]["questions"] == [
        "Are the symptoms happening right now?",
        "When was the last episode?",
        "How long does each episode last?",
    ]


def test_already_stated_absence_is_not_asked_again(fake_model):
    fake_model.response = bad_arabic_answer()
    body = chat("لا، مش موجودة دلوقتي", history=[ARABIC_RECURRENT])
    assert body["medical"]["urgency"] == "high" and body["medical"]["emergency"] is False
    assert "هل الأعراض موجودة دلوقتي؟" not in body["follow_up"]["questions"]
    assert "آخر مرة حصلت كانت إمتى؟" in body["follow_up"]["questions"]


def good_arabic_answer() -> AIModelOutput:
    return AIModelOutput.model_validate(
        model_output(
            language={"detected": "ar", "response_language": "ar"},
            content={
                "summary": "أنت تصف نوبات متكررة من تنميل في الذراع وثقل في الكلام على فترات منذ حوالي خمس سنوات، وما زالت تحدث حتى الآن.",
                "explanation": (
                    "تكرار التنميل مع صعوبة الكلام يحتاج إلى تقييم طبي لأن هذه الأعراض قد تكون لها أسباب عصبية مختلفة، "
                    "ولا يمكن تحديد السبب من الرسالة وحدها."
                ),
                "advice": ["رتّب لتقييم طبي قريب ولا تؤجله.", "سجّل موعد كل نوبة وكم استمرت."],
                "red_flags": ["تنميل أو ضعف مفاجئ في الوجه أو الذراع أو الساق."],
                "when_to_seek_care": "إذا حدثت نوبة الآن اطلب الرعاية الطارئة فورًا.",
            },
            medical_analysis={
                "symptoms": [{"id": "numbness", "original_text": "دراعي بينمل"}],
                "duration": "على فترات منذ حوالي خمس سنوات",
                "urgency": "high",
                "emergency": False,
            },
            follow_up={"needed": True, "questions": ["هل الأعراض موجودة دلوقتي؟", "آخر مرة حصلت كانت إمتى؟"]},
            recommendation={
                "doctor_needed": True,
                "specialty_id": "neurology",
                "specialty_reason": "يمكن لطبيب الأعصاب تقييم نوبات التنميل وصعوبة الكلام المتكررة.",
            },
        )
    )


def test_correct_answer_is_kept():
    output = good_arabic_answer()
    safety = assess_safety(ARABIC_RECURRENT)
    guarded = guard_recurrent_neurological_answer(output, safety, [ARABIC_RECURRENT])
    assert guarded.content.summary == output.content.summary
    assert guarded.content.explanation == output.content.explanation
    assert guarded.content.advice == output.content.advice
    assert guarded.medical_analysis.duration == output.medical_analysis.duration
    assert guarded.follow_up.questions == output.follow_up.questions
    assert guarded.recommendation == output.recommendation


def test_general_practice_routing_is_kept():
    output = good_arabic_answer()
    output = output.model_copy(
        update={"recommendation": output.recommendation.model_copy(update={"specialty_id": "general_practice"})}
    )
    guarded = guard_recurrent_neurological_answer(output, assess_safety(ARABIC_RECURRENT), [ARABIC_RECURRENT])
    assert guarded.recommendation.specialty_id == "general_practice"


def test_guard_does_nothing_for_other_messages():
    output = AIModelOutput.model_validate(bad_arabic_answer())
    for message in ["عندي صداع", ARABIC_REMOTE]:
        assert guard_recurrent_neurological_answer(output, assess_safety(message), [message]) == output


def test_lifestyle_wording_is_kept_when_the_user_brought_it_up():
    message = "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات، والدكتور قال إنه ممكن من التوتر"
    output = AIModelOutput.model_validate(bad_arabic_answer())
    guarded = guard_recurrent_neurological_answer(output, assess_safety(message), [message])
    assert "قلل التوتر." in guarded.content.advice
    assert not any("جلطة" in s for s in [guarded.content.explanation])  # diagnoses are still removed


# --- Per-turn instruction -------------------------------------------------------------------


def system_prompt_for(message: str, history: list[str] | None = None) -> str:
    turns = [{"role": "user", "content": text} for text in history or []]
    request = AIRequest(request_id="r", message=message, history=turns)
    return build_model_messages(preprocess_request(request))[0]["content"]


@pytest.mark.parametrize(
    ("message", "present", "absent"),
    [
        (ARABIC_RECURRENT, "هل الأعراض موجودة دلوقتي؟", "Are the symptoms happening right now?"),
        (ENGLISH_RECURRENT, "Are the symptoms happening right now?", "هل الأعراض موجودة دلوقتي؟"),
    ],
)
def test_recurrent_neuro_instruction_in_the_response_language(message, present, absent):
    prompt = system_prompt_for(message)
    assert "in EPISODES" in prompt
    assert 'emergency=false, urgency="high"' in prompt
    assert 'specialty_id="neurology"' in prompt
    assert present in prompt and absent not in prompt


def test_recurrent_neuro_instruction_for_a_follow_up_turn_without_the_now_question():
    prompt = system_prompt_for("لا، مش موجودة دلوقتي", history=[ARABIC_RECURRENT])
    assert "in EPISODES" in prompt
    assert '"هل الأعراض موجودة دلوقتي؟"' not in prompt
    assert '"آخر مرة حصلت كانت إمتى؟"' in prompt


@pytest.mark.parametrize("message", [ARABIC_REMOTE, "عندي تنميل في دراعي", "عندي صداع"])
def test_recurrent_neuro_instruction_not_added_otherwise(message):
    assert "in EPISODES" not in system_prompt_for(message)


# --- Canonical ids --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("alias", "canonical"),
    [
        ("arm_numbness", "numbness"),
        ("numbness_in_arm", "numbness"),
        ("recurrent_numbness", "numbness"),
        ("trouble_speaking", "speech_difficulty"),
        ("difficulty_talking", "speech_difficulty"),
        ("speech_heaviness", "speech_difficulty"),
        ("trouble_understanding_speech", "speech_difficulty"),
    ],
)
def test_canonical_ids(alias, canonical):
    assert canonical_symptom_id(alias) == canonical


def test_full_guard_pipeline_keeps_canonical_ids():
    preprocessed = preprocess_request(AIRequest(request_id="r", message=ENGLISH_RECURRENT))
    output = AIModelOutput.model_validate(
        model_output(
            medical_analysis={
                "symptoms": [
                    {"id": "arm_numbness", "original_text": "arm numbness"},
                    {"id": "trouble_speaking", "original_text": "trouble speaking"},
                ],
                "duration": None,
                "urgency": "high",
                "emergency": False,
            }
        )
    )
    ids = [s.id for s in guard_model_output(output, preprocessed).medical_analysis.symptoms]
    assert ids == ["numbness", "speech_difficulty"]
