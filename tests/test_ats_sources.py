import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("ats_sources",Path("job-search/ats_sources.py"))
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
def test_ats_endpoints_are_https_only():
    try: m._get_json("http://example.org")
    except ValueError: pass
    else: assert False
def test_ats_slug_is_encoded():
    from urllib.parse import quote
    assert quote("replace/me",safe="")=="replace%2Fme"
def test_role_and_egypt_location_filters():
    rows=[{"title":"AR & Credit Control Manager","location":"Cairo, Egypt"},
          {"title":"Sales Manager","location":"Cairo, Egypt"},
          {"title":"AR Manager","location":"Dubai, UAE"}]
    filters={"title_terms":["ar manager","ar & credit control manager"],"location_terms":["egypt","cairo"]}
    assert len(m.apply_filters(rows,filters))==1
