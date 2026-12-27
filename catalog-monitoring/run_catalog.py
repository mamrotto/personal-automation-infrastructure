import argparse,json
from pathlib import Path
from engine import download_pdf,inventory_and_ocr
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("url"); p.add_argument("--pdf",required=True); p.add_argument("--output",required=True)
    p.add_argument("--lang",default="eng+ara"); p.add_argument("--brands",default="catalog-monitoring/brands.example.json")
    a=p.parse_args(); path=download_pdf(a.url,a.pdf)
    brands=json.loads(Path(a.brands).read_text(encoding="utf-8"))
    report=inventory_and_ocr(str(path),a.output,a.lang,brands,source_url=a.url)
    print(json.dumps({"file":str(path),"pages":report["page_count"],"pdf_sha256":report["pdf_sha256"],"visual_review":report["visual_review"]},ensure_ascii=False))
