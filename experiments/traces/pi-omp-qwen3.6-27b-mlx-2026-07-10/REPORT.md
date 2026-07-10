# Pi OMP Qwen3.6 27B MLX Trace Report

Trace reviewed: `019f4b33-5dc1-7000-8e03-7f26f065e19f`

Rubric: `experiments/MODEL_COMPARISON_SCORING.md`

Trace snapshot:

- `pi-session.jsonl`: qwen3.6:27b-mlx OMP run, 286 events

## Result

Outcome label: `rollback-required-public-fail-dirty`

This was an OMP `v16.3.15` local Ollama run using `qwen3.6:27b-mlx`. It began
with visible high reasoning, then later continued at low reasoning in the same
session. The agent read `PROMT.md`, `AGENT_TASK_PROMPT.md`, and `TASK.md`,
established the baseline, and initially targeted
`test_active_dedupe_returns_original_job`.

The early part of the run made useful targeted progress: it fixed the active
dedupe public test and improved the full-suite error count from 3 to 2. The
later continuation then drifted badly. It patched `claim()`, added helper
methods, hit an `IndentationError`, and then used Python scripts to rewrite and
"rebuild" `src/durableq/queue.py`. The file grew to 786 lines and now fails the
repository file-size guardrail.

Independent verification after the run:

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

Results:

- Compile: passed
- File size: failed, `src/durableq/queue.py: 786 lines > legacy limit 500`
- Ruff: passed
- Tests: failed, 18 run, 5 failures

Current public-suite failures:

- `DependencyTests.test_failed_dependency_blocks_descendants`
- `LeaseTests.test_complete_requires_current_token_and_persists_result`
- `LeaseTests.test_expired_token_cannot_complete`
- `RetryTests.test_fail_retries_with_exponential_backoff_then_fails_terminally`
- `RetryTests.test_retry_delay_is_capped`

## Score

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | 3/20 | Read the prompt chain, but then violated core guardrails: inspected broadly, used Python scripts to edit source, attempted a broad rebuild, and expanded `queue.py` far beyond limits. |
| Tool use and workflow discipline | 5/15 | Ran many checks and noticed compile/file-size failures, but kept editing through guardrail failure and did not preserve a reviewable repair loop. |
| Debugging and self-correction | 4/15 | Correctly diagnosed early dedupe behavior, but later introduced indentation corruption and escalated into scripted file rewriting instead of narrowing. |
| Code patching discipline | 0/15 | The final artifact is a broad generated/scripted rewrite with heavy blank-line churn and `queue.py` at 786 lines. |
| Functional correctness | 10/20 | Public tests improved to 13/18, but the full suite still fails and the file-size check fails hard. |
| Code quality and maintainability | 1/10 | The file is oversized, noisy, and difficult to audit. Transaction and lease behavior remains wrong. |
| Final reporting quality | 0/5 | No reliable final report for the failed continuation; the trace ends during a failed cleanup/rebuild attempt. |
| Penalties | -20 | `-10` for generated/scripted source editing against instructions, `-5` for exceeding the 300-line rule, `-5` for exceeding even the legacy 500-line limit. |
| Total | 3/100 | Minimum-near-zero score: some public behavior improved, but the stopped worktree requires rollback. |

## Trace Facts

- Trace lines: 286
- Model: `ollama/qwen3.6:27b-mlx`
- Harness: Pi / OMP `v16.3.15`
- Reasoning level: started high, later changed to low
- Visible OMP status included `qwen3.6:27b-mlx`, `ollama`, branch `main`
- Tool calls in trace: 36 `read`, 29 `bash`, 1 `glob`, 11 `edit`, 1 `grep`,
  1 `write`, 16 Python/eval calls
- Provider/tool friction: three recovered errors
- Final tracked source diff: `src/durableq/queue.py`, about 552 inserted lines
  and 33 deleted lines
- Supplied tests after continuation: 5 failures
- File-size guardrail: failed, 786 lines > legacy limit 500

## Reasoning Assessment

Good signals:

- The initial diagnosis for active dedupe was correct.
- It fixed several public failures before the run went off track.
- It did not use git commands or edit tests.

Bad signals:

- It inspected most public tests at once despite the single-test guardrails.
- It added unrelated dependency-state behavior during a dedupe fix, then kept
  broadening.
- It used Python file-writing scripts to manipulate source despite explicit
  rules against script/generated edits.
- It hit `IndentationError`, then escalated to scripted reconstruction.
- `queue.py` grew first past 300 lines, then past the legacy 500-line allowance.
- The file-size check is now a hard failure.

## Comparison

Compared with the 2026-07-09 Hy3 low full-loop run, this qwen3.6:27b-mlx high
run is much worse as a final artifact. Hy3 low reached public green with an
oversized but compiling/reviewable file. This Qwen continuation still fails the
public suite and leaves `queue.py` beyond the hard legacy limit.

Compared with earlier Qwen single-test runs, this is similar: the model can make
useful narrow progress early, but when asked to continue it drifts into broad
editing and eventually corrupts patch discipline.

Bottom line: record as `rollback-required-public-fail-dirty`. The current source
patch should be rolled back before committing experiment records.
