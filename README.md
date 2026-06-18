# DurableQ coding-agent benchmark

DurableQ is an intentionally incomplete, file-backed work queue. Your task is to make it concurrency-safe and behaviorally complete without changing its public API.

Read [`TASK.md`](TASK.md) before making changes.

## Code layout

The implementation is split to keep local-agent edits small:

- `src/durableq/queue.py` contains the public `DurableQueue` methods and state transitions.
- `src/durableq/storage.py` owns SQLite connections and transaction contexts.
- `src/durableq/schema.py` owns schema creation.
- `src/durableq/codec.py` owns JSON serialization and row-to-model mapping.
- `src/durableq/cli.py` owns the CLI contract.

When working on the task, patch the smallest relevant file and avoid broad
rewrites of `queue.py`.

## Run the public tests

```bash
python3 run_tests.py
```

No third-party package is required.

## Optional local-agent guardrails

For benchmark runs with local coding agents, install development tools and run
the guard checks:

```bash
pip install -e ".[dev]"
pre-commit run --all-files
```

The guardrails compile the code, check file size, run lightweight linting, and
report complex functions.

## Try the CLI

From the repository root:

```bash
PYTHONPATH=src python3 -m durableq --db demo.sqlite3 enqueue '{"task":"lint"}' --priority 5
PYTHONPATH=src python3 -m durableq --db demo.sqlite3 claim --worker local-agent
```

The benchmark is designed to exercise repository navigation, SQLite transactions, concurrency, graph reasoning, validation, API preservation, testing, and CLI behavior.
