#!/usr/bin/env python3
"""Blind model panel for the round-2 pairs (PROTOCOL.md in this folder; DECISIONS 2026-11-27).

Step 1 asks each model the coding page's questions 1-5 about one pair, in context. Step 2 asks
each model whether a pair of named terms are opposites, with no sentence. One item per call,
each call a fresh session, run in parallel within each route.

Routes, all probed on 2026-11-27 (PROTOCOL.md, section 3):
  muse    muse exec with shell, writes, web tools, reminders and foreign personal context off
  claude  claude -p in safe mode, user settings excluded, every tool removed
  astra   orx ask to openai/gpt-6.2-astra on OpenRouter (no tools in the request)
Every call runs in an empty, randomly named folder under /private/tmp, because the CLIs show the
model its working-folder path and the session scratchpad's path names the project.

Items come only from the `const DATA` payload of a coding page: rater_app/antithesis_coding.html
(the 40 round-1 calibration pairs, for the pilot) or rater_app/round2_coding.html (the 200). doc
and collection are dropped; no other project file is opened for items. Coders' terms for step 2
(full run only) come from rater_app/responses/round2/clean/. Outputs go under the ignored
rater_app/responses/llm-pilot/ or llm-round2/, which score_terms.py refuses before JOIN_ALLOWED.

Run from the project root:
  python3 analysis/llm-coding-2026-11-27/run_panel.py pilot [--workers 4] [--routes muse,claude,astra]
  python3 analysis/llm-coding-2026-11-27/run_panel.py full  [--runs 3]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ORX = ROOT.parents[2] / "tools" / "openrouter" / "bin" / "orx"
PAGES = {"pilot": ROOT / "rater_app" / "antithesis_coding.html",
         "full": ROOT / "rater_app" / "round2_coding.html"}
OUT_BASE = {"pilot": ROOT / "rater_app" / "responses" / "llm-pilot",
            "full": ROOT / "rater_app" / "responses" / "llm-round2"}
CODER_FILES = [ROOT / "rater_app" / "responses" / "round2" / "clean" / f"{c}_round2.tsv" for c in ("CT", "RL")]

MODELS = {"muse": "muse-wonder-full-1.0", "claude": "claude-opus-5-5", "astra": "openai/gpt-6.2-astra"}
TIMEOUT = 900

SYSTEM = ("You are helping with a coding task on English texts. Answer from the text you are given. "
          "Reply with JSON only, in the format asked for.")

STEP1 = """This passage comes from an English text (genre: {genre}). Two adjacent parts of it are marked: part A between [A] and [/A], part B between [B] and [/B]. The sentences before and after are context only.

Before: {before}
Passage: {core}
After: {after}

Part A: {u1}
Part B: {u2}

Answer these questions about the two marked parts. Code independently, using your own judgment. If you can't decide, choose "unsure" rather than guessing.

1. Is there an opposition between the two parts, or between words inside them?
   Two things presented as opposed or contrasting: win / lose, major negotiations / minor adjustments, false hopes / real help. Two different things that are merely side by side don't count.
   "yes" | "no" | "unsure" (can't decide)

If your answer to 1 is "yes", answer 2 to 5. Otherwise leave them as "".

2. Which words carry it? The two opposed words or short phrases, as they appear.
3. Where are the opposed terms?
   "whole": The two parts as wholes are opposed
   "inside": Words inside the parts are opposed, one in each
   "beyond": At least one term lies outside the marked parts
   "several": There are several oppositions
   "unsure": Can't decide
4. Are they opposites on their own?
   "opposites": Yes, they're opposites in general (hot / cold, win / lose)
   "context": Only here: the sentence sets them against each other (widgets / the stuff that sustains life)
   "unsure": Can't decide
5. How is the opposition used?
   "contrast": To contrast two things (long on words and short on deeds)
   "range": Both ends together, covering a whole range (rich or poor, inside and out)
   "rejected": One is rejected in favour of the other (not X but Y, X instead of Y)
   "scale": Compared on a scale (more X than Y, easier here than there)
   "despite": One holds despite the other (it was raining, but we went anyway; although X, Y)
   "change": A change from one to the other (from X to Y, it used to be X, now Y)
   "difference": The difference itself is the topic (the difference between X and Y)
   "other": Something else
   "unsure": Can't decide

Reply with JSON only:
{{"opposition": "", "term_1": "", "term_2": "", "location": "", "opposites_alone": "", "use": ""}}"""

STEP2 = """Here are two words or phrases.

First: {term_1}
Second: {term_2}

Are they opposites in general, apart from any particular sentence?
   "opposites": Yes, they're opposites in general (hot / cold, win / lose)
   "context": No, only a sentence could set them against each other (widgets / the stuff that sustains life)
   "unsure": Can't decide

Reply with JSON only: {{"opposites_alone": ""}}"""

BANNED = ["isocolon", "balance", "parallel", "antithesis", "gum", "gentle", "erst", "r2-",
          "cathal", "rency", "brett", "hypothes", "predict"]
ALLOWED = {
    "opposition": {"yes", "no", "unsure"},
    "location": {"whole", "inside", "beyond", "several", "unsure", ""},
    "opposites_alone": {"opposites", "context", "unsure", ""},
    "use": {"contrast", "range", "rejected", "scale", "despite", "change", "difference", "other", "unsure", ""},
}
CODE_COLS = ["coder", "round", "item_id", "opposition", "term_1", "term_2", "location", "opposites_alone",
             "use", "classical_antithesis", "notes", "coded_at"]


def sha(text: str | bytes) -> str:
    return hashlib.sha256(text.encode("utf-8") if isinstance(text, str) else text).hexdigest()


def banned_hits(text: str) -> list[str]:
    low = text.lower()
    return [w for w in BANNED if re.search(r"(?<![a-z])" + re.escape(w), low)]


def load_items(page: Path) -> list[dict]:
    """The items exactly as the coding page holds them, minus doc and collection."""
    s = page.read_text(encoding="utf-8")
    m = re.search(r"const DATA = (\{.*?\});\s*\n", s, re.S)
    if not m:
        sys.exit(f"no DATA payload in {page}")
    items = json.loads(m.group(1))["items"]
    return [{k: it.get(k, "") for k in ("id", "genre", "before", "core", "after", "u1", "u2")} for it in items]


def render_step1(it: dict) -> str:
    core = "".join(f"[{r['k'].upper()}]{r['t']}[/{r['k'].upper()}]" if r.get("k") else r["t"] for r in it["core"])
    unit = lambda u: re.sub(r"\s*<\*>\s*", " … ", u)
    return STEP1.format(genre=it["genre"], before=it["before"] or "(none)", core=core,
                        after=it["after"] or "(none)", u1=unit(it["u1"]), u2=unit(it["u2"]))


def check_templates() -> None:
    fixed = SYSTEM + STEP1.format(genre="", before="", core="", after="", u1="", u2="") + STEP2.format(term_1="", term_2="")
    hits = banned_hits(fixed)
    if hits:
        sys.exit(f"refused: banned words in the fixed prompt text: {hits}")


# ---- routes -------------------------------------------------------------------------------

def cmd_for(route: str, prompt: str, ws: str) -> tuple[list[str], str | None]:
    """The command, and what goes on stdin."""
    if route == "muse":
        return (["muse", "exec", "--preset", "empty", "--disable-shell", "--disable-write", "--disable-web-tools",
                 "--no-foreign-personal-context", "--disable-reminders", "--disable-request-user-input",
                 "--contributor-mode", "off", "--no-session-log", "--json", "--model", MODELS["muse"],
                 "--reasoning-effort", "high", "--workspace", ws, SYSTEM + "\n\n" + prompt], None)
    if route == "claude":
        return (["claude", "-p", "--model", MODELS["claude"], "--effort", "high", "--safe-mode",
                 "--setting-sources", "project", "--settings", '{"advisorModel": null}', "--tools", "",
                 "--strict-mcp-config", "--no-session-persistence", "--exclude-dynamic-system-prompt-sections",
                 "--disable-slash-commands", "--system-prompt", SYSTEM, "--output-format", "stream-json",
                 "--verbose"], prompt)
    if route == "astra":
        return ([sys.executable, "-I", str(ORX), "ask", "-m", MODELS["astra"], "-s", SYSTEM, "-e", "high",
                 "--no-fallback", "--no-stream", "--json", "--max-tokens", "32000", "--timeout", str(TIMEOUT)], prompt)
    raise ValueError(route)


def read_route(route: str, out: str) -> dict:
    """Reply text, audit result, reported model and usage from a route's raw output."""
    r = {"text": None, "audit_ok": False, "audit": "", "model": None, "usage": None, "cost": None}
    if route == "muse":
        tool_events, done = [], False
        for line in out.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            t = e.get("payload_type") or ""
            p = e.get("payload") or {}
            if "tool" in t:
                tool_events.append(t)
            if t == "run.terminal.completed":
                done, r["text"] = True, p.get("text")
            if t == "run.usage" and p.get("models"):
                m = p["models"][0]
                r["model"], r["usage"] = m.get("model"), {k: m.get(k) for k in ("input_tokens", "output_tokens", "reasoning_tokens")}
        r["audit_ok"] = done and not tool_events
        r["audit"] = "ok" if r["audit_ok"] else f"tool events {tool_events}" if tool_events else "no completed event"
    elif route == "claude":
        init, tool_uses, result = None, [], None
        for line in out.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "init":
                init = e
            if e.get("type") == "assistant":
                tool_uses += [c.get("name") for c in e["message"].get("content", []) if c.get("type") in ("tool_use", "server_tool_use")]
            if e.get("type") == "result":
                result = e
        clean_init = init is not None and init.get("tools") == [] and not init.get("mcp_servers") and not init.get("skills")
        r["audit_ok"] = clean_init and not tool_uses and result is not None and not result.get("is_error")
        r["audit"] = "ok" if r["audit_ok"] else f"init clean {clean_init}, tool uses {tool_uses}, result {bool(result)}"
        if init:
            r["model"] = init.get("model")
        if result:
            r["text"] = result.get("result")
            u = result.get("usage") or {}
            r["usage"] = {k: u.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens")}
            r["cost"] = result.get("total_cost_usd")
    elif route == "astra":
        try:
            resp = json.loads(out)
        except ValueError:
            r["audit"] = "no JSON response"
            return r
        ch = (resp.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        tools = msg.get("tool_calls") or ch.get("finish_reason") == "tool_calls"
        r["audit_ok"] = bool(ch) and not tools
        r["audit"] = "ok" if r["audit_ok"] else "tool calls in response" if tools else "no choices"
        r["text"] = msg.get("content")
        r["model"] = f"{resp.get('model')} via {resp.get('provider')}"
        u = resp.get("usage") or {}
        r["usage"] = {k: u.get(k) for k in ("prompt_tokens", "completion_tokens")}
        r["cost"] = u.get("cost")
    return r


def parse_answer(text: str | None, step: int) -> dict | None:
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    keys = ["opposition", "term_1", "term_2", "location", "opposites_alone", "use"] if step == 1 else ["opposites_alone"]
    a = {k: str(d.get(k) or "").strip() for k in keys}
    for k in ("opposition", "location", "opposites_alone", "use"):
        if k in a:
            a[k] = a[k].lower().strip('"')
            if a[k] == "can't decide":
                a[k] = "unsure"
            if a[k] not in ALLOWED[k]:
                return None
    if step == 1 and a["opposition"] == "":
        return None
    if step == 2 and a["opposites_alone"] == "":
        return None
    return a


# ---- the run --------------------------------------------------------------------------------

class Run:
    def __init__(self, mode: str, routes: list[str], workers: int):
        self.mode, self.routes, self.workers = mode, routes, workers
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.dir = OUT_BASE[mode] / f"{mode}-{stamp}"
        (self.dir / "raw").mkdir(parents=True)
        (self.dir / "prompts").mkdir()
        self.ws = tempfile.mkdtemp(dir="/private/tmp")
        self.lock = threading.Lock()
        self.calls = open(self.dir / "calls.jsonl", "w", encoding="utf-8")
        self.stopped: set[str] = set()
        self.n = 0

    def log(self, rec: dict) -> None:
        with self.lock:
            self.calls.write(json.dumps(rec, ensure_ascii=False) + "\n")
            self.calls.flush()

    def call(self, route: str, step: int, key: str, run: int, prompt: str) -> dict | None:
        """One question to one model, with one retry; None when it fails twice."""
        psha = sha(prompt)
        (self.dir / "prompts" / f"{psha}.txt").write_text(prompt, encoding="utf-8")
        audit_fails = 0
        for attempt in (1, 2):
            if route in self.stopped:
                return None
            with self.lock:
                self.n += 1
                cid = f"{self.n:05d}"
            cmd, stdin = cmd_for(route, prompt, self.ws)
            t0 = time.time()
            try:
                p = subprocess.run(cmd, input=stdin if stdin is not None else "", capture_output=True, text=True,
                                   cwd=self.ws, timeout=TIMEOUT)
                out, err, rc = p.stdout, p.stderr, p.returncode
            except subprocess.TimeoutExpired as e:
                out, err, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", -9
            secs = round(time.time() - t0, 1)
            (self.dir / "raw" / f"{cid}.out").write_text(out, encoding="utf-8")
            (self.dir / "raw" / f"{cid}.err").write_text(err, encoding="utf-8")
            r = read_route(route, out)
            ans = parse_answer(r["text"], step) if r["audit_ok"] else None
            self.log({"call": cid, "route": route, "requested_model": MODELS[route], "reported_model": r["model"],
                      "step": step, "item": key, "run": run, "attempt": attempt, "prompt_sha256": psha,
                      "seconds": secs, "returncode": rc, "audit_ok": r["audit_ok"], "audit": r["audit"],
                      "parsed": ans is not None, "answer": ans, "usage": r["usage"], "cost": r["cost"],
                      "at": dt.datetime.now().isoformat(timespec="seconds")})
            if not r["audit_ok"] and rc == 0:
                audit_fails += 1
                if audit_fails == 2:
                    with self.lock:
                        self.stopped.add(route)
                    print(f"STOPPED {route}: audit failed twice ({r['audit']})", flush=True)
                    return None
            if ans is not None:
                return ans
        return None

    def fan_out(self, tasks: list[tuple]) -> dict:
        """tasks: (route, step, key, run, prompt). Runs each route's tasks in its own pool."""
        results = {}
        pools = {rt: cf.ThreadPoolExecutor(max_workers=self.workers) for rt in self.routes}
        futs = {pools[t[0]].submit(self.call, *t): t for t in tasks if t[0] in pools}
        done = 0
        for f in cf.as_completed(futs):
            t = futs[f]
            results[(t[0], t[1], t[2], t[3])] = f.result()
            done += 1
            if done % 20 == 0 or done == len(futs):
                print(f"  {done}/{len(futs)} done", flush=True)
        for p in pools.values():
            p.shutdown()
        return results

    def close(self) -> None:
        self.calls.close()


def coder_terms() -> list[tuple[str, str, str]]:
    out = []
    for f in CODER_FILES:
        for r in csv.DictReader(open(f, encoding="utf-8", newline=""), delimiter="\t"):
            if (r.get("item_id") or "").startswith("R2-") and r.get("opposition") == "yes":
                out.append((r["coder"], r["item_id"], r.get("term_1") or "", r.get("term_2") or ""))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["pilot", "full"])
    ap.add_argument("--runs", type=int, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--routes", default="muse,claude,astra")
    ap.add_argument("--limit", type=int, default=0, help="first N items only (smoke test)")
    a = ap.parse_args()
    routes = a.routes.split(",")
    runs = a.runs or (1 if a.mode == "pilot" else 3)
    check_templates()
    items = load_items(PAGES[a.mode])
    if a.limit:
        items = items[:a.limit]
    R = Run(a.mode, routes, a.workers)
    print(f"run folder {R.dir.relative_to(ROOT)}; workspace {R.ws}; {len(items)} items x {runs} runs x {routes}", flush=True)

    prompts = {it["id"]: render_step1(it) for it in items}
    text_hits = {k: banned_hits(v) for k, v in prompts.items() if banned_hits(v)}
    t0 = time.time()
    tasks = [(rt, 1, it["id"], run, prompts[it["id"]]) for run in range(1, runs + 1) for it in items for rt in routes]
    random.Random(20261127).shuffle(tasks)
    s1 = R.fan_out(tasks)
    t1 = time.time()

    with open(R.dir / "codes_step1.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(CODE_COLS)
        for (rt, _, key, run), ans in sorted(s1.items(), key=lambda x: (x[0][0], x[0][3], x[0][2])):
            if ans:
                w.writerow([f"LLM-{rt}-r{run}", "pilot" if a.mode == "pilot" else "round2", key, ans["opposition"],
                            ans["term_1"], ans["term_2"], ans["location"], ans["opposites_alone"], ans["use"],
                            "not asked", "", ""])

    # step 2: every distinct named-term pair, judged once by every model
    sources = [(f"LLM-{rt}-r{run}", key, ans["term_1"], ans["term_2"]) for (rt, _, key, run), ans in s1.items()
               if ans and ans["opposition"] == "yes"]
    if a.mode == "full":
        sources += coder_terms()
    norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
    pairs = sorted({(norm(t1_), norm(t2_)) for _, _, t1_, t2_ in sources if t1_.strip() and t2_.strip()})
    pair_id = {p: f"T{i + 1:04d}" for i, p in enumerate(pairs)}
    tasks2 = [(rt, 2, pair_id[p], 1, STEP2.format(term_1=p[0], term_2=p[1])) for p in pairs for rt in routes]
    random.Random(20261128).shuffle(tasks2)
    s2 = R.fan_out(tasks2) if tasks2 else {}
    t2 = time.time()
    with open(R.dir / "terms_alone.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(["pair_id", "term_1", "term_2", "judge", "opposites_alone"])
        for p in pairs:
            for rt in routes:
                ans = s2.get((rt, 2, pair_id[p], 1))
                w.writerow([pair_id[p], p[0], p[1], f"LLM-{rt}", ans["opposites_alone"] if ans else "missing"])
    with open(R.dir / "term_sources.tsv", "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, delimiter="\t")
        w.writerow(["source", "item_id", "term_1", "term_2", "pair_id"])
        for src, key, x, y in sources:
            w.writerow([src, key, x, y, pair_id.get((norm(x), norm(y)), "")])
    R.close()

    recs = [json.loads(l) for l in open(R.dir / "calls.jsonl", encoding="utf-8")]
    summary = {}
    for rt in routes:
        rr = [x for x in recs if x["route"] == rt]
        summary[rt] = {
            "calls": len(rr), "audit_ok": sum(x["audit_ok"] for x in rr), "parsed": sum(x["parsed"] for x in rr),
            "retries": sum(x["attempt"] == 2 for x in rr),
            "missing_step1": sum(1 for (r_, s_, _, _), v in s1.items() if r_ == rt and v is None),
            "missing_step2": sum(1 for (r_, s_, _, _), v in s2.items() if r_ == rt and v is None),
            "median_seconds": sorted(x["seconds"] for x in rr)[len(rr) // 2] if rr else None,
            "reported_models": sorted({str(x["reported_model"]) for x in rr}),
            "cost_reported": round(sum(x["cost"] or 0 for x in rr), 4),
            "tokens": {k: sum((x["usage"] or {}).get(k) or 0 for x in rr)
                       for k in ("input_tokens", "output_tokens", "reasoning_tokens", "prompt_tokens", "completion_tokens")},
            "stopped": rt in R.stopped,
        }
    ws_left = sorted(p.name for p in Path(R.ws).iterdir())
    vers = {c: subprocess.run(c.split(), capture_output=True, text=True).stdout.strip()
            for c in ("muse --version", "claude --version")}
    manifest = {
        "protocol": "analysis/llm-coding-2026-11-27/PROTOCOL.md", "decisions": "DECISIONS.md, 2026-11-27",
        "mode": a.mode, "runs": runs, "routes": routes, "models_requested": {r: MODELS[r] for r in routes},
        "workers_per_route": a.workers, "workspace": R.ws, "workspace_left_empty": not ws_left, "workspace_contents": ws_left,
        "items": len(items), "term_pairs": len(pairs),
        "seconds": {"step1": round(t1 - t0), "step2": round(t2 - t1)},
        "item_text_banned_word_hits": text_hits, "versions": vers, "summary": summary,
        "sha256": {"runner": sha((HERE / "run_panel.py").read_bytes()), "page": sha(PAGES[a.mode].read_bytes()),
                   "orx": sha(ORX.read_bytes()), "system_prompt": sha(SYSTEM), "step1_template": sha(STEP1),
                   "step2_template": sha(STEP2),
                   **{f.name: sha(f.read_bytes()) for f in sorted(R.dir.glob("*.tsv"))},
                   "calls.jsonl": sha((R.dir / "calls.jsonl").read_bytes())},
    }
    (R.dir / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("workspace_left_empty", "items", "term_pairs", "seconds", "summary")}, indent=1))
    print(f"wrote {R.dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
