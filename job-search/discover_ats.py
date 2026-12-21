import argparse,json
from pathlib import Path
from ats_sources import discover,apply_filters
p=argparse.ArgumentParser()
p.add_argument("--config",default="job-search/ats_boards.json")
p.add_argument("--filters",default="job-search/filters.example.json")
p.add_argument("--output",default="output/ats-discovered.json")
a=p.parse_args()
rows=discover(a.config)
if a.filters:
    filters=json.loads(Path(a.filters).read_text(encoding="utf-8"))
    rows=apply_filters(rows,filters)
Path(a.output).parent.mkdir(parents=True,exist_ok=True)
Path(a.output).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Matched {len(rows)} candidate postings. All remain unverified until direct detail-page checks.")
