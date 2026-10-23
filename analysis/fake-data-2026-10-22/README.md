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

[Sealed until the round-2 coding is complete; full text in the sealed record, fingerprinted in `PREREGISTRATION-SEAL.md`.] Script `sim_coding.R` and its summary are held back with it.

## Consequences

- Add flexible-length arms to the multiverse, for the existing estimates as well as the new rules, with bin width (or smooth length terms) as a fork, tested against a profile the controls weren't built from (logged in `DECISIONS.md`).
- Tell the coders that one batch gives agreement and a rough profile, and that testing the balance link needs at least two batches each, ideally three or four.
- Real-data models: Bayesian multilevel with priors, plus a coder-error arm.

## Check (b) rerun (added 2026-10-23)

[Sealed until the round-2 coding is complete; full text in the sealed record, fingerprinted in `PREREGISTRATION-SEAL.md`.] `build_v4_pool.py` is public; `sim_coding_v4.R` and its summary are held back.
