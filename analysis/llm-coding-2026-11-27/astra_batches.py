#!/usr/bin/env python3
"""Batches for the model panel: Astra by hand in ChatGPT Temporary Chat (through the clipboard),
Muse and Claude through their CLIs (run_panel.py's blind routes), all three on the same files.

Brett runs Astra 6.2 in ChatGPT himself (2026-11-27), because the OpenRouter account has no
credit and OpenAI's consumer terms bar scripted use of the web app. One pair per chat would
mean 600+ chats for the full run, so Astra gets batches (20 passages, or 50 term pairs) in a
fresh Temporary Chat each, with the same questions as run_panel.py and an instruction to treat
each item on its own. Brett then asked for the same batches on Muse and Claude ("batching would
speed this up and reduce the token overhead"), so all three models get identical prompts. Logged
in DECISIONS, 2026-11-27.

  build1 MODE [--runs N]          step-1 batches from the coding page (pilot: 40 calibration pairs)
  build2 DIR --pairs FILE         step-2 batches from a term_sources.tsv (or several, comma-separated)
  copy DIR NAME                   put batch NAME on the clipboard
  take DIR NAME                   read Astra's reply from the clipboard, save it, check it
  run DIR STEP [--routes muse,claude] [--workers 2]   send every batch of STEP (1 or 2) to the CLI routes
  session DIR STEP                Brett's terminal loop for Astra: clipboard out, reply back, checked, saved
  finish DIR                      write codes_step1.tsv / terms_alone.tsv / term_sources.tsv and a manifest

Batches, the key (batch, number -> item id) and replies stay under the ignored
rater_app/responses/llm-pilot/ or llm-round2/. Run from the project root.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_panel as rp  # noqa: E402

B1, B2 = 20, 50
QUESTIONS = rp.STEP1.split("Answer these questions about the two marked parts.", 1)[1].split("Reply with JSON only:", 1)[0]

HEAD1 = (rp.SYSTEM + "\n\n"
         "Below are {k} passages from English texts, numbered 1 to {k}. In each, two adjacent parts are marked: "
         "part A between [A] and [/A], part B between [B] and [/B]. The sentences before and after are context only. "
         "Treat each passage on its own: your answers for one passage shouldn't depend on the others.\n\n"
         "For each passage, answer these questions about its two marked parts." + QUESTIONS +
         "Reply with JSON only: an array of {k} objects, one per passage, in order:\n"
         '[{{"n": 1, "opposition": "", "term_1": "", "term_2": "", "location": "", "opposites_alone": "", "use": ""}}, ...]\n')

HEAD2 = (rp.SYSTEM + "\n\n"
         "Below are {k} pairs of words or phrases, numbered 1 to {k}. For each pair: are they opposites in general, "
         "apart from any particular sentence? Judge each pair on its own.\n"
         '   "opposites": Yes, they\'re opposites in general (hot / cold, win / lose)\n'
         '   "context": No, only a sentence could set them against each other (widgets / the stuff that sustains life)\n'
         '   "unsure": Can\'t decide\n\n'
         "Reply with JSON only: an array of {k} objects, in order:\n"
         '[{{"n": 1, "opposites_alone": ""}}, ...]\n')


def passage(it: dict, n: int) -> str:
    core = "".join(f"[{r['k'].upper()}]{r['t']}[/{r['k'].upper()}]" if r.get("k") else r["t"] for r in it["core"])
    unit = lambda u: re.sub(r"\s*<\*>\s*", " … ", u)
    return (f"=== Passage {n} (genre: {it['genre']}) ===\nBefore: {it['before'] or '(none)'}\nPassage: {core}\n"
            f"After: {it['after'] or '(none)'}\nPart A: {unit(it['u1'])}\nPart B: {unit(it['u2'])}\n")


def check_heads() -> None:
    hits = rp.banned_hits(HEAD1.format(k=1) + HEAD2.format(k=1))
    if hits:
        sys.exit(f"refused: banned words in the fixed batch text: {hits}")


def build1(mode: str, runs: int) -> None:
    check_heads()
    items = rp.load_items(rp.PAGES[mode])
    d = rp.OUT_BASE[mode] / f"astra-{mode}-{dt.datetime.now():%Y%m%d-%H%M%S}"
    (d / "batches").mkdir(parents=True)
    (d / "replies").mkdir()
    key, hits = [], {}
    for run in range(1, runs + 1):
        order = items[:]
        random.Random(20261127 + run).shuffle(order)
        for b in range(0, len(order), B1):
            chunk = order[b:b + B1]
            name = f"s1-r{run}-b{b // B1 + 1:02d}"
            body = "\n".join(passage(it, n) for n, it in enumerate(chunk, 1))
            hits.update({it["id"]: rp.banned_hits(passage(it, 0)) for it in chunk if rp.banned_hits(passage(it, 0))})
            (d / "batches" / f"{name}.txt").write_text(HEAD1.format(k=len(chunk)) + "\n" + body, encoding="utf-8")
            key += [{"batch": name, "n": n, "item": it["id"], "run": run} for n, it in enumerate(chunk, 1)]
    (d / "key.json").write_text(json.dumps({"mode": mode, "step": 1, "key": key, "item_text_banned_word_hits": hits}, indent=1), encoding="utf-8")
    print(f"{d.relative_to(rp.ROOT)}: {len({k['batch'] for k in key})} batches")


def build2(d: Path, pair_files: str) -> None:
    """Step-2 batches for every term pair not already batched; can be run again as new terms come in."""
    check_heads()
    norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
    key = json.loads((d / "key.json").read_text(encoding="utf-8"))
    k2 = key.get("step2", [])
    have = {(k["term_1"], k["term_2"]) for k in k2}
    pairs = set()
    for f in pair_files.split(","):
        for r in csv.DictReader(open(f, encoding="utf-8", newline=""), delimiter="\t"):
            pr = (norm(r["term_1"]), norm(r["term_2"]))
            if pr[0] and pr[1] and pr not in have:
                pairs.add(pr)
    pairs = sorted(pairs)
    random.Random(20261128 + len(k2)).shuffle(pairs)
    start = len({k["batch"] for k in k2})
    for b in range(0, len(pairs), B2):
        chunk = pairs[b:b + B2]
        name = f"s2-b{start + b // B2 + 1:02d}"
        body = "\n".join(f"{n}. First: {x} | Second: {y}" for n, (x, y) in enumerate(chunk, 1))
        (d / "batches" / f"{name}.txt").write_text(HEAD2.format(k=len(chunk)) + "\n" + body + "\n", encoding="utf-8")
        k2 += [{"batch": name, "n": n, "term_1": x, "term_2": y} for n, (x, y) in enumerate(chunk, 1)]
        print(f"{name}: {len(chunk)} pairs")
    key["step2"] = k2
    (d / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"{len(pairs)} new term pairs")


def check(d: Path, name: str, text: str) -> tuple[list, list[str]]:
    key = json.loads((d / "key.json").read_text(encoding="utf-8"))
    rows = [k for k in key["key"] + key.get("step2", []) if k["batch"] == name]
    step = 1 if name.startswith("s1") else 2
    m = re.search(r"\[.*\]", text, re.S)
    problems, got = [], []
    try:
        arr = json.loads(m.group(0)) if m else None
    except ValueError:
        arr = None
    if not isinstance(arr, list):
        return [], ["no JSON array in the reply"]
    by_n = {int(o.get("n", -1)): o for o in arr if isinstance(o, dict) and str(o.get("n", "")).isdigit()}
    for r in rows:
        o = by_n.get(r["n"])
        a = rp.parse_answer(json.dumps(o), step) if o else None
        if a is None:
            problems.append(f"item {r['n']} missing or invalid")
        got.append((r, a))
    if len(arr) != len(rows):
        problems.append(f"{len(arr)} objects for {len(rows)} items")
    return got, problems


def unescape(text: str) -> str:
    """Undo the escapes a chat window adds when a reply is pasted as markdown."""
    return text.replace("\\\n", "\n").replace("&#x20;", " ").replace("\\[", "[").replace("\\]", "]")


def session(d: Path, step: int) -> None:
    """Interactive loop for Brett's terminal: each batch's prompt goes on the clipboard; he runs it
    in a fresh ChatGPT Temporary Chat, copies the reply, presses Enter; the reply is checked and
    saved. Resumable: batches with a valid saved reply are skipped."""
    names = sorted(f.stem for f in (d / "batches").glob(f"s{step}-*.txt"))
    out = d / "replies" / "astra"
    out.mkdir(parents=True, exist_ok=True)

    def valid(n):
        f = out / f"{n}.txt"
        return f.exists() and not check(d, n, f.read_text(encoding="utf-8"))[1]

    todo = [n for n in names if not valid(n)]
    print(f"{len(names) - len(todo)} of {len(names)} batches already done; {len(todo)} to go.")
    print("For each: paste into a NEW Temporary Chat (gpt-6.2, thinking high, no web search),")
    print("copy the reply with ChatGPT's copy button, then press Enter here. s = skip, q = quit.\n")
    for i, n in enumerate(todo, 1):
        prompt = (d / "batches" / f"{n}.txt").read_text(encoding="utf-8")
        subprocess.run(["pbcopy"], input=prompt, text=True, check=True)
        while True:
            ans = input(f"[{i}/{len(todo)}] {n} is on the clipboard. Enter when you've copied the reply: ").strip().lower()
            if ans == "q":
                return
            if ans == "s":
                break
            text = unescape(subprocess.run(["pbpaste"], capture_output=True, text=True).stdout)
            if text.startswith(rp.SYSTEM) or text.strip() == prompt.strip():
                print("  The clipboard still holds the prompt, not the reply. Copy the reply and press Enter.")
                continue
            got, problems = check(d, n, text)
            if problems:
                print(f"  Not saved: {problems[:3]}. Re-copy the whole reply and press Enter, or s to skip.")
                continue
            (out / f"{n}.txt").write_text(text, encoding="utf-8")
            print(f"  saved: {len(got)} answers valid")
            break
    left = [n for n in names if not valid(n)]
    print("All done." if not left else f"Still to do: {', '.join(left)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build1", "build2", "copy", "take", "run", "finish", "session"])
    ap.add_argument("arg")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--pairs", default="")
    ap.add_argument("--routes", default="muse,claude")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.cmd == "build1":
        return build1(a.arg, a.runs)
    d = Path(a.arg)
    if a.cmd == "build2":
        return build2(d, a.pairs)
    if a.cmd == "copy":
        subprocess.run(["pbcopy"], input=(d / "batches" / f"{a.name}.txt").read_text(encoding="utf-8"), text=True, check=True)
        print(f"{a.name} is on the clipboard")
    elif a.cmd == "take":
        text = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout
        if text.startswith(rp.SYSTEM):
            sys.exit("the clipboard still holds the batch itself, not the reply")
        (d / "replies" / "astra").mkdir(parents=True, exist_ok=True)
        (d / "replies" / "astra" / f"{a.name}.txt").write_text(text, encoding="utf-8")
        got, problems = check(d, a.name, text)
        print(f"{a.name}: {sum(1 for _, x in got if x)} of {len(got)} answers valid" + (f"; problems: {problems}" if problems else ""))
    elif a.cmd == "run":
        run_cli(d, int(a.name), a.routes.split(","), a.workers)
    elif a.cmd == "finish":
        finish(d)
    elif a.cmd == "session":
        session(d, int(a.name))


def run_cli(d: Path, step: int, routes: list[str], workers: int) -> None:
    """Every batch of one step to each CLI route, with run_panel.py's audit; one retry per batch."""
    import concurrent.futures as cf
    import tempfile
    import time
    ws = tempfile.mkdtemp(dir="/private/tmp")
    names = sorted(p.stem for p in (d / "batches").glob(f"s{step}-*.txt"))
    log = open(d / "calls.jsonl", "a", encoding="utf-8")

    def one(route: str, name: str) -> str:
        body = (d / "batches" / f"{name}.txt").read_text(encoding="utf-8")
        prompt = body[len(rp.SYSTEM):].lstrip("\n") if body.startswith(rp.SYSTEM) else body
        (d / "replies" / route).mkdir(parents=True, exist_ok=True)
        for attempt in (1, 2):
            cmd, stdin = rp.cmd_for(route, prompt, ws)
            t0 = time.time()
            try:
                p = subprocess.run(cmd, input=stdin or "", capture_output=True, text=True, cwd=ws, timeout=1800)
                out, err, rc = p.stdout, p.stderr, p.returncode
            except subprocess.TimeoutExpired:
                out, err, rc = "", "timeout", -9
            raw = d / "replies" / route / f"{name}.a{attempt}"
            raw.with_suffix(f".a{attempt}.out").write_text(out, encoding="utf-8")
            raw.with_suffix(f".a{attempt}.err").write_text(err, encoding="utf-8")
            r = rp.read_route(route, out)
            got, problems = check(d, name, r["text"] or "") if r["audit_ok"] else ([], [f"audit: {r['audit']}"])
            log.write(json.dumps({"route": route, "batch": name, "attempt": attempt, "returncode": rc,
                                  "seconds": round(time.time() - t0, 1), "audit_ok": r["audit_ok"], "audit": r["audit"],
                                  "reported_model": r["model"], "usage": r["usage"], "cost": r["cost"],
                                  "problems": problems, "at": dt.datetime.now().isoformat(timespec="seconds")}) + "\n")
            log.flush()
            if r["audit_ok"] and not problems:
                (d / "replies" / route / f"{name}.txt").write_text(r["text"], encoding="utf-8")
                return f"{route} {name}: ok"
            if not r["audit_ok"] and rc == 0 and attempt == 2:
                return f"{route} {name}: STOP, audit failed twice ({r['audit']})"
        if r["text"] and r["audit_ok"]:
            (d / "replies" / route / f"{name}.txt").write_text(r["text"], encoding="utf-8")
        return f"{route} {name}: problems after retry: {problems}"

    with cf.ThreadPoolExecutor(max_workers=workers * len(routes)) as ex:
        for res in ex.map(lambda t: one(*t), [(rt, nm) for nm in names for rt in routes]):
            print(res, flush=True)
    log.close()
    left = list(Path(ws).iterdir())
    print(f"workspace {ws} left empty: {not left}")


def finish(d: Path) -> None:
    key = json.loads((d / "key.json").read_text(encoding="utf-8"))
    names = sorted({k["batch"] for k in key["key"] + key.get("step2", [])})
    routes = sorted(p.name for p in (d / "replies").iterdir() if p.is_dir())
    s1, s2, status = [], [], {}
    for rt in routes:
        for nm in names:
            f = d / "replies" / rt / f"{nm}.txt"
            if not f.exists():
                status[f"{rt} {nm}"] = "no reply"
                continue
            got, problems = check(d, nm, f.read_text(encoding="utf-8"))
            status[f"{rt} {nm}"] = problems or "ok"
            (s1 if nm.startswith("s1") else s2).extend((rt, r, x) for r, x in got)
    with open(d / "codes_step1.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(rp.CODE_COLS)
        for rt, r, x in s1:
            if x:
                w.writerow([f"LLM-{rt}-r{r['run']}", "pilot" if key["mode"] == "pilot" else "round2", r["item"],
                            x["opposition"], x["term_1"], x["term_2"], x["location"], x["opposites_alone"], x["use"],
                            "not asked", "", ""])
    with open(d / "terms_alone.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(["term_1", "term_2", "judge", "opposites_alone"])
        for rt, r, x in s2:
            w.writerow([r["term_1"], r["term_2"], f"LLM-{rt}", x["opposites_alone"] if x else "missing"])
    with open(d / "term_sources.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(["source", "item_id", "term_1", "term_2"])
        for rt, r, x in s1:
            if x and x["opposition"] == "yes":
                w.writerow([f"LLM-{rt}-r{r['run']}", r["item"], x["term_1"], x["term_2"]])
    man = {"routes": {"astra": "ChatGPT Temporary Chat (Unpersonalized), pasted by Brett",
                      "muse": "run_panel.cmd_for('muse')", "claude": "run_panel.cmd_for('claude')"},
           "batch_status": status,
           "sha256": {str(p.relative_to(d)): rp.sha(p.read_bytes()) for p in sorted(d.rglob("*"))
                      if p.is_file() and p.name != "manifest.json"}}
    (d / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
