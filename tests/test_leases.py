from __future__ import annotations

import unittest

from durableq import JobState, LeaseLostError

from helpers import QueueTestCaseMixin


class LeaseTests(QueueTestCaseMixin, unittest.TestCase):
    def test_claim_order_is_priority_then_availability_then_creation(self) -> None:
        queue, clock, _ = self.make_queue()
        low = queue.enqueue({"name": "low"}, priority=1)
        clock.advance(1)
        high_late = queue.enqueue({"name": "high-late"}, priority=5)
        high_early = queue.enqueue(
            {"name": "high-early"}, priority=5, available_at=clock.value - 10
        )

        self.assertEqual(queue.claim("w").id, high_early.id)
        self.assertEqual(queue.claim("w").id, high_late.id)
        self.assertEqual(queue.claim("w").id, low.id)

    def test_complete_requires_current_token_and_persists_result(self) -> None:
        queue, _, _ = self.make_queue()
        job = queue.enqueue({"task": "x"})
        lease = queue.claim("worker-a")
        with self.assertRaises(LeaseLostError):
            queue.complete(job.id, "wrong", {"ok": False})

        completed = queue.complete(job.id, lease.lease_token, {"ok": True})
        self.assertEqual(completed.state, JobState.SUCCEEDED)
        self.assertEqual(completed.result, {"ok": True})
        self.assertIsNone(completed.lease_token)

    def test_heartbeat_replaces_expiry_relative_to_current_time(self) -> None:
        queue, clock, _ = self.make_queue()
        queue.enqueue({})
        lease = queue.claim("worker", lease_seconds=10)
        clock.advance(4)
        renewed = queue.heartbeat(lease.id, lease.lease_token, extend_seconds=20)
        self.assertEqual(renewed.lease_expires_at, clock.value + 20)

    def test_expired_token_cannot_complete(self) -> None:
        queue, clock, _ = self.make_queue(retry_base_seconds=2)
        queue.enqueue({}, max_attempts=2)
        lease = queue.claim("worker", lease_seconds=3)
        clock.advance(3)
        with self.assertRaises(LeaseLostError):
            queue.complete(lease.id, lease.lease_token)
        current = queue.get(lease.id)
        self.assertEqual(current.state, JobState.PENDING)
        self.assertEqual(current.available_at, clock.value + 2)
