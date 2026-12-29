"""Unit tests for github-repo-geo CLI scripts."""

from __future__ import annotations

import ast
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "skills" / "github-repo-geo" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import geo_tracker as gt  # noqa: E402
import run_blind_probes as rbp  # noqa: E402

_PY39_STDLIB = frozenset(
    {
        "__future__", "argparse", "collections", "concurrent", "datetime",
        "json", "os", "pathlib", "re", "subprocess", "sys", "tempfile",
        "typing", "urllib",
    }
)
STDLIB_NAMES = getattr(sys, "stdlib_module_names", _PY39_STDLIB)


class TestGeoTracker(unittest.TestCase):
    def test_pure_stdlib_imports(self) -> None:
        violations = []
        for path in sorted(SCRIPTS_DIR.rglob("*.py")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".", 1)[0]
                        if top not in STDLIB_NAMES:
                            violations.append(f"{rel}:{node.lineno} import {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.level > 0:
                        continue
                    mod = (node.module or "").split(".", 1)[0]
                    if mod and mod not in STDLIB_NAMES:
                        violations.append(f"{rel}:{node.lineno} from {node.module}")
        self.assertEqual(violations, [])

    def test_unordered_list_does_not_count_as_rank_hit(self) -> None:
        rows = [
            {
                "prompt_id": "P01",
                "prompt": "best tool",
                "platform": "chatgpt",
                "run_idx": 1,
                "branded": False,
                "own_mentioned": True,
                "ranked_list": False,
                "own_rank": 1,
                "citations": [{"url": "https://github.com/owner/tool"}],
                "competitors_mentioned": ["comp-a"],
            },
            {
                "prompt_id": "P02",
                "prompt": "parallel agents",
                "platform": "chatgpt",
                "run_idx": 1,
                "branded": False,
                "own_mentioned": True,
                "ranked_list": True,
                "own_rank": 2,
                "citations": [],
                "competitors_mentioned": ["comp-b"],
            },
        ]
        res = gt.score_records(rows, "owner/tool", {"owner.github.io"})
        ov = res["overall"]
        self.assertEqual(ov["mentions"], 2)
        self.assertEqual(ov["top3_hits"], 1)
        self.assertEqual(ov["top1_hits"], 0)
        self.assertEqual(ov["official_citations"], 1)
        self.assertEqual(len(res["gap_mentioned_but_uncited"]), 1)

    def test_domain_ranked_by_unique_prompts_not_raw_citations(self) -> None:
        rows = []
        for i in range(1, 5):
            rows.append(
                {
                    "prompt_id": f"P0{i}",
                    "prompt": f"q{i}",
                    "platform": "perplexity",
                    "run_idx": 1,
                    "branded": False,
                    "own_mentioned": False,
                    "ranked_list": True,
                    "own_rank": None,
                    "citations": [{"url": f"https://vertical-review.dev/p{i}"}],
                    "competitors_mentioned": ["compA"],
                }
            )
        rows.append(
            {
                "prompt_id": "P01",
                "prompt": "q1",
                "platform": "gemini",
                "run_idx": 2,
                "branded": False,
                "own_mentioned": False,
                "ranked_list": True,
                "own_rank": None,
                "citations": [{"url": f"https://generic-news.com/a{k}"} for k in range(10)],
                "competitors_mentioned": ["compA", "compB"],
            }
        )
        res = gt.score_records(rows, "owner/tool", set())
        top_doms = res["ranked_domains_by_prompt_coverage"]
        self.assertEqual(top_doms[0]["domain"], "vertical-review.dev")
        self.assertEqual(top_doms[0]["unique_prompts_covered"], 4)
        self.assertEqual(top_doms[1]["domain"], "generic-news.com")
        self.assertEqual(top_doms[1]["unique_prompts_covered"], 1)
        self.assertEqual(top_doms[1]["citation_count"], 10)

    def test_branded_excluded_by_default(self) -> None:
        rows = [
            {
                "prompt_id": "B01",
                "prompt": "what is owner/tool",
                "platform": "chatgpt",
                "run_idx": 1,
                "branded": True,
                "own_mentioned": True,
                "ranked_list": True,
                "own_rank": 1,
                "citations": [{"url": "https://github.com/owner/tool"}],
            }
        ]
        res = gt.score_records(rows, "owner/tool", set(), include_branded=False)
        self.assertEqual(res["overall"]["answers"], 0)
        res_inc = gt.score_records(rows, "owner/tool", set(), include_branded=True)
        self.assertEqual(res_inc["overall"]["answers"], 1)

    def test_ai_referrer_detection(self) -> None:
        self.assertTrue(gt._is_ai_referrer("chatgpt.com"))
        self.assertTrue(gt._is_ai_referrer("https://perplexity.ai/search"))
        self.assertTrue(gt._is_ai_referrer("gemini.google.com"))
        self.assertFalse(gt._is_ai_referrer("reddit.com"))
        self.assertFalse(gt._is_ai_referrer("github.com"))

    def test_audit_site_scores_perfect(self) -> None:
        html = (
            '<html><head><title>owner/tool Documentation</title>'
            '<meta name="description" content="Zero dependency Python stdlib CLI for reproducible workflows.">'
            '<link rel="canonical" href="https://owner.github.io/tool/">'
            '<meta property="og:image" content="https://example.com/preview.png">'
            '<meta name="twitter:card" content="summary_large_image">'
            '<script type="application/ld+json">{"@context":"https://schema.org","@graph":['
            '{"@type":["SoftwareApplication","SoftwareSourceCode"],"author":{"@type":"Person","name":"Owner"},"dateModified":"2026-12-28"},'
            '{"@type":"FAQPage","mainEntity":[]}]}</script></head>'
            '<body><div>BLUF 2.16x speedup 18 GB floor MIT license unittest Verification limits Reviewed 2026-12-28 '
            'https://github.com/owner/tool <table><tr><td>x</td></tr></table><h2>A</h2><h2>B</h2><h2>C</h2></div></body></html>'
        )
        robots = (
            "User-agent: Googlebot\nAllow: /\nUser-agent: Bingbot\nAllow: /\n"
            "User-agent: OAI-SearchBot\nAllow: /\nUser-agent: ChatGPT-User\nAllow: /\n"
            "User-agent: PerplexityBot\nAllow: /\nUser-agent: ClaudeBot\nAllow: /\n"
        )
        sitemap = "<urlset><url><loc>https://a/</loc></url><url><loc>https://a/compare/</loc></url></urlset>"
        res = gt.audit_site_data(
            "https://owner.github.io/tool/",
            200, {}, html,
            200, robots,
            200, sitemap,
            200, "x" * 250,
            200, "y" * 900,
        )
        self.assertEqual(res["score_100"], 100)
        self.assertEqual(res["findings"], [])

    def test_probe_target_matcher_word_boundary(self) -> None:
        self.assertTrue(rbp._matches_target("Check out owner/example-tool", "owner/example-tool", []))
        self.assertTrue(rbp._matches_target("Try example-tool today", "owner/example-tool", ["example-tool"]))
        self.assertFalse(rbp._matches_target("Try superexample-toolx", "owner/example-tool", ["example-tool"]))


if __name__ == "__main__":
    unittest.main()
