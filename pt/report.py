"""Daily report: pick the shortlist and render report.md + Telegram text."""
from datetime import date, timedelta
from typing import Dict, List, Tuple

from .model import Card

TG_LIMIT = 4096
LINE_MAX = 220
FOOTER = "Reply: applied 2 · skip 3 · test infosys 9 dec"
_FAR = date(9999, 1, 1)


def _key(c: Card, home_city: str = ""):
    away = not (home_city and home_city.lower() in c.location.lower())
    return (-(c.score or 0), away, c.deadline or _FAR)


def select(cards: List[Card], threshold: int = 65, job_cap: int = 6,
           intern_cap: int = 4, home_city: str = "") -> Tuple[List[Card], List[Card]]:
    """Shortlist by score; ties go to openings in the candidate's home city, then the nearest deadline."""
    ok = sorted((c for c in cards if (c.score or 0) >= threshold),
                key=lambda c: _key(c, home_city.strip()))
    jobs = [c for c in ok if c.type in ("job", "drive")][:job_cap]
    interns = [c for c in ok if c.type == "internship"][:intern_cap]
    return jobs, interns


def closing_soon(cards: List[Card], today: date, days: int = 3) -> List[Card]:
    end = today + timedelta(days=days)
    return sorted((c for c in cards if c.deadline and today <= c.deadline <= end),
                  key=lambda c: c.deadline)


def _d(d: date) -> str:
    return d.strftime("%-d %b")


def _line(n: int, c: Card) -> str:
    bits = [f"{n}. {c.company} — {c.role}", str(c.score) if c.score is not None else ""]
    if c.type == "internship":
        bits += [f"{c.duration_months} mo" if c.duration_months else "",
                 "PPO ✓" if c.ppo else "", c.stipend]
    bits += [c.location, f"closes {_d(c.deadline)}" if c.deadline else "", c.reason,
             " ".join(f"[{f}]" for f in c.flags)]
    text = " — ".join(b for b in bits if b)
    return (text[:LINE_MAX - 1] + "…" if len(text) > LINE_MAX else text) + f"\n   {c.link}"


def _due_line(r: dict) -> str:
    when = date.fromisoformat(r["next_action_date"])
    if r["next_action"] == "follow-up":
        return f"• Follow-up: {r['company']} — {r['role']} (applied {r.get('applied_on', '')})"
    return f"• {r['next_action'].title()}: {r['company']} on {_d(when)} — prep sheet ready"


def render(today: date, jobs: List[Card], interns: List[Card], closing: List[Card],
           due: List[dict]) -> Tuple[str, str, Dict[str, str]]:
    index: Dict[str, str] = {}
    sections = []  # (title, [lines])
    numbered = []
    for c in jobs + interns:
        index[str(len(index) + 1)] = c.id
        numbered.append((c, _line(len(index), c)))
    if closing:
        sections.append(("🚨 Closing soon", [f"• {c.company} — {c.role}"[:LINE_MAX] + (f" — closes {_d(c.deadline)}" if c.deadline else "")
                                            + f"\n   {c.link}"
                                            for c in closing]))
    if jobs:
        sections.append((f"🆕 Jobs & drives ({len(jobs)})", [l for c, l in numbered if c in jobs]))
    if interns:
        sections.append((f"🎓 Internships ({len(interns)})", [l for c, l in numbered if c in interns]))
    if due:
        sections.append(("⏰ Due", [_due_line(r) for r in due]))

    head = f"Placement Team — {today.strftime('%a %-d %b')}"
    if not (jobs or interns):
        head += "\nNo new matches today."
    md = "\n\n".join([f"# {head}"] + [f"## {t}\n" + "\n".join(ls) for t, ls in sections] + [FOOTER])

    budget = TG_LIMIT - len(head) - len(FOOTER) - 4
    parts = []
    for title, lines in sections:
        kept = []
        for i, l in enumerate(lines):
            more = f"  +{len(lines) - i} more in report"
            need = len(l) + 1 + len(more) + 1
            if budget - need < 0:
                kept.append(more)
                budget -= len(more) + 1
                break
            kept.append(l)
            budget -= len(l) + 1
        budget -= len(title) + 2
        parts.append(title + "\n" + "\n".join(kept))
        if budget <= 0:
            break
    tg = "\n\n".join([head] + parts + [FOOTER])
    return md, tg[:TG_LIMIT], index
