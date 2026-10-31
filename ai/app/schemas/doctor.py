"""Schemas for the backend Doctors API.

All doctor data (names, ratings, location, fees) comes from the backend. The AI
model never produces these values.

The field set mirrors what `GET /api/patient/filterdoctor` actually returns
(`doctor_id`, `name`, `speciality`, `title`, `image`, `rating`, `area`,
`governorate`, `consultation_fee`). Fields the endpoint does **not** provide are
deliberately absent rather than defaulted:

* no review count (`rating_count` exists on the doctor model but is not selected
  by the filter endpoint),
* no coordinates, so no distance can be computed,
* no confirmed booking availability -- the backend filters on `availability`
  while the doctor model stores `schedule.working_days`, so that route cannot be
  trusted yet. `available` therefore stays ``None`` (unknown) and is never
  presented as ``True``.
"""

from pydantic import BaseModel, Field


class DoctorLocation(BaseModel):
    """Coarse location only: the filter endpoint returns no coordinates."""

    area: str | None = None
    governorate: str | None = None


class Doctor(BaseModel):
    # The doctor document's own _id. NOT the same as user_id.
    doctor_id: str
    # Populated upstream from user_id.full_name; may be missing if that join fails.
    name: str | None = None
    # Our canonical specialty id (e.g. "cardiology"), resolved by this service.
    specialty_id: str | None = None
    # The backend's own display name for the specialty (e.g. "Cardiology", "قلب").
    specialty_name: str | None = None
    title: str | None = None
    image: str | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    consultation_fee: float | None = Field(default=None, ge=0)
    location: DoctorLocation | None = None
    # Unknown: the backend cannot currently confirm bookable availability.
    available: bool | None = None


class DoctorsAPIResponse(BaseModel):
    """The backend envelope: ``{"success": bool, "count": int, "data": [...]}``."""

    success: bool
    count: int | None = Field(default=None, ge=0)
    data: list[Doctor] = Field(default_factory=list)
