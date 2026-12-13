# Preregistration seal
<!-- SUMMARY: SHA-256 fingerprints of the round-2 predictions and analysis plan, held back while the coders worked blind; seal lifted 2026-12-13 · status: lifted; 7 of 9 copies match their fingerprints, 2 carry disclosed cuts · updated: 2026-12-13 -->

The round-2 coding study (two rhetoricians coding antithesis-labelled pairs and controls on the round-2 coding page) tests a prediction about which oppositions go with balanced form. The prediction and the analysis plan built on it were fixed on 2026-10-23, before any round-2 codes from the two coders were examined. The coders work blind to the prediction, and this repository is public, so the passages that state it are held back until their coding is complete. They'll then be published unchanged, and anyone can check them against the fingerprints below.

## Sealed files

| File (held in the ignored `sealed/` folder) | SHA-256 |
|---|---|
| `DECISIONS.md` as of the seal (13 entries replaced by pointers in the public copy) | `07beca639e22f6bf417986e4b75f3f65cc3cdc4e71f1b4bbdb77c049476fecf4` |
| `STATUS.md` as of the seal (two passages) | `69b05e30ef9f2359f43c18bfa51c45bd24978a5c8f8628811c70df7195d8921c` |
| `analysis/fake-data-2026-10-22/README.md` (check (b) and its rerun) | `b759d5b862cbec1306774b2f40a40ed9421eb530f71bd29ac5561de0eb557398` |
| `analysis/multiverse-2026-10-22/README.md` (point 5; two lines in the chiastic section) | `8bdeaac4dd19f6881abd341340b241f34ee5e3438d1268291d71c2229d40a7c2` |
| `analysis/fake-data-2026-10-22/sim_coding.R` | `87702ffe429355aa51e28938651e32947d99e0d93fca00da9d381dd12feebbb2` |
| `analysis/fake-data-2026-10-22/sim_coding_v4.R` | `317a0d46e3bd79255b66a691bb1a5ee595246ea771bc6eafd7bea67880f828eb` |
| `analysis/fake-data-2026-10-22/results/coding_summary.tsv` | `caa3fab727ec02cb05c65093c19e741f34ddde41bab2a954f5c5ff0e382d945a` |
| `analysis/fake-data-2026-10-22/results/coding_v4_summary.tsv` | `7aee13b962516a1738d915dff5e9b2a106238a8cabad27f6f643eb8f0fe452d3` |
| *Constructions and Frames* abstract draft v4 (`abstract-draft-2026-10-23-v4.md`) | `efeabfb9442c5ea90ac6f8a8c88edbdf00c7757b6949c98c240ee2a4281f3878` |

Check the published copies with `shasum -a 256 prereg/sealed-2026-10-23/*`. The unredacted history is also kept, unpushed, as commit `3fad9f23c379f6c14faba80494b46eb2e19fb658` (parent `68f652e`) on the local branch `sealed-2026-10-23`; it stays unpushed (see "Seal lifted" below).

## Not sealed

The coding page's questions and options (`rater_app/`), which the coders already see; the bibliography; and every analysis that doesn't depend on the coded sample.

## Lifting the seal

When both coders have finished:

1. **Restore the passages in place, don't copy files over.** `DECISIONS.md`, `STATUS.md` and the two READMEs keep growing after the seal, so copying the sealed versions back would erase later entries. Replace each pointer ("[Sealed until the round-2 coding is complete ...]") in the current file with the matching text from the sealed copy.
2. **Publish the sealed copies unchanged** in a folder of their own (for example `prereg/sealed-2026-10-23/`), so anyone can check them against the fingerprints above. They're the evidence; the restored passages are for reading.
3. **The held-back scripts and summaries** (`sim_coding.R`, `sim_coding_v4.R` and their summaries) haven't changed in place: remove their lines from `.gitignore` and commit them. Check their fingerprints first.
4. Optionally push the branch `sealed-2026-10-23` as a second record. Don't merge it into `main`.
5. Record the lift in `DECISIONS.md`.

Until then, don't push the branch `sealed-2026-10-23` or run `git push --all`.

## Seal lifted (2026-12-13)

Lifted at Brett's request ("lift the prereg seal") by Claude Code (claude-opus-5-5). Both coders had finished by 22 November, and their codes were joined with labels and scores on 28 November. The fingerprints above have been public since commit `e920f15` (2026-10-23).

- **Verified:** all nine files in `sealed/` match the fingerprints above.
- **Restored in place:** the 13 `DECISIONS.md` entries, the two `STATUS.md` passages, and the passages in the two READMEs. That includes the redactions that had no pointer: the word "Antonymy" in `STATUS.md`, "not antonyms," in the multiverse README's chiastic section, and the heading of the fake-data README's check (b) rerun. After the restore, the fake-data README, unchanged since the seal, matches its fingerprint again. `DECISIONS.md` and the multiverse README differ from their sealed copies only by text added after the seal (and, in `DECISIONS.md`, the departure below). The two restored `STATUS.md` bullets match the sealed copy word for word; other parts of `STATUS.md` have been edited since the seal.
- **One departure:** the restored 2026-10-23 entry on Harris (2026) omits a phrase naming where the PDF came from, under the portfolio's rule keeping PDF acquisition routes out of public Git material.
- **Copies for checking:** all nine sealed files are in `prereg/sealed-2026-10-23/`. Seven are unchanged and match their fingerprints: `STATUS.md`, both READMEs, both scripts and both summaries. Two have cuts, made at Brett's decision, so they don't match:
  - `DECISIONS.md`: the same phrase about the PDF's source, cut from one parenthesis.
  - `abstract-draft-2026-10-23-v4.md`: three sentences cut from the internal status note above the abstract, about circulating the draft while the coders worked. The abstract itself is unchanged.
- **Originals:** the unedited originals of both files stay in the ignored `sealed/` folder. They can be shown privately, for example to an editor, to check against the fingerprints.
- **Held-back scripts and summaries:** `sim_coding.R`, `sim_coding_v4.R`, their two summaries and `results/sim_coding_manifest.json` are no longer ignored. Their fingerprints were checked in place first. The run logs stay ignored under the repository's `*.log` rule.
- **The branch `sealed-2026-10-23`** isn't pushed, because its commit `3fad9f2` has the same phrase. Don't push it or run `git push --all` while that's so.
