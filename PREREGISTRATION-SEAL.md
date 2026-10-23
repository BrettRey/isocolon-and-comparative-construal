# Preregistration seal
<!-- SUMMARY: SHA-256 fingerprints of the round-2 predictions and analysis plan, held back while the coders work blind · status: sealed · updated: 2026-10-23 -->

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

Check with `shasum -a 256 sealed/*` once the files are published. The unredacted history is also kept, unpushed, as commit `3fad9f23c379f6c14faba80494b46eb2e19fb658` (parent `68f652e`) on the local branch `sealed-2026-10-23`; it will be pushed when the seal is lifted.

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
