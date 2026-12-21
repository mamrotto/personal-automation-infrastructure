"""Read-only single-page Playwright smoke check. No login, form submit or crawling."""
from __future__ import annotations
import argparse
from urllib.parse import urlparse


def inspect_public_page(url: str, timeout_ms: int = 15000) -> dict[str, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("Only an explicit HTTPS URL is accepted")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install browser extra: pip install -e '.[browser]'") from exc
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            return {"requested_url": url, "final_url": page.url, "title": page.title(),
                    "http_status": str(response.status if response else "no-response")}
        finally:
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only one-page HTTPS check")
    parser.add_argument("url")
    args = parser.parse_args()
    print(inspect_public_page(args.url))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
