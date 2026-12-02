from datetime import date
from pt.model import card_from_dict
from pt.eligibility import Eligibility, gate, load_eligibility

TODAY = date(2026, 12, 2)
E = Eligibility(pct_10=85, pct_12=78, pct_btech=65, active_backlogs=0)


def card(**kw):
    base = dict(type="job", company="Acme", role="Analyst", source="naukri", link="https://naukri.com/x")
    base.update(kw)
    return card_from_dict(base)


def test_linkedin_rejected():
    assert gate(card(link="https://in.linkedin.com/jobs/view/1"), E, TODAY) == (False, "linkedin excluded")


def test_lnkd_in_rejected():
    assert gate(card(link="https://lnkd.in/abc"), E, TODAY)[0] is False
    assert gate(card(source="LinkedIn"), E, TODAY)[0] is False


def test_past_deadline_expired():
    assert gate(card(deadline="2026-12-01"), E, TODAY) == (False, "expired")


def test_missing_deadline_flagged():
    c = card()
    assert gate(c, E, TODAY)[0] is True and "no-deadline" in c.flags


def test_batch_2026_rejected():
    assert gate(card(batch="2025, 2026"), E, TODAY)[0] is False
    assert gate(card(batch="2026/2027"), E, TODAY)[0] is True


def test_cutoff_above_scores_rejected():
    assert gate(card(min_pct=70), E, TODAY)[0] is False
    assert gate(card(min_pct=60), E, TODAY)[0] is True


def test_unknown_scores_do_not_reject():
    c = card(min_pct=70)
    assert gate(c, Eligibility(), TODAY)[0] is True and "check-cutoff" in c.flags


def test_drive_without_cutoff_passes_with_flag():
    c = card(type="drive", deadline="2026-12-20")
    assert gate(c, E, TODAY)[0] is True and "check-cutoff" in c.flags


def test_backlog_rule():
    e = Eligibility(pct_btech=70, active_backlogs=1)
    assert gate(card(backlogs_allowed=False), e, TODAY)[0] is False
    assert gate(card(backlogs_allowed=True), e, TODAY)[0] is True


def test_internship_starting_aug_2027_rejected():
    assert gate(card(type="internship", start="2027-08-01"), E, TODAY)[0] is False
    assert gate(card(type="internship", start="2027-01-05"), E, TODAY)[0] is True
    assert gate(card(type="internship", start="Immediate"), E, TODAY)[0] is True


def test_load_eligibility(tmp_path):
    p = tmp_path / "eligibility.md"
    p.write_text("# Eligibility\npct_10: 85\npct_12: 78.5\npct_btech: 7.2 CGPA\nactive_backlogs: 0\n")
    e = load_eligibility(p)
    assert (e.pct_10, e.pct_12, e.pct_btech, e.active_backlogs) == (85, 78.5, 72.0, 0)


def test_intern_window_configurable(tmp_path):
    p = tmp_path / "eligibility.md"
    p.write_text("batch: 2028\nintern_latest_start: 2028-06-30\npct_10: 80\n")
    e = load_eligibility(p)
    assert e.batch == "2028"
    assert gate(card(type="internship", start="2028-07-01"), e, TODAY)[0] is False
    assert gate(card(batch="2027"), e, TODAY)[0] is False
