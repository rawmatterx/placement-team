# Placement Team

[![tests](https://github.com/rawmatterx/placement-team/actions/workflows/tests.yml/badge.svg)](https://github.com/rawmatterx/placement-team/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A multi-agent **career and placement team** for [Claude Code](https://claude.com/claude-code), built for Indian engineering students and freshers.

Every weekday morning the team finds fresher jobs, off-campus drives (TCS, Infosys, Wipro, Cognizant, Accenture, Capgemini, …) and final-year internships. It checks your eligibility against each posting, picks the best matches, writes a **one-page tailored CV and cover letter for each**, and sends you an organised report on Telegram with an **application pack per job**: the apply link, the CV PDF and the cover-letter PDF.

**You always apply yourself.** The team never logs in, never fills forms and never sends anything to employers.

## What a daily report looks like

```
📋 PLACEMENT TEAM — Wed 2 Dec 2026
📊 SUMMARY   26 found · 26 eligible · 10 shortlisted (6 jobs/drives + 4 internships)
🚨 ACT NOW   #08 Northwind Labs — Software Testing intern · ⏳ SAT 5 DEC
💼 JOBS & DRIVES (6)   score · location · deadline · why it fits
🎓 INTERNSHIPS (4)     duration · PPO · stipend · why it fits
👀 WATCHLIST · ⏰ FOLLOW-UPS · ☑️ CHECKS BEFORE APPLYING
📎 PACK #01 … #10      apply link + "Your Name - CV - Company.pdf" + "Your Name - Cover letter - Company.pdf"
```

Reply `applied 3`, `skip 4`, `test infosys 9 dec` or `interview tcs 12 jan` and the tracker updates, follow-up reminders start, and test or interview prep sheets are written.

## The team

| Agent | Job |
|---|---|
| Placement Manager (skill) | Runs the day, keeps the tracker, sends the report |
| `pt-career-strategist` | Target roles, keywords, drive companies, cut-off watch, CV improvement proposals |
| `pt-drive-tracker` | Official careers pages of mass recruiters for open drives |
| `pt-job-scout` | Job boards and career pages for jobs and internships (never LinkedIn) |
| `pt-match-analyst` | Scores each eligible opening 0–100 with a one-line reason |
| `pt-resume-tailor` | Per-job CV: reorder and reword only, never new facts |
| `pt-outreach-writer` | Cover letters and follow-up drafts for you to send |
| `pt-test-prep-coach` | Test pattern and daily practice set when an assessment is booked |
| `pt-interview-coach` | Company brief and likely questions with answers from your real CV |

## Safety rules built in

- **No invented facts.** A fact guard checks every tailored CV and cover letter against your master CV. Any skill, tool, number or name that isn't on it blocks the file, and the report says why.
- **Eligibility from the posting only.** 10th/12th/degree cut-offs, batch and backlogs are checked against what the posting actually says, never against guesses from prep sites.
- **No LinkedIn**, no logins, no form filling, no passwords, nothing sent to employers.
- **Your files stay local** in `~/placement-team`; the only thing the team sends anywhere is the report to your own Telegram chat.

## Requirements

- [Claude Code](https://claude.com/claude-code) with web search and web fetch allowed (the scouts read job boards and careers pages).
- Python 3.9 or newer (setup creates its own virtual environment; the only packages are `fpdf2` and `pytest`).
- Optional: the Telegram channel plugin, for reports and packs on your phone. Without it, reports stay in `~/placement-team/runs/<date>/`.
- A computer that is awake at the scheduled time, if you use local scheduling.

## Install

In Claude Code:

```
/plugin marketplace add rawmatterx/placement-team
/plugin install placement-team@placement-team
```

Then say **"set up placement team"**. Setup walks you through:

1. creating `~/placement-team` and its Python environment (needs Python 3.9+);
2. loading your CV (PDF, DOCX or Markdown) as the master CV;
3. your batch, degree, location preferences, and whether you want jobs, internships or both;
4. your 10th, 12th and degree scores and backlogs;
5. optionally linking Telegram (needs the Telegram channel plugin);
6. a strategy review and CV suggestions you approve;
7. a dry run (nothing sent), then a weekday schedule.

Use `PLACEMENT_TEAM_HOME` to keep the workspace somewhere other than `~/placement-team`.

## Daily use

- **"placement team daily run"** runs the hunt now.
- **"applied 2"** (or reply on Telegram) updates the tracker.
- **"weekly placement summary"** gives your pipeline stats.
- Tune the score threshold, caps and follow-up days in `~/placement-team/profile/strategy.md` (Settings section).
- Openings with equal scores are ordered by your home city first (the `city:` line in `profile/candidate.md`), then by the nearest deadline.

## Good to know

- **Check every posting on the official site before you apply.** Deadlines, cut-offs and links change, and scouts can miss or misread a page. Each pack lists the checks to make.
- **Coverage is best-effort.** Some careers pages block automated reading or need a login; those openings may be missed or only flagged for you to check by hand.
- **Your profile is read by the model.** Everything stays on your computer except what Claude Code sends to the model while it works, and the report sent to your own Telegram chat.
- Not affiliated with, or endorsed by, any company or job board named in this project. Company names in the examples are illustrative.

## Uninstall

```
/plugin uninstall placement-team@placement-team
```

Remove any scheduled runs you created, then delete `~/placement-team` (or your `PLACEMENT_TEAM_HOME` folder) if you no longer need your tracker and packs.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q
```

The `pt` package handles the deterministic parts: the tracker, the eligibility gate, update parsing, the report, CV and letter rendering, and the fact guard. The agents (`agents/`) and skills (`skills/`) do the judgement work. See [docs/how-it-works.md](docs/how-it-works.md).

## Contributing

Issues and pull requests are welcome. Please run `pytest -q` before opening a pull request, and never commit a real CV, profile, tracker or run output: use the fictional fixtures in `tests/fixtures/`. The fact guard and the "you always apply yourself" rule are deliberate; changes that weaken them won't be merged.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## License

[MIT](LICENSE)
