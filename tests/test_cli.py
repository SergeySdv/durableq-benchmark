from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from durableq.cli import main


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = str(Path(self.temp.name) / "queue.sqlite3")

    def call(self, *args: str):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--db", self.db, *args])
        return code, out.getvalue(), err.getvalue()

    def test_enqueue_claim_complete_round_trip(self) -> None:
        code, out, _ = self.call("enqueue", '{"task":"lint"}', "--priority", "3")
        self.assertEqual(code, 0)
        enqueued = json.loads(out)
        code, out, _ = self.call("claim", "--worker", "cli")
        claimed = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(claimed["id"], enqueued["id"])

        code, out, _ = self.call(
            "complete",
            claimed["id"],
            claimed["lease_token"],
            "--result",
            '{"ok":true}',
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["state"], "succeeded")

    def test_expected_errors_are_json_on_stderr(self) -> None:
        code, out, err = self.call("show", "missing")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        body = json.loads(err)
        self.assertEqual(body["error"]["type"], "JobNotFoundError")
