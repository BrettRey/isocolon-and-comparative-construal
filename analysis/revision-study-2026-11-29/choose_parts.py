"""Choose the dump parts: the 989 history parts in page-id order, cut into 24 strata of consecutive
parts, one drawn at random from each (seed 20261129). Writes parts.tsv (index, file, sha1)."""
import random, re
rows = []
for line in open("enwiki-20261101-sha1sums.txt"):
    sha, name = line.split()
    m = re.match(r"enwiki-20261101-pages-meta-history(\d+)\.xml-p(\d+)p(\d+)\.bz2$", name)
    if m:
        rows.append((int(m.group(2)), name, sha))
rows.sort()
N, K = len(rows), 24
rng = random.Random(20261129)
bounds = [round(i * N / K) for i in range(K + 1)]
chosen = [rows[rng.randrange(bounds[i], bounds[i + 1])] for i in range(K)]
with open("parts.tsv", "w") as f:
    f.write("task\tfile\tsha1\n")
    for t, (_, name, sha) in enumerate(chosen):
        f.write(f"{t}\t{name}\t{sha}\n")
print(N, "parts;", K, "chosen"); print(open("parts.tsv").read())
