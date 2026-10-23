# Coded-sample analysis: span rule and marker check
<!-- SUMMARY: fixed span rule for scoring balance around coder-named terms, tested on calibration pairs; construction markers checked by hand (35 of 40 frame the opposition) · status: done before any round-2 codes are examined · updated: 2026-10-23 -->

Both pieces were fixed on 2026-10-23, before any round-2 codes from the two coders were examined, and both apply identically to every pair.

## Span rule (`term_spans.py`, tests in `test_term_spans.py`)

`score_item(doc, unit1_toks, unit2_toks, term1, term2)` locates the two terms a coder names (question 2) and scores balance on spans set by rule, not by the coder:

1. **Locate** each term in the units: exact token match after normalizing case, curly apostrophes and split clitics (*don't* → *do n't*); otherwise the best fuzzy window (ratio ≥ 0.80); otherwise "unmatched". Terms are placed one per unit where possible.
2. **Head**: the matched token whose dependency head lies outside the match.
3. **Phrase span**: the head's dependency subtree, cut to its unit.
4. **Clause span (primary)**: the subtree of the nearest clausal head at or above the term's head (a clausal relation, a token with a subject, copula or expletive dependent, or a conjoined verb), cut to the unit; the walk stops at the unit boundary.
5. A term covering its whole unit uses the unit.
6. **Edge trim**: both spans lose edge function words (`spanlib.TRIM_UPOS`, as in the constituent rules) and the frame words *but, rather, instead, than, not, n't, never, yet, and, or, so, whereas, while, although, though, however*, so a construction's linking words aren't scored as imbalance. The term's own tokens are never trimmed.

Scores (composite, length, syntax, lexical) come from `spanlib.score`, the production formula, at clause, phrase and unit level. Flags: "same unit", "clause spans overlap", "bare terms at phrase level", "unmatched".

Tests: six calibration-round antithesis pairs with terms chosen by Claude (not coder data), plus a misspelling (fuzzy match, 0.95) and an absent term. All pass. Known quirk, shared with `spanlib.trim`: trimming works token by token, so a leading *And by the way* becomes *the way*.

## Marker check (`marker_check.tsv`)

The construction markers (a negator, *instead*, *rather than*, *than*; `../multiverse-2026-10-22/frame_markers.py`) are proxies: a *not* in a unit needn't frame the opposition. A seeded random sample (seed 20261023) of 40 of the 277 marked antithesis pairs was read by Claude, who judged whether the marker takes part in the opposition between the two units (rejecting, replacing or comparing one side).

- **35 of 40 yes (88%; Wilson 95% interval 74% to 95%), 4 no, 1 unclear.**
- The yes cases: *not X but Y*, *X, not Y*, *not X; just Y*, *rather than*, *instead (of)*, comparative *than*, and affirmed clauses set against negated ones.
- The no cases: a rhetorical-question negation, a negation describing a fact inside one unit, a conversational "No" answering something else, and a negation belonging to a comparison with a third party.
- The check measures precision only. Contrastive constructions without these words (a bare *but* replacement, say) aren't counted as marked.
- The judgments are Claude's, not a coder's; Brett may want to spot-check a few. The file holds document ids and Claude's notes, no corpus text.

Consequence for the plan: the markers are usable as the construction covariate, with the coders' question 5 answers as the sensitivity check already planned.
