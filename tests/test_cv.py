from pathlib import Path
import pytest
from pt.cv import unknown_terms, render_pdf

MASTER = (Path(__file__).parent / "fixtures" / "master_cv.md").read_text()


def reordered():
    lines = MASTER.splitlines()
    i = lines.index("## Technical Skills")
    j = lines.index("## Projects")
    return "\n".join(lines[:4] + lines[i:j] + lines[4:i] + lines[j:])


def test_reordered_cv_passes():
    assert unknown_terms(reordered(), MASTER) == []


def test_reworded_summary_passes():
    t = MASTER.replace("Seeking an entry-level technology or analyst role.",
                       "Eager to apply Python and SQL skills in an analyst role.")
    assert unknown_terms(t, MASTER) == []


def test_new_skill_rejected():
    bad = MASTER.replace("Java, Python, C\n", "Java, Python, C, Power BI\n")
    assert "Power BI" in unknown_terms(bad, MASTER)
    with pytest.raises(ValueError, match="Power BI"):
        render_pdf(bad, MASTER, Path("/nonexistent/x.pdf"))


def test_new_lowercase_tech_rejected():
    bad = MASTER + "\n- Built dashboards in tableau and pandas\n"
    terms = unknown_terms(bad, MASTER)
    assert "tableau" in terms and "pandas" in terms


def test_new_number_rejected():
    bad = MASTER + "\n- Improved accuracy by 40%\n"
    assert "40%" in unknown_terms(bad, MASTER)


def test_company_name_allowed_via_allow():
    t = MASTER.replace("Seeking an entry-level technology or analyst role.",
                       "Seeking the Analyst Trainee role at Deloitte.")
    assert unknown_terms(t, MASTER) != []
    assert unknown_terms(t, MASTER, allow={"Deloitte", "Analyst Trainee"}) == []


def test_pdf_written(tmp_path):
    out = render_pdf(reordered(), MASTER, tmp_path / "cv.pdf")
    assert out.read_bytes()[:4] == b"%PDF"
