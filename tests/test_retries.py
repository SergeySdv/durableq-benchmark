from __future__ import annotations

import unittest

from durableq import JobState

from helpers import QueueTestCaseMixin


class RetryTests(QueueTestCaseMixin, unittest.TestCase):
    def test_fail_retries_with_exponential_backoff_then_fails_terminally(self) -> None:
        queue, clock, _ = self.make_queue(retry_base_seconds=2, retry_max_seconds=5)
        job = queue.enqueue({}, max_attempts=3)

        first = queue.claim("w")
        retried = queue.fail(job.id, first.lease_token, "one")
        self.assertEqual(retried.state, JobState.PENDING)
        self.assertEqual(retried.available_at, clock.value + 2)
        self.assertIsNone(queue.claim("w"))

        clock.advance(2)
        second = queue.claim("w")
        retried = queue.fail(job.id, second.lease_token, "two")
        self.assertEqual(retried.available_at, clock.value + 4)

        clock.advance(4)
        third = queue.claim("w")
        failed = queue.fail(job.id, third.lease_token, "three")
        self.assertEqual(failed.state, JobState.FAILED)
        self.assertEqual(failed.attempts, 3)
        self.assertEqual(failed.last_error, "three")

    def test_retry_delay_is_capped(self) -> None:
        queue, clock, _ = self.make_queue(retry_base_seconds=3, retry_max_seconds=5)
        job = queue.enqueue({}, max_attempts=4)
        for expected in (3, 5, 5):
            lease = queue.claim("w")
            retried = queue.fail(job.id, lease.lease_token, "again")
            self.assertEqual(retried.available_at, clock.value + expected)
            clock.advance(expected)

    def test_reap_expired_handles_all_leases_and_returns_count(self) -> None:
        queue, clock, _ = self.make_queue(retry_base_seconds=1)
        a = queue.enqueue({"id": "a"}, max_attempts=1)
        b = queue.enqueue({"id": "b"}, max_attempts=2)
        queue.claim("w1", lease_seconds=4)
        queue.claim("w2", lease_seconds=4)
        clock.advance(4)

        self.assertEqual(queue.reap_expired(), 2)
        self.assertEqual(queue.get(a.id).state, JobState.FAILED)
        self.assertEqual(queue.get(b.id).state, JobState.PENDING)
