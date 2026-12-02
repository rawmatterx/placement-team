"""Card: one opportunity (job, drive or internship) as found by a scout agent."""
import hashlib
import re
from dataclasses import dataclass, field, fields
from datetime import date, datetime
from typing import List, Optional

TYPES = ("job", "drive", "internship")
_SUFFIXES = {"ltd", "limited", "pvt", "private", "inc", "india", "technologies"}


def _norm(text: str) -> str:
    words = re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split()
    return " ".join(w for w in words if w not in _SUFFIXES)


def make_id(company: str, role: str, type: str) -> str:
    key = f"{_norm(company)}|{_norm(role)}|{type}"
    return hashlib.sha1(key.encode()).hexdigest()[:10]


@dataclass
class Card:
    id: str
    type: str
    company: str
    role: str
    source: str
    link: str
    location: str = ""
    deadline: Optional[date] = None
    batch: str = ""
    degree_req: str = ""
    min_pct: Optional[float] = None
    backlogs_allowed: Optional[bool] = None
    stipend: str = ""
    ppo: Optional[bool] = None
    duration_months: Optional[int] = None
    start: str = ""
    contact_email: str = ""
    score: Optional[int] = None
    reason: str = ""
    flags: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = {f.name: getattr(self, f.name) for f in fields(self)}
        d["deadline"] = self.deadline.isoformat() if self.deadline else None
        return d


_DATE_FORMATS = ("%Y-%m-%d", "%d %b %Y", "%d %B %Y", "%d-%m-%Y", "%d/%m/%Y", "%b %d, %Y", "%B %d, %Y")


def _date(v) -> Optional[date]:
    """Parse common deadline spellings; anything unreadable ("Not stated") becomes None."""
    if v in (None, ""):
        return None
    if isinstance(v, date):
        return v
    text = str(v).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text if fmt != "%Y-%m-%d" else text[:10], fmt).date()
        except ValueError:
            continue
    return None


def _num(v, cast=float):
    if v in (None, "") or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return cast(v)
    m = re.search(r"\d+(\.\d+)?", str(v))
    return cast(float(m.group())) if m else None


def card_from_dict(d: dict) -> Card:
    known = {f.name for f in fields(Card)}
    d = {k: v for k, v in d.items() if k in known}
    d["type"] = str(d.get("type", "")).strip().lower()
    if d["type"] not in TYPES:
        raise ValueError(f"card type must be one of {TYPES}: {d.get('type')!r}")
    for key in ("company", "role", "link"):
        if not str(d.get(key) or "").strip():
            raise ValueError(f"card missing {key}")
    d.setdefault("source", "")
    d["deadline"] = _date(d.get("deadline"))
    d["min_pct"] = _num(d.get("min_pct"))
    d["duration_months"] = _num(d.get("duration_months"), int)
    d["score"] = _num(d.get("score"), int)
    d.setdefault("id", "")
    if not d["id"]:
        d["id"] = make_id(d["company"], d["role"], d["type"])
    d["flags"] = list(d.get("flags") or [])
    return Card(**d)
