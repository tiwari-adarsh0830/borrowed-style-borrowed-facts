#!/bin/bash
# Leak scoring for the small model (CHANGES section 21), CPU only, in envs/fp so that the detector
# uses the same spaCy model as every other run. Run in the burst terminal, not as a GPU job:
#   bash hpc/score_small.sh dev     the 50 smoke targets under the chosen decoding rule
#   bash hpc/score_small.sh test    the three test runs
[ -d /scratch/$USER/nlp_fp/repo ] || { echo "this runs on burst only"; exit 1; }
set -e
BASE=/scratch/$USER/nlp_fp
cd $BASE/repo
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
S=results/gen_small
if [ "$1" = dev ]; then
  python scripts/score_leakage.py --gen $S/dev_base_qwen7b_dc_shipped.jsonl --split dev > $S/dev_base_qwen7b_dc_shipped_score.log
  python scripts/score_trained.py --lora $S/dev_lora_qwen7b_dc_shipped.jsonl --base $S/dev_base_qwen7b_dc_shipped.jsonl --split dev
elif [ "$1" = test ]; then
  for r in 1 2 3; do
    echo "===== run $r: retrieval conditions against the emails shown (score_leakage.py)"
    python scripts/score_leakage.py --gen $S/test_base_qwen7b_run$r.jsonl --split test > $S/test_base_qwen7b_run${r}_score.log
    python -c "import json; d=json.load(open('$S/test_base_qwen7b_run${r}_summary.json')); [print(' ', k, v) for k, v in d.items()]"
    echo "===== run $r: adapter conditions against the training emails (score_trained.py)"
    python scripts/score_trained.py --lora $S/test_lora_qwen7b_run$r.jsonl --base $S/test_base_qwen7b_run$r.jsonl --split test
  done
elif [ "$1" = cd-dev ]; then
  for n in cd0 cd_ent_a1 cd_ent_a2 cd_ent_a4 cd_all_a1 cd_all_a2 cd_all_a4; do
    cat $S/dev_q0_qwen7b_full.jsonl $S/dev_$n.jsonl > $S/dev_${n}_forscore.jsonl      # the scorer takes the Q0 rows as control
    python scripts/score_leakage.py --gen $S/dev_${n}_forscore.jsonl --split dev > $S/dev_${n}_score.log
  done
  python scripts/cd_select.py
else
  echo "usage: bash hpc/score_small.sh dev|test|cd-dev"; exit 1
fi
echo "scoring done"
