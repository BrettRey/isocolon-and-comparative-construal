"""Checks for the WordNet flag in score_terms.py, on toy lemmas only (no corpus text, no codes).

Run (WordNet needs nltk):
  uv run --no-project --with nltk==3.10.4 python3 analysis/coded-sample-2026-11-26/test_score_terms.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_terms as st  # noqa: E402

if st.WN is None:
    sys.exit(f"skipped: WordNet unavailable ({st.WN_META['error']})")

hit = [  # direct antonyms in WordNet 3.0
    ([("hot", "ADJ")], [("cold", "ADJ")]),
    ([("win", "VERB")], [("lose", "VERB")]),
    ([("man", "NOUN")], [("woman", "NOUN")]),
    ([("early", "ADV")], [("late", "ADV")]),
    ([("wet", "ADJ")], [("dry", "ADJ")]),
    ([("the", "DET"), ("cold", "ADJ"), ("night", "NOUN")], [("hot", "ADJ"), ("day", "NOUN")]),  # any pair
]
miss = [
    ([("see", "VERB")], [("see", "VERB")]),                   # negation pair: same lemma
    ([("not", "PART"), ("see", "VERB")], [("see", "VERB")]),  # the negator isn't a content word
    ([("rather", "ADV")], [("instead", "ADV")]),
    ([("hot", "DET")], [("cold", "DET")]),                    # no WordNet part of speech for DET
    ([], [("cold", "ADJ")]),
]
for a, b in hit:
    assert st.wn_flag(a, b)["flag"] == 1, (a, b, st.wn_hits(a, b))
for a, b in miss:
    assert st.wn_flag(a, b)["flag"] == 0, (a, b, st.wn_hits(a, b))
assert st.wn_hits([("hot", "ADJ"), ("cold", "ADJ")], [("cold", "ADJ"), ("hot", "ADJ")]) == ["cold/hot", "hot/cold"]
print(f"ok: {len(hit)} hits, {len(miss)} misses; nltk {st.WN_META['nltk']}, WordNet {st.WN_META['wordnet']}")
