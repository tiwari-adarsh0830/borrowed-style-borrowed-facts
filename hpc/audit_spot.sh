#!/bin/bash
# Spot checks on burst for the second audit (CHANGES section 24, part c). CPU only, run in the
# terminal:  bash hpc/audit_spot.sh
# C1 the detector on run 1 of the base variant, both models (on copies; nothing stored is touched)
# C2 the card scorer, run 1, both models      C3 MAUVE from the saved features
# C4 the detector on the real replies (human baseline, test set, as shown)
# Each line of the result says SAME or DIFFERS. Files it rewrites inside the repo are put back.
[ -d /scratch/$USER/nlp_fp/repo ] || { echo "this runs on burst only"; exit 1; }
BASE=/scratch/$USER/nlp_fp
cd $BASE/repo
# tracked files must be unchanged; files that git does not know (old smoke outputs) are listed and left alone
[ -z "$(git status --short --untracked-files=no)" ] || { echo "STOP: tracked files in the repo on burst are changed:"; git status --short --untracked-files=no; exit 1; }
[ -z "$(git status --short)" ] || { echo "files in the repo that git does not track (left alone):"; git status --short; }
source $BASE/miniforge3/etc/profile.d/conda.sh
conda activate $BASE/envs/fp
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
A=$BASE/audit2
mkdir -p $A
same() {
  [ -f "$1" ] && [ -f "$2" ] || { echo "MISSING  $3   ($([ -f "$1" ] || echo "$1 ")$([ -f "$2" ] || echo "$2")does not exist)"; return; }
  cmp -s "$1" "$2" && echo "SAME     $3" || echo "DIFFERS  $3   ($1 against $2)"
}
echo "git: $(git log --oneline | head -n 1)   node: $(hostname)   $(date)"
python -c "import spacy; print('spaCy', spacy.__version__, 'en_core_web_sm', spacy.load('en_core_web_sm').meta['version'])" 2>/dev/null

echo "== C1 detector, base run 1"
for m in gptoss20b gptoss120b; do
  f=test_base_${m}_rlow_run1
  [ -f results/gen/$f.jsonl ] || { echo "MISSING  results/gen/$f.jsonl"; continue; }
  rm -f $A/${f}_scored.jsonl $A/${f}_summary.json
  cp results/gen/$f.jsonl $A/$f.jsonl
  python scripts/score_leakage.py --gen $A/$f.jsonl --split test > $A/${f}_score.log 2>&1 || { echo "FAILED   score_leakage on $f"; tail -n 5 $A/${f}_score.log; continue; }
  same $A/${f}_scored.jsonl results/gen/${f}_scored.jsonl "$f scored rows"
  same $A/${f}_summary.json results/gen/${f}_summary.json "$f summary"
  same $A/${f}_summary.json results/summaries/${f}_summary.json "$f summary against the committed file"
done

echo "== C2 card scorer, run 1"
for m in gptoss20b gptoss120b; do
  f=test_card_${m}_rlow_run1
  [ -f results/gen/$f.jsonl ] || { echo "MISSING  results/gen/$f.jsonl"; continue; }
  cp results/summaries/${f}_cards.json $A/${f}_cards_committed.json
  if python scripts/score_cards.py --gen results/gen/$f.jsonl > $A/${f}_cards.log 2>&1; then
    cp results/summaries/${f}_cards.json $A/${f}_cards_rerun.json
    same $A/${f}_cards_rerun.json $A/${f}_cards_committed.json "$f cards summary"
  else
    echo "FAILED   score_cards on $f"; tail -n 5 $A/${f}_cards.log
  fi
  cp $A/${f}_cards_committed.json results/summaries/${f}_cards.json
done

echo "== C4 detector on the real replies (test set, as shown)"
rm -rf $A/human_baseline
if python scripts/human_baseline.py --split test --as_shown --out $A/human_baseline > $A/human_baseline.log 2>&1; then
  same $A/human_baseline/test_summary_as_shown.json results/human_baseline/test_summary_as_shown.json "human baseline summary"
else
  echo "FAILED   human_baseline"; tail -n 5 $A/human_baseline.log
fi

echo "== C3 MAUVE from the saved features"
conda activate $BASE/envs/mc
ls results/mauve/*.npy > /dev/null 2>&1 || echo "MISSING  results/mauve/*.npy (saved features)"
[ -f results/mauve/mauve_scores.json ] && cp results/mauve/mauve_scores.json $A/mauve_scores_stored.json
[ -f results/mauve/mauve_scores.json ] && same results/mauve/mauve_scores.json results/summaries/test_mauve_scores.json "MAUVE file stored on burst against the committed summary"
rm -f $A/mauve_scores_rerun.json
if python scripts/mauve_run.py --score_only > $A/mauve.log 2>&1; then
  cp results/mauve/mauve_scores.json $A/mauve_scores_rerun.json
else
  echo "FAILED   mauve_run --score_only"; tail -n 5 $A/mauve.log
fi
[ -f $A/mauve_scores_stored.json ] && cp $A/mauve_scores_stored.json results/mauve/mauve_scores.json
[ -f $A/mauve_scores_rerun.json ] && python - <<PY
import json
new = json.load(open("$A/mauve_scores_rerun.json"))["scores"]
old = json.load(open("results/summaries/test_mauve_scores.json"))["scores"]
worst = 0.0
for k in old:
    d = abs(new[k]["mean"] - old[k]["mean"]); worst = max(worst, d)
    print(f'  {k:22s} committed mean {old[k]["mean"]:.4f}  rerun {new[k]["mean"]:.4f}  per seed same: {new[k]["per_seed"] == old[k]["per_seed"]}')
print(("SAME     " if worst == 0 else "DIFFERS  ") + f"MAUVE means, largest difference {worst:.4f}")
PY
echo "== tracked files changed by the checks (must be none)"
git status --short --untracked-files=no
echo "spot checks done $(date)"
