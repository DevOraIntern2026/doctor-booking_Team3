"""Schemas for the structured output produced by the AI model (Qwen3-4B)."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

Intent = Literal[
    "general_health_question",
    "symptom_query",
    "doctor_search",
    "specialty_search",
    "medication_question",
    "medical_emergency",
    "greeting",
    "non_medical",
    "unknown",
]

UrgencyLevel = Literal["low", "medium", "high", "critical"]

# TEMPORARY canonical specialty IDs. When the real backend Specialties API is available
# (Phase 4), these values must be aligned with the backend's IDs. Never create new IDs at
# runtime: the model can only choose from this list.
SpecialtyID = Literal[
    "general_practice",
    "internal_medicine",
    "cardiology",
    "dermatology",
    "pediatrics",
    "orthopedics",
    "neurology",
    "psychiatry",
    "gastroenterology",
    "ophthalmology",
    "ent",
    "urology",
    "gynecology",
    "dentistry",
    "pulmonology",
    "endocrinology",
    "general_surgery",
]


class LanguageInfo(BaseModel):
    detected: Literal["ar", "en", "mixed"]
    response_language: Literal["ar", "en"]


# Size bounds are part of the JSON schema, so Ollama's grammar enforces them during
# generation: list sizes stop runaway outputs; the generous text caps are only a backstop
# (normal answers are far shorter) because a hit cap cuts the text mid-sentence.
ListItem = Annotated[str, Field(max_length=300)]


class Symptom(BaseModel):
    id: str = Field(max_length=60)  # normalized internal concept, e.g. "abdominal_pain"
    # The user's own words. The output guard replaces it with the exact substring from the
    # user's messages, or sets it to None when the model's text cannot be found there.
    original_text: str | None = Field(default=None, max_length=300)


def _distinct_items(items: list[str]) -> list[str]:
    """Strip items and drop empty or repeated ones (small models sometimes repeat a line)."""
    return list(dict.fromkeys(item.strip() for item in items if item.strip()))


class MedicalContent(BaseModel):
    # min_length=1: an empty answer is rejected (and impossible under the grammar).
    summary: str = Field(min_length=1, max_length=600)
    explanation: str = Field(min_length=1, max_length=2000)
    advice: list[ListItem] = Field(default_factory=list, max_length=6)
    red_flags: list[ListItem] = Field(default_factory=list, max_length=6)
    when_to_seek_care: str | None = Field(default=None, max_length=600)

    @field_validator("advice", "red_flags")
    @classmethod
    def _distinct(cls, items: list[str]) -> list[str]:
        return _distinct_items(items)


class MedicalAnalysis(BaseModel):
    # Intentionally no diagnosis field: the service gives guidance and routing only.
    symptoms: list[Symptom] = Field(default_factory=list, max_length=8)
    duration: str | None = Field(default=None, max_length=150)
    urgency: UrgencyLevel
    emergency: bool

    @model_validator(mode="after")
    def _emergency_is_not_low_urgency(self) -> Self:
        if self.emergency and self.urgency == "low":
            raise ValueError("an emergency cannot have low urgency")
        return self


class FollowUp(BaseModel):
    needed: bool
    questions: list[ListItem] = Field(default_factory=list, max_length=4)

    @field_validator("questions")
    @classmethod
    def _distinct(cls, items: list[str]) -> list[str]:
        return _distinct_items(items)


class DoctorRecommendation(BaseModel):
    # The model picks a specialty only; actual doctors come from the backend Doctors API.
    doctor_needed: bool
    specialty_id: SpecialtyID | None = None
    specialty_reason: str | None = Field(default=None, max_length=400)

    @model_validator(mode="after")
    def _specialty_matches_doctor_needed(self) -> Self:
        if self.doctor_needed and self.specialty_id is None:
            # "A doctor is needed, specialty unknown" is a legitimate answer to "عايز دكتور" /
            # "I want a doctor". It used to be rejected, which turned the model's correct
            # clarifying answer into a 502. It becomes "no specialty": still never invented.
            self.doctor_needed = False
        if not self.doctor_needed:
            # A specialty without a recommendation is meaningless; drop it rather than route.
            self.specialty_id = None
            self.specialty_reason = None
        return self


class AIModelOutput(BaseModel):
    intent: Intent
    language: LanguageInfo
    content: MedicalContent
    medical_analysis: MedicalAnalysis
    follow_up: FollowUp
    recommendation: DoctorRecommendation
