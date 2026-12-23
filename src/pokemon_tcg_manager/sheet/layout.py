"""The v1 sheet layout, built in ONE batchUpdate (DECISIONS.md; RESEARCH.md Q7, Q8).

Copied from the reference sheet (SPEC.md intro, template 1JHc5gb…) on
2026-12-23: values, formulas, formats, colours, merges, column widths, the
collapsed Printings column, conditional formats and the two Stats charts.
Differences from the reference, each a decision in DECISIONS.md:
- formulas read Collection to the end of the tab (no 500/1000-row limit);
- the Commands tab is rewritten for the CLI app, and has no /prices row;
- locale en_GB and time zone Europe/Lisbon are set explicitly.
"""

import re

VERSION = "v1"
LOCALE = "en_GB"
TIME_ZONE = "Europe/Lisbon"

# Sheet IDs are chosen by the app, so later requests in the same batch can use
# them (RESEARCH.md Q8). They match the reference sheet. A new Drive spreadsheet
# starts with one tab, ID 0, which becomes Decks.
DECKS, COLLECTION, DECK_TEMPLATE, STATS, BOOSTERS, COMMANDS, HISTORY = 0, 1, 2, 3, 4, 5, 6

# Tab order from SPEC.md section 4 (deck tabs go after Deck template).
TABS = [
    (DECKS, "Decks"),
    (COLLECTION, "Collection"),
    (DECK_TEMPLATE, "Deck template"),
    (STATS, "Stats"),
    (BOOSTERS, "Boosters"),
    (HISTORY, "History"),
    (COMMANDS, "Commands"),
]

# ---------- colours (RGB 0–1, read from the reference sheet) ----------


def rgb(r: float, g: float, b: float) -> dict:
    return {"red": r, "green": g, "blue": b}


HEADER_BG = rgb(0.9529412, 0.95686275, 0.9647059)
MUTED = rgb(0.2901961, 0.32941177, 0.38431373)
GREEN = rgb(0.08235294, 0.39215687, 0.20392157)
GREEN_BG = rgb(0.8627451, 0.9843137, 0.90588236)
RED = rgb(0.6, 0.105882354, 0.105882354)
RED_BG = rgb(0.99215686, 0.88235295, 0.88235295)
WIP = rgb(0.12156863, 0.16078432, 0.21568628)
WIP_BG = HEADER_BG
FAINT = rgb(0.6117647, 0.63529414, 0.68235296)

CATEGORY_COLOURS = {  # Collection column B: (background, text)
    "Pokémon": (rgb(0.85882354, 0.91764706, 0.99215686), rgb(0.11764706, 0.2509804, 0.68235296)),
    "Supporter": (rgb(1, 0.9254902, 0.83137256), rgb(0.6039216, 0.20392157, 0.07058824)),
    "Item": (rgb(0.8, 0.98039216, 0.9411765), rgb(0.06666667, 0.36862746, 0.34509805)),
    "Tool": (rgb(0.9529412, 0.9098039, 1), rgb(0.41960785, 0.1254902, 0.65882355)),
    "Stadium": (GREEN_BG, GREEN),
    "Energy": (rgb(0.99215686, 0.972549, 0.7647059), rgb(0.52156866, 0.3019608, 0.05490196)),
}

TYPES = [
    "Grass",
    "Fire",
    "Water",
    "Lightning",
    "Psychic",
    "Fighting",
    "Darkness",
    "Metal",
    "Dragon",
    "Colorless",
]
CATEGORIES = list(CATEGORY_COLOURS)

# ---------- formats ----------

BOLD = {"textFormat": {"bold": True}}
HEADER = {"backgroundColor": HEADER_BG, "textFormat": {"bold": True}}
LABEL = {"textFormat": {"foregroundColor": MUTED}}
TITLE = {"textFormat": {"bold": True, "fontSize": 12}}
LEFT = {"horizontalAlignment": "LEFT"}
DATE = {"horizontalAlignment": "LEFT", "numberFormat": {"type": "DATE", "pattern": "dd mmm yyyy"}}
DATE_TIME = {
    "horizontalAlignment": "LEFT",
    "numberFormat": {"type": "DATE_TIME", "pattern": "dd mmm yyyy hh:mm"},
}
EUR = {"numberFormat": {"type": "CURRENCY", "pattern": "€0.00"}}
EUR_SIGNED = {"numberFormat": {"type": "CURRENCY", "pattern": "€0.00;-€0.00;€0.00"}}


def text_colour(colour: dict, bold: bool = False) -> dict:
    return {"textFormat": {"foregroundColor": colour, **({"bold": True} if bold else {})}}


def merge(*formats: dict) -> dict:
    out: dict = {}
    for f in formats:
        for key, value in f.items():
            if isinstance(value, dict) and isinstance(out.get(key), dict):
                out[key] = {**out[key], **value}
            else:
                out[key] = value
    return out


# ---------- formulas ----------

_LIMITED_RANGE = re.compile(r"(Collection!\$?[A-Z]+\$?2):(\$?[A-Z]+)\$?(?:500|1000)\b")


def open_ended(formula: str) -> str:
    """Make Collection ranges run to the end of the tab (DECISIONS.md)."""
    return _LIMITED_RANGE.sub(r"\1:\2", formula)


CLUSTER_NEEDED = "C14:C21,G14:G18,C26:C31,G23,G28:G30"
CLUSTER_OWNED = "D14:D21,H14:H18,D26:D31,H23,H28:H30"
CLUSTER_CARDS = "B14:B21,F14:F18,B26:B31,F23,F28:F30"

TYPE_ICONS = (
    '"Grass","🌿","Fire","🔥","Water","💧","Lightning","⚡","Psychic","🔮","Fighting","👊",'
    '"Darkness","🌙","Metal","⚙️","Dragon","🐉","Colorless","⭐"'
)

DECK_FORMULAS = {
    "C4": (
        '=IFERROR(TEXTJOIN("   ",TRUE,MAP(UNIQUE(FILTER(Collection!C2:C500,'
        '(Collection!B2:B500="Pokémon")*ISNUMBER(MATCH(Collection!A2:A500,B14:B21,0)))),'
        f'LAMBDA(t,SWITCH(t,{TYPE_ICONS},"")&" "&t))),"")'
    ),
    "C6": f'=IF(COUNTA({CLUSTER_CARDS})=0,"—",IF(D6=0,"My deck","WIP"))',
    "D6": f"=LET(n,VSTACK({CLUSTER_NEEDED}),o,VSTACK({CLUSTER_OWNED}),SUMPRODUCT((n>o)*(n-o)))",
    "B9": f'=LET(t,SUM({CLUSTER_NEEDED}),IF(t=60,"60 cards",t&" / 60 cards"))',
    "C9": (
        f"=LET(n,VSTACK({CLUSTER_CARDS}),q,VSTACK({CLUSTER_NEEDED}),"
        'bad,SUMPRODUCT((LEFT(n,6)<>"Basic ")*(q>4)),'
        'IF(bad=0,"Max 4 copies",bad&" over 4 copies"))'
    ),
    "E9": (
        "=IF(SUMPRODUCT(ISNUMBER(MATCH(B14:B21,FILTER(Collection!A2:A500,"
        'Collection!D2:D500="Basic"),0))*C14:C21)>0,"Basic Pokémon","No Basic Pokémon")'
    ),
    "B12": '="Pokémon · "&SUM(C14:C21)',
    "F12": '="Supporters · "&SUM(G14:G18)',
    "F21": '="Tools · "&SUM(G23)',
    "B24": '="Items · "&SUM(C26:C31)',
    "F26": '="Energy · "&SUM(G28:G30)',
    "D14": (
        "=MAP(B14:B21,J14:J21,LAMBDA(c,k,SUMPRODUCT((Collection!A$2:A$1000=c)*"
        'ISNUMBER(FIND(";"&Collection!F$2:F$1000&" "&Collection!G$2:G$1000&";",";"&k&";"))*'
        "Collection!E$2:E$1000)))"
    ),
    "H14": "=MAP(F14:F18,LAMBDA(c,SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)))",
    "H23": "=MAP(F23,LAMBDA(c,SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)))",
    "D26": "=MAP(B26:B31,LAMBDA(c,SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)))",
    "H28": "=MAP(F28:F30,LAMBDA(c,SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)))",
}

# Commands tab: rewritten for the CLI (DECISIONS.md). One line per command,
# from SPEC.md section 5. No /prices.
COMMAND_ROWS = [
    ("addSingle", "Add cards bought or received one at a time, and log them in History."),
    ("addBooster", "Log an opened pack on Boosters and add its cards to Collection."),
    ("remove", "Remove copies of a card by name or Collection row (1 by default, or all)."),
    ("trade", "Cards given x cards received, in one step, any ratio."),
    ("find", "How many copies you own and which decks use them."),
    ("addBuild", "Track a deck from export text, without changing Collection."),
    ("addDeck", "A bought deck: track it and add all its cards to Collection."),
    ("upgrade", "Record tested swaps on a deck (last 10 kept on its tab)."),
    ("deleteDeck", "Delete a deck's tab and its Decks row. Collection is not touched."),
    ("check", "Re-check a deck's rules and legality; set Legality checked to today."),
    ("missing", "The cards a deck still needs, with counts."),
    ("export", "A deck as Pokémon TCG Live text."),
    ("stats", "A summary of the collection, decks and boosters."),
    ("undo", "Reverse the latest change that isn't undone yet."),
    ("help <command>", "Explain one command in depth."),
    ("home", "Show the Home menu."),
]

# ---------- A1 helpers ----------


def a1(ref: str) -> tuple[int, int]:
    """'B14' -> (row 13, column 1), zero-based."""
    match = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not match:
        raise ValueError(ref)
    letters, digits = match.groups()
    col = 0
    for ch in letters:
        col = col * 26 + ord(ch) - 64
    return int(digits) - 1, col - 1


def grid(sheet: int, ref: str, end: str | None = None, open_rows: bool = False) -> dict:
    """GridRange for 'B2' or 'B2'..'G5'; open_rows runs to the bottom of the tab."""
    r1, c1 = a1(ref)
    r2, c2 = a1(end or ref)
    g = {"sheetId": sheet, "startRowIndex": r1, "startColumnIndex": c1, "endColumnIndex": c2 + 1}
    if not open_rows:
        g["endRowIndex"] = r2 + 1
    return g


def value(v) -> dict:
    if isinstance(v, str) and v.startswith("="):
        return {"formulaValue": open_ended(v)}
    if isinstance(v, (int, float)):
        return {"numberValue": v}
    return {"stringValue": str(v)}


def put(sheet: int, ref: str, v=None, fmt: dict | None = None) -> dict:
    """Write one cell's value and/or format."""
    cell: dict = {}
    fields = []
    if v is not None:
        cell["userEnteredValue"] = value(v)
        fields.append("userEnteredValue")
    if fmt:
        cell["userEnteredFormat"] = fmt
        fields.append("userEnteredFormat")
    row, col = a1(ref)
    return {
        "updateCells": {
            "start": {"sheetId": sheet, "rowIndex": row, "columnIndex": col},
            "rows": [{"values": [cell]}],
            "fields": ",".join(fields),
        }
    }


def put_row(sheet: int, ref: str, values: list, fmt: dict | None = None) -> dict:
    """Write values left to right from `ref`, all with the same format."""
    row, col = a1(ref)
    cells = []
    for v in values:
        cell: dict = {}
        if v is not None:
            cell["userEnteredValue"] = value(v)
        if fmt:
            cell["userEnteredFormat"] = fmt
        cells.append(cell)
    fields = ["userEnteredValue"] + (["userEnteredFormat"] if fmt else [])
    return {
        "updateCells": {
            "start": {"sheetId": sheet, "rowIndex": row, "columnIndex": col},
            "rows": [{"values": cells}],
            "fields": ",".join(fields),
        }
    }


def fmt_range(sheet: int, ref: str, end: str | None, fmt: dict, open_rows: bool = False) -> dict:
    return {
        "repeatCell": {
            "range": grid(sheet, ref, end, open_rows),
            "cell": {"userEnteredFormat": fmt},
            "fields": "userEnteredFormat",
        }
    }


def widths(sheet: int, pixels: list[int]) -> list[dict]:
    return [
        {
            "updateDimensionProperties": {
                "range": {
                    "sheetId": sheet,
                    "dimension": "COLUMNS",
                    "startIndex": i,
                    "endIndex": i + 1,
                },
                "properties": {"pixelSize": px},
                "fields": "pixelSize",
            }
        }
        for i, px in enumerate(pixels)
    ]


def merge_cells(sheet: int, ref: str, end: str) -> dict:
    return {"mergeCells": {"range": grid(sheet, ref, end), "mergeType": "MERGE_ALL"}}


def rule(rng: dict, condition: dict, bg: dict, fg: dict) -> dict:
    return {
        "addConditionalFormatRule": {
            "index": 0,
            "rule": {
                "ranges": [rng],
                "booleanRule": {
                    "condition": condition,
                    "format": {"backgroundColor": bg, "textFormat": {"foregroundColor": fg}},
                },
            },
        }
    }


def cond(kind: str, v: str) -> dict:
    return {"type": kind, "values": [{"userEnteredValue": v}]}


def bar_chart(
    sheet: int,
    title: str,
    labels: tuple[str, str],
    counts: tuple[str, str],
    anchor: str,
    height: int,
    colours: list[dict],
) -> dict:
    row, col = a1(anchor)
    return {
        "addChart": {
            "chart": {
                "spec": {
                    "title": title,
                    "fontName": "Roboto",
                    "hiddenDimensionStrategy": "SKIP_HIDDEN_ROWS_AND_COLUMNS",
                    "basicChart": {
                        "chartType": "BAR",
                        "legendPosition": "NO_LEGEND",
                        "headerCount": 1,
                        "axis": [{"position": "BOTTOM_AXIS"}, {"position": "LEFT_AXIS"}],
                        "domains": [
                            {"domain": {"sourceRange": {"sources": [grid(sheet, *labels)]}}}
                        ],
                        "series": [
                            {
                                "series": {"sourceRange": {"sources": [grid(sheet, *counts)]}},
                                "targetAxis": "BOTTOM_AXIS",
                                "dataLabel": {"type": "DATA"},
                                "styleOverrides": [
                                    {"index": i, "color": c} for i, c in enumerate(colours)
                                ],
                            }
                        ],
                    },
                },
                "position": {
                    "overlayPosition": {
                        "anchorCell": {"sheetId": sheet, "rowIndex": row, "columnIndex": col},
                        "widthPixels": 480,
                        "heightPixels": height,
                    }
                },
            }
        }
    }


# ---------- the tabs ----------


def _sheet_setup() -> list[dict]:
    reqs: list[dict] = [
        {
            "updateSpreadsheetProperties": {
                "properties": {"locale": LOCALE, "timeZone": TIME_ZONE},
                "fields": "locale,timeZone",
            }
        },
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": DECKS,
                    "title": "Decks",
                    "index": 0,
                    "gridProperties": {"hideGridlines": True},
                },
                "fields": "title,index,gridProperties.hideGridlines",
            }
        },
    ]
    frozen = {COLLECTION: 1, BOOSTERS: 1, HISTORY: 1, COMMANDS: 4}
    hidden = {DECK_TEMPLATE, STATS}
    for index, (sheet_id, title) in enumerate(TABS):
        if sheet_id == DECKS:
            continue
        reqs.append(
            {
                "addSheet": {
                    "properties": {
                        "sheetId": sheet_id,
                        "title": title,
                        "index": index,
                        "gridProperties": {
                            "rowCount": 1000,
                            "columnCount": 26,
                            "frozenRowCount": frozen.get(sheet_id, 0),
                            "hideGridlines": sheet_id in hidden,
                        },
                    }
                }
            }
        )
    return reqs


def _decks() -> list[dict]:
    s = DECKS
    return [
        put_row(s, "B2", ["ID", "Deck", "Status", "Missing", "Types", "Legality"], HEADER),
        fmt_range(s, "B3", "B3", merge(BOLD, LEFT), open_rows=True),
        fmt_range(
            s,
            "E3",
            "E3",
            merge(LEFT, {"numberFormat": {"type": "NUMBER", "pattern": "0"}}),
            open_rows=True,
        ),
        fmt_range(s, "G3", "G3", text_colour(GREEN, bold=True), open_rows=True),
        *widths(s, [24, 50, 160, 90, 72, 260, 170]),
        rule(grid(s, "D3", open_rows=True), cond("TEXT_EQ", "My deck"), GREEN_BG, GREEN),
        rule(grid(s, "D3", open_rows=True), cond("TEXT_EQ", "WIP"), WIP_BG, WIP),
    ]


def _collection() -> list[dict]:
    s = COLLECTION
    header = ["Card", "Category", "Type", "Stage", "Owned", "Set", "No.", "Reg. mark", "Notes"]
    reqs = [put_row(s, "A1", header, HEADER), *widths(s, [190, 100, 100, 80, 70, 190, 90, 80, 340])]
    for name, (bg, fg) in CATEGORY_COLOURS.items():
        reqs.append(rule(grid(s, "B2", open_rows=True), cond("TEXT_EQ", name), bg, fg))
    return reqs


def _boosters() -> list[dict]:
    s = BOOSTERS
    header = ["ID", "Date", "Set", "Paid", "Cards", "Pulled value", "Difference", "Notes"]
    return [
        put_row(s, "A1", header, HEADER),
        fmt_range(s, "A2", "A2", merge(BOLD, {"numberFormat": {"type": "TEXT"}}), open_rows=True),
        fmt_range(s, "B2", "B2", DATE, open_rows=True),
        fmt_range(s, "D2", "D2", EUR, open_rows=True),
        fmt_range(s, "E2", "E2", LEFT, open_rows=True),
        fmt_range(s, "F2", "G2", EUR_SIGNED, open_rows=True),
        *widths(s, [70, 110, 160, 80, 70, 110, 110, 420]),
        rule(grid(s, "G2", open_rows=True), cond("NUMBER_GREATER_THAN_EQ", "0"), GREEN_BG, GREEN),
        rule(grid(s, "G2", open_rows=True), cond("NUMBER_LESS", "0"), RED_BG, RED),
    ]


def _history() -> list[dict]:
    s = HISTORY
    header = ["Date", "Command", "Card", "Set", "No.", "Change", "Owned after", "Paid", "Notes"]
    return [
        put_row(s, "A1", header, HEADER),
        fmt_range(s, "A2", "A2", DATE_TIME, open_rows=True),
        fmt_range(
            s,
            "F2",
            "F2",
            merge(LEFT, {"numberFormat": {"type": "NUMBER", "pattern": "+0;-0;0"}}),
            open_rows=True,
        ),
        fmt_range(s, "G2", "G2", LEFT, open_rows=True),
        fmt_range(s, "H2", "H2", merge(LEFT, EUR), open_rows=True),
        *widths(s, [140, 100, 190, 170, 80, 80, 80, 80, 300]),
        rule(grid(s, "F2", open_rows=True), cond("NUMBER_GREATER", "0"), GREEN_BG, GREEN),
        rule(grid(s, "F2", open_rows=True), cond("NUMBER_LESS", "0"), RED_BG, RED),
    ]


def _deck_template() -> list[dict]:
    s = DECK_TEMPLATE
    f = DECK_FORMULAS
    reqs = [
        put(s, "B2", "Deck name", {"textFormat": {"bold": True, "fontSize": 16}}),
        put(s, "B3", "ID", LABEL),
        put(s, "C3", fmt=merge(LEFT, BOLD)),
        put(s, "B4", "Types", LABEL),
        put(s, "C4", f["C4"]),
        put(s, "B5", "Last changed", LABEL),
        put(s, "C5", fmt=DATE),
        put(s, "B6", "Status", LABEL),
        put(s, "C6", f["C6"], BOLD),
        put(
            s,
            "D6",
            f["D6"],
            merge(LEFT, LABEL, {"numberFormat": {"type": "NUMBER", "pattern": '0 "missing"'}}),
        ),
        put(s, "B7", "Legality", LABEL),
        put(s, "C7", fmt=text_colour(GREEN, bold=True)),
        put(s, "D7", fmt=text_colour(GREEN, bold=True)),
        put(s, "B8", "Legality checked", LABEL),
        put(s, "C8", fmt=DATE),
        put(s, "B9", f["B9"]),
        put(s, "C9", f["C9"]),
        put(s, "E9", f["E9"]),
        # Clusters: title, header, then the Owned formula in the first row.
        put(s, "B12", f["B12"], TITLE),
        put(s, "F12", f["F12"], TITLE),
        put_row(s, "B13", ["Card", "Needed", "Owned"], HEADER),
        put_row(s, "F13", ["Card", "Needed", "Owned"], HEADER),
        put(s, "J13", "Printings", HEADER),
        put(s, "D14", f["D14"]),
        put(s, "H14", f["H14"]),
        put(s, "F21", f["F21"], TITLE),
        put_row(s, "F22", ["Card", "Needed", "Owned"], HEADER),
        put(s, "H23", f["H23"]),
        put(s, "B24", f["B24"], TITLE),
        put_row(s, "B25", ["Card", "Needed", "Owned"], HEADER),
        put(s, "D26", f["D26"]),
        put(s, "F26", f["F26"], TITLE),
        put_row(s, "F27", ["Card", "Needed", "Owned"], HEADER),
        put(s, "H28", f["H28"]),
        # Swaps block: B34 title, B35 header, rows 36-45, newest first.
        put(s, "B34", "Swaps", TITLE),
        put_row(s, "B35", ["Date", "In"], HEADER),
        put(s, "F35", "Out", HEADER),
        fmt_range(s, "B36", "B45", DATE),
        put(s, "B36", "No swaps yet", merge(DATE, text_colour(FAINT))),
        fmt_range(s, "C36", "C45", text_colour(GREEN)),
        fmt_range(s, "F36", "F45", text_colour(RED)),
        *widths(s, [24, 190, 72, 72, 32, 190, 72, 72, 32, 320]),
        # Printings (column J) is a collapsed group.
        {
            "addDimensionGroup": {
                "range": {"sheetId": s, "dimension": "COLUMNS", "startIndex": 9, "endIndex": 10}
            }
        },
        {
            "updateDimensionGroup": {
                "dimensionGroup": {
                    "range": {
                        "sheetId": s,
                        "dimension": "COLUMNS",
                        "startIndex": 9,
                        "endIndex": 10,
                    },
                    "depth": 1,
                    "collapsed": True,
                },
                "fields": "collapsed",
            }
        },
    ]
    for ref, end in [
        ("C4", "H4"),
        ("C5", "E5"),
        ("D6", "E6"),
        ("D7", "F7"),
        ("C8", "E8"),
        ("C9", "D9"),
        ("E9", "G9"),
    ]:
        reqs.append(merge_cells(s, ref, end))
    reqs += [merge_cells(s, f"C{r}", f"E{r}") for r in range(35, 46)]
    reqs += [
        rule(grid(s, "C6"), cond("TEXT_EQ", "My deck"), GREEN_BG, GREEN),
        rule(grid(s, "C6"), cond("TEXT_EQ", "WIP"), WIP_BG, WIP),
        rule(grid(s, "B9"), cond("TEXT_EQ", "60 cards"), GREEN_BG, GREEN),
        rule(grid(s, "B9"), cond("CUSTOM_FORMULA", '=B9<>"60 cards"'), RED_BG, RED),
        rule(grid(s, "C9"), cond("TEXT_EQ", "Max 4 copies"), GREEN_BG, GREEN),
        rule(grid(s, "C9"), cond("CUSTOM_FORMULA", '=C9<>"Max 4 copies"'), RED_BG, RED),
        rule(grid(s, "E9"), cond("TEXT_EQ", "Basic Pokémon"), GREEN_BG, GREEN),
        rule(grid(s, "E9"), cond("TEXT_STARTS_WITH", "No "), RED_BG, RED),
    ]
    return reqs


TYPE_CHART_COLOURS = [
    rgb(0.29411766, 0.68235296, 0.3137255),
    rgb(0.89411765, 0.22352941, 0.20784314),
    rgb(0.11764706, 0.5294118, 0.89411765),
    rgb(0.9882353, 0.84313726, 0.20784314),
    rgb(0.5568628, 0.13725491, 0.6666667),
    rgb(0.62352943, 0.32156864, 0.17254902),
    rgb(0.21568628, 0.27450982, 0.30980393),
    rgb(0.61960787, 0.61960787, 0.61960787),
    rgb(0.78431374, 0.6313726, 0.15294118),
    rgb(0.7372549, 0.7372549, 0.7372549),
]
CATEGORY_CHART_COLOURS = [
    rgb(0.22745098, 0.50980395, 0.9647059),
    rgb(0.972549, 0.4509804, 0.08235294),
    rgb(0.07450981, 0.72156864, 0.6509804),
    rgb(0.65882355, 0.32941177, 0.96862745),
    rgb(0.12941177, 0.77254903, 0.36862746),
    rgb(0.91764706, 0.7019608, 0.02745098),
]


def _stats() -> list[dict]:
    s = STATS
    reqs = [
        put_row(s, "B2", ["Boosters opened", "Cards from boosters"], LABEL),
        put_row(
            s,
            "B3",
            ["=COUNTA(Boosters!A2:A)", "=SUM(Boosters!E2:E)"],
            merge(LEFT, {"textFormat": {"bold": True, "fontSize": 20}}),
        ),
        put(s, "B6", "Pokémon by type", TITLE),
        put_row(s, "B7", ["Type", "Cards"], HEADER),
        put(s, "B20", "Cards by category", TITLE),
        put_row(s, "B21", ["Category", "Cards"], HEADER),
        *widths(s, [24, 160, 160]),
    ]
    for i, t in enumerate(TYPES):
        r = 8 + i
        reqs.append(
            put_row(
                s,
                f"B{r}",
                [t, f'=SUMIFS(Collection!E:E,Collection!C:C,B{r},Collection!B:B,"Pokémon")'],
            )
        )
    for i, c in enumerate(CATEGORIES):
        r = 22 + i
        reqs.append(put_row(s, f"B{r}", [c, f"=SUMIF(Collection!B:B,B{r},Collection!E:E)"]))
    reqs += [
        bar_chart(
            s, "Pokémon cards by type", ("B7", "B17"), ("C7", "C17"), "D6", 320, TYPE_CHART_COLOURS
        ),
        bar_chart(
            s,
            "Cards by category",
            ("B21", "B27"),
            ("C21", "C27"),
            "D20",
            260,
            CATEGORY_CHART_COLOURS,
        ),
    ]
    return reqs


def _commands() -> list[dict]:
    s = COMMANDS
    reqs = [
        put(s, "A1", "Commands", {"textFormat": {"bold": True, "fontSize": 16}}),
        put(s, "B1", "Sheet version", LABEL),
        put(s, "C1", VERSION, BOLD),
        put(
            s,
            "A2",
            "Type these in the pokemon-tcg-manager app. This sheet is managed by the "
            "app: change it through the app, so History stays complete.",
            LABEL,
        ),
        put_row(s, "A4", ["Command", "What it does"], HEADER),
        *widths(s, [160, 560, 80]),
    ]
    for i, (name, what) in enumerate(COMMAND_ROWS):
        reqs.append(put_row(s, f"A{5 + i}", [name, what]))
    return reqs


def build_requests() -> list[dict]:
    """Every request that turns a new, empty spreadsheet into the v1 sheet."""
    return [
        *_sheet_setup(),
        *_decks(),
        *_collection(),
        *_deck_template(),
        *_stats(),
        *_boosters(),
        *_history(),
        *_commands(),
    ]


EXPECTED_TABS = [title for _, title in TABS]
