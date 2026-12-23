#!/bin/bash
# v5.20: ordinary refits of the PlantSim network in place of the one weight file (specification docs/notes/v520_spec.md, binding; consultation 42 of the
# consultation log in docs/notes; workdoc "v5.20 ordinary refits in place of the one weight file").  Exploratory: calib/, nn_std.bundle.joblib, v5.12
# and the other tools/ stay as they are; all new code is in tools/recall_refit/.
# Four parts, one after the other; a part starts only when every JSON of the one before is there:
#   fit      25 jobs   net_<seed>: the 20 networks of C (52000-52019) and the 5 of E (52020-52024), trained on simulator rows; no physical row is read
#   freeze    1 job    freeze.json: the digests of every network, of the file in use, of data, code and specification; refused after any filter job
#   filter  121 jobs   <R4 | R20 | P4 | P20>_s<stream seed>_k<split id> (seeds 3610-3612, splits 800-829) and mode0: one stream under every emulator; every
#                      job first compares all files of the freeze record with their digests
#   report    1 job    report.md (read this one, its first sentence is the verdict), report.json
# The study starts only from committed files: calib, the five packages tools/recall_*, the specification, the data files and this launcher equal to HEAD
# (it sits in a gitignored folder: git add -f; .DS_Store files do not count).  run_v520 checks that at the launch and at every job, and every job compares
# its code, data, constants, seeds and library versions with the folder's manifest, so an edit or an update during the study stops the jobs that have not
# started.
#   BRPC_V520_WORKERS  parallel jobs, default 6
#   development only (all five together, "DEVELOPMENT" in the START line): BRPC_V520_REFITS and BRPC_V520_NINE, training seeds of C and E from 9400 to 9499;
#   BRPC_V520_STREAMS, stream seeds from 9500 to 9599; BRPC_V520_SPLITS, splits per stream seed, 1 to 10 (ids from 900 on); BRPC_V520_OUT, a folder outside
#   figs/recall/s20 (the log is then <folder>/s20_v520_run.log).  A development run has ARTIFICIAL responses in training and streams: it tests the machinery
#   and the time and holds no score of a refit on the plant's rows.
# Run (detached, resumes after a reboot; job.sh saves these variables):
#   bash tools/mac/job.sh start v520 -- bash figs/recall/logs/s20_v520_run.sh
# Output in figs/recall/s20: manifest.json (seeds, constants, digests of code and data, versions, jobs; a later launch with others is refused), one
# <job>.json per job, written only at its end, its arrays <job>.npz and its text; a job whose JSON exists is skipped, so rerunning resumes.  Log: START
# (date, commit, uncommitted files, workers), PART <part>, DONE <job> rc=<code> <date>, MISSING <job>, then ALLDONE; exit code 1 if a JSON is
# missing: the later parts do not start, so a failed job never ends as a verdict (report.md without report.json: the report job was cut off while writing;
# run again).  The log never holds a result.  Stop it with "job.sh stop v520".
# Internal: "s20_v520_run.sh --one <job>" runs one job (the xargs workers).
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1
SELF=figs/recall/logs/s20_v520_run.sh
CODE="calib tools/recall_refit tools/recall_emulator tools/recall_grid tools/recall_const tools/recall_explore docs/notes/v520_spec.md physical_data.csv
  factory_aggregated.npz nn_std.bundle.joblib figs/recall/s06/tuned_v56_wflat0.25.json $SELF"
PY=".venv/Scripts/python -W ignore::FutureWarning -m tools.recall_refit.run_v520"
WORKERS=${BRPC_V520_WORKERS:-6}
O=${BRPC_V520_OUT:-figs/recall/s20}
stop() { echo "s20_v520_run.sh: $* Nothing started." >&2; exit 1; }
nset=0; for v in REFITS NINE STREAMS SPLITS OUT; do eval "[ -n \"\${BRPC_V520_$v:-}\" ]" && nset=$((nset + 1)); done
[ $nset -ne 0 ] && [ $nset -ne 5 ] && stop "a development run needs BRPC_V520_REFITS, _NINE, _STREAMS, _SPLITS and _OUT together."
if [ $nset -eq 0 ]; then KIND=--study; LOG=figs/recall/logs/s20_v520_run.log; else KIND=""; LOG=$O/s20_v520_run.log; fi

if [ "${1:-}" = --one ]; then         # one job
  [ -s "$O/$2.json" ] && exit 0
  $PY run "$2" --out "$O" $KIND > "$O/$2.txt" 2>&1
  echo "DONE $2 rc=$? $(date)" >> "$LOG"
  exit 0
fi

case "$WORKERS" in ''|*[!0-9]*|0) stop "BRPC_V520_WORKERS $WORKERS is not a number >= 1." ;; esac
if [ $nset -eq 0 ]; then MAN=--study
else MAN="--refits $BRPC_V520_REFITS --nine $BRPC_V520_NINE --streams $BRPC_V520_STREAMS --splits $BRPC_V520_SPLITS"; fi
# seeds, folder, committed files, the specification's constants and the manifest: written once, checked on every later launch
if ! err=$($PY manifest --out "$O" $MAN 2>&1 >/dev/null); then
  echo "$err" >&2
  stop "the seeds, the folder, the committed files, the precheck or the manifest was refused (words above)."
fi
dev=""
[ $nset -ne 0 ] && dev=" DEVELOPMENT refits $BRPC_V520_REFITS nine $BRPC_V520_NINE streams $BRPC_V520_STREAMS splits $BRPC_V520_SPLITS out $O"
DIRTY=$(git status --porcelain --no-renames --untracked-files=all -- $CODE | grep -Evc '/\.DS_Store"?$')
echo "START $(date) commit $(git rev-parse HEAD) dirty $DIRTY workers $WORKERS$dev" >> "$LOG"
for part in fit freeze filter report; do
  JOBS=$($PY jobs $part --out "$O" 2>/dev/null)
  [ -n "$JOBS" ] || { echo "MISSING the jobs of $part" >> "$LOG"; echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
  echo "PART $part $(echo "$JOBS" | grep -c .) jobs $(date)" >> "$LOG"
  echo "$JOBS" | xargs -P "$WORKERS" -I{} /bin/bash "$SELF" --one {}
  missing=0
  for n in $JOBS; do
    [ -s "$O/$n.json" ] || { echo "MISSING $n" >> "$LOG"; missing=1; }
  done
  [ $missing -eq 0 ] || { echo "ALLDONE $(date)" >> "$LOG"; exit 1; }
done
echo "ALLDONE $(date)" >> "$LOG"
