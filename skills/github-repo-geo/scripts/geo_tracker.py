#!/usr/bin/env python3
"""Pure-stdlib GEO visibility scorer and GitHub Traffic tracker for GitHub repositories."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

AI_REFERRER_DOMAINS = (
    "chatgpt.com",
    "chat.openai.com",
    "perplexity.ai",
    "gemini.google.com",
    "claude.ai",
    "copilot.microsoft.com",
    "phind.com",
    "you.com",
    "kimi.moonshot.cn",
    "deepseek.com",
)


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _root_domain(url_or_domain: str) -> str:
    raw = (url_or_domain or "").strip().lower()
    if not raw:
        return ""
    if "://" in raw:
        host = urllib.parse.urlparse(raw).netloc.lower()
    else:
        host = raw.split("/", 1)[0]
    host = host.split(":", 1)[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _is_ai_referrer(ref: str) -> bool:
    dom = _root_domain(ref)
    return any(dom == d or dom.endswith("." + d) for d in AI_REFERRER_DOMAINS)


def _run_gh_json(args: List[str]) -> Any:
    proc = subprocess.run(
        ["gh"] + args,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return json.loads(proc.stdout)


def cmd_snapshot(args: argparse.Namespace) -> int:
    repo = args.repo.strip()
    meta = _run_gh_json(
        [
            "repo",
            "view",
            repo,
            "--json",
            "name,owner,stargazerCount,forkCount,description,homepageUrl,pushedAt",
        ]
    )
    views = _run_gh_json(["api", f"repos/{repo}/traffic/views"])
    clones = _run_gh_json(["api", f"repos/{repo}/traffic/clones"])
    referrers = _run_gh_json(["api", f"repos/{repo}/traffic/popular/referrers"])
    paths = _run_gh_json(["api", f"repos/{repo}/traffic/popular/paths"])

    ai_refs = [r for r in referrers if _is_ai_referrer(r.get("referrer", ""))]
    ai_views = sum(int(r.get("count", 0)) for r in ai_refs)
    ai_uniques = sum(int(r.get("uniques", 0)) for r in ai_refs)

    snap = {
        "captured_at": _utc_now(),
        "label": args.label or "",
        "repo": repo,
        "stars": int(meta.get("stargazerCount", 0)),
        "forks": int(meta.get("forkCount", 0)),
        "views_14d": int(views.get("count", 0)),
        "views_uniques_14d": int(views.get("uniques", 0)),
        "clones_14d": int(clones.get("count", 0)),
        "clones_uniques_14d": int(clones.get("uniques", 0)),
        "ai_referrer_views_14d": ai_views,
        "ai_referrer_uniques_14d": ai_uniques,
        "ai_referrers": ai_refs,
        "referrers": referrers,
        "popular_paths": paths,
        "daily_views": views.get("views", []),
        "daily_clones": clones.get("clones", []),
    }

    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(snap, ensure_ascii=False) + "\n")

    if args.format == "json":
        print(json.dumps(snap, ensure_ascii=False, indent=2))
    else:
        print(f"# GitHub Traffic Snapshot — `{repo}` ({snap['captured_at']})")
        if snap["label"]:
            print(f"- Label: `{snap['label']}`")
        print(
            f"- Stars: **{snap['stars']}** | Forks: **{snap['forks']}** | "
            f"Views (14d): **{snap['views_14d']}** ({snap['views_uniques_14d']} unique) | "
            f"Clones (14d): **{snap['clones_14d']}** ({snap['clones_uniques_14d']} unique)"
        )
        print(
            f"- AI Referrers (14d): **{ai_views}** views / **{ai_uniques}** unique "
            f"({len(ai_refs)} AI domains detected)"
        )
        if referrers:
            print("\n## Top Referrers")
            print("| Referrer | Views | Uniques | AI Engine? |")
            print("| :--- | ---: | ---: | :---: |")
            for r in referrers:
                ref = r.get("referrer", "")
                mark = "YES" if _is_ai_referrer(ref) else "no"
                print(f"| `{ref}` | {r.get('count', 0)} | {r.get('uniques', 0)} | {mark} |")
    return 0


def _load_records(path: pathlib.Path) -> List[Dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if text.startswith("["):
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("JSON input must be a list of run objects or JSONL")
        return data
    rows = []
    for idx, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def _norm_repo(name: str) -> str:
    return (name or "").strip().lower().rstrip("/")


def _is_official_url(url: str, repo: str, official_hosts: Set[str]) -> bool:
    low = (url or "").strip().lower()
    if not low:
        return False
    repo_low = _norm_repo(repo)
    if f"github.com/{repo_low}" in low or f"raw.githubusercontent.com/{repo_low}" in low:
        return True
    dom = _root_domain(low)
    return dom in official_hosts


def score_records(
    records: List[Dict[str, Any]],
    repo: str,
    official_hosts: Set[str],
    include_branded: bool = False,
) -> Dict[str, Any]:
    filtered = [r for r in records if include_branded or not bool(r.get("branded", False))]
    by_platform: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_prompt: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)

    domain_prompts: Dict[str, Set[str]] = collections.defaultdict(set)
    domain_platforms: Dict[str, Set[str]] = collections.defaultdict(set)
    domain_cites: Dict[str, int] = collections.Counter()
    url_prompts: Dict[str, Set[str]] = collections.defaultdict(set)
    url_cites: Dict[str, int] = collections.Counter()
    competitor_mentions: Dict[str, Set[Tuple[str, str, int]]] = collections.defaultdict(set)

    for rec in filtered:
        plat = str(rec.get("platform", "unknown")).strip().lower()
        pid = str(rec.get("prompt_id", "")).strip()
        run_idx = int(rec.get("run_idx", 1))
        by_platform[plat].append(rec)
        by_prompt[pid].append(rec)

        for comp in set(rec.get("competitors_mentioned", []) or []):
            c_norm = str(comp).strip()
            if c_norm:
                competitor_mentions[c_norm].add((pid, plat, run_idx))

        for cite in rec.get("citations", []) or []:
            url = str(cite.get("url", "")).strip()
            dom = _root_domain(cite.get("domain") or url)
            if dom:
                domain_cites[dom] += 1
                if pid:
                    domain_prompts[dom].add(pid)
                domain_platforms[dom].add(plat)
            if url:
                url_cites[url] += 1
                if pid:
                    url_prompts[url].add(pid)

    def _calc_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(rows)
        if total == 0:
            return {
                "answers": 0,
                "mention_rate": 0.0,
                "top3_rate": 0.0,
                "top1_rate": 0.0,
                "official_citation_rate": 0.0,
                "mentions": 0,
                "top3_hits": 0,
                "top1_hits": 0,
                "official_citations": 0,
            }
        mentions = 0
        top3 = 0
        top1 = 0
        cited = 0
        for r in rows:
            if bool(r.get("own_mentioned", False)):
                mentions += 1
            ordered = bool(r.get("ranked_list", False))
            rank = r.get("own_rank")
            if ordered and isinstance(rank, int) and rank >= 1:
                if rank <= 3:
                    top3 += 1
                if rank == 1:
                    top1 += 1
            cites = r.get("citations", []) or []
            has_off = bool(r.get("own_cited", False)) or any(
                _is_official_url(str(c.get("url", "")), repo, official_hosts) for c in cites
            )
            if has_off:
                cited += 1
        return {
            "answers": total,
            "mentions": mentions,
            "top3_hits": top3,
            "top1_hits": top1,
            "official_citations": cited,
            "mention_rate": round(mentions / total, 4),
            "top3_rate": round(top3 / total, 4),
            "top1_rate": round(top1 / total, 4),
            "official_citation_rate": round(cited / total, 4),
        }

    platform_metrics = {p: _calc_metrics(rows) for p, rows in sorted(by_platform.items())}
    overall = _calc_metrics(filtered)

    # Gap analysis: Competitor >=3 vs Own == 0, plus Mentioned-but-Uncited
    gap_3v0 = []
    gap_mentioned_uncited = []
    for pid, rows in sorted(by_prompt.items()):
        own_m = sum(1 for r in rows if bool(r.get("own_mentioned", False)))
        own_c = sum(
            1
            for r in rows
            if bool(r.get("own_cited", False))
            or any(_is_official_url(str(c.get("url", "")), repo, official_hosts) for c in (r.get("citations") or []))
        )
        comp_counts: Dict[str, int] = collections.Counter()
        for r in rows:
            for c in set(r.get("competitors_mentioned", []) or []):
                comp_counts[str(c).strip()] += 1
        top_comps = [c for c, cnt in comp_counts.most_common() if cnt >= 2]
        prompt_text = str(rows[0].get("prompt", "")) if rows else ""
        if own_m == 0 and any(cnt >= 3 for cnt in comp_counts.values()):
            gap_3v0.append(
                {
                    "prompt_id": pid,
                    "prompt": prompt_text,
                    "own_mentions": own_m,
                    "top_competitors": dict(comp_counts.most_common(5)),
                    "note": "competitor_ge_3_own_0",
                }
            )
        elif own_m == 0 and top_comps:
            gap_3v0.append(
                {
                    "prompt_id": pid,
                    "prompt": prompt_text,
                    "own_mentions": own_m,
                    "top_competitors": dict(comp_counts.most_common(5)),
                    "note": "competitor_ge_2_own_0",
                }
            )
        elif own_m == 0 and len(rows) == 1 and comp_counts:
            gap_3v0.append(
                {
                    "prompt_id": pid,
                    "prompt": prompt_text,
                    "own_mentions": own_m,
                    "top_competitors": dict(comp_counts.most_common(5)),
                    "note": "single_round_competitor_win_own_0",
                }
            )
        if own_m > 0 and own_c == 0:
            gap_mentioned_uncited.append(
                {"prompt_id": pid, "prompt": prompt_text, "own_mentions": own_m, "own_citations": own_c}
            )

    # Rank cited domains by UNIQUE PROMPTS COVERED first (not raw citation count!)
    ranked_domains = []
    for dom, pset in domain_prompts.items():
        ranked_domains.append(
            {
                "domain": dom,
                "unique_prompts_covered": len(pset),
                "cross_platform_count": len(domain_platforms[dom]),
                "citation_count": domain_cites[dom],
                "prompt_ids": sorted(pset),
            }
        )
    ranked_domains.sort(
        key=lambda x: (-x["unique_prompts_covered"], -x["cross_platform_count"], -x["citation_count"], x["domain"])
    )

    ranked_urls = []
    for url, pset in url_prompts.items():
        ranked_urls.append(
            {
                "url": url,
                "domain": _root_domain(url),
                "unique_prompts_covered": len(pset),
                "citation_count": url_cites[url],
                "prompt_ids": sorted(pset),
            }
        )
    ranked_urls.sort(key=lambda x: (-x["unique_prompts_covered"], -x["citation_count"], x["url"]))

    top_competitors = sorted(
        [{"competitor": k, "appearances": len(v)} for k, v in competitor_mentions.items()],
        key=lambda x: (-x["appearances"], x["competitor"]),
    )

    return {
        "scored_at": _utc_now(),
        "repo": repo,
        "include_branded": include_branded,
        "unique_prompts": len(by_prompt),
        "overall": overall,
        "by_platform": platform_metrics,
        "gap_competitor_wins_own_zero": gap_3v0,
        "gap_mentioned_but_uncited": gap_mentioned_uncited,
        "top_competitors": top_competitors[:15],
        "ranked_domains_by_prompt_coverage": ranked_domains[:25],
        "ranked_urls_by_prompt_coverage": ranked_urls[:25],
    }


def cmd_score_audit(args: argparse.Namespace) -> int:
    records: List[Dict[str, Any]] = []
    for inp in args.input:
        records.extend(_load_records(pathlib.Path(inp)))
    official_hosts = {_root_domain(h) for h in (args.official_host or []) if h}
    owner = args.repo.split("/", 1)[0].lower() if "/" in args.repo else ""
    if owner:
        official_hosts.add(f"{owner}.github.io")
    result = score_records(records, args.repo, official_hosts, include_branded=args.include_branded)
    branded_only = [r for r in records if bool(r.get("branded", False))]
    if branded_only and not args.include_branded:
        result["branded_accuracy_separate"] = score_records(
            branded_only, args.repo, official_hosts, include_branded=True
        )["overall"]

    if args.out_json:
        out_p = pathlib.Path(args.out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    ov = result["overall"]
    print(f"# GEO Visibility Audit — `{args.repo}`")
    print(
        f"- Answers: **{ov['answers']}** across **{result['unique_prompts']}** unique prompts "
        f"(branded included: `{result['include_branded']}`)"
    )
    print(
        f"- Overall: Mention **{ov['mention_rate']*100:.1f}%** | "
        f"Top-3 **{ov['top3_rate']*100:.1f}%** | Top-1 **{ov['top1_rate']*100:.1f}%** | "
        f"Official Citation **{ov['official_citation_rate']*100:.1f}%**"
    )
    print("\n## Per-Platform Metrics")
    print("| Platform | Answers | Mention Rate | Top-3 Rate | Top-1 Rate | Official Cite Rate |")
    print("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for plat, m in result["by_platform"].items():
        print(
            f"| `{plat}` | {m['answers']} | {m['mention_rate']*100:.1f}% | "
            f"{m['top3_rate']*100:.1f}% | {m['top1_rate']*100:.1f}% | {m['official_citation_rate']*100:.1f}% |"
        )

    print("\n## Top Cited Domains (Ranked by Unique Core Prompts Covered)")
    print("| Domain | Unique Prompts Covered | Cross-Platform | Total Citations | Prompts |")
    print("| :--- | ---: | ---: | ---: | :--- |")
    for d in result["ranked_domains_by_prompt_coverage"][:12]:
        print(
            f"| `{d['domain']}` | **{d['unique_prompts_covered']}** | "
            f"{d['cross_platform_count']} | {d['citation_count']} | {', '.join(d['prompt_ids'])} |"
        )

    print(f"\n## Priority Gaps")
    print(f"- Competitor-winning / Own-0 prompts: **{len(result['gap_competitor_wins_own_zero'])}**")
    print(f"- Mentioned-but-uncited prompts: **{len(result['gap_mentioned_but_uncited'])}**")
    if "branded_accuracy_separate" in result:
        b = result["branded_accuracy_separate"]
        print(
            f"- Branded Accuracy (separate, `{b['answers']}` answers): Mention **{b['mention_rate']*100:.1f}%** | "
            f"Official Citation **{b['official_citation_rate']*100:.1f}%**"
        )
    return 0


def cmd_diff_report(args: argparse.Namespace) -> int:
    before = json.loads(pathlib.Path(args.before_audit).read_text(encoding="utf-8"))
    after = json.loads(pathlib.Path(args.after_audit).read_text(encoding="utf-8"))
    b_ov = before.get("overall", {})
    a_ov = after.get("overall", {})

    dm = round((a_ov.get("mention_rate", 0.0) - b_ov.get("mention_rate", 0.0)) * 100, 1)
    dt3 = round((a_ov.get("top3_rate", 0.0) - b_ov.get("top3_rate", 0.0)) * 100, 1)
    dt1 = round((a_ov.get("top1_rate", 0.0) - b_ov.get("top1_rate", 0.0)) * 100, 1)
    dc = round((a_ov.get("official_citation_rate", 0.0) - b_ov.get("official_citation_rate", 0.0)) * 100, 1)

    traffic_delta: Optional[Dict[str, int]] = None
    if args.traffic:
        snaps = _load_records(pathlib.Path(args.traffic))
        if len(snaps) >= 2:
            t0, t1 = snaps[0], snaps[-1]
            traffic_delta = {
                "views_delta": int(t1.get("views_14d", 0)) - int(t0.get("views_14d", 0)),
                "uniques_delta": int(t1.get("views_uniques_14d", 0)) - int(t0.get("views_uniques_14d", 0)),
                "clones_delta": int(t1.get("clones_14d", 0)) - int(t0.get("clones_14d", 0)),
                "stars_delta": int(t1.get("stars", 0)) - int(t0.get("stars", 0)),
                "ai_ref_delta": int(t1.get("ai_referrer_views_14d", 0)) - int(t0.get("ai_referrer_views_14d", 0)),
            }

    diagnostics: List[str] = []
    if dm > 0 and dc <= 0:
        diagnostics.append(
            "Mention↑ but Official Citation→: Check missing llms.txt/canonical docs, homonym collision, or 3rd-party mentions lacking repo URL."
        )
    if dc > 0 and traffic_delta and traffic_delta["views_delta"] <= 0:
        diagnostics.append(
            "Official Citation↑ but Views→: Strengthen snippet click value (About description, BLUF hook, immediate copy-paste value)."
        )
    if traffic_delta and traffic_delta["views_delta"] > 0 and traffic_delta["stars_delta"] <= 0 and traffic_delta["clones_delta"] <= 0:
        diagnostics.append(
            "Views↑ but Clones/Stars→: Audit README above-the-fold clarity, 10-second install friction, and verifiable benchmark proof."
        )
    if dm <= 0 and dc <= 0:
        diagnostics.append(
            "Visibility flat: Verify search indexability (Google/Bing/GitHub Pages), crawler rules (robots.txt), and prompt-intent alignment."
        )

    out = {
        "repo": after.get("repo") or before.get("repo"),
        "delta_pp": {"mention": dm, "top3": dt3, "top1": dt1, "official_citation": dc},
        "traffic_delta": traffic_delta,
        "diagnostics": diagnostics,
    }
    if args.format == "json":
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print(f"# GEO Before/After Diff Report — `{out['repo']}`")
    print(f"- Mention Rate: `{b_ov.get('mention_rate',0)*100:.1f}%` -> `{a_ov.get('mention_rate',0)*100:.1f}%` ({dm:+.1f} pp)")
    print(f"- Top-3 Rate: `{b_ov.get('top3_rate',0)*100:.1f}%` -> `{a_ov.get('top3_rate',0)*100:.1f}%` ({dt3:+.1f} pp)")
    print(f"- Top-1 Rate: `{b_ov.get('top1_rate',0)*100:.1f}%` -> `{a_ov.get('top1_rate',0)*100:.1f}%` ({dt1:+.1f} pp)")
    print(
        f"- Official Citation Rate: `{b_ov.get('official_citation_rate',0)*100:.1f}%` -> "
        f"`{a_ov.get('official_citation_rate',0)*100:.1f}%` ({dc:+.1f} pp)"
    )
    if traffic_delta:
        print(
            f"- Traffic Delta: Views `{traffic_delta['views_delta']:+d}` | "
            f"Uniques `{traffic_delta['uniques_delta']:+d}` | Clones `{traffic_delta['clones_delta']:+d}` | "
            f"Stars `{traffic_delta['stars_delta']:+d}` | AI Referrer Views `{traffic_delta['ai_ref_delta']:+d}`"
        )
    print("\n## Diagnostics (2x2 Matrix)")
    for d in diagnostics:
        print(f"- {d}")
    return 0


def _http_get(url: str, timeout: int = 10) -> Tuple[int, Dict[str, str], str]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "github-repo-geo-audit/1.1 (+https://github.com)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read(512_000).decode("utf-8", errors="replace")
            return int(resp.status), hdrs, body
    except urllib.error.HTTPError as exc:
        hdrs = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return int(exc.code), hdrs, ""
    except Exception:
        return 0, {}, ""


def audit_site_data(
    base_url: str,
    html_status: int,
    html_headers: Dict[str, str],
    html_body: str,
    robots_status: int,
    robots_body: str,
    sitemap_status: int,
    sitemap_body: str,
    llms_status: int,
    llms_body: str,
    llms_full_status: int,
    llms_full_body: str,
) -> Dict[str, Any]:
    """Deterministic 100-point AI Search Readiness scorer (Crawler 20, Discovery 15, Schema 20, OnPage 15, GEO 20, EEAT 10)."""
    findings: List[str] = []

    # 1. Crawler Access (20 pts)
    crawler = 0
    if html_status == 200:
        crawler += 5
    else:
        findings.append(f"Homepage HTTP status is {html_status} (expected 200)")
    x_robots = (html_headers.get("x-robots-tag") or "").lower()
    meta_noindex = bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', html_body, re.I))
    if "noindex" not in x_robots and not meta_noindex:
        crawler += 5
    else:
        findings.append("Page sets noindex via header or meta robots tag")
    if robots_status == 200 and robots_body.strip():
        crawler += 3
        r_low = robots_body.lower()
        required_bots = [
            ("googlebot", 1),
            ("bingbot", 1),
            ("oai-searchbot", 2),
            ("chatgpt-user", 1),
            ("perplexitybot", 1),
            ("claudebot", 1),
        ]
        for bot, pts in required_bots:
            if bot in r_low and f"user-agent: {bot}\ndisallow: /" not in r_low.replace("\r\n", "\n"):
                crawler += pts
            else:
                findings.append(f"robots.txt missing explicit Allow rule for {bot}")
    else:
        findings.append("robots.txt missing or non-200")

    # 2. Discovery Files (15 pts)
    discovery = 0
    if sitemap_status == 200 and "<urlset" in sitemap_body:
        url_cnt = len(re.findall(r"<loc>", sitemap_body))
        discovery += 5 if url_cnt >= 2 else 3
        if url_cnt < 2:
            findings.append("sitemap.xml lists fewer than 2 URLs; add subfolder decision pages")
    else:
        findings.append("sitemap.xml missing or invalid")
    if llms_status == 200 and len(llms_body.strip()) >= 200:
        discovery += 5
    else:
        findings.append("llms.txt missing or too short")
    if llms_full_status == 200 and len(llms_full_body.strip()) >= 800:
        discovery += 5
    else:
        findings.append("llms-full.txt missing or too short (add complete LLM-ingestible bundle)")

    # 3. Structured Data / Schema (20 pts)
    schema = 0
    ld_blocks = re.findall(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_body, re.S | re.I)
    ld_types: Set[str] = set()
    ld_text = ""
    valid_ld = 0
    for blk in ld_blocks:
        try:
            obj = json.loads(blk)
            valid_ld += 1
            ld_text += " " + json.dumps(obj)
            nodes = obj.get("@graph", [obj]) if isinstance(obj, dict) else (obj if isinstance(obj, list) else [])
            for n in nodes:
                if isinstance(n, dict):
                    t = n.get("@type")
                    if isinstance(t, list):
                        ld_types.update(str(x) for x in t)
                    elif t:
                        ld_types.add(str(t))
        except Exception:
            findings.append("Invalid JSON-LD block detected")
    if valid_ld > 0:
        schema += 5
    else:
        findings.append("No valid JSON-LD structured data found")
    if "SoftwareApplication" in ld_types or "SoftwareSourceCode" in ld_types:
        schema += 5
    else:
        findings.append("JSON-LD missing SoftwareApplication / SoftwareSourceCode")
    if "FAQPage" in ld_types:
        schema += 4
    else:
        findings.append("JSON-LD missing FAQPage schema")
    if '"author"' in ld_text:
        schema += 3
    else:
        findings.append("JSON-LD missing author (Person/Organization) attribution")
    if '"dateModified"' in ld_text or '"datePublished"' in ld_text:
        schema += 3
    else:
        findings.append("JSON-LD missing dateModified / datePublished freshness signal")

    # 4. On-Page & Social Metadata (15 pts)
    onpage = 0
    if re.search(r"<title>[^<]{10,}</title>", html_body, re.I):
        onpage += 3
    else:
        findings.append("Missing or too-short <title>")
    if re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'][^"\']{40,}["\']', html_body, re.I):
        onpage += 3
    else:
        findings.append("Missing or short meta description")
    if re.search(r'<link[^>]+rel=["\']canonical["\']', html_body, re.I):
        onpage += 3
    else:
        findings.append("Missing canonical link tag")
    if re.search(r'property=["\']og:image["\']', html_body, re.I):
        onpage += 3
    else:
        findings.append("Missing og:image social preview tag")
    if re.search(r'name=["\']twitter:card["\']', html_body, re.I):
        onpage += 3
    else:
        findings.append("Missing twitter:card meta tag")

    # 5. Passage Citability & GEO Density (20 pts)
    geo = 0
    low_html = html_body.lower()
    if "bluf" in low_html or "short answer" in low_html or "bottom line" in low_html:
        geo += 5
    else:
        findings.append("Missing explicit BLUF / direct answer block near top")
    if "<table" in low_html:
        geo += 5
    else:
        findings.append("No HTML comparison or benchmark <table> found")
    if re.search(r"\b\d+(\.\d+)?(x|%|ms|gb|kb)\b", low_html):
        geo += 5
    else:
        findings.append("Low concrete numeric proof density")
    if "github.com/" in low_html and len(re.findall(r"<h2\b", low_html)) >= 3:
        geo += 5
    else:
        findings.append("Missing >=3 structured H2 follow-up sections or GitHub repository link")

    # 6. E-E-A-T & Verification Transparency (10 pts)
    eeat = 0
    if "mit" in low_html or "apache" in low_html or "license" in low_html:
        eeat += 2
    if "unittest" in low_html or "eval" in low_html or "verify" in low_html or "reproduc" in low_html:
        eeat += 3
    else:
        findings.append("Missing reproducible verification/test commands")
    if "limit" in low_html or "not a fit" in low_html or "unverified" in low_html or "when not" in low_html:
        eeat += 3
    else:
        findings.append("Missing explicit limitations / 'Not a Fit' transparency block")
    if re.search(r"202[5-9]-\d{2}-\d{2}", html_body):
        eeat += 2
    else:
        findings.append("Missing explicit ISO review/update date")

    total = crawler + discovery + schema + onpage + geo + eeat
    return {
        "audited_at": _utc_now(),
        "url": base_url,
        "score_100": total,
        "breakdown": {
            "crawler_access_20": crawler,
            "discovery_files_15": discovery,
            "structured_data_20": schema,
            "onpage_social_15": onpage,
            "geo_citability_20": geo,
            "eeat_transparency_10": eeat,
        },
        "findings": findings,
    }


def cmd_audit_site(args: argparse.Namespace) -> int:
    base = args.url.rstrip("/") + "/"
    s_html, h_html, b_html = _http_get(base)
    s_rob, _, b_rob = _http_get(base + "robots.txt")
    s_map, _, b_map = _http_get(base + "sitemap.xml")
    s_llm, _, b_llm = _http_get(base + "llms.txt")
    s_full, _, b_full = _http_get(base + "llms-full.txt")

    res = audit_site_data(base, s_html, h_html, b_html, s_rob, b_rob, s_map, b_map, s_llm, b_llm, s_full, b_full)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    b = res["breakdown"]
    print(f"# 100-Point AI Search Readiness Audit — {base}")
    print(f"- **Total Score: `{res['score_100']} / 100`**")
    print(
        f"- Crawler Access: `{b['crawler_access_20']}/20` | Discovery Files: `{b['discovery_files_15']}/15` | "
        f"Schema: `{b['structured_data_20']}/20` | On-Page/Social: `{b['onpage_social_15']}/15` | "
        f"GEO Citability: `{b['geo_citability_20']}/20` | E-E-A-T: `{b['eeat_transparency_10']}/10`"
    )
    if res["findings"]:
        print("\n## Actionable Findings")
        for f in res["findings"]:
            print(f"- {f}")
    else:
        print("\n- Zero gaps detected!")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="geo_tracker.py", description="GitHub Repo GEO scorer & traffic tracker")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_aud = sub.add_parser("audit-site", help="Run 100-point AI Search Readiness audit on a live GitHub Pages / docs URL")
    s_aud.add_argument("--url", required=True, help="Base URL (e.g. https://owner.github.io/repo/)")
    s_aud.add_argument("--format", choices=("md", "json"), default="md")
    s_aud.set_defaults(func=cmd_audit_site)

    s_snap = sub.add_parser("snapshot", help="Capture GitHub Traffic API snapshot via gh CLI")
    s_snap.add_argument("--repo", required=True, help="GitHub owner/repo")
    s_snap.add_argument("--out", help="Append snapshot JSONL to file")
    s_snap.add_argument("--label", default="", help="Optional milestone label (e.g. T0_baseline)")
    s_snap.add_argument("--format", choices=("md", "json"), default="md")
    s_snap.set_defaults(func=cmd_snapshot)

    s_score = sub.add_parser("score-audit", help="Score visibility audit JSONL and rank domains by prompt coverage")
    s_score.add_argument("--input", action="append", required=True, help="JSON/JSONL file(s) of AI visibility runs (repeatable)")
    s_score.add_argument("--repo", required=True, help="GitHub owner/repo")
    s_score.add_argument("--official-host", action="append", default=[], help="Extra official host(s) to count as official citations")
    s_score.add_argument("--include-branded", action="store_true", help="Include branded prompts in metrics")
    s_score.add_argument("--out-json", help="Save scored summary JSON")
    s_score.add_argument("--format", choices=("md", "json"), default="md")
    s_score.set_defaults(func=cmd_score_audit)

    s_diff = sub.add_parser("diff-report", help="Compare before/after visibility & traffic with 2x2 diagnostics")
    s_diff.add_argument("--before-audit", required=True)
    s_diff.add_argument("--after-audit", required=True)
    s_diff.add_argument("--traffic", help="Optional traffic JSONL snapshots")
    s_diff.add_argument("--format", choices=("md", "json"), default="md")
    s_diff.set_defaults(func=cmd_diff_report)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
