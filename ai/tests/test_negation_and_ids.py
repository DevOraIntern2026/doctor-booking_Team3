"""Denied symptoms are not asked about again; one canonical symptom id per concept."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import (
    _without_denied_items,
    canonical_symptom_id,
    canonicalize_symptom_ids,
    remove_questions_about_negated_symptoms,
)
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, denied_concepts
from tests.fakes import model_output

client = TestClient(app)

EN_DENIED = "My blood pressure is 180/120, but I don't have trouble speaking or numbness in my arms."
AR_DENIED = "ضغطي 180/120 بس معنديش صعوبة في الكلام ولا تنميل في دراعي"


# --- Denied concepts ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "denied"),
    [
        (EN_DENIED, {"speech_difficulty", "numbness"}),
        (AR_DENIED, {"speech_difficulty", "numbness"}),
        ("ضغطي 180/120 ومفيش ألم صدر ولا ضيق نفس", {"chest_pain", "shortness_of_breath"}),
        ("I have a headache but no fever and no vomiting", {"fever", "vomiting"}),
        ("عندي صداع ومعنديش سخونية", {"fever"}),
        ("I had chest pain years ago", set()),  # historical, not denied
        ("I have numbness in my arm", set()),
        ("I don't know why I feel weak", set()),  # negation does not reach "weak"
    ],
)
def test_denied_concepts(text, denied):
    assert denied_concepts(text) == denied


@pytest.mark.parametrize("message", [EN_DENIED, AR_DENIED])
def test_denied_neurological_signs_do_not_make_it_an_emergency(message):
    result = assess_safety(message)
    assert result.emergency_detected is False
    assert result.risk_level == "high"


@pytest.mark.parametrize("message", [EN_DENIED, AR_DENIED])
def test_instruction_names_the_denied_symptoms(message):
    system = build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]
    assert "explicitly said they do NOT have: numbness, trouble speaking" in system
    assert "may still be\nlisted in red_flags" in system


# --- Question editing ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "denied", "expected"),
    [
        (
            "Have you noticed weakness, numbness, trouble speaking or vision changes?",
            {"numbness", "speech_difficulty"},
            "Have you noticed weakness or vision changes?",
        ),
        (
            "هل لاحظت ضعفًا أو تنميلًا أو صعوبة في الكلام أو تغيرًا في الرؤية؟",
            {"numbness", "speech_difficulty"},
            "هل لاحظت ضعفًا أو تغيرًا في الرؤية؟",
        ),
        ("Do you have chest pain or shortness of breath?", {"chest_pain"}, "Do you have shortness of breath?"),
        ("هل عندك ألم في الصدر أو ضيق في التنفس؟", {"chest_pain", "shortness_of_breath"}, None),
        ("Do you have numbness?", {"numbness"}, None),
        ("Is the fever getting worse or staying the same?", {"fever"}, None),  # not a plain list
        ("Did you measure it again after resting?", {"chest_pain"}, "Did you measure it again after resting?"),
        (
            "Have you had any of these: weakness, numbness or fainting?",
            {"numbness"},
            "Have you had any of these: weakness or fainting?",
        ),
    ],
)
def test_denied_items_removed_from_questions(question, denied, expected):
    assert _without_denied_items(question, denied) == expected


def bp_output(questions: list[str]) -> AIModelOutput:
    payload = model_output()
    payload["content"]["red_flags"] = ["Chest pain", "New weakness or numbness on one side", "Trouble speaking"]
    payload["follow_up"] = {"needed": True, "questions": questions}
    return AIModelOutput.model_validate(payload)


def test_red_flags_keep_denied_symptoms_as_future_warning_signs():
    guarded = remove_questions_about_negated_symptoms(
        bp_output(["Have you noticed weakness, numbness, trouble speaking or vision changes?"]), EN_DENIED
    )
    assert guarded.follow_up.questions == ["Have you noticed weakness or vision changes?"]
    assert guarded.content.red_flags == ["Chest pain", "New weakness or numbness on one side", "Trouble speaking"]


def test_questions_unchanged_without_a_denial():
    output = bp_output(["Have you noticed weakness, numbness, trouble speaking or vision changes?"])
    assert remove_questions_about_negated_symptoms(output, "My blood pressure is 180/120") == output


def test_follow_up_not_needed_when_every_question_was_denied():
    guarded = remove_questions_about_negated_symptoms(
        bp_output(["هل عندك ألم في الصدر أو ضيق في التنفس؟"]), "ضغطي 180/120 ومفيش ألم صدر ولا ضيق نفس"
    )
    assert guarded.follow_up.questions == [] and guarded.follow_up.needed is False


# --- Canonical symptom ids ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("symptom_id", "canonical"),
    [
        ("high_blood_pressure_reading", "high_blood_pressure_reading"),
        ("high_blood_pressure", "high_blood_pressure_reading"),
        ("hypertension", "high_blood_pressure_reading"),
        ("elevated_blood_pressure", "high_blood_pressure_reading"),
        ("severely_elevated_blood_pressure", "high_blood_pressure_reading"),
        ("High_Blood_Pressure", "high_blood_pressure_reading"),
        ("low_blood_pressure", "low_blood_pressure"),  # a different concept
        ("high_temperature", "fever"),
        ("stomach_pain", "abdominal_pain"),
        ("dyspnea", "shortness_of_breath"),
        ("headache", "headache"),
        ("bloating", "bloating"),
    ],
)
def test_canonical_symptom_id(symptom_id, canonical):
    assert canonical_symptom_id(symptom_id) == canonical


def test_duplicate_concepts_are_merged():
    payload = model_output()
    payload["medical_analysis"]["symptoms"] = [
        {"id": "high_blood_pressure", "original_text": "180/120"},
        {"id": "hypertension", "original_text": None},
        {"id": "headache", "original_text": "headache"},
    ]
    guarded = canonicalize_symptom_ids(AIModelOutput.model_validate(payload))
    assert [s.id for s in guarded.medical_analysis.symptoms] == ["high_blood_pressure_reading", "headache"]


@pytest.mark.parametrize(
    ("message", "model_id"),
    [("ضغطي 180/120", "high_blood_pressure_reading"), ("My blood pressure is 180/120", "high_blood_pressure")],
)
def test_same_id_in_arabic_and_english(fake_model, message, model_id):
    payload = model_output()
    payload["medical_analysis"] = {
        "symptoms": [{"id": model_id, "original_text": "180/120"}],
        "duration": None,
        "urgency": "high",
        "emergency": False,
    }
    if "ضغطي" in message:
        payload["language"] = {"detected": "ar", "response_language": "ar"}
        payload["content"] = {
            "summary": "قراءة الضغط مرتفعة جدًا.",
            "explanation": "قراءة واحدة لا تكفي للتشخيص.",
            "advice": [],
            "red_flags": [],
            "when_to_seek_care": None,
        }
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert body["medical"]["symptoms"][0]["id"] == "high_blood_pressure_reading"
