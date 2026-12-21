"""Read-only job-posting verification with explicit evidence and conservative statuses."""
from __future__ import annotations
import json, re, time
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse
CLOSED = re.compile(r"\b(no longer accepting|job is closed|position has been filled|vacancy closed|application period has ended|this job is expired)\b", re.I)
OPEN = re.compile(r"\b(apply now|apply for this job|submit application|applications are open)\b", re.I)
class PageText(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self, data):
        if data.strip(): self.parts.append(data.strip())
    def get_text(self): return " ".join(self.parts)
@dataclass
class JobCheck:
    source: str; url: str; status: str; http_status: int | None
    title: str | None; evidence: list[str]; checked_at: str; error: str | None = None
def verify_url(url: str, source: str="unspecified", timeout: int=20) -> dict:
    p=urlparse(url)
    if p.scheme!="https" or not p.netloc: raise ValueError("Only absolute HTTPS URLs are accepted")
    checked=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    try:
        req=Request(url,headers={"User-Agent":"PersonalAutomationInfrastructure/0.1 (read-only)"})
        with urlopen(req,timeout=timeout) as response:
            raw=response.read(2_000_000)
            text=raw.decode(response.headers.get_content_charset() or "utf-8",errors="replace")
            parser=PageText(); parser.feed(text); body=parser.get_text()
            match=re.search(r"<title[^>]*>(.*?)</title>",text,re.I|re.S)
            title=re.sub(r"\s+"," ",match.group(1)).strip() if match else None
            if CLOSED.search(body): status="not_active_evidence"; evidence=["explicit closure/expiry wording on direct page"]
            elif OPEN.search(body): status="active_evidence"; evidence=["explicit application call-to-action on direct page"]
            else: status="inconclusive"; evidence=["no reliable open/closed wording detected"]
            return asdict(JobCheck(source,url,status,response.status,title,evidence,checked))
    except HTTPError as e:
        status="not_active_evidence" if e.code in (404,410) else "inconclusive"
        return asdict(JobCheck(source,url,status,e.code,None,[f"HTTP {e.code}; page content unavailable"],checked))
    except (URLError,TimeoutError,OSError) as e:
        return asdict(JobCheck(source,url,"unreachable",None,None,[],checked,type(e).__name__))
def verify_file(input_path: str,output_path: str):
    records=json.loads(Path(input_path).read_text(encoding="utf-8")); results=[]
    for item in records:
        result=verify_url(item["url"],item.get("source","unspecified"))
        result.update({k:item[k] for k in ("title","company","location","role") if k in item}); results.append(result)
    Path(output_path).parent.mkdir(parents=True,exist_ok=True)
    Path(output_path).write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return results
