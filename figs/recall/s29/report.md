# v5.29: borrowing the discrepancy when nobody is given a change point

Commit of the launch cad14ff7308a, key 570846e6f66d. Ratios are paired per stream; E: RMSE averaged over the ensembles first. Intervals: 95 %, Student's t over the streams.
Changed since the launch, not in the key: nothing. v5.28's reading R at the launch: R4 A agrees, R4 E agrees, P20 A agrees, P20 E agrees, PAPER A agrees, PAPER E agrees, MODE0 A agrees, MODE0 E agrees.

Nobody but the reference `told` was given a change point, a level or a label. The streams are new orders and groupings of the same 1,200 plant rows of mode 1, seen in many studies, and the form of the method was
chosen on such redraws: an interval is over redraws, not over new plant data, and nothing here is a confirmation on new data. Every level that comes back is exactly the old one, with the same error of the
emulator, which suits a memory. Rival Y is the configuration of the paper's published code with the lowest RMSE of the response from the second batch on, rival T the one with the lowest RMSE of theta, each
chosen on the first streams of a kind and frozen. `recall` / rival Y contains our filter, kernel and noise rule; only `recall` / `own` is what the borrowed discrepancy gives. Batches of four rows (R4) are
outside the design the paper's code was published for. Second batch on: n >= 2, n counted in the true regime. The forecast of `recall` is modular: it averages theta and the returning store separately and is not
the exact Bayesian predictive mean. Length and noise of the discrepancy come from mode 0, whose rows have the same 1,200 input vectors as mode 1 at other theta (no input-theta pair is in both); these two numbers
are all that comes from it, and the paper's code has nothing of the kind.

## Outcome (R4 under E alone is the study's answer)

### R4 E: YES

| RMSE of the response one batch ahead | all 24 streams | the later 12 alone | result |
| --- | --- | --- | --- |
| ours / best BRPC (C-E warm-up 1, adaptive noise), second batch on | 0.582 [0.553, 0.610] | 0.584 [0.547, 0.621] | CLEARLY BETTER |
| borrowing / own, second batch on | 0.794 [0.777, 0.811] | - (no choice in it) | THE HISTORY HELPS |
| ours / BRPC (C-E warm-up 1, adaptive noise, chosen on the score from the second batch on), WHOLE STREAM | 0.964 [0.956, 0.971] | 0.970 [0.962, 0.977] | no win is claimed on it |
| borrowing / own, WHOLE STREAM | 0.989 [0.987, 0.991] | - (no choice in it) | no win is claimed on it |
| ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch | 0.829 [0.819, 0.839] | 0.838 [0.828, 0.849] | secondary, no limit |
| borrowing / own, MEAN OF THE BATCH RMSEs, every forecast batch | 0.918 [0.915, 0.922] | 0.922 [0.917, 0.926] | secondary, no limit |

Ours / BRPC is 0.964 on the whole stream and 0.582 from the second batch on: less than half of the difference is left, because one batch per regime outweighs the others. The first batch after a change carries 95.8 % of the squared error of `recall` over the whole stream, 93.5 % of that of `own` and 88.1 % of the rival's (mean over the streams). Its RMSE is 367.2 thousand for `recall` and 365.2 for the rival (ratio 1.006 [1.003, 1.008]), against 22.4 and 39.0 from the second batch on. Both forecast that batch as if the regime went on: neither method anticipates a change, although these streams change every 12 batches.

### R4 A: beside the study's answer, readings only

| RMSE of the response one batch ahead | all 24 streams | the later 12 alone | result |
| --- | --- | --- | --- |
| ours / best BRPC (C-E warm-up 1, adaptive noise), second batch on | 0.634 [0.602, 0.665] | 0.617 [0.565, 0.670] | CLEARLY BETTER |
| borrowing / own, second batch on | 0.776 [0.755, 0.797] | - (no choice in it) | THE HISTORY HELPS |
| ours / BRPC (C-E warm-up 1, adaptive noise, chosen on the score from the second batch on), WHOLE STREAM | 0.927 [0.917, 0.938] | 0.928 [0.912, 0.945] | no win is claimed on it |
| borrowing / own, WHOLE STREAM | 0.964 [0.959, 0.969] | - (no choice in it) | no win is claimed on it |
| ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch | 0.753 [0.740, 0.766] | 0.756 [0.736, 0.777] | secondary, no limit |
| borrowing / own, MEAN OF THE BATCH RMSEs, every forecast batch | 0.861 [0.854, 0.868] | 0.864 [0.854, 0.875] | secondary, no limit |

Ours / BRPC is 0.927 on the whole stream and 0.634 from the second batch on: less than half of the difference is left, because one batch per regime outweighs the others. The first batch after a change carries 88.7 % of the squared error of `recall` over the whole stream, 82.6 % of that of `own` and 75.6 % of the rival's (mean over the streams). Its RMSE is 367.0 thousand for `recall` and 365.0 for the rival (ratio 1.005 [1.000, 1.010]), against 38.4 and 60.9 from the second batch on. Both forecast that batch as if the regime went on: neither method anticipates a change, although these streams change every 12 batches.

### R20 E: beside the study's answer, readings only

| RMSE of the response one batch ahead | all 12 streams | the later 6 alone | result |
| --- | --- | --- | --- |
| ours / best BRPC (C-E warm-up 1, adaptive noise), second batch on | 0.637 [0.586, 0.689] | 0.644 [0.614, 0.674] | CLEARLY BETTER |
| borrowing / own, second batch on | 0.883 [0.855, 0.911] | - (no choice in it) | THE HISTORY HELPS |
| ours / BRPC (C-E warm-up 1, adaptive noise, chosen on the score from the second batch on), WHOLE STREAM | 0.997 [0.994, 1.000] | 0.999 [0.995, 1.002] | no win is claimed on it |
| borrowing / own, WHOLE STREAM | 0.999 [0.997, 1.000] | - (no choice in it) | no win is claimed on it |
| ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch | 0.922 [0.908, 0.936] | 0.926 [0.907, 0.945] | secondary, no limit |
| borrowing / own, MEAN OF THE BATCH RMSEs, every forecast batch | 0.981 [0.978, 0.984] | 0.979 [0.974, 0.985] | secondary, no limit |

Ours / BRPC is 0.997 on the whole stream and 0.637 from the second batch on: less than half of the difference is left, because one batch per regime outweighs the others. The first batch after a change carries 98.6 % of the squared error of `recall` over the whole stream, 98.2 % of that of `own` and 96.5 % of the rival's (mean over the streams). Its RMSE is 374.7 thousand for `recall` and 371.8 for the rival (ratio 1.008 [1.006, 1.009]), against 21.1 and 33.4 from the second batch on. Both forecast that batch as if the regime went on: neither method anticipates a change.

### R20 A: beside the study's answer, readings only

| RMSE of the response one batch ahead | all 12 streams | the later 6 alone | result |
| --- | --- | --- | --- |
| ours / best BRPC (RRA published), second batch on | 0.665 [0.566, 0.765] | 0.580 [0.385, 0.776] | CLEARLY BETTER |
| borrowing / own, second batch on | 0.864 [0.830, 0.898] | - (no choice in it) | THE HISTORY HELPS |
| ours / BRPC (RRA published, chosen on the score from the second batch on), WHOLE STREAM | 0.973 [0.956, 0.990] | 0.960 [0.925, 0.996] | no win is claimed on it |
| borrowing / own, WHOLE STREAM | 0.994 [0.991, 0.998] | - (no choice in it) | no win is claimed on it |
| ours / BRPC (the same), MEAN OF THE BATCH RMSEs, every forecast batch | 0.895 [0.862, 0.928] | 0.866 [0.802, 0.931] | secondary, no limit |
| borrowing / own, MEAN OF THE BATCH RMSEs, every forecast batch | 0.963 [0.956, 0.970] | 0.962 [0.953, 0.972] | secondary, no limit |

Ours / BRPC is 0.973 on the whole stream and 0.665 from the second batch on: less than half of the difference is left, because one batch per regime outweighs the others. The first batch after a change carries 96.4 % of the squared error of `recall` over the whole stream, 95.3 % of that of `own` and 91.2 % of the rival's (mean over the streams). Its RMSE is 374.4 thousand for `recall` and 374.2 for the rival (ratio 1.001 [0.999, 1.003]), against 34.2 and 53.9 from the second batch on. Both forecast that batch as if the regime went on: neither method anticipates a change.

The limits for "clearly" (0.85 and 0.90 against BRPC, 0.80 for the history at returns) are v5.25's and are looser than the effect seen in development: passing them does not say that the development effect was reached.

## Readings

| reading | result | numbers |
| --- | --- | --- |
| Y, R4 E | CLEARLY BETTER | rival C-E warm-up 1, adaptive noise |
| Y, R4 E, all 24 | CLEARLY BETTER | descriptive, the 12 of the choice are among them, which favours the rival: 0.582 [0.553, 0.610], SD 0.067, median 0.584, range 0.421 to 0.695, 24 of 24 below 1; ensembles below 1: 5 of 5 |
| Y, R4 E, later 12 alone | BETTER | independent of the choice: 0.584 [0.547, 0.621], SD 0.058, median 0.584, range 0.505 to 0.661, 12 of 12 below 1 |
| B, R4 E, returns | THE HISTORY HELPS CLEARLY | 0.717 [0.702, 0.732], SD 0.036, median 0.721, range 0.651 to 0.782, 24 of 24 below 1 |
| B, R4 E, second batch on | THE HISTORY HELPS | 0.794 [0.777, 0.811], SD 0.040, median 0.795, range 0.714 to 0.870, 24 of 24 below 1 |
| F, R4 E, first visits | NO PRICE WITHIN THE TOLERANCE OF 1.02 | 1.003 [0.998, 1.008], SD 0.012, median 1.000, range 0.997 to 1.051, 6 of 24 below 1 |
| T, R4 E | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | rival C-E warm-up 1, adaptive noise: 0.675 min, ours 0.412 |
| T, R4 E, all 24 | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | descriptive, as Y: loss -0.263 [-0.403, -0.123] min, SD 0.332, median -0.157, 24 of 24 not positive |
| T, R4 E, later 12 alone | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | loss -0.250 [-0.431, -0.069] min, SD 0.285, median -0.176, 12 of 12 not positive |
| beside T: R4 E | no word | loss of theta against rival Y (C-E warm-up 1, adaptive noise): -0.263 [-0.403, -0.123] min, SD 0.332, median -0.157, 24 of 24 not positive |
| C, R4 E | PASSED | `shifted` / `own` at returns 8.33; particles minus grid, theta: memory +0.0004, static +0.0015 min |
| Y, R4 A | CLEARLY BETTER | rival C-E warm-up 1, adaptive noise |
| Y, R4 A, all 24 | CLEARLY BETTER | descriptive, the 12 of the choice are among them, which favours the rival: 0.634 [0.602, 0.665], SD 0.075, median 0.645, range 0.472 to 0.777, 24 of 24 below 1 |
| Y, R4 A, later 12 alone | BETTER | independent of the choice: 0.617 [0.565, 0.670], SD 0.083, median 0.637, range 0.472 to 0.723, 12 of 12 below 1 |
| B, R4 A, returns | THE HISTORY HELPS CLEARLY | 0.699 [0.675, 0.722], SD 0.055, median 0.693, range 0.606 to 0.786, 24 of 24 below 1 |
| B, R4 A, second batch on | THE HISTORY HELPS | 0.776 [0.755, 0.797], SD 0.050, median 0.774, range 0.693 to 0.867, 24 of 24 below 1 |
| F, R4 A, first visits | NO PRICE WITHIN THE TOLERANCE OF 1.02 | 1.000 [0.995, 1.005], SD 0.012, median 1.000, range 0.976 to 1.043, 11 of 24 below 1 |
| T, R4 A | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | rival C-E warm-up 1, adaptive noise: 1.114 min, ours 0.740 |
| T, R4 A, all 24 | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | descriptive, as Y: loss -0.374 [-0.521, -0.226] min, SD 0.349, median -0.244, 23 of 24 not positive |
| T, R4 A, later 12 alone | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | loss -0.476 [-0.688, -0.264] min, SD 0.334, median -0.418, 12 of 12 not positive |
| beside T: R4 A | no word | loss of theta against rival Y (C-E warm-up 1, adaptive noise): -0.374 [-0.521, -0.226] min, SD 0.349, median -0.244, 23 of 24 not positive |
| C, R4 A | PASSED | `shifted` / `own` at returns 4.70; particles minus grid, theta: memory -0.0003, static -0.0002 min |
| Y, R20 E | CLEARLY BETTER | rival C-E warm-up 1, adaptive noise |
| Y, R20 E, all 12 | CLEARLY BETTER | descriptive, the 6 of the choice are among them, which favours the rival: 0.637 [0.586, 0.689], SD 0.081, median 0.647, range 0.477 to 0.823, 12 of 12 below 1; ensembles below 1: 5 of 5 |
| Y, R20 E, later 6 alone | BETTER | independent of the choice: 0.644 [0.614, 0.674], SD 0.029, median 0.647, range 0.593 to 0.677, 6 of 6 below 1 |
| B, R20 E, returns | THE HISTORY HELPS CLEARLY | 0.697 [0.654, 0.739], SD 0.067, median 0.699, range 0.605 to 0.825, 12 of 12 below 1 |
| B, R20 E, second batch on | THE HISTORY HELPS | 0.883 [0.855, 0.911], SD 0.044, median 0.893, range 0.783 to 0.960, 12 of 12 below 1 |
| F, R20 E, first visits | NO PRICE WITHIN THE TOLERANCE OF 1.02 | 1.000 [1.000, 1.000], SD 0.000, median 1.000, range 1.000 to 1.000, 0 of 12 below 1 |
| T, R20 E | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | rival C-E warm-up 1, adaptive noise: 0.607 min, ours 0.360 |
| T, R20 E, all 12 | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | descriptive, as Y: loss -0.247 [-0.441, -0.053] min, SD 0.305, median -0.174, 12 of 12 not positive |
| T, R20 E, later 6 alone | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | loss -0.153 [-0.262, -0.044] min, SD 0.104, median -0.116, 6 of 6 not positive |
| beside T: R20 E | no word | loss of theta against rival Y (C-E warm-up 1, adaptive noise): -0.247 [-0.441, -0.053] min, SD 0.305, median -0.174, 12 of 12 not positive |
| C, R20 E | PASSED | `shifted` / `own` at returns 9.25; particles minus grid, theta: memory -0.0006, static -0.0004 min |
| Y, R20 A | CLEARLY BETTER | rival RRA published |
| Y, R20 A, all 12 | CLEARLY BETTER | descriptive, the 6 of the choice are among them, which favours the rival: 0.665 [0.566, 0.765], SD 0.157, median 0.722, range 0.363 to 0.815, 12 of 12 below 1 |
| Y, R20 A, later 6 alone | BETTER | independent of the choice: 0.580 [0.385, 0.776], SD 0.186, median 0.564, range 0.363 to 0.807, 6 of 6 below 1 |
| B, R20 A, returns | THE HISTORY HELPS CLEARLY | 0.634 [0.562, 0.707], SD 0.114, median 0.637, range 0.492 to 0.949, 12 of 12 below 1 |
| B, R20 A, second batch on | THE HISTORY HELPS | 0.864 [0.830, 0.898], SD 0.053, median 0.855, range 0.804 to 0.984, 12 of 12 below 1 |
| F, R20 A, first visits | NO PRICE WITHIN THE TOLERANCE OF 1.02 | 1.000 [1.000, 1.000], SD 0.000, median 1.000, range 1.000 to 1.000, 0 of 12 below 1 |
| T, R20 A | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN ON ALL 12 (descriptive); THE LATER 6 ALONE: LOSS NOT EXCLUDED | rival C-E warm-up 1, noise 0.10: 1.448 min, ours 0.656 |
| T, R20 A, all 12 | NO LOSS WITHIN THE TOLERANCE OF 0.05 MIN | descriptive, as Y: loss -0.792 [-1.523, -0.061] min, SD 1.150, median -0.283, 12 of 12 not positive |
| T, R20 A, later 6 alone | LOSS NOT EXCLUDED | loss -1.138 [-2.696, 0.420] min, SD 1.485, median -0.496, 6 of 6 not positive |
| beside T: R20 A | no word | loss of theta against rival Y (RRA published): -3.474 [-4.508, -2.440] min, SD 1.628, median -3.195, 12 of 12 not positive |
| C, R20 A | PASSED | `shifted` / `own` at returns 5.59; particles minus grid, theta: memory -0.0011, static -0.0002 min |

R4 E: ours / rival Y from the second batch on per ensemble: E 52100 0.597; E 52120 0.620; E 52140 0.570; E 52160 0.552; E 52180 0.601.

R20 E: ours / rival Y from the second batch on per ensemble: E 52100 0.626; E 52120 0.654; E 52140 0.610; E 52160 0.661; E 52180 0.650.

R20 A: "no loss in theta" holds on all streams, which is descriptive, and not on the later ones: it may not be written without saying so.

A lead under A alone, however clear, is no evidence for E.

## The two rivals, chosen on the first streams of each kind

| R4 E: configuration | RMSE of the response, second batch on, thousands | RMSE of theta, min |
| --- | --- | --- |
| C-E warm-up 1, adaptive noise (Y) (T) | 39.52 | 0.687 |
| C-E prior matched | 41.36 | 0.854 |
| C-E warm-up 1, noise 0.10 | 41.48 | 0.726 |
| C-E prior fixed | 43.29 | 0.884 |
| C-E prior | 50.92 | 1.261 |
| RRA prior | 67.23 | 2.497 |
| RRA published | 67.93 | 3.036 |
| B-E prior | 70.05 | 2.370 |
| B-E prior matched | 70.15 | 2.400 |
| RRA prior fixed | 71.34 | 2.545 |
| B-E prior fixed | 71.35 | 2.409 |
| RRA prior matched | 72.21 | 2.625 |
| B-E published | 76.92 | 3.512 |
| C-E published | 79.45 | 3.729 |

| R4 A: configuration | RMSE of the response, second batch on, thousands | RMSE of theta, min |
| --- | --- | --- |
| C-E warm-up 1, adaptive noise (Y) (T) | 59.90 | 1.024 |
| C-E prior matched | 61.28 | 1.217 |
| C-E warm-up 1, noise 0.10 | 66.16 | 1.453 |
| C-E prior fixed | 75.73 | 2.105 |
| RRA prior | 82.80 | 2.792 |
| B-E prior fixed | 82.89 | 2.525 |
| B-E prior matched | 83.44 | 2.549 |
| RRA prior fixed | 83.54 | 2.542 |
| RRA prior matched | 84.11 | 2.590 |
| B-E prior | 84.12 | 2.405 |
| C-E prior | 84.49 | 2.393 |
| RRA published | 85.10 | 3.200 |
| B-E published | 87.87 | 3.545 |
| C-E published | 97.45 | 4.063 |

| R20 E: configuration | RMSE of the response, second batch on, thousands | RMSE of theta, min |
| --- | --- | --- |
| C-E warm-up 1, adaptive noise (Y) (T) | 35.24 | 0.686 |
| C-E warm-up 1, noise 0.10 | 36.94 | 0.741 |
| RRA published | 56.69 | 4.166 |
| RRA prior fixed | 70.51 | 3.415 |
| RRA prior matched | 72.75 | 3.570 |
| RRA prior | 73.74 | 4.007 |
| B-E published | 79.33 | 4.672 |
| B-E prior fixed | 82.34 | 2.984 |
| B-E prior matched | 82.44 | 3.207 |
| B-E prior | 89.09 | 3.663 |
| C-E prior fixed | 104.52 | 4.108 |
| C-E published | 104.71 | 4.926 |
| C-E prior | 104.88 | 4.347 |
| C-E prior matched | 105.03 | 4.161 |

| R20 A: configuration | RMSE of the response, second batch on, thousands | RMSE of theta, min |
| --- | --- | --- |
| RRA published (Y) | 49.07 | 3.951 |
| C-E warm-up 1, adaptive noise | 53.94 | 1.326 |
| C-E warm-up 1, noise 0.10 (T) | 55.83 | 1.087 |
| RRA prior | 61.27 | 4.653 |
| RRA prior fixed | 71.81 | 3.515 |
| B-E published | 85.24 | 5.063 |
| RRA prior matched | 87.37 | 2.975 |
| B-E prior | 91.18 | 4.630 |
| B-E prior fixed | 93.18 | 3.805 |
| C-E prior matched | 96.68 | 3.396 |
| B-E prior matched | 101.01 | 3.480 |
| C-E prior fixed | 101.06 | 3.470 |
| C-E published | 105.00 | 4.480 |
| C-E prior | 106.87 | 4.070 |

## R4 E: means over all 24 streams

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 22.42 | 20.37 | 27.06 | 367.19 | 106.17 | 95.8 % | 38.61 | 0.412 |
| own | 28.22 | 28.41 | 26.94 | 366.74 | 107.33 | 93.5 % | 42.02 | 0.412 |
| simulator | 30.27 | 30.34 | 29.37 | 366.18 | 107.70 | 92.6 % | 44.08 | 0.412 |
| shifted | 204.08 | 235.12 | 27.19 | 329.59 | 216.98 | 18.7 % | 170.33 | 0.412 |
| static own | 28.75 | 29.08 | 27.05 | 366.80 | 107.48 | 93.2 % | 42.27 | 0.461 |
| told | 21.07 | 18.81 | 26.38 | 367.74 | 106.06 | 96.3 % | 38.15 | 0.412 |
| memory grid | - | - | - | - | - | - | - | 0.412 |
| static grid | - | - | - | - | - | - | - | 0.460 |
| C-E warm-up 1, adaptive noise | 38.99 | 39.56 | 35.92 | 365.16 | 110.15 | 88.1 % | 46.57 | 0.675 |

## R4 E: means over the first 12, where every configuration ran

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 22.53 | 20.27 | 27.42 | 351.10 | 101.69 | 95.4 % | 37.31 | 0.412 |
| own | 28.28 | 28.33 | 27.18 | 350.91 | 102.97 | 92.9 % | 40.76 | 0.412 |
| simulator | 30.33 | 30.30 | 29.42 | 350.12 | 103.29 | 91.9 % | 42.79 | 0.412 |
| shifted | 203.48 | 234.41 | 27.57 | 322.84 | 215.65 | 18.3 % | 168.31 | 0.412 |
| static own | 28.72 | 28.93 | 27.17 | 351.04 | 103.12 | 92.7 % | 41.00 | 0.452 |
| told | 21.07 | 18.66 | 26.53 | 351.31 | 101.45 | 96.0 % | 36.78 | 0.412 |
| memory grid | - | - | - | - | - | - | - | 0.411 |
| static grid | - | - | - | - | - | - | - | 0.452 |
| RRA published | 67.93 | 67.30 | 64.65 | 350.12 | 118.91 | 69.8 % | 51.89 | 3.036 |
| RRA prior | 67.23 | 66.94 | 65.22 | 350.06 | 118.57 | 70.2 % | 51.47 | 2.497 |
| RRA prior fixed | 71.34 | 71.50 | 67.42 | 350.58 | 120.78 | 67.7 % | 53.13 | 2.545 |
| RRA prior matched | 72.21 | 71.69 | 70.58 | 350.48 | 121.27 | 67.2 % | 53.42 | 2.625 |
| B-E published | 76.92 | 76.42 | 71.72 | 354.07 | 125.02 | 65.1 % | 61.38 | 3.512 |
| B-E prior | 70.05 | 70.68 | 64.04 | 349.20 | 119.84 | 68.4 % | 52.95 | 2.370 |
| B-E prior fixed | 71.35 | 71.72 | 66.83 | 349.38 | 120.62 | 67.6 % | 53.81 | 2.409 |
| B-E prior matched | 70.15 | 69.08 | 70.85 | 349.07 | 119.91 | 68.3 % | 53.60 | 2.400 |
| C-E published | 79.45 | 80.87 | 65.75 | 354.47 | 126.44 | 63.9 % | 66.44 | 3.729 |
| C-E prior | 50.92 | 50.77 | 45.51 | 349.58 | 111.04 | 80.2 % | 49.34 | 1.261 |
| C-E prior fixed | 43.29 | 44.08 | 37.67 | 349.74 | 107.74 | 84.7 % | 46.86 | 0.884 |
| C-E prior matched | 41.36 | 41.87 | 37.22 | 349.46 | 106.87 | 85.9 % | 46.14 | 0.854 |
| C-E warm-up 1, noise 0.10 | 41.48 | 42.57 | 36.08 | 349.99 | 107.02 | 85.8 % | 46.16 | 0.726 |
| C-E warm-up 1, adaptive noise | 39.52 | 40.17 | 35.92 | 349.69 | 106.16 | 87.0 % | 45.54 | 0.687 |

| stream | recall / Y, second batch on | recall / own, returns | recall / own, first visits | recall / Y, whole stream |
| --- | --- | --- | --- | --- |
| R4_s4300_k4300 | 0.421 | 0.762 | 1.000 | 0.911 |
| R4_s4301_k4301 | 0.562 | 0.727 | 1.000 | 0.966 |
| R4_s4302_k4302 | 0.566 | 0.729 | 1.051 | 0.958 |
| R4_s4303_k4303 | 0.637 | 0.659 | 1.001 | 0.973 |
| R4_s4304_k4304 | 0.599 | 0.697 | 1.000 | 0.970 |
| R4_s4305_k4305 | 0.498 | 0.701 | 1.000 | 0.927 |
| R4_s4306_k4306 | 0.597 | 0.732 | 1.001 | 0.951 |
| R4_s4307_k4307 | 0.628 | 0.673 | 1.000 | 0.971 |
| R4_s4308_k4308 | 0.674 | 0.751 | 0.997 | 0.980 |
| R4_s4309_k4309 | 0.528 | 0.651 | 1.000 | 0.964 |
| R4_s4310_k4310 | 0.544 | 0.782 | 1.000 | 0.949 |
| R4_s4311_k4311 | 0.695 | 0.727 | 1.031 | 0.980 |
| R4_s4312_k4312 | 0.512 | 0.760 | 1.000 | 0.955 |
| R4_s4313_k4313 | 0.631 | 0.782 | 1.000 | 0.968 |
| R4_s4314_k4314 | 0.512 | 0.678 | 1.000 | 0.956 |
| R4_s4315_k4315 | 0.661 | 0.706 | 1.000 | 0.973 |
| R4_s4316_k4316 | 0.628 | 0.685 | 1.000 | 0.987 |
| R4_s4317_k4317 | 0.641 | 0.726 | 1.000 | 0.987 |
| R4_s4318_k4318 | 0.595 | 0.694 | 1.000 | 0.969 |
| R4_s4319_k4319 | 0.567 | 0.750 | 1.000 | 0.969 |
| R4_s4320_k4320 | 0.538 | 0.685 | 1.000 | 0.951 |
| R4_s4321_k4321 | 0.650 | 0.704 | 1.000 | 0.984 |
| R4_s4322_k4322 | 0.572 | 0.715 | 1.000 | 0.972 |
| R4_s4323_k4323 | 0.505 | 0.737 | 1.000 | 0.964 |

What the filter knew (R4 E), mean over the streams by the number of the batch in its true regime; stores with rows of one level only: 2842 of 2842, mean purity 1.000; stored per stream 23.7 for 24.0 regimes.

| batch of the regime | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| returns, mass born at the true boundary | 0.99 | 0.99 | 0.98 | 0.96 | 0.96 | 0.94 | 0.93 | 0.92 | 0.92 | 0.91 | 0.90 | 0.89 |
| returns, mass on a store of the true level | 0.67 | 0.72 | 0.73 | 0.74 | 0.75 | 0.76 | 0.76 | 0.76 | 0.77 | 0.77 | 0.77 | 0.77 |
| returns, on another store | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| returns, on "new" | 0.33 | 0.28 | 0.27 | 0.26 | 0.25 | 0.24 | 0.24 | 0.24 | 0.23 | 0.23 | 0.23 | 0.23 |
| first visits, mass born at the true boundary | 0.99 | 0.99 | 0.99 | 0.98 | 0.98 | 0.98 | 0.98 | 0.98 | 0.97 | 0.96 | 0.96 | 0.96 |
| first visits, mass on a store of the true level | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on another store | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on "new" | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Beside the readings (R4 E): `recall` / `static own`, second batch on, 0.780 [0.761, 0.799]; `told` / `own` at returns 0.664 [0.646, 0.682].

## R4 A: means over all 24 streams

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 38.36 | 35.11 | 46.19 | 366.97 | 110.25 | 88.7 % | 46.73 | 0.740 |
| own | 49.42 | 50.25 | 46.15 | 367.20 | 114.31 | 82.6 % | 54.24 | 0.740 |
| simulator | 54.32 | 54.69 | 52.64 | 368.24 | 116.60 | 79.8 % | 59.29 | 0.740 |
| shifted | 204.51 | 234.41 | 48.70 | 333.83 | 217.89 | 19.1 % | 172.74 | 0.740 |
| static own | 50.03 | 50.95 | 46.44 | 366.95 | 114.49 | 82.2 % | 54.52 | 0.783 |
| told | 32.43 | 27.33 | 44.09 | 367.81 | 108.69 | 91.7 % | 44.14 | 0.740 |
| memory grid | - | - | - | - | - | - | - | 0.740 |
| static grid | - | - | - | - | - | - | - | 0.783 |
| C-E warm-up 1, adaptive noise | 60.91 | 61.30 | 58.53 | 365.03 | 118.83 | 75.6 % | 62.05 | 1.114 |

## R4 A: means over the first 12, where every configuration ran

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 38.73 | 36.22 | 44.95 | 350.67 | 105.98 | 87.6 % | 45.47 | 0.752 |
| own | 49.83 | 51.17 | 44.91 | 351.65 | 110.43 | 81.1 % | 52.99 | 0.752 |
| simulator | 54.47 | 55.13 | 52.01 | 352.47 | 112.63 | 78.3 % | 57.91 | 0.752 |
| shifted | 202.30 | 231.86 | 48.38 | 329.26 | 215.46 | 19.0 % | 169.64 | 0.752 |
| static own | 50.52 | 51.78 | 45.78 | 351.51 | 110.68 | 80.7 % | 53.30 | 0.793 |
| told | 31.76 | 26.60 | 43.45 | 350.80 | 103.84 | 91.3 % | 42.52 | 0.752 |
| memory grid | - | - | - | - | - | - | - | 0.754 |
| static grid | - | - | - | - | - | - | - | 0.794 |
| RRA published | 85.10 | 85.81 | 77.61 | 349.94 | 128.48 | 59.6 % | 66.37 | 3.200 |
| RRA prior | 82.80 | 82.47 | 81.23 | 350.55 | 127.21 | 61.1 % | 65.55 | 2.792 |
| RRA prior fixed | 83.54 | 84.77 | 78.15 | 350.63 | 127.81 | 60.5 % | 65.49 | 2.542 |
| RRA prior matched | 84.11 | 84.23 | 81.12 | 350.82 | 128.17 | 60.1 % | 65.46 | 2.590 |
| B-E published | 87.87 | 87.07 | 87.61 | 352.27 | 130.84 | 58.5 % | 74.72 | 3.545 |
| B-E prior | 84.12 | 84.90 | 80.38 | 349.43 | 127.92 | 60.1 % | 69.23 | 2.405 |
| B-E prior fixed | 82.89 | 83.71 | 78.61 | 349.21 | 127.13 | 60.9 % | 67.95 | 2.525 |
| B-E prior matched | 83.44 | 83.90 | 79.72 | 349.55 | 127.60 | 60.6 % | 67.53 | 2.549 |
| C-E published | 97.45 | 96.24 | 94.20 | 354.87 | 137.53 | 53.9 % | 83.01 | 4.063 |
| C-E prior | 84.49 | 80.29 | 91.53 | 350.06 | 128.49 | 60.2 % | 71.03 | 2.393 |
| C-E prior fixed | 75.73 | 72.57 | 79.15 | 350.81 | 123.52 | 65.4 % | 65.93 | 2.105 |
| C-E prior matched | 61.28 | 61.51 | 59.87 | 349.56 | 115.20 | 73.8 % | 61.25 | 1.217 |
| C-E warm-up 1, noise 0.10 | 66.16 | 67.25 | 61.60 | 350.51 | 118.05 | 71.0 % | 62.46 | 1.453 |
| C-E warm-up 1, adaptive noise | 59.90 | 60.00 | 58.75 | 349.15 | 114.39 | 74.6 % | 60.70 | 1.024 |

| stream | recall / Y, second batch on | recall / own, returns | recall / own, first visits | recall / Y, whole stream |
| --- | --- | --- | --- | --- |
| R4_s4300_k4300 | 0.648 | 0.762 | 1.015 | 0.911 |
| R4_s4301_k4301 | 0.682 | 0.728 | 0.991 | 0.948 |
| R4_s4302_k4302 | 0.549 | 0.648 | 1.001 | 0.901 |
| R4_s4303_k4303 | 0.628 | 0.671 | 1.000 | 0.947 |
| R4_s4304_k4304 | 0.683 | 0.668 | 1.000 | 0.944 |
| R4_s4305_k4305 | 0.625 | 0.707 | 1.000 | 0.898 |
| R4_s4306_k4306 | 0.651 | 0.727 | 1.000 | 0.899 |
| R4_s4307_k4307 | 0.618 | 0.674 | 1.005 | 0.903 |
| R4_s4308_k4308 | 0.689 | 0.786 | 1.000 | 0.934 |
| R4_s4309_k4309 | 0.548 | 0.606 | 1.000 | 0.917 |
| R4_s4310_k4310 | 0.706 | 0.748 | 1.000 | 0.945 |
| R4_s4311_k4311 | 0.777 | 0.776 | 0.999 | 0.967 |
| R4_s4312_k4312 | 0.700 | 0.762 | 0.991 | 0.954 |
| R4_s4313_k4313 | 0.699 | 0.786 | 1.000 | 0.933 |
| R4_s4314_k4314 | 0.679 | 0.679 | 0.986 | 0.968 |
| R4_s4315_k4315 | 0.675 | 0.676 | 1.000 | 0.938 |
| R4_s4316_k4316 | 0.530 | 0.611 | 1.000 | 0.919 |
| R4_s4317_k4317 | 0.642 | 0.718 | 1.000 | 0.950 |
| R4_s4318_k4318 | 0.632 | 0.725 | 1.000 | 0.925 |
| R4_s4319_k4319 | 0.723 | 0.712 | 1.043 | 0.952 |
| R4_s4320_k4320 | 0.548 | 0.635 | 1.000 | 0.904 |
| R4_s4321_k4321 | 0.529 | 0.606 | 1.000 | 0.894 |
| R4_s4322_k4322 | 0.578 | 0.673 | 0.976 | 0.921 |
| R4_s4323_k4323 | 0.472 | 0.678 | 1.000 | 0.883 |

What the filter knew (R4 A), mean over the streams by the number of the batch in its true regime; stores with rows of one level only: 588 of 588, mean purity 1.000; stored per stream 24.5 for 24.0 regimes.

| batch of the regime | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| returns, mass born at the true boundary | 0.99 | 0.97 | 0.95 | 0.93 | 0.93 | 0.91 | 0.89 | 0.88 | 0.86 | 0.85 | 0.84 | 0.82 |
| returns, mass on a store of the true level | 0.63 | 0.68 | 0.69 | 0.71 | 0.72 | 0.72 | 0.73 | 0.73 | 0.73 | 0.74 | 0.74 | 0.74 |
| returns, on another store | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| returns, on "new" | 0.36 | 0.32 | 0.30 | 0.29 | 0.28 | 0.28 | 0.27 | 0.27 | 0.27 | 0.26 | 0.26 | 0.26 |
| first visits, mass born at the true boundary | 0.98 | 0.98 | 0.97 | 0.95 | 0.95 | 0.94 | 0.93 | 0.93 | 0.93 | 0.90 | 0.91 | 0.90 |
| first visits, mass on a store of the true level | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 | 0.01 | 0.01 | 0.03 |
| first visits, on another store | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on "new" | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.99 | 0.99 | 0.99 | 0.98 | 0.97 |

Beside the readings (R4 A): `recall` / `static own`, second batch on, 0.767 [0.745, 0.788]; `told` / `own` at returns 0.546 [0.525, 0.568].

## R20 E: means over all 12 streams

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 21.10 | 17.29 | 23.02 | 374.67 | 162.93 | 98.6 % | 75.90 | 0.360 |
| own | 23.88 | 24.96 | 23.02 | 374.44 | 163.14 | 98.2 % | 77.35 | 0.360 |
| simulator | 28.81 | 29.19 | 28.40 | 372.67 | 163.03 | 97.4 % | 80.50 | 0.360 |
| shifted | 140.97 | 228.16 | 23.02 | 358.30 | 200.81 | 59.8 % | 132.55 | 0.360 |
| static own | 23.92 | 24.95 | 23.07 | 374.47 | 163.16 | 98.2 % | 77.36 | 0.371 |
| told | 20.66 | 16.83 | 22.57 | 374.75 | 162.91 | 98.7 % | 75.74 | 0.360 |
| memory grid | - | - | - | - | - | - | - | 0.360 |
| static grid | - | - | - | - | - | - | - | 0.372 |
| C-E warm-up 1, adaptive noise | 33.37 | 33.99 | 32.65 | 371.78 | 163.42 | 96.5 % | 82.25 | 0.607 |

## R20 E: means over the first 6, where every configuration ran

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 21.96 | 17.66 | 24.10 | 374.38 | 162.89 | 98.5 % | 76.21 | 0.345 |
| own | 24.27 | 24.27 | 24.10 | 374.21 | 163.08 | 98.2 % | 77.53 | 0.345 |
| simulator | 28.98 | 29.12 | 28.73 | 372.55 | 163.01 | 97.4 % | 80.63 | 0.345 |
| shifted | 135.28 | 218.59 | 24.10 | 365.29 | 200.18 | 62.7 % | 131.40 | 0.345 |
| static own | 24.34 | 24.28 | 24.21 | 374.22 | 163.10 | 98.2 % | 77.56 | 0.359 |
| told | 21.20 | 17.07 | 23.27 | 374.52 | 162.87 | 98.6 % | 75.95 | 0.345 |
| memory grid | - | - | - | - | - | - | - | 0.347 |
| static grid | - | - | - | - | - | - | - | 0.362 |
| RRA published | 56.69 | 59.64 | 50.83 | 373.30 | 169.76 | 90.4 % | 88.43 | 4.166 |
| RRA prior | 73.74 | 84.53 | 61.32 | 373.37 | 174.87 | 85.3 % | 93.57 | 4.007 |
| RRA prior fixed | 70.51 | 72.53 | 64.62 | 373.56 | 174.57 | 85.9 % | 91.57 | 3.415 |
| RRA prior matched | 72.75 | 73.73 | 66.97 | 373.55 | 175.22 | 85.1 % | 91.78 | 3.570 |
| B-E published | 79.33 | 78.30 | 76.27 | 376.82 | 178.21 | 83.4 % | 100.93 | 4.672 |
| B-E prior | 89.09 | 85.76 | 83.37 | 371.92 | 180.14 | 79.9 % | 98.34 | 3.663 |
| B-E prior fixed | 82.34 | 62.71 | 85.37 | 371.52 | 177.22 | 82.3 % | 94.57 | 2.984 |
| B-E prior matched | 82.44 | 65.25 | 83.52 | 371.48 | 177.42 | 82.2 % | 94.76 | 3.207 |
| C-E published | 104.71 | 134.08 | 74.47 | 377.77 | 189.28 | 74.9 % | 114.11 | 4.926 |
| C-E prior | 104.88 | 140.26 | 66.14 | 376.08 | 188.82 | 74.5 % | 108.85 | 4.347 |
| C-E prior fixed | 104.52 | 147.20 | 61.01 | 373.76 | 188.21 | 74.6 % | 108.32 | 4.108 |
| C-E prior matched | 105.03 | 146.86 | 61.42 | 373.88 | 188.28 | 74.3 % | 107.90 | 4.161 |
| C-E warm-up 1, noise 0.10 | 36.94 | 34.13 | 37.82 | 371.46 | 164.00 | 95.7 % | 83.46 | 0.741 |
| C-E warm-up 1, adaptive noise | 35.24 | 34.57 | 35.13 | 371.52 | 163.65 | 96.1 % | 82.94 | 0.686 |

| stream | recall / Y, second batch on | recall / own, returns | recall / own, first visits | recall / Y, whole stream |
| --- | --- | --- | --- | --- |
| R20_s4330_k4330 | 0.823 | 0.825 | 1.000 | 1.001 |
| R20_s4331_k4331 | 0.564 | 0.736 | 1.000 | 0.993 |
| R20_s4332_k4332 | 0.655 | 0.734 | 1.000 | 0.999 |
| R20_s4333_k4333 | 0.604 | 0.684 | 1.000 | 0.994 |
| R20_s4334_k4334 | 0.662 | 0.710 | 1.000 | 1.000 |
| R20_s4335_k4335 | 0.477 | 0.678 | 1.000 | 0.985 |
| R20_s4336_k4336 | 0.635 | 0.608 | 1.000 | 1.001 |
| R20_s4337_k4337 | 0.593 | 0.689 | 1.000 | 0.992 |
| R20_s4338_k4338 | 0.664 | 0.605 | 1.000 | 1.000 |
| R20_s4339_k4339 | 0.677 | 0.770 | 1.000 | 0.997 |
| R20_s4340_k4340 | 0.647 | 0.610 | 1.000 | 1.002 |
| R20_s4341_k4341 | 0.647 | 0.710 | 1.000 | 1.000 |

What the filter knew (R20 E), mean over the streams by the number of the batch in its true regime; stores with rows of one level only: 651 of 651, mean purity 1.000; stored per stream 10.8 for 12.0 regimes.

| batch of the regime | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| returns, mass born at the true boundary | 1.00 | 0.98 | 0.97 | 0.97 | - | - |
| returns, mass on a store of the true level | 0.78 | 0.80 | 0.81 | 0.81 | - | - |
| returns, on another store | 0.00 | 0.00 | 0.00 | 0.00 | - | - |
| returns, on "new" | 0.22 | 0.20 | 0.19 | 0.19 | - | - |
| first visits, mass born at the true boundary | 1.00 | 0.99 | 0.98 | 0.98 | 0.98 | 0.98 |
| first visits, mass on a store of the true level | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on another store | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on "new" | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Beside the readings (R20 E): `recall` / `static own`, second batch on, 0.882 [0.855, 0.909]; `told` / `own` at returns 0.678 [0.640, 0.717].

## R20 A: means over all 12 streams

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 34.19 | 25.93 | 38.18 | 374.45 | 164.66 | 96.4 % | 82.32 | 0.656 |
| own | 39.42 | 40.99 | 38.18 | 374.35 | 165.56 | 95.3 % | 85.45 | 0.656 |
| simulator | 51.35 | 50.78 | 51.41 | 375.02 | 168.48 | 92.4 % | 94.46 | 0.656 |
| shifted | 142.43 | 227.03 | 38.18 | 359.70 | 202.01 | 59.5 % | 137.36 | 0.656 |
| static own | 39.52 | 41.11 | 38.28 | 374.37 | 165.59 | 95.3 % | 85.52 | 0.672 |
| told | 32.23 | 22.78 | 36.66 | 374.60 | 164.37 | 96.8 % | 81.44 | 0.656 |
| memory grid | - | - | - | - | - | - | - | 0.657 |
| static grid | - | - | - | - | - | - | - | 0.672 |
| RRA published | 53.88 | 62.17 | 46.74 | 374.15 | 169.18 | 91.2 % | 92.07 | 4.130 |
| C-E warm-up 1, noise 0.10 | 59.97 | 59.31 | 58.81 | 372.78 | 170.27 | 89.5 % | 97.86 | 1.448 |

## R20 A: means over the first 6, where every configuration ran

Response in thousands of NetRevenue, theta in minutes; share: of the first batch after a change in the squared error of the whole stream. `told` reads the truth and is no arm.

| arm | PRED | REV | FIRST | N1 | ALL | share | BATCH | theta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| recall | 36.82 | 28.42 | 40.87 | 374.55 | 165.17 | 95.9 % | 83.24 | 0.641 |
| own | 41.67 | 42.31 | 40.87 | 374.82 | 166.20 | 94.8 % | 86.33 | 0.641 |
| simulator | 52.53 | 52.26 | 52.21 | 374.32 | 168.48 | 92.0 % | 94.92 | 0.641 |
| shifted | 139.55 | 221.37 | 40.87 | 366.57 | 202.77 | 61.4 % | 137.93 | 0.641 |
| static own | 41.85 | 42.51 | 41.04 | 374.80 | 166.23 | 94.8 % | 86.40 | 0.661 |
| told | 33.33 | 23.43 | 37.96 | 374.50 | 164.51 | 96.6 % | 81.81 | 0.641 |
| memory grid | - | - | - | - | - | - | - | 0.646 |
| static grid | - | - | - | - | - | - | - | 0.663 |
| RRA published | 49.07 | 52.84 | 45.46 | 373.91 | 167.52 | 92.9 % | 90.09 | 3.951 |
| RRA prior | 61.27 | 62.19 | 58.32 | 373.83 | 171.04 | 89.0 % | 93.91 | 4.653 |
| RRA prior fixed | 71.81 | 89.07 | 57.37 | 373.96 | 174.36 | 85.9 % | 97.77 | 3.515 |
| RRA prior matched | 87.37 | 80.60 | 88.23 | 374.19 | 180.36 | 80.8 % | 102.27 | 2.975 |
| B-E published | 85.24 | 102.50 | 72.21 | 377.96 | 180.71 | 81.7 % | 113.00 | 5.063 |
| B-E prior | 91.18 | 100.32 | 83.44 | 374.46 | 181.74 | 79.3 % | 109.77 | 4.630 |
| B-E prior fixed | 93.18 | 102.91 | 80.05 | 372.85 | 181.91 | 78.7 % | 109.21 | 3.805 |
| B-E prior matched | 101.01 | 93.87 | 103.32 | 371.65 | 184.83 | 75.7 % | 109.24 | 3.480 |
| C-E published | 105.00 | 134.87 | 77.72 | 384.58 | 191.69 | 75.4 % | 121.86 | 4.480 |
| C-E prior | 106.87 | 139.30 | 76.42 | 378.14 | 190.35 | 74.1 % | 118.17 | 4.070 |
| C-E prior fixed | 101.06 | 127.86 | 76.34 | 377.67 | 187.46 | 75.9 % | 115.32 | 3.470 |
| C-E prior matched | 96.68 | 130.21 | 63.76 | 379.06 | 186.28 | 77.7 % | 113.87 | 3.396 |
| C-E warm-up 1, noise 0.10 | 55.83 | 61.08 | 52.11 | 372.58 | 168.70 | 90.9 % | 96.69 | 1.087 |
| C-E warm-up 1, adaptive noise | 53.94 | 54.92 | 52.90 | 373.44 | 168.49 | 91.6 % | 96.45 | 1.326 |

| stream | recall / Y, second batch on | recall / own, returns | recall / own, first visits | recall / Y, whole stream |
| --- | --- | --- | --- | --- |
| R20_s4330_k4330 | 0.815 | 0.639 | 1.000 | 0.989 |
| R20_s4331_k4331 | 0.719 | 0.596 | 1.000 | 0.981 |
| R20_s4332_k4332 | 0.797 | 0.650 | 1.000 | 0.991 |
| R20_s4333_k4333 | 0.738 | 0.668 | 1.000 | 0.982 |
| R20_s4334_k4334 | 0.726 | 0.562 | 1.000 | 0.988 |
| R20_s4335_k4335 | 0.706 | 0.949 | 1.000 | 0.983 |
| R20_s4336_k4336 | 0.475 | 0.638 | 1.000 | 0.953 |
| R20_s4337_k4337 | 0.363 | 0.530 | 1.000 | 0.900 |
| R20_s4338_k4338 | 0.652 | 0.492 | 1.000 | 0.982 |
| R20_s4339_k4339 | 0.764 | 0.671 | 1.000 | 0.987 |
| R20_s4340_k4340 | 0.422 | 0.584 | 1.000 | 0.951 |
| R20_s4341_k4341 | 0.807 | 0.636 | 1.000 | 0.989 |

What the filter knew (R20 A), mean over the streams by the number of the batch in its true regime; stores with rows of one level only: 130 of 130, mean purity 1.000; stored per stream 10.8 for 12.0 regimes.

| batch of the regime | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| returns, mass born at the true boundary | 1.00 | 0.98 | 0.97 | 0.96 | - | - |
| returns, mass on a store of the true level | 0.74 | 0.75 | 0.78 | 0.78 | - | - |
| returns, on another store | 0.00 | 0.00 | 0.00 | 0.00 | - | - |
| returns, on "new" | 0.26 | 0.25 | 0.22 | 0.22 | - | - |
| first visits, mass born at the true boundary | 1.00 | 0.98 | 0.96 | 0.93 | 0.93 | 0.93 |
| first visits, mass on a store of the true level | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on another store | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| first visits, on "new" | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Beside the readings (R20 A): `recall` / `static own`, second batch on, 0.862 [0.829, 0.895]; `told` / `own` at returns 0.557 [0.520, 0.594].

## Checks and cost

Redraws that differ from each other and from those of v5.22 and v5.28: 36. The choice of the rivals, made again from its records, is the one the runs were made with.

| emulator | l | rho | optimizer | largest gradient |
| --- | --- | --- | --- | --- |
| A | 0.9625 | 0.01440 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 1.2e-08 |
| E 52100 | 0.9495 | 0.03914 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 1.2e-08 |
| E 52120 | 0.8494 | 0.03787 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 2.0e-09 |
| E 52140 | 0.9539 | 0.04102 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 9.4e-09 |
| E 52160 | 0.9326 | 0.03698 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 2.8e-09 |
| E 52180 | 0.9178 | 0.04094 | CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL | 9.6e-10 |

| kind | emulator | what | seconds per run |
| --- | --- | --- | --- |
| R20 | A | B-E | 27.1 |
| R20 | A | C-E | 10.8 |
| R20 | A | RRA | 38.7 |
| R20 | A | memory | 5.0 |
| R20 | A | memory, forecasts | 0.2 |
| R20 | A | static | 2.9 |
| R20 | A | static, forecasts | 0.1 |
| R20 | E | B-E | 54.9 |
| R20 | E | C-E | 17.9 |
| R20 | E | RRA | 85.5 |
| R20 | E | memory | 38.7 |
| R20 | E | memory, forecasts | 0.2 |
| R20 | E | static | 25.7 |
| R20 | E | static, forecasts | 0.0 |
| R4 | A | B-E | 41.6 |
| R4 | A | C-E | 9.1 |
| R4 | A | RRA | 153.4 |
| R4 | A | memory | 10.6 |
| R4 | A | memory, forecasts | 1.3 |
| R4 | A | static | 3.3 |
| R4 | A | static, forecasts | 0.2 |
| R4 | E | B-E | 68.0 |
| R4 | E | C-E | 14.2 |
| R4 | E | RRA | 203.3 |
| R4 | E | memory | 47.7 |
| R4 | E | memory, forecasts | 1.1 |
| R4 | E | static | 27.2 |
| R4 | E | static, forecasts | 0.2 |
