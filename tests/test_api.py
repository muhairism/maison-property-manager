import csv, io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from maison import create_app, db


def snapshot(client):
    return client.get("/api/snapshot").get_json()


def test_seeded_metrics_match_hand_calculated_totals(client):
    m = snapshot(client)["metrics"]
    assert m == dict(
        units=12,
        occupied=8,
        occupancy_pct=66.7,
        rent_due_minor=5030000,
        collected_minor=4090000,
        collection_pct=81.3,
        overdue_minor=940000,
        open_tickets=4,
    )


def test_static_app_and_health(client):
    assert client.get("/").status_code == 200
    assert b"Maison" in client.get("/").data
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/app.css").status_code == 200
    assert client.get("/api/health").json["status"] == "ok"
    assert (
        "frame-ancestors 'none'" in client.get("/").headers["Content-Security-Policy"]
    )


def test_seed_is_idempotent(app, client):
    before = snapshot(client)
    with app.app_context():
        assert db.seed(Path(__file__).parents[1] / "data/sample.json") is False
    assert snapshot(client) == before


def test_invalid_tenant_and_duplicate_email(post, client):
    assert post("tenants", {"name": "", "email": "bad"}).status_code == 400
    assert (
        post(
            "tenants", {"name": "Camille", "email": "TENANT1@example.test"}
        ).status_code
        == 409
    )
    assert len(snapshot(client)["tenants"]) == 8


def test_create_property_and_unit(post, client):
    p = post(
        "properties",
        {"name": "Maison Test", "address": "1 Fictional Road", "city": "Dubai"},
    )
    assert p.status_code == 201
    data = {
        "property_id": p.json["id"],
        "label": "A1",
        "bedrooms": 2,
        "rent": "1250.25",
    }
    assert post("units", data).status_code == 201
    assert post("units", data).status_code == 409
    assert snapshot(client)["units"][-1]["rent_minor"] == 125025


@pytest.mark.parametrize(
    "data",
    [
        {"property_id": 999, "label": "A", "bedrooms": 1, "rent": "10"},
        {"property_id": 1, "label": "A", "bedrooms": -1, "rent": "10"},
        {"property_id": 1, "label": "A", "bedrooms": True, "rent": "10"},
    ],
)
def test_bad_unit_input(post, data):
    assert post("units", data).status_code in (400, 404)


def test_lease_overlap_inclusive_and_invalid_dates(post):
    data = {
        "unit_id": 1,
        "tenant_id": 2,
        "start_date": "2027-06-30",
        "end_date": "2028-01-01",
        "rent": "1250",
    }
    assert post("leases", data).status_code == 409
    data["start_date"] = "2027-07-01"
    assert post("leases", data).status_code == 201
    data["start_date"] = "2029-01-01"
    assert post("leases", data).status_code == 400


def test_missing_foreign_record(post):
    assert (
        post(
            "leases",
            {
                "unit_id": 999,
                "tenant_id": 1,
                "start_date": "2026-12-06",
                "end_date": "2027-12-05",
                "rent": "100",
            },
        ).status_code
        == 404
    )


def test_payment_partial_full_and_replay(post, client):
    data = {
        "invoice_id": 3,
        "amount": "200",
        "paid_date": "2026-12-06",
        "reference": "TEST-PARTIAL",
    }
    result = post("payments", data)
    assert result.status_code == 201
    assert post("payments", data).status_code == 200
    assert (
        len(
            [
                p
                for p in snapshot(client)["payments"]
                if p["reference"] == "TEST-PARTIAL"
            ]
        )
        == 1
    )
    invoice = next(i for i in snapshot(client)["invoices"] if i["id"] == 3)
    assert invoice["balance_minor"] == 40000
    assert (
        post("payments", dict(data, amount="400", reference="TEST-FULL")).status_code
        == 201
    )
    assert (
        next(i for i in snapshot(client)["invoices"] if i["id"] == 3)["state"] == "paid"
    )


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"amount": "600.01"}, 409),
        ({"amount": "-1"}, 400),
        ({"paid_date": "2026-12-07"}, 400),
        ({"invoice_id": 999}, 404),
    ],
)
def test_rejected_payments_are_atomic(post, client, changes, code):
    before = snapshot(client)
    response = post(
        "payments",
        dict(
            {
                "invoice_id": 3,
                "amount": "100",
                "paid_date": "2026-12-06",
                "reference": "INVALID",
            },
            **changes,
        ),
    )
    assert response.status_code == code
    after = snapshot(client)
    assert (
        after["payments"] == before["payments"] and after["events"] == before["events"]
    )


def test_reference_collision_is_not_accepted(post):
    assert (
        post(
            "payments",
            {
                "invoice_id": 3,
                "amount": "1",
                "paid_date": "2026-12-06",
                "reference": "DEMO-DEC-001",
            },
        ).status_code
        == 409
    )


def test_concurrent_payments_cannot_overpay(app, client):
    def send(reference):
        with app.test_client() as c:
            return c.post(
                "/api/payments",
                json={
                    "invoice_id": 3,
                    "amount": "400",
                    "paid_date": "2026-12-06",
                    "reference": reference,
                },
                headers={"X-Requested-With": "Maison"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = list(pool.map(send, ["RACE-A", "RACE-B"]))
    assert sorted(codes) == [201, 409]
    assert (
        next(i for i in snapshot(client)["invoices"] if i["id"] == 3)["balance_minor"]
        == 20000
    )


def test_maintenance_workflow_and_history(post, client):
    assert (
        post(
            "tickets/1", {"status": "resolved", "resolution": "Fixed"}, "patch"
        ).status_code
        == 409
    )
    assert post("tickets/1", {"status": "in_progress"}, "patch").status_code == 200
    assert (
        post("tickets/1", {"status": "resolved", "resolution": ""}, "patch").status_code
        == 400
    )
    assert (
        post(
            "tickets/1",
            {"status": "resolved", "resolution": "Tap replaced and checked."},
            "patch",
        ).status_code
        == 200
    )
    assert post("tickets/1", {"status": "open"}, "patch").status_code == 200
    history = [
        e["action"]
        for e in snapshot(client)["events"]
        if e["entity"] == "ticket" and e["entity_id"] == 1
    ]
    assert history[:3] == ["open", "resolved", "in_progress"]


def test_ticket_rejects_unlinked_tenant(post):
    data = {
        "unit_id": 1,
        "tenant_id": 2,
        "title": "Leaking tap",
        "description": "Test",
        "category": "plumbing",
        "priority": "high",
    }
    assert post("tickets", data).status_code == 409
    data["tenant_id"] = 1
    data["priority"] = "invalid"
    assert post("tickets", data).status_code == 400
    data["priority"] = "high"
    data["category"] = "invalid"
    assert post("tickets", data).status_code == 400


def test_invoice_month_and_duplicate_guard(post):
    assert (
        post(
            "invoices", {"lease_id": 1, "period": "2026-12", "due_date": "2026-12-01"}
        ).status_code
        == 409
    )
    assert (
        post(
            "invoices", {"lease_id": 1, "period": "2027-01", "due_date": "2026-12-01"}
        ).status_code
        == 400
    )
    assert (
        post(
            "invoices", {"lease_id": 1, "period": "2028-01", "due_date": "2028-01-01"}
        ).status_code
        == 400
    )


def test_end_lease_preserves_ledger(post, client):
    before = snapshot(client)["invoices"]
    assert post("leases/1/end", {"end_date": "2026-12-05"}, "patch").status_code == 200
    assert snapshot(client)["metrics"]["occupied"] == 7
    assert snapshot(client)["invoices"] == before
    assert post("leases/1/end", {"end_date": "2026-12-05"}, "patch").status_code == 409


def test_write_boundary_and_error_responses(client):
    assert client.post("/api/tenants", json={}).status_code == 403
    assert (
        client.post(
            "/api/tenants",
            json={},
            headers={"X-Requested-With": "Maison", "Origin": "https://evil.example"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/tenants", data="x", headers={"X-Requested-With": "Maison"}
        ).status_code
        == 415
    )
    assert (
        client.post(
            "/api/tenants", json=[], headers={"X-Requested-With": "Maison"}
        ).status_code
        == 400
    )
    assert client.get("/api/missing").status_code == 404
    assert (
        client.post(
            "/api/tenants",
            data="x" * 70000,
            content_type="application/json",
            headers={"X-Requested-With": "Maison"},
        ).status_code
        == 413
    )


def test_injection_is_data_and_csv_formula_is_escaped(post, client):
    name = '=HYPERLINK("evil"); DROP TABLE tenants; --'
    tid = post("tenants", {"name": name, "email": "formula@example.test"}).json["id"]
    lid = post(
        "leases",
        {
            "unit_id": 4,
            "tenant_id": tid,
            "start_date": "2026-12-01",
            "end_date": "2027-12-01",
            "rent": "100",
        },
    ).json["id"]
    assert (
        post(
            "invoices", {"lease_id": lid, "period": "2026-12", "due_date": "2026-12-01"}
        ).status_code
        == 201
    )
    result = client.get("/api/ledger.csv")
    assert result.status_code == 200
    data = list(csv.DictReader(io.StringIO(result.text)))
    assert data[-1]["Tenant"].startswith("'=")
    assert len(snapshot(client)["tenants"]) == 9


def test_full_journey_and_persistence_across_app_restart(app, post, client):
    tid = post(
        "tenants", {"name": "Élodie Rousseau", "email": "elodie@example.test"}
    ).json["id"]
    lid = post(
        "leases",
        {
            "unit_id": 4,
            "tenant_id": tid,
            "start_date": "2026-12-01",
            "end_date": "2027-11-30",
            "rent": "1650",
        },
    ).json["id"]
    iid = post(
        "invoices", {"lease_id": lid, "period": "2026-12", "due_date": "2026-12-01"}
    ).json["id"]
    assert (
        post(
            "payments",
            {
                "invoice_id": iid,
                "amount": "1650",
                "paid_date": "2026-12-06",
                "reference": "JOURNEY-1",
            },
        ).status_code
        == 201
    )
    ticket = post(
        "tickets",
        {
            "unit_id": 4,
            "tenant_id": tid,
            "title": "AC repair",
            "description": "AC is not cooling.",
            "category": "air_conditioning",
            "priority": "high",
        },
    ).json["id"]
    assert (
        post(f"tickets/{ticket}", {"status": "in_progress"}, "patch").status_code == 200
    )
    assert (
        post(
            f"tickets/{ticket}",
            {
                "status": "resolved",
                "resolution": "Cleaned the filter and verified cooling.",
            },
            "patch",
        ).status_code
        == 200
    )
    expected = snapshot(client)
    restarted = create_app(
        {"TESTING": True, "DATABASE": app.config["DATABASE"], "AS_OF": "2026-12-06"}
    )
    with restarted.test_client() as new_client:
        assert snapshot(new_client) == expected
    assert expected["metrics"]["occupied"] == 9
    assert next(i for i in expected["invoices"] if i["id"] == iid)["balance_minor"] == 0


def test_empty_database(tmp_path, monkeypatch):
    monkeypatch.delenv("MAISON_CONFIG", raising=False)
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "empty.sqlite3"),
            "AS_OF": "2026-12-06",
        }
    )
    data = app.test_client().get("/api/snapshot").json
    assert (
        data["metrics"]["occupancy_pct"] == 0 and data["metrics"]["collection_pct"] == 0
    )
    assert data["tenants"] == []


@pytest.mark.parametrize("bad_status", [[], {}, None, 1, "closed"])
def test_invalid_status_is_a_client_error(post, bad_status):
    assert post("tickets/1", {"status": bad_status}, "patch").status_code == 409


@pytest.mark.parametrize("field", ["category", "priority"])
def test_collection_values_are_rejected_for_enums(post, field):
    data = dict(
        unit_id=1,
        tenant_id=1,
        title="Test",
        description="Test",
        category="general",
        priority="normal",
    )
    data[field] = []
    assert post("tickets", data).status_code == 400


@pytest.mark.parametrize("end_date", ["2026-12-07", "2025-12-31"])
def test_invalid_actual_end_date_is_rejected(post, client, end_date):
    before = snapshot(client)
    assert post("leases/1/end", {"end_date": end_date}, "patch").status_code == 400
    assert snapshot(client) == before


def test_configuration_file_is_used_and_unknown_currency_rejected(
    tmp_path, monkeypatch
):
    import json

    config = tmp_path / "settings.json"
    config.write_text(
        json.dumps(
            {
                "database": str(tmp_path / "configured.sqlite3"),
                "as_of": "2026-12-06",
                "currency": "AED",
            }
        )
    )
    monkeypatch.setenv("MAISON_CONFIG", str(config))
    configured = create_app({"TESTING": True})
    assert configured.test_client().get("/api/snapshot").json["as_of"] == "2026-12-06"
    config.write_text(json.dumps({"currency": "USD"}))
    with pytest.raises(ValueError, match="AED"):
        create_app()


def test_database_failure_returns_retryable_response(app, client, monkeypatch):
    import sqlite3

    def unavailable(*args):
        raise sqlite3.OperationalError("private internal path")

    monkeypatch.setattr(db, "get_db", unavailable)
    response = client.get("/api/health")
    assert response.status_code == 503
    assert "private" not in response.text


def test_seed_preserves_a_partially_initialized_portfolio(tmp_path, monkeypatch):
    monkeypatch.delenv("MAISON_CONFIG", raising=False)
    empty = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "partial.sqlite3"),
            "AS_OF": "2026-12-06",
        }
    )
    c = empty.test_client()
    assert (
        c.post(
            "/api/tenants",
            json={"name": "Élodie Rousseau", "email": "partial@example.test"},
            headers={"X-Requested-With": "Maison"},
        ).status_code
        == 201
    )
    with empty.app_context():
        assert db.seed(Path(__file__).parents[1] / "data/sample.json") is False
    assert len(snapshot(c)["tenants"]) == 1
    assert snapshot(c)["properties"] == []
