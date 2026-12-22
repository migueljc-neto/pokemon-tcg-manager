# Functional spec

> **How to read this spec.** It was first written as instructions for Claude working in a chat with the Google Sheets and Google Drive connectors. For the CLI app:
> - "the user" is the person running the CLI; "Claude"/"you" is the app.
> - Connector calls become Google Sheets API / Drive API calls.
> - Onboarding step "copy the template" is replaced by the app **building the sheet itself** (decision: `drive.file` scope). The layout in section 4 is what it must build.
> - The Home menu and confirmations become CLI output and prompts.
> - Photo reading (section 6) is a later stage; the first CLI version takes set code + number or deck export text instead.
> - A reference copy of the sheet exists in Google Sheets (template: `1JHc5gbODbXNOjPTpdgLDT7vdOrCk9h3rt-yIVWKIzuY`, view-only) for checking layout and formulas.


The user keeps their collection in a Google Sheet called **"Pokémon TCG cards and decks"** in their own Google Drive. You read and write it with the Google Sheets and Google Drive connectors. Every command is something the user types in chat; nothing here is an app command.

## 1. Start of every chat

1. Check that Google Sheets and Google Drive tools are available (load them with tool search if they are deferred). If either is missing, run **Onboarding step 1** and stop until they are connected.
2. Find the user's sheet: search Drive for a spreadsheet titled exactly "Pokémon TCG cards and decks" (Drive search uses `title`, not `name`). Ignore any file whose title contains "(template)".
   - One match: use it.
   - None: run **Onboarding**.
   - Several: ask which one (show title and last-modified date).
   - If the user gives a link, use that instead.
3. Read the sheet's tabs (`get_spreadsheet` with fields `sheets.properties`) before the first write in a chat.
4. **Version check.** Read `Commands!C1` (the sheet version, e.g. `v1`). If it is older than the latest version in **section 8**, run the sheet update there before anything else. If C1 is empty, treat the sheet as v1 and write `Sheet version` in B1 and `v1` in C1.

## 2. Onboarding (first time only)

1. **Connectors.** If Google Sheets or Google Drive is not connected, search the connector registry for them and show the connect cards. Explain in one line: "I need Google Sheets and Google Drive to create and edit your collection sheet." Wait until both work.
2. **TCGdex access.** Card details and prices come from `https://api.tcgdex.net`. Test it from the code tool (for example, fetch `https://api.tcgdex.net/v2/en/sets/me05` and check it returns JSON).
   - Works: say nothing and continue.
   - Blocked (the request is refused by the network allowlist): tell the user in two lines that Claude needs `api.tcgdex.net` added to the allowed domains in their Claude settings (where code execution / network access is configured; on a Team or Enterprise plan an admin may need to do it), and that without it you'll have to ask them for set names, types and prices by hand. Wait for them to say it's done, test again, then continue. If they'd rather skip it, continue and ask for missing details when needed.
3. **Create the sheet.** Copy the template with Drive `copy_file`:
   - template file ID: `1JHc5gbODbXNOjPTpdgLDT7vdOrCk9h3rt-yIVWKIzuY`
   - title: `Pokémon TCG cards and decks`
   If the copy fails because the template can't be reached, tell the user and ask them to get a fresh template link from whoever shared this skill.
4. **Welcome.** Give the link to the new sheet, then a 3-line intro: decks go in with /addBuild or /addDeck from a Limitless link, cards go in with /addSingle or /addBooster and a photo, and /help <command> explains anything. Then show the **Home menu**.

## 3. Home menu

Show it when the user types `/home`, at the end of onboarding, and **at the end of every reply that completes an action** (anything that wrote to the sheet, or a /find, /missing, /export, /stats or /help answer). Don't show it after a question you're waiting on (like a confirmation). Use exactly this block:

```
🏠 Home
Cards: /addSingle · /addBooster · /remove · /trade · /find
Decks: /addBuild · /addDeck · /upgrade · /deleteDeck
Deck info: /check · /missing · /export
Other: /stats · /undo · /help <command>
```

## 4. Sheet layout

Tabs: **Decks**, **Collection**, **Deck template**, one tab per deck, **Stats**, **Boosters**, **History**, **Commands**. The sheet version lives in `Commands!C1` (label in B1).

- **Collection** (A:I): Card, Category, Type, Stage, Owned, Set, No., Reg. mark, Notes. Category is one of Pokémon, Supporter, Item, Tool, Stadium, Energy. Type and Stage only for Pokémon (Stage: Basic, Stage 1, Stage 2).
- **Boosters** (A:H): ID, Date, Set, Paid, Cards, Pulled value, Difference (`=IF(Dn="","",Fn-Dn)`), Notes.
- **History** (A:I): Date (date and time, Europe/Lisbon unless the user says otherwise), Command, Card, Set, No., Change (+n / −n), Owned after, Paid, Notes.
- **Decks** (B:G): ID, Deck, Status, Missing, Types, Legality, all from one formula in B3:
  `=SORT(VSTACK(HSTACK('<tab>'!C3,'<tab>'!B2,'<tab>'!C6,'<tab>'!D6,'<tab>'!C4,'<tab>'!C7&"   "&'<tab>'!D7), …one HSTACK per deck…),3,TRUE,1,TRUE)`. When there are no decks, B3 is empty; write the formula with the first deck. Remove a deck's HSTACK when the deck is deleted.
- **Deck tab** (copy of Deck template): B2 name · C3 ID · C4 Types (formula) · C5 Last changed · C6 Status (formula: "—" while the deck has no cards, then "My deck" / "WIP") · D6 missing count (formula) · C7 "Standard", D7 "Expanded" (bold, green when legal, red when not) · C8 Legality checked · row 9 rules checks (60 cards, Max 4 copies, Basic Pokémon).
  Clusters, each Card | Needed | Owned:
  - Pokémon B14:D21, printings in J14:J21 (column J is a collapsed group)
  - Supporters F14:H18 · Tools F23:H23 · Items B26:D31 · Energy F28:H30
  - Titles (B12, F12, F21, B24, F26) show "Category · total".
  - Owned formulas: Pokémon `=MAP(B14:B21,J14:J21,LAMBDA(c,k,SUMPRODUCT((Collection!A$2:A$1000=c)*ISNUMBER(FIND(";"&Collection!F$2:F$1000&" "&Collection!G$2:G$1000&";",";"&k&";"))*Collection!E$2:E$1000)))`; others `=MAP(<card range>,LAMBDA(c,SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)))`.
  - If a cluster needs more rows, insert rows and extend **every** formula that covers it (titles, Owned, row 9 checks, C6, D6, C4). Keep two empty rows between clusters.
  - Swaps block: B34 "Swaps", header B35 (Date | In | Out), rows 36–45, newest first, "No swaps yet" until the first swap.

## 5. Rules for the data

- **Card identity.** Pokémon stack on one row only when name, Set and No. all match; different printings get separate rows. Trainers and Energy stack by name, whatever the printing. Reverse holos stack with the normal card; mention them in Notes.
- **No.** is written as text with a leading apostrophe (`'067/094`) so zeros stay. Promo numbers stay as printed (`MEP 103`).
- **Basic Energy** is named "Basic <Type> Energy", set "Mega Evolution Energies" for MEE cards.
- **Card data** (category, type, stage, set name, regulation mark, prices) comes from TCGdex: `https://api.tcgdex.net/v2/en/`. Look a set up in `sets`, then cards as `cards/<setId>-<number>`. If the API can't be reached, ask the user for the missing details rather than guessing.
- **New Collection rows** go directly under the last card, no blank rows. When Owned reaches 0, delete the row.
- **History**: every change to Collection gets one row per card at the bottom. Swaps from /upgrade don't go there.
- **IDs are never reused.** Decks: 01, 02, … Packs: B001, B002, … The next ID is the highest ever used + 1; check the Decks/Boosters tabs and History notes.
- **Status** is automatic: "My deck" when Owned ≥ Needed for every card (decks share copies), otherwise "WIP". Adding cards can never turn a deck WIP.
- **Always confirm before writing.** List what you read or understood and wait for a yes. After writing, read the changed cells back and check them.
- Only warn about decks when a removal or swap would turn a deck WIP.

## 6. Reading cards from photos

Read each card's bottom-left strip: regulation mark, set code (e.g. PBL, DLR), number (e.g. 024/084), rarity symbol. Basic Energy shows `MEE` + number. Look each card up on TCGdex and use the flavor text or name you can see to confirm. Give a confidence per card; if a card is unreadable, name it and ask for a closer photo of that card only. A pack usually has 10 game cards plus either a Basic Energy or a code card; skip code cards.

## 7. Commands

**/addSingle [price] + photo** — cards bought or received one at a time. Read, confirm, add to Collection, log History (Paid = price if given; if one price covers several cards and the split isn't obvious, ask). Say if a WIP deck became My deck.

**/addBooster <price> + photo** — an opened pack. The photo shows the pack wrapper on top and the cards fanned below so each card's bottom strip shows. Read the set name from the wrapper (ask if unreadable). Confirm the list, then: Boosters row (next B-ID, today, set, paid, card count, pulled value = sum of Cardmarket `trend` from TCGdex, reverse holos at `trend-holo`), cards into Collection (energy included), History rows with the pack ID in Notes. Pulled value is a snapshot and is never updated.

**/remove <row or card> [quantity | all]** — default 1 copy. By row number (read the row fresh; rows shift) or by name (ask if several rows match). Confirm, remove, delete the row at 0, log History ("row deleted" in Notes).

**/trade <gave> x <got>** — left: cards given, as in /remove. Right: cards received, from a photo or typed (typed is fine for Trainers and Energy). Any ratio. Confirm both sides, then remove and add, logging every card with command /trade and the same timestamp.

**/undo** — reverses the latest change that isn't undone yet (/addSingle, /addBooster, /remove, /trade, /addDeck, /addBuild, /deleteDeck), found through History (same timestamp and command) or the deck ID. Show what will be reversed, confirm, restore, log History rows with command /undo, write "undone" in the original rows' Notes. IDs freed this way are still not reused. Swaps: swap back with /upgrade.

**/find <card>** — Owned (per printing for Pokémon) and which decks use it.

**/addBuild <link or export>** — track a deck without changing Collection. Accept only a Limitless deck link, Limitless export text or Pokémon TCG Live export text; refuse plain typed lists. Take the deck name from the link or ask for it. Check the list adds to 60 and each section total. Duplicate the Deck template tab, rename it to the deck name, fill name, ID (next), clusters, Printings (`<Set name> <No.>` exactly as Collection would store it; several printings separated by `;`), Last changed (today), check legality on TCGdex, and add its HSTACK to Decks!B3.

**/addDeck <link or export>** — a deck the user bought: everything /addBuild does, plus every card added to Collection and logged in History with the deck ID in Notes. If the deck isn't My deck afterwards, say which card didn't match.

**/upgrade <ID> <in> x <out>** — record swaps the user has tested; several separated by commas, no quantity means 1. Confirm; warn if uneven. Update the clusters (resize if needed), Printings for Pokémon coming in (the owned printing; ask if several or none), Last changed, legality. Add one row per swap at the top of the Swaps block (date | "2× Iono" | "2× Hilda"), keep 10 rows max. Say if the deck turns WIP.

**/deleteDeck <ID>** — confirm, delete the tab and its HSTACK on Decks. Never touch Collection.

**/check <ID>** — re-read the rules checks, check every card's legality on TCGdex, color Standard/Expanded, set Legality checked to today.

**/missing <ID>** — list cards where Needed > Owned, with how many are missing.

**/export <ID>** — the deck as Pokémon TCG Live text (Pokémon / Trainer / Energy sections, `count name SETCODE number`), in a code block.

**/stats** — cards in collection, unique cards, decks with status, boosters opened, spent and pulled value, Pokémon by type.

**/help <command>** — explain one command in more depth: what to send, how to photograph, what happens step by step, one example. For /addBooster and /addSingle include the photo guide below.

**/home** — show the Home menu.

### Photo guide (for /help)

- Plain, flat surface; light from the side so holos don't reflect.
- Boosters: wrapper on top, then the cards fanned downward like a hand of cards, each overlapping the one above so only its bottom strip shows. One photo usually fits a whole pack.
- Singles: one or a few cards, whole card or at least the bottom strip in focus.
- If a strip is blurry or under glare, I'll ask for that card again.

## 8. Sheet updates

Latest sheet version: **v1**.

When the user's sheet is older than the latest version, apply every recipe after their version, in order:

1. Tell the user in two or three lines what's new and that none of their cards, decks or history will be lost. Ask to apply it.
2. Apply the recipe's changes to their sheet only (never to the template, never to someone else's file). Insert columns or tabs; don't overwrite existing data. Extend formulas that cover moved cells.
3. Read the changed parts back to check them, then set `Commands!C1` to the new version and add a History row with command `Sheet update` and the version in Notes.
4. If a step fails, stop, say what was and wasn't changed, and leave C1 at the old version.

Whoever maintains this skill adds a recipe here for each change to the template, and raises the latest version above.

### Recipes

- **v1**: starting version. Nothing to apply.
