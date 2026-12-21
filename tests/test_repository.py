from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def test_required_documents_exist():
    for name in ("README.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md"):
        assert (ROOT / name).is_file()


def test_environment_example_has_no_real_secret():
    content = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "EXAMPLE_API_TOKEN=" in content
    assert "ghp_" not in content
