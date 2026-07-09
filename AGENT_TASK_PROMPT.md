# Smart Local Agent Task Prompt

Paste this after Pi starts and auto-loads `AGENTS.md`.

```text
Work as a careful local coding agent on this DurableQ benchmark.

Goal:
- Improve the implementation incrementally.
- Passing one targeted failing test with a small verified patch is success for this turn.
- Each turn must leave the repository no worse than before.

Start by reading only what you need:
- Read TASK.md.
- Read the relevant source files.
- Read only the failing test you are currently targeting.
- Do not modify supplied tests.

Before editing, establish the full baseline:
python3 -m compileall -q src tests
python3 run_tests.py

Then choose exactly one failing test from that baseline. Prefer the first
validation or traceback failure.

For that one test only:
1. Quote the exact failing test name and the relevant traceback line.
2. Inspect only the smallest relevant source range.
3. Make one small patch in the smallest relevant module.
4. Do not move to another failure in the same response.

Implementation rules:
- Preserve the public API, CLI contract, enum values, dataclass fields, exception types, and JSON field names.
- Runtime code must use only the Python standard library.
- Keep edits focused and explain the scope you chose before patching.
- Do not rewrite whole files.
- Do not attempt a full DurableQ implementation in one response.
- Do not inspect all tests.
- Do not use scripts, heredocs, shell redirection, or generated code to edit source files.
- Do not collapse helper modules back into queue.py.
- Keep src/durableq/queue.py under 300 lines.
- Do not use git commands.

After each patch, run:
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 -m unittest <the exact test you targeted> -v

If ruff is not installed, say that and continue with compile, file-size, and tests.

Stop when:
- The targeted test passes, or
- You are blocked and can state the exact blocker, current failing command, and smallest next change.

After stopping, report:
- what changed;
- which verification commands passed or failed;
- the next failing test to target.

Only after three successful single-test fixes in separate turns may you propose
a broader related patch. Do not continue into speculative refactors after a test
passes.
```

For a stronger-model full benchmark run, replace the single-test stop condition
with the full `python3 run_tests.py` loop, but keep the no-git, no-test-edit,
no-whole-file-rewrite, and queue.py size rules.
