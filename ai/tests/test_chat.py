import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.doctor import Doctor, DoctorLocation, DoctorsAPIResponse
from app.schemas.model_output import FollowUp, MedicalAnalysis, MedicalContent
from app.schemas.request import AIRequest, ConversationMessage
from app.schemas.response import FinalAIResponse
from tests.fakes import arabic_model_output

client = TestClient(app)


def make_payload(**overrides) -> dict:
    payload = {
        "request_id": "req_001",
        "user_id": "user_123",
        "conversation_id": "conv_55",
        "message": "I have stomach pain after eating",
        "history": [],
    }
    payload.update(overrides)
    return payload


def make_final_response() -> FinalAIResponse:
    return FinalAIResponse(
        request_id="req_001",
        status="success",
        intent="symptom_query",
        language="en",
        content=MedicalContent(summary="s", explanation="e"),
        medical=MedicalAnalysis(urgency="low", emergency=False),
        follow_up=FollowUp(needed=False),
    )


# --- Endpoints ---


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_english_request():
    response = client.post("/chat", json=make_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["request_id"] == "req_001"
    assert body["status"] == "success"
    assert body["intent"] == "symptom_query"
    assert body["language"] == "en"
    assert body["content"]["summary"]
    assert body["content"]["explanation"]
    assert body["medical"] == {
        "symptoms": [],
        "duration": None,
        "urgency": "low",
        "emergency": False,
    }
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []


def test_chat_arabic_request(fake_model):
    # Phase 3: the response comes from the (faked) model instead of the Phase 1 mock.
    fake_model.response = arabic_model_output()
    payload = make_payload(
        message="عندي وجع في بطني بعد الأكل وانتفاخ",
        location={
            "latitude": 31.2156,
            "longitude": 29.9553,
            "city": "Alexandria",
            "area": "Smouha",
        },
    )
    response = client.post("/chat", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "symptom_query"
    assert body["language"] == "ar"
    assert body["content"]["summary"] == arabic_model_output()["content"]["summary"]
    assert body["recommended_doctors"] == []


# --- Request validation ---


def test_empty_message_rejected():
    response = client.post("/chat", json=make_payload(message=""))
    assert response.status_code == 422


def test_whitespace_only_message_rejected():
    response = client.post("/chat", json=make_payload(message="   \n\t  "))
    assert response.status_code == 422


def test_message_over_5000_chars_rejected():
    response = client.post("/chat", json=make_payload(message="a" * 5001))
    assert response.status_code == 422


def test_message_at_5000_chars_accepted():
    response = client.post("/chat", json=make_payload(message="a" * 5000))
    assert response.status_code == 200


def test_message_is_stripped():
    request = AIRequest(request_id="r1", message="  hello  ")
    assert request.message == "hello"


@pytest.mark.parametrize("latitude", [-90.1, 90.1])
def test_invalid_latitude_rejected(latitude):
    response = client.post("/chat", json=make_payload(location={"latitude": latitude}))
    assert response.status_code == 422


@pytest.mark.parametrize("longitude", [-180.1, 180.1])
def test_invalid_longitude_rejected(longitude):
    response = client.post("/chat", json=make_payload(location={"longitude": longitude}))
    assert response.status_code == 422


def test_whitespace_only_history_content_rejected():
    with pytest.raises(ValidationError):
        ConversationMessage(role="user", content="   ")


def test_invalid_history_role_rejected():
    history = [{"role": "system", "content": "hi"}]
    response = client.post("/chat", json=make_payload(history=history))
    assert response.status_code == 422


# --- Doctor validation ---


@pytest.mark.parametrize("rating", [5.1, 6])
def test_rating_above_5_rejected(rating):
    with pytest.raises(ValidationError):
        Doctor(doctor_id="d1", name="Dr. X", specialty_id="gastroenterology", rating=rating)


def test_rating_below_0_rejected():
    with pytest.raises(ValidationError):
        Doctor(doctor_id="d1", name="Dr. X", specialty_id="gastroenterology", rating=-0.1)


def test_negative_consultation_fee_rejected():
    with pytest.raises(ValidationError):
        Doctor(doctor_id="d1", name="Dr. X", specialty_id="gastroenterology", consultation_fee=-1)


def test_valid_doctor_accepted():
    doctor = Doctor(
        doctor_id="d1",
        name="Dr. X",
        specialty_id="gastroenterology",
        rating=5,
        consultation_fee=200,
        location=DoctorLocation(area="Smouha", governorate="Alexandria"),
    )
    assert doctor.rating == 5
    # The filter endpoint cannot confirm bookable slots, so availability stays
    # unknown and is never presented as True.
    assert doctor.available is None


# --- Defaults ---


def test_history_defaults_to_empty_list():
    request = AIRequest(request_id="r1", message="hello")
    assert request.history == []

    payload = make_payload()
    del payload["history"]
    response = client.post("/chat", json=payload)
    assert response.status_code == 200


def test_recommended_doctors_defaults_to_empty_list():
    assert make_final_response().recommended_doctors == []


def test_default_lists_not_shared_between_instances():
    first = AIRequest(request_id="r1", message="hello")
    second = AIRequest(request_id="r2", message="hello")
    first.history.append(ConversationMessage(role="user", content="hi"))
    assert second.history == []

    first_response = make_final_response()
    second_response = make_final_response()
    first_response.recommended_doctors.append(
        Doctor(doctor_id="d1", name="Dr. X", specialty_id="gastroenterology")
    )
    assert second_response.recommended_doctors == []

    first_content = MedicalContent(summary="s", explanation="e")
    second_content = MedicalContent(summary="s", explanation="e")
    first_content.advice.append("rest")
    first_content.red_flags.append("fever")
    assert second_content.advice == []
    assert second_content.red_flags == []

    first_api = DoctorsAPIResponse(success=True)
    second_api = DoctorsAPIResponse(success=True)
    first_api.data.append(Doctor(doctor_id="d1", name="Dr. X", specialty_id="cardiology"))
    assert second_api.data == []


def test_emergency_template_not_mutated_across_requests():
    # Guards against the shared emergency content template leaking state between requests.
    payload = make_payload(message="I can't breathe")
    first = client.post("/chat", json=payload).json()
    second = client.post("/chat", json=payload).json()
    assert first["content"] == second["content"]


# --- Phase 2: preprocessing in /chat ---


def test_chat_critical_english_emergency():
    response = client.post("/chat", json=make_payload(message="I'm unable to breathe"))
    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "medical_emergency"
    assert body["language"] == "en"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["content"]["summary"].startswith(
        "The symptoms described may require immediate medical attention."
    )
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []


def test_chat_critical_arabic_emergency():
    response = client.post("/chat", json=make_payload(message="رقمي 01012345678 ومش قادر أتنفس"))
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "ar"
    assert body["medical"]["urgency"] == "critical"
    assert body["medical"]["emergency"] is True
    assert body["content"]["summary"].startswith("الأعراض المذكورة قد تحتاج إلى رعاية طبية عاجلة.")
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert "01012345678" not in response.text


def test_chat_non_critical_uses_model_with_precheck_urgency_floor(fake_model):
    # The (faked) model says "low"; the pre-check found recurrent chest pain ("medium").
    response = client.post("/chat", json=make_payload(message="I've had mild chest discomfort on and off for months"))
    body = response.json()
    assert len(fake_model.calls) == 1
    assert body["intent"] == "symptom_query"
    assert body["content"]["summary"] == "Stomach pain after meals can have several possible causes."
    assert body["medical"]["urgency"] == "medium"
    assert body["medical"]["emergency"] is False


def test_chat_response_never_contains_pii(fake_model):
    message = "email mahmoud@example.com, phone +201012345678, ID 29001011234567, I have a headache"
    response = client.post("/chat", json=make_payload(message=message))
    assert response.status_code == 200
    sent = str(fake_model.sent_messages)
    for value in ("mahmoud@example.com", "+201012345678", "29001011234567"):
        assert value not in response.text
        assert value not in sent


def test_validation_errors_do_not_echo_input():
    message = "my phone is 01012345678 " + "a" * 5000
    response = client.post("/chat", json=make_payload(message=message, location={"latitude": 999}))
    assert response.status_code == 422
    assert "01012345678" not in response.text
    assert "999" not in response.text
    assert {tuple(error["loc"]) for error in response.json()["detail"]} == {
        ("body", "message"),
        ("body", "location", "latitude"),
    }
