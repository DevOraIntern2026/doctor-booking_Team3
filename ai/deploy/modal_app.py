"""Modal deployment of the Devora medical AI service.

Deliberately two containers:

    POST /chat
      -> CPU container: FastAPI validation, PII sanitization, deterministic
         safety pre-check, prompt building, structured-output validation,
         output guards
           - clear current emergency -> fixed safety response, returns here
           - otherwise               -> remote call into the GPU container
      -> GPU container: Qwen3-4B-Instruct-2507 under vLLM, with the existing
         AIModelOutput JSON schema enforced by constrained decoding

Splitting them matters twice over: a deterministic emergency provisions no GPU
at all (so it cannot incur GPU cost and answers in milliseconds), and the GPU
scales to zero between requests.

Local Ollama development is untouched. The only wiring into the existing code is
one FastAPI dependency override, so no module under app/ is modified.

Deploy from the repository root:
    modal deploy deploy/modal_app.py
"""

import os

import modal

APP_NAME = "devora-medical-ai"

# Same model family and the same non-thinking Instruct-2507 behavior as the local
# qwen3:4b-instruct-2507-q4_K_M. Local is Q4_K_M, this is bf16, so outputs are
# compared by semantic invariants rather than exact text.
MODEL_NAME = "Qwen/Qwen3-4B-Instruct-2507"

# Ordered preference: Modal tries L4 first and uses A10 only when no L4 can be
# allocated. Both are 24 GB with native bf16 (the checkpoint is bf16), so behaviour
# matches. Added after two L4 shortages (2026-10-28, ~23 min; 2026-10-31, 37+ min)
# during which every non-emergency request waited; A10 allocated in ~5 s both times.
# A10 bills at $1.10/hr vs $0.80/hr, only while it runs. Override with DEVORA_GPU
# (comma-separated, e.g. "L4" to disable the fallback).
GPU_TYPE = [gpu.strip() for gpu in os.environ.get("DEVORA_GPU", "L4,A10").split(",") if gpu.strip()]

# The checkpoint's native context is 262144 tokens. Left unbounded the KV cache
# alone would exhaust the GPU, so it is capped to the value local development
# uses (app/config/settings.py MODEL_CONTEXT_TOKENS).
MAX_MODEL_LEN = 8192
MAX_OUTPUT_TOKENS = 2048

MINUTES = 60

app = modal.App(APP_NAME)

# Weights survive container churn, so the ~8 GB download happens once.
hf_cache = modal.Volume.from_name("devora-hf-cache", create_if_missing=True)
# torch.compile / CUDA-graph artifacts, which shorten later cold starts.
vllm_cache = modal.Volume.from_name("devora-vllm-cache", create_if_missing=True)

vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.21.0", "huggingface_hub[hf_xet]")
    .env(
        {
            "HF_XET_HIGH_PERFORMANCE": "1",
            "HF_HOME": "/root/.cache/huggingface",
            "VLLM_CACHE_ROOT": "/root/.cache/vllm",
        }
    )
)

# Versions pinned to the set verified locally, so the pipeline behaves identically.
api_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "fastapi==0.162.0",
        "pydantic==2.14.1",
        "ollama==0.6.3",
        "httpx==0.28.1",
    )
    # Doctors API integration, ENABLED on staging. Verified live: the two read-only
    # GETs (/api/patient/patientviewspec, /api/patient/filterdoctor) answer 200
    # with no credentials and match the backend reference schema; from Modal
    # us-east they succeeded 30/30 at 0.13-0.28 s. Only a specialty ObjectId is
    # sent upstream. Set "false" and redeploy to switch it off.
    #
    # If the backend later requires auth, put DOCTORS_API_TOKEN in a Modal Secret,
    # never here.
    .env(
        {
            "DOCTORS_API_ENABLED": "true",
            "DOCTORS_API_BASE_URL": "https://vercel-hospital-management-system.vercel.app",
            # `governorate` is an exact, case-sensitive upstream filter (verified:
            # "cairo" matches, "Cairo" / "القاهرة" return nothing), so it stays
            # off; location is used only to reorder results.
            "DOCTORS_FILTER_BY_GOVERNORATE": "false",
            "MAX_RECOMMENDED_DOCTORS": "3",
            "DOCTORS_API_TIMEOUT_SECONDS": "5",
        }
    )
    .add_local_python_source("app")
    .add_local_python_source("deploy")
)


@app.cls(
    image=vllm_image,
    gpu=GPU_TYPE,
    volumes={
        "/root/.cache/huggingface": hf_cache,
        "/root/.cache/vllm": vllm_cache,
    },
    min_containers=0,  # never keep a GPU warm
    max_containers=1,  # at most one GPU at a time
    scaledown_window=2 * MINUTES,
    timeout=10 * MINUTES,
    startup_timeout=20 * MINUTES,  # first start downloads the weights
)
@modal.concurrent(max_inputs=1)  # one generation per container
class QwenEngine:
    """Holds the model for the container's lifetime; loaded once, not per request."""

    @modal.enter()
    def load(self) -> None:
        from vllm import LLM, SamplingParams

        self.llm = LLM(
            model=MODEL_NAME,
            dtype="bfloat16",
            max_model_len=MAX_MODEL_LEN,
            gpu_memory_utilization=0.90,
            disable_log_stats=True,
        )
        # Readiness check: force a real forward pass so CUDA graphs are captured
        # here rather than inside the first user request.
        self.llm.chat(
            [{"role": "user", "content": "ok"}],
            SamplingParams(temperature=0, max_tokens=1),
        )

    @staticmethod
    def _structured_output(schema: dict) -> dict:
        """JSON-schema constrained decoding, the equivalent of Ollama's `format`.

        vLLM renamed this: guided_decoding/GuidedDecodingParams up to 0.11.x,
        structured_outputs/StructuredOutputsParams from 0.12.0. Both are accepted
        so the pin can move without breaking here.
        """
        try:
            from vllm.sampling_params import StructuredOutputsParams

            return {"structured_outputs": StructuredOutputsParams(json=schema)}
        except ImportError:
            from vllm.sampling_params import GuidedDecodingParams

            return {"guided_decoding": GuidedDecodingParams(json=schema)}

    @modal.method()
    def generate(
        self,
        messages: list[dict],
        schema: dict | None = None,
        temperature: float = 0.0,
        max_tokens: int = MAX_OUTPUT_TOKENS,
    ) -> str:
        """Return the raw generated text. The caller validates it against AIModelOutput."""
        from vllm import SamplingParams

        kwargs: dict = {
            "temperature": temperature,
            "max_tokens": min(max_tokens, MAX_OUTPUT_TOKENS),
        }
        if schema:
            kwargs.update(self._structured_output(schema))

        # LLM.chat applies the model's own chat template, which keeps the
        # non-thinking Instruct-2507 behavior.
        outputs = self.llm.chat(messages, SamplingParams(**kwargs))
        return outputs[0].outputs[0].text

    @modal.method()
    def info(self) -> dict:
        """Diagnostics for benchmarking. No user data involved."""
        import torch

        free, total = torch.cuda.mem_get_info()
        return {
            "model": MODEL_NAME,
            "gpu": torch.cuda.get_device_name(0),
            "max_model_len": MAX_MODEL_LEN,
            "gpu_memory_total_gib": round(total / 1024**3, 2),
            "gpu_memory_used_gib": round((total - free) / 1024**3, 2),
        }


@app.function(
    image=api_image,
    # No secrets: the job never checks tokens and the Doctors API needs none.
    min_containers=0,
    max_containers=2,
    scaledown_window=2 * MINUTES,
    # Covers a GPU cold start (~200 s) plus inference with a wide margin. Not
    # bound by Modal's 150 s HTTP limit, since no HTTP request waits on it.
    timeout=15 * MINUTES,
    cpu=1.0,
    memory=2048,
)
def chat_job(payload: dict, owner: str | None = None) -> dict:
    """Background body of POST /chat/async: the full /chat pipeline.

    ``payload`` is already PII-redacted (see async_jobs.sanitized_payload) and ``owner`` is
    an owner hash, never the raw value. Read-only and idempotent, so Modal can safely restart
    it if its container is preempted (which, for a synchronous /chat, surfaces as a plain-text
    500). One job is one model call.
    """
    from deploy.async_jobs import run_chat_job
    from deploy.vllm_client import ModalVLLMClient

    return run_chat_job(payload, ModalVLLMClient(QwenEngine()), owner=owner)


# Each queued job eventually costs GPU time, so a flood is refused rather than queued without
# limit. Emergencies never reach the queue.
MAX_QUEUED_JOBS = 20


def _spawn_job(payload: dict, owner: str | None) -> str:
    from deploy.async_jobs import JobQueueFull

    try:
        backlog = chat_job.get_current_stats().backlog
    except Exception:
        backlog = 0  # stats unavailable: fall back to Modal's own queueing
    if backlog >= MAX_QUEUED_JOBS:
        raise JobQueueFull
    return chat_job.spawn(payload, owner).object_id


def _fetch_job(job_id: str) -> dict:
    """Outcome of a chat_job call, without waiting (mapping in deploy/async_jobs.py)."""
    from deploy.async_jobs import resolve_job

    return resolve_job(lambda: modal.FunctionCall.from_id(job_id).get(timeout=0))


@app.function(
    image=api_image,
    secrets=[modal.Secret.from_name("devora-api-token")],
    min_containers=0,
    max_containers=2,
    scaledown_window=5 * MINUTES,
    timeout=10 * MINUTES,
    cpu=1.0,
    memory=2048,
)
@modal.concurrent(max_inputs=8)  # bounded request concurrency
@modal.asgi_app()
def api():
    """Serves the existing FastAPI app, with cloud auth and the debug route removed."""
    import secrets as _secrets

    from fastapi import Request
    from fastapi.responses import JSONResponse

    from app.main import app as medical_app
    from app.services.model_service import get_client
    from deploy.vllm_client import ModalVLLMClient

    # /preprocess is a development/debug route that returns the raw PII values it
    # detected. It must not exist on a deployed service.
    medical_app.router.routes = [
        route
        for route in medical_app.router.routes
        if getattr(route, "path", None) != "/preprocess"
    ]

    expected_token = os.environ["DEVORA_API_TOKEN"]

    @medical_app.middleware("http")
    async def require_bearer_token(request: Request, call_next):
        # /health is left open for the backend team's liveness probes: it returns
        # only {"status": "ok"} and reads no user data. Everything else, /chat
        # included, requires the shared token.
        if request.url.path != "/health":
            scheme, _, token = request.headers.get("authorization", "").partition(" ")
            if scheme.lower() != "bearer" or not _secrets.compare_digest(
                token, expected_token
            ):
                return JSONResponse(
                    status_code=401,
                    content={
                        "detail": {
                            "code": "UNAUTHORIZED",
                            "message": "Missing or invalid bearer token.",
                        }
                    },
                )
        return await call_next(request)

    # The one piece of wiring: swap the Ollama client for the Modal GPU adapter.
    # Everything upstream and downstream of the model call is unchanged.
    engine = QwenEngine()
    medical_app.dependency_overrides[get_client] = lambda: ModalVLLMClient(engine)

    # Asynchronous variant for gateways with short execution limits (see
    # deploy/async_jobs.py). Behind the same bearer token as /chat.
    from deploy.async_jobs import register_async_routes

    register_async_routes(
        medical_app,
        client_factory=lambda: ModalVLLMClient(engine),
        spawn=_spawn_job,
        fetch=_fetch_job,
    )

    return medical_app
