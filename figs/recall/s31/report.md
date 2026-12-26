# v5.31: the complete method with several parameters

Commit of the launch f2bdb02d4304, key e6c2094f64d9. Changed since the launch, not in the key: nothing.

Synthetic streams, written by us; no plant data. The generating theta is the target: it is a stationary point of the least-squares fit, not always its global minimum (see the audit). Returns are exact,
stretches have equal lengths and the simulator's error is smooth in theta: all three suit a memory. C5, D5 and M5 have an additive error, which suits our additive kernel; that of I5 comes from
a squared-exponential kernel in all inputs, much of whose variance is additive too, and which projection and selection change. The rival is the best of eleven configurations. Hazard and scales are plug-in counts. Ratios below 1 favour `learn` or borrowing; a gain is credited to history only as far as H and B measure it. The interval of a ratio is
over streams, 95 %, without a correction for the number of rows below; between the two answers Holm's rule is used.

## Answers

- **RETURNING: YES**, asked whether the error is smaller in ALL of: theta against the paper's code at the best of its eleven configurations on C5, M5 (P); the response against the paper's code at the best of its eleven configurations on C5, M5, I5 (Y); theta with stored regimes against none on C5 (H); the response on returns with borrowed rows against none on C5, M5, I5 (B); NOT part of this answer: theta against the paper's code at the best of its eleven configurations on I5: BETTER BY AT LEAST 15 %; theta with stored regimes against none on I5: BETTER; theta with stored regimes against none on M5: BETTER.
- **DRIFT: NOT SHOWN** [undecided: P D5], asked whether the error is smaller in ALL of: theta against the paper's code at the best of its eleven configurations on D5 (P); the response against the paper's code at the best of its eleven configurations on D5 (Y). Nothing is said there about borrowing.

## Contrasts

P and Y: held-out streams. H and B: all streams. H on M5 is reported and is no part of an answer.

| reading | ratio of | word | ratio [95 %] | median | below 1 | with four times the particles | without streams on which the rival broke down |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P C5 | theta, learn / rival T (best of eleven) | BETTER BY AT LEAST 15 % | 0.47 [0.37, 0.58] | 0.49 | 12 of 12 | 0.47 [0.37, 0.58] | - |
| Y C5 | response PRED, recall / rival Y (best of eleven) | BETTER BY AT LEAST 10 % | 0.46 [0.43, 0.49] | 0.47 | 12 of 12 | 0.45 [0.42, 0.48] | - |
| H C5 | theta, learn / learn m=0 | BETTER | 0.72 [0.66, 0.78] | 0.75 | 24 of 24 | 0.72 [0.67, 0.78] | - |
| B C5 | response REV, recall / own | BETTER | 0.63 [0.61, 0.66] | 0.65 | 24 of 24 | 0.62 [0.60, 0.65] | - |
| P D5 | theta, learn / rival T (best of eleven) | UNDECIDED | 0.79 [0.59, 1.07] | 0.73 | 9 of 12 | 0.78 [0.58, 1.06] | - |
| Y D5 | response PRED, recall / rival Y (best of eleven) | BETTER BY AT LEAST 10 % | 0.84 [0.82, 0.86] | 0.83 | 12 of 12 | 0.84 [0.82, 0.86] | - |
| H D5 | theta, learn / learn m=0 | BETTER | 0.98 [0.97, 0.99] | 0.99 | 18 of 24 | 0.98 [0.97, 0.99] | - |
| P M5 | theta, learn / rival T (best of eleven) | BETTER BY AT LEAST 15 % | 0.63 [0.58, 0.70] | 0.64 | 24 of 24 | 0.62 [0.57, 0.68] | - |
| Y M5 | response PRED, recall / rival Y (best of eleven) | BETTER BY AT LEAST 10 % | 0.71 [0.70, 0.73] | 0.72 | 24 of 24 | 0.71 [0.69, 0.73] | - |
| H M5 | theta, learn / learn m=0 | BETTER | 0.93 [0.91, 0.95] | 0.94 | 34 of 36 | 0.93 [0.91, 0.95] | - |
| B M5 | response REV, recall / own | BETTER | 0.68 [0.65, 0.72] | 0.71 | 36 of 36 | 0.67 [0.64, 0.71] | - |
| P I5 | theta, learn / rival T (best of eleven) | BETTER BY AT LEAST 15 % | 0.39 [0.31, 0.50] | 0.40 | 12 of 12 | 0.39 [0.30, 0.50] | - |
| Y I5 | response PRED, recall / rival Y (best of eleven) | BETTER BY AT LEAST 10 % | 0.58 [0.55, 0.62] | 0.58 | 12 of 12 | 0.57 [0.54, 0.61] | - |
| H I5 | theta, learn / learn m=0 | BETTER | 0.63 [0.58, 0.69] | 0.63 | 24 of 24 | 0.64 [0.58, 0.71] | - |
| B I5 | response REV, recall / own | BETTER | 0.76 [0.75, 0.77] | 0.75 | 24 of 24 | 0.75 [0.74, 0.76] | - |

## Beside them, no word

**C5**

| ratio of | ratio [95 %] | median | streams |
| --- | --- | --- | --- |
| P, all streams, the choice among them | 0.45 [0.39, 0.53] | 0.46 | 24 |
| Y, all streams, the choice among them | 0.46 [0.44, 0.48] | 0.46 | 24 |
| theta, learn / rival ONE, held out | 0.46 [0.37, 0.57] | 0.47 | 12 |
| theta, learn / rival T with a fixed noise of 0.2, held out | 0.40 [0.32, 0.49] | 0.41 | 12 |
| response PRED, recall / rival T with a fixed noise of 0.2, held out | 0.43 [0.40, 0.47] | 0.43 | 12 |
| response PRED, recall with the isotropic kernel alone / rival Y, held out | 0.76 [0.73, 0.79] | 0.76 | 12 |
| response REV, recall / own | 0.63 [0.61, 0.66] | 0.65 | 24 |
| response PRED, recall / own | 0.80 [0.79, 0.81] | 0.81 | 24 |
| response ALL, recall / own | 0.94 [0.93, 0.94] | 0.94 | 24 |
| response FIRST, recall / own | 1.00 [1.00, 1.00] | 1.00 | 24 |
| response PRED, recall / own of learn m=0 | 0.74 [0.72, 0.76] | 0.74 | 24 |

**D5**

| ratio of | ratio [95 %] | median | streams |
| --- | --- | --- | --- |
| P, all streams, the choice among them | 0.74 [0.62, 0.88] | 0.69 | 24 |
| Y, all streams, the choice among them | 0.85 [0.84, 0.86] | 0.84 | 24 |
| theta, learn / rival ONE, held out | 0.79 [0.59, 1.07] | 0.73 | 12 |
| theta, learn / rival T with a fixed noise of 0.2, held out | 0.73 [0.53, 0.99] | 0.65 | 12 |
| response PRED, recall / rival T with a fixed noise of 0.2, held out | 0.86 [0.83, 0.89] | 0.85 | 12 |
| response PRED, recall with the isotropic kernel alone / rival Y, held out | 0.93 [0.91, 0.96] | 0.92 | 12 |
| response PRED, recall / own | 1.00 [1.00, 1.00] | 1.00 | 24 |
| response ALL, recall / own | 1.00 [1.00, 1.00] | 1.00 | 24 |
| response PRED, recall / own of learn m=0 | 1.00 [1.00, 1.00] | 1.00 | 24 |

**M5**

| ratio of | ratio [95 %] | median | streams |
| --- | --- | --- | --- |
| P, all streams, the choice among them | 0.60 [0.55, 0.65] | 0.62 | 36 |
| Y, all streams, the choice among them | 0.71 [0.70, 0.73] | 0.71 | 36 |
| theta, learn / rival ONE, held out | 0.61 [0.55, 0.67] | 0.61 | 24 |
| theta, learn / rival T with a fixed noise of 0.2, held out | 0.56 [0.51, 0.62] | 0.55 | 24 |
| response PRED, recall / rival T with a fixed noise of 0.2, held out | 0.70 [0.68, 0.71] | 0.70 | 24 |
| response PRED, recall with the isotropic kernel alone / rival Y, held out | 0.85 [0.83, 0.86] | 0.84 | 24 |
| response REV, recall / own | 0.68 [0.65, 0.72] | 0.71 | 36 |
| response PRED, recall / own | 0.97 [0.97, 0.97] | 0.97 | 36 |
| response ALL, recall / own | 0.98 [0.98, 0.98] | 0.98 | 36 |
| response FIRST, recall / own | 1.00 [1.00, 1.00] | 1.00 | 36 |
| response PRED, recall / own of learn m=0 | 0.96 [0.96, 0.96] | 0.96 | 36 |

**I5**

| ratio of | ratio [95 %] | median | streams |
| --- | --- | --- | --- |
| P, all streams, the choice among them | 0.37 [0.31, 0.44] | 0.39 | 24 |
| Y, all streams, the choice among them | 0.58 [0.56, 0.60] | 0.57 | 24 |
| theta, learn / rival ONE, held out | 0.36 [0.28, 0.47] | 0.40 | 12 |
| theta, learn / rival T with a fixed noise of 0.2, held out | 0.31 [0.24, 0.39] | 0.32 | 12 |
| response PRED, recall / rival T with a fixed noise of 0.2, held out | 0.54 [0.51, 0.58] | 0.55 | 12 |
| response PRED, recall with the isotropic kernel alone / rival Y, held out | 0.58 [0.55, 0.62] | 0.58 | 12 |
| response REV, recall / own | 0.76 [0.75, 0.77] | 0.75 | 24 |
| response PRED, recall / own | 0.87 [0.86, 0.87] | 0.86 | 24 |
| response ALL, recall / own | 0.96 [0.95, 0.96] | 0.95 | 24 |
| response FIRST, recall / own | 1.00 [1.00, 1.00] | 1.00 | 24 |
| response PRED, recall / own of learn m=0 | 0.79 [0.78, 0.80] | 0.79 | 24 |

## Scores, geometric means over all streams of a cell

**C5**, 24 streams

| arm | theta | response ALL | response PRED | response REV | response FIRST | response DRIFT |
| --- | --- | --- | --- | --- | --- | --- |
| learn | 0.136 | 0.307 | 0.161 | 0.120 | 0.220 | - |
| learn m=0 | 0.189 | 0.337 | 0.217 | 0.215 | 0.221 | - |
| learn, own rows | - | 0.327 | 0.200 | 0.189 | 0.220 | - |
| learn, simulator alone | - | 0.400 | 0.313 | 0.304 | 0.330 | - |
| rival T: B-BRPC-F 16384 h 0.02, clipped | 0.301 | 0.425 | 0.351 | 0.353 | 0.344 | - |
| rival Y: B-BRPC-F 16384 h 0.02 | 0.301 | 0.425 | 0.351 | 0.353 | 0.344 | - |

**D5**, 24 streams

| arm | theta | response ALL | response PRED | response REV | response FIRST | response DRIFT |
| --- | --- | --- | --- | --- | --- | --- |
| learn | 0.152 | 0.328 | 0.328 | - | - | 0.328 |
| learn m=0 | 0.155 | 0.329 | 0.329 | - | - | 0.329 |
| learn, own rows | - | 0.328 | 0.328 | - | - | 0.328 |
| learn, simulator alone | - | 0.384 | 0.384 | - | - | 0.384 |
| rival T: B-BRPC-F 16384, clipped | 0.205 | 0.386 | 0.386 | - | - | 0.386 |
| rival Y: B-BRPC-F 16384 h 0.05 | 0.237 | 0.387 | 0.387 | - | - | 0.387 |

**M5**, 36 streams

| arm | theta | response ALL | response PRED | response REV | response FIRST | response DRIFT |
| --- | --- | --- | --- | --- | --- | --- |
| learn | 0.195 | 0.354 | 0.280 | 0.130 | 0.212 | 0.353 |
| learn m=0 | 0.210 | 0.362 | 0.291 | 0.210 | 0.211 | 0.353 |
| learn, own rows | - | 0.360 | 0.288 | 0.191 | 0.212 | 0.353 |
| learn, simulator alone | - | 0.419 | 0.362 | 0.302 | 0.319 | 0.406 |
| rival T: B-BRPC-F 16384 h 0.05, clipped | 0.325 | 0.442 | 0.389 | 0.331 | 0.332 | 0.438 |
| rival Y: B-BRPC-F 16384 | 0.335 | 0.445 | 0.392 | 0.336 | 0.331 | 0.440 |

**I5**, 24 streams

| arm | theta | response ALL | response PRED | response REV | response FIRST | response DRIFT |
| --- | --- | --- | --- | --- | --- | --- |
| learn | 0.102 | 0.318 | 0.179 | 0.147 | 0.228 | - |
| learn m=0 | 0.161 | 0.344 | 0.226 | 0.223 | 0.229 | - |
| learn, own rows | - | 0.333 | 0.206 | 0.194 | 0.228 | - |
| learn, simulator alone | - | 0.383 | 0.287 | 0.279 | 0.303 | - |
| rival T: B-BRPC-F 16384 h 0.02, clipped | 0.273 | 0.398 | 0.309 | 0.306 | 0.314 | - |
| rival Y: B-BRPC-F 16384 h 0.02 | 0.273 | 0.398 | 0.309 | 0.306 | 0.314 | - |

Rival ONE for C5, D5 and M5 together: B-BRPC-F 16384, clipped. For D5 a user who is not told that theta only drifts can take ONE, but not D5's own rival.

## Numerical reliability

d = 2, mean RMSE of the particles / grid: 0.998 over 6 streams; largest distance of a run from the grid 0.005.

| cell | distance of two repetitions | share of batches in different basins | distance to the large run | share in different basins | mean RMSE large / ordinary, learn | .. learn m=0 |
| --- | --- | --- | --- | --- | --- | --- |
| C5 | 0.038 | 0.027 | 0.035 | 0.023 | 1.000 | 0.999 |
| D5 | 0.032 | 0.034 | 0.028 | 0.028 | 0.994 | 0.993 |
| M5 | 0.048 | 0.041 | 0.043 | 0.041 | 0.982 | 0.984 |
| I5 | 0.028 | 0.015 | 0.026 | 0.014 | 1.027 | 1.007 |

The same ratio of mean RMSEs for the responses, each over the streams of its contrast:

| reading | score | large / ordinary |
| --- | --- | --- |
| Y C5 | learn, recall PRED | 0.986 |
| B C5 | learn, recall REV | 0.980 |
| B C5 | learn, own REV | 0.998 |
| Y D5 | learn, recall PRED | 1.000 |
| Y M5 | learn, recall PRED | 0.994 |
| B M5 | learn, recall REV | 0.969 |
| B M5 | learn, own REV | 0.986 |
| Y I5 | learn, recall PRED | 0.983 |
| B I5 | learn, recall REV | 0.987 |
| B I5 | learn, own REV | 0.997 |

## What `learn` recorded, and the audit of the streams

| cell | true changes | changes recorded | closures in store | mass of q > 0 | last hazard | last kernel additive | batches with a better distant basin | largest gain of one | mean square of the error | additive share | levels kept of drawn | paths kept of drawn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C5 | 14.0 | 20.8 | 15.6 | 0.53 | 0.128 | 24 of 24 | 0.000 | 0.00 | 0.086 | 1.00 | 120 of 193 | 0 of 0 |
| D5 | 0.0 | 3.4 | 2.3 | 0.98 | 0.026 | 24 of 24 | 0.045 | 0.42 | 0.081 | 1.00 | 0 of 0 | 24 of 50 |
| M5 | 11.0 | 15.7 | 12.5 | 0.79 | 0.104 | 36 of 36 | 0.018 | 0.38 | 0.082 | 1.00 | 108 of 166 | 216 of 317 |
| I5 | 14.0 | 17.0 | 14.8 | 0.54 | 0.108 | 1 of 24 | 0.008 | 0.02 | 0.072 | 0.57 | 120 of 237 | 0 of 0 |

D5: closures were stored on 21 of 24 streams, though no level ever returns.

## Choice of the rivals, best of eleven, geometric means on the choosing streams

- C5, T: B-BRPC-F 16384 h 0.02, clipped 0.311; B-BRPC-F 16384 h 0.02, raw 0.312; B-BRPC-F 16384, clipped 0.312; B-BRPC-F 16384, raw 0.313; B-BRPC-F 16384 h 0.05, clipped 0.317; B-BRPC-F 16384 h 0.05, raw 0.317; B-BRPC-E 16384, clipped 0.326; B-BRPC-E 16384, raw 0.327.
- C5, Y: B-BRPC-F 16384 h 0.02 0.344; B-BRPC-F 16384 h 0.05 0.344; B-BRPC-F 16384 0.345; B-BRPC-E 16384 0.354; C-BRPC-E 16384 0.411; C-BRPC-F 16384 0.415; B-BRPC-F 1024 0.422; C-BRPC-F 1024 0.463.
- D5, T: B-BRPC-F 16384, clipped 0.201; B-BRPC-F 16384, raw 0.201; B-BRPC-F 16384 h 0.05, clipped 0.235; B-BRPC-F 16384 h 0.05, raw 0.235; B-BRPC-E 16384, clipped 0.237; B-BRPC-E 16384, raw 0.238; B-BRPC-F 16384 h 0.02, clipped 0.243; B-BRPC-F 16384 h 0.02, raw 0.244.
- D5, Y: B-BRPC-F 16384 h 0.05 0.390; B-BRPC-F 16384 0.391; B-BRPC-F 16384 h 0.02 0.392; B-BRPC-E 16384 0.404; C-BRPC-E 16384 0.409; C-BRPC-F 16384 0.413; BRPC-E 16384 0.418; BRPC-F 16384 0.423.
- M5, T: B-BRPC-F 16384 h 0.05, clipped 0.320; B-BRPC-F 16384 h 0.05, raw 0.321; B-BRPC-F 16384, clipped 0.322; B-BRPC-F 16384, raw 0.323; B-BRPC-F 16384 h 0.02, clipped 0.330; B-BRPC-F 16384 h 0.02, raw 0.330; B-BRPC-E 16384, clipped 0.339; B-BRPC-E 16384, raw 0.340.
- M5, Y: B-BRPC-F 16384 0.393; B-BRPC-F 16384 h 0.05 0.395; B-BRPC-F 16384 h 0.02 0.396; B-BRPC-E 16384 0.401; C-BRPC-E 16384 0.433; C-BRPC-F 16384 0.435; B-BRPC-F 1024 0.459; C-BRPC-F 1024 0.498.
- I5, T: B-BRPC-F 16384 h 0.02, clipped 0.274; B-BRPC-F 16384 h 0.02, raw 0.274; B-BRPC-F 16384 h 0.05, clipped 0.279; B-BRPC-F 16384 h 0.05, raw 0.279; B-BRPC-F 16384, clipped 0.286; B-BRPC-F 16384, raw 0.286; B-BRPC-E 16384, clipped 0.289; B-BRPC-E 16384, raw 0.290.
- I5, Y: B-BRPC-F 16384 h 0.02 0.304; B-BRPC-F 16384 h 0.05 0.307; B-BRPC-F 16384 0.308; B-BRPC-E 16384 0.321; C-BRPC-E 16384 0.376; C-BRPC-F 16384 0.379; B-BRPC-F 1024 0.387; C-BRPC-F 1024 0.422.

## Cost

| cell | arm or configuration | processor seconds per stream |
| --- | --- | --- |
| C5 | B-BRPC-E 16384 | 109 |
| C5 | B-BRPC-F 1024 | 11 |
| C5 | B-BRPC-F 16384 | 73 |
| C5 | B-BRPC-F 16384 h 0.02 | 71 |
| C5 | B-BRPC-F 16384 h 0.02 noise 0.2 | 65 |
| C5 | B-BRPC-F 16384 h 0.05 | 71 |
| C5 | BRPC-E 16384 | 338 |
| C5 | BRPC-F 1024 | 1 |
| C5 | BRPC-F 16384 | 18 |
| C5 | C-BRPC-E 16384 | 29 |
| C5 | C-BRPC-F 1024 | 2 |
| C5 | C-BRPC-F 16384 | 18 |
| C5 | learn m=0, base | 12 |
| C5 | learn m=0, large | 40 |
| C5 | learn, base | 45 |
| C5 | learn, large | 113 |
| D5 | B-BRPC-E 16384 | 124 |
| D5 | B-BRPC-F 1024 | 27 |
| D5 | B-BRPC-F 16384 | 109 |
| D5 | B-BRPC-F 16384 h 0.02 | 76 |
| D5 | B-BRPC-F 16384 h 0.05 | 84 |
| D5 | B-BRPC-F 16384 noise 0.2 | 112 |
| D5 | BRPC-E 16384 | 320 |
| D5 | BRPC-F 1024 | 1 |
| D5 | BRPC-F 16384 | 18 |
| D5 | C-BRPC-E 16384 | 30 |
| D5 | C-BRPC-F 1024 | 2 |
| D5 | C-BRPC-F 16384 | 18 |
| D5 | learn m=0, base | 16 |
| D5 | learn m=0, large | 50 |
| D5 | learn, base | 18 |
| D5 | learn, large | 55 |
| I5 | B-BRPC-E 16384 | 106 |
| I5 | B-BRPC-F 1024 | 12 |
| I5 | B-BRPC-F 16384 | 73 |
| I5 | B-BRPC-F 16384 h 0.02 | 73 |
| I5 | B-BRPC-F 16384 h 0.02 noise 0.2 | 66 |
| I5 | B-BRPC-F 16384 h 0.05 | 69 |
| I5 | BRPC-E 16384 | 318 |
| I5 | BRPC-F 1024 | 1 |
| I5 | BRPC-F 16384 | 18 |
| I5 | C-BRPC-E 16384 | 29 |
| I5 | C-BRPC-F 1024 | 2 |
| I5 | C-BRPC-F 16384 | 19 |
| I5 | learn m=0, base | 13 |
| I5 | learn m=0, large | 42 |
| I5 | learn, base | 43 |
| I5 | learn, large | 112 |
| M5 | B-BRPC-E 16384 | 95 |
| M5 | B-BRPC-F 1024 | 12 |
| M5 | B-BRPC-F 16384 | 68 |
| M5 | B-BRPC-F 16384 h 0.02 | 65 |
| M5 | B-BRPC-F 16384 h 0.05 | 66 |
| M5 | B-BRPC-F 16384 h 0.05 noise 0.2 | 61 |
| M5 | BRPC-E 16384 | 309 |
| M5 | BRPC-F 1024 | 1 |
| M5 | BRPC-F 16384 | 17 |
| M5 | C-BRPC-E 16384 | 29 |
| M5 | C-BRPC-F 1024 | 2 |
| M5 | C-BRPC-F 16384 | 18 |
| M5 | learn m=0, base | 14 |
| M5 | learn m=0, large | 46 |
| M5 | learn, base | 38 |
| M5 | learn, large | 100 |
