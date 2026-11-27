# Coded-sample analysis module
<!-- SUMMARY: the one scoring script and the one fitting module the round-2 codes go through, every arm on a fixed list, including the WordNet, no-trimming and accuracy-prior arms and the refit rule; run on fake data only (analysis/fake-data-2026-11-26/) · status: built, not run on real codes; guarded until the abstract is submitted · updated: 2026-11-26 -->

Item 5 of the 2026-11-26 analysis-plan entry in `DECISIONS.md`: the coded-sample analysis is one script that runs every arm side by side, and fake data goes through that exact code before the real codes do. Built by Claude Code (claude-opus-5-5) on 2026-11-26. **It hasn't been run on the real codes**, and `score_terms.py` refuses them until the abstract has been submitted (below).

## Files

- `score_terms.py`: scores a codes table. Writes `pairs.tsv` (one row per round-2 pair) and `spans.tsv` (one row per coder × item × linking rule).
- `coded_fit.R`: the fixed arm list (`cf_arms()`), the per-coder Bayesian model, the pooled two-coder error model, a glm stand-in for fake-data runs, and the descriptives (`cf_descriptives()`).
- `pooled.stan`: the pooled model.
- `test_score_terms.py`: checks of the WordNet flag on toy lemmas.

## Input contract

**Codes** (`score_terms.py` and `cf_run()`): the clean-file format written by `scripts/ingest_round2_codes.py`, one row per coder × item, with columns `coder, batch, item_id, opposition, term_1, term_2, location, opposites_alone, use, classical_antithesis, notes, coded_at, negation_flag, source_file`. Extra columns pass through. Only `opposition` "yes" rows are scored on spans.

**Pairs** (`pairs.tsv`): `item_id, batch, doc, genre, orig_label, stratum, frame` (construction marker from the text, as in `build_v4_pool.py`), `unit_words_1, unit_words_2, unit_words` (non-punctuation words), `unit_composite, unit_length, unit_syntax, unit_lexical`.

**Spans** (`spans.tsv`): `coder, item_id, rule, status, match_1, match_2, flags, link_narrow, link_wide`, clause and phrase `composite, length, syntax, lexical`, `clause_words, phrase_words`. Scores come from `analysis/coded-sample-2026-10-23/term_spans.py` (the 2026-10-23 span rule); the script checks that its "as coded" scores equal `score_item`'s.

Linking rules for a term that is only linking words (DECISIONS 2026-11-26, item 1): **A** no local span (primary), **B** the linking side takes its whole unit, **C** as coded, **E** the term moves up to the word it attaches to in the parse, and **Awide**, **Ewide** under the wide definition (function words too: `spanlib.TRIM_UPOS`). Items without such a term get the same row under every rule except **Anotrim**: rule A with the spans left untrimmed (the 2026-10-23 rule without its edge-trimming step). On every item it scores under that rule, the scorer checks that trimming the untrimmed spans gives the registered spans.

## WordNet flags

A pair of lemmas counts as antonyms when either one, under its own part of speech in the parse (ADJ, NOUN, VERB, ADV), lists the other as a direct antonym in WordNet 3.0 (nltk's `Lemma.antonyms()`; no similar-to or derivational links). Lemmas and parts of speech come from the GUM parse. A negated term and its affirmative (*see* / *not see*) can't count, and derivational opposites (*happy* / *unhappy*) count only where WordNet links them.

- `wn_terms` (spans): any content lemma of term 1 against any of term 2. This is the arm as logged (2026-11-26, linking-rule entry, item 3).
- `wn_heads` (spans): the two terms' head lemmas only. A long term gets no more chances than a one-word term, which matters because the coders' term length goes with their Q4 answer (Rency's "only in context" terms have a median of 7 words). On the simulated candidate terms, `wn_terms` flagged 12 long terms and `wn_heads` 4.
- `wn_units` (pairs): any content lemma of unit 1 against any of unit 2, with no coder input. Beside the balance scores this is a coder-free version of the test, so the scorer computes it only when `JOIN_ALLOWED` exists, and it's blank until then.

The per-coder flags still depend on which terms a coder named, and naming goes with the Q4 answer. So they can't rule out Q4 answers swayed by balance (stage 2, S4) on their own; the unit flag can, at the cost of counting antonyms that aren't the opposed terms.

nltk isn't in Homebrew's Python, and `pip install` there is blocked (PEP 668). The scorer runs under `uv` instead (below), which installs nltk 3.10.4 and its six dependencies from PyPI into uv's cache. The WordNet data is the copy already on this machine, `~/nltk_data/corpora/wordnet.zip` (SHA-256 `cbda5ea6…2646ab59`). Each run writes `wordnet.txt` with the versions and hash. Without nltk the WordNet columns are blank, the scorer says so, and the WordNet arms return no rows.

## The guard

Point (g) of the 2026-11-22 entry: codes aren't joined with labels or scores until the *Constructions and Frames* abstract has been submitted (due 1 December). `score_terms.py` refuses any file under `rater_app/responses/`, checked before the file is read, and any table with coder ids CT or RL, unless a file `JOIN_ALLOWED` exists in this folder. Only Brett creates it, after submission. It's ignored by git.

## Arms

`cf_arms()` returns the fixed list. Status is primary, sensitivity or exploratory.

- **Primary.** Each coder's whole-unit estimate on the composite and on length+syntax (both must hold, 2026-10-23), and the pooled two-coder error model on the same two measures.
- **Sensitivity.** No construction covariate; Q5 as the construction indicator; whole unit with pair size (log mean unit length) as a covariate; slope priors normal(0, 2.5); each batch left out in turn; both-coder and either-coder classes; clause and phrase spans under each linking rule; clause span with span length as a covariate; the pooled model with regression priors normal(0, 2.5); the pooled model with accuracy priors of SD 2 (same centres).
- **Exploratory.** The WordNet flag in place of the Q4 class, on each coder's terms (`X_wordnet_terms_*`), on their heads (`X_wordnet_heads_*`) and on the units (`X_wordnet_units_*`, all pairs, pair size as a covariate). The per-coder WordNet arms take every coded opposition whose terms both matched, whatever its Q4 answer. Clause and phrase spans without edge trimming (`X_*_notrim`). `CF_NOT_IMPLEMENTED` is empty.

## Models

- **Per coder** (`cf_fit_brms`). `brms`, Bernoulli: `conv ~ x + frame + (1 | genre)`, where `conv` is 1 for "opposites on their own" and 0 for "only in context", and `x` is the standardized balance measure. Priors: intercept student_t(3, 0, 2.5); coefficients normal(0, 1), or normal(0, 2.5) in the prior-width arm; genre SD half-normal(0, 1). Whole-unit measures are standardized over all pairs, so both coders' slopes are on one scale. Clause and phrase measures are standardized within each coder's analysis set. Defaults for the real run: 4 chains of 2,000 iterations, adapt_delta 0.95.
- **Comparison set.** A coder's pair enters only when that coder coded an opposition with a definite Q4 answer. Q4 "unsure" is in neither class and is counted. There's no count cutoff.
- **Pooled** (`cf_fit_pooled`, `pooled.stan`). The latent state of each pair (no opposition, opposition in context, conventional antonyms) is marginalized out. P(opposition) is logistic in `x` and the construction marker. P(conventional | opposition) is logistic in `x`, the marker and a genre intercept; `beta` is its slope on `x`. Each coder reports an opposition with one probability when there's none and a higher one when there is. Given a reported opposition, the coder calls it conventional with one probability when it isn't and a higher one when it is. Errors are independent between coders given the state. Q4 "unsure" counts as a reported opposition of unknown class. The ordering constraints identify the states, but with two coders the model depends on the priors on coder accuracy. Those priors are normal, per coder, with SD 1 on each of the four parameters (`fa`, `dsens`, `fc`, `dconv`), centred so that P(report opposition | none) is near 0.2, P(report opposition | opposition) 0.75, P(call conventional | not) 0.12 and P(call conventional | conventional) 0.73. Each hit-rate logit is a sum of two parameters, so its prior SD is about 1.4. The centres are about the average of the two coders' rates in the stage 1 simulation, which were tuned to the coders' observed counts. The centres are data inputs (`mu_fa`, `mu_dsens`, `mu_fc`, `mu_dconv`, one value per coder), set from `CF_PRIOR_MU` in the registered run. A sensitivity arm sets all four prior SDs to 2 (`prior_acc_sd`), with the same centres. In stage 2's S3, where the true rates are far from the centres, the pooled model detects a large effect in 2–4% of draws. Centring the priors on the true rates raises that to 14–15%, while SD 2 leaves it at 2–5% (`../fake-data-2026-11-26/README.md`). So the SD 2 arm agreeing with the main fit isn't evidence that the centres are right.
- **Refit rule** (`cf_with_refit`). A brms or pooled fit with any R-hat above 1.01 or any divergent transition is refit once with 4 chains of 4,000 iterations and adapt_delta 0.99 (`CF_REFIT`). If it's still flagged it's reported with `problem` = 1, never dropped; `refit` says whether the refit ran. The real-run settings turn this on (`CF_SETTINGS$refit`); the fake-data settings don't.

## Use

```bash
uv run --no-project --with nltk==3.10.4 python3 analysis/coded-sample-2026-11-26/score_terms.py CODES.tsv OUTDIR
uv run --no-project --with nltk==3.10.4 python3 analysis/coded-sample-2026-11-26/test_score_terms.py
```

```r
source("analysis/coded-sample-2026-11-26/coded_fit.R")
res <- cf_run(codes, pairs, spans)          # every arm, brms + pooled
desc <- cf_descriptives(codes, pairs, spans)
```

The fake-data run (`analysis/fake-data-2026-11-26/sim_stage2.R`) calls the same functions. Its `newarms` mode exercises the arms added after stage 2, with simulated WordNet flags in place of the real ones.
