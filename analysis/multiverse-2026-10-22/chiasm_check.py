"""Exploratory count of cross-unit inverse lexical repetition (antimetabole-like)
in eRST adjacent pairs. Not part of the registered analysis."""
import csv, sys
from collections import Counter
from pathlib import Path
A = Path("/Users/brettreynolds/projects/LLM-CLI-projects/papers/drafting/isocolon-and-comparative-construal/analysis/fake-data-2026-10-22")
sys.path.insert(0, str(A))
import spanlib
from score_gum_isocolon import CONTENT_UPOS, span_numbers

def seq(ids, toks, upos):
    out = []
    for i in sorted(ids):
        t = toks.get(i)
        if t and t["upos"] in upos and t["lemma"] not in ("_", "be", "have", "do"):
            out.append(t["lemma"])
    return out

def chiastic(s1, s2):
    shared = sorted(set(s1) & set(s2))
    hits = []
    for a in shared:
        for b in shared:
            if a < b:
                o1 = s1.index(a) < s1.index(b)
                o2 = s2.index(a) < s2.index(b)
                if o1 != o2:
                    hits.append((a, b))
    return hits

rows = list(csv.DictReader((A / "cache/pair_cache.tsv").open(), delimiter="\t"))
cache = {}
res = {"strict": Counter(), "pron": Counter()}
n = Counter(); ex = []
for r in rows:
    d = r["doc"]
    if d not in cache:
        cache[d] = spanlib.parse_doc(d)
    toks = cache[d]
    u1 = set(span_numbers(r["unit1_toks"])); u2 = set(span_numbers(r["unit2_toks"]))
    lab = r["orig_label"]
    grp = "AA" if lab == "adversative-antithesis" else ("contrast" if lab == "adversative-contrast" else ("broad_other" if lab in ("joint-list", "joint-disjunction") else "other"))
    n[grp] += 1
    for k, up in (("strict", CONTENT_UPOS), ("pron", CONTENT_UPOS | {"PRON"})):
        h = chiastic(seq(u1, toks, up), seq(u2, toks, up))
        if h:
            res[k][grp] += 1
            if k == "strict" and grp in ("AA", "contrast"):
                ex.append((grp, d, r["row"], h[:3]))
for k in res:
    print(k, {g: f"{res[k][g]}/{n[g]} ({100*res[k][g]/n[g]:.1f}%)" for g in ("AA", "contrast", "broad_other", "other")})
print("examples (strict):")
for e in ex[:40]:
    print(e)
