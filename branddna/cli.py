"""Command-line interface for BrandDNA."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from branddna.analyze import analyze_source
from branddna.models import AnalysisOptions
from branddna.oss_stack import render_substitution_log
from branddna.render import render_markdown
from branddna.validate import ValidationError, load_report, validate_report


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "analyze":
            return _analyze(args)
        if args.command == "validate":
            return _validate(args)
        if args.command == "summarize":
            return _summarize(args)
        if args.command == "oss-stack":
            return _oss_stack()
    except Exception as exc:  # noqa: BLE001 - CLI boundary should surface concise errors.
        print(f"branddna: error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="branddna", description="Reverse-engineer websites into Brand DNA Reports.")
    subparsers = parser.add_subparsers(dest="command")

    analyze = subparsers.add_parser("analyze", help="Analyze a URL or local HTML file.")
    analyze.add_argument("source", help="URL or local HTML file path")
    analyze.add_argument("--output", "-o", help="Path for JSON report")
    analyze.add_argument("--markdown", "-m", help="Path for Markdown report")
    analyze.add_argument("--timeout", type=int, default=20, help="Fetch timeout in seconds")
    analyze.add_argument("--render-mode", choices=["static", "browser", "firecrawl", "auto"], default="static", help="Fetch raw HTML, render with Playwright, or use Firecrawl")
    analyze.add_argument("--local-nlp", action="store_true", help="Enable optional local open-source NLP enrichment")

    validate = subparsers.add_parser("validate", help="Validate a Brand DNA report.")
    validate.add_argument("report", help="Path to report JSON")

    summarize = subparsers.add_parser("summarize", help="Print a short report summary.")
    summarize.add_argument("report", help="Path to report JSON")

    subparsers.add_parser("oss-stack", help="Print the open-source substitution log.")
    return parser


def _analyze(args: argparse.Namespace) -> int:
    report = analyze_source(
        args.source,
        AnalysisOptions(timeout_seconds=args.timeout, render_mode=args.render_mode, local_nlp=args.local_nlp),
    )
    validate_report(report)
    output = json.dumps(report, indent=2)
    if args.output:
        _write(args.output, output + "\n")
    else:
        print(output)
    if args.markdown:
        _write(args.markdown, render_markdown(report))
    return 0


def _validate(args: argparse.Namespace) -> int:
    report = load_report(args.report)
    validate_report(report)
    print(f"Valid Brand DNA report: {args.report}")
    return 0


def _summarize(args: argparse.Namespace) -> int:
    report = load_report(args.report)
    validate_report(report)
    brand = report["brand"]
    score = report["coherenceScore"]
    tones = ", ".join(report["brandVoice"]["tone"])
    print(f"{brand['name']} ({brand['domain']}): {score['overall']}/100 coherence, tone: {tones}")
    return 0


def _oss_stack() -> int:
    print(render_substitution_log())
    return 0


def _write(path: str, content: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
