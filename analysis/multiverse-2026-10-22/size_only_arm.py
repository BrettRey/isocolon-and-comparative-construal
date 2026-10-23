"""Size-only length arm for the corpus-wide grid (DECISIONS 2026-10-22: "a size-only arm
(flexible in log mean length, imbalance free) is needed for overall balance").

The two existing arms adjust length balance away to different degrees: joint (len1, len2)
bins fix it completely, and the paper's mean+max log-length terms nearly do. This arm
adjusts only for size: dummies for bins of the pair's mean word count, with no term for
imbalance, so length balance stays inside the estimand.

Two references per estimate, from non-target pairs with no true effect:
- size reference: sampled to the target's mean-length profile. Its mean is this arm's own
  null bias and should sit near zero;
- length-profile reference: sampled to the target's exact (len1, len2) profile, as in
  real_grid.py. Under this arm it measures how much of the estimate the target's length
  profile alone would produce, i.e. the share carried by length (im)balance.
Also the direct within-family contrast (antithesis vs contrast, list, disjunction).
Same specs, targets, estimator and clustered SEs as real_grid.py.
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fake-data-2026-10-22"))
sys.path.insert(0, str(HERE))
import sim_spans as SS  # noqa: E402
import real_grid as RG  # noqa: E402

REPS = 500
SEED = 20261025


def mean_bin(frame, lens):
    m = (frame[lens[0]].astype(float) + frame[lens[1]].astype(float)) / 2
    return SS.bin_index(np.ceil(m).astype(int))


def projector_size(frame, lens):
    cols = [np.ones(len(frame)), frame["rel_type"].eq("explicit").astype(float),
            frame["same_sentence"].astype(float), frame["unit1_ends_colon"].astype(float),
            frame["unit1_ends_semicolon"].astype(float)]
    size = pd.get_dummies(pd.Series(mean_bin(frame, lens)), drop_first=True, dtype=float).to_numpy()
    docs = pd.get_dummies(frame["doc"], drop_first=True, dtype=float).to_numpy()
    X = np.column_stack(cols + [size, docs])
    U, s, _ = np.linalg.svd(X, full_matrices=False)
    rank = int((s > s.max() * max(X.shape) * np.finfo(float).eps).sum())
    return U[:, :rank], rank


def draws_matching(ref_keys, target_keys, n_t, rng):
    prof = pd.Series(target_keys).value_counts()
    cc = pd.Series(ref_keys).value_counts()
    w = np.array([prof.get(c, 0) / cc[c] for c in ref_keys], float)
    cov = float(sum(prof.get(c, 0) for c in set(ref_keys)) / prof.sum())
    w /= w.sum()
    return [rng.choice(len(ref_keys), size=n_t, replace=False, p=w) for _ in range(REPS)], cov


def main():
    rng = np.random.default_rng(SEED)
    cache = pd.read_csv(SS.CACHE, sep="\t", low_memory=False)
    cache["best_adj"] = cache["best"] - cache["base"]
    g_all, u_all = pd.factorize(cache["doc"])
    cap = lambda s: np.minimum(s.to_numpy(int), 20)  # noqa: E731
    rows, contrasts = [], []
    for tname, labels in RG.TARGETS.items():
        is_t = cache["orig_label"].isin(labels).to_numpy()
        n_t = int(is_t.sum()); t_all = is_t.astype(float)
        ref = cache.loc[~is_t].reset_index(drop=True)
        g_ref, u_ref = pd.factorize(ref["doc"])
        exact_t = list(zip(cap(cache.loc[is_t, "word_len_1"]), cap(cache.loc[is_t, "word_len_2"])))
        exact_r = list(zip(cap(ref["word_len_1"]), cap(ref["word_len_2"])))
        d_exact, cov_exact = draws_matching(exact_r, exact_t, n_t, rng)
        for sname, (col, lens) in RG.SPECS.items():
            U, rank = projector_size(cache, lens)
            y = cache[col].to_numpy(float); yr = y - U @ (U.T @ y)
            b, se = SS.estimate(yr, t_all, U, rank, g_all, len(u_all))
            size_t = list(mean_bin(cache.loc[is_t], lens)); size_r = list(mean_bin(ref, lens))
            d_size, cov_size = draws_matching(size_r, size_t, n_t, rng)
            Ur, rr = projector_size(ref, lens)
            yref = ref[col].to_numpy(float); yrr = yref - Ur @ (Ur.T @ yref)
            def nulls(draws):
                out = []
                for idx in draws:
                    tt = np.zeros(len(ref)); tt[idx] = 1.0
                    out.append(SS.estimate(yrr, tt, Ur, rr, g_ref, len(u_ref))[0])
                return 100 * np.array(out)
            ns, ne = nulls(d_size), nulls(d_exact)
            est, se = 100 * b, 100 * se
            rows.append({"target": tname, "target_n": n_t, "spec": sname, "length_adjustment": "size only (mean-length bins)",
                         "estimate": est, "ci_low": est - 1.96 * se, "ci_high": est + 1.96 * se,
                         "size_reference": ns.mean(), "size_reference_sd": ns.std(), "size_coverage": cov_size,
                         "length_profile_reference": ne.mean(), "length_profile_coverage": cov_exact,
                         "beyond_length_profile": est - ne.mean()})
        if tname == "broad family":
            fam = cache.loc[is_t].reset_index(drop=True)
            g_f, u_f = pd.factorize(fam["doc"])
            aa = fam["orig_label"].eq("adversative-antithesis").to_numpy(float)
            for sname in ("eRST units", "best constituent, baseline-adjusted"):
                col, lens = RG.SPECS[sname]
                U, rank = projector_size(fam, lens)
                y = fam[col].to_numpy(float); yr = y - U @ (U.T @ y)
                b, se = SS.estimate(yr, aa, U, rank, g_f, len(u_f))
                contrasts.append({"comparison": "antithesis vs rest of broad family", "rule": sname,
                                  "length_adjustment": "size only (mean-length bins)", "n_pairs": len(fam),
                                  "estimate_points": 100 * b, "ci_low": 100 * (b - 1.96 * se), "ci_high": 100 * (b + 1.96 * se)})
    out = pd.DataFrame(rows); con = pd.DataFrame(contrasts)
    out.to_csv(HERE / "size_only_arm.tsv", sep="\t", index=False, float_format="%.4f")
    con.to_csv(HERE / "size_only_contrasts.tsv", sep="\t", index=False, float_format="%.4f")
    (HERE / "size_only_arm_manifest.json").write_text(json.dumps({
        "seed": SEED, "reference_reps": REPS, "size_bins_on": "ceil(mean word count) with sim_spans.BINS",
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE / "size_only_arm.py", HERE / "real_grid.py", SS.CACHE]},
        "output_sha256": {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in ["size_only_arm.tsv", "size_only_contrasts.tsv"]}}, indent=2))
    pd.set_option("display.width", 240)
    print(out[["target", "spec", "estimate", "ci_low", "ci_high", "size_reference", "length_profile_reference", "beyond_length_profile"]].round(2).to_string(index=False))
    print(con.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
