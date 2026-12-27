"""Catalog pipeline with page-level integrity hashes and explicit visual-review state."""
from __future__ import annotations
import csv,hashlib,json,re
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request,urlopen

def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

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

def match_brands(text: str,brands: list[str]|dict[str,list[str]]) -> list[str]:
    normalized=re.sub(r"[^\w]+"," ",text.casefold()); found=[]
    entries=brands.items() if isinstance(brands,dict) else ((name,[]) for name in brands)
    for brand,aliases in entries:
        for term in [brand]+(aliases or []):
            needle=re.sub(r"[^\w]+"," ",term.casefold()).strip()
            if needle and re.search(r"(?<!\w)"+re.escape(needle)+r"(?!\w)",normalized):
                found.append(brand); break
    return found

def inventory_and_ocr(pdf_path: str,output_dir: str,lang: str="eng+ara",brands: list[str]|dict[str,list[str]]|None=None,source_url: str|None=None) -> dict:
    try: import pdfplumber
    except ImportError as e: raise RuntimeError("Install .[ocr]") from e
    try: import pytesseract
    except ImportError as e: raise RuntimeError("Install .[ocr] and system Tesseract") from e
    try: from pdf2image import convert_from_path
    except ImportError as e: raise RuntimeError("Install .[ocr] and Poppler") from e
    pdf=Path(pdf_path); out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    pages=[]; for_review=[]; pdf_hash=sha256_file(pdf)
    with pdfplumber.open(pdf) as doc:
        for n,page in enumerate(doc.pages,1):
            embedded=(page.extract_text() or "").strip()
            image=convert_from_path(str(pdf),dpi=160,first_page=n,last_page=n)[0]
            image_path=out/f"page-{n:03}.png"; image.save(image_path,format="PNG")
            image_hash=sha256_file(image_path)
            text=pytesseract.image_to_string(image,lang=lang).strip()
            matches=match_brands(text,brands or {})
            pages.append({"page":n,"width":page.width,"height":page.height,"embedded_text_chars":len(embedded),
              "ocr_text":text,"ocr_brand_matches":matches,"image":str(image_path),"image_sha256":image_hash,
              "visual_review_required":True,"visual_review_status":"PENDING",
              "ocr_status":"completed" if text else "empty_or_unreadable"})
            for_review.append({"page":n,"image":str(image_path),"image_sha256":image_hash,
              "ocr_brand_matches":"; ".join(matches),"visual_review_status":"PENDING",
              "visual_verdict":"","visually_confirmed_brands":"","reviewer":"","reviewed_at_utc":"","notes":""})
    report={"file":pdf.name,"source_url":source_url,"pdf_sha256":pdf_hash,"pdf_bytes":pdf.stat().st_size,
      "page_count":len(pages),"pages":pages,"visual_review":"PENDING_FOR_EVERY_PAGE",
      "limitations":["OCR text matching is a candidate signal, not visual confirmation.",
      "Every page image requires visual review.","Empty OCR is not proof of product absence."]}
    (out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    fields=["page","image","image_sha256","ocr_brand_matches","visual_review_status","visual_verdict",
      "visually_confirmed_brands","reviewer","reviewed_at_utc","notes"]
    with (out/"visual-review-manifest.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(for_review)
    return report
