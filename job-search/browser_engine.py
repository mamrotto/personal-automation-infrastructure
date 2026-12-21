"""Playwright-based read-only verification for direct job-detail and ATS URLs."""
from __future__ import annotations
import json,re
from datetime import date,datetime,timezone
from urllib.parse import urlparse

CLOSED=re.compile(r"\b(no longer accepting|job is closed|position has been filled|vacancy closed|application period has ended|this job is expired)\b",re.I)
APPLY=re.compile(r"\b(apply now|apply for this job|submit application|apply for position)\b",re.I)

def classify_page(body: str, structured_data: list[dict] | None=None, today: date | None=None) -> dict:
    today=today or datetime.now(timezone.utc).date()
    evidence=[]
    if CLOSED.search(body): return {"status":"not_active_evidence","evidence":["explicit closure wording"]}
    for item in structured_data or []:
        if item.get("@type")=="JobPosting" and item.get("validThrough"):
            try:
                expiry=date.fromisoformat(str(item["validThrough"])[:10])
                if expiry < today: return {"status":"not_active_evidence","evidence":[f"JobPosting validThrough expired: {expiry.isoformat()}"]}
                evidence.append(f"JobPosting validThrough: {expiry.isoformat()}")
            except ValueError: evidence.append("JobPosting validThrough present but unparseable")
    if APPLY.search(body): return {"status":"active_evidence","evidence":evidence+["visible application call-to-action"]}
    return {"status":"inconclusive","evidence":evidence+["no reliable open/closed signal"]}

def verify_job_page(url: str, timeout_ms: int=20000) -> dict:
    parsed=urlparse(url)
    if parsed.scheme!="https" or not parsed.netloc: raise ValueError("Only absolute HTTPS URLs are accepted")
    try: from playwright.sync_api import sync_playwright
    except ImportError as exc: raise RuntimeError("Install browser extra and Chromium") from exc
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            page=browser.new_page()
            response=page.goto(url,wait_until="domcontentloaded",timeout=timeout_ms)
            body=page.locator("body").inner_text(timeout=5000)
            structured=[]
            for raw in page.locator('script[type="application/ld+json"]').all_text_contents():
                try:
                    data=json.loads(raw)
                    items=data if isinstance(data,list) else [data]
                    for item in items:
                        if isinstance(item,dict) and item.get("@type")=="JobPosting": structured.append(item)
                        if isinstance(item,dict) and isinstance(item.get("@graph"),list):
                            structured.extend(x for x in item["@graph"] if isinstance(x,dict) and x.get("@type")=="JobPosting")
                except (ValueError,TypeError): continue
            result=classify_page(body,structured)
            result.update({"url":url,"final_url":page.url,"title":page.title(),
                           "http_status":response.status if response else None,
                           "checked_at":datetime.now(timezone.utc).isoformat()})
            return result
        finally: browser.close()
