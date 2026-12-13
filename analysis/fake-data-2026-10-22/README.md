# Fake-data checks before the multiverse
<!-- SUMMARY: fake-data checks for the span rules and the next coding round; baseline-adjusted best constituent passes on its composite; two-term length controls leave a length-profile artifact that coarse joint bins shrink but don't remove; one coding batch is too few for the balance–opposition link · status: complete (fake data only; no real antithesis outcomes read) · updated: 2026-10-22 -->

Step 1 of the Gelman workflow Brett approved on 2026-10-22 ("this is a regular Gelman workflow, including fake data, and multiverse"; "proceed"). The span rules and estimator were fixed in `DECISIONS.md` (2026-10-22, "Operational definitions of the span rules") before anything here was computed. No real antithesis outcome was read: the span simulations use non-antithesis pairs only (the antithesis pairs supply only their unit lengths, for matching), and the coding simulation uses the real balance scores only as the predictor, with simulated codes. Production scripts are untouched. Built by Claude Opus 5.5.

## Files

| File | What it is |
|---|---|
| `spanlib.py` | The four span rules and the production scoring formula (imported from `scripts/score_gum_isocolon.py`) |
| `build_cache.py` | Per-pair cache: every rule's composite, length and syntax scores, the best-constituent baseline, and planted versions; no unit text is written |
| `sim_spans.py` | Checks (a): null and planted-effect simulations for the span rules |
| `sim_coding.R` | Check (b): precision of 1–4 coding batches (lme4) |
| `cache/`, `results/` | Cache, draws, summaries, and manifests with SHA-256 hashes and seeds |

Rerun: `python3 build_cache.py && python3 sim_spans.py && Rscript sim_coding.R 200`. The cache takes about 16 s on 10 cores, the span simulations about 90 s, and the coding simulation about 1 min.

## Implementation notes

- The production whole-unit score is reproduced exactly: all 17,912 recomputed scores match the stored `isocolon_score` to its four-decimal rounding (largest difference 0.00005).
- Best constituent: the whole unit (edge-trimmed, or untrimmed if trimming empties it) is always a candidate, whatever its length, so every pair has a score. The other candidates need at least two words, as fixed.
- Coverage: the attribute rule changes 1,917 pairs (2,257 with comma-separated clauses), sentence-bounded extension changes 12,252, and the baseline found same-document partners within one word for 16,521 pairs. 594 needed the two-word window and 797 the same-genre fallback.
- Planting: for a non-antithesis pair, a proper sub-constituent of A (at least two words, shorter than A) and a proper subtree of B with the same word count are chosen at random (seeded). B's subtree takes A's UPOS, XPOS and dependency labels, keeping B's own words: matched slots, different words. 5,787 of 17,554 non-antithesis pairs can take a plant. Other pairs that share the planted unit aren't updated (approximation).

## (a) Span rules

Pseudo-antithesis labels go on 358 non-antithesis pairs, either at random or sampled to match the real antithesis pairs' joint length profile (word-count bins for both units). Estimates are in points (score × 100), with the main analysis's controls and document fixed effects, and document-clustered standard errors. The `flexlen` arms replace the two log-length terms with joint length-bin cells. Null: 1,000 replicates per condition.

| Rule | Random: mean | Random: reject | Length-matched: mean | Length-matched: reject |
|---|---|---|---|---|
| eRST units | 0.004 | 0.048 | **0.123** | 0.057 |
| eRST units, flexible length | 0.001 | 0.052 | −0.035 | 0.064 |
| attribute extension | 0.003 | 0.045 | **0.134** | 0.061 |
| attribute extension, flexible length | −0.001 | 0.048 | −0.020 | 0.058 |
| sentence-bounded | 0.005 | 0.051 | **0.183** | 0.071 |
| sentence-bounded, flexible length | 0.003 | 0.066 | 0.037 | 0.046 |
| best constituent, raw | −0.014 | 0.045 | **0.186** | 0.054 |
| best constituent, raw, flexible length | −0.018 | 0.041 | −0.038 | 0.051 |
| best constituent, baseline-adjusted | −0.019 | 0.047 | −0.036 | 0.051 |

(Standard errors of these means are about 0.015 for the unit rules and 0.02 for the constituent rules. Replicate SDs are 0.34–0.77 points, and the mean SEs match them.)

The length-matched sampler above matches on the same joint bins the `flexlen` arms control for, so under it those arms can't fail: within a cell the assignment is random. A third null therefore matches on exact word counts for both units, capped at 20 (it reproduces the whole antithesis profile), which is finer than and distinct from the control cells. 1,000 replicates:

| Rule | Exact-length-matched: mean | reject |
|---|---|---|
| eRST units | **0.124** | 0.058 |
| eRST units, flexible length | 0.022 | 0.046 |
| attribute extension | **0.159** | 0.064 |
| attribute extension, flexible length | 0.043 | 0.057 |
| sentence-bounded | **0.230** | 0.084 |
| sentence-bounded, flexible length | 0.053 | 0.038 |
| best constituent, raw | **0.174** | 0.043 |
| best constituent, raw, flexible length | −0.027 | 0.040 |
| best constituent, baseline-adjusted | 0.021 | 0.038 |
| best constituent, baseline-adjusted, syntax component only | **0.247** | 0.034 |

**Planted sub-unit matches** (500 replicates per fraction; pseudo-antithesis matched on the coarse length bins; figures from the final run). Each cell gives expected shift / mean estimate / power at 5%.

| Rule | 10% planted (36 pairs) | 20% (72) | 30% (107) |
|---|---|---|---|
| eRST units | 0.36 / 0.51 / 0.16 | 0.72 / 0.91 / 0.47 | 1.07 / 1.21 / 0.73 |
| eRST units, flexible length | 0.36 / 0.35 / 0.08 | 0.72 / 0.76 / 0.34 | 1.07 / 1.06 / 0.57 |
| sentence-bounded | 0.17 / 0.37 / 0.15 | 0.35 / 0.57 / 0.35 | 0.52 / 0.70 / 0.49 |
| best constituent, raw | 2.26 / 2.48 / 0.88 | 4.49 / 4.73 / 1.00 | 6.70 / 6.86 / 1.00 |
| best constituent, baseline-adjusted | 2.26 / 2.25 / 0.88 | 4.49 / 4.49 / 1.00 | 6.71 / 6.66 / 1.00 |
| best constituent, raw, flexible length | 2.26 / 2.27 / 0.82 | 4.49 / 4.52 / 1.00 | 6.70 / 6.67 / 1.00 |

What this shows:

1. **The main analysis's length adjustment leaves an artifact.** With the antithesis pairs' length profile and no real effect, the two log-length controls leave a positive bias in every rule except the baseline-adjusted composite. It's 0.12 points for eRST units whether the profile is matched coarsely or exactly, and up to 0.23 for sentence-bounded spans. For comparison, the paper's antithesis estimate is +0.4. That is a null built from non-antithesis pairs with the antithesis length profile: real antithesis pairs may differ from the rest in other ways too, so this doesn't by itself say how much of the +0.4 is artifact.
2. **Coarse joint length bins shrink the artifact but don't remove it.** Under the exact-length null they leave 0.02 (units), 0.04 (attribute extension) and 0.05 (sentence-bounded) points, against 0.12–0.23 under the main controls. How flexibly to adjust for length is therefore a fork in its own right (bin width, or smooth functions of both lengths), and it needs a fair test against a profile the controls weren't built from.
3. **The baseline-adjusted best constituent passes on its composite score.** It's unbiased under all three nulls (−0.04, +0.02), its standard errors are right, and it recovers planted effects exactly. Its syntax component alone doesn't pass under the exact-length null (+0.25 points), so report the adjusted composite and treat the adjusted syntax component as unreliable for now. The raw best-constituent score with coarse flexible length also passes under the exact-length null (−0.03).
4. **Whole-unit measures barely see sub-unit matches.** With 10% of pairs carrying an exact sub-unit match, the whole-unit rules detect it 8–16% of the time and the constituent rules 82–88%. So the 13 October idea (antitheses carried by matched sub-units vanish under whole-unit measures) can be tested. If it were true of even a tenth of the antithesis pairs, the constituent rules would show it. Planted matches are exact copies of syntactic labels, so real, looser matches would be weaker.

## (b) Coding precision

Pool: the 318 antithesis pairs outside the calibration batch, with their real balance scores and genres. A pair's opposition is simulated as canonical (resting on conventional antonyms) or not, with log-odds slope β per SD of balance, base rate p0, and genre intercepts (SD 0.5). Each batch of 50 has 32–33 antithesis pairs, drawn in a fixed random order stratified by balance quintile. Two coders each judge every pair:
- "good" coders have sensitivity and specificity 0.90 (82% agreement);
- "weaker" coders have 0.80 and 0.85 (72% agreement, close to the pilot's 75% on semantic opposition);
- an adjudicator settles disagreements with 80% accuracy.

Model: `glmer(code ~ balance_z + (1 | genre))`, with the canonical share poststratified over all 358 pairs. 200 replicates per cell.

Adjudicated codes, power to detect β at 5% (with mean estimated β in brackets):

| Antithesis items (batches) | β = 1, good | β = 1, weaker | β = 0.5, good | β = 0.5, weaker |
|---|---|---|---|---|
| 33 (1) | unstable | unstable | unstable | unstable |
| 65 (2) | 0.63–0.84 (0.95–1.35) | 0.59–0.78 (0.74–0.83) | 0.30–0.34 (0.48) | 0.23–0.34 (0.38–0.44) |
| 98 (3) | 0.82–0.95 (0.83–0.91) | 0.73–0.90 (0.71–0.77) | 0.43–0.56 (0.47) | 0.34–0.44 (0.38–0.42) |
| 130 (4) | 0.91–1.00 (0.82–0.90) | 0.86–0.97 (0.71–0.77) | 0.52–0.66 (0.44–0.46) | 0.38–0.53 (0.38–0.40) |

Ranges run across base rates p0 = 0.2 and 0.4. With β = 0, the false-positive rate is 3.5–8%.

What this shows:

1. **One batch can't estimate the link.** With 33 antithesis items the logistic fits are unstable: replicate SDs of the slope run from 0.7 to 80 log-odds units. One batch still gives coder agreement and the rough canonical share (RMSE 0.07–0.09).
2. **Two batches find a strong link (odds ratio about 2.7 per SD) most of the time; a moderate one (about 1.6) needs four batches or more,** and even then is found only about half the time.
3. **Coder error weakens the estimated link.** At four batches it is shrunk about 10–18% with good coders and 23–29% with weaker ones, and interval coverage falls to 0.70–0.90. Adjudicating disagreements doesn't remove this. The real-data model should model the two coders' error rates (a latent-class arm) beside the adjudicated-code arm.
4. **Genre pooling is often degenerate at these sizes** (25–65% of fits singular). The real-data fit should be Bayesian with weakly informative priors on the genre SD. `rstan` and `brms` are installed.
5. **The canonical share is estimated within about ±0.07–0.10 (95%) at four batches.** With a rare category (p0 = 0.2), coder error biases it upward by about 0.02–0.035.

## Consequences

- Add flexible-length arms to the multiverse, for the existing estimates as well as the new rules, with bin width (or smooth length terms) as a fork, tested against a profile the controls weren't built from (logged in `DECISIONS.md`).
- Tell the coders that one batch gives agreement and a rough profile, and that testing the balance link needs at least two batches each, ideally three or four.
- Real-data models: Bayesian multilevel with priors, plus a coder-error arm.

## Check (b) rerun for the v4 prediction (added 2026-10-23)

Prompted by a side-agent note: the v4 abstract tests the antonymy link on length and syntax without lexical recurrence, among pairs with comparable constructions, and `sim_coding.R` had only checked the original, unadjusted test. `build_v4_pool.py` builds `cache/aa_pool_v4.tsv` (358 antithesis pairs: composite balance, the length+syntax part rescaled, a marker type: none / negation / *than* / *instead*-*rather than*). `sim_coding_v4.R` (seed 20261023, 200 draws per cell, 3.1 min) repeats check (b) with the outcome as length+syntax, a marker effect on opposition type (gamma 0 or -0.7 on the logit), and two models per draw: the original and one adding construction type. Summary: `results/coding_v4_summary.tsv`.
- **The construction adjustment costs little.** At 130 antithesis items the 95% half-width goes from about 0.44 to 0.46 on the logit scale (0.63 to 0.69 at 65 items). Power drops by a few points at most; the false-positive rate stays near 0.05 in both models.
- **Dropping lexical recurrence costs nothing at the unit level.** Length+syntax and the composite correlate at 0.99 across the 358 pairs. The distinction will matter, if anywhere, on the local spans.
- **Sample size is unchanged.** A large effect (beta = 1 on the logit per SD of balance) is detected with power 0.83-0.99 at 98-130 items and 0.52-0.89 at 65; a moderate one (beta = 0.5) only 0.30-0.65 even at 130. One batch (33 items) is uninformative either way.
- **Marker groups among the 318 non-calibration pairs:** negation 147, none 71, *than* 60, *instead*/*rather than* 40. Large enough for a common within-construction effect; too small for separate estimates per construction.
- As in the original check, misclassification by the weaker coder pair pulls large effects toward zero (coverage 0.73-0.80 at beta = 1), and 30-60% of fits put the genre variance at zero. Neither is specific to v4.
