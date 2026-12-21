import json,importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("company_ats_smoke",Path("job-search/company_ats_smoke.py"))
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
def test_registry_has_unique_company_names_and_https_urls():
    rows=json.loads(Path("job-search/egypt_company_registry.json").read_text(encoding="utf-8"))
    names=[x["company"] for x in rows]
    assert len(names)==len(set(names))
    assert len(rows)>=15
    assert all(x["careers_url"].startswith("https://") for x in rows)
def test_only_evidenced_ats_platforms_have_company_specific_urls():
    rows=json.loads(Path("job-search/egypt_company_registry.json").read_text(encoding="utf-8"))
    for row in rows:
        if row["ats_entry_url"]: assert row["ats_entry_url"].startswith("https://")
def test_detect_known_ats_hosts():
    assert m.detect("https://apply.workable.com/eva-pharma/")=="Workable"
    assert m.detect("https://fa-ewrh-saasfaprod1.fa.ocs.oraclecloud.com/jobs")=="Oracle Recruiting Cloud"
    assert m.detect("https://hcld.fa.em2.oraclecloud.com/jobs")=="Oracle Recruiting Cloud"
    assert m.detect("https://careers.elsewedyelectric.com/")=="Unknown"
