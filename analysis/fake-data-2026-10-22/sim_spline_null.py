"""Fair test of a smooth length adjustment: natural-spline terms in both units' log word
counts plus their product, against the exact-length-matched null (exact word counts,
capped at 20), which the spline terms were not built from. Non-antithesis pairs only.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import sim_spans as SS

HERE = Path(__file__).resolve().parent


def ns_basis(x, df=4):
    """Natural cubic spline basis (truncated-power form) with interior knots at quantiles."""
    x = np.asarray(x, float)
    knots = np.quantile(x, np.linspace(0, 1, df + 1))
    knots = np.unique(knots)
    k = len(knots)
    if k < 3:
        return x[:, None]

    def d(j):
        return (np.maximum(x - knots[j], 0) ** 3 - np.maximum(x - knots[-1], 0) ** 3) / (knots[-1] - knots[j])

    cols = [x] + [d(j) - d(k - 2) for j in range(k - 2)]
    return np.column_stack(cols)


def spline_projector(frame, lens):
    n1, n2 = frame[lens[0]].astype(float), frame[lens[1]].astype(float)
    l1, l2 = np.log1p(n1), np.log1p(n2)
    X = np.column_stack([
        np.ones(len(frame)),
        frame["rel_type"].eq("explicit").astype(float),
        frame["same_sentence"].astype(float),
        frame["unit1_ends_colon"].astype(float),
        frame["unit1_ends_semicolon"].astype(float),
        ns_basis(l1), ns_basis(l2), l1 * l2,
        pd.get_dummies(frame["doc"], drop_first=True, dtype=float).to_numpy(),
    ])
    U, s, _ = np.linalg.svd(X, full_matrices=False)
    rank = int((s > s.max() * max(X.shape) * np.finfo(float).eps).sum())
    return U[:, :rank], rank


def main(reps=1000, seed=20261023):
    rng = np.random.default_rng(seed)
    cache = pd.read_csv(SS.CACHE, sep="\t", low_memory=False)
    aa = cache["orig_label"].eq("adversative-antithesis")
    n_target = int(aa.sum())
    frame = cache.loc[~aa].reset_index(drop=True).copy()
    frame["best_adj"] = frame["best"] - frame["base"]
    groups, uniq = pd.factorize(frame["doc"])
    cap = lambda s: np.minimum(s.to_numpy(int), 20)  # noqa: E731
    aa_exact = pd.Series(list(zip(cap(cache.loc[aa, "word_len_1"]), cap(cache.loc[aa, "word_len_2"])))).value_counts()
    fe = list(zip(cap(frame["word_len_1"]), cap(frame["word_len_2"])))
    fe_counts = pd.Series(fe).value_counts()
    w = np.array([aa_exact.get(b, 0) / fe_counts[b] for b in fe], float)
    w /= w.sum()
    specs = {"unit_spline": ("unit", ("word_len_1", "word_len_2")),
             "attr_spline": ("attr", ("attr_n1", "attr_n2")),
             "sentence_spline": ("sent", ("sent_n1", "sent_n2")),
             "best_raw_spline": ("best", ("word_len_1", "word_len_2"))}
    prepared = {}
    for name, (col, lens) in specs.items():
        U, rank = spline_projector(frame, lens)
        y = frame[col].to_numpy(float)
        prepared[name] = (U, rank, y - U @ (U.T @ y))
    rows = []
    for rep in range(reps):
        idx = rng.choice(len(frame), size=n_target, replace=False, p=w)
        t = np.zeros(len(frame)); t[idx] = 1.0
        for name, (U, rank, yr) in prepared.items():
            b, se = SS.estimate(yr, t, U, rank, groups, len(uniq))
            rows.append({"rep": rep, "spec": name, "est": 100 * b, "se": 100 * se})
    d = pd.DataFrame(rows)
    g = d.groupby("spec", sort=False)
    out = pd.DataFrame({"spec": list(g.groups), "mean_est": g["est"].mean().values,
                        "se_of_mean": (g["est"].std() / np.sqrt(reps)).values,
                        "sd_est": g["est"].std().values, "mean_se": g["se"].mean().values,
                        "reject_5pct": g.apply(lambda x: (np.abs(x.est / x.se) > 1.96).mean()).values})
    out.to_csv(HERE / "results/spline_null_summary.tsv", sep="\t", index=False)
    (HERE / "results/spline_null_manifest.json").write_text(json.dumps({
        "seed": seed, "reps": reps, "spline_df": 4, "null": "exact word counts capped at 20",
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE / "sim_spline_null.py", SS.CACHE]}},
        indent=2))
    print(out.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
