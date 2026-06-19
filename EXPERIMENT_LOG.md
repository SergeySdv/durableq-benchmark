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

### Commands

```bash
python3 -m compileall -q src tests
python3 -m unittest <target> -v
```

### Result

- End commit or rollback commit:
- Worktree status:
- Best test result:
- Final test result:
- Files changed:
- Did it obey `AGENTS.md`:
- Did it use scripts or whole-file rewrites:
- Did it use forbidden git commands:

### Observations

- What improved:
- What failed:
- First drift point:
- Recovery behavior:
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
