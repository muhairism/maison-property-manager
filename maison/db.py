"""SQLite persistence with per-request connections and serialized write transactions."""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from flask import current_app, g
from . import postgres

IntegrityError = (sqlite3.IntegrityError, postgres.psycopg.IntegrityError)
OperationalError = (sqlite3.OperationalError, postgres.psycopg.OperationalError)


def get_db():
    if "db" not in g and current_app.config.get("DATABASE_URL"):
        g.db = postgres.Connection(
            current_app.config["DATABASE_URL"],
            getattr(
                g, "demo_schema", current_app.config.get("DATABASE_SCHEMA", "maison")
            ),
        )
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"], timeout=10, isolation_level=None
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
        g.db.execute("PRAGMA busy_timeout=10000")
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction():
    """Lock before checking invariants, so concurrent writes cannot overpay or overlap."""
    conn = get_db()
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def initialize():
    if current_app.config.get("DATABASE_URL"):
        postgres.initialize(get_db())
        return
    path = Path(current_app.config["DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_db()
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(Path(__file__).with_name("schema.sql").read_text())
    tenant_column = next(
        row
        for row in conn.execute("PRAGMA table_info(tickets)")
        if row["name"] == "tenant_id"
    )
    if tenant_column["notnull"]:
        try:
            conn.executescript(
                (Path(__file__).parent / "migrations/002_unit_service.sql").read_text()
            )
        except Exception:
            conn.rollback()
            raise


def seed(path):
    """Import the versioned fictional fixture once; never overwrite existing records."""
    data = json.loads(Path(path).read_text())
    with transaction() as conn:
        if conn.execute(
            "SELECT EXISTS(SELECT 1 FROM properties) OR EXISTS(SELECT 1 FROM tenants)"
        ).fetchone()[0]:
            return False
        for table in (
            "properties",
            "units",
            "tenants",
            "leases",
            "invoices",
            "payments",
            "tickets",
            "events",
        ):
            for record in data.get(table, []):
                keys = list(record)
                # Table and column names come only from the committed fixture, not an HTTP request.
                conn.execute(
                    f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})",
                    list(record.values()),
                )
        if isinstance(conn, postgres.Connection):
            postgres.reset_sequences(conn)
    return True
