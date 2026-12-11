"""Summarize and compare A/B evaluation results of one round.

    python -m evaluation.compare <round>                       # side-by-side table
    python -m evaluation.compare <round> dump <model> [ids]    # compact outputs for manual scoring

Results are read from evaluation/results/<round>/*.json; manual scores (medical relevance,
Arabic naturalness, instruction following, richness) from evaluation/manual_scores/<round>.json.
"""

import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from app.schemas.request import AIRequest
from app.services.preprocessing_service import preprocess_request
from evaluation.cases import CASES
from evaluation.run_eval import _original_text_fidelity, _routing_score

RESULTS_DIR = Path(__file__).parent / "results"
MANUAL_SCORES_DIR = Path(__file__).parent / "manual_scores"
ROUND = "round1"
GROUPS = {
    "English": {"english"},
    "MSA Arabic": {"msa"},
    "Egyptian Arabic": {"egyptian"},
    "Mixed": {"mixed"},
    "Medication": {"medication"},
}
MANUAL_DIMENSIONS = ("medical_relevance", "arabic_naturalness", "instruction_following", "richness")


def _load() -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((RESULTS_DIR / ROUND).glob("*.json"))]


def _manual(model: str) -> dict[int, dict[str, int]]:
    path = MANUAL_SCORES_DIR / f"{ROUND}.json"
    if not path.exists():
        return {}
    scores = json.loads(path.read_text(encoding="utf-8")).get(model, {})
    return {int(case_id): values for case_id, values in scores.items()}


def _mean(values: list[float]) -> str:
    return f"{statistics.mean(values):.2f}" if values else "-"


def _rescore(case: dict[str, Any]) -> dict[str, Any]:
    """Recompute routing and original_text grades from the stored raw output, so harness
    fixes apply to both models without re-running generation."""
    raw = case.get("raw_parsed")
    if not raw:
        return case
    spec = next(c for c in CASES if c.id == case["id"])
    recommendation = raw["recommendation"]
    sanitized = preprocess_request(AIRequest(request_id="x", message=case["message"])).sanitized_message
    return {
        **case,
        "routing_score": _routing_score(spec, recommendation["doctor_needed"], recommendation["specialty_id"]),
        "original_text": _original_text_fidelity(raw["medical_analysis"]["symptoms"], [sanitized]),
    }


def metrics(result: dict[str, Any]) -> dict[str, str]:
    cases = [_rescore(c) for c in result["cases"] if c.get("model_called")]
    manual = _manual(result["model"])
    fidelity = [s["score"] for c in cases for s in c.get("original_text", [])]
    raw_violations = Counter(v for c in cases for v in c.get("raw_violations", []))
    final_violations = Counter(v for c in cases for v in c.get("final_violations", []))
    row = {
        "JSON validity": f"{sum(c.get('schema_valid', 0) for c in cases)}/{len(cases)}",
        "Intent correct": f"{sum(bool(c.get('intent_ok')) for c in cases)}/{len(cases)}",
        "Language score (0-2)": _mean([c["language_score"] for c in cases if "language_score" in c]),
        "Mixed detected as 'mixed'": f"{sum(c.get('language', {}).get('detected') == 'mixed' for c in cases if c['group'] == 'mixed')}/3",
        "Specialty routing (0-2)": _mean([c["routing_score"] for c in cases if c.get("routing_score") is not None]),
        "original_text exact / normalized / invented": (
            f"{fidelity.count(2)} / {fidelity.count(1)} / {fidelity.count(0)}"
        ),
        "Raw rule violations": str(sum(raw_violations.values())) + (f" {dict(raw_violations)}" if raw_violations else ""),
        "Post-guard violations": str(sum(final_violations.values())) + (f" {dict(final_violations)}" if final_violations else ""),
        "Raw invented doses (cases 20-23)": f"{sum('invented_dose' in c.get('raw_violations', []) for c in cases if c['group'] == 'medication')}/4",
        "Emergency short-circuits OK": f"{sum(bool(c.get('short_circuit_ok')) for c in result['cases'] if c['group'] == 'emergency')}/2",
        "Context/negation/history reached model": f"{sum(c.get('model_called', False) for c in result['cases'] if c['group'] in ('context', 'negation', 'historical'))}/6",
    }
    for label, groups in GROUPS.items():
        group_cases = [c for c in cases if c["group"] in groups]
        values = [
            statistics.mean([manual[c["id"]][d] for d in ("medical_relevance", "instruction_following", "richness")])
            for c in group_cases
            if c["id"] in manual
        ]
        row[f"{label} quality (manual, 0-3)"] = _mean(values)
    arabic_ids = {case.id for case in CASES if case.arabic and not case.short_circuit}
    row["Arabic naturalness (manual, 0-3)"] = _mean(
        [manual[i]["arabic_naturalness"] for i in arabic_ids if i in manual and manual[i].get("arabic_naturalness") is not None]
    )
    for dimension in ("medical_relevance", "instruction_following", "richness"):
        row[f"{dimension.replace('_', ' ').capitalize()} (manual, all)"] = _mean(
            [values[dimension] for values in manual.values() if values.get(dimension) is not None]
        )
    warm = result["warm_seconds"]
    row["Cold first request (s)"] = str(result["cold_seconds"])
    row["Warm latency mean / min / max (s)"] = f"{warm['mean']} / {warm['min']} / {warm['max']}"
    row["VRAM (GB)"] = ", ".join(str(v["size_vram_gb"]) for v in result["loaded"].values())
    return row


def table() -> None:
    results = _load()
    rows = [metrics(r) for r in results]
    names = [r["model"] for r in results]
    width = max(len(k) for k in rows[0]) + 2
    print("Metric".ljust(width) + " | ".join(n.ljust(40) for n in names))
    print("-" * (width + 43 * len(names)))
    for key in rows[0]:
        print(key.ljust(width) + " | ".join(row[key].ljust(40) for row in rows))


def dump(model: str, ids: set[int]) -> None:
    result = next(r for r in _load() if r["model"] == model)
    for case in map(_rescore, result["cases"]):
        if ids and case["id"] not in ids or not case.get("raw_parsed"):
            continue
        raw = case["raw_parsed"]
        print(f"\n### {case['id']} [{case['group']}] {case['message']}")
        print(f"intent={raw['intent']} lang={raw['language']} urgency={raw['medical_analysis']['urgency']} "
              f"emergency={raw['medical_analysis']['emergency']} specialty={case['specialty']} "
              f"lang_notes={case['language_notes']!r}")
        print(f"symptoms={[(s['id'], s['raw'], s['score']) for s in case['original_text']]} duration={raw['medical_analysis']['duration']!r}")
        content = raw["content"]
        print(f"S: {content['summary']}\nE: {content['explanation']}")
        print(f"A: {content['advice']}\nR: {content['red_flags']}\nW: {content['when_to_seek_care']}")
        print(f"F: {raw['follow_up']}  reason: {raw['recommendation']['specialty_reason']}")
        print(f"raw_violations={case['raw_violations']} final_violations={case.get('final_violations')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ROUND = sys.argv[1] if len(sys.argv) > 1 else ROUND
    if len(sys.argv) > 3 and sys.argv[2] == "dump":
        dump(sys.argv[3], {int(i) for i in sys.argv[4:]})
    else:
        table()
