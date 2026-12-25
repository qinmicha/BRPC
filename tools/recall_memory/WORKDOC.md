# v5.25: a remembered discrepancy

Specification: `docs/notes/v525_spec.md`; the amendment at its end overrides the text above it. Reasons for the corrections: consultation 52 in the consultation log of `docs/notes`.

**Question.** One batch ahead, does the discrepancy remembered from earlier visits of a level predict the response better than the paper's methods, on the plant's R4 and R20 streams?

## What was built

| file | what it holds |
|---|---|
| `streams.py` | the study's, the development and the reserved streams; row ids; the repeated observation (t = 47 and t = 180); both ways between raw and standardised revenue |
| `kernel.py` | the law of the discrepancy, l = 0.96 and rho = 0.0144, the likelihood that gave them (mode 0) and the same fit on a stream's first segment |
| `laws.py` | the LOCAL and BORROW laws of theta: v5.22's particle filter as it is (imported), and the 1,201-point grid beside it as a reference |
| `memory.py` | the forecast (mixture of Student-t laws), the memory of closed segments, the check of the history, arms 1-4, references S, O, V, control W, sensitivity arms 1k and 3k |
| `paper.py` | B-E, C-E and RRA at noise 0.05 and 0.10 through the runner of the earlier comparison, prediction on; theta compared with the saved runs number for number; the pre-flight |
| `scores.py` | strata, the three measures, the best configuration, paired ratios, gates, coverage; the six readings and their verdict |
| `report.py` | `tables.md`: readings with raw numbers first, the whole stream beside the primary result, then all tables |
| `run_v525.py` | manifest, jobs, one job, precheck, preflight; guards and freeze record as in `tools/recall_nine` |
| `pilot.json` | the design pilot's numbers on six development streams, for the check of the reproduction |
| `test_v525.py`, `faults_v525.py` | the checks, and faults that each of them has to notice |

Imported and not to be edited during the study: `tools/recall_compare/{__init__,emulators,particles}.py`, `tools/recall_nine`, `recall_refit`, `recall_grid`, `recall_const`, `recall_emulator`, `recall_explore`, `calib`, `tools/compare_brpc_plantsim.py`. Their digests are in the manifest.

**Frozen by agreement:** the three files of `tools/recall_compare` that the study imports, `__init__.py`, `emulators.py` and `particles.py`. Nobody changes them until the study has ended; a changed byte stops the jobs that
have not started. `tools/recall_compare/ours.py` is not one of them: `t_laws` alone reads it, to compare the theta laws. An edit there can fail that check and cannot touch the study, whose jobs neither import it nor ask
that it is committed.

## How to run it

From the repository root, with the variables `OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.`:

```
.venv/Scripts/python -m tools.recall_memory.test_v525                  all checks (development streams alone)
BRPC_V525_QUICK=1 .venv/Scripts/python -m tools.recall_memory.test_v525     the same on short streams
.venv/Scripts/python -m tools.recall_memory.faults_v525                the injected faults
```

A development launch, end to end, in any folder outside `figs/recall`:

```
BRPC_V525_DEV="--seeds 1083 1084 1085 --splits 1" BRPC_V525_OUT=/some/folder BRPC_V525_WORKERS=1 bash figs/recall/logs/s25_v525_run.sh
BRPC_V525_SMOKE=/some/folder .venv/Scripts/python -m tools.recall_memory.test_v525 t_smoke
```

The pre-flight, four to six minutes: the paper's six configurations on the paper's own stream (particle seed 0, not a scored stream), theta against the saved records, bit for bit, no score printed:

```
.venv/Scripts/python -m tools.recall_memory.run_v525 preflight
```

The launcher runs it as its first part; if it fails, no other job starts.

The study (only after everything it reads is committed; the launcher is in an ignored folder, so `git add -f`):

```
bash tools/mac/job.sh start v525 -- bash figs/recall/logs/s25_v525_run.sh
```

Two workers by default; `BRPC_V525_WORKERS` may be 1 or 2, anything else is refused. One result file per stream and method in `figs/recall/s25`; the same command resumes. A folder that holds results but no
`manifest.json` is refused: no new manifest is made beside them. Read `figs/recall/s25/tables.md`.

Time, from two development launches on six streams with one worker while other jobs were running: ours 67 to 105 s (R4) and 28 to 40 s (R20) a stream, the paper's six configurations 380 to 474 s and 158 to 192 s. For the
60 streams that is 5.3 to 6.8 h of computing, 2.7 to 3.4 h with two workers, after four to six minutes for the pre-flight. All checks take about 40 minutes, the faults about 40. That launch reproduced the pilot: our arms on every stratum to 1e-9 when scored as there (the two copies in memory and scores), within 0.1 % on
PRED as specified now, the paper's theta trajectories exactly and its RMSE to 1e-9.

## Readings of the text where it left a choice

- A borrowed row whose other copy is in the segment or in the batch to forecast is dropped before the check as well as before the forecast, for O, V and W too.
- The kernel without mode 0 is fitted after the last batch of the first segment. So when 1k and 3k forecast the first batch after it, they know that the segment has ended, which no other method is told before the
  responses arrive. Its comparison leaves out, for all four arms, the forecasts of the first segment and of that first batch; it is printed in all three measures.
- If all readings hold, the specification's sentence would credit the memory with the whole advantage of arm 4 over Best. The report credits it with the step from arm 1 to arm 4 (arm 3 against arm 1 beside it), and where
  arm 4 is not better than arm 1 from the second batch on, it says that memory did not help. The four numbers of the specification are still in the sentence.
- The check against the grid covers arms 1-4 and S, O, V, W; the 1 % are of the particles' RMSE.
- A stop inside 1k or 3k leaves that arm out of the stream with its reason, and the job goes on. The report prints the count and the streams; its table for these arms is then of the other streams. In arms 1-4, S, O, V and W
  a stop ends the job.
- The systematic draw that thins the mixture to 128 particles goes through them in the order of theta. In the order of their numbers, as in the pilot, it moved interval ends by up to 0.14 and missed the
  specification's own limit of 0.005; in the order of theta by at most 0.0023 on six development streams. Reference S has no rows and a wide mixture, where 128 particles reach 0.0057: it uses all 1,024. Point forecasts and readings do not depend on it.
- W's share is taken over all batches in which a wrong level could be offered.
- Measure c on a stratum divides by the root mean square of the responses of that stratum.
- The comparison with the saved theta runs happens inside the study's own jobs, because those runs are on scored streams. The checks compare prediction on and off on development streams.
