"""Email a research report's summary and conclusion via Gmail.

Usage:
    .venv\\Scripts\\python.exe tools\\email_report.py <report.md> --subject "<subject>"
        [--doc <google_doc_url>] [--sheet <google_sheet_url>] [--to <address>] [--dry-run]

Pulls from the report (see Report format in workflows/research.md):
  - Summary:    the "**Answer:**" paragraph
  - Conclusion: the "## Recommendation..." and "## Confidence..." sections
Recipient defaults to REPORT_EMAIL_TO in .env. --dry-run writes the email HTML to
.tmp/email_preview.html instead of sending.
"""

import argparse
import base64
import os
import re
import sys
from datetime import datetime
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import markdown
from dotenv import load_dotenv
from googleapiclient.errors import HttpError

from google_auth import get_service

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "detailing-logo.png"


def sections(md: str) -> dict[str, str]:
    """Split the report into {heading: body} on '## ' headings."""
    parts = re.split(r"^## +(.+)$", md, flags=re.M)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}


def extract(md: str) -> tuple[str, str]:
    answer = re.search(r"^\*\*Answer:\*\*\s*(.+?)(?=\n\s*\n|\Z)", md, flags=re.M | re.S)
    if not answer:
        sys.exit("Report has no '**Answer:**' paragraph; can't build the summary.")
    conclusion = []
    for heading, body in sections(md).items():
        if heading.lower().startswith(("recommendation", "confidence")):
            conclusion.append(f"### {heading}\n\n{body}")
    if not conclusion:
        sys.exit("Report has no '## Recommendation' or '## Confidence' section; can't build the conclusion.")
    return answer.group(1).strip(), "\n\n".join(conclusion)


def build_html(subject: str, summary: str, conclusion: str, doc: str | None, sheet: str | None, logo: bool) -> str:
    to_html = lambda s: markdown.markdown(s, extensions=["tables", "sane_lists"])
    links = "".join(
        f'<a href="{url}" style="display:inline-block;margin:4px 8px 4px 0;padding:8px 14px;'
        f'background:#1E6FE0;color:#fff;text-decoration:none;border-radius:6px">{label}</a>'
        for label, url in (("Open full report (Google Doc)", doc), ("Open table (Google Sheet)", sheet))
        if url
    )
    logo_tag = '<img src="cid:logo" width="90" height="90" alt="PRIME Auto Detailing">' if logo else ""
    return f"""<!DOCTYPE html><html><body style="margin:0;background:#f3f5f8">
<div style="max-width:640px;margin:0 auto;padding:24px;font-family:Arial,sans-serif;color:#1b2430;line-height:1.5">
  <div style="text-align:center">{logo_tag}</div>
  <h2 style="color:#0B1F3A;text-align:center;margin:8px 0 20px">{subject}</h2>
  <div style="background:#fff;border-radius:8px;padding:16px 20px;margin-bottom:16px">
    <h3 style="margin-top:0;color:#1E6FE0">Summary</h3>{to_html(summary)}
  </div>
  <div style="background:#fff;border-radius:8px;padding:16px 20px;margin-bottom:16px">
    <h3 style="margin-top:0;color:#1E6FE0">Conclusion</h3>{to_html(conclusion)}
  </div>
  <div>{links}</div>
</div></body></html>"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--doc", help="Google Doc link for the full report")
    parser.add_argument("--sheet", help="Google Sheet link for the table")
    parser.add_argument("--to", default=os.getenv("REPORT_EMAIL_TO"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.report.exists():
        sys.exit(f"Report not found: {args.report}")
    summary, conclusion = extract(args.report.read_text(encoding="utf-8"))
    has_logo = LOGO.exists()
    html = build_html(args.subject, summary, conclusion, args.doc, args.sheet, has_logo)

    if args.dry_run:
        out = ROOT / ".tmp" / "email_preview.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(html.replace("cid:logo", LOGO.as_uri()), encoding="utf-8")
        print(f"Dry run: preview written to {out}")
        return

    if not args.to:
        sys.exit("No recipient: pass --to or set REPORT_EMAIL_TO in .env")

    msg = MIMEMultipart("related")
    msg["To"] = args.to
    msg["Subject"] = args.subject
    msg.attach(MIMEText(html, "html", "utf-8"))
    if has_logo:
        img = MIMEImage(LOGO.read_bytes(), "png")
        img.add_header("Content-ID", "<logo>")
        img.add_header("Content-Disposition", "inline", filename="logo.png")
        msg.attach(img)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    try:
        sent = get_service("gmail", "v1").users().messages().send(userId="me", body={"raw": raw}).execute()
    except HttpError as exc:
        if "accessNotConfigured" in str(exc) or "has not been used" in str(exc):
            sys.exit(
                "Gmail API is not enabled for this Google Cloud project. Enable it at "
                "https://console.cloud.google.com/apis/library/gmail.googleapis.com "
                "(can take a few minutes to take effect), then retry."
            )
        if exc.resp.status == 403 and "insufficient" in str(exc).lower():
            sys.exit("Token lacks gmail.send: delete token.json and re-run tools/google_auth.py.")
        raise
    print(f"Email sent to {args.to} (message id {sent['id']})")
    # Record for tools/run_weekly.ps1, which checks this to confirm a scheduled run finished.
    log = ROOT / ".tmp" / "logs" / "emails_sent.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M}\t{args.subject}\n")


if __name__ == "__main__":
    main()
