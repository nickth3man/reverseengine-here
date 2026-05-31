"""Project-level validation for Brand DNA reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REQUIRED_TOP_LEVEL = {
    "schemaVersion",
    "generatedAt",
    "brand",
    "visualIdentity",
    "interactionDesign",
    "perceptionMetrics",
    "brandVoice",
    "contentStrategy",
    "positioning",
    "coherenceScore",
}


class ValidationError(ValueError):
    """Raised when a Brand DNA report is structurally invalid."""


def load_report(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_report(report: dict[str, Any]) -> None:
    missing = sorted(REQUIRED_TOP_LEVEL - set(report))
    if missing:
        raise ValidationError(f"Missing top-level keys: {', '.join(missing)}")

    brand = report.get("brand", {})
    if not brand.get("name") or not brand.get("domain"):
        raise ValidationError("brand.name and brand.domain are required")

    score = report.get("coherenceScore", {}).get("overall")
    if not isinstance(score, int) or not 0 <= score <= 100:
        raise ValidationError("coherenceScore.overall must be an integer from 0 to 100")

    tones = report.get("brandVoice", {}).get("tone")
    if not isinstance(tones, list) or not tones:
        raise ValidationError("brandVoice.tone must be a non-empty list")
