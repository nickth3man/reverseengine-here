"""Human-readable report rendering."""

from __future__ import annotations

import json


def render_markdown(report: dict) -> str:
    brand = report["brand"]
    colors = report["visualIdentity"]["colors"]
    score = report["coherenceScore"]
    ctas = report["contentStrategy"].get("ctaPatterns", [])
    contradictions = score.get("contradictions", [])

    lines = [
        f"# Brand DNA Report: {brand['name']}",
        "",
        f"Source: `{brand['sourceUrl']}`",
        f"Generated: `{report['generatedAt']}`",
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
        f"- Fonts: {', '.join(report['visualIdentity']['typography'].get('families', [])) or 'Not detected'}",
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
