#!/usr/bin/env python3
"""Create numbered activity files in a 10-step cycle (Ubuntu cron or manual Actions)."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FILE_PATTERN = re.compile(r"file(?:[1-9]|10)\.txt\Z")


def rotate(repo_root: Path) -> int:
    activity = repo_root / "activity"
    activity.mkdir(parents=True, exist_ok=True)
    counter_file = activity / "counter.txt"
    if counter_file.exists():
        raw = counter_file.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"(?:[0-9]|10)", raw):
            raise ValueError("Invalid activity counter; expected 0 through 10")
        previous = int(raw)
    else:
        previous = 0

    if previous == 10:
        # Preserve unrelated files: delete only the ten numbered rotation files.
        for path in activity.iterdir():
            if path.is_file() and FILE_PATTERN.fullmatch(path.name):
                path.unlink()
        previous = 0

    current = previous + 1
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (activity / f"file{current}.txt").write_text(
        "Generated automatically by the GitHub activity rotation script.\n"
        "This is an automated activity record, not a human-authored code change.\n"
        f"Cycle position: {current}/10\n"
        f"Generated at (UTC): {timestamp}\n",
        encoding="utf-8",
    )
    counter_file.write_text(f"{current}\n", encoding="utf-8")
    return current


if __name__ == "__main__":
    print(f"Activity rotation step: {rotate(REPO_ROOT)}/10")
