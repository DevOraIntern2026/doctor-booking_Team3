"""/chat with the model path (Ollama replaced by the fake client from conftest)."""

import httpx
from fastapi.testclient import TestClient
from ollama import ResponseError

from app.main import app
from tests.fakes import arabic_model_output, model_output

client = TestClient(app, raise_server_exceptions=False)


def post(message: str, **extra):
    payload = {"request_id": "req_1", "message": message, **extra}
    return client.post("/chat", json=payload)


# --- Mapping model output to FinalAIResponse ---------------------------------------


def test_english_output_mapped(fake_model):
    response = post("I have stomach pain after eating")
    assert response.status_code == 200
    body = response.json()
    expected = model_output()
    assert body["status"] == "success"
    assert body["intent"] == "symptom_query"
    assert body["language"] == "en"
    assert body["content"] == expected["content"]
    assert body["medical"] == expected["medical_analysis"]
    assert body["follow_up"] == expected["follow_up"]
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert len(fake_model.calls) == 1


def test_arabic_output_and_specialty_mapped(fake_model):
    fake_model.response = arabic_model_output()
    body = post("عندي وجع في بطني وانتفاخ بعد الأكل كل يوم تقريبًا").json()
    assert body["language"] == "ar"
    assert body["medical"]["symptoms"] == [
        {"id": "abdominal_pain", "original_text": "وجع في بطني"},
        {"id": "bloating", "original_text": "انتفاخ"},
    ]
    assert body["follow_up"] == {"needed": True, "questions": ["هل يوجد قيء؟"]}
    assert body["specialty"] == {"id": "gastroenterology", "reason": "الأعراض مرتبطة بالجهاز الهضمي."}
    assert body["recommended_doctors"] == []


def test_doctor_not_needed_means_no_specialty(fake_model):
    fake_model.response = model_output(
        intent="greeting",
        recommendation={"doctor_needed": False, "specialty_id": "cardiology", "specialty_reason": "x"},
    )
    body = post("Hello").json()
    assert body["intent"] == "greeting"
    assert body["specialty"] is None


def test_doctor_search_specialty_only(fake_model):
    fake_model.response = model_output(
        intent="doctor_search",
        recommendation={
            "doctor_needed": True,
            "specialty_id": "dermatology",
            "specialty_reason": "Skin problems are treated by dermatologists.",
        },
    )
    body = post("I need a skin doctor").json()
    assert body["intent"] == "doctor_search"
    assert body["specialty"]["id"] == "dermatology"
    assert body["recommended_doctors"] == []


def test_model_emergency_suppresses_specialty(fake_model):
    fake_model.response = model_output(
        intent="medical_emergency",
        medical_analysis={"symptoms": [], "duration": None, "urgency": "critical", "emergency": True},
        recommendation={"doctor_needed": True, "specialty_id": "cardiology", "specialty_reason": "heart"},
    )
    body = post("something feels very wrong").json()
    assert body["medical"]["emergency"] is True
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []


def test_precheck_raises_but_never_lowers_urgency(fake_model):
    fake_model.response = model_output(
        medical_analysis={"symptoms": [], "duration": None, "urgency": "high", "emergency": False}
    )
    # Pre-check: recurrent chest pain = medium; the model's "high" is kept.
    assert post("my chest hurts a little on and off for months").json()["medical"]["urgency"] == "high"
    # Pre-check: difficulty breathing = high; the model's "low" is raised.
    fake_model.response = model_output()
    assert post("I have difficulty breathing").json()["medical"]["urgency"] == "high"


# --- What the model receives ------------------------------------------------------


def test_history_and_message_sanitized_before_model(fake_model):
    history = [
        {"role": "user", "content": "رقمي 01012345678"},
        {"role": "assistant", "content": "Contact: a.b@example.org"},
        {"role": "user", "content": "ID 29001011234567"},
    ]
    post("My email is mahmoud@example.com, I have a headache", history=history)
    sent = fake_model.sent_messages
    assert [m["content"] for m in sent[1:]] == [
        "رقمي [PHONE]",
        "Contact: [EMAIL]",
        "ID [NATIONAL_ID]",
        "My email is [EMAIL], I have a headache",
    ]
    for value in ("01012345678", "a.b@example.org", "29001011234567", "mahmoud@example.com"):
        assert value not in str(sent)


def test_location_not_sent_to_model(fake_model):
    location = {"latitude": 31.2156, "longitude": 29.9553, "city": "Alexandria", "area": "Smouha"}
    post("I have a headache", location=location)
    sent = str(fake_model.sent_messages)
    for value in ("31.2156", "29.9553", "Alexandria", "Smouha"):
        assert value not in sent


# --- Emergency short-circuit vs. ambiguous mentions ---------------------------------


def test_clear_emergency_short_circuits_without_model(fake_model):
    for message in ("I can't breathe right now.", "مش قادر أتنفس دلوقتي."):
        body = post(message).json()
        assert body["intent"] == "medical_emergency"
        assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "critical", "emergency": True}
        assert body["specialty"] is None
        assert body["recommended_doctors"] == []
    assert fake_model.calls == []


def test_clear_emergency_short_circuits_even_if_model_down(fake_model):
    fake_model.response = ConnectionError("down")
    assert post("I can't breathe").status_code == 200


def test_ambiguous_question_goes_to_model(fake_model):
    fake_model.response = model_output(intent="general_health_question")
    for message in (
        "What causes loss of consciousness?",
        "I don't have difficulty breathing.",
        "I had chest pain five years ago but I'm fine now.",
        "ما أسباب فقدان الوعي؟",
        "معنديش ضيق في التنفس",
        "كان عندي ألم في الصدر من سنين",
    ):
        body = post(message).json()
        assert body["intent"] == "general_health_question", message
        assert body["medical"]["emergency"] is False
        assert body["medical"]["urgency"] == "low"
    assert len(fake_model.calls) == 6


# --- Controlled errors --------------------------------------------------------------


def assert_controlled_error(response, status: int, code: str) -> None:
    assert response.status_code == status
    assert response.json() == {"detail": {"code": code, "message": response.json()["detail"]["message"]}}
    text = response.text
    for leak in ("Traceback", "localhost", "11434", "ollama", "File \"", ".py", "http"):
        assert leak not in text


def test_model_unavailable_returns_503(fake_model):
    fake_model.response = ConnectionError("Failed to connect to Ollama at http://localhost:11434")
    response = post("I have a headache")
    assert_controlled_error(response, 503, "MODEL_UNAVAILABLE")
    assert response.json()["detail"]["message"] == "The local AI model is currently unavailable."


def test_model_not_pulled_returns_503(fake_model):
    fake_model.response = ResponseError("model 'qwen3:4b' not found", 404)
    assert_controlled_error(post("I have a headache"), 503, "MODEL_UNAVAILABLE")


def test_model_timeout_returns_504(fake_model):
    fake_model.response = httpx.ReadTimeout("timed out")
    assert_controlled_error(post("I have a headache"), 504, "MODEL_TIMEOUT")


def test_model_invalid_output_returns_502_without_raw_output(fake_model):
    fake_model.response = '{"intent": "symptom_query", "leak": "01012345678 Dr. Ahmed"'
    response = post("I have a headache")
    assert_controlled_error(response, 502, "MODEL_INVALID_OUTPUT")
    assert "01012345678" not in response.text
    assert "Dr. Ahmed" not in response.text


def test_model_generic_error_returns_502(fake_model):
    fake_model.response = ResponseError("boom at C:\\internal\\path.py", 500)
    assert_controlled_error(post("I have a headache"), 502, "MODEL_ERROR")
