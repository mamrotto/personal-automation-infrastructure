import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ilofo_catalog_ingest as ingest_module

class IlofoIngestTests(unittest.TestCase):
    def test_seven_pages_ignore_responsive_duplicates_and_hash_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); config=root/"catalog.json"; out=root/"out"
            imgs=[]
            for n in range(1,8):
                filename=f"page{n}.jpg"
                imgs.append(f'<img src="https://cdn.ilofo.com/img/480x640/storage/catalogs/img/90965/{filename}" alt="Catalog - Page {n}">')
                imgs.append(f'<img src="https://cdn.ilofo.com/img/154x205/storage/catalogs/img/90965/{filename}" alt="Catalog - Page {n}">')
            cfg={"catalog_id":"mahmoud-elfar-90965","catalog_url":"https://eg.ilofo.com/en/mahmoud-elfar/catalogs/90965",
                 "expected_pages":7,"visual_reviews":[{"page":n,"visual_review_status":"REVIEWED","visual_verdict":"no_match",
                 "visually_confirmed_brands":[],"reviewer":"reviewer","reviewed_at_utc":"2026-12-29T00:00:00Z"} for n in range(1,8)]}
            config.write_text(json.dumps(cfg))
            html=("<html><body>"+"".join(imgs)+"</body></html>").encode()
            image=b"\\xff\\xd8\\xff"+b"x"*2048
            def fake_fetch(url, **kwargs):
                if url==cfg["catalog_url"]: return 200,"text/html",url,html
                return 200,"image/jpeg",url,image
            with patch.object(ingest_module,"fetch",side_effect=fake_fetch):
                ingest_module.ingest(str(config),str(out))
            manifest=json.loads((out/"manifest.json").read_text())
            self.assertEqual(manifest["acceptance"],"PASS")
            self.assertEqual(manifest["downloaded_pages"],7)
            self.assertEqual(len({p["sha256"] for p in manifest["pages"]}),1)
            self.assertTrue(all("/storage/catalogs/img/90965/" in p["source_url"] for p in manifest["pages"]))
            self.assertTrue(all("/img/480x640/" not in p["source_url"] for p in manifest["pages"]))

if __name__=="__main__": unittest.main()
