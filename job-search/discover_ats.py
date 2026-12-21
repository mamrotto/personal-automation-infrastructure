import argparse,json
from pathlib import Path
from ats_sources import discover
p=argparse.ArgumentParser()
p.add_argument("--config",default="job-search/ats_boards.json")
p.add_argument("--output",default="output/ats-discovered.json")
a=p.parse_args()
rows=discover(a.config)
Path(a.output).parent.mkdir(parents=True,exist_ok=True)
Path(a.output).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Discovered {len(rows)} postings. All are unverified until their direct detail pages are checked.")
