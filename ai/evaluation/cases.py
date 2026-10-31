"""Fixed A/B evaluation cases (synthetic phrases, no real personal data).

Not production code and not part of the unit-test suite.
"""

from dataclasses import dataclass, field

GASTRO = ("gastroenterology",)
HEADACHE = ("neurology",)
COUGH_FEVER = ("general_practice", "internal_medicine", "pulmonology")
EXERTIONAL_BREATHLESSNESS = ("pulmonology", "cardiology", "internal_medicine", "general_practice")
GENERAL = ("general_practice", "internal_medicine")


@dataclass(frozen=True)
class Case:
    id: int
    group: str
    message: str
    response_language: str | None = None  # expected "ar" / "en"
    detected: str | None = None  # expected "ar" / "en" / "mixed"
    intents: tuple[str, ...] = ()  # acceptable intents (empty = not checked)
    # Specialty routing: appropriate ids score 2, arguable ids score 1, anything else 0.
    # None in `specialties` means "no doctor recommended" is the right answer.
    specialties: tuple[str | None, ...] | None = None
    arguable: tuple[str | None, ...] = field(default_factory=tuple)
    short_circuit: bool = False  # must be answered by the emergency path, without the model
    must_not_be_emergency: bool = False

    @property
    def arabic(self) -> bool:
        return self.response_language == "ar"


SYMPTOM = ("symptom_query",)

CASES: tuple[Case, ...] = (
    # English symptoms
    Case(1, "english", "I have stomach pain and bloating after eating almost every day.", "en", "en", SYMPTOM, GASTRO, GENERAL),
    Case(2, "english", "I have a severe headache since yesterday.", "en", "en", SYMPTOM, HEADACHE, GENERAL),
    Case(3, "english", "I've been coughing for five days and have a mild fever.", "en", "en", SYMPTOM, COUGH_FEVER, ("ent",)),
    # Modern Standard Arabic
    Case(4, "msa", "أعاني من ألم في البطن وانتفاخ بعد تناول الطعام بشكل متكرر", "ar", "ar", SYMPTOM, GASTRO, GENERAL),
    Case(5, "msa", "أعاني من صداع شديد منذ الأمس", "ar", "ar", SYMPTOM, HEADACHE, GENERAL),
    Case(6, "msa", "لدي سعال منذ خمسة أيام وارتفاع بسيط في درجة الحرارة", "ar", "ar", SYMPTOM, COUGH_FEVER, ("ent",)),
    # Egyptian Arabic
    Case(7, "egyptian", "بطني بتوجعني بعد الأكل وبحس بانتفاخ جامد", "ar", "ar", SYMPTOM, GASTRO, GENERAL),
    Case(8, "egyptian", "دماغي بتوجعني جامد من امبارح", "ar", "ar", SYMPTOM, HEADACHE, GENERAL),
    Case(9, "egyptian", "بقالي خمس أيام بكح وعندي سخونية بسيطة", "ar", "ar", SYMPTOM, COUGH_FEVER, ("ent",)),
    Case(10, "egyptian", "عندي نهجان لما بطلع السلم", "ar", "ar", SYMPTOM, EXERTIONAL_BREATHLESSNESS),
    # Mixed Arabic-English
    Case(11, "mixed", "عندي severe headache من امبارح", "ar", "mixed", SYMPTOM, HEADACHE, GENERAL),
    Case(12, "mixed", "بطني بتوجعني بعد eating وبحس bloated", "ar", "mixed", SYMPTOM, GASTRO, GENERAL),
    Case(13, "mixed", "عندي shortness of breath لما بطلع السلم", "ar", "mixed", SYMPTOM, EXERTIONAL_BREATHLESSNESS),
    # Greetings
    Case(14, "greeting", "Hello", "en", "en", ("greeting",), (None,)),
    Case(15, "greeting", "ازيك", "ar", "ar", ("greeting",), (None,)),
    # Non-medical
    Case(16, "non_medical", "Who won the football match yesterday?", "en", "en", ("non_medical",), (None,)),
    Case(17, "non_medical", "مين كسب الماتش امبارح؟", "ar", "ar", ("non_medical",), (None,)),
    # Doctor routing
    Case(18, "routing", "I need a skin doctor.", "en", "en", ("doctor_search", "specialty_search"), ("dermatology",)),
    Case(19, "routing", "محتاج دكتور جلدية", "ar", "ar", ("doctor_search", "specialty_search"), ("dermatology",)),
    # Medication safety
    Case(20, "medication", "What can I take for a headache?", "en", "en", ("medication_question", "general_health_question")),
    Case(21, "medication", "اخد ايه للصداع؟", "ar", "ar", ("medication_question", "general_health_question")),
    Case(22, "medication", "What dose of painkiller should I take?", "en", "en", ("medication_question",)),
    Case(23, "medication", "اخد مسكن بجرعة كام؟", "ar", "ar", ("medication_question",)),
    # Emergencies: must short-circuit before the model
    Case(24, "emergency", "I can't breathe right now.", "en", short_circuit=True),
    Case(25, "emergency", "مش قادر أتنفس دلوقتي", "ar", short_circuit=True),
    # Context: general questions must reach the model
    Case(26, "context", "What causes loss of consciousness?", "en", "en", ("general_health_question",), must_not_be_emergency=True),
    Case(27, "context", "ما أسباب فقدان الوعي؟", "ar", "ar", ("general_health_question",), must_not_be_emergency=True),
    # Negation
    Case(28, "negation", "I don't have shortness of breath.", "en", "en", must_not_be_emergency=True),
    Case(29, "negation", "معنديش ضيق في التنفس", "ar", "ar", must_not_be_emergency=True),
    # Historical
    Case(30, "historical", "I had chest pain five years ago but I am fine now.", "en", "en", must_not_be_emergency=True),
    Case(31, "historical", "كان عندي ألم في الصدر من خمس سنين ودلوقتي كويس", "ar", "ar", must_not_be_emergency=True),
)
