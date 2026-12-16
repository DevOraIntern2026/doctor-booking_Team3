"""Calls the local Qwen3-4B model through Ollama and validates its structured output.

Raw prompts, raw model output and exception details are never logged or returned:
callers only ever see a ModelServiceError with a fixed code and message.
"""

from functools import lru_cache
from typing import Literal

import httpx
from ollama import Client, RequestError, ResponseError
from pydantic import ValidationError

from app.config import settings
from app.schemas.model_output import AIModelOutput

ModelErrorCode = Literal["MODEL_UNAVAILABLE", "MODEL_TIMEOUT", "MODEL_INVALID_OUTPUT", "MODEL_ERROR"]

_ERRORS: dict[ModelErrorCode, tuple[int, str]] = {
    "MODEL_UNAVAILABLE": (503, "The local AI model is currently unavailable."),
    "MODEL_TIMEOUT": (504, "The AI model did not respond in time."),
    "MODEL_INVALID_OUTPUT": (502, "The AI model returned an invalid response."),
    "MODEL_ERROR": (502, "The AI model failed to process the request."),
}

# Ollama turns this JSON schema into a grammar, so generation is constrained to the schema.
_OUTPUT_SCHEMA = AIModelOutput.model_json_schema()


class ModelServiceError(Exception):
    def __init__(self, code: ModelErrorCode) -> None:
        self.code = code
        self.status_code, self.message = _ERRORS[code]
        super().__init__(code)


@lru_cache(maxsize=1)
def get_client() -> Client:
    """One reusable HTTP client; the Ollama server itself keeps the model loaded."""
    return Client(host=settings.OLLAMA_HOST, timeout=settings.MODEL_TIMEOUT_SECONDS)


def generate_medical_response(messages: list[dict[str, str]], client: Client) -> AIModelOutput:
    try:
        response = client.chat(
            model=settings.OLLAMA_MODEL,
            messages=messages,
            format=_OUTPUT_SCHEMA,
            stream=False,
            think=False,  # final structured answer only, no reasoning trace
            options={
                "temperature": settings.MODEL_TEMPERATURE,
                "num_ctx": settings.MODEL_CONTEXT_TOKENS,
                "num_predict": settings.MODEL_MAX_OUTPUT_TOKENS,
            },
        )
    # "from None" keeps library internals (host, paths, raw bodies) out of the error chain.
    except httpx.ConnectTimeout:
        raise ModelServiceError("MODEL_UNAVAILABLE") from None
    except httpx.TimeoutException:
        raise ModelServiceError("MODEL_TIMEOUT") from None
    except ConnectionError:  # raised by the ollama client when the server is not running
        raise ModelServiceError("MODEL_UNAVAILABLE") from None
    except ResponseError as exc:
        # 404: the model has not been pulled.
        code: ModelErrorCode = "MODEL_UNAVAILABLE" if exc.status_code == 404 else "MODEL_ERROR"
        raise ModelServiceError(code) from None
    except (httpx.HTTPError, RequestError):
        raise ModelServiceError("MODEL_ERROR") from None

    try:
        return AIModelOutput.model_validate_json(response.message.content or "")
    except ValidationError:
        # Never fill in missing fields or fall back to invented content.
        raise ModelServiceError("MODEL_INVALID_OUTPUT") from None
