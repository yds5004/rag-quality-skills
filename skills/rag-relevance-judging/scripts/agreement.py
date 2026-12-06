#!/usr/bin/env python3
"""Agreement between human and LLM relevance labels (TREC qrels format).

Usage:
  agreement.py --human qrels.human.tsv --llm qrels.llm.tsv [--threshold 2]

Reports, on the pairs both files share:
  - exact agreement and adjacent agreement (|diff| <= 1)
  - Cohen's kappa on the graded labels
  - Cohen's kappa on binary labels (relevant if label >= threshold)
  - confusion matrix (rows = human, columns = LLM)
Standard library only.
"""
import argparse
import sys
from collections import Counter


def read_qrels(path):
    labels = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            parts = line.split()
            if not parts:
                continue
            if len(parts) != 4:
                sys.exit(f"{path}:{n}: expected 'qid 0 docid label'")
            qid, _, docid, label = parts
            try:
                labels[(qid, docid)] = int(label)
            except ValueError:
                sys.exit(f"{path}:{n}: label must be an integer")
    return labels


def cohen_kappa(a, b):
    """Cohen's kappa for two equal-length label lists."""
    n = len(a)
    if n == 0:
        return float("nan")
    observed = sum(1 for x, y in zip(a, b) if x == y) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if expected == 1:
        return 1.0
    return (observed - expected) / (1 - expected)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--human", required=True)
    ap.add_argument("--llm", required=True)
    ap.add_argument("--threshold", type=int, default=2)
    args = ap.parse_args()

    human, llm = read_qrels(args.human), read_qrels(args.llm)
    keys = sorted(set(human) & set(llm))
    if not keys:
        sys.exit("no overlapping (qid, docid) pairs")
    h = [human[k] for k in keys]
    m = [llm[k] for k in keys]

    exact = sum(1 for x, y in zip(h, m) if x == y) / len(keys)
    adjacent = sum(1 for x, y in zip(h, m) if abs(x - y) <= 1) / len(keys)
    k_graded = cohen_kappa(h, m)
    hb = [int(x >= args.threshold) for x in h]
    mb = [int(y >= args.threshold) for y in m]
    k_binary = cohen_kappa(hb, mb)

    print(f"pairs compared: {len(keys)}  (human only: {len(set(human) - set(llm))}, llm only: {len(set(llm) - set(human))})")
    print(f"exact agreement:    {exact:.2%}")
    print(f"adjacent agreement: {adjacent:.2%}")
    print(f"kappa (graded):     {k_graded:.3f}")
    print(f"kappa (binary >= {args.threshold}): {k_binary:.3f}")
    mean_h, mean_m = sum(h) / len(h), sum(m) / len(m)
    print(f"mean label: human {mean_h:.2f} / llm {mean_m:.2f}  ({'LLM is more lenient' if mean_m > mean_h else 'LLM is stricter or equal'})")

    levels = sorted(set(h) | set(m))
    print("\nconfusion (rows = human, cols = llm)")
    print("      " + "".join(f"{l:>6}" for l in levels))
    for r in levels:
        row = [sum(1 for x, y in zip(h, m) if x == r and y == c) for c in levels]
        print(f"{r:>6}" + "".join(f"{v:>6}" for v in row))

    if k_binary >= 0.7:
        verdict = "OK for regression checks (keep a 10% human audit)"
    elif k_binary >= 0.4:
        verdict = "screening only; confirm close calls with human labels"
    else:
        verdict = "do not use; revise rubric or passages and re-judge"
    print(f"\nverdict: {verdict}")
    if len(keys) < 50:
        print("warning: fewer than 50 shared pairs; kappa is unstable")


if __name__ == "__main__":
    main()
