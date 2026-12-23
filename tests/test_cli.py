import pytest
from typer.testing import CliRunner

from pokemon_tcg_manager import cli
from pokemon_tcg_manager.cli import COMMANDS, HOME_MENU, app
from pokemon_tcg_manager.google.drive import SheetFile

runner = CliRunner()


@pytest.fixture(autouse=True)
def no_google(monkeypatch):
    """Interactive mode signs in and opens the sheet first; tests skip that."""
    monkeypatch.setattr(cli, "open_session", lambda: "session")


def test_interactive_stops_when_the_sheet_cant_be_opened(monkeypatch):
    def fail():
        raise RuntimeError("no network")

    monkeypatch.setattr(cli, "open_session", fail)
    result = runner.invoke(app, [], input="home\nexit\n")
    assert result.exit_code == 1
    assert "Couldn't open your collection sheet: no network" in result.output
    assert HOME_MENU not in result.output


def test_one_shot_commands_dont_open_the_sheet(monkeypatch):
    monkeypatch.setattr(cli, "open_session", lambda: pytest.fail("signed in"))
    assert runner.invoke(app, ["home"]).exit_code == 0
    assert runner.invoke(app, ["help", "home"]).exit_code == 0


def test_choose_sheet_asks_until_a_valid_number(monkeypatch):
    found = [
        SheetFile("a", "Sheet", "2026-12-20T10:00:00Z", "https://a"),
        SheetFile("b", "Sheet", "2026-12-21T10:00:00Z", "https://b"),
    ]
    answers = iter(["5", "x", "2"])
    monkeypatch.setattr(cli.typer, "prompt", lambda text: next(answers))
    assert cli.choose_sheet(found).id == "b"


def test_home_prints_spec_menu():
    result = runner.invoke(app, ["home"])
    assert result.exit_code == 0
    assert result.output.strip() == HOME_MENU


def test_home_menu_names_every_command():
    for name in COMMANDS:
        if name != "home":
            assert name in HOME_MENU
    assert "/" not in HOME_MENU


def test_help_known_command():
    result = runner.invoke(app, ["help", "addSingle"])
    assert result.exit_code == 0
    assert "addSingle" in result.output


def test_help_unknown_command():
    result = runner.invoke(app, ["help", "nope"])
    assert result.exit_code == 1


def test_command_names_are_case_sensitive():
    assert runner.invoke(app, ["Home"]).exit_code != 0


# Interactive mode: no arguments opens a prompt that runs commands until exit.


def test_interactive_runs_commands_until_exit():
    result = runner.invoke(app, [], input="home\nexit\n")
    assert result.exit_code == 0
    assert result.output.count(HOME_MENU) == 2  # once at start, once from `home`
    assert "Bye!" in result.output


def test_interactive_unknown_command_keeps_session():
    result = runner.invoke(app, [], input="Home\nhome\nquit\n")
    assert result.exit_code == 0
    assert "Unknown command: Home" in result.output
    assert result.output.count(HOME_MENU) == 2


def test_interactive_failing_command_keeps_session():
    result = runner.invoke(app, [], input="help nope\nhelp\nhome\nexit\n")
    assert result.exit_code == 0
    assert "Unknown command: nope" in result.output
    assert "Missing" in result.output
    assert result.output.count(HOME_MENU) == 2


def test_interactive_ignores_blank_lines_and_bad_quotes():
    result = runner.invoke(app, [], input='\n   \nhelp "addSingle\nexit\n')
    assert result.exit_code == 0
    assert "Couldn't read that" in result.output


def test_interactive_end_of_input_exits_cleanly():
    result = runner.invoke(app, [], input="home\n")
    assert result.exit_code == 0
    assert "Bye!" in result.output
