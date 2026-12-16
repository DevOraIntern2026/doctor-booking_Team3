"""Neurological symptoms that happened once, long ago, and never came back are not a current problem.

"من خمس سنين دراعي كان منمل وكلامي كان تقيل ومحصلتش تاني من وقتها" = five years ago my arm was
numb and my speech was heavy, and it has not happened again since. Not an emergency, low urgency,
no specialty, no duration and nothing that describes the symptoms as ongoing for five years.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.output_guard import canonical_symptom_id, normalize_resolved_history
from app.services.preprocessing_service import preprocess_request
from app.services.prompt_service import build_model_messages
from app.services.safety_service import assess_safety, is_resolved_history, is_resolved_neurological_history
from tests.fakes import model_output

client = TestClient(app)

ARABIC_REMOTE = "من خمس سنين دراعي كان منمل وكلامي كان تقيل ومحصلتش تاني من وقتها"
ENGLISH_REMOTE = "I had arm numbness and trouble speaking five years ago, and it has never happened again."
RECURRENT = "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل"
RECENT = "من نص ساعة دراعي كان منمل وكلامي كان تقيل بس دلوقتي راح"

REMOTE_NO_RECURRENCE = [
    ARABIC_REMOTE,
    ENGLISH_REMOTE,
    "من خمس سنين دراعي كان منمل وكلامي كان تقيل ومجتش تاني",
    "من خمس سنين دراعي كان منمل ومتكررتش",
    "من خمس سنين دراعي كان منمل ومحصلتش من وقتها",
    "من خمس سنين دراعي كان منمل ومن ساعتها محصلتش",
    "من خمس سنين كلامي كان تقيل وعمرها ما حصلت تاني",
    "Five years ago I had arm numbness and it hasn't happened since.",
    "Five years ago I had trouble speaking; no recurrence since then.",
    "I had numbness in my arm five years ago. It only happened once.",
]


@pytest.fixture
def model_spy(monkeypatch):
    calls = []
    real = main.generate_medical_response
    monkeypatch.setattr(main, "generate_medical_response", lambda m, c: calls.append(m) or real(m, c))
    return calls


# --- Detection ------------------------------------------------------------------------------


@pytest.mark.parametrize("message", REMOTE_NO_RECURRENCE)
def test_remote_episode_without_recurrence_is_resolved_history(message):
    assert is_resolved_history(message) is True
    assert is_resolved_neurological_history(message) is True
    result = assess_safety(message)
    assert result.emergency_detected is False
    assert result.risk_level == "low"


def test_recurrent_ongoing_symptoms_are_not_resolved():
    # Contrast 2: "ولسه بيحصل" = it still happens.
    assert is_resolved_history(RECURRENT) is False
    assert is_resolved_neurological_history(RECURRENT) is False


def test_recent_episode_is_still_critical():
    # Contrast 3: half an hour ago, even though it is gone now.
    result = assess_safety(RECENT)
    assert result.risk_level == "critical"
    assert "neurological_warning_signs" in result.matched_signals


def test_remote_chest_pain_is_resolved_but_not_neurological():
    message = "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم"
    assert is_resolved_history(message) is True
    assert is_resolved_neurological_history(message) is False


# --- Per-turn instruction -------------------------------------------------------------------


def system_prompt_for(message: str) -> str:
    return build_model_messages(preprocess_request(AIRequest(request_id="r", message=message)))[0]["content"]


@pytest.mark.parametrize(
    ("message", "present", "absent"),
    [
        (ARABIC_REMOTE, "ولم يتكررا منذ ذلك الوقت", "have not happened since"),
        (ENGLISH_REMOTE, "have not happened since", "ولم يتكررا منذ ذلك الوقت"),
    ],
)
def test_remote_neuro_instruction_added_in_the_response_language(message, present, absent):
    prompt = system_prompt_for(message)
    assert "neurological symptoms that happened ONCE in the PAST" in prompt
    assert "duration=null" in prompt and "follow_up.needed=false" in prompt
    assert present in prompt and absent not in prompt


@pytest.mark.parametrize("message", [RECURRENT, "عندي تنميل في دراعي"])
def test_remote_neuro_instruction_not_added_for_current_symptoms(message):
    assert "neurological symptoms that happened ONCE in the PAST" not in system_prompt_for(message)


# --- Output guard ---------------------------------------------------------------------------


def ongoing_arabic_answer() -> dict:
    """What the model produced: five years of symptoms, neurology routing, ongoing wording."""
    return model_output(
        language={"detected": "ar", "response_language": "ar"},
        content={
            "summary": "الأعراض استمرت خمس سنوات وتشمل تنميل الذراع وثقل الكلام.",
            "explanation": "هذه الأعراض قد تكون مرتبطة بالأعصاب. من الجيد أنها لم تتكرر، وهذا يعني أنك بخير.",
            "advice": ["حافظ على نمط حياة صحي.", "اشرب كمية كافية من الماء."],
            "red_flags": ["ضعف مفاجئ في جانب من الجسم."],
            "when_to_seek_care": "إذا استمرت الأعراض أو ازدادت، راجع الطبيب. إذا تكررت الأعراض أو استمرت، اطلب رعاية طبية طارئة.",
        },
        medical_analysis={
            "symptoms": [
                {"id": "numbness_in_arm", "original_text": "دراعي كان منمل"},
                {"id": "trouble_speaking", "original_text": "كلامي كان تقيل"},
            ],
            "duration": "خمس سنوات",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["هل ما زالت الأعراض موجودة؟", "هل لاحظت أي تغيرات مؤخرًا؟"]},
        recommendation={
            "doctor_needed": True,
            "specialty_id": "neurology",
            "specialty_reason": "التنميل وصعوبة الكلام من اختصاص طبيب الأعصاب.",
        },
    )


def test_chat_remote_neuro_history_is_low_urgency_and_not_ongoing(fake_model, model_spy):
    fake_model.response = ongoing_arabic_answer()
    body = client.post("/chat", json={"request_id": "r", "message": ARABIC_REMOTE}).json()

    assert len(model_spy) == 1
    assert body["medical"]["emergency"] is False
    assert body["medical"]["urgency"] == "low"
    assert body["medical"]["duration"] is None
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"] == {"needed": False, "questions": []}
    assert body["content"]["advice"] == []
    # Canonical ids for the reported past symptoms.
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["numbness", "speech_difficulty"]

    text = " ".join([body["content"]["summary"], body["content"]["explanation"], body["content"]["when_to_seek_care"]])
    assert "استمرت خمس سنوات" not in text
    assert "إذا استمرت" not in text and "ازدادت" not in text and "أو استمرت" not in text
    assert "أنك بخير" not in text  # no recurrence does not prove health
    # Recurrence guidance stays.
    assert "إذا تكررت الأعراض، اطلب رعاية طبية طارئة." in body["content"]["when_to_seek_care"]


def test_english_remote_neuro_history(fake_model):
    fake_model.response = model_output(
        content={
            "summary": "You have had numbness and trouble speaking that continued for five years.",
            "explanation": "Since it never happened again, you are healthy.",
            "advice": ["Stay active."],
            "red_flags": [],
            "when_to_seek_care": "If symptoms persist or worsen, see a doctor.",
        },
        medical_analysis={
            "symptoms": [{"id": "arm_numbness", "original_text": "arm numbness"}],
            "duration": "five years",
            "urgency": "medium",
            "emergency": False,
        },
        follow_up={"needed": True, "questions": ["Are the symptoms still present?"]},
        recommendation={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": "Numbness."},
    )
    body = client.post("/chat", json={"request_id": "r", "message": ENGLISH_REMOTE}).json()

    assert body["medical"]["urgency"] == "low" and body["medical"]["duration"] is None
    assert body["specialty"] is None
    assert body["follow_up"] == {"needed": False, "questions": []}
    # Every model sentence was removed: deterministic fallbacks, never an empty answer.
    assert body["content"]["summary"] == "You mentioned that these symptoms happened in the past and are not present now."
    assert body["content"]["explanation"].startswith("Based on this message alone")
    assert body["content"]["when_to_seek_care"].startswith("If sudden numbness or weakness on one side")
    assert "happens again, seek emergency care right away" in body["content"]["when_to_seek_care"]


def test_recent_episode_short_circuits_before_the_model(fake_model, model_spy):
    body = client.post("/chat", json={"request_id": "r", "message": RECENT}).json()
    assert model_spy == [] and fake_model.calls == []
    assert body["medical"]["emergency"] is True
    assert body["medical"]["urgency"] == "critical"


def test_recurrent_symptoms_are_answered_by_the_model_with_high_urgency(fake_model, model_spy):
    # Still recurring, not resolved: the model answers (no short-circuit), with prompt-evaluation
    # urgency. Full rules: tests/test_recurrent_neuro.py.
    payload = ongoing_arabic_answer()
    fake_model.response = payload
    body = client.post("/chat", json={"request_id": "r", "message": RECURRENT}).json()
    assert len(model_spy) == 1
    assert body["medical"]["urgency"] == "high"
    assert body["medical"]["emergency"] is False
    assert body["medical"]["duration"] == "خمس سنوات (على فترات متكررة)"
    assert body["specialty"]["id"] == "neurology"


def test_neuro_answer_without_when_to_seek_care_gets_recurrence_guidance():
    payload = ongoing_arabic_answer()
    payload["content"]["when_to_seek_care"] = None
    guarded = normalize_resolved_history(AIModelOutput.model_validate(payload), ARABIC_REMOTE, [])
    assert guarded.content.when_to_seek_care.startswith("إذا حدث مرة أخرى تنميل أو ضعف مفاجئ")


def test_correct_answer_is_kept():
    payload = ongoing_arabic_answer()
    payload["content"] = {
        "summary": "ذكرت أن التنميل وصعوبة الكلام حدثا مرة منذ خمس سنوات ولم يتكررا منذ ذلك الوقت.",
        "explanation": "لا يبدو من هذه الرسالة وحدها أن هناك حالة طارئة الآن، لكن ذلك وحده لا يكفي للحكم على صحتك بشكل كامل.",
        "advice": [],
        "red_flags": [],
        "when_to_seek_care": "إذا حدث مرة أخرى تنميل أو صعوبة مفاجئة في الكلام، اطلب رعاية طبية طارئة فورًا.",
    }
    guarded = normalize_resolved_history(AIModelOutput.model_validate(payload), ARABIC_REMOTE, [])
    assert guarded.content.summary == payload["content"]["summary"]
    assert guarded.content.explanation == payload["content"]["explanation"]
    assert guarded.content.when_to_seek_care == payload["content"]["when_to_seek_care"]


def test_non_neurological_history_keeps_useful_follow_up_questions():
    payload = model_output(
        follow_up={"needed": True, "questions": ["Is the pain still there?", "Do you have a history of heart disease?"]},
        medical_analysis={"symptoms": [], "duration": "five years", "urgency": "high", "emergency": False},
    )
    guarded = normalize_resolved_history(
        AIModelOutput.model_validate(payload), "I had severe chest pain five years ago, but I feel fine now and have no pain.", []
    )
    assert guarded.medical_analysis.duration is None
    assert guarded.follow_up.questions == ["Do you have a history of heart disease?"]
    assert guarded.follow_up.needed is True


@pytest.mark.parametrize("intent", ["doctor_search", "specialty_search"])
def test_doctor_requests_keep_their_routing(intent):
    payload = ongoing_arabic_answer()
    payload["intent"] = intent
    output = AIModelOutput.model_validate(payload)
    assert normalize_resolved_history(output, ARABIC_REMOTE, []) == output


# --- Canonical ids --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("alias", "canonical"),
    [
        ("numbness_in_arm", "numbness"),
        ("arm_numbness", "numbness"),
        ("trouble_speaking", "speech_difficulty"),
        ("difficulty_talking", "speech_difficulty"),
        ("difficulty_speaking", "speech_difficulty"),
        ("slurred_speech", "speech_difficulty"),
        ("arm_weakness", "weakness"),
        ("one_sided_weakness", "weakness"),
        ("blurred_vision", "vision_change"),
        ("vision_changes", "vision_change"),
    ],
)
def test_neurological_symptom_aliases(alias, canonical):
    assert canonical_symptom_id(alias) == canonical
