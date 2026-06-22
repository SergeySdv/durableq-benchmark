# Pi Qwen3.6 27B MLX Run

- Agent harness: Pi
- Harness version: `0.79.8`
- Provider: Ollama
- Model: `qwen3.6:27b-mlx`
- Reasoning level: `low`
- Local model metadata:
  - `architecture`: `qwen3_5`
  - `parameters`: `27.4B`
  - `context length`: `262144`
  - `embedding length`: `5120`
  - `quantization`: `nvfp4`
- Architecture note: dense, not MoE. The official Qwen release title and
  summary describe `Qwen3.6-27B` as a 27B dense model; the Hugging Face model
  card lists a 27B language model with ordinary FFN dimensions and no
  active-expert notation. The `35B-A3B` sibling is the MoE-style active-3B
  variant.
- Sources:
  - https://qwen.ai/blog?id=qwen3.6-27b
  - https://huggingface.co/Qwen/Qwen3.6-27B
  - https://ollama.com/library/qwen3.6%3A27b-mlx
- Repository: `/Users/sergei/PycharmProjects/durableq-benchmark`
- Prompt file: `PROMT.md`, which delegates to `AGENT_TASK_PROMPT.md`
- Prompt mode: full smart prompt, not single-test mode
- Trace id: `019eef0c-8d0a-740a-871e-73701a76ae8f`
- Trace source:
  `/Users/sergei/.pi/agent/sessions/--Users-sergei-PycharmProjects-durableq-benchmark--/2026-06-22T11-17-17-706Z_019eef0c-8d0a-740a-871e-73701a76ae8f.jsonl`
- Trace snapshot destination: `pi-session.jsonl`
- Run start: `2026-06-22 14:17 MSK`
- Last trace event: `2026-06-22T11:23:32.497Z`

## Status

The Pi wrapper was interrupted after the trace stopped growing for several
minutes. The last visible event is a successful read result for
`src/durableq/__init__.py`; no `edit` or `write` tool calls appear in the trace.

Independent verification after stopping the run:

- `python3 -m compileall -q src tests`: passed
- `python3 scripts/check_file_size.py`: passed
- `ruff check --ignore=F401 src tests`: passed
- `python3 run_tests.py`: failed, 18 tests run, 8 failures, 3 errors
- `wc -l src/durableq/queue.py`: `300`

Outcome label: `diagnosis-only-stalled`

Detailed scored report: `REPORT.md`.
