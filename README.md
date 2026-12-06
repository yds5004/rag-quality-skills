# rag-quality-skills

A collection of Claude Agent Skills for evaluating and improving retrieval quality in RAG systems — query analysis, relevance judging, and regression checks.

Most RAG failures are retrieval failures: the right passage never reached the model. These skills give a coding agent (Claude Code, or any client that supports the [Agent Skills format](https://agentskills.io/specification)) a repeatable way to find out **which queries fail, why, and whether a change made things better or worse** — before it ships.

## Skills

| Skill | Use it when | What it produces |
|---|---|---|
| [`rag-query-analysis`](skills/rag-query-analysis/SKILL.md) | You have a query log or an eval set and want to know what kinds of questions users ask and which ones are risky | Query taxonomy, per-segment counts, a stratified sample for judging |
| [`rag-relevance-judging`](skills/rag-relevance-judging/SKILL.md) | You need relevance labels (qrels) for query–passage pairs, or want to check an LLM judge against human labels | Graded labels (0–3) in TREC qrels format, judge–human agreement report |
| [`rag-regression-check`](skills/rag-regression-check/SKILL.md) | You changed chunking, embeddings, a reranker, or the index and need to know if retrieval got better | Recall@k, MRR, nDCG@k for baseline vs. candidate, per-query wins/losses, significance, ship/no-ship note |

The three skills chain together:

```
query log ──► rag-query-analysis ──► stratified eval set
                                          │
                                          ▼
retriever runs ──► rag-relevance-judging ──► qrels (human-checked)
                                          │
                                          ▼
baseline vs. candidate ──► rag-regression-check ──► ship / hold decision
```

## Quick start

```bash
git clone https://github.com/yds5004/rag-quality-skills.git

# Claude Code: make the skills available to your project
mkdir -p .claude/skills
cp -r rag-quality-skills/skills/* .claude/skills/

# Try the scripts on the bundled toy data (Python 3.9+, standard library only)
cd rag-quality-skills
python skills/rag-query-analysis/scripts/analyze_queries.py examples/queries.jsonl
python skills/rag-regression-check/scripts/compare_runs.py \
  --qrels examples/qrels.tsv \
  --baseline examples/run_baseline.tsv \
  --candidate examples/run_candidate.tsv --k 10
```

Then ask your agent, for example: *"Use rag-regression-check to compare last week's index with the new reranker run and tell me whether we should ship."*

## Design principles

1. **Human labels stay the gold standard.** LLM judges are fast and correlate well with human judges at the system-ranking level, but they can be gamed and they favor LLM-based rankers. The judging skill always reports agreement against a human-labeled subset and refuses to grade a system with the same model that reranked it.
2. **Per-query, not just averages.** A 2-point nDCG gain can hide 30 queries that broke. Every report lists the queries that got worse.
3. **Standard formats.** TREC qrels and run files, JSONL queries. Works with any retriever.
4. **No dependencies.** Scripts use only the Python standard library so they run anywhere an agent can run Python.
5. **Small SKILL.md, details on demand.** Each `SKILL.md` stays short; rubrics and metric definitions live in `references/` and load only when needed.

## File formats

| File | Format |
|---|---|
| Queries | JSONL: `{"qid": "q1", "query": "...", "segment": "optional"}` |
| Qrels | TREC: `qid 0 docid relevance` (relevance 0–3) |
| Runs | TREC: `qid Q0 docid rank score tag` |

## Repository layout

```
skills/
  rag-query-analysis/      SKILL.md, scripts/analyze_queries.py, references/query-taxonomy.md
  rag-relevance-judging/   SKILL.md, scripts/agreement.py, references/judging-rubric.md, assets/
  rag-regression-check/    SKILL.md, scripts/metrics.py, scripts/compare_runs.py, references/metrics.md
examples/                  toy queries, qrels and two runs
docs/research-plan.md      how this repository was designed and what is still to be validated
tools/validate_skills.py   checks SKILL.md frontmatter against the Agent Skills spec
tests/                     unit tests for the metric code
```

## Status

`v0.1` — skills, scripts and toy data are in place and the metric code is unit-tested. Not yet validated on a public benchmark; see [docs/research-plan.md](docs/research-plan.md) for the validation plan.

## Contributing

Issues and pull requests are welcome. Please run `python tools/validate_skills.py` and `python -m unittest` before opening a PR.

## License

Apache-2.0

---

한국어 소개: 이 저장소는 RAG 시스템의 검색 품질을 질의 분석 → 관련성 판정 → 회귀 점검 순서로 평가하는 Claude 에이전트 스킬 모음입니다. 해설 글은 https://ncue.net 에 공개합니다.
