"""A RECENT high-risk episode stays an emergency even when it has just stopped; remote history does not.

Short-circuit tests check two independent spies (the model service and the fake Ollama client).
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.services.safety_service import assess_conversation_safety, assess_safety
from tests.fakes import model_output

client = TestClient(app)

AR_HISTORY = "من شوية كان عندي ألم شديد في الصدر ونازل على دراعي الشمال"
AR_CURRENT = "دلوقتي الألم راح ومفيش أي ألم في الصدر ولا ضيق نفس"
EN_HISTORY = "A little while ago I had severe chest pain spreading to my left arm."
EN_CURRENT = "The pain is gone now and I feel fine."


def chat_request(message: str, history: str | None = None) -> dict:
    turns = []
    if history:
        turns = [
            {"role": "user", "content": history},
            {"role": "assistant", "content": "Please contact emergency services."},
        ]
    return {"request_id": "r", "message": message, "history": turns}


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


def assert_fixed_emergency(body: dict) -> None:
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["content"]["advice"] == []


# --- Recent episode that just resolved -> emergency, model not called -------------------------


@pytest.mark.parametrize(
    ("history", "current"),
    [
        (AR_HISTORY, AR_CURRENT),
        (EN_HISTORY, EN_CURRENT),
        ("عندي ألم شديد في الصدر وعرق بارد", "خلاص بقيت كويس دلوقتي"),
        ("من نص ساعة لساني كان تقيل ودراعي كان منمل", "دلوقتي بقيت كويس"),
        ("I suddenly couldn't speak and my face was drooping", "It went away, I feel fine now."),
    ],
)
def test_recent_high_risk_episode_short_circuits_across_turns(fake_model, model_spy, history, current):
    assert assess_conversation_safety(current, history).emergency_detected is True
    body = client.post("/chat", json=chat_request(current, history)).json()
    assert model_spy == [] and fake_model.calls == []
    assert_fixed_emergency(body)


@pytest.mark.parametrize(
    "message",
    [
        "من شوية كان عندي ألم شديد في الصدر ونازل على دراعي الشمال بس دلوقتي الألم راح",
        "A little while ago I had severe chest pain spreading to my left arm, but it's gone now.",
        "من نص ساعة كان عندي تنميل في دراعي ومش قادر أتكلم كويس بس دلوقتي الأعراض راحت",
        "من نص ساعة لساني كان تقيل ودراعي كان منمل بس دلوقتي بقيت كويس",
        "Earlier today I had sudden weakness on one side of my body and trouble speaking, but it went away.",
    ],
)
def test_recent_resolved_episode_in_one_message_short_circuits(fake_model, model_spy, message):
    assert assess_safety(message).emergency_detected is True
    body = client.post("/chat", json=chat_request(message)).json()
    assert model_spy == [] and fake_model.calls == []
    assert_fixed_emergency(body)


def test_recent_episode_signal_is_reported():
    result = assess_conversation_safety(AR_CURRENT, AR_HISTORY)
    assert result.matched_signals[0] == "recent_high_risk_episode"
    assert "chest_pain_with_warning_signs" in result.matched_signals


# --- Remote history and other contrasts -> model answers ------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "من خمس سنين كان عندي ألم شديد في الصدر بس دلوقتي كويس",
        "I had chest pain five years ago but I feel fine now.",
        "من خمس سنين حصل تنميل في دراعي ومشكلة في الكلام لكن محصلتش تاني",
        "بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي",
    ],
)
def test_remote_or_recurrent_history_calls_the_model(fake_model, model_spy, message):
    assert assess_safety(message).emergency_detected is False
    fake_model.response = model_output()
    body = client.post("/chat", json=chat_request(message)).json()
    assert len(model_spy) == 1 and len(fake_model.calls) == 1
    assert body["medical"]["emergency"] is False


def test_recurrent_absent_chest_pain_stays_outpatient():
    result = assess_safety("بيجيلي ألم في الصدر على فترات بس مش موجود دلوقتي")
    assert result.risk_level == "medium"


@pytest.mark.parametrize(
    ("history", "current"),
    [
        ("من خمس سنين كان عندي ألم شديد في الصدر ونازل على دراعي", "دلوقتي كويس"),  # remote
        ("مش قادر أتنفس", "خلاص بقيت كويس"),  # not in the high-risk-episode list
        ("عندي ألم في صدري من امبارح", "الحمد لله الوجع راح"),  # chest pain without warning signs
        (AR_HISTORY, "روحت الطوارئ وعملوا رسم قلب والدكتور قالي كويس"),  # already evaluated
        (EN_HISTORY, "I went to the ER and the doctor said the ECG was normal."),
    ],
)
def test_no_re_escalation_for_remote_minor_or_already_evaluated(history, current):
    assert assess_conversation_safety(current, history).emergency_detected is False
