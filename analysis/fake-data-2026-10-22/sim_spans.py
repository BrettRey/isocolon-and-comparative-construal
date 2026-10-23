"""Fake-data checks (a) for the span rules, using non-antithesis pairs only.

Null: label 358 non-AA pairs as pseudo-antithesis (at random, or matched to the real
antithesis pairs' joint length profile) and estimate the pseudo-AA effect per span rule.
Planted: in a fraction of length-matched pseudo-AA pairs, swap in the scores of a version
with a planted sub-unit match (matched slots, different words), and estimate again.

Real antithesis outcomes are never read: only their unit lengths, for the matching.
Estimator: main-analysis controls plus document fixed effects, rank-aware projection,
document-clustered standard errors with the actual rank.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache/pair_cache.tsv"
OUT = HERE / "results"

SPECS = {
    # name: (outcome, planted outcome, length columns)
    "unit": ("unit", "p_unit", ("word_len_1", "word_len_2")),
    "attr": ("attr", "p_attr", ("attr_n1", "attr_n2")),
    "attr+comma": ("attrc", "p_attrc", ("attrc_n1", "attrc_n2")),
    "sentence": ("sent", "p_sent", ("sent_n1", "sent_n2")),
    "best_raw": ("best", "p_best", ("word_len_1", "word_len_2")),
    "best_adj": ("best_adj", "p_best_adj", ("word_len_1", "word_len_2")),
    "unit_syntax": ("unit_syn", "p_unit_syn", ("word_len_1", "word_len_2")),
    "best_adj_syntax": ("best_adj_syn", "p_best_adj_syn", ("word_len_1", "word_len_2")),
    # flexible length adjustment: joint length-bin cells instead of the two log-length terms
    "unit_flexlen": ("unit", "p_unit", ("word_len_1", "word_len_2"), "flex"),
    "attr_flexlen": ("attr", "p_attr", ("attr_n1", "attr_n2"), "flex"),
    "sentence_flexlen": ("sent", "p_sent", ("sent_n1", "sent_n2"), "flex"),
    "best_raw_flexlen": ("best", "p_best", ("word_len_1", "word_len_2"), "flex"),
}
BINS = [0, 1, 2, 3, 4, 6, 8, 11, 15, 10_000]  # word-count bin edges (right-inclusive)


def z(x):
    x = np.asarray(x, float)
    s = x.std()
    return np.zeros_like(x) if s == 0 else (x - x.mean()) / s


def projector(frame, lens, mode="main"):
    n1, n2 = frame[lens[0]].astype(float), frame[lens[1]].astype(float)
    cols = [
        np.ones(len(frame)),
        frame["rel_type"].eq("explicit").astype(float),
        frame["same_sentence"].astype(float),
        frame["unit1_ends_colon"].astype(float),
        frame["unit1_ends_semicolon"].astype(float),
    ]
    if mode == "flex":
        cells = pd.Series([f"{a}_{b}" for a, b in zip(bin_index(n1), bin_index(n2))])
        numeric = np.column_stack(cols + [pd.get_dummies(cells, drop_first=True, dtype=float).to_numpy()])
    else:
        numeric = np.column_stack(cols + [z(np.log1p((n1 + n2) / 2)), z(np.log1p(np.maximum(n1, n2)))])
    docs = pd.get_dummies(frame["doc"], drop_first=True, dtype=float).to_numpy()
    X = np.column_stack([numeric, docs])
    U, s, _ = np.linalg.svd(X, full_matrices=False)
    rank = int((s > s.max() * max(X.shape) * np.finfo(float).eps).sum())
    return U[:, :rank], rank


def estimate(y_res, t, U, rank, groups, n_groups):
    t_res = t - U @ (U.T @ t)
    denom = t_res @ t_res
    beta = (t_res @ y_res) / denom
    e = y_res - t_res * beta
    scores = np.bincount(groups, weights=t_res * e, minlength=n_groups)
    n, k = len(y_res), rank + 1
    corr = n_groups / (n_groups - 1) * (n - 1) / (n - k)
    se = np.sqrt(corr * (scores @ scores)) / denom
    return beta, se


def bin_index(n):
    return np.searchsorted(BINS, n, side="left")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--r-null", type=int, default=1000)
    ap.add_argument("--r-plant", type=int, default=500)
    ap.add_argument("--fractions", default="0.1,0.2,0.3")
    ap.add_argument("--seed", type=int, default=20261022)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    cache = pd.read_csv(CACHE, sep="\t", low_memory=False)
    aa = cache["orig_label"].eq("adversative-antithesis")
    n_target = int(aa.sum())
    aa_bins = list(zip(bin_index(cache.loc[aa, "word_len_1"]), bin_index(cache.loc[aa, "word_len_2"])))
    frame = cache.loc[~aa].reset_index(drop=True).copy()
    for pre in ("", "p_"):
        frame[f"{pre}best_adj"] = frame[f"{pre}best"] - frame[f"{pre}base"]
        frame[f"{pre}best_adj_syn"] = frame[f"{pre}best_syn"] - frame[f"{pre}base_syn"]
    groups, uniq = pd.factorize(frame["doc"])
    n_groups = len(uniq)

    # sampling weights that reproduce the antithesis pairs' joint length-bin profile
    fb = list(zip(bin_index(frame["word_len_1"]), bin_index(frame["word_len_2"])))
    aa_counts = pd.Series(aa_bins).value_counts()
    fr_counts = pd.Series(fb).value_counts()
    w = np.array([aa_counts.get(b, 0) / fr_counts[b] for b in fb], float)
    w = w / w.sum()
    # finer match, distinct from the control cells: exact word counts, capped at 20
    cap = lambda s: np.minimum(s.to_numpy(int), 20)  # noqa: E731
    aa_exact = pd.Series(list(zip(cap(cache.loc[aa, "word_len_1"]), cap(cache.loc[aa, "word_len_2"])))).value_counts()
    fe = list(zip(cap(frame["word_len_1"]), cap(frame["word_len_2"])))
    fe_counts = pd.Series(fe).value_counts()
    w_exact = np.array([aa_exact.get(b, 0) / fe_counts[b] for b in fe], float)
    exact_coverage = float(sum(aa_exact.get(b, 0) for b in set(fe)) / aa_exact.sum())
    w_exact = w_exact / w_exact.sum()
    plantable = frame["plantable"].fillna(0).astype(int).to_numpy().astype(bool)

    prepared = {}
    for name, spec in SPECS.items():
        col, pcol, lens = spec[:3]
        U, rank = projector(frame, lens, spec[3] if len(spec) > 3 else "main")
        y = frame[col].to_numpy(float)
        prepared[name] = (U, rank, y - U @ (U.T @ y), frame[pcol].to_numpy(float), y)

    def run(draw_fn, plant_frac, reps):
        rows = []
        for rep in range(reps):
            idx = draw_fn()
            t = np.zeros(len(frame))
            t[idx] = 1.0
            planted = np.array([], int)
            if plant_frac:
                cand = idx[plantable[idx]]
                k = min(len(cand), int(round(plant_frac * n_target)))
                planted = rng.choice(cand, size=k, replace=False)
            for name, (U, rank, y_res, py, y) in prepared.items():
                if len(planted):
                    y2 = y.copy()
                    y2[planted] = py[planted]
                    yr = y2 - U @ (U.T @ y2)
                    shift = (py[planted] - y[planted]).sum() / n_target
                else:
                    yr, shift = y_res, 0.0
                b, se = estimate(yr, t, U, rank, groups, n_groups)
                rows.append({"rep": rep, "spec": name, "est": 100 * b, "se": 100 * se,
                             "planted": len(planted), "planted_shift": 100 * shift})
        return pd.DataFrame(rows)

    draw_random = lambda: rng.choice(len(frame), size=n_target, replace=False)  # noqa: E731
    draw_matched = lambda: rng.choice(len(frame), size=n_target, replace=False, p=w)  # noqa: E731
    draw_exact = lambda: rng.choice(len(frame), size=n_target, replace=False, p=w_exact)  # noqa: E731

    OUT.mkdir(exist_ok=True)
    summaries = []
    for label, fn in (("null, random pseudo-AA", draw_random), ("null, length-matched pseudo-AA", draw_matched),
                      ("null, exact-length-matched pseudo-AA", draw_exact)):
        d = run(fn, 0.0, args.r_null)
        d.to_csv(OUT / f"draws_{label.split(', ')[1].replace(' ', '_')}.tsv", sep="\t", index=False)
        g = d.groupby("spec", sort=False)
        summaries.append(pd.DataFrame({
            "condition": label, "spec": list(g.groups),
            "mean_est": g["est"].mean().values, "sd_est": g["est"].std().values,
            "mean_se": g["se"].mean().values,
            "reject_5pct": g.apply(lambda x: (np.abs(x.est / x.se) > 1.96).mean()).values,
        }))
    null = pd.concat(summaries)
    null.to_csv(OUT / "null_summary.tsv", sep="\t", index=False)

    planted_rows = []
    for f in [float(x) for x in args.fractions.split(",")]:
        d = run(draw_matched, f, args.r_plant)
        d.to_csv(OUT / f"draws_planted_{f}.tsv", sep="\t", index=False)
        for name, x in d.groupby("spec", sort=False):
            planted_rows.append({
                "fraction": f, "spec": name, "planted_pairs": x.planted.mean(),
                "expected_shift": x.planted_shift.mean(), "mean_est": x.est.mean(),
                "sd_est": x.est.std(), "power_5pct": ((x.est / x.se) > 1.96).mean(),
            })
    planted = pd.DataFrame(planted_rows)
    planted.to_csv(OUT / "planted_summary.tsv", sep="\t", index=False)

    manifest = {
        "seed": args.seed, "r_null": args.r_null, "r_plant": args.r_plant, "fractions": args.fractions,
        "n_target": n_target, "frame_rows": len(frame), "plantable_rows": int(plantable.sum()),
        "length_bins": BINS, "exact_match_cap": 20, "exact_match_profile_coverage": exact_coverage,
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE / "sim_spans.py", CACHE]},
    }
    (OUT / "sim_spans_manifest.json").write_text(json.dumps(manifest, indent=2))
    pd.set_option("display.width", 160)
    print(null.round(3).to_string(index=False))
    print()
    print(planted.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
