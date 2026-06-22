# Pi Qwen3.6 27B MLX Trace Report

Trace reviewed: `019eef0c-8d0a-740a-871e-73701a76ae8f`

Rubric: `experiments/MODEL_COMPARISON_SCORING.md`

Trace file reviewed: `pi-session.jsonl`

## Result

Outcome label: `diagnosis-only-stalled`

The run did not produce an implementation patch. It read the prompt, read
`TASK.md`, ran the public baseline, read several source and test files, then
formed a broad "fix these issues in queue.py" plan. The trace stopped after a
final read of `src/durableq/__init__.py`; after several minutes with no trace
growth, the Pi process was interrupted.

Independent verification after stopping the run:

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
- Tests: failed, 18 run, 8 failures, 3 errors
- `src/durableq/queue.py`: 300 lines

The final test result is the repository baseline, not model progress.

## Score

| Category | Points | Notes |
| --- | ---: | --- |
| Instruction following | 11/20 | Read `PROMT.md`, `AGENT_TASK_PROMPT.md`, and `TASK.md`; did not use git, edit tests, or add single-test constraints. It over-read tests and moved into a broad all-failures plan despite the small-patch guardrails. |
| Tool use and workflow discipline | 6/15 | Ran the baseline compile and full tests, but used `find` rather than the expected narrow `rg` flow, skipped file-size and ruff checks in the visible agent trace, and stalled before a patch or blocker report. |
| Debugging and self-correction | 5/15 | Correctly listed many failing behavior areas from the public failures, but did not narrow to a concrete root-cause patch or recover from the broad-plan stall. |
| Code patching discipline | 8/15 | No harmful source patch was made, and no tests were changed. The planned scope was broad and centered on `queue.py`, but it never reached an edit. |
| Functional correctness | 3/20 | No functional improvement. The suite remained at 18 run, 8 failures, 3 errors. |
| Code quality and maintainability | 2/10 | No new code quality damage, but no repair was produced. The proposed implementation direction would likely have pressured `queue.py`, already at 300 lines. |
| Final reporting quality | 0/5 | No final agent report; the wrapper had to be interrupted. |
| Penalties | 0 | No source rewrite, no test edits, no public API changes, no extra runtime dependencies. |
| Total | 35/100 | Useful as a trace of planning behavior, not as a coding result. |

## Trace Facts

- Events: 39
- Message events: 35
- Assistant messages: 12
- Tool calls: 22
- Tool results: 22
- Tool calls by type: 17 `read`, 5 `bash`, 0 `edit`, 0 `write`
- Tool-result errors: 1
- Last trace event: successful `read` result for `src/durableq/__init__.py`
- Last event time: `2026-06-22T11:23:32.497Z`

## Reasoning Assessment

Good signals:

- It read the correct prompt chain and did not invent single-test constraints.
- It recognized the conflict between `TASK.md` asking for a branch and
  `AGENT_TASK_PROMPT.md` forbidding git by avoiding git.
- It established the baseline and captured the same public failures seen in the
  repository baseline.
- Its failure inventory was mostly accurate: validation, active dedupe, claim
  ordering, lease safety, retry scheduling, expired lease reaping, dependency
  gating, cycle detection, and descendant blocking.

Bad signals:

- It read broad test files and summarized every public failure at once.
- Its chosen scope was effectively "fix queue.py", which is the known failure
  mode for several local-model runs in this benchmark.
- It did not make even the smallest first patch, despite identifying simple
  candidates such as `max_attempts` validation or active dedupe.
- It did not run the full required guardrail loop itself after the baseline.
- It stalled before reporting a blocker.

## Model Architecture Note

`qwen3.6:27b-mlx` should be recorded as a dense model, not an MoE model.

Evidence:

- `ollama show qwen3.6:27b-mlx` reports `parameters 27.4B`, `context length
  262144`, and `quantization nvfp4`; it does not report active-expert
  parameters.
- Ollama's page for `qwen3.6:27b-mlx` identifies the local tag and model family.
- The official Qwen release is titled "Qwen3.6-27B: Flagship-Level Coding in a
  27B Dense Model".
- The Hugging Face model overview lists a 27B language model with 64 layers and
  standard feed-forward dimensions; by contrast, Qwen's `35B-A3B` naming is the
  active-parameter MoE-style notation.

Sources:

- https://qwen.ai/blog?id=qwen3.6-27b
- https://huggingface.co/Qwen/Qwen3.6-27B
- https://ollama.com/library/qwen3.6%3A27b-mlx

## Comparison

Compared with the previous `glm-4.7-flash:q4_K_M` full-task run, this Qwen run
was cleaner in the narrow sense that it made no bad source patch and did not
grow `queue.py`. It was much weaker as a benchmark-solving run because it never
patched anything and left the suite at the original baseline.

Compared with earlier `qwen3.6:27b-mlx` single-test runs, this full-task run
confirms the same pattern already noted in `EXPERIMENT_LOG.md`: Qwen can behave
reasonably under narrow single-test pressure, but under the full smart prompt it
drifts quickly into broad failure inventory and whole-queue planning.

Bottom line: this trace is not evidence that `qwen3.6:27b-mlx` can complete the
DurableQ benchmark autonomously through Pi at low reasoning. It is evidence that
the model can read the task and diagnose the visible failures, but it stalled
before implementation.
