"""Small PostgreSQL adapter for the application's parameterized SQL interface.

Only application-owned SQL is translated. Values are always driver parameters.
Each request owns a connection; no database URL or statement values are logged.
"""

import re
from decimal import Decimal
import psycopg
from psycopg import sql


class Row(dict):
    def __getitem__(self, key):
        return (
            tuple(self.values())[key]
            if isinstance(key, int)
            else super().__getitem__(key)
        )


def row_factory(cursor):
    names = [column.name for column in cursor.description] if cursor.description else []

    def make_row(values):
        return Row(
            zip(names, (int(v) if isinstance(v, Decimal) else v for v in values))
        )

    return make_row


class Result:
    def __init__(self, cursor, inserted=False):
        self.cursor = cursor
        self.lastrowid = cursor.fetchone()["id"] if inserted else None

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    def __iter__(self):
        return iter(self.cursor)


class Connection:
    def __init__(self, url, schema):
        if not re.fullmatch(r"(?:maison|demo_[a-f0-9]{32}|test_[a-f0-9]{32})", schema):
            raise ValueError("Invalid database namespace")
        self.schema = schema
        self.raw = psycopg.connect(
            url,
            autocommit=True,
            row_factory=row_factory,
            connect_timeout=10,
            prepare_threshold=None,
        )
        self.raw.execute(
            sql.SQL("SET search_path TO {} ").format(sql.Identifier(schema))
        )
        self.raw.execute("SET statement_timeout = '15s'")
        self.raw.execute("SET lock_timeout = '10s'")

    def execute(self, statement, params=()):
        if statement == "BEGIN IMMEDIATE":
            self.raw.execute("BEGIN")
            return self.raw.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (self.schema,)
            )
        if statement == "BEGIN":
            return self.raw.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
        inserted = bool(
            re.match(
                r"\s*INSERT\s+INTO\s+(properties|units|tenants|leases|invoices|payments|tickets|events)\b",
                statement,
                re.I,
            )
        )
        statement = statement.replace("?", "%s")
        if inserted:
            statement += " RETURNING id"
        return Result(self.raw.execute(statement, params or None), inserted)

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()


def initialize(conn):
    from pathlib import Path

    with conn.raw.transaction():
        conn.raw.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (conn.schema,)
        )
        conn.raw.execute(
            sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                sql.Identifier(conn.schema)
            )
        )
        conn.raw.execute((Path(__file__).with_name("schema.postgres.sql")).read_text())


def reset_sequences(conn):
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
        conn.raw.execute(
            sql.SQL(
                "SELECT setval(pg_get_serial_sequence(%s,'id'), COALESCE(MAX(id),0)+1,false) FROM {}"
            ).format(sql.Identifier(table)),
            (f"{conn.schema}.{table}",),
        )
