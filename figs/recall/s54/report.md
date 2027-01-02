# v5.54: entrance recall, theta-only adaptation, on the old PlantSim rows, exploratory

v5.52's full method takes one input and cannot run on the five of PlantSim without new method code.  Entrance is here a theta-only adaptation: no discrepancy is borrowed, and the mixture is another one.  These 1200 rows were used for development and every stream is made of them again: nothing here is a confirmation, and no interval speaks of other plant data.  Specification: docs/notes/v554_spec.md.  Key c47953123215.  1.9 processor hours.  Entrance: eps 1.3, beta 10, m 3, form mixed, frozen in v5.52.  Errors of theta in minutes, means over streams.  What the history brings is Entrance over Flat, the same filter with the same restarts.  In every batch 2 % of the recall arms' particles start anew, which BRPC does not have.  Noise: BRPC a fixed sd, 0.10 or as published 0.05; the recall arms the variance max(0.10^2, smallest SSE / rows); POP learns it above the same floor.

## The paper's stream, 20 rows a batch: 10 runs of ONE stream

No level comes back, so EARLY is empty.  With the true changes every entrance is of another level; that does not hold under `detected`: after a false alarm the earlier part of the same level is an entrance, and recall then repairs the false alarm.  The runs differ in random numbers alone; no interval is given.

### Changes given

`x / y`: all batches / those not at 30 min.  FIRST leaves out the stream's start.

| arm | MAE ALL | MAE FIRST | RMSE ALL | RMSE FIRST |
| --- | --- | --- | --- | --- |
| BRPC C-E | 0.562 / 0.461 | 0.479 / 0.326 | 0.702 / 0.602 | 0.609 / 0.398 |
| BRPC B-E | 0.565 / 0.462 | 0.478 / 0.328 | 0.706 / 0.604 | 0.605 / 0.401 |
| Flat | 0.555 / 0.458 | 0.469 / 0.325 | 0.695 / 0.602 | 0.590 / 0.400 |
| Pooled | 0.555 / 0.458 | 0.469 / 0.326 | 0.695 / 0.602 | 0.590 / 0.400 |
| Entrance (theta-only adaptation) | 0.555 / 0.458 | 0.469 / 0.326 | 0.695 / 0.602 | 0.590 / 0.400 |
| Oracle | 0.555 / 0.458 | 0.469 / 0.326 | 0.695 / 0.602 | 0.590 / 0.400 |
| Pooled, hard | 0.563 / 0.468 | 0.519 / 0.390 | 0.700 / 0.610 | 0.623 / 0.461 |
| Entrance (theta-only adaptation), hard | 0.563 / 0.468 | 0.519 / 0.390 | 0.700 / 0.610 | 0.623 / 0.461 |
| Oracle, hard | 0.563 / 0.468 | 0.519 / 0.390 | 0.700 / 0.610 | 0.623 / 0.461 |
| POP | 0.548 / 0.448 | 0.458 / 0.314 | 0.698 / 0.604 | 0.587 / 0.400 |
| POP, no memory | 0.545 / 0.445 | 0.450 / 0.306 | 0.696 / 0.602 | 0.579 / 0.392 |

MAE ALL by true level, min:

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
| --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E | 0.809 | 0.253 | 0.248 | 0.286 | 0.708 | 1.067 |
| BRPC B-E | 0.803 | 0.251 | 0.248 | 0.286 | 0.722 | 1.078 |
| Flat | 0.829 | 0.229 | 0.246 | 0.283 | 0.701 | 1.040 |
| Pooled | 0.829 | 0.229 | 0.246 | 0.284 | 0.701 | 1.040 |
| Entrance (theta-only adaptation) | 0.829 | 0.229 | 0.246 | 0.284 | 0.701 | 1.040 |
| Oracle | 0.829 | 0.229 | 0.246 | 0.284 | 0.701 | 1.040 |
| Pooled, hard | 0.829 | 0.249 | 0.261 | 0.300 | 0.703 | 1.036 |
| Entrance (theta-only adaptation), hard | 0.829 | 0.249 | 0.261 | 0.300 | 0.703 | 1.036 |
| Oracle, hard | 0.829 | 0.249 | 0.261 | 0.300 | 0.703 | 1.036 |
| POP | 0.905 | 0.096 | 0.235 | 0.279 | 0.723 | 1.048 |
| POP, no memory | 0.905 | 0.096 | 0.231 | 0.275 | 0.719 | 1.044 |

Matches of Entrance (theta-only adaptation) by the true level of the batch.  matched: share of the searches with an entrance within eps; wrong: weight on entrances of another level; top: share whose heaviest entrance is of another level; far: weighted distance in minutes.

FIRST:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 10 min | 20 | 1.00 | 1.000 | 1.000 | 5.000 |
| 15 min | 20 | 1.00 | 1.000 | 1.000 | 5.105 |
| 20 min | 20 | 1.00 | 1.000 | 1.000 | 5.063 |
| 25 min | 20 | 1.00 | 1.000 | 1.000 | 5.001 |
| 30 min | 20 | 1.00 | 1.000 | 1.000 | 5.064 |
| all | 100 | 1.00 | 1.000 | 1.000 | 5.047 |
| all but 30 min | 80 | 1.00 | 1.000 | 1.000 | 5.042 |

ALL:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 10 min | 30 | 1.00 | 1.000 | 1.000 | 5.000 |
| 15 min | 30 | 1.00 | 1.000 | 1.000 | 5.070 |
| 20 min | 30 | 1.00 | 1.000 | 1.000 | 5.042 |
| 25 min | 30 | 1.00 | 1.000 | 1.000 | 5.001 |
| 30 min | 30 | 1.00 | 1.000 | 1.000 | 5.043 |
| all | 150 | 1.00 | 1.000 | 1.000 | 5.031 |
| all but 30 min | 120 | 1.00 | 1.000 | 1.000 | 5.028 |

### Changes detected

`x / y`: all batches / those not at 30 min.  FIRST leaves out the stream's start.  +: the prior of `as published` ends at 21 min, so it cannot hold 25 min either and its second figure still has those batches.

A restart inside a level, after a false alarm, makes entrances of the same level; ALL and LATE therefore contain what recall repairs of false alarms, beside what it brings at true returns.

| arm | MAE ALL | MAE FIRST | RMSE ALL | RMSE FIRST |
| --- | --- | --- | --- | --- |
| BRPC C-E | 0.709 / 0.573 | 1.338 / 1.022 | 0.984 / 0.822 | 1.781 / 1.449 |
| BRPC B-E | 0.684 / 0.583 | 1.182 / 1.077 | 0.915 / 0.835 | 1.525 / 1.484 |
| BRPC C-E, as published | 0.682 / 0.559+ | 1.248 / 0.981+ | 0.942 / 0.806+ | 1.752 / 1.529+ |
| BRPC B-E, as published | 0.730 / 0.612+ | 1.487 / 1.286+ | 1.023 / 0.915+ | 1.989 / 1.869+ |
| Flat | 0.567 / 0.469 | 0.532 / 0.390 | 0.715 / 0.622 | 0.686 / 0.514 |
| Pooled | 0.566 / 0.469 | 0.533 / 0.391 | 0.715 / 0.621 | 0.686 / 0.515 |
| Entrance (theta-only adaptation) | 0.566 / 0.468 | 0.533 / 0.391 | 0.715 / 0.621 | 0.686 / 0.515 |
| Oracle | 0.566 / 0.468 | 0.533 / 0.391 | 0.715 / 0.621 | 0.686 / 0.515 |
| Pooled, hard | 0.572 / 0.476 | 0.569 / 0.438 | 0.719 / 0.628 | 0.713 / 0.563 |
| Entrance (theta-only adaptation), hard | 0.572 / 0.476 | 0.569 / 0.438 | 0.719 / 0.628 | 0.713 / 0.563 |
| Oracle, hard | 0.572 / 0.476 | 0.569 / 0.438 | 0.719 / 0.628 | 0.713 / 0.563 |
| POP | 0.538 / 0.436 | 0.459 / 0.315 | 0.688 / 0.590 | 0.587 / 0.401 |
| POP, no memory | 0.537 / 0.435 | 0.451 / 0.307 | 0.686 / 0.589 | 0.579 / 0.392 |

MAE ALL by true level, min:

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
| --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E | 0.809 | 0.255 | 0.568 | 0.384 | 0.851 | 1.389 |
| BRPC B-E | 0.803 | 0.390 | 0.514 | 0.394 | 0.814 | 1.190 |
| BRPC C-E, as published | 0.760 | 0.256 | 0.556 | 0.286 | 0.938 | 1.299 |
| BRPC B-E, as published | 0.760 | 0.358 | 0.447 | 0.405 | 1.089 | 1.319 |
| Flat | 0.829 | 0.261 | 0.266 | 0.294 | 0.695 | 1.054 |
| Pooled | 0.829 | 0.258 | 0.267 | 0.294 | 0.695 | 1.054 |
| Entrance (theta-only adaptation) | 0.829 | 0.258 | 0.267 | 0.294 | 0.695 | 1.054 |
| Oracle | 0.829 | 0.258 | 0.267 | 0.294 | 0.695 | 1.054 |
| Pooled, hard | 0.829 | 0.262 | 0.280 | 0.308 | 0.702 | 1.052 |
| Entrance (theta-only adaptation), hard | 0.829 | 0.262 | 0.280 | 0.309 | 0.702 | 1.052 |
| Oracle, hard | 0.829 | 0.262 | 0.280 | 0.309 | 0.702 | 1.052 |
| POP | 0.817 | 0.123 | 0.235 | 0.280 | 0.725 | 1.049 |
| POP, no memory | 0.830 | 0.118 | 0.232 | 0.276 | 0.719 | 1.045 |

Matches of Entrance (theta-only adaptation) by the true level of the batch.  matched: share of the searches with an entrance within eps; wrong: weight on entrances of another level; top: share whose heaviest entrance is of another level; far: weighted distance in minutes.

FIRST:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 10 min | 10 | 1.00 | 1.000 | 1.000 | 5.000 |
| 15 min | 10 | 1.00 | 1.000 | 1.000 | 5.088 |
| 20 min | 11 | 1.00 | 1.000 | 1.000 | 5.086 |
| 25 min | 12 | 1.00 | 1.000 | 1.000 | 5.001 |
| 30 min | 12 | 1.00 | 1.000 | 1.000 | 5.059 |
| all | 55 | 1.00 | 1.000 | 1.000 | 5.046 |
| all but 30 min | 43 | 1.00 | 1.000 | 1.000 | 5.043 |

ALL:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 10 min | 19 | 1.00 | 0.794 | 0.789 | 3.972 |
| 15 min | 26 | 1.00 | 1.000 | 1.000 | 5.037 |
| 20 min | 24 | 1.00 | 0.765 | 0.750 | 3.865 |
| 25 min | 18 | 1.00 | 1.000 | 1.000 | 5.001 |
| 30 min | 18 | 1.00 | 1.000 | 1.000 | 5.040 |
| all | 105 | 1.00 | 0.909 | 0.905 | 4.571 |
| all but 30 min | 87 | 1.00 | 0.890 | 0.885 | 4.474 |

Restarts.  The recall arms restart with the full restarts of BRPC B-E; of POP a batch after the first with a chance of a change above one half counts.

| who | restarts a stream | true changes | met within two batches |
| --- | --- | --- | --- |
| BRPC C-E | 2.9 | 5.0 | 1.9 |
| BRPC B-E | 6.4 | 5.0 | 3.6 |
| BRPC C-E, as published | 4.1 | 5.0 | 3.1 |
| BRPC B-E, as published | 8.0 | 5.0 | 4.4 |
| POP | 6.0 | 5.0 | 5.0 |
| POP, no memory | 6.0 | 5.0 | 5.0 |
| BRPC B-E, full alone = the recall arms | 3.5 | 5.0 | 3.1 |

## Replay, 4 rows a batch: 24 streams

### Changes given

`x / y`: all batches / those not at 30 min.  FIRST leaves out the stream's start.

| arm | MAE EARLY | MAE ALL | MAE LATE | MAE FIRST | RMSE EARLY | RMSE ALL | RMSE LATE | RMSE FIRST |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E | 0.695 / 0.554 | 0.612 / 0.507 | 0.594 / 0.495 | 0.710 / 0.608 | 0.899 / 0.749 | 0.775 / 0.674 | 0.738 / 0.641 | 0.924 / 0.812 |
| BRPC B-E | 0.692 / 0.550 | 0.619 / 0.509 | 0.604 / 0.498 | 0.717 / 0.613 | 0.896 / 0.744 | 0.783 / 0.674 | 0.751 / 0.644 | 0.927 / 0.810 |
| Flat | 0.685 / 0.538 | 0.610 / 0.498 | 0.593 / 0.488 | 0.705 / 0.595 | 0.888 / 0.728 | 0.775 / 0.664 | 0.740 / 0.634 | 0.915 / 0.790 |
| Pooled | 0.618 / 0.506 | 0.596 / 0.490 | 0.583 / 0.481 | 0.706 / 0.594 | 0.780 / 0.664 | 0.749 / 0.646 | 0.722 / 0.619 | 0.916 / 0.789 |
| Entrance (theta-only adaptation) | 0.565 / 0.465 | 0.583 / 0.479 | 0.574 / 0.473 | 0.705 / 0.592 | 0.695 / 0.588 | 0.729 / 0.625 | 0.706 / 0.601 | 0.918 / 0.788 |
| Oracle | 0.560 / 0.460 | 0.583 / 0.479 | 0.574 / 0.473 | 0.705 / 0.592 | 0.686 / 0.576 | 0.728 / 0.623 | 0.706 / 0.601 | 0.918 / 0.788 |
| Pooled, hard | 0.552 / 0.456 | 0.581 / 0.477 | 0.572 / 0.470 | 0.741 / 0.598 | 0.686 / 0.585 | 0.729 / 0.622 | 0.702 / 0.596 | 0.986 / 0.799 |
| Entrance (theta-only adaptation), hard | 0.540 / 0.445 | 0.582 / 0.477 | 0.571 / 0.469 | 0.816 / 0.646 | 0.661 / 0.555 | 0.731 / 0.620 | 0.701 / 0.595 | 1.103 / 0.866 |
| Oracle, hard | 0.533 / 0.436 | 0.581 / 0.476 | 0.571 / 0.469 | 0.816 / 0.646 | 0.645 / 0.535 | 0.729 / 0.617 | 0.701 / 0.595 | 1.103 / 0.866 |
| POP | 0.553 / 0.444 | 0.541 / 0.431 | 0.514 / 0.406 | 0.728 / 0.593 | 0.688 / 0.564 | 0.673 / 0.548 | 0.619 / 0.486 | 0.942 / 0.771 |
| POP, no memory | 0.692 / 0.520 | 0.584 / 0.467 | 0.557 / 0.449 | 0.710 / 0.580 | 0.916 / 0.708 | 0.751 / 0.625 | 0.697 / 0.580 | 0.927 / 0.766 |

Entrance (theta-only adaptation) over each arm, MAE, geometric mean over streams with a 95 % interval over redraws of the same rows:

| over | EARLY | EARLY < 30 | ALL | ALL < 30 |
| --- | --- | --- | --- | --- |
| BRPC C-E | 0.812 [0.788, 0.836] | 0.838 [0.803, 0.874] | 0.953 [0.941, 0.965] | 0.947 [0.930, 0.963] |
| BRPC B-E | 0.815 [0.791, 0.841] | 0.844 [0.807, 0.882] | 0.942 [0.931, 0.954] | 0.942 [0.927, 0.959] |
| Flat | 0.825 [0.806, 0.845] | 0.864 [0.835, 0.894] | 0.956 [0.950, 0.962] | 0.962 [0.953, 0.970] |
| Pooled | 0.915 [0.901, 0.930] | 0.921 [0.900, 0.942] | 0.980 [0.976, 0.984] | 0.979 [0.973, 0.984] |
| Oracle | 1.007 [1.000, 1.014] | 1.010 [1.000, 1.020] | 1.001 [1.000, 1.002] | 1.001 [1.000, 1.003] |
| Pooled, hard | 1.024 [1.005, 1.043] | 1.021 [0.995, 1.048] | 1.003 [1.000, 1.007] | 1.005 [1.001, 1.010] |
| Entrance (theta-only adaptation), hard | 1.046 [1.030, 1.061] | 1.047 [1.024, 1.071] | 1.002 [0.998, 1.006] | 1.006 [1.001, 1.011] |
| Oracle, hard | 1.057 [1.036, 1.079] | 1.064 [1.033, 1.096] | 1.004 [0.999, 1.009] | 1.008 [1.002, 1.015] |
| POP | 1.021 [0.978, 1.066] | 1.048 [0.986, 1.114] | 1.079 [1.060, 1.099] | 1.114 [1.084, 1.145] |
| POP, no memory | 0.816 [0.795, 0.837] | 0.895 [0.864, 0.927] | 1.000 [0.979, 1.022] | 1.030 [0.998, 1.063] |

The same over BRPC beside Flat, which has no history.  Where Flat / BRPC is about as small, the gap is not recall.

| over | Entrance (theta-only adaptation) / BRPC, EARLY | Flat / BRPC, EARLY | Entrance (theta-only adaptation) / BRPC, ALL | Flat / BRPC, ALL |
| --- | --- | --- | --- | --- |
| BRPC C-E | 0.812 [0.788, 0.836] | 0.984 [0.966, 1.003] | 0.953 [0.941, 0.965] | 0.997 [0.986, 1.008] |
| BRPC B-E | 0.815 [0.791, 0.841] | 0.988 [0.969, 1.009] | 0.942 [0.931, 0.954] | 0.986 [0.976, 0.996] |

MAE EARLY by true level, min:

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
| --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E | 1.115 | 0.497 | 0.299 | 0.246 | 0.612 | 1.398 |
| BRPC B-E | 1.110 | 0.492 | 0.303 | 0.251 | 0.593 | 1.400 |
| Flat | 1.049 | 0.493 | 0.297 | 0.247 | 0.605 | 1.415 |
| Pooled | 0.901 | 0.450 | 0.277 | 0.256 | 0.645 | 1.179 |
| Entrance (theta-only adaptation) | 0.720 | 0.402 | 0.269 | 0.268 | 0.666 | 1.063 |
| Oracle | 0.717 | 0.379 | 0.269 | 0.269 | 0.666 | 1.063 |
| Pooled, hard | 0.657 | 0.413 | 0.269 | 0.267 | 0.676 | 1.030 |
| Entrance (theta-only adaptation), hard | 0.628 | 0.379 | 0.268 | 0.272 | 0.674 | 1.019 |
| Oracle, hard | 0.624 | 0.342 | 0.268 | 0.272 | 0.674 | 1.019 |
| POP | 0.684 | 0.289 | 0.269 | 0.283 | 0.694 | 1.098 |
| POP, no memory | 1.011 | 0.475 | 0.300 | 0.235 | 0.580 | 1.552 |

Matches of Entrance (theta-only adaptation) by the true level of the batch.  matched: share of the searches with an entrance within eps; wrong: weight on entrances of another level; top: share whose heaviest entrance is of another level; far: weighted distance in minutes.

EARLY:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 144 | 1.00 | 0.032 | 0.007 | 0.191 |
| 10 min | 144 | 1.00 | 0.068 | 0.028 | 0.341 |
| 15 min | 144 | 1.00 | 0.034 | 0.007 | 0.185 |
| 20 min | 144 | 1.00 | 0.091 | 0.000 | 0.461 |
| 25 min | 144 | 1.00 | 0.226 | 0.000 | 1.129 |
| 30 min | 144 | 1.00 | 0.174 | 0.000 | 0.883 |
| all | 864 | 1.00 | 0.104 | 0.007 | 0.532 |
| all but 30 min | 720 | 1.00 | 0.090 | 0.008 | 0.461 |

FIRST:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 44 | 1.00 | 1.000 | 1.000 | 10.927 |
| 10 min | 42 | 0.95 | 1.000 | 1.000 | 6.003 |
| 15 min | 42 | 1.00 | 1.000 | 1.000 | 7.175 |
| 20 min | 38 | 1.00 | 1.000 | 1.000 | 5.944 |
| 25 min | 40 | 1.00 | 1.000 | 1.000 | 6.092 |
| 30 min | 34 | 0.94 | 1.000 | 1.000 | 7.877 |
| all | 240 | 0.98 | 1.000 | 1.000 | 7.389 |
| all but 30 min | 206 | 0.99 | 1.000 | 1.000 | 7.312 |

ALL:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 282 | 1.00 | 0.250 | 0.238 | 2.644 |
| 10 min | 279 | 0.99 | 0.254 | 0.232 | 1.490 |
| 15 min | 279 | 1.00 | 0.244 | 0.229 | 1.713 |
| 20 min | 273 | 1.00 | 0.260 | 0.209 | 1.493 |
| 25 min | 276 | 1.00 | 0.366 | 0.217 | 2.059 |
| 30 min | 267 | 0.99 | 0.302 | 0.182 | 2.036 |
| all | 1656 | 1.00 | 0.279 | 0.218 | 1.908 |
| all but 30 min | 1389 | 1.00 | 0.275 | 0.225 | 1.884 |

### Changes detected

`x / y`: all batches / those not at 30 min.  FIRST leaves out the stream's start.  +: the prior of `as published` ends at 21 min, so it cannot hold 25 min either and its second figure still has those batches.

A restart inside a level, after a false alarm, makes entrances of the same level; ALL and LATE therefore contain what recall repairs of false alarms, beside what it brings at true returns.

(x) Outside the paper's setting, not a comparison: the paper has 20 rows a batch and levels in order, this stream 4 rows and levels at random, where its detector is often late.  The gap to the recall arms is the estimator's 2 % jump, not recall: Flat has it too.

| arm | MAE EARLY | MAE ALL | MAE LATE | MAE FIRST | RMSE EARLY | RMSE ALL | RMSE LATE | RMSE FIRST |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E (x) | 1.808 / 1.510 | 0.881 / 0.741 | 0.689 / 0.575 | 1.802 / 1.546 | 4.125 / 3.232 | 2.102 / 1.791 | 1.204 / 0.973 | 3.014 / 2.528 |
| BRPC B-E (x) | 3.460 / 2.911 | 1.041 / 0.871 | 0.621 / 0.511 | 2.462 / 2.183 | 6.943 / 5.979 | 2.777 / 2.408 | 0.796 / 0.676 | 4.407 / 3.856 |
| BRPC C-E, as published (x) | 4.259 / 2.947+ | 1.846 / 1.140+ | 1.497 / 0.865+ | 3.148 / 2.081+ | 7.402 / 5.672+ | 4.241 / 2.887+ | 3.404 / 1.944+ | 4.976 / 3.252+ |
| BRPC B-E, as published (x) | 4.940 / 3.810+ | 1.880 / 1.103+ | 1.307 / 0.623+ | 3.841 / 3.049+ | 8.050 / 6.749+ | 3.882 / 2.770+ | 2.421 / 0.959+ | 6.154 / 5.064+ |
| Flat | 0.832 / 0.660 | 0.639 / 0.519 | 0.601 / 0.492 | 0.833 / 0.663 | 1.173 / 0.945 | 0.845 / 0.711 | 0.754 / 0.641 | 1.145 / 0.910 |
| Pooled | 0.786 / 0.635 | 0.626 / 0.511 | 0.590 / 0.484 | 0.834 / 0.663 | 1.118 / 0.910 | 0.825 / 0.696 | 0.734 / 0.624 | 1.148 / 0.913 |
| Entrance (theta-only adaptation) | 0.753 / 0.610 | 0.616 / 0.502 | 0.580 / 0.475 | 0.835 / 0.662 | 1.081 / 0.877 | 0.810 / 0.681 | 0.717 / 0.605 | 1.150 / 0.911 |
| Oracle | 0.752 / 0.610 | 0.616 / 0.502 | 0.580 / 0.475 | 0.835 / 0.662 | 1.081 / 0.876 | 0.810 / 0.681 | 0.717 / 0.605 | 1.150 / 0.911 |
| Pooled, hard | 0.745 / 0.606 | 0.615 / 0.501 | 0.577 / 0.472 | 0.875 / 0.681 | 1.076 / 0.879 | 0.811 / 0.679 | 0.712 / 0.599 | 1.213 / 0.939 |
| Entrance (theta-only adaptation), hard | 0.740 / 0.601 | 0.616 / 0.500 | 0.576 / 0.471 | 0.935 / 0.710 | 1.066 / 0.864 | 0.814 / 0.677 | 0.710 / 0.597 | 1.306 / 0.979 |
| Oracle, hard | 0.740 / 0.600 | 0.616 / 0.500 | 0.576 / 0.471 | 0.935 / 0.710 | 1.066 / 0.863 | 0.814 / 0.677 | 0.710 / 0.597 | 1.306 / 0.979 |
| POP | 0.573 / 0.460 | 0.560 / 0.453 | 0.536 / 0.433 | 0.745 / 0.602 | 0.722 / 0.594 | 0.704 / 0.590 | 0.657 / 0.541 | 0.965 / 0.781 |
| POP, no memory | 0.701 / 0.522 | 0.604 / 0.489 | 0.583 / 0.479 | 0.714 / 0.576 | 0.936 / 0.713 | 0.778 / 0.658 | 0.734 / 0.630 | 0.938 / 0.766 |

Entrance (theta-only adaptation) over each arm, MAE, geometric mean over streams with a 95 % interval over redraws of the same rows:

| over | EARLY | EARLY < 30 | ALL | ALL < 30 |
| --- | --- | --- | --- | --- |
| BRPC C-E (x) | 0.471 [0.376, 0.592] | 0.506 [0.367, 0.698] | 0.716 [0.652, 0.786] | 0.697 [0.625, 0.779] |
| BRPC B-E (x) | 0.226 [0.193, 0.265] | 0.217 [0.183, 0.257] | 0.596 [0.564, 0.630] | 0.582 [0.547, 0.619] |
| BRPC C-E, as published (x) | 0.180 [0.158, 0.204] | 0.217 [0.177, 0.266] | 0.338 [0.312, 0.367] | 0.451 [0.404, 0.503] |
| BRPC B-E, as published (x) | 0.159 [0.138, 0.184] | 0.172 [0.144, 0.206] | 0.333 [0.306, 0.362] | 0.467 [0.422, 0.517] |
| Flat | 0.905 [0.891, 0.920] | 0.924 [0.902, 0.946] | 0.964 [0.957, 0.972] | 0.968 [0.958, 0.978] |
| Pooled | 0.959 [0.948, 0.969] | 0.961 [0.944, 0.978] | 0.984 [0.980, 0.988] | 0.983 [0.977, 0.989] |
| Oracle | 1.001 [0.999, 1.003] | 1.002 [0.999, 1.005] | 1.000 [1.000, 1.001] | 1.000 [1.000, 1.001] |
| Pooled, hard | 1.010 [0.997, 1.023] | 1.005 [0.984, 1.027] | 1.001 [0.997, 1.005] | 1.003 [0.997, 1.008] |
| Entrance (theta-only adaptation), hard | 1.017 [1.008, 1.027] | 1.015 [1.001, 1.029] | 1.000 [0.996, 1.004] | 1.004 [0.999, 1.009] |
| Oracle, hard | 1.018 [1.007, 1.029] | 1.016 [1.001, 1.032] | 1.000 [0.996, 1.004] | 1.004 [0.999, 1.009] |
| POP | 1.309 [1.247, 1.375] | 1.319 [1.228, 1.417] | 1.101 [1.080, 1.121] | 1.111 [1.083, 1.140] |
| POP, no memory | 1.071 [1.021, 1.124] | 1.165 [1.084, 1.252] | 1.020 [1.003, 1.037] | 1.029 [1.007, 1.050] |

The same over BRPC beside Flat, which has no history.  Where Flat / BRPC is about as small, the gap is not recall: here it is the 2 % of particles that start anew in every batch.

| over | Entrance (theta-only adaptation) / BRPC, EARLY | Flat / BRPC, EARLY | Entrance (theta-only adaptation) / BRPC, ALL | Flat / BRPC, ALL |
| --- | --- | --- | --- | --- |
| BRPC C-E (x) | 0.471 [0.376, 0.592] | 0.521 [0.413, 0.657] | 0.716 [0.652, 0.786] | 0.742 [0.675, 0.816] |
| BRPC B-E (x) | 0.226 [0.193, 0.265] | 0.250 [0.214, 0.292] | 0.596 [0.564, 0.630] | 0.618 [0.587, 0.651] |
| BRPC C-E, as published (x) | 0.180 [0.158, 0.204] | 0.199 [0.175, 0.225] | 0.338 [0.312, 0.367] | 0.351 [0.324, 0.380] |
| BRPC B-E, as published (x) | 0.159 [0.138, 0.184] | 0.176 [0.153, 0.203] | 0.333 [0.306, 0.362] | 0.345 [0.319, 0.375] |

MAE EARLY by true level, min:

| arm | 5 | 10 | 15 | 20 | 25 | 30 |
| --- | --- | --- | --- | --- | --- | --- |
| BRPC C-E (x) | 1.371 | 0.506 | 0.724 | 1.432 | 3.517 | 3.300 |
| BRPC B-E (x) | 4.620 | 1.671 | 1.046 | 2.481 | 4.739 | 6.201 |
| BRPC C-E, as published (x) | 2.494 | 1.485 | 1.685 | 2.682 | 6.387 | 10.823 |
| BRPC B-E, as published (x) | 5.678 | 1.816 | 1.500 | 2.717 | 7.339 | 10.591 |
| Flat | 1.109 | 0.620 | 0.394 | 0.377 | 0.800 | 1.691 |
| Pooled | 1.013 | 0.575 | 0.379 | 0.383 | 0.824 | 1.542 |
| Entrance (theta-only adaptation) | 0.906 | 0.527 | 0.375 | 0.394 | 0.850 | 1.466 |
| Oracle | 0.905 | 0.523 | 0.374 | 0.395 | 0.851 | 1.467 |
| Pooled, hard | 0.888 | 0.524 | 0.373 | 0.397 | 0.849 | 1.443 |
| Entrance (theta-only adaptation), hard | 0.875 | 0.498 | 0.374 | 0.398 | 0.859 | 1.437 |
| Oracle, hard | 0.875 | 0.495 | 0.373 | 0.398 | 0.860 | 1.437 |
| POP | 0.757 | 0.339 | 0.270 | 0.282 | 0.655 | 1.138 |
| POP, no memory | 1.017 | 0.486 | 0.304 | 0.238 | 0.566 | 1.595 |

Matches of Entrance (theta-only adaptation) by the true level of the batch.  matched: share of the searches with an entrance within eps; wrong: weight on entrances of another level; top: share whose heaviest entrance is of another level; far: weighted distance in minutes.

EARLY:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 101 | 1.00 | 0.036 | 0.010 | 0.199 |
| 10 min | 117 | 1.00 | 0.051 | 0.009 | 0.254 |
| 15 min | 108 | 1.00 | 0.039 | 0.009 | 0.209 |
| 20 min | 93 | 1.00 | 0.119 | 0.011 | 0.687 |
| 25 min | 70 | 1.00 | 0.256 | 0.000 | 1.283 |
| 30 min | 96 | 1.00 | 0.194 | 0.031 | 1.454 |
| all | 585 | 1.00 | 0.105 | 0.012 | 0.625 |
| all but 30 min | 489 | 1.00 | 0.087 | 0.008 | 0.462 |

FIRST:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 28 | 1.00 | 1.000 | 1.000 | 13.938 |
| 10 min | 40 | 0.95 | 1.000 | 1.000 | 6.056 |
| 15 min | 31 | 1.00 | 1.000 | 1.000 | 7.779 |
| 20 min | 29 | 1.00 | 1.000 | 1.000 | 6.348 |
| 25 min | 21 | 1.00 | 1.000 | 1.000 | 6.128 |
| 30 min | 25 | 0.96 | 1.000 | 1.000 | 8.622 |
| all | 174 | 0.98 | 1.000 | 1.000 | 8.077 |
| all but 30 min | 149 | 0.99 | 1.000 | 1.000 | 7.989 |

ALL:

| level | searches | matched | wrong | top | far |
| --- | --- | --- | --- | --- | --- |
| 5 min | 261 | 1.00 | 0.223 | 0.211 | 2.653 |
| 10 min | 278 | 0.99 | 0.248 | 0.222 | 1.458 |
| 15 min | 237 | 1.00 | 0.236 | 0.219 | 1.764 |
| 20 min | 247 | 1.00 | 0.283 | 0.231 | 1.672 |
| 25 min | 264 | 1.00 | 0.347 | 0.182 | 1.876 |
| 30 min | 252 | 0.99 | 0.319 | 0.196 | 2.390 |
| all | 1539 | 1.00 | 0.276 | 0.210 | 1.967 |
| all but 30 min | 1287 | 1.00 | 0.268 | 0.213 | 1.885 |

EARLY by what the detector of BRPC B-E did in the first two batches of a return, MAE, every return with equal weight.  immediate full: a full restart in the first; one batch late: in the second; delta-only: the first alarm resets the discrepancy and keeps theta, which restarts no recall arm; neither batch: no alarm.  The last row is the EARLY of the table above.  A late or missing restart is part of BRPC and stays in its score; the rows show where its error comes from, and that Flat, without any history, has little of it.

| first alarm | returns | B-E | B-E, given | Flat | Entrance (theta-only adaptation) | POP |
| --- | --- | --- | --- | --- | --- | --- |
| immediate full | 236 | 0.644 | 0.644 | 0.632 | 0.518 | 0.527 |
| one batch late | 108 | 6.720 | 0.754 | 0.993 | 0.931 | 0.619 |
| delta-only | 23 | 16.358 | 0.809 | 1.100 | 1.100 | 0.690 |
| neither batch | 65 | 3.701 | 0.720 | 1.193 | 1.189 | 0.622 |
| all returns | 432 | 3.460 | 0.692 | 0.832 | 0.753 | 0.573 |

Restarts.  The recall arms restart with the full restarts of BRPC B-E; of POP a batch after the first with a chance of a change above one half counts.

| who | restarts a stream | true changes | met within two batches |
| --- | --- | --- | --- |
| BRPC C-E | 27.0 | 23.0 | 20.3 |
| BRPC B-E | 24.2 | 23.0 | 19.6 |
| BRPC C-E, as published | 33.1 | 23.0 | 17.8 |
| BRPC B-E, as published | 40.3 | 23.0 | 18.5 |
| POP | 26.2 | 23.0 | 22.9 |
| POP, no memory | 26.0 | 23.0 | 22.9 |
| BRPC B-E, full alone = the recall arms | 21.4 | 23.0 | 18.4 |

