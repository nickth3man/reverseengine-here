"""Typed report structures used by the BrandDNA CLI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


JsonDict = dict[str, Any]


@dataclass(slots=True)
class PageSnapshot:
    """Raw page material collected before analysis."""

    url: str
    html: str
    title: str = ""
    description: str = ""
    headings: list[str] = field(default_factory=list)
    ctas: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    link_records: list[JsonDict] = field(default_factory=list)
    time_records: list[JsonDict] = field(default_factory=list)
    footer_text: str = ""
    text: str = ""


@dataclass(slots=True)
class AnalysisOptions:
    """Options controlling the local baseline analyzer."""

    timeout_seconds: int = 20
    max_text_chars: int = 12000
    render_mode: str = "static"
    local_nlp: bool = False


@dataclass(slots=True)
class FetchResult:
    """Normalized output from any fetch adapter."""

    html: str
    markdown: str = ""
    metadata: JsonDict = field(default_factory=dict)
    links: list[str] = field(default_factory=list)
    branding: JsonDict = field(default_factory=dict)
    adapter: str = "static"


Report = JsonDict
