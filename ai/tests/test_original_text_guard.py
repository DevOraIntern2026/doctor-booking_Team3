import importlib

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.model_service import generate_medical_response
from app.services.output_guard import guard_model_output, verify_original_text
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import detect_language
from tests.fakes import FakeOllamaClient, model_output

client = TestClient(app)


def output_with_symptoms(*pairs: tuple[str, str | None]) -> AIModelOutput:
    symptoms = [{"id": symptom_id, "original_text": text} for symptom_id, text in pairs]
    payload = model_output()
    payload["medical_analysis"] = {**payload["medical_analysis"], "symptoms": symptoms}
    return AIModelOutput.model_validate(payload)


def verified(output: AIModelOutput, *user_texts: str) -> list[str | None]:
    guarded = verify_original_text(output, list(user_texts))
    return [symptom.original_text for symptom in guarded.medical_analysis.symptoms]


# --- Verification -------------------------------------------------------------------


def test_exact_english_wording_kept():
    output = output_with_symptoms(("abdominal_pain", "stomach pain"), ("bloating", "bloating"))
    assert verified(output, "I have stomach pain and bloating after eating") == ["stomach pain", "bloating"]


def test_exact_arabic_wording_kept():
    output = output_with_symptoms(("abdominal_pain", "وجع في بطني"), ("bloating", "انتفاخ"))
    assert verified(output, "عندي وجع في بطني وانتفاخ بعد الأكل") == ["وجع في بطني", "انتفاخ"]


def test_mixed_language_wording_kept():
    output = output_with_symptoms(("headache", "severe headache"))
    assert verified(output, "عندي severe headache من امبارح") == ["severe headache"]


def test_invented_paraphrase_becomes_none():
    # The real qwen3:4b failure: the user wrote "severe headache", the model returned "دَماغي وجع".
    output = output_with_symptoms(("headache", "دَماغي وجع"))
    guarded = verify_original_text(output, ["عندي severe headache من امبارح"])
    symptom = guarded.medical_analysis.symptoms[0]
    assert symptom.original_text is None
    assert symptom.id == "headache"  # the structured concept is kept for routing


def test_translation_is_not_accepted():
    output = output_with_symptoms(("abdominal_pain", "abdominal pain"))
    assert verified(output, "عندي وجع في بطني") == [None]


def test_harmless_differences_return_the_users_exact_text():
    output = output_with_symptoms(
        ("abdominal_pain", "Stomach  Pain"),  # case and whitespace
        ("bloating", "انتفاخ  جامد"),  # whitespace
        ("headache", "دَماغي بتوجعني"),  # diacritics added by the model
        ("vomiting", "الاكل"),  # alef variant
    )
    assert verified(output, "I have stomach pain, دماغي بتوجعني بعد الأكل وانتفاخ جامد") == [
        "stomach pain",
        "انتفاخ جامد",
        "دماغي بتوجعني",
        "الأكل",
    ]


def test_surrounding_quotes_and_punctuation_ignored():
    output = output_with_symptoms(("cough", '"coughing".'))
    assert verified(output, "I've been coughing for five days") == ["coughing"]


def test_partial_word_is_not_accepted():
    output = output_with_symptoms(("headache", "ache"))
    assert verified(output, "I have a headache") == [None]


def test_attached_arabic_proclitic_allowed():
    output = output_with_symptoms(("abdominal_pain", "وجع في بطني"))
    assert verified(output, "عندي صداع ووجع في بطني") == ["وجع في بطني"]


@pytest.mark.parametrize(
    ("message", "candidate", "expected"),
    [
        ("اخد ايه للصداع؟", "صداع", "صداع"),  # lam + article
        ("وجع بعد الأكل", "أكل", "أكل"),  # article
        ("مشكلة وبالصداع", "صداع", "صداع"),  # و + ب + article
    ],
)
def test_attached_arabic_prefixes_allowed(message, candidate, expected):
    assert verified(output_with_symptoms(("x", candidate)), message) == [expected]


def test_non_prefix_letters_still_block_partial_words():
    # "داع" inside "صداع" does not start a word ("ص" is not a prefix).
    assert verified(output_with_symptoms(("x", "داع")), "عندي صداع") == [None]


def test_symptom_from_user_history_is_verified():
    request = AIRequest.model_validate(
        {
            "request_id": "r",
            "message": "and now it got worse",
            "history": [
                {"role": "user", "content": "I have a sore throat, call me on 01012345678"},
                {"role": "assistant", "content": "Do you have a fever? I mention chills here."},
            ],
        }
    )
    output = output_with_symptoms(("sore_throat", "sore throat"), ("chills", "chills"))
    guarded = guard_model_output(output, preprocess_request(request))
    # From the user's history: kept. Only in the assistant's message: not the user's wording.
    assert [s.original_text for s in guarded.medical_analysis.symptoms] == ["sore throat", None]


def test_original_text_cannot_reveal_redacted_pii():
    request = AIRequest(request_id="r", message="my phone is 01012345678 and I have a cough")
    output = output_with_symptoms(("cough", "01012345678 and I have a cough"))
    guarded = guard_model_output(output, preprocess_request(request))
    assert guarded.medical_analysis.symptoms[0].original_text is None


def test_null_original_text_stays_null():
    output = output_with_symptoms(("cough", None))
    assert verified(output, "I have a cough") == [None]


# --- Language detection -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("I have a headache", "en"),
        ("عندي صداع", "ar"),
        ("عندي severe headache من امبارح", "mixed"),
        ("رقمي [PHONE] ومش قادر أتنفس", "ar"),  # placeholders are not English words
        ("my ID is [NATIONAL_ID]", "en"),
    ],
)
def test_detect_language(message, expected):
    assert detect_language(message) == expected


def test_guard_sets_detected_language_from_message():
    request = AIRequest(request_id="r", message="عندي severe headache من امبارح")
    output = AIModelOutput.model_validate(model_output(language={"detected": "ar", "response_language": "ar"}))
    guarded = guard_model_output(output, preprocess_request(request))
    assert guarded.language.detected == "mixed"
    assert guarded.language.response_language == "ar"  # left as generated


# --- Through /chat --------------------------------------------------------------------


def test_chat_replaces_invented_original_text(fake_model):
    payload = model_output()
    payload["medical_analysis"]["symptoms"] = [
        {"id": "headache", "original_text": "دَماغي وجع"},
        {"id": "headache_severity", "original_text": "severe headache"},
    ]
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": "عندي severe headache من امبارح"}).json()
    assert body["medical"]["symptoms"] == [
        {"id": "headache", "original_text": None},
        {"id": "headache_severity", "original_text": "severe headache"},
    ]


def test_chat_still_applies_dose_guard(fake_model):
    payload = model_output(intent="medication_question")
    payload["content"]["advice"] = ["Take 400 mg every 6 hours.", "Ask your pharmacist."]
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": "What can I take for a headache?"}).json()
    assert body["content"]["advice"] == ["Ask your pharmacist."]


def test_no_doctor_details_in_schema_or_response(fake_model):
    schema = str(AIModelOutput.model_json_schema()).lower()
    for field in ("doctor_id", "rating", "reviews", "distance", "available", "\"name\""):
        assert field not in schema
    body = client.post("/chat", json={"request_id": "r", "message": "I need a skin doctor"}).json()
    assert body["recommended_doctors"] == []


# --- Model configuration ----------------------------------------------------------------


def test_model_name_read_from_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M")
    try:
        assert importlib.reload(settings).OLLAMA_MODEL == "qwen3:4b-instruct-2507-q4_K_M"
    finally:
        monkeypatch.delenv("OLLAMA_MODEL")
        importlib.reload(settings)


def test_model_service_uses_configured_model(monkeypatch):
    monkeypatch.setattr(settings, "OLLAMA_MODEL", "some-other-model:tag")
    fake = FakeOllamaClient()
    generate_medical_response([{"role": "user", "content": "hi"}], fake)
    assert fake.calls[0]["model"] == "some-other-model:tag"


@pytest.mark.parametrize("name", ["OLLAMA_HOST", "MODEL_TEMPERATURE", "MODEL_CONTEXT_TOKENS"])
def test_other_settings_have_defaults(name):
    assert getattr(settings, name) is not None
