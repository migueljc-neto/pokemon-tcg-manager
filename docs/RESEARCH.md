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
   - **Evidence:** [Sheets API scopes](https://developers.google.com/workspace/sheets/api/scopes), plus the "Authorization scopes" section of each method's [REST reference](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/create). The [Drive scope guide](https://developers.google.com/workspace/drive/api/guides/api-specific-auth) describes `drive.file` as "Create new Drive files, or modify existing files, that you open with an app or that the user shares with an app". **Ran** on 2026-12-23 (`scratch/credtest.py`, run from a separate chat with the real client): the browser sign-in granted only `drive.file`. The test created a sheet with Drive `files.create`, ran a `batchUpdate` on it, then **in a new process** refreshed the stored token and read the sheet back. All of it worked, so a sheet the app creates under `drive.file` stays editable on later runs.
   - **Implication:** Request only `https://www.googleapis.com/auth/drive.file`. Confirmed by the credentials test. CLAUDE.md now says "`drive.file` only".
   - **Checked:** 2026-12-21; tested 2026-12-23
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
   - **Evidence:** [Drive custom properties](https://developers.google.com/workspace/drive/api/guides/properties), [search terms](https://developers.google.com/workspace/drive/api/guides/ref-search-terms) (`appProperties has {…}`, `trashed = false`; `files.list` returns trashed files unless filtered), [Sheets create guide](https://developers.google.com/workspace/sheets/api/guides/create) (Drive `files.create` with the spreadsheet mimeType). Not checked in the docs: that `files.list` under `drive.file` returns only files this app can access, and whether "your app" means the client ID or the Cloud project. Either way one project and one client ship with the app, so it doesn't matter here. **Ran** on 2026-12-23 (credentials test): Drive `files.create` with the spreadsheet mimeType and `appProperties` `{app: pokemon-tcg-manager-credtest}` created the sheet with the tag. From a new process, `files.list` with `appProperties has { key='app' and value='pokemon-tcg-manager-credtest' } and trashed = false` found exactly 1 file. Still not tested: whether `files.list` under `drive.file` could also see tagged files made by another client.
   - **Implication:** Create with Drive `files.create` plus `appProperties` (confirmed working), then lay the sheet out with Sheets `batchUpdate`. Decided (see DECISIONS.md): if two tagged sheets are found, the user picks one and the choice is remembered.
   - **Checked:** 2026-12-21; tested 2026-12-23

## Sheets API behaviour

7. Which formulas used in the spec work in Google Sheets as written (MAP, LAMBDA, LET, VSTACK, HSTACK, SORT, SUMPRODUCT, FIND, TEXTJOIN, SWITCH, UNIQUE, FILTER, COUNTUNIQUE). Any to replace.
   - **Answer:** All of them exist in Google Sheets and work as written. The **reference sheet** proves it: every formula on its Deck template and Stats tabs calculates with no errors. Its Deck template uses MAP, LAMBDA, LET, VSTACK, SUMPRODUCT, FIND, ISNUMBER, TEXTJOIN, SWITCH, UNIQUE, FILTER, SUMIF and MATCH; Stats uses SUMIFS and COUNTA. Nothing needs replacing. Three limits:
     - The Decks!B3 `SORT(VSTACK(HSTACK(…)))` formula is empty in the template (no decks), so it hasn't been seen running.
     - COUNTUNIQUE is in the question but no formula uses it.
     - MAP's function must return one value per item; returning an array gives "Single value expected". The spec's formulas meet this.
     Writing through the API: formulas must be sent with `valueInputOption=USER_ENTERED` (or as `formulaValue` in `updateCells`); `RAW` stores them as text. The reference sheet's locale is **en_GB**, so its formulas use commas between arguments. The docs don't say whether the API accepts comma-style formulas in every locale. The app should therefore create the sheet with `locale=en_GB` and `timeZone=Europe/Lisbon`, matching the reference sheet, instead of depending on the user's account locale.
   - **Evidence:** Read the reference sheet (`1JHc5gb…`) through the Google Sheets connector on 2026-12-23: formulas plus calculated values. Results: Deck template C6 "—", D6 "0 missing", B9 "0 / 60 cards", C9 "Max 4 copies", E9 "No Basic Pokémon", D14 and H14 "0". C4 (Types) is blank because IFERROR returns "" with no cards. Google's [function list](https://support.google.com/docs/table/25273) and the pages for [MAP](https://support.google.com/docs/answer/12568985), [LAMBDA](https://support.google.com/docs/answer/12508718), [LET](https://support.google.com/docs/answer/13190535), [VSTACK](https://support.google.com/docs/answer/13191461) and [HSTACK](https://support.google.com/docs/answer/13190756). [Values guide](https://developers.google.com/workspace/sheets/api/guides/values) for USER_ENTERED vs RAW.
   - **Implication:** **SPEC.md doesn't hold every formula.** C4 Types, C6 Status, D6 Missing, the row-9 checks, the cluster titles and the Stats formulas exist only in the reference sheet. The sheet builder should copy them from there into code, as data. Two problems in the reference sheet:
     - C4 and the "Basic Pokémon" check read `Collection!A2:A500`, while the Owned formulas read `A$2:A$1000`. Past 499 cards, Types and the Basic check go wrong.
     - The Commands tab lists a `/prices (planned)` command that isn't in SPEC.md. Decided (see DECISIONS.md): left out.
     Decided for the first (see DECISIONS.md): every formula reads Collection to the end of the tab.
   - **Checked:** 2026-12-23
8. Building the full layout via `batchUpdate`: conditional formats, merges, column groups, charts, number formats. One batch or several?
   - **Answer:** **One `batchUpdate` can build the whole layout.** Requests run **in order** and **atomically**: "If any request is not valid then the entire request will fail and nothing will be applied." There's a request type for each piece:
     - `addSheet` and `duplicateSheet`
     - `updateCells` and `repeatCell` for values, formulas and formats
     - `mergeCells`, `addConditionalFormatRule`, `addDimensionGroup` + `updateDimensionGroup` (collapsed), `updateDimensionProperties`, `updateSheetProperties` (frozen rows, hidden gridlines)
     - `addChart`, `setDataValidation` and `insertDimension`
     `addSheet` and `duplicateSheet` accept a **sheet ID chosen by the app**, so later requests in the same batch can refer to the new tab. There's no hard size limit; Google recommends payloads of at most 2 MB, and a request running over 180 seconds times out. What the reference sheet contains, as the API reports it:
     - **Collection:** 1 frozen row and 6 category colour rules.
     - **Decks:** gridlines hidden, 2 status rules.
     - **Deck template:** 18 merges, 8 rules, column J as a collapsed group.
     - **Stats:** 2 bar charts ("Pokémon cards by type", "Cards by category").
     - **Boosters** and **History:** a frozen row and green/red rules for Difference and Change.
     - **Commands:** 6 frozen rows, 2 merges.
     All of it is well under 2 MB.
   - **Evidence:** [batchUpdate reference](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/batchUpdate), [batchUpdate guide](https://developers.google.com/workspace/sheets/api/guides/batchupdate), [Request types](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/request), [limits](https://developers.google.com/workspace/sheets/api/limits). The reference sheet's structure was read with `spreadsheets.get` (merges, conditionalFormats, columnGroups, charts, gridProperties) on 2026-12-23. **Ran** on 2026-12-23 (credentials test): one `batchUpdate` with `updateSpreadsheetProperties` (locale en_GB, Europe/Lisbon), `addSheet` with chosen sheetId 4242, and `updateCells` on sheet 4242 (values plus `formulaValue`) succeeded. So a request **can** use a sheet ID added earlier in the same batch. The read-back showed the locale and time zone set, `=SUM` giving 6, and `=TEXTJOIN(", ", TRUE, MAP(A2:A3, LAMBDA(x, LEN(x))))` giving "7, 4". MAP and LAMBDA work when written through the API into an en_GB sheet (Q7).
   - **Implication:** First run is 3 calls: Drive `files.create` (with the tag), one `batchUpdate` for the whole layout, then a read-back. A new deck is one batch too: `duplicateSheet` from Deck template with a chosen ID, fill it in, then edit the Decks!B3 formula. The easiest way to get every colour, merge and chart position right is to read the reference sheet once with `spreadsheets.get` and turn the result into the builder's data, instead of retyping it from SPEC.
   - **Checked:** 2026-12-23
9. Quotas: per-minute limits per user/project, batch counting, and the planned billing for exceeding quota (announced for later in 2026).
   - **Answer:** Reads: **60 a minute per user** and 300 a minute per project. Writes: the same. One `batchUpdate`, with all its sub-requests, **counts as one request**. Going over returns `429 Too many requests`. Retry with exponential backoff, `min(2^n s + up to 1 s random, 32–64 s)`; the limit resets after a minute. **No charges:** Google says "Exceeding quota request limits doesn't incur extra charges, and your Google Cloud Billing account isn't billed." The billing announced for later in 2026 doesn't appear on the limits page.
   - **Evidence:** [Sheets API usage limits](https://developers.google.com/workspace/sheets/api/limits), read 2026-12-23.
   - **Implication:** One shared Cloud project means the 300-a-minute project limit is shared by all users (at most 100 test users). A normal command makes 2–4 calls, so that's far from the limit. The Google wrapper should retry on 429 with backoff. If Google later announces billing, check this page again.
   - **Checked:** 2026-12-23

## Card data

10. TCGdex endpoints needed: sets list, set by id, card by `<setId>-<number>`, pricing fields (`cardmarket.trend`, `trend-holo`), legality fields. Rate limits, caching advice, terms of use.
   - **Answer:** The calls the app needs, all GET, no key:
     - `sets`: all 221 sets, with ID, name and card count.
     - `sets/<id>`: adds the printed code (`abbreviation.official`), `releaseDate`, series, set-level `legal` and the card list.
     - `sets/<id>/<number>`: **accepts the number with or without zeros**, so `1` and `001` both give `me06-001`.
     - `cards/<setId>-<number>`: needs the exact ID (`me06-1` → 404).
     - `series/<id>`.
     - `cards?name=eq:Iono`: name search.
     Fields used:
     - `category`: "Pokemon", "Trainer" or "Energy", without the accent.
     - `trainerType`: Supporter, Item, Tool or Stadium.
     - `energyType`, `stage`, `types`, `regulationMark`, card-level `legal.standard` and `legal.expanded`.
     - `variants`: normal, reverse, holo.
     - `pricing.cardmarket.trend` and `trend-holo`, in EUR, updated daily.
     The docs call `-holo` "foil". For a card whose variants are normal and reverse (Iono PAL: `trend` 0.06, `trend-holo` 0.21), the foil price is the reverse holo price, which is what SPEC means. `trend-holo` can be **0** when there's no data, and a provider can be `null`. There are **no published rate limits**: "please be considerate… cache responses locally". The responses themselves send `Cache-Control: no-cache`. The data is **MIT** licensed. The image licence isn't stated. An official Python SDK, `tcgdex-sdk` 2.3.0 (April 2026), exists, but a few `urllib`/`requests` calls are enough.
   - **Evidence:** [REST docs](https://tcgdex.dev/rest), [card reference](https://tcgdex.dev/reference/card) (pricing fields, "-holo" = foil), [set reference](https://tcgdex.dev/reference/set), [markets](https://tcgdex.dev/markets-prices) (Cardmarket daily), [FAQ](https://tcgdex.dev/faq) (no limits, cache locally), [cards-database README](https://github.com/tcgdex/cards-database) (MIT). **Ran** against `api.tcgdex.net/v2/en` on 2026-12-23:
     - `me06-001` Heracross: Pokemon, Basic, Grass, mark J, legal standard and expanded, trend 0.03, trend-holo 0.08.
     - `sv02-185` Iono: Trainer/Supporter, mark G, **standard false**.
     - `mee-001` "Grass Energy": Energy/Normal.
     - `svp/85` resolved to `svp-085`.
   - **Implication:** Four gotchas for the TCGdex client:
     - **Name search returns TCG Pocket cards** (`A2b-069`, `B2a-089` for Iono). Filter by the set's series.
     - **Use card-level `legal`**, not set-level. Delta Reign's set says standard false while its cards say true.
     - Map "Pokemon" to the sheet's "Pokémon".
     - Treat a 0 or `null` price as "no price".
     Also cache the set list and set details locally (they rarely change) and fetch prices fresh. SPEC line 72 says to look cards up as `cards/<setId>-<number>`; use `sets/<setId>/<number>` instead, so unpadded numbers work.
     New questions:
     - TCGdex names the MEE set "Mega Evolution Energy" and lists both "Grass Energy" and "Basic Grass Energy" cards, while SPEC says "Basic <Type> Energy" with set "Mega Evolution Energies". The app should write SPEC's names; this needs a mapping.
     - Card pictures (Q15) have no stated image licence.
   - **Checked:** 2026-12-23
11. Mapping printed set codes (PBL, DLR, MEE…) to TCGdex set ids (me05, me06, mee…). Does TCGdex expose the printed code?
   - **Answer:** **Yes.** `sets/<id>` has `abbreviation.official`, which is the printed code. Build the map once from `sets/<id>` for each set and cache it. Recent sets:
     - **me:** MEE=`mee`, MEG=`me01`, MEP=`mep`, PFL=`me02`, ASC=`me02.5`, POR=`me03`, CRI=`me04`, **PBL=`me05`**, **DLR=`me06`**.
     - **sv:** SVI…BLK.
     - **swsh:** SSH…CRZ.
     Edge cases:
     - **Two sets share `30C`**: `30th` (30th Celebration) and `30th-c` (30th Classic Collection).
     - Subsets have codes like `BRS:TG` and `CRZ:GG`.
     - **SWSH promos have no code** (`swshp`), and their numbers look like `SWSH001`.
     - Scarlet & Violet and Mega Evolution promos have `SVP` and `MEP`, with plain numbers (`svp-001`).
   - **Evidence:** **Ran** on 2026-12-23: fetched `series/me`, `series/sv` and `series/swsh`, then `sets/<id>` for each set; the codes above are the API's own values. [Set reference](https://tcgdex.dev/reference/set).
   - **Implication:** `addSingle PBL 12` → look up `me05` → `sets/me05/12`. When a code matches two sets (`30C`), ask which one. `SWSH123`-style promos need their own rule. Card number ranges might decide the `30C` case without asking, which needs checking. TCG Live's own codes may differ for some promos (see Q12).
   - **Checked:** 2026-12-23
12. Parsing Pokémon TCG Live / Limitless export text: exact line format for Pokémon, Trainers and Energy, and promo numbers.
   - **Answer:** **Limitless format: answered, from Limitless's own export code.** "Copy to Clipboard" on a Limitless deck page produces:
     ```
     Pokémon: 20
     4 Dreepy TWM 128
     3 Dragapult ex TWM 130
     1 Dudunsparce ex JTG 121
     …

     Trainer: 31
     4 Lillie's Determination MEG 119
     4 Poké Pad POR 81
     …

     Energy: 9
     3 Psychic Energy MEE 13
     …
     ```
     The rules, read from the page's script (`decklist-2a00ea5b.js`, function `R` and helper `X`):
     - Each section starts with a header `<Category>: <count>`. Categories are Pokémon, Trainer and Energy, with a blank line between sections and **no "Total Cards" line**.
     - Card lines are `<count> <name> <SET> <number>`.
     - Promo codes are rewritten: `SVP` becomes **`PR-SV`** and `SP` (Sword & Shield promos) becomes **`PR-SW`**. Other promo sets, such as `MEP`, keep their code.
     - Basic Energy from SUM, TEU, SSH and BRS (a "basic energy" flag) is written **`Energy <n>`**, using TCG Live's own Energy numbers: SUM 18–26, TEU 27–35, SSH 36–44, BRS 45–53, in the order G, R, W, L, P, F, D, M, Y.
     - Trainer Gallery, Galarian Gallery and Radiant Collection numbers become `BRS-TG 05`-style.
     - Shiny vault numbers for HIF and SHF become plain numbers with an offset of 69 or 73 (`SV12` → 81 or 85).
     - Mega Evolution basic energy is written as a normal set line (`3 Psychic Energy MEE 13`).
     **The TCG Live format itself is still unconfirmed.** Limitless builds its text to be pasted into TCG Live, so it's very likely the same. Limitless's docs warn that TCG Live exports some promos with "ALT" codes (for example `SWSHALT 127` instead of `BRS 132`).
   - **Evidence:** [Limitless decklist docs](https://docs.limitlesstcg.com/player/decklists) (Export button, Copy as Text, ALT-code warning). Downloaded [limitlesstcg.com/decks/list/30015](https://limitlesstcg.com/decks/list/30015), Dragapult by Rafael Masuko, Standard, and its script `https://limitlesstcg.com/build/assets/decklist-2a00ea5b.js` on 2026-12-23. **Ran:** rebuilt the clipboard text in Python by applying the script's rules to the page's card data (`scratch` copy). The result is the 60-card list above (20 + 31 + 9). This applies the site's code rather than capturing a real clipboard, so a real paste should be compared once. support.pokemon.com refused automated reading (403).
   - **Implication:** The parser reads section headers, then `count name SET number` lines, taking the **last two tokens as set code and number** (names contain spaces and apostrophes). It accepts headers with or without a "Total Cards" line, and maps these codes:
     - `PR-SV` → SVP, `PR-SW` → SWSH promos.
     - `Energy <18–53>` → the basic energy type.
     - `XXX-TG` and similar subset codes.
     - TCG Live's `…ALT` promo codes. The full list of those is unknown.
     Use this list as the first parser test. A real TCG Live export would confirm the format and give a second test. `/export` should write the same format, so the output round-trips.
   - **Checked:** 2026-12-23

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
