import argparse
from engine import verify_file
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True); p.add_argument("--output",required=True)
    a=p.parse_args(); rows=verify_file(a.input,a.output)
    print(f"Checked {len(rows)} direct job URLs; statuses are evidence-based, not a completeness claim.")
