# Decisions

Made while designing the system in Claude chats (Dec 2026). Each line: the decision, then why.

## Data model

- **One row per card in Collection.** Pokémon stack only when name + set + number match (different printings are different cards); Trainers and Energy stack by name (any printing is the same card in play). Source of a card is not part of its identity; special origins go in Notes.
- **Reverse holos stack with the normal card**, noted in Notes. Playing doesn't distinguish them.
- **Row deleted when Owned reaches 0.** History keeps the record.
- **History tab logs every Collection change**, one row per card (date-time, command, card, set, number, change, owned after, paid, notes).
- **IDs are never reused.** Decks: 01, 02… Packs: B001, B002…
- **Sheet version** in `Commands!C1` (`v1`); upgrades are applied by recipes so existing users' sheets can be migrated without losing data.
- **The sheet is created with locale `en_GB` and time zone `Europe/Lisbon`**, like the reference sheet, whatever the user's account settings. The formulas use commas between arguments, and History times are in Lisbon time. Tested working through the API (RESEARCH.md Q7, Q8). (Dec 2026)
- **The sheet builder copies the layout from the reference sheet**: its formulas, colours, merges, column group and charts are read once with `spreadsheets.get` and stored in the code as data, instead of being retyped from SPEC.md. Several formulas exist only in the reference sheet (RESEARCH.md Q7, Q8). (Dec 2026)
- **Formulas read Collection to the end of the tab** (`Collection!A$2:A`, not `A$2:A$1000` or `A2:A500`), so there is no limit on how many cards the collection holds. This fixes the reference sheet's mix of 500- and 1000-row ranges. (Dec 2026)

## Decks

- **A deck tab is a recipe** (Card | Needed | Owned per category cluster). Collection is never changed by deck edits.
- **Status is automatic:** "My deck" when Owned ≥ Needed for every card, else "WIP". Decks share copies (no reservation). Adding cards can never turn a deck WIP.
- **Pokémon match decks on exact printing** via a Printings list per deck row (`<Set> <No.>`, several separated by `;`). Trainers and Energy match by name.
- **Legality is separate from Status.**
- **Deck inputs accepted:** Limitless link, Limitless export text, Pokémon TCG Live export text. Plain typed lists are refused. (For the CLI, export text only is the simpler first version.)
- **/upgrade records tested swaps** and keeps the last 10 in a Swaps block on the deck tab (newest first). Swaps are not in History.

## Boosters

- **/addBooster logs the price paid** (typed by the user) and a **pulled value snapshot** (sum of Cardmarket trend prices from TCGdex on the day; reverse holos at their reverse price). Never updated later.
- A pack usually has 10 game cards plus a Basic Energy *or* a code card; code cards are skipped, energy counts.

## Commands

- **/remove** by card name or Collection row number, default 1 copy, `all` for every copy. Warn only when a deck would turn WIP.
- **/trade** gave x got, any ratio, no trader info kept.
- **/undo** reverses the latest Collection/deck change (not swaps).
- **Home menu** shown after every completed action; `/help <command>` explains one command in depth.
- **Confirm before every write**, read back after.
- **No `/prices` command.** The reference sheet's Commands tab lists `/prices (planned)`; it is left out of the app and of the sheet the app builds. (Dec 2026)
- **The Commands tab is rewritten for the CLI app.** The reference sheet's text is instructions for Claude in a chat; the app's sheet gets a command reference written for `pokemon-tcg-manager` users instead. The sheet version stays in `Commands!C1`. (Dec 2026)
- **In the CLI the Home menu drops the slashes** (`addSingle`, not `/addSingle`), since commands are typed at the app's prompt as `addSingle`. Otherwise the block is as in SPEC section 3. `help` still accepts a leading slash. (Dec 2026)

## Platform

- **Google Sheets is the store** (not an offline Excel file): version history, access from any device, already working.
- **Python CLI first**, GUI later.
- **The CLI is an interactive app.** `pokemon-tcg-manager` with no arguments shows the Home menu and a `>` prompt, and the user types commands one after another, as in the old chat; `exit` or `quit` (or Ctrl+C) leaves. These two words exist only at the prompt and are not in the Home menu. A bad or failing command never ends the session. Run with a command (`pokemon-tcg-manager home`), the app does that one command and exits, which is useful for scripts. (Dec 2026)
- **OAuth Desktop client + `drive.file` scope**; app creates the sheet itself.
- **Scope is `drive.file` only.** It covers every Sheets call the app makes and is non-sensitive; `spreadsheets` is sensitive and would need verification. (Dec 2026)
- **An expired or revoked sign-in (`invalid_grant`) means "sign in again"**, handled by reopening the browser sign-in, not shown as an error. Testing sign-ins expire after 7 days; production ones can be revoked or lapse after 6 months unused. (Dec 2026)
- **One Google Cloud project for the app**, whose Desktop client file ships with it; users don't create their own project. Simpler setup for users. (Dec 2026)
- **OAuth app stays in Testing** for now: users are added by hand as test users (max 100) and sign in again every 7 days. Avoids needing a domain, homepage and privacy policy. (Dec 2026)
- **Sign-in is stored in the OS keychain; if there is none, in a private file after a warning.** The file sits in the user's config folder, readable only by that user (mode 600 on macOS/Linux), never in the repo. Keeps the app usable on computers without a keychain, such as Linux servers. (Dec 2026)
- **The client file is added into the package at build time**, never committed. It sits in the code folder as `src/pokemon_tcg_manager/client_secret.json`, ignored by git (`.gitignore` covers `client_secret*.json`); `uv_build` still includes it in the package (tested, RESEARCH.md Q13). (Dec 2026)
- **Card recognition with OpenCV + OCR** is a later stage.
- **Sheet found by a hidden Drive tag** (`appProperties`) when the local settings file has no sheet ID; if two tagged sheets exist, the user picks one (name, last changed, link) and the choice is remembered. Lets the same sheet be used from any computer. (Dec 2026)
- **Interactive mode starts by signing in and finding the sheet**, the CLI's version of SPEC section 1 (start of every chat): saved sheet ID, else the Drive tag, else build a new sheet (first run only). Later starts just open the sheet; the browser opens only when the sign-in has expired. One-shot `home` and `help` don't sign in. (Dec 2026)
- **No import from an older sheet.** The user has no sheet from the chat workflow, so the app always builds a fresh one. (Dec 2026)
- **Tooling:** Python 3.14 (`requires-python >= 3.12`), uv with `uv_build`, Typer, pytest, ruff. Package name `pokemon_tcg_manager`, src layout as in RESEARCH.md Q14. (Dec 2026)
