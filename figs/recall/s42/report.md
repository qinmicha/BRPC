**THE ORDINARY SWITCHING MODEL IS BETTER THAN OUR FILTER**  `mix` / SW at 10/14: A WORSE, B WORSE; below 0.95 with both intervals, against the chosen setting and the better `hdp` one, in neither family.  Against `hdp`: A WORSE.  Where nothing returns a loss of 10 % against `reset` is excluded in A, B.  For exact returns of constant regimes, and with a setting chosen per cell, the paper's method should then become the switching model or a mixture of both; see A10n for near returns.

# v5.42: our filter against an ordinary recurrent switching model

Specification: docs/notes/v542_spec.md.  Commit 0331aac83ab3, key 2fe5d94cfb3f.  224 test streams, 25.9 processor hours for them.  Synthetic streams, theta alone.

## Part A: `mix learned` against the switching filter SW

| ALL, ordinary; large runs | A10 | A4 | A0 | B10 | B4 | B0 | A10n |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 1.104 [1.072, 1.136]; 1.054 [1.029, 1.079] WORSE | 1.069 [1.046, 1.093]; 1.057 [1.038, 1.077] WORSE | 1.084 [1.066, 1.103]; 1.065 [1.049, 1.082] WORSE | 1.054 [1.025, 1.084]; 1.042 [1.010, 1.075] WORSE | 1.045 [1.030, 1.061]; 1.024 [1.007, 1.041] WORSE | 1.070 [1.055, 1.085]; 1.050 [1.035, 1.066] WORSE | 1.107 [1.070, 1.145]; 1.050 [1.024, 1.076] WORSE |
| `mix learned` / `SW hdp` | 1.093 [1.058, 1.128]; 1.051 [1.027, 1.075] WORSE | - | - | - | - | - | - |
| `mix learned` / `reset learned` | 0.779 [0.745, 0.814]; 0.762 [0.731, 0.794] BETTER | 0.967 [0.946, 0.990]; 0.973 [0.948, 0.999] BETTER | 1.055 [1.038, 1.072]; 1.044 [1.025, 1.063] WORSE | 0.663 [0.635, 0.692]; 0.658 [0.630, 0.687] BETTER | 0.923 [0.904, 0.943]; 0.914 [0.892, 0.936] BETTER | 1.047 [1.031, 1.063]; 1.036 [1.020, 1.053] WORSE | 0.810 [0.778, 0.843]; 0.775 [0.744, 0.807] BETTER |
| `mix learned` / `pool learned` | 0.857 [0.828, 0.887]; 0.845 [0.820, 0.870] BETTER | 0.970 [0.956, 0.983]; 0.973 [0.954, 0.992] BETTER | 1.034 [1.021, 1.046]; 1.022 [1.010, 1.035] WORSE | 0.745 [0.721, 0.771]; 0.740 [0.717, 0.763] BETTER | 0.933 [0.913, 0.953]; 0.924 [0.904, 0.945] BETTER | 1.012 [1.000, 1.025]; 1.009 [0.997, 1.021] UNDECIDED | 0.894 [0.868, 0.922]; 0.863 [0.838, 0.888] BETTER |
| `SW` / `reset learned` | 0.706 [0.678, 0.735]; 0.723 [0.694, 0.754] BETTER | 0.905 [0.885, 0.926]; 0.920 [0.903, 0.938] BETTER | 0.973 [0.959, 0.987]; 0.980 [0.965, 0.995] BETTER | 0.629 [0.604, 0.655]; 0.631 [0.605, 0.659] BETTER | 0.883 [0.865, 0.901]; 0.893 [0.873, 0.913] BETTER | 0.978 [0.967, 0.989]; 0.987 [0.976, 0.997] BETTER | 0.732 [0.704, 0.761]; 0.738 [0.709, 0.769] BETTER |
| `SW` / `pool learned` | 0.776 [0.747, 0.807]; 0.802 [0.771, 0.834] BETTER | 0.907 [0.887, 0.927]; 0.920 [0.904, 0.937] BETTER | 0.953 [0.938, 0.969]; 0.960 [0.944, 0.975] BETTER | 0.707 [0.680, 0.735]; 0.710 [0.681, 0.740] BETTER | 0.892 [0.869, 0.916]; 0.903 [0.880, 0.926] BETTER | 0.946 [0.929, 0.963]; 0.961 [0.947, 0.974] BETTER | 0.808 [0.780, 0.837]; 0.822 [0.793, 0.851] BETTER |
| `SW` / `SW hdp` | 0.990 [0.978, 1.002]; 0.997 [0.986, 1.009] UNDECIDED | - | - | - | - | - | - |

All scores and cells, single unadjusted intervals: `mix` WORSE at 18, BETTER at 1 of 24 places, 4 WITHHELD, 0 without an interval.  Worse: A10 RET 1.14; A10 LATE 1.36; A10 ALL 1.10; A4 RET 1.10; A4 LATE 1.47; A4 FIRST 1.02; A4 ALL 1.07; A0 FIRST 1.04; A0 ALL 1.08; B10 LATE 1.16; B10 FIRST 1.03; B10 ALL 1.05; B4 FIRST 1.03; B4 ALL 1.05; B0 FIRST 1.05; B0 ALL 1.07; A10n RET 1.12; A10n ALL 1.11.  Better: B4 RET 0.85.  Withheld: A10 FIRST 1.03; B4 LATE 1.12; A10n LATE 1.25; A10n FIRST 1.03.

The rule is about ALL at 10/14 with exact returns in both families, by ordinary and large runs, and about the cost where nothing returns; everything else is nominal.  Exact returns favour SW, which measures a level with all rows of all its visits, and so does a theta that never moves inside a regime: our filter also allows it to drift.  A10n has near returns, where SW's assumption is wrong; it does not enter the rule.  SW's setting was chosen per cell on other streams, our filter's is one for all cells.  `SW hdp`, where it is there: the better infinite-HMM setting, because the chosen one is not of that kind; our claim needs both, SW's own win is judged on the chosen one.  Processor times are approximately matched, see the ratios below.

### A10: family A, 10/14 returns, 32 streams, SW `half shared`, SW hdp `hdp shared`

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` | 0.533; 0.510 | 0.201; 0.175 | 0.734; 0.729 | 0.381; 0.362 |
| `reset learned` | 0.730; 0.724 | 0.396; 0.377 | 0.712; 0.701 | 0.484; 0.470 |
| `pool learned` | 0.670; 0.663 | 0.316; 0.290 | 0.729; 0.720 | 0.442; 0.426 |
| `SW` | 0.472; 0.472 | 0.148; 0.152 | 0.714; 0.717 | 0.344; 0.343 |
| `SW hdp` | 0.472; 0.469 | 0.158; 0.149 | 0.720; 0.728 | 0.348; 0.344 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 1.138 [1.097, 1.180]; 1.089 [1.045, 1.135] WORSE | 1.360 [1.218, 1.517]; 1.140 [1.048, 1.240] WORSE | 1.028 [1.005, 1.051]; 1.013 [0.993, 1.034] WITHHELD | 1.104 [1.072, 1.136]; 1.054 [1.029, 1.079] WORSE |
| `mix learned` / `reset learned` | 0.715 [0.676, 0.757]; 0.690 [0.651, 0.731] BETTER | 0.472 [0.413, 0.539]; 0.430 [0.375, 0.492] BETTER | 1.030 [1.000, 1.060]; 1.038 [1.002, 1.075] WITHHELD | 0.779 [0.745, 0.814]; 0.762 [0.731, 0.794] BETTER |
| `mix learned` / `pool learned` | 0.784 [0.741, 0.829]; 0.758 [0.720, 0.797] BETTER | 0.599 [0.535, 0.672]; 0.566 [0.505, 0.634] BETTER | 1.007 [0.991, 1.024]; 1.011 [0.992, 1.031] UNDECIDED | 0.857 [0.828, 0.887]; 0.845 [0.820, 0.870] BETTER |
| `SW` / `reset learned` | 0.629 [0.585, 0.676]; 0.634 [0.587, 0.684] BETTER | 0.347 [0.305, 0.394]; 0.377 [0.328, 0.433] BETTER | 1.002 [0.972, 1.032]; 1.025 [0.998, 1.052] UNDECIDED | 0.706 [0.678, 0.735]; 0.723 [0.694, 0.754] BETTER |
| `SW` / `pool learned` | 0.689 [0.639, 0.742]; 0.696 [0.646, 0.750] BETTER | 0.441 [0.393, 0.495]; 0.496 [0.433, 0.569] BETTER | 0.980 [0.954, 1.006]; 0.998 [0.975, 1.022] UNDECIDED | 0.776 [0.747, 0.807]; 0.802 [0.771, 0.834] BETTER |
| `mix learned` / `SW hdp` | 1.136 [1.094, 1.180]; 1.097 [1.047, 1.149] WORSE | 1.299 [1.153, 1.463]; 1.181 [1.083, 1.287] WORSE | 1.020 [0.994, 1.046]; 0.998 [0.977, 1.020] UNDECIDED | 1.093 [1.058, 1.128]; 1.051 [1.027, 1.075] WORSE |
| `SW` / `SW hdp` | 0.999 [0.982, 1.016]; 1.007 [0.990, 1.025] UNDECIDED | 0.955 [0.903, 1.010]; 1.036 [0.978, 1.097] UNDECIDED | 0.992 [0.982, 1.003]; 0.985 [0.976, 0.994] WITHHELD | 0.990 [0.978, 1.002]; 0.997 [0.986, 1.009] UNDECIDED |

### A4: family A, 4/14 returns, 32 streams, SW `half shared`

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` | 0.531; 0.516 | 0.209; 0.187 | 0.754; 0.754 | 0.468; 0.458 |
| `reset learned` | 0.696; 0.684 | 0.373; 0.343 | 0.729; 0.724 | 0.484; 0.471 |
| `pool learned` | 0.653; 0.642 | 0.313; 0.280 | 0.741; 0.739 | 0.483; 0.471 |
| `SW` | 0.490; 0.491 | 0.145; 0.143 | 0.741; 0.741 | 0.437; 0.433 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 1.100 [1.028, 1.178]; 1.060 [1.003, 1.121] WORSE | 1.468 [1.253, 1.719]; 1.298 [1.155, 1.460] WORSE | 1.017 [1.001, 1.033]; 1.017 [1.006, 1.028] WORSE | 1.069 [1.046, 1.093]; 1.057 [1.038, 1.077] WORSE |
| `mix learned` / `reset learned` | 0.741 [0.688, 0.798]; 0.723 [0.659, 0.795] BETTER | 0.518 [0.431, 0.623]; 0.496 [0.426, 0.578] BETTER | 1.033 [1.016, 1.052]; 1.041 [1.020, 1.062] WORSE | 0.967 [0.946, 0.990]; 0.973 [0.948, 0.999] BETTER |
| `mix learned` / `pool learned` | 0.793 [0.745, 0.844]; 0.776 [0.720, 0.835] BETTER | 0.628 [0.549, 0.718]; 0.619 [0.542, 0.707] BETTER | 1.017 [1.004, 1.031]; 1.020 [1.009, 1.031] WORSE | 0.970 [0.956, 0.983]; 0.973 [0.954, 0.992] BETTER |
| `SW` / `reset learned` | 0.673 [0.611, 0.742]; 0.682 [0.617, 0.755] BETTER | 0.353 [0.298, 0.418]; 0.382 [0.327, 0.447] BETTER | 1.016 [0.997, 1.036]; 1.024 [1.004, 1.044] WITHHELD | 0.905 [0.885, 0.926]; 0.920 [0.903, 0.938] BETTER |
| `SW` / `pool learned` | 0.721 [0.657, 0.791]; 0.732 [0.665, 0.805] BETTER | 0.428 [0.370, 0.494]; 0.477 [0.412, 0.552] BETTER | 1.000 [0.982, 1.019]; 1.003 [0.989, 1.018] UNDECIDED | 0.907 [0.887, 0.927]; 0.920 [0.904, 0.937] BETTER |

### A0: family A, 0/14 returns, 32 streams, SW `hdp shared`

| arm | FIRST | ALL |
| --- | --- | --- |
| `mix learned` | 0.742; 0.740 | 0.506; 0.490 |
| `reset learned` | 0.719; 0.712 | 0.480; 0.469 |
| `pool learned` | 0.726; 0.722 | 0.489; 0.479 |
| `SW` | 0.713; 0.713 | 0.466; 0.459 |

| ratio | FIRST | ALL |
| --- | --- | --- |
| `mix learned` / `SW` | 1.040 [1.027, 1.054]; 1.037 [1.025, 1.048] WORSE | 1.084 [1.066, 1.103]; 1.065 [1.049, 1.082] WORSE |
| `mix learned` / `reset learned` | 1.032 [1.017, 1.047]; 1.038 [1.023, 1.052] WORSE | 1.055 [1.038, 1.072]; 1.044 [1.025, 1.063] WORSE |
| `mix learned` / `pool learned` | 1.023 [1.012, 1.034]; 1.024 [1.013, 1.034] WORSE | 1.034 [1.021, 1.046]; 1.022 [1.010, 1.035] WORSE |
| `SW` / `reset learned` | 0.992 [0.983, 1.001]; 1.001 [0.991, 1.012] UNDECIDED | 0.973 [0.959, 0.987]; 0.980 [0.965, 0.995] BETTER |
| `SW` / `pool learned` | 0.983 [0.973, 0.994]; 0.987 [0.977, 0.998] BETTER | 0.953 [0.938, 0.969]; 0.960 [0.944, 0.975] BETTER |

### B10: family B, 10/14 returns, 32 streams, SW `hdp own`

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` | 0.163; 0.164 | 0.082; 0.079 | 0.490; 0.487 | 0.173; 0.171 |
| `reset learned` | 0.486; 0.490 | 0.153; 0.150 | 0.474; 0.467 | 0.257; 0.255 |
| `pool learned` | 0.385; 0.390 | 0.137; 0.136 | 0.493; 0.486 | 0.230; 0.229 |
| `SW` | 0.160; 0.160 | 0.071; 0.071 | 0.473; 0.470 | 0.163; 0.164 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 1.057 [0.936, 1.193]; 1.060 [0.938, 1.198] UNDECIDED | 1.156 [1.092, 1.223]; 1.113 [1.046, 1.183] WORSE | 1.035 [1.002, 1.068]; 1.037 [1.002, 1.074] WORSE | 1.054 [1.025, 1.084]; 1.042 [1.010, 1.075] WORSE |
| `mix learned` / `reset learned` | 0.303 [0.260, 0.352]; 0.300 [0.256, 0.352] BETTER | 0.515 [0.475, 0.558]; 0.505 [0.466, 0.547] BETTER | 1.032 [1.001, 1.064]; 1.045 [1.011, 1.081] WORSE | 0.663 [0.635, 0.692]; 0.658 [0.630, 0.687] BETTER |
| `mix learned` / `pool learned` | 0.385 [0.339, 0.437]; 0.381 [0.334, 0.436] BETTER | 0.578 [0.540, 0.618]; 0.559 [0.522, 0.598] BETTER | 0.993 [0.974, 1.013]; 1.005 [0.981, 1.030] UNDECIDED | 0.745 [0.721, 0.771]; 0.740 [0.717, 0.763] BETTER |
| `SW` / `reset learned` | 0.286 [0.239, 0.343]; 0.283 [0.235, 0.341] BETTER | 0.446 [0.407, 0.488]; 0.454 [0.415, 0.496] BETTER | 0.998 [0.981, 1.015]; 1.008 [0.993, 1.022] UNDECIDED | 0.629 [0.604, 0.655]; 0.631 [0.605, 0.659] BETTER |
| `SW` / `pool learned` | 0.364 [0.308, 0.431]; 0.360 [0.303, 0.428] BETTER | 0.500 [0.457, 0.547]; 0.502 [0.459, 0.550] BETTER | 0.960 [0.927, 0.994]; 0.969 [0.938, 1.002] WITHHELD | 0.707 [0.680, 0.735]; 0.710 [0.681, 0.740] BETTER |

### B4: family B, 4/14 returns, 32 streams, SW `hdp own`

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` | 0.159; 0.160 | 0.087; 0.082 | 0.503; 0.499 | 0.235; 0.230 |
| `reset learned` | 0.458; 0.453 | 0.139; 0.138 | 0.486; 0.483 | 0.254; 0.251 |
| `pool learned` | 0.381; 0.376 | 0.128; 0.130 | 0.499; 0.497 | 0.251; 0.248 |
| `SW` | 0.190; 0.192 | 0.076; 0.077 | 0.490; 0.488 | 0.224; 0.224 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 0.850 [0.767, 0.942]; 0.857 [0.777, 0.946] BETTER | 1.121 [1.046, 1.201]; 1.056 [0.989, 1.127] WITHHELD | 1.027 [1.010, 1.043]; 1.022 [1.004, 1.041] WORSE | 1.045 [1.030, 1.061]; 1.024 [1.007, 1.041] WORSE |
| `mix learned` / `reset learned` | 0.304 [0.255, 0.363]; 0.313 [0.263, 0.373] BETTER | 0.595 [0.531, 0.667]; 0.568 [0.511, 0.632] BETTER | 1.035 [1.017, 1.053]; 1.033 [1.014, 1.054] WORSE | 0.923 [0.904, 0.943]; 0.914 [0.892, 0.936] BETTER |
| `mix learned` / `pool learned` | 0.370 [0.312, 0.439]; 0.381 [0.322, 0.451] BETTER | 0.646 [0.588, 0.710]; 0.603 [0.552, 0.658] BETTER | 1.007 [0.989, 1.026]; 1.002 [0.984, 1.021] UNDECIDED | 0.933 [0.913, 0.953]; 0.924 [0.904, 0.945] BETTER |
| `SW` / `reset learned` | 0.357 [0.296, 0.431]; 0.365 [0.302, 0.441] BETTER | 0.531 [0.473, 0.596]; 0.538 [0.485, 0.597] BETTER | 1.008 [0.995, 1.022]; 1.011 [0.998, 1.024] UNDECIDED | 0.883 [0.865, 0.901]; 0.893 [0.873, 0.913] BETTER |
| `SW` / `pool learned` | 0.435 [0.362, 0.524]; 0.445 [0.368, 0.537] BETTER | 0.576 [0.517, 0.642]; 0.571 [0.517, 0.631] BETTER | 0.981 [0.957, 1.005]; 0.980 [0.960, 1.002] UNDECIDED | 0.892 [0.869, 0.916]; 0.903 [0.880, 0.926] BETTER |

### B0: family B, 0/14 returns, 32 streams, SW `popular shared`

| arm | FIRST | ALL |
| --- | --- | --- |
| `mix learned` | 0.514; 0.510 | 0.270; 0.266 |
| `reset learned` | 0.492; 0.491 | 0.258; 0.257 |
| `pool learned` | 0.507; 0.505 | 0.267; 0.263 |
| `SW` | 0.490; 0.490 | 0.252; 0.253 |

| ratio | FIRST | ALL |
| --- | --- | --- |
| `mix learned` / `SW` | 1.049 [1.031, 1.068]; 1.041 [1.023, 1.059] WORSE | 1.070 [1.055, 1.085]; 1.050 [1.035, 1.066] WORSE |
| `mix learned` / `reset learned` | 1.047 [1.027, 1.068]; 1.040 [1.020, 1.062] WORSE | 1.047 [1.031, 1.063]; 1.036 [1.020, 1.053] WORSE |
| `mix learned` / `pool learned` | 1.013 [1.000, 1.026]; 1.010 [0.997, 1.024] WITHHELD | 1.012 [1.000, 1.025]; 1.009 [0.997, 1.021] UNDECIDED |
| `SW` / `reset learned` | 0.998 [0.990, 1.007]; 0.999 [0.990, 1.009] UNDECIDED | 0.978 [0.967, 0.989]; 0.987 [0.976, 0.997] BETTER |
| `SW` / `pool learned` | 0.965 [0.947, 0.984]; 0.971 [0.954, 0.987] BETTER | 0.946 [0.929, 0.963]; 0.961 [0.947, 0.974] BETTER |

### A10n: family A, 10/14, near returns returns, 32 streams, SW `half shared`

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` | 0.565; 0.539 | 0.222; 0.185 | 0.739; 0.733 | 0.396; 0.371 |
| `reset learned` | 0.727; 0.730 | 0.399; 0.383 | 0.713; 0.708 | 0.485; 0.476 |
| `pool learned` | 0.668; 0.664 | 0.315; 0.298 | 0.724; 0.721 | 0.441; 0.430 |
| `SW` | 0.505; 0.504 | 0.175; 0.176 | 0.717; 0.720 | 0.356; 0.354 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix learned` / `SW` | 1.122 [1.089, 1.156]; 1.074 [1.042, 1.108] WORSE | 1.254 [1.122, 1.402]; 1.051 [0.971, 1.138] WITHHELD | 1.032 [1.007, 1.057]; 1.015 [0.995, 1.035] WITHHELD | 1.107 [1.070, 1.145]; 1.050 [1.024, 1.076] WORSE |
| `mix learned` / `reset learned` | 0.765 [0.727, 0.804]; 0.728 [0.693, 0.765] BETTER | 0.532 [0.476, 0.596]; 0.467 [0.421, 0.518] BETTER | 1.038 [1.009, 1.068]; 1.035 [1.001, 1.069] WORSE | 0.810 [0.778, 0.843]; 0.775 [0.744, 0.807] BETTER |
| `mix learned` / `pool learned` | 0.836 [0.798, 0.877]; 0.806 [0.772, 0.841] BETTER | 0.684 [0.621, 0.753]; 0.611 [0.563, 0.663] BETTER | 1.022 [1.004, 1.041]; 1.017 [0.997, 1.037] WITHHELD | 0.894 [0.868, 0.922]; 0.863 [0.838, 0.888] BETTER |
| `SW` / `reset learned` | 0.682 [0.643, 0.723]; 0.677 [0.638, 0.720] BETTER | 0.425 [0.387, 0.465]; 0.444 [0.399, 0.495] BETTER | 1.006 [0.978, 1.034]; 1.020 [0.991, 1.049] UNDECIDED | 0.732 [0.704, 0.761]; 0.738 [0.709, 0.769] BETTER |
| `SW` / `pool learned` | 0.746 [0.703, 0.791]; 0.750 [0.709, 0.794] BETTER | 0.545 [0.501, 0.593]; 0.581 [0.528, 0.639] BETTER | 0.991 [0.971, 1.011]; 1.002 [0.981, 1.023] UNDECIDED | 0.808 [0.780, 0.837]; 0.822 [0.793, 0.851] BETTER |

RMSE of theta in box units (0 to 3), ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two of new regimes, without the opening one; ALL: all batches.

In family A SW's cloud of a label can lose a basin of theta, also the right one; on whole development streams three times the Metropolis steps lowered SW's RMSE on ALL by about 1 %.  This is a weakness of the computation, not of the model, and makes SW look slightly worse than it is.

### What the filters did, no word

| cell | arm | P(change) at a true change | elsewhere | labels or stored regimes at the end | true levels | processor seconds, ordinary; large | over those of `mix` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A10 | `mix learned` | 0.575 | 0.055 | 10.0 | 5.0 | 33; 52 | 1.00; 1.00 |
| A10 | `reset learned` | 0.495 | 0.066 | 13.6 | 5.0 | 11; 22 | 0.34; 0.43 |
| A10 | `pool learned` | 0.517 | 0.065 | 13.3 | 5.0 | 11; 22 | 0.34; 0.42 |
| A10 | `SW` | 0.629 | 0.042 | 5.4 | 5.0 | 37; 73 | 1.12; 1.42 |
| A10 | `SW hdp` | 0.631 | 0.041 | 5.3 | 5.0 | 36; 71 | 1.08; 1.37 |
| A4 | `mix learned` | 0.500 | 0.063 | 13.4 | 11.0 | 37; 57 | 1.00; 1.00 |
| A4 | `reset learned` | 0.480 | 0.066 | 14.1 | 11.0 | 11; 22 | 0.30; 0.39 |
| A4 | `pool learned` | 0.477 | 0.065 | 14.2 | 11.0 | 11; 22 | 0.31; 0.39 |
| A4 | `SW` | 0.546 | 0.053 | 11.7 | 11.0 | 34; 66 | 0.92; 1.16 |
| A0 | `mix learned` | 0.457 | 0.069 | 14.7 | 15.0 | 38; 59 | 1.00; 1.00 |
| A0 | `reset learned` | 0.469 | 0.067 | 14.8 | 15.0 | 11; 22 | 0.29; 0.37 |
| A0 | `pool learned` | 0.468 | 0.068 | 14.7 | 15.0 | 11; 22 | 0.29; 0.38 |
| A0 | `SW` | 0.509 | 0.059 | 16.7 | 15.0 | 27; 53 | 0.72; 0.90 |
| B10 | `mix learned` | 0.945 | 0.014 | 6.5 | 5.0 | 34; 53 | 1.00; 1.00 |
| B10 | `reset learned` | 0.906 | 0.012 | 9.9 | 5.0 | 17; 27 | 0.50; 0.50 |
| B10 | `pool learned` | 0.919 | 0.013 | 9.5 | 5.0 | 17; 27 | 0.50; 0.51 |
| B10 | `SW` | 0.950 | 0.004 | 5.0 | 5.0 | 40; 80 | 1.20; 1.49 |
| B4 | `mix learned` | 0.930 | 0.014 | 11.1 | 11.0 | 40; 62 | 1.00; 1.00 |
| B4 | `reset learned` | 0.917 | 0.013 | 12.4 | 11.0 | 17; 27 | 0.42; 0.43 |
| B4 | `pool learned` | 0.921 | 0.014 | 12.3 | 11.0 | 17; 27 | 0.43; 0.43 |
| B4 | `SW` | 0.928 | 0.007 | 11.1 | 11.0 | 38; 74 | 0.97; 1.19 |
| B0 | `mix learned` | 0.894 | 0.015 | 14.0 | 15.0 | 43; 68 | 1.00; 1.00 |
| B0 | `reset learned` | 0.898 | 0.014 | 14.0 | 15.0 | 17; 27 | 0.38; 0.39 |
| B0 | `pool learned` | 0.894 | 0.016 | 14.0 | 15.0 | 17; 27 | 0.39; 0.39 |
| B0 | `SW` | 0.905 | 0.014 | 15.4 | 15.0 | 34; 66 | 0.78; 0.97 |
| A10n | `mix learned` | 0.552 | 0.056 | 11.1 | 5.0 | 34; 52 | 1.00; 1.00 |
| A10n | `reset learned` | 0.490 | 0.067 | 14.1 | 5.0 | 11; 22 | 0.33; 0.41 |
| A10n | `pool learned` | 0.514 | 0.063 | 13.6 | 5.0 | 11; 22 | 0.33; 0.42 |
| A10n | `SW` | 0.609 | 0.047 | 5.7 | 5.0 | 38; 74 | 1.12; 1.42 |

### SW's settings, geometric mean RMSE on ALL on the choice streams

| cell | chosen | hdp shared | hdp own | popular shared | popular own | share shared | share own | half shared | half own |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A10 | `half shared` | 0.336 | 0.337 | 0.333 | 0.339 | 0.334 | 0.340 | 0.332 | 0.341 |
| A4 | `half shared` | 0.443 | 0.446 | 0.444 | 0.450 | 0.442 | 0.448 | 0.441 | 0.450 |
| A0 | `hdp shared` | 0.465 | 0.470 | 0.470 | 0.474 | 0.469 | 0.471 | 0.473 | 0.483 |
| B10 | `hdp own` | 0.172 | 0.172 | 0.174 | 0.174 | 0.175 | 0.175 | 0.175 | 0.175 |
| B4 | `hdp own` | 0.241 | 0.240 | 0.241 | 0.241 | 0.240 | 0.241 | 0.241 | 0.241 |
| B0 | `popular shared` | 0.264 | 0.266 | 0.264 | 0.265 | 0.265 | 0.265 | 0.270 | 0.270 |
| A10n | `half shared` | 0.344 | 0.347 | 0.344 | 0.344 | 0.344 | 0.347 | 0.339 | 0.348 |

## Part B: BRPC with a wider list, a check of robustness on streams that had been seen

v5.40's test streams, its stored runs of our filter, its choice streams for the wider list.  Not a new test: the streams, our filter's errors and BRPC's old ones were known before.

| cell of v5.40 | score | `mix learned` / BRPC then | with the wider list | v5.40's word | `mix rule` / BRPC then | with the wider list | v5.40's word | BRPC now / then |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S10 | RET | 0.349 [0.320, 0.382] | 0.349 [0.320, 0.382]; 0.343 [0.313, 0.376] BETTER | STANDS | 0.581 [0.536, 0.630] | 0.581 [0.536, 0.630]; 0.567 [0.520, 0.619] BETTER | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| S10 | ALL | 0.633 [0.612, 0.654] | 0.633 [0.612, 0.654]; 0.634 [0.613, 0.657] BETTER | STANDS | 0.921 [0.885, 0.959] | 0.921 [0.885, 0.959]; 0.932 [0.894, 0.971] BETTER | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| S7 | RET | 0.360 [0.325, 0.398] | 0.360 [0.325, 0.398]; 0.361 [0.325, 0.402] BETTER | STANDS | 0.581 [0.531, 0.636] | 0.581 [0.531, 0.636]; 0.582 [0.530, 0.640] BETTER | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| S7 | ALL | 0.745 [0.725, 0.767] | 0.745 [0.725, 0.767]; 0.762 [0.741, 0.784] BETTER | STANDS | 1.000 [0.962, 1.040] | 1.000 [0.962, 1.040]; 1.032 [0.993, 1.073] UNDECIDED | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| S4 | RET | 0.340 [0.296, 0.390] | 0.350 [0.304, 0.402]; 0.353 [0.307, 0.405] BETTER | STANDS | 0.544 [0.486, 0.609] | 0.560 [0.504, 0.622]; 0.575 [0.514, 0.643] BETTER | STANDS | 0.972 [0.935, 1.011]; 0.916 [0.879, 0.954] WITHHELD |
| S4 | ALL | 0.839 [0.816, 0.862] | 0.839 [0.816, 0.862]; 0.853 [0.831, 0.875] BETTER | STANDS | 1.055 [1.015, 1.096] | 1.055 [1.015, 1.096]; 1.081 [1.040, 1.123] WORSE | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| S0 | ALL | 0.943 [0.922, 0.963] | 0.943 [0.922, 0.963]; 0.962 [0.939, 0.985] BETTER | STANDS | 1.122 [1.084, 1.160] | 1.122 [1.084, 1.160]; 1.155 [1.115, 1.196] WORSE | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |
| T4 | RET | 0.263 [0.234, 0.297] | 0.259 [0.228, 0.294]; 0.298 [0.258, 0.345] BETTER | STANDS | 0.311 [0.274, 0.353] | 0.306 [0.271, 0.346]; 0.347 [0.311, 0.387] BETTER | STANDS | 1.016 [0.972, 1.062]; 1.023 [0.952, 1.098] UNDECIDED |
| T4 | ALL | 0.663 [0.645, 0.681] | 0.663 [0.645, 0.681]; 0.721 [0.697, 0.746] BETTER | STANDS | 0.717 [0.689, 0.746] | 0.717 [0.689, 0.746]; 0.777 [0.747, 0.808] BETTER | STANDS | 1.000 [1.000, 1.000]; 1.000 [1.000, 1.000] UNDECIDED |

| cell | score | v5.40's choice | choice now (geometric mean RMSE on the 12 choice streams, two repetitions) | inside the list? | configurations tried |
| --- | --- | --- | --- | --- | --- |
| S10 | RET | B-BRPC-F 16384 h 0.40 noise 0.5 motion 0.04, normalised and clipped | B-BRPC-F 16384 h 0.40 noise 0.5 motion 0.04, normalised and clipped (0.490; v5.40's 0.490) | inside | 70 |
| S10 | ALL | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped (0.276; v5.40's 0.276) | inside | 70 |
| S7 | RET | B-BRPC-F 16384 h 0.40 noise running motion 0.04, clipped | B-BRPC-F 16384 h 0.40 noise running motion 0.04, clipped (0.492; v5.40's 0.492) | inside | 57 |
| S7 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.279; v5.40's 0.279) | inside | 57 |
| S4 | RET | C-BRPC-F 16384 noise 0.7, clipped | B-BRPC-F 16384 h 0.20 noise running motion 0.04, clipped (0.495; v5.40's 0.496) | inside | 53 |
| S4 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.287; v5.40's 0.287) | inside | 53 |
| S0 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.281; v5.40's 0.281) | inside | 46 |
| T4 | RET | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped | C-BRPC-F 16384 noise 0.7 motion 0.32, clipped (0.154; v5.40's 0.155) | inside | 45 |
| T4 | ALL | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped (0.102; v5.40's 0.102) | inside | 45 |

Numerical breakdowns of the chosen ones on test streams, theta held at its last valid value: none.

## Part C: what returns save and new regimes cost, no claim

Squared distances summed over the five coordinates, ordinary runs, batches after the first change.  C: extra MSE of `mix` on new regimes; G: MSE it saves on returns; w: posterior mass of particles born from a stored regime.  Exact: (C - G) / 2 = -d^2 + 2 cross.  The bound |G - C - 2 d^2| <= 4 d e tells the sign only if e < d / 2; e is not observed: two lower bounds (from the cross term, from a recalibration) and, after the semicolon, the only upper one.  YES and NO in the last column are descriptive: they compare estimates that have sampling errors, and no interval is given.  No break-even share is given.

| cell | C | G | d^2, new | d^2, returns | w, new | w, returns | d^2, balanced | cross | d / 2 | lower bounds of e; upper | bound informative? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A10 | 0.1176 | 0.6949 | 0.3216 | 0.6476 | 0.11 | 0.88 | 0.4846 | 0.0980 | 0.348 | 0.141, 0.208; 0.962 | NOT KNOWN |
| A4 | 0.1199 | 0.5846 | 0.3551 | 0.5922 | 0.15 | 0.84 | 0.4737 | 0.1207 | 0.344 | 0.175, 0.245; 0.967 | NOT KNOWN |
| A0 | 0.1360 | - | 0.3536 | - | 0.17 | - | - | - | - | - | - |
| B10 | 0.0164 | 0.2734 | 0.0548 | 0.2392 | 0.02 | 0.98 | 0.1470 | 0.0093 | 0.192 | 0.024, 0.054; 0.470 | NOT KNOWN |
| B4 | 0.0260 | 0.2337 | 0.0721 | 0.2087 | 0.03 | 0.97 | 0.1404 | 0.0183 | 0.187 | 0.049, 0.079; 0.471 | NOT KNOWN |
| B0 | 0.0331 | - | 0.0756 | - | 0.04 | - | - | - | - | - | - |
| A10n | 0.1539 | 0.6393 | 0.3395 | 0.6233 | 0.11 | 0.85 | 0.4814 | 0.1194 | 0.347 | 0.172, 0.240; 0.988 | NOT KNOWN |

Family A, saving in MSE at 4/14 predicted from G at 10/14 and C at 0: 0.1014; observed: 0.0814: **the signs agree**.

Family B, saving in MSE at 4/14 predicted from G at 10/14 and C at 0: 0.0545; observed: 0.0482: **the signs agree**.

A sign that agrees at one share is one hit out of two possible ones, and the cells of a seed share their streams' first visits.

## What may not be said

Not that SW is the best switching model, nor that its result holds for near returns of another size, drift, other numbers of rows or parameters, or real plants.  Not that two methods are equal where neither is BETTER.  Nothing about the forecast of the response.  No break-even share from part C.
