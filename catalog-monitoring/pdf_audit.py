"""Local PDF page inventory using pdfplumber (no network or OCR)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def audit_pdf(pdf_path: str | Path) -> dict[str, object]:
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError("Install the pdf extra: pip install -e '.[pdf]'") from exc

    pages: list[dict[str, object]] = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append({
                "page": number,
                "width": round(float(page.width), 2),
                "height": round(float(page.height), 2),
                "text_characters": len(text.strip()),
                "likely_image_only": len(text.strip()) < 20,
                "visual_review_required": True,
            })
    return {
        "file": path.name,
        "page_count": len(pages),
        "pages": pages,
        "limitations": [
            "This is a page inventory, not visual inspection.",
            "likely_image_only is a heuristic, not proof that a page is scanned.",
            "Review every page image visually; OCR can miss logos and stylized text.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory PDF pages and text coverage")
    parser.add_argument("pdf")
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    report = audit_pdf(args.pdf)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
