# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an academic research paper titled "Isocolon and Comparative Construal" by Brett Reynolds.

## Build System

This LaTeX project requires **XeLaTeX** (not pdfLaTeX) due to the Charis SIL font requirement.

**Avoid LuaLaTeX** – it tends to run words together in the underlying PDF text layer, breaking copy-paste and accessibility.

### Compilation Commands

```bash
# Full build sequence
xelatex isocolon-and-comparative-construal.tex
biber isocolon-and-comparative-construal
xelatex isocolon-and-comparative-construal.tex
xelatex isocolon-and-comparative-construal.tex

# Or use automated build
make              # Full build
make quick        # Single pass
make clean        # Clean artifacts
```

The multiple runs are necessary to resolve all cross-references and citations.

## File Structure

```
Isocolon_and_Comparative_Construal/
├── isocolon-and-comparative-construal.tex  # Manuscript (never main.tex: canon meaningful-file-names-not-main)
├── references.bib            # Bibliography
├── .house-style/             # House style snapshot
│   ├── preamble.tex         # LaTeX preamble
│   └── style-rules.yaml     # Style conventions
├── Makefile                  # Build automation
├── CLAUDE.md                 # This file
├── AGENTS.md                 # Synced with this file
└── GEMINI.md                 # Synced with this file
```

## House Style

This project uses Brett Reynolds house style (see `.house-style/style-rules.yaml`).

### Key LaTeX Conventions

**Terms, Mentions, Quotations:**
- Use `\term{}` for terms/concepts (small caps): `\term{definiteness}`
- Use `\mention{}` for mentions/forms (italics): `\mention{the}`
- Use `\olang{}` for object language (italics): `\olang{der Hund}`
- Use `\enquote{}` for quotations: `\enquote{actual quote}`
- Never use raw quotes for mention

**Cross-linguistic Notation:**
- Cross-linguistic: `\textsc{subject}\crossmark`
- Language-specific: `\textsc{subject}\textsubscript{eng}`

**Dashes:**
- Parenthetical: `foo~-- bar~-- baz` (en dash with spaces)
- Ranges: `2001--2025` (en dash, no spaces)
- Compounds: `corpus-based` (hyphen)

**Citations:**
- Parenthetical: `\citep{key}`
- Textual: `\textcite{key}`

**Citations and BibTeX (LAW):**
- Citations and BibTeX entries must NEVER be placeholders
- Citations must NEVER be generated from training data
- LLMs MUST browse the web to find DOIs and verify bibliographic data
- Every citation must be confirmed against an authoritative source
- If you cannot verify a citation, say so. Do not guess. Do not fabricate.

### Restricted LDC Data

Linguistic Data Consortium materials available through the University of
Toronto are UofT-only and may be used only for non-commercial research or
education. Raw LDC data, row-level text exports, prompts containing LDC text,
and AI outputs quoting LDC text must not be committed, uploaded, pasted into
AI tools, or shared with non-UofT parties.

Do not paste, upload, summarize, transform, or analyze raw LDC data with AI
tools. If analysis requires LDC material, use local scripts run by an
authorized UofT user and pass only aggregate, non-reconstructive results or
explicitly publication-cleared excerpts to agents. Run `make policy-check`
before committing or sending project files to any AI tool.

### Writing Style

**Preferred:**
- Use contractions (don't, won't)
- Keep paragraphs ~60 words, max 100
- Direct verbs and short clauses
- Concrete before abstract

**Avoid:**
- Throat-clearers: "It is important to note that..."
- `\paragraph{}` headings (use topic sentences)
- Bold labels in prose
- Hackneyed adverbs: moreover, furthermore

**Document Structure:**
- Use `\section{}` and `\subsection{}` only
- Avoid bullet points for arguments (use prose)

**Explanation-Level Discipline:**
- Define the target behavior, judgment, category, model output, or social fact before proposing mechanisms.
- Mark the explanatory level: behavioral, algorithmic, social-practical, corpus-distributional, model-internal, neural/biological, institutional, or normative.
- Avoid filler verbs (`underlies`, `involves`, `regulates`, `drives`, `encodes`, `represents`) unless the mechanism, test, or level-specific meaning is explicit.
- Avoid mereological slippage: neurons do not understand, embeddings do not mean, fields do not decide, grammars do not judge.
- Treat internal maps (connectomes, activations, vector spaces, corpus inventories) as resources for testing hypotheses, not as explanations by themselves.
- Use ordinal markers: "first," "second," "third"

**Examples (gb4e):**
```latex
\ea\label{ex:example}
\textit{Example sentence.}
\z
```

## Common Tasks

**Adding References:**
1. Add entry to `references.bib`
2. Protect capitals: `title = {The {Cambridge} Grammar...}`
3. Use `\textcite{key}` or `\citep{key}`

**Building:**
```bash
make              # Full build
make quick        # Fast build
make clean        # Clean up
```

**Git Workflow:**
- Pre-commit hook keeps CLAUDE.md, AGENTS.md, GEMINI.md synced
- Commit often with meaningful messages
- Build before committing to ensure no LaTeX errors

## Multi-Agent Dispatch (MANDATORY)

**Before dispatching multiple agents, ALWAYS ask Brett which model(s) to use
and whether redundant outputs are wanted.**

The invocations are deliberately not copied here. They live in
`../../../.claude/rules/multi-model-dispatch.md`
and change faster than a copy can track. This section used to carry them,
and every copy in the portfolio was still routing agents to the deprecated
Gemini CLI and passing codex its prompt through a flag that selects a
config profile, months after both were superseded. In a Claude Code
session opened anywhere inside the portfolio the portfolio rules load
automatically, and you do not need to read them by hand.

See portfolio `CLAUDE.md` or `HPC book/.agent/workflows/multi-agent-review.md` for full patterns.
