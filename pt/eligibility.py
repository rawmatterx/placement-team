"""Hard eligibility gate run before any card is scored or shown."""
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

from .model import Card

BANNED_HOSTS = ("linkedin.com", "lnkd.in")


@dataclass
class Eligibility:
    batch: str = "2027"
    degree: str = "B.Tech CSE"
    intern_latest_start: Optional[date] = date(2027, 7, 31)  # internships must start by this date
    pct_10: Optional[float] = None
    pct_12: Optional[float] = None
    pct_btech: Optional[float] = None
    active_backlogs: int = 0


def _pct(value: str) -> Optional[float]:
    m = re.search(r"\d+(\.\d+)?", value)
    if not m:
        return None
    n = float(m.group())
    return round(n * 10, 1) if n <= 10 else n  # CGPA on a 10-point scale -> percent


def load_eligibility(path: Path) -> Eligibility:
    e = Eligibility()
    for line in Path(path).read_text().splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, val = (s.strip() for s in line.split(":", 1))
        if key in ("pct_10", "pct_12", "pct_btech"):
            setattr(e, key, _pct(val))
        elif key == "active_backlogs":
            e.active_backlogs = int(_pct(val) or 0)
        elif key in ("batch", "degree"):
            setattr(e, key, val)
        elif key == "intern_latest_start" and val:
            e.intern_latest_start = date.fromisoformat(val[:10])
    return e


def _banned(card: Card) -> bool:
    host = (urlparse(card.link).hostname or "").lower()
    return any(b in host for b in BANNED_HOSTS) or "linkedin" in card.source.lower()


def _flag(card: Card, flag: str) -> None:
    if flag not in card.flags:
        card.flags.append(flag)


def gate(card: Card, e: Eligibility, today: date) -> Tuple[bool, str]:
    if _banned(card):
        return False, "linkedin excluded"
    if card.deadline and card.deadline < today:
        return False, "expired"
    if card.batch and e.batch not in card.batch:
        return False, f"batch {card.batch} only"
    if card.min_pct is not None:
        known = [p for p in (e.pct_10, e.pct_12, e.pct_btech) if p is not None]
        if any(p < card.min_pct for p in known):
            return False, f"below {card.min_pct:g}% cut-off"
        if len(known) < 3:
            _flag(card, "check-cutoff")
    if card.backlogs_allowed is False and e.active_backlogs > 0:
        return False, "no active backlogs allowed"
    if card.type == "internship" and re.match(r"\d{4}-\d{2}-\d{2}", card.start or ""):
        if e.intern_latest_start and date.fromisoformat(card.start[:10]) > e.intern_latest_start:
            return False, "starts after graduation window"
    if card.min_pct is None and card.type == "drive":
        _flag(card, "check-cutoff")
    if card.deadline is None:
        _flag(card, "no-deadline")
    return True, "eligible"
