"""Read-only Playwright checks. Any configured target failure blocks CI."""
import json,sys
from pathlib import Path
from safe_page_check import inspect_public_page
targets=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); results=[]
for target in targets:
    try:
        r=inspect_public_page(target["url"],timeout_ms=20000)
        status=r.get("http_status")
        results.append({"name":target["name"],"url":target["url"],**r,
                        "result":"healthy" if status is not None and 200<=int(status)<400 else "http_unhealthy"})
    except Exception as exc:
        msg=str(exc)
        category="blocked" if "ERR_BLOCKED_BY_ADMINISTRATOR" in msg else "unreachable"
        results.append({"name":target["name"],"url":target["url"],"result":category,
                        "error":f"{type(exc).__name__}: {msg}"})
Path(sys.argv[2]).parent.mkdir(parents=True,exist_ok=True)
Path(sys.argv[2]).write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for r in results: print(f'{r["name"]}: {r["result"]} {r.get("http_status","")}')
bad=[r for r in results if r["result"]!="healthy"]
if bad:
    print(f"SMOKE ACCEPTANCE: FAIL ({len(bad)}/{len(results)} targets unhealthy, blocked, or unreachable)")
    raise SystemExit(1)
print(f"SMOKE ACCEPTANCE: PASS ({len(results)} targets healthy)")
