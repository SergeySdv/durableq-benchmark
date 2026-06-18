# Next Local Agent Task Prompt

Paste this after Pi starts and auto-loads `AGENTS.md`.

```text
Use single-test mode.

Do not implement TASK.md broadly.
Do not read all tests.
Do not analyze all failures.

Run only:
python3 -m compileall -q src tests
python3 -m unittest tests.test_basic.BasicTests.test_validation_and_missing_job_errors -v

Fix only:
tests.test_basic.BasicTests.test_validation_and_missing_job_errors

Allowed edit:
src/durableq/queue.py enqueue() validation only.

Do not edit claim().
Do not edit add_dependency().
Do not edit fail().
Do not use Python scripts.
Do not use git commands.
Do not rewrite a whole method unless the patch is under 10 lines.

Inspect with:
rg -n "def enqueue|max_attempts" src/durableq/queue.py
nl -ba src/durableq/queue.py | sed -n '40,95p'

After one patch, run only:
python3 -m compileall -q src tests
python3 -m unittest tests.test_basic.BasicTests.test_validation_and_missing_job_errors -v

Then stop.
```

If that test passes, use this template for the next failing test:

```text
Use single-test mode.

Run only:
python3 -m compileall -q src tests
python3 -m unittest <exact unittest target> -v

Fix only:
<exact unittest target>

Allowed edit:
<one function or one small module area only>

Do not inspect unrelated failures.
Do not use Python scripts.
Do not use git commands.
Do not rewrite a whole method unless the patch is under 10 lines.

After one patch, run only:
python3 -m compileall -q src tests
python3 -m unittest <exact unittest target> -v

Then stop.
```
