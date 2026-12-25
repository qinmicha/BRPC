# v5.24, stage 1: what was built and how to run it

Specification: `docs/notes/v524_spec.md` (binding, with its two amendments); formulas: `docs/notes/v524_derivation.md`. A particle filter for several calibration parameters whose jump part is a guided,
properly weighted sample, with stored regimes as jump prior (GM) or as proposal (GP), against exact filters, arms that are given the change points, and the paper's own code.

## Files

| file | content |
|---|---|
| `model.py` | simulator families, small motion, batch likelihood with its cost counters |
| `streams.py` | families S, D, N, U and the factorised test family F; noise rule; windows |
| `jump.py` | search, frozen proposals (profile, Student), weighted draws, blind draws |
| `filters.py` | the filter: G0, G0+, GP, GM, GS, B, R2, R3; store; random number index |
| `integrals.py` | the gate's repeated jump integrals against a reference from another proposal, on fixed development batches |
| `exact.py` | tensor grid (d <= 3) and the exact filter of the factorised family (any d) |
| `review_arms.py` | R1, V1, V2: the independent review's code, copied unchanged |
| `paper_arms.py` | the paper's code (own checks: `test_paper_arms.py`); connected in `arms.py` |
| `arms.py` | arms per cell, records, runs of the paper's code |
| `scores.py`, `readings.py`, `report.py` | errors and paired bootstrap; G, S, M, N, U, P as written; the report |
| `run_v524.py` | jobs, manifest (freeze record), guards |
| `test_v524.py`, `faults_v524.py` | checks; faults that the checks must catch |

## Run

From the repository root, with `PYTHONPATH=.` and one thread:

    .venv/Scripts/python -m tools.recall_multi.test_v524 [check ...]
    .venv/Scripts/python -m tools.recall_multi.faults_v524 [number | from-to ...]
    bash tools/mac/job.sh start v524 -- bash figs/recall/logs/s24_v524_run.sh

The launcher is the study: it starts from committed files only (it lies in an ignored folder: `git add -f`), writes one file per stream and arm to `figs/recall/s24`, resumes by the same
command, and ends with `report.md`. `BRPC_V524_WORKERS` sets the parallel jobs (6). A development launch needs both variables and has seeds 9800-9899 only:

    BRPC_V524_DEV="--streams 2 --visits 2 --length 3 --unseen 3" BRPC_V524_OUT=<folder> bash figs/recall/logs/s24_v524_run.sh

If a job fails, the log has `MISSING <job>` and the later parts do not start.  An interruption (reboot, stop, full disk) needs only the same command again.  A failure that comes back
at every try needs a change of a file, and that forces a FULL rerun: every record carries the key of the manifest, the key contains the digests of all code files and of the
specification, and records of two versions are never mixed.  So: move `figs/recall/s24` away (do not delete it), repair, run the checks and the faults, commit, launch again.  What
the first launch had finished is computed again, about the hours under "Time".  Editing `test_v524.py`, `faults_v524.py` or this file changes no key.

## Choices where the specification leaves room

1. Random numbers: a generator per stream, repetition, run size, batch and purpose. G0, G0+ and GM have the same jump sample in every batch, GP until its first stored cloud.
2. A flat start is one guided sample of 4,096 points; it counts as a jump sample in the larger run (8 times).
3. The larger run (16 x stay, 8 x jump points) is made once per stream; clouds are part of the model and keep 256 atoms.
4. Student mixture (G0t, GMt; the specification does not state its search): searched from the best 512 of 2,048 points, as in its development. With the profile mixture's 64 of 256 its log evidence on single batches of S5 had a median
   standard deviation of 1.68 (0.035 with 512 of 2,048; seeds 9810, 9811), and it lost a mode on S5_9800. This makes G0t and GMt
   the dearest particle arms, 15 s a run against 1.8 s for G0.
5. The profiles keep 5 % of their mass spread evenly inside every coordinate, as in the design code; this is beside the 5 % uniform part of the proposal.
6. GS takes, at every batch, the archive that GM had at that batch on the next stream of the cell. "Gains like GM" = meets M's three limits against G0.
7. Evidence in the gate: mean and standard deviation (n - 1) over streams x repetitions.
8. R1, V1, V2, GS, G0t, GMt run at d = 5 in S and D only. A store "at a change" is one at the first batch of a segment.
9. If the gate fails, the report shows the gate and the costs and no other number.
10. Paper: plain BRPC-E is not run, because without a detector its theta is BRPC-F's number for number (checked); in S configuration 2 is configuration 1 (noise 0.2 in every batch), run once.
    The arms with true restarts and with constant hazard have our noise rule.
11. Amendment 1: configuration 3 is `P3-..` (8,192 particles, our noise rule) and `PT3-BRPC-F` (the same, given the true changes). Every paper arm has two readings, `mean` (theta as the paper's
    runner reports it) and `clipped` (the same clipped to the box). The best of configurations 1 and 2, over both readings too, stands beside P* in the same sentence. Where clipping changes
    nothing P* is named by the runner's number. The normalised mean is shown and decides nothing.
12. Amendment 2, budgets: at d = 5 an arm's name alone is 4,096/512, the name with `x4` 16,384/2,048 stay/jump points (start 16,384, random numbers of its own). Both budgets: X, B, G0, G0+, GP,
    GM, R2, R3, GS. The review's code (R1, V1, V2) and the Student mixtures keep their one size and stand beside the smaller budget. X and B at the larger budget have 24,576 particles: the first
    multiple of 4,096 that is not less than GM's evaluations with five clouds (fifteen in U), a Jacobian call counted as two; the same rule gives 8,192 and 12,288 at the smaller one.
    G0+ has 256 more stay particles per regime at either budget, because a cloud keeps 256 atoms.
13. The gate's conditions on the factorised family stay those of 4,096/512 ("as before"); the larger budget's distance to the exact filter there is printed.
14. Jump integrals: seeds 9880-9883, the first batch of segments 2, 3, 4, 5, chosen before anything was run. The integrals are int U L_t and int theta_k U L_t of all five coordinates; each has to
    meet both limits; the reference's standard error is held to 0.5 % for all six. The table shows the largest of the 24 per cell and number of points. The proposal is G0's (no stored clouds);
    with clouds and with the Student mixture the same is checked in `t_integrals`. The batches and random numbers are fixed, so the study repeats the result found in development:
    it was known to pass before the run, and the report says so in every row and in the outcome.
15. P* and the condition against all: every configuration that is not given the change points and has a run of its own, both readings: configurations 1 to 4 and the two arms with the constant
    hazard 0.02 (34 in S, 44 in D). The specification counts the constant hazard as a sensitivity in one place and lets P* range over "all configurations without change points" in Amendment 2; the
    second is followed, which favours the paper. "The best configuration with 1,024 particles" beside P* is chosen among configurations 1 and 2 and the constant hazard.
    `PT4-BRPC-F` is run because configuration 3 has its oracle too.
16. "GM better than the prior mean" in D: ratio of the pooled errors below 1, on W2 and W5, at both budgets, on the sixteen streams of P. The interval is printed.
17. GS: it "gains like GM" if it does so at one budget. The gain is called more than shrinkage only where, at both budgets, GM meets M's limits against G0, GS does not, and the interval of
    GM / GS lies below 1; GM / GS alone would also be small where a foreign archive only does harm.
18. "Not worse than the restart" needs the upper end below 1.10 at both budgets. The Monte Carlo share is printed for G0, GM and R2, the ratio without it for GM / G0.
19. If S fails, "clearly better" is not claimed even where every condition of P holds.

## To know before the study

- Jump integrals on the fixed batches (development, the numbers the study will repeat): reference 0.06 to 0.19 % relative standard error; the largest distance 2.1 combined standard errors (limit
  3) and 1.5 % (limit 5 %). A single sample of 512 points has a standard deviation of 4 to 36 % of the integral, one of 2,048 points 2 to 10 %.
- Monte Carlo share of the W5 RMSE (seeds 9870-9877): 0.35 and 0.25 for G0 in D5 at the two budgets, 0.35 and 0.15 in S5; it adds the share squared to the squared error.
- Family D at five parameters (same seeds): on first visits GM, G0 and R2 all have a larger error than the constant prior mean (0.51 to 0.55 against 0.47).
- Halving condition of the gate: on four full-length development streams per family (9850-9853) the ratio was 0.17 to 0.42 for G0, G0+ and GP in S3, D3 and N3 (limit 0.5), highest for GP in S3.
  The exact grid's own error (97 against 193 points: 0.0004 in S3) lifts it there from 0.24 to 0.31 for G0. One larger run per stream leaves room for chance on weak batches with two modes: on the
  short stream D3_9802 single larger runs of GP lie between 0.02 and 0.11 from the exact filter, the ordinary run at 0.11, and on three short streams with one larger run each the ratio was 0.76
  (0.44 with sixteen repetitions). The condition was left as written.
- The exact restart filter is not a floor for first visits in D3: on eight development streams (9860-9867) the exact filter without change points has 0.78 of its W1 RMSE, so GM / R2 was 0.76 there
  (R2 is at 1.01 of the exact restart filter, G0 at 0.99 of the exact filter without change points). On the design study's streams of the same seeds the exact ratio is 0.87.
- Configuration 3 is equal to X and B in particles, not in simulator evaluations: the paper's code asks for 24,576 parameter vectors per batch without several experts and for about 90,000 in the
  B- arms, repeats included. The report prints the counted numbers.
- Memory: a full-length D5 run of the paper's code with 16,384 particles peaks at 1.23 GB, so up to 7.4 GB with six workers and 3.7 GB with three (`BRPC_V524_WORKERS=3`).
- Distance to the exact filter in D3 (seeds 9850-9881, 32 streams, limit 0.25): on W5 0.21 for G0, 0.17 for G0+, 0.20 for GP, on W1 + W2 0.12 to 0.15. Single streams reach 0.41, so a gate that
  fails on a short development launch says little.

## Time

One full-length development launch (one stream per cell, seed 9850, one worker, machine shared with other jobs) took 37 minutes. Per job: particle arms 22 to 25 s at d = 3, 90 s in N5 and U5, 200 s in
S5 and D5; exact filter 9 s; larger runs 36 to 46 s; jump integrals 17 s (S5) and 30 s (D5) a batch; the paper's runs 360 s in S5, 500 s in D5 (B-BRPC-E with 16,384 particles alone 75 and 93 s).
The whole study: 8.8 processor hours (particle arms 4.3, paper 3.8, larger runs 0.4, exact 0.3, integrals 0.05), so 1.5 hours with six workers if they do not slow each other down, two to
three on a loaded machine.
