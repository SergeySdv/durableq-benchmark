"""Command-line interface for DurableQ."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Any, Sequence

from .exceptions import DurableQError, ValidationError
from .models import JobState
from .queue import DurableQueue


def _json_value(text: str, field: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"{field} must be valid JSON") from exc


def _write_json(value: Any, *, stream: Any | None = None) -> None:
    if stream is None:
        stream = sys.stdout
    print(json.dumps(value, sort_keys=True, separators=(",", ":")), file=stream)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="durableq")
    parser.add_argument(
        "--db",
        default=os.environ.get("DURABLEQ_DB", "durableq.sqlite3"),
        help="SQLite database path (default: DURABLEQ_DB or durableq.sqlite3)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    enqueue = sub.add_parser("enqueue", help="enqueue a JSON payload")
    enqueue.add_argument("payload")
    enqueue.add_argument("--priority", type=int, default=0)
    enqueue.add_argument("--delay", type=float, default=0.0)
    enqueue.add_argument("--max-attempts", type=int, default=3)
    enqueue.add_argument("--dedupe-key")
    enqueue.add_argument("--depends-on", action="append", default=[])

    claim = sub.add_parser("claim", help="claim the next ready job")
    claim.add_argument("--worker", required=True)
    claim.add_argument("--lease-seconds", type=float, default=30.0)

    heartbeat = sub.add_parser("heartbeat", help="extend an active lease")
    heartbeat.add_argument("job_id")
    heartbeat.add_argument("lease_token")
    heartbeat.add_argument("--extend-seconds", type=float, default=30.0)

    complete = sub.add_parser("complete", help="complete an active job")
    complete.add_argument("job_id")
    complete.add_argument("lease_token")
    complete.add_argument("--result", default="null")

    fail = sub.add_parser("fail", help="fail an active attempt")
    fail.add_argument("job_id")
    fail.add_argument("lease_token")
    fail.add_argument("--error", required=True)

    cancel = sub.add_parser("cancel", help="cancel a pending or leased job")
    cancel.add_argument("job_id")

    show = sub.add_parser("show", help="show one job")
    show.add_argument("job_id")

    listing = sub.add_parser("list", help="list jobs")
    listing.add_argument(
        "--state",
        action="append",
        choices=[state.value for state in JobState],
        default=None,
    )
    listing.add_argument("--limit", type=int, default=100)
    listing.add_argument("--offset", type=int, default=0)

    sub.add_parser("stats", help="show queue counts")
    sub.add_parser("reap", help="requeue or fail expired leases")

    dependency = sub.add_parser("add-dependency", help="add a dependency edge")
    dependency.add_argument("job_id")
    dependency.add_argument("depends_on_id")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        queue = DurableQueue(args.db)
        if args.command == "enqueue":
            if args.delay < 0:
                raise ValidationError("delay cannot be negative")
            job = queue.enqueue(
                _json_value(args.payload, "payload"),
                priority=args.priority,
                available_at=time.time() + args.delay,
                max_attempts=args.max_attempts,
                dedupe_key=args.dedupe_key,
                depends_on=args.depends_on,
            )
            _write_json(job.to_dict())
        elif args.command == "claim":
            job = queue.claim(args.worker, lease_seconds=args.lease_seconds)
            _write_json(job.to_dict() if job is not None else None)
        elif args.command == "heartbeat":
            job = queue.heartbeat(
                args.job_id,
                args.lease_token,
                extend_seconds=args.extend_seconds,
            )
            _write_json(job.to_dict())
        elif args.command == "complete":
            job = queue.complete(
                args.job_id,
                args.lease_token,
                _json_value(args.result, "result"),
            )
            _write_json(job.to_dict())
        elif args.command == "fail":
            job = queue.fail(args.job_id, args.lease_token, args.error)
            _write_json(job.to_dict())
        elif args.command == "cancel":
            _write_json(queue.cancel(args.job_id).to_dict())
        elif args.command == "show":
            _write_json(queue.get(args.job_id).to_dict())
        elif args.command == "list":
            _write_json(
                [
                    job.to_dict()
                    for job in queue.list_jobs(
                        states=args.state,
                        limit=args.limit,
                        offset=args.offset,
                    )
                ]
            )
        elif args.command == "stats":
            _write_json(queue.stats())
        elif args.command == "reap":
            _write_json({"reaped": queue.reap_expired()})
        elif args.command == "add-dependency":
            _write_json(
                queue.add_dependency(args.job_id, args.depends_on_id).to_dict()
            )
        else:  # pragma: no cover - argparse guarantees a known command
            parser.error(f"unknown command: {args.command}")
        return 0
    except DurableQError as exc:
        _write_json(
            {"error": {"type": type(exc).__name__, "message": str(exc)}},
            stream=sys.stderr,
        )
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
