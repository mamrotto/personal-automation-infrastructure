from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("pdf_audit", ROOT / "catalog-monitoring" / "pdf_audit.py")
module = module_from_spec(spec)
spec.loader.exec_module(module)


def test_pdf_audit_rejects_missing_file_before_optional_import(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        module.audit_pdf(tmp_path / "missing.pdf")
