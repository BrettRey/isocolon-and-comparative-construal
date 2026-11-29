#!/usr/bin/env python3
"""Build the extension pool for the model raters (DECISIONS 2026-11-27; PROTOCOL.md section 10).

Every non-Reddit GUM/GENTLE pair outside the 200 and the 40 calibration pairs, built exactly as
the round-2 passages are (rater_app/build_round2.Context: the covering sentences, one sentence
before and after, the units marked). Order, as section 10 sets it:
  1. the remaining adversative-antithesis pairs;
  2. adversative-contrast and adversative-concession;
  3. everything else.
Shuffled within each tier (seed 20261127). Pairs whose units can't be located are skipped.

The pair list comes from the scores file, because that's where the pair inventory lives. Only
identity, genre and label columns are read from it; no score column is read, kept or printed.
The 200 are excluded by matching the round-2 page's own items (doc and unit texts), not the
round-2 key, which this script never opens.

Writes, under rater_app/responses/llm-extension/ (ignored by git):
  extension_items.json   items in the round-2 page's shape (id, genre, before, core, after, u1, u2)
                         plus doc and collection, which the model routes drop
  extension_key.tsv      id, tier, doc, unit token ranges, label; not read before JOIN_ALLOWED
  manifest.json

  python3 analysis/llm-coding-2026-11-27/build_extension.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "rater_app"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_round2 as b2  # noqa: E402
import run_panel as rp  # noqa: E402

SEED = 20261127
KEEP = ("source_file", "doc", "collection", "genre", "orig_label", "unit1_toks", "unit2_toks", "unit1_text", "unit2_text")
OUT = ROOT / "rater_app/responses/llm-extension"


def tier(label: str) -> int:
    if label == "adversative-antithesis":
        return 1
    if label in ("adversative-contrast", "adversative-concession"):
        return 2
    return 3


def main() -> None:
    with b2.SCORES.open(encoding="utf-8") as f:
        rows = [{k: r[k] for k in KEEP} for r in csv.DictReader(f, delimiter="\t")]
    cal = {(r["doc"], b2.norm(r["unit1_text"]), b2.norm(r["unit2_text"]))
           for r in csv.DictReader(b2.CALIBRATION.open(encoding="utf-8"), delimiter="\t")}
    m = re.search(r"const DATA = (\{.*?\});\s*\n", b2.PAGE.read_text(encoding="utf-8"), re.S)
    page = json.loads(m.group(1))["items"]
    r2 = {(it["doc"], b2.norm(it["u1"]), b2.norm(it["u2"])) for it in page}
    assert len(r2) == 200, len(r2)

    usable = [r for r in rows if "_reddit_" not in r["doc"]
              and (r["doc"], b2.norm(r["unit1_text"]), b2.norm(r["unit2_text"])) not in cal]
    rng = random.Random(SEED)
    tiers = {t: [r for r in usable if tier(r["orig_label"]) == t] for t in (1, 2, 3)}
    for t in tiers.values():
        rng.shuffle(t)

    ctx = b2.Context()
    items, key, skipped, in_200 = [], [], Counter(), 0
    for t in (1, 2, 3):
        for r in tiers[t]:
            it = ctx.item(r)
            if not it:
                skipped[t] += 1
                continue
            if (it["doc"], b2.norm(it["u1"]), b2.norm(it["u2"])) in r2:
                in_200 += 1
                continue
            iid = f"EX-{len(items) + 1:05d}"
            items.append({"id": iid, **it})
            key.append({"item_id": iid, "tier": t, "doc": r["doc"], "unit1_toks": r["unit1_toks"],
                        "unit2_toks": r["unit2_toks"], "orig_label": r["orig_label"]})

    OUT.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"round": "extension", "items": items}, ensure_ascii=False)
    (OUT / "extension_items.json").write_text(payload, encoding="utf-8")
    with (OUT / "extension_key.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0]), delimiter="\t")
        w.writeheader()
        w.writerows(key)
    hits = sum(bool(rp.banned_hits(json.dumps({k: it[k] for k in ("before", "core", "after", "u1", "u2")})))
               for it in items)
    m = {"seed": SEED, "items": len(items), "by_tier": Counter(k["tier"] for k in key),
         "skipped_unlocatable_by_tier": skipped, "dropped_as_in_the_200": in_200,
         "pool_by_tier": {t: len(v) for t, v in tiers.items()},
         "items_with_banned_word_in_text": hits,
         "items_sha256": hashlib.sha256(payload.encode()).hexdigest()}
    (OUT / "manifest.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
