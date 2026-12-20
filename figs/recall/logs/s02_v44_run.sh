#!/bin/bash
# v4.4 screen launcher (workdoc section "v4.4 screen").  Usage, from anywhere:
#     bash figs/recall/logs/s02_v44_run.sh <batch>
# <batch>: batch1 | batch2_noise | batch2_noncyclic | batch2_cycle; jobs from figs/recall/logs/s02_v44_<batch>.jobs
# (lines "<condition>__<variant>|<screen options>", "#" comments).  One process per (job, seed), 6 at a time, one thread
# each; output figs/recall/s02/v4.4/<batch>/<job>__s<seed>.json (+ .txt with the printed tables).  A finished JSON is
# skipped, so a rerun resumes and a longer SEEDS list runs only the new seeds.  Each JSON is written to <name>.json.part
# and renamed when the run ends with rc 0, so a killed job leaves no partial JSON.  Log: figs/recall/logs/s02_v44_<batch>.log
# (START, DONE <job> s<seed> rc=..., MISSING <job> s<seed> for every job without its JSON at the end, ALLDONE); exit code 1
# if a JSON is missing, so tools/mac/job.sh does not call the run done.
# Overrides for smoke tests only (environment): V44_SEEDS (seed list), V44_OUT (output folder), V44_EXTRA (options
# appended to every job, e.g. "--particles 32"), V44_NSEG (--n_segments for jobs that do not set it), V44_P (workers).
# Other batches (opt-in): V44_JOBS (jobs file instead of figs/recall/logs/s02_v44_<batch>.jobs) with V44_OUT (required
# with V44_JOBS: refused without it) and V44_LOG, e.g. the v4.5 borrow batch:
#     V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs V44_OUT=figs/recall/s02/v4.5/borrow
#     V44_LOG=figs/recall/logs/s02_v45_borrow.log bash figs/recall/logs/s02_v44_run.sh borrow
# Summary: python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/<batch> --seeds $SEEDS
cd "$(dirname "$0")/../../.." || exit 1
SEEDS="${V44_SEEDS:-1020 1021 1022}"            # validation seeds of v4.4; extend here
B="$1"
JOBS="${V44_JOBS:-figs/recall/logs/s02_v44_${B}.jobs}"
[ -n "$B" ] && [ -f "$JOBS" ] || { echo "usage: $0 <batch> (jobs file figs/recall/logs/s02_v44_<batch>.jobs)"; exit 1; }
[ -z "${V44_JOBS:-}" ] || [ -n "${V44_OUT:-}" ] || { echo "$0: V44_JOBS needs V44_OUT (the output folder of that batch)"; exit 1; }
export O="${V44_OUT:-figs/recall/s02/v4.4/$B}"
export LOG="${V44_LOG:-figs/recall/logs/s02_v44_${B}.log}"
export COMMON="--particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44 ${V44_EXTRA:-}"
export NSEG="${V44_NSEG:-}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
mkdir -p "$O"
tr -d '\r' < "$JOBS" > "$O/jobs.txt"
echo "START $B seeds=[$SEEDS] $(date)" >> "$LOG"
grep -v '^\s*#' "$O/jobs.txt" | grep -v '^\s*$' | while IFS= read -r line; do
  for s in $SEEDS; do printf '%s|%s|%s\n' "${line%%|*}" "$s" "${line#*|}"; done
done | xargs -P "${V44_P:-6}" -d '\n' -I{} bash -c '
  set -f
  IFS="|" read -r n s o <<< "$1"
  f="$O/${n}__s${s}"
  [ -s "$f.json" ] && exit 0
  x=""
  if [ -n "$NSEG" ] && [[ "$o" != *--n_segments* ]]; then x="--n_segments $NSEG"; fi
  .venv/Scripts/python -m calib.recall.quick_theta_screen --seeds $s $o $x $COMMON --json "$f.json.part" > "$f.txt" 2>&1
  rc=$?
  if [ $rc -eq 0 ] && [ -s "$f.json.part" ]; then mv -f "$f.json.part" "$f.json"; else rm -f "$f.json.part"; fi
  echo "DONE $n s$s rc=$rc $(date)" >> "$LOG"' _ {}
missing=0
while IFS= read -r line; do
  for s in $SEEDS; do
    [ -s "$O/${line%%|*}__s${s}.json" ] || { echo "MISSING ${line%%|*} s$s $(date)" >> "$LOG"; missing=1; }
  done
done < <(grep -v '^\s*#' "$O/jobs.txt" | grep -v '^\s*$')
echo "ALLDONE $B $(date)" >> "$LOG"
exit $missing
