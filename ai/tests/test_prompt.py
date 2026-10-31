from typing import get_args

from app.config import settings
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import SpecialtyID
from app.schemas.request import AIRequest
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages, response_language_for

RAW_PII = ("01012345678", "mahmoud@example.com", "29001011234567", "+201112345678")


def build(**overrides) -> list[dict[str, str]]:
    data = {
        "request_id": "req_1",
        "message": "My phone is 01012345678 and email mahmoud@example.com. I have a headache.",
        "history": [
            {"role": "user", "content": "My ID is 29001011234567"},
            {"role": "assistant", "content": "I will not store it. How can I help?"},
            {"role": "user", "content": "رقمي التاني +201112345678"},
        ],
        "location": {"latitude": 31.2156, "longitude": 29.9553, "city": "Alexandria", "area": "Smouha"},
    }
    data.update(overrides)
    return build_model_messages(preprocess_request(AIRequest.model_validate(data)))


def test_structure_system_then_history_then_current_message():
    messages = build()
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user", "user"]
    assert messages[0]["content"].startswith(MEDICAL_SYSTEM_PROMPT)
    assert messages[-1]["content"] == "My phone is [PHONE] and email [EMAIL]. I have a headache."
    assert all(set(m) == {"role", "content"} for m in messages)


def test_response_language_set_from_message_script():
    assert response_language_for("I have a headache") == "en"
    assert response_language_for("عندي صداع") == "ar"
    assert response_language_for("عندي severe headache من امبارح") == "ar"  # mixed -> Arabic base
    english = build(message="I have stomach pain")[0]["content"]
    arabic = build(message="بطني بتوجعني")[0]["content"]
    assert english.endswith('set language.response_language to "en", unless the user explicitly asks for another language.')
    assert 'Write every user-facing text field in Arabic and set language.response_language to "ar"' in arabic


def test_no_raw_pii_in_any_message():
    text = str(build())
    for value in RAW_PII:
        assert value not in text


def test_history_is_sanitized_in_messages():
    messages = build()
    assert messages[1]["content"] == "My ID is [NATIONAL_ID]"
    assert messages[3]["content"] == "رقمي التاني [PHONE]"


def test_location_never_sent_to_model():
    text = str(build())
    for value in ("31.2156", "29.9553", "Alexandria", "Smouha", "latitude", "longitude"):
        assert value not in text


def test_original_message_field_not_used():
    # Only the sanitized message is sent as the user turn.
    messages = build(message="call 01012345678")
    assert messages[-1] == {"role": "user", "content": "call [PHONE]"}


def test_history_limited_to_most_recent_messages(monkeypatch):
    monkeypatch.setattr(settings, "MAX_HISTORY_MESSAGES", 2)
    history = [{"role": "user", "content": f"message {i}"} for i in range(5)]
    messages = build(history=history)
    assert [m["content"] for m in messages[1:-1]] == ["message 3", "message 4"]


def test_history_can_be_disabled(monkeypatch):
    monkeypatch.setattr(settings, "MAX_HISTORY_MESSAGES", 0)
    assert [m["role"] for m in build()] == ["system", "user"]


def test_system_prompt_lists_every_allowed_specialty():
    for specialty in get_args(SpecialtyID):
        assert specialty in MEDICAL_SYSTEM_PROMPT


def test_system_prompt_contains_core_rules():
    prompt = MEDICAL_SYSTEM_PROMPT
    for phrase in (
        "Egyptian Arabic",
        "never give a confirmed diagnosis",
        "Never state a diagnosis",
        "never give or\n   invent doses",
        "Never write doctor names",
        "[PHONE]",
        "local\n   emergency services",
        "مش قادر آخد نفسي",
        "response_language",
        "use doctor_search, also when\nthe message describes symptoms too",
        "Never ask for information the user already gave",
        "Never use ordinary triggers, exposures,\n  risk factors or diagnostic clues as red flags",
        "Never recommend supplements, probiotics",
        "never a possible diagnosis",
        "Ordinary vomiting by itself is not a red flag",
        "Unexplained weight\n  loss needs a medical evaluation, not an emergency visit by itself",
        "استشر طبيب الجهاز الهضمي",
        "اشرب ماء",
        "حاول الحصول\n  على نوم وراحة كافيين",
    ):
        assert phrase in prompt


def test_system_prompt_contains_headache_rules():
    prompt = MEDICAL_SYSTEM_PROMPT
    for phrase in (
        "11. Headache",
        "lack of sleep, dehydration,\n     stress, skipped meals, a viral illness or eye strain",
        "name only broad, everyday factors",
        "new weakness or numbness on one side",
        "high fever with a\n     stiff neck",
        "there is no fixed time\n     limit for every headache",
        "Advice and when_to_seek_care contain no number of hours or days",
        "different from the user's usual headaches",
        "Do not ask how often they\n     get headaches",
        "هل بدأ الصداع فجأة أم تدريجيًا؟",
        "Dizziness, shortness of breath",
    ):
        assert phrase in prompt
