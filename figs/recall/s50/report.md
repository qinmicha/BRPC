**4 OF 5 CLAIMS SHOWN.  (1) NOT SHOWN: a loss above 3 % against POP is excluded on the mean of each of the 10 groups, in theta and in the forecasts [mean of Ah0, Bh0, CRP + T / POP 1.012 [0.994, 1.031], needed: upper end at most 1.03; mean of Ar30, Br30, Dr30, CRP + T / POP 1.059 [1.044, 1.074], needed: upper end at most 1.03; Dr30, CRP + T / POP 1.106 [1.066, 1.146], needed: not all of it above 1.03].  (2) SHOWN: it takes less processor time than POP on the mean of each group.  (3) SHOWN: the learned law does no harm where products are not alike: against CRP a loss above 3 % is excluded on the mean where they are spread, and one above 5 % in each cell with two groups.  (4) SHOWN: the forecasts of the standard queue schedules: better than BRPC with four products four times each and with 16 products once each, and in the latter a loss above 3 % against SW is excluded.  (5) SHOWN: reuse: with ten returns it is better than change-point + T, by an estimated 5 % or more, and without returns a loss above 3 % is excluded.**

**KILL RULE, a loss above 3 % against POP not excluded in some group: YES, in: two groups; fixed order.  DECISION: the method stays POP.  SW's transitions are better there: fixed order, and their memory of passages is shown to matter in the fixed order.  Not shown worse, only not excluded: two groups.  Within the 3 % POP is better in: shuffled order 1.012 [1.002, 1.022]; forecasts, products close together 1.004 [1.001, 1.006]; forecasts, A and B, ten returns 1.004 [1.003, 1.006]; the paper says so.**

**ORDER, the ratio in the fixed order over that in the shuffled one.  SHOWN: the value of remembering passages, with the counts that go with them, depends on the order, popular + T / POP 1.054 [1.038, 1.070].  NOT SHOWN: the value of leaving the present label out of a change depends on the order, CRP + T / popular + T 0.993 [0.982, 1.004].  Both together, CRP + T / POP 1.046 [1.031, 1.062].**

**CLOSE PRODUCTS, no claim: in Enear, where products return too and BRPC forecast better than POP in v5.47, CRPS of CRP + T / BRPC is 1.091 [1.063, 1.120]: WORSE.**

**HARM on ALL: CRP + T IS WORSE at 13 of 65 places: Ac10 theta / POP 1.01; Au10 theta / POP 1.03; Ar30 theta / POP 1.03; Br30 theta / POP 1.04; Dr30 theta / POP 1.11; As30 theta / POP 1.03; Dc0 theta / change-point + T 1.01; Ar30 theta / popular + T 1.03; As30 theta / popular + T 1.03; Enear crps / POP 1.00; Ac10 crps / POP 1.00; Bc10 crps / POP 1.00; Enear crps / BRPC 1.09.  Single intervals, not adjusted for their number.**

# v5.50: may the method take the published transitions?

Specification: docs/notes/v550_spec.md.  Commit b34ce41aa5f8, key 2ecaab1b5148.  14.5 processor hours of test jobs.  `CRP + T`: the transitions of Stimberg, Ruttor and Opper (2012) with births from the learned law too; `POP`: the same filter with SW's transitions, which remember passages; `CRP`: without the learned law; `change-point + T`: no return; `popular + T`: SW's restaurant alone, with the learned law: no passages, the present label left out; `SW`: POP without the learned law.  Ratios are `CRP + T` over the other arm; below 1 favours it.

## Against `POP`, the main reading

Mean of the group, families with equal weight.  Theta: RMSE on ALL batches; forecasts: CRPS of every batch but the first.

| group | score | ratio | processor time |
| --- | --- | --- | --- |
| alike, ten returns | theta | 1.004 [0.999, 1.009] UNDECIDED | 0.443 [0.407, 0.483] |
| alike, no returns | theta | 1.000 [0.997, 1.004] UNDECIDED | 0.609 [0.576, 0.645] |
| spread | theta | 1.004 [0.999, 1.009] UNDECIDED | 0.653 [0.627, 0.680] |
| two groups | theta | 1.012 [0.994, 1.031] UNDECIDED | 0.712 [0.677, 0.749] |
| fixed order | theta | 1.059 [1.044, 1.074] WORSE | 0.563 [0.511, 0.620] |
| shuffled order | theta | 1.012 [1.002, 1.022] WORSE | 0.531 [0.487, 0.579] |
| forecasts, products return | crps | 1.002 [1.000, 1.005] UNDECIDED | 0.550 [0.520, 0.580] |
| forecasts, all products new | crps | 1.000 [0.999, 1.000] UNDECIDED | 0.781 [0.757, 0.805] |
| forecasts, products close together | crps | 1.004 [1.001, 1.006] WORSE | 0.157 [0.109, 0.227] |
| forecasts, A and B, ten returns | crps | 1.004 [1.003, 1.006] WORSE | 0.469 [0.417, 0.527] |

## Against the other arms

| group | score | other arm | ratio |
| --- | --- | --- | --- |
| spread | theta | `CRP` | 1.002 [0.989, 1.015] UNDECIDED |
| two groups | theta | `CRP` | 0.902 [0.874, 0.932] BETTER |
| forecasts, products return | crps | `BRPC` | 0.876 [0.865, 0.888] BETTER |
| forecasts, all products new | crps | `BRPC` | 0.930 [0.919, 0.941] BETTER |
| forecasts, all products new | crps | `SW` | 0.959 [0.955, 0.964] BETTER |
| alike, ten returns | theta | `change-point + T` | 0.886 [0.861, 0.911] BETTER |
| alike, no returns | theta | `change-point + T` | 0.994 [0.988, 1.001] UNDECIDED |
| forecasts, products close together | crps | `BRPC` | 1.091 [1.063, 1.120] WORSE |
| forecasts, A and B, ten returns | crps | `BRPC` | 1.013 [0.983, 1.043] UNDECIDED |

## The order of the products

Five alike products, six rounds; the first round, products, inputs and noise are the same in both orders.  RMSE of theta.  Last column: the first ratio over the second, paired by stream; above 1: the second arm gains more in the fixed order.

| compared | what differs | fixed order | shuffled | fixed over shuffled |
| --- | --- | --- | --- | --- |
| `popular + T` / `POP` | the passages, and the counts that go with them | 1.055 [1.040, 1.071] WORSE | 1.001 [0.994, 1.009] UNDECIDED | 1.054 [1.038, 1.070] WORSE |
| `CRP + T` / `popular + T` | the present label among the targets of a change | 1.003 [0.995, 1.012] UNDECIDED | 1.011 [1.002, 1.020] WORSE | 0.993 [0.982, 1.004] UNDECIDED |
| `CRP + T` / `POP` | both | 1.059 [1.044, 1.074] WORSE | 1.012 [1.002, 1.022] WORSE | 1.046 [1.031, 1.062] WORSE |

## RMSE of theta by cell

| cell | what | streams | / `POP` | / other | `CRP + T` | `POP` | `CRP` | `change-point + T` | `SW` | `popular + T` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | four products four times each | 16 | 1.008 [0.976, 1.042] UNDECIDED | - | 0.078 | 0.077 | - | - | - | - |
| Eret | four products four times each | 16 | 1.008 [0.991, 1.026] UNDECIDED | - | 0.115 | 0.114 | - | - | - | - |
| Dnew | 16 products once each | 16 | 0.998 [0.995, 1.001] UNDECIDED | `SW` 0.784 [0.732, 0.840] BETTER | 0.077 | 0.077 | - | - | 0.098 | - |
| Enew | 16 products once each | 16 | 1.000 [0.995, 1.005] UNDECIDED | `SW` 0.876 [0.856, 0.896] BETTER | 0.109 | 0.109 | - | - | 0.124 | - |
| Enear | four products close together | 16 | 0.985 [0.967, 1.002] UNDECIDED | - | 0.060 | 0.061 | - | - | - | - |
| Ac0 | alike, all new | 16 | 1.000 [0.990, 1.011] UNDECIDED | `change-point + T` 0.981 [0.964, 0.998] BETTER | 0.170 | 0.170 | - | 0.173 | - | - |
| Bc0 | alike, all new | 16 | 1.001 [0.996, 1.005] UNDECIDED | `change-point + T` 0.993 [0.986, 1.000] UNDECIDED | 0.148 | 0.148 | - | 0.149 | - | - |
| Dc0 | alike, all new | 16 | 1.000 [0.997, 1.003] UNDECIDED | `change-point + T` 1.010 [1.000, 1.019] WORSE | 0.054 | 0.054 | - | 0.053 | - | - |
| Ac10 | alike, 10 of 14 changes are returns | 16 | 1.006 [1.000, 1.013] WORSE | `change-point + T` 0.954 [0.933, 0.975] BETTER | 0.153 | 0.152 | - | 0.161 | - | - |
| Bc10 | alike, 10 of 14 changes are returns | 16 | 1.007 [0.999, 1.015] UNDECIDED | `change-point + T` 0.879 [0.847, 0.912] BETTER | 0.123 | 0.123 | - | 0.140 | - | - |
| Dc10 | alike, 10 of 14 changes are returns | 16 | 0.999 [0.988, 1.010] UNDECIDED | `change-point + T` 0.829 [0.768, 0.895] BETTER | 0.042 | 0.042 | - | 0.050 | - | - |
| Au0 | spread, all new | 16 | 1.003 [0.996, 1.011] UNDECIDED | `CRP` 1.004 [0.992, 1.016] UNDECIDED | 0.532 | 0.530 | 0.529 | - | - | - |
| Bu0 | spread, all new | 16 | 1.000 [0.996, 1.003] UNDECIDED | `CRP` 1.011 [0.999, 1.023] UNDECIDED | 0.303 | 0.304 | 0.300 | - | - | - |
| Du0 | spread, all new | 16 | 1.000 [0.997, 1.003] UNDECIDED | `CRP` 1.000 [0.973, 1.028] UNDECIDED | 0.108 | 0.108 | 0.108 | - | - | - |
| Au10 | spread, 10 of 14 changes are returns | 16 | 1.028 [1.013, 1.042] WORSE | `CRP` 1.019 [0.995, 1.044] UNDECIDED | 0.358 | 0.348 | 0.350 | - | - | - |
| Bu10 | spread, 10 of 14 changes are returns | 16 | 1.003 [0.996, 1.011] UNDECIDED | `CRP` 1.003 [0.989, 1.016] UNDECIDED | 0.200 | 0.200 | 0.200 | - | - | - |
| Du10 | spread, 10 of 14 changes are returns | 16 | 0.991 [0.965, 1.017] UNDECIDED | `CRP` 0.975 [0.927, 1.026] UNDECIDED | 0.070 | 0.071 | 0.072 | - | - | - |
| Ah0 | two groups, all new | 16 | 1.022 [0.986, 1.058] UNDECIDED | `CRP` 0.927 [0.884, 0.972] BETTER | 0.280 | 0.274 | 0.302 | - | - | - |
| Bh0 | two groups, all new | 16 | 1.003 [0.998, 1.009] UNDECIDED | `CRP` 0.878 [0.837, 0.921] BETTER | 0.174 | 0.174 | 0.197 | - | - | - |
| Ar30 | alike, A B C D E A .., 30 regimes | 16 | 1.035 [1.016, 1.054] WORSE | `popular + T` 1.025 [1.005, 1.046] WORSE | 0.124 | 0.120 | - | - | - | 0.121 |
| Br30 | alike, A B C D E A .., 30 regimes | 16 | 1.038 [1.019, 1.058] WORSE | `popular + T` 0.990 [0.976, 1.005] UNDECIDED | 0.105 | 0.101 | - | - | - | 0.106 |
| Dr30 | alike, A B C D E A .., 30 regimes | 16 | 1.106 [1.066, 1.146] WORSE | `popular + T` 0.995 [0.988, 1.002] UNDECIDED | 0.036 | 0.033 | - | - | - | 0.037 |
| As30 | alike, the rounds shuffled, 30 regimes | 16 | 1.028 [1.002, 1.055] WORSE | `popular + T` 1.033 [1.008, 1.059] WORSE | 0.127 | 0.123 | - | - | - | 0.123 |
| Bs30 | alike, the rounds shuffled, 30 regimes | 16 | 1.007 [0.995, 1.018] UNDECIDED | `popular + T` 1.000 [0.987, 1.013] UNDECIDED | 0.105 | 0.104 | - | - | - | 0.105 |
| Ds30 | alike, the rounds shuffled, 30 regimes | 16 | 1.002 [0.991, 1.014] UNDECIDED | `popular + T` 1.000 [0.993, 1.007] UNDECIDED | 0.038 | 0.038 | - | - | - | 0.038 |

## Where the passages could matter

RET: the first two batches of a return; LATE: its other six; FIRST: the first two of a new product, without the opening one.  Evidence: log density of the stream, nats.  No claim.

| cells | RET | LATE | FIRST |
| --- | --- | --- | --- |
| alike, ten returns | 1.014 [1.002, 1.027] WORSE | 1.011 [0.998, 1.024] UNDECIDED | 1.003 [0.996, 1.009] UNDECIDED |
| alike, no returns | - [-, -] no reading | - [-, -] no reading | 1.003 [0.998, 1.008] UNDECIDED |
| spread | - [-, -] no reading | - [-, -] no reading | 0.997 [0.991, 1.003] UNDECIDED |
| two groups | - [-, -] no reading | - [-, -] no reading | 1.020 [1.005, 1.036] WORSE |
| fixed order | 1.154 [1.123, 1.185] WORSE | 1.044 [1.010, 1.080] WORSE | 0.994 [0.989, 0.999] BETTER |
| shuffled order | 1.020 [1.007, 1.034] WORSE | 1.025 [1.000, 1.050] WORSE | 0.994 [0.989, 0.999] BETTER |

| cell | evidence above `POP` | `CRP + T`: merged | `POP`: merged | `CRP + T`: found | `POP`: found | `CRP + T`: labels | `POP`: labels |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | -1.5 | 0.04 | 0.04 | 0.88 | 0.87 | 6.18 | 6.16 |
| Eret | -1.4 | 0.12 | 0.06 | 0.94 | 0.91 | 5.11 | 5.00 |
| Dnew | 0.2 | 0.06 | 0.05 | - | - | 16.89 | 16.94 |
| Enew | 0.2 | 0.22 | 0.19 | - | - | 15.99 | 16.13 |
| Enear | -3.6 | 0.94 | 0.96 | 0.90 | 0.74 | 1.61 | 2.03 |
| Ac0 | -0.7 | 0.80 | 0.81 | - | - | 5.89 | 5.74 |
| Bc0 | -0.1 | 0.42 | 0.44 | - | - | 12.22 | 12.31 |
| Dc0 | -0.1 | 0.02 | 0.02 | - | - | 15.58 | 15.58 |
| Ac10 | -2.2 | 0.74 | 0.71 | 0.72 | 0.76 | 3.31 | 3.11 |
| Bc10 | -1.9 | 0.41 | 0.38 | 0.85 | 0.85 | 4.62 | 4.67 |
| Dc10 | -0.8 | 0.02 | 0.03 | 0.98 | 0.97 | 5.49 | 5.41 |
| Au0 | 0.9 | 0.16 | 0.13 | - | - | 17.57 | 17.48 |
| Bu0 | -0.1 | 0.03 | 0.04 | - | - | 15.72 | 15.85 |
| Du0 | 0.1 | 0.00 | 0.00 | - | - | 15.64 | 15.44 |
| Au10 | -1.7 | 0.09 | 0.14 | 0.96 | 0.99 | 5.59 | 5.34 |
| Bu10 | -0.9 | 0.00 | 0.00 | 0.98 | 0.99 | 5.15 | 5.16 |
| Du10 | -1.0 | 0.00 | 0.00 | 0.99 | 0.99 | 5.56 | 5.67 |
| Ah0 | -0.9 | 0.65 | 0.69 | - | - | 8.16 | 7.17 |
| Bh0 | 0.1 | 0.29 | 0.33 | - | - | 12.68 | 12.63 |
| Ar30 | -10.4 | 0.72 | 0.77 | 0.79 | 0.74 | 3.36 | 3.26 |
| Br30 | -22.2 | 0.39 | 0.36 | 0.85 | 0.92 | 4.93 | 4.52 |
| Dr30 | -33.9 | 0.05 | 0.02 | 0.97 | 0.97 | 5.75 | 5.57 |
| As30 | -5.2 | 0.66 | 0.73 | 0.72 | 0.68 | 3.75 | 3.63 |
| Bs30 | -1.6 | 0.47 | 0.47 | 0.82 | 0.83 | 4.77 | 4.47 |
| Ds30 | -1.7 | 0.03 | 0.02 | 0.94 | 0.96 | 5.66 | 5.64 |

`merged`: new products that got the label of another one; `found`: returns that found theirs; by the heaviest history at the end.

## The forecasts

FIRST: the first batch of a regime, before which no data tell of the change; NEXT: its second and third; LATE: the others.

| cell | what | batches | / `POP` | / `BRPC` | `CRP + T` | `POP` | `BRPC` | `oracle` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | four products four times each | ALL | 1.003 [0.998, 1.008] UNDECIDED | 0.865 [0.845, 0.886] BETTER | 0.350 | 0.349 | 0.404 | 0.155 |
| Dret | four products four times each | FIRST | 1.009 [1.006, 1.011] WORSE | 1.012 [1.002, 1.022] WORSE | 1.502 | 1.489 | 1.485 | 0.162 |
| Dret | four products four times each | NEXT | 0.999 [0.987, 1.012] UNDECIDED | 0.625 [0.560, 0.698] BETTER | 0.238 | 0.238 | 0.377 | 0.154 |
| Dret | four products four times each | LATE | 0.996 [0.984, 1.008] UNDECIDED | 0.840 [0.806, 0.875] BETTER | 0.179 | 0.179 | 0.213 | 0.154 |
| Eret | four products four times each | ALL | 1.001 [0.999, 1.004] UNDECIDED | 0.887 [0.875, 0.899] BETTER | 0.220 | 0.220 | 0.248 | 0.139 |
| Eret | four products four times each | FIRST | 1.005 [1.002, 1.009] WORSE | 0.961 [0.947, 0.975] BETTER | 0.624 | 0.621 | 0.650 | 0.142 |
| Eret | four products four times each | NEXT | 1.001 [0.992, 1.010] UNDECIDED | 0.782 [0.743, 0.824] BETTER | 0.197 | 0.197 | 0.251 | 0.139 |
| Eret | four products four times each | LATE | 0.998 [0.995, 1.002] UNDECIDED | 0.897 [0.881, 0.912] BETTER | 0.154 | 0.154 | 0.172 | 0.139 |
| Dnew | 16 products once each | ALL | 1.000 [0.999, 1.000] UNDECIDED | 0.916 [0.902, 0.930] BETTER | 0.283 | 0.283 | 0.309 | 0.145 |
| Dnew | 16 products once each | FIRST | 1.001 [1.000, 1.002] WORSE | 0.961 [0.950, 0.973] BETTER | 0.971 | 0.970 | 1.010 | 0.150 |
| Dnew | 16 products once each | NEXT | 0.998 [0.996, 0.999] BETTER | 0.807 [0.756, 0.861] BETTER | 0.244 | 0.244 | 0.302 | 0.144 |
| Dnew | 16 products once each | LATE | 0.999 [0.998, 1.000] UNDECIDED | 0.942 [0.912, 0.973] BETTER | 0.170 | 0.170 | 0.181 | 0.144 |
| Enew | 16 products once each | ALL | 1.000 [0.999, 1.001] UNDECIDED | 0.944 [0.926, 0.962] BETTER | 0.194 | 0.194 | 0.206 | 0.130 |
| Enew | 16 products once each | FIRST | 1.002 [1.001, 1.004] WORSE | 0.977 [0.954, 1.000] UNDECIDED | 0.422 | 0.421 | 0.434 | 0.127 |
| Enew | 16 products once each | NEXT | 0.999 [0.997, 1.002] UNDECIDED | 0.900 [0.857, 0.945] BETTER | 0.199 | 0.199 | 0.221 | 0.130 |
| Enew | 16 products once each | LATE | 0.999 [0.998, 1.000] UNDECIDED | 0.950 [0.936, 0.965] BETTER | 0.150 | 0.150 | 0.158 | 0.130 |
| Enear | four products close together | ALL | 1.004 [1.001, 1.006] WORSE | 1.091 [1.063, 1.120] WORSE | 0.142 | 0.141 | 0.129 | 0.130 |
| Enear | four products close together | FIRST | 0.998 [0.988, 1.008] UNDECIDED | 1.055 [1.015, 1.097] WORSE | 0.140 | 0.140 | 0.132 | 0.128 |
| Enear | four products close together | NEXT | 1.003 [0.998, 1.008] UNDECIDED | 1.080 [1.049, 1.112] WORSE | 0.147 | 0.147 | 0.136 | 0.131 |
| Enear | four products close together | LATE | 1.005 [1.001, 1.009] WORSE | 1.103 [1.072, 1.134] WORSE | 0.140 | 0.139 | 0.126 | 0.130 |
| Ac10 | alike, 10 of 14 changes are returns | ALL | 1.004 [1.001, 1.007] WORSE | 1.017 [0.979, 1.056] UNDECIDED | 0.237 | 0.236 | 0.234 | 0.192 |
| Ac10 | alike, 10 of 14 changes are returns | FIRST | 1.000 [0.988, 1.013] UNDECIDED | 1.015 [0.977, 1.055] UNDECIDED | 0.266 | 0.266 | 0.262 | 0.194 |
| Ac10 | alike, 10 of 14 changes are returns | NEXT | 1.007 [1.001, 1.013] WORSE | 0.990 [0.953, 1.028] UNDECIDED | 0.254 | 0.252 | 0.257 | 0.193 |
| Ac10 | alike, 10 of 14 changes are returns | LATE | 1.004 [1.000, 1.008] UNDECIDED | 1.029 [0.985, 1.075] UNDECIDED | 0.225 | 0.224 | 0.219 | 0.191 |
| Bc10 | alike, 10 of 14 changes are returns | ALL | 1.004 [1.002, 1.006] WORSE | 1.009 [0.961, 1.059] UNDECIDED | 0.261 | 0.260 | 0.257 | 0.197 |
| Bc10 | alike, 10 of 14 changes are returns | FIRST | 1.006 [1.001, 1.011] WORSE | 1.042 [1.014, 1.071] WORSE | 0.407 | 0.404 | 0.392 | 0.195 |
| Bc10 | alike, 10 of 14 changes are returns | NEXT | 1.006 [1.002, 1.009] WORSE | 0.977 [0.917, 1.041] UNDECIDED | 0.279 | 0.278 | 0.285 | 0.197 |
| Bc10 | alike, 10 of 14 changes are returns | LATE | 1.003 [0.999, 1.007] UNDECIDED | 1.008 [0.947, 1.074] UNDECIDED | 0.226 | 0.225 | 0.221 | 0.197 |

`oracle` is told the projection of theta and the residual variance about f there.  A reference, no bound.

| cell | `CRP + T`: coverage of 90 % | `POP`: coverage of 90 % | `BRPC`: coverage of 90 % | `oracle`: coverage of 90 % | `CRP + T`: width | `POP`: width | `BRPC`: width | `oracle`: width | `CRP + T`: minus the log density | `POP`: minus the log density | `BRPC`: minus the log density | `oracle`: minus the log density |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | 0.89 | 0.89 | 0.93 | 0.91 | 2.14 | 2.25 | 3.35 | 0.96 | 0.54 | 0.54 | 0.79 | 0.18 |
| Eret | 0.90 | 0.90 | 0.89 | 0.91 | 1.34 | 1.38 | 1.54 | 0.83 | 0.35 | 0.35 | 0.72 | 0.04 |
| Dnew | 0.90 | 0.90 | 0.89 | 0.91 | 1.72 | 1.72 | 1.67 | 0.87 | 0.59 | 0.59 | 1.09 | 0.08 |
| Enew | 0.91 | 0.91 | 0.91 | 0.91 | 1.22 | 1.22 | 1.24 | 0.77 | 0.33 | 0.32 | 0.38 | -0.04 |
| Enear | 0.92 | 0.92 | 0.93 | 0.91 | 0.87 | 0.88 | 0.84 | 0.76 | 0.04 | 0.03 | -0.05 | -0.04 |
| Ac10 | 0.89 | 0.89 | 0.89 | 0.90 | 1.37 | 1.38 | 1.33 | 1.13 | 0.55 | 0.55 | 0.53 | 0.34 |
| Bc10 | 0.90 | 0.90 | 0.94 | 0.90 | 1.53 | 1.54 | 1.72 | 1.15 | 0.63 | 0.62 | 0.63 | 0.35 |

The chance of a change that a filter expects before the first batch of a regime, and before the others.  For `CRP + T` a change can be a jump to the label it has.

| cell | `CRP + T` | `POP` | `change-point + T` | `SW` |
| --- | --- | --- | --- | --- |
| Dret | 0.12, 0.13 | 0.11, 0.11 | - | - |
| Eret | 0.12, 0.13 | 0.10, 0.11 | - | - |
| Dnew | 0.10, 0.11 | 0.10, 0.10 | - | 0.09, 0.10 |
| Enew | 0.10, 0.10 | 0.09, 0.10 | - | 0.09, 0.10 |
| Enear | 0.04, 0.04 | 0.06, 0.07 | - | - |
| Ac10 | 0.07, 0.07 | 0.06, 0.06 | 0.03, 0.03 | - |
| Bc10 | 0.10, 0.10 | 0.08, 0.09 | 0.07, 0.07 | - |

BRPC has v5.47's configurations, chosen there for CRPS on other streams.  Numerical breakdowns: 0.

| cell | configuration, form |
| --- | --- |
| Dret | B-BRPC-F 16384 h 0.10 noise running motion 0.02, change |
| Eret | B-BRPC-F 16384 h 0.20 noise running motion 0.04, mixture |
| Dnew | B-BRPC-F 16384 h 0.10 noise 0.3 motion 0.04, mixture |
| Enew | B-BRPC-F 16384 h 0.05 noise 0.2, change |
| Enear | B-BRPC-F 16384 h 0.01 noise running motion 0.02, mixture |
| Ac10 | B-BRPC-F 16384 h 0.005 noise 0.35 motion 0.04, normal |
| Bc10 | B-BRPC-F 16384 h 0.01 noise 0.35, mixture |

## Time and budget

Processor seconds of a run, without the forecaster's; effective number of histories; the most labels of any history, of 48; batches, over all runs, before which histories at that cap weighed 1 % or more.

| cell | time / `POP` | `CRP + T`, s | `POP`, s | `CRP`, s | `change-point + T`, s | `SW`, s | `popular + T`, s | `BRPC`, s | `CRP + T`: histories | `POP`: histories | `CRP + T`: most labels | `POP`: most labels | `CRP + T`: batches at the cap | `POP`: batches at the cap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dret | 0.521 [0.476, 0.571] | 15 | 28 | - | - | - | - | 25 | 44 | 35 | 11 | 11 | 0 | 0 |
| Eret | 0.579 [0.542, 0.620] | 22 | 37 | - | - | - | - | 26 | 52 | 39 | 11 | 11 | 0 | 0 |
| Dnew | 0.767 [0.735, 0.800] | 20 | 25 | - | - | 32 | - | 25 | 24 | 20 | 25 | 24 | 0 | 0 |
| Enew | 0.795 [0.757, 0.835] | 28 | 35 | - | - | 48 | - | 27 | 44 | 41 | 24 | 26 | 0 | 0 |
| Enear | 0.157 [0.109, 0.227] | 25 | 131 | - | - | - | - | 35 | 12 | 32 | 6 | 6 | 0 | 0 |
| Ac0 | 0.564 [0.496, 0.643] | 19 | 35 | - | 15 | - | - | - | 22 | 22 | 23 | 20 | 0 | 0 |
| Bc0 | 0.641 [0.595, 0.691] | 15 | 24 | - | 11 | - | - | - | 35 | 33 | 22 | 24 | 0 | 0 |
| Dc0 | 0.625 [0.568, 0.688] | 17 | 27 | - | 19 | - | - | - | 7 | 5 | 22 | 21 | 0 | 0 |
| Ac10 | 0.458 [0.371, 0.564] | 19 | 39 | - | 18 | - | - | 28 | 21 | 23 | 10 | 11 | 0 | 0 |
| Bc10 | 0.481 [0.427, 0.542] | 16 | 33 | - | 12 | - | - | 22 | 42 | 35 | 14 | 15 | 0 | 0 |
| Dc10 | 0.395 [0.352, 0.444] | 14 | 34 | - | 19 | - | - | - | 27 | 13 | 10 | 11 | 0 | 0 |
| Au0 | 0.937 [0.878, 1.001] | 13 | 14 | 10 | - | - | - | - | 44 | 45 | 31 | 27 | 0 | 0 |
| Bu0 | 0.784 [0.763, 0.805] | 7 | 9 | 6 | - | - | - | - | 30 | 28 | 21 | 21 | 0 | 0 |
| Du0 | 0.707 [0.644, 0.776] | 10 | 15 | 10 | - | - | - | - | 36 | 35 | 21 | 20 | 0 | 0 |
| Au10 | 0.723 [0.654, 0.800] | 13 | 17 | 9 | - | - | - | - | 30 | 25 | 12 | 12 | 0 | 0 |
| Bu10 | 0.496 [0.452, 0.544] | 6 | 12 | 5 | - | - | - | - | 37 | 11 | 10 | 9 | 0 | 0 |
| Du10 | 0.415 [0.365, 0.473] | 10 | 23 | 7 | - | - | - | - | 47 | 15 | 9 | 9 | 0 | 0 |
| Ah0 | 0.725 [0.664, 0.791] | 19 | 26 | 14 | - | - | - | - | 27 | 26 | 22 | 19 | 0 | 0 |
| Bh0 | 0.699 [0.659, 0.742] | 11 | 16 | 10 | - | - | - | - | 25 | 25 | 22 | 20 | 0 | 0 |
| Ar30 | 0.469 [0.365, 0.602] | 42 | 86 | - | - | - | 90 | - | 43 | 53 | 10 | 9 | 0 | 0 |
| Br30 | 0.630 [0.544, 0.731] | 40 | 64 | - | - | - | 81 | - | 66 | 67 | 13 | 12 | 0 | 0 |
| Dr30 | 0.604 [0.558, 0.653] | 30 | 50 | - | - | - | 83 | - | 71 | 15 | 12 | 12 | 0 | 0 |
| As30 | 0.507 [0.404, 0.636] | 45 | 86 | - | - | - | 89 | - | 47 | 49 | 12 | 10 | 0 | 0 |
| Bs30 | 0.574 [0.522, 0.632] | 40 | 70 | - | - | - | 80 | - | 76 | 66 | 18 | 14 | 0 | 0 |
| Ds30 | 0.516 [0.463, 0.574] | 32 | 59 | - | - | - | 80 | - | 65 | 55 | 11 | 11 | 0 | 0 |

## The queue against the physical products, no claim

| cell | / `POP` | `CRP + T` | `POP` |
| --- | --- | --- | --- |
| Dret | 1.001 [0.992, 1.009] UNDECIDED | 0.185 | 0.185 |
| Eret | 1.000 [0.997, 1.002] UNDECIDED | 0.353 | 0.354 |
| Dnew | 0.999 [0.999, 1.000] BETTER | 0.185 | 0.185 |
| Enew | 1.000 [0.999, 1.001] UNDECIDED | 0.359 | 0.359 |
| Enear | 0.996 [0.992, 1.001] UNDECIDED | 0.340 | 0.342 |
| Dc0 | 1.000 [0.999, 1.000] UNDECIDED | 0.150 | 0.150 |
| Dc10 | 0.999 [0.998, 1.000] UNDECIDED | 0.146 | 0.146 |
| Du0 | 1.000 [0.999, 1.002] UNDECIDED | 0.180 | 0.180 |
| Du10 | 0.998 [0.993, 1.002] UNDECIDED | 0.163 | 0.163 |
| Dr30 | 1.007 [1.003, 1.011] WORSE | 0.146 | 0.145 |
| Ds30 | 1.000 [0.999, 1.001] UNDECIDED | 0.146 | 0.146 |

## What may not be said

That the two transition models are the same: a loss above 3 % is excluded, or it is not.  That passages never matter: one fixed order was tried, with five alike products.  That the passages alone make a difference: the counts of the restaurant change with them.  That the transitions are ours: they are published; only the filter, the calibration and the learned births are not theirs.  That the runs are the authors' program.  That a claim not shown is false.  That it forecasts better than BRPC wherever products return: claim 4 is about two standard schedules of the queue, and in Enear products return too.  The times are this computer's, both arms in the same job.
