"""Fixed rule for scoring balance around the opposed terms a coder names (question 2).

Fixed on 2026-10-23, before any round-2 codes were examined, and applied identically to
every coded pair. The coders name the terms; this rule, not the coders, sets the spans:

- locate each term in the pair's discourse units (exact token match after normalizing
  case, apostrophes and clitics; then a fuzzy window match; otherwise "unmatched");
- the term's head is the matched token whose dependency head lies outside the match;
- phrase span: the head's dependency subtree, cut to the term's unit;
- clause span (primary): the subtree of the nearest clausal head at or above the term's
  head, cut to the unit; the walk stops at the unit boundary;
- a term that covers its whole unit uses the unit;
- both spans are trimmed at their edges of function words (spanlib.TRIM_UPOS: ADP, CCONJ,
  SCONJ, punctuation) and of the frame words in FRAME_EDGE (*but rather*, *than*, *not*,
  *instead* ...), so the construction's own glue isn't scored as imbalance. The term's own
  tokens are never trimmed.

Balance is scored on each pair of spans with spanlib.score (the production formula), so
composite, length, syntax and lexical parts are all available. Flags record what makes a
score uninformative: bare terms (single-token phrase spans), both terms in one unit, or
clause spans that overlap.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fake-data-2026-10-22"))
import spanlib  # noqa: E402
from score_gum_isocolon import span_numbers  # noqa: E402

CLAUSAL = {"root", "ccomp", "xcomp", "advcl", "acl", "csubj", "parataxis"}
PREDICATE_KIDS = {"nsubj", "csubj", "cop", "expl"}
CLITICS = re.compile(r"(n't|'s|'re|'ll|'ve|'d|'m)$")
FUZZY_MIN = 0.80
FRAME_EDGE = {"but", "rather", "instead", "than", "not", "n't", "never", "yet", "and", "or", "so",
              "whereas", "while", "although", "though", "however"}


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("`", "'")
    return s.replace("“", '"').replace("”", '"')


def tokenize_term(term: str) -> list[str]:
    out = []
    for w in re.findall(r"[\w'’-]+|[^\w\s]", norm(term)):
        m = CLITICS.search(w)
        if m and len(w) > len(m.group(1)):
            out += [w[: m.start()], m.group(1)]
        else:
            out.append(w)
    return [w for w in out if re.search(r"\w", w)]  # punctuation in a term is ignored


def unit_words(ids, tokens):
    return [i for i in ids if i in tokens and tokens[i]["upos"] != "PUNCT"]


def locate(term: str, ids: list[int], tokens) -> tuple[list[int], str]:
    """Token ids of the term inside one unit, and how they were found."""
    want = tokenize_term(term)
    if not want:
        return [], "empty"
    words = unit_words(ids, tokens)
    forms = [norm(tokens[i]["form"]) for i in words]
    n = len(want)
    for k in range(len(forms) - n + 1):
        if forms[k:k + n] == want:
            return words[k:k + n], "exact"
    best, where = 0.0, None
    target = " ".join(want)
    for size in (n - 1, n, n + 1):
        if size < 1:
            continue
        for k in range(len(forms) - size + 1):
            r = difflib.SequenceMatcher(None, " ".join(forms[k:k + size]), target).ratio()
            if r > best:
                best, where = r, (k, size)
    if where and best >= FUZZY_MIN:
        k, size = where
        return words[k:k + size], f"fuzzy {best:.2f}"
    return [], "unmatched"


def head_of(match: list[int], tokens) -> int:
    inside = set(match)
    tops = [i for i in match if tokens[i]["head"] not in inside]
    return tops[0] if tops else match[0]


def is_clausal(g: int, tokens) -> bool:
    t = tokens[g]
    if t["deprel"] in CLAUSAL:
        return True
    kids = {tokens[k]["deprel"] for k in t["kids"]}
    if kids & PREDICATE_KIDS:
        return True
    return t["deprel"] == "conj" and t["upos"] in {"VERB", "AUX"}


def edge_trim(ids: set[int], keep: set[int], tokens) -> set[int]:
    seq = sorted(ids)
    def strip(i):
        t = tokens[i]
        return i not in keep and (t["upos"] in spanlib.TRIM_UPOS or norm(t["lemma"]) in FRAME_EDGE
                                  or norm(t["form"]) in FRAME_EDGE)
    while seq and strip(seq[0]):
        seq = seq[1:]
    while seq and strip(seq[-1]):
        seq = seq[:-1]
    return set(seq) if seq else set(ids)


def spans_for(match: list[int], unit: set[int], tokens) -> dict:
    keep = set(match)
    if set(unit_words(unit, tokens)) <= keep:
        u = edge_trim(set(unit), keep, tokens)
        return {"phrase": u, "clause": u, "covers_unit": True}
    h = head_of(match, tokens)
    phrase = (spanlib.subtree(h, tokens) & unit) | set(match)
    g = h
    while not is_clausal(g, tokens):
        up = tokens[g]["head"]
        if up is None or up not in unit:
            break
        g = up
    clause = (spanlib.subtree(g, tokens) & unit) | phrase
    return {"phrase": edge_trim(phrase, keep, tokens), "clause": edge_trim(clause, keep, tokens),
            "covers_unit": False}


def place_terms(term1, term2, u1, u2, tokens):
    """Find both terms, preferring one per unit (term order as the coder typed it)."""
    hits = {}
    for name, term in (("t1", term1), ("t2", term2)):
        hits[name] = {u: locate(term, ids, tokens) for u, ids in (("u1", u1), ("u2", u2))}
    def ok(h):
        return bool(h[0])
    for a, b in (("u1", "u2"), ("u2", "u1")):
        if ok(hits["t1"][a]) and ok(hits["t2"][b]):
            return (a, *hits["t1"][a]), (b, *hits["t2"][b])
    pick = lambda d: next(((u, *d[u]) for u in ("u1", "u2") if ok(d[u])), (None, [], d["u1"][1]))  # noqa: E731
    return pick(hits["t1"]), pick(hits["t2"])


def score_item(doc: str, unit1_toks: str, unit2_toks: str, term1: str, term2: str, tokens=None) -> dict:
    tokens = tokens or spanlib.parse_doc(doc)
    u1, u2 = span_numbers(unit1_toks), span_numbers(unit2_toks)
    units = {"u1": set(u1), "u2": set(u2)}
    (ua, ma, how_a), (ub, mb, how_b) = place_terms(term1, term2, u1, u2, tokens)
    out = {"match_1": how_a, "match_2": how_b, "unit_1": ua, "unit_2": ub}
    whole = spanlib.score(spanlib.features(u1, tokens), spanlib.features(u2, tokens))
    out.update({f"unit_{k}": v for k, v in zip(("composite", "length", "syntax", "lexical"), whole)})
    if not (ma and mb):
        out["flags"] = "unmatched"
        return out
    sa, sb = spans_for(ma, units[ua], tokens), spans_for(mb, units[ub], tokens)
    flags = []
    if ua == ub:
        flags.append("same unit")
    if sa["clause"] & sb["clause"]:
        flags.append("clause spans overlap")
    if len(unit_words(sa["phrase"], tokens)) <= 1 and len(unit_words(sb["phrase"], tokens)) <= 1:
        flags.append("bare terms at phrase level")
    for level in ("clause", "phrase"):
        s = spanlib.score(spanlib.features(sa[level], tokens), spanlib.features(sb[level], tokens))
        out.update({f"{level}_{k}": v for k, v in zip(("composite", "length", "syntax", "lexical"), s)})
        out[f"{level}_1_text"] = " ".join(tokens[i]["form"] for i in sorted(sa[level]))
        out[f"{level}_2_text"] = " ".join(tokens[i]["form"] for i in sorted(sb[level]))
    out["flags"] = "; ".join(flags)
    return out
