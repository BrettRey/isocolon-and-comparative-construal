# Feasibility count: GUM pairs with earlier wordings in wiki edit histories
<!-- SUMMARY: how many GUM pairs from Wikipedia, Wikinews and Wikivoyage documents have an earlier, different wording in the page history before GUM collected it; 417 of 2,682 matched pairs (16%, a floor), but only 57 in the paper's target family, 50 of them lists · status: feasibility count done · updated: 2026-11-28 -->

Run by Claude Code (claude-opus-5-5) on 2026-11-28 (Brett: "yes, run the feasibility count"). The question was whether the brief's secondary study can be done on GUM: did writers add or sharpen balance when they revised? It needs no participants, only public edit histories.

**Script:** `feasibility.py`. **Results:** `results/` (counts only, no wiki text). It covers every GUM document taken from Wikipedia, Wikinews or Wikivoyage (81 documents).

**Left out:**
- **wikiHow:** its `api.php` returned HTTP 500 to a revisions query.
- **Wikisource:** its edits are transcription fixes, not authors' revisions.

**Method.**
1. Read each document's `sourceURL` and `dateCollected` from the GUM XML header.
2. List the page's revisions up to the collection date.
3. Fetch the collected revision and eight earlier ones spread through the history (the first, then each eighth) as raw wikitext, with the markup stripped.
4. Compare each pair's two units after lowercasing and keeping letters and digits.
5. **Revised** means that in some sampled earlier revision both units are present and at least one is at least 70% similar to its final form but not identical.

## Results

79 of the 81 documents worked. Two failed because the page had no revision before the GUM collection date.

| Site | Pairs | Matched in the collected revision | Revised: target family | Revised: other relations |
|---|---|---|---|---|
| Wikinews | 2,066 | 1,474 (71%) | 20 of 173 (12%) | 113 of 1,301 (9%) |
| Wikipedia | 846 | 601 (71%) | 14 of 91 (15%) | 129 of 510 (25%) |
| Wikivoyage | 771 | 607 (79%) | 23 of 96 (24%) | 118 of 511 (23%) |
| **All** | **3,683** | **2,682 (73%)** | **57 of 360 (16%)** | **360 of 2,322 (16%)** |

The target family is the paper's broad family: `adversative-antithesis`, `adversative-contrast`, `joint-disjunction` and `joint-list` (`main.tex`).

Of the 57 revised target-family pairs, **50 are lists**, 6 contrasts and 1 antithesis. There are no disjunctions.

## What it means

1. **There's enough for lists, not for comparison proper.** A study of whether pairs gain balance on revision could compare about 50 revised list pairs with about 360 revised pairs from other relations. With 6 contrasts and 1 antithesis, it can say nothing about contrast or antithesis, the relations closest to Fahnestock's comparison.
2. **These are floors.** Only eight revisions per page were sampled, so wordings revised between samples are missed. Every revision before collection would find more, as would including revisions after collection, where a pair's text persists, and better wikitext rendering for the 27% of pairs not matched in the collected revision. Even tripled, contrast would stay at about 20 pairs.
3. **"Revised" includes small edits.** A changed word counts. The real test needs each earlier wording parsed and scored for balance, to see how many revisions moved balance at all.
4. **Wikinews contributes least,** despite having the most pairs. Its articles are mostly written once and then frozen. Wikipedia and Wikivoyage are reworked more.

## If pursued

- A dense pass over every revision, with balance scored on each earlier wording by the same automatic parser.
- **The estimand:** the change in balance from the first-seen wording to the collected wording, for list pairs against other pairs, with documents as a grouping level.
