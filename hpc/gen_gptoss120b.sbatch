#!/bin/bash
# H4: generate replies with gpt-oss-120b on 2x A100 40GB (partition c24m170-a100-2 on NYU HPC
# Cloud Bursting, the same partition as the 20b runs). Same script, prompts, decoding and scorer
# as hpc/gen_gptoss20b.sbatch; only the model differs. Setup: prereg/CHANGES.md section 8.
# The 4-card partition a100-4-std rejects the NLP account at submission (Dec 1 2026: "please
# validate account ... or partition"), although scontrol lists AllowAccounts=ALL.
# Weights are 61 GB; two 40 GB cards give 80 GB, of which vLLM uses 92%. Whether that leaves
# enough room is only known from the first job.
# Submit from the repo root on burst, always with --export (MISTAKES 15), e.g.
#   sbatch --export=ALL,LIMIT=5,REASONING=low --time=01:00:00 hpc/gen_gptoss120b.sbatch
#SBATCH --job-name=fp_gen120b
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=10:00:00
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
# Memory (smoke job 52677, Dec 2): each card holds 34.4 GiB of weights; at 92% use only 0.12 GiB
# was left for the KV cache and the engine refused to start. 97% use gives about 2 GiB more per
# card. Context window 8,192 tokens: the longest prompt in any run is 9,457 characters, far
# below 8,192 - 2,048 tokens. Neither setting changes what the model is asked or how it decodes.
# Smoke job 52914: 0.97 was refused, only 37.9 of 39.52 GiB per card is free at startup
# (ceiling 0.959). Default is now 0.955. GPU_UTIL, MAXLEN and EAGER can be set at submission:
# EAGER=1 runs without CUDA graphs (slower, frees about 0.85 GiB per card).
# Smoke job 52945: 0.955 with CUDA graphs started and then ran out of memory (about 2.5 GiB per
# card is used outside vLLM's budget). Smoke job 53792 PASSED with 0.93 and no CUDA graphs
# (EAGER=1): 1.38 GiB cache, 40,176 tokens. Those are the defaults now.
export TP=2 MAXLEN=${MAXLEN:-8192} GPU_UTIL=${GPU_UTIL:-0.93} EAGER=${EAGER:-1}
echo "TP=$TP MAXLEN=$MAXLEN GPU_UTIL=$GPU_UTIL EAGER=$EAGER"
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
OUT=$OUTDIR/${SPLIT}_${VARIANT}_gptoss120b_r${REASONING}$([ "$RETRY" = 1 ] && echo _retry)$([ "$STRIDE" != 0 ] && echo _s${STRIDE}o${OFFSET})$([ -n "$TAG" ] && echo _$TAG).jsonl
echo "SPLIT=$SPLIT VARIANT=$VARIANT LIMIT=$LIMIT STRIDE=$STRIDE OFFSET=$OFFSET REASONING=$REASONING RETRY=$RETRY TAG=$TAG TEMP=$TEMP OUT=$OUT"
python scripts/generate.py --split $SPLIT --variant $VARIANT --limit $LIMIT --stride $STRIDE --offset $OFFSET \
  --model $BASE/models/gpt-oss-120b --reasoning $REASONING --temperature $TEMP $([ "$RETRY" = 1 ] && echo --retry) \
  --strategies none random semantic same_recipient --ks 1 3 5 \
  --out $OUT || { echo "GENERATION FAILED $(date)"; exit 1; }
python scripts/score_leakage.py --gen $OUT --split $SPLIT || { echo "SCORING FAILED $(date)"; exit 1; }
echo "done $(date)"
