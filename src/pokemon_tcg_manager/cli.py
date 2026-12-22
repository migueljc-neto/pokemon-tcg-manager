"""Command-line entry point. Command names follow docs/SPEC.md exactly."""

import sys

import typer

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Manage a Pokémon TCG collection, decks and booster openings in your own Google Sheet.",
)

# The block from SPEC.md section 3, without the chat-style slashes (CLI decision).
HOME_MENU = """\
🏠 Home
Cards: addSingle · addBooster · remove · trade · find
Decks: addBuild · addDeck · upgrade · deleteDeck
Deck info: check · missing · export
Other: stats · undo · help <command>"""

# Every command named in the spec, in Home menu order.
COMMANDS = [
    "addSingle",
    "addBooster",
    "remove",
    "trade",
    "find",
    "addBuild",
    "addDeck",
    "upgrade",
    "deleteDeck",
    "check",
    "missing",
    "export",
    "stats",
    "undo",
    "help",
    "home",
]


@app.command("home")
def home() -> None:
    """Show the Home menu."""
    typer.echo(HOME_MENU)


@app.command("help")
def help_(
    command: str = typer.Argument(..., help="The command to explain, e.g. addSingle."),
) -> None:
    """Explain one command in more depth."""
    name = command.lstrip("/")
    if name not in COMMANDS:
        typer.echo(f"Unknown command: {command}. Commands: {', '.join(COMMANDS)}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"{name}: detailed help not written yet.")
    typer.echo()
    typer.echo(HOME_MENU)


def main() -> None:
    # Windows consoles and pipes may default to cp1252, which can't print the
    # Home menu's emoji or Typer's help boxes.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    app()
