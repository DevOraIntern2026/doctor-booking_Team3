"""Recurrent and current chest pain: detection, per-turn instructions and filler removal."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import remove_chest_pain_filler
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_current_severe_chest_pain, is_recurrent_chest_pain
from tests.fakes import model_output

client = TestClient(app)

RECURRENT = "بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي"
SEVERE_NOW = "عندي ألم شديد في الصدر دلوقتي"
SEVERE_CHEST_WALL = "عندي ألم شديد في صدري لما بضغط عليه من ساعة ما اتخبطت"
NOT_NOW = "بيجيلي ألم في الصدر على فترات، بس مش موجود دلوقتي"


@pytest.mark.parametrize(
    "message", [RECURRENT, NOT_NOW, "My chest pain comes and goes for months", "I get chest pain from time to time"]
)
def test_recurrent_chest_pain_detected(message):
    assert is_recurrent_chest_pain(message)


@pytest.mark.parametrize(
    "message",
    [
        SEVERE_NOW,
        "عندي ألم مستمر في الصدر بقالي خمس سنين",  # continuous, not recurrent wording
        "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم",  # resolved
        "بيجيلي ألم في الصدر وعرق ومش قادر آخد نفسي",  # emergency
        "بيجيلي صداع على فترات",  # not chest pain
    ],
)
def test_other_messages_are_not_recurrent_chest_pain(message):
    assert not is_recurrent_chest_pain(message)


# --- Safety pre-check is unchanged ----------------------------------------------------


def test_severe_chest_pain_now_is_an_emergency():
    # Changed 2026-10-31 (acute chest pain review): severe chest pain now, with no chest-wall cause,
    # gets the emergency short-circuit instead of a "high" model answer. See test_acute_chest_pain.py.
    result = assess_safety(SEVERE_NOW)
    assert result.risk_level == "critical"
    assert {"severe_chest_pain", "acute_chest_pain"} <= set(result.matched_signals)
    assert not is_current_severe_chest_pain(SEVERE_NOW)
    # Severe pain with a chest-wall cause stays "high" and is answered by the model.
    assert is_current_severe_chest_pain(SEVERE_CHEST_WALL)
    assert assess_safety(SEVERE_CHEST_WALL).risk_level == "high"


def test_recurrent_chest_pain_is_medium_not_emergency():
    for message in (RECURRENT, NOT_NOW):
        result = assess_safety(message)
        assert result.risk_level == "medium"
        assert result.emergency_detected is False


def test_recurrent_chest_pain_with_warning_signs_still_short_circuits(fake_model):
    body = client.post(
        "/chat", json={"request_id": "r", "message": "بيجيلي ألم في الصدر وعرق ومش قادر آخد نفسي"}
    ).json()
    assert body["medical"]["emergency"] is True
    assert body["medical"]["urgency"] == "critical"
    assert fake_model.calls == []


# --- Per-turn instructions ------------------------------------------------------------


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


@pytest.mark.parametrize(
    ("message", "present", "absent"),
    [
        (RECURRENT, "هل الألم موجود دلوقتي، أم يأتي على فترات؟", "Is the pain happening right now"),
        ("My chest pain comes and goes for months", "Is the pain happening right now", "هل الألم موجود دلوقتي"),
    ],
)
def test_recurrent_instruction_added_in_the_response_language(message, present, absent):
    prompt = system_prompt_for(message)
    assert "chest pain that keeps coming back in episodes" in prompt
    assert 'emergency=false, urgency="medium"' in prompt
    assert 'specialty_id="cardiology"' in prompt
    assert present in prompt and absent not in prompt


def test_severe_now_instruction_added():
    # Severe pain the pre-check does not short-circuit (since 2026-10-31: only with a chest-wall cause).
    prompt = system_prompt_for(SEVERE_CHEST_WALL)
    assert "severe chest pain happening now" in prompt
    assert "لا تقُد السيارة بنفسك" in prompt
    assert "chest pain that keeps coming back" not in prompt


@pytest.mark.parametrize("message", ["عندي صداع جامد من امبارح", "I have stomach pain", "عندي ألم مستمر في الصدر بقالي خمس سنين"])
def test_no_chest_pain_instruction_for_other_messages(message):
    prompt = system_prompt_for(message)
    assert "keeps coming back in episodes" not in prompt
    assert "severe chest pain happening now" not in prompt


def test_static_prompt_does_not_quote_the_unwanted_wording():
    # The model copies quoted "do not write X" phrases, so they are left out of the prompt.
    for phrase in ("وينتشر حتى الآن", "هل يوجد تغير في ضغطك", "يُعالج غالبًا من قبل طبيب القلب"):
        assert phrase not in MEDICAL_SYSTEM_PROMPT
        assert phrase not in system_prompt_for(RECURRENT)


# --- Filler guard ---------------------------------------------------------------------


def filler_chest_answer() -> dict:
    return model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "أنت تصف ألمًا في الصدر يتكرر.",
            "explanation": "ألم الصدر له أسباب كثيرة محتملة.",
            "advice": [
                "اشرب ماء كافٍ.",
                "حاول أن تنام جيدًا.",
                "راقب الطقس.",
                "سجّل متى تحدث النوبات وكم تستمر كل نوبة.",
                "رتّب لزيارة طبيب لتقييم ألم الصدر المتكرر.",
            ],
            "red_flags": [
                "تغير في لون الوجه.",
                "تقلبات في الضغط.",
                "صعوبة في المشي أو التوازن.",
                "ضيق في التنفس.",
                "ألم يمتد إلى الذراع أو الفك.",
            ],
            "when_to_seek_care": "راجع طبيبًا لتقييم الألم المتكرر.",
        },
        medical_analysis={
            "symptoms": [{"id": "chest_pain", "original_text": "ألم في الصدر"}],
            "duration": None,
            "urgency": "medium",
            "emergency": False,
        },
        recommendation={"doctor_needed": True, "specialty_id": "cardiology", "specialty_reason": "تقييم القلب."},
    )


@pytest.mark.parametrize("message", [RECURRENT, NOT_NOW])
def test_chat_removes_chest_pain_filler(fake_model, message):
    fake_model.response = filler_chest_answer()
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert body["content"]["advice"] == [
        "سجّل متى تحدث النوبات وكم تستمر كل نوبة.",
        "رتّب لزيارة طبيب لتقييم ألم الصدر المتكرر.",
    ]
    assert body["content"]["red_flags"] == ["ضيق في التنفس.", "ألم يمتد إلى الذراع أو الفك."]
    assert body["medical"]["urgency"] == "medium"
    assert body["specialty"]["id"] == "cardiology"


def test_filler_guard_ignores_other_symptoms():
    output = AIModelOutput.model_validate(filler_chest_answer())
    assert remove_chest_pain_filler(output, "عندي صداع جامد من امبارح") == output


def test_vague_word_next_to_a_real_warning_sign_is_kept():
    payload = filler_chest_answer()
    payload["content"]["red_flags"] = ["دوخة أو تقلبات في الضغط مع ضيق في التنفس."]
    guarded = remove_chest_pain_filler(AIModelOutput.model_validate(payload), RECURRENT)
    assert guarded.content.red_flags == payload["content"]["red_flags"]
