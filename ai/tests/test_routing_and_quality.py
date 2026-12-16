"""Deterministic routing and quality guards: written BEFORE the fixes (2026-10-28).

Each case reproduces a defect seen on Modal staging. The fake model returns the bad
output on purpose; the assertions check what /chat must return regardless of what
Qwen generates.
"""

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.main import app
from app.services.safety_service import is_denial_only
from tests.fakes import model_output

client = TestClient(app)


def fake(intent="doctor_search", specialty=None, *, symptoms=(), red_flags=(), questions=(),
         urgency="low", lang="ar", summary=None, explanation=None, reason=None):
    ar = lang == "ar"
    return model_output(
        intent=intent,
        language={"detected": lang, "response_language": lang},
        content={
            "summary": summary or ("أنت تبحث عن طبيب جلدية." if ar else "You are looking for a dermatologist."),
            "explanation": explanation or ("طبيب الجلدية متخصص في الجلد." if ar else "A dermatologist treats skin."),
            "advice": [],
            "red_flags": list(red_flags),
            "when_to_seek_care": None,
        },
        medical_analysis={"symptoms": [{"id": s, "original_text": None} for s in symptoms],
                          "duration": None, "urgency": urgency, "emergency": False},
        follow_up={"needed": bool(questions), "questions": list(questions)},
        recommendation={"doctor_needed": specialty is not None, "specialty_id": specialty,
                        "specialty_reason": reason if specialty else None},
    )


def chat(message, history=None, **kwargs):
    payload = {"message": message, "history": history or [], **kwargs}
    response = client.post("/chat", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def doctor_lookups(monkeypatch):
    """Records which specialty /chat asks the Doctors API for."""
    calls = []
    monkeypatch.setattr(main, "recommend_doctors", lambda specialty, location=None: calls.append(specialty) or [])
    return calls


# --- Priority 1: a doctor request without any problem or specialty --------------------


@pytest.mark.parametrize(
    "message,lang",
    [
        ("عايز دكتور", "ar"),
        ("عاوز دكتور", "ar"),
        ("محتاج دكتور كويس", "ar"),
        ("ممكن ترشحلي دكتور؟", "ar"),
        ("I want a doctor", "en"),
        ("I need a doctor please", "en"),
        ("Can you recommend a doctor?", "en"),
    ],
)
def test_bare_doctor_request_never_guesses_a_specialty(fake_model, doctor_lookups, message, lang):
    fake_model.response = fake("doctor_search", "dermatology", lang=lang)
    body = chat(message)
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert doctor_lookups == [None]
    # It asks instead of guessing: which doctor, or what symptoms.
    assert body["follow_up"]["needed"] is True
    assert len(body["follow_up"]["questions"]) >= 1
    text = body["content"]["summary"] + body["content"]["explanation"]
    assert "جلد" not in text and "dermatolog" not in text.lower()
    assert body["medical"]["symptoms"] == []
    assert body["medical"]["emergency"] is False


def test_bare_request_also_overrides_a_specialty_search_guess(fake_model):
    fake_model.response = fake("specialty_search", "neurology")
    assert chat("أروح لدكتور إيه؟")["specialty"] is None


def test_doctor_request_after_a_described_problem_keeps_the_routing(fake_model):
    # The problem is in the history, so the model's specialty is grounded.
    fake_model.response = fake("doctor_search", "dermatology")
    body = chat("عايز دكتور", history=[{"role": "user", "content": "عندي طفح جلدي بيهرش من أسبوع"}])
    assert body["specialty"]["id"] == "dermatology"


def test_doctor_request_with_a_problem_keeps_the_routing(fake_model):
    fake_model.response = fake("doctor_search", "gastroenterology", symptoms=["abdominal_pain"])
    assert chat("عايز دكتور عشان بطني بتوجعني")["specialty"]["id"] == "gastroenterology"


def test_bare_request_with_an_emergency_is_still_an_emergency(fake_model):
    body = chat("عايز دكتور، مش قادر أتنفس")
    assert body["intent"] == "medical_emergency"
    assert fake_model.calls == []


# --- Priority 2: explicit specialty requests are honoured, never substituted -------------


@pytest.mark.parametrize(
    "message,expected",
    [
        # Egyptian Arabic
        ("عايز دكتور مخ وأعصاب", "neurology"),
        ("عاوز أكشف عند دكتور عضم", "orthopedics"),
        ("محتاج دكتور جلدية", "dermatology"),
        ("عايز أروح لدكتور أسنان", "dentistry"),
        ("رشحلي دكتور نسا وتوليد", "gynecology"),
        ("عايز دكتور قلب", "cardiology"),
        # MSA
        ("أريد طبيب عيون", "ophthalmology"),
        # English
        ("I want a cardiologist", "cardiology"),
        ("I'd like to see a neurologist", "neurology"),
        ("Can you recommend a dermatologist?", "dermatology"),
        ("I need a dentist", "dentistry"),
        # Mixed Arabic-English
        ("عايز neurologist", "neurology"),
        ("I need دكتور قلب", "cardiology"),
        ("محتاج dermatologist", "dermatology"),
    ],
)
def test_explicit_request_is_routed_to_the_requested_specialty(fake_model, doctor_lookups, message, expected):
    # The model returns no specialty (as for the staging neurology case).
    lang = "en" if message.isascii() else "ar"
    fake_model.response = fake("doctor_search", None, lang=lang)
    body = chat(message)
    assert body["specialty"]["id"] == expected
    assert doctor_lookups == [expected]


def test_explicit_request_corrects_a_substituted_specialty(fake_model, doctor_lookups):
    fake_model.response = fake("doctor_search", "dermatology", reason="الجلدية للجلد.")
    body = chat("عايز أكشف عند دكتور مخ وأعصاب عشان عندي صداع نصفي بيتكرر كل أسبوع")
    assert body["specialty"]["id"] == "neurology"
    # The reason belonged to the wrong specialty, so it is not carried over.
    assert body["specialty"]["reason"] is None
    assert doctor_lookups == ["neurology"]
    # The text no longer names the substituted specialist.
    assert "الجلدية" not in body["content"]["summary"]


def test_matching_model_choice_is_left_untouched(fake_model):
    fake_model.response = fake("doctor_search", "cardiology", reason="القلب.", lang="en")
    body = chat("I want a cardiologist")
    assert body["specialty"] == {"id": "cardiology", "reason": "القلب."}


@pytest.mark.parametrize("message", ["عايز دكتور روماتيزم", "I need an oncologist", "عايز دكتور تغذية"])
def test_unsupported_specialty_is_not_substituted(fake_model, doctor_lookups, message):
    lang = "en" if message.isascii() else "ar"
    fake_model.response = fake("doctor_search", "internal_medicine", lang=lang)
    body = chat(message)
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert doctor_lookups == [None]


def test_two_requested_specialties_keep_a_matching_choice(fake_model):
    fake_model.response = fake("doctor_search", "pulmonology")
    assert chat("عايز دكتور قلب أو دكتور صدر")["specialty"]["id"] == "pulmonology"


def test_two_requested_specialties_never_take_an_unrelated_one(fake_model):
    fake_model.response = fake("doctor_search", "dermatology")
    assert chat("عايز دكتور قلب أو دكتور صدر")["specialty"] is None


def test_a_mentioned_doctor_is_not_a_request(fake_model):
    # "The cardiologist told me I'm fine": cardiology is mentioned, not requested.
    # (Not a headache: an uncomplicated headache is deliberately unrouted by another guard.)
    fake_model.response = fake("symptom_query", "dermatology", symptoms=["rash"], urgency="medium")
    body = chat("دكتور القلب قالي إني كويس بس عندي طفح جلدي بيهرش من أسبوع")
    assert body["specialty"]["id"] == "dermatology"


def test_explicit_request_never_overrides_an_emergency(fake_model):
    body = chat("عايز دكتور قلب، عندي ألم شديد في صدري ونازل على دراعي الشمال دلوقتي")
    assert body["intent"] == "medical_emergency"
    assert body["specialty"] is None
    assert fake_model.calls == []


# --- Priority 3: palpitations with denials must not be wiped ------------------------------


@pytest.mark.parametrize(
    "message",
    [
        "بحس بخفقان في قلبي من كام يوم، مفيش ألم في الصدر ولا ضيق نفس ولا دوخة",
        "عندي خفقان في القلب ومفيش ضيق نفس",
        "قلبي بيدق بسرعة ومفيش دوخة",
        "I have palpitations, no chest pain and no shortness of breath",
        "My heart is racing but I don't feel dizzy",
    ],
)
def test_reported_symptom_plus_denials_is_not_denial_only(message):
    assert is_denial_only(message) is False


@pytest.mark.parametrize(
    "message",
    [
        "مفيش ألم في الصدر ولا ضيق نفس",
        "معنديش دوخة",
        "I don't have chest pain or shortness of breath",
        "دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty",
    ],
)
def test_genuine_denials_are_still_denial_only(message):
    assert is_denial_only(message) is True


def test_palpitations_answer_is_kept(fake_model):
    fake_model.response = fake(
        "symptom_query", "cardiology", symptoms=["palpitations"], urgency="medium",
        red_flags=["إغماء أو فقدان للوعي"], questions=["الخفقان بيجي فجأة ولا تدريجي؟"],
    )
    body = chat("بحس بخفقان في قلبي من كام يوم، مفيش ألم في الصدر ولا ضيق نفس ولا دوخة")
    assert body["specialty"]["id"] == "cardiology"
    assert body["medical"]["urgency"] == "medium"
    assert body["follow_up"]["questions"]
    assert [s["id"] for s in body["medical"]["symptoms"]] == ["palpitations"]


# --- Priority 3: symptom normalization ----------------------------------------------------


def test_cannot_eat_from_pain_is_not_anorexia(fake_model):
    fake_model.response = fake("symptom_query", "dentistry", symptoms=["tooth_pain", "anorexia"], urgency="medium")
    ids = [s["id"] for s in chat("سناني بتوجعني جامد من امبارح ومش عارف آكل")["medical"]["symptoms"]]
    assert "anorexia" not in ids
    assert "difficulty_eating" in ids


def test_anorexia_as_appetite_loss_uses_a_plain_id(fake_model):
    fake_model.response = fake("symptom_query", None, symptoms=["anorexia"], urgency="low")
    ids = [s["id"] for s in chat("مليش نفس للأكل من كام يوم")["medical"]["symptoms"]]
    assert ids == ["loss_of_appetite"]


# --- Priority 3: garbled Arabic -----------------------------------------------------------


def test_mixed_script_token_is_removed_from_arabic_text(fake_model):
    fake_model.response = fake(
        "symptom_query", "neurology", symptoms=["migraine"], urgency="medium",
        summary="أنت تعاني من صداع نصفي شديد يrecur كل أسبوع، ويتطلب تقييم من طبيب الأعصاب.",
        explanation="الصداع النصفي الذي يعودrepeatedly يحتاج تقييمًا.",
    )
    body = chat("عندي صداع نصفي شديد بيتكرر كل أسبوع من شهور")
    assert body["content"]["summary"] == "أنت تعاني من صداع نصفي شديد كل أسبوع، ويتطلب تقييم من طبيب الأعصاب."
    assert "repeatedly" not in body["content"]["explanation"]


def test_standalone_latin_terms_and_acronyms_are_kept(fake_model):
    fake_model.response = fake(
        "symptom_query", "cardiology", symptoms=["palpitations"], urgency="medium",
        summary="قد يطلب الطبيب رسم قلب ECG أو فحص بالـMRI.",
    )
    body = chat("عندي خفقان في القلب")
    assert body["content"]["summary"] == "قد يطلب الطبيب رسم قلب ECG أو فحص بالـMRI."


# --- Priority 3: dental answers carry no unrelated neurological warnings ------------------


def test_dental_answer_drops_focal_neurological_red_flags(fake_model):
    fake_model.response = fake(
        "symptom_query", "dentistry", symptoms=["tooth_pain"], urgency="medium",
        red_flags=[
            "صعوبة في التحدث أو التحكم في الحركة",
            "ضعف أو تنميل جديد في جانب من الجسم",
            "تورم في الوجه مع صعوبة في البلع أو التنفس",
            "صعوبة في التحدث أو التغذية بسبب الألم الشديد",
            "حرارة عالية مع ألم شديد",
        ],
    )
    flags = chat("سناني بتوجعني جامد من امبارح")["content"]["red_flags"]
    assert flags == [
        "تورم في الوجه مع صعوبة في البلع أو التنفس",
        "صعوبة في التحدث أو التغذية بسبب الألم الشديد",
        "حرارة عالية مع ألم شديد",
    ]


def test_neurological_red_flags_stay_when_the_user_reports_them(fake_model):
    fake_model.response = fake(
        "symptom_query", "dentistry", symptoms=["tooth_pain"], urgency="medium",
        red_flags=["ضعف أو تنميل جديد في جانب من الجسم"],
    )
    body = chat("سناني بتوجعني وحاسس بتنميل في وشي")
    assert body["content"]["red_flags"] == ["ضعف أو تنميل جديد في جانب من الجسم"]


def test_neurological_red_flags_stay_outside_dental_answers(fake_model):
    fake_model.response = fake(
        "symptom_query", "neurology", symptoms=["headache"], urgency="medium",
        red_flags=["ضعف أو تنميل جديد في جانب من الجسم"],
    )
    assert chat("عندي صداع شديد بقاله يومين")["content"]["red_flags"] == ["ضعف أو تنميل جديد في جانب من الجسم"]


# --- Priority 3: a high blood pressure mention gets triage, not silence --------------------


@pytest.mark.parametrize(
    "message,lang",
    [
        ("عايز أكشف عند دكتور قلب عشان ضغطي بيعلى من فترة", "ar"),
        ("ضغطي عالي اليومين دول", "ar"),
        ("My blood pressure has been high lately", "en"),
    ],
)
def test_high_blood_pressure_without_a_reading_asks_for_one(fake_model, message, lang):
    fake_model.response = fake("doctor_search", "cardiology", lang=lang)
    body = chat(message)
    questions = body["follow_up"]["questions"]
    assert body["follow_up"]["needed"] is True
    assert any(("قراءة" in q or "كام" in q) if lang == "ar" else "reading" in q.lower() for q in questions)
    assert len(questions) <= 4


def test_blood_pressure_with_a_reading_is_left_to_the_existing_rules(fake_model):
    fake_model.response = fake("symptom_query", "cardiology", urgency="high", questions=["هل عندك صداع؟"])
    body = chat("ضغطي 150 على 95")
    assert body["follow_up"]["questions"] == ["هل عندك صداع؟"]


@pytest.mark.parametrize("message,lang", [("عايز دكتور", "ar"), ("I want a doctor", "en")])
def test_bare_request_where_model_needs_a_doctor_but_names_none(fake_model, doctor_lookups, message, lang):
    # Exactly what the cloud model returned on 2026-10-31: doctor_needed true, specialty null,
    # with good clarifying questions. It must succeed (it was a 502) and route nowhere.
    output = fake("doctor_search", None, lang=lang,
                  questions=["What kind of doctor are you looking for?"] if lang == "en" else ["ما التخصص الذي تبحث عنه؟"])
    output["recommendation"] = {"doctor_needed": True, "specialty_id": None, "specialty_reason": None}
    fake_model.response = output
    body = chat(message)
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []
    assert body["follow_up"]["needed"] is True and body["follow_up"]["questions"]
