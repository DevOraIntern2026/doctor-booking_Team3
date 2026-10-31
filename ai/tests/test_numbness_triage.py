"""Numbness triage: clear emergencies short-circuit, benign context is not over-escalated, ambiguous
numbness gets targeted triage questions, and the next turn is judged together with the history.

Four pathways (see safety_service.numbness_triage):
1. emergency pattern (numbness + speech difficulty, one-sided weakness, half-body numbness) -> fixed
   emergency response, the model is never called
2. benign position trigger + improving + nothing else -> low urgency, no specialty, no questions
3. isolated numbness -> targeted triage questions, no specialty yet
4. unexplained / not improving / sudden -> not dismissed, medical assessment

Short-circuit tests check two independent spies: the model service and the fake Ollama client.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.prompts.medical_system_prompt import NUMBNESS_TRIAGE_QUESTIONS
from app.schemas.request import AIRequest
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import (
    affirmed_concepts,
    assess_conversation_safety,
    assess_safety,
    denied_concepts,
    is_resolved_history,
    numbness_triage,
)
from tests.fakes import model_output

client = TestClient(app)
Q = NUMBNESS_TRIAGE_QUESTIONS


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


def chat(message: str, history: list[str] | None = None) -> dict:
    turns = []
    for text in history or []:
        turns += [{"role": "user", "content": text}, {"role": "assistant", "content": "التنميل بدأ فجأة ولا تدريجي؟"}]
    response = client.post("/chat", json={"request_id": "r", "message": message, "history": turns})
    assert response.status_code == 200, response.text
    return response.json()


def assert_short_circuit(body: dict, model_spy: list, fake_model) -> None:
    # Qwen/Ollama call count = 0.
    assert model_spy == [] and fake_model.calls == []
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}


def careless_answer(*symptoms: tuple[str, str], language: str = "ar") -> dict:
    """A model answer with everything triage must not do: a stroke diagnosis, an invented cause,
    lifestyle filler, neurology routing, a long red-flag list and irrelevant questions."""
    arabic = language == "ar"
    return model_output(
        language={"detected": language, "response_language": language},
        content={
            "summary": (
                "التنميل غالبًا بسبب النوم على الذراع. قد يكون علامة على جلطة."
                if arabic else "The numbness is probably due to sleeping on your arm. It could be a stroke."
            ),
            "explanation": (
                "التنميل له أسباب كثيرة ويحتاج أحيانًا إلى تقييم." if arabic else "Numbness has many possible causes."
            ),
            "advice": ["اشرب كمية كافية من الماء.", "حرّك الذراع برفق."] if arabic else ["Drink water.", "Move the arm gently."],
            "red_flags": (
                ["ضعف مفاجئ.", "صعوبة في الكلام.", "اعوجاج الوجه.", "تغير في الرؤية.", "فقدان التوازن."]
                if arabic else ["Sudden weakness.", "Trouble speaking.", "Face drooping.", "Vision change.", "Loss of balance."]
            ),
            "when_to_seek_care": "انتظر لترى إذا تحسن." if arabic else "Wait and see if it improves.",
        },
        medical_analysis={
            "symptoms": [{"id": i, "original_text": t} for i, t in symptoms],
            "duration": None,
            "urgency": "low",
            "emergency": False,
        },
        follow_up={
            "needed": True,
            "questions": ["هل تعاني من التوتر؟", "هل تشرب ماء كفاية؟"] if arabic else ["Are you stressed?"],
        },
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "التنميل من اختصاص الأعصاب."},
    )


# --- Numbness regression matrix: safety layer and triage state -----------------------------------

MATRIX = [
    # (message, emergency, triage state)
    ("نمت على دراعي وصحيت لقيته منمل وبعد دقايق بدأ يفك", False, "benign_positional"),  # 1
    ("كنت متكي على إيدي فترة طويلة وبعدها تنملت وبدأت تتحسن", False, "benign_positional"),  # 2
    ("نمت على دراعي وصحيت منمل بس بقاله وقت ومش بيتحسن", False, "positional_not_improving"),  # 3
    ("دراعي منمل", False, "isolated"),  # 4
    ("فجأة دراعي الشمال منمل ومش عارف السبب", False, "unexplained"),  # 5
    ("دراعي منمل ومش قادر أتكلم", True, None),  # 6
    ("من نص ساعة دراعي نمل وكلامي اتلخبط وبعدها راح", True, None),  # 7
    ("من خمس سنين دراعي نمل مرة ومحصلتش تاني", False, None),  # 8 remote history
    ("بقالي سنين دراعي بينمل وكلامي بيتقل على فترات", False, None),  # 9 recurrent pathway
    ("دراعي مش numb", False, None),  # 10 absent
    ("مش حاسس بأي تنميل", False, None),  # 11 absent
    ("مش حاسس بدراعي", False, "isolated"),  # 12 sensory loss present
    ("My arm is numb", False, "isolated"),  # 13
    ("I slept on my arm and it is already getting better", False, "benign_positional"),  # 14
    ("My arm is numb and my speech is slurred", True, None),  # 15
]


@pytest.mark.parametrize(("message", "emergency", "state"), MATRIX)
def test_numbness_matrix(message, emergency, state):
    assert assess_safety(message).emergency_detected is emergency
    assert numbness_triage([message]) == state


def test_matrix_details():
    assert is_resolved_history("من خمس سنين دراعي نمل مرة ومحصلتش تاني") is True  # 8
    assert "recurrent_neurological_symptoms" in assess_safety("بقالي سنين دراعي بينمل وكلامي بيتقل على فترات").matched_signals  # 9
    assert denied_concepts("دراعي مش numb") == {"numbness"}  # 10
    assert denied_concepts("مش حاسس بأي تنميل") == {"numbness"}  # 11
    assert affirmed_concepts("مش حاسس بدراعي") == {"numbness"}  # 12


# --- Deterministic rule audit ---------------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "دراعي الشمال منمل",
        "my left arm is numb",
        "فجأة دراعي الشمال منمل دلوقتي ومش عارف السبب",
        "إيدي الشمال نملت من شوية بس دلوقتي كويس",
        "left arm تنميل",
    ],
)
def test_one_sided_limb_numbness_alone_is_high_not_an_emergency(message):
    result = assess_safety(message)
    assert result.emergency_detected is False
    assert result.risk_level == "high"
    assert result.matched_signals == ["one_sided_numbness"]


@pytest.mark.parametrize(
    "message",
    ["نمت على دراعي الشمال وصحيت منمل وبدأ يفك", "I slept on my left arm and the numbness is getting better"],
)
def test_one_sided_limb_numbness_with_benign_position_context_is_low(message):
    assert assess_safety(message).risk_level == "low"
    assert numbness_triage([message]) == "benign_positional"


@pytest.mark.parametrize(
    "message",
    [
        # Still deterministic emergencies (FAST signs and focal combinations).
        "دراعي الشمال منمل ومش قادر أتكلم كويس دلوقتي",
        "دراعي الشمال ضعيف",
        "my left arm is weak",
        "one side of my body is weak",
        "تنميل في نص جسمي",
        "numbness on the left side of my face",
        "his face is drooping",
        "مش قادر أتكلم",
        "دراعي numb ومش قادر أتكلم",
        "من نص ساعة دراعي نمل وكلامي اتلخبط وبعدها راح",
        # Other existing emergency patterns.
        "عندي ألم شديد في الصدر ونازل على دراعي",
        "severe chest pain ونازل على دراعي",
        "صدري واجعني وعندي shortness of breath",
        "مش قادر أتنفس",
        "ضغطي 190/120 وعندي ألم في صدري",
    ],
)
def test_clear_emergency_patterns_still_short_circuit(fake_model, model_spy, message):
    assert_short_circuit(chat(message), model_spy, fake_model)


# "عندي ألم في الصدر" was here; since 2026-10-31 it is acute chest pain (test_acute_chest_pain.py).
@pytest.mark.parametrize("message", ["ضغطي 180/120", "صدري بيوجعني لما بضغط عليه", "عندي صداع", "عندي سخونية 38.5"])
def test_single_symptoms_are_not_emergencies(message):
    assert assess_safety(message).emergency_detected is False


# --- /chat: triage answers ------------------------------------------------------------------


def test_isolated_numbness_asks_targeted_questions_without_routing(fake_model, model_spy):
    fake_model.response = careless_answer(("numbness", "دراعي منمل"))
    body = chat("دراعي منمل")
    assert len(model_spy) == 1  # not an emergency: the model answers
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "medium"  # neither "safe" nor an emergency yet
    assert body["specialty"] is None
    assert body["follow_up"]["needed"] is True
    assert body["follow_up"]["questions"] == [Q["ar"]["onset"], Q["ar"]["positional"], Q["ar"]["improving"], Q["ar"]["warning"]]
    text = " ".join([body["content"]["summary"], *body["content"]["advice"], body["content"]["when_to_seek_care"]])
    assert "جلطة" not in text  # no diagnosis
    assert "بسبب النوم" not in text  # no invented cause
    assert "الماء" not in text  # no filler
    assert len(body["content"]["red_flags"]) <= 3
    assert body["content"]["when_to_seek_care"].startswith("إذا بدأ التنميل فجأة ومعه ضعف")


def test_isolated_english_numbness(fake_model):
    fake_model.response = careless_answer(("numbness", "My arm is numb"), language="en")
    body = chat("My arm is numb")
    assert body["specialty"] is None and body["medical"]["emergency"] is False
    assert body["follow_up"]["questions"][0] == Q["en"]["onset"]
    assert "stroke" not in body["content"]["summary"].lower()
    assert "probably due to sleeping" not in body["content"]["summary"]


def test_known_position_trigger_is_not_asked_again(fake_model):
    fake_model.response = careless_answer(("numbness", "منمل"))
    body = chat("نمت على دراعي وصحيت منمل")
    assert Q["ar"]["positional"] not in body["follow_up"]["questions"]
    assert Q["ar"]["improving"] in body["follow_up"]["questions"]


def test_benign_positional_numbness_is_low_and_concise(fake_model, model_spy):
    # Case A / Test E.
    fake_model.response = careless_answer(("numbness", "منمل"))
    body = chat("كنت نايم على دراعي وصحيت منمل وبعد دقيقتين بدأ يرجع طبيعي ومفيش أعراض تانية")
    assert len(model_spy) == 1
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "low"
    assert body["specialty"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert "جلطة" not in body["content"]["summary"]
    assert body["content"]["advice"] == ["حرّك الذراع برفق."]
    assert body["content"]["when_to_seek_care"].startswith("إذا لم يختفِ التنميل")


def test_sudden_unexplained_one_sided_numbness_is_high_concern_without_an_invented_cause(fake_model):
    # Case D.
    fake_model.response = careless_answer(("numbness", "دراعي الشمال منمل"))
    body = chat("فجأة دراعي الشمال منمل دلوقتي ومش عارف السبب")
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "high"
    assert "النوم" not in body["content"]["summary"]
    assert body["follow_up"]["questions"][0] == Q["ar"]["warning"]
    assert Q["ar"]["onset"] not in body["follow_up"]["questions"]  # "فجأة" already says it
    assert body["content"]["when_to_seek_care"].startswith("بما أن التنميل بدأ بدون سبب واضح")


def test_positional_but_not_improving_is_not_dismissed(fake_model):
    # Case C.
    fake_model.response = careless_answer(("numbness", "منمل"))
    body = chat("نمت على دراعي وصحيت منمل بس بقاله وقت ومش بيتحسن")
    assert body["medical"]["urgency"] in {"medium", "high"}
    assert body["medical"]["emergency"] is False
    assert body["content"]["when_to_seek_care"].startswith("بما أن التنميل لا يتحسن")
    assert body["follow_up"]["questions"][0] == Q["ar"]["warning"]


# --- Multi-turn triage ----------------------------------------------------------------------


def test_multi_turn_a_benign_positional(fake_model, model_spy):
    fake_model.response = careless_answer(("numbness", "منمل"))
    first = chat("صحيت ودراعي منمل")
    assert first["medical"]["emergency"] is False and first["follow_up"]["needed"] is True
    assert first["follow_up"]["questions"]

    second = chat("كنت نايم عليه وبدأ يفك بعد دقيقتين ومفيش ضعف ولا مشكلة في الكلام", history=["صحيت ودراعي منمل"])
    assert len(model_spy) == 2
    assert second["medical"]["emergency"] is False
    assert second["medical"]["urgency"] == "low"
    assert second["specialty"] is None
    assert second["follow_up"] == {"needed": False, "questions": []}
    assert second["content"]["when_to_seek_care"].startswith("إذا لم يختفِ التنميل")


def test_multi_turn_b_emergency_revealed_in_the_next_turn(fake_model, model_spy):
    fake_model.response = careless_answer(("numbness", "دراعي منمل"))
    chat("دراعي منمل")
    assert len(model_spy) == 1
    body = chat("وكلامي تقيل ومش قادر أتكلم كويس دلوقتي", history=["دراعي منمل"])
    assert len(model_spy) == 1 and len(fake_model.calls) == 1  # no new model call on the second turn
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"
    assert body["follow_up"] == {"needed": False, "questions": []}


def test_multi_turn_b_speech_revealed_without_a_time_word(fake_model, model_spy):
    body = chat("وكمان كلامي متلخبط", history=["دراعي منمل"])
    assert_short_circuit(body, model_spy, fake_model)


def test_multi_turn_c_unexplained_persistent(fake_model):
    fake_model.response = careless_answer(("numbness", "دراعي منمل"))
    body = chat("مش نايم عليه ومش بيتحسن بقاله ساعة", history=["دراعي منمل"])
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "high"  # increased concern
    assert "النوم" not in body["content"]["summary"]  # no invented benign cause
    assert body["content"]["when_to_seek_care"].startswith("بما أن التنميل بدأ بدون سبب واضح أو لا يتحسن")
    # Asks what is still missing, not what was answered.
    assert Q["ar"]["positional"] not in body["follow_up"]["questions"]
    assert Q["ar"]["improving"] not in body["follow_up"]["questions"]
    assert Q["ar"]["warning"] in body["follow_up"]["questions"]


def test_multi_turn_d_clear_emergency_from_the_first_message(fake_model, model_spy):
    assert_short_circuit(chat("دراعي منمل ومش قادر أتكلم كويس"), model_spy, fake_model)


def test_multi_turn_one_sided_then_speech_is_critical():
    result = assess_conversation_safety("ومش قادر أتكلم كويس", "دراعي الشمال منمل")
    assert result.emergency_detected is True


def test_multi_turn_one_sided_then_benign_context_is_not_an_emergency():
    result = assess_conversation_safety("كنت نايم عليه وبدأ يفك", "دراعي الشمال منمل")
    assert result.emergency_detected is False


# --- Prompt instruction -----------------------------------------------------------------------


def system_prompt_for(message: str, history: list[str] | None = None) -> str:
    request = AIRequest(request_id="r", message=message, history=[{"role": "user", "content": t} for t in history or []])
    return build_model_messages(preprocess_request(request))[0]["content"]


def test_isolated_instruction_lists_the_unanswered_questions():
    prompt = system_prompt_for("دراعي منمل")
    assert "not yet enough to judge how urgent it is" in prompt
    assert all(f'"{q}"' in prompt for q in Q["ar"].values())


def test_benign_instruction_for_the_follow_up_turn():
    prompt = system_prompt_for("كنت نايم عليه وبدأ يفك ومفيش أعراض تانية", history=["صحيت ودراعي منمل"])
    assert "says\nthe numbness is improving" in prompt
    assert 'urgency="low"' in prompt


@pytest.mark.parametrize("message", ["عندي صداع", "من خمس سنين دراعي نمل مرة ومحصلتش تاني", "دراعي مش numb"])
def test_no_triage_instruction_otherwise(message):
    prompt = system_prompt_for(message)
    assert "not yet enough to judge how urgent it is" not in prompt
    assert "is improving, with no other neurological sign" not in prompt


# --- Non-medical ----------------------------------------------------------------------------


def test_non_medical_has_no_medical_content(fake_model):
    fake_model.response = model_output(
        intent="non_medical",
        content={
            "summary": "This is outside what I can help with.",
            "explanation": "I can help with health questions.",
            "advice": ["Stay hydrated."],
            "red_flags": ["Chest pain."],
            "when_to_seek_care": "See a doctor if unwell.",
        },
        follow_up={"needed": True, "questions": ["Do you have any symptoms?"]},
    )
    body = chat("Who won the football match?")
    assert body["content"]["advice"] == [] and body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["specialty"] is None and body["medical"]["urgency"] == "low"


# --- Emergency patterns split over several turns --------------------------------------------


def test_chest_pain_pattern_split_over_three_turns_short_circuits(fake_model, model_spy):
    turns = [
        {"role": "user", "content": "عندي ألم في صدري"},
        {"role": "assistant", "content": "من إمتى؟"},
        {"role": "user", "content": "من امبارح"},
        {"role": "assistant", "content": "هل الألم بينتشر؟"},
    ]
    response = client.post("/chat", json={"request_id": "r", "message": "ودلوقتي نازل على دراعي الشمال", "history": turns})
    assert_short_circuit(response.json(), model_spy, fake_model)


def test_an_old_emergency_turn_does_not_make_every_later_turn_critical():
    # The recent-episode rule looks at the previous turn only.
    result = assess_conversation_safety("شكرا، فين أقرب صيدلية؟", "تمام", ["مش قادر أتكلم", "روحت الطوارئ", "تمام"])
    assert result.emergency_detected is False


# --- Word boundaries: no concept inside an unrelated word -----------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "My ID number is [NATIONAL_ID] and my temperature has been 38.5 since yesterday.",
        "I was watching television and got a headache",
        "My phone number changed",
    ],
)
def test_unrelated_words_do_not_start_numbness_triage(message):
    assert numbness_triage([message]) is None
    assert not affirmed_concepts(message) & {"numbness", "vision_change"}
