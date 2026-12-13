"""Unit rules, composite scoring, and before/after pair matching for the revision study.

Brett, 2026-11-29: "run the proper version on fir". Design: README.md in this folder.

A parsed sentence is a list of word dicts with 1-based `id`, `head` (0 = root), `form`, `lemma`,
`upos`, `xpos`, `deprel`, as in CoNLL-U. Two constructions give a pair of units:

- Coordination: a `cc` word whose head is a `conj`. Unit 2 is the `conj`'s subtree (it includes the
  marker, as GUM's units do). Unit 1 is the conjunct before it: a sibling `conj`'s subtree, or the
  first conjunct's subtree minus every `conj` subtree. Unit 1 keeps only words before unit 2.
- Adverbial subordination: a `mark` word (or `advmod` for *when* and *once*) whose head is an
  `advcl`. Unit 2 is the `advcl`'s subtree. Unit 1 is the rest of the head's subtree on the far side
  of unit 2: the words before it if the clause follows its head, the words after it if it precedes.

The composite is computed by `score_pair` in `scripts/score_gum_isocolon.py`, the registered
scorer, fed a one-sentence document. Nothing in the composite is reimplemented here.
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for cand in (HERE.parents[1] / "scripts", HERE):          # project layout, or a flat copy on Fir
    if (cand / "score_gum_isocolon.py").exists():
        sys.path.insert(0, str(cand))
        break
from score_gum_isocolon import clean_deprel, score_pair  # noqa: E402

COORD = {"but": "adversative", "yet": "adversative", "rather than": "adversative",
         "and": "list", "or": "disjunction", "nor": "disjunction"}
SUBORD = {"whereas": "contrast", "although": "concession", "though": "concession",
          "while": "while", "since": "since", "because": "cause",
          "when": "temporal", "after": "temporal", "before": "temporal", "until": "temporal",
          "once": "temporal", "if": "condition", "unless": "condition"}
# analysis roles, following the paper's label mapping (main.tex, tab:label-mapping)
ROLE = {"adversative": "narrow_target", "contrast": "narrow_target",
        "list": "broad_target", "disjunction": "broad_target",
        "concession": "contrastive_control",
        "cause": "non_target", "temporal": "non_target", "condition": "non_target",
        "while": "ambiguous", "since": "ambiguous"}
CLAUSE_DEPS = {"nsubj", "csubj", "cop", "expl"}
SCORE_KEYS = ("isocolon_score", "length_score", "syntax_score", "lexical_score",
              "word_token_balance", "word_len_1", "word_len_2")


def base(deprel: str) -> str:
    return (deprel or "").split(":", 1)[0]


def _index(words):
    head = {w["id"]: w["head"] for w in words}
    dep = {w["id"]: base(w["deprel"]) for w in words}
    kids = {w["id"]: [] for w in words}
    for w in words:
        if w["head"] in kids:
            kids[w["head"]].append(w["id"])
    return head, dep, kids


def _subtree(i, kids):
    out, stack = set(), [i]
    while stack:
        k = stack.pop()
        if k not in out:
            out.add(k)
            stack.extend(kids.get(k, []))
    return out


def _clausal(i, words_by_id, dep, kids):
    if words_by_id[i]["upos"] in ("VERB", "AUX"):
        return True
    return any(dep[k] in CLAUSE_DEPS for k in kids[i])


EMBED_DEPS = {"advcl", "acl", "parataxis"}       # clauses GUM segments as units of their own


def _trim(unit, unit_head, words_by_id, dep, kids):
    """Remove embedded clauses (GUM's own units) and bracketed material from a unit."""
    drop = set()
    for k in unit:
        if k != unit_head and dep[k] in EMBED_DEPS:
            drop |= _subtree(k, kids)
    ids = sorted(unit - drop)
    depth, out = 0, []
    for k in ids:
        f = words_by_id[k]["form"]
        if f in ("(", "["):
            depth += 1
            continue
        if f in (")", "]"):
            depth = max(0, depth - 1)
            continue
        if depth == 0:
            out.append(k)
    return set(out)


def find_pairs(words, trim=True):
    """All coordination and subordination pairs in one parsed sentence."""
    head, dep, kids = _index(words)
    by_id = {w["id"]: w for w in words}
    lem = {w["id"]: (w["lemma"] or w["form"]).lower() for w in words}
    pairs = []
    for w in words:
        i = w["id"]
        if dep[i] == "cc":
            marker = lem[i]
            if marker == "rather" and any(dep[k] == "fixed" and lem[k] == "than" for k in kids[i]):
                marker = "rather than"
            if marker not in COORD:
                continue
            h2 = head[i]
            if h2 == 0 or dep.get(h2) != "conj":
                continue
            h1 = head[h2]
            if h1 == 0:
                continue
            conjs = sorted([h1] + [k for k in kids[h1] if dep[k] == "conj"])
            if h2 not in conjs or conjs.index(h2) == 0:
                continue
            p = conjs[conjs.index(h2) - 1]
            u2 = _subtree(h2, kids)
            if p == h1:
                u1 = _subtree(h1, kids)
                for k in conjs[1:]:
                    u1 -= _subtree(k, kids)
            else:
                u1 = _subtree(p, kids)
            u1 = {t for t in u1 if t < min(u2)}
            h_u1, h_u2 = p, h2
            group, structure = COORD[marker], "coordination"
            level = "clausal" if (_clausal(p, by_id, dep, kids) and _clausal(h2, by_id, dep, kids)) else "phrasal"
        elif dep[i] == "mark" or (dep[i] == "advmod" and lem[i] in ("when", "once")):
            marker = lem[i]
            if marker not in SUBORD:
                continue
            h2 = head[i]
            if h2 == 0 or dep.get(h2) != "advcl":
                continue
            h1 = head[h2]
            if h1 == 0:
                continue
            u2 = _subtree(h2, kids)
            rest = _subtree(h1, kids) - u2
            if min(u2) < h1:                                  # clause precedes its head
                u1 = {t for t in rest if t > max(u2)}
            else:
                u1 = {t for t in rest if t < min(u2)}
            h_u1, h_u2 = h1, h2
            group, structure = SUBORD[marker], "subordination"
            level = "clausal" if (_clausal(h1, by_id, dep, kids) and _clausal(h2, by_id, dep, kids)) else "phrasal"
        else:
            continue
        if trim:
            u1 = _trim(u1, h_u1, by_id, dep, kids)
            u2 = _trim(u2, h_u2, by_id, dep, kids) | {i}
        if not u1 or not u2:
            continue
        pairs.append({"marker": marker, "marker_id": i, "group": group, "role": ROLE[group],
                      "structure": structure, "level": level,
                      "u1": sorted(u1), "u2": sorted(u2)})
    return pairs


def score_units(words, u1, u2):
    """Composite and components for two sets of word ids, via the registered score_pair."""
    toks = {}
    for w in words:
        toks[w["id"]] = {"global_id": w["id"], "form": w["form"], "lemma": (w["lemma"] or "_").lower(),
                         "upos": w["upos"] or "_", "xpos": w["xpos"] or "_",
                         "deprel": clean_deprel(w["deprel"] or "_"), "misc": "_"}
    row = {"doc": "s", "unit1_toks": ",".join(map(str, u1)), "unit2_toks": ",".join(map(str, u2))}
    out = score_pair(row, {"s": toks}, Path("."))
    return {k: float(out[k]) for k in SCORE_KEYS}


def align(words_a, words_b):
    """Token alignment and changed-token sets between a before and an after sentence."""
    fa = [w["form"].lower() for w in words_a]
    fb = [w["form"].lower() for w in words_b]
    sm = difflib.SequenceMatcher(None, fa, fb, autojunk=False)
    amap, chg_a, chg_b = {}, set(), set()
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                amap[words_a[i1 + k]["id"]] = words_b[j1 + k]["id"]
        else:
            chg_a.update(w["id"] for w in words_a[i1:i2])   # deleted or replaced words, before side
            chg_b.update(w["id"] for w in words_b[j1:j2])   # inserted or replacing words, after side
    return amap, chg_a, chg_b


def match_pairs(words_a, pairs_a, words_b, pairs_b):
    """Pair up before and after units. Status: kept, switched, dropped, added."""
    amap, chg_a, chg_b = align(words_a, words_b)
    by_marker_b = {p["marker_id"]: p for p in pairs_b}
    used_b, out, left_a = set(), [], []
    for pa in pairs_a:
        j = amap.get(pa["marker_id"])
        pb = by_marker_b.get(j)
        if pb is not None and pb["structure"] == pa["structure"] and j not in used_b:
            used_b.add(j)
            out.append(("kept", pa, pb))
        else:
            left_a.append(pa)
    left_b = [p for p in pairs_b if p["marker_id"] not in used_b]
    for s in ("coordination", "subordination"):
        la = [p for p in left_a if p["structure"] == s]
        lb = [p for p in left_b if p["structure"] == s]
        if len(la) == 1 and len(lb) == 1 and la[0]["marker"] != lb[0]["marker"] \
                and la[0]["marker_id"] in chg_a and lb[0]["marker_id"] in chg_b:
            out.append(("switched", la[0], lb[0]))
            left_a.remove(la[0])
            left_b.remove(lb[0])
    out += [("dropped", p, None) for p in left_a]
    out += [("added", None, p) for p in left_b]
    rows = []
    for status, pa, pb in out:
        r = {"status": status}
        if pa is not None and pb is not None:
            r["touch_u1"] = bool(chg_a & set(pa["u1"])) or bool(chg_b & set(pb["u1"]))
            r["touch_u2"] = bool(chg_a & set(pa["u2"])) or bool(chg_b & set(pb["u2"]))
        r["pa"], r["pb"] = pa, pb
        rows.append(r)
    return rows


def stanza_words(sent):
    """Convert a Stanza Sentence to the word-dict list used here."""
    return [{"id": int(w.id), "head": int(w.head), "form": w.text, "lemma": w.lemma, "upos": w.upos,
             "xpos": w.xpos, "deprel": w.deprel} for w in sent.words]
