# DurableQ coding-agent benchmark

DurableQ is an intentionally incomplete, file-backed work queue. Your task is to make it concurrency-safe and behaviorally complete without changing its public API.

Read [`TASK.md`](TASK.md) before making changes.

## Run the public tests

```bash
python3 run_tests.py
```

No third-party package is required.

## Try the CLI

From the repository root:

```bash
PYTHONPATH=src python3 -m durableq --db demo.sqlite3 enqueue '{"task":"lint"}' --priority 5
PYTHONPATH=src python3 -m durableq --db demo.sqlite3 claim --worker local-agent
```

The benchmark is designed to exercise repository navigation, SQLite transactions, concurrency, graph reasoning, validation, API preservation, testing, and CLI behavior.
