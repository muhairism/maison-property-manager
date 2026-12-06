"""Real PostgreSQL integration checks. Opt in with MAISON_TEST_POSTGRES."""

import io
import json
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
import psycopg
from psycopg import sql
import pytest
from maison import create_app, db, assistant

URL = os.environ.get("MAISON_TEST_POSTGRES")
pytestmark = pytest.mark.skipif(
    not URL, reason="Set MAISON_TEST_POSTGRES for real PostgreSQL integration"
)
HEADERS = {"X-Requested-With": "Maison"}


@pytest.fixture
def pg_app():
    schema = "test_" + secrets.token_hex(16)
    app = create_app(
        dict(TESTING=True, DATABASE_URL=URL, DATABASE_SCHEMA=schema, AS_OF="2026-12-06")
    )
    with app.app_context():
        db.seed("data/sample.json")
    yield app
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_postgres_payment_atomicity_concurrency_restart(pg_app):
    def pay(ref):
        return (
            pg_app.test_client()
            .post(
                "/api/payments",
                json=dict(
                    invoice_id=3, amount="400", paid_date="2026-12-06", reference=ref
                ),
                headers=HEADERS,
            )
            .status_code
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(pay, ["PG-A", "PG-B"])) == [201, 409]
    restarted = create_app(pg_app.config)
    after = restarted.test_client().get("/api/snapshot").json
    assert next(i for i in after["invoices"] if i["id"] == 3)["balance_minor"] == 20000
    assert len(after["payments"]) == 7
    assert (
        len([e for e in after["events"] if e["entity"] == "payment" and e["id"] > 6])
        == 1
    )


def test_postgres_lease_conflicts_sequences_and_duplicate_email(pg_app):
    c = pg_app.test_client()
    tenant = c.post(
        "/api/tenants",
        json=dict(name="Claire Test", email="claire@example.test"),
        headers=HEADERS,
    )
    assert tenant.status_code == 201 and tenant.json["id"] > 8
    assert (
        c.post(
            "/api/tenants",
            json=dict(name="Duplicate", email="CLAIRE@example.test"),
            headers=HEADERS,
        ).status_code
        == 409
    )
    lease = dict(
        unit_id=4,
        tenant_id=tenant.json["id"],
        start_date="2026-12-01",
        end_date="2027-11-30",
        rent="5000",
    )
    assert c.post("/api/leases", json=lease, headers=HEADERS).status_code == 201
    assert c.post("/api/leases", json=lease, headers=HEADERS).status_code == 409


def test_cloud_cookie_isolation_persistence_and_forgery():
    app = create_app(
        dict(
            TESTING=True,
            DATABASE_URL=URL,
            CLOUD_DEMO=True,
            SECRET_KEY="test-only-cookie-secret",
            AS_OF="2026-12-06",
        )
    )
    a, b = app.test_client(), app.test_client()
    assert a.get("/api/snapshot").status_code == 200
    assert b.get("/api/snapshot").status_code == 200
    assert (
        a.post(
            "/api/tenants",
            json=dict(name="Visitor A", email="a@example.test"),
            headers=HEADERS,
        ).status_code
        == 201
    )
    assert len(a.get("/api/snapshot").json["tenants"]) == 9
    assert len(b.get("/api/snapshot").json["tenants"]) == 8
    resumed = create_app(app.config).test_client()
    resumed.set_cookie("maison_demo", a.get_cookie("maison_demo").value)
    assert len(resumed.get("/api/snapshot").json["tenants"]) == 9
    b.set_cookie("maison_demo", a.get_cookie("maison_demo").value + "forged")
    assert len(b.get("/api/snapshot").json["tenants"]) == 8


def test_cloud_oidc_contract_and_ai_rate_limit(monkeypatch):
    app = create_app(
        dict(
            TESTING=True,
            DATABASE_URL=URL,
            CLOUD_DEMO=True,
            SECRET_KEY="test-only-cookie-secret",
            AS_OF="2026-12-06",
        )
    )
    c = app.test_client()
    c.get("/api/snapshot")
    captured = []
    result = dict(
        action="create_request",
        category="payment",
        priority="normal",
        title="Unconfirmed transfer",
    )

    def fake(req, **kwargs):
        captured.append(req)
        return io.BytesIO(
            json.dumps(
                {"choices": [{"message": {"content": json.dumps(result)}}]}
            ).encode()
        )

    monkeypatch.setattr(assistant, "urlopen", fake)
    data = dict(unit_id=10, message="My rent transfer is unconfirmed")
    assert c.post("/api/assistant", json=data, headers=HEADERS).status_code == 503
    r = c.post(
        "/api/assistant",
        json=data,
        headers={**HEADERS, "x-vercel-oidc-token": "test-token"},
    )
    assert r.status_code == 200 and r.json["team"] == "Accounts"
    assert captured[0].headers["Authorization"] == "Bearer test-token"
    assert (
        json.loads(captured[0].data)["response_format"]["json_schema"]["strict"] is True
    )
    before = c.get("/api/snapshot").json
    assert len(before["payments"]) == 6 and len(before["tickets"]) == 5
    assert (
        c.post("/api/tickets", json=r.json["draft"], headers=HEADERS).status_code == 201
    )
    for _ in range(18):
        assert (
            c.post(
                "/api/assistant",
                json=data,
                headers={**HEADERS, "x-vercel-oidc-token": "test-token"},
            ).status_code
            == 200
        )
    assert (
        c.post(
            "/api/assistant",
            json=data,
            headers={**HEADERS, "x-vercel-oidc-token": "test-token"},
        ).status_code
        == 429
    )
    assert c.get("/api/snapshot").json["payments"] == before["payments"]
