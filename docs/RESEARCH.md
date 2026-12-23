# Open questions to research

Work through these before writing app code. For each, record the answer, the source (official docs preferred) and the date checked, and move any resulting decision into DECISIONS.md.

## Google Cloud and auth

1. Exact steps to create the project, enable Sheets + Drive APIs, configure the OAuth consent screen (external, Testing) and create a Desktop OAuth client.

   - **Answer:** Google renamed the console screens. "OAuth consent screen" is now **Google Auth platform**, with the pages Branding, Audience, Data Access and Clients. The steps:
     1. **Create the project:** Menu > IAM & Admin > Create a Project (console.cloud.google.com/projectcreate). Set the name and optionally edit the Project ID (it can't be changed later), then click Create. No billing account is needed for the Sheets or Drive API.
     2. **Enable the APIs:** Menu > APIs & Services > Library. Enable **Google Sheets API** and **Google Drive API**. From the command line: `gcloud services enable sheets.googleapis.com drive.googleapis.com`. The Python quickstart only enables Sheets, so enable Drive separately.
     3. **Consent screen:** Menu > Google Auth platform. Click "Get Started" and fill in App name and User support email. Under Audience choose **External**, then enter a contact email and accept the User Data Policy. Then **Audience > Test users > Add users** and add each tester's Gmail address. Then **Data Access > Add or Remove Scopes** and add `.../auth/drive.file` (see Q3). A new External app starts in publishing status Testing.
     4. **Desktop client:** Google Auth platform > Clients > Create Client. Set Application type to **Desktop app** and enter a name. Leave the "AI-powered agent" checkbox off; it can't be changed later. Click Create, download the client JSON, and keep it out of git (`client_secret*.json` is already in the ignore rules).
   - **Evidence:** [create-project](https://developers.google.com/workspace/guides/create-project), [enable-apis](https://developers.google.com/workspace/guides/enable-apis), [configure-oauth-consent](https://developers.google.com/workspace/guides/configure-oauth-consent), [create-credentials](https://developers.google.com/workspace/guides/create-credentials), [Sheets Python quickstart](https://developers.google.com/workspace/sheets/api/quickstart/python). None of the pages shows a last-updated date. The guides mix the old and new names: the quickstart still says "User type" and "Google API Console". The quickstart also suggests Internal, but that option exists only for Workspace accounts. A personal Gmail account needs External. Not walked through in a live console.
   - **Implication:** This becomes the setup section of the README. Decided (see DECISIONS.md): one Cloud project, its client file ships with the app.
   - **Checked:** 2026-12-21
2. Testing mode: test-user cap and refresh-token lifetime (reported: 100 users, tokens expire after 7 days). What does moving to "In production" require when only `drive.file` and Sheets scopes are used?

   - **Answer:** Both reports are confirmed. Testing mode allows **at most 100 test users**. Their authorizations, refresh tokens included, **expire 7 days after consent**. The only exception is an app that requests nothing beyond name, email and profile, which doesn't apply here. In Testing, users would have to sign in again every week.
     Moving to **In production** is the "Publish app" button. If the app uses **only non-sensitive scopes**, and `drive.file` is one (Q3), **app verification is not required**. There is no unverified-app warning and no 100-user cap; both apply only to sensitive and restricted scopes.
     There is one catch: without **brand verification** the consent screen shows only the app's domain, not its name or logo. Brand verification needs a homepage on a domain you own and verify in Search Console, a privacy policy on the same domain, and authorized domains. Google calls homepage, privacy and terms links "required for all external production apps". It is unclear from the docs whether publishing is blocked without them or whether only branding is.
     Production refresh tokens don't expire on a timer. They stop working after **6 months unused**, when the user revokes access, or when a newer token replaces them: Google keeps at most **100 per Google account per client**, and creating one more silently invalidates the oldest.
   - **Evidence:** [Manage App Audience](https://support.google.com/cloud/answer/15549945) (100 test users, 7-day expiry and its exception, the unverified-app cap of "100 new users in total"). [OAuth 2.0 overview, "Refresh token expiration"](https://developers.google.com/identity/protocols/oauth2) (7 days in Testing, 6 months unused, 100 tokens per account per client). [App Verification Help](https://support.google.com/cloud/answer/13463073): "If your app utilizes only non-sensitive scopes, it is not mandatory for your app to complete the app verification process". [Verification requirements](https://support.google.com/cloud/answer/13464321) and [Manage OAuth App Branding](https://support.google.com/cloud/answer/10311615) cover the homepage, privacy policy and domains. No pages show a date. Nothing was run.
   - **Implication:** For the first version, Testing works with the user added as a test user, at the cost of signing in again weekly. The CLI must therefore handle `invalid_grant` by restarting the browser sign-in instead of crashing, and it has to do that in production too (revoked or unused tokens). Publishing gets rid of the weekly sign-in with no review, as long as the app keeps to `drive.file`. A proper name on the consent screen needs a domain, homepage and privacy policy. Decided (see DECISIONS.md): stay in Testing for now, so the domain/branding question is deferred until publishing.
   - **Checked:** 2026-12-21
3. Which Sheets scope is the minimum when the app only edits a spreadsheet it created with `drive.file`? Can `drive.file` alone cover `spreadsheets.create` and `batchUpdate` on that file, or is `spreadsheets` also needed (and is that sensitive)?

   - **Answer:** **`drive.file` alone is enough, and it is the minimum.** The Sheets scopes page lists `drive.file` as **"Recommended, Non-sensitive"**. `spreadsheets` and `spreadsheets.readonly` are **Sensitive**, and `drive` is Restricted. The reference pages for `spreadsheets.create`, `spreadsheets.get`, `spreadsheets.batchUpdate`, `values.get`, `values.batchGet`, `values.batchUpdate` and `values.append` all accept `drive.file`. Adding `spreadsheets` would only make the app sensitive, with verification and the unverified-app warning, for no gain.
   - **Evidence:** [Sheets API scopes](https://developers.google.com/workspace/sheets/api/scopes), plus the "Authorization scopes" section of each method's [REST reference](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/create). The [Drive scope guide](https://developers.google.com/workspace/drive/api/guides/api-specific-auth) describes `drive.file` as "Create new Drive files, or modify existing files, that you open with an app or that the user shares with an app". Not checked: no page says in so many words that a sheet made with `spreadsheets.create` under `drive.file` stays editable on later runs. That is the intended behaviour, but nothing has been run yet; it needs real OAuth credentials.
   - **Implication:** Request only `https://www.googleapis.com/auth/drive.file`. First task once credentials exist: a throwaway script in `scratch/` that signs in with only `drive.file`, creates a sheet, runs a `batchUpdate` on it, then in a new process with the same refresh token reads it back. That also answers part of Q6. The scope line in CLAUDE.md ("`drive.file` … plus whatever the Sheets calls need") can be simplified to "`drive.file` only".
   - **Checked:** 2026-12-21
4. Python libraries: `google-auth`, `google-auth-oauthlib` (installed-app loopback flow), `google-api-python-client` vs lighter alternatives. Current recommended versions.
   - **Answer:** Use Google's standard set: **`google-auth` 2.63.7**, **`google-auth-oauthlib` 1.6.0** and **`google-api-python-client` 2.204.1** (pulls in `google-auth-httplib2`). `InstalledAppFlow.from_client_config(...)` then `run_local_server(port=0)` is the loopback flow Google recommends for desktop apps. PKCE is on by default (`autogenerate_code_verifier=True`). `port=0` lets the OS choose a free port; the default is 8080. A failed refresh, including `invalid_grant`, raises `google.auth.exceptions.RefreshError`, which the app catches to start sign-in again. `google-api-python-client` is in **maintenance mode**: still supported, with no new features. Google's suggested "Cloud Client Libraries" have no Sheets or Drive client, so no official alternative exists. A lighter option would be raw `requests` calls with `google-auth`'s `AuthorizedSession`. That removes the httplib2 dependency but loses the generated method wrappers. Not worth it for now.
   - **Evidence:** [native-app OAuth](https://developers.google.com/identity/protocols/oauth2/native-app) (loopback on a random port, PKCE; copy/paste OOB "no longer supported"), [oauthlib flow reference](https://googleapis.dev/python/google-auth-oauthlib/latest/reference/google_auth_oauthlib.flow.html), [api-python-client README](https://github.com/googleapis/google-api-python-client) ("maintenance mode"). The oauthlib repo was archived on 2026-02-24 and moved into the google-cloud-python monorepo; the package name is unchanged. **Ran:** fetched versions from PyPI on 2026-12-21; installed them in a throwaway venv; read the installed source. `run_local_server` builds its redirect from `local_server.server_port`, so `port=0` works. `_handle_error_response` raises `RefreshError`. PKCE defaults to on.
   - **Implication:** Pin compatible ranges in `pyproject.toml` and let `uv.lock` hold the exact versions. Use `token_state`, which replaces the deprecated `valid`/`expired` in google-auth ≥ 2.24.
   - **Checked:** 2026-12-21
5. Storing the refresh token in the OS keychain (`keyring`) across Windows/macOS/Linux; what to do if no keychain is available.
   - **Answer:** `keyring` 25.7.0 picks the OS store automatically: Windows Credential Manager (`WinVaultKeyring`), macOS Keychain, or Linux Secret Service/KWallet. On Windows a stored value can be **at most 1280 characters**; anything longer fails with `CredWrite … 'The stub received bad data'`. Store `creds.to_json(strip=["token"])`, about 430 characters: refresh token, client ID and secret, scopes. Leave out the short-lived access token. When no keychain exists, for example on headless Linux, every call raises `keyring.errors.NoKeyringError`. The `keyrings.alt` package offers opt-in file backends that the docs call "possibly-insecure".
   - **Evidence:** [keyring docs](https://keyring.readthedocs.io/en/latest/) (backend list, `get_keyring()`, the headless D-Bus recipe, keyrings.alt), [issue #355](https://github.com/jaraco/keyring/issues/355) (the Windows length limit, reported as 1280 characters). **Ran** on this Windows 11 machine with keyring 25.7.0: the backend is `WinVaultKeyring`; writes of 500, 1000 and 1280 characters round-tripped; 1281, 2000 and 2560 failed. The test entry was then deleted. Read keyring's `fail` backend source: it raises `NoKeyringError` ("No recommended backend was available…").
   - **Implication:** The auth module catches `NoKeyringError` and offers a fallback. Decided (see DECISIONS.md): fall back to a file only the user can read, in their config folder, after a warning. Only Windows has been tested; macOS and Linux haven't.
   - **Checked:** 2026-12-21
6. How to find the user's sheet again on later runs with `drive.file` (store the file ID locally vs search by app property).
   - **Answer:** Do both. Keep the spreadsheet ID in a small local config file in the user's config folder (`platformdirs.user_config_dir`). That's the fast path. Also tag the file with a private **`appProperties`** key, for example `app=pokemon-tcg-manager`. On a new computer, where there's no local config, the app finds the sheet with Drive `files.list`, `q = "appProperties has { key='app' and value='pokemon-tcg-manager' } and trashed = false"`. This supports Google Sheets as the store ("access from any device"). `appProperties` is "restricted to your app" and readable only with an OAuth token. Limits: 30 private properties per file, 124 bytes each.
     The Sheets `spreadsheets.create` method can't set `appProperties`. Two ways to set it: create the file with Drive `files.create` (`mimeType=application/vnd.google-apps.spreadsheet` plus `appProperties`) and then lay it out with Sheets `batchUpdate`, or create it with Sheets and tag it afterwards with Drive `files.update`. The first is one call fewer.
   - **Evidence:** [Drive custom properties](https://developers.google.com/workspace/drive/api/guides/properties), [search terms](https://developers.google.com/workspace/drive/api/guides/ref-search-terms) (`appProperties has {…}`, `trashed = false`; `files.list` returns trashed files unless filtered), [Sheets create guide](https://developers.google.com/workspace/sheets/api/guides/create) (Drive `files.create` with the spreadsheet mimeType). Not checked in the docs: that `files.list` under `drive.file` returns only files this app can access, and whether "your app" means the client ID or the Cloud project. Either way one project and one client ship with the app, so it doesn't matter here. Not run yet; needs credentials.
   - **Implication:** Add to the Q3 credentials test: create via Drive `files.create` with `appProperties`, run a Sheets `batchUpdate`, then find the sheet by property from a new process. Decided (see DECISIONS.md): if two tagged sheets are found, the user picks one and the choice is remembered.
   - **Checked:** 2026-12-21

## Sheets API behaviour

7. Which formulas used in the spec work in Google Sheets as written (MAP, LAMBDA, LET, VSTACK, HSTACK, SORT, SUMPRODUCT, FIND, TEXTJOIN, SWITCH, UNIQUE, FILTER, COUNTUNIQUE). Any to replace.
8. Building the full layout via `batchUpdate`: conditional formats, merges, column groups, charts, number formats. One batch or several?
9. Quotas: per-minute limits per user/project, batch counting, and the planned billing for exceeding quota (announced for later in 2026).

## Card data

10. TCGdex endpoints needed: sets list, set by id, card by `<setId>-<number>`, pricing fields (`cardmarket.trend`, `trend-holo`), legality fields. Rate limits, caching advice, terms of use.
11. Mapping printed set codes (PBL, DLR, MEE…) to TCGdex set ids (me05, me06, mee…). Does TCGdex expose the printed code?
12. Parsing Pokémon TCG Live / Limitless export text: exact line format for Pokémon, Trainers and Energy, and promo numbers.

## Project setup

13. Python version, packaging (`uv` or Poetry), CLI framework (Typer/Click/argparse), test setup, lint/format. Includes: how the release build adds the OAuth client file from outside the repo, and how the app finds it at run time.
   - **Answer (proposal):**
     - **Python 3.14.** It's installed here and in bugfix support until 2030. 3.15 is also bugfix. Set `requires-python = ">=3.12"`. Typer needs ≥ 3.11 and platformdirs ≥ 3.11.
     - **uv 0.14** with its own build backend, `uv_build`, and a src layout from `uv init --package`, with a lockfile. Poetry isn't needed.
     - **Typer 0.29.** It now bundles Click. `@app.command("addSingle")` gives exactly `addSingle`. Names are case-sensitive, so `addsingle` is rejected.
     - **pytest 9.2** for tests, **ruff 0.17** for lint and format.
     - **The client file:** **`uv_build` ignores `.gitignore`.** A file in `src/<pkg>/` that git ignores still goes into both the wheel and the sdist. So: put the downloaded client file at `src/<pkg>/client_secret.json` (git-ignored), let the build pick it up, and read it at run time with `importlib.resources.files("<pkg>").joinpath("client_secret.json")`. Add a test or build check that fails if the file is missing, and never upload the sdist or wheel to PyPI. Hatchling would have needed `force-include`, because it honours `.gitignore`.
   - **Evidence:** [devguide versions](https://devguide.python.org/versions/) (3.15 and 3.14 bugfix, 3.13 security-only), [uv init](https://docs.astral.sh/uv/concepts/projects/init/), [uv build backend](https://docs.astral.sh/uv/concepts/build-backend/), [hatch build config](https://hatch.pypa.io/latest/config/build/), [importlib.resources](https://docs.python.org/3/library/importlib.resources.html), [Typer command names](https://typer.tiangolo.com/tutorial/commands/name/). **Ran:** with uv 0.14.0, ran `uv init --package` on a demo project, which creates a git repo and uses `uv_build`. Added `client_secret_test.json` to `src/demo/` and listed it in `.gitignore`. Both the wheel and the sdist still contained it. Typer test: `addSingle MEW-151` ran; `addsingle` exited with code 2. Machine notes: uv isn't installed here (Python 3.14.7 is), and the console uses cp1252. Typer's box-drawing help text crashed when printed in a captured shell; `-X utf8` fixed it.
   - **Implication:** Setup needs uv installed first (`winget install --id=astral-sh.uv -e`, or the official PowerShell installer). Decide whether the CLI forces UTF-8 output on Windows. Card names contain "é"; that one fits cp1252, but help boxes and symbols may not.
   - **Checked:** 2026-12-21
14. Repo layout for: auth, sheets client, TCGdex client, domain model (cards, decks, boosters, history), commands, sheet builder/migrations.
   - **Answer (proposal):**
     ```
     src/pokemon_tcg_manager/
       cli.py            Typer app; one function per spec command (addSingle, addBooster, …, home)
       config.py         local settings (spreadsheet ID) in platformdirs.user_config_dir
       auth.py           OAuth flow, keyring storage, re-sign-in on RefreshError
       client_secret.json  git-ignored; added at build time
       google/           thin wrappers: sheets.py (batchUpdate builder, reads), drive.py (create/find by appProperties)
       tcgdex.py         card/set lookups + prices, with a small cache
       model/            cards.py, decks.py, boosters.py, history.py: pure logic, no API calls
       commands/         one module per command: plan the change → confirm → one batchUpdate → read back
       sheet/            layout.py (builds v1 from scratch), migrations/ (v1→v2 recipes, keyed by Commands!C1)
       parsing/          deck export text (TCG Live / Limitless)
     tests/              pytest; model/ and parsing/ tested without network
     scratch/            git-ignored spikes
     ```
     The point of the split: `model/` and `parsing/` hold the rules from SPEC.md and never touch the network, so they can be tested quickly. `commands/` wires each rule to the confirm, write and read-back cycle. `sheet/` owns every cell position, so the SPEC layout lives in one place.
   - **Evidence:** Design proposal based on SPEC.md, DECISIONS.md and the answers above. Nothing to run.
   - **Implication:** Approved (see DECISIONS.md), with package name `pokemon_tcg_manager`.
   - **Checked:** 2026-12-21

## Later stages

Ideas that aren't in SPEC.md yet. Each needs a decision before any code.

15. Showing a card's picture in the terminal, e.g. after `addSingle` ("is this the one?"), the cards pulled in `addBooster`, or in `find`. TCGdex gives each card an official image (`image` field + `/low.png` or `/high.png`).
   - **Answer (proposal):** Use **`textual-image`** (0.14.4, Nov 2026, LGPL-3.0, Python ≥ 3.12). It needs only Pillow and Rich, and Typer already brings Rich. It works as a plain Rich renderable, with no Textual app needed:
     ```python
     from rich.console import Console
     from textual_image.renderable import Image
     Console().print(Image(pil_image_or_path, width=30))
     ```
     On import it asks the terminal what it supports and picks the best method:
     - **Sixel** (sharp picture): Windows Terminal ≥ 1.22, and VS Code's terminal once `terminal.integrated.enableImages` is on.
     - **Kitty graphics** (sharp picture): kitty.
     - **Half-cell coloured blocks** everywhere else.
     The old Windows Console (conhost/cmd window) isn't supported. Specific classes (`textual_image.renderable.sixel.Image`, `.halfcell.Image`, …) force a method. LGPL lets the app use it as a library under any licence; only changes to textual-image itself would have to be shared.
     Rejected:
     - **`rich-pixels`** 3.0.1 (MIT): coloured blocks only.
     - **`term-image`** 0.7.3 (MIT): kitty and iTerm2 only (neither exists on Windows), no Rich integration, "limited" Windows support, and minor versions may break the API.
     - **`pokemon-icat`**: a Rust CLI for bash, zsh and fish, not a library. It shows species sprites, not cards, and is GPL-3.0.
   - **Evidence:** [textual-image on PyPI](https://pypi.org/project/textual-image/) and [GitHub](https://github.com/lnqs/textual-image): terminal support table, the Windows Terminal 1.22 note and the VS Code setting. Its known limits: "Beta", one maintainer, and very tall sixel images can be placed wrongly in Rich output. Also [term-image](https://pypi.org/project/term-image/), [rich-pixels](https://github.com/darrenburns/rich-pixels), [pokemon-icat](https://github.com/aflaag/pokemon-icat). **Ran** on this Windows 11 machine, Python 3.14, in a throwaway venv: all three install cleanly, and textual-image and rich-pixels depend only on `pillow` and `rich`. Drew TCGdex card `sv01-025` (245×337 low.png) at 30 columns: textual-image half-cell 5 ms (17 lines), sixel 46 ms; rich-pixels 8 ms. Windows Terminal here is 1.25. Whether the result looks good in Windows Terminal and VS Code still needs a look by eye. TCGdex `low.png` is a palette image: convert it to RGB/RGBA first, or Pillow warns.
   - **Implication:** Would add `textual-image` (plus Pillow) as a dependency, and a "show card" step to the commands above. Still open:
     - Which commands show pictures, and whether that should be optional (a setting or a `--no-images` flag)?
     - Should card pictures be cached locally?
     - Does this belong in SPEC.md?
     Card **recognition** from photos (OpenCV + OCR) is a separate later stage.
   - **Checked:** 2026-12-23
