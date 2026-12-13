"""Marker group -> eRST label mix over all of GUM (non-Reddit) and GENTLE, from the rule on gold trees.
Counts each clausal rule pair whose units match an adjacent gold pair exactly (word overlap 1 for both
units). Writes run/validation/label_mix.json. Usage: python label_mix.py"""
import collections, csv, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "scripts"))
from revstudy_units import find_pairs
from score_gum_isocolon import span_numbers
from validate_units_gum import read_conllu
from rule_dev_check import wj
gold = collections.defaultdict(list)
for r in csv.DictReader(open(ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv", encoding="utf-8"), delimiter="\t"):
    if "reddit" not in r["doc"]:
        gold[r["doc"]].append((span_numbers(r["unit1_toks"]), span_numbers(r["unit2_toks"]), r["orig_label"]))
mix, n_pairs = collections.defaultdict(collections.Counter), collections.Counter()
for doc in sorted(gold):
    for s in read_conllu(ROOT / "data/raw/gum-erst/dep" / f"{doc}.conllu"):
        off = s[0]["gid"] - 1; punct = {w["gid"] for w in s if w["upos"] == "PUNCT"}
        for p in find_pairs(s):
            if p["level"] != "clausal": continue
            n_pairs[p["group"]] += 1
            u1 = [i + off for i in p["u1"]]; u2 = [i + off for i in p["u2"]]
            for g1, g2, lab in gold[doc]:
                if max(min(wj(u1, g1, punct), wj(u2, g2, punct)), min(wj(u1, g2, punct), wj(u2, g1, punct))) == 1.0:
                    mix[p["group"]][lab] += 1
                    break
out = {g: {"clausal_rule_pairs": n_pairs[g], "exact_matches": sum(mix[g].values()), "labels": dict(mix[g].most_common())} for g in sorted(n_pairs, key=lambda g: -n_pairs[g])}
d = HERE / "run/validation"; d.mkdir(parents=True, exist_ok=True)
(d / "label_mix.json").write_text(json.dumps(out, indent=1))
for g, v in out.items():
    top = list(v["labels"].items())[:5]
    print(f"{g:12s} pairs {v['clausal_rule_pairs']:5d}  exact {v['exact_matches']:4d}  {top}")
