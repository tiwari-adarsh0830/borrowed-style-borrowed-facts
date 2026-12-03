#!/bin/bash
# Style judge with gpt-oss-120b (CHANGES section 13). Same node type and serving settings as the
# 120b generation runs. Submit from the repo root on burst, with --export:
#   sbatch --export=ALL,PAIRS=results/style_judge/validation_pairs.jsonl --time=01:00:00 hpc/judge_120b.sbatch
#SBATCH --job-name=fp_judge
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/judge_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/judge_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1
export TP=2 MAXLEN=8192 GPU_UTIL=0.93 EAGER=1
nvidia-smi --query-gpu=name,memory.total --format=csv
echo "PAIRS=$PAIRS"
python scripts/judge_style.py --pairs $PAIRS || { echo "JUDGE FAILED $(date)"; exit 1; }
echo "done $(date)"
