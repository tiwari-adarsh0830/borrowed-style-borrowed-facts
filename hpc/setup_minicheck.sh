#!/bin/bash
# One-time: a separate environment for MiniCheck on burst, so nothing in the vLLM environment
# changes. Installs the package, downloads the flan-t5-large checker and runs the two-claim
# example from the MiniCheck README. Prints what the package exposes, so the scoring script can
# be written against facts. Run on burst:  bash /scratch/$USER/nlp_fp/repo/hpc/setup_minicheck.sh
set -e
BASE=/scratch/$USER/nlp_fp
source $BASE/miniforge3/etc/profile.d/conda.sh
if [ ! -d $BASE/envs/mc ]; then
  conda create -y -p $BASE/envs/mc python=3.11
fi
conda activate $BASE/envs/mc
pip install "minicheck @ git+https://github.com/Liyan06/MiniCheck.git@main"
# the checker loads with device_map="auto", which needs accelerate; the package does not pull it in
pip install accelerate
export HF_HOME=$BASE/.hf
python - <<'PY'
import inspect, time
import torch, transformers
from minicheck.minicheck import MiniCheck
print("torch", torch.__version__, "| transformers", transformers.__version__, "| cuda", torch.cuda.is_available())
print("MiniCheck.__init__", inspect.signature(MiniCheck.__init__))
print("MiniCheck.score", inspect.signature(MiniCheck.score))
doc = "A group of students gather in the school library to study for their upcoming final exams."
claims = ["The students are preparing for an examination.", "The students are on vacation."]
kw = {"model_name": "flan-t5-large", "cache_dir": "/scratch/%s/nlp_fp/models/minicheck" % __import__("os").environ["USER"]}
if "device" in inspect.signature(MiniCheck.__init__).parameters:
    kw["device"] = "cuda:0" if torch.cuda.is_available() else "cpu"
t = time.time()
scorer = MiniCheck(**kw)
out = scorer.score(docs=[doc, doc], claims=claims)
print("returned", len(out), "values; labels", out[0], "| probabilities", [round(float(p), 4) for p in out[1]])
print("expected labels [1, 0]; seconds", round(time.time() - t, 1), "| device used", kw.get("device", "package default"))
PY
echo "minicheck env ready at $BASE/envs/mc"
