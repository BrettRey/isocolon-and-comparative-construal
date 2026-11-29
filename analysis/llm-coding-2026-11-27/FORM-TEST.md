# Form-sensitivity test for the model raters
<!-- SUMMARY: proposed amendment: rewrite units to break their parallelism with the meaning kept, and measure how far the model raters' answers move; estimates the shared reading's balance term that the 200 can't pin; plus the Jev pilot's wording result · status: approved by Brett 2026-11-27 ("2 approve"); sizing simulation in progress, nothing run on real pairs · updated: 2026-11-27 -->

Proposed by Claude Code (claude-opus-5-5) on 2026-11-27, at Brett's request ("2 yes"), and approved by him the same day ("2 approve"). Nothing has run on real pairs. Its analysis has to wait for `JOIN_ALLOWED` (below).

## Why

The fake data (`analysis/fake-data-2026-11-27-panel/README.md`, results 7 and 8) show two things:
- If the models' reading of "opposites" rises with balance, a fit that ignores it finds a balance effect that isn't there.
- The shared-reading fit that allows for it stays honest. But the 200 can't say whether the models' reading does rise with balance: even where it truly does, the interval for its balance term (`kap`) excludes zero in only 10–15% of draws.

So on the 200 the models add almost nothing about the balance effect itself. Pairs coded only by models (the extension) would add little unless something else pins `kap`. This test pins it directly, without the human coders.

## Design

1. **Pairs.** Take pairs from tiers 1–2 of the extension pool (`PROTOCOL.md` section 10), outside the 200 and the 40, and not from Reddit. That keeps the 200 a one-shot test set, and the test serves the extension directly. Its estimate carries over to the 200 only as an assumption, which the paper would state.

   The pairs come from both relation groups (Brett, 2026-11-27: "both groups"): about 150 antithesis pairs, nearly all of tier 1's 158, and about 150 contrast or concession pairs from tier 2's 826, drawn at random. Controls are included in those counts. The model then estimates the form reaction for each group, rather than assuming antithesis pairs speak for the rest. The fake-data sizing says a run-scale effect may need about 300 rewrites. Tier 3 stays out of the test.
2. **Rewrites.** For each pair, write a version of one unit that breaks the parallelism while keeping:
   - the meaning;
   - for antithesis pairs, the opposed words and the construction marker (*not*, *than*, *instead*);
   - for contrast and concession pairs, the two things set against each other, the words or propositions in contrast, and the connective that marks the relation (*but*, *although*, *while*, *whereas*, *yet*, *however*), in its original position relative to the units.

   The second rule is a first draft by Claude Code. A rhetorician should check it before any rewrites are drafted, since what has to survive a rewrite for a concession to stay a concession is a rhetorical judgment.

   Ways to break it include changing the syntax (clause to phrase, active to passive), adding or dropping a modifier, and moving material across the unit boundary. The rewrite must lower the pair's balance score, checked with the registered scorer. That check uses only the rewrite's own score against its original's, and no codes.

   The registered scorer reads the GUM parse, and a rewrite has none. So both versions of a pair are scored from the same automatic parser, and the check compares those two scores, never a rewrite's automatic score with its original's GUM score.

   **Controls.** A third of the pairs get a control rewrite instead. It changes about as much text (a synonym, a reordering inside a unit), leaves balance unchanged by the same scorer, and passes the same meaning check. Rewriting itself may change the models' answers. The controls measure that, so it isn't read as an effect of balance.
3. **Who writes them.** A model outside the panel drafts them, and a person checks each for meaning. At about 300 pairs, that check is the test's main cost in human time. The checker should be a rhetorician, Cathal or the adjudicator, not Brett (per the standing rule). A rewrite that fails the check is dropped, not repaired.
4. **Who answers.** Every run's answer is recorded, not only the modal code (Brett, 2026-11-27: "record every run, 10 per version").
   - **Jev** answers with all three wordings. It returns probabilities from one call per passage, so it has no runs to repeat. It's cheap, and it takes seconds.
   - **Muse and Claude** answer with the frozen prompts, 10 runs per version. At 150 pairs that's 3,000 codings per model. Claude's step-1 rate on the 200 ($2.90 for 600 codings) puts it at about $15; Muse runs on Brett's plan.
   - **Astra** answers only a subset, because each batch is a chat Brett runs by hand.

   The fake data show why the runs matter. With modal codes, 150 rewrites detect a form effect in at most 40% of draws, and usually far fewer. Keeping 10 runs per version detects it far more often (`analysis/fake-data-2026-11-27-panel/README.md`, "Benchmark").
5. **Randomisation.**
   - In any one run, each pair appears in one version only.
   - Batches mix originals and rewrites, and the version is swapped between runs, so no batch shows both versions of a pair.
   - The rendered page carries no mark of which version it is.
6. **Estimand.** The within-pair change per SD of balance in Q1 opposition and Q4 conventional-opposition reports. For Muse and Claude, the scale is the log-odds of a run's answer, with Q4 conditional on a Q1 yes. For Jev, it is the change in the mean clipped logit of its probabilities. The joint fit includes each original once and estimates a separate slope across originals. Extending the within-pair estimate to that slope requires a transport assumption. Report β with and without the extension, and under departures from that assumption.
7. **Size.** Use simulated calibration and precision before running the form test. The decision concerns how much precision the extension adds to β, how that gain depends on the rewrite design, and how many rewrites a rhetorician would need to check. The simulation is in `analysis/fake-data-2026-11-27-panel/` (README, "Coders plus Jev").

## The seal

Relating model answers to balance is a join under point (g) of 2026-11-22. So:
- the pairs can be chosen, the rewrites written and checked, and the models run before submission;
- the original-against-rewrite analysis waits for `JOIN_ALLOWED`.

Choosing pairs from the extension pool by their balance scores looks at scores only, not codes. To stay clear of the line, draw them at random from the pool, and keep only rewrites that lower balance.

## What it doesn't cover

- **The coders.** Their coding is done. A smaller version could run on the adjudicator: rewritten versions of pairs outside their set, mixed in, so no one sees both versions of a pair. It would add about an hour. I don't recommend it until an adjudicator is found.
- **Wording effects in the big models.** Their prompts are frozen. Jev is the only place wording is tested (below).

## Jev pilot: the wording result

Jev ran on the 40 calibration pairs and the 60 pilot term pairs (`rater_app/responses/llm-pilot/jev-pilot-20261127-123934/`). All 100 calls came back valid, in about 6 seconds, using 81,538 input tokens; every call returned `jev-1.14.0`. Each question was asked in three wordings in the same request. No figures compare Jev with the other models or the coders (`PROTOCOL.md` section 8).

| Question | Answer changes with wording | Mean spread of P across wordings |
| --- | --- | --- |
| 1, opposition | 6 of 40 pairs | 0.09 |
| 4, whole units (premise: they're opposed) | 16 of 40 | 0.27 |
| Terms alone | 4 of 60 | 0.08 |

Question 4's instability comes from one wording. Wordings a and b ask whether the parts are "opposites on their own" or "in general". Wording c asks whether "only this sentence" sets them against each other. Mean P(opposites) is 0.24 and 0.27 under a and b, and 0.49 under c. But wording c also listed "context" first and put "Yes"/"No" in front of the options, so three things changed at once.

A rerun on the same 40 pairs separated them (`codes_q4x_jev.tsv`, 36,189 input tokens). It crossed the question's direction with the option order and dropped the prefixes:

| Question names | Options listed | Mean P(opposites) | Pairs above 0.5 |
| --- | --- | --- | --- |
| "opposites on their own" | opposites first | 0.23 | 1 |
| "opposites on their own" | context first | 0.21 | 1 |
| "only this sentence" | opposites first | 0.37 | 6 |
| "only this sentence" | context first | 0.35 | 6 |

- Option order makes no difference (0.02).
- Asking whether only this sentence sets them against each other raises P(opposites) by 0.14. Jev moves away from the option the question names, which isn't what a yes-leaning rater would do.
- The pilot's wording c, which also had the prefixes, moved it by about 0.25.

So for question 4, Jev should be asked in both directions with plain option texts, and the direction kept as a factor in the model. Questions 1 and terms alone are stable enough to use as they are.

The big models answer one frozen wording, so they may lean the same way unseen. In the shared-reading model a lean the models share is absorbed into the machine reading, and it does no harm to the balance estimate unless it varies with balance. That's what the form test measures.
