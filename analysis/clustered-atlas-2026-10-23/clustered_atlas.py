"""Recompute the relation atlas (scripts/relation_effect_atlas.py) with document-clustered
standard errors and compare which labels' 95% intervals cross zero under each.
Same data, controls, document fixed effects and min_n (75) as the atlas; only the SE changes.
Cluster-robust SE on the Frisch-Waugh-Lovell residualized regression, with the CR1
small-sample factor G/(G-1) * (N-1)/(N-K). Run from the project root. Doesn't touch
data/derived or the manuscript."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, "scripts")
from relation_effect_atlas import OUTCOMES, residualized_outcomes

frame = pd.read_csv("data/derived/gum_erst_adjacent_isocolon_scores.tsv", sep="\t")
q, y_resids, df = residualized_outcomes(frame)
N = len(frame); K = N - df  # df = N - k_controls - 1
docs = frame["doc"].to_numpy(); G = len(np.unique(docs))
codes = pd.factorize(docs)[0]
labels = sorted(l for l, c in frame["orig_label"].value_counts().items() if c >= 75)
rows = []
for label in labels:
    t = frame["orig_label"].eq(label).astype(float).to_numpy()
    if t.sum() < 20 or N - t.sum() < 20: continue
    tr = t - q @ (q.T @ t); denom = tr @ tr
    for outcome in OUTCOMES:
        y = y_resids[outcome]; b = (tr @ y) / denom; e = y - tr * b
        se_plain = np.sqrt((e @ e) / df / denom)
        s = np.bincount(codes, weights=tr * e, minlength=G)
        se_cl = np.sqrt((s @ s) / denom**2 * G / (G - 1) * (N - 1) / (N - K))
        rows.append(dict(outcome=outcome, orig_label=label, target_n=int(t.sum()), estimate=100 * b,
                         plain_low=100 * (b - 1.96 * se_plain), plain_high=100 * (b + 1.96 * se_plain),
                         cl_low=100 * (b - 1.96 * se_cl), cl_high=100 * (b + 1.96 * se_cl),
                         se_ratio=se_cl / se_plain))
out = pd.DataFrame(rows)
out["plain_crosses0"] = (out.plain_low < 0) & (out.plain_high > 0)
out["cl_crosses0"] = (out.cl_low < 0) & (out.cl_high > 0)
out.to_csv("analysis/clustered-atlas-2026-10-23/clustered_atlas.tsv", sep="\t", index=False, float_format="%.3f")
chg = out[out.plain_crosses0 != out.cl_crosses0]
print(f"labels {len(labels)}, documents {G}; rows {len(out)}; SE ratio median {out.se_ratio.median():.2f} (range {out.se_ratio.min():.2f}-{out.se_ratio.max():.2f})")
print("rows whose zero-crossing changes:", len(chg))
print(chg[["outcome","orig_label","target_n","estimate","plain_low","plain_high","cl_low","cl_high"]].round(2).to_string(index=False))
comp = out[out.outcome == "isocolon_score"][["orig_label","target_n","estimate","plain_low","plain_high","cl_low","cl_high"]]
print("\ncomposite, manuscript labels:")
print(comp[comp.orig_label.isin(["adversative-antithesis","adversative-contrast","adversative-concession","joint-list","joint-disjunction","restatement-repetition"])].round(2).to_string(index=False))
