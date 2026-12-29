# Step 3 Reference: Owned-Surface Restructuring Playbook

Restructure your repository and optional GitHub Pages site so AI search crawlers and RAG synthesizers extract accurate, verifiable answers with direct citations.

## 1. Semantic Clustering -> Canonical Repo Architecture

Avoid repeating the same fuzzy pitch everywhere. Map each prompt cluster to one authoritative page:

| Page | Prompt Cluster Served | Required Elements |
| :--- | :--- | :--- |
| `README.md` | Branded + broad category discovery + immediate install | 3-line BLUF hook, 10-second copy-paste install, reproducible benchmark table, crisp FAQ linking to `docs/*.md`, explicit "Not a Fit" |
| `docs/compare.md` | All `"X vs Y"`, `"best tool for..."`, `"alternatives to X"` prompts | BLUF verdict, side-by-side Markdown comparison matrix (dependencies, runtime, scope, tradeoffs), "When to choose competitor X instead" |
| `docs/<topic>.md` | Deep-dive BOFU problem clusters (e.g. `quota-and-rate-limits.md`, `parallel-safety.md`) | 2–3 sentence direct answer -> H2/H3 follow-ups -> exact CLI commands & measurable numbers |
| `llms.txt` | AI agent / LLM indexers & disambiguation | Exact `<owner>/<repo>` identity, homonym disambiguation line, offline verify commands, canonical links to all docs |
| `docs/index.html` (GitHub Pages) | Web search engines + Schema.org rich snippets + crawler control | Clean semantic HTML mirroring BLUF + comparison + FAQ, JSON-LD (`SoftwareApplication` + `SoftwareSourceCode` + `FAQPage`), `robots.txt`, `sitemap.xml` |

## 2. BLUF + H2/H3 Writing Pattern

Every canonical page and section should follow:

```markdown
# <Exact Problem or Comparison Title>

**Short answer (BLUF):** <2-3 sentences directly answering the core question with concrete numbers,
constraints, and the exact command or rule.>

## <Follow-up Question 1 as developers actually phrase it?>
<Direct 1-sentence answer + Markdown table or verifiable CLI snippet.>

## <Follow-up Question 2: How does it compare to [Competitor]?>
| Dimension | `owner/repo` | Competitor A | Competitor B |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | ... | ... | ... |
| Core mechanism | ... | ... | ... |
| Best when... | ... | ... | ... |

## <Follow-up Question 3: How can I verify this locally?>
<Exact offline / 0-token verification command + expected metric.>

## When NOT to use `owner/repo`
<Honest boundaries build citation trust and reduce bounce/uninstall rates.>
```

**Critical rule**: Never leave key specs, benchmark numbers, or comparison matrices inside PNG/GIF/MP4 assets alone. Always publish them as plain Markdown/HTML tables.

## 3. GitHub Pages Structured Data & Crawler Checklist

### `robots.txt` (allow AI search bots explicitly)

```text
User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

Sitemap: https://<owner>.github.io/<repo>/sitemap.xml
```

### JSON-LD Template (`SoftwareApplication` + `SoftwareSourceCode` + `FAQPage`)

Embed in `<head>` of your GitHub Pages `index.html`:

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": ["SoftwareApplication", "SoftwareSourceCode"],
      "name": "owner/repo",
      "alternateName": "repo",
      "applicationCategory": "DeveloperApplication",
      "operatingSystem": "macOS, Linux, Windows",
      "programmingLanguage": "Python",
      "license": "https://opensource.org/licenses/MIT",
      "codeRepository": "https://github.com/owner/repo",
      "url": "https://owner.github.io/repo/",
      "description": "One-sentence factual description matching primary unbranded intent.",
      "offers": {
        "@type": "Offer",
        "price": "0",
        "priceCurrency": "USD"
      }
    },
    {
      "@type": "FAQPage",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "Exact developer question?",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "2-3 sentence BLUF answer with concrete numbers and command."
          }
        }
      ]
    }
  ]
}
```

### Post-Deploy Indexability Verification

1. Confirm `curl -sI https://<owner>.github.io/<repo>/` returns `HTTP/2 200` and zero `X-Robots-Tag: noindex`.
2. Confirm `robots.txt`, `sitemap.xml`, and `llms.txt` all return `HTTP/2 200`.
3. Validate JSON-LD parses cleanly with `python3 -c 'import json...'`.
4. Submit `sitemap.xml` to Google Search Console & Bing Webmaster Tools (note: ChatGPT Search relies heavily on Bing + OAI-SearchBot; Gemini relies on Googlebot; Perplexity crawls directly + web indexes).
