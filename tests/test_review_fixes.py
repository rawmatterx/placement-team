"""Tests for findings from the final whole-branch review."""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from pt.cv import unknown_terms, render_pdf, page_count
from pt.model import card_from_dict
from pt.settings import load_settings
from pt.tracker import load
from pt.updates import Update, apply_update, mark_followups_reported, due_actions

FIX = Path(__file__).parent / "fixtures"
MASTER = (FIX / "master_cv.md").read_text()
FULL = (FIX / "master_full.md").read_text()
ROOT = Path(__file__).resolve().parents[1]


# Important 1: invented skills at line start / after a colon
@pytest.mark.parametrize("line,term", [
    ("- **Programming Languages:** Go, Java, C", "Go"),
    ("- Excel dashboards for client reporting", "Excel"),
    ("- Swift and Java development", "Swift"),
    ("- Built the weather app with redux and nextjs", "redux"),
    ("- Led a team of five developers and won a hackathon", "five"),
    ("- Led a team of five developers and won a hackathon", "hackathon"),
])
def test_guard_catches_line_initial_inventions(line, term):
    assert term in unknown_terms(MASTER + "\n" + line + "\n", MASTER)


# Important 2: legitimate tailoring must pass
@pytest.mark.parametrize("text", [
    MASTER + "\n- Quick to react to feedback and keen to learn.\n",
    MASTER.replace("Jul 2024 – Nov 2024", "July 2024 – November 2024"),
    MASTER.replace("## Professional Summary", "## Career Objective"),
    MASTER + "\n- Data-driven, detail-oriented and dependable team player.\n",
])
def test_guard_allows_legit_tailoring(text):
    assert unknown_terms(text, MASTER) == []


def test_full_master_passes_and_fits_one_page(tmp_path):
    assert unknown_terms(FULL, FULL) == []
    out = render_pdf(FULL, FULL, tmp_path / "cv.pdf")
    assert page_count(out) == 1


# Important 3: settings from strategy.md
def test_load_settings(tmp_path):
    p = tmp_path / "strategy.md"
    p.write_text("## Settings\n- threshold: 70\n- job_cap: 5\nintern_cap: 3\nfollow_up_days: 10\n")
    assert load_settings(p) == dict(threshold=70, job_cap=5, intern_cap=3, follow_up_days=10)
    assert load_settings(tmp_path / "none.md") == dict(threshold=65, job_cap=6, intern_cap=4, follow_up_days=7)


def test_applied_uses_follow_up_days():
    rows = [dict(id="a", company="TCS", role="NQT", status="shortlisted", applied_on="",
                 next_action="", next_action_date="", notes="")]
    apply_update(rows, Update("applied", 1), {"1": "a"}, date(2026, 12, 2), follow_up_days=10)
    assert rows[0]["next_action_date"] == "2026-12-12"


# Important 4: follow-ups do not repeat forever
def test_followup_reported_moves_then_stops():
    today = date(2026, 12, 9)
    rows = [dict(id="a", company="TCS", role="NQT", status="applied", applied_on="2026-12-02",
                 next_action="follow-up", next_action_date="2026-12-09", notes="")]
    mark_followups_reported(rows, due_actions(rows, today), today, 7)
    assert rows[0]["next_action_date"] == "2026-12-16" and due_actions(rows, today) == []
    later = date(2026, 12, 16)
    mark_followups_reported(rows, due_actions(rows, later), later, 7)
    assert rows[0]["next_action"] == "" and due_actions(rows, date(2027, 1, 30)) == []


# Important 5: malformed cards don't crash ingest
def test_card_coercion():
    c = card_from_dict(dict(type="Job", company="A", role="B", source="s", link="l",
                            deadline="15 Dec 2026", min_pct="60%", duration_months="6 months"))
    assert (c.type, c.deadline, c.min_pct, c.duration_months) == ("job", date(2026, 12, 15), 60.0, 6)
    c = card_from_dict(dict(type="job", company="A", role="B", source="s", link="l", deadline="Not stated"))
    assert c.deadline is None


def _run(cwd, *args):
    return subprocess.run([sys.executable, "-m", "pt", *args], cwd=cwd, capture_output=True, text=True,
                          env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"})


def test_ingest_survives_malformed_card(tmp_path):
    raw = tmp_path / "runs" / "2026-12-02" / "raw"
    raw.mkdir(parents=True)
    (raw / "jobs.json").write_text(json.dumps([
        dict(type="job", role="No company", source="s", link="l"),
        dict(type="internship-ish", company="X", role="Y", source="s", link="l"),
        dict(type="job", company="Good", role="Analyst", source="s", link="https://ok/1"),
    ]))
    r = _run(tmp_path, "ingest", "--today", "2026-12-02")
    assert r.returncode == 0, r.stderr
    rej = json.loads((tmp_path / "runs/2026-12-02/rejected.json").read_text())
    assert len(rej) == 2 and all(x["reason"].startswith("malformed") for x in rej)
    assert len(json.loads((tmp_path / "runs/2026-12-02/candidates.json").read_text())) == 1


# Important 6: an empty newer report doesn't break "applied N"
def test_update_uses_latest_nonempty_index(tmp_path):
    for d, idx in (("2026-12-01", {"1": "a"}), ("2026-12-02", {})):
        (tmp_path / "runs" / d).mkdir(parents=True)
        (tmp_path / "runs" / d / "index.json").write_text(json.dumps(idx))
    (tmp_path / "tracker.csv").write_text(
        "id,type,company,role,source,link,found,deadline,score,status,applied_on,next_action,next_action_date,notes\n"
        "a,drive,TCS,NQT,s,l,2026-12-01,,90,shortlisted,,,,\n")
    r = _run(tmp_path, "update", "applied 1", "--today", "2026-12-02")
    assert r.returncode == 0 and "TCS" in r.stdout


# Re-graded Important: tracker saved by Excel has a BOM
def test_load_handles_bom(tmp_path):
    p = tmp_path / "t.csv"
    p.write_bytes("﻿id,company\na,TCS\n".encode("utf-8"))
    assert load(p)[0]["id"] == "a"
