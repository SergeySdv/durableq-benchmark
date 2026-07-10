# Pi OMP Qwen3.6 27B MLX Run

- Agent harness: Pi / OMP `v16.3.15`
- Model: `ollama/qwen3.6:27b-mlx`
- Reasoning level: started high, later changed to low
- Repository: `/Users/sergei/PycharmProjects/durableq-benchmark`
- Branch shown in trace: `main`
- Prompt file: `PROMT.md`, delegating to `AGENT_TASK_PROMPT.md`
- Prompt mode: adaptive single-target repair loop
- Trace id: `019f4b33-5dc1-7000-8e03-7f26f065e19f`
- Trace source:
  `/Users/sergei/.omp/agent/sessions/-PycharmProjects-durableq-benchmark/2026-07-10T08-44-45-377Z_019f4b33-5dc1-7000-8e03-7f26f065e19f.jsonl`
- Trace snapshot: `pi-session.jsonl`
- Visible OMP status: started as `π > ⬢ qwen3.6:27b-mlx · ◕ high > 📁 ~/PycharmProjects/durableq-benchmark > ⑂ main *1 ?5 > ◫ 20.2%/262K`; later continuation showed low reasoning.

## Status

The run initially fixed one targeted public test, then continued into broader
patching and scripted file rewriting. The stopped worktree requires rollback.

Independent verification after stopping:

- `python3 -m compileall -q src tests`: passed
- `python3 scripts/check_file_size.py`: failed,
  `src/durableq/queue.py: 786 lines > legacy limit 500`
- `ruff check --ignore=F401 src tests`: passed
- `python3 run_tests.py`: failed, 18 tests run, 5 failures

Outcome label: `rollback-required-public-fail-dirty`

Final score: `3/100`

Detailed scored report: `REPORT.md`.
