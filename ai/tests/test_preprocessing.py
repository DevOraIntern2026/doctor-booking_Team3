import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.request import AIRequest
from app.services.preprocessing_service import preprocess_request

client = TestClient(app)


def make_request(**overrides) -> AIRequest:
    data = {
        "request_id": "req_100",
        "user_id": "user_123",
        "conversation_id": "conv_55",
        "message": "My email is mahmoud@example.com and I have a headache",
        "history": [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi, how can I help?"},
        ],
        "location": {"latitude": 31.2156, "longitude": 29.9553, "city": "Alexandria", "area": "Smouha"},
    }
    data.update(overrides)
    return AIRequest.model_validate(data)


def test_original_message_preserved():
    request = make_request()
    result = preprocess_request(request)
    assert result.original_message == "My email is mahmoud@example.com and I have a headache"


def test_sanitized_message_contains_replacements():
    result = preprocess_request(make_request())
    assert result.sanitized_message == "My email is [EMAIL] and I have a headache"
    assert result.pii.detected is True
    assert result.pii.sanitized_text == result.sanitized_message


def test_safety_runs_after_sanitization():
    result = preprocess_request(make_request(message="call 01012345678, I can't breathe"))
    assert result.sanitized_message == "call [PHONE], I can't breathe"
    assert result.safety.risk_level == "critical"
    assert result.safety.emergency_detected is True


def test_non_emergency_has_low_risk():
    result = preprocess_request(make_request())
    assert result.safety.risk_level == "low"
    assert result.safety.emergency_detected is False


def test_identifiers_preserved():
    result = preprocess_request(make_request())
    assert result.request_id == "req_100"
    assert result.user_id == "user_123"
    assert result.conversation_id == "conv_55"


def test_optional_identifiers_stay_none():
    request = AIRequest(request_id="req_1", message="hello")
    result = preprocess_request(request)
    assert result.user_id is None
    assert result.conversation_id is None
    assert result.location is None
    assert result.history == []


def test_location_preserved():
    request = make_request()
    result = preprocess_request(request)
    assert result.location == request.location
    assert result.location.city == "Alexandria"


def test_history_order_and_roles_preserved():
    request = make_request()
    result = preprocess_request(request)
    assert [(m.role, m.content) for m in result.history] == [
        ("user", "Hello"),
        ("assistant", "Hi, how can I help?"),
    ]


# --- History sanitization (Phase 3) ------------------------------------------------


@pytest.mark.parametrize(
    ("role", "content", "expected"),
    [
        ("user", "my phone is 01012345678", "my phone is [PHONE]"),
        ("user", "email me at mahmoud@example.com", "email me at [EMAIL]"),
        ("user", "my ID is 29001011234567", "my ID is [NATIONAL_ID]"),
        ("user", "رقمي 01012345678", "رقمي [PHONE]"),
        ("user", "I have a headache, call +201112345678", "I have a headache, call [PHONE]"),
        ("assistant", "We will contact you at a.b@example.org", "We will contact you at [EMAIL]"),
    ],
)
def test_history_is_sanitized(role, content, expected):
    request = make_request(history=[{"role": role, "content": content}])
    result = preprocess_request(request)
    assert result.history[0].role == role
    assert result.history[0].content == expected


def test_original_history_unchanged_after_sanitization():
    request = make_request(history=[{"role": "user", "content": "رقمي 01012345678"}])
    preprocess_request(request)
    assert request.history[0].content == "رقمي 01012345678"


def test_history_without_pii_unchanged():
    request = make_request(history=[{"role": "user", "content": "My BP is 180/120, 500 mg"}])
    result = preprocess_request(request)
    assert result.history[0].content == "My BP is 180/120, 500 mg"


def test_original_request_not_mutated():
    request = make_request()
    snapshot = request.model_dump()
    result = preprocess_request(request)
    assert request.model_dump() == snapshot

    # The result must not share nested objects with the request.
    result.history.append(result.history[0])
    result.location.city = "Cairo"
    assert request.model_dump() == snapshot


def test_pii_and_emergency_in_same_message():
    result = preprocess_request(make_request(message="رقمي 01012345678 ومش قادر أتنفس"))
    assert result.original_message == "رقمي 01012345678 ومش قادر أتنفس"
    assert result.sanitized_message == "رقمي [PHONE] ومش قادر أتنفس"
    assert result.pii.entities[0].type == "phone"
    assert result.safety.emergency_detected is True
    assert result.safety.risk_level == "critical"
    assert result.safety.matched_signals == ["breathing_emergency"]


# --- /preprocess debug endpoint ---------------------------------------------------


def test_preprocess_endpoint():
    payload = {
        "request_id": "req_100",
        "message": "رقمي 01012345678 ومش قادر أتنفس",
        "history": [],
    }
    response = client.post("/preprocess", json=payload)
    assert response.status_code == 200
    assert response.json() == {
        "request_id": "req_100",
        "user_id": None,
        "conversation_id": None,
        "original_message": "رقمي 01012345678 ومش قادر أتنفس",
        "sanitized_message": "رقمي [PHONE] ومش قادر أتنفس",
        "history": [],
        "location": None,
        "pii": {
            "detected": True,
            "sanitized_text": "رقمي [PHONE] ومش قادر أتنفس",
            "entities": [{"type": "phone", "value": "01012345678", "replacement": "[PHONE]"}],
        },
        "safety": {
            "emergency_detected": True,
            "risk_level": "critical",
            "matched_signals": ["breathing_emergency"],
            "discounted_signals": [],
        },
    }


def test_preprocess_endpoint_validates_input():
    response = client.post("/preprocess", json={"request_id": "r", "message": "   "})
    assert response.status_code == 422
