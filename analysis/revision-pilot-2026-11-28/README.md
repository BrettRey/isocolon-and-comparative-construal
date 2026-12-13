# Revision pilot: contrast-marked sentence rewordings in Wikipedia's edit history
<!-- SUMMARY: pilot on one median-size part of the English Wikipedia full-history dump (2026-11-01), run on the Alliance's Fir cluster: how often edits reword a sentence that keeps a contrast or comparison marker, and how length balance around the marker moves · status: pilot done (job 7013399, 43 min); results in run/RESULTS.md (gitignored) · updated: 2026-11-29 -->

Run by Claude Code (claude-opus-5-5) on 2026-11-28, at Brett's request, on Fir through his open SSH connection. It's a follow-up to `../revision-feasibility-2026-11-28/`. GUM's wiki documents give only about 6 revised contrast pairs, so comparisons are found here by construction (a marker that survives the rewording) rather than by eRST label.

## Data

The English Wikipedia full-history dump of 2026-11-01. It has 989 bz2 parts, 1.95 TB in all, with a median part of 1.77 GB.
- **Source:** dumps.wikimedia.org withholds the legacy history files from the 15th to the end of each month during its move to a new format. The parts were fetched from the Umeå mirror (`ftp.acc.umu.se/mirror/wikimedia.org/dumps/`).
- **The pilot part:** `enwiki-20261101-pages-meta-history16.xml-p17691330p17807119.bz2`, the median part.
- **A test part** of 6 MB (`…history9.xml-p3706362p3706896.bz2`): 65 articles, 10,839 revisions and 3,138 reworded sentences, in 10 seconds.

## Method (`pilot_contrast_edits.py`, standard library only)

1. Main-namespace articles only, excluding redirects. Revisions are read in order, with wiki markup stripped and the text split into sentences of 6–80 words.
2. Between consecutive revisions, each sentence that appeared is matched with the most similar sentence that disappeared. A match at least 60% similar but not identical counts as a rewording. Edits that change more than 40 sentences are skipped.
3. For rewordings that keep the same marker (*but*, *, not*, *rather than*, *instead of*, *whereas*, *unlike*, *although* or *though*, and a comparative *… than*), the text is split at the marker. Length balance (shorter side over longer, in words) is compared before and after. Rewordings that keep *and* form the comparison set.
4. Only length balance is measured, a cheap stand-in for the registered composite.

**Known noise** from the test part: quotation marks can break sentence splitting, and *anything but* isn't a contrast.

## On Fir

- **Folder:** `/scratch/brettrey/isocolon-revision-pilot/`.
- **Job:** `run_pilot.sh`, job 7013399, account `def-brettrey_cpu`: 1 CPU, 8 GB, 6 hours at most, stopping itself at 5.5 hours.
- **Output:** `out-median/summary.json`, `deltas.json` and `examples.json`, copied to `run/results/` here.

## Results

Results are in `run/RESULTS.md`, which git ignores, so that study results stay out of the public repo (Brett, 2026-11-29).

## Limits of the design

The pilot can't test the claim, for five reasons:
- **The comparison set isn't neutral.**
  - *and* mostly marks lists, which the paper puts in its broad target family (one of its largest balance effects).
  - *but* mostly marks concession, the paper's contrastive control. Of the GUM *but* pairs matched to gold units, 61% are concession and a third contrast or antithesis (`../revision-study-2026-11-29/README.md`).
  - So the *but*-against-*and* difference compares two relations the hypothesis treats differently, not contrast against a non-target baseline.
- **The measure is length only.** The main paper found that syntactic parallelism (parison), not length, accounts for most of the balance in comparison relations.
- **The sides aren't the units.** Splitting a sentence at its first marker gives sides that aren't the discourse units, and they include material outside what's compared.
- **Most edits aren't about the comparison.** Typo fixes, insertions and citation edits are averaged in with any rewording that sharpens a contrast.
- **The sample is narrow.** These are Wikipedia editors on one slice of articles (page ids from about 2008).

A real test would:
- score the registered composite (with a parse) on both sides;
- restrict to edits that touch the marker's clause;
- compare edits that change the comparison with edits that don't;
- sample parts across the whole dump.
