# v5.38: why learned noise gains nothing on the old plant rows.  EXPLORATORY, old rows, no verdict

Laws: tools/recall_noise_plant/run_v538.py.  `told` and `told low` know the truth.

## A, the older single emulator: 30 redraws, 4840 to 4869

### The residual at the true theta, and what the filters believe

Standardised units; all redraws together.  Alike: correlation of the residuals of two rows of a batch; the redraws shuffle the rows of a level, so it is zero by construction and says nothing about a plant.  sd(theta): minutes, of the least-squares theta from the 8 rows of two batches at that slope, with the true variance and with the floor.  Slope: root mean square, from differences that end at the bounds of the box.  Best fit: minutes, theta in [1, 30] that fits the redraw's rows of the level best, mean over the redraws: its distance from the level is an error that no number of rows removes.

| level, min | mean square | / floor | mean | 4th moment (normal: 3) | alike | `rule` at its floor | `rule`, mean | `learned`, median, batch 3 on | `learned`, batches 1-2 | slope per min | sd(theta) true | sd(theta) floor | best fit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.01528 | 1.53 | +0.012 | 4.2 | +0.01 | 66 % | 0.0133 | 0.0136 | 0.0137 | 0.049 | 0.90 | 0.73 | 4.45 |
| 10 | 0.03799 | 3.80 | -0.026 | 8.9 | +0.01 | 56 % | 0.0202 | 0.0189 | 0.0142 | 0.269 | 0.26 | 0.13 | 9.89 |
| 15 | 0.00204 | 0.20 | +0.022 | 2.2 | +0.02 | 100 % | 0.0100 | 0.0107 | 0.0126 | 0.077 | 0.21 | 0.46 | 14.74 |
| 20 | 0.00092 | 0.09 | +0.017 | 2.5 | +0.00 | 100 % | 0.0100 | 0.0106 | 0.0122 | 0.063 | 0.17 | 0.56 | 19.71 |
| 25 | 0.00163 | 0.16 | +0.033 | 2.1 | -0.02 | 100 % | 0.0100 | 0.0106 | 0.0124 | 0.047 | 0.30 | 0.75 | 24.29 |
| 30 | 0.00219 | 0.22 | +0.040 | 1.9 | -0.01 | 100 % | 0.0100 | 0.0106 | 0.0124 | 0.038 | 0.43 | 0.93 | 28.95 |

Level 10 in redraw 4840: 192 rows; the 10 with the largest residuals make 59 % of the sum of squares.

### Ratios of RMSE, geometric mean over the redraws (SD of the logarithm over the redraws; lowest to highest)

| arm, RMSE in minutes | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix rule` | 0.807 | 0.721 | 0.859 | 0.746 |
| `mix learned` | 0.849 | 0.710 | 0.886 | 0.746 |
| `mix told` | 0.800 | 0.697 | 0.876 | 0.727 |
| `mix told low` | 0.760 | 0.693 | 0.823 | 0.712 |
| `mix plug` | 0.843 | 0.710 | 0.877 | 0.743 |
| `mix learned low` | 0.855 | 0.724 | 0.863 | 0.754 |
| `mix flat` | 0.844 | 0.745 | 0.848 | 0.770 |
| `mix rule again` | 0.809 | 0.723 | 0.857 | 0.748 |
| `mix learned again` | 0.854 | 0.711 | 0.891 | 0.747 |
| `reset rule` | 0.935 | 0.764 | 0.827 | 0.789 |
| `reset learned` | 0.991 | 0.759 | 0.852 | 0.794 |
| `reset told` | 0.937 | 0.751 | 0.854 | 0.778 |
| `reset told low` | 0.853 | 0.745 | 0.814 | 0.757 |

| ratio | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.051 (0.068; 0.98 to 1.35) | 0.986 (0.035; 0.90 to 1.06) | 1.030 (0.141; 0.55 to 1.25) | 1.000 (0.039; 0.87 to 1.08) |
| `mix told` / `mix rule` | 0.991 (0.069; 0.87 to 1.26) | 0.968 (0.034; 0.91 to 1.06) | 1.019 (0.226; 0.72 to 3.03) | 0.974 (0.030; 0.91 to 1.04) |
| `mix told low` / `mix rule` | 0.942 (0.084; 0.79 to 1.20) | 0.962 (0.034; 0.90 to 1.05) | 0.958 (0.302; 0.63 to 3.09) | 0.954 (0.035; 0.87 to 1.04) |
| `mix plug` / `mix rule` | 1.044 (0.068; 0.98 to 1.39) | 0.985 (0.033; 0.88 to 1.04) | 1.020 (0.142; 0.54 to 1.22) | 0.996 (0.038; 0.86 to 1.09) |
| `mix learned low` / `mix rule` | 1.060 (0.116; 0.85 to 1.43) | 1.005 (0.040; 0.93 to 1.12) | 1.004 (0.281; 0.35 to 1.74) | 1.011 (0.053; 0.85 to 1.14) |
| `mix flat` / `mix rule` | 1.046 (0.063; 0.97 to 1.28) | 1.034 (0.040; 0.97 to 1.16) | 0.987 (0.120; 0.54 to 1.19) | 1.032 (0.036; 0.91 to 1.11) |
| `mix rule again` / `mix rule` | 1.003 (0.020; 0.96 to 1.07) | 1.003 (0.011; 0.99 to 1.03) | 0.997 (0.016; 0.97 to 1.05) | 1.002 (0.009; 0.99 to 1.02) |
| `mix learned again` / `mix rule` | 1.058 (0.077; 0.98 to 1.35) | 0.987 (0.039; 0.89 to 1.08) | 1.037 (0.144; 0.56 to 1.28) | 1.002 (0.042; 0.87 to 1.11) |
| `reset learned` / `reset rule` | 1.060 (0.055; 1.00 to 1.29) | 0.992 (0.029; 0.95 to 1.06) | 1.031 (0.072; 0.92 to 1.29) | 1.006 (0.022; 0.97 to 1.06) |
| `reset told` / `reset rule` | 1.002 (0.056; 0.92 to 1.23) | 0.982 (0.033; 0.94 to 1.08) | 1.033 (0.210; 0.86 to 2.88) | 0.986 (0.027; 0.95 to 1.08) |
| `reset told low` / `reset rule` | 0.912 (0.079; 0.79 to 1.15) | 0.975 (0.036; 0.92 to 1.06) | 0.984 (0.267; 0.69 to 2.92) | 0.959 (0.031; 0.92 to 1.06) |

The same with and without level 30, the upper bound of the box.

| ratio | returns, batches 1-2 | returns, batches 1-2, without 30 | all batches | all batches, without 30 |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.051 | 1.019 | 1.000 | 0.982 |
| `mix told` / `mix rule` | 0.991 | 0.989 | 0.974 | 0.959 |
| `mix told low` / `mix rule` | 0.942 | 0.998 | 0.954 | 0.959 |
| `mix plug` / `mix rule` | 1.044 | 1.016 | 0.996 | 0.978 |
| `reset learned` / `reset rule` | 1.060 | 1.018 | 1.006 | 0.989 |

How far the mean of FOUR redraws moves: 5 % to 95 % of the geometric mean over 10,000 random fours of these redraws.

| ratio | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.008 to 1.118 | 0.959 to 1.013 | 0.885 to 1.117 | 0.964 to 1.028 |
| `mix rule again` / `mix rule` | 0.989 to 1.019 | 0.996 to 1.012 | 0.986 to 1.011 | 0.996 to 1.010 |
| `reset learned` / `reset rule` | 1.023 to 1.113 | 0.972 to 1.015 | 0.978 to 1.096 | 0.991 to 1.024 |

### Is the change found, and where does the estimate lie in batches 1 and 2 of returns?

Found: P(the regime began at the true change), after batch 1 and after batch 2; a birth one batch late does not count.  Then the share of visits whose estimate is more than 2.5 min off, split: nearer to the level BEFORE than to any other, or nearer to a THIRD level.  Last: the share of the summed squared error of batches 1 and 2 that these visits make.

| arm | found after 1 | after 2 | off after 1: before / third | off after 2 | their share of the error | recorded changes (23 true) |
|---|---|---|---|---|---|---|
| `mix rule` | 0.979 | 0.967 | 0.2 / 1.1 % | 0.0 / 0.7 % | 12 % | 24.8 |
| `mix learned` | 0.971 | 0.964 | 1.1 / 1.1 % | 0.0 / 0.4 % | 16 % | 26.0 |
| `mix told` | 0.979 | 0.973 | 0.2 / 0.6 % | 0.0 / 0.4 % | 9 % | 24.3 |
| `mix told low` | 0.987 | 0.976 | 0.2 / 0.7 % | 0.0 / 0.4 % | 11 % | 24.5 |
| `mix plug` | 0.972 | 0.964 | 0.7 / 0.9 % | 0.0 / 0.4 % | 14 % | 24.8 |
| `mix learned low` | 0.983 | 0.954 | 0.2 / 2.4 % | 0.0 / 1.7 % | 26 % | 31.9 |
| `mix flat` | 0.972 | 0.958 | 0.2 / 1.5 % | 0.0 / 1.1 % | 16 % | 25.4 |
| `mix rule again` | 0.977 | 0.966 | 0.0 / 1.1 % | 0.0 / 0.9 % | 12 % | 24.7 |
| `mix learned again` | 0.970 | 0.963 | 1.1 / 0.9 % | 0.0 / 0.4 % | 15 % | 25.8 |
| `reset rule` | 0.973 | 0.965 | 0.6 / 1.7 % | 0.0 / 1.5 % | 17 % | 25.5 |
| `reset learned` | 0.964 | 0.964 | 1.9 / 1.9 % | 0.0 / 1.9 % | 23 % | 26.2 |
| `reset told` | 0.975 | 0.974 | 0.7 / 1.5 % | 0.0 / 1.3 % | 16 % | 24.7 |
| `reset told low` | 0.985 | 0.978 | 0.2 / 1.5 % | 0.0 / 0.9 % | 15 % | 24.7 |

### RMSE by level, minutes, pooled over the redraws: batches 1-2 of returns; batches 3-12 of returns

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| `mix rule` | 1.25; 1.02 | 0.55; 0.54 | 0.28; 0.27 | 0.30; 0.30 | 0.70; 0.71 | 1.23; 1.07 |
| `mix learned` | 1.25; 0.97 | 0.58; 0.54 | 0.43; 0.27 | 0.34; 0.29 | 0.69; 0.71 | 1.35; 1.07 |
| `mix told` | 1.17; 0.96 | 0.64; 0.47 | 0.27; 0.27 | 0.30; 0.30 | 0.70; 0.71 | 1.23; 1.07 |
| `mix told low` | 1.15; 0.94 | 0.64; 0.47 | 0.30; 0.28 | 0.33; 0.31 | 0.73; 0.71 | 1.06; 1.06 |
| `mix plug` | 1.26; 0.97 | 0.56; 0.54 | 0.43; 0.26 | 0.30; 0.30 | 0.69; 0.70 | 1.33; 1.08 |
| `mix learned low` | 1.47; 1.02 | 0.61; 0.55 | 0.44; 0.28 | 0.34; 0.31 | 0.72; 0.71 | 1.15; 1.07 |
| `mix flat` | 1.36; 1.09 | 0.62; 0.60 | 0.28; 0.27 | 0.30; 0.30 | 0.70; 0.70 | 1.24; 1.07 |
| `mix rule again` | 1.25; 1.02 | 0.56; 0.55 | 0.27; 0.26 | 0.29; 0.30 | 0.70; 0.70 | 1.24; 1.08 |
| `mix learned again` | 1.26; 0.97 | 0.59; 0.54 | 0.43; 0.26 | 0.34; 0.30 | 0.69; 0.70 | 1.36; 1.08 |
| `reset rule` | 1.49; 1.16 | 0.59; 0.56 | 0.31; 0.27 | 0.31; 0.30 | 0.67; 0.70 | 1.48; 1.11 |
| `reset learned` | 1.50; 1.13 | 0.62; 0.56 | 0.47; 0.27 | 0.37; 0.30 | 0.65; 0.70 | 1.64; 1.11 |
| `reset told` | 1.44; 1.14 | 0.73; 0.49 | 0.30; 0.27 | 0.30; 0.30 | 0.67; 0.70 | 1.48; 1.11 |
| `reset told low` | 1.43; 1.14 | 0.73; 0.50 | 0.31; 0.28 | 0.34; 0.31 | 0.73; 0.71 | 1.09; 1.07 |

### Returns to 30 min, batch 1: the variance believed after it and the mean error (negative: too low), by the level before

| arm | mean error | RMSE | change found | from 10: error, s^2 (visits) | from 25 | from the others |
|---|---|---|---|---|---|---|
| `mix rule` | -1.30 | 1.32 | 0.970 | -1.19, 0.0100 (18) | -1.57, 0.0100 (23) | -1.22, 0.0100 (49) |
| `mix learned` | -1.47 | 1.51 | 0.958 | -1.50, 0.0186 (18) | -1.81, 0.0110 (23) | -1.29, 0.0118 (49) |
| `mix told` | -1.30 | 1.32 | 0.973 | -1.19, 0.0100 (18) | -1.57, 0.0100 (23) | -1.22, 0.0100 (49) |
| `mix told low` | -1.04 | 1.05 | 1.000 | -1.02, 0.0022 (18) | -1.01, 0.0022 (23) | -1.07, 0.0022 (49) |
| `mix plug` | -1.44 | 1.48 | 0.958 | -1.44, 0.0186 (18) | -1.82, 0.0110 (23) | -1.26, 0.0118 (49) |
| `mix learned low` | -1.15 | 1.19 | 0.999 | -1.46, 0.0166 (18) | -0.97, 0.0007 (23) | -1.11, 0.0021 (49) |
| `mix flat` | -1.31 | 1.33 | 0.970 | -1.18, 0.0100 (18) | -1.59, 0.0100 (23) | -1.22, 0.0100 (49) |
| `mix rule again` | -1.31 | 1.33 | 0.972 | -1.20, 0.0100 (18) | -1.57, 0.0100 (23) | -1.23, 0.0100 (49) |
| `mix learned again` | -1.47 | 1.51 | 0.960 | -1.52, 0.0187 (18) | -1.81, 0.0110 (23) | -1.30, 0.0118 (49) |
| `reset rule` | -1.61 | 1.64 | 0.960 | -1.46, 0.0100 (18) | -1.97, 0.0100 (23) | -1.50, 0.0100 (49) |
| `reset learned` | -1.84 | 1.88 | 0.943 | -1.88, 0.0188 (18) | -2.26, 0.0110 (23) | -1.62, 0.0118 (49) |
| `reset told` | -1.62 | 1.64 | 0.961 | -1.46, 0.0100 (18) | -1.98, 0.0100 (23) | -1.50, 0.0100 (49) |
| `reset told low` | -1.08 | 1.10 | 1.000 | -1.05, 0.0022 (18) | -1.02, 0.0022 (23) | -1.12, 0.0022 (49) |

`mix learned` - `mix rule` over the 540 returns, batches 1 and 2: sum +82.4 min^2; the 5 visits with the largest loss make +45.6, all others +36.8; median of a visit -0.0032; `learned` has the larger error in 46 % of the visits.

### Which returns make the difference to `rule`?  Batches 1 and 2 of all returns, summed over the redraws, min^2

Slow: P(the regime began at the true change) under `mix learned` below 0.9 after batch 1.

| returns | visits | `mix learned` - `mix rule` (ratio of pooled RMSE) | `mix plug` - `mix rule` | `reset learned` - `reset rule` |
|---|---|---|---|---|
| after 10 min, to 30 min | 18 | +20.4 (1.188) | +18.1 (1.168) | +35.2 (1.227) |
| after 10 min, to another level | 71 | +33.9 (1.217) | +31.6 (1.204) | +39.1 (1.203) |
| after another level, to 30 min | 72 | +33.2 (1.071) | +27.3 (1.059) | +56.2 (1.084) |
| all others | 379 | -5.0 (0.993) | -5.2 (0.993) | -4.9 (0.995) |
| all | 540 | +82.4 (1.055) | +71.8 (1.048) | +125.6 (1.063) |
| of these, slow | 46 | +66.7 (1.275) | +60.9 (1.253) | +83.3 (1.259) |
| not slow | 494 | +15.7 (1.013) | +10.9 (1.009) | +42.3 (1.025) |

### Is the pull at 30 min that of a normal law cut at the bound of the box?  Batch 1 of returns to 30, prior `reset`

Predicted: centre = best fit at level 30, sd = sqrt(believed s^2 / 4) / slope, cut at 30; it knows that the regime has changed.  Mean error, min.

| arm | level before | visits | believed s^2 / floor | sd of the law | predicted | recorded |
|---|---|---|---|---|---|---|
| `reset rule` | 10 | 18 | 1.00 | 1.32 | -1.54 | -1.46 |
| `reset rule` | 25 | 23 | 1.00 | 1.32 | -1.54 | -1.97 |
| `reset rule` | the others | 49 | 1.00 | 1.32 | -1.54 | -1.50 |
| `reset learned` | 10 | 18 | 1.88 | 1.80 | -1.90 | -1.88 |
| `reset learned` | 25 | 23 | 1.10 | 1.38 | -1.58 | -2.26 |
| `reset learned` | the others | 49 | 1.18 | 1.43 | -1.62 | -1.62 |

### `learned` without its carry-over (nocarry.py), prior `mix`: the reviewer's arm, one run a redraw, itself not reviewed

| ratio to `mix rule` | returns, batches 1-2 | the same without level 30 | returns, later | all batches |
|---|---|---|---|---|
| `mix learned` | 1.051 | 1.019 | 0.986 | 1.000 |
| `nocarry` | 1.067 | 0.956 | 0.976 | 1.004 |

| returns | visits | `mix learned` - `mix rule`, min^2 | without carry-over - `mix rule` | change found after batch 1: `mix rule` | `mix learned` | without carry-over |
|---|---|---|---|---|---|---|
| after 10 min, to 30 min | 18 | +20.4 | +8.8 | 0.987 | 0.993 | 0.999 |
| after 10 min, to another level | 71 | +33.9 | +32.2 | 0.930 | 0.888 | 0.898 |
| after another level, to 30 min | 72 | +33.2 | +125.0 | 0.966 | 0.949 | 0.896 |
| all others | 379 | -5.0 | -67.9 | 0.991 | 0.990 | 0.984 |
| all | 540 | +82.4 | +98.1 | 0.979 | 0.971 | 0.961 |

After 10 min, to another level: the 4 visits with the largest loss of `mix learned` make +35.6 of +33.9.

### Where `mix learned` loses to `mix rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | +0.37 | -0.29 | -0.73 | -2.07 | -1.61 | -0.68 | -0.41 | -5.42 |
| 10 | -0.08 | +0.22 | +0.30 | -0.36 | +0.06 | +0.64 | -0.08 | +0.70 |
| 15 | +0.67 | -0.01 | -0.01 | -0.02 | +0.02 | +0.00 | -0.00 | +0.66 |
| 20 | +0.19 | -0.02 | -0.02 | -0.04 | -0.01 | -0.01 | +0.00 | +0.09 |
| 25 | -0.08 | -0.02 | -0.00 | +0.03 | +0.09 | -0.03 | -0.03 | -0.05 |
| 30 | +1.57 | +0.21 | +0.10 | -0.10 | +0.99 | +0.37 | +0.34 | +3.48 |
| all | +2.65 | +0.09 | -0.36 | -2.56 | -0.46 | +0.30 | -0.18 | -0.52 |
| `mix rule` itself | 13.64 | 10.62 | 21.76 | 72.54 | 11.39 | 23.95 | 7.93 | 161.83 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | +0.24 (22) | -0.01 (13) | -0.01 (22) | -0.04 (14) | +0.46 (13) |
| from 10 | +0.49 (18) | - | +1.07 (19) | +0.40 (15) | -0.06 (19) | +1.13 (18) |
| from 15 | -0.23 (16) | -0.04 (17) | - | -0.01 (20) | -0.01 (17) | +0.16 (22) |
| from 20 | -0.22 (15) | -0.01 (21) | -0.01 (24) | - | -0.02 (23) | +0.17 (14) |
| from 25 | -0.01 (25) | -0.00 (18) | -0.00 (17) | -0.02 (11) | - | +0.93 (23) |
| from 30 | +0.05 (16) | -0.01 (12) | -0.00 (17) | -0.01 (22) | -0.04 (17) | - |

### Where `reset learned` loses to `reset rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | +0.38 | -0.30 | -0.65 | -1.42 | +0.11 | -1.31 | -0.41 | -3.60 |
| 10 | -0.02 | +0.19 | +0.28 | -0.26 | +0.05 | +0.68 | -0.08 | +0.84 |
| 15 | +0.75 | -0.01 | -0.02 | -0.05 | -0.01 | -0.00 | -0.00 | +0.67 |
| 20 | +0.28 | -0.01 | -0.01 | -0.00 | -0.01 | +0.01 | +0.00 | +0.26 |
| 25 | -0.07 | -0.06 | -0.04 | -0.04 | +0.01 | -0.10 | -0.03 | -0.33 |
| 30 | +2.50 | +0.55 | +0.34 | +0.10 | +0.68 | +0.18 | +0.34 | +4.69 |
| all | +3.83 | +0.36 | -0.11 | -1.66 | +0.83 | -0.55 | -0.18 | +2.53 |
| `reset rule` itself | 18.65 | 13.71 | 26.15 | 80.07 | 9.19 | 24.81 | 7.94 | 180.52 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | +0.23 (22) | -0.02 (13) | -0.02 (22) | -0.07 (14) | +0.99 (13) |
| from 10 | +0.51 (18) | - | +1.19 (19) | +0.60 (15) | -0.10 (19) | +1.96 (18) |
| from 15 | -0.11 (16) | -0.01 (17) | - | -0.01 (20) | -0.05 (17) | +0.35 (22) |
| from 20 | -0.06 (15) | -0.02 (21) | -0.01 (24) | - | -0.01 (23) | +0.29 (14) |
| from 25 | -0.19 (25) | +0.01 (18) | +0.01 (17) | -0.02 (11) | - | +1.38 (23) |
| from 30 | +0.04 (16) | +0.02 (12) | +0.00 (17) | -0.01 (22) | +0.00 (17) | - |

### Where `mix told low` loses to `mix rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | -0.66 | -0.68 | -1.41 | -3.15 | -1.76 | -0.85 | -0.31 | -8.82 |
| 10 | +0.48 | +0.15 | -0.33 | -2.01 | +1.40 | -0.49 | -0.18 | -0.99 |
| 15 | +0.04 | +0.03 | +0.05 | +0.10 | +0.03 | +0.08 | +0.02 | +0.35 |
| 20 | +0.08 | +0.05 | +0.06 | +0.11 | +0.03 | +0.04 | +0.02 | +0.38 |
| 25 | +0.18 | +0.05 | +0.08 | +0.14 | +0.05 | +0.04 | +0.04 | +0.58 |
| 30 | -1.93 | -0.52 | -0.51 | -0.31 | -1.72 | -0.77 | -0.63 | -6.38 |
| all | -1.80 | -0.92 | -2.05 | -5.12 | -1.98 | -1.95 | -1.04 | -14.87 |
| `mix rule` itself | 13.64 | 10.62 | 21.76 | 72.54 | 11.39 | 23.95 | 7.93 | 161.83 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | +0.89 (22) | +0.04 (13) | +0.03 (22) | +0.01 (14) | -0.54 (13) |
| from 10 | -0.65 (18) | - | +0.01 (19) | +0.04 (15) | +0.03 (19) | -0.55 (18) |
| from 15 | -0.30 (16) | -0.09 (17) | - | +0.05 (20) | +0.06 (17) | -0.46 (22) |
| from 20 | -0.38 (15) | -0.14 (21) | +0.04 (24) | - | +0.00 (23) | -0.48 (14) |
| from 25 | -0.60 (25) | -0.06 (18) | +0.03 (17) | +0.05 (11) | - | -1.72 (23) |
| from 30 | -0.19 (16) | +0.39 (12) | +0.02 (17) | +0.04 (22) | +0.30 (17) | - |

## E 52100, one ensemble: 12 redraws, 4840 to 4851

### The residual at the true theta, and what the filters believe

Standardised units; all redraws together.  Alike: correlation of the residuals of two rows of a batch; the redraws shuffle the rows of a level, so it is zero by construction and says nothing about a plant.  sd(theta): minutes, of the least-squares theta from the 8 rows of two batches at that slope, with the true variance and with the floor.  Slope: root mean square, from differences that end at the bounds of the box.  Best fit: minutes, theta in [1, 30] that fits the redraw's rows of the level best, mean over the redraws: its distance from the level is an error that no number of rows removes.

| level, min | mean square | / floor | mean | 4th moment (normal: 3) | alike | `rule` at its floor | `rule`, mean | `learned`, median, batch 3 on | `learned`, batches 1-2 | slope per min | sd(theta) true | sd(theta) floor | best fit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 0.00378 | 0.38 | +0.028 | 3.7 | -0.01 | 99 % | 0.0100 | 0.0106 | 0.0113 | 0.031 | 0.71 | 1.15 | 3.95 |
| 10 | 0.01615 | 1.62 | +0.010 | 8.7 | +0.01 | 81 % | 0.0130 | 0.0117 | 0.0118 | 0.323 | 0.14 | 0.11 | 10.06 |
| 15 | 0.00043 | 0.04 | -0.003 | 6.4 | -0.03 | 100 % | 0.0100 | 0.0105 | 0.0113 | 0.076 | 0.10 | 0.47 | 14.99 |
| 20 | 0.00019 | 0.02 | +0.009 | 2.5 | +0.01 | 100 % | 0.0100 | 0.0105 | 0.0113 | 0.059 | 0.08 | 0.60 | 19.85 |
| 25 | 0.00025 | 0.03 | +0.010 | 2.8 | +0.01 | 100 % | 0.0100 | 0.0105 | 0.0113 | 0.043 | 0.13 | 0.83 | 24.77 |
| 30 | 0.00007 | 0.01 | -0.001 | 3.7 | -0.03 | 100 % | 0.0100 | 0.0105 | 0.0115 | 0.034 | 0.08 | 1.04 | 30.00 |

Level 10 in redraw 4840: 192 rows; the 10 with the largest residuals make 59 % of the sum of squares.

### Ratios of RMSE, geometric mean over the redraws (SD of the logarithm over the redraws; lowest to highest)

| arm, RMSE in minutes | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix rule` | 0.517 | 0.502 | 0.641 | 0.526 |
| `mix learned` | 0.534 | 0.501 | 0.695 | 0.529 |
| `mix told` | 0.517 | 0.496 | 0.635 | 0.521 |
| `mix told low` | 0.477 | 0.496 | 0.439 | 0.513 |
| `mix plug` | 0.535 | 0.504 | 0.674 | 0.529 |
| `mix learned low` | 0.544 | 0.536 | 0.538 | 0.551 |
| `reset rule` | 0.632 | 0.527 | 0.616 | 0.557 |
| `reset learned` | 0.670 | 0.529 | 0.645 | 0.564 |

| ratio | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.032 (0.036; 0.98 to 1.10) | 0.998 (0.014; 0.97 to 1.02) | 1.084 (0.075; 0.96 to 1.20) | 1.006 (0.016; 0.98 to 1.03) |
| `mix told` / `mix rule` | 0.999 (0.012; 0.98 to 1.02) | 0.988 (0.020; 0.96 to 1.02) | 0.992 (0.015; 0.96 to 1.00) | 0.991 (0.015; 0.97 to 1.01) |
| `mix told low` / `mix rule` | 0.922 (0.134; 0.68 to 1.11) | 0.988 (0.072; 0.90 to 1.20) | 0.686 (0.555; 0.19 to 1.10) | 0.976 (0.041; 0.92 to 1.06) |
| `mix plug` / `mix rule` | 1.033 (0.036; 0.99 to 1.10) | 1.003 (0.021; 0.97 to 1.03) | 1.052 (0.079; 0.88 to 1.19) | 1.007 (0.018; 0.98 to 1.04) |
| `mix learned low` / `mix rule` | 1.051 (0.166; 0.87 to 1.44) | 1.068 (0.088; 0.97 to 1.27) | 0.840 (0.516; 0.28 to 1.51) | 1.049 (0.064; 0.97 to 1.23) |
| `reset learned` / `reset rule` | 1.060 (0.038; 1.00 to 1.16) | 1.003 (0.022; 0.96 to 1.03) | 1.048 (0.080; 0.89 to 1.16) | 1.014 (0.024; 0.97 to 1.07) |

The same with and without level 30, the upper bound of the box.

| ratio | returns, batches 1-2 | returns, batches 1-2, without 30 | all batches | all batches, without 30 |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.032 | 0.999 | 1.006 | 0.996 |
| `mix told` / `mix rule` | 0.999 | 1.000 | 0.991 | 0.991 |
| `mix told low` / `mix rule` | 0.922 | 1.074 | 0.976 | 1.060 |
| `mix plug` / `mix rule` | 1.033 | 1.004 | 1.007 | 0.998 |
| `reset learned` / `reset rule` | 1.060 | 1.008 | 1.014 | 0.998 |

How far the mean of FOUR redraws moves: 5 % to 95 % of the geometric mean over 10,000 random fours of these redraws.

| ratio | RET | LATE | FIRST | ALL |
|---|---|---|---|---|
| `mix learned` / `mix rule` | 1.008 to 1.057 | 0.989 to 1.008 | 1.031 to 1.139 | 0.995 to 1.017 |
| `reset learned` / `reset rule` | 1.036 to 1.088 | 0.987 to 1.017 | 0.991 to 1.102 | 0.998 to 1.032 |

### Is the change found, and where does the estimate lie in batches 1 and 2 of returns?

Found: P(the regime began at the true change), after batch 1 and after batch 2; a birth one batch late does not count.  Then the share of visits whose estimate is more than 2.5 min off, split: nearer to the level BEFORE than to any other, or nearer to a THIRD level.  Last: the share of the summed squared error of batches 1 and 2 that these visits make.

| arm | found after 1 | after 2 | off after 1: before / third | off after 2 | their share of the error | recorded changes (23 true) |
|---|---|---|---|---|---|---|
| `mix rule` | 0.992 | 0.985 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.2 |
| `mix learned` | 0.989 | 0.986 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.7 |
| `mix told` | 0.993 | 0.986 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.4 |
| `mix told low` | 0.999 | 0.991 | 0.0 / 0.0 % | 0.0 / 0.5 % | 6 % | 23.7 |
| `mix plug` | 0.989 | 0.985 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.2 |
| `mix learned low` | 0.999 | 0.974 | 0.0 / 0.0 % | 0.0 / 0.9 % | 12 % | 31.1 |
| `reset rule` | 0.989 | 0.987 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.3 |
| `reset learned` | 0.985 | 0.987 | 0.0 / 0.0 % | 0.0 / 0.0 % | 0 % | 23.6 |

### RMSE by level, minutes, pooled over the redraws: batches 1-2 of returns; batches 3-12 of returns

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| `mix rule` | 1.02; 1.10 | 0.29; 0.26 | 0.05; 0.04 | 0.13; 0.14 | 0.27; 0.23 | 0.64; 0.41 |
| `mix learned` | 1.01; 1.09 | 0.29; 0.27 | 0.05; 0.04 | 0.12; 0.14 | 0.31; 0.23 | 0.72; 0.41 |
| `mix told` | 1.02; 1.09 | 0.29; 0.24 | 0.05; 0.04 | 0.13; 0.15 | 0.26; 0.23 | 0.64; 0.40 |
| `mix told low` | 1.13; 1.17 | 0.29; 0.24 | 0.09; 0.04 | 0.18; 0.16 | 0.26; 0.24 | 0.10; 0.04 |
| `mix plug` | 1.01; 1.10 | 0.29; 0.27 | 0.05; 0.04 | 0.13; 0.15 | 0.32; 0.23 | 0.72; 0.42 |
| `mix learned low` | 1.29; 1.22 | 0.30; 0.40 | 0.08; 0.05 | 0.16; 0.16 | 0.26; 0.24 | 0.33; 0.13 |
| `reset rule` | 1.07; 1.15 | 0.35; 0.27 | 0.09; 0.04 | 0.11; 0.14 | 0.29; 0.22 | 1.03; 0.48 |
| `reset learned` | 1.06; 1.14 | 0.37; 0.27 | 0.10; 0.04 | 0.10; 0.14 | 0.38; 0.22 | 1.16; 0.50 |

### Returns to 30 min, batch 1: the variance believed after it and the mean error (negative: too low), by the level before

| arm | mean error | RMSE | change found | from 10: error, s^2 (visits) | from 25 | from the others |
|---|---|---|---|---|---|---|
| `mix rule` | -0.71 | 0.72 | 0.987 | -0.67, 0.0100 (8) | -0.94, 0.0100 (6) | -0.67, 0.0100 (22) |
| `mix learned` | -0.81 | 0.84 | 0.981 | -0.85, 0.0141 (8) | -1.15, 0.0110 (6) | -0.71, 0.0112 (22) |
| `mix told` | -0.71 | 0.72 | 0.988 | -0.68, 0.0100 (8) | -0.93, 0.0100 (6) | -0.66, 0.0100 (22) |
| `mix told low` | -0.10 | 0.12 | 1.000 | -0.12, 0.0001 (8) | -0.09, 0.0001 (6) | -0.10, 0.0001 (22) |
| `mix plug` | -0.80 | 0.83 | 0.979 | -0.81, 0.0141 (8) | -1.17, 0.0110 (6) | -0.69, 0.0112 (22) |
| `mix learned low` | -0.31 | 0.38 | 0.999 | -0.64, 0.0087 (8) | -0.16, 0.0002 (6) | -0.23, 0.0005 (22) |
| `reset rule` | -1.19 | 1.21 | 0.977 | -1.13, 0.0100 (8) | -1.54, 0.0100 (6) | -1.12, 0.0100 (22) |
| `reset learned` | -1.35 | 1.37 | 0.967 | -1.40, 0.0143 (8) | -1.78, 0.0110 (6) | -1.21, 0.0113 (22) |

`mix learned` - `mix rule` over the 216 returns, batches 1 and 2: sum +7.2 min^2; the 5 visits with the largest loss make +4.7, all others +2.6; median of a visit +0.0005; `learned` has the larger error in 56 % of the visits.

### Which returns make the difference to `rule`?  Batches 1 and 2 of all returns, summed over the redraws, min^2

Slow: P(the regime began at the true change) under `mix learned` below 0.9 after batch 1.

| returns | visits | `mix learned` - `mix rule` (ratio of pooled RMSE) | `mix plug` - `mix rule` | `reset learned` - `reset rule` |
|---|---|---|---|---|
| after 10 min, to 30 min | 8 | +3.0 (1.219) | +2.4 (1.182) | +7.7 (1.220) |
| after 10 min, to another level | 26 | +0.2 (1.009) | +0.3 (1.012) | -0.4 (0.984) |
| after another level, to 30 min | 28 | +4.6 (1.093) | +4.5 (1.091) | +12.3 (1.097) |
| all others | 154 | -0.6 (0.996) | +0.8 (1.005) | +2.3 (1.013) |
| all | 216 | +7.2 (1.030) | +8.0 (1.033) | +21.9 (1.060) |
| of these, slow | 10 | +4.5 (1.288) | +4.7 (1.297) | +7.8 (1.234) |
| not slow | 206 | +2.7 (1.012) | +3.3 (1.015) | +14.0 (1.043) |

### Is the pull at 30 min that of a normal law cut at the bound of the box?  Batch 1 of returns to 30, prior `reset`

Predicted: centre = best fit at level 30, sd = sqrt(believed s^2 / 4) / slope, cut at 30; it knows that the regime has changed.  Mean error, min.

| arm | level before | visits | believed s^2 / floor | sd of the law | predicted | recorded |
|---|---|---|---|---|---|---|
| `reset rule` | 10 | 8 | 1.00 | 1.47 | -1.17 | -1.13 |
| `reset rule` | 25 | 6 | 1.00 | 1.47 | -1.17 | -1.54 |
| `reset rule` | the others | 22 | 1.00 | 1.47 | -1.17 | -1.12 |
| `reset learned` | 10 | 8 | 1.43 | 1.75 | -1.40 | -1.40 |
| `reset learned` | 25 | 6 | 1.10 | 1.54 | -1.23 | -1.78 |
| `reset learned` | the others | 22 | 1.13 | 1.55 | -1.24 | -1.21 |

### Where `mix learned` loses to `mix rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | -0.10 | -0.07 | -0.19 | -0.15 | -0.12 | -0.53 | -0.11 | -1.27 |
| 10 | +0.01 | -0.00 | +0.04 | +0.07 | +0.00 | +0.02 | -0.05 | +0.09 |
| 15 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.01 |
| 20 | -0.01 | -0.00 | -0.00 | -0.00 | +0.00 | +0.02 | -0.00 | +0.00 |
| 25 | +0.15 | -0.01 | -0.01 | -0.02 | +0.65 | -0.01 | +0.01 | +0.76 |
| 30 | +0.53 | +0.10 | +0.09 | +0.04 | +0.43 | +0.02 | +0.25 | +1.47 |
| all | +0.58 | +0.02 | -0.07 | -0.06 | +0.97 | -0.47 | +0.10 | +1.06 |
| `mix rule` itself | 4.92 | 4.90 | 10.27 | 35.38 | 5.29 | 15.95 | 3.11 | 79.81 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | -0.00 (9) | +0.00 (3) | -0.00 (11) | -0.02 (4) | +0.09 (5) |
| from 10 | +0.07 (5) | - | +0.00 (5) | -0.01 (7) | -0.01 (9) | +0.37 (8) |
| from 15 | -0.14 (8) | -0.01 (6) | - | -0.00 (5) | -0.01 (8) | +0.07 (11) |
| from 20 | +0.04 (7) | +0.01 (9) | +0.00 (11) | - | +0.01 (9) | +0.08 (6) |
| from 25 | -0.10 (8) | +0.00 (9) | +0.00 (7) | -0.00 (5) | - | +0.48 (6) |
| from 30 | -0.09 (8) | +0.00 (3) | +0.00 (10) | -0.00 (8) | +0.31 (6) | - |

### Where `reset learned` loses to `reset rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | -0.14 | -0.09 | -0.18 | -0.24 | -0.17 | -0.14 | -0.11 | -1.08 |
| 10 | +0.07 | +0.00 | +0.02 | +0.06 | +0.00 | +0.01 | -0.05 | +0.11 |
| 15 | +0.01 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 | +0.00 | +0.00 |
| 20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.00 | +0.00 | -0.00 | -0.05 |
| 25 | +0.34 | -0.01 | -0.01 | +0.01 | +0.36 | -0.05 | +0.01 | +0.64 |
| 30 | +1.30 | +0.37 | +0.28 | +0.16 | +0.35 | +0.07 | +0.25 | +2.78 |
| all | +1.57 | +0.26 | +0.09 | -0.02 | +0.54 | -0.12 | +0.10 | +2.41 |
| `reset rule` itself | 8.27 | 6.37 | 12.46 | 38.52 | 4.75 | 16.28 | 3.11 | 89.76 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | +0.00 (9) | -0.00 (3) | -0.01 (11) | -0.02 (4) | +0.32 (5) |
| from 10 | -0.06 (5) | - | +0.00 (5) | -0.01 (7) | -0.00 (9) | +0.96 (8) |
| from 15 | -0.11 (8) | -0.01 (6) | - | +0.00 (5) | -0.00 (8) | +0.30 (11) |
| from 20 | -0.05 (7) | +0.06 (9) | +0.00 (11) | - | -0.01 (9) | +0.30 (6) |
| from 25 | -0.09 (8) | +0.03 (9) | -0.00 (7) | -0.01 (5) | - | +0.93 (6) |
| from 30 | -0.07 (8) | +0.01 (3) | -0.00 (10) | -0.00 (8) | +0.69 (6) | - |

### Where `mix told low` loses to `mix rule`: difference of the summed squared error per redraw, min^2, by level and batch of the visit

| level | return 1 | return 2 | return 3-4 | return 5-12 | new 1-2 | new 3-12 | opening visit | all |
|---|---|---|---|---|---|---|---|---|
| 5 | +0.65 | +0.74 | +2.11 | +2.59 | +1.00 | +2.69 | +0.04 | +9.83 |
| 10 | +0.03 | -0.01 | +0.01 | -0.28 | +0.00 | -0.08 | -0.06 | -0.39 |
| 15 | +0.02 | +0.00 | +0.01 | +0.01 | -0.00 | -0.00 | -0.00 | +0.04 |
| 20 | +0.06 | +0.02 | +0.04 | +0.10 | +0.03 | +0.05 | +0.00 | +0.31 |
| 25 | -0.05 | +0.04 | +0.04 | +0.06 | -1.13 | +0.01 | +0.01 | -1.02 |
| 30 | -1.53 | -0.90 | -1.39 | -3.58 | -1.71 | -1.85 | -1.06 | -12.03 |
| all | -0.81 | -0.11 | +0.81 | -1.10 | -1.82 | +0.82 | -1.07 | -3.27 |
| `mix rule` itself | 4.92 | 4.90 | 10.27 | 35.38 | 5.29 | 15.95 | 3.11 | 79.81 |

The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.

| a visit's difference, min^2 | to 5 | to 10 | to 15 | to 20 | to 25 | to 30 |
|---|---|---|---|---|---|---|
| from 5 | - | -0.00 (9) | +0.01 (3) | +0.03 (11) | +0.13 (4) | -0.71 (5) |
| from 10 | +0.41 (5) | - | +0.01 (5) | +0.03 (7) | +0.01 (9) | -0.73 (8) |
| from 15 | +0.66 (8) | -0.02 (6) | - | +0.01 (5) | -0.00 (8) | -0.76 (11) |
| from 20 | +0.42 (7) | +0.03 (9) | +0.01 (11) | - | +0.05 (9) | -0.71 (6) |
| from 25 | +0.50 (8) | +0.00 (9) | +0.01 (7) | +0.03 (5) | - | -1.19 (6) |
| from 30 | +0.31 (8) | +0.00 (3) | +0.01 (10) | +0.03 (8) | -0.20 (6) | - |

