from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("safe_page_check", ROOT / "automation" / "browser" / "safe_page_check.py")
module = module_from_spec(spec)
spec.loader.exec_module(module)


def test_browser_helper_rejects_http_before_launching_browser():
    with pytest.raises(ValueError, match="HTTPS"):
        module.inspect_public_page("http://example.com")
