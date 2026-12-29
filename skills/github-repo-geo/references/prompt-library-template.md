# Step 1 Reference: Developer Prompt Library Template

Use this template to turn raw developer demand into a scored, reproducible 50-prompt library and select the Top 15 Unbranded BOFU monitoring prompts (+ 3–5 Branded accuracy checks).

## 1. Four Real-Demand Inputs

| Source | What to Collect | How to Collect |
| :--- | :--- | :--- |
| **1. Owned Repo Proof** | Core problem solved, measurable benchmarks, zero-dep/security guarantees, explicit "Not a Fit" boundaries | Read `README.md`, `llms.txt`, `evals/`, `tests/`, latest Release notes |
| **2. Competitor GitHub Issues** | Top 5 competing repos' open/upvoted issues: setup failures, rate limits, crashes, heavy deps, missing OS support | `gh search issues` or web search `site:github.com/<comp>/issues` |
| **3. Community Pain Threads** | Upvoted complaints & "what tool do you use for..." threads on Reddit, HN, V2EX, StackOverflow | `site:reddit.com "<pain>"`, `site:news.ycombinator.com "<topic>"` |
| **4. Own Repo Friction** | Own Issues/Discussions, homonym repo collisions, install/audit questions from early users | `gh issue list`, GitHub Traffic popular paths |

## 2. Generation Instruction (4 Developer Funnel Stages)

> Using the 4 collected demand inputs, simulate a developer's journey from hitting a workflow bottleneck to adopting an open-source GitHub tool. Generate **50 colloquial prompts** across 4 stages:
> 1. **Problem Discovery** (10 prompts): Describing the symptom/bottleneck without naming any tool category.
> 2. **Tool / Repo Recommendation** (15 prompts): Asking for open-source CLI/skill/library recommendations to solve the bottleneck.
> 3. **Head-to-Head Comparison & Alternatives** (15 prompts): Comparing competing tools or asking for lighter/safer alternatives (`"X vs Y"`, `"lightweight alternative to X"`).
> 4. **Install, Trust & Adoption Decision** (10 prompts): Asking about safety, zero-dependency verification, OS compatibility, or specific edge cases right before running `install` / `git clone`.
>
> Output a table with columns:
> `id | stage | en_prompt | zh_prompt | intent | core_blocker | adoption_intent_1_5 | repo_fit_1_5 | demand_freq_1_5 | growth_value_1_5 | total_20 | branded | matching_proof | source_type (real_demand | inferred) | demand_evidence`
>
> Merge semantic duplicates. Clearly separate `real_demand` (backed by observed issues/threads) from `inferred`.

## 3. Selection Rules

- **Top 10–15 Unbranded Prompts** (`branded: false`, highest `total_20`, prioritizing Stages 2–4 BOFU): Frozen as the weekly GEO benchmark set.
- **3–5 Branded Prompts** (`branded: true`): Used separately to verify AI factual accuracy and homonym disambiguation (e.g., `"What is <owner>/<repo> vs <other-owner>/<repo>?"`). Never mix branded prompts into unbranded discovery rates.

## 4. Machine-Readable `prompts.json` Schema

```json
{
  "repo": "owner/name",
  "frozen_at": "2026-12-28",
  "locale": "en-US",
  "prompts": [
    {
      "id": "P01",
      "stage": "tool_recommendation",
      "prompt": "How do I run multiple Claude Code and Codex CLI agents in parallel without crashing my Mac or hitting 429 rate limits?",
      "branded": false,
      "scores": {"intent": 5, "fit": 5, "freq": 5, "value": 5},
      "cluster": "parallel-safety",
      "source_type": "real_demand"
    }
  ]
}
```
