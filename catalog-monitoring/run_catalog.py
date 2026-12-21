import argparse, json
from engine import download_pdf, inventory_and_ocr
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("url"); p.add_argument("--pdf",required=True); p.add_argument("--output",required=True)
    p.add_argument("--lang",default="eng+ara"); a=p.parse_args()
    path=download_pdf(a.url,a.pdf)
    report=inventory_and_ocr(str(path),a.output,a.lang)
    print(json.dumps({"file":str(path),"pages":report["page_count"],"visual_review":report["visual_review"]}))
