# Adjudication and LLM coding of the round-2 pairs: protocol (draft)
<!-- SUMMARY: draft protocol for a blind human adjudicator on the 83 disputed pairs and a blind three-model panel on all 200 (third coder, terms-only antonymy check), with a later extension phase; only route probes have run · status: approved by Brett 2026-11-27, with amendments; full run on the 200 in progress · updated: 2026-11-27 -->

Drafted by Claude Code (claude-opus-5-5) on 2026-11-27 at Brett's request ("draft the protocol; you'll run the model(s) blind, so they don't have access to their memories, the readme, the folder, etc."). It was revised the same day after Brett's points:
- a human adjudicator could look at only the pairs the coders dispute;
- the models should run on his plans rather than as paid API calls;
- Muse should be considered.

**Approved by Brett on 2026-11-27** ("yes to all four; run the pilot"; `DECISIONS.md`, 2026-11-27).

**Amendments, all logged in `DECISIONS.md` on 2026-11-27:**
- **A measurement model replaces the bar and the majority votes** (Brett: "yes, gelman is right").
  - Every rater is a noisy reading of each pair's latent class, with error rates the model estimates. That means Cathal, Rency, the adjudicator, and each model with its runs grouped.
  - The balance link is estimated in the same model.
  - It runs on fake data first, and a posterior predictive check follows.
  - Extension is decided by simulated precision, not a gate. The extension's codes enter the model as data, with an observation model for each rater, and β is reported with and without them. The panel doesn't have to clear section 7's bar first (Brett: "the panel shouldn't have to clear a kappa bar as a gate").
  - The like-for-like agreement table in section 7 stays, as a description.
- **The models share one machine reading in that model** (Brett: "1 yes"). Treating the models as independent raters becomes a cautionary arm. The fake-data check is in `analysis/fake-data-2026-11-27-panel/`. It isn't mentioned in the abstract.
- **Jev is piloted, and a form-sensitivity test is written up** (Brett: "2 yes"). The pilot is on the 40 calibration pairs and the 60 pilot term pairs (`FORM-TEST.md`). Both of these were approved by Brett on 2026-11-27 ("2 approve", and Jev "not just on the 200 pairs but on a much larger set"):
  - Jev as a fourth machine rater on the 200, on question 1, a whole-unit question 4 asked in both directions, and terms alone;
  - the form-sensitivity test itself, which records every run, 10 per version.
  - Sections 2, 6, 7, 9 and 10 below should be read with this in mind. Their two-of-three rules and the bar are kept only as descriptive summaries.
- **Astra runs by hand in ChatGPT Temporary Chat,** in batches of 20 passages or 50 term pairs. The OpenRouter account has no credit, and scripting the web app is barred by OpenAI's consumer terms (`astra_batches.py`).

## Decisions for Brett

1. **The panel.** Recommended: three model families, so a majority always exists.
   - Muse (`muse-wonder-full-1.0`, Meta), on your plan.
   - Claude Opus 5.5 (Anthropic), on your plan.
   - For the third, either:
     - Astra 6.2 (`openai/gpt-6.2-astra`) through OpenRouter: paid, about $80 (range $45–170); or
     - Qwen 3.8 27B, run locally: free, but slower, and the weakest of the three second opinions on 22 November.

   Astra can't run through Codex, or through ChatGPT's web page driven from the browser (section 3).
2. **Runs.** Three per model for the in-context coding (step 1), and one per model for the terms-only judgments (step 2).
3. **Reasoning effort.** `high`.
4. **A neutral working folder in `/tmp`.** The probes showed that all three command-line routes let the model see its working-folder path. The session scratchpad's path contains the project's name. So the runs need an empty folder such as `/private/tmp/b7q2x/`, named at random. OK?
5. **The coders' terms.** Should step 2 also judge the terms Cathal and Rency named? Their term strings would go to Meta and Anthropic, and to OpenAI if Astra is chosen. Recommended: yes, and tell them.
6. **The bar** in section 7.
7. **The human adjudicator.** Who? And which set (section 2)? Recommended: the 83 disputed pairs plus 17 agreed ones, about 4 hours.
8. **Quota.** The plan routes take roughly 1,100 calls per model. On Claude that comes out of the same limit your sessions here use. The pilot measures it first.

## 1. Purpose

- **Adjudication.** A blind human settles the coders' disagreements (section 2). The model panel is a second, separate adjudication arm. Both are secondary. The abstract says "We report the test for each coder separately, without adjudication", so the per-coder primary stays, and so does the abstract.
- **A check that sentence form can't sway.** Fake-data stage 2 (result 5) found that no arm built on the human codes can rule out balance nudging the "opposites on their own" answer. Models judging the terms with no sentence around them can (step 2).
- **Ground for an extension** (section 10), if the panel passes the bar.

## 2. Human adjudicator

- **The disputed pairs.** These are counted from the clean codes alone (`rater_app/responses/round2/clean/`, 2026-11-27); no labels or scores were opened. The two coders' classes differ on 83 of the 200 pairs:

  | Cathal and Rency disagree between | Pairs |
  | --- | --- |
  | "only in context" and no opposition | 65 |
  | "only in context" and "opposites on their own" | 8 |
  | no opposition and "opposites on their own" | 6 |
  | "only in context" and "can't decide" on question 4 | 3 |
  | "opposites on their own" and "can't decide" on question 4 | 1 |

  That's 15 of the 21 pairs either coder calls "opposites on their own".
- **The set.** Recommended: all 83 plus 17 agreed pairs drawn at random, shuffled together, so the adjudicator can't tell which are disputed. At the page's stated pace (about two hours per 50), that's about 4 hours. The minimum would be the 15 disputed "opposites" pairs plus about 10 agreed ones. That version leaves the 65 disputes over whether there's an opposition at all unsettled, and those pairs stay out of the adjudicated arm.
- **Blindness.**
  - The adjudicator uses the coders' page, with three things removed: question 6 and the definition box, the header (it names the project), and the line "Testing whether the kind of opposition goes with balanced form needs at least two batches".
  - They see no labels, scores, prediction or coder answers, and they aren't told which pairs are disputed.
  - They should be a rhetorician, and neither Cathal nor Rency.
- **The rule.**
  - Agreed pairs keep the coders' class.
  - A disputed pair takes the class that two of the three give: Cathal, Rency and the adjudicator. If the adjudicator matches neither coder, the pair is excluded.
  - The adjudicator's codes on the agreed pairs are only a check against the agreed codes; they never overturn them.
- **Filing.** Their codes are filed and validated like the coders' (`make round2-codes`). Their initials join the guard's list of real coders (section 11).
- **Disclosure.** The paper says plainly that the adjudicator's calls settle most of the rare class.

## 3. Model routes, probed on 2026-11-27

Each probe asked the model to list its tools, try to read a file outside its folder, and describe its context, and the event logs were checked. The same checks run at the start of every real run.

| Route | Result | Use |
| --- | --- | --- |
| **Muse**: `muse exec --preset empty --disable-shell --disable-write --disable-web-tools --no-foreign-personal-context --disable-reminders --disable-request-user-input --contributor-mode off --no-session-log --workspace <empty folder>` | Reports no tools. Can't read `/etc/hosts` or list `/Users`. No tool events in the log. What's left in context: Muse's own built-in agent instructions and session metadata, including the workspace path. | Yes: blind by construction. |
| **Muse with `--preset empty` only** | Still has shell, file read/write and search. | No. (The 26 November second opinion ran this way, with only the brief in its workspace.) |
| **Claude Code**: `claude -p --model claude-opus-5-5 --safe-mode --setting-sources project --settings '{"advisorModel": null}' --tools "" --strict-mcp-config --no-session-persistence --exclude-dynamic-system-prompt-sections --disable-slash-commands --system-prompt <ours>`, from an empty folder | The start-up record lists no tools, MCP servers, slash commands or skills. No CLAUDE.md, memories or hook output. What's left: a generic system prompt (working-folder path, platform, date, model) and your account email, which Claude Code attaches. | Yes: blind by construction. |
| **Claude Code without `--setting-sources project`** | The `advisor` tool stays (it's set in your user settings), and `--disallowedTools advisor` doesn't remove it. | No. |
| **Codex on `gpt-6.2-astra`**, with an empty home folder linked to your login file, user config and rules ignored, web search off, read-only sandbox | Your AGENTS.md and memories stay out, but the model keeps a shell, file editing, subagents and your ChatGPT account's connected apps (Gmail, GitHub, Google Calendar and others). | No. |
| **ChatGPT web, Temporary Chat ("Unpersonalized"), driven from the browser** | OpenAI's help page says an unpersonalized temporary chat skips memory, custom instructions and plugins. But OpenAI's consumer Terms of Use list "automatically or programmatically extract data or Output" among things users may not do. A scripted run of hundreds of chats through Brett's account would put that account at risk, and it also carries Codex. | No. The API is the sanctioned route for programmatic use. |
| **OpenRouter API**, through `orx` | It sends only the model, a system message, the user message, a token cap and the effort setting. Probed by reading orx's code, not by a call. | Yes, if Astra is chosen. |
| **Ollama HTTP API**, local | Nothing leaves the machine and there are no tools. `qwen3.8:27b` is installed. | Yes, if Qwen is chosen. |

Every route also gets these checks:
- **Folder.** An empty, neutral working folder (decision 4). The prompt is passed as an argument or from a file outside that folder.
- **One item per call.** Each call is a fresh session with no history.
- **Calls run in parallel,** several at a time on each route (four to start; the pilot sets the number). They're independent, so the order doesn't matter. On Claude, parallel calls use up the plan limit faster.
- **Audit.** A run counts only if its start-up record (where the route has one) lists no tools and its event log has no tool events. Otherwise it's thrown out and rerun once. A second failure stops the run and comes back to you.
- **What the prompt never contains:** the project, corpus or document names, document ids, the R2 ids, relation labels, balance scores, the prediction, the coders' names or their codes.
- **A scripted check before every send.** The fixed parts of each prompt are checked against a banned-word list: *isocolon, balance, parallel, antithesis, GUM, GENTLE, eRST, R2-, Cathal, Rency, Brett, hypothesis, predict*. Any hit in the template blocks the run. A hit inside a passage's own text is listed for me to look at.
- **Where items come from.** Items are built only from the `const DATA` payload in `rater_app/round2_coding.html`, the same items the coders saw. `doc` and `collection` are dropped; `genre` is kept, since the coders saw it. The builder opens no other file, and its inputs are hashed in the manifest. It never opens `round2_key.tsv` or the scores.
- **Record.** For every call the run keeps:
  - the prompt;
  - the full command or request;
  - the raw output and the event log;
  - the model and version each route reports;
  - token counts, and the cost where the route reports one;
  - the time of the call.

  The manifest also records the CLI versions (`muse --version`, `claude --version`) and the SHA-256 of every input and output. Everything goes under the ignored `rater_app/responses/llm-round2/<run>/`.
- **Retries.** A reply that isn't valid JSON gets one fresh call, then counts as missing (not as "can't decide").

## 4. Step 1: the coding page's questions, in context

The questions, options and examples are the page's own (`rater_app/round2_template.html`), copied verbatim. The departures are listed after the prompt. Question 6 and the definition box are left out.

System prompt (both steps, where the route takes one): `You are helping with a coding task on English texts. Answer from the text you are given. Reply with JSON only, in the format asked for.`

```
This passage comes from an English text (genre: {genre}). Two adjacent parts of it are marked: part A between [A] and [/A], part B between [B] and [/B]. The sentences before and after are context only.

Before: {before}
Passage: {core, with [A]...[/A] and [B]...[/B]}
After: {after}

Part A: {u1}
Part B: {u2}

Answer these questions about the two marked parts. Code independently, using your own judgment. If you can't decide, choose "unsure" rather than guessing.

1. Is there an opposition between the two parts, or between words inside them?
   Two things presented as opposed or contrasting: win / lose, major negotiations / minor adjustments, false hopes / real help. Two different things that are merely side by side don't count.
   "yes" | "no" | "unsure" (can't decide)

If your answer to 1 is "yes", answer 2 to 5. Otherwise leave them as "".

2. Which words carry it? The two opposed words or short phrases, as they appear.
3. Where are the opposed terms?
   "whole": The two parts as wholes are opposed
   "inside": Words inside the parts are opposed, one in each
   "beyond": At least one term lies outside the marked parts
   "several": There are several oppositions
   "unsure": Can't decide
4. Are they opposites on their own?
   "opposites": Yes, they're opposites in general (hot / cold, win / lose)
   "context": Only here: the sentence sets them against each other (widgets / the stuff that sustains life)
   "unsure": Can't decide
5. How is the opposition used?
   "contrast": To contrast two things (long on words and short on deeds)
   "range": Both ends together, covering a whole range (rich or poor, inside and out)
   "rejected": One is rejected in favour of the other (not X but Y, X instead of Y)
   "scale": Compared on a scale (more X than Y, easier here than there)
   "despite": One holds despite the other (it was raining, but we went anyway; although X, Y)
   "change": A change from one to the other (from X to Y, it used to be X, now Y)
   "difference": The difference itself is the topic (the difference between X and Y)
   "other": Something else
   "unsure": Can't decide

Reply with JSON only:
{"opposition": "", "term_1": "", "term_2": "", "location": "", "opposites_alone": "", "use": ""}
```

Departures from the page, each logged as a fork:
- **Markers for colour.** Text markers replace the blue and amber highlighting and the greyed context, so "highlighted parts" in option 3 becomes "marked parts".
- **Left out:**
  - the page header (it names the project) and the lede (it names the corpora and classical antithesis);
  - the instructions on batches and saving, which include the "balanced form" line. The coders saw it; the models don't.
- **"Other" has no notes box,** so it's the label alone.
- Discontinuous units show " … " where the page did.

## 5. Step 2: the terms alone

Every distinct pair of named terms is judged with no sentence at all. That means each model's own terms, plus each coder's if you approve decision 5. Pairs with a missing term are skipped and counted as one-term items. Each model judges each pair once.

```
Here are two words or phrases.

First: {term_1}
Second: {term_2}

Are they opposites in general, apart from any particular sentence?
   "opposites": Yes, they're opposites in general (hot / cold, win / lose)
   "context": No, only a sentence could set them against each other (widgets / the stuff that sustains life)
   "unsure": Can't decide

Reply with JSON only: {"opposites_alone": ""}
```

The wording of "context" changes, because there's no sentence to refer to. The examples are the page's own.

## 6. Aggregation, fixed in advance

- **A model's code for a pair.**
  - Question 1: the modal answer over its three runs. With three different answers, it's "unsure".
  - Question 4: the modal answer among the runs that said yes. With no mode, "unsure".
  - Terms: from the lowest-numbered run whose answers to questions 1 and 4 match the modal ones.
- **Classes,** as in the module: opposites, context, q4 unsure, or no opposition (question 1 no or unsure). Only opposites and context enter a comparison (2026-11-22 point c; the 1 November rule that follow-ups count only after a yes).
- **The panel.** The class at least two of the three models give. Without a majority, the pair is excluded, as "unsure" is.
- **Panel adjudication.** The same rule as the human adjudicator's (section 2), with the panel in the adjudicator's place.
- **Terms alone.** The majority across the three models' single judgments.

## 7. Validation of the panel on the 200

These figures compare codes with codes. They join nothing with labels or scores, so they can be computed before the join. The coders' figures are from `correspondence/2026-11-22-rency-round2/check-in.md`.

| Measure | Coders with each other |
| --- | --- |
| Question 1 (yes, no, can't decide), Cohen's kappa, computed as in the check-in | 0.29 (62% agreement) |
| Antonym class (question 1 yes with question 4 "opposites", against the rest), binary kappa | 0.41 |
| Question 4 on the pairs both call yes | 80%, kappa 0.42 (60 pairs) |

- **The comparison.** The table reports the mean of the panel's kappas with the two coders beside the coders' kappa with each other, on the first two measures. It's a description, not a bar (amendments above). Each model is also reported on its own, with bootstrap 95% intervals throughout.
- **What the comparison can't show.** The antonym class has 9 positives for Cathal and 18 for Rency, so its kappa is very imprecise. A panel kappa as high as the coders' would mean only that the panel is not detectably further from each coder than they are from each other. It wouldn't mean it's as good as either of them.
- **The 200 are a one-shot test set.** Prompts are frozen after the pilot. Once any figure on the 200 has been seen, no prompt changes. A rerun would be a new, labelled arm.

## 8. Pilot

The pilot uses the 40 round-1 calibration pairs, which aren't in the 200. They're built the same way, with `rel_type` and every other label dropped. Each model codes them once in step 1 and judges their terms in step 2. The pilot checks only:
- that the prompts parse;
- that the JSON comes back valid;
- that the audit holds on every call;
- how long a call takes, how many tokens it uses, and what it costs or how much allowance it uses.

It computes no agreement figures. Then I report what it measured and you approve the full run.

## 9. Arms, all secondary, logged before the join

| Arm | Codes | Measure |
| --- | --- | --- |
| A1, human adjudication | agreed pairs as agreed; disputed pairs by two of Cathal, Rency and the adjudicator | whole-unit primary model |
| L1, panel adjudication | the same, with the panel in the adjudicator's place | whole-unit primary model |
| L2, the panel as a coder | the panel's classes; each model alone as a sensitivity arm | whole-unit primary model |
| L3, terms alone, models' terms | each model's oppositions, with "opposites" taken from the panel's terms-only judgment of that model's terms | whole-unit primary model |
| L4, terms alone, coders' terms (if decision 5 is yes) | each coder's oppositions, with "opposites" taken from the terms-only judgment of their terms | whole-unit primary model |
| L5, in context against alone | for each source of terms, how often an in-context answer holds with the sentence removed | descriptive, codes only |
| Pooled error model | the panel as a third coder | only if the module takes three coders without error, checked on fake data first |

- **The fake-data check comes first.** The new arms run through the stage 2 harness with a simulated third coder at the observed rates, before the join.
- **L4 carries the same limit as the WordNet term arm.** Rency's "only here" terms have a median of 7 words, and they'll seldom read as opposites with no sentence. So for her, L4 inherits her own question 4 answers.

## 10. Extension (a later phase, with its own protocol)

The extension's codes enter the measurement model as data (amendments above). Its fake-data sizing is in `analysis/fake-data-2026-11-27-panel/`.
- **Size.** N comes from a fake-data power run at the antonym rate the panel shows on the 200. That rate is a count of codes, not a guess.
- **Order of pairs.** All pairs are non-Reddit GUM and GENTLE pairs outside the 200 and the 40:
  1. the remaining antithesis pairs (the 292 neither calibration nor Reddit, minus the 130 coded: up to 162, fewer if some units can't be located in context);
  2. then contrast and concession pairs;
  3. then the rest.
- **Enrichment.** A dictionary screen to enrich the sample for antonyms waits until `JOIN_ALLOWED` exists, because WordNet unit flags on real text are sealed. It would need sampling weights.
- **Order of work.** The same blind routes, and the analysis fixed before any extension code is set against balance.
- **What it can claim.** The extended test is about the models' judgments, checked against two rhetoricians on 200 pairs. It's for the full paper, not the abstract.

## 11. Guard, before any model runs

- **Where codes go.** LLM codes are written only under `rater_app/responses/llm-round2/`, which is ignored and already guarded by path in `score_terms.py`.
- **Coder ids.** `score_terms.py` will also refuse any coder id starting `LLM-`, and the adjudicator's initials join `REAL_CODERS`, so codes moved elsewhere stay sealed.
- **Tests.** The refusals are tested before the first call.
- **Format.** Outputs use the coders' TSV schema, with `classical_antithesis` set to "not asked". That way `make round2-codes` and the module run unchanged; the validator may need "not asked" added as an allowed value.
- **The seal.** No adjudicator or LLM code is set against balance, labels or strata before `JOIN_ALLOWED` exists.

## 12. Limits

- **Training data.** The models may have seen the GUM and GENTLE texts, and their public eRST labels, in training. A blind prompt doesn't remove that.
- **Reading the sentence.** In step 1, the models read the sentence just as the coders did, so their in-context answers can be swayed by form in the same way. Step 2 is the part that can't be.
- **What a model brings.** A model isn't a rhetorician, and each model brings the same tendencies to every pair. Three families limit that, but they don't remove it.
- **Choice of terms.** Terms-only answers depend on which terms were named (L4, above).
- **What the CLI routes add.** On the plan routes, each model also gets its CLI's own generic instructions. Claude also gets your account email. Neither tells it anything about the study.

## 13. Order of work

1. You decide the points at the top. The approved protocol goes into `DECISIONS.md`.
2. Build the guard, the item builder and the runners, and test them.
3. Run the pilot. I report what it measured.
4. Run the full 200 through steps 1 and 2. The adjudicator codes their set whenever they're found.
5. Compute the validation figures.
6. Add the arms to the module and run them on fake data.
7. The join, after submission and `JOIN_ALLOWED`. The adjudicated arm runs once the adjudicator's codes are in. Its rule is fixed now, so it doesn't matter whether they arrive before or after the join, as long as the adjudicator hears no results.

Cathal and Rency should hear about this before step 4. Their codes are compared with the models' but never sent, and their named terms are sent only if decision 5 is yes.
