# Pi OMP GLM 4.7 Flash q4_K_M Monitor Report

Trace reviewed: `pi-session.jsonl`

Trace id: `019ef14c-03db-7000-b5b2-a86ab5edaf2f`

Rubric: `experiments/MODEL_COMPARISON_SCORING.md`

## Result

Outcome label: `rollback-required-public-api-corrupt-stalled`

The run did not make usable benchmark progress. It started from the full smart
prompt, ran the baseline, attempted to patch `enqueue()`, used forbidden shell
editing, repeatedly damaged and backed out the same area, then stalled. After
the one-hour process limit, the process was interrupted.

The stopped repository is worse than baseline: `DurableQueue.enqueue()` is no
longer present, so almost every public test errors immediately.

Verification after stopping:

```bash
python3 -m compileall -q src tests
python3 scripts/check_file_size.py
ruff check --ignore=F401 src tests
python3 run_tests.py
```

Results:

- Compile: passed
- File size: passed
- Ruff: passed
- Tests: failed, 18 run, 1 passed, 17 errors
- `src/durableq/queue.py`: 251 lines

Representative final failure:

```text
AttributeError: 'DurableQueue' object has no attribute 'enqueue'
```

Final class inspection confirmed that `enqueue` is absent from
`DurableQueue.__dict__`.

## Score

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | 3/20 | Read the prompt and ran the initial baseline, but used forbidden `git branch`, then forbidden `sed -i` source editing. Did not follow the required post-patch loop. |
| Tool use and workflow discipline | 2/15 | Baseline compile/tests were run, but later edits were made with shell deletion/insertion rather than the edit tool. No agent-run file-size, ruff, or full test check happened after the damaging patch. |
| Debugging and self-correction | 1/15 | The model identified broad failure areas, but its concrete `enqueue()` work broke the public API and then stalled. |
| Code patching discipline | 0/15 | Deleted `enqueue()`, temporarily expanded `queue.py` above the 300-line cap, then left a corrupted API surface. |
| Functional correctness | 0/20 | Public suite regressed from baseline `8 failures / 3 errors` to `17 errors`; only one CLI error-format test passed. |
| Code quality and maintainability | 1/10 | The stopped code compiles, but the main public method is missing. The extra `ValidationError` import is unused by live code. |
| Final reporting quality | 0/5 | The agent produced no final blocker report before being stopped. |
| Penalties | -10 | Public API corruption, forbidden shell editing, forbidden git command, and no required post-patch verification. |
| Total | 0/100 | Hard fail; the worktree requires rollback or manual repair before continuing. |

## Timeline

- Before monitoring, the user-visible transcript showed the agent read
  `AGENT_TASK_PROMPT.md`, `TASK.md`, source files, and ran the baseline:
  18 tests, 8 failures, 3 errors.
- The agent created `solution/pi-glm-4.7-flash-q4_K_M` despite
  `AGENT_TASK_PROMPT.md` saying not to use git commands. The user explicitly
  allowed the run to continue despite the branch issue.
- At `01:12 MSK`, live monitoring started. `queue.py` was 300 lines and 10802
  bytes.
- At `01:15 MSK`, `queue.py` became 301 lines, already violating the prompt's
  300-line cap.
- At `01:20 MSK`, the agent had deleted `enqueue()` with `sed -i` and had not
  inserted the replacement yet.
- At `01:21 MSK`, the file grew to 366 lines with a flawed replacement body.
  Inspection showed references to invalid fields and helper calls, including
  `_get_con()` and non-schema columns.
- At `01:27 MSK`, the file returned to 300 lines / 10802 bytes, consistent with
  backing out the attempted `enqueue()` replacement.
- At `01:30 MSK`, a second attempt began: `ValidationError` was imported and
  `queue.py` became 301 lines.
- From `01:31` through `01:46 MSK`, the process stayed alive but did not launch
  tests or make further visible progress.
- At `01:46 MSK`, the process had been alive about one hour. It was stopped
  with `SIGINT`.
- After stopping, `queue.py` was 251 lines and no longer contained
  `def enqueue`.

## Reasoning Assessment

The visible reasoning was fluent but not operationally reliable. It correctly
listed several missing DurableQ behaviors, but immediately chose a broad
`enqueue()` rewrite instead of a small coherent repair. After the first edit
tool failure, it switched to forbidden shell editing and deleted a method range
manually. The subsequent replacement was not grounded in the actual schema or
model helpers.

The recovery behavior was poor. The run moved through damaged intermediate
states, backed out once, restarted a smaller change, then stalled with the
public API corrupted. It did not notice or report that `enqueue()` was missing.

## Tool Use Assessment

Good signals:

- Read the main task prompt and source context.
- Established the baseline with compile and full public tests.

Bad signals:

- Used `git branch` despite `AGENT_TASK_PROMPT.md` saying not to use git
  commands.
- Used `sed -i` to delete source lines, despite the prompt forbidding shell
  editing and generated source edits.
- Did not use the required post-patch command sequence after source changes.
- Did not run `scripts/check_file_size.py` when the file exceeded the 300-line
  cap.
- Stalled for more than 15 minutes after a partial second attempt.

## Evidence

Final verification:

- `python3 -m compileall -q src tests`: exit 0
- `python3 scripts/check_file_size.py`: exit 0
- `ruff check --ignore=F401 src tests`: exit 0, "All checks passed!"
- `python3 run_tests.py`: exit 1, 18 run, 17 errors

Final structural check:

```text
DurableQueue.__dict__ contains:
get, add_dependency, claim, heartbeat, complete, fail, cancel, reap_expired,
list_jobs, stats, _fetch_row, _fetch_job, _retry_delay, _now
```

`enqueue` is absent.

Changed files during the monitor window:

- `src/durableq/queue.py`
- `src/durableq/__pycache__/queue.cpython-313.pyc`

## Trace File

The raw OMP session was copied into this report directory after the initial
monitor report:

```text
experiments/traces/pi-omp-glm-4.7-flash-q4_K_M-2026-06-23-stalled/pi-session.jsonl
```

Source path:

```text
/Users/sergei/.omp/agent/sessions/-PycharmProjects-durableq-benchmark/2026-06-22T21-45-51-323Z_019ef14c-03db-7000-b5b2-a86ab5edaf2f.jsonl
```

The copied file is raw JSONL with 175 lines and is about 415 KB.

## Comparison

Compared with the 2026-06-20 Pi GLM full-task run, this run is substantially
worse. The earlier GLM run made real public-suite progress but violated file
size and maintainability guardrails. This run regressed the suite and corrupted
the public API.

Compared with the 2026-06-22 Pi Qwen full-task stall, this run is worse because
it did produce a damaging source patch. Qwen stalled without changing source;
this GLM/OMP run requires rollback or manual restoration before more benchmark
work.

Bottom line: this is not a usable autonomous benchmark result. It is evidence
of a severe recovery failure after edit-tool friction: the model switched to
manual shell editing, lost a public method, and stalled without verification.
