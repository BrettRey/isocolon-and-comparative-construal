# Terms-only check: rater procedure and instructions (draft)
<!-- SUMMARY: draft procedure and instructions for the two human raters of the terms-only check, designed against Schütze & Sprouse and Schütze (2016) on judgment methodology · status: draft for Brett; item list pending · updated: 2026-11-28 -->

Companion to `TERMS-ONLY-CHECK.md`. Brett asked that the instructions reflect what Schütze and collaborators would consider. The sources are:
- Carson T. Schütze and Jon Sprouse, "Judgment data", in Robert J. Podesva and Devyani Sharma (eds.), *Research Methods in Linguistics* (Cambridge University Press). The library copy is the May 2012 manuscript, `literature/schutze-sprouse-2014-judgment-data.md`, so "ms." pages are given below.
- Carson T. Schütze, *The Empirical Base of Linguistics: Grammaticality Judgments and Linguistic Methodology*, Classics in Linguistics 2 (Berlin: Language Science Press, 2019), https://doi.org/10.5281/zenodo.3362734, `literature/schutze2016.md`. This is the Language Science Press reissue of the 1996 book, and its preface, dated 2016, says the content wasn't updated. Section numbers are cited, as that preface advises, because page numbers differ from the 1996 printing.

The extraction is saved in the ignored `run-2026-11-28/design/schutze-report-2026-11-28.md`, and the quotations below were checked against the files. Both sources are about acceptability judgments. Schütze and Sprouse refer semantic judgments elsewhere, so each point is adapted to a question about word meaning.

The editors and publisher of the first source are from memory and unverified. Check them before citing.

## Decisions, with their grounds

1. **Who judges.**
   - **Who:** two people with no training in linguistics who know nothing of this project. That rules out Brett, the coders, colleagues on the project and Brett's students. Schütze (2019, §6.3.2): "one cannot find a more biased subject than the investigator", and students "likely know which result their professors are hoping for".
   - **Independence:** the two work separately and don't discuss the pairs.
2. **What they're told about the purpose.** A true but general purpose: the study collects people's judgments of whether pairs of words or phrases are opposites. It says nothing about sentences, balance or the hypothesis.
   - **Why tell them anything:** Greenbaum recommends telling subjects what the study is about, "so that they will not introduce variability … by making differing guesses" (reported in Schütze 2019, §6.3.2).
   - **Why not tell them more:** the general purpose avoids guessing without revealing the prediction.
3. **The question stays word for word** what the coders' question 4 and the models' step 2 asked, with the same three answers and the same examples. Then all three sources answer one question.
4. **Explicit instructions around the question.** Schütze (2019, §6.3.2): "Most experiments seem to have erred on the side of describing the task too briefly and vaguely". Instructions should give reasons that count and reasons that don't, and examples "that you consider unequivocally good and unequivocally bad (but that do not contain the construction you wish to test)", with each answer explained.
   - **What we do:** add a few unequivocal examples on each side, none drawn from the item list, and say what shouldn't count.
   - **What we don't do:** we don't rule on borderline types such as *cat* / *dog* or *buy* / *sell*, because the coders had no such guidance either.
5. **First impressions, and no going back.** Schütze (2019, §5.2.7) contrasts "initial reactions" with "a carefully reasoned decision". Given time, subjects "might find structural analyses that we would not want them to find". Greenbaum asked subjects "to work as quickly as they could without being careless".
   - **Why it matters here:** a rater who deliberates can imagine a sentence that sets almost any two things against each other, and that's the "context" answer.
6. **"Unsure" kept, and analysed as its own answer.** Schütze (2019, §5.2.6) reports that "'can't decide' has negative connotations" and suppresses middle responses. It also says "both answers should be available, so that cases where the subject truly *is* unsure can be treated separately" (§6.3.2).
   - **What we do:** keep the frozen label, and tell raters plainly that "can't decide" is a fine answer when they can't.
7. **Order.**
   - **Random for each rater:** each rater gets their own random order, and the two terms in each pair are also shown in random order. Schütze (2019, §5.2.2): "sentence order should be controlled for, either by randomization or counterbalancing".
   - **Separated:** pairs that share a word are spaced apart, because of contrast effects (§5.3.1).
8. **Warm-ups.** The first six pairs are unannounced practice, of the same kind as the items, and aren't analysed. Schütze & Sprouse (ms. §3.2.1) prefer "unannounced practice items" to explicit practice sessions. Source: term pairs from the 40 round-1 calibration passages, which aren't among the 200.
9. **Filler pairs that are clear opposites.**
   - **The problem:** the models called only 12–17% of their terms-only pairs "opposites". If raters see mostly non-opposites, they may slip into saying no. Schütze (2019, §6.3.1): "Subjects will tend to get into a yea-saying or nay-saying mode". Fillers help "ensure that all the possible responses … are used about equally often" (Schütze & Sprouse, ms. §3.2.4).
   - **The fix:** add clear opposites (WordNet direct antonyms, single words, sampled at random, sharing no word with the items), enough to bring the expected share of "opposites" answers to about a third. Neither source gives a ratio, so one third is our choice.
   - **Use:** fillers aren't analysed, except to show that each rater uses "opposites" for clear cases.
10. **A consistency check.** Six items, chosen at random, are repeated at the end. Spencer resubmitted "six randomly chosen sentences … at the end of the experimental session" (Schütze 2019, §4.4.1).
    - **Use:** consistency is reported, and no rater is dropped for it (no pass rules).
11. **Length.**
    - **Size:** about 230 judgments (items, fillers, warm-ups, repeats), roughly 20–25 minutes at first-impression speed.
    - **Breaks:** progress is saved, with a suggested break halfway. Schütze (2019, §6.3.2): "Short sessions and varied stimulus materials are the obvious remedies" for fatigue.
12. **A short pilot.** One person who isn't a rater thinks aloud on about ten pairs, to catch readings of "opposites" we didn't intend. Schütze recommends think-aloud practice trials (§6.3.2), and reports Carden's finding that noise came from "irrelevant readings". Brett shouldn't run it, because the investigator shouldn't act as experimenter (§6.3.2).
13. **Analysis.** Raters and items go into a measurement model, as the coders did, and the two raters' agreement is reported (Schütze 2019, §6.3.2: consistency "should be measured and reported"). There are no thresholds.

## Draft instructions (what raters read)

> **Opposites**
>
> We're collecting people's judgments about whether pairs of words or phrases are opposites. There are no right or wrong answers; we want your own sense of the words.
>
> You'll see two words or phrases at a time. For each pair, answer:
>
> **Are they opposites in general, apart from any particular sentence?**
> - **Opposites:** Yes, they're opposites in general (*hot* / *cold*, *win* / *lose*).
> - **Context:** No, only a sentence could set them against each other (*widgets* / *the stuff that sustains life*).
> - **Can't decide:** Use this whenever you genuinely can't decide. It's a fine answer.
>
> A few more clear cases:
> - *alive* / *dead*, *up* / *down*, *open* / *closed*: opposites. You'd recognize them as opposites with no sentence at all.
> - *a cup of tea* / *the river*, *Tuesday* / *happiness*: context. A writer could set them against each other, but on their own they're not opposites.
>
> What shouldn't count:
> - **Whether you can imagine a sentence that pits them against each other.** Almost any two things can be pitted against each other in some sentence. That's what "context" means.
> - **How long the phrases are,** or whether they're grammatical or well written.
> - **Whether the words are about the same topic.**
>
> Go with your first impression. Answer each pair once, without going back, and don't look anything up. It takes about 20–25 minutes. Your answers are saved as you go, and you can take a break at any point.

The added examples need checking against the final item list, so that none of them appears in it.

## Still open

- **The item list** (`TERMS-ONLY-CHECK.md`): each coder's own terms, or short term pairs named by anyone. One coder named whole clauses for most "only in context" answers, which would make raters repeat that coder's own answers.
- **The added examples:** whether to add any at all. Every added example shapes what raters take "opposites" to mean, beyond what the coders were given.
