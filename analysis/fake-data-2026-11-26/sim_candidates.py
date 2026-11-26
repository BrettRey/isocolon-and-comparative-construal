"""Fake-data stage 2: candidate simulated terms, written as codes and scored by the real scorer.

For each round-2 pair, name opposed terms in the stage 1 styles (word, short, long, whole;
sim_terms.choose) and in two linking-only styles, and write them as a codes table in the
clean-file format (coder "cand", with style and variant as extra columns). The table then
goes through analysis/coded-sample-2026-11-26/score_terms.py, the scorer the real codes will
use, so the simulated spans come from the same code path.

  link       one term is a word from term_spans.FRAME_EDGE (*not*, *but*, *rather than*, ...),
             the other a content word in the other unit: linking-only under both definitions
  link_wide  one term is a preposition or subordinator outside FRAME_EDGE (*with*, *by*, ...):
             linking-only under the wide definition only

Linking-only terms are planted only on pairs other than R2-008, R2-049, R2-187 and R2-188,
the pairs where real linking-only terms occur, so no real term meets its own item's scores.
No round-2 codes are read.

Run from the project root:
  python3 analysis/fake-data-2026-11-26/sim_candidates.py
  python3 analysis/coded-sample-2026-11-26/score_terms.py \
      analysis/fake-data-2026-11-26/cache/candidates.tsv analysis/fake-data-2026-11-26/cache/scored \
      --keep style,variant
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "analysis" / "coded-sample-2026-10-23"))
sys.path.insert(0, str(ROOT / "analysis" / "fake-data-2026-10-22"))
import spanlib  # noqa: E402
import term_spans as ts  # noqa: E402
from score_gum_isocolon import span_numbers  # noqa: E402
from sim_terms import CONTENT, K, choose  # noqa: E402

REAL_LINKING = {"R2-008", "R2-049", "R2-187", "R2-188"}
WIDE_ONLY_UPOS = {"ADP", "SCONJ", "CCONJ"}
N_LINK = 3
COLUMNS = ["coder", "batch", "item_id", "opposition", "term_1", "term_2", "location", "opposites_alone",
           "use", "classical_antithesis", "notes", "coded_at", "negation_flag", "source_file"]
OUT = HERE / "cache" / "candidates.tsv"


def link_terms(style, u1, u2, t, rng):
    """A linking-only term in one unit and a content word in the other, or None."""
    opts = []
    for side, ids, other in (("u1", u1, u2), ("u2", u2, u1)):
        words = [i for i in ids if i in t and t[i]["upos"] != "PUNCT"]
        content = [i for i in other if i in t and t[i]["upos"] in CONTENT]
        if not content:
            continue
        for k, i in enumerate(words):
            f = ts.norm(t[i]["form"])
            if style == "link" and f in ts.FRAME_EDGE:
                nxt = ts.norm(t[words[k + 1]]["form"]) if k + 1 < len(words) else ""
                term = f"{t[i]['form']} {t[words[k + 1]]['form']}" if f == "rather" and nxt == "than" else t[i]["form"]
                opts.append((side, term, content))
            elif style == "link_wide" and t[i]["upos"] in WIDE_ONLY_UPOS and f not in ts.FRAME_EDGE:
                opts.append((side, t[i]["form"], content))
    if not opts:
        return None
    side, term, content = rng.choice(opts)
    other = t[rng.choice(content)]["form"]
    return (term, other) if side == "u1" else (other, term)


def main():
    key = list(csv.DictReader(open(ROOT / "rater_app/responses/round2_key.tsv", encoding="utf-8"), delimiter="\t"))
    cache, rows = {}, []
    for r in key:
        d = r["doc"]
        if d not in cache:
            cache[d] = spanlib.parse_doc(d)
        t = cache[d]
        u1, u2 = span_numbers(r["unit1_toks"]), span_numbers(r["unit2_toks"])
        styles = dict(K)
        if r["item_id"] not in REAL_LINKING:
            styles.update({"link": N_LINK, "link_wide": N_LINK})
        for style, k in styles.items():
            seen = set()
            for v in range(k):
                rng = spanlib.stable_rng("sim_candidates", r["item_id"], style, v)
                terms = (link_terms(style, u1, u2, t, rng) if style.startswith("link")
                         else choose(style, u1, u2, t, rng))
                if terms is None or (style.startswith("link") and terms in seen):
                    continue
                seen.add(terms)
                row = {c: "" for c in COLUMNS}
                row.update(coder="cand", batch=r["batch"], item_id=r["item_id"], opposition="yes",
                           term_1=terms[0], term_2=terms[1], style=style, variant=v)
                rows.append(row)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=COLUMNS + ["style", "variant"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), "candidate codes;", dict(Counter(x["style"] for x in rows)))


if __name__ == "__main__":
    main()
