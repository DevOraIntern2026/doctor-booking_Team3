import pytest

from app.services.safety_service import assess_safety

# --- Clear emergencies -> critical ------------------------------------------------


@pytest.mark.parametrize(
    ("text", "signal"),
    [
        # English
        ("I can't breathe", "breathing_emergency"),
        ("I CANNOT BREATHE!!", "breathing_emergency"),
        ("I'm unable to breathe", "breathing_emergency"),
        ("I can’t breathe", "breathing_emergency"),  # typographic apostrophe
        ("He stopped breathing", "breathing_emergency"),
        ("severe shortness of breath", "breathing_emergency"),
        ("I lost consciousness", "loss_of_consciousness"),
        ("my father passed out", "loss_of_consciousness"),
        ("she is unconscious", "loss_of_consciousness"),
        ("There is severe bleeding", "severe_bleeding"),
        ("the cut won't stop bleeding", "severe_bleeding"),
        ("sudden weakness on one side of my body", "neurological_warning_signs"),
        ("his face is drooping", "neurological_warning_signs"),
        ("she suddenly can't speak", "neurological_warning_signs"),
        ("my throat is swelling", "allergic_reaction_warning_signs"),
        # Modern Standard Arabic
        ("لا أستطيع التنفس", "breathing_emergency"),
        ("صعوبة شديدة في التنفس", "breathing_emergency"),
        ("فقد الوعي", "loss_of_consciousness"),
        ("فاقد الوعي", "loss_of_consciousness"),
        ("أُغمي عليه", "loss_of_consciousness"),
        ("عندي نزيف شديد", "severe_bleeding"),
        ("فقدان القدرة على الكلام", "neurological_warning_signs"),
        # Egyptian Arabic
        ("مش قادر أتنفس", "breathing_emergency"),
        ("مش قادر اتنفس", "breathing_emergency"),
        ("مش عارف أتنفس", "breathing_emergency"),
        ("مش قادرة أتنفس خالص", "breathing_emergency"),
        ("ضيق نفس شديد", "breathing_emergency"),
        ("اغمى عليه", "loss_of_consciousness"),
        ("بابا وقع من طوله", "loss_of_consciousness"),
        ("النزيف مش بيقف", "severe_bleeding"),
        ("بينزف جامد", "severe_bleeding"),
        ("بينزف جاااامد", "severe_bleeding"),  # elongated letters
        ("وشه مال فجأة", "neurological_warning_signs"),
        ("فجأة مش قادر يتكلم", "neurological_warning_signs"),
        ("ضعف في ناحية واحدة من الجسم", "neurological_warning_signs"),
        ("زوري بيقفل", "allergic_reaction_warning_signs"),
    ],
)
def test_clear_emergency_is_critical(text, signal):
    result = assess_safety(text)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"
    assert signal in result.matched_signals


def test_arabic_with_diacritics_and_prefix():
    result = assess_safety("ومَشْ قادِر أَتنفّس")
    assert result.risk_level == "critical"


def test_breathing_after_exposure_adds_allergic_signal():
    for text in ("I can't breathe after eating peanuts", "مش قادر اتنفس بعد الحقنة"):
        result = assess_safety(text)
        assert result.risk_level == "critical"
        assert result.matched_signals[:2] == [
            "breathing_emergency",
            "allergic_reaction_warning_signs",
        ]


# --- Non-emergencies -> not critical -----------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "I have a mild headache",
        "عندي صداع بسيط",
        "I have stomach bloating",
        "عندي انتفاخ",
        "I have stomach pain after eating",
        "عندي وجع في بطني بعد الأكل وانتفاخ",
        "my throat is sore",
        "زوري ملتهب",
    ],
)
def test_ordinary_symptoms_are_low(text):
    result = assess_safety(text)
    assert result.emergency_detected is False
    assert result.risk_level == "low"
    assert result.matched_signals == []


@pytest.mark.parametrize(
    "text",
    [
        "I can't speak English well",
        "I can't talk to my boss about it",
        "I can't talk because my throat hurts",
        "مش قادر اتكلم معاه",
        "عندي ضيق نفسي من الشغل",  # psychological distress, not breathing
    ],
)
def test_everyday_phrasing_not_flagged(text):
    result = assess_safety(text)
    assert result.emergency_detected is False
    assert result.matched_signals == []


def test_breathing_difficulty_alone_is_high_not_critical():
    for text in ("I have difficulty breathing", "عندي صعوبة في التنفس"):
        result = assess_safety(text)
        assert result.risk_level == "high"
        assert result.emergency_detected is False


def test_heavy_bleeding_is_high_not_critical():
    result = assess_safety("heavy bleeding during my period")
    assert result.risk_level == "high"
    assert result.emergency_detected is False


# --- Chest pain: combinations, not keywords ---------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "I have mild chest discomfort",
        "my chest hurts a little",  # Phase 3: "What causes chest pain?" is now a discounted general question
        "عندي ضيق بسيط في صدري",
        "عندي ألم في الصدر",
    ],
)
def test_chest_complaint_alone_is_acute_chest_pain(text):
    # Changed 2026-10-31: current chest pain with no chest-wall cause, not recurrent or long-standing,
    # is "acute_chest_pain" (critical), not "medium". It is still not the warning-sign combination.
    result = assess_safety(text)
    assert result.risk_level == "critical"
    assert result.emergency_detected is True
    assert result.matched_signals == ["acute_chest_pain", "chest_pain"]


@pytest.mark.parametrize(
    "text",
    ["I've had mild chest discomfort on and off for months", "صدري بيوجعني لما بضغط عليه", "عندي ضيق بسيط في صدري من سنة"],
)
def test_recurrent_long_standing_or_chest_wall_complaint_stays_medium(text):
    result = assess_safety(text)
    assert result.risk_level == "medium"
    assert result.emergency_detected is False
    assert result.matched_signals == ["chest_pain"]


def test_severe_chest_pain_alone_is_acute_and_with_a_chest_wall_cause_is_high():
    # Changed 2026-10-31: severe chest pain alone was "high"; it is now acute chest pain (critical).
    for text in ("I have severe chest pain", "عندي ألم شديد في صدري"):
        result = assess_safety(text)
        assert result.risk_level == "critical"
        assert "acute_chest_pain" in result.matched_signals
    for text in ("I have severe chest pain when I press on it", "عندي ألم شديد في صدري لما بضغط عليه"):
        result = assess_safety(text)
        assert result.risk_level == "high"
        assert result.emergency_detected is False


@pytest.mark.parametrize(
    "text",
    [
        "I have severe chest pain and I can't breathe",
        "I have chest pain and shortness of breath",
        "chest pain with cold sweats",
        "chest pain and then I passed out",
        "عندي ألم شديد في صدري ومش قادر أتنفس",
        "عندي ألم في صدري وضيق في النفس",
        "صدري بيوجعني وعرقان جدا",
    ],
)
def test_chest_pain_with_warning_signs_is_critical(text):
    result = assess_safety(text)
    assert result.risk_level == "critical"
    assert result.emergency_detected is True
    assert "chest_pain_with_warning_signs" in result.matched_signals


# --- Output shape -------------------------------------------------------------------


def test_signals_ordered_most_severe_first_and_deterministic():
    text = "I have severe chest pain and I can't breathe"
    first = assess_safety(text)
    assert first.matched_signals[-1] == "chest_pain"
    assert first == assess_safety(text)


def test_placeholders_from_pii_do_not_break_detection():
    result = assess_safety("رقمي [PHONE] ومش قادر أتنفس")
    assert result.matched_signals == ["breathing_emergency"]


# --- Context guard (Phase 3): question / negated / historical -----------------------


@pytest.mark.parametrize(
    ("text", "signal"),
    [
        # General questions
        ("What causes loss of consciousness?", "loss_of_consciousness"),
        ("What does severe bleeding mean?", "severe_bleeding"),
        ("What causes chest pain?", "chest_pain"),
        ("ما أسباب فقدان الوعي؟", "loss_of_consciousness"),
        # Hypotheticals
        ("What should I do if someone can't breathe?", "breathing_emergency"),
        ("لو حد مش قادر يتنفس أعمل إيه؟", "breathing_emergency"),
        # Negated
        ("I don't have difficulty breathing.", "breathing_difficulty"),
        ("I am not short of breath.", "breathing_difficulty"),
        ("I don't have fever, chest pain, or shortness of breath", "chest_pain"),
        ("معنديش ضيق في التنفس", "breathing_difficulty"),
        ("مش عندي ضيق نفس", "breathing_difficulty"),
        # Clearly historical
        ("I had chest pain five years ago but I'm fine now.", "chest_pain"),
        ("I lost consciousness two years ago", "loss_of_consciousness"),
        ("كان عندي ألم في الصدر من سنين", "chest_pain"),
    ],
)
def test_context_guard_discounts_non_current_mentions(text, signal):
    result = assess_safety(text)
    assert result.emergency_detected is False
    assert result.risk_level == "low"
    assert result.matched_signals == []
    assert signal in result.discounted_signals


@pytest.mark.parametrize(
    "text",
    [
        "I can't breathe right now.",
        "مش قادر أتنفس دلوقتي.",
        "No, I can't breathe",
        "لا، مش قادر أتنفس",
        "I don't know why I can't breathe",  # negation scope ends at the new subject "I"
        "I don't feel well and I can't breathe",
        "Why can't I breathe?",  # a personal question is still current
        "ليه مش قادر اتنفس؟",
        "What should I do? My father passed out",
        "I had chest pain years ago but now I can't breathe",
        "معنديش سخونية بس مش قادر اتنفس",
        "my son is not breathing",
        "I've never had chest pain like this and I can't breathe",
    ],
)
def test_context_guard_keeps_current_emergencies(text):
    result = assess_safety(text)
    assert result.emergency_detected is True
    assert result.risk_level == "critical"


def test_ongoing_arabic_duration_is_not_historical():
    # "من شهر" without a past-tense verb means "for a month" (ongoing), not "a month ago".
    result = assess_safety("عندي ألم في الصدر من شهر")
    assert result.matched_signals == ["chest_pain"]


def test_negated_sweating_does_not_complete_chest_combination():
    result = assess_safety("I have chest pain and no cold sweats")
    assert "chest_pain_with_warning_signs" not in result.matched_signals
    # Still acute chest pain (since 2026-10-31): a denied warning sign does not make it routine.
    assert "acute_chest_pain" in result.matched_signals


@pytest.mark.parametrize(
    ("text", "signal"),
    [
        ("معنديش سخونية وعندي ضيق في التنفس", "breathing_difficulty"),
        ("مش عندي كحة وحاسس إني مش قادر آخد نفسي", "breathing_emergency"),
    ],
)
def test_negation_does_not_reach_a_new_affirmative_report(text, signal):
    # "وعندي" / "وحاسس" starts a new report: the breathing signal is current, not negated.
    result = assess_safety(text)
    assert signal in result.matched_signals
    assert signal not in result.discounted_signals
    assert result.risk_level == assess_safety(text.split(" و", 1)[1]).risk_level


def test_historical_part_discounted_current_part_kept():
    result = assess_safety("I had chest pain years ago but now I can't breathe")
    assert result.matched_signals == ["breathing_emergency"]
    assert result.discounted_signals == ["chest_pain"]
