"""Exploratory follow-ups to the revision study (README.md, "After the results"; Brett, 2026-11-29: "yes to both").

1. Edit size: plain change and contrasts within bands of the rewording's similarity ratio, and for edits that
   touched both units against one.
2. Comparison within bins of starting balance (0.05 wide), common support of >= 10 rows per group, weighted by
   the pooled distribution of primary rows; also on the noise-floor pairs.
3. Components: plain change in length, syntax and shared-words scores.
Intervals: cluster bootstrap over articles, 1,000 resamples, seed 20261129, stage-1 weights.
Usage: python3 followup.py PAIRS_DIR OUT_DIR
"""
from __future__ import annotations

import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

B, SEED = 1000, 20261129
CONTRASTS = [("adversative", "list"), ("adversative", "disjunction"), ("contrast", "concession"),
             ("concession", "non_target"), ("narrow_target", "non_target")]
POOL = {"adversative": ["adversative"], "list": ["list"], "disjunction": ["disjunction"], "contrast": ["contrast"],
        "concession": ["concession"], "non_target": ["cause", "temporal", "condition"],
        "narrow_target": ["adversative", "contrast"]}
RATIO_BANDS = [(0.60, 0.80), (0.80, 0.90), (0.90, 0.95), (0.95, 0.995)]


def load(pairs_dir):
    cols = ["page_id", "status", "level_b", "level_a", "bot", "touch_u1", "touch_u2", "ratio", "weight", "group_b",
            "isocolon_score_b", "isocolon_score_a", "length_score_b", "length_score_a", "syntax_score_b",
            "syntax_score_a", "lexical_score_b", "lexical_score_a"]
    frames = []
    for f in sorted(glob.glob(str(Path(pairs_dir) / "part-*.pairs.tsv.gz"))):
        d = pd.read_csv(f, sep="\t", usecols=cols, dtype=str, keep_default_na=False)
        d = d[(d.status == "kept") & (d.level_b == "clausal") & (d.level_a == "clausal") & (d.bot == "0")]
        d["page"] = Path(f).name[:7] + ":" + d.page_id
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    for c in cols[7:8] + cols[8:9] + cols[10:]:
        d[c] = pd.to_numeric(d[c])
    d["touched"] = (d.touch_u1 == "1") | (d.touch_u2 == "1")
    d["both"] = (d.touch_u1 == "1") & (d.touch_u2 == "1")
    for k in ("isocolon_score", "length_score", "syntax_score", "lexical_score"):
        d["d_" + k] = d[k + "_a"] - d[k + "_b"]
    return d


class Boot:
    """Weighted sums per article, resampled by article."""

    def __init__(self, d):
        self.pages, self.idx = np.unique(d.page.values, return_inverse=True)
        rng = np.random.default_rng(SEED)
        self.counts = np.stack([np.bincount(rng.integers(0, len(self.pages), len(self.pages)), minlength=len(self.pages))
                                for _ in range(B)]).astype(np.float32)   # B x P resample multiplicities

    def sums(self, d, mask, value):
        """Point and bootstrap weighted sums of `value` and of the weights over rows in `mask`."""
        m = mask.values if hasattr(mask, "values") else mask
        w = d.weight.values * m
        sv = np.bincount(self.idx, weights=w * np.nan_to_num(d[value].values), minlength=len(self.pages))
        sw = np.bincount(self.idx, weights=w, minlength=len(self.pages))
        return (sv.sum(), sw.sum()), ((self.counts @ sv.astype(np.float32)).astype(np.float64),
                                      (self.counts @ sw.astype(np.float32)).astype(np.float64))


def mean_ci(point, boot):
    (v, w), (bv, bw) = point, boot
    with np.errstate(invalid="ignore", divide="ignore"):
        est, reps = v / w, bv / bw
    return est, reps


def summarise(est, reps):
    lo, hi = np.nanpercentile(reps, [2.5, 97.5])
    return est, lo, hi


def plain_table(d, boot, base_mask, value, tag):
    rows, reps_by = [], {}
    for lab, groups in POOL.items():
        m = base_mask & d.group_b.isin(groups)
        if m.sum() == 0:
            continue
        p, b = boot.sums(d, m, value)
        est, reps = mean_ci(p, b)
        reps_by[lab] = (est, reps)
        e, lo, hi = summarise(est, reps)
        rows.append(dict(subset=tag, measure=value, label=lab, n=int(m.sum()), estimate=e, lo=lo, hi=hi, kind="group"))
    for a, bb in CONTRASTS:
        if a in reps_by and bb in reps_by:
            e, lo, hi = summarise(reps_by[a][0] - reps_by[bb][0], reps_by[a][1] - reps_by[bb][1])
            rows.append(dict(subset=tag, measure=value, label=f"{a} - {bb}", n=np.nan, estimate=e, lo=lo, hi=hi, kind="contrast"))
    return rows


def binned(d, boot, base_mask, tag, width=0.05, min_rows=10):
    bins = np.floor(d.isocolon_score_b.values / width).astype(int)
    out = []
    for a, b in CONTRASTS:
        ma, mb = base_mask & d.group_b.isin(POOL[a]), base_mask & d.group_b.isin(POOL[b])
        common = [k for k in np.unique(bins[base_mask.values])
                  if (ma.values & (bins == k)).sum() >= min_rows and (mb.values & (bins == k)).sum() >= min_rows]
        # pooled weight of each common bin among all primary rows of this subset
        pw = np.array([d.weight.values[base_mask.values & (bins == k)].sum() for k in common])
        pw = pw / pw.sum()
        est, reps = 0.0, np.zeros(B)
        for k, wk in zip(common, pw):
            ea, ra = mean_ci(*boot.sums(d, ma & (bins == k), "d_isocolon_score"))
            eb, rb = mean_ci(*boot.sums(d, mb & (bins == k), "d_isocolon_score"))
            est += wk * (ea - eb)
            reps += wk * np.nan_to_num(ra - rb)
        e, lo, hi = summarise(est, reps)
        out.append(dict(subset=tag, contrast=f"{a} - {b}", bins_used=len(common), share_of_rows_in_bins=None,
                        estimate=e, lo=lo, hi=hi))
    return out


def main():
    pairs_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    d = load(pairs_dir)
    boot = Boot(d)
    prim, noise = d.touched, ~d.touched
    rows = plain_table(d, boot, prim, "d_isocolon_score", "all primary")
    for lo_r, hi_r in RATIO_BANDS:
        m = prim & (d.ratio >= lo_r) & (d.ratio < hi_r)
        rows += plain_table(d, boot, m, "d_isocolon_score", f"ratio {lo_r:.2f}-{hi_r:.3g}")
    rows += plain_table(d, boot, prim & d.both, "d_isocolon_score", "both units touched")
    rows += plain_table(d, boot, prim & ~d.both, "d_isocolon_score", "one unit touched")
    pd.DataFrame(rows).to_csv(out / "edit_size.tsv", sep="\t", index=False)
    comp = []
    for k in ("d_length_score", "d_syntax_score", "d_lexical_score"):
        comp += plain_table(d, boot, prim, k, "all primary")
    pd.DataFrame(comp).to_csv(out / "components.tsv", sep="\t", index=False)
    bn = binned(d, boot, prim, "primary") + binned(d, boot, noise, "noise floor")
    pd.DataFrame(bn).drop(columns=["share_of_rows_in_bins"]).to_csv(out / "binned.tsv", sep="\t", index=False)
    band_n = {f"{lo_r:.2f}-{hi_r:.3g}": int((prim & (d.ratio >= lo_r) & (d.ratio < hi_r)).sum()) for lo_r, hi_r in RATIO_BANDS}
    (out / "counts.txt").write_text(f"primary rows {int(prim.sum())}; noise rows {int(noise.sum())}; articles {len(boot.pages)}\n"
                                    f"ratio bands: {band_n}\nboth units touched: {int((prim & d.both).sum())}\n")
    print((out / "counts.txt").read_text())


if __name__ == "__main__":
    main()
