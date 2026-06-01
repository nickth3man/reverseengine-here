"""Open-source replacement inventory for BrandDNA."""

SUBSTITUTIONS = [
    {
        "original": "Firecrawl hosted scrape/branding API",
        "replacement": "Retained as optional adapter; static/Playwright remain fallbacks",
        "license": "Hosted service; fallback stack is open-source",
        "reason": "User has an API key and wants Firecrawl kept for higher-quality scrape/branding extraction without making it mandatory.",
    },
    {
        "original": "Context.dev / Brand.dev styleguide API",
        "replacement": "dembrandt-derived Playwright computed-style extraction",
        "license": "MIT",
        "reason": "Open-source design token extraction for colors, typography, spacing, components, motion, and frameworks.",
    },
    {
        "original": "Claude/GPT/Gemini hosted brand analysis",
        "replacement": "textstat + vaderSentiment + heuristics; optional Ollama local models",
        "license": "MIT / model-dependent",
        "reason": "Local readability, sentiment, keyword, and optional self-hosted LLM analysis.",
    },
    {
        "original": "S3/R2 hosted object storage",
        "replacement": "local filesystem for v1; MinIO for self-hosted object storage",
        "license": "AGPL-3.0 for MinIO server",
        "reason": "Reports remain file-based locally and can move to self-hosted object storage later.",
    },
    {
        "original": "Closed hosted database/search services",
        "replacement": "PostgreSQL + pgvector",
        "license": "PostgreSQL License / PostgreSQL-compatible pgvector license",
        "reason": "Self-hosted relational storage and vector similarity for future catalog search.",
    },
]


def render_substitution_log() -> str:
    lines = ["Original Tool -> Open-Source Replacement -> Reason"]
    for item in SUBSTITUTIONS:
        lines.append(f"- {item['original']} -> {item['replacement']} -> {item['reason']}")
    return "\n".join(lines)
