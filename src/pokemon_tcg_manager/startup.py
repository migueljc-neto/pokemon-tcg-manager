"""Start of interactive mode: the CLI's version of SPEC.md section 1 and onboarding.

1. Sign in (silent unless the saved sign-in is missing or expired).
2. Find the sheet: the saved ID, else the app's Drive tag (RESEARCH.md Q6).
   Two or more tagged sheets: the user picks one, and the choice is saved.
3. None found (first run): build a new sheet in one batchUpdate and read it
   back to check it (DECISIONS.md).
4. Version check on Commands!C1 (SPEC.md section 1, step 4).
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pokemon_tcg_manager import auth, config
from pokemon_tcg_manager.google import drive as gdrive
from pokemon_tcg_manager.google import services
from pokemon_tcg_manager.google import sheets as gsheets
from pokemon_tcg_manager.sheet import layout

WELCOME = """\
Your collection sheet is ready: {link}
Decks go in with addBuild or addDeck, from deck export text.
Cards go in with addSingle or addBooster, by set code and number.
help <command> explains any command."""


class SetupError(Exception):
    """The sheet can't be opened or built; the message says why, in plain words."""


@dataclass
class Session:
    sheet: gdrive.SheetFile
    drive: object
    sheets: object
    created: bool = False


def open_session(
    choose: Callable[[list[gdrive.SheetFile]], gdrive.SheetFile],
    say: Callable[[str], None] = print,
    settings_folder: Path | None = None,
    get_credentials: Callable[..., object] = auth.get_credentials,
    make_services: Callable[[object], tuple] = services,
) -> Session:
    creds = get_credentials(say=say)
    drive, sheets = make_services(creds)
    settings = config.load(settings_folder)

    sheet = None
    if settings.spreadsheet_id:
        sheet = gdrive.get_sheet(drive, settings.spreadsheet_id)
        if sheet is None:
            say("The saved collection sheet wasn't found (deleted or in the bin). Looking again.")

    created = False
    if sheet is None:
        found = gdrive.find_tagged(drive)
        if not found:
            say("No collection sheet found in your Drive. Building a new one…")
            sheet = build_new_sheet(drive, sheets)
            created = True
        elif len(found) == 1:
            sheet = found[0]
        else:
            sheet = choose(found)
        config.save(config.Settings(spreadsheet_id=sheet.id), settings_folder)

    check_version(sheets, sheet)
    if created:
        say(WELCOME.format(link=sheet.link))
    return Session(sheet=sheet, drive=drive, sheets=sheets, created=created)


def build_new_sheet(drive, sheets) -> gdrive.SheetFile:
    """Create the tagged file, lay it out in one batch, then read it back."""
    sheet = gdrive.create_sheet(drive)
    try:
        gsheets.batch_update(sheets, sheet.id, layout.build_requests())
        verify_new_sheet(sheets, sheet)
    except Exception:
        # Don't leave a half-built, tagged sheet that a later start would pick up.
        gdrive.trash_sheet(drive, sheet.id)
        raise
    return sheet


def verify_new_sheet(sheets, sheet: gdrive.SheetFile) -> None:
    meta = gsheets.get_metadata(
        sheets, sheet.id, "properties(locale,timeZone),sheets.properties.title"
    )
    titles = [s["properties"]["title"] for s in meta.get("sheets", [])]
    problems = []
    if titles != layout.EXPECTED_TABS:
        problems.append(f"tabs are {titles}")
    props = meta.get("properties", {})
    if props.get("locale") != layout.LOCALE or props.get("timeZone") != layout.TIME_ZONE:
        problems.append(f"locale/time zone are {props.get('locale')}/{props.get('timeZone')}")
    if _read_version(sheets, sheet) != layout.VERSION:
        problems.append("Commands!C1 doesn't hold the sheet version")
    if problems:
        raise SetupError("The new sheet didn't come out as expected: " + "; ".join(problems))


def check_version(sheets, sheet: gdrive.SheetFile) -> str:
    """SPEC.md section 1 step 4. Only v1 exists, so there is nothing to upgrade yet."""
    meta = gsheets.get_metadata(sheets, sheet.id, "sheets.properties.title")
    titles = {s["properties"]["title"] for s in meta.get("sheets", [])}
    if "Commands" not in titles:
        raise SetupError(
            f"This sheet has no Commands tab, so it isn't a complete collection sheet: {sheet.link}"
        )
    version = _read_version(sheets, sheet)
    if version == "":
        # SPEC: an empty C1 means v1; write the label and the version.
        gsheets.batch_update(
            sheets,
            sheet.id,
            [
                layout.put(layout.COMMANDS, "B1", "Sheet version", layout.LABEL),
                layout.put(layout.COMMANDS, "C1", layout.VERSION, layout.BOLD),
            ],
        )
        return layout.VERSION
    if version != layout.VERSION:
        raise SetupError(
            f"This sheet is version {version}, which this app doesn't know. "
            "Update the app, then try again."
        )
    return version


def _read_version(sheets, sheet: gdrive.SheetFile) -> str:
    rows = gsheets.get_values(sheets, sheet.id, ["Commands!C1"])[0]
    return str(rows[0][0]).strip() if rows and rows[0] else ""
