#!/bin/bash
# MiniCheck scoring (CHANGES section 12) in the separate `mc` environment. Same account and
# partition as the generation jobs. Submit from the repo root on burst, with --export:
#   sbatch --export=ALL,ARGS="--subset validation" --time=01:00:00 hpc/minicheck.sbatch
#   sbatch --export=ALL,ARGS="--gen results/gen/test_base_gptoss20b_rlow_run1.jsonl" hpc/minicheck.sbatch
#SBATCH --job-name=fp_mc
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=120G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/mc_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/mc_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/mc
export HF_HOME=$BASE/.hf
nvidia-smi --query-gpu=name,memory.total --format=csv
echo "ARGS=$ARGS"
# Several workers per job, split over both cards. Reason (Dec 2): four jobs that used one card
# with one worker were cancelled by the system after about 26 minutes each; the package scores
# one pair at a time, so one worker leaves the cards mostly idle. Each worker scores its share
# of the pairs into its own cache file; the last call picks up anything left and writes the
# per-reply files.
NSHARD=${NSHARD:-8}
for i in $(seq 0 $((NSHARD - 1))); do
  CUDA_VISIBLE_DEVICES=$((i % 2)) python scripts/score_minicheck.py $ARGS --shard $i/$NSHARD \
    > $BASE/logs/mc_${SLURM_JOB_ID}_s$i.log 2>&1 &
done
wait
grep -h "pairs per second" $BASE/logs/mc_${SLURM_JOB_ID}_s*.log | tail -n $NSHARD
CUDA_VISIBLE_DEVICES=0 python scripts/score_minicheck.py $ARGS || { echo "MINICHECK FAILED $(date)"; exit 1; }
echo "done $(date)"
