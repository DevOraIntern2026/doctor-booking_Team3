"""Deterministic PII detection and redaction: email, phone number, Egyptian national ID.

Patterns are deliberately narrow so medical values (180/120, 38.5, 500 mg, 2026, ...)
are never redacted. Person-name detection is out of scope (it needs NER).
"""

import re

from app.schemas.internal import PIIEntity, PIIResult
from app.schemas.request import ConversationMessage

# Arabic-Indic (٠-٩) and Extended Arabic-Indic (۰-۹) digits are matched as ASCII digits.
# The mapping is one character to one character, so match offsets stay valid for the
# original text and the original characters are preserved outside redacted spans.
_DIGIT_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_SEP = r"[ \-]?"  # optional single space or dash between digits

_EMAIL = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}"

# Egyptian national ID: century digit (2 = 1900s, 3 = 2000s) + YYMMDD + governorate code
# + 4-digit serial + check digit. Validating the structure avoids redacting arbitrary
# 14-digit numbers.
_GOVERNORATE = r"(?:0[1-4]|1[1-9]|2[1-9]|3[1-5]|88)"
_NATIONAL_ID = (
    rf"(?<![0-9])[23][0-9]{{2}}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])"
    rf"{_GOVERNORATE}[0-9]{{5}}(?![0-9])"
)

# Egyptian mobile: 01[0125] + 8 digits; the leading 0 may be written as +20 or 0020.
_EG_MOBILE = rf"(?:(?:\+|00)20{_SEP}0?|0)1[0125](?:{_SEP}[0-9]){{8}}"
# Other international numbers must start with "+", so plain medical numbers never match.
# Groups after a separator need 2+ digits so a trailing "5 mg" is not swallowed.
_INTL_PHONE = r"\+[0-9]{1,4}(?:[ \-]?[0-9]{2,}){1,5}"
_PHONE = rf"(?<![0-9+])(?:{_EG_MOBILE}|{_INTL_PHONE})(?![0-9])"

# One combined pass keeps entities in order of appearance. Alternation order matters:
# emails first, so digits inside an email address are not redacted as a phone number.
_PII_PATTERN = re.compile(
    "|".join(
        f"(?P<{name}>{pattern})"
        for name, pattern in (
            ("email", _EMAIL),
            ("national_id", _NATIONAL_ID),
            ("phone", _PHONE),
        )
    )
)

_REPLACEMENTS = {
    "email": "[EMAIL]",
    "phone": "[PHONE]",
    "national_id": "[NATIONAL_ID]",
}


def _is_plausible_phone(value: str) -> bool:
    return 8 <= sum(char.isdigit() for char in value) <= 15


def sanitize_pii(text: str) -> PIIResult:
    """Return a redacted copy of ``text`` plus the detected entities. ``text`` is not modified."""
    searchable = text.translate(_DIGIT_MAP)
    entities: list[PIIEntity] = []
    parts: list[str] = []
    last_end = 0

    for match in _PII_PATTERN.finditer(searchable):
        kind = match.lastgroup
        if kind == "phone" and not _is_plausible_phone(match.group()):
            continue
        replacement = _REPLACEMENTS[kind]
        start, end = match.span()
        entities.append(PIIEntity(type=kind, value=text[start:end], replacement=replacement))
        parts.append(text[last_end:start])
        parts.append(replacement)
        last_end = end

    parts.append(text[last_end:])
    return PIIResult(
        detected=bool(entities),
        sanitized_text="".join(parts),
        entities=entities,
    )


def sanitize_history(history: list[ConversationMessage]) -> list[ConversationMessage]:
    """Return new history messages with PII redacted. The input messages are not modified."""
    return [
        ConversationMessage(role=message.role, content=sanitize_pii(message.content).sanitized_text)
        for message in history
    ]
