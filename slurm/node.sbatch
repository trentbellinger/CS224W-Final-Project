#!/bin/bash
# Several runs in parallel on one whole node, one GPU each: every line of CONFIG (as in sweep.sbatch: blank lines and
# lines starting with # are skipped) becomes its own job step running train.py. Then, unless QC=0, the B1 quick check
# (eval_ckpt.py) runs on each finished run that uses ego flags.
#   mkdir -p logs; sbatch -J round3 slurm/node.sbatch configs/round3.txt
# Why a whole node: gpu-dgx hands out its 8 GPUs only as a whole node, so one job with several runs uses it well.
# Resources fit a gpu-turing node too (4 GPUs, 16 CPUs, 125 GB), and Slurm starts the job in whichever partition frees
# a node first. More than 4 runs only fit the DGX: sbatch -p gpu-dgx --ntasks=N --gres=gpu:N --mem=... (N <= 8).
# Logs: logs/<job name>-<job id>.out for the job, logs/<job name>-<job id>-<run name>.out for each run.
#SBATCH --job-name=node
#SBATCH --partition=gpu-dgx,gpu-turing
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:4
#SBATCH --mem=120G
#SBATCH --time=24:00:00
#SBATCH --output=logs/%x-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
CONFIG=$1; QC=${QC:-1}
PY=${PY:-$HOME/.conda/envs/aml/bin/python}
mapfile -t LINES < <(grep -vE '^[[:space:]]*(#|$)' "$CONFIG")
(( ${#LINES[@]} >= 1 && ${#LINES[@]} <= SLURM_NTASKS )) || { echo "$CONFIG has ${#LINES[@]} runs, but this job has $SLURM_NTASKS tasks"; exit 1; }
MEM=$(( SLURM_MEM_PER_NODE / SLURM_NTASKS ))     # MB per run
STEP=(srun --exact --ntasks=1 --cpus-per-task="$SLURM_CPUS_PER_TASK" --gres=gpu:1 --mem="${MEM}M")
echo "job $SLURM_JOB_ID on $(hostname) (partition $SLURM_JOB_PARTITION): ${#LINES[@]} runs from $CONFIG, ${MEM} MB each, QC=$QC, $(date)"

pids=(); names=()
for LINE in "${LINES[@]}"; do
    read -r -a ARGS <<< "$LINE"
    RUN=$(sed -nE 's/(^|.*[[:space:]])--run-name[[:space:]]+([^[:space:]]+).*/\2/p' <<< "$LINE")
    [ -n "$RUN" ] || { echo "no --run-name in: $LINE"; exit 1; }
    LOG="logs/${SLURM_JOB_NAME}-${SLURM_JOB_ID}-${RUN}.out"
    (
        # This cluster's epilog deletes our /tmp files whenever any of our jobs on the node ends: keep temp files elsewhere.
        export TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID-$RUN; mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT
        echo "run $RUN | args: $LINE | $(date)"
        "${STEP[@]}" "$PY" -u train.py "${ARGS[@]}"
        if [ "$QC" = 1 ] && ! grep -qE -- '--ego[[:space:]]+off' <<< "$LINE"; then
            echo "quick check (eval_ckpt.py) on outputs/$RUN | $(date)"
            "${STEP[@]}" "$PY" -u eval_ckpt.py "outputs/$RUN"
        fi
        echo "run $RUN done | $(date)"
    ) > "$LOG" 2>&1 &
    pids+=($!); names+=("$RUN"); echo "started $RUN -> $LOG"
done

failed=0
for i in "${!pids[@]}"; do
    if wait "${pids[$i]}"; then echo "${names[$i]}: ok"; else echo "${names[$i]}: FAILED (see its log)"; failed=1; fi
done
echo "all runs finished, $(date)"
exit $failed
