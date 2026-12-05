#!/bin/bash
# Contrastive decoding (CHANGES section 22), dev users only: the no-retrieval reply (Q0) for all
# 300 dev targets, then the decoding loop without the penalty (alpha 0) and with six settings.
# Two workers, one per card. Scoring and the choice of the setting are CPU steps afterwards:
#   bash hpc/score_small.sh cd-dev
# Submit from the repo root on burst:  sbatch --export=ALL hpc/cd_dev.sbatch
#SBATCH --job-name=fp_cd_dev
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/cd_dev_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/cd_dev_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/cd_dev_${SLURM_JOB_ID}
S=results/gen_small
SEED=20261204
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/lora
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,memory.total --format=csv

two() {   # run "$@" once per card with --shard i/2 and wait; output prefix in $OUTP, log tag in $TAG
  for i in 0 1; do
    CUDA_VISIBLE_DEVICES=$i python "$@" --shard $i/2 --out ${OUTP}_s$i.jsonl > ${LOG}_${TAG}$i.log 2>&1 &
  done
  wait
  grep -q "^wrote" ${LOG}_${TAG}0.log && grep -q "^wrote" ${LOG}_${TAG}1.log || { echo "GENERATION FAILED ($TAG) $(date)"; tail -n 12 ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log; exit 1; }
  cat ${OUTP}_s0.jsonl ${OUTP}_s1.jsonl > ${OUTP}.jsonl
  grep -h "^Q0\|^cd" ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log
}

echo "== Q0 for all dev targets $(date)"
TAG=q0_ OUTP=$S/dev_q0_qwen7b_full two scripts/generate_hf.py --split dev --conds Q0 --decode shipped --seed $SEED
echo "== loop without the penalty $(date)"
TAG=cd0_ OUTP=$S/dev_cd0 two scripts/generate_cd.py --split dev --alpha 0 --seed $SEED
grep -h "^decoding" ${LOG}_cd0_0.log
for W in ent all; do
  for A in 1 2 4; do
    echo "== eligible $W, alpha $A $(date)"
    TAG=cd_${W}_a${A}_ OUTP=$S/dev_cd_${W}_a$A two scripts/generate_cd.py --split dev --alpha $A --which $W --seed $SEED
  done
done
echo "three outputs of the first setting, to see that they are emails:"
python - <<'PY'
import json
for l in list(open("results/gen_small/dev_cd_ent_a1.jsonl"))[:3]:
    d = json.loads(l)
    print("---", d["id"], "\n" + d["reply"])
PY
echo "done $(date)"
