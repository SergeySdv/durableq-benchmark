from __future__ import annotations

import unittest

from durableq import JobState

from helpers import QueueTestCaseMixin


class DedupeTests(QueueTestCaseMixin, unittest.TestCase):
    def test_active_dedupe_returns_original_job(self) -> None:
        queue, _, _ = self.make_queue()
        first = queue.enqueue({"version": 1}, dedupe_key="build:abc")
        second = queue.enqueue({"version": 2}, dedupe_key="build:abc")
        self.assertEqual(second.id, first.id)
        self.assertEqual(second.payload, {"version": 1})

        lease = queue.claim("w")
        third = queue.enqueue({"version": 3}, dedupe_key="build:abc")
        self.assertEqual(third.id, lease.id)

    def test_terminal_job_releases_dedupe_key(self) -> None:
        queue, _, _ = self.make_queue()
        first = queue.enqueue({}, dedupe_key="key")
        lease = queue.claim("w")
        queue.complete(first.id, lease.lease_token)
        replacement = queue.enqueue({"new": True}, dedupe_key="key")
        self.assertNotEqual(replacement.id, first.id)
        self.assertEqual(replacement.state, JobState.PENDING)
