"""Catalog pipeline: safe download, page inventory, OCR, and brand text matching."""
from __future__ import annotations
import json,re
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request,urlopen
def download_pdf(url: str,destination: str,max_bytes: int=40_000_000) -> Path:
    parsed=urlparse(url)
    if parsed.scheme!="https" or not parsed.netloc: raise ValueError("Only HTTPS catalog URLs are accepted")
    req=Request(url,headers={"User-Agent":"PersonalAutomationInfrastructure/0.1"})
    with urlopen(req,timeout=30) as r:
        ctype=r.headers.get("Content-Type","").lower()
        if "pdf" not in ctype and not url.lower().split("?")[0].endswith(".pdf"): raise ValueError(f"Expected PDF content, received {ctype or 'unknown'}")
        data=r.read(max_bytes+1)
    if len(data)>max_bytes: raise ValueError("PDF exceeds configured size limit")
    if not data.startswith(b"%PDF-"): raise ValueError("Downloaded content is not a valid PDF header")
    path=Path(destination); path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data); return path
def inventory_and_ocr(pdf_path: str,output_dir: str,lang: str="eng+ara") -> dict:
    try: import pdfplumber
    except ImportError as e: raise RuntimeError("Install .[ocr]") from e
    try: import pytesseract
    except ImportError as e: raise RuntimeError("Install .[ocr] and system Tesseract") from e
    try: from pdf2image import convert_from_path
    except ImportError as e: raise RuntimeError("Install .[ocr] and Poppler") from e
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True); pages=[]
    with pdfplumber.open(pdf_path) as pdf:
        for n,page in enumerate(pdf.pages,1):
            embedded=(page.extract_text() or "").strip()
            image=convert_from_path(pdf_path,dpi=160,first_page=n,last_page=n)[0]
            image_path=out/f"page-{n:03}.png"; image.save(image_path,format="PNG")
            text=pytesseract.image_to_string(image,lang=lang).strip()
            pages.append({"page":n,"width":page.width,"height":page.height,"embedded_text_chars":len(embedded),
              "ocr_text":text,"image":str(image_path),"visual_review_required":True,
              "ocr_status":"completed" if text else "empty_or_unreadable"})
    report={"file":Path(pdf_path).name,"page_count":len(pages),"pages":pages,
      "visual_review":"NOT_PERFORMED_BY_THIS_PIPELINE",
      "limitations":["OCR is not visual brand/logo verification.","Every page image requires human/vision review.","Empty OCR is not proof of product absence."]}
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report
def match_brands(text: str,brands: list[str]) -> list[str]:
    normalized=re.sub(r"[^\w]+"," ",text.casefold()); found=[]
    for brand in brands:
        needle=re.sub(r"[^\w]+"," ",brand.casefold()).strip()
        if needle and re.search(r"(?<!\w)"+re.escape(needle)+r"(?!\w)",normalized): found.append(brand)
    return found
