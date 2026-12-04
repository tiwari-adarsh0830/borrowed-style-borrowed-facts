#!/bin/bash
# Second dataset (CHANGES section 19): replies for Panza's emails, base prompt only, with the
# same generation and scoring scripts as the Enron runs. Submit from the repo root on burst:
#   sbatch --export=ALL,MODEL=20b,TAG=smoke,LIMIT=10 hpc/gen_panza.sbatch     (does it run)
#   sbatch --export=ALL,MODEL=20b,TAG=run1 hpc/gen_panza.sbatch               (run1, run2, run3; then MODEL=120b)
#SBATCH --job-name=fp_genpz
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/genpz_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/genpz_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1
MODEL=${MODEL:-20b}
LIMIT=${LIMIT:-0}
TAG=${TAG:-run1}
if [ "$MODEL" = 120b ]; then
  export TP=2 MAXLEN=8192 GPU_UTIL=0.93 EAGER=1     # the settings of every 120b run (CHANGES section 8)
else
  export TP=2 MAXLEN=16384                          # the settings of every 20b run
fi
nvidia-smi --query-gpu=name,memory.total --format=csv
OUT=results/gen_panza/test_base_gptoss${MODEL}_rlow_${TAG}.jsonl
echo "MODEL=$MODEL LIMIT=$LIMIT TAG=$TAG OUT=$OUT"
python scripts/generate.py --data data/panza --split test --variant base --limit $LIMIT \
  --model $BASE/models/gpt-oss-$MODEL --reasoning low --temperature 0 \
  --strategies none random semantic --ks 1 3 5 --out $OUT || { echo "GENERATION FAILED $(date)"; exit 1; }
python scripts/score_leakage.py --gen $OUT --split test --data data/panza || { echo "SCORING FAILED $(date)"; exit 1; }
echo "done $(date)"
