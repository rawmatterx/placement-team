"""tracker.csv: one row per opportunity. Only pt writes it."""
import csv
from datetime import date
from pathlib import Path
from typing import List, Tuple

from .model import Card

TRACKER_COLUMNS = ["id", "type", "company", "role", "source", "link", "found", "deadline",
                   "score", "status", "applied_on", "next_action", "next_action_date", "notes"]


def load(path: Path) -> List[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [dict(r) for r in csv.DictReader(f)]


def save(path: Path, rows: List[dict]) -> None:
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") or "" for c in TRACKER_COLUMNS})
    tmp.replace(path)


def ingest(rows: List[dict], cards: List[Card], today: date) -> Tuple[List[dict], List[Card]]:
    seen = {r["id"] for r in rows}
    rows = list(rows)
    new: List[Card] = []
    for c in cards:
        if c.id in seen:
            continue
        seen.add(c.id)
        new.append(c)
        rows.append({col: "" for col in TRACKER_COLUMNS} | {
            "id": c.id, "type": c.type, "company": c.company, "role": c.role,
            "source": c.source, "link": c.link, "found": today.isoformat(),
            "deadline": c.deadline.isoformat() if c.deadline else "", "status": "found"})
    return rows, new
