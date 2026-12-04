#!/bin/bash
# Submit every run in a config file as one job array, at most MAX_PARALLEL GPUs at a time (default 4: the cluster is shared).
#   bash slurm/submit_sweep.sh configs/phase1_baselines.txt [MAX_PARALLEL] [extra sbatch options...]
# Each non-comment line of the config is the train.py flags of one run, including its own --run-name.
# Resubmitting the same file resumes unfinished runs from their checkpoints; finished runs just reprint their results.
set -euo pipefail
CONFIG=$(realpath "$1"); MAX=${2:-4}; shift $(( $# < 2 ? $# : 2 ))
N=$(grep -cvE '^[[:space:]]*(#|$)' "$CONFIG" || true)
[ "$N" -gt 0 ] || { echo "no runs in $CONFIG"; exit 1; }
cd "$(dirname "$0")/.."
mkdir -p logs
NAME=$(basename "$CONFIG" .txt)
sbatch --array=0-$((N - 1))%"$MAX" -J "$NAME" "$@" slurm/sweep.sbatch "$CONFIG"
echo "$N runs from $CONFIG -> logs/$NAME-<jobid>_<task>.out"
