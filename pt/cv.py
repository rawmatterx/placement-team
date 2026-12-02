"""Tailored CV rendering with a fact guard: nothing may appear that the master CV doesn't contain."""
import re
from pathlib import Path
from typing import AbstractSet, List, Set

from fpdf import FPDF

_DICT = Path("/usr/share/dict/words")
_ENGLISH: Set[str] = set(w.lower() for w in _DICT.read_text().split()) if _DICT.exists() else set()
# Lowercase tech terms a tailor might slip in; checked as whole words/phrases (case-insensitive).
# Words that are also everyday verbs/nouns (react, spark, swift, excel...) live in CAP_TECH instead.
TECH_TERMS = """power bi|powerbi|tableau|ms excel|microsoft excel|advanced excel|pandas|numpy|matplotlib|seaborn|
scikit-learn|sklearn|tensorflow|pytorch|keras|reactjs|angular|node.js|nodejs|javascript|typescript|css|
django|flask|spring boot|fastapi|aws|azure|gcp|google cloud|docker|kubernetes|git|github|gitlab|linux|mongodb|mysql|
postgresql|postgres|pyspark|hadoop|kafka|jenkins|figma|c\\+\\+|c#|\\.net|php|kotlin|golang|scala|
ruby on rails|html5|bootstrap|tailwind|firebase|sql server|nosql|etl|looker|snowflake|databricks|airflow|selenium|
jira|devops|machine learning|deep learning|nlp|llm|langchain|opencv|salesforce|sap|tally|dax|vba|bigquery|
redshift|terraform|ansible|data structures|algorithms|dsa|oop|rest api|android|flutter|redux|nextjs|next.js""".replace("\n", "")
# Capitalised tool names that are also English words: always checked, even at the start of a line.
CAP_TECH = {"Go", "Excel", "Swift", "Rust", "Ruby", "Express", "Spring", "React", "Spark", "Unity", "Oracle",
            "Vue", "Node", "Flask", "Django", "Angular", "Pandas", "Tableau", "Kotlin", "Scala", "Power", "Looker",
            "Docker", "Jenkins", "Linux", "Git", "Figma", "Jira", "Tally", "Selenium", "Airflow", "Snowflake"}
_NUMBER_WORDS = {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
                 "fifteen", "twenty", "thirty", "fifty", "hundred", "thousand", "dozen"}
_MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}
_TECH_RE = re.compile(rf"(?<![\w.+#])({TECH_TERMS})(?![\w+#])", re.I)
_NUM_RE = re.compile(r"\d+(?:[.,]\d+)*%?")
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9&.+#'-]*")


def _plain(md: str) -> str:
    return re.sub(r"[*_`#>|]", " ", md)


def facts(master_md: str) -> Set[str]:
    text = _plain(master_md)
    words = {w.lower().strip(".'-") for w in _WORD_RE.findall(text)}
    parts = {p for w in words for p in w.split("-") if p}
    return words | parts | set(_NUM_RE.findall(text))


def _is_english(word: str) -> bool:
    w = word.lower()
    if w in _MONTHS:
        return True
    return any(v in _ENGLISH for v in (w, w[:-1], w[:-2], w[:-3], w[:-3] + "e", w[:-2] + "e", w[:-3] + "y"))


def unknown_terms(tailored_md: str, master_md: str, allow: AbstractSet[str] = frozenset()) -> List[str]:
    """Terms in the tailored CV that the master CV does not support (empty list = safe to render)."""
    known = facts(master_md) | {w.lower() for a in allow for w in _WORD_RE.findall(a)} \
        | {n for a in allow for n in _NUM_RE.findall(a)}
    master_low = _plain(master_md).lower() + " " + " ".join(allow).lower()
    out: List[str] = []

    def add(term: str) -> None:
        if term not in out:
            out.append(term)

    for raw in tailored_md.splitlines():
        heading = raw.lstrip().startswith("#")
        line = _plain(raw)
        for n in _NUM_RE.findall(line):
            if n not in known:
                add(n)
        for m in _TECH_RE.finditer(line):
            if not re.search(rf"(?<![\w.+#]){re.escape(m.group(1).lower())}(?![\w+#])", master_low):
                add(m.group(1))
        phrase: List[str] = []
        for m in _WORD_RE.finditer(line):
            w = m.group().strip(".'-")
            low = w.lower()
            prev = line[:m.start()].rstrip()
            initial = heading or not prev or prev[-1] in ".!?-–•"
            if low in known or not w:
                bad = False
            elif w in CAP_TECH or (w[:1].isupper() and len(w) > 1 and w[1:].isupper()):
                bad = True  # tool names and acronyms (BI, AWS) must be in the master
            elif low in _NUMBER_WORDS:
                bad = True
            elif w[:1].isupper():
                english = all(_is_english(p) for p in low.split("-") if p)
                bad = not (initial and english) and low not in _MONTHS
            else:  # lowercase: every hyphen part must be ordinary English or in the master
                bad = any(p and p not in known and not _is_english(p) for p in low.split("-"))
            if bad:
                phrase.append(w)
            elif phrase:
                add(" ".join(phrase)); phrase = []
        if phrase:
            add(" ".join(phrase))
    return out


_FONTS = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
          "C:/Windows/Fonts/arial.ttf"]
_BOLD = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "C:/Windows/Fonts/arialbd.ttf"]
NAVY = (31, 56, 100)


def _pdf() -> FPDF:
    pdf = FPDF(format="A4")
    pdf.set_margins(16, 14, 16)
    pdf.set_auto_page_break(True, 12)
    reg = next((f for f in _FONTS if Path(f).exists()), None)
    bold = next((f for f in _BOLD if Path(f).exists()), None)
    if reg and bold and _FONTS.index(reg) == _BOLD.index(bold):
        pdf.add_font("cv", "", reg)
        pdf.add_font("cv", "B", bold)
        pdf.set_font("cv", size=10)
    else:
        pdf.set_font("helvetica", size=10)
    pdf.add_page()
    return pdf


def _safe(pdf: FPDF, text: str) -> str:
    if pdf.font_family == "cv":
        return text
    table = {"–": "-", "—": "-", "•": "-", "’": "'", "“": '"', "”": '"', "₹": "Rs "}
    return "".join(table.get(ch, ch) for ch in text).encode("latin-1", "replace").decode("latin-1")


def page_count(pdf_path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", Path(pdf_path).read_bytes()))


# (font size, line height, gap) tried in order until the CV fits on one page
_SIZES = [(10, 5.0, 1.5), (9.5, 4.6, 1.0), (9, 4.3, 0.8), (8.5, 4.0, 0.5)]


def render_pdf(tailored_md: str, master_md: str, out: Path, allow: AbstractSet[str] = frozenset()) -> Path:
    bad = unknown_terms(tailored_md, master_md, allow)
    if bad:
        raise ValueError("CV contains facts not in master: " + ", ".join(bad))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for size, lh, gap in _SIZES:
        pdf = _layout(tailored_md, size, lh, gap)
        pdf.output(str(out))
        if pdf.pages_count == 1:
            break
    return out


def _layout(tailored_md: str, size: float, lh: float, gap: float) -> FPDF:
    pdf = _pdf()
    fam = pdf.font_family
    width = pdf.w - pdf.l_margin - pdf.r_margin
    in_header = True
    for raw in tailored_md.splitlines():
        line = _safe(pdf, raw.rstrip())
        if not line.strip():
            pdf.ln(gap)
            continue
        if line.startswith("# "):
            pdf.set_font(fam, "B", 20); pdf.set_text_color(*NAVY)
            pdf.cell(0, 10, line[2:].strip(), align="C", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
        elif line.startswith("## "):
            in_header = False
            pdf.ln(gap + 0.5); pdf.set_font(fam, "B", size + 2); pdf.set_text_color(*NAVY)
            pdf.cell(0, 6, line[3:].strip().upper(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_draw_color(*NAVY); pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + width, pdf.get_y())
            pdf.set_text_color(0, 0, 0); pdf.ln(1)
        elif in_header:
            pdf.set_font(fam, "", size)
            pdf.multi_cell(0, lh, line, align="C", markdown=True, new_x="LMARGIN", new_y="NEXT")
        elif line.lstrip().startswith("- "):
            pdf.set_font(fam, "", size)
            pdf.cell(5, lh, "•" if fam == "cv" else "-")
            pdf.multi_cell(width - 5, lh, line.lstrip()[2:], markdown=True, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(fam, "", size)
            pdf.multi_cell(0, lh, line, markdown=True, new_x="LMARGIN", new_y="NEXT")
    return pdf


_LETTER_WORDS = {"Dear", "Hiring", "Team", "Manager", "Recruiter", "Regards", "Sincerely", "Thank", "Thanks",
                 "Kind", "Best", "Yours", "I", "I'm", "I've", "I'd", "Mr", "Ms", "Sir", "Madam"}


def letter_unknown_terms(body: str, master_md: str, allow: AbstractSet[str] = frozenset()) -> List[str]:
    """Fact guard for cover letters: tools, tech terms, digits and proper nouns must come from the master.
    Ordinary prose (lowercase words, spelled-out counts like 'two applications') is allowed."""
    allow = set(allow) | _LETTER_WORDS
    terms = unknown_terms(body, master_md, allow)
    return [t for t in terms if not (t.islower() and t not in TECH_LOWER and not _TECH_RE.fullmatch(t))]


TECH_LOWER = {t.replace("\\", "") for t in TECH_TERMS.split("|")}
