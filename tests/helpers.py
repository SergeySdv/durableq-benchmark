from __future__ import annotations

import tempfile
from pathlib import Path

from durableq import DurableQueue


class FakeClock:
    def __init__(self, value: float = 1_000.0) -> None:
        self.value = float(value)

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class QueueTestCaseMixin:
    def make_queue(self, **kwargs):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "queue.sqlite3"
        clock = kwargs.pop("clock", FakeClock())
        queue = DurableQueue(path, clock=clock, **kwargs)
        return queue, clock, path
