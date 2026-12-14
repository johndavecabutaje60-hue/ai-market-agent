"""Print the newest Google Sheet in the research folder whose name starts with a prefix, as CSV.

Usage:
    .venv\\Scripts\\python.exe tools\\get_latest_sheet.py --prefix "Weekly Watch" [--folder "PRIME Research"]

Prints "NONE" (exit 0) when no matching Sheet exists, e.g. on the first weekly run.
Only Sheets this app created are visible (drive.file scope).
"""

import argparse
import sys

from gdrive import get_or_create_folder
from google_auth import get_service

SHEET_MIME = "application/vnd.google-apps.spreadsheet"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--folder", default="PRIME Research")
    args = parser.parse_args()

    drive = get_service("drive", "v3")
    folder_id = get_or_create_folder(drive, args.folder)
    safe = args.prefix.replace("'", "\\'")
    query = (
        f"'{folder_id}' in parents and mimeType = '{SHEET_MIME}' "
        f"and name contains '{safe}' and trashed = false"
    )
    files = drive.files().list(
        q=query, orderBy="createdTime desc", fields="files(id, name, createdTime, webViewLink)", pageSize=20
    ).execute().get("files", [])
    # "contains" matches anywhere; keep true prefix matches only.
    files = [f for f in files if f["name"].startswith(args.prefix)]
    if not files:
        print("NONE")
        return

    latest = files[0]
    csv_text = drive.files().export(fileId=latest["id"], mimeType="text/csv").execute().decode("utf-8")
    print(f"NAME: {latest['name']}\nCREATED: {latest['createdTime']}\nLINK: {latest['webViewLink']}\n")
    print(csv_text)


if __name__ == "__main__":
    main()
