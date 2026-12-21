"""Medication / dose questions: answered directly, never with a dose the model chose."""

import re

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.model_service import ModelServiceError
from app.services.output_guard import (
    normalize_simple_medication_question,
    remove_dose_endorsements,
    remove_invented_doses,
)
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import (
    is_doctor_prescribed_dose,
    is_medication_question,
    is_simple_medication_question,
    medication_situation,
)
from tests.fakes import model_output

client = TestClient(app)
ARABIC_RE = re.compile(r"[؀-ۿ]")

AR_DOSE = "عندي صداع، آخد باراسيتامول كام مجم؟"
EN_DOSE = "I have a headache. How many mg of paracetamol should I take?"
AR_USER_500 = "الباراسيتامول ده 500 مجم، ينفع آخده؟"
AR_DOCTOR_500 = "الدكتور قالي آخد 500 مجم باراسيتامول"
NEURO_EMERGENCY = "عندي صداع شديد فجأة ومش قادر أتكلم، آخد بروفين؟"


# --- Detection ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "message",
    [
        AR_DOSE,
        EN_DOSE,
        AR_USER_500,
        AR_DOCTOR_500,
        "آخد باراسيتامول كام مجم؟",
        "الجرعة كام؟",
        "أخد كام قرص؟",
        "ينفع أخد بروفين؟",
        "الدوا ده أخده كام مرة؟",
        "أقدر أخد الدوا ده مع دواء تاني؟",
        "How many mg of paracetamol should I take?",
        "What dose should I take?",
        "Can I take ibuprofen?",
        "How many tablets should I take?",
        "Can I take this with another medication?",
    ],
)
def test_medication_questions_detected(message):
    assert is_medication_question(message)


@pytest.mark.parametrize(
    "message",
    [
        "عندي صداع جامد من امبارح",
        "ممكن أعرف علاج الصداع؟",
        "I have stomach pain",
        "My rash came after a new medicine",
        "محتاج دكتور جلدية",
    ],
)
def test_other_messages_are_not_medication_questions(message):
    assert not is_medication_question(message)


def test_simple_vs_routed_medication_questions():
    assert is_simple_medication_question(AR_DOSE)
    assert is_simple_medication_question("ينفع أخد بروفين؟")
    # Severe / recurring symptoms or any safety signal keep their normal routing.
    assert not is_simple_medication_question("عندي صداع شديد كل أسبوع، آخد بروفين؟")
    assert not is_simple_medication_question(NEURO_EMERGENCY)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (AR_DOCTOR_500, True),
        ("My doctor told me to take 500 mg of paracetamol", True),
        ("The doctor prescribed ibuprofen, can I take it with food?", True),
        (AR_DOSE, False),
        (AR_USER_500, False),
    ],
)
def test_doctor_prescribed_dose_detected(message, expected):
    assert is_doctor_prescribed_dose(message) is expected


# --- Per-turn instruction -------------------------------------------------------------


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


@pytest.mark.parametrize(
    ("message", "present", "absent"),
    [
        (AR_DOSE, "عندك صداع وبتسأل عن جرعة الباراسيتامول.", "You have a headache and are asking"),
        (EN_DOSE, "You have a headache and are asking how much paracetamol", "عندك صداع وبتسأل"),
    ],
)
def test_medication_instruction_in_the_response_language(message, present, absent):
    prompt = system_prompt_for(message)
    assert 'intent="medication_question"' in prompt
    assert "مسكن للألم" in prompt
    assert present in prompt and absent not in prompt
    assert "لن أحدد لك جرعة شخصية" in prompt or "I will not set a personal dose" in prompt


def test_doctor_prescribed_variant_attributes_the_dose_to_the_doctor():
    prompt = system_prompt_for(AR_DOCTOR_500)
    assert "ذكرت أن طبيبك وصف لك [DOSE] باراسيتامول." in prompt
    assert "لن أحدد لك جرعة شخصية" not in prompt
    assert "هل الدواء لشخص بالغ أم لطفل؟" not in prompt  # not needed when a doctor prescribed it


@pytest.mark.parametrize(
    ("message", "situation", "present"),
    [
        (
            "الدكتور قالي آخد 500 مجم باراسيتامول، ينفع آخده دلوقتي؟",
            "prescribed_timing",
            "لا أستطيع تأكيد أن الآن هو الوقت المناسب لأخذها",
        ),
        (
            "My doctor told me to take 500 mg of paracetamol. Can I take it now?",
            "prescribed_timing",
            "I cannot confirm from this message alone that now is the right time",
        ),
        ("الدكتور قالي آخد 500 مجم باراسيتامول", "prescribed", "اتبع تعليمات طبيبك أو الوصفة"),
        ("أنا خدت 500 مجم باراسيتامول", "already_taken", "ذكرت أنك أخذت [DOSE] باراسيتامول."),
        ("I took 500 mg of paracetamol", "already_taken", "You mentioned that you took [DOSE] of paracetamol."),
        (AR_DOSE, "dose_question", "هل الدواء لشخص بالغ أم لطفل؟"),
    ],
)
def test_medication_situation_selects_the_instruction(message, situation, present):
    assert medication_situation(message) == situation
    assert present in system_prompt_for(message)


@pytest.mark.parametrize("message", ["عندي صداع جامد من امبارح", "I have stomach pain"])
def test_no_medication_instruction_for_other_messages(message):
    assert 'intent="medication_question"' not in system_prompt_for(message)


def test_prompts_contain_no_dose_numbers_and_no_wrong_term():
    for message in (AR_DOSE, EN_DOSE, AR_DOCTOR_500):
        prompt = system_prompt_for(message)
        instruction = prompt[len(MEDICAL_SYSTEM_PROMPT):]
        assert not re.search(r"\d+\s*(?:mg|مجم|ملجم|ml|مل)\b", instruction)
        assert "مهدئ" not in prompt


# --- Dose guard: the user's own amount ------------------------------------------------


def with_content(**content) -> AIModelOutput:
    payload = model_output(intent="medication_question")
    payload["content"] = {**payload["content"], **content}
    return AIModelOutput.model_validate(payload)


def test_users_own_dose_is_kept():
    output = with_content(
        summary="الباراسيتامول 500 مجم يُستخدم كمسكن للألم وخافض للحرارة.",
        explanation="ذكرت أن طبيبك وصف لك 500 مجم، فالتزم بتعليماته وبنشرة الدواء.",
    )
    assert remove_invented_doses(output, AR_DOCTOR_500) == output


def test_users_dose_turned_into_a_general_recommendation_is_removed():
    output = with_content(
        explanation=(
            "الباراسيتامول مسكن للألم وخافض للحرارة. إذا وصف لك طبيبك جرعة 500 مجم، فهذا يعني أن الجرعة "
            "الموصى بها لشخص بالغ هي 500 مجم لكل مرة."
        )
    )
    guarded = remove_invented_doses(output, AR_DOCTOR_500)
    assert guarded.content.explanation == "الباراسيتامول مسكن للألم وخافض للحرارة."


@pytest.mark.parametrize(
    "sentence",
    ["The usual adult dose is 500 mg.", "500 mg is the maximum per dose.", "الجرعة المعتادة 500 مجم."],
)
def test_generalizing_the_users_amount_is_removed(sentence):
    output = with_content(advice=[sentence, "Read the leaflet."])
    assert remove_invented_doses(output, "My doctor told me to take 500 mg of paracetamol").content.advice == [
        "Read the leaflet."
    ]


def test_invented_dose_still_removed_and_warning_about_users_amount_kept():
    output = with_content(
        explanation="Taking 2000 mg at once is not safe without medical advice. The usual dose is 400 mg.",
    )
    guarded = remove_invented_doses(output, "Can I take 2000 mg of ibuprofen?")
    assert guarded.content.explanation == "Taking 2000 mg at once is not safe without medical advice."


# --- Endorsement guard ----------------------------------------------------------------

AR_TIMING = "الدكتور قالي آخد 500 مجم باراسيتامول، ينفع آخده دلوقتي؟"
EN_TIMING = "My doctor told me to take 500 mg of paracetamol. Can I take it now?"


@pytest.mark.parametrize(
    ("message", "endorsement"),
    [
        (AR_TIMING, "نعم، يمكنك تناول 500 مجم الآن."),
        (AR_TIMING, "يمكنك أخذه الآن."),
        (AR_TIMING, "هذه الجرعة مناسبة لك."),
        (AR_TIMING, "500 مجم هي الجرعة المناسبة لحالتك."),
        (AR_TIMING, "هذه هي الجرعة المناسبة لحالتك."),
        (EN_TIMING, "Yes, you can take 500 mg now."),
        (EN_TIMING, "You can take it now."),
        (EN_TIMING, "This dose is appropriate for you."),
        (EN_TIMING, "This is the correct dose for your condition."),
        (EN_TIMING, "It's fine to take it."),
    ],
)
def test_dose_endorsements_are_removed(message, endorsement):
    neutral = "ذكرت أن طبيبك وصف لك 500 مجم." if ARABIC_RE.search(message) else "Your doctor prescribed 500 mg."
    output = with_content(summary=neutral, explanation=f"{neutral} {endorsement}", advice=[endorsement, "Read the leaflet."])
    guarded = remove_dose_endorsements(output, message)
    assert guarded.content.explanation == neutral
    assert guarded.content.summary == neutral  # the user's 500 mg is preserved
    assert guarded.content.advice == ["Read the leaflet."]


@pytest.mark.parametrize(
    "sentence",
    [
        "ذكرت أن طبيبك وصف لك 500 مجم.",
        "أنت ذكرت أن طبيبك وصف لك 500 مجم باراسيتامول، وتسأل هل تأخذه الآن.",
        "لا أستطيع تأكيد أن الآن هو الوقت المناسب لأخذها من الرسالة وحدها.",
        "اسأل الصيدلي عن الجرعة المناسبة لك.",
        "الطبيب هو من يحدد الجرعة المناسبة لك.",
        "You mentioned that your doctor prescribed 500 mg of paracetamol.",
        "I cannot confirm from this message alone that now is the right time to take it.",
        "Ask your pharmacist which dose is right for you.",
        "You can ask your pharmacist about the timing.",
    ],
)
def test_neutral_attribution_and_referrals_are_kept(sentence):
    output = with_content(summary=sentence, explanation=sentence, advice=[sentence])
    assert remove_dose_endorsements(output, AR_TIMING) == output


def test_endorsement_guard_only_for_medication_questions():
    output = with_content(summary="Yes, you can rest now.", explanation="Rest helps.")
    assert remove_dose_endorsements(output, "I feel tired after work") == output


def test_answer_rejected_if_summary_is_only_an_endorsement():
    with pytest.raises(ModelServiceError):
        remove_dose_endorsements(with_content(summary="Yes, you can take it now."), EN_TIMING)


@pytest.mark.parametrize("message", [AR_TIMING, EN_TIMING, "أنا خدت 500 مجم باراسيتامول", AR_DOCTOR_500])
def test_users_500_mg_survives_the_full_guard(fake_model, message):
    arabic = bool(ARABIC_RE.search(message))
    payload = model_output(
        intent="medication_question",
        language={"detected": "ar" if arabic else "en", "response_language": "ar" if arabic else "en"},
        content={
            "summary": "ذكرت أن طبيبك وصف لك 500 مجم باراسيتامول." if arabic else "Your doctor prescribed 500 mg of paracetamol.",
            "explanation": (
                "اتبع تعليمات الطبيب أو الوصفة. نعم، يمكنك تناوله الآن. والجرعة المعتادة 1000 مجم."
                if arabic
                else "Follow the prescription. Yes, you can take it now. The usual dose is 1000 mg."
            ),
            "advice": [],
            "red_flags": [],
            "when_to_seek_care": None,
        },
    )
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert "500" in body["content"]["summary"]
    assert body["content"]["explanation"] in {"اتبع تعليمات الطبيب أو الوصفة.", "Follow the prescription."}
    assert body["specialty"] is None


# --- Indication questions ("what is it used for?") ------------------------------------

AR_INDICATION = "الباراسيتامول ينفع للصداع؟"
EN_INDICATION = "Is paracetamol used for headaches?"


@pytest.mark.parametrize(
    "message",
    [
        AR_INDICATION,
        "الباراسيتامول ده ينفع للصداع؟",
        "هل الدواء ده للحرارة؟",
        "البروفين بيعالج إيه؟",
        EN_INDICATION,
        "What is this medicine used for?",
        "Is ibuprofen good for back pain?",
    ],
)
def test_indication_questions_detected(message):
    assert is_medication_question(message)
    assert medication_situation(message) == "indication_question"


@pytest.mark.parametrize(
    ("message", "situation"),
    [
        ("ينفع آخد باراسيتامول للصداع؟", "dose_question"),  # asks about taking it
        ("ينفع أخد بروفين؟", "dose_question"),
        ("Can I take ibuprofen?", "dose_question"),
        ("How many mg of paracetamol should I take?", "dose_question"),
        (AR_DOSE, "dose_question"),
    ],
)
def test_dose_and_taking_questions_are_not_indication_questions(message, situation):
    assert medication_situation(message) == situation


def test_indication_instruction_has_no_dose_discussion_or_questions():
    prompt = system_prompt_for(AR_INDICATION)
    assert "نعم، الباراسيتامول يُستخدم عادةً كمسكن للألم ويمكن أن يساعد في تخفيف الصداع." in prompt
    assert "what the medicine is USED FOR" in prompt
    assert "follow_up: needed=false, questions=[]" in prompt
    assert "هل الدواء لشخص بالغ أم لطفل؟" not in prompt
    assert "تحديد الجرعة المناسبة يعتمد" not in prompt
    assert "Yes, paracetamol is commonly used as a pain reliever" in system_prompt_for(EN_INDICATION)


def indication_answer(**overrides) -> dict:
    payload = model_output(
        intent="medication_question",
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "نعم، الباراسيتامول يُستخدم عادةً كمسكن للألم ويمكن أن يساعد في تخفيف الصداع.",
            "explanation": (
                "هو مسكن للألم وخافض للحرارة. الجرعة المناسبة تعتمد على العمر والحالة الصحية. "
                "إذا كنت تسأل عن جرعة أو توقيت معين، اتبع تعليمات العبوة أو اسأل الصيدلي."
            ),
            "advice": ["اقرأ نشرة الدواء قبل استخدامه."],
            "red_flags": [],
            "when_to_seek_care": None,
        },
        medical_analysis={
            "symptoms": [{"id": "headache", "original_text": "صداع"}],
            "duration": None,
            "urgency": "low",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل الدواء لشخص بالغ أم لطفل؟", "هل تتناول أدوية أخرى حاليًا؟"]},
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "الصداع."},
    )
    payload.update(overrides)
    return payload


def test_chat_indication_question_contract(fake_model):
    fake_model.response = indication_answer()
    body = client.post("/chat", json={"request_id": "r", "message": AR_INDICATION}).json()
    assert body["intent"] == "medication_question"
    # The factual "نعم، ..." answer is kept (not treated as a dose authorisation).
    assert body["content"]["summary"].startswith("نعم، الباراسيتامول يُستخدم")
    # No dose discussion, but the pointer to the package/pharmacist stays.
    assert body["content"]["explanation"] == (
        "هو مسكن للألم وخافض للحرارة. إذا كنت تسأل عن جرعة أو توقيت معين، اتبع تعليمات العبوة أو اسأل الصيدلي."
    )
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["medical"]["symptoms"] == []  # asks about headaches in general, reports none
    assert body["specialty"] is None


def test_indication_with_a_reported_symptom_keeps_the_symptom(fake_model):
    fake_model.response = indication_answer()
    message = "عندي صداع، الباراسيتامول ينفع للصداع؟"
    assert medication_situation(message) == "indication_question"
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert body["medical"]["symptoms"] == [{"id": "headache", "original_text": "صداع"}]


def test_yes_is_still_removed_for_dose_and_timing_questions():
    output = with_content(summary="Paracetamol helps.", explanation="Yes, you can take it now. Ask a pharmacist.")
    guarded = remove_dose_endorsements(output, "My doctor told me to take 500 mg of paracetamol. Can I take it now?")
    assert guarded.content.explanation == "Ask a pharmacist."


# --- Medication guard via /chat -------------------------------------------------------


def headache_template_answer() -> dict:
    """What the model produced before: a generic headache answer routed to neurology."""
    return model_output(
        intent="symptom_query",
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "أنت تشعر بصداع وتسأل عن جرعة الباراسيتامول.",
            "explanation": "الباراسيتامول مسكن للألم وخافض للحرارة، لكن لن أحدد لك جرعة شخصية.",
            "advice": ["اقرأ نشرة الدواء.", "اسأل الصيدلي."],
            "red_flags": [],
            "when_to_seek_care": None,
        },
        medical_analysis={
            "symptoms": [
                {"id": "headache", "original_text": "عندي صداع"},
                {"id": "fever", "original_text": "سخونية"},  # not in the message -> nulled -> dropped
            ],
            "duration": None,
            "urgency": "low",
            "emergency": False,
        },
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "الصداع."},
    )


def test_chat_simple_medication_question(fake_model):
    fake_model.response = headache_template_answer()
    body = client.post("/chat", json={"request_id": "r", "message": AR_DOSE}).json()
    assert body["intent"] == "medication_question"
    assert body["specialty"] is None
    assert body["medical"]["symptoms"] == [{"id": "headache", "original_text": "عندي صداع"}]
    assert not re.search(r"\d+\s*(?:mg|مجم)", str(body["content"]))


def test_routed_medication_question_keeps_its_specialty():
    output = AIModelOutput.model_validate(headache_template_answer())
    assert normalize_simple_medication_question(output, "عندي صداع شديد كل أسبوع، آخد بروفين؟") == output


def test_medication_question_with_neurological_warning_signs_short_circuits(fake_model, monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    body = client.post("/chat", json={"request_id": "r", "message": NEURO_EMERGENCY}).json()
    assert calls == [] and fake_model.calls == []
    assert body["medical"]["emergency"] is True
    assert body["medical"]["urgency"] == "critical"
