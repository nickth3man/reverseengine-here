"""Human-readable report rendering."""

from __future__ import annotations

import json


def render_markdown(report: dict) -> str:
    brand = report["brand"]
    colors = report["visualIdentity"]["colors"]
    score = report["coherenceScore"]
    content = report["contentStrategy"]
    metrics = report["perceptionMetrics"]
    ctas = report["contentStrategy"].get("ctaPatterns", [])
    contradictions = score.get("contradictions", [])
    legal = brand.get("legal", {})
    freshness = content.get("freshness", {})
    source = report.get("source", {})
    logo = report.get("visualIdentity", {}).get("logo", {})

    lines = [
        f"# Brand DNA Report: {brand['name']}",
        "",
        f"Source: `{brand['sourceUrl']}`",
        f"Generated: `{report['generatedAt']}`",
        f"Source adapter: {source.get('adapter', 'unknown')}",
        f"Markdown available: {source.get('hasMarkdown', False)}",
        f"Branding enrichment: {source.get('hasBranding', False)}",
        f"Copyright year: {legal.get('copyrightYear') or 'Not detected'}",
        f"Latest blog date: {freshness.get('latestBlogPostPublishedDate') or 'Not detected'}",
        "",
        "## Positioning",
        "",
        f"- Strategy: {report['positioning']['strategyType']}",
        f"- Audience: {report['positioning']['targetAudience']}",
        f"- Value proposition: {report['positioning']['valueProposition']}",
        "",
        "## Brand Voice",
        "",
        f"- Tone: {', '.join(report['brandVoice']['tone'])}",
        f"- Persona: {report['brandVoice']['persona']}",
        f"- Themes: {', '.join(report['brandVoice']['keyThemes'])}",
        "",
        "## Visual Identity",
        "",
        f"- Primary color: {colors.get('primary')}",
        f"- Palette: {', '.join(colors.get('palette', [])) or 'Not detected'}",
        f"- Firecrawl palette: {', '.join(colors.get('firecrawlPalette', [])) or 'Not detected'}",
        f"- Logo: {logo.get('url') or 'Not detected'}",
        f"- Fonts: {', '.join(report['visualIdentity']['typography'].get('families', [])) or 'Not detected'}",
        "",
        "## Content & Density",
        "",
        f"- Visual complexity: {metrics.get('visualComplexity')}/100",
        f"- Text density: {metrics.get('textDensity')}/100",
        f"- Instruction density: {metrics.get('instructionDensity', 0)}/100",
        f"- Links: {content.get('linkProfile', {}).get('total', content.get('linkCount', 0))}",
        f"- Social proof: {', '.join(content.get('socialProofSignals', [])) or 'Not detected'}",
        "",
        "## CTAs",
        "",
    ]
    lines.extend(f"- {cta['text']} ({cta['role']})" for cta in ctas)
    if not ctas:
        lines.append("- No CTA text detected")

    lines.extend([
        "",
        "## Coherence Score",
        "",
        f"- Overall: {score['overall']}/100",
        f"- Visual/voice alignment: {score['visualVoiceAlignment']}/100",
        f"- Positioning consistency: {score['positioningConsistency']}/100",
        f"- UX/messaging fit: {score['uxMessagingFit']}/100",
        "",
        "## Advantage / Detriment Notes",
        "",
    ])
    lines.extend(f"- {item}" for item in contradictions)
    if not contradictions:
        lines.append("- No major contradictions detected by the baseline analyzer.")

    lines.extend(["", "## Raw JSON", "", "```json", json.dumps(report, indent=2), "```", ""])
    return "\n".join(lines)
