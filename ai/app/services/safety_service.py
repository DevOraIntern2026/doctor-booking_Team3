"""Deterministic emergency pre-check that runs before the language model.

This is a conservative safety net, NOT a diagnostic system. It flags only obvious
emergency language (English, Modern Standard Arabic, Egyptian Arabic) and never names
a medical condition. Broader contextual reasoning is left to the model.
"""

import re
from typing import Literal, NamedTuple

from app.schemas.internal import SafetyResult
from app.schemas.model_output import UrgencyLevel

# --- Normalization -------------------------------------------------------------

_ARABIC_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_ARABIC_LETTERS = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
)
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'"})
_PUNCTUATION = re.compile(r"[^\w\s']")
_ELONGATION = re.compile(r"(\w)\1{2,}")  # "جاااامد" -> "جامد", "sooo" -> "so"
# Code-switched words written together ("وspeech", "numbجدا") are split at the script change.
_SCRIPT_CHANGE = re.compile(r"(?<=[ء-ي])(?=[a-z])|(?<=[a-z])(?=[ء-ي])")
_WHITESPACE = re.compile(r"\s+")


def _normalize(text: str) -> str:
    """Safety-matching form of the text (the user's original text is never changed)."""
    text = text.casefold().translate(_APOSTROPHES)
    text = _ARABIC_DIACRITICS.sub("", text).translate(_ARABIC_LETTERS)
    text = _PUNCTUATION.sub(" ", text)
    text = _ELONGATION.sub(r"\1", text)
    text = _SCRIPT_CHANGE.sub(" ", text)
    return _WHITESPACE.sub(" ", text).strip()


# --- Pattern building blocks (applied to normalized text) ------------------------

# Arabic words often carry a leading و / ف ("ومش قادر"), so Arabic patterns may start
# at a word boundary or right after one of those prefixes.
_AR_START = r"(?:(?<!\w)|(?<=(?<!\w)[وف]))"

_EN_CANNOT = r"(?:can'?t|cannot|can not|couldn'?t|could not|unable to|not able to)"
_EN_SEVERE = r"(?:severe|intense|crushing|unbearable|extreme|excruciating|terrible|really bad|very bad)"

_AR_NEG = r"(?:مش|مو|ما|لا|مب)"
_AR_ABLE = r"(?:قادر|قادره|قادرين|بقدر|بيقدر|بتقدر|اقدر|يقدر|تقدر|نقدر|استطيع|يستطيع|تستطيع)"
_AR_UNABLE = rf"(?:{_AR_NEG}\s+{_AR_ABLE}|مقدرش|ماقدرش|مبقدرش)"
# Breathing also accepts "مش عارف أتنفس" (Egyptian for "I can't breathe").
_AR_UNABLE_OR_CANT = rf"(?:{_AR_UNABLE}|{_AR_NEG}\s+(?:عارف|عارفه|بعرف|بيعرف|بتعرف))"
_AR_SEVERE = r"(?:شديد|شديده|جامد|جامده|جدا|اوي|قوي|قويه|فظيع|رهيب)"
_AR_BREATH = r"(?:ال)?(?:تنفس|نفس)(?!\w)"  # (?!\w) excludes "نفسي" (psychological)
_AR_CHEST = r"(?:(?:في|علي)\s+)?(?:ال)?صدر"  # "في الصدر", "على صدري"
_AR_PAIN = r"(?:ب)?(?:الم|وجع)"  # "حاسس بألم" -> "بالم"


# "180 120", "180 over 120", "180 علي 120" (normalized): systolic >= 180 or diastolic >= 120.
_BP_SYSTOLIC_SEVERE = r"(?:1[89]\d|2\d\d)"
_BP_DIASTOLIC_SEVERE = r"(?:1[2-9]\d)"
_BP_READING = (
    rf"(?:{_BP_SYSTOLIC_SEVERE}\s+(?:over\s+|علي\s+)?\d{{2,3}}|\d{{2,3}}\s+(?:over\s+|علي\s+)?{_BP_DIASTOLIC_SEVERE})(?!\d)"
)


def _compile(english: tuple[str, ...] = (), arabic: tuple[str, ...] = ()) -> re.Pattern[str]:
    alternatives = [rf"\b(?:{p})\b" for p in english]
    alternatives += [rf"{_AR_START}(?:{p})" for p in arabic]
    return re.compile("|".join(alternatives))


class _Signal(NamedTuple):
    name: str
    level: UrgencyLevel
    pattern: re.Pattern[str]


# --- Standalone signals -----------------------------------------------------------

_SIGNALS: tuple[_Signal, ...] = (
    _Signal(
        "breathing_emergency",
        "critical",
        _compile(
            english=(
                rf"{_EN_CANNOT} (?:breathe|breath)",
                r"(?:can'?t|cannot|couldn'?t) (?:i|he|she|they|we) (?:breathe|breath)",  # "why can't I breathe"
                r"(?:stopped|isn'?t|is not|wasn'?t|was not|not) breathing(?! (?:through|out|in|on|well|properly|normally|right)\b)",
                r"(?:severe|extreme|serious|severely) (?:shortness of breath|short of breath|difficulty breathing|trouble breathing|breathlessness)",
                r"gasping for (?:air|breath)",
                r"struggling to breathe",
                # Code-switched: "I can't اتنفس", "can't آخد نفس".
                rf"{_EN_CANNOT} (?:ا|ي|ت|ن|ال)?تنفس",
                rf"{_EN_CANNOT} (?:اخد|خد|اخذ) (?:ال)?نفس",
            ),
            arabic=(
                rf"{_AR_UNABLE_OR_CANT}\s+(?:ا|ي|ت|ن|ال)?تنفس",
                rf"{_AR_UNABLE_OR_CANT}\s+(?:اخد|خد|ياخد|تاخد|اخذ)\s+(?:ال)?نفس",
                r"(?:مش|مو)\s+(?:بي|بت)تنفس|مبيتنفسش|مبتتنفسش",
                r"(?:توقف|وقف)\s+(?:عن\s+)?(?:ال)?تنفس|نفس(?:ه|ها)\s+وقف",
                rf"(?:صعوبه|ضيق)\s+(?:في\s+)?{_AR_BREATH}\s+{_AR_SEVERE}",
                rf"(?:صعوبه|ضيق)\s+{_AR_SEVERE}\s+(?:في\s+)?{_AR_BREATH}",
                # Code-switched: "مش قادر breathe", "مش عارف أخد breath".
                rf"{_AR_UNABLE_OR_CANT}\s+(?:(?:اخد|خد|اخذ)\s+)?(?:breathe|breath)\b",
            ),
        ),
    ),
    _Signal(
        "loss_of_consciousness",
        "critical",
        _compile(
            english=(
                r"unconscious|unresponsive|passed out|blacked out|fainted",
                r"(?:lost|losing|loss of) consciousness",
            ),
            arabic=(
                r"فقد(?:ت|ان|نا)?\s+(?:ال)?وعي",
                r"فاقد(?:ه|ين)?\s+(?:ال)?وعي",
                r"(?:ات|ا|م)غمي\s+علي",  # اغمى عليه / أغمي عليه / مغمى عليه
                r"مش\s+(?:بيفوق|بتفوق|راضي\s+يفوق|راضيه\s+تفوق)",
                r"وقع(?:ت)?\s+من\s+طول(?:ه|ها|ي)",  # Egyptian: "collapsed suddenly"
            ),
        ),
    ),
    _Signal(
        "severe_bleeding",
        "critical",
        _compile(
            english=(
                r"(?:severe|uncontrolled|uncontrollable|massive|profuse) bleeding",
                r"(?:won'?t|will not|doesn'?t|does not|isn'?t|is not|can'?t|cannot) stop(?:ping)? bleeding",
                rf"{_EN_CANNOT} stop (?:the )?bleeding",
                r"bleeding (?:won'?t|will not|doesn'?t|does not|isn'?t|is not|hasn'?t|has not|didn'?t|did not) stop(?:ping|ped)?",
                r"bleeding (?:profusely|uncontrollably|nonstop|non stop)",
            ),
            arabic=(
                r"(?:ال)?نزيف\s+(?:دم\s+)?(?:شديد|شديده|حاد|جامد|قوي|جدا)",
                r"(?:ال)?(?:نزيف|دم)\s+(?:مش\s+(?:بيقف|بيوقف|واقف|عايز\s+يقف|راضي\s+يقف)|مبيقفش|مابيقفش|لا\s+يتوقف|لم\s+يتوقف)",
                r"(?:بي|بت|ب)نزف\s+(?:جامد|جامده|جدا|اوي|بشده)",
                rf"{_AR_UNABLE}\s+(?:ا|ن|ي|ت)?وقف\s+(?:ال)?(?:نزيف|دم)",
            ),
        ),
    ),
    _Signal(
        "neurological_warning_signs",
        "critical",
        _compile(
            english=(
                r"(?:sudden(?:ly)? )?(?:weakness|numbness|paralysis|weak|numb|paralyzed|paralysed)(?: \w+){0,3} "
                r"(?:one side|(?:the )?(?:left|right) side of (?:my|his|her|the) (?:body|face))",
                r"(?:one|(?:the )?(?:left|right)) side of (?:my|his|her|the) (?:body|face)(?: \w+){0,2} "
                r"(?:weak|numb|paralyzed|paralysed|drooping|droopy|drooped)",
                r"(?:face|mouth|smile) (?:\w+ ){0,2}(?:drooping|droopy|drooped)",
                r"droop(?:ing|y) (?:face|mouth|smile)|facial droop(?:ing)?",
                r"sudden(?:ly)? (?:inability|unable|lost the ability|loss of (?:the )?ability) to (?:speak|talk)",
                # Excludes everyday phrasing such as "can't speak English" / "can't talk to him".
                rf"{_EN_CANNOT} (?:speak|talk)\b(?! (?:to|with|about|for|on|in|at|up|my|your|his|her|their|now|much|today|louder|because|due|english|arabic|french|german|spanish)\b)"
                r"(?! (?:عربي|انجليزي|انجلش|مع\w*|عن\w*)(?!\w))",
                r"sudden(?:ly)? slurred speech|speech (?:is |became )?suddenly slurred",
                # Speech difficulty (not about a language or a person): "trouble speaking",
                # "my speech was slurred", "couldn't get my words out".
                r"(?:trouble|difficulty|problems?|hard time) (?:speaking|talking|getting (?:my )?words out|with (?:my )?speech)"
                r"(?! (?:english|arabic|french|german|spanish|in public|to|with|about|on the phone)\b)",
                r"(?:speech|words) (?:was|were|is|are|became|got|went) (?:slurred|jumbled|garbled|mixed up|strange)",
                r"slurred (?:speech|words)|(?:couldn'?t|can'?t|could not|cannot) get (?:my |the )?words out",
                # One side: "one-sided weakness" (normalized "one sided"), "my left arm was numb".
                r"one sided (?:weakness|numbness|paralysis)|(?:weakness|numbness) (?:on|in) one side",
                r"(?:left|right) side of (?:my |his |her )?face(?: \w+){0,2}? "
                r"(?:went |was |is |felt |feels |got |became )?(?:numb|weak|tingly|dead|heavy|drooping)",
                # One-sided limb WEAKNESS. One-sided limb numbness alone ("my left arm is numb") is not
                # an emergency pattern by itself: it can be positional. It is the "high" signal
                # one_sided_numbness (see assess_safety) and goes to interactive triage.
                r"(?:left|right) (?:arm|leg|hand)(?: \w+){0,2}? "
                r"(?:went |was |is |felt |feels |got |became )?(?:weak|paralyzed|paralysed)",
            ),
            arabic=(
                r"(?:ال)?(?:وش|وجه|بق|فم)(?:ه|ي|ها|ك)?\s+(?:\w+\s+)?(?:مايل|مايله|مال|معوج|معوجه|اتعوج|اعوج)",
                r"(?:ضعف|تنميل|شلل|خدر)\s+(?:مفاجئ\s+|مفاجي\s+)?(?:في|ب)\s+(?:ال)?(?:ناحيه|جنب|جانب|نص|نصف|شق)\s+"
                r"(?:واحد|واحده|الجسم|جسمي|جسمه|جسمها|الوجه|وشي|وشه|وشها)",
                r"(?:نص|نصف|شق|جنب|ناحيه)\s+(?:جسمي|جسمه|جسمها|الجسم|وشي|وشه|وشها|وجهي|وجهه|الوجه)\s+(?:\w+\s+)?"
                r"(?:مش\s+بيتحرك|اتشل|مشلول|مشلوله|ضعيف|ضعيفه|منمل|بينمل|نمل|اتخدر)",
                # Excludes "مش قادر أتكلم معاه / عن / انجليزي".
                rf"{_AR_UNABLE}\s+(?:ا|ي|ت|ن|ال)?(?:تكلم|كلام)(?!\s+(?:مع|عن|انجليزي|انجلش|عربي|قدام|دلوقتي|عشان|علشان|بسبب))",
                r"(?:فقد|فقدان)\s+(?:ال)?(?:قدره\s+علي\s+)?(?:الكلام|النطق)",
                r"لسان(?:ه|ي|ها)\s+(?:كان\w*\s+)?(?:تقل|تقيل|ثقيل|اتقل|اتلخبط|بيتقل|بيتلخبط)",  # "لساني كان تقيل"
                # "مكنتش قادر أتكلم" = I was UNABLE to speak (not a negated symptom); also
                # "مش عارف أنطق كويس". Not "مش قادر أتكلم معاه / انجليزي".
                r"(?:مكنتش|ماكنتش|ما\s+كنتش|مكانش|ماكانش|مكنش|ماكنش|مش|مو|ما|لا|مب)\s+"
                r"(?:قادر|قادره|عارف|عارفه|بقدر|بعرف)\s+(?:ا|ات|ان|ي|ت)?(?:تكلم|كلم|نطق|اتكلم|انطق)"
                r"(?!\s+(?:مع|عن|انجليزي|انجلش|عربي|قدام|عشان|علشان|بسبب|في\s+التليفون))",
                # "كلامي بيتقل" = my speech gets heavy.
                r"كلام(?:ي|ه|ها)\s+(?:كان\w*\s+)?(?:متلخبط|اتلخبط|ملخبط|تقيل|ثقيل|بقي\s+تقيل|بيتقل|بيتلخبط|مش\s+مفهوم|مش\s+واضح)",
                r"(?:ال)?كلام\s+(?:كان\s+)?مش\s+(?:طالع|بيطلع|خارج)\s+(?:صح|مظبوط|كويس)",
                # One-sided limb weakness: "دراعي اليمين كان ضعيف". Numbness alone ("إيدي الشمال نملت")
                # is the "high" triage signal one_sided_numbness instead.
                r"(?:دراع|ذراع|ايد|رجل)(?:ي|ه|ها)?\s+(?:ال)?(?:شمال|يمين|ايسر|ايمن|يسري|يمني)\s+(?:كان\w*\s+)?"
                r"(?:ضعيف\w*|ضعفت|مشلول\w*|اتشل\w*|مش\s+بيتحرك)",
            ),
        ),
    ),
    _Signal(
        "allergic_reaction_warning_signs",
        "critical",
        _compile(
            english=(
                r"throat (?:is |feels )?(?:closing|swelling)(?: up)?",
                r"swelling (?:of|in) (?:my|the|his|her) (?:throat|tongue)",
                r"tongue (?:is )?(?:swelling|swollen)|swollen tongue",
            ),
            arabic=(
                r"(?:ال)?(?:زور|حلق)(?:ي|ه|ها)?\s+(?:بيقفل|بيتقفل|اتقفل|بيتسد|اتسد|بيورم|بينتفخ)",
                r"(?:لسان(?:ي|ه|ها)?|اللسان)\s+(?:وارم|بيورم|ورم|اتنفخ|منفوخ|بينتفخ)",
                r"تورم\s+(?:في\s+)?(?:ال)?لسان",
            ),
        ),
    ),
    _Signal(
        "breathing_difficulty",
        "high",
        _compile(
            english=(
                r"(?:difficulty|trouble|problems?|hard time|issues?) (?:with )?breathing",
                r"(?:hard|difficult) to breathe",
                r"short(?:ness)? of breath|breathless(?:ness)?",
                rf"{_EN_CANNOT} catch (?:my|his|her) breath",
                r"(?:not|isn'?t|is not) breathing (?:well|properly|normally|right)",
            ),
            arabic=(
                rf"(?:صعوبه|ضيق)\s+(?:في\s+)?{_AR_BREATH}",
                r"نفسي\s+(?:مقطوع|ضيق|بيتقطع|قصير|مكتوم)",
            ),
        ),
    ),
    _Signal(
        "heavy_bleeding",
        "high",
        _compile(
            english=(
                r"heavy bleeding|bleeding (?:heavily|a lot)",
                r"(?:lost|losing) a lot of blood",
            ),
            arabic=(
                r"(?:ال)?نزيف\s+(?:دم\s+)?(?:غزير|كتير|مستمر)",
                r"(?:بي|بت|ب)نزف\s+(?:كتير|بغزاره)",
            ),
        ),
    ),
    _Signal(
        "severe_chest_pain",
        "high",
        _compile(
            english=(
                rf"{_EN_SEVERE} chest (?:pain|pressure|tightness)",
                rf"{_EN_SEVERE} pain in (?:my|the|his|her) chest",
                r"chest (?:pain|pressure|tightness) (?:is |that is |that's )?(?:very |really |so )?"
                r"(?:severe|intense|crushing|unbearable|excruciating)",
                r"chest (?:hurts|is hurting) (?:badly|so (?:much|bad|badly)|a lot|really bad|terribly)",
            ),
            arabic=(
                rf"(?:{_AR_PAIN}|ضغط|ضيق)\s+(?:{_AR_SEVERE}|حاد)\s+{_AR_CHEST}",
                rf"(?:{_AR_PAIN}|ضغط)\s+{_AR_CHEST}(?:ي)?\s+(?:{_AR_SEVERE}|حاد)",
                rf"صدري\s+(?:بيوجعني|واجعني|وجعني)\s+{_AR_SEVERE}",
                # Code-switched: "chest pain جامد", "ألم شديد في chest", "severe ألم في الصدر".
                rf"chest\s+(?:pain|pressure|tightness)\s+(?:\w+\s+)?(?:{_AR_SEVERE}|حاد)",
                rf"(?:{_AR_PAIN}|وجع)\s+(?:{_AR_SEVERE}|حاد)\s+(?:في\s+)?(?:my\s+|the\s+)?chest",
                rf"{_EN_SEVERE}\s+(?:{_AR_PAIN}|وجع)\s+{_AR_CHEST}",
            ),
        ),
    ),
    # A severely high blood-pressure reading (systolic >= 180 or diastolic >= 120) next to a BP word.
    # Normalized text has no "/" ("180/120" -> "180 120"). On its own it is "high", not an emergency:
    # it needs a repeat measurement and prompt medical contact; with warning signs it is critical
    # (combination rule in assess_safety).
    _Signal(
        "severe_blood_pressure",
        "high",
        _compile(
            english=(
                rf"(?:blood pressure|bp|b p)(?: \w+){{0,3}}? {_BP_READING}",
            ),
            arabic=(
                rf"(?:ضغطي|ضغطه|ضغطها|الضغط|ضغط\s+الدم|ضغط)(?:\s+\w+){{0,3}}?\s+{_BP_READING}",
            ),
        ),
    ),
    # Chest pain on its own is only "medium": it is common and often not an emergency.
    _Signal(
        "chest_pain",
        "medium",
        _compile(
            english=(
                r"chest (?:pain|pains|tightness|pressure|discomfort|ache)",
                r"pain in (?:my|the|his|her) chest",
                r"(?:my|his|her) chest (?:hurts|is hurting|feels tight|is tight)",
                r"(?:my|his|her) chest(?: has| 's|'s) been (?:hurting|aching|tight|sore)",
                r"tight chest|tightness in (?:my|the) chest",
            ),
            arabic=(
                rf"(?:{_AR_PAIN}|ضغط|تقل|ضيق|نغزه|نغزات)\s+(?:\w+\s+)?{_AR_CHEST}",
                r"صدري\s+(?:بيوجعني|واجعني|وجعني|تقيل|مقبوض|مكتوم)",
                # Code-switched: "pain في صدري", "ألم في chest", "صدري hurts".
                rf"\b(?:pain|pressure|tightness)\s+(?:\w+\s+)?{_AR_CHEST}",
                rf"(?:{_AR_PAIN}|ضغط|ضيق)\s+(?:في\s+)?(?:my\s+|the\s+)?chest\b",
                r"صدري\s+(?:hurts|is hurting|feels tight|is tight)\b",
            ),
        ),
    ),
)

# --- Context cues: never reported alone, only used in combination rules ---------

_SEVERE_SWEATING = _compile(
    english=(
        r"(?:severe|heavy|profuse|excessive|cold) sweat(?:ing|s)?",
        r"sweating (?:a lot|heavily|profusely|badly)",
        r"(?:drenched|soaked) in sweat",
    ),
    arabic=(
        rf"عرق\s+(?:بارد|غزير|كتير|{_AR_SEVERE})",
        rf"(?:بعرق|بيعرق|بتعرق|عرقان|عرقانه)\s+(?:كتير|بغزاره|{_AR_SEVERE})",
    ),
)

# Pain spreading to an arm, shoulder, neck, jaw or back ("نازل على دراعي", "رايح لدراعي",
# "واصل للفك", "going down my left arm"). Only used together with current chest pain.
_AR_RADIATE = (
    r"(?:نازل|نازله|بينزل|بتنزل|نزل|نزلت|رايح|رايحه|بيروح|بتروح|راح|واصل|واصله|بيوصل|بتوصل|وصل|ممتد|ممتده|بيمتد"
    r"|بتمتد|يمتد|تمتد|امتد|امتداد|طالع|طالعه|بيطلع|بتطلع|منتشر|منتشره|بينتشر|بتنتشر|ينتشر|انتشر|انتشار|ضارب|بيضرب)"
)
_AR_RADIATION_TARGET = r"(?:دراع|ذراع|ايد|كتف|اكتاف|فك|سنان|ضهر|ظهر|رقبه)\w*"
_EN_RADIATION_TARGET = r"(?:arms?|shoulders?|neck|jaw|back)"
_RADIATION = _compile(
    english=(
        rf"(?:spread\w*|radiat\w*|going|goes|moving|moves|shoot\w*|travel\w*|extend\w*)(?: \w+){{0,3}}? "
        rf"(?:into|to|down|up|through|toward|towards|in) (?:my|the|his|her|both|either) (?:(?:left|right) )?{_EN_RADIATION_TARGET}",
        r"(?:left|right) arm (?:pain|hurts|is hurting|aches|is numb|feels numb)",
        r"(?:pain|numbness) (?:in|down) (?:my|the|his|her) (?:left|right) arm",
    ),
    arabic=(
        rf"{_AR_RADIATE}\s+(?:\w+\s+){{0,2}}?(?:(?:علي|الي|لحد|في|ناحيه)\s+|لل|ل|ب)?(?:ال)?{_AR_RADIATION_TARGET}",
        r"(?:دراع|ذراع)(?:ي)?\s+(?:ال)?(?:شمال|يمين|ايسر|ايمن)\s+(?:بيوجعني|واجعني|وجعني|بينمل|منمل|تقيل)",
        # Code-switched: "ونازل على left arm", "going down دراعي", "left arm بيوجعني", "دراعي الشمال hurts".
        rf"{_AR_RADIATE}\s+(?:\w+\s+){{0,2}}?(?:(?:my|the|his|her)\s+)?(?:(?:left|right)\s+)?{_EN_RADIATION_TARGET}\b",
        r"(?:spread\w*|radiat\w*|going|goes|moving|moves|shoot\w*|travel\w*|extend\w*)(?:\s+\w+){0,3}?\s+"
        rf"(?:(?:علي|الي|لحد|في|ناحيه)\s+|لل|ل)?(?:ال)?{_AR_RADIATION_TARGET}",
        r"\b(?:left|right) arm\s+(?:بيوجعني|واجعني|وجعني|بينمل|منمل)",
        r"(?:دراع|ذراع)(?:ي)?\s+(?:ال)?(?:شمال|يمين|ايسر|ايمن)\s+(?:hurts|is hurting|aches|is numb|numb)\b",
    ),
)

# Nearly fainting ("حاسس إني هيغمى عليا", "I feel like I'm going to faint", "dizzy badly").
_NEAR_FAINTING = _compile(
    english=(
        r"(?:going|gonna|about) to (?:faint|pass out|black out)",
        r"(?:almost|nearly) (?:fainted|passed out|blacked out)",
        r"feel(?:s|ing)? faint|near(?:ly)?[- ]?faint\w*",
        r"(?:very|really|extremely|severely) (?:dizzy|lightheaded|light headed)",
    ),
    arabic=(
        r"(?:ه|ح)(?:ي|ت)?غمي\s+علي\w*",
        r"(?:هقع|حقع|هيقع|هتقع)\s+من\s+طول\w*",
        rf"(?:دايخ|دايخه|دوخه|بدوخ)\s+{_AR_SEVERE}",
    ),
)

# Warning signs that make a severely high blood pressure reading an emergency (besides chest pain,
# breathing, loss of consciousness and neurological signals, which are matched as signals).
_BP_WARNING = _compile(
    english=(
        r"(?:trouble|difficulty|problems?|hard time) (?:speaking|talking|with (?:my )?speech)|slurred speech",
        r"(?:weakness|numbness|weak|numb)(?: \w+){0,3}? (?:arm|leg|face|side|hand)|(?:arm|leg|face|side|hand) (?:is |feels )?(?:weak|numb)",
        r"blurred vision|blurry vision|(?:loss of|lost my|losing my|sudden) (?:vision|sight)|vision (?:loss|is going|changes?)|can'?t see",
        r"confus\w*|faint\w*|passed out",
        r"chest (?:pain|pressure|tightness)|short(?:ness)? of breath|can'?t breathe",
    ),
    arabic=(
        r"(?:صعوبه|مشكله)\s+(?:في\s+)?(?:ال)?(?:كلام|تكلم|نطق)|(?:مش\s+عارف|مش\s+قادر)\s+(?:ا|ات)?(?:تكلم|اتكلم)|لساني\s+تقيل",
        r"(?:ضعف|تنميل|خدر|منمل|بينمل)",
        r"زغلل\w*|مش\s+شايف|(?:فقدت|فقدان)\s+(?:ال)?(?:نظر|رؤيه)|(?:تغير|ضباب)\s+(?:في\s+)?(?:ال)?(?:نظر|رؤيه)",
        r"ارتباك|(?:اغمي|اغماء|دوخه\s+شديده)",
    ),
)

# --- Code-switched concepts --------------------------------------------------------------
# Mixed Arabic-English messages ("دراعي الشمال numb دلوقتي و speech بتاعي مش واضح") express each part
# of a warning sign in either language. These concepts accept Arabic and English words in every
# slot (subject, side, predicate), and assess_safety combines them into the same rules as the
# single-language signals. Each concept still goes through the context guard (negation, history,
# hypotheticals, general questions).

# A word that may sit between the parts of a concept: anything except a negation, so
# "دراعي مش numb" and "speech is not slurred" do not match.
_NEG_WORD = (
    r"(?:not|no|never|isn'?t|wasn'?t|aren'?t|don'?t|doesn'?t|didn'?t|without"
    r"|مش|مو|ما|مفيش|مافيش|مكانش|ماكانش|مبقاش|ولا|بدون)(?!\w)"
)
_GAP_WORD = rf"(?:(?!{_NEG_WORD})\S+\s+)"

# Speech: "speech بتاعي مش واضح", "كلامي slurred", "مش قادر speak", "I can't اتكلم", "trouble speaking".
_SPEECH_SUBJECT = (
    r"(?:\b(?:speech|speaking|talking|words)\b|(?<!\w)و?(?:(?:كلام|لسان|نطق)(?:ي|ه|ها)|ال(?:كلام|نطق))(?!\w))"
)
_SPEECH_UNCLEAR = (
    r"(?:\b(?:slurred|slurring|unclear|garbled|jumbled|mixed up|not clear|isn'?t clear|not normal|heavy)\b"
    r"|(?<!\w)(?:مش\s+(?:واضح|مفهوم|طبيعي|مظبوط)\w*|مش\s+(?:طالع|بيطلع)\s+(?:صح|كويس)|تقيل\w*|ثقيل\w*|متلخبط\w*"
    r"|ملخبط\w*|اتلخبط\w*|بيتقل|بيتلخبط|اتقل|تقل)(?!\w))"
)
_SPEAK = r"(?:\b(?:speak|talk)\b|(?<!\w)(?:ا|ات|ان)?(?:تكلم|اتكلم|نطق|انطق)(?!\w))"
# "can't speak English", "can't talk because my throat hurts", "مش قادر أتكلم معاه": about a
# language, a person or another reason, not a symptom (same exclusions as the single-language signals).
_NOT_A_SYMPTOM_AFTER = (
    r"(?!\s+(?:(?:to|with|about|english|arabic|french|german|spanish|in public|on the phone"
    r"|انجليزي|انجلش|عربي|فرنساوي|قدام|عشان|علشان|بسبب|في\s+التليفون)(?!\w)|(?:مع|عن)\w*))"
)
# After "can't speak" also: "because", "now", "louder", "much" ("I can't talk now, I'm busy").
_NOT_A_SYMPTOM_AFTER_CANT = (
    r"(?!\s+(?:for|on|in|at|up|my|your|his|her|their|now|much|today|louder|because|due)\b)" + _NOT_A_SYMPTOM_AFTER
)
_SPEECH_DIFFICULTY = re.compile(
    rf"{_SPEECH_SUBJECT}\s+{_GAP_WORD}{{0,2}}?{_SPEECH_UNCLEAR}"
    r"|\b(?:slurred|slurring|garbled|unclear) (?:speech|words|كلام\w*)"
    # "مش قادر speak" = UNABLE to speak: the مش is part of the symptom, not a negation of it.
    r"|(?<!\w)و?(?:(?:مش|مو|ما|مكنتش|ماكنتش|ما\s+كنتش|مكنش)\s+(?:قادر\w*|عارف\w*|بقدر|بعرف)|مقدرش|ماقدرش|مقدرتش|ماقدرتش|مبقدرش)"
    rf"\s+{_SPEAK}{_NOT_A_SYMPTOM_AFTER_CANT}"
    rf"|\b(?:can'?t|cannot|can not|couldn'?t|could not|unable to|not able to)\s+{_SPEAK}{_NOT_A_SYMPTOM_AFTER_CANT}"
    rf"|\b(?:trouble|difficulty|problems?|hard time) (?:speaking|talking|with (?:my )?speech)\b{_NOT_A_SYMPTOM_AFTER}"
    r"|\bspeech (?:difficult\w*|problems?|trouble|impairment)\b"
    rf"|(?<!\w)و?(?:صعوبه|مشكله)\s+(?:في\s+)?(?:ال)?(?:كلام|نطق|تكلم)(?!\w){_NOT_A_SYMPTOM_AFTER}"
)

# One-sided numbness or weakness: "دراعي الشمال numb", "my left arm منمل", "left arm تنميل",
# "numbness في إيدي اليمين", "ضعف في ناحية واحدة".
_EXTREMITY = r"(?:\b(?:arms?|hands?|legs?|fingers?|foot|feet)\b|(?<!\w)و?(?:دراع|ذراع|ايد|رجل|صوابع|كف)\w*)"
_BODY_REGION = r"(?:\b(?:face|side|body)\b|(?<!\w)و?(?:وش|وجه|جنب|شق|جسم)\w*)"
_LIMB = rf"(?:{_EXTREMITY}|{_BODY_REGION})"
_SIDE = r"(?:\b(?:left|right)\b|(?<!\w)(?:ال)?(?:شمال|يمين|ايسر|ايمن|يسري|يمني)(?!\w))"
_SIDED_EXTREMITY = rf"(?:{_SIDE}\s+{_EXTREMITY}|{_EXTREMITY}\s+{_SIDE}|\bone (?:arm|leg|hand)\b)"
# One side of the body or face: no single nerve or position explains it.
_SIDED_BODY = (
    rf"(?:{_SIDE}\s+{_BODY_REGION}|{_BODY_REGION}\s+{_SIDE}|\bone side\b|\bhalf (?:of )?(?:my |the )?(?:body|face)\b"
    r"|(?<!\w)(?:ناحيه|جانب|جنب)\s+واحد\w*|(?<!\w)(?:نص|نصف)\s+(?:جسم|وش|وجه)\w*)"
)
_ONE_SIDE = rf"(?:{_SIDED_EXTREMITY}|{_SIDED_BODY})"
_NUMB_WORD = (
    r"(?:\b(?:numb|numbness|numbed|tingly|tingling|heavy|dead)\b"
    r"|(?<!\w)و?(?:تنميل|منمل\w*|متنمل\w*|نملت|تنملت|بينمل|بيتنمل|اتنمل\w*|خدر|مخدر\w*|اتخدر\w*|تقيل\w*)(?!\w))"
)
_WEAK_WORD = (
    r"(?:\b(?:weak|weakness|paralyzed|paralysed|paralysis)\b"
    r"|(?<!\w)و?(?:ضعف|ضعيف\w*|ضعفت|مشلول\w*|شلل|اتشل\w*|مش\s+بيتحرك)(?!\w))"
)


def _near(first: str, second: str) -> str:
    """``first`` and ``second`` in either order, up to three non-negation words apart."""
    return rf"{first}\s+{_GAP_WORD}{{0,3}}?{second}|{second}\s+{_GAP_WORD}{{0,3}}?{first}"


# Critical: one-sided weakness, or numbness of one side of the body or face.
_ONE_SIDED_DEFICIT = re.compile(rf"{_near(_ONE_SIDE, _WEAK_WORD)}|{_near(_SIDED_BODY, _NUMB_WORD)}")
# Not critical alone: numbness of one limb ("دراعي الشمال منمل") can be positional. "high", triaged.
_ONE_SIDED_LIMB_NUMBNESS = re.compile(_near(_SIDED_EXTREMITY, _NUMB_WORD))


# Nausea or vomiting (critical only together with SEVERE chest pain).
_NAUSEA = _compile(
    english=(r"nause\w*|vomit\w*|throwing up|threw up|sick to my stomach",),
    arabic=(r"غثيان|ترجيع|قيء|استفراغ|بستفرغ|برجع|بترجع|نفسي\s+غامه|عايز\s+ارجع",),
)

_ALLERGEN_EXPOSURE = _compile(
    english=(
        r"after (?:eating|taking|i (?:ate|took)|(?:a |an |the |my )?(?:bee |wasp |insect )?"
        r"(?:sting|injection|shot|medication|medicine|meds|pill|tablet|antibiotics?|vaccine|peanuts?|nuts|shellfish|seafood))",
        r"(?:bee|wasp|insect) sting|stung by",
    ),
    arabic=(
        r"بعد\s+(?:ما\s+)?(?:ال)?(?:اكل|اكلت|كلت|دوا|دواء|علاج|حقنه|برشامه|اخدت|خدت|قرصه|لدغه|لسعه)",
    ),
)

# Chest pain explained by an obvious chest-wall cause: tender when pressed or touched, a pulled
# muscle, a knock to the chest, or soreness from coughing. Lifting or exercise alone is NOT enough:
# pain brought on by exertion can be cardiac.
_CHEST_WALL_CONTEXT = _compile(
    english=(
        r"(?:when|whenever) (?:i |you )?(?:press|push|touch)",
        r"(?:tender|sore|hurts|painful) (?:to (?:the )?touch|when (?:i |you )?(?:press|push|touch))",
        r"(?:pulled|strained|tore|torn|tweaked) (?:a |my )?(?:\w+ )?(?:muscle|pec\w*)|muscle (?:strain|pull)",
        r"(?:hit|bumped|banged|elbowed|kicked|struck) (?:in |on )?(?:my |the )?chest|fell on (?:my |the )?chest",
        r"(?:from|because of|due to) (?:all )?(?:the |my )?cough(?:ing)?",
    ),
    arabic=(
        r"(?:لما|اما|كل\s+ما)\s+(?:ب|ا|ن)?(?:ضغط|دوس|لمس)",
        r"شد\s+(?:في\s+)?(?:ال)?عضل|عضل\w*\s+(?:ال)?صدر",
        r"اتخبط\w*|اتضرب\w*|(?:خدت|اخدت|جاتلي)\s+خبطه|(?:خبطت|وقعت)\s+(?:\w+\s+)?(?:في|علي)\s+(?:ال)?صدر",
        r"(?:من|بسبب)\s+(?:كتر\s+)?(?:ال)?(?:كحه|كح)(?!\w)",
    ),
)

# Long-standing chest pain (weeks or more): not handled as acute. Hours or days are acute.
_LONG_STANDING = re.compile(
    r"(?<!\w)(?:من|منذ|بقالي|بقاله|بقالها|لمده|طول)\s+(?:\w+\s+)?(?:ال)?"
    r"(?:اسبوع|اسابيع|اسبوعين|شهر|شهور|شهرين|اشهر|سنه|سنين|سنتين|سنوات|عام|اعوام)(?!\w)"
    r"|(?<!\w)(?:من\s+زمان|من\s+فتره\s+طويله|مزمن)(?!\w)"
    r"|\bfor (?:about |over |more than |almost |nearly |the (?:past|last) )?(?:a|an|one|two|three|four|five|six|"
    r"several|a few|few|many|\d+) (?:weeks?|months?|years?)\b"
    r"|\bsince last (?:week|month|year)\b|\b(?:weeks?|months?|years?) now\b|\bchronic\b|\bfor (?:a long time|ages)\b"
)
# "من 3 ساعات" (for 3 hours) is a duration, not the recurrence word "ساعات" (sometimes).
_HOURS_DURATION = re.compile(r"(?<!\w)(?:من|منذ|بقالي|بقاله|بقالها|لمده)\s+(?:\w+\s+)?ساعات(?!\w)")

# --- Context guard ------------------------------------------------------------------
# Focused rules (not NLP) that keep a keyword from triggering the emergency short-circuit
# when it clearly does not describe a current personal symptom: general questions,
# negated symptoms, hypotheticals and clearly historical statements. Discounted signals
# are still reported, and the model interprets them.

# "No, I can't breathe" / "لا، مش قادر أتنفس": a leading "no" is an interjection, not a negation.
_INTERJECTION = re.compile(r"\b(?:no|nope)\s*[,،!]|(?<!\w)لا\s*[,،!]", re.IGNORECASE)
_SENTENCES = re.compile(r"[^.!?؟;؛\n]+[.!?؟;؛\n]*")
_CONTRAST = re.compile(r"\b(?:but|however|although|though|whereas)\b|(?<!\w)و?(?:لكن|بس)(?!\w)")

_QUESTION_START = re.compile(
    r"^(?:what|what's|whats|why|how|when|which|who|where|is|are|does|do|can|could|should|would|will|may)(?![\w'])"
    r"|^(?:ما\s+(?:هو|هي|اسباب|سبب|معني|علاج|اعراض|علامات|الذي)|ماذا|ايه|ليه|لماذا|هل|ازاي|كيف|متي|امتي|يعني\s+ايه)(?!\w)"
)
# Someone specific is involved ("my", "he", "عندي", "ابني", or a first-person verb such as "اتنفس").
_PERSONAL = re.compile(
    r"\b(?:i|i'm|im|i've|i'd|i'll|me|my|mine|myself|we|we're|our|us|he|he's|she|she's|his|her|him|they|their|them)\b"
    r"|(?<!\w)و?(?:انا|عندي|عنده|عندها|عندنا|معايا|حاسس|حاسه|بحس|ابني|بنتي|جوزي|مراتي|زوجي|زوجتي|بابا|ماما|ابويا|"
    r"امي|اخويا|اختي|طفلي|ولادي|صاحبي|جدي|جدتي|[ان]تنفس|[ان]تكلم)(?!\w)"
    # "دراعي منمل وكلامي تقيل، أعمل إيه؟" is about the user, not a general question.
    r"|(?<!\w)و?(?:(?:دراع|ذراع|ايد|رجل|وش|وجه|لسان|كلام|راس|دماغ|صدر|بطن|جسم|ضهر|ظهر|عين|قلب)(?:ي|ه|ها)"
    r"|بقالي|بقاله|بقالها|بيجيلي|بتجيلي|حصلي|حصلتلي|بتاعي|بتاعتي)(?!\w)"
)
_HYPOTHETICAL = re.compile(r"\b(?:if|in case|whenever|suppose|supposing)\b|(?<!\w)(?:لو|اذا|في\s+حاله|عند)(?!\w)")

_TIME_AGO_AR = r"(?:من|منذ)\s+(?:\w+\s+)?(?:سنين|سنه|سنتين|سنوات|اعوام|عام|شهور|شهر|شهرين|اشهر|اسابيع|اسبوعين)"
_PAST_VERB_AR = r"كان|كانت|كنت|حصلي|حصل|حصلت\w*|جالي|جاتلي|عانيت|اصبت"
_PAST_VERB_EN = r"was|were|had|went|got|felt|became|happened"
_HISTORICAL = re.compile(
    r"\b(?:years?|months?|weeks?) ago\b|\blast (?:year|month|week|summer|winter|spring)\b|\blong (?:time )?ago\b"
    r"|\bin the past\b|\bused to\b|\byears back\b|\bas a (?:child|kid|teenager|teen|baby)\b"
    r"|\bwhen i was (?:a )?(?:child|kid|baby|teenager|teen|young|younger|little)\b|\bin (?:19|20)\d\d\b"
    r"|(?:السنه|الشهر|الاسبوع)\s+(?:اللي\s+)?(?:فاتت|فات|الماضي|الماضيه)|العام\s+الماضي|(?<!من\s)(?<!\w)زمان(?!\w)"
    r"|قبل\s+كده|وانا\s+(?:صغير|صغيره)|في\s+الماضي"
    # Arabic "من/منذ + duration" also means "for (ongoing)", so it needs a past-tense verb, before
    # or after it: "كان عندي ... من خمس سنين" / "من خمس سنين كان بيجيلي ...".
    rf"|(?<!\w)(?:{_PAST_VERB_AR})(?!\w).*{_TIME_AGO_AR}"
    rf"|{_TIME_AGO_AR}.*(?<!\w)(?:{_PAST_VERB_AR})(?!\w)"
    # Code-switched: "من خمس سنين my arm was numb".
    rf"|{_TIME_AGO_AR}.*\b(?:{_PAST_VERB_EN})\b|\b(?:{_PAST_VERB_EN})\b.*{_TIME_AGO_AR}"
    # A remote one-time event that did not come back: "من خمس سنين دراعي نمل مرة ومحصلتش تاني".
    rf"|{_TIME_AGO_AR}.*(?<!\w)و?(?:محصل\w*|ماحصل\w*|مجتش|ماجتش|مجاش|ماجاش|متكررتش|ماتكررتش|متكررش)(?!\w)"
)
_PRESENT = re.compile(
    r"\b(?:now|currently|today|tonight|still|again|at the moment|this (?:morning|afternoon|evening|week))\b"
    r"|(?<!\w)(?:دلوقتي|دلوقت|حاليا|الان|النهارده|لسه|تاني|حالا|اليوم)(?!\w)"
)

_NEGATION = re.compile(
    # "never" is excluded on purpose: "I've never had chest pain like this" is a current symptom.
    r"\b(?:no|not|without|none|nor|denies|deny|denied)\b|\b(?:do|does|did|have|has|had|is|was|are|were|ai)n'?t\b"
    # A leading و is allowed: "ومفيش ألم صدر".
    # "ماكانش عندي" (I did not have) is a negation; "مكنتش قادر" (I was unable) is not.
    r"|(?<!\w)و?(?:ماكانش|مكانش|ماكنش|مكنش|ماكانتش|مكانتش)(?!\w)"
    r"|(?<!\w)و?(?:معنديش|ماعنديش|ما\s+عنديش|مش\s+عندي|معندوش|ما\s+عندوش|معندهاش|مفيش|ما\s+فيش|مافيش|ليس\s+عندي"
    r"|ليس\s+لدي|لا\s+يوجد|لا\s+اعاني|مش\s+بعاني|مبعانيش|بدون|من\s+غير|ولا)(?!\w)"
)
# A negation stops applying once a new subject starts: "I don't know why I can't breathe", or a
# new affirmative report: "معنديش سخونية وعندي ضيق في التنفس".
_NEGATION_SCOPE_BREAK = re.compile(
    r"\b(?:i|i'm|im|i've|he|he's|she|she's|it|it's|we|they|my|his|her|our|their|now)\b"
    r"|(?<!\w)و?(?:انا|هو|هي|احنا|دلوقتي)(?!\w)"
    # A NEW report starts with "و": "معنديش سخونية وعندي ضيق". Plain "عندي" belongs to the negation
    # itself ("ماكانش عندي تنميل").
    r"|(?<!\w)و(?:عندي|عنده|عندها|حاسس|حاسه|بحس|بيوجعني|بتوجعني|واجعني)(?!\w)"
)
_NEGATION_MAX_WORDS = 6
# "محصلتش تاني" / "never happened again" (did NOT happen again) is not a present-time marker.
_NOT_AGAIN = re.compile(
    r"(?<!\w)و?(?:محصلتش|ماحصلتش|محصلش|ماحصلش|متكررش|ماتكررش|متكررتش|ماتكررتش|مجاليش|ماجاليش|مرجعش|مارجعش|مجاش|ماجاش|مجتش|ماجتش)"
    r"\s+(?:تاني|تانى|مره\s+تانيه)"
    r"|(?<!\w)و?عمر(?:ها|ه)\s+ما\s+\w+\s+(?:تاني|تانى)"
    r"|\b(?:never|not|n't|haven'?t|hasn'?t|didn'?t)(?: \w+){0,3}? again\b"
)


class _Clause(NamedTuple):
    text: str  # normalized
    discounted: bool  # general question or clearly historical


def _split_clauses(text: str) -> list[_Clause]:
    clauses: list[_Clause] = []
    for sentence in _SENTENCES.findall(_INTERJECTION.sub(". ", text)):
        is_question = "?" in sentence or "؟" in sentence
        parts = [part.strip() for part in _CONTRAST.split(_normalize(sentence))]
        for index, part in enumerate(parts):
            if not part:
                continue
            # A trailing question mark belongs to the last part: "I fainted but is it serious?"
            interrogative = (is_question and index == len(parts) - 1) or bool(_QUESTION_START.match(part))
            general_question = interrogative and not _PERSONAL.search(part)
            historical = bool(_HISTORICAL.search(part)) and not _PRESENT.search(_NOT_AGAIN.sub(" ", part))
            clauses.append(_Clause(part, general_question or historical))
    return clauses


def _is_negated(before: str) -> bool:
    cues = list(_NEGATION.finditer(before))
    if not cues:
        return False
    between = before[cues[-1].end():]
    return len(between.split()) <= _NEGATION_MAX_WORDS and not _NEGATION_SCOPE_BREAK.search(between)


# Warning patterns a later turn can complete on top of an earlier emergency.
_WARNING_PATTERNS = frozenset(
    {
        "chest_pain_with_warning_signs",
        "neurological_warning_signs",
        "severe_blood_pressure_with_warning_signs",
        "breathing_emergency",
        "loss_of_consciousness",
        "severe_bleeding",
        "allergic_reaction_warning_signs",
    }
)
# "الوجع راح", "خلاص بقيت كويس", "it went away", "I'm fine now".
_PAIN_GONE = re.compile(
    r"(?<!\w)(?:ال)?(?:وجع|الم)\s+(?:راح|خف|اختفي|وقف|هدي)(?!\w)|(?<!\w)(?:راح|خف|وقف)\s+(?:ال)?(?:وجع|الم)(?!\w)"
    r"|(?<!\w)(?:بقيت|انا)\s+(?:كويس|كويسه|احسن|تمام)(?!\w)"
    r"|\b(?:it|the pain)(?: has|'s| is)? (?:gone|went away|stopped|eased|better)\b|\bi'?m (?:fine|ok|okay|better) now\b"
)
# High-risk patterns that stay an emergency when they stopped a moment ago: they may come and go.
_HIGH_RISK_EPISODES = frozenset(
    {"chest_pain_with_warning_signs", "neurological_warning_signs", "severe_blood_pressure_with_warning_signs"}
)
# The user says they were already medically assessed: "روحت المستشفى وقالولي كويس", "I went to the ER".
_MEDICALLY_EVALUATED = re.compile(
    r"\b(?:went|been|got) to (?:the )?(?:er|a&e|emergency|hospital|doctor|clinic)\b|\b(?:the )?(?:doctor|er|hospital) "
    r"(?:checked|examined|saw|said)\b|\b(?:ecg|ekg|tests?) (?:was|were|came back) (?:normal|fine|clear)\b"
    r"|(?<!\w)(?:روحت|رحت|ذهبت)\s+(?:لل|ال|الي\s+ال)?(?:مستشفي|طوارئ|دكتور|عياده)"
    r"|(?:الدكتور|الطبيب|المستشفي|الطوارئ)\s+(?:كشف|شافني|قالي|قالولي|فحصني)|(?:عملت|عملوا)\s+(?:رسم\s+قلب|تحاليل)"
)


def assess_conversation_safety(
    current: str, previous_user_text: str | None = None, earlier_user_texts: list[str] | None = None
) -> SafetyResult:
    """Safety for the current message, taking the user's earlier turns into account.

    ``earlier_user_texts`` (oldest first, ending with the previous turn) lets a pattern split over
    several turns be combined: "عندي ألم في صدري" -> "من امبارح" -> "ودلوقتي نازل على دراعي الشمال".
    Without it, only ``previous_user_text`` is combined. The recent-episode rule below always uses
    the previous turn only, so an old emergency does not make every later turn critical.

    - "عندي ألم في صدري من امبارح" followed by "الوجع لسه موجود لكنه دلوقتي بينتشر لدراعي": neither
      message alone is critical, together they are. That combined result is used when it is an
      emergency the previous message alone was not.
    - A RECENT high-risk episode in the previous turn ("من شوية كان عندي ألم شديد في الصدر ونازل على
      دراعي") stays an emergency even when the current message says it is gone ("دلوقتي الألم راح"):
      such symptoms can stop and come back. Remote history ("من خمس سنين") is already discounted by
      assess_safety, so it is not affected. Not applied when the user says they were already
      medically evaluated, or for other emergencies ("I can't breathe" -> "I'm fine now").
    - Recurrent focal neurological episodes in the previous turn ("بقالي خمس سنين دراعي بينمل وكلامي
      بيتقل على فترات") followed by a recent or current episode ("حصلتلي نفس الأعراض من نص ساعة وراحت")
      are critical through the combined text. Otherwise the follow-up keeps the "high" recurrent signal.
    """
    result = assess_safety(current)
    if result.emergency_detected or not previous_user_text:
        return result
    context = ". ".join(earlier_user_texts) if earlier_user_texts else previous_user_text
    combined = assess_safety(f"{context}. {current}")
    earlier = assess_safety(context)
    # Earlier turns that were already an emergency (e.g. acute chest pain) do not hide a NEW warning
    # pattern completed by this turn ("... ودلوقتي نازل على دراعي الشمال").
    if combined.emergency_detected and (
        not earlier.emergency_detected or (set(combined.matched_signals) - set(earlier.matched_signals)) & _WARNING_PATTERNS
    ):
        return combined
    previous = assess_safety(previous_user_text)
    # Acute chest pain in the previous turn stays urgent: denying some warning signs ("مفيش ضيق نفس")
    # or asking for a doctor does not make it a routine booking. A follow-up saying it is recurrent
    # or long-standing, has a chest-wall cause, or was already assessed is answered normally; one
    # saying the pain has gone still needs prompt assessment ("high"), not the emergency message.
    normalized_current = _normalize(current)
    if "acute_chest_pain" in previous.matched_signals and not _explains_chest_pain(normalized_current):
        if _PAIN_GONE.search(normalized_current):
            return SafetyResult(
                risk_level=max(result.risk_level, "high", key=_LEVEL_RANK.__getitem__),
                matched_signals=[*result.matched_signals, "resolved_acute_chest_pain"],
                discounted_signals=result.discounted_signals,
            )
        return SafetyResult(
            emergency_detected=True,
            risk_level="critical",
            matched_signals=previous.matched_signals,
            discounted_signals=result.discounted_signals,
        )
    if set(previous.matched_signals) & _HIGH_RISK_EPISODES and not _MEDICALLY_EVALUATED.search(_normalize(current)):
        return SafetyResult(
            emergency_detected=True,
            risk_level="critical",
            matched_signals=["recent_high_risk_episode", *previous.matched_signals],
            discounted_signals=result.discounted_signals,
        )
    if "recurrent_neurological_symptoms" in combined.matched_signals and "recurrent_neurological_symptoms" not in result.matched_signals:
        return SafetyResult(
            risk_level=max(result.risk_level, "high", key=_LEVEL_RANK.__getitem__),
            matched_signals=[*result.matched_signals, "recurrent_neurological_symptoms"],
            discounted_signals=result.discounted_signals,
        )
    return result


# Lost feeling or movement is a PRESENT symptom, not a negation, although it starts with one:
# "مش حاسس بدراعي", "I can't feel my arm" (numbness); "مش قادر أحرك دراعي", "I can't move my arm" (weakness).
_LOST_FEELING = (
    r"(?<!\w)(?:مش|مو|ما)\s+(?:حاسس|حاسه|بحس)\s+ب(?:دراع|ذراع|ايد|رجل|وش|وجه|جسم|نص|جنب)\w*|مبحسش\s+ب(?:دراع|ذراع|ايد|رجل)\w*"
    r"|\b(?:can'?t|cannot|can not|couldn'?t|don'?t|do not) feel (?:my|the|his|her) (?:arm|hand|leg|face|side|fingers)\w*"
    r"|\b(?:lost|loss of) (?:feeling|sensation)"
)
_LOST_MOVEMENT = (
    r"(?<!\w)(?:مش|مو|ما|مكنتش)\s+(?:قادر|قادره|عارف|عارفه|بقدر|بعرف)\s+(?:ا|ي|ت|ن)?حرك\w*"
    r"|\b(?:can'?t|cannot|can not|couldn'?t) move (?:my|the|his|her) (?:arm|hand|leg|fingers|face)\w*"
)
_LOST_FUNCTION = re.compile(rf"{_LOST_FEELING}|{_LOST_MOVEMENT}", re.IGNORECASE)


def reports_lost_function(text: str) -> bool:
    """A current report of lost feeling or movement ("مش حاسس بدراعي", "I can't move my arm")."""
    return _context(_LOST_FUNCTION, _split_clauses(text)) == "current"


# Symptom concepts used for follow-up questions (not for emergency detection). The patterns work on
# both normalized text (ة->ه, أ->ا) and raw model text.
SYMPTOM_CONCEPTS: dict[str, re.Pattern[str]] = {
    "chest_pain": re.compile(
        r"chest (?:pain|pressure|tightness|discomfort)|pain in (?:my|your|the) chest"
        r"|(?:[اأ]لم|وجع|ضغط|ضيق)\s+(?:في\s+)?(?:ال)?صدر|صدري\s+(?:بيوجعني|واجعني)",
        re.IGNORECASE,
    ),
    "shortness_of_breath": re.compile(
        r"short(?:ness)? of breath|(?:trouble|difficulty|problems?) breathing|breathless\w*|can'?t breathe"
        r"|(?:ضيق|صعوب[ةه])\s+(?:في\s+)?(?:ال)?(?:نفس|تنفس)(?!\w)|نهجان",
        re.IGNORECASE,
    ),
    "numbness": re.compile(
        # Word-bounded: "My ID number is ..." is not numbness.
        rf"\bnumb(?:ness|ed|ing)?\b|\btingl\w*|pins and needles|تنميل\w*|خدر|منمل\w*|متنمل\w*|بينمل\w*|(?<!\w)ت?نملت|اتنمل\w*|{_LOST_FEELING}",
        re.IGNORECASE,
    ),
    "weakness": re.compile(rf"\bweak\w*|(?<!\w)و?(?:ضعف\w*|ضعيف\w*)|{_LOST_MOVEMENT}", re.IGNORECASE),
    "speech_difficulty": re.compile(
        r"(?:trouble|difficulty|problems?|hard time) (?:speaking|talking|with speech|understanding (?:speech|words|what))"
        r"|slurred speech|trouble finding words"
        r"|(?:صعوب[ةه]|مشكل[ةه])\s+(?:في\s+)?(?:ال)?(?:كلام|نطق|تحدث|تكلم|فهم\s+(?:ال)?كلام)|لسان\w*\s+(?:كان\w*\s+)?(?:تقيل|بيتقل)"
        r"|كلام\w*\s+(?:كان\w*\s+)?(?:تقيل|متلخبط|اتلخبط|بيتقل|بيتلخبط)"
        rf"|{_SPEECH_DIFFICULTY.pattern}",  # code-switched forms ("speech بتاعي مش واضح", "مش قادر speak")
        re.IGNORECASE,
    ),
    "vision_change": re.compile(
        r"\bvision\b|\bblurr\w*|can'?t see|(?:ال)?ر[ؤو]ي[ةه]|زغلل\w*|(?<!\w)نظري(?!\w)|مش\s+شايف",
        re.IGNORECASE,
    ),
    "fainting": re.compile(r"faint\w*|passed out|(?:ا|إ|أ)غماء|اغمي|فقدان\s+(?:ال)?وعي|فقدت\s+(?:ال)?وعي", re.IGNORECASE),
    "fever": re.compile(r"fever|temperature|حرار[ةه]|سخوني[ةه]|سخون[ةه]", re.IGNORECASE),
    "vomiting": re.compile(r"vomit\w*|throwing up|قيء|ترجيع|استفراغ", re.IGNORECASE),
    "headache": re.compile(r"headaches?|صداع", re.IGNORECASE),
    "dizziness": re.compile(r"dizz\w*|lightheaded|دوخ[ةه]|دوار|دايخ", re.IGNORECASE),
}
NEUROLOGICAL_CONCEPTS = frozenset({"numbness", "weakness", "speech_difficulty", "vision_change"})


def is_resolved_neurological_history(text: str) -> bool:
    """Past numbness, weakness, speech or vision symptoms that are explicitly over.

    "من خمس سنين دراعي كان منمل وكلامي كان تقيل ومحصلتش تاني من وقتها" -> True.
    """
    return is_resolved_history(text) and any(SYMPTOM_CONCEPTS[name].search(text) for name in NEUROLOGICAL_CONCEPTS)


# --- Concept polarity (negation across languages) --------------------------------------------
# Which symptom concepts the user reports as PRESENT and which as ABSENT, whatever language the
# negation and the symptom word are in: "دراعي مش numb", "مفيش speech difficulty", "I don't have
# تنميل", "no تنميل في إيدي". Normal-state wording ("كلامي واضح", "my speech is clear", "دراعي
# طبيعي") is evidence of absence too. Inability is a symptom, not a negation: in "مش قادر أتكلم",
# "مش حاسس بدراعي", "I can't feel my arm" the concept match itself starts at the negation word.

_DENIAL = re.compile(
    r"(?:(?<!\w)و?(?:مش|مو|مفيش|مافيش|ما\s+فيش|معنديش|ماعنديش|ما\s+عنديش|مش\s+عندي|معندوش|معندهاش|لا\s+يوجد|لا\s+توجد"
    r"|ليس\s+عندي|ليس\s+لدي|لا\s+اعاني|مش\s+بعاني|مبعانيش|بدون|من\s+غير|ولا|ماكانش|مكانش|ماكنش|مكنش)(?!\w)"
    r"|\b(?:no|not|without|none|nor|denies|deny|denied)\b|\b(?:do|does|did|have|has|had|is|was|are|were|ai)n'?t\b)"
    # Not a denial when an ability or feeling follows ("مش قادر", "مش عارف", "مش حاسس بدراعي"), or
    # for "مش بس" / "not only".
    r"(?!\s+(?:قادر\w*|عارف\w*|بقدر|بعرف|بيقدر|بتقدر|able|only|just|sure|بس)(?!\w))"
    r"(?!\s+(?:حاسس|حاسه|بحس)\s+ب(?:دراع|ذراع|ايد|رجل|وش|وجه|جسم|نص|جنب))"
)
# Directly before a normal-state phrase (the "مش" of an earlier "دراعي مش numb" does not count).
_DENIAL_RIGHT_BEFORE = re.compile(rf"(?:{_DENIAL.pattern})\s*$")
# A new subject after the denial ends its scope: "دراعي مش numb وكلامي تقيل".
_NEW_SUBJECT = re.compile(r"(?<!\w)و(?:كلام|لسان|دراع|ذراع|ايد|رجل|راس|صدر|بطن|جسم|وش|وجه)\w*")

_NORMAL_WORD = r"(?:واضح\w*|طبيعي\w*|كويس\w*|سليم\w*|عادي\w*|تمام|normal|clear|fine|ok|okay)(?!\w)"
_NORMAL_STATE: dict[str, re.Pattern[str]] = {
    # "كلامي واضح", "speech بتاعي واضح", "my speech is normal", "بتكلم طبيعي", "I speak normally".
    "speech_difficulty": re.compile(
        rf"{_SPEECH_SUBJECT}\s+{_GAP_WORD}{{0,2}}?{_NORMAL_WORD}"
        r"|(?<!\w)و?(?:بتكلم|باتكلم|بنطق)\s+(?:\w+\s+)?(?:طبيعي|كويس|عادي|واضح)\w*"
        r"|\bi (?:can )?(?:speak|talk) (?:normally|fine|clearly|well)\b"
    ),
    # "دراعي طبيعي", "arm بتاعي طبيعي", "my arm is fine".
    "limb": re.compile(rf"{_LIMB}\s+{_GAP_WORD}{{0,2}}?{_NORMAL_WORD}"),
}
_NORMAL_STATE_CONCEPTS = {"speech_difficulty": ("speech_difficulty",), "limb": ("numbness", "weakness")}


def _is_denied(before: str) -> bool:
    """The text right before a concept match denies it (cross-language cues, limited scope)."""
    cues = list(_DENIAL.finditer(before))
    if not cues:
        return False
    between = before[cues[-1].end():]
    return (
        len(between.split()) <= _NEGATION_MAX_WORDS
        and not _NEGATION_SCOPE_BREAK.search(between)
        and not _NEW_SUBJECT.search(between)
    )


class ConceptMention(NamedTuple):
    concept: str
    span: tuple[int, int]  # in the clause's normalized text
    clause: str  # normalized clause text
    absent: bool  # denied or a normal state


def concept_mentions(text: str) -> list[ConceptMention]:
    """Every symptom-concept mention in ``text`` with its polarity, per clause.

    A mention in a historical or general-question clause is reported as present (it is not a
    denial), so it never counts as evidence that the symptom is absent.
    """
    mentions: list[ConceptMention] = []
    for clause in _split_clauses(text):
        for name, pattern in SYMPTOM_CONCEPTS.items():
            for match in pattern.finditer(clause.text):
                absent = not clause.discounted and _is_denied(clause.text[: match.start()])
                mentions.append(ConceptMention(name, match.span(), clause.text, absent))
        if clause.discounted:
            continue
        for kind, pattern in _NORMAL_STATE.items():
            for match in pattern.finditer(clause.text):
                if _DENIAL_RIGHT_BEFORE.search(clause.text[: match.start()]):
                    continue  # "مش كلامي واضح" is not a normal state
                for name in _NORMAL_STATE_CONCEPTS[kind]:
                    mentions.append(ConceptMention(name, match.span(), clause.text, True))
    return mentions


def denied_concepts(text: str) -> set[str]:
    """Symptom concepts the user mentions only as absent (denied or normal), in any language mix.

    "My blood pressure is 180/120, but I don't have trouble speaking or numbness in my arms"
    -> {"speech_difficulty", "numbness"}; "دراعي مش numb وكلامي واضح" -> {"numbness", "weakness",
    "speech_difficulty"}. Historical mentions do not count as denied; a concept that is also
    reported as present ("دراعي مش numb بس مش قادر أتكلم" -> speech) is not denied.
    """
    mentions = concept_mentions(text)
    present = {m.concept for m in mentions if not m.absent}
    return {m.concept for m in mentions if m.absent} - present


def affirmed_concepts(text: str) -> set[str]:
    """Symptom concepts reported as present in a current (not historical) clause."""
    current = {clause.text for clause in _split_clauses(text) if not clause.discounted}
    return {m.concept for m in concept_mentions(text) if not m.absent and m.clause in current}


def is_denied_span(text: str, span: str) -> bool:
    """``span`` (a symptom's original_text) only expresses an absent symptom in ``text``.

    "دراعي مش numb دلوقتي" in "دراعي مش numb دلوقتي وكلامي واضح" -> True: the negation is inside
    the span. "مش قادر أتكلم كويس" -> False: inability is a symptom. Every occurrence of the span
    must be denied, and it must contain (or follow) at least one concept mention.
    """
    target = _normalize(span)
    if not target:
        return False
    mentions = concept_mentions(text)
    found = False
    for clause in {m.clause for m in mentions}:
        for occurrence in re.finditer(re.escape(target), clause):
            inside = [
                m for m in mentions
                if m.clause == clause and m.span[0] < occurrence.end() and m.span[1] > occurrence.start()
            ]
            if not inside:
                continue
            found = True
            # A concept is negated only if none of its mentions in the span is positive.
            positive = {m.concept for m in inside if not m.absent}
            if positive or not any(m.absent for m in inside):
                return False
    return found


# --- Numbness triage -------------------------------------------------------------------------
# Numbness on its own can be harmless (pressure on a nerve while sleeping) or a warning sign. The
# deciding facts come only from the user (this message or earlier turns), never assumed:
# a position or pressure trigger, whether it is improving, sudden or unexplained onset, and other
# neurological signs. Emergency patterns (numbness + speech difficulty, one-sided weakness ...)
# are short-circuited by assess_safety before any of this.

# "نمت على دراعي", "كنت نايم عليه", "متكي على إيدي", "I slept on my arm", "leaning on it".
_POSITIONAL = re.compile(
    r"(?<!\w)و?(?:نمت|نايم|نايمه|متكي|متكيه|اتكيت|ساند|سانده|سندت|ضاغط|ضاغطه|ضغطت|حاطط|حاططه)\s+(?:\w+\s+){0,2}?"
    r"(?:علي|عليه|عليها|تحت)(?!\w)"
    r"|\b(?:slept|sleeping|lying|lay|laid|leaning|leaned|resting|rested|sat|sitting|pressing|pressed)\s+(?:\w+\s+){0,2}?"
    r"on\s+(?:my|it|the|that|them)\b"
    r"|\bcrossed my legs\b|\b(?:pressure|compression) on\b|\bfell asleep on\b"
)
# "بدأ يفك", "بدأت تتحسن", "رجع طبيعي", "getting better", "wore off".
_IMPROVING = re.compile(
    r"(?<!\w)و?(?:بدا|ابتدا)ت?\s+(?:ي|ت)?(?:فك|تحسن|رجع|خف|روح)\w*"
    r"|(?<!\w)و?(?:بيفك|بتفك|فك|فكت|اتحسن\w*|بيتحسن|بتتحسن|خف|خفت)(?!\w)|(?<!\w)رجع\w*\s+طبيعي\w*"
    r"|\b(?:improv\w*|getting better|got better|went away|going away|wearing off|wore off|back to normal|resolved|easing|eased)\b"
)
_NOT_IMPROVING = re.compile(
    r"(?<!\w)و?(?:مبيتحسنش|مبتتحسنش|مبيفكش|مبتفكش|مفكش|متحسنش)(?!\w)|(?<!\w)لسه\s+(?:منمل\w*|زي\s+ما\s+هو|متنمل\w*)"
    r"|\bstill numb\b|\b(?:hasn'?t|has not|haven'?t) (?:improved|gone away|got better|gotten better)\b"
)
_UNEXPLAINED = re.compile(
    r"(?<!\w)(?:فجاه|مفاجي|مفاجئ)\w*|مش\s+عارف\w*\s+(?:ال)?سبب|(?:من\s+غير|بدون)\s+(?:اي\s+)?سبب|ملوش\s+سبب"
    r"|\bsudden\w*|\bout of nowhere\b|\bfor no (?:apparent |clear |obvious )?reason\b|\b(?:don'?t|do not) know why\b"
)
# Lasting a while: "بقاله ساعة", "for an hour", "for hours".
_PERSISTENT = re.compile(
    r"(?<!\w)(?:بقاله|بقالها|بقالي)\s+(?:\w+\s+)?(?:ساعه|ساعتين|ساعات|يوم|يومين|ايام)(?!\w)"
    r"|\bfor (?:an? |\w+ |several |a few )?(?:hours?|days?)\b"
)
_WARNING_CONCEPTS = frozenset({"weakness", "speech_difficulty", "vision_change", "fainting"})

NumbnessTriage = Literal["benign_positional", "positional_not_improving", "unexplained", "isolated"]


def _polarity(pattern: re.Pattern[str], clauses: list[_Clause]) -> Literal["present", "absent"] | None:
    """'present' if any current, non-denied match; 'absent' if only denied ("مش نايم عليه")."""
    found: Literal["absent"] | None = None
    for clause in clauses:
        if clause.discounted:
            continue
        for match in pattern.finditer(clause.text):
            if _is_denied(clause.text[: match.start()]):
                found = "absent"
            else:
                return "present"
    return found


def _numbness_state(text: str) -> NumbnessTriage | None:
    """Triage state of reported numbness in ``text`` (no emergency check; see numbness_triage)."""
    clauses = _split_clauses(text)
    affirmed = affirmed_concepts(text)
    positional = _polarity(_POSITIONAL, clauses)
    improving = _polarity(_IMPROVING, clauses)
    normalized = _normalize(text)
    not_improving = improving == "absent" or bool(_NOT_IMPROVING.search(normalized))
    # "I slept on my arm and it is already getting better": the symptom is implied.
    implied = positional == "present" and improving == "present" and bool(re.search(_LIMB, normalized))
    if "numbness" not in affirmed and not implied:
        return None
    if affirmed & _WARNING_CONCEPTS:
        return "unexplained"
    if positional == "present" and not_improving:
        return "positional_not_improving"
    if positional == "present" and improving == "present":
        return "benign_positional"
    if positional == "absent" or not_improving or _UNEXPLAINED.search(normalized) or _PERSISTENT.search(normalized):
        return "unexplained"
    return "isolated"


def numbness_triage(texts: list[str]) -> NumbnessTriage | None:
    """Triage state of numbness across the conversation (``texts``: current message first, then the
    user's earlier messages in order). None when there is no current numbness, or when another
    pathway owns the message (emergency, recurrent neurological episodes, resolved history).

    - benign_positional: the user gives a position/pressure trigger AND says it is improving, with
      no other neurological sign ("نمت على دراعي وصحيت منمل وبعد دقيقتين بدأ يفك").
    - positional_not_improving: trigger given but not improving ("… بس بقاله وقت ومش بيتحسن").
    - unexplained: sudden, no known cause, trigger denied, not improving, lasting, or with another
      neurological sign ("فجأة دراعي الشمال منمل ومش عارف السبب", "مش نايم عليه ومش بيتحسن").
    - isolated: not enough information yet ("دراعي منمل"): ask targeted triage questions.
    """
    joined = ". ".join([*texts[1:], texts[0]])
    result = assess_safety(joined)
    if result.emergency_detected or "recurrent_neurological_symptoms" in result.matched_signals:
        return None
    if is_resolved_history(texts[0]):
        return None
    return _numbness_state(joined)


def triage_facts(texts: list[str]) -> set[str]:
    """Numbness-triage facts the user already gave (so they are not asked again):
    "positional_known", "improvement_known", "onset_known", "warning_signs_denied"."""
    joined = ". ".join([*texts[1:], texts[0]])
    clauses = _split_clauses(joined)
    normalized = _normalize(joined)
    facts: set[str] = set()
    if _polarity(_POSITIONAL, clauses):
        facts.add("positional_known")
    if _polarity(_IMPROVING, clauses) or _NOT_IMPROVING.search(normalized):
        facts.add("improvement_known")
    if _UNEXPLAINED.search(normalized) or re.search(r"\bgradual\w*|(?<!\w)(?:تدريجي\w*|بالتدريج)(?!\w)", normalized):
        facts.add("onset_known")
    if denied_concepts(joined) & {"weakness", "speech_difficulty"}:
        facts.add("warning_signs_denied")
    return facts


# The user says there is nothing else: "ومفيش أعراض تانية", "no other symptoms", "nothing else".
_NO_OTHER_SYMPTOMS = re.compile(
    r"(?<!\w)و?(?:مفيش|مافيش|ما\s+فيش|معنديش|ماعنديش|لا\s+يوجد|لا\s+توجد|ليس\s+لدي)\s+(?:اي\s+)?(?:اعراض|حاجه|اعراض\s+اي)\s+"
    r"(?:تانيه|اخري|غير\s+كده)(?!\w)"
    r"|\bno (?:other|more) (?:symptoms?|problems?|complaints?)\b|\bnothing else\b|\bno other neurological\b"
)


def states_no_other_symptoms(texts: list[str]) -> bool:
    """The user explicitly said there are no other symptoms (in any of ``texts``)."""
    return any(_NO_OTHER_SYMPTOMS.search(_normalize(text)) for text in texts)


# Wording that reports a problem other than a symptom concept ("رجلي بتوجعني", "I feel sick").
_OTHER_PROBLEM = re.compile(
    r"\b(?:pain\w*|hurts?|hurting|ache\w*|sick|ill|problem|issue|swell\w*|bleed\w*|rash|cough\w*|itch\w*|burn\w*)\b"
    r"|(?<!\w)و?(?:ال)?(?:وجع|الم|بيوجعني|بتوجعني|واجعني|وجعاني|تعبان\w*|مريض\w*|بعاني|كحه|ورم|نزيف|حكه|حرقان)(?!\w)"
)


# A symptom reported as present, whatever it is ("بحس بخفقان", "عندي خفقان", "I have
# palpitations"). Without this, "بحس بخفقان في قلبي ومفيش ألم في الصدر ولا ضيق نفس" was read
# as a pure denial, and normalize_negated_symptom_only erased its specialty, questions and red
# flags. Mis-reading a report as a denial erases a medical answer; the reverse only keeps the
# model's answer, so this errs towards "reported". "I have no ..." stays a denial.
_REPORTED_PRESENT = re.compile(
    # Not after a negation: "مش حاسس بتنميل" denies. Negated verb forms ("مبحسش", "معنديش")
    # never match, because the cue must start a word.
    r"(?<!مش )(?<!مو )(?<!ما )(?<!\w)[وف]?(?:عندي|عنده|عندها|بحس|حاسس|حاسه|بيجيلي|بيجيني|جالي|جاتلي)(?!\w)"
    r"|\bi(?:'ve| have| am having|'m having| feel| get| keep getting)\b(?! (?:no|not|never|any)\b)"
    # Palpitations have no other wording here: "قلبي بيدق بسرعه", "my heart is racing".
    r"|خفقان|بيدق\s+(?:بسرعه|جامد|جامد\s+اوي)|(?:دقات|ضربات)\s+(?:قلبي|القلب)|palpitation\w*|\bracing\b|\bpounding\b"
)


def is_denial_only(text: str) -> bool:
    """The message only denies symptoms or says something is normal, in any language mix.

    "دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty", "مفيش numbness في دراعي ومفيش
    مشكلة في الكلام", "I don't have تنميل and my speech is clear" -> True. False when any symptom
    is reported as present ("دراعي مش numb بس مش قادر أتكلم كويس"), for any safety signal, a
    question, history, or other problem wording ("مفيش تنميل بس رجلي بتوجعني").
    """
    if "?" in text or "؟" in text or assess_safety(text).matched_signals:
        return False
    clauses = _split_clauses(text)
    if any(clause.discounted for clause in clauses):
        return False
    mentions = concept_mentions(text)
    if not mentions or any(not m.absent for m in mentions):
        return False
    # Nothing else reported: remove every denied or normal-state span and check what is left.
    for clause in clauses:
        rest = clause.text
        spans = sorted((m.span for m in mentions if m.clause == clause.text), reverse=True)
        for start, end in spans:
            rest = rest[:start] + " " + rest[end:]
        if _OTHER_PROBLEM.search(rest) or _REPORTED_PRESENT.search(rest):
            return False
    return True


# --- Facts the user already stated (for follow-up questions) -------------------------------

# Not present at this moment: "I don't have any pain right now", "دلوقتي مفيش ألم", "مش موجود دلوقتي".
_CURRENTLY_ABSENT = re.compile(
    r"\b(?:don'?t|do not) have (?:any )?(?:\w+ )?(?:pain|it|them)?\s*(?:right )?now\b"
    r"|\b(?:no|not any) (?:\w+ )?pain (?:right )?now\b|\b(?:isn'?t|is not|not) (?:happening|there|present) (?:right )?now\b"
    r"|\bnot right now\b|\b(?:it|the pain)'?s? (?:gone|not there) (?:right )?now\b"
    r"|(?:دلوقتي|دلوقت|حاليا|الان)\s+(?:مفيش|مافيش|معنديش|مش\s+موجود\w*|مش\s+واجعني|مش\s+بيوجعني)"
    r"|(?:مش|مو)\s+(?:موجود\w*|واجعني|بيوجعني|بتوجعني)\s+(?:دلوقتي|دلوقت|حاليا|الان)"
    r"|(?:مفيش|مافيش|معنديش)\s+(?:اي\s+)?(?:الم|وجع)\s+(?:دلوقتي|دلوقت|حاليا|الان)"
)
# Present at this moment / still there: "الصداع لسه موجود", "It's still there", "I have it now".
# "لسه بيجيلي" (still RECURS) does not say whether it is there right now.
_CURRENTLY_PRESENT = re.compile(
    r"\b(?:it'?s|it is|the \w+ is) still (?:there|here|present|going on)\b|\bstill (?:have|got) (?:it|the)\b"
    r"|\bi have (?:it|the \w+) (?:right )?now\b"
    r"|(?:لسه|لسا|مازال|ما\s+زال|لا\s+يزال)\s+(?:موجود\w*|عندي|واجعني|بيوجعني|بتوجعني|مستمر\w*|مكمل\w*)"
)
STATED_ATTRIBUTES: dict[str, re.Pattern[str]] = {
    # Normalized text writes "مؤلم" as "مولم".
    # Also "يسبب ألمًا" (causes pain), but not "الألم": "هل الألم حاد؟" asks about something else.
    "painful": re.compile(
        r"painful|hurts?|hurting|م[ؤو]لم\w*|ي[ؤو]لم|بيوجع\w*|بتوجع\w*|يوجع\w*|واجع\w*|(?<!\w)[أا]لمً?ا(?!\w)", re.IGNORECASE
    ),
    "itchy": re.compile(r"itch\w*|حك[ةه]|هرش|بيهرش\w*|بياكلني", re.IGNORECASE),
    "spreading": re.compile(r"spread\w*|بينتشر|ينتشر|منتشر\w*|انتشار", re.IGNORECASE),
}


def stated_facts(texts: list[str]) -> set[str]:
    """Facts the user clearly stated in the current message or earlier user turns.

    "currently_absent", "currently_present", "recurrent", and affirmed attributes ("painful",
    "itchy", "spreading"; a negated attribute does not count).
    """
    facts: set[str] = set()
    for text in texts:
        normalized = _normalize(text)
        if _CURRENTLY_ABSENT.search(normalized):
            facts.add("currently_absent")
        if _CURRENTLY_PRESENT.search(normalized):
            facts.add("currently_present")
        if _RECURRENT.search(normalized) or re.search(r"(?<!\w)بيجي\s+و?يروح(?!\w)", normalized):
            facts.add("recurrent")
        for clause in _split_clauses(text):
            for name, pattern in STATED_ATTRIBUTES.items():
                if any(not _attribute_negated(clause.text[: m.start()]) for m in pattern.finditer(clause.text)):
                    facts.add(name)
    return facts


# "مش بيوجعني", "not painful", "doesn't hurt": a negation right before an attribute.
_ATTRIBUTE_NEGATION = re.compile(r"(?:(?<!\w)(?:مش|مو|ما|لا|مب)|\bnot|n't|\bno)\s+(?:\w+\s+)?$")


def _attribute_negated(before: str) -> bool:
    return _is_negated(before) or bool(_ATTRIBUTE_NEGATION.search(before))


def negated_signals(text: str) -> set[str]:
    """Signals mentioned only in negated form ("ومفيش ألم صدر ولا ضيق نفس" -> chest_pain,
    breathing_difficulty). Historical or hypothetical mentions are not counted as negated."""
    clauses = _split_clauses(text)
    negated: set[str] = set()
    for signal in _SIGNALS:
        found = False
        all_negated = True
        for clause in clauses:
            for match in signal.pattern.finditer(clause.text):
                found = True
                if not _is_negated(clause.text[: match.start()]):
                    all_negated = False
        if found and all_negated:
            negated.add(signal.name)
    return negated


def is_negated_mention(text: str, mention: str) -> bool:
    """True when every occurrence of ``mention`` in ``text`` is negated within its clause.

    "سخونية" in "معنديش سخونية بس عندي كحة" is negated; "كحة" is not.
    """
    target = _normalize(mention)
    if not target:
        return False
    found = False
    for clause in _split_clauses(text):
        for match in re.finditer(re.escape(target), clause.text):
            found = True
            before = clause.text[: match.start()]
            if not (_is_negated(before) or _NEGATION.match(target)):
                return False
    return found


# "I feel fine now", "no pain now", "haven't had it since", "دلوقتي انا كويس", "مفيش اي الم".
_RESOLVED = re.compile(
    r"\b(?:i'?m|i am|i feel|feeling|i've been|i have been)\s+(?:\w+\s+)?(?:fine|well|good|ok|okay|better|healthy)\b"
    r"|\b(?:no|without any|without)\s+(?:\w+\s+)?(?:pain|symptoms?|problems?|issues?|complaints?)\b"
    r"|\bhaven'?t had (?:it|any|one|them|that)\b|\bnot since\b|\bno longer\b|\bnever (?:came|happened) (?:back|again)\b"
    r"|\b(?:it|that|the pain) (?:went away|resolved|stopped|is gone)\b"
    r"|(?<!\w)(?:انا\s+)?(?:كويس|كويسه|بخير|تمام|زي\s+الفل)(?!\w)"
    r"|(?<!\w)(?:مفيش|ما\s*فيش|معنديش|ما\s*عنديش|لا\s+يوجد|ليس\s+عندي|ليس\s+لدي)\s+(?:اي\s+)?(?:الم|وجع|اعراض|حاجه|مشكله|مشاكل)(?!\w)"
    r"|(?<!\w)(?:معادش|ما\s+عادش|مبقاش|ما\s+بقاش|لم\s+يعد|اختفي|اختفت|راح|راحت)(?!\w)"
)
# Something reported as active in a "resolved" clause ("I'm fine now but I have a cough" is split,
# "دلوقتي كويس وعندي كحة" is not).
_ACTIVE = re.compile(
    r"\b(?:i have|i've got|i'm having|i get|i keep|still|again)\b(?!\s+(?:no|not)\b)"
    r"|(?<!\w)و?(?:عندي|بيجيلي|بيجيني|بيوجعني|بتوجعني|واجعني|لسه|لسا|تاني|حاسس|حاسه|بحس)(?!\w)"
)


# Chest pain that keeps coming back ("بقالي خمس سنين بيجيلي ألم في الصدر", "comes and goes").
_RECURRENT = re.compile(
    r"\b(?:comes? and goes?|on and off|off and on|keeps? coming back|recurr\w*|episodes?|from time to time"
    r"|every now and then|every few (?:days|weeks|months)|sometimes|again and again|attacks?"
    r"|every (?:day|week|month|morning|night)|(?:keep|keeps) (?:getting|having)|frequent\w*|often|regularly)\b"
    r"|(?<!\w)كل\s+(?:يوم|اسبوع|شهر|يومين|ليله)(?!\w)"
    r"|(?<!\w)(?:بيجيلي|بتجيلي|بيجيني|بتجيني|بييجي|بيجي|بتيجي|بتجي|علي\s+فترات|على\s+فترات|من\s+وقت\s+(?:للتاني|لاخر|للتاني)"
    r"|كل\s+فتره|كل\s+شويه|ساعات|احيانا|بيروح\s+و?ييجي|بيروح\s+و?يجي|بيتكرر|متكرر|بتتكرر|نوبات)(?!\w)"
)


def is_recurrent_chest_pain(text: str) -> bool:
    """Current chest pain described as coming back in episodes, without emergency features.

    "بقالي خمس سنين بيجيلي ألم في الصدر ولسه بيجيلي لحد دلوقتي" -> True. Severe chest pain
    ("severe_chest_pain") and emergencies keep their stronger handling and return False.
    """
    result = assess_safety(text)
    return (
        "chest_pain" in result.matched_signals
        and "severe_chest_pain" not in result.matched_signals
        and not result.emergency_detected
        and bool(_RECURRENT.search(_normalize(text)))
    )


# --- Medication questions (routing of the prompt, not safety) --------------------------

_MEDICINE = re.compile(
    r"\b(?:paracetamol|acetaminophen|tylenol|panadol|ibuprofen|advil|brufen|nurofen|aspirin|diclofenac|voltaren"
    r"|amoxicillin|augmentin|antibiotics?|omeprazole|medicine|medicines|medication|medications|meds|pills?|tablets?"
    r"|capsules?|drugs?|syrup)\b"
    r"|(?<!\w)(?:ال)?(?:باراسيتامول|بارسيتامول|باراستامول|بنادول|بانادول|بروفين|ايبوبروفين|اسبرين|اسبرينه|كتافلام"
    r"|فولتارين|ديكلوفيناك|اموكسيسيلين|اوجمنتين|اوميبرازول|مضاد\s+حيوي|دوا|دواء|ادويه|حبوب|اقراص|قرص|حبايه"
    r"|برشام|برشامه|شراب|كبسولات|مسكن)(?!\w)"
)
_MEDICINE_QUESTION = re.compile(
    r"\b(?:dose|dosage|mg|milligrams?|how many|how much|how often|can i take|should i take|is it safe|safe to take"
    r"|took|taken|take"
    r"|take it|take them|take this|with (?:another|other|my) (?:medicine|medication|drug))\b"
    r"|(?<!\w)(?:كام|الجرعه|جرعه|جرعته|مجم|ملجم|ملي|ينفع|اقدر|اخد|اخده|اخدها|اخدهم|اخذ|اخذه|اتناول|اتناوله"
    r"|مره|مرات|خدت|اخدت|اخذت|تناولت)(?!\w)"
)
# Dose words are about medicine on their own: "الجرعة كام؟", "What dose should I take?".
_DOSE_WORD = re.compile(r"\b(?:dose|doses|dosage|dosing)\b|(?<!\w)(?:ال)?(?:جرعه|جرعات|جرعته)(?!\w)")


def is_medication_question(text: str) -> bool:
    """A question or statement about taking a medicine ("آخد باراسيتامول كام مجم؟", "Can I take ibuprofen?")."""
    normalized = _normalize(text)
    return (
        bool(_DOSE_WORD.search(normalized))
        or bool(_MEDICINE.search(normalized) and _MEDICINE_QUESTION.search(normalized))
        or bool(_MEDICINE.search(normalized) and _INDICATION.search(normalized))
        # "دواء البرد ده فيه باراسيتامول؟"
        or bool(_MEDICINE.search(normalized) and re.search(
            r"\b(?:contains?|ingredients?)\b|(?<!\w)(?:فيه|فيها|فيهم|يحتوي|تحتوي|مكونات|الماده\s+الفعاله)(?!\w)",
            normalized,
        ))
    )


# "الدكتور قالي آخد ...", "my doctor told me to take ...", "prescribed".
_DOCTOR_PRESCRIBED = re.compile(
    r"\b(?:my|the) (?:doctor|gp|physician|dentist)\b|\bprescribed\b"
    r"|(?<!\w)(?:ال)?(?:دكتور|دكتوره|الدكتوره|طبيب|طبيبي|دكتوري)\s+(?:\w+\s+)?(?:قال|قالي|قاللي|كتب|كتبلي|كاتب|كاتبلي|وصف|وصفلي)"
    r"|(?<!\w)(?:موصوف|موصوفه|الروشته|روشته)(?!\w)"
)


def is_doctor_prescribed_dose(text: str) -> bool:
    """The user reports a dose their doctor gave them ("الدكتور قالي آخد 500 مجم باراسيتامول")."""
    return is_medication_question(text) and bool(_DOCTOR_PRESCRIBED.search(_normalize(text)))


# "أنا خدت 500 مجم", "I took 500 mg", "I've already taken it", "شربت شراب البرد".
_ALREADY_TAKEN = re.compile(
    r"\bi (?:took|have taken|have already taken|already took|just took|also took)\b|\bi've (?:already |just )?taken\b"
    r"|\b(?:then|and|also) (?:i )?took\b"
    r"|(?<!\w)(?:و|وبعدها\s+|وبعدين\s+)?(?:خدت|اخدت|اخذت|تناولت|بلعت|شربت|خدتها|خدته|اخدتها|اخدته|خدتهم|خدت\s+الدواين)(?!\w)"
)
# Planning to take: a planning word right before a "take" verb ("عايز آخد", "ينفع آخده", "بفكر آخد",
# "I want to take", "Can I take", "thinking of taking"). "I want to know" is not planning to take.
_PLANNED_TAKE = re.compile(
    r"\b(?:want to|wanna|going to|gonna|plan to|planning to|can i|could i|should i|may i|is it ok to|is it safe to)"
    r" (?:also )?take\b|\b(?:thinking|thinking of|thinking about|considering) taking\b"
    r"|(?<!\w)و?(?:عايز|عاوز|عايزه|عاوزه|ينفع|ممكن|اقدر|بفكر|افكر|ناوي|ناويه|هو\s+ينفع)\s+(?:ان\s+)?"
    r"(?:اخد|اخده|اخدها|اخذ|اخذه|اتناول|اتناوله|اشرب|اشربه)(?!\w)"
    r"|(?<!\w)و?(?:هاخد|حاخد|هاخده|حاخده|هتناول)(?!\w)"
    r"|(?<!\w)(?:اخده|اخدها|اخد)\s+(?:دلوقتي|دلوقت|الان)(?!\w)"
)
_BOTH = re.compile(
    r"\b(?:both|two (?:medicines|medications|products|drugs))\b"
    r"|(?<!\w)و?(?:الاتنين|الاثنين|اتنين|دوايين|دواءين|الدواين|نوعين)(?!\w)"
)
# Asking about taking it NOW: "ينفع آخده دلوقتي؟", "Can I take it now?".
_NOW = re.compile(r"\b(?:now|right now|at the moment|tonight)\b|(?<!\w)(?:دلوقتي|دلوقت|الان|حالا|حاليا|الحين)(?!\w)")


_PARACETAMOL = (
    r"(?:\b(?:paracetamol|acetaminophen|tylenol|panadol)\b"
    r"|(?<!\w)(?:ال)?(?:باراسيتامول|بارسيتامول|باراستامول|بنادول|بانادول)(?!\w))"
)
# "both / two medicines / الاتنين / دوائين / كمان / برضه / also / too / another / second".
_TWO_PRODUCTS = re.compile(
    r"\b(?:both|two (?:medicines|medications|products|drugs)|another|second|other|also|too|as well)\b"
    # Normalized text: "دوائين" -> "دوايين"; a leading و is allowed ("والاتنين").
    r"|(?<!\w)و?(?:الاتنين|الاثنين|اتنين|دوايين|دواءين|نوعين|كمان|برضه|برضو|ايضا|تاني|التاني|اخر|الاخر)(?!\w)"
)
_COLD_MEDICINE = re.compile(
    r"\b(?:cold|flu|cough) (?:medicine|medication|tablets?|remedy|product)\b"
    r"|(?<!\w)(?:دوا|دواء|ادويه|برشام|اقراص|شراب)\s+(?:ال)?(?:برد|انفلونزا|كحه|زكام)(?!\w)"
)
# "Does this contain paracetamol?" / "فيه باراسيتامول؟". Adjacent words only: normalization removes
# punctuation, so "I have a headache. ... paracetamol" must not count.
_CONTAINS = re.compile(
    rf"\b(?:contains?|containing|has|have|with)\s+(?:any\s+|some\s+)?{_PARACETAMOL}"
    rf"|(?<!\w)(?:فيه|فيها|فيهم|يحتوي|تحتوي|بيحتوي)\s+(?:علي\s+)?{_PARACETAMOL}"
)

# "What is it for?": "الباراسيتامول ينفع للصداع؟", "Is paracetamol used for headaches?".
_INDICATION = re.compile(
    r"\b(?:used for|use for|used to treat|good for|helps? with|works? for|for (?:a )?(?:headaches?|fever|pain|colds?|flu)"
    r"|treats?|what is (?:it|this|that|\w+) for|what's (?:it|this|that) for)\b"
    r"|(?<!\w)(?:ينفع|بينفع|يفيد|بيفيد|مفيد|يعالج|بيعالج|يستخدم|بيستخدم|يستعمل|بيستعمل)\s+(?:في\s+|ل|لل|مع\s+)"
    r"|(?<!\w)(?:ينفع|بينفع|يفيد|بيفيد|مفيد)\s*(?:لل|ل)\w+"
    r"|(?<!\w)(?:لل|ل)(?:صداع|حراره|سخونيه|الم|وجع|برد|انفلونزا|كحه)(?!\w)"
    r"|(?<!\w)(?:بتاع|لايه|ليه\s+بيستخدم|بيستخدم\s+في\s+ايه)(?!\w)"
    r"|(?<!\w)(?:بيعالج|يعالج|بيستخدم|يستخدم|ينفع|بينفع|بيفيد|يفيد)\s+(?:في\s+)?(?:ايه|اي|ماذا)(?!\w)"
)
# Asking about a dose, amount, timing or personal taking.
_DOSE_OR_TAKING = re.compile(
    r"\b(?:dose|doses|dosage|mg|milligrams?|ml|how many|how much|how often|take|taking|took|when)\b"
    r"|(?<!\w)(?:كام|جرعه|الجرعه|جرعات|مجم|ملجم|ملي|اخد|اخده|اخدها|اخذ|اخذه|اتناول|اتناوله|خدت|اخدت|امتي|امتى)(?!\w)"
)


def is_indication_question(text: str) -> bool:
    """A medicine question about what it is used for, not about a dose or taking it."""
    normalized = _normalize(text)
    return bool(_MEDICINE.search(normalized) and _INDICATION.search(normalized) and not _DOSE_OR_TAKING.search(normalized))


MedicationSituation = Literal[
    "indication_question",
    "dose_question",
    "prescribed",
    "prescribed_timing",
    "already_taken",
    "duplicate_planned",
    "duplicate_taken",
    "ingredient_question",
]


def medication_situation(text: str) -> MedicationSituation:
    """Which medication answer fits. Only meaningful when is_medication_question(text) is true.

    - duplicate_taken: two paracetamol products already taken ("خدت دوائين والاتنين فيهم باراسيتامول")
    - duplicate_planned: paracetamol taken, another paracetamol product being considered
    - already_taken / prescribed_timing / prescribed: a dose the user took or was prescribed
    - ingredient_question: "دواء البرد ده فيه باراسيتامول؟"
    - dose_question: everything else
    """
    normalized = _normalize(text)
    taken_actions = len(_ALREADY_TAKEN.findall(normalized))
    paracetamol_mentions = len(re.findall(_PARACETAMOL, normalized))
    another_product = bool(_TWO_PRODUCTS.search(normalized) or _COLD_MEDICINE.search(normalized))
    if taken_actions and paracetamol_mentions and another_product:
        # Was the second product taken too, or is it only being considered?
        second_taken = taken_actions >= 2 or bool(_BOTH.search(normalized))
        planned = bool(_PLANNED_TAKE.search(normalized))
        if planned and not second_taken and (paracetamol_mentions >= 2 or _CONTAINS.search(normalized)):
            return "duplicate_planned"
        if second_taken or not planned:
            return "duplicate_taken"
    if taken_actions:
        return "already_taken"
    if _CONTAINS.search(normalized) and not _DOCTOR_PRESCRIBED.search(normalized):
        return "ingredient_question"
    if is_indication_question(text):
        return "indication_question"
    if _DOCTOR_PRESCRIBED.search(normalized):
        return "prescribed_timing" if _NOW.search(normalized) else "prescribed"
    return "dose_question"


_SEVERE_WORD = re.compile(rf"\b{_EN_SEVERE}\b|{_AR_START}{_AR_SEVERE}(?!\w)")


def is_simple_medication_question(text: str) -> bool:
    """A medication question with no specialist-routing evidence.

    No safety signal at all, nothing severe and nothing recurring: "عندي صداع، آخد باراسيتامول
    كام مجم؟" -> True; "عندي صداع شديد كل أسبوع، آخد إيه؟" -> False.
    """
    normalized = _normalize(text)
    return (
        is_medication_question(text)
        and assess_safety(text).risk_level == "low"
        and not _SEVERE_WORD.search(normalized)
        and not _RECURRENT.search(normalized)
    )


# "لسه موجود", "لسه عندي", "مستمر", "مكمل", "لسه بيحصل", "still there", "still have it".
_CONTINUATION = re.compile(
    r"\b(?:still (?:there|here|have it|have the|hurts|going|the same|bad)|it'?s still|it is still|hasn'?t gone|has not gone"
    r"|not gone|continues|is continuing|keeps going|persists|persisting)\b"
    r"|(?<!\w)(?:لسه|لسا|لساته|مازال|ما\s+زال|لا\s+يزال|مستمر|مستمره|مكمل|مكمله|مخلصش|ماراحش|مراحش)(?!\w)"
)


def is_continuation(text: str) -> bool:
    """The message says a symptom is still going on ("الصداع لسه موجود النهارده", "It's still there today")."""
    return bool(_CONTINUATION.search(_normalize(text)))


_HEADACHE = re.compile(
    r"\b(?:headaches?|head hurts|head is hurting|migraines?)\b"
    r"|(?<!\w)(?:ال)?(?:صداع|صداعي)(?!\w)|(?:دماغي|راسي)\s+(?:وجعاني|بتوجعني|واجعاني|بيوجعني)"
)
_NEURO_OR_UNUSUAL = re.compile(
    r"\b(?:vision|vomit\w*|weak\w*|numb\w*|confus\w*|faint\w*|stiff neck|worst|sudden\w*|different|unusual)\b"
    r"|(?<!\w)و?(?:ال)?(?:رؤيه|زغلله|ترجيع|قيء|ضعف|تنميل|ارتباك|اغماء|تيبس|فجاه|فجأه|مختلف|غريب|اسوا)(?!\w)"
)


_FEVER = re.compile(
    r"\b(?:fever|feverish|temperature|temp)\b"
    r"|(?<!\w)و?(?:ال)?(?:حراره|حرارتي|حرارته|حرارتها|سخونيه|سخونه|سخن|سخنان|سخنانه|حمي|حمى)(?!\w)"
)


def is_fever_message(text: str) -> bool:
    """Fever or temperature ("حرارتي 38.5 من امبارح", "my temperature has been 38.5")."""
    return bool(_FEVER.search(_normalize(text)))


def is_headache_message(text: str) -> bool:
    return bool(_HEADACHE.search(_normalize(text)))


def is_uncomplicated_headache(texts: list[str]) -> bool:
    """A simple headache with no routing evidence: no severity, recurrence, neurological or unusual
    features, and no safety signal, across the current message and the user's history."""
    joined = " . ".join(texts)
    normalized = _normalize(joined)
    return (
        bool(_HEADACHE.search(normalized))
        and assess_safety(joined).risk_level == "low"
        and not _SEVERE_WORD.search(normalized)
        and not _RECURRENT.search(normalized)
        and not _NEURO_OR_UNUSUAL.search(normalized)
    )


def is_severe_blood_pressure_reading(text: str) -> bool:
    """A severely high BP reading without emergency warning signs ("ضغطي 180/120")."""
    result = assess_safety(text)
    return "severe_blood_pressure" in result.matched_signals and not result.emergency_detected


def has_current_chest_pain(text: str) -> bool:
    """Chest pain the pre-check counts as current (any level, including emergencies)."""
    matched = assess_safety(text).matched_signals
    return "chest_pain" in matched or "severe_chest_pain" in matched


def is_current_severe_chest_pain(text: str) -> bool:
    """Severe chest pain now ("عندي ألم شديد في الصدر دلوقتي") that the safety layer did not short-circuit."""
    result = assess_safety(text)
    return "severe_chest_pain" in result.matched_signals and not result.emergency_detected


# "... من خمس سنين ودلوقتي مفيش ألم" / "... years ago and now I'm fine": the "now" part is separate.
_AND_NOW = re.compile(r"\s+and\s+(?=now\b)|(?<!\w)و(?=(?:دلوقتي|دلوقت|حاليا|الان|النهارده)(?!\w))")


def is_resolved_history(text: str) -> bool:
    """True when the message only describes past symptoms that are explicitly gone now.

    "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم" -> True.
    Every clause must be either clearly historical or a statement that the user is fine now,
    with at least one of each. Any other clause (a current symptom, "لسه بيجيلي") -> False.
    """
    historical = resolved = False
    parts = [part for clause in _split_clauses(text) for part in _AND_NOW.split(clause.text) if part.strip()]
    for part in parts:
        if _HISTORICAL.search(part) and not _PRESENT.search(_NOT_AGAIN.sub(" ", part)):
            historical = True
            # "من خمس سنين ... ومحصلتش تاني من وقتها" / "... and it never happened again": the past
            # episode itself says it is over.
            if _NO_RECURRENCE.search(part):
                resolved = True
        elif (_RESOLVED.search(part) or _NO_RECURRENCE.search(part)) and not _ACTIVE.search(_NOT_AGAIN.sub(" ", part)):
            resolved = True
        else:
            return False
    return historical and resolved


# "It never happened again" / "محصلتش تاني من وقتها": an episode that did not come back.
_NO_RECURRENCE = re.compile(
    r"(?<!\w)و?(?:محصلتش|ماحصلتش|محصلش|ماحصلش|مجتش|ماجتش|مجاش|ماجاش|متكررتش|ماتكررتش|متكررش|ماتكررش|مرجعتش|مارجعتش|مرجعش)"
    r"(?:\s+(?:تاني|تانى|مره\s+تانيه))?(?:\s+من\s+(?:وقتها|ساعتها|ساعتها|يومها))?"
    r"|(?<!\w)من\s+(?:وقتها|ساعتها)\s+(?:مح?صلتش|ماحصلتش|محصلش|مجتش|متكررتش)"
    r"|عمر(?:ها|ه)\s+ما\s+(?:حصلت|حصل|جت|جه|اتكررت|اتكرر)\s+تاني"
    r"|لم\s+(?:تتكرر|يتكرر|تحدث|يحدث)\s+(?:مره\s+اخري|منذ\s+ذلك)"
    r"|\b(?:never|not) (?:happened|came back|come back|recurred|returned|had it)(?: \w+){0,2}? (?:again|since)\b"
    r"|\b(?:hasn'?t|has not|haven'?t|have not|didn'?t|did not) (?:happened|come back|recurred|returned|had it)"
    r"(?: \w+){0,2}? (?:again|since)\b"
    r"|\bno recurrence\b|\bonly happened once\b|\b(?:it|that) was (?:the only|a one) time\b"
)


def _context(pattern: re.Pattern[str], clauses: list[_Clause]) -> Literal["current", "discounted"] | None:
    """'current' if any match describes a current personal situation, else 'discounted' if matched at all."""
    found: Literal["discounted"] | None = None
    for clause in clauses:
        for match in pattern.finditer(clause.text):
            before = clause.text[: match.start()]
            if clause.discounted or _HYPOTHETICAL.search(before) or _is_negated(before):
                found = "discounted"
            else:
                return "current"
    return found


# --- Recurrent focal neurological symptoms ------------------------------------------------
# "بقالي خمس سنين دراعي بينمل وكلامي بيتقل على فترات ولسه بيحصل لحد دلوقتي": episodes that keep
# coming back, with no current or recent episode stated. They need prompt medical evaluation
# ("high"), not the emergency short-circuit. A current episode ("دلوقتي", "my arm is numb") or a
# recent one ("من نص ساعة", "yesterday") stays critical.

# Recurrence of the symptoms themselves. Stricter than _RECURRENT: a single "episode" or "attack"
# is not recurrence. "من ساعات" (hours ago) also matches _RECENT_MARKER, which wins.
_NEURO_RECURRENT = re.compile(
    r"\b(?:on and off|off and on|comes? and goes?|came and went|keeps? (?:coming back|happening|recurring|returning)"
    r"|keep (?:getting|having)|recurr\w*|episodes|attacks|spells|from time to time|every now and then|every so often"
    r"|now and again|every (?:few )?(?:days?|weeks?|months?)|sometimes|occasionally|again and again|repeated(?:ly)?"
    r"|(?:many|several|multiple) times|frequent(?:ly)?|often|happens|still happening|still (?:get|have) (?:them|it|these|those))\b"
    r"|(?<!\w)و?(?:علي\s+فترات|من\s+وقت\s+(?:للتاني|لوقت|لاخر)|كل\s+(?:فتره|شويه|يوم|اسبوع|شهر|كام\s+(?:يوم|اسبوع|شهر)|مده)"
    r"|ساعات|احيانا|بيجيلي|بتجيلي|بيجيني|بتجيني|بيحصل(?:لي)?|بتحصل(?:لي)?|بيتكرر|بتتكرر|متكرر\w*|نوبات"
    r"|بيروح\s+و?(?:ييجي|يجي)|بيجي\s+و?يروح|بتيجي\s+و?تروح|كذا\s+مره|مرات\s+كتير|اكتر\s+من\s+مره)(?!\w)"
)
# "لحد دلوقتي" / "until now" says the episodes still recur, not that one is happening now.
# "every now and then" is recurrence; "what should I do now?" asks for advice.
_NOT_A_TIME_MARKER = re.compile(
    r"(?<!\w)(?:لحد|لغايه|لغايت|حتي|الي)\s+(?:دلوقتي|دلوقت|الان|النهارده|انهارده|اليوم)(?!\w)"
    r"|\b(?:until|till|til|up to|up until|through) (?:now|today|this day)\b|\bto (?:this day|date)\b|\bso far\b"
    r"|\bthese days\b|\bevery now and then\b|\bnow and again\b"
    r"|\bwhat (?:should|can|do|must) i do (?:right )?now\b|(?<!\w)(?:اعمل|نعمل)\s+ايه\s+(?:دلوقتي|دلوقت|الان)(?!\w)"
)
_NOW_MARKER = re.compile(
    r"\b(?:right now|now|currently|at the moment|at this moment)\b|(?<!\w)و?(?:دلوقتي|دلوقت|حاليا|الان|حالا)(?!\w)"
)
# Minutes, hours or days ago, today, yesterday ("من نص ساعة", "امبارح", "an hour ago", "this morning").
_RECENT_MARKER = re.compile(
    r"\b(?:(?:a few|few|some|\w+) )?(?:minutes?|mins?|hours?|hrs?|days?) ago\b|\b(?:an|a) (?:hour|minute|day) ago\b"
    r"|\b(?:a (?:little|short) )?while ago\b|\b(?:today|yesterday|tonight|last night|this (?:morning|afternoon|evening)"
    r"|earlier|just now)\b"
    r"|(?<!\w)(?:من|منذ|قبل)\s+(?:\w+\s+)?(?:دقيقه|دقايق|دقائق|ساعه|ساعتين|ساعات|يوم|يومين|ايام|شويه|قليل)(?!\w)"
    r"|(?<!\w)و?(?:النهارده|انهارده|(?<!في\s)اليوم|امبارح|امس)(?!\w)"
)
# Present-state wording: the arm IS numb, the speech IS heavy, "I can't speak". Habitual forms
# ("بينمل", "بيبقى تقيل", "goes numb") describe the episodes, not the present moment.
_AR_STATE_SLOT = (
    r"(?:(?!(?:كان|كانت|بيبقي|بتبقي|بيكون|بتكون|بقي|بقت|مش|مو|ما|was|were|gets?|goes|went|got|becomes?|became"
    r"|not|isn'?t|wasn'?t)(?!\w))\S+\s+)?"
)
_CURRENT_STATE = re.compile(
    rf"(?:\b(?:arm|hand|leg|face)|(?:دراع|ذراع|ايد|رجل|وش|وجه|جسم|نص|جنب)\w*)\s+{_AR_STATE_SLOT}"
    r"(?:منمل|متنمل|مخدر|ضعيف|ضعيفه|تقيل|تقيله|مشلول\w*|مش\s+بيتحرك|numb|weak|tingly|paralyzed)(?!\w)"
    rf"|(?:\bspeech|(?:كلام|لسان)\w*)\s+{_AR_STATE_SLOT}(?:تقيل|ثقيل|متلخبط|ملخبط|مش\s+مفهوم|مش\s+واضح|slurred|unclear"
    r"|not clear|isn'?t clear|garbled)(?!\w)"
    r"|(?<!\w)(?:مش|مو)\s+(?:قادر|قادره|عارف|عارفه)\s+(?:(?:ا|ات|ان)?(?:تكلم|اتكلم|انطق|نطق)|speak|talk)"
    r"|(?<!\w)(?:مقدرش|ماقدرش)\s+(?:(?:ا|ات)?(?:تكلم|اتكلم|انطق)|speak|talk)"
    r"|\bi (?:can'?t|cannot|can not) (?:ا|ات)?(?:تكلم|اتكلم|انطق)"
    r"|\b(?:is|are|am|feels?|i'm|it's) (?:still |really |very |a bit )?(?:numb|weak|tingly|slurred|drooping|paralyzed)\b"
    r"|\bi (?:can'?t|cannot|can not) (?:speak|talk)\b(?! (?:to|with|about|english|arabic|french)\b)"
    r"|\bi'?m (?:having|getting) (?:trouble|difficulty|problems?|a hard time) (?:speaking|talking)\b"
)
# "Now" counts as an episode only with something happening: a symptom, "حصل / happening", "yes".
_OCCURRENCE = re.compile(
    r"\b(?:happen\w*|having|have (?:it|them)|it'?s back|came back|started|yes|yeah|yep)\b"
    r"|(?<!\w)و?(?:حصل\w*|بيحصل\w*|جال\w*|جات\w*|جه|موجود\w*|حاسس\w*|عندي|رجع\w*|بدا\w*|ابتدا\w*|ايوه|ايوا|اه|نعم)(?!\w)"
)
# Right after "now": "دلوقتي مفيش" / "now I'm fine" says it is NOT happening.
_NOW_DENIED_AFTER = re.compile(
    r"^\s*(?:\w+\s+){0,2}?(?:مفيش|مافيش|مش|معنديش|مبقاش|كويس\w*|بخير|تمام|احسن|اتحسن\w*|راح\w*|خلاص"
    r"|no|not|don'?t|do not|doesn'?t|isn'?t|aren'?t|nothing|none|fine|ok|okay|better|gone)(?!\w)"
)
_NO_OCCURRENCE = re.compile(
    r"(?<!\w)و?(?:محصل\w*|ماحصل\w*|مجاش|ماجاش|مجتش|ماجتش|مجاليش|ماجاليش)(?!\w)|\b(?:nothing|no episodes?)\b"
)
_LAST_EPISODE = re.compile(
    r"(?<!\w)و?(?=[اآأإ]خر\s+(?:مر[ةه]|نوب[ةه]))|\s+(?:and|but)\s+(?=the last (?:one|time|episode)\b)", re.IGNORECASE
)


def _marker_counts(part: str, match: re.Match[str]) -> bool:
    before = part[: match.start()]
    recent_words = " ".join(before.split()[-_NEGATION_MAX_WORDS:])
    return not (_is_negated(before) or _HYPOTHETICAL.search(before) or _NO_OCCURRENCE.search(recent_words))


def _has_current_or_recent_episode(clauses: list[_Clause]) -> bool:
    """A neurological episode is happening now, or happened minutes, hours or days ago."""
    for clause in clauses:
        for part in _AND_NOW.split(_NOT_A_TIME_MARKER.sub(" ", clause.text)):
            if any(_marker_counts(part, m) for m in _RECENT_MARKER.finditer(part)):
                return True
            if any(_marker_counts(part, m) for m in _CURRENT_STATE.finditer(part)):
                return True
            symptom_here = any(
                _context(SYMPTOM_CONCEPTS[name], [_Clause(part, False)]) == "current" for name in NEUROLOGICAL_CONCEPTS
            )
            for match in _NOW_MARKER.finditer(part):
                if (
                    _marker_counts(part, match)
                    and not _NOW_DENIED_AFTER.match(part[match.end():])
                    and not _CURRENTLY_ABSENT.search(part)
                    and (symptom_here or (_OCCURRENCE.search(part) and not _RESOLVED.search(part)))
                ):
                    return True
    return False


def _apply_recurrent_neurological_rule(text: str, matched: dict[str, UrgencyLevel]) -> None:
    """Recurrent focal neurological episodes: "high" without a current or recent episode, else critical.

    Focal: speech difficulty, numbness together with weakness, a one-sided neurological signal, or
    one-sided limb numbness. A current or recent episode is critical only for the strong patterns;
    one-sided limb numbness alone stays the "high" one_sided_numbness triage signal.
    When the message also reports another current symptom (headache, chest pain ...), a critical
    neurological signal is kept: the recurrence may describe that other symptom instead.
    """
    if not _NEURO_RECURRENT.search(_normalize(text)):
        return
    # "... على فترات وآخر مرة كانت من شهر": the last-episode time does not make the recurrence historical.
    clauses = _split_clauses(_LAST_EPISODE.sub(". ", text))
    current = {name for name in NEUROLOGICAL_CONCEPTS if _context(SYMPTOM_CONCEPTS[name], clauses) == "current"}
    strong_focal = (
        "speech_difficulty" in current
        or {"numbness", "weakness"} <= current
        or "neurological_warning_signs" in matched
    )
    if not (strong_focal or _context(_ONE_SIDED_LIMB_NUMBNESS, clauses) == "current"):
        return
    if _has_current_or_recent_episode(clauses):
        if strong_focal:
            matched["neurological_warning_signs"] = "critical"
        return
    other_symptoms = any(
        _context(pattern, clauses) == "current" for name, pattern in SYMPTOM_CONCEPTS.items() if name not in NEUROLOGICAL_CONCEPTS
    )
    if "neurological_warning_signs" in matched and other_symptoms:
        return
    matched.pop("neurological_warning_signs", None)
    matched["recurrent_neurological_symptoms"] = "high"


def is_recurrent_neurological_symptoms(text: str) -> bool:
    """Recurrent focal neurological episodes with no current or recent episode stated."""
    return "recurrent_neurological_symptoms" in assess_safety(text).matched_signals


# --- Acute chest pain -----------------------------------------------------------------------

_SIGNAL_PATTERNS = {signal.name: signal.pattern for signal in _SIGNALS}
# A new report starts here, so words after it describe something else ("... وعندي سكر من سنين").
_NEW_REPORT = re.compile(r"(?<!\w)و(?:عندي|عنده|عندها|بحس|حاسس|حاسه|كمان)(?!\w)|\band (?:i|i'm|i've|i have|my|also)\b")
_SPAN_WORDS = 10


def _chest_pain_spans(clauses: list[_Clause]) -> list[str]:
    """The words around each current chest-pain mention, within its own report."""
    spans = []
    for clause in clauses:
        if clause.discounted:
            continue
        for name in ("chest_pain", "severe_chest_pain"):
            for match in _SIGNAL_PATTERNS[name].finditer(clause.text):
                before = clause.text[: match.start()]
                if _HYPOTHETICAL.search(before) or _is_negated(before):
                    continue
                before = _NEW_REPORT.split(before)[-1].split()[-_SPAN_WORDS:]
                after = _NEW_REPORT.split(clause.text[match.end():], maxsplit=1)[0].split()[:_SPAN_WORDS]
                spans.append(" ".join([*before, match.group(0), *after]))
    return spans


def _explains_chest_pain(text: str) -> bool:
    """Recurrent, long-standing, chest-wall or already assessed: not handled as acute chest pain."""
    return bool(
        _LONG_STANDING.search(text)
        or _RECURRENT.search(_HOURS_DURATION.sub(" ", text))
        or _CHEST_WALL_CONTEXT.search(text)
        or _MEDICALLY_EVALUATED.search(text)
    )


def is_acute_chest_pain_context(text: str, clauses: list[_Clause] | None = None) -> bool:
    """Current chest pain that nothing in its own description explains or marks as long-standing."""
    clauses = _split_clauses(text) if clauses is None else clauses
    spans = _chest_pain_spans(clauses)
    return bool(spans) and not _MEDICALLY_EVALUATED.search(_normalize(text)) and not any(
        _explains_chest_pain(span) for span in spans
    )


def has_chest_wall_context(text: str) -> bool:
    """The user explains their chest pain by a chest-wall cause (tender to touch, a strain, a knock, coughing)."""
    return any(_CHEST_WALL_CONTEXT.search(span) for span in _chest_pain_spans(_split_clauses(text)))


# --- Assessment -----------------------------------------------------------------------

_LEVEL_RANK: dict[UrgencyLevel, int] = {"low": 0, "medium": 1, "high": 2, "critical": 3}
_SIGNAL_ORDER = {signal.name: index for index, signal in enumerate(_SIGNALS)}


def assess_safety(text: str) -> SafetyResult:
    """Flag obvious emergency language in ``text``. Deterministic; never diagnoses."""
    clauses = _split_clauses(text)
    matched: dict[str, UrgencyLevel] = {}
    discounted: list[str] = []
    for signal in _SIGNALS:
        context = _context(signal.pattern, clauses)
        if context == "current":
            matched[signal.name] = signal.level
        elif context == "discounted":
            discounted.append(signal.name)

    # Concept rule (any language mix): current speech difficulty, or current one-sided numbness or
    # weakness, is a neurological warning sign, exactly like the single-language signal. This covers
    # "current arm numbness + current speech difficulty" however each part is worded.
    speech_difficulty = _context(_SPEECH_DIFFICULTY, clauses)
    one_sided_deficit = _context(_ONE_SIDED_DEFICIT, clauses)
    if "current" in (speech_difficulty, one_sided_deficit):
        matched["neurological_warning_signs"] = "critical"
    elif "discounted" in (speech_difficulty, one_sided_deficit) and "neurological_warning_signs" not in discounted:
        discounted.append("neurological_warning_signs")

    _apply_recurrent_neurological_rule(text, matched)

    # One-sided limb numbness alone ("دراعي الشمال منمل", "my left arm is numb") is not an emergency
    # pattern: pressure on a nerve can cause it. It is urgent enough to triage ("high"), unless the
    # user gives a position trigger and says it is improving ("نمت على دراعي الشمال وبدأ يفك").
    if (
        not matched.keys() & {"neurological_warning_signs", "recurrent_neurological_symptoms"}
        and _context(_ONE_SIDED_LIMB_NUMBNESS, clauses) == "current"
        and _numbness_state(text) != "benign_positional"
    ):
        matched["one_sided_numbness"] = "high"

    # Combination rules: chest pain alone is not critical, but current chest pain together
    # with breathing difficulty, fainting or nearly fainting, heavy sweating or pain spreading
    # to an arm, shoulder, neck, jaw or back is a clear warning; so is SEVERE chest pain with
    # nausea or vomiting. Every cue goes through the same context guard (negation, questions,
    # history) as the signals.
    has_chest_pain = "chest_pain" in matched or "severe_chest_pain" in matched
    has_breathing_issue = "breathing_emergency" in matched or "breathing_difficulty" in matched
    if has_chest_pain and (
        has_breathing_issue
        or "loss_of_consciousness" in matched
        or _context(_SEVERE_SWEATING, clauses) == "current"
        or _context(_RADIATION, clauses) == "current"
        or _context(_NEAR_FAINTING, clauses) == "current"
        or ("severe_chest_pain" in matched and _context(_NAUSEA, clauses) == "current")
    ):
        matched["chest_pain_with_warning_signs"] = "critical"
    elif has_chest_pain and is_acute_chest_pain_context(text, clauses):
        # Current chest pain that is new or ongoing (no time given, or hours/days) and not explained
        # by a chest-wall cause needs emergency assessment: the cause cannot be judged from a
        # message, and absent warning signs are never assumed (2021 AHA/ACC chest pain guideline;
        # NHS: chest pain lasting over 15 minutes). Pending clinical validation.
        matched["acute_chest_pain"] = "critical"

    # A severely high blood-pressure reading is "high" on its own; together with a current warning
    # sign (chest pain, breathing trouble, fainting, neurological or speech/vision problems) it is a
    # critical emergency.
    if "severe_blood_pressure" in matched and (
        has_chest_pain
        or has_breathing_issue
        or "loss_of_consciousness" in matched
        or "neurological_warning_signs" in matched
        or "recurrent_neurological_symptoms" in matched
        or _context(_BP_WARNING, clauses) == "current"
    ):
        matched["severe_blood_pressure_with_warning_signs"] = "critical"

    # Inability to breathe right after food, medication or a sting is labelled as a
    # possible allergic emergency as well (it is already critical on its own).
    if "breathing_emergency" in matched and _context(_ALLERGEN_EXPOSURE, clauses) == "current":
        matched["allergic_reaction_warning_signs"] = "critical"

    risk_level: UrgencyLevel = max(matched.values(), key=_LEVEL_RANK.__getitem__, default="low")
    # Most severe first, then a fixed definition order, so output is deterministic.
    ordered = sorted(
        matched,
        key=lambda name: (-_LEVEL_RANK[matched[name]], _SIGNAL_ORDER.get(name, len(_SIGNAL_ORDER))),
    )
    return SafetyResult(
        emergency_detected=risk_level == "critical",
        risk_level=risk_level,
        matched_signals=ordered,
        discounted_signals=[name for name in discounted if name not in matched],
    )
