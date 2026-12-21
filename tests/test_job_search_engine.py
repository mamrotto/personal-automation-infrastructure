import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("job_engine",Path("job-search/engine.py"))
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
def test_rejects_http():
    try: m.verify_url("http://example.com/job")
    except ValueError: pass
    else: assert False
def test_active_and_closed_language():
    assert m.OPEN.search("Apply now") and m.CLOSED.search("This job is closed")
def test_ambiguous_not_active():
    assert not m.OPEN.search("Job description")
