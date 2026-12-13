# Revision study: does balance change when Wikipedia editors reword comparison sentences?
<!-- SUMMARY: the brief's secondary study at scale: 24 parts of the English Wikipedia full-history dump (2026-11-01), identity reverts removed, sentences parsed with Stanza's GUM models, the registered composite scored on construction-defined unit pairs before and after each rewording; design fixed here before results · status: run and analysed 2026-11-29; results in run/RESULTS.md (ignored) · updated: 2026-11-29 -->

Brett, 2026-11-29: "run the proper version on fir". This follows the pilot (`../revision-pilot-2026-11-28/`), which measured length balance only, split sentences at the first marker, and pooled all edits. The project brief's secondary question (`notes/project-brief.md`) is whether writers add, preserve or intensify isocolon when they sharpen a comparison from draft to final form. This study can't see what an editor intended. It does see what happens to balance when an editor rewords a sentence that keeps a comparison, compared with sentences that keep other relations.

Results go in `run/` (gitignored). This file holds the design, written before any results existed. The design choices are Claude Code's. Brett reviewed the three main ones before results (2026-11-29) and kept them as proposed: per-edit change as the main measure, clause-level pairs, and the comparisons below. He added whole-history change as a secondary analysis.

## Data

- **Source:** English Wikipedia full-history dump of 2026-11-01, fetched from the Umeå mirror, and each part checked against the dump's SHA-1 list (`enwiki-20261101-sha1sums.txt`).
- **Sample:** `parts.tsv`, made by `choose_parts.py`. The 989 parts, in page-id order, are cut into 24 strata of consecutive parts, and one part is drawn from each with seed 20261129. Page ids run from the oldest articles to the newest.
- **Scope:** main-namespace articles, not redirects.

## Stage 1: rewordings (`stage1_extract.py`, standard library)

1. **Identity reverts out.** A revision whose SHA-1 matches one of the previous 15 surviving revisions restores that state. The revisions it undoes and the restoring revision itself drop out, so vandalism and its repair can't count as two opposite rewordings.
2. **Rewordings.** Each pair of consecutive surviving revisions is compared as in the pilot. Each new sentence (6–80 words, markup stripped) is matched with the most similar sentence that disappeared. A match with similarity of at least 0.6 and under 0.995 is a rewording. Edits that change more than 40 sentences are skipped.
3. **Tags.**
   - bot accounts: username matches `bot\b`;
   - semi-automated tools, named in the edit summary (AWB, Huggle, Twinkle, STiki);
   - minor edits;
   - anonymous (IP) editors;
   - the size of the edit.
4. **Sampling.** A rewording is kept only if a marker word appears in either wording.
   - All rewordings with a rare marker are kept.
   - Those with only common markers (*and*, *or*, *when*, *after*, *before*, *if*) are kept in 1 article in 5, chosen by a hash of the page id, with weight 5. Sampling whole articles rather than single rewordings keeps each sentence's chain of rewordings intact for the whole-history analysis.

## Stage 2: parse, units, match, score (`stage2_parse_score.py`, `revstudy_units.py`)

**Parse.** Each distinct sentence is parsed by Stanza 1.12.2 with its `gum` models (trained on GUM, whose gold parse the composite was built on):
- tokenize;
- part of speech;
- lemma (`gum_nocharlm`);
- dependencies (`gum_charlm`).

**Units, by construction.** Wikipedia has no discourse annotation, so the two units come from the parse:

- **Coordination.** A `cc` word whose head is a `conj`.
  - Unit 2 is the `conj` subtree, including the marker, as in GUM's units.
  - Unit 1 is the preceding conjunct: a sibling `conj` subtree, or the first conjunct's subtree minus all `conj` subtrees. It keeps only words before unit 2.
- **Adverbial subordination.** A `mark` word (or `advmod` *when* or *once*) whose head is an `advcl`.
  - Unit 2 is the `advcl` subtree.
  - Unit 1 is the rest of the head clause, on the far side of unit 2.
- **Trimming.** Clauses GUM treats as units of their own are removed from inside each unit: `advcl`, `acl` and `parataxis` subtrees other than the unit's head, and bracketed material.
- **Level.** A pair is clausal if both unit heads are verbs or have a subject or copula, and phrasal otherwise.

**Marker groups and the paper's analysis roles** (`main.tex`, Table `tab:label-mapping`):

| Group | Markers | Structure | Role |
|---|---|---|---|
| adversative | *but*, *yet*, *rather than* | coordination | narrow target |
| contrast | *whereas* | subordination | narrow target |
| list | *and* | coordination | broad target |
| disjunction | *or*, *nor* | coordination | broad target |
| concession | *although*, *though* | subordination | contrastive control |
| cause | *because* | subordination | non-target |
| temporal | *when*, *after*, *before*, *until*, *once* | subordination | non-target |
| condition | *if*, *unless* | subordination | non-target |
| *while*, *since* | each its own group | subordination | ambiguous, reported apart |

**Matching.** Before and after tokens are aligned (difflib on word forms).
- **Kept:** the before and after pairs share an aligned marker.
- **Switched:** one unmatched pair on each side, with different markers, both markers changed.
- **Added** or **dropped** otherwise.
- **Touch flags:** for kept pairs, whether the changed words fall in unit 1, in unit 2, or in neither.

**Score.** The composite is computed by `score_pair` in `scripts/score_gum_isocolon.py`, the registered scorer. Its components are kept too: length, syntax, lexical, and word-count balance.

## Validation before the run

Validation runs on GUM documents the parser never saw (GUM's test partition, plus GENTLE; Reddit left out). Files: `validate_units_gum.py`, `summarize_validation.py`, `rule_dev_check.py`.

- **The scorer wrapper:** all 17,912 GUM pairs reproduce the registered composite exactly from gold.
- **The parser:** Stanza attaches 89% of words to the gold head (86% with the gold relation).
- **Parser noise on the composite:** for gold units scored on Stanza's parse against the gold parse, r = 0.99 and the differences have an SD of 0.017 (466 clausal pairs).
- **The unit rule against GUM's units:**
  - **Exact matches:** where the rule finds exactly the gold units (297 clausal pairs), its composite tracks the registered score at r = 0.99, with differences of SD 0.016.
  - **Partial matches:** where it overlaps the gold units by at least half (396 pairs), r = 0.91.
  - **Development data:** trimming was settled on GUM's dev partition using gold trees only.
- **What the rule misses:**
  - phrasal coordination (GUM doesn't make units of it);
  - attribution (GUM separates *X said* from *that Y*);
  - relations whose units aren't adjacent.
- **Markers as relations.** The construction groups aren't eRST relations. The counts below come from `label_mix.py`: the rule run on gold trees over all of GUM (Reddit left out) and GENTLE. Each is the clausal rule pairs whose units exactly match an adjacent gold pair, with the relations they're labelled.

  | Group | Exact matches | Labels |
  |---|---|---|
  | adversative | 223 | concession 136, contrast 58, antithesis 16 |
  | concession | 43 | concession 42 |
  | list | 1,150 | list 625, sequence 189, result 81 |
  | disjunction | 80 | disjunction 68 |
  | condition | 193 | condition 168 |
  | temporal | 288 | circumstance 242 |
  | cause | 106 | cause 73, justify 22 |

  - ***But* is mostly concession:** about a third of it is the paper's narrow target (contrast and antithesis).
  - ***although*/*though* is a clean concession control.**
  - ***whereas* is too rare in GUM to check:** 9 clausal pairs, 1 exact match.

  A *but* result has to be read through this mix. If changes are driven by relation, the *but*-against-*although* difference is about a third of the contrast-against-concession difference.

## The estimand and the model (fixed before results)

**Primary rows:**
- pairs kept through the rewording;
- clausal;
- edits by non-bot accounts;
- the edit changed at least one of the two units.

**Primary estimand:** for each marker group, the mean change in the composite (after minus before) among primary rows, at the pooled distribution of before-scores. Adjusting for the before-score handles regression to the mean: low-balance pairs have more room to rise. The per-edit change is used, not net change over a sentence's whole history.

**Contrasts reported, none of them a gate:**
1. Within coordination: adversative against list, and adversative against disjunction.
2. Within subordination: contrast and concession, each against the non-target groups (cause, temporal and condition pooled), and contrast against concession (the paper's cleaner non-enumerative test).
3. Narrow target against non-target. This crosses the coordination–subordination divide, so it's reported with that confound named.

**Model:** a linear multilevel model of the after-score, with:
- the before-score (centred) and its interaction with structure;
- marker group;
- the before-score by group interaction (the "preserve" question: do balanced comparisons lose balance less often);
- a varying intercept for article.

Each group has its own intercept and before-score slope, centred at the pooled mean before-score (`after ~ 0 + group + group:before_c`). A group's estimand is then its intercept minus that centre.

- **Point estimates:** from the weighted least-squares fit, with stage-1 sampling weights.
- **Intervals:** a cluster bootstrap over articles, with 1,000 resamples. The groups share no parameters, so it's computed exactly from per-article sums.
- **Checks:**
  - lme4, with an article intercept, unweighted;
  - brms, on a random subsample of 2,000 articles.

Pooled categories (non-target; narrow target) are fitted the same way, as single groups. Written down 2026-11-29 before any results, with `analyze.R`.

**Shown before any model:**
- before and after score distributions by group;
- binned change against the before-score.

**Plain change beside the adjusted change.** Groups that start at different levels can differ after adjustment through regression to their own means alone (Lord's paradox). So every group estimate and contrast is reported twice: adjusted for the before-score, and as the group's plain mean change. The adjusted model is also run on the noise-floor rows, where any group gap has to be artefact. Added 2026-11-29, before results, from a side agent's note.

**Noise floor:** kept clausal pairs whose edit touched neither unit. Their composite should not move. Their mean and SD of change are the parser-and-rule noise that any group difference must be read against.

**Secondary analyses:**
- **Whole-history change** (added at Brett's review, before results). Within an article, a rewording continues an earlier one when its before-wording is that rewording's after-wording, so successive rewordings of a sentence form a chain. A unit pair is followed along the chain through kept matches, linking a pair to the next by its marker's word position.
  - **The change:** the composite at the pair's last kept wording minus its composite at the first.
  - **Lineages included:** clausal at both ends, and at least one non-bot edit along the way touched a unit.
  - **Model:** the same as the main analysis, one row per lineage, with the bootstrap over articles.
  - **Where chains break:** a sentence split or merged, or a rewording beyond the stage-1 match limits. The chain ends there.
- switched pairs (*and*→*but* against *but*→*and*, and so on): change in the composite;
- added pairs: scores of newly created comparison pairs, against the after-scores of kept pairs in the same group;
- phrasal pairs, analysed as for the primary rows;
- bot, minor, anonymous and semi-automated edits, as a sensitivity split;
- the components (length, syntax, lexical), to see which part of balance moves.

## After the results (2026-11-29)

**The main measure changed, with Brett's approval, after the results.**
- **The change:** the plain mean change per group, and its contrasts, now lead. The registered adjusted estimand is reported beside it in the same tables, with the noise-floor rows.
- **Why:**
  - the adjusted measure failed the registered negative control (it gives gaps on untouched pairs);
  - its group differences decompose exactly into plain change plus (1 − slope) × (group mean before − pooled mean).
- **Consultation:** four models independently recommended the change (`run/consult-20261129/`, ignored).

**Exploratory follow-ups.** Specified here before they were run, at Brett's request, from the consultation. Script: `followup.py`. Outputs: `run/followup/`.

1. **Edit size.**
   - Plain change and the five contrasts are given within bands of the rewording's similarity ratio (lower means a larger rewording): 0.60–0.80, 0.80–0.90, 0.90–0.95 and 0.95–0.995.
   - Separately, they're given for edits that touched both units against edits that touched one.
   - The ratio and the touch flags don't depend on the balance score.
2. **Comparison within bins of starting balance.** This standardises without a linear model.
   - Before-scores go into bins 0.05 wide. For each contrast, the within-bin differences in plain mean change are averaged over bins where both groups have at least 10 rows, weighted by the pooled distribution of primary rows over those bins.
   - The same procedure runs on the noise-floor pairs.
3. **Components.** Plain change in the length, syntax and shared-words scores, per group and for the five contrasts.

All intervals come from a 1,000-resample cluster bootstrap over articles (seed 20261129), with stage-1 weights.

## Known limits

- It measures behaviour (what edits do to balance), not why editors make them. Wikipedia's editors and house style aren't writers in general.
- The markers stand in for relations, with the label mix above.
- Sentence splitting is regex-based on stripped wikitext, as in the pilot. Quotations and abbreviations can break it.
- Identity reverts are removed; partial reverts and edit wars that never restore an exact state are not.
- Per-edit changes in one article aren't independent. Article is the clustering unit; editor is not modelled.

## On Fir

- **Folder:** `/scratch/brettrey/isocolon-revision-study/`, with code in `code/` and a venv with Stanza 1.12.2 and torch 2.14.1.
- **Stage 1:** array job on `def-brettrey_cpu`, 1 CPU per part. Each task downloads its part, checks the SHA-1, extracts, and deletes the dump.
- **Stage 2:** array job on `def-brettrey_gpu`, on a 1g.10gb H100 slice, running after the matching stage-1 task.
