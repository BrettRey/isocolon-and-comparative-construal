"""Stage 2 of the revision study: parse candidate rewordings, find units, match, and score.

Usage: python stage2_parse_score.py STAGE1.jsonl.gz OUT_PREFIX MODEL_DIR [workers]
Writes OUT_PREFIX.pairs.tsv.gz (one row per before/after unit pair, no text),
OUT_PREFIX.examples.jsonl.gz (a fixed random sample of rows with text, for reading), and
OUT_PREFIX.stage2.json (counts and timing).

Each distinct sentence is parsed once by Stanza's `gum` models (tokenize, pos, lemma, depparse),
one sentence per paragraph with no sentence splitting. Units and the composite come from
revstudy_units.py.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from revstudy_units import find_pairs, match_pairs, score_units, stanza_words  # noqa: E402

BATCH = 64
NLP = None


def _init(model_dir, gpu=False):
    global NLP
    import torch
    import stanza
    if not gpu:
        torch.set_num_threads(1)
    NLP = stanza.Pipeline("en", package="gum", processors="tokenize,pos,lemma,depparse",
                          tokenize_no_ssplit=True, dir=model_dir, download_method=None,
                          logging_level="ERROR", use_gpu=gpu)


def _parse_gpu(batch):
    """GPU parse; on out-of-memory, free the cache and parse the two halves."""
    import torch
    try:
        return _parse(batch)
    except RuntimeError as e:
        if "out of memory" not in str(e).lower() or len(batch) == 1:
            raise
        torch.cuda.empty_cache()
        h = len(batch) // 2
        return _parse_gpu(batch[:h]) + _parse_gpu(batch[h:])


def _parse(batch):
    doc = NLP("\n\n".join(batch))
    if len(doc.sentences) == len(batch):
        return [stanza_words(s) for s in doc.sentences]
    out = []                                          # fall back to one call per sentence
    for t in batch:
        d = NLP(t)
        out.append([w for s in d.sentences for w in stanza_words(s)] if len(d.sentences) == 1 else None)
    return out


COLS = ["rec", "hb", "ha", "page_id", "rev_before", "rev_after", "ts_after", "anon", "bot", "semi_auto", "minor", "n_removed",
        "n_added", "ratio", "weight", "status", "structure", "marker_b", "marker_a", "group_b", "group_a",
        "role_b", "role_a", "level_b", "level_a", "marker_id_b", "marker_id_a", "touch_u1", "touch_u2", "sent_len_b", "sent_len_a"]
SC = ["isocolon_score", "length_score", "syntax_score", "lexical_score", "word_token_balance", "word_len_1", "word_len_2"]
COLS += [f"{k}_b" for k in SC] + [f"{k}_a" for k in SC]


def main():
    src, prefix, model_dir = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 1     # 0 = one process on the GPU
    t0 = time.time()
    recs = [json.loads(l) for l in gzip.open(src, "rt", encoding="utf-8")]
    uniq = sorted({r["before"] for r in recs} | {r["after"] for r in recs})
    parsed = {}
    if workers == 0:
        _init(model_dir, gpu=True)
        import torch
        device = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none"
        for i in range(0, len(uniq), 2 * BATCH):
            b = uniq[i:i + 2 * BATCH]
            parsed.update(zip(b, _parse_gpu(b)))
    else:
        device = "cpu"
        batches = [uniq[i:i + BATCH] for i in range(0, len(uniq), BATCH)]
        with mp.get_context("spawn" if sys.platform == "darwin" else "fork").Pool(workers, initializer=_init, initargs=(model_dir,)) as pool:
            for b, res in zip(batches, pool.imap(_parse, batches, chunksize=4)):
                parsed.update(zip(b, res))
    t_parse = time.time() - t0
    rng = random.Random(20261129)
    n_rows, n_fail, examples = 0, 0, []
    with gzip.open(prefix + ".pairs.tsv.gz", "wt", encoding="utf-8", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=COLS, delimiter="\t", restval="")
        w.writeheader()
        for rec_i, r in enumerate(recs):                 # rec = line number in the stage-1 file, for lineage joins
            wb, wa = parsed.get(r["before"]), parsed.get(r["after"])
            if wb is None or wa is None:
                n_fail += 1
                continue
            pb, pa = find_pairs(wb), find_pairs(wa)
            hb = hashlib.sha1(r["before"].encode()).hexdigest()[:16]   # text hashes, for chaining rewordings
            ha = hashlib.sha1(r["after"].encode()).hexdigest()[:16]
            for m in match_pairs(wb, pb, wa, pa):
                row = {k: r[k] for k in ("page_id", "rev_before", "rev_after", "ts_after", "anon", "bot", "semi_auto",
                                         "minor", "n_removed", "n_added", "ratio", "weight")}
                row.update({"rec": rec_i, "hb": hb, "ha": ha, "status": m["status"], "sent_len_b": len(wb), "sent_len_a": len(wa),
                            "touch_u1": int(m.get("touch_u1", 0)) if "touch_u1" in m else "",
                            "touch_u2": int(m.get("touch_u2", 0)) if "touch_u2" in m else ""})
                for side, p, words in (("b", m["pa"], wb), ("a", m["pb"], wa)):
                    if p is None:
                        continue
                    row.update({f"marker_{side}": p["marker"], f"marker_id_{side}": p["marker_id"], f"group_{side}": p["group"], f"role_{side}": p["role"],
                                f"level_{side}": p["level"], "structure": p["structure"]})
                    s = score_units(words, p["u1"], p["u2"])
                    row.update({f"{k}_{side}": s[k] for k in SC})
                w.writerow(row)
                n_rows += 1
                if rng.random() < 0.002:
                    ex = dict(row)
                    ex.update({"before": r["before"], "after": r["after"],
                               "u1_b": " ".join(x["form"] for x in wb if m["pa"] and x["id"] in m["pa"]["u1"]),
                               "u2_b": " ".join(x["form"] for x in wb if m["pa"] and x["id"] in m["pa"]["u2"]),
                               "u1_a": " ".join(x["form"] for x in wa if m["pb"] and x["id"] in m["pb"]["u1"]),
                               "u2_a": " ".join(x["form"] for x in wa if m["pb"] and x["id"] in m["pb"]["u2"])})
                    examples.append(ex)
    with gzip.open(prefix + ".examples.jsonl.gz", "wt", encoding="utf-8") as fe:
        for ex in examples:
            fe.write(json.dumps(ex, ensure_ascii=False) + "\n")
    summ = {"source": src.name, "rewordings": len(recs), "unique_sentences": len(uniq), "parse_failures": n_fail,
            "pair_rows": n_rows, "workers": workers, "device": device, "parse_seconds": round(t_parse),
            "sentences_per_second": round(len(uniq) / max(t_parse, 1), 1), "seconds": round(time.time() - t0)}
    Path(prefix + ".stage2.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
