"""Live smoke test for public ATS APIs and a few returned job detail pages."""
from __future__ import annotations
import json
from pathlib import Path
from ats_sources import greenhouse_jobs,lever_jobs,ashby_jobs
from browser_engine import verify_job_page

boards={"greenhouse":"stripe","lever":"leverdemo","ashby":"ramp"}
report={"boards":{},"posting_page_checks":[]}
for provider,slug in boards.items():
    try:
        jobs={"greenhouse":greenhouse_jobs,"lever":lever_jobs,"ashby":ashby_jobs}[provider](slug)
        report["boards"][provider]={"slug":slug,"result":"responded","job_count":len(jobs)}
        for job in jobs[:3]:
            url=job.get("url")
            if not url: continue
            try:
                check=verify_job_page(url,timeout_ms=15000)
                report["posting_page_checks"].append({"provider":provider,"title":job.get("title"),**check})
            except Exception as exc:
                report["posting_page_checks"].append({"provider":provider,"title":job.get("title"),
                    "url":url,"status":"unreachable","error":type(exc).__name__})
    except Exception as exc:
        report["boards"][provider]={"slug":slug,"result":"failed_or_blocked","error":type(exc).__name__}
Path("ats-live-results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for name,value in report["boards"].items(): print(f'{name} ({value["slug"]}): {value["result"]} {value.get("job_count","")}')
print(f'Checked {len(report["posting_page_checks"])} direct job detail URLs.')
