# Terms-only check: can balance sway the "opposites on their own" answer?
<!-- SUMMARY: design of a check added after the join (2026-11-28): raters judge the coders' named term pairs with no sentence, so balance can't reach their answer; analyses fixed before any judgment is collected; fake data first · status: superseded for raters by EXPERT-FORM-EXPERIMENT.md (2026-11-28); motivation and limits still apply · updated: 2026-11-28 -->

Added on 2026-11-28, after the join (Brett: "we should add the check"). It wasn't in the registered plan, so it's reported as added after the results were seen, whatever it shows.

## Why

**The concern.** The coders answered question 4 ("Are they opposites on their own?") with the sentence in front of them. If a balanced pair makes two terms look more like true opposites, the coders' answers would follow balance even when writers don't link antonymy with balance. Stage 2 of the fake data (S4) showed that this alone produces the predicted pattern in every registered arm (`../fake-data-2026-11-26/README.md`, result 5).

**Why the registered checks don't settle it.** The only registered arm that doesn't rest on the coders' question-4 answers is the WordNet arm. WordNet links too few of these pairs to separate the two readings.

## What the raters see

Each distinct pair of named terms, with no sentence, no label and no score. The wording is the one already fixed for the model panel's step 2 (`../llm-coding-2026-11-27/PROTOCOL.md`, section 5), so human and model judgments answer the same question:

```
First: {term_1}
Second: {term_2}

Are they opposites in general, apart from any particular sentence?
   "opposites": Yes, they're opposites in general (hot / cold, win / lose)
   "context": No, only a sentence could set them against each other (widgets / the stuff that sustains life)
   "unsure": Can't decide
```

- **Items:** every distinct pair of terms that either coder named for an opposition. Case and spacing are normalized, and order doesn't count.
  - **Count:** 177 pairs, of which 8 were named by both coders.
  - **Not judged:** the 5 oppositions with only one term are skipped and counted.
- **Order:** random, with the two terms' order also random. Each rater sees each pair once.
- **Built from the codes only:** the item list uses no balance score, label or stratum.

## Raters

To be decided by Brett. A rater should be a fluent English speaker who hasn't read the 200 passages, the prediction or any result. Rhetorical expertise isn't needed, because the question is about the words, not the figure. Two or more raters work independently, so that one rater's errors can be estimated rather than taken as the truth. The model panel's step 2, already approved on 2026-11-27 (decision 5), gives further judgments of the same pairs.

## Analyses, fixed before any judgment is collected

Each analysis runs for each coder, on the whole-unit balance measures, with the registered model, priors and settings (`coded_fit.R`, `CF_SETTINGS`).

1. **The test with terms-only classes.** A coder's oppositions enter with the class the terms-only raters gave the coder's terms, in place of the coder's own question-4 answer. This is arm L4 of the LLM protocol, run on human judgments, with each rater separately and with their majority. Raters can't see balance, so a link found this way can't come from balance swaying them. It can still come from which terms a coder chose to name, since the coder chose them with the sentence in view.
2. **The direct test of form bias.** Among a coder's oppositions with a definite terms-only class, the model is the coder's question-4 answer against the terms-only class, balance, the construction marker, and a genre intercept. The balance coefficient measures how far balance moves the coder's answer beyond what the terms alone predict.
   - **Form bias** (the S4 world) predicts a positive coefficient.
   - **A link only at the writer level** predicts one near zero. That holds only if the terms-only class captured antonymy without error. Rater error leaves some of the real link unexplained, so this coefficient can be positive in that world too. The fake data below measure how much.
3. **Agreement, codes against codes.** For each coder, the cross-table of question 4 against the terms-only class, with no balance.

## Fake data first

Before any judgment is collected, both analyses run on simulated data built on the real 200 pairs:
- **Worlds:** a writer-level link (S1), form bias with no link (S4), and both together.
- **Error rates:** terms-only raters with error rates like the coders'.

The results report bias, interval coverage and precision for each analysis in each world, and how far analyses 1 and 2 can tell S1 from S4. With so few "opposites on their own" pairs, they may not tell them apart well. If so, that's the result to report.

## Limits

- **Term choice.** The named terms were chosen with the sentence in view, and a terms-only judgment can't undo that.
- **Prior knowledge.** Raters may know some of these phrases from the texts, especially well-known ones.
- **Stated in advance.** This check is added after the results. The paper reports it as such, beside the registered analysis, and doesn't replace any registered result with it.
