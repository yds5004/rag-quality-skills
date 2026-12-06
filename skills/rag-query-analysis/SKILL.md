---
name: rag-query-analysis
description: Analyzes a RAG query log or evaluation set — classifies queries by intent, form and risk, counts segments, flags hard cases (ambiguous, multi-hop, numeric, time-sensitive, out-of-scope) and builds a stratified sample for relevance judging. Use when a user wants to understand what people ask a search or RAG system, build or rebalance an eval set, or find which query types fail most.
license: Apache-2.0
metadata:
  author: yds5004
  version: "0.1"
---

# RAG query analysis

Goal: turn a raw list of queries into a **segmented, stratified evaluation set** so later judging and regression checks measure what users actually ask.

## Inputs

- A JSONL file of queries: `{"qid": "...", "query": "...", "segment": "optional"}`. One query per line.
- Optional: the retrieval run for those queries (TREC run format) to attach failure signals.

If the user only has a CSV or a text file, convert it to JSONL first and keep the original IDs.

## Steps

1. **Profile the log.** Run:
   ```bash
   python scripts/analyze_queries.py <queries.jsonl>
   ```
   It reports length distribution, language mix, duplicate and near-duplicate counts, and rule-based flags (numeric, time-sensitive, question form, very short).
2. **Classify each query** with the taxonomy in [references/query-taxonomy.md](references/query-taxonomy.md). Assign exactly one *intent* and any number of *risk flags*. Work in batches of 50 and write results back as JSONL with `intent` and `flags` fields. When unsure, use `intent: "unclear"` rather than guessing.
3. **Summarize segments.** Report a table of intent × count × share, and the top risk flags. Call out segments under 3% that still matter to the business (for example compliance questions).
4. **Build a stratified sample** for judging: by default 200 queries, at least 15 per intent, oversampling risk-flagged queries 2×. Run:
   ```bash
   python scripts/analyze_queries.py <classified.jsonl> --sample 200 --out sample.jsonl
   ```
5. **Hand off.** Tell the user the sample file is ready for `rag-relevance-judging`.

## Output

- `classified.jsonl` — every query with `intent` and `flags`
- `sample.jsonl` — stratified evaluation set
- A short report: segment table, top risks, 5 example queries per risky segment

## Rules

- Never drop queries silently. Report how many were removed as duplicates or empty.
- Do not paste personal data from query logs into the report. Mask emails, phone numbers and ID-like strings (the script does a first pass; review its output).
- Keep the user's language. Do not translate queries before classifying them.
