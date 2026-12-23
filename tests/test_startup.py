import pytest

from pokemon_tcg_manager import config, startup
from pokemon_tcg_manager.google.drive import SheetFile
from pokemon_tcg_manager.sheet import layout

A = SheetFile("id-a", "Pokémon TCG cards and decks", "2026-12-20T10:00:00Z", "https://a")
B = SheetFile("id-b", "Pokémon TCG cards and decks", "2026-12-21T10:00:00Z", "https://b")


class FakeGoogle:
    """Stands in for the drive/sheets wrapper functions used by startup."""

    def __init__(self, files=(), version="v1", build_fails=False):
        self.files = {f.id: f for f in files}
        self.version = version
        self.build_fails = build_fails
        self.batches = []
        self.trashed = []
        self.created = []

    # drive
    def get_sheet(self, drive, file_id):
        return self.files.get(file_id)

    def find_tagged(self, drive):
        return list(self.files.values())

    def create_sheet(self, drive):
        sheet = SheetFile("id-new", "Pokémon TCG cards and decks", "", "https://new")
        self.created.append(sheet)
        return sheet

    def trash_sheet(self, drive, file_id):
        self.trashed.append(file_id)

    # sheets
    def batch_update(self, sheets, sid, requests):
        if self.build_fails and len(requests) > 10:
            raise RuntimeError("batch refused")
        self.batches.append(requests)
        if len(requests) > 10:  # the full layout
            self.files[sid] = self.created[-1]
        return {}

    def get_metadata(self, sheets, sid, fields):
        return {
            "properties": {"locale": layout.LOCALE, "timeZone": layout.TIME_ZONE},
            "sheets": [{"properties": {"title": t}} for t in layout.EXPECTED_TABS],
        }

    def get_values(self, sheets, sid, ranges):
        return [[[self.version]]] if self.version else [[]]


@pytest.fixture
def fake(monkeypatch):
    def install(**kwargs):
        g = FakeGoogle(**kwargs)
        for name in ("get_sheet", "find_tagged", "create_sheet", "trash_sheet"):
            monkeypatch.setattr(startup.gdrive, name, getattr(g, name))
        for name in ("batch_update", "get_metadata", "get_values"):
            monkeypatch.setattr(startup.gsheets, name, getattr(g, name))
        return g

    return install


def run(tmp_path, choose=None, messages=None):
    messages = [] if messages is None else messages
    return startup.open_session(
        choose=choose or (lambda found: pytest.fail("should not ask")),
        say=messages.append,
        settings_folder=tmp_path,
        get_credentials=lambda say: "creds",
        make_services=lambda creds: ("drive", "sheets"),
    )


def test_first_run_builds_saves_and_welcomes(fake, tmp_path):
    g = fake()
    messages = []
    session = run(tmp_path, messages=messages)
    assert session.created and session.sheet.id == "id-new"
    assert len(g.batches[0]) > 100  # the whole layout in one batch
    assert config.load(tmp_path).spreadsheet_id == "id-new"
    assert any("https://new" in m for m in messages)


def test_saved_id_is_used_without_searching(fake, tmp_path, monkeypatch):
    fake(files=[A, B])
    config.save(config.Settings(spreadsheet_id="id-b"), tmp_path)
    monkeypatch.setattr(startup.gdrive, "find_tagged", lambda d: pytest.fail("searched"))
    session = run(tmp_path)
    assert session.sheet == B and not session.created


def test_one_tagged_sheet_is_used_and_remembered(fake, tmp_path):
    fake(files=[A])
    assert run(tmp_path).sheet == A
    assert config.load(tmp_path).spreadsheet_id == "id-a"


def test_two_tagged_sheets_ask_and_remember(fake, tmp_path):
    fake(files=[A, B])
    session = run(tmp_path, choose=lambda found: found[1])
    assert session.sheet == B
    assert config.load(tmp_path).spreadsheet_id == "id-b"


def test_missing_saved_sheet_falls_back_to_search(fake, tmp_path):
    fake(files=[A])
    config.save(config.Settings(spreadsheet_id="gone"), tmp_path)
    messages = []
    assert run(tmp_path, messages=messages).sheet == A
    assert any("wasn't found" in m for m in messages)


def test_failed_build_trashes_the_new_file(fake, tmp_path):
    g = fake(build_fails=True)
    with pytest.raises(RuntimeError):
        run(tmp_path)
    assert g.trashed == ["id-new"]
    assert config.load(tmp_path).spreadsheet_id is None


def test_empty_version_is_written_as_v1(fake, tmp_path):
    g = fake(files=[A], version="")
    run(tmp_path)
    assert len(g.batches) == 1 and len(g.batches[0]) == 2


def test_unknown_version_stops(fake, tmp_path):
    fake(files=[A], version="v9")
    with pytest.raises(startup.SetupError, match="v9"):
        run(tmp_path)
