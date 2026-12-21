from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("journal_price", ROOT / "excel-data" / "journal_price.py")
module = module_from_spec(spec)
spec.loader.exec_module(module)
build_rows, write_xlsx = module.build_rows, module.write_xlsx


def test_full_cross_join_and_source_prices():
    items = [
        {"ItemRelation": "A100", "Amount": "12.50"},
        {"ItemRelation": "A200", "Amount": "7"},
    ]
    rows = build_rows(items, ["LIST-1", "LIST-2", "LIST-3"], "2026-12-01", "2026-12-31")
    assert len(rows) == 6
    assert rows[0]["relation"] == "Price (sales)"
    assert [(r["AccountRelation"], r["ItemRelation"], str(r["Amount"])) for r in rows] == [
        ("LIST-1", "A100", "12.50"), ("LIST-1", "A200", "7"),
        ("LIST-2", "A100", "12.50"), ("LIST-2", "A200", "7"),
        ("LIST-3", "A100", "12.50"), ("LIST-3", "A200", "7"),
    ]


def test_xlsx_round_trip(tmp_path: Path):
    rows = build_rows([{"ItemRelation": "X1", "Amount": "9.25"}],
                      ["L1", "L2"], "2026-12-01", "2026-12-31")
    target = write_xlsx(rows, tmp_path / "journal.xlsx")
    sheet = load_workbook(target, data_only=True)["Journal Price"]
    assert sheet.max_row == 3
    headers = [cell.value for cell in sheet[1]]
    data = dict(zip(headers, [cell.value for cell in sheet[2]]))
    assert data["ItemRelation"] == "X1"
    assert data["AccountRelation"] == "L1"
    assert float(data["Amount"]) == 9.25


@pytest.mark.parametrize("items,lists,start,end", [
    ([], ["L1"], "2026-01-01", "2026-01-31"),
    ([{"ItemRelation": "A", "Amount": "1"}], [], "2026-01-01", "2026-01-31"),
    ([{"ItemRelation": "A", "Amount": "-1"}], ["L1"], "2026-01-01", "2026-01-31"),
    ([{"ItemRelation": "A", "Amount": "1"}], ["L1"], "2026-02-01", "2026-01-01"),
])
def test_invalid_inputs_are_rejected(items, lists, start, end):
    with pytest.raises(ValueError):
        build_rows(items, lists, start, end)
