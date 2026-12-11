import pytest

from app.main import app
from app.services.model_service import get_client
from tests.fakes import FakeOllamaClient


@pytest.fixture(autouse=True)
def fake_model(request: pytest.FixtureRequest):
    """Replace the Ollama client in /chat with a fake for every non-integration test."""
    if request.node.get_closest_marker("integration"):
        yield None
        return
    fake = FakeOllamaClient()
    app.dependency_overrides[get_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_client, None)
