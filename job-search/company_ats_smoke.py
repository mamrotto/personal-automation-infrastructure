"""Company-by-company careers and ATS smoke checks; read-only, no form submission."""
from __future__ import annotations
import json,re,sys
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
def check_url(browser,url,timeout):
    parsed=urlparse(url)
    if parsed.scheme!="https" or not parsed.netloc:
        return {"url":url,"status":"invalid_url","error":"HTTPS URL required"}
    page=browser.new_page()
    try:
        response=page.goto(url,wait_until="domcontentloaded",timeout=timeout)
        try: page.wait_for_timeout(1200)
        except Exception: pass
        final=page.url
        links=page.locator("a[href]").evaluate_all("(els)=>els.map(a=>a.href)")
        frames=[f.url for f in page.frames if f.url and f.url!="about:blank"]
        discovered=[]
        for candidate in links+frames:
            vendor=detect(candidate)
            if vendor!="Unknown" and candidate not in discovered: discovered.append(candidate)
        return {"url":url,"final_url":final,"http_status":response.status if response else None,
          "page_title":page.title(),"detected_platform":detect(final),
          "ats_links_detected":discovered[:30],"result":"reachable" if response and response.status<400 else "http_error"}
    except Exception as e:
        return {"url":url,"result":"unreachable","error":str(e)[:400]}
    finally: page.close()
def main():
    config=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    output=Path(sys.argv[2]); output.parent.mkdir(parents=True,exist_ok=True)
    from playwright.sync_api import sync_playwright
    results=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for company in config:
            row={"company":company["company"],"sector":company["sector"],"expected_ats":company["ats_platform"],
                 "careers_page":check_url(browser,company["careers_url"],25000),
                 "ats_entry":check_url(browser,company["ats_entry_url"],25000) if company.get("ats_entry_url") else None,
                 "checked_at":datetime.now(timezone.utc).isoformat()}
            discovered=row["careers_page"].get("ats_links_detected",[])
            if row["careers_page"].get("detected_platform")!="Unknown":
                row["observed_ats"]=row["careers_page"].get("detected_platform","Unknown")
            elif discovered:
                row["observed_ats"]=detect(discovered[0])
            elif row["ats_entry"]:
                row["observed_ats"]=row["ats_entry"].get("detected_platform","Unknown")
            else: row["observed_ats"]="Unknown"
            row["ats_match"]="confirmed" if row["observed_ats"]==row["expected_ats"] and row["observed_ats"]!="Unknown" else ("pending" if row["observed_ats"]=="Unknown" else "review")
            results.append(row)
        browser.close()
    summary={"checked_at":datetime.now(timezone.utc).isoformat(),"company_count":len(results),
      "careers_reachable":sum(x["careers_page"]["result"]=="reachable" for x in results),
      "company_specific_ats_urls_tested":sum(x["ats_entry"] is not None for x in results),
      "ats_confirmed":sum(x["ats_match"]=="confirmed" for x in results),
      "records":results,
      "limitations":["HTTP reachability is not proof that a vacancy is active.",
       "Unknown ATS means the platform was not inferred; it is not a failed test.",
       "No login, CAPTCHA bypass, form submission, or application is performed."]}
    output.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k!="records"},ensure_ascii=False))
if __name__=="__main__": main()
