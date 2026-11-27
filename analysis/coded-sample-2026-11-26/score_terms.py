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
  Anotrim  A with the spans left untrimmed: the 2026-10-23 rule without its edge-trimming step
           (exploratory; DECISIONS 2026-11-26, linking-rule entry, item 3). Checked on every
           item it scores: trimming these spans gives the registered spans exactly.

WordNet antonym flags (exploratory; same item 3). A pair of lemmas counts when either one,
under its own part of speech in the parse (ADJ, NOUN, VERB, ADV), lists the other as a direct
antonym in WordNet (nltk's Lemma.antonyms(); no similar-to or derivational links). Lemmas and
parts of speech come from the GUM parse, not from a lemmatizer. A negated term and its
affirmative (*see* / *not see*) can't count, nor can derivational opposites (*happy* /
*unhappy*) unless WordNet links them. Columns:
  spans.tsv  wn_terms   any content lemma of term 1 against any of term 2 (the matched tokens)
             wn_heads   the head lemma of term 1 against the head lemma of term 2 (one lemma
                        each, so a long term gets no more chances than a short one)
             blank when the terms didn't both match, or when WordNet isn't available
  pairs.tsv  wn_units   any content lemma of unit 1 against any of unit 2: no coder input.
             With the balance scores beside it, this is a coder-free version of the test, so
             it's computed only when JOIN_ALLOWED exists (below) and is blank before that.
WordNet needs nltk, which Homebrew's Python doesn't have; run the scorer as
  uv run --no-project --with nltk==3.10.4 python3 analysis/coded-sample-2026-11-26/score_terms.py ...
Without nltk the WordNet columns are blank and the script says so. wordnet.txt in OUTDIR
records the nltk and WordNet versions and the data file's SHA-256.

GUARD. Point (g) of the 2026-11-22 entry: codes aren't joined with labels or scores until
the abstract has been submitted. The script refuses real codes (any file under
rater_app/responses/, any coder id CT or RL, or any model coder id starting LLM-, per the
2026-11-27 protocol) unless JOIN_ALLOWED exists beside it.
Only Brett creates that file, after submission.

Run from the project root:
  python3 analysis/coded-sample-2026-11-26/score_terms.py CODES.tsv OUTDIR [--keep col,col]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from functools import lru_cache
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
RULES = ("A", "B", "C", "E", "Awide", "Ewide", "Anotrim")
MEASURES = ("composite", "length", "syntax", "lexical")
WN_POS = {"ADJ": "a", "NOUN": "n", "VERB": "v", "ADV": "r"}  # pos "a" includes satellites


def load_wordnet():
    try:
        import nltk
        from nltk.corpus import wordnet as wn
        wn.ensure_loaded()
        p = nltk.data.find("corpora/wordnet.zip")
        path = Path(str(getattr(p, "path", p)))
        sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "NA"
        return wn, {"nltk": nltk.__version__, "wordnet": wn.get_version(), "data": str(path), "sha256": sha}
    except Exception as e:  # nltk missing, or its WordNet data missing
        return None, {"error": f"{type(e).__name__}: {e}"}


WN, WN_META = load_wordnet()


@lru_cache(maxsize=None)
def wn_antonyms(lemma: str, upos: str) -> frozenset:
    pos = WN_POS.get(upos)
    if WN is None or pos is None:
        return frozenset()
    return frozenset(a.name().lower() for lm in WN.lemmas(lemma.lower().replace(" ", "_"), pos=pos)
                     for a in lm.antonyms())


def wn_lemmas(ids, tokens) -> list[tuple[str, str]]:
    return [(tokens[i]["lemma"].lower(), tokens[i]["upos"]) for i in sorted(ids)
            if i in tokens and tokens[i]["upos"] in WN_POS]


def wn_hits(a, b) -> list[str]:
    """Direct-antonym pairs between two lists of (lemma, UPOS)."""
    hits = set()
    for la, ua in a:
        for lb, ub in b:
            if la != lb and (lb in wn_antonyms(la, ua) or la in wn_antonyms(lb, ub)):
                hits.add(f"{la}/{lb}")
    return sorted(hits)


def wn_flag(a, b) -> dict:
    h = wn_hits(a, b)
    return {"flag": int(bool(h)), "pairs": "; ".join(h)}


def guard(path: Path, rows: list[dict] | None = None) -> None:
    """Called once on the path before the file is read, and again on its coder ids."""
    real = REAL_ROOT in path.resolve().parents or any(
        r.get("coder") in REAL_CODERS or str(r.get("coder") or "").startswith("LLM-") for r in rows or [])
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


def spans_untrimmed(match, unit, tokens) -> dict:
    """term_spans.spans_for without its edge-trimming step (same walk, same cut to the unit)."""
    if set(ts.unit_words(unit, tokens)) <= set(match):
        return {"phrase": set(unit), "clause": set(unit)}
    h = ts.head_of(match, tokens)
    phrase = (spanlib.subtree(h, tokens) & unit) | set(match)
    g = h
    while not ts.is_clausal(g, tokens):
        up = tokens[g]["head"]
        if up is None or up not in unit:
            break
        g = up
    clause = (spanlib.subtree(g, tokens) & unit) | phrase
    return {"phrase": phrase, "clause": clause}


def get_spans(match, unit, tokens, trim: bool) -> dict:
    s = ts.spans_for(match, unit, tokens)
    if trim:
        return s
    u = spans_untrimmed(match, unit, tokens)
    for lv in ("phrase", "clause"):  # trimming the untrimmed spans gives the registered ones
        assert ts.edge_trim(u[lv], set(match), tokens) == s[lv], lv
    return u


def score_matches(ma, ua, mb, ub, units, tokens, trim: bool = True) -> dict:
    """The scoring half of term_spans.score_item, from token matches."""
    sa, sb = get_spans(ma, units[ua], tokens, trim), get_spans(mb, units[ub], tokens, trim)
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
        # coder-free flag: sealed until JOIN_ALLOWED exists (see the docstring)
        wn = wn_flag(wn_lemmas(u1, t), wn_lemmas(u2, t)) if WN is not None and GUARD.exists() else None
        row["wn_units"] = wn["flag"] if wn else ""
        row["wn_units_pairs"] = wn["pairs"] if wn else ""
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
    if status == "scored" and WN is not None:
        ft = wn_flag(wn_lemmas(ma, t), wn_lemmas(mb, t))
        fh = wn_flag(wn_lemmas([ts.head_of(ma, t)], t), wn_lemmas([ts.head_of(mb, t)], t))
        base.update(wn_terms=ft["flag"], wn_terms_pairs=ft["pairs"], wn_heads=fh["flag"], wn_heads_pairs=fh["pairs"])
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
            if rule == "Anotrim":
                if la or lb:
                    row["status"] = "linking-only, no local span"
                else:
                    sc = score_matches(ma, ua, mb, ub, units, t, trim=False)
            elif rule == "C" or not (la or lb):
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
            + ["clause_words", "phrase_words", "wn_terms", "wn_terms_pairs", "wn_heads", "wn_heads_pairs"])
    write(out / "spans.tsv", rows, cols)
    meta = dict(WN_META, unit_flags="computed" if WN is not None and GUARD.exists() else "not computed")
    (out / "wordnet.txt").write_text("".join(f"{k}\t{v}\n" for k, v in meta.items()), encoding="utf-8")
    n = len({(r["coder"], r["item_id"], *(r.get(k, "") for k in keep)) for r in rows})
    print(f"{len(pairs)} pairs; {n} coded oppositions scored under {len(RULES)} rules -> {out}")
    if WN is None:
        print(f"WordNet columns left blank: {WN_META['error']}. Run under uv with nltk (see the docstring).")
    elif not GUARD.exists():
        print("wn_units left blank: the coder-free unit flag is sealed until JOIN_ALLOWED exists.")


def write(path, rows, cols=None):
    cols = cols or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=cols, delimiter="\t", extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
