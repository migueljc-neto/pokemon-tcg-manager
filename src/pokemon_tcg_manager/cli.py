"""Command-line entry point. Command names follow docs/SPEC.md exactly.

Run with no arguments, the app is interactive: it shows the Home menu and a
prompt, and the user types commands until `exit`. Run with a command
(`pokemon-tcg-manager home`), it does that command once and exits.
"""

import shlex
import sys

import typer
from typer.main import get_command

app = typer.Typer(
    add_completion=False,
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

# Words that leave the interactive app. Not spec commands, so not in the Home menu.
EXIT_WORDS = ("exit", "quit")

PROMPT = "> "

# The open sheet and Google clients for this interactive session (startup.Session).
SESSION = None


@app.callback(invoke_without_command=True)
def start(ctx: typer.Context) -> None:
    """Run with no command to open the interactive app."""
    if ctx.invoked_subcommand is None:
        run_interactive()


def open_session():
    """Sign in and open (or on first run, build) the collection sheet."""
    # Imported here so one-shot `home` and `help` never load the Google libraries.
    from pokemon_tcg_manager import startup

    return startup.open_session(choose=choose_sheet, say=typer.echo)


def choose_sheet(found):
    """Two or more tagged sheets: the user picks one (DECISIONS.md)."""
    typer.echo("More than one collection sheet was found in your Drive:")
    for number, sheet in enumerate(found, start=1):
        typer.echo(f"  {number}. {sheet.name} (last changed {sheet.modified[:10]})  {sheet.link}")
    while True:
        answer = typer.prompt(f"Which one is yours? (1-{len(found)})")
        if answer.strip().isdigit() and 1 <= int(answer) <= len(found):
            return found[int(answer) - 1]
        typer.echo(f"Please type a number from 1 to {len(found)}.")


def run_interactive() -> None:
    """Read commands at a prompt and run them until the user leaves."""
    global SESSION
    command = get_command(app)
    try:
        SESSION = open_session()
    except (KeyboardInterrupt, EOFError):
        typer.echo("\nCancelled.", err=True)
        raise typer.Exit(code=1) from None
    except Exception as error:  # sign-in, network or sheet problems: say so plainly
        typer.echo(f"Couldn't open your collection sheet: {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(HOME_MENU)
    typer.echo()
    typer.echo(f"Type a command, or {EXIT_WORDS[0]} to quit.")
    while True:
        try:
            line = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            typer.echo()
            break
        try:
            args = shlex.split(line)
        except ValueError as error:  # e.g. an unclosed quote
            typer.echo(f"Couldn't read that: {error}", err=True)
            continue
        if not args:
            continue
        if args[0] in EXIT_WORDS:
            break
        if args[0] not in COMMANDS and not args[0].startswith("-"):
            typer.echo(f"Unknown command: {args[0]}. Commands: {', '.join(COMMANDS)}", err=True)
            continue
        try:
            command.main(args=args, prog_name="", standalone_mode=False)
        except typer.Abort:
            typer.echo("Cancelled.", err=True)
        except typer.Exit:
            pass
        except typer.TyperException as error:  # usage errors such as a missing argument
            format_message = getattr(error, "format_message", None)
            typer.echo(format_message() if format_message else str(error), err=True)
    typer.echo("Bye!")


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
