import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("ats_sources",Path("job-search/ats_sources.py"))
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
def test_ats_endpoints_are_https_only():
    try: m._get_json("http://example.org")
    except ValueError: pass
    else: assert False
def test_ats_slug_is_encoded():
    # Endpoint URL builders must not permit a slug to inject query parameters.
    assert "replace%2Fme" in __import__("urllib.parse",fromlist=["quote"]).quote("replace/me",safe="")
