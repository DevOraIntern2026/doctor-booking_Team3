"""Severely high blood-pressure readings: high without warning signs, emergency with them."""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import guard_blood_pressure_answer, remove_questions_about_negated_symptoms
from app.services.pii_service import sanitize_pii
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_severe_blood_pressure_reading
from tests.fakes import model_output

client = TestClient(app)

AR_BP = "ضغطي 180/120"
EN_BP = "My blood pressure is 180/120"
AR_BP_NO_SIGNS = "ضغطي 180/120 ومفيش ألم صدر ولا ضيق نفس"
EMERGENCIES = [
    "ضغطي 180/120 وعندي ألم شديد في الصدر",
    "BP 180/120 and I have trouble speaking",
    "ضغطي 185/110 ومش شايف كويس وزغللة",
    "My BP is 182/124 and my left arm is numb",
    "ضغطي 180/120 وعندي ضيق في التنفس",
]


# --- Safety layer -------------------------------------------------------------------------


@pytest.mark.parametrize("message", [AR_BP, EN_BP, AR_BP_NO_SIGNS, "ضغطي 190 على 100", "ضغطي 150/125"])
def test_severe_reading_without_warning_signs_is_high_not_emergency(message):
    result = assess_safety(message)
    assert result.risk_level == "high"
    assert result.emergency_detected is False
    assert "severe_blood_pressure" in result.matched_signals
    assert is_severe_blood_pressure_reading(message)


@pytest.mark.parametrize("message", EMERGENCIES)
def test_severe_reading_with_warning_signs_is_an_emergency(message):
    result = assess_safety(message)
    assert result.emergency_detected is True
    assert "severe_blood_pressure_with_warning_signs" in result.matched_signals


@pytest.mark.parametrize(
    "message",
    ["ضغطي 140/90", "My blood pressure was 180/120 last year", "What does a blood pressure of 180/120 mean?", "السكر 250"],
)
def test_other_readings_and_contexts_are_not_flagged(message):
    assert "severe_blood_pressure" not in assess_safety(message).matched_signals


def test_negated_chest_pain_with_waw_prefix_is_negated():
    # "ومفيش" (with و) is a negation, like "مفيش".
    assert "chest_pain" not in assess_safety(AR_BP_NO_SIGNS).matched_signals


@pytest.mark.parametrize("message", EMERGENCIES[:2])
def test_emergency_short_circuits_before_the_model(fake_model, monkeypatch, message):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    body = client.post("/chat", json={"request_id": "r", "message": message}).json()
    assert calls == [] and fake_model.calls == []
    assert body["medical"] == {"symptoms": [], "duration": None, "urgency": "critical", "emergency": True}


# --- PII regression -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "text", ["ضغطي 180/120", "حرارتي 38.5", "السكر 250", "الدكتور قالي آخد 500 مجم باراسيتامول", "BP 180/120"]
)
def test_medical_values_survive_pii_sanitization(text):
    result = sanitize_pii(text)
    assert result.sanitized_text == text
    assert result.entities == []


# --- Instruction --------------------------------------------------------------------------


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


@pytest.mark.parametrize("message", [AR_BP, EN_BP, AR_BP_NO_SIGNS])
def test_blood_pressure_instruction_added(message):
    prompt = system_prompt_for(message)
    assert "severely high blood-pressure reading and no warning signs" in prompt
    assert 'urgency="high",\nemergency=false' in prompt
    assert "A single reading is not a diagnosis" in prompt
    for filler in ("salt", "ملح", "اشرب ماء", "stress", "التوتر", "cardiologist"):
        assert filler not in prompt[prompt.index("severely high blood-pressure") :]


def test_no_blood_pressure_instruction_for_normal_readings():
    assert "severely high blood-pressure" not in system_prompt_for("ضغطي 120/80")


# --- Guard --------------------------------------------------------------------------------


def bp_answer(**overrides) -> AIModelOutput:
    payload = model_output(
        content={
            "summary": "Your reading of 180/120 is very high.",
            "explanation": "A reading of 180/120 is very high and indicates severe hypertension. A single reading is not a diagnosis.",
            "advice": [
                "Sit and rest quietly, then measure again.",
                "Drink more water to lower your blood pressure.",
                "Reduce salt in your diet.",
                "Try to reduce stress and sleep more.",
                "Measure again after resting; drink water before measuring is not needed.",
            ],
            "red_flags": ["Chest pain", "Mood changes", "Heart fluctuations", "Feeling tired", "Trouble speaking"],
            "when_to_seek_care": (
                "Seek emergency care with chest pain or trouble speaking. "
                "See a doctor if it affects your daily activities."
            ),
        },
        follow_up={
            "needed": True,
            "questions": [
                "Did you measure it again after resting?",
                "Are you sleeping well?",
                "Are you taking antibiotics or aspirin?",
                "Do you take blood pressure medication?",
            ],
        },
        recommendation={"doctor_needed": True, "specialty_id": "cardiology", "specialty_reason": "Usually treated by a cardiologist."},
    )
    payload.update(overrides)
    return AIModelOutput.model_validate(payload)


def test_guard_keeps_the_immediate_decision_and_removes_filler():
    guarded = guard_blood_pressure_answer(bp_answer(), EN_BP)
    assert guarded.content.explanation == "A single reading is not a diagnosis."
    assert guarded.content.advice == [
        "Sit and rest quietly, then measure again.",
        "Measure again after resting; drink water before measuring is not needed.",
    ]
    assert guarded.content.red_flags == ["Chest pain", "Trouble speaking"]
    assert guarded.content.when_to_seek_care == "Seek emergency care with chest pain or trouble speaking."
    assert guarded.follow_up.questions == ["Did you measure it again after resting?", "Do you take blood pressure medication?"]
    assert guarded.recommendation.specialty_id is None


@pytest.mark.parametrize(
    "sentence",
    [
        "هذه القراءة تدل على أنك مصاب بارتفاع ضغط مزمن.",
        "This means you have hypertension.",
        "This is a hypertensive crisis.",
    ],
)
def test_diagnosis_from_one_reading_is_removed(sentence):
    output = bp_answer(content={**bp_answer().content.model_dump(), "explanation": f"القراءة مرتفعة جدًا. {sentence}"})
    assert guard_blood_pressure_answer(output, AR_BP).content.explanation == "القراءة مرتفعة جدًا."


def test_guard_ignores_messages_without_a_severe_reading():
    output = bp_answer()
    assert guard_blood_pressure_answer(output, "ضغطي 120/80") == output


def test_internal_medicine_routing_is_kept():
    output = bp_answer(recommendation={"doctor_needed": True, "specialty_id": "internal_medicine", "specialty_reason": "تقييم."})
    assert guard_blood_pressure_answer(output, AR_BP).recommendation.specialty_id == "internal_medicine"


# --- Questions about negated symptoms -----------------------------------------------------


def test_questions_about_negated_symptoms_are_removed():
    output = bp_answer(
        follow_up={
            "needed": True,
            "questions": [
                "هل عندك ألم في الصدر أو ضيق في التنفس؟",
                "هل أعدت قياس الضغط بعد الراحة؟",
                "هل لاحظت ضعفًا أو تنميلًا أو صعوبة في الكلام؟",
            ],
        }
    )
    guarded = remove_questions_about_negated_symptoms(output, AR_BP_NO_SIGNS)
    assert guarded.follow_up.questions == ["هل أعدت قياس الضغط بعد الراحة؟", "هل لاحظت ضعفًا أو تنميلًا أو صعوبة في الكلام؟"]


@pytest.mark.parametrize("message", [AR_BP, "I had chest pain years ago and my BP is 180/120"])
def test_questions_kept_when_the_symptom_was_not_negated(message):
    output = bp_answer(follow_up={"needed": True, "questions": ["Do you have chest pain or shortness of breath?"]})
    assert remove_questions_about_negated_symptoms(output, message) == output


# --- /chat --------------------------------------------------------------------------------


def test_chat_blood_pressure_contract(fake_model):
    fake_model.response = bp_answer(medical_analysis={"symptoms": [], "duration": None, "urgency": "medium", "emergency": False}).model_dump()
    body = client.post("/chat", json={"request_id": "r", "message": EN_BP}).json()
    assert body["medical"]["urgency"] == "high"  # the safety floor
    assert body["medical"]["emergency"] is False
    assert body["specialty"] is None
    assert "Sit and rest quietly, then measure again." in body["content"]["advice"]
    assert not any("salt" in a.lower() or "water to lower" in a.lower() for a in body["content"]["advice"])
