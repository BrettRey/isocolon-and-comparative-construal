# Fake data through the coded-sample arms (stage 1: per-coder logistic fits)
<!-- SUMMARY: simulated codes on the real 200 round-2 pairs, with coder-style term naming, through every span-level arm; whole-unit arms are unbiased for both coding styles (by construction), while Rency-style naming shifts the clause and phrase arms (direction not established); power is low and detected effects are inflated 2-3x · status: stage 1 done, whole-unit primary logged; stage 2 (Bayesian per-coder and pooled coder-error models) in progress · updated: 2026-11-26 -->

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

- Stage 2 should be one fitting module that takes a codes table, simulated or real, so the match on 2 December runs the code the fake data went through. It should run the **planned Bayesian multilevel per-coder model** (`brms`, weakly informative priors, genre intercept) and the **pooled two-coder error model** (latent true antonymy, coder-specific sensitivity and specificity; Stan) through the same draws. That checks whether pooling recovers power and corrects the attenuation.
- The linking-only rule isn't exercised here. Simulated terms are never linking-only. Stage 2 should plant a few linking-only terms in pairs outside the coded sample, to run arms A, B, C and E.
- Bayesian fits are slow, so stage 2 needs a stated draw budget (for example, 100 draws per β).
- Opposition is drawn independently of balance, so the selection concern Muse raised (conditioning on a detected opposition) isn't simulated.
- The construction marker enters as a covariate but isn't tied to class in the simulation. The 2026-10-23 simulation tied it (γ = −0.7).
