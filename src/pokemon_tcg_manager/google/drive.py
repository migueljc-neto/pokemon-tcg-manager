"""Drive calls: create the collection sheet and find it again (RESEARCH.md Q6).

The sheet is created through Drive, not Sheets, so it can carry the app's
hidden tag (appProperties) from the start.
"""

from dataclasses import dataclass

from googleapiclient.errors import HttpError

from pokemon_tcg_manager.google import RETRIES

SHEET_TITLE = "Pokémon TCG cards and decks"
SPREADSHEET_MIME = "application/vnd.google-apps.spreadsheet"
TAG_KEY, TAG_VALUE = "app", "pokemon-tcg-manager"
FILE_FIELDS = "id, name, modifiedTime, webViewLink, trashed"


@dataclass(frozen=True)
class SheetFile:
    id: str
    name: str
    modified: str  # RFC 3339 time from Drive
    link: str


def _to_sheet_file(f: dict) -> SheetFile:
    return SheetFile(
        id=f["id"],
        name=f.get("name", ""),
        modified=f.get("modifiedTime", ""),
        link=f.get("webViewLink", ""),
    )


def create_sheet(drive) -> SheetFile:
    """Create an empty, tagged spreadsheet in the user's Drive."""
    body = {
        "name": SHEET_TITLE,
        "mimeType": SPREADSHEET_MIME,
        "appProperties": {TAG_KEY: TAG_VALUE},
    }
    f = drive.files().create(body=body, fields=FILE_FIELDS).execute(num_retries=RETRIES)
    return _to_sheet_file(f)


def find_tagged(drive) -> list[SheetFile]:
    """Every non-trashed sheet carrying the app's tag, most recently changed first."""
    query = (
        f"appProperties has {{ key='{TAG_KEY}' and value='{TAG_VALUE}' }} "
        f"and mimeType = '{SPREADSHEET_MIME}' and trashed = false"
    )
    found: list[SheetFile] = []
    page_token = None
    while True:
        response = (
            drive.files()
            .list(
                q=query,
                spaces="drive",
                orderBy="modifiedTime desc",
                fields=f"nextPageToken, files({FILE_FIELDS})",
                pageToken=page_token,
            )
            .execute(num_retries=RETRIES)
        )
        found += [_to_sheet_file(f) for f in response.get("files", [])]
        page_token = response.get("nextPageToken")
        if not page_token:
            return found


def trash_sheet(drive, file_id: str) -> None:
    """Move a sheet the app created to the bin (recoverable for 30 days)."""
    drive.files().update(fileId=file_id, body={"trashed": True}, fields="id").execute(
        num_retries=RETRIES
    )


def get_sheet(drive, file_id: str) -> SheetFile | None:
    """The sheet with this ID, or None if it's gone, trashed or out of reach."""
    try:
        f = drive.files().get(fileId=file_id, fields=FILE_FIELDS).execute(num_retries=RETRIES)
    except HttpError as error:
        if error.resp.status in (403, 404):
            return None
        raise
    if f.get("trashed"):
        return None
    return _to_sheet_file(f)
