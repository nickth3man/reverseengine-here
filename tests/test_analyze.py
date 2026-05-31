from branddna.analyze import analyze_source
from branddna.validate import validate_report


def test_analyze_local_fixture_generates_valid_report() -> None:
    report = analyze_source("tests/fixtures/acme.html")

    validate_report(report)
    assert report["brand"]["name"] == "Acme Cloud"
    assert report["visualIdentity"]["colors"]["primary"] == "#2563eb"
    assert "technical" in report["brandVoice"]["tone"]
    assert report["coherenceScore"]["overall"] >= 70


def test_cta_extraction() -> None:
    report = analyze_source("tests/fixtures/acme.html")
    ctas = [cta["text"] for cta in report["contentStrategy"]["ctaPatterns"]]

    assert "Start free" in ctas
    assert "Book a demo" in ctas


def test_metadata_and_freshness_extraction() -> None:
    report = analyze_source("tests/fixtures/acme.html")

    assert report["brand"]["legal"]["copyrightYear"] == 2026
    assert report["contentStrategy"]["freshness"]["latestBlogPostPublishedDate"] == "2026-05-21"
    assert report["contentStrategy"]["freshness"]["latestBlogUrl"] == "/blog/2026/05/21/ai-deployment-playbook"


def test_instruction_density_and_rich_links() -> None:
    report = analyze_source("tests/fixtures/acme.html")

    assert report["perceptionMetrics"]["instructionDensity"] > 0
    assert report["perceptionMetrics"]["instructionSignals"]["numberedSteps"] == 3
    assert report["contentStrategy"]["linkProfile"]["total"] == 4
    assert any(link["text"] == "AI deployment playbook" for link in report["contentStrategy"]["links"])
    assert any(snippet["type"] == "heading" for snippet in report["contentStrategy"]["snippets"])
