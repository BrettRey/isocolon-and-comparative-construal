#!/usr/bin/env python3
"""Validate and merge returns from the round-2 coding page (``rater_app/round2_coding.html``).

Save each return (Copy my codes, Save codes as a file, or a table rebuilt from a
Word paste) as ``<CODER>_<anything>.tsv`` in ``rater_app/responses/round2/``,
which is ignored by Git. For each coder the script keeps the row with the latest
``coded_at`` per item, checks every row against the item list and the page's
allowed answers, and writes one clean file per coder to
``rater_app/responses/round2/clean/``.

It reads only ``item_id`` and ``batch`` from ``round2_key.tsv``. It never reads
the relation labels, strata or balance scores, so running it doesn't unblind
anyone and isn't an analysis: no codes are joined to labels or scores here.

It also flags pairs whose two terms differ only by a negator (*see* / *not see*).
Under the coding rule of 2026-10-23 these count as oppositions, and the analysis
reports them separately because such pairs repeat a word by definition
(DECISIONS.md, 2026-10-23). Prefix pairs (*happy* / *unhappy*) are listed for
information only.

Two handling rules (DECISIONS.md, 2026-11-01), applied to every coder:

- follow-up answers count only when the opposition answer is yes. The page hides the
  follow-ups when that answer changes from yes but keeps their values, so they're
  blanked in the clean file (the returns themselves are left as they came);
- an item coded yes with exactly one opposed term is kept and listed; it gets no local
  span (``term_spans.py`` records the blank term as ``empty``).
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESP = ROOT / "rater_app" / "responses" / "round2"
KEY = ROOT / "rater_app" / "responses" / "round2_key.tsv"

COLUMNS = ["coder", "round", "item_id", "opposition", "term_1", "term_2", "location",
           "opposites_alone", "use", "classical_antithesis", "notes", "coded_at"]
ALLOWED = {
    "opposition": {"yes", "no", "unsure"},
    "location": {"whole", "inside", "beyond", "several", "unsure"},
    "opposites_alone": {"opposites", "context", "unsure"},
    "use": {"contrast", "range", "rejected", "scale", "despite", "change", "difference", "other", "unsure"},
    "classical_antithesis": {"yes", "no", "unsure"},
}
FOLLOWUPS = ["term_1", "term_2", "location", "opposites_alone", "use"]
COMPARED = ["opposition", *FOLLOWUPS, "classical_antithesis", "notes"]

NEGATORS = {"not", "no", "never", "n't"}
CONTRACTIONS = {"can't": "can", "cannot": "can", "won't": "will", "shan't": "shall"}
PREFIXES = ("un", "non", "dis", "in", "im", "il", "ir")


def read_key() -> dict[str, str]:
    with KEY.open(encoding="utf-8", newline="") as fh:
        return {row["item_id"]: row["batch"] for row in csv.DictReader(fh, delimiter="\t")}


def read_return(path: Path) -> tuple[list[dict[str, str]], dict[str, str], list[str]]:
    rows, meta, problems = [], {}, []
    header = None
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if line.startswith("# "):
            name, _, value = line[2:].partition("\t")
            meta[name.strip()] = value.strip()
            continue
        cells = line.split("\t")
        if header is None:
            header = cells
            if header != COLUMNS:
                problems.append(f"{path.name}: unexpected header {header}")
            continue
        if len(cells) != len(header):
            problems.append(f"{path.name}:{n}: {len(cells)} fields, expected {len(header)}")
            continue
        row = dict(zip(header, (c.strip() for c in cells)))
        row["source_file"] = path.name
        rows.append(row)
    return rows, meta, problems


def tokens(term: str) -> list[str]:
    t = term.lower().replace("’", "'")
    for k, v in CONTRACTIONS.items():
        t = re.sub(rf"\b{k}\b", f"{v} n't", t)
    t = re.sub(r"(\w)n't\b", r"\1 n't", t)
    return [w for w in re.findall(r"[a-z0-9]+(?:'[a-z]+)?|n't", t)]


def negation_flag(t1: str, t2: str) -> str:
    a, b = tokens(t1), tokens(t2)
    if not a or not b or a == b:
        return ""
    a_core = [w for w in a if w not in NEGATORS]
    b_core = [w for w in b if w not in NEGATORS]
    if a_core and a_core == b_core:
        return "negator"
    if len(a) == len(b) == 1:
        x, y = sorted([a[0], b[0]], key=len)
        if any(y == p + x for p in PREFIXES):
            return "prefix"
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--coder", help="only this coder id (e.g. CT)")
    args = ap.parse_args()

    key = read_key()
    batches = sorted(set(key.values()), key=int)
    files = sorted(p for p in RESP.glob("*.tsv") if p.is_file())
    by_coder: dict[str, list[dict[str, str]]] = defaultdict(list)
    meta_by_coder: dict[str, list[tuple[str, dict[str, str]]]] = defaultdict(list)
    problems: list[str] = []
    for path in files:
        rows, meta, probs = read_return(path)
        problems += probs
        coders = {r["coder"] for r in rows}
        for r in rows:
            by_coder[r["coder"]].append(r)
        newest = max((r["coded_at"] for r in rows), default="")
        for c in coders:
            meta_by_coder[c].append((newest, path.name, meta))

    out_dir = RESP / "clean"
    out_dir.mkdir(exist_ok=True)
    for coder in sorted(by_coder):
        if args.coder and coder != args.coder:
            continue
        print(f"\n=== {coder}: {len(by_coder[coder])} rows from "
              f"{len({r['source_file'] for r in by_coder[coder]})} file(s)")
        versions: dict[str, list[dict[str, str]]] = defaultdict(list)
        for r in by_coder[coder]:
            versions[r["item_id"]].append(r)

        final, changes = {}, []
        for item, vs in versions.items():
            vs = sorted(vs, key=lambda r: r["coded_at"])
            final[item] = vs[-1]
            for old in vs[:-1]:
                diff = [f"{f}: {old[f] or '-'} -> {vs[-1][f] or '-'}"
                        for f in COMPARED if old[f] != vs[-1][f]]
                if diff:
                    changes.append((item, old["source_file"], diff))

        issues = [p for p in problems]
        stale, one_term = [], []
        unknown = sorted(i for i in final if i not in key)
        if unknown:
            issues.append(f"item ids not in the key: {unknown}")
        for item, r in sorted(final.items()):
            if r["round"] != "round2":
                issues.append(f"{item}: round = {r['round']!r}")
            for f, allowed in ALLOWED.items():
                if r[f] and r[f] not in allowed:
                    issues.append(f"{item}: {f} = {r[f]!r} not allowed")
            if not r["opposition"]:
                issues.append(f"{item}: opposition blank")
            if not r["classical_antithesis"]:
                issues.append(f"{item}: classical_antithesis blank")
            if r["opposition"] == "yes":
                blank_terms = [f for f in ("term_1", "term_2") if not r[f]]
                if len(blank_terms) == 1:
                    one_term.append(item)
                missing = [f for f in FOLLOWUPS if not r[f] and not (len(blank_terms) == 1 and f in blank_terms)]
                if missing:
                    issues.append(f"{item}: opposition yes but blank {missing}")
            elif any(r[f] for f in FOLLOWUPS):
                stale.append(item)

        # Rule (1): follow-ups count only when opposition is yes. Copy, so the
        # revision comparison above keeps the values as returned.
        for item in stale:
            final[item] = {**final[item], **{f: "" for f in FOLLOWUPS}}

        print("Coverage by batch:")
        for b in batches:
            ids = [i for i, bb in key.items() if bb == b]
            done = [i for i in ids if i in final]
            print(f"  batch {b}: {len(done)}/{len(ids)}")
        print("Validation:", "no problems" if not issues else f"{len(issues)} problem(s)")
        for s in issues:
            print("  -", s)
        print("Handling rules applied (DECISIONS.md, 2026-11-01):")
        print(f"  follow-ups blanked because opposition isn't yes: {len(stale)}"
              + (f" ({', '.join(stale)})" if stale else ""))
        print(f"  opposition yes with one term only (kept; no local span): {len(one_term)}"
              + (f" ({', '.join(one_term)})" if one_term else ""))

        print("Tallies (all items coded; no labels joined):")
        for f in ["opposition", "location", "opposites_alone", "use", "classical_antithesis"]:
            c = Counter(r[f] or "(blank)" for r in final.values())
            print(f"  {f}: " + ", ".join(f"{k} {v}" for k, v in c.most_common()))

        flags = {i: negation_flag(r["term_1"], r["term_2"])
                 for i, r in final.items() if r["opposition"] == "yes"}
        for kind in ("negator", "prefix"):
            hits = sorted(i for i, f in flags.items() if f == kind)
            print(f"Terms differing only by {'a negator' if kind == 'negator' else 'a negative prefix (info only)'}: "
                  f"{len(hits)}")
            for i in hits:
                print(f"  {i}: {final[i]['term_1']!r} / {final[i]['term_2']!r}")

        print(f"Revised items (an earlier version in another file differs): {len(changes)}")
        for item, src, diff in sorted(changes):
            print(f"  {item} (earlier: {src}): " + "; ".join(diff))

        latest_meta: dict[str, str] = {}
        for _newest, _name, meta in sorted(meta_by_coder[coder], key=lambda t: t[:2]):
            latest_meta.update(meta)  # the return with the newest code wins
        out = out_dir / f"{coder}_round2.tsv"
        with out.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n")
            w.writerow(["coder", "batch", *COLUMNS[2:], "negation_flag", "source_file"])
            for item in sorted(final, key=lambda i: int(i.split("-")[1])):
                r = final[item]
                w.writerow([coder, key.get(item, ""), *[r[c] for c in COLUMNS[2:]],
                            flags.get(item, ""), r["source_file"]])
            for k, v in latest_meta.items():
                fh.write(f"# {k}\t{v}\n")
        print(f"Wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
