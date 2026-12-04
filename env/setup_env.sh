#!/bin/bash
# Creates the `aml` conda env used by train.py and the Slurm jobs. Run once, on the login node (it needs internet).
#   bash env/setup_env.sh [ENV_PREFIX]        default prefix: ~/.conda/envs/aml
#
# Version pins come from two constraints on this cluster (checked 2026-12-03):
#  - The GPU driver is 550 (CUDA <= 12.4), so torch's cu128 wheels don't run. cu121 works on both the
#    Quadro RTX 6000 (gpu-turing) and V100 (gpu-volta) nodes.
#  - RHEL 8 ships glibc 2.28. Every pyg_lib wheel from 0.4.0 on needs glibc 2.29 (`exp@GLIBC_2.29`), so the newest
#    one that loads is 0.3.1, which is built for torch 2.1. It supports disjoint sampling (`NeighborLoader(disjoint=True)`).
#    To use a newer torch, build pyg_lib from source instead of installing the wheel.
set -euo pipefail
ENV=${1:-$HOME/.conda/envs/aml}
conda create -y -q -p "$ENV" python=3.11
P="$ENV/bin/python"
"$P" -m pip install torch==2.1.2 "numpy<2" --index-url https://download.pytorch.org/whl/cu121 --extra-index-url https://pypi.org/simple
"$P" -m pip install torch_geometric==2.6.1 "pandas<3" "scikit-learn<1.8" tqdm
"$P" -m pip install --no-deps pyg_lib==0.3.1 -f https://data.pyg.org/whl/torch-2.1.0+cu121.html
"$P" -c "import torch, torch_geometric, pyg_lib; print('torch', torch.__version__, '| pyg', torch_geometric.__version__, '| pyg_lib', pyg_lib.__version__)"
