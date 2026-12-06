# Metric definitions

All metrics are computed per query, then averaged over queries (macro average). `k` is the cutoff (default 10). A document is *relevant* if its label is at least the threshold (default 2).

## Recall@k

Share of the relevant documents for the query that appear in the top k.

```
Recall@k = |relevant ∩ top_k| / |relevant|
```

Queries with no relevant document are excluded.

## MRR (Mean Reciprocal Rank)

`1 / rank` of the first relevant document in the top k, 0 if none. Good proxy for "did the model see a useful passage near the top".

## nDCG@k

Graded: uses labels 0–3 with gain `2^label - 1` and a `log2(rank + 1)` discount. Normalized by the ideal ordering of the judged documents for that query.

```
DCG@k  = Σ_{i=1..k} (2^{rel_i} - 1) / log2(i + 1)
nDCG@k = DCG@k / IDCG@k
```

Unjudged documents count as label 0. If many top-k documents are unjudged, the score is pessimistic — report the share of unjudged documents.

## Paired randomization test

For each query take the difference `d_q = metric_candidate(q) - metric_baseline(q)`. Randomly flip the sign of each `d_q` many times (default 10,000) and count how often the absolute mean of the flipped differences is at least the observed absolute mean. That share is the two-sided p-value. It makes no normality assumption and suits small query sets.

## Wins and losses

A query is a *win* if its nDCG@k rose by more than 0.01, a *loss* if it fell by more than 0.01, otherwise a *tie*.
