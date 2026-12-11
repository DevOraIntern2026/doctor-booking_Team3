"""User-facing text never points at response fields or malformed placeholders."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.prompts.medical_system_prompt import MEDICAL_SYSTEM_PROMPT
from app.schemas.model_output import AIModelOutput
from app.services.model_service import ModelServiceError
from app.services.output_guard import remove_internal_references
from tests.fakes import model_output

client = TestClient(app)


def with_content(**content) -> AIModelOutput:
    payload = model_output()
    payload["content"] = {**payload["content"], **content}
    return AIModelOutput.model_validate(payload)


@pytest.mark.parametrize(
    ("when", "expected"),
    [
        (
            "إذا استمر الصداع راجع طبيبًا. أما الأعراض المذكورة في 'الذكاء' فهي تطلب مساعدة طبية فورية.",
            "إذا استمر الصداع راجع طبيبًا.",
        ),
        (
            "راجع طبيبًا إذا ساء الصداع. إذا ظهرت أي إشارات طارئة مثل ما ورد في 'الذين'، اذهب للطوارئ.",
            "راجع طبيبًا إذا ساء الصداع.",
        ),
        ("See a doctor if it gets worse. Seek care for anything in the red flags field.", "See a doctor if it gets worse."),
        ("See a doctor soon. Check red_flags for warning signs.", "See a doctor soon."),
        ("Seek emergency care for any of the signs in the section above.", None),
    ],
)
def test_internal_reference_sentences_are_removed(when, expected):
    guarded = remove_internal_references(with_content(when_to_seek_care=when))
    assert guarded.content.when_to_seek_care == expected


@pytest.mark.parametrize(
    "text",
    [
        "إذا ظهرت أي من علامات التحذير الخطيرة، اطلب الرعاية الطارئة فورًا.",
        "اذهب إلى أقرب قسم طوارئ فورًا.",
        "اطلب المساعدة في قسم الطوارئ إذا ساءت الأعراض.",
        "If any serious warning signs appear, get emergency care right away.",
        "Seek emergency care if you have chest pain, fainting or trouble speaking.",
        "الأعراض المذكورة تحتاج إلى تقييم طبي.",  # the user's own symptoms, no placeholder
    ],
)
def test_natural_wording_is_kept(text):
    output = with_content(when_to_seek_care=text, advice=[text])
    assert remove_internal_references(output) == output


def test_list_items_questions_and_reason_are_cleaned():
    payload = model_output()
    payload["content"]["advice"] = ["Eat smaller meals.", "Follow the advice section above."]
    payload["content"]["red_flags"] = ["Blood in stool.", "Anything listed in the red flags section."]
    payload["follow_up"] = {"needed": True, "questions": ["Did you read the follow_up field?"]}
    payload["recommendation"] = {
        "doctor_needed": True,
        "specialty_id": "gastroenterology",
        "specialty_reason": "Digestive symptoms. See the when_to_seek_care field.",
    }
    guarded = remove_internal_references(AIModelOutput.model_validate(payload))
    assert guarded.content.advice == ["Eat smaller meals."]
    assert guarded.content.red_flags == ["Blood in stool."]
    assert guarded.follow_up.questions == [] and guarded.follow_up.needed is False
    assert guarded.recommendation.specialty_reason == "Digestive symptoms."


def test_answer_rejected_if_explanation_is_only_a_reference():
    with pytest.raises(ModelServiceError):
        remove_internal_references(with_content(explanation="See the red flags section for details."))


def test_chat_applies_the_reference_guard(fake_model):
    payload = model_output()
    payload["content"]["when_to_seek_care"] = "See a doctor if it continues. Also check the red_flags list."
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": "I have stomach pain"}).json()
    assert body["content"]["when_to_seek_care"] == "See a doctor if it continues."


def test_prompt_uses_natural_wording_and_doctor_names():
    for phrase in (
        "إذا ظهرت أي من علامات التحذير الخطيرة",
        "if any\n  serious warning signs appear",
        '"طبيب الأعصاب"',
        "يمكن لطبيب الأعصاب تقييم الصداع",
    ):
        assert phrase in MEDICAL_SYSTEM_PROMPT
    # The unwanted phrasings are not quoted in the prompt (the model copies quoted phrases).
    for phrase in ("طبيب العصبية", "الصداع المتكرر يرتبط بمشاكل في الجهاز العصبي", "الذكّر"):
        assert phrase not in MEDICAL_SYSTEM_PROMPT
