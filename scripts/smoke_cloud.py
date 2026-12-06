"""Exercise the public fictional demo in new, isolated cookie workspaces.

This creates sample records, never transfers money, and does not use a real account.
Run only against Maison's cloud demo. The AI step uses metered Gateway inference.
"""

import argparse
import json
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.request import HTTPCookieProcessor, Request, build_opener


def run(base):
    a = build_opener(HTTPCookieProcessor(CookieJar()))
    b = build_opener(HTTPCookieProcessor(CookieJar()))

    def call(client, path, body=None):
        req = Request(
            base + "/api/" + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Origin": base,
                "X-Requested-With": "Maison",
            },
        )
        with client.open(req, timeout=140) as response:
            return response.status, json.load(response)

    def snapshot(client=a):
        status, data = call(client, "snapshot")
        assert status == 200 and data.get("mode") == "cloud_demo"
        return data

    def balance(data):
        return next(i["balance_minor"] for i in data["invoices"] if i["id"] == 3)

    assert call(a, "health")[0] == 200
    before = snapshot()
    assert balance(before) == 60000, "Fresh fictional dataset expected"
    status, draft = call(
        a, "assistant", {"unit_id": 10, "message": "My rent transfer is unconfirmed."}
    )
    assert status == 200 and draft["team"] == "Accounts"
    assert snapshot()["invoices"] == before["invoices"]
    assert call(a, "tickets", draft["draft"])[0] == 201
    assert snapshot()["invoices"] == before["invoices"]
    payment = {
        "invoice_id": 3,
        "amount": "100.00",
        "paid_date": "2026-12-06",
        "reference": "CLOUD-SMOKE-001",
    }
    status, first = call(a, "payments", payment)
    assert status == 201
    status, replay = call(a, "payments", payment)
    assert status == 200 and replay["id"] == first["id"]
    after = snapshot()
    assert balance(after) == 50000
    assert len(after["tickets"]) == len(before["tickets"]) + 1
    assert len(after["payments"]) == len(before["payments"]) + 1
    isolated = snapshot(b)
    assert balance(isolated) == 60000
    assert len(isolated["tickets"]) == len(before["tickets"])
    return {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "url": base,
        "method": "Anonymous HTTPS requests with separate cookie jars; real cloud AI",
        "checks": {
            "anonymous_health_and_snapshot": True,
            "ai_draft_routes_accounts_without_ledger_write": True,
            "explicit_ticket_submission": True,
            "sample_payment_balance_600_to_500_aed": True,
            "payment_replay_idempotent": True,
            "persistent_read_after_writes": True,
            "separate_visitor_isolation": True,
        },
        "limitations": "Smoke test, not AI accuracy, browser regression or load evaluation.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="https://maison-property-manager.vercel.app")
    parser.add_argument("--output", type=Path, default=Path("results/cloud-http.json"))
    args = parser.parse_args()
    result = run(args.url.rstrip("/"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
