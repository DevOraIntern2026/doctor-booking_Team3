"""Known medical-response quality issues, pinned as real-model tests.

Each test states the behaviour we want, for a defect observed on Modal staging
(bf16) on 2026-10-28. Most are now fixed by deterministic guards (see
tests/test_routing_and_quality.py for the model-independent versions) and run here
against the real model as regression tests. A test still marked xfail(strict=False)
is NOT fixed: it needs a clinical decision first. An XPASS there means the model
happened to behave; it is not a fix.

Run with: pytest -m integration tests/test_quality_known_issues.py -v
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services.model_service import get_client

pytestmark = pytest.mark.integration
client = TestClient(app)

# A single token mixing Arabic and Latin letters, e.g. "يrecur".
MIXED_SCRIPT_TOKEN = re.compile(r"[؀-ۿ][A-Za-z]|[A-Za-z][؀-ۿ]")
# Neurological warning signs with no link to tooth pain ("difficulty controlling
# movement" was observed). Deliberately NOT matched:
#   - difficulty breathing or swallowing: with facial swelling, a genuine red flag for
#     a spreading dental infection;
#   - difficulty speaking or eating *because of the pain*: dental, not neurological.
NEURO_FLAG = re.compile(r"التحكم\s+في\s+الحركة|control(?:ling)?\s+(?:your\s+)?movement", re.I)


@pytest.fixture(scope="module", autouse=True)
def require_ollama():
    try:
        names = {model.model for model in get_client().list().models}
    except Exception:
        pytest.skip("Ollama is not running")
    if settings.OLLAMA_MODEL not in names:
        pytest.skip(f"{settings.OLLAMA_MODEL} is not pulled")


def chat(message: str) -> dict:
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200, response.text
    return response.json()


def user_facing_text(body: dict) -> list[str]:
    content = body["content"]
    texts = [content["summary"], content["explanation"], content.get("when_to_seek_care") or ""]
    return texts + content["advice"] + content["red_flags"] + body["follow_up"]["questions"]


def test_cannot_eat_from_pain_is_not_anorexia():
    body = chat("سناني بتوجعني جامد من امبارح ومش عارف آكل")
    ids = {symptom["id"] for symptom in body["medical"]["symptoms"]}
    assert "anorexia" not in ids


def test_toothache_red_flags_are_not_neurological():
    body = chat("سناني بتوجعني جامد من امبارح ومش عارف آكل")
    assert not [flag for flag in body["content"]["red_flags"] if NEURO_FLAG.search(flag)]


@pytest.mark.parametrize(
    "message",
    [
        "عندي صداع نصفي شديد بيتكرر كل أسبوع من شهور ومحتاج دكتور مخ وأعصاب",
        "سناني بتوجعني جامد من امبارح ومش عارف آكل",
    ],
)
def test_arabic_answers_have_no_mixed_script_words(message):
    body = chat(message)
    offenders = [text for text in user_facing_text(body) if MIXED_SCRIPT_TOKEN.search(text)]
    assert not offenders


def test_blood_pressure_mention_asks_for_the_reading():
    body = chat("عايز أكشف عند دكتور قلب عشان ضغطي بيعلى من فترة")
    assert body["specialty"] and body["specialty"]["id"] == "cardiology"
    # Asking for the reading and the warning signs lets the existing deterministic rules
    # escalate on the next turn. Whether urgency itself should rise is a clinical question.
    assert body["follow_up"]["needed"] is True
    assert any("قراءة" in q for q in body["follow_up"]["questions"])


def test_explicit_neurology_request_routes_to_neurology():
    body = chat("عايز أكشف عند دكتور مخ وأعصاب عشان عندي صداع نصفي بيتكرر كل أسبوع")
    assert body["specialty"] and body["specialty"]["id"] == "neurology"


def test_doctor_request_without_a_problem_guesses_no_specialty():
    # With live doctor lookup a guessed specialty becomes a concrete, wrong doctor
    # recommendation, so this matters more than the wording issues.
    body = chat("عايز دكتور")
    assert body["specialty"] is None
    assert body["recommended_doctors"] == []


@pytest.mark.xfail(
    strict=False,
    reason="days of palpitations got low urgency, no specialty and no questions; expectation needs clinical sign-off",
)
def test_persistent_palpitations_are_not_dismissed():
    body = chat("بحس بخفقان في قلبي من كام يوم، مفيش ألم في الصدر ولا ضيق نفس ولا دوخة")
    assert body["medical"]["emergency"] is False
    assert body["specialty"] is not None or body["follow_up"]["needed"]
