"""Exploratory: share of adjacent pairs whose two units contain a contrastive-frame
marker (a negator, instead, rather than, than). A marker count, not a parse of the
constructions: negation anywhere in a unit counts. Run from analysis/."""
import csv, sys
from collections import Counter
sys.path.insert(0, "fake-data-2026-10-22")
import spanlib
from score_gum_isocolon import span_numbers

rows = list(csv.DictReader(open("fake-data-2026-10-22/cache/pair_cache.tsv"), delimiter="\t"))
cache = {}; n = Counter(); hit = Counter(); kinds = Counter()
for r in rows:
    d = r["doc"]
    if d not in cache:
        cache[d] = spanlib.parse_doc(d)
    t = cache[d]
    ids = sorted(set(span_numbers(r["unit1_toks"])) | set(span_numbers(r["unit2_toks"])))
    low = [t[i]["lemma"].lower() for i in ids if i in t]
    found = set()
    if any(l in ("not", "n't", "never", "no") for l in low): found.add("negation")
    if "instead" in low: found.add("instead")
    if any(low[i] == "rather" and i + 1 < len(low) and low[i + 1] == "than" for i in range(len(low))): found.add("rather than")
    if "than" in low: found.add("than")
    lab = r["orig_label"]
    g = "AA" if lab == "adversative-antithesis" else ("contrast" if lab == "adversative-contrast" else "other")
    n[g] += 1
    if found: hit[g] += 1
    if g == "AA":
        for k in found: kinds[k] += 1
for g in ("AA", "contrast", "other"):
    print(g, f"{hit[g]}/{n[g]} ({100*hit[g]/n[g]:.0f}%)")
print("AA by marker (pairs can have several):", dict(kinds))
