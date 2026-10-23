#!/usr/bin/env python3
"""Build the round-2 opposition coding page (DECISIONS 2026-10-22).

Sample: 130 adversative-antithesis pairs from the 318 not used in calibration, drawn by
balance quintile, plus 70 unlabelled controls (25 adversative-contrast, 25
adversative-concession, 20 from other relations outside the broad target family). Four
batches of 50, each with the same mix: antithesis pairs spread evenly over the balance
quintiles, then shuffled within the batch. One fixed order for every coder. Reddit
documents are excluded (the corpus doesn't redistribute them), as are pairs whose
highlighted units can't be located in their context.

Writes rater_app/round2_coding.html (no labels, no hypothesis) and the private key
rater_app/responses/round2_key.tsv (ignored by git). Context extraction reuses the round-1
builder's helpers without changing them.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_antithesis_coding_app import (  # noqa: E402
    DISRPT,
    clean_text,
    is_redacted,
    read_conllu_sentences,
    read_rels,
    segment_context,
    span_bounds,
)

SEED = 20261022
SCORES = ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv"
CALIBRATION = ROOT / "rater_app/antithesis_items.tsv"
TEMPLATE = ROOT / "rater_app/round2_template.html"
PAGE = ROOT / "rater_app/round2_coding.html"
KEY = ROOT / "rater_app/responses/round2_key.tsv"
BROAD = {"adversative-antithesis", "adversative-contrast", "joint-disjunction", "joint-list"}
# per batch: (antithesis, contrast, concession, other); totals 130, 25, 25, 20
PLAN = [(33, 6, 6, 5), (32, 7, 6, 5), (33, 6, 6, 5), (32, 6, 7, 5)]


def norm(s: str) -> str:
    return " ".join(str(s).split())


class Context:
    def __init__(self):
        self.rels, self.sents = {}, {}

    def item(self, row: dict) -> dict | None:
        rels_file = row["source_file"]
        conllu_file = rels_file.replace(".rels", ".conllu")
        if rels_file not in self.rels:
            self.rels[rels_file] = read_rels(DISRPT / rels_file)
            self.sents[conllu_file] = read_conllu_sentences(DISRPT / conllu_file)
        rel = self.rels[rels_file].get((row["doc"], row["unit1_toks"], row["unit2_toks"]))
        if not rel:
            return None
        u1, u2 = clean_text(rel["u1_raw"]), clean_text(rel["u2_raw"])
        if is_redacted(u1 + u2):
            return None
        doc_sents = self.sents[conllu_file].get(row["doc"], [])
        lo = min(span_bounds(row["unit1_toks"])[0], span_bounds(row["unit2_toks"])[0])
        hi = max(span_bounds(row["unit1_toks"])[1], span_bounds(row["unit2_toks"])[1])
        covering = [i for i, s in enumerate(doc_sents) if s["end"] >= lo and s["start"] <= hi]
        if not covering:
            return None
        first, last = covering[0], covering[-1]

        def label(s):
            return f"{s['speaker']}: " if s["speaker"] else ""

        core_text = " ".join(f"{label(s)}{s['text']}" for s in doc_sents[first:last + 1])
        runs, found = segment_context(core_text, u1, u2)
        if not found:
            return None
        before = " ".join(f"{label(s)}{s['text']}" for s in doc_sents[max(0, first - 1):first])
        after = " ".join(f"{label(s)}{s['text']}" for s in doc_sents[last + 1:last + 2])
        if is_redacted(core_text):
            return None
        return {"doc": row["doc"], "genre": row["genre"], "collection": row["collection"],
                "u1": u1, "u2": u2, "before": before, "core": runs, "after": after}


def main():
    rng = random.Random(SEED)
    rows = list(csv.DictReader(SCORES.open(encoding="utf-8"), delimiter="\t"))
    cal = {(r["doc"], norm(r["unit1_text"]), norm(r["unit2_text"]))
           for r in csv.DictReader(CALIBRATION.open(encoding="utf-8"), delimiter="\t")}
    usable = [r for r in rows if "_reddit_" not in r["doc"]]

    aa = [r for r in usable if r["orig_label"] == "adversative-antithesis"
          and (r["doc"], norm(r["unit1_text"]), norm(r["unit2_text"])) not in cal]
    aa.sort(key=lambda r: float(r["isocolon_score"]))
    n = len(aa)
    quint = [aa[q * n // 5:(q + 1) * n // 5] for q in range(5)]
    for q in quint:
        rng.shuffle(q)
    pools = {
        "contrast": [r for r in usable if r["orig_label"] == "adversative-contrast"],
        "concession": [r for r in usable if r["orig_label"] == "adversative-concession"],
        "other": [r for r in usable if r["orig_label"] not in BROAD and not r["orig_label"].startswith("adversative")],
    }
    for p in pools.values():
        rng.shuffle(p)

    ctx = Context()
    cursor = {k: 0 for k in pools}
    qcursor = [0] * 5
    skipped = 0

    def take_from(pool_rows, pos):
        nonlocal skipped
        while pos < len(pool_rows):
            r = pool_rows[pos]
            pos += 1
            it = ctx.item(r)
            if it:
                return r, it, pos
            skipped += 1
        raise SystemExit("pool exhausted")

    items, key = [], []
    for b, (n_aa, n_con, n_cnc, n_oth) in enumerate(PLAN):
        batch = []
        order = list(range(5))
        for j in range(n_aa):
            q = order[(j + b) % 5]  # spread over quintiles, rotating the start each batch
            r, it, qcursor[q] = take_from(quint[q], qcursor[q])
            batch.append((r, it, f"antithesis_q{q + 1}"))
        for name, k in (("contrast", n_con), ("concession", n_cnc), ("other", n_oth)):
            for _ in range(k):
                r, it, cursor[name] = take_from(pools[name], cursor[name])
                batch.append((r, it, name))
        rng.shuffle(batch)
        for r, it, stratum in batch:
            item_id = f"R2-{len(items) + 1:03d}"
            items.append({"id": item_id, **it})
            key.append({"item_id": item_id, "batch": b + 1, "doc": r["doc"], "unit1_toks": r["unit1_toks"],
                        "unit2_toks": r["unit2_toks"], "orig_label": r["orig_label"], "stratum": stratum,
                        "balance": r["isocolon_score"]})

    payload = json.dumps({"round": "round2", "items": items}, ensure_ascii=False)
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/", payload.replace("</", "<\\/"))
    PAGE.write_text(page, encoding="utf-8")
    KEY.parent.mkdir(exist_ok=True)
    with KEY.open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(key[0]), delimiter="\t")
        w.writeheader()
        w.writerows(key)
    from collections import Counter
    print(json.dumps({"items": len(items), "antithesis_pool": n, "skipped_unlocatable": skipped,
                      "by_stratum": Counter(k["stratum"] for k in key),
                      "page_bytes": len(page.encode("utf-8"))}, indent=1))


if __name__ == "__main__":
    main()
