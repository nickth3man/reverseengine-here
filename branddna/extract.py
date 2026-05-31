"""Deterministic baseline extraction from HTML.

These extractors are intentionally conservative. They make the v1 project
runnable without external services, while Firecrawl and dembrandt adapters can
later replace the low-level extraction steps.
"""

from __future__ import annotations

import html
import re
from collections import Counter
from datetime import UTC, date, datetime
from html.parser import HTMLParser

from branddna.models import PageSnapshot


HEX_COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}\b")
RGB_COLOR_RE = re.compile(r"rgba?\([^)]*\)", re.IGNORECASE)
FONT_RE = re.compile(r"font-family\s*:\s*([^;\"']+)", re.IGNORECASE)
COPYRIGHT_RE = re.compile(
    r"(?:©|&copy;|\(c\)|copyright)\s*(?:\D{0,40})?(?P<start>19\d{2}|20\d{2})(?:\s*[-–—]\s*(?P<end>19\d{2}|20\d{2}))?",
    re.IGNORECASE,
)
ISO_DATE_RE = re.compile(r"(?P<year>20\d{2})[-/](?P<month>1[0-2]|0?[1-9])[-/](?P<day>3[01]|[12]\d|0?[1-9])\b")
URL_DATE_RE = re.compile(r"/(?P<year>20\d{2})/(?P<month>1[0-2]|0?[1-9])/(?P<day>3[01]|[12]\d|0?[1-9])(?:/|$)")
MONTH_DATE_RE = re.compile(
    r"(?P<month>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+"
    r"(?P<day>0?[1-9]|[12]\d|3[01]),\s*(?P<year>20\d{2})",
    re.IGNORECASE,
)
BLOG_PATH_MARKERS = ("/blog", "/news", "/press", "/article", "/articles", "/resources", "/insights")
INSTRUCTION_VERBS = {
    "add", "apply", "build", "choose", "click", "configure", "connect", "copy", "create", "deploy",
    "download", "enable", "enter", "follow", "generate", "install", "open", "paste", "run", "select",
    "set", "submit", "upload", "use", "write",
}
CTA_PHRASES = {"get started", "learn more", "book a demo", "contact us", "start free", "try free"}
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


class _SnapshotParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self.headings: list[str] = []
        self.ctas: list[str] = []
        self.links: list[str] = []
        self.link_records: list[dict] = []
        self.time_records: list[dict] = []
        self.footer_parts: list[str] = []
        self.text_parts: list[str] = []
        self._tag_stack: list[str] = []
        self._current_link: dict | None = None
        self._current_time: dict | None = None
        self._meta_description_next = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {name.lower(): value or "" for name, value in attrs}
        self._tag_stack.append(tag.lower())

        if tag.lower() == "meta" and attr_map.get("name", "").lower() == "description":
            self.description = attr_map.get("content", "")
        if tag.lower() == "a":
            href = attr_map.get("href")
            self._current_link = {
                "href": href,
                "text": attr_map.get("aria-label") or attr_map.get("title") or "",
                "context": _context_from_stack(self._tag_stack),
            }
            if href:
                self.links.append(href)
        if tag.lower() == "time":
            self._current_time = {
                "datetime": attr_map.get("datetime", ""),
                "text": "",
                "context": _context_from_stack(self._tag_stack),
            }

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self._tag_stack and self._tag_stack[-1] == tag:
            self._tag_stack.pop()
        elif tag in self._tag_stack:
            self._tag_stack.remove(tag)
        if tag == "a" and self._current_link:
            if self._current_link.get("href"):
                self.link_records.append(self._current_link)
            self._current_link = None
        if tag == "time" and self._current_time:
            self.time_records.append(self._current_time)
            self._current_time = None

    def handle_data(self, data: str) -> None:
        text = " ".join(html.unescape(data).split())
        if not text:
            return

        current_tag = self._tag_stack[-1] if self._tag_stack else ""
        if current_tag == "title":
            self.title = text
        elif current_tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(text)
        elif current_tag in {"button", "a"} and _looks_like_cta(text):
            self.ctas.append(text)

        if self._current_link is not None:
            self._current_link["text"] = " ".join([self._current_link.get("text", ""), text]).strip()
        if self._current_time is not None:
            self._current_time["text"] = " ".join([self._current_time.get("text", ""), text]).strip()
        if "footer" in self._tag_stack:
            self.footer_parts.append(text)

        if current_tag not in {"script", "style", "noscript"}:
            self.text_parts.append(text)


def parse_snapshot(url: str, html_source: str, max_text_chars: int = 12000) -> PageSnapshot:
    parser = _SnapshotParser()
    parser.feed(html_source)
    text = " ".join(parser.text_parts)[:max_text_chars]
    return PageSnapshot(
        url=url,
        html=html_source,
        title=parser.title,
        description=parser.description,
        headings=_dedupe(parser.headings),
        ctas=_dedupe(parser.ctas),
        links=_dedupe(parser.links),
        link_records=_dedupe_records(parser.link_records, ("href", "text")),
        time_records=parser.time_records,
        footer_text=" ".join(parser.footer_parts),
        text=text,
    )


def extract_visual_identity(snapshot: PageSnapshot) -> dict:
    colors = _extract_colors(snapshot.html)
    primary = _choose_primary_color(colors)
    secondary = next((color for color in colors if color != primary), None)
    fonts = _extract_fonts(snapshot.html)
    return {
        "colors": {
            "palette": colors,
            "declaredPalette": colors,
            "observedPalette": [],
            "primary": primary,
            "secondary": secondary,
            "evidence": [
                {"value": color, "count": count, "source": "html-css", "confidence": "medium"}
                for color, count in _count_colors(snapshot.html)[:12]
            ],
        },
        "typography": {
            "families": fonts,
            "heading": fonts[0] if fonts else None,
            "body": fonts[1] if len(fonts) > 1 else fonts[0] if fonts else None,
        },
        "spacing": {"baseUnit": 4, "scale": [4, 8, 12, 16, 24, 32, 48, 64]},
        "components": _infer_components(snapshot),
        "uiFrameworks": _infer_frameworks(snapshot.html),
    }


def extract_content_strategy(snapshot: PageSnapshot) -> dict:
    return {
        "primaryMessage": snapshot.headings[0] if snapshot.headings else snapshot.title,
        "headings": snapshot.headings[:20],
        "ctaPatterns": [{"text": cta, "role": _classify_cta(cta)} for cta in snapshot.ctas[:12]],
        "linkCount": len(snapshot.links),
        "linkProfile": _build_link_profile(snapshot),
        "links": _build_rich_links(snapshot),
        "socialProofSignals": _find_social_proof(snapshot.text),
        "freshness": _extract_freshness(snapshot),
        "snippets": _build_snippets(snapshot),
        "evidence": [
            {"type": "heading", "text": heading, "confidence": "high"}
            for heading in snapshot.headings[:10]
        ],
    }


def extract_brand_voice(snapshot: PageSnapshot) -> dict:
    text = snapshot.text.lower()
    tones = []
    if any(word in text for word in ["developer", "api", "docs", "infrastructure"]):
        tones.append("technical")
    if any(word in text for word in ["enterprise", "secure", "compliance", "trusted"]):
        tones.append("authoritative")
    if any(word in text for word in ["simple", "easy", "beautiful", "delight"]):
        tones.append("approachable")
    if any(word in text for word in ["faster", "scale", "automate", "accelerate"]):
        tones.append("ambitious")

    return {
        "tone": tones or ["neutral"],
        "formality": "professional" if len(snapshot.text.split()) > 80 else "concise",
        "persona": _infer_persona(tones),
        "keyThemes": _infer_themes(text),
        "sourceSnippets": (snapshot.headings[:5] + snapshot.ctas[:5])[:10],
    }


def extract_positioning(snapshot: PageSnapshot, brand_voice: dict) -> dict:
    text = snapshot.text.lower()
    strategy = "differentiation"
    if any(word in text for word in ["affordable", "low cost", "free", "save money"]):
        strategy = "cost leadership"
    if any(word in text for word in ["for teams", "for developers", "for startups", "for enterprise"]):
        strategy = "focused differentiation"

    primary = snapshot.headings[0] if snapshot.headings else snapshot.description or snapshot.title
    return {
        "strategyType": strategy,
        "targetAudience": _infer_audience(text),
        "valueProposition": primary,
        "goldenCircle": {
            "why": _infer_why(text),
            "how": _infer_how(text, brand_voice),
            "what": primary,
        },
    }


def extract_interaction_design(snapshot: PageSnapshot) -> dict:
    html_source = snapshot.html.lower()
    has_transition = "transition" in html_source
    has_animation = "animation" in html_source or "@keyframes" in html_source
    return {
        "motion": {
            "hasTransitions": has_transition,
            "hasAnimations": has_animation,
            "patterns": [
                {
                    "element": "interactive",
                    "effect": "transition-driven state changes",
                    "confidence": "low",
                }
            ] if has_transition else [],
        },
        "states": {
            "hoverDetected": ":hover" in html_source,
            "focusDetected": ":focus" in html_source or ":focus-visible" in html_source,
        },
        "persuasionPatterns": _find_persuasion_patterns(snapshot.text),
    }


def extract_perception_metrics(snapshot: PageSnapshot) -> dict:
    text_words = len(snapshot.text.split())
    link_count = len(snapshot.links)
    heading_count = len(snapshot.headings)
    color_count = len(_extract_colors(snapshot.html))
    complexity = min(100, 20 + heading_count * 5 + link_count + color_count * 3)
    instruction = _calculate_instruction_density(snapshot)
    return {
        "visualComplexity": complexity,
        "textDensity": min(100, text_words // 8),
        "instructionDensity": instruction["score"],
        "instructionSignals": instruction["signals"],
        "interactionDensity": min(100, link_count * 2),
        "source": "dom-heuristic",
        "confidence": "low",
    }


def extract_legal(snapshot: PageSnapshot) -> dict:
    copyright_info = _extract_copyright(snapshot)
    return {
        "copyrightYear": copyright_info.get("year"),
        "copyrightEvidence": copyright_info.get("evidence"),
        "copyrightConfidence": copyright_info.get("confidence", "none"),
    }


def _extract_colors(html_source: str) -> list[str]:
    return [color for color, _ in _count_colors(html_source)[:12]]


def _count_colors(html_source: str) -> list[tuple[str, int]]:
    colors = HEX_COLOR_RE.findall(html_source) + RGB_COLOR_RE.findall(html_source)
    counts = Counter(color.lower() for color in colors)
    return counts.most_common()


def _choose_primary_color(colors: list[str]) -> str | None:
    hex_colors = [color for color in colors if color.startswith("#") and len(color) == 7]
    if not hex_colors:
        return colors[0] if colors else None
    return max(hex_colors, key=_brand_color_score)


def _brand_color_score(color: str) -> float:
    red = int(color[1:3], 16)
    green = int(color[3:5], 16)
    blue = int(color[5:7], 16)
    saturation = max(red, green, blue) - min(red, green, blue)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    neutral_penalty = 45 if luminance < 35 or luminance > 235 else 0
    return saturation - neutral_penalty


def _find_persuasion_patterns(text: str) -> list[dict]:
    lowered = text.lower()
    patterns = []
    checks = {
        "urgency": ["limited time", "today only", "before it's gone", "now"],
        "scarcity": ["only", "left", "selling out", "limited seats"],
        "social proof": ["trusted by", "customers", "teams at", "rated"],
        "risk reversal": ["free trial", "no credit card", "cancel anytime"],
    }
    for label, markers in checks.items():
        if any(marker in lowered for marker in markers):
            patterns.append({"type": label, "risk": "low", "confidence": "medium"})
    return patterns


def _extract_copyright(snapshot: PageSnapshot) -> dict:
    current_year = datetime.now(UTC).year
    for source_text, confidence in ((snapshot.footer_text, "high"), (snapshot.text, "low")):
        for match in COPYRIGHT_RE.finditer(source_text):
            year = int(match.group("end") or match.group("start"))
            if 1990 <= year <= current_year + 1:
                return {
                    "year": year,
                    "evidence": match.group(0).strip(),
                    "confidence": confidence,
                }
    return {"year": None, "evidence": None, "confidence": "none"}


def _extract_freshness(snapshot: PageSnapshot) -> dict:
    candidates = []
    for record in snapshot.time_records:
        parsed = _parse_date(record.get("datetime", "")) or _parse_date(record.get("text", ""))
        if parsed:
            candidates.append((parsed, None, record.get("text") or record.get("datetime"), "high"))

    for link in snapshot.link_records:
        href = link.get("href", "")
        text = link.get("text", "")
        if not _is_content_link(href):
            continue
        parsed = _parse_date(href) or _parse_date(text)
        if parsed:
            candidates.append((parsed, href, text or href, "medium"))

    valid = [(dt, href, evidence, confidence) for dt, href, evidence, confidence in candidates if dt <= date.today()]
    if not valid:
        return {
            "latestBlogPostPublishedDate": None,
            "latestBlogUrl": _find_last_blog_url(snapshot.link_records),
            "confidence": "none",
        }

    latest_date, href, evidence, confidence = max(valid, key=lambda item: item[0])
    return {
        "latestBlogPostPublishedDate": latest_date.isoformat(),
        "latestBlogUrl": href or _find_last_blog_url(snapshot.link_records),
        "evidence": evidence,
        "confidence": confidence,
    }


def _find_last_blog_url(link_records: list[dict]) -> str | None:
    for record in link_records:
        href = record.get("href", "")
        if _is_content_link(href):
            return href
    return None


def _parse_date(value: str) -> date | None:
    iso_match = ISO_DATE_RE.search(value)
    if iso_match:
        return _safe_date(iso_match)
    url_match = URL_DATE_RE.search(value)
    if url_match:
        return _safe_date(url_match)
    month_match = MONTH_DATE_RE.search(value)
    if month_match:
        month = MONTHS[month_match.group("month").lower()[:3]]
        return _safe_date_parts(int(month_match.group("year")), month, int(month_match.group("day")))
    return None


def _safe_date(match: re.Match[str]) -> date | None:
    return _safe_date_parts(int(match.group("year")), int(match.group("month")), int(match.group("day")))


def _safe_date_parts(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _is_content_link(href: str) -> bool:
    lowered = href.lower()
    return any(marker in lowered for marker in BLOG_PATH_MARKERS)


def _build_link_profile(snapshot: PageSnapshot) -> dict:
    records = _build_rich_links(snapshot)
    return {
        "total": len(records),
        "content": sum(1 for record in records if record["type"] == "content"),
        "contact": sum(1 for record in records if record["type"] == "contact"),
        "external": sum(1 for record in records if record["type"] == "external"),
        "internal": sum(1 for record in records if record["type"] == "internal"),
    }


def _build_rich_links(snapshot: PageSnapshot) -> list[dict]:
    records = snapshot.link_records or [{"href": href, "text": "", "context": "unknown"} for href in snapshot.links]
    rich = []
    for record in records[:50]:
        href = record.get("href", "")
        rich.append({
            "href": href,
            "text": record.get("text", ""),
            "type": _classify_link(href),
            "context": record.get("context", "unknown"),
        })
    return rich


def _classify_link(href: str) -> str:
    lowered = href.lower()
    if _is_content_link(lowered):
        return "content"
    if lowered.startswith(("mailto:", "tel:")) or "contact" in lowered:
        return "contact"
    if lowered.startswith(("http://", "https://")):
        return "external"
    return "internal"


def _build_snippets(snapshot: PageSnapshot) -> list[dict]:
    snippets = []
    for heading in snapshot.headings[:8]:
        snippets.append({"type": "heading", "text": heading, "confidence": "high"})
    for cta in snapshot.ctas[:6]:
        snippets.append({"type": "cta", "text": cta, "confidence": "high"})
    for record in snapshot.time_records[:4]:
        text = record.get("text") or record.get("datetime")
        if text:
            snippets.append({"type": "date", "text": text, "confidence": "medium"})
    return snippets[:16]


def _calculate_instruction_density(snapshot: PageSnapshot) -> dict:
    sentences = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", snapshot.text) if sentence.strip()]
    total_sentences = max(1, len(sentences))
    imperative_sentences = 0
    numbered_steps = 0
    examples = []

    for sentence in sentences:
        lowered = sentence.lower()
        words = lowered.split()
        first_word = re.sub(r"[^a-z]", "", words[0]) if words else ""
        is_numbered = bool(re.match(r"^\d+[.)]\s+", sentence))
        is_instruction = (
            lowered.startswith("how to ")
            or " step " in f" {lowered} "
            or first_word in INSTRUCTION_VERBS
            or is_numbered
        )
        if lowered in CTA_PHRASES:
            is_instruction = False
        if is_instruction:
            imperative_sentences += 1
            examples.append(sentence[:180])
            if is_numbered or first_word in INSTRUCTION_VERBS:
                numbered_steps += 1

    return {
        "score": min(100, round((imperative_sentences / total_sentences) * 100)),
        "signals": {
            "imperativeSentences": imperative_sentences,
            "numberedSteps": numbered_steps,
            "sourceSnippets": examples[:6],
        },
    }


def _extract_fonts(html_source: str) -> list[str]:
    families: list[str] = []
    for match in FONT_RE.finditer(html_source):
        for font in match.group(1).split(","):
            cleaned = font.strip().strip("'\"")
            if cleaned and cleaned.lower() not in {"serif", "sans-serif", "monospace"}:
                families.append(cleaned)
    return _dedupe(families)[:8]


def _infer_components(snapshot: PageSnapshot) -> dict:
    html_source = snapshot.html.lower()
    return {
        "buttons": html_source.count("<button") + len(snapshot.ctas),
        "forms": html_source.count("<form"),
        "inputs": html_source.count("<input"),
        "navigationLinks": min(len(snapshot.links), 50),
    }


def _infer_frameworks(html_source: str) -> list[str]:
    checks = {
        "Tailwind CSS": ["tailwind", "text-", "bg-", "px-", "rounded-"],
        "Bootstrap": ["bootstrap", "container-fluid", "btn btn-"],
        "Next.js": ["__next", "next/static"],
        "React": ["data-reactroot", "react"],
        "Webflow": ["webflow"],
    }
    lowered = html_source.lower()
    return [name for name, markers in checks.items() if any(marker in lowered for marker in markers)]


def _context_from_stack(stack: list[str]) -> str:
    for context in ("footer", "nav", "article", "main", "header"):
        if context in stack:
            return context
    return "body"


def _find_social_proof(text: str) -> list[str]:
    signals = []
    lowered = text.lower()
    for label, markers in {
        "customer logos": ["trusted by", "customers", "teams at"],
        "metrics": ["million", "billion", "%", "x faster"],
        "testimonials": ["testimonial", "said", "quote"],
        "case studies": ["case study", "customer story"],
    }.items():
        if any(marker in lowered for marker in markers):
            signals.append(label)
    return signals


def _looks_like_cta(text: str) -> bool:
    words = text.split()
    if not 1 <= len(words) <= 6:
        return False
    lowered = text.lower()
    return any(
        marker in lowered
        for marker in ["start", "try", "get", "contact", "book", "demo", "sign", "join", "learn", "download"]
    )


def _classify_cta(text: str) -> str:
    lowered = text.lower()
    if any(word in lowered for word in ["start", "try", "sign", "join"]):
        return "conversion"
    if any(word in lowered for word in ["contact", "book", "demo"]):
        return "sales"
    return "education"


def _infer_persona(tones: list[str]) -> str:
    if "technical" in tones and "authoritative" in tones:
        return "trusted expert"
    if "ambitious" in tones:
        return "growth partner"
    if "approachable" in tones:
        return "friendly guide"
    return "pragmatic operator"


def _infer_themes(text: str) -> list[str]:
    themes = []
    for label, markers in {
        "speed": ["fast", "faster", "accelerate", "instant"],
        "simplicity": ["simple", "easy", "no-code", "effortless"],
        "trust": ["secure", "trusted", "compliance", "reliable"],
        "scale": ["scale", "global", "enterprise", "infrastructure"],
        "craft": ["beautiful", "design", "experience", "delight"],
    }.items():
        if any(marker in text for marker in markers):
            themes.append(label)
    return themes or ["general utility"]


def _infer_audience(text: str) -> str:
    if "developer" in text or "api" in text:
        return "developers and technical teams"
    if "enterprise" in text:
        return "enterprise buyers"
    if "startup" in text:
        return "startups and founders"
    if "team" in text:
        return "cross-functional teams"
    return "general business audience"


def _infer_why(text: str) -> str:
    if "internet" in text and "business" in text:
        return "Enable businesses to operate and grow online."
    if "simple" in text or "easy" in text:
        return "Reduce complexity so customers can move faster."
    if "secure" in text or "trusted" in text:
        return "Create confidence in high-stakes digital workflows."
    return "Help customers achieve a practical business outcome."


def _infer_how(text: str, brand_voice: dict) -> str:
    if "technical" in brand_voice.get("tone", []):
        return "Through technical infrastructure, APIs, and repeatable workflows."
    if "simplicity" in brand_voice.get("keyThemes", []):
        return "Through simplified product experiences and clear calls to action."
    return "Through a focused product promise and consistent web experience."


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    deduped = []
    for value in values:
        key = value.strip().lower()
        if key and key not in seen:
            seen.add(key)
            deduped.append(value.strip())
    return deduped


def _dedupe_records(records: list[dict], keys: tuple[str, ...]) -> list[dict]:
    seen = set()
    deduped = []
    for record in records:
        key = tuple(str(record.get(name, "")).strip().lower() for name in keys)
        if key not in seen:
            seen.add(key)
            deduped.append(record)
    return deduped
