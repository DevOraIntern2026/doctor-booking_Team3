"""Schemas for the final response returned by the service."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.doctor import Doctor
from app.schemas.model_output import (
    FollowUp,
    Intent,
    MedicalAnalysis,
    MedicalContent,
    SpecialtyID,
)


class SpecialtyInfo(BaseModel):
    id: SpecialtyID
    reason: str | None = None


class FinalAIResponse(BaseModel):
    request_id: str
    status: Literal["success", "error"]
    intent: Intent
    language: Literal["ar", "en"]
    content: MedicalContent
    medical: MedicalAnalysis
    follow_up: FollowUp
    specialty: SpecialtyInfo | None = None
    recommended_doctors: list[Doctor] = Field(default_factory=list)
