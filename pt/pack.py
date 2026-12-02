"""Application packs (CV + cover letter per shortlisted job) and the sectioned Telegram messages."""
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

from .cv import _pdf, _safe, letter_unknown_terms

LIMIT = 4000
RULE = "━━━━━━━━━━━━━━━━"


def _json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _short(company: str) -> str:
    return re.sub(r"\s*\(.*?\)", "", company).strip()


def _header(master_md: str):
    lines = master_md.splitlines()
    name = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
    contact = lines[lines.index("# " + name) + 2].strip() if "# " + name in lines else ""
    contact = " | ".join(p.strip() for p in contact.split("|") if "linkedin" not in p.lower())
    return name.title(), contact


def _letter_pdf(body: str, name: str, contact: str, out: Path) -> None:
    pdf = _pdf()  # A4, page added, Unicode font when available
    pdf.set_margins(22, 22, 22); pdf.set_xy(22, 22)
    fam = pdf.font_family
    pdf.set_font(fam, "B", 14); pdf.cell(0, 8, _safe(pdf, name), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(fam, "", 10); pdf.cell(0, 5, _safe(pdf, contact), new_x="LMARGIN", new_y="NEXT"); pdf.ln(8)
    pdf.set_font(fam, "", 11)
    for para in body.split("\n\n"):
        pdf.multi_cell(0, 6, _safe(pdf, para.strip()), new_x="LMARGIN", new_y="NEXT"); pdf.ln(3)
    pdf.output(str(out))


def _cv_pdf(run: Path, c: dict) -> Path:
    by_id = run / "cvs" / f"{c['id']}.pdf"
    if by_id.exists():
        return by_id
    slug = re.sub(r"[^a-z0-9]+", "-", f"{c['company']}-{c['role']}".lower()).strip("-")
    return run / "cvs" / f"{slug}.pdf"


def build_packs(run: Path, master_md: str) -> List[dict]:
    """One pack per shortlisted card, in report order: friendly-named CV and checked cover letter."""
    index: Dict[str, str] = _json(run / "index.json", {})
    cards = {c["id"]: c for c in _json(run / "scored.json", [])}
    name, contact = _header(master_md)
    packs = []
    for n, cid in sorted(index.items(), key=lambda kv: int(kv[0])):
        c = cards.get(cid)
        if not c:
            continue
        co = _short(c["company"])
        folder = (run / "pack" / f"{int(n):02d} {co}").resolve()
        folder.mkdir(parents=True, exist_ok=True)
        files, note = [], ""
        cv = _cv_pdf(run, c)
        if cv.exists():
            dest = folder / f"{name} - CV - {co}.pdf"
            dest.write_bytes(cv.read_bytes()); files.append(str(dest))
        else:
            note = "CV missing (tailor failed) — use the master CV."
        draft = run / "drafts" / f"{cid}.md"
        if draft.exists() and "## Cover note" in draft.read_text():
            body = re.split(r"\n## ", draft.read_text().split("## Cover note", 1)[1])[0].strip()
            bad = letter_unknown_terms(body, master_md, {c["company"], co, c["role"], c.get("location") or ""})
            if bad:
                note = "Cover letter held back: mentions " + ", ".join(bad) + " (not on the CV)."
            else:
                dest = folder / f"{name} - Cover letter - {co}.pdf"
                _letter_pdf(body, name, contact, dest); files.append(str(dest))
        elif draft.exists():
            note = draft.read_text().strip().splitlines()[-1].lstrip("- ")
        packs.append(dict(n=int(n), id=cid, card=c, files=files, note=note))
    return packs


def _d(iso) -> str:
    return date.fromisoformat(iso).strftime("%a %-d %b").upper() if iso else ""


def _when(c: dict) -> str:
    return f"⏳ {_d(c['deadline'])}" if c.get("deadline") else "No deadline listed"


def _entry(n: int, c: dict) -> str:
    bits = [f"Score {c.get('score')}", c.get("location") or ""]
    if c["type"] == "internship":
        if c.get("duration_months"):
            bits.append(f"{c['duration_months']} months")
        bits += ["PPO ✓" if c.get("ppo") else "", c.get("stipend") or ""]
    bits.append(_when(c))
    return (f"#{n:02d} {_short(c['company'])} — {c['role']}\n"
            + " · ".join(b for b in bits if b) + f"\nWhy: {c.get('reason', '')}")


def _chunks(title: str, entries: List[str]) -> List[str]:
    out, cur = [], title
    for e in entries:
        if len(cur) + len(e) + 2 > LIMIT:
            out.append(cur); cur = title + " (cont.)"
        cur += "\n\n" + e
    out.append(cur)
    return out


def render_messages(run: Path, today: date, packs: List[dict], threshold: int = 65) -> List[dict]:
    scored = _json(run / "scored.json", [])
    shortlisted = {p["id"] for p in packs}
    eligible = len(_json(run / "candidates.json", []))
    found = eligible + len(_json(run / "rejected.json", []))
    due = _json(run / "due.json", [])
    notes = _json(run / "notes.json", {})
    jobs = [p for p in packs if p["card"]["type"] in ("job", "drive")]
    interns = [p for p in packs if p["card"]["type"] == "internship"]
    head = f"📋 PLACEMENT TEAM — {today.strftime('%a %-d %b %Y')}"
    if not packs:
        text = head + "\n\nNo new matches today."
        if due:
            text += "\n\n⏰ FOLLOW-UPS & DATES\n" + "\n".join(
                f"• {r['next_action'].title()}: {r['company']} — {r['role']}" for r in due)
        return [dict(text=text, files=[])]

    soon = today + timedelta(days=3)
    urgent = [p for p in packs if p["card"].get("deadline") and date.fromisoformat(p["card"]["deadline"]) <= soon]
    first = [head, RULE, "📊 SUMMARY",
             f"• {found} openings found (no LinkedIn)", f"• {eligible} passed eligibility",
             f"• {len(packs)} shortlisted → {len(jobs)} jobs/drives + {len(interns)} internships",
             f"• {sum(1 for p in packs if p['files'])} application packs attached below", RULE, "🚨 ACT NOW"]
    first += [f"• #{p['n']:02d} {_short(p['card']['company'])} — {p['card']['role']} · {_when(p['card'])}"
              for p in urgent] or ["• Nothing closes in the next 3 days."]
    first += [RULE, "✅ AFTER YOU APPLY", "Reply: applied 3 · skip 4 · test <company> 9 dec · interview <company> 12 jan"]
    msgs = [dict(text="\n".join(first), files=[])]
    if jobs:
        msgs += [dict(text=t, files=[]) for t in _chunks(f"💼 JOBS & DRIVES ({len(jobs)})",
                                                         [_entry(p["n"], p["card"]) for p in jobs])]
    if interns:
        msgs += [dict(text=t, files=[]) for t in _chunks(f"🎓 INTERNSHIPS ({len(interns)})",
                                                         [_entry(p["n"], p["card"]) for p in interns])]
    watch = sorted((c for c in scored if c["id"] not in shortlisted and (c.get("score") or 0) >= threshold - 10),
                   key=lambda c: -(c.get("score") or 0))[:6]
    extra = []
    if watch:
        extra.append("👀 WATCHLIST — scored, not shortlisted\n" + "\n".join(
            f"• {_short(c['company'])} — {c['role']} · {c.get('score')} · {c.get('reason', '')}" for c in watch))
    if due:
        extra.append("⏰ FOLLOW-UPS & DATES\n" + "\n".join(
            f"• {r['next_action'].title()}: {r['company']} — {r['role']}"
            + (f" (applied {r['applied_on']})" if r.get("applied_on") else "") for r in due))
    flagged = [p for p in packs if p["card"].get("flags") or p["note"]]
    checks = ["☑️ CHECKS BEFORE APPLYING", "• Paste cover letters only where the form has a cover-letter or "
              "'additional information' field.", "• Confirm the posting accepts your batch / final-year students."]
    checks += [f"• #{p['n']:02d} {_short(p['card']['company'])}: "
               + "; ".join([f.replace('-', ' ') for f in p['card'].get('flags', [])] + ([p['note']] if p['note'] else []))
               for p in flagged]
    extra.append("\n".join(checks))
    if notes.get("blocked"):
        extra.append("🔧 NOT CHECKED TODAY (site blocked automated reading)\n" + ", ".join(notes["blocked"]))
    msgs += [dict(text=t, files=[]) for t in _chunks(RULE, extra)]
    for p in packs:
        c = p["card"]
        text = (f"📎 PACK #{p['n']:02d} — {_short(c['company'])} · {c['role']}\n"
                f"{c.get('location') or ''} · {_when(c)}\n\nApply:\n{c['link']}\n")
        if p["note"]:
            text += f"\n⚠️ {p['note']}\n"
        kinds = " + ".join(k for k, f in (("CV", "- CV -"), ("cover letter", "- Cover letter -"))
                           if any(f in x for x in p["files"]))
        text += f"\nAttached: {kinds or 'nothing'}. When done, reply: applied {p['n']}"
        msgs.append(dict(text=text, files=p["files"]))
    return msgs
