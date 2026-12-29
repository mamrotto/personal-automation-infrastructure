"""Strict catalog acceptance: audit and manifest must agree page-by-page."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

def validate(audit_path: str, manifest_path: str) -> list[str]:
    audit = json.loads(Path(audit_path).read_text(encoding="utf-8"))
    with Path(manifest_path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    errors = []; expected = int(audit.get("page_count", 0))
    if expected <= 0: errors.append("PDF page_count is zero or missing.")
    pages = {}
    for row in rows:
        try: n = int(row.get("page", ""))
        except (TypeError, ValueError):
            errors.append("Manifest contains an invalid page number."); continue
        if n in pages: errors.append(f"Manifest contains duplicate page {n}.")
        pages[n] = row
    audit_pages = {}
    for item in audit.get("pages", []):
        try: n = int(item.get("page", 0))
        except (TypeError, ValueError): n = 0
        if n in audit_pages: errors.append(f"Audit contains duplicate page {n}.")
        audit_pages[n] = item
    wanted = set(range(1, expected + 1))
    if set(pages) != wanted: errors.append("Manifest page numbers are missing, duplicated, or out of range.")
    if set(audit_pages) != wanted: errors.append("Audit page numbers are missing, duplicated, or out of range.")
    if len(rows) != expected: errors.append(f"Manifest rows {len(rows)} do not equal PDF pages {expected}.")
    if audit.get("visual_review") != "COMPLETE": errors.append("Audit visual_review is not COMPLETE.")
    for n in sorted(wanted & set(pages) & set(audit_pages)):
        row, ap = pages[n], audit_pages[n]
        digest = row.get("image_sha256", "")
        if not digest or digest != ap.get("image_sha256"):
            errors.append(f"Page {n}: manifest/audit SHA-256 mismatch.")
        if row.get("visual_review_status", "").strip().upper() != "REVIEWED":
            errors.append(f"Page {n}: manifest status is not REVIEWED.")
        if ap.get("visual_review_status", "").strip().upper() != "REVIEWED":
            errors.append(f"Page {n}: audit status is not REVIEWED.")
        if row.get("visual_verdict", "").strip().lower() != str(ap.get("visual_verdict", "")).lower():
            errors.append(f"Page {n}: visual verdict differs between manifest and audit.")
        if row.get("visual_verdict", "").strip().lower() == "unclear":
            errors.append(f"Page {n}: unclear visual review blocks acceptance.")
        if not row.get("reviewer", "").strip() or not row.get("reviewed_at_utc", "").strip():
            errors.append(f"Page {n}: reviewer and reviewed_at_utc are required.")
        if row.get("visually_confirmed_brands", "").strip() != "; ".join(ap.get("visually_confirmed_brands", [])):
            errors.append(f"Page {n}: confirmed brands differ between manifest and audit.")
    return errors

def main():
    p = argparse.ArgumentParser(); p.add_argument("--audit", required=True); p.add_argument("--manifest", required=True); a = p.parse_args()
    errors = validate(a.audit, a.manifest)
    if errors:
        print("CATALOG ACCEPTANCE: FAIL")
        for e in errors: print(" - " + e)
        raise SystemExit(1)
    print("CATALOG ACCEPTANCE: PASS — audit and manifest agree for every visually reviewed page.")
if __name__ == "__main__": main()
