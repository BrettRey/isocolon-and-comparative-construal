"""Per-pair cache of span-rule scores, baselines, and planted (fake-data) versions.

Everything here depends only on the pair, never on relation labels, so it is computed
once and read by the simulations. No unit text is written (GUM's Reddit texts are not
redistributable).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import spanlib as S

HERE = Path(__file__).resolve().parent
OUT = HERE / "cache"

_PAIRS: list[dict] = []
_RELS_BY_KEY: dict = {}
_SATS: dict = {}
_UNITS_BY_DOC: dict = {}
_UNITS_BY_GENRE: dict = {}
_DOC_CACHE: dict = {}


def tokens_for(doc):
    if doc not in _DOC_CACHE:
        _DOC_CACHE[doc] = S.parse_doc(doc)
    return _DOC_CACHE[doc]


def init(pairs, rels_by_key, sats, units_by_doc, units_by_genre):
    global _PAIRS, _RELS_BY_KEY, _SATS, _UNITS_BY_DOC, _UNITS_BY_GENRE
    _PAIRS, _RELS_BY_KEY, _SATS = pairs, rels_by_key, sats
    _UNITS_BY_DOC, _UNITS_BY_GENRE = units_by_doc, units_by_genre


def cand_feats(doc, ids, override=None):
    t = tokens_for(doc)
    return [S.features(c, t, override) for c in S.constituents(set(ids), t, override)]


def nwords(doc, ids):
    return S.features(ids, tokens_for(doc))["n"]


def best_with_parts(c1, c2):
    best = (-1.0, 0.0, 0.0)
    for a in c1:
        for b in c2:
            comp, length, syntax, _ = S.score(a, b)
            if comp > best[0]:
                best = (comp, length, syntax)
    return best


def baseline_partners(doc, genre, key, side, partner_len, exclude):
    """Up to K units of similar length, same document first, then fallbacks. Returns (list, level)."""
    rng = S.stable_rng(doc, key, side)
    pool = [(doc, u) for u in _UNITS_BY_DOC[doc] if not (set(u) & exclude)]
    for width, level in ((1, "doc±1"), (2, "doc±2")):
        cands = [(d, u) for d, u in pool if abs(nwords(d, u) - partner_len) <= width]
        if len(cands) >= S.MIN_CANDIDATES:
            rng.shuffle(cands)
            return cands[: S.K_BASELINE], level
    others = [(d, u) for d, u in _UNITS_BY_GENRE[genre] if d != doc]
    rng.shuffle(others)
    picked = []
    for d, u in others:
        if abs(nwords(d, u) - partner_len) <= 1:
            picked.append((d, u))
            if len(picked) == S.K_BASELINE:
                break
    return picked, "genre±1"


def spec_scores(doc, u1, u2, s1, s2, key, genre, override=None):
    t = tokens_for(doc)
    out = {}
    f1, f2 = S.features(u1, t), S.features(u2, t, override)
    comp, length, syntax, _ = S.score(f1, f2)
    out.update(unit=comp, unit_len=length, unit_syn=syntax, unit_n1=f1["n"], unit_n2=f2["n"])

    k1, k2 = key[1], key[2]
    for name, inc in (("attr", False), ("attrc", True)):
        e1 = S.attribute_extension(k1, u1, _SATS.get(doc, {}), inc) - u2
        e2 = S.attribute_extension(k2, u2, _SATS.get(doc, {}), inc) - u1
        g1, g2 = S.features(e1, t), S.features(e2, t, override)
        comp, length, syntax, _ = S.score(g1, g2)
        out.update({name: comp, f"{name}_len": length, f"{name}_syn": syntax,
                    f"{name}_n1": g1["n"], f"{name}_n2": g2["n"],
                    f"{name}_changed": int(e1 != u1 or e2 != u2)})

    e1, e2 = S.sentence_bounded(u1, u2, s1, s2)
    g1, g2 = S.features(e1, t), S.features(e2, t, override)
    comp, length, syntax, _ = S.score(g1, g2)
    out.update(sent=comp, sent_len=length, sent_syn=syntax, sent_n1=g1["n"], sent_n2=g2["n"],
               sent_changed=int(e1 != u1 or e2 != u2))

    c1, c2 = cand_feats(doc, u1), cand_feats(doc, u2, override)
    if c1 and c2:
        comp, length, syntax = best_with_parts(c1, c2)
        out.update(best=comp, best_len=length, best_syn=syntax)
        excl = u1 | u2
        p_for_1, lev1 = baseline_partners(doc, genre, key, "A", f2["n"], excl)
        p_for_2, lev2 = baseline_partners(doc, genre, key, "B", f1["n"], excl)
        vals = []
        for d, o in p_for_1:
            co = cand_feats(d, o)
            if co:
                vals.append(best_with_parts(c1, co))
        for d, o in p_for_2:
            co = cand_feats(d, o)
            if co:
                vals.append(best_with_parts(co, c2))
        if vals:
            out.update(base=sum(v[0] for v in vals) / len(vals),
                       base_len=sum(v[1] for v in vals) / len(vals),
                       base_syn=sum(v[2] for v in vals) / len(vals),
                       base_k=len(vals), base_level=max(lev1, lev2, key=["doc±1", "doc±2", "genre±1"].index))
    return out


def plant(doc, u1, u2, key):
    """Copy UPOS/XPOS/deprel from a proper sub-constituent of A onto a same-length proper
    subtree of B (matched slots, different words). Returns an override dict or None."""
    t = tokens_for(doc)
    n1, n2 = S.features(u1, t)["n"], S.features(u2, t)["n"]
    # constituents()[0] is the whole unit; planting uses proper sub-constituents only
    ca = [c for c in S.constituents(u1, t)[1:] if 2 <= S.features(c, t)["n"] < n1]
    cb = [c for c in S.constituents(u2, t)[1:] if 2 <= S.features(c, t)["n"] < n2]
    by_len = defaultdict(list)
    for c in cb:
        by_len[S.features(c, t)["n"]].append(c)
    options = [(a, b) for a in ca for b in by_len.get(S.features(a, t)["n"], [])]
    if not options:
        return None
    a, b = S.stable_rng("plant", doc, *key).choice(options)
    wa = [i for i in a if t[i]["upos"] != "PUNCT"]
    wb = [i for i in b if t[i]["upos"] != "PUNCT"]
    return {j: {k: t[i][k] for k in ("upos", "xpos", "deprel")} for i, j in zip(wa, wb)}


def work(doc):
    rows = []
    for idx in _UNITS_BY_DOC["__pairs__"][doc]:
        r = _PAIRS[idx]
        key = (doc, r["unit1_toks"], r["unit2_toks"])
        rel = _RELS_BY_KEY.get(key, {})
        u1, u2 = set(S.span_numbers(r["unit1_toks"])), set(S.span_numbers(r["unit2_toks"]))
        s1 = set(S.span_numbers(rel.get("s1_toks", ""))) or set(u1)
        s2 = set(S.span_numbers(rel.get("s2_toks", ""))) or set(u2)
        out = {"row": idx, "missing_rels": int(not rel)}
        out.update(spec_scores(doc, u1, u2, s1, s2, key, r["genre"]))
        if r["orig_label"] != "adversative-antithesis":
            ov = plant(doc, u1, u2, key)
            out["plantable"] = int(ov is not None)
            if ov:
                planted = spec_scores(doc, u1, u2, s1, s2, key, r["genre"], override=ov)
                out.update({f"p_{k}": v for k, v in planted.items()
                            if not k.endswith(("_n1", "_n2", "_changed", "base_k", "base_level"))})
        rows.append(out)
    return rows


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=int, default=0, help="limit to the first N documents (timing)")
    ap.add_argument("--procs", type=int, default=10)
    args = ap.parse_args()

    pairs = list(csv.DictReader(S.SCORES.open(encoding="utf-8"), delimiter="\t"))
    rels = S.read_rels()
    rels_by_key = {}
    for r in rels:
        rels_by_key.setdefault((r["doc"], r["unit1_toks"], r["unit2_toks"]), r)

    sats: dict = defaultdict(lambda: defaultdict(list))
    tok_cache = {}
    for r in rels:
        if r["orig_label"] != "elaboration-attribute" or r["dir"] not in ("1<2", "1>2"):
            continue
        head, sat = (r["unit1_toks"], r["unit2_toks"]) if r["dir"] == "1<2" else (r["unit2_toks"], r["unit1_toks"])
        doc = r["doc"]
        if doc not in tok_cache:
            tok_cache[doc] = S.parse_doc(doc)
        h, s = set(S.span_numbers(head)), set(S.span_numbers(sat))
        if h and s:
            sats[doc][head].append((s, S.comma_separated(s, h, tok_cache[doc])))
    sats = {d: dict(v) for d, v in sats.items()}

    units_by_doc = defaultdict(set)
    genre_of = {}
    pairs_by_doc = defaultdict(list)
    for i, r in enumerate(pairs):
        for k in ("unit1_toks", "unit2_toks"):
            units_by_doc[r["doc"]].add(tuple(S.span_numbers(r[k])))
        genre_of[r["doc"]] = r["genre"]
        pairs_by_doc[r["doc"]].append(i)
    units_by_genre = defaultdict(list)
    for d, us in units_by_doc.items():
        units_by_genre[genre_of[d]].extend((d, u) for u in sorted(us))
    units_by_doc = {d: sorted(us) for d, us in units_by_doc.items()}
    units_by_doc["__pairs__"] = dict(pairs_by_doc)

    docs = sorted(pairs_by_doc)
    if args.docs:
        docs = docs[: args.docs]
    t0 = time.time()
    with Pool(args.procs, initializer=init, initargs=(pairs, rels_by_key, sats, units_by_doc, units_by_genre)) as pool:
        results = pool.map(work, docs, chunksize=1)
    rows = [r for chunk in results for r in chunk]
    elapsed = time.time() - t0

    keep = ["doc", "unit1_toks", "unit2_toks", "orig_label", "genre", "rel_type", "same_sentence",
            "unit1_ends_colon", "unit1_ends_semicolon", "word_len_1", "word_len_2", "isocolon_score"]
    for r in rows:
        src = pairs[r["row"]]
        r.update({k: src[k] for k in keep})
    fields = sorted({k for r in rows for k in r}, key=lambda k: (k not in ["row"] + keep, k))
    OUT.mkdir(exist_ok=True)
    name = "pair_cache.tsv" if not args.docs else f"pair_cache_first{args.docs}docs.tsv"
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["row"]))
    manifest = {
        "output": name, "rows": len(rows), "docs": len(docs), "seconds": round(elapsed, 1),
        "K_baseline": S.K_BASELINE, "min_words": S.MIN_WORDS, "min_candidates": S.MIN_CANDIDATES,
        "trim_upos": sorted(S.TRIM_UPOS),
        "sha256": {p.name: sha(p) for p in [HERE / "spanlib.py", HERE / "build_cache.py", S.SCORES,
                                           S.ROOT / "scripts/score_gum_isocolon.py"]},
        "output_sha256": sha(OUT / name),
    }
    (OUT / (name + ".manifest.json")).write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ("rows", "docs", "seconds")}))


if __name__ == "__main__":
    main()
