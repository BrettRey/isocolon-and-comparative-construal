# Fake data for the expert form experiment
<!-- SUMMARY: sizing simulation for the restructured expert experiment (Part 1 terms-alone test, Part 2 crossed rewrite test); glmer stand-in, 400 draws per cell; Part 1 with two experts matches one coder's precision, Part 2 only works on enriched items and can't separate form sensitivity from awkward rewrites without a naturalness measure · status: first run and follow-up done (extraction bias, naturalness, Bayesian check) · updated: 2026-11-28 -->

Run by Claude Code (claude-opus-5-5) on 2026-11-28, before any expert is asked (Brett: "let's run it with fake data first"). Design: `../coded-sample-2026-11-26/EXPERT-FORM-EXPERIMENT.md`, as restructured after the four-model review. No expert judgment exists, so everything here is simulated.

**Real inputs:**
- the standardized whole-unit balance of the 200 pairs;
- which 131 of them either coder marked as an opposition.

**Script:** `sim_experts.R`. **Results:** `results/part1_*.tsv` and `results/part2_*.tsv` (400 draws per cell, 7.3 minutes).

**The estimator.** `glmer`, a fast stand-in for sizing, as `glm` was in stage 2. Its standard errors aren't trustworthy with two raters (below), so a Bayesian check on a subset comes next. The SD of the estimates across draws (`sd_est`) is the better guide to precision.

## Part 1: terms alone on every opposition passage

**What's simulated.**
- **Antonymy:** each passage's latent antonymy is α + β·balance + 2.2·noise, with about 15% of judgments "opposites".
- **Raters:** each expert judges every passage once, with a small severity difference between experts.
- **"None":** about 10% of passages yield no short pair, fewer where antonymy is strong. In the select worlds, "none" is also more likely at higher balance. "None" passages are either dropped (exclude) or counted as "only in context" (context).
- **Fit:** a one-parameter IRT model with a latent regression, `y ~ balance + rater + (1 | item)`.

| Raters | β (truth) | SD of estimate | Share of intervals above 0 |
|---|---|---|---|
| 2 | 0 | 0.25–0.31 | 0.2–2% |
| 2 | 0.5 | 0.28–0.40 | 3.5–21% |
| 2 | 1 | 0.49–0.63 | 15–45% |
| 4 | 0 | 0.28–0.32 | 0.2–6% |
| 4 | 0.5 | 0.31–0.32 | 21–49% |
| 4 | 1 | 0.33–0.37 | 67–92% |

(Each range runs over the four combinations of select and none-mode.)

**Findings.**
1. **Two experts give roughly one coder's precision.** That's about the precision of one coder's registered estimate (figures in the ignored run folder). Part 1's value is in where the judgment is made, not in sharper estimates.
2. **The fast estimator's standard errors are wrong at two raters.** With two judgments per passage they're far too wide (mean SE 1.0–1.5 against an SD of 0.25–0.6 across draws, z SD 0.4–0.9). At four raters they're nearly right (z SD 0.75–1.0, 95% coverage 0.94–0.98). The Bayesian check matters most for the two-rater case.
3. **"None" matters only if it depends on balance.**
   - **If it doesn't:** both ways of counting it are unbiased.
   - **If "none" rises with balance:** dropping those passages biases β up by about 0.07–0.15, and counting them as "only in context" biases it down by about 0.03–0.17.
   - **What to do:** record "none" rates by balance in the real run, and report both versions.
4. **Not yet simulated: extraction bias,** where the extracted pair looks more like opposites when the passage is balanced. It adds directly to β (a shift of η per SD shows up as β + η), and Part 1 can't separate the two. Only a measurement of how extraction reacts to balance can, such as the models naming terms on original and rewritten passages in the form test.

## Part 2: rewritten against control, crossed

**What's simulated.**
- **Allocation:** each expert judges J items once. Two thirds are balance-lowering rewrite against control rewrite, a sixth original against balance-lowering, and a sixth original against control, counterbalanced between the experts.
- **Rewrites:** balance-lowering rewrites lower balance by about 1.2 SD, and control rewrites by about 0. Rewriting itself lowers "opposites" by 0.2 on the log-odds scale.
- **Confound worlds:** awkwardness grows with the size of a balance-lowering rewrite, adding −0.2 per SD of rewrite size.
- **"Opposites" rate:** 15% of answers (the real rate, items spread widely) or 35% (enriched for borderline items).
- **Fit:** `y ~ dbal + rewritten + rater + (1 | item)`.

**Without the confound:**

| "Opposites" rate | J per expert | γ = 0: SD of estimate | γ = 0.6: share of intervals above 0 | 95% coverage |
|---|---|---|---|---|
| 15% | 100 / 150 / 250 | 2.2 / 1.2 / 0.75 | 30 / 58 / 73% | 0.55–0.87 |
| 35% | 100 / 150 / 250 | 0.31 / 0.24 / 0.19 | 43 / 61 / 82% | 0.93–0.96 |

At the real rate, the γ = 0.6 estimates average 1.8–2.0. They're biased upward, because there are too few "opposites" answers to fit.

**With the confound, at 35%:** at γ = 0, the estimate averages +0.18 to +0.20, and intervals land above zero in 10–18% of studies (against 2–3% without it). 95% coverage falls to 0.82–0.92.

**Findings.**
1. **Enriching is essential.** At the real 15% rate, the experiment can't measure γ at any size tried, and the estimator itself breaks down. It needs items chosen where "opposites" is genuinely in doubt, around a third of answers.
2. **Size.** At 35%, 150 judgments per expert gives an SD of about 0.24 at γ = 0 and finds γ = 0.6 in about 60% of studies. 250 gives 0.19 and about 80%.
3. **Awkwardness that grows with the rewrite shifts γ one for one.** Comparing rewritten with control doesn't remove it, because only the balance-lowering rewrite carries it. A blind naturalness rating of every version, entered as a covariate, is needed. Rewrites matched on naturalness would also do it.

## Follow-up run (`sim_experts2.R`, 9 minutes)

**A. Extraction bias (Part 1, 400 draws per cell).** The extracted pair's apparent antonymy rises by η per SD of balance, because whoever extracts reads the passage.

| η | Bias in the β estimate | Share of intervals above 0 when β = 0 |
|---|---|---|
| 0 | about 0 | 0.5–2% |
| 0.3 | +0.27 to +0.32 | 4–19% |
| 0.6 | +0.55 to +0.66 | 12–56% |

The second column runs over the none-modes and two or four raters, and the third rises with raters. The bias passes straight into β, one for one. Part 1 can't tell it from a writer link, and more raters only make a biased estimate look surer. Extraction bias of 0.6 per SD would be as large as the S4 coder bias. So extraction has to be measured or designed out, not assumed away.

**B. A naturalness rating (Part 2, items enriched to about 35% "opposites", 400 draws per cell).** Each version gets a blind naturalness rating with noise of SD 0.5, entered as a covariate. The awkwardness confound is −0.2 per SD of rewrite size.

| Covariate | Bias at γ = 0 (J = 150 / 250) | SD of estimate (J = 150) | Share of intervals above 0 at γ = 0.6 (J = 150 / 250) |
|---|---|---|---|
| none | +0.17 / +0.16 | 0.23 | 79 / 95% |
| naturalness rating | +0.11 / +0.11 | 0.33 | 51 / 71% |

A noisy rating removes only about a third of the confound, and because naturalness tracks the size of the rewrite, it costs precision. Controlling naturalness by design looks better: keep only balance-lowering rewrites rated as natural as their control, or have several people rate naturalness so the measure is less noisy. Without the confound, both fits are unbiased.

**C. Bayesian check (brms, 100 draws per cell).**
- **Priors:** coefficients normal(0, 1); intercept student_t(3, 0, 2.5); item SD half-normal(0, 2.5).
- **Sampling:** 4 chains of 1,000 iterations. The largest R-hat was 1.03–1.05, so the real run would use longer chains and the registered refit rule.

| Cell | SD of estimate | Mean posterior SD | 95% coverage | Share of intervals above 0 |
|---|---|---|---|---|
| Part 1, two raters, β = 0 | 0.28 | 0.32 | 0.99 | 0% |
| Part 1, two raters, β = 0.5 | 0.28 | 0.32 | 0.96 | 37% |
| Part 2, J = 150, 35%, γ = 0 | 0.24 | 0.25 | 0.93 | 5% |
| Part 2, J = 150, 35%, γ = 0.6 | 0.25 | 0.28 | 0.97 | 69% |

The Bayesian fit corrects glmer's error bars at two raters: posterior SDs match the spread of estimates, and coverage is near nominal. Part 1 with two experts detects β = 0.5 in about 37% of studies, against glmer's 8–15%.

## What this implies

1. **Part 1** (terms alone) gives about one coder's precision with two experts (SD about 0.28). Its value depends entirely on extraction. An extraction step that responds to balance passes straight into the estimate, so extraction needs its own check: drafters naming pairs on original and rewritten versions of some passages, or the models' form test.
2. **Part 2** (rewrites) needs items enriched to borderline antonymy and about 150–250 judgments per expert. It also needs rewrites matched on naturalness by design, since a noisy naturalness rating corrects only part of the confound.
