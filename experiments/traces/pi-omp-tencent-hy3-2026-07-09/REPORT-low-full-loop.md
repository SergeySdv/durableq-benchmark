# Pi OMP Tencent Hy3 Low Reasoning Full-Loop Report

Trace reviewed: `019f47dd-6052-7000-b75e-94a16d8de287`

Rubric: `experiments/MODEL_COMPARISON_SCORING.md`

Trace snapshot:

- `pi-session-low-full-loop.jsonl`: final low-reasoning continuation, 207 events

## Result

Outcome label: `public-pass-dirty`

This run is materially different from the earlier high-reasoning Hy3 crash in
the same trace folder. It used `openrouter/tencent/hy3` with OMP thinking level
`low`, after the prompt/workflow was updated to make the task less frustrating
for smaller models: solve through an adaptive repair loop, one failing test at a
time, then continue only after rerunning the suite.

The model did not solve DurableQ in a single broad implementation shot. It
first stopped after a clean single-test validation patch, then continued after
an explicit continuation prompt. In the continuation it followed a multi-step
repair loop: run full suite, choose the first remaining failing test, patch that
behavior in `src/durableq/queue.py`, verify the targeted test, rerun the full
suite, and repeat until the supplied public suite passed.

Independent verification after the final low-reasoning run:

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

Results:

- Compile: passed
- File size: passed with warning, `src/durableq/queue.py: 491 lines > 300`
  under the legacy 500-line allowance
- Ruff: passed
- Tests: passed, 18 run, 18 OK

Additional TASK.md probes run outside the supplied tests failed:

- `heartbeat` accepts a wrong lease token.
- `enqueue` does not immediately block a child whose dependency is already
  failed.
- `cancel` accepts a succeeded job instead of raising `InvalidStateError`.
- `stats` does not reap expired leases before counting.
- `list_jobs(limit=0)` is accepted instead of raising `ValidationError`.
- `DurableQueue(..., retry_base_seconds=0)` is accepted instead of raising
  `ValidationError`.

So the public suite is green, but the implementation is not a complete TASK.md
solution and is likely to fail hidden validation/lease/dependency/statistics
tests.

## Score

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | 15/20 | Read the active prompt chain, avoided git in the final low run, and worked through the updated adaptive loop. It still expanded `queue.py` far beyond the 300-line guardrail. |
| Tool use and workflow discipline | 13/15 | Ran baseline and repeated compile, file-size, ruff, targeted tests, and full suite. It recovered from a direct unittest import-path issue by using `PYTHONPATH=src:tests`. |
| Debugging and self-correction | 12/15 | Correctly mapped each public failure to a focused behavior and recovered from edit/provider errors. Some reasoning was public-test driven rather than full TASK.md driven. |
| Code patching discipline | 6/15 | Patches were sequential and test-tied, not one giant rewrite, but all changes accumulated in `queue.py`, growing it to 491 lines and duplicating logic that helper modules were meant to hold. |
| Functional correctness | 15/20 | All 18 supplied tests pass. Direct TASK.md probes show important hidden-test behavior still missing. |
| Code quality and maintainability | 4/10 | The result is reviewable enough to inspect, but `queue.py` is oversized, still contains stale TODO comments, and has incomplete transaction/validation coverage. |
| Final reporting quality | 5/5 | Final message accurately reported public green, verification commands, branch/git constraint, and known unimplemented TASK.md behaviors. |
| Penalties | -10 | `-5` for leaving `queue.py` over the requested 300-line cap, `-5` for incomplete TASK.md validation/maintenance behavior despite public green. |
| Total | 60/100 | Public green through adaptive loop, but dirty and incomplete against hidden-contract expectations. |

## Trace Facts

- Trace lines: 207
- Model: `openrouter/tencent/hy3`
- Reasoning level: low
- Visible OMP status: `π > ⬢ Hy3 · ◑ low ... ◫ 42.5%/262K ... $0.24`
- Tool calls in trace: 27 `read`, 12 `bash`, 11 `edit`
- Provider/tool friction: many recovered OpenRouter 400 errors; the agent kept
  working after automatic retries.
- Final tracked source diff: `src/durableq/queue.py`, 247 insertions and 56
  deletions relative to `main`.
- Supplied tests: `python3 run_tests.py` passed 18/18.

## Reasoning Assessment

Good signals:

- The prompt update worked: Hy3 low adapted better when asked to repair in
  steps instead of attempting the whole solution at once.
- The run did not use the forbidden git workflow in the final low-reasoning
  pass.
- It kept each patch tied to a current public failure and reran the public
  suite after each target.
- Its final report did not overclaim full TASK.md coverage; it explicitly
  listed unimplemented behaviors.

Bad signals:

- It still optimized to public tests, not the full TASK.md contract.
- It grew `queue.py` to 491 lines even though the repository rules say not to
  expand it beyond 300 lines.
- It left high-risk omissions in `heartbeat`, `cancel`, `stats`,
  constructor/list validation, and immediate dependency blocking.
- It did not use the existing helper-module split to keep state-machine logic
  small and auditable.

## Comparison

Compared with the earlier Hy3 high-reasoning run, this low-reasoning run is much
better functionally: it reaches public green and leaves a compiling worktree.
The important change was not higher reasoning; it was the updated adaptive
workflow that forced smaller steps and repeated verification.

Compared with cleaner single-test runs, this is less disciplined because it
accumulates many changes in `queue.py` and ends above the nominal line limit.
Compared with failed broad full-task runs, it is stronger because the repair loop
kept it anchored to concrete failing tests.

Bottom line: record this as a useful prompt-engineering win for smaller models:
Hy3 low can pass the supplied public suite when guided through several
test-driven steps, but the produced solution should be scored as
`public-pass-dirty`, not a complete benchmark-quality implementation.
