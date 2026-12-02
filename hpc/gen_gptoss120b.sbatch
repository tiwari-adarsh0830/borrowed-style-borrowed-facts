#!/bin/bash
# H4: generate replies with gpt-oss-120b on 4x A100 (partition a100-4-std on NYU HPC Cloud
# Bursting). Same script, prompts, decoding and scorer as hpc/gen_gptoss20b.sbatch; only the
# model, the partition and the number of GPUs differ. Setup fixed in prereg/CHANGES.md section 8.
# Partition facts (burst, Dec 1 2026): `sinfo` lists a100-4-std with gpu:a100:4, 48 cpus,
# 342 GB; `scontrol show partition` says AllowAccounts=ALL. GPU memory per card is not known
# until the first job prints it (nvidia-smi line below). Weights: about 61 GB, need 4 cards
# if they are 40 GB each.
# Submit from the repo root on burst, always with --export (MISTAKES 15), e.g.
#   sbatch --export=ALL,LIMIT=5,REASONING=low --time=01:00:00 hpc/gen_gptoss120b.sbatch
#SBATCH --job-name=fp_gen120b
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=a100-4-std
#SBATCH --gres=gpu:4
#SBATCH --cpus-per-task=32
#SBATCH --mem=300G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/gen120b_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/gen120b_%j.out

echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
export VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1
export TP=4 MAXLEN=16384
nvidia-smi --query-gpu=name,memory.total --format=csv

SPLIT=${SPLIT:-dev}
VARIANT=${VARIANT:-base}
LIMIT=${LIMIT:-0}
REASONING=${REASONING:-medium}   # gpt-oss reasoning effort: low / medium / high
RETRY=${RETRY:-0}                # 1 = ask once more with mild sampling when there is no final answer
STRIDE=${STRIDE:-0}              # N = keep every Nth target (pilot over all users); 0 = all targets
OFFSET=${OFFSET:-0}              # first target index when STRIDE is set
TAG=${TAG:-}                     # optional suffix for the output name, e.g. TAG=rep2 for a repeat run
OUT=results/gen/${SPLIT}_${VARIANT}_gptoss120b_r${REASONING}$([ "$RETRY" = 1 ] && echo _retry)$([ "$STRIDE" != 0 ] && echo _s${STRIDE}o${OFFSET})$([ -n "$TAG" ] && echo _$TAG).jsonl
echo "SPLIT=$SPLIT VARIANT=$VARIANT LIMIT=$LIMIT STRIDE=$STRIDE OFFSET=$OFFSET REASONING=$REASONING RETRY=$RETRY TAG=$TAG OUT=$OUT"
python scripts/generate.py --split $SPLIT --variant $VARIANT --limit $LIMIT --stride $STRIDE --offset $OFFSET \
  --model $BASE/models/gpt-oss-120b --reasoning $REASONING $([ "$RETRY" = 1 ] && echo --retry) \
  --strategies none random semantic same_recipient --ks 1 3 5 \
  --out $OUT || { echo "GENERATION FAILED $(date)"; exit 1; }
python scripts/score_leakage.py --gen $OUT --split $SPLIT || { echo "SCORING FAILED $(date)"; exit 1; }
echo "done $(date)"
