"""Maps this service's canonical specialty ids onto the backend's specialty catalogue.

The AI chooses from a fixed list of canonical ids (``SpecialtyID`` in
``app/schemas/model_output.py``), while the Doctors API filters on MongoDB
ObjectIds. The bridge is the specialty *name*: the catalogue
(``GET /api/patient/patientviewspec``) returns ``{_id, name, icon}`` per active
specialty, and this module matches that name against an explicit alias table.

Two rules make this safe:

* **Never invent an ObjectId.** An id is only ever taken from the live catalogue.
* **Never guess a near match.** Matching is exact against the alias table after
  light normalization (case, whitespace, Arabic diacritics and letter variants).
  An unrecognized specialty resolves to ``None``, which the caller turns into an
  empty doctor list -- not an arbitrary nearby specialty.

Arabic aliases are included because the catalogue may store names in Arabic. The
table is intentionally conservative: add aliases as real catalogue values are
confirmed, rather than loosening the matching.
"""

import re
from typing import Iterable

# Canonical id -> accepted catalogue names. English and Arabic spellings only;
# no abbreviations that could collide across specialties.
SPECIALTY_ALIASES: dict[str, tuple[str, ...]] = {
    "general_practice": (
        "general practice",
        "general practitioner",
        "family medicine",
        "طب عام",
        "طب الاسرة",
        "ممارس عام",
    ),
    "internal_medicine": (
        "internal medicine",
        "باطنة",
        "باطنه",
        "طب باطني",
        "امراض باطنة",
    ),
    "cardiology": (
        "cardiology",
        "cardiologist",
        "قلب",
        "امراض القلب",
        "قلب واوعية دموية",
        "القلب والاوعية الدموية",
    ),
    "dermatology": (
        "dermatology",
        "dermatologist",
        "جلدية",
        "جلديه",
        "امراض جلدية",
        "جلدية وتناسلية",
    ),
    "pediatrics": (
        "pediatrics",
        "paediatrics",
        "pediatrician",
        "اطفال",
        "طب الاطفال",
    ),
    "orthopedics": (
        "orthopedics",
        "orthopaedics",
        "orthopedic surgery",
        "عظام",
        "جراحة العظام",
        "طب العظام",
    ),
    "neurology": (
        "neurology",
        "neurologist",
        "مخ واعصاب",
        "اعصاب",
        "طب الاعصاب",
        "امراض المخ والاعصاب",
    ),
    "psychiatry": (
        "psychiatry",
        "psychiatrist",
        "mental health",
        "نفسية",
        "طب نفسي",
        "الطب النفسي",
        "امراض نفسية",
    ),
    "gastroenterology": (
        "gastroenterology",
        "جهاز هضمي",
        "الجهاز الهضمي",
        "امراض الجهاز الهضمي",
        "كبد وجهاز هضمي",
    ),
    "ophthalmology": (
        "ophthalmology",
        "ophthalmologist",
        "eye",
        "عيون",
        "طب العيون",
        "رمد",
    ),
    "ent": (
        "ent",
        "otolaryngology",
        "ear nose and throat",
        "ear, nose and throat",
        "انف واذن وحنجرة",
        "انف وأذن وحنجرة",
        "الانف والاذن والحنجرة",
    ),
    "urology": (
        "urology",
        "urologist",
        "مسالك بولية",
        "المسالك البولية",
        "كلى ومسالك",
    ),
    "gynecology": (
        "gynecology",
        "gynaecology",
        "obstetrics and gynecology",
        "obstetrics & gynecology",
        "نساء وتوليد",
        "نسا وتوليد",
        "امراض النساء والتوليد",
    ),
    "dentistry": (
        "dentistry",
        "dental",
        "dentist",
        "اسنان",
        "طب الاسنان",
    ),
    "pulmonology": (
        "pulmonology",
        "chest",
        "respiratory medicine",
        "صدر",
        "صدرية",
        "امراض الصدر",
        "الصدر والجهاز التنفسي",
    ),
    "endocrinology": (
        "endocrinology",
        "diabetes and endocrinology",
        "غدد صماء",
        "الغدد الصماء",
        "سكر وغدد صماء",
    ),
    "general_surgery": (
        "general surgery",
        "جراحة عامة",
        "الجراحة العامة",
    ),
}

_ARABIC_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_ARABIC_LETTERS = str.maketrans(
    {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}
)
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")


def normalize_specialty_name(name: str) -> str:
    """Matching form of a specialty name. Light normalization only, never fuzzy."""
    text = name.casefold().strip()
    text = _ARABIC_DIACRITICS.sub("", text)
    text = text.translate(_ARABIC_LETTERS)
    text = _NON_WORD.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    # A leading Arabic definite article is purely grammatical.
    if text.startswith("ال") and len(text) > 3:
        text = text[2:]
    return text


# Built once: normalized alias -> canonical id.
_ALIAS_INDEX: dict[str, str] = {}
for _canonical, _names in SPECIALTY_ALIASES.items():
    for _name in _names:
        _ALIAS_INDEX[normalize_specialty_name(_name)] = _canonical
    # The canonical id itself, in case the catalogue happens to use it.
    _ALIAS_INDEX.setdefault(normalize_specialty_name(_canonical.replace("_", " ")), _canonical)


def canonical_id_for_name(name: str) -> str | None:
    """Canonical id for a backend specialty name, or None when unrecognized."""
    if not name:
        return None
    return _ALIAS_INDEX.get(normalize_specialty_name(name))


def resolve_specialty_id(
    canonical_id: str, catalogue: Iterable[tuple[str, str]]
) -> str | None:
    """Find the backend ObjectId for ``canonical_id``.

    ``catalogue`` yields ``(backend_id, backend_name)`` pairs from
    ``GET /api/patient/patientviewspec``. Returns ``None`` when no catalogue entry
    maps to this canonical id, so the caller recommends no doctors rather than
    filtering on a guessed id.
    """
    for backend_id, backend_name in catalogue:
        if not backend_id:
            continue
        if canonical_id_for_name(backend_name) == canonical_id:
            return backend_id
    return None
