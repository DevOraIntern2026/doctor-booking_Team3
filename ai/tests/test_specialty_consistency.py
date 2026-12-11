"""User-facing text agrees with the structured specialty; warning signs go to urgent care."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.services.output_guard import align_urgency_wording, enforce_specialty_consistency
from tests.fakes import model_output

client = TestClient(app)


def answer(*, specialty: str | None, intent: str = "symptom_query", emergency: bool = False, **content) -> AIModelOutput:
    payload = model_output(intent=intent)
    payload["content"] = {**payload["content"], **content}
    payload["medical_analysis"].update(urgency="critical" if emergency else "medium", emergency=emergency)
    payload["recommendation"] = (
        {"doctor_needed": True, "specialty_id": specialty, "specialty_reason": "Reason."}
        if specialty
        else {"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
    )
    return AIModelOutput.model_validate(payload)


# --- 1. No specialty: no named specialist ---------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("يمكن أن يساعد فحص طبيب الأعصاب في تقييم الصداع.", "يمكن أن يساعد فحص طبيب في تقييم الصداع."),
        ("استشر طبيب القلب أو طبيب الجهاز الهضمي إذا استمر الألم.", "استشر طبيب إذا استمر الألم."),
        ("ممكن تزور دكتور المخ والأعصاب.", "ممكن تزور دكتور."),
        ("A neurologist can assess recurring headaches.", "A doctor can assess recurring headaches."),
        ("You may need to see the cardiologist.", "You may need to see the doctor."),
        ("Ask your dermatologist or your gastroenterologist.", "Ask your doctor."),
    ],
)
def test_no_specialty_means_no_named_specialist(text, expected):
    guarded = enforce_specialty_consistency(answer(specialty=None, explanation=text))
    assert guarded.content.explanation == expected


def test_all_text_fields_are_checked():
    guarded = enforce_specialty_consistency(
        answer(
            specialty=None,
            summary="راجع طبيب الأعصاب.",
            advice=["استشر طبيب القلب."],
            red_flags=["ألم شديد يحتاج طبيب الصدر."],
            when_to_seek_care="See a neurologist if it continues.",
        )
    )
    text = str(guarded.content.model_dump())
    for term in ("الأعصاب", "القلب", "الصدر", "neurologist"):
        assert term not in text


# --- 2. Matching specialty is referenced naturally ------------------------------------


@pytest.mark.parametrize(
    ("specialty", "text"),
    [
        ("neurology", "يمكن لطبيب الأعصاب تقييم الصداع المتكرر."),
        ("neurology", "A neurologist can assess recurring headaches."),
        ("cardiology", "بسبب تكرار ألم الصدر، يمكن لطبيب القلب تقييم الأسباب القلبية واستبعادها."),
        ("dermatology", "طبيب الجلدية متخصص في تقييم وعلاج مشكلات الجلد والشعر والأظافر."),
    ],
)
def test_matching_specialty_is_kept(specialty, text):
    output = answer(specialty=specialty, explanation=text)
    assert enforce_specialty_consistency(output) == output


def test_other_specialist_than_the_routed_one_is_generalized():
    guarded = enforce_specialty_consistency(
        answer(specialty="cardiology", explanation="طبيب القلب يقيّم الألم، أو طبيب الجهاز الهضمي.")
    )
    assert guarded.content.explanation == "طبيب القلب يقيّم الألم."


def test_model_flagged_emergency_shows_no_specialty():
    guarded = enforce_specialty_consistency(
        answer(specialty="cardiology", intent="medical_emergency", emergency=True, explanation="راجع طبيب القلب.")
    )
    assert guarded.content.explanation == "راجع طبيب."


# --- 3. Warning signs -> urgent care, not an outpatient specialist -----------------------


@pytest.mark.parametrize("specialty", [None, "neurology"])
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "إذا ظهرت أي من علامات التحذير الخطيرة، يجب أن تذهب إلى طبيب الأعصاب فورًا.",
            "إذا ظهرت أي من علامات التحذير الخطيرة، اطلب رعاية طبية عاجلة فورًا.",
        ),
        ("إذا ظهر ضعف في جانب من الجسم، فعليك أن تُراجع طبيب الأعصاب فورًا.", "إذا ظهر ضعف في جانب من الجسم، فاطلب رعاية طبية عاجلة فورًا."),
        (
            "If you have new weakness or trouble speaking, see a neurologist immediately.",
            "If you have new weakness or trouble speaking, seek urgent medical care immediately.",
        ),
    ],
)
def test_urgent_specialist_routing_becomes_urgent_care(specialty, text, expected):
    guarded = enforce_specialty_consistency(answer(specialty=specialty, when_to_seek_care=text))
    assert guarded.content.when_to_seek_care == expected


@pytest.mark.parametrize(
    "text",
    ["اذهب إلى أقرب قسم طوارئ فورًا.", "اطلب رعاية طبية عاجلة فورًا.", "راجع طبيبًا عامًا.", "Ask a pharmacist."],
)
def test_generic_and_emergency_wording_is_untouched(text):
    output = answer(specialty=None, when_to_seek_care=text)
    assert enforce_specialty_consistency(output) == output


# --- 4. doctor_search / specialty_search through /chat -----------------------------------


@pytest.mark.parametrize(
    ("message", "intent", "specialty", "explanation"),
    [
        ("محتاج دكتور جلدية", "doctor_search", "dermatology", "طبيب الجلدية متخصص في تقييم وعلاج مشكلات الجلد."),
        ("Which specialty handles headaches?", "specialty_search", "neurology", "A neurologist can assess headaches."),
    ],
)
def test_routing_requests_reference_the_selected_specialty(fake_model, message, intent, specialty, explanation):
    payload = model_output(intent=intent)
    payload["content"]["explanation"] = explanation
    payload["content"]["advice"] = []
    payload["content"]["red_flags"] = []
    payload["content"]["when_to_seek_care"] = None
    payload["recommendation"] = {"doctor_needed": True, "specialty_id": specialty, "specialty_reason": "Reason."}
    if any("؀" <= c <= "ۿ" for c in explanation):
        payload["language"] = {"detected": "ar", "response_language": "ar"}
        payload["content"]["summary"] = "أنت تبحث عن طبيب جلدية."
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert body["specialty"]["id"] == specialty
    assert body["content"]["explanation"] == explanation


def test_chat_simple_headache_no_specialty_no_specialist_text(fake_model):
    payload = model_output(language={"detected": "ar", "response_language": "ar"})
    payload["content"] = {
        "summary": "عندك صداع من امبارح.",
        "explanation": "يمكن أن يساعد فحص طبيب الأعصاب في تقييم الصداع.",
        "advice": ["اشرب ماء بانتظام."],
        "red_flags": ["إغماء أو فقدان للوعي"],
        "when_to_seek_care": "إذا ظهرت أي من علامات التحذير الخطيرة، يجب أن تذهب إلى طبيب الأعصاب فورًا.",
    }
    payload["recommendation"] = {"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "الصداع."}
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": "عندي صداع من امبارح"}).json()
    # Simple headache: routing guard removes neurology, consistency guard aligns the text.
    assert body["specialty"] is None
    assert "الأعصاب" not in str(body["content"])
    assert body["content"]["when_to_seek_care"] == "إذا ظهرت أي من علامات التحذير الخطيرة، اطلب رعاية طبية عاجلة فورًا."


# --- specialty.reason names only specialty.id -------------------------------------------


def with_reason(specialty: str | None, reason: str, doctor_needed: bool = True) -> AIModelOutput:
    payload = model_output()
    payload["recommendation"] = {"doctor_needed": doctor_needed, "specialty_id": specialty, "specialty_reason": reason}
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        (
            "يمكن لطبيب الأورام أو طبيب العلاج الداخلي تقييم ارتفاع الضغط، وتحديد ما إذا كان يحتاج إلى تدخل.",
            "يمكن لطبيب العلاج الداخلي تقييم ارتفاع الضغط، وتحديد ما إذا كان يحتاج إلى تدخل.",
        ),
        ("يمكن لطبيب الأورام أو طبيب الباطنة تقييم الحالة.", "يمكن لطبيب الباطنة تقييم الحالة."),
        ("طبيب القلب أو طبيب الأعصاب يمكنه تقييم الحالة.", "طبيب يمكنه تقييم الحالة."),
        ("An internist or an oncologist can assess this.", "An internist can assess this."),
        ("A cardiologist can assess this reading.", "A doctor can assess this reading."),
    ],
)
def test_internal_medicine_reason_names_no_other_specialty(reason, expected):
    guarded = enforce_specialty_consistency(with_reason("internal_medicine", reason))
    assert guarded.recommendation.specialty_reason == expected
    assert guarded.recommendation.specialty_id == "internal_medicine"  # never changed to match the prose


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        (
            "يمكن لطبيب القلب تقييم الأسباب، وقد يحيلك لطبيب الجهاز الهضمي.",
            "يمكن لطبيب القلب تقييم الأسباب، وقد يحيلك لطبيب.",
        ),
        ("A cardiologist or a neurologist can assess this.", "A cardiologist can assess this."),
        ("بسبب تكرار ألم الصدر، يمكن لطبيب القلب تقييم الأسباب القلبية.", "بسبب تكرار ألم الصدر، يمكن لطبيب القلب تقييم الأسباب القلبية."),
    ],
)
def test_cardiology_reason_names_no_other_specialty(reason, expected):
    guarded = enforce_specialty_consistency(with_reason("cardiology", reason))
    assert guarded.recommendation.specialty_reason == expected
    assert guarded.recommendation.specialty_id == "cardiology"


def test_no_specialty_means_no_named_specialist_in_reason_or_content():
    payload = model_output()
    payload["content"]["explanation"] = "راجع طبيب الأورام أو طبيب القلب."
    payload["recommendation"] = {"doctor_needed": False, "specialty_id": None, "specialty_reason": "طبيب الأعصاب مناسب."}
    guarded = enforce_specialty_consistency(AIModelOutput.model_validate(payload))
    assert guarded.content.explanation == "راجع طبيب."
    # The schema already clears the reason when no doctor is needed.
    assert guarded.recommendation.specialty_reason is None


@pytest.mark.parametrize("term", ["طبيب الأورام", "طبيب الكلى", "طبيب الروماتيزم", "an oncologist", "a nephrologist"])
def test_specialists_outside_the_schema_always_conflict(term):
    guarded = enforce_specialty_consistency(answer(specialty="internal_medicine", explanation=f"Consult {term}."))
    assert term.split()[-1] not in guarded.content.explanation


# --- urgency wording agrees with emergency=false -----------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("قراءة الضغط مرتفعة جدًا. توجه للطوارئ فورًا.", "قراءة الضغط مرتفعة جدًا."),
        ("قراءة الضغط مرتفعة جدًا وتحتاج إلى تقييم طبي فوري.", "قراءة الضغط مرتفعة جدًا وتحتاج إلى تقييم طبي سريع."),
        ("The reading is very high. Go to the emergency department now.", "The reading is very high."),
        ("This needs immediate medical attention.", "This needs prompt medical attention."),
        # Conditional emergency guidance is appropriate and kept.
        (
            "إذا صاحب ارتفاع الضغط ألم في الصدر، اطلب رعاية طبية عاجلة فورًا.",
            "إذا صاحب ارتفاع الضغط ألم في الصدر، اطلب رعاية طبية عاجلة فورًا.",
        ),
        ("If you get chest pain, go to the emergency department.", "If you get chest pain, go to the emergency department."),
    ],
)
def test_high_urgency_without_emergency_has_no_unconditional_emergency_wording(text, expected):
    output = answer(specialty="internal_medicine", explanation=f"Summary line. {text}")
    guarded = align_urgency_wording(output, "ضغطي 180/120")
    assert guarded.content.explanation == f"Summary line. {expected}"


def test_emergency_wording_kept_when_warning_symptoms_are_present():
    output = answer(specialty=None, explanation="Summary. Go to the emergency department now.")
    assert align_urgency_wording(output, "عندي ألم شديد في الصدر دلوقتي") == output


def test_emergency_wording_kept_when_the_model_flags_an_emergency():
    output = answer(specialty=None, emergency=True, explanation="Summary. Go to the emergency department now.")
    assert align_urgency_wording(output, "ضغطي 180/120") == output


def test_prompt_states_the_consistency_rule():
    assert "The text agrees with this field" in MEDICAL_SYSTEM_PROMPT
    assert "اطلب رعاية طبية عاجلة فورًا" in MEDICAL_SYSTEM_PROMPT
    assert "إغماء أو فقدان للوعي" in MEDICAL_SYSTEM_PROMPT
    # Unwanted phrasings are not quoted (the model copies quoted phrases).
    assert "اذهب إلى طبيب الأعصاب فورًا" not in MEDICAL_SYSTEM_PROMPT
    assert "أنت تشعر بانهيار" not in MEDICAL_SYSTEM_PROMPT
