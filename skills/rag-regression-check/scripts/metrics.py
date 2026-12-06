"""Retrieval metrics on TREC-format qrels and runs. Standard library only."""
import math
import random
import sys
from collections import defaultdict


def read_qrels(path):
    """Return {qid: {docid: label}}."""
    qrels = defaultdict(dict)
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            parts = line.split()
            if not parts:
                continue
            if len(parts) != 4:
                sys.exit(f"{path}:{n}: expected 'qid 0 docid label'")
            qid, _, docid, label = parts
            qrels[qid][docid] = int(label)
    return dict(qrels)


def read_run(path):
    """Return {qid: [docid, ...]} ordered by rank (then by score if ranks tie)."""
    rows = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            parts = line.split()
            if not parts:
                continue
            if len(parts) < 6:
                sys.exit(f"{path}:{n}: expected 'qid Q0 docid rank score tag'")
            qid, _, docid, rank, score = parts[:5]
            rows[qid].append((int(rank), -float(score), docid))
    return {q: [d for _, _, d in sorted(v)] for q, v in rows.items()}


def recall_at_k(ranked, labels, k, threshold=2):
    relevant = {d for d, l in labels.items() if l >= threshold}
    if not relevant:
        return None
    return len(relevant & set(ranked[:k])) / len(relevant)


def mrr_at_k(ranked, labels, k, threshold=2):
    for i, d in enumerate(ranked[:k], 1):
        if labels.get(d, 0) >= threshold:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked, labels, k):
    def dcg(gains):
        return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))

    ideal = sorted(labels.values(), reverse=True)[:k]
    idcg = dcg(ideal)
    if idcg == 0:
        return None
    return dcg([labels.get(d, 0) for d in ranked[:k]]) / idcg


def per_query(run, qrels, k, threshold=2):
    """Return {qid: {"recall": x, "mrr": y, "ndcg": z}} for qids in qrels."""
    out = {}
    for qid, labels in qrels.items():
        ranked = run.get(qid, [])
        out[qid] = {
            "recall": recall_at_k(ranked, labels, k, threshold),
            "mrr": mrr_at_k(ranked, labels, k, threshold),
            "ndcg": ndcg_at_k(ranked, labels, k),
        }
    return out


def mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else float("nan")


def randomization_test(diffs, trials=10000, seed=13):
    """Two-sided paired sign-flip randomization test. Returns p-value."""
    diffs = [d for d in diffs if d is not None]
    if not diffs:
        return float("nan")
    observed = abs(sum(diffs) / len(diffs))
    if observed == 0:
        return 1.0
    rng = random.Random(seed)
    hits = 0
    for _ in range(trials):
        s = sum(d if rng.random() < 0.5 else -d for d in diffs)
        if abs(s / len(diffs)) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (trials + 1)
