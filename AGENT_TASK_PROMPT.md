# Smart Local Agent Task Prompt

Paste this after Pi starts and auto-loads `AGENTS.md`.

```text
Work as an autonomous coding agent on this DurableQ benchmark.

Goal:
- Make the benchmark implementation correct, not just one isolated assertion.
- Choose the smallest coherent implementation scope yourself. If one function is enough, patch one function. If several related functions must change together, make that related change set.
- Prefer a clean, maintainable implementation over a test-specific workaround.

Start by reading only what you need:
- Read TASK.md.
- Read the relevant source files.
- Read tests only as needed to understand the expected public behavior.
- Do not modify supplied tests.

Before editing, establish the baseline:
python3 -m compileall -q src tests
python3 run_tests.py

Implementation rules:
- Preserve the public API, CLI contract, enum values, dataclass fields, exception types, and JSON field names.
- Runtime code must use only the Python standard library.
- Keep edits focused and explain the scope you chose before patching.
- Do not rewrite whole files.
- Do not use scripts, heredocs, shell redirection, or generated code to edit source files.
- Do not collapse helper modules back into queue.py.
- Keep src/durableq/queue.py under 300 lines.
- Do not use git commands.

After each patch, run:
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py

If ruff is not installed, say that and continue with compile, file-size, and tests.

Stop when:
- The benchmark tests pass, or
- You are blocked and can state the exact blocker, current failing command, and smallest next change.

Do not continue into speculative refactors after tests pass.
```

For a narrower diagnostic run, replace the baseline and final test commands with one exact unittest target, but keep the same implementation rules.
