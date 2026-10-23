"""Tests for term_spans.py on calibration-round antithesis pairs (terms chosen by Claude,
not by the coders; no round-2 codes are read). Run: python3 test_term_spans.py"""
from term_spans import score_item, tokenize_term

CASES = [
    # doc, unit1, unit2, term1, term2, expected clause 1, expected clause 2
    ("GUM_letter_trade", "174-182", "183-189", "major negotiations", "minor adjustments",
     "This authority is not intended for major negotiations", "to permit minor adjustments"),
    ("GUM_bio_theodorus", "563-569", "570-576", "Petronios", "Theodorus", None, None),
    ("GUM_essay_ghost", "1348-1354", "1355-1358", "cause", "resolve",
     "these trends do n’t cause more problems", "they resolve"),
    ("GUM_textbook_spacetime", "717-733", "734-743", "A white dwarf", "a red giant", None, None),
    ("GUM_court_equality", "805-819", "820-829", "urban kids", "the smaller, smaller areas", None, None),
    ("GUM_fiction_oversite", "647-658", "659-665", "dreamed of dogs", "don't dream about Renata", None, None),
]

assert tokenize_term("don't dream") == ["do", "n't", "dream"]
assert tokenize_term("One’s own culture") == ["one", "'s", "own", "culture"]
assert tokenize_term("the smaller, smaller areas") == ["the", "smaller", "smaller", "areas"]

fails = 0
for doc, u1, u2, t1, t2, c1, c2 in CASES:
    r = score_item(doc, u1, u2, t1, t2)
    print(f"{doc}: {t1!r} / {t2!r}  match {r['match_1']}, {r['match_2']}  flags [{r['flags']}]")
    for lvl in ("phrase", "clause"):
        if f"{lvl}_composite" in r:
            print(f"   {lvl:6} {r[lvl + '_composite']:.3f}  | {r[lvl + '_1_text']}  ||  {r[lvl + '_2_text']}")
    print(f"   unit   {r['unit_composite']:.3f}")
    ok = r["match_1"] != "unmatched" and r["match_2"] != "unmatched"
    if c1 is not None:
        ok &= r["clause_1_text"] == c1 and r["clause_2_text"] == c2
    if not ok:
        fails += 1
        print("   FAIL")

r = score_item("GUM_bio_theodorus", "563-569", "570-576", "Petronious", "Theodorus")
print("misspelling:", r["match_1"]); fails += not r["match_1"].startswith("fuzzy")
r = score_item("GUM_bio_theodorus", "563-569", "570-576", "nothing like this", "Theodorus")
print("absent term:", r["match_1"], r["flags"]); fails += r["flags"] != "unmatched"
print("FAILURES:", fails)
