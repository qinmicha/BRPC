# v5.26: a network that returns theta directly

Specification: `docs/notes/v526_spec.md`; the amendment at its end overrides the text above it, and the second amendment both. Reasons for the corrections: consultation 54 in `docs/notes/astra_consults.md`.

**Question (the owner's).** Why not train a model that predicts the arrival rate directly? Trained on the emulator's 1,600 simulator rows, is such an inverse network as good on the plant as the forward emulator in our particle filter, each batch alone or in the same filter? Exploratory, descriptive: nothing passes or fails, nobody is given a change point.

## What was built

| file | what it holds |
|---|---|
| `networks.py` | INV0 and INV10 (the likelihood ratio of a row, with theta as an input), NAIVE (theta from one row), FWD (the emulator's recipe, `recall_nine`); training, ensembles, T_N, the freeze guard |
| `streams.py` | PAPER, R4 and their development versions; what the arms see and what only the scores see; the check of the plant's rows |
| `laws.py` | alone, free (v5.22's particle filter, imported) and the grid beside it, for INV0, INV10, FWD, FWD10 and A |
| `scores.py` | RMSE, intervals, log score; the four readings with their limits and sentences; the particles' limit |
| `cross.py` | the cross-fit on simulator rows, batches from one fold |
| `report.py` | `tables.md`, the owner's question first |
| `run_v526.py` | manifest, jobs, guards, the comparison with v5.22's records |
| `test_v526.py`, `faults_v526.py` | the checks, and faults that each of them has to notice |

Of `tools/recall_compare` the study imports `particles.py` and `emulators.py` (and `__init__.py`), nothing else; their digests are in the manifest. `test_v526.theirs()` is the one place that imports its `ours.py`, `scores.py` and `streams.py`, to compare our small versions with them; an edit there can fail a check and cannot touch the study.

## How to run it

From the repository root, with `OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.`:

```
.venv/Scripts/python -m tools.recall_inverse.test_v526                 all checks (simulator rows and artificial responses alone)
.venv/Scripts/python -m tools.recall_inverse.faults_v526               the injected faults
```

A development launch, end to end, in any folder outside `figs/recall`, and the check of its folder:

```
BRPC_V526_DEV="--streams 3 --particles 3" BRPC_V526_OUT=/some/folder BRPC_V526_WORKERS=1 bash figs/recall/logs/s26_v526_run.sh
BRPC_V526_SMOKE=/some/folder .venv/Scripts/python -m tools.recall_inverse.test_v526 t_smoke
```

The study, only after everything it reads is committed (the launcher is in an ignored folder: `git add -f`):

```
bash tools/mac/job.sh start v526 -- bash figs/recall/logs/s26_v526_run.sh
```

One or two workers (`BRPC_V526_WORKERS`, default 2). Results in `figs/recall/s26`; the same command resumes. Read `figs/recall/s26/tables.md`. If v5.22's stage 1 has ended later than this run: delete `report.json` and `tables.md` and start the same command, and the paper's rows are in the table.

## Where the specification left a choice

- The cross-fit standardises the nine features on the fold's training rows; the response keeps the scale of the file in use (three constants of all 1,600 rows).
- A fold holds 5 to 13 rows per level, so no batch of 20 rows from one fold exists; the table says so.
- The noise of INV10 has random numbers of its own, so that a training seed gives the same start, order and validation rows for all kinds.
- An arm alone has no particle seed: its one run on PAPER stands beside each of the three.
- The particles' limit (0.02 min, RMSE over all batches) is applied per training draw and stream type. A draw that misses it is read on the grid for both arms of a comparison, with the words "grid, not read with particles" (second amendment); in the main table the grid's numbers stand for that draw. On PAPER such a draw has the same D for the three particle seeds, so it adds nothing to the SD over them.
- INV10 against FWD10 stands beside readings 1 and 2 and is no reading of its own.
- The paper's rows come from every particle seed that v5.22's stage 1 has. Free with A has to equal v5.22's record number for number; otherwise the report stops.

## State

2026-12-24: written and checked, **not run**: no network of this study has met a response of the plant. To be committed before the study: this folder and the launcher (`git add -f`).

- 2026-12-25, after the code review: the second amendment; a folder with results and no manifest is refused; at most two workers; reading 3 names both sides; checks with two training draws and from the laws through the records to the tables.
- Time of a full development launch (three R4 streams, three particle seeds, 200 epochs) with one worker on a busy machine: 37 min (cross-fit 7, training 7, PAPER 9, R4 13). With two workers about 20 min.
- The cross-fit of the study is made on simulator rows with fixed seeds, so its table is known already: 4 rows, the plant's six levels, RMSE 0.69 min (INV0), 0.78 (INV10), 0.59 (FWD), 0.57 (FWD10), 2.63 (NAIVE).
- On artificial responses with noise 0.10 INV0 is off by about 12 min (it was trained without noise; the pilot had 13.4). There its particles are up to 0.11 min from the grid, over the limit of 0.02, in two draws on PAPER and one on R4. Read on the grid in these draws, INV0 free is clearly behind FWD free (12.5 min on PAPER, 10.9 on R4).
- With A our path gives v5.22's development record on its stream R4, seed 9600, split 900, number for number (a single comparison by hand, not in the checks).
