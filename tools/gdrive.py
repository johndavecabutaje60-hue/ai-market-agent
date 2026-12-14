"""Shared Google Drive helpers: find/create the output folder and upload-with-convert."""

import io

from googleapiclient.http import MediaIoBaseUpload

from google_auth import get_service

FOLDER_MIME = "application/vnd.google-apps.folder"


def get_or_create_folder(drive, name: str) -> str:
    # drive.file scope only sees files this app created, so this finds our own folder.
    safe = name.replace("'", "\\'")
    query = f"name = '{safe}' and mimeType = '{FOLDER_MIME}' and trashed = false"
    found = drive.files().list(q=query, fields="files(id)", pageSize=1).execute().get("files", [])
    if found:
        return found[0]["id"]
    folder = drive.files().create(body={"name": name, "mimeType": FOLDER_MIME}, fields="id").execute()
    return folder["id"]


def replace_google_file_content(file_id: str, data: bytes, source_mime: str) -> dict:
    """Overwrite an existing Google Doc/Sheet with new content; its link stays the same."""
    drive = get_service("drive", "v3")
    media = MediaIoBaseUpload(io.BytesIO(data), mimetype=source_mime, resumable=False)
    return drive.files().update(fileId=file_id, media_body=media, fields="id, webViewLink").execute()


def upload_as_google_file(data: bytes, source_mime: str, target_mime: str, title: str, folder: str) -> dict:
    """Upload bytes and let Drive convert them (e.g. HTML -> Doc, CSV -> Sheet)."""
    drive = get_service("drive", "v3")
    folder_id = get_or_create_folder(drive, folder)
    media = MediaIoBaseUpload(io.BytesIO(data), mimetype=source_mime, resumable=False)
    body = {"name": title, "mimeType": target_mime, "parents": [folder_id]}
    return drive.files().create(body=body, media_body=media, fields="id, webViewLink").execute()
