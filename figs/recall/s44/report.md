**KILL RULE NOT TRIGGERED: by the mean, theta's error with one variance for the stream is more than 3 % larger than with one by label in B10u 1.122 [1.065, 1.181], B10x4 1.038 [1.008, 1.070].  Over all cells, SW one is worse with an interval above 1 in B10u 1.122 [1.065, 1.181], B10x4 1.038 [1.008, 1.070], B0x4 1.025 [1.009, 1.041].**

**2 of 4 claims hold: SW / SW noise below 0.80 on ALL at four times the error's variance; SW / SW noise below 0.80 on ALL at the usual error.  The order ends at "SW's labels within one of the truth on average in every cell, SW noise's in none, at four times the error's variance" (B0x4: SW 16.26, true 15).  Not claimed after that: "SW's labels within one of the truth on average in every cell, SW noise's in none, at the usual error" would hold.**

**NO HARM SHOWN at any of 32 places on ALL.  BETTER at 26, UNDECIDED at 6, no interval at 0.**

# v5.44: the residual variance decides how many regimes the filter sees

Specification: docs/notes/v544_spec.md.  Commit 0ba2054aeb9d, key 537c4310a907.  12.9 processor hours of test jobs.  Synthetic streams, theta alone.

## Theta on ALL

Ratios of RMSE, paired by stream; below 1 is better for the arm on top.  BRPC: a reading, no claim.

| cell | streams | SW / `SW noise` | `SW one` / SW | SW / `BRPC` | SW / `BRPC noise` | `BRPC noise` / `BRPC` |
| --- | --- | --- | --- | --- | --- | --- |
| A10 | 20 | 0.624 [0.582, 0.668] BETTER | 1.005 [0.984, 1.027] | 0.609 [0.583, 0.637] BETTER | 0.535 [0.505, 0.566] BETTER | 1.140 [1.098, 1.184] WORSE |
| B10 | 20 | 0.602 [0.565, 0.641] BETTER | 1.011 [0.995, 1.028] | 0.585 [0.553, 0.618] BETTER | 0.490 [0.459, 0.523] BETTER | 1.194 [1.125, 1.268] WORSE |
| A10u | 20 | 0.623 [0.591, 0.655] BETTER | 1.021 [0.995, 1.047] | 0.731 [0.692, 0.772] BETTER | 0.603 [0.568, 0.640] BETTER | 1.211 [1.175, 1.249] WORSE |
| B10u | 20 | 0.444 [0.418, 0.471] BETTER | 1.122 [1.065, 1.181] | 0.616 [0.585, 0.648] BETTER | 0.432 [0.406, 0.459] BETTER | 1.426 [1.352, 1.503] WORSE |
| A10x4 | 20 | 0.634 [0.598, 0.672] BETTER | 0.990 [0.976, 1.005] | 0.802 [0.758, 0.849] BETTER | 0.658 [0.619, 0.700] BETTER | 1.219 [1.197, 1.242] WORSE |
| B10x4 | 20 | 0.414 [0.387, 0.443] BETTER | 1.038 [1.008, 1.070] | 0.662 [0.636, 0.689] BETTER | 0.431 [0.399, 0.466] BETTER | 1.536 [1.445, 1.632] WORSE |
| A0x4 | 20 | 0.756 [0.723, 0.790] BETTER | 0.992 [0.980, 1.004] | 0.977 [0.943, 1.012] UNDECIDED | 0.786 [0.750, 0.823] BETTER | 1.243 [1.212, 1.275] WORSE |
| B0x4 | 20 | 0.531 [0.511, 0.551] BETTER | 1.025 [1.009, 1.041] | 0.902 [0.878, 0.927] BETTER | 0.597 [0.570, 0.625] BETTER | 1.511 [1.428, 1.598] WORSE |

| RMSE, box units 0 to 3 | `SW` | `SW one` | `SW noise` | `BRPC` | `BRPC noise` |
| --- | --- | --- | --- | --- | --- |
| A10 | 0.286 | 0.288 | 0.460 | 0.467 | 0.536 |
| B10 | 0.172 | 0.174 | 0.287 | 0.292 | 0.350 |
| A10u | 0.412 | 0.419 | 0.658 | 0.559 | 0.677 |
| B10u | 0.219 | 0.247 | 0.493 | 0.355 | 0.506 |
| A10x4 | 0.479 | 0.473 | 0.747 | 0.590 | 0.720 |
| B10x4 | 0.266 | 0.277 | 0.636 | 0.400 | 0.611 |
| A0x4 | 0.572 | 0.567 | 0.752 | 0.583 | 0.723 |
| B0x4 | 0.358 | 0.367 | 0.672 | 0.398 | 0.599 |

## How many regimes the filter sees

Labels: the filter's mean number at the end of the stream, averaged over the streams, +- its standard error.  No cap is reached: a history may have a label for every batch.  P(change): mean probability of a change in the batches without one; beside it, at the true changes.  Too many labels in one stream and too few in another cancel in the claim's average, not in the distance.

| cell | true | labels `SW` | labels `SW one` | labels `SW noise` | mean distance from the truth, SW | P(change) away from changes `SW` | P(change) away from changes `SW one` | P(change) away from changes `SW noise` | at changes `SW` | at changes `SW one` | at changes `SW noise` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A10 | 5 | 5.04 +- 0.06 | 5.08 +- 0.04 | 21.40 +- 1.60 | 0.14 | 0.032 | 0.032 | 0.259 | 0.66 | 0.66 | 0.76 |
| B10 | 5 | 5.08 +- 0.05 | 5.14 +- 0.06 | 16.83 +- 1.67 | 0.08 | 0.008 | 0.009 | 0.184 | 0.95 | 0.94 | 0.97 |
| A10u | 5 | 5.65 +- 0.25 | 6.22 +- 0.35 | 56.88 +- 2.04 | 0.76 | 0.049 | 0.060 | 0.560 | 0.48 | 0.46 | 0.81 |
| B10u | 5 | 5.06 +- 0.05 | 6.13 +- 0.27 | 44.35 +- 2.47 | 0.13 | 0.015 | 0.034 | 0.459 | 0.89 | 0.89 | 0.96 |
| A10x4 | 5 | 5.09 +- 0.18 | 5.09 +- 0.15 | 83.20 +- 1.54 | 0.64 | 0.062 | 0.061 | 0.746 | 0.32 | 0.33 | 0.85 |
| B10x4 | 5 | 5.11 +- 0.06 | 5.48 +- 0.16 | 77.04 +- 2.37 | 0.18 | 0.026 | 0.032 | 0.715 | 0.80 | 0.80 | 0.96 |
| A0x4 | 15 | 14.20 +- 0.58 | 14.91 +- 0.75 | 88.54 +- 0.90 | 2.08 | 0.069 | 0.071 | 0.739 | 0.26 | 0.28 | 0.84 |
| B0x4 | 15 | 16.26 +- 0.16 | 16.91 +- 0.33 | 90.11 +- 1.71 | 1.26 | 0.039 | 0.046 | 0.711 | 0.71 | 0.73 | 0.95 |

## The variance, in units of the noise's

| cell | true residual variance of a regime, mean (smallest to largest) | `SW one` at the end | its weight on the lowest value of the grid, mean; largest | on the highest | `BRPC`: sigma^2 |
| --- | --- | --- | --- | --- | --- |
| A10 | 2.7 (1.8 to 4.5) | 2.9 | 0.000; 0.000 | 0.000; 0.000 | 3.1 |
| B10 | 3.0 (1.8 to 6.4) | 3.1 | 0.000; 0.000 | 0.000; 0.000 | 3.1 |
| A10u | 5.7 (1.8 to 14.9) | 5.9 | 0.000; 0.000 | 0.000; 0.000 | 3.1 |
| B10u | 5.7 (1.8 to 22.7) | 5.5 | 0.000; 0.000 | 0.000; 0.000 | 6.2 |
| A10x4 | 7.9 (4.4 to 14.9) | 8.3 | 0.000; 0.000 | 0.000; 0.000 | 6.2 |
| B10x4 | 9.0 (4.3 to 22.7) | 8.9 | 0.000; 0.000 | 0.000; 0.000 | 25.0 |
| A0x4 | 7.9 (4.2 to 14.9) | 8.5 | 0.000; 0.000 | 0.000; 0.000 | 6.2 |
| B0x4 | 9.4 (3.9 to 25.2) | 9.1 | 0.000; 0.000 | 0.000; 0.000 | 6.2 |

## BRPC's configurations and the times

| cell |  | chosen for ALL | where | inside its list? |
| --- | --- | --- | --- | --- |
| A10 | tuned | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped | v5.43 (here) | inside |
| A10 | held | B-BRPC-F 16384 h 0.02 noise 0.2, clipped | here | inside |
| B10 | tuned | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | v5.43 (v5.42, S10) | inside |
| B10 | held | B-BRPC-F 16384 h 0.01 noise 0.2, normalised and clipped | here | NOT INSIDE: hazard 0.01 is the lowest |
| A10u | tuned | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | here | inside |
| A10u | held | B-BRPC-F 16384 h 0.10 noise 0.2, normalised and clipped | here | inside |
| B10u | tuned | B-BRPC-F 16384 h 0.10 noise 0.5 motion 0.04, normalised and clipped | here | inside |
| B10u | held | B-BRPC-F 16384 h 0.10 noise 0.2 motion 0.16, normalised and clipped | here | inside |
| A10x4 | tuned | B-BRPC-F 16384 h 0.20 noise 0.5 motion 0.02, normalised and clipped | here | inside |
| A10x4 | held | B-BRPC-F 16384 h 0.40 noise 0.2 motion 0.16, clipped | here | inside |
| B10x4 | tuned | C-BRPC-F 16384 noise 1.0, clipped | here | inside |
| B10x4 | held | B-BRPC-F 16384 h 0.20 noise 0.2 motion 0.04, normalised and clipped | here | inside |
| A0x4 | tuned | B-BRPC-F 16384 h 0.20 noise 0.5 motion 0.04, normalised and clipped | here | inside |
| A0x4 | held | B-BRPC-F 16384 h 0.40 noise 0.2, normalised and clipped | here | inside |
| B0x4 | tuned | B-BRPC-F 16384 h 0.10 noise 0.5, normalised and clipped | here | inside |
| B0x4 | held | B-BRPC-F 16384 h 0.01 noise 0.2, normalised and clipped | here | NOT INSIDE: hazard 0.01 is the lowest |

"Tuned" means tuned within its list.  At the usual error it is v5.43's choice, made on streams whose levels passed the screen at the usual error alone.

| processor seconds of a run | `SW` | `SW one` | `SW noise` | `BRPC` | `BRPC noise` |
| --- | --- | --- | --- | --- | --- |
| A10 | 23 | 233 | 19 | 22 | 19 |
| B10 | 24 | 174 | 16 | 16 | 15 |
| A10u | 27 | 259 | 21 | 21 | 18 |
| B10u | 23 | 171 | 15 | 15 | 14 |
| A10x4 | 33 | 285 | 25 | 21 | 17 |
| B10x4 | 23 | 179 | 15 | 4 | 13 |
| A0x4 | 26 | 251 | 25 | 21 | 16 |
| B0x4 | 17 | 140 | 14 | 16 | 14 |

Numerical breakdowns of BRPC, theta held at its last valid value: none.

## What may not be said

Scores are against the generating theta, a checked local least-squares minimum; that no better fit exists is not proved.  That the variance sets the number of labels is a heuristic; this study is the evidence.  Nothing about real plants, the forecast of the response, batches of other sizes, errors of another shape, or levels that the screen refuses at four times the error, which in family A are nearly all.  `SW noise` is this study's device, not a rival's code.  One ordinary run an arm, no large ones.  The cells of a family share their streams' levels and noise, so they are not independent.  Not that two methods are equal where neither is better.
