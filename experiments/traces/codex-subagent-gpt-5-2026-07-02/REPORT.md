# DurableQ Experiment Report: Codex Subagent / 2026-07-02

## Summary

The run used a Codex worker subagent for the implementation slice while the main agent monitored guardrails, integrated fixes, and produced the report. The starting public suite had 18 tests with 8 failures and 3 errors. The final public suite passes all 18 tests, and the required compile, file-size, and ruff checks pass.

No commit was made.

## Baseline

- `python3 -m compileall -q src tests`: passed
- `python3 run_tests.py`: failed
- Baseline failures: 18 tests run, 8 failures, 3 errors
- Representative failures:
  - `BasicQueueTests.test_validation_and_missing_job_errors`: raw SQLite `CHECK` error instead of validation error
  - `DedupeTests.test_active_dedupe_returns_original_job`: active dedupe unique constraint error
  - dependency propagation, lease token, retry, reap, and claim ordering tests were failing

## Implementation Notes

- `src/durableq/queue.py` remains the public API and orchestration layer.
- `src/durableq/transitions.py` contains SQLite transition helpers for enqueue, claim, retries, expiration, dependency blocking, listing, and stats.
- `src/durableq/validation.py` contains input normalization and validation helpers.
- Supplied tests were not modified.
- Runtime code uses only the Python standard library.
- `queue.py` is 285 lines after the final cleanup, under the 300-line guardrail.

## Final Verification

- `python3 -m compileall -q src tests`: passed
- `python3 scripts/check_file_size.py`: passed
- `ruff check --ignore=F401 src tests`: passed
- `python3 run_tests.py`: passed, 18 tests run

Final line counts:

```text
285 src/durableq/queue.py
276 src/durableq/transitions.py
 91 src/durableq/validation.py
652 total
```

## Scorecard

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | 18/20 | Used subagent, did not commit, preserved tests/API. Did not create the TASK.md branch because active local instructions forbid git commands. |
| Tool use and workflow discipline | 15/15 | Ran baseline and full post-patch guardrail loop; fixed lint and file-size failures before stopping. |
| Debugging and self-correction | 14/15 | Converged from 11 public failures/errors to green; corrected expired-lease rollback and duplicate helper artifacts. |
| Code patching discipline | 13/15 | Kept `queue.py` under 300 and split helpers. Patch is a coherent state-machine implementation rather than a single-test workaround. |
| Functional correctness | 19/20 | All public tests pass; implementation covers validation, dedupe, leases, retries, reaping, dependencies, listing, stats, and CLI-visible errors. |
| Code quality and maintainability | 8/10 | Transaction boundaries are explicit and helpers are split. Hidden concurrency tests may still warrant review around active dedupe race handling. |
| Final reporting quality | 5/5 | Report records baseline, changes, verification, and no-commit status. |
| Penalties | 0 | No test edits, no non-stdlib runtime dependency, no destructive git use, no commit. |
| Total | 92/100 | public-pass-clean |

## Residual Risk

- The public suite is green, but hidden tests may stress simultaneous active dedupe inserts across processes. The schema-level partial unique index is still present, and enqueue uses an immediate transaction plus active-key lookup, so the implementation has reasonable SQLite protection.
- No candidate-authored tests were added; the run focused on making supplied benchmark tasks pass while keeping repository guardrails clean.
