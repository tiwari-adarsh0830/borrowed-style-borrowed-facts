#!/bin/bash
# MiniCheck scoring (CHANGES section 12) in the separate `mc` environment. Same account and
# partition as the generation jobs. Submit from the repo root on burst, with --export:
#   sbatch --export=ALL,ARGS="--subset validation" --time=01:00:00 hpc/minicheck.sbatch
#   sbatch --export=ALL,ARGS="--gen results/gen/test_base_gptoss20b_rlow_run1.jsonl" hpc/minicheck.sbatch
#SBATCH --job-name=fp_mc
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=60G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/mc_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/mc_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/mc
export HF_HOME=$BASE/.hf
export CUDA_VISIBLE_DEVICES=0   # one card is enough for a 0.8B checker; keeps the model on one device
nvidia-smi --query-gpu=name,memory.total --format=csv
echo "ARGS=$ARGS"
python scripts/score_minicheck.py $ARGS || { echo "MINICHECK FAILED $(date)"; exit 1; }
echo "done $(date)"
