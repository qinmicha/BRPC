# Plan for the new PlantSim data, version 2

DRAFT, 2026-12-29, levels corrected the same day (section 6). A plan only: no code, nothing frozen, no new row seen. It replaces v5.12 (docs/notes/v512_spec.md) as the main evaluation. v5.12's files, seeds 1090-1092 and splits 500-529 stay untouched.

**Main method (decided by the owner, 2026-12-30): MAIN = `mix learned`, SECOND = `mix rule`.** Whether a switching filter takes its place is decided after v5.42. Everything below says MAIN and SECOND.

## 1. Data and lock
- **As asked now** (plantsim_data_request.md): 3 panels of 1,200 rows, 200 at each of 5, 10, .. 30 min, random inputs, one run per input. No repeated runs. **Proposed instead: the levels 5, 10, 12, 15, 20, 25 min** (section 6); the rest of this plan is written for them.
- **Split, fixed now:** the panel with the lowest id is OPEN, all others are LOCKED. Repeated runs belong to the open part.
- **Lock.** Whoever runs PlantSim sends two files. The locked one is an encrypted archive; the passphrase goes to the owner alone, never into the repository, a chat or a session. On arrival the SHA-256 of both files is committed. The sender runs our format check on the locked file and returns pass or fail only.
- **Opening.** Code, specification, emulators, BRPC's configurations and this plan's choices are tagged and pushed. Then the owner types the passphrase. The launcher first checks tag, clean tree and SHA-256, then writes and commits an opening record; a second opening is refused. A crash may only be resumed with the same tag. The report is generated and committed whatever it says. The encryption is what makes this certain; the rest is a record.

## 2. Streams and arms
- One independent stream per panel, at **4 rows**: 24 visits of 12 batches, 6 levels, 18 returns, 1,152 rows, none used twice. This is primary. At **20 rows** the same panel gives 12 visits of 5 batches, 6 returns: the same rows again, so a second view and no further evidence.
- Arms: MAIN, SECOND, `reset` with each one's noise law (the share of borrowing), BRPC. No arm is told a change, a level or a return. Emulators: the five ensembles E, averaged per stream (primary), and A.
- BRPC: v5.37's way of choosing: 33 configurations, four readings, its own noise estimates. Two changes, since that list was made for another noise scale: its fixed sigmas become 0.05, 0.10, 0.20 (C-BRPC-F also 0.35), and v5.28's 14 configurations join, because one of them won on the old plant rows. The best for RET and for all batches are chosen on 12 redraws of the open panel, per emulator and batch size, two repetitions, then frozen.

## 3. Open part: what is measured, and what it may change
| measured | rule, fixed now |
|---|---|
| Plant noise: variance over repeated runs at fixed inputs, per level | Reported. If all repeats are equal, the plant has no noise at fixed inputs and the residual is emulator error alone; the report says so. |
| Residual at the true theta, by level and emulator: mean, mean square, tails, likeness within a batch | f* = the median over the levels of E's mean square, not below the plant noise variance, not above 0.01. MAIN and SECOND each run once more with floor f*, named secondary. **The floor of MAIN and SECOND stays 0.01 whatever is found**; 0.01 came from the emulator's held-out error (dim_real.py:100-103), not from plant noise. |
| Best-fitting theta in the box per level | Reported. The emulator is not corrected or trained again. |
| Levels too near a bound: less than 2 sd away, sd = 0.10 / (2 x slope) under E | Known from the emulator now, five ensembles E: 5, 10, 12, 15, 20 and 25 min pass, 5 min with the least room (2.5 to 3.5 sd); 30 min fails. A level that fails, such as 30 if the old request stands, leaves the primary score and gets its own line; the score with it always stands beside. |
| BRPC's configuration; spread of the ratios | The configuration is frozen. The spread is reported and changes neither sample size nor limits. |

Any other change of method is a new plan, and the locked part stays shut until that is frozen.

## 4. Score and claims
Primary score: **RET**, RMSE of theta over the first two batches of returns, 4 rows, E, levels inside the box. Ratios paired by stream, geometric mean, 95 % interval (Student's t on logarithms). In this order, ending at the first that is not below 1:
1. MAIN / BRPC, RET.  2. MAIN / its `reset`, RET: borrowing.  3. MAIN / BRPC, all batches.  4. MAIN / its `reset`, all batches.

SECOND gets the same sequence by itself, named secondary. Emulator A, 20 rows, SECOND / MAIN, the steps between 10 and 12 min and, if run, level 30 have intervals and no claim.

**Harm,** as loud as the gain: first visits, later batches and all batches against `reset` and BRPC; HARM where the lower end is above 1; "loss above 10 % excluded" only where the upper end is below 1.10.

**What would go against us:** claim 1 fails; claim 1 holds and 2 fails (the lead is the filter's, not history's); borrowing gains nothing inside the box; harm on first visits; 10 and 12 min taken for one another.

## 5. Sample size
Spreads are over redraws of the old rows, so new panels may differ more. Old numbers: v5.28's older filter, and `mix rule` of v5.38 (30 redraws A, 12 of one ensemble).

| ratio, RET without 30 min | old rows | SD of log | seen with probability about 0.8 if the true ratio is at most: 8; 12 locked panels |
|---|---|---|---|
| older filter / BRPC | 0.50 (A), 0.56 (E) | 0.73, 0.81 | 0.40; 0.49 (at SD 0.80) |
| `mix rule` / `reset rule` | 0.88 (A), 0.96 (E 52100) | 0.06, 0.07 | 0.92; 0.94 (at SD 0.07) |

- **With the present request two panels are locked. Two streams carry no claim:** both ratios would be printed, without interval or word.
- 12 locked panels are about the least for claim 1. **Claim 2 may well fail under E even then:** with level 30 the old ratio of `mix rule` to `reset rule` was 0.82, without it 0.96. Most of what borrowing gained there sat at the bound of the box.

## 6. Changes to the data request
Present request: 3,600 runs. The sender may already have started, so each change is a separate addition, in separate files.

| change | why | extra runs |
|---|---|---|
| a. Repeated runs: 10 inputs per level, 10 runs each, **every run with its own random seed** | the plant's noise. The one repeated input in the old file has twice the same revenue; a shared seed would show no noise | 600 |
| b. 10 more panels, 12 locked in all | without them no claim | 12,000 |
| c. **Levels 5, 10, 12, 15, 20, 25 min: 12 added, 30 left out** | keeps the pull of the bound out of the score, and has one short step where the response is steep | 0 where not yet run; 200 per panel already run |
| d. 20 rows with 3 visits per level: 300 rows a level | more returns at 20 rows; without it 6 per stream | 600 per panel, 7,800 for 13 |
| not advised: box to 40 min | does the same as c, but the emulators were trained on 1-30 min | about 700 training runs, and new emulators |

Recommended: a, b, c. The order if runs are dear: b, then c, then a.

**The levels.** An earlier draft put 27 in place of 30 and kept 25. That was a mistake: on the flat part two minutes hardly change the response. Checked on the 1,200 old inputs of mode 1 with the five frozen ensembles E: root mean square difference of the response between the two nearest levels (standardised units; the floor's sd is 0.10), and distance of the outer levels from the bound in sd of a first batch, each the least over the five:

| levels, min | smallest difference | between | lowest level | highest level |
|---|---|---|---|---|
| 5, 10, 15, 20, 25, 30 (as asked) | 0.189 | 25, 30 | 2.5 sd | 0 |
| 5, 10, 15, 20, 25, 27 (earlier draft) | 0.080 | 25, 27 | 2.5 sd | 2.3 sd |
| 4, 8, 13, 17, 22, 27 | 0.213 | 4, 8 | 1.8 sd | 2.3 sd |
| **5, 10, 12, 15, 20, 25** | **0.244** | 20, 25 | 2.5 sd | 4.1 sd |

- The last set is best on every count and is recommended. The third fails the rule of 2 sd at 4 min in four of the five ensembles.
- **Comparable with the old rows:** 15, 20 and 25 min, the flat part, stay as they are, and so do 5 and 10. Only 12 has no old rows; 30 has no new ones. Scores over all levels are not comparable with old ones, since the set and the steps differ.
- **12 min is new to every tuned part.** BRPC's configurations and our settings were never tried there; the emulators were trained over 1 to 30 min. 10 and 12 lie 2 min apart, just outside the 1.45 min within which our archive takes two regimes for one. v5.39 tests that step on synthetic streams.

## 7. The owner decides
1. MAIN: decided 2026-12-30, `mix learned` (against a switching filter: after v5.42).
2. Which additions to ask for, after asking what a run costs and what is already done.
3. Whether to open the locked part at all if only two panels are locked, or wait for more.
4. v5.12 and its companion were promised one run each on the 3 panels, reported whatever they say. Proposed: run both unchanged after the locked test. **With the new levels they cannot run:** the frozen loader (calib/recall/panels_v512.py) refuses a file with any level but 5, 10, .. 30, and wants exactly 3 panels with 200 rows at each. Changing it would break the freeze. Either the sender also runs 30 min for three panels (600 more runs) and we give v5.12 its own file without the rows at 12 min, or both are withdrawn openly, unrun.
5. Claim 1 against BRPC first, as here, or borrowing first.
6. Who holds the passphrase.
