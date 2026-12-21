"""Turns a chosen specialty into a short list of real doctors.

    canonical specialty id
      -> backend specialty ObjectId        (specialty_mapping, via the live catalogue)
      -> doctors for that specialty        (doctors_service)
      -> rank, then take at most N         (here)

Every failure is non-fatal and yields an empty list, because medical guidance
must still reach the user. ``recommended_doctors`` is ``[]`` when:

* the Doctors API is disabled (the default until access is confirmed),
* no specialty was chosen, or the message was a clear emergency (the caller
  never asks in that case),
* the specialty does not map to any catalogue entry,
* the upstream call fails, times out, or returns an unexpected shape,
* no doctor matches.

Nothing is ever invented: no doctor fields are synthesised, no availability is
claimed, and no specialty ObjectId is guessed.
"""

from __future__ import annotations

from app.config import settings
from app.schemas.doctor import Doctor, DoctorLocation
from app.schemas.request import UserLocation
from app.services.doctors_service import (
    BackendDoctor,
    DoctorsServiceError,
    fetch_doctors,
    fetch_specialty_catalogue,
)
from app.services.specialty_mapping import (
    normalize_specialty_name,
    resolve_specialty_id,
)


def _preferred_governorate(location: UserLocation | None) -> str | None:
    """The user's governorate, if they gave one. Never inferred."""
    if location is None:
        return None
    # UserLocation.city is the closest analogue of the backend's `governorate`.
    # `area` is a finer-grained field upstream, so it is not used here.
    for value in (location.city,):
        if value and value.strip():
            return value.strip()
    return None


def _rank(doctors: list[BackendDoctor], governorate: str | None) -> list[BackendDoctor]:
    """Highest rated first, preferring the user's governorate when one was given.

    Only signals the endpoint actually returns are used. The upstream list is
    already sorted by rating descending, and Python's sort is stable, so doctors
    with equal keys keep the backend's own order rather than being reshuffled.
    """
    preferred = normalize_specialty_name(governorate) if governorate else None

    def key(doctor: BackendDoctor) -> tuple[int, float]:
        # A governorate match is a preference, never a filter: ranking can
        # reorder but can never turn a non-empty result into an empty one.
        same_area = 0
        if preferred:
            doctor_governorate = (
                normalize_specialty_name(doctor.governorate)
                if doctor.governorate
                else None
            )
            same_area = 0 if doctor_governorate == preferred else 1
        # Negated so that higher ratings sort first; a missing rating sorts last.
        rating = -(doctor.rating if doctor.rating is not None else 0.0)
        return (same_area, rating)

    return sorted(doctors, key=key)


def _to_doctor(backend_doctor: BackendDoctor, canonical_id: str) -> Doctor:
    location = None
    if backend_doctor.area or backend_doctor.governorate:
        location = DoctorLocation(
            area=backend_doctor.area, governorate=backend_doctor.governorate
        )
    return Doctor(
        doctor_id=backend_doctor.doctor_id,
        name=backend_doctor.name,
        # The canonical id this service filtered on, plus the backend's own
        # display name. Neither is guessed.
        specialty_id=canonical_id,
        specialty_name=backend_doctor.speciality,
        title=backend_doctor.title,
        image=backend_doctor.image,
        rating=backend_doctor.rating,
        consultation_fee=backend_doctor.consultation_fee,
        location=location,
        # Left unknown on purpose: the backend cannot confirm bookable slots yet.
        available=None,
    )


def recommend_doctors(
    canonical_specialty_id: str | None, location: UserLocation | None = None
) -> list[Doctor]:
    """At most ``MAX_RECOMMENDED_DOCTORS`` real doctors, or ``[]``. Never raises."""
    if not canonical_specialty_id or not settings.DOCTORS_API_ENABLED:
        return []

    try:
        catalogue = fetch_specialty_catalogue()
        specialty_object_id = resolve_specialty_id(
            canonical_specialty_id,
            ((entry.id, entry.name or "") for entry in catalogue),
        )
        if specialty_object_id is None:
            # Unrecognized specialty: no doctors, rather than a guessed match.
            return []

        governorate = _preferred_governorate(location)
        doctors = fetch_doctors(
            specialty_object_id,
            governorate if settings.DOCTORS_FILTER_BY_GOVERNORATE else None,
        )
    except DoctorsServiceError:
        return []

    ranked = _rank(doctors, governorate)[: settings.MAX_RECOMMENDED_DOCTORS]
    return [_to_doctor(doctor, canonical_specialty_id) for doctor in ranked]
