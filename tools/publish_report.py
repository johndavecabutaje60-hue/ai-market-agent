"""Publish a Markdown report as a Google Doc, with the business logo at the top.

Usage:
    .venv\\Scripts\\python.exe tools\\publish_report.py <report.md> --title "<title>"
        [--folder "PRIME Research"] [--logo detailing-logo.png | --no-logo] [--update <doc_id>]

Converts Markdown (including tables) to HTML, embeds the logo as a PNG, uploads it to
Drive and lets Drive convert it into a Google Doc. --update overwrites an existing Doc
(same link) instead of creating a new one. Prints the Doc's link.
"""

import argparse
import base64
import sys
from pathlib import Path

import markdown

from gdrive import replace_google_file_content, upload_as_google_file

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOGO = ROOT / "detailing-logo.png"  # Docs can't import SVG; use the PNG export

HTML_TEMPLATE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title}</title>
<style>
table {{ border-collapse: collapse; }}
th, td {{ border: 1px solid #999; padding: 4px 8px; }}
th {{ background: #e8eef7; }}
</style></head>
<body>{logo}{body}</body></html>"""


def logo_html(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<p style="text-align:center"><img src="data:image/png;base64,{data}" width="140" height="140"></p>'


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--folder", default="PRIME Research")
    parser.add_argument("--logo", type=Path, default=DEFAULT_LOGO)
    parser.add_argument("--no-logo", action="store_true")
    parser.add_argument("--update", metavar="DOC_ID", help="overwrite this existing Google Doc instead")
    args = parser.parse_args()

    if not args.report.exists():
        sys.exit(f"Report not found: {args.report}")

    logo = ""
    if not args.no_logo:
        if args.logo.exists():
            logo = logo_html(args.logo)
        else:
            print(f"WARNING: logo not found at {args.logo}; publishing without it.")

    body = markdown.markdown(args.report.read_text(encoding="utf-8"), extensions=["tables", "sane_lists"])
    html = HTML_TEMPLATE.format(title=args.title, logo=logo, body=body).encode("utf-8")

    if args.update:
        result = replace_google_file_content(args.update, html, "text/html")
        print(f"Google Doc updated: {result['webViewLink']}")
    else:
        result = upload_as_google_file(
            html, "text/html", "application/vnd.google-apps.document", args.title, args.folder
        )
        print(f"Google Doc created: {result['webViewLink']}")


if __name__ == "__main__":
    main()
