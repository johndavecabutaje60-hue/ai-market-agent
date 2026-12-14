"""Google OAuth helper shared by all Google-facing tools.

Usage as a library:
    from google_auth import get_service
    sheets = get_service("sheets", "v4")

Usage as a script (first-time login / verify auth works):
    .venv\\Scripts\\python.exe tools\\google_auth.py

Requires credentials.json (OAuth "Desktop app" client) in the project root.
On first run a browser window opens for consent; the resulting token is cached
in token.json and refreshed automatically afterwards.
"""

import sys
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_FILE = ROOT / "credentials.json"
TOKEN_FILE = ROOT / "token.json"

# Changing scopes requires deleting token.json so consent is re-requested.
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/gmail.send",  # send-only: cannot read the inbox
]


def get_credentials(force_login: bool = False) -> Credentials:
    # force_login: sign in again even if token.json is valid (e.g. after publishing the app,
    # to swap a 7-day Testing token for a long-lived one). The old token is only replaced on success.
    creds = None
    if TOKEN_FILE.exists() and not force_login:
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # token revoked/expired for good; fall through to login

    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            sys.exit(
                f"Missing {CREDENTIALS_FILE}. Download an OAuth 'Desktop app' client "
                "from Google Cloud Console > APIs & Services > Credentials."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(creds.to_json())
    return creds


def get_service(api: str, version: str):
    return build(api, version, credentials=get_credentials(), cache_discovery=False)


if __name__ == "__main__":
    get_credentials(force_login="--force" in sys.argv)
    print(f"Google auth OK. Token saved to {TOKEN_FILE}")
