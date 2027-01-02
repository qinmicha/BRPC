# v5.53: real wind tunnel data, one parameter

Changes detected, first two batches of a return.  Entrance / POP, static class: **UNDECIDED** (limit 1.05).

|  | returns | Entrance / POP | Entrance / BRPC | Entrance / BRPC as in v5.52 | POP / BRPC | Entrance / Flat |
| --- | --- | --- | --- | --- | --- | --- |
| **static class, decides** | 11 jumps + 17 square | 0.99 [0.88, 1.13] | 1.06 [0.97, 1.15] | 0.77 [0.71, 0.83] | 1.08 [0.94, 1.20] | 0.89 [0.86, 0.91] |
| jumps alone, decides nothing | 11 jumps | 0.87 [0.72, 1.13] | 1.24 [1.09, 1.39] | 0.82 [0.77, 0.88] | 1.41 [1.09, 1.70] | 0.87 [0.83, 0.91] |
| square alone, decides nothing | 17 square | 1.11 [0.99, 1.26] | 0.91 [0.79, 1.04] | 0.73 [0.62, 0.83] | 0.82 [0.73, 0.92] | 0.91 [0.87, 0.95] |

Entrance better than BRPC: **not shown**.  This is said only if the whole interval of the static class is below 1 against both, the tuned BRPC and BRPC as in v5.52.

The word is about these recordings of one device and about the whole method, detector included.  It is no evidence for another tunnel, and it does not say that borrowing is the reason.  Half of the class's weight is the jumps, one physical run.

Where the ratio comes from: Entrance / POP = (what history brings Entrance) Entrance / Flat 0.89 [0.86, 0.91] x (detector and estimator without a history) Flat / POP, no memory 1.03 [0.96, 1.12] x (the inverse of what history brings POP) POP, no memory / POP 1.07 [0.99, 1.16].

The walks have no reading, as said before the freeze: their theta moves less than any method can see, and a constant beats them all on train.  The dynamic criterion cannot be tested on this device.

Errors are mean absolute errors of r; the hatch moves it by about 0.14.  Ratios below 1 are in favour of the first name.  Intervals are over segments of these recordings; [-]: too few segments for one.

With changes given, POP knows of a change before it forecasts the batch and Entrance restarts after it, so their forecasts are not on one footing; and BRPC, which starts afresh at every true change, may still restart between two.

Numerical breakdowns of BRPC, theta held at its last valid value and scored: none.

A constant, the mean truth on train, has no more error (changes detected, first two batches of a return) than: jumps4: `Entrance`, `POP`, `BRPC as in v5.52`, `Flat`, `Flat, delta`, `Pooled`, `Oracle`, `Entrance, hard`, `POP, no memory`; jumps20: no arm; square4: `BRPC as in v5.52`; square20: no arm.  Where that is so, a ratio between two arms says which one errs less and not that it has found theta; where it is so for every arm, the cell shows no estimation at all.  The cell stays in the class either way.

## Changes detected

First two batches of a return:

| ratio | static | jumps | square | walk | jumps4 | jumps20 | square4 | square20 | walk4 | walk20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Entrance / POP | 0.99 [0.88, 1.13] | 0.87 [0.72, 1.13] | 1.11 [0.99, 1.26] | 1.05 [0.93, 1.23] | 0.89 [0.80, 1.02] | 0.86 [0.64, 1.28] | 1.15 [1.00, 1.33] | 1.08 [0.90, 1.28] | 1.11 [0.97, 1.32] | 1.00 [0.88, 1.18] |
| Entrance / BRPC | 1.06 [0.97, 1.15] | 1.24 [1.09, 1.39] | 0.91 [0.79, 1.04] | 1.09 [0.92, 1.29] | 1.12 [1.02, 1.24] | 1.36 [1.02, 1.71] | 1.10 [0.87, 1.37] | 0.76 [0.60, 0.90] | 0.93 [0.79, 1.12] | 1.26 [1.03, 1.54] |
| POP / BRPC | 1.08 [0.94, 1.20] | 1.41 [1.09, 1.70] | 0.82 [0.73, 0.92] | 1.03 [0.80, 1.30] | 1.27 [1.08, 1.44] | 1.58 [1.01, 2.20] | 0.95 [0.80, 1.13] | 0.71 [0.60, 0.82] | 0.84 [0.63, 1.09] | 1.26 [0.95, 1.62] |
| Entrance / BRPC as in v5.52 | 0.77 [0.71, 0.83] | 0.82 [0.77, 0.88] | 0.73 [0.62, 0.83] | 0.93 [0.86, 0.99] | 0.84 [0.78, 0.91] | 0.81 [0.70, 0.93] | 0.69 [0.58, 0.80] | 0.77 [0.65, 0.86] | 0.86 [0.79, 0.94] | 1.00 [0.92, 1.09] |
| Entrance / Flat | 0.89 [0.86, 0.91] | 0.87 [0.83, 0.91] | 0.91 [0.87, 0.95] | 1.01 [0.96, 1.08] | 0.89 [0.85, 0.93] | 0.85 [0.77, 0.92] | 0.92 [0.89, 0.94] | 0.90 [0.84, 0.96] | 0.97 [0.91, 1.04] | 1.06 [0.99, 1.14] |
| Entrance / Flat, delta | 0.90 [0.88, 0.92] | 0.88 [0.84, 0.92] | 0.92 [0.89, 0.96] | 0.98 [0.95, 1.01] | 0.90 [0.88, 0.94] | 0.86 [0.78, 0.92] | 0.93 [0.90, 0.96] | 0.92 [0.87, 0.97] | 0.96 [0.91, 1.00] | 1.01 [0.99, 1.04] |
| Entrance / Pooled | 0.96 [0.93, 0.99] | 0.97 [0.91, 1.02] | 0.95 [0.93, 0.97] | 0.98 [0.95, 1.03] | 0.97 [0.94, 1.00] | 0.97 [0.87, 1.08] | 0.96 [0.95, 0.98] | 0.94 [0.90, 0.98] | 0.97 [0.93, 1.02] | 1.00 [0.95, 1.05] |
| Entrance / Oracle | 1.01 [1.00, 1.03] | 1.01 [0.99, 1.03] | 1.01 [0.99, 1.03] | 1.03 [1.00, 1.05] | 1.03 [1.00, 1.05] | 1.00 [0.97, 1.03] | 1.00 [0.99, 1.02] | 1.01 [0.98, 1.05] | 1.03 [1.00, 1.06] | 1.02 [0.99, 1.07] |
| Flat / POP, no memory | 1.03 [0.96, 1.12] | 0.94 [0.82, 1.08] | 1.13 [1.07, 1.21] | 1.10 [0.98, 1.26] | 0.89 [0.81, 0.99] | 0.99 [0.80, 1.22] | 1.16 [1.05, 1.30] | 1.11 [0.96, 1.26] | 1.19 [1.05, 1.40] | 1.01 [0.89, 1.16] |
| POP, no memory / POP | 1.07 [0.99, 1.16] | 1.07 [0.92, 1.24] | 1.08 [1.02, 1.15] | 0.94 [0.89, 1.00] | 1.12 [1.02, 1.23] | 1.02 [0.83, 1.29] | 1.08 [1.01, 1.17] | 1.07 [1.00, 1.15] | 0.96 [0.87, 1.05] | 0.93 [0.89, 0.98] |
| Flat / POP | 1.11 [1.00, 1.26] | 1.00 [0.85, 1.27] | 1.22 [1.10, 1.38] | 1.04 [0.94, 1.18] | 1.00 [0.90, 1.15] | 1.01 [0.78, 1.46] | 1.25 [1.11, 1.43] | 1.19 [0.98, 1.42] | 1.14 [1.01, 1.34] | 0.94 [0.84, 1.08] |
| Entrance / a constant | 0.68 [0.55, 0.81] | 0.72 [0.57, 0.88] | 0.63 [0.44, 0.86] | 3.11 [2.33, 4.10] | 1.06 [0.91, 1.24] | 0.49 [0.34, 0.65] | 0.72 [0.53, 0.94] | 0.56 [0.35, 0.80] | 2.75 [2.09, 3.62] | 3.52 [2.58, 4.70] |
| POP / a constant | 0.68 [0.54, 0.84] | 0.82 [0.58, 1.08] | 0.57 [0.40, 0.76] | 2.96 [2.16, 3.96] | 1.20 [0.98, 1.43] | 0.56 [0.34, 0.85] | 0.63 [0.45, 0.83] | 0.52 [0.36, 0.71] | 2.48 [1.79, 3.35] | 3.53 [2.54, 4.72] |

Every batch.  BRPC was tuned for the first two batches of a return and not for these, so BRPC as in v5.52, which is not tuned, stands beside it:

| ratio | static | jumps | square | walk | jumps4 | jumps20 | square4 | square20 | walk4 | walk20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Entrance / POP | 1.14 [1.02, 1.26] | 1.32 [1.07, 1.61] | 0.98 [0.92, 1.02] | 1.04 [0.99, 1.10] | 1.29 [1.04, 1.57] | 1.35 [1.07, 1.67] | 1.07 [0.95, 1.18] | 0.90 [0.86, 0.93] | 1.07 [1.01, 1.15] | 1.01 [0.94, 1.08] |
| Entrance / BRPC | 0.76 [0.71, 0.81] | 0.68 [0.61, 0.75] | 0.85 [0.78, 0.91] | 1.13 [1.03, 1.25] | 0.74 [0.64, 0.83] | 0.63 [0.56, 0.71] | 0.72 [0.63, 0.81] | 1.00 [0.93, 1.06] | 1.02 [0.93, 1.13] | 1.25 [1.12, 1.40] |
| POP / BRPC | 0.67 [0.61, 0.73] | 0.52 [0.43, 0.61] | 0.87 [0.82, 0.91] | 1.09 [0.99, 1.22] | 0.57 [0.46, 0.68] | 0.47 [0.38, 0.57] | 0.68 [0.63, 0.72] | 1.12 [1.04, 1.18] | 0.96 [0.85, 1.08] | 1.23 [1.11, 1.40] |
| Entrance / BRPC as in v5.52 | 0.84 [0.80, 0.89] | 0.78 [0.72, 0.84] | 0.91 [0.84, 0.98] | 0.94 [0.91, 0.96] | 0.85 [0.79, 0.91] | 0.72 [0.64, 0.79] | 0.82 [0.73, 0.91] | 1.01 [0.93, 1.08] | 0.91 [0.88, 0.94] | 0.97 [0.94, 1.00] |

### jumps4, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0703 | 0.0333 | 0.1134 | 0.0392 | 5.47 | 3.49 |
| POP | 0.0793 | 0.0215 | 0.0840 | 0.0304 | 6.69 | 5.10 |
| BRPC | 0.0627 | 0.0535 | 0.0569 | 0.0531 | - | - |
| BRPC as in v5.52 | 0.0841 | 0.0398 | 0.1020 | 0.0459 | 5.78 | 3.69 |
| Flat | 0.0790 | 0.0384 | 0.0929 | 0.0438 | 5.76 | 3.67 |
| Flat, delta | 0.0777 | 0.0384 | 0.1014 | 0.0437 | 5.50 | 3.53 |
| Pooled | 0.0727 | 0.0363 | 0.1092 | 0.0415 | 5.41 | 3.50 |
| Oracle | 0.0686 | 0.0311 | 0.1134 | 0.0375 | 5.43 | 3.43 |
| Entrance, hard | 0.0692 | 0.0341 | 0.1236 | 0.0410 | 5.41 | 3.67 |
| POP, no memory | 0.0885 | 0.0315 | 0.0793 | 0.0385 | 6.87 | 5.14 |
| a constant | 0.0663 | 0.0663 | 0.0881 | 0.0679 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.58 / 2.06; POP 0.15 / 0.23; BRPC 0.68 / 6.71.

Weight of Entrance on the other hatch position: batch 1 of a return 0.54 (it searched in 0.28 of them); batch 2 of a return 0.18 (it searched in 0.62 of them).

### jumps20, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0322 | 0.0124 | 0.0238 | 0.0157 | 4.94 | 3.10 |
| POP | 0.0374 | 0.0086 | 0.0194 | 0.0116 | 6.56 | 4.99 |
| BRPC | 0.0236 | 0.0253 | 0.0258 | 0.0248 | - | - |
| BRPC as in v5.52 | 0.0399 | 0.0190 | 0.0280 | 0.0218 | 5.17 | 3.19 |
| Flat | 0.0377 | 0.0179 | 0.0165 | 0.0203 | 5.13 | 3.18 |
| Flat, delta | 0.0376 | 0.0173 | 0.0189 | 0.0200 | 4.94 | 3.11 |
| Pooled | 0.0332 | 0.0162 | 0.0242 | 0.0187 | 4.90 | 3.16 |
| Oracle | 0.0323 | 0.0119 | 0.0238 | 0.0154 | 4.88 | 3.07 |
| Entrance, hard | 0.0318 | 0.0112 | 0.0246 | 0.0155 | 4.88 | 3.20 |
| POP, no memory | 0.0381 | 0.0121 | 0.0153 | 0.0145 | 6.60 | 4.99 |
| a constant | 0.0663 | 0.0663 | 0.0881 | 0.0679 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.81 / 3.73; POP 0.77 / 1.86; BRPC 0.53 / 2.68.

Weight of Entrance on the other hatch position: batch 1 of a return 0.43 (it searched in 0.76 of them); batch 2 of a return 0.10 (it searched in 0.90 of them).

### square4, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0509 | 0.0245 | 0.0244 | 0.0301 | 4.23 | 3.54 |
| POP | 0.0443 | 0.0234 | 0.0120 | 0.0282 | 3.57 | 3.34 |
| BRPC | 0.0465 | 0.0410 | 0.0165 | 0.0415 | - | - |
| BRPC as in v5.52 | 0.0738 | 0.0274 | 0.0222 | 0.0367 | 4.91 | 3.89 |
| Flat | 0.0554 | 0.0281 | 0.0192 | 0.0337 | 4.66 | 3.74 |
| Flat, delta | 0.0548 | 0.0282 | 0.0221 | 0.0336 | 4.25 | 3.58 |
| Pooled | 0.0528 | 0.0256 | 0.0207 | 0.0313 | 4.23 | 3.53 |
| Oracle | 0.0507 | 0.0236 | 0.0244 | 0.0294 | 4.24 | 3.53 |
| Entrance, hard | 0.0491 | 0.0242 | 0.0282 | 0.0296 | 4.17 | 3.51 |
| POP, no memory | 0.0479 | 0.0302 | 0.0118 | 0.0336 | 3.74 | 3.38 |
| a constant | 0.0706 | 0.0698 | 0.0691 | 0.0691 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.45 / 1.22; POP 0.56 / 1.34; BRPC 0.57 / 2.61.

Weight of Entrance on the other hatch position: batch 1 of a return 0.25 (it searched in 0.39 of them); batch 2 of a return 0.16 (it searched in 0.58 of them).

### square20, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0394 | 0.0390 | 0.0131 | 0.0379 | 4.18 | 3.58 |
| POP | 0.0367 | 0.0459 | 0.0052 | 0.0423 | 3.40 | 3.53 |
| BRPC | 0.0518 | 0.0352 | 0.0118 | 0.0379 | - | - |
| BRPC as in v5.52 | 0.0513 | 0.0350 | 0.0132 | 0.0376 | 4.95 | 3.82 |
| Flat | 0.0437 | 0.0395 | 0.0132 | 0.0395 | 4.85 | 3.90 |
| Flat, delta | 0.0429 | 0.0405 | 0.0132 | 0.0398 | 4.23 | 3.63 |
| Pooled | 0.0420 | 0.0400 | 0.0131 | 0.0393 | 4.22 | 3.62 |
| Oracle | 0.0390 | 0.0381 | 0.0131 | 0.0372 | 4.05 | 3.54 |
| Entrance, hard | 0.0387 | 0.0402 | 0.0132 | 0.0388 | 4.16 | 3.58 |
| POP, no memory | 0.0393 | 0.0472 | 0.0052 | 0.0439 | 3.40 | 3.54 |
| a constant | 0.0706 | 0.0698 | 0.0691 | 0.0691 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.92 / 2.67; POP 0.88 / 5.43; BRPC 0.70 / 1.25.

Weight of Entrance on the other hatch position: batch 1 of a return 0.36 (it searched in 0.84 of them); batch 2 of a return 0.21 (it searched in 0.94 of them).

### walk4, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0934 | 0.0977 | - | 0.0949 | 6.11 | 5.42 |
| POP | 0.0842 | 0.0921 | - | 0.0886 | 9.45 | 8.35 |
| BRPC | 0.1000 | 0.0922 | - | 0.0927 | - | - |
| BRPC as in v5.52 | 0.1084 | 0.1053 | - | 0.1044 | 6.32 | 5.64 |
| Flat | 0.0962 | 0.0993 | - | 0.0970 | 6.25 | 5.47 |
| Flat, delta | 0.0975 | 0.0999 | - | 0.0977 | 6.16 | 5.49 |
| Pooled | 0.0960 | 0.0991 | - | 0.0966 | 6.91 | 5.74 |
| Oracle | 0.0907 | 0.0952 | - | 0.0924 | 6.07 | 5.25 |
| Entrance, hard | 0.0930 | 0.1002 | - | 0.0967 | 6.67 | 6.08 |
| POP, no memory | 0.0805 | 0.0862 | - | 0.0835 | 9.44 | 8.30 |
| a constant | 0.0339 | 0.0304 | - | 0.0319 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.44 / 1.54; POP 0.46 / 1.50; BRPC 0.19 / 0.84.

### walk20, detected

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.1195 | 0.1150 | - | 0.1138 | 5.31 | 4.80 |
| POP | 0.1197 | 0.1127 | - | 0.1124 | 9.38 | 8.29 |
| BRPC | 0.0947 | 0.0922 | - | 0.0913 | - | - |
| BRPC as in v5.52 | 0.1201 | 0.1202 | - | 0.1177 | 5.64 | 5.35 |
| Flat | 0.1128 | 0.1127 | - | 0.1105 | 5.56 | 5.01 |
| Flat, delta | 0.1181 | 0.1160 | - | 0.1142 | 5.33 | 4.84 |
| Pooled | 0.1200 | 0.1170 | - | 0.1154 | 5.99 | 5.28 |
| Oracle | 0.1166 | 0.1125 | - | 0.1112 | 5.36 | 4.76 |
| Entrance, hard | 0.1172 | 0.1123 | - | 0.1113 | 5.83 | 5.39 |
| POP, no memory | 0.1111 | 0.1086 | - | 0.1074 | 9.34 | 8.25 |
| a constant | 0.0339 | 0.0304 | - | 0.0319 | - | - |

True changes met within two batches / restarts for every true change: the entrance family 0.63 / 2.49; POP 0.87 / 5.39; BRPC 0.17 / 0.96.

## Changes given

First two batches of a return:

| ratio | static | jumps | square | walk | jumps4 | jumps20 | square4 | square20 | walk4 | walk20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Entrance / POP | 1.34 [1.10, 1.65] | 1.02 [0.73, 1.38] | 1.78 [1.46, 2.32] | 1.46 [1.31, 1.65] | 1.49 [1.16, 1.90] | 0.70 [0.43, 1.05] | 2.28 [1.66, 3.44] | 1.38 [1.14, 1.93] | 1.67 [1.46, 1.90] | 1.27 [1.14, 1.48] |
| Entrance / BRPC | 0.80 [0.68, 0.92] | 0.77 [0.58, 1.00] | 0.83 [0.72, 0.94] | 1.78 [1.56, 2.04] | 0.90 [0.75, 1.08] | 0.66 [0.42, 0.95] | 0.81 [0.72, 0.90] | 0.86 [0.71, 1.00] | 2.00 [1.68, 2.38] | 1.58 [1.40, 1.83] |
| POP / BRPC | 0.60 [0.49, 0.70] | 0.76 [0.65, 0.89] | 0.47 [0.33, 0.62] | 1.22 [1.09, 1.37] | 0.61 [0.51, 0.72] | 0.95 [0.77, 1.19] | 0.35 [0.23, 0.50] | 0.62 [0.40, 0.84] | 1.20 [1.02, 1.41] | 1.24 [1.12, 1.39] |
| Entrance / BRPC as in v5.52 | 0.70 [0.60, 0.80] | 0.61 [0.46, 0.79] | 0.80 [0.73, 0.88] | 0.87 [0.82, 0.92] | 0.65 [0.51, 0.80] | 0.59 [0.38, 0.82] | 0.75 [0.69, 0.82] | 0.86 [0.76, 0.96] | 0.82 [0.75, 0.88] | 0.92 [0.88, 0.98] |
| Entrance / Flat | 0.73 [0.63, 0.83] | 0.66 [0.50, 0.83] | 0.81 [0.73, 0.89] | 1.02 [0.94, 1.12] | 0.72 [0.60, 0.86] | 0.60 [0.40, 0.84] | 0.75 [0.69, 0.83] | 0.87 [0.77, 0.97] | 0.96 [0.87, 1.07] | 1.08 [1.00, 1.17] |
| Entrance / Flat, delta | 0.75 [0.65, 0.84] | 0.68 [0.52, 0.85] | 0.81 [0.73, 0.90] | 0.99 [0.94, 1.05] | 0.77 [0.65, 0.89] | 0.61 [0.40, 0.85] | 0.76 [0.69, 0.83] | 0.88 [0.77, 0.97] | 0.97 [0.89, 1.05] | 1.02 [0.98, 1.06] |
| Entrance / Pooled | 0.86 [0.80, 0.90] | 0.83 [0.74, 0.91] | 0.88 [0.82, 0.95] | 0.96 [0.92, 1.00] | 0.87 [0.78, 0.94] | 0.80 [0.67, 0.93] | 0.88 [0.82, 0.94] | 0.89 [0.81, 0.97] | 0.94 [0.89, 0.99] | 0.98 [0.94, 1.03] |
| Entrance / Oracle | 1.23 [1.15, 1.34] | 1.26 [1.15, 1.38] | 1.21 [1.09, 1.41] | 1.10 [1.04, 1.17] | 1.32 [1.23, 1.44] | 1.21 [1.04, 1.37] | 1.36 [1.17, 1.69] | 1.07 [0.99, 1.19] | 1.15 [1.06, 1.27] | 1.05 [1.00, 1.13] |
| Flat / POP, no memory | 1.07 [1.03, 1.10] | 1.10 [1.04, 1.16] | 1.03 [1.01, 1.06] | 1.23 [1.11, 1.36] | 1.18 [1.09, 1.29] | 1.02 [0.99, 1.06] | 1.04 [1.01, 1.07] | 1.03 [1.01, 1.06] | 1.36 [1.21, 1.54] | 1.11 [1.01, 1.22] |
| POP, no memory / POP | 1.73 [1.50, 2.06] | 1.40 [1.24, 1.60] | 2.13 [1.65, 2.95] | 1.17 [1.06, 1.28] | 1.74 [1.45, 2.12] | 1.13 [0.92, 1.36] | 2.92 [2.08, 4.47] | 1.55 [1.20, 2.31] | 1.28 [1.12, 1.45] | 1.06 [0.98, 1.17] |
| Flat / POP | 1.84 [1.60, 2.18] | 1.55 [1.39, 1.71] | 2.19 [1.70, 3.04] | 1.43 [1.30, 1.57] | 2.06 [1.81, 2.38] | 1.16 [0.95, 1.39] | 3.03 [2.17, 4.57] | 1.59 [1.22, 2.40] | 1.73 [1.53, 1.95] | 1.18 [1.07, 1.32] |
| Entrance / a constant | 0.36 [0.30, 0.44] | 0.36 [0.28, 0.45] | 0.37 [0.27, 0.49] | 3.24 [2.34, 4.31] | 0.69 [0.59, 0.81] | 0.19 [0.12, 0.27] | 0.39 [0.29, 0.49] | 0.35 [0.24, 0.49] | 2.94 [2.12, 3.95] | 3.56 [2.58, 4.73] |
| POP / a constant | 0.27 [0.22, 0.33] | 0.35 [0.29, 0.42] | 0.21 [0.14, 0.29] | 2.22 [1.61, 2.98] | 0.47 [0.36, 0.59] | 0.27 [0.22, 0.32] | 0.17 [0.11, 0.24] | 0.25 [0.14, 0.39] | 1.76 [1.30, 2.37] | 2.80 [1.96, 3.80] |

Every batch.  BRPC was tuned for the first two batches of a return and not for these, so BRPC as in v5.52, which is not tuned, stands beside it:

| ratio | static | jumps | square | walk | jumps4 | jumps20 | square4 | square20 | walk4 | walk20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Entrance / POP | 2.00 [1.74, 2.33] | 1.47 [1.27, 1.68] | 2.73 [2.11, 3.59] | 1.36 [1.22, 1.52] | 1.73 [1.40, 2.15] | 1.25 [1.02, 1.50] | 2.73 [1.91, 3.97] | 2.73 [2.20, 3.42] | 1.46 [1.27, 1.68] | 1.27 [1.15, 1.41] |
| Entrance / BRPC | 1.37 [1.20, 1.55] | 1.13 [0.97, 1.30] | 1.65 [1.33, 2.02] | 1.44 [1.32, 1.58] | 1.07 [0.95, 1.19] | 1.20 [0.97, 1.49] | 1.35 [1.04, 1.74] | 2.01 [1.69, 2.40] | 1.60 [1.43, 1.83] | 1.30 [1.20, 1.41] |
| POP / BRPC | 0.68 [0.60, 0.77] | 0.77 [0.69, 0.87] | 0.60 [0.47, 0.73] | 1.06 [0.95, 1.17] | 0.62 [0.50, 0.77] | 0.96 [0.86, 1.09] | 0.50 [0.37, 0.63] | 0.74 [0.58, 0.89] | 1.10 [0.96, 1.23] | 1.03 [0.91, 1.15] |
| Entrance / BRPC as in v5.52 | 0.96 [0.89, 1.03] | 0.82 [0.72, 0.91] | 1.12 [1.02, 1.22] | 0.99 [0.91, 1.09] | 0.90 [0.79, 1.01] | 0.74 [0.62, 0.85] | 1.07 [0.90, 1.25] | 1.17 [1.10, 1.24] | 0.95 [0.87, 1.04] | 1.04 [0.94, 1.16] |

### jumps4, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0461 | 0.0262 | 0.0685 | 0.0287 | 5.18 | 3.51 |
| POP | 0.0310 | 0.0129 | 0.0460 | 0.0166 | 6.09 | 4.96 |
| BRPC | 0.0509 | 0.0249 | 0.0346 | 0.0269 | - | - |
| BRPC as in v5.52 | 0.0714 | 0.0272 | 0.0509 | 0.0317 | 5.63 | 3.74 |
| Flat | 0.0637 | 0.0290 | 0.0520 | 0.0322 | 5.52 | 3.73 |
| Flat, delta | 0.0599 | 0.0294 | 0.0486 | 0.0319 | 5.23 | 3.53 |
| Pooled | 0.0532 | 0.0284 | 0.0590 | 0.0308 | 5.20 | 3.53 |
| Oracle | 0.0349 | 0.0254 | 0.0685 | 0.0267 | 5.12 | 3.47 |
| Entrance, hard | 0.0415 | 0.0261 | 0.1093 | 0.0317 | 5.25 | 3.79 |
| POP, no memory | 0.0538 | 0.0244 | 0.0471 | 0.0275 | 6.31 | 5.02 |
| a constant | 0.0663 | 0.0663 | 0.0881 | 0.0679 | - | - |

Weight of Entrance on the other hatch position: batch 1 of a return 0.39 (it searched in 1.00 of them); batch 2 of a return 0.21 (it searched in 1.00 of them).

### jumps20, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0123 | 0.0100 | 0.0179 | 0.0111 | 4.59 | 3.11 |
| POP | 0.0177 | 0.0079 | 0.0143 | 0.0089 | 5.97 | 4.90 |
| BRPC | 0.0187 | 0.0081 | 0.0125 | 0.0093 | - | - |
| BRPC as in v5.52 | 0.0211 | 0.0145 | 0.0179 | 0.0151 | 4.80 | 3.22 |
| Flat | 0.0206 | 0.0114 | 0.0134 | 0.0124 | 4.75 | 3.20 |
| Flat, delta | 0.0204 | 0.0111 | 0.0178 | 0.0127 | 4.59 | 3.12 |
| Pooled | 0.0154 | 0.0108 | 0.0179 | 0.0121 | 4.69 | 3.25 |
| Oracle | 0.0102 | 0.0098 | 0.0179 | 0.0106 | 4.59 | 3.09 |
| Entrance, hard | 0.0111 | 0.0088 | 0.0109 | 0.0095 | 4.52 | 3.24 |
| POP, no memory | 0.0201 | 0.0080 | 0.0125 | 0.0094 | 6.05 | 4.91 |
| a constant | 0.0663 | 0.0663 | 0.0881 | 0.0679 | - | - |

Weight of Entrance on the other hatch position: batch 1 of a return 0.14 (it searched in 1.00 of them); batch 2 of a return 0.03 (it searched in 1.00 of them).

### square4, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0275 | 0.0232 | 0.0273 | 0.0240 | 4.04 | 3.36 |
| POP | 0.0120 | 0.0073 | 0.0151 | 0.0088 | 2.40 | 2.80 |
| BRPC | 0.0340 | 0.0132 | 0.0157 | 0.0177 | - | - |
| BRPC as in v5.52 | 0.0366 | 0.0185 | 0.0161 | 0.0224 | 4.07 | 3.43 |
| Flat | 0.0364 | 0.0243 | 0.0169 | 0.0266 | 4.10 | 3.45 |
| Flat, delta | 0.0363 | 0.0252 | 0.0177 | 0.0271 | 4.03 | 3.37 |
| Pooled | 0.0314 | 0.0233 | 0.0174 | 0.0248 | 3.99 | 3.36 |
| Oracle | 0.0202 | 0.0230 | 0.0273 | 0.0222 | 4.01 | 3.30 |
| Entrance, hard | 0.0271 | 0.0239 | 0.0403 | 0.0248 | 4.06 | 3.39 |
| POP, no memory | 0.0352 | 0.0137 | 0.0168 | 0.0183 | 2.67 | 3.05 |
| a constant | 0.0706 | 0.0698 | 0.0691 | 0.0691 | - | - |

Weight of Entrance on the other hatch position: batch 1 of a return 0.30 (it searched in 1.00 of them); batch 2 of a return 0.19 (it searched in 1.00 of them).

### square20, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0249 | 0.0344 | 0.0133 | 0.0312 | 3.94 | 3.34 |
| POP | 0.0180 | 0.0094 | 0.0102 | 0.0114 | 2.30 | 2.87 |
| BRPC | 0.0290 | 0.0118 | 0.0108 | 0.0155 | - | - |
| BRPC as in v5.52 | 0.0289 | 0.0268 | 0.0131 | 0.0266 | 4.09 | 3.31 |
| Flat | 0.0285 | 0.0329 | 0.0132 | 0.0310 | 4.03 | 3.45 |
| Flat, delta | 0.0284 | 0.0345 | 0.0132 | 0.0321 | 3.94 | 3.34 |
| Pooled | 0.0279 | 0.0342 | 0.0131 | 0.0318 | 3.96 | 3.36 |
| Oracle | 0.0233 | 0.0339 | 0.0133 | 0.0305 | 3.91 | 3.32 |
| Entrance, hard | 0.0246 | 0.0379 | 0.0134 | 0.0339 | 3.87 | 3.39 |
| POP, no memory | 0.0278 | 0.0117 | 0.0120 | 0.0152 | 2.61 | 2.98 |
| a constant | 0.0706 | 0.0698 | 0.0691 | 0.0691 | - | - |

Weight of Entrance on the other hatch position: batch 1 of a return 0.23 (it searched in 1.00 of them); batch 2 of a return 0.09 (it searched in 1.00 of them).

### walk4, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.0998 | 0.0946 | - | 0.0943 | 6.84 | 5.75 |
| POP | 0.0597 | 0.0672 | - | 0.0647 | 9.26 | 8.81 |
| BRPC | 0.0498 | 0.0633 | - | 0.0590 | - | - |
| BRPC as in v5.52 | 0.1216 | 0.0940 | - | 0.0992 | 6.81 | 6.48 |
| Flat | 0.1035 | 0.0961 | - | 0.0962 | 7.01 | 6.07 |
| Flat, delta | 0.1028 | 0.0965 | - | 0.0964 | 6.78 | 5.74 |
| Pooled | 0.1064 | 0.0949 | - | 0.0961 | 7.14 | 6.09 |
| Oracle | 0.0867 | 0.0963 | - | 0.0924 | 6.58 | 5.62 |
| Entrance, hard | 0.0951 | 0.1010 | - | 0.0979 | 7.27 | 6.69 |
| POP, no memory | 0.0763 | 0.0781 | - | 0.0767 | 9.29 | 8.85 |
| a constant | 0.0339 | 0.0304 | - | 0.0319 | - | - |

### walk20, given

| arm | EARLY | LATE | FIRST | ALL | forecast of a return's first two batches, Pa | of every batch, Pa |
| --- | --- | --- | --- | --- | --- | --- |
| Entrance | 0.1209 | 0.1054 | - | 0.1072 | 6.24 | 5.58 |
| POP | 0.0949 | 0.0828 | - | 0.0846 | 9.31 | 9.05 |
| BRPC | 0.0766 | 0.0862 | - | 0.0824 | - | - |
| BRPC as in v5.52 | 0.1308 | 0.0966 | - | 0.1033 | 5.92 | 6.26 |
| Flat | 0.1121 | 0.1050 | - | 0.1047 | 6.04 | 5.80 |
| Flat, delta | 0.1187 | 0.1059 | - | 0.1071 | 6.30 | 5.61 |
| Pooled | 0.1234 | 0.1048 | - | 0.1074 | 6.26 | 5.88 |
| Oracle | 0.1151 | 0.1077 | - | 0.1076 | 5.98 | 5.58 |
| Entrance, hard | 0.1239 | 0.1120 | - | 0.1128 | 6.96 | 6.40 |
| POP, no memory | 0.1009 | 0.0889 | - | 0.0906 | 9.41 | 9.12 |
| a constant | 0.0339 | 0.0304 | - | 0.0319 | - | - |
