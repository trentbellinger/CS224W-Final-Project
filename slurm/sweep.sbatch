#!/bin/bash
# One task of a job array: runs train.py with line SLURM_ARRAY_TASK_ID (counting from 0) of a config file, where
# blank lines and lines starting with # are skipped. Submit through slurm/submit_sweep.sh, which sets the array size.
# Resources and log location are the same as slurm/train.sbatch.
#SBATCH --job-name=sweep
#SBATCH --partition=gpu-turing
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=24:00:00
#SBATCH --output=logs/%x-%A_%a.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
CONFIG=$1
PY=${PY:-$HOME/.conda/envs/aml/bin/python}
# This cluster's epilog deletes every /tmp file we own whenever ANY of our jobs on the node ends, which kills the
# data-loader worker sockets of our other jobs still running there. So keep this job's temp files outside /tmp.
export TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID; mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT
LINE=$(grep -vE '^[[:space:]]*(#|$)' "$CONFIG" | sed -n "$((SLURM_ARRAY_TASK_ID + 1))p")
[ -n "$LINE" ] || { echo "no line $SLURM_ARRAY_TASK_ID in $CONFIG"; exit 1; }
read -r -a ARGS <<< "$LINE"
echo "job ${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID} on $(hostname), GPU ${CUDA_VISIBLE_DEVICES:-none}, TMPDIR $TMPDIR, $(date)"
echo "args: ${ARGS[*]}"
srun "$PY" -u train.py "${ARGS[@]}"
