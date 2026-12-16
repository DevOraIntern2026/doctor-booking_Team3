"""Two products containing paracetamol: name the duplicate, never approve or call it harmless."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.model_service import ModelServiceError
from app.services.output_guard import guard_duplicate_paracetamol, remove_false_paracetamol_indications
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_medication_question, medication_situation
from tests.fakes import model_output

client = TestClient(app)

AR_PLANNED = "أنا خدت باراسيتامول من شوية ودلوقتي عايز آخد دواء برد فيه باراسيتامول كمان، ينفع؟"
EN_PLANNED = (
    "I took paracetamol a little while ago and now I want to take a cold medicine that also contains "
    "paracetamol. Can I take it?"
)
AR_INGREDIENT = "دواء البرد ده فيه باراسيتامول؟"
AR_TAKEN_BOTH = "أنا خدت دوائين والاتنين فيهم باراسيتامول"


# --- Detection ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "situation"),
    [
        (AR_PLANNED, "duplicate_planned"),
        (EN_PLANNED, "duplicate_planned"),
        (AR_TAKEN_BOTH, "duplicate_taken"),
        ("I took two medicines that both contain paracetamol", "duplicate_taken"),
        (AR_INGREDIENT, "ingredient_question"),
        ("Does this cold medicine contain paracetamol?", "ingredient_question"),
        # Earlier medication cases keep their situation.
        ("عندي صداع، آخد باراسيتامول كام مجم؟", "dose_question"),
        ("I have a headache. How many mg of paracetamol should I take?", "dose_question"),
        ("الدكتور قالي آخد 500 مجم باراسيتامول", "prescribed"),
        ("الدكتور قالي آخد 500 مجم باراسيتامول، ينفع آخده دلوقتي؟", "prescribed_timing"),
        ("أنا خدت 500 مجم باراسيتامول", "already_taken"),
        ("أنا خدت بنادول ودلوقتي عايز آخد بروفين، ينفع؟", "already_taken"),  # different ingredient
    ],
)
def test_medication_situation(message, situation):
    assert is_medication_question(message)
    assert medication_situation(message) == situation


@pytest.mark.parametrize("message", [AR_PLANNED, EN_PLANNED, AR_TAKEN_BOTH, AR_INGREDIENT])
def test_duplicates_are_not_safety_emergencies(message):
    assert assess_safety(message).emergency_detected is False


# --- Instructions ---------------------------------------------------------------------


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


@pytest.mark.parametrize(
    ("message", "present"),
    [
        (AR_PLANNED, "ودواء البرد الذي تريد أخذه يحتوي على باراسيتامول أيضًا."),
        (AR_PLANNED, "فلا تأخذه قبل التأكد من تعليمات المنتج أو سؤال الصيدلي"),
        (AR_PLANNED, "is only CONSIDERING the second one: it has not been taken yet"),
        (EN_PLANNED, "do not take it before checking the product instructions or asking a pharmacist"),
        (AR_TAKEN_BOTH, "تواصل مع صيدلي أو طبيب الآن للتأكد"),
        (AR_TAKEN_BOTH, 'urgency="high", emergency=false'),
        (AR_INGREDIENT, "Do not guess whether it contains paracetamol"),
        (AR_INGREDIENT, "ما اسم دواء البرد أو ما المواد الفعالة المكتوبة عليه؟"),
    ],
)
def test_duplicate_instructions(message, present):
    assert present in system_prompt_for(message)


@pytest.mark.parametrize("message", [AR_PLANNED, EN_PLANNED, AR_TAKEN_BOTH, AR_INGREDIENT])
def test_duplicate_instructions_have_no_numbers_or_wrong_questions(message):
    prompt = system_prompt_for(message)
    assert not re.search(r"\d+\s*(?:mg|مجم|ملجم|ml|مل)\b", prompt)
    assert "كم مرة تأخذ باراسيتامول" not in prompt
    assert "هل الدواء لشخص بالغ أم لطفل؟" not in prompt


# --- Guard ----------------------------------------------------------------------------


def with_content(**content) -> AIModelOutput:
    payload = model_output(intent="medication_question")
    payload["content"] = {**payload["content"], **content}
    return AIModelOutput.model_validate(payload)


AR_WARNING = "لا تجمع بين منتجين يحتويان على باراسيتامول دون التأكد من تعليمات العبوة أو الصيدلي."
EN_WARNING = "Do not combine two products that contain paracetamol without checking with a pharmacist."


@pytest.mark.parametrize(
    ("message", "approval"),
    [
        (AR_PLANNED, "نعم، يمكنك أخذه."),
        (AR_PLANNED, "يمكنك أخذ دواء البرد."),
        (AR_PLANNED, "لا يوجد خطر من الجمع بينهما."),
        (AR_PLANNED, "مفيش مشكلة."),
        (EN_PLANNED, "Yes, you can take it."),
        (EN_PLANNED, "You can take the cold medicine."),
        (EN_PLANNED, "It's fine to combine them."),
        (EN_PLANNED, "There is no risk in taking both."),
        (AR_TAKEN_BOTH, "This is harmless."),
    ],
)
def test_approvals_and_harmless_claims_are_removed(message, approval):
    warning = EN_WARNING if not re.search(r"[؀-ۿ]", approval) else AR_WARNING
    output = with_content(summary=warning, explanation=f"{warning} {approval}", advice=[approval, "Read the label."])
    guarded = guard_duplicate_paracetamol(output, message)
    assert guarded.content.explanation == warning  # the warning is preserved
    assert guarded.content.advice == ["Read the label."]


@pytest.mark.parametrize(
    "sentence",
    [
        AR_WARNING,
        EN_WARNING,
        "أنت أخذت باراسيتامول بالفعل، والدواء الآخر يحتوي على باراسيتامول أيضًا.",
        "قد يؤدي ذلك إلى تناول كمية أكبر من المقصود.",
        "You can ask your pharmacist whether you can take it.",
        "اسأل الصيدلي إذا كان يمكنك أخذ الدواء الثاني.",
        "تواصل مع صيدلي أو طبيب الآن للتأكد، حتى لو كنت تشعر بأنك بخير.",
    ],
)
def test_warnings_and_referrals_are_kept(sentence):
    output = with_content(summary=sentence, explanation=sentence, advice=[sentence])
    assert guard_duplicate_paracetamol(output, AR_PLANNED) == output


AR_TAKEN_THEN = "أنا خدت باراسيتامول وبعدها خدت دواء برد فيه باراسيتامول كمان"
EN_PLANNED_NO_QUESTION = (
    "I took paracetamol a little while ago and now I want to take a cold medicine that also contains paracetamol."
)
EN_TAKEN_THEN = "I took paracetamol and then I took a cold medicine that also contains paracetamol."


@pytest.mark.parametrize(
    ("message", "situation"),
    [
        (AR_PLANNED, "duplicate_planned"),
        (AR_TAKEN_THEN, "duplicate_taken"),
        (EN_PLANNED_NO_QUESTION, "duplicate_planned"),
        (EN_TAKEN_THEN, "duplicate_taken"),
        ("أنا خدت باراسيتامول وبفكر آخد دواء برد فيه باراسيتامول", "duplicate_planned"),
        ("أنا خدت باراسيتامول وهاخد دواء برد فيه باراسيتامول", "duplicate_planned"),
        ("I took paracetamol and I am thinking of taking a cold medicine with paracetamol", "duplicate_planned"),
        # "want to know" is not "want to take": both were already taken.
        ("I took two medicines with paracetamol and I want to know if that is too much", "duplicate_taken"),
        ("أنا شربت شراب برد فيه باراسيتامول وخدت بنادول كمان", "duplicate_taken"),
    ],
)
def test_taken_vs_planned(message, situation):
    assert medication_situation(message) == situation


@pytest.mark.parametrize(
    "claim",
    [
        "فهذا يعني أنك تأخذ كمية أكبر من باراسيتامول من دون أن تعرف.",
        "أنت تناولت كمية أكبر من المفترض.",
        "لقد أخذت الدواءين معًا.",
        "حدثت جرعة زائدة.",
        "You took both medicines.",
        "You have already taken too much paracetamol.",
        "You overdosed on paracetamol.",
        "الدواء الآخر ينفع من حيث التأثير، لكنه يحتوي على نفس المادة.",
        "It should be okay to take it.",
        "Yes, in principle.",
    ],
)
def test_planned_case_removes_claims_that_exposure_happened_and_partial_approvals(claim):
    warning = AR_WARNING if re.search(r"[؀-ۿ]", claim) else EN_WARNING
    output = with_content(summary=warning, explanation=f"{warning} {claim}")
    assert guard_duplicate_paracetamol(output, AR_PLANNED).content.explanation == warning


@pytest.mark.parametrize(
    "sentence",
    [
        "إذا تناولت كمية كبيرة من الباراسيتامول، تواصل مع صيدلي.",
        "If you took too much, contact a pharmacist.",
        "قد يؤدي الجمع بينهما إلى تناول كمية أكبر من المقصود.",
    ],
)
def test_planned_case_keeps_conditional_and_risk_wording(sentence):
    output = with_content(summary=sentence, explanation=sentence)
    assert guard_duplicate_paracetamol(output, AR_PLANNED) == output


def test_taken_case_keeps_the_statement_that_both_were_taken():
    sentence = "ذكرت أنك أخذت الدواءين، وكلاهما يحتوي على باراسيتامول."
    output = with_content(summary=sentence, explanation=sentence)
    assert guard_duplicate_paracetamol(output, AR_TAKEN_THEN) == output


# --- Both already taken ----------------------------------------------------------------


@pytest.mark.parametrize(
    "present",
    [
        "poison information service now to check, without waiting for symptoms",
        "repeated vomiting; significant abdominal pain; confusion or marked drowsiness; yellowing of the skin or eyes",
        "ولا تنتظر ظهور أعراض",
        "مركز معلومات السموم",
        "Describe it as possibly more than intended",
    ],
)
def test_taken_instruction_does_not_wait_for_symptoms(present):
    assert present in system_prompt_for(AR_TAKEN_BOTH)


def test_taken_instruction_has_no_thresholds_or_vague_signs():
    prompt = system_prompt_for(AR_TAKEN_BOTH)
    assert not re.search(r"\d+\s*(?:mg|مجم|g|جرام|tablets?|أقراص|قرص)", prompt[len(prompt) - 4000 :])
    assert "تغير في النوم" not in prompt and "تغير في التعب" not in prompt


@pytest.mark.parametrize(
    "sentence",
    [
        "طالما لا توجد أعراض فلا داعي للقلق.",
        "إذا لم تظهر أعراض فالأمر طبيعي.",
        "As long as you feel fine, it's okay.",
        "If you have no symptoms, there is no need to worry.",
        "لديك جرعة زائدة من الباراسيتامول.",
        "You have overdosed on paracetamol.",
        "This is an overdose.",
    ],
)
def test_taken_case_removes_symptom_reassurance_and_overdose_as_fact(sentence):
    warning = "Contact a pharmacist or doctor now." if not re.search(r"[؀-ۿ]", sentence) else "تواصل مع صيدلي أو طبيب الآن."
    output = with_content(summary=warning, explanation=f"{warning} {sentence}")
    assert guard_duplicate_paracetamol(output, AR_TAKEN_BOTH).content.explanation == warning


@pytest.mark.parametrize(
    "sentence",
    [
        "تواصل مع صيدلي أو طبيب الآن للتأكد، حتى لو كنت تشعر بأنك بخير.",
        "Contact a pharmacist now, even if you feel well, because too much paracetamol may cause no symptoms at first.",
        "إذا كانت جرعة زائدة، فسيحدد ذلك الصيدلي أو الطبيب.",
        "قد يؤدي ذلك إلى تناول كمية أكبر من المقصود.",
    ],
)
def test_taken_case_keeps_prompt_check_advice(sentence):
    output = with_content(summary=sentence, explanation=sentence)
    assert guard_duplicate_paracetamol(output, AR_TAKEN_BOTH) == output


def test_taken_case_removes_vague_red_flags():
    flags = ["قيء متكرر", "تغير في النوم", "تغير في التعب", "ألم شديد في البطن", "Changes in your condition", "Confusion"]
    output = with_content(red_flags=flags)
    guarded = guard_duplicate_paracetamol(output, AR_TAKEN_BOTH)
    assert guarded.content.red_flags == ["قيء متكرر", "ألم شديد في البطن", "Confusion"]


def test_guard_only_for_duplicate_situations():
    output = with_content(summary="Yes, you can rest.", explanation="Rest helps.")
    assert guard_duplicate_paracetamol(output, "عندي صداع، آخد باراسيتامول كام مجم؟") == output


def test_answer_rejected_if_summary_is_only_an_approval():
    with pytest.raises(ModelServiceError):
        guard_duplicate_paracetamol(with_content(summary="نعم، يمكنك أخذه."), AR_PLANNED)


@pytest.mark.parametrize(
    ("sentence", "removed"),
    [
        ("يُستخدم الباراسيتامول لعلاج الصداع أو القيء أو السخونية.", True),
        ("Paracetamol is used to treat headache and vomiting.", True),
        ("الباراسيتامول مسكن للألم وخافض للحرارة.", False),
        ("زيادة الباراسيتامول قد تسبب القيء.", False),
        ("Too much paracetamol may cause nausea or vomiting.", False),
    ],
)
def test_paracetamol_is_not_a_vomiting_treatment(sentence, removed):
    output = with_content(summary="Summary.", explanation=f"{sentence} Ask a pharmacist.")
    guarded = remove_false_paracetamol_indications(output, AR_PLANNED)
    assert (sentence not in guarded.content.explanation) is removed


# --- /chat ----------------------------------------------------------------------------


def test_chat_duplicate_planned(fake_model):
    fake_model.response = model_output(
        intent="symptom_query",
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "أنت أخذت باراسيتامول بالفعل، والدواء الآخر يحتوي على باراسيتامول أيضًا.",
            "explanation": f"{AR_WARNING} نعم، يمكنك أخذه. يُستخدم الباراسيتامول لعلاج القيء.",
            "advice": ["اقرأ المواد الفعالة المكتوبة على علبة دواء البرد.", "مفيش مشكلة."],
            "red_flags": [],
            "when_to_seek_care": None,
        },
        medical_analysis={
            "symptoms": [{"id": "fever", "original_text": "أنا خدت باراسيتامول من شوية"}],
            "duration": None,
            "urgency": "low",
            "emergency": False,
        },
        recommendation={"doctor_needed": True, "specialty_id": "general_practice", "specialty_reason": "عام."},
    )
    body = client.post("/chat", json={"request_id": "r", "message": AR_PLANNED}).json()
    assert body["intent"] == "medication_question"
    assert body["content"]["explanation"] == AR_WARNING
    assert body["content"]["advice"] == ["اقرأ المواد الفعالة المكتوبة على علبة دواء البرد."]
    assert body["medical"]["symptoms"] == []  # the medicine statement is not a symptom
    assert body["medical"]["emergency"] is False
    assert body["specialty"] is None
