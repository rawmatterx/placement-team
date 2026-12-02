"""Parse the human's tracker updates ("applied 2", "test infosys 9 dec") and apply them."""
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Optional

FOLLOW_UP_DAYS = 7
UPCOMING_DAYS = 3
_NUMBERED = {"applied": "applied", "skip": "skipped", "rejected": "rejected", "offer": "offer"}
_DATED = ("test", "interview")
_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
HELP = "Try: applied 2 · skip 3 · rejected 4 · offer 1 · test infosys 9 dec · interview tcs 12 jan"


@dataclass
class Update:
    verb: str
    number: Optional[int] = None
    company: str = ""
    when: Optional[date] = None


def _next_date(day: int, mon: str, today: date) -> date:
    d = date(today.year, _MONTHS.index(mon[:3]) + 1, day)
    return d if d >= today else d.replace(year=today.year + 1)


def parse_update(text: str, today: date) -> Update:
    t = " ".join(text.lower().replace("/placement-team", "").split())
    m = re.fullmatch(r"(applied|skip|rejected|offer) #?(\d+)", t)
    if m:
        return Update(m.group(1), int(m.group(2)))
    m = re.fullmatch(r"(test|interview) (.+?) (\d{1,2}) ([a-z]{3,9})", t)
    if m and m.group(4)[:3] in _MONTHS:
        try:
            when = _next_date(int(m.group(3)), m.group(4), today)
        except ValueError:
            raise ValueError(f"'{m.group(3)} {m.group(4)}' isn't a real date. {HELP}")
        return Update(m.group(1), None, m.group(2), when)
    raise ValueError(f"Didn't understand '{text}'. {HELP}")


def _label(r: dict) -> str:
    return f"{r['company']} — {r['role']}"


def apply_update(rows: List[dict], u: Update, index: Dict[str, str], today: date,
                 follow_up_days: int = FOLLOW_UP_DAYS) -> str:
    if u.verb in _NUMBERED:
        card_id = index.get(str(u.number))
        row = next((r for r in rows if r["id"] == card_id), None) if card_id else None
        if row is None:
            return f"No item {u.number} in the latest report. Nothing changed."
        row["status"] = _NUMBERED[u.verb]
        if u.verb == "applied":
            due = today + timedelta(days=follow_up_days)
            row.update(applied_on=today.isoformat(), next_action="follow-up",
                       next_action_date=due.isoformat())
            return f"✓ Applied: {_label(row)}. Follow-up due {due.day} {_MONTHS[due.month-1].title()}."
        row.update(next_action="", next_action_date="")
        return f"✓ {row['status'].title()}: {_label(row)}."
    matches = [r for r in rows if u.company in r["company"].lower()
               and r["status"] in ("applied", "test", "interview")]
    if not matches:
        return f"No applied job at '{u.company}' in the tracker. Nothing changed."
    if len(matches) > 1:
        names = "; ".join(_label(r) for r in matches)
        return f"'{u.company}' matches {len(matches)} jobs: {names}. Mark one applied first or use a fuller name."
    row = matches[0]
    row.update(status=u.verb, next_action=u.verb, next_action_date=u.when.isoformat())
    return f"✓ {u.verb.title()} on {u.when.day} {_MONTHS[u.when.month-1].title()}: {_label(row)}. Prep sheet coming."


def due_actions(rows: List[dict], today: date) -> List[dict]:
    horizon = today + timedelta(days=UPCOMING_DAYS)
    out = []
    for r in rows:
        if not r.get("next_action_date"):
            continue
        d = date.fromisoformat(r["next_action_date"])
        if r["next_action"] == "follow-up" and d <= today:
            out.append(r)
        elif r["next_action"] in _DATED and today <= d <= horizon:
            out.append(r)
    return out


MAX_FOLLOW_UPS = 2


def mark_followups_reported(rows: List[dict], due: List[dict], today: date,
                            follow_up_days: int = FOLLOW_UP_DAYS) -> None:
    """After a follow-up has been reported (and drafted), push it a cycle on; stop after two."""
    due_ids = {r["id"] for r in due if r.get("next_action") == "follow-up"}
    for r in rows:
        if r["id"] not in due_ids:
            continue
        m = re.search(r"followups:(\d+)", r.get("notes") or "")
        n = int(m.group(1)) + 1 if m else 1
        notes = re.sub(r"\s*followups:\d+", "", r.get("notes") or "").strip()
        r["notes"] = (notes + " " if notes else "") + f"followups:{n}"
        if n >= MAX_FOLLOW_UPS:
            r.update(next_action="", next_action_date="")
        else:
            r["next_action_date"] = (today + timedelta(days=follow_up_days)).isoformat()
