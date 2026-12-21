"""Async company-by-company careers and ATS checks; read-only and respectful."""
from __future__ import annotations
import asyncio,json,re,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlparse

PATTERNS=[
 ("Oracle Recruiting Cloud",r"\.fa\.(?:ocs|em)\.|oraclecloud\.com"),
 ("Workable",r"apply\.workable\.com"),
 ("Taleo",r"taleo\.net|\.taleo\.com"),
 ("Workday",r"myworkdayjobs\.com|\.myworkday\.com"),
 ("Greenhouse",r"boards\.greenhouse\.io|job-boards\.greenhouse\.io"),
 ("Lever",r"jobs\.lever\.co|api\.lever\.co"),
 ("Ashby",r"jobs\.ashbyhq\.com|api\.ashbyhq\.com"),
 ("SmartRecruiters",r"jobs\.smartrecruiters\.com"),
 ("iCIMS",r"\.icims\.com"),
 ("SAP SuccessFactors",r"successfactors\.(?:com|eu)"),
 ("Avature",r"avature\.net"),
 ("Phenom",r"phenompeople\.com"),
 ("Amazon Jobs",r"amazon\.jobs"),
]
def detect(url):
 for name,pattern in PATTERNS:
  if re.search(pattern,url,re.I): return name
 return "Unknown"

async def check_url(browser,url,timeout_ms):
 parsed=urlparse(url or "")
 if parsed.scheme!="https" or not parsed.netloc:
  return {"url":url or None,"result":"not_configured" if not url else "invalid_url","error":"HTTPS URL required"}
 page=await browser.new_page()
 try:
  response=await page.goto(url,wait_until="domcontentloaded",timeout=timeout_ms)
  await page.wait_for_timeout(250)
  final=page.url
  links=await page.locator("a[href]").evaluate_all("(els)=>els.map(a=>a.href)")
  frames=[f.url for f in page.frames if f.url and f.url!="about:blank"]
  html=await page.content()
  embedded=re.findall(r"""https?://[^\s\"'<>]+""",html)
  discovered=[]
  for candidate in links+frames+embedded:
   if detect(candidate)!="Unknown" and candidate not in discovered: discovered.append(candidate)
  http_status=response.status if response else None
  result="inaccessible" if http_status in (401,403,429) else ("reachable" if http_status and http_status<400 else "http_error")
  return {"url":url,"final_url":final,"http_status":http_status,
   "page_title":await page.title(),"detected_platform":detect(final),
   "ats_links_detected":discovered[:30],
   "result":result}
 except Exception as exc:
  message=str(exc)
  status="inaccessible" if ("403" in message or "429" in message or "captcha" in message.lower() or "timeout" in message.lower()) else "unreachable"
  return {"url":url,"result":status,"error":message[:400],"detected_platform":detect(url)}
 finally:
  await page.close()

async def main():
 config=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
 semaphore=asyncio.Semaphore(8)
 async with __import__("playwright.async_api",fromlist=["async_playwright"]).async_playwright() as p:
  browser=await p.chromium.launch(headless=True)
  async def test_company(company):
   async with semaphore:
    careers=await check_url(browser,company["careers_url"],8000)
    ats_url=company.get("ats_entry_url","")
    discovered=careers.get("ats_links_detected",[])
    if not ats_url and discovered: ats_url=discovered[0]
    ats=await check_url(browser,ats_url,8000) if ats_url else None
    observed=detect(ats_url) if ats_url else "Unknown"
    if observed=="Unknown": observed=careers.get("detected_platform","Unknown")
    expected=company.get("ats_platform","Unknown")
    if expected.startswith("Email application"): match="no_public_ats"
    elif observed=="Unknown": match="pending"
    elif expected=="Unknown": match="identified_needs_confirmation"
    elif expected==observed: match="confirmed"
    else: match="review"
    return {"company":company["company"],"sector":company["sector"],"expected_ats":expected,
      "careers_page":careers,"ats_entry_url_tested":ats_url or None,"ats_entry":ats,
      "observed_ats":observed,"ats_match":match,
      "checked_at":datetime.now(timezone.utc).isoformat()}
  results=await asyncio.gather(*(test_company(c) for c in config))
  await browser.close()
 output=Path(sys.argv[2]);output.parent.mkdir(parents=True,exist_ok=True)
 summary={"checked_at":datetime.now(timezone.utc).isoformat(),"company_count":len(results),
  "careers_reachable":sum(x["careers_page"]["result"]=="reachable" for x in results),
  "careers_inaccessible":sum(x["careers_page"]["result"]=="inaccessible" for x in results),
  "company_specific_ats_urls_tested":sum(x["ats_entry"] is not None for x in results),
  "ats_confirmed":sum(x["ats_match"]=="confirmed" for x in results),
  "records":results,
  "limitations":["HTTP reachability is not proof that a vacancy is active.",
   "ATS inaccessible means the endpoint could not be read by this authorized public check; no CAPTCHA or access control was bypassed.",
   "Unknown ATS is pending, not a failed test. Vendor labels are only confirmed when supported by an official company link or explicit page evidence.",
   "No login, CAPTCHA bypass, form submission, or application is performed."]}
 output.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(json.dumps({k:v for k,v in summary.items() if k!="records"},ensure_ascii=False))
if __name__=="__main__": asyncio.run(main())
