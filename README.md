# BrandDNA

BrandDNA reverse-engineers public websites into structured brand intelligence.

The project has two v1 surfaces:

- `branddna` CLI: analyze a public URL and write a Brand DNA Report as JSON and Markdown.
- `catalog` app: browse seed reports and compare extracted brand patterns.

The first implementation is intentionally small and fully open-source. It provides a deterministic baseline analyzer that works without API keys, plus integration seams for Firecrawl, dembrandt, and AI-based brand strategy analysis.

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
branddna validate data/reports/linear.json
branddna summarize data/reports/linear.json
```

## Report Shape

The canonical schema lives at `schema/brand-dna.schema.json`.

Core sections:

- `brand`: identity and source metadata
- `visualIdentity`: colors, typography, spacing, components, framework hints
- `interactionDesign`: hover/focus/motion patterns
- `brandVoice`: tone, persona, themes, reading style
- `contentStrategy`: headings, CTAs, social proof, IA summary
- `positioning`: audience, value proposition, Golden Circle, strategic posture
- `perceptionMetrics`: heuristic visual complexity, text density, interaction density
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
 |-- fetch page HTML with stdlib urllib
 |-- extract metadata, text, headings, CTAs, inline styles
 |-- infer visual tokens and brand voice heuristically
 |-- score coherence and contradictions
 v
Brand DNA Report JSON + Markdown
 |
 v
Catalog app reads reports from data/reports
```

Planned adapters:

- Firecrawl: robust scrape, branding format, JS-heavy sites
- dembrandt: production visual-token extraction and motion capture
- Claude/GPT: structured brand strategy and positioning analysis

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

If the baseline works, standardize it as the v1 contract. Next cycles should replace heuristic extractors with Firecrawl/dembrandt adapters and add AI-powered strategy analysis.

## Roadmap

1. Integrate Firecrawl scrape and branding output.
2. Integrate dembrandt for visual tokens and interaction states.
3. Add AI strategy analyzer with structured outputs.
4. Add multi-site comparison and similarity search.
5. Add scheduled monitoring and diff reports.

## License

MIT
