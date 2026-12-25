#!/bin/bash
# v5.24, stage 1: particle filter with a guided jump part and stored regimes, several calibration parameters (specification docs/notes/v524_spec.md, binding; consultations 51 and 53
# of the consultation log in docs/notes; how it is built: tools/recall_multi/WORKDOC.md).  Synthetic streams only; calib/ and the other tools/ stay as they are.
# Six parts, one after the other; a part starts only when every result file of the one before is there:
#   filters  200 jobs   <cell>_<seed>: one stream, its own record and every particle arm of its cell, two runs each (five parameters: at two budgets)
#   exact    120 jobs   <cell>_<seed>_E: the exact filter, without change points and with restarts (three parameters; the factorised family)
#   large     36 jobs   <cell>_<seed>_x16: the gate's runs with 16 times the stay particles and 8 times the jump points
#   integrals  8 jobs   <cell>_<seed>_J: the gate's repeated jump integrals on development batches fixed before the run (five parameters, families S and D)
#   paper     32 jobs   <cell>_<seed>_P: the paper's code, five parameters, families S and D
#   report     1 job    report.json, then report.md (read this one)
# The study starts only from committed files: calib, tools/recall_multi/*.py (without the checks), the specification and this launcher equal to HEAD (the launcher sits in a
# gitignored folder: git add -f).  run_v524 checks that at the launch and at every job, and every job compares code, constants, seeds and library versions with the folder's
# manifest, so an edit or an update during the study stops the jobs that have not started.  After an edit: restore the file.  After "chmod +x" on this launcher, which git
# counts as a change: chmod 644.  After a library update: bring back the versions that manifest.json names.  Then the same command again; finished arms stay.
#   BRPC_V524_WORKERS  parallel jobs, default 6
#   development only: BRPC_V524_DEV, the settings of a development launch for run_v524 manifest, and BRPC_V524_OUT, a folder outside figs/recall/s24, both together
#   ("DEVELOPMENT" in the START line; the log is then <folder>/s24_v524_run.log).  For example BRPC_V524_DEV="--streams 2 --visits 2 --length 3 --unseen 3"
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v524 -- bash figs/recall/logs/s24_v524_run.sh
# Output in figs/recall/s24: manifest.json (a later launch with other seeds, constants, digests or versions is refused), one <cell>_<seed>_<arm>.json per stream and arm,
# written only at the arm's end, and <job>.txt with the job's words; an arm whose JSON exists is skipped, so rerunning resumes.  Log: START (date, commit, uncommitted files,
# workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a file is missing: the later parts do not start.  report.md is written
# after report.json, and a report job begins by removing both.  To make the report again: delete both, the same command.  The log never holds a result.  Stop it with
# "job.sh stop v524".
# Internal: "s24_v524_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s24_v524_run.sh
CODE="calib tools/recall_multi docs/notes/v524_spec.md $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_multi.run_v524"
WORKERS=${BRPC_V524_WORKERS:-6}
O=${BRPC_V524_OUT:-figs/recall/s24}
stop() { echo "s24_v524_run.sh: $* Nothing started." >&2; exit 1; }
if [ -z "${BRPC_V524_DEV:-}" ] && [ -z "${BRPC_V524_OUT:-}" ]; then KIND=--study; LOG=figs/recall/logs/s24_v524_run.log
elif [ -n "${BRPC_V524_DEV:-}" ] && [ -n "${BRPC_V524_OUT:-}" ]; then KIND=""; LOG=$O/s24_v524_run.log
else stop "a development run needs BRPC_V524_DEV and BRPC_V524_OUT together."; fi

if [ "${1:-}" = --one ]; then         # one job
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V524_WORKERS $WORKERS is not a number >= 1." ;; esac
# settings, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $KIND ${BRPC_V524_DEV:-} 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the settings, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ -z "$KIND" ] && dev=" DEVELOPMENT $BRPC_V524_DEV out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in filters exact large integrals paper report; do
  JOBS=$($PY jobs $part --missing --out "$O" 2>/dev/null) || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs to do $(date)" >> "$LOG"
  [ -n "$JOBS" ] || continue
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  LEFT=$($PY jobs $part --missing --out "$O" 2>/dev/null) || LEFT="the jobs of $part"
  if [ -n "$LEFT" ]; then
    echo "$LEFT" | while read -r n; do echo "MISSING $n" >> "$LOG"; done
    echo "ALLDONE $(date)" >> "$LOG"
    exit 1
  fi
done
echo "ALLDONE $(date)" >> "$LOG"
