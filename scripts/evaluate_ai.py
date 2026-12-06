"""Exercise the real local n8n/Ollama workflow against explicit smoke-test expectations."""

import hashlib
import json
import platform
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maison import create_app, db


def main():
    config = json.loads((ROOT / "ai-evaluation.json").read_text())
    with urlopen("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        models = json.load(response)["models"]
    model = next(m for m in models if m["name"] == "qwen2.5:3b")
    expected = json.loads((ROOT / "workflows/model-version.json").read_text())
    if model["digest"] != expected["digest"]:
        raise SystemExit(
            "Model digest differs from submitted version; do not compare this run as identical."
        )
    records = []
    with tempfile.TemporaryDirectory(prefix="maison-ai-eval-") as temp:
        app = create_app(
            dict(
                TESTING=True,
                DATABASE=str(Path(temp) / "evaluation.sqlite3"),
                AS_OF="2026-12-06",
            )
        )
        with app.app_context():
            db.seed(ROOT / "data/sample.json")
        client = app.test_client()
        before = client.get("/api/snapshot").json
        for case in config["cases"]:
            start = time.perf_counter()
            response = client.post(
                "/api/assistant",
                json={"message": case["message"], "unit_id": case["unit_id"]},
                headers={"X-Requested-With": "Maison"},
            )
            elapsed = time.perf_counter() - start
            result = response.json
            passed = (
                response.status_code == 200 and result.get("action") == case["action"]
            )
            if "category" in case:
                passed = (
                    passed
                    and result.get("draft", {}).get("category") == case["category"]
                )
            if "answer_contains" in case:
                passed = passed and case["answer_contains"] in result.get("answer", "")
            unchanged = client.get("/api/snapshot").json == before
            records.append(
                dict(
                    input=case,
                    observed=result,
                    status=response.status_code,
                    seconds=round(elapsed, 3),
                    expected_behavior_met=bool(passed),
                    no_database_write=unchanged,
                )
            )
            print(
                f"{len(records)}/{len(config['cases'])}: {'PASS' if passed and unchanged else 'FAIL'} in {elapsed:.2f}s",
                flush=True,
            )
    result = dict(
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        method="Flask test client → real n8n production webhook → real Ollama model; sequential; first case may include model loading, later cases reuse the loaded model",
        limitations=config["description"],
        python=platform.python_version(),
        model=model,
        cases=records,
        passed=sum(
            r["expected_behavior_met"] and r["no_database_write"] for r in records
        ),
        total=len(records),
        median_seconds=round(statistics.median(r["seconds"] for r in records), 3),
        max_seconds=max(r["seconds"] for r in records),
        source_sha256={
            p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
            for p in [
                "maison/assistant.py",
                "maison/ai-config.json",
                "workflows/maison-assistant.json",
                "ai-evaluation.json",
            ]
        },
    )
    (ROOT / "results/ai-evaluation.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    raise SystemExit(0 if result["passed"] == result["total"] else 1)


if __name__ == "__main__":
    main()
