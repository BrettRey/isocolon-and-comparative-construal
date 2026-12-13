# Expert form experiment: does balance move "opposites on their own"?
<!-- SUMMARY: design for two expert raters judging named term pairs alone, in the passage as written, and in the passage rewritten to change balance (or a control rewrite); mostly crossed with a matched subset; analysed with a many-facet IRT model that links experts, coders and models; added after the join; fake data first · status: design; item pool both (Brett); expert time and anchor items open · updated: 2026-11-28 -->

Decided on 2026-11-28 (Brett: "design 1, combined with your option 4's mix of crossed and matched passages"; the raters are "experts, not participants"). Added after the join, so it's reported as added after the results were seen, whatever it shows. It replaces the rater part of `TERMS-ONLY-CHECK.md`. That file's motivation and limits still stand.

> **Correction (2026-11-28).** Part 1 (terms alone on every opposition passage) keeps form out of the experts' judgment, not out of the extraction: whoever picks the short pair reads the passage, so balance can shape which words reach the experts. It is the terms-alone test, not a form-free one (`DECISIONS.md`, 2026-11-28).

## The question

When a reader judges whether two terms are opposites on their own, does the form of the passage move the answer? In particular, does lowering the balance between the two units make "opposites on their own" less likely, with the terms and meaning held fixed? If it does, by enough, any link the coders' answers show between balance and question 4 could come from reading rather than writing (stage-2 world S4). If it doesn't, that explanation loses most of its force.

## Conditions

Each item is a passage pair with a named term pair: the short wording from `TERMS-ONLY-CHECK.md`, or a coder's own terms where those are short.

| Code | What the expert sees |
| --- | --- |
| A | the two terms alone, no passage |
| O | the passage as written, with the two terms marked |
| W | the passage with one unit rewritten to lower balance, terms and meaning kept |
| C | the passage with a control rewrite: about as much text changed, balance unchanged |

The question and its answers are the frozen wording, with the instructions in `TERMS-ONLY-RATERS.md`. In O, W and C it reads "Are they opposites on their own?", as on the coders' page. In A it reads "Are they opposites in general, apart from any particular sentence?", as in the models' step 2.

**Rewrites** follow the form test's rules (`../llm-coding-2026-11-27/FORM-TEST.md`, design item 2):
- the meaning, the opposed words and the construction marker are kept;
- a W rewrite must lower the balance score, and a C rewrite must leave it unchanged, both versions scored with the same automatic parser;
- a model outside the panel drafts them;
- code confirms that the opposed words and the construction marker survive unchanged, and that balance drops (W) or doesn't change (C);
- a rewrite that fails any check is dropped, not repaired.

**Who checks meaning** (Brett, 2026-11-28: "yes, write that in").
- **Brett checks every rewrite, blind.** Each original and its rewrite appear as "Version 1" and "Version 2" in random order. W and C rewrites are mixed together, with no balance scores and no mark of which version is the original or what kind of rewrite it is. He answers two questions only: is the meaning the same, and are the opposed terms the same? Knowing the hypothesis and the results then can't steer which rewrites survive.
- **A co-author rhetorician as backstop.** For contrast and concession pairs, the relation itself must survive: a concession still reads as a concession. A co-author rhetorician checks only the rewrites Brett flags as doubtful on that point.

## Allocation: mostly crossed, partly matched

- **The crossed core.** For each item in the core, the two experts see different conditions: one O and the other W, or one O and the other C. No one sees an item twice, so there's no carryover.
- **The matched subset.** For a smaller set of items, the same expert sees two conditions, in separate sittings at least a few days apart. One order is A first, then O. The other is O and W in either order, balanced across experts. Comparing the matched answers with the crossed ones estimates carryover (the effect of having seen the item before) rather than assuming it.
- **Terms alone (A) always comes first** for any expert who sees an item both alone and in context.
- **Order and spacing.** Within a sitting, the order is random for each expert, and items that share a word are spaced apart.
- **Fillers, warm-ups and repeats** are as in `TERMS-ONLY-RATERS.md`.

How many items fall in each part, and the split between O, W and C, are set by fake data (below), within the time each expert can give.

## Model: many-facet item response

Each answer comes from one rater on one item in one condition. In the binary version, with "unsure" analysed separately:

logit P(rater r answers "opposites" on item i in condition c) = θ_i − δ_r + κ·context_c + γ_r·Δbal_ic + λ·control_c + ω·seen_ric

- **θ_i**, the item's antonymy: its latent "opposites in general" strength. Items are random effects, with the construction marker and relation group as item-level predictors.
- **δ_r**, the rater's severity: how readily they say "opposites".
- **κ**, the effect of seeing the passage at all (A against O).
- **γ_r**, form sensitivity: the change per SD of balance between versions of the same item (W against O). Raters' γ_r are partially pooled around a common γ. This is the estimand.
- **λ**, the effect of rewriting as such (C against O).
- **ω**, carryover, estimated from the matched subset.
- **An ordinal version.** "Unsure" sits between the other two answers, as a sensitivity analysis.

**Linking.** Items shared between rater types put everyone on one scale. This is IRT linking through anchor items.
- **The coders:** O-condition question-4 answers on the 200.
- **The models:** step 1 is O, step 2 is A, and the form test gives O and W.

The link to the coders' result is an assumption, stated in the paper: the coders' form sensitivity is drawn from the same distribution as the experts'. The coders' own γ_r can't be estimated, because they saw no rewrites. With two experts, the spread of γ across raters is weakly identified, so its prior is reported as a range.

**The comparison that matters.** Whether γ is near zero or as large as the form sensitivity in stage-2 world S4, which used 0.6 log-odds per SD.

## Fake data before anything is collected

Simulated on the real items, in four worlds:
- no form sensitivity, with and without a writer-level link;
- form sensitivity of 0.6 per SD, with and without a writer-level link.

For each allocation that fits the experts' time, report calibration (z-scores; 50% and 95% coverage with Monte Carlo errors) and the precision of γ, κ, λ and ω. The allocation is chosen on precision for γ, not on any pass rule.

## Open

1. **Item pool.**
   - the 200's passages, which link to the coders;
   - the form test's extension pairs, which link to the models and keep the 200 untouched;
   - both, linked through the experts (recommended).
2. **Expert time:** how many judgments each expert can give. This sets the size.
3. **Anchor items.** WordNet direct antonyms as the known-opposites end, and unrelated pairs as the other end. Any published antonym norms the reviewers name are verified before use.
