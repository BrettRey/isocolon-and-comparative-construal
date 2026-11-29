#!/usr/bin/env python3
"""Jev (TypeSafe, pinned jev-1.14.0) as a fourth machine rater (DECISIONS 2026-11-27, Brett: "2 yes").

Jev answers only typed questions, so it can't name terms. It takes:
  - question 1 (is there an opposition between the marked parts, or between words inside them?);
  - a whole-unit version of question 4 (are the opposed parts, or the words that carry the
    opposition, opposites in general?), asked under an explicit premise that there is one;
  - the terms-alone judgment (step 2) on term pairs named by the other raters.
Each question is asked in three wordings in the same request (they run in parallel and can't see
each other), so the pilot also measures how much Jev's answers move with wording. The wordings
follow run_panel.STEP1 / STEP2, with the same examples. "unsure" is left out: Jev's probabilities
carry its uncertainty, and the class rule already counts question 1 "unsure" as no opposition.

The API is stateless with no tools, memory or working folder, so the call is blind by construction.
The state holds the genre, the context sentences, the passage with [A]/[B] marks and the two parts,
exactly as STEP1 shows them.

  python3 analysis/llm-coding-2026-11-27/jev_panel.py pilot [--workers 4]
  python3 analysis/llm-coding-2026-11-27/jev_panel.py terms DIR --pairs FILE [--workers 4]
  python3 analysis/llm-coding-2026-11-27/jev_panel.py q4x DIR    # question 4, direction x option order
  python3 analysis/llm-coding-2026-11-27/jev_panel.py extension --tier 1 [--limit N]   # frozen set, resumable
  python3 analysis/llm-coding-2026-11-27/jev_panel.py extension --tier 0                 # the 200

Outputs go under rater_app/responses/llm-pilot/ (ignored by git); the seal applies as for the
other routes (score_terms.py refuses LLM- ids).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_panel as rp  # noqa: E402

MODEL = "jev-1.14.0"
ATTEMPTS = 5
EXT = rp.ROOT / "rater_app/responses/llm-extension"
EX_OPP = "Two things presented as opposed or contrasting: win / lose, major negotiations / minor adjustments, false hopes / real help. Two different things that are merely side by side don't count."

Q1 = {
    "a": "Is there an opposition between part A and part B, or between words inside them?",
    "b": "Does the passage set part A and part B, or words inside them, against each other as opposed or contrasting?",
    "c": "Are part A and part B, or words inside them, presented as opposed or contrasting?",
}
Q1_CRIT = {"yes": f"Yes. {EX_OPP}", "no": "No. The two parts are merely side by side, or nothing in them is opposed."}

Q4 = {
    "a": "Suppose part A and part B, or words inside them, are opposed. Are the opposed parts or words opposites on their own?",
    "b": "Suppose part A and part B, or words inside them, are opposed. Would the opposed parts or words count as opposites in general, apart from this sentence?",
    "c": "Suppose part A and part B, or words inside them, are opposed. Is it only this sentence that sets the opposed parts or words against each other?",
}
Q4_CRIT = {"opposites": "Yes, they're opposites in general (hot / cold, win / lose)",
           "context": "Only here: the sentence sets them against each other (widgets / the stuff that sustains life)"}
Q4_CRIT_C = {"context": "Yes, only this sentence sets them against each other (widgets / the stuff that sustains life)",
             "opposites": "No, they're opposites in general (hot / cold, win / lose)"}

S2 = {
    "a": "Are `first` and `second` opposites in general, apart from any particular sentence?",
    "b": "Taken on their own, with no sentence around them, are `first` and `second` opposites?",
    "c": "Would `first` and `second` count as opposites in general, or could only a particular sentence set them against each other?",
}
S2_CRIT = {"opposites": "Yes, they're opposites in general (hot / cold, win / lose)",
           "context": "No, only a sentence could set them against each other (widgets / the stuff that sustains life)"}


# Question 4 with the question's direction crossed with option order, and plain option texts
# (no Yes/No prefixes), to separate the two (the pilot's wording c changed both at once).
Q4X_DIR = {
    "opp": "Suppose part A and part B, or words inside them, are opposed. Are the opposed parts or words opposites on their own?",
    "ctx": "Suppose part A and part B, or words inside them, are opposed. Is it only this sentence that sets the opposed parts or words against each other?",
}
Q4X_OPT = {"opposites": "They're opposites in general (hot / cold, win / lose)",
           "context": "Only here: the sentence sets them against each other (widgets / the stuff that sustains life)"}


def q_q4x() -> dict:
    qs = {}
    for dk, instr in Q4X_DIR.items():
        for ok, order in (("of", ["opposites", "context"]), ("cf", ["context", "opposites"])):
            qs[f"q4x_{dk}_{ok}"] = choice(instr, {k: Q4X_OPT[k] for k in order})
    return qs


def choice(instr: str, crit: dict) -> dict:
    return {"type": "choice", "instructions": instr, "criteria": crit}


def q_step1() -> dict:
    qs = {f"q1_{k}": choice(v, Q1_CRIT) for k, v in Q1.items()}
    qs.update({f"q4_{k}": choice(v, Q4_CRIT_C if k == "c" else Q4_CRIT) for k, v in Q4.items()})
    return qs


def q_frozen() -> dict:
    """The set frozen after the pilot (DECISIONS 2026-11-27): question 1 in three wordings,
    question 4 in both directions with plain options and both orders."""
    qs = {f"q1_{k}": choice(v, Q1_CRIT) for k, v in Q1.items()}
    qs.update(q_q4x())
    return qs


def q_step2() -> dict:
    return {f"s2_{k}": choice(v, S2_CRIT) for k, v in S2.items()}


def state_step1(it: dict) -> dict:
    core = "".join(f"[{r['k'].upper()}]{r['t']}[/{r['k'].upper()}]" if r.get("k") else r["t"] for r in it["core"])
    unit = lambda u: re.sub(r"\s*<\*>\s*", " … ", u)
    return {"about": "A passage from an English text. Two adjacent parts are marked: part A between [A] and [/A], "
                     "part B between [B] and [/B]. The sentences before and after are context only.",
            "genre": it["genre"], "before": it["before"] or "(none)", "passage": core,
            "after": it["after"] or "(none)", "part_A": unit(it["u1"]), "part_B": unit(it["u2"])}


def audit(qs: dict) -> list[str]:
    return rp.banned_hits(json.dumps(qs))


def call(state: dict, qs: dict, raw_dir: Path, name: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        sf, qf = Path(td) / "state.json", Path(td) / "questions.json"
        sf.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        qf.write_text(json.dumps(qs, ensure_ascii=False), encoding="utf-8")
        for attempt in range(1, ATTEMPTS + 1):
            if attempt > 1:
                time.sleep(min(60, 2 ** attempt))  # back off on 429/529 and other failures
            t0 = time.time()
            p = subprocess.run(["tsq", "ask", "--raw", "-m", MODEL, "--questions", str(qf), "-f", str(sf)],
                               capture_output=True, text=True, timeout=300)
            secs = time.time() - t0
            (raw_dir / f"{name}.a{attempt}.out").write_text(p.stdout, encoding="utf-8")
            (raw_dir / f"{name}.a{attempt}.err").write_text(p.stderr, encoding="utf-8")
            try:
                r = json.loads(p.stdout)
                if set(r.get("answers", {})) == set(qs):
                    return {"name": name, "ok": True, "attempt": attempt, "secs": round(secs, 2), "resp": r}
            except json.JSONDecodeError:
                pass
        return {"name": name, "ok": False, "attempt": ATTEMPTS, "secs": round(secs, 2), "err": p.stderr[-500:]}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def pilot(workers: int) -> None:
    qs = q_step1()
    if audit(qs):
        sys.exit(f"refused: banned words in the questions: {audit(qs)}")
    items = rp.load_items(rp.PAGES["pilot"])
    d = rp.OUT_BASE["pilot"] / f"jev-pilot-{dt.datetime.now():%Y%m%d-%H%M%S}"
    (d / "raw").mkdir(parents=True)
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda it: call(state_step1(it), qs, d / "raw", it["id"]), items))
    rows, log = [], []
    for it, r in zip(items, res):
        log.append({k: r.get(k) for k in ("name", "ok", "attempt", "secs", "err")} |
                   {"model": r.get("resp", {}).get("model"), "usage": r.get("resp", {}).get("usage")})
        if not r["ok"]:
            continue
        a = r["resp"]["answers"]
        row = {"coder": "LLM-jev", "item_id": it["id"]}
        for k in Q1:
            row[f"p_yes_{k}"] = a[f"q1_{k}"]["probabilities"]["yes"]
        for k in Q4:
            row[f"p_opp_{k}"] = a[f"q4_{k}"]["probabilities"]["opposites"]
        rows.append(row)
    write(d, "codes_step1_jev.tsv", rows)
    (d / "calls.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log), encoding="utf-8")
    manifest(d, "pilot", qs, items=len(items), ok=sum(r["ok"] for r in res), wall=round(time.time() - t0, 1), log=log)


def q4x(d: Path, workers: int) -> None:
    qs = q_q4x()
    if audit(qs):
        sys.exit(f"refused: banned words in the questions: {audit(qs)}")
    items = rp.load_items(rp.PAGES["pilot"])
    (d / "raw_q4x").mkdir(exist_ok=True)
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda it: call(state_step1(it), qs, d / "raw_q4x", it["id"]), items))
    rows, log = [], []
    for it, r in zip(items, res):
        log.append({k: r.get(k) for k in ("name", "ok", "attempt", "secs", "err")} |
                   {"model": r.get("resp", {}).get("model"), "usage": r.get("resp", {}).get("usage")})
        if r["ok"]:
            a = r["resp"]["answers"]
            rows.append({"coder": "LLM-jev", "item_id": it["id"], **{f"p_opp_{q[4:]}": a[q]["probabilities"]["opposites"] for q in qs}})
    write(d, "codes_q4x_jev.tsv", rows)
    with (d / "calls.jsonl").open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(x) + "\n" for x in log))
    manifest(d, "q4x", qs, items=len(items), ok=sum(r["ok"] for r in res), wall=round(time.time() - t0, 1), log=log)


def extension(tier: int, workers: int, limit: int | None) -> None:
    """Frozen questions on one tier of the extension pool (build_extension.py). Resumable: an item
    whose raw reply already parsed is not sent again."""
    qs = q_frozen()
    if audit(qs):
        sys.exit(f"refused: banned words in the questions: {audit(qs)}")
    if tier == 0:  # the 200
        items = rp.load_items(rp.PAGES["full"])[:limit]
        d = rp.OUT_BASE["full"] / "jev-full"
    else:
        items = json.loads((EXT / "extension_items.json").read_text(encoding="utf-8"))["items"]
        by_tier = json.loads((EXT / "manifest.json").read_text())["by_tier"]
        lo = sum(by_tier[str(t)] for t in range(1, tier))
        items = items[lo:lo + by_tier[str(tier)]][:limit]
        d = EXT / f"jev-tier{tier}"
    (d / "raw").mkdir(parents=True, exist_ok=True)

    def done(it):
        f = d / "raw" / f"{it['id']}.json"
        return json.loads(f.read_text()) if f.exists() else None

    todo = [it for it in items if done(it) is None]
    t0 = time.time()

    def one(it):
        r = call(state_step1(it), qs, d / "raw", it["id"])
        if r["ok"]:
            (d / "raw" / f"{it['id']}.json").write_text(json.dumps(r["resp"]), encoding="utf-8")
            for f in (d / "raw").glob(f"{it['id']}.a*"):
                f.unlink()
        return r

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, todo))
    rows, toks, models = [], 0, set()
    for it in items:
        resp = done(it)
        if not resp:
            continue
        toks += resp.get("usage", {}).get("input_tokens", 0)
        models.add(resp.get("model"))
        a = resp["answers"]
        rows.append({"coder": "LLM-jev", "item_id": it["id"],
                     **{f"p_yes_{k}": a[f"q1_{k}"]["probabilities"]["yes"] for k in Q1},
                     **{f"p_opp_{q[4:]}": a[q]["probabilities"]["opposites"] for q in qs if q.startswith("q4x_")}})
    write(d, "codes_jev.tsv", rows)
    m = {"tier": tier, "items": len(items), "coded": len(rows), "sent_this_run": len(todo),
         "failed_this_run": sum(not r["ok"] for r in res), "wall_this_run": round(time.time() - t0, 1),
         "input_tokens_all_coded": toks, "returned_models": sorted(m for m in models if m),
         "questions_sha256": sha(json.dumps(qs, sort_keys=True)), "route": "tsq ask --raw -m " + MODEL}
    (d / "manifest.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps(m, indent=1))


def terms(d: Path, pair_file: Path, workers: int) -> None:
    qs = q_step2()
    if audit(qs):
        sys.exit(f"refused: banned words in the questions: {audit(qs)}")
    norm = lambda s: re.sub(r"\s+", " ", s.strip())
    pairs = sorted({(norm(r["term_1"]), norm(r["term_2"])) for r in csv.DictReader(pair_file.open(), delimiter="\t")
                    if r.get("term_1") and r.get("term_2")})
    (d / "raw2").mkdir(exist_ok=True)
    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda kp: call({"first": kp[1][0], "second": kp[1][1]}, qs, d / "raw2", f"t{kp[0]:03d}"),
                          enumerate(pairs, 1)))
    rows, log = [], []
    for (t1, t2), r in zip(pairs, res):
        log.append({k: r.get(k) for k in ("name", "ok", "attempt", "secs", "err")} |
                   {"model": r.get("resp", {}).get("model"), "usage": r.get("resp", {}).get("usage")})
        if r["ok"]:
            a = r["resp"]["answers"]
            rows.append({"judge": "LLM-jev", "term_1": t1, "term_2": t2,
                         **{f"p_opp_{k}": a[f"s2_{k}"]["probabilities"]["opposites"] for k in S2}})
    write(d, "terms_alone_jev.tsv", rows)
    with (d / "calls.jsonl").open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(x) + "\n" for x in log))
    manifest(d, "terms", qs, pairs=len(pairs), ok=sum(r["ok"] for r in res), wall=round(time.time() - t0, 1), log=log,
             pair_source=str(pair_file))


def write(d: Path, name: str, rows: list[dict]) -> None:
    if not rows:
        return
    with (d / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(rows)


def manifest(d: Path, step: str, qs: dict, log: list, **kw) -> None:
    mf = d / "manifest.json"
    m = json.loads(mf.read_text()) if mf.exists() else {"route": "tsq ask --raw -m " + MODEL, "requested_model": MODEL}
    toks = sum((x.get("usage") or {}).get("input_tokens", 0) for x in log)
    m[step] = kw | {"questions_sha256": sha(json.dumps(qs, sort_keys=True)), "input_tokens": toks,
                    "returned_models": sorted({x.get("model") for x in log if x.get("model")})}
    mf.write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in m[step].items()}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pilot", "terms", "q4x", "extension"])
    ap.add_argument("--tier", type=int)
    ap.add_argument("--limit", type=int)
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--pairs")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "pilot":
        pilot(a.workers)
    elif a.cmd == "extension":
        extension(a.tier, a.workers, a.limit)
    elif a.cmd == "q4x":
        q4x(Path(a.dir), a.workers)
    else:
        terms(Path(a.dir), Path(a.pairs), a.workers)
