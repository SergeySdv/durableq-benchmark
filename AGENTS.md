# DurableQ Local Agent Rules

These rules are for Pi and other local coding agents. Follow them before any
repository task.

## Default Mode

Do not implement `TASK.md` broadly unless the user explicitly gives that as the
current task. Prefer single-test mode.

Hard rules:

- Do not produce a full implementation plan for the whole repository.
- Do not analyze every test at once.
- Do not rewrite whole files.
- Do not expand `src/durableq/queue.py` beyond 300 lines.
- Do not collapse helper modules back into `queue.py`.
- Do not use scripts, heredocs, shell redirection, or generated code to edit files.
- Do not run `git checkout`, `git restore`, `git reset`, or any command that
  discards changes unless the user explicitly asks.
- Do not modify or remove supplied tests.
- Preserve the public API, CLI contract, enum values, dataclass fields,
  exception types, and JSON field names.
- Runtime code must use only the Python standard library.

## Required Work Loop

Before editing:

```bash
python3 -m compileall -q src tests
python3 run_tests.py
```

After every patch:

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

If `ruff` is not installed, say that and continue with compile, file-size, and
tests. Use `pre-commit run --all-files` only after tests are already passing.

## Single-Test Mode

When the user gives a specific failing test:

1. Run only that test.
2. Quote the exact failing test name or traceback line.
3. Use `rg` to find the relevant code.
4. Inspect only a small range with `sed` or `nl`, usually 20-60 lines.
5. Make one small patch in the smallest relevant module.
6. Run compile and that same test.
7. Stop. Do not move to another failure in the same response.

## Stop Triggers

Stop and ask if you are about to:

- explain multiple failing behaviors at once;
- design a full DurableQ implementation;
- inspect unrelated tests or modules;
- edit outside the named function or module;
- replace a whole method with more than a small focused patch;
- use Python scripts or shell text generation to edit source files;
- use git commands.

## Module Map

- `src/durableq/queue.py`: public `DurableQueue` API and state-transition orchestration.
- `src/durableq/storage.py`: SQLite connection and transaction context managers.
- `src/durableq/schema.py`: table, index, and constraint creation.
- `src/durableq/codec.py`: JSON serialization and `sqlite3.Row` to `Job` mapping.
- `src/durableq/models.py`: public dataclasses and enums.
- `src/durableq/exceptions.py`: public exception types.
- `src/durableq/cli.py`: command-line interface.

## Tooling

Read `AGENT_TOOLING_GUARDRAILS.md` for the guardrail commands. The tooling is
already implemented; do not recreate it.
