"""Ollama-compatible client that runs inference on a Modal GPU instead.

`app/services/model_service.py` calls `client.chat(...)` and reads
`response.message.content`; `app/main.py` injects that client through
`Depends(get_client)`. This adapter exposes the same surface, so the cloud
deployment overrides one FastAPI dependency and nothing else: PII sanitization,
the deterministic safety pre-check, the prompt builder and all output guards run
exactly as they do against local Ollama.

Errors are translated into the exceptions `model_service` already handles, so a
provider failure still produces its fixed error codes and never leaks internals.
"""

from typing import Any

import httpx
from ollama import ChatResponse, Message, RequestError

# Mirrors app/config/settings.py MODEL_MAX_OUTPUT_TOKENS; used only when the
# caller omits num_predict.
_DEFAULT_MAX_TOKENS = 2048

# Modal raises its own TimeoutError family (FunctionTimeoutError when the GPU call
# exceeds its limit), which is NOT the built-in TimeoutError. Both must map to
# MODEL_TIMEOUT, not fall through to MODEL_ERROR.
_TIMEOUT_ERRORS: tuple[type[BaseException], ...] = (TimeoutError,)
try:
    from modal.exception import TimeoutError as _ModalTimeoutError

    _TIMEOUT_ERRORS += (_ModalTimeoutError,)
except ImportError:  # local development without the Modal SDK
    pass


class ModalVLLMClient:
    """Minimal stand-in for `ollama.Client`, backed by a Modal GPU container."""

    def __init__(self, engine: Any) -> None:
        # A Modal class handle. Calling .remote() starts a GPU container on demand;
        # for a deterministic emergency /chat returns before reaching this client,
        # so no GPU is provisioned at all.
        self._engine = engine

    def chat(self, **kwargs: Any) -> ChatResponse:
        options = kwargs.get("options") or {}
        try:
            text = self._engine.generate.remote(
                messages=list(kwargs["messages"]),
                schema=kwargs.get("format"),
                temperature=float(options.get("temperature", 0)),
                max_tokens=int(options.get("num_predict", _DEFAULT_MAX_TOKENS)),
            )
        except _TIMEOUT_ERRORS:
            # -> MODEL_TIMEOUT (504)
            raise httpx.TimeoutException("model did not respond in time") from None
        except Exception:
            # -> MODEL_ERROR (502). "from None" keeps Modal/vLLM internals, the
            # prompt and any raw model text out of the error chain.
            raise RequestError("model call failed") from None

        return ChatResponse(
            model=kwargs.get("model", ""),
            message=Message(role="assistant", content=text),
        )
