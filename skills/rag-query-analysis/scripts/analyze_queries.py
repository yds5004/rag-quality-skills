#!/usr/bin/env python3
"""Profile a query log and optionally draw a stratified sample.

Usage:
  analyze_queries.py queries.jsonl
  analyze_queries.py classified.jsonl --sample 200 --out sample.jsonl [--seed 7]

Input lines: {"qid": "...", "query": "...", "intent": "optional", "flags": ["optional"]}
Standard library only.
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"\b\d{2,4}[-\s]\d{3,4}[-\s]\d{4}\b")
NUMERIC = re.compile(r"\d")
TIME_WORDS = re.compile(
    r"\b(latest|recent|current|today|this (year|month|week)|20\d\d)\b|최근|최신|올해|이번",
    re.IGNORECASE,
)
NEGATION = re.compile(r"\b(not|without|except|excluding|no)\b|않|없는|제외", re.IGNORECASE)
HANGUL = re.compile(r"[가-힣]")
LATIN = re.compile(r"[A-Za-z]")


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                sys.exit(f"{path}:{n}: invalid JSON ({e})")
            if "qid" not in row or "query" not in row:
                sys.exit(f"{path}:{n}: each line needs 'qid' and 'query'")
            rows.append(row)
    return rows


def mask(text):
    return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text))


def rule_flags(q):
    flags = set()
    if NUMERIC.search(q):
        flags.add("numeric")
    if TIME_WORDS.search(q):
        flags.add("time_sensitive")
    if NEGATION.search(q):
        flags.add("negation")
    if len(q.split()) > 30:
        flags.add("long_query")
    if HANGUL.search(q) and LATIN.search(q):
        flags.add("code_mixed")
    if EMAIL.search(q) or PHONE.search(q):
        flags.add("personal_data")
    return flags


def normalize(q):
    return re.sub(r"\W+", " ", q.lower()).strip()


def profile(rows):
    lengths = [len(r["query"].split()) for r in rows]
    norm = Counter(normalize(r["query"]) for r in rows)
    dupes = sum(c - 1 for c in norm.values() if c > 1)
    empty = sum(1 for r in rows if not r["query"].strip())
    flags = Counter()
    for r in rows:
        flags.update(rule_flags(r["query"]))
    intents = Counter(r.get("intent", "unclassified") for r in rows)
    lengths_sorted = sorted(lengths) or [0]
    print(f"queries: {len(rows)}  empty: {empty}  duplicates (normalized): {dupes}")
    print(
        "length in words: min {} / median {} / max {}".format(
            lengths_sorted[0], lengths_sorted[len(lengths_sorted) // 2], lengths_sorted[-1]
        )
    )
    print("\nrule-based risk flags:")
    for k, v in flags.most_common():
        print(f"  {k:<16}{v:>6}  ({v / len(rows):.0%})")
    print("\nintents:")
    for k, v in intents.most_common():
        print(f"  {k:<16}{v:>6}  ({v / len(rows):.0%})")
    print("\nexamples (masked):")
    for r in rows[:5]:
        print(f"  {r['qid']}: {mask(r['query'])}")


def stratified_sample(rows, size, seed, min_per_intent=15, risk_weight=2.0):
    rng = random.Random(seed)
    by_intent = defaultdict(list)
    for r in rows:
        by_intent[r.get("intent", "unclassified")].append(r)
    picked, seen = [], set()
    for items in by_intent.values():
        take = rng.sample(items, min(min_per_intent, len(items)))
        picked.extend(take)
        seen.update(id(x) for x in take)
    rest = [r for r in rows if id(r) not in seen]
    weights = [risk_weight if (set(r.get("flags", [])) | rule_flags(r["query"])) else 1.0 for r in rest]
    while len(picked) < size and rest:
        i = rng.choices(range(len(rest)), weights=weights, k=1)[0]
        picked.append(rest.pop(i))
        weights.pop(i)
    return picked[:size] if len(picked) > size else picked


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("queries")
    ap.add_argument("--sample", type=int, help="draw a stratified sample of this size")
    ap.add_argument("--out", help="where to write the sample (JSONL)")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rows = load(args.queries)
    if not rows:
        sys.exit("no queries found")
    profile(rows)
    if args.sample:
        if not args.out:
            sys.exit("--sample needs --out")
        sample = stratified_sample(rows, args.sample, args.seed)
        with open(args.out, "w", encoding="utf-8") as f:
            for r in sample:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"\nwrote {len(sample)} queries to {args.out}")


if __name__ == "__main__":
    main()
