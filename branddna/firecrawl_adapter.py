"""Firecrawl hosted extraction adapter.

The API key is read from FIRECRAWL_API_KEY. It is never persisted into reports;
only normalized non-secret scrape output is returned.
"""

from __future__ import annotations

import html
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from branddna.fetch import FetchError
from branddna.models import FetchResult


FIRECRAWL_SCRAPE_URL = "https://api.firecrawl.dev/v2/scrape"


def is_firecrawl_configured() -> bool:
    return bool(os.environ.get("FIRECRAWL_API_KEY"))


def fetch_with_firecrawl(source: str, timeout_seconds: int = 30) -> FetchResult:
    api_key = os.environ.get("FIRECRAWL_API_KEY")
    if not api_key:
        raise FetchError("FIRECRAWL_API_KEY is required for render_mode=firecrawl")

    payload = {
        "url": source,
        "formats": ["markdown", "html", "links", "branding"],
        "onlyMainContent": False,
        "waitFor": 3000,
    }
    request = Request(
        FIRECRAWL_SCRAPE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "BrandDNA/0.1",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            response_json = json.loads(response.read().decode("utf-8", errors="replace"))
    except HTTPError as exc:
        raise FetchError(f"Firecrawl request failed with HTTP {exc.code}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise FetchError(f"Firecrawl request failed: {exc}") from exc

    return normalize_firecrawl_response(source, response_json)


def normalize_firecrawl_response(source: str, response_json: dict) -> FetchResult:
    data = response_json.get("data", response_json)
    markdown = data.get("markdown") or ""
    raw_html = data.get("html") or data.get("rawHtml") or ""
    normalized_html = raw_html or _markdown_to_html(markdown)

    return FetchResult(
        html=normalized_html,
        markdown=markdown,
        metadata=data.get("metadata") or {},
        links=data.get("links") or [],
        branding=data.get("branding") or {},
        adapter="firecrawl",
    )


def _markdown_to_html(markdown: str) -> str:
    escaped = html.escape(markdown)
    return f"<html><body><pre>{escaped}</pre></body></html>"
