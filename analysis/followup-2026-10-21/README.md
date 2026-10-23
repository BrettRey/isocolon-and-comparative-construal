# Statistical follow up after the 22 October meeting

Recorded 21 October 2026. The current manuscript and meeting materials are frozen. The numerical audit confirms a rank-handling defect in some subset and genre fits, while preserving the main estimate of 4.2 points and its document-clustered interval. There are also two straightforward description and figure corrections to make later. These findings warrant technical follow-up without expanding tomorrow’s calibration agenda.

## Decision and scope

Brett prefers to leave the paper unchanged before the 22 October meeting and keep the existing agenda. The meeting can address definitions, examples, unit boundaries, and collaboration without taking on statistical implementation or model selection. If a discussion depends on a particular numerical result, describing the estimates as provisional pending technical checks is sufficient; no additional agenda item has been scheduled.

Brett authorized recording the discussion and running relevant checks. This audit adds a reproducible diagnostic script and aggregate results. It does not repair production code, replace existing analysis outputs, edit the manuscript, rebuild its PDF, revise meeting materials, contact collaborators, commit, or push. The existing hold on pushing Cathal-derived prose before settling credit remains in force.

The source discussion is [Gelman Analysis Definitions](https://chatgpt.com/share/6ad8dfb5-2cc0-83e9-b100-9f4bd1bdc734). A local copy of its conversation text is saved privately in `correspondence/followup-2026-10-21/shared-discussion.json`. Some underlying tool outputs were redacted in the shared page. Claims below marked confirmed come from checks against this checkout, rather than agreement with that conversation.

## Confirmed numerical findings

The audit covered 357 existing estimates across 37 control-matrix specifications in the observed-data, robustness, and genre tables. Seven matrices were rank deficient. A rank-aware SVD calculation was independently checked against 44 direct least-squares fits; their largest coefficient discrepancy was below 6 × 10⁻¹⁵ on the raw scale. Synthetic cluster standard errors also matched a separate statsmodels sandwich calculation using the actual rank for the finite-sample correction.

| Check | Finding | Consequence |
|---|---|---|
| Main broad-family result | 4.1586 points; document-clustered interval 3.5656–4.7516, unchanged by the rank-aware calculation | The reported 4.2 [3.6, 4.8] survives this numerical check |
| Existing robustness table | All 172 estimates unchanged to numerical precision; all its control matrices have full rank | The main, GUM-only, continuous-span, and joint/adversative matched results are unaffected by this particular defect |
| Other observed-data subsets | 32 estimates change: 24 within-sentence and 8 colon-or-semicolon fits | Repair these fits before reusing their numbers |
| Within-genre fits | 12 estimates change across conversation, poetry, Reddit, threat, and vlog | Recompute affected inputs and downstream shrinkage summaries after the repair |
| Largest difference | Poetry broad-family estimate changes from 1.49 to 1.76 points | The largest checked shift is 0.27 points; none of the 357 point estimates changes sign |

Twelve estimates change when rounded to one decimal place. Unchanged signs do not establish that uncertainty estimates or substantive interpretations are adequate. The main-result conclusion above is limited to this rank-handling defect.

### Why the implementation fails

`fit_robustness_checks.py`, `fit_observed_isocolon.py`, and `genre_sensitivity.py` project onto every column returned by reduced QR. With redundant controls, that basis contains extra directions beyond the controls’ actual column space. The code also counts nominal columns when calculating residual degrees of freedom and, where implemented, the cluster correction. The same QR pattern occurs in other scripts; `fit_influence_checks.py` imports the robustness fitter.

In a separate 240-row, 12-document synthetic test, a full-rank model gave the same estimate under 30 row permutations. With constant or redundant controls, the existing routine ranged from 4.750 to 5.051 points; the rank-aware reference stayed at 4.911 points. The rows and specified regression were identical across permutations. This reproduces the mechanism reported in the shared chat using a new seeded example.

The [NumPy QR documentation](https://numpy.org/doc/stable/reference/generated/numpy.linalg.qr.html) defines reduced QR by matrix dimensions, not numerical rank. The reference calculation uses the singular-value rank convention documented for [least squares](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html).

## Confirmed measurement and presentation issues

**Syntax and length overlap mathematically.** For nonempty token sequences, the normalized edit similarity cannot exceed shorter length divided by longer length. This bound applies to each syntactic component and their average. All 3,844 exhaustive binary-sequence checks passed, and none of the 17,912 observed pairs violated the bound beyond stored-score rounding. No observed pair had an empty word span.

Token-length balance also equals `2 × mean length / maximum length − 1`. Thus the two length controls constrain a measured component of the outcome. The current logged linear adjustment does not exactly condition on this nonlinear identity, but it changes the question being answered. The broad length-score estimate is 0.76 points with both controls and 6.71 with mean length alone. The conclusion that syntax contributes most to the adjusted composite is specific to the chosen adjustment and weights; it does not establish syntax’s relative rhetorical importance.

**The lexical-score description disagrees with the code.** `main.tex` says both lexical components use content lemmas. `score_gum_isocolon.py` uses all non-punctuation lemmas for edit similarity and content lemmas for Jaccard overlap. A controlled example with one shared function word and no shared content lemma received a lexical score of 0.1667. After the meeting, decide whether to correct the description or intentionally change the measure and rerun it. Neither choice has been made here.

**The validation figure has a stale label.** The current score file contains 79 `syn-prl` flagged pairs. The figure’s calculations and annotations use 79, but the displayed recall axis still says “all 73 syn-prl rows.” The hard-coded string is in `scripts/make_paper_figures.py:260` and is present in the current figure PDF. The axis text needs correction; this finding does not indicate that the plotted denominator is 73.

**Genre uncertainty needs separate attention.** The within-genre script uses ordinary residual standard errors. The empirical-Bayes script treats fitted hyperparameters as fixed in its shrunken intervals. This confirms the implementation described in the shared discussion; it does not establish the size of any resulting coverage error. The audit has not replaced this uncertainty model or regenerated the downstream summaries.

**Validation currently concerns annotation presence.** The scorer flags a pair when a `syn-prl` marker occurs anywhere in either span; it does not verify that the marker belongs to the scored relation. The AUC uncertainty function uses positive and negative counts without document grouping. Pair-level alignment, positive-document concentration, and independent judgments remain follow-up tasks.

The existing `fake_data_simulation.py` also needs review before reuse. It clips generated outcomes to [0, 1], compares fitted coefficients with a pre-clipping input coefficient, and calculates ordinary standard errors. Its document intercepts are absorbed by document fixed effects. These are source-code observations, not results from a new coverage simulation.

## Questions deferred until after the meeting

1. Repair rank handling consistently, use actual rank in degrees of freedom and cluster corrections, and add regression checks for redundant controls and row-order invariance. Recompute affected outputs in a separate run before changing the paper.
2. Reconcile the lexical description and validation-axis label. Retain the current index unless a defined analytical purpose motivates changing it; arbitrary weights alone do not show that a constructed index is unusable.
3. Separate measured properties, rhetorical classifications, and the semantic relation being investigated. Decide whether the target is overall formal balance or syntactic matching conditional on length imbalance. Keep changed comparison groups distinct from explanations of the original difference. Check discourse symmetry and actual grammatical coordination as competing or complementary accounts.
4. Define the population and use of the score: describing these corpus pairs, retrieving examples, or testing a rhetorical interpretation. Document support, genre weighting, and held-out evaluation answer different questions. The 66 convex weightings are largely an algebraic sensitivity check when rows and the OLS design are fixed; measurement definitions and adjustment choices deserve greater attention.
5. Design fresh independent annotation after the rubric is settled. Record semantic correspondence, formal correspondence, opposition, and unit suitability separately. Preserve disagreements and seek more shared positive cases. Any later LLM study should use human-coded held-out examples and evaluate agreement and errors against a specified task.
6. Define the aims, generators, estimands, methods, and performance measures before a larger simulation. First test implementation and interval recovery, then assess whether plausible grammatical processes and an additional correspondence process generate distinguishable predictions. A positive descriptive association under a grammar-based generator is not automatically a statistical false positive.

Reading leads from the shared conversation include Gelman and colleagues on workflow; Kilgarriff and Dunning on corpus comparisons and sparse evidence; Hand and Gries on measurement; Evert and Krenn on validation; Biber on register; Shmueli on explanation and prediction; Artstein and Poesio on annotation; Elkan and Noto on positive and unlabelled data; and Morris, White, and Crowther on simulation design. These are a deferred reading list. Their original publications and the chat’s attributions have not been re-audited here, and no bibliography entries have been added.

## Reproduction and evidence

The check uses the numeric columns of the existing public GUM/GENTLE score table. It does not load corpus text or restricted LDC material. Baseline HEAD is `6e7e55e136425ffc344bc96fc6cce895164d8424`; the pre-existing uncommitted manuscript and status changes are preserved.

```bash
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
uv run --with numpy==2.5.4 --with pandas==3.0.6 --with scipy==1.18.1 \
  --with statsmodels==0.15.0 --with matplotlib==3.11.0 \
  python analysis/followup-2026-10-21/check_numerics.py
```

- [Diagnostic script](check_numerics.py) and [run log](run.log).
- [Summary, versions, and source hashes](results.json).
- [Actual matrix ranks](actual-design-ranks.tsv) and [all estimate comparisons](estimate-comparisons.tsv).
- [Independent least-squares comparisons](independent-lstsq-checks.tsv).
- [Synthetic row-order checks](synthetic-row-order.tsv) and [controlled scorer examples](synthetic-score-checks.tsv).
- [Protected-file hashes before the audit](protected-files-before.json).

The first harness invocation lacked a synthetic `genre` field needed for output metadata and stopped before the substantive tests. That fixture was corrected; the completed run passed all diagnostic consistency assertions. No production-code failure is inferred from that initial harness error. No new model, annotation study, coverage study, or substantive generator has been fitted.
