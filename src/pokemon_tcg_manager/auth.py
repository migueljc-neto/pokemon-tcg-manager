"""Google sign-in (RESEARCH.md Q2, Q4, Q5, Q13; DECISIONS.md, Platform).

- Only the drive.file scope is requested.
- Sign-in is Google's loopback flow for desktop apps: the browser opens, the
  user picks their account, and Google redirects to a local port (PKCE on).
- The sign-in (refresh token, client ID/secret, scopes; not the short-lived
  access token) is kept in the OS keychain. With no keychain, it goes to a
  private file in the config folder, after a warning.
- An expired or revoked sign-in reopens the browser sign-in instead of failing.
"""

import json
import os
import stat
from collections.abc import Callable
from importlib.resources import files
from pathlib import Path
from typing import Protocol

import keyring
import keyring.errors
from google.auth.credentials import TokenState
from google.auth.exceptions import RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from pokemon_tcg_manager import config

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
CLIENT_FILE = "client_secret.json"

KEYRING_SERVICE = "pokemon-tcg-manager"
KEYRING_USER = "google-sign-in"
FALLBACK_FILE = "google-sign-in.json"

FALLBACK_WARNING = (
    "No system keychain was found on this computer, so your Google sign-in will be "
    "saved in a file that only your user account can read:\n  {path}\n"
    "Anyone who gets a copy of that file can open your collection sheet."
)

SIGN_IN_TIMEOUT_SECONDS = 300


class AuthError(Exception):
    """Sign-in can't go ahead; the message says why, in plain words."""


# ---------- the client file ----------


def load_client_config() -> dict:
    """Read the OAuth client file packed into the app (RESEARCH.md Q13)."""
    resource = files("pokemon_tcg_manager").joinpath(CLIENT_FILE)
    try:
        data = json.loads(resource.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise AuthError(
            f"The app's Google client file ({CLIENT_FILE}) is missing. It belongs in "
            "src/pokemon_tcg_manager/ (see RESEARCH.md Q1 for how to download it)."
        ) from error
    except ValueError as error:
        raise AuthError(
            f"The app's Google client file ({CLIENT_FILE}) isn't valid JSON."
        ) from error
    if "installed" not in data:
        raise AuthError(
            f"{CLIENT_FILE} isn't a Desktop app client. Create one with Application type "
            "'Desktop app' (RESEARCH.md Q1)."
        )
    return data


# ---------- where the sign-in is kept ----------


class TokenStore(Protocol):
    def load(self) -> str | None: ...
    def save(self, value: str) -> None: ...
    def delete(self) -> None: ...


class KeychainOrFileStore:
    """The OS keychain, or a private file when the computer has none."""

    def __init__(self, folder: Path | None = None, warn: Callable[[str], None] = print):
        self.folder = folder
        self.warn = warn

    @property
    def fallback_path(self) -> Path:
        return (self.folder or config.config_dir()) / FALLBACK_FILE

    def load(self) -> str | None:
        try:
            value = keyring.get_password(KEYRING_SERVICE, KEYRING_USER)
        except keyring.errors.NoKeyringError:
            value = None
        if value:
            return value
        try:
            return self.fallback_path.read_text(encoding="utf-8") or None
        except FileNotFoundError:
            return None

    def save(self, value: str) -> None:
        try:
            keyring.set_password(KEYRING_SERVICE, KEYRING_USER, value)
            return
        except keyring.errors.NoKeyringError:
            pass
        path = self.fallback_path
        self.warn(FALLBACK_WARNING.format(path=path))
        path.parent.mkdir(parents=True, exist_ok=True)
        # Create it readable by the owner only (mode 600 on macOS/Linux).
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(value)
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)

    def delete(self) -> None:
        try:
            keyring.delete_password(KEYRING_SERVICE, KEYRING_USER)
        except (keyring.errors.NoKeyringError, keyring.errors.PasswordDeleteError):
            pass
        self.fallback_path.unlink(missing_ok=True)


# ---------- signing in ----------


def browser_sign_in(client_config: dict) -> Credentials:
    """Open the browser at Google's sign-in page and wait for the user."""
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    return flow.run_local_server(
        port=0,
        open_browser=True,
        timeout_seconds=SIGN_IN_TIMEOUT_SECONDS,
        authorization_prompt_message=(
            "Opening your browser to sign in with Google. If it doesn't open, visit:\n{url}"
        ),
        success_message="Signed in. You can close this tab and go back to the app.",
    )


def get_credentials(
    store: TokenStore | None = None,
    sign_in: Callable[[dict], Credentials] = browser_sign_in,
    client_config: Callable[[], dict] = load_client_config,
    refresh_request: Callable[[], Request] = Request,
    say: Callable[[str], None] = print,
) -> Credentials:
    """Return working credentials, signing in through the browser when needed."""
    store = store or KeychainOrFileStore(warn=say)

    saved = store.load()
    if saved:
        creds = _from_saved(saved)
        if creds is not None:
            try:
                if creds.token_state is not TokenState.FRESH:
                    creds.refresh(refresh_request())
                _save(store, creds)  # Google may hand out a new refresh token
                return creds
            except RefreshError:
                say("Your Google sign-in has expired. Opening the browser to sign in again.")
            except TransportError as error:
                raise AuthError(f"Couldn't reach Google to check your sign-in: {error}") from error

    creds = sign_in(client_config())
    if not creds.has_scopes(SCOPES):
        raise AuthError("Google didn't grant the access the app needs. Please sign in again.")
    _save(store, creds)
    return creds


def sign_out(store: TokenStore | None = None) -> None:
    """Forget the saved sign-in on this computer."""
    (store or KeychainOrFileStore()).delete()


def _from_saved(saved: str) -> Credentials | None:
    try:
        return Credentials.from_authorized_user_info(json.loads(saved), SCOPES)
    except ValueError:
        return None  # damaged or old format: sign in again


def _save(store: TokenStore, creds: Credentials) -> None:
    store.save(creds.to_json(strip=["token"]))
