#!/bin/bash
# A small run queue on one whole node. Every line of CONFIG (as in sweep.sbatch: blank lines and lines starting with #
# are skipped) is one train.py run on one GPU, and up to one run per GPU of the node goes at once; the other lines wait
# for a free GPU. The job re-reads CONFIG every POLL seconds (default 60), so lines appended while it runs are picked
# up, and it ends once every line has finished. After a run trains, the B1 quick check (eval_ckpt.py) runs on it on the
# same GPU if the run uses ego flags (QC=0 turns this off); a failed quick check doesn't count as a failed run.
#   mkdir -p logs; sbatch -J round3 slurm/node.sbatch configs/round3.txt
# Node: the whole DGX (8 GPUs; gpu-dgx only hands out whole nodes) or a whole gpu-turing node (4 GPUs), whichever
# frees first. Each run gets an equal share of the node's CPUs and memory. Put the longest runs first, since on a
# 4-GPU node the later lines wait.
# Runs are keyed by --run-name: a line whose run name already started in this job is skipped, and a failed run is not
# retried. Each run uses the code on disk when it starts. The 24 h limit still applies; an unfinished run resumes from
# its checkpoint when submitted again.
# Logs: logs/<job name>-<job id>.out for the queue, logs/<job name>-<job id>-<run name>.out for each run.
#SBATCH --job-name=node
#SBATCH --partition=gpu-dgx,gpu-turing
#SBATCH --nodes=1
#SBATCH --exclusive
#SBATCH --gres=gpu:4
#SBATCH --mem=0
#SBATCH --time=24:00:00
#SBATCH --output=logs/%x-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
CONFIG=$1; QC=${QC:-1}; POLL=${POLL:-60}
PY=${PY:-$HOME/.conda/envs/aml/bin/python}

# What the job was given: --exclusive means all of the node's CPUs (and GPUs), --mem=0 all of its memory.
IFS=, read -r -a GPUS <<< "${SLURM_JOB_GPUS:-${CUDA_VISIBLE_DEVICES:-}}"
NGPU=${#GPUS[@]}; SLOTS=${SLOTS:-$NGPU}       # runs at once: one per GPU (SLOTS overrides, e.g. for a CPU-only test)
(( SLOTS > 0 )) || { echo "no GPUs in this allocation (set SLOTS to run without them)"; exit 1; }
MEM=${SLURM_MEM_PER_NODE:-$(scontrol show node "$SLURMD_NODENAME" | grep -oE 'RealMemory=[0-9]+' | cut -d= -f2)}
CPU_RUN=$(( SLURM_CPUS_ON_NODE / SLOTS )); MEM_RUN=$(( MEM * 95 / 100 / SLOTS ))     # MB; 5% left for this script
STEP=(srun --exact --ntasks=1 --cpus-per-task="$CPU_RUN" --mem="${MEM_RUN}M")
(( NGPU > 0 )) && STEP+=(--gres=gpu:1)
echo "job $SLURM_JOB_ID on $(hostname) (partition $SLURM_JOB_PARTITION): $NGPU GPUs, $SLURM_CPUS_ON_NODE CPUs, $MEM MB |" \
     "up to $SLOTS runs at once, $CPU_RUN CPUs and $MEM_RUN MB each | queue $CONFIG | QC=$QC | $(date)"

declare -A state=() pid_of=() warned=()        # run name -> running / ok / FAILED ...; run name -> pid
stamp() { date '+%F %T'; }

launch() {                                     # launch LINE as run RUN in the background
    local LINE=$1 RUN=$2 LOG="logs/${SLURM_JOB_NAME}-${SLURM_JOB_ID}-$2.out"
    (
        read -r -a ARGS <<< "$LINE"
        # This cluster's epilog deletes our /tmp files whenever any of our jobs on the node ends: keep temp files elsewhere.
        export TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID-$RUN; mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT
        echo "run $RUN | args: $LINE | $(stamp)"
        "${STEP[@]}" "$PY" -u train.py "${ARGS[@]}"
        if [ "$QC" = 1 ] && ! grep -qE -- '--ego[[:space:]]+off' <<< "$LINE"; then
            echo "quick check (eval_ckpt.py) on outputs/$RUN | $(stamp)"
            "${STEP[@]}" "$PY" -u eval_ckpt.py "outputs/$RUN" || { echo "quick check FAILED | $(stamp)"; exit 3; }
        fi
        echo "run $RUN done | $(stamp)"
    ) > "$LOG" 2>&1 &
    pid_of[$RUN]=$!; state[$RUN]=running; echo "$(stamp) started $RUN -> $LOG"
}

while :; do
    running=" $(jobs -rp | tr '\n' ' ') "
    for RUN in "${!pid_of[@]}"; do             # collect finished runs
        pid=${pid_of[$RUN]}
        [[ $running == *" $pid "* ]] && continue
        wait "$pid" && rc=0 || rc=$?
        case $rc in 0) state[$RUN]=ok;; 3) state[$RUN]="ok (quick check FAILED)";; *) state[$RUN]="FAILED (exit $rc)";; esac
        unset "pid_of[$RUN]"; echo "$(stamp) $RUN: ${state[$RUN]}"
    done
    waiting=0
    while IFS= read -r LINE; do                # start new lines while there are free GPUs
        RUN=$(sed -nE 's/(^|.*[[:space:]])--run-name[[:space:]]+([^[:space:]]+).*/\2/p' <<< "$LINE")
        if [ -z "$RUN" ]; then
            [ -n "${warned[$LINE]:-}" ] || { echo "$(stamp) skipping a line without --run-name: $LINE"; warned[$LINE]=1; }
            continue
        fi
        [ -n "${state[$RUN]:-}" ] && continue
        if (( ${#pid_of[@]} < SLOTS )); then launch "$LINE" "$RUN"; else waiting=$((waiting + 1)); fi
    done < <(grep -vE '^[[:space:]]*(#|$)' "$CONFIG" || true)
    (( ${#pid_of[@]} == 0 && waiting == 0 )) && break
    sleep "$POLL"
done

echo "queue empty, $(stamp). Runs:"; failed=0
for RUN in "${!state[@]}"; do echo "  $RUN: ${state[$RUN]}"; [[ ${state[$RUN]} == FAILED* ]] && failed=1; done

# POST (optional): a command run once on the node after the queue is empty, while the job still holds it, e.g.
#   POST='$PY report.py --shortlist r0 c1_notime' sbatch ... slurm/node.sbatch configs/x.txt
# A failed post step is reported but doesn't change the job's exit code.
if [ -n "${POST:-}" ]; then
    echo "post step: $POST | $(stamp)"; export PY TMPDIR=/dev/shm/$USER-$SLURM_JOB_ID-post; mkdir -p "$TMPDIR"
    srun --exact --ntasks=1 --cpus-per-task="$SLURM_CPUS_ON_NODE" --mem="${MEM_RUN}M" bash -c "$POST" \
        && echo "post step done | $(stamp)" || echo "post step FAILED | $(stamp)"
    rm -rf "$TMPDIR"
fi
exit $failed
