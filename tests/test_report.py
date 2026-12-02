from datetime import date
from pt.model import card_from_dict
from pt.report import select, closing_soon, render

TODAY = date(2026, 12, 2)


def c(i, type="job", score=80, location="Pune", deadline=None, **kw):
    d = dict(type=type, company=f"Co{i}", role=f"Role{i}", source="naukri", link=f"https://x/{i}",
             score=score, location=location, deadline=deadline)
    d.update(kw)
    return card_from_dict(d)


def test_caps_6_and_4():
    jobs, interns = select([c(i) for i in range(10)] + [c(i, "drive") for i in range(10, 13)]
                           + [c(i, "internship") for i in range(20, 30)])
    assert len(jobs) == 6 and len(interns) == 4


def test_threshold_drops_below_65():
    jobs, _ = select([c(1, score=64), c(2, score=65)])
    assert [j.company for j in jobs] == ["Co2"]


def test_sort_score_then_home_city_then_deadline():
    cards = [c(1, score=80, deadline="2026-12-20"), c(2, score=80, location="Indore"),
             c(3, score=90), c(4, score=80, deadline="2026-12-10")]
    jobs, _ = select(cards, home_city="indore")
    assert [j.company for j in jobs] == ["Co3", "Co2", "Co4", "Co1"]


def test_no_home_city_means_no_city_preference():
    jobs, _ = select([c(1, score=80, location="Kolkata", deadline="2026-12-20"),
                      c(2, score=80, location="Pune", deadline="2026-12-10")])
    assert [j.company for j in jobs] == ["Co2", "Co1"]


def test_closing_soon():
    cards = [c(1, deadline="2026-12-05"), c(2, deadline="2026-12-06"), c(3)]
    assert [x.company for x in closing_soon(cards, TODAY)] == ["Co1"]


def test_numbering_and_index():
    md, tg, index = render(TODAY, [c(1), c(2)], [c(3, "internship", ppo=True, stipend="₹20k")], [], [])
    assert list(index) == ["1", "2", "3"] and index["3"] == c(3, "internship").id
    assert "3. Co3" in tg and "PPO" in tg and "Reply: applied 2 · skip 3 · test infosys 9 dec" in tg
    assert "Co1" in md


def test_due_shown():
    due = [dict(company="Accenture", role="ASE", next_action="follow-up", next_action_date="2026-12-02",
                applied_on="2026-11-25")]
    _, tg, _ = render(TODAY, [], [], [], due)
    assert "Accenture" in tg and "Follow-up" in tg


def test_telegram_under_4096():
    long = [c(i, role="x" * 300, reason="y" * 300) for i in range(60)]
    _, tg, index = render(TODAY, long, [], long, [])
    assert len(tg) <= 4096 and "more in report" in tg and len(index) == 60


def test_empty_day_says_no_new_matches():
    _, tg, index = render(TODAY, [], [], [], [])
    assert "No new matches" in tg and index == {}
