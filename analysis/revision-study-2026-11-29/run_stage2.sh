#!/bin/bash
#SBATCH --account=def-brettrey_gpu
#SBATCH --job-name=revstudy-s2
#SBATCH --array=0-23%4
#SBATCH --gpus=nvidia_h100_80gb_hbm3_1g.10gb:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=05:00:00
#SBATCH --output=/scratch/brettrey/isocolon-revision-study/logs/s2-%A_%a.log
# Stage 2 of the revision study (README.md): parse, find units, match, score. Runs after stage 1 (aftercorr).
set -euo pipefail
BASE=/scratch/brettrey/isocolon-revision-study
OUT=$BASE/out/part-$(printf %02d "$SLURM_ARRAY_TASK_ID")
[ -s "$OUT.stage2.json" ] && { echo "done already"; exit 0; }
module load python/3.12 >/dev/null 2>&1
source $BASE/venv/bin/activate
python $BASE/code/stage2_parse_score.py "$OUT.jsonl.gz" "$OUT" $BASE/stanza_resources 0
