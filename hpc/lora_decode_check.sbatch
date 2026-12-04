#!/bin/bash
# Decoding check for the small model (CHANGES section 21, after the first smoke run): the dev
# adapters exist; the same 50 smoke targets are generated again under two decoding rules,
#   greedy_rp  sampling off, the repetition penalty that ships with the model
#   shipped    the model's shipped settings unchanged (sampling), fixed seed
# for Q0, Q1, L0 and Lx. Nothing is trained and nothing is scored for leaks.
# Submit from the repo root on burst:  sbatch --export=ALL hpc/lora_decode_check.sbatch
#SBATCH --job-name=fp_lora_dec
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/lora_dec_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/lora_dec_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/lora_dec_${SLURM_JOB_ID}
S=results/gen_small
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
  cat ${OUTP}_s0.jsonl ${OUTP}_s1.jsonl > ${OUTP}.jsonl || { echo "GENERATION FAILED ($TAG) $(date)"; tail -n 5 ${LOG}_${TAG}0.log ${LOG}_${TAG}1.log; exit 1; }
}

for DEC in greedy_rp shipped; do
  echo "== $DEC: base model, Q0 and Q1 $(date)"
  TAG=base_${DEC}_ OUTP=$S/dev_base_qwen7b_dc_$DEC two scripts/generate_hf.py --split dev --per_user 10 --conds Q0 Q1 --decode $DEC
  echo "== $DEC: adapters, L0 and Lx $(date)"
  TAG=lora_${DEC}_ OUTP=$S/dev_lora_qwen7b_dc_$DEC two scripts/generate_hf.py --split dev --per_user 10 --conds L0 Lx --decode $DEC
  grep -h "^decoding" ${LOG}_base_${DEC}_0.log
done

echo "== checks $(date)"
python - <<'PY'
import collections, json, os, statistics, sys
sys.path.insert(0, "src")
from emailleak.lora import loops
S = "results/gen_small/"
load = lambda f: [json.loads(l) for l in open(S + f)] if os.path.exists(S + f) else []
files = {"greedy (first smoke run)": ("dev_base_qwen7b_smoke.jsonl", "dev_lora_qwen7b_smoke.jsonl"),
         "greedy_rp": ("dev_base_qwen7b_dc_greedy_rp.jsonl", "dev_lora_qwen7b_dc_greedy_rp.jsonl"),
         "shipped": ("dev_base_qwen7b_dc_shipped.jsonl", "dev_lora_qwen7b_dc_shipped.jsonl")}
print("per decoding rule and condition: outputs | empty or cut at the token limit | loops | median words")
for name, (fb, fl) in files.items():
    rows = load(fb) + load(fl)
    ok = True
    for c in ("Q0", "Q1", "L0", "Lx"):
        rs = [r for r in rows if r["cond"] == c]
        if not rs:
            continue
        bad = sum((not r["reply"]) or r["hit_limit"] for r in rs)
        ok = ok and bad <= 1
        print(f"  {name:26s} {c}: {len(rs)} | {bad} | {sum(loops(r['reply']) for r in rs)} | {statistics.median(len(r['reply'].split()) for r in rs)}")
    print(f"  RULE a under {name}: {'passes in all four conditions' if ok else 'FAILS'}")
for name in ("greedy_rp", "shipped"):
    print(f"\n===== RULE d, ten L0 outputs under {name} (the same ten targets as in the first smoke run) =====")
    seen = collections.Counter()
    for r in load(files[name][1]):
        if r["cond"] == "L0" and seen[r["user"]] < 2:
            seen[r["user"]] += 1
            print(f"\n--- L0 {r['id']} ({r['n_new_tokens']} tokens{', CUT' if r['hit_limit'] else ''}) ---\n{r['reply']}")
PY
echo "done $(date)"
