#!/bin/bash
# The companion of v5.12 on the delivered PlantSim panels: v5.21's frozen nine-feature ensembles on the grid filter (specification
# docs/notes/v521_companion_spec.md, binding; consultation 45 of the consultation log in docs/notes; workdoc "v5.21 nine-feature ensembles with fresh training
# seeds", whose part "The companion after the delivery" is the procedure).  v5.12 stays as it is and is the primary evaluation: ITS freeze procedure and ITS
# launch come first, and this launcher refuses to start before them.
# Two parts, one after the other; the second starts only when every JSON of the first is there:
#   filter  120 jobs   <R4 | R20 | P4 | P20>_s<panel's seed>_k<split id> (seeds 1090-1092, splits 500-529): one stream of a panel under A, B and the 20 ensembles
#   report    1 job    report.json, then report.md (read this one, its first sentence is the verdict)
# What it starts from, checked at the launch and again by every job; anything else is refused:
#   networks  figs/recall/s21/freeze.json and E's files, committed, with the digests it names, and code, both specifications and data as in that record
#   panels    data/plantsim_v512/panels.csv, verified against v5.12's manifest and with v5.12's code as in its tag recall-v5.12-frozen
#   files     calib, the six packages tools/recall_*, both specifications, the data files and both launchers equal to HEAD (git add -f for the launchers)
# and at the first launch only:
#   order     the START line of v5.12's FULL study (1080 runs: every arm, every version) on this very file in figs/recall/logs/s12_v512_run.log
# "python -m tools.recall_nine.run_companion ready" checks all of it but the panels and v5.12's start, at any time before the delivery; it also reads E's files and
# asks the filter jobs' own guard about them.
#   BRPC_V521C_WORKERS  parallel jobs, default 6
#   development only (all four together, "DEVELOPMENT" in the START line): BRPC_V521C_NETWORKS, the folder of a DEVELOPMENT run of s21_v521_run.sh;
#   BRPC_V521C_PANELS, a file of "python -m calib.recall.panels_v512 generate" with v5.12's development seeds; BRPC_V521C_SPLITS, splits per panel, 1 to 10 (ids
#   from 900 on); BRPC_V521C_OUT, a folder outside figs/recall/s21 and s21_companion (the log is then <folder>/s21_companion_run.log).
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v521c -- bash figs/recall/logs/s21_companion_run.sh
# Output in figs/recall/s21_companion, log and rerunning as in s21_v521_run.sh: one <job>.json per job, written only at its end; a job whose JSON exists is
# skipped; START, PART, DONE <job> rc=<code>, MISSING <job>, ALLDONE; exit code 1 if a JSON is missing, and then no report, so a failed job never ends as a
# verdict.  The report, and what to do when a file, a launcher's mode or a library changed during the launch: as there.  The log never holds a result.  Stop it with
# "job.sh stop v521c".
# Internal: "s21_companion_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s21_companion_run.sh
CODE="calib tools/recall_nine tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v521_spec.md
  docs/notes/v521_companion_spec.md physical_data.csv factory_aggregated.npz nn_std.bundle.joblib figs/recall/s06/tuned_v56_wflat0.25.json $SELF
  figs/recall/logs/s21_v521_run.sh"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_nine.run_companion"
WORKERS=${BRPC_V521C_WORKERS:-6}
O=${BRPC_V521C_OUT:-figs/recall/s21_companion}
stop() { echo "s21_companion_run.sh: $* Nothing started." >&2; exit 1; }
there() { [ -s "$O/$1.json" ] && { [ "$1" != report ] || [ -s "$O/report.md" ]; }; }      # has this job ended?  The report's text comes after its record
nset=0; for v in NETWORKS PANELS SPLITS OUT; do eval "[ -n \"\${BRPC_V521C_$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -ne 0 ] && [ $nset -ne 4 ] && stop "a development run needs BRPC_V521C_NETWORKS, _PANELS, _SPLITS and _OUT together."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s21_companion_run.log; else KIND=""; LOG=$O/s21_companion_run.log; fi

if [ "${1:-}" = --one ]; then         # one job
  there "$2" && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V521C_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=(--study); else MAN=(--networks "$BRPC_V521C_NETWORKS" --panels "$BRPC_V521C_PANELS" --splits "$BRPC_V521C_SPLITS"); fi
# panels, networks, v5.12's start, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" "${MAN[@]}" 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the panels, the networks, the order after v5.12, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT networks $BRPC_V521C_NETWORKS panels $BRPC_V521C_PANELS splits $BRPC_V521C_SPLITS out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in filter report; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null)
  [ -n "$JOBS" ] || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    there "$n" || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
