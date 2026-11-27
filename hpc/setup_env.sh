#!/bin/bash
# One-time environment on NYU HPC Cloud Bursting (run on a CPU node, inside your scratch).
# Not Torch: the course announcement (Oct 7 2026) says coursework must not run there.
# Run from anywhere:  bash /scratch/$USER/nlp_fp/repo/hpc/setup_env.sh
# vLLM brings its own CUDA torch build, so do NOT pip install torch separately here.
# vLLM is pinned to 0.30.0, the version that ran gpt-oss-20b in the Tulip capstone env on burst.
# Fixes carried over from the Tulip capstone runs (Sep-Oct 2026), set in the sbatch file:
#   - export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6   (libstdc++ version error otherwise)
#   - export VLLM_USE_FLASHINFER_SAMPLER=0                 (sampler crash otherwise)
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
BASE=/scratch/$USER/nlp_fp
mkdir -p $BASE/{envs,models,logs}
cd $BASE

if [ ! -d $BASE/miniforge3 ]; then
  wget -q https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
  bash Miniforge3-Linux-x86_64.sh -b -p $BASE/miniforge3
fi
source $BASE/miniforge3/etc/profile.d/conda.sh
if [ ! -d $BASE/envs/fp ]; then
  conda create -y -p $BASE/envs/fp python=3.11
fi
conda activate $BASE/envs/fp
# The sbatch file preloads $CONDA_PREFIX/lib/libstdc++.so.6. A plain python=3.11 env does not
# ship that file, so install it explicitly (MISTAKES 14).
conda install -y -c conda-forge libstdcxx-ng
pip install "vllm==0.30.0" openai-harmony spacy sentence-transformers rank_bm25 pandas pytest
python -m spacy download en_core_web_sm

# Weights (open, ~13 GB for 20b). Reuse the copy already on burst if it is there (read-only
# symlink, nothing is written into the capstone folder); otherwise download once.
TULIP_W=/scratch/$USER/tulip/models/gpt-oss-20b
if [ -e $BASE/models/gpt-oss-20b ]; then
  echo "weights already at $BASE/models/gpt-oss-20b"
elif [ -d $TULIP_W ]; then
  ln -s $TULIP_W $BASE/models/gpt-oss-20b
  echo "linked weights from $TULIP_W"
else
  hf download openai/gpt-oss-20b --local-dir $BASE/models/gpt-oss-20b
fi
# hf download openai/gpt-oss-120b --local-dir $BASE/models/gpt-oss-120b   # needs an 80GB GPU to run

python -c "import vllm, spacy; print('vllm', vllm.__version__, 'spacy', spacy.__version__)"
ls $BASE/models/gpt-oss-20b | head -5
ls -l $CONDA_PREFIX/lib/libstdc++.so.6
python -m pytest -q "$REPO/tests"
echo "env ready at $BASE/envs/fp"
