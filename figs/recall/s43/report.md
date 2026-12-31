**5 of 6 claims hold: SW better than BRPC at 10/14 returns; SW better than reset learned at 10/14 returns; SW better than BRPC at 4/14 returns; SW better than reset learned at 4/14 returns; SW better than BRPC at 0 returns.  The order ends at "SW better than reset learned at 0 returns" (A0: ordinary and large runs disagree; B0: ordinary and large runs disagree).**

**HARM: SW IS WORSE at 1 of 33 places on ALL: Ad9 / mix learned 1.03.  BETTER at 24, UNDECIDED at 6, WITHHELD: A0 / reset learned 0.96; B0 / reset learned 0.98.**  HARM: SW IS WORSE at 9 of 91 places on RET, LATE and FIRST: A10 FIRST / BRPC 1.06; A4 FIRST / reset learned 1.02; Ad3 FIRST / BRPC 1.05; Ad9 LATE / reset learned 1.06; Ad9 LATE / mix learned 1.11; Bd3 LATE / mix learned 1.06; Bd9 LATE / reset learned 1.07; Bd9 LATE / mix learned 1.08; Bn3 RET / mix learned 1.14.  BETTER at 45, UNDECIDED at 35, WITHHELD: A10 FIRST / reset learned 1.04; B4 FIRST / BRPC 0.95.

**SW BREAKS in 1 of 6 attacking cells: Ad9 (BRPC: UNDECIDED, BETTER without the attack; reset learned: UNDECIDED, BETTER without the attack).**  Nominal, no claim.

# v5.43: the switching filter SW directly against BRPC, and where its assumptions break

Specification: docs/notes/v543_spec.md.  Commit ba1644dc3017, key 6d9a7c4e301c.  13.0 processor hours of test jobs.  Synthetic streams, theta alone.  SW has one setting, `hdp shared`, for all cells; BRPC's configuration is chosen per cell.

## SW over each rival on ALL

Below 1 is better for SW.  Cells of the claims: ordinary; large runs, both have to agree.  The others, which attack SW or have 20 rows: ordinary runs alone, no claim, single unadjusted intervals.

| cell | what | streams | SW / `BRPC` | SW / `reset learned` | SW / `mix learned` |
| --- | --- | --- | --- | --- | --- |
| A10 | family A, 10/14 returns | 24 | 0.687 [0.656, 0.719]; 0.693 [0.660, 0.727] BETTER | 0.712 [0.676, 0.749]; 0.720 [0.682, 0.760] BETTER | - |
| B10 | family B, 10/14 returns | 24 | 0.551 [0.523, 0.580]; 0.564 [0.535, 0.594] BETTER | 0.631 [0.601, 0.663]; 0.630 [0.600, 0.660] BETTER | - |
| A4 | family A, 4/14 returns | 24 | 0.867 [0.846, 0.888]; 0.877 [0.855, 0.899] BETTER | 0.893 [0.873, 0.914]; 0.911 [0.894, 0.929] BETTER | - |
| B4 | family B, 4/14 returns | 24 | 0.789 [0.760, 0.819]; 0.817 [0.790, 0.846] BETTER | 0.880 [0.857, 0.902]; 0.895 [0.872, 0.918] BETTER | - |
| A0 | family A, 0/14 returns | 24 | 0.934 [0.910, 0.959]; 0.958 [0.932, 0.984] BETTER | 0.960 [0.944, 0.976]; 0.984 [0.967, 1.001] WITHHELD | - |
| B0 | family B, 0/14 returns | 24 | 0.863 [0.839, 0.888]; 0.893 [0.872, 0.915] BETTER | 0.984 [0.972, 0.996]; 0.989 [0.975, 1.004] WITHHELD | - |
| T4 | family B, 4/14 returns, 20 rows | 16 | 0.562 [0.485, 0.652] BETTER | 0.865 [0.826, 0.907] BETTER | 0.979 [0.963, 0.994] BETTER |
| Ad3 | family A, 10/14 returns, drift 3 sd | 16 | 0.812 [0.773, 0.854] BETTER | 0.833 [0.798, 0.870] BETTER | 1.001 [0.957, 1.048] UNDECIDED |
| Ad9 | family A, 10/14 returns, drift 9 sd | 16 | 1.011 [0.990, 1.033] UNDECIDED | 1.018 [0.990, 1.047] UNDECIDED | 1.032 [1.006, 1.058] WORSE |
| Bd3 | family B, 10/14 returns, drift 3 sd | 16 | 0.714 [0.673, 0.757] BETTER | 0.791 [0.747, 0.838] BETTER | 0.993 [0.962, 1.025] UNDECIDED |
| Bd9 | family B, 10/14 returns, drift 9 sd | 16 | 0.868 [0.843, 0.894] BETTER | 0.943 [0.911, 0.976] BETTER | 0.991 [0.952, 1.032] UNDECIDED |
| Bn1 | family B, 10/14 returns, near by 1 sd | 16 | 0.579 [0.539, 0.623] BETTER | 0.674 [0.632, 0.718] BETTER | 0.965 [0.937, 0.994] BETTER |
| Bn3 | family B, 10/14 returns, near by 3 sd | 16 | 0.768 [0.730, 0.809] BETTER | 0.890 [0.854, 0.927] BETTER | 1.015 [0.990, 1.042] UNDECIDED |

Where BRPC's choice ended outside its list (last table), "tuned" means tuned within that list.  In Bn1 and Bn3 it runs with the configuration transferred from B10.  SW against `reset learned` compares two filters, not memory alone: `reset` also learns a motion of theta and has another law of changes and another budget.  With 16 streams and ordinary runs alone, no harm shown excludes a loss of about 4 to 5 % at best.

## Does SW break under attack?

It breaks in a cell if on ALL, against `reset learned` or BRPC, it is WORSE, or not BETTER where it was BETTER in the cell without the attack; both cells on the seeds that they share, ordinary runs.  Nominal, no claim.

| cell | against | seeds | breaks? | SW / `BRPC`, attacked; not | SW / `reset learned`, attacked; not | SW attacked / SW not attacked | extra labels a regime, attacked - not | labels at the end, attacked - not |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ad3 | A10 | 16 | no | 0.812 [0.773, 0.854] BETTER; 0.712 [0.677, 0.748] BETTER | 0.833 [0.798, 0.870] BETTER; 0.738 [0.695, 0.784] BETTER | 1.120 [1.066, 1.177] | +0.21 | +2.38 |
| Ad9 | A10 | 16 | BREAKS | 1.011 [0.990, 1.033] UNDECIDED; 0.712 [0.677, 0.748] BETTER | 1.018 [0.990, 1.047] UNDECIDED; 0.738 [0.695, 0.784] BETTER | 1.429 [1.344, 1.519] | +1.27 | +17.39 |
| Bd3 | B10 | 16 | no | 0.714 [0.673, 0.757] BETTER; 0.540 [0.508, 0.575] BETTER | 0.791 [0.747, 0.838] BETTER; 0.631 [0.592, 0.672] BETTER | 1.323 [1.263, 1.386] | +0.07 | +1.58 |
| Bd9 | B10 | 16 | no | 0.868 [0.843, 0.894] BETTER; 0.540 [0.508, 0.575] BETTER | 0.943 [0.911, 0.976] BETTER; 0.631 [0.592, 0.672] BETTER | 1.770 [1.642, 1.907] | +0.87 | +14.35 |
| Bn1 | B10 | 16 | no | 0.579 [0.539, 0.623] BETTER; 0.540 [0.508, 0.575] BETTER | 0.674 [0.632, 0.718] BETTER; 0.631 [0.592, 0.672] BETTER | 1.064 [1.020, 1.110] | +0.00 | +0.21 |
| Bn3 | B10 | 16 | no | 0.768 [0.730, 0.809] BETTER; 0.540 [0.508, 0.575] BETTER | 0.890 [0.854, 0.927] BETTER; 0.631 [0.592, 0.672] BETTER | 1.378 [1.292, 1.469] | +0.06 | +6.00 |

## The other scores

RET: first two batches of returns; LATE: their other eight; FIRST: first two of new regimes, without the opening one.  No claim.

| cell | score | SW / `BRPC` | SW / `reset learned` | SW / `mix learned` |
| --- | --- | --- | --- | --- |
| A10 | RET | 0.645 [0.584, 0.713]; 0.640 [0.580, 0.707] BETTER | 0.634 [0.577, 0.698]; 0.627 [0.570, 0.689] BETTER | - |
| A10 | LATE | 0.330 [0.283, 0.385]; 0.320 [0.275, 0.371] BETTER | 0.363 [0.307, 0.430]; 0.357 [0.306, 0.416] BETTER | - |
| A10 | FIRST | 1.063 [1.012, 1.118]; 1.066 [1.012, 1.123] WORSE | 1.043 [1.003, 1.085]; 1.033 [0.991, 1.077] WITHHELD | - |
| B10 | RET | 0.216 [0.184, 0.253]; 0.220 [0.190, 0.255] BETTER | 0.248 [0.214, 0.288]; 0.247 [0.213, 0.286] BETTER | - |
| B10 | LATE | 0.350 [0.307, 0.398]; 0.374 [0.330, 0.424] BETTER | 0.433 [0.385, 0.488]; 0.446 [0.398, 0.501] BETTER | - |
| B10 | FIRST | 0.943 [0.867, 1.027]; 0.938 [0.863, 1.019] UNDECIDED | 0.999 [0.961, 1.040]; 1.001 [0.970, 1.034] UNDECIDED | - |
| A4 | RET | 0.756 [0.708, 0.808]; 0.761 [0.712, 0.813] BETTER | 0.764 [0.724, 0.806]; 0.774 [0.730, 0.820] BETTER | - |
| A4 | LATE | 0.419 [0.347, 0.505]; 0.423 [0.351, 0.509] BETTER | 0.435 [0.354, 0.533]; 0.434 [0.360, 0.522] BETTER | - |
| A4 | FIRST | 0.996 [0.971, 1.022]; 0.991 [0.964, 1.019] UNDECIDED | 1.023 [1.002, 1.044]; 1.022 [1.002, 1.043] WORSE | - |
| B4 | RET | 0.341 [0.297, 0.391]; 0.336 [0.291, 0.388] BETTER | 0.373 [0.322, 0.433]; 0.369 [0.315, 0.431] BETTER | - |
| B4 | LATE | 0.393 [0.333, 0.463]; 0.410 [0.346, 0.485] BETTER | 0.481 [0.415, 0.557]; 0.496 [0.433, 0.568] BETTER | - |
| B4 | FIRST | 0.951 [0.908, 0.995]; 0.974 [0.933, 1.017] WITHHELD | 1.005 [0.984, 1.027]; 1.019 [0.999, 1.039] UNDECIDED | - |
| A0 | FIRST | 0.967 [0.950, 0.984]; 0.971 [0.955, 0.987] BETTER | 0.993 [0.979, 1.008]; 0.993 [0.980, 1.005] UNDECIDED | - |
| B0 | FIRST | 0.915 [0.889, 0.941]; 0.931 [0.904, 0.960] BETTER | 1.000 [0.984, 1.017]; 0.999 [0.984, 1.014] UNDECIDED | - |
| T4 | RET | 0.162 [0.119, 0.222] BETTER | 0.268 [0.212, 0.339] BETTER | 0.801 [0.756, 0.849] BETTER |
| T4 | LATE | 0.302 [0.267, 0.342] BETTER | 0.497 [0.434, 0.569] BETTER | 0.833 [0.784, 0.885] BETTER |
| T4 | FIRST | 0.769 [0.717, 0.826] BETTER | 0.999 [0.994, 1.005] UNDECIDED | 0.986 [0.964, 1.008] UNDECIDED |
| Ad3 | RET | 0.767 [0.712, 0.827] BETTER | 0.747 [0.697, 0.801] BETTER | 0.974 [0.924, 1.026] UNDECIDED |
| Ad3 | LATE | 0.632 [0.562, 0.711] BETTER | 0.680 [0.614, 0.753] BETTER | 1.105 [0.981, 1.246] UNDECIDED |
| Ad3 | FIRST | 1.049 [1.006, 1.095] WORSE | 1.021 [0.993, 1.050] UNDECIDED | 0.982 [0.961, 1.003] UNDECIDED |
| Ad9 | RET | 0.978 [0.950, 1.007] UNDECIDED | 0.952 [0.921, 0.984] BETTER | 0.979 [0.945, 1.015] UNDECIDED |
| Ad9 | LATE | 1.015 [0.976, 1.056] UNDECIDED | 1.059 [1.009, 1.112] WORSE | 1.112 [1.067, 1.159] WORSE |
| Ad9 | FIRST | 1.021 [0.975, 1.069] UNDECIDED | 1.010 [0.978, 1.042] UNDECIDED | 0.988 [0.944, 1.034] UNDECIDED |
| Bd3 | RET | 0.338 [0.296, 0.385] BETTER | 0.379 [0.334, 0.431] BETTER | 0.876 [0.815, 0.942] BETTER |
| Bd3 | LATE | 0.828 [0.744, 0.922] BETTER | 0.968 [0.902, 1.039] UNDECIDED | 1.061 [1.019, 1.106] WORSE |
| Bd3 | FIRST | 0.983 [0.896, 1.079] UNDECIDED | 1.026 [0.990, 1.063] UNDECIDED | 1.017 [0.983, 1.051] UNDECIDED |
| Bd9 | RET | 0.651 [0.610, 0.696] BETTER | 0.701 [0.652, 0.753] BETTER | 0.829 [0.766, 0.897] BETTER |
| Bd9 | LATE | 0.966 [0.926, 1.008] UNDECIDED | 1.074 [1.016, 1.135] WORSE | 1.082 [1.027, 1.141] WORSE |
| Bd9 | FIRST | 0.902 [0.851, 0.955] BETTER | 1.002 [0.962, 1.043] UNDECIDED | 0.990 [0.938, 1.044] UNDECIDED |
| Bn1 | RET | 0.286 [0.240, 0.342] BETTER | 0.328 [0.276, 0.390] BETTER | 0.917 [0.838, 1.002] UNDECIDED |
| Bn1 | LATE | 0.453 [0.412, 0.499] BETTER | 0.597 [0.550, 0.647] BETTER | 0.976 [0.918, 1.037] UNDECIDED |
| Bn1 | FIRST | 0.925 [0.838, 1.021] UNDECIDED | 1.004 [0.977, 1.032] UNDECIDED | 0.998 [0.967, 1.029] UNDECIDED |
| Bn3 | RET | 0.651 [0.589, 0.720] BETTER | 0.739 [0.687, 0.795] BETTER | 1.141 [1.083, 1.202] WORSE |
| Bn3 | LATE | 0.800 [0.726, 0.881] BETTER | 1.041 [0.971, 1.117] UNDECIDED | 0.972 [0.933, 1.013] UNDECIDED |
| Bn3 | FIRST | 0.913 [0.825, 1.010] UNDECIDED | 1.021 [0.987, 1.056] UNDECIDED | 1.002 [0.970, 1.034] UNDECIDED |

## RMSE of theta in box units (0 to 3), ordinary runs

| cell | score | `SW` | `BRPC` | `reset learned` | `mix learned` |
| --- | --- | --- | --- | --- | --- |
| A10 | RET | 0.448 | 0.678 | 0.689 | - |
| A10 | LATE | 0.153 | 0.431 | 0.394 | - |
| A10 | FIRST | 0.727 | 0.683 | 0.698 | - |
| A10 | ALL | 0.344 | 0.497 | 0.480 | - |
| B10 | RET | 0.129 | 0.562 | 0.490 | - |
| B10 | LATE | 0.075 | 0.206 | 0.167 | - |
| B10 | FIRST | 0.505 | 0.534 | 0.504 | - |
| B10 | ALL | 0.171 | 0.309 | 0.270 | - |
| A4 | RET | 0.572 | 0.749 | 0.742 | - |
| A4 | LATE | 0.192 | 0.416 | 0.405 | - |
| A4 | FIRST | 0.724 | 0.727 | 0.708 | - |
| A4 | ALL | 0.440 | 0.508 | 0.492 | - |
| B4 | RET | 0.188 | 0.517 | 0.471 | - |
| B4 | LATE | 0.081 | 0.199 | 0.162 | - |
| B4 | FIRST | 0.528 | 0.554 | 0.525 | - |
| B4 | ALL | 0.241 | 0.306 | 0.274 | - |
| A0 | FIRST | 0.701 | 0.724 | 0.705 | - |
| A0 | ALL | 0.467 | 0.500 | 0.486 | - |
| B0 | FIRST | 0.505 | 0.550 | 0.505 | - |
| B0 | ALL | 0.265 | 0.306 | 0.269 | - |
| T4 | RET | 0.033 | 0.225 | 0.126 | 0.040 |
| T4 | LATE | 0.026 | 0.085 | 0.052 | 0.031 |
| T4 | FIRST | 0.126 | 0.161 | 0.126 | 0.127 |
| T4 | ALL | 0.065 | 0.115 | 0.075 | 0.066 |
| Ad3 | RET | 0.519 | 0.673 | 0.691 | 0.533 |
| Ad3 | LATE | 0.273 | 0.424 | 0.395 | 0.246 |
| Ad3 | FIRST | 0.760 | 0.720 | 0.744 | 0.773 |
| Ad3 | ALL | 0.406 | 0.499 | 0.486 | 0.407 |
| Ad9 | RET | 0.646 | 0.659 | 0.677 | 0.658 |
| Ad9 | LATE | 0.447 | 0.440 | 0.423 | 0.404 |
| Ad9 | FIRST | 0.766 | 0.753 | 0.760 | 0.777 |
| Ad9 | ALL | 0.516 | 0.510 | 0.507 | 0.500 |
| Bd3 | RET | 0.186 | 0.543 | 0.488 | 0.214 |
| Bd3 | LATE | 0.184 | 0.223 | 0.192 | 0.174 |
| Bd3 | FIRST | 0.539 | 0.548 | 0.526 | 0.532 |
| Bd3 | ALL | 0.224 | 0.313 | 0.284 | 0.226 |
| Bd9 | RET | 0.349 | 0.535 | 0.501 | 0.424 |
| Bd9 | LATE | 0.270 | 0.279 | 0.254 | 0.253 |
| Bd9 | FIRST | 0.515 | 0.574 | 0.517 | 0.523 |
| Bd9 | ALL | 0.299 | 0.345 | 0.318 | 0.303 |
| Bn1 | RET | 0.160 | 0.549 | 0.482 | 0.176 |
| Bn1 | LATE | 0.097 | 0.214 | 0.163 | 0.099 |
| Bn1 | FIRST | 0.527 | 0.561 | 0.525 | 0.531 |
| Bn1 | ALL | 0.181 | 0.312 | 0.268 | 0.188 |
| Bn3 | RET | 0.354 | 0.542 | 0.480 | 0.312 |
| Bn3 | LATE | 0.154 | 0.194 | 0.149 | 0.159 |
| Bn3 | FIRST | 0.527 | 0.567 | 0.516 | 0.527 |
| Bn3 | ALL | 0.233 | 0.303 | 0.262 | 0.229 |

## Do SW's labels split?

Extra labels: how many labels beyond one the heaviest history gives to the batches of one true regime, mean.  Under drift compare with the same family's cell without it.  No word.

| cell | extra labels a regime | P(change) inside a regime | at a true change | labels at the end | true levels | largest coordinate of a drift, or of a near return from the level's last theta, mean; maximum |
| --- | --- | --- | --- | --- | --- | --- |
| A10 | 0.182 | 0.040 | 0.629 | 5.3 | 5 | - |
| B10 | 0.024 | 0.008 | 0.947 | 5.0 | 5 | - |
| A4 | 0.261 | 0.053 | 0.531 | 12.1 | 11 | - |
| B4 | 0.043 | 0.011 | 0.896 | 11.3 | 11 | - |
| A0 | 0.331 | 0.057 | 0.551 | 16.9 | 15 | - |
| B0 | 0.035 | 0.014 | 0.885 | 15.3 | 15 | - |
| T4 | 0.000 | 0.000 | 0.999 | 11.0 | 11 | - |
| Ad3 | 0.406 | 0.066 | 0.512 | 7.8 | 5 | 0.420; 1.149 |
| Ad9 | 1.460 | 0.136 | 0.373 | 22.8 | 5 | 1.212; 2.549 |
| Bd3 | 0.085 | 0.013 | 0.918 | 6.6 | 5 | 0.466; 1.515 |
| Bd9 | 0.894 | 0.056 | 0.842 | 19.4 | 5 | 1.054; 2.491 |
| Bn1 | 0.019 | 0.008 | 0.937 | 5.3 | 5 | 0.163; 0.545 |
| Bn3 | 0.079 | 0.014 | 0.907 | 11.1 | 5 | 0.466; 1.635 |

## BRPC's configurations and the times

| cell | chosen for ALL | where | inside the list? | processor seconds of a run, ordinary: SW, BRPC, reset learned, mix learned |
| --- | --- | --- | --- | --- |
| A10 | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped | here | inside | 22, 20, 10, - |
| B10 | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | v5.42, S10 | inside | 20, 15, 8, - |
| A4 | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | here | inside | 20, 20, 10, - |
| B4 | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | v5.42, S4 | inside | 18, 15, 8, - |
| A0 | B-BRPC-F 16384 h 0.05 noise 0.35 motion 0.04, normalised and clipped | here | inside | 16, 19, 10, - |
| B0 | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | v5.42, S0 | inside | 15, 15, 8, - |
| T4 | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped | v5.42, T4 | inside | 66, 9, 13, 14 |
| Ad3 | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped | here | inside | 26, 20, 10, 15 |
| Ad9 | B-BRPC-F 16384 h 0.20 noise 0.35 motion 0.16, normalised and clipped | here | inside | 27, 22, 11, 18 |
| Bd3 | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | here | inside | 20, 15, 9, 11 |
| Bd9 | B-BRPC-F 16384 h 0.20 noise 0.5, normalised and clipped | here | inside | 18, 15, 9, 13 |
| Bn1 | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | v5.42, S10 | inside | 21, 15, 8, 10 |
| Bn3 | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | v5.42, S10 | inside | 19, 15, 8, 11 |

Numerical breakdowns of BRPC, theta held at its last valid value: none.

## What may not be said

Nothing about real plants, the forecast of the response, other numbers of parameters, near returns in family A, or drift of another shape than a straight line that starts again at every visit.  Not that two methods are equal where neither is better.  A step after the one where the order ends is not claimed, whatever it shows.  The cells of a family share their streams' levels and noise, so they are not independent.
