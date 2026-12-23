"""Thin wrappers around the Google Sheets and Drive APIs."""

from googleapiclient.discovery import build

# googleapiclient retries 429 and 5xx responses with exponential backoff
# (RESEARCH.md Q9). Five retries wait up to about a minute in total.
RETRIES = 5


def services(creds):
    """Return (drive, sheets) API clients for the signed-in user."""
    drive = build("drive", "v3", credentials=creds, cache_discovery=False)
    sheets = build("sheets", "v4", credentials=creds, cache_discovery=False)
    return drive, sheets
