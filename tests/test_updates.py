from datetime import date
import pytest
from pt.updates import Update, parse_update, apply_update, due_actions

TODAY = date(2026, 12, 2)


def rows():
    return [
        dict(id="a1", type="drive", company="TCS", role="Ninja NQT 2027", status="shortlisted",
             applied_on="", next_action="", next_action_date="", notes=""),
        dict(id="b2", type="job", company="Infosys", role="Systems Engineer", status="applied",
             applied_on="2026-11-20", next_action="follow-up", next_action_date="2026-11-27", notes=""),
        dict(id="c3", type="job", company="Infosys", role="Power Programmer", status="applied",
             applied_on="2026-11-30", next_action="follow-up", next_action_date="2026-12-07", notes=""),
    ]


INDEX = {"1": "a1", "2": "b2"}


def test_parse_applied():
    assert parse_update("Applied 2", TODAY) == Update("applied", 2)


def test_parse_test_date_rolls_to_next_year():
    u = parse_update("test infosys 2 jan", date(2026, 12, 30))
    assert (u.verb, u.company, u.when) == ("test", "infosys", date(2027, 1, 2))


def test_parse_multiword_company():
    u = parse_update("interview tech mahindra 9 dec", TODAY)
    assert (u.company, u.when) == ("tech mahindra", date(2026, 12, 9))


def test_parse_garbage_raises():
    with pytest.raises(ValueError):
        parse_update("hello there", TODAY)


def test_applied_sets_followup_7_days():
    r = rows()
    msg = apply_update(r, Update("applied", 1), INDEX, TODAY)
    assert r[0]["status"] == "applied" and r[0]["applied_on"] == "2026-12-02"
    assert r[0]["next_action_date"] == "2026-12-09" and "TCS" in msg


def test_skip_sets_status():
    r = rows()
    apply_update(r, Update("skip", 1), INDEX, TODAY)
    assert r[0]["status"] == "skipped"


def test_out_of_range_number_leaves_rows_unchanged():
    r = rows()
    msg = apply_update(r, Update("applied", 9), INDEX, TODAY)
    assert "No item 9" in msg and r == rows()


def test_ambiguous_company_lists_matches():
    r = rows()
    msg = apply_update(r, Update("test", None, "infosys", date(2026, 12, 9)), INDEX, TODAY)
    assert "Systems Engineer" in msg and "Power Programmer" in msg and r == rows()


def test_test_update_sets_next_action():
    r = rows()[:2]
    apply_update(r, Update("test", None, "infosys", date(2026, 12, 9)), INDEX, TODAY)
    assert (r[1]["status"], r[1]["next_action"], r[1]["next_action_date"]) == ("test", "test", "2026-12-09")


def test_due_actions_followup_and_upcoming_test():
    r = rows()
    r[0].update(status="test", next_action="test", next_action_date="2026-12-04")
    due = due_actions(r, TODAY)
    assert {d["id"] for d in due} == {"a1", "b2"}
