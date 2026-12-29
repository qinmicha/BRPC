# v5.38: why learned noise gains nothing on the old plant rows

Exploratory diagnosis on the old 1,200 rows. No claim, no verdict, nothing tuned. Ratios are geometric means over redraws of the SAME rows; an SD here is a spread over redraws, not an uncertainty for new data. Reviewed once (2026-12-29) and corrected; the list is at the end.

Run: plant replay, 4 rows a batch, 24 visits of 12 batches, emulator A (30 redraws, 4840-4869) and one ensemble, E 52100 (12 redraws, 4840-4851). Code `tools/recall_noise_plant/`, all tables `figs/recall/s38/report.md`. `told` = the true mean square per level, not below the floor 0.01; `told low` = the same without the floor. Both know the truth and are no methods.

## Cause

1. **There is little to learn, because the assumed floor lies above the residual on most of the plant (measured).** The mean square residual at the true theta is below 0.01 = 0.10^2 at 4 of 6 levels on A and 5 of 6 on E, and `learned` can only go up from the floor. Even `told` changes RMSE over all batches by only -3 % (A) and -1 % (E). This does not hang on the emulator alone: at 15 to 30 min the standardised response itself, over all inputs, has an sd of 0.084, 0.037, 0.028 and 0.018, all below 0.10.
2. **The loss at returns is probably mostly the bound of the prior box, not the noise law as such.** 30 min is a level AND the upper bound. A posterior cut at 30 has its mean below 30, and the wider it is, the lower. `learned` believes 1.1 to 1.9 times the floor in the first batch, so it pays there. Without level 30, `learned` / `rule` at returns is 1.019 (A) and 0.999 (E) in place of 1.051 and 1.032. The flatness of the response alone does not explain it: 5 and 25 min are about as flat.
3. **On A a second part follows the 10 min level, where changes are found more slowly. Its cause is open,** and it rests on four visits.

| level, min | A: mean square / floor | A: slope per min | A: best fit in the box, min | E: mean square / floor | E: slope per min | E: best fit, min |
|---|---|---|---|---|---|---|
| 5 | 1.53 | 0.049 | 4.45 | 0.38 | 0.031 | 3.95 |
| 10 | 3.80 | 0.269 | 9.89 | 1.62 | 0.323 | 10.06 |
| 15 | 0.20 | 0.077 | 14.74 | 0.04 | 0.076 | 14.99 |
| 20 | 0.09 | 0.063 | 19.71 | 0.02 | 0.059 | 19.85 |
| 25 | 0.16 | 0.047 | 24.29 | 0.03 | 0.043 | 24.77 |
| 30 | 0.22 | 0.038 | 28.95 | 0.01 | 0.034 | 30.00 |

| RMSE against `rule`, prior `mix` | A: returns, batches 1-2 (SD of log) | A: the same without 30 | A: all batches | E: returns, batches 1-2 | E: without 30 | E: all batches |
|---|---|---|---|---|---|---|
| `learned` | 1.051 (0.068) | 1.019 | 1.000 | 1.032 (0.036) | 0.999 | 1.006 |
| `told` | 0.991 (0.069) | 0.989 | 0.974 | 0.999 (0.012) | 1.000 | 0.991 |
| `told low` | 0.942 (0.084) | 0.998 | 0.954 | 0.922 (0.134) | 1.074 | 0.976 |

**The bound, by arithmetic.** A normal law around the best fit, with the believed variance and four rows, cut at 30, against the recorded mean error in batch 1 of returns to 30 (prior `reset`):

| emulator, arm | level before | predicted, min | recorded, min |
|---|---|---|---|
| A, `rule` | 10; 25; others | -1.54 | -1.46; -1.97; -1.50 |
| A, `learned` | 10; others | -1.90; -1.62 | -1.88; -1.62 |
| E, `rule` | 10; 25; others | -1.17 | -1.13; -1.54; -1.12 |
| E, `learned` | 10; others | -1.40; -1.24 | -1.40; -1.21 |

It fits except after 25 min, where a change of only 5 min is recognised more slowly. That is arithmetic after the fact, not a test.

**Where the difference `learned` - `rule` is made** (batches 1-2 of returns, squared error summed over redraws, min^2) and what the carry-over of the variance has to do with it. "Without carry-over" is one more arm, run by the reviewer on A alone after the results were seen, itself not reviewed (`nocarry.py`, records `nc_A_*.json`; one redraw run again gave the same numbers):

| returns | A: visits | A: `learned` | A: without carry-over | E: visits | E: `learned` |
|---|---|---|---|---|---|
| after 10 min, to 30 min | 18 | +20.4 | +8.8 | 8 | +3.0 |
| after 10 min, to another level | 71 | +33.9 | +32.2 | 26 | +0.2 |
| after another level, to 30 min | 72 | +33.2 | +125.0 | 28 | +4.6 |
| all others | 379 | -5.0 | -67.9 | 154 | -0.6 |
| all | 540 | +82.4 | +98.1 | 216 | +7.2 |

- The carry-over explains only the extra loss at 30 min after 10 min. Without it returns are worse overall, 1.067 against `rule` in place of 1.051. That is again level 30: without that level the arm is at 0.956.
- After 10 min to another level the change is recognised slowly with or without it: probability 0.89 and 0.90 after batch 1, 0.93 with `rule`, 0.99 at other returns. Probable cause: the large variance learned in the old regime lets it go on explaining the new rows. Not isolated, and since `rule` is slow there too, not the whole of it.
- **"After 10 min" is thin evidence.** Four visits make +35.6 of the +33.9. The large variance of level 10 is itself about ten rows: in redraw 4840, 10 of its 192 rows make 59 % of the squares.
- Overall 5 of 540 visits make +45.6 of +82.4 on A, 5 of 216 make +4.7 of +7.2 on E. The median visit differs by nothing.

## Is the noise the lever?

Hardly, on these rows. Knowing the variance per level without any floor gives about -5 % (A) and -2 % (E) over all batches. On E that gain is level 30 alone: without it `told low` is worse than `rule`, 1.060 over all batches and 1.074 at returns. Much of the rest is the emulator: on A the theta that fits all rows of level 30 best is 28.95, 1.05 min too low, and every arm stays near 1.07 min there in batches 3-12; on E the best fit at 5 min is 3.95.

## How much is four redraws?

- On A the mean of four moves from 1.01 to 1.12 at returns (5 to 95 % of random fours; mean over 30: 1.051), and from 0.96 to 1.03 over all batches. So v5.36's 1.045 is an ordinary four.
- On E this does not explain it. v5.36 had 1.091 (`mix`) and 1.117 (`reset`); no four of these twelve redraws reaches either (highest 1.075 and 1.102). There redraw 4802 made the difference: 1.205 and 1.221, against 1.05 to 1.09 in the other three.
- Other random numbers in the filter alone: 1 to 2 %.

## Ruled out, on these rows

- False returns or false changes as the main loss: `learned` records 26.0 changes against 24.8 (23 true) on A.
- A wrong theta later in the regime: from batch 3 on `learned` is level with `rule` or lower.
- Filter randomness.

**Not ruled out:** the uncertainty of the learned variance (`plug` uses the median AFTER the batch, which already carries a slow recognition); likeness of the rows of a batch on a real plant (the redraws shuffle the rows, so it is zero here by construction); a lower floor as such (`learned low` changes the cut, the centre of the first law and the proposals together; it records 31 to 32 changes and is at 1.011 and 1.049 over all batches).

## How sure, and what is open

- Cause 1: measured, for these rows. Cause 2: likely; two independent signs (level 30 left out, the arithmetic), no experiment. Cause 3: a guess.
- One of the five ensembles only. The residual mixes plant noise and emulator error; it depends on x and has heavy tails at 10 min.
- Whether 0.10 suits new plant data is unknown. It came from the emulator's held-out error (0.103 on 24 rows, `calib/recall/dim_real.py`), not from plant noise.

## The one test that would settle it

Synthetic streams with a known residual variance, crossing three things: the response flat or steep at a level; that level at the bound of the box or inside it; one noisy regime or none. If the reading is right, `learned` loses at returns to a flat level at the bound and not at an equally flat level inside, and a loss after the noisy regime appears only where there is one. If it loses inside the box as well, cause 2 is wrong. For the new plant data: repeated runs at fixed inputs, and a box wider than the levels.

## Deviations and corrections

- Computing took 2 h 5 min on six processes, a little over the 2 h asked for; the added arm about 40 min more.
- Redraws 4840-4869 are now used, 4870-4879 are not. The table by previous level was added after a first look.
- Corrected after the review: the slope at 30 min was half its true value (the step was cut at the bound but divided by the full width), so sd(theta) there halves, and the linear shift is replaced by the best fit in the box. Cause 2 named the flat response and the carry-over; the bound was missed. Two exclusions (uncertainty of the variance, likeness of rows) are withdrawn. "Four redraws explain it" now holds for A alone. "Found after batch 2" counted births one batch late: 0.964, not 0.990.
