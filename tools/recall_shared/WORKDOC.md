# v5.27: what was built and how to run it

Specification: `docs/notes/v527_spec.md` (binding). The part of the simulator's error that is the same in every regime is learned from closed regimes and taken out of the responses, in v5.24's particle filter
for several calibration parameters and, as a comparison, in the paper's own code.

## Files

| file | content |
|---|---|
| `shared.py` | the archive: least squares over the box, groups by BIC, basis size by marginal likelihood, b^ and v by the rules SJ, SH, AVG |
| `filters.py` | v5.24's loop (`tools/recall_multi/filters.run`, number for number) with births, the archive, the corrected likelihood and the forecast |
| `streams.py` | cells V<d>_<share> and V5U, V5W, V5R, V5I, V5T, V5M, V5Q; S and D from `tools/recall_multi/streams.py` with their noiseless responses |
| `paper.py` | the paper's code batch by batch, with the correction by its own restarts (own) or shown what our filter was shown (ours) |
| `arms.py` | arms and streams per cell, records, groups against regimes |
| `decisions.py` | the settings that v5.24's final report decides, filled in on 2026-12-25 with their reasons and the report's digest |
| `scores.py`, `readings.py`, `report.py`, `summary.py` | errors, the readings as written, the report; outside the manifest's key |
| `precheck.py` | the constants of the code against the specification's sentences |
| `run_v527.py` | jobs, manifests (freeze records) of the two stages, guards |
| `test_v527.py`, `faults_v527.py` | checks; faults that the checks must catch |

## Before the study starts

1. `decisions.py` is filled in from v5.24's report: the gate holds, candidate G0 (the stop rule failed), B-BRPC-F with hazard 0.02 at 16,384 particles joins the paper's configurations. The study refuses to
   start if that report is another file, or if calib/ or the imported files of `tools/recall_multi/` are not those in v5.24's manifest. `t_runner` compares the decisions with the report.
2. Commit (`git add -f` for the launcher, its folder is ignored), launch when no other study runs.

## Run

From the repository root, with `PYTHONPATH=.` and one thread:

    .venv/Scripts/python -m tools.recall_shared.test_v527 [check ...]
    .venv/Scripts/python -m tools.recall_shared.faults_v527 [number | from-to ...]
    bash tools/mac/job.sh start v527 -- bash figs/recall/logs/s27_v527_run.sh

The launcher is the study: stage 1 into `figs/recall/s27/stage1`, then, unless stage 1's report ends the study (`STOP` in the log), stage 2 into `figs/recall/s27/stage2`. One file per stream and arm; the same
command resumes. `BRPC_V527_WORKERS` sets the parallel jobs (6), `BRPC_V527_STAGES` ("1", "2") a single stage. A development launch needs both variables, seeds 9530-9543 and 9700-9799 only:

    BRPC_V527_DEV="--streams 2 --visits 2 --length 5 --unseen 3" BRPC_V527_OUT=<folder> bash figs/recall/logs/s27_v527_run.sh

`--only CELL,CELL` restricts a development launch to some cells, for timing; there is no report then. In development stage 2 runs behind any report of stage 1.

If a job fails the log has `MISSING <job>` and the later parts do not start. An interruption needs only the same command again. The manifest's key covers what makes records (`run_v527.RUNS` and `USED`, calib/,
constants, decisions, seeds, library versions): a change there forces a full rerun of the stage, and of stage 1 before stage 2. A mistake in `scores`, `readings`, `report`, `summary` or `precheck` can be repaired
and committed without a rerun: delete the stage's `report.json` and `report.md`, launch again; the report names every such file that is not as it was at the launch.

## Choices where the specification leaves room

1. The candidate C is G0, so the extra arms are G0+SH, G0+AVG and G0+b. G0 and GM with and without SJ run in every cell; "both filters" in a reading means these two. The split into filter, memory and
   correction ends at GM+SJ whatever C is; to G0+SJ it has no memory part. Beside P the report names BRPC-F at 16,384, the configuration without a detector.
2. A segment's end (`filters.segment_end`) is found after the batch is weighted, so b^ changes from the next batch on; R2+SJ, which is told the change, closes the segment before the batch.
3. `E+SJ` is shown the responses and noise scales of G0+SJ's FIRST repetition, and the gate compares it with that run only; G0 against E uses both repetitions.
4. `P+SJ ours` is shown those of G0+SJ at the larger budget, first repetition; it is computed again in the paper's job, which costs 7 s per arm.
5. The estimate that the paper's code reports before a restart is clipped to the box where it starts the archive's search; the search has 512 other starts, so this changes a result only by chance.
6. "Better than the constant prior mean" is a condition on the ratio alone (below 1), at both budgets.
7. The largest upper end over all configurations and readings is one condition of P per budget; the report prints every configuration's error.
8. A reading's response part uses the response of the paper's runner; it has no clipped reading.
9. V5T: every visit of a regime has its own target and all have to pass the ambiguity rule, the later visits also the distance rule against the other regimes' targets.
10. The realised share comes from 4,000 uniform rows per stream: the regimes' discrepancies left by the projection, one-way random effects. For V5T it is that of the first visits.
11. `extra` in a record is the correction's own simulator work per batch (parameter vectors x rows): the searches behind theta^ and the groups. It is not in the filter's own counts.
12. After the start of stage 1 (2026-12-25, 08:30) and before any result was read a second review led to eight corrections of what reads the records; the list is in the specification's head (CORRECTED), in
    `report.CORRECTED` and in every report. Behind a failed gate `readings.stage1` returns G alone (`shown` = []), `stage2` drops the cells of d = 3 (`shown`: the cells the report may print).
    `scores.own_rows` tells from the ends of the archived segments (`history` in a record) at which batches the archive may hold rows of the running visit; it is cautious by at most the batches between a
    segment's end and the batch at which it was found. `scores.foreign` is the ratio over the other batches, `readings.without_own` the table, `readings.borrowed` the sentence that it limits: U and F
    count there only if every upper end (W5 in V5U, W3 in V5_55) is below 1 without these batches too; the verdicts of U and F stay what they are. `scores.drift` makes V5T's b again from the seed.
    `readings.spared` is every no-harm reading: `met` and `harm` by filter, `state` its words (no harm, no harm not shown, harm).
13. C's size in words needs the interval on one side of 0.85 for both filters at both budgets (`readings.size`); otherwise the sentence has the numbers alone. What the gain may be called is one of four
    sentences by U and F (`readings.BORROWED`). F has kept its limit on the ratio, 0.90 on W3.
14. N has 32 conditions for each filter and a verdict for each (`readings.harmless`, `met`). The stop rule asks the candidate's. Where a filter missed N, `readings.marked` puts "(missed N at d = 5)" behind its
    correction in every sentence of the outcome and every line of the report below it; stage 2 takes stage 1's verdicts from stage 1's `report.json` and adds its own at d = 3, which ends nothing. In
    `report.json` only the outcome's sentences are marked; `missed` stands beside the numbers. Rule H asks of C+SH only the conditions that N puts to C+SJ, as before.
15. The two rules that were changed after the development results were known (C, STOP) stand in every `report.md` and `report.json` by themselves (`report.CHANGED`); `precheck` compares their numbers with the specification's.

## To know

- W5 mixes the shared error with recall of the regime's own part through b^; V5U and the first visits tell them apart, except where a segment was closed too early and put the running regime's own rows
  into the archive. Development, G0+SJ, smaller budget, one run: 10 of 168 segments of V5U (12 streams), 2 % of its batches; without them W5 is 0.759 [0.657, 0.869] instead of 0.765 [0.657, 0.882]
  (GM+SJ 0.767 instead of 0.765); in the main cell 12 of 160 first visits (40 streams), W3 0.954 [0.810, 1.130] instead of 0.947 [0.810, 1.113].
- V5T's b turns by 90 degrees at constant size in expectation only: over 60 development seeds 63 to 114 degrees, size at the end 0.69 to 1.41 of that at the start.
- On the factory's rows the correction is negative (pilot): nothing is common to the levels, the response at new levels is 1.01 and 1.00 of that from own rows only. The report says so.
- A line and the lowest cosine are nearly collinear (correlation -0.99). The generator's mean squares 0.327 x share are expectations over coefficients, not of every curve.
- The simulator's least squares over a regime converges slowly when the residuals are large; `Search.locally` therefore runs until it stands still (the pilot stopped after eight steps, targets off by about 0.01). Where that
  moves a regime over the ambiguity rule the stream is another one than the pilot's (seed 9533).
- Single segments that settle in a wrong basin dominate the mean errors; read the medians and the worst streams beside the ratios.
  In development one such stream (V5_00, seed 9700, smaller budget) makes GM miss N in half of the resampled studies; G0 meets it in 0.98. GM alone settles there too in one of two runs, but the
  correction is worse in both (W5 0.227 and 0.224 against 0.116 and 0.187).

## Time

Processor seconds per run, one thread, on the loaded machine, V5_55 (smaller / larger budget): G0 1.8 / 3.9, GM 2.1 / 4.3, with SJ 4.1-4.3 / 6.0-6.3, SH 4.4 / 6.3, AVG 4.3. The paper's code: B-BRPC-F 36 s at
8,192 and 66 s at 16,384 particles, the others 7 and 15 s; neither the correction nor hazard 0.02 adds anything visible. Streams: 2-10 s, V5U, V5T and V5R about 20 s (many regimes are drawn before one passes the ambiguity rule).
Stage 1 about 8.4 h of processor time (1.4 hours on six workers), stage 2 about 13.0 h (2.2 hours). The checks take 6 minutes, the faults 35, a development launch with one stream per cell 22 (one worker).
`t_smoke` reads the folder of a finished development launch, named in `BRPC_V527_SMOKE`; without it the check is skipped.
