"""Read-only client for the team's backend Doctors API.

Two endpoints are used:

* ``GET /api/patient/patientviewspec`` -> ``{success, count, data:[{_id, name, icon}]}``
  the active specialty catalogue.
* ``GET /api/patient/filterdoctor?speciality_id=...[&governorate=...]``
  -> ``{success, count, data:[{doctor_id, name, speciality, title, image,
  rating, area, governorate, consultation_fee}]}``, already sorted by rating
  descending upstream.

Privacy: only a specialty id and (optionally) a governorate are ever sent. The
user's message, symptoms, history and identifiers never leave this service, and
nothing from a request is logged.

Reliability: every call is bounded by a timeout and raises
``DoctorsServiceError`` on any failure. Callers turn that into an empty doctor
list, so medical guidance is never blocked by the catalogue being slow or down.

Not used: the ``today`` parameter. The backend filters ``availability`` while the
doctor model stores ``schedule.working_days``, so that filter cannot be trusted;
this service therefore never claims appointment availability.
"""

from __future__ import annotations

import time
from typing import Any

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import settings

_SPECIALTY_PATH = "/api/patient/patientviewspec"
_DOCTORS_PATH = "/api/patient/filterdoctor"


class DoctorsServiceError(Exception):
    """Any upstream failure. Carries no upstream body, URL or user text."""


class BackendSpecialty(BaseModel):
    # Mongoose includes _id unless explicitly excluded.
    id: str = Field(alias="_id")
    name: str | None = None
    icon: str | None = None


class SpecialtyCatalogueResponse(BaseModel):
    success: bool
    count: int | None = Field(default=None, ge=0)
    data: list[BackendSpecialty] = Field(default_factory=list)


class BackendDoctor(BaseModel):
    """One entry from filterdoctor. Only fields the endpoint actually returns."""

    doctor_id: str
    name: str | None = None
    speciality: str | None = None
    title: str | None = None
    image: str | None = None
    # rating_average upstream; defaults to 0 there, so 0 means "no rating yet".
    rating: float | None = Field(default=None, ge=0, le=5)
    area: str | None = None
    governorate: str | None = None
    consultation_fee: float | None = Field(default=None, ge=0)


class DoctorsFilterResponse(BaseModel):
    success: bool
    count: int | None = Field(default=None, ge=0)
    data: list[BackendDoctor] = Field(default_factory=list)


def _client() -> httpx.Client:
    headers = {"Accept": "application/json"}
    if settings.DOCTORS_API_TOKEN:
        headers["Authorization"] = f"Bearer {settings.DOCTORS_API_TOKEN}"
    return httpx.Client(
        base_url=settings.DOCTORS_API_BASE_URL,
        timeout=settings.DOCTORS_API_TIMEOUT_SECONDS,
        headers=headers,
        follow_redirects=True,
    )


def _get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    try:
        with _client() as client:
            response = client.get(path, params=params)
            response.raise_for_status()
            return response.json()
    # "from None" keeps the upstream URL, body and library internals out of the
    # error chain so they cannot reach a log or the user.
    except (httpx.HTTPError, ValueError):
        raise DoctorsServiceError(path) from None


# --- specialty catalogue, cached ---------------------------------------------

_catalogue_cache: tuple[float, list[BackendSpecialty]] | None = None


def reset_cache() -> None:
    """Drop the cached catalogue. Used by tests."""
    global _catalogue_cache
    _catalogue_cache = None


def fetch_specialty_catalogue(*, use_cache: bool = True) -> list[BackendSpecialty]:
    """Active specialties from the backend. Cached, because it changes rarely."""
    global _catalogue_cache

    if use_cache and _catalogue_cache is not None:
        cached_at, cached = _catalogue_cache
        if time.monotonic() - cached_at < settings.DOCTORS_SPECIALTY_CACHE_SECONDS:
            return cached

    payload = _get_json(_SPECIALTY_PATH)
    try:
        parsed = SpecialtyCatalogueResponse.model_validate(payload)
    except ValidationError:
        raise DoctorsServiceError(_SPECIALTY_PATH) from None
    if not parsed.success:
        raise DoctorsServiceError(_SPECIALTY_PATH)

    _catalogue_cache = (time.monotonic(), parsed.data)
    return parsed.data


def fetch_doctors(
    specialty_object_id: str, governorate: str | None = None
) -> list[BackendDoctor]:
    """Accepted, active doctors for one specialty.

    ``governorate`` is passed through only when the caller asks for it; it is an
    exact database filter upstream with no normalization.
    """
    params: dict[str, Any] = {"speciality_id": specialty_object_id}
    if governorate:
        params["governorate"] = governorate

    payload = _get_json(_DOCTORS_PATH, params)
    try:
        parsed = DoctorsFilterResponse.model_validate(payload)
    except ValidationError:
        raise DoctorsServiceError(_DOCTORS_PATH) from None
    if not parsed.success:
        raise DoctorsServiceError(_DOCTORS_PATH)
    return parsed.data
