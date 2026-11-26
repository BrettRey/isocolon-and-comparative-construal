"""Fake-data step 1 (DECISIONS 2026-11-26, item 5): simulated term naming on the real round-2 pairs.

For each of the 200 round-2 pairs, name opposed terms in the styles the two coders used and
score the spans with the registered span rule (analysis/coded-sample-2026-10-23/term_spans.py).
No round-2 codes are read: the terms are chosen here, at random, from the pair's own words.

Styles (one or more seeded variants each):
  word   one content word in each unit, the same part of speech where possible
         (how both coders named most "opposites on their own")
  short  a 2-3-word window around a content word in each unit (Cathal's usual "only here" terms)
  long   a 6-8-word window in each unit, or the whole unit if shorter
  whole  each whole unit (Rency's usual "only here" terms: 65 of 70 marked "whole")

Reads rater_app/responses/round2_key.tsv for doc, units and the construction marker; writes
cache/terms.tsv. Run from the project root: python3 analysis/fake-data-2026-11-26/sim_terms.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis" / "coded-sample-2026-10-23"))
sys.path.insert(0, str(ROOT / "analysis" / "fake-data-2026-10-22"))
import spanlib  # noqa: E402
from score_gum_isocolon import span_numbers  # noqa: E402
from term_spans import score_item  # noqa: E402

CONTENT = {"NOUN", "PROPN", "VERB", "ADJ", "ADV", "NUM"}
WORD_UPOS = {"NOUN", "PROPN", "VERB", "ADJ", "ADV", "NUM", "PRON", "DET", "AUX", "PART"}
K = {"word": 6, "short": 6, "long": 4, "whole": 1}
OUT = Path(__file__).resolve().parent / "cache" / "terms.tsv"


def frame_type(ids, t):
    low = [t[i]["lemma"].lower() for i in ids if i in t]
    if "instead" in low or any(low[i] == "rather" and i + 1 < len(low) and low[i + 1] == "than"
                               for i in range(len(low))):
        return "instead_rather"
    if "than" in low:
        return "than"
    if any(l in ("not", "n't", "never", "no") for l in low):
        return "negation"
    return "none"


def words(ids, t):
    return [i for i in ids if i in t and t[i]["upos"] in WORD_UPOS]


def window(ids, centre, size, t):
    w = words(ids, t)
    if not w:
        return []
    k = w.index(centre) if centre in w else 0
    start = max(0, min(k - size // 2, len(w) - size))
    return w[start:start + size]


def text(ids, t):
    return " ".join(t[i]["form"] for i in ids)


def choose(style, u1, u2, t, rng):
    c1 = [i for i in u1 if i in t and t[i]["upos"] in CONTENT]
    c2 = [i for i in u2 if i in t and t[i]["upos"] in CONTENT]
    if not c1 or not c2:
        return None
    if style == "whole":
        return text([i for i in u1 if i in t], t), text([i for i in u2 if i in t], t)
    a = rng.choice(c1)
    same = [i for i in c2 if t[i]["upos"] == t[a]["upos"]]
    b = rng.choice(same or c2)
    if style == "word":
        return t[a]["form"], t[b]["form"]
    if style == "short":
        n1, n2 = rng.choice((2, 3)), rng.choice((2, 3))
        return text(window(u1, a, n1, t), t), text(window(u2, b, n2, t), t)
    if style == "long":
        n1, n2 = rng.randint(6, 8), rng.randint(6, 8)
        return text(window(u1, a, n1, t), t), text(window(u2, b, n2, t), t)
    raise ValueError(style)


def main():
    key = list(csv.DictReader(open(ROOT / "rater_app/responses/round2_key.tsv", encoding="utf-8"), delimiter="\t"))
    cache, rows = {}, []
    for r in key:
        d = r["doc"]
        if d not in cache:
            cache[d] = spanlib.parse_doc(d)
        t = cache[d]
        u1, u2 = span_numbers(r["unit1_toks"]), span_numbers(r["unit2_toks"])
        frame = frame_type(sorted(set(u1) | set(u2)), t)
        genre = d.split("_")[1] if "_" in d else "NA"
        for style, k in K.items():
            for v in range(k):
                rng = spanlib.stable_rng("sim_terms", r["item_id"], style, v)
                terms = choose(style, u1, u2, t, rng)
                if terms is None:
                    continue
                s = score_item(d, r["unit1_toks"], r["unit2_toks"], terms[0], terms[1], tokens=t)
                row = {"item_id": r["item_id"], "batch": r["batch"], "doc": d, "genre": genre,
                       "frame": frame, "style": style, "variant": v, "term_1": terms[0], "term_2": terms[1],
                       "match_1": s["match_1"], "match_2": s["match_2"], "flags": s.get("flags", "")}
                for lvl in ("unit", "clause", "phrase"):
                    for m in ("composite", "length", "syntax", "lexical"):
                        val = s.get(f"{lvl}_{m}")
                        row[f"{lvl}_{m}"] = "" if val is None else f"{val:.4f}"
                for lvl in ("clause", "phrase"):
                    a, b = s.get(f"{lvl}_1_text", ""), s.get(f"{lvl}_2_text", "")
                    row[f"{lvl}_words"] = (len(a.split()) + len(b.split())) / 2 if a or b else ""
                row["unit_words"] = (len(u1) + len(u2)) / 2
                rows.append(row)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    unmatched = sum(1 for x in rows if x["flags"] == "unmatched")
    print(f"{len(rows)} rows for {len({x['item_id'] for x in rows})} items; unmatched {unmatched}")
    for st in K:
        sub = [x for x in rows if x["style"] == st]
        um = sum(1 for x in sub if x["flags"] == "unmatched")
        print(f"  {st:6s} rows {len(sub):4d}  unmatched {um}")


if __name__ == "__main__":
    main()
