"""Internal preprocessing schemas.

These are never part of the production chat response. PIIEntity.value holds raw
PII and must not be logged or returned to the frontend.
"""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.model_output import UrgencyLevel
from app.schemas.request import ConversationMessage, UserLocation


class PIIEntity(BaseModel):
    type: Literal["email", "phone", "national_id"]
    value: str
    replacement: str


class PIIResult(BaseModel):
    detected: bool
    sanitized_text: str
    entities: list[PIIEntity] = Field(default_factory=list)


class SafetyResult(BaseModel):
    # Safety signals only; never a diagnosis or a named medical condition.
    # emergency_detected means a clear, current emergency: /chat short-circuits on it.
    emergency_detected: bool = False
    # Computed from matched_signals only.
    risk_level: UrgencyLevel = "low"
    # Signals that describe a current personal situation.
    matched_signals: list[str] = Field(default_factory=list)
    # Signals found only in a general question, a negated statement or a clearly
    # historical statement. They never trigger the emergency short-circuit; the model
    # interprets the context instead.
    discounted_signals: list[str] = Field(default_factory=list)


class PreprocessedRequest(BaseModel):
    request_id: str
    user_id: str | None = None
    conversation_id: str | None = None
    original_message: str
    sanitized_message: str
    # PII-sanitized copy of the conversation history. The raw history stays only in
    # the original AIRequest, which preprocessing never modifies.
    history: list[ConversationMessage] = Field(default_factory=list)
    location: UserLocation | None = None
    pii: PIIResult
    safety: SafetyResult
