#!/bin/bash
# v5.27: the simulator's shared error, learned over regimes, in the particle filter for several calibration parameters (specification docs/notes/v527_spec.md, binding; how it is built:
# tools/recall_shared/WORKDOC.md).  Synthetic streams only; calib/ and the other tools/ stay as they are, tools/recall_multi is imported.
# Two stages, each in its own folder with its own manifest and report.  Stage 2 starts by itself behind stage 1's report unless that report ends the study (word STOP in the log).  In a stage four
# parts, one after the other; a part starts only when every result file of the one before is there:
#   filters  <cell>_<seed>     one stream, its own record and every particle arm of its cell, two runs each (five parameters: at two budgets)
#   exact    <cell>_<seed>_E   the exact filter, raw and shown what G0+SJ was shown (three parameters)
#   paper    <cell>_<seed>_P   the paper's code, without and with the correction (five parameters)
#   report   report            report.json, then report.md (read this one)
# The study starts only behind v5.24's final report: tools/recall_shared/decisions.py is filled in from it and committed; and only from committed files: calib, tools/recall_shared/*.py (without the
# checks), what is imported of tools/recall_multi, the specification and this launcher equal to HEAD (the launcher sits in a gitignored folder: git add -f).  run_v527 checks that at the launch and
# at every job, and every job compares what makes records (code, constants, decisions, seeds, library versions) with the folder's manifest; an edit there stops the jobs that have not started:
# restore the file, then the same command again; finished arms stay.  Files that only read records (scores, readings, report, summary, precheck) may be corrected and committed; the report names them.
#   BRPC_V527_WORKERS  parallel jobs, default 6
#   BRPC_V527_STAGES   "1", "2" or "1 2" (default)
#   development only: BRPC_V527_DEV, the settings of a development launch for run_v527 manifest, and BRPC_V527_OUT, a folder outside figs/recall/s27, both together ("DEVELOPMENT" in the START
#   line; the log is then <folder>/s27_v527_run.log).  For example BRPC_V527_DEV="--streams 2 --visits 2 --length 5 --unseen 3"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v527 -- bash figs/recall/logs/s27_v527_run.sh
# Output in figs/recall/s27/stage1 and stage2: manifest.json, one <cell>_<seed>_<arm>.json per stream and arm, written only at the arm's end, and <job>.txt with the job's words; an arm whose JSON
# exists is skipped, so rerunning resumes.  Log: START (date, commit, uncommitted files, workers), STAGE <n>, PART <part>, DONE <stage> <job> rc=<code> <date>, MISSING <job>, STOP, then ALLDONE; exit
# code 1 if a file is missing.  To make a report again: delete report.json and report.md of the stage, the same command.  The log never holds a result.  Stop it with "job.sh stop v527".
# Internal: "s27_v527_run.sh --one <stage> <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s27_v527_run.sh
CODE="calib tools/recall_shared tools/recall_multi docs/notes/v527_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_shared.run_v527"
WORKERS=${BRPC_V527_WORKERS:-6}
STAGES=${BRPC_V527_STAGES:-1 2}
O=${BRPC_V527_OUT:-figs/recall/s27}
stop() { echo "s27_v527_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V527_DEV:-}" ] && [ -z "${BRPC_V527_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s27_v527_run.log
elif [ -n "${BRPC_V527_DEV:-}" ] && [ -n "${BRPC_V527_OUT:-}" ]; then KIND=""; LOG=$O/s27_v527_run.log
else stop "a development run needs BRPC_V527_DEV and BRPC_V527_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$3" --stage "$2" --out "$O" $KIND > "$O/stage$2/$3.txt" 2>&1
  echo "DONE $2 $3 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V527_WORKERS $WORKERS is not a number >= 1." ;; esac
case "$STAGES" in 1|2|"1 2") ;; *) stop "BRPC_V527_STAGES is \"1\", \"2\" or \"1 2\"." ;; esac
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V527_DEV out $O"
began=""
for stage in $STAGES; do
  # settings, folder, committed files, decisions, the specification's constants and the manifest: written once, checked on every later launch
  if ! err=$($PY manifest "$stage" --out "$O" $KIND ${BRPC_V527_DEV:-} 2>&1 >/dev/null); then
    echo "$err" >&2
    [ -z "$began" ] && stop "stage $stage was refused (words above)."
    case "$err" in *"stage 1 ended the study"*) echo "STOP after stage 1, see its report $(date)" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 0 ;; esac
    echo "MISSING the manifest of stage $stage" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1
  fi
  if [ -z "$began" ]; then
    DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
    echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
    began=yes
  fi
  echo "STAGE $stage $(date)" >> "$LOG"
  for part in filters exact paper report; do
    JOBS=$($PY jobs $part --missing --stage "$stage" --out "$O" 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
    echo "PART $part $(echo "$JOBS" | grep -c .) jobs to do $(date)" >> "$LOG"
    [ -n "$JOBS" ] || continue
    echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one "$stage" {}
    LEFT=$($PY jobs $part --missing --stage "$stage" --out "$O" 2>/dev/null) || LEFT="the jobs of $part"
    if [ -n "$LEFT" ]; then
      echo "$LEFT" | while read -r n; do echo "MISSING $n" >> "$LOG"; done
      echo "ALLDONE $(date)" >> "$LOG"
      exit 1
    fi
  done
done
echo "ALLDONE $(date)" >> "$LOG"
