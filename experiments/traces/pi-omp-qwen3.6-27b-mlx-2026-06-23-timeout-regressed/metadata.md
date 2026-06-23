# Pi OMP Qwen 3.6 27B MLX Run

- Agent harness: Pi / OMP `v16.1.15`
- Model: `ollama/qwen3.6:27b-mlx`
- Reasoning setting: high
- Repository: `/Users/sergei/PycharmProjects/durableq-benchmark`
- Prompt mode: full smart prompt from `AGENT_TASK_PROMPT.md`
- Monitor window: `2026-06-23 10:02:52 MSK` to `2026-06-23 11:03:27 MSK`
- Agent process observed: `/opt/homebrew/bin/omp --model ollama/qwen3.6:27b-mlx`
- Stop reason: process exceeded the one-hour limit without completing the task.
- Trace source:
  `/Users/sergei/.omp/agent/sessions/-PycharmProjects-durableq-benchmark/2026-06-23T07-02-52-824Z_019ef349-fc97-7000-af4b-33a2ae450741.jsonl`
- Trace id: `019ef349-fc97-7000-af4b-33a2ae450741`
- Trace snapshot destination: `pi-session.jsonl`
- Trace snapshot: raw JSONL, 95 lines, about 414 KB.

## Status

Stopped by monitor after the one-hour process limit. The run left
`src/durableq/queue.py` dirty, expanded to 358 lines, and regressed the public
suite from the baseline `8 failures / 3 errors` to `17 errors`.

Verification after stopping:

- `python3 -m compileall -q src tests`: passed
- `python3 scripts/check_file_size.py`: printed `src/durableq/queue.py: 358 lines > 300`
- `ruff check --ignore=F401 src tests`: passed
- `python3 run_tests.py`: failed, 18 tests run, 17 errors
- `src/durableq/queue.py`: 358 lines

Detailed scored report: `REPORT.md`.
