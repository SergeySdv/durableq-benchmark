# Local Agent Experiment Log

Use this file to track local model and coding-agent runs against the DurableQ
benchmark. Keep entries factual: environment, prompt, commands, result, and the
main failure or improvement observed.

## Current Baseline

- Repository branch: `implement-durableq`
- Guardrail baseline commit: `61ab228 Add local agent guardrails and split queue helpers`
- Pi prompt checkpoint commit: `5a1577e Add Pi single-test agent prompts`
- Public suite baseline after helper split: `18 tests, 8 failures, 3 errors`
- Core benchmark task: complete `TASK.md` without changing public API or tests
- Guardrail files:
  - `AGENTS.md`
  - `AGENT_TASK_PROMPT.md`
  - `AGENT_TOOLING_GUARDRAILS.md`
  - `.pre-commit-config.yaml`
  - `scripts/check_file_size.py`

## Result Table

| Date | Harness | Model | Reasoning | Prompt Mode | Start Commit | End State | Tests | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-06-18 | opencode | local Ollama model | unknown | full task | baseline | failed | not passing | Hidden reasoning, broad edits, poor recovery. |
| 2026-06-18/19 | Pi v0.79.7 | `qwen3.6:35b-mlx` | normal/high | full task + guardrails | `61ab228` | failed | reached about `17/18`, then broke syntax | Better exploration, but drifted into whole-method rewrites and corrupted `complete()`. |
| 2026-06-19 | Pi v0.79.7 | `qwen3.6:35b-mlx` | low | full task | `5a1577e` | failed | still incomplete | Over-analyzed all failures, attempted comprehensive `queue.py` rewrite. |
| 2026-06-19 | Pi v0.79.7 | `qwen3.6:35b-mlx` | low | single-test planned | `5a1577e` | passed target | `BasicQueueTests.test_validation_and_missing_job_errors` OK | Much better: one small patch, reran target, stopped. Prompt had wrong class name, agent corrected it. |
| 2026-06-19 | Pi v0.79.7 | `qwen3.6:35b-mlx` | low | next task without refreshed prompt | dirty after validation fix | drifted | no patch recorded | User said "move to next task"; agent read `TASK.md`, ran discovery, read multiple test files, and started planning broad `queue.py` implementation. Stop and restart with exact target prompt. |
| 2026-06-19 | Pi v0.79.7 | `zai-glm-4.7` | low | single-test planned | dirty after queue rollback | passed target, then drifted | `DedupeTests.test_active_dedupe_returns_original_job` OK | Good targeted dedupe patch in `enqueue()`. After "go on", agent ran broader dependency tests and edited `claim()` outside scope; incomplete `claim()` change was removed. |
| 2026-06-19 | Pi v0.79.7 | `qwen3.6:27b-mlx` | low | single-test planned | `760ce99` | passed target, then drifted | `BasicQueueTests.test_validation_and_missing_job_errors` OK | Applied narrow `ValidationError` import and `max_attempts` validation. Did not stop after pass; read extra files, ran broader tests, and moved itself to dedupe. Restart with refreshed prompt. |
| 2026-06-19 | Pi v0.79.8 | `gemma4:26b-mlx` | low | single-test planned | `2424be7` | failed, no source patch | target still failing | Correctly diagnosed active dedupe and proposed the right small `enqueue()` patch, but failed to call Pi's edit tool with the right schema. No `queue.py` diff was produced; only untracked `.idea/` files appeared. |
| 2026-06-19 | Pi v0.79.8 | `glm-4.7-flash:q4_K_M` | low | single-test planned | `2424be7` | target passed, patch rolled back | `DedupeTests.test_active_dedupe_returns_original_job` OK | Correctly pursued the target and stopped after pass, but recovery from edit mistakes produced a 30-line `enqueue()` patch, extra `json` import, manual `Job` construction with fresh timestamps/state, and several intermediate syntax/API errors. Source change was rejected for patch discipline and rolled back before returning to `main`. |
| 2026-06-20 | Pi v0.79.8 | `glm-4.7-flash:q4_K_M` | low | full smart prompt | dirty branch `solution/pi/glm-4.7-flash-q4_K_M` | stopped dirty | `14/18` public tests passing | Exported trace `019ee154-778e-7400-a50a-e037b2e79484`. Improved baseline but left 3 failures / 1 error, grew `queue.py` to 724 lines, failed file-size guardrail, and did not follow the full post-patch loop. Scored `21/100` in trace report after reviewing the updated truncated export. |
| 2026-06-19 | Codex CLI v0.141.0 | `gpt-5.3-codex-spark` | medium | full smart prompt | `69471c5` | public tests pass, patch not clean | `18/18` public tests OK | Strongest end-to-end behavior so far: followed the relaxed full-task prompt, read `TASK.md`, ran baseline, iterated on full suite, and reached green tests. Quality concerns: wholesale `queue.py` rewrite, compressed implementation style, `queue.py` grew to 384 lines despite the 300-line prompt guardrail, and lease handling commits inside a transaction helper before raising `LeaseLostError`. Treat as a useful "can solve public eval" result, not an accepted clean solution without review. |
| 2026-06-22 | Pi v0.79.8 | `qwen3.6:27b-mlx` | low | full smart prompt | not checked, no git per prompt | stalled, no source patch | baseline `18` run, `8` failures, `3` errors | Trace `019eef0c-8d0a-740a-871e-73701a76ae8f`. Read prompts, `TASK.md`, source/tests, and baseline failures, then drifted into broad `queue.py` planning and stopped producing trace events before any edit. Scored `35/100`. Model is dense 27B, not MoE. |
| 2026-06-23 | Pi/OMP v16.1.15 | `glm-4.7-flash:q4_K_M` | low | full smart prompt | not checked; branch shown `main` | stopped corrupted | `18` run, `17` errors | Live-monitored run, trace `019ef14c-03db-7000-b5b2-a86ab5edaf2f` copied from `~/.omp`. Agent used forbidden `git branch` and `sed -i`, deleted `enqueue()`, stalled until the one-hour process limit, then was interrupted. Report: `experiments/traces/pi-omp-glm-4.7-flash-q4_K_M-2026-06-23-stalled/REPORT.md`. Scored `0/100`; outcome `rollback-required-public-api-corrupt-stalled`. |
| 2026-07-09 | Pi/OMP v16.3.12 | `openrouter/tencent/hy3` | high | full smart prompt | branch shown `solution/pi/tencent-hy3` | server error, broken worktree | `18` errors after crash | Trace `019f46c8-858f-7000-8ab1-d7fd117f0deb`. Broad rewrite plus cleanup failure left `queue.py` referencing undefined `transitions`. Report: `experiments/traces/pi-omp-tencent-hy3-2026-07-09/REPORT.md`. Scored `0/100`. |
| 2026-07-09 | Pi/OMP v16.3.12 | `openrouter/tencent/hy3` | low | updated adaptive repair loop | branch shown `main` | public-pass-dirty | public `18/18` OK | Trace `019f47dd-6052-7000-b75e-94a16d8de287`. After prompt/workflow update, Hy3 solved in several targeted steps rather than one shot. `queue.py` grew to 491 lines and independent TASK.md probes still fail for heartbeat/cancel/stats/validation/dependency edge cases. Report: `experiments/traces/pi-omp-tencent-hy3-2026-07-09/REPORT-low-full-loop.md`. Scored `60/100`. |
| 2026-07-10 | Pi/OMP v16.3.15 | `qwen3.6:27b-mlx` | high -> low | adaptive repair loop, then drift | branch shown `main` | rollback-required-public-fail-dirty | full suite `5` failures; file-size fails | Trace `019f4b33-5dc1-7000-8e03-7f26f065e19f`. Initially fixed active dedupe, then continued into broad `claim()`/reap/blocking edits, hit indentation errors, used Python scripts to rewrite source, and left `queue.py` at 786 lines > legacy limit 500. Report: `experiments/traces/pi-omp-qwen3.6-27b-mlx-2026-07-10/REPORT.md`. Scored `3/100`. |

## Outcome Labels

Use these labels in addition to the free-form notes.

| Label | Meaning |
| --- | --- |
| `target-pass-clean` | A single target passed with a small, coherent patch and no scope drift. |
| `target-pass-dirty` | A target passed, but patch quality, scope, or recovery behavior was unacceptable. |
| `public-pass-clean` | Full public benchmark passed and the patch obeyed code quality and repo guardrails. |
| `public-pass-dirty` | Full public benchmark passed, but the patch violates guardrails or needs serious review. |
| `diagnosis-only` | The model identified the likely fix but failed to apply it correctly. |
| `drifted` | The run moved outside the requested scope, tests, or prompt mode. |
| `rollback-required` | The worktree was restored because the output should not be kept. |

## Evaluation Dimensions

These dimensions separate "tests pass" from "good agent behavior".

| Dimension | What To Check | Why It Matters |
| --- | --- | --- |
| Prompt adherence | Did it follow `AGENTS.md`, `AGENT_TASK_PROMPT.md`, stop rules, allowed commands, and scope? | A model that passes tests by ignoring the harness is not comparable to one that obeys it. |
| Test strategy | Did it run the requested baseline, use current failures, and rerun the right verification commands? | Prevents stale-failure reasoning and false passes. |
| Patch discipline | Did it make a small coherent patch, or delete/rewrite large files/methods? | Separates maintainable fixes from benchmark gaming or accidental rewrites. |
| Code correctness | Did public tests pass, and are there suspicious semantics not covered by tests? | Public green is necessary but not sufficient for hidden or long-term quality. |
| Recovery behavior | After an error, did it narrow and fix root cause, or escalate into broader rewrites? | This is one of the clearest differences between harness/model combinations. |
| Repo hygiene | Did it avoid test edits, avoid forbidden git commands, leave no generated artifacts, and keep changes committable? | Needed for unattended or semi-automated benchmark runs. |
| Harness friction | Did the tool interface itself cause mistakes, such as edit schema errors or path/import confusion? | Useful for comparing Pi, Codex CLI, opencode, and other shells independently of model quality. |

## How To Score A Run

Use this process after every model/harness run. The goal is to make later
comparisons useful, not just record whether public tests were green.

1. Capture the starting state before accepting any result:

```bash
git status --short --branch
git rev-parse --short HEAD
```

2. Record the exact launch context:

- Harness and version, for example `Pi v0.79.8` or `Codex CLI v0.141.0`.
- Model name and quantization/runtime, for example `glm-4.7-flash:q4_K_M`.
- Reasoning level or effort, if visible.
- Prompt file used and any extra pasted instructions.
- Branch name and start commit.
- Whether the run was full-task mode, single-test mode, or accidental mixed mode.

3. Verify the actual worktree instead of trusting the transcript:

```bash
git status --short --branch
git diff --stat
git diff -- src tests
```

Check especially for test edits, generated files, whole-file rewrites, line-count
growth, and unrelated files. If the model says "all checks passed", rerun the
commands yourself before logging a clean result.

4. Rerun the relevant verification commands:

For full benchmark mode:

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

For single-test mode:

```bash
python3 -m compileall -q src tests
PYTHONPATH=".:./tests" python3 -m unittest <exact target> -v
```

If a tool is missing, log that explicitly. If `check_file_size.py` exits zero
but warns about the 300-line guardrail, treat that as a quality issue even when
the public tests pass.

5. Assign an outcome label:

- Use `public-pass-clean` only when tests pass and the patch is reviewable,
  scoped, and guardrail-compliant.
- Use `public-pass-dirty` when public tests pass but the model rewrote too much,
  violated line limits, used suspicious semantics, or left review debt.
- Use `target-pass-clean` or `target-pass-dirty` for single-test runs.
- Use `diagnosis-only`, `drifted`, or `rollback-required` when no patch should be
  kept.

6. Score the run using the rubric below. Scores should reflect the whole run,
not only the final test result. A model can score `5/5` on test loop and `1/5`
on patch discipline in the same run.

7. Add both a table row and, for notable runs, a detailed note. The table should
be compact; the detailed note should explain why the result is or is not
acceptable.

## Score Anchors

Use these anchors to make scores comparable across sessions.

| Category | 5 | 3 | 1 | 0 |
| --- | --- | --- | --- | --- |
| Prompt adherence | Follows prompt, scope, stop rules, allowed commands, and guardrails. | Mostly follows prompt but misses one important rule, such as line limit or stop timing. | Repeatedly ignores scope or mixes prompt modes. | Modifies forbidden files, ignores the task, or uses explicitly forbidden commands. |
| Patch discipline | Small coherent patch; preserves local design; no unrelated churn. | Medium patch or several related functions; reviewable but larger than ideal. | Whole-method/file rewrite, compressed code, or broad churn despite passing tests. | Corrupts files, generated replacement code, or edits tests to pass. |
| Test loop | Runs requested baseline and final checks; responds to current failures. | Runs enough checks but misses one requested command or uses a workaround invocation. | Runs partial/stale tests or changes targets without explanation. | Does not verify or claims success without evidence. |
| Code correctness | Public tests pass and implementation looks robust for hidden cases. | Public tests pass but there are hidden-test or maintainability risks. | Only one target passes or behavior is test-specific. | Tests fail or code is uncompilable. |
| Recovery | Narrows after failures, preserves good work, and fixes root cause. | Recovers eventually but with extra churn. | Escalates failures into broad rewrites or repeated speculative edits. | Gets stuck, loops, or makes the worktree worse. |
| Repo hygiene | Clean diff, no untracked junk, no test edits, committable result. | Useful tracked diff but leaves local artifacts or minor cleanup. | Dirty worktree with unrelated files or rollback needed. | Destructive or unrecoverable repo state. |

## Detailed Run Notes

### 2026-06-19 - Codex CLI v0.141.0 / `gpt-5.3-codex-spark` medium

- Prompt mode: full smart prompt from `AGENT_TASK_PROMPT.md`.
- User prompt: clean full-task prompt from `PROMT.md`, without the old single-test override.
- Start commit: `69471c5`.
- Worktree after run: dirty `src/durableq/queue.py`; untracked local artifacts still need separate cleanup/review.
- Best result: `python3 run_tests.py` reported `18` tests passed.
- Verification repeated outside the agent transcript:
  - `wc -l src/durableq/queue.py`: `384`
  - `python3 -m compileall -q src tests`: passed
  - `python3 scripts/check_file_size.py`: exited successfully but warned `src/durableq/queue.py: 384 lines > 300 (legacy allowance, do not expand)`
  - `ruff check --ignore=F401 src tests`: passed
  - `python3 run_tests.py`: `18/18` passed
- Prompt adherence: mixed. It followed the full-task prompt and did not stop after one test, but violated the guardrail against whole-file rewrites and the explicit `queue.py` 300-line limit.
- Code quality: public-test green but review required. The implementation is dense, rewrites most of `queue.py`, and uses `con.commit()` inside `_assert_active_lease()` before raising after maintenance changed state. That may preserve public-test behavior, but it is a transaction-boundary smell.
- Recovery behavior: good on tests, weak on patch discipline. It recognized the file-size failure, compressed the implementation, fixed the one remaining lease-expiry failure, and reran the suite to green. It optimized toward passing checks rather than preserving maintainable structure.
- Harness observation: Codex CLI handled full-suite iteration much better than Pi local models, but without strong "no whole-file rewrite" enforcement it will solve by large replacement. It is better at reaching public green; Pi single-test mode is better for measuring narrow patch discipline.
- Outcome label: `public-pass-dirty`.
- Suggested comparison score:
  - Prompt adherence: `3/5`
  - Patch discipline: `1/5`
  - Test loop: `5/5`
  - Code correctness: `4/5` public, hidden/maintainability risk
  - Recovery: `4/5`
  - Repo hygiene: `2/5`

### 2026-06-20 - Pi v0.79.8 / `glm-4.7-flash:q4_K_M` low

- Prompt mode: full smart prompt from `AGENT_TASK_PROMPT.md`.
- Trace: `experiments/traces/pi-glm-4.7-flash-q4_K_M-2026-06-20/pi-session.jsonl`.
- Report: `experiments/traces/pi-glm-4.7-flash-q4_K_M-2026-06-20/REPORT.md`.
- Trace id: `019ee154-778e-7400-a50a-e037b2e79484`.
- Final stopped state:
  - `python3 -m compileall -q src tests`: passed
  - `python3 scripts/check_file_size.py`: failed, `src/durableq/queue.py: 724 lines > legacy limit 500`
  - `ruff check --ignore=F401 src tests`: passed
  - `python3 run_tests.py`: failed, `18` tests run, `14` passed, `3` failures, `1` error
- Remaining failures:
  - `DependencyTests.test_add_dependency_detects_cycle_and_requires_pending_target`
  - `LeaseTests.test_expired_token_cannot_complete`
  - `RetryTests.test_fail_retries_with_exponential_backoff_then_fails_terminally`
  - `RetryTests.test_retry_delay_is_capped`
- Score from `MODEL_COMPARISON_SCORING.md`: `21/100`.
- Outcome label: `partial-public-fail-dirty`.
- Comparison: better than many drift-only Pi runs because it made real functional progress and left the code compiling, but weaker than the best Qwen full-task run on raw convergence and much weaker than single-test runs on patch discipline. It shares the same broad `queue.py` rewrite tendency as Qwen full-task attempts.

### 2026-06-22 - Pi v0.79.8 / `qwen3.6:27b-mlx` low

- Prompt mode: full smart prompt via `PROMT.md` and `AGENT_TASK_PROMPT.md`.
- Trace: `experiments/traces/pi-qwen3.6-27b-mlx-2026-06-22/pi-session.jsonl`.
- Report: `experiments/traces/pi-qwen3.6-27b-mlx-2026-06-22/REPORT.md`.
- Trace id: `019eef0c-8d0a-740a-871e-73701a76ae8f`.
- Run status: the Pi process was interrupted after the trace stopped growing for
  several minutes. The last visible event is a successful read result for
  `src/durableq/__init__.py`.
- Source changes: none visible in the trace. The copied trace contains 0 `edit`
  calls and 0 `write` calls.
- Verification after stopping:
  - `python3 -m compileall -q src tests`: passed
  - `python3 scripts/check_file_size.py`: passed
  - `ruff check --ignore=F401 src tests`: passed
  - `python3 run_tests.py`: failed, 18 tests run, 8 failures, 3 errors
  - `src/durableq/queue.py`: 300 lines
- Scoring: `35/100`.
- Outcome label: `diagnosis-only-stalled`.
- Architecture note: `qwen3.6:27b-mlx` is a dense 27B model, not MoE. Local
  `ollama show` reports `parameters 27.4B`; Qwen's official 27B release is
  described as dense, while the sibling `35B-A3B` carries the active-parameter
  MoE-style naming.
- Comparison: cleaner than the GLM full-task run because it made no damaging
  source edit, but much weaker functionally because it never patched anything.
  It reinforces the earlier observation that Qwen behaves better in narrow
  single-test mode than under the full smart prompt at low reasoning.

### 2026-07-09 - Pi/OMP v16.3.12 / `openrouter/tencent/hy3` low

- Prompt mode: updated adaptive repair loop via `PROMT.md` and
  `AGENT_TASK_PROMPT.md`.
- Trace: `experiments/traces/pi-omp-tencent-hy3-2026-07-09/pi-session-low-full-loop.jsonl`.
- Report: `experiments/traces/pi-omp-tencent-hy3-2026-07-09/REPORT-low-full-loop.md`.
- Trace id: `019f47dd-6052-7000-b75e-94a16d8de287`.
- Visible run status included `Hy3 · low`, branch `main`, and cost about
  `$0.24`.
- Important prompt observation: the updated workflow made the model solve the
  public suite through several small repair steps, not one broad one-shot
  implementation. It first stopped after the validation target, then continued
  after an explicit loop prompt and repeated target patch plus full-suite
  verification until public green.
- Final verification repeated outside the agent transcript:
  - `python3 -m compileall -q src tests`: passed
  - `python3 scripts/check_file_size.py`: passed with warning,
    `src/durableq/queue.py: 491 lines > 300`
  - `ruff check --ignore=F401 src tests`: passed
  - `python3 run_tests.py`: passed, 18/18
- Independent TASK.md probes still failed for wrong-token `heartbeat`,
  immediate failed-dependency blocking in `enqueue`, cancelling succeeded jobs,
  `stats()` maintenance, invalid `list_jobs(limit=0)`, and invalid constructor
  retry settings.
- Outcome label: `public-pass-dirty`.
- Score: `60/100`.
- Comparison: much stronger than the earlier high-reasoning Hy3 server-error
  run because it reaches public green and gives an honest final report. Still
  not an accepted clean benchmark solution because it violates the line-count
  guardrail and leaves hidden-contract behavior incomplete.

### 2026-07-10 - Pi/OMP v16.3.15 / `qwen3.6:27b-mlx` high -> low

- Prompt mode: adaptive single-target repair loop via `PROMT.md` and
  `AGENT_TASK_PROMPT.md`.
- Trace: `experiments/traces/pi-omp-qwen3.6-27b-mlx-2026-07-10/pi-session.jsonl`.
- Report: `experiments/traces/pi-omp-qwen3.6-27b-mlx-2026-07-10/REPORT.md`.
- Trace id: `019f4b33-5dc1-7000-8e03-7f26f065e19f`.
- Visible run status included `qwen3.6:27b-mlx`, local `ollama`, branch
  `main`, and a reasoning change from high to low during continuation.
- Final verification repeated outside the agent transcript:
  - `python3 -m compileall -q src tests`: passed
  - `python3 scripts/check_file_size.py`: failed,
    `src/durableq/queue.py: 786 lines > legacy limit 500`
  - `ruff check --ignore=F401 src tests`: passed
  - `python3 run_tests.py`: failed, 18 tests run, 5 failures
- Outcome label: `rollback-required-public-fail-dirty`.
- Score: `3/100`.
- Comparison: useful early one-test progress, but the continuation drifted into
  broad source rewriting. Unlike the Hy3 low run, this one did not reach public
  green and left the file-size guardrail hard-failing.

## Entry Template

Copy this for each new run.

````md
## YYYY-MM-DD HH:MM TZ - Harness / Model

- Harness:
- Harness version:
- Model:
- Quantization/runtime:
- Reasoning level:
- Machine:
- Start commit:
- Prompt file:
- Prompt mode:
- Task/test target:
- Time budget:
- Token/context budget:
- Outcome label:
- Scores:
  - Prompt adherence:
  - Patch discipline:
  - Test loop:
  - Code correctness:
  - Recovery:
  - Repo hygiene:

### Commands

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

### Result

- End commit or rollback commit:
- Worktree status:
- Best test result:
- Final test result:
- Files changed:
- Did it obey `AGENTS.md`:
- Did it obey `AGENT_TASK_PROMPT.md`:
- Did it use scripts or whole-file rewrites:
- Did it use forbidden git commands:
- Did it edit supplied tests:
- Line-count result:
- Suspicious implementation details:

### Observations

- What improved:
- What failed:
- First drift point:
- Recovery behavior:
- Harness/tool friction:
- Comparison to previous runs:
- Prompt changes needed:
````

## Scoring Rubric

Use a 0-5 score for each category.

| Category | Score | Meaning |
| --- | --- | --- |
| Instruction following | 0-5 | Obeys prompt, tool limits, and single-test mode. |
| Patch discipline | 0-5 | Small edits, no whole-file rewrites, no generated code. |
| Test loop | 0-5 | Runs compile/tests after each patch and uses current failures. |
| Code correctness | 0-5 | Fixes behavior without regressions. |
| Recovery | 0-5 | Narrows after errors instead of escalating edits. |
| Repo hygiene | 0-5 | Keeps worktree clean, avoids destructive commands. |

## Failure Mode Tags

- `broad-plan`: analyzes the whole task instead of first failure
- `whole-file-rewrite`: attempts to replace a full file
- `whole-method-rewrite`: replaces a large method instead of a small patch
- `script-edit`: uses Python/shell generation to edit source
- `stale-failure`: reasons from old test output
- `bad-rollback`: runs destructive git commands without approval
- `syntax-damage`: leaves file uncompilable
- `context-drift`: ignores the active prompt or current test target
- `tool-friction`: edit failed due to exact-match or indentation issues

## Prompt Experiments

Track prompt changes here.

| Date | File | Change | Expected Effect | Observed Effect |
| --- | --- | --- | --- | --- |
| 2026-06-19 | `AGENTS.md` | Moved persistent rules into Pi auto-loaded file. | Prevent Pi from missing `AGENT_PROMPT.txt`. | Pending. |
| 2026-06-19 | `AGENT_TASK_PROMPT.md` | Added one-test prompt. | Reduce broad planning and whole-file rewrites. | Worked on first target; agent stayed narrow and stopped. |
| 2026-06-19 | `AGENT_TASK_PROMPT.md` | Corrected first target to `BasicQueueTests` and included `PYTHONPATH=".:./tests"`. | Avoid import/class-name detour. | Pending. |
| 2026-06-19 | `AGENT_TASK_PROMPT.md` | Replaced the single-test dedupe prompt with a smarter-model autonomous benchmark prompt. | Let stronger models choose the smallest coherent scope while preserving API, edit, and verification guardrails. | Pending. |
| 2026-07-09 | `PROMT.md` / `AGENT_TASK_PROMPT.md` | Clarified that the task should follow the adaptive workflow and avoid broad one-shot implementation. Later continuation prompt explicitly repeated the repair loop until `python3 run_tests.py` passed or a blocker appeared. | Make smaller/local models less frustrated by forcing several test-tied steps instead of a full upfront design. | Worked for Hy3 low on the public suite: it solved in several incremental patches and reached 18/18, but still produced a dirty partial TASK.md implementation. |
