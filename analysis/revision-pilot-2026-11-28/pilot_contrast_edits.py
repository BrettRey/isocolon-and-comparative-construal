"""Pilot on one Wikipedia history dump part: how many edits reword a sentence that keeps a contrast
or comparison marker, and does length balance around the marker change when they do?

Brett, 2026-11-28: run the pilot on Fir ("fir is already connected"). Context: GUM's wiki documents
give only about 6 revised contrast pairs (analysis/revision-feasibility-2026-11-28/), so the
revision question needs Wikipedia's own histories, with comparisons found by construction rather
than by eRST label.

For each main-namespace, non-redirect page in the part, revisions are read in order. Between
consecutive revisions, sentences that disappeared are matched to sentences that appeared, and a
pair at least 60% similar but not identical counts as a reworded sentence. For each reworded
sentence that has the same marker before and after, the text is split at the marker's first
occurrence, and length balance (shorter side / longer side, in words) is compared before and
after. Sentences joined by ", and" / " and " give the comparison set.

This measures length balance only, a cheap stand-in for the registered composite (which needs a
parse). Standard library only. Usage:
  python3 pilot_contrast_edits.py DUMP.xml.bz2 OUTDIR [max_seconds]
"""
from __future__ import annotations

import bz2
import collections
import difflib
import html
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

MARKERS = {
    "but": r"\bbut\b",
    "comma_not": r",\s+not\b",
    "rather_than": r"\brather than\b",
    "instead_of": r"\binstead of\b",
    "whereas": r"\bwhereas\b",
    "unlike": r"\bunlike\b",
    "although": r"\b(?:although|though)\b",
    "comparative_than": r"\b(?:more|less|fewer|[a-z]{3,}er)\s+(?:[a-z']+\s+){0,3}?than\b",
}
CONTROL = {"and": r"(?:,\s+|\s)and\s"}
ALL = {**MARKERS, **CONTROL}
RX = {k: re.compile(v, re.I) for k, v in ALL.items()}


def strip_wikitext(s: str) -> str:
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r"(?s)<ref[^>/]*/>", " ", s)
    s = re.sub(r"(?s)<ref[^>]*>.*?</ref>", " ", s)
    for _ in range(6):
        s2 = re.sub(r"\{\{[^{}]*\}\}", " ", s)
        if s2 == s:
            break
        s = s2
    s = re.sub(r"(?s)\{\|.*?\|\}", " ", s)
    s = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", " ", s, flags=re.I)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"'{2,}", "", s)
    s = re.sub(r"^[=*#:;|!].*$", " ", s, flags=re.M)          # headings, lists, table rows
    return html.unescape(s)


SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def sentences(text: str) -> set[str]:
    out = set()
    for para in strip_wikitext(text).split("\n"):
        for s in SENT.split(" ".join(para.split())):
            n = len(s.split())
            if 6 <= n <= 80:
                out.add(s)
    return out


def balance_at(s: str, rx) -> float | None:
    m = rx.search(s)
    if not m:
        return None
    a = len(s[:m.start()].split())
    b = len(s[m.end():].split())
    if a == 0 or b == 0:
        return None
    return min(a, b) / max(a, b)


def main():
    dump, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    max_s = float(sys.argv[3]) if len(sys.argv) > 3 else 11.5 * 3600
    outdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    stats = collections.Counter()
    by = {k: collections.Counter() for k in ALL}
    deltas = {k: [] for k in ALL}
    added_marker = collections.Counter()
    examples = {k: [] for k in ALL}
    ns_tag = None
    page = {}
    prev = None
    stop = False
    with bz2.open(dump, "rb") as fh:
        for ev, el in ET.iterparse(fh, events=("start", "end")):
            tag = el.tag.rsplit("}", 1)[-1]
            if ev == "start":
                if tag == "page":
                    page = {"ns": None, "redirect": False, "title": None}
                    prev = None
                continue
            if tag == "title":
                page["title"] = el.text
            elif tag == "ns":
                page["ns"] = el.text
            elif tag == "redirect":
                page["redirect"] = True
            elif tag == "revision":
                if page.get("ns") == "0" and not page.get("redirect"):
                    txt = None
                    for ch in el:
                        if ch.tag.rsplit("}", 1)[-1] == "text":
                            txt = ch.text or ""
                    stats["revisions"] += 1
                    cur = sentences(txt)
                    if prev is not None:
                        removed, added = prev - cur, cur - prev
                        if removed and added and len(removed) <= 40 and len(added) <= 40:
                            stats["edits_with_sentence_changes"] += 1
                            for a_s in added:
                                best, br = None, 0.0
                                for r_s in removed:
                                    sm = difflib.SequenceMatcher(None, r_s, a_s, autojunk=False)
                                    if sm.real_quick_ratio() < 0.6 or sm.quick_ratio() < 0.6:
                                        continue
                                    r = sm.ratio()
                                    if r > br:
                                        best, br = r_s, r
                                if best is None or not (0.6 <= br < 0.995):
                                    continue
                                stats["reworded_sentences"] += 1
                                for k, rx in RX.items():
                                    before, after = bool(rx.search(best)), bool(rx.search(a_s))
                                    if after and not before and k in MARKERS:
                                        added_marker[k] += 1
                                    if before and after:
                                        b0, b1 = balance_at(best, rx), balance_at(a_s, rx)
                                        if b0 is None or b1 is None:
                                            continue
                                        d = b1 - b0
                                        by[k]["reworded_with_marker"] += 1
                                        by[k]["balance_up"] += d > 0.05
                                        by[k]["balance_down"] += d < -0.05
                                        deltas[k].append(round(d, 4))
                                        if len(examples[k]) < 25 and abs(d) > 0.05:
                                            examples[k].append({"title": page["title"], "before": best[:400], "after": a_s[:400], "d": round(d, 3)})
                    prev = cur
                el.clear()
            elif tag == "page":
                stats["pages_seen"] += 1
                if page.get("ns") == "0" and not page.get("redirect"):
                    stats["articles"] += 1
                el.clear()
                if stats["pages_seen"] % 200 == 0:
                    print(json.dumps({"t": round(time.time() - t0), **stats}), flush=True)
                if time.time() - t0 > max_s:
                    stop = True
                    break
    summary = {"dump": dump.name, "seconds": round(time.time() - t0), "stopped_early": stop, **stats,
               "markers": {k: {**by[k], "mean_delta": round(sum(deltas[k]) / len(deltas[k]), 4) if deltas[k] else None,
                               "marker_added_in_rewording": added_marker.get(k, 0)} for k in ALL}}
    (outdir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (outdir / "deltas.json").write_text(json.dumps(deltas), encoding="utf-8")
    (outdir / "examples.json").write_text(json.dumps(examples, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
