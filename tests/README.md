# Automated tests

The CI suite covers:
- Journal Price cross-join row counts and source-price preservation.
- XLSX write/read round-trip.
- Rejection of invalid input and date ranges.
- PDF audit's missing-file handling.
- Browser helper's HTTPS-only guard.
- Repository baseline documents and secret-example sanity.

Run locally with: `python -m pip install -e ".[test]"` then `python -m pytest -q`.
