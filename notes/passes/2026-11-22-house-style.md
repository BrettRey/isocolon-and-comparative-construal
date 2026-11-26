# House-style pass, 2026-11-22
<!-- SUMMARY: findings of the house-style pass on main.tex · status: findings reported; two mechanical fixes proposed and awaiting Brett's word; three items deferred · updated: 2026-11-22 -->

Run at Brett's instruction, because the ship gate requires it. The `check-style` skill ran the portfolio's `check-style.py` on `main.tex` and made no edits; Claude Code (claude-fable-5-2) then checked each flag against the file, and checked by hand what the checker can't see.

## Clean

- No em-dashes.
- No `\parencite` or `\autocite`; no `\citep` inside a parenthesis that's already open.
- No straight or backtick quotes, no `\textbf`, no `\paragraph`, no bullet lists in prose.
- No "moreover", "furthermore" or throat-clearing openers.
- No brackets inside italics. The one `\textit{}` is the title of a work (*Semele*, line 144).
- Sentence length: 455 sentences, median 16 words, middle half 10 to 21.

## Two mechanical fixes proposed

1. Line 94, "It is reserved for a separate aggregate label-crosswalk pass" to "It's reserved ..." (the house preference for contractions). Lines 496 and 847 also have uncontracted forms, but they're quoted corpus examples and stay.
2. Line 1243, `\newpage` before `\printbibliography` to `\clearpage`, which the house convention asks for so that any pending float is placed before the reference list.

## Deferred: not mechanical, for Brett and the co-authors

- **No keywords.** The manuscript has no keywords line and no `pdfkeywords`. The house convention expects both, in step with each other. Which keywords is a decision for the three authors.
- **AI disclosure.** The acknowledgements carry a general statement about generative-AI assistance (lines 1035 to 1037). The house default since July is a disclosure on the first page, after the abstract and keywords, through `\aidisclosure{...}` naming the models used. Moving it needs the list of models and the three authors' agreement on the wording.
- **Three paragraphs over 100 words**, against the house maximum: at lines 139 (about 170 words, counting a footnote), 530 (about 107) and 774 (about 115). Splitting them changes the prose, and the one at line 139 is in the passage Cathal edited.
- **Paragraph openers.** The checker counts 16 paragraphs opening "The X is Y" and 14 opening on the object under discussion. That belongs to the paragraph-opening audit, a prose pass that is still blocked until the content passes are done.

## Not a problem

- `\path{get_text.py}` (line 1026): the underscore is correct inside `\path`.
- Three "false range" flags (lines 166, 315, 398) are a section heading, a contrast and a table caption.

## Housekeeping

- This project's `.house-style/` snapshot has only `preamble.tex` and `style-rules.yaml`; the checker and the style guide were run from the portfolio copy.
