# BrandDNA

BrandDNA reverse-engineers public websites into structured brand intelligence.

The project has two v1 surfaces:

- `branddna` CLI: analyze a public URL and write a Brand DNA Report as JSON and Markdown.
- `catalog` app: browse seed reports and compare extracted brand patterns.

The implementation is fully open-source and works without API keys. It provides a deterministic baseline analyzer, optional Playwright rendering, optional local NLP enrichment, and integration seams for dembrandt-derived design extraction.

## Why This Exists

Design-token extractors can identify colors, fonts, spacing, logos, and components. Competitive-intelligence tools can summarize messaging. BrandDNA combines those layers into one report:

- Visual identity
- Interaction and motion patterns
- Brand voice and tone
- Content hierarchy
- Strategic positioning
- Advantage vs. detriment scoring

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[dev]
branddna analyze https://stripe.com --output data/reports/stripe.generated.json --markdown data/reports/stripe.generated.md
pytest
```

Catalog preview:

```bash
cd catalog
npm install
npm run dev
```

## CLI Usage

```bash
branddna analyze https://example.com
branddna analyze https://example.com --output report.json --markdown report.md
branddna analyze https://example.com --render-mode auto --local-nlp --output report.json
branddna analyze https://example.com --render-mode firecrawl --output report.json
branddna validate data/reports/linear.json
branddna summarize data/reports/linear.json
branddna oss-stack
```

Enhanced open-source mode:

```bash
pip install -e .[dev,oss]
python -m playwright install chromium
branddna analyze https://example.com --render-mode auto --local-nlp
```

Firecrawl mode:

```bash
export FIRECRAWL_API_KEY="fc-your-key"
branddna analyze https://example.com --render-mode firecrawl --output report.json --markdown report.md
```

## Report Shape

The canonical schema lives at `schema/brand-dna.schema.json`.

Core sections:

- `brand`: identity and source metadata
- `visualIdentity`: colors, typography, spacing, components, framework hints
- `visualIdentity.logo`: logo URL when an adapter can detect it
- `interactionDesign`: hover/focus/motion patterns
- `brandVoice`: tone, persona, themes, reading style
- `contentStrategy`: headings, CTAs, social proof, IA summary
- `contentStrategy.freshness`: latest blog/news date and source URL when detectable
- `contentStrategy.linkProfile`: total, internal, external, contact, and content link counts
- `contentStrategy.snippets`: short evidence snippets for headings, CTAs, and dates
- `positioning`: audience, value proposition, Golden Circle, strategic posture
- `brand.legal`: copyright year and evidence
- `perceptionMetrics`: heuristic visual complexity, text density, instruction density, interaction density
- `coherenceScore`: measurable advantage/detriment judgments

The schema intentionally carries evidence-friendly fields inspired by adjacent tools and research:

- token evidence with `value`, `count`, `source`, and `confidence`
- declared vs. observed palettes for future screenshot and CSS comparison
- persuasion-pattern risk flags that distinguish benign persuasion from deceptive UX
- perception metrics that can later be replaced by screenshot/CV models

## Architecture

```text
URL
 |
 v
CLI analyzer
 |-- fetch page HTML with stdlib urllib or optional Playwright
 |-- extract metadata, text, headings, CTAs, inline styles
 |-- infer visual tokens and brand voice heuristically
 |-- score coherence and contradictions
 v
Brand DNA Report JSON + Markdown
 |
 v
Catalog app reads reports from data/reports
```

Open-source adapters:

- Firecrawl: optional hosted scrape/branding adapter when `FIRECRAWL_API_KEY` is configured
- Playwright: local JS rendering, computed DOM access, screenshots
- Crawlee/Trafilatura: future crawling, sitemaps, metadata, article extraction
- dembrandt-derived extractors: production visual-token extraction and motion capture
- textstat/VADER/Ollama: local open-source NLP enrichment

See `docs/open-source-stack.md` for the full proprietary-to-open-source substitution log.

## PDCA Cycle 1

### Plan

Problem: The project exists only as a brainstorm.

Hypothesis: A runnable open-source scaffold with a real report schema, CLI, tests, seed data, and catalog will make the concept concrete enough to iterate.

Success criteria:

- CLI can generate a report from a URL or local HTML fixture.
- Reports validate against project-level invariants.
- Catalog can render seed reports.
- Documentation describes the next integration cycles.

### Do

Implemented in this repository:

- Python CLI package under `branddna/`
- Shared JSON schema under `schema/`
- Seed reports under `data/reports/`
- Catalog app under `catalog/`
- Tests under `tests/`

### Check

Run:

```bash
pytest
python -m branddna.cli validate data/reports/linear.json
```

### Act

If the baseline works, standardize it as the v1 contract. Next cycles should replace heuristic extractors with Playwright/dembrandt-derived adapters and local open-source NLP/CV modules.

## Roadmap

1. Expand Playwright rendering into computed-style extraction.
2. Integrate dembrandt-derived visual tokens and interaction states.
3. Add optional Ollama strategy analyzer with structured outputs.
4. Add multi-site comparison and similarity search.
5. Add scheduled monitoring and diff reports.

## License

MIT
