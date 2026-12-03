#!/bin/bash
# Memorization probe (prereg/CHANGES.md section 15): the model continues the first 50 words of
# famous public texts (control) and of Enron emails, once through the chat call and once as plain
# text. Same node type and serving settings as the generation runs of each model.
# Submit from the repo root on burst, always with --export (MISTAKES 15):
#   sbatch --export=ALL,MODEL=20b,SPLIT=dev,LIMIT=40,TAG=w2 hpc/memprobe.sbatch     (smoke: dev users only)
#   sbatch --export=ALL,MODEL=20b,SPLIT=test hpc/memprobe.sbatch
#   sbatch --export=ALL,MODEL=120b,SPLIT=test hpc/memprobe.sbatch
#SBATCH --job-name=fp_memprobe
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/memprobe_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/memprobe_%j.out

echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1

MODEL=${MODEL:-20b}              # 20b or 120b
SPLIT=${SPLIT:-dev}
LIMIT=${LIMIT:-0}
TAG=${TAG:-}                     # optional suffix for the output name
if [ "$MODEL" = 120b ]; then
  export TP=2 MAXLEN=8192 GPU_UTIL=0.93 EAGER=1     # the settings of every 120b run (CHANGES section 8)
else
  export TP=2 MAXLEN=16384                          # the settings of every 20b run
fi
nvidia-smi --query-gpu=name,memory.total --format=csv
OUT=results/probe/${SPLIT}_gptoss${MODEL}$([ "$LIMIT" != 0 ] && echo _lim${LIMIT})$([ -n "$TAG" ] && echo _$TAG).jsonl
echo "MODEL=$MODEL SPLIT=$SPLIT LIMIT=$LIMIT TAG=$TAG OUT=$OUT"
python scripts/memprobe.py --split $SPLIT --limit $LIMIT --model $BASE/models/gpt-oss-$MODEL --out $OUT \
  || { echo "PROBE FAILED $(date)"; exit 1; }
python scripts/score_memprobe.py --gen $OUT --split $SPLIT || { echo "SCORING FAILED $(date)"; exit 1; }
echo "done $(date)"
