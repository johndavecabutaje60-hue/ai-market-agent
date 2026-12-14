# Workflow: Weekly Competitor Watch

## Objective
Every Monday, produce one report for PRIME Auto Detailing that covers:
- **A. Price & promo changes** at tracked Quezon City competitors since last week
- **B. New shops, promos and news** in the Quezon City detailing market this week

The report goes to Google Drive and is emailed to the owner. This workflow builds on
`workflows/research.md`. Its business profile, rules, report format and quirks all apply here.

## How it runs
Windows Task Scheduler (task **"PRIME Weekly Watch"**) starts `tools/run_weekly.ps1` every
**Monday at 6:00 AM**. The work is split:

| Who | Does what |
|---|---|
| `run_weekly.ps1` (deterministic) | Loads last week's Sheet → `last_week.csv`; runs the agent; publishes Doc + Sheet; emails; alerts on failure |
| Agent (`claude -p`) | Research only: reads `last_week.csv`, searches, writes `notes.md`, `report.md`, `table.csv` |

**Why the agent gets no shell:** it reads untrusted web pages while nobody is watching, so it
may only search, fetch pages (built-in WebFetch) and write inside today's folder
`.tmp/research/weekly-watch-<date>/`. (Learned 2026-12-15: headless permission rules can't be
scoped to `.venv\Scripts\python.exe tools\*` on PowerShell; only "all PowerShell" matched.)

**The run is unattended: never ask questions.** If something blocks you, finish what you can and
explain it under "Open questions".

Log: `.tmp/logs/weekly-<date>.log`. Manual run:
`powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_weekly.ps1`

## Agent steps (scheduled run)
1. **Read** `last_week.csv` in today's folder. If its header says "Top Detailers in Quezon City",
   this is the **first (baseline) run**: there are no previous Weekly Watch values to compare against.
   The tracked competitors are the shops in that table (skip the PRIME row).
2. **Part A, price & promo check** (budget: about 8 searches). For each tracked competitor,
   search for current prices, packages and promos, and read pages with WebFetch. Append findings
   with sources to `notes.md`. Compare with last week's values.
3. **Part B, market scan** (budget: about 7 searches). Search for new detailing shops, promos,
   openings and news in Quezon City from the past 7–14 days. If a new shop is real and relevant
   (apply the fake/lead-gen checks in research.md), add it to the table as a tracked competitor.
4. **Write `report.md`** using the research.md format, with these adjustments:
   - **Answer:** "This week in 2–3 sentences": the most important change or "no significant changes".
   - Under Key findings, use two subsections: **Price & promo changes** and **New shops & market news**.
   - Keep the `**Answer:**`, `## Recommendation…` and `## Confidence…` headings exactly (the email tool needs them).
5. **Write `table.csv`** with these columns:
   `Shop,Address (Quezon City),Full detail price (PHP),Ceramic coating price (PHP),Current promo,Change vs last week,Last checked,Source`
   Carry every tracked shop forward, even with no new info. In that case write "No new info" and
   keep last week's values.

## Manual (interactive) run
If the owner asks for a Weekly Watch in chat, follow the same steps. Load last week with
`tools/get_latest_sheet.py --prefix "Weekly Watch"`, then publish and email as in research.md, using the titles
"Weekly Watch <date>" / "Weekly Watch <date> - table" so the scheduled runs can find them.

## Edge cases
- **Google auth fails** (expired or revoked token): the runner can't fix it. It emails an alert,
  or shows a Windows pop-up if email is also broken. The owner must re-run `tools/google_auth.py`.
- **Search budget:** stop at about 15 searches total. Unchecked shops become "No new info".
- **A price exists only in an old source** (over 12 months): don't report it as a change.
  Flag it as possibly outdated.
