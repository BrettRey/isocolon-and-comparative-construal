# Build integrity pass, 2026-11-22
<!-- SUMMARY: record of the build-integrity pass on main.tex · status: passed after the bibliography layout was fixed · updated: 2026-11-22 -->

Run by Claude Code (claude-fable-5-2) at Brett's instruction, because the ship gate requires it.

## What was found and fixed

`references.bib` was a regular file (36 entries, last changed in May), where the house layout expects a link to the central bibliography. Fixed:

- `references.bib` is now a link to `../../../.house-style/references.bib`.
- The 13 entries of the old file that aren't in the central bibliography were moved, unchanged, to `references-local.bib`. `push_bib.py --dry-run` found no match for them by DOI, by title and year, or by key.
- The other 23 entries are in the central bibliography under the same keys and now come from there. No citation key in `main.tex` changed.
- `references-local.bib`'s own 13 entries have no match in the central bibliography either, so nothing is duplicated.

Effect on the PDF, from a build before and after: the body text is identical, and one line of the reference list changed. Dubremetz and Nivre (2018) now prints "Frontiers in Digital Humanities, 5, Article 10" where it printed "5, 10".

## The procedure's six checks

1. Includes resolve: `manuscript_fingerprint.py` reports no unresolved target.
2. No hardcoded TeX Live path in `main.tex` or `.house-style/preamble.tex`.
3. `references.bib` is the expected link (after the fix above).
4. Full build (xelatex, biber, xelatex, xelatex): 25 pages, exit 0.
5. Log: no undefined citations or references, no missing characters, no overfull boxes, no biber warnings. One benign warning (microtype can't patch `footnote`).
6. `git diff --check` passes.

## Limits

- The link points outside this repository, so a fresh clone of the public repository can't build the PDF without the central bibliography. Sibling projects have the same layout.
- A clean build isn't a correct render. Nobody read the PDF page by page for this pass.
