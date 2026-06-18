# Local Agent Tooling Guardrails

This repository includes guardrails for local coding agents. They are already
implemented. Use them to keep patches small and catch damage quickly while
working on `TASK.md`.

## Required Loop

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

If `ruff` is unavailable, continue with compile, file-size, and tests. Run
`pre-commit run --all-files` only after tests are already passing.

## Single-Test Mode

For weaker/local agents, prefer one failing unittest target at a time:

```bash
python3 -m unittest tests.test_dependencies.DependencyTests.test_add_dependency_detects_cycle_and_requires_pending_target -v
```

The agent should fix only that test, run the checks, then stop. Do not let it
move to a second failure in the same response.

## Patch Discipline

- Fix the first failing test or traceback only.
- Use `rg` to find code, inspect a small range, then patch one function.
- Do not rewrite whole files.
- Do not use scripts, shell redirection, or heredocs to generate or rewrite code.
- Do not expand `src/durableq/queue.py` beyond 300 lines.
- Preserve the split between `queue.py`, `storage.py`, `schema.py`, and
  `codec.py`.
- Do not run destructive git commands unless the user explicitly asks.

## Available Tools

- `.pre-commit-config.yaml`: final guardrail suite.
- `scripts/check_file_size.py`: file-size limit check.
- `python3 -m compileall -q src tests`: syntax and import compilation check.
- `ruff check --ignore=F401 src tests`: lint check with scaffold imports ignored.
- `radon cc src -nc`: complexity report for careful inspection, not broad refactor.

## Stop Conditions

Stop and rerun the current test if you begin:

- explaining multiple failures at once;
- designing a full implementation from scratch;
- editing more than one behavior in a patch;
- rewriting a full module;
- using Python scripts or shell text generation to edit source files;
- changing tests instead of implementation.
