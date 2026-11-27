# Fake data through the coded-sample arms (stage 1: per-coder logistic fits; stage 2: the analysis module)
<!-- SUMMARY: simulated codes on the real 200 round-2 pairs through every coded-sample arm; stage 1: whole-unit arms unbiased by construction, Rency-style naming shifts clause and phrase arms; stage 2 (real scorer and module, brms and pooled error model, 7,000 draws): whole-unit primaries unbiased under independent errors, power 23-60% at the planted effects, pooled model removes attenuation but not low power and loses most of its power when error rates differ from stage 1's (partly its prior centres, not their width), form-biased reports defeat every arm; arms added after stage 2 (WordNet, no trimming, pooled accuracy priors SD 2, refit rule) run, with WordNet flags simulated · status: stages 1 and 2 done · updated: 2026-11-26 -->

Step 5 of the plan logged in `DECISIONS.md` on 2026-11-26. Built and run by Claude Code (claude-opus-5-5) at Brett's instruction ("go"). **No round-2 codes are read**: the terms and the codes are simulated. The real 200 pairs, their texts, their construction markers and their scores are used. Nothing here joins the real codes with labels or scores.

## Files

- `sim_terms.py`: names terms in four styles on each real pair, at random from the pair's own words, and scores the spans with the registered span rule (`../coded-sample-2026-10-23/term_spans.py`). Writes `cache/terms.tsv` (ignored by git).
- `sim_coded.R [draws] [unit|clause]`: simulates codes and fits the per-coder arms. Writes `results/sim_coded_summary_<truth>.tsv`, with draws in `results/sim_coded_draws_<truth>.tsv` (ignored by git).
- `results/sim_coded_run_<truth>.log`: the printed summaries.

## Design

- **Pairs:** 192 of the 200 round-2 pairs. Eight have a unit with no content word to name.
- **Naming styles**, by class, follow the term lengths and locations in the clean codes (counted on 2026-11-26; no scores were looked at). "Word" is a single word in each unit, "short" is 2–3 words, "long" is 6–8 words, and "whole" is the whole unit.

  | Coder | "Opposites on their own" | "Only here" |
  | --- | --- | --- |
  | A (Cathal-like) | 72% word, 28% short | 47% word, 44% short, 9% whole |
  | B (Rency-like) | 61% word, 11% short, 28% whole | 93% whole, 7% long |
  | Uniform (control) | word | word |

  The uniform coder has B's error rates but names every pair with single words, so it separates the effect of span size from the effect of coding noise.
- **Codes:**
  - True opposition is drawn at 0.5.
  - True conventional antonymy is drawn with logit(*p*) = *a* + β·*z*, where *a* gives P(antonymy | opposition) ≈ 0.14.
  - Each coder sees both with error, tuned to the observed counts. A codes about 101 oppositions and 8.6 antonym pairs (real: 103 and 9); B about 85 and 17.3 (real: 88 and 18).
- **Where the true link lives:**
  - *z* is the standardized length+syntax balance of the whole units (`unit`).
  - In a second run, *z* is the clause-span balance around single words (`clause`).
  - β is 0 (no effect), 0.75 (moderate) or 1.5 (large), in log-odds per SD of balance.
- **Arms, per coder:** `glm(conventional ~ scale(balance) + construction marker, binomial)`, with balance measured on whole units, clause spans or phrase spans. Each uses either the composite or length+syntax. One more arm adds log clause-span length as a covariate.
- **Draws:** 500 per β per truth.
- **Reported:** the mean estimate; the share of 95% Wald intervals wholly above zero (detected, right direction) and wholly below it (wrong direction); and the mean estimate among detected draws.

## Results (length+syntax arms; composite arms are within 0.02 of them)

**No true effect (β = 0)**, the same for both truth versions:

| Coder | Arm | Mean estimate | Right-direction detections | Wrong-direction detections |
| --- | --- | --- | --- | --- |
| A | unit | −0.034 | 2.0% | 2.6% |
| A | clause | −0.051 | 2.6% | 2.2% |
| A | phrase | −0.065 | 2.8% | 2.6% |
| B | unit | −0.006 | 2.6% | 2.0% |
| B | clause | −0.078 | 2.0% | 4.2% |
| B | clause + span length | −0.105 | 1.2% | 5.0% |
| B | phrase | −0.068 | 3.6% | 7.0% |
| uniform | unit | 0.001 | 1.8% | 2.2% |
| uniform | clause | 0.003 | 2.6% | 1.8% |
| uniform | phrase | −0.007 | 3.6% | 1.4% |

**Share of draws detecting the effect in the right direction:**

| Coder | Arm | β 0.75, unit truth | β 1.5, unit truth | β 0.75, clause truth | β 1.5, clause truth |
| --- | --- | --- | --- | --- | --- |
| A | unit | 31% | 63% | 24% | 48% |
| A | clause | 23% | 48% | 26% | 57% |
| A | phrase | 11% | 21% | 13% | 19% |
| B | unit | 20% | 49% | 16% | 39% |
| B | clause | 16% | 33% | 14% | 36% |
| B | phrase | 13% | 20% | 9% | 20% |

**Inflation of detected effects (Gelman and Carlin's Type M).** With β = 0.75 and unit truth, detected draws average 2–3 times the mean estimate. For B on the unit arm it's 0.82 against 0.36.

## What it shows

1. **Rency-style naming shifts her clause and phrase arms; her whole-unit arm doesn't shift.** With no true effect, B's clause arm averages −0.08 and its phrase arm −0.07. Their wrong-direction rate is 4–7%, against the nominal 2.5%. The uniform coder, with the same error rates but single-word naming, shows no shift. So the shift comes from span size going with the predictor, as flagged on 2026-11-26. Its direction here (against the prediction) depends on the simulated single words, which were placed at random; real opposed words could shift it the other way. Adding span length as a covariate doesn't remove it (−0.105).
2. **The whole-unit arms are unbiased for every coder, but that was built in.** The simulated codes depend on the units only through the planted effect, and whole-unit scores ignore the named terms, so this shows the term-size problem in the clause and phrase arms, not that whole-unit scores are free of confounding. Stage 2 tests one confound they could have: conventional antonyms sitting in shorter or longer units. For B they match or beat the clause arm wherever the true link is planted. For A the clause arm does slightly better only when the link is planted at clause level (57% against 48% at β = 1.5).
3. **The phrase arms are weak everywhere.** They detect 9–21% of effects, and B's phrase arm has the highest wrong-direction rate. That fits the registered plan's warning that bare terms make length and category match almost automatically.
4. **Power is low.** A moderate effect is detected 9–31% of the time, a large one 19–63%. The abstract's "the test will be weak" is right.
5. **Any detected effect will be overstated** (Type M of about 2–3), and coding error shrinks the average estimate. For B the mean is about 40–50% of the planted β, for A about 60–70%. A null result is uninformative, as the reviewers said.
6. **A's small negative means with no effect are within Monte Carlo noise.** The unit arm's −0.034 is about 1.7 Monte Carlo standard errors from zero. All of A's arms use the same draws, so net of it the clause and phrase arms sit at about −0.02 and −0.03. Four of A's 1,500 null fits failed (about 8.6 antonym pairs per draw).

**Decision.** On these results the whole-unit arm became the primary for both coders, with clause and phrase spans as sensitivity arms (Brett, logged in `DECISIONS.md` on 2026-11-26, before the match).

## What this run is not

- It isn't the analysis script that item 5 of the 2026-11-26 entry calls for. It's a plain `glm` harness, separate from the code that will run on the real codes.
- Interval coverage is shown only with no true effect. With a planted effect, coding error means each arm's true value differs from β, so only detection rates and inflation are reported.
- The linking-only arms (A, B, C, E) aren't exercised.
- Neither Bayesian model has been run.
- The power figures aren't comparable with the 2026-11-22 rerun (0.35–0.85). That used different pairs (the 318 antithesis pairs), different rates and an adjudicated `glmer` model.

## Limits and next steps

Stage 2 (below) took up the first three points.

- Stage 2 should be one fitting module that takes a codes table, simulated or real, so the match on 2 December runs the code the fake data went through. It should run the **planned Bayesian multilevel per-coder model** (`brms`, weakly informative priors, genre intercept) and the **pooled two-coder error model** (latent true antonymy, coder-specific sensitivity and specificity; Stan) through the same draws. That checks whether pooling recovers power and corrects the attenuation.
- The linking-only rule isn't exercised here. Simulated terms are never linking-only. Stage 2 should plant a few linking-only terms in pairs outside the coded sample, to run arms A, B, C and E.
- Bayesian fits are slow, so stage 2 needs a stated draw budget (for example, 100 draws per β).
- Opposition is drawn independently of balance, so the selection concern Muse raised (conditioning on a detected opposition) isn't simulated.
- The construction marker enters as a covariate but isn't tied to class in the simulation. The 2026-10-23 simulation tied it (γ = −0.7).

# Stage 2: the analysis module, the Bayesian models and the full arm grid

Run on 2026-11-26 by Claude Code (claude-opus-5-5) at Brett's instruction ("yes, log it and go on to stage 2"). **No round-2 codes are read.** The terms, codes and Q5/Q6 answers are simulated. The real pairs, their whole-unit scores, construction markers, genres and batches are used.

## What's new against stage 1

- **The code is the real code.** Candidate terms (`sim_candidates.py`) are written as a codes table and scored by `analysis/coded-sample-2026-11-26/score_terms.py`, the scorer the real codes will use. Every fit goes through `analysis/coded-sample-2026-11-26/coded_fit.R` (`cf_run`), the module the real codes will use.
- **Models.** Each coder's Bayesian multilevel logistic model (`brms`, `conv ~ x + frame + (1 | genre)`), and the pooled two-coder error model (`pooled.stan`). Both are described in that folder's README. The full arm grid also runs with `glm`, a fast stand-in for the brms fit that has no genre term and no prior.
- **The generator.**
  - It adds genre effects (SD 0.5) and Q4 "unsure" answers (4% of coder A's oppositions).
  - It simulates Q5 answers tied to the construction markers, with coder-specific error (25% for A, 35% for B).
  - It plants about one narrow and one wide linking-only term per coder among the "only in context" items, on pairs other than R2-008, R2-049, R2-187 and R2-188.
  - It uses the real batches, so the leave-one-batch-out arms run.
- **Scenarios**, with P(conventional | opposition) about 0.14:

  | Scenario | What changes | β |
  | --- | --- | --- |
  | S1 | Independent errors at stage 1's rates | 0, 0.75, 1.5 |
  | S2 | On 30% of pairs both coders are misled: false "opposites on their own" ×3, true ones ×0.5 | 0, 1.5 |
  | S3 | Error rates away from the pooled model's prior centres (A: 0.62, 0.70, 0.40, 0.995; B: 0.55, 0.92, 0.95, 0.80 for sensitivity and specificity on opposition, then on antonymy) | 0, 1.5 |
  | S4 | Form-biased reports: the log-odds of reporting "opposites on their own" rise by 0.6 per SD of balance | 0 |
  | S5 | Antonyms sit in shorter units: log-odds −0.75 per SD of log unit length, no balance effect | 0 |

- **Draws.**
  - The glm grid (every per-coder arm except the prior-width ones) ran on 1,000 draws at β = 0 and 500 at each planted β.
  - brms (both whole-unit primaries, the clause arm and the size-controlled arm) and the pooled model (both whole-unit measures) ran on the first 300 draws at β = 0 and the first 200 at each planted β.
  - brms used 2 chains of 2,000 iterations, the pooled model 2 chains of 1,000.
  - That's 7,000 draws in all, 2,300 of them with the Bayesian fits.
  - Wall time was 2 h 15 min on 8 cores. A glm-grid draw costs about 0.4 s on one core, and a draw with the Bayesian fits about 31 s.
- **Smoke test.** The full arm list, with brms and the pooled model, ran once on one dataset (S1, β = 0.75): 188 fits, no failures (`results/stage2_smoke_fits.tsv`, `results/stage2_smoke_descriptives.txt`). It's the only run of the prior-width arms.

Monte Carlo standard errors are in brackets. All the tables are in `results/stage2_tables.md`, from `summarise_stage2.R`.

## Results

**1. The whole-unit primaries are unbiased with no effect when errors are independent (S1, brms, 300 draws).** As in stage 1, that's built in: the simulated codes depend on the units only through the planted effect. S5 (result 6) is the test of a confound.

| Coder | Arm | Mean estimate | Right direction | Wrong direction |
| --- | --- | --- | --- | --- |
| A | whole unit, composite | −0.001 (0.021) | 0.7% (0.5) | 1.3% (0.7) |
| A | whole unit, length+syntax | −0.000 (0.021) | 1.7% (0.7) | 1.3% (0.7) |
| B | whole unit, composite | 0.002 (0.017) | 2.0% (0.8) | 3.3% (1.0) |
| B | whole unit, length+syntax | 0.004 (0.017) | 2.3% (0.9) | 2.7% (0.9) |
| B | clause span, length+syntax | −0.059 (0.019) | 2.3% (0.9) | 5.7% (1.3) |
| pooled | whole unit, composite | 0.007 (0.025) | 0.0% (0.0) | 0.3% (0.3) |
| pooled | whole unit, length+syntax | 0.009 (0.025) | 0.3% (0.3) | 0.7% (0.5) |

The glm grid, with 1,000 draws, gives the same picture.
- **Coder A's arms.** Every arm has wrong-direction rates of 1.5–2.2% (0.4–0.5).
- **Coder B's whole-unit arms.** These have wrong-direction rates of 1.8–2.6%.
- **Coder B's clause and phrase arms.** These shift: the means run from −0.053 to −0.078 on clause spans and from −0.015 to −0.085 on phrase spans. Their wrong-direction rates are 3.7–4.6% on clause spans and 4.1–7.6% on phrase spans (0.6–0.8). That repeats stage 1, now through the real scorer.
- **Span length as a covariate.** It makes the shift slightly larger (−0.076 and −0.078).

**2. Power is low, and pooling doesn't raise it (S1, brms and pooled, 200 draws per β).**

| Arm | β = 0.75: detected | Mean estimate | β = 1.5: detected | Mean estimate |
| --- | --- | --- | --- | --- |
| A, whole unit, length+syntax | 23.5% (3.0) | 0.44 | 59.5% (3.5) | 0.81 |
| B, whole unit, length+syntax | 23.5% (3.0) | 0.31 | 45.5% (3.5) | 0.55 |
| A, clause span | 18.0% (2.7) | 0.34 | 44.0% (3.5) | 0.66 |
| B, clause span | 17.0% (2.7) | 0.21 | 30.0% (3.2) | 0.41 |
| pooled, whole unit, length+syntax | 17.5% (2.7) | 0.64 | 56.0% (3.5) | 1.13 |

- **Attenuation.** Per-coder estimates are shrunk by coding error: A's mean is 54–59% of the planted β and B's 36–41%. So per-coder intervals cover β less often than 95% (at β = 1.5, 62% for A and 19% for B). That's attenuation, not miscalibration.
- **The pooled model.** It removes most of the attenuation (its mean is 75–86% of β) and its intervals cover β in 99–100% of draws. They're wide enough that it detects no more often than coder A alone.
- **Type M.** Among detections, the mean estimate is 2.0–2.4 times the primary's own mean estimate at β = 0.75 (2.2 for A, 2.4 for B, 2.0 for the pooled model; in multiples of β, 1.26 for A, 0.97–0.98 for B and 1.67–1.71 for the pooled model), and 1.2–1.5 times at β = 1.5 (pooled 1.2). The clause arms inflate more (2.7 for A and 3.4 for B at β = 0.75).
- **Whole-unit and clause arms.** With the link planted on whole units, the whole-unit arms detect more often than the clause arm for both coders.

**3. Coding errors shared by the coders hurt everything, but the pooled model still covers β (S2).**
- **With no effect.** Coder A's whole-unit means are −0.031 (0.021), with 3.7% (1.1) wrong direction, and B's are +0.027 to +0.028 (0.017), with 4.3% (1.2) right direction.
- **At β = 1.5.** Detection falls to 42–43% for A, 28.5–29% for B and 29–29.5% for the pooled model. The pooled mean is 0.89–0.90 and its intervals cover β in 95–96% of draws.

**4. With error rates unlike stage 1's, the pooled model loses most of its power (S3).**
- **Detection.** With true error rates far from the prior centres, it detects β = 1.5 in 4.0% (1.4) of draws, against 26.5–28.5% for A and 36% for B. Its mean is 0.71 and its coverage 99.5–100%.
- **The priors' share.** On the first 100 of these draws, centring the accuracy priors on the true S3 rates raises detection from 2–3% to 14–15% and the mean from 0.69–0.70 to 0.85. Widening them to SD 2 at the registered centres leaves detection at 2–5% (below, "Arms added after stage 2"). So the centres account for part of the loss. The rest isn't explained by the information in these codes alone: the per-coder primaries detect the same effect in 26.5–36% of draws from them.
- **Mixing.** 62% of its fits have R-hat above 1.01 and 8.3% above 1.05.
- **Consequence.** A null pooled estimate is uninformative unless the posterior coder accuracies are plausible; they're reported with each pooled fit. Agreement between the SD 2 arm and the main fit isn't evidence that the centres are right.

**5. No arm and no model removes form-biased reports (S4, β = 0).**
- **The effect.** If coders are likelier to call a pair "opposites on their own" when it's more balanced, every arm finds an effect that isn't there.
- **The numbers.** Whole-unit means are 0.32 for A and 0.45–0.46 for B, with right-direction detections of 15–16% (2.1) and 36–37% (2.8). The pooled mean is 0.66, with detections of 16–20%.
- **What can rule it out.** The coders saw the text, so only a check of their Q4 answers against an independent antonym classification or against reading the terms outside their sentences could rule this out. Of the WordNet arms (below), only the unit-level one is free of the coders' answers.

**6. Antonyms in shorter units shift the plain whole-unit arm a little, and the size-controlled arm brings it back (S5, β = 0).** The size control is the generating covariate here, so this is its easiest case.
- **Coder B.** The whole-unit means are 0.040–0.042 (0.019) in brms, about two Monte Carlo SEs from zero, with 5.7% (1.3) right-direction detections. With the size control it's 0.013, with 3.7% (1.1). The glm grid gives 0.037–0.041 against 0.007–0.009, with 3.9% against 2.9% (0.6).
- **Coder A.** The glm estimates are noisier, from −0.038 to 0.036.
- **Why the confound is small.** Whole-unit length+syntax balance and log unit length correlate at only −0.18 in the 192 pairs.
- **The pooled model.** It has no size control, and its mean is 0.049–0.054.

**7. The multiverse table with no effect (glm, 34 per-coder arms, full data, 1,000 draws).** Here's what each coder's multiverse table looks like when there's nothing to find. The arms are glm stand-ins for brms. The prediction is directional, so the column that matters for a false claim is the share of draws with at least one interval wholly above zero.

| Scenario | Coder | Arms excluding zero per draw: mean | 95th percentile | At least one arm excludes zero | At least one wholly above zero | Mean correlation between arms |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | A | 1.29 | 12 | 14.3% (1.1) | 7.6% | 0.61 |
| S1 | B | 2.49 | 14 | 20.9% (1.3) | 8.4% | 0.77 |
| S4 | A | 3.95 | 22 | 28.3% (1.4) | 26.4% | 0.69 |
| S4 | B | 8.38 | 34 | 51.1% (1.6) | 49.6% | 0.77 |

The arms are highly correlated, so when they exclude zero they do it together. In one draw in five, Coder B's table shows some arms excluding zero with no effect present, and one draw in twenty shows 14 or more of the 34. A run of arms agreeing is therefore weak evidence by itself. The registered arms and the pooled model are what the conclusion rests on.

**8. Other arms (glm grid).**
- **Leave-one-batch-out.** It behaves as expected: with no effect, every left-out fit has wrong-direction rates of 1.5–3.1%. At β = 1.5, detection falls from about 59% to 40–49% for A, and from 45% to 28–38% for B.
- **Either-coder class.** It's unbiased, and it detects β = 1.5 in 60% of draws.
- **Both-coder class.** It shifts with no effect (−0.06 to −0.07 (0.023)) and its glm fit failed in 14 of 1,000 draws.
- **Q5 and no-construction arms.** These match the primaries, but that's not a test, because the construction marker isn't tied to class in this generator (below).

## Convergence

| Model | Fits | R-hat > 1.01 | R-hat > 1.05 | Any divergence | Failed |
| --- | --- | --- | --- | --- | --- |
| brms | 18,400 | 2.7% | 0.0% | 0.4% | 0 |
| pooled | 4,600 | 30.0% | 2.5% | 0.2% | 0 |

The pooled model's chains are short here (2 × 1,000), and most of its R-hat problems come from S3 (above). The real run uses 4 chains of 2,000 for both models and should be checked fit by fit.

## Not exercised by this fake data

- **The prior-width arms.** glm has no prior, and these arms weren't in the Bayesian subset; they ran once in the smoke test.
- **Construction confounding.** The construction marker and Q5 aren't tied to the class of opposition here (the 2026-10-23 simulation tied it, γ = −0.7). The no-construction and Q5 arms run, but they aren't tested against the confound they exist for.
- **Unmatched and one-term items.** Every simulated term was found in its unit. The real codes have some of each, which the descriptives count.
- **Selection on opposition.** Opposition is drawn independently of balance, so conditioning on a detected opposition isn't simulated.
- **The WordNet arms' power and bias.** Their flags are simulated at invented rates (below), so neither is estimated.

## Arms added after stage 2

Added the same evening (`sim_stage2.R newarms`, `acc2` and `oracle`): the WordNet arms, the no-trimming arms, the pooled model with accuracy priors of SD 2, and the refit rule (`../coded-sample-2026-11-26/README.md`). The stage 2 results above are for its own arm list, and the multiverse table (result 7) is for the 34 per-coder arms it names. `sim_stage2.R` leaves the new arms out of `ARMS`. Rerunning S1 at β = 0, draws 1–5, through `one_draw` (`check_repro.R`: the glm grid on all five, brms and the pooled model on draw 1) matched all 450 stored fits to within 10⁻¹⁴. A `smoke` rerun would differ by design: its descriptives now include WordNet tables, and the module adds `refit` and `problem` columns.

**Scoring.** Rescoring the 4,005 candidate codes with the new scorer left every existing column of `pairs.tsv` and `spans.tsv` unchanged. On the 3,429 it scores without trimming (the other 576 are linking-only or unmatched), trimming the untrimmed spans gave the registered spans.

**WordNet flags are simulated here.** The WordNet flag on a simulated term is a real WordNet result on words from the real pairs. Beside the balance scores, it would be a partial look at the outcome. So these runs replace the flags with draws from the simulated truth, at rates chosen for the check (`WN_RATES`): a conventional pair is flagged with probability 0.6 and any other pair with 0.05 (0.5 and 0.03 for heads; 0.6 and 0.05 for units). The real flags on simulated terms were counted, never fitted. Nothing here estimates the WordNet arms' power, or their bias under real term naming.

- **Every new arm fits** (one draw, S1, β = 0.75, brms and glm). With the flags blank (no nltk, or the unit flag still sealed), every WordNet arm returns "no rows" instead of failing.
- **No effect (S1, β = 0; glm, 500 draws).** WordNet arm means are −0.06 to 0.02, with wrong-direction rates of 1.0–2.8%. Coder A's head arm is the lowest, at −0.053 to −0.056 (0.020).
- **Form-biased answers (S4, β = 0).** WordNet arm means are −0.03 to 0.02, with right-direction detections of 1.4–3.6%, against 0.16–0.39 and 8–25% for the no-trimming arms, which use Q4. The simulated flags don't depend on Q4, so this confirms only that the code doesn't read Q4 for these arms. Whether real flags escape form bias depends on how the coders name terms, which isn't simulated.
- **At β = 1.5, under the chosen rates.** Means are 0.68–0.74 for the term arms, 0.79–0.82 for the head arms and 0.48 for the unit arm, with detections of 39–49% and 43%.

**No trimming (glm, 500 draws).** The untrimmed spans behave like the trimmed ones, compared with stage 2's rule A arms (different draws).
- At β = 1.5, A's clause arm has means of 0.81–0.84 (detection 45–47%) against 0.79–0.80 (44%), and B's 0.47–0.48 (33%) against 0.44 (28–29%).
- Under S4 the false effects match: 0.16–0.39 against 0.14–0.37.
- With no effect, B's phrase arm has means of −0.06 to −0.07 (0.018) and wrong-direction detections of 7.4–7.6%, against −0.04 to −0.06 and 5.6–5.7% trimmed.

**Refit rule.** With chains far too short (2 × 40), the brms whole-unit fit was flagged for both coders, refit at 4 × 4,000 and adapt_delta 0.99, and came back unflagged. So was a pooled fit at 2 × 60: R-hat 1.50 before the refit, 1.006 after (`check_repro.R`).

**Pooled accuracy priors at SD 2 (`acc2`; 2 chains of 1,000, as in stage 2).** These ran on stage 2's own first 100 draws (same seeds; the simulated truth matched in every draw), so each fit pairs with an SD 1 fit.

| Scenario | β | Prior SD | Mean | Detection | Fits with problems |
| --- | --- | --- | --- | --- | --- |
| S1 | 0 | 1 | 0.005–0.011 | 0–1% | 25–34% |
| S1 | 0 | 2 | 0.006–0.013 | 0–1% | 46% |
| S1 | 1.5 | 1 | 1.12–1.14 | 58–59% | 18% |
| S1 | 1.5 | 2 | 1.10 | 60–61% | 33–34% |
| S3 | 1.5 | 1 | 0.69–0.70 | 2–3% | 58–60% |
| S3 | 1.5 | 2 | 0.70–0.71 | 2–5% | 66–80% |

Ranges are over the composite and length+syntax measures. Problems are R-hat above 1.01 or any divergence, at 2 chains of 1,000. Widening the accuracy priors changes neither the estimate nor detection, and the posterior accuracies move by 0.04 or less, so the arm can't show dependence on the prior centres. It mixes worse.

**Prior centres at the true rates (`oracle`, S3, β = 1.5, the same 100 draws).** The pooled model's prior centres are now data inputs (`mu_fa` … `mu_dconv`), with the registered values as defaults. Refitting three draws at the registered centres reproduced stage 2's fits exactly.
- Centred on S3's true rates, at SD 1, it detects β = 1.5 in 14–15% of draws (2–3% at the registered centres), with mean 0.85 (0.69–0.70) and mean interval width 3.0 (3.5).
- Its posterior accuracies come close to the true rates. Coder A's sensitivity to an opposition, for example, falls from 0.80 to 0.64 (true 0.62).
- That's still below the per-coder primaries in the same scenario (26.5–36%).

## Files

- `sim_candidates.py`: candidate terms as codes. Run it, then `score_terms.py` (commands in its docstring). Output goes to the ignored `cache/`.
- `sim_stage2.R smoke | time | run | newarms | acc2 | oracle`: the smoke test, the timing check, the draws, and the checks of the arms added after stage 2 (`results/newarms_*`).
- `summarise_newarms.R`: the SD 2 and true-centre tables (`results/newarms_acc2_summary.tsv`, `results/newarms_oracle_summary.tsv`). Their SD 1 side comes from the ignored stage 2 draws (`results/stage2_draws_S1_b0.tsv`, `_S1_b1.5`, `_S3_b1.5`), so rerunning it needs `sim_stage2.R run` first.
- `check_repro.R`: the reproduction check and the pooled refit check (above). It also reads the ignored `results/stage2_draws_S1_b0.tsv`. Draws go to `results/stage2_draws_<scenario>_b<beta>.tsv` (ignored), with progress in `results/stage2_run.log`.
- `summarise_stage2.R`: `results/stage2_summary.tsv`, `results/stage2_multiverse_null.tsv`, `results/stage2_exercised.tsv` and `results/stage2_tables.md`.
