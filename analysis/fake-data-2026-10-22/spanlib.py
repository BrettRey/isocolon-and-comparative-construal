"""Span rules for the multiverse: eRST units, attribute extension, sentence-bounded
extension, and the best constituent pair with its within-document baseline.

Definitions are fixed in DECISIONS.md (2026-10-22, "Operational definitions of the
span rules"). Scoring reuses the production formula in scripts/score_gum_isocolon.py.
"""

from __future__ import annotations

import csv
import hashlib
import random
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from score_gum_isocolon import (  # noqa: E402
    CONTENT_UPOS,
    approx_syllables,
    clean_deprel,
    jaccard,
    ratio_balance,
    span_numbers,
)
from score_gum_isocolon import edit_similarity as _edit_similarity  # noqa: E402

DEP_DIR = ROOT / "data/raw/gum-erst/dep"
RELS_DIR = ROOT / "data/raw/gum-erst/rst/disrpt"
SCORES = ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv"

TRIM_UPOS = {"ADP", "CCONJ", "SCONJ", "PUNCT"}
MIN_WORDS = 2
K_BASELINE = 10
MIN_CANDIDATES = 3


@lru_cache(maxsize=2_000_000)
def edit_similarity(seq1: tuple, seq2: tuple) -> float:
    return _edit_similarity(list(seq1), list(seq2))


# ---------------------------------------------------------------- documents

def parse_doc(doc: str) -> dict[int, dict]:
    """Tokens keyed by the production global id, with dependency heads mapped to global ids."""
    tokens: dict[int, dict] = {}
    gid = 0
    sent: dict[int, int] = {}
    pending: list[tuple[int, int]] = []
    with (DEP_DIR / f"{doc}.conllu").open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                for g, head_local in pending:
                    tokens[g]["head"] = sent.get(head_local) if head_local else None
                sent, pending = {}, []
                continue
            if line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            if len(f) != 10 or "-" in f[0] or "." in f[0]:
                continue
            gid += 1
            sent[int(f[0])] = gid
            form = f[1]
            tokens[gid] = {
                "form": form,
                "lemma": f[2].lower(),
                "upos": f[3],
                "xpos": f[4],
                "deprel": clean_deprel(f[7]),
                "chars": len(re.sub(r"\W+", "", form, flags=re.UNICODE)),
                "syll": approx_syllables(form),
                "head": None,
            }
            try:
                pending.append((gid, int(f[6])))
            except ValueError:
                pending.append((gid, 0))
    for g, head_local in pending:
        tokens[g]["head"] = sent.get(head_local) if head_local else None
    kids: dict[int, list[int]] = {g: [] for g in tokens}
    for g, t in tokens.items():
        if t["head"] in kids:
            kids[t["head"]].append(g)
    for g in tokens:
        tokens[g]["kids"] = kids[g]
    return tokens


def subtree(g: int, tokens: dict[int, dict]) -> set[int]:
    out, stack = set(), [g]
    while stack:
        x = stack.pop()
        if x in out:
            continue
        out.add(x)
        stack.extend(tokens[x]["kids"])
    return out


# ---------------------------------------------------------------- scoring

def features(ids, tokens, override: dict | None = None):
    """Feature bundle for the word tokens (non-PUNCT) among ids, in order."""
    words = []
    for i in sorted(ids):
        t = tokens.get(i)
        if t is None:
            continue
        if override and i in override:
            t = {**t, **override[i]}
        if t["upos"] == "PUNCT":
            continue
        words.append(t)
    return {
        "n": len(words),
        "chars": sum(t["chars"] for t in words),
        "syll": sum(t["syll"] for t in words),
        "upos": tuple(t["upos"] for t in words),
        "xpos": tuple(t["xpos"] for t in words),
        "deprel": tuple(t["deprel"] for t in words),
        "lemma": tuple(t["lemma"] for t in words),
        "content": frozenset(t["lemma"] for t in words if t["upos"] in CONTENT_UPOS and t["lemma"] != "_"),
    }


def score(a: dict, b: dict) -> tuple[float, float, float, float]:
    """(composite, length, syntax, lexical), identical to the production formula."""
    if a["n"] == 0 or b["n"] == 0:
        length = 0.0
    else:
        length = (ratio_balance(a["n"], b["n"]) + ratio_balance(a["chars"], b["chars"])
                  + ratio_balance(a["syll"], b["syll"])) / 3
    syntax = (edit_similarity(a["upos"], b["upos"]) + edit_similarity(a["xpos"], b["xpos"])
              + edit_similarity(a["deprel"], b["deprel"])) / 3
    lexical = (edit_similarity(a["lemma"], b["lemma"]) + jaccard(set(a["content"]), set(b["content"]))) / 2
    return 0.40 * length + 0.45 * syntax + 0.15 * lexical, length, syntax, lexical


# ---------------------------------------------------------------- span rules

def trim(ids: list[int], tokens, override=None) -> list[int]:
    def upos(i):
        if override and i in override and "upos" in override[i]:
            return override[i]["upos"]
        return tokens[i]["upos"]
    ids = sorted(ids)
    while ids and upos(ids[0]) in TRIM_UPOS:
        ids = ids[1:]
    while ids and upos(ids[-1]) in TRIM_UPOS:
        ids = ids[:-1]
    return ids


def constituents(unit: set[int], tokens, override=None) -> list[list[int]]:
    """Clipped, contiguous, edge-trimmed subtrees with >= 2 words, plus the trimmed unit."""
    cands, seen = [], set()

    def add(ids):
        ids = trim(ids, tokens, override)
        if not ids:
            return
        key = tuple(ids)
        if key in seen:
            return
        if features(ids, tokens, override)["n"] < MIN_WORDS:
            return
        seen.add(key)
        cands.append(ids)

    # The whole unit is always a candidate (trimmed, or untrimmed if trimming empties it),
    # whatever its length, so every pair has a best score.
    whole = trim(list(unit), tokens, override)
    if not whole or features(whole, tokens, override)["n"] == 0:
        whole = sorted(unit)
    if features(whole, tokens, override)["n"] > 0:
        seen.add(tuple(whole))
        cands.append(whole)
    for g in unit:
        s = sorted(subtree(g, tokens) & unit)
        if s and s == list(range(s[0], s[-1] + 1)):
            add(s)
    return cands


def best_pair(c1: list[dict], c2: list[dict]) -> float:
    best = -1.0
    for a in c1:
        for b in c2:
            s = score(a, b)[0]
            if s > best:
                best = s
    return best


def attribute_extension(unit_key: str, unit: set[int], sats: dict, include_comma: bool) -> set[int]:
    out = set(unit)
    for sat_ids, comma in sats.get(unit_key, []):
        if comma and not include_comma:
            continue
        out |= sat_ids
    return out


def sentence_bounded(u1: set[int], u2: set[int], s1: set[int], s2: set[int]) -> tuple[set[int], set[int]]:
    """Earlier unit back to its sentence start, later unit forward to its sentence end."""
    if min(u1) <= min(u2):
        first, second, s_first, s_second, flip = u1, u2, s1, s2, False
    else:
        first, second, s_first, s_second, flip = u2, u1, s2, s1, True
    e_first = (set(range(min(s_first), max(first) + 1)) | first) - second if s_first else set(first)
    e_second = (set(range(min(second), max(s_second) + 1)) | second) - first if s_second else set(second)
    return (e_second, e_first) if flip else (e_first, e_second)


# ---------------------------------------------------------------- data loading

def read_rels() -> list[dict]:
    rows = []
    for path in sorted(RELS_DIR.glob("eng.erst.*.rels")):
        with path.open(encoding="utf-8", newline="") as handle:
            rows.extend(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))
    return rows


def comma_separated(sat: set[int], head: set[int], tokens) -> bool:
    def form(i):
        t = tokens.get(i)
        return t["form"] if t else ""
    if min(sat) > max(head):  # satellite follows its head
        return form(min(sat) - 1) == "," or form(min(sat)) == ","
    if max(sat) < min(head):  # satellite precedes its head
        return form(max(sat)) == "," or form(max(sat) + 1) == ","
    return form(min(sat) - 1) == "," or form(max(sat) + 1) == ","  # embedded


def stable_rng(*parts) -> random.Random:
    seed = int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16], 16)
    return random.Random(seed)
