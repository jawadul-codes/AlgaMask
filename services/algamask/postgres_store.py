"""Hosted runs use the existing store operations inside PostgreSQL transactions."""
from contextlib import contextmanager

import psycopg

from .run_store import JOB_SCHEMA, RUNS_TABLE, RunStore, now_iso


class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, statement, parameters=()):
        return self.connection.execute(statement.replace("?", "%s"), parameters)


class PostgresRunStore(RunStore):
    request_algae_sql = "CAST(j.request_json AS jsonb) ->> 'algae'"
    result_algae_sql = "CAST(r.payload AS jsonb) #>> '{request,algae}'"
    browser_owner_sql = "CAST(j.context_json AS jsonb) ->> 'browser_owner'"

    def __init__(self, dsn):
        self.dsn = dsn

    @contextmanager
    def connection(self):
        try:
            with psycopg.connect(self.dsn, connect_timeout=5, prepare_threshold=None) as conn:
                conn.execute("SET LOCAL statement_timeout = '8s'")
                # Serialize short store operations across instances, as BEGIN IMMEDIATE
                # does locally. Preflight and retrieval happen outside this transaction.
                conn.execute("SELECT pg_advisory_xact_lock(1729018342, 1)")
                conn.execute("SET LOCAL search_path = algamask_runs, pg_catalog")
                if conn.execute("SELECT to_regclass('algamask_runs.store_meta')").fetchone()[0] is None:
                    conn.execute("CREATE SCHEMA IF NOT EXISTS algamask_runs")
                    conn.execute(RUNS_TABLE)
                    for statement in JOB_SCHEMA:
                        conn.execute(statement)
                    conn.execute("INSERT INTO store_meta VALUES ('schema_version', '2')")
                if conn.execute("SELECT value FROM store_meta WHERE key='schema_version'").fetchone() != ('2',):
                    raise ValueError("Unsupported hosted run store schema version")
                yield PostgresConnection(conn)
        except psycopg.Error as exc:
            # Driver errors can echo malformed credentials as part of a host name.
            state = exc.sqlstate or "unavailable"
            raise OSError(f"Hosted run database operation failed ({state})") from None

    def ready(self):
        with self.connection() as db:
            db.execute("INSERT INTO store_meta VALUES ('readiness', ?) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value", (now_iso(),))
        return {'status': 'ready', 'schema_version': 2}
