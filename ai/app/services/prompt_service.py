"""Builds the chat messages sent to the model.

Only sanitized text enters the model: the system prompt, the PII-sanitized history and the
PII-sanitized current message. The original message, detected PII values and the user's
location (coordinates, city, area) are never included.
"""

import re
from typing import Literal

from app.config import settings
from app.prompts.medical_system_prompt import (
    MEDICAL_SYSTEM_PROMPT,
    blood_pressure_instruction,
    continuation_instruction,
    denied_symptoms_instruction,
    stated_facts_instruction,
    fever_instruction,
    lost_function_instruction,
    medication_instruction,
    numbness_triage_instruction,
    recurrent_chest_pain_instruction,
    recurrent_neurological_instruction,
    resolved_history_instruction,
    severe_chest_pain_instruction,
    unanswered_triage_questions,
)
from app.schemas.internal import PreprocessedRequest
from app.services.safety_service import (
    denied_concepts,
    is_continuation,
    is_current_severe_chest_pain,
    is_fever_message,
    is_medication_question,
    medication_situation,
    numbness_triage,
    triage_facts,
    is_recurrent_chest_pain,
    reports_lost_function,
    is_resolved_history,
    is_resolved_neurological_history,
    is_severe_blood_pressure_reading,
    stated_facts,
)

_ARABIC_CHARS = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿ]")
# Latin words, ignoring PII placeholders such as [PHONE] or [NATIONAL_ID].
_LATIN_WORD = re.compile(r"(?<![\[\w])[A-Za-z]{2,}(?![\]\w])")
_LANGUAGE_NAMES = {"ar": "Arabic", "en": "English"}


def detect_language(text: str) -> Literal["ar", "en", "mixed"]:
    """Script-based detection: Arabic letters plus English words is "mixed"."""
    has_arabic = bool(_ARABIC_CHARS.search(text))
    has_latin = bool(_LATIN_WORD.search(text))
    if has_arabic and has_latin:
        return "mixed"
    return "ar" if has_arabic else "en"


def response_language_for(text: str) -> Literal["ar", "en"]:
    """Arabic when the message contains Arabic letters (including mixed Arabic-English), else English.

    Script detection is deterministic and reliable; small models sometimes detect English
    correctly and still answer in Arabic, so the response language is set here explicitly.
    """
    return "ar" if _ARABIC_CHARS.search(text) else "en"


def build_model_messages(preprocessed: PreprocessedRequest) -> list[dict[str, str]]:
    limit = settings.MAX_HISTORY_MESSAGES
    recent_history = preprocessed.history[-limit:] if limit > 0 else []
    user_texts = [preprocessed.sanitized_message] + [m.content for m in recent_history if m.role == "user"]
    language = response_language_for(preprocessed.sanitized_message)
    turn_instruction = (
        f"\n\n# This message\nWrite every user-facing text field in {_LANGUAGE_NAMES[language]} and set "
        f'language.response_language to "{language}", unless the user explicitly asks for another language.'
    )
    triage = numbness_triage(user_texts)
    if "recurrent_neurological_symptoms" in preprocessed.safety.matched_signals:
        state_known = bool(stated_facts(user_texts) & {"currently_absent", "currently_present"})
        turn_instruction += recurrent_neurological_instruction(language, state_known)
    elif triage:
        questions = unanswered_triage_questions(language, triage, triage_facts(user_texts))
        turn_instruction += numbness_triage_instruction(language, triage, questions)
    elif is_medication_question(preprocessed.sanitized_message):
        turn_instruction += medication_instruction(language, medication_situation(preprocessed.sanitized_message))
    elif is_resolved_history(preprocessed.sanitized_message):
        neurological = is_resolved_neurological_history(preprocessed.sanitized_message)
        turn_instruction += resolved_history_instruction(language, neurological)
    elif is_recurrent_chest_pain(preprocessed.sanitized_message):
        state_known = bool(stated_facts(user_texts) & {"currently_absent", "currently_present"})
        turn_instruction += recurrent_chest_pain_instruction(language, state_known)
    elif is_current_severe_chest_pain(preprocessed.sanitized_message):
        turn_instruction += severe_chest_pain_instruction(language)
    elif is_severe_blood_pressure_reading(preprocessed.sanitized_message):
        turn_instruction += blood_pressure_instruction(language)
    elif is_fever_message(preprocessed.sanitized_message):
        turn_instruction += fever_instruction(language)
    if reports_lost_function(preprocessed.sanitized_message):
        turn_instruction += lost_function_instruction(language)
    if any(m.role == "user" for m in recent_history) and is_continuation(preprocessed.sanitized_message):
        turn_instruction += continuation_instruction(language)
    denied = denied_concepts(preprocessed.sanitized_message)
    if denied:
        turn_instruction += denied_symptoms_instruction(denied)
    facts = stated_facts(user_texts)
    if facts:
        turn_instruction += stated_facts_instruction(facts)
    return [
        {"role": "system", "content": MEDICAL_SYSTEM_PROMPT + turn_instruction},
        *({"role": message.role, "content": message.content} for message in recent_history),
        {"role": "user", "content": preprocessed.sanitized_message},
    ]
