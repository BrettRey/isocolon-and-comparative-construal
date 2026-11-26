"""Score a table of round-2 codes on whole units and on spans around the named terms.

The one scoring step of the coded-sample analysis (DECISIONS 2026-11-26, item 5). The
fake-data run sends its simulated codes through this script, and the real codes go
through it after the abstract is submitted, so both use the same code.

Input: a codes table in the clean-file format written by scripts/ingest_round2_codes.py
(coder, batch, item_id, opposition, term_1, term_2, location, opposites_alone, use,
classical_antithesis, notes, coded_at, negation_flag, source_file). Extra columns are
passed through to the spans table.

Outputs:
  pairs.tsv  one row per round-2 pair: doc, genre, batch, corpus label and stratum,
             construction marker, whole-unit scores, unit word counts. Doesn't use the codes.
  spans.tsv  one row per coder x item x linking rule, for items coded as an opposition:
             clause and phrase scores around the named terms (the 2026-10-23 span rule,
             analysis/coded-sample-2026-10-23/term_spans.py), span word counts, match status.

Linking-only terms (DECISIONS 2026-11-26, item 1). A term is linking-only when every word
is in term_spans.FRAME_EDGE (narrow), or, under the wide definition, when every matched
token is in FRAME_EDGE or has a part of speech in spanlib.TRIM_UPOS (ADP, CCONJ, SCONJ,
PUNCT). For items with no linking-only term every rule gives the same row. Rules:
  A  no local span (clause and phrase scores missing; unit scores stay)    [primary rule]
  B  the linking-only side takes its whole unit
  C  the code as it stood
  E  the linking-only term moves up to the word it attaches to in the parse
  Awide, Ewide  A and E under the wide definition

GUARD. Point (g) of the 2026-11-22 entry: codes aren't joined with labels or scores until
the abstract has been submitted. The script refuses real codes (any file under
rater_app/responses/, or any coder id CT or RL) unless JOIN_ALLOWED exists beside it.
Only Brett creates that file, after submission.

Run from the project root:
  python3 analysis/coded-sample-2026-11-26/score_terms.py CODES.tsv OUTDIR [--keep col,col]
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "analysis" / "coded-sample-2026-10-23"))
sys.path.insert(0, str(ROOT / "analysis" / "fake-data-2026-10-22"))
import spanlib  # noqa: E402
import term_spans as ts  # noqa: E402
from score_gum_isocolon import span_numbers  # noqa: E402

KEY = ROOT / "rater_app" / "responses" / "round2_key.tsv"
GUARD = HERE / "JOIN_ALLOWED"
REAL_ROOT = ROOT / "rater_app" / "responses"
REAL_CODERS = {"CT", "RL"}
RULES = ("A", "B", "C", "E", "Awide", "Ewide")
MEASURES = ("composite", "length", "syntax", "lexical")


def guard(path: Path, rows: list[dict] | None = None) -> None:
    """Called once on the path before the file is read, and again on its coder ids."""
    real = REAL_ROOT in path.resolve().parents or any(r.get("coder") in REAL_CODERS for r in rows or [])
    if real and not GUARD.exists():
        sys.exit(f"refused: {path} holds real round-2 codes, and {GUARD.name} doesn't exist. "
                 "Codes aren't joined with scores before the abstract is submitted "
                 "(DECISIONS 2026-11-22, point g).")


def frame_type(ids, t) -> str:
    """Construction marker, as in analysis/fake-data-2026-10-22/build_v4_pool.py."""
    low = [t[i]["lemma"].lower() for i in ids if i in t]
    if "instead" in low or any(low[i] == "rather" and i + 1 < len(low) and low[i + 1] == "than"
                               for i in range(len(low))):
        return "instead_rather"
    if "than" in low:
        return "than"
    if any(w in ("not", "n't", "never", "no") for w in low):
        return "negation"
    return "none"


def linking_only(term: str, match: list[int], tokens, wide: bool) -> bool:
    words = ts.tokenize_term(term)
    if not words:
        return False
    if all(w in ts.FRAME_EDGE for w in words):
        return True
    if wide and match:
        return all(ts.norm(tokens[i]["form"]) in ts.FRAME_EDGE or tokens[i]["upos"] in spanlib.TRIM_UPOS
                   for i in match)
    return False


def n_words(ids, tokens) -> int:
    return len(ts.unit_words(ids, tokens))


def score_matches(ma, ua, mb, ub, units, tokens) -> dict:
    """The scoring half of term_spans.score_item, from token matches."""
    sa, sb = ts.spans_for(ma, units[ua], tokens), ts.spans_for(mb, units[ub], tokens)
    flags = []
    if ua == ub:
        flags.append("same unit")
    if sa["clause"] & sb["clause"]:
        flags.append("clause spans overlap")
    if n_words(sa["phrase"], tokens) <= 1 and n_words(sb["phrase"], tokens) <= 1:
        flags.append("bare terms at phrase level")
    out = {"flags": "; ".join(flags)}
    for level in ("clause", "phrase"):
        s = spanlib.score(spanlib.features(sa[level], tokens), spanlib.features(sb[level], tokens))
        out.update({f"{level}_{k}": v for k, v in zip(MEASURES, s)})
        out[f"{level}_words"] = (n_words(sa[level], tokens) + n_words(sb[level], tokens)) / 2
    return out


def head_move(match, unit, tokens):
    h = ts.head_of(match, tokens)
    up = tokens[h]["head"]
    if up is not None and up in unit and up not in match and tokens[up]["upos"] != "PUNCT":
        return [up]
    return None


def pairs_table(key, cache):
    out = []
    for r in key:
        t = cache[r["doc"]]
        u1, u2 = span_numbers(r["unit1_toks"]), span_numbers(r["unit2_toks"])
        whole = spanlib.score(spanlib.features(u1, t), spanlib.features(u2, t))
        w1, w2 = n_words(u1, t), n_words(u2, t)
        row = {"item_id": r["item_id"], "batch": r["batch"], "doc": r["doc"],
               "genre": r["doc"].split("_")[1] if "_" in r["doc"] else "NA",
               "orig_label": r["orig_label"], "stratum": r["stratum"],
               "frame": frame_type(sorted(set(u1) | set(u2)), t),
               "unit_words_1": w1, "unit_words_2": w2, "unit_words": (w1 + w2) / 2}
        row.update({f"unit_{k}": f"{v:.4f}" for k, v in zip(MEASURES, whole)})
        out.append(row)
    return out


def spans_rows(code, k, cache, keep):
    t = cache[k["doc"]]
    u1, u2 = span_numbers(k["unit1_toks"]), span_numbers(k["unit2_toks"])
    units = {"u1": set(u1), "u2": set(u2)}
    t1, t2 = code.get("term_1", ""), code.get("term_2", "")
    (ua, ma, how_a), (ub, mb, how_b) = ts.place_terms(t1, t2, u1, u2, t)
    base = {"coder": code["coder"], "item_id": code["item_id"], "match_1": how_a, "match_2": how_b}
    base.update({c: code.get(c, "") for c in keep})
    if "empty" in (how_a, how_b):
        status = "one term"
    elif not (ma and mb):
        status = "unmatched"
    else:
        status = "scored"
    link = {w: (linking_only(t1, ma, t, w), linking_only(t2, mb, t, w)) for w in (False, True)}
    base["link_narrow"] = int(any(link[False]))
    base["link_wide"] = int(any(link[True]))
    out = []
    coded = None
    if status == "scored":
        s = ts.score_item(k["doc"], k["unit1_toks"], k["unit2_toks"], t1, t2, tokens=t)
        coded = score_matches(ma, ua, mb, ub, units, t)
        for lv in ("clause", "phrase"):  # same numbers as the registered function
            for m in MEASURES:
                assert abs(coded[f"{lv}_{m}"] - s[f"{lv}_{m}"]) < 1e-9, (code["item_id"], lv, m)
    for rule in RULES:
        row = dict(base, rule=rule, status=status)
        sc = None
        if status == "scored":
            wide = rule.endswith("wide")
            la, lb = link[wide]
            if rule == "C" or not (la or lb):
                sc = coded
            elif rule in ("A", "Awide"):
                row["status"] = "linking-only, no local span"
            elif rule == "B":
                na = ts.unit_words(units[ua], t) if la else ma
                nb = ts.unit_words(units[ub], t) if lb else mb
                sc = score_matches(na, ua, nb, ub, units, t)
                row["status"] = "linking-only, whole unit"
            else:  # E, Ewide
                na = head_move(ma, units[ua], t) if la else ma
                nb = head_move(mb, units[ub], t) if lb else mb
                if na and nb:
                    sc = score_matches(na, ua, nb, ub, units, t)
                    row["status"] = "linking-only, moved to head"
                else:
                    row["status"] = "linking-only, head outside unit"
        if sc:
            row["flags"] = sc["flags"]
            for lv in ("clause", "phrase"):
                for m in MEASURES:
                    row[f"{lv}_{m}"] = f"{sc[f'{lv}_{m}']:.4f}"
                row[f"{lv}_words"] = sc[f"{lv}_words"]
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("codes")
    ap.add_argument("outdir")
    ap.add_argument("--keep", default="", help="extra input columns to pass through")
    a = ap.parse_args()
    path = Path(a.codes)
    guard(path)
    codes = list(csv.DictReader(path.open(encoding="utf-8"), delimiter="\t"))
    guard(path, codes)
    keep = [c for c in a.keep.split(",") if c]
    key = list(csv.DictReader(KEY.open(encoding="utf-8"), delimiter="\t"))
    bykey = {r["item_id"]: r for r in key}
    cache = {}
    for r in key:
        if r["doc"] not in cache:
            cache[r["doc"]] = spanlib.parse_doc(r["doc"])
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    pairs = pairs_table(key, cache)
    write(out / "pairs.tsv", pairs)
    rows = []
    for c in codes:
        if c.get("opposition") != "yes":
            continue
        rows += spans_rows(c, bykey[c["item_id"]], cache, keep)
    cols = (["coder", "item_id", *keep, "rule", "status", "match_1", "match_2", "flags", "link_narrow",
             "link_wide"] + [f"{lv}_{m}" for lv in ("clause", "phrase") for m in MEASURES]
            + ["clause_words", "phrase_words"])
    write(out / "spans.tsv", rows, cols)
    n = len({(r["coder"], r["item_id"], *(r.get(k, "") for k in keep)) for r in rows})
    print(f"{len(pairs)} pairs; {n} coded oppositions scored under {len(RULES)} rules -> {out}")


def write(path, rows, cols=None):
    cols = cols or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=cols, delimiter="\t", extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
