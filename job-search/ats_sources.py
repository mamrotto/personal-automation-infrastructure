"""Public ATS board discovery adapters. Discovery is not proof a posting remains open."""
from __future__ import annotations
import json,time
from urllib.parse import quote
from urllib.request import Request,urlopen

def _get_json(url: str,timeout: int=20):
    if not url.startswith("https://"): raise ValueError("Only HTTPS ATS endpoints are accepted")
    req=Request(url,headers={"User-Agent":"PersonalAutomationInfrastructure/0.1 (public ATS board reader)","Accept":"application/json"})
    with urlopen(req,timeout=timeout) as r: return json.loads(r.read(5_000_000).decode("utf-8"))

def greenhouse_jobs(board_token: str) -> list[dict]:
    data=_get_json(f"https://boards-api.greenhouse.io/v1/boards/{quote(board_token,safe='')}/jobs")
    return [{"source":"greenhouse","title":x.get("title"),"company":None,
             "location":(x.get("location") or {}).get("name"),"url":x.get("absolute_url"),
             "posted_at":x.get("updated_at"),"discovery_status":"found_unverified"} for x in data.get("jobs",[])]

def lever_jobs(site: str) -> list[dict]:
    data=_get_json(f"https://api.lever.co/v0/postings/{quote(site,safe='')}?mode=json")
    return [{"source":"lever","title":x.get("text"),"company":None,
             "location":((x.get("categories") or {}).get("location")),
             "url":x.get("hostedUrl") or x.get("applyUrl"),"posted_at":x.get("createdAt"),
             "discovery_status":"found_unverified"} for x in data if isinstance(x,dict)]

def ashby_jobs(board_name: str) -> list[dict]:
    data=_get_json(f"https://api.ashbyhq.com/posting-api/job-board/{quote(board_name,safe='')}")
    return [{"source":"ashby","title":x.get("title"),"company":None,
             "location":((x.get("location") or {}).get("name") if isinstance(x.get("location"),dict) else x.get("location")),
             "url":x.get("jobUrl"),"posted_at":x.get("publishedAt"),"discovery_status":"found_unverified"}
            for x in data.get("jobs",[]) if x.get("isListed",True)]

def apply_filters(jobs: list[dict],filters: dict) -> list[dict]:
    title_terms=[str(x).casefold() for x in filters.get("title_terms",[])]
    location_terms=[str(x).casefold() for x in filters.get("location_terms",[])]
    selected=[]
    for job in jobs:
        title=(job.get("title") or "").casefold()
        location=(job.get("location") or "").casefold()
        if title_terms and not any(term in title for term in title_terms): continue
        if location_terms and not any(term in location for term in location_terms): continue
        job=dict(job); job["discovery_status"]="found_unverified"; selected.append(job)
    return selected

def discover(config_path: str) -> list[dict]:
    with open(config_path,encoding="utf-8") as f: config=json.load(f)
    results=[]
    for token in config.get("greenhouse_boards",[]): results.extend(greenhouse_jobs(token)); time.sleep(1)
    for site in config.get("lever_sites",[]): results.extend(lever_jobs(site)); time.sleep(1)
    for board in config.get("ashby_boards",[]): results.extend(ashby_jobs(board)); time.sleep(1)
    return results
