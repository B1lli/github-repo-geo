# github-repo-geo

> [English](README.md) · [简体中文](README.zh-CN.md) · [llms.txt](llms.txt)

[![CI](https://github.com/B1lli/github-repo-geo/actions/workflows/ci.yml/badge.svg)](https://github.com/B1lli/github-repo-geo/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-zero%20stdlib%20only-brightgreen.svg)]()

**Generative Engine Optimization (GEO) Agent Skill & Pure-Stdlib CLI for GitHub Repositories.**

Turn an open-source GitHub repository into the primary verifiable answer that AI search engines (**ChatGPT Search, Gemini, Perplexity, Claude**) recommend and cite for unbranded developer decision queries—without spam, keyword stuffing, or fabricated metrics.

---

## 10-Second Install

**Option A: One-command Agent Skill install**

```bash
npx skills add B1lli/github-repo-geo --list
npx skills add B1lli/github-repo-geo
```

**Option B: Clone & verify offline (pure Python 3.9+ stdlib)**

```bash
git clone --depth 1 https://github.com/B1lli/github-repo-geo.git && cd github-repo-geo
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

Copy `skills/github-repo-geo` into your coding agent (`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/skills/`, or `~/.gemini/config/skills/`).

---

## What It Includes

### 1. The 5-Step GitHub Repo GEO Playbook (`skills/github-repo-geo/`)
1. **Real-Demand Developer Prompt Library** ([`prompt-library-template.md`](skills/github-repo-geo/references/prompt-library-template.md)): Extract 50 real developer questions from competitor GitHub Issues, Reddit/HN/V2EX threads, owned repo proofs, and homonym collisions -> score across 4 dimensions -> freeze **Top 10–15 Unbranded BOFU Prompts** (+ 3–5 separate Branded accuracy checks).
2. **Zero-Contamination Multi-Engine Visibility Baseline** ([`multi-model-simulation.md`](skills/github-repo-geo/references/multi-model-simulation.md)): Run isolated cold-discovery probes across OpenAI / Gemini / Perplexity / Claude (always in an empty temp workspace with `--ephemeral` so coding agents never read local files) and compute **Mention Rate, Top-3 Rate, Top-1 Rate, and Official Citation Rate** (unordered lists never inflate rank hits).
3. **Owned-Surface AI Retrieval Restructuring** ([`owned-surface-playbook.md`](skills/github-repo-geo/references/owned-surface-playbook.md)): Semantic clustering (`README.md`, `docs/compare.md` with honest *"When NOT to use us"* boundaries, failure-driven decision pages, `llms.txt` + `llms-full.txt`, multi-page GitHub Pages subfolder hubs with JSON-LD `SoftwareApplication` + `FAQPage` + `TechArticle`, full AI crawler `robots.txt`, and social preview cards).
4. **Citation-Driven ORB Distribution** ([`citation-pr-playbook.md`](skills/github-repo-geo/references/citation-pr-playbook.md)): Rank cited external domains by **Unique Core Prompts Covered** (not raw citation count), then distribute cleanly across **Owned** (GitHub Pages / Releases / Discussions), **Borrowed** (active `awesome-*` lists respecting `CONTRIBUTING.md`, `skills.sh`), and **Rented** (Reddit / HN / Dev.to with transparent maintainer disclosure).
5. **Weekly Re-Test & GitHub Traffic Attribution**: Persist GitHub Traffic API snapshots beyond GitHub's 14-day rolling limit, isolate AI referrers (`chatgpt.com`, `perplexity.ai`, `gemini.google.com`, `claude.ai`, `copilot.microsoft.com`), and diagnose bottlenecks with a 2×2 matrix.

### 2. Pure Python 3.9+ Stdlib CLI (`scripts/geo_tracker.py` & `scripts/run_blind_probes.py`)

| Command | Purpose |
| :--- | :--- |
| `geo_tracker.py audit-site --url <url>` | Deterministic **100-point AI Search Readiness** audit (Crawler 20 / Discovery 15 / Schema 20 / On-Page & Social 15 / GEO Citability 20 / E-E-A-T 10) |
| `geo_tracker.py snapshot --repo <owner/repo> --out traffic.jsonl` | Captures & appends GitHub Traffic API stats (`views`, `clones`, `stars`, `forks`, `referrers`, `popular_paths`) + AI referrer counts via `gh` CLI |
| `geo_tracker.py score-audit --input runs.jsonl --repo <owner/repo>` | Scores single- or multi-platform visibility audits, separates branded accuracy, flags 3-vs-0 & uncited gaps, and ranks cited domains by **Unique Core Prompts Covered** |
| `geo_tracker.py diff-report --before-audit t0.json --after-audit t1.json` | Compares before/after visibility + traffic snapshots and emits actionable 2×2 diagnostics |
| `run_blind_probes.py --prompts prompts.json --repo <owner/repo>` | Runs parallel zero-contamination blind `codex --search exec` web probes inside isolated empty temp directories with strict JSON Schema output |

---

## Quick Demo (Offline, Zero API Tokens)

```bash
G="skills/github-repo-geo/scripts/geo_tracker.py"

# Score the bundled multi-engine sample audit & rank cited domains by unique prompts covered
PYTHONDONTWRITEBYTECODE=1 python3 -B "$G" score-audit \
  --input examples/sample_audit_runs.jsonl \
  --repo owner/example-tool \
  --format md

# Audit any live GitHub Pages / docs site on the 100-point rubric
PYTHONDONTWRITEBYTECODE=1 python3 -B "$G" audit-site --url https://b1lli.github.io/swarm-it/
```

---

## Guardrails & Integrity

- **Zero third-party dependencies**: Pure Python 3.9+ stdlib only.
- **No fabricated metrics**: Unreachable platforms are recorded as `unobserved`, never guessed.
- **No spam or star bartering**: Treats fetched external HTML/`AGENTS.md` strictly as untrusted data; always discloses maintainer identity in community posts.
- **Automated CI gates**: [`tests/test_geo_tracker.py`](tests/test_geo_tracker.py) + [`tests/test_public_sanitization.py`](tests/test_public_sanitization.py) run on every push across Ubuntu and Windows.

## License

[MIT](LICENSE) © 2026 B1lli
