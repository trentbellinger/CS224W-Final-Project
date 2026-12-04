#!/bin/bash
# One training run on one GPU. Arguments are passed straight to train.py:
#   sbatch -J r0 slurm/train.sbatch --run-name r0 [train.py flags...]
# Submit from the repo root, and create logs/ first: Slurm doesn't create it, and the job fails without it.
# Runs longer than the 24 h limit: rerunning the same command resumes from the checkpoint, so chain a follow-up job:
#   sbatch --dependency=afterany:<jobid> -J r0 slurm/train.sbatch --run-name r0 [same flags]
# Resources: one GPU's fair share of a gpu-turing node (4 GPUs, 16 CPUs, 128 GB). Always keep --mem: this cluster's
# default is the whole node. For the V100 node, add -p gpu-volta (2 GPUs, 42 GB) and lower --mem to 20G.
#SBATCH --job-name=aml
#SBATCH --partition=gpu-turing
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=24:00:00
#SBATCH --output=logs/%x-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
PY=${PY:-$HOME/.conda/envs/aml/bin/python}
# This cluster's epilog deletes every /tmp file we own whenever ANY of our jobs on the node ends, which kills the
# data-loader worker sockets of our other jobs still running there. So keep this job's temp files outside /tmp.
export TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID; mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT
echo "job $SLURM_JOB_ID ($SLURM_JOB_NAME) on $(hostname), GPU ${CUDA_VISIBLE_DEVICES:-none}, TMPDIR $TMPDIR, $(date)"
echo "args: $*"
srun "$PY" -u train.py "$@"
