"""Acceptance gate: OCR completion never substitutes for page-by-page visual review."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path

def validate(audit_path: str, manifest_path: str) -> list[str]:
    audit=json.loads(Path(audit_path).read_text(encoding="utf-8"))
    with Path(manifest_path).open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    errors=[]; expected=int(audit.get("page_count",0))
    if expected<=0: errors.append("PDF page_count is zero or missing.")
    if len(rows)!=expected: errors.append(f"Manifest rows {len(rows)} do not equal PDF pages {expected}.")
    pages={int(x["page"]):x for x in rows if x.get("page","").isdigit()}
    if set(pages)!=set(range(1,expected+1)): errors.append("Manifest page numbers are missing, duplicated, or out of range.")
    for n,row in sorted(pages.items()):
        status=row.get("visual_review_status","").strip().upper()
        reviewer=row.get("reviewer","").strip()
        reviewed_at=row.get("reviewed_at_utc","").strip()
        verdict=row.get("visual_verdict","").strip().lower()
        if status!="REVIEWED": errors.append(f"Page {n}: visual_review_status is not REVIEWED.")
        if not reviewer or not reviewed_at: errors.append(f"Page {n}: reviewer and reviewed_at_utc are required.")
        if verdict not in ("match","no_match","unclear"): errors.append(f"Page {n}: visual_verdict must be match/no_match/unclear.")
        if verdict=="unclear": errors.append(f"Page {n}: unclear visual review blocks acceptance.")
    if audit.get("visual_review")=="PENDING_FOR_EVERY_PAGE": errors.append("Audit still marks all pages pending visual review.")
    return errors

def main():
    p=argparse.ArgumentParser(); p.add_argument("--audit",required=True); p.add_argument("--manifest",required=True); a=p.parse_args()
    errors=validate(a.audit,a.manifest)
    if errors:
        print("CATALOG ACCEPTANCE: FAIL")
        for e in errors: print(" - "+e)
        raise SystemExit(1)
    print("CATALOG ACCEPTANCE: PASS — every PDF page has auditable visual review.")
if __name__=="__main__": main()
