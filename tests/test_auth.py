import json
import os
import stat
import sys

import keyring
import keyring.backend
import keyring.backends.fail
import pytest
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials

from pokemon_tcg_manager import auth

CLIENT = {"installed": {"client_id": "id.apps.googleusercontent.com", "client_secret": "s"}}


class MemoryKeyring(keyring.backend.KeyringBackend):
    priority = 1

    def __init__(self):
        super().__init__()
        self.data = {}

    def get_password(self, service, username):
        return self.data.get((service, username))

    def set_password(self, service, username, password):
        self.data[(service, username)] = password

    def delete_password(self, service, username):
        self.data.pop((service, username), None)


@pytest.fixture
def memory_keyring():
    previous = keyring.get_keyring()
    backend = MemoryKeyring()
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(previous)


@pytest.fixture
def no_keyring():
    previous = keyring.get_keyring()
    keyring.set_keyring(keyring.backends.fail.Keyring())
    yield
    keyring.set_keyring(previous)


def make_creds(refresh_token="refresh-1"):
    return Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id="id.apps.googleusercontent.com",
        client_secret="s",
        scopes=auth.SCOPES,
    )


class FakeSignIn:
    def __init__(self, creds=None):
        self.calls = 0
        self.creds = creds or make_creds("from-browser")

    def __call__(self, client_config):
        assert client_config == CLIENT
        self.calls += 1
        return self.creds


# ---------- storage ----------


def test_keychain_is_used_when_available(memory_keyring, tmp_path):
    store = auth.KeychainOrFileStore(folder=tmp_path)
    store.save("secret")
    assert store.load() == "secret"
    assert not store.fallback_path.exists()
    store.delete()
    assert store.load() is None


def test_no_keychain_falls_back_to_private_file_after_warning(no_keyring, tmp_path):
    warnings = []
    store = auth.KeychainOrFileStore(folder=tmp_path, warn=warnings.append)
    store.save("secret")
    assert len(warnings) == 1 and str(store.fallback_path) in warnings[0]
    assert store.load() == "secret"
    if sys.platform != "win32":  # Windows has no Unix permission bits
        assert stat.S_IMODE(os.stat(store.fallback_path).st_mode) == 0o600
    store.delete()
    assert not store.fallback_path.exists()


def test_real_sign_in_fits_the_windows_keychain_limit():
    # Windows Credential Manager takes at most 1280 characters (RESEARCH.md Q5).
    creds = Credentials(
        token="ya29." + "a" * 250,
        refresh_token="1//" + "b" * 100,
        token_uri="https://oauth2.googleapis.com/token",
        client_id="1" * 12 + "-" + "c" * 32 + ".apps.googleusercontent.com",
        client_secret="GOCSPX-" + "d" * 28,
        scopes=auth.SCOPES,
    )
    assert len(creds.to_json(strip=["token"])) < 1280


# ---------- getting credentials ----------


def test_first_run_signs_in_and_saves(memory_keyring, tmp_path):
    store = auth.KeychainOrFileStore(folder=tmp_path)
    sign_in = FakeSignIn()
    creds = auth.get_credentials(store, sign_in=sign_in, client_config=lambda: CLIENT)
    assert sign_in.calls == 1
    assert creds.refresh_token == "from-browser"
    saved = json.loads(store.load())
    assert saved["refresh_token"] == "from-browser"
    assert "token" not in saved  # the short-lived access token isn't stored


def test_saved_sign_in_is_refreshed_without_browser(memory_keyring, tmp_path, monkeypatch):
    store = auth.KeychainOrFileStore(folder=tmp_path)
    store.save(make_creds("saved").to_json(strip=["token"]))
    refreshed = []
    monkeypatch.setattr(Credentials, "refresh", lambda self, request: refreshed.append(1))
    sign_in = FakeSignIn()
    creds = auth.get_credentials(
        store, sign_in=sign_in, client_config=lambda: CLIENT, refresh_request=lambda: None
    )
    assert refreshed == [1]
    assert sign_in.calls == 0
    assert creds.refresh_token == "saved"


def test_expired_sign_in_reopens_browser(memory_keyring, tmp_path, monkeypatch):
    store = auth.KeychainOrFileStore(folder=tmp_path)
    store.save(make_creds("old").to_json(strip=["token"]))

    def fail(self, request):
        raise RefreshError("invalid_grant: Token has been expired or revoked.")

    monkeypatch.setattr(Credentials, "refresh", fail)
    messages = []
    sign_in = FakeSignIn()
    creds = auth.get_credentials(
        store,
        sign_in=sign_in,
        client_config=lambda: CLIENT,
        refresh_request=lambda: None,
        say=messages.append,
    )
    assert sign_in.calls == 1
    assert creds.refresh_token == "from-browser"
    assert any("expired" in m for m in messages)
    assert json.loads(store.load())["refresh_token"] == "from-browser"


def test_damaged_saved_sign_in_means_sign_in_again(memory_keyring, tmp_path):
    store = auth.KeychainOrFileStore(folder=tmp_path)
    store.save("{not json")
    sign_in = FakeSignIn()
    auth.get_credentials(store, sign_in=sign_in, client_config=lambda: CLIENT)
    assert sign_in.calls == 1


def test_missing_scope_is_refused(memory_keyring, tmp_path):
    creds = make_creds()
    creds._scopes = ["https://www.googleapis.com/auth/userinfo.email"]
    with pytest.raises(auth.AuthError):
        auth.get_credentials(
            auth.KeychainOrFileStore(folder=tmp_path),
            sign_in=FakeSignIn(creds),
            client_config=lambda: CLIENT,
        )


# ---------- the client file ----------


def test_missing_client_file_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(auth, "CLIENT_FILE", "no-such-file.json")
    with pytest.raises(auth.AuthError, match="missing"):
        auth.load_client_config()


def test_only_drive_file_scope_is_requested():
    assert auth.SCOPES == ["https://www.googleapis.com/auth/drive.file"]
