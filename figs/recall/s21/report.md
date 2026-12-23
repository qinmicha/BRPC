# v5.21 nine-feature ensembles with fresh training seeds

**FAIL: readings 1 (theta error), 2 (honest intervals), 4 (the memory's gain at revisits kept) of four do not hold for E, the 20 nine-feature ensembles of five, against A, the file in use (12 of 96 conditions missed).** The joint claim is not established, also if only one or two conditions are missed narrowly; the misses are given with their excess and are not put down to chance. Neither outcome is physical replication: the rows are the same, and twenty training draws are no twenty plants (16 of 20 gives a one-sided 95 % lower bound of 0.60 for the share of draws). Neither changes v5.12. No rescue arm, no retuning.

Emulators: A the file in use; B A with v5.7's correction, cross-fitted by level; E ensembles of five networks on nine features, each ensemble an emulator of its own; F ensembles of five networks on the six inputs, matched to E's by training seeds, validation rows and batches. E is primary, A the reference; the others have no role. Errors in minutes, posterior mean minus truth. Averages: splits, then stream seeds, then the 20 ensembles; ratios and differences last.

## The four readings, E against A

| reading |  | conditions | missed | holds | holds for single ensembles (no role) | holds with one ensemble left out (no role) | holds without 30 min (no role) |
|---|---|---|---|---|---|---|---|
| 1 | theta error | 26 | 6 | no | 8 of 20 | 0 of 20 | no |
| 2 | honest intervals | 64 | 4 | no | 9 of 20 | 0 of 20 | no |
| 3 | first visits not harmed by the memory | 4 | 0 | yes | 20 of 20 | 20 of 20 | yes |
| 4 | the memory's gain at revisits kept | 2 | 2 | no | 9 of 20 | 0 of 20 | no |

Every condition (all are required). The last five columns have no role: the condition for each ensemble alone, and with every batch at 30 min left out.

| reading | setting | what | value | limit | holds | sd over the ensembles | smallest | largest | ensembles that meet it alone | value without 30 min |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | R4 flat | RMSE, E / A | 0.7127 | <= 0.9500 | yes | 0.1595 | 0.5146 | 1.1355 | 18 | 0.7649 |
| 1 | R4 flat | RMSE at 5 min, E - A | -0.0593 | <= +0.0500 | yes | 0.3640 | -0.5437 | +0.8816 | 17 | -0.0593 |
| 1 | R4 flat | RMSE at 10 min, E - A | -0.1945 | <= +0.0500 | yes | 0.0246 | -0.2391 | -0.1510 | 20 | -0.1945 |
| 1 | R4 veto | RMSE, E / A | 0.7270 | <= 0.9500 | yes | 0.2317 | 0.4695 | 1.3248 | 18 | 0.7905 |
| 1 | R4 veto | RMSE at 5 min, E - A | +0.0360 | <= +0.0500 | yes | 0.4818 | -0.5619 | +1.2413 | 11 | +0.0360 |
| 1 | R4 veto | RMSE at 10 min, E - A | -0.1973 | <= +0.0500 | yes | 0.0225 | -0.2373 | -0.1582 | 20 | -0.1973 |
| 1 | R20 flat | RMSE, E / A | 0.7157 | <= 0.9500 | yes | 0.3181 | 0.3426 | 1.5006 | 17 | 0.8882 |
| 1 | R20 flat | RMSE at 5 min, E - A | +0.2112 | <= +0.0500 | no | 0.5445 | -0.4739 | +1.5359 | 9 | +0.2112 |
| 1 | R20 flat | RMSE at 10 min, E - A | -0.1134 | <= +0.0500 | yes | 0.0288 | -0.1481 | -0.0244 | 20 | -0.1134 |
| 1 | R20 veto | RMSE, E / A | 0.7215 | <= 0.9500 | yes | 0.3713 | 0.3158 | 1.6417 | 16 | 0.9128 |
| 1 | R20 veto | RMSE at 5 min, E - A | +0.2686 | <= +0.0500 | no | 0.6139 | -0.4609 | +1.7540 | 10 | +0.2686 |
| 1 | R20 veto | RMSE at 10 min, E - A | -0.1138 | <= +0.0500 | yes | 0.0288 | -0.1478 | -0.0247 | 20 | -0.1138 |
| 1 | P4 flat | RMSE, E / A | 0.7397 | <= 0.9500 | yes | 0.2309 | 0.4780 | 1.3338 | 18 | 0.8088 |
| 1 | P4 flat | RMSE at 5 min, E - A | +0.0544 | <= +0.0500 | no | 0.4803 | -0.5565 | +1.2431 | 11 | +0.0544 |
| 1 | P4 flat | RMSE at 10 min, E - A | -0.1743 | <= +0.0500 | yes | 0.0226 | -0.2153 | -0.1309 | 20 | -0.1743 |
| 1 | P4 veto | RMSE, E / A | 0.7392 | <= 0.9500 | yes | 0.2306 | 0.4781 | 1.3326 | 18 | 0.8078 |
| 1 | P4 veto | RMSE at 5 min, E - A | +0.0544 | <= +0.0500 | no | 0.4803 | -0.5565 | +1.2431 | 11 | +0.0544 |
| 1 | P4 veto | RMSE at 10 min, E - A | -0.1788 | <= +0.0500 | yes | 0.0225 | -0.2204 | -0.1360 | 20 | -0.1788 |
| 1 | P20 flat | RMSE, E / A | 0.7133 | <= 0.9500 | yes | 0.3486 | 0.3217 | 1.5477 | 17 | 0.8817 |
| 1 | P20 flat | RMSE at 5 min, E - A | +0.2026 | <= +0.0500 | no | 0.5917 | -0.5189 | +1.5861 | 10 | +0.2026 |
| 1 | P20 flat | RMSE at 10 min, E - A | -0.1138 | <= +0.0500 | yes | 0.0272 | -0.1504 | -0.0304 | 20 | -0.1138 |
| 1 | P20 veto | RMSE, E / A | 0.7133 | <= 0.9500 | yes | 0.3486 | 0.3217 | 1.5477 | 17 | 0.8817 |
| 1 | P20 veto | RMSE at 5 min, E - A | +0.2026 | <= +0.0500 | no | 0.5917 | -0.5189 | +1.5861 | 10 | +0.2026 |
| 1 | P20 veto | RMSE at 10 min, E - A | -0.1138 | <= +0.0500 | yes | 0.0272 | -0.1504 | -0.0304 | 20 | -0.1138 |
| 1 | mode 0 | RMSE, E / A | 0.8885 | <= 1.0500 | yes | 0.1251 | 0.6875 | 1.1703 | 18 | 0.8885 |
| 1 | all eight | ensembles (of 20) with a lower RMSE than A, averaged over the eight | 18 | >= 16 | yes | 0.3078 | 0 | 1 | 18 | 16 |
| 2 | R4 flat | coverage at 5-25 min, E | 0.9559 | >= 0.9000 | yes | 0.0185 | 0.8880 | 0.9745 | 19 | 0.9559 |
| 2 | R4 flat | coverage at 5-25 min, A - E | -0.0246 | <= +0.0200 | yes | 0.0185 | -0.0432 | +0.0433 | 19 | -0.0246 |
| 2 | R4 flat | coverage at 5 min, A - E | -0.0722 | <= +0.0500 | yes | 0.0863 | -0.1106 | +0.2674 | 19 | -0.0722 |
| 2 | R4 flat | coverage at 10 min, A - E | -0.0507 | <= +0.0500 | yes | 0.0296 | -0.1053 | +0.0265 | 20 | -0.0507 |
| 2 | R4 flat | coverage at 15 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 flat | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 flat | coverage at 25 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 flat | interval score at 5-25 min, E - A | -0.4229 | <= +0.0000 | yes | 0.4692 | -0.6789 | +1.2847 | 18 | -0.4229 |
| 2 | R4 veto | coverage at 5-25 min, E | 0.9527 | >= 0.9000 | yes | 0.0319 | 0.8274 | 0.9750 | 19 | 0.9527 |
| 2 | R4 veto | coverage at 5-25 min, A - E | -0.0171 | <= +0.0200 | yes | 0.0319 | -0.0394 | +0.1082 | 19 | -0.0171 |
| 2 | R4 veto | coverage at 5 min, A - E | -0.0371 | <= +0.0500 | yes | 0.1554 | -0.0947 | +0.5894 | 18 | -0.0371 |
| 2 | R4 veto | coverage at 10 min, A - E | -0.0484 | <= +0.0500 | yes | 0.0303 | -0.1023 | +0.0303 | 20 | -0.0484 |
| 2 | R4 veto | coverage at 15 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 veto | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 veto | coverage at 25 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R4 veto | interval score at 5-25 min, E - A | -0.2065 | <= +0.0000 | yes | 0.8430 | -0.6007 | +3.0532 | 18 | -0.2065 |
| 2 | R20 flat | coverage at 5-25 min, E | 0.9158 | >= 0.9000 | yes | 0.0502 | 0.7681 | 0.9600 | 16 | 0.9158 |
| 2 | R20 flat | coverage at 5-25 min, A - E | -0.0358 | <= +0.0200 | yes | 0.0502 | -0.0800 | +0.1119 | 18 | -0.0358 |
| 2 | R20 flat | coverage at 5 min, A - E | -0.0035 | <= +0.0500 | yes | 0.2115 | -0.1667 | +0.6815 | 16 | -0.0035 |
| 2 | R20 flat | coverage at 10 min, A - E | +0.0469 | <= +0.0500 | yes | 0.0896 | -0.0222 | +0.3741 | 14 | +0.0469 |
| 2 | R20 flat | coverage at 15 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R20 flat | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R20 flat | coverage at 25 min, A - E | -0.2222 | <= +0.0500 | yes | 0.0000 | -0.2222 | -0.2222 | 20 | -0.2222 |
| 2 | R20 flat | interval score at 5-25 min, E - A | +0.5080 | <= +0.0000 | no | 2.2288 | -0.5670 | +9.0162 | 14 | +0.5080 |
| 2 | R20 veto | coverage at 5-25 min, E | 0.9070 | >= 0.9000 | yes | 0.0588 | 0.7481 | 0.9593 | 13 | 0.9070 |
| 2 | R20 veto | coverage at 5-25 min, A - E | -0.0536 | <= +0.0200 | yes | 0.0588 | -0.1059 | +0.1052 | 18 | -0.0536 |
| 2 | R20 veto | coverage at 5 min, A - E | +0.0494 | <= +0.0500 | yes | 0.2521 | -0.1593 | +0.7852 | 12 | +0.0494 |
| 2 | R20 veto | coverage at 10 min, A - E | +0.0343 | <= +0.0500 | yes | 0.0976 | -0.0407 | +0.3926 | 16 | +0.0343 |
| 2 | R20 veto | coverage at 15 min, A - E | -0.0037 | <= +0.0500 | yes | 0.0000 | -0.0037 | -0.0037 | 20 | -0.0037 |
| 2 | R20 veto | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | R20 veto | coverage at 25 min, A - E | -0.3481 | <= +0.0500 | yes | 0.0000 | -0.3481 | -0.3481 | 20 | -0.3481 |
| 2 | R20 veto | interval score at 5-25 min, E - A | +0.7472 | <= +0.0000 | no | 2.7687 | -0.6036 | +10.8247 | 14 | +0.7472 |
| 2 | P4 flat | coverage at 5-25 min, E | 0.9519 | >= 0.9000 | yes | 0.0331 | 0.8255 | 0.9756 | 19 | 0.9519 |
| 2 | P4 flat | coverage at 5-25 min, A - E | -0.0186 | <= +0.0200 | yes | 0.0331 | -0.0422 | +0.1079 | 18 | -0.0186 |
| 2 | P4 flat | coverage at 5 min, A - E | -0.0367 | <= +0.0500 | yes | 0.1612 | -0.0985 | +0.5970 | 18 | -0.0367 |
| 2 | P4 flat | coverage at 10 min, A - E | -0.0563 | <= +0.0500 | yes | 0.0313 | -0.1126 | +0.0259 | 20 | -0.0563 |
| 2 | P4 flat | coverage at 15 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 flat | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 flat | coverage at 25 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 flat | interval score at 5-25 min, E - A | -0.1956 | <= +0.0000 | yes | 0.8651 | -0.6027 | +2.9930 | 18 | -0.1956 |
| 2 | P4 veto | coverage at 5-25 min, E | 0.9519 | >= 0.9000 | yes | 0.0331 | 0.8255 | 0.9756 | 19 | 0.9519 |
| 2 | P4 veto | coverage at 5-25 min, A - E | -0.0186 | <= +0.0200 | yes | 0.0331 | -0.0422 | +0.1079 | 18 | -0.0186 |
| 2 | P4 veto | coverage at 5 min, A - E | -0.0367 | <= +0.0500 | yes | 0.1612 | -0.0985 | +0.5970 | 18 | -0.0367 |
| 2 | P4 veto | coverage at 10 min, A - E | -0.0563 | <= +0.0500 | yes | 0.0313 | -0.1126 | +0.0259 | 20 | -0.0563 |
| 2 | P4 veto | coverage at 15 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 veto | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 veto | coverage at 25 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P4 veto | interval score at 5-25 min, E - A | -0.1948 | <= +0.0000 | yes | 0.8644 | -0.5981 | +2.9919 | 18 | -0.1948 |
| 2 | P20 flat | coverage at 5-25 min, E | 0.9017 | >= 0.9000 | yes | 0.0547 | 0.7527 | 0.9507 | 13 | 0.9017 |
| 2 | P20 flat | coverage at 5-25 min, A - E | -0.0577 | <= +0.0200 | yes | 0.0547 | -0.1067 | +0.0913 | 18 | -0.0577 |
| 2 | P20 flat | coverage at 5 min, A - E | -0.0018 | <= +0.0500 | yes | 0.2498 | -0.2033 | +0.7233 | 13 | -0.0018 |
| 2 | P20 flat | coverage at 10 min, A - E | +0.0068 | <= +0.0500 | yes | 0.0836 | -0.0767 | +0.3000 | 17 | +0.0068 |
| 2 | P20 flat | coverage at 15 min, A - E | -0.0033 | <= +0.0500 | yes | 0.0000 | -0.0033 | -0.0033 | 20 | -0.0033 |
| 2 | P20 flat | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P20 flat | coverage at 25 min, A - E | -0.2900 | <= +0.0500 | yes | 0.0000 | -0.2900 | -0.2900 | 20 | -0.2900 |
| 2 | P20 flat | interval score at 5-25 min, E - A | +0.6038 | <= +0.0000 | no | 2.5687 | -0.6830 | +10.1387 | 14 | +0.6038 |
| 2 | P20 veto | coverage at 5-25 min, E | 0.9017 | >= 0.9000 | yes | 0.0547 | 0.7527 | 0.9507 | 13 | 0.9017 |
| 2 | P20 veto | coverage at 5-25 min, A - E | -0.0577 | <= +0.0200 | yes | 0.0547 | -0.1067 | +0.0913 | 18 | -0.0577 |
| 2 | P20 veto | coverage at 5 min, A - E | -0.0018 | <= +0.0500 | yes | 0.2498 | -0.2033 | +0.7233 | 13 | -0.0018 |
| 2 | P20 veto | coverage at 10 min, A - E | +0.0068 | <= +0.0500 | yes | 0.0836 | -0.0767 | +0.3000 | 17 | +0.0068 |
| 2 | P20 veto | coverage at 15 min, A - E | -0.0033 | <= +0.0500 | yes | 0.0000 | -0.0033 | -0.0033 | 20 | -0.0033 |
| 2 | P20 veto | coverage at 20 min, A - E | +0.0000 | <= +0.0500 | yes | 0.0000 | +0.0000 | +0.0000 | 20 | +0.0000 |
| 2 | P20 veto | coverage at 25 min, A - E | -0.2900 | <= +0.0500 | yes | 0.0000 | -0.2900 | -0.2900 | 20 | -0.2900 |
| 2 | P20 veto | interval score at 5-25 min, E - A | +0.6038 | <= +0.0000 | no | 2.5687 | -0.6830 | +10.1387 | 14 | +0.6038 |
| 3 | R4 | early first-visit MAE of E, veto / flat | 1.0086 | <= 1.0200 | yes | 0.0070 | 1.0000 | 1.0192 | 20 | 1.0131 |
| 3 | R20 | early first-visit MAE of E, veto / flat | 1.0000 | <= 1.0200 | yes | 0.0000 | 1.0000 | 1.0000 | 20 | 1.0000 |
| 3 | P4 | early first-visit MAE of E, veto / flat | 1.0012 | <= 1.0200 | yes | 0.0018 | 1.0000 | 1.0049 | 20 | 1.0032 |
| 3 | P20 | early first-visit MAE of E, veto / flat | 1.0000 | <= 1.0200 | yes | 0.0000 | 1.0000 | 1.0000 | 20 | 1.0000 |
| 4 | R4 | early revisit gain of E, flat - veto MAE | +0.0710 | >= +0.0734 | no | 0.0569 | -0.0597 | +0.1430 | 11 | +0.0292 |
| 4 | R20 | early revisit gain of E, flat - veto MAE | +0.0137 | >= +0.0224 | no | 0.0503 | -0.1022 | +0.0895 | 9 | +0.0002 |

Missed: R20 flat, RMSE at 5 min, E - A: 0.21118371, limit <= 0.05, excess 0.1612; R20 veto, RMSE at 5 min, E - A: 0.26859067, limit <= 0.05, excess 0.2186; P4 flat, RMSE at 5 min, E - A: 0.05436746, limit <= 0.05, excess 0.004367; P4 veto, RMSE at 5 min, E - A: 0.05436746, limit <= 0.05, excess 0.004367; P20 flat, RMSE at 5 min, E - A: 0.20257334, limit <= 0.05, excess 0.1526; P20 veto, RMSE at 5 min, E - A: 0.20257334, limit <= 0.05, excess 0.1526; R20 flat, interval score at 5-25 min, E - A: 0.50795086, limit <= 0, excess 0.508; R20 veto, interval score at 5-25 min, E - A: 0.7472413, limit <= 0, excess 0.7472; P20 flat, interval score at 5-25 min, E - A: 0.60384387, limit <= 0, excess 0.6038; P20 veto, interval score at 5-25 min, E - A: 0.60384387, limit <= 0, excess 0.6038; R4, early revisit gain of E, flat - veto MAE: 0.070951813, limit >= 0.073366, excess 0.002414; R20, early revisit gain of E, flat - veto MAE: 0.013681105, limit >= 0.022412, excess 0.008731.

## Without a role from here on

### E against F

**Not separated:** this rule does not separate the features from the averaging of five networks, which does not show that six inputs do as well. E's RMSE, averaged over the 8 stream-rule combinations, is 0.802 times F's (better: at most 0.95); 14 of 20 ensembles have the lower one of their pair, 6 the higher one (asked: 16). Difference in the pairs -0.1221 min, sd 0.3173, -0.6566 to +0.6130. Combination by combination the ratio is at most 0.95 in 8 of 8, the largest is 0.851 (R4 flat); in mode 0, which the rule leaves out, it is 0.839.

|  | RMSE of E | RMSE of F | E / F | pairs in which E's is lower | coverage at 5-25 min, E - F | interval score, E - F |
|---|---|---|---|---|---|---|
| R4 flat | 0.5516 | 0.6483 | 0.851 | 16 of 20 | +0.0043 | -0.0936 |
| R4 veto | 0.5214 | 0.6372 | 0.818 | 15 of 20 | +0.0086 | -0.1096 |
| R20 flat | 0.4627 | 0.5894 | 0.785 | 14 of 20 | +0.0054 | -0.1060 |
| R20 veto | 0.4520 | 0.5742 | 0.787 | 13 of 20 | +0.0079 | -0.2419 |
| P4 flat | 0.5286 | 0.6463 | 0.818 | 15 of 20 | +0.0090 | -0.1156 |
| P4 veto | 0.5287 | 0.6464 | 0.818 | 15 of 20 | +0.0090 | -0.1147 |
| P20 flat | 0.4578 | 0.5976 | 0.766 | 14 of 20 | +0.0156 | -0.5056 |
| P20 veto | 0.4578 | 0.5976 | 0.766 | 14 of 20 | +0.0156 | -0.5056 |

### E against B

**Not separated:** this rule does not separate E from the file with v5.7's correction, which does not show that they do equally well. E's RMSE, averaged over the 6 stream-rule combinations, is 0.984 times B's (better: at most 0.95); 12 of 20 ensembles have the lower one of their pair, 8 the higher one (asked: 16). Difference in the pairs -0.0082 min, sd 0.1753, -0.2067 to +0.4330. Combination by combination the ratio is at most 0.95 in 2 of 6, the largest is 1.163 (R20 veto).

|  | RMSE of E | RMSE of B | E / B | pairs in which E's is lower | coverage at 5-25 min, E - B | interval score, E - B |
|---|---|---|---|---|---|---|
| R4 flat | 0.5516 | 0.6218 | 0.887 | 18 of 20 | +0.0246 | -0.4784 |
| R4 veto | 0.5214 | 0.5554 | 0.939 | 12 of 20 | +0.0171 | -0.2552 |
| R20 flat | 0.4627 | 0.4215 | 1.098 | 10 of 20 | -0.0087 | +0.5484 |
| R20 veto | 0.4520 | 0.3888 | 1.163 | 10 of 20 | -0.0167 | +0.8921 |
| P4 flat | 0.5286 | 0.5529 | 0.956 | 12 of 20 | +0.0186 | -0.2432 |
| P4 veto | 0.5287 | 0.5537 | 0.955 | 12 of 20 | +0.0186 | -0.2425 |

The rule, written down before any of these numbers was seen: E is better if its RMSE, averaged over the combinations in which both are defined and over the ensembles, is at most 0.95 times the other's and at least 80 % of the ensembles have a lower one than their partner (F: the ensemble of the same training seeds; B: one emulator); worse if both hold with the two exchanged; otherwise not separated. Neither conclusion has a part in the verdict.

### Every ensemble alone

| ensemble | RMSE / A's, R4 flat | RMSE / A's, R4 veto | RMSE / A's, R20 flat | RMSE / A's, R20 veto | RMSE / A's, P4 flat | RMSE / A's, P4 veto | RMSE / A's, P20 flat | RMSE / A's, P20 veto | RMSE / A's, mode 0 | lower than A averaged over the eight | lower separately in | reading 1 (missed) | reading 2 (missed) | reading 3 (missed) | reading 4 (missed) | all four |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E 52100 | 0.759 | 0.786 | 0.780 | 0.785 | 0.798 | 0.797 | 0.776 | 0.776 | 0.768 | yes | 8 of 8 | no (7) | no (7) | yes (0) | no (2) | no |
| E 52105 | 0.599 | 0.565 | 0.467 | 0.443 | 0.576 | 0.576 | 0.443 | 0.443 | 0.842 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52110 | 0.792 | 0.783 | 0.761 | 0.678 | 0.777 | 0.777 | 0.688 | 0.688 | 0.964 | yes | 8 of 8 | no (8) | yes (0) | yes (0) | yes (0) | no |
| E 52115 | 0.695 | 0.675 | 0.625 | 0.557 | 0.681 | 0.681 | 0.563 | 0.563 | 0.978 | yes | 8 of 8 | no (1) | yes (0) | yes (0) | yes (0) | no |
| E 52120 | 0.617 | 0.591 | 0.580 | 0.587 | 0.603 | 0.603 | 0.583 | 0.583 | 1.170 | yes | 8 of 8 | no (1) | no (5) | yes (0) | no (1) | no |
| E 52125 | 0.515 | 0.469 | 0.361 | 0.366 | 0.478 | 0.478 | 0.367 | 0.367 | 1.050 | yes | 8 of 8 | yes (0) | no (4) | yes (0) | no (1) | no |
| E 52130 | 0.668 | 0.641 | 0.590 | 0.538 | 0.662 | 0.662 | 0.519 | 0.519 | 0.687 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52135 | 0.632 | 0.596 | 0.499 | 0.435 | 0.614 | 0.613 | 0.457 | 0.457 | 0.856 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52140 | 0.515 | 0.476 | 0.343 | 0.316 | 0.485 | 0.485 | 0.322 | 0.322 | 0.866 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52145 | 0.732 | 0.777 | 0.823 | 0.846 | 0.789 | 0.789 | 0.827 | 0.827 | 0.902 | yes | 8 of 8 | no (7) | no (12) | yes (0) | no (2) | no |
| E 52150 | 0.691 | 0.691 | 0.668 | 0.675 | 0.702 | 0.701 | 0.671 | 0.671 | 0.809 | yes | 8 of 8 | no (4) | yes (0) | yes (0) | no (2) | no |
| E 52155 | 0.573 | 0.542 | 0.454 | 0.406 | 0.560 | 0.560 | 0.442 | 0.442 | 0.828 | yes | 8 of 8 | yes (0) | no (1) | yes (0) | yes (0) | no |
| E 52160 | 0.655 | 0.614 | 0.549 | 0.525 | 0.634 | 0.633 | 0.515 | 0.515 | 0.740 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52165 | 1.136 | 1.325 | 1.501 | 1.585 | 1.330 | 1.328 | 1.535 | 1.535 | 1.061 | no | 0 of 8 | no (18) | no (34) | yes (0) | no (2) | no |
| E 52170 | 0.730 | 0.807 | 0.905 | 0.983 | 0.823 | 0.822 | 0.948 | 0.948 | 0.782 | yes | 8 of 8 | no (8) | no (10) | yes (0) | no (2) | no |
| E 52175 | 0.756 | 0.823 | 0.954 | 1.081 | 0.853 | 0.852 | 1.095 | 1.095 | 1.000 | yes | 5 of 8 | no (11) | no (9) | yes (0) | no (2) | no |
| E 52180 | 0.720 | 0.725 | 0.706 | 0.717 | 0.737 | 0.736 | 0.694 | 0.694 | 0.731 | yes | 8 of 8 | no (7) | no (1) | yes (0) | no (2) | no |
| E 52185 | 1.102 | 1.320 | 1.481 | 1.642 | 1.334 | 1.333 | 1.548 | 1.548 | 0.977 | no | 0 of 8 | no (17) | no (21) | yes (0) | no (2) | no |
| E 52190 | 0.621 | 0.545 | 0.430 | 0.385 | 0.558 | 0.558 | 0.410 | 0.410 | 0.897 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52195 | 0.747 | 0.788 | 0.836 | 0.882 | 0.801 | 0.800 | 0.862 | 0.862 | 0.861 | yes | 8 of 8 | no (7) | no (20) | yes (0) | no (2) | no |

Averaged over the eight stream-rule combinations 18 of 20 ensembles have a lower RMSE than A; one-sided 95 % lower bound for the share of training draws 0.72. 17 have a lower one in each of the eight separately. All values are at the end.

### The verdict with every ensemble left out

0 of 20 pass. Lower RMSE than A is asked of 16 of the 19 ensembles left.

| left out | verdict | readings that fail | conditions missed | conditions that turn |
|---|---|---|---|---|
| E 52100 | FAIL | 1, 2, 4 | 10 | P4 flat: RMSE at 5 min, E - A (+0.0479); P4 veto: RMSE at 5 min, E - A (+0.0479) |
| E 52105 | FAIL | 1, 2, 4 | 16 | R4 veto: RMSE at 5 min, E - A (+0.0557); R20 veto: coverage at 5 min, A - E (+0.0604); P20 flat: coverage at 5-25 min, E (0.8998); P20 veto: coverage at 5-25 min, E (0.8998) |
| E 52110 | FAIL | 1, 2, 4 | 11 | P4 flat: RMSE at 5 min, E - A (+0.0474); P4 veto: RMSE at 5 min, E - A (+0.0474); R20 veto: coverage at 5 min, A - E (+0.0558) |
| E 52115 | FAIL | 1, 2, 4 | 15 | R20 veto: coverage at 5 min, A - E (+0.0602); P20 flat: coverage at 5-25 min, E (0.8994); P20 veto: coverage at 5-25 min, E (0.8994) |
| E 52120 | FAIL | 1, 2, 4 | 14 | R4 veto: RMSE at 5 min, E - A (+0.0517); R20 veto: coverage at 5 min, A - E (+0.0507) |
| E 52125 | FAIL | 1, 2, 4 | 14 | R4 veto: RMSE at 5 min, E - A (+0.0675); R20 veto: coverage at 5 min, A - E (+0.0604) |
| E 52130 | FAIL | 1, 2, 4 | 15 | R20 veto: coverage at 5 min, A - E (+0.0602); P20 flat: coverage at 5-25 min, E (0.8991); P20 veto: coverage at 5-25 min, E (0.8991) |
| E 52135 | FAIL | 1, 2, 4 | 15 | R20 veto: coverage at 5 min, A - E (+0.0604); P20 flat: coverage at 5-25 min, E (0.8994); P20 veto: coverage at 5-25 min, E (0.8994) |
| E 52140 | FAIL | 1, 2, 4 | 16 | R4 veto: RMSE at 5 min, E - A (+0.0665); R20 veto: coverage at 5 min, A - E (+0.0604); P20 flat: coverage at 5-25 min, E (0.8993); P20 veto: coverage at 5-25 min, E (0.8993) |
| E 52145 | FAIL | 1, 2, 4 | 11 | P4 flat: RMSE at 5 min, E - A (+0.0476); P4 veto: RMSE at 5 min, E - A (+0.0476); R20 flat: coverage at 10 min, A - E (+0.0503) |
| E 52150 | FAIL | 1, 2, 4 | 16 | R20 flat: coverage at 10 min, A - E (+0.0505); R20 veto: coverage at 5 min, A - E (+0.0542); P20 flat: coverage at 5-25 min, E (0.8997); P20 veto: coverage at 5-25 min, E (0.8997) |
| E 52155 | FAIL | 1, 2, 4 | 16 | R4 veto: RMSE at 5 min, E - A (+0.0572); R20 veto: coverage at 5 min, A - E (+0.0604); P20 flat: coverage at 5-25 min, E (0.8996); P20 veto: coverage at 5-25 min, E (0.8996) |
| E 52160 | FAIL | 1, 2, 4 | 13 | R20 veto: coverage at 5 min, A - E (+0.0526) |
| E 52165 | FAIL | 1, 2, 4 | 9 | P4 flat: RMSE at 5 min, E - A (-0.0082); P4 veto: RMSE at 5 min, E - A (-0.0082); R4: early revisit gain of E, flat - veto MAE (+0.0778) |
| E 52170 | FAIL | 1, 2, 4 | 10 | P4 flat: RMSE at 5 min, E - A (+0.0422); P4 veto: RMSE at 5 min, E - A (+0.0422) |
| E 52175 | FAIL | 1, 2, 4 | 10 | P4 flat: RMSE at 5 min, E - A (+0.0417); P4 veto: RMSE at 5 min, E - A (+0.0417); R20 flat: coverage at 10 min, A - E (+0.0505); R4: early revisit gain of E, flat - veto MAE (+0.0736) |
| E 52180 | FAIL | 1, 2, 4 | 12 | - |
| E 52185 | FAIL | 1, 2, 4 | 9 | P4 flat: RMSE at 5 min, E - A (-0.0080); P4 veto: RMSE at 5 min, E - A (-0.0080); R4: early revisit gain of E, flat - veto MAE (+0.0775) |
| E 52190 | FAIL | 1, 2, 4 | 16 | R4 veto: RMSE at 5 min, E - A (+0.0569); R20 veto: coverage at 5 min, A - E (+0.0604); P20 flat: coverage at 5-25 min, E (0.8991); P20 veto: coverage at 5-25 min, E (0.8991) |
| E 52195 | FAIL | 1, 2, 4 | 10 | P4 flat: RMSE at 5 min, E - A (+0.0475); P4 veto: RMSE at 5 min, E - A (+0.0475) |

### RMSE

|  | A | B | E | F | B / A | E / A | F / A |
|---|---|---|---|---|---|---|---|
| R4 flat | 0.7740 | 0.6218 | 0.5516 | 0.6483 | 0.803 | 0.713 | 0.838 |
| R4 veto | 0.7171 | 0.5554 | 0.5214 | 0.6372 | 0.774 | 0.727 | 0.889 |
| R20 flat | 0.6465 | 0.4215 | 0.4627 | 0.5894 | 0.652 | 0.716 | 0.912 |
| R20 veto | 0.6264 | 0.3888 | 0.4520 | 0.5742 | 0.621 | 0.721 | 0.917 |
| P4 flat | 0.7146 | 0.5529 | 0.5286 | 0.6463 | 0.774 | 0.740 | 0.904 |
| P4 veto | 0.7152 | 0.5537 | 0.5287 | 0.6464 | 0.774 | 0.739 | 0.904 |
| P20 flat | 0.6419 | - | 0.4578 | 0.5976 | - | 0.713 | 0.931 |
| P20 veto | 0.6419 | - | 0.4578 | 0.5976 | - | 0.713 | 0.931 |
| mode 0 | 0.8716 | - | 0.7744 | 0.9225 | - | 0.889 | 1.058 |

B is not defined for P20, whose stream holds v5.7's calibration rows, nor for mode 0.

### Mean signed error by level

|  | emulator | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|---|
| R4 flat | A | -0.6054 | -0.0509 | -0.2485 | -0.2635 | -0.6725 | -1.1762 |
| R4 flat | B | -0.6053 | -0.0507 | -0.0823 | +0.1223 | -0.1059 | -0.8097 |
| R4 flat | E | -0.8090 | -0.0337 | +0.0055 | +0.0266 | -0.0316 | -0.7123 |
| R4 flat | F | -1.1230 | -0.0225 | +0.0341 | +0.1103 | +0.0153 | -0.7011 |
| R4 veto | A | -0.5416 | -0.0578 | -0.2496 | -0.2681 | -0.6819 | -1.1031 |
| R4 veto | B | -0.5415 | -0.0577 | -0.0823 | +0.1162 | -0.1173 | -0.7375 |
| R4 veto | E | -0.7916 | -0.0366 | +0.0058 | +0.0196 | -0.0409 | -0.6494 |
| R4 veto | F | -1.1654 | -0.0245 | +0.0344 | +0.1042 | +0.0068 | -0.6404 |
| R20 flat | A | -0.5236 | -0.1226 | -0.2560 | -0.2836 | -0.6965 | -1.0540 |
| R20 flat | B | -0.5236 | -0.1226 | -0.0870 | +0.0971 | -0.1365 | -0.5171 |
| R20 flat | E | -0.7710 | -0.0484 | +0.0065 | -0.0005 | -0.0576 | -0.4005 |
| R20 flat | F | -1.1598 | -0.0494 | +0.0354 | +0.0855 | -0.0093 | -0.3938 |
| R20 veto | A | -0.4715 | -0.1209 | -0.2576 | -0.2837 | -0.6978 | -1.0427 |
| R20 veto | B | -0.4715 | -0.1209 | -0.0883 | +0.0969 | -0.1384 | -0.4862 |
| R20 veto | E | -0.7551 | -0.0470 | +0.0064 | -0.0019 | -0.0599 | -0.3735 |
| R20 veto | F | -1.1367 | -0.0487 | +0.0355 | +0.0845 | -0.0116 | -0.3678 |
| P4 flat | A | -0.5585 | -0.0512 | -0.2468 | -0.2666 | -0.6816 | -1.1159 |
| P4 flat | B | -0.5586 | -0.0512 | -0.0797 | +0.1177 | -0.1178 | -0.7584 |
| P4 flat | E | -0.7957 | -0.0357 | +0.0064 | +0.0215 | -0.0417 | -0.6701 |
| P4 flat | F | -1.1799 | -0.0242 | +0.0354 | +0.1057 | +0.0059 | -0.6608 |
| P4 veto | A | -0.5585 | -0.0524 | -0.2468 | -0.2666 | -0.6816 | -1.1159 |
| P4 veto | B | -0.5586 | -0.0524 | -0.0797 | +0.1177 | -0.1178 | -0.7584 |
| P4 veto | E | -0.7957 | -0.0358 | +0.0064 | +0.0215 | -0.0417 | -0.6701 |
| P4 veto | F | -1.1799 | -0.0244 | +0.0354 | +0.1057 | +0.0059 | -0.6608 |
| P20 flat | A | -0.5763 | -0.1121 | -0.2562 | -0.2820 | -0.7003 | -1.0414 |
| P20 flat | E | -0.7627 | -0.0458 | +0.0057 | -0.0015 | -0.0594 | -0.3886 |
| P20 flat | F | -1.1950 | -0.0475 | +0.0344 | +0.0849 | -0.0108 | -0.3825 |
| P20 veto | A | -0.5763 | -0.1121 | -0.2562 | -0.2820 | -0.7003 | -1.0414 |
| P20 veto | E | -0.7627 | -0.0458 | +0.0057 | -0.0015 | -0.0594 | -0.3886 |
| P20 veto | F | -1.1950 | -0.0475 | +0.0344 | +0.0849 | -0.0108 | -0.3825 |

### RMSE by level

|  | emulator | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|---|
| R4 flat | A | 1.1172 | 0.5124 | 0.3011 | 0.2884 | 0.6852 | 1.1869 |
| R4 flat | B | 1.1181 | 0.5128 | 0.1865 | 0.1779 | 0.1915 | 0.8213 |
| R4 flat | E | 1.0579 | 0.3179 | 0.0884 | 0.0952 | 0.1173 | 0.7209 |
| R4 flat | F | 1.3313 | 0.3512 | 0.1186 | 0.1421 | 0.1395 | 0.7093 |
| R4 veto | A | 0.9670 | 0.4980 | 0.2900 | 0.2865 | 0.6902 | 1.1093 |
| R4 veto | B | 0.9678 | 0.4981 | 0.1670 | 0.1615 | 0.1763 | 0.7438 |
| R4 veto | E | 1.0031 | 0.3008 | 0.0811 | 0.0884 | 0.1104 | 0.6541 |
| R4 veto | F | 1.3209 | 0.3352 | 0.1110 | 0.1334 | 0.1292 | 0.6450 |
| R20 flat | A | 0.8001 | 0.2666 | 0.2720 | 0.2903 | 0.7006 | 1.0579 |
| R20 flat | B | 0.8001 | 0.2666 | 0.1250 | 0.1205 | 0.1661 | 0.5209 |
| R20 flat | E | 1.0113 | 0.1532 | 0.0638 | 0.0773 | 0.1062 | 0.4021 |
| R20 flat | F | 1.3309 | 0.1774 | 0.0914 | 0.1134 | 0.1183 | 0.3953 |
| R20 veto | A | 0.7194 | 0.2628 | 0.2715 | 0.2897 | 0.7008 | 1.0459 |
| R20 veto | B | 0.7194 | 0.2628 | 0.1229 | 0.1183 | 0.1620 | 0.4908 |
| R20 veto | E | 0.9880 | 0.1491 | 0.0619 | 0.0760 | 0.1052 | 0.3767 |
| R20 veto | F | 1.2909 | 0.1735 | 0.0890 | 0.1119 | 0.1161 | 0.3709 |
| P4 flat | A | 0.9606 | 0.4741 | 0.2903 | 0.2865 | 0.6909 | 1.1219 |
| P4 flat | B | 0.9608 | 0.4741 | 0.1699 | 0.1650 | 0.1816 | 0.7632 |
| P4 flat | E | 1.0150 | 0.2998 | 0.0827 | 0.0896 | 0.1114 | 0.6729 |
| P4 flat | F | 1.3400 | 0.3344 | 0.1135 | 0.1352 | 0.1299 | 0.6635 |
| P4 veto | A | 0.9606 | 0.4793 | 0.2903 | 0.2865 | 0.6909 | 1.1219 |
| P4 veto | B | 0.9608 | 0.4793 | 0.1699 | 0.1650 | 0.1816 | 0.7632 |
| P4 veto | E | 1.0150 | 0.3005 | 0.0827 | 0.0896 | 0.1114 | 0.6729 |
| P4 veto | F | 1.3400 | 0.3353 | 0.1135 | 0.1352 | 0.1299 | 0.6635 |
| P20 flat | A | 0.7957 | 0.2789 | 0.2691 | 0.2889 | 0.7031 | 1.0441 |
| P20 flat | E | 0.9983 | 0.1652 | 0.0631 | 0.0762 | 0.1065 | 0.3895 |
| P20 flat | F | 1.3500 | 0.1906 | 0.0896 | 0.1121 | 0.1177 | 0.3834 |
| P20 veto | A | 0.7957 | 0.2789 | 0.2691 | 0.2889 | 0.7031 | 1.0441 |
| P20 veto | E | 0.9983 | 0.1652 | 0.0631 | 0.0762 | 0.1065 | 0.3895 |
| P20 veto | F | 1.3500 | 0.1906 | 0.0896 | 0.1121 | 0.1177 | 0.3834 |

### Intervals and PIT at 5-25 min

|  | emulator | coverage | early (n <= 3) | late | width, min | interval score | interval score, all levels | mean PIT | PIT < 0.1 | PIT > 0.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| R4 flat | A | 0.9314 | 0.9272 | 0.9329 | 2.3168 | 3.3091 | 3.8725 | 0.6776 | 0.0432 | 0.1191 |
| R4 flat | B | 0.9314 | 0.9272 | 0.9329 | 2.3722 | 3.3646 | 3.4459 | 0.5464 | 0.0432 | 0.0970 |
| R4 flat | E | 0.9559 | 0.9606 | 0.9542 | 2.4816 | 2.8862 | 2.9524 | 0.5436 | 0.0293 | 0.0743 |
| R4 flat | F | 0.9516 | 0.9571 | 0.9496 | 2.5835 | 2.9798 | 3.0216 | 0.5287 | 0.0342 | 0.0892 |
| R4 veto | A | 0.9356 | 0.9372 | 0.9350 | 2.1680 | 3.0238 | 3.5828 | 0.6892 | 0.0405 | 0.1238 |
| R4 veto | B | 0.9356 | 0.9372 | 0.9350 | 2.2167 | 3.0726 | 3.1460 | 0.5508 | 0.0405 | 0.0903 |
| R4 veto | E | 0.9527 | 0.9565 | 0.9513 | 2.3076 | 2.8174 | 2.8469 | 0.5474 | 0.0289 | 0.0804 |
| R4 veto | F | 0.9442 | 0.9493 | 0.9422 | 2.4113 | 2.9270 | 2.9312 | 0.5330 | 0.0333 | 0.1041 |
| R20 flat | A | 0.8800 | 0.8822 | 0.8756 | 1.3244 | 2.0709 | 3.4063 | 0.7953 | 0.0259 | 0.3822 |
| R20 flat | B | 0.9244 | 0.9167 | 0.9400 | 1.3623 | 2.0305 | 2.0966 | 0.6028 | 0.0259 | 0.1326 |
| R20 flat | E | 0.9158 | 0.9203 | 0.9067 | 1.4645 | 2.5789 | 2.4434 | 0.5679 | 0.0380 | 0.1271 |
| R20 flat | F | 0.9103 | 0.9153 | 0.9003 | 1.6100 | 2.6849 | 2.5273 | 0.5433 | 0.0333 | 0.1429 |
| R20 veto | A | 0.8533 | 0.8422 | 0.8756 | 1.2479 | 2.0167 | 3.4823 | 0.8033 | 0.0230 | 0.4170 |
| R20 veto | B | 0.9237 | 0.9156 | 0.9400 | 1.2828 | 1.8718 | 1.9394 | 0.6062 | 0.0230 | 0.1400 |
| R20 veto | E | 0.9070 | 0.9071 | 0.9067 | 1.3678 | 2.7639 | 2.5776 | 0.5699 | 0.0397 | 0.1363 |
| R20 veto | F | 0.8991 | 0.8985 | 0.9003 | 1.5073 | 3.0059 | 2.7756 | 0.5437 | 0.0332 | 0.1511 |
| P4 flat | A | 0.9333 | 0.9467 | 0.9324 | 2.1837 | 3.0546 | 3.6181 | 0.6857 | 0.0403 | 0.1209 |
| P4 flat | B | 0.9333 | 0.9467 | 0.9324 | 2.2314 | 3.1023 | 3.1899 | 0.5501 | 0.0403 | 0.0945 |
| P4 flat | E | 0.9519 | 0.9628 | 0.9512 | 2.3289 | 2.8590 | 2.8995 | 0.5468 | 0.0290 | 0.0801 |
| P4 flat | F | 0.9429 | 0.9604 | 0.9417 | 2.4275 | 2.9747 | 2.9884 | 0.5343 | 0.0333 | 0.1046 |
| P4 veto | A | 0.9333 | 0.9467 | 0.9324 | 2.1838 | 3.0557 | 3.6191 | 0.6857 | 0.0403 | 0.1209 |
| P4 veto | B | 0.9333 | 0.9467 | 0.9324 | 2.2315 | 3.1034 | 3.1909 | 0.5501 | 0.0403 | 0.0945 |
| P4 veto | E | 0.9519 | 0.9628 | 0.9512 | 2.3289 | 2.8609 | 2.9011 | 0.5468 | 0.0290 | 0.0801 |
| P4 veto | F | 0.9429 | 0.9604 | 0.9417 | 2.4276 | 2.9756 | 2.9892 | 0.5343 | 0.0333 | 0.1046 |
| P20 flat | A | 0.8440 | 0.8711 | 0.8324 | 1.2791 | 2.1460 | 3.5277 | 0.8024 | 0.0307 | 0.3940 |
| P20 flat | E | 0.9017 | 0.9200 | 0.8938 | 1.3911 | 2.7499 | 2.5778 | 0.5677 | 0.0451 | 0.1368 |
| P20 flat | F | 0.8860 | 0.9106 | 0.8755 | 1.5209 | 3.2554 | 2.9952 | 0.5449 | 0.0390 | 0.1572 |
| P20 veto | A | 0.8440 | 0.8711 | 0.8324 | 1.2791 | 2.1460 | 3.5277 | 0.8024 | 0.0307 | 0.3940 |
| P20 veto | E | 0.9017 | 0.9200 | 0.8938 | 1.3911 | 2.7499 | 2.5778 | 0.5677 | 0.0451 | 0.1368 |
| P20 veto | F | 0.8860 | 0.9106 | 0.8755 | 1.5209 | 3.2554 | 2.9952 | 0.5449 | 0.0390 | 0.1572 |
| mode 0 | A | 0.6875 | 0.3333 | 0.7111 | 1.4877 | 5.9374 | 7.0366 | 0.6717 | 0.1458 | 0.4375 |
| mode 0 | E | 0.7885 | 0.9500 | 0.7778 | 1.3170 | 5.0636 | 6.3191 | 0.5270 | 0.1938 | 0.2177 |
| mode 0 | F | 0.7708 | 0.8667 | 0.7644 | 1.5299 | 5.7886 | 6.0412 | 0.5165 | 0.2115 | 0.2083 |

A calibrated law has mean PIT 0.5 and a share of 0.1 on each side.

### Coverage by level

|  | emulator | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|---|
| R4 flat | A | 0.8894 | 0.7674 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 flat | B | 0.8894 | 0.7674 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 flat | E | 0.9616 | 0.8181 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 flat | F | 0.9620 | 0.7962 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 veto | A | 0.9053 | 0.7727 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 veto | B | 0.9053 | 0.7727 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 veto | E | 0.9424 | 0.8212 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R4 veto | F | 0.9205 | 0.8003 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 flat | A | 0.8333 | 0.7889 | 1.0000 | 1.0000 | 0.7778 | 0.0000 |
| R20 flat | B | 0.8333 | 0.7889 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 flat | E | 0.8369 | 0.7420 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 flat | F | 0.8128 | 0.7389 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 veto | A | 0.8407 | 0.7778 | 0.9963 | 1.0000 | 0.6519 | 0.0000 |
| R20 veto | B | 0.8407 | 0.7778 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 veto | E | 0.7913 | 0.7435 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| R20 veto | F | 0.7546 | 0.7409 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 flat | A | 0.9015 | 0.7652 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 flat | B | 0.9015 | 0.7652 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 flat | E | 0.9382 | 0.8215 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 flat | F | 0.9123 | 0.8025 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 veto | A | 0.9015 | 0.7652 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 veto | B | 0.9015 | 0.7652 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 veto | E | 0.9382 | 0.8215 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P4 veto | F | 0.9123 | 0.8025 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P20 flat | A | 0.7967 | 0.7167 | 0.9967 | 1.0000 | 0.7100 | 0.0000 |
| P20 flat | E | 0.7985 | 0.7098 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P20 flat | F | 0.7262 | 0.7040 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P20 veto | A | 0.7967 | 0.7167 | 0.9967 | 1.0000 | 0.7100 | 0.0000 |
| P20 veto | E | 0.7985 | 0.7098 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |
| P20 veto | F | 0.7262 | 0.7040 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

At 30 min, the end of the box, the central interval cannot hold the truth.

### Early batches (n <= 3): first visits without the stream's first segment, and revisits; MAE

|  | emulator | first visits, flat | veto | veto / flat | excess (veto - flat) | revisits, flat | veto | gain (flat - veto) |
|---|---|---|---|---|---|---|---|---|
| R4 | A | 0.5897 | 0.5949 | 1.009 | +0.0052 | 0.6709 | 0.5609 | +0.1100 |
| R4 | B | 0.4428 | 0.4480 | 1.012 | +0.0052 | 0.5010 | 0.3576 | +0.1434 |
| R4 | E | 0.3784 | 0.3817 | 1.009 | +0.0033 | 0.3857 | 0.3147 | +0.0710 |
| R4 | F | 0.4243 | 0.4259 | 1.004 | +0.0017 | 0.4404 | 0.3909 | +0.0495 |
| R20 | A | 0.5594 | 0.5594 | 1.000 | +0.0000 | 0.5401 | 0.5065 | +0.0336 |
| R20 | B | 0.3382 | 0.3382 | 1.000 | +0.0000 | 0.3034 | 0.2567 | +0.0467 |
| R20 | E | 0.3206 | 0.3206 | 1.000 | +0.0000 | 0.2803 | 0.2666 | +0.0137 |
| R20 | F | 0.3928 | 0.3928 | 1.000 | +0.0000 | 0.3574 | 0.3358 | +0.0215 |
| P4 | A | 0.5754 | 0.5790 | 1.006 | +0.0036 | - | - | - |
| P4 | B | 0.3735 | 0.3771 | 1.010 | +0.0036 | - | - | - |
| P4 | E | 0.2767 | 0.2770 | 1.001 | +0.0003 | - | - | - |
| P4 | F | 0.3008 | 0.3013 | 1.002 | +0.0005 | - | - | - |
| P20 | A | 0.5065 | 0.5065 | 1.000 | +0.0000 | - | - | - |
| P20 | E | 0.1532 | 0.1532 | 1.000 | +0.0000 | - | - | - |
| P20 | F | 0.1709 | 0.1709 | 1.000 | +0.0000 | - | - | - |

### Mode 0, below 5 min apart

| mode 0 | batches | emulator | RMSE | RMSE / A's | smallest over the ensembles | largest | mean signed error | coverage | width, min | mean PIT |
|---|---|---|---|---|---|---|---|---|---|---|
| all batches | 60 | A | 0.8716 | 1.000 | - | - | -0.0016 | 0.6833 | 1.6301 | 0.5505 |
| all batches | 60 | E | 0.7744 | 0.889 | 0.5992 | 1.0201 | +0.0593 | 0.7733 | 1.5538 | 0.4752 |
| all batches | 60 | F | 0.9225 | 1.058 | 0.6920 | 1.3881 | -0.0958 | 0.7783 | 1.8695 | 0.4926 |
| below 5 min | 12 | A | 1.2639 | 1.000 | - | - | +1.1523 | 0.6667 | 2.1998 | 0.0657 |
| below 5 min | 12 | E | 1.1801 | 0.934 | 0.5368 | 2.0898 | +0.8001 | 0.7125 | 2.5009 | 0.2677 |
| below 5 min | 12 | F | 1.0813 | 0.856 | 0.6908 | 1.6390 | +0.3465 | 0.8083 | 3.2277 | 0.3969 |
| from 5 min on | 48 | A | 0.7418 | 1.000 | - | - | -0.2901 | 0.6875 | 1.4877 | 0.6717 |
| from 5 min on | 48 | E | 0.6011 | 0.810 | 0.4571 | 0.9409 | -0.1258 | 0.7885 | 1.3170 | 0.5270 |
| from 5 min on | 48 | F | 0.8463 | 1.141 | 0.4524 | 1.4332 | -0.2064 | 0.7708 | 1.5299 | 0.5165 |

The physical rows of the streams begin at 5 min; below it only mode 0 has any.

### Without 30 min

Coverage, width, interval score and PIT are those at 5-25 min and hold no batch at 30 min anyway. The readings would be missed: 1, 2, 4; 3 of 20 ensembles alone would meet them, and 0 of 20 verdicts with one ensemble left out would be a pass. E against F: not separated, ratio 0.762, 14 of 20 pairs lower. E against B: not separated, ratio 1.015, 11 of 20 pairs lower. RMSE:

|  | A | B | E | F | B / A | E / A | F / A |
|---|---|---|---|---|---|---|---|
| R4 flat | 0.6600 | 0.5720 | 0.5048 | 0.6306 | 0.867 | 0.765 | 0.955 |
| R4 veto | 0.6082 | 0.5080 | 0.4808 | 0.6270 | 0.835 | 0.791 | 1.031 |
| R20 flat | 0.5257 | 0.3960 | 0.4669 | 0.6154 | 0.753 | 0.888 | 1.171 |
| R20 veto | 0.5010 | 0.3625 | 0.4573 | 0.5995 | 0.723 | 0.913 | 1.197 |
| P4 flat | 0.6003 | 0.4993 | 0.4855 | 0.6346 | 0.832 | 0.809 | 1.057 |
| P4 veto | 0.6012 | 0.5005 | 0.4857 | 0.6348 | 0.832 | 0.808 | 1.056 |
| P20 flat | 0.5247 | - | 0.4626 | 0.6255 | - | 0.882 | 1.192 |
| P20 veto | 0.5247 | - | 0.4626 | 0.6255 | - | 0.882 | 1.192 |
| mode 0 | 0.8716 | - | 0.7744 | 0.9225 | - | 0.889 | 1.058 |

Early batches, MAE:

|  | emulator | first visits, flat | veto | veto / flat | excess (veto - flat) | revisits, flat | veto | gain (flat - veto) |
|---|---|---|---|---|---|---|---|---|
| R4 | A | 0.4788 | 0.4852 | 1.013 | +0.0065 | 0.5391 | 0.4640 | +0.0750 |
| R4 | B | 0.3658 | 0.3723 | 1.018 | +0.0065 | 0.4086 | 0.2984 | +0.1102 |
| R4 | E | 0.3082 | 0.3123 | 1.013 | +0.0040 | 0.2939 | 0.2647 | +0.0292 |
| R4 | F | 0.3646 | 0.3666 | 1.006 | +0.0020 | 0.3629 | 0.3577 | +0.0053 |
| R20 | A | 0.4327 | 0.4327 | 1.000 | +0.0000 | 0.4351 | 0.4015 | +0.0336 |
| R20 | B | 0.2895 | 0.2895 | 1.000 | +0.0000 | 0.2576 | 0.2201 | +0.0375 |
| R20 | E | 0.2976 | 0.2976 | 1.000 | +0.0000 | 0.2542 | 0.2540 | +0.0002 |
| R20 | F | 0.3898 | 0.3898 | 1.000 | +0.0000 | 0.3483 | 0.3380 | +0.0103 |
| P4 | A | 0.3839 | 0.3883 | 1.012 | +0.0044 | - | - | - |
| P4 | B | 0.2246 | 0.2290 | 1.020 | +0.0044 | - | - | - |
| P4 | E | 0.1347 | 0.1352 | 1.003 | +0.0004 | - | - | - |
| P4 | F | 0.1688 | 0.1695 | 1.004 | +0.0007 | - | - | - |
| P20 | A | 0.3668 | 0.3668 | 1.000 | +0.0000 | - | - | - |
| P20 | E | 0.0887 | 0.0887 | 1.000 | +0.0000 | - | - | - |
| P20 | F | 0.1127 | 0.1127 | 1.000 | +0.0000 | - | - | - |

Every ensemble alone:

| ensemble | RMSE / A's, R4 flat | RMSE / A's, R4 veto | RMSE / A's, R20 flat | RMSE / A's, R20 veto | RMSE / A's, P4 flat | RMSE / A's, P4 veto | RMSE / A's, P20 flat | RMSE / A's, P20 veto | RMSE / A's, mode 0 | lower than A averaged over the eight | lower separately in | reading 1 (missed) | reading 2 (missed) | reading 3 (missed) | reading 4 (missed) | all four |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E 52100 | 0.825 | 0.878 | 0.982 | 1.011 | 0.896 | 0.894 | 0.975 | 0.975 | 0.768 | yes | 7 of 8 | no (11) | no (7) | no (1) | no (2) | no |
| E 52105 | 0.584 | 0.536 | 0.511 | 0.486 | 0.548 | 0.547 | 0.474 | 0.474 | 0.842 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52110 | 0.899 | 0.892 | 0.967 | 0.865 | 0.885 | 0.885 | 0.859 | 0.859 | 0.964 | yes | 8 of 8 | no (9) | yes (0) | yes (0) | no (1) | no |
| E 52115 | 0.750 | 0.729 | 0.772 | 0.684 | 0.738 | 0.736 | 0.680 | 0.680 | 0.978 | yes | 8 of 8 | no (1) | yes (0) | no (1) | yes (0) | no |
| E 52120 | 0.608 | 0.575 | 0.681 | 0.710 | 0.587 | 0.587 | 0.689 | 0.689 | 1.170 | yes | 8 of 8 | no (1) | no (5) | yes (0) | no (1) | no |
| E 52125 | 0.487 | 0.419 | 0.400 | 0.421 | 0.424 | 0.425 | 0.411 | 0.411 | 1.050 | yes | 8 of 8 | yes (0) | no (4) | no (1) | no (1) | no |
| E 52130 | 0.693 | 0.661 | 0.705 | 0.642 | 0.692 | 0.692 | 0.598 | 0.598 | 0.687 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52135 | 0.648 | 0.603 | 0.585 | 0.499 | 0.627 | 0.626 | 0.520 | 0.520 | 0.856 | yes | 8 of 8 | yes (0) | yes (0) | no (1) | yes (0) | no |
| E 52140 | 0.466 | 0.405 | 0.336 | 0.302 | 0.410 | 0.410 | 0.304 | 0.304 | 0.866 | yes | 8 of 8 | yes (0) | yes (0) | no (1) | yes (0) | no |
| E 52145 | 0.788 | 0.867 | 1.042 | 1.096 | 0.885 | 0.883 | 1.046 | 1.046 | 0.902 | yes | 4 of 8 | no (11) | no (12) | yes (0) | no (2) | no |
| E 52150 | 0.729 | 0.740 | 0.822 | 0.850 | 0.754 | 0.753 | 0.826 | 0.826 | 0.809 | yes | 8 of 8 | no (4) | yes (0) | yes (0) | no (2) | no |
| E 52155 | 0.549 | 0.508 | 0.503 | 0.439 | 0.531 | 0.531 | 0.490 | 0.490 | 0.828 | yes | 8 of 8 | yes (0) | no (1) | yes (0) | yes (0) | no |
| E 52160 | 0.682 | 0.626 | 0.649 | 0.628 | 0.654 | 0.653 | 0.599 | 0.599 | 0.740 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | no (1) | no |
| E 52165 | 1.380 | 1.647 | 1.996 | 2.148 | 1.665 | 1.662 | 2.034 | 2.034 | 1.061 | no | 0 of 8 | no (18) | no (34) | yes (0) | no (2) | no |
| E 52170 | 0.814 | 0.937 | 1.182 | 1.314 | 0.962 | 0.960 | 1.237 | 1.237 | 0.782 | no | 4 of 8 | no (14) | no (10) | yes (0) | no (2) | no |
| E 52175 | 0.821 | 0.932 | 1.227 | 1.432 | 0.979 | 0.977 | 1.421 | 1.421 | 1.000 | no | 4 of 8 | no (14) | no (9) | yes (0) | no (2) | no |
| E 52180 | 0.788 | 0.807 | 0.892 | 0.927 | 0.823 | 0.822 | 0.873 | 0.873 | 0.731 | yes | 8 of 8 | no (7) | no (1) | yes (0) | no (2) | no |
| E 52185 | 1.320 | 1.629 | 1.957 | 2.216 | 1.658 | 1.655 | 2.039 | 2.039 | 0.977 | no | 0 of 8 | no (17) | no (21) | no (1) | no (2) | no |
| E 52190 | 0.649 | 0.536 | 0.489 | 0.432 | 0.552 | 0.552 | 0.459 | 0.459 | 0.897 | yes | 8 of 8 | yes (0) | yes (0) | yes (0) | yes (0) | yes |
| E 52195 | 0.816 | 0.887 | 1.065 | 1.153 | 0.907 | 0.906 | 1.100 | 1.100 | 0.861 | yes | 4 of 8 | no (11) | no (20) | yes (0) | no (2) | no |

### The training, simulator rows only

| ensemble | epochs | best epoch | RMSE of the validation rows, mean of its networks | smallest | largest |
|---|---|---|---|---|---|
| E 52100 | 182-200 | 152-199 | 0.1312 | 0.0884 | 0.2065 |
| E 52105 | 103-200 | 73-199 | 0.1114 | 0.0635 | 0.1549 |
| E 52110 | 113-200 | 83-199 | 0.1583 | 0.0977 | 0.2195 |
| E 52115 | 113-200 | 83-200 | 0.1413 | 0.0808 | 0.2651 |
| E 52120 | 143-200 | 113-194 | 0.1246 | 0.0919 | 0.1531 |
| E 52125 | 132-200 | 102-182 | 0.1328 | 0.0934 | 0.1993 |
| E 52130 | 144-200 | 114-199 | 0.1322 | 0.0798 | 0.2085 |
| E 52135 | 116-200 | 86-200 | 0.1488 | 0.0883 | 0.2076 |
| E 52140 | 149-200 | 119-196 | 0.1367 | 0.0900 | 0.1715 |
| E 52145 | 117-183 | 87-153 | 0.1405 | 0.0925 | 0.2155 |
| E 52150 | 111-186 | 81-156 | 0.1424 | 0.1043 | 0.2129 |
| E 52155 | 127-200 | 97-199 | 0.1124 | 0.0750 | 0.1890 |
| E 52160 | 139-200 | 109-194 | 0.1246 | 0.0830 | 0.1515 |
| E 52165 | 113-194 | 83-164 | 0.1036 | 0.0852 | 0.1261 |
| E 52170 | 127-177 | 97-147 | 0.1457 | 0.0909 | 0.2132 |
| E 52175 | 117-200 | 87-191 | 0.1475 | 0.0885 | 0.2220 |
| E 52180 | 91-200 | 61-198 | 0.1238 | 0.0950 | 0.1727 |
| E 52185 | 97-200 | 67-194 | 0.1407 | 0.0930 | 0.1985 |
| E 52190 | 97-200 | 67-176 | 0.1288 | 0.0794 | 0.1892 |
| E 52195 | 134-200 | 104-188 | 0.1364 | 0.0746 | 0.1888 |
| F 52100 | 200-200 | 171-193 | 0.1676 | 0.1184 | 0.2179 |
| F 52105 | 131-200 | 101-193 | 0.1700 | 0.1266 | 0.2166 |
| F 52110 | 118-200 | 88-200 | 0.2032 | 0.1627 | 0.2758 |
| F 52115 | 86-200 | 56-200 | 0.1926 | 0.1044 | 0.3182 |
| F 52120 | 84-200 | 54-191 | 0.1701 | 0.0981 | 0.2329 |
| F 52125 | 117-200 | 87-194 | 0.1721 | 0.1180 | 0.2203 |
| F 52130 | 134-200 | 104-199 | 0.1581 | 0.1150 | 0.2127 |
| F 52135 | 132-200 | 102-191 | 0.1943 | 0.1608 | 0.2230 |
| F 52140 | 118-200 | 88-199 | 0.1811 | 0.1206 | 0.2089 |
| F 52145 | 161-200 | 131-188 | 0.1593 | 0.1079 | 0.2269 |
| F 52150 | 121-200 | 91-197 | 0.1712 | 0.1383 | 0.2107 |
| F 52155 | 126-200 | 96-195 | 0.1336 | 0.0865 | 0.2168 |
| F 52160 | 119-200 | 89-194 | 0.1779 | 0.1175 | 0.2189 |
| F 52165 | 173-200 | 143-185 | 0.1520 | 0.1405 | 0.1786 |
| F 52170 | 87-183 | 57-153 | 0.1780 | 0.1192 | 0.2302 |
| F 52175 | 172-200 | 142-199 | 0.1599 | 0.0742 | 0.2200 |
| F 52180 | 102-200 | 72-178 | 0.1722 | 0.1002 | 0.2710 |
| F 52185 | 119-200 | 89-194 | 0.2065 | 0.1485 | 0.2826 |
| F 52190 | 58-200 | 28-200 | 0.1710 | 0.0904 | 0.2907 |
| F 52195 | 131-200 | 101-198 | 0.1731 | 0.0872 | 0.2544 |

Known before the filters ran; no network was left out or chosen for it.

### Every condition for every ensemble alone (! = missed)

| reading | setting | what | E 52100 | E 52105 | E 52110 | E 52115 | E 52120 | E 52125 | E 52130 | E 52135 | E 52140 | E 52145 | E 52150 | E 52155 | E 52160 | E 52165 | E 52170 | E 52175 | E 52180 | E 52185 | E 52190 | E 52195 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | R4 flat | RMSE, E / A | 0.7589 | 0.5992 | 0.7917 | 0.6952 | 0.6169 | 0.5146 | 0.6675 | 0.6318 | 0.5153 | 0.7320 | 0.6912 | 0.5734 | 0.6546 | 1.1355 ! | 0.7296 | 0.7560 | 0.7199 | 1.1019 ! | 0.6207 | 0.7474 |
| 1 | R4 flat | RMSE at 5 min, E - A | +0.0336 | -0.3561 | +0.1659 ! | -0.0815 | -0.2923 | -0.5437 | -0.1508 | -0.2178 | -0.5426 | -0.0092 | -0.1135 | -0.3945 | -0.1740 | +0.8816 ! | +0.0294 | +0.0289 | +0.0019 | +0.7972 ! | -0.2591 | +0.0108 |
| 1 | R4 flat | RMSE at 10 min, E - A | -0.2047 | -0.1510 | -0.2176 | -0.1879 | -0.2050 | -0.1631 | -0.2231 | -0.2291 | -0.2050 | -0.1819 | -0.1889 | -0.1827 | -0.1920 | -0.1607 | -0.2094 | -0.2144 | -0.2391 | -0.1958 | -0.1838 | -0.1559 |
| 1 | R4 veto | RMSE, E / A | 0.7856 | 0.5647 | 0.7834 | 0.6752 | 0.5915 | 0.4695 | 0.6407 | 0.5957 | 0.4763 | 0.7772 | 0.6911 | 0.5424 | 0.6140 | 1.3248 ! | 0.8068 | 0.8228 | 0.7254 | 1.3205 ! | 0.5454 | 0.7875 |
| 1 | R4 veto | RMSE at 5 min, E - A | +0.1629 ! | -0.3370 | +0.1985 ! | -0.0496 | -0.2613 | -0.5619 | -0.1246 | -0.2078 | -0.5431 | +0.1630 ! | -0.0326 | -0.3666 | -0.1795 | +1.2413 ! | +0.2622 ! | +0.2404 ! | +0.0886 ! | +1.2207 ! | -0.3604 | +0.1676 ! |
| 1 | R4 veto | RMSE at 10 min, E - A | -0.2119 | -0.1659 | -0.2092 | -0.1892 | -0.2040 | -0.1671 | -0.2248 | -0.2312 | -0.2092 | -0.1827 | -0.1936 | -0.1905 | -0.1997 | -0.1631 | -0.2084 | -0.2172 | -0.2373 | -0.1951 | -0.1871 | -0.1582 |
| 1 | R20 flat | RMSE, E / A | 0.7804 | 0.4673 | 0.7612 | 0.6253 | 0.5805 | 0.3611 | 0.5902 | 0.4993 | 0.3426 | 0.8234 | 0.6684 | 0.4536 | 0.5489 | 1.5006 ! | 0.9051 | 0.9539 ! | 0.7061 | 1.4811 ! | 0.4296 | 0.8355 |
| 1 | R20 flat | RMSE at 5 min, E - A | +0.3143 ! | -0.2358 | +0.3215 ! | +0.0738 ! | -0.0327 | -0.4093 | +0.0058 | -0.1442 | -0.4739 | +0.4125 ! | +0.1342 ! | -0.2442 | -0.0586 | +1.5359 ! | +0.5777 ! | +0.6118 ! | +0.2334 ! | +1.4907 ! | -0.2959 | +0.4068 ! |
| 1 | R20 flat | RMSE at 10 min, E - A | -0.1244 | -0.0994 | -0.1298 | -0.1153 | -0.1054 | -0.0702 | -0.1343 | -0.1332 | -0.1179 | -0.1200 | -0.1374 | -0.1067 | -0.1212 | -0.0768 | -0.1365 | -0.1372 | -0.1481 | -0.1214 | -0.1078 | -0.0244 |
| 1 | R20 veto | RMSE, E / A | 0.7854 | 0.4431 | 0.6777 | 0.5567 | 0.5868 | 0.3656 | 0.5383 | 0.4347 | 0.3158 | 0.8458 | 0.6747 | 0.4059 | 0.5249 | 1.5846 ! | 0.9831 ! | 1.0808 ! | 0.7172 | 1.6417 ! | 0.3852 | 0.8817 |
| 1 | R20 veto | RMSE at 5 min, E - A | +0.3722 ! | -0.2137 | +0.2314 ! | +0.0065 | +0.0432 | -0.3211 | -0.0268 | -0.1987 | -0.4609 | +0.4965 ! | +0.2005 ! | -0.2686 | -0.0372 | +1.6770 ! | +0.7424 ! | +0.8572 ! | +0.3045 ! | +1.7540 ! | -0.3160 | +0.5293 ! |
| 1 | R20 veto | RMSE at 10 min, E - A | -0.1260 | -0.1007 | -0.1306 | -0.1152 | -0.1039 | -0.0706 | -0.1356 | -0.1327 | -0.1170 | -0.1199 | -0.1374 | -0.1074 | -0.1222 | -0.0777 | -0.1367 | -0.1385 | -0.1478 | -0.1217 | -0.1087 | -0.0247 |
| 1 | P4 flat | RMSE, E / A | 0.7978 | 0.5762 | 0.7768 | 0.6813 | 0.6027 | 0.4780 | 0.6624 | 0.6135 | 0.4854 | 0.7893 | 0.7019 | 0.5604 | 0.6341 | 1.3295 ! | 0.8225 | 0.8531 | 0.7369 | 1.3338 ! | 0.5583 | 0.8008 |
| 1 | P4 flat | RMSE at 5 min, E - A | +0.1781 ! | -0.3201 | +0.1859 ! | -0.0436 | -0.2487 | -0.5565 | -0.0891 | -0.1787 | -0.5313 | +0.1821 ! | -0.0190 | -0.3380 | -0.1473 | +1.2431 ! | +0.2864 ! | +0.2956 ! | +0.1034 ! | +1.2385 ! | -0.3388 | +0.1855 ! |
| 1 | P4 flat | RMSE at 10 min, E - A | -0.1866 | -0.1472 | -0.2004 | -0.1649 | -0.1804 | -0.1425 | -0.1972 | -0.2042 | -0.1925 | -0.1682 | -0.1691 | -0.1611 | -0.1698 | -0.1428 | -0.1848 | -0.1872 | -0.2153 | -0.1780 | -0.1629 | -0.1309 |
| 1 | P4 veto | RMSE, E / A | 0.7971 | 0.5756 | 0.7765 | 0.6807 | 0.6027 | 0.4781 | 0.6623 | 0.6130 | 0.4855 | 0.7886 | 0.7013 | 0.5604 | 0.6335 | 1.3283 ! | 0.8218 | 0.8523 | 0.7363 | 1.3326 ! | 0.5583 | 0.8001 |
| 1 | P4 veto | RMSE at 5 min, E - A | +0.1781 ! | -0.3201 | +0.1859 ! | -0.0436 | -0.2487 | -0.5565 | -0.0891 | -0.1787 | -0.5313 | +0.1821 ! | -0.0190 | -0.3380 | -0.1473 | +1.2431 ! | +0.2864 ! | +0.2956 ! | +0.1034 ! | +1.2385 ! | -0.3388 | +0.1855 ! |
| 1 | P4 veto | RMSE at 10 min, E - A | -0.1918 | -0.1523 | -0.2031 | -0.1700 | -0.1835 | -0.1460 | -0.1999 | -0.2093 | -0.1961 | -0.1733 | -0.1743 | -0.1645 | -0.1749 | -0.1479 | -0.1899 | -0.1923 | -0.2204 | -0.1831 | -0.1664 | -0.1360 |
| 1 | P20 flat | RMSE, E / A | 0.7763 | 0.4431 | 0.6882 | 0.5628 | 0.5830 | 0.3670 | 0.5195 | 0.4569 | 0.3217 | 0.8270 | 0.6708 | 0.4415 | 0.5154 | 1.5352 ! | 0.9481 | 1.0955 ! | 0.6939 | 1.5477 ! | 0.4103 | 0.8618 |
| 1 | P20 flat | RMSE at 5 min, E - A | +0.3051 ! | -0.2808 | +0.1920 ! | -0.0379 | -0.0224 | -0.3941 | -0.1243 | -0.2244 | -0.5189 | +0.4173 ! | +0.1394 ! | -0.2603 | -0.1187 | +1.5799 ! | +0.6435 ! | +0.8438 ! | +0.2118 ! | +1.5861 ! | -0.3351 | +0.4496 ! |
| 1 | P20 flat | RMSE at 10 min, E - A | -0.1211 | -0.1016 | -0.1246 | -0.1139 | -0.1062 | -0.0718 | -0.1320 | -0.1367 | -0.1200 | -0.1203 | -0.1366 | -0.1026 | -0.1180 | -0.0850 | -0.1365 | -0.1394 | -0.1504 | -0.1176 | -0.1109 | -0.0304 |
| 1 | P20 veto | RMSE, E / A | 0.7763 | 0.4431 | 0.6882 | 0.5628 | 0.5830 | 0.3670 | 0.5195 | 0.4569 | 0.3217 | 0.8270 | 0.6708 | 0.4415 | 0.5154 | 1.5352 ! | 0.9481 | 1.0955 ! | 0.6939 | 1.5477 ! | 0.4103 | 0.8618 |
| 1 | P20 veto | RMSE at 5 min, E - A | +0.3051 ! | -0.2808 | +0.1920 ! | -0.0379 | -0.0224 | -0.3941 | -0.1243 | -0.2244 | -0.5189 | +0.4173 ! | +0.1394 ! | -0.2603 | -0.1187 | +1.5799 ! | +0.6435 ! | +0.8438 ! | +0.2118 ! | +1.5861 ! | -0.3351 | +0.4496 ! |
| 1 | P20 veto | RMSE at 10 min, E - A | -0.1211 | -0.1016 | -0.1246 | -0.1139 | -0.1062 | -0.0718 | -0.1320 | -0.1367 | -0.1200 | -0.1203 | -0.1366 | -0.1026 | -0.1180 | -0.0850 | -0.1365 | -0.1394 | -0.1504 | -0.1176 | -0.1109 | -0.0304 |
| 1 | mode 0 | RMSE, E / A | 0.7676 | 0.8422 | 0.9636 | 0.9785 | 1.1703 ! | 1.0498 | 0.6875 | 0.8558 | 0.8657 | 0.9024 | 0.8088 | 0.8281 | 0.7398 | 1.0613 ! | 0.7823 | 1.0004 | 0.7313 | 0.9772 | 0.8970 | 0.8606 |
| 1 | all eight | ensembles (of 20) with a lower RMSE than A, averaged over the eight | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 ! | 1 | 1 | 1 | 0 ! | 1 | 1 |
| 2 | R4 flat | coverage at 5-25 min, E | 0.9548 | 0.9583 | 0.9617 | 0.9639 | 0.9570 | 0.9561 | 0.9671 | 0.9674 | 0.9745 | 0.9468 | 0.9608 | 0.9648 | 0.9617 | 0.8880 ! | 0.9639 | 0.9664 | 0.9655 | 0.9371 | 0.9644 | 0.9386 |
| 2 | R4 flat | coverage at 5-25 min, A - E | -0.0235 | -0.0270 | -0.0303 | -0.0326 | -0.0256 | -0.0247 | -0.0358 | -0.0361 | -0.0432 | -0.0155 | -0.0294 | -0.0335 | -0.0303 | +0.0433 ! | -0.0326 | -0.0350 | -0.0341 | -0.0058 | -0.0330 | -0.0073 |
| 2 | R4 flat | coverage at 5 min, A - E | -0.1015 | -0.1098 | -0.0947 | -0.1045 | -0.1053 | -0.1106 | -0.1091 | -0.1023 | -0.1106 | -0.0348 | -0.0962 | -0.1106 | -0.0871 | +0.2674 ! | -0.1068 | -0.0894 | -0.0909 | +0.0235 | -0.1076 | -0.0629 |
| 2 | R4 flat | coverage at 10 min, A - E | -0.0159 | -0.0250 | -0.0568 | -0.0583 | -0.0227 | -0.0129 | -0.0697 | -0.0780 | -0.1053 | -0.0424 | -0.0508 | -0.0568 | -0.0644 | -0.0508 | -0.0561 | -0.0856 | -0.0795 | -0.0523 | -0.0576 | +0.0265 |
| 2 | R4 flat | coverage at 15 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 flat | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 flat | coverage at 25 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 flat | interval score at 5-25 min, E - A | -0.5521 | -0.5998 | -0.4733 | -0.5283 | -0.5651 | -0.5981 | -0.6104 | -0.6255 | -0.6789 | -0.5148 | -0.5646 | -0.6070 | -0.6176 | +1.2847 ! | -0.5745 | -0.4869 | -0.6384 | +0.4833 ! | -0.5550 | -0.4361 |
| 2 | R4 veto | coverage at 5-25 min, E | 0.9548 | 0.9589 | 0.9618 | 0.9653 | 0.9579 | 0.9565 | 0.9680 | 0.9697 | 0.9750 | 0.9447 | 0.9618 | 0.9652 | 0.9639 | 0.8274 ! | 0.9641 | 0.9667 | 0.9668 | 0.9224 | 0.9659 | 0.9373 |
| 2 | R4 veto | coverage at 5-25 min, A - E | -0.0192 | -0.0233 | -0.0262 | -0.0297 | -0.0223 | -0.0209 | -0.0324 | -0.0341 | -0.0394 | -0.0091 | -0.0262 | -0.0295 | -0.0283 | +0.1082 ! | -0.0285 | -0.0311 | -0.0312 | +0.0132 | -0.0303 | -0.0017 |
| 2 | R4 veto | coverage at 5 min, A - E | -0.0841 | -0.0947 | -0.0758 | -0.0939 | -0.0924 | -0.0947 | -0.0939 | -0.0947 | -0.0947 | -0.0061 | -0.0803 | -0.0947 | -0.0788 | +0.5894 ! | -0.0871 | -0.0705 | -0.0765 | +0.1152 ! | -0.0947 | -0.0386 |
| 2 | R4 veto | coverage at 10 min, A - E | -0.0121 | -0.0220 | -0.0553 | -0.0545 | -0.0189 | -0.0098 | -0.0682 | -0.0758 | -0.1023 | -0.0394 | -0.0508 | -0.0530 | -0.0629 | -0.0485 | -0.0553 | -0.0848 | -0.0795 | -0.0492 | -0.0568 | +0.0303 |
| 2 | R4 veto | coverage at 15 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 veto | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 veto | coverage at 25 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R4 veto | interval score at 5-25 min, E - A | -0.4643 | -0.4989 | -0.3074 | -0.4105 | -0.4494 | -0.5050 | -0.4894 | -0.5259 | -0.6007 | -0.3872 | -0.4565 | -0.5039 | -0.5452 | +3.0532 ! | -0.4597 | -0.3250 | -0.5530 | +1.0658 ! | -0.4568 | -0.3093 |
| 2 | R20 flat | coverage at 5-25 min, E | 0.9067 | 0.9526 | 0.9341 | 0.9541 | 0.9074 | 0.9311 | 0.9548 | 0.9533 | 0.9600 | 0.8681 ! | 0.9400 | 0.9437 | 0.9274 | 0.7681 ! | 0.9207 | 0.9341 | 0.9141 | 0.8770 ! | 0.9548 | 0.8133 ! |
| 2 | R20 flat | coverage at 5-25 min, A - E | -0.0267 | -0.0726 | -0.0541 | -0.0741 | -0.0274 | -0.0511 | -0.0748 | -0.0733 | -0.0800 | +0.0119 | -0.0600 | -0.0637 | -0.0474 | +0.1119 ! | -0.0407 | -0.0541 | -0.0341 | +0.0030 | -0.0748 | +0.0667 ! |
| 2 | R20 flat | coverage at 5 min, A - E | +0.0370 | -0.1667 | -0.0704 | -0.1593 | -0.0407 | -0.1667 | -0.1519 | -0.1630 | -0.1667 | +0.3000 ! | -0.0556 | -0.1593 | -0.0370 | +0.6815 ! | +0.0222 | -0.0259 | +0.0481 | +0.1889 ! | -0.1667 | +0.1815 ! |
| 2 | R20 flat | coverage at 10 min, A - E | +0.0519 ! | +0.0259 | +0.0222 | +0.0111 | +0.1259 ! | +0.1333 ! | -0.0000 | +0.0185 | -0.0111 | -0.0185 | -0.0222 | +0.0630 ! | +0.0222 | +0.1000 ! | -0.0037 | -0.0222 | +0.0037 | +0.0481 | +0.0148 | +0.3741 ! |
| 2 | R20 flat | coverage at 15 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R20 flat | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R20 flat | coverage at 25 min, A - E | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 | -0.2222 |
| 2 | R20 flat | interval score at 5-25 min, E - A | -0.2243 | -0.4889 | -0.0494 | -0.3291 | -0.2356 | -0.4401 | -0.4077 | -0.4587 | -0.5670 | +0.7823 ! | -0.2701 | -0.4107 | -0.4622 | +9.0162 ! | +0.0639 ! | +0.6507 ! | -0.2394 | +3.7863 ! | -0.4578 | +0.9008 ! |
| 2 | R20 veto | coverage at 5-25 min, E | 0.8852 ! | 0.9533 | 0.9370 | 0.9548 | 0.8948 ! | 0.9281 | 0.9585 | 0.9548 | 0.9593 | 0.8467 ! | 0.9393 | 0.9467 | 0.9267 | 0.7481 ! | 0.8926 ! | 0.9170 | 0.9007 | 0.8526 ! | 0.9548 | 0.7881 ! |
| 2 | R20 veto | coverage at 5-25 min, A - E | -0.0319 | -0.1000 | -0.0837 | -0.1015 | -0.0415 | -0.0748 | -0.1052 | -0.1015 | -0.1059 | +0.0067 | -0.0859 | -0.0933 | -0.0733 | +0.1052 ! | -0.0393 | -0.0637 | -0.0474 | +0.0007 | -0.1015 | +0.0652 ! |
| 2 | R20 veto | coverage at 5 min, A - E | +0.1667 ! | -0.1593 | -0.0704 | -0.1556 | +0.0259 | -0.1593 | -0.1556 | -0.1593 | -0.1593 | +0.4037 ! | -0.0407 | -0.1593 | -0.0111 | +0.7852 ! | +0.1778 ! | +0.0741 ! | +0.1370 ! | +0.3222 ! | -0.1593 | +0.2852 ! |
| 2 | R20 veto | coverage at 10 min, A - E | +0.0259 | +0.0111 | +0.0037 | -0.0000 | +0.1185 ! | +0.1370 ! | -0.0185 | +0.0037 | -0.0185 | -0.0185 | -0.0370 | +0.0444 | -0.0037 | +0.0926 ! | -0.0222 | -0.0407 | -0.0222 | +0.0333 | +0.0037 | +0.3926 ! |
| 2 | R20 veto | coverage at 15 min, A - E | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 | -0.0037 |
| 2 | R20 veto | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | R20 veto | coverage at 25 min, A - E | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 | -0.3481 |
| 2 | R20 veto | interval score at 5-25 min, E - A | -0.1622 | -0.5219 | -0.1377 | -0.3590 | -0.2614 | -0.4899 | -0.4520 | -0.4959 | -0.6036 | +1.0685 ! | -0.3149 | -0.4660 | -0.5092 | +10.8247 ! | +0.2595 ! | +1.3593 ! | -0.1596 | +5.7222 ! | -0.5320 | +1.1757 ! |
| 2 | P4 flat | coverage at 5-25 min, E | 0.9538 | 0.9594 | 0.9627 | 0.9653 | 0.9566 | 0.9581 | 0.9674 | 0.9714 | 0.9756 | 0.9481 | 0.9624 | 0.9639 | 0.9628 | 0.8255 ! | 0.9653 | 0.9647 | 0.9646 | 0.9090 | 0.9667 | 0.9354 |
| 2 | P4 flat | coverage at 5-25 min, A - E | -0.0204 | -0.0261 | -0.0293 | -0.0320 | -0.0233 | -0.0247 | -0.0341 | -0.0381 | -0.0422 | -0.0148 | -0.0290 | -0.0305 | -0.0295 | +0.1079 ! | -0.0320 | -0.0314 | -0.0313 | +0.0243 ! | -0.0333 | -0.0021 |
| 2 | P4 flat | coverage at 5 min, A - E | -0.0911 | -0.0985 | -0.0830 | -0.0970 | -0.0948 | -0.0985 | -0.0970 | -0.0970 | -0.0985 | -0.0089 | -0.0881 | -0.0985 | -0.0800 | +0.5970 ! | -0.0896 | -0.0719 | -0.0741 | +0.1704 ! | -0.0985 | -0.0363 |
| 2 | P4 flat | coverage at 10 min, A - E | -0.0111 | -0.0319 | -0.0637 | -0.0630 | -0.0215 | -0.0252 | -0.0733 | -0.0933 | -0.1126 | -0.0652 | -0.0570 | -0.0541 | -0.0674 | -0.0578 | -0.0704 | -0.0852 | -0.0822 | -0.0489 | -0.0681 | +0.0259 |
| 2 | P4 flat | coverage at 15 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 flat | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 flat | coverage at 25 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 flat | interval score at 5-25 min, E - A | -0.4546 | -0.4916 | -0.3672 | -0.4195 | -0.4673 | -0.5164 | -0.4885 | -0.5238 | -0.6027 | -0.3966 | -0.4718 | -0.4874 | -0.5300 | +2.9930 ! | -0.4652 | -0.3486 | -0.5461 | +1.4371 ! | -0.4660 | -0.2982 |
| 2 | P4 veto | coverage at 5-25 min, E | 0.9538 | 0.9594 | 0.9627 | 0.9653 | 0.9566 | 0.9581 | 0.9674 | 0.9714 | 0.9756 | 0.9481 | 0.9624 | 0.9639 | 0.9628 | 0.8255 ! | 0.9653 | 0.9647 | 0.9646 | 0.9090 | 0.9667 | 0.9354 |
| 2 | P4 veto | coverage at 5-25 min, A - E | -0.0204 | -0.0261 | -0.0293 | -0.0320 | -0.0233 | -0.0247 | -0.0341 | -0.0381 | -0.0422 | -0.0148 | -0.0290 | -0.0305 | -0.0295 | +0.1079 ! | -0.0320 | -0.0314 | -0.0313 | +0.0243 ! | -0.0333 | -0.0021 |
| 2 | P4 veto | coverage at 5 min, A - E | -0.0911 | -0.0985 | -0.0830 | -0.0970 | -0.0948 | -0.0985 | -0.0970 | -0.0970 | -0.0985 | -0.0089 | -0.0881 | -0.0985 | -0.0800 | +0.5970 ! | -0.0896 | -0.0719 | -0.0741 | +0.1704 ! | -0.0985 | -0.0363 |
| 2 | P4 veto | coverage at 10 min, A - E | -0.0111 | -0.0319 | -0.0637 | -0.0630 | -0.0215 | -0.0252 | -0.0733 | -0.0933 | -0.1126 | -0.0652 | -0.0570 | -0.0541 | -0.0674 | -0.0578 | -0.0704 | -0.0852 | -0.0822 | -0.0489 | -0.0681 | +0.0259 |
| 2 | P4 veto | coverage at 15 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 veto | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 veto | coverage at 25 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P4 veto | interval score at 5-25 min, E - A | -0.4557 | -0.4927 | -0.3675 | -0.4206 | -0.4579 | -0.5108 | -0.4887 | -0.5249 | -0.5981 | -0.3977 | -0.4729 | -0.4839 | -0.5311 | +2.9919 ! | -0.4663 | -0.3497 | -0.5472 | +1.4360 ! | -0.4588 | -0.2993 |
| 2 | P20 flat | coverage at 5-25 min, E | 0.8827 ! | 0.9380 | 0.9267 | 0.9447 | 0.9000 | 0.9193 | 0.9507 | 0.9453 | 0.9473 | 0.8420 ! | 0.9393 | 0.9413 | 0.9233 | 0.7527 ! | 0.8993 ! | 0.8787 ! | 0.9067 | 0.8480 ! | 0.9500 | 0.7973 ! |
| 2 | P20 flat | coverage at 5-25 min, A - E | -0.0387 | -0.0940 | -0.0827 | -0.1007 | -0.0560 | -0.0753 | -0.1067 | -0.1013 | -0.1033 | +0.0020 | -0.0953 | -0.0973 | -0.0793 | +0.0913 ! | -0.0553 | -0.0347 | -0.0627 | -0.0040 | -0.1060 | +0.0467 ! |
| 2 | P20 flat | coverage at 5 min, A - E | +0.0833 ! | -0.1967 | -0.1233 | -0.1933 | -0.0600 | -0.2033 | -0.2033 | -0.1967 | -0.2033 | +0.3467 ! | -0.1067 | -0.2033 | -0.1000 | +0.7233 ! | +0.0867 ! | +0.1900 ! | +0.0133 | +0.2833 ! | -0.2000 | +0.2267 ! |
| 2 | P20 flat | coverage at 10 min, A - E | +0.0167 | +0.0200 | +0.0033 | -0.0167 | +0.0733 ! | +0.1200 ! | -0.0367 | -0.0167 | -0.0200 | -0.0433 | -0.0767 | +0.0100 | -0.0033 | +0.0267 | -0.0700 | -0.0700 | -0.0333 | -0.0100 | -0.0367 | +0.3000 ! |
| 2 | P20 flat | coverage at 15 min, A - E | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 |
| 2 | P20 flat | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P20 flat | coverage at 25 min, A - E | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 |
| 2 | P20 flat | interval score at 5-25 min, E - A | -0.2752 | -0.5917 | -0.2391 | -0.4491 | -0.3379 | -0.5478 | -0.5527 | -0.5681 | -0.6830 | +0.8817 ! | -0.4131 | -0.5185 | -0.5488 | +10.1387 ! | +0.1170 ! | +2.1689 ! | -0.3346 | +4.4733 ! | -0.6111 | +0.9678 ! |
| 2 | P20 veto | coverage at 5-25 min, E | 0.8827 ! | 0.9380 | 0.9267 | 0.9447 | 0.9000 | 0.9193 | 0.9507 | 0.9453 | 0.9473 | 0.8420 ! | 0.9393 | 0.9413 | 0.9233 | 0.7527 ! | 0.8993 ! | 0.8787 ! | 0.9067 | 0.8480 ! | 0.9500 | 0.7973 ! |
| 2 | P20 veto | coverage at 5-25 min, A - E | -0.0387 | -0.0940 | -0.0827 | -0.1007 | -0.0560 | -0.0753 | -0.1067 | -0.1013 | -0.1033 | +0.0020 | -0.0953 | -0.0973 | -0.0793 | +0.0913 ! | -0.0553 | -0.0347 | -0.0627 | -0.0040 | -0.1060 | +0.0467 ! |
| 2 | P20 veto | coverage at 5 min, A - E | +0.0833 ! | -0.1967 | -0.1233 | -0.1933 | -0.0600 | -0.2033 | -0.2033 | -0.1967 | -0.2033 | +0.3467 ! | -0.1067 | -0.2033 | -0.1000 | +0.7233 ! | +0.0867 ! | +0.1900 ! | +0.0133 | +0.2833 ! | -0.2000 | +0.2267 ! |
| 2 | P20 veto | coverage at 10 min, A - E | +0.0167 | +0.0200 | +0.0033 | -0.0167 | +0.0733 ! | +0.1200 ! | -0.0367 | -0.0167 | -0.0200 | -0.0433 | -0.0767 | +0.0100 | -0.0033 | +0.0267 | -0.0700 | -0.0700 | -0.0333 | -0.0100 | -0.0367 | +0.3000 ! |
| 2 | P20 veto | coverage at 15 min, A - E | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 | -0.0033 |
| 2 | P20 veto | coverage at 20 min, A - E | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| 2 | P20 veto | coverage at 25 min, A - E | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 | -0.2900 |
| 2 | P20 veto | interval score at 5-25 min, E - A | -0.2752 | -0.5917 | -0.2391 | -0.4491 | -0.3379 | -0.5478 | -0.5527 | -0.5681 | -0.6830 | +0.8817 ! | -0.4131 | -0.5185 | -0.5488 | +10.1387 ! | +0.1170 ! | +2.1689 ! | -0.3346 | +4.4733 ! | -0.6111 | +0.9678 ! |
| 3 | R4 | early first-visit MAE of E, veto / flat | 1.0143 | 1.0000 | 1.0137 | 1.0178 | 1.0118 | 1.0192 | 1.0000 | 1.0157 | 1.0142 | 1.0094 | 1.0102 | 1.0118 | 1.0000 | 1.0099 | 1.0000 | 1.0076 | 1.0000 | 1.0166 | 1.0000 | 1.0000 |
| 3 | R20 | early first-visit MAE of E, veto / flat | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 3 | P4 | early first-visit MAE of E, veto / flat | 1.0000 | 1.0000 | 1.0049 | 1.0000 | 1.0040 | 1.0027 | 1.0045 | 1.0000 | 1.0028 | 1.0000 | 1.0000 | 1.0035 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0029 | 1.0000 |
| 3 | P20 | early first-visit MAE of E, veto / flat | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 4 | R4 | early revisit gain of E, flat - veto MAE | +0.0402 ! | +0.1165 | +0.0813 | +0.0941 | +0.0883 | +0.1333 | +0.0939 | +0.1070 | +0.1333 | +0.0407 ! | +0.0727 ! | +0.1138 | +0.1181 | -0.0597 ! | +0.0307 ! | +0.0215 ! | +0.0686 ! | -0.0531 ! | +0.1430 | +0.0349 ! |
| 4 | R20 | early revisit gain of E, flat - veto MAE | +0.0191 ! | +0.0379 | +0.0895 | +0.0690 | +0.0068 ! | +0.0057 ! | +0.0556 | +0.0632 | +0.0402 | +0.0037 ! | +0.0061 ! | +0.0532 | +0.0319 | -0.0174 ! | -0.0392 ! | -0.0925 ! | +0.0106 ! | -0.1022 ! | +0.0548 | -0.0224 ! |

## What it rests on

- ensembles: E 52100, E 52105, E 52110, E 52115, E 52120, E 52125, E 52130, E 52135, E 52140, E 52145, E 52150, E 52155, E 52160, E 52165, E 52170, E 52175, E 52180, E 52185, E 52190, E 52195, each the five training seeds from its number on
- stream seeds: 3700, 3701, 3702
- split ids: 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 846, 847, 848, 849, 850, 851, 852, 853, 854, 855, 856, 857, 858, 859
- commit: 8fb8c55534f3cfdd3b515995d1b9ddc01bd84d87
- manifest: 02fb7417a3a4
- freeze record: sha256 10f3ecf860f3, 200 networks; it also holds the companion's specification and code
- responses: the plant's
- versions: python 3.11.18, numpy 2.4.6, scipy 1.17.1, sklearn 1.9.1, torch 2.15.0, pandas 3.1.2, joblib 1.6.0
- specifications: docs/notes/v521_spec.md, sha256 4e3e1834fa20; docs/notes/v521_companion_spec.md, sha256 343d7f00d23f
- data: physical_data.csv e2a6e362a9d7, factory_aggregated.npz fdd24789b001, nn_std.bundle.joblib d66ba37b83c0, figs/recall/s06/tuned_v56_wflat0.25.json 587ae83e9dc0
