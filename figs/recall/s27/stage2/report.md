# v5.27, stage 2: the simulator's shared error, learned over regimes

Specification docs/notes/v527_spec.md; commit 9bcc2df4da7f, manifest a12b377e6b60; 312 streams.  From v5.24: candidate G0, further paper configurations P-B-BRPC-F-16384-h0.02.

**Changed since the launch (they read records, they do not make them): tools/recall_shared/scores.py, tools/recall_shared/readings.py, tools/recall_shared/report.py, tools/recall_shared/summary.py, tools/recall_shared/precheck.py, docs/notes/v527_spec.md.**

## Outcome

- G holds in the four cells at d = 3.
- N at d = 3, which ends nothing: GM+SJ meets it, G0+SJ meets it. With stage 1's verdicts, no harm where nothing is shared may be written for GM+SJ (d = 5 and 3) and G0+SJ (d = 5 and 3).
- Family D: C holds, Y holds. P holds: clearly better than the best configuration and reading of the paper's code; against each of the other 13 only the interval was asked to lie below 1, and it does; best P-B-BRPC-F-16384 clipped; without a detector P-BRPC-F-16384 clipped: G0+SJx4 / it 0.25 [0.18, 0.39].
- A quarter shared, G0+SJ: no harm.
- Break cells that miss their no-harm limits: V5T (GM+SJ: no harm not shown, G0+SJ: no harm not shown).
- Break cells in which the gain survives, C's rule: V5R, V5I, V5T, V5M, V5Q.

## Changed after the development results were known and before any run of the study

- C, and with it U, W, D5 and the gain in the break cells: until then it also asked for a ratio <= 0.85. The variance argument expects 0.82-0.87 at first visits, so a point rule there is a coin flip (GM at one budget, 48 streams resampled from development: the old rule holds in 0.65, the new one in 0.83).
- STOP: until then a miss of N by either filter ended the study; now only the candidate's does, and the other filter's verdict is read and printed beside it. N's conditions and limits are the same. The reason: in studies resampled from 16 development streams of V5_00, G0 met N in 0.98, GM in 0.46 and both in 0.45, because of one stream (seed 9700, smaller budget) that settles in another basin. GM alone does that there in one of two runs, but the correction is worse in both (W5 0.227 and 0.224 against 0.116 and 0.187, ratio 1.45); over the other streams GM+SJ / GM is 1.01 [0.98, 1.04].

## Corrected after the start of stage 1 and before any result was read

- If G fails, nothing else is computed or printed, at d = 3 of stage 2 too; before, the report printed every other reading below the outcome.
- A: PB is the B-BRPC-F size with the lower raw W5 error, the reading that the split uses; before, the better of the raw and the clipped reading chose it.
- P: the sentence claims the full rule against the best configuration and reading only, and of the others that the interval lies below 1; before, it said clearly better than every one.
- U and F stand once more without the batches at which the archive held rows of the running regime itself; these ratios have no limit and can only take the name of a shared error away.
- A missed no-harm limit is called no harm not shown, and harm only where the whole interval of a missed ratio lies above 1; before, every miss was called harm.
- V5T: b turns by 90 degrees at constant size in the mean over streams only; the realised angle and sizes are printed.
- V5_25: the candidate's ratio alone has the limits, as the specification said; before, the code asked them of both filters.
- The negative result on the factory's rows stands in the report.

## G. Gate: the particle filter against the exact one, d = 3: holds

| condition | value | limit | holds |
|---|---|---|---|
| S3, W5: RMS distance of G0 to E / RMSE of E (0.0023 / 0.0362) | 0.062 | <= 0.25 | yes |
| S3, W5: RMS distance of G0+SJ to E+SJ / RMSE of E+SJ (0.0022 / 0.0362) | 0.060 | <= 0.25 | yes |
| S3, theta, W5: the correction's ratio G0+SJ / G0 (1.002) against E+SJ / E (1.000), relative distance | 0.002 | <= 0.1 | yes |
| V3_00, W5: RMS distance of G0 to E / RMSE of E (0.0391 / 0.2431) | 0.161 | <= 0.25 | yes |
| V3_00, W5: RMS distance of G0+SJ to E+SJ / RMSE of E+SJ (0.0340 / 0.2394) | 0.142 | <= 0.25 | yes |
| V3_00, theta, W5: the correction's ratio G0+SJ / G0 (0.984) against E+SJ / E (0.985), relative distance | 0.001 | <= 0.1 | yes |
| V3_90, W5: RMS distance of G0 to E / RMSE of E (0.0410 / 0.2523) | 0.163 | <= 0.25 | yes |
| V3_90, W5: RMS distance of G0+SJ to E+SJ / RMSE of E+SJ (0.0191 / 0.1236) | 0.155 | <= 0.25 | yes |
| V3_90, theta, W5: the correction's ratio G0+SJ / G0 (0.481) against E+SJ / E (0.490), relative distance | 0.018 | <= 0.1 | yes |
| D3, W5: RMS distance of G0 to E / RMSE of E (0.0561 / 0.2948) | 0.190 | <= 0.25 | yes |
| D3, W5: RMS distance of G0+SJ to E+SJ / RMSE of E+SJ (0.0151 / 0.1508) | 0.100 | <= 0.25 | yes |
| D3, theta, W5: the correction's ratio G0+SJ / G0 (0.514) against E+SJ / E (0.512), relative distance | 0.004 | <= 0.1 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| S3 | - | theta | W5 | G0+SJ / G0 | 1.002 [1.000, 1.004] | 1.000 | 9 / 14 of 24 | 1.01 (7019) |
| S3 | - | theta | W5 | E+SJ / E | 1.000 [0.999, 1.000] | 1.000 | 16 / 7 of 24 | 1.00 (7004) |
| V3_00 | - | theta | W5 | G0+SJ / G0 | 0.984 [0.968, 0.998] | 0.988 | 14 / 7 of 24 | 1.05 (7008) |
| V3_00 | - | theta | W5 | E+SJ / E | 0.985 [0.959, 1.010] | 0.992 | 16 / 5 of 24 | 1.12 (7004) |
| V3_90 | - | theta | W5 | G0+SJ / G0 | 0.481 [0.406, 0.558] | 0.486 | 23 / 1 of 24 | 1.34 (7010) |
| V3_90 | - | theta | W5 | E+SJ / E | 0.490 [0.411, 0.566] | 0.497 | 23 / 1 of 24 | 1.33 (7010) |
| D3 | - | theta | W5 | G0+SJ / G0 | 0.514 [0.426, 0.615] | 0.485 | 23 / 1 of 24 | 1.10 (7003) |
| D3 | - | theta | W5 | E+SJ / E | 0.512 [0.429, 0.608] | 0.509 | 23 / 1 of 24 | 1.10 (7003) |

## N. No harm where nothing is shared, d = 3: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| S3, theta, W5: GM+SJ / GM | 1.000 | <= 1.02 | yes |
| S3, theta, W5: GM+SJ / GM, upper end of the interval | 1.001 | <= 1.05 | yes |
| S3, response, batches 2-10: GM+SJ / GM | 1.000 | <= 1.02 | yes |
| S3, response, batches 2-10: GM+SJ / GM, upper end of the interval | 1.002 | <= 1.05 | yes |
| S3, theta, W1: GM+SJ / GM | 1.000 | <= 1.05 | yes |
| S3, theta, W1: GM+SJ / GM, upper end of the interval | 1.001 | <= 1.1 | yes |
| S3, theta, W3: GM+SJ / GM | 1.001 | <= 1.05 | yes |
| S3, theta, W3: GM+SJ / GM, upper end of the interval | 1.002 | <= 1.1 | yes |
| S3, theta, W5: G0+SJ / G0 | 1.002 | <= 1.02 | yes |
| S3, theta, W5: G0+SJ / G0, upper end of the interval | 1.004 | <= 1.05 | yes |
| S3, response, batches 2-10: G0+SJ / G0 | 1.000 | <= 1.02 | yes |
| S3, response, batches 2-10: G0+SJ / G0, upper end of the interval | 1.002 | <= 1.05 | yes |
| S3, theta, W1: G0+SJ / G0 | 1.000 | <= 1.05 | yes |
| S3, theta, W1: G0+SJ / G0, upper end of the interval | 1.001 | <= 1.1 | yes |
| S3, theta, W3: G0+SJ / G0 | 1.001 | <= 1.05 | yes |
| S3, theta, W3: G0+SJ / G0, upper end of the interval | 1.003 | <= 1.1 | yes |
| V3_00, theta, W5: GM+SJ / GM | 0.992 | <= 1.05 | yes |
| V3_00, theta, W5: GM+SJ / GM, upper end of the interval | 1.009 | <= 1.1 | yes |
| V3_00, response, batches 2-10: GM+SJ / GM | 0.990 | <= 1.05 | yes |
| V3_00, response, batches 2-10: GM+SJ / GM, upper end of the interval | 0.998 | <= 1.1 | yes |
| V3_00, theta, W1: GM+SJ / GM | 1.050 | <= 1.1 | yes |
| V3_00, theta, W1: GM+SJ / GM, upper end of the interval | 1.119 | <= 1.2 | yes |
| V3_00, theta, W3: GM+SJ / GM | 0.972 | <= 1.1 | yes |
| V3_00, theta, W3: GM+SJ / GM, upper end of the interval | 1.035 | <= 1.2 | yes |
| V3_00, theta, W5: G0+SJ / G0 | 0.984 | <= 1.05 | yes |
| V3_00, theta, W5: G0+SJ / G0, upper end of the interval | 0.998 | <= 1.1 | yes |
| V3_00, response, batches 2-10: G0+SJ / G0 | 0.985 | <= 1.05 | yes |
| V3_00, response, batches 2-10: G0+SJ / G0, upper end of the interval | 0.991 | <= 1.1 | yes |
| V3_00, theta, W1: G0+SJ / G0 | 1.046 | <= 1.1 | yes |
| V3_00, theta, W1: G0+SJ / G0, upper end of the interval | 1.110 | <= 1.2 | yes |
| V3_00, theta, W3: G0+SJ / G0 | 0.960 | <= 1.1 | yes |
| V3_00, theta, W3: G0+SJ / G0, upper end of the interval | 1.053 | <= 1.2 | yes |

## D. Family D: C's rule: holds

Size, by the intervals at both budgets: GM+SJ by at least 15 %; G0+SJ by at least 15 %.

| condition | value | limit | holds |
|---|---|---|---|
| D5 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval (0.640) | 0.697 | < 1 | yes |
| D5 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4: streams in which the first is better | 24 | >= 0.75 x 24 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.579) | 0.620 | < 1 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 24 | >= 0.75 x 24 | yes |
| D5 at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval (0.638) | 0.690 | < 1 | yes |
| D5 at 4,096/512, theta, W5: GM+SJ / GM: streams in which the first is better | 23 | >= 0.75 x 24 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.561) | 0.602 | < 1 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 24 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| D5 | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.640 [0.591, 0.697] | 0.645 | 24 / 0 of 24 | 0.98 (7017) |
| D5 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.579 [0.542, 0.620] | 0.569 | 24 / 0 of 24 | 0.81 (7004) |
| D5 | 16,384/2,048 | theta | W5 | G0+SHx4 / G0x4 | 0.615 [0.576, 0.657] | 0.590 | 24 / 0 of 24 | 0.98 (7001) |
| D5 | 4,096/512 | theta | W5 | GM+SJ / GM | 0.638 [0.596, 0.690] | 0.626 | 23 / 1 of 24 | 1.16 (7008) |
| D5 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.561 [0.526, 0.602] | 0.536 | 24 / 0 of 24 | 0.86 (7004) |
| D5 | 4,096/512 | theta | W5 | G0+SH / G0 | 0.607 [0.567, 0.650] | 0.596 | 24 / 0 of 24 | 0.95 (7001) |

## D. Family D: Y's limits for the response: holds

| condition | value | limit | holds |
|---|---|---|---|
| D5 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 0.744 | <= 0.9 | yes |
| D5 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval (0.744) | 0.764 | < 1 | yes |
| D5 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4: streams in which the first is better | 24 | >= 0.75 x 24 | yes |
| D5 at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.735 | <= 0.9 | yes |
| D5 at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval (0.735) | 0.756 | < 1 | yes |
| D5 at 4,096/512, response, batches 2-10: G0+SJ / G0: streams in which the first is better | 24 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| D5 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.744 [0.721, 0.764] | 0.745 | 24 / 0 of 24 | 0.85 (7020) |
| D5 | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.768 [0.747, 0.789] | 0.770 | 24 / 0 of 24 | 0.90 (7020) |
| D5 | 16,384/2,048 | response | batches 2-10 | G0+SHx4 / G0x4 | 0.769 [0.748, 0.788] | 0.772 | 24 / 0 of 24 | 0.87 (7020) |
| D5 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.735 [0.714, 0.756] | 0.736 | 24 / 0 of 24 | 0.84 (7020) |
| D5 | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.771 [0.751, 0.790] | 0.770 | 24 / 0 of 24 | 0.88 (7020) |
| D5 | 4,096/512 | response | batches 2-10 | G0+SH / G0 | 0.762 [0.741, 0.782] | 0.760 | 24 / 0 of 24 | 0.85 (7001) |

## D. Family D: against the paper's code: holds

W5 RMSE of every configuration and reading: P-B-BRPC-F-16384 clipped 0.3376; P-B-BRPC-F-16384-h0.02 clipped 0.3449; P-B-BRPC-F-16384-h0.02 0.3593; P-B-BRPC-F-16384 0.3599; P-B-BRPC-F-8192 clipped 0.3943; P-B-BRPC-F-8192 0.4201; P-C-BRPC-F-16384 clipped 0.4657; P-C-BRPC-F-16384 0.4790; P-C-BRPC-F-8192 clipped 0.4887; P-C-BRPC-F-8192 0.5089; P-BRPC-F-16384 clipped 0.6686; P-BRPC-F-8192 clipped 0.7161; P-BRPC-F-16384 0.9016; P-BRPC-F-8192 0.9741.

| condition | value | limit | holds |
|---|---|---|---|
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384 clipped | 0.488 | <= 0.85 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384 clipped, upper end of the interval (0.488) | 0.575 | < 1 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384 clipped: streams in which the first is better | 15 | >= 0.75 x 16 | yes |
| D5 at 16,384/2,048, theta, W5: largest upper end of G0+SJ against each of the 14 configurations and readings (P-B-BRPC-F-16384 clipped) | 0.575 | < 1 | yes |
| D5 at 16,384/2,048, theta, W2: G0+SJx4 / prior mean | 0.610 | < 1 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / prior mean | 0.348 | < 1 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384 clipped | 0.510 | <= 0.85 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384 clipped, upper end of the interval (0.510) | 0.605 | < 1 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384 clipped: streams in which the first is better | 14 | >= 0.75 x 16 | yes |
| D5 at 4,096/512, theta, W5: largest upper end of G0+SJ against each of the 14 configurations and readings (P-B-BRPC-F-16384 clipped) | 0.605 | < 1 | yes |
| D5 at 4,096/512, theta, W2: G0+SJ / prior mean | 0.620 | < 1 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / prior mean | 0.360 | < 1 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| D5 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / P-B-BRPC-F-16384 | 0.569 [0.548, 0.595] | 0.573 | 16 / 0 of 16 | 0.71 (7007) |
| D5 | 16,384/2,048 | theta | W5 | GM+SJx4 / P-B-BRPC-F-16384 clipped | 0.370 [0.299, 0.450] | 0.389 | 16 / 0 of 16 | 0.91 (7004) |
| D5 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.246 [0.181, 0.394] | 0.627 | 12 / 4 of 16 | 1.81 (7014) |
| D5 | 16,384/2,048 | theta | W1 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.545 [0.396, 0.838] | 1.071 | 8 / 8 of 16 | 1.99 (7007) |
| D5 | 16,384/2,048 | theta | W2 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.411 [0.311, 0.609] | 0.619 | 12 / 4 of 16 | 1.70 (7014) |
| D5 | 4,096/512 | response | batches 2-10 | G0+SJ / P-B-BRPC-F-16384 | 0.567 [0.548, 0.587] | 0.570 | 16 / 0 of 16 | 0.66 (7007) |
| D5 | 4,096/512 | theta | W5 | GM+SJ / P-B-BRPC-F-16384 clipped | 0.393 [0.325, 0.469] | 0.398 | 16 / 0 of 16 | 0.92 (7004) |
| D5 | 4,096/512 | theta | W5 | G0+SJ / P-BRPC-F-16384 clipped | 0.258 [0.187, 0.414] | 0.740 | 12 / 4 of 16 | 2.16 (7014) |
| D5 | 4,096/512 | theta | W1 | G0+SJ / P-BRPC-F-16384 clipped | 0.559 [0.404, 0.870] | 1.153 | 7 / 9 of 16 | 1.98 (7007) |
| D5 | 4,096/512 | theta | W2 | G0+SJ / P-BRPC-F-16384 clipped | 0.418 [0.317, 0.622] | 0.584 | 11 / 5 of 16 | 1.68 (7014) |
| D5 | 16,384/2,048 | theta | W2 | G0+SJx4 / prior mean | 0.610 [0.546, 0.669] | 0.611 | 24 / 0 of 24 | 0.83 (7018) |
| D5 | 4,096/512 | theta | W2 | G0+SJ / prior mean | 0.620 [0.559, 0.677] | 0.623 | 24 / 0 of 24 | 0.84 (7018) |
| D5 | 16,384/2,048 | theta | W5 | G0+SJx4 / prior mean | 0.348 [0.320, 0.376] | 0.351 | 24 / 0 of 24 | 0.51 (7014) |
| D5 | 4,096/512 | theta | W5 | G0+SJ / prior mean | 0.360 [0.331, 0.392] | 0.354 | 24 / 0 of 24 | 0.61 (7014) |
| D5 | 16,384/2,048 | theta | W2 | G0+SJx4 / family mean | 0.949 [0.855, 1.033] | 0.948 | 13 / 11 of 24 | 1.26 (7018) |
| D5 | 4,096/512 | theta | W2 | G0+SJ / family mean | 0.963 [0.868, 1.046] | 0.991 | 12 / 12 of 24 | 1.26 (7018) |
| D5 | 16,384/2,048 | theta | W5 | G0+SJx4 / family mean | 0.541 [0.499, 0.581] | 0.546 | 24 / 0 of 24 | 0.78 (7014) |
| D5 | 4,096/512 | theta | W5 | G0+SJ / family mean | 0.560 [0.515, 0.609] | 0.564 | 24 / 0 of 24 | 0.93 (7014) |

## D. The correction also helps the paper's code: holds

| condition | value | limit | holds |
|---|---|---|---|
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192 | 0.732 | <= 0.85 | yes |
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192, upper end of the interval (0.732) | 0.851 | < 1 | yes |
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192: streams in which the first is better | 13 | >= 0.75 x 16 | yes |
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.827 | <= 0.85 | yes |
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384, upper end of the interval (0.827) | 0.912 | < 1 | yes |
| D5 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384: streams in which the first is better | 12 | >= 0.75 x 16 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| D5 | - | theta | W5 | P-B-BRPC-F-8192+ours / P-B-BRPC-F-8192 | 0.671 [0.564, 0.803] | 0.714 | 14 / 2 of 16 | 1.18 (7015) |
| D5 | - | response | batches 2-10 | P-B-BRPC-F-8192+own / P-B-BRPC-F-8192 | 0.884 [0.861, 0.908] | 0.884 | 16 / 0 of 16 | 0.96 (7010) |
| D5 | - | theta | W5 | P-B-BRPC-F-16384+ours / P-B-BRPC-F-16384 | 0.649 [0.528, 0.784] | 0.716 | 14 / 2 of 16 | 1.18 (7014) |
| D5 | - | response | batches 2-10 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.876 [0.853, 0.898] | 0.892 | 16 / 0 of 16 | 0.95 (7004) |

## D. Our advantage is more than the correction: holds

| condition | value | limit | holds |
|---|---|---|---|
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+ours clipped | 0.707 | <= 0.85 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+ours clipped, upper end of the interval (0.707) | 0.794 | < 1 | yes |
| D5 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+ours clipped: streams in which the first is better | 15 | >= 0.75 x 16 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+ours clipped | 0.740 | <= 0.85 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+ours clipped, upper end of the interval (0.740) | 0.841 | < 1 | yes |
| D5 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+ours clipped: streams in which the first is better | 13 | >= 0.75 x 16 | yes |

## S. A quarter shared: no harm: G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| V5_25 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.902 | <= 1.05 | yes |
| V5_25 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.932 | <= 1.15 | yes |
| V5_25 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 1.009 | <= 1.1 | yes |
| V5_25 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 1.048 | <= 1.25 | yes |
| V5_25 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4 | 1.014 | <= 1.1 | yes |
| V5_25 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4, upper end of the interval | 1.078 | <= 1.25 | yes |
| V5_25 at 4,096/512, theta, W5: G0+SJ / G0 | 0.901 | <= 1.05 | yes |
| V5_25 at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.932 | <= 1.15 | yes |
| V5_25 at 4,096/512, theta, W1: G0+SJ / G0 | 1.007 | <= 1.1 | yes |
| V5_25 at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 1.045 | <= 1.25 | yes |
| V5_25 at 4,096/512, theta, W3: G0+SJ / G0 | 1.013 | <= 1.1 | yes |
| V5_25 at 4,096/512, theta, W3: G0+SJ / G0, upper end of the interval | 1.082 | <= 1.25 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_25 | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.940 [0.890, 0.993] | 0.939 | 35 / 13 of 48 | 1.51 (7014) |
| V5_25 | 16,384/2,048 | theta | W1 | GM+SJx4 / GMx4 | 1.006 [0.970, 1.041] | 0.996 | 27 / 21 of 48 | 1.27 (7044) |
| V5_25 | 16,384/2,048 | theta | W3 | GM+SJx4 / GMx4 | 1.021 [0.959, 1.089] | 1.025 | 20 / 28 of 48 | 1.97 (7034) |
| V5_25 | 4,096/512 | theta | W5 | GM+SJ / GM | 0.947 [0.900, 0.997] | 0.949 | 31 / 17 of 48 | 1.45 (7014) |
| V5_25 | 4,096/512 | theta | W1 | GM+SJ / GM | 1.003 [0.970, 1.037] | 1.002 | 22 / 26 of 48 | 1.25 (7010) |
| V5_25 | 4,096/512 | theta | W3 | GM+SJ / GM | 1.028 [0.942, 1.127] | 1.040 | 20 / 28 of 48 | 3.34 (7027) |

## B V5R. No harm: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| V5R at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.806 | <= 1.05 | yes |
| V5R at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 0.858 | <= 1.15 | yes |
| V5R at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.792 | <= 1.05 | yes |
| V5R at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.842 | <= 1.15 | yes |
| V5R at 4,096/512, theta, W5: GM+SJ / GM | 0.815 | <= 1.05 | yes |
| V5R at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 0.868 | <= 1.15 | yes |
| V5R at 4,096/512, theta, W5: G0+SJ / G0 | 0.779 | <= 1.05 | yes |
| V5R at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.828 | <= 1.15 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5R | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.805 [0.751, 0.857] | 0.832 | 23 / 1 of 24 | 1.02 (7001) |
| V5R | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.780 [0.762, 0.800] | 0.787 | 24 / 0 of 24 | 0.85 (7011) |
| V5R | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.792 [0.742, 0.842] | 0.786 | 23 / 1 of 24 | 1.01 (7005) |
| V5R | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.783 [0.764, 0.802] | 0.784 | 24 / 0 of 24 | 0.85 (7011) |
| V5R | 4,096/512 | generating | W5 | GM+SJ / GM | 0.815 [0.757, 0.868] | 0.838 | 23 / 1 of 24 | 1.02 (7017) |
| V5R | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.780 [0.761, 0.800] | 0.792 | 24 / 0 of 24 | 0.85 (7011) |
| V5R | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.778 [0.728, 0.827] | 0.794 | 24 / 0 of 24 | 0.95 (7002) |
| V5R | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.782 [0.763, 0.801] | 0.785 | 24 / 0 of 24 | 0.85 (7005) |

## B V5R. The gain survives: holds

Size, by the intervals at both budgets: G0+SJ by at least 15 %.

| condition | value | limit | holds |
|---|---|---|---|
| V5R at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.792) | 0.842 | < 1 | yes |
| V5R at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 23 | >= 0.75 x 24 | yes |
| V5R at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.779) | 0.828 | < 1 | yes |
| V5R at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 24 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5R | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.792 [0.743, 0.842] | 0.786 | 23 / 1 of 24 | 1.01 (7005) |
| V5R | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.779 [0.728, 0.828] | 0.794 | 24 / 0 of 24 | 0.95 (7002) |

## B V5I. No harm: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| V5I at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.949 | <= 1.05 | yes |
| V5I at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 1.014 | <= 1.15 | yes |
| V5I at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.927 | <= 1.05 | yes |
| V5I at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.989 | <= 1.15 | yes |
| V5I at 4,096/512, theta, W5: GM+SJ / GM | 0.922 | <= 1.05 | yes |
| V5I at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 0.983 | <= 1.15 | yes |
| V5I at 4,096/512, theta, W5: G0+SJ / G0 | 0.915 | <= 1.05 | yes |
| V5I at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.972 | <= 1.15 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5I | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.935 [0.886, 0.991] | 0.909 | 18 / 6 of 24 | 1.21 (7014) |
| V5I | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.952 [0.943, 0.962] | 0.952 | 24 / 0 of 24 | 0.99 (7016) |
| V5I | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.922 [0.869, 0.978] | 0.917 | 19 / 5 of 24 | 1.21 (7014) |
| V5I | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.952 [0.942, 0.962] | 0.950 | 24 / 0 of 24 | 0.99 (7006) |
| V5I | 4,096/512 | generating | W5 | GM+SJ / GM | 0.913 [0.864, 0.966] | 0.886 | 19 / 5 of 24 | 1.16 (7014) |
| V5I | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.951 [0.942, 0.961] | 0.951 | 24 / 0 of 24 | 0.99 (7016) |
| V5I | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.913 [0.863, 0.965] | 0.908 | 19 / 5 of 24 | 1.21 (7017) |
| V5I | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.949 [0.939, 0.959] | 0.952 | 24 / 0 of 24 | 0.99 (7016) |

## B V5I. The gain survives: holds

Size, by the intervals at both budgets: G0+SJ by less than 15 %.

| condition | value | limit | holds |
|---|---|---|---|
| V5I at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.927) | 0.989 | < 1 | yes |
| V5I at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 18 | >= 0.75 x 24 | yes |
| V5I at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.915) | 0.972 | < 1 | yes |
| V5I at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 19 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5I | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.927 [0.869, 0.989] | 0.929 | 18 / 6 of 24 | 1.28 (7014) |
| V5I | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.915 [0.862, 0.972] | 0.903 | 19 / 5 of 24 | 1.23 (7017) |

## B V5T. No harm: GM+SJ FAILS (no harm not shown), G0+SJ FAILS (no harm not shown)

| condition | value | limit | holds |
|---|---|---|---|
| V5T at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.867 | <= 1.05 | yes |
| V5T at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 0.958 | <= 1.15 | yes |
| V5T at 16,384/2,048, theta, last five segments: GM+SJx4 / GMx4 | 0.989 | <= 1.05 | yes |
| V5T at 16,384/2,048, theta, last five segments: GM+SJx4 / GMx4, upper end of the interval | 1.266 | <= 1.15 | NO |
| V5T at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.884 | <= 1.05 | yes |
| V5T at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.973 | <= 1.15 | yes |
| V5T at 16,384/2,048, theta, last five segments: G0+SJx4 / G0x4 | 1.023 | <= 1.05 | yes |
| V5T at 16,384/2,048, theta, last five segments: G0+SJx4 / G0x4, upper end of the interval | 1.214 | <= 1.15 | NO |
| V5T at 4,096/512, theta, W5: GM+SJ / GM | 0.824 | <= 1.05 | yes |
| V5T at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 0.905 | <= 1.15 | yes |
| V5T at 4,096/512, theta, last five segments: GM+SJ / GM | 0.940 | <= 1.05 | yes |
| V5T at 4,096/512, theta, last five segments: GM+SJ / GM, upper end of the interval | 1.172 | <= 1.15 | NO |
| V5T at 4,096/512, theta, W5: G0+SJ / G0 | 0.884 | <= 1.05 | yes |
| V5T at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.980 | <= 1.15 | yes |
| V5T at 4,096/512, theta, last five segments: G0+SJ / G0 | 1.052 | <= 1.05 | NO |
| V5T at 4,096/512, theta, last five segments: G0+SJ / G0, upper end of the interval | 1.242 | <= 1.15 | NO |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5T | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.874 [0.816, 0.938] | 0.824 | 22 / 2 of 24 | 1.21 (7001) |
| V5T | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.851 [0.831, 0.872] | 0.849 | 24 / 0 of 24 | 0.97 (7001) |
| V5T | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.884 [0.821, 0.956] | 0.842 | 20 / 4 of 24 | 1.26 (7001) |
| V5T | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.843 [0.822, 0.866] | 0.839 | 24 / 0 of 24 | 1.00 (7001) |
| V5T | 4,096/512 | generating | W5 | GM+SJ / GM | 0.843 [0.789, 0.904] | 0.826 | 23 / 1 of 24 | 1.16 (7001) |
| V5T | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.847 [0.828, 0.867] | 0.846 | 24 / 0 of 24 | 0.96 (7001) |
| V5T | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.883 [0.816, 0.962] | 0.818 | 20 / 4 of 24 | 1.29 (7019) |
| V5T | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.844 [0.822, 0.868] | 0.839 | 23 / 1 of 24 | 1.02 (7001) |

## B V5T. The gain survives: holds

Size, by the intervals at both budgets: G0+SJ to 0.88 [0.81, 0.97] and 0.88 [0.80, 0.98] of what it is without it.

| condition | value | limit | holds |
|---|---|---|---|
| V5T at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.884) | 0.973 | < 1 | yes |
| V5T at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 20 | >= 0.75 x 24 | yes |
| V5T at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.884) | 0.980 | < 1 | yes |
| V5T at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 20 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5T | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.884 [0.807, 0.973] | 0.821 | 20 / 4 of 24 | 1.51 (7001) |
| V5T | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.884 [0.804, 0.980] | 0.794 | 20 / 4 of 24 | 1.56 (7001) |

## B V5M. No harm: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| V5M at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.941 | <= 1.05 | yes |
| V5M at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 0.988 | <= 1.15 | yes |
| V5M at 16,384/2,048, theta, W1: GM+SJx4 / GMx4 | 1.031 | <= 1.05 | yes |
| V5M at 16,384/2,048, theta, W1: GM+SJx4 / GMx4, upper end of the interval | 1.092 | <= 1.15 | yes |
| V5M at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.872 | <= 1.05 | yes |
| V5M at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.914 | <= 1.15 | yes |
| V5M at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 1.028 | <= 1.05 | yes |
| V5M at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 1.078 | <= 1.15 | yes |
| V5M at 4,096/512, theta, W5: GM+SJ / GM | 0.940 | <= 1.05 | yes |
| V5M at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 0.995 | <= 1.15 | yes |
| V5M at 4,096/512, theta, W1: GM+SJ / GM | 1.026 | <= 1.05 | yes |
| V5M at 4,096/512, theta, W1: GM+SJ / GM, upper end of the interval | 1.086 | <= 1.15 | yes |
| V5M at 4,096/512, theta, W5: G0+SJ / G0 | 0.890 | <= 1.05 | yes |
| V5M at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.936 | <= 1.15 | yes |
| V5M at 4,096/512, theta, W1: G0+SJ / G0 | 1.018 | <= 1.05 | yes |
| V5M at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 1.065 | <= 1.15 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5M | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.967 [0.941, 0.990] | 0.985 | 14 / 10 of 24 | 1.09 (7001) |
| V5M | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.919 [0.904, 0.935] | 0.922 | 24 / 0 of 24 | 1.00 (7001) |
| V5M | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.913 [0.878, 0.943] | 0.918 | 22 / 2 of 24 | 1.02 (7001) |
| V5M | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.909 [0.895, 0.924] | 0.923 | 24 / 0 of 24 | 0.98 (7013) |
| V5M | 4,096/512 | generating | W5 | GM+SJ / GM | 0.967 [0.943, 0.995] | 0.974 | 17 / 7 of 24 | 1.12 (7001) |
| V5M | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.923 [0.908, 0.939] | 0.927 | 23 / 1 of 24 | 1.01 (7001) |
| V5M | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.927 [0.891, 0.961] | 0.917 | 20 / 4 of 24 | 1.07 (7001) |
| V5M | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.907 [0.893, 0.922] | 0.920 | 24 / 0 of 24 | 0.96 (7004) |

## B V5M. The gain survives: holds

Size, by the intervals at both budgets: G0+SJ to 0.87 [0.83, 0.91] and 0.89 [0.85, 0.94] of what it is without it.

| condition | value | limit | holds |
|---|---|---|---|
| V5M at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.872) | 0.914 | < 1 | yes |
| V5M at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 21 | >= 0.75 x 24 | yes |
| V5M at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.890) | 0.936 | < 1 | yes |
| V5M at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 20 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5M | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.872 [0.831, 0.914] | 0.877 | 21 / 3 of 24 | 1.05 (7001) |
| V5M | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.890 [0.847, 0.936] | 0.882 | 20 / 4 of 24 | 1.11 (7007) |

## B V5Q. No harm: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| V5Q at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.881 | <= 1.05 | yes |
| V5Q at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 0.969 | <= 1.15 | yes |
| V5Q at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.765 | <= 1.05 | yes |
| V5Q at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.826 | <= 1.15 | yes |
| V5Q at 4,096/512, theta, W5: GM+SJ / GM | 0.889 | <= 1.05 | yes |
| V5Q at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 0.969 | <= 1.15 | yes |
| V5Q at 4,096/512, theta, W5: G0+SJ / G0 | 0.767 | <= 1.05 | yes |
| V5Q at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.834 | <= 1.15 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5Q | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.908 [0.847, 0.953] | 0.855 | 21 / 3 of 24 | 1.17 (7014) |
| V5Q | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.818 [0.794, 0.843] | 0.817 | 24 / 0 of 24 | 0.93 (7016) |
| V5Q | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.827 [0.768, 0.887] | 0.794 | 22 / 2 of 24 | 1.11 (7010) |
| V5Q | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.802 [0.778, 0.827] | 0.801 | 24 / 0 of 24 | 0.91 (7016) |
| V5Q | 4,096/512 | generating | W5 | GM+SJ / GM | 0.906 [0.848, 0.952] | 0.854 | 21 / 3 of 24 | 1.16 (7014) |
| V5Q | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.815 [0.791, 0.841] | 0.821 | 24 / 0 of 24 | 0.93 (7016) |
| V5Q | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.832 [0.771, 0.892] | 0.775 | 22 / 2 of 24 | 1.12 (7010) |
| V5Q | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.797 [0.772, 0.823] | 0.794 | 24 / 0 of 24 | 0.91 (7016) |

## B V5Q. The gain survives: holds

Size, by the intervals at both budgets: G0+SJ by at least 15 %.

| condition | value | limit | holds |
|---|---|---|---|
| V5Q at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.765) | 0.826 | < 1 | yes |
| V5Q at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 23 | >= 0.75 x 24 | yes |
| V5Q at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.767) | 0.834 | < 1 | yes |
| V5Q at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 23 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5Q | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.765 [0.710, 0.826] | 0.725 | 23 / 1 of 24 | 1.05 (7014) |
| V5Q | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.767 [0.714, 0.834] | 0.741 | 23 / 1 of 24 | 1.11 (7014) |

## V5T: how far b really turns

Made again from the seeds, no score is used. b goes from one random curve to an independent one: a turn by 90 degrees and a constant size are right in the mean over streams, not in each. Over 24 streams, median [smallest, largest]: angle between the first and the last segment's b 88 [71, 106] degrees; its size at the last segment over that at the first 0.98 [0.72, 1.53]; the smallest size on the way over the first 0.98 [0.72, 1.00], the largest 1.05 [1.00, 1.53].

## Whose advantage: ln(RMSE ratio) from the paper's code to our arm, in both orders

First order: filter, memory, correction. Second order: correction given to the paper's code first (its own restarts), then filter, then memory. A share is quoted as the range of the two. GM+SJ is split into all three whoever the candidate is; G0+SJ has no memory.

| cell | stay / jump points | to | measure | whole | part | first order | second order | share |
|---|---|---|---|---|---|---|---|---|
| D5 | 16,384/2,048 | G0+SJx4 | theta | 0.782 | filter | P-B-BRPC-F-16384 / G0x4: +0.257 [+0.041, +0.477] | P-B-BRPC-F-16384+own / G0+SJx4: +0.592 [+0.334, +0.876] | 33-76 % |
| D5 | 16,384/2,048 | G0+SJx4 | theta | 0.782 | correction | G0x4 / G0+SJx4: +0.525 [+0.445, +0.597] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.190 [+0.092, +0.331] | 24-67 % |
| D5 | 16,384/2,048 | G0+SJx4 | response | 0.563 | filter | P-B-BRPC-F-16384 / G0x4: +0.271 [+0.217, +0.319] | P-B-BRPC-F-16384+own / G0+SJx4: +0.430 [+0.395, +0.460] | 48-76 % |
| D5 | 16,384/2,048 | G0+SJx4 | response | 0.563 | correction | G0x4 / G0+SJx4: +0.293 [+0.264, +0.330] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.133 [+0.108, +0.159] | 24-52 % |
| D5 | 16,384/2,048 | GM+SJx4 | theta | 1.058 | filter | P-B-BRPC-F-16384 / G0x4: +0.257 [+0.041, +0.477] | P-B-BRPC-F-16384+own / G0+SJx4: +0.592 [+0.334, +0.876] | 24-56 % |
| D5 | 16,384/2,048 | GM+SJx4 | theta | 1.058 | memory | G0x4 / GMx4: +0.388 [+0.304, +0.492] | G0+SJx4 / GM+SJx4: +0.276 [+0.210, +0.352] | 26-37 % |
| D5 | 16,384/2,048 | GM+SJx4 | theta | 1.058 | correction | GMx4 / GM+SJx4: +0.413 [+0.321, +0.491] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.190 [+0.092, +0.331] | 18-39 % |
| D5 | 16,384/2,048 | GM+SJx4 | response | 0.642 | filter | P-B-BRPC-F-16384 / G0x4: +0.271 [+0.217, +0.319] | P-B-BRPC-F-16384+own / G0+SJx4: +0.430 [+0.395, +0.460] | 42-67 % |
| D5 | 16,384/2,048 | GM+SJx4 | response | 0.642 | memory | G0x4 / GMx4: +0.114 [+0.093, +0.137] | G0+SJx4 / GM+SJx4: +0.078 [+0.061, +0.098] | 12-18 % |
| D5 | 16,384/2,048 | GM+SJx4 | response | 0.642 | correction | GMx4 / GM+SJx4: +0.257 [+0.233, +0.283] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.133 [+0.108, +0.159] | 21-40 % |
| D5 | 4,096/512 | G0+SJ | theta | 0.737 | filter | P-B-BRPC-F-16384 / G0: +0.175 [-0.043, +0.409] | P-B-BRPC-F-16384+own / G0+SJ: +0.547 [+0.290, +0.836] | 24-74 % |
| D5 | 4,096/512 | G0+SJ | theta | 0.737 | correction | G0 / G0+SJ: +0.562 [+0.477, +0.632] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.190 [+0.092, +0.331] | 26-76 % |
| D5 | 4,096/512 | G0+SJ | response | 0.568 | filter | P-B-BRPC-F-16384 / G0: +0.259 [+0.209, +0.308] | P-B-BRPC-F-16384+own / G0+SJ: +0.435 [+0.409, +0.459] | 46-77 % |
| D5 | 4,096/512 | G0+SJ | response | 0.568 | correction | G0 / G0+SJ: +0.309 [+0.277, +0.343] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.133 [+0.108, +0.159] | 23-54 % |
| D5 | 4,096/512 | GM+SJ | theta | 0.998 | filter | P-B-BRPC-F-16384 / G0: +0.175 [-0.043, +0.409] | P-B-BRPC-F-16384+own / G0+SJ: +0.547 [+0.290, +0.836] | 18-55 % |
| D5 | 4,096/512 | GM+SJ | theta | 0.998 | memory | G0 / GM: +0.396 [+0.279, +0.513] | G0+SJ / GM+SJ: +0.260 [+0.186, +0.334] | 26-40 % |
| D5 | 4,096/512 | GM+SJ | theta | 0.998 | correction | GM / GM+SJ: +0.426 [+0.337, +0.495] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.190 [+0.092, +0.331] | 19-43 % |
| D5 | 4,096/512 | GM+SJ | response | 0.641 | filter | P-B-BRPC-F-16384 / G0: +0.259 [+0.209, +0.308] | P-B-BRPC-F-16384+own / G0+SJ: +0.435 [+0.409, +0.459] | 40-68 % |
| D5 | 4,096/512 | GM+SJ | response | 0.641 | memory | G0 / GM: +0.130 [+0.115, +0.147] | G0+SJ / GM+SJ: +0.073 [+0.055, +0.091] | 11-20 % |
| D5 | 4,096/512 | GM+SJ | response | 0.641 | correction | GM / GM+SJ: +0.252 [+0.227, +0.278] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.133 [+0.108, +0.159] | 21-39 % |

## S. Gain against the shared part (no limit; it should fall from line to line)

| realised shared share | cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|---|
| 0.01 | V5_00 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.971 [0.946, 0.989] | 0.984 | 12 / 2 of 16 | 1.02 (7010) |
| 0.01 | V5_00 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.985 [0.972, 0.995] | 0.992 | 12 / 2 of 16 | 1.01 (7008) |
| 0.01 | V5_00 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.966 [0.928, 0.995] | 0.974 | 9 / 5 of 16 | 1.05 (7004) |
| 0.01 | V5_00 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.979 [0.963, 0.992] | 0.982 | 11 / 3 of 16 | 1.01 (7004) |
| 0.18 | V5_25 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.902 [0.872, 0.932] | 0.909 | 40 / 8 of 48 | 1.14 (7029) |
| 0.18 | V5_25 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.905 [0.894, 0.918] | 0.913 | 48 / 0 of 48 | 0.99 (7028) |
| 0.18 | V5_25 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.901 [0.868, 0.932] | 0.920 | 39 / 9 of 48 | 1.16 (7003) |
| 0.18 | V5_25 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.907 [0.895, 0.919] | 0.910 | 48 / 0 of 48 | 1.00 (7028) |
| 0.46 | V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.753 [0.711, 0.796] | 0.740 | 44 / 4 of 48 | 1.14 (7034) |
| 0.46 | V5_55 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.773 [0.755, 0.790] | 0.775 | 48 / 0 of 48 | 0.90 (7028) |
| 0.46 | V5_55 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.754 [0.713, 0.798] | 0.740 | 45 / 3 of 48 | 1.13 (7034) |
| 0.46 | V5_55 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.771 [0.754, 0.787] | 0.775 | 48 / 0 of 48 | 0.89 (7040) |
| 0.79 | V5_90 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.690 [0.567, 0.819] | 0.585 | 21 / 3 of 24 | 1.30 (7019) |
| 0.79 | V5_90 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.570 [0.548, 0.594] | 0.554 | 24 / 0 of 24 | 0.69 (7007) |
| 0.79 | V5_90 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.676 [0.561, 0.799] | 0.550 | 21 / 3 of 24 | 1.31 (7019) |
| 0.79 | V5_90 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.566 [0.543, 0.591] | 0.554 | 24 / 0 of 24 | 0.68 (7007) |

## The paper's code in the other cells (twelve streams, no limit)

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_25 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.643 [0.584, 0.694] | 0.672 | 12 / 0 of 12 | 0.77 (7006) |
| V5_25 | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.656 [0.595, 0.716] | 0.668 | 12 / 0 of 12 | 0.83 (7002) |
| V5_25 | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.944 [0.883, 1.002] | 0.990 | 6 / 6 of 12 | 1.09 (7008) |
| V5_90 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.431 [0.320, 0.573] | 0.340 | 12 / 0 of 12 | 0.83 (7007) |
| V5_90 | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.436 [0.326, 0.573] | 0.372 | 12 / 0 of 12 | 0.82 (7007) |
| V5_90 | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.715 [0.627, 0.808] | 0.745 | 12 / 0 of 12 | 0.90 (7007) |
| V5R | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.605 [0.537, 0.679] | 0.599 | 12 / 0 of 12 | 0.88 (7001) |
| V5R | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.609 [0.535, 0.686] | 0.605 | 12 / 0 of 12 | 0.88 (7001) |
| V5R | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.864 [0.810, 0.925] | 0.935 | 12 / 0 of 12 | 0.97 (7001) |
| V5I | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.613 [0.557, 0.670] | 0.630 | 12 / 0 of 12 | 0.80 (7007) |
| V5I | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.616 [0.563, 0.671] | 0.617 | 12 / 0 of 12 | 0.77 (7007) |
| V5I | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.919 [0.849, 0.996] | 0.942 | 10 / 2 of 12 | 1.11 (7008) |
| V5T | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.655 [0.567, 0.747] | 0.606 | 12 / 0 of 12 | 0.93 (7001) |
| V5T | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.666 [0.571, 0.768] | 0.642 | 12 / 0 of 12 | 0.98 (7001) |
| V5T | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.915 [0.850, 0.982] | 0.933 | 9 / 3 of 12 | 1.19 (7010) |
| V5M | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.727 [0.659, 0.788] | 0.754 | 12 / 0 of 12 | 0.93 (7002) |
| V5M | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.763 [0.682, 0.839] | 0.777 | 11 / 1 of 12 | 1.03 (7007) |
| V5M | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.938 [0.863, 1.017] | 0.912 | 10 / 2 of 12 | 1.25 (7008) |
| V5Q | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.502 [0.442, 0.568] | 0.516 | 12 / 0 of 12 | 0.76 (7010) |
| V5Q | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.514 [0.456, 0.580] | 0.507 | 12 / 0 of 12 | 0.79 (7010) |
| V5Q | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.915 [0.823, 1.011] | 0.897 | 7 / 5 of 12 | 1.12 (7011) |
| V5U | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.621 [0.528, 0.713] | 0.580 | 12 / 0 of 12 | 0.94 (7010) |
| V5U | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.635 [0.537, 0.733] | 0.600 | 11 / 1 of 12 | 1.02 (7010) |
| V5U | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.899 [0.813, 0.983] | 0.915 | 7 / 5 of 12 | 1.20 (7010) |
| V5W | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-16384 | 0.782 [0.667, 0.909] | 0.737 | 11 / 1 of 12 | 1.30 (7011) |
| V5W | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-16384 | 0.765 [0.663, 0.873] | 0.745 | 11 / 1 of 12 | 1.17 (7011) |
| V5W | - | theta | W5 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.851 [0.777, 0.918] | 0.848 | 11 / 1 of 12 | 1.01 (7007) |

## The archive against the regimes

Means over runs at the end of a stream (no arm sees the regimes' names): archived segments; of them with batches of two regimes; regimes seen; groups; regimes split over several groups; groups that hold several regimes; rho; cosines per input (median); the correction's own simulator work per batch in parameter vectors x rows, first with the additive tables, then for a simulator without them.

| cell | arm | archived | mixed | regimes | groups | split | merged | rho | cosines | work, tables | work, general |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V5_25 | G0+SJx4 | 14.8 | 0.2 | 5.0 | 5.0 | 0.0 | 0.0 | 0.50 | 5 | 8.5e+04 | 2.4e+06 |
| V5_25 | G0+SJ | 14.7 | 0.2 | 5.0 | 5.0 | 0.0 | 0.0 | 0.50 | 5 | 8.4e+04 | 2.4e+06 |
| V5_25 | P-B-BRPC-F-16384+own | 14.4 | 5.7 | 5.0 | 5.1 | 0.2 | 0.1 | 0.60 | 5 | - | - |
| V5_90 | G0+SJx4 | 14.1 | 0.0 | 5.0 | 5.0 | 0.0 | 0.0 | 0.94 | 5 | 8.5e+04 | 2.4e+06 |
| V5_90 | G0+SJ | 14.1 | 0.0 | 5.0 | 5.0 | 0.1 | 0.1 | 0.94 | 5 | 8.5e+04 | 2.4e+06 |
| V5_90 | P-B-BRPC-F-16384+own | 13.1 | 6.0 | 5.0 | 5.0 | 0.4 | 0.2 | 0.95 | 5 | - | - |
| D5 | G0+SJx4 | 13.5 | 0.6 | 5.0 | 4.7 | 0.1 | 0.3 | 0.84 | 5 | 1.2e+05 | 2.2e+06 |
| D5 | G0+SJ | 13.6 | 0.6 | 5.0 | 4.7 | 0.1 | 0.3 | 0.84 | 5 | 1.2e+05 | 2.2e+06 |
| D5 | P-B-BRPC-F-16384+own | 10.9 | 6.3 | 4.5 | 4.8 | 0.6 | 0.4 | 0.86 | 5 | - | - |
| V5R | G0+SJx4 | 14.6 | 0.1 | 5.0 | 5.0 | 0.1 | 0.0 | 0.79 | 40 | 6.2e+04 | 2.4e+06 |
| V5R | G0+SJ | 14.7 | 0.1 | 5.0 | 5.0 | 0.1 | 0.0 | 0.79 | 40 | 6.1e+04 | 2.4e+06 |
| V5R | P-B-BRPC-F-16384+own | 14.0 | 5.3 | 5.0 | 5.2 | 0.2 | 0.0 | 0.79 | 40 | - | - |
| V5I | G0+SJx4 | 14.8 | 0.2 | 5.0 | 5.0 | 0.0 | 0.0 | 0.77 | 5 | 8e+04 | 2.4e+06 |
| V5I | G0+SJ | 15.0 | 0.2 | 5.0 | 5.0 | 0.0 | 0.0 | 0.77 | 5 | 8e+04 | 2.4e+06 |
| V5I | P-B-BRPC-F-16384+own | 14.6 | 6.2 | 5.0 | 5.2 | 0.5 | 0.4 | 0.79 | 5 | - | - |
| V5T | G0+SJx4 | 14.4 | 0.1 | 5.0 | 5.1 | 0.2 | 0.0 | 0.76 | 5 | 8.5e+04 | 2.4e+06 |
| V5T | G0+SJ | 14.4 | 0.1 | 5.0 | 5.1 | 0.2 | 0.0 | 0.76 | 5 | 8.5e+04 | 2.4e+06 |
| V5T | P-B-BRPC-F-16384+own | 14.1 | 6.8 | 5.0 | 5.2 | 0.3 | 0.1 | 0.79 | 5 | - | - |
| V5M | G0+SJx4 | 14.8 | 0.1 | 5.0 | 5.1 | 0.1 | 0.0 | 0.53 | 5 | 8.4e+04 | 2.4e+06 |
| V5M | G0+SJ | 14.8 | 0.1 | 5.0 | 5.1 | 0.1 | 0.0 | 0.53 | 5 | 8.3e+04 | 2.4e+06 |
| V5M | P-B-BRPC-F-16384+own | 15.3 | 5.5 | 5.0 | 5.0 | 0.0 | 0.0 | 0.54 | 5 | - | - |
| V5Q | G0+SJx4 | 14.3 | 0.1 | 5.0 | 5.0 | 0.0 | 0.0 | 0.79 | 5 | 8.7e+04 | 2.4e+06 |
| V5Q | G0+SJ | 14.2 | 0.2 | 5.0 | 5.1 | 0.1 | 0.0 | 0.79 | 5 | 8.6e+04 | 2.3e+06 |
| V5Q | P-B-BRPC-F-16384+own | 14.7 | 7.2 | 5.0 | 5.1 | 0.2 | 0.2 | 0.83 | 5 | - | - |
| S3 | G0+SJ | 14.0 | 0.0 | 5.0 | 5.0 | 0.0 | 0.0 | 0.04 | 40 | 5.6e+04 | 1.3e+06 |
| V3_00 | G0+SJ | 14.2 | 0.6 | 5.0 | 5.1 | 0.2 | 0.1 | 0.12 | 5 | 6.3e+04 | 1.3e+06 |
| V3_90 | G0+SJ | 14.1 | 0.0 | 5.0 | 5.0 | 0.0 | 0.0 | 0.96 | 5 | 6.2e+04 | 1.3e+06 |
| D3 | G0+SJ | 12.8 | 0.9 | 4.9 | 5.0 | 0.2 | 0.2 | 0.86 | 5 | 8.9e+04 | 1.2e+06 |
| V5U | G0+SJx4 | 14.7 | 0.1 | 14.1 | 14.0 | 0.0 | 0.0 | 0.91 | 5 | 9.8e+04 | 2.4e+06 |
| V5U | G0+SJ | 14.7 | 0.1 | 14.1 | 14.0 | 0.0 | 0.0 | 0.91 | 5 | 9.7e+04 | 2.4e+06 |
| V5U | P-B-BRPC-F-16384+own | 14.3 | 6.6 | 13.8 | 13.6 | 0.1 | 0.2 | 0.91 | 5 | - | - |
| V5W | G0+SJx4 | 14.9 | 0.2 | 5.0 | 5.1 | 0.2 | 0.0 | 0.80 | 5 | 9.7e+04 | 2.4e+06 |
| V5W | G0+SJ | 14.6 | 0.3 | 5.0 | 5.1 | 0.1 | 0.0 | 0.80 | 5 | 9.5e+04 | 2.4e+06 |
| V5W | P-B-BRPC-F-16384+own | 15.4 | 5.7 | 5.0 | 5.5 | 0.5 | 0.0 | 0.81 | 5 | - | - |

## The streams' own shares

Of the regimes' discrepancies as the projection leaves them: the shared part of the mean square (one-way random effects), the whole; regimes drawn for one kept; median distance of a target from its generating theta (largest coordinate).

| cell | shared share | mean square | drawn per regime | moved |
|---|---|---|---|---|
| V5_25 | 0.18 | 0.231 | 11.5 | 0.20 |
| V5_90 | 0.79 | 0.259 | 25.4 | 0.20 |
| D5 | 0.53 | 0.330 | - | - |
| V5R | 0.51 | 0.263 | 26.8 | 0.02 |
| V5I | 0.52 | 0.274 | 23.7 | 0.14 |
| V5T | 0.44 | 0.238 | 41.0 | 0.20 |
| V5M | 0.20 | 0.241 | 13.4 | 0.19 |
| V5Q | 0.46 | 0.239 | 14.1 | 0.18 |
| S3 | - | - | - | - |
| V3_00 | 0.01 | 0.285 | 2.2 | 0.11 |
| V3_90 | 0.84 | 0.277 | 2.1 | 0.12 |
| D3 | 0.56 | 0.370 | - | - |
| V5U | 0.46 | 0.239 | 13.5 | 0.19 |
| V5W | 0.46 | 0.281 | 1.0 | 0.29 |

## Raw errors

RMSE of theta against the projection: W0 segment 1; W1 later first visits, W2 returns (first two batches); W3, W4 their batches 3 to 10; W5 all batches after segment 1. Beside it W5 against the generating theta and the RMSE of the response forecast (batches 2-10 of a segment). x4: 16,384/2,048 stay/jump points, else 4,096/512.

### V5_25, 48 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 48 | 0.7661 | 0.7351 | 0.7414 | 0.7351 | 0.7414 | 0.7396 | 0.7673 | - |
| G0 | 48 | 0.2687 | 0.4511 | 0.4559 | 0.2058 | 0.2145 | 0.2780 | 0.3433 | 0.3598 |
| G0+SH | 48 | 0.2687 | 0.4545 | 0.4071 | 0.2124 | 0.1718 | 0.2503 | 0.3185 | 0.3240 |
| G0+SJ | 48 | 0.2687 | 0.4544 | 0.4070 | 0.2084 | 0.1741 | 0.2504 | 0.3209 | 0.3263 |
| GM | 48 | 0.2643 | 0.4616 | 0.2495 | 0.2028 | 0.1377 | 0.2032 | 0.2873 | 0.3308 |
| GM+SJ | 48 | 0.2643 | 0.4631 | 0.2205 | 0.2084 | 0.1179 | 0.1925 | 0.2797 | 0.3030 |
| G0+SHx4 | 48 | 0.2676 | 0.4480 | 0.4031 | 0.2031 | 0.1634 | 0.2436 | 0.3143 | 0.3207 |
| G0+SJx4 | 48 | 0.2676 | 0.4519 | 0.4043 | 0.2050 | 0.1625 | 0.2444 | 0.3158 | 0.3230 |
| G0x4 | 48 | 0.2676 | 0.4477 | 0.4512 | 0.2021 | 0.2028 | 0.2709 | 0.3378 | 0.3569 |
| GM+SJx4 | 48 | 0.2675 | 0.4601 | 0.2191 | 0.2019 | 0.1182 | 0.1904 | 0.2781 | 0.3008 |
| GMx4 | 48 | 0.2675 | 0.4573 | 0.2443 | 0.1977 | 0.1427 | 0.2026 | 0.2861 | 0.3295 |
| P-B-BRPC-F-16384 | 12 | 0.2004 | 0.6053 | 0.6597 | 0.2111 | 0.2591 | 0.3629 | 0.4205 | 0.5276 |
| P-B-BRPC-F-16384 clipped | 12 | 0.2003 | 0.6052 | 0.6588 | 0.2101 | 0.2581 | 0.3621 | 0.4197 | - |
| P-B-BRPC-F-16384+own | 12 | 0.2004 | 0.5832 | 0.6138 | 0.2268 | 0.2377 | 0.3425 | 0.3905 | 0.4799 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.2003 | 0.5826 | 0.6135 | 0.2264 | 0.2373 | 0.3422 | 0.3902 | - |

### V5_90, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7909 | 0.7763 | 0.7792 | 0.7763 | 0.7792 | 0.7784 | 0.8008 | - |
| G0 | 24 | 0.2681 | 0.5096 | 0.5045 | 0.2432 | 0.2209 | 0.3043 | 0.3682 | 0.3768 |
| G0+SH | 24 | 0.2681 | 0.4380 | 0.2409 | 0.2304 | 0.1383 | 0.2057 | 0.2201 | 0.2121 |
| G0+SJ | 24 | 0.2681 | 0.4313 | 0.2471 | 0.2282 | 0.1393 | 0.2058 | 0.2212 | 0.2132 |
| GM | 24 | 0.2647 | 0.5269 | 0.3116 | 0.2365 | 0.1502 | 0.2354 | 0.3164 | 0.3511 |
| GM+SJ | 24 | 0.2647 | 0.4443 | 0.1599 | 0.2329 | 0.1498 | 0.2004 | 0.1998 | 0.2046 |
| G0+SHx4 | 24 | 0.2678 | 0.4352 | 0.2403 | 0.2183 | 0.1383 | 0.2022 | 0.2156 | 0.2107 |
| G0+SJx4 | 24 | 0.2678 | 0.4344 | 0.2441 | 0.2200 | 0.1361 | 0.2024 | 0.2182 | 0.2118 |
| G0x4 | 24 | 0.2678 | 0.5082 | 0.4989 | 0.2296 | 0.2032 | 0.2932 | 0.3581 | 0.3717 |
| GM+SJx4 | 24 | 0.2676 | 0.4460 | 0.1542 | 0.2230 | 0.1531 | 0.1988 | 0.1933 | 0.2016 |
| GMx4 | 24 | 0.2676 | 0.5287 | 0.3112 | 0.2278 | 0.1532 | 0.2347 | 0.3153 | 0.3479 |
| P-B-BRPC-F-16384 | 12 | 0.3447 | 0.6229 | 0.6673 | 0.3091 | 0.3383 | 0.4160 | 0.4533 | 0.5566 |
| P-B-BRPC-F-16384 clipped | 12 | 0.3447 | 0.6229 | 0.6664 | 0.3085 | 0.3382 | 0.4156 | 0.4530 | - |
| P-B-BRPC-F-16384+own | 12 | 0.3447 | 0.5954 | 0.4964 | 0.2659 | 0.1711 | 0.2972 | 0.3178 | 0.3488 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.3447 | 0.5954 | 0.4963 | 0.2658 | 0.1711 | 0.2972 | 0.3178 | - |

### D5, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.4398 | 0.4774 | 0.4701 | 0.4774 | 0.4701 | 0.4722 | - | - |
| family mean | 24 | 0.2830 | 0.3071 | 0.3024 | 0.3071 | 0.3024 | 0.3038 | - | - |
| G0 | 24 | 0.3401 | 0.4758 | 0.4849 | 0.1844 | 0.2565 | 0.3032 | - | 0.4223 |
| G0+SH | 24 | 0.3401 | 0.4098 | 0.3138 | 0.1485 | 0.0946 | 0.1839 | - | 0.3217 |
| G0+SJ | 24 | 0.3401 | 0.3928 | 0.2914 | 0.1439 | 0.0756 | 0.1701 | - | 0.3104 |
| GM | 24 | 0.3399 | 0.4591 | 0.2399 | 0.1733 | 0.1560 | 0.2026 | - | 0.3738 |
| GM+SJ | 24 | 0.3399 | 0.3793 | 0.1191 | 0.1340 | 0.0639 | 0.1292 | - | 0.2883 |
| G0+SHx4 | 24 | 0.3104 | 0.4070 | 0.3077 | 0.1297 | 0.0789 | 0.1743 | - | 0.3225 |
| G0+SJx4 | 24 | 0.3104 | 0.3888 | 0.2870 | 0.1294 | 0.0692 | 0.1642 | - | 0.3120 |
| G0x4 | 24 | 0.3104 | 0.4691 | 0.4779 | 0.1728 | 0.2231 | 0.2837 | - | 0.4195 |
| GM+SJx4 | 24 | 0.3130 | 0.3729 | 0.1111 | 0.1248 | 0.0616 | 0.1242 | - | 0.2879 |
| GMx4 | 24 | 0.3130 | 0.4549 | 0.2366 | 0.1631 | 0.1437 | 0.1942 | - | 0.3747 |
| P-B-BRPC-F-16384 | 16 | 0.3650 | 0.4941 | 0.4633 | 0.2749 | 0.3440 | 0.3599 | - | 0.5484 |
| P-B-BRPC-F-16384 clipped | 16 | 0.3640 | 0.4740 | 0.4460 | 0.2484 | 0.3203 | 0.3376 | - | - |
| P-B-BRPC-F-16384+ours | 16 | 0.3650 | 0.4378 | 0.3652 | 0.2088 | 0.1597 | 0.2335 | - | 0.4649 |
| P-B-BRPC-F-16384+ours clipped | 16 | 0.3640 | 0.4378 | 0.3652 | 0.2051 | 0.1596 | 0.2328 | - | - |
| P-B-BRPC-F-16384+own | 16 | 0.3650 | 0.4645 | 0.4104 | 0.2533 | 0.2563 | 0.2977 | - | 0.4802 |
| P-B-BRPC-F-16384+own clipped | 16 | 0.3640 | 0.4431 | 0.3943 | 0.2258 | 0.2312 | 0.2750 | - | - |
| P-B-BRPC-F-16384-h0.02 | 16 | 0.3580 | 0.5129 | 0.4842 | 0.2611 | 0.3372 | 0.3593 | - | 0.5510 |
| P-B-BRPC-F-16384-h0.02 clipped | 16 | 0.3572 | 0.5059 | 0.4771 | 0.2543 | 0.3158 | 0.3449 | - | - |
| P-B-BRPC-F-8192 | 16 | 0.4046 | 0.5509 | 0.4969 | 0.3961 | 0.3924 | 0.4201 | - | 0.5538 |
| P-B-BRPC-F-8192 clipped | 16 | 0.4038 | 0.5280 | 0.4727 | 0.3628 | 0.3684 | 0.3943 | - | - |
| P-B-BRPC-F-8192+ours | 16 | 0.4046 | 0.4567 | 0.4144 | 0.2669 | 0.2168 | 0.2821 | - | 0.4715 |
| P-B-BRPC-F-8192+ours clipped | 16 | 0.4038 | 0.4472 | 0.4101 | 0.2444 | 0.2162 | 0.2753 | - | - |
| P-B-BRPC-F-8192+own | 16 | 0.4046 | 0.4933 | 0.4107 | 0.3000 | 0.2511 | 0.3076 | - | 0.4898 |
| P-B-BRPC-F-8192+own clipped | 16 | 0.4038 | 0.4720 | 0.4053 | 0.2736 | 0.2479 | 0.2974 | - | - |
| P-BRPC-F-16384 | 16 | 0.5587 | 0.8322 | 0.9412 | 0.7944 | 0.9378 | 0.9016 | - | 0.6225 |
| P-BRPC-F-16384 clipped | 16 | 0.5247 | 0.6960 | 0.7013 | 0.6462 | 0.6662 | 0.6686 | - | - |
| P-BRPC-F-8192 | 16 | 0.5287 | 0.8855 | 1.0117 | 0.8851 | 1.0065 | 0.9741 | - | 0.6406 |
| P-BRPC-F-8192 clipped | 16 | 0.5149 | 0.7056 | 0.7524 | 0.6778 | 0.7228 | 0.7161 | - | - |
| P-C-BRPC-F-16384 | 16 | 0.4973 | 0.5441 | 0.5658 | 0.3992 | 0.4776 | 0.4790 | - | 0.5943 |
| P-C-BRPC-F-16384 clipped | 16 | 0.4858 | 0.5411 | 0.5596 | 0.3802 | 0.4627 | 0.4657 | - | - |
| P-C-BRPC-F-8192 | 16 | 0.4658 | 0.5663 | 0.5953 | 0.4491 | 0.5019 | 0.5089 | - | 0.6003 |
| P-C-BRPC-F-8192 clipped | 16 | 0.4628 | 0.5644 | 0.5882 | 0.4340 | 0.4736 | 0.4887 | - | - |

### V5R, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.8010 | 0.7466 | 0.7578 | 0.7466 | 0.7578 | 0.7546 | 0.7541 | - |
| G0 | 24 | 0.3275 | 0.4891 | 0.5028 | 0.2394 | 0.2485 | 0.3133 | 0.3130 | 0.7113 |
| G0+SH | 24 | 0.3275 | 0.4503 | 0.3696 | 0.2105 | 0.1324 | 0.2264 | 0.2261 | 0.5245 |
| G0+SJ | 24 | 0.3275 | 0.4576 | 0.3927 | 0.2190 | 0.1598 | 0.2440 | 0.2436 | 0.5559 |
| GM | 24 | 0.3253 | 0.4913 | 0.2676 | 0.2364 | 0.1792 | 0.2348 | 0.2346 | 0.6962 |
| GM+SJ | 24 | 0.3253 | 0.4593 | 0.1980 | 0.2160 | 0.1206 | 0.1914 | 0.1911 | 0.5430 |
| G0+SHx4 | 24 | 0.3236 | 0.4463 | 0.3728 | 0.1994 | 0.1305 | 0.2237 | 0.2234 | 0.5244 |
| G0+SJx4 | 24 | 0.3236 | 0.4553 | 0.3966 | 0.2153 | 0.1508 | 0.2406 | 0.2403 | 0.5560 |
| G0x4 | 24 | 0.3236 | 0.4845 | 0.4956 | 0.2304 | 0.2352 | 0.3037 | 0.3034 | 0.7105 |
| GM+SJx4 | 24 | 0.3226 | 0.4522 | 0.1977 | 0.2003 | 0.1211 | 0.1866 | 0.1862 | 0.5429 |
| GMx4 | 24 | 0.3226 | 0.4866 | 0.2724 | 0.2240 | 0.1777 | 0.2316 | 0.2314 | 0.6961 |
| P-B-BRPC-F-16384 | 12 | 0.3648 | 0.6228 | 0.6859 | 0.2206 | 0.2773 | 0.3801 | 0.3792 | 0.5994 |
| P-B-BRPC-F-16384 clipped | 12 | 0.3645 | 0.6228 | 0.6854 | 0.2205 | 0.2771 | 0.3798 | 0.3790 | - |
| P-B-BRPC-F-16384+own | 12 | 0.3648 | 0.5660 | 0.6290 | 0.2025 | 0.2033 | 0.3283 | 0.3277 | 0.5041 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.3645 | 0.5660 | 0.6280 | 0.2024 | 0.2019 | 0.3276 | 0.3270 | - |

### V5I, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7304 | 0.7812 | 0.7713 | 0.7812 | 0.7713 | 0.7741 | 0.7818 | - |
| G0 | 24 | 0.1932 | 0.4734 | 0.4770 | 0.2128 | 0.2330 | 0.2944 | 0.3067 | 0.5907 |
| G0+SH | 24 | 0.1932 | 0.4604 | 0.4455 | 0.2080 | 0.2008 | 0.2709 | 0.2800 | 0.5589 |
| G0+SJ | 24 | 0.1932 | 0.4567 | 0.4450 | 0.2060 | 0.1993 | 0.2695 | 0.2800 | 0.5606 |
| GM | 24 | 0.1931 | 0.4806 | 0.2534 | 0.2024 | 0.1451 | 0.2092 | 0.2284 | 0.5709 |
| GM+SJ | 24 | 0.1931 | 0.4593 | 0.2015 | 0.1981 | 0.1349 | 0.1930 | 0.2086 | 0.5432 |
| G0+SHx4 | 24 | 0.1897 | 0.4616 | 0.4402 | 0.2116 | 0.1946 | 0.2678 | 0.2773 | 0.5584 |
| G0+SJx4 | 24 | 0.1897 | 0.4608 | 0.4431 | 0.2094 | 0.1894 | 0.2659 | 0.2766 | 0.5602 |
| G0x4 | 24 | 0.1897 | 0.4726 | 0.4731 | 0.2071 | 0.2204 | 0.2869 | 0.2999 | 0.5883 |
| GM+SJx4 | 24 | 0.1897 | 0.4620 | 0.1972 | 0.1999 | 0.1392 | 0.1948 | 0.2102 | 0.5425 |
| GMx4 | 24 | 0.1897 | 0.4769 | 0.2503 | 0.1953 | 0.1416 | 0.2052 | 0.2248 | 0.5700 |
| P-B-BRPC-F-16384 | 12 | 0.1901 | 0.7145 | 0.6366 | 0.3300 | 0.3264 | 0.4157 | 0.4268 | 0.5864 |
| P-B-BRPC-F-16384 clipped | 12 | 0.1901 | 0.7089 | 0.6365 | 0.3225 | 0.3260 | 0.4137 | 0.4247 | - |
| P-B-BRPC-F-16384+own | 12 | 0.1901 | 0.6786 | 0.6229 | 0.3232 | 0.2656 | 0.3820 | 0.3903 | 0.5448 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.1901 | 0.6732 | 0.6226 | 0.3156 | 0.2651 | 0.3797 | 0.3880 | - |

### V5T, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7295 | 0.7133 | 0.7179 | 0.7133 | 0.7179 | 0.7166 | 0.7354 | - |
| G0 | 24 | 0.2644 | 0.4415 | 0.4460 | 0.2198 | 0.1830 | 0.2641 | 0.3002 | 0.3576 |
| G0+SH | 24 | 0.2644 | 0.4132 | 0.3811 | 0.1658 | 0.1789 | 0.2347 | 0.2668 | 0.3030 |
| G0+SJ | 24 | 0.2644 | 0.4206 | 0.3798 | 0.1565 | 0.1785 | 0.2335 | 0.2651 | 0.3017 |
| GM | 24 | 0.2630 | 0.4490 | 0.2282 | 0.2207 | 0.1267 | 0.1982 | 0.2424 | 0.3286 |
| GM+SJ | 24 | 0.2630 | 0.4272 | 0.1575 | 0.1490 | 0.1155 | 0.1633 | 0.2044 | 0.2784 |
| G0+SHx4 | 24 | 0.2689 | 0.4132 | 0.3771 | 0.1516 | 0.1722 | 0.2286 | 0.2621 | 0.3016 |
| G0+SJx4 | 24 | 0.2689 | 0.4165 | 0.3806 | 0.1533 | 0.1649 | 0.2270 | 0.2596 | 0.2999 |
| G0x4 | 24 | 0.2689 | 0.4431 | 0.4375 | 0.2050 | 0.1761 | 0.2567 | 0.2935 | 0.3557 |
| GM+SJx4 | 24 | 0.2678 | 0.4271 | 0.1626 | 0.1597 | 0.1183 | 0.1674 | 0.2083 | 0.2788 |
| GMx4 | 24 | 0.2678 | 0.4512 | 0.2239 | 0.2063 | 0.1238 | 0.1931 | 0.2383 | 0.3278 |
| P-B-BRPC-F-16384 | 12 | 0.2825 | 0.6549 | 0.6006 | 0.2855 | 0.2428 | 0.3583 | 0.3922 | 0.5263 |
| P-B-BRPC-F-16384 clipped | 12 | 0.2825 | 0.6534 | 0.6002 | 0.2854 | 0.2416 | 0.3575 | 0.3916 | - |
| P-B-BRPC-F-16384+own | 12 | 0.2825 | 0.5894 | 0.5630 | 0.2302 | 0.2300 | 0.3278 | 0.3590 | 0.4436 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.2825 | 0.5885 | 0.5627 | 0.2302 | 0.2299 | 0.3276 | 0.3588 | - |

### V5M, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7121 | 0.7713 | 0.7599 | 0.7713 | 0.7599 | 0.7632 | 0.7812 | - |
| G0 | 24 | 0.2325 | 0.4132 | 0.4885 | 0.2197 | 0.2360 | 0.2945 | 0.3487 | 0.3691 |
| G0+SH | 24 | 0.2325 | 0.4179 | 0.4314 | 0.2195 | 0.1757 | 0.2554 | 0.3179 | 0.3325 |
| G0+SJ | 24 | 0.2325 | 0.4205 | 0.4330 | 0.2213 | 0.1895 | 0.2619 | 0.3231 | 0.3349 |
| GM | 24 | 0.2321 | 0.4191 | 0.2318 | 0.2129 | 0.1396 | 0.1980 | 0.2742 | 0.3356 |
| GM+SJ | 24 | 0.2321 | 0.4299 | 0.1941 | 0.2188 | 0.1169 | 0.1862 | 0.2652 | 0.3098 |
| G0+SHx4 | 24 | 0.2310 | 0.4139 | 0.4227 | 0.2223 | 0.1653 | 0.2495 | 0.3127 | 0.3302 |
| G0+SJx4 | 24 | 0.2310 | 0.4161 | 0.4282 | 0.2173 | 0.1684 | 0.2512 | 0.3139 | 0.3321 |
| G0x4 | 24 | 0.2310 | 0.4047 | 0.4797 | 0.2143 | 0.2300 | 0.2880 | 0.3439 | 0.3651 |
| GM+SJx4 | 24 | 0.2310 | 0.4247 | 0.1951 | 0.2089 | 0.1169 | 0.1831 | 0.2628 | 0.3083 |
| GMx4 | 24 | 0.2310 | 0.4117 | 0.2284 | 0.2035 | 0.1404 | 0.1946 | 0.2719 | 0.3355 |
| P-B-BRPC-F-16384 | 12 | 0.3019 | 0.5994 | 0.6425 | 0.3024 | 0.2319 | 0.3621 | 0.4100 | 0.5324 |
| P-B-BRPC-F-16384 clipped | 12 | 0.3019 | 0.5994 | 0.6422 | 0.3014 | 0.2318 | 0.3618 | 0.4097 | - |
| P-B-BRPC-F-16384+own | 12 | 0.3019 | 0.5845 | 0.5653 | 0.2758 | 0.2398 | 0.3397 | 0.3935 | 0.4833 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.3019 | 0.5845 | 0.5644 | 0.2748 | 0.2375 | 0.3384 | 0.3923 | - |

### V5Q, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7826 | 0.7760 | 0.7773 | 0.7760 | 0.7773 | 0.7770 | 0.7959 | - |
| G0 | 24 | 0.2637 | 0.4374 | 0.4888 | 0.2079 | 0.2224 | 0.2884 | 0.3486 | 0.3854 |
| G0+SH | 24 | 0.2637 | 0.4472 | 0.3705 | 0.1937 | 0.1357 | 0.2239 | 0.2932 | 0.3086 |
| G0+SJ | 24 | 0.2637 | 0.4437 | 0.3646 | 0.1970 | 0.1313 | 0.2213 | 0.2899 | 0.3073 |
| GM | 24 | 0.2734 | 0.4577 | 0.2324 | 0.2057 | 0.1249 | 0.1957 | 0.2832 | 0.3527 |
| GM+SJ | 24 | 0.2734 | 0.4511 | 0.1624 | 0.1926 | 0.1058 | 0.1740 | 0.2565 | 0.2875 |
| G0+SHx4 | 24 | 0.2746 | 0.4493 | 0.3674 | 0.1703 | 0.1329 | 0.2180 | 0.2874 | 0.3054 |
| G0+SJx4 | 24 | 0.2746 | 0.4443 | 0.3624 | 0.1637 | 0.1325 | 0.2150 | 0.2845 | 0.3042 |
| G0x4 | 24 | 0.2746 | 0.4400 | 0.4892 | 0.1881 | 0.2122 | 0.2812 | 0.3439 | 0.3794 |
| GM+SJx4 | 24 | 0.2813 | 0.4554 | 0.1609 | 0.1665 | 0.1069 | 0.1686 | 0.2544 | 0.2858 |
| GMx4 | 24 | 0.2813 | 0.4526 | 0.2305 | 0.1901 | 0.1259 | 0.1913 | 0.2803 | 0.3495 |
| P-B-BRPC-F-16384 | 12 | 0.3760 | 0.6730 | 0.6853 | 0.2714 | 0.2615 | 0.3859 | 0.4529 | 0.5473 |
| P-B-BRPC-F-16384 clipped | 12 | 0.3760 | 0.6724 | 0.6842 | 0.2713 | 0.2602 | 0.3850 | 0.4522 | - |
| P-B-BRPC-F-16384+own | 12 | 0.3760 | 0.6605 | 0.6399 | 0.2675 | 0.2092 | 0.3532 | 0.4139 | 0.4370 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.3760 | 0.6599 | 0.6381 | 0.2674 | 0.2082 | 0.3524 | 0.4133 | - |

### S3, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.9139 | 0.8522 | 0.8649 | 0.8522 | 0.8649 | 0.8612 | 0.8612 | - |
| E | 24 | 0.0365 | 0.0515 | 0.0485 | 0.0317 | 0.0323 | 0.0362 | 0.0362 | - |
| E+SJ | 24 | 0.0365 | 0.0515 | 0.0484 | 0.0317 | 0.0323 | 0.0362 | 0.0362 | - |
| G0 | 24 | 0.0365 | 0.0518 | 0.0484 | 0.0318 | 0.0324 | 0.0363 | 0.0363 | 0.0675 |
| G0+SJ | 24 | 0.0365 | 0.0518 | 0.0485 | 0.0318 | 0.0325 | 0.0364 | 0.0364 | 0.0675 |
| GM | 24 | 0.0365 | 0.0518 | 0.0325 | 0.0318 | 0.0317 | 0.0333 | 0.0333 | 0.0642 |
| GM+SJ | 24 | 0.0365 | 0.0518 | 0.0324 | 0.0318 | 0.0317 | 0.0333 | 0.0333 | 0.0642 |

### V3_00, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7806 | 0.7922 | 0.7899 | 0.7922 | 0.7899 | 0.7906 | 0.7887 | - |
| E | 24 | 0.1900 | 0.3851 | 0.4061 | 0.1654 | 0.1908 | 0.2431 | 0.2646 | - |
| E+SJ | 24 | 0.1900 | 0.4023 | 0.3922 | 0.1639 | 0.1868 | 0.2394 | 0.2610 | - |
| G0 | 24 | 0.1845 | 0.3841 | 0.4104 | 0.1699 | 0.1887 | 0.2438 | 0.2658 | 0.3626 |
| G0+SJ | 24 | 0.1845 | 0.4018 | 0.3977 | 0.1632 | 0.1854 | 0.2399 | 0.2617 | 0.3571 |
| GM | 24 | 0.1845 | 0.3848 | 0.2581 | 0.1615 | 0.1416 | 0.1882 | 0.2273 | 0.3439 |
| GM+SJ | 24 | 0.1845 | 0.4040 | 0.2422 | 0.1569 | 0.1419 | 0.1866 | 0.2243 | 0.3403 |

### V3_90, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.8045 | 0.7771 | 0.7827 | 0.7771 | 0.7827 | 0.7811 | 0.7751 | - |
| E | 24 | 0.2318 | 0.4436 | 0.4588 | 0.1610 | 0.1694 | 0.2523 | 0.2674 | - |
| E+SJ | 24 | 0.2318 | 0.3305 | 0.1399 | 0.1328 | 0.0620 | 0.1236 | 0.1358 | - |
| G0 | 24 | 0.2281 | 0.4458 | 0.4620 | 0.1554 | 0.1738 | 0.2542 | 0.2690 | 0.3493 |
| G0+SJ | 24 | 0.2281 | 0.3323 | 0.1395 | 0.1268 | 0.0620 | 0.1223 | 0.1348 | 0.1856 |
| GM | 24 | 0.2242 | 0.4601 | 0.3190 | 0.1630 | 0.1203 | 0.2025 | 0.2231 | 0.3313 |
| GM+SJ | 24 | 0.2242 | 0.3305 | 0.1016 | 0.1294 | 0.0622 | 0.1173 | 0.1306 | 0.1814 |

### D3, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.4697 | 0.4560 | 0.4588 | 0.4560 | 0.4588 | 0.4580 | - | - |
| family mean | 24 | 0.2866 | 0.2697 | 0.2732 | 0.2697 | 0.2732 | 0.2722 | - | - |
| E | 24 | 0.3363 | 0.4388 | 0.4600 | 0.2311 | 0.2421 | 0.2948 | - | - |
| E+SJ | 24 | 0.3363 | 0.3836 | 0.2115 | 0.1605 | 0.0601 | 0.1508 | - | - |
| G0 | 24 | 0.3425 | 0.4377 | 0.4635 | 0.2333 | 0.2431 | 0.2964 | - | 0.4344 |
| G0+SJ | 24 | 0.3425 | 0.3837 | 0.2197 | 0.1581 | 0.0616 | 0.1523 | - | 0.3105 |
| GM | 24 | 0.3391 | 0.4210 | 0.3156 | 0.2284 | 0.1886 | 0.2379 | - | 0.3934 |
| GM+SJ | 24 | 0.3391 | 0.3798 | 0.1665 | 0.1729 | 0.0718 | 0.1483 | - | 0.2931 |

### V5U, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7500 | 0.7487 | - | 0.7487 | - | 0.7487 | 0.7732 | - |
| G0 | 24 | 0.1678 | 0.4936 | - | 0.2369 | - | 0.3060 | 0.3617 | 0.3696 |
| G0+SH | 24 | 0.1678 | 0.4236 | - | 0.1825 | - | 0.2501 | 0.2918 | 0.3049 |
| G0+SJ | 24 | 0.1678 | 0.4224 | - | 0.1857 | - | 0.2515 | 0.2928 | 0.3055 |
| GM | 24 | 0.1680 | 0.5023 | - | 0.2398 | - | 0.3106 | 0.3657 | 0.3705 |
| GM+SJ | 24 | 0.1680 | 0.4278 | - | 0.1819 | - | 0.2511 | 0.2913 | 0.3030 |
| G0+SHx4 | 24 | 0.1682 | 0.4191 | - | 0.1749 | - | 0.2441 | 0.2859 | 0.3032 |
| G0+SJx4 | 24 | 0.1682 | 0.4199 | - | 0.1813 | - | 0.2481 | 0.2892 | 0.3037 |
| G0x4 | 24 | 0.1682 | 0.4881 | - | 0.2266 | - | 0.2979 | 0.3550 | 0.3666 |
| GM+SJx4 | 24 | 0.1685 | 0.4264 | - | 0.1721 | - | 0.2451 | 0.2866 | 0.3017 |
| GMx4 | 24 | 0.1685 | 0.4960 | - | 0.2220 | - | 0.2977 | 0.3549 | 0.3661 |
| P-B-BRPC-F-16384 | 12 | 0.2569 | 0.6676 | - | 0.3110 | - | 0.4081 | 0.4639 | 0.5359 |
| P-B-BRPC-F-16384 clipped | 12 | 0.2569 | 0.6672 | - | 0.3097 | - | 0.4071 | 0.4631 | - |
| P-B-BRPC-F-16384+own | 12 | 0.2569 | 0.6301 | - | 0.2626 | - | 0.3669 | 0.4066 | 0.4403 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.2569 | 0.6296 | - | 0.2573 | - | 0.3637 | 0.4043 | - |

### V5W, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.8617 | 0.8968 | 0.8899 | 0.8968 | 0.8899 | 0.8919 | 0.8707 | - |
| G0 | 24 | 0.5256 | 0.6290 | 0.6528 | 0.4744 | 0.4786 | 0.5156 | 0.5588 | 0.4195 |
| G0+SH | 24 | 0.5256 | 0.5947 | 0.5557 | 0.4452 | 0.4094 | 0.4532 | 0.4567 | 0.3158 |
| G0+SJ | 24 | 0.5256 | 0.5942 | 0.5532 | 0.4297 | 0.4048 | 0.4469 | 0.4605 | 0.3179 |
| GM | 24 | 0.5213 | 0.6375 | 0.4733 | 0.4831 | 0.3785 | 0.4364 | 0.5209 | 0.3895 |
| GM+SJ | 24 | 0.5213 | 0.5913 | 0.4065 | 0.4275 | 0.3649 | 0.4018 | 0.4380 | 0.2959 |
| G0+SHx4 | 24 | 0.5163 | 0.5880 | 0.5460 | 0.4372 | 0.4004 | 0.4446 | 0.4483 | 0.3114 |
| G0+SJx4 | 24 | 0.5163 | 0.5891 | 0.5520 | 0.4392 | 0.4034 | 0.4477 | 0.4559 | 0.3137 |
| G0x4 | 24 | 0.5163 | 0.6206 | 0.6444 | 0.4765 | 0.4678 | 0.5082 | 0.5459 | 0.4127 |
| GM+SJx4 | 24 | 0.5104 | 0.5920 | 0.4213 | 0.4328 | 0.3675 | 0.4067 | 0.4277 | 0.2931 |
| GMx4 | 24 | 0.5104 | 0.6245 | 0.4813 | 0.4733 | 0.3839 | 0.4368 | 0.5064 | 0.3881 |
| P-B-BRPC-F-16384 | 12 | 0.5886 | 0.7889 | 0.7970 | 0.5378 | 0.5238 | 0.5909 | 0.6375 | 0.5537 |
| P-B-BRPC-F-16384 clipped | 12 | 0.5864 | 0.7864 | 0.7947 | 0.5355 | 0.5210 | 0.5884 | 0.6347 | - |
| P-B-BRPC-F-16384+own | 12 | 0.5886 | 0.7469 | 0.7090 | 0.4713 | 0.4155 | 0.5031 | 0.5666 | 0.4295 |
| P-B-BRPC-F-16384+own clipped | 12 | 0.5864 | 0.7452 | 0.7063 | 0.4703 | 0.4120 | 0.5005 | 0.5636 | - |

## Cost per arm and batch

forward, jacobian, rows, centres, general, search: v5.24's counts, means over the batches after segment 1 (the correction's own work is in the table of the archive). The paper's code: its simulator calls. ms: processor time over the stream.

### V5_25

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37847 | 1 | 13.7 |
| G0+SH | 4864 | 832 | 128 | 58 | 37430 | 1 | 28.4 |
| G0+SJ | 4864 | 832 | 128 | 58 | 37439 | 1 | 28.0 |
| GM | 6407 | 832 | 128 | 59 | 37847 | 1 | 14.9 |
| GM+SJ | 6339 | 832 | 128 | 58 | 37436 | 1 | 29.4 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 37423 | 1 | 44.5 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 37433 | 1 | 43.8 |
| G0x4 | 18688 | 832 | 128 | 59 | 37850 | 1 | 28.8 |
| GM+SJx4 | 20125 | 832 | 128 | 58 | 37426 | 1 | 44.9 |
| GMx4 | 20212 | 832 | 128 | 59 | 37850 | 1 | 30.3 |
| P-B-BRPC-F-16384 | 238681 | - | - | - | - | - | 437.0 |
| P-B-BRPC-F-16384+own | 237003 | - | - | - | - | - | 442.6 |

### V5_90

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 38071 | 1 | 14.0 |
| G0+SH | 4864 | 832 | 128 | 56 | 35703 | 1 | 29.6 |
| G0+SJ | 4864 | 832 | 128 | 56 | 35731 | 1 | 29.8 |
| GM | 6438 | 832 | 128 | 59 | 38071 | 1 | 15.6 |
| GM+SJ | 6177 | 832 | 128 | 56 | 35729 | 1 | 31.0 |
| G0+SHx4 | 18688 | 832 | 128 | 56 | 35710 | 1 | 46.0 |
| G0+SJx4 | 18688 | 832 | 128 | 56 | 35746 | 1 | 45.9 |
| G0x4 | 18688 | 832 | 128 | 60 | 38084 | 1 | 29.7 |
| GM+SJx4 | 19992 | 832 | 128 | 56 | 35729 | 1 | 47.0 |
| GMx4 | 20217 | 832 | 128 | 60 | 38084 | 1 | 31.3 |
| P-B-BRPC-F-16384 | 242484 | - | - | - | - | - | 471.2 |
| P-B-BRPC-F-16384+own | 244123 | - | - | - | - | - | 479.9 |

### D5

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 61 | 39143 | 1 | 14.9 |
| G0+SH | 4864 | 832 | 128 | 60 | 38249 | 1 | 31.2 |
| G0+SJ | 4864 | 832 | 128 | 59 | 38063 | 1 | 32.0 |
| GM | 6174 | 832 | 128 | 61 | 39143 | 1 | 16.0 |
| GM+SJ | 6051 | 832 | 128 | 59 | 38049 | 1 | 32.3 |
| G0+SHx4 | 18688 | 832 | 128 | 60 | 38236 | 1 | 47.6 |
| G0+SJx4 | 18688 | 832 | 128 | 59 | 38064 | 1 | 46.7 |
| G0x4 | 18688 | 832 | 128 | 61 | 39161 | 1 | 29.4 |
| GM+SJx4 | 19828 | 832 | 128 | 59 | 38046 | 1 | 48.6 |
| GMx4 | 19940 | 832 | 128 | 61 | 39161 | 1 | 31.0 |
| P-B-BRPC-F-16384 | 258283 | - | - | - | - | - | 545.7 |
| P-B-BRPC-F-16384+ours | 248350 | - | - | - | - | - | 480.2 |
| P-B-BRPC-F-16384+own | 252344 | - | - | - | - | - | 537.7 |
| P-B-BRPC-F-16384-h0.02 | 249769 | - | - | - | - | - | 511.8 |
| P-B-BRPC-F-8192 | 127738 | - | - | - | - | - | 279.3 |
| P-B-BRPC-F-8192+ours | 123510 | - | - | - | - | - | 245.0 |
| P-B-BRPC-F-8192+own | 122793 | - | - | - | - | - | 269.0 |
| P-BRPC-F-16384 | 65537 | - | - | - | - | - | 114.8 |
| P-BRPC-F-8192 | 32769 | - | - | - | - | - | 51.6 |
| P-C-BRPC-F-16384 | 65537 | - | - | - | - | - | 118.7 |
| P-C-BRPC-F-8192 | 32769 | - | - | - | - | - | 54.5 |

### V5R

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 58 | 37033 | 1 | 13.6 |
| G0+SH | 4864 | 832 | 128 | 56 | 36154 | 1 | 41.2 |
| G0+SJ | 4864 | 832 | 128 | 57 | 36333 | 1 | 27.9 |
| GM | 6716 | 832 | 128 | 58 | 37033 | 1 | 15.4 |
| GM+SJ | 6580 | 832 | 128 | 57 | 36324 | 1 | 29.7 |
| G0+SHx4 | 18688 | 832 | 128 | 56 | 36149 | 1 | 57.2 |
| G0+SJx4 | 18688 | 832 | 128 | 57 | 36270 | 1 | 46.5 |
| G0x4 | 18688 | 832 | 128 | 58 | 37028 | 1 | 30.7 |
| GM+SJx4 | 20389 | 832 | 128 | 57 | 36264 | 1 | 47.7 |
| GMx4 | 20537 | 832 | 128 | 58 | 37028 | 1 | 32.5 |
| P-B-BRPC-F-16384 | 237081 | - | - | - | - | - | 462.8 |
| P-B-BRPC-F-16384+own | 239793 | - | - | - | - | - | 475.4 |

### V5I

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37861 | 1 | 13.3 |
| G0+SH | 4864 | 832 | 128 | 58 | 37261 | 1 | 29.3 |
| G0+SJ | 4864 | 832 | 128 | 58 | 37329 | 1 | 28.2 |
| GM | 6505 | 832 | 128 | 59 | 37861 | 1 | 14.9 |
| GM+SJ | 6472 | 832 | 128 | 58 | 37305 | 1 | 29.9 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 37262 | 1 | 45.6 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 37304 | 1 | 44.4 |
| G0x4 | 18688 | 832 | 128 | 59 | 37846 | 1 | 29.1 |
| GM+SJx4 | 20270 | 832 | 128 | 58 | 37302 | 1 | 46.1 |
| GMx4 | 20279 | 832 | 128 | 59 | 37846 | 1 | 30.6 |
| P-B-BRPC-F-16384 | 240729 | - | - | - | - | - | 484.3 |
| P-B-BRPC-F-16384+own | 239480 | - | - | - | - | - | 489.8 |

### V5T

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37983 | 1 | 13.4 |
| G0+SH | 4864 | 832 | 128 | 58 | 37088 | 1 | 29.5 |
| G0+SJ | 4864 | 832 | 128 | 58 | 37046 | 1 | 28.9 |
| GM | 6405 | 832 | 128 | 59 | 37983 | 1 | 14.9 |
| GM+SJ | 6332 | 832 | 128 | 58 | 37053 | 1 | 30.6 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 37036 | 1 | 46.1 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 36977 | 1 | 44.7 |
| G0x4 | 18688 | 832 | 128 | 59 | 37956 | 1 | 29.0 |
| GM+SJx4 | 20149 | 832 | 128 | 58 | 36989 | 1 | 46.5 |
| GMx4 | 20206 | 832 | 128 | 59 | 37956 | 1 | 30.8 |
| P-B-BRPC-F-16384 | 238057 | - | - | - | - | - | 462.8 |
| P-B-BRPC-F-16384+own | 239071 | - | - | - | - | - | 476.2 |

### V5M

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 38025 | 1 | 13.4 |
| G0+SH | 4864 | 832 | 128 | 59 | 37584 | 1 | 28.9 |
| G0+SJ | 4864 | 832 | 128 | 59 | 37615 | 1 | 28.1 |
| GM | 6420 | 832 | 128 | 59 | 38025 | 1 | 14.7 |
| GM+SJ | 6430 | 832 | 128 | 59 | 37606 | 1 | 30.1 |
| G0+SHx4 | 18688 | 832 | 128 | 59 | 37580 | 1 | 44.8 |
| G0+SJx4 | 18688 | 832 | 128 | 59 | 37610 | 1 | 44.1 |
| G0x4 | 18688 | 832 | 128 | 59 | 38020 | 1 | 29.1 |
| GM+SJx4 | 20203 | 832 | 128 | 59 | 37606 | 1 | 45.9 |
| GMx4 | 20195 | 832 | 128 | 59 | 38020 | 1 | 30.6 |
| P-B-BRPC-F-16384 | 237003 | - | - | - | - | - | 468.4 |
| P-B-BRPC-F-16384+own | 237510 | - | - | - | - | - | 483.9 |

### V5Q

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 38062 | 1 | 13.1 |
| G0+SH | 4864 | 832 | 128 | 58 | 37005 | 1 | 27.9 |
| G0+SJ | 4864 | 832 | 128 | 58 | 37020 | 1 | 27.3 |
| GM | 6365 | 832 | 128 | 59 | 38062 | 1 | 14.3 |
| GM+SJ | 6316 | 832 | 128 | 58 | 37024 | 1 | 28.8 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 37031 | 1 | 43.3 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 37002 | 1 | 42.7 |
| G0x4 | 18688 | 832 | 128 | 60 | 38083 | 1 | 28.2 |
| GM+SJx4 | 20057 | 832 | 128 | 58 | 37000 | 1 | 43.9 |
| GMx4 | 20141 | 832 | 128 | 60 | 38083 | 1 | 29.3 |
| P-B-BRPC-F-16384 | 240612 | - | - | - | - | - | 471.3 |
| P-B-BRPC-F-16384+own | 237725 | - | - | - | - | - | 469.3 |

### S3

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 34.9 |
| E+SJ | - | - | - | - | - | - | 34.6 |
| G0 | 4864 | 832 | 128 | 24 | 9234 | 0 | 10.7 |
| G0+SJ | 4864 | 832 | 128 | 24 | 9238 | 0 | 17.2 |
| GM | 5899 | 832 | 128 | 24 | 9234 | 0 | 11.6 |
| GM+SJ | 5899 | 832 | 128 | 24 | 9238 | 0 | 17.9 |

### V3_00

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 34.7 |
| E+SJ | - | - | - | - | - | - | 35.1 |
| G0 | 4864 | 832 | 128 | 30 | 11386 | 1 | 10.4 |
| G0+SJ | 4864 | 832 | 128 | 29 | 11317 | 1 | 18.3 |
| GM | 6062 | 832 | 128 | 30 | 11386 | 1 | 11.3 |
| GM+SJ | 6041 | 832 | 128 | 29 | 11321 | 1 | 19.3 |

### V3_90

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 34.8 |
| E+SJ | - | - | - | - | - | - | 34.9 |
| G0 | 4864 | 832 | 128 | 29 | 11243 | 1 | 10.5 |
| G0+SJ | 4864 | 832 | 128 | 25 | 9451 | 1 | 19.3 |
| GM | 6146 | 832 | 128 | 29 | 11243 | 1 | 11.4 |
| GM+SJ | 5969 | 832 | 128 | 25 | 9444 | 1 | 19.9 |

### D3

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 31.7 |
| E+SJ | - | - | - | - | - | - | 32.1 |
| G0 | 4864 | 832 | 128 | 36 | 13837 | 1 | 10.7 |
| G0+SJ | 4864 | 832 | 128 | 32 | 12109 | 1 | 22.1 |
| GM | 5829 | 832 | 128 | 36 | 13837 | 1 | 11.4 |
| GM+SJ | 5853 | 832 | 128 | 32 | 12098 | 1 | 22.9 |

### V5U

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37836 | 1 | 13.6 |
| G0+SH | 4864 | 832 | 128 | 58 | 36951 | 1 | 31.9 |
| G0+SJ | 4864 | 832 | 128 | 58 | 36938 | 1 | 30.8 |
| GM | 7072 | 832 | 128 | 59 | 37836 | 1 | 15.7 |
| GM+SJ | 6940 | 832 | 128 | 58 | 36939 | 1 | 33.2 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 36972 | 1 | 46.8 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 36959 | 1 | 46.5 |
| G0x4 | 18688 | 832 | 128 | 59 | 37860 | 1 | 29.0 |
| GM+SJx4 | 20736 | 832 | 128 | 58 | 36961 | 1 | 48.6 |
| GMx4 | 20832 | 832 | 128 | 59 | 37860 | 1 | 31.2 |
| P-B-BRPC-F-16384 | 237667 | - | - | - | - | - | 467.8 |
| P-B-BRPC-F-16384+own | 236165 | - | - | - | - | - | 481.7 |

### V5W

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 38047 | 1 | 13.2 |
| G0+SH | 4864 | 832 | 128 | 58 | 37041 | 1 | 29.3 |
| G0+SJ | 4864 | 832 | 128 | 58 | 37055 | 1 | 28.7 |
| GM | 7138 | 832 | 128 | 59 | 38047 | 1 | 15.3 |
| GM+SJ | 6830 | 832 | 128 | 58 | 37056 | 1 | 30.9 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 37073 | 1 | 42.9 |
| G0+SJx4 | 18688 | 832 | 128 | 58 | 37083 | 1 | 42.7 |
| G0x4 | 18688 | 832 | 128 | 59 | 38064 | 1 | 28.4 |
| GM+SJx4 | 20532 | 832 | 128 | 58 | 37074 | 1 | 44.1 |
| GMx4 | 20857 | 832 | 128 | 59 | 38064 | 1 | 30.5 |
| P-B-BRPC-F-16384 | 236301 | - | - | - | - | - | 445.0 |
| P-B-BRPC-F-16384+own | 236945 | - | - | - | - | - | 441.7 |

## To know

- W5 counts two things that the correction lowers: the error shared by all regimes and, when a regime returns, the 1/G of its own part that b^ holds. Only V5U (no regime returns) and the first visits (F) tell the first from the second, and they too only as far as no segment was closed too early: such a closing archives rows of the running regime.
- The best paper configuration of a cell is chosen after the run, over seven configurations and both readings, in the paper's favour; therefore the interval has to lie below 1 against every one. The full rule (ratio, interval, three quarters of the streams) is asked against the best one only.
- A missed no-harm limit means that no harm is not shown. Harm is said only where the whole interval of a missed ratio lies above 1.
- On the factory's rows the correction is NEGATIVE (pilot, 12 development streams of v5.25, true boundaries, the best case for sharing): nothing is common to the levels, and at levels not seen before the response error with the other levels' rows is 1.01 (R20) and 1.00 (R4) of that from own rows only. A constant offset is there nearly a shift of theta (squared cosine 0.84 to 0.99 at 15 to 30 min).
- The paper's code has no setting that carries a discrepancy over a restart of theta: a restart opens an expert with an empty one. BRPC-F, which has no detector, never drops it: P-BRPC-F-16384 is named beside the best one. The correction given to B-BRPC-F is therefore the only arm in which the paper's method borrows an error from earlier regimes.
- The three configurations with the published 1,024 particles are not to be quoted without the ratio against the best one.
- The main cell has the generator of the pilot: it can confirm the pilot, not widen it. Everything here is synthetic.
