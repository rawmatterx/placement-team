from datetime import date
from pt.model import Card, make_id, card_from_dict
from pt.tracker import TRACKER_COLUMNS, load, save, ingest


def test_make_id_normalises():
    assert make_id("Tata Consultancy Services Ltd.", "Ninja – NQT 2027", "drive") == \
        make_id("tata consultancy services", "ninja nqt 2027", "drive")


def _card(link, **kw):
    return card_from_dict(dict(type="drive", company="TCS", role="Ninja NQT 2027",
                               source="naukri", link=link, **kw))


def test_ingest_dedupes_across_boards():
    rows, new = ingest([], [_card("https://naukri.com/a"), _card("https://foundit.in/b")], date(2026, 12, 2))
    assert len(rows) == 1 and len(new) == 1


def test_ingest_skips_existing_rows():
    rows, _ = ingest([], [_card("a")], date(2026, 12, 2))
    rows, new = ingest(rows, [_card("b")], date(2026, 12, 3))
    assert len(rows) == 1 and new == []


def test_ingest_new_rows_status_found():
    rows, _ = ingest([], [_card("a", deadline="2026-12-20")], date(2026, 12, 2))
    assert rows[0]["status"] == "found" and rows[0]["found"] == "2026-12-02"
    assert rows[0]["deadline"] == "2026-12-20"


def test_load_save_roundtrip(tmp_path):
    rows, _ = ingest([], [_card("a")], date(2026, 12, 2))
    p = tmp_path / "tracker.csv"
    save(p, rows)
    assert p.read_text().splitlines()[0].split(",") == TRACKER_COLUMNS
    assert load(p) == rows
    assert load(tmp_path / "missing.csv") == []
