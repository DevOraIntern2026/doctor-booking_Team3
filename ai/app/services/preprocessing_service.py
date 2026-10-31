"""Preprocessing that runs before the language model: PII sanitization, then safety pre-check."""

from app.schemas.internal import PreprocessedRequest
from app.schemas.request import AIRequest
from app.services.pii_service import sanitize_history, sanitize_pii
from app.services.safety_service import assess_conversation_safety

# Earlier user turns combined with the current message for emergency patterns.
_SAFETY_HISTORY_TURNS = 3


def preprocess_request(request: AIRequest) -> PreprocessedRequest:
    # Deep copy so the result never shares nested objects (history, location) with the input.
    source = request.model_copy(deep=True)

    pii = sanitize_pii(source.message)
    history = sanitize_history(source.history)
    # Safety runs on sanitized text only; the PII patterns never touch medical values. Recent user
    # turns are included so "عندي ألم في صدري" + "دلوقتي بينتشر لدراعي" is caught, also when the
    # parts are spread over several turns.
    user_turns = [m.content for m in history if m.role == "user"]
    previous_user_text = user_turns[-1] if user_turns else None
    safety = assess_conversation_safety(pii.sanitized_text, previous_user_text, user_turns[-_SAFETY_HISTORY_TURNS:])

    return PreprocessedRequest(
        request_id=source.request_id,
        user_id=source.user_id,
        conversation_id=source.conversation_id,
        original_message=source.message,
        sanitized_message=pii.sanitized_text,
        history=history,
        location=source.location,
        pii=pii,
        safety=safety,
    )
