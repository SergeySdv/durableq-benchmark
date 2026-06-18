"""SQLite-backed durable work queue.

This module is intentionally incomplete.  The public API and database shape are
provided, but several state transitions are naive or missing.  Complete the
implementation according to TASK.md.
"""

from __future__ import annotations

import json
import math
import os
import secrets
import sqlite3
import time
import uuid
from collections.abc import Callable, Iterable, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .exceptions import (
    DependencyCycleError,
    InvalidStateError,
    JobNotFoundError,
    LeaseLostError,
    ValidationError,
)
from .models import Job, JobState

_ALL_STATE_VALUES = tuple(state.value for state in JobState)


class DurableQueue:
    """A persistent work queue backed by a SQLite file.

    The method signatures in this class are part of the benchmark contract and
    must remain compatible.
    """

    def __init__(
        self,
        db_path: str | os.PathLike[str],
        *,
        retry_base_seconds: float = 1.0,
        retry_max_seconds: float = 60.0,
        clock: Callable[[], float] | None = None,
        busy_timeout_ms: int = 5_000,
    ) -> None:
        self.db_path = str(Path(db_path))
        self.retry_base_seconds = float(retry_base_seconds)
        self.retry_max_seconds = float(retry_max_seconds)
        self.busy_timeout_ms = int(busy_timeout_ms)
        self._clock = clock or time.time
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def enqueue(
        self,
        payload: Any,
        *,
        priority: int = 0,
        available_at: float | None = None,
        max_attempts: int = 3,
        dedupe_key: str | None = None,
        depends_on: Iterable[str] = (),
    ) -> Job:
        """Create a pending job.

        TODO: active deduplication, strict validation, dependency-state
        reconciliation, and concurrency-safe idempotency are not implemented.
        """
        payload_json = self._encode_json(payload, "payload")
        now = self._now()
        job_id = uuid.uuid4().hex
        if available_at is None:
            available_at = now
        dependency_ids = tuple(depends_on)

        with self._transaction() as con:
            con.execute(
                """
                INSERT INTO jobs (
                    id, payload_json, state, priority, created_at, updated_at,
                    available_at, attempts, max_attempts, dedupe_key,
                    lease_owner, lease_token, lease_expires_at,
                    result_json, last_error
                ) VALUES (?, ?, 'pending', ?, ?, ?, ?, 0, ?, ?,
                          NULL, NULL, NULL, NULL, NULL)
                """,
                (
                    job_id,
                    payload_json,
                    priority,
                    now,
                    now,
                    available_at,
                    max_attempts,
                    dedupe_key,
                ),
            )
            con.executemany(
                "INSERT INTO dependencies (job_id, depends_on_id) VALUES (?, ?)",
                [(job_id, parent_id) for parent_id in dependency_ids],
            )
            return self._fetch_job(con, job_id)

    def get(self, job_id: str) -> Job:
        with self._connection() as con:
            return self._fetch_job(con, job_id)

    def add_dependency(self, job_id: str, depends_on_id: str) -> Job:
        """Add an edge to the dependency graph.

        TODO: enforce pending-only updates, idempotency, cycle detection, and
        immediate blocking when the parent is terminal and unsuccessful.
        """
        with self._transaction() as con:
            self._fetch_row(con, job_id)
            self._fetch_row(con, depends_on_id)
            con.execute(
                "INSERT OR IGNORE INTO dependencies (job_id, depends_on_id) VALUES (?, ?)",
                (job_id, depends_on_id),
            )
            return self._fetch_job(con, job_id)

    def claim(self, worker_id: str, *, lease_seconds: float = 30.0) -> Job | None:
        """Lease one ready job.

        TODO: this read-then-write sequence is not atomic, uses the wrong
        scheduling order, ignores dependencies, and does not reap expired work.
        """
        now = self._now()
        with self._connection() as con:
            row = con.execute(
                """
                SELECT * FROM jobs
                WHERE state = 'pending' AND available_at <= ?
                ORDER BY priority ASC, created_at ASC
                LIMIT 1
                """,
                (now,),
            ).fetchone()
            if row is None:
                return None
            token = secrets.token_urlsafe(16)
            con.execute(
                """
                UPDATE jobs
                SET state = 'leased', attempts = attempts + 1,
                    lease_owner = ?, lease_token = ?, lease_expires_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (worker_id, token, now + lease_seconds, now, row["id"]),
            )
            return self._fetch_job(con, row["id"])

    def heartbeat(
        self, job_id: str, lease_token: str, *, extend_seconds: float = 30.0
    ) -> Job:
        """Extend a lease.

        TODO: validate state, token, exact expiry boundary, and input values.
        """
        now = self._now()
        with self._transaction() as con:
            self._fetch_row(con, job_id)
            con.execute(
                "UPDATE jobs SET lease_expires_at = ?, updated_at = ? WHERE id = ?",
                (now + extend_seconds, now, job_id),
            )
            return self._fetch_job(con, job_id)

    def complete(self, job_id: str, lease_token: str, result: Any = None) -> Job:
        """Mark a leased job successful.

        TODO: stale or wrong tokens currently succeed and expired leases are not
        reconciled.
        """
        result_json = self._encode_json(result, "result")
        now = self._now()
        with self._transaction() as con:
            self._fetch_row(con, job_id)
            con.execute(
                """
                UPDATE jobs
                SET state = 'succeeded', result_json = ?, updated_at = ?,
                    lease_owner = NULL, lease_token = NULL,
                    lease_expires_at = NULL, last_error = NULL
                WHERE id = ?
                """,
                (result_json, now, job_id),
            )
            return self._fetch_job(con, job_id)

    def fail(self, job_id: str, lease_token: str, error: str) -> Job:
        """Fail the current attempt.

        TODO: implement token checks, retry scheduling, exponential backoff,
        maximum attempts, and descendant blocking.
        """
        now = self._now()
        with self._transaction() as con:
            self._fetch_row(con, job_id)
            con.execute(
                """
                UPDATE jobs
                SET state = 'failed', updated_at = ?, last_error = ?,
                    lease_owner = NULL, lease_token = NULL,
                    lease_expires_at = NULL
                WHERE id = ?
                """,
                (now, error, job_id),
            )
            return self._fetch_job(con, job_id)

    def cancel(self, job_id: str) -> Job:
        """Cancel a job.

        TODO: enforce allowed source states, idempotency, and block all pending
        descendants.
        """
        now = self._now()
        with self._transaction() as con:
            self._fetch_row(con, job_id)
            con.execute(
                """
                UPDATE jobs
                SET state = 'cancelled', updated_at = ?,
                    lease_owner = NULL, lease_token = NULL,
                    lease_expires_at = NULL
                WHERE id = ?
                """,
                (now, job_id),
            )
            return self._fetch_job(con, job_id)

    def reap_expired(self) -> int:
        """Reconcile every expired lease.

        TODO: implement retry/failure transitions and return the affected count.
        """
        return 0

    def list_jobs(
        self,
        *,
        states: Sequence[JobState | str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Job]:
        query = "SELECT * FROM jobs"
        params: list[Any] = []
        if states:
            values = [state.value if isinstance(state, JobState) else state for state in states]
            placeholders = ",".join("?" for _ in values)
            query += f" WHERE state IN ({placeholders})"
            params.extend(values)
        query += " ORDER BY created_at, id LIMIT ? OFFSET ?"
        params.extend((limit, offset))
        with self._connection() as con:
            return [
                self._job_from_row(con, row)
                for row in con.execute(query, params).fetchall()
            ]

    def stats(self) -> dict[str, int]:
        """Return state counts.

        TODO: reap first, propagate blocked jobs, and compute true readiness.
        """
        counts = {state: 0 for state in _ALL_STATE_VALUES}
        with self._connection() as con:
            for row in con.execute(
                "SELECT state, COUNT(*) AS count FROM jobs GROUP BY state"
            ):
                counts[row["state"]] = int(row["count"])
        return {
            "total": sum(counts.values()),
            "ready": counts[JobState.PENDING.value],
            **counts,
        }

    # ------------------------------------------------------------------
    # Supplied persistence helpers. These may be refactored as needed.
    # ------------------------------------------------------------------

    def _initialize_schema(self) -> None:
        with self._connection() as con:
            con.execute("PRAGMA journal_mode = WAL")
            con.executescript(
                """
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
            )

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(
            self.db_path,
            timeout=max(self.busy_timeout_ms, 1) / 1_000,
            isolation_level=None,
        )
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute(f"PRAGMA busy_timeout = {max(self.busy_timeout_ms, 1)}")
        return con

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        con = self._connect()
        try:
            yield con
        finally:
            con.close()

    @contextmanager
    def _transaction(self, *, immediate: bool = False) -> Iterator[sqlite3.Connection]:
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def _fetch_row(self, con: sqlite3.Connection, job_id: str) -> sqlite3.Row:
        row = con.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            raise JobNotFoundError(f"job {job_id!r} does not exist")
        return row

    def _fetch_job(self, con: sqlite3.Connection, job_id: str) -> Job:
        return self._job_from_row(con, self._fetch_row(con, job_id))

    def _job_from_row(self, con: sqlite3.Connection, row: sqlite3.Row) -> Job:
        dependency_ids = tuple(
            dep["depends_on_id"]
            for dep in con.execute(
                """
                SELECT depends_on_id FROM dependencies
                WHERE job_id = ? ORDER BY depends_on_id
                """,
                (row["id"],),
            )
        )
        return Job(
            id=row["id"],
            payload=json.loads(row["payload_json"]),
            state=JobState(row["state"]),
            priority=int(row["priority"]),
            created_at=float(row["created_at"]),
            updated_at=float(row["updated_at"]),
            available_at=float(row["available_at"]),
            attempts=int(row["attempts"]),
            max_attempts=int(row["max_attempts"]),
            dedupe_key=row["dedupe_key"],
            lease_owner=row["lease_owner"],
            lease_token=row["lease_token"],
            lease_expires_at=(
                float(row["lease_expires_at"])
                if row["lease_expires_at"] is not None
                else None
            ),
            result=(
                json.loads(row["result_json"])
                if row["result_json"] is not None
                else None
            ),
            last_error=row["last_error"],
            depends_on=dependency_ids,
        )

    def _retry_delay(self, attempts: int) -> float:
        return min(
            self.retry_base_seconds * (2 ** max(0, attempts - 1)),
            self.retry_max_seconds,
        )

    def _now(self) -> float:
        return float(self._clock())

    @staticmethod
    def _encode_json(value: Any, field: str) -> str:
        try:
            return json.dumps(
                value,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"{field} must be JSON serializable") from exc
