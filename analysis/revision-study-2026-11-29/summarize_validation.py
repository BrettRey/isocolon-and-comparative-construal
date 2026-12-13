"""Summarize validation_pairs.tsv (from validate_units_gum.py). Usage: python summarize_validation.py RUNDIR/validation"""
import collections, csv, json, statistics as st, sys
from pathlib import Path
d = Path(sys.argv[1]); R = list(csv.DictReader(open(d / "validation_pairs.tsv"), delimiter="\t"))
def corr(x, y):
    mx, my = st.mean(x), st.mean(y); sx = sum((a - mx) ** 2 for a in x) ** .5; sy = sum((b - my) ** 2 for b in y) ** .5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)
out = {"by_group": {}}
G = collections.defaultdict(list)
for r in R: G[(r["group"], r["level"])].append(r)
for k in sorted(G, key=lambda k: -len(G[k])):
    j = [float(r["match_j"]) for r in G[k]]
    out["by_group"]["/".join(k)] = {"n": len(j), "exact": sum(x == 1 for x in j), "median_overlap": round(st.median(j), 2)}
def agree(rows, a, b):
    x = [float(r[a]) for r in rows]; y = [float(r[b]) for r in rows]; dd = [p - q for p, q in zip(x, y)]
    return {"n": len(rows), "r": round(corr(x, y), 3), "mean_diff": round(st.mean(dd), 4), "sd_diff": round(st.stdev(dd), 4)}
cl = [r for r in R if r["level"] == "clausal" and r.get("gold_units_stanza") not in ("", None) and r.get("gold_in_one_sentence") == "1"]
out["parser_noise_gold_units"] = agree(cl, "gold_units_stanza", "gold_registered")
ex = [r for r in cl if r["match_j"] == "1.0"]
out["rule_stanza_vs_registered_exact_matches"] = agree(ex, "rule_stanza", "gold_registered")
hi = [r for r in cl if float(r["match_j"]) >= 0.5]
out["rule_stanza_vs_registered_overlap_at_least_half"] = agree(hi, "rule_stanza", "gold_registered")
(d / "validation_digest.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
