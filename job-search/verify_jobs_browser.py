"""Run Playwright verification against every direct URL in a JSON target list."""
import argparse,json
from pathlib import Path
from browser_engine import verify_job_page
p=argparse.ArgumentParser()
p.add_argument("--input",required=True); p.add_argument("--output",required=True)
a=p.parse_args(); targets=json.loads(Path(a.input).read_text(encoding="utf-8")); results=[]
for item in targets:
    try:
        result=verify_job_page(item["url"])
        result.update({k:item[k] for k in ("source","company","location","role","title") if k in item})
    except Exception as exc:
        result={"url":item["url"],"status":"unreachable","error":type(exc).__name__,
                **{k:item[k] for k in ("source","company","location","role","title") if k in item}}
    results.append(result)
Path(a.output).parent.mkdir(parents=True,exist_ok=True)
Path(a.output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Checked {len(results)} direct URLs; inspect evidence and inconclusive/blocked results.")
