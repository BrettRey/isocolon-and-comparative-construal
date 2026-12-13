"""Feasibility count for a revision-history study (Brett, 2026-11-28: "yes, run the feasibility count").

Question: of the GUM pairs in documents taken from wikis with public edit histories, how many
have an earlier, different wording in the page's history before GUM collected it?

For each document (Wikipedia, Wikinews, Wikivoyage, wikiHow), the script:
- reads the sourceURL and dateCollected from the GUM XML header;
- lists the page's revisions up to dateCollected through the MediaWiki API;
- renders the collected revision (a check on the matching) and up to four earlier ones (the first,
  and those a quarter, half and three quarters of the way through the history), via action=parse;
- classifies each pair's two units against each revision:
  - exact: found word for word, after lowercasing and keeping letters and digits only;
  - near: the best-matching stretch is at least 70% similar but not identical, an earlier wording;
  - absent.
A pair counts as "revised" when, in some earlier revision, both units are present and at least
one is near rather than exact.

Output: results/docs.tsv (per document), results/pairs.tsv (per pair: status only, no text),
results/summary.txt. Only counts are written; no wiki text is saved.
Run from the project root: python3 analysis/revision-feasibility-2026-11-28/feasibility.py [max_docs_per_site]
"""
from __future__ import annotations

import csv
import difflib
import glob
import html
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "results"
OUT.mkdir(exist_ok=True)
UA = "isocolon-revision-feasibility/0.1 (research script; low volume)"
SITES = {"en.wikipedia.org": "https://en.wikipedia.org/w/api.php",
         "en.wikinews.org": "https://en.wikinews.org/w/api.php",
         "en.wikivoyage.org": "https://en.wikivoyage.org/w/api.php"}
# wikiHow left out: its api.php returned HTTP 500 to a revisions query (2026-11-28)
MAX_PER_SITE = int(sys.argv[1]) if len(sys.argv) > 1 else 20
TARGET = {"joint-list", "joint-disjunction", "adversative-contrast", "adversative-antithesis"}  # the paper's broad target family (main.tex)


def api(base, **params):
    params.setdefault("format", "json")
    params.setdefault("maxlag", 5)
    url = base + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    err = None
    for attempt in range(5):
        try:
            time.sleep(1.5)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err = e
            wait = int(e.headers.get("Retry-After", "0") or 0) if e.code == 429 else 0
            time.sleep(max(wait, 20 * (attempt + 1)) if e.code in (429, 503) else 3 * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{url[:120]}: {err}")


def norm(s):
    return " ".join(re.sub(r"[^0-9a-z]+", " ", s.lower()).split())


def strip_wikitext(s):
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r"(?s)<ref[^>/]*/>", " ", s)
    s = re.sub(r"(?s)<ref[^>]*>.*?</ref>", " ", s)
    for _ in range(6):                                    # nested templates, innermost first
        s2 = re.sub(r"\{\{[^{}]*\}\}", " ", s)
        if s2 == s:
            break
        s = s2
    s = re.sub(r"(?s)\{\|.*?\|\}", " ", s)            # tables
    s = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", " ", s, flags=re.I)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)   # [[target|text]] -> text
    s = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", s)        # [url text] -> text
    s = re.sub(r"<[^>]+>", " ", s)
    return norm(html.unescape(s))


def page_texts(base, revids):
    out = {}
    for k in range(0, len(revids), 20):
        d = api(base, action="query", prop="revisions", revids="|".join(map(str, revids[k:k + 20])),
                rvprop="ids|content", rvslots="main", formatversion=2)
        for pg in d["query"]["pages"]:
            for rv in pg.get("revisions", []):
                out[rv["revid"]] = strip_wikitext(rv["slots"]["main"].get("content", ""))
    return out


def status(unit, text):
    u = norm(unit)
    if not u:
        return "empty"
    if u in text:
        return "exact"
    sm = difflib.SequenceMatcher(None, u, text, autojunk=False)
    m = sm.find_longest_match(0, len(u), 0, len(text))
    if m.size < 8:
        return "absent"
    start = max(0, m.b - m.a - 10)
    window = text[start:start + len(u) + 20]
    return "near" if difflib.SequenceMatcher(None, u, window, autojunk=False).ratio() >= 0.7 else "absent"


def main():
    docs = {}
    for f in glob.glob(str(ROOT / "data/raw/gum-erst/xml/*.xml")):
        head = open(f, encoding="utf-8").readline()
        g = lambda k: (re.search(k + r'="([^"]*)"', head) or [None, ""])[1]
        url = g("sourceURL")
        site = urllib.parse.urlparse(url).netloc.replace("www.", "")
        if site in SITES:
            docs[g("id")] = dict(url=url, site=site, collected=g("dateCollected"))
    pairs = defaultdict(list)
    for r in csv.DictReader(open(ROOT / "data/derived/gum_erst_adjacent_isocolon_scores.tsv", encoding="utf-8"), delimiter="\t"):
        if r["doc"] in docs:
            pairs[r["doc"]].append(r)
    rng = random.Random(20261128)
    chosen = []
    for site in SITES:
        ids = sorted(d for d in docs if docs[d]["site"] == site)
        chosen += rng.sample(ids, min(MAX_PER_SITE, len(ids)))
    drows, prows = [], []
    for doc in chosen:
        info = docs[doc]
        base = SITES[info["site"]]
        title = urllib.parse.unquote(info["url"].split("/wiki/")[-1] if "/wiki/" in info["url"] else info["url"].rstrip("/").split("/")[-1])
        rec = dict(doc=doc, site=info["site"], collected=info["collected"], pairs=len(pairs[doc]), error="")
        try:
            revs, cont = [], {}
            while True:
                d = api(base, action="query", prop="revisions", titles=title, rvlimit="max", rvprop="ids|timestamp",
                        rvdir="newer", rvend=info["collected"] + "T23:59:59Z", redirects=1, formatversion=2, **cont)
                page = d["query"]["pages"][0]
                revs += page.get("revisions", [])
                if "continue" not in d or len(revs) > 5000:
                    break
                cont = d["continue"]
            rec["revisions_before"] = len(revs)
            if not revs:
                raise RuntimeError("no revisions before dateCollected")
            snap = revs[-1]["revid"]
            n = len(revs)
            idx = sorted({round(q * (n - 1)) for q in (0, 1/8, 2/8, 3/8, 4/8, 5/8, 6/8, 7/8)} - {n - 1})
            earlier = [revs[i]["revid"] for i in idx]
            texts = page_texts(base, [snap] + earlier)
            earlier = [rv for rv in earlier if rv in texts]
            sc = Counter()
            for p in pairs[doc]:
                s_snap = (status(p["unit1_text"], texts[snap]), status(p["unit2_text"], texts[snap]))
                sc["snap_both_exact" if s_snap == ("exact", "exact") else "snap_other"] += 1
                best = "unchanged"
                for rv in earlier:
                    s = (status(p["unit1_text"], texts[rv]), status(p["unit2_text"], texts[rv]))
                    if "absent" not in s and "empty" not in s and "near" in s:
                        best = "revised"
                        break
                    if best == "unchanged" and "absent" in s:
                        best = "added_or_moved"
                if s_snap != ("exact", "exact"):
                    best = "unmatched_at_snapshot"
                sc[best] += 1
                prows.append(dict(doc=doc, site=info["site"], orig_label=p["orig_label"], target=int(p["orig_label"] in TARGET),
                                  snapshot=f"{s_snap[0]}/{s_snap[1]}", history=best))
            rec.update({k: sc[k] for k in ("snap_both_exact", "revised", "unchanged", "added_or_moved", "unmatched_at_snapshot")})
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:200]
        drows.append(rec)
        print(json.dumps(rec), flush=True)
    cols = ["doc", "site", "collected", "pairs", "revisions_before", "snap_both_exact", "revised", "unchanged",
            "added_or_moved", "unmatched_at_snapshot", "error"]
    with open(OUT / "docs.tsv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=cols, delimiter="\t", extrasaction="ignore", restval="")
        w.writeheader(); w.writerows(drows)
    with open(OUT / "pairs.tsv", "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=["doc", "site", "orig_label", "target", "snapshot", "history"], delimiter="\t")
        w.writeheader(); w.writerows(prows)
    lines = []
    for site in SITES:
        ps = [p for p in prows if p["site"] == site]
        ds = [d for d in drows if d["site"] == site]
        c = Counter(p["history"] for p in ps)
        ct = Counter(p["history"] for p in ps if p["target"])
        lines.append(f"{site}: {len(ds)} docs sampled ({sum(1 for d in ds if d['error'])} failed), {len(ps)} pairs; "
                     + ", ".join(f"{k} {v}" for k, v in c.most_common())
                     + f" | target relations: {sum(ct.values())} pairs, revised {ct['revised']}")
    c = Counter(p["history"] for p in prows); ct = Counter(p["history"] for p in prows if p["target"])
    lines.append(f"ALL: {len(prows)} pairs; " + ", ".join(f"{k} {v}" for k, v in c.most_common())
                 + f" | target relations: {sum(ct.values())} pairs, revised {ct['revised']}")
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
