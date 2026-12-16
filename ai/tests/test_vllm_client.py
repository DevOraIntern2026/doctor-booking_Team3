"""deploy/vllm_client.py: the Ollama-compatible adapter over the Modal GPU engine."""

import json

import httpx
import pytest
from ollama import RequestError

from app.services.model_service import ModelServiceError, generate_medical_response
from deploy.vllm_client import ModalVLLMClient
from tests.fakes import model_output

modal_exception = pytest.importorskip("modal.exception")


class FakeEngine:
    """Mimics a Modal class handle: engine.generate.remote(**kwargs) -> str."""

    def __init__(self, result=None) -> None:
        self.calls: list[dict] = []
        self._result = json.dumps(model_output()) if result is None else result
        self.generate = self

    def remote(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self._result, BaseException):
            raise self._result
        return self._result


def chat(engine):
    return generate_medical_response([{"role": "user", "content": "hi"}], ModalVLLMClient(engine))


def test_returns_the_generated_text_as_an_ollama_response():
    engine = FakeEngine()
    output = chat(engine)
    assert output.intent == "symptom_query"
    sent = engine.calls[0]
    assert isinstance(sent["schema"], dict)  # constrained decoding schema forwarded
    assert sent["temperature"] == 0.0


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError(),
        # What Modal actually raises when the GPU call exceeds its limit. It is not a
        # built-in TimeoutError, so it must be handled explicitly.
        modal_exception.FunctionTimeoutError("timed out"),
    ],
)
def test_timeouts_map_to_model_timeout(error):
    with pytest.raises(ModelServiceError) as excinfo:
        chat(FakeEngine(error))
    assert excinfo.value.code == "MODEL_TIMEOUT"
    assert excinfo.value.status_code == 504


def test_other_failures_map_to_model_error_without_internals():
    with pytest.raises(ModelServiceError) as excinfo:
        chat(FakeEngine(RuntimeError("CUDA out of memory at /root/vllm")))
    assert excinfo.value.code == "MODEL_ERROR"
    assert "CUDA" not in str(excinfo.value)
    assert excinfo.value.__cause__ is None


def test_adapter_raises_the_exceptions_model_service_expects():
    with pytest.raises(httpx.TimeoutException):
        ModalVLLMClient(FakeEngine(TimeoutError())).chat(messages=[], options={})
    with pytest.raises(RequestError):
        ModalVLLMClient(FakeEngine(RuntimeError())).chat(messages=[], options={})
