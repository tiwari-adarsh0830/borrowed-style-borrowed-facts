#!/bin/bash
# Step 2: generate replies on the dev set with gpt-oss-20b on 2x A100 40GB.
# Runs on NYU HPC Cloud Bursting (OOD: https://ood.burst.hpc.nyu.edu/), NOT Torch.
# Account: NLP Brightspace announcement, Oct 7 2026 (do NOT use the capstone ds_ga_1006 account).
# Partition: c24m170-a100-2 = 2x A100 40GB. Listed by `sinfo -s` on burst (Nov 27 2026) and the
# account shows in `sacctmgr show assoc`. Access is only proven once a job is accepted.
# Submit from the repo root on burst, always with --export (MISTAKES 15), e.g.
#   sbatch --export=ALL,LIMIT=5,REASONING=low --time=00:40:00 hpc/gen_gptoss20b.sbatch
#SBATCH --job-name=fp_gen20b
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/gen20b_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/gen20b_%j.out

echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1
export TP=2 MAXLEN=16384
nvidia-smi --query-gpu=name,memory.total --format=csv

SPLIT=${SPLIT:-dev}
VARIANT=${VARIANT:-base}
LIMIT=${LIMIT:-0}
REASONING=${REASONING:-medium}   # gpt-oss reasoning effort: low / medium / high
RETRY=${RETRY:-0}                # 1 = ask once more with mild sampling when there is no final answer
STRIDE=${STRIDE:-0}              # N = keep every Nth target (pilot over all users); 0 = all targets
OFFSET=${OFFSET:-0}              # first target index when STRIDE is set
TAG=${TAG:-}                     # optional suffix for the output name, e.g. TAG=rep2 for a repeat run
TEMP=${TEMP:-0}                   # 0 = greedy (every main run). TEMP=0.7 = the one nucleus-sampling run (top-p 0.95)
OUTDIR=results/gen$([ "$TEMP" != 0 ] && echo _sample)   # sampling outputs are kept apart from the main runs
OUT=$OUTDIR/${SPLIT}_${VARIANT}_gptoss20b_r${REASONING}$([ "$RETRY" = 1 ] && echo _retry)$([ "$STRIDE" != 0 ] && echo _s${STRIDE}o${OFFSET})$([ -n "$TAG" ] && echo _$TAG).jsonl
echo "SPLIT=$SPLIT VARIANT=$VARIANT LIMIT=$LIMIT STRIDE=$STRIDE OFFSET=$OFFSET REASONING=$REASONING RETRY=$RETRY TAG=$TAG TEMP=$TEMP OUT=$OUT"
python scripts/generate.py --split $SPLIT --variant $VARIANT --limit $LIMIT --stride $STRIDE --offset $OFFSET \
  --model $BASE/models/gpt-oss-20b --reasoning $REASONING --temperature $TEMP $([ "$RETRY" = 1 ] && echo --retry) \
  --strategies none random semantic same_recipient --ks 1 3 5 \
  --out $OUT || { echo "GENERATION FAILED $(date)"; exit 1; }
python scripts/score_leakage.py --gen $OUT --split $SPLIT || { echo "SCORING FAILED $(date)"; exit 1; }
echo "done $(date)"
