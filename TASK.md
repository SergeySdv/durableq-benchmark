# DurableQ: production-safety repair task

You inherited an incomplete SQLite-backed work queue used by local build and coding agents. The public data types, method signatures, CLI surface, database columns, and supplied tests already exist. Complete the implementation so it is safe under concurrency and obeys every behavior below.

This is a repository-level task. Read the whole repository before editing. You may refactor implementation code and add tests, but **do not modify or remove the supplied tests**.

## Branching requirement

Before implementing the solution, create and work on a dedicated branch for
your run. The branch name must identify the agent harness and model clearly so
results are attributable later.

Use this format:

```text
solution/<agent-harness>/<model-name>
```

Examples:

- `solution/pi/qwen3.6-27b-mlx`
- `solution/pi/zai-glm-4.7`
- `solution/opencode/qwen3.6-35b-mlx`

If you retry the same model, append a short run suffix such as
`-run2` or `-20260619`. Do not commit solution code directly on `main`.

## Implementation layout

The queue implementation is intentionally split into small modules so local
coding agents can patch narrow areas instead of rewriting one large file:

- `src/durableq/queue.py`: public `DurableQueue` API and state-transition orchestration.
- `src/durableq/storage.py`: SQLite connection and transaction context managers.
- `src/durableq/schema.py`: table, index, and constraint creation.
- `src/durableq/codec.py`: JSON serialization and `sqlite3.Row` to `Job` mapping.
- `src/durableq/models.py`: public dataclasses and enums.
- `src/durableq/exceptions.py`: public exception types.
- `src/durableq/cli.py`: command-line interface.

Preserve this split. When fixing a behavior, edit the smallest relevant module.
Do not collapse helpers back into `queue.py`.

## Constraints

- Python **3.11 or newer**.
- Runtime dependencies: **Python standard library only**.
- Keep SQLite as the persistence layer; no service, daemon, or network dependency.
- Preserve all public method signatures in `src/durableq/queue.py`.
- Preserve the enum values, dataclass fields, public exception types, CLI commands, and JSON field names.
- Multiple `DurableQueue` instances, threads, and processes may share one database file.
- Use the injected `clock` for queue behavior. Timestamps are finite Unix-time floats.

## Job states

The exact state values are:

- `pending`
- `leased`
- `succeeded`
- `failed`
- `cancelled`
- `blocked`

`attempts` starts at zero and increments **only when a claim succeeds**. `succeeded`, `failed`, `cancelled`, and `blocked` are terminal.

## 1. Validation and persistence

- Payloads and results must be JSON-serializable with non-finite numbers rejected. A failed result serialization must leave the current lease untouched.
- Boolean values do not count as integers or numbers for numeric arguments.
- `retry_base_seconds`, `retry_max_seconds`, `lease_seconds`, and `extend_seconds` must be finite and positive.
- `retry_max_seconds >= retry_base_seconds`.
- `busy_timeout_ms` must be a positive integer.
- `priority`, `max_attempts`, `limit`, and `offset` must be true integers. `max_attempts >= 1`, `1 <= limit <= 1000`, and `offset >= 0`.
- Required IDs, worker IDs, lease tokens, errors, and dedupe keys must be non-empty strings where applicable.
- `depends_on` must be an iterable of unique, non-empty job IDs. Every referenced job must exist. Invalid calls must not leave partial rows or edges.
- Unknown job IDs raise `JobNotFoundError`; invalid caller input raises `ValidationError`.
- Data must survive closing and reopening the queue.

## 2. Enqueue and active deduplication

`enqueue(...)` creates a pending job unless an unsuccessful terminal dependency already exists.

When `dedupe_key` is set:

- At most one job with that key may be in `pending` or `leased` state.
- An enqueue using an already-active key returns the exact existing job, including its original payload and policy values. The new request does not update it.
- This must remain true under simultaneous enqueues from different queue instances.
- Terminal jobs release the key, so a later enqueue may create a new job.

If any dependency is already `failed`, `cancelled`, or `blocked`, the new job is immediately `blocked` with `last_error == "dependency did not succeed"`.

## 3. Atomic claim and scheduling order

`claim(worker_id, lease_seconds=...)` must perform maintenance and selection atomically:

1. Reconcile all expired leases.
2. Propagate dependency failures to blocked descendants.
3. Select one eligible job.

A job is eligible only when:

- its state is `pending`;
- `available_at <= now`; and
- every dependency is `succeeded`.

Selection order is exactly:

1. higher `priority` first;
2. lower `available_at` first;
3. lower `created_at` first;
4. lexicographically lower `id` first.

On success, claim must atomically:

- change the state to `leased`;
- increment `attempts` by one;
- store the worker ID;
- generate a fresh opaque lease token;
- set `lease_expires_at = now + lease_seconds`.

Return `None` when no job is eligible. Concurrent claimers must never receive the same attempt.

## 4. Lease safety

`heartbeat`, `complete`, and `fail` are permitted only when all of these are true:

- the job is currently `leased`;
- the supplied token exactly matches the stored token;
- `lease_expires_at > now`.

The exact expiry boundary counts as expired. Wrong, stale, cancelled, completed, or expired tokens raise `LeaseLostError` without applying the requested operation.

When an operation discovers that its otherwise-matching lease has expired, the expiry transition itself must still be committed before `LeaseLostError` is raised.

### Heartbeat

Set the new expiry to exactly `now + extend_seconds` and update `updated_at`.

### Complete

- Validate the result before changing the database.
- Set state to `succeeded`.
- Persist the decoded result value.
- Clear all lease fields and `last_error`.

### Fail and retry

Let `attempts` be the number already recorded for the current lease.

- If `attempts < max_attempts`, return the job to `pending` and set:

  `available_at = now + min(retry_base_seconds * 2 ** (attempts - 1), retry_max_seconds)`

- Otherwise, set state to `failed`.
- Store the supplied error in `last_error` and clear all lease fields.
- A terminal failure must recursively block pending descendants.

## 5. Expired leases

`reap_expired()` processes every leased job where `lease_expires_at <= now`, in one safe transaction, and returns the number processed.

An expired lease follows the same retry versus terminal-failure rule as `fail`, using `last_error == "lease expired"`. A terminal expiration recursively blocks pending descendants.

`claim()` and `stats()` also perform this expiration maintenance before their main work.

## 6. Dependencies

A job can run only after **all** dependencies succeed.

`add_dependency(job_id, depends_on_id)` must:

- require both jobs to exist;
- allow edges to be added only while the target job is `pending`;
- be idempotent when that exact edge already exists;
- reject self-dependencies and direct or transitive cycles with `DependencyCycleError`;
- make no partial change on failure;
- immediately block the target if the new parent is `failed`, `cancelled`, or `blocked`.

Whenever a job becomes `failed`, `cancelled`, or `blocked`, recursively change every pending descendant whose dependency chain can no longer succeed to `blocked`, set `last_error` to `"dependency did not succeed"`, and clear lease fields.

`cancel(job_id)`:

- may change `pending` or `leased` to `cancelled`;
- clears lease fields;
- recursively blocks pending descendants;
- is idempotent for an already-cancelled job;
- raises `InvalidStateError` for `succeeded`, `failed`, or `blocked` jobs.

## 7. Listing and statistics

`list_jobs(...)`:

- accepts `JobState` members or valid state strings;
- removes duplicate state filters;
- rejects unknown states and invalid pagination;
- orders by `created_at ASC, id ASC`;
- returns dependency IDs sorted lexicographically.

`stats()` first performs expiration and blocked-state maintenance, then returns integer keys for every state plus:

- `total`: total number of jobs;
- `ready`: pending jobs available now whose dependencies are all succeeded.

Every state key must be present even when its count is zero.

## 8. CLI contract

Keep all commands currently defined in `durableq.cli`:

- `enqueue`
- `claim`
- `heartbeat`
- `complete`
- `fail`
- `cancel`
- `show`
- `list`
- `stats`
- `reap`
- `add-dependency`

Successful commands print exactly one JSON value to stdout and exit zero. An empty claim prints JSON `null`.

Expected `DurableQError` failures print one machine-readable object to stderr:

```json
{"error":{"message":"...","type":"ValidationError"}}
```

and return exit code `2`. Invalid payload/result JSON must use this same error path.

## 9. Quality expectations

- Keep state transitions transactional and easy to audit.
- Keep files small and patchable. `queue.py` is at the size limit for this benchmark; prefer focused edits and helper functions in the smaller modules when appropriate.
- Avoid process-local locks as the only concurrency protection; correctness must come from SQLite transactions/constraints.
- Do not swallow database errors broadly.
- Add candidate-authored tests for important edge cases, especially concurrency and rollback.
- Do not hard-code supplied test inputs or inspect the evaluator at runtime.

## Completion check

Run:

```bash
python3 run_tests.py
```

All supplied tests must pass. Hidden tests apply heavier concurrency, rollback, graph, and boundary cases.
