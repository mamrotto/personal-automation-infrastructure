# Catalog Monitoring Engine

## Pipeline and evidence
The pipeline downloads HTTPS PDFs, validates signature/size, records source URL and original PDF SHA-256, inventories every page, renders a PNG per page, computes each image SHA-256, and runs Arabic/English OCR as a discovery aid.

```bash
python -m pip install -e ".[ocr]"
# Install Tesseract with ara/eng language data and Poppler at OS level.
python catalog-monitoring/source_probe.py --sources catalog-monitoring/sources.json --output catalog-source-probes.json
python catalog-monitoring/run_catalog.py "https://example.org/catalog.pdf" --pdf data/catalog.pdf --output output/catalog-audit --lang eng+ara --brands catalog-monitoring/brands.example.json
python catalog-monitoring/visual_review_gate.py --audit output/catalog-audit/audit.json --manifest output/catalog-audit/visual-review-manifest.csv
```

## Source registry
`sources.json` is the source of truth for confirmed public source URLs. The probe records DNS, TLS, HTTP status/content type, and a bounded content-sample hash for PDF sources. It does not pretend an unconfigured source was tested. Ilofo remains explicitly unconfigured until its exact URL/path is supplied; the CDN URL is marked unconfirmed because it was found in an existing workflow, not verified as the exact failing Requests URL.

## Visual-review acceptance
OCR is never visual confirmation. Every page begins in `PENDING`. A reviewer must update each manifest row with `visual_review_status=REVIEWED`, `visual_verdict=match|no_match|unclear`, reviewer identifier, UTC timestamp, and confirmed brands/notes. The acceptance gate fails if page counts do not reconcile, any page is missing/duplicated, a page remains pending, or a review is unclear/incomplete. A catalog is not accepted merely because download, rendering, or OCR succeeded. An unclear page blocks acceptance and must be resolved before claiming a complete negative result.

Artifacts contain original PDF SHA-256 and per-page image SHA-256. Source probes are point-in-time snapshots and must be rerun to refresh them. Never place credentials, cookies, tokens, or private URLs in this public repository.
