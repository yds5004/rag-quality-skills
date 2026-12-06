#!/usr/bin/env python3
"""Compare a baseline and a candidate retrieval run.

Usage:
  compare_runs.py --qrels qrels.tsv --baseline base.tsv --candidate cand.tsv
                  [--k 10] [--threshold 2] [--queries queries.jsonl] [--json report.json]

Standard library only.
"""
import argparse
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metrics  # noqa: E402

TIE = 0.01


def load_segments(path):
    seg = {}
    if not path:
        return seg
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                seg[row["qid"]] = row.get("intent") or row.get("segment") or "unlabeled"
    return seg


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qrels", required=True)
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--threshold", type=int, default=2)
    ap.add_argument("--queries")
    ap.add_argument("--json")
    args = ap.parse_args()

    qrels = metrics.read_qrels(args.qrels)
    base_run, cand_run = metrics.read_run(args.baseline), metrics.read_run(args.candidate)
    missing = [q for q in qrels if q not in base_run or q not in cand_run]
    if missing:
        print(f"warning: {len(missing)} judged queries missing from a run (scored as empty): {missing[:5]}")

    base = metrics.per_query(base_run, qrels, args.k, args.threshold)
    cand = metrics.per_query(cand_run, qrels, args.k, args.threshold)
    no_rel = [q for q in qrels if base[q]["ndcg"] is None]

    print(f"queries judged: {len(qrels)}  (no relevant doc: {len(no_rel)})  k={args.k}  relevant if label >= {args.threshold}\n")
    print(f"{'metric':<12}{'baseline':>10}{'candidate':>11}{'delta':>9}")
    summary = {}
    for m in ("recall", "mrr", "ndcg"):
        b = metrics.mean(v[m] for v in base.values())
        c = metrics.mean(v[m] for v in cand.values())
        summary[m] = {"baseline": b, "candidate": c, "delta": c - b}
        print(f"{m + '@' + str(args.k):<12}{b:>10.4f}{c:>11.4f}{c - b:>+9.4f}")

    diffs = {q: (cand[q]["ndcg"] - base[q]["ndcg"]) for q in qrels if base[q]["ndcg"] is not None}
    p = metrics.randomization_test(list(diffs.values()))
    wins = sum(1 for d in diffs.values() if d > TIE)
    losses = sum(1 for d in diffs.values() if d < -TIE)
    ties = len(diffs) - wins - losses
    print(f"\nnDCG@{args.k} paired randomization test: p = {p:.4f}")
    print(f"per query: {wins} improved / {losses} worse / {ties} same")

    worst = sorted(diffs.items(), key=lambda x: x[1])[:10]
    worst = [(q, d) for q, d in worst if d < -TIE]
    if worst:
        print("\nworst regressions (nDCG delta):")
        for q, d in worst:
            print(f"  {q:<12}{d:+.4f}  base {base[q]['ndcg']:.3f} -> cand {cand[q]['ndcg']:.3f}")

    seg = load_segments(args.queries)
    seg_report = {}
    if seg:
        groups = defaultdict(list)
        for q, d in diffs.items():
            groups[seg.get(q, "unlabeled")].append(d)
        print("\nper segment (mean nDCG delta, n):")
        for s, ds in sorted(groups.items(), key=lambda x: sum(x[1]) / len(x[1])):
            avg = sum(ds) / len(ds)
            seg_report[s] = {"delta": avg, "n": len(ds)}
            print(f"  {s:<18}{avg:+.4f}  n={len(ds)}")

    d_ndcg = summary["ndcg"]["delta"]
    seg_drop = min((v["delta"] for v in seg_report.values()), default=0.0)
    if d_ndcg < 0 and p < 0.05:
        verdict = "DO NOT SHIP: nDCG dropped significantly"
    elif abs(d_ndcg) < 0.01 or p >= 0.05:
        verdict = "HOLD: no measurable effect"
    elif seg_drop < -0.02:
        verdict = "INVESTIGATE: overall gain but at least one segment dropped more than 2 points"
    else:
        verdict = "SHIP: significant gain and no segment regressed more than 2 points"
    print(f"\nverdict: {verdict}")
    if seg_drop < -0.02 and not verdict.startswith("INVESTIGATE"):
        worst_seg = min(seg_report, key=lambda s: seg_report[s]["delta"])
        print(f"warning: segment '{worst_seg}' dropped {seg_drop:+.4f}; check it before any decision")
    if len(diffs) < 50:
        print("note: fewer than 50 judged queries; treat the result as indicative")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(
                {"k": args.k, "threshold": args.threshold, "summary": summary, "p_value": p,
                 "wins": wins, "losses": losses, "ties": ties, "worst": worst,
                 "segments": seg_report, "verdict": verdict},
                f, indent=2, ensure_ascii=False,
            )
        print(f"report written to {args.json}")


if __name__ == "__main__":
    main()
