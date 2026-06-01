import json

import pytest

from branddna.fetch import FetchError, fetch_source


def test_firecrawl_mode_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)

    with pytest.raises(FetchError, match="FIRECRAWL_API_KEY"):
        fetch_source("https://example.com", render_mode="firecrawl")


def test_auto_mode_without_api_key_uses_static_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)

    result = fetch_source("tests/fixtures/acme.html", render_mode="auto")

    assert result.adapter == "static"
    assert "Acme Cloud" in result.html


def test_firecrawl_response_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    from branddna import firecrawl_adapter

    monkeypatch.setenv("FIRECRAWL_API_KEY", "test-key")


    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            return json.dumps(
                {
                    "success": True,
                    "data": {
                        "html": "<html><head><title>Acme</title></head><body><h1>Acme</h1></body></html>",
                        "markdown": "# Acme",
                        "links": ["https://example.com/blog"],
                        "metadata": {"title": "Acme", "description": "Example"},
                        "branding": {
                            "colors": ["#ff0000", "#000000"],
                            "logo": {"url": "https://example.com/logo.svg"},
                            "typography": {"fonts": ["Inter"]},
                        },
                    },
                }
            ).encode()

    monkeypatch.setattr(firecrawl_adapter, "urlopen", lambda request, timeout: FakeResponse())

    result = fetch_source("https://example.com", render_mode="firecrawl")

    assert result.adapter == "firecrawl"
    assert result.markdown == "# Acme"
    assert result.links == ["https://example.com/blog"]
    assert result.metadata["title"] == "Acme"
    assert result.branding["colors"] == ["#ff0000", "#000000"]
