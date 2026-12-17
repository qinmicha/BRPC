#!/bin/bash
# v4.4 dim screen, particle-count check for dtheta >= 2 (batch fixed, phase reset, variant nofloor | mean only, query
# and history filters on the same streams and seeds):
#   H1024 = the runs' setting (history M = 1024, query M_QUERY = 65536);
#   H4096 = history M = 4096, same query count  -> is the history law at M = 1024 adequate?
#   Q16384 = history M = 1024, query 16384      -> is the query count converged (trend 16384 -> 65536)?
# The flat source does not depend on the history M; differences of distance - flat between the folders are the Monte
# Carlo error of the setting.  Resumable (a job whose JSON exists is skipped); jobs.txt per folder; log DONE / ALLDONE.
# Summaries: .venv/Scripts/python -m calib.recall.dim_summarize --dir figs/recall/s02/v4.4dim_ess/H1024 --seeds $SEEDS
#            (and H4096, Q16384)
cd "$(dirname "$0")/../../.." || exit 1
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
SEEDS="1020 1021 1022"
WORKERS=4
M_QUERY=65536
export O=figs/recall/s02/v4.4dim_ess LOG=figs/recall/logs/s02_v44dim_ess.log
jobs() {
  for set in "H4096 4096 $M_QUERY" "H1024 1024 $M_QUERY" "Q16384 1024 16384"; do
    read -r name M MQ <<< "$set"
    for c in 5x5 5x2 2x2; do
      dx=${c%x*}; dt=${c#*x}
      for s in $SEEDS; do
        echo "$name/c${c}_fixed_s${s}_reset|--dx $dx --dtheta $dt --batch fixed --seeds $s --phase reset --particles $M --M_query $MQ --s2 nofloor --cov mean"
      done
    done
  done
}
for d in H4096 H1024 Q16384; do
  mkdir -p "$O/$d"
  jobs | grep "^$d/" | sed "s|^$d/||" > "$O/$d/jobs.txt"
done
echo "START $(date)" >> "$LOG"
jobs | xargs -P "$WORKERS" -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; [ -s "$O/$n.json" ] && exit 0
  .venv/Scripts/python -m calib.recall.dim_screen $o --json "$O/$n.json" > "$O/$n.txt" 2>&1
  echo "DONE $n rc=$? $(date)" >> "$LOG"' _ {}
echo "ALLDONE $(date)" >> "$LOG"
