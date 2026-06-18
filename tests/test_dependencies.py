from __future__ import annotations

import unittest

from durableq import DependencyCycleError, InvalidStateError, JobState

from helpers import QueueTestCaseMixin


class DependencyTests(QueueTestCaseMixin, unittest.TestCase):
    def test_child_waits_for_all_dependencies(self) -> None:
        queue, _, _ = self.make_queue()
        left = queue.enqueue({"name": "left"}, priority=10)
        right = queue.enqueue({"name": "right"}, priority=9)
        child = queue.enqueue(
            {"name": "child"}, priority=100, depends_on=[left.id, right.id]
        )

        lease_left = queue.claim("w")
        queue.complete(left.id, lease_left.lease_token)
        lease_right = queue.claim("w")
        queue.complete(right.id, lease_right.lease_token)
        self.assertEqual(queue.claim("w").id, child.id)

    def test_failed_dependency_blocks_descendants(self) -> None:
        queue, _, _ = self.make_queue()
        root = queue.enqueue({}, max_attempts=1)
        child = queue.enqueue({}, depends_on=[root.id])
        grandchild = queue.enqueue({}, depends_on=[child.id])
        lease = queue.claim("w")
        queue.fail(root.id, lease.lease_token, "fatal")

        self.assertEqual(queue.get(child.id).state, JobState.BLOCKED)
        self.assertEqual(queue.get(grandchild.id).state, JobState.BLOCKED)
        self.assertIsNone(queue.claim("w"))

    def test_add_dependency_detects_cycle_and_requires_pending_target(self) -> None:
        queue, _, _ = self.make_queue()
        a = queue.enqueue({"name": "a"})
        b = queue.enqueue({"name": "b"})
        queue.add_dependency(b.id, a.id)
        with self.assertRaises(DependencyCycleError):
            queue.add_dependency(a.id, b.id)

        lease = queue.claim("w")
        self.assertEqual(lease.id, a.id)
        with self.assertRaises(InvalidStateError):
            queue.add_dependency(a.id, b.id)
