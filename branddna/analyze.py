"""BrandDNA report generation."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlparse

from branddna.extract import (
    extract_brand_voice,
    extract_content_strategy,
    extract_interaction_design,
    extract_legal,
    extract_perception_metrics,
    extract_positioning,
    extract_visual_identity,
    parse_snapshot,
)
from branddna.fetch import fetch_source
from branddna.models import AnalysisOptions, Report
from branddna.nlp import analyze_text_locally


def analyze_source(source: str, options: AnalysisOptions | None = None) -> Report:
    options = options or AnalysisOptions()
    fetch_result = fetch_source(source, timeout_seconds=options.timeout_seconds, render_mode=options.render_mode)
    snapshot = parse_snapshot(source, fetch_result.html, max_text_chars=options.max_text_chars)
    visual_identity = extract_visual_identity(snapshot)
    visual_identity = merge_adapter_branding(visual_identity, fetch_result.branding)
    legal = extract_legal(snapshot)
    brand_voice = extract_brand_voice(snapshot)
    if options.local_nlp:
        brand_voice["localNlp"] = analyze_text_locally(snapshot.text)
    content_strategy = extract_content_strategy(snapshot)
    positioning = extract_positioning(snapshot, brand_voice)
    interaction_design = extract_interaction_design(snapshot)
    perception_metrics = extract_perception_metrics(snapshot)
    coherence_score = score_coherence(visual_identity, brand_voice, content_strategy, positioning)

    parsed = urlparse(source)
    domain = parsed.netloc or source
    name = _derive_brand_name(snapshot.title, domain)

    return {
        "schemaVersion": "0.1.0",
        "generatedAt": datetime.now(UTC).isoformat(),
        "source": {
            "adapter": fetch_result.adapter,
            "metadata": fetch_result.metadata,
            "links": fetch_result.links,
            "hasMarkdown": bool(fetch_result.markdown),
            "hasBranding": bool(fetch_result.branding),
        },
        "brand": {
            "name": name,
            "domain": domain,
            "sourceUrl": source,
            "title": snapshot.title,
            "description": snapshot.description,
            "legal": legal,
        },
        "visualIdentity": visual_identity,
        "interactionDesign": interaction_design,
        "perceptionMetrics": perception_metrics,
        "brandVoice": brand_voice,
        "contentStrategy": content_strategy,
        "positioning": positioning,
        "coherenceScore": coherence_score,
    }


def merge_adapter_branding(visual_identity: dict, branding: dict) -> dict:
    if not branding:
        return visual_identity

    colors = _extract_branding_colors(branding)
    if colors:
        visual_identity.setdefault("colors", {})["firecrawlPalette"] = colors
        existing = visual_identity["colors"].setdefault("palette", [])
        visual_identity["colors"]["palette"] = _dedupe_values([*colors, *existing])[:12]
        visual_identity["colors"]["primary"] = colors[0]

    logo = branding.get("logo") or branding.get("logos")
    if not logo:
        images = branding.get("images", {})
        logo = images.get("logo") or images.get("logoHref") or images.get("favicon")
    if isinstance(logo, list):
        logo = logo[0] if logo else None
    if isinstance(logo, str):
        logo = {"url": logo}
    if isinstance(logo, dict):
        visual_identity["logo"] = {
            "url": logo.get("url") or logo.get("src") or logo.get("href"),
            "source": "firecrawl",
            "confidence": "medium",
        }

    typography = branding.get("typography") or {}
    fonts = _extract_fonts_from_branding(typography, branding.get("fonts", []))
    if fonts:
        visual_identity.setdefault("typography", {})["families"] = _dedupe_values(fonts)
        visual_identity["typography"]["heading"] = fonts[0]
        visual_identity["typography"]["body"] = fonts[1] if len(fonts) > 1 else fonts[0]

    return visual_identity


def _extract_branding_colors(branding: dict) -> list[str]:
    raw_colors = branding.get("colors") or branding.get("palette") or []
    if isinstance(raw_colors, dict):
        raw_colors = list(raw_colors.values())
    colors = []
    for item in raw_colors:
        if isinstance(item, str):
            colors.append(item)
        elif isinstance(item, dict):
            value = item.get("hex") or item.get("value") or item.get("color")
            if value:
                colors.append(value)
    return _dedupe_values(colors)


def _extract_fonts_from_branding(typography: dict, fonts_array: list) -> list[str]:
    families = typography.get("fonts") or typography.get("families") or []
    if isinstance(families, list):
        return [f.get("family") or str(f) if isinstance(f, dict) else str(f) for f in families if f]
    font_map = typography.get("fontFamilies", {})
    if isinstance(font_map, dict):
        return list(font_map.values())
    return [str(f.get("family")) for f in fonts_array if isinstance(f, dict) and f.get("family")]


def _dedupe_values(values: list[str]) -> list[str]:
    seen = set()
    deduped = []
    for value in values:
        key = value.strip().lower()
        if key and key not in seen:
            seen.add(key)
            deduped.append(value)
    return deduped


def score_coherence(
    visual_identity: dict,
    brand_voice: dict,
    content_strategy: dict,
    positioning: dict,
) -> dict:
    palette_count = len(visual_identity.get("colors", {}).get("palette", []))
    cta_count = len(content_strategy.get("ctaPatterns", []))
    tone_count = len(brand_voice.get("tone", []))
    has_value_prop = bool(positioning.get("valueProposition"))

    visual_voice_alignment = min(100, 55 + palette_count * 4 + tone_count * 6)
    positioning_consistency = 80 if has_value_prop else 45
    ux_messaging_fit = min(100, 60 + cta_count * 5)
    overall = round((visual_voice_alignment + positioning_consistency + ux_messaging_fit) / 3)

    contradictions = []
    if cta_count == 0:
        contradictions.append("No clear call-to-action was detected in primary interactive text.")
    if palette_count == 0:
        contradictions.append("No explicit brand color tokens were found in inline HTML/CSS.")
    if len(brand_voice.get("tone", [])) > 4:
        contradictions.append("Brand voice appears broad; validate whether the messaging is trying to serve too many personas.")

    return {
        "visualVoiceAlignment": visual_voice_alignment,
        "positioningConsistency": positioning_consistency,
        "uxMessagingFit": ux_messaging_fit,
        "overall": overall,
        "contradictions": contradictions,
    }


def _derive_brand_name(title: str, domain: str) -> str:
    if title:
        return title.split("|")[0].split("-")[0].strip()[:80]
    if domain:
        return domain.replace("www.", "").split(".")[0].title()
    return "Unknown Brand"
