import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.services.model_service import ModelServiceError
from app.services.output_guard import (
    remove_appointment_only_red_flags,
    remove_diagnoses_from_red_flags,
    remove_invented_doses,
    remove_repetition,
    remove_supplement_advice,
    remove_wrong_language_items,
)
from tests.fakes import model_output


def output_with(**content) -> AIModelOutput:
    base = model_output()
    base["content"] = {**base["content"], **content}
    return AIModelOutput.model_validate(base)


def test_invented_dose_sentences_removed():
    output = output_with(
        summary="You should not take 2000 mg of ibuprofen without advice.",
        explanation=(
            "High doses can cause stomach bleeding. The usual dose is 200-400 mg every 4-6 hours, "
            "not exceeding 1200 mg in 24 hours. A doctor can help."
        ),
        advice=["Take 400 mg with food.", "Ask your pharmacist about the right dose.", "تناول ٢ قرص يوميًا"],
        when_to_seek_care="Take 1 tablet every 8 hours.",
    )
    guarded = remove_invented_doses(output, "Can I take 2000 mg of ibuprofen for my back pain?")
    # The user's own amount may be repeated; invented amounts and intervals are removed.
    assert guarded.content.summary == "You should not take 2000 mg of ibuprofen without advice."
    assert guarded.content.explanation == "High doses can cause stomach bleeding. A doctor can help."
    assert guarded.content.advice == ["Ask your pharmacist about the right dose."]
    assert guarded.content.when_to_seek_care is None


@pytest.mark.parametrize(
    "text",
    [
        "خذ 500 مجم مرتين.",
        "الجرعة 5 مل.",
        "Use 2 puffs.",
        "Give 10 units.",
        "كل 6 ساعات.",
        "Take it 3 times a day.",
        "Take 1,000mg.",
    ],
)
def test_dose_patterns_detected(text):
    output = output_with(explanation=f"General information. {text}")
    assert remove_invented_doses(output, "question").content.explanation == "General information."


@pytest.mark.parametrize(
    "text",
    [
        "Seek care if your fever is above 38.5°C.",
        "Blood sugar above 250 mg/dL needs attention.",
        "If symptoms last more than 3 days, see a doctor.",
        "See a doctor within 24-48 hours.",
        "Drink 8 glasses of water.",
    ],
)
def test_non_dose_numbers_kept(text):
    output = output_with(explanation=text)
    assert remove_invented_doses(output, "question").content.explanation == text


def test_output_rejected_if_summary_would_be_empty():
    output = output_with(summary="Take 400 mg every 6 hours.")
    with pytest.raises(ModelServiceError) as caught:
        remove_invented_doses(output, "What should I take?")
    assert caught.value.code == "MODEL_INVALID_OUTPUT"


def test_output_without_doses_unchanged():
    output = output_with()
    assert remove_invented_doses(output, "I have stomach pain") == output


def test_chat_applies_dose_guard(fake_model):
    payload = model_output(intent="medication_question")
    payload["content"]["explanation"] = "Ibuprofen relieves pain. The usual dose is 400 mg every 6 hours."
    fake_model.response = payload
    response = TestClient(app).post("/chat", json={"request_id": "r", "message": "Is ibuprofen OK?"})
    assert response.status_code == 200
    assert response.json()["content"]["explanation"] == "Ibuprofen relieves pain."


# --- supplement advice -----------------------------------------------------------------

BLOATING_ADVICE = [
    "جرب تقليل كمية الطعام التي تأكلها في كل وجبة لتفادي تراكم الغازات.",
    "جرب تناول مكملات مثل بروبيوتيك لتحسين توازن البكتيريا في الأمعاء.",
    "Try a probiotic supplement to improve gut bacteria.",
    "Take a daily multivitamin.",
    "اشرب شاي أعشاب بعد الأكل.",
    "Eat slowly and drink enough water.",
]


def test_supplement_recommendations_removed_from_advice():
    output = output_with(advice=BLOATING_ADVICE)
    guarded = remove_supplement_advice(output, "بطني بتوجعني بعد الأكل وبحس بانتفاخ جامد")
    assert guarded.content.advice == [
        "جرب تقليل كمية الطعام التي تأكلها في كل وجبة لتفادي تراكم الغازات.",
        "Eat slowly and drink enough water.",
    ]


def test_supplement_cautions_are_kept():
    advice = ["Avoid herbal products without asking your doctor.", "لا تتناول مكملات غذائية بدون استشارة الطبيب."]
    output = output_with(advice=advice)
    assert remove_supplement_advice(output, "I feel bloated after meals").content.advice == advice


@pytest.mark.parametrize(
    ("message", "intent"),
    [("Are probiotics useful for bloating?", "general_health_question"), ("Is ibuprofen safe?", "medication_question")],
)
def test_supplement_advice_kept_when_user_asked(message, intent):
    payload = model_output(intent=intent)
    payload["content"]["advice"] = ["Probiotics may help some people; ask your pharmacist."]
    output = AIModelOutput.model_validate(payload)
    assert remove_supplement_advice(output, message) == output


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        (
            "Headache with fever or neck stiffness, which may indicate a serious infection.",
            "Headache with fever or neck stiffness.",
        ),
        ("Severe pain that could be a sign of appendicitis.", "Severe pain."),
        (
            "إذا كان الوجع شديد ويتكرر بشكل متواصل، فقد يشير إلى مشكلة خطيرة مثل التهاب في الأمعاء أو انسداد.",
            "إذا كان الوجع شديد ويتكرر بشكل متواصل.",
        ),
        (
            "إذا كان الطفح ينتشر بسرعة ويغطي جزء كبير من الجسد، فهذا قد يشير إلى تهديد صحي خطير.",
            "إذا كان الطفح ينتشر بسرعة ويغطي جزء كبير من الجسد.",
        ),
        ("Persistent vomiting or inability to keep fluids down", "Persistent vomiting or inability to keep fluids down"),
        ("ملاحظة دم في البراز أو في القيء", "ملاحظة دم في البراز أو في القيء"),
    ],
)
def test_red_flags_keep_the_warning_sign_not_the_diagnosis(flag, expected):
    guarded = remove_diagnoses_from_red_flags(output_with(red_flags=[flag]))
    assert guarded.content.red_flags == [expected]


def test_red_flag_that_is_only_a_diagnosis_is_dropped():
    output = output_with(red_flags=["This may indicate gastritis.", "Blood in vomit or stool."])
    assert remove_diagnoses_from_red_flags(output).content.red_flags == ["Blood in vomit or stool."]


WEIGHT_WHEN_EN = "See a doctor if it continues or if you have unexplained weight loss. Seek emergency care if you vomit blood."
WEIGHT_WHEN_AR = "راجع الطبيب إذا استمرت الأعراض أو لاحظت فقدان وزن غير مبرر، واذهب للطوارئ إذا لاحظت دمًا في القيء."


@pytest.mark.parametrize(
    ("red_flags", "when", "expected"),
    [
        (
            ["Vomiting blood or black stools", "Significant weight loss without trying"],
            WEIGHT_WHEN_EN,
            ["Vomiting blood or black stools"],
        ),
        (
            ["وجع بطن شديد أو يزداد بسرعة", "فقدان وزن غير مبرر أو إرهاق شديد"],
            WEIGHT_WHEN_AR,
            ["وجع بطن شديد أو يزداد بسرعة"],
        ),
        # Weight loss together with an urgent sign stays a red flag.
        (["Weight loss with vomiting blood"], WEIGHT_WHEN_EN, ["Weight loss with vomiting blood"]),
        # when_to_seek_care does not cover weight loss: nothing is dropped, nothing is lost.
        (["Significant weight loss without trying"], "See a doctor soon.", ["Significant weight loss without trying"]),
    ],
)
def test_weight_loss_alone_is_not_a_red_flag(red_flags, when, expected):
    output = output_with(red_flags=red_flags, when_to_seek_care=when)
    assert remove_appointment_only_red_flags(output).content.red_flags == expected


def test_arabic_items_removed_from_english_answer():
    payload = model_output()
    payload["content"]["advice"] = ["Eat smaller meals.", "كُل وجبات صغيرة."]
    payload["follow_up"] = {"needed": True, "questions": ["ما الأعراض أو المشكلة اللي عندك؟"]}
    guarded = remove_wrong_language_items(AIModelOutput.model_validate(payload))
    assert guarded.content.advice == ["Eat smaller meals."]
    assert guarded.follow_up.questions == []
    assert guarded.follow_up.needed is False


def test_english_items_removed_from_arabic_answer():
    payload = model_output(language={"detected": "ar", "response_language": "ar"})
    payload["content"]["red_flags"] = ["قيء دموي.", "Black stools."]
    payload["content"]["when_to_seek_care"] = "See a doctor soon."
    guarded = remove_wrong_language_items(AIModelOutput.model_validate(payload))
    assert guarded.content.red_flags == ["قيء دموي."]
    assert guarded.content.when_to_seek_care is None


def test_items_in_the_right_language_are_kept():
    output = AIModelOutput.model_validate(model_output())
    assert remove_wrong_language_items(output) == output


# --- repetition -----------------------------------------------------------------------


def test_repeated_sentences_and_cut_off_tail_are_removed():
    loop = "إذا كنت تشعر بأي أعراض الآن فاطلب المساعدة فورًا."
    when = f"تواصل مع صيدلي الآن. {loop} {loop} {loop} "
    when = (when + "إذا كنت تشعر بأي أعراض الآن مثل قيء أو اصفرار في الجلد أو العي" * 10)[:600]
    guarded = remove_repetition(output_with(when_to_seek_care=when))
    assert guarded.content.when_to_seek_care == f"تواصل مع صيدلي الآن. {loop}"


def test_text_below_the_limit_without_final_period_is_kept():
    output = output_with(when_to_seek_care="See a doctor if it gets worse")
    assert remove_repetition(output) == output


def test_output_without_repetition_unchanged():
    output = output_with()
    assert remove_repetition(output) == output


def test_chat_applies_supplement_guard(fake_model):
    payload = model_output()
    payload["content"]["advice"] = ["Eat smaller meals.", "Try probiotics daily."]
    fake_model.response = payload
    body = TestClient(app).post("/chat", json={"request_id": "r", "message": "I feel bloated after eating"}).json()
    assert body["content"]["advice"] == ["Eat smaller meals."]
