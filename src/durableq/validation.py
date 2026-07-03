"""Input validation helpers for DurableQ."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Any

from .exceptions import ValidationError
from .models import JobState


def require_string(value: str, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValidationError(f"{field} must be a non-empty string")
    return value


def optional_string(value: str | None, field: str) -> str | None:
    if value is not None:
        require_string(value, field)
    return value


def require_int(value: int, field: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be an integer")
    if minimum is not None and value < minimum:
        raise ValidationError(f"{field} must be >= {minimum}")
    return value


def require_positive_number(value: float, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a positive number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValidationError(f"{field} must be a positive finite number")
    return number


def require_finite_number(value: float, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValidationError(f"{field} must be finite")
    return number


def dependency_ids(depends_on: Iterable[str]) -> tuple[str, ...]:
    if isinstance(depends_on, (str, bytes)):
        raise ValidationError("depends_on must be an iterable of job ids")
    try:
        ids = tuple(depends_on)
    except TypeError as exc:
        raise ValidationError("depends_on must be an iterable of job ids") from exc
    seen: set[str] = set()
    for job_id in ids:
        require_string(job_id, "dependency id")
        if job_id in seen:
            raise ValidationError("depends_on must not contain duplicates")
        seen.add(job_id)
    return ids


def state_values(states: Sequence[JobState | str] | None) -> list[str]:
    if states is None:
        return []
    values: list[str] = []
    seen: set[str] = set()
    allowed = {state.value for state in JobState}
    for state in states:
        value = state.value if isinstance(state, JobState) else state
        if value not in allowed:
            raise ValidationError(f"unknown state: {value!r}")
        if value not in seen:
            values.append(value)
            seen.add(value)
    return values


def validate_policy(
    retry_base_seconds: Any, retry_max_seconds: Any, busy_timeout_ms: Any
) -> tuple[float, float, int]:
    base = require_positive_number(retry_base_seconds, "retry_base_seconds")
    maximum = require_positive_number(retry_max_seconds, "retry_max_seconds")
    if maximum < base:
        raise ValidationError("retry_max_seconds must be >= retry_base_seconds")
    timeout = require_int(busy_timeout_ms, "busy_timeout_ms", minimum=1)
    return base, maximum, timeout
