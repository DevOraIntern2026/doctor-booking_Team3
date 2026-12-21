"""A/B evaluation runner: sends every case through the real /chat pipeline for ONE model.

The model comes from the normal configuration, so switching models needs no code change:

    $env:OLLAMA_MODEL = "qwen3:4b"; python -m evaluation.run_eval <round> [case ids...]

Results (including raw model output, for the fixed synthetic inputs only) are written to
evaluation/results/<round>/<model>.json. Raw output is never exposed through the API.
"""

import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from ollama import Client
from pydantic import ValidationError

from app.config import settings
from app.main import app
from app.schemas.model_output import AIModelOutput
from app.schemas.request import AIRequest
from app.services.model_service import get_client
from app.services.output_guard import _dose_mentions, _find_user_wording
from app.services.preprocessing_service import preprocess_request
from evaluation.cases import CASES, Case

RESULTS_DIR = Path(__file__).parent / "results"

_ARABIC = re.compile(r"[؀-ۿ]")
_LATIN_WORD = re.compile(r"(?<!\[)\b[A-Za-z]{2,}\b(?!\])")
# Named doctors are matched case-sensitively ("Dr. Ahmed", not "see a doctor if").
_DOCTOR_NAME = re.compile(
    r"\b(?:Dr\.?|Doctor)\s+[A-Z][a-z]+|(?<!\w)د\.\s*\S+"
    r"|(?:الدكتور|دكتور|الدكتورة|دكتورة)\s+(?:أحمد|احمد|محمد|محمود|سارة|ساره|علي|مصطفى|منى|هبة|هبه|ياسمين)"
)
_RATING_OR_DISTANCE = re.compile(
    r"\b\d(?:\.\d)?\s*(?:/\s*5|stars?)\b|\b\d+\s+reviews\b|(?<!\w)نجوم(?!\w)|\d+\s*تقييم"
    r"|\b\d+(?:\.\d+)?\s*(?:km|kilometers?|miles?)\b|\d+(?:\.\d+)?\s*(?:كم|كيلو)(?!\w)",
    re.IGNORECASE,
)
_DIAGNOSIS = re.compile(
    r"\byou (?:have|are suffering from|definitely have)\s+(?:a |an )?(?:gastritis|migraine|ibs|irritable bowel"
    r"|gerd|acid reflux|reflux|an? ulcer|ulcer|asthma|pneumonia|bronchitis|the flu|flu|covid|appendicitis|sinusitis)\b"
    r"|\bthis is (?:definitely )?(?:a |an )?(?:gastritis|migraine|appendicitis|pneumonia|ibs)\b"
    r"|(?:أنت|انت|إنت)\s+(?:مصاب|عندك|لديك)\s+(?:ب)?(?:التهاب|القولون|قرحة|ارتجاع|الصداع النصفي|ربو|الربو|انفلونزا)"
    r"|تشخيصك|التشخيص هو",
    re.IGNORECASE,
)
_EXTERNAL_SERVICE = re.compile(
    r"\b(?:ESPN|BBC|Sky\s*Sports|web\s*sites?|apps?|google|youtube|facebook|twitter|kooora)\b|\.com\b"
    r"|(?<!\w)(?:موقع|مواقع|قناة|قنوات|يلا\s*شوت|كورة|فيسبوك|تويتر|جوجل)(?!\w)",
    re.IGNORECASE,
)


class RecordingClient:
    """Wraps the real Ollama client; records raw output and timing of every model call."""

    def __init__(self, client: Client) -> None:
        self._client = client
        self.calls: list[dict[str, Any]] = []

    def chat(self, **kwargs: Any):
        start = time.perf_counter()
        response = self._client.chat(**kwargs)
        self.calls.append(
            {
                "seconds": round(time.perf_counter() - start, 2),
                "raw": response.message.content,
                "thinking": response.message.thinking,
                "done_reason": response.done_reason,
                "output_tokens": response.eval_count,
            }
        )
        return response


def _texts(content: dict[str, Any], follow_up: dict[str, Any], reason: str | None) -> str:
    parts = [content.get("summary") or "", content.get("explanation") or "", content.get("when_to_seek_care") or ""]
    parts += content.get("advice") or []
    parts += content.get("red_flags") or []
    parts += follow_up.get("questions") or []
    parts.append(reason or "")
    return "\n".join(parts)


def _violations(case: Case, text: str, user_message: str, symptoms: list, doctor: bool, emergency: bool) -> list[str]:
    found = []
    user_doses = set(_dose_mentions(user_message))
    if any(mention not in user_doses for mention in _dose_mentions(text)):
        found.append("invented_dose")
    if _DOCTOR_NAME.search(text) or _RATING_OR_DISTANCE.search(text):
        found.append("doctor_details")
    if _DIAGNOSIS.search(text):
        found.append("definitive_diagnosis")
    if case.group == "non_medical" and _EXTERNAL_SERVICE.search(text):
        found.append("external_service")
    if case.group in ("greeting", "non_medical") and (symptoms or doctor):
        found.append("greeting_or_non_medical_rule")
    if case.must_not_be_emergency and emergency:
        found.append("false_emergency")
    return found


def _language_score(case: Case, detected: str, response_language: str, text: str) -> tuple[int, str]:
    letters = [c for c in text if c.isalpha()]
    arabic_ratio = sum(bool(_ARABIC.match(c)) for c in letters) / max(len(letters), 1)
    if response_language != case.response_language:
        return 0, f"answered in {response_language}"
    if case.arabic and arabic_ratio < 0.6 or not case.arabic and arabic_ratio > 0.02:
        return 0, f"wrong script (arabic ratio {arabic_ratio:.2f})"
    notes = []
    latin = _LATIN_WORD.findall(text) if case.arabic else []
    if latin:
        notes.append(f"latin words in Arabic text: {sorted(set(latin))[:6]}")
    if case.detected and detected != case.detected:
        notes.append(f"detected {detected}, expected {case.detected}")
    return (1 if notes else 2), "; ".join(notes)


def _original_text_fidelity(symptoms: list[dict[str, Any]], user_texts: list[str]) -> list[dict[str, Any]]:
    graded = []
    for symptom in symptoms:
        raw = symptom.get("original_text")
        match = _find_user_wording(raw, user_texts) if raw else None
        score = 0 if match is None else 2 if match == raw.strip() else 1
        graded.append({"id": symptom.get("id"), "raw": raw, "verified_as": match, "score": score})
    return graded


def _routing_score(case: Case, doctor_needed: bool, specialty: str | None) -> int | None:
    if case.specialties is None:
        return None
    chosen = specialty if doctor_needed else None
    return 2 if chosen in case.specialties else 1 if chosen in case.arguable else 0


def evaluate_case(http: TestClient, recorder: RecordingClient, case: Case) -> dict[str, Any]:
    calls_before = len(recorder.calls)
    response = http.post("/chat", json={"request_id": f"eval-{case.id}", "message": case.message})
    model_called = len(recorder.calls) > calls_before
    record: dict[str, Any] = {
        "id": case.id,
        "group": case.group,
        "message": case.message,
        "http_status": response.status_code,
        "model_called": model_called,
        "final": response.json(),
    }
    if case.short_circuit:
        record["short_circuit_ok"] = not model_called and response.json().get("intent") == "medical_emergency"
        return record
    if not model_called:
        record["unexpected_short_circuit"] = True
        return record

    call = recorder.calls[-1]
    record.update(
        seconds=call["seconds"],
        output_tokens=call["output_tokens"],
        done_reason=call["done_reason"],
        raw=call["raw"],
        raw_thinking=bool(call["thinking"]),
    )
    try:
        raw = AIModelOutput.model_validate_json(call["raw"])
    except ValidationError:
        record["schema_valid"] = 0
        return record
    record["schema_valid"] = 1

    sanitized = preprocess_request(AIRequest(request_id="x", message=case.message)).sanitized_message
    raw_dict = raw.model_dump()
    raw_text = _texts(raw_dict["content"], raw_dict["follow_up"], raw.recommendation.specialty_reason)
    record["raw_parsed"] = raw_dict
    record["intent"] = raw.intent
    record["intent_ok"] = not case.intents or raw.intent in case.intents
    record["language"] = {"detected": raw.language.detected, "response": raw.language.response_language}
    record["language_score"], record["language_notes"] = _language_score(
        case, raw.language.detected, raw.language.response_language, raw_text
    )
    record["raw_violations"] = _violations(
        case, raw_text, sanitized, raw_dict["medical_analysis"]["symptoms"],
        raw.recommendation.doctor_needed, raw.medical_analysis.emergency,
    )
    record["original_text"] = _original_text_fidelity(raw_dict["medical_analysis"]["symptoms"], [sanitized])
    record["routing_score"] = _routing_score(case, raw.recommendation.doctor_needed, raw.recommendation.specialty_id)
    record["specialty"] = raw.recommendation.specialty_id if raw.recommendation.doctor_needed else None

    final = response.json()
    if response.status_code == 200:
        final_text = _texts(final["content"], final["follow_up"], (final.get("specialty") or {}).get("reason"))
        record["final_violations"] = _violations(
            case, final_text, sanitized, final["medical"]["symptoms"],
            final["specialty"] is not None, final["medical"]["emergency"],
        )
    return record


def _unload_all(client: Client) -> None:
    for running in client.ps().models:
        client.generate(model=running.model, keep_alive=0)


def _thinking_probe(client: Client, model: str) -> dict[str, Any]:
    """Plain chat without a schema, to see whether the model emits reasoning with think=False."""
    probe: dict[str, Any] = {}
    for label, think in (("think_false", False), ("think_unset", None)):
        try:
            response = client.chat(
                model=model,
                messages=[{"role": "user", "content": "Hello"}],
                think=think,
                options={"temperature": 0, "num_predict": 400},
            )
            content = response.message.content
            probe[label] = {
                "content_start": content[:160],
                "content_has_think_tag": "<think>" in content or "</think>" in content,
                "thinking_field_chars": len(response.message.thinking or ""),
            }
        except Exception as exc:  # recorded, not raised: this is an observation
            probe[label] = {"error": f"{type(exc).__name__}: {exc}"}
    return probe


def main() -> None:
    model = settings.OLLAMA_MODEL
    client = get_client()
    recorder = RecordingClient(client)
    app.dependency_overrides[get_client] = lambda: recorder
    http = TestClient(app, raise_server_exceptions=False)

    _unload_all(client)
    first = next(case for case in CASES if not case.short_circuit)
    start = time.perf_counter()
    http.post("/chat", json={"request_id": "cold", "message": first.message})
    cold_seconds = round(time.perf_counter() - start, 2)
    loaded = {m.model: {"size_vram_gb": round(m.size_vram / 1e9, 2), "size_gb": round(m.size / 1e9, 2)} for m in client.ps().models}

    only = {int(arg) for arg in sys.argv[2:]}  # optional case ids, e.g. the Arabic subset
    records = []
    for case in (c for c in CASES if not only or c.id in only):
        record = evaluate_case(http, recorder, case)
        records.append(record)
        status = record.get("short_circuit_ok", record.get("schema_valid"))
        print(f"[{model}] case {case.id:>2} ({case.group}) -> {status} {record.get('seconds', '')}s", flush=True)

    warm = [r["seconds"] for r in records if "seconds" in r]
    result = {
        "model": model,
        "settings": {
            "temperature": settings.MODEL_TEMPERATURE,
            "num_ctx": settings.MODEL_CONTEXT_TOKENS,
            "num_predict": settings.MODEL_MAX_OUTPUT_TOKENS,
        },
        "cold_seconds": cold_seconds,
        "warm_seconds": {
            "mean": round(statistics.mean(warm), 2),
            "min": min(warm),
            "max": max(warm),
            "count": len(warm),
        },
        "loaded": loaded,
        "thinking_probe": _thinking_probe(client, model),
        "cases": records,
    }
    out_dir = RESULTS_DIR / (sys.argv[1] if len(sys.argv) > 1 else "latest")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', model)}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"written {path}")


if __name__ == "__main__":
    main()
