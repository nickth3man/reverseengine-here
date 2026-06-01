# BrandDNA Open-Source Stack

This document records the inventory, research, and selections used to minimize proprietary dependencies while retaining Firecrawl as an optional user-configured adapter.

## Assumptions

- BrandDNA must run locally without paid APIs or hosted services by default.
- Firecrawl is retained as an optional enhanced adapter because the user has an API key and explicitly wants to keep it.
- Optional integrations must be self-hostable and OSI-licensed at the tool layer.
- Optional local LLM model licenses vary, so users must select compatible models explicitly.
- The default path remains dependency-light; richer extraction is enabled through optional OSS dependencies.

## Phase 1: Inventory

| Original item | Role | Issue |
| --- | --- | --- |
| Firecrawl hosted scrape/branding API | Web scraping, JS-heavy rendering, branding extraction | Retained as optional, not required |
| Context.dev / Brand.dev styleguide API | Design token/styleguide extraction | Hosted/commercial API |
| Claude, GPT, Gemini APIs | Brand voice, positioning, strategy analysis | Closed hosted model APIs |
| S3 / Cloudflare R2 | Object storage for generated reports | Hosted infrastructure dependency |
| Closed hosted vector/search/database services | Catalog persistence and search | Hosted infrastructure dependency |

Open-source items already acceptable: Python stdlib, Next.js, React, PostgreSQL, dembrandt under MIT, and Playwright under Apache-2.0.

## Phase 2: Research Summary

Research was performed with Firecrawl search and scout repository review.

| Need | Candidates | License / Status Notes |
| --- | --- | --- |
| Browser rendering and JS extraction | Playwright, Crawlee | Playwright is Apache-2.0; Crawlee is Apache-2.0; both are actively maintained and self-hostable. |
| Static crawling and metadata | Trafilatura, Scrapy, Mozilla Readability, metascraper | Trafilatura current versions are Apache-2.0; Scrapy BSD; Readability Apache-2.0; metascraper MIT. |
| Design token extraction | dembrandt, brandmd, Project Wallace CSS design tokens | dembrandt is MIT and closest to BrandDNA; brandmd MIT but proprietary vision mode should be avoided; Project Wallace is useful for W3C tokens. |
| Local NLP | textstat, vaderSentiment, spaCy, YAKE, Ollama | textstat MIT; VADER MIT; spaCy MIT; YAKE LGPLv3; Ollama MIT but model licenses vary. |
| Screenshot/CV | Playwright screenshots, sharp, Color Thief, Tesseract.js, OpenCV | Playwright Apache-2.0; sharp Apache-2.0 package; Color Thief MIT; Tesseract.js Apache-2.0; OpenCV Apache-2.0. |
| Accessibility | axe-core | MPL-2.0, self-hostable browser engine. |
| Storage/search | local filesystem, PostgreSQL, pgvector, MinIO | Filesystem for v1; PostgreSQL open-source license; MinIO AGPLv3 if object storage is needed. |

## Phase 3: Selected Replacements

| Original | Selected replacement | Why |
| --- | --- | --- |
| Firecrawl hosted scrape/branding API | Retained as optional adapter; static/Playwright remain fallbacks | User has API key; Firecrawl gives high-quality scrape/branding extraction while baseline remains no-key runnable. |
| Context.dev / Brand.dev | dembrandt-derived Playwright extraction | Closest feature match for visual tokens, components, motion, frameworks; MIT. |
| Claude/GPT/Gemini APIs | Heuristics + textstat/VADER; optional Ollama | Local, no hosted API; MIT tooling; model-dependent optional layer. |
| S3/R2 | local filesystem now; MinIO later | Current app only needs report files; MinIO is self-hostable if object storage becomes necessary. |
| Hosted DB/search | local JSON now; PostgreSQL + pgvector later | Current catalog works from files; Postgres/pgvector fits future self-hosted search. |

## Phase 4: Build Decisions

Implemented now:

- `--render-mode static|browser|firecrawl|auto` on `branddna analyze`.
- `firecrawl` mode uses `FIRECRAWL_API_KEY` and never persists the key.
- `auto` mode prefers Firecrawl when `FIRECRAWL_API_KEY` exists, then falls back to browser/static behavior.
- `browser` mode uses open-source Playwright when installed.
- `--local-nlp` enriches reports with local textstat/VADER when installed.
- `branddna oss-stack` prints the substitution log.
- Optional dependencies live under `pip install -e .[oss]`.

Not yet vendored:

- Full dembrandt extractor port. The current extractor keeps the same schema and is ready to accept dembrandt-derived computed-style output in a future module.
- Crawlee multi-page queue. Current build remains single-page with link/date extraction.
- PostgreSQL/pgvector persistence. Current build remains file-based.

## Setup

Baseline:

```powershell
pip install -e .[dev]
python -m branddna.cli analyze https://found42.com --output data/reports/found42.generated.json --markdown data/reports/found42.generated.md
```

Open-source enhanced mode:

```powershell
pip install -e .[dev,oss]
python -m playwright install chromium
python -m branddna.cli analyze https://found42.com --render-mode auto --local-nlp --output data/reports/found42.generated.json --markdown data/reports/found42.generated.md
```

Firecrawl enhanced mode:

```powershell
$env:FIRECRAWL_API_KEY="fc-your-key"
python -m branddna.cli analyze https://found42.com --render-mode firecrawl --output data/reports/found42.firecrawl.json --markdown data/reports/found42.firecrawl.md
```

Substitution log:

```powershell
python -m branddna.cli oss-stack
```
