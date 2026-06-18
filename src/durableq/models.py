"""Public value objects used by DurableQ."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class JobState(str, Enum):
    PENDING = "pending"
    LEASED = "leased"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    BLOCKED = "blocked"


TERMINAL_STATES = frozenset(
    {
        JobState.SUCCEEDED,
        JobState.FAILED,
        JobState.CANCELLED,
        JobState.BLOCKED,
    }
)


@dataclass(frozen=True, slots=True)
class Job:
    id: str
    payload: Any
    state: JobState
    priority: int
    created_at: float
    updated_at: float
    available_at: float
    attempts: int
    max_attempts: int
    dedupe_key: str | None
    lease_owner: str | None
    lease_token: str | None
    lease_expires_at: float | None
    result: Any | None
    last_error: str | None
    depends_on: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return {
            "id": self.id,
            "payload": self.payload,
            "state": self.state.value,
            "priority": self.priority,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "available_at": self.available_at,
            "attempts": self.attempts,
            "max_attempts": self.max_attempts,
            "dedupe_key": self.dedupe_key,
            "lease_owner": self.lease_owner,
            "lease_token": self.lease_token,
            "lease_expires_at": self.lease_expires_at,
            "result": self.result,
            "last_error": self.last_error,
            "depends_on": list(self.depends_on),
        }
