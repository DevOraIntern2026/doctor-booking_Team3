"""Doctors API integration (Phase 4), against mocked upstream responses.

Mocks reproduce the exact Node envelope from the backend reference:
``{"success": bool, "count": int, "data": [...]}``. No live call is made.
"""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.schemas.request import UserLocation
from app.services import doctors_service, recommendation_service
from app.services.doctors_service import (
    DoctorsServiceError,
    fetch_doctors,
    fetch_specialty_catalogue,
)
from app.services.recommendation_service import recommend_doctors
from app.services.specialty_mapping import (
    canonical_id_for_name,
    normalize_specialty_name,
    resolve_specialty_id,
)
from tests.fakes import arabic_model_output, model_output

client = TestClient(app)

# Shapes copied from the backend reference.
CATALOGUE = {
    "success": True,
    "count": 3,
    "data": [
        {"_id": "650000000000000000000001", "name": "Cardiology", "icon": "heart"},
        {"_id": "650000000000000000000002", "name": "الجهاز الهضمي", "icon": "gi"},
        {"_id": "650000000000000000000003", "name": "Dermatology", "icon": "skin"},
    ],
}

DOCTORS = {
    "success": True,
    "count": 4,
    "data": [
        {
            "doctor_id": "d-high",
            "name": "Dr. Alpha",
            "speciality": "Cardiology",
            "title": "Consultant",
            "image": None,
            "rating": 4.9,
            "area": "Smouha",
            "governorate": "Alexandria",
            "consultation_fee": 300,
        },
        {
            "doctor_id": "d-mid",
            "name": "Dr. Beta",
            "speciality": "Cardiology",
            "title": "Specialist",
            "image": None,
            "rating": 4.1,
            "area": "Maadi",
            "governorate": "Cairo",
            "consultation_fee": 200,
        },
        {
            "doctor_id": "d-low",
            "name": "Dr. Gamma",
            "speciality": "Cardiology",
            "title": None,
            "image": None,
            "rating": 2.0,
            "area": "Nasr City",
            "governorate": "Cairo",
            "consultation_fee": 150,
        },
        {
            "doctor_id": "d-unrated",
            "name": "Dr. Delta",
            "speciality": "Cardiology",
            "title": None,
            "image": None,
            "rating": 0,
            "area": "Tanta",
            "governorate": "Gharbia",
            "consultation_fee": 100,
        },
    ],
}


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    """Enable the integration and clear the catalogue cache for every test."""
    monkeypatch.setattr(settings, "DOCTORS_API_ENABLED", True)
    monkeypatch.setattr(settings, "DOCTORS_FILTER_BY_GOVERNORATE", False)
    monkeypatch.setattr(settings, "MAX_RECOMMENDED_DOCTORS", 3)
    doctors_service.reset_cache()
    yield
    doctors_service.reset_cache()


def mock_upstream(monkeypatch, *, catalogue=None, doctors=None, record=None):
    """Route the client's HTTP calls to an in-process mock transport."""

    def handler(request: httpx.Request) -> httpx.Response:
        if record is not None:
            record.append(request)
        if request.url.path.endswith("patientviewspec"):
            body = CATALOGUE if catalogue is None else catalogue
        else:
            body = DOCTORS if doctors is None else doctors
        if isinstance(body, Exception):
            raise body
        if isinstance(body, int):
            return httpx.Response(body, json={"message": "upstream failure"})
        return httpx.Response(200, json=body)

    def fake_client() -> httpx.Client:
        return httpx.Client(
            base_url=settings.DOCTORS_API_BASE_URL,
            transport=httpx.MockTransport(handler),
        )

    monkeypatch.setattr(doctors_service, "_client", fake_client)


# --- specialty mapping -------------------------------------------------------


@pytest.mark.parametrize(
    "name,expected",
    [
        ("Cardiology", "cardiology"),
        ("cardiology", "cardiology"),
        ("  CARDIOLOGY  ", "cardiology"),
        ("قلب", "cardiology"),
        ("أمراض القلب", "cardiology"),
        ("الجهاز الهضمي", "gastroenterology"),
        ("جهاز هضمي", "gastroenterology"),
        ("أنف وأذن وحنجرة", "ent"),
        ("ENT", "ent"),
        ("طب الأطفال", "pediatrics"),
        ("Paediatrics", "pediatrics"),
        ("طب الأسنان", "dentistry"),
        ("نساء وتوليد", "gynecology"),
    ],
)
def test_specialty_names_map_to_canonical_ids(name, expected):
    assert canonical_id_for_name(name) == expected


@pytest.mark.parametrize(
    "name",
    ["Astrology", "Nutrition", "علاج طبيعي", "", "   ", "Cardio", "قلبية"],
)
def test_unrecognized_specialty_names_do_not_map(name):
    # Must return None rather than guess a near match.
    assert canonical_id_for_name(name) is None


def test_normalization_handles_arabic_variants():
    assert normalize_specialty_name("أَمْراض القَلْب") == normalize_specialty_name("امراض القلب")
    assert normalize_specialty_name("جلديّة") == normalize_specialty_name("جلديه")


def test_resolve_specialty_id_returns_the_backend_object_id():
    catalogue = [(entry["_id"], entry["name"]) for entry in CATALOGUE["data"]]
    assert resolve_specialty_id("cardiology", catalogue) == "650000000000000000000001"
    assert resolve_specialty_id("gastroenterology", catalogue) == "650000000000000000000002"


def test_resolve_specialty_id_returns_none_when_absent():
    catalogue = [(entry["_id"], entry["name"]) for entry in CATALOGUE["data"]]
    # Never invent an ObjectId for a specialty the catalogue does not list.
    assert resolve_specialty_id("neurology", catalogue) is None


def test_resolve_specialty_id_skips_entries_without_an_id():
    assert resolve_specialty_id("cardiology", [("", "Cardiology")]) is None


# --- doctors service client --------------------------------------------------


def test_fetch_specialty_catalogue_parses_the_node_envelope(monkeypatch):
    mock_upstream(monkeypatch)
    catalogue = fetch_specialty_catalogue()
    assert [entry.id for entry in catalogue] == [
        "650000000000000000000001",
        "650000000000000000000002",
        "650000000000000000000003",
    ]
    assert catalogue[1].name == "الجهاز الهضمي"


def test_fetch_doctors_parses_the_node_envelope(monkeypatch):
    mock_upstream(monkeypatch)
    doctors = fetch_doctors("650000000000000000000001")
    assert [d.doctor_id for d in doctors] == ["d-high", "d-mid", "d-low", "d-unrated"]
    assert doctors[0].rating == 4.9
    assert doctors[0].consultation_fee == 300


def test_fetch_doctors_sends_only_the_specialty_id(monkeypatch):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    fetch_doctors("650000000000000000000001")
    request = record[-1]
    assert request.url.params["speciality_id"] == "650000000000000000000001"
    # The unreliable `today` filter must never be sent.
    assert "today" not in request.url.params
    assert "governorate" not in request.url.params


def test_fetch_doctors_can_pass_governorate(monkeypatch):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    fetch_doctors("650000000000000000000001", governorate="Cairo")
    assert record[-1].url.params["governorate"] == "Cairo"


@pytest.mark.parametrize("failure", [500, 404, 403])
def test_http_error_raises_doctors_service_error(monkeypatch, failure):
    mock_upstream(monkeypatch, doctors=failure)
    with pytest.raises(DoctorsServiceError):
        fetch_doctors("650000000000000000000001")


def test_timeout_raises_doctors_service_error(monkeypatch):
    mock_upstream(monkeypatch, doctors=httpx.ReadTimeout("slow"))
    with pytest.raises(DoctorsServiceError):
        fetch_doctors("650000000000000000000001")


def test_success_false_raises_doctors_service_error(monkeypatch):
    mock_upstream(monkeypatch, doctors={"success": False, "data": []})
    with pytest.raises(DoctorsServiceError):
        fetch_doctors("650000000000000000000001")


def test_unexpected_shape_raises_doctors_service_error(monkeypatch):
    mock_upstream(monkeypatch, doctors={"unexpected": "shape"})
    with pytest.raises(DoctorsServiceError):
        fetch_doctors("650000000000000000000001")


def test_error_carries_no_upstream_body(monkeypatch):
    mock_upstream(monkeypatch, doctors=500)
    try:
        fetch_doctors("650000000000000000000001")
    except DoctorsServiceError as exc:
        assert "upstream failure" not in str(exc)
        assert exc.__cause__ is None


def test_catalogue_is_cached(monkeypatch):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    fetch_specialty_catalogue()
    fetch_specialty_catalogue()
    catalogue_calls = [r for r in record if r.url.path.endswith("patientviewspec")]
    assert len(catalogue_calls) == 1


def test_token_is_sent_when_configured(monkeypatch):
    monkeypatch.setattr(settings, "DOCTORS_API_TOKEN", "upstream-token")
    record: list[httpx.Request] = []
    # Exercise the real _client() so the header logic is covered.
    real_client = doctors_service._client

    def recording_client():
        c = real_client()
        c._transport = httpx.MockTransport(
            lambda request: (record.append(request), httpx.Response(200, json=CATALOGUE))[1]
        )
        return c

    monkeypatch.setattr(doctors_service, "_client", recording_client)
    fetch_specialty_catalogue()
    assert record[-1].headers["authorization"] == "Bearer upstream-token"


# --- recommendation service --------------------------------------------------


def test_recommends_doctors_for_a_mapped_specialty(monkeypatch):
    mock_upstream(monkeypatch)
    doctors = recommend_doctors("cardiology")
    assert [d.doctor_id for d in doctors] == ["d-high", "d-mid", "d-low"]


def test_limited_to_three(monkeypatch):
    mock_upstream(monkeypatch)
    assert len(recommend_doctors("cardiology")) == 3


def test_ranked_by_rating_descending(monkeypatch):
    shuffled = {"success": True, "data": list(reversed(DOCTORS["data"]))}
    mock_upstream(monkeypatch, doctors=shuffled)
    ratings = [d.rating for d in recommend_doctors("cardiology")]
    assert ratings == sorted(ratings, reverse=True)


def test_unrated_doctor_does_not_outrank_rated_ones(monkeypatch):
    mock_upstream(monkeypatch)
    ids = [d.doctor_id for d in recommend_doctors("cardiology")]
    assert "d-unrated" not in ids


def test_matching_governorate_is_preferred_but_never_filters(monkeypatch):
    mock_upstream(monkeypatch)
    doctors = recommend_doctors("cardiology", UserLocation(city="Cairo"))
    # Cairo doctors first, yet the Alexandria doctor is still reachable.
    assert doctors[0].location.governorate == "Cairo"
    assert len(doctors) == 3


def test_governorate_preference_is_case_and_diacritic_insensitive(monkeypatch):
    mock_upstream(monkeypatch)
    doctors = recommend_doctors("cardiology", UserLocation(city="  cairo "))
    assert doctors[0].location.governorate == "Cairo"


def test_availability_is_never_claimed(monkeypatch):
    mock_upstream(monkeypatch)
    for doctor in recommend_doctors("cardiology"):
        assert doctor.available is None


def test_doctor_id_is_preserved_verbatim(monkeypatch):
    mock_upstream(monkeypatch)
    # doctor_id is the doctor document's _id, never user_id.
    assert recommend_doctors("cardiology")[0].doctor_id == "d-high"


def test_canonical_and_backend_specialty_both_reported(monkeypatch):
    mock_upstream(monkeypatch)
    doctor = recommend_doctors("cardiology")[0]
    assert doctor.specialty_id == "cardiology"
    assert doctor.specialty_name == "Cardiology"


def test_no_fields_are_invented(monkeypatch):
    sparse = {
        "success": True,
        "data": [{"doctor_id": "d1", "name": None, "speciality": "Cardiology"}],
    }
    mock_upstream(monkeypatch, doctors=sparse)
    doctor = recommend_doctors("cardiology")[0]
    assert doctor.rating is None
    assert doctor.consultation_fee is None
    assert doctor.location is None
    assert doctor.available is None


@pytest.mark.parametrize("specialty", [None, ""])
def test_no_specialty_means_no_doctors(monkeypatch, specialty):
    mock_upstream(monkeypatch)
    assert recommend_doctors(specialty) == []


def test_disabled_integration_means_no_doctors(monkeypatch):
    monkeypatch.setattr(settings, "DOCTORS_API_ENABLED", False)
    mock_upstream(monkeypatch)
    assert recommend_doctors("cardiology") == []


def test_unmapped_specialty_means_no_doctors(monkeypatch):
    mock_upstream(monkeypatch)
    # neurology is absent from the catalogue; no guessed ObjectId, no doctors.
    assert recommend_doctors("neurology") == []


@pytest.mark.parametrize("failure", [500, httpx.ReadTimeout("slow"), {"bad": "shape"}])
def test_upstream_failure_means_no_doctors(monkeypatch, failure):
    mock_upstream(monkeypatch, doctors=failure)
    assert recommend_doctors("cardiology") == []


def test_catalogue_failure_means_no_doctors(monkeypatch):
    mock_upstream(monkeypatch, catalogue=500)
    assert recommend_doctors("cardiology") == []


def test_empty_upstream_result_means_no_doctors(monkeypatch):
    mock_upstream(monkeypatch, doctors={"success": True, "count": 0, "data": []})
    assert recommend_doctors("cardiology") == []


def test_recommend_doctors_never_raises(monkeypatch):
    def boom():
        raise httpx.ConnectError("no route")

    monkeypatch.setattr(doctors_service, "_client", boom)
    assert recommend_doctors("cardiology") == []


# --- /chat integration -------------------------------------------------------


def test_chat_populates_recommended_doctors(monkeypatch, fake_model):
    mock_upstream(monkeypatch)
    # arabic_model_output asks for gastroenterology, which the catalogue lists.
    fake_model.response = arabic_model_output()
    body = client.post("/chat", json={"message": "بطني بتوجعني بعد الأكل"}).json()
    assert body["specialty"]["id"] == "gastroenterology"
    assert len(body["recommended_doctors"]) == 3
    assert body["recommended_doctors"][0]["doctor_id"] == "d-high"
    assert body["recommended_doctors"][0]["available"] is None


def test_chat_without_specialty_returns_no_doctors(monkeypatch, fake_model):
    mock_upstream(monkeypatch)
    fake_model.response = model_output()  # doctor_needed = False
    body = client.post("/chat", json={"message": "I have mild stomach pain"}).json()
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []


def test_chat_still_answers_when_doctors_api_fails(monkeypatch, fake_model):
    mock_upstream(monkeypatch, doctors=500)
    fake_model.response = arabic_model_output()
    response = client.post("/chat", json={"message": "بطني بتوجعني بعد الأكل"})
    assert response.status_code == 200
    body = response.json()
    # Guidance must survive an upstream outage.
    assert body["content"]["summary"]
    assert body["specialty"]["id"] == "gastroenterology"
    assert body["recommended_doctors"] == []


def test_emergency_never_calls_the_doctors_api(monkeypatch, fake_model):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    body = client.post(
        "/chat", json={"message": "دراعي الشمال منمل ومش قادر أتكلم كويس دلوقتي"}
    ).json()
    assert body["intent"] == "medical_emergency"
    assert body["medical"]["emergency"] is True
    assert body["recommended_doctors"] == []
    assert body["specialty"] is None
    # The emergency path bypasses both the model and the Doctors API.
    assert fake_model.calls == []
    assert record == []


def test_mixed_language_emergency_never_calls_the_doctors_api(monkeypatch, fake_model):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    body = client.post(
        "/chat", json={"message": "عندي severe chest pain دلوقتي ونازل على left arm"}
    ).json()
    assert body["medical"]["emergency"] is True
    assert body["recommended_doctors"] == []
    assert fake_model.calls == []
    assert record == []


def test_user_message_is_never_sent_upstream(monkeypatch, fake_model):
    record: list[httpx.Request] = []
    mock_upstream(monkeypatch, record=record)
    fake_model.response = arabic_model_output()
    secret = "رقمي 01012345678 وبطني بتوجعني"
    client.post("/chat", json={"message": secret})
    assert record, "expected an upstream call"
    for request in record:
        raw = str(request.url) + request.content.decode("utf-8", "replace")
        assert "01012345678" not in raw
        assert "بطني" not in raw
        for param in request.url.params:
            assert param in {"speciality_id", "governorate"}
