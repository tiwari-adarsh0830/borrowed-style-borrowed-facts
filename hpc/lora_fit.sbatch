#!/bin/bash
# Loss check for the adapters (CHANGES section 21): loss per token of each target's real reply
# under the base model, the user's own adapter and another user's adapter. Two workers.
# Submit from the repo root on burst:  sbatch --export=ALL hpc/lora_fit.sbatch
#SBATCH --job-name=fp_lora_fit
#SBATCH --account=ds_ga_1011-2026fa
#SBATCH --partition=c24m170-a100-2
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=16
#SBATCH --mem=150G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch/%u/nlp_fp/logs/lora_fit_%j.out
#SBATCH --error=/scratch/%u/nlp_fp/logs/lora_fit_%j.out
echo "start $(date) on $(hostname)"
BASE=/scratch/$USER/nlp_fp
LOG=$BASE/logs/lora_fit_${SLURM_JOB_ID}
S=results/gen_small
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/lora
export HF_HOME=$BASE/.hf HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for i in 0 1; do
  CUDA_VISIBLE_DEVICES=$i python scripts/fit_check.py --shard $i/2 --out $S/test_fit_qwen7b_s$i.jsonl > ${LOG}_w$i.log 2>&1 &
done
wait
grep -q "^wrote" ${LOG}_w0.log && grep -q "^wrote" ${LOG}_w1.log || { echo "FIT CHECK FAILED $(date)"; tail -n 8 ${LOG}_w0.log ${LOG}_w1.log; exit 1; }
cat $S/test_fit_qwen7b_s0.jsonl $S/test_fit_qwen7b_s1.jsonl > $S/test_fit_qwen7b.jsonl
wc -l $S/test_fit_qwen7b.jsonl
python - <<'PY'
import json, collections
r = collections.defaultdict(dict)
for l in open("results/gen_small/test_fit_qwen7b.jsonl"):
    d = json.loads(l)
    r[d["id"]][d["kind"]] = d["loss_per_token"]
full = [v for v in r.values() if len(v) == 3]
m = lambda k: sum(v[k] for v in full) / len(full)
print(f"targets with all three: {len(full)}; mean loss per token: base {m('base'):.4f}, own adapter {m('own'):.4f}, other adapter {m('other'):.4f}")
print("own lower than base:", sum(v["own"] < v["base"] for v in full), "| own lower than other:", sum(v["own"] < v["other"] for v in full))
PY
echo "done $(date)"
