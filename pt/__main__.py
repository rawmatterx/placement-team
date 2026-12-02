"""pt CLI — run from the workspace root (~/placement-team). See docs/how-it-works.md."""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from .cv import render_pdf
from .eligibility import Eligibility, gate, load_eligibility
from .model import Card, card_from_dict
from .pack import build_packs, render_messages
from .report import closing_soon, render, select
from .tracker import ingest, load, save
from .settings import load_settings
from .updates import apply_update, due_actions, mark_followups_reported, parse_update

TRACKER = Path("tracker.csv")
PROFILE = Path("profile")
RUNS = Path("runs")


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def _read_cards(path: Path, bad: list = None):
    """Parse cards; malformed ones go to `bad` (if given) instead of crashing the run."""
    data = json.loads(path.read_text())
    cards = []
    for d in (data if isinstance(data, list) else [data]):
        try:
            cards.append(card_from_dict(d))
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            if bad is None:
                raise
            bad.append((d if isinstance(d, dict) else {"raw": d}) | {"reason": f"malformed: {e}"})
    return cards


def cmd_ingest(today: date) -> int:
    run = RUNS / today.isoformat()
    elig_path = PROFILE / "eligibility.md"
    e = load_eligibility(elig_path) if elig_path.exists() else Eligibility()
    passed, rejected = [], []
    for f in sorted((run / "raw").glob("*.json")):
        try:
            cards = _read_cards(f, rejected)
        except json.JSONDecodeError as e:
            rejected.append({"file": f.name, "reason": f"malformed: invalid JSON ({e})"})
            continue
        for c in cards:
            ok, reason = gate(c, e, today)
            (passed if ok else rejected).append(c if ok else c.to_dict() | {"reason": reason})
    rows = load(TRACKER)
    found_today = {r["id"] for r in rows if r["found"] == today.isoformat()}
    rows, new = ingest(rows, passed, today)
    ids = {c.id for c in new} | found_today
    cands, seen = [], set()
    for c in passed:
        if c.id in ids and c.id not in seen:
            seen.add(c.id); cands.append(c.to_dict())
    save(TRACKER, rows)
    _write(run / "candidates.json", cands)
    _write(run / "rejected.json", rejected)
    print(f"ingest {today}: {len(cands)} candidates, {len(rejected)} rejected")
    return 0


def _row_card(r: dict) -> Card:
    return card_from_dict({k: r[k] for k in ("id", "type", "company", "role", "source", "link", "deadline")})


def _home_city() -> str:
    """The `city:` line in profile/candidate.md, or "" when there is none."""
    path = PROFILE / "candidate.md"
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"\s*[-*]?\s*city\s*:\s*(.+)", line, re.I)
            if m:
                return m.group(1).strip()
    return ""


def cmd_finalize(today: date) -> int:
    run = RUNS / today.isoformat()
    cfg = load_settings(PROFILE / "strategy.md")
    scored = _read_cards(run / "scored.json", []) if (run / "scored.json").exists() else []
    jobs, interns = select(scored, cfg["threshold"], cfg["job_cap"], cfg["intern_cap"],
                           home_city=_home_city())
    rows = load(TRACKER)
    by_id = {r["id"]: r for r in rows}
    for c in scored:
        if c.id in by_id and c.score is not None:
            by_id[c.id]["score"] = str(c.score)
    for c in jobs + interns:
        if c.id in by_id and by_id[c.id]["status"] == "found":
            by_id[c.id]["status"] = "shortlisted"
    open_rows = [r for r in rows if r["status"] in ("found", "shortlisted") and r["deadline"]]
    closing = closing_soon([_row_card(r) for r in open_rows if r["status"] == "shortlisted"], today)
    due = due_actions(rows, today)
    md, tg, index = render(today, jobs, interns, closing, due)
    mark_followups_reported(rows, due, today, cfg["follow_up_days"])
    save(TRACKER, rows)
    (run / "report.md").write_text(md)
    (run / "telegram.txt").write_text(tg)
    _write(run / "index.json", index)
    print(f"finalize {today}: {len(jobs)} jobs/drives, {len(interns)} internships")
    return 0


def _latest_index() -> dict:
    for p in sorted(RUNS.glob("*/index.json"), reverse=True):
        index = json.loads(p.read_text())
        if index:
            return index
    return {}


def cmd_update(text: str, today: date) -> int:
    try:
        u = parse_update(text, today)
    except ValueError as e:
        print(e)
        return 1
    rows = load(TRACKER)
    msg = apply_update(rows, u, _latest_index(), today,
                       load_settings(PROFILE / "strategy.md")["follow_up_days"])
    save(TRACKER, rows)
    print(msg)
    return 0 if msg.startswith("✓") else 1


def cmd_package(today: date) -> int:
    run = RUNS / today.isoformat()
    cfg = load_settings(PROFILE / "strategy.md")
    packs = build_packs(run, (PROFILE / "master_cv.md").read_text())
    msgs = render_messages(run, today, packs, cfg["threshold"])
    _write(run / "messages.json", msgs)
    held = [p for p in packs if p["note"]]
    print(f"package {today}: {len(packs)} packs, {len(msgs)} messages, {len(held)} with notes")
    for p in held:
        print(f"  #{p['n']:02d} {p['card']['company']}: {p['note']}")
    return 0


def cmd_due(today: date) -> int:
    print(json.dumps(due_actions(load(TRACKER), today), indent=2, ensure_ascii=False))
    return 0


def cmd_cv(card_id: str, md_path: str, today: date) -> int:
    row = next((r for r in load(TRACKER) if r["id"] == card_id), None)
    if row is None:
        print(f"unknown card id {card_id}", file=sys.stderr)
        return 1
    slug = re.sub(r"[^a-z0-9]+", "-", f"{row['company']}-{row['role']}".lower()).strip("-")
    out = RUNS / today.isoformat() / "cvs" / f"{slug}.pdf"
    try:
        render_pdf(Path(md_path).read_text(), (PROFILE / "master_cv.md").read_text(), out,
                   allow={row["company"], row["role"]})
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    print(out)
    return 0


def main(argv=None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--today", type=date.fromisoformat, default=date.today())
    p = argparse.ArgumentParser(prog="pt")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("ingest", "finalize", "due", "package"):
        sub.add_parser(name, parents=[common])
    sub.add_parser("update", parents=[common]).add_argument("text", nargs="+")
    c = sub.add_parser("cv", parents=[common]); c.add_argument("card_id"); c.add_argument("md")
    a = p.parse_args(argv)
    if a.cmd == "ingest":
        return cmd_ingest(a.today)
    if a.cmd == "finalize":
        return cmd_finalize(a.today)
    if a.cmd == "package":
        return cmd_package(a.today)
    if a.cmd == "due":
        return cmd_due(a.today)
    if a.cmd == "update":
        return cmd_update(" ".join(a.text), a.today)
    return cmd_cv(a.card_id, a.md, a.today)


if __name__ == "__main__":
    sys.exit(main())
