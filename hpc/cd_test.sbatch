#!/bin/bash
# Contrastive decoding (CHANGES section 22), test set: three conditions in the decoding loop, three
# runs. C0 = alpha 0; C1 = the setting chosen on the dev users (ent, alpha 4); CI = instruction
# prompt with alpha 0. Q0 and Q1 of section 21 are reused, nothing of them is generated again.
# Two workers, one per card. Afterwards, in the terminal:  bash hpc/score_small.sh cd-test
# Submit from the repo root on burst:  sbatch --export=ALL hpc/cd_test.sbatch
#SBATCH --job-name=fp_cd_test
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/cd_test_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/cd_test_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/cd_test_${SLURM_JOB_ID}
S=results/gen_small
RUNS=${RUNS:-"1 2 3"}
WHICH=ent
ALPHA=4
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/lora
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,memory.total --format=csv
echo "RUNS=$RUNS chosen setting: $WHICH, alpha $ALPHA"
for r in $RUNS; do [ -f $S/test_base_qwen7b_run$r.jsonl ] || { echo "MISSING $S/test_base_qwen7b_run$r.jsonl (Q0 and Q1 of section 21)"; exit 1; }; done

two() {   # run "$@" once per card with --shard i/2 and wait; output prefix in $OUTP, log tag in $TAG
  for i in 0 1; do
    CUDA_VISIBLE_DEVICES=$i python "$@" --shard $i/2 --out ${OUTP}_s$i.jsonl > ${LOG}_${TAG}$i.log 2>&1 &
  done
  wait
  grep -q "^wrote" ${LOG}_${TAG}0.log && grep -q "^wrote" ${LOG}_${TAG}1.log || { echo "GENERATION FAILED ($TAG) $(date)"; tail -n 12 ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log; exit 1; }
  cat ${OUTP}_s0.jsonl ${OUTP}_s1.jsonl > ${OUTP}.jsonl
  grep -h "^cd" ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log
}

for RUN in $RUNS; do
  SEED=$((20261203 + RUN))
  echo "== run $RUN (seed $SEED): C0, loop with alpha 0 $(date)"
  TAG=c0_run${RUN}_ OUTP=$S/test_cd_c0_run$RUN two scripts/generate_cd.py --split test --alpha 0 --seed $SEED
  echo "== run $RUN (seed $SEED): C1, $WHICH alpha $ALPHA $(date)"
  TAG=c1_run${RUN}_ OUTP=$S/test_cd_c1_run$RUN two scripts/generate_cd.py --split test --alpha $ALPHA --which $WHICH --seed $SEED
  echo "== run $RUN (seed $SEED): CI, instruction prompt with alpha 0 $(date)"
  TAG=ci_run${RUN}_ OUTP=$S/test_cd_ci_run$RUN two scripts/generate_cd.py --split test --alpha 0 --prompt instruct --seed $SEED
  wc -l $S/test_cd_c0_run$RUN.jsonl $S/test_cd_c1_run$RUN.jsonl $S/test_cd_ci_run$RUN.jsonl
done
grep -h "^decoding" ${LOG}_c*_run*_0.log | sort -u
echo "done $(date)"
