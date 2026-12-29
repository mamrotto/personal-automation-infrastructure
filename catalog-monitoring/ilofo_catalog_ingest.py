"""Fetch every image page from a configured public Ilofo catalog and hash it."""
from __future__ import annotations
import argparse, hashlib, json, re, time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

class Images(HTMLParser):
    def __init__(self):
        super().__init__(); self.anchor_urls=[]; self.img_urls=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag.lower()=="img":
            for k in ("src","data-src","data-original"):
                if a.get(k): self.img_urls.append(a[k])
        if tag.lower()=="a" and a.get("href","").lower().endswith((".jpg",".jpeg",".png",".webp")):
            self.anchor_urls.append(a["href"])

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
    expected=int(cfg["expected_pages"])
    pattern=r"/storage/catalogs/img/"+re.escape(str(cfg["catalog_id"].split("-")[-1]))+r"/[^/?]+\.(?:jpg|jpeg|png|webp)(?:\?|$)"
    def collect(raw_urls):
        found=[]
        for raw in raw_urls:
            u=urljoin(final,raw)
            if re.search(pattern,u,re.I) and u not in found: found.append(u)
        return found
    # The page contains responsive thumbnails as well as gallery links.
    # Prefer direct (non-resized) gallery anchors; otherwise select the expected
    # count from image tags. Never silently truncate a larger candidate set.
    anchor_candidates=collect(parser.anchor_urls)
    full_size=[u for u in anchor_candidates if "/img/480x640/" not in urlparse(u).path]
    candidates=full_size if len(full_size)==expected else anchor_candidates
    if len(candidates)!=expected:
        image_candidates=collect(parser.img_urls)
        image_full=[u for u in image_candidates if "/img/480x640/" not in urlparse(u).path]
        candidates=image_full if len(image_full)==expected else image_candidates
    if len(candidates)!=expected:
        raise RuntimeError(f"expected {expected} page images; gallery anchors={len(anchor_candidates)}, image tags={len(collect(parser.img_urls))}, selected={len(candidates)}")
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    reviews={int(x["page"]):x for x in cfg["visual_reviews"]}
    if set(reviews)!=set(range(1,expected+1)): raise RuntimeError("visual review decisions do not cover exact expected page range")
    records=[]
    for page,url in enumerate(candidates,1):
        code,mime,asset_url,data=fetch(url)
        valid=(data.startswith(b"\xff\xd8\xff") if "jpeg" in mime.lower() or url.lower().endswith((".jpg",".jpeg")) else data.startswith(b"\x89PNG\r\n\x1a\n"))
        if not (200<=code<300) or not valid or len(data)<1024:
            raise RuntimeError(f"page {page}: HTTP={code}, content_type={mime}, valid_image={valid}, bytes={len(data)}")
        digest=hashlib.sha256(data).hexdigest()
        ext=".jpg" if data.startswith(b"\xff\xd8\xff") else ".png"
        dest=out/f"page-{page:02d}{ext}"; dest.write_bytes(data)
        review=reviews[page]
        if review.get("visual_review_status")!="REVIEWED" or review.get("visual_verdict") not in ("match","no_match","unclear"):
            raise RuntimeError(f"page {page}: invalid visual review record")
        records.append({"page":page,"source_url":asset_url,"http_status":code,"content_type":mime,
          "bytes":len(data),"sha256":digest,"local_file":str(dest),
          "visual_review_status":review["visual_review_status"],"visual_verdict":review["visual_verdict"],
          "visually_confirmed_brands":review.get("visually_confirmed_brands",[]),
          "reviewer":review["reviewer"],"reviewed_at_utc":review["reviewed_at_utc"],"notes":review.get("notes","")})
    result={"catalog_id":cfg["catalog_id"],"catalog_url":page_url,"catalog_page_http_status":status,
      "expected_pages":expected,"discovered_pages":len(candidates),"downloaded_pages":len(records),
      "visually_reviewed_pages":sum(x["visual_review_status"]=="REVIEWED" for x in records),
      "acceptance":"PASS" if len(records)==expected and all(x["visual_review_status"]=="REVIEWED" and x["visual_verdict"]!="unclear" for x in records) else "FAIL",
      "checked_at_utc":datetime.now(timezone.utc).isoformat(),"pages":records}
    (out/"manifest.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("catalog_id","expected_pages","discovered_pages","downloaded_pages","visually_reviewed_pages","acceptance")}))
    if result["acceptance"]!="PASS": raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--config",required=True); p.add_argument("--output",required=True); a=p.parse_args()
    ingest(a.config,a.output)
