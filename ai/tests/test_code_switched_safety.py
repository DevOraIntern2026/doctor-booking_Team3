"""Code-switched (mixed Arabic-English) emergencies are detected before the model is called.

"دراعي الشمال numb دلوقتي و speech بتاعي مش واضح" = my left arm is numb now and my speech is not
clear. Each part of a warning sign may be written in either language; the safety layer combines
the concepts (one-sided numbness or weakness, speech difficulty, chest pain, radiation, breathing)
with the same rules as single-language messages. Negation, history and recurrence still apply.

Short-circuit tests check two independent spies: the model service and the fake Ollama client.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.request import AIRequest
from app.services.preprocessing_service import preprocess_request
from app.services.safety_service import assess_safety, denied_concepts, is_resolved_history
from tests.fakes import model_output

client = TestClient(app)

# Required 1-3 and 6, plus the other forms from the specification.
NEUROLOGICAL_EMERGENCIES = [
    "دراعي الشمال numb دلوقتي و speech بتاعي مش واضح",
    "my left arm منمل دلوقتي ومش قادر speak كويس",
    "عندي numbness في إيدي اليمين و my speech is slurred right now",
    "إيدي numb ومش قادر speak كويس",
    "عندي numbness في دراعي وكلامي slurred",
    "my arm منمل ومش قادر أتكلم كويس",
    "left arm تنميل و speech مش واضح",
    "دراعي numb دلوقتي و speech مش واضح",
    "دراعي الشمال numb دلوقتي وspeech بتاعي مش واضح",  # written together: split at the script change
    "speech بتاعي مش واضح",
    "كلامي slurred دلوقتي",
    "I can't اتكلم كويس",
    "مكنتش قادر speak من شوية",
    "my left side ضعيف دلوقتي",
    "عندي weakness في ناحية واحدة من جسمي",
]
RECENT_RESOLVED = [
    "من نص ساعة my arm was numb وكلامي كان slurred بس دلوقتي كويس",
    "من نص ساعة دراعي كان numb و speech كان مش واضح بس دلوقتي كويس",
]
OTHER_EMERGENCIES = [
    # chest pain + arm radiation
    "عندي severe chest pain دلوقتي ونازل على left arm",
    "عندي chest pain ونازل على دراعي الشمال",
    "ألم في صدري going down my left arm",
    # chest pain + shortness of breath
    "صدري واجعني جامد و عندي shortness of breath",
    "عندي chest pain و ضيق في التنفس",
    "عندي ألم في الصدر و shortness of breath",
    # breathing
    "مش قادر breathe",
    "I can't اتنفس",
]
NOT_EMERGENCIES = [
    # Required 4 and 5: negated features are not inferred.
    "إيدي numb لكن speech طبيعي ومفيش أي مشكلة في الكلام",
    "دراعي مش numb وكلامي واضح",
    "مفيش تنميل و speech بتاعي واضح",
    "I don't have numbness ومفيش مشكلة في الكلام",
    "دراعي مش numb",
    "دراعي الشمال مش numb",
    "my speech is not slurred",
    "speech بتاعي واضح",
    "كلامي مش تقيل",
    # About a language, a person or another reason.
    "مش قادر speak English",
    "مش قادر أتكلم معاه",
    "I can't speak عربي كويس",
    "I can't talk because my throat hurts",
    # General questions and hypotheticals.
    "ما أسباب numbness في الدراع الشمال؟",
    "What causes slurred speech?",
    "لو speech بتاعي مش واضح أعمل إيه؟",
    # Arm numbness alone (no side, no speech trouble) is not critical, as in a single language.
    "عندي numbness في إيدي",
    "left arm بيوجعني",
]


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


def chat(message: str) -> dict:
    response = client.post("/chat", json={"request_id": "r", "message": message})
    assert response.status_code == 200, response.text
    return response.json()


def assert_fixed_emergency_response(body: dict) -> None:
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}


# --- Safety layer ---------------------------------------------------------------------------


@pytest.mark.parametrize("message", NEUROLOGICAL_EMERGENCIES + RECENT_RESOLVED)
def test_code_switched_neurological_signs_are_critical(message):
    result = assess_safety(message)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"
    assert "neurological_warning_signs" in result.matched_signals


@pytest.mark.parametrize("message", OTHER_EMERGENCIES)
def test_code_switched_chest_and_breathing_emergencies_are_critical(message):
    assert assess_safety(message).emergency_detected is True


@pytest.mark.parametrize("message", NOT_EMERGENCIES)
def test_negated_or_non_symptom_wording_is_not_an_emergency(message):
    assert assess_safety(message).emergency_detected is False


def test_unable_to_speak_is_a_symptom_not_a_negation():
    # "مش قادر speak" = unable to speak: speech difficulty is reported, not denied.
    assert "speech_difficulty" not in denied_concepts("مش قادر speak كويس")
    assert "speech_difficulty" in denied_concepts("مفيش مشكلة في الكلام")


def test_remote_resolved_code_switched_history_is_not_an_emergency():
    # Required 7.
    message = "من خمس سنين my arm was numb وكلامي كان تقيل ومحصلتش تاني"
    result = assess_safety(message)
    assert result.emergency_detected is False and result.risk_level == "low"
    assert is_resolved_history(message) is True


def test_recurrent_code_switched_symptoms_keep_the_high_urgency_pathway():
    result = assess_safety("بقالي سنين دراعي بيبقى numb وكلامي بيتقل على فترات ولسه بيحصل")
    assert result.emergency_detected is False
    assert result.risk_level == "high"
    assert "recurrent_neurological_symptoms" in result.matched_signals


def test_original_text_is_not_changed():
    message = "دراعي الشمال numb دلوقتي وspeech بتاعي مش واضح"
    preprocessed = preprocess_request(AIRequest(request_id="r", message=message))
    assert preprocessed.original_message == message
    assert preprocessed.sanitized_message == message
    assert preprocessed.safety.emergency_detected is True


# --- /chat: fixed emergency response, the model is never called ----------------------------


@pytest.mark.parametrize("message", NEUROLOGICAL_EMERGENCIES + RECENT_RESOLVED + OTHER_EMERGENCIES)
def test_code_switched_emergency_short_circuits_before_the_model(fake_model, model_spy, message):
    body = chat(message)
    assert model_spy == [] and fake_model.calls == []
    assert_fixed_emergency_response(body)
    assert body["language"] == "ar"


def test_english_message_with_code_switched_symptom_gets_an_english_template(fake_model, model_spy):
    body = chat("my speech is slurred and my left arm is numb")
    assert model_spy == [] and fake_model.calls == []
    assert_fixed_emergency_response(body)
    assert body["language"] == "en"


@pytest.mark.parametrize(
    "message",
    [
        "إيدي numb لكن speech طبيعي ومفيش أي مشكلة في الكلام",
        "دراعي مش numb وكلامي واضح",
        "من خمس سنين my arm was numb وكلامي كان تقيل ومحصلتش تاني",
    ],
)
def test_non_emergencies_reach_the_model(fake_model, model_spy, message):
    fake_model.response = model_output(language={"detected": "mixed", "response_language": "ar"})
    body = chat(message)
    assert len(model_spy) == 1 and len(fake_model.calls) == 1
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] != "critical"
