# Relation atlas: plain vs document-clustered intervals
<!-- SUMMARY: atlas intervals recomputed with document clustering; no manuscript conclusion changes · status: done, exploratory · updated: 2026-10-23 -->

Prompted by a side-agent note: abstract v4 reports antithesis with a document-clustered interval (+0.4, −0.7 to 1.5), while `data/derived/observed_relation_effect_atlas.tsv` (from `scripts/relation_effect_atlas.py`) uses plain least-squares intervals (−0.5 to 1.3). The manuscript already says its tables report document-clustered intervals (`main.tex` 549-551), and its headline intervals are clustered.

`clustered_atlas.py` refits the atlas exactly (same data, controls, document fixed effects, labels with n ≥ 75) and adds CR1 document-clustered standard errors (301 documents). Output: `clustered_atlas.tsv`. Production files and the manuscript are untouched.

- 30 labels × 4 outcomes = 120 estimates. Median ratio of clustered to plain standard error is 1.01 (range 0.44-4.75).
- Only 3 of 120 change on whether the interval crosses zero, all on the lexical subscore and all labels the manuscript doesn't discuss (causal-result, explanation-evidence, mode-means). In each, the clustered interval is narrower and excludes zero.
- The manuscript's labels keep their conclusions on the composite: antithesis +0.41 (plain −0.52 to 1.34; clustered −0.65 to 1.47), concession −1.38 (−2.04 to −0.73 clustered), contrast +2.42 (1.33 to 3.52), disjunction +4.72 (2.85 to 6.58), list +4.42 (3.74 to 5.11), repetition +18.95 (16.21 to 21.68).
