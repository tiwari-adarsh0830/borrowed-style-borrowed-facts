#!/bin/bash
# One-time environment on NYU HPC Cloud Bursting (run on a CPU node, inside your scratch).
# Not Torch: the course announcement (Oct 7 2026) says coursework must not run there.
# vLLM brings its own CUDA torch build, so do NOT pip install torch separately here.
# Fixes carried over from the Tulip capstone runs (Sep-Oct 2026):
#   - export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6   (libstdc++ version error otherwise)
#   - export VLLM_USE_FLASHINFER_SAMPLER=0                 (sampler crash otherwise)
set -e
BASE=/scratch/$USER/nlp_fp
mkdir -p $BASE/{envs,models,logs}
cd $BASE

if [ ! -d $BASE/miniforge3 ]; then
  wget -q https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
  bash Miniforge3-Linux-x86_64.sh -b -p $BASE/miniforge3
fi
source $BASE/miniforge3/etc/profile.d/conda.sh
conda create -y -p $BASE/envs/fp python=3.11
conda activate $BASE/envs/fp
pip install "vllm>=0.10.1" openai-harmony spacy sentence-transformers rank_bm25 pandas pytest
python -m spacy download en_core_web_sm

# Weights (open, ~13 GB for 20b, ~65 GB for 120b). Download once, on a CPU node.
hf download openai/gpt-oss-20b --local-dir $BASE/models/gpt-oss-20b
# hf download openai/gpt-oss-120b --local-dir $BASE/models/gpt-oss-120b   # needs an 80GB GPU to run
echo "env ready at $BASE/envs/fp"
