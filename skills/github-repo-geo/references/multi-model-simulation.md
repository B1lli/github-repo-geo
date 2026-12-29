# Multi-Model Strong-Model Simulation & Blind GEO Probing

Use multiple flagship models to maximize simulation realism, avoid single-engine bias, and utilize fast-resetting quotas efficiently.

## 1. Quota-Smart Engine Routing

| Role in GEO Loop | Suggested Engine | Why | Isolation Requirement |
| :--- | :--- | :--- | :--- |
| **Step 1: Real Developer Question & Objection Simulation** | **ChatGPT Desktop / Codex CLI** (or any flagship model with web search) | Fast-resetting quota; strong adversarial product reasoning + live web search | **Repo-aware OK** (can inspect `README.md`, `docs/`, `llms.txt` to simulate sharp developer skepticism & edge-case prompts) |
| **Step 2A: Blind Unbranded Cold-Discovery (OpenAI / ChatGPT Search)** | **`codex --search exec`** (via `scripts/run_blind_probes.py`) or a clean ChatGPT Desktop thread in an empty folder | Tests live OpenAI web search recommendations directly | **STRICTLY BLIND**: empty `mktemp -d`, `--ephemeral`, zero repo name in prompt |
| **Step 2B: Blind Unbranded Cold-Discovery (Google / Gemini)** | **Gemini Search Grounding** | Tests live Google web grounding & citation domains | **STRICTLY BLIND**: unbranded query only |
| **Step 2C: Cross-Engine Triangulation (Perplexity / Claude)** | **Perplexity / Claude Web Search** | Captures cross-platform citation overlap (`cross_platform_count >= 2` is the strongest PR target signal) | **STRICTLY BLIND**: empty context, fresh chat |
| **Step 2.3 & Step 3: Adversarial Competitor Gap Audit** | **Flagship model (`high` reasoning + live web search)** | Cold-read critique of your `docs/compare.md` and GitHub Pages vs live cited competitor & official vendor docs | Repo-aware (read-only) + live web search |

---

## 2. Two Concrete Execution Modes

### Mode A: Automated Parallel Blind Probes (`scripts/run_blind_probes.py`)

Runs N unbranded prompts in parallel via `codex --search exec --ephemeral --skip-git-repo-check -C <empty_tmpdir> -s read-only`, enforcing a strict JSON output schema (`summary`, `ranked_list`, `recommended_tools`, `citations`) and writing JSONL directly consumable by `geo_tracker.py score-audit`:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/github-repo-geo/scripts/run_blind_probes.py \
  --prompts examples/sample_prompts.json \
  --repo owner/name \
  --workers 3 \
  --out openai_blind_runs.jsonl
```

Pass `--model <model-id>` only if you want to pin a specific model; omit it to use your Codex CLI default.

### Mode B: Adversarial Repo-Aware GEO Critique (Read-Only)

Run a strong model inside your repo with `--search` enabled and `-s read-only` to simulate 10+ failure-driven unbranded queries and stress-test your claims against live vendor documentation:

```bash
codex --search exec --ephemeral -s read-only -C /path/to/your-repo -o geo_critique.md - <<'EOF'
Read ONLY README.md, llms.txt, and docs/ (do NOT modify any files), and use live web search to check competing repos and vendor docs.
1. List 10 realistic, failure-driven UNBRANDED developer prompts our docs do not yet directly answer.
2. Give a brutal top-5 GEO critique: identify challengeable technical claims, missing direct-substitute competitors, and the 3 smallest edits that most raise AI citation probability.
EOF
```

---

## 3. Anti-Contamination Checklist (Must Pass Before Scoring)

- [ ] Working directory of every blind probe contains **0 files** mentioning the target repo.
- [ ] `--ephemeral` (or a brand-new chat in an empty sandbox folder) is used for every single prompt.
- [ ] Unbranded prompt text contains **zero** mention of the repo name, owner name, or distinctive internal subcommand names.
- [ ] Every logged citation URL came directly from live web search results (never from memory/hallucination).
