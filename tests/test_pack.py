import json
import shutil
from datetime import date
from pathlib import Path

from pt.cv import render_pdf, letter_unknown_terms
from pt.pack import build_packs, render_messages

FIX = Path(__file__).parent / "fixtures"
MASTER = (FIX / "master_cv.md").read_text()
D = date(2026, 12, 2)
LETTER = """# Draft: X

- Card: {id}
- Link: {link}

## Cover note

Dear Hiring Team,

I am applying for the {role} role at {company}. I program in Java, Python and C, and use SQL for databases. I have built two applications.

Regards,
Alex Example
"""


def card(i, type, company, score, **kw):
    d = dict(id=f"id{i}", type=type, company=company, role=f"Role {i}", source="s",
             link=f"https://example.com/{i}", location="Pune", score=score, reason=f"reason {i}",
             flags=[], deadline=None)
    d.update(kw)
    return d


def make_run(tmp_path, letters=True):
    run = tmp_path / "runs" / D.isoformat()
    (run / "cvs").mkdir(parents=True)
    (run / "drafts").mkdir()
    cards = [card(1, "drive", "Cognizant", 89, deadline="2026-12-04"),
             card(2, "job", "DBS Bank India", 78),
             card(3, "internship", "Northwind Labs", 66, deadline="2026-12-05", duration_months=6),
             card(4, "internship", "Convin", 60)]
    (run / "scored.json").write_text(json.dumps(cards))
    (run / "candidates.json").write_text(json.dumps(cards))
    (run / "rejected.json").write_text(json.dumps([{"company": "Old", "reason": "expired"}]))
    (run / "index.json").write_text(json.dumps({"1": "id1", "2": "id2", "3": "id3"}))
    (run / "due.json").write_text(json.dumps([dict(id="z", company="Accenture", role="ASE", next_action="follow-up",
                                                   next_action_date="2026-12-02", applied_on="2026-11-25")]))
    for c in cards[:3]:
        render_pdf(MASTER, MASTER, run / "cvs" / f"{c['id']}.pdf")
        if letters:
            (run / "drafts" / f"{c['id']}.md").write_text(LETTER.format(**c))
    return run


def test_letter_guard_allows_letter_wording():
    body = LETTER.split("## Cover note")[1].format(role="Analyst", company="DBS", id="", link="")
    assert letter_unknown_terms(body, MASTER, allow={"DBS", "Analyst"}) == []


def test_letter_guard_blocks_invented_skill():
    assert "Power BI" in letter_unknown_terms("I built dashboards in Power BI and Excel.", MASTER)


def test_build_packs_names_and_files(tmp_path):
    run = make_run(tmp_path)
    packs = build_packs(run, MASTER)
    assert [p["n"] for p in packs] == [1, 2, 3]
    p = packs[1]
    names = sorted(Path(f).name for f in p["files"])
    assert names == ["Alex Example - CV - DBS Bank India.pdf",
                     "Alex Example - Cover letter - DBS Bank India.pdf"]
    assert all(Path(f).is_absolute() and Path(f).exists() for f in p["files"])


def test_pack_without_letter_or_with_bad_letter(tmp_path):
    run = make_run(tmp_path)
    (run / "drafts" / "id2.md").write_text(LETTER.format(**card(2, "job", "DBS", 1)).replace(
        "I have built two applications.", "I built dashboards in Tableau."))
    (run / "drafts" / "id3.md").unlink()
    packs = build_packs(run, MASTER)
    assert len(packs[1]["files"]) == 1 and "Tableau" in packs[1]["note"]
    assert len(packs[2]["files"]) == 1 and packs[2]["note"] == ""


def test_messages_sections_and_limits(tmp_path):
    run = make_run(tmp_path)
    msgs = render_messages(run, D, build_packs(run, MASTER), threshold=65)
    texts = [m["text"] for m in msgs]
    first = texts[0]
    assert "SUMMARY" in first and "ACT NOW" in first and "Cognizant" in first
    assert "5 openings found" in first and "4 passed eligibility" in first
    assert any("JOBS & DRIVES (2)" in t for t in texts)
    assert any("INTERNSHIPS (1)" in t for t in texts)
    assert any("Convin" in t and "WATCHLIST" in t for t in texts)
    assert any("Accenture" in t and "FOLLOW-UPS" in t for t in texts)
    packs = [m for m in msgs if m["files"]]
    assert len(packs) == 3 and "PACK #03" in packs[2]["text"] and "applied 3" in packs[2]["text"]
    assert all(len(t) <= 4000 for t in texts)


def test_empty_day_single_message(tmp_path):
    run = tmp_path / "runs" / D.isoformat()
    run.mkdir(parents=True)
    (run / "index.json").write_text("{}")
    msgs = render_messages(run, D, [], threshold=65)
    assert len(msgs) == 1 and "No new matches" in msgs[0]["text"]


def test_cli_package(tmp_path):
    import subprocess, sys
    run = make_run(tmp_path)
    (tmp_path / "profile").mkdir()
    (tmp_path / "profile" / "master_cv.md").write_text(MASTER)
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run([sys.executable, "-m", "pt", "package", "--today", D.isoformat()], cwd=tmp_path,
                       capture_output=True, text=True, env={"PYTHONPATH": str(root), "PATH": "/usr/bin:/bin"})
    assert r.returncode == 0, r.stderr
    msgs = json.loads((run / "messages.json").read_text())
    assert msgs[0]["text"].startswith("📋 PLACEMENT TEAM") and sum(1 for m in msgs if m["files"]) == 3


def test_letter_without_unicode_font(tmp_path, monkeypatch):
    import pt.cv as cv
    monkeypatch.setattr(cv, "_FONTS", ["/nonexistent.ttf"])
    monkeypatch.setattr(cv, "_BOLD", ["/nonexistent-bold.ttf"])
    run = make_run(tmp_path)
    packs = build_packs(run, MASTER)
    assert any("Cover letter" in f for p in packs for f in p["files"])
