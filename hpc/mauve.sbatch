#!/bin/bash
# MAUVE (CHANGES section 14) in the `mc` environment. Needs `pip install mauve-text` there once.
# Submit from the repo root on burst:  sbatch --export=ALL hpc/mauve.sbatch
#SBATCH --job-name=fp_mauve
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=60G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/mauve_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/mauve_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/mc
export HF_HOME=$BASE/.hf
python scripts/mauve_run.py || { echo "MAUVE FAILED $(date)"; exit 1; }
echo "done $(date)"
