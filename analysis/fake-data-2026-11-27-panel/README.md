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
