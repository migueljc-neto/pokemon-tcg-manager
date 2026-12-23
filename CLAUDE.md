# Pokémon TCG manager

A command-line app that manages one person's Pokémon TCG collection, decks and booster openings in a Google Sheet in their own Google Drive. It replaces a workflow that ran inside Claude chats (Claude + Google Sheets/Drive connectors); the rules and sheet layout from that workflow are the spec.

## Status

Project skeleton set up (uv, Typer, pytest, ruff); only `home` and a stub `help` exist. With no arguments the app is interactive (Home menu, `>` prompt, `exit` to leave); with a command it runs it once. Run with `uv run pokemon-tcg-manager` (or install it as a plain `pokemon-tcg-manager` command with `uv tool install --editable .`), test with `uv run pytest`, lint with `uv run ruff check .` and `uv run ruff format .`. Next: the `drive.file` credentials test (RESEARCH.md Q3/Q6), then the remaining research questions (Q7–Q12).

## Stack (decided)

- **Python**, command line only. No GUI or web front end for now.
- **Google Cloud project** with the **Google Sheets API** and **Google Drive API** enabled.
- **Auth:** OAuth 2.0 client of type *Desktop app*; each user signs in with their own Google account in the browser. Refresh token stored in the OS keychain, or in a private file (after a warning) if there is no keychain; never in the repo.
- **Scope:** `drive.file` only (non-sensitive; the app only touches files it created). It covers every Sheets call the app makes; don't add `spreadsheets`, which is sensitive. Because of `drive.file`, the app **builds the sheet itself** on first run instead of copying a public template.
- **Card data:** TCGdex (`https://api.tcgdex.net/v2/en/`), free, no key.
- **Card recognition from photos:** later stage, OpenCV + OCR in Python. Not in scope yet; until then cards are entered by set code + number or by parsing deck export text.

## Where things are

- `docs/SPEC.md` — the full functional spec: sheet layout (tabs, columns, cell positions), data rules, every command and its behaviour. Treat it as the source of truth for behaviour.
- `docs/DECISIONS.md` — decisions already made and why. Don't reopen them without asking.
- `docs/RESEARCH.md` — open questions to investigate before and during setup.

## Working rules for this repo

- Never commit credentials: `credentials.json`, `client_secret*.json`, tokens and `.env` stay out of git.
- Every command that changes the sheet shows the user what it will do and asks for confirmation first, then reads the result back to verify (see SPEC).
- Group each command's writes into a single Sheets `batchUpdate` where possible (quota: 60 requests per minute per user).
- Keep the CLI command names from the spec (`addSingle`, `addBooster`, `remove`, `trade`, `undo`, `find`, `addBuild`, `addDeck`, `upgrade`, `deleteDeck`, `check`, `missing`, `export`, `stats`, `help`, `home`).
- When something in the spec is ambiguous or a decision is missing, ask instead of guessing.
