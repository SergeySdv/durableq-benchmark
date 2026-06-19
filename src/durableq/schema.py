"""SQLite schema management for DurableQ."""

from __future__ import annotations

import sqlite3


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    state TEXT NOT NULL CHECK (
        state IN (
            'pending', 'leased', 'succeeded',
            'failed', 'cancelled', 'blocked'
        )
    ),
    priority INTEGER NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    available_at REAL NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts INTEGER NOT NULL CHECK (max_attempts >= 1),
    dedupe_key TEXT,
    lease_owner TEXT,
    lease_token TEXT,
    lease_expires_at REAL,
    result_json TEXT,
    last_error TEXT
);

CREATE TABLE IF NOT EXISTS dependencies (
    job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    depends_on_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE RESTRICT,
    PRIMARY KEY (job_id, depends_on_id),
    CHECK (job_id <> depends_on_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_claim
ON jobs(state, available_at, priority DESC, created_at, id);

CREATE INDEX IF NOT EXISTS idx_dependencies_parent
ON dependencies(depends_on_id, job_id);

CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_active_dedupe
ON jobs(dedupe_key)
WHERE dedupe_key IS NOT NULL
  AND state IN ('pending', 'leased');
"""


def initialize_schema(con: sqlite3.Connection) -> None:
    con.execute("PRAGMA journal_mode = WAL")
    con.executescript(SCHEMA_SQL)
