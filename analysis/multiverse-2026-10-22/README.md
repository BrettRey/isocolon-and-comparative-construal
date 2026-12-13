# Corpus-wide multiverse: real data
<!-- SUMMARY: span rules x length adjustment on real data; adversative-antithesis stays near zero under every rule (no sub-unit or boundary rescue), broad family stays at 1.7–4.6 points over its length-profile reference · status: complete for the corpus-wide arms; coded-sample models wait for codes · updated: 2026-10-22 -->

Step 3 of the Gelman workflow, after the fake-data checks in `../fake-data-2026-10-22/`. The grid and span definitions are as fixed in `DECISIONS.md` (2026-10-22) before any results. Built by Claude Opus 5.5 at Brett's instruction ("you choose. go"). Production scripts and the manuscript are untouched; nothing is committed.

**Files:** `real_grid.py` (the run), `real_grid.tsv` (every estimate), `real_grid.png` (composite scores), `real_grid_manifest.json` (seed, hashes).

## Method

- **Targets:** adversative-antithesis (358 pairs) against all other pairs, and the broad target family (2,514) for comparison with the paper's 4.2.
- **Estimator:** the main analysis's controls with document fixed effects, rank-aware projection, and document-clustered 95% intervals, in score points. Two length adjustments: the paper's two log-length terms, and joint word-count-bin cells.
- **Length-profile reference:** for each specification, the mean estimate the same model gives, with no true effect, to non-target pairs sampled to the target's exact word-count profile (both units, capped at 20; 500 draws). "Excess" is the estimate minus that reference. The fake-data step showed this reference is needed for every rule except the baseline-adjusted best constituent.
- **Dropped arm:** smooth spline terms in each unit's log length (plus their product) failed the fair fake-data test. They left a bias of +0.43 points on eRST units, worse than the paper's controls, because the length score depends on the exact ratio of the two lengths, which smooth terms in each length don't track. Not used (see `../fake-data-2026-10-22/results/spline_null_summary.tsv`).

## Checks against the paper

The run reproduces the paper's numbers:
- adversative-antithesis on eRST units with the paper's controls: 0.41 points (paper 0.4);
- broad family: 4.16 [3.57, 4.75] (paper 4.2 [3.6, 4.8]);
- the broad family's length and syntax parts: 0.76 and 7.70 (the paper's table gives 0.8 and 7.7).

The interval for adversative-antithesis here, [−0.65, 1.47], is clustered by document. The paper's atlas used a plain OLS standard error, which gives [−0.52, 1.34]. (Since 2026-10-23 the atlas uses document-clustered intervals too; see `../clustered-atlas-2026-10-23/`.)

## Results (composite score, points)

| Rule | Antithesis: estimate (paper controls) | Antithesis: excess, paper controls | Antithesis: excess, joint bins | Broad family: excess, paper controls | Broad family: excess, joint bins |
|---|---|---|---|---|---|
| eRST units | 0.41 [−0.65, 1.47] | 0.30 [−0.76, 1.36] | 0.24 [−0.82, 1.29] | 3.90 [3.30, 4.49] | 3.86 [3.26, 4.47] |
| attribute extension | 0.31 | 0.16 [−0.89, 1.21] | −0.03 [−1.07, 1.01] | 3.76 [3.18, 4.33] | 3.74 [3.16, 4.32] |
| attribute extension + comma | 0.23 | 0.07 [−0.98, 1.11] | −0.09 [−1.13, 0.95] | 3.72 [3.15, 4.29] | 3.73 [3.14, 4.31] |
| sentence-bounded | 0.22 | −0.01 [−0.91, 0.90] | −0.31 [−1.27, 0.64] | 1.69 [1.23, 2.16] | 1.75 [1.26, 2.24] |
| best constituent, raw | −0.32 | −0.50 [−2.06, 1.06] | −0.58 [−2.06, 0.89] | 4.45 [3.52, 5.37] | 4.33 [3.44, 5.23] |
| best constituent, baseline-adjusted | 0.22 | 0.18 [−1.10, 1.47] | 0.12 [−1.15, 1.39] | 4.58 [3.77, 5.39] | 4.51 [3.70, 5.32] |

The length-profile reference for the paper's specification is 0.11 points for antithesis and 0.26 for the broad family. So up to about a quarter of the antithesis point estimate is attributable to the length profile alone, and the broad family's result is essentially unaffected. Length and syntax parts are in `real_grid.tsv`.

## What this shows

1. **The antithesis label's near-zero result holds under every span rule and both length adjustments.** All twelve antithesis estimates lie between −0.61 and +0.41 points, and every interval spans zero.
2. **Sub-unit matches don't rescue it.** The baseline-adjusted best constituent gives +0.18 [−1.10, 1.47]. In the fake data, exact sub-unit matches in a tenth of pairs shifted this score by about 2.2 points, and the interval here excludes a shift that large. Looser or rarer sub-unit matches can't be ruled out.
3. **Neither do the boundary corrections from the call.** Extending units with attribute clauses, or to their sentence boundaries, leaves the antithesis estimate near zero, as the equal rates of truncation predicted.
4. **The broad family's effect holds across the multiverse.** It's positive under every rule (1.7–4.6 points over the reference). It's smallest for sentence-bounded spans, whose added material dilutes the comparison, and largest for the constituent rules.
5. **What's left is the opposition coding.** None of these rules separates oppositions resting on conventional antonyms from oppositions the text constructs. That split, the explanation motivated by Justeson and Katz and Jeffries (`correspondence/meeting-2026-10-22/antonymy-sources.md`), needs the coded sample.

Not done here: posterior predictive checks. They belong with the Bayesian models of the coded sample. The corpus-wide arms use the paper's least-squares estimator so that the results stay comparable with the paper.

## Direct contrasts (added 2026-10-22, evening)

The near-zero result above compares antithesis with all other relations. Gelman and Stern's point (the difference between a positive and a null estimate isn't itself an estimate) calls for the direct contrast. Same estimator, restricted to the relations compared, with antithesis as the indicator: `within_family_contrasts.tsv`.
- Against the rest of the broad family (contrast, list, disjunction; 2,514 pairs), antithesis is 3.3 points lower on eRST units [−4.6, −2.0], and 4.2 lower on the baseline-adjusted best constituent [−5.8, −2.6].
- Against adversative-contrast alone (626 pairs) the gap is uncertain: −1.9 [−4.4, +0.6]. Nuclearity also differs in that comparison.

## Chiastic pairs (added 2026-10-23)

Prompted by Harris (2026: 119-120, 124), whose corrective chiasmi (*X in terms of Y, not Y in terms of X*) build opposition from swapped words, not antonyms, in parallel form. `chiasm_check.py` flags a pair when two distinct content lemmas (`CONTENT_UPOS`, minus *be*, *have*, *do*) occur in both units in opposite orders; output in `chiasm_check.txt`. Exploratory, not part of the registered grid.
- Flagged: antithesis 6 of 358; contrast 3 of 268; list and disjunction 18 of 1,888; all other relations 0.6%.
- Read by hand, 2 of the 6 antithesis pairs are genuine corrective chiasmi (GUM_academic_epistemic row 5042, *not enhanced through their publication by Elsevier, but rather the legitimacy of Elsevier's publications was diminished*; GUM_textbook_sociology row 15163, *a culture by its own standards rather than ... one's own culture*). One is borderline (GUM_whow_procrastinating 17646, *take the dog for a walk* / *walk the dog*). Three are word-order accidents (fronting, a passive, a replacement with *instead*).
- So the route is attested in the label but rare (about 2 of 358), and it can't account for the label-level null. The detector's precision is low, so a covariate for the coded sample needs a hand check of flagged items.
- Round-2 sample (`rater_app/responses/round2_key.tsv`): of the three, only the sociology pair is in it, as R2-008 (batch 1, matched on doc and token ranges 955-962 / 963-975). No change to the coding page or the coders' instructions: naming the route to them would point at the prediction.

## Contrastive-frame markers (added 2026-10-23)

The C&F abstract (v1-v3) said most labelled antitheses use contrastive constructions, with no count behind it. `frame_markers.py` (output `frame_markers.txt`) counts pairs whose units contain a negator, *instead*, *rather than* or *than*: antithesis 277 of 358 (77%), contrast 99 of 268 (37%), all other relations 15%. Among antithesis pairs: negation 172, *than* 89, *instead* 32, *rather than* 17 (pairs can have several). This counts markers, not constructions (negation anywhere in a unit counts; *than* includes *other than*), so it's an upper bound on frame use. Exploratory.

## Size-only length arm (added 2026-10-23)

The 2026-10-21 discussion (DECISIONS 2026-10-22) showed the length fork is two estimands: the paper's mean+max log-length terms and the joint length bins adjust length balance away, so they estimate balance given the lengths. `size_only_arm.py` adds the third arm: dummies for bins of the pair's mean word count and nothing for imbalance, so length balance stays inside the estimand. Same specs, targets, estimator and clustered intervals as `real_grid.py`; 500 reference draws (seed 20261025). Outputs `size_only_arm.tsv`, `size_only_contrasts.tsv`, manifest.

- **The arm is unbiased under a size-matched null.** Non-target pairs sampled to the target's mean-length profile give −0.06 to +0.05 points on every spec.
- **Antithesis is modestly positive when length balance counts.** eRST units +1.8 [0.3, 3.3]; the attribute and sentence-bounded rules +1.7 to +2.0; the constituent rules +0.4 (raw [−1.2, 1.9], baseline-adjusted [−0.9, 1.7]). Under the paper's adjustment the same rules give −0.3 to +0.4.
- **That difference is length balance.** The length part alone is +2.5 [0.1, 4.9] for antithesis (−0.2 under the paper's adjustment, consistent with the manuscript's mean-only isocolon column, +2.7). Non-target pairs with the antithesis pairs' exact length profile would score +2.8 under this arm, so the antithesis pairs' balance is about what their unit lengths alone produce (−1.0 beyond that profile).
- **The broad family rises more:** +6.8 [6.0, 7.6] on eRST units (paper 4.2), +4.1 to +6.8 across rules.
- **The within-family gap holds and widens:** antithesis against contrast, list and disjunction is −4.7 [−6.5, −2.9] on eRST units (paper's adjustment −3.3) and −4.3 [−5.9, −2.7] on the baseline-adjusted best constituent.

Reading: "antithesis doesn't differ from other pairs" is true of balance given the lengths, not of overall balance, where antithesis pairs are slightly more balanced than other pairs of the same size, through length alone. The robust result across all three arms is the gap below the rest of the comparison family.
