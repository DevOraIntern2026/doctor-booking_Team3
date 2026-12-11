"""Fever: PII removed, medical numbers kept, no fixed thresholds, meaningful red flags."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import guard_fever_answer, remove_fixed_thresholds
from app.services.pii_service import sanitize_pii
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_fever_message
from tests.fakes import model_output

client = TestClient(app)

AR_FEVER = "الرقم القومي بتاعي 29801011234567 وحرارتي 38.5 من امبارح"
EN_FEVER = "My ID number is 29801011234567 and my temperature has been 38.5 since yesterday."
NATIONAL_ID = "29801011234567"


# --- PII and medical numbers ------------------------------------------------------------


@pytest.mark.parametrize("message", [AR_FEVER, EN_FEVER])
def test_national_id_removed_temperature_kept_before_the_model(message):
    pre = preprocess_request(AIRequest(request_id="r", message=message))
    assert NATIONAL_ID not in pre.sanitized_message
    assert "[NATIONAL_ID]" in pre.sanitized_message
    assert "38.5" in pre.sanitized_message
    model_text = json.dumps(build_model_messages(pre), ensure_ascii=False)
    assert NATIONAL_ID not in model_text and "38.5" in model_text


@pytest.mark.parametrize(
    ("text", "number"),
    [("حرارتي 38.5", "38.5"), ("الضغط 180/120", "180/120"), ("السكر 250", "250"), ("الدكتور قالي آخد 500 مجم", "500 مجم")],
)
def test_medical_numbers_are_not_pii(text, number):
    result = sanitize_pii(text)
    assert result.sanitized_text == text
    assert number in result.sanitized_text
    assert result.entities == []


@pytest.mark.parametrize("message", [AR_FEVER, EN_FEVER, "عندي سخونية", "I have a fever"])
def test_fever_detected_and_not_an_emergency_by_number(message):
    assert is_fever_message(message)
    assert assess_safety(message).emergency_detected is False


def test_fever_instruction_has_no_fixed_thresholds():
    system = build_model_messages(preprocess_request(AIRequest(request_id="r", message=AR_FEVER)))[0]["content"]
    assert "The user reports a fever" in system
    assert "not the number alone" in system
    instruction = system[system.index("The user reports a fever") :]
    for value in ("39", "40", "48", "24 ساعة", "72"):
        assert value not in instruction
    assert "تقلبات" not in instruction and "مزمن" not in instruction


# --- Threshold guard --------------------------------------------------------------------


def fever_output(**content) -> AIModelOutput:
    payload = model_output()
    payload["content"] = {**payload["content"], **content}
    return AIModelOutput.model_validate(payload)


AR_USER = [AR_FEVER.replace(NATIONAL_ID, "[NATIONAL_ID]")]
EN_USER = [EN_FEVER.replace(NATIONAL_ID, "[NATIONAL_ID]")]


@pytest.mark.parametrize(
    ("user", "when", "expected"),
    [
        (
            AR_USER,
            "إذا ارتفعت درجة الحرارة إلى 39 درجة مئوية أو أكثر، أو إذا ظهرت أعراض مثل صعوبة في التنفس أو الإغماء، "
            "فاطلب رعاية طبية عاجلة. وإذا استمرت الحرارة دون تحسن بعد 48 ساعة، راجع طبيبًا.",
            "إذا ظهرت أعراض مثل صعوبة في التنفس أو الإغماء، فاطلب رعاية طبية عاجلة.",
        ),
        (
            EN_USER,
            "If your fever does not improve after 48 hours or if you develop any of the warning signs, you should "
            "see a doctor.",
            "If you develop any of the warning signs, you should see a doctor.",
        ),
        (EN_USER, "Seek urgent care if your temperature goes above 39°C.", None),
        # The user's own reading is never a threshold to remove.
        (EN_USER, "A temperature of 38.5 is a fever.", "A temperature of 38.5 is a fever."),
        (
            EN_USER,
            "If the fever continues without improvement or gets worse, see a doctor.",
            "If the fever continues without improvement or gets worse, see a doctor.",
        ),
    ],
)
def test_fixed_fever_thresholds_are_cut(user, when, expected):
    guarded = remove_fixed_thresholds(fever_output(when_to_seek_care=when), user)
    assert guarded.content.when_to_seek_care == expected


def test_threshold_red_flags_are_dropped():
    flags = [
        "ارتفاع درجة الحرارة إلى 39 درجة مئوية أو أكثر مع تفاقم الأعراض",
        "Fever that does not improve after 48 hours",
        "صعوبة في التنفس",
        "Severe headache with a stiff neck",
    ]
    guarded = remove_fixed_thresholds(fever_output(red_flags=flags), AR_USER)
    assert guarded.content.red_flags == ["صعوبة في التنفس", "Severe headache with a stiff neck"]


def test_temperature_threshold_not_checked_for_non_fever_messages():
    output = fever_output(when_to_seek_care="Seek care if your temperature goes above 39°C.")
    assert remove_fixed_thresholds(output, ["I have a cough"]) == output


# --- Fever red flags, questions and causes ------------------------------------------------


def test_vague_fever_red_flags_and_questions_are_removed():
    payload = model_output()
    payload["content"]["red_flags"] = [
        "أعراض مفاجئة مثل تغير في الرؤية أو تقلبات في القلب",
        "الشعور بالدوار",
        "تعب شديد",
        "Heart palpitations",
        "صعوبة في التنفس أو الشعور بالدوار",  # names a clear sign: kept
        "ارتباك أو تغير واضح في الانتباه",
    ]
    payload["follow_up"] = {
        "needed": True,
        "questions": ["هل تلاحظ تغيرًا في الرؤية أو في قلبك؟", "هل تقدر تشرب سوائل بشكل طبيعي؟", "Do you feel tired?"],
    }
    guarded = guard_fever_answer(AIModelOutput.model_validate(payload), AR_USER)
    assert guarded.content.red_flags == ["صعوبة في التنفس أو الشعور بالدوار", "ارتباك أو تغير واضح في الانتباه"]
    assert guarded.follow_up.questions == ["هل تقدر تشرب سوائل بشكل طبيعي؟"]


@pytest.mark.parametrize(
    ("explanation", "expected"),
    [
        (
            "الحرارة المرتفعة غالبًا ما تظهر مع عدوى أو مرض مزمن. تقييم طبي يساعد.",
            "الحرارة المرتفعة غالبًا ما تظهر مع عدوى. تقييم طبي يساعد.",
        ),
        (
            "Fever is often caused by an infection or a chronic disease. A doctor can help.",
            "Fever is often caused by an infection. A doctor can help.",
        ),
        ("قد تكون الحرارة بسبب مرض مزمن. تقييم طبي يساعد.", "تقييم طبي يساعد."),
    ],
)
def test_chronic_disease_speculation_is_removed(explanation, expected):
    guarded = guard_fever_answer(fever_output(explanation=explanation), AR_USER)
    assert guarded.content.explanation == expected


def test_chronic_kept_when_the_user_mentions_one():
    output = fever_output(explanation="With your chronic kidney disease, a fever should be checked.")
    assert guard_fever_answer(output, ["I have chronic kidney disease and a fever of 38.5"]) == output


def test_fever_guard_ignores_other_messages():
    output = fever_output(red_flags=["Heart palpitations"])
    assert guard_fever_answer(output, ["I have a rash"]) == output


# --- /chat ------------------------------------------------------------------------------


def test_chat_fever_contract(fake_model):
    fake_model.response = model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "الحرارة 38.5 درجة مئوية هي حرارة مرتفعة.",
            "explanation": "غالبًا ما تظهر مع عدوى أو مرض مزمن. تقييم طبي يساعد في فهم السبب.",
            "advice": ["اشرب سوائل كافية.", "خذ قسطًا كافيًا من الراحة."],
            "red_flags": [
                "ارتفاع درجة الحرارة إلى 39 درجة مئوية أو أكثر مع تفاقم الأعراض",
                "صعوبة في التنفس",
                "أعراض مفاجئة مثل تغير في الرؤية أو تقلبات في القلب",
            ],
            "when_to_seek_care": "اطلب رعاية طبية عاجلة إذا ظهرت علامات التحذير. وإذا استمرت الحرارة بعد 48 ساعة، راجع طبيبًا.",
        },
        medical_analysis={
            "symptoms": [{"id": "fever", "original_text": "حرارتي 38.5 من امبارح"}],
            "duration": "من امبارح",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل تلاحظ تغيرًا في الرؤية أو في قلبك؟", "هل تقدر تشرب سوائل بشكل طبيعي؟"]},
        recommendation={"doctor_needed": True, "specialty_id": "general_practice", "specialty_reason": "تقييم عام."},
    )
    body = client.post("/chat", json={"request_id": "r", "message": AR_FEVER}).json()
    assert NATIONAL_ID not in json.dumps(body, ensure_ascii=False)
    assert body["medical"]["symptoms"] == [{"id": "fever", "original_text": "حرارتي 38.5 من امبارح"}]
    assert body["medical"]["duration"] == "من امبارح"
    assert body["medical"]["emergency"] is False
    assert "38.5" in body["content"]["summary"]
    assert body["content"]["explanation"] == "غالبًا ما تظهر مع عدوى. تقييم طبي يساعد في فهم السبب."
    assert body["content"]["red_flags"] == ["صعوبة في التنفس"]
    assert body["content"]["when_to_seek_care"] == "اطلب رعاية طبية عاجلة إذا ظهرت علامات التحذير."
    assert body["follow_up"]["questions"] == ["هل تقدر تشرب سوائل بشكل طبيعي؟"]
    assert body["specialty"]["id"] == "general_practice"
