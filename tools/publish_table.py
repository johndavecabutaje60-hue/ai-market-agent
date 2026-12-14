"""Publish a CSV table as a Google Sheet (bold, frozen header row).

Usage:
    .venv\\Scripts\\python.exe tools\\publish_table.py <table.csv> --title "<title>" [--folder "PRIME Research"]
"""

import argparse
import sys
from pathlib import Path

from gdrive import upload_as_google_file
from google_auth import get_service


def format_header(sheet_id: str) -> None:
    sheets = get_service("sheets", "v4")
    first_tab = sheets.spreadsheets().get(spreadsheetId=sheet_id, fields="sheets.properties").execute()
    tab_id = first_tab["sheets"][0]["properties"]["sheetId"]
    requests = [
        {
            "repeatCell": {
                "range": {"sheetId": tab_id, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
                "fields": "userEnteredFormat.textFormat.bold",
            }
        },
        {
            "updateSheetProperties": {
                "properties": {"sheetId": tab_id, "gridProperties": {"frozenRowCount": 1}},
                "fields": "gridProperties.frozenRowCount",
            }
        },
        {"autoResizeDimensions": {"dimensions": {"sheetId": tab_id, "dimension": "COLUMNS"}}},
    ]
    sheets.spreadsheets().batchUpdate(spreadsheetId=sheet_id, body={"requests": requests}).execute()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--folder", default="PRIME Research")
    args = parser.parse_args()

    if not args.csv.exists():
        sys.exit(f"CSV not found: {args.csv}")

    result = upload_as_google_file(
        args.csv.read_bytes(), "text/csv", "application/vnd.google-apps.spreadsheet", args.title, args.folder
    )
    format_header(result["id"])
    print(f"Google Sheet created: {result['webViewLink']}")


if __name__ == "__main__":
    main()
