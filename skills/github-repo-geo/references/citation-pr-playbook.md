# Step 4 Reference: Citation-Driven External PR & Distribution

Do NOT spray links randomly. Follow the exact URLs and domains that AI search engines already cite for your Top 15 unbranded prompts.

## 1. Domain & Page Prioritization Formula

From `geo_tracker.py score-audit`, rank every cited domain and exact URL by:

1. **`unique_prompts_covered`** (primary sort key — covering 8 decision prompts beats 20 citations on 1 prompt)
2. **`cross_platform_count`** (cited by >= 2 of ChatGPT / Gemini / Perplexity / Google)
3. **`citation_count`** (tie-breaker)
4. **`actionability`** (can you submit a PR, register a listing, or answer an active thread cleanly?)

## 2. Channel-to-Format Matching

| Channel Type | High-Signal Examples | Required Format & Etiquette |
| :--- | :--- | :--- |
| **GitHub `awesome-*` Lists** | `awesome-claude-code`, `awesome-agent-skills`, `awesome-codex`, `awesome-ai-agents` | Read `CONTRIBUTING.md` first; check alphabetical order, category fit, star/license rules; write a factual 1-line differentiator with zero hype |
| **Agent / Skill / MCP Registries** | `skills.sh`, ClawHub, Codex plugin catalog, Claude plugin marketplaces | Keep `SKILL.md` frontmatter crisp, include category keywords + disambiguation + verified install command |
| **Developer Q&A & Communities** | Reddit (`r/ClaudeAI`, `r/codex`, `r/LocalLLaMA`), Hacker News (`Show HN`), V2EX, GitHub Discussions, StackOverflow | **Disclose maintainer identity** ("I built X to solve this"). Give the concrete technical fix/command first; link `docs/compare.md` or `README.md` only where directly relevant |
| **Vertical Benchmarks / Comparison Blogs** | Dev.to, Hashnode, Medium, technical newsletters, maintainer blogs | Publish reproducible A/B benchmarks or architectural trade-off posts ("How we avoided 60m prompt cache cliffs & 429 cliffs across parallel CLIs"); mirror raw scripts in repo |
| **Existing Roundup Articles** | "Best multi-agent CLI tools 2026", "Alternatives to X" found in Step 2 citations | Check last updated date & author; send concise factual email/PR/issue with verifiable specs, license, and reproducible benchmark command |

## 3. Discovery Search Dorks

Use these queries to locate live high-authority targets:

```text
site:github.com "awesome-" "<category keyword>"
site:github.com "alternatives" "<competitor repo>"
site:reddit.com "<competitor>" ("rate limit" OR "429" OR "quota" OR "worktree" OR "alternative")
site:news.ycombinator.com "<topic>" ("Show HN" OR "Ask HN")
site:dev.to "<category>" ("comparison" OR "benchmark" OR "parallel")
```

## 4. Non-Spam Quality Gate (Before Any PR or Post)

- [ ] Does this target page/domain appear in Step 2 AI citations OR directly rank top-10 for a Top 15 prompt?
- [ ] Is the repo/thread active (updated within the last 6 months, open to PRs/comments)?
- [ ] Are all claims 100% verifiable from repo code/tests (zero inflated numbers)?
- [ ] Is maintainer affiliation transparently disclosed (for community posts)?
- [ ] Does every PR/post link to the exact canonical URL (`https://github.com/<owner>/<repo>` or the matching `docs/<topic>.md` / GitHub Pages URL)?
