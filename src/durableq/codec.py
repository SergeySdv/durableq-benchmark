"""Serialization and row-mapping helpers for DurableQ."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .exceptions import ValidationError
from .models import Job, JobState


def encode_json(value: Any, field: str) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field} must be JSON serializable") from exc


def job_from_row(con: sqlite3.Connection, row: sqlite3.Row) -> Job:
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
            json.loads(row["result_json"]) if row["result_json"] is not None else None
        ),
        last_error=row["last_error"],
        depends_on=dependency_ids,
    )
