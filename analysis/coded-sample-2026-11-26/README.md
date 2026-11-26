# Coded-sample analysis module
<!-- SUMMARY: the one scoring script and the one fitting module the round-2 codes go through, every arm on a fixed list; built and run on fake data only (analysis/fake-data-2026-11-26/, stage 2) · status: built, not run on real codes; guarded until the abstract is submitted · updated: 2026-11-26 -->

Item 5 of the 2026-11-26 analysis-plan entry in `DECISIONS.md`: the coded-sample analysis is one script that runs every arm side by side, and fake data goes through that exact code before the real codes do. Built by Claude Code (claude-opus-5-5) on 2026-11-26. **It hasn't been run on the real codes**, and `score_terms.py` refuses them until the abstract has been submitted (below).

## Files

- `score_terms.py`: scores a codes table. Writes `pairs.tsv` (one row per round-2 pair) and `spans.tsv` (one row per coder × item × linking rule).
- `coded_fit.R`: the fixed arm list (`cf_arms()`), the per-coder Bayesian model, the pooled two-coder error model, a glm stand-in for fake-data runs, and the descriptives (`cf_descriptives()`).
- `pooled.stan`: the pooled model.

## Input contract

**Codes** (`score_terms.py` and `cf_run()`): the clean-file format written by `scripts/ingest_round2_codes.py`, one row per coder × item, with columns `coder, batch, item_id, opposition, term_1, term_2, location, opposites_alone, use, classical_antithesis, notes, coded_at, negation_flag, source_file`. Extra columns pass through. Only `opposition` "yes" rows are scored on spans.

**Pairs** (`pairs.tsv`): `item_id, batch, doc, genre, orig_label, stratum, frame` (construction marker from the text, as in `build_v4_pool.py`), `unit_words_1, unit_words_2, unit_words` (non-punctuation words), `unit_composite, unit_length, unit_syntax, unit_lexical`.

**Spans** (`spans.tsv`): `coder, item_id, rule, status, match_1, match_2, flags, link_narrow, link_wide`, clause and phrase `composite, length, syntax, lexical`, `clause_words, phrase_words`. Scores come from `analysis/coded-sample-2026-10-23/term_spans.py` (the 2026-10-23 span rule); the script checks that its "as coded" scores equal `score_item`'s.

Linking rules for a term that is only linking words (DECISIONS 2026-11-26, item 1): **A** no local span (primary), **B** the linking side takes its whole unit, **C** as coded, **E** the term moves up to the word it attaches to in the parse, and **Awide**, **Ewide** under the wide definition (function words too: `spanlib.TRIM_UPOS`). Items without such a term get the same row under every rule.

## The guard

Point (g) of the 2026-11-22 entry: codes aren't joined with labels or scores until the *Constructions and Frames* abstract has been submitted (due 1 December). `score_terms.py` refuses any file under `rater_app/responses/`, checked before the file is read, and any table with coder ids CT or RL, unless a file `JOIN_ALLOWED` exists in this folder. Only Brett creates it, after submission. It's ignored by git.

## Arms

`cf_arms()` returns the fixed list. Status is primary, sensitivity or exploratory.

- **Primary.** Each coder's whole-unit estimate on the composite and on length+syntax (both must hold, 2026-10-23), and the pooled two-coder error model on the same two measures.
- **Sensitivity.** No construction covariate; Q5 as the construction indicator; whole unit with pair size (log mean unit length) as a covariate; slope priors normal(0, 2.5); each batch left out in turn; both-coder and either-coder classes; clause and phrase spans under each linking rule; clause span with span length as a covariate; the pooled model with wider priors.
- **Exploratory, not yet implemented:** the WordNet antonym classification (nltk isn't installed) and spans without edge trimming. They're listed in `CF_NOT_IMPLEMENTED` so they aren't dropped silently.

## Models

- **Per coder** (`cf_fit_brms`). `brms`, Bernoulli: `conv ~ x + frame + (1 | genre)`, where `conv` is 1 for "opposites on their own" and 0 for "only in context", and `x` is the standardized balance measure. Priors: intercept student_t(3, 0, 2.5); coefficients normal(0, 1), or normal(0, 2.5) in the prior-width arm; genre SD half-normal(0, 1). Whole-unit measures are standardized over all pairs, so both coders' slopes are on one scale. Clause and phrase measures are standardized within each coder's analysis set. Defaults for the real run: 4 chains of 2,000 iterations, adapt_delta 0.95.
- **Comparison set.** A coder's pair enters only when that coder coded an opposition with a definite Q4 answer. Q4 "unsure" is in neither class and is counted. There's no count cutoff.
- **Pooled** (`cf_fit_pooled`, `pooled.stan`). The latent state of each pair (no opposition, opposition in context, conventional antonyms) is marginalized out. P(opposition) is logistic in `x` and the construction marker. P(conventional | opposition) is logistic in `x`, the marker and a genre intercept; `beta` is its slope on `x`. Each coder reports an opposition with one probability when there's none and a higher one when there is. Given a reported opposition, the coder calls it conventional with one probability when it isn't and a higher one when it is. Errors are independent between coders given the state. Q4 "unsure" counts as a reported opposition of unknown class. The ordering constraints identify the states, but with two coders the model depends on the priors on coder accuracy. Those priors are normal, per coder, with SD 1 on each of the four parameters (`fa`, `dsens`, `fc`, `dconv`), centred so that P(report opposition | none) is near 0.2, P(report opposition | opposition) 0.75, P(call conventional | not) 0.12 and P(call conventional | conventional) 0.73. Each hit-rate logit is a sum of two parameters, so its prior SD is about 1.4. The centres are about the average of the two coders' rates in the stage 1 simulation, which were tuned to the coders' observed counts. Stage 2's S3 shows the pooled result depends on them; a sensitivity arm for them is still to be added before the join (`DECISIONS.md`, 2026-11-26).

## Use

```bash
python3 analysis/coded-sample-2026-11-26/score_terms.py CODES.tsv OUTDIR
```

```r
source("analysis/coded-sample-2026-11-26/coded_fit.R")
res <- cf_run(codes, pairs, spans)          # every arm, brms + pooled
desc <- cf_descriptives(codes, pairs, spans)
```

The fake-data run (`analysis/fake-data-2026-11-26/sim_stage2.R`) calls the same functions.
