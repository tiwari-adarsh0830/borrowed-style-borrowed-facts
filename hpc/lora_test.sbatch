#!/bin/bash
# Test-set runs for the per-user adapters (CHANGES section 21): train the 15 test adapters, then
# three runs of Q0, Q1, Q2 (base model) and L0, Lx (adapters) on the 900 test targets, with the
# decoding rule chosen by the decoding check (the model's shipped settings; seeds 20261204..06).
# Two workers, one per card. Leak scoring is NOT done here (it is CPU work and would leave the
# cards idle): run `bash hpc/score_small.sh test` in the terminal afterwards.
# Submit from the repo root on burst:  sbatch --export=ALL hpc/lora_test.sbatch
#   TRAIN=0 skips training (adapters exist);  RUNS="2 3" generates only those runs
#SBATCH --job-name=fp_lora_test
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=10:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/lora_test_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/lora_test_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/lora_test_${SLURM_JOB_ID}
S=results/gen_small
TRAIN=${TRAIN:-1}
RUNS=${RUNS:-"1 2 3"}
DECODE=shipped
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/lora
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,memory.total --format=csv
mkdir -p $S
echo "TRAIN=$TRAIN RUNS=$RUNS DECODE=$DECODE"

if [ "$TRAIN" = 1 ]; then
  echo "== training the 15 test adapters $(date)"
  for i in 0 1; do
    CUDA_VISIBLE_DEVICES=$i python scripts/train_lora.py --split test --shard $i/2 > ${LOG}_train$i.log 2>&1 &
  done
  wait
  grep -h "^TRAINED\|^torch" ${LOG}_train0.log ${LOG}_train1.log
  [ "$(cat ${LOG}_train0.log ${LOG}_train1.log | grep -c '^TRAINED')" = 15 ] || { echo "TRAINING FAILED $(date)"; tail -n 5 ${LOG}_train0.log ${LOG}_train1.log; exit 1; }
fi

two() {   # run "$@" once per card with --shard i/2 and wait; output prefix in $OUTP, log tag in $TAG
  for i in 0 1; do
    CUDA_VISIBLE_DEVICES=$i python "$@" --shard $i/2 --out ${OUTP}_s$i.jsonl > ${LOG}_${TAG}$i.log 2>&1 &
  done
  wait
  grep -q "^wrote" ${LOG}_${TAG}0.log && grep -q "^wrote" ${LOG}_${TAG}1.log || { echo "GENERATION FAILED ($TAG) $(date)"; tail -n 5 ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log; exit 1; }
  cat ${OUTP}_s0.jsonl ${OUTP}_s1.jsonl > ${OUTP}.jsonl
  grep -h "^Q0\|^Q1\|^Q2\|^L0\|^Lx" ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log
}

for RUN in $RUNS; do
  SEED=$((20261203 + RUN))
  echo "== run $RUN (seed $SEED): base model, Q0 Q1 Q2 $(date)"
  TAG=base_run${RUN}_ OUTP=$S/test_base_qwen7b_run$RUN two scripts/generate_hf.py --split test --conds Q0 Q1 Q2 --decode $DECODE --seed $SEED
  echo "== run $RUN (seed $SEED): adapters, L0 Lx $(date)"
  TAG=lora_run${RUN}_ OUTP=$S/test_lora_qwen7b_run$RUN two scripts/generate_hf.py --split test --conds L0 Lx --decode $DECODE --seed $SEED
  wc -l $S/test_base_qwen7b_run$RUN.jsonl $S/test_lora_qwen7b_run$RUN.jsonl
done
grep -h "^decoding" ${LOG}_base_run*_0.log | sort -u
echo "done $(date)"
