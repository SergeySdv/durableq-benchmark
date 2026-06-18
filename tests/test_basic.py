from __future__ import annotations

import math
import unittest

from durableq import DurableQueue, JobNotFoundError, JobState, ValidationError

from helpers import QueueTestCaseMixin


class BasicQueueTests(QueueTestCaseMixin, unittest.TestCase):
    def test_enqueue_get_and_persist_json_payload(self) -> None:
        queue, clock, path = self.make_queue()
        payload = {"task": "compile", "args": [1, True, None], "meta": {"b": 2}}
        job = queue.enqueue(payload, priority=7, max_attempts=4)

        self.assertEqual(job.payload, payload)
        self.assertEqual(job.state, JobState.PENDING)
        self.assertEqual(job.priority, 7)
        self.assertEqual(job.attempts, 0)
        self.assertEqual(job.available_at, clock.value)

        reopened = DurableQueue(path, clock=clock)
        self.assertEqual(reopened.get(job.id), job)

    def test_future_job_is_not_ready_until_time_advances(self) -> None:
        queue, clock, _ = self.make_queue()
        job = queue.enqueue({"x": 1}, available_at=clock.value + 10)
        self.assertIsNone(queue.claim("worker"))
        clock.advance(10)
        self.assertEqual(queue.claim("worker").id, job.id)

    def test_list_filter_pagination_and_stats(self) -> None:
        queue, _, _ = self.make_queue()
        first = queue.enqueue({"n": 1})
        queue._clock.advance(1)
        second = queue.enqueue({"n": 2})
        leased = queue.claim("w")
        self.assertEqual(leased.id, first.id)

        pending = queue.list_jobs(states=[JobState.PENDING])
        self.assertEqual([job.id for job in pending], [second.id])
        self.assertEqual([job.id for job in queue.list_jobs(limit=1, offset=1)], [second.id])
        stats = queue.stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["leased"], 1)
        self.assertEqual(stats["pending"], 1)
        self.assertEqual(stats["ready"], 1)

    def test_validation_and_missing_job_errors(self) -> None:
        queue, _, _ = self.make_queue()
        with self.assertRaises(ValidationError):
            queue.enqueue({"bad": {1, 2}})
        with self.assertRaises(ValidationError):
            queue.enqueue({"bad": math.nan})
        with self.assertRaises(ValidationError):
            queue.enqueue({}, max_attempts=0)
        with self.assertRaises(JobNotFoundError):
            queue.get("missing")
