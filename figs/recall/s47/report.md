**ALL 3 CLAIMS HOLD: (1) where products return POP forecasts the response better than BRPC; (2) where every product is new a loss above 3 % against SW is excluded; (3) where every product is new POP forecasts the response better than BRPC.**

**KILL RULE, claims 1 and 2 must both hold: they do.  POP forecasts better than BRPC where products return, and a loss above 3 % against SW is excluded where all are new.**

**HARM, CRPS: POP IS WORSE at 6 of 84 places: Enear ALL / BRPC 1.09; Ac10 FIRST / SW 1.02; Bc10 FIRST / SW 1.01; Enear FIRST / BRPC 1.07; Enear NEXT / BRPC 1.08; Enear LATE / BRPC 1.10.  Single intervals, not adjusted for their number.**

# v5.47: who forecasts the response of the next batch better?

Specification: docs/notes/v547_spec.md.  Commit 9c096e090d24, key cba7ceafa16d.  9.9 processor hours of test jobs.  Every forecast is made before the batch, for its inputs, row by row.  Ratios below 1 favour POP.

ALL: every batch but the opening one.  FIRST: the first batch of a regime, before which no data tell of the change; NEXT: its second and third; LATE: the others.

## CRPS, means over cells

D and E have the same weight, and so have A and B.  The claims are about the first two lines of ALL.

| batches | cells | POP / `SW` | POP / `mix learned` | POP / `BRPC` |
| --- | --- | --- | --- | --- |
| ALL | Dret, Eret | 0.996 [0.995, 0.998] BETTER | 0.988 [0.984, 0.993] BETTER | 0.866 [0.855, 0.877] BETTER |
| ALL | Dnew, Enew | 0.957 [0.953, 0.961] BETTER | 0.990 [0.987, 0.994] BETTER | 0.934 [0.925, 0.942] BETTER |
| ALL | Enear | 0.998 [0.996, 1.000] BETTER | 0.988 [0.982, 0.994] BETTER | 1.089 [1.069, 1.110] WORSE |
| ALL | Ac10, Bc10 | 0.983 [0.980, 0.986] BETTER | 0.973 [0.967, 0.979] BETTER | 0.978 [0.958, 0.998] BETTER |
| FIRST | Dret, Eret | 0.999 [0.998, 1.000] UNDECIDED | 0.986 [0.981, 0.992] BETTER | 0.972 [0.962, 0.982] BETTER |
| FIRST | Dnew, Enew | 0.994 [0.992, 0.996] BETTER | 0.997 [0.993, 1.001] UNDECIDED | 0.977 [0.968, 0.985] BETTER |
| FIRST | Enear | 1.003 [0.998, 1.008] UNDECIDED | 0.955 [0.934, 0.977] BETTER | 1.071 [1.036, 1.107] WORSE |
| FIRST | Ac10, Bc10 | 1.018 [1.010, 1.026] WORSE | 0.979 [0.967, 0.991] BETTER | 0.990 [0.966, 1.015] UNDECIDED |
| NEXT | Dret, Eret | 0.987 [0.979, 0.995] BETTER | 0.969 [0.954, 0.985] BETTER | 0.680 [0.654, 0.706] BETTER |
| NEXT | Dnew, Enew | 0.898 [0.887, 0.909] BETTER | 0.977 [0.967, 0.987] BETTER | 0.843 [0.816, 0.872] BETTER |
| NEXT | Enear | 1.000 [0.997, 1.004] UNDECIDED | 0.982 [0.973, 0.992] BETTER | 1.077 [1.052, 1.103] WORSE |
| NEXT | Ac10, Bc10 | 0.983 [0.972, 0.993] BETTER | 0.967 [0.955, 0.978] BETTER | 0.968 [0.940, 0.998] BETTER |
| LATE | Dret, Eret | 0.998 [0.995, 1.000] BETTER | 1.002 [0.992, 1.011] UNDECIDED | 0.866 [0.847, 0.886] BETTER |
| LATE | Dnew, Enew | 0.964 [0.960, 0.969] BETTER | 0.992 [0.988, 0.996] BETTER | 0.960 [0.952, 0.968] BETTER |
| LATE | Enear | 0.996 [0.993, 0.998] BETTER | 0.997 [0.990, 1.004] UNDECIDED | 1.099 [1.076, 1.121] WORSE |
| LATE | Ac10, Bc10 | 0.974 [0.969, 0.979] BETTER | 0.973 [0.965, 0.980] BETTER | 0.978 [0.955, 1.001] UNDECIDED |

## CRPS by cell

| cell | what | batches | POP / `SW` | POP / `mix learned` | POP / `BRPC` |
| --- | --- | --- | --- | --- | --- |
| Dret | four products, four times each | ALL | 0.996 [0.994, 0.999] BETTER | 0.987 [0.981, 0.994] BETTER | 0.842 [0.825, 0.859] BETTER |
| Dret | four products, four times each | FIRST | 1.000 [0.999, 1.002] UNDECIDED | 0.986 [0.978, 0.994] BETTER | 1.001 [0.992, 1.010] UNDECIDED |
| Dret | four products, four times each | NEXT | 0.984 [0.969, 0.998] BETTER | 0.968 [0.940, 0.998] BETTER | 0.588 [0.547, 0.631] BETTER |
| Dret | four products, four times each | LATE | 0.996 [0.993, 0.999] BETTER | 1.002 [0.985, 1.019] UNDECIDED | 0.821 [0.790, 0.854] BETTER |
| Eret | four products, four times each | ALL | 0.997 [0.994, 0.999] BETTER | 0.989 [0.983, 0.995] BETTER | 0.891 [0.877, 0.905] BETTER |
| Eret | four products, four times each | FIRST | 0.998 [0.996, 1.000] UNDECIDED | 0.986 [0.978, 0.995] BETTER | 0.944 [0.926, 0.962] BETTER |
| Eret | four products, four times each | NEXT | 0.990 [0.983, 0.998] BETTER | 0.971 [0.956, 0.985] BETTER | 0.786 [0.761, 0.811] BETTER |
| Eret | four products, four times each | LATE | 0.999 [0.995, 1.003] UNDECIDED | 1.001 [0.993, 1.009] UNDECIDED | 0.913 [0.890, 0.938] BETTER |
| Dnew | 16 products, once each | ALL | 0.952 [0.945, 0.959] BETTER | 0.991 [0.985, 0.997] BETTER | 0.918 [0.903, 0.933] BETTER |
| Dnew | 16 products, once each | FIRST | 0.996 [0.992, 0.999] BETTER | 1.005 [1.000, 1.009] UNDECIDED | 0.979 [0.969, 0.990] BETTER |
| Dnew | 16 products, once each | NEXT | 0.874 [0.855, 0.893] BETTER | 0.972 [0.955, 0.990] BETTER | 0.787 [0.743, 0.834] BETTER |
| Dnew | 16 products, once each | LATE | 0.962 [0.957, 0.968] BETTER | 0.990 [0.985, 0.996] BETTER | 0.955 [0.944, 0.966] BETTER |
| Enew | 16 products, once each | ALL | 0.961 [0.958, 0.965] BETTER | 0.989 [0.985, 0.994] BETTER | 0.950 [0.941, 0.959] BETTER |
| Enew | 16 products, once each | FIRST | 0.992 [0.989, 0.995] BETTER | 0.990 [0.983, 0.997] BETTER | 0.974 [0.960, 0.988] BETTER |
| Enew | 16 products, once each | NEXT | 0.923 [0.911, 0.935] BETTER | 0.981 [0.969, 0.993] BETTER | 0.904 [0.872, 0.936] BETTER |
| Enew | 16 products, once each | LATE | 0.966 [0.960, 0.973] BETTER | 0.994 [0.987, 1.000] BETTER | 0.964 [0.952, 0.977] BETTER |
| Enear | four products close together, four times each | ALL | 0.998 [0.996, 1.000] BETTER | 0.988 [0.982, 0.994] BETTER | 1.089 [1.069, 1.110] WORSE |
| Enear | four products close together, four times each | FIRST | 1.003 [0.998, 1.008] UNDECIDED | 0.955 [0.934, 0.977] BETTER | 1.071 [1.036, 1.107] WORSE |
| Enear | four products close together, four times each | NEXT | 1.000 [0.997, 1.004] UNDECIDED | 0.982 [0.973, 0.992] BETTER | 1.077 [1.052, 1.103] WORSE |
| Enear | four products close together, four times each | LATE | 0.996 [0.993, 0.998] BETTER | 0.997 [0.990, 1.004] UNDECIDED | 1.099 [1.076, 1.121] WORSE |
| Ac10 | products alike, 10 of 14 changes are returns | ALL | 0.989 [0.985, 0.993] BETTER | 0.982 [0.975, 0.988] BETTER | 0.974 [0.946, 1.003] UNDECIDED |
| Ac10 | products alike, 10 of 14 changes are returns | FIRST | 1.022 [1.008, 1.036] WORSE | 0.978 [0.961, 0.994] BETTER | 0.981 [0.939, 1.025] UNDECIDED |
| Ac10 | products alike, 10 of 14 changes are returns | NEXT | 0.999 [0.989, 1.009] UNDECIDED | 0.979 [0.967, 0.991] BETTER | 0.963 [0.931, 0.995] BETTER |
| Ac10 | products alike, 10 of 14 changes are returns | LATE | 0.978 [0.972, 0.984] BETTER | 0.983 [0.973, 0.994] BETTER | 0.978 [0.946, 1.010] UNDECIDED |
| Bc10 | products alike, 10 of 14 changes are returns | ALL | 0.977 [0.971, 0.983] BETTER | 0.964 [0.954, 0.974] BETTER | 0.982 [0.952, 1.013] UNDECIDED |
| Bc10 | products alike, 10 of 14 changes are returns | FIRST | 1.014 [1.004, 1.023] WORSE | 0.981 [0.963, 1.000] BETTER | 0.999 [0.976, 1.023] UNDECIDED |
| Bc10 | products alike, 10 of 14 changes are returns | NEXT | 0.966 [0.948, 0.985] BETTER | 0.954 [0.934, 0.975] BETTER | 0.974 [0.925, 1.026] UNDECIDED |
| Bc10 | products alike, 10 of 14 changes are returns | LATE | 0.970 [0.962, 0.978] BETTER | 0.962 [0.949, 0.974] BETTER | 0.978 [0.942, 1.014] UNDECIDED |

| cell | batches | `POP` | `SW` | `mix learned` | `BRPC` | `oracle` |
| --- | --- | --- | --- | --- | --- | --- |
| Dret | ALL | 0.350 | 0.352 | 0.355 | 0.416 | 0.153 |
| Dret | FIRST | 1.511 | 1.511 | 1.533 | 1.510 | 0.155 |
| Dret | NEXT | 0.237 | 0.241 | 0.246 | 0.402 | 0.152 |
| Dret | LATE | 0.178 | 0.178 | 0.177 | 0.217 | 0.153 |
| Eret | ALL | 0.224 | 0.225 | 0.227 | 0.252 | 0.139 |
| Eret | FIRST | 0.648 | 0.649 | 0.657 | 0.687 | 0.144 |
| Eret | NEXT | 0.197 | 0.199 | 0.203 | 0.250 | 0.142 |
| Eret | LATE | 0.156 | 0.156 | 0.155 | 0.170 | 0.137 |
| Dnew | ALL | 0.272 | 0.286 | 0.275 | 0.296 | 0.141 |
| Dnew | FIRST | 0.894 | 0.898 | 0.890 | 0.913 | 0.143 |
| Dnew | NEXT | 0.251 | 0.288 | 0.258 | 0.319 | 0.142 |
| Dnew | LATE | 0.164 | 0.170 | 0.166 | 0.172 | 0.140 |
| Enew | ALL | 0.193 | 0.201 | 0.195 | 0.203 | 0.129 |
| Enew | FIRST | 0.436 | 0.440 | 0.441 | 0.449 | 0.134 |
| Enew | NEXT | 0.194 | 0.210 | 0.197 | 0.215 | 0.131 |
| Enew | LATE | 0.148 | 0.153 | 0.149 | 0.153 | 0.128 |
| Enear | ALL | 0.142 | 0.142 | 0.144 | 0.130 | 0.129 |
| Enear | FIRST | 0.147 | 0.147 | 0.154 | 0.137 | 0.131 |
| Enear | NEXT | 0.147 | 0.147 | 0.150 | 0.136 | 0.128 |
| Enear | LATE | 0.139 | 0.140 | 0.139 | 0.126 | 0.129 |
| Ac10 | ALL | 0.245 | 0.247 | 0.249 | 0.252 | 0.198 |
| Ac10 | FIRST | 0.281 | 0.276 | 0.288 | 0.289 | 0.196 |
| Ac10 | NEXT | 0.258 | 0.259 | 0.264 | 0.269 | 0.195 |
| Ac10 | LATE | 0.232 | 0.237 | 0.236 | 0.238 | 0.200 |
| Bc10 | ALL | 0.258 | 0.264 | 0.268 | 0.262 | 0.192 |
| Bc10 | FIRST | 0.412 | 0.407 | 0.419 | 0.414 | 0.194 |
| Bc10 | NEXT | 0.282 | 0.292 | 0.296 | 0.290 | 0.193 |
| Bc10 | LATE | 0.219 | 0.226 | 0.228 | 0.223 | 0.191 |

`oracle` is told the projection of theta and the residual variance about f there, and forecasts a normal law.  It is a reference, no bound: who learns the simulator's error can do better.

BRPC's own forecast has no mass on a regime that begins with the batch: its youngest expert has seen the batch before.  Our filters' have.  The form `change`, our addition, gives BRPC that mass too; the choice by CRPS decides, see the configurations.  This matters in the rows FIRST.

## RMSE of theta in the same runs

No claim.  **BRPC is tuned for the forecast here, so this is not its best theta.**  Projection: where the simulator fits best; physical: what the queue was built with.  Every batch, BRPC normalised and clipped.

| cells | target | POP / `SW` | POP / `mix learned` | POP / `BRPC` |
| --- | --- | --- | --- | --- |
| Dret | projection | 0.919 [0.873, 0.968] BETTER | 0.966 [0.882, 1.057] UNDECIDED | 0.489 [0.435, 0.550] BETTER |
| Eret | projection | 0.981 [0.966, 0.996] BETTER | 0.983 [0.947, 1.019] UNDECIDED | 0.696 [0.629, 0.770] BETTER |
| Dnew | projection | 0.801 [0.761, 0.843] BETTER | 0.951 [0.927, 0.975] BETTER | 0.658 [0.605, 0.715] BETTER |
| Enew | projection | 0.883 [0.865, 0.901] BETTER | 0.976 [0.954, 0.997] BETTER | 0.791 [0.755, 0.829] BETTER |
| Enear | projection | 0.997 [0.981, 1.012] UNDECIDED | 0.991 [0.959, 1.024] UNDECIDED | 1.002 [0.941, 1.066] UNDECIDED |
| Ac10 | projection | 0.893 [0.855, 0.934] BETTER | 0.920 [0.854, 0.991] BETTER | 0.698 [0.594, 0.821] BETTER |
| Bc10 | projection | 0.914 [0.885, 0.944] BETTER | 0.903 [0.879, 0.928] BETTER | 0.834 [0.793, 0.877] BETTER |
| mean of Dret, Eret | projection | 0.949 [0.924, 0.975] BETTER | 0.974 [0.928, 1.022] UNDECIDED | 0.583 [0.541, 0.629] BETTER |
| mean of Dnew, Enew | projection | 0.841 [0.819, 0.864] BETTER | 0.963 [0.948, 0.979] BETTER | 0.721 [0.688, 0.756] BETTER |
| mean of Ac10, Bc10 | projection | 0.903 [0.880, 0.928] BETTER | 0.911 [0.877, 0.948] BETTER | 0.763 [0.702, 0.830] BETTER |
| Dret | physical | 0.985 [0.974, 0.996] BETTER | 0.967 [0.948, 0.987] BETTER | 0.816 [0.792, 0.840] BETTER |
| Eret | physical | 1.001 [0.997, 1.005] UNDECIDED | 0.991 [0.983, 0.998] BETTER | 0.929 [0.912, 0.946] BETTER |
| Dnew | physical | 0.955 [0.944, 0.966] BETTER | 0.982 [0.976, 0.988] BETTER | 0.911 [0.892, 0.929] BETTER |
| Enew | physical | 0.985 [0.982, 0.989] BETTER | 0.991 [0.986, 0.996] BETTER | 0.960 [0.952, 0.968] BETTER |
| Enear | physical | 1.001 [0.999, 1.003] UNDECIDED | 0.997 [0.990, 1.005] UNDECIDED | 1.007 [0.998, 1.017] UNDECIDED |
| mean of Dret, Eret | physical | 0.993 [0.987, 0.999] BETTER | 0.979 [0.968, 0.989] BETTER | 0.870 [0.856, 0.885] BETTER |
| mean of Dnew, Enew | physical | 0.970 [0.964, 0.976] BETTER | 0.987 [0.983, 0.990] BETTER | 0.935 [0.925, 0.945] BETTER |

## RMSE of the forecast mean

| cell | POP / `SW` | POP / `mix learned` | POP / `BRPC` |
| --- | --- | --- | --- |
| Dret | 0.996 [0.992, 0.999] BETTER | 0.996 [0.990, 1.002] UNDECIDED | 0.889 [0.876, 0.903] BETTER |
| Eret | 0.996 [0.993, 1.000] UNDECIDED | 0.993 [0.984, 1.002] UNDECIDED | 0.893 [0.873, 0.913] BETTER |
| Dnew | 0.941 [0.928, 0.956] BETTER | 0.990 [0.983, 0.997] BETTER | 0.899 [0.879, 0.920] BETTER |
| Enew | 0.964 [0.958, 0.971] BETTER | 0.988 [0.982, 0.993] BETTER | 0.933 [0.921, 0.944] BETTER |
| Enear | 0.996 [0.991, 1.002] UNDECIDED | 0.986 [0.979, 0.994] BETTER | 1.085 [1.059, 1.110] WORSE |
| Ac10 | 0.990 [0.986, 0.994] BETTER | 0.980 [0.974, 0.987] BETTER | 0.970 [0.943, 0.998] BETTER |
| Bc10 | 0.974 [0.965, 0.983] BETTER | 0.961 [0.949, 0.972] BETTER | 0.978 [0.948, 1.008] UNDECIDED |

| cells | POP / `SW` | POP / `mix learned` | POP / `BRPC` |
| --- | --- | --- | --- |
| Dret, Eret | 0.996 [0.994, 0.999] BETTER | 0.995 [0.989, 1.000] BETTER | 0.891 [0.879, 0.903] BETTER |
| Dnew, Enew | 0.953 [0.945, 0.960] BETTER | 0.989 [0.984, 0.993] BETTER | 0.916 [0.904, 0.927] BETTER |
| Enear | 0.996 [0.991, 1.002] UNDECIDED | 0.986 [0.979, 0.994] BETTER | 1.085 [1.059, 1.110] WORSE |
| Ac10, Bc10 | 0.982 [0.977, 0.987] BETTER | 0.970 [0.964, 0.977] BETTER | 0.974 [0.954, 0.994] BETTER |

## The central 90 % interval: coverage, mean width

| cell | batches | `POP` | `SW` | `mix learned` | `BRPC` | `oracle` |
| --- | --- | --- | --- | --- | --- | --- |
| Dret | ALL | 0.89, 2.32 | 0.89, 2.37 | 0.90, 2.22 | 0.93, 3.40 | 0.92, 0.96 |
| Dret | FIRST | 0.48, 2.18 | 0.49, 2.22 | 0.45, 2.04 | 0.62, 3.36 | 0.93, 0.96 |
| Dret | NEXT | 0.94, 2.57 | 0.94, 2.64 | 0.96, 2.58 | 0.97, 3.68 | 0.92, 0.96 |
| Dret | LATE | 0.95, 2.24 | 0.95, 2.29 | 0.96, 2.10 | 0.98, 3.29 | 0.92, 0.96 |
| Eret | ALL | 0.90, 1.39 | 0.90, 1.41 | 0.91, 1.40 | 0.90, 1.53 | 0.91, 0.83 |
| Eret | FIRST | 0.57, 1.30 | 0.58, 1.31 | 0.55, 1.29 | 0.56, 1.47 | 0.90, 0.83 |
| Eret | NEXT | 0.94, 1.54 | 0.94, 1.58 | 0.95, 1.61 | 0.92, 1.70 | 0.91, 0.83 |
| Eret | LATE | 0.95, 1.34 | 0.95, 1.36 | 0.96, 1.34 | 0.95, 1.48 | 0.91, 0.83 |
| Dnew | ALL | 0.90, 1.69 | 0.91, 2.11 | 0.91, 1.73 | 0.90, 1.65 | 0.91, 0.85 |
| Dnew | FIRST | 0.47, 1.48 | 0.53, 1.82 | 0.47, 1.49 | 0.44, 1.48 | 0.91, 0.85 |
| Dnew | NEXT | 0.95, 2.06 | 0.95, 2.63 | 0.96, 2.15 | 0.93, 2.08 | 0.91, 0.85 |
| Dnew | LATE | 0.96, 1.58 | 0.97, 1.96 | 0.97, 1.60 | 0.97, 1.51 | 0.91, 0.85 |
| Enew | ALL | 0.92, 1.21 | 0.92, 1.31 | 0.92, 1.24 | 0.91, 1.24 | 0.91, 0.77 |
| Enew | FIRST | 0.62, 1.10 | 0.64, 1.17 | 0.61, 1.11 | 0.60, 1.17 | 0.90, 0.77 |
| Enew | NEXT | 0.94, 1.41 | 0.94, 1.57 | 0.95, 1.45 | 0.93, 1.39 | 0.91, 0.77 |
| Enew | LATE | 0.96, 1.15 | 0.96, 1.24 | 0.97, 1.18 | 0.96, 1.19 | 0.92, 0.77 |
| Enear | ALL | 0.92, 0.89 | 0.92, 0.89 | 0.92, 0.91 | 0.93, 0.85 | 0.91, 0.77 |
| Enear | FIRST | 0.90, 0.87 | 0.90, 0.87 | 0.89, 0.89 | 0.91, 0.84 | 0.90, 0.77 |
| Enear | NEXT | 0.92, 0.94 | 0.92, 0.94 | 0.92, 0.97 | 0.93, 0.88 | 0.91, 0.77 |
| Enear | LATE | 0.92, 0.87 | 0.92, 0.88 | 0.93, 0.90 | 0.93, 0.85 | 0.91, 0.77 |
| Ac10 | ALL | 0.90, 1.43 | 0.90, 1.44 | 0.91, 1.52 | 0.87, 1.36 | 0.90, 1.15 |
| Ac10 | FIRST | 0.85, 1.39 | 0.85, 1.41 | 0.85, 1.47 | 0.81, 1.34 | 0.90, 1.15 |
| Ac10 | NEXT | 0.89, 1.48 | 0.89, 1.48 | 0.90, 1.57 | 0.86, 1.40 | 0.91, 1.15 |
| Ac10 | LATE | 0.91, 1.42 | 0.91, 1.43 | 0.92, 1.51 | 0.89, 1.36 | 0.90, 1.15 |
| Bc10 | ALL | 0.89, 1.51 | 0.89, 1.53 | 0.91, 1.67 | 0.94, 1.75 | 0.90, 1.12 |
| Bc10 | FIRST | 0.73, 1.41 | 0.74, 1.43 | 0.75, 1.55 | 0.79, 1.70 | 0.90, 1.12 |
| Bc10 | NEXT | 0.89, 1.68 | 0.88, 1.70 | 0.91, 1.85 | 0.93, 1.84 | 0.90, 1.12 |
| Bc10 | LATE | 0.92, 1.46 | 0.92, 1.49 | 0.94, 1.62 | 0.97, 1.72 | 0.91, 1.12 |

## Minus the log density of a row, in nats

Means; less is better.  One row far from every forecast weighs much here, so FIRST decides, where BRPC's forms `mixture` and `normal` have no mass on a new regime.

| cell | batches | `POP` | `SW` | `mix learned` | `BRPC` | `oracle` |
| --- | --- | --- | --- | --- | --- | --- |
| Dret | ALL | 0.52 | 0.52 | 0.55 | 0.81 | 0.17 |
| Dret | FIRST | 2.37 | 2.39 | 2.53 | 2.83 | 0.20 |
| Dret | NEXT | 0.36 | 0.37 | 0.41 | 0.80 | 0.15 |
| Dret | LATE | 0.23 | 0.23 | 0.24 | 0.44 | 0.18 |
| Eret | ALL | 0.35 | 0.36 | 0.38 | 0.76 | 0.05 |
| Eret | FIRST | 1.69 | 1.71 | 1.77 | 4.29 | 0.07 |
| Eret | NEXT | 0.29 | 0.30 | 0.33 | 0.50 | 0.07 |
| Eret | LATE | 0.12 | 0.13 | 0.14 | 0.21 | 0.04 |
| Dnew | ALL | 0.55 | 0.62 | 0.56 | 0.96 | 0.06 |
| Dnew | FIRST | 2.44 | 2.63 | 2.46 | 5.38 | 0.07 |
| Dnew | NEXT | 0.55 | 0.66 | 0.57 | 0.68 | 0.07 |
| Dnew | LATE | 0.20 | 0.22 | 0.20 | 0.25 | 0.06 |
| Enew | ALL | 0.32 | 0.37 | 0.33 | 0.36 | -0.05 |
| Enew | FIRST | 1.43 | 1.53 | 1.46 | 1.60 | -0.03 |
| Enew | NEXT | 0.35 | 0.44 | 0.36 | 0.41 | -0.04 |
| Enew | LATE | 0.09 | 0.13 | 0.10 | 0.11 | -0.06 |
| Enear | ALL | 0.03 | 0.04 | 0.05 | -0.04 | -0.04 |
| Enear | FIRST | 0.07 | 0.08 | 0.13 | 0.02 | -0.02 |
| Enear | NEXT | 0.06 | 0.06 | 0.08 | -0.01 | -0.04 |
| Enear | LATE | 0.02 | 0.02 | 0.02 | -0.06 | -0.05 |
| Ac10 | ALL | 0.58 | 0.59 | 0.60 | 0.61 | 0.37 |
| Ac10 | FIRST | 0.73 | 0.71 | 0.76 | 0.80 | 0.36 |
| Ac10 | NEXT | 0.64 | 0.64 | 0.66 | 0.69 | 0.36 |
| Ac10 | LATE | 0.53 | 0.55 | 0.55 | 0.55 | 0.38 |
| Bc10 | ALL | 0.61 | 0.64 | 0.66 | 0.64 | 0.33 |
| Bc10 | FIRST | 1.18 | 1.16 | 1.19 | 1.13 | 0.33 |
| Bc10 | NEXT | 0.70 | 0.73 | 0.75 | 0.71 | 0.33 |
| Bc10 | LATE | 0.47 | 0.50 | 0.52 | 0.52 | 0.33 |

BRPC in each form of its forecast, same runs, ALL and FIRST.  The choice goes by CRPS, which hardly sees a small mass far away; the log density does.

| cell | `mixture`: CRPS | `normal`: CRPS | `change`: CRPS | `mixture`: minus the log density | `normal`: minus the log density | `change`: minus the log density |
| --- | --- | --- | --- | --- | --- | --- |
| Dret | 0.418, 1.639 | 0.428, 1.628 | 0.416, 1.510 | 2.26, 15.55 | 2.66, 17.93 | 0.81, 2.83 |
| Eret | 0.252, 0.687 | 0.258, 0.676 | 0.262, 0.611 | 0.76, 4.29 | 0.88, 4.75 | 0.57, 1.65 |
| Dnew | 0.296, 0.913 | 0.304, 0.898 | 0.303, 0.854 | 0.96, 5.38 | 1.11, 5.98 | 0.67, 2.31 |
| Enew | 0.204, 0.463 | 0.205, 0.459 | 0.203, 0.449 | 0.46, 2.59 | 0.48, 2.62 | 0.36, 1.60 |
| Enear | 0.130, 0.137 | 0.131, 0.138 | 0.130, 0.137 | -0.04, 0.02 | -0.03, 0.02 | -0.03, 0.02 |
| Ac10 | 0.252, 0.290 | 0.252, 0.289 | 0.252, 0.290 | 0.61, 0.79 | 0.61, 0.80 | 0.61, 0.78 |
| Bc10 | 0.262, 0.414 | 0.263, 0.413 | 0.262, 0.412 | 0.64, 1.13 | 0.65, 1.19 | 0.64, 1.11 |

## The chance of a change that our filters expect

Before the first batch of a regime, and before the others.  BRPC's mass on a regime that begins with the batch: none in the forms `mixture` and `normal`; the hazard of its configuration in the form `change`.

| cell | `POP` | `SW` | `mix learned` |
| --- | --- | --- | --- |
| Dret | 0.11, 0.11 | 0.11, 0.11 | 0.10, 0.10 |
| Eret | 0.10, 0.11 | 0.10, 0.11 | 0.09, 0.10 |
| Dnew | 0.10, 0.10 | 0.09, 0.10 | 0.08, 0.09 |
| Enew | 0.09, 0.10 | 0.09, 0.09 | 0.07, 0.08 |
| Enear | 0.07, 0.07 | 0.06, 0.07 | 0.02, 0.02 |
| Ac10 | 0.07, 0.07 | 0.06, 0.06 | 0.04, 0.04 |
| Bc10 | 0.09, 0.09 | 0.08, 0.08 | 0.05, 0.05 |

## BRPC's configurations, chosen for CRPS, and the times

"Tuned" means tuned within the list, which has the form of the forecast too: `mixture`, `normal` (the code's own mean and variance), or `change`, our addition.

| cell | residual variance, told | configuration, form | inside the list? | processor seconds: POP, SW, mix learned, BRPC |
| --- | --- | --- | --- | --- |
| Dret | 0.086 | B-BRPC-F 16384 h 0.10 noise running motion 0.02, change | inside | 30, 34, 14, 27 |
| Eret | 0.065 | B-BRPC-F 16384 h 0.20 noise running motion 0.04, mixture | inside | 42, 41, 14, 26 |
| Dnew | 0.069 | B-BRPC-F 16384 h 0.10 noise 0.3 motion 0.04, mixture | inside | 29, 36, 16, 27 |
| Enew | 0.056 | B-BRPC-F 16384 h 0.05 noise 0.2, change | NOT INSIDE: hazard 0.05: the lower neighbour did not run; sigma 0.2: the lower neighbour did not run; motion 0.08: the lower neighbour did not run; motion 0.08: the higher neighbour did not run | 37, 49, 17, 29 |
| Enear | 0.055 | B-BRPC-F 16384 h 0.01 noise running motion 0.02, mixture | NOT INSIDE: hazard 0.01: the lower neighbour did not run; motion 0.02: the lower neighbour did not run | 136, 143, 11, 38 |
| Ac10 | 0.123 | B-BRPC-F 16384 h 0.005 noise 0.35 motion 0.04, normal | NOT INSIDE: hazard 0.005: the lower neighbour did not run; sigma 0.35: the lower neighbour did not run; motion 0.04: the lower neighbour did not run | 40, 45, 10, 30 |
| Bc10 | 0.117 | B-BRPC-F 16384 h 0.01 noise 0.35, mixture | inside | 32, 36, 9, 24 |

Numerical breakdowns of BRPC, forecast from its last estimate after them: 0 of 260 runs.

## What may not be said

A forecast of a whole batch: the rows are scored one by one, their dependence is not.  That theta is right because the forecast is good, or the other way round: BRPC also learns the simulator's error, our filters put it into the variance.  BRPC here is tuned for the forecast, so its theta here is not its best.  That the same holds in plants: the queue is a simulation, A and B are ours.  The cells of a family share inputs and noise.  Not that two methods are equal where neither is better.  A claim after the one where the order ends is not made.
