"""Sheets calls. Each command's writes go in one batchUpdate (CLAUDE.md).

batchUpdate is atomic: if any request is invalid, nothing is applied
(RESEARCH.md Q8).
"""

from pokemon_tcg_manager.google import RETRIES


def batch_update(sheets, spreadsheet_id: str, requests: list[dict]) -> dict:
    """Apply all requests in order, as one write."""
    if not requests:
        return {"replies": []}
    return (
        sheets.spreadsheets()
        .batchUpdate(spreadsheetId=spreadsheet_id, body={"requests": requests})
        .execute(num_retries=RETRIES)
    )


def get_metadata(sheets, spreadsheet_id: str, fields: str) -> dict:
    """Spreadsheet properties without cell data, limited to `fields`."""
    return (
        sheets.spreadsheets()
        .get(spreadsheetId=spreadsheet_id, fields=fields)
        .execute(num_retries=RETRIES)
    )


def get_values(sheets, spreadsheet_id: str, ranges: list[str]) -> list[list[list]]:
    """Displayed values for each A1 range, as rows of cells."""
    response = (
        sheets.spreadsheets()
        .values()
        .batchGet(spreadsheetId=spreadsheet_id, ranges=ranges)
        .execute(num_retries=RETRIES)
    )
    return [vr.get("values", []) for vr in response.get("valueRanges", [])]
