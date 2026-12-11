"""Asynchronous /chat for callers that cannot hold one request open for minutes.

Why it exists: a cold /chat (GPU scaled to zero) takes ~7-8 minutes end to end.
Modal's HTTP layer answers 303 after 150 s, and a Vercel function stops at 300 s
on Hobby (the default on Pro too). A synchronous call therefore fails exactly when
the GPU is cold. Here every HTTP request returns in about a second, and the work
runs as a Modal function call that outlives any single request.

    POST /chat/async            same request body as /chat
      clear emergency -> 200 {"status": "complete", "job_id": null, "result": {...}}
                         answered inline: no job, no model, no Doctors API call
      otherwise       -> 202 {"status": "pending", "job_id": "fc-...", "request_id": "..."}

    GET /chat/async/{job_id}
      -> 202 {"status": "pending", "job_id": ...}
      -> 200 {"status": "complete", "job_id": ..., "result": <FinalAIResponse>}
      -> 502 / 503 / 504 {"status": "error", "job_id": ..., "error": {"code", "message"}}
      -> 404 {"detail": {"code": "JOB_NOT_FOUND", ...}}

A job runs the same pipeline as /chat (``app.main.chat``), so PII sanitization,
the safety pre-check, the output guards and the doctor lookup are identical.
/chat itself is unchanged.

Modal is not imported here: the caller injects ``spawn`` and ``fetch``, which keeps
this module testable locally with fakes.
"""

import hashlib
import hmac
import re
import time
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse

from app.main import chat
from app.schemas.internal import PreprocessedRequest
from app.schemas.request import AIRequest
from app.services.model_service import ModelServiceError
from app.services.preprocessing_service import preprocess_request

# Modal function-call ids look like "fc-01K...". Anything else is rejected before it
# reaches the Modal API.
_JOB_ID = re.compile(r"^fc-[A-Za-z0-9]{8,64}$")

# Modal keeps a spawned call's output for up to 7 days and offers no way to delete it. This
# API stops serving a result after this many seconds, so a medical answer is reachable through
# /chat/async for minutes, not a week.
DEFAULT_RESULT_TTL_SECONDS = 30 * 60

# Optional per-user binding. The gateway sends an opaque value (for example an HMAC of the app
# user id); only its SHA-256 is stored with the job, and a completed result is returned only to
# a request carrying the same value. Without it, the unguessable job id is the only credential.
OWNER_HEADER = "X-Devora-Owner"


class JobPending(Exception):
    """The job has not finished yet."""


class JobNotFound(Exception):
    """Unknown, malformed or expired job id."""


class JobQueueFull(Exception):
    """Too many jobs are already waiting; the caller should retry later."""


def owner_hash(owner: str | None) -> str | None:
    return hashlib.sha256(owner.encode("utf-8")).hexdigest() if owner else None


def sanitized_payload(preprocessed: PreprocessedRequest) -> dict:
    """What a background job receives: the request after PII redaction, minus identifiers.

    Modal stores a spawned call's input, so the raw message (phone numbers, national ids,
    emails) must never be the input. The job re-runs the same pipeline on this text, and the
    redaction is idempotent ("[PHONE]" stays "[PHONE]"), so the answer is unchanged. user_id,
    conversation_id and coordinates are not used by the answer and are left out.
    """
    location = preprocessed.location
    return {
        "request_id": preprocessed.request_id,
        "message": preprocessed.sanitized_message,
        "history": [message.model_dump(mode="json") for message in preprocessed.history],
        "location": {"city": location.city, "area": location.area} if location else None,
    }


def _error_outcome(code: str) -> dict:
    error = ModelServiceError(code)
    return {
        "ok": False,
        "status_code": error.status_code,
        "error": {"code": error.code, "message": error.message},
    }


def failed_outcome() -> dict:
    """Outcome for a job that crashed or returned something unusable."""
    return _error_outcome("MODEL_ERROR")


def timed_out_outcome() -> dict:
    """Outcome for a job that exceeded its execution limit."""
    return _error_outcome("MODEL_TIMEOUT")


def resolve_job(get_result: Callable[[], Any]) -> Any:
    """Turn a non-blocking result lookup into an outcome, JobPending or JobNotFound.

    ``get_result`` is ``modal.FunctionCall.from_id(id).get(timeout=0)``. Verified on
    Modal 1.6.2: while the call is still running it raises the BUILT-IN TimeoutError
    (not modal.exception.TimeoutError). Modal's own FunctionTimeoutError and
    OutputExpiredError are subclasses of modal.exception.TimeoutError, so they are
    told apart from "still running" before the generic case.
    """
    try:
        from modal.exception import (
            FunctionTimeoutError,
            InvalidError,
            NotFoundError,
            OutputExpiredError,
        )
        from modal.exception import TimeoutError as ModalTimeoutError
    except ImportError:  # local development without the Modal SDK
        FunctionTimeoutError = OutputExpiredError = ModalTimeoutError = type("_Never", (Exception,), {})
        NotFoundError = InvalidError = FunctionTimeoutError

    try:
        return get_result()
    except FunctionTimeoutError:  # the job itself exceeded its execution limit
        return timed_out_outcome()
    except OutputExpiredError:
        raise JobNotFound from None
    except (TimeoutError, ModalTimeoutError):  # not finished yet
        raise JobPending from None
    except (NotFoundError, InvalidError):
        raise JobNotFound from None
    except Exception as exc:
        # The job raised. Its traceback stays in Modal; the caller gets a fixed code.
        # Only the exception type is logged: never the payload or the message.
        print(f"[chat_job] result lookup failed: {type(exc).__name__}")
        return failed_outcome()


def run_chat_job(
    payload: dict, client: Any, *, owner: str | None = None, clock: Callable[[], float] = time.time
) -> dict:
    """Body of the background job: the /chat pipeline, as a JSON-safe outcome.

    Model failures become a fixed error outcome rather than an exception, so the
    poller can report the same codes /chat would. ``owner`` is an owner hash (never the raw
    value) and ``completed_at`` drives the result TTL. Nothing here logs user text.
    """
    request = AIRequest.model_validate(payload)
    try:
        response = chat(request, client)
    except ModelServiceError as exc:
        outcome = {
            "ok": False,
            "status_code": exc.status_code,
            "error": {"code": exc.code, "message": exc.message},
        }
    else:
        outcome = {"ok": True, "result": response.model_dump(mode="json")}
    return {**outcome, "owner": owner, "completed_at": clock()}


def _outcome_response(job_id: str | None, outcome: Any) -> JSONResponse:
    if not isinstance(outcome, dict):
        outcome = failed_outcome()
    if outcome.get("ok") is True and isinstance(outcome.get("result"), dict):
        return JSONResponse(
            status_code=200,
            content={"status": "complete", "job_id": job_id, "result": outcome["result"]},
        )
    fallback = failed_outcome()
    return JSONResponse(
        status_code=outcome.get("status_code") or fallback["status_code"],
        content={
            "status": "error",
            "job_id": job_id,
            "error": outcome.get("error") or fallback["error"],
        },
    )


def _not_found() -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={
            "detail": {
                "code": "JOB_NOT_FOUND",
                "message": "Unknown or expired job.",
            }
        },
    )


def _busy() -> JSONResponse:
    error = ModelServiceError("MODEL_UNAVAILABLE")
    return JSONResponse(status_code=error.status_code, content={"detail": {"code": error.code, "message": error.message}})


def _owner_allowed(outcome: Any, owner: str | None) -> bool:
    expected = outcome.get("owner") if isinstance(outcome, dict) else None
    if expected is None:  # job created without an owner: the job id alone is the credential
        return True
    supplied = owner_hash(owner)
    return supplied is not None and hmac.compare_digest(supplied, expected)


def _expired(outcome: Any, ttl_seconds: float, now: float) -> bool:
    completed_at = outcome.get("completed_at") if isinstance(outcome, dict) else None
    return isinstance(completed_at, (int, float)) and now - completed_at > ttl_seconds


def register_async_routes(
    app: FastAPI,
    *,
    client_factory: Callable[[], Any],
    spawn: Callable[[dict, str | None], str],
    fetch: Callable[[str], dict],
    result_ttl_seconds: float = DEFAULT_RESULT_TTL_SECONDS,
    clock: Callable[[], float] = time.time,
) -> None:
    """Add POST /chat/async and GET /chat/async/{job_id} to ``app``.

    ``spawn(payload, owner_hash)`` starts the background job and returns its id, or raises
    JobQueueFull. ``fetch(job_id)`` returns the job's outcome, or raises JobPending /
    JobNotFound. Polling never runs the pipeline: it only reads a stored outcome.
    """

    @app.post("/chat/async")
    def chat_async(
        request: AIRequest,
        owner: str | None = Header(default=None, alias=OWNER_HEADER, max_length=256),
    ) -> JSONResponse:
        preprocessed = preprocess_request(request)
        payload = sanitized_payload(preprocessed)
        # A clear emergency is answered immediately and never queued: the fixed
        # safety message must not wait behind a GPU cold start or a full queue.
        if preprocessed.safety.emergency_detected:
            return _outcome_response(None, run_chat_job(payload, client_factory()))
        try:
            job_id = spawn(payload, owner_hash(owner))
        except JobQueueFull:
            return _busy()
        return JSONResponse(
            status_code=202,
            content={"status": "pending", "job_id": job_id, "request_id": request.request_id},
        )

    @app.get("/chat/async/{job_id}")
    def chat_async_result(
        job_id: str,
        owner: str | None = Header(default=None, alias=OWNER_HEADER, max_length=256),
    ) -> JSONResponse:
        if not _JOB_ID.fullmatch(job_id):
            return _not_found()
        try:
            outcome = fetch(job_id)
        except JobPending:
            # No result yet, so there is nothing to protect; the owner is checked on completion.
            return JSONResponse(status_code=202, content={"status": "pending", "job_id": job_id})
        except JobNotFound:
            return _not_found()
        # Someone else's job and an expired result look exactly like an unknown id.
        if not _owner_allowed(outcome, owner) or _expired(outcome, result_ttl_seconds, clock()):
            return _not_found()
        return _outcome_response(job_id, outcome)
