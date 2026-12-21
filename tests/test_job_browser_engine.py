import importlib.util,sys
from datetime import date
from pathlib import Path
spec=importlib.util.spec_from_file_location("job_browser_engine",Path("job-search/browser_engine.py"))
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
def test_apply_cta_is_active_evidence():
    assert m.classify_page("Apply now for this position")["status"]=="active_evidence"
def test_closed_page_overrides_apply_cta():
    assert m.classify_page("Apply now. This job is closed.")["status"]=="not_active_evidence"
def test_expired_structured_job_posting():
    data=[{"@type":"JobPosting","validThrough":"2020-01-01"}]
    assert m.classify_page("Job details",data,today=date(2026,12,21))["status"]=="not_active_evidence"
def test_no_signal_is_inconclusive():
    assert m.classify_page("Senior Accountant - Responsibilities")["status"]=="inconclusive"
