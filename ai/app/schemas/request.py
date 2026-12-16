"""Schemas for incoming chat requests."""

from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, StringConstraints

# Whitespace is stripped before the length check, so whitespace-only input is rejected.
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: NonEmptyStr


class UserLocation(BaseModel):
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    city: str | None = None
    area: str | None = None


class AIRequest(BaseModel):
    # Optional: a caller may send only {"message": "..."}. When it is omitted the
    # service generates a correlation id and echoes it back in the response, so
    # every answer can still be traced. A caller-supplied id is never replaced.
    request_id: NonEmptyStr = Field(default_factory=lambda: uuid4().hex)
    user_id: str | None = None
    conversation_id: str | None = None
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
    ]
    history: list[ConversationMessage] = Field(default_factory=list)
    location: UserLocation | None = None
