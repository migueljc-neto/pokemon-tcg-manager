"""Local settings: which spreadsheet is the user's (RESEARCH.md Q6).

Kept as JSON in the user's config folder (platformdirs), never in the repo.
On Windows that is %LOCALAPPDATA%\\pokemon-tcg-manager\\settings.json.
"""

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

import platformdirs

APP_NAME = "pokemon-tcg-manager"
SETTINGS_FILE = "settings.json"


def config_dir() -> Path:
    """The folder for this app's local files (settings, fallback sign-in file)."""
    return Path(platformdirs.user_config_dir(APP_NAME, appauthor=False))


@dataclass
class Settings:
    spreadsheet_id: str | None = None


def load(folder: Path | None = None) -> Settings:
    """Read the settings file. A missing or unreadable file means no settings yet."""
    path = (folder or config_dir()) / SETTINGS_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Settings()
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    sid = data.get("spreadsheet_id")
    return Settings(spreadsheet_id=sid if isinstance(sid, str) and sid else None)


def save(settings: Settings, folder: Path | None = None) -> Path:
    """Write the settings file, creating the folder if needed. Returns its path."""
    folder = folder or config_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / SETTINGS_FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
    os.replace(tmp, path)
    return path
