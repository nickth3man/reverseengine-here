"""Fetch public pages with only the Python standard library."""

from __future__ import annotations

from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from branddna.models import FetchResult


USER_AGENT = "BrandDNA/0.1 (+https://github.com/branddna/branddna)"


class FetchError(RuntimeError):
    """Raised when a URL or local HTML file cannot be fetched."""


def fetch_html(source: str, timeout_seconds: int = 20, render_mode: str = "static") -> str:
    """Fetch HTML from an HTTP URL or local file path.

    `render_mode="browser"` uses the open-source Playwright package when it is
    installed. `auto` falls back to static fetching when Playwright is absent.
    """

    return fetch_source(source, timeout_seconds=timeout_seconds, render_mode=render_mode).html


def fetch_source(source: str, timeout_seconds: int = 20, render_mode: str = "static") -> FetchResult:
    """Fetch a source using static, browser, firecrawl, or auto mode."""

    if source.startswith(("http://", "https://")) and render_mode == "firecrawl":
        from branddna.firecrawl_adapter import fetch_with_firecrawl

        return fetch_with_firecrawl(source, timeout_seconds=timeout_seconds)

    if source.startswith(("http://", "https://")) and render_mode == "auto":
        from branddna.firecrawl_adapter import is_firecrawl_configured, fetch_with_firecrawl

        if is_firecrawl_configured():
            try:
                return fetch_with_firecrawl(source, timeout_seconds=timeout_seconds)
            except FetchError:
                pass

    if source.startswith(("http://", "https://")) and render_mode in {"browser", "auto"}:
        try:
            return FetchResult(html=_fetch_rendered_html(source, timeout_seconds), adapter="browser")
        except FetchError:
            if render_mode == "browser":
                raise

    if source.startswith(("http://", "https://")):
        request = Request(source, headers={"User-Agent": USER_AGENT})
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                body = response.read()
        except URLError as exc:
            raise FetchError(f"Unable to fetch {source}: {exc}") from exc
        return FetchResult(html=body.decode("utf-8", errors="replace"), adapter="static")

    path = Path(source)
    if not path.exists():
        raise FetchError(f"Source is not a URL or existing file: {source}")
    return FetchResult(html=path.read_text(encoding="utf-8", errors="replace"), adapter="static")


def _fetch_rendered_html(source: str, timeout_seconds: int) -> str:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise FetchError("Playwright is not installed. Run `pip install -e .[oss]` and `python -m playwright install chromium`.") from exc

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 1200})
            page.goto(source, wait_until="networkidle", timeout=timeout_seconds * 1000)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(500)
            content = page.content()
            browser.close()
            return content
    except Exception as exc:  # noqa: BLE001 - adapters normalize browser errors.
        raise FetchError(f"Unable to render {source} with Playwright: {exc}") from exc
