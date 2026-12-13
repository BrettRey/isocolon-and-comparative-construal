"""Stage 1 of the revision study: candidate sentence rewordings from one Wikipedia history dump part.

Standard library only. Design: README.md. Usage:
  python3 stage1_extract.py DUMP.xml.bz2 OUT.jsonl.gz [max_seconds]

For each main-namespace, non-redirect page, revisions are read in order and identity reverts are
removed. A revision whose SHA-1 equals that of one of the previous 15 surviving revisions restores
that state: the revisions in between are reverted, and both they and the restoring revision drop out.
Consecutive surviving revisions are then compared, as in the pilot. Each sentence that appeared is
matched with the most similar sentence that disappeared, and a match at least 0.6 similar but under
0.995 is a rewording. Edits that change more than 40 sentences are skipped.

A rewording is kept if either wording contains a marker word. Wordings with a rare marker (any but
*and*, *or*, *when*, *after*, *before*, *if*) are all kept. The rest are kept in 1 article in 5,
chosen by a hash of the page id, with weight 5 recorded. Sampling whole articles keeps each
sentence's chain of rewordings intact for the whole-history analysis.
"""
from __future__ import annotations

import bz2
import collections
import difflib
import gzip
import hashlib
import html
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

WINDOW = 15
COMMON = {"and", "or", "when", "after", "before", "if"}
RARE = {"but", "yet", "rather", "nor", "whereas", "although", "though", "while", "since", "because",
        "until", "once", "unless"}
MARKER_RX = re.compile(r"\b(" + "|".join(sorted(COMMON | RARE)) + r")\b", re.I)
KEEP_COMMON = 5                                 # keep common-only rewordings in 1 article in 5
BOT_RX = re.compile(r"bot\b", re.I)
SEMI_RX = re.compile(r"\b(AWB|AutoWikiBrowser|WP:AWB|HG|Huggle|Twinkle|TW|STiki)\b")


# strip_wikitext and sentences: copied unchanged from ../revision-pilot-2026-11-28/pilot_contrast_edits.py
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
    s = re.sub(r"^[=*#:;|!].*$", " ", s, flags=re.M)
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


def markers(s):
    return {m.lower() for m in MARKER_RX.findall(s)}


def keep_weight(page_id, rev_id, before, after):
    mk = markers(before) | markers(after)
    if not mk:
        return 0
    if mk & RARE:
        return 1
    h = int(hashlib.sha1(f"article|{page_id}".encode()).hexdigest()[:8], 16)   # by article, not by rewording
    return KEEP_COMMON if h % KEEP_COMMON == 0 else 0


def diff_records(prev, cur, page, stats):
    removed, added = prev["sents"] - cur["sents"], cur["sents"] - prev["sents"]
    if not removed or not added:
        return []
    if len(removed) > 40 or len(added) > 40:
        stats["edits_skipped_large"] += 1
        return []
    stats["edits_with_sentence_changes"] += 1
    recs = []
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
        w = keep_weight(page["id"], cur["rev"], best, a_s)
        if not w:
            continue
        stats["kept_rewordings_before_revert_filter"] += 1
        recs.append({"page_id": page["id"], "title": page["title"], "rev_before": prev["rev"], "rev_after": cur["rev"],
                     "ts_after": cur["ts"], "user": cur["user"], "anon": cur["anon"], "bot": cur["bot"],
                     "semi_auto": cur["semi"], "minor": cur["minor"], "n_removed": len(removed), "n_added": len(added),
                     "ratio": round(br, 4), "weight": w, "before": best, "after": a_s})
    return recs


def main():
    dump, out = Path(sys.argv[1]), Path(sys.argv[2])
    max_s = float(sys.argv[3]) if len(sys.argv) > 3 else 11 * 3600
    t0 = time.time()
    stats = collections.Counter()
    page, chain, stop = {}, [], False
    fo = gzip.open(out, "wt", encoding="utf-8")

    def emit(state):                                   # rewordings that survived revert filtering
        for r in state["recs"]:
            stats["emitted_rewordings"] += 1
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")

    with bz2.open(dump, "rb") as fh:
        for ev, el in ET.iterparse(fh, events=("start", "end")):
            tag = el.tag.rsplit("}", 1)[-1]
            if ev == "start":
                if tag == "page":
                    page = {"ns": None, "redirect": False, "title": None, "id": None}
                    chain = []
                continue
            if tag == "title":
                page["title"] = el.text
            elif tag == "ns":
                page["ns"] = el.text
            elif tag == "id" and page.get("id") is None and page.get("ns") is not None:
                page["id"] = el.text                       # the page id precedes the first revision
            elif tag == "redirect":
                page["redirect"] = True
            elif tag == "revision":
                if page.get("ns") == "0" and not page.get("redirect"):
                    f = {"rev": None, "ts": None, "user": "", "anon": 0, "minor": 0, "comment": "", "sha1": None, "text": ""}
                    for ch in el:
                        t = ch.tag.rsplit("}", 1)[-1]
                        if t == "id":
                            f["rev"] = ch.text
                        elif t == "timestamp":
                            f["ts"] = ch.text
                        elif t == "minor":
                            f["minor"] = 1
                        elif t == "comment":
                            f["comment"] = ch.text or ""
                        elif t == "sha1":
                            f["sha1"] = ch.text
                        elif t == "text":
                            f["text"] = ch.text or ""
                        elif t == "contributor":
                            for c in ch:
                                ct = c.tag.rsplit("}", 1)[-1]
                                if ct == "username":
                                    f["user"] = c.text or ""
                                elif ct == "ip":
                                    f["user"], f["anon"] = c.text or "", 1
                    stats["revisions"] += 1
                    sha = f["sha1"] or hashlib.sha1(f["text"].encode()).hexdigest()
                    hit = None
                    for j in range(len(chain) - 1, max(-1, len(chain) - 1 - WINDOW), -1):
                        if chain[j]["sha1"] == sha:
                            hit = j
                            break
                    if hit is not None:
                        stats["identity_reverts"] += 1
                        stats["reverted_revisions"] += len(chain) - 1 - hit
                        del chain[hit + 1:]
                    else:
                        cur = {"rev": f["rev"], "ts": f["ts"], "user": f["user"], "anon": f["anon"],
                               "bot": int(bool(BOT_RX.search(f["user"])) and not f["anon"]),
                               "semi": int(bool(SEMI_RX.search(f["comment"]))), "minor": f["minor"],
                               "sha1": sha, "sents": sentences(f["text"]), "recs": []}
                        if chain:
                            cur["recs"] = diff_records(chain[-1], cur, page, stats)
                        chain.append(cur)
                        if len(chain) > WINDOW + 1:
                            emit(chain.pop(0))
                el.clear()
            elif tag == "page":
                for st in chain:
                    emit(st)
                chain = []
                stats["pages_seen"] += 1
                if page.get("ns") == "0" and not page.get("redirect"):
                    stats["articles"] += 1
                el.clear()
                if stats["pages_seen"] % 500 == 0:
                    print(json.dumps({"t": round(time.time() - t0), **stats}), flush=True)
                if time.time() - t0 > max_s:
                    stop = True
                    break
    fo.close()
    summ = {"dump": dump.name, "seconds": round(time.time() - t0), "stopped_early": stop, **stats}
    Path(str(out).replace(".jsonl.gz", ".stage1.json")).write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
