# Fake data for the rater panel: model raters that share their errors
<!-- SUMMARY: simulated human coders, adjudicator and three LLM raters on the real 200 pairs, through the registered pooled error model and a draft shared-reading model; first 100 draws: naive fits mark the coders down under a shared misreading and fake a balance effect when it rises with balance; the shared-reading model with its balance term free keeps the precision gain and stays near nominal, but the 200 can't pin that term · status: draft, not a logged amendment (waiting on Brett) · updated: 2026-11-27 -->

Built by Claude Code (claude-opus-5-5) on 2026-11-27, after a side agent's note: models trained on similar text may make the same mistakes. A rater model that assumes independent errors would then count one shared reading three times and mark the human coders down. **This isn't a logged amendment yet.** Brett hasn't agreed the change to the protocol, so nothing here is in `DECISIONS.md` or `PROTOCOL.md` as a decision.

No round-2 codes are read. The real 200 pairs and their whole-unit length+syntax balance scores are used, from stage 2's `cache/scored/pairs.tsv`. Nothing joins codes with labels or scores.

## Files

- `sim_panel.R`: the simulator and the fits (`smoke`, `run DRAWS`, `smokedep`, `dep DRAWS`). The `run` and `dep` modes fit the same simulated draws, because each draw's seed depends only on its world, β and number.
- `panel.stan`: the draft shared-reading model.
- `summarise_panel.R`: one row per world × β × fit.
- `results/`: draws, logs and `panel_summary.tsv`.

## Design

- **Truth.** As in stage 2: opposition at 0.5, and conventional antonymy given opposition at about 0.14, with logit slope β on balance and a genre effect.
- **Coders.**
  - Simulated coders A (Cathal-like) and B (Rency-like) at stage 2's S1 rates, with errors independent given the truth.
  - An adjudicator H codes every pair on which A and B give different classes, plus 17 agreed pairs, at middling rates.
- **Model raters.** Three models, each with three runs.
  - The shared error is a continuous misreading of each pair, the same for every model (scale `lam` on the logit). On top of that, each model has its own pair effect, shared by its runs (SD 0.7).
  - In W3, every model's "opposites" logit also rises with balance (`kappa * z`).
  - A model's code is its modal answer over its runs (protocol section 6).
  - Neither fit has this mechanism, so a fit that copes isn't just recovering its own assumptions.
  - Model rates are a spread, not the pilot's, because the 40 pilot pairs are all antithesis relations.
- **Worlds.**
  - W1: model errors independent between models (`lam` 0).
  - W2: a shared misreading (`lam` 2).
  - W3: a shared misreading that rises with balance (`lam` 2, `kappa` 0.8), at β = 0.
- **Fits.**
  - `h2`: A and B, the registered pooled arm.
  - `h3`: A, B and H.
  - `naive`: A, B, H and the three models as independent raters.
  - `naiveX`: the same without H.
  - `dep`: A, B, H and the models through `panel.stan`. The models report from one shared machine reading `m`, with `P(m | state)` estimated.
  - `depk`: as `dep`, but the machine reading of "opposites" may also rise with balance (`kap`).
  - `depkX`: `depk` without H.
- **Settings.** All fits use the module's priors. The reading logits in `panel.stan` are normal(−2, 1). Each fit runs 2 chains of 1,000 iterations, with no refit.

## First results (20 draws per cell; Monte Carlo SE of a mean estimate about 0.1)

| World | β | Fit | Mean estimate | Posterior SD | 95% coverage | Detected, right direction |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | 1.5 | h2 / h3 | 1.24 / 1.28 | 0.65 / 0.57 | 1.00 / 1.00 | 0.60 / 0.80 |
| W1 | 1.5 | naive | 1.38 | 0.44 | 0.90 | 0.90 |
| W2 | 1.5 | h3 | 1.27 | 0.55 | 1.00 | 0.85 |
| W2 | 1.5 | naive | 0.97 | 0.41 | 0.80 | 0.95 |
| W3 | 0 | h2 / h3 | 0.24 / 0.21 | 0.66 / 0.56 | 1.00 / 0.90 | 0.00 / 0.10 |
| W3 | 0 | naive / naiveX | 0.66 / 0.72 | 0.37 / 0.38 | 0.50 / 0.45 | 0.50 / 0.55 |

1. **With independent model errors (W1), the models help.** The posterior SD falls from about 0.6 to 0.4, detections rise, and the coders' accuracy is recovered.
2. **A shared misreading (W2) marks the coders down in the naive fit.** The fitted rate at which they spot true opposites is 0.17–0.23 below the truth (A 0.60, B 0.85). Their rate of spotting oppositions is 0.07–0.10 low. The estimate of β shrinks to about 1.0 against 1.5. The human-only fits don't move.
3. **A shared misreading that rises with balance (W3) fakes a balance effect in the naive fit.** With no true effect, the naive fit "detects" one in about half the draws, and its intervals cover zero about half the time. The human-only fits stay near zero.
4. **The simulated models agree with each other less than the real ones did.** On whether an opposition exists, they give the same answer on 72–77% of pairs. In the pilot the real models agreed on 40 of 40. Once the models have coded the 200, their agreement with each other there is a figure about codes only. The worlds should then be retuned to it, as stage 1 was tuned to the coders' counts.

## The shared-reading fits (same draws)

| World | β | Fit | Mean estimate | Posterior SD | 95% coverage | Detected, right direction |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | 1.5 | dep / depk / depkX | 1.39 / 1.38 / 1.36 | 0.47 / 0.47 / 0.50 | 0.90 / 0.90 / 1.00 | 0.90 / 0.90 / 0.85 |
| W2 | 1.5 | dep / depk / depkX | 1.35 / 1.33 / 1.23 | 0.50 / 0.51 / 0.56 | 1.00 / 1.00 / 1.00 | 0.95 / 0.95 / 0.75 |
| W3 | 0 | dep | 0.46 | 0.48 | 0.80 | 0.20 |
| W3 | 0 | depk / depkX | 0.31 / 0.40 | 0.47 / 0.55 | 0.95 / 0.95 | 0.05 / 0.05 |

5. **When the models' errors are independent (W1), the shared-reading model costs little.** Its posterior SD is about 0.47, against the naive fit's 0.44 and the human-only fits' 0.57–0.65.
6. **When they share a misreading (W2), it repairs the naive fit.** The coders' fitted accuracy is back within about 0.05 of the human-only fits. The estimate of β is 1.33–1.35, not 0.97, and it's still detected in 95% of draws, against 85% for `h3`.
7. **When the shared reading rises with balance (W3), only the version with `kap` free stays honest.** With `kap` fixed at 0, `dep` "detects" a non-existent effect in 20% of draws. With it free, `depk` does so in 5%, close to the human-only fits.
8. **The 200 can't say whether the models' reading moves with balance.** In W3, `kap` averages about 0.7, but its interval excludes zero in only 10–15% of draws. With `kap` free, the models tell the fit which pairs are opposites, but almost nothing about the balance slope. So an extension coded only by models would add little about β unless something else pins `kap`. A test that rewrites units to break their parallelism, with the meaning kept, would measure it directly.

**A caution on result 6.** The reading logits' prior, normal(−2, 1), puts each diagonal cell of `P(m | state)` near 0.79. The fitted diagonal in W2 and W3 is about 0.75–0.80, close to the prior, so the repair may lean on the prior more than on the data. A run with the prior centre moved (`mu_t`) comes before the real fit, and until then "repairs" is provisional.

Convergence: with 2 chains of 1,000 iterations and no refit, 0–20% of the shared-reading fits are flagged (R-hat above 1.01 or a divergence), as are 5–40% of the others. Twenty draws per cell is a first look. The Monte Carlo SE of a mean estimate is about 0.1, and of a detection rate up to 0.11.

## Sizing the form-sensitivity test (first look, 2026-11-27)

`sim_formtest.R` with `formtest.stan`, summarised by `summarise_formtest.R` into `results/formtest_summary.tsv`. Built by a fork of the main Claude Code session; draft, not a logged arm.

**Design.**
- **The joint model** extends `panel.stan`:
  - pairs coded only by models are allowed;
  - a rewrite shares its original's state and gets its own machine reading, with P(m | s) at the rewrite's balance;
  - `kap` is free, with prior normal(0, 1), and acts on the context → "opposites" cell only;
  - report likelihoods come from per-rater lookup tables.
- **The simulation** keeps `sim_panel.R`'s truth, coders, adjudicator and models.
  - Extension pairs are resampled from the 200's rows.
  - Rewrites lower balance by U(0.5, 1.5) SD. They keep the original's truth, its shared misreading and its per-model pair effects.
  - In the W3-like world the form effect is `kappa * balance` on every model's "opposites" logit.
- **The grid.** `kappa` 0 or 0.8; β 0 or 0.75; form-test pairs 0, 50, 100 or 200; extension pairs 0, 500 or 2,000 (36 of the 48 cells).
  - Four draws per cell, with 2 chains of 1,000 iterations.
  - The run took 61 minutes on 8 cores.
  - Monte Carlo SE of a cell's bias is about 0.15–0.25, so the table shows a direction, not precise rates.

**Result: the model can't be sized yet, because its form term is too narrow.**
1. **With a form effect and no true effect (`kappa` 0.8, β 0), pairs coded only by models fake a balance effect.**
   - The bias is 0.08 with the 200 alone.
   - It's 0.32–0.54 once 200 or more pairs are coded only by models. The form-test originals count among those.
   - With 100–200 rewrites and 2,000 extension pairs, the posterior SD is 0.20–0.22. The interval excludes zero in 2 of 4 draws, a false positive in the predicted direction: precise and wrong.
2. **The form test pins `kap` only weakly.** Its posterior SD is 0.52–0.60 with the 200 alone, and 0.38–0.49 with 200 rewrites. Extension pairs narrow it more (0.26–0.37 at 2,000), through the shape of the model, not the rewrites.
3. **Why.** The simulated form effect raises the models' "opposites" reading for pairs in every state, true antonyms included. The fit's `kap` covers only context pairs read as opposites. The rest goes into β. Rewrites can't correct it: the fit treats a rewrite's reading as independent of its original's given the state, so it can't use the pairing, and its form term has the wrong shape anyway.
4. **Convergence.** 7 of 144 fits have R-hat 7–8, all with 200 rewrites: a chain in another mode. None had divergences.

**Before sizing:**
- Give the fit a form term on the "opposites" reading for every state. Rewrites keep the state fixed, so they identify those terms within pairs.
- Let an original and its rewrite share a pair-level reading effect.
- Then simulate with a form mechanism the fit doesn't share. Candidates: an effect only on borderline pairs, a nonlinear effect in balance, or one that differs by model.

## Sizing the form-sensitivity test, second version (2026-11-27)

`sim_formtest2.R` with `formtest2.stan`. Draft, not a logged arm. The first version's files stay as they were, because the first-look record above cites them.

**What changed in the fit.**
- **Form terms in every state.** The reading has two steps, with logits for any opposition and for "opposites" given an opposition. `kapo` shifts the first per SD of balance, and `kap` shifts the second. Both apply in every state, not only to context pairs. At zero balance the reading matrix is `panel.stan`'s. Astra's review found that the first parameterisation of this version, a multinomial logit, didn't give `kapo` this meaning, and suggested this one.
- **Version terms.** `vc` and `vo` cover the effect of rewriting itself on the same two readings. The control rewrites, which leave balance unchanged, are what separate them from `kap`.
- **Coupled readings.** A rewrite's reading is coupled to its original's through two 2×2 Plackett tables, one on the opposition reading and one on "opposites" given an opposition, with odds ratios `exp(lor_o)` and `exp(lor_c)`. Both versions keep their marginal P(m | s, x).
- **Inits.** These are set at the prior centres, with jitter. If the real fit uses this model, that's part of its procedure.
- **Checks, run before any fit:**
  - With the dependence off, the coupled term equals the two versions' terms multiplied, to 1e-14.
  - Each version's marginal reading is unchanged by the coupling.
  - With every new term off and no rewrites, the log density equals `panel.stan`'s exactly, at 20 random points.

**What changed in the simulation.**
- **Size.** At most 150 rewrites, since the pool has 158 antithesis pairs. About 1,000 extension pairs, matching tiers 1–2's 984.
- **Controls.** A third of the rewrites are controls. Every rewrite also carries an effect of rewriting itself, unrelated to balance: −0.3 on the "opposites" logit and −0.2 on the opposition logit.
- **Worlds:**
  - W0: no form effect.
  - W1: the effect the fit assumes, linear and the same for every model (0.8 on "opposites", 0.4 on opposition).
  - W2: the effect differs by model (0.3, 0.8, 1.3 on "opposites").
  - W3: the effect acts only above average balance. A hinge is scaled so that its linear projection on the real 200 scores has W1's slopes. An earlier scaling assumed normal scores and gave slopes of 0.64 and 0.32; Astra's review caught it.
- **Order.** W2 and W3 run only after W0 and W1, one change at a time.

**What the fake data are for.**
- **The model-only codes go into the model as data.**
  - The form terms are part of the model, and the rewrites inform them.
  - If the form terms are poorly pinned, β's interval should widen, not shift.
  - The paper reports β with and without the model-only codes, beside the form terms' posteriors.
- **The fake data measure two things across the worlds, including the ones the fit doesn't assume (W2, W3):**
  1. **Calibration.**
     - Is each fit's error, (estimate − truth) / posterior SD, centred near 0 with spread near 1?
     - Do 50% and 95% intervals cover at their nominal rates?
     - These are reported with their Monte Carlo error, so the number of draws is set by how precisely they need to be known. At 100 draws, the SE of a 95% coverage rate is about 2 points.
  2. **Precision.** How much narrower β's posterior gets for each design (rewrites, runs per version, extension size), set against what each costs.
- **When a fit is miscalibrated in a plausible world, the model is wrong.** The answer is to expand the model or change the design, the way the first version's bias led to this one. Each design choice and its fake-data record is reported.
- **Convergence.** Fits with R-hat above 1.01 or with divergences are reported, and the summaries are given with and without them.

**Benchmark, rewrites only (no Stan).** `sim_formtest2.R bench` and `bench2`, with results in `results/formtest2_bench.tsv` and `results/formtest2_bench_runs.tsv`. Within each pair and model, the two versions' answers are regressed on the change in balance, with a term for rewriting. Each row has 200–300 draws. This is a ceiling on what the rewrites can say about the models' reaction to form. In W1 the latent effect is 0.8 on "opposites" and 0.4 on opposition.

**How consistent the runs are.** The simulation first let runs vary far more than the real models do.
- **The real runs.** On the 200, Muse's three runs gave the same question 1 answer on 168 pairs (84%), and the same question 4 answer on 103 of the 114 pairs it called yes on every run (90%). Claude's figures are 178 (89%) and 124 of 130 (95%). These compare codes with codes, which `PROTOCOL.md` section 7 allows before the join.
- **The simulated runs.** `sim_panel.R`'s runs agree 65% and 70% of the time. Even a pair-level SD of 5 gets them only to 80%.
- **The fix.** A sharpness factor multiplies each run's logit. At 3 it matches Muse (87% and 90%), and Claude's lies between sharpness 4 (91% and 92%) and 6 (94% and 95%), so 5 stands in for it.

Detection rates, in W1, with 150 rewrites (100 lowering balance) and originals at P(opposition) 0.85, are shown for "opposites" / opposition. The first table holds the effect fixed on the latent scale, so it grows on the run scale as runs get more consistent: at sharpness 5 the per-run effects are 4.0 and 2.0. The second holds it fixed on the run scale, at 0.8 and 0.4. Astra's review pointed out that the first table alone overstates power. Agreement on originals can't tell which scale is right, so both are reported. The latent scale is the one on which a form effect moves modal codes, so it governs how much an undetected effect would bias β. Sources: `results/formtest2_bench_runs.tsv` and `formtest2_bench_runs_v2.tsv`, which counts failed fits as not detected.

| Effect fixed on the latent scale | Sharpness 1 | 3 (Muse-like) | 5 (Claude-like) |
| --- | --- | --- | --- |
| Modal code of 3 runs | 32 / 30 | 16 / 40 | 6 / 17 |
| Every run kept, 3 runs | 70 / 48 | 94 / 86 | 72 / 92 |
| Every run kept, 10 runs | 100 / 90 | 100 / 100 | 100 / 100 |

| Effect fixed on the run scale (0.8, 0.4) | Sharpness 3 (Muse-like) | 5 (Claude-like) |
| --- | --- | --- |
| Modal code of 3 runs | 5 / 7 | 3 / 4 |
| Every run kept, 3 runs | 32 / 22 | 28 / 7 |
| Every run kept, 10 runs | 80 / 52 | 64 / 34 |
| Every run kept, 10 runs, 300 rewrites | 98 / 76 | 86 / 62 |

The modal cells use the 3-run rows' draws. The sharpness-1 column comes from the first run. The other cells come from the second run (`v2`, a fresh seed), which reproduces the first run's latent-scale cells within Monte Carlo noise.

- **Modal codes leave little to compare.** At 150 rewrites, only about 20 (pair, model) units flip between "opposites" and "context" across versions. In `bench` (sharpness 1, P(opposition) 0.5), the SE on "opposites" is 1.09 against a true effect of 0.8, and the effect is detected in 12% of draws.
- **Keeping every run gains information on either scale.** Ten runs per version detect the effect far more often than modal codes in every cell, which is why Brett chose to record every run, 10 per version.
- **How many rewrites are needed depends on the scale.**
  - If the form effect is fixed on the latent scale, 150 rewrites with 10 runs detect it almost every time.
  - If it's 0.8 per run at the real models' consistency, 150 rewrites detect it in 64–80% of draws on "opposites", and 300 in 86–98%.

  A run-scale effect that small is a third to a fifth as large on the latent scale (sharpness 3 to 5). It is also the kind of effect that moves modal codes least.
- **False detections.** In W0 they run 0–8% across designs, close to the nominal 5%.
- **What these numbers are, and aren't.** Astra's review says to call them operating characteristics of the named analyses, not a ceiling. The run-level analysis is a conditional logistic regression within (pair, model). The modal analysis is a penalised regression on flips. Neither is the joint likelihood.
- **Caveats:**
  - Runs are simulated as independent given the pair. Real runs may be correlated beyond that, through batches or a shared reasoning path, which would cut the gain.
  - These are within-pair effects. The extension needs the slope between pairs. Equating the two is a transport assumption, and the test can't check it (Astra's review, finding 2). A cue that the rewrite keeps, such as a word models take as a sign of antonymy, would leave the within-pair change at zero and still bias the extension.
  - The test pool is antithesis pairs, while tiers 1–2 add contrast and concession pairs.
  - The Stan screening run on the modal-code design, `run matched`, began before these changes. It uses the multinomial parameterisation and sharpness 1, and it answers a question the every-run design has replaced.

## Coders plus Jev, with rewrites from both relation groups (2026-11-27)

`formtest_jev.stan`, `sim_formtest_jev.R`, `summarise_formtest_jev.R`. Draft, not a logged arm. The extension is coded by Jev alone (`DECISIONS.md`), so its sizing rests on this model. Muse and Claude come in later, through run counts (Astra's review, section 3).

**Jev's real outputs on the 200, pooled.** These are codes summarised on their own, with no labels, balance or strata, as `PROTOCOL.md` section 7 allows.
- **Question 1.** P(yes) is spread widely. 18–23 pairs per wording sit at exactly 1.0, and 8–9 at 0. The logit of the mean over the three wordings, clipped at 0.005 and 0.995, has SD 3.0. The SD across wordings within a pair is 0.51 on the logit scale.
- **Question 4.** P(opposites) is compressed, with no value below 0.01 or above 0.99. Most fall between 0.1 and 0.5, and the logit has SD 0.74. The "only this sentence" direction raises the logit by 0.72. The four variants (two directions × two orders) are averaged, so direction is a constant for every pair.

**The model.**
- **Truth and coders** are as in `pooled.stan`. β is set by relation group in one of three ways (`beta_mode`):
  - complete pooling, one shared β;
  - partial pooling, `beta_g = beta + sbeta * z`, with `sbeta` half-normal(0, `sbeta_sd`);
  - no pooling.

  Brett chose partial pooling. With two groups, the data carry one difference between groups, so `sbeta_sd`, not the data, sets how hard the groups are pulled together. The `pooling` stage therefore fits complete, none and partial pooling at `sbeta_sd` 0.25, 0.5 and 1. It runs both where β is the same in the two groups (J1) and where it differs (J5). Every fit reports each group's β and `beta_mean`, the mean of the two.
- **Jev's observation**, per question, is the mean clipped logit. Given the state, its mean is a level by state plus a between-pair form slope `b` by relation group (antithesis; contrast, concession and the rest).
- **A rewrite** adds a within-pair slope `w`, applied to the change in balance, and a rewriting effect `v`. Original and rewrite are bivariate normal, with correlation `rho`, the pair effect's share. Their mean and difference are independent under this likelihood. The difference informs `w` and `v` directly. The mean informs the latent state after accounting for the rewrite shift.
- **Slope modes:**
  - 0: `b = w`, the transport assumption;
  - 1: `b` free, which is the check that the extension then adds little;
  - 2: `b = w + delta`, with `delta` fixed, giving β across fixed departures.
- **Parameterisation.** The variance is a total SD and a share. With the two SDs as separate parameters, fits without rewrites left a ridge, and took 46–638 s against 9–104 s now.

**The simulation** generates Jev in a way the fit doesn't assume:
- each wording's probability comes from a latent logit plus wording noise;
- it's rounded to two decimals, then clipped, then averaged.

Its margins match Jev's real ones: question 4 logit SD 0.77 against 0.74, and question 1 SD 2.85 against 2.96. The extension is 158 antithesis pairs and 826 contrast or concession pairs, resampled within group from the 200's rows. The test rewrites 150 of each. Every design is fitted to the same simulated population in each draw:
- D1, the 200;
- D2, with the extension;
- D3, with the antithesis rewrites too;
- D4, with all 300 rewrites.

**Worlds, run in this order:**
1. **P0: positive control.** Generate data from the fitted likelihood at fixed parameter values. Coverage and error in posterior-SD units describe performance at those settings. The first screen uses 20 draws per cell, so one draw moves coverage by five percentage points. Each scheduled fit counts, with failures and sampler diagnostics reported beside the estimates.
2. **J0 and J1:** no form effect, then a form effect. J1's slopes are 0.4 on question 1 and 0.3 on question 4, the same in both groups, within and between pairs.
3. **Mismatches, one at a time:**
   - J2: form slope by group;
   - J3: Jev's accuracy by group;
   - J4: within-pair slope below the between-pair slope;
   - J5: β by group;
   - J6: form acting on question 4 only where there is an opposition. The fit assumes one slope in every state, so it can learn the slope from the many pairs with none;
   - J1weak and J1strong: Jev separating antonyms poorly or well.
4. **Transport:** J1 and J4 with `b` free, and with `b = w ± 0.2`.
5. **Pooling sensitivity:** J1 and J5 with the pooling-prior range above.

**Timing.** In one J1 draw at β = 0, every fit converged with no divergences. β was −0.28 (SD 0.45) with the 200 alone, and 0.03–0.04 (SD 0.29–0.30) with the extension. Even without rewrites, the fit recovered Jev's question 4 slope (0.28 against 0.3). It does that between pairs, because the slope is assumed common to every state, which is why J6 is in the list.

**Direct check on rewrite differences.** In 500 P0 populations at β = 0 (seed 20261127), regress each question's Jev rewrite-minus-original report on the change in balance. Use a common rewrite intercept and a balance-change slope for each group. With antithesis alone, the mean slope SE is 0.065. With both groups it is 0.054 in each group. Across questions and designs, 50% interval coverage was 48–52%, and 95% coverage was 94–96%. This checks the information about the within-pair slopes under the P0 assumptions. The joint fit measures the gain in precision for β.

**Joint positive control.** All 200 scheduled fits returned across 10 cells and 20 draws per cell. The table compares the partially pooled fits and reports the equal-weight mean of the group βs.

| Generating β | Quantity | D1, the 200 | D2, extension | D3, antithesis rewrites | D4, both rewrite groups |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 | Mean posterior SD | 0.43 | 0.30 | 0.30 | 0.29 |
| 0 | Bias | −0.01 | 0.05 | 0.02 | 0.02 |
| 0 | 50% coverage | 0.65 | 0.55 | 0.55 | 0.55 |
| 0 | 95% coverage | 0.95 | 0.95 | 0.95 | 0.95 |
| 0.75 | Mean posterior SD | 0.45 | 0.31 | 0.30 | 0.29 |
| 0.75 | Bias | 0.06 | 0.06 | 0.05 | 0.06 |
| 0.75 | 50% coverage | 0.70 | 0.65 | 0.65 | 0.65 |
| 0.75 | 95% coverage | 1.00 | 1.00 | 1.00 | 1.00 |

With 20 draws, one interval changes coverage by five points. The intervals look conservative for β = 0.75, where the standardized errors have SD about 0.7. The extension accounts for most of the precision gain under the matched likelihood and equal-slope assumption. Stress tests are needed to see how much of the gain survives departures from those assumptions. The summary TSV gives both group effects, Monte Carlo errors and the exact matched-draw precision comparisons.

No fit had a divergence. Twenty-six fits had maximum R-hat above 1.01, including two above 1.05. The summaries restricted to the remaining fits give a similar account of bias. Those two draws were refitted with four longer chains. The runner returned a trailing interpretation error after writing the TSV, following edits to the R source during the run. The saved grid was verified to contain one finite fit for each of the 200 scheduled combinations. Subsequent runs parse the entire runner before sampling.

**Main Jev screen.** Both initial misspecification worlds generated rounded, clipped Jev reports and used the equal-slope fit. All 320 scheduled fits returned, with 20 draws per cell and zero divergences. Adding the extension lowered the posterior SD of the mean β from 0.44–0.47 to 0.30–0.33. Adding both rewrite groups gave an SD of 0.28–0.33. In J1 at β = 0.75, extension fits had mean upward errors of 0.09–0.11 (Monte Carlo SE 0.06–0.07) and 95% interval coverage of 18/20.

The two positive-control refits with longer chains reduced maximum R-hat to 1.005 and 1.002. The first refit still had one divergence.

**Mismatch screen.** All 420 fits returned across seven scenarios. Eighty-five fits were flagged for maximum R-hat above 1.01 or a divergence. Five divergences occurred in total. Two scenarios had especially different estimates across designs:

- **J4, weaker form sensitivity within pairs than across originals.** With the true β at zero, adding both rewrite groups to the extension shifted the mean estimate by +0.23 relative to the extension alone (paired Monte Carlo SE 0.024). The equal-slope fit carries the smaller within-pair slope into comparisons across originals.
- **J6, form sensitivity only on Q4 for pairs with an opposition.** With the true β at zero, the mean estimate was 0.32 with the 200, 0.91 with the extension, and 0.83 with both rewrite groups. The last design's nominal 95% intervals covered zero in 3 of 20 draws, and its mean estimate was 0.85 among the 18 fits with maximum R-hat at most 1.01 and no divergences. The fitted model uses one Q4 form slope across latent states. J6 shows the cost of that assumption under this generator.

**Transport screen.** Compare the equal-slope results above with fits where the original-passage slope is free or set 0.2 below or above the rewrite slope. J1 generates the same slope within and between pairs. J4 generates a larger between-pair slope. Both worlds use β = 0 and the same simulated populations as their earlier fits. This screen varies the relationship between the two slopes while retaining the fitted model's common Q4 form slope across latent states.

All 180 fits returned across nine cells, with 20 matched draws per cell and zero divergences. Twenty-three fits had maximum R-hat above 1.01. Three exceeded 1.05, all on the same J1 draw. Their maximum R-hat across the target parameters was below 1.01.

With both rewrite groups in J4, estimating separate slopes reduced the mean β error from +0.23 to 0.00 (paired difference −0.23, Monte Carlo SE 0.021). Mean posterior SD was 0.31 under either fit, against 0.45 for the 200-pair fit. The 95% intervals covered the true value in 20/20 draws with separate slopes and 17/20 with equal slopes. Fixing the between-pair slope 0.2 above the within-pair slope gave mean error +0.01. Fixing it 0.2 below gave mean error +0.45. In J1, separate slopes gave mean error +0.07 and mean posterior SD 0.29, against +0.05 and 0.28 with equal slopes. These comparisons concern the difference between within- and between-pair slopes. J6's state-dependent form sensitivity remains an open measurement issue.

## Muse and Claude run counts (2026-11-27)

`formtest_jev.stan` accepts optional counts for the two run-based raters. It uses a binomial for Q1 yes among valid runs, and one for Q4 conventional opposition among decisive answers after a Q1 yes. Separate binomials describe explicit unsure answers within their eligible denominators. An empty Q4 field supplies no Q4 likelihood. Within each rater, paired versions share the original's latent class and random effects. Across raters, the fraction of pair-level logit variance that is shared is estimated separately for Q1 and Q4.

`sim_formtest_run_counts.R` generates three runs on each of the 200 and ten per version on form-test pairs. It uses pooled code-only frequencies to set answer rates and repeatability, with a fixed latent-class separation supplied by the scenario. For Q4 it uses the first two moments of the number of conventional answers among items with three decisive answers. It also uses the proportion of cross-rater run pairs where both say conventional opposition (84 of 990 across the 110 items where both raters gave three decisive Q4 answers). These targets constrain the simulated readings. The latent-class separations remain assumptions.

| Code-only quantity | Saved replies | Simulated mean |
| --- | ---: | ---: |
| Muse Q1 yes, out of 600 | 386 | 386 |
| Claude Q1 yes, out of 600 | 421 | 423 |
| Muse Q1 yes on all three runs, out of 200 | 114 | 113 |
| Claude Q1 yes on all three runs, out of 200 | 130 | 131 |
| Q1 yes/non-yes agreement, a Muse run paired with a Claude run | 87.4% | 87.3% |

The simulated means use 300 independent synthetic populations at β = 0. The `check` mode exercises the Stan data path with no run-based raters, with only the 200, and with both groups' rewrites in a smaller synthetic extension. The `run_counts_control` stage uses the full design and reports calibration for both β and the between- and within-pair run slopes.
