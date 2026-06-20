# DurableQ Agent Experiments

This folder contains benchmark comparison material for local coding-agent runs.

## Files

- `EXPERIMENT_LOG.md`: narrative notes and scored results for individual runs.
- `MODEL_COMPARISON_SCORING.md`: stable rubric for comparing models.
- `traces/`: raw or lightly annotated agent-run traces.

## Trace Layout

Store each run in its own folder:

```text
experiments/traces/<agent-harness>-<model>-<date>/
```

Recommended contents:

- `pi-session.jsonl`: raw Pi session trace copied from `~/.pi/agent/sessions/...`.
- `metadata.md`: model, branch, prompt, result, and scoring notes.
- `stdout.txt` or `terminal.txt`: optional terminal transcript if separate from the JSONL trace.
- `diff.patch`: optional final patch if useful for review.

## Pi Trace Source

For this repository, Pi sessions are stored at:

```text
~/.pi/agent/sessions/--Users-sergei-PycharmProjects-durableq-benchmark--/
```

Copy the relevant `.jsonl` file into the matching run folder. Prefer copying
rather than moving so Pi keeps its own session history intact.

The latest copied snapshot at the time this folder was created is:

```text
experiments/traces/pi-glm-4.7-flash-q4_K_M-2026-06-20/pi-session.jsonl
```
