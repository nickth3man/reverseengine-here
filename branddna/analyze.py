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
from branddna.fetch import fetch_html
from branddna.models import AnalysisOptions, Report


def analyze_source(source: str, options: AnalysisOptions | None = None) -> Report:
    options = options or AnalysisOptions()
    html = fetch_html(source, timeout_seconds=options.timeout_seconds)
    snapshot = parse_snapshot(source, html, max_text_chars=options.max_text_chars)
    visual_identity = extract_visual_identity(snapshot)
    legal = extract_legal(snapshot)
    brand_voice = extract_brand_voice(snapshot)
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
