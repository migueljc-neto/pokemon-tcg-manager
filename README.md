# Pokémon TCG manager

Command-line app to manage a Pokémon TCG collection, decks and booster openings in your own Google Sheet.

## Running

During development: `uv run pokemon-tcg-manager`.

To start it with one short command, install it once with `uv tool install --editable .`, then open a new terminal and type `pokemon-tcg-manager`.

The app shows the Home menu and a `>` prompt. Type commands such as `home` or `help addSingle`, and type `exit` to leave. To run a single command and exit straight away, give it after the app's name: `pokemon-tcg-manager home`.

Status: setup. See `CLAUDE.md` for context, `docs/SPEC.md` for behaviour, `docs/DECISIONS.md` for decisions and `docs/RESEARCH.md` for open questions.
