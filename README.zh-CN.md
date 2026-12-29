# github-repo-geo

> [English](README.md) · [简体中文](README.zh-CN.md) · [llms.txt](llms.txt)

[![CI](https://github.com/B1lli/github-repo-geo/actions/workflows/ci.yml/badge.svg)](https://github.com/B1lli/github-repo-geo/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-zero%20stdlib%20only-brightgreen.svg)]()

**专为 GitHub 开源仓库打造的 GEO（生成式引擎优化）Agent Skill 与纯 Python 标准库工具集。**

将海外电商/独立站 GEO 实战方法论完整迁移到开源项目推广，并吸收多个头部开源 GEO/SEO/营销 Skill 的核心机制，让你的 GitHub 仓库在 **ChatGPT Search、Gemini、Perplexity、Claude** 的无品牌词开发者决策问答中被准确推荐和直引。

---

## 10 秒安装

**方式 A：一条命令安装 Agent Skill**

```bash
npx skills add B1lli/github-repo-geo --list
npx skills add B1lli/github-repo-geo
```

**方式 B：离线克隆并验证（纯 Python 3.9+ 标准库，零依赖）**

```bash
git clone --depth 1 https://github.com/B1lli/github-repo-geo.git && cd github-repo-geo
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

将 `skills/github-repo-geo` 复制到你的 Agent 技能目录（`~/.claude/skills/`、`~/.codex/skills/`、`~/.gemini/skills/` 或 `~/.gemini/config/skills/`）即可使用。

---

## 核心能力（5 步闭环 + 纯标准库 CLI）

1. **真实开发者需求 Prompt 库**（[`prompt-library-template.md`](skills/github-repo-geo/references/prompt-library-template.md)）：从竞品 GitHub Issues、Reddit/HN/V2EX 热帖、自有证明材料与撞名误判 4 类真实来源拆出 50 条口语化提问，按 4 维度打分筛选 **Top 10–15 无品牌词 BOFU 问题**（外加 3–5 条独立品牌词校验题）。
2. **多引擎零污染盲测基线**（[`multi-model-simulation.md`](skills/github-repo-geo/references/multi-model-simulation.md)）：支持在隔离空目录通过 `run_blind_probes.py` 自动跑 `codex --search exec` 盲测探针，并与 Gemini / Perplexity / Claude 交叉对齐，统计**提及率、前三推荐率、首位推荐率、官网直引率**（无序列表绝不虚算排名）。
3. **自有阵地 AI 检索重构 + 100 分就绪度打分**（[`owned-surface-playbook.md`](skills/github-repo-geo/references/owned-surface-playbook.md)）：按搜索意图语义聚类搭建 `README.md`、`docs/compare.md`（VS 横评 + 坦诚的“何时不该用我们”）、长尾踩坑决策页、`llms.txt` + `llms-full.txt`、多页面 GitHub Pages 子目录站（含 JSON-LD `SoftwareApplication` / `FAQPage` / `TechArticle`、10 大 AI 爬虫 `robots.txt`、`sitemap.xml` 与社交预览大卡）。
4. **按“覆盖独立核心问题数”排序的外推（ORB 框架）**（[`citation-pr-playbook.md`](skills/github-repo-geo/references/citation-pr-playbook.md)）：拒绝按总引用次数拍脑袋，优先锁定覆盖最多独立决策问题的域名，协同 **Owned**（Pages / Releases / Discussions）、**Borrowed**（合规的活跃 `awesome-*` 列表与 `skills.sh`）、**Rented**（Reddit / HN / Dev.to / V2EX，明示维护者身份、零垃圾刷屏）。
5. **每周同题复测 & GitHub 流量持久化归因**：用 `geo_tracker.py snapshot` 绕过 GitHub Traffic API 的 14 天滚动清除限制，单独统计 AI 引荐域名流量，并用 2×2 诊断矩阵定位优化方向。

---

## CLI 速查

| 命令 | 作用 |
| :--- | :--- |
| `geo_tracker.py audit-site --url <url>` | 对在线 GitHub Pages / 文档站执行 **100 分 AI 搜索就绪度审计**（爬虫 20 / 发现文件 15 / Schema 20 / 社交元信息 15 / GEO 引用密度 20 / E-E-A-T 10） |
| `geo_tracker.py snapshot --repo <owner/repo> --out traffic.jsonl` | 通过 `gh` CLI 抓取并持久化 GitHub 14 天流量快照与 AI 引荐来源 |
| `geo_tracker.py score-audit --input runs.jsonl --repo <owner/repo>` | 计算跨平台提及率/前三/首位/官网直引率，并按**覆盖独立核心问题数**排序外链域名 |
| `geo_tracker.py diff-report --before-audit t0.json --after-audit t1.json` | 对比优化前后可见度与流量增量，输出 2×2 诊断结论 |
| `run_blind_probes.py --prompts prompts.json --repo <owner/repo>` | 在完全隔离的空临时目录中并发运行 `codex --search exec` 全盲联网探针并输出标准 JSONL |

```bash
G="skills/github-repo-geo/scripts/geo_tracker.py"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$G" score-audit --input examples/sample_audit_runs.jsonl --repo owner/example-tool --format md
PYTHONDONTWRITEBYTECODE=1 python3 -B "$G" audit-site --url https://b1lli.github.io/swarm-it/
```

## 开源协议

[MIT](LICENSE) © 2026 B1lli
