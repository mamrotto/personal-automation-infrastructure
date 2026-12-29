import csv, json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply_visual_review import apply
from visual_review_gate import validate

class VisualReviewAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.audit = self.root / "audit.json"; self.manifest = self.root / "manifest.csv"; self.reviews = self.root / "reviews.json"
        self._write_fixture()
    def tearDown(self): self.tmp.cleanup()
    def _write_fixture(self):
        pages = [{"page": n, "image_sha256": f"hash-{n}", "visual_review_status": "PENDING"} for n in (1, 2)]
        self.audit.write_text(json.dumps({"page_count": 2, "pages": pages, "visual_review": "PENDING_FOR_EVERY_PAGE"}))
        with self.manifest.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["page","image_sha256","visual_review_status","visual_verdict","visually_confirmed_brands","reviewer","reviewed_at_utc"]); w.writeheader()
            for n in (1,2): w.writerow({"page":n,"image_sha256":f"hash-{n}","visual_review_status":"PENDING"})
        self.reviews.write_text(json.dumps({"reviewed_images":[{"page":n,"image_sha256":f"hash-{n}","visual_review_status":"REVIEWED","visual_verdict":"match" if n==1 else "no_match","visually_confirmed_brands":["Crown"] if n==1 else [],"reviewer":"reviewer","reviewed_at_utc":"2026-12-29T00:00:00Z"} for n in (1,2)]}))
    def test_positive_updates_audit_and_manifest(self):
        self.assertEqual(apply(str(self.manifest),str(self.reviews),str(self.audit)),(2,2))
        self.assertEqual(validate(str(self.audit),str(self.manifest)),[])
    def test_negative_hash_mismatch_rejected(self):
        data=json.loads(self.reviews.read_text()); data["reviewed_images"][0]["image_sha256"]="wrong"
        self.reviews.write_text(json.dumps(data))
        with self.assertRaises(ValueError): apply(str(self.manifest),str(self.reviews),str(self.audit))
    def test_negative_pending_audit_rejected(self):
        self.assertTrue(validate(str(self.audit),str(self.manifest)))
    def test_negative_manifest_audit_mismatch_rejected(self):
        apply(str(self.manifest),str(self.reviews),str(self.audit))
        data=json.loads(self.audit.read_text()); data["pages"][0]["image_sha256"]="wrong"; self.audit.write_text(json.dumps(data))
        self.assertTrue(any("SHA-256 mismatch" in x for x in validate(str(self.audit),str(self.manifest))))

if __name__ == "__main__": unittest.main()
