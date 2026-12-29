"""Apply hash-bound visual decisions to both page manifest and audit atomically."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path

def apply(manifest_path: str, review_path: str, audit_path: str) -> tuple[int, int]:
    manifest = Path(manifest_path); audit_file = Path(audit_path)
    reviews = json.loads(Path(review_path).read_text(encoding="utf-8"))["reviewed_images"]
    audit = json.loads(audit_file.read_text(encoding="utf-8"))
    by_page = {}
    for item in reviews:
        page = int(item["page"])
        if page in by_page:
            raise ValueError(f"Duplicate review decision for page {page}")
        by_page[page] = item
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f); fields = list(reader.fieldnames or []); rows = list(reader)
    for required_field in ("visual_review_status", "visual_verdict", "visually_confirmed_brands", "reviewer", "reviewed_at_utc", "notes"):
        if required_field not in fields: fields.append(required_field)
    for row in rows:
        for field in fields: row.setdefault(field, "")
    if not fields or "page" not in fields or "image_sha256" not in fields:
        raise ValueError("Manifest missing page/image_sha256 columns")
    audit_pages = {int(p["page"]): p for p in audit.get("pages", [])}
    if len(audit_pages) != len(audit.get("pages", [])):
        raise ValueError("Audit contains duplicate page numbers")
    if len(rows) != int(audit.get("page_count", 0)) or len(audit_pages) != len(rows):
        raise ValueError("Audit, manifest and PDF page counts do not agree")
    applied = 0
    for row in rows:
        page = int(row["page"]); decision = by_page.get(page); audit_page = audit_pages.get(page)
        if audit_page is None:
            raise ValueError(f"Audit missing page {page}")
        image_hash = row.get("image_sha256", "")
        if not image_hash or audit_page.get("image_sha256") != image_hash:
            raise ValueError(f"Page {page}: manifest/audit image SHA-256 mismatch")
        if decision is None:
            raise ValueError(f"Page {page}: no hash-bound visual review decision")
        if decision.get("image_sha256") != image_hash:
            raise ValueError(f"Page {page}: review SHA-256 mismatch")
        if decision.get("visual_review_status") != "REVIEWED":
            raise ValueError(f"Page {page}: review is not REVIEWED")
        verdict = decision.get("visual_verdict", "").lower()
        if verdict not in ("match", "no_match", "unclear"):
            raise ValueError(f"Page {page}: invalid visual verdict")
        brands = decision.get("visually_confirmed_brands", [])
        for key, value in {
            "visual_review_status": "REVIEWED", "visual_verdict": verdict,
            "visually_confirmed_brands": "; ".join(brands),
            "reviewer": decision.get("reviewer", ""),
            "reviewed_at_utc": decision.get("reviewed_at_utc", ""),
            "notes": "Applied hash-bound visual review; manifest and audit updated together."
        }.items():
            row[key] = value
        audit_page.update({
            "visual_review_status": "REVIEWED", "visual_verdict": verdict,
            "visually_confirmed_brands": brands, "reviewer": decision.get("reviewer", ""),
            "reviewed_at_utc": decision.get("reviewed_at_utc", "")
        })
        applied += 1
    if set(by_page) != set(audit_pages):
        raise ValueError("Review decision pages do not exactly match audit pages")
    audit["visual_review"] = "COMPLETE"
    audit["visual_review_reviewed_pages"] = applied
    audit["visual_review_total_pages"] = len(rows)
    audit["visual_review_source"] = str(review_path)
    # Write both outputs only after all validation has passed.
    with manifest.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    audit_file.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Applied {applied}/{len(rows)} hash-matched page reviews to manifest and audit.")
    return applied, len(rows)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", required=True); p.add_argument("--reviews", required=True)
    p.add_argument("--audit", required=True); a = p.parse_args()
    applied, total = apply(a.manifest, a.reviews, a.audit)
    if applied != total: raise SystemExit(1)
if __name__ == "__main__": main()
