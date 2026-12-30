# v5.40: how often must regimes return before borrowing pays, on a second simulator family

Specification: docs/notes/v540_spec.md.  Commit 7f55b2faaa74, key 5693106dbc40.  216 test streams of 48 seeds, 44.4 processor hours.  Synthetic streams, theta alone.

## The answers

| question | `mix rule`, main method | `mix learned`, with learned noise |
| --- | --- | --- |
| Q4. Is v5.37's lead over BRPC there on the second family, at 10/14 and 4 rows? | **THE LEAD IS THERE**  ALL BETTER, RET BETTER BY AT LEAST 15 %.  First family (v5.37, other streams, no test between the two): the lead at returns alone: 0.858; 0.837 BETTER on RET, 0.959; 0.949 WITHHELD on ALL.  This family differs from v5.37's in three things at once: the parameters interact, the simulator's error has another form, our filter has another proposal.  NO LEAD SHOWN could not be put down to one of them. | **THE LEAD IS THERE**  ALL BETTER BY AT LEAST 15 %, RET BETTER BY AT LEAST 15 %.  First family (v5.37, other streams, no test between the two): 0.752; 0.722 BETTER on ALL, 0.758; 0.728 BETTER on RET.  This family differs from v5.37's in three things at once: the parameters interact, the simulator's error has another form, our filter has another proposal.  NO LEAD SHOWN could not be put down to one of them. |
| Q1. Smaller error than BRPC on all batches, 4 rows | **DOWN TO 10/14**  By at least 15 % at none.  Ends at 7/14: not shown, which is no proof that there is none.  Below that, no claim: 4/14 WORSE, 0 WORSE. | **AT EVERY SHARE ASKED**  By at least 15 % at 10/14, 7/14. |
| The filter without borrowing (`reset`) against BRPC, all batches, 4 rows | **NO MINIMUM SHARE ESTABLISHED**  Ends at 10/14: the error is LARGER.  Below that, no claim: 7/14 WORSE, 4/14 WORSE, 0 WORSE. | **AT EVERY SHARE ASKED**  By at least 15 % at none. |
| Q2. Borrowing against the same filter without it (`reset`), all batches, 4 rows | **DOWN TO 4/14**  By at least 15 % at 10/14.  Ends at 0: not shown, which is no proof that there is none. | **DOWN TO 4/14**  By at least 15 % at 10/14, 7/14.  Ends at 0: the error is LARGER. |
| Q2. What borrowing costs where nothing returns, against `reset` | **UNDECIDED**  a loss above 10 % excluded | **WORSE**  a loss above 10 % excluded |
| Q3. `mix` against `pool`, the broad prior that borrows as much and names no regime, all batches, 4 rows | **`mix` BEATS `pool`: DOWN TO 4/14**  By at least 15 % at none.  Ends at 0: not shown, which is no proof that there is none.  Share by share, nominal: 10/14 `mix` BEATS `pool`; 7/14 `mix` BEATS `pool`; 4/14 `mix` BEATS `pool`; 0 `pool` IS AS GOOD, a gain of `mix` above 5 % excluded.  The two differ in more than recognition: `mix` puts less mass on new levels (1/2 against 1), the prior has another shape, and what is stored later differs too. | **`mix` BEATS `pool`: DOWN TO 4/14**  By at least 15 % at 10/14.  Ends at 0: ordinary and large runs disagree, nothing is said.  Share by share, nominal: 10/14 `mix` BEATS `pool`; 7/14 `mix` BEATS `pool`; 4/14 `mix` BEATS `pool`; 0 WITHHELD.  The two differ in more than recognition: `mix` puts less mass on new levels (1/2 against 1), the prior has another shape, and what is stored later differs too. |
| `pool` beside it, all batches, 4 rows, nominal | **against `reset`: 10/14 BETTER; 7/14 BETTER; 4/14 BETTER; 0 UNDECIDED**  Against BRPC: 10/14 WITHHELD; 7/14 WORSE; 4/14 WORSE; 0 WORSE. | **against `reset`: 10/14 BETTER; 7/14 BETTER; 4/14 BETTER; 0 WORSE**  Against BRPC: 10/14 BETTER; 7/14 BETTER; 4/14 BETTER; 0 BETTER. |
| The ratio on all batches at 10/14 against that at 0 | **against BRPC: THE RATIO IS LOWER AT 10/14 THAN AT 0; against `reset`: THE RATIO IS LOWER AT 10/14 THAN AT 0**  Ratio at 10/14 over ratio at 0: 0.821 [0.794, 0.849] and 0.828 [0.810, 0.845].  Nominal. | **against BRPC: THE RATIO IS LOWER AT 10/14 THAN AT 0; against `reset`: THE RATIO IS LOWER AT 10/14 THAN AT 0**  Ratio at 10/14 over ratio at 0: 0.671 [0.650, 0.693] and 0.677 [0.659, 0.695].  Nominal. |
| 20 rows, share 4/14, all batches | **against BRPC: 0.717 [0.689, 0.746] BETTER; against `reset rule`: 0.919 [0.901, 0.937] BETTER; against `pool rule`: 0.927 [0.911, 0.943] BETTER**  Three nominal words. | **against BRPC: 0.663 [0.645, 0.681] BETTER; against `reset learned`: 0.912 [0.895, 0.930] BETTER; against `pool learned`: 0.918 [0.900, 0.938] BETTER**  Three nominal words. |
| HARM: every place where the error is larger | **HARM at 4 of 54 places; 2 WITHHELD, 0 without an interval**  10/14 LATE against BRPC 1.10; 4/14 LATE against BRPC 1.10; 4/14 ALL against BRPC 1.05; 0 ALL against BRPC 1.12.  Withheld: 7/14 LATE against BRPC; 0 FIRST against `reset rule`. | **HARM at 5 of 72 places; 3 WITHHELD, 0 without an interval**  7/14 FIRST against `reset learned` 1.04; 4/14 FIRST against `reset learned` 1.05; 0 FIRST against `reset learned` 1.05; 0 FIRST against `pool learned` 1.02; 0 ALL against `reset learned` 1.04.  Withheld: 4/14 FIRST against BRPC; 4/14 FIRST against `pool learned`; 0 ALL against `pool learned`. |

Is BRPC itself better than a constant, the middle of the box?  **YES, on ALL and RET in every cell**

## The curve

| ALL, ordinary runs | 10/14 | 7/14 | 4/14 | 0 | 4/14 at 20 rows |
| --- | --- | --- | --- | --- | --- |
| `mix rule` / BRPC | 0.921 [0.885, 0.959] BETTER | 1.000 [0.962, 1.040] UNDECIDED | 1.055 [1.015, 1.096] WORSE | 1.122 [1.084, 1.160] WORSE | 0.717 [0.689, 0.746] BETTER |
| `mix rule` / `reset rule` | 0.820 [0.803, 0.837] BETTER | 0.873 [0.857, 0.888] BETTER | 0.924 [0.909, 0.939] BETTER | 0.990 [0.977, 1.004] UNDECIDED | 0.919 [0.901, 0.937] BETTER |
| `mix rule` / `pool rule` | 0.896 [0.880, 0.912] BETTER | 0.922 [0.908, 0.936] BETTER | 0.958 [0.947, 0.969] BETTER | 0.995 [0.984, 1.005] UNDECIDED | 0.927 [0.911, 0.943] BETTER |
| `mix learned` / BRPC | 0.633 [0.612, 0.654] BETTER | 0.745 [0.725, 0.767] BETTER | 0.839 [0.816, 0.862] BETTER | 0.943 [0.922, 0.963] BETTER | 0.663 [0.645, 0.681] BETTER |
| `mix learned` / `reset learned` | 0.707 [0.690, 0.724] BETTER | 0.829 [0.812, 0.845] BETTER | 0.936 [0.921, 0.950] BETTER | 1.045 [1.031, 1.059] WORSE | 0.912 [0.895, 0.930] BETTER |
| `mix learned` / `pool learned` | 0.793 [0.777, 0.810] BETTER | 0.876 [0.862, 0.891] BETTER | 0.948 [0.937, 0.960] BETTER | 1.017 [1.007, 1.028] WITHHELD | 0.918 [0.900, 0.938] BETTER |
| `reset rule` / BRPC | 1.124 [1.089, 1.159] WORSE | 1.146 [1.109, 1.184] WORSE | 1.142 [1.101, 1.183] WORSE | 1.132 [1.092, 1.174] WORSE | 0.780 [0.749, 0.813] BETTER |
| `reset learned` / BRPC | 0.895 [0.878, 0.912] BETTER | 0.900 [0.881, 0.919] BETTER | 0.897 [0.874, 0.920] BETTER | 0.902 [0.886, 0.918] BETTER | 0.727 [0.706, 0.748] BETTER |

Shares are those of returns among the 14 changes: 10/14, 7/14, 4/14, 0.  A claim goes from the highest share down and ends at the first that is not BETTER.  "DOWN TO" names the lowest share TESTED; where between it and the next one the claim ends was not asked.  "NO MINIMUM SHARE ESTABLISHED": the claim failed at 10/14 already; that does not say that no share would do.  The words at 10/14 and 0 say nothing about the order of the shares between them.  The 5 % holds for each such sequence, per arm and question (Q1, `reset` against BRPC, Q2, Q3); everything marked nominal, Q4, the limits, HARM and the intervals are single, unadjusted 95 %.  In HARM about one place in 40 is expected by chance where nothing differs, fewer where the large runs must agree.  "Not shown" is not "none".

The cells of a seed are one stream under several conditions, so the points of the curve are not independent.  The share goes with the number of different levels, 5, 8, 11 and 15 from 10/14 to 0; levels and regimes really stored are in the table of the changes.

BRPC is this tuned implementation: the paper's code with the best of our list of configurations for that cell and for RET or ALL, chosen on 12 other streams of the same cell; on LATE and FIRST the one chosen for ALL.  Our constants come from earlier studies on the FIRST family and were not touched; how the filter proposes places for a new regime was changed for this family (specification, Arms).  Computing effort is not equal.

## Numbers

RMSE of theta, box units (0 to 3), and ratios with 95 % intervals: ordinary runs; large runs.  RET: first two batches of returns; LATE: their other eight; FIRST: first two batches of new regimes, without the opening one; ALL: all batches.

### S10: 10 of 14 changes are returns, 4 rows, 48 streams

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.513; 0.514 | 0.260; 0.257 | 0.515; 0.519 | 0.333; 0.331 |
| `mix rule` | 0.307; 0.299 | 0.211; 0.210 | 0.526; 0.525 | 0.275; 0.274 |
| `pool rule` | 0.420; 0.419 | 0.242; 0.241 | 0.517; 0.525 | 0.306; 0.305 |
| `reset learned` | 0.481; 0.479 | 0.161; 0.156 | 0.502; 0.509 | 0.264; 0.262 |
| `mix learned` | 0.186; 0.181 | 0.084; 0.081 | 0.514; 0.522 | 0.187; 0.185 |
| `pool learned` | 0.378; 0.375 | 0.142; 0.140 | 0.512; 0.516 | 0.236; 0.236 |
| middle of the box, for reference | 0.741; 0.741 | 0.741; 0.741 | 0.744; 0.744 | 0.741; 0.741 |
| BRPC, best of its configurations | 0.506; 0.501 | 0.187; 0.180 | 0.541; 0.541 | 0.295; 0.291 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 1.010 [0.982, 1.039]; 1.022 [0.992, 1.052] UNDECIDED | 1.366 [1.310, 1.423]; 1.415 [1.352, 1.481] WORSE | 0.953 [0.909, 0.999]; 0.960 [0.912, 1.010] WITHHELD | 1.124 [1.089, 1.159]; 1.134 [1.099, 1.170] WORSE |
| `mix rule` / BRPC | 0.581 [0.536, 0.630]; 0.567 [0.520, 0.619] BETTER BY AT LEAST 15 % | 1.097 [1.040, 1.157]; 1.140 [1.074, 1.209] WORSE | 0.970 [0.931, 1.012]; 0.969 [0.930, 1.010] UNDECIDED | 0.921 [0.885, 0.959]; 0.932 [0.894, 0.971] BETTER |
| `pool rule` / BRPC | 0.818 [0.786, 0.851]; 0.824 [0.790, 0.858] BETTER | 1.268 [1.213, 1.325]; 1.326 [1.267, 1.387] WORSE | 0.957 [0.919, 0.997]; 0.970 [0.929, 1.013] WITHHELD | 1.028 [0.991, 1.066]; 1.041 [1.005, 1.078] WITHHELD |
| `reset learned` / BRPC | 0.947 [0.930, 0.964]; 0.952 [0.932, 0.972] BETTER | 0.859 [0.829, 0.891]; 0.873 [0.833, 0.915] BETTER | 0.928 [0.900, 0.958]; 0.937 [0.905, 0.970] BETTER | 0.895 [0.878, 0.912]; 0.902 [0.883, 0.922] BETTER |
| `mix learned` / BRPC | 0.349 [0.320, 0.382]; 0.343 [0.313, 0.376] BETTER BY AT LEAST 15 % | 0.440 [0.412, 0.469]; 0.444 [0.412, 0.479] BETTER BY AT LEAST 15 % | 0.949 [0.918, 0.981]; 0.962 [0.931, 0.994] BETTER | 0.633 [0.612, 0.654]; 0.634 [0.613, 0.657] BETTER BY AT LEAST 15 % |
| `pool learned` / BRPC | 0.737 [0.713, 0.762]; 0.739 [0.713, 0.766] BETTER BY AT LEAST 15 % | 0.756 [0.727, 0.785]; 0.780 [0.747, 0.814] BETTER BY AT LEAST 15 % | 0.943 [0.909, 0.978]; 0.948 [0.915, 0.982] BETTER | 0.797 [0.776, 0.820]; 0.807 [0.785, 0.830] BETTER BY AT LEAST 15 % |
| `mix rule` / `reset rule` | 0.575 [0.536, 0.617]; 0.555 [0.513, 0.601] BETTER BY AT LEAST 15 % | 0.803 [0.777, 0.830]; 0.806 [0.777, 0.836] BETTER BY AT LEAST 15 % | 1.018 [0.992, 1.045]; 1.010 [0.981, 1.040] UNDECIDED | 0.820 [0.803, 0.837]; 0.822 [0.804, 0.839] BETTER BY AT LEAST 15 % |
| `mix rule` / `pool rule` | 0.710 [0.667, 0.757]; 0.689 [0.641, 0.740] BETTER BY AT LEAST 15 % | 0.865 [0.842, 0.889]; 0.860 [0.833, 0.887] BETTER | 1.014 [0.996, 1.032]; 0.999 [0.979, 1.019] UNDECIDED | 0.896 [0.880, 0.912]; 0.895 [0.881, 0.910] BETTER |
| `pool rule` / `reset rule` | 0.810 [0.789, 0.832]; 0.806 [0.785, 0.828] BETTER BY AT LEAST 15 % | 0.928 [0.911, 0.946]; 0.937 [0.921, 0.953] BETTER | 1.005 [0.979, 1.031]; 1.011 [0.986, 1.037] UNDECIDED | 0.915 [0.903, 0.927]; 0.918 [0.906, 0.930] BETTER |
| `mix learned` / `reset learned` | 0.369 [0.340, 0.400]; 0.361 [0.332, 0.392] BETTER BY AT LEAST 15 % | 0.511 [0.479, 0.546]; 0.509 [0.475, 0.545] BETTER BY AT LEAST 15 % | 1.022 [0.996, 1.050]; 1.026 [0.998, 1.056] UNDECIDED | 0.707 [0.690, 0.724]; 0.703 [0.684, 0.723] BETTER BY AT LEAST 15 % |
| `mix learned` / `pool learned` | 0.474 [0.438, 0.512]; 0.464 [0.429, 0.502] BETTER BY AT LEAST 15 % | 0.582 [0.550, 0.615]; 0.570 [0.536, 0.606] BETTER BY AT LEAST 15 % | 1.007 [0.991, 1.022]; 1.015 [0.997, 1.033] UNDECIDED | 0.793 [0.777, 0.810]; 0.786 [0.767, 0.805] BETTER BY AT LEAST 15 % |
| `pool learned` / `reset learned` | 0.778 [0.758, 0.799]; 0.777 [0.755, 0.799] BETTER BY AT LEAST 15 % | 0.879 [0.857, 0.903]; 0.894 [0.872, 0.917] BETTER | 1.016 [0.988, 1.044]; 1.012 [0.985, 1.039] UNDECIDED | 0.891 [0.877, 0.905]; 0.895 [0.879, 0.910] BETTER |
| `mix learned` / `mix rule` | 0.601 [0.557, 0.647]; 0.605 [0.556, 0.658] BETTER BY AT LEAST 15 % | 0.401 [0.372, 0.432]; 0.390 [0.360, 0.423] BETTER BY AT LEAST 15 % | 0.978 [0.947, 1.011]; 0.992 [0.954, 1.032] UNDECIDED | 0.687 [0.654, 0.721]; 0.681 [0.646, 0.717] BETTER BY AT LEAST 15 % |

### S7: 7 of 14 changes are returns, 4 rows, 48 streams

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.510; 0.513 | 0.259; 0.255 | 0.516; 0.519 | 0.335; 0.332 |
| `mix rule` | 0.306; 0.300 | 0.210; 0.209 | 0.523; 0.524 | 0.293; 0.292 |
| `pool rule` | 0.426; 0.426 | 0.244; 0.243 | 0.520; 0.524 | 0.317; 0.315 |
| `reset learned` | 0.475; 0.474 | 0.158; 0.153 | 0.492; 0.497 | 0.261; 0.261 |
| `mix learned` | 0.193; 0.188 | 0.084; 0.081 | 0.513; 0.516 | 0.217; 0.215 |
| `pool learned` | 0.381; 0.381 | 0.140; 0.139 | 0.509; 0.512 | 0.248; 0.248 |
| middle of the box, for reference | 0.734; 0.734 | 0.734; 0.734 | 0.750; 0.750 | 0.742; 0.742 |
| BRPC, best of its configurations | 0.500; 0.485 | 0.192; 0.178 | 0.525; 0.522 | 0.291; 0.281 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 1.014 [0.987, 1.041]; 1.051 [1.019, 1.084] WITHHELD | 1.324 [1.240, 1.413]; 1.397 [1.310, 1.490] WORSE | 0.984 [0.954, 1.016]; 0.998 [0.964, 1.034] UNDECIDED | 1.146 [1.109, 1.184]; 1.175 [1.135, 1.215] WORSE |
| `mix rule` / BRPC | 0.581 [0.531, 0.636]; 0.582 [0.530, 0.640] BETTER BY AT LEAST 15 % | 1.061 [0.980, 1.150]; 1.130 [1.044, 1.222] WITHHELD | 0.995 [0.961, 1.030]; 1.003 [0.966, 1.042] UNDECIDED | 1.000 [0.962, 1.040]; 1.032 [0.993, 1.073] UNDECIDED |
| `pool rule` / BRPC | 0.837 [0.802, 0.873]; 0.862 [0.823, 0.902] BETTER | 1.246 [1.166, 1.333]; 1.332 [1.251, 1.419] WORSE | 0.992 [0.958, 1.027]; 1.006 [0.968, 1.045] UNDECIDED | 1.085 [1.048, 1.123]; 1.115 [1.076, 1.155] WORSE |
| `reset learned` / BRPC | 0.945 [0.927, 0.964]; 0.973 [0.951, 0.997] BETTER | 0.824 [0.787, 0.862]; 0.860 [0.826, 0.896] BETTER | 0.937 [0.914, 0.961]; 0.950 [0.926, 0.975] BETTER | 0.900 [0.881, 0.919]; 0.927 [0.910, 0.946] BETTER |
| `mix learned` / BRPC | 0.360 [0.325, 0.398]; 0.361 [0.325, 0.402] BETTER BY AT LEAST 15 % | 0.430 [0.394, 0.468]; 0.443 [0.410, 0.479] BETTER BY AT LEAST 15 % | 0.975 [0.943, 1.008]; 0.986 [0.955, 1.019] UNDECIDED | 0.745 [0.725, 0.767]; 0.762 [0.741, 0.784] BETTER BY AT LEAST 15 % |
| `pool learned` / BRPC | 0.753 [0.727, 0.779]; 0.775 [0.746, 0.805] BETTER BY AT LEAST 15 % | 0.734 [0.699, 0.770]; 0.777 [0.746, 0.809] BETTER BY AT LEAST 15 % | 0.968 [0.935, 1.002]; 0.979 [0.947, 1.011] UNDECIDED | 0.851 [0.829, 0.874]; 0.878 [0.857, 0.899] BETTER |
| `mix rule` / `reset rule` | 0.573 [0.529, 0.622]; 0.554 [0.508, 0.604] BETTER BY AT LEAST 15 % | 0.802 [0.773, 0.831]; 0.809 [0.780, 0.839] BETTER BY AT LEAST 15 % | 1.011 [0.993, 1.030]; 1.005 [0.982, 1.029] UNDECIDED | 0.873 [0.857, 0.888]; 0.878 [0.863, 0.894] BETTER |
| `mix rule` / `pool rule` | 0.695 [0.647, 0.746]; 0.676 [0.627, 0.729] BETTER BY AT LEAST 15 % | 0.852 [0.827, 0.877]; 0.848 [0.823, 0.875] BETTER | 1.003 [0.990, 1.016]; 0.998 [0.985, 1.011] UNDECIDED | 0.922 [0.908, 0.936]; 0.925 [0.912, 0.939] BETTER |
| `pool rule` / `reset rule` | 0.825 [0.798, 0.853]; 0.820 [0.794, 0.846] BETTER | 0.941 [0.922, 0.961]; 0.953 [0.938, 0.969] BETTER | 1.008 [0.988, 1.028]; 1.007 [0.987, 1.028] UNDECIDED | 0.946 [0.935, 0.958]; 0.949 [0.938, 0.960] BETTER |
| `mix learned` / `reset learned` | 0.381 [0.347, 0.418]; 0.371 [0.336, 0.410] BETTER BY AT LEAST 15 % | 0.521 [0.484, 0.562]; 0.515 [0.480, 0.553] BETTER BY AT LEAST 15 % | 1.041 [1.020, 1.061]; 1.038 [1.016, 1.060] WORSE | 0.829 [0.812, 0.845]; 0.821 [0.805, 0.838] BETTER BY AT LEAST 15 % |
| `mix learned` / `pool learned` | 0.478 [0.441, 0.519]; 0.466 [0.429, 0.506] BETTER BY AT LEAST 15 % | 0.586 [0.548, 0.625]; 0.570 [0.534, 0.609] BETTER BY AT LEAST 15 % | 1.007 [0.996, 1.019]; 1.007 [0.994, 1.021] UNDECIDED | 0.876 [0.862, 0.891]; 0.868 [0.853, 0.883] BETTER |
| `pool learned` / `reset learned` | 0.796 [0.776, 0.817]; 0.796 [0.773, 0.820] BETTER BY AT LEAST 15 % | 0.890 [0.864, 0.918]; 0.903 [0.882, 0.925] BETTER | 1.033 [1.013, 1.053]; 1.030 [1.011, 1.050] WORSE | 0.946 [0.934, 0.958]; 0.947 [0.935, 0.958] BETTER |
| `mix learned` / `mix rule` | 0.619 [0.575, 0.666]; 0.620 [0.569, 0.676] BETTER BY AT LEAST 15 % | 0.405 [0.369, 0.444]; 0.392 [0.357, 0.431] BETTER BY AT LEAST 15 % | 0.980 [0.956, 1.005]; 0.983 [0.958, 1.008] UNDECIDED | 0.745 [0.717, 0.775]; 0.738 [0.709, 0.769] BETTER BY AT LEAST 15 % |

### S4: 4 of 14 changes are returns, 4 rows, 48 streams

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.502; 0.501 | 0.259; 0.254 | 0.510; 0.512 | 0.333; 0.330 |
| `mix rule` | 0.296; 0.289 | 0.215; 0.214 | 0.517; 0.517 | 0.309; 0.307 |
| `pool rule` | 0.420; 0.417 | 0.242; 0.240 | 0.515; 0.516 | 0.322; 0.319 |
| `reset learned` | 0.469; 0.464 | 0.151; 0.147 | 0.488; 0.493 | 0.260; 0.260 |
| `mix learned` | 0.191; 0.183 | 0.089; 0.082 | 0.513; 0.513 | 0.244; 0.241 |
| `pool learned` | 0.383; 0.380 | 0.137; 0.136 | 0.507; 0.508 | 0.257; 0.256 |
| middle of the box, for reference | 0.725; 0.725 | 0.725; 0.725 | 0.743; 0.743 | 0.738; 0.738 |
| BRPC, best of its configurations | 0.507; 0.505 | 0.190; 0.176 | 0.526; 0.525 | 0.290; 0.282 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 0.978 [0.928, 1.032]; 0.978 [0.928, 1.031] UNDECIDED | 1.340 [1.232, 1.457]; 1.403 [1.286, 1.529] WORSE | 0.968 [0.940, 0.997]; 0.975 [0.945, 1.006] WITHHELD | 1.142 [1.101, 1.183]; 1.164 [1.122, 1.208] WORSE |
| `mix rule` / BRPC | 0.544 [0.486, 0.609]; 0.527 [0.467, 0.594] BETTER BY AT LEAST 15 % | 1.101 [1.002, 1.210]; 1.164 [1.058, 1.282] WORSE | 0.979 [0.949, 1.010]; 0.982 [0.951, 1.014] UNDECIDED | 1.055 [1.015, 1.096]; 1.081 [1.040, 1.123] WORSE |
| `pool rule` / BRPC | 0.809 [0.760, 0.862]; 0.806 [0.757, 0.857] BETTER | 1.251 [1.151, 1.361]; 1.327 [1.219, 1.444] WORSE | 0.977 [0.945, 1.009]; 0.982 [0.949, 1.016] UNDECIDED | 1.101 [1.061, 1.143]; 1.124 [1.083, 1.167] WORSE |
| `reset learned` / BRPC | 0.918 [0.886, 0.951]; 0.912 [0.880, 0.946] BETTER | 0.802 [0.755, 0.852]; 0.837 [0.791, 0.886] BETTER | 0.927 [0.903, 0.950]; 0.937 [0.912, 0.963] BETTER | 0.897 [0.874, 0.920]; 0.922 [0.902, 0.942] BETTER |
| `mix learned` / BRPC | 0.340 [0.296, 0.390]; 0.323 [0.280, 0.373] BETTER BY AT LEAST 15 % | 0.451 [0.402, 0.505]; 0.447 [0.404, 0.496] BETTER BY AT LEAST 15 % | 0.971 [0.944, 1.000]; 0.975 [0.945, 1.005] WITHHELD | 0.839 [0.816, 0.862]; 0.853 [0.831, 0.875] BETTER |
| `pool learned` / BRPC | 0.746 [0.717, 0.777]; 0.743 [0.715, 0.773] BETTER BY AT LEAST 15 % | 0.722 [0.677, 0.770]; 0.768 [0.727, 0.811] BETTER BY AT LEAST 15 % | 0.960 [0.932, 0.989]; 0.966 [0.936, 0.998] BETTER | 0.885 [0.860, 0.910]; 0.908 [0.884, 0.932] BETTER |
| `mix rule` / `reset rule` | 0.556 [0.509, 0.609]; 0.538 [0.487, 0.595] BETTER BY AT LEAST 15 % | 0.822 [0.791, 0.853]; 0.830 [0.799, 0.863] BETTER | 1.011 [0.994, 1.029]; 1.007 [0.987, 1.028] UNDECIDED | 0.924 [0.909, 0.939]; 0.928 [0.911, 0.946] BETTER |
| `mix rule` / `pool rule` | 0.673 [0.620, 0.730]; 0.653 [0.596, 0.716] BETTER BY AT LEAST 15 % | 0.880 [0.857, 0.904]; 0.878 [0.850, 0.907] BETTER | 1.003 [0.989, 1.017]; 1.000 [0.986, 1.014] UNDECIDED | 0.958 [0.947, 0.969]; 0.961 [0.948, 0.974] BETTER |
| `pool rule` / `reset rule` | 0.827 [0.800, 0.856]; 0.824 [0.796, 0.853] BETTER | 0.934 [0.911, 0.957]; 0.946 [0.924, 0.968] BETTER | 1.009 [0.991, 1.027]; 1.007 [0.991, 1.024] UNDECIDED | 0.964 [0.953, 0.976]; 0.966 [0.956, 0.976] BETTER |
| `mix learned` / `reset learned` | 0.370 [0.327, 0.420]; 0.354 [0.311, 0.403] BETTER BY AT LEAST 15 % | 0.562 [0.510, 0.619]; 0.534 [0.485, 0.589] BETTER BY AT LEAST 15 % | 1.049 [1.032, 1.065]; 1.040 [1.022, 1.058] WORSE | 0.936 [0.921, 0.950]; 0.925 [0.911, 0.939] BETTER |
| `mix learned` / `pool learned` | 0.455 [0.404, 0.513]; 0.435 [0.384, 0.491] BETTER BY AT LEAST 15 % | 0.624 [0.571, 0.681]; 0.582 [0.530, 0.640] BETTER BY AT LEAST 15 % | 1.012 [1.003, 1.020]; 1.009 [0.997, 1.020] WITHHELD | 0.948 [0.937, 0.960]; 0.939 [0.926, 0.952] BETTER |
| `pool learned` / `reset learned` | 0.813 [0.791, 0.836]; 0.815 [0.793, 0.837] BETTER BY AT LEAST 15 % | 0.901 [0.869, 0.933]; 0.918 [0.893, 0.943] BETTER | 1.036 [1.019, 1.054]; 1.031 [1.015, 1.048] WORSE | 0.987 [0.975, 0.999]; 0.985 [0.974, 0.996] BETTER |
| `mix learned` / `mix rule` | 0.624 [0.555, 0.702]; 0.614 [0.540, 0.697] BETTER BY AT LEAST 15 % | 0.409 [0.361, 0.463]; 0.384 [0.339, 0.436] BETTER BY AT LEAST 15 % | 0.992 [0.970, 1.015]; 0.993 [0.970, 1.015] UNDECIDED | 0.795 [0.767, 0.825]; 0.789 [0.761, 0.818] BETTER BY AT LEAST 15 % |

### S0: 0 of 14 changes are returns, 4 rows, 48 streams

| arm | FIRST | ALL |
| --- | --- | --- |
| `reset rule` | 0.509; 0.509 | 0.333; 0.331 |
| `mix rule` | 0.519; 0.518 | 0.330; 0.329 |
| `pool rule` | 0.514; 0.514 | 0.331; 0.329 |
| `reset learned` | 0.489; 0.489 | 0.264; 0.262 |
| `mix learned` | 0.514; 0.514 | 0.276; 0.273 |
| `pool learned` | 0.504; 0.505 | 0.271; 0.269 |
| middle of the box, for reference | 0.739; 0.739 | 0.738; 0.738 |
| BRPC, best of its configurations | 0.527; 0.523 | 0.293; 0.283 |

| ratio | FIRST | ALL |
| --- | --- | --- |
| `reset rule` / BRPC | 0.967 [0.942, 0.991]; 0.974 [0.944, 1.005] WITHHELD | 1.132 [1.092, 1.174]; 1.162 [1.120, 1.206] WORSE |
| `mix rule` / BRPC | 0.984 [0.958, 1.011]; 0.989 [0.958, 1.021] UNDECIDED | 1.122 [1.084, 1.160]; 1.155 [1.115, 1.196] WORSE |
| `pool rule` / BRPC | 0.976 [0.948, 1.005]; 0.982 [0.948, 1.017] UNDECIDED | 1.127 [1.089, 1.168]; 1.155 [1.114, 1.197] WORSE |
| `reset learned` / BRPC | 0.929 [0.912, 0.946]; 0.934 [0.912, 0.957] BETTER | 0.902 [0.886, 0.918]; 0.925 [0.908, 0.942] BETTER |
| `mix learned` / BRPC | 0.975 [0.950, 1.000]; 0.982 [0.955, 1.010] UNDECIDED | 0.943 [0.922, 0.963]; 0.962 [0.939, 0.985] BETTER |
| `pool learned` / BRPC | 0.956 [0.932, 0.981]; 0.964 [0.937, 0.991] BETTER | 0.927 [0.907, 0.947]; 0.949 [0.928, 0.970] BETTER |
| `mix rule` / `reset rule` | 1.018 [1.002, 1.035]; 1.016 [0.998, 1.034] WITHHELD | 0.990 [0.977, 1.004]; 0.993 [0.979, 1.008] UNDECIDED |
| `mix rule` / `pool rule` | 1.008 [0.994, 1.022]; 1.007 [0.993, 1.022] UNDECIDED | 0.995 [0.984, 1.005]; 1.000 [0.988, 1.011] UNDECIDED |
| `pool rule` / `reset rule` | 1.010 [0.994, 1.026]; 1.008 [0.993, 1.023] UNDECIDED | 0.996 [0.986, 1.006]; 0.994 [0.984, 1.004] UNDECIDED |
| `mix learned` / `reset learned` | 1.050 [1.035, 1.064]; 1.051 [1.036, 1.066] WORSE | 1.045 [1.031, 1.059]; 1.040 [1.026, 1.055] WORSE |
| `mix learned` / `pool learned` | 1.020 [1.008, 1.031]; 1.019 [1.005, 1.033] WORSE | 1.017 [1.007, 1.028]; 1.014 [1.000, 1.028] WITHHELD |
| `pool learned` / `reset learned` | 1.030 [1.014, 1.046]; 1.031 [1.017, 1.046] WORSE | 1.027 [1.014, 1.040]; 1.026 [1.015, 1.037] WORSE |
| `mix learned` / `mix rule` | 0.991 [0.969, 1.012]; 0.993 [0.972, 1.015] UNDECIDED | 0.840 [0.815, 0.867]; 0.833 [0.808, 0.859] BETTER |

### T4: 4 of 14 changes are returns, 20 rows, 24 streams

| arm | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` | 0.119; 0.118 | 0.059; 0.059 | 0.124; 0.123 | 0.081; 0.081 |
| `mix rule` | 0.051; 0.050 | 0.045; 0.045 | 0.124; 0.123 | 0.075; 0.074 |
| `pool rule` | 0.113; 0.113 | 0.059; 0.059 | 0.124; 0.124 | 0.081; 0.080 |
| `reset learned` | 0.117; 0.116 | 0.052; 0.052 | 0.122; 0.122 | 0.075; 0.075 |
| `mix learned` | 0.043; 0.044 | 0.034; 0.035 | 0.123; 0.122 | 0.069; 0.068 |
| `pool learned` | 0.110; 0.110 | 0.050; 0.051 | 0.123; 0.123 | 0.075; 0.075 |
| middle of the box, for reference | 0.744; 0.744 | 0.744; 0.744 | 0.748; 0.748 | 0.746; 0.746 |
| BRPC, best of its configurations | 0.155; 0.135 | 0.080; 0.074 | 0.161; 0.142 | 0.104; 0.095 |

| ratio | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| `reset rule` / BRPC | 0.742 [0.667, 0.825]; 0.856 [0.796, 0.920] BETTER | 0.715 [0.654, 0.782]; 0.770 [0.708, 0.837] BETTER BY AT LEAST 15 % | 0.761 [0.716, 0.809]; 0.865 [0.813, 0.920] BETTER | 0.780 [0.749, 0.813]; 0.846 [0.810, 0.882] BETTER |
| `mix rule` / BRPC | 0.311 [0.274, 0.353]; 0.355 [0.322, 0.392] BETTER BY AT LEAST 15 % | 0.533 [0.470, 0.604]; 0.568 [0.504, 0.640] BETTER BY AT LEAST 15 % | 0.763 [0.719, 0.810]; 0.867 [0.818, 0.919] BETTER | 0.717 [0.689, 0.746]; 0.777 [0.747, 0.808] BETTER BY AT LEAST 15 % |
| `pool rule` / BRPC | 0.707 [0.637, 0.785]; 0.818 [0.767, 0.872] BETTER | 0.716 [0.654, 0.784]; 0.764 [0.699, 0.835] BETTER BY AT LEAST 15 % | 0.763 [0.720, 0.808]; 0.869 [0.821, 0.921] BETTER | 0.773 [0.743, 0.805]; 0.840 [0.805, 0.877] BETTER |
| `reset learned` / BRPC | 0.730 [0.657, 0.811]; 0.842 [0.787, 0.901] BETTER | 0.637 [0.590, 0.688]; 0.687 [0.635, 0.743] BETTER BY AT LEAST 15 % | 0.751 [0.710, 0.795]; 0.855 [0.809, 0.903] BETTER | 0.727 [0.706, 0.748]; 0.791 [0.764, 0.819] BETTER BY AT LEAST 15 % |
| `mix learned` / BRPC | 0.263 [0.234, 0.297]; 0.305 [0.274, 0.340] BETTER BY AT LEAST 15 % | 0.416 [0.373, 0.464]; 0.444 [0.391, 0.504] BETTER BY AT LEAST 15 % | 0.758 [0.719, 0.800]; 0.861 [0.817, 0.907] BETTER | 0.663 [0.645, 0.681]; 0.721 [0.697, 0.746] BETTER BY AT LEAST 15 % |
| `pool learned` / BRPC | 0.690 [0.622, 0.765]; 0.797 [0.747, 0.849] BETTER BY AT LEAST 15 % | 0.616 [0.566, 0.669]; 0.663 [0.610, 0.721] BETTER BY AT LEAST 15 % | 0.761 [0.722, 0.801]; 0.866 [0.824, 0.910] BETTER | 0.722 [0.703, 0.741]; 0.787 [0.761, 0.814] BETTER BY AT LEAST 15 % |
| `mix rule` / `reset rule` | 0.419 [0.382, 0.460]; 0.415 [0.378, 0.456] BETTER BY AT LEAST 15 % | 0.746 [0.685, 0.812]; 0.737 [0.673, 0.808] BETTER BY AT LEAST 15 % | 1.003 [0.995, 1.012]; 1.002 [0.993, 1.012] UNDECIDED | 0.919 [0.901, 0.937]; 0.919 [0.902, 0.937] BETTER |
| `mix rule` / `pool rule` | 0.440 [0.403, 0.480]; 0.434 [0.400, 0.471] BETTER BY AT LEAST 15 % | 0.744 [0.688, 0.805]; 0.743 [0.683, 0.809] BETTER BY AT LEAST 15 % | 1.000 [0.995, 1.005]; 0.997 [0.992, 1.002] UNDECIDED | 0.927 [0.911, 0.943]; 0.925 [0.910, 0.940] BETTER |
| `pool rule` / `reset rule` | 0.953 [0.917, 0.991]; 0.955 [0.917, 0.995] BETTER | 1.002 [0.980, 1.025]; 0.992 [0.966, 1.019] UNDECIDED | 1.003 [0.993, 1.013]; 1.005 [0.995, 1.015] UNDECIDED | 0.991 [0.980, 1.002]; 0.994 [0.984, 1.004] UNDECIDED |
| `mix learned` / `reset learned` | 0.361 [0.335, 0.389]; 0.362 [0.331, 0.397] BETTER BY AT LEAST 15 % | 0.653 [0.595, 0.717]; 0.647 [0.579, 0.722] BETTER BY AT LEAST 15 % | 1.010 [0.999, 1.021]; 1.007 [0.996, 1.018] UNDECIDED | 0.912 [0.895, 0.930]; 0.911 [0.894, 0.929] BETTER |
| `mix learned` / `pool learned` | 0.382 [0.350, 0.416]; 0.383 [0.346, 0.424] BETTER BY AT LEAST 15 % | 0.676 [0.616, 0.741]; 0.670 [0.602, 0.745] BETTER BY AT LEAST 15 % | 0.997 [0.989, 1.005]; 0.994 [0.986, 1.002] UNDECIDED | 0.918 [0.900, 0.938]; 0.916 [0.897, 0.935] BETTER |
| `pool learned` / `reset learned` | 0.946 [0.908, 0.985]; 0.946 [0.907, 0.987] BETTER | 0.967 [0.939, 0.995]; 0.966 [0.938, 0.994] BETTER | 1.013 [0.999, 1.026]; 1.013 [1.000, 1.026] UNDECIDED | 0.993 [0.983, 1.003]; 0.995 [0.983, 1.007] UNDECIDED |
| `mix learned` / `mix rule` | 0.847 [0.798, 0.899]; 0.860 [0.799, 0.925] BETTER | 0.781 [0.721, 0.845]; 0.782 [0.725, 0.844] BETTER BY AT LEAST 15 % | 0.994 [0.979, 1.008]; 0.993 [0.977, 1.008] UNDECIDED | 0.924 [0.900, 0.949]; 0.928 [0.903, 0.953] BETTER |

### The noise and the changes, ordinary runs, no word

| cell | arm | s^2 / truth in later batches; `learned`: how often its 90 % interval has it | P(birth) at a true change | elsewhere | recorded changes, 14 true | levels | regimes stored at the end, mean over the batches |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S10 | `reset rule` | 0.34 | 0.860 | 0.068 | 23.4 | 5 | 13.7, 7.0 |
| S10 | `mix rule` | 0.34 | 0.891 | 0.082 | 26.6 | 5 | 13.1, 6.9 |
| S10 | `pool rule` | 0.34 | 0.879 | 0.072 | 24.1 | 5 | 13.7, 7.0 |
| S10 | `reset learned` | 1.02, 93 % | 0.882 | 0.009 | 14.8 | 5 | 10.5, 5.9 |
| S10 | `mix learned` | 1.00, 94 % | 0.901 | 0.014 | 14.6 | 5 | 6.7, 4.6 |
| S10 | `pool learned` | 1.02, 93 % | 0.886 | 0.011 | 14.9 | 5 | 10.3, 5.8 |
| S7 | `reset rule` | 0.34 | 0.866 | 0.071 | 23.6 | 8 | 13.9, 7.1 |
| S7 | `mix rule` | 0.34 | 0.883 | 0.076 | 25.3 | 8 | 13.5, 7.0 |
| S7 | `pool rule` | 0.34 | 0.876 | 0.073 | 24.0 | 8 | 14.0, 7.1 |
| S7 | `reset learned` | 1.02, 93 % | 0.891 | 0.009 | 14.9 | 8 | 11.6, 6.2 |
| S7 | `mix learned` | 1.01, 93 % | 0.900 | 0.012 | 14.8 | 8 | 9.1, 5.3 |
| S7 | `pool learned` | 1.02, 93 % | 0.892 | 0.010 | 14.9 | 8 | 11.4, 6.1 |
| S4 | `reset rule` | 0.34 | 0.864 | 0.072 | 24.0 | 11 | 14.5, 7.3 |
| S4 | `mix rule` | 0.34 | 0.866 | 0.068 | 23.9 | 11 | 14.2, 7.2 |
| S4 | `pool rule` | 0.34 | 0.871 | 0.071 | 24.0 | 11 | 14.5, 7.2 |
| S4 | `reset learned` | 1.02, 93 % | 0.887 | 0.009 | 14.9 | 11 | 12.9, 6.6 |
| S4 | `mix learned` | 1.01, 93 % | 0.889 | 0.011 | 14.9 | 11 | 11.4, 6.1 |
| S4 | `pool learned` | 1.02, 93 % | 0.886 | 0.010 | 14.9 | 11 | 12.7, 6.5 |
| S0 | `reset rule` | 0.34 | 0.859 | 0.071 | 23.6 | 15 | 15.0, 7.5 |
| S0 | `mix rule` | 0.34 | 0.844 | 0.060 | 22.2 | 15 | 14.8, 7.3 |
| S0 | `pool rule` | 0.34 | 0.861 | 0.070 | 23.7 | 15 | 14.9, 7.4 |
| S0 | `reset learned` | 1.01, 93 % | 0.871 | 0.009 | 14.9 | 15 | 14.0, 7.0 |
| S0 | `mix learned` | 1.02, 93 % | 0.863 | 0.010 | 15.1 | 15 | 14.0, 7.0 |
| S0 | `pool learned` | 1.02, 93 % | 0.870 | 0.011 | 15.2 | 15 | 14.0, 7.0 |
| T4 | `reset rule` | 0.72 | 0.997 | 0.002 | 14.3 | 11 | 11.1, 6.0 |
| T4 | `mix rule` | 0.72 | 0.997 | 0.006 | 14.6 | 11 | 10.6, 5.8 |
| T4 | `pool rule` | 0.72 | 0.997 | 0.002 | 14.3 | 11 | 11.1, 6.0 |
| T4 | `reset learned` | 1.01, 90 % | 0.997 | 0.000 | 14.0 | 11 | 10.8, 5.8 |
| T4 | `mix learned` | 1.01, 90 % | 0.997 | 0.002 | 14.1 | 11 | 10.4, 5.7 |
| T4 | `pool learned` | 1.01, 90 % | 0.997 | 0.000 | 14.0 | 11 | 10.8, 5.8 |

### The error by coordinate of theta, ordinary runs, no word

| cell | arm | RMSE of t1 .. t5, all batches | from a regime's third batch on | shares of the squared error there, % |
| --- | --- | --- | --- | --- |
| S10 | `reset rule` | 0.30 0.34 0.40 0.31 0.33 | 0.23 0.28 0.35 0.24 0.26 | 15 21 32 15 18 |
| S10 | `mix rule` | 0.24 0.29 0.34 0.25 0.27 | 0.20 0.24 0.30 0.20 0.23 | 14 21 32 14 18 |
| S10 | `pool rule` | 0.27 0.31 0.37 0.29 0.30 | 0.22 0.26 0.33 0.22 0.25 | 14 20 33 15 18 |
| S10 | `reset learned` | 0.23 0.27 0.32 0.24 0.26 | 0.12 0.17 0.25 0.12 0.14 | 10 21 46 10 13 |
| S10 | `mix learned` | 0.17 0.19 0.24 0.16 0.18 | 0.09 0.12 0.19 0.08 0.11 | 11 20 47 9 15 |
| S10 | `pool learned` | 0.20 0.24 0.29 0.21 0.23 | 0.11 0.16 0.23 0.11 0.14 | 10 20 44 10 15 |
| S10 | BRPC | 0.26 0.30 0.35 0.27 0.29 | 0.14 0.19 0.28 0.15 0.16 | 11 20 41 13 14 |
| S7 | `reset rule` | 0.30 0.35 0.39 0.32 0.34 | 0.24 0.28 0.34 0.24 0.26 | 15 21 30 15 18 |
| S7 | `mix rule` | 0.26 0.31 0.34 0.27 0.29 | 0.21 0.25 0.30 0.21 0.24 | 15 21 30 15 19 |
| S7 | `pool rule` | 0.28 0.33 0.37 0.29 0.32 | 0.23 0.27 0.33 0.23 0.25 | 15 21 31 15 18 |
| S7 | `reset learned` | 0.22 0.27 0.31 0.24 0.26 | 0.11 0.16 0.25 0.12 0.14 | 9 20 46 11 15 |
| S7 | `mix learned` | 0.19 0.23 0.26 0.19 0.22 | 0.10 0.14 0.21 0.10 0.13 | 10 20 43 10 16 |
| S7 | `pool learned` | 0.21 0.26 0.30 0.23 0.24 | 0.11 0.16 0.23 0.12 0.14 | 10 20 44 11 16 |
| S7 | BRPC | 0.25 0.30 0.34 0.28 0.29 | 0.15 0.19 0.27 0.17 0.18 | 11 19 38 15 17 |
| S4 | `reset rule` | 0.30 0.34 0.39 0.31 0.34 | 0.24 0.28 0.34 0.24 0.26 | 15 20 30 15 18 |
| S4 | `mix rule` | 0.28 0.33 0.36 0.28 0.31 | 0.22 0.26 0.32 0.22 0.25 | 15 21 31 14 19 |
| S4 | `pool rule` | 0.29 0.34 0.38 0.30 0.32 | 0.23 0.27 0.33 0.23 0.25 | 15 21 31 15 18 |
| S4 | `reset learned` | 0.22 0.27 0.31 0.24 0.26 | 0.11 0.16 0.24 0.12 0.14 | 9 20 45 11 15 |
| S4 | `mix learned` | 0.21 0.26 0.29 0.22 0.24 | 0.11 0.16 0.22 0.11 0.14 | 10 21 42 11 16 |
| S4 | `pool learned` | 0.22 0.27 0.31 0.23 0.25 | 0.11 0.16 0.24 0.12 0.14 | 10 20 43 11 16 |
| S4 | BRPC | 0.25 0.30 0.34 0.28 0.29 | 0.15 0.19 0.27 0.17 0.18 | 11 20 37 15 17 |
| S0 | `reset rule` | 0.30 0.34 0.39 0.31 0.33 | 0.25 0.28 0.34 0.24 0.26 | 16 21 30 15 18 |
| S0 | `mix rule` | 0.30 0.35 0.39 0.30 0.32 | 0.23 0.28 0.33 0.22 0.25 | 15 22 31 14 18 |
| S0 | `pool rule` | 0.30 0.35 0.39 0.31 0.33 | 0.24 0.28 0.33 0.23 0.26 | 16 21 31 14 18 |
| S0 | `reset learned` | 0.23 0.27 0.32 0.24 0.26 | 0.12 0.16 0.25 0.12 0.14 | 10 20 45 11 14 |
| S0 | `mix learned` | 0.24 0.29 0.33 0.25 0.27 | 0.12 0.17 0.25 0.13 0.16 | 11 20 42 11 17 |
| S0 | `pool learned` | 0.24 0.28 0.32 0.25 0.26 | 0.12 0.17 0.25 0.13 0.15 | 10 20 43 11 16 |
| S0 | BRPC | 0.26 0.30 0.34 0.28 0.29 | 0.15 0.20 0.27 0.17 0.18 | 12 20 36 14 17 |
| T4 | `reset rule` | 0.05 0.07 0.14 0.05 0.06 | 0.04 0.05 0.12 0.04 0.05 | 6 13 62 8 11 |
| T4 | `mix rule` | 0.05 0.06 0.13 0.05 0.06 | 0.04 0.05 0.11 0.04 0.05 | 6 12 62 9 11 |
| T4 | `pool rule` | 0.05 0.07 0.14 0.05 0.06 | 0.04 0.05 0.12 0.04 0.05 | 6 12 62 9 11 |
| T4 | `reset learned` | 0.05 0.07 0.13 0.05 0.06 | 0.03 0.04 0.10 0.04 0.04 | 5 12 65 7 10 |
| T4 | `mix learned` | 0.04 0.06 0.12 0.04 0.05 | 0.03 0.04 0.10 0.03 0.04 | 5 12 66 7 10 |
| T4 | `pool learned` | 0.05 0.07 0.13 0.05 0.06 | 0.03 0.04 0.10 0.04 0.04 | 6 12 64 8 10 |
| T4 | BRPC | 0.07 0.09 0.18 0.07 0.08 | 0.05 0.07 0.15 0.05 0.06 | 7 13 62 8 11 |

## The rival's configurations

| cell | score | chosen (geometric mean RMSE, two repetitions) | at an end of its list | best with the paper's motion scale, 0.08 | next other configuration | in the second round | worst of the first round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S10 | RET | B-BRPC-F 16384 h 0.40 noise 0.5 motion 0.04, normalised and clipped (0.490) | hazard 0.4 is the highest; motion 0.04 is the lowest | B-BRPC-F 16384 h 0.40 noise 0.5, normalised and clipped (0.494) | B-BRPC-F 16384 h 0.40 noise 0.5, normalised and clipped (0.494) | 10 | C-BRPC-F 1024 noise rule, raw (0.799) |
| S10 | ALL | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped (0.276) | hazard 0.05 is the lowest; sigma 0.35 is the lowest | B-BRPC-F 16384 h 0.05 noise 0.35, normalised and clipped (0.276) | B-BRPC-F 16384 h 0.10 noise running, normalised and clipped (0.278) | 10 | C-BRPC-F 1024 noise rule, raw (0.629) |
| S7 | RET | B-BRPC-F 16384 h 0.40 noise running motion 0.04, clipped (0.492) | hazard 0.4 is the highest; motion 0.04 is the lowest | B-BRPC-F 16384 h 0.40 noise running, clipped (0.498) | B-BRPC-F 16384 h 0.40 noise running, clipped (0.498) | 10 | C-BRPC-F 1024 noise rule, raw (0.808) |
| S7 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.279) | sigma 0.35 is the lowest | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.279) | B-BRPC-F 16384 h 0.05 noise 0.35, clipped (0.283) | 10 | C-BRPC-F 1024 noise rule, raw (0.662) |
| S4 | RET | C-BRPC-F 16384 noise 0.7, clipped (0.496) | none | C-BRPC-F 16384 noise 0.7, clipped (0.496) | B-BRPC-F 16384 h 0.40 noise running, clipped (0.501) | 9 | C-BRPC-F 1024 noise rule, raw (0.799) |
| S4 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.287) | sigma 0.35 is the lowest | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.287) | B-BRPC-F 16384 h 0.05 noise 0.35, clipped (0.291) | 9 | C-BRPC-F 1024 noise rule, raw (0.650) |
| S0 | ALL | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.281) | sigma 0.35 is the lowest | B-BRPC-F 16384 h 0.10 noise 0.35, normalised and clipped (0.281) | B-BRPC-F 16384 h 0.05 noise 0.35, clipped (0.283) | 5 | C-BRPC-F 1024 noise rule, raw (0.619) |
| T4 | RET | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped (0.155) | motion 0.16 is the highest | C-BRPC-F 16384 noise 1.0, clipped (0.174) | C-BRPC-F 16384 noise 0.7 motion 0.04, clipped (0.165) | 6 | B-BRPC-F 1024 noise rule, normalised (0.714) |
| T4 | ALL | C-BRPC-F 16384 noise 0.7 motion 0.16, clipped (0.102) | motion 0.16 is the highest | C-BRPC-F 16384 noise 0.7, clipped (0.112) | C-BRPC-F 16384 noise 0.7, clipped (0.112) | 6 | B-BRPC-F 1024 noise rule, raw (0.374) |

Numerical breakdowns in the choice, which put a configuration out for that cell: none.

Numerical breakdowns on test streams, theta held at its last valid value: none.

Processor seconds of a run: S10 reset rule 18, mix rule 44, pool rule 18, reset learned 17, mix learned 35, pool learned 17, BRPC as chosen for RET 15, BRPC as chosen for ALL 15; S7 reset rule 19, mix rule 46, pool rule 19, reset learned 17, mix learned 39, pool learned 18, BRPC as chosen for RET 16, BRPC as chosen for ALL 15; S4 reset rule 19, mix rule 48, pool rule 20, reset learned 18, mix learned 45, pool learned 18, BRPC as chosen for RET 4, BRPC as chosen for ALL 16; S0 reset rule 18, mix rule 46, pool rule 19, reset learned 18, mix learned 48, pool learned 18, BRPC as chosen for ALL 17; T4 reset rule 19, mix rule 42, pool rule 19, reset learned 18, mix learned 42, pool learned 19, BRPC as chosen for RET 9, BRPC as chosen for ALL 9.

## What may not be said

No threshold between the shares tested.  Nothing about real plants, drift, approximate returns, other numbers of changes, regime lengths, rows or parameters, other simulators, or the forecast of the response.  Two families are two families, not all.  Not "history beats BRPC" from Q1 alone: only Q2 measures borrowing, and Q3 compares two priors that differ in more than recognition.  Not that BRPC could not do better with settings outside the list.
