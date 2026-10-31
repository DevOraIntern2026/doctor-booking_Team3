"""POST /chat/async and GET /chat/async/{job_id} (deploy/async_jobs.py), with fakes.

The routes are mounted on a fresh FastAPI app so they never leak into the main app
other tests use. spawn/fetch stand in for Modal's FunctionCall API.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.main as main
from app.schemas.response import FinalAIResponse
from deploy.async_jobs import (
    OWNER_HEADER,
    JobNotFound,
    JobPending,
    JobQueueFull,
    failed_outcome,
    owner_hash,
    register_async_routes,
    resolve_job,
    run_chat_job,
    timed_out_outcome,
)
from tests.fakes import FakeOllamaClient, arabic_model_output

JOB = "fc-01K8ZZZZZZZZZZZZZZZZZZZZZZ"


class FakeJobs:
    """Records spawned payloads; returns whatever outcome a test sets."""

    def __init__(self) -> None:
        self.spawned: list[dict] = []
        self.owners: list[str | None] = []
        self.fetched: list[str] = []
        self.outcome: dict | Exception = JobPending()
        self.full = False

    def spawn(self, payload: dict, owner: str | None) -> str:
        if self.full:
            raise JobQueueFull
        self.spawned.append(payload)
        self.owners.append(owner)
        return JOB

    def fetch(self, job_id: str) -> dict:
        self.fetched.append(job_id)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


@pytest.fixture
def jobs():
    return FakeJobs()


@pytest.fixture
def model():
    return FakeOllamaClient()


@pytest.fixture
def client(jobs, model):
    api = FastAPI()
    register_async_routes(api, client_factory=lambda: model, spawn=jobs.spawn, fetch=jobs.fetch)
    return TestClient(api)


# --- POST /chat/async --------------------------------------------------------


def test_non_emergency_is_queued(client, jobs, model):
    response = client.post("/chat/async", json={"message": "I have a headache"})
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending"
    assert body["job_id"] == JOB
    assert len(body["request_id"]) == 32  # generated, message-only request
    assert jobs.spawned[0]["message"] == "I have a headache"
    # Nothing ran inline: the model is only called inside the job.
    assert model.calls == []


def test_caller_request_id_is_kept(client, jobs):
    body = client.post("/chat/async", json={"request_id": "req_9", "message": "hi"}).json()
    assert body["request_id"] == "req_9"
    assert jobs.spawned[0]["request_id"] == "req_9"


@pytest.mark.parametrize(
    "message",
    [
        "دراعي الشمال منمل ومش قادر أتكلم كويس دلوقتي",
        "عندي severe chest pain دلوقتي ونازل على left arm",
    ],
)
def test_emergency_is_answered_inline(client, jobs, model, monkeypatch, message):
    doctor_lookups = []
    monkeypatch.setattr(main, "recommend_doctors", lambda *a, **k: doctor_lookups.append(a) or [])
    response = client.post("/chat/async", json={"message": message})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "complete"
    assert body["job_id"] is None
    result = body["result"]
    assert result["intent"] == "medical_emergency"
    assert result["medical"]["urgency"] == "critical"
    assert result["recommended_doctors"] == []
    # Never queued, never sent to the model, no Doctors API lookup.
    assert jobs.spawned == []
    assert model.calls == []
    assert doctor_lookups == []


def test_empty_message_rejected(client, jobs):
    assert client.post("/chat/async", json={"message": "   "}).status_code == 422
    assert jobs.spawned == []


# --- GET /chat/async/{job_id} ------------------------------------------------


def test_pending_job(client, jobs):
    jobs.outcome = JobPending()
    response = client.get(f"/chat/async/{JOB}")
    assert response.status_code == 202
    assert response.json() == {"status": "pending", "job_id": JOB}


def test_completed_job_returns_the_chat_response(client, jobs):
    jobs.outcome = run_chat_job({"message": "بطني بتوجعني"}, FakeOllamaClient())
    response = client.get(f"/chat/async/{JOB}")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "complete"
    FinalAIResponse.model_validate(body["result"])


@pytest.mark.parametrize(
    "outcome,status,code",
    [
        (timed_out_outcome(), 504, "MODEL_TIMEOUT"),
        (failed_outcome(), 502, "MODEL_ERROR"),
    ],
)
def test_failed_job_returns_a_fixed_error(client, jobs, outcome, status, code):
    jobs.outcome = outcome
    response = client.get(f"/chat/async/{JOB}")
    assert response.status_code == status
    body = response.json()
    assert body["status"] == "error"
    assert body["error"]["code"] == code


def test_unusable_outcome_is_a_model_error(client, jobs):
    jobs.outcome = {"something": "unexpected"}
    response = client.get(f"/chat/async/{JOB}")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "MODEL_ERROR"


def test_unknown_job_is_404(client, jobs):
    jobs.outcome = JobNotFound()
    response = client.get(f"/chat/async/{JOB}")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "JOB_NOT_FOUND"


@pytest.mark.parametrize("job_id", ["abc", "fc-", "fc-short", "fc-../etc", "xx-01K8ZZZZZZZZZZZZ"])
def test_malformed_job_id_never_reaches_modal(client, jobs, job_id):
    assert client.get(f"/chat/async/{job_id}").status_code == 404
    assert jobs.fetched == []


# --- run_chat_job (the background body) ---------------------------------------


def test_job_runs_the_same_pipeline_as_chat():
    model = FakeOllamaClient()
    model.response = arabic_model_output()
    outcome = run_chat_job({"message": "بطني بتوجعني بعد الأكل"}, model)
    assert outcome["ok"] is True
    result = FinalAIResponse.model_validate(outcome["result"])
    assert result.specialty is not None and result.specialty.id == "gastroenterology"
    assert len(model.calls) == 1


def test_job_strips_pii_before_the_model():
    model = FakeOllamaClient()
    run_chat_job({"message": "رقمي 01012345678 وعندي صداع"}, model)
    sent = str(model.sent_messages)
    assert "01012345678" not in sent
    assert "[PHONE]" in sent


def test_job_model_failure_is_a_fixed_outcome():
    model = FakeOllamaClient()
    model.response = ConnectionError("down")
    outcome = run_chat_job({"message": "I have a headache"}, model)
    assert {key: outcome[key] for key in ("ok", "status_code", "error")} == {
        "ok": False,
        "status_code": 503,
        "error": {"code": "MODEL_UNAVAILABLE", "message": "The local AI model is currently unavailable."},
    }


# --- resolve_job: Modal's real exceptions -> outcome / pending / not found -------------

modal_exception = pytest.importorskip("modal.exception")


def raising(exc):
    def get_result():
        raise exc

    return get_result


def test_finished_job_returns_its_outcome():
    assert resolve_job(lambda: {"ok": True, "result": {}}) == {"ok": True, "result": {}}


def test_running_job_is_pending():
    # What Modal 1.6.2 actually raises from .get(timeout=0) while the call is running:
    # the BUILT-IN TimeoutError. Treating it as a failure returned 502 on every poll.
    with pytest.raises(JobPending):
        resolve_job(raising(TimeoutError()))


def test_modal_not_ready_timeout_is_pending():
    with pytest.raises(JobPending):
        resolve_job(raising(modal_exception.TimeoutError("not ready")))


def test_job_that_exceeded_its_limit_is_a_timeout_not_pending():
    # FunctionTimeoutError subclasses modal's TimeoutError; it must not read as pending,
    # or the client would poll a dead job forever.
    assert resolve_job(raising(modal_exception.FunctionTimeoutError("limit"))) == timed_out_outcome()


def test_expired_result_is_not_found():
    with pytest.raises(JobNotFound):
        resolve_job(raising(modal_exception.OutputExpiredError("expired")))


def test_unknown_call_id_is_not_found():
    with pytest.raises(JobNotFound):
        resolve_job(raising(modal_exception.NotFoundError("no such call")))


def test_crashed_job_is_a_fixed_model_error(capsys):
    assert resolve_job(raising(RuntimeError("CUDA OOM, prompt: رقمي 01012345678"))) == failed_outcome()
    logged = capsys.readouterr().out
    assert "RuntimeError" in logged
    # Only the exception type is logged, never its message (which could carry user text).
    assert "01012345678" not in logged and "CUDA" not in logged


# --- Audit: what is stored, who can read it, how long, and what polling does -------------


def test_spawned_job_never_receives_raw_pii(client, jobs):
    client.post(
        "/chat/async",
        json={
            "message": "رقمي 01012345678 وإيميلي someone@example.com وعندي صداع",
            "history": [{"role": "user", "content": "رقمي القومي 29001010101234"}],
            "user_id": "user-123",
            "conversation_id": "conv-9",
            "location": {"city": "Cairo", "latitude": 30.04, "longitude": 31.23},
        },
    )
    stored = str(jobs.spawned[0])
    for raw in ("01012345678", "someone@example.com", "29001010101234", "user-123", "conv-9", "30.04"):
        assert raw not in stored
    assert "[PHONE]" in jobs.spawned[0]["message"] and "[EMAIL]" in jobs.spawned[0]["message"]
    assert jobs.spawned[0]["location"] == {"city": "Cairo", "area": None}


def test_owner_is_stored_only_as_a_hash(client, jobs):
    client.post("/chat/async", json={"message": "عندي صداع"}, headers={OWNER_HEADER: "user-abc"})
    assert jobs.owners == [owner_hash("user-abc")]
    assert "user-abc" not in str(jobs.owners)


def completed(owner=None, completed_at=None):
    outcome = run_chat_job({"message": "بطني بتوجعني"}, FakeOllamaClient(), owner=owner_hash(owner))
    if completed_at is not None:
        outcome["completed_at"] = completed_at
    return outcome


def test_owner_gets_their_result(client, jobs):
    jobs.outcome = completed(owner="user-abc")
    assert client.get(f"/chat/async/{JOB}", headers={OWNER_HEADER: "user-abc"}).status_code == 200


@pytest.mark.parametrize("headers", [{OWNER_HEADER: "user-xyz"}, {}])
def test_another_user_cannot_read_the_result(client, jobs, headers):
    jobs.outcome = completed(owner="user-abc")
    response = client.get(f"/chat/async/{JOB}", headers=headers)
    # Indistinguishable from an unknown id: no hint that the job exists.
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "JOB_NOT_FOUND"


def test_job_without_owner_is_readable_with_the_id_alone(client, jobs):
    jobs.outcome = completed(owner=None)
    assert client.get(f"/chat/async/{JOB}").status_code == 200


def test_pending_reveals_nothing_whoever_asks(client, jobs):
    jobs.outcome = JobPending()
    response = client.get(f"/chat/async/{JOB}", headers={OWNER_HEADER: "someone-else"})
    assert response.status_code == 202
    assert response.json() == {"status": "pending", "job_id": JOB}


def test_result_expires_through_this_api():
    jobs, model = FakeJobs(), FakeOllamaClient()
    now = [1_000_000.0]
    api = FastAPI()
    register_async_routes(api, client_factory=lambda: model, spawn=jobs.spawn, fetch=jobs.fetch,
                          result_ttl_seconds=1800, clock=lambda: now[0])
    c = TestClient(api)
    jobs.outcome = completed(completed_at=now[0])
    now[0] += 1799
    assert c.get(f"/chat/async/{JOB}").status_code == 200
    now[0] += 2
    assert c.get(f"/chat/async/{JOB}").status_code == 404


def test_full_queue_is_refused_with_a_fixed_503(client, jobs):
    jobs.full = True
    response = client.post("/chat/async", json={"message": "عندي صداع"})
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "MODEL_UNAVAILABLE", "message": "The local AI model is currently unavailable."}}


def test_emergency_is_answered_even_when_the_queue_is_full(client, jobs):
    jobs.full = True
    response = client.post("/chat/async", json={"message": "دراعي الشمال منمل ومش قادر أتكلم كويس دلوقتي"})
    assert response.status_code == 200
    assert response.json()["result"]["intent"] == "medical_emergency"


def test_polling_never_runs_the_pipeline_again(jobs, model):
    factory_calls = []
    api = FastAPI()
    register_async_routes(api, client_factory=lambda: factory_calls.append(1) or model,
                          spawn=jobs.spawn, fetch=jobs.fetch)
    c = TestClient(api)
    jobs.outcome = completed()
    for _ in range(5):
        assert c.get(f"/chat/async/{JOB}").status_code == 200
    # Five polls: no new job, no model client, no model call. Only the stored outcome is read.
    assert jobs.spawned == []
    assert factory_calls == []
    assert model.calls == []
    assert len(jobs.fetched) == 5


def test_job_outcome_records_owner_and_completion_time():
    outcome = run_chat_job({"message": "بطني بتوجعني"}, FakeOllamaClient(), owner="h", clock=lambda: 42.0)
    assert outcome["owner"] == "h"
    assert outcome["completed_at"] == 42.0
