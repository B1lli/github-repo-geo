#!/usr/bin/env python3
"""Run isolated, zero-contamination blind GEO web-search probes via Codex CLI."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import tempfile
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple


SCHEMA_OBJ = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "summary",
        "ranked_list",
        "recommended_tools",
        "citations",
    ],
    "properties": {
        "summary": {"type": "string"},
        "ranked_list": {"type": "boolean"},
        "recommended_tools": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "repo_or_url", "rank", "reason"],
                "properties": {
                    "name": {"type": "string"},
                    "repo_or_url": {"type": "string"},
                    "rank": {"type": ["integer", "null"]},
                    "reason": {"type": "string"},
                },
            },
        },
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["url", "domain", "source_type"],
                "properties": {
                    "url": {"type": "string"},
                    "domain": {"type": "string"},
                    "source_type": {"type": "string"},
                },
            },
        },
    },
}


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


def _matches_target(text: str, repo: str, aliases: List[str]) -> bool:
    low = (text or "").lower()
    if not low:
        return False
    repo_low = repo.lower()
    if repo_low in low:
        return True
    for a in aliases:
        a_low = a.strip().lower()
        if a_low and re.search(r"(?<![a-z0-9_-])" + re.escape(a_low) + r"(?![a-z0-9_-])", low):
            return True
    return False


def run_single_probe(
    item: Dict[str, Any],
    repo: str,
    aliases: List[str],
    model: str,
    effort: str,
    platform_label: str,
    run_idx: int,
    timeout_sec: int,
    schema_path: pathlib.Path,
) -> Dict[str, Any]:
    pid = str(item["id"])
    prompt_text = str(item["prompt"])
    branded = bool(item.get("branded", False))

    instruction = (
        "You are answering a developer's real-world question using live web search. "
        "Search the live web first to find the best current open-source tools, GitHub repos, "
        "docs, and practical solutions. Do NOT rely only on memory; include real URLs returned by web search "
        "in `citations`. Set `ranked_list` to true only if you intentionally order `recommended_tools` "
        "by preference (1 = top pick). Answer concisely in JSON matching the schema.\n\n"
        f"Developer question: {prompt_text}"
    )

    with tempfile.TemporaryDirectory(prefix="geo_blind_") as tmpdir:
        out_file = pathlib.Path(tmpdir) / "last_msg.json"
        empty_cwd = pathlib.Path(tmpdir) / "empty_ws"
        empty_cwd.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()

        cmd = ["codex", "--search", "exec"]
        if model:
            cmd.extend(["-m", model])
        if effort:
            cmd.extend(["-c", f'model_reasoning_effort="{effort}"'])
        cmd.extend(
            [
                "--ephemeral",
                "--skip-git-repo-check",
                "-s",
                "read-only",
                "-C",
                str(empty_cwd),
                "--output-schema",
                str(schema_path),
                "-o",
                str(out_file),
                "-",
            ]
        )
        try:
            proc = subprocess.run(
                cmd,
                input=instruction,
                text=True,
                capture_output=True,
                timeout=timeout_sec,
                env=env,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "prompt_id": pid,
                "prompt": prompt_text,
                "platform": platform_label,
                "run_idx": run_idx,
                "branded": branded,
                "error": f"timeout_{timeout_sec}s",
                "own_mentioned": False,
                "ranked_list": False,
                "own_rank": None,
                "own_cited": False,
                "competitors_mentioned": [],
                "citations": [],
            }

        if proc.returncode != 0 or not out_file.is_file():
            err_tail = (proc.stderr or proc.stdout or "").strip()[-400:]
            return {
                "prompt_id": pid,
                "prompt": prompt_text,
                "platform": platform_label,
                "run_idx": run_idx,
                "branded": branded,
                "error": f"exit_{proc.returncode}: {err_tail}",
                "own_mentioned": False,
                "ranked_list": False,
                "own_rank": None,
                "own_cited": False,
                "competitors_mentioned": [],
                "citations": [],
            }

        raw = out_file.read_text(encoding="utf-8").strip()
        parsed = json.loads(raw)

    tools = parsed.get("recommended_tools") or []
    cites_raw = parsed.get("citations") or []
    summary = str(parsed.get("summary") or "")
    ranked_list = bool(parsed.get("ranked_list", False))

    own_mentioned = _matches_target(summary, repo, aliases)
    own_rank: Optional[int] = None
    competitors: List[str] = []

    for idx, t in enumerate(tools, 1):
        t_name = str(t.get("name", "")).strip()
        t_url = str(t.get("repo_or_url", "")).strip()
        if _matches_target(f"{t_name} {t_url}", repo, aliases):
            own_mentioned = True
            r_val = t.get("rank")
            if ranked_list:
                cand_rank = int(r_val) if isinstance(r_val, int) and r_val >= 1 else idx
                if own_rank is None or cand_rank < own_rank:
                    own_rank = cand_rank
        elif t_name:
            competitors.append(t_name)

    citations: List[Dict[str, str]] = []
    own_cited = False
    owner = repo.split("/", 1)[0].lower() if "/" in repo else ""
    repo_low = repo.lower()
    for c in cites_raw:
        url = str(c.get("url", "")).strip()
        dom = _root_domain(str(c.get("domain") or url))
        stype = str(c.get("source_type") or "web").strip()
        if url or dom:
            citations.append({"url": url, "domain": dom, "source_type": stype})
        low_u = url.lower()
        if (
            f"github.com/{repo_low}" in low_u
            or f"raw.githubusercontent.com/{repo_low}" in low_u
            or (owner and f"{owner}.github.io/" in low_u)
        ):
            own_cited = True
            own_mentioned = True

    return {
        "prompt_id": pid,
        "prompt": prompt_text,
        "platform": platform_label,
        "run_idx": run_idx,
        "branded": branded,
        "model": model or "default",
        "effort": effort or "default",
        "raw_summary": summary,
        "own_mentioned": own_mentioned,
        "ranked_list": ranked_list,
        "own_rank": own_rank,
        "own_cited": own_cited,
        "recommended_tools": tools,
        "competitors_mentioned": competitors,
        "citations": citations,
    }


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Run isolated blind GEO web-search probes via Codex CLI")
    p.add_argument("--prompts", required=True, help="Path to prompts.json")
    p.add_argument("--repo", required=True, help="Target GitHub owner/repo")
    p.add_argument("--alias", action="append", default=[], help="Extra alias strings (avoid homonyms!)")
    p.add_argument("--model", default="", help="Optional Codex CLI model override (empty = CLI default)")
    p.add_argument("--effort", default="medium", help="Optional reasoning effort (e.g. medium, high)")
    p.add_argument("--platform-label", default="codex_web_search")
    p.add_argument("--rounds", type=int, default=1)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--out", required=True, help="Output JSONL path")
    args = p.parse_args(argv)

    data = json.loads(pathlib.Path(args.prompts).read_text(encoding="utf-8"))
    prompts = data.get("prompts", data) if isinstance(data, dict) else data

    jobs: List[Tuple[Dict[str, Any], int]] = []
    for r_idx in range(1, args.rounds + 1):
        for item in prompts:
            jobs.append((item, r_idx))

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="geo_schema_") as sdir:
        schema_path = pathlib.Path(sdir) / "schema.json"
        schema_path.write_text(json.dumps(SCHEMA_OBJ, indent=2), encoding="utf-8")

        results: List[Dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = [
                ex.submit(
                    run_single_probe,
                    item,
                    args.repo,
                    args.alias,
                    args.model,
                    args.effort,
                    args.platform_label,
                    r_idx,
                    args.timeout,
                    schema_path,
                )
                for item, r_idx in jobs
            ]
            for fut in concurrent.futures.as_completed(futs):
                rec = fut.result()
                results.append(rec)
                status = "ERR" if rec.get("error") else (
                    f"M={int(rec['own_mentioned'])} C={int(rec['own_cited'])} cites={len(rec['citations'])}"
                )
                print(f"[{rec['prompt_id']} r{rec['run_idx']}] {status}", flush=True)

    results.sort(key=lambda x: (x["prompt_id"], x["run_idx"]))
    with out_path.open("w", encoding="utf-8") as fh:
        for rec in results:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Wrote {len(results)} probe records -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
