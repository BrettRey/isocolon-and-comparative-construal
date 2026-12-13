#!/bin/bash
#SBATCH --account=def-brettrey_cpu
#SBATCH --job-name=revstudy-s1
#SBATCH --array=0-23%8
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=10:00:00
#SBATCH --output=/scratch/brettrey/isocolon-revision-study/logs/s1-%A_%a.log
# Stage 1 of the revision study (README.md): download one dump part, check its SHA-1, extract rewordings.
set -euo pipefail
BASE=/scratch/brettrey/isocolon-revision-study
MIRROR=https://ftp.acc.umu.se/mirror/wikimedia.org/dumps/enwiki/20261101
read -r TASK FILE SHA < <(awk -F'\t' -v t="$SLURM_ARRAY_TASK_ID" 'NR > 1 && $1 == t' $BASE/code/parts.tsv)
OUT=$BASE/out/part-$(printf %02d "$TASK")
[ -s "$OUT.stage1.json" ] && { echo "done already"; exit 0; }
module load python/3.12 >/dev/null 2>&1
cd "$SLURM_TMPDIR"
for try in 1 2 3; do
  curl -sS -f -L --retry 3 -o "$FILE" "$MIRROR/$FILE" && echo "$SHA  $FILE" | sha1sum -c --quiet && break
  echo "download or checksum failed (try $try)"; rm -f "$FILE"; sleep 60
done
[ -s "$FILE" ] || exit 1
python3 $BASE/code/stage1_extract.py "$FILE" "$OUT.jsonl.gz" 34200
rm -f "$FILE"
