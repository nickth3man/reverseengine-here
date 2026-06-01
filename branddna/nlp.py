"""Optional open-source local NLP enrichment.

The default build stays dependency-free. When users install `branddna[oss]`, this
module enriches reports with OSI-licensed local libraries instead of paid LLM APIs.
"""

from __future__ import annotations

from collections import Counter
from importlib import import_module
import re


def analyze_text_locally(text: str) -> dict:
    words = re.findall(r"[A-Za-z][A-Za-z'-]+", text.lower())
    keywords = _top_keywords(words)
    result = {
        "provider": "local-open-source",
        "keywords": keywords,
        "availableAnalyzers": [],
    }

    try:
        textstat = import_module("textstat")

        result["availableAnalyzers"].append("textstat")
        result["readability"] = {
            "fleschReadingEase": round(textstat.flesch_reading_ease(text), 2),
            "fleschKincaidGrade": round(textstat.flesch_kincaid_grade(text), 2),
        }
    except Exception:  # noqa: BLE001 - optional dependency may be absent or unable to parse text.
        result["readability"] = None

    try:
        vader_module = import_module("vaderSentiment.vaderSentiment")
        SentimentIntensityAnalyzer = vader_module.SentimentIntensityAnalyzer

        analyzer = SentimentIntensityAnalyzer()
        result["availableAnalyzers"].append("vaderSentiment")
        result["sentiment"] = analyzer.polarity_scores(text)
    except Exception:  # noqa: BLE001 - optional dependency may be absent.
        result["sentiment"] = None

    return result


def _top_keywords(words: list[str]) -> list[dict]:
    stopwords = {
        "the", "and", "for", "with", "you", "your", "that", "this", "from", "are", "our", "can", "will",
        "not", "all", "has", "have", "was", "but", "more", "into", "their", "about", "how", "what",
    }
    counts = Counter(word for word in words if len(word) > 3 and word not in stopwords)
    return [{"term": term, "count": count} for term, count in counts.most_common(12)]
