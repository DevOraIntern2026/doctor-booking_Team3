"""Negated symptoms in mixed Arabic-English text are absent, not symptoms.

"دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty" = my arm is not numb now, my speech is
clear and there is no speech difficulty. The model returned numbness with original_text
"دراعي مش numb دلوقتي" and routed to neurology. Negation is now decided deterministically on
concepts, whatever language the negation and the symptom word are in. Inability ("مش قادر أتكلم",
"مش حاسس بدراعي") stays a symptom.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import remove_negated_symptoms
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import (
    affirmed_concepts,
    assess_safety,
    denied_concepts,
    is_denial_only,
    is_denied_span,
)
from tests.fakes import model_output

client = TestClient(app)

DENIAL_ONLY = {
    # Required 1-3.
    "دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty": {"numbness", "speech_difficulty"},
    "مفيش numbness في دراعي ومفيش مشكلة في الكلام": {"numbness", "speech_difficulty"},
    "I don't have تنميل and my speech is clear": {"numbness", "speech_difficulty"},
    # Other forms from the specification.
    "دراعي مش numb": {"numbness"},
    "مفيش numbness": {"numbness"},
    "no تنميل في إيدي": {"numbness"},
    "مفيش speech difficulty": {"speech_difficulty"},
    "my speech طبيعي": {"speech_difficulty"},
    "speech بتاعي واضح": {"speech_difficulty"},
    "كلامي واضح": {"speech_difficulty"},
    "بتكلم طبيعي": {"speech_difficulty"},
    "my speech is normal": {"speech_difficulty"},
    "دراعي طبيعي": {"numbness", "weakness"},
    "arm بتاعي طبيعي": {"numbness", "weakness"},
    "مفيش تنميل ومفيش ضعف": {"numbness", "weakness"},
    "no numbness, no weakness": {"numbness", "weakness"},
    "مش حاسس بتنميل": {"numbness"},
    # Required 8: existing single-language denial.
    "معنديش ضيق في التنفس": {"shortness_of_breath"},
}

# Inability or lost feeling is a PRESENT symptom (required 5 and 7, and the contrasts).
INABILITY_IS_PRESENT = {
    "مش قادر أتكلم كويس": "speech_difficulty",
    "مش قادر أتكلم": "speech_difficulty",
    "I can't speak properly": "speech_difficulty",
    "مش قادر أحرك دراعي": "weakness",
    "I can't move my arm": "weakness",
    "مش حاسس بدراعي": "numbness",
    "I can't feel my arm": "numbness",
}


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


def chat(message: str, history: list[str] | None = None) -> dict:
    turns = [{"role": "user", "content": text} for text in history or []]
    response = client.post("/chat", json={"request_id": "r", "message": message, "history": turns})
    assert response.status_code == 200, response.text
    return response.json()


# --- Concept polarity -----------------------------------------------------------------------


@pytest.mark.parametrize(("message", "denied"), DENIAL_ONLY.items())
def test_denied_concepts_in_any_language_mix(message, denied):
    assert denied_concepts(message) == denied
    assert affirmed_concepts(message) == set()
    assert is_denial_only(message) is True
    assert assess_safety(message).emergency_detected is False


@pytest.mark.parametrize(("message", "concept"), INABILITY_IS_PRESENT.items())
def test_inability_is_a_present_symptom_not_a_negation(message, concept):
    assert concept in affirmed_concepts(message)
    assert concept not in denied_concepts(message)
    assert is_denial_only(message) is False


def test_one_negated_concept_does_not_remove_another_positive_one():
    # Required 6.
    message = "دراعي مش numb بس مش قادر أتكلم كويس"
    assert denied_concepts(message) == {"numbness"}
    assert affirmed_concepts(message) == {"speech_difficulty"}
    assert is_denial_only(message) is False
    assert assess_safety(message).emergency_detected is True  # speech difficulty now


def test_positive_code_switched_symptoms_are_present_and_critical():
    # Required 4.
    message = "دراعي numb دلوقتي وكلامي مش واضح"
    assert affirmed_concepts(message) == {"numbness", "speech_difficulty"}
    assert denied_concepts(message) == set()
    assert assess_safety(message).emergency_detected is True


@pytest.mark.parametrize(
    "message",
    [
        "مفيش تنميل بس رجلي بتوجعني",  # another problem is reported
        "معنديش سخونية بس عندي كحة",
        "مفيش تنميل، ده طبيعي؟",  # a question
        "من خمس سنين كان عندي تنميل ومحصلتش تاني",  # history, not a denial
        "الصداع مش شديد",  # "not severe" is not "no headache"
        "مش بس صداع",
        "I don't know why I have a headache",
    ],
)
def test_other_messages_are_not_denial_only(message):
    assert is_denial_only(message) is False


# --- Symptom spans ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "span", "denied"),
    [
        ("دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty", "دراعي مش numb دلوقتي", True),
        ("دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty", "speech difficulty", True),
        ("دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty", "كلامي واضح", True),
        ("I don't have تنميل and my speech is clear", "تنميل", True),
        ("no تنميل في إيدي", "تنميل في إيدي", True),
        ("دراعي مش numb بس مش قادر أتكلم كويس", "دراعي مش numb", True),
        ("دراعي مش numb بس مش قادر أتكلم كويس", "مش قادر أتكلم كويس", False),
        ("مش قادر أتكلم كويس", "مش قادر أتكلم كويس", False),
        ("مش حاسس بدراعي", "مش حاسس بدراعي", False),
        ("دراعي numb دلوقتي وكلامي مش واضح", "كلامي مش واضح", False),
        ("دراعي numb دلوقتي وكلامي مش واضح", "دراعي numb", False),
    ],
)
def test_denied_span(message, span, denied):
    assert is_denied_span(message, span) is denied


def answer_with_symptoms(*symptoms: tuple[str, str], language: str = "ar") -> dict:
    """The model's answer: the given symptoms, neurology routing, advice, red flags, questions."""
    arabic = language == "ar"
    return model_output(
        language={"detected": "mixed", "response_language": language},
        content={
            "summary": "ذكرت أن دراعك ليس فيه تنميل الآن وأن كلامك واضح." if arabic else "You said your arm is not numb.",
            "explanation": (
                "عدم وجود تنميل أو صعوبة في الكلام أمر مطمئن بخصوص هذه الأعراض تحديدًا."
                if arabic else "Not having numbness or speech trouble is reassuring about these symptoms."
            ),
            "advice": ["اشرب كمية كافية من الماء.", "احصل على قسط كاف من النوم."] if arabic else ["Drink water."],
            "red_flags": ["ضعف مفاجئ في جانب واحد من الجسم."] if arabic else ["Sudden weakness on one side."],
            "when_to_seek_care": "إذا ظهر تنميل مفاجئ، اطلب رعاية طبية." if arabic else "If numbness appears, seek care.",
        },
        medical_analysis={
            "symptoms": [{"id": i, "original_text": t} for i, t in symptoms],
            "duration": "دلوقتي" if arabic else "now",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={
            "needed": True,
            "questions": ["هل لديك صعوبة في الكلام؟", "هل عندك تنميل؟"] if arabic
            else ["Do you have trouble speaking?", "Do you have numbness?"],
        },
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "التنميل من اختصاص الأعصاب."},
    )


def assert_denial_only_contract(body: dict) -> None:
    assert body["medical"]["symptoms"] == []
    assert body["medical"]["urgency"] == "low"
    assert body["medical"]["emergency"] is False
    assert body["medical"]["duration"] is None
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["content"]["advice"] == []
    assert body["content"]["red_flags"] == []
    assert body["content"]["when_to_seek_care"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}


# --- /chat ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("message", "symptoms", "language"),
    [
        (
            "دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty",
            [("numbness", "دراعي مش numb دلوقتي"), ("speech_difficulty", "speech difficulty")],
            "ar",
        ),
        (
            "مفيش numbness في دراعي ومفيش مشكلة في الكلام",
            [("numbness", "numbness في دراعي"), ("speech_difficulty", "مشكلة في الكلام")],
            "ar",
        ),
        ("I don't have تنميل and my speech is clear", [("numbness", "تنميل")], "ar"),
    ],
)
def test_denial_only_message_has_no_symptoms_routing_or_filler(fake_model, model_spy, message, symptoms, language):
    fake_model.response = answer_with_symptoms(*symptoms, language=language)
    body = chat(message)
    assert len(model_spy) == 1  # not an emergency: answered by the model, then normalized
    assert_denial_only_contract(body)


def test_positive_code_switched_symptoms_short_circuit(fake_model, model_spy):
    # Required 4.
    body = chat("دراعي numb دلوقتي وكلامي مش واضح")
    assert model_spy == [] and fake_model.calls == []
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["urgency"] == "critical"


@pytest.mark.parametrize("message", ["مش قادر أتكلم كويس", "دراعي مش numb بس مش قادر أتكلم كويس"])
def test_inability_to_speak_short_circuits(fake_model, model_spy, message):
    # Required 5 and 6: speech difficulty stays positive.
    body = chat(message)
    assert model_spy == [] and fake_model.calls == []
    assert body["medical"]["emergency"] is True


def test_negated_span_is_removed_and_positive_one_kept():
    # Required 6 at the guard level: only the negated symptom goes.
    message = "دراعي مش numb بس مش قادر أتكلم كويس"
    output = AIModelOutput.model_validate(
        answer_with_symptoms(("numbness", "دراعي مش numb"), ("speech_difficulty", "مش قادر أتكلم كويس"))
    )
    guarded = remove_negated_symptoms(output, message)
    assert [(s.id, s.original_text) for s in guarded.medical_analysis.symptoms] == [
        ("speech_difficulty", "مش قادر أتكلم كويس")
    ]


def test_lost_feeling_in_the_arm_is_kept_as_a_symptom(fake_model, model_spy):
    # Required 7: "مش حاسس بدراعي" is not "no symptom".
    fake_model.response = answer_with_symptoms(("numbness", "مش حاسس بدراعي"))
    body = chat("مش حاسس بدراعي")
    assert len(model_spy) == 1
    assert body["medical"]["symptoms"] == [{"id": "numbness", "original_text": "مش حاسس بدراعي"}]
    # Triage audit: not enough information yet, so interactive triage, not routing.
    assert body["medical"]["urgency"] in {"medium", "high"} and body["medical"]["emergency"] is False
    assert body["specialty"] is None
    assert body["follow_up"]["needed"] is True and body["follow_up"]["questions"]
    assert body["content"]["red_flags"]


def test_existing_negated_breathing_message(fake_model):
    # Required 8.
    fake_model.response = answer_with_symptoms(("shortness_of_breath", "ضيق في التنفس"))
    body = chat("معنديش ضيق في التنفس")
    assert_denial_only_contract(body)
    assert assess_safety("معنديش ضيق في التنفس").emergency_detected is False


def test_denied_symptoms_are_not_asked_again_when_another_symptom_is_answered(fake_model):
    message = "دراعي مش numb وكلامي واضح بس عندي صداع من امبارح"
    payload = answer_with_symptoms(("numbness", "دراعي مش numb"), ("headache", "صداع"))
    payload["follow_up"]["questions"] = ["هل لديك صعوبة في الكلام؟", "هل عندك تنميل؟", "هل الصداع شديد؟"]
    fake_model.response = payload
    body = chat(message)
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["headache"]
    assert body["follow_up"]["questions"] == ["هل الصداع شديد؟"]


def test_denial_after_an_earlier_problem_keeps_the_answer(fake_model):
    # "مفيش تنميل" can answer a follow-up question about an earlier complaint.
    fake_model.response = answer_with_symptoms(("headache", "صداع"))
    body = chat("مفيش تنميل ومفيش ضعف", history=["عندي صداع جامد من امبارح"])
    assert body["specialty"] is not None
    assert body["content"]["advice"]


def test_denied_symptoms_instruction_names_cross_language_denials():
    request = AIRequest(request_id="r", message="دراعي مش numb بس عندي صداع")
    prompt = build_model_messages(preprocess_request(request))[0]["content"]
    assert "The user explicitly said they do NOT have: numbness." in prompt


# --- Lost feeling or movement is never described as absent ----------------------------------


def test_lost_feeling_answer_described_as_absent_is_corrected(fake_model):
    # What the real model wrote for "مش حاسس بدراعي": the negated-only template.
    payload = answer_with_symptoms(("numbness", "مش حاسس بدراعي"))
    payload["content"].update(
        summary="أنت ذكرت أنك لا تعاني حاليًا من تنميل في اليد أو الذراع.",
        explanation="عدم الشعور بدراعي أمر مطمئن بالنسبة لهذا العرض.",
        advice=["حاول أن تتحرك ببطء وراقب ما إذا كان الإحساس يعود بمرور الوقت", "اشرب ماء بانتظام", "اطلب تقييمًا طبيًا."],
        when_to_seek_care="إذا ظهرت أي من علامات التحذير الخطيرة، اطلب رعاية طبية عاجلة فورًا. وإذا استمر فقدان الإحساس، راجع الطبيب.",
    )
    fake_model.response = payload
    body = chat("مش حاسس بدراعي")
    assert body["content"]["summary"] == "ذكرت أنك فقدت الإحساس أو الحركة في جزء من جسمك."
    assert body["content"]["explanation"].startswith("فقدان الإحساس أو الحركة له أسباب مختلفة")
    assert body["content"]["advice"] == ["اطلب تقييمًا طبيًا."]
    # The triage escalation text (fixed), with no "if it persists" condition.
    assert body["content"]["when_to_seek_care"].startswith("إذا بدأ التنميل فجأة ومعه ضعف")
    assert "استمر" not in body["content"]["when_to_seek_care"]
    assert body["medical"]["symptoms"] == [{"id": "numbness", "original_text": "مش حاسس بدراعي"}]


@pytest.mark.parametrize(
    ("message", "present"),
    [
        ("مش حاسس بدراعي", "ذكرت أنك لا تشعر بذراعك"),
        ("I can't feel my arm", "You said you cannot feel your arm"),
        ("مش قادر أحرك دراعي", "ذكرت أنك لا تشعر بذراعك"),
    ],
)
def test_lost_function_instruction(message, present):
    prompt = build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]
    assert "The user reports LOST feeling or movement" in prompt
    assert present in prompt


@pytest.mark.parametrize("message", ["مش حاسس بتنميل", "دراعي مش numb", "عندي صداع"])
def test_lost_function_instruction_not_added_otherwise(message):
    prompt = build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]
    assert "LOST feeling or movement" not in prompt
