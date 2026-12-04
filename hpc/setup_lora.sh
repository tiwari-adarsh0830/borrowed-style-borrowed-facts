#!/bin/bash
# One-time environment for the stretch items (prereg/CHANGES.md section 21): LoRA training and
# transformers generation on the small model. A NEW environment, so that envs/fp, which produced
# every result so far, is not touched. torch and transformers are installed at the versions that
# envs/fp has; peft and accelerate are added.
# Run on burst, from anywhere:  bash /scratch/$USER/nlp_fp/repo/hpc/setup_lora.sh
set -e
BASE=/scratch/$USER/nlp_fp
FP=$BASE/envs/fp
source $BASE/miniforge3/etc/profile.d/conda.sh
ver() { $1/bin/python -c "import torch, transformers; print(torch.__version__, transformers.__version__)"; }
BEFORE=$(ver $FP)
echo "envs/fp before: torch and transformers $BEFORE"
TV=$(echo $BEFORE | cut -d' ' -f1)      # e.g. 2.13.0+cu130
HV=$(echo $BEFORE | cut -d' ' -f2)
PYV=$($FP/bin/python -c "import sys; print('%d.%d' % sys.version_info[:2])")
if [ ! -d $BASE/envs/lora ]; then
  conda create -y -p $BASE/envs/lora python=$PYV
fi
conda activate $BASE/envs/lora
case "$TV" in
  *+*) pip install "torch==${TV%%+*}" --index-url "https://download.pytorch.org/whl/${TV##*+}" ;;
  *)   pip install "torch==$TV" ;;
esac
pip install "transformers==$HV" peft accelerate
python - <<PY
import torch, transformers, peft, accelerate
print("envs/lora: torch", torch.__version__, "transformers", transformers.__version__,
      "peft", peft.__version__, "accelerate", accelerate.__version__)
assert transformers.__version__ == "$HV", "pip changed the transformers version: report this before going on"
PY
AFTER=$(ver $FP)
echo "envs/fp after:  torch and transformers $AFTER"
[ "$BEFORE" = "$AFTER" ] && echo "envs/fp unchanged" || { echo "ERROR: envs/fp changed"; exit 1; }
ls $BASE/models/qwen2.5-7b-instruct | head -20
mkdir -p $BASE/adapters
echo "env ready at $BASE/envs/lora"
