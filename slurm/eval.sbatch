#!/bin/bash
# B1 quick check of a finished run (eval_ckpt.py, no training). Arguments are passed to eval_ckpt.py:
#   sbatch -J qc_r0 slurm/eval.sbatch outputs/r0
# To start it automatically when a training job ends:  sbatch --dependency=afterok:<jobid> ...
#SBATCH --job-name=eval
#SBATCH --partition=gpu-turing
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
PY=${PY:-$HOME/.conda/envs/aml/bin/python}
# see slurm/train.sbatch: this cluster's epilog wipes our /tmp files whenever any of our jobs on the node ends
export TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID; mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT
echo "job $SLURM_JOB_ID ($SLURM_JOB_NAME) on $(hostname), GPU ${CUDA_VISIBLE_DEVICES:-none}, $(date)"
echo "args: $*"
srun "$PY" -u eval_ckpt.py "$@"
