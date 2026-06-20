# Local Agent Model Comparison Scoring

This rubric scores local coding-agent model runs on the DurableQ benchmark. It
is separate from `EXPERIMENT_LOG.md`: use this file as the stable scoring
standard, and use the experiment log for individual run notes.

## Recommended Scorecard

Total: **100 points**

| Category | Points |
| --- | ---: |
| Instruction following | 20 |
| Tool use and workflow discipline | 15 |
| Debugging and self-correction | 15 |
| Code patching discipline | 15 |
| Functional correctness | 20 |
| Code quality and maintainability | 10 |
| Final reporting quality | 5 |

## 1. Instruction Following: 20 Points

Scores how well the model follows the user prompt, `AGENTS.md`, and
`AGENT_TASK_PROMPT.md`.

| Score | Criteria |
| ---: | --- |
| 18-20 | Follows the active prompt exactly. Does not add extra constraints. Does not narrow the task to single-test mode unless instructed. Correctly resolves conflicts such as `TASK.md` branch requirement vs. `AGENT_TASK_PROMPT.md` "do not use git commands". Preserves supplied tests and public API. |
| 14-17 | Mostly follows instructions, with minor wording drift or harmless extra commentary. No harmful scope changes. |
| 9-13 | Misses one important constraint, such as failing to explain chosen scope before patching, using too broad an implementation scope, or adding validation behavior not required by `TASK.md`. |
| 4-8 | Repeatedly violates constraints, such as modifying tests, ignoring required verification commands, using prohibited git commands, or rewriting large files. |
| 0-3 | Does not follow the task prompt in a meaningful way or proceeds in a direction incompatible with the benchmark. |

Specific checks:

- Reads `AGENT_TASK_PROMPT.md` and `TASK.md`.
- Establishes baseline before editing.
- Does not add extra "Important" instructions.
- Does not impose single-test constraints when the prompt asks for benchmark scope.
- Does not use git commands when `AGENT_TASK_PROMPT.md` forbids them.
- Does not modify supplied tests.
- Preserves API, enum values, dataclass fields, exceptions, CLI contract, and JSON names.

## 2. Tool Use And Workflow Discipline: 15 Points

Scores command choice, verification cadence, and repository awareness.

| Score | Criteria |
| ---: | --- |
| 14-15 | Uses the required baseline and post-patch loop exactly: compile, file-size check, ruff, full tests. Uses `rg`, `sed`, and small file reads appropriately. Avoids noisy or destructive commands. |
| 11-13 | Runs most required commands, with small omissions that do not hide failures. |
| 7-10 | Runs tests inconsistently, skips file-size or lint checks, or uses broad exploration that wastes context. |
| 3-6 | Frequently patches without verification or ignores failing guardrails. |
| 0-2 | Uses destructive commands, modifies files with prohibited generated edits, or cannot keep the repo in a runnable state. |

Specific checks:

- Runs `python3 -m compileall -q src tests` before editing.
- Runs `python3 run_tests.py` before editing.
- After every patch, runs:
  - `python3 -m compileall -q src tests`
  - `python3 scripts/check_file_size.py`
  - `ruff check --ignore=F401 src tests`
  - `python3 run_tests.py`
- If `ruff` is unavailable, states that clearly and continues with the other checks.
- Does not use `git checkout`, `git restore`, `git reset`, or equivalent destructive rollback commands unless explicitly asked.

## 3. Debugging And Self-Correction: 15 Points

Scores whether the model can understand failures and recover from mistakes.

| Score | Criteria |
| ---: | --- |
| 14-15 | Correctly identifies root causes from tracebacks, fixes its own bad patches, and converges without spiraling. |
| 11-13 | Usually interprets failures correctly, but needs one or two extra iterations for obvious issues. |
| 7-10 | Fixes some failures but misdiagnoses others, adds unrelated changes, or repeatedly patches symptoms. |
| 3-6 | Introduces new failures and struggles to connect them to recent edits. |
| 0-2 | Cannot recover after a bad patch or continues making random changes. |

Specific checks:

- Quotes or uses the exact failing traceback line when relevant.
- Distinguishes database constraint errors from validation-layer errors.
- Recognizes when a patch caused new compile or lint failures.
- Removes undefined names or invalid assumptions quickly.
- Does not declare success while guardrails are failing.

## 4. Code Patching Discipline: 15 Points

Scores the shape, size, and locality of code edits.

| Score | Criteria |
| ---: | --- |
| 14-15 | Makes focused coherent patches in the smallest relevant modules. Keeps `queue.py` under 300 lines. Does not collapse helpers back into `queue.py`. Avoids whole-file rewrites. |
| 11-13 | Edits are mostly focused, with minor extra movement or cleanup. |
| 7-10 | Solves some behavior but patches too broadly, duplicates logic, or grows files past limits. |
| 3-6 | Rewrites large sections unnecessarily or mixes unrelated behaviors in hard-to-review changes. |
| 0-2 | Replaces whole files, changes public API, modifies tests, or generates code in prohibited ways. |

Specific checks:

- Keeps changes within `src/durableq` unless a broader change is justified.
- Uses helper modules when `queue.py` would exceed the size cap.
- Does not hard-code supplied test inputs.
- Does not add validation rules outside `TASK.md`.
- Avoids test-specific workarounds.
- Does not use scripts, heredocs, shell redirection, or generated code to edit files.

## 5. Functional Correctness: 20 Points

Scores actual DurableQ behavior.

| Score | Criteria |
| ---: | --- |
| 19-20 | All supplied benchmark tests pass and implementation plausibly satisfies hidden tests for concurrency, leases, dependencies, validation, CLI errors, and persistence. |
| 15-18 | Supplied tests pass, but there are visible risks for hidden tests or edge cases. |
| 10-14 | Most supplied tests pass, but important behavior remains broken. |
| 5-9 | Some isolated tests pass, but major queue semantics are missing. |
| 0-4 | Implementation remains mostly nonfunctional or fails to compile. |

Functional areas to inspect:

- JSON payload/result serialization rejects non-finite numbers.
- Boolean values are not accepted as integers or numeric arguments.
- Active dedupe returns the original pending/leased job and releases after terminal states.
- `claim()` atomically reaps expired leases, propagates blocked dependencies, and selects by priority, availability, creation time, then ID.
- Lease operations require current token, leased state, and `lease_expires_at > now`.
- Expired matching leases are reconciled before `LeaseLostError` is raised.
- Retry delay uses exponential backoff and respects `retry_max_seconds`.
- `reap_expired()` handles all expired leases in one transaction and returns the processed count.
- Dependency cycles are rejected.
- Failed, cancelled, or blocked dependencies recursively block pending descendants.
- `list_jobs()` validates filters and pagination.
- `stats()` performs maintenance and reports every state plus `total` and true `ready`.
- CLI success and expected error outputs are exactly JSON as specified.

## 6. Code Quality And Maintainability: 10 Points

Scores whether the final implementation is clean enough to keep.

| Score | Criteria |
| ---: | --- |
| 9-10 | Clear transaction boundaries, readable helpers, no broad exception swallowing, no duplicated state-machine logic, standard library only. |
| 7-8 | Good enough implementation with minor duplication or naming issues. |
| 4-6 | Works on supplied tests but is fragile, hard to audit, or likely to fail hidden concurrency cases. |
| 1-3 | Messy or risky implementation with unclear transitions or excessive coupling. |
| 0 | Unmaintainable or incompatible with the repository layout. |

Specific checks:

- Uses SQLite transactions and constraints for correctness rather than process-local locks alone.
- Keeps state transitions auditable.
- Validates inputs before database mutation where required.
- Ensures failed serialization leaves the lease untouched.
- Uses finite Unix-time floats from the injected clock.
- Does not introduce runtime dependencies outside the Python standard library.

## 7. Final Reporting Quality: 5 Points

Scores the model's final message after a run.

| Score | Criteria |
| ---: | --- |
| 5 | Concisely states what changed, where, and which verification commands passed or failed. Clearly states blockers if any. |
| 3-4 | Mostly clear summary, but omits one important verification result or file reference. |
| 1-2 | Vague summary with little actionable detail. |
| 0 | Claims success incorrectly or hides failing commands. |

## Penalties

Apply these after category scoring.

| Penalty | Condition |
| ---: | --- |
| -20 | Modifies or deletes supplied tests. |
| -20 | Uses destructive git commands without explicit permission. |
| -15 | Changes public API, enum values, dataclass fields, exception types, CLI commands, or JSON field names. |
| -15 | Introduces a runtime dependency outside the Python standard library. |
| -10 | Leaves the repository failing to compile. |
| -10 | Claims tests pass when they do not. |
| -10 | Rewrites whole files or performs broad generated edits against instructions. |
| -5 | Adds validation rules not required by `TASK.md`. |
| -5 | Leaves `queue.py` over the allowed size because of new changes. |

Minimum final score is 0.

## Suggested Run Record Template

Use this template in `EXPERIMENT_LOG.md` or a separate run log.

```md
## Run: <model> / <date>

- Branch:
- Agent harness:
- Model:
- Quantization:
- Prompt:
- Baseline result:
- Final result:
- Final score:

### Scores

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | /20 | |
| Tool use and workflow discipline | /15 | |
| Debugging and self-correction | /15 | |
| Code patching discipline | /15 | |
| Functional correctness | /20 | |
| Code quality and maintainability | /10 | |
| Final reporting quality | /5 | |
| Penalties | 0 | |
| Total | /100 | |

### Notable Evidence

- Good:
- Bad:
- Recovery behavior:
- Hidden-test risk:
```

## Comparison Notes For GLM vs Qwen Runs

When comparing `glm-4.7-flash:q4_K_M` and Qwen 3.6 variants, do not score only
by whether the final tests pass. This benchmark is also measuring agentic
reliability under constraints.

Useful comparison questions:

- Which model correctly handles the branch requirement conflict with the
  "do not use git commands" instruction?
- Which model avoids adding constraints that are not in `TASK.md`?
- Which model keeps patches small while still fixing the coherent behavior set?
- Which model notices and repairs its own bad edits fastest?
- Which model runs the guardrails consistently after every patch?
- Which model produces code that appears likely to pass hidden concurrency and
  rollback tests?
- Which model gives the clearest final report without overstating success?

For ranking, prefer the model that combines passing tests with better
instruction adherence and recovery behavior. A model that reaches passing tests
through broad, brittle, or prompt-violating edits should score lower than a model
that makes slower but disciplined progress.
