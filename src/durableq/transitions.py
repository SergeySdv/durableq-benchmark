"""SQLite state-transition helpers for DurableQ."""

from __future__ import annotations

import secrets
import sqlite3
from collections.abc import Iterable
from typing import Any

from .codec import job_from_row
from .exceptions import JobNotFoundError, LeaseLostError

UNSUCCESSFUL = ("failed", "cancelled", "blocked")


def fetch_row(con: sqlite3.Connection, job_id: str) -> sqlite3.Row:
    row = con.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if row is None:
        raise JobNotFoundError(f"job {job_id!r} does not exist")
    return row


def fetch_job(con: sqlite3.Connection, job_id: str):
    return job_from_row(con, fetch_row(con, job_id))


def enqueue_job(
    con: sqlite3.Connection,
    *,
    payload_json: str,
    job_id: str,
    priority: int,
    now: float,
    available_at: float,
    max_attempts: int,
    dedupe_key: str | None,
    parents: tuple[str, ...],
):
    if dedupe_key is not None:
        row = con.execute(
            """
            SELECT * FROM jobs
            WHERE dedupe_key = ? AND state IN ('pending', 'leased')
            ORDER BY created_at, id LIMIT 1
            """,
            (dedupe_key,),
        ).fetchone()
        if row is not None:
            return job_from_row(con, row)
    blocked = any(fetch_row(con, parent)["state"] in UNSUCCESSFUL for parent in parents)
    con.execute(
        """
        INSERT INTO jobs (
            id, payload_json, state, priority, created_at, updated_at,
            available_at, attempts, max_attempts, dedupe_key, lease_owner,
            lease_token, lease_expires_at, result_json, last_error
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, NULL, NULL, NULL, NULL, ?)
        """,
        (
            job_id,
            payload_json,
            "blocked" if blocked else "pending",
            priority,
            now,
            now,
            available_at,
            max_attempts,
            dedupe_key,
            "dependency did not succeed" if blocked else None,
        ),
    )
    con.executemany(
        "INSERT INTO dependencies (job_id, depends_on_id) VALUES (?, ?)",
        [(job_id, parent_id) for parent_id in parents],
    )
    return fetch_job(con, job_id)


def claim_job(
    con: sqlite3.Connection,
    *,
    worker_id: str,
    lease_seconds: float,
    now: float,
    base: float,
    maximum: float,
):
    maintenance(con, now, base, maximum)
    row = con.execute(
        """
        SELECT * FROM jobs
        WHERE state = 'pending' AND available_at <= ?
          AND NOT EXISTS (
            SELECT 1 FROM dependencies d
            JOIN jobs p ON p.id = d.depends_on_id
            WHERE d.job_id = jobs.id AND p.state <> 'succeeded'
          )
        ORDER BY priority DESC, available_at ASC, created_at ASC, id ASC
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
    return fetch_job(con, row["id"])


def list_jobs(con: sqlite3.Connection, values: list[str], limit: int, offset: int):
    query = "SELECT * FROM jobs"
    params: list[Any] = []
    if values:
        placeholders = ",".join("?" for _ in values)
        query += f" WHERE state IN ({placeholders})"
        params.extend(values)
    query += " ORDER BY created_at, id LIMIT ? OFFSET ?"
    params.extend((limit, offset))
    return [job_from_row(con, row) for row in con.execute(query, params).fetchall()]


def stats(con: sqlite3.Connection, now: float, state_values: tuple[str, ...]):
    counts = {state: 0 for state in state_values}
    for row in con.execute("SELECT state, COUNT(*) AS count FROM jobs GROUP BY state"):
        counts[row["state"]] = int(row["count"])
    ready = con.execute(
        """
        SELECT COUNT(*) AS count FROM jobs
        WHERE state = 'pending' AND available_at <= ?
          AND NOT EXISTS (
            SELECT 1 FROM dependencies d
            JOIN jobs p ON p.id = d.depends_on_id
            WHERE d.job_id = jobs.id AND p.state <> 'succeeded'
          )
        """,
        (now,),
    ).fetchone()["count"]
    return {"total": sum(counts.values()), "ready": int(ready), **counts}


def retry_delay(base: float, maximum: float, attempts: int) -> float:
    return min(base * (2 ** max(0, attempts - 1)), maximum)


def maintenance(
    con: sqlite3.Connection, now: float, base: float, maximum: float
) -> None:
    reap_expired(con, now, base, maximum)
    block_descendants(con, now=now)


def reap_expired(
    con: sqlite3.Connection, now: float, base: float, maximum: float
) -> int:
    rows = con.execute(
        """
        SELECT * FROM jobs
        WHERE state = 'leased' AND lease_expires_at <= ?
        ORDER BY created_at, id
        """,
        (now,),
    ).fetchall()
    for row in rows:
        finish_attempt(con, row, now, "lease expired", base, maximum)
    return len(rows)


def assert_active_lease(
    con: sqlite3.Connection,
    job_id: str,
    token: str,
    now: float,
    base: float,
    maximum: float,
) -> sqlite3.Row | None:
    row = fetch_row(con, job_id)
    if row["state"] == "leased" and row["lease_token"] == token:
        if float(row["lease_expires_at"]) > now:
            return row
        finish_attempt(con, row, now, "lease expired", base, maximum)
        return None
    raise LeaseLostError("lease is no longer active")


def finish_attempt(
    con: sqlite3.Connection,
    row: sqlite3.Row,
    now: float,
    error: str,
    base: float,
    maximum: float,
) -> None:
    if int(row["attempts"]) < int(row["max_attempts"]):
        con.execute(
            """
            UPDATE jobs
            SET state = 'pending', available_at = ?, updated_at = ?,
                last_error = ?, lease_owner = NULL, lease_token = NULL,
                lease_expires_at = NULL
            WHERE id = ?
            """,
            (now + retry_delay(base, maximum, int(row["attempts"])), now, error, row["id"]),
        )
    else:
        con.execute(
            """
            UPDATE jobs
            SET state = 'failed', updated_at = ?, last_error = ?,
                lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL
            WHERE id = ?
            """,
            (now, error, row["id"]),
        )
        block_descendants(con, now=now, roots=(row["id"],))


def block_descendants(
    con: sqlite3.Connection, *, now: float, roots: Iterable[str] = ()
) -> None:
    root_ids = tuple(roots)
    if root_ids:
        placeholders = ",".join("?" for _ in root_ids)
        seed = f"SELECT job_id FROM dependencies WHERE depends_on_id IN ({placeholders})"
        params: tuple[Any, ...] = (*root_ids, now)
    else:
        seed = """
            SELECT d.job_id FROM dependencies d
            JOIN jobs p ON p.id = d.depends_on_id
            WHERE p.state IN ('failed', 'cancelled', 'blocked')
        """
        params = (now,)
    con.execute(
        f"""
        WITH RECURSIVE blocked(id) AS (
            {seed}
            UNION
            SELECT d.job_id FROM dependencies d JOIN blocked b
              ON d.depends_on_id = b.id
        )
        UPDATE jobs
        SET state = 'blocked', last_error = 'dependency did not succeed',
            lease_owner = NULL, lease_token = NULL, lease_expires_at = NULL,
            updated_at = ?
        WHERE state = 'pending' AND id IN (SELECT id FROM blocked)
        """,
        params,
    )


def would_cycle(
    con: sqlite3.Connection, job_id: str, depends_on_id: str
) -> bool:
    return (
        con.execute(
            """
            WITH RECURSIVE ancestors(id) AS (
                SELECT depends_on_id FROM dependencies WHERE job_id = ?
                UNION
                SELECT d.depends_on_id FROM dependencies d
                JOIN ancestors a ON d.job_id = a.id
            )
            SELECT 1 FROM ancestors WHERE id = ? LIMIT 1
            """,
            (depends_on_id, job_id),
        ).fetchone()
        is not None
    )
