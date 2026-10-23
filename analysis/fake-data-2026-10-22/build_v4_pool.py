"""Pool for the v4 coding simulation: the 358 antithesis pairs with composite balance,
the length+syntax part without lexical recurrence, and a construction-marker type.
Joins pair_cache (rows, token ranges), the scores file (components) and aa_pool (calibration flag).
Run from analysis/."""
import csv, sys
sys.path.insert(0, "fake-data-2026-10-22")
import spanlib
from score_gum_isocolon import span_numbers
from pathlib import Path
ROOT = Path("..")
scores = {}
for r in csv.DictReader(open(ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv"), delimiter="\t"):
    if r["orig_label"] == "adversative-antithesis":
        scores[(r["doc"], r["unit1_toks"], r["unit2_toks"])] = r
calib = {}
for r in csv.DictReader(open("fake-data-2026-10-22/cache/aa_pool.tsv"), delimiter="\t"):
    calib.setdefault((r["doc"], f'{float(r["balance"]):.4f}'), []).append(r["calibration"])
out, cache, miss = [], {}, 0
for r in csv.DictReader(open("fake-data-2026-10-22/cache/pair_cache.tsv"), delimiter="\t"):
    if r["orig_label"] != "adversative-antithesis":
        continue
    s = scores.get((r["doc"], r["unit1_toks"], r["unit2_toks"]))
    if s is None:
        miss += 1; continue
    d = r["doc"]
    if d not in cache: cache[d] = spanlib.parse_doc(d)
    t = cache[d]
    ids = sorted(set(span_numbers(r["unit1_toks"])) | set(span_numbers(r["unit2_toks"])))
    low = [t[i]["lemma"].lower() for i in ids if i in t]
    if "instead" in low or any(low[i] == "rather" and i + 1 < len(low) and low[i + 1] == "than" for i in range(len(low))):
        ft = "instead_rather"
    elif "than" in low:
        ft = "than"
    elif any(l in ("not", "n't", "never", "no") for l in low):
        ft = "negation"
    else:
        ft = "none"
    L, S = float(s["length_score"]), float(s["syntax_score"])
    key = (d, f'{float(r["isocolon_score"]):.4f}')
    cal = calib.get(key, ["NA"]).pop(0) if calib.get(key) else "NA"
    out.append(dict(doc=d, genre=r["genre"], balance=r["isocolon_score"],
                    lensyn=f"{(0.40 * L + 0.45 * S) / 0.85:.4f}", frame=ft, calibration=cal))
with open("fake-data-2026-10-22/cache/aa_pool_v4.tsv", "w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(out[0]), delimiter="\t"); w.writeheader(); w.writerows(out)
from collections import Counter
print("rows", len(out), "unmatched", miss, "calibration", Counter(o["calibration"] for o in out))
print("frames (non-calibration)", Counter(o["frame"] for o in out if o["calibration"] == "0"))
