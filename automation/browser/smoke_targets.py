"""Read-only Playwright checks for configured public landing pages."""
import json, sys
from pathlib import Path
from safe_page_check import inspect_public_page
targets=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
results=[]
for target in targets:
    try:
        r=inspect_public_page(target["url"],timeout_ms=20000)
        results.append({"name":target["name"],**r,"result":"responded"})
    except Exception as exc:
        results.append({"name":target["name"],"url":target["url"],"result":"failed_or_blocked","error":type(exc).__name__})
Path(sys.argv[2]).parent.mkdir(parents=True,exist_ok=True)
Path(sys.argv[2]).write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
for r in results: print(f'{r["name"]}: {r["result"]} {r.get("http_status","")}')
# Network blocks are evidence, not a reason to conceal or silently skip a target.
