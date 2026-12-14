"""Send a short plain-text alert email (used when a scheduled run fails).

Usage:
    .venv\\Scripts\\python.exe tools\\send_alert.py --subject "<subject>" --body "<text>" [--to <address>]

Recipient defaults to REPORT_EMAIL_TO in .env.
"""

import argparse
import base64
import os
import sys
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv

from google_auth import get_service

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--body", required=True)
    parser.add_argument("--to", default=os.getenv("REPORT_EMAIL_TO"))
    args = parser.parse_args()
    if not args.to:
        sys.exit("No recipient: pass --to or set REPORT_EMAIL_TO in .env")

    msg = MIMEText(args.body, "plain", "utf-8")
    msg["To"] = args.to
    msg["Subject"] = args.subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
    get_service("gmail", "v1").users().messages().send(userId="me", body={"raw": raw}).execute()
    print(f"Alert sent to {args.to}")


if __name__ == "__main__":
    main()
