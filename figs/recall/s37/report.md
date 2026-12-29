# v5.37: our filter against BRPC, with learned noise and borrowed history

Specification: docs/notes/v537_spec.md.  Commit e2e8c6f1dca6, key 2d5d4cba74c9.  168 test streams, 23.3 processor hours.  Synthetic streams, theta alone.

## The answers

| question | present, `mix rule` | candidate, `mix learned` |
| --- | --- | --- |
| Q1: smaller error than BRPC where regimes return? | YES in R20 RET, R20 ALL, R4 RET.  By at least 15 %: R20 RET, R20 ALL.  Ends at R4 ALL: ordinary and large runs disagree, nothing is said. | YES, everywhere asked.  By at least 15 %: R20 RET, R20 ALL, R4 RET, R4 ALL. |
| Q2, the filter alone: does the same filter without history (`reset`) beat BRPC there? | YES in R20 RET.  By at least 15 %: nowhere.  Ends at R20 ALL: ordinary and large runs disagree, nothing is said. | YES in R20 RET, R20 ALL.  By at least 15 %: nowhere.  Ends at R4 RET: the error is larger. |
| Q2, borrowing: does history lower the error of the same filter there? | YES, everywhere asked.  By at least 15 %: R20 RET, R20 ALL. | YES, everywhere asked.  By at least 15 %: R20 RET, R20 ALL, R4 RET, R4 ALL. |
| Q3: smaller error than BRPC where nothing returns, all batches? | YES in N20 ALL.  By at least 15 %: nowhere.  Ends at N4 ALL: the error is larger. | YES in N20 ALL.  By at least 15 %: N20 ALL.  Ends at N4 ALL: not shown, which is no proof that there is none. |
| Q3, the price of borrowing where nothing returns, against the same filter without history, all batches | N20 ALL BETTER; N4 ALL UNDECIDED.  N20: a loss above 10 % excluded; N4: a loss above 10 % excluded. | N20 ALL UNDECIDED; N4 ALL WORSE.  N20: a loss above 10 % excluded; N4: a loss above 10 % excluded. |
| HARM: every place where the error is larger | HARM at 5 of 38 places.  R4 FIRST against `reset rule` 1.05; N4 FIRST against BRPC 1.05; N4 FIRST against `reset rule` 1.03; N4 ALL against BRPC 1.10; S4 FIRST against BRPC 1.09.  Nothing is said about: R20 LATE against BRPC; R4 LATE against BRPC; R4 FIRST against BRPC; R4 ALL against BRPC; N20 FIRST against `reset rule`; S4 FIRST against `reset rule`. | HARM at 9 of 61 places.  R4 FIRST against BRPC 1.06; R4 FIRST against `reset learned` 1.06; N4 FIRST against BRPC 1.07; N4 FIRST against `reset learned` 1.03; N4 FIRST against `mix rule` 1.02; N4 ALL against `reset learned` 1.04; S4 FIRST against BRPC 1.12; S4 FIRST against `reset learned` 1.04; S4 FIRST against `mix rule` 1.03.  Nothing is said about: R20 FIRST against `reset learned`; N20 FIRST against `mix rule`; S1 FIRST against `reset learned`. |

**Fixed rule: is a change of the main method from the present to the candidate supported?** SUPPORTED.  Against BRPC the candidate has HARM at 3 of 15 places.  R4 FIRST against BRPC 1.06; N4 FIRST against BRPC 1.07; S4 FIRST against BRPC 1.12.  Whether the main method changes is the owner's decision.

**Q1, BRPC / middle of the box: is the rival itself better than a constant there?** R4 RET 0.916 [0.897, 0.936]; 0.912 [0.892, 0.933], BRPC is better than it.  Where it is not, a smaller error than BRPC's says little.

**Q4 S4: does learned noise lose to the rule when the inputs of a batch are clustered?** REFUTED HERE: a loss above 5 % is excluded on ALL.  Against independent inputs: ALL less favourable.  RET, shown without a word: 1.018 [0.996, 1.042]; 1.014 [0.988, 1.041].

**Q4 S4: is `mix learned` too sure of the variance there (its 90 % interval has the truth in fewer than 80 % of the later batches, ordinary runs alone)?** TOO SURE.  In 20 % [14, 25]; with independent inputs (R4) in 95 %, NOT TOO SURE.

**Q4 S1: does learned noise lose to the rule when the inputs of a batch are clustered?** REFUTED HERE: a loss above 5 % is excluded on RET and ALL.  Against independent inputs: RET UNDECIDED, ALL less favourable.

**Q4 S1: is `mix learned` too sure of the variance there (its 90 % interval has the truth in fewer than 80 % of the later batches, ordinary runs alone)?** TOO SURE.  In 40 % [33, 47]; with independent inputs (C1) in 94 %, NOT TOO SURE.

Claims are made in the order R20 RET, R20 ALL, R4 RET, R4 ALL (Q3: N20, N4) and end at the first that fails.  The 5 % holds for each such sequence of claims of a smaller error, per column and question, and for nothing else: the margins (15 %, 10 %, 5 %), Q4, HARM and the intervals in the tables are nominal, unadjusted 95 %.  Of the places of HARM about one in 40 is expected to be called harm where there is no difference, fewer where the large runs must agree.  "Not shown" is not "none".  `mix` joins the pooled law of theta and the stored regimes: their shares in the gain are not separable here.

The truth of the variance is that of the regime over uniform inputs; a regime's own rows scatter around it.  S4 RET has no word anywhere, HARM and the fixed rule included: in development none of our arms was better than the middle of the box there, and BRPC hardly, so a ratio cannot show a loss.

BRPC is the best of its configurations for that cell and for RET or ALL, chosen on 12 other streams of the same cell; on LATE and FIRST the one chosen for ALL.  Our constants come from earlier studies on the same generator.  Computing effort is not equal: seconds are below, particles and tries in the specification.

## Numbers

RMSE of theta, box units (0 to 3), and ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two batches of new regimes; ALL: all batches.  R20: 20 rows, returns; R4: 4 rows, returns; N20: 20 rows, nothing returns; N4: 4 rows, nothing returns; S4: 4 rows, clustered inputs, returns; C1: 1 parameter, 4 rows, returns; S1: 1 parameter, 4 rows, clustered inputs, returns.

### The share of the lead over BRPC that is history's, on logarithms, no word (where the lead is small a share means little)

| arm | R20 RET | R20 ALL | R4 RET | R4 ALL | N20 ALL | N4 ALL |
| --- | --- | --- | --- | --- | --- | --- |
| `mix rule` | 84 % | 79 % | 137 % | 316 % | 26 % | no lead |
| `mix learned` | 88 % | 64 % | 128 % | 87 % | -0 % | no lead |

### R20: 20 rows, returns

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.331; 0.332 | 0.140; 0.140 | 0.314; 0.307 | 0.202; 0.203 |
| `mix rule` | 0.148; 0.153 | 0.104; 0.108 | 0.301; 0.297 | 0.151; 0.155 |
| `reset learned` | 0.311; 0.315 | 0.092; 0.091 | 0.287; 0.286 | 0.165; 0.166 |
| `mix learned` | 0.055; 0.056 | 0.039; 0.039 | 0.300; 0.298 | 0.099; 0.098 |
| middle of the box, for reference | 0.728; 0.728 | 0.728; 0.728 | 0.733; 0.733 | 0.728; 0.728 |
| BRPC, best of its configurations | 0.391; 0.373 | 0.135; 0.114 | 0.391; 0.386 | 0.219; 0.202 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 0.820 [0.745, 0.903]; 0.866 [0.788, 0.952] BETTER | 1.037 [0.892, 1.207]; 1.255 [1.046, 1.506] WITHHELD | 0.715 [0.580, 0.880]; 0.717 [0.584, 0.879] BETTER | 0.917 [0.850, 0.989]; 0.996 [0.922, 1.074] WITHHELD |
| `mix rule` / BRPC | 0.297 [0.229, 0.386]; 0.317 [0.241, 0.416] BETTER BY AT LEAST 15 % | 0.762 [0.633, 0.918]; 0.952 [0.783, 1.158] WITHHELD | 0.689 [0.565, 0.840]; 0.694 [0.568, 0.849] BETTER BY AT LEAST 15 % | 0.667 [0.591, 0.753]; 0.747 [0.672, 0.831] BETTER BY AT LEAST 15 % |
| `reset learned` / BRPC | 0.774 [0.713, 0.841]; 0.826 [0.758, 0.899] BETTER | 0.638 [0.535, 0.761]; 0.758 [0.639, 0.899] BETTER | 0.688 [0.590, 0.801]; 0.698 [0.603, 0.809] BETTER BY AT LEAST 15 % | 0.743 [0.686, 0.804]; 0.808 [0.743, 0.878] BETTER |
| `mix learned` / BRPC | 0.128 [0.110, 0.150]; 0.136 [0.113, 0.164] BETTER BY AT LEAST 15 % | 0.300 [0.243, 0.370]; 0.362 [0.287, 0.456] BETTER BY AT LEAST 15 % | 0.723 [0.626, 0.836]; 0.730 [0.631, 0.844] BETTER BY AT LEAST 15 % | 0.437 [0.377, 0.505]; 0.468 [0.408, 0.537] BETTER BY AT LEAST 15 % |
| `mix rule` / `reset rule` | 0.362 [0.287, 0.458]; 0.366 [0.286, 0.468] BETTER BY AT LEAST 15 % | 0.735 [0.644, 0.839]; 0.759 [0.678, 0.849] BETTER BY AT LEAST 15 % | 0.964 [0.871, 1.067]; 0.969 [0.884, 1.061] UNDECIDED | 0.728 [0.665, 0.796]; 0.751 [0.700, 0.805] BETTER BY AT LEAST 15 % |
| `mix learned` / `reset learned` | 0.166 [0.137, 0.200]; 0.165 [0.137, 0.199] BETTER BY AT LEAST 15 % | 0.470 [0.377, 0.586]; 0.477 [0.384, 0.593] BETTER BY AT LEAST 15 % | 1.051 [0.989, 1.118]; 1.045 [1.001, 1.092] WITHHELD | 0.588 [0.512, 0.675]; 0.579 [0.499, 0.672] BETTER BY AT LEAST 15 % |
| `mix learned` / `mix rule` | 0.432 [0.330, 0.564]; 0.430 [0.322, 0.574] BETTER BY AT LEAST 15 % | 0.394 [0.330, 0.470]; 0.380 [0.312, 0.463] BETTER BY AT LEAST 15 % | 1.050 [0.961, 1.147]; 1.052 [0.970, 1.141] UNDECIDED | 0.654 [0.564, 0.759]; 0.626 [0.539, 0.728] BETTER BY AT LEAST 15 % |

### R4: 4 rows, returns

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.707; 0.710 | 0.491; 0.483 | 0.729; 0.719 | 0.542; 0.534 |
| `mix rule` | 0.578; 0.561 | 0.391; 0.378 | 0.765; 0.753 | 0.477; 0.465 |
| `reset learned` | 0.723; 0.718 | 0.393; 0.369 | 0.719; 0.718 | 0.477; 0.458 |
| `mix learned` | 0.515; 0.494 | 0.197; 0.169 | 0.766; 0.758 | 0.375; 0.355 |
| middle of the box, for reference | 0.728; 0.728 | 0.728; 0.728 | 0.733; 0.733 | 0.728; 0.728 |
| BRPC, best of its configurations | 0.668; 0.664 | 0.414; 0.405 | 0.720; 0.725 | 0.494; 0.487 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 1.058 [1.039, 1.076]; 1.067 [1.050, 1.085] WORSE | 1.177 [1.119, 1.239]; 1.181 [1.119, 1.246] WORSE | 1.009 [0.968, 1.052]; 0.985 [0.938, 1.034] UNDECIDED | 1.093 [1.059, 1.128]; 1.093 [1.064, 1.124] WORSE |
| `mix rule` / BRPC | 0.858 [0.815, 0.904]; 0.837 [0.789, 0.888] BETTER | 0.932 [0.860, 1.009]; 0.918 [0.851, 0.990] WITHHELD | 1.059 [1.015, 1.104]; 1.035 [0.993, 1.079] WITHHELD | 0.959 [0.916, 1.005]; 0.949 [0.908, 0.991] WITHHELD |
| `reset learned` / BRPC | 1.081 [1.059, 1.104]; 1.077 [1.050, 1.105] WORSE | 0.948 [0.910, 0.987]; 0.906 [0.868, 0.946] BETTER | 0.996 [0.968, 1.025]; 0.987 [0.962, 1.013] UNDECIDED | 0.965 [0.942, 0.988]; 0.940 [0.919, 0.960] BETTER |
| `mix learned` / BRPC | 0.758 [0.704, 0.816]; 0.728 [0.670, 0.791] BETTER BY AT LEAST 15 % | 0.450 [0.385, 0.525]; 0.392 [0.337, 0.456] BETTER BY AT LEAST 15 % | 1.060 [1.020, 1.101]; 1.041 [1.005, 1.078] WORSE | 0.752 [0.710, 0.798]; 0.722 [0.686, 0.759] BETTER BY AT LEAST 15 % |
| `mix rule` / `reset rule` | 0.811 [0.770, 0.855]; 0.784 [0.743, 0.827] BETTER | 0.791 [0.745, 0.841]; 0.777 [0.725, 0.833] BETTER BY AT LEAST 15 % | 1.049 [1.029, 1.070]; 1.051 [1.023, 1.079] WORSE | 0.878 [0.847, 0.909]; 0.868 [0.834, 0.903] BETTER |
| `mix learned` / `reset learned` | 0.701 [0.657, 0.748]; 0.676 [0.632, 0.723] BETTER BY AT LEAST 15 % | 0.475 [0.412, 0.547]; 0.433 [0.374, 0.500] BETTER BY AT LEAST 15 % | 1.064 [1.032, 1.097]; 1.055 [1.022, 1.089] WORSE | 0.780 [0.739, 0.823]; 0.768 [0.733, 0.805] BETTER BY AT LEAST 15 % |
| `mix learned` / `mix rule` | 0.883 [0.840, 0.929]; 0.870 [0.820, 0.923] BETTER | 0.483 [0.429, 0.543]; 0.427 [0.373, 0.490] BETTER BY AT LEAST 15 % | 1.001 [0.962, 1.042]; 1.006 [0.966, 1.047] UNDECIDED | 0.784 [0.749, 0.821]; 0.760 [0.726, 0.797] BETTER BY AT LEAST 15 % |

### N20: 20 rows, nothing returns

| arm | FIRST | ALL |
| --- | --- | --- |
| `reset rule` | 0.324; 0.326 | 0.196; 0.195 |
| `mix rule` | 0.312; 0.313 | 0.186; 0.186 |
| `reset learned` | 0.302; 0.303 | 0.159; 0.160 |
| `mix learned` | 0.303; 0.300 | 0.159; 0.160 |
| middle of the box, for reference | 0.724; 0.724 | 0.723; 0.723 |
| BRPC, best of its configurations | 0.399; 0.390 | 0.221; 0.204 |

| ratio | FIRST | ALL |
| --- | --- | --- |
| `reset rule` / BRPC | 0.804 [0.741, 0.873]; 0.830 [0.764, 0.903] BETTER | 0.878 [0.805, 0.957]; 0.959 [0.873, 1.053] WITHHELD |
| `mix rule` / BRPC | 0.777 [0.727, 0.830]; 0.800 [0.747, 0.857] BETTER | 0.839 [0.780, 0.901]; 0.917 [0.846, 0.995] BETTER |
| `reset learned` / BRPC | 0.749 [0.702, 0.800]; 0.772 [0.725, 0.822] BETTER BY AT LEAST 15 % | 0.718 [0.676, 0.762]; 0.786 [0.733, 0.844] BETTER BY AT LEAST 15 % |
| `mix learned` / BRPC | 0.754 [0.712, 0.798]; 0.768 [0.727, 0.812] BETTER BY AT LEAST 15 % | 0.718 [0.679, 0.759]; 0.787 [0.736, 0.842] BETTER BY AT LEAST 15 % |
| `mix rule` / `reset rule` | 0.966 [0.933, 0.999]; 0.964 [0.928, 1.000] WITHHELD | 0.956 [0.930, 0.983]; 0.957 [0.929, 0.986] BETTER |
| `mix learned` / `reset learned` | 1.006 [0.972, 1.042]; 0.996 [0.967, 1.025] UNDECIDED | 1.000 [0.976, 1.025]; 1.001 [0.948, 1.056] UNDECIDED |
| `mix learned` / `mix rule` | 0.971 [0.934, 1.009]; 0.960 [0.924, 0.998] WITHHELD | 0.856 [0.799, 0.917]; 0.858 [0.805, 0.914] BETTER |

### N4: 4 rows, nothing returns

| arm | FIRST | ALL |
| --- | --- | --- |
| `reset rule` | 0.701; 0.701 | 0.539; 0.534 |
| `mix rule` | 0.724; 0.718 | 0.545; 0.536 |
| `reset learned` | 0.717; 0.716 | 0.482; 0.461 |
| `mix learned` | 0.740; 0.745 | 0.499; 0.490 |
| middle of the box, for reference | 0.724; 0.724 | 0.723; 0.723 |
| BRPC, best of its configurations | 0.692; 0.689 | 0.497; 0.486 |

| ratio | FIRST | ALL |
| --- | --- | --- |
| `reset rule` / BRPC | 1.014 [0.995, 1.033]; 1.019 [0.995, 1.043] UNDECIDED | 1.085 [1.058, 1.112]; 1.098 [1.075, 1.122] WORSE |
| `mix rule` / BRPC | 1.046 [1.024, 1.068]; 1.042 [1.015, 1.069] WORSE | 1.097 [1.071, 1.123]; 1.103 [1.081, 1.125] WORSE |
| `reset learned` / BRPC | 1.036 [1.018, 1.054]; 1.039 [1.023, 1.056] WORSE | 0.970 [0.951, 0.988]; 0.950 [0.934, 0.966] BETTER |
| `mix learned` / BRPC | 1.068 [1.050, 1.086]; 1.081 [1.059, 1.103] WORSE | 1.004 [0.981, 1.029]; 1.007 [0.981, 1.035] UNDECIDED |
| `mix rule` / `reset rule` | 1.031 [1.020, 1.043]; 1.023 [1.002, 1.044] WORSE | 1.011 [0.997, 1.025]; 1.005 [0.988, 1.021] UNDECIDED |
| `mix learned` / `reset learned` | 1.031 [1.016, 1.046]; 1.040 [1.024, 1.056] WORSE | 1.036 [1.019, 1.053]; 1.061 [1.035, 1.087] WORSE |
| `mix learned` / `mix rule` | 1.021 [1.002, 1.040]; 1.037 [1.014, 1.062] WORSE | 0.916 [0.896, 0.936]; 0.913 [0.889, 0.938] BETTER |

### S4: 4 rows, clustered inputs, returns

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.755; 0.757 | 0.592; 0.582 | 0.750; 0.748 | 0.629; 0.622 |
| `mix rule` | 0.712; 0.707 | 0.530; 0.519 | 0.773; 0.760 | 0.597; 0.586 |
| `reset learned` | 0.764; 0.760 | 0.592; 0.580 | 0.767; 0.770 | 0.629; 0.622 |
| `mix learned` | 0.725; 0.717 | 0.529; 0.512 | 0.795; 0.783 | 0.600; 0.585 |
| middle of the box, for reference | 0.728; 0.728 | 0.728; 0.728 | 0.733; 0.733 | 0.728; 0.728 |
| BRPC, best of its configurations | 0.704; 0.703 | 0.610; 0.610 | 0.709; 0.708 | 0.633; 0.632 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 1.072 [1.051, 1.094]; 1.076 [1.053, 1.099] | 0.969 [0.944, 0.994]; 0.953 [0.931, 0.974] BETTER | 1.057 [1.031, 1.084]; 1.058 [1.030, 1.087] WORSE | 0.992 [0.973, 1.010]; 0.983 [0.963, 1.004] UNDECIDED |
| `mix rule` / BRPC | 1.007 [0.976, 1.039]; 1.003 [0.966, 1.041] | 0.862 [0.817, 0.910]; 0.842 [0.796, 0.891] BETTER | 1.092 [1.064, 1.121]; 1.073 [1.037, 1.110] WORSE | 0.938 [0.905, 0.972]; 0.923 [0.887, 0.960] BETTER |
| `reset learned` / BRPC | 1.085 [1.066, 1.105]; 1.081 [1.062, 1.100] | 0.971 [0.948, 0.994]; 0.950 [0.930, 0.971] BETTER | 1.083 [1.056, 1.110]; 1.088 [1.051, 1.126] WORSE | 0.992 [0.973, 1.011]; 0.983 [0.964, 1.002] UNDECIDED |
| `mix learned` / BRPC | 1.026 [0.991, 1.062]; 1.017 [0.992, 1.043] | 0.861 [0.816, 0.908]; 0.834 [0.798, 0.870] BETTER | 1.122 [1.087, 1.158]; 1.108 [1.072, 1.145] WORSE | 0.944 [0.913, 0.977]; 0.923 [0.896, 0.951] BETTER |
| `mix rule` / `reset rule` | 0.939 [0.916, 0.963]; 0.932 [0.904, 0.960] | 0.890 [0.859, 0.922]; 0.884 [0.842, 0.928] BETTER | 1.033 [1.015, 1.052]; 1.014 [0.998, 1.031] WITHHELD | 0.946 [0.927, 0.965]; 0.939 [0.914, 0.965] BETTER |
| `mix learned` / `reset learned` | 0.945 [0.918, 0.973]; 0.941 [0.922, 0.961] | 0.887 [0.852, 0.924]; 0.877 [0.842, 0.913] BETTER | 1.036 [1.019, 1.054]; 1.019 [1.001, 1.037] WORSE | 0.952 [0.932, 0.973]; 0.939 [0.920, 0.959] BETTER |
| `mix learned` / `mix rule` | 1.018 [0.996, 1.042]; 1.014 [0.988, 1.041] | 0.998 [0.967, 1.030]; 0.990 [0.952, 1.029] UNDECIDED | 1.027 [1.008, 1.047]; 1.032 [1.004, 1.062] WORSE | 1.007 [0.988, 1.026]; 1.000 [0.977, 1.024] UNDECIDED |

### C1: 1 parameter, 4 rows, returns

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.398; 0.398 | 0.212; 0.212 | 0.345; 0.348 | 0.278; 0.278 |
| `mix rule` | 0.360; 0.360 | 0.184; 0.185 | 0.359; 0.362 | 0.258; 0.258 |
| `reset learned` | 0.400; 0.399 | 0.078; 0.078 | 0.301; 0.301 | 0.197; 0.196 |
| `mix learned` | 0.352; 0.352 | 0.066; 0.066 | 0.313; 0.312 | 0.183; 0.182 |
| middle of the box, for reference | 0.715; 0.715 | 0.715; 0.715 | 0.708; 0.708 | 0.715; 0.715 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix rule` / `reset rule` | 0.895 [0.841, 0.954]; 0.898 [0.844, 0.956] BETTER | 0.872 [0.825, 0.920]; 0.873 [0.827, 0.923] BETTER | 1.059 [0.933, 1.202]; 1.059 [0.931, 1.204] UNDECIDED | 0.923 [0.897, 0.949]; 0.923 [0.896, 0.951] BETTER |
| `mix learned` / `reset learned` | 0.872 [0.831, 0.915]; 0.875 [0.834, 0.919] BETTER | 0.844 [0.797, 0.894]; 0.845 [0.798, 0.895] BETTER | 1.048 [0.957, 1.148]; 1.049 [0.958, 1.150] UNDECIDED | 0.923 [0.885, 0.962]; 0.921 [0.883, 0.961] BETTER |
| `mix learned` / `mix rule` | 1.020 [0.891, 1.166]; 1.021 [0.894, 1.166] UNDECIDED | 0.371 [0.320, 0.431]; 0.371 [0.321, 0.429] BETTER BY AT LEAST 15 % | 0.907 [0.764, 1.076]; 0.899 [0.757, 1.068] UNDECIDED | 0.692 [0.632, 0.758]; 0.687 [0.629, 0.751] BETTER BY AT LEAST 15 % |

### S1: 1 parameter, 4 rows, clustered inputs, returns

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.644; 0.641 | 0.410; 0.410 | 0.679; 0.677 | 0.473; 0.471 |
| `mix rule` | 0.619; 0.619 | 0.392; 0.393 | 0.669; 0.675 | 0.459; 0.459 |
| `reset learned` | 0.648; 0.650 | 0.359; 0.356 | 0.668; 0.670 | 0.437; 0.436 |
| `mix learned` | 0.616; 0.618 | 0.337; 0.337 | 0.694; 0.685 | 0.426; 0.424 |
| middle of the box, for reference | 0.715; 0.715 | 0.715; 0.715 | 0.708; 0.708 | 0.715; 0.715 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `mix rule` / `reset rule` | 0.959 [0.931, 0.987]; 0.961 [0.929, 0.993] BETTER | 0.951 [0.926, 0.978]; 0.952 [0.925, 0.981] BETTER | 0.988 [0.933, 1.045]; 0.995 [0.942, 1.051] UNDECIDED | 0.969 [0.952, 0.987]; 0.973 [0.953, 0.994] BETTER |
| `mix learned` / `reset learned` | 0.943 [0.911, 0.976]; 0.945 [0.914, 0.977] BETTER | 0.932 [0.897, 0.968]; 0.937 [0.899, 0.976] BETTER | 1.041 [1.016, 1.067]; 1.025 [0.994, 1.057] WITHHELD | 0.971 [0.951, 0.990]; 0.967 [0.947, 0.988] BETTER |
| `mix learned` / `mix rule` | 0.993 [0.959, 1.028]; 0.999 [0.965, 1.034] UNDECIDED | 0.852 [0.795, 0.913]; 0.850 [0.785, 0.921] BETTER | 1.058 [0.967, 1.157]; 1.034 [0.949, 1.128] UNDECIDED | 0.925 [0.892, 0.960]; 0.921 [0.883, 0.961] BETTER |

### The noise and the changes, ordinary runs, no word

| cell | arm | s^2 / truth in later batches; `learned`: how often its 90 % interval has it | P(birth) at a true change | elsewhere | recorded changes, 14 true | correlation of the simulator's errors in a batch |
| --- | --- | --- | --- | --- | --- | --- |
| R20 | `mix rule` | 0.64 | 0.996 | 0.045 | 20.6 | 0.00 |
| R20 | `mix learned` | 1.00, 93 % | 0.992 | 0.010 | 14.5 | 0.00 |
| R4 | `mix rule` | 0.34 | 0.608 | 0.175 | 40.1 | -0.00 |
| R4 | `mix learned` | 0.99, 95 % | 0.550 | 0.049 | 18.4 | -0.00 |
| N20 | `mix rule` | 0.64 | 0.986 | 0.017 | 17.1 | 0.00 |
| N20 | `mix learned` | 0.99, 91 % | 0.987 | 0.001 | 14.4 | 0.00 |
| N4 | `mix rule` | 0.33 | 0.550 | 0.171 | 38.2 | -0.00 |
| N4 | `mix learned` | 1.03, 94 % | 0.459 | 0.063 | 21.3 | -0.00 |
| S4 | `mix rule` | 0.34 | 0.316 | 0.169 | 38.9 | 0.95 |
| S4 | `mix learned` | 0.48, 20 % | 0.258 | 0.130 | 31.6 | 0.95 |
| C1 | `mix rule` | 0.59 | 0.662 | 0.073 | 20.7 | -0.01 |
| C1 | `mix learned` | 1.00, 94 % | 0.644 | 0.033 | 15.0 | -0.01 |
| S1 | `mix rule` | 0.37 | 0.370 | 0.155 | 33.4 | 0.95 |
| S1 | `mix learned` | 0.56, 40 % | 0.335 | 0.123 | 28.7 | 0.95 |

## The rival's configurations

| cell | score | chosen (geometric mean RMSE, two repetitions) | next other configuration | in the second round | worst of the first round |
| --- | --- | --- | --- | --- | --- |
| R20 | RET | B-BRPC-F 16384 h 0.40 noise 0.5, normalised and clipped (0.362) | B-BRPC-F 16384 h 0.40 noise running, normalised and clipped (0.367) | 5 | C-BRPC-F 1024 noise rule, raw (0.789) |
| R20 | ALL | C-BRPC-F 16384 noise 0.7, clipped (0.205) | B-BRPC-F 16384 h 0.10 noise 0.5, normalised and clipped (0.217) | 5 | C-BRPC-F 1024 noise rule, raw (0.649) |
| R4 | RET | B-BRPC-F 16384 h 0.40 noise 0.35, clipped (0.641) | B-BRPC-F 16384 h 0.40 noise running, clipped (0.642) | 6 | C-BRPC-F 1024 noise rule, raw (0.917) |
| R4 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.482) | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped (0.494) | 6 | C-BRPC-F 1024 noise rule, raw (0.834) |
| N20 | ALL | C-BRPC-F 16384 noise 0.7, clipped (0.204) | B-BRPC-F 16384 h 0.20 noise 0.5, normalised and clipped (0.230) | 3 | C-BRPC-F 1024 noise rule, raw (0.641) |
| N4 | ALL | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped (0.498) | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.498) | 3 | C-BRPC-F 1024 noise rule, raw (0.837) |
| S4 | RET | B-BRPC-F 16384 h 0.40 noise running, normalised and clipped (0.683) | B-BRPC-F 16384 h 0.40 noise 0.35, normalised and clipped (0.686) | 6 | C-BRPC-F 1024 noise rule, raw (0.902) |
| S4 | ALL | B-BRPC-F 16384 h 0.20 noise running, normalised and clipped (0.622) | B-BRPC-F 16384 h 0.20 noise 0.35, normalised and clipped (0.630) | 6 | C-BRPC-F 1024 noise rule, raw (0.809) |

Numerical breakdowns in the choice, which put a configuration out for that cell: none.

Numerical breakdowns on test streams, theta held at its last valid value: none.

Processor seconds of a run: R20 mix rule 33, mix learned 30, BRPC 35; R4 mix rule 38, mix learned 34, BRPC 20; N20 mix rule 42, mix learned 44, BRPC 15; N4 mix rule 38, mix learned 40, BRPC 22; S4 mix rule 40, mix learned 42, BRPC 21; C1 mix rule 20, mix learned 19; S1 mix rule 22, mix learned 23.

## What may not be said

Nothing about real plants, drift, approximate returns, other simulators or numbers of rows, or the forecast of the response.  Not "history beats BRPC" from Q1 alone: only Q2's second line measures history.  Not that BRPC could not do better with settings outside the list.  Not that S4 and S1 are a plant: they test one property of its rows.  Not why something happens there: clustered inputs make the simulator's errors of a batch alike and the rows' information on theta too, and the two are not told apart.  Not that learned noise is safe with clustered inputs where Q4 is OPEN.
