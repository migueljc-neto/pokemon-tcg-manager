import json
import re

import pytest

from pokemon_tcg_manager.sheet import layout


@pytest.fixture(scope="module")
def requests():
    return layout.build_requests()


def all_formulas(requests):
    text = json.dumps(requests, ensure_ascii=False)
    return re.findall(r'"formulaValue": "((?:[^"\\]|\\.)*)"', text)


def test_a1_conversion():
    assert layout.a1("A1") == (0, 0)
    assert layout.a1("B14") == (13, 1)
    assert layout.a1("J13") == (12, 9)
    assert layout.a1("AA3") == (2, 26)


def test_open_ended_ranges():
    assert layout.open_ended("=SUM(Collection!C2:C500)") == "=SUM(Collection!C2:C)"
    assert (
        layout.open_ended("SUMIF(Collection!A$2:A$1000,c,Collection!E$2:E$1000)")
        == "SUMIF(Collection!A$2:A,c,Collection!E$2:E)"
    )


def test_no_formula_has_a_row_limit_on_collection(requests):
    for formula in all_formulas(requests):
        assert not re.search(r"Collection!\$?[A-Z]+\$?\d+:\$?[A-Z]+\$?\d+", formula), formula


def test_every_spec_formula_cell_is_written(requests):
    text = json.dumps(requests, ensure_ascii=False)
    for name in ["MAP(", "LAMBDA(", "LET(", "VSTACK(", "SUMPRODUCT(", "TEXTJOIN(", "SWITCH("]:
        assert name in text


def test_tabs_in_spec_order(requests):
    adds = [r["addSheet"]["properties"] for r in requests if "addSheet" in r]
    titles = ["Decks"] + [p["title"] for p in sorted(adds, key=lambda p: p["index"])]
    assert titles == layout.EXPECTED_TABS
    assert layout.EXPECTED_TABS == [
        "Decks",
        "Collection",
        "Deck template",
        "Stats",
        "Boosters",
        "History",
        "Commands",
    ]


def test_every_request_uses_a_known_sheet(requests):
    known = {sid for sid, _ in layout.TABS}
    text = json.dumps(requests)
    for sid in re.findall(r'"sheetId": (\d+)', text):
        assert int(sid) in known


def test_locale_and_time_zone_set_first(requests):
    props = requests[0]["updateSpreadsheetProperties"]["properties"]
    assert props == {"locale": "en_GB", "timeZone": "Europe/Lisbon"}


def test_version_in_commands_c1(requests):
    c1 = layout.a1("C1")
    hits = [
        r
        for r in requests
        if "updateCells" in r
        and r["updateCells"]["start"]
        == {"sheetId": layout.COMMANDS, "rowIndex": c1[0], "columnIndex": c1[1]}
    ]
    assert hits[0]["updateCells"]["rows"][0]["values"][0]["userEnteredValue"] == {
        "stringValue": "v1"
    }


def test_no_prices_command_on_commands_tab():
    assert all("prices" not in name for name, _ in layout.COMMAND_ROWS)


def test_deck_template_merges_and_group(requests):
    merges = [r for r in requests if "mergeCells" in r]
    assert len(merges) == 18  # as in the reference sheet
    group = [r for r in requests if "updateDimensionGroup" in r][0]
    assert group["updateDimensionGroup"]["dimensionGroup"]["collapsed"] is True


def test_two_stats_charts(requests):
    charts = [r["addChart"]["chart"]["spec"]["title"] for r in requests if "addChart" in r]
    assert charts == ["Pokémon cards by type", "Cards by category"]


def test_payload_well_under_two_megabytes(requests):
    assert len(json.dumps(requests).encode()) < 200_000
