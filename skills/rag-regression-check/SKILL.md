---
name: rag-regression-check
description: Compares two RAG retrieval runs (baseline vs. candidate) on the same queries and relevance labels, computing Recall@k, MRR and nDCG@k, per-query wins and losses, per-segment deltas and a paired significance test, then writes a ship / hold / investigate note. Use when a user changed chunking, embeddings, a reranker, hybrid search weights or the index and wants to know whether retrieval got better or worse.
license: Apache-2.0
metadata:
  author: yds5004
  version: "0.1"
---

# RAG regression check

Goal: answer **"did this change make retrieval better, and for whom?"** with numbers a reviewer can verify.

## Inputs

- `qrels.tsv` — TREC qrels (`qid 0 docid label`), labels 0–3. Usually from `rag-relevance-judging`.
- `baseline.tsv` and `candidate.tsv` — TREC runs (`qid Q0 docid rank score tag`), same query set.
- Optional: `queries.jsonl` with an `intent` or `segment` field for per-segment results.

## Steps

1. **Sanity-check inputs.** Both runs must cover the same qids; queries with no relevant document in qrels are reported but excluded from Recall and nDCG.
2. **Run the comparison:**
   ```bash
   python scripts/compare_runs.py --qrels qrels.tsv \
     --baseline baseline.tsv --candidate candidate.tsv \
     --k 10 [--queries queries.jsonl] [--json report.json]
   ```
3. **Read the report** — overall metrics with deltas, a paired randomization test p-value for nDCG@k, the count of queries that improved / got worse / stayed the same, the 10 worst regressions, and per-segment deltas.
4. **Inspect the worst regressions.** For each, look at the top 3 passages of both runs and give a one-line cause (chunk boundary, lost exact term, wrong version, reranker preferred long passages, etc.).
5. **Write the decision note** using the rules below.

## Decision rules (defaults — adjust with the user)

| Situation | Note |
|---|---|
| nDCG@k up, p < 0.05, no segment drops more than 2 points | **Ship** |
| Overall up but one important segment down more than 2 points | **Investigate** — name the segment |
| Change within ±1 point or p ≥ 0.05 | **Hold** — no measurable effect; consider more queries |
| nDCG@k down with p < 0.05 | **Do not ship** |

Always include: number of queries, k, label threshold for "relevant" (default 2), and the date/version of both runs.

## Rules

- Report regressions even when the average improves.
- Do not tune on the same queries you report. If the user tuned on this set, say the result is optimistic.
- Metric definitions are in [references/metrics.md](references/metrics.md); load it when the user asks how a number was computed.
