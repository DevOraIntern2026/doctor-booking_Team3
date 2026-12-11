"""Deterministic checks applied to every model output before it reaches the user.

0. Repetition: exact repeated sentences, and a final sentence cut off at a field's length limit
   (the model looped until it hit the maximum), are removed.
1. Medication safety: the model must never state a dose. Small models do not follow that
   instruction reliably, so any sentence or list item containing a dose amount or dosing
   interval that the user did not write themselves is removed. The user's own amount may be
   repeated, but not as a general recommendation ("the recommended adult dose is 500 mg per
   time"). If the summary or explanation would become empty, the output is rejected instead.
   In a medication question, sentences authorising the medicine or a dose for this person
   ("نعم، يمكنك تناوله الآن", "This is the correct dose for your condition") are removed; neutral
   attribution ("ذكرت أن طبيبك وصف لك 500 مجم") is kept.
   Two paracetamol products (taken or planned): approvals and "harmless" claims are removed,
   warnings are kept. Sentences presenting paracetamol as a treatment for vomiting are removed.
   Response language: list items, follow-up questions and when_to_seek_care written in the
   wrong script for response_language (Arabic text in an English answer, or the reverse) are
   removed.
   Internal references: sentences and items naming a response field ("red_flags", "the red
   flags field") or a malformed quoted placeholder ("ما ورد في 'الذين'") are removed.
2. Supplement advice: advice items recommending supplements, probiotics, vitamins or herbal
   products are removed, unless the user asked about a medicine or mentioned a supplement.
3. Diagnoses in red flags: a trailing "which may indicate ..." / "فهذا قد يشير إلى ..." clause
   is cut from each red flag, so only the warning sign remains. A red flag about weight loss
   without any urgent sign is dropped when when_to_seek_care already covers weight loss (it is a
   reason for an appointment, not an emergency by itself).
   Chest pain (current, per the safety pre-check): advice about water, sleep, weather or
   relaxation is removed, and red flags about blood pressure, face colour, balance or heartbeat
   that name no clear warning sign are removed.
   Vomiting: when the user reports vomiting, sentences and items suggesting a wait of weeks or
   months are removed, and so are follow-up questions that only ask whether the user vomits;
   duplicated wording such as "ترجيع مصحوب بقيء" is removed in every answer.
4. Canonical symptom ids: equivalent ids map to one id in every language
   ("high_blood_pressure" / "hypertension" -> "high_blood_pressure_reading"); duplicates dropped.
   original_text integrity: Symptom.original_text must be the user's own wording. It is
   replaced by the exact matching substring of the user's (sanitized) messages, or set to None
   when the model's text cannot be found there. A symptom whose wording appears in the current
   message only in negated form ("معنديش سخونية بس عندي كحة" -> fever) is removed.
5. Plain doctor search (intent doctor_search, zero symptoms, no reason or problem wording in
   the user's messages, history included): advice, red flags,
   when_to_seek_care, follow-up questions and duration are cleared, urgency is low and
   emergency is false, because there is no reported problem to advise on.
6. Uninformative specialty search ("What type of doctor should I see?": intent
   specialty_search, no symptoms, no specialty, no problem wording): the same fields are
   cleared, except the follow-up questions that ask for the problem.
   Negated symptom only ("معنديش ضيق في التنفس", "I don't have a fever." with nothing else
   reported, and no problem earlier in the history): symptoms, advice, red flags,
   when_to_seek_care and duration are cleared, urgency is low, emergency false, no specialty.
   Resolved history ("من خمس سنين كان بيجيلي ألم في الصدر بس دلوقتي أنا كويس", every clause
   historical or "fine now"): emergency false, urgency low, no specialty, no advice; the
   historical symptoms stay in medical.symptoms.
   Recurrent focal neurological episodes (safety signal recurrent_neurological_symptoms, no current
   or recent episode): emergency false, urgency high, neurology; diagnoses, lifestyle filler, "wait
   and see" and "continuous for years" wording removed; fixed three-level when_to_seek_care and the
   "present now?" / "last episode?" questions added when missing.
   Greeting (intent greeting, no symptom, no problem wording): no symptoms, advice, red flags,
   when_to_seek_care or follow-up questions, urgency low, emergency false, no specialty.
   Simple medication question (no safety signal, nothing severe or recurring): intent
   medication_question, no specialty, symptoms without the user's wording dropped.
   Indication question ("الباراسيتامول ينفع للصداع؟"): no age / adult-or-child / other-medicine
   questions and no "the dose depends on ..." sentences.
   Red flags in question form are removed; follow-up questions repeating a red flag are removed.
   An uncomplicated headache (current message + history) is not routed to neurology, and a
   fixed "more than N hours/days" clause the user did not give is cut from headache answers.
7. Specialty consistency (after all routing decisions): "راجع طبيب الأعصاب فورًا" / "see a
   neurologist immediately" becomes urgent-care wording, and any named specialist that is not
   the specialty actually shown loses its qualifier ("طبيب الأعصاب" -> "طبيب").
8. language.detected is set from the message script (exact, unlike small-model detection,
   which labelled "عندي severe headache" as "ar"). response_language is left as generated.

These guards only remove or verify text; they never add medical content, except fixed safety text
(neurological when_to_seek_care, the recurrent-neurological evaluation advice and timing questions,
the numbness-triage when_to_seek_care and triage questions, and neutral fallback sentences when every
model sentence of a field was removed).
"""

import re
from collections.abc import Callable

from app.prompts.medical_system_prompt import unanswered_triage_questions
from app.schemas.internal import PreprocessedRequest, SafetyResult
from app.schemas.model_output import AIModelOutput, DoctorRecommendation
from app.services.model_service import ModelServiceError
from app.services.prompt_service import detect_language
from app.services.safety_service import (
    affirmed_concepts,
    assess_safety,
    has_chest_wall_context,
    has_current_chest_pain,
    is_fever_message,
    is_headache_message,
    is_denial_only,
    is_denied_span,
    is_medication_question,
    is_negated_mention,
    numbness_triage,
    reports_lost_function,
    states_no_other_symptoms,
    triage_facts,
    is_resolved_history,
    is_resolved_neurological_history,
    is_severe_blood_pressure_reading,
    is_simple_medication_question,
    is_uncomplicated_headache,
    STATED_ATTRIBUTES,
    SYMPTOM_CONCEPTS,
    denied_concepts,
    medication_situation,
    stated_facts,
)

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_NUMBER = r"\d+(?:[.,]\d+)?(?:\s*(?:-|–|to|or|الى|إلى|او|أو)\s*\d+(?:[.,]\d+)?)?"
_UNITS = (
    r"mg|milligrams?|mcg|µg|micrograms?|grams?|g|ml|milliliters?|millilitres?|cc|iu|units?"
    r"|tablets?|tabs?|pills?|capsules?|caps|drops?|puffs?|teaspoons?|tsp|tablespoons?|tbsp|sachets?"
    r"|ملليجرام|مليجرام|ميليجرام|ملجم|مجم|ملغ|مغ|جرام|جم|غرام|ملعقة|ملعقه|ملاعق|مل|سم|وحدة|وحده|وحدات"
    r"|أقراص|اقراص|قرص|حبات|حباية|حبة|حبه|كبسولات|كبسولة|كبسوله|نقط|نقطة|نقطه|بخات|بخة|بخه|أكياس|اكياس|كيس"
)
# Lab values such as "250 mg/dL" are not doses.
_DOSE = re.compile(rf"(?<![\w.]){_NUMBER}\s*(?:{_UNITS})(?!\w)(?!\s*/\s*d?l\b)", re.IGNORECASE)
_INTERVAL = re.compile(
    r"\bevery\s+\d+(?:\s*(?:-|–|to)\s*\d+)?\s*(?:hours?|hrs?)\b|\b\d+\s*times\s+(?:a|per|each)\s+day\b"
    r"|كل\s+\d+(?:\s*(?:-|–|الى|إلى)\s*\d+)?\s*(?:ساعات|ساعة|ساعه)|\d+\s*مرات\s+(?:في|ف)\s*اليوم",
    re.IGNORECASE,
)
_SENTENCE_BREAK = re.compile(r"(?<=[.!?؟])\s+|\n+")


def _dose_mentions(text: str) -> list[str]:
    text = text.translate(_DIGITS)
    found = [m.group() for pattern in (_DOSE, _INTERVAL) for m in pattern.finditer(text)]
    return [re.sub(r"\s+", "", mention).casefold() for mention in found]


# Wording that turns a dose into a general recommendation: "the recommended adult dose is the
# user's 500 mg per time" is dosing advice even though the number came from the user.
_DOSE_GENERALIZATION = re.compile(
    # "safe" / "normal" are left out: "2000 mg is not safe" is a warning, not a recommendation.
    r"\b(?:recommended|usual|standard|typical|maximum|max)\b|\bfor (?:an )?adults?\b"
    r"|\bfor (?:a )?child(?:ren)?\b|\bper (?:dose|time|day)\b|\beach time\b|\bevery time\b"
    r"|(?:الموصى|الموصي|المعتاد|المعتاده|المعتادة|القياسي|القياسيه"
    r"|لشخص\s+بالغ|للبالغين|للكبار|للأطفال|للاطفال|لكل\s+مر[ةه]|كل\s+مر[ةه]|الحد\s+الأقصى|الحد\s+الاقصى|أقصى|اقصى)",
    re.IGNORECASE,
)


def _has_invented_dose(text: str, user_mentions: set[str]) -> bool:
    mentions = _dose_mentions(text)
    if any(mention not in user_mentions for mention in mentions):
        return True
    # The user's own amount is fine to repeat, but not as a general dosing recommendation.
    return bool(mentions) and bool(_DOSE_GENERALIZATION.search(text))


def _without_dose_sentences(text: str, user_mentions: set[str]) -> str:
    sentences = _SENTENCE_BREAK.split(text)
    return " ".join(s for s in sentences if not _has_invented_dose(s, user_mentions)).strip()


def remove_invented_doses(output: AIModelOutput, user_message: str) -> AIModelOutput:
    user_mentions = set(_dose_mentions(user_message))
    content = output.content

    summary = _without_dose_sentences(content.summary, user_mentions)
    explanation = _without_dose_sentences(content.explanation, user_mentions)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")

    def keep(items: list[str]) -> list[str]:
        return [item for item in items if not _has_invented_dose(item, user_mentions)]

    reason = output.recommendation.specialty_reason
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": keep(content.advice),
                    "red_flags": keep(content.red_flags),
                    "when_to_seek_care": _without_dose_sentences(content.when_to_seek_care or "", user_mentions)
                    or None,
                }
            ),
            "follow_up": output.follow_up.model_copy(update={"questions": keep(output.follow_up.questions)}),
            "recommendation": output.recommendation.model_copy(
                update={"specialty_reason": _without_dose_sentences(reason or "", user_mentions) or None}
            ),
        }
    )


# --- repetition / truncation --------------------------------------------------------------

_SENTENCE_END = re.compile(r"[.!?؟。]\s*$")
_TEXT_LIMITS = {"summary": 600, "explanation": 2000, "when_to_seek_care": 600}
_REASON_LIMIT = 400


def _without_repetition(text: str, limit: int) -> str:
    """Drop repeated sentences, and a last sentence cut off at the field's length limit."""
    sentences = [s for s in _SENTENCE_BREAK.split(text) if s.strip()]
    if sentences and len(text) >= limit - 5 and not _SENTENCE_END.search(sentences[-1]):
        sentences = sentences[:-1]  # the model hit the maximum length mid-sentence
    seen: set[str] = set()
    kept = []
    for sentence in sentences:
        key = re.sub(r"\W+", "", sentence).casefold()
        if key and key not in seen:
            seen.add(key)
            kept.append(sentence)
    return " ".join(kept).strip()


def remove_repetition(output: AIModelOutput) -> AIModelOutput:
    """A small model can loop ("... فاطلب المساعدة فورًا. ... فاطلب المساعدة فورًا. ... العي") until a
    field reaches its maximum length. Exact repeated sentences and a final sentence cut off at the
    limit are removed; nothing is reworded. If the summary or explanation would become empty, the
    output is rejected.
    """
    content = output.content
    summary = _without_repetition(content.summary, _TEXT_LIMITS["summary"])
    explanation = _without_repetition(content.explanation, _TEXT_LIMITS["explanation"])
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    when = content.when_to_seek_care
    reason = output.recommendation.specialty_reason
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "when_to_seek_care": _without_repetition(when, _TEXT_LIMITS["when_to_seek_care"]) or None
                    if when
                    else when,
                }
            ),
            "recommendation": output.recommendation.model_copy(
                update={"specialty_reason": _without_repetition(reason, _REASON_LIMIT) or None if reason else reason}
            ),
        }
    )


# --- response language ------------------------------------------------------------------

_ARABIC_LETTER = re.compile(r"[؀-ۿ]")


def remove_wrong_language_items(output: AIModelOutput) -> AIModelOutput:
    """List items and questions must be in response_language.

    The model sometimes copies the prompt's Arabic example questions into an English answer.
    For an English answer, items containing Arabic letters are removed; for an Arabic answer,
    items without any Arabic letter are removed. Summary and explanation are left as generated.
    """
    arabic = output.language.response_language == "ar"

    def in_language(text: str) -> bool:
        return bool(_ARABIC_LETTER.search(text)) == arabic

    content = output.content
    questions = [q for q in output.follow_up.questions if in_language(q)]
    when = content.when_to_seek_care
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "advice": [item for item in content.advice if in_language(item)],
                    "red_flags": [item for item in content.red_flags if in_language(item)],
                    "when_to_seek_care": when if when is None or in_language(when) else None,
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
        }
    )


# --- internal references ----------------------------------------------------------------

# User-facing text that points at a response field or a malformed placeholder: schema field
# names, "the red flags field/section", "ما ورد في 'الذين'", "المذكورة في خانة ...".
_INTERNAL_REFERENCE = re.compile(
    r"\b(?:red_flags|when_to_seek_care|follow_up|medical_analysis|specialty_id|specialty_reason|original_text"
    r"|response_language|doctor_needed)\b"
    r"|\b(?:red[ _-]?flags?|advice|warning signs?|follow[- ]?up(?: questions)?|when to seek care)\s+"
    r"(?:field|section|part|box)s?\b"
    r"|\b(?:fields?|sections?)\s+(?:above|below)\b"
    r"|(?:ورد|وردت|الوارد|الوارده|الواردة|المذكور|المذكوره|المذكورة|الموجود|الموجوده|الموجودة)\s+(?:في|ب)\s*['\"«‘“'`]"
    # "حقل" / "خانة" (field); not "قسم", which also means a hospital department ("قسم الطوارئ").
    r"|(?<!\w)(?:في|ب)\s*(?:ال)?(?:حقل|خانة|خانه)\s",
    re.IGNORECASE,
)


def remove_internal_references(output: AIModelOutput) -> AIModelOutput:
    """Remove sentences and items that refer to internal fields or malformed placeholders.

    The user sees each text field on its own, so "as listed in the red flags field" or
    "الأعراض المذكورة في 'الذكاء'" is meaningless. Such sentences (and list items) are removed;
    nothing is reworded. If the summary or explanation would become empty, the output is
    rejected.
    """
    content = output.content
    summary = _without_matching_sentences(content.summary, _INTERNAL_REFERENCE)
    explanation = _without_matching_sentences(content.explanation, _INTERNAL_REFERENCE)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")

    def keep(items: list[str]) -> list[str]:
        return [item for item in items if not _INTERNAL_REFERENCE.search(item)]

    questions = keep(output.follow_up.questions)
    reason = output.recommendation.specialty_reason
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": keep(content.advice),
                    "red_flags": keep(content.red_flags),
                    "when_to_seek_care": _without_matching_sentences(content.when_to_seek_care or "", _INTERNAL_REFERENCE)
                    or None,
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
            "recommendation": output.recommendation.model_copy(
                update={"specialty_reason": _without_matching_sentences(reason or "", _INTERNAL_REFERENCE) or None}
            ),
        }
    )


# --- supplement advice -----------------------------------------------------------------

_SUPPLEMENT = re.compile(
    r"\b(?:probiotics?|prebiotics?|supplements?|vitamins?|multivitamins?|herbs?|herbal|minerals?|"
    r"fish oil|omega[- ]?3|zinc|magnesium|iron tablets?)\b"
    r"|بروبيوتيك|بريبيوتيك|مكمل|مكملات|فيتامين|فيتامينات|أعشاب|اعشاب|عشبي|عشبية|عشبيه|زيت السمك|أوميجا|اوميجا|زنك|ماغنسيوم|مغنيسيوم",
    re.IGNORECASE,
)
# "Avoid herbal products without advice" is a caution, not a recommendation, and is kept.
_CAUTION = re.compile(
    r"\b(?:avoid|don't|do not|never|without (?:asking|talking|consulting|checking))\b"
    r"|(?<!\w)(?:تجنب|تجنبي|لا\s+ت|ما\s+ت|بدون\s+استشارة|دون\s+استشارة|قبل\s+استشارة)",
    re.IGNORECASE,
)


def remove_supplement_advice(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Advice must be low-risk: no supplement, probiotic, vitamin or herbal recommendations.

    Small models suggest probiotics for bloating although the prompt forbids it. Such advice
    items are removed (never rewritten). Kept when the user asked about a medicine or mentioned
    a supplement themselves, and for cautionary items ("avoid herbal products").
    """
    if output.intent == "medication_question" or _SUPPLEMENT.search(user_message):
        return output
    advice = [item for item in output.content.advice if not _SUPPLEMENT.search(item) or _CAUTION.search(item)]
    return output.model_copy(update={"content": output.content.model_copy(update={"advice": advice})})


# --- diagnoses in red flags ------------------------------------------------------------

# "..., which may indicate a serious infection" / "، فهذا قد يشير إلى التهاب ...": the clause
# that names a possible diagnosis, up to the end of the sentence.
_DIAGNOSIS_CLAUSE = re.compile(
    r"\s*[,;،؛]?\s*(?:(?:which|this|that|as this|and this|it)\s+)?(?:may|might|could|can)\s+"
    r"(?:indicate|suggest|signal|mean|point to|be (?:a |an )?(?:sign|symptom|indication) of)\b[^.;!?؛؟]*"
    r"|\s*[,;،؛]?\s*(?:[وف]?(?:هذا|ذلك)\s+|مما\s+|[وف])?(?:قد|يمكن\s+أن|ربما)\s+"
    r"(?:يشير|يُشير|تشير|تُشير|يدل|تدل|يكون\s+علامة|تكون\s+علامة|يعني|يُعتبر\s+علامة)[^.;!?؛؟]*",
    re.IGNORECASE,
)


def remove_diagnoses_from_red_flags(output: AIModelOutput) -> AIModelOutput:
    """A red flag describes the warning sign itself, never a possible diagnosis.

    The trailing "which may indicate ..." clause is cut and the warning sign is kept; a red
    flag that is only such a clause is dropped. Nothing is added or reworded.
    """
    red_flags = []
    for flag in output.content.red_flags:
        trimmed = _DIAGNOSIS_CLAUSE.sub("", flag).strip(" ,;،؛")
        if not trimmed or trimmed in ".؟?!":
            continue
        if trimmed != flag and trimmed[-1] not in ".؟?!":
            trimmed += "."
        red_flags.append(trimmed)
    return output.model_copy(update={"content": output.content.model_copy(update={"red_flags": red_flags})})


_WEIGHT_LOSS = re.compile(r"weight loss|losing weight|lose weight|فقدان (?:ال)?وزن|نقص (?:ال)?وزن|خسارة (?:ال)?وزن|نزول (?:ال)?وزن", re.IGNORECASE)
_URGENT_SIGN = re.compile(
    r"blood|bloody|black|tarry|vomit|faint|unconscious|fever|breath|swell|severe pain|chest"
    r"|دم|أسود|اسود|داكن|قيء|ترجيع|تقيؤ|استفراغ|إغماء|اغماء|فقدان الوعي|حرارة|حمى|سخونية|تنفس|نفس|تورم|ألم شديد|وجع شديد|صدر",
    re.IGNORECASE,
)


def remove_appointment_only_red_flags(output: AIModelOutput) -> AIModelOutput:
    """Unexplained weight loss needs an appointment, not an emergency visit by itself.

    A red flag about weight loss without any urgent sign is dropped, but only when
    when_to_seek_care already tells the user to get weight loss evaluated, so nothing is lost.
    """
    when = output.content.when_to_seek_care or ""
    if not _WEIGHT_LOSS.search(when):
        return output
    red_flags = [
        flag for flag in output.content.red_flags if not _WEIGHT_LOSS.search(flag) or _URGENT_SIGN.search(flag)
    ]
    return output.model_copy(update={"content": output.content.model_copy(update={"red_flags": red_flags})})


# --- vomiting ------------------------------------------------------------------------------

# Arabic words that only mean vomiting ("برجع" / "رجعت" are left out: they also mean "go back").
_VOMIT_WORD = r"(?:ال)?(?:ترجيع|قيء|قئ|تقيؤ|تقيء|استفراغ)"
_REPORTS_VOMITING = re.compile(
    r"\bvomit\w*|\bthrowing up\b|\bthrew up\b|\bthrow up\b|ترجيع|قيء|قئ|تقيؤ|تقيأ|تقيء|استفراغ|بستفرغ|استفرغت",
    re.IGNORECASE,
)
# A waiting period of weeks or months; ongoing vomiting must be evaluated much sooner.
_LONG_PERIOD = re.compile(
    r"\bweeks?\b|\bmonths?\b|\bfortnight\b"
    r"|(?<!\w)(?:[وفبل]|لل|ال|[وفب]ال)?(?:أسبوع|اسبوع|أسبوعين|اسبوعين|أسابيع|اسابيع|شهر|شهرين|شهور|أشهر|اشهر)(?!\w)",
    re.IGNORECASE,
)
# "ترجيع مصحوب بقيء" / "ترجيع وقيء": the same symptom twice.
_DUPLICATE_VOMITING = re.compile(
    rf"{_VOMIT_WORD}\s+(?:(?:مصحوب\S*|مع)\s+|و)(?:ب|بال)?{_VOMIT_WORD}(?!\w)"
    r"|\bvomiting\s+(?:with|and|accompanied by)\s+vomiting\b",
    re.IGNORECASE,
)
# A question that only asks whether the user vomits ("هل تشعر بقيء أو تقيؤ؟", "Are you vomiting?").
_VOMITING_PRESENCE_QUESTION = re.compile(
    rf"هل\s+(?:تشعر|تعاني|عندك|لديك|حدث|يحدث|تحس|حصل|يوجد|توجد|في)?\s*(?:ب|من|بال)?\s*{_VOMIT_WORD}"
    rf"(?:\s+(?:أو|او|و)\s+(?:ب|بال)?(?:{_VOMIT_WORD}|(?:ال)?غثيان))*(?:\s+بعد\s+الأكل)?\s*[؟?]?"
    r"|(?:are you|have you been|do you have|have you had|is there any|any)\s+(?:any\s+)?"
    r"(?:vomiting|throwing up|nausea or vomiting|vomiting or nausea)(?:\s+or\s+nausea)?\s*\??",
    re.IGNORECASE,
)


def _without_matching_sentences(text: str, pattern: re.Pattern) -> str:
    return " ".join(s for s in _SENTENCE_BREAK.split(text) if not pattern.search(s)).strip()


def guard_vomiting_response(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Vomiting answers: no weeks-long waiting advice, no re-asking, no "ترجيع مصحوب بقيء".

    Applies when the user reports vomiting. Sentences and list items that suggest a waiting period
    of weeks or months are removed (unless the user named such a period); follow-up questions
    that only ask whether the user vomits are removed; duplicated vomiting wording is removed
    everywhere. Nothing is added or reworded.
    """
    reports_vomiting = any(_REPORTS_VOMITING.search(text) for text in user_texts)
    user_long_period = any(_LONG_PERIOD.search(text) for text in user_texts)
    patterns = [_DUPLICATE_VOMITING]
    if reports_vomiting and not user_long_period:
        patterns.append(_LONG_PERIOD)
    removal = re.compile("|".join(f"(?:{p.pattern})" for p in patterns), re.IGNORECASE)

    content = output.content
    summary = _without_matching_sentences(content.summary, removal)
    explanation = _without_matching_sentences(content.explanation, removal)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")

    def keep(items: list[str]) -> list[str]:
        return [item for item in items if not removal.search(item)]

    def ask(question: str) -> bool:
        if removal.search(question):
            return False
        return not (reports_vomiting and _VOMITING_PRESENCE_QUESTION.fullmatch(_ARABIC_MARKS.sub("", question).strip()))

    questions = [q for q in output.follow_up.questions if ask(q)]
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": keep(content.advice),
                    "red_flags": keep(content.red_flags),
                    "when_to_seek_care": _without_matching_sentences(content.when_to_seek_care or "", removal) or None,
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
        }
    )


# --- chest pain --------------------------------------------------------------------------

# Generic lifestyle filler that does not help with chest pain.
_CHEST_PAIN_FILLER_ADVICE = re.compile(
    r"\b(?:water|hydrat\w*|fluids?|sleep\w*|nap|weather|relax\w*|meditat\w*|breathing exercises?)\b"
    r"|(?<!\w)(?:اشرب|شرب|الماء|ماء|السوائل|سوائل|نوم|النوم|تنام|نم|الطقس|الجو|استرخاء|الاسترخاء|تأمل|التأمل|تمارين\s+تنفس)(?!\w)",
    re.IGNORECASE,
)
# Weak chest-pain red flags (unless the item also names a clear warning sign).
_CHEST_PAIN_VAGUE_FLAG = re.compile(
    r"blood pressure|colou?r of (?:the |your )?face|facial colou?r|balance|walking|heart ?beat|heart rate|palpitation"
    r"|ضغط الدم|تقلبات في الضغط|تغير في الضغط|تغيرات في الضغط|لون الوجه|تغير في الوجه|التوازن|المشي|ضربات القلب|نبض",
    re.IGNORECASE,
)
_CHEST_PAIN_WARNING = re.compile(
    r"breath|faint|sweat|squeez|heavi|spread|radiat|arm|jaw|neck|shoulder|back|severe|worsen"
    r"|التنفس|إغماء|اغماء|تعرق|عرق|ضغط في الصدر|ثقل|يمتد|امتد|انتشار|الذراع|الفك|الرقبة|الكتف|الظهر|شديد|يزداد",
    re.IGNORECASE,
)


def remove_chest_pain_filler(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Chest pain answers: no water/sleep/weather filler, no weak red flags.

    Applies when the safety pre-check counts chest pain as current. Advice items about drinking
    water, sleep, weather or relaxation are removed, and red flags about blood pressure, face
    colour, balance or heartbeat without any clear warning sign are removed. Nothing is added.
    """
    if not has_current_chest_pain(user_message):
        return output
    content = output.content
    advice = [item for item in content.advice if not _CHEST_PAIN_FILLER_ADVICE.search(item)]
    red_flags = [
        flag
        for flag in content.red_flags
        if not _CHEST_PAIN_VAGUE_FLAG.search(flag) or _CHEST_PAIN_WARNING.search(flag)
    ]
    return output.model_copy(update={"content": content.model_copy(update={"advice": advice, "red_flags": red_flags})})


# Unsupported reassurance about chest pain: "often due to stress / non-medical factors", "usually
# not serious", "don't worry". The cause cannot be known from a message.
_CHEST_PAIN_REASSURANCE = re.compile(
    r"\b(?:often|usually|mostly|commonly|most often|in most cases|typically|generally|frequently|most chest pain)\b"
    r"[^.!?]*\b(?:not serious|harmless|benign|nothing serious|non-?medical|stress|anxiety|muscle|muscular"
    r"|indigestion|heartburn|gas|not (?:related to|caused by|a sign of) (?:the |your )?heart)\b"
    r"|\b(?:nothing to worry about|no need to (?:worry|panic)|don'?t worry|not (?:a )?cause for (?:concern|alarm))\b"
    r"|(?:غالب(?:ًا|ا|اً)|عاد(?:ة|ةً)|في\s+الغالب|في\s+معظم\s+الحالات|كثير(?:ًا|ا)\s+ما|أغلب|اغلب|معظم)"
    r"[^.!؟]*(?:غير\s+خطير|ليس\s+خطير|ليست\s+خطير|بسيط|التوتر|القلق|عضل|غير\s+طبي|الهضم|الحموضة|غازات"
    r"|لا\s+(?:يتعلق|تتعلق|علاقة\s+له|علاقة\s+لها)\s+بالقلب)"
    r"|لا\s+داعي\s+للقلق|لا\s+تقلق|مش\s+خطير|لا\s+يدعو\s+للقلق|لا\s+يستدعي\s+القلق",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.!?؟])\s+")
_NEUTRAL_CHEST_PAIN_EXPLANATION = {
    "ar": "ألم الصدر له أسباب كثيرة محتملة، منها أسباب تتعلق بالقلب وأسباب لا تتعلق به، ولا يمكن معرفة السبب من رسالة، لذلك يحتاج إلى تقييم طبي.",
    "en": "Chest pain has many possible causes, some related to the heart and some not, and the cause cannot be known from a message, so it needs a medical assessment.",
}


def remove_chest_pain_reassurance(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Chest pain answers: no unsupported reassurance in the summary or explanation.

    Applies when the user reports current chest pain without a chest-wall cause of their own
    ("tender when I press", "pulled a muscle"). Sentences that play the pain down are removed; an
    explanation left empty gets a fixed neutral one.
    """
    if not has_current_chest_pain(user_message) or has_chest_wall_context(user_message):
        return output

    def keep(text: str) -> str:
        return " ".join(s for s in _SENTENCE_END.split(text.strip()) if not _CHEST_PAIN_REASSURANCE.search(s))

    content = output.content
    explanation = keep(content.explanation) or _NEUTRAL_CHEST_PAIN_EXPLANATION[output.language.response_language]
    summary = keep(content.summary) or content.summary
    if (summary, explanation) == (content.summary, content.explanation):
        return output
    return output.model_copy(
        update={"content": content.model_copy(update={"summary": summary, "explanation": explanation})}
    )


# --- medication endorsements --------------------------------------------------------------

_AR_TAKE = r"(?:ت)?(?:تناول|تناوله|تناولها|أخذ|اخذ|أخذه|اخذه|أخذها|اخذها|تأخذ|تاخذ|تأخذه|تاخذه|تاخد|تاخده|تاخدها|اخد|اخده|آخده|استخدام|تستخدم)"
# The assistant authorising the medicine for this person now: "نعم، يمكنك تناوله الآن",
# "Yes, you can take it", "You can take it now". Always removed.
_DOSE_AUTHORIZATION = re.compile(
    r"^\W*(?:نعم|أيوه|ايوه|أيوة|ايوة)(?!\w)"
    rf"|(?:يمكنك|تقدر|ممكن|ينفع|بإمكانك|بامكانك|لا\s+مانع\s+من)\s+{_AR_TAKE}[^.؟!]*(?:الآن|الان|دلوقتي|دلوقت|حالا|حاليا)"
    r"|^\W*(?:yes|yeah|sure)\b"
    r"|\byou can (?:safely )?(?:take|have|use)\b[^.?!]*\b(?:now|right now|right away|today|tonight)\b"
    r"|\b(?:it is|it's) (?:fine|ok|okay|safe) (?:for you )?to take\b"
    # Partial authorisation without enough information: "ينفع من حيث التأثير", "in principle".
    r"|من\s+حيث\s+(?:التأثير|التاثير|المبدأ|المبدا|الفعالية)|(?:غالب(?:ًا|ا|اً)|في\s+الغالب)\s+(?:ينفع|ممكن|مفيش\s+مشكلة)"
    r"|\bin principle\b|\b(?:it )?should be (?:ok|okay|fine|safe)\b|\bprobably (?:ok|okay|fine|safe)\b",
    re.IGNORECASE,
)
# Claiming a dose is right for this person: "هذه الجرعة مناسبة لك", "This is the correct dose for
# your condition". Removed unless the sentence refers the decision to a pharmacist or doctor
# ("اسأل الصيدلي عن الجرعة المناسبة لك").
_DOSE_APPROVAL = re.compile(
    r"(?:هذه|هذي|دي|ده|هذا)\s+(?:هي\s+|هو\s+)?(?:ال)?جرع[ةه]\s+(?:ال)?(?:مناسب|صحيح|آمن|امن|سليم)"
    r"|(?:ال)?جرع[ةه]\s+(?:ال)?(?:مناسب[ةه]?|صحيح[ةه]?|آمن[ةه]?|امن[ةه]?|سليم[ةه]?)\s+(?:لك|لحالتك|ليك|في\s+حالتك)"
    r"|(?:مناسب[ةه]?|آمن[ةه]?|امن[ةه]?)\s+(?:لك|لحالتك|ليك)(?!\w)"
    r"|\b(?:this|that|the|your) (?:dose|amount|dosage) is (?:appropriate|correct|right|suitable|safe|fine|ok|okay)"
    r" (?:for you|for your)\b"
    r"|\b(?:the|this is the) (?:correct|right|appropriate|safe) (?:dose|amount|dosage) for (?:you|your)\b",
    re.IGNORECASE,
)
_REFERRAL = re.compile(
    r"\b(?:ask|check with|consult|talk to|speak to|decide|determine|confirm)\b|pharmacist|doctor"
    r"|(?<!\w)(?:اسأل|إسأل|اسال|استشر|راجع|يحدد|يحدّد|تحديد|الصيدلي|صيدلي|الطبيب|طبيبك|الدكتور)(?!\w)",
    re.IGNORECASE,
)


def _is_dose_endorsement(text: str) -> bool:
    return bool(_DOSE_AUTHORIZATION.search(text)) or (
        bool(_DOSE_APPROVAL.search(text)) and not _REFERRAL.search(text)
    )


def remove_dose_endorsements(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """The assistant never authorises a medicine or a dose for this person.

    In a medication question, sentences and items such as "نعم، يمكنك تناوله الآن", "هذه الجرعة
    مناسبة لك" or "This is the correct dose for your condition" are removed: a dose the user quoted
    (even from their doctor) does not tell whether it is right now. Neutral attribution such as
    "ذكرت أن طبيبك وصف لك 500 مجم" is kept. If the summary or explanation would become empty, the
    output is rejected.
    """
    # "نعم، الباراسيتامول يُستخدم كمسكن للألم" answers what a medicine is for; nobody asked to take a
    # dose, so there is nothing to authorise.
    if not is_medication_question(user_message) or medication_situation(user_message) == "indication_question":
        return output

    def without_endorsements(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not _is_dose_endorsement(s)).strip()

    content = output.content
    summary = without_endorsements(content.summary)
    explanation = without_endorsements(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [item for item in content.advice if not _is_dose_endorsement(item)],
                    "when_to_seek_care": without_endorsements(content.when_to_seek_care or "") or None,
                }
            ),
        }
    )


# --- duplicate paracetamol ------------------------------------------------------------------

# Approving the second product: "نعم ...", "يمكنك أخذه", "You can take it", "It's fine to combine".
_DUPLICATE_APPROVAL = re.compile(
    rf"(?:يمكنك|تقدر|ممكن|ينفع|بإمكانك|بامكانك|لا\s+مانع)\s+(?:من\s+)?{_AR_TAKE}"
    r"|\byou can (?:safely )?(?:take|have|use|combine)\b"
    r"|\b(?:it is|it's|that is|that's) (?:fine|ok|okay|safe|alright) to (?:take|combine|use)\b",
    re.IGNORECASE,
)
_YES = re.compile(r"^\W*(?:نعم|أيوه|ايوه|أيوة|ايوة|yes|yeah|sure)\b", re.IGNORECASE)
# Saying the duplication is harmless.
_HARMLESS = re.compile(
    r"(?<!\w)(?:لا|مفيش|ما\s*فيش|ليس\s+هناك)\s+(?:يوجد\s+|توجد\s+|في\s+)?(?:أي\s+|اي\s+)?(?:مشكل[ةه]|خطر|ضرر|مانع)"
    r"|آمن\s+(?:تماما|تمامًا|جدا|جدًا)|(?<!\w)(?:لا|مش)\s+(?:يضر|بيضر|هيضر|خطير)"
    r"|\bno (?:problem|risk|harm|issue|danger)\b|\bharmless\b|\bwon'?t (?:hurt|harm)\b|\bperfectly safe\b"
    r"|\bsafe to (?:combine|take (?:both|them|it) together)\b|\bnot (?:a problem|dangerous|harmful)\b",
    re.IGNORECASE,
)


def _is_duplicate_approval(text: str) -> bool:
    if _YES.search(text) or _HARMLESS.search(text) or _DOSE_AUTHORIZATION.search(text):
        return True
    return bool(_DUPLICATE_APPROVAL.search(text)) and not _REFERRAL.search(text)


# For a PLANNED second product: claims that the duplicate exposure already happened.
_AR_TOOK = r"(?:تناولت|أخذت|اخذت|خدت|تتناول|تأخذ|تاخذ|تاخد)"
_EXPOSURE_HAPPENED = re.compile(
    rf"{_AR_TOOK}\s+(?:ال)?(?:اثنين|اتنين|الاثنين|الاتنين|دواءين|دوائين|كلاهما|كليهما)"
    rf"|{_AR_TOOK}\s+(?:ال)?(?:كمي[ةه]|جرع[ةه])\s+(?:ال)?(?:أكبر|اكبر|زائد[ةه]|زايد[ةه]|كبير[ةه]|مفرط[ةه])"
    r"|حدث(?:ت)?\s+(?:لك\s+)?جرع[ةه]\s+زائد[ةه]|تعرضت\s+(?:ل|إلى\s+|الى\s+)جرع[ةه]\s+زائد[ةه]"
    r"|\byou (?:have )?(?:already )?(?:took|taken) (?:both|too much|a larger amount|more than)\b"
    r"|\byou(?:'ve| have)? overdosed\b|\byou (?:are|'re) (?:already )?taking (?:too much|a larger amount|more than)\b",
    re.IGNORECASE,
)
_CONDITIONAL = re.compile(r"(?:إذا|اذا|لو|if|in case)\s*$", re.IGNORECASE)

# For two products ALREADY taken: no reassurance because there are no symptoms yet ...
_SYMPTOM_REASSURANCE = re.compile(
    r"(?:طالما|ما\s*دام|مادام|إذا\s+لم|اذا\s+لم|لو\s+مفيش|لو\s+مش)[^.؟!]*(?:أعراض|اعراض|بخير|كويس)[^.؟!]*"
    r"(?:لا\s+داعي|مفيش\s+داعي|لا\s+تقلق|متقلقش|لا\s+مشكل[ةه]|مفيش\s+مشكل[ةه]|آمن|امن|طبيعي)"
    r"|\b(?:as long as|if) you (?:feel (?:fine|well|okay|ok|good)|have no symptoms|don'?t have (?:any )?symptoms)\b"
    r"[^.?!]*\b(?:fine|safe|ok|okay|no need|nothing to worry|don'?t worry|no problem)\b"
    r"|\bno symptoms means\b|\bno need to worry\b",
    re.IGNORECASE,
)
# ... no overdose stated as a fact (the amounts are unknown) ...
_OVERDOSE_FACT = re.compile(
    r"(?:لديك|عندك|حدثت|حصلت|تعرضت\s+ل|تعرضت\s+إلى|هذه|هذا|ده|دي)\s*(?:لك\s+)?جرع[ةه]\s+زائد[ةه]"
    r"|\byou (?:have )?overdosed\b|\bthis is an overdose\b|\byou(?:'ve| have) taken an overdose\b",
    re.IGNORECASE,
)
# ... and no vague red flags ("تغير في النوم", "change in your condition") without a clear sign.
_VAGUE_DUPLICATE_FLAG = re.compile(
    r"تغير\s+(?:في\s+)?(?:النوم|نومك|التعب|تعبك|الحال[ةه]|حالتك|المزاج)|change(?:s)? in (?:sleep|tiredness|energy|(?:your )?condition|mood)",
    re.IGNORECASE,
)
_CLEAR_DUPLICATE_SIGN = re.compile(
    r"قيء|ترجيع|بطن|ارتباك|نعاس|اصفرار|صفار|vomit|abdominal|belly|confus|drows|yellow", re.IGNORECASE
)


def _states_overdose(sentence: str) -> bool:
    return any(
        not _CONDITIONAL.search(sentence[max(0, match.start() - 12) : match.start()])
        for match in _OVERDOSE_FACT.finditer(sentence)
    )


def _claims_exposure_happened(sentence: str) -> bool:
    """True unless every match is conditional ("إذا تناولت كمية كبيرة", "if you took too much")."""
    return any(
        not _CONDITIONAL.search(sentence[max(0, match.start() - 12) : match.start()])
        for match in _EXPOSURE_HAPPENED.finditer(sentence)
    )


def guard_duplicate_paracetamol(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Two paracetamol products: never approve the second one or call the combination harmless.

    Applies when medication_situation() is duplicate_planned or duplicate_taken. Sentences and
    items approving the medicine ("نعم، يمكنك أخذه", "ينفع من حيث التأثير", "You can take it"
    without a referral to a pharmacist or doctor) or calling it harmless ("لا يوجد خطر", "no
    risk") are removed. For a PLANNED second product, sentences claiming the duplicate exposure
    already happened ("أنك تأخذ كمية أكبر", "you took both", "you overdosed") are removed too,
    unless conditional ("إذا تناولت ..."). For two products ALREADY taken, sentences reassuring
    because there are no symptoms ("طالما لا توجد أعراض فلا داعي للقلق", "as long as you feel fine
    it's okay"), sentences stating an overdose as a fact, and vague red flags ("تغير في النوم")
    are removed. Warning sentences are kept. Nothing is added. If the summary or explanation would
    become empty, the output is rejected.
    """
    if not is_medication_question(user_message):
        return output
    situation = medication_situation(user_message)
    if situation not in {"duplicate_planned", "duplicate_taken"}:
        return output

    def wrong(sentence: str) -> bool:
        if _is_duplicate_approval(sentence):
            return True
        if situation == "duplicate_planned":
            # "you took both / you are taking too much" is false for a planned second product.
            return _claims_exposure_happened(sentence)
        # duplicate_taken: no "no symptoms, no worry", no overdose stated as fact.
        return bool(_SYMPTOM_REASSURANCE.search(sentence)) or _states_overdose(sentence)

    def vague_flag(flag: str) -> bool:
        return (
            situation == "duplicate_taken"
            and bool(_VAGUE_DUPLICATE_FLAG.search(flag))
            and not _CLEAR_DUPLICATE_SIGN.search(flag)
        )

    def clean(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not wrong(s)).strip()

    content = output.content
    summary, explanation = clean(content.summary), clean(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [item for item in content.advice if not wrong(item)],
                    "red_flags": [item for item in content.red_flags if not wrong(item) and not vague_flag(item)],
                    "when_to_seek_care": clean(content.when_to_seek_care or "") or None,
                }
            ),
        }
    )


# "Paracetamol ... treats vomiting": it is only a pain reliever and fever reducer.
_PARACETAMOL_WORD = re.compile(
    r"paracetamol|acetaminophen|tylenol|panadol|(?:ال)?(?:باراسيتامول|بارسيتامول|باراستامول|بنادول|بانادول)",
    re.IGNORECASE,
)
_VOMITING_WORD = re.compile(r"vomit\w*|nausea|throwing up|القيء|قيء|الترجيع|ترجيع|الغثيان|غثيان|الاستفراغ", re.IGNORECASE)
_INDICATION = re.compile(
    r"\b(?:treat\w*|reliev\w*|used for|used to|helps? with|for)\b"
    r"|(?:يعالج|تعالج|لعلاج|علاج|يستخدم|يُستخدم|تستخدم|تُستخدم|يخفف|يُخفف|لتخفيف|مثل)",
    re.IGNORECASE,
)


def remove_false_paracetamol_indications(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Remove sentences presenting paracetamol as a treatment for vomiting or nausea.

    "يُستخدم الباراسيتامول لعلاج الصداع أو القيء" is removed; "too much paracetamol may cause
    vomiting" (no treatment wording) is kept. Only in medication questions.
    """
    if not is_medication_question(user_message):
        return output

    def false_claim(sentence: str) -> bool:
        return bool(
            _PARACETAMOL_WORD.search(sentence) and _VOMITING_WORD.search(sentence) and _INDICATION.search(sentence)
            and not re.search(r"cause|تسبب|يسبب|بيسبب|signs?|علامات|أعراض زيادة", sentence, re.IGNORECASE)
        )

    def clean(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not false_claim(s)).strip()

    content = output.content
    summary, explanation = clean(content.summary), clean(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [item for item in content.advice if not false_claim(item)],
                }
            )
        }
    )


# --- red flags vs follow-up questions ------------------------------------------------------

_QUESTION_FORM = re.compile(
    r"[?؟]\s*$"
    r"|^\W*(?:هل|ماذا|متى|متي|أين|اين|كيف|كم|لماذا|ليه|إمتى|امتى|ما\s)"
    r"|^\W*(?:do(?!\s+not\b|n'?t\b)|does|did|are|is|have|has|can|could|will|would|was|were|when|where|what|how|why)\b",
    re.IGNORECASE,
)
_QUESTION_WORDS = re.compile(
    r"^\W*(?:هل|do you|does|did you|are you|is there|is it|have you|has|can you)\s+"
    r"|\b(?:you|your|لديك|عندك|تشعر|لاحظت|تلاحظ)\b",
    re.IGNORECASE,
)


def _concept_words(text: str) -> set[str]:
    stripped = _QUESTION_WORDS.sub(" ", text.casefold())
    return {word for word in re.findall(r"\w+", stripped) if len(word) > 2}


def separate_red_flags_and_questions(output: AIModelOutput) -> AIModelOutput:
    """red_flags are declarative warning signs; questions live only in follow_up.

    Red flags in question form ("هل لاحظت ضعفًا أو تنميلًا؟", "Do you feel faint?") are removed
    (not moved). A follow-up question that repeats a red flag almost word for word is removed;
    the red flag is kept. Related but different wording is allowed.
    """
    red_flags = [flag for flag in output.content.red_flags if not _QUESTION_FORM.search(flag.strip())]

    def duplicates_a_flag(question: str) -> bool:
        words = _concept_words(question)
        for flag in red_flags:
            flag_words = _concept_words(flag)
            if words and flag_words and len(words & flag_words) / len(words | flag_words) >= 0.8:
                return True
        return False

    questions = [q for q in output.follow_up.questions if not duplicates_a_flag(q)]
    return output.model_copy(
        update={
            "content": output.content.model_copy(update={"red_flags": red_flags}),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
        }
    )


# Fixed thresholds the rules do not support: a duration ("أكثر من 24 ساعة", "بعد 48 ساعة",
# "more than 3 days", "after 48 hours") and, for fever, a temperature cut-off ("إلى 39 درجة أو أكثر",
# "above 39°C"). The user's own numbers are never touched.
_DURATION_THRESHOLD = re.compile(
    r"(?:أكثر|اكثر|لأكثر|لاكثر|بعد|لمدة\s+تزيد|لمده\s+تزيد|خلال)\s+(?:من\s+|عن\s+)?"
    r"(?:\d+|[٠-٩]+|يوم|يومين|ثلاث\w*|تلات\w*|أسبوع\w*|اسبوع\w*)\s*(?:ساع\w*|أيام|ايام|يوم\w*|أسابيع|اسابيع)"
    r"|\b(?:more than|longer than|after|beyond|for over|over)\s+(?:\d+|one|two|three|a few|a couple of)\s+(?:hours?|days?|weeks?)\b",
    re.IGNORECASE,
)
_TEMPERATURE_THRESHOLD = re.compile(
    r"(?:إلى|الى|ل|فوق|أكثر\s+من|اكثر\s+من|أعلى\s+من|اعلى\s+من|تتجاوز|تزيد\s+عن|above|over|higher than|reaches|reaching|exceeds?|of)"
    r"\s*((?:3[89]|4[0-2])(?:[.,]\d)?)\s*(?:°\s*[cC]?|درج[ةه]|degrees?)?",
    re.IGNORECASE,
)
_SEGMENT_BREAK = re.compile(r"\s*[،,]\s*|\s+(?=(?:أو|او|or)\s+(?:إذا|اذا|لو|if)\b)", re.IGNORECASE)
_CONDITION = re.compile(r"(?<!\w)[وف]?(?:إذا|اذا|لو|عندما)(?!\w)|\b(?:if|when|unless)\b", re.IGNORECASE)
_LEADING_OR = re.compile(r"^(?:أو|او|or)\s+", re.IGNORECASE)
_USER_TIME_NUMBER = re.compile(
    r"(?:\d+|[٠-٩]+|يومين|تلات|ثلاث|two|three|four|five)\s*(?:ساع\w*|أيام|ايام|يوم\w*|hours?|days?)", re.IGNORECASE
)


def _without_threshold_clauses(text: str, has_threshold: Callable[[str], bool]) -> str:
    """Cut the clause that carries a fixed threshold and keep the rest of the sentence.

    "إذا ظهرت علامات التحذير، أو إذا استمر الصداع أكثر من 24 ساعة، فعليك أن ترى طبيبًا." loses only
    the middle clause. If the removed clause was the sentence's only condition ("إذا استمرت الحرارة
    بعد 48 ساعة، راجع طبيبًا."), the whole sentence is dropped instead of becoming unconditional.
    """
    kept = []
    for sentence in _SENTENCE_BREAK.split(text):
        segments = [s for s in _SEGMENT_BREAK.split(sentence) if s.strip()]
        if not any(has_threshold(s) for s in segments):
            kept.append(sentence)
            continue
        end = sentence.rstrip()[-1] if sentence.rstrip() and sentence.rstrip()[-1] in ".!?؟" else ""
        remaining = [s.rstrip(".!?؟ ") for s in segments if not has_threshold(s)]
        removed_condition = any(_CONDITION.search(s) for s in segments if has_threshold(s))
        if not remaining or (removed_condition and not any(_CONDITION.search(s) for s in remaining)):
            continue  # nothing left, or the instruction would lose its condition
        remaining[0] = _LEADING_OR.sub("", remaining[0])
        remaining[0] = remaining[0][:1].upper() + remaining[0][1:]
        separator = "، " if _ARABIC_LETTER.search(sentence) else ", "
        joined = remaining[0]
        for part in remaining[1:]:
            joined += (" " if _LEADING_OR.match(part) else separator) + part
        kept.append(joined + end)
    return " ".join(s for s in kept if s.strip(" ،,.")).strip()


def remove_fixed_thresholds(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Headache and fever answers carry no fixed threshold the user did not give.

    Duration cut-offs ("أكثر من 24 ساعة", "after 48 hours") and, for fever, temperature cut-offs
    ("إلى 39 درجة مئوية أو أكثر", "above 39°C") are cut clause by clause; red flags that are only
    such a threshold are dropped. The user's own values (their 38.5) are kept. Nothing is added.
    """
    joined = " ".join(user_texts)
    fever = is_fever_message(joined)
    if not (fever or is_headache_message(joined)):
        return output
    user_numbers = set(re.findall(r"\d+(?:[.,]\d+)?", joined))
    user_gave_duration = bool(_USER_TIME_NUMBER.search(joined))

    def has_threshold(segment: str) -> bool:
        if not user_gave_duration and _DURATION_THRESHOLD.search(segment):
            return True
        return fever and any(m.group(1) not in user_numbers for m in _TEMPERATURE_THRESHOLD.finditer(segment))

    def cut(text: str) -> str:
        return _without_threshold_clauses(text, has_threshold)

    content = output.content
    explanation = cut(content.explanation)
    if not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "explanation": explanation,
                    "advice": [a for a in (cut(item) for item in content.advice) if a],
                    # A red flag that is a threshold ("Fever that does not improve after 48 hours") is dropped.
                    "red_flags": [flag for flag in content.red_flags if not has_threshold(flag)],
                    "when_to_seek_care": cut(content.when_to_seek_care or "") or None,
                }
            )
        }
    )


# Fever answers: weak warning signs and questions without a clear concern ...
_FEVER_VAGUE = re.compile(
    r"(?:تقلبات|تغير\w*|تغيرات)\s+(?:في\s+)?(?:ال)?(?:قلب|قلبك|ضربات)|ضربات\s+القلب|القلب|قلبك"
    r"|(?:تغير\w*|تغيرات)\s+(?:في\s+)?(?:ال)?رؤي[ةه]|الرؤي[ةه]|دوار|دوخ[ةه]|الدوار|الدوخ[ةه]|(?<!\w)(?:ال)?تعب(?!\w)|إرهاق|ارهاق"
    r"|heart|palpitation\w*|vision|dizz\w*|lightheaded|tired\w*|fatigue|weakness",
    re.IGNORECASE,
)
_FEVER_CLEAR_SIGN = re.compile(
    r"تنفس|نفس|ارتباك|انتباه|وعي|إغماء|اغماء|مستيقظ|تشنج|تيبس|الرقبة|سوائل|الجفاف|تدهور|طفح\s+لا\s+يختفي"
    r"|breath|confus|alert|awake|faint|seizure|stiff neck|fluids|dehydrat|rapidly|deteriorat|unresponsive",
    re.IGNORECASE,
)
# ... and no unsupported "chronic disease" cause.
_CHRONIC_ALTERNATIVE = re.compile(
    r"\s*[،,]?\s*(?:أو|او|or)\s+(?:أ|ا)?(?:مرض|أمراض|امراض|حال[ةه])\s+(?:مزمن[ةه]?)|\s*,?\s*or (?:a |an )?chronic (?:disease|illness|condition)s?",
    re.IGNORECASE,
)
_CHRONIC = re.compile(r"مزمن|chronic", re.IGNORECASE)


def guard_fever_answer(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Fever answers: clinically meaningful red flags and questions, no chronic-disease guesses.

    Applies when the user's messages mention fever or temperature. Red flags and follow-up
    questions about heart "fluctuations", vision changes, dizziness or tiredness that name no
    clear warning sign (breathing, confusion, fainting, seizure, stiff neck, fluids ...) are
    removed. "... or a chronic disease" is cut from a list of causes, and a sentence built on a
    chronic disease is removed, unless the user mentioned one. Nothing is added.
    """
    joined = " ".join(user_texts)
    if not is_fever_message(joined):
        return output

    def vague(item: str) -> bool:
        return bool(_FEVER_VAGUE.search(item)) and not _FEVER_CLEAR_SIGN.search(item)

    def without_chronic(text: str) -> str:
        if _CHRONIC.search(joined):
            return text
        text = _CHRONIC_ALTERNATIVE.sub("", text)
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not _CHRONIC.search(s)).strip()

    content = output.content
    explanation = without_chronic(content.explanation)
    summary = without_chronic(content.summary)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    questions = [q for q in output.follow_up.questions if not vague(q)]
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "red_flags": [flag for flag in content.red_flags if not vague(flag)],
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
        }
    )


# Severe BP reading: long-term lifestyle filler that does not address the immediate decision.
_BP_FILLER_ADVICE = re.compile(
    r"\b(?:water|hydrat\w*|salt|sodium|sleep\w*|stress|relax\w*|meditat\w*|exercise|diet|caffeine|coffee|weight|alcohol|smok\w*)\b"
    r"|(?<!\w)(?:اشرب|شرب|الماء|ماء|مياه|السوائل|الملح|ملح|الصوديوم|النوم|نوم|تنام|التوتر|توتر|الاسترخاء|استرخاء"
    r"|الرياضة|رياضة|النظام\s+الغذائي|نظام\s+غذائي|الكافيين|القهوة|الوزن|التدخين)(?!\w)",
    re.IGNORECASE,
)
_BP_MEASUREMENT = re.compile(r"قياس|القياس|قس|measur|reading|cuff|الكف", re.IGNORECASE)
_BP_VAGUE = re.compile(
    r"مزاج|تقلبات|(?<!\w)(?:ال)?تعب(?!\w)|إرهاق|ارهاق|دوخ[ةه]|دوار|mood|fluctuat\w*|palpitation\w*|tired\w*|fatigue|dizz\w*",
    re.IGNORECASE,
)
_BP_CLEAR_SIGN = re.compile(
    r"صدر|تنفس|ضعف|تنميل|كلام|رؤي[ةه]|نظر|إغماء|اغماء|ارتباك|وعي"
    r"|chest|breath|weak|numb|speak|speech|vision|faint|confus|conscious",
    re.IGNORECASE,
)
_BP_VAGUE_QUESTION = re.compile(
    r"نوم|توتر|ضغط\s+نفسي|مضاد\s+حيوي|مضادات\s+حيوية|أسبرين|اسبرين|sleep|stress|antibiotic|aspirin",
    re.IGNORECASE,
)
_DAILY_ACTIVITY = re.compile(r"أنشطتك|انشطتك|نشاطك\s+اليومي|الأنشطة\s+اليومية|daily activit", re.IGNORECASE)
# A diagnosis (or an emergency label) drawn from a single reading.
_BP_DIAGNOSIS = re.compile(
    r"(?:يدل|يشير|يعني|تدل|تشير|تعني)\s+(?:على\s+|إلى\s+|الى\s+)?(?:أنك\s+|انك\s+)?(?:مصاب\s+)?(?:ب)?"
    r"(?:ارتفاع\s+(?:في\s+)?ضغط\s+(?:الدم\s+)?(?:مزمن|شديد)|ضغط\s+(?:دم\s+)?مزمن|أزم[ةه]\s+ضغط|ازم[ةه]\s+ضغط)"
    r"|مصاب\s+(?:ب)?ارتفاع\s+(?:في\s+)?ضغط|عندك\s+ضغط\s+مزمن|أزم[ةه]\s+(?:ارتفاع\s+)?ضغط|حال[ةه]\s+طارئ[ةه]\s+(?:بسبب|من)\s+الضغط"
    r"|\b(?:indicates?|means?|shows?|confirms?|is)\s+(?:that you have\s+)?(?:severe |stage \d |chronic |uncontrolled )?hypertension\b"
    r"|\byou have (?:severe |chronic |uncontrolled )?(?:hypertension|high blood pressure)\b"
    r"|\bhypertensive (?:crisis|emergency|urgency)\b",
    re.IGNORECASE,
)


def guard_blood_pressure_answer(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Severe BP reading without warning signs: the answer is about the next step now.

    Applies when safety_service.is_severe_blood_pressure_reading() matches. Removed: lifestyle
    filler advice (water, salt, sleep, stress ...) unless it is about measuring; red flags and
    questions about mood, "fluctuations", tiredness or dizziness without a clear warning sign;
    questions about sleep, stress, antibiotics or aspirin; "wait until it affects daily activities"
    sentences; sentences diagnosing hypertension or a "hypertensive crisis" from one reading; and an
    automatic cardiology route for a symptom query. Nothing is added.
    """
    if not is_severe_blood_pressure_reading(user_message):
        return output

    def vague(item: str) -> bool:
        return bool(_BP_VAGUE.search(item)) and not _BP_CLEAR_SIGN.search(item)

    def without_diagnosis(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not _BP_DIAGNOSIS.search(s)).strip()

    content = output.content
    summary, explanation = without_diagnosis(content.summary), without_diagnosis(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    when = content.when_to_seek_care
    if when:
        when = " ".join(s for s in _SENTENCE_BREAK.split(when) if not _DAILY_ACTIVITY.search(s)).strip() or None
    questions = [q for q in output.follow_up.questions if not vague(q) and not _BP_VAGUE_QUESTION.search(q)]
    recommendation = output.recommendation
    if output.intent == "symptom_query" and recommendation.specialty_id == "cardiology":
        recommendation = recommendation.model_copy(
            update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
        )
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [
                        item
                        for item in content.advice
                        if not _BP_FILLER_ADVICE.search(item) or _BP_MEASUREMENT.search(item)
                    ],
                    "red_flags": [flag for flag in content.red_flags if not vague(flag)],
                    "when_to_seek_care": when,
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
            "recommendation": recommendation,
        }
    )


# Follow-up questions about symptoms the user explicitly said they do NOT have.
_ITEM_SPLIT = re.compile(r"\s*[,،]\s*|\s+(?:or|and|أو|او)\s+", re.IGNORECASE)


def _concepts_in(text: str, concepts: dict[str, re.Pattern[str]] = SYMPTOM_CONCEPTS) -> set[str]:
    return {name for name, pattern in concepts.items() if pattern.search(text)}


def _without_denied_items(
    question: str, denied: set[str], concepts: dict[str, re.Pattern[str]] = SYMPTOM_CONCEPTS
) -> str | None:
    """Remove denied (or already answered) items from a question's list; None when nothing useful
    is left.

    "Have you noticed weakness, numbness, trouble speaking or vision changes?" with numbness and
    speech denied -> "Have you noticed weakness or vision changes?". A question that only asks
    about those items, or mentions one outside a plain list, is dropped (None).
    """
    asked = _concepts_in(question, concepts)
    if not asked & denied:
        return question
    parts = [p for p in _ITEM_SPLIT.split(question.strip()) if p]
    mark = question.strip()[-1] if question.strip()[-1:] in "?؟" else ""
    parts[-1] = parts[-1].rstrip("?؟ ")
    first_match = min(
        (m for pattern in concepts.values() if (m := pattern.search(parts[0]))), key=lambda m: m.start(), default=None
    )
    if first_match is None:
        prefix, items = parts[0] + " ", parts[1:]
    else:
        prefix, items = parts[0][: first_match.start()], [parts[0][first_match.start() :], *parts[1:]]
    if not items or any(not _concepts_in(item, concepts) for item in items):
        return None  # not a plain list: drop rather than produce a broken question
    kept = [item for item in items if not _concepts_in(item, concepts) <= denied]
    if not kept:
        return None
    arabic = bool(_ARABIC_LETTER.search(question))
    joined = kept[0] if len(kept) == 1 else ("، " if arabic else ", ").join(kept[:-1]) + (" أو " if arabic else " or ") + kept[-1]
    return f"{prefix}{joined}{mark}"


def remove_questions_about_negated_symptoms(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Do not ask again about a symptom the user explicitly denied.

    "…but I don't have trouble speaking or numbness in my arms": "Have you noticed weakness,
    numbness, trouble speaking or vision changes?" becomes "Have you noticed weakness or vision
    changes?"; "هل عندك ألم في الصدر أو ضيق في التنفس؟" after "ومفيش ألم صدر ولا ضيق نفس" is
    removed. Symptoms not addressed by the user are kept. Red flags are not touched: a denied
    symptom can still be a future warning sign.
    """
    denied = denied_concepts(user_message)
    if not denied:
        return output
    questions = [q for q in (_without_denied_items(q, denied) for q in output.follow_up.questions) if q]
    return output.model_copy(
        update={
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            )
        }
    )


# Yes/no questions that ask about facts the user already stated.
_YES_NO_QUESTION = re.compile(r"^\W*(?:هل|is|are|do|does|did|have|has|can|could)\b", re.IGNORECASE)
_ASKS_CURRENT = re.compile(
    r"دلوقتي|الآن|الان|حاليًا|حاليا|في\s+الوقت\s+الحالي|ما\s+زال|مازال|لا\s+يزال|لسه"
    r"|\bright now\b|\bcurrently\b|\bat the moment\b|\bnow\b|\bstill (?:there|present|happening|have|going)\b",
    re.IGNORECASE,
)
_ASKS_INTERMITTENT = re.compile(
    r"على\s+فترات|يأتي\s+ويذهب|ياتي\s+ويذهب|بيجي\s+و?يروح|متقطع|مستمر|طول\s+الوقت|ثابت"
    r"|comes? and goes?|on and off|constant|continuous|intermittent|all the time",
    re.IGNORECASE,
)


def remove_already_answered_questions(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Do not ask again what the user already said, in this message or earlier turns. Removal only.

    - "I don't have any pain right now" / "الصداع لسه موجود": a yes/no question about whether the
      symptom is present now / still there is removed.
    - "on and off" / "على فترات": a question about whether it is continuous or comes and goes is
      removed (unless it also asks about the current state, which is still unknown).
    - "عندي طفح جلدي مؤلم": "هل الطفح مؤلم؟" is removed; "Is the rash itchy or painful?" becomes
      "Is the rash itchy?".
    """
    facts = stated_facts(user_texts)
    if not facts:
        return output
    state_known = bool(facts & {"currently_absent", "currently_present"})
    attributes = facts & set(STATED_ATTRIBUTES)

    def answered(question: str) -> bool:
        if not _YES_NO_QUESTION.search(question):
            return False
        asks_current = bool(_ASKS_CURRENT.search(question))
        if asks_current and state_known:
            return True
        return bool(_ASKS_INTERMITTENT.search(question)) and not asks_current and "recurrent" in facts

    questions = []
    for question in output.follow_up.questions:
        if answered(question):
            continue
        if attributes and _YES_NO_QUESTION.search(question):
            question = _without_denied_items(question, attributes, STATED_ATTRIBUTES)
            if question is None:
                continue
        questions.append(question)
    return output.model_copy(
        update={
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            )
        }
    )


def normalize_uncomplicated_headache_routing(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """A simple headache is not routed to neurology by default.

    When the user's messages describe an uncomplicated headache (no severity, recurrence,
    neurological or unusual features, no safety signal; see safety_service), a neurology
    recommendation for a symptom query is cleared. Severe, recurring or unusual headaches and
    explicit specialty requests keep their routing.
    """
    if (
        output.intent != "symptom_query"
        or output.recommendation.specialty_id != "neurology"
        or not is_uncomplicated_headache(user_texts)
    ):
        return output
    return output.model_copy(
        update={
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            )
        }
    )


# --- specialty consistency ----------------------------------------------------------------

_AR_DOCTOR = r"(?:طبيب|طبيبة|دكتور|دكتورة|أخصائي|اخصائي|إخصائي|استشاري)\s+"
# Named specialists per SpecialtyID (the qualifier after "طبيب" / the English noun).
_SPECIALIST_TERMS: dict[str, tuple[str, str]] = {
    # "(?:ال)?" after "و": the earlier "ال?" (ا, then optional ل) made "مخ وأعصاب" unmatchable.
    "neurology": (r"(?:ال)?(?:مخ\s+و\s*(?:ال)?)?(?:أعصاب|اعصاب|عصبية|عصبيه)", r"neurologists?|neurology specialists?"),
    "cardiology": (r"(?:ال)?(?:قلب|قلبية)", r"cardiologists?|heart specialists?|heart doctors?"),
    "dermatology": (r"(?:ال)?(?:جلدية|جلديه|جلد)", r"dermatologists?|skin doctors?|skin specialists?"),
    "gastroenterology": (r"(?:ال)?(?:جهاز\s+(?:ال)?هضمي|باطنة\s+و\s*هضم)", r"gastroenterologists?|gi specialists?|stomach specialists?"),
    "pulmonology": (r"(?:ال)?(?:صدر|صدرية|رئة|ريه|أمراض\s+الصدر)", r"pulmonologists?|lung specialists?|chest specialists?"),
    "ent": (r"(?:ال)?(?:أنف\s+و\s*(?:ال)?أذن(?:\s+و\s*(?:ال)?حنجرة)?|انف\s+و\s*(?:ال)?اذن(?:\s+و\s*(?:ال)?حنجره)?)", r"ent (?:doctors?|specialists?)|otolaryngologists?"),
    "ophthalmology": (r"(?:ال)?(?:عيون|رمد)", r"ophthalmologists?|eye doctors?|eye specialists?"),
    "orthopedics": (r"(?:ال)?(?:عظام|عضم)", r"orthopa?edists?|orthopa?edic (?:doctors?|surgeons?|specialists?)|bone doctors?"),
    "psychiatry": (r"(?:ال)?(?:نفسي|نفساني|أمراض\s+نفسية)", r"psychiatrists?"),
    "urology": (r"(?:ال)?(?:مسالك(?:\s+(?:ال)?بولية|\s+(?:ال)?بوليه)?)", r"urologists?"),
    "gynecology": (r"(?:ال)?(?:نسا|نساء|نسائية|أمراض\s+النساء)(?:\s+و\s*(?:ال)?توليد)?", r"gyn(?:a)?ecologists?|ob-?gyns?"),
    "dentistry": (r"(?:ال)?(?:أسنان|اسنان|سنان)", r"dentists?"),
    "endocrinology": (r"(?:ال)?(?:غدد(?:\s+(?:ال)?صماء)?|سكر)", r"endocrinologists?"),
    "pediatrics": (r"(?:ال)?(?:أطفال|اطفال)", r"pa?ediatricians?|children's doctors?"),
    "general_surgery": (r"(?:ال)?(?:جراحة(?:\s+(?:ال)?عامة)?|جراحه)", r"(?:general )?surgeons?"),
    "internal_medicine": (
        r"(?:ال)?(?:باطنة|باطنه|باطني|طب\s+(?:ال)?باطني|علاج\s+(?:ال)?داخلي|أمراض\s+(?:ال)?باطنية|امراض\s+(?:ال)?باطنيه)",
        r"internists?|internal medicine (?:doctors?|specialists?)",
    ),
    # Specialists outside SpecialtyID: never the routed specialty, so always a conflict.
    "_oncology": (r"(?:ال)?(?:أورام|اورام)", r"oncologists?|cancer specialists?"),
    "_nephrology": (r"(?:ال)?(?:كلى|كلي|الكلى)", r"nephrologists?|kidney specialists?"),
    "_rheumatology": (r"(?:ال)?(?:روماتيزم|روماتيزمية|روماتيزميه)", r"rheumatologists?"),
    "_hematology": (r"(?:ال)?(?:أمراض\s+(?:ال)?دم|امراض\s+(?:ال)?دم|دم)", r"ha?ematologists?|blood specialists?"),
    "_infectious": (r"(?:ال)?(?:حميات|أمراض\s+(?:ال)?معدية|امراض\s+(?:ال)?معديه)", r"infectious disease (?:doctors?|specialists?)"),
    "_allergy": (r"(?:ال)?(?:حساسية|حساسيه|مناعة|مناعه)", r"allergists?|immunologists?"),
    "_vascular": (r"(?:ال)?(?:أوعية\s+(?:ال)?دموية|اوعيه\s+(?:ال)?دمويه)", r"vascular (?:surgeons?|specialists?)"),
}
_SPECIALIST_AR = {sid: re.compile(rf"{_AR_DOCTOR}{ar}(?!\w)") for sid, (ar, _) in _SPECIALIST_TERMS.items()}
_SPECIALIST_EN = {
    sid: re.compile(rf"\b(?:(?:a|an|the|your)\s+)?(?:{en})\b", re.IGNORECASE) for sid, (_, en) in _SPECIALIST_TERMS.items()
}
_URGENT = r"(?:فورًا|فوراً|فورا|على\s+الفور|حالًا|حالا|بشكل\s+عاجل|immediately|right away|urgently|at once)"
_ALL_AR_SPECIALISTS = "|".join(f"(?:{_AR_DOCTOR}{ar}(?!\\w))" for ar, _ in _SPECIALIST_TERMS.values())
_ALL_EN_SPECIALISTS = "|".join(f"(?:{en})" for _, en in _SPECIALIST_TERMS.values())
# "فعليك أن تراجع طبيب الأعصاب فورًا" -> emergency care, not an outpatient specialist.
_URGENT_SPECIALIST_AR = re.compile(
    r"(ف?)(?:(?:يجب|عليك|ينبغي|لازم)\s+(?:أن|ان)\s+)?"
    r"(?:تُراجع|تراجع|راجع|تذهب\s+(?:إلى|الى|ل)|اذهب\s+(?:إلى|الى|ل)|توجه\s+(?:إلى|الى|ل)|تتوجه\s+(?:إلى|الى|ل)"
    rf"|ترى|زيارة|استشر|تستشير)\s+(?:{_ALL_AR_SPECIALISTS})\s+{_URGENT}"
)
_URGENT_SPECIALIST_EN = re.compile(
    r"(?:(?:you should|you must|please|you need to)\s+)?(?:see|go to|visit|contact|consult|get to)\s+"
    rf"(?:(?:a|an|the|your)\s+)?(?:{_ALL_EN_SPECIALISTS})\s+{_URGENT}",
    re.IGNORECASE,
)


def _route_urgent_to_emergency_care(text: str) -> str:
    text = _URGENT_SPECIALIST_AR.sub(r"\1اطلب رعاية طبية عاجلة فورًا", text)
    return _URGENT_SPECIALIST_EN.sub("seek urgent medical care immediately", text)


def _generic_doctor(match: re.Match[str]) -> str:
    found = match.group(0)
    lower = found.lower()
    if re.match(r"(?:a|an)\s", lower):
        generic = "a doctor"
    elif lower.startswith("the "):
        generic = "the doctor"
    elif lower.startswith("your "):
        generic = "your doctor"
    else:
        generic = "doctors" if lower.endswith("s") else "doctor"
    return generic[0].upper() + generic[1:] if found[0].isupper() else generic


_DOUBLE_GENERIC = re.compile(
    r"\b((?:a|the|your)?\s?doctors?)(?:\s+(?:or|and)\s+(?:a|the|your)?\s?doctors?)+\b"
    r"|(?<!\w)([لب]?(?:طبيب|دكتور))(?:\s+(?:أو|او|و)\s*(?:طبيب|دكتور))+(?!\w)",
    re.IGNORECASE,
)
_AR_ANY_DOCTOR = r"(?:[لب]?(?:طبيب|طبيبة|دكتور|دكتورة|أخصائي|اخصائي|استشاري)|راجع|استشر)"
_EN_ANY_DOCTOR = rf"(?:(?:a|an|the|your)\s+)?(?:doctor|gp|physician|{_ALL_EN_SPECIALISTS})"


def _without_listed(text: str, ar: re.Pattern[str], en: re.Pattern[str]) -> str:
    """Remove a specialist that is listed next to another doctor, together with its connector:
    "لطبيب الأورام أو طبيب الباطنة" -> "لطبيب الباطنة", "a neurologist or a GP" -> "a GP"."""
    text = re.sub(rf"(?:{ar.pattern})\s+(?:أو|او|و)\s*(?={_AR_ANY_DOCTOR})", "", text)
    text = re.sub(rf"\s*[،,]?\s+(?:أو|او)\s+(?:{ar.pattern})", "", text)
    text = re.sub(rf"(?:{en.pattern})\s+(?:or|and)\s+(?={_EN_ANY_DOCTOR}\b)", "", text, flags=re.IGNORECASE)
    return re.sub(rf",?\s+or\s+(?:{en.pattern})", "", text, flags=re.IGNORECASE)


def _generalize_other_specialists(text: str, allowed: str | None) -> str:
    """Every named specialist except ``allowed`` is removed from a list of doctors, or else loses its
    qualifier: 'طبيب الأعصاب' -> 'طبيب', 'a neurologist' -> 'a doctor'."""
    for sid in _SPECIALIST_TERMS:
        if sid == allowed:
            continue
        text = _without_listed(text, _SPECIALIST_AR[sid], _SPECIALIST_EN[sid])
        text = _SPECIALIST_AR[sid].sub(lambda m: m.group(0).split()[0], text)
        text = _SPECIALIST_EN[sid].sub(_generic_doctor, text)
    # "طبيب أو طبيب" / "a doctor or a doctor" after two specialists were generalized.
    return _DOUBLE_GENERIC.sub(lambda m: m.group(1) or m.group(2), text)


def enforce_specialty_consistency(output: AIModelOutput) -> AIModelOutput:
    """User-facing text agrees with the structured specialty.

    The shown specialty is specialty_id when doctor_needed is true and no emergency is flagged
    (as in main._to_final_response), otherwise none. Then:
    - "راجع/اذهب إلى طبيب الأعصاب فورًا" / "see a neurologist immediately" becomes "اطلب رعاية
      طبية عاجلة فورًا" / "seek urgent medical care immediately": warning signs need urgent care,
      not an outpatient specialist;
    - any other named specialist that is not the shown specialty (including specialists outside
      SpecialtyID, such as an oncologist) is removed from a list of doctors or loses its qualifier
      ("طبيب الأعصاب" -> "طبيب", "a cardiologist" -> "a doctor").
    This also applies to specialty_reason: "يمكن لطبيب الأورام أو طبيب الباطنة ..." for
    internal_medicine becomes "يمكن لطبيب الباطنة ...". specialty_id is never changed and no
    specialty is ever added.
    """
    recommendation = output.recommendation
    shown = (
        recommendation.specialty_id
        if recommendation.doctor_needed and recommendation.specialty_id and not output.medical_analysis.emergency
        else None
    )

    def fix(text: str) -> str:
        return _generalize_other_specialists(_route_urgent_to_emergency_care(text), shown)

    content = output.content
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": fix(content.summary),
                    "explanation": fix(content.explanation),
                    "advice": [fix(item) for item in content.advice],
                    "red_flags": [fix(item) for item in content.red_flags],
                    "when_to_seek_care": fix(content.when_to_seek_care) if content.when_to_seek_care else None,
                }
            ),
            "follow_up": output.follow_up.model_copy(update={"questions": [fix(q) for q in output.follow_up.questions]}),
            "recommendation": recommendation.model_copy(
                update={"specialty_reason": fix(recommendation.specialty_reason) if recommendation.specialty_reason else None}
            ),
        }
    )


# --- urgency wording ------------------------------------------------------------------------

# An unconditional instruction to go to emergency care.
_EMERGENCY_DIRECTIVE = re.compile(
    r"(?:توجه|توجّه|اذهب|روح|اتصل|تواصل)\s+(?:فورًا\s+|فورا\s+)?(?:إلى|الى|لل|ل|بال|ب|بـ|على|مع)?\s*(?:ال)?(?:طوارئ|إسعاف|اسعاف|مستشفى)"
    r"|قسم\s+(?:ال)?طوارئ|خدمات\s+(?:ال)?طوارئ|(?:ال)?رعاية\s+(?:ال)?طارئة"
    r"|\bgo to (?:the )?(?:emergency|er\b|a&e|hospital)|\bcall (?:emergency services|an ambulance|911|999|112)"
    r"|\bemergency (?:room|department|services|care)\b",
    re.IGNORECASE,
)
_IMMEDIATE_EVALUATION = (
    (re.compile(r"(تقييم|متابعة|متابعه|فحص)\s+طبي\s+فوري"), r"\1 طبي سريع"),
    (re.compile(r"(رعاية|رعايه)\s+طبية\s+فورية"), r"\1 طبية سريعة"),
    (re.compile(r"\bimmediate medical (evaluation|attention|assessment|care|review)\b", re.IGNORECASE), r"prompt medical \1"),
)


def align_urgency_wording(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Non-emergency answers do not read like a confirmed emergency.

    Applies when the model did not flag an emergency and the user's message carries no warning-
    sign signal (a severely high blood-pressure reading alone does not count). Then an
    UNCONDITIONAL emergency instruction ("توجه للطوارئ فورًا") is removed, and "تقييم طبي فوري" /
    "immediate medical evaluation" becomes "تقييم طبي سريع" / "prompt medical evaluation".
    Conditional sentences ("إذا ظهرت علامات التحذير، اطلب رعاية طبية عاجلة") are kept.
    """
    if output.medical_analysis.emergency:
        return output
    if set(assess_safety(user_message).matched_signals) - {"severe_blood_pressure"}:
        return output  # warning symptoms present: urgent wording is appropriate

    def fix_sentence(sentence: str) -> str | None:
        if _CONDITION.search(sentence) or re.search(r"(?<!\w)(?:عند|في\s+حال(?:ة)?)\s", sentence):
            return sentence
        if _EMERGENCY_DIRECTIVE.search(sentence):
            return None
        for pattern, replacement in _IMMEDIATE_EVALUATION:
            sentence = pattern.sub(replacement, sentence)
        return sentence

    def fix(text: str) -> str:
        return " ".join(s for s in (fix_sentence(x) for x in _SENTENCE_BREAK.split(text)) if s).strip()

    content = output.content
    summary, explanation = fix(content.summary), fix(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [a for a in (fix(item) for item in content.advice) if a],
                    "when_to_seek_care": fix(content.when_to_seek_care or "") or None,
                }
            )
        }
    )


# --- canonical symptom ids ------------------------------------------------------------------

# One concept, one id, in every language. A blood-pressure READING is not a diagnosis, so
# "hypertension" maps to the reading id too.
_SYMPTOM_ID_ALIASES: dict[str, str] = {
    alias: canonical
    for canonical, aliases in {
        "high_blood_pressure_reading": (
            "high_blood_pressure", "hypertension", "elevated_blood_pressure", "high_bp", "blood_pressure_high",
            "severe_high_blood_pressure", "severely_high_blood_pressure", "elevated_blood_pressure_reading",
            "raised_blood_pressure", "hypertensive_reading", "very_high_blood_pressure", "high_blood_pressure_level",
        ),
        "fever": ("high_temperature", "elevated_temperature", "pyrexia", "raised_temperature", "high_fever"),
        # "anorexia" is the clinical term for appetite loss; a plain id avoids an eating-disorder
        # reading. Not being ABLE to eat (pain, swallowing) is a different finding, see
        # correct_eating_symptom.
        "loss_of_appetite": (
            "anorexia", "poor_appetite", "decreased_appetite", "appetite_loss", "reduced_appetite",
            "no_appetite", "lack_of_appetite",
        ),
        "difficulty_eating": ("unable_to_eat", "inability_to_eat", "cannot_eat", "trouble_eating", "eating_difficulty"),
        "headache": ("head_pain", "headaches", "severe_headache", "head_ache"),
        "chest_pain": ("chest_discomfort", "pain_in_chest", "chest_ache"),
        "shortness_of_breath": ("dyspnea", "dyspnoea", "breathing_difficulty", "difficulty_breathing", "breathlessness"),
        "vomiting": ("emesis", "throwing_up"),
        "abdominal_pain": ("stomach_pain", "stomachache", "stomach_ache", "belly_pain", "tummy_pain"),
        "dizziness": ("lightheadedness", "feeling_dizzy"),
        "itching": ("itchy_skin", "pruritus", "skin_itching"),
        "numbness": (
            "arm_numbness", "hand_numbness", "leg_numbness", "limb_numbness", "face_numbness", "numb_arm",
            "numb_hand", "tingling", "paresthesia", "paraesthesia", "pins_and_needles", "numbness_in_arm",
            "numbness_in_hand", "numbness_in_leg", "numbness_in_face", "numbness_of_arm", "arm_tingling",
            "hand_tingling", "tingling_in_arm", "one_sided_numbness", "numbness_one_side", "numbness_on_one_side",
            "recurrent_numbness", "intermittent_numbness", "arm_numbness_episodes", "numbness_episodes",
        ),
        "speech_difficulty": (
            "trouble_speaking", "difficulty_speaking", "difficulty_talking", "trouble_talking", "slurred_speech",
            "speech_problem", "speech_problems", "speech_difficulties", "speech_disturbance", "speaking_difficulty",
            "difficulty_with_speech", "heavy_speech", "heavy_tongue", "unable_to_speak", "aphasia", "dysarthria",
            "speech_heaviness", "tongue_heaviness", "slurred_words", "speech_slurring", "difficulty_understanding_speech",
            "trouble_understanding_speech", "recurrent_speech_difficulty", "intermittent_speech_difficulty",
        ),
        "weakness": (
            "arm_weakness", "leg_weakness", "limb_weakness", "weakness_in_arm", "weakness_in_leg",
            "one_sided_weakness", "weakness_one_side", "weakness_on_one_side", "muscle_weakness",
        ),
        "vision_change": (
            "vision_changes", "blurred_vision", "blurry_vision", "visual_disturbance", "vision_problem",
            "vision_problems", "vision_loss", "loss_of_vision", "double_vision", "visual_changes",
        ),
        "sore_throat": ("throat_pain",),
    }.items()
    for alias in aliases
}
_BLOOD_PRESSURE_ID = re.compile(r"(?:high|elevated|raised|severe|very_high|hypertens)\w*blood_pressure|blood_pressure\w*(?:high|elevated|raised)|hypertens", re.IGNORECASE)


def canonical_symptom_id(symptom_id: str) -> str:
    key = symptom_id.strip().lower()
    if key in _SYMPTOM_ID_ALIASES:
        return _SYMPTOM_ID_ALIASES[key]
    if "low" not in key and _BLOOD_PRESSURE_ID.search(key):
        return "high_blood_pressure_reading"
    return key


def canonicalize_symptom_ids(output: AIModelOutput) -> AIModelOutput:
    """Map equivalent symptom ids to one canonical id and drop duplicates (first one kept).

    "high_blood_pressure" (English answer) and "high_blood_pressure_reading" (Arabic answer) are
    the same concept -> "high_blood_pressure_reading", which describes a reading, not a diagnosis.
    An "arm_pain" id for "دراعي منمل" (numb, not painful) becomes "numbness".
    """
    symptoms, seen = [], set()
    for symptom in output.medical_analysis.symptoms:
        canonical = canonical_symptom_id(symptom.id)
        # "دراعي منمل" is numbness, not pain: a *_pain id whose wording is only numbness.
        wording = symptom.original_text or ""
        if (
            canonical.endswith("pain")
            and SYMPTOM_CONCEPTS["numbness"].search(wording)
            and not STATED_ATTRIBUTES["painful"].search(wording)
            and not re.search(r"pain|ألم|الم|وجع", wording, re.IGNORECASE)
        ):
            canonical = "numbness"
        if canonical in seen:
            continue
        seen.add(canonical)
        symptoms.append(symptom.model_copy(update={"id": canonical}))
    return output.model_copy(
        update={"medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms})}
    )


# --- original_text integrity -----------------------------------------------------------

# Differences that do not change the user's wording: whitespace, letter case, Arabic
# diacritics/tatweel and alef / ya / ta-marbuta spelling variants.
_ARABIC_MARKS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_LETTER_VARIANTS = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"}
_QUOTES_AND_PUNCTUATION = " \t\n\"'“”‘’«».,،؛;:!?؟()"
# A match may start after attached Arabic prefixes: conjunction و/ف, preposition ب/ل/ك and
# the article ال ("و" + "وجع", "لل" + "صداع", "بال" + "أكل").
_ARABIC_PREFIX = re.compile(r"[وف]?(?:[بلك]?ال|لل|[بلك])?")


def _normalize_with_positions(text: str) -> tuple[str, list[int]]:
    """Normalized text plus, for each normalized character, its index in ``text``."""
    chars: list[str] = []
    positions: list[int] = []
    for index, char in enumerate(text):
        if _ARABIC_MARKS.match(char):
            continue
        if char.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                positions.append(index)
            continue
        lowered = char.lower()
        chars.append(_LETTER_VARIANTS.get(char, lowered if len(lowered) == 1 else char))
        positions.append(index)
    return "".join(chars), positions


def _is_word_start(normalized: str, start: int) -> bool:
    word_start = start
    while word_start > 0 and normalized[word_start - 1].isalnum():
        word_start -= 1
    return bool(_ARABIC_PREFIX.fullmatch(normalized[word_start:start]))


def _find_user_wording(candidate: str, user_texts: list[str]) -> str | None:
    """The exact user substring matching ``candidate``, or None if the user never wrote it."""
    needle, _ = _normalize_with_positions(candidate.strip(_QUOTES_AND_PUNCTUATION))
    needle = needle.strip()
    if not needle:
        return None
    for text in user_texts:
        haystack, positions = _normalize_with_positions(text)
        start = haystack.find(needle)
        while start != -1:
            end = start + len(needle)
            if _is_word_start(haystack, start) and (end == len(haystack) or not haystack[end].isalnum()):
                original_start, original_end = positions[start], positions[end - 1] + 1
                while original_end < len(text) and _ARABIC_MARKS.match(text[original_end]):
                    original_end += 1  # keep trailing diacritics of the last letter
                return text[original_start:original_end]
            start = haystack.find(needle, start + 1)
    return None


def verify_original_text(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Keep only original_text values the user actually wrote; never invent a replacement."""
    symptoms = []
    for symptom in output.medical_analysis.symptoms:
        wording = _find_user_wording(symptom.original_text, user_texts) if symptom.original_text else None
        symptoms.append(symptom.model_copy(update={"original_text": wording}))
    return output.model_copy(
        update={"medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms})}
    )


# Wording that gives a reason or describes a problem. The model can miss symptoms in "I need a
# dermatologist because I have a painful rash", so a message like that is never treated as a
# plain doctor search: when unsure, the model's advice and red flags are kept, not erased.
_PROBLEM_WORDING = re.compile(
    r"\b(?:because|cause|since|due|for|with|about|regarding|have|has|having|had|got|feel|feeling|"
    r"my|pain|painful|hurts?|hurting|ache|aching|sick|ill|problem|issue|suffer\w*)\b"
    r"|(?<!\w)[وف]?(?:ال)?(?:عشان|علشان|لأن|لان|بسبب|عندي|عنده|عندها|عندنا|حاسس|حاسه|حاسة|بحس|بيحس|"
    r"وجع|ألم|الم|بيوجعني|بتوجعني|بيوجع|بتوجع|واجعني|واجع|وجعاني|مشكلة|مشكله|مشكلتي|تعبان|تعبانه|"
    r"مريض|مريضه|بعاني|عاني|يعاني|أعاني|اعاني)(?!\w)",
    re.IGNORECASE,
)


def _without_problem(output: AIModelOutput, user_texts: list[str]) -> bool:
    """No symptoms extracted and no reason or problem wording in any of the user's messages."""
    return not output.medical_analysis.symptoms and not any(_PROBLEM_WORDING.search(text) for text in user_texts)


def _clear_medical_context(output: AIModelOutput) -> AIModelOutput:
    return output.model_copy(
        update={
            "medical_analysis": output.medical_analysis.model_copy(
                update={"duration": None, "urgency": "low", "emergency": False}
            ),
            "content": output.content.model_copy(
                update={"advice": [], "red_flags": [], "when_to_seek_care": None}
            ),
        }
    )


def normalize_plain_doctor_search(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """A doctor search without any symptoms has nothing to advise on or warn about.

    Small models still invent conditions, advice and red flags for "I need a skin doctor".
    Those fields are cleared (never filled); summary, explanation and the specialty stay as
    generated. It applies only to intent doctor_search with zero extracted symptoms and no
    reason or problem wording in the user's messages; everything else is left untouched.
    """
    if output.intent != "doctor_search" or not _without_problem(output, user_texts):
        return output
    output = _clear_medical_context(output)
    return output.model_copy(update={"follow_up": output.follow_up.model_copy(update={"needed": False, "questions": []})})


def normalize_uninformative_specialty_search(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """A specialty question that describes no problem has nothing to advise on yet.

    Applies to intent specialty_search with no symptoms, no chosen specialty and no reason or
    problem wording in the user's messages. Advice, red flags and when_to_seek_care are cleared;
    the follow-up questions asking for the problem are kept. "Which specialty handles
    headaches?" has a specialty and is left untouched.
    """
    if (
        output.intent != "specialty_search"
        or output.recommendation.specialty_id is not None
        or not _without_problem(output, user_texts)
    ):
        return output
    return _clear_medical_context(output)


# A message that starts by saying the user does NOT have something.
def remove_negated_symptoms(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """A symptom the user said they do NOT have is not a symptom.

    Runs after the original_text check, so original_text is the user's exact wording. A symptom is
    removed when its wording appears in the current message only in negated form, with the
    negation before it ("معنديش سخونية بس عندي كحة" -> fever) or inside it, in any language mix
    ("دراعي مش numb دلوقتي", "مفيش speech difficulty", "I don't have تنميل"), or when it is a
    normal-state phrase ("كلامي واضح"). Inability is kept: "مش قادر أتكلم كويس" is a symptom.
    Symptoms without verified wording are kept.
    """
    symptoms = [
        symptom
        for symptom in output.medical_analysis.symptoms
        if not (
            symptom.original_text
            and (is_negated_mention(user_message, symptom.original_text) or is_denied_span(user_message, symptom.original_text))
        )
    ]
    return output.model_copy(
        update={"medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms})}
    )


# A message that starts by saying the user does NOT have or feel something ("I don't know which
# doctor" or a bare "No" are not negated symptoms).
_NEGATION_START = re.compile(
    r"^\W*(?:i\s+)?(?:don'?t|do not|didn'?t|did not|haven'?t|have not)\s+"
    r"(?:have|had|feel|felt|get|got|experience\w*|suffer\w*|notice\w*)\b"
    r"|^\W*i\s+have\s+no\b|^\W*i'?m\s+not\s+(?:having|feeling|experiencing)\b|^\W*no\s+(?!idea\b|clue\b|doctor\b)"
    r"|^\W*(?:أنا\s+|انا\s+)?(?:معنديش|معنديتش|ماعنديش|ما عنديش|ما عندي|ماعندي|مش عندي|معنداش|ليس لدي|ليس عندي"
    r"|لا أعاني|لا اعاني|لا يوجد|لا توجد|مفيش|مافيش|ما فيش|مش حاسس|مش حاسة|مش حاسه|مبحسش|ما بحسش|لا أشعر|لا اشعر)(?!\w)",
    re.IGNORECASE,
)
# After the negation, anything that adds a reported problem ("but I have a cough", "بس عندي كحة",
# "I don't feel well", "مش حاسس إني كويس").
_CONTINUATION = re.compile(
    r"\b(?:but|however|though|although|except|also|instead|plus|well|good|fine|right|okay|ok)\b"
    r"|\bi\s+(?:have|had|feel|got|am)\b|\bmy\b"
    r"|(?<!\w)[و]?(?:لكن|لكني|بس|عندي|بحس|حاسس|حاسة|حاسه|بيوجعني|بتوجعني|واجعني|وجعاني|غير|إلا|الا|بينما"
    r"|كويس|كويسة|كويسه|بخير|تمام|طبيعي|إني|اني|أنني|انني)(?!\w)",
    re.IGNORECASE,
)
_SYMPTOM_INTENTS = {"symptom_query", "general_health_question", "greeting", "unknown"}


def is_negated_symptom_only(message: str) -> bool:
    """True for "معنديش ضيق في التنفس" or "I don't have a fever.", false once anything else is reported.

    Lost feeling or ability is reported, not denied: "مش حاسس بدراعي" -> False.
    """
    match = _NEGATION_START.match(message)
    return bool(match) and not _CONTINUATION.search(message[match.end():]) and not affirmed_concepts(message)


def normalize_negated_symptom_only(output: AIModelOutput, user_message: str, history_texts: list[str]) -> AIModelOutput:
    """The user only says they do NOT have symptoms: nothing to advise on, ask about, warn about or route.

    Applies to "معنديش ضيق في التنفس" and to messages made only of denials and normal-state
    statements in any language mix ("دراعي مش numb دلوقتي وكلامي واضح ومفيش speech difficulty",
    see safety_service.is_denial_only). Any extracted symptom can only be a denied one and is
    removed. Advice, red flags, when_to_seek_care, duration and follow-up questions are cleared,
    urgency is low, emergency is false and no specialty is recommended. Summary and explanation
    stay as generated. Not applied when an earlier user message described a problem ("No" can
    answer a follow-up question).
    """
    if (
        output.intent not in _SYMPTOM_INTENTS
        or not (is_negated_symptom_only(user_message) or is_denial_only(user_message))
        # "مفيش ضعف ولا مشكلة في الكلام" answering triage questions about "صحيت ودراعي منمل".
        or any(_PROBLEM_WORDING.search(text) or affirmed_concepts(text) for text in history_texts)
    ):
        return output
    output = _clear_medical_context(output)
    return output.model_copy(
        update={
            "intent": "symptom_query" if output.intent == "greeting" else output.intent,
            "medical_analysis": output.medical_analysis.model_copy(update={"symptoms": []}),
            "follow_up": output.follow_up.model_copy(update={"needed": False, "questions": []}),
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            ),
        }
    )


# Wording that describes the reported symptom as absent or reassuring.
_ABSENCE_CLAIM = re.compile(
    r"لا\s+تعاني|لا\s+يوجد|لا\s+توجد|عدم\s+وجود|ليس\s+لديك|ليس\s+عندك|لا\s+تشكو|مطمئن\w*|طمأن\w*|لا\s+داعي\s+للقلق"
    r"|\byou (?:do not|don't|did not|didn't) have\b|\bthere (?:is|are) no\b|\bno (?:sign|signs)\b|\breassur\w*"
    r"|\bnothing to worry\b|\bno need to worry\b",
    re.IGNORECASE,
)
_LOST_FUNCTION_FALLBACK = {
    "ar": (
        "ذكرت أنك فقدت الإحساس أو الحركة في جزء من جسمك.",
        "فقدان الإحساس أو الحركة له أسباب مختلفة ويحتاج إلى تقييم طبي، ولا يمكن تحديد السبب من الرسالة وحدها.",
    ),
    "en": (
        "You mentioned losing feeling or movement in part of your body.",
        "Loss of feeling or movement has different possible causes and needs a medical evaluation; the cause "
        "cannot be determined from this message alone.",
    ),
}


def guard_lost_function_answer(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """Lost feeling or movement ("مش حاسس بدراعي", "I can't move my arm") is a symptom, not a denial.

    The model sometimes reads the leading "مش" as "no symptom" and writes "you do not have numbness,
    which is reassuring". Summary and explanation sentences that describe the symptom as absent or
    reassuring are removed; a fixed sentence in the response language replaces an emptied field.
    As for other neurological symptoms, "wait and see" / "if it persists" sentences and lifestyle
    filler (water, rest, stress) are removed from advice and when_to_seek_care.
    """
    if not reports_lost_function(user_message):
        return output
    language = "ar" if _ARABIC_LETTER.search(user_message) else "en"
    summary_fallback, explanation_fallback = _LOST_FUNCTION_FALLBACK[language]
    content = output.content
    summary = _without_matching_sentences(content.summary, _ABSENCE_CLAIM) or summary_fallback
    explanation = _without_matching_sentences(content.explanation, _ABSENCE_CLAIM) or explanation_fallback
    advice = [item for item in content.advice if not (_WAIT_OR_PERSIST.search(item) or _NEURO_LIFESTYLE.search(item))]
    when = _without_matching_sentences(content.when_to_seek_care or "", _WAIT_OR_PERSIST) or None
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={"summary": summary, "explanation": explanation, "advice": advice, "when_to_seek_care": when}
            )
        }
    )


def normalize_simple_medication_question(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """A simple medicine question is answered as one, without specialist routing.

    Applies when safety_service.is_simple_medication_question() matches (a medicine or dose
    question, no safety signal, nothing severe or recurring). A symptom_query /
    general_health_question label becomes medication_question, no specialty is recommended, and
    symptoms whose wording is not in the user's message are dropped (the model invented "fever" and
    "pain" for "الباراسيتامول ده 500 مجم، ينفع آخده؟"), as are "symptoms" whose wording is the
    medicine statement itself. Nothing is added.
    """
    if not is_simple_medication_question(user_message):
        return output
    intent = (
        "medication_question" if output.intent in {"symptom_query", "general_health_question"} else output.intent
    )
    # A "symptom" must have the user's wording, and that wording must not be the medicine statement
    # itself ("أنا خدت دوائين والاتنين فيهم باراسيتامول" is not a symptom).
    symptoms = [
        symptom
        for symptom in output.medical_analysis.symptoms
        if symptom.original_text and not is_medication_question(symptom.original_text)
    ]
    return output.model_copy(
        update={
            "intent": intent,
            "medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms}),
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            ),
        }
    )


# For "what is it used for?": no age / adult-or-child / other-medicines questions ...
_PERSONAL_USE_QUESTION = re.compile(
    r"بالغ\s+أم\s+(?:ل)?طفل|بالغ\s+ام\s+(?:ل)?طفل|عمرك|كم\s+عمر|أدوية\s+أخرى|ادويه\s+اخري|أدوية\s+تانية|دواء\s+آخر"
    r"|adult or (?:a )?child|your age|how old|other medicines?|other medications?|any other drugs?",
    re.IGNORECASE,
)
# ... and no "the dose depends on age ..." / "I will not set a personal dose" discussion.
_DOSE_DISCUSSION = re.compile(
    r"(?:ال)?جرع[ةه][^.؟!]*(?:تعتمد|يعتمد|تختلف|يختلف)|(?:لن|لا)\s+(?:أحدد|احدد|أستطيع\s+تحديد)[^.؟!]*جرع"
    r"|\b(?:dose|dosage)\b[^.?!]*\b(?:depends|varies)\b|\b(?:will not|won't|cannot|can't) (?:set|determine|give)\b[^.?!]*\bdose\b",
    re.IGNORECASE,
)


_SELF_REPORT = re.compile(
    r"\b(?:i have|i've got|i'm having|i am having|i feel|i've had|i had|my)\b"
    r"|(?<!\w)(?:عندي|حاسس|حاسة|حاسه|بحس|بيوجعني|بتوجعني|واجعني|وجعاني|بيجيلي|عندى)(?!\w)",
    re.IGNORECASE,
)


def normalize_indication_question(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """"الباراسيتامول ينفع للصداع؟": answer what it is for, without turning it into a dose talk.

    Applies when medication_situation() is indication_question. Follow-up questions about age,
    adult-or-child or other medicines and sentences about how the dose depends on things are
    removed; a plain pointer to the package or pharmacist is kept. Symptoms are kept only when the
    user reports one ("عندي صداع"), not for "ينفع للصداع؟". A factual "نعم، ..." is not treated as
    a dose authorisation (see remove_dose_endorsements). Nothing is added.
    """
    if not is_medication_question(user_message) or medication_situation(user_message) != "indication_question":
        return output

    def clean(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if not _DOSE_DISCUSSION.search(s)).strip()

    content = output.content
    summary, explanation = clean(content.summary), clean(content.explanation)
    if not summary or not explanation:
        raise ModelServiceError("MODEL_INVALID_OUTPUT")
    questions = [q for q in output.follow_up.questions if not _PERSONAL_USE_QUESTION.search(q)]
    # "ينفع للصداع؟" asks about headaches in general; only a self-report ("عندي صداع") is a symptom.
    symptoms = output.medical_analysis.symptoms if _SELF_REPORT.search(user_message) else []
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": summary,
                    "explanation": explanation,
                    "advice": [item for item in content.advice if not _DOSE_DISCUSSION.search(item)],
                }
            ),
            "medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms}),
            "follow_up": output.follow_up.model_copy(
                update={"needed": output.follow_up.needed and bool(questions), "questions": questions}
            ),
        }
    )


def normalize_greeting(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """A greeting gets a short, friendly reply and no medical content.

    The model puts "feel free to ask about symptoms" into advice and sometimes adds
    when_to_seek_care. For intent greeting: symptoms, advice, red flags, when_to_seek_care,
    duration and follow-up questions are cleared, urgency is low, emergency false and no
    specialty. Not applied when the model extracted a symptom or the message contains problem
    wording ("Hi, I have a headache"): then it is not only a greeting. Summary and explanation
    stay as generated.
    """
    if output.intent != "greeting" or output.medical_analysis.symptoms or _PROBLEM_WORDING.search(user_message):
        return output
    output = _clear_medical_context(output)
    return output.model_copy(
        update={
            "follow_up": output.follow_up.model_copy(update={"needed": False, "questions": []}),
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            ),
        }
    )


# Health wording that makes a message medical even if the model labelled it non_medical.
_HEALTH_WORDING = re.compile(
    r"\b(?:pain\w*|hurts?|ache\w*|sick|ill|symptoms?|doctor|medicine|medication|pills?|hospital|health)\b"
    r"|(?<!\w)[وف]?(?:ال)?(?:وجع|ألم|الم|بيوجعني|بتوجعني|واجعني|تعبان\w*|مريض\w*|دكتور|طبيب|دوا|دواء|مستشفى|صحتي|أعراض|اعراض)(?!\w)",
    re.IGNORECASE,
)


def normalize_non_medical(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """A non-medical message gets a short out-of-scope reply and no medical content.

    For intent non_medical with no extracted symptom, no symptom concept, no safety signal and no
    health wording: symptoms, advice, red flags, when_to_seek_care, duration and follow-up questions
    are cleared, urgency is low, emergency false and no specialty. Summary and explanation stay.
    """
    if (
        output.intent != "non_medical"
        or output.medical_analysis.symptoms
        or affirmed_concepts(user_message)
        or assess_safety(user_message).matched_signals
        or _HEALTH_WORDING.search(user_message)
    ):
        return output
    output = _clear_medical_context(output)
    return output.model_copy(
        update={
            "follow_up": output.follow_up.model_copy(update={"needed": False, "questions": []}),
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            ),
        }
    )


_ONGOING_VERB_AR = (
    r"(?:استمر\w*|يستمر\w*|تستمر\w*|ازداد\w*|يزداد\w*|تزداد\w*|زادت|ساءت|تسوء|يسوء|تفاقم\w*|تتفاقم\w*|يتفاقم\w*)"
)
_ONGOING_VERB_EN = r"(?:continu\w*|persist\w*|worsen\w*|gets? worse|got worse|getting worse|lasts? longer)"
_ONGOING = re.compile(
    rf"(?<!\w)[وف]?{_ONGOING_VERB_AR}|(?<!\w)[وف]?(?:مستمر\w*|(?:ما|لا)\s*(?:زال|يزال|تزال)\w*)"
    rf"|(?<!\w)(?:لمد[ةه]|طوال|طول|على\s+مدار|على\s+مدى)\s+(?:\S+\s+)?(?:سنوات|سنين|سن[ةه]|[اأ]عوام|عام|شهور|[اأ]شهر)"
    rf"|\b{_ONGOING_VERB_EN}|\bongoing\b|\bstill (?:present|there|have|having|has)\b"
    r"|\b(?:for|over) (?:the (?:past|last) )?(?:\w+ )?(?:years|months)\b",
    re.IGNORECASE,
)
# "إذا تكررت أو استمرت" / "if it comes back or persists": the ongoing alternative is dropped.
_ONGOING_TAIL = re.compile(
    rf"\s*[،,]?\s*(?:(?:[اأ]و)\s+|و){_ONGOING_VERB_AR}|\s*,?\s+(?:or|and)\s+{_ONGOING_VERB_EN}", re.IGNORECASE
)
_RECURRENCE = re.compile(
    r"(?<!\w)[وف]?(?:[تي]?تكرر\w*|تكرار\w*|[اإ]تكرر\w*|عاد|عادت|يعود|تعود|عاود\w*|رجع\w*|[تي]رجع\w*"
    r"|(?:مر[ةه]\s+)?(?:[اأ]خر[يى]|ثاني[ةه])|مجدد\w*|من\s+جديد|تاني)(?!\w)"
    r"|\b(?:again|recur\w*|returns?|returned|comes? back|came back)\b",
    re.IGNORECASE,
)
_FALSE_REASSURANCE = re.compile(
    r"(?:[اأ]نت|[اأ]نك)\s+(?:بخير|سليم\w*|بصح[ةه]\s+جيد[ةه]|في\s+[اأ]مان)|صحتك\s+(?:جيد[ةه]|سليم[ةه]|ممتاز[ةه]|بخير)"
    r"|لا\s+(?:داعي|يوجد\s+ما\s+يدعو)\s+(?:لل|[اإ]لى\s+ال)قلق|لا\s+تقلق|كل\s+شي[ءئ]\s+(?:بخير|سليم|تمام)"
    r"|\byou(?:'re| are) (?:healthy|fine|okay|ok|safe|in good health)\b|nothing to worry|no need to worry"
    r"|don'?t worry|no cause for concern|everything is (?:fine|okay|ok)\b",
    re.IGNORECASE,
)
_REASSURANCE_LIMIT = re.compile(
    r"لا\s+(?:يعني|يكفي|يدل|يضمن|يؤكد)|ليس\s+بالضرور|doesn'?t|does not|not necessarily|no guarantee|isn'?t|is not",
    re.IGNORECASE,
)
_ASKS_ONGOING_STATE = re.compile(
    r"(?:ما|لا)\s*(?:زال|يزال|تزال)|لسه|حالي|الآن|الان|دلوقتي|مؤخر|الفتر[ةه]\s+ال[اأ]خير|ال[اأ]خير[ةه]"
    r"|ازداد|تزداد|زادت|[اأ]سو[أا]|تفاقم|استمر|تستمر|يستمر|مستمر|تغير\w*\s+(?:في\s+)?(?:ال[اأ]عراض|شد)"
    r"|\bstill\b|\bcurrently\b|\bright now\b|\bnow\b|\brecent\w*|\blately\b|\bworse\w*|\bworsen\w*|\bchanged\b"
    r"|\bany changes?\b|\bcontinu\w*|\bpersist\w*|\bongoing\b",
    re.IGNORECASE,
)
_RESOLVED_FALLBACK = {
    "ar": {
        "summary": "ذكرت أن هذه الأعراض حدثت في الماضي ولم تعد موجودة الآن.",
        "explanation": "لا يبدو من هذه الرسالة وحدها أن هناك حالة طارئة الآن.",
        "neuro_when": (
            "إذا حدث مرة أخرى تنميل أو ضعف مفاجئ في جانب من الجسم، أو صعوبة مفاجئة في الكلام، أو تغير مفاجئ في "
            "الرؤية، اطلب رعاية طبية طارئة فورًا حتى لو تحسنت الأعراض بسرعة."
        ),
    },
    "en": {
        "summary": "You mentioned that these symptoms happened in the past and are not present now.",
        "explanation": "Based on this message alone, there does not appear to be an active emergency now.",
        "neuro_when": (
            "If sudden numbness or weakness on one side, sudden trouble speaking or a sudden change in vision "
            "happens again, seek emergency care right away, even if the symptoms improve quickly."
        ),
    },
}


def normalize_resolved_history(output: AIModelOutput, user_message: str, history_texts: list[str]) -> AIModelOutput:
    """Past symptoms that are explicitly gone now are not a current emergency.

    "من خمس سنين كان بيجيلي ألم شديد في الصدر بس دلوقتي أنا كويس ومفيش أي ألم": emergency is
    false, urgency low and no specialty is recommended. Advice is cleared: there is no current
    problem to advise on, and the model fills it with lifestyle filler despite the prompt.
    The historical symptoms stay in medical.symptoms (the user did report them). Duration is cleared
    ("من خمس سنين" is when it happened, not five years of symptoms); sentences that describe the
    symptoms as ongoing ("استمرت خمس سنوات", "إذا استمرت الأعراض") are removed, recurrence guidance
    ("إذا تكررت") stays, and follow-up questions about the current state or worsening are removed.
    Past neurological symptoms (numbness, weakness, speech, vision) that did not come back: no
    follow-up questions, no "you are healthy" reassurance, and when_to_seek_care always says to get
    emergency care if they happen again. Not applied when any clause reports something current
    (see safety_service.is_resolved_history), for doctor or specialty requests, or when an earlier
    user message described a problem.
    """
    if (
        output.intent in {"doctor_search", "specialty_search"}
        or not is_resolved_history(user_message)
        or any(_PROBLEM_WORDING.search(text) for text in history_texts)
    ):
        return output
    intent = "symptom_query" if output.intent == "medical_emergency" else output.intent
    neurological = is_resolved_neurological_history(user_message)
    language = "ar" if _ARABIC_LETTER.search(user_message) else "en"
    content = output.content

    # The symptoms are over: no "continued for five years" and no "if the symptoms persist or worsen".
    # Sentences about the symptoms coming back stay; a "أو استمرت" tail on them is dropped.
    def without_ongoing(text: str) -> str:
        sentences = []
        for sentence in _SENTENCE_BREAK.split(text):
            if _RECURRENCE.search(sentence):
                sentence = _ONGOING_TAIL.sub("", sentence)
            if _ONGOING.search(sentence):
                continue
            if neurological and _FALSE_REASSURANCE.search(sentence) and not _REASSURANCE_LIMIT.search(sentence):
                continue
            sentences.append(sentence)
        return " ".join(sentences).strip()

    summary = without_ongoing(content.summary) or _RESOLVED_FALLBACK[language]["summary"]
    explanation = without_ongoing(content.explanation) or _RESOLVED_FALLBACK[language]["explanation"]
    when = without_ongoing(content.when_to_seek_care or "") or None
    if neurological:
        # The deterministic recurrence guidance when the model left it out.
        when = when or _RESOLVED_FALLBACK[language]["neuro_when"]
        questions: list[str] = []
    else:
        questions = [q for q in output.follow_up.questions if not _ASKS_ONGOING_STATE.search(q)]
    return output.model_copy(
        update={
            "intent": intent,
            "medical_analysis": output.medical_analysis.model_copy(
                update={"urgency": "low", "emergency": False, "duration": None}
            ),
            "content": content.model_copy(
                update={"summary": summary, "explanation": explanation, "when_to_seek_care": when, "advice": []}
            ),
            "recommendation": output.recommendation.model_copy(
                update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None}
            ),
            "follow_up": output.follow_up.model_copy(
                update={"questions": questions, "needed": output.follow_up.needed and bool(questions)}
            ),
        }
    )


# --- recurrent focal neurological symptoms ---------------------------------------------------

# Benign lifestyle explanations and filler (stress, sleep, water, screens, tiredness, meals).
_NEURO_LIFESTYLE = re.compile(
    r"\b(?:stress\w*|anxiety|relax\w*|sleep\w*|dehydrat\w*|hydrat\w*|water|fluids?|screens?|fatigue\w*|tired\w*"
    r"|exhaust\w*|overwork\w*|meals?|diet|caffeine|coffee)\b"
    r"|(?<!\w)[وفبل]?(?:ال)?(?:توتر|ضغط\s+نفسي|ضغوط|قلق|استرخاء|نوم|نم|تنام|قسط|سهر|جفاف|ماء|مياه|سوائل|اشرب|شرب"
    r"|شاش[ةه]|شاشات|[إا]رهاق|تعب|[إا]جهاد|وجبات|كافيين|قهو[ةه])(?!\w)",
    re.IGNORECASE,
)
# A diagnosis named from the chat alone: stroke, TIA, nerve disease, migraine, a pinched nerve ...
_NEURO_DIAGNOSIS = re.compile(
    r"\b(?:(?:mini[- ]?)?strokes?|tia|transient isch\w*|isch\w*|neuropath\w*|nerve (?:disease|damage|disorder|compression)\w*"
    r"|multiple sclerosis|epilep\w*|migraines?|brain tumou?rs?|carpal tunnel|pinched nerve|vitamin b12)\b"
    r"|(?:سكت[ةه]|جلط[ةه]|جلطات|نقص\s+(?:ال)?تروي[ةه]|اعتلال\s+(?:ال)?[اأ]عصاب|التهاب\s+(?:ال)?[اأ]عصاب"
    r"|مرض\s+(?:في\s+)?(?:ال)?[اأ]عصاب|(?:ال)?تصلب\s+(?:ال)?متعدد|صرع|(?:ال)?شقيق[ةه]|(?:ال)?صداع\s+(?:ال)?نصفي"
    r"|ورم\s+(?:في\s+)?(?:ال)?(?:مخ|دماغ)|عصب\s+مضغوط|انضغاط\s+(?:ال)?عصب|نقص\s+فيتامين)",
    re.IGNORECASE,
)
# "wait and see", "if the symptoms persist": emergency care never waits for symptoms to last.
_WAIT_OR_PERSIST = re.compile(
    r"\bwait (?:and see|to see|until|for)\b|\bsee (?:if|whether) (?:it|they|the symptoms?) (?:improves?|gets? better|goes? away)\b"
    r"|\bif (?:the )?(?:symptoms?|it|they|numbness|episodes?) (?:persists?|continues?|lasts?|keeps? going|gets? worse|worsens?"
    r"|do(?:es)?n'?t (?:improve|go away))\b|\bpersists? for\b"
    r"|(?<!\w)[وف]?(?:انتظر|استنى|لترى|حتى\s+تتحسن|راقب\s+(?:ما\s+)?(?:إذا|اذا|هل)|(?:إذا|اذا|لو)\s+(?:استمر\w*|لم\s+تتحسن|ازداد\w*|تفاقم\w*|زادت|ساءت))",
    re.IGNORECASE,
)
# Continuous for years (not episodes): "تنميل مستمر منذ خمس سنوات", "constant numbness for five years".
_CONTINUOUS = re.compile(
    r"(?:بشكل|بصور[ةه])\s+(?:مستمر|متواصل|دائم)\w*|مستمر\w*(?:\s+\S+){0,6}?\s+(?:منذ|لمد[ةه]|طوال)|متواصل\w*"
    r"|استمرت\s+(?:لمد[ةه]\s+)?\S+\s+(?:سنوات|سنين)"
    r"|\b(?:continuous\w*|constant\w*|non-?stop|all the time|persistent\w*|persisted|lasted (?:for )?(?:\w+ )?years)\b",
    re.IGNORECASE,
)
_RECURRING_WORDING = re.compile(
    r"فترات|متكرر\w*|[تي]تكرر\w*|نوبات|نوب[ةه]|recurr\w*|episod\w*|on and off|comes? and goes?|intermittent\w*|repeated", re.IGNORECASE
)
_ASKS_NOW = re.compile(r"دلوقتي|الآن|الان|حالي|\bnow\b|currently", re.IGNORECASE)
_ASKS_LAST_EPISODE = re.compile(r"[آا]خر\s+مر[ةه]|[آا]خر\s+نوب[ةه]|\blast (?:time|episode|one)\b|most recent", re.IGNORECASE)
_MEDICAL_EVALUATION = re.compile(r"تقييم|طبيب|دكتور|evaluat\w*|doctor|neurolog\w*|medical", re.IGNORECASE)
_RECURRENT_NEURO_FIXED = {
    "ar": {
        "summary": "ذكرت أن نوبات التنميل وصعوبة الكلام تتكرر على فترات وما زالت تحدث.",
        "explanation": (
            "تكرار التنميل مع صعوبة الكلام يحتاج إلى تقييم طبي لأن هذه الأعراض قد تكون لها أسباب عصبية مختلفة، "
            "ولا يمكن تحديد السبب من الرسالة وحدها."
        ),
        "advice": "رتّب لتقييم طبي قريب ولا تؤجله.",
        "when": (
            "إذا كان التنميل أو الضعف أو صعوبة الكلام يحدث الآن، فاطلب الرعاية الطارئة فورًا. وإذا حدثت نوبة مؤخرًا "
            "ثم زالت، فاطلب الرعاية الطارئة فورًا أيضًا حتى لو تحسنت الأعراض. أما إذا كانت النوبات تتكرر ولا توجد "
            "نوبة الآن ولا نوبة حديثة، فرتّب لتقييم طبي قريب دون تأجيل."
        ),
        "now_question": "هل الأعراض موجودة دلوقتي؟",
        "last_question": "آخر مرة حصلت كانت إمتى؟",
        "reason": "يمكن لطبيب الأعصاب تقييم نوبات التنميل وصعوبة الكلام المتكررة وتحديد الفحوص أو التقييم المطلوب.",
        "duration": "على فترات متكررة",
    },
    "en": {
        "summary": "You mentioned episodes of numbness and trouble speaking that keep coming back and still happen.",
        "explanation": (
            "Numbness that keeps coming back together with trouble speaking needs a medical evaluation, because "
            "these symptoms can have different neurological causes, and the cause cannot be determined from this "
            "message alone."
        ),
        "advice": "Arrange a prompt medical evaluation and do not put it off.",
        "when": (
            "If numbness, weakness or trouble speaking is happening now, get emergency care immediately. If an "
            "episode happened recently and then went away, also get emergency care immediately, even if the "
            "symptoms have improved. If the episodes keep coming back but none is happening now and none happened "
            "recently, arrange a prompt medical evaluation without delay."
        ),
        "now_question": "Are the symptoms happening right now?",
        "last_question": "When was the last episode?",
        "reason": (
            "A neurologist can assess the repeated episodes of numbness and trouble speaking and decide which "
            "tests or evaluation are needed."
        ),
        "duration": "recurring episodes",
    },
}


def guard_recurrent_neurological_answer(output: AIModelOutput, safety: SafetyResult, user_texts: list[str]) -> AIModelOutput:
    """Recurrent focal neurological episodes with no current or recent episode stated.

    Applies when the safety pre-check reports "recurrent_neurological_symptoms" ("بقالي خمس سنين دراعي
    بينمل وكلامي بيتقل على فترات ولسه بيحصل"). A current or recent episode never reaches the model: it
    is short-circuited as critical.
    - emergency=false, urgency="high" (prompt evaluation, not an active emergency, not routine).
    - Removed: named diagnoses (stroke, TIA, nerve disease ...), lifestyle explanations and filler
      (stress, sleep, water, screens, tiredness, meals; kept when the user brought them up), "wait and
      see" / "if it persists" conditions, unconditional "go to the emergency department now", and
      sentences describing the symptoms as continuous for years.
    - Added (fixed text in the response language): the three-level when_to_seek_care (happening now
      -> emergency; recent and gone -> emergency; recurring only -> prompt evaluation), an evaluation
      advice item when none is left, and the "present now?" / "last episode?" questions when missing.
    - Routing: neurology unless the model chose general practice or internal medicine.
    - duration is marked as recurring ("خمس سنوات (على فترات متكررة)").
    """
    if "recurrent_neurological_symptoms" not in safety.matched_signals or safety.emergency_detected:
        return output
    language = "ar" if _ARABIC_LETTER.search(user_texts[0]) else "en"
    fixed = _RECURRENT_NEURO_FIXED[language]
    user_mentions_lifestyle = any(_NEURO_LIFESTYLE.search(text) for text in user_texts)

    def unwanted(sentence: str) -> bool:
        return bool(
            _NEURO_DIAGNOSIS.search(sentence)
            or (_NEURO_LIFESTYLE.search(sentence) and not user_mentions_lifestyle)
            or _WAIT_OR_PERSIST.search(sentence)
            or (_EMERGENCY_DIRECTIVE.search(sentence) and not _CONDITION.search(sentence))
            or (_CONTINUOUS.search(sentence) and not _RECURRING_WORDING.search(sentence))
        )

    def clean(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if s.strip() and not unwanted(s)).strip()

    content = output.content
    advice = [item for item in content.advice if not unwanted(item)]
    if not any(_MEDICAL_EVALUATION.search(item) for item in advice):
        advice = [fixed["advice"], *advice][:6]
    red_flags = [flag for flag in content.red_flags if not unwanted(flag)]

    questions = [q for q in output.follow_up.questions if not unwanted(q)]
    if not any(_ASKS_LAST_EPISODE.search(q) for q in questions):
        questions.insert(0, fixed["last_question"])
    if not any(_ASKS_NOW.search(q) for q in questions):
        questions.insert(0, fixed["now_question"])
    questions = questions[:4]

    duration = output.medical_analysis.duration
    if duration and not _RECURRING_WORDING.search(duration):
        annotated = f"{duration} ({fixed['duration']})"
        duration = annotated if len(annotated) <= 150 else duration

    recommendation = output.recommendation
    if not recommendation.doctor_needed or recommendation.specialty_id not in {
        "neurology", "general_practice", "internal_medicine"
    }:
        recommendation = recommendation.model_copy(update={"doctor_needed": True, "specialty_id": "neurology", "specialty_reason": None})
    reason = clean(recommendation.specialty_reason or "") or None
    if reason is None and recommendation.specialty_id == "neurology":
        reason = fixed["reason"]

    return output.model_copy(
        update={
            "intent": "symptom_query" if output.intent == "medical_emergency" else output.intent,
            "medical_analysis": output.medical_analysis.model_copy(
                update={"urgency": "high", "emergency": False, "duration": duration}
            ),
            "content": content.model_copy(
                update={
                    "summary": clean(content.summary) or fixed["summary"],
                    "explanation": clean(content.explanation) or fixed["explanation"],
                    "advice": advice,
                    "red_flags": red_flags,
                    "when_to_seek_care": fixed["when"],
                }
            ),
            "follow_up": output.follow_up.model_copy(update={"needed": True, "questions": questions}),
            "recommendation": recommendation.model_copy(update={"specialty_reason": reason}),
        }
    )


# --- numbness triage --------------------------------------------------------------------------

# A cause the user did not give, stated as fact: "بسبب النوم على الذراع", "due to sleeping on it".
_ASSERTED_POSITIONAL_CAUSE = re.compile(
    r"(?:بسبب|نتيج[ةه]|سببه|سببها|ناتج\w*\s+عن)\s+(?:ال)?(?:نوم|ضغط|وضعي[ةه]|وضع)"
    r"|(?:غالب[اًا]*|على\s+الأرجح|على\s+الارجح)\s+(?:بسبب|من)"
    r"|\b(?:due to|caused by|because of|from|likely|probably|most likely)\s+(?:\w+\s+){0,2}?(?:sleeping|pressure|lying|position|posture)\b",
    re.IGNORECASE,
)
# Any position/pressure explanation (removed when the user denied a trigger or has none: "فجأة ... ومش عارف السبب").
_ANY_POSITIONAL_CAUSE = re.compile(
    r"(?:ال)?ضغط\s+على\s+(?:ال)?(?:عصب|ذراع|دراع|يد)|(?:ال)?نوم\s+على|وضعي[ةه]\s+(?:ال)?(?:نوم|جلوس)"
    r"|\bpressure on (?:a |the |your )?(?:nerve|arm)|\bsleeping on\b|\b(?:sleeping|sitting) position\b|\bposture\b",
    re.IGNORECASE,
)
_FILLER_NOT_SLEEP = re.compile(
    r"\b(?:stress\w*|anxiety|dehydrat\w*|hydrat\w*|water|fluids?|screens?|meals?|diet|caffeine|coffee)\b"
    r"|(?<!\w)[وفبل]?(?:ال)?(?:توتر|ضغط\s+نفسي|قلق|جفاف|ماء|مياه|سوائل|اشرب|شاش[ةه]|شاشات|وجبات|كافيين|قهو[ةه])(?!\w)",
    re.IGNORECASE,
)
# Follow-up questions about facts already given (see safety_service.triage_facts).
_TRIAGE_QUESTION_TOPIC = {
    "positional_known": re.compile(r"نايم|نمت|ضاغط|متكي|وضع|slept|sleeping|lying|leaning|pressure|pressing|position", re.IGNORECASE),
    "improvement_known": re.compile(r"تحسن|يتحسن|يفك|بيفك|يخف|improv|better|going away", re.IGNORECASE),
    "onset_known": re.compile(r"فج[أا]|مفاج|تدريج|sudden|gradual", re.IGNORECASE),
}
_NUMBNESS_WHEN = {
    "ar": {
        "benign_positional": (
            "إذا لم يختفِ التنميل أو تكرر بدون سبب واضح أو زاد، راجع طبيبًا. وإذا ظهر ضعف أو صعوبة في الكلام أو "
            "اعوجاج في الوجه أو تغير في الرؤية أو فقدان توازن، اطلب رعاية طبية طارئة فورًا."
        ),
        "isolated": (
            "إذا بدأ التنميل فجأة ومعه ضعف أو صعوبة في الكلام أو اعوجاج في الوجه أو تغير في الرؤية أو فقدان توازن، "
            "اطلب رعاية طبية طارئة فورًا."
        ),
        "positional_not_improving": (
            "بما أن التنميل لا يتحسن، رتّب لتقييم طبي قريب. وإذا ظهر ضعف أو صعوبة في الكلام أو اعوجاج في الوجه أو "
            "تغير في الرؤية أو فقدان توازن، اطلب رعاية طبية طارئة فورًا."
        ),
        "unexplained": (
            "بما أن التنميل بدأ بدون سبب واضح أو لا يتحسن، اطلب تقييمًا طبيًا اليوم. وإذا ظهر ضعف أو صعوبة في الكلام "
            "أو اعوجاج في الوجه أو تغير في الرؤية أو فقدان توازن أو امتد التنميل، اطلب رعاية طبية طارئة فورًا."
        ),
    },
    "en": {
        "benign_positional": (
            "If the numbness does not go away, keeps coming back without a clear reason or gets worse, see a doctor. "
            "If weakness, trouble speaking, face drooping, a vision change or loss of balance appears, get "
            "emergency care right away."
        ),
        "isolated": (
            "If the numbness starts suddenly together with weakness, trouble speaking, face drooping, a vision "
            "change or loss of balance, get emergency care right away."
        ),
        "positional_not_improving": (
            "Because the numbness is not improving, arrange a medical evaluation soon. If weakness, trouble "
            "speaking, face drooping, a vision change or loss of balance appears, get emergency care right away."
        ),
        "unexplained": (
            "Because the numbness started without a clear cause or is not improving, get a medical assessment "
            "today. If weakness, trouble speaking, face drooping, a vision change or loss of balance appears, or "
            "the numbness spreads, get emergency care right away."
        ),
    },
}
_NUMBNESS_FALLBACK = {
    "ar": ("ذكرت أن عندك تنميل.", "لا يمكن تحديد السبب من الرسالة وحدها، وبعض التفاصيل تحدد مدى سرعة التقييم المطلوب."),
    "en": (
        "You mentioned numbness.",
        "The cause cannot be determined from this message alone, and a few details decide how quickly it needs to be checked.",
    ),
}
_URGENCY_ORDER = ("low", "medium", "high", "critical")
_TRIAGE_URGENCY = {  # (floor, ceiling)
    "benign_positional": ("low", "low"),
    "isolated": ("medium", "high"),
    "positional_not_improving": ("medium", "high"),
    "unexplained": ("high", "high"),
}


def guard_numbness_triage(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Numbness that is not an emergency pattern: triage, not a diagnosis (safety_service.numbness_triage).

    - benign_positional (trigger + improving, nothing else): urgency low, no specialty, no follow-up
      questions; when_to_seek_care says when to see a doctor and when to get emergency care.
    - isolated ("دراعي منمل"): not an emergency and not "safe" yet; no specialty before triage; the
      triage questions that can still change urgency are asked (only unanswered ones, max 4).
    - positional_not_improving / unexplained: not dismissed; urgency at least medium / high.
    In every state: no named diagnosis (stroke, TIA, pinched nerve ...), no lifestyle filler, no
    "wait and see", at most 3 red flags, and no position/pressure cause the user did not give
    (none at all when the user denied one or the onset was sudden or unexplained). A fixed
    when_to_seek_care per state keeps escalation correct. Emergencies never reach this guard.
    """
    state = numbness_triage(user_texts)
    if state is None:
        return output
    language = "ar" if _ARABIC_LETTER.search(user_texts[0]) else "en"
    facts = triage_facts(user_texts)
    cause = _ASSERTED_POSITIONAL_CAUSE if state in {"benign_positional", "isolated", "positional_not_improving"} else _ANY_POSITIONAL_CAUSE
    # With a position trigger, sleeping on the arm is the user's own explanation, not filler.
    filler = _FILLER_NOT_SLEEP if state in {"benign_positional", "positional_not_improving"} else _NEURO_LIFESTYLE

    def unwanted(sentence: str) -> bool:
        return bool(
            _NEURO_DIAGNOSIS.search(sentence)
            or (state != "benign_positional" and cause.search(sentence))
            or filler.search(sentence)
            or _WAIT_OR_PERSIST.search(sentence)
            or (state in {"benign_positional", "isolated"} and _EMERGENCY_DIRECTIVE.search(sentence) and not _CONDITION.search(sentence))
        )

    def clean(text: str) -> str:
        return " ".join(s for s in _SENTENCE_BREAK.split(text) if s.strip() and not unwanted(s)).strip()

    content = output.content
    medical = output.medical_analysis
    floor, ceiling = _TRIAGE_URGENCY[state]
    emergency = medical.emergency and state == "unexplained"  # the model may stay more cautious there
    rank = max(_URGENCY_ORDER.index(medical.urgency), _URGENCY_ORDER.index(floor))
    if not emergency:
        rank = min(rank, _URGENCY_ORDER.index(ceiling))
    urgency = _URGENCY_ORDER[rank]

    if state == "benign_positional":
        questions: list[str] = []
    else:
        own = unanswered_triage_questions(language, state, facts)
        kept = [
            q for q in output.follow_up.questions
            if not unwanted(q) and not any(_TRIAGE_QUESTION_TOPIC[f].search(q) for f in facts if f in _TRIAGE_QUESTION_TOPIC)
        ]
        questions = list(dict.fromkeys([*own, *kept]))[:4]

    recommendation = output.recommendation
    if state in {"benign_positional", "isolated"} or recommendation.specialty_id not in {
        "neurology", "general_practice", "internal_medicine"
    }:
        recommendation = recommendation.model_copy(update={"doctor_needed": False, "specialty_id": None, "specialty_reason": None})
    reason = (clean(recommendation.specialty_reason or "") or None) if recommendation.doctor_needed else None
    summary_fallback, explanation_fallback = _NUMBNESS_FALLBACK[language]

    return output.model_copy(
        update={
            "intent": "symptom_query" if output.intent == "medical_emergency" and not emergency else output.intent,
            "medical_analysis": medical.model_copy(update={"urgency": urgency, "emergency": emergency}),
            "content": content.model_copy(
                update={
                    "summary": clean(content.summary) or summary_fallback,
                    "explanation": clean(content.explanation) or explanation_fallback,
                    "advice": [item for item in content.advice if not unwanted(item)],
                    "red_flags": [flag for flag in content.red_flags if not unwanted(flag)][:3],
                    "when_to_seek_care": _NUMBNESS_WHEN[language][state],
                }
            ),
            "follow_up": output.follow_up.model_copy(update={"needed": bool(questions), "questions": questions}),
            "recommendation": recommendation.model_copy(update={"specialty_reason": reason}),
        }
    )


# --- evidence grounding: absent is only what the user denied ---------------------------------------

# A statement that something is absent: "لا توجد أعراض أخرى", "عدم وجود ضعف", "there is no weakness".
_ABSENCE_STATEMENT = re.compile(
    r"(?<!\w)[وف]?(?:لا\s+(?:توجد|يوجد|تعاني|تشكو|تظهر|يظهر)|ليس\s+(?:لديك|عندك|هناك)|عدم\s+وجود|بدون|دون|خال[ٍي]?\s+من"
    r"|لم\s+(?:تظهر|يظهر|تلاحظ|تحدث|يحدث|تصاحبه|يصاحبه)|غياب)(?!\w)"
    r"|\b(?:there (?:is|are|were|was) no|you (?:do not|don't|did not|didn't) have|you have no|no signs? of|without"
    r"|absence of|free of|none of|not (?:having|experiencing|accompanied by))\b"
    r"|\bno\s+(?:other\s+)?(?:\w+\s+)?(?:symptoms?|signs?|weakness|numbness|trouble|difficulty|problems?)\b",
    re.IGNORECASE,
)
# "Other / neurological / warning" symptoms in general, and signs with no symptom concept (face drooping).
_GENERAL_SIGNS = re.compile(
    r"(?:ال)?[اأ]عراض\s+(?:ال)?(?:[اأ]خر[ىي]|عصبي[ةه]|تاني[ةه]|مصاحب[ةه]|خطير[ةه]|مقلق[ةه])|علامات\s+(?:ال)?(?:خطر|تحذير|عصبي[ةه])"
    r"|اعوجاج|ارتخاء\s+(?:في\s+)?(?:ال)?وجه|توازن"
    r"|\b(?:other|additional|associated|neurological|warning|worrying|concerning) (?:symptoms?|signs?)\b|\bface droop\w*|\bdrooping\b|\bbalance\b",
    re.IGNORECASE,
)


def remove_unsupported_absence_claims(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """Never state that an unmentioned symptom is absent: not mentioned is not denied.

    For "نمت على دراعي وصحيت لقيته منمل وبعد دقيقتين بدأ يفك" the model wrote "ولا توجد أعراض أخرى"
    and "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام", although the user denied nothing. In summary,
    explanation and advice, a clause that states something is absent is removed when it names
    a symptom the user did not deny (and did not report) or "other / neurological / warning"
    symptoms in general (unless the user said "مفيش أعراض تانية" / "no other symptoms"). Conditional
    wording is kept ("إذا لم توجد أعراض أخرى مثل الضعف…", "if weakness appears…"), and so are claims
    the user supports ("دراعي منمل ومفيش ضعف" -> "لا يوجد ضعف"). Removal only; an emptied summary or
    explanation falls back to the language's neutral sentence.
    """
    joined = " . ".join(user_texts)
    denied = denied_concepts(joined)
    reported = affirmed_concepts(joined)
    nothing_else = states_no_other_symptoms(user_texts)

    def unsupported(clause: str) -> bool:
        if not _ABSENCE_STATEMENT.search(clause) or _CONDITION.search(clause) or re.search(r"(?<!\w)(?:عند|في\s+حال(?:ة)?)\s", clause):
            return False
        if nothing_else:  # "ومفيش أعراض تانية" covers other symptoms in general
            return False
        claimed = {name for name, pattern in SYMPTOM_CONCEPTS.items() if pattern.search(clause)}
        if claimed - denied - reported:
            return True
        # "لا توجد أعراض أخرى مثل ضعف أو صعوبة في الكلام" after "مفيش ضعف ولا مشكلة في الكلام": the
        # general phrase only introduces the symptoms the user denied.
        if claimed and _SUCH_AS.search(clause):
            return False
        return bool(_GENERAL_SIGNS.search(clause))

    def clean(text: str) -> str:
        sentences = []
        for sentence in _SENTENCE_BREAK.split(text):
            # Clause by clause: "…بدأ يتحسن، ولا توجد أعراض أخرى." keeps the supported part.
            parts = re.split(r"([،,؛;])", sentence)
            kept: list[str] = []
            dropped = False
            for index in range(0, len(parts), 2):
                clause = parts[index]
                # "…، مما يقلل من احتمال …" depends on the removed claim and goes with it.
                if unsupported(clause) or (dropped and _DEPENDENT_CLAUSE.match(clause)):
                    dropped = True
                    continue
                dropped = False
                if kept and index > 0:
                    kept.append(parts[index - 1])
                kept.append(clause)
            rebuilt = "".join(kept).strip()
            if rebuilt and rebuilt != sentence.strip() and not re.search(r"[.!?؟]$", rebuilt):
                end = re.search(r"[.!?؟]$", sentence.strip())
                rebuilt += end.group() if end else "."
            if rebuilt:
                sentences.append(rebuilt)
        return " ".join(sentences).strip()

    content = output.content
    language = "ar" if _ARABIC_LETTER.search(user_texts[0]) else "en"
    summary_fallback, explanation_fallback = _GROUNDING_FALLBACK[language]
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": clean(content.summary) or summary_fallback,
                    "explanation": clean(content.explanation) or explanation_fallback,
                    "advice": [a for a in (clean(item) for item in content.advice) if a],
                }
            )
        }
    )


_SUCH_AS = re.compile(r"(?<!\w)(?:مثل|زي|كـ)(?!\w)|\b(?:such as|like|including)\b", re.IGNORECASE)
_DEPENDENT_CLAUSE = re.compile(
    r"^\s*(?:مما|وهذا|وهو|وهي|وده|ما\s+يقلل|لذلك|ولذلك|فلذلك|لذا|ولذا|وبالتالي|بالتالي|which|this|that|so|therefore|thus|hence)(?!\w)",
    re.IGNORECASE,
)
_GROUNDING_FALLBACK = {
    "ar": ("شكرًا على التوضيح.", "لا يمكن تحديد السبب من الرسالة وحدها."),
    "en": ("Thank you for the details.", "The cause cannot be determined from this message alone."),
}


# --- eating symptoms ---------------------------------------------------------------------

# Not being able to eat ("مش عارف آكل" from tooth pain, "can't eat") is not appetite loss.
_CANNOT_EAT = re.compile(
    r"(?:مش|مو)\s+(?:عارف|عارفه|عارفة|قادر|قادره|قادرة)\s+(?:أ|ا)?(?:كل|آكل|اكل)(?!\w)"
    r"|(?<!\w)مبقدرش\s+(?:أ|ا)?(?:كل|آكل|اكل)(?!\w)|صعوب[ةه]\s+في\s+(?:ال)?(?:أكل|اكل|بلع)"
    r"|\b(?:can'?t|cannot|unable to|hard to)\s+eat\b",
    re.IGNORECASE,
)


def correct_eating_symptom(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """"loss_of_appetite" (from "anorexia") becomes "difficulty_eating" when the user says they
    cannot eat, rather than that they have no appetite. Runs after canonicalize_symptom_ids."""
    if not any(_CANNOT_EAT.search(text) for text in user_texts):
        return output
    symptoms, seen = [], set()
    for symptom in output.medical_analysis.symptoms:
        if symptom.id == "loss_of_appetite":
            symptom = symptom.model_copy(update={"id": "difficulty_eating"})
        if symptom.id not in seen:
            seen.add(symptom.id)
            symptoms.append(symptom)
    return output.model_copy(
        update={"medical_analysis": output.medical_analysis.model_copy(update={"symptoms": symptoms})}
    )


# --- explicit specialty requests and bare doctor requests ---------------------------------

# A request, not a report: "عايز/محتاج/أروح/أكشف/رشحلي ..." / "I want/need/see/recommend ...".
# "دكتور القلب قالي إني كويس" names a cardiologist without asking for one.
_REQUEST_CUE = (
    r"(?<!\w)(?:عايز|عاوز|عايزه|عاوزه|عايزة|عاوزة|محتاج|محتاجه|محتاجة|ابغى|أبغى|ابغي|بدي|أريد|اريد|نفسي|ممكن"
    r"|رشحلي|رشح\s+لي|ترشحلي|ترشح\s+لي|دلني|دلّني|فين\s+(?:ألاقي|الاقي)|أروح|اروح|أكشف|اكشف|أحجز|احجز"
    r"|أشوف|اشوف|أبحث\s+عن|ابحث\s+عن)(?!\w)"
    r"|\b(?:want|need|looking\s+for|look\s+for|find|see|visit|book|recommend|suggest|refer|consult)\b"
)
# Request targets that _SPECIALIST_TERMS does not cover (it describes the model's wording).
_REQUEST_ONLY_TERMS: dict[str, tuple[str, str]] = {
    "general_practice": (
        r"(?:عام|ممارس\s+عام|طب\s+(?:ال)?(?:عام|أسرة|اسرة|اسره))",
        r"general practitioners?|gps?|family (?:doctors?|physicians?)",
    ),
    # Outside SpecialtyID: a request for these is never substituted with something we support.
    "_plastic": (r"(?:ال)?تجميل", r"plastic surgeons?|cosmetic (?:doctors?|surgeons?)"),
    "_nutrition": (r"(?:ال)?(?:تغذية|تغذيه)", r"nutritionists?|dietitians?|dieticians?"),
    "_physiotherapy": (r"(?:ال)?علاج\s+طبيعي", r"physiotherapists?|physical therapists?"),
}
# English field names used as a qualifier: "a cardiology doctor", "دكتور dermatology".
_REQUEST_FIELDS_EN: dict[str, str] = {
    "cardiology": "cardiology", "neurology": "neurology", "dermatology": "dermatology",
    "dentistry": "dental|dentistry", "orthopedics": "orthopa?edics?", "ophthalmology": "ophthalmology",
    "gynecology": "gyn(?:a)?ecology|ob-?gyn", "pediatrics": "pa?ediatrics?", "psychiatry": "psychiatry",
    "urology": "urology", "endocrinology": "endocrinology", "gastroenterology": "gastroenterology",
    "pulmonology": "pulmonology", "ent": "ent", "internal_medicine": "internal medicine",
}


def _request_pattern(canonical: str, ar: str, en: str) -> re.Pattern[str]:
    targets = [rf"[لب]?{_AR_DOCTOR}{ar}(?!\w)", rf"\b(?:(?:a|an|the)\s+)?(?:{en})\b"]
    field = _REQUEST_FIELDS_EN.get(canonical)
    if field:
        targets.append(rf"\b(?:{field})\s+(?:doctors?|specialists?|clinic|department)\b")
        targets.append(rf"(?:دكتور|طبيب)\s+(?:{field})\b")
    # The cue comes first, then up to five words, then the specialist.
    return re.compile(rf"(?:{_REQUEST_CUE})(?:\s+\S+){{0,5}}?\s+(?:{'|'.join(targets)})", re.IGNORECASE)


_SPECIALTY_REQUESTS = {
    canonical: _request_pattern(canonical, ar, en)
    for canonical, (ar, en) in {**_SPECIALIST_TERMS, **_REQUEST_ONLY_TERMS}.items()
}
_REQUEST_CUE_RE = re.compile(_REQUEST_CUE, re.IGNORECASE)
_GENERIC_DOCTOR = re.compile(
    r"(?<!\w)[لب]?(?:دكتور|دكتوره|دكتورة|طبيب|طبيبه|طبيبة|أخصائي|اخصائي|إخصائي)(?!\w)"
    r"|\b(?:doctors?|physicians?|specialists?)\b",
    re.IGNORECASE,
)


def requested_specialties(message: str) -> set[str]:
    """Specialties the user explicitly asks for in this message.

    Supported ones are SpecialtyID values; unsupported ones start with "_" ("_rheumatology").
    """
    return {canonical for canonical, pattern in _SPECIALTY_REQUESTS.items() if pattern.search(message)}


def resolve_requested_specialty(output: AIModelOutput, user_message: str) -> AIModelOutput:
    """An explicitly requested specialty is what gets routed; nothing else is substituted.

    - One supported specialty requested: it becomes the specialty (the reason is dropped when
      the model had chosen another one, because it explained the wrong specialty).
    - The model already chose one of the requested specialties: unchanged.
    - An unsupported specialist ("دكتور روماتيزم", "an oncologist") or several requests none of
      which the model chose: no specialty and no doctors, rather than a substitute.
    Emergencies are never touched (/chat answers them before the model anyway).
    """
    if output.medical_analysis.emergency:
        return output
    requested = requested_specialties(user_message)
    if not requested:
        return output
    recommendation = output.recommendation
    current = recommendation.specialty_id if recommendation.doctor_needed else None
    supported = {sid for sid in requested if not sid.startswith("_")}
    if current in supported:
        return output
    if len(requested) == 1 and supported:
        chosen = DoctorRecommendation(doctor_needed=True, specialty_id=next(iter(supported)), specialty_reason=None)
    else:
        chosen = DoctorRecommendation(doctor_needed=False)
    return output.model_copy(update={"recommendation": chosen})


_WHICH_DOCTOR = {
    "ar": (
        # Same wording as the prompt's own specialty-search example.
        "أقدر أرشح لك التخصص المناسب لما توضح لي الأعراض أو المشكلة اللي عندك.",
        "قول لي نوع الدكتور اللي محتاجه، أو اوصف الأعراض اللي عندك، وأنا أرشح لك التخصص المناسب.",
        ["محتاج دكتور تخصص إيه؟", "إيه الأعراض أو المشكلة اللي عندك؟"],
    ),
    "en": (
        "I can suggest the right specialty once you tell me your symptoms or the problem you have.",
        "Tell me which type of doctor you need, or describe your symptoms, and I will suggest the right specialty.",
        ["Which type of doctor are you looking for?", "What symptoms or problem do you have?"],
    ),
}


def ask_which_doctor(output: AIModelOutput, user_message: str, user_texts: list[str]) -> AIModelOutput:
    """A doctor request with no problem and no specialty gets a question, never a guess.

    "عايز دكتور" / "I want a doctor" gave staging a guessed dermatology, which live doctor lookup
    would turn into a real (wrong) doctor. Applies when the message asks for a doctor, names no
    specialty, and no user message describes a problem or a grounded symptom. A problem in the
    history ("عندي طفح جلدي" then "عايز دكتور") keeps the model's routing.
    """
    if output.medical_analysis.emergency or requested_specialties(user_message):
        return output
    if not _GENERIC_DOCTOR.search(user_message):
        return output
    asks = output.intent in ("doctor_search", "specialty_search") or _REQUEST_CUE_RE.search(user_message)
    grounded_symptom = any(symptom.original_text for symptom in output.medical_analysis.symptoms)
    # The request wording itself is not a problem: "looking for a doctor" vs "a doctor for my back".
    describes_problem = any(_PROBLEM_WORDING.search(_REQUEST_CUE_RE.sub(" ", text)) for text in user_texts)
    if not asks or grounded_symptom or describes_problem:
        return output
    summary, explanation, questions = _WHICH_DOCTOR[output.language.response_language]
    guessed = output.recommendation.doctor_needed and output.recommendation.specialty_id is not None
    content = output.content.model_copy(update={"advice": [], "red_flags": [], "when_to_seek_care": None})
    if guessed:
        # The text describes the guessed specialty ("أنت تبحث عن طبيب جلدية"), so it is replaced.
        content = content.model_copy(update={"summary": summary, "explanation": explanation})
    # The model's own questions asking for the problem are kept when it asked any.
    asked = output.follow_up.questions if not guessed and output.follow_up.questions else list(questions)
    return output.model_copy(
        update={
            "intent": output.intent if output.intent in ("doctor_search", "specialty_search") else "doctor_search",
            "content": content,
            "medical_analysis": output.medical_analysis.model_copy(
                update={"symptoms": [], "duration": None, "urgency": "low", "emergency": False}
            ),
            "follow_up": output.follow_up.model_copy(update={"needed": True, "questions": asked}),
            "recommendation": DoctorRecommendation(doctor_needed=False),
        }
    )


# --- dental answers: no unrelated focal neurological warnings ------------------------------

# Stroke-type focal signs the model copied into toothache answers. Deliberately NOT matched:
# difficulty breathing or swallowing and facial swelling (a spreading dental infection), and
# difficulty speaking or eating *because of the pain*. Fainting and vision changes are kept too
# (fever/sepsis, or eye involvement from an upper tooth). Clinical review: see README.
_FOCAL_NEURO_FLAG = re.compile(
    r"التحكم\s+في\s+(?:ال)?حرك[ةه]"
    r"|(?:ضعف|تنميل|خدر)(?:\s+\S+){0,4}?\s+(?:في\s+)?(?:جانب|نص|نصف|ناحي[ةه])\s+(?:من\s+)?(?:ال)?(?:جسم|وجه)"
    r"|(?:اعوجاج|تدلي|ارتخاء)\s+(?:في\s+)?(?:ال)?(?:وجه|فم)"
    r"|صعوب[ةه]\s+مفاجئ[ةه]\s+في\s+(?:ال)?(?:كلام|تحدث|نطق)"
    r"|فقدان\s+(?:ال)?توازن"
    r"|control(?:ling)?\s+(?:your\s+)?movements?|(?:weakness|numbness)\s+(?:\w+\s+){0,3}?(?:on\s+)?one\s+side"
    r"|facial\s+droop\w*|sudden\s+(?:difficulty|trouble)\s+(?:speaking|with\s+speech)|loss\s+of\s+balance",
    re.IGNORECASE,
)
_USER_NEURO_REPORT = re.compile(
    r"تنميل|منمل|بينمل|خدر|ضعف|مش\s+قادر\s+(?:أ|ا)?تكلم|كلامي|لساني|اعوجاج|مايل|توازن"
    r"|numb|tingl|weak|speech|slurr|balance|droop",
    re.IGNORECASE,
)
_DENTAL_SYMPTOM = re.compile(r"tooth|teeth|dental|gum|molar|jaw", re.IGNORECASE)


def remove_unrelated_dental_red_flags(output: AIModelOutput, user_texts: list[str]) -> AIModelOutput:
    """A dental answer does not warn about stroke-type focal signs the user never mentioned."""
    recommendation = output.recommendation
    dental = (recommendation.doctor_needed and recommendation.specialty_id == "dentistry") or any(
        _DENTAL_SYMPTOM.search(symptom.id) for symptom in output.medical_analysis.symptoms
    )
    if not dental or any(_USER_NEURO_REPORT.search(text) for text in user_texts):
        return output
    flags = [flag for flag in output.content.red_flags if not _FOCAL_NEURO_FLAG.search(flag)]
    if flags == output.content.red_flags:
        return output
    return output.model_copy(update={"content": output.content.model_copy(update={"red_flags": flags})})


# --- high blood pressure mentioned without a reading ----------------------------------------

_HIGH_BP_MENTION = re.compile(
    r"(?:ضغطي|ضغطه|ضغطها|الضغط|ضغط\s+الدم)\s+(?:\S+\s+){0,2}?"
    r"(?:عالي|عالى|بيعلى|بيعلا|بيعلي|مرتفع|بيرتفع|بيزيد|زايد|طالع|بيطلع)(?!\w)"
    r"|(?<!\w)عندي\s+(?:ال)?ضغط(?!\w)"
    r"|\b(?:high|elevated|raised)\s+(?:blood\s+pressure|bp)\b"
    r"|\b(?:blood\s+pressure|bp)\s+(?:\w+\s+){0,3}?(?:high|up|rising|elevated)\b|\bhypertension\b",
    re.IGNORECASE,
)
_BP_NUMBER = re.compile(r"\d{2,3}\s*(?:/|على|علي|over)\s*\d{2,3}", re.IGNORECASE)
# The warning signs are the ones safety_service already uses to escalate a severe reading
# (_BP_WARNING plus the chest-pain and breathing signals), so a "yes" on the next turn reaches
# the existing deterministic rules. Nothing new is decided here; urgency is left as generated.
_BP_QUESTIONS = {
    "ar": [
        "آخر قراءة لضغطك كانت كام؟",
        "هل عندك ألم في الصدر، أو ضيق في النفس، أو تغير في النظر، أو ضعف أو تنميل في جانب من الجسم، "
        "أو صعوبة في الكلام، أو تشوش أو إغماء؟",
    ],
    "en": [
        "What was your most recent blood pressure reading?",
        "Do you have chest pain, shortness of breath, a change in vision, weakness or numbness on one side, "
        "trouble speaking, confusion or fainting?",
    ],
}


def ask_blood_pressure_reading(output: AIModelOutput, user_message: str, user_texts: list[str]) -> AIModelOutput:
    """"ضغطي بيعلى" without a number: ask for the reading and the existing BP warning signs.

    On staging the model answered such a message with no questions and no red flags, so a
    dangerous reading could never surface. A message with a reading is left to the existing
    reading rules.
    """
    if output.medical_analysis.emergency or output.intent not in ("symptom_query", "doctor_search", "specialty_search"):
        return output
    if not _HIGH_BP_MENTION.search(user_message) or any(_BP_NUMBER.search(text) for text in user_texts):
        return output
    added = _BP_QUESTIONS[output.language.response_language]
    questions = list(dict.fromkeys(added + output.follow_up.questions))[:4]
    return output.model_copy(update={"follow_up": output.follow_up.model_copy(update={"needed": True, "questions": questions})})


# --- garbled Arabic: tokens mixing Arabic and Latin letters ---------------------------------

# "يrecur", "يعودrepeatedly": a generation error inside one word, not code-switching (a separate
# English word such as "ECG" is fine). "بالـMRI" (Arabic prefix + acronym) is kept.
_TOKEN_EDGE = r"[^\s،,.؛;:!?؟()\[\]\"'«»]"
_MIXED_SCRIPT_TOKEN = re.compile(rf"{_TOKEN_EDGE}*(?:[؀-ۿ][A-Za-z]|[A-Za-z][؀-ۿ]){_TOKEN_EDGE}*")
_ARABIC_PREFIXED_ACRONYM = re.compile(r"[؀-ۿ]{1,4}ـ?[A-Z0-9]{2,6}")


def _drop_mixed_script_tokens(text: str) -> str:
    cleaned = _MIXED_SCRIPT_TOKEN.sub(
        lambda match: match.group(0) if _ARABIC_PREFIXED_ACRONYM.fullmatch(match.group(0)) else "", text
    )
    if cleaned == text:
        return text
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([،,.؛;:!?؟])", r"\1", cleaned).strip()
    return cleaned or text


def remove_mixed_script_tokens(output: AIModelOutput) -> AIModelOutput:
    """Remove garbled mixed-script words from every text field of an Arabic answer."""
    if output.language.response_language != "ar":
        return output
    content = output.content
    fix = _drop_mixed_script_tokens
    recommendation = output.recommendation
    return output.model_copy(
        update={
            "content": content.model_copy(
                update={
                    "summary": fix(content.summary),
                    "explanation": fix(content.explanation),
                    "advice": [fix(item) for item in content.advice],
                    "red_flags": [fix(item) for item in content.red_flags],
                    "when_to_seek_care": fix(content.when_to_seek_care) if content.when_to_seek_care else None,
                }
            ),
            "follow_up": output.follow_up.model_copy(
                update={"questions": [fix(question) for question in output.follow_up.questions]}
            ),
            "recommendation": recommendation.model_copy(
                update={"specialty_reason": fix(recommendation.specialty_reason) if recommendation.specialty_reason else None}
            ),
        }
    )


def guard_model_output(output: AIModelOutput, preprocessed: PreprocessedRequest) -> AIModelOutput:
    """All deterministic output guards, in order. Only sanitized user text is used."""
    output = remove_repetition(output)
    output = remove_invented_doses(output, preprocessed.sanitized_message)
    output = remove_dose_endorsements(output, preprocessed.sanitized_message)
    output = guard_duplicate_paracetamol(output, preprocessed.sanitized_message)
    output = remove_false_paracetamol_indications(output, preprocessed.sanitized_message)
    output = remove_wrong_language_items(output)
    output = remove_internal_references(output)
    output = remove_supplement_advice(output, preprocessed.sanitized_message)
    output = remove_diagnoses_from_red_flags(output)
    output = remove_appointment_only_red_flags(output)
    # "الحمد لله الوجع راح" after acute chest pain is still a chest-pain answer: the chest-pain
    # guards also read the previous turn, where the pain was reported.
    chest_text = preprocessed.sanitized_message
    if "resolved_acute_chest_pain" in preprocessed.safety.matched_signals:
        previous = [message.content for message in preprocessed.history if message.role == "user"][-1:]
        chest_text = ". ".join([*previous, chest_text])
    output = remove_chest_pain_filler(output, chest_text)
    output = remove_chest_pain_reassurance(output, chest_text)
    output = separate_red_flags_and_questions(output)
    user_texts = [preprocessed.sanitized_message]
    user_texts += [message.content for message in preprocessed.history if message.role == "user"]
    output = guard_vomiting_response(output, user_texts)
    output = canonicalize_symptom_ids(output)
    output = correct_eating_symptom(output, user_texts)
    output = verify_original_text(output, user_texts)
    output = remove_negated_symptoms(output, preprocessed.sanitized_message)
    output = normalize_plain_doctor_search(output, user_texts)
    output = normalize_uninformative_specialty_search(output, user_texts)
    output = normalize_negated_symptom_only(output, preprocessed.sanitized_message, user_texts[1:])
    output = guard_lost_function_answer(output, preprocessed.sanitized_message)
    output = normalize_resolved_history(output, preprocessed.sanitized_message, user_texts[1:])
    output = normalize_greeting(output, preprocessed.sanitized_message)
    output = normalize_non_medical(output, preprocessed.sanitized_message)
    output = normalize_simple_medication_question(output, preprocessed.sanitized_message)
    output = normalize_indication_question(output, preprocessed.sanitized_message)
    output = normalize_uncomplicated_headache_routing(output, user_texts)
    output = remove_fixed_thresholds(output, user_texts)
    output = guard_fever_answer(output, user_texts)
    output = guard_blood_pressure_answer(output, preprocessed.sanitized_message)
    output = guard_recurrent_neurological_answer(output, preprocessed.safety, user_texts)
    output = guard_numbness_triage(output, user_texts)
    output = remove_unsupported_absence_claims(output, user_texts)
    output = remove_questions_about_negated_symptoms(output, preprocessed.sanitized_message)
    output = remove_already_answered_questions(output, user_texts)
    # Routing, decided deterministically after every other guard so none can undo it: an explicit
    # request is honoured, and a doctor request without a problem gets a question, not a guess.
    output = resolve_requested_specialty(output, preprocessed.sanitized_message)
    output = ask_which_doctor(output, preprocessed.sanitized_message, user_texts)
    output = remove_unrelated_dental_red_flags(output, user_texts)
    output = ask_blood_pressure_reading(output, preprocessed.sanitized_message, user_texts)
    # Last: every routing decision above is final, so text and specialty can be made to agree.
    output = enforce_specialty_consistency(output)
    output = align_urgency_wording(output, preprocessed.sanitized_message)
    output = remove_mixed_script_tokens(output)
    detected = detect_language(preprocessed.sanitized_message)
    return output.model_copy(update={"language": output.language.model_copy(update={"detected": detected})})
