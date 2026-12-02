# How it works

## Daily run

1. **Scout** (parallel): `pt-drive-tracker` checks mass recruiters' official careers pages; `pt-job-scout` checks job boards and career pages. Both write cards to `runs/<date>/raw/*.json`. If an official drive page blocks automated reading, the Manager reads it read-only in a browser where one is available.
2. `pt due`: follow-ups, tests and interviews due now, read before finalize.
3. `pt ingest`: the eligibility gate (LinkedIn excluded, expired, wrong batch, cut-offs printed on the posting, backlogs, internship start after the window). It deduplicates against `tracker.csv`. A same-day re-run is safe.
4. `pt-match-analyst`: scores eligible cards 0–100 (weights in `profile/strategy.md`).
5. `pt finalize`: picks the shortlist (default: score ≥ 65, up to 6 jobs/drives + 4 internships), numbers it, and updates the tracker.
6. `pt-resume-tailor` and `pt-outreach-writer`: a CV and cover letter per shortlisted card, plus follow-up drafts. Coaches run for booked tests and interviews.
7. `pt package`: application packs and the sectioned report (`runs/<date>/messages.json`), then sent to Telegram in order. Nothing is sent while `profile/dry_run` exists.

## Workspace layout

```
~/placement-team/
  profile/   master_cv.md (only source of facts), candidate.md, eligibility.md,
             strategy.md, telegram.txt, dry_run (flag)
  tracker.csv          one row per opening: found → shortlisted → applied → test → interview → offer
  runs/<date>/         raw/, candidates.json, scored.json, index.json, cvs/, drafts/, pack/, messages.json, report.md
```

## Card format (what scouts write)

```json
{"type": "job|drive|internship", "company": "", "role": "", "source": "", "link": "",
 "location": "", "deadline": "YYYY-MM-DD or null", "batch": "", "degree_req": "",
 "min_pct": 60, "backlogs_allowed": false, "stipend": "", "ppo": true, "duration_months": 6,
 "start": "", "contact_email": "", "notes": ""}
```

Malformed cards are set aside in `rejected.json` with a reason instead of stopping the run.

## Fact guard

`pt.cv.unknown_terms` and `letter_unknown_terms` flag numbers, capitalised names, acronyms and tool names (React, Power BI, Excel, …) in a tailored CV or letter that don't appear in `master_cv.md`, the company or the role. A flagged CV is not rendered; a flagged cover letter is left out of the pack, with the reason shown. The guard cannot catch an invented claim built only from words already on the CV, so the agents are also told never to make one.
