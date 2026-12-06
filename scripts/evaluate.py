"""Deterministic ledger oracle and repeatable local API timing; no production DB access."""

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from maison import create_app, db


def scaled_fixture(count):
    """Independent, deterministic AED 1000/month, 50%-paid workload."""
    data = {
        table: []
        for table in (
            "properties",
            "units",
            "tenants",
            "leases",
            "invoices",
            "payments",
            "tickets",
            "events",
        )
    }
    data["properties"] = [
        dict(
            id=1,
            name="Fictional scale portfolio",
            address="Example address",
            city="Dubai",
        )
    ]
    for key in range(1, count + 1):
        data["units"].append(
            dict(id=key, property_id=1, label=f"U-{key}", bedrooms=1, rent_minor=100000)
        )
        data["tenants"].append(
            dict(id=key, name=f"Resident {key}", email=f"scale{key}@example.test")
        )
        data["leases"].append(
            dict(
                id=key,
                unit_id=key,
                tenant_id=key,
                start_date="2026-01-01",
                end_date="2027-12-31",
                rent_minor=100000,
                status="active",
            )
        )
        data["invoices"].append(
            dict(
                id=key,
                lease_id=key,
                period="2026-12",
                due_date="2026-12-01",
                amount_minor=100000,
            )
        )
        data["payments"].append(
            dict(
                id=key,
                invoice_id=key,
                amount_minor=50000,
                paid_date="2026-12-02",
                reference=f"SCALE-{key}",
            )
        )
    return data


def measure(fixture, settings, directory, label):
    fixture_path = directory / f"{label}.json"
    fixture_path.write_text(json.dumps(fixture))
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(directory / f"{label}.sqlite3"),
            "AS_OF": settings["as_of"],
        }
    )
    with app.app_context():
        db.seed(fixture_path)
    client = app.test_client()
    for _ in range(settings["warmup_requests"]):
        assert client.get("/api/snapshot").status_code == 200
    timings = []
    for _ in range(settings["measured_requests"]):
        start = time.perf_counter_ns()
        response = client.get("/api/snapshot")
        elapsed = (time.perf_counter_ns() - start) / 1e6
        assert response.status_code == 200
        timings.append(elapsed)
    result = response.get_json()
    assert client.get("/api/ledger.csv").status_code == 200
    ordered = sorted(timings)
    p95 = ordered[math.ceil(0.95 * len(ordered)) - 1]
    return {
        "units": len(fixture["units"]),
        "invoices": len(fixture["invoices"]),
        "requests": len(timings),
        "median_ms": round(statistics.median(timings), 3),
        "p95_ms": round(p95, 3),
        "max_ms": round(max(timings), 3),
        "response_bytes": len(response.data),
        "latency_target_met": p95 < settings["p95_budget_ms"],
        "metrics": result["metrics"],
        "raw_ms": [round(t, 3) for t in timings],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="evaluation.json")
    parser.add_argument("--output", default="results/evaluation.json")
    args = parser.parse_args()
    settings = json.loads(Path(args.config).read_text())
    sample = json.loads((ROOT / "data/sample.json").read_text())
    with tempfile.TemporaryDirectory(prefix="maison-evaluation-") as name:
        folder = Path(name)
        measurements = {"sample": measure(sample, settings, folder, "sample")}
        expected = {
            "units": 12,
            "occupied": 8,
            "occupancy_pct": 66.7,
            "rent_due_minor": 5030000,
            "collected_minor": 4090000,
            "collection_pct": 81.3,
            "overdue_minor": 940000,
            "open_tickets": 4,
        }
        assert measurements["sample"]["metrics"] == expected, (
            "Sample ledger differs from independent oracle"
        )
        for count in settings["scale_units"]:
            measurement = measure(
                scaled_fixture(count), settings, folder, f"scale_{count}"
            )
            assert measurement["metrics"]["rent_due_minor"] == count * 100000
            assert measurement["metrics"]["collected_minor"] == count * 50000
            assert measurement["metrics"]["overdue_minor"] == count * 50000
            assert measurement["metrics"]["occupancy_pct"] == 100
            measurements[f"scale_{count}"] = measurement
    sources = sorted(
        [
            *ROOT.glob("maison/**/*.py"),
            *ROOT.glob("maison/**/*.sql"),
            *ROOT.glob("maison/static/*"),
            ROOT / "data/sample.json",
            ROOT / "evaluation.json",
            Path(__file__),
        ]
    )
    fingerprints = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sources
    }
    output = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "method": "Flask test client; real temporary SQLite; sequential requests; excludes network and browser rendering",
        "settings": settings,
        "data_version": "fictional-uae-v2",
        "ledger_oracle_passed": True,
        "measurements": measurements,
        "source_sha256": fingerprints,
    }
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, indent=2) + "\n")
    for label, item in measurements.items():
        print(
            f"{label}: median={item['median_ms']} ms; p95={item['p95_ms']} ms; target={item['latency_target_met']}"
        )
    print(f"Ledger oracles passed. Results: {destination}")
    if not all(item["latency_target_met"] for item in measurements.values()):
        raise SystemExit(
            "Latency acceptance target not met on this machine; see measured results."
        )


if __name__ == "__main__":
    main()
