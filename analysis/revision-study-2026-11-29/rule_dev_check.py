"""Develop the unit rule on GUM's dev partition, gold trees only (no parser, so no held-out data used).

For each pair the rule finds on a gold tree, the best-matching adjacent gold eRST pair in the document
is the one that maximizes the smaller of the two units' word overlaps (Jaccard over non-punctuation
words, either order). Prints the overlap distribution by marker group, with and without trimming.
Usage: python rule_dev_check.py [partition]
"""
from __future__ import annotations

import collections
import csv
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scripts"))
from revstudy_units import find_pairs  # noqa: E402
from score_gum_isocolon import span_numbers  # noqa: E402
from validate_units_gum import read_conllu  # noqa: E402

PART = sys.argv[1] if len(sys.argv) > 1 else "gum_dev"


def wj(a, b, punct):
    a, b = set(a) - punct, set(b) - punct
    return len(a & b) / len(a | b) if a | b else 0.0


def main():
    gold = collections.defaultdict(list)
    for r in csv.DictReader(open(ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv", encoding="utf-8"), delimiter="\t"):
        if r["partition"] == PART and "reddit" not in r["doc"]:
            gold[r["doc"]].append((span_numbers(r["unit1_toks"]), span_numbers(r["unit2_toks"]), r["orig_label"]))
    res = {t: collections.defaultdict(list) for t in (False, True)}
    labs = collections.defaultdict(collections.Counter)
    for doc in sorted(gold):
        for s in read_conllu(ROOT / "data/raw/gum-erst/dep" / f"{doc}.conllu"):
            off = s[0]["gid"] - 1
            punct = {w["gid"] for w in s if w["upos"] == "PUNCT"}
            for trim in (False, True):
                for p in find_pairs(s, trim=trim):
                    u1 = [i + off for i in p["u1"]]
                    u2 = [i + off for i in p["u2"]]
                    bj, bl = 0.0, None
                    for g1, g2, lab in gold[doc]:
                        j = max(min(wj(u1, g1, punct), wj(u2, g2, punct)), min(wj(u1, g2, punct), wj(u2, g1, punct)))
                        if j > bj:
                            bj, bl = j, lab
                    res[trim][(p["group"], p["level"])].append(bj)
                    if trim and bj == 1.0:
                        labs[p["group"]][bl] += 1
    print(f"{PART}: group, level, n, share exact (untrimmed -> trimmed), median overlap (untrimmed -> trimmed)")
    for k in sorted(res[True], key=lambda k: -len(res[True][k])):
        a, b = res[False][k], res[True][k]
        print(f"  {k[0]:12s} {k[1]:8s} {len(b):5d}  exact {sum(x == 1 for x in a) / len(a):.2f} -> {sum(x == 1 for x in b) / len(b):.2f}"
              f"  median {st.median(a):.2f} -> {st.median(b):.2f}")
    print("labels of exactly matched gold pairs (trimmed):")
    for g in sorted(labs, key=lambda g: -sum(labs[g].values())):
        print(f"  {g:12s} {sum(labs[g].values()):4d}", labs[g].most_common(4))


if __name__ == "__main__":
    main()
