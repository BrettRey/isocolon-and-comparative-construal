"""Validate the unit rule and the Stanza GUM parser against GUM's gold units and gold parse.

Held-out documents only: GUM's test partition (UD_English-GUM test, not in the training data of
Stanza's `gum` models, which are trained on the UD train split) and GENTLE (test-only). Reddit
documents are left out, since their text isn't distributed with GUM.

Stanza gets the gold tokens (pretokenized), so word ids line up with the gold. For each pair the rule
finds, the script records:
- the gold eRST pair it best matches: for each unit, the Jaccard overlap of word ids; a pair's match
  is the smaller of the two, maximized over gold pairs in the document;
- the composite for (a) rule units on the Stanza parse, (b) the matched gold units on the Stanza
  parse, (c) the matched gold units on the gold parse (the registered score);
- the rule run on the gold parse, to separate rule error from parser error.
It also reports Stanza's attachment scores against the gold trees.

Usage: python validate_units_gum.py OUTDIR [stanza_model_dir]
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from revstudy_units import find_pairs, score_units  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from score_gum_isocolon import span_numbers  # noqa: E402

PARTS = {"gum_test", "gentle_test"}


def read_conllu(path):
    """Sentences of gold words, each with a document-global id (as parse_conllu numbers them)."""
    sents, cur, gid = [], [], 0
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            if cur:
                sents.append(cur)
                cur = []
            continue
        if line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) != 10 or "-" in f[0] or "." in f[0]:
            continue
        gid += 1
        cur.append({"id": int(f[0]), "gid": gid, "head": int(f[6]), "form": f[1], "lemma": f[2],
                    "upos": f[3], "xpos": f[4], "deprel": f[7]})
    if cur:
        sents.append(cur)
    return sents


def jac(a, b, punct=frozenset()):
    """Jaccard overlap over non-punctuation words (the composite ignores punctuation)."""
    a, b = set(a) - punct, set(b) - punct
    return len(a & b) / len(a | b) if a | b else 0.0


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    model_dir = sys.argv[2] if len(sys.argv) > 2 else None
    import stanza
    nlp = stanza.Pipeline("en", package="gum", processors="tokenize,pos,lemma,depparse",
                          tokenize_pretokenized=True, dir=model_dir, download_method=None,
                          logging_level="WARN", use_gpu=False)
    gold = collections.defaultdict(list)
    for r in csv.DictReader(open(ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv", encoding="utf-8"), delimiter="\t"):
        if r["partition"] in PARTS and "reddit" not in r["doc"]:
            gold[r["doc"]].append(r)
    rows, uas = [], collections.Counter()
    for doc in sorted(gold):
        sents = read_conllu(ROOT / "data/raw/gum-erst/dep" / f"{doc}.conllu")
        parsed = nlp([[w["form"] for w in s] for s in sents])
        gpairs = [(span_numbers(g["unit1_toks"]), span_numbers(g["unit2_toks"]), g) for g in gold[doc]]
        for s, ps in zip(sents, parsed.sentences):
            sw = [{"id": int(w.id), "head": int(w.head), "form": w.text, "lemma": w.lemma, "upos": w.upos,
                   "xpos": w.xpos, "deprel": w.deprel} for w in ps.words]
            assert len(sw) == len(s)
            off = s[0]["gid"] - 1
            punct = frozenset(w["gid"] for w in s if w["upos"] == "PUNCT")
            for a, b in zip(s, sw):
                uas["words"] += 1
                uas["uas"] += a["head"] == b["head"]
                uas["las"] += a["head"] == b["head"] and a["deprel"].split(":")[0] == b["deprel"].split(":")[0]
            gold_pairs_rule = {(p["marker_id"], p["structure"]): p for p in find_pairs(s)}
            for p in find_pairs(sw):
                u1 = [i + off for i in p["u1"]]
                u2 = [i + off for i in p["u2"]]
                best, bj = None, -1.0
                for g1, g2, g in gpairs:
                    j = min(jac(u1, g1, punct), jac(u2, g2, punct))
                    j = max(j, min(jac(u1, g2, punct), jac(u2, g1, punct)))
                    if j > bj:
                        best, bj = (g1, g2, g), j
                sc = score_units(sw, p["u1"], p["u2"])
                rec = {"doc": doc, "partition": gold[doc][0]["partition"], "marker": p["marker"],
                       "group": p["group"], "role": p["role"], "structure": p["structure"], "level": p["level"],
                       "u1_len": len(u1), "u2_len": len(u2), "match_j": round(bj, 3),
                       "rule_stanza": sc["isocolon_score"]}
                if best is not None and bj > 0:
                    g1, g2, g = best
                    local = lambda ids: [i - off for i in ids if 0 < i - off <= len(sw)]
                    gs = score_units(sw, local(g1), local(g2)) if local(g1) and local(g2) else None
                    rec.update({"gold_label": g["label"], "gold_orig_label": g["orig_label"],
                                "gold_units_stanza": gs["isocolon_score"] if gs else "",
                                "gold_registered": float(g["isocolon_score"]),
                                "gold_in_one_sentence": int(bool(local(g1)) and len(local(g1)) == len(g1) and len(local(g2)) == len(g2))})
                gp = gold_pairs_rule.get((p["marker_id"], p["structure"]))
                rec["rule_on_gold_tree_same_units"] = int(gp is not None and gp["u1"] == p["u1"] and gp["u2"] == p["u2"])
                if gp is not None:
                    rec["rule_gold_tree"] = score_units(s, gp["u1"], gp["u2"])["isocolon_score"]
                rows.append(rec)
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "validation_pairs.tsv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=cols, delimiter="\t", restval="")
        w.writeheader()
        w.writerows(rows)
    summ = {"docs": len(gold), "words": uas["words"], "uas": round(uas["uas"] / uas["words"], 4),
            "las_base_deprel": round(uas["las"] / uas["words"], 4), "rule_pairs": len(rows)}
    (out / "validation_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
