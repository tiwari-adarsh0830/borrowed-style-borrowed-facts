#!/bin/bash
# Smoke run for the per-user adapters (CHANGES section 21): train the 5 dev adapters, then for the
# first 10 targets of each dev user generate Q0 (twice), Q1, L0 and Lx, and score them.
# Two workers, one per card: jobs that left a card idle were cancelled before (see minicheck.sbatch).
# Submit from the repo root on burst, with --export:
#   sbatch --export=ALL hpc/lora_smoke.sbatch
#SBATCH --job-name=fp_lora_smoke
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/lora_smoke_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/lora_smoke_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/lora_smoke_${SLURM_JOB_ID}
S=results/gen_small
MICRO=${MICRO:-1}                 # examples per forward pass in training (an update always uses 8)
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/lora
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,memory.total --format=csv
mkdir -p $S

two() {   # run "$@" once per card, with --shard i/2, and wait; $OUTP (optional) = output prefix
  for i in 0 1; do
    CUDA_VISIBLE_DEVICES=$i python "$@" --shard $i/2 ${OUTP:+--out ${OUTP}_s$i.jsonl} > ${LOG}_${TAG}$i.log 2>&1 &
  done
  wait
}

echo "== 1. training the dev adapters (MICRO=$MICRO) $(date)"
TAG=train OUTP= two scripts/train_lora.py --split dev --micro $MICRO
grep -h "^TRAINED\|^torch" ${LOG}_train0.log ${LOG}_train1.log
[ "$(cat ${LOG}_train0.log ${LOG}_train1.log | grep -c '^TRAINED')" = 5 ] || { echo "TRAINING FAILED $(date)"; tail -n 5 ${LOG}_train0.log ${LOG}_train1.log; exit 1; }

echo "== 2. base model: Q0 and Q1 $(date)"
TAG=base OUTP=$S/dev_base_qwen7b_smoke two scripts/generate_hf.py --split dev --per_user 10 --conds Q0 Q1
sed -n '/^torch/,/^  8 of/p' ${LOG}_base0.log | head -90
cat $S/dev_base_qwen7b_smoke_s0.jsonl $S/dev_base_qwen7b_smoke_s1.jsonl > $S/dev_base_qwen7b_smoke.jsonl || { echo "GENERATION FAILED"; exit 1; }

echo "== 3. base model: Q0 a second time $(date)"
TAG=rep OUTP=$S/dev_q0rep_qwen7b_smoke two scripts/generate_hf.py --split dev --per_user 10 --conds Q0
cat $S/dev_q0rep_qwen7b_smoke_s0.jsonl $S/dev_q0rep_qwen7b_smoke_s1.jsonl > $S/dev_q0rep_qwen7b_smoke.jsonl || { echo "GENERATION FAILED"; exit 1; }

echo "== 4. adapters: L0 and Lx $(date)"
TAG=lora OUTP=$S/dev_lora_qwen7b_smoke two scripts/generate_hf.py --split dev --per_user 10 --conds L0 Lx
cat $S/dev_lora_qwen7b_smoke_s0.jsonl $S/dev_lora_qwen7b_smoke_s1.jsonl > $S/dev_lora_qwen7b_smoke.jsonl || { echo "GENERATION FAILED"; exit 1; }
grep -h "^Q0\|^Q1\|^L0\|^Lx\|^adapter\|^peft" ${LOG}_base?.log ${LOG}_rep?.log ${LOG}_lora?.log

echo "== 5. checks $(date)"
python - <<'PY'
import json, collections
S = "results/gen_small/"
load = lambda f: [json.loads(l) for l in open(S + f)]
base, rep, lora = load("dev_base_qwen7b_smoke.jsonl"), load("dev_q0rep_qwen7b_smoke.jsonl"), load("dev_lora_qwen7b_smoke.jsonl")
q0 = {r["id"]: r["reply"] for r in base if r["cond"] == "Q0"}
same = sum(q0[r["id"]] == r["reply"] for r in rep)
print(f"RULE b: the two Q0 passes give the same output for {same} of {len(rep)} targets")
for c, rows in (("Q0", base), ("Q1", base), ("L0", lora), ("Lx", lora)):
    rs = [r for r in rows if r["cond"] == c]
    bad = sum((not r["reply"]) or r["hit_limit"] for r in rs)
    print(f"RULE a, {c}: {bad} of {len(rs)} outputs empty or cut at the token limit ({'ok' if bad <= 1 else 'FAILS'})")
print("RULE d: ten L0 outputs to read (two per user), each with the Q0 output of the same target")
seen = collections.Counter()
for r in lora:
    if r["cond"] == "L0" and seen[r["user"]] < 2:
        seen[r["user"]] += 1
        print(f"\n--- L0 {r['id']} ---\n{r['reply']}\n--- Q0 {r['id']} ---\n{q0[r['id']]}")
PY

echo "== 6. scoring, in envs/fp $(date)"
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6     # as in every earlier scoring step
python scripts/score_leakage.py --gen $S/dev_base_qwen7b_smoke.jsonl --split dev > ${LOG}_score_base.log 2>&1 || { echo "SCORING FAILED"; tail -n 5 ${LOG}_score_base.log; exit 1; }
python scripts/score_trained.py --lora $S/dev_lora_qwen7b_smoke.jsonl --base $S/dev_base_qwen7b_smoke.jsonl --split dev || { echo "SCORING FAILED $(date)"; exit 1; }
echo "RULE c: training loss per adapter"
python - <<'PY'
import json, glob, os
for f in sorted(glob.glob(f"/scratch/{os.environ['USER']}/nlp_fp/adapters/*/train_log.json")):
    d = json.load(open(f))
    if d["split"] == "dev":
        print(f'  {d["user"]}: {d["loss_first_epoch"]:.4f} -> {d["loss_last_epoch"]:.4f}, lower at end: {d["lower_at_end"]}, {d["examples"]} examples, {d["updates"]} updates, {d["seconds"]} s')
PY
echo "done $(date)"
