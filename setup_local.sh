#!/bin/bash
# Local setup on the Mac (Apple silicon). Creates .venv in this folder.
# torch from PyPI includes MPS support on Apple silicon; no CUDA needed locally.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -c "import torch; print('torch', torch.__version__, 'mps', torch.backends.mps.is_available())"
python -m pytest -q tests
