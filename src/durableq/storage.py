"""SQLite connection and transaction helpers for DurableQ."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager


def connect(db_path: str, busy_timeout_ms: int) -> sqlite3.Connection:
    con = sqlite3.connect(
        db_path,
        timeout=max(busy_timeout_ms, 1) / 1_000,
        isolation_level=None,
    )
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute(f"PRAGMA busy_timeout = {max(busy_timeout_ms, 1)}")
    return con


@contextmanager
def connection(db_path: str, busy_timeout_ms: int) -> Iterator[sqlite3.Connection]:
    con = connect(db_path, busy_timeout_ms)
    try:
        yield con
    finally:
        con.close()


@contextmanager
def transaction(
    db_path: str, busy_timeout_ms: int, *, immediate: bool = False
) -> Iterator[sqlite3.Connection]:
    con = connect(db_path, busy_timeout_ms)
    try:
        con.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
