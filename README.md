# Placement Team

A multi-agent **career and placement team** for [Claude Code](https://claude.com/claude-code), built for Indian engineering students and freshers.

Every weekday morning the team finds fresher jobs, off-campus drives (TCS, Infosys, Wipro, Cognizant, Accenture, Capgemini, …) and final-year internships. It checks your eligibility against each posting, picks the best matches, writes a **one-page tailored CV and cover letter for each**, and sends you an organised report on Telegram with an **application pack per job**: the apply link, the CV PDF and the cover-letter PDF.

**You always apply yourself.** The team never logs in, never fills forms and never sends anything to employers.

## What a daily report looks like

```
📋 PLACEMENT TEAM — Wed 2 Dec 2026
📊 SUMMARY   26 found · 26 eligible · 10 shortlisted (6 jobs/drives + 4 internships)
🚨 ACT NOW   #08 Rolls-Royce — Software Testing intern · ⏳ SAT 5 DEC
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
- **Your data stays local** in `~/placement-team`; only the report goes to your own Telegram chat.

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

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q
```

The `pt` package handles the deterministic parts: the tracker, the eligibility gate, update parsing, the report, CV and letter rendering, and the fact guard. The agents (`agents/`) and skills (`skills/`) do the judgement work. See [docs/how-it-works.md](docs/how-it-works.md).

## License

MIT
