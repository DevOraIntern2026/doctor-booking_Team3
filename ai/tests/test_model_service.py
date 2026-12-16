import httpx
import pytest
from ollama import RequestError, ResponseError
from pydantic import ValidationError

from app.schemas.model_output import AIModelOutput, DoctorRecommendation, MedicalAnalysis
from app.services.model_service import ModelServiceError, generate_medical_response, get_client
from tests.fakes import FakeOllamaClient, arabic_model_output, model_output

MESSAGES = [{"role": "system", "content": "system"}, {"role": "user", "content": "hi"}]


@pytest.fixture
def fake() -> FakeOllamaClient:
    return FakeOllamaClient()


# --- Call parameters ------------------------------------------------------------------


def test_calls_ollama_with_structured_output_settings(fake):
    generate_medical_response(MESSAGES, fake)
    call = fake.calls[0]
    assert call["model"] == "qwen3:4b-instruct-2507-q4_K_M"
    assert call["messages"] == MESSAGES
    assert call["format"] == AIModelOutput.model_json_schema()
    assert call["stream"] is False
    assert call["think"] is False
    assert call["options"]["temperature"] == 0


def test_client_is_reused():
    assert get_client() is get_client()


# --- Valid output ---------------------------------------------------------------------


def test_valid_english_output(fake):
    output = generate_medical_response(MESSAGES, fake)
    assert isinstance(output, AIModelOutput)
    assert output.language.response_language == "en"


def test_valid_arabic_output(fake):
    fake.response = arabic_model_output()
    output = generate_medical_response(MESSAGES, fake)
    assert output.language.detected == "ar"
    assert output.medical_analysis.symptoms[0].id == "abdominal_pain"
    assert output.medical_analysis.symptoms[0].original_text == "وجع في بطني"
    assert output.recommendation.specialty_id == "gastroenterology"


# --- Errors -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "code", "status"),
    [
        (ConnectionError("Failed to connect to Ollama at http://localhost:11434"), "MODEL_UNAVAILABLE", 503),
        (httpx.ConnectTimeout("connect timed out"), "MODEL_UNAVAILABLE", 503),
        (ResponseError("model 'qwen3:4b' not found", 404), "MODEL_UNAVAILABLE", 503),
        (httpx.ReadTimeout("read timed out"), "MODEL_TIMEOUT", 504),
        (ResponseError("internal server error", 500), "MODEL_ERROR", 502),
        (httpx.RemoteProtocolError("server disconnected"), "MODEL_ERROR", 502),
        (RequestError("must provide a model"), "MODEL_ERROR", 502),
    ],
)
def test_client_errors_become_controlled_errors(fake, error, code, status):
    fake.response = error
    with pytest.raises(ModelServiceError) as caught:
        generate_medical_response(MESSAGES, fake)
    assert caught.value.code == code
    assert caught.value.status_code == status
    # Library details are dropped from the exception chain.
    assert caught.value.__cause__ is None
    assert "localhost" not in caught.value.message


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not json at all",
        '{"intent": "symptom_query"',  # truncated
        '{"intent": "symptom_query"}',  # missing required fields
    ],
)
def test_malformed_output_is_invalid(fake, raw):
    fake.response = raw
    with pytest.raises(ModelServiceError) as caught:
        generate_medical_response(MESSAGES, fake)
    assert caught.value.code == "MODEL_INVALID_OUTPUT"
    assert caught.value.status_code == 502


@pytest.mark.parametrize(
    "overrides",
    [
        {"intent": "diagnosis"},  # unknown intent
        {"recommendation": {"doctor_needed": True, "specialty_id": "astrology"}},  # unknown specialty
        {"medical_analysis": {"symptoms": [], "urgency": "low", "emergency": True}},  # contradictory
        {"language": {"detected": "fr", "response_language": "fr"}},
        {"content": {"summary": "", "explanation": "", "advice": [], "red_flags": []}},  # empty answer
        {"recommendation": {"doctor_needed": False}, "content": {"summary": "s", "explanation": "e", "advice": ["a"] * 7}},
    ],
)
def test_pydantic_rejects_invalid_or_contradictory_output(fake, overrides):
    fake.response = model_output(**overrides)
    with pytest.raises(ModelServiceError) as caught:
        generate_medical_response(MESSAGES, fake)
    assert caught.value.code == "MODEL_INVALID_OUTPUT"


def test_invalid_output_error_does_not_contain_raw_output(fake):
    fake.response = '{"secret": "raw model text 01012345678"'
    with pytest.raises(ModelServiceError) as caught:
        generate_medical_response(MESSAGES, fake)
    assert "01012345678" not in str(caught.value)
    assert "01012345678" not in caught.value.message
    assert caught.value.__cause__ is None


# --- Consistency validators -----------------------------------------------------------


def test_doctor_not_needed_drops_specialty():
    recommendation = DoctorRecommendation(
        doctor_needed=False, specialty_id="cardiology", specialty_reason="just in case"
    )
    assert recommendation.specialty_id is None
    assert recommendation.specialty_reason is None


def test_doctor_needed_without_specialty_routes_nowhere():
    # Normalised rather than rejected (2026-10-31): never invent a specialty, never 502.
    recommendation = DoctorRecommendation(doctor_needed=True)
    assert recommendation.doctor_needed is False
    assert recommendation.specialty_id is None


def test_emergency_cannot_be_low_urgency():
    with pytest.raises(ValidationError):
        MedicalAnalysis(urgency="low", emergency=True)
    assert MedicalAnalysis(urgency="high", emergency=True).emergency is True


def test_repeated_and_empty_list_items_dropped(fake):
    payload = model_output(follow_up={"needed": True, "questions": ["Fever?", "Fever?", " "]})
    payload["content"]["advice"] = ["Rest.", "Rest.", "  Rest.  ", "Drink water."]
    fake.response = payload
    output = generate_medical_response(MESSAGES, fake)
    assert output.content.advice == ["Rest.", "Drink water."]
    assert output.follow_up.questions == ["Fever?"]


def test_schema_has_no_diagnosis_field():
    assert "diagnosis" not in str(AIModelOutput.model_json_schema()).lower()


def test_doctor_needed_without_specialty_becomes_no_specialty(fake):
    # The cloud model's answer to "I want a doctor": a doctor is needed, the specialty is
    # unknown, and it asks which one. Rejecting it returned a 502; it is now kept, with no
    # specialty invented.
    fake.response = model_output(recommendation={"doctor_needed": True, "specialty_id": None})
    output = generate_medical_response(MESSAGES, fake)
    assert output.recommendation.doctor_needed is False
    assert output.recommendation.specialty_id is None
