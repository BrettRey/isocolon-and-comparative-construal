"""Whole-history lineages for the revision study (README.md, "Whole-history change").

Within an article, rewording k continues rewording j (the latest earlier one) when k's before-text
hash equals j's after-text hash. A kept unit pair in k continues the kept pair in j whose after-side
marker sits at k's before-side marker position, with the same group. Each chain of linked pairs is
a lineage: first before-score, last after-score.
Usage: python3 lineage.py PAIRS_DIR   (writes PAIRS_DIR/lineages.tsv.gz)
"""
from __future__ import annotations

import csv
import gzip
import sys
from pathlib import Path

COLS = ["part", "page_id", "group", "weight", "steps", "level_first", "level_last", "any_touch_nonbot",
        "isocolon_score_first", "isocolon_score_last"]


def main():
    d = Path(sys.argv[1])
    out = gzip.open(d / "lineages.tsv.gz", "wt", encoding="utf-8", newline="")
    w = csv.DictWriter(out, fieldnames=COLS, delimiter="\t")
    w.writeheader()
    for f in sorted(d.glob("part-*.pairs.tsv.gz")):
        part = f.name.split(".")[0]
        rows = list(csv.DictReader(gzip.open(f, "rt", encoding="utf-8"), delimiter="\t"))
        recs = {}
        for r in rows:
            recs.setdefault(int(r["rec"]), (r["page_id"], r["hb"], r["ha"]))
        pred, last_by_ha = {}, {}
        for k in sorted(recs):
            page, hb, ha = recs[k]
            j = last_by_ha.get((page, hb))
            if j is not None:
                pred[k] = j
            last_by_ha[(page, ha)] = k
        kept = [r for r in rows if r["status"] == "kept"]
        by_after = {(int(r["rec"]), r["marker_id_a"], r["group_b"]): i for i, r in enumerate(kept)}
        prev, succ = {}, {}
        for i, r in enumerate(kept):
            j = pred.get(int(r["rec"]))
            if j is None:
                continue
            y = by_after.get((j, r["marker_id_b"], r["group_b"]))
            if y is not None and y not in succ:
                prev[i], succ[y] = y, i
        for i, r in enumerate(kept):
            if i in prev:
                continue
            chain = [i]
            while chain[-1] in succ:
                chain.append(succ[chain[-1]])
            first, last = kept[chain[0]], kept[chain[-1]]
            touch = any((kept[c]["touch_u1"] == "1" or kept[c]["touch_u2"] == "1") and kept[c]["bot"] == "0" for c in chain)
            w.writerow({"part": part, "page_id": first["page_id"], "group": first["group_b"], "weight": first["weight"],
                        "steps": len(chain), "level_first": first["level_b"], "level_last": last["level_a"],
                        "any_touch_nonbot": int(touch), "isocolon_score_first": first["isocolon_score_b"],
                        "isocolon_score_last": last["isocolon_score_a"]})
    out.close()


if __name__ == "__main__":
    main()
