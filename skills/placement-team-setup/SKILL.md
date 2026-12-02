---
name: placement-team-setup
description: First-time setup for the Placement Team job-hunt plugin. Creates the workspace, Python environment and the candidate's profile (master CV, eligibility scores, preferences), optionally links Telegram, runs the career strategist and a dry run, then schedules the daily run. Use when the user says "set up placement team", "placement team setup", "configure my job hunt", or the placement-team skill reports that setup is missing.
---

# Placement Team setup

Walk the user through these steps in order. Ask one thing at a time, confirm what you wrote, and never invent profile facts.

**Locations:** plugin root P = two folders above this skill's base directory. Workspace W = `$PLACEMENT_TEAM_HOME` or `~/placement-team` (ask once if they want another folder). CLI = `PYTHONPATH="P" "W/.venv/bin/python" -m pt`.

1. **Workspace.** Create `W/profile/` and `W/runs/`. Create the environment: `python3 -m venv W/.venv && W/.venv/bin/pip install -r P/requirements.txt` (Python 3.9+). Check with `CLI --help`.
2. **CV.** Ask for the path to the CV (PDF, DOCX or Markdown). Read the whole file. Copy the original to `W/profile/` and transcribe it **verbatim** into `W/profile/master_cv.md` in this shape: `# NAME`, one or two contact/headline lines, then `## Section` headings with `- ` bullets and `**bold**` sub-headings. Show the user the result and fix anything they correct. This file is the only source of facts for every CV and letter the team writes.
3. **Candidate.** Ask, then write `W/profile/candidate.md` as `key: value` lines plus a short paragraph:
   `name`, `degree` (e.g. B.Tech CSE), `batch` (graduation year), `city`, `locations` (e.g. pan-India + remote), `looking_for` (full-time / internships / both), `internship_window` (e.g. 2027-01 to 2027-07), `timezone` (default Asia/Kolkata), and anything to avoid.
4. **Eligibility.** Ask for 10th %, 12th %, degree CGPA or %, and active backlogs. Write `W/profile/eligibility.md`:
   ```
   batch: 2027
   degree: B.Tech CSE
   pct_10: 88
   pct_12: 76
   pct_btech: 8.1 CGPA
   active_backlogs: 0
   intern_latest_start: 2027-07-31
   ```
   Explain that drive cut-offs apply to the exact mark-sheet figure, and that only cut-offs printed on a posting are used (never guesses from guides).
5. **Telegram (optional).** Reports and application packs can go to the user's own Telegram chat if the Telegram channel plugin is installed and configured. Ask the user to send any message to their bot; take the chat id from that message (or from the channel's allowlist if it has exactly one user) and write it alone to `W/profile/telegram.txt`. Send a short test message and ask the user to confirm it arrived. Without Telegram, reports stay in `W/runs/<date>/` and a push notification points to them.
6. **Strategy.** Run `touch W/profile/dry_run`. Dispatch `pt-career-strategist` (tell it W). Show the user `profile/strategy.md` highlights and the proposed CV edits in `profile/master_cv_proposed.md`. Copy edits into `master_cv.md` only after the user approves them (strip the `<!-- why -->` comments and the "Gaps to close" section; save gaps to `profile/gaps_to_close.md`).
7. **Dry run.** Run the placement-team skill's daily run. Nothing is sent while `profile/dry_run` exists. Show the user the summary and the packs in `W/runs/<date>/pack/`. A second dry run on another day checks that openings are not repeated.
8. **Go live.** When the user is happy: `rm W/profile/dry_run`, then offer to schedule "placement team daily run" on weekdays (e.g. 07:30 local time), a weekly summary on Sundays, and a monthly strategy refresh, using whatever scheduler this Claude Code environment offers (desktop scheduled tasks or `/schedule`). Remind the user that the computer must be awake for local schedules.
