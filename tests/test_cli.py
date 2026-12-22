from typer.testing import CliRunner

from pokemon_tcg_manager.cli import COMMANDS, HOME_MENU, app

runner = CliRunner()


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
