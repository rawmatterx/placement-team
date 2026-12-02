import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAY = "2026-12-02"


def run(cwd, *args):
    return subprocess.run([sys.executable, "-m", "pt", *args, "--today", DAY], cwd=cwd,
                          capture_output=True, text=True,
                          env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"})


def test_end_to_end_tmpdir(tmp_path):
    raw = tmp_path / "runs" / DAY / "raw"
    raw.mkdir(parents=True)
    (tmp_path / "profile").mkdir()
    (tmp_path / "profile" / "eligibility.md").write_text("pct_10: 85\npct_12: 78\npct_btech: 7.0\nactive_backlogs: 0\n")
    shutil.copy(ROOT / "tests/fixtures/master_cv.md", tmp_path / "profile" / "master_cv.md")
    (raw / "jobs.json").write_text(json.dumps([dict(type="job", company="Acme", role="Analyst",
                                                    source="linkedin", link="https://linkedin.com/jobs/1")]))
    (raw / "drives.json").write_text(json.dumps([dict(type="drive", company="TCS", role="Ninja NQT 2027",
                                                      source="tcs.com", link="https://nextstep.tcs.com",
                                                      deadline="2026-12-20")]))
    r = run(tmp_path, "ingest")
    assert r.returncode == 0, r.stderr
    cands = json.loads((tmp_path / "runs" / DAY / "candidates.json").read_text())
    assert [c["company"] for c in cands] == ["TCS"]
    rej = json.loads((tmp_path / "runs" / DAY / "rejected.json").read_text())
    assert rej[0]["reason"] == "linkedin excluded"

    cands[0].update(score=90, reason="mass drive, CSE eligible")
    (tmp_path / "runs" / DAY / "scored.json").write_text(json.dumps(cands))
    r = run(tmp_path, "finalize")
    assert r.returncode == 0, r.stderr
    assert "TCS" in (tmp_path / "runs" / DAY / "telegram.txt").read_text()

    r = run(tmp_path, "update", "applied 1")
    assert r.returncode == 0 and "Applied" in r.stdout
    assert "applied" in (tmp_path / "tracker.csv").read_text()

    r = run(tmp_path, "update", "blah")
    assert r.returncode == 1 and "Didn't understand" in r.stdout

    r = run(tmp_path, "due")
    assert json.loads(r.stdout) == []

    md = tmp_path / "cv.md"
    md.write_text((tmp_path / "profile" / "master_cv.md").read_text())
    r = run(tmp_path, "cv", cands[0]["id"], str(md))
    assert r.returncode == 0, r.stderr
    assert list((tmp_path / "runs" / DAY / "cvs").glob("*.pdf"))

    r = run(tmp_path, "ingest")  # re-run same day is idempotent (crash recovery)
    assert [c["company"] for c in json.loads((tmp_path / "runs" / DAY / "candidates.json").read_text())] == ["TCS"]
    nxt = tmp_path / "runs" / "2026-12-03" / "raw"
    nxt.mkdir(parents=True)
    shutil.copy(raw / "drives.json", nxt / "drives.json")
    r = subprocess.run([sys.executable, "-m", "pt", "ingest", "--today", "2026-12-03"], cwd=tmp_path,
                       capture_output=True, text=True, env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin"})
    assert r.returncode == 0, r.stderr
    assert json.loads((tmp_path / "runs" / "2026-12-03" / "candidates.json").read_text()) == []


def test_home_city_read_from_candidate_profile(tmp_path, monkeypatch):
    from pt import __main__ as cli
    monkeypatch.chdir(tmp_path)
    assert cli._home_city() == ""
    (tmp_path / "profile").mkdir()
    (tmp_path / "profile" / "candidate.md").write_text("name: Test User\n- city: Indore \nbatch: 2027\n")
    assert cli._home_city() == "Indore"
