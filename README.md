<p align="center">
  <img src="detailing-logo.png" width="120" alt="PRIME Auto Detailing logo">
</p>

<h1 align="center">AI Market Research Agent</h1>

<p align="center">
  An AI agent that researches a local business's competitors, publishes reports to Google Drive,
  emails the owner a summary, and runs on its own every Monday.
</p>

---

## What it does

Ask a business question, for example *"Who are the top detailers in Quezon City and what do they charge?"*, and the agent will:

1. **Research it on the web.** It searches, reads the actual pages, and cross-checks numbers across sources.
2. **Filter out bad sources.** It drops lead-generation sites, template websites and placeholder addresses instead of reporting them as competitors.
3. **Write a report** with an answer, sourced findings, a competitor/price table, recommendations, a confidence rating and open questions.
4. **Publish it** as a **Google Doc** (with the business logo) and a **Google Sheet** in a Drive folder.
5. **Email the summary and conclusion** to the owner, with links to the full report.

On top of that, a **Weekly Competitor Watch** runs **every Monday at 6:00 AM**. It loads last week's table from Drive, checks for price and promo changes and new shops, and emails what changed. If a run fails, the owner gets an alert.

> **Demo business:** "PRIME Auto Detailing" (Quezon City, Philippines) is a fictional business with placeholder prices. The **research is real**: the agent searched and analyzed real Quezon City detailing shops.

## Screenshots

| Summary email | Google Doc report |
|---|---|
| <img src="docs/screenshots/email.png" width="400" alt="Report summary email with logo, summary, conclusion and links"> | <img src="docs/screenshots/report.png" width="400" alt="Google Doc report with logo, answer and competitor table"> |

**Google Sheet table** (competitor shortlist with sources and evidence strength)

<img src="docs/screenshots/sheet.png" alt="Google Sheet with the competitor shortlist">

## Architecture: the WAT framework

The project follows a **Workflows → Agent → Tools** split. The AI does the reasoning; plain, deterministic scripts do every action that has side effects.

| Layer | What it is | Where |
|---|---|---|
| **Workflows** | Plain-language SOPs: objective, inputs, steps, tools, edge cases, lessons learned | [`workflows/`](workflows/) |
| **Agent** | Claude (via Claude Code): reads the workflow, decides what to research, calls tools, recovers from errors | n/a |
| **Tools** | Python scripts that fetch pages, publish to Google and send email | [`tools/`](tools/) |

**Why:** if each step an AI does by itself is 90% reliable, five steps in a row succeed only about 59% of the time. Moving execution into tested scripts keeps the AI where it's strongest, which is judgment, and makes the rest repeatable.

```mermaid
flowchart LR
    Q[Owner's question] --> A[Claude agent<br/>reads workflows/research.md]
    A -->|web search| W[(Web)]
    A -->|fetch_page.py| W
    A --> R[report.md + table.csv]
    R -->|publish_report.py| D[Google Doc]
    R -->|publish_table.py| S[Google Sheet]
    R -->|email_report.py| E[Gmail summary]
```

### Weekly scheduled run

```mermaid
flowchart LR
    T[Windows Task Scheduler<br/>Mon 6:00 AM] --> P[run_weekly.ps1]
    P -->|get_latest_sheet.py| L[Last week's table<br/>from Drive]
    L --> C["claude -p (headless)<br/>research only"]
    C --> F[report.md + table.csv]
    F --> P2[run_weekly.ps1 publishes<br/>Doc + Sheet, sends email]
    P2 -. on failure .-> X[Alert email or<br/>Windows pop-up]
```

## Design decisions

- **The unattended agent gets no shell.** The scheduled agent reads untrusted web pages while nobody is watching, so a malicious page could try to make it run commands (prompt injection). It may only search, fetch pages and write files inside that day's work folder. The runner script does all publishing and emailing. *Claude Code's headless permission rules couldn't be limited to "only these Python scripts" on PowerShell. Only "allow all PowerShell" matched, which is why the work was split this way.*
- **Minimal Google permissions.** `drive.file` gives access only to files the app created, never the rest of the Drive. `gmail.send` can send but can't read the inbox. Tokens stay on the local machine.
- **The workflow requires honest reporting.** No made-up prices, businesses or reviews. Every finding has a source. Prices older than 12 months are flagged. If no ratings are available, the output is called a "verified shortlist", not a "top 5".
- **Every run tells you whether it succeeded.** The runner counts a run as successful only if the report email was actually sent. Otherwise it sends an alert email, and if email itself is broken (for example an expired login), it shows a Windows pop-up.
- **The system improves itself.** When something breaks, the tool is fixed, the fix is verified, and the lesson goes into the workflow. Examples in this repo: a garbled-₱ encoding bug, switching user agents when a site blocks the request, and detecting fake competitor listings.

## Project structure

```
├── workflows/
│   ├── research.md            # Research SOP: business profile, steps, report format, rules, quirks
│   └── weekly_watch.md        # Weekly competitor watch SOP
├── tools/
│   ├── google_auth.py         # Shared Google OAuth (Sheets, Slides, drive.file, gmail.send)
│   ├── fetch_page.py          # Fetch a page → clean text (UA fallback, charset detection)
│   ├── save_note.py           # Append sourced findings to notes
│   ├── gdrive.py              # Drive helpers: folder lookup, upload-and-convert, update in place
│   ├── publish_report.py      # Markdown → Google Doc (with embedded logo)
│   ├── publish_table.py       # CSV → Google Sheet (bold, frozen header)
│   ├── get_latest_sheet.py    # Newest Sheet by name prefix → CSV (week-over-week comparison)
│   ├── email_report.py        # Summary + conclusion → HTML email with inline logo
│   ├── send_alert.py          # Plain-text failure alert
│   ├── run_weekly.ps1         # Scheduled runner (agent → publish → email → alert)
│   └── install_schedule.ps1   # Registers the Monday 6 AM Windows task
├── site/                      # Home / privacy / terms pages (GitHub Pages) for the Google OAuth app
├── docs/screenshots/
├── detailing-logo.svg / .png
└── CLAUDE.md                  # Operating instructions for the agent
```

Secrets (`.env`, `credentials.json`, `token.json`) and intermediates (`.tmp/`) are git-ignored.

## Setup

**Requirements:** Windows, Python 3.12, Node.js, [Claude Code](https://docs.anthropic.com/en/docs/claude-code), a Google account.

1. **Install dependencies**
   ```powershell
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   npm install -g @anthropic-ai/claude-code
   ```
2. **Google Cloud project.** Enable the **Sheets, Slides, Drive and Gmail** APIs. Set up the OAuth consent screen (External) and create an OAuth client of type **Desktop app**. Save it as `credentials.json` in the project root.
3. **Publish the OAuth app** (Audience → Publish app) so tokens don't expire after 7 days. This needs home page, privacy and terms links (see [`site/`](site/)) and **no logo** on the Branding page.
4. **Sign in once**
   ```powershell
   .venv\Scripts\python.exe tools\google_auth.py
   ```
5. **Set the email recipient** in `.env`:
   ```
   REPORT_EMAIL_TO=you@example.com
   ```
6. **Schedule the weekly run** (in an **administrator** PowerShell):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools\install_schedule.ps1
   ```

## Usage

- **One-off research:** open the project in Claude Code and ask a question. The agent follows [`workflows/research.md`](workflows/research.md).
- **Run the weekly watch now:**
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_weekly.ps1
  ```
  Logs go to `.tmp\logs\weekly-<date>.log`.

## Limitations

- **Facebook, Instagram and Google Maps can't be read by script** (they need a login or JavaScript). Many small local businesses post prices only there, so competitor price data is often incomplete. Reports state this and lower their confidence rating.
- **Windows-only scheduling** (Task Scheduler). The PC must be on, or the task runs once it's back.
- **No automated test suite.** Tools were verified by running them against the real Google APIs and live websites.
- The Google OAuth app is **unverified**, which is fine for personal use (up to 100 users) but would need Google verification before offering it to others.

## Built with

Python · Google Drive / Docs / Sheets / Gmail APIs · Claude Code (Anthropic) · BeautifulSoup · Windows Task Scheduler · GitHub Pages

### How this was built

Built with AI assistance using **Claude Code**.

- **My role:** defined the goal and the working rules (the WAT framework in [`CLAUDE.md`](CLAUDE.md) and the research agent's brief), chose the features (Drive reports, email summaries, the Monday weekly watch), set up the Google Cloud project, OAuth publishing, GitHub Pages and Windows scheduling, and checked each step against real services.
- **Claude Code's role:** wrote the code and workflows, proposed the technical design (including the no-shell split for the scheduled agent), ran the tests, and recorded lessons in the workflows.
