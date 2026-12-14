# Workflow: Business Research

## Objective
Answer research questions from the owner of PRIME Auto Detailing and turn the answers into
clear, practical business decisions. Final reports go to Google Drive (Google Doc, plus a
Google Sheet when there is a competitor/price table).

## Business profile (test placeholders, edit here when real details exist)
- **Name:** PRIME Auto Detailing
- **Location:** Quezon City, Metro Manila, Philippines
- **Business type:** both (small shop + mobile service)
- **Services:** exterior wash & wax, interior deep clean, engine bay detail, paint correction, ceramic coating
- **Current prices (PHP, sedan / SUV):**
  - Basic Wash & Wax: ₱350 / ₱450
  - Interior Deep Clean: ₱2,500 / ₱3,000
  - Full Detail (interior + exterior): ₱4,500 / ₱5,500
  - Paint Correction (1-step): ₱8,000 / ₱10,000
  - Ceramic Coating (2-year): ₱18,000 / ₱22,000
- **Target customers:** daily commuters, ride-hailing drivers (Grab), owners of newer cars
- **Service area:** Quezon City and nearby cities, ~10 km from the shop
- **Currency / units:** PHP (₱), metric

## Inputs
- **Required:** the research question
- **Optional:** deadline/depth ("quick" ≈ 5 searches, default ≈ 15 searches), specific competitors or sources to include

## Tools
| Step | Tool | Notes |
|---|---|---|
| Search | Agent's built-in web search | No API key needed |
| Read a page | `tools/fetch_page.py` | Saves clean text to `.tmp/research/<slug>/pages/` |
| Save notes | `tools/save_note.py` | Appends to `.tmp/research/<slug>/notes.md` |
| Publish report | `tools/publish_report.py` | Markdown → Google Doc in Drive folder "PRIME Research" |
| Publish table | `tools/publish_table.py` | CSV → Google Sheet in the same folder |
| Email | `tools/email_report.py` | Summary + conclusion + links via Gmail (send-only scope) |

Run every tool with `.venv\Scripts\python.exe`. `<slug>` is a short kebab-case name for the
question, e.g. `competitor-prices-qc`.

## Steps
1. **Plan.** Restate the question and break it into 3–6 sub-questions. Pick the `<slug>`.
2. **Search** each sub-question. Prefer sources from the last 12 months. For competitors and
   the local market, prefer local sources (Google Maps listings, Facebook pages, local forums,
   business websites).
3. **Read the actual pages.** Don't rely on search snippets:
   `.venv\Scripts\python.exe tools\fetch_page.py <url> --project <slug>`
4. **Save notes as you go**, one finding per note, always with the source:
   `.venv\Scripts\python.exe tools\save_note.py --project <slug> --source <url> --note "<finding>"`
5. **Cross-check** every important number (prices, costs, demand) against at least 2 sources.
   If sources disagree, show the range and say which you trust more and why.
6. **Stop** when the question can be answered confidently, or after 15 searches. Note what's
   still unknown.
7. **Write the report** to `.tmp/research/<slug>/report.md` using the format below. If there is
   a competitor/price table, also write it to `.tmp/research/<slug>/table.csv` (first row = headers).
8. **Publish:**
   `.venv\Scripts\python.exe tools\publish_report.py .tmp\research\<slug>\report.md --title "<title>"`
   `.venv\Scripts\python.exe tools\publish_table.py .tmp\research\<slug>\table.csv --title "<title> - table"`
   The report gets `detailing-logo.png` at the top automatically (Docs can't show SVG; if the
   logo SVG changes, re-export the PNG). To fix an already-published report without changing its
   link, add `--update <doc_id>`.
9. **Email the summary and conclusion** to the owner (recipient = `REPORT_EMAIL_TO` in `.env`):
   `.venv\Scripts\python.exe tools\email_report.py .tmp\research\<slug>\report.md --subject "PRIME Research: <title>" --doc <doc_url> --sheet <sheet_url>`
   It pulls the **Answer** paragraph (summary) and the **Recommendation** + **Confidence**
   sections (conclusion), so keep those headings exactly. Use `--dry-run` to preview.
10. **Reply to the owner** with the 2–3 sentence answer and the Google Doc/Sheet links.

## Report format
- **Answer:** 2–3 sentence bottom line
- **Key findings:** bullets, each with a source link
- **Competitor / price table:** when relevant
- **Recommendation for PRIME Auto Detailing:** specific next steps with rough cost and effort
- **Confidence:** High / Medium / Low, and why
- **Open questions:** what you couldn't find out

## Rules
- Never make up prices, businesses, reviews or statistics. If you can't find it, say so.
- Always cite sources with links.
- Use PHP (₱) and metric units.
- Keep it practical. The reader is a busy business owner, not an academic.

## Typical research tasks
- Competitor analysis: nearby detailers, their packages, prices, reviews, and what customers complain about
- Pricing: whether our prices are too low or too high for the area
- Products and equipment: best-value ceramic coatings, polishers, chemicals, and suppliers that ship to the Philippines
- Marketing: what local detailers do on Instagram, TikTok, Facebook and Google Business that works
- New services: demand, startup cost, training and margins (e.g. PPF, headlight restoration, fleet contracts)
- Regulations: water runoff rules, business permits, insurance for mobile detailing

## Edge cases and known quirks
- **Facebook, Instagram and Google Maps pages** mostly load with JavaScript or need login, so
  `fetch_page.py` often gets little or nothing back. Look for the same info on the business's
  own website, directory listings, or articles, and say in the report when a figure came only
  from a search snippet.
- **403 / blocked pages:** try one alternative source; don't retry the same URL repeatedly.
- **Old prices:** if the only source for a price is over 12 months old, flag it as possibly outdated.
- **Fake/lead-gen "shops" rank high in search** (learned 2026-12-13). Before counting a
  business as a competitor, check it's real: lead-matching sites ("we connect you with a
  local detailer", counters showing 0), sites on web-agency demo domains (e.g. `*.micaralabs.com`),
  and placeholder addresses ("123 Quezon Avenue") don't count. List them under "left out on purpose".
- **Search is US-biased.** Generic queries ("best detailers QC") return US/foreign results.
  Use `extended` mode with specific terms (street names, "₱", shop names) for local questions.
- **Yelp pages may not be fetched** (blocked by permissions). Use what search results
  summarize from them, and say so in the report.
- **No published ratings → no true "top N".** If star ratings can't be read, call the result a
  verified shortlist, not a ranking, and recommend the owner check Google Maps.
- **Google login expired or revoked.** Since 2026-12-15 the app is "In production", so tokens no longer
  expire after 7 days. They still end if unused for 6 months, if the Google password changes, or if
  access is revoked. Branding needs the home page/privacy/terms links at https://johndavecabutaje60-hue.github.io
  (source in `site/`) and **no logo**, or publishing is blocked. To re-login, run
  `.venv\Scripts\python.exe -u tools\google_auth.py` in the background and give the owner the
  printed sign-in link.
