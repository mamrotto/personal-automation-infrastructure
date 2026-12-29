"""Download original page images from an Ilofo catalog, hash them, and enforce review."""
from __future__ import annotations
import argparse, hashlib, json, re, time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

class Images(HTMLParser):
    def __init__(self):
        super().__init__(); self.entries=[]
    def handle_starttag(self, tag, attrs):
        if tag.lower() != "img": return
        a=dict(attrs)
        alt=a.get("alt","")
        for key in ("src","data-src","data-original"):
            if a.get(key): self.entries.append({"url":a[key],"alt":alt})

def fetch(url, timeout=25, attempts=3):
    last=None
    for attempt in range(attempts):
        try:
            req=Request(url,headers={"User-Agent":"CatalogMonitoring/1.0"})
            with urlopen(req,timeout=timeout) as r:
                body=r.read(20_000_001)
                if len(body)>20_000_000: raise ValueError("asset exceeds 20 MB")
                return r.status,r.headers.get("Content-Type",""),r.geturl(),body
        except Exception as e:
            last=e
            if attempt+1<attempts: time.sleep(2**attempt)
    raise last

def ingest(config_path, output_dir):
    cfg=json.loads(Path(config_path).read_text(encoding="utf-8"))
    page_url=cfg["catalog_url"]; status,ctype,final,html=fetch(page_url)
    if not (200<=status<300) or "html" not in ctype.lower(): raise RuntimeError(f"catalog page invalid: HTTP {status} {ctype}")
    parser=Images(); parser.feed(html.decode("utf-8","replace"))
    expected=int(cfg["expected_pages"]); page_urls={}
    for item in parser.entries:
        match=re.search(r"\\bPage\\s+(\\d+)\\b",item["alt"],re.I)
        if not match: continue
        page=int(match.group(1))
        if not 1<=page<=expected: continue
        url=urljoin(final,item["url"])
        # Prefer the canonical unresized path; the 480x640 URL supplies the
        # same filename and is used only to derive the documented original URL.
        path=urlparse(url).path
        path=re.sub(r"/img/\\d+x\\d+(/storage/catalogs/img/)",r"\\1",path)
        canonical=urlparse(url)._replace(path=path,query="",fragment="").geturl()
        current=page_urls.get(page)
        if current is None or "/img/" in urlparse(current).path:
            page_urls[page]=canonical
    if set(page_urls)!=set(range(1,expected+1)):
        raise RuntimeError(f"expected page image alt labels 1..{expected}; discovered {sorted(page_urls)} from {len(parser.entries)} image elements")
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    reviews={int(x["page"]):x for x in cfg["visual_reviews"]}
    if set(reviews)!=set(range(1,expected+1)): raise RuntimeError("visual review decisions do not cover exact expected page range")
    records=[]
    for page in range(1,expected+1):
        url=page_urls[page]
        code,mime,asset_url,data=fetch(url)
        valid=data.startswith(b"\\xff\\xd8\\xff") or data.startswith(b"\\x89PNG\\r\\n\\x1a\\n")
        if not (200<=code<300) or not valid or len(data)<1024:
            raise RuntimeError(f"page {page}: original image failed validation: HTTP={code}, content_type={mime}, valid_image={valid}, bytes={len(data)}")
        digest=hashlib.sha256(data).hexdigest()
        ext=".jpg" if data.startswith(b"\\xff\\xd8\\xff") else ".png"
        dest=out/f"page-{page:02d}{ext}"; dest.write_bytes(data)
        review=reviews[page]
        if review.get("visual_review_status")!="REVIEWED" or review.get("visual_verdict") not in ("match","no_match","unclear"):
            raise RuntimeError(f"page {page}: invalid visual review record")
        records.append({"page":page,"source_url":asset_url,"asset_variant":"original_unresized",
          "http_status":code,"content_type":mime,"bytes":len(data),"sha256":digest,"local_file":str(dest),
          "visual_review_status":review["visual_review_status"],"visual_verdict":review["visual_verdict"],
          "visually_confirmed_brands":review.get("visually_confirmed_brands",[]),
          "reviewer":review["reviewer"],"reviewed_at_utc":review["reviewed_at_utc"],"notes":review.get("notes","")})
    result={"catalog_id":cfg["catalog_id"],"catalog_url":page_url,"catalog_page_http_status":status,
      "expected_pages":expected,"discovered_pages":len(page_urls),"downloaded_pages":len(records),
      "visually_reviewed_pages":sum(x["visual_review_status"]=="REVIEWED" for x in records),
      "acceptance":"PASS" if len(records)==expected and all(x["visual_review_status"]=="REVIEWED" and x["visual_verdict"]!="unclear" for x in records) else "FAIL",
      "checked_at_utc":datetime.now(timezone.utc).isoformat(),"pages":records}
    (out/"manifest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("catalog_id","expected_pages","discovered_pages","downloaded_pages","visually_reviewed_pages","acceptance")}))
    if result["acceptance"]!="PASS": raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--config",required=True); p.add_argument("--output",required=True); a=p.parse_args()
    ingest(a.config,a.output)
