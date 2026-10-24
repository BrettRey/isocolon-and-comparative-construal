---
slug: isocolon-and-comparative-construal
kind: paper
title: 'Isocolon, parison, and comparable-set construal: A corpus test of formal balance'
stage: draft
external: none
blocked_on: []
updated: 2026-10-23
source:
- STATUS.md
notes: 'No PORTFOLIO.md row exists (searched ''isocolon'', ''Rhetoricon'', ''Fahnestock'', ''Rency'',
  ''Waterloo'' -- genuinely unlisted). Title taken from main.tex \title{}; STATUS.md''s own ''## Project''
  heading uses an older working title (''Isocolon and comparative construal: A corpus test of rhetorical
  balance''), an internal discrepancy, not a source conflict. Full manuscript built at 24pp, clean XeLaTeX/Biber
  build, multiple polish/ship passes completed. CHANGED by ADJUDICATION 2026-07-30: stage complete ->
  draft, accepting the independent Codex pass. STATUS.md:9 does say "Full manuscript draft built and ready
  for human review", but its "Immediate Next Actions" carry substantive empirical work rather than polish:
  revise the 343-row adversative-antithesis coding rubric before full coding, code the 19 aggregate RST
  signal labels into paper-facing roles and ingest the returned JSON, add any RST Signalling Corpus comparison
  only after that crosswalk is human-coded, and decide whether to seek additional human coders. Schema
  v2 is explicit that a manuscript whose next actions include substantive empirical work is draft. Final
  venue is undecided among candidates (Language and Literature, Rhetorica, or another rhetoric journal)
  pending input from Rency Luan, a prospective (not yet confirmed) collaborator on rhetorical-theory framing
  and coding-rubric revision -- ''Confirm roles before recording them as collaborators'' in STATUS.md
  shows this is not yet formalized, so blocked_on is ''none'' rather than ''collaborator:luan''; venue
  omitted rather than guessed since it is explicitly undecided among a shortlist. Restricted LDC2015T10
  (RST Signalling Corpus) data is handled under a documented enforcement policy (DATA_POLICY.md, pre-commit
  hooks) and is kept out of reported quantitative results pending human label-crosswalk judgment.'
claim:
  argues: >-
    If writers use balanced form to present adjacent units as comparable co-members,
    measurable formal balance should cluster in the discourse relations that invite that
    presentation. In the GUM corpus with eRST annotations (17,912 adjacent relation pairs,
    301 documents, 24 genres), the comparison and coordination relations score 4.2 points
    higher on a 0-100 formal-balance scale than the non-target baseline, about 0.28
    standard deviations.
  predicts:
    - "formal balance (isocolon, parison, lexical echo) concentrates in comparison and coordination relations rather than being evenly distributed across discourse relations"
  provenance: drafted-from-abstract
  claim_updated: 2026-10-02
---

# STATUS

## Project

Isocolon and comparative construal: A corpus test of rhetorical balance.

## Stage

Full manuscript draft built and ready for human review. Public GitHub repo requested at setup.

## Trigger

Brett attended Rhetoricon at the University of Waterloo on 2026-05-29. Gini Fahnestock proposed that isocolon makes comparison more salient, pointed, explicit, or forceful. After the talk, Brett asked whether quantitative work had tested the idea. The answer seemed to be no.

## Working Claim

The project should test a production-side textual-function claim, not a reader-side causal claim:

> Formal balance is preferentially associated with comparable-set construals in production; the analysis must report isocolonic length balance and parison-like syntactic parallelism separately.

## Immediate Next Actions

- (2026-10-23, evening) Cathal's round-2 batch 1 received: 50 of 50 items, all answers valid, saved to `rater_app/responses/round2/CT_batch1_2026-10-23.tsv` (ignored by git). No analysis run; nothing hypothesis-bearing until both coders' batch 1 is in. There's no round-2 ingest script yet (`make antithesis-codes` covers round 1 only). His tracked edits to the Handel footnote and the Fahnestock paragraph are applied to `main.tex` (uncommitted) and the negation coding rule is set (both DECISIONS 2026-10-23). Reply sent to both coders 2026-10-23 (`correspondence/2026-10-23-reply-cathal-batch1.md`). `references.bib` is a regular file, not the symlink to the central bibliography; fix the layout separately.
- (2026-10-22, after the call) Calibration call held with Cathal and Rency; outcomes in `correspondence/meeting-2026-10-22/notes.md`, transcript beside it (both ignored by git), decisions in DECISIONS (2026-10-22). **Settled later the same day (DECISIONS, 2026-10-22):** the 40 codes are a pilot and won't be recoded. The next round asks new questions (type of opposition, whether presented as a contrast, where the figure sits, an overall call), mixes in blind control pairs, lets the coders choose how many batches of 50 to do, and leaves spans to a script that treats every pair alike. The grid of specifications is fixed. Brett trials the new page and adjudicates; he isn't a main coder. Cathal and Rency still need to hear all this. Agreed: unit corrections for AA157, AA189, AA197, AA215 and AA234 (reconcile with the eRST units before any rerun); "parallel" means matched syntax; strict plus broader cluster definitions; a joint *Constructions and Frames* abstract, which Brett drafts (due 2026-12-01). No citable source for Rhetoricon's definitions yet (ask Rency). Cathal will send tracked-change edits to his passages. Credit wasn't raised, so the `main.tex` push hold stands. Summary email sent 2026-10-22 (`correspondence/2026-10-22-after-call-next-round.md`), with the round-2 page link and a request for at least two batches each. Owed by Brett: the next call, best timed once both have finished batch 1 (around the week of 2 November), to check batch-1 agreement before batches 2–4, hear Rency on AA216 and AA041, and agree the C&F abstract's angle; and the abstract draft (due 1 December).
- (2026-10-23) C&F abstract now at v5 (`submission/cf-special-issue-2026/abstract-draft-2026-10-23-v5.md`, 488 words, 499 with the title, no reference list; v4 kept as fingerprinted in `PREREGISTRATION-SEAL.md`), after reading Harris (2026) and triaging a GPT Pro review (`review-gptpro-2026-10-23-triage.md`). The coded-sample analysis plan gained additions fixed before any codes are examined (DECISIONS 2026-10-23). Don't share the abstract with Cathal or Rency until their coding is done, since it states the prediction they're testing. Aim for their batches by about 22 November, so the co-authors can approve the text before 1 December. A fit note to Randy Harris (`correspondence/2026-10-23-harris-fit-query.md`) went to Cathal and Rency for comment on 2026-10-23; send it to Randy once they reply.
- (2026-10-22) C&F abstract drafted: `submission/cf-special-issue-2026/abstract-draft-2026-10-22.md` (489 words of body), with a light venue record. Brett to decide one paper or two (two proposed) and authorship, then circulate to Cathal and Rency well before 1 December. Separately, the 2026-10-21 shared discussion turns the length-adjustment fork into two estimands; add a size-only arm to the multiverse (DECISIONS 2026-10-22).
- (2026-10-22) Fake-data step done (`analysis/fake-data-2026-10-22/README.md`, not committed; no real antithesis outcomes read). The baseline-adjusted best-constituent rule passes on its composite score. The main analysis's two log-length controls leave a +0.12 to +0.23 point bias for an antithesis-like length profile. Coarse joint length bins shrink it to +0.02 to +0.05 without removing it, so flexible length adjustment is its own fork (bin width or smooth terms), for the paper's existing estimates too. The artifact's size in the real +0.4 isn't settled. One coding batch is too few to test the balance–opposition link; ask for two or more each. Corpus-wide real-data run done (`analysis/multiverse-2026-10-22/README.md`): the antithesis label stays near zero under every span rule and length adjustment, sub-unit matches and boundary corrections don't rescue it, and the broad family holds at 1.7–4.6 points. What's left to test needs the new coding round (Sealed until the round-2 coding is complete; full text in the sealed record, fingerprinted in `PREREGISTRATION-SEAL.md`.) Manuscript implication for Brett: report the antithesis interval clustered by document ([−0.65, 1.47]). Round-2 coding page published privately: https://claude.ai/artifact/Ua7BdCTcMC2cPpYyfUbzD6 (200 blind items, four batches; DECISIONS 2026-10-22). Brett trialled 11 items (storage verified) and sent the email on 2026-10-22; page now at version 5. Next: coders' batch-1 returns. Check `index` and each coder's `data/users/<id>` with ArtifactData, and ingest the copied codes. Brett's trial proved saving only for the owner. Coders' answers reach the page only if each is invited by email as Editor and the page has no public link. Follow-up asking them to check the save badge drafted (`correspondence/2026-10-22-saving-check.md`, not sent). Once they report starting, confirm that an `index` entry exists for each.
- (2026-10-22) Literature acquired for the opposition coding: Justeson and Katz (1991); Jones, Murphy, Paradis and Willners (2012, chapters 1–3 and 6); Paradis, Willners and Jones (2009); Jeffries (2010, chapters 1–2). Files in `literature/isocolon-rhetoric/`; reading note with pages and coding implications in `correspondence/meeting-2026-10-22/antonymy-sources.md` (ignored by git). Main points sealed until the round-2 coding is complete; full text in the sealed record, fingerprinted in `PREREGISTRATION-SEAL.md`. None of this is cited in `main.tex` yet; bib entries are still to add.
- (2026-10-22) The paper hasn't yet taken some lessons from the two sources it cites in section 2. Harris et al. (2018, p. 156, n. 1) call RST a theory of coherence, not rhetoric. Lawrence et al. (2017, pp. 305-6, 308) found form-detected antithesis slightly under-associated with argumentative conflict, the mirror image of section 7's result, and expect machines to judge the formal dimension of figures more reliably than people. Harris et al. treat figurehood as collocation (p. 166) and annotate the figure's own span (p. 167). Harris et al. (p. 165) may also be the citable stress-contour definition of isocolon. Quotations and pages are checked against the PDFs in `correspondence/meeting-2026-10-22/source-lessons-harris-lawrence.md` (ignored by git). Decide after the call which to write in.
- (2026-10-21) Keep the manuscript and 22 October meeting materials unchanged; retain the existing agenda. At Brett's request, deferred methodological discussion and independent checks are recorded in [statistical follow-up](analysis/followup-2026-10-21/README.md). A rank-handling defect is confirmed in some subset and genre fits, but the main 4.2-point estimate and its document-clustered interval are unchanged. After the meeting, address rank handling, the lexical-score description mismatch, and the validation figure's stale 73-versus-79 axis label before broader analysis revisions. Diagnostic outputs are separate; production scripts, data tables, figures, and the manuscript were not changed.
- (2026-10-02) Reddit text restored, pipeline rerun with a fixed `.rels` parser, and `main.tex` renumbered (see DECISIONS). A read-only Codex audit (`analysis/rerun-2026-10-02/codex-number-audit.md`) found no numerical mismatches; three wording fixes it raised are applied. Permutation p-values removed; weight sensitivity reported as ranges. Committed and pushed as `6e7e55e` (2026-10-02). The three earlier unpushed commits were rewritten first to drop `notes/rency-followup-email-2026-06-04.md`, now kept in the ignored `correspondence/`; the pre-rewrite history is on the local-only branch `backup-pre-rewrite-2026-10-02`.
- (2026-10-02) Anything that joins audits or worksheets to the scores file must now join on `(doc, unit1_toks, unit2_toks)`, not `source_row`: the scores file grew from 17,456 to 17,912 rows, so old row indexes in `outputs/audit/*` and the antithesis worksheets no longer point at the right pairs. Affects `fit_antithesis_decomposition.py`, `summarize_qualitative_validation.py`, and `build_antithesis_coding_app.py` (whose `doc` assertion will fail on rebuild). The fixed parse finds 358 `adversative-antithesis` pairs, not 343; keep the existing AA### code_ids stable and add the 15 new pairs with new ids.
- (2026-10-02) Directions email sent to Cathal Twomey, Zoya Randhawa, and Rency Luan (`correspondence/2026-10-02-antithesis-directions.md`): read the paper (sections 2 and 7) and code the 40-pair calibration batch on the coding page (https://claude.ai/artifact/1cQ9rfxGTQjfjumdKSrQ8D, public link, opens without sign-in). Returns requested by Friday 2026-10-16; save each pasted return in `rater_app/responses/antithesis/` and run `make antithesis-codes`. Cathal was invited to draft his own sentence or footnote on his inversion-figure paper for the section 2 iconicity paragraph.
- (2026-10-03) Cathal agreed to the 16 October date and asked eight definitional questions; Brett's reply (`correspondence/2026-10-03-reply-cathal-definitions.md`, sent to all three) answered them and proposed adopting Rhetoricon's definitions for the figures, with the paper's measures presented as graded approximations. Open for the post-16 October call: whether to adopt them (consequences: isocolon presented as a length-based stand-in, since stress isn't in the corpus; add a strict-parison count; restate section 7 as a claim about antithesis in parallel frames, Fahnestock's sense), and the citable source for Rhetoricon's stress-contour isocolon. Coding continues on the page as worded meanwhile.
- (2026-10-13) Possible second venue: *Constructions and Frames* special issue "Constructing Figures, Figuring Constructions: Patterns of Form and Function" (guest editors Randy Allen Harris and Bracha Nir; antithesis is among the schemes it names). Abstracts of at most 500 words to the guest editors by 2026-12-01; invited full papers of 8,000-10,000 words by May 2027; double-blind review. CFP filed in `correspondence/` (ignored). Brett asked the three on 2026-10-10 whether to send a joint abstract and whether it would be a second paper or replace the rhetoric-journal plan. Cathal favours both (current paper to a rhetoric journal, plus a C&F contribution) and a joint abstract; he is also planning his own C&F contribution on Malory's stock phrases, which doesn't overlap. Decide on the post-16 October call. Before drafting an abstract: complete a venue decision record, consult the portfolio map for construction-grammar siblings, and note that the public repo names the author, which bears on double-blind review.
- (2026-10-13) Coding rule clarified: Brett's reply to Cathal (`correspondence/2026-10-13-reply-cathal-cfp.md`, sent) says balance between the sub-units holding the contrasted terms is enough for classical antithesis. A same-day clarification (`correspondence/2026-10-13-followup-coding-rule.md`, sent) says point 5 of the 2026-10-03 email ("judge the pair as a whole") meant one answer per pair, and asks anyone who coded a pair no only because the balance sat inside the units to switch it to yes. Cathal says it makes sense. When returns arrive, check classical-antithesis "no" codes whose rubric notes say the opposition sat inside the units.
- (2026-10-19) Pre-call email sent (`correspondence/2026-10-19-pre-call-link-agenda-passage.md`): Rency asked to send the meeting link, agenda (code splits, unit boundaries, what the three questions mean, Rhetoricon definitions, C&F abstract), the drafted passage for Cathal to check, and the thesis-year question. Credit and authorship left for the call itself.
- (2026-10-22) **Credit settled:** Cathal Twomey and Rency Luan are co-authors of both papers (Brett). `main.tex` now has a three-author byline, with Cathal's affiliation still to confirm and the order to agree, and its authorial "I" is now "we". The audit is attributed to BR, and the outsider footnote is reduced to its substantive point. Brett regards co-authorship as already agreed, implicit in the collaboration, so the push hold is lifted. Before the public byline goes up, it's still worth confirming Cathal's affiliation (currently "Affiliation to be confirmed") and asking whether the order matters to either of them.
- (2026-10-15) **Don't push `main.tex` until credit for Cathal Twomey's reading is settled.** The uncommitted Interpretation paragraphs use his idea (adversative-antithesis as a relation that may or may not be figured, backed by Fahnestock 2004) and credit him only in a LaTeX comment, and the repo is public. Either he becomes a co-author, or the paragraph gets a visible acknowledgement before any push. A read-only Codex review of the change is in `analysis/review-2026-10-15-twomey-passage/` (ignored by git).
- (2026-10-15) Calibration call set for Thursday 2026-10-22 at 10:00 Toronto (15:00 Ireland); Cathal and Rency confirmed. Cathal sent a draft paragraph for the paper (`correspondence/2026-10-15-twomey-paragraph-received.md`, verbatim): Fahnestock's finding that versions of an argument can carry a figure loosely, tightly, or not at all, read as making adversative-antithesis an underlying discourse pattern that may or may not be figured, plus a long example from his own Handel work. Checked against `fahnestock2004PreservingFigure` (in references.bib, not yet cited in main.tex): accommodations sometimes improve the figure (p. 17) or add one absent from the original (p. 19), and research reports tend to avoid succinct syntactic figuration (p. 23); page numbers taken from the .md conversion's running heads, confirm against the PDF. Fits Interpretation beside "classical figures needn't appear where relation labels promise them"; frame it as why the label is a poor proxy, not as a rescue of the label, since a single-version corpus can't test it. Reply sent (`correspondence/2026-10-15-reply-all-call-and-paragraph.md`) asking Cathal for full references for his thesis and conference paper; the call is in Brett's calendar. Passage drafted in `main.tex` (uncommitted; see DECISIONS 2026-10-15): two Interpretation paragraphs citing Fahnestock 2004, and a section 2 footnote on his Semele analysis citing his thesis (new `references-local.bib`); builds clean at 25 pages. His thesis and his 2021 Handel Institute Newsletter article are filed in `literature/isocolon-rhetoric/` with .md companions; the academia.edu conference paper is login-walled and still needs a copy from him. Thesis year: MURAL says 2020, his newsletter footnote says 2021; confirm with him. Credit or authorship for the reading is still unsettled.
- (2026-10-15) Rency's calibration return received (all 40 items, coder id RL; tabs intact), saved as `rater_app/responses/antithesis/luan-2026-10-15.tsv`, and `make antithesis-codes` rerun. With two coders: classical antithesis agreed on 35 of 40 pairs, but 34 of those are shared no's; of the 6 pairs either coder called classical antithesis, they agree on one (AA216). Parallel opposition: Cathal yes on 14, Rency on 3, and the 10 pairs only Cathal called parallel include most of those he noted as having the opposition inside the units, so the whole-unit versus sub-unit question is now live for parallel opposition too (the 2026-10-13 clarification covered classical antithesis only). Rency coded AA041 and AA216 classical yes but semantic opposition no, which suggests the three questions aren't being read as nested. Both coders flagged unit boundaries that cut the figure: 8 distinct pairs between them, AA189 and AA197 by both. Rency names correctio on 4 pairs (AA077, AA113, AA192, AA329), with reference to Rhetoricon's treatment of it as a discourse move. Kappa (0.22, 0.02, 0.20) is uninformative at 40 items with so few yeses; report counts.
- (2026-10-14, later) Cathal re-coded and emailed all 40 calibration items (to Brett only). He says he had cleared his browser cache, which accounts for the first loss; the signed-out save test is still unrun but no longer needed to explain it. The email paste had turned tabs into spaces, so his return was rebuilt as `rater_app/responses/antithesis/twomey-2026-10-14.tsv` (raw paste in `raw/`; both ignored by git); judgments, tags and timestamps are exact, but figure label and rubric note are merged into rubric_note. `make antithesis-codes` has been run. Brett's reply about the lost codes went to Cathal only, so Rency and Zoya haven't had the backup warning; a reply-all drafted (`correspondence/2026-10-14-reply-all-call-and-backup.md`) re-adds them, proposes the call for Thursday 22 October (Cathal's preference) at 10:00 Toronto, and repeats the warning. Call agenda from Cathal's codes: he coded classical antithesis no on 5 of the 7 pairs he noted as having the opposition inside the units, after the 2026-10-13 clarification (3 he called loose, AA044 tagged scalar-only, AA217 without a stated reason); and on 6 pairs (AA157, AA182, AA189, AA197, AA215, AA234) he says the highlighted unit boundaries cut the figure, which bears directly on what the whole-unit measures compare.
- (2026-10-14) Cathal's codes are lost: on reopening the coding page he found it empty. Nothing had been emailed, and the page has no server-side copy, so the codes existed only in his browser's storage. The page wasn't republished after 2026-10-02, and its frame origin is stable across reloads (checked signed in), so the likely causes are a different device or browser, a private window, or cleared site data; not diagnosed further. Reply drafted (`correspondence/2026-10-14-reply-cathal-lost-codes.md`): open the page where he coded first, code afresh if it's gone (late is fine), and ask Rency and Zoya to email their codes now as a backup. Ingest keeps each coder's latest code per item, so repeat returns are safe. Next: consider republishing the page with a prominent "copy and email your codes at the end of each session" note near the answers rather than only in the collapsible how-to.
- Treat Rency's first contribution as rhetorical-theory and rubric work, not bulk coding: she wants to read antithesis/isocolon/parison theory first, especially Fahnestock, Harris, and other figure-theory sources, then help revise the coding categories.
- Use `rater_app/rst_signal_crosswalk.html` for the next `LDC2015T10` step: code the 19 aggregate signal labels into paper-facing roles, use levels, confidence, and follow-up flags, then ingest returned JSON with `make rst-signal-judgments`.
- Revise the 343-row `adversative-antithesis` coding rubric before full coding. The current categories are classical antithesis, semantic opposition, and parallel opposition, but the 2026-06-04 Rency call made clear that the rhetorical-theory pass should come first.
- Decide final venue posture with Rency's input: Language and Literature first, Rhetorica first, another rhetoric journal, or keep the paper as a rhetoric/stylistics crossover draft until external feedback.
- Next manuscript pass: decide whether the genre-varying summary needs a table or figure, or whether the prose summary is enough.
- (2026-10-22) Coders: Cathal Twomey and Rency Luan have returned the calibration batch. Plan on these two; whether to seek another coder is open. People pages: `Project-Management/people/twomey.md`, `randhawa.md`, `luan.md`. The introduction thread from before October is logged in DECISIONS (2026-10-22).
- Add any RST Signalling Corpus comparison only after the aggregate signal-label crosswalk has been human-coded. Until then, keep RST-SC as annotation context rather than manuscript evidence.

## Design Guardrails

- Unit of analysis: adjacent clause pair or colon pair.
- Target relation: comparison.
- Matched non-target relations: contrast, cause, condition, sequence, elaboration.
- Core controls: text, author or speaker where known, genre, period, clause length, connective type, syntactic frame, and general parallelism.
- Main inference: textual evidence for rhetorical function, not psychological effect.

## Session Notes

### 2026-10-02

- Brett asked for a simple judgment interface and an email giving the collaborators specific first tasks.
- Built `scripts/build_antithesis_coding_app.py` and `rater_app/antithesis_coding_template.html` -> `rater_app/antithesis_coding.html`: 40 calibration items (first 40 non-reddit rows of the randomized worksheet), each with the surrounding sentences recovered from the public GUM/GENTLE `.conllu`/`.rels` files (context found for 40/40; units highlighted for 39/40, one source tokenization mismatch). 26 reddit rows excluded as redacted. No sign-in; codes stay in the coder's browser and come back as clipboard TSV pasted into email.
- Built `scripts/ingest_antithesis_codes.py` (pairwise agreement, Fleiss' kappa, per-item disagreements, general comments) and tested it on synthetic returns in the session scratchpad. Added `make antithesis-app` / `make antithesis-codes`.
- Published the page as a private claude.ai artifact; Brett has to share it. Drafted `correspondence/2026-10-02-antithesis-directions.md` (status: draft).
- Fahnestock 2004 "Figures of Argument" and "Preserving the Figure" (Cathal's suggestions) are already in `literature/isocolon-rhetoric/` and the bib, but `main.tex` cites neither.

### 2026-06-18

- Added an offline RST-SC signal-crosswalk interface modeled on the diagnostic-validity rater app. `scripts/build_rst_signal_judgment_app.py` reads only aggregate TSVs and writes `rater_app/rst_signal_crosswalk.html` plus `rater_app/rst_signal_crosswalk_items.tsv`; the app asks human coders to map 19 aggregate slot-4 labels to paper-facing roles, use levels, confidence, and follow-up flags. Downloaded JSON responses go in ignored `rater_app/responses/` and can be merged locally with `scripts/ingest_rst_signal_judgments.py`.

### 2026-06-17

- Shipped `5d9fa4a` with the aggregate RST-SC summary and offline signal-crosswalk app, then shipped `df57928` updating the manuscript and rebuilt PDF so RST-SC is described as locally available under restricted license but outside the reported quantitative results until human label-crosswalk judgment is complete.
- Recorded the U of T LDC General License as a project policy: UofT-only access, non-commercial research/education use, citation/acknowledgment required, and no external distribution, web posting, third-party platform ingestion, AI-chatbot ingestion, commercial use, or internship/co-op/professional-context use.
- Created and reviewed `.agent/ldc-enforcement-plan.md` in Roughdraft, then implemented enforcement: `DATA_POLICY.md`, `scripts/check_restricted_data.py`, `.githooks/pre-commit`, `make policy-check`, `make install-hooks`, `.gitignore` quarantine paths, and synchronized restricted-data instructions in `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md`.
- Installed the local pre-commit hook. Verification passed: `python3 -m py_compile scripts/check_restricted_data.py`, `make policy-check`, staged-file scan, installed hook run, and a synthetic LDC-marker probe that the scanner blocked and then removed.
- Initially confirmed `LDC2015T10` was not visible in the SharePoint folder despite Nick Field's email; Brett then obtained `/Users/brettreynolds/Downloads/RST_Signalling_Corpus_LDC2015T10.tgz`.
- Moved and extracted `RST_Signalling_Corpus_LDC2015T10.tgz` to `/Users/brettreynolds/RestrictedCorpora/LDC/LDC2015T10/` with private permissions. Inspected only the archive path, size, and top-level directory names; no corpus text was printed or sent to an AI tool.
- Inspected only filenames, sizes, and archive top-level names from the earlier downloaded OneDrive folders. Moved the potentially relevant English-side set (`LDC99T42`, `LDC2015T08`, and the WSJ mapping archive) out of Downloads to `/Users/brettreynolds/RestrictedCorpora/LDC/OneDrive_1_2026-06-17` with private permissions. Left the Chinese Treebank downloads in `Downloads/OneDrive_2_2026-06-17` because they are probably not relevant unless the project deliberately adds a Mandarin comparison.
- Added `scripts/inspect_rst_signalling.py`, a schema-tolerant aggregate inventory script for `LDC2015T10`. It resolves `RST_SC_ROOT`, `LDC_ROOT`, or ignored `.ldc-root`, reads local XML annotations, and writes only aggregate counts: manifest, file inventory, XML tag/attribute counts, feature-vector lengths, feature-slot label counts, schema counts, and candidate formal-signal summaries.
- Ran the RST-SC inventory locally. Outputs are ignored under `data/derived/` and include no raw text or row-level records. The full annotation split has 385 text files and 772 XML files; the train/test splits have 347/38 text files and 696/78 XML files. Candidate aggregate labels include syntactic-family signals and `parallel_syntactic_constructions`, but these are only candidates for human/Rency interpretation.
- Decided not to use a local LLM for this stage. A local model would avoid some third-party-ingestion problems only if fully offline and non-logging, but deterministic Python plus human judgment is enough for the current work.
- Added `scripts/summarize_rst_signalling.py`, which reads only aggregate RST-SC inventory TSVs and writes aggregate summary TSVs plus `notes/rst-signalling-aggregate-summary.md`. The full split summary gives 29,300 annotation-feature vectors; candidate bridge memberships are lexical echo 9,588 (34.58% of slot-4 labels), parison-like syntactic parallelism 558 (2.01%), comparison reference 183 (0.66%), and semantic opposition 37 (0.13%). Counts are non-disjoint label memberships, not automatic isocolon judgments.
- Cross-checked the DiD methods-paper guardrails for relevance. Apply them here only as methodological hygiene: name the target quantity, separate linguistic/measurement/aggregation units, assign each textual feature one job, treat composition and measurement as possible artifacts, and pre-specify what would downgrade a claim. Do not import DiD's causal shock/counterfactual machinery.
- Added an ignored local `.ldc-root` pointer to `/Users/brettreynolds/RestrictedCorpora/LDC`; no restricted LDC data or symlink was moved into the project repo.

### 2026-06-04

- Brett met with Rency Luan from 08:59 to 09:18 about the isocolon paper. Rency said the project looks interesting and that there is "lots of room for rhetorical interpretation."
- Rency's proposed first move is to read the rhetorical-theory literature on antithesis, isocolon, and parison, including Harris and Fahnestock, before settling the coding categories. This supports treating the next step as rubric refinement rather than immediate full-batch coding.
- Brett clarified that the planned "coding" means row-level rhetorical judgment rather than programming. Rency is open to LLM use but hasn't previously used LLMs much and isn't a programmer. She has prior corpus experience with AntConc, DocuScope, and COCA.
- Rency is checking with Waterloo administrators about access to the RST Signalling Corpus (`LDC2015T10`); Waterloo apparently doesn't currently have LDC membership set up. Brett is still waiting on the U of T library route.
- Rency may invite two additional people: Cathal in Ireland, described as strong on rhetorical figures, isocolon, and parison, and Zoya, who works on construction grammar and figures. Rency will contact them directly and cc Brett if appropriate.
- Timeline is flexible. Rency's dissertation is her summer priority, with this project as a secondary summer project and potentially more active in the fall. She also offered to scope possible rhetoric venues.
- Added two missing RST/signalling PDFs to the shared literature folder: `das_2019_nuclearity_rst_signals_coherence_relations.pdf` and `zeldes_liu_2020_neural_discourse_relation_signal_detection.pdf`. The folder already contained Das and Taboada 2019, Liu 2019, Taboada and Das 2013, and the two core Das and Taboada 2018 signalling papers.

### 2026-06-01

- Brett sent Rency Luan a follow-up collaboration email after meeting her at Rhetoricon on 2026-05-29. The invitation frames the project as statistically far along but rhetorically open, with a possible collaboration focused on the antithesis distinction, the ~343 `adversative-antithesis` cases, and the figure-theory and interpretation sections.
- Added a durable PM people page for Rency at `Project-Management/people/luan.md`, including contact, open thread, possible collaboration scope, and tone/context notes.
- Rency replied positively the same morning. She said the project sounds intriguing, called `adversative-antithesis` curious, and asked to read a draft before a call.
- Brett sent the draft, noted that self-deprecating footnotes would obviously be removed if she joined as co-author, asked whether she has access to the RST Signalling Corpus (`LDC2015T10`), and said he is free basically all day Thursday 2026-06-04.

### 2026-05-30

- Scaffolded the project from the house-style LaTeX template.
- Added buildable seed manuscript with the corpus-distributional claim separated from the reader-response claim.
- Added notes, data, scripts, and output scaffolding.
- Added verified Fahnestock bibliography anchors.
- Added CC BY 4.0 license.
- Built the initial GUM/eRST analysis pipeline, fake-data simulation, scoring sensitivity checks, and qualitative audit batches.
- Completed primary human validation for the first 80 audit rows and targeted adjudication for batch 3 disagreement rows.
- Added 17 open PDFs to the shared literature folder under `literature/isocolon-rhetoric/`.
- Added verified bibliography entries for rhetorical-figure theory, computational figure detection, RST/eRST, RST-SC, PDTB, and advertising-rhetoric precedents.
- Wrote `notes/literature-acquisition.md`, `notes/library-request-list.md`, and `notes/literature-working-map.md`.
- Ingested Brett's library downloads for Fahnestock 1999, Fahnestock 2011, Fahnestock 2004 "Preserving the Figure," Harris & Di Marco 2017, Harris et al. 2018, and the two Das & Taboada 2018 signalling articles.
- Folded the literature frame and current empirical results into `main.tex`: form-function figure theory, false-positive/ranking problem, GUM/eRST corpus basis, validation, preliminary effects, and restrained interpretation.
- Added compact validation and relation-effect tables to `main.tex`, backed by the derived TSVs.
- Added the exact isocolonicity scoring formula and adjusted-effect model specification to `main.tex`.
- Reframed the manuscript to report formal balance, isocolonic length balance, parison-like syntactic parallelism, and lexical echo separately; updated the title, abstract, methods, results table, interpretation, and conclusion.
- Added document-clustered robustness checks, a no-length-controls length-balance model, joint-only and adversative-only matched comparisons, and a regenerated robustness script.
- Added a qualitative-audit summary table, illustrative audit examples, a data/code availability section, and a verified ACL proceedings citation for Kühn and Mitrović's FigLang challenge paper.
- Revised the length-balance analysis after reviewer feedback: the isocolon component now uses mean-length control without maximum-length control, AUC validation reports approximate intervals, score-weight sensitivity is summarized, and a full 343-row adversative-antithesis decomposition worksheet plus analysis runner have been generated.
- Added data-audit robustness checks: GUM-only, continuous-spans-only, leave-one-genre influence checks, permutation movable-row counts, and explicit English-only language scope. Main patterns remain stable.
- Rebuilt `main.pdf` with `make` using XeLaTeX/Biber. Citations resolve; no overfull boxes remain. The only remaining LaTeX warnings are standing preamble warnings from `fancyhdr` and `microtype`.

### 2026-05-31 (evening easification pass)

Easification pass on `main.tex` for a Language and Literature (stylistics, non-statistical) audience. Constraints from Brett: "easify, not shorten" and "no punchy/aphoristic writing." All statistics unchanged; build clean (XeLaTeX + Biber, 0 undefined refs).

- Split "Corpus and measurement" into four subsections; added a worked balance-formula example (8 vs 10 words = 0.8) and inline glosses for edit similarity, Jaccard, lemma, content words, and flat-sequence-vs-parse-tree.
- Validation: AUC explained via the draw-two-pairs picture; precision/recall/lift walked through one shared top-5% slice with a worked example each.
- Added a plain-language Length-vs-Isocolon paragraph at the relation-effects table (why two columns both say "length").
- Robustness: each check reframed as "one explanation removed"; the permutation test rewritten as a step-by-step walkthrough.
- Whole-paper sweep for pseudo-glossing (jargon defined by jargon, house-style filler verbs). Fixed: empirical-Bayes "borrow strength", the inert between-genre SD, the 0.28-SD anchor, logged/standardized length terms, and `captures`/`reflects` filler verbs. Replaced the circular "4.1 points = about four points higher" with a 19-point repetition-control yardstick.
- Removed the `\clearpage` before Conclusion so it flows after Interpretation; left the appendix and acknowledgements clearpages in place.

The pass left several open judgment calls, most importantly final venue posture and whether the genre-varying summary needs a table/figure. These are now tracked under Immediate Next Actions rather than as shipping blockers.

### 2026-05-31 late-stage editorial pass

- Applied the late-stage editorial/reviewer pass to `main.tex` for a rhetoric/stylistics crossover reader while leaving the final venue choice open against the earlier Language and Literature target.
- Removed the pending RST Signalling Corpus note from the abstract; it remains in the body/data statement as later triangulation.
- Clarified Table 2 unit boundaries with `\(\parallel\)`, moved qualitative-audit illustrations into displayed examples, and cut the extra antithesis humour footnote.
- Verified local eRST `syn-prl` signals in the raw `.rs4` files and revised the validation wording: `syn-prl` is treated as a proxy for relation-level syntactic parallelism, not an exact cross-unit alignment test.
- Added a discontinuous-span length note: length counts assigned unit tokens, not full interval width.
- Reframed the 343-row adversative-antithesis decomposition as targeted follow-up rather than an unreported current result.
- Added clean page breaks/running heads for Conclusion, Acknowledgements, and appendices.
- Added the validation-enrichment figure and updated the figure-generation script so manuscript figures can be regenerated.
- House-style check passes. `make` builds `main.pdf` cleanly at 24 pages; the only remaining log warning is the standing microtype footnote patch warning.

### 2026-05-31 ship tidy

- Tidied `main.tex`: split two overlong paragraphs, smoothed the conclusion robustness paragraph, and made the AI acknowledgement generic to avoid stale model-version names.
- Re-ran the house-style linter and full XeLaTeX/Biber build; no style violations, undefined references, citation warnings, or overfull boxes remain.
