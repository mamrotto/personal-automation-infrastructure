"""Apply prior visual decisions only to byte-identical rendered page images."""
import argparse,csv,json
from pathlib import Path

def apply(manifest_path,review_path):
    reviewed=json.loads(Path(review_path).read_text(encoding="utf-8"))["reviewed_images"]
    by_hash={x["image_sha256"]:x for x in reviewed}
    path=Path(manifest_path)
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f); fields=reader.fieldnames; rows=list(reader)
    applied=0
    for row in rows:
        decision=by_hash.get(row.get("image_sha256",""))
        if not decision: continue
        row["visual_review_status"]="REVIEWED"
        row["visual_verdict"]=decision["visual_verdict"]
        row["visually_confirmed_brands"]="; ".join(decision.get("visually_confirmed_brands",[]))
        row["reviewer"]=decision["reviewer"]
        row["reviewed_at_utc"]=decision["reviewed_at_utc"]
        row["notes"]="Applied hash-bound retrospective visual review; page image SHA-256 matched exactly."
        applied+=1
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    print(f"Applied {applied}/{len(rows)} hash-matched page reviews.")
    return applied,len(rows)
def main():
    p=argparse.ArgumentParser(); p.add_argument("--manifest",required=True); p.add_argument("--reviews",required=True); a=p.parse_args()
    applied,total=apply(a.manifest,a.reviews)
    if applied!=total: raise SystemExit(1)
if __name__=="__main__": main()
