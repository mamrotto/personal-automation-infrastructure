"""Build Journal Price rows and XLSX files from explicit CSV item prices."""
from __future__ import annotations
import argparse
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, Mapping, Sequence


def build_rows(items: Sequence[Mapping[str, object]], account_relations: Sequence[str],
               from_date: str, to_date: str, currency: str = "EGP",
               unit_id: str = "PCS") -> list[dict[str, object]]:
    """Create all list × item combinations without changing source prices."""
    if not items:
        raise ValueError("At least one item is required")
    if not account_relations:
        raise ValueError("At least one account relation is required")
    if len(set(account_relations)) != len(account_relations):
        raise ValueError("Account relations must be unique")
    if any(not str(x).strip() for x in account_relations):
        raise ValueError("Account relations cannot be blank")
    try:
        start, end = date.fromisoformat(from_date), date.fromisoformat(to_date)
    except ValueError as exc:
        raise ValueError("Dates must use YYYY-MM-DD") from exc
    if start > end:
        raise ValueError("FromDate cannot be after ToDate")
    normalized: list[tuple[str, Decimal]] = []
    seen: set[str] = set()
    for item in items:
        code = str(item.get("ItemRelation", "")).strip()
        if not code or code in seen:
            raise ValueError("ItemRelation must be present and unique")
        seen.add(code)
        try:
            price = Decimal(str(item["Amount"]))
        except (KeyError, InvalidOperation) as exc:
            raise ValueError(f"Invalid Amount for item {code}") from exc
        if not price.is_finite() or price < 0:
            raise ValueError(f"Amount must be finite and non-negative for item {code}")
        normalized.append((code, price))
    rows = []
    for account in account_relations:
        for code, price in normalized:
            rows.append({
                "JournalName": "Price", "JournalNum": "", "Name": "Price",
                "relation": "Price (sales)", "AccountCode": "Group", "ItemCode": "Table",
                "QuantityAmountFrom": 1, "UnitId": unit_id, "Percent1": 0,
                "PriceUnit": 1, "Currency": currency, "DeliveryTime": 0,
                "SearchAgain": "Yes", "Module": 1,
                "FromDate": start.strftime("%d/%m/%Y"),
                "ToDate": end.strftime("%d/%m/%Y"),
                "ItemRelation": code, "AccountRelation": account, "Amount": price,
            })
    return rows


def write_xlsx(rows: Iterable[Mapping[str, object]], output_path: str | Path) -> Path:
    try:
        from openpyxl import Workbook
    except ImportError as exc:
        raise RuntimeError("Install with: pip install -e '.[excel]'") from exc
    records = list(rows)
    if not records:
        raise ValueError("No rows to write")
    headers = list(records[0])
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Journal Price"
    sheet.append(headers)
    for record in records:
        sheet.append([record.get(header) for header in headers])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Journal Price XLSX from CSV")
    parser.add_argument("source_csv", help="CSV columns: ItemRelation,Amount")
    parser.add_argument("output_xlsx")
    parser.add_argument("--lists", required=True, help="Comma-separated AccountRelation values")
    parser.add_argument("--from-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--to-date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--currency", default="EGP")
    parser.add_argument("--unit", default="PCS")
    args = parser.parse_args()
    with Path(args.source_csv).open(newline="", encoding="utf-8-sig") as stream:
        items = list(csv.DictReader(stream))
    rows = build_rows(items, [x.strip() for x in args.lists.split(",")],
                      args.from_date, args.to_date, args.currency, args.unit)
    output = write_xlsx(rows, args.output_xlsx)
    print(f"Created {len(rows)} rows: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
