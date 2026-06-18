# Feature: Local Agent Tooling Guardrails

## Goal

Add repository tooling that helps weaker/local coding agents avoid common failure modes:

- syntax-breaking edits
- full-file rewrites
- oversized files
- excessive function complexity
- unformatted or lint-broken code
- skipping tests after patches

This feature is for the next benchmark run. Implement it separately from the DurableQ queue logic task.

## Required Tools

Use Python-standard project tooling:

- `ruff` for linting and formatting
- `pre-commit` for repeatable local hooks
- `radon` for complexity checks
- `python3 -m compileall` or `python3 -m py_compile` for syntax checks

Install command:

```bash
pip install ruff pre-commit radon
```

## Files To Add

Add a `.pre-commit-config.yaml` file with these hooks:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.12.0
    hooks:
      - id: ruff-check
        args: [--ignore=F401]

  - repo: local
    hooks:
      - id: python-compile
        name: python compile
        entry: python3 -m compileall -q src tests
        language: system
        pass_filenames: false

      - id: file-size-guard
        name: file size guard
        entry: python3 scripts/check_file_size.py
        language: system
        pass_filenames: false

      - id: complexity-guard
        name: complexity guard
        entry: radon cc src -nc
        language: python
        additional_dependencies:
          - radon
        pass_filenames: false
```

Add `scripts/check_file_size.py`.

Note: the baseline benchmark currently contains `src/durableq/queue.py`, which is
already over 300 lines. The implemented guard may allow that known legacy file
with a stricter upper cap while still warning agents not to expand it. New Python
files should stay at or below 300 lines.

```python
from pathlib import Path

MAX_LINES = 300

failed = False
for path in Path("src").rglob("*.py"):
    lines = path.read_text().splitlines()
    if len(lines) > MAX_LINES:
        print(f"{path}: {len(lines)} lines > {MAX_LINES}")
        failed = True

raise SystemExit(1 if failed else 0)
```

## Agent Workflow Rule

Add this rule to the next agent prompt:

```text
Before editing, run targeted tests.

After every patch, run:
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py

Never rewrite files over 300 lines. If a file is too large, patch one function only.
Use rg to find code, inspect a small surrounding range, make one patch, then test.
Never use git checkout, git restore, git reset, or any command that discards changes
unless the user explicitly asks for it.
Use `pre-commit run --all-files` only as a final guardrail after targeted tests
are already passing.
```

## Verification

After implementing this feature, run:

```bash
pre-commit run --all-files
python3 run_tests.py
```

Expected result:

- hooks run without syntax errors
- file-size guard reports oversized files if any exist
- existing benchmark tests still run normally

## Benchmark Question

Use this setup to compare whether the same local model and harness:

- makes fewer syntax-breaking edits
- avoids full-file rewrites
- patches smaller regions
- reaches passing tests faster
- recovers better from failures
