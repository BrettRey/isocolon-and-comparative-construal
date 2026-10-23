"""Real-data run of the corpus-wide grid: span rules x length adjustment, for
adversative-antithesis (and the broad target family, for reference to the paper's 4.2).

Each estimate is reported beside its length-profile reference: the mean estimate the same
specification gives, with no true effect, to non-target pairs sampled to the target's
exact length profile (word counts of both units, capped at 20). The fake-data step
(analysis/fake-data-2026-10-22) showed that reference is needed for the two log-length
controls and not for the baseline-adjusted best constituent.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
FAKE = HERE.parent / "fake-data-2026-10-22"
sys.path.insert(0, str(FAKE))
import sim_spans as SS  # noqa: E402

TARGETS = {
    "adversative-antithesis": {"adversative-antithesis"},
    "broad family": {"adversative-antithesis", "adversative-contrast", "joint-disjunction", "joint-list"},
}
SPECS = {
    # name: (outcome, length columns, passed fake-data checks as a composite)
    "eRST units": ("unit", ("word_len_1", "word_len_2")),
    "eRST units: length part": ("unit_len", ("word_len_1", "word_len_2")),
    "eRST units: syntax part": ("unit_syn", ("word_len_1", "word_len_2")),
    "attribute extension": ("attr", ("attr_n1", "attr_n2")),
    "attribute extension + comma": ("attrc", ("attrc_n1", "attrc_n2")),
    "sentence-bounded": ("sent", ("sent_n1", "sent_n2")),
    "sentence-bounded: syntax part": ("sent_syn", ("sent_n1", "sent_n2")),
    "best constituent, raw": ("best", ("word_len_1", "word_len_2")),
    "best constituent, baseline-adjusted": ("best_adj", ("word_len_1", "word_len_2")),
}
ARMS = {"two log-length terms (paper)": "main", "joint length bins": "flex"}
REPS = 500
SEED = 20261024


def main():
    rng = np.random.default_rng(SEED)
    cache = pd.read_csv(SS.CACHE, sep="\t", low_memory=False)
    cache["best_adj"] = cache["best"] - cache["base"]
    groups_all, uniq_all = pd.factorize(cache["doc"])
    cap = lambda s: np.minimum(s.to_numpy(int), 20)  # noqa: E731
    rows = []
    for tname, labels in TARGETS.items():
        is_t = cache["orig_label"].isin(labels).to_numpy()
        n_t = int(is_t.sum())
        t_all = is_t.astype(float)
        # reference frame: non-target pairs, sampled to the target's exact length profile
        ref = cache.loc[~is_t].reset_index(drop=True)
        g_ref, u_ref = pd.factorize(ref["doc"])
        prof = pd.Series(list(zip(cap(cache.loc[is_t, "word_len_1"]), cap(cache.loc[is_t, "word_len_2"])))).value_counts()
        cells = list(zip(cap(ref["word_len_1"]), cap(ref["word_len_2"])))
        cc = pd.Series(cells).value_counts()
        w = np.array([prof.get(c, 0) / cc[c] for c in cells], float)
        coverage = float(sum(prof.get(c, 0) for c in set(cells)) / prof.sum())
        w /= w.sum()
        draws = [rng.choice(len(ref), size=n_t, replace=False, p=w) for _ in range(REPS)]
        for sname, (col, lens) in SPECS.items():
            for aname, mode in ARMS.items():
                U, rank = SS.projector(cache, lens, mode)
                y = cache[col].to_numpy(float)
                yr = y - U @ (U.T @ y)
                b, se = SS.estimate(yr, t_all, U, rank, groups_all, len(uniq_all))
                Ur, rr = SS.projector(ref, lens, mode)
                yref = ref[col].to_numpy(float)
                yrr = yref - Ur @ (Ur.T @ yref)
                null = []
                for idx in draws:
                    tt = np.zeros(len(ref)); tt[idx] = 1.0
                    null.append(SS.estimate(yrr, tt, Ur, rr, g_ref, len(u_ref))[0])
                null = 100 * np.array(null)
                est, se = 100 * b, 100 * se
                excess = est - null.mean()
                se_ex = np.sqrt(se ** 2 + (null.std() / np.sqrt(REPS)) ** 2)
                rows.append({"target": tname, "target_n": n_t, "spec": sname, "length_adjustment": aname,
                             "estimate": est, "ci_low": est - 1.96 * se, "ci_high": est + 1.96 * se,
                             "length_profile_reference": null.mean(),
                             "reference_sd": null.std(),
                             "excess_over_reference": excess,
                             "excess_ci_low": excess - 1.96 * se_ex, "excess_ci_high": excess + 1.96 * se_ex,
                             "share_of_reference_below": float((null < est).mean()),
                             "profile_coverage": coverage})
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "real_grid.tsv", sep="\t", index=False)
    (HERE / "real_grid_manifest.json").write_text(json.dumps({
        "seed": SEED, "reference_reps": REPS, "reference": "non-target pairs sampled to the target's exact word-count profile, capped at 20",
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE / "real_grid.py", SS.CACHE, FAKE / "sim_spans.py"]},
        "output_sha256": hashlib.sha256((HERE / "real_grid.tsv").read_bytes()).hexdigest()}, indent=2))
    pd.set_option("display.width", 220)
    show = out[["target", "spec", "length_adjustment", "estimate", "ci_low", "ci_high",
                "length_profile_reference", "excess_over_reference", "excess_ci_low", "excess_ci_high"]]
    print(show.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
