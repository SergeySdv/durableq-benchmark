from __future__ import annotations

from pathlib import Path

MAX_LINES = 300

# Existing benchmark monolith. Keep it visible to agents, but do not make the
# baseline repository fail before the DurableQ task starts.
LEGACY_LIMITS = {
    Path("src/durableq/queue.py"): 500,
}


def main() -> int:
    failed = False

    for path in sorted(Path("src").rglob("*.py")):
        line_count = len(path.read_text().splitlines())
        legacy_limit = LEGACY_LIMITS.get(path)

        if legacy_limit is not None:
            if line_count > legacy_limit:
                print(f"{path}: {line_count} lines > legacy limit {legacy_limit}")
                failed = True
            elif line_count > MAX_LINES:
                print(
                    f"{path}: {line_count} lines > {MAX_LINES} "
                    f"(legacy allowance, do not expand)"
                )
            continue

        if line_count > MAX_LINES:
            print(f"{path}: {line_count} lines > {MAX_LINES}")
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
