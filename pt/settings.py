"""Tunable daily-run settings, read from the Settings lines in profile/strategy.md."""
import re
from pathlib import Path

DEFAULTS = dict(threshold=65, job_cap=6, intern_cap=4, follow_up_days=7)


def load_settings(path: Path) -> dict:
    s = dict(DEFAULTS)
    path = Path(path)
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"\s*[-*]?\s*`?(\w+)`?\s*:\s*`?(\d+)", line)
            if m and m.group(1) in s:
                s[m.group(1)] = int(m.group(2))
    return s
