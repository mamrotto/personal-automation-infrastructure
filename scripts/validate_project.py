"""Small, dependency-free repository sanity checks."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["README.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", ".gitignore"]


def main() -> int:
    missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
    if missing:
        print("Missing required files:", ", ".join(missing))
        return 1
    print("Repository structure: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
