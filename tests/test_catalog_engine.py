import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("catalog_engine",Path("catalog-monitoring/engine.py"))
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
def test_rejects_http_download():
    try: m.download_pdf("http://example.com/a.pdf","/tmp/a.pdf")
    except ValueError: pass
    else: assert False
def test_brand_matching_case_insensitive():
    assert m.match_brands("MOTION air freshener and Kamill cream",["Motion","Kamill"])==["Motion","Kamill"]
def test_brand_matching_no_substring_false_positive():
    assert m.match_brands("emotion lotion",["Motion"])==[]
\ndef test_arabic_brand_aliases_map_to_canonical_name():\n    assert m.match_brands("كير اند مور كريم جليسوليد", {"Care & More":["كير اند مور"], "Glysolid":["جليسوليد"]}) == ["Care & More", "Glysolid"]\n