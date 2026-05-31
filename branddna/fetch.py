"""Fetch public pages with only the Python standard library."""

from __future__ import annotations

from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


USER_AGENT = "BrandDNA/0.1 (+https://github.com/branddna/branddna)"


class FetchError(RuntimeError):
    """Raised when a URL or local HTML file cannot be fetched."""


def fetch_html(source: str, timeout_seconds: int = 20) -> str:
    """Fetch HTML from an HTTP URL or local file path."""

    if source.startswith(("http://", "https://")):
        request = Request(source, headers={"User-Agent": USER_AGENT})
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                body = response.read()
        except URLError as exc:
            raise FetchError(f"Unable to fetch {source}: {exc}") from exc
        return body.decode("utf-8", errors="replace")

    path = Path(source)
    if not path.exists():
        raise FetchError(f"Source is not a URL or existing file: {source}")
    return path.read_text(encoding="utf-8", errors="replace")
