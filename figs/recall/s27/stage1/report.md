# v5.27, stage 1: the simulator's shared error, learned over regimes

Specification docs/notes/v527_spec.md; commit ba7a6c674d75, manifest 928e23e0be07; 152 streams.  From v5.24: candidate G0, further paper configurations P-B-BRPC-F-16384-h0.02.

**Changed since the launch (they read records, they do not make them): tools/recall_shared/scores.py, tools/recall_shared/readings.py, tools/recall_shared/report.py, tools/recall_shared/summary.py, tools/recall_shared/precheck.py, docs/notes/v527_spec.md.**

## Outcome

- The study goes on to stage 2.
- N holds for both filters: no harm without a discrepancy or where nothing is shared.
- C holds: the correction learned over regimes lowers the error of the projected theta after segment 1, GM+SJ: to 0.82 [0.76, 0.88] and 0.80 [0.74, 0.88] of what it is without it; G0+SJ: by at least 15 %.
- C and U hold, F fails: the gain is there where no regime returns, so it may be called the shared error's; at the first visits of the main cell it is not shown. A segment closed too early puts rows of the running regime itself into the archive. Without the batches after such a closing the ratios are, over filters and budgets, where no regime returns (W5) 0.80 to 0.83, largest upper end 0.89, 2.8 % of the batches left out at most; at first visits (W3) 0.85 to 0.89, largest upper end 1.02, 3.1 % of the batches left out at most.
- Y holds: it lowers the error of the one-batch-ahead response.
- T holds: the same direction against the generating theta.
- F fails: no statement that the gain exists at first visits.
- P holds: clearly better than the best configuration and reading of the paper's code; against each of the other 13 only the interval was asked to lie below 1, and it does; best P-B-BRPC-F-16384-h0.02 clipped; without a detector P-BRPC-F-16384 clipped: G0+SJx4 / it 0.19 [0.17, 0.20].
- The correction also helps the paper's code: not shown.
- Our advantage is more than the correction: yes (best corrected paper arm P-B-BRPC-F-16384+own clipped).
- H: SJ stays, the simpler rule.
- U (never returning): the gain is there without any return, GM+SJ: to 0.82 [0.76, 0.88] and 0.81 [0.75, 0.86] of what it is without it; G0+SJ: to 0.83 [0.77, 0.89] and 0.82 [0.76, 0.88] of what it is without it; response: met.
- W (ambiguous regimes kept): C's rule is not met: the claim says 'unambiguous regimes'. Response: met.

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
| V3_55, W5: RMS distance of G0 to E / RMSE of E (0.0424 / 0.2412) | 0.176 | <= 0.25 | yes |
| V3_55, W5: RMS distance of G0+SJ to E+SJ / RMSE of E+SJ (0.0182 / 0.1463) | 0.124 | <= 0.25 | yes |
| V3_55, theta, W5: the correction's ratio G0+SJ / G0 (0.594) against E+SJ / E (0.607), relative distance | 0.022 | <= 0.1 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V3_55 | - | theta | W5 | G0+SJ / G0 | 0.594 [0.535, 0.659] | 0.614 | 23 / 1 of 24 | 1.00 (7014) |
| V3_55 | - | theta | W5 | E+SJ / E | 0.607 [0.544, 0.678] | 0.611 | 23 / 1 of 24 | 1.10 (7014) |

## N. No harm where nothing is shared, d = 5: GM+SJ holds, G0+SJ holds

| condition | value | limit | holds |
|---|---|---|---|
| S5 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 1.003 | <= 1.02 | yes |
| S5 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 1.008 | <= 1.05 | yes |
| S5 at 16,384/2,048, response, batches 2-10: GM+SJx4 / GMx4 | 1.001 | <= 1.02 | yes |
| S5 at 16,384/2,048, response, batches 2-10: GM+SJx4 / GMx4, upper end of the interval | 1.003 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4 | 1.009 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4, upper end of the interval | 1.025 | <= 1.1 | yes |
| S5 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4 | 0.999 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4, upper end of the interval | 1.002 | <= 1.1 | yes |
| S5 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 1.000 | <= 1.02 | yes |
| S5 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 1.002 | <= 1.05 | yes |
| S5 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 1.000 | <= 1.02 | yes |
| S5 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval | 1.001 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 1.009 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 1.025 | <= 1.1 | yes |
| S5 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4 | 1.001 | <= 1.05 | yes |
| S5 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4, upper end of the interval | 1.004 | <= 1.1 | yes |
| S5 at 4,096/512, theta, W5: GM+SJ / GM | 1.002 | <= 1.02 | yes |
| S5 at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 1.006 | <= 1.05 | yes |
| S5 at 4,096/512, response, batches 2-10: GM+SJ / GM | 1.001 | <= 1.02 | yes |
| S5 at 4,096/512, response, batches 2-10: GM+SJ / GM, upper end of the interval | 1.004 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W1: GM+SJ / GM | 1.001 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W1: GM+SJ / GM, upper end of the interval | 1.007 | <= 1.1 | yes |
| S5 at 4,096/512, theta, W3: GM+SJ / GM | 1.000 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W3: GM+SJ / GM, upper end of the interval | 1.003 | <= 1.1 | yes |
| S5 at 4,096/512, theta, W5: G0+SJ / G0 | 0.999 | <= 1.02 | yes |
| S5 at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 1.002 | <= 1.05 | yes |
| S5 at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.998 | <= 1.02 | yes |
| S5 at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval | 1.000 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W1: G0+SJ / G0 | 1.001 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 1.007 | <= 1.1 | yes |
| S5 at 4,096/512, theta, W3: G0+SJ / G0 | 1.000 | <= 1.05 | yes |
| S5 at 4,096/512, theta, W3: G0+SJ / G0, upper end of the interval | 1.004 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4 | 0.979 | <= 1.05 | yes |
| V5_00 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval | 1.000 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, response, batches 2-10: GM+SJx4 / GMx4 | 0.987 | <= 1.05 | yes |
| V5_00 at 16,384/2,048, response, batches 2-10: GM+SJx4 / GMx4, upper end of the interval | 0.996 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4 | 1.007 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4, upper end of the interval | 1.022 | <= 1.2 | yes |
| V5_00 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4 | 1.001 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4, upper end of the interval | 1.024 | <= 1.2 | yes |
| V5_00 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4 | 0.971 | <= 1.05 | yes |
| V5_00 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval | 0.989 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 0.985 | <= 1.05 | yes |
| V5_00 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval | 0.995 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 1.014 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 1.034 | <= 1.2 | yes |
| V5_00 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4 | 0.999 | <= 1.1 | yes |
| V5_00 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4, upper end of the interval | 1.051 | <= 1.2 | yes |
| V5_00 at 4,096/512, theta, W5: GM+SJ / GM | 0.985 | <= 1.05 | yes |
| V5_00 at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval | 1.018 | <= 1.1 | yes |
| V5_00 at 4,096/512, response, batches 2-10: GM+SJ / GM | 0.985 | <= 1.05 | yes |
| V5_00 at 4,096/512, response, batches 2-10: GM+SJ / GM, upper end of the interval | 0.997 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W1: GM+SJ / GM | 1.013 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W1: GM+SJ / GM, upper end of the interval | 1.058 | <= 1.2 | yes |
| V5_00 at 4,096/512, theta, W3: GM+SJ / GM | 0.988 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W3: GM+SJ / GM, upper end of the interval | 1.014 | <= 1.2 | yes |
| V5_00 at 4,096/512, theta, W5: G0+SJ / G0 | 0.966 | <= 1.05 | yes |
| V5_00 at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval | 0.995 | <= 1.1 | yes |
| V5_00 at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.979 | <= 1.05 | yes |
| V5_00 at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval | 0.992 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W1: G0+SJ / G0 | 1.018 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 1.058 | <= 1.2 | yes |
| V5_00 at 4,096/512, theta, W3: G0+SJ / G0 | 1.017 | <= 1.1 | yes |
| V5_00 at 4,096/512, theta, W3: G0+SJ / G0, upper end of the interval | 1.055 | <= 1.2 | yes |

## C. The correction in the main cell: is theta's error lower?: holds

Size, by the intervals at both budgets: GM+SJ to 0.82 [0.76, 0.88] and 0.80 [0.74, 0.88] of what it is without it; G0+SJ by at least 15 %.

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval (0.815) | 0.881 | < 1 | yes |
| V5_55 at 16,384/2,048, theta, W5: GM+SJx4 / GMx4: streams in which the first is better | 40 | >= 0.75 x 48 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.753) | 0.796 | < 1 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 44 | >= 0.75 x 48 | yes |
| V5_55 at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval (0.803) | 0.877 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: GM+SJ / GM: streams in which the first is better | 41 | >= 0.75 x 48 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.754) | 0.798 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 45 | >= 0.75 x 48 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.815 [0.759, 0.881] | 0.809 | 40 / 8 of 48 | 1.61 (7034) |
| V5_55 | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.843 [0.798, 0.883] | 0.821 | 44 / 4 of 48 | 1.06 (7014) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.753 [0.711, 0.796] | 0.740 | 44 / 4 of 48 | 1.14 (7034) |
| V5_55 | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.790 [0.749, 0.833] | 0.779 | 45 / 3 of 48 | 1.14 (7010) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SHx4 / G0x4 | 0.757 [0.717, 0.800] | 0.762 | 44 / 4 of 48 | 1.17 (7034) |
| V5_55 | 4,096/512 | theta | W5 | GM+SJ / GM | 0.803 [0.739, 0.877] | 0.793 | 41 / 7 of 48 | 1.58 (7034) |
| V5_55 | 4,096/512 | generating | W5 | GM+SJ / GM | 0.831 [0.781, 0.875] | 0.830 | 44 / 4 of 48 | 1.04 (7014) |
| V5_55 | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.754 [0.713, 0.798] | 0.740 | 45 / 3 of 48 | 1.13 (7034) |
| V5_55 | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.791 [0.751, 0.832] | 0.785 | 44 / 4 of 48 | 1.11 (7010) |
| V5_55 | 4,096/512 | theta | W5 | G0+SH / G0 | 0.750 [0.712, 0.792] | 0.759 | 47 / 1 of 48 | 1.15 (7034) |

## Y. The response in the main cell: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 0.773 | <= 0.9 | yes |
| V5_55 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval (0.773) | 0.790 | < 1 | yes |
| V5_55 at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4: streams in which the first is better | 48 | >= 0.75 x 48 | yes |
| V5_55 at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.771 | <= 0.9 | yes |
| V5_55 at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval (0.771) | 0.787 | < 1 | yes |
| V5_55 at 4,096/512, response, batches 2-10: G0+SJ / G0: streams in which the first is better | 48 | >= 0.75 x 48 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.773 [0.755, 0.790] | 0.775 | 48 / 0 of 48 | 0.90 (7028) |
| V5_55 | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.785 [0.768, 0.801] | 0.777 | 48 / 0 of 48 | 0.90 (7040) |
| V5_55 | 16,384/2,048 | response | batches 2-10 | G0+SHx4 / G0x4 | 0.780 [0.761, 0.798] | 0.789 | 48 / 0 of 48 | 0.90 (7040) |
| V5_55 | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.771 [0.754, 0.787] | 0.775 | 48 / 0 of 48 | 0.89 (7040) |
| V5_55 | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.787 [0.771, 0.803] | 0.783 | 48 / 0 of 48 | 0.91 (7028) |
| V5_55 | 4,096/512 | response | batches 2-10 | G0+SH / G0 | 0.779 [0.761, 0.797] | 0.786 | 48 / 0 of 48 | 0.90 (7040) |

## T. The same as C against the generating theta: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, generating, W5: GM+SJx4 / GMx4, upper end of the interval (0.843) | 0.883 | < 1 | yes |
| V5_55 at 16,384/2,048, generating, W5: G0+SJx4 / G0x4, upper end of the interval (0.790) | 0.833 | < 1 | yes |
| V5_55 at 4,096/512, generating, W5: GM+SJ / GM, upper end of the interval (0.831) | 0.875 | < 1 | yes |
| V5_55 at 4,096/512, generating, W5: G0+SJ / G0, upper end of the interval (0.791) | 0.832 | < 1 | yes |

## F. First visits of the main cell, where nothing can be recalled: FAILS

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4 | 0.961 | <= 1.05 | yes |
| V5_55 at 16,384/2,048, theta, W1: GM+SJx4 / GMx4, upper end of the interval | 1.006 | <= 1.15 | yes |
| V5_55 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4 | 0.885 | <= 0.9 | yes |
| V5_55 at 16,384/2,048, theta, W3: GM+SJx4 / GMx4, upper end of the interval (0.885) | 1.009 | < 1 | NO |
| V5_55 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 0.975 | <= 1.05 | yes |
| V5_55 at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 1.028 | <= 1.15 | yes |
| V5_55 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4 | 0.879 | <= 0.9 | yes |
| V5_55 at 16,384/2,048, theta, W3: G0+SJx4 / G0x4, upper end of the interval (0.879) | 0.999 | < 1 | yes |
| V5_55 at 4,096/512, theta, W1: GM+SJ / GM | 0.961 | <= 1.05 | yes |
| V5_55 at 4,096/512, theta, W1: GM+SJ / GM, upper end of the interval | 1.008 | <= 1.15 | yes |
| V5_55 at 4,096/512, theta, W3: GM+SJ / GM | 0.852 | <= 0.9 | yes |
| V5_55 at 4,096/512, theta, W3: GM+SJ / GM, upper end of the interval (0.852) | 0.978 | < 1 | yes |
| V5_55 at 4,096/512, theta, W1: G0+SJ / G0 | 0.975 | <= 1.05 | yes |
| V5_55 at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 1.025 | <= 1.15 | yes |
| V5_55 at 4,096/512, theta, W3: G0+SJ / G0 | 0.843 | <= 0.9 | yes |
| V5_55 at 4,096/512, theta, W3: G0+SJ / G0, upper end of the interval (0.843) | 0.967 | < 1 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | theta | W2 | GM+SJx4 / GMx4 | 0.647 [0.540, 0.760] | 0.688 | 37 / 11 of 48 | 2.29 (7034) |
| V5_55 | 16,384/2,048 | theta | W4 | GM+SJx4 / GMx4 | 0.684 [0.590, 0.807] | 0.705 | 37 / 11 of 48 | 2.21 (7014) |
| V5_55 | 16,384/2,048 | theta | W2 | G0+SJx4 / G0x4 | 0.766 [0.719, 0.810] | 0.763 | 45 / 3 of 48 | 1.19 (7039) |
| V5_55 | 16,384/2,048 | theta | W4 | G0+SJx4 / G0x4 | 0.581 [0.504, 0.659] | 0.574 | 40 / 8 of 48 | 1.57 (7016) |
| V5_55 | 4,096/512 | theta | W2 | GM+SJ / GM | 0.622 [0.515, 0.728] | 0.666 | 37 / 11 of 48 | 1.96 (7034) |
| V5_55 | 4,096/512 | theta | W4 | GM+SJ / GM | 0.689 [0.583, 0.823] | 0.735 | 37 / 11 of 48 | 2.15 (7014) |
| V5_55 | 4,096/512 | theta | W2 | G0+SJ / G0 | 0.755 [0.710, 0.796] | 0.757 | 45 / 3 of 48 | 1.23 (7039) |
| V5_55 | 4,096/512 | theta | W4 | G0+SJ / G0 | 0.611 [0.529, 0.696] | 0.548 | 40 / 8 of 48 | 1.37 (7016) |

## H. SH instead of SJ?: FAILS

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, theta, W5: G0+SHx4 / G0+SJx4 | 1.006 | <= 0.95 | NO |
| V5_55 at 16,384/2,048, theta, W5: G0+SHx4 / G0+SJx4, upper end of the interval (1.006) | 1.023 | < 1 | NO |
| V5_55 at 4,096/512, theta, W5: G0+SH / G0+SJ | 0.995 | <= 0.95 | NO |
| V5_55 at 4,096/512, theta, W5: G0+SH / G0+SJ, upper end of the interval (0.995) | 1.017 | < 1 | NO |
| G0+SH meets every condition of N that is put to G0+SJ | 0.000 | 0 missed | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 4,096/512 | theta | W5 | G0+AVG / G0+SJ | 1.020 [0.983, 1.056] | 1.036 | 22 / 26 of 48 | 1.27 (7001) |
| V5_55 | 4,096/512 | theta | W5 | G0+AVG / G0 | 0.768 [0.713, 0.827] | 0.734 | 42 / 6 of 48 | 1.34 (7016) |
| S5 | 4,096/512 | theta | W5 | G0+AVG / G0+SJ | 0.998 [0.942, 1.058] | 1.004 | 4 / 12 of 16 | 1.18 (7008) |
| S5 | 4,096/512 | theta | W5 | G0+AVG / G0 | 0.997 [0.941, 1.058] | 1.004 | 5 / 11 of 16 | 1.18 (7001) |
| V5_00 | 4,096/512 | theta | W5 | G0+AVG / G0+SJ | 1.016 [0.931, 1.126] | 0.971 | 10 / 6 of 16 | 1.60 (7014) |
| V5_00 | 4,096/512 | theta | W5 | G0+AVG / G0 | 0.981 [0.890, 1.088] | 0.950 | 9 / 7 of 16 | 1.48 (7014) |
| S5 | 16,384/2,048 | theta | W5 | G0+SHx4 / G0+SJx4 | 1.000 [0.998, 1.002] | 1.000 | 5 / 11 of 16 | 1.01 (7010) |
| S5 | 4,096/512 | theta | W5 | G0+SH / G0+SJ | 1.001 [0.998, 1.003] | 1.000 | 7 / 9 of 16 | 1.02 (7010) |
| V5_00 | 16,384/2,048 | theta | W5 | G0+SHx4 / G0+SJx4 | 0.982 [0.962, 0.999] | 0.993 | 9 / 7 of 16 | 1.06 (7004) |
| V5_00 | 4,096/512 | theta | W5 | G0+SH / G0+SJ | 0.977 [0.959, 1.002] | 0.986 | 11 / 5 of 16 | 1.12 (7002) |
| V5U | 16,384/2,048 | theta | W5 | G0+SHx4 / G0+SJx4 | 0.984 [0.971, 0.997] | 0.989 | 13 / 11 of 24 | 1.06 (7023) |
| V5U | 4,096/512 | theta | W5 | G0+SH / G0+SJ | 0.994 [0.976, 1.013] | 0.988 | 14 / 10 of 24 | 1.09 (7000) |
| V5W | 16,384/2,048 | theta | W5 | G0+SHx4 / G0+SJx4 | 0.993 [0.970, 1.018] | 0.994 | 16 / 8 of 24 | 1.12 (7017) |
| V5W | 4,096/512 | theta | W5 | G0+SH / G0+SJ | 1.014 [0.989, 1.038] | 1.005 | 11 / 13 of 24 | 1.10 (7017) |

## P. Against the paper's code: holds

W5 RMSE of every configuration and reading: P-B-BRPC-F-16384-h0.02 clipped 0.3820; P-B-BRPC-F-16384-h0.02 0.3824; P-B-BRPC-F-16384 clipped 0.3913; P-B-BRPC-F-16384 0.3917; P-B-BRPC-F-8192 clipped 0.4150; P-B-BRPC-F-8192 0.4161; P-C-BRPC-F-16384 clipped 0.5142; P-C-BRPC-F-16384 0.5185; P-C-BRPC-F-8192 clipped 0.5398; P-C-BRPC-F-8192 0.5432; P-BRPC-F-8192 clipped 1.1301; P-BRPC-F-16384 clipped 1.1391; P-BRPC-F-16384 1.2517; P-BRPC-F-8192 1.2747.

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384-h0.02 clipped | 0.556 | <= 0.85 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384-h0.02 clipped, upper end of the interval (0.556) | 0.602 | < 1 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384-h0.02 clipped: streams in which the first is better | 32 | >= 0.75 x 32 | yes |
| V5_55 at 16,384/2,048, theta, W5: largest upper end of G0+SJ against each of the 14 configurations and readings (P-B-BRPC-F-16384-h0.02 clipped) | 0.602 | < 1 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / prior mean | 0.285 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384-h0.02 clipped | 0.573 | <= 0.85 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384-h0.02 clipped, upper end of the interval (0.573) | 0.625 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384-h0.02 clipped: streams in which the first is better | 32 | >= 0.75 x 32 | yes |
| V5_55 at 4,096/512, theta, W5: largest upper end of G0+SJ against each of the 14 configurations and readings (P-B-BRPC-F-16384-h0.02 clipped) | 0.625 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / prior mean | 0.293 | < 1 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / P-B-BRPC-F-16384-h0.02 | 0.542 [0.525, 0.560] | 0.543 | 32 / 0 of 32 | 0.64 (7026) |
| V5_55 | 16,384/2,048 | theta | W5 | GM+SJx4 / P-B-BRPC-F-16384-h0.02 clipped | 0.410 [0.369, 0.452] | 0.417 | 32 / 0 of 32 | 0.62 (7024) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.186 [0.173, 0.202] | 0.188 | 32 / 0 of 32 | 0.29 (7028) |
| V5_55 | 16,384/2,048 | theta | W1 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.375 [0.329, 0.422] | 0.354 | 32 / 0 of 32 | 0.75 (7010) |
| V5_55 | 16,384/2,048 | theta | W2 | G0+SJx4 / P-BRPC-F-16384 clipped | 0.321 [0.290, 0.356] | 0.307 | 32 / 0 of 32 | 0.52 (7019) |
| V5_55 | 4,096/512 | response | batches 2-10 | G0+SJ / P-B-BRPC-F-16384-h0.02 | 0.547 [0.531, 0.565] | 0.546 | 32 / 0 of 32 | 0.65 (7023) |
| V5_55 | 4,096/512 | theta | W5 | GM+SJ / P-B-BRPC-F-16384-h0.02 clipped | 0.427 [0.384, 0.470] | 0.433 | 32 / 0 of 32 | 0.64 (7003) |
| V5_55 | 4,096/512 | theta | W5 | G0+SJ / P-BRPC-F-16384 clipped | 0.192 [0.178, 0.209] | 0.196 | 32 / 0 of 32 | 0.32 (7028) |
| V5_55 | 4,096/512 | theta | W1 | G0+SJ / P-BRPC-F-16384 clipped | 0.383 [0.338, 0.426] | 0.350 | 32 / 0 of 32 | 0.72 (7010) |
| V5_55 | 4,096/512 | theta | W2 | G0+SJ / P-BRPC-F-16384 clipped | 0.320 [0.290, 0.353] | 0.315 | 32 / 0 of 32 | 0.50 (7025) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-B-BRPC-F-1024 | 0.375 [0.348, 0.404] | 0.371 | 32 / 0 of 32 | 0.51 (7028) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-C-BRPC-F-1024 | 0.311 [0.289, 0.335] | 0.312 | 32 / 0 of 32 | 0.43 (7028) |
| V5_55 | 16,384/2,048 | theta | W5 | G0+SJx4 / P-BRPC-F-1024 | 0.161 [0.145, 0.180] | 0.175 | 32 / 0 of 32 | 0.29 (7018) |
| V5_55 | 4,096/512 | theta | W5 | G0+SJ / P-B-BRPC-F-1024 | 0.387 [0.358, 0.417] | 0.383 | 32 / 0 of 32 | 0.56 (7028) |
| V5_55 | 4,096/512 | theta | W5 | G0+SJ / P-C-BRPC-F-1024 | 0.321 [0.296, 0.348] | 0.321 | 32 / 0 of 32 | 0.47 (7028) |
| V5_55 | 4,096/512 | theta | W5 | G0+SJ / P-BRPC-F-1024 | 0.167 [0.150, 0.186] | 0.177 | 32 / 0 of 32 | 0.30 (7028) |

## A. The correction also helps the paper's code: FAILS

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192 | 0.893 | <= 0.85 | NO |
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192, upper end of the interval (0.893) | 0.958 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-8192+own / P-B-BRPC-F-8192: streams in which the first is better | 23 | >= 0.75 x 32 | NO |
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.889 | <= 0.85 | NO |
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384, upper end of the interval (0.889) | 0.937 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: P-B-BRPC-F-16384+own / P-B-BRPC-F-16384: streams in which the first is better | 25 | >= 0.75 x 32 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5_55 | - | theta | W5 | P-B-BRPC-F-8192+ours / P-B-BRPC-F-8192 | 0.897 [0.846, 0.957] | 0.892 | 25 / 7 of 32 | 1.44 (7028) |
| V5_55 | - | response | batches 2-10 | P-B-BRPC-F-8192+own / P-B-BRPC-F-8192 | 0.804 [0.780, 0.829] | 0.810 | 32 / 0 of 32 | 0.96 (7023) |
| V5_55 | - | theta | W5 | P-B-BRPC-F-16384+ours / P-B-BRPC-F-16384 | 0.890 [0.842, 0.945] | 0.878 | 27 / 5 of 32 | 1.26 (7011) |
| V5_55 | - | response | batches 2-10 | P-B-BRPC-F-16384+own / P-B-BRPC-F-16384 | 0.798 [0.779, 0.817] | 0.812 | 32 / 0 of 32 | 0.93 (7023) |

## A. Our advantage is more than the correction: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+own clipped | 0.611 | <= 0.85 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+own clipped, upper end of the interval (0.611) | 0.663 | < 1 | yes |
| V5_55 at 16,384/2,048, theta, W5: G0+SJx4 / P-B-BRPC-F-16384+own clipped: streams in which the first is better | 32 | >= 0.75 x 32 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+own clipped | 0.631 | <= 0.85 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+own clipped, upper end of the interval (0.631) | 0.691 | < 1 | yes |
| V5_55 at 4,096/512, theta, W5: G0+SJ / P-B-BRPC-F-16384+own clipped: streams in which the first is better | 32 | >= 0.75 x 32 | yes |

## U. Fifteen regimes that never return: C's rule: holds

Size, by the intervals at both budgets: GM+SJ to 0.82 [0.76, 0.88] and 0.81 [0.75, 0.86] of what it is without it; G0+SJ to 0.83 [0.77, 0.89] and 0.82 [0.76, 0.88] of what it is without it.

| condition | value | limit | holds |
|---|---|---|---|
| V5U at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval (0.823) | 0.881 | < 1 | yes |
| V5U at 16,384/2,048, theta, W5: GM+SJx4 / GMx4: streams in which the first is better | 21 | >= 0.75 x 24 | yes |
| V5U at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.833) | 0.892 | < 1 | yes |
| V5U at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 22 | >= 0.75 x 24 | yes |
| V5U at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval (0.808) | 0.862 | < 1 | yes |
| V5U at 4,096/512, theta, W5: GM+SJ / GM: streams in which the first is better | 22 | >= 0.75 x 24 | yes |
| V5U at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.822) | 0.881 | < 1 | yes |
| V5U at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 21 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5U | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.823 [0.762, 0.881] | 0.843 | 21 / 3 of 24 | 1.06 (7005) |
| V5U | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.807 [0.757, 0.855] | 0.802 | 23 / 1 of 24 | 1.02 (7005) |
| V5U | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.833 [0.770, 0.892] | 0.839 | 22 / 2 of 24 | 1.11 (7005) |
| V5U | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.815 [0.767, 0.858] | 0.810 | 23 / 1 of 24 | 1.06 (7005) |
| V5U | 16,384/2,048 | theta | W5 | G0+SHx4 / G0x4 | 0.820 [0.758, 0.875] | 0.847 | 22 / 2 of 24 | 1.06 (7005) |
| V5U | 4,096/512 | theta | W5 | GM+SJ / GM | 0.808 [0.752, 0.862] | 0.803 | 22 / 2 of 24 | 1.07 (7005) |
| V5U | 4,096/512 | generating | W5 | GM+SJ / GM | 0.797 [0.744, 0.847] | 0.791 | 23 / 1 of 24 | 1.04 (7005) |
| V5U | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.822 [0.762, 0.881] | 0.816 | 21 / 3 of 24 | 1.10 (7005) |
| V5U | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.810 [0.765, 0.855] | 0.814 | 23 / 1 of 24 | 1.05 (7005) |
| V5U | 4,096/512 | theta | W5 | G0+SH / G0 | 0.817 [0.759, 0.875] | 0.820 | 21 / 3 of 24 | 1.04 (7005) |

## U. The same, Y's limits for the response: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5U at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 0.828 | <= 0.9 | yes |
| V5U at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval (0.828) | 0.848 | < 1 | yes |
| V5U at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4: streams in which the first is better | 24 | >= 0.75 x 24 | yes |
| V5U at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.826 | <= 0.9 | yes |
| V5U at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval (0.826) | 0.847 | < 1 | yes |
| V5U at 4,096/512, response, batches 2-10: G0+SJ / G0: streams in which the first is better | 24 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5U | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.828 [0.807, 0.848] | 0.829 | 24 / 0 of 24 | 0.91 (7005) |
| V5U | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.824 [0.802, 0.845] | 0.832 | 24 / 0 of 24 | 0.91 (7005) |
| V5U | 16,384/2,048 | response | batches 2-10 | G0+SHx4 / G0x4 | 0.827 [0.804, 0.849] | 0.836 | 24 / 0 of 24 | 0.91 (7005) |
| V5U | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.826 [0.804, 0.847] | 0.839 | 24 / 0 of 24 | 0.91 (7005) |
| V5U | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.818 [0.796, 0.840] | 0.828 | 24 / 0 of 24 | 0.91 (7005) |
| V5U | 4,096/512 | response | batches 2-10 | G0+SH / G0 | 0.825 [0.802, 0.847] | 0.846 | 24 / 0 of 24 | 0.92 (7005) |

## U. The same, F's limits by batch: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5U at 16,384/2,048, theta, W1: GM+SJx4 / GMx4 | 0.860 | <= 1.05 | yes |
| V5U at 16,384/2,048, theta, W1: GM+SJx4 / GMx4, upper end of the interval | 0.908 | <= 1.15 | yes |
| V5U at 16,384/2,048, theta, W3: GM+SJx4 / GMx4 | 0.776 | <= 0.9 | yes |
| V5U at 16,384/2,048, theta, W3: GM+SJx4 / GMx4, upper end of the interval (0.776) | 0.869 | < 1 | yes |
| V5U at 16,384/2,048, theta, W1: G0+SJx4 / G0x4 | 0.860 | <= 1.05 | yes |
| V5U at 16,384/2,048, theta, W1: G0+SJx4 / G0x4, upper end of the interval | 0.908 | <= 1.15 | yes |
| V5U at 16,384/2,048, theta, W3: G0+SJx4 / G0x4 | 0.800 | <= 0.9 | yes |
| V5U at 16,384/2,048, theta, W3: G0+SJx4 / G0x4, upper end of the interval (0.800) | 0.895 | < 1 | yes |
| V5U at 4,096/512, theta, W1: GM+SJ / GM | 0.852 | <= 1.05 | yes |
| V5U at 4,096/512, theta, W1: GM+SJ / GM, upper end of the interval | 0.897 | <= 1.15 | yes |
| V5U at 4,096/512, theta, W3: GM+SJ / GM | 0.758 | <= 0.9 | yes |
| V5U at 4,096/512, theta, W3: GM+SJ / GM, upper end of the interval (0.758) | 0.846 | < 1 | yes |
| V5U at 4,096/512, theta, W1: G0+SJ / G0 | 0.856 | <= 1.05 | yes |
| V5U at 4,096/512, theta, W1: G0+SJ / G0, upper end of the interval | 0.900 | <= 1.15 | yes |
| V5U at 4,096/512, theta, W3: G0+SJ / G0 | 0.784 | <= 0.9 | yes |
| V5U at 4,096/512, theta, W3: G0+SJ / G0, upper end of the interval (0.784) | 0.880 | < 1 | yes |

## W. Ambiguous regimes kept: C's rule: FAILS

Size, by the intervals at both budgets: GM+SJ to 0.93 [0.86, 1.00] and 0.92 [0.84, 1.00] of what it is without it; G0+SJ to 0.88 [0.81, 0.95] and 0.87 [0.80, 0.93] of what it is without it.

| condition | value | limit | holds |
|---|---|---|---|
| V5W at 16,384/2,048, theta, W5: GM+SJx4 / GMx4, upper end of the interval (0.931) | 1.000 | < 1 | NO |
| V5W at 16,384/2,048, theta, W5: GM+SJx4 / GMx4: streams in which the first is better | 16 | >= 0.75 x 24 | NO |
| V5W at 16,384/2,048, theta, W5: G0+SJx4 / G0x4, upper end of the interval (0.881) | 0.953 | < 1 | yes |
| V5W at 16,384/2,048, theta, W5: G0+SJx4 / G0x4: streams in which the first is better | 19 | >= 0.75 x 24 | yes |
| V5W at 4,096/512, theta, W5: GM+SJ / GM, upper end of the interval (0.921) | 1.001 | < 1 | NO |
| V5W at 4,096/512, theta, W5: GM+SJ / GM: streams in which the first is better | 18 | >= 0.75 x 24 | yes |
| V5W at 4,096/512, theta, W5: G0+SJ / G0, upper end of the interval (0.867) | 0.931 | < 1 | yes |
| V5W at 4,096/512, theta, W5: G0+SJ / G0: streams in which the first is better | 19 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5W | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.931 [0.855, 1.000] | 0.894 | 16 / 8 of 24 | 1.17 (7011) |
| V5W | 16,384/2,048 | generating | W5 | GM+SJx4 / GMx4 | 0.845 [0.793, 0.887] | 0.832 | 24 / 0 of 24 | 0.98 (7023) |
| V5W | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.881 [0.810, 0.953] | 0.823 | 19 / 5 of 24 | 1.28 (7011) |
| V5W | 16,384/2,048 | generating | W5 | G0+SJx4 / G0x4 | 0.835 [0.785, 0.876] | 0.839 | 24 / 0 of 24 | 0.98 (7021) |
| V5W | 16,384/2,048 | theta | W5 | G0+SHx4 / G0x4 | 0.875 [0.798, 0.953] | 0.825 | 19 / 5 of 24 | 1.26 (7011) |
| V5W | 4,096/512 | theta | W5 | GM+SJ / GM | 0.921 [0.838, 1.001] | 0.909 | 18 / 6 of 24 | 1.30 (7011) |
| V5W | 4,096/512 | generating | W5 | GM+SJ / GM | 0.841 [0.791, 0.881] | 0.855 | 24 / 0 of 24 | 0.98 (7021) |
| V5W | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.867 [0.801, 0.931] | 0.817 | 19 / 5 of 24 | 1.20 (7011) |
| V5W | 4,096/512 | generating | W5 | G0+SJ / G0 | 0.824 [0.778, 0.862] | 0.825 | 23 / 1 of 24 | 1.02 (7021) |
| V5W | 4,096/512 | theta | W5 | G0+SH / G0 | 0.879 [0.801, 0.961] | 0.820 | 19 / 5 of 24 | 1.32 (7011) |

## W. The same, Y's limits for the response: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5W at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4 | 0.760 | <= 0.9 | yes |
| V5W at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4, upper end of the interval (0.760) | 0.784 | < 1 | yes |
| V5W at 16,384/2,048, response, batches 2-10: G0+SJx4 / G0x4: streams in which the first is better | 24 | >= 0.75 x 24 | yes |
| V5W at 4,096/512, response, batches 2-10: G0+SJ / G0 | 0.758 | <= 0.9 | yes |
| V5W at 4,096/512, response, batches 2-10: G0+SJ / G0, upper end of the interval (0.758) | 0.781 | < 1 | yes |
| V5W at 4,096/512, response, batches 2-10: G0+SJ / G0: streams in which the first is better | 24 | >= 0.75 x 24 | yes |

Beside it, without a role:

| cell | stay / jump points | measure | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream |
|---|---|---|---|---|---|---|---|---|
| V5W | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.760 [0.736, 0.784] | 0.766 | 24 / 0 of 24 | 0.88 (7006) |
| V5W | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.755 [0.733, 0.777] | 0.760 | 24 / 0 of 24 | 0.84 (7014) |
| V5W | 16,384/2,048 | response | batches 2-10 | G0+SHx4 / G0x4 | 0.755 [0.732, 0.778] | 0.755 | 24 / 0 of 24 | 0.88 (7006) |
| V5W | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.758 [0.734, 0.781] | 0.762 | 24 / 0 of 24 | 0.87 (7006) |
| V5W | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.760 [0.738, 0.782] | 0.756 | 24 / 0 of 24 | 0.88 (7011) |
| V5W | 4,096/512 | response | batches 2-10 | G0+SH / G0 | 0.753 [0.729, 0.776] | 0.757 | 24 / 0 of 24 | 0.86 (7006) |

## W. The same against the generating theta: holds

| condition | value | limit | holds |
|---|---|---|---|
| V5W at 16,384/2,048, generating, W5: GM+SJx4 / GMx4, upper end of the interval (0.845) | 0.887 | < 1 | yes |
| V5W at 16,384/2,048, generating, W5: G0+SJx4 / G0x4, upper end of the interval (0.835) | 0.876 | < 1 | yes |
| V5W at 4,096/512, generating, W5: GM+SJ / GM, upper end of the interval (0.841) | 0.881 | < 1 | yes |
| V5W at 4,096/512, generating, W5: G0+SJ / G0, upper end of the interval (0.824) | 0.862 | < 1 | yes |

## U and F without the running regime's own rows (a sensitivity, no limit)

A segment that is closed too early, or whose end is placed too late, puts rows of the running regime itself into the archive, and b^ then holds some of its own part. The records have the end of every archived segment; the true borders, used here for scoring only, tell which batches such an archive served. The ratios once more over the other batches, the same runs and batches for both arms. The corrected arm's own closings choose the batches, so this is no better reading of U or F.

| cell | stay / jump points | measure | window | ratio | all batches | kept | without own rows | streams |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | theta | W3 | GM+SJx4 / GMx4 | 0.885 [0.773, 1.009] | 97.2 % | 0.892 [0.769, 1.025] | 48 |
| V5_55 | 16,384/2,048 | theta | W1 | GM+SJx4 / GMx4 | 0.961 [0.917, 1.006] | 100.0 % | 0.961 [0.917, 1.006] | 48 |
| V5_55 | 16,384/2,048 | theta | W3 | G0+SJx4 / G0x4 | 0.879 [0.769, 0.999] | 97.1 % | 0.884 [0.771, 1.013] | 48 |
| V5_55 | 16,384/2,048 | theta | W1 | G0+SJx4 / G0x4 | 0.975 [0.927, 1.028] | 100.0 % | 0.975 [0.927, 1.028] | 48 |
| V5_55 | 4,096/512 | theta | W3 | GM+SJ / GM | 0.852 [0.731, 0.978] | 97.0 % | 0.856 [0.730, 0.989] | 48 |
| V5_55 | 4,096/512 | theta | W1 | GM+SJ / GM | 0.961 [0.917, 1.008] | 100.0 % | 0.961 [0.917, 1.008] | 48 |
| V5_55 | 4,096/512 | theta | W3 | G0+SJ / G0 | 0.843 [0.727, 0.967] | 96.9 % | 0.850 [0.729, 0.983] | 48 |
| V5_55 | 4,096/512 | theta | W1 | G0+SJ / G0 | 0.975 [0.930, 1.025] | 100.0 % | 0.975 [0.930, 1.025] | 48 |
| V5U | 16,384/2,048 | theta | W5 | GM+SJx4 / GMx4 | 0.823 [0.762, 0.881] | 97.6 % | 0.820 [0.759, 0.877] | 24 |
| V5U | 16,384/2,048 | theta | W3 | GM+SJx4 / GMx4 | 0.776 [0.674, 0.869] | 97.0 % | 0.766 [0.665, 0.861] | 24 |
| V5U | 16,384/2,048 | theta | W1 | GM+SJx4 / GMx4 | 0.860 [0.812, 0.908] | 100.0 % | 0.860 [0.812, 0.908] | 24 |
| V5U | 16,384/2,048 | response | batches 2-10 | GM+SJx4 / GMx4 | 0.824 [0.802, 0.845] | 97.3 % | 0.817 [0.795, 0.838] | 24 |
| V5U | 16,384/2,048 | theta | W5 | G0+SJx4 / G0x4 | 0.833 [0.770, 0.892] | 97.2 % | 0.829 [0.768, 0.886] | 24 |
| V5U | 16,384/2,048 | theta | W3 | G0+SJx4 / G0x4 | 0.800 [0.700, 0.895] | 96.5 % | 0.791 [0.691, 0.881] | 24 |
| V5U | 16,384/2,048 | theta | W1 | G0+SJx4 / G0x4 | 0.860 [0.810, 0.908] | 100.0 % | 0.860 [0.810, 0.908] | 24 |
| V5U | 16,384/2,048 | response | batches 2-10 | G0+SJx4 / G0x4 | 0.828 [0.807, 0.848] | 96.9 % | 0.820 [0.799, 0.841] | 24 |
| V5U | 4,096/512 | theta | W5 | GM+SJ / GM | 0.808 [0.752, 0.862] | 97.9 % | 0.804 [0.746, 0.859] | 24 |
| V5U | 4,096/512 | theta | W3 | GM+SJ / GM | 0.758 [0.671, 0.846] | 97.4 % | 0.748 [0.661, 0.839] | 24 |
| V5U | 4,096/512 | theta | W1 | GM+SJ / GM | 0.852 [0.806, 0.897] | 100.0 % | 0.852 [0.806, 0.897] | 24 |
| V5U | 4,096/512 | response | batches 2-10 | GM+SJ / GM | 0.818 [0.796, 0.840] | 97.7 % | 0.809 [0.787, 0.831] | 24 |
| V5U | 4,096/512 | theta | W5 | G0+SJ / G0 | 0.822 [0.762, 0.881] | 97.3 % | 0.821 [0.762, 0.877] | 24 |
| V5U | 4,096/512 | theta | W3 | G0+SJ / G0 | 0.784 [0.688, 0.880] | 96.6 % | 0.779 [0.685, 0.872] | 24 |
| V5U | 4,096/512 | theta | W1 | G0+SJ / G0 | 0.856 [0.809, 0.900] | 100.0 % | 0.856 [0.809, 0.900] | 24 |
| V5U | 4,096/512 | response | batches 2-10 | G0+SJ / G0 | 0.826 [0.804, 0.847] | 97.0 % | 0.818 [0.797, 0.840] | 24 |

## Whose advantage: ln(RMSE ratio) from the paper's code to our arm, in both orders

First order: filter, memory, correction. Second order: correction given to the paper's code first (its own restarts), then filter, then memory. A share is quoted as the range of the two. GM+SJ is split into all three whoever the candidate is; G0+SJ has no memory.

| cell | stay / jump points | to | measure | whole | part | first order | second order | share |
|---|---|---|---|---|---|---|---|---|
| V5_55 | 16,384/2,048 | G0+SJx4 | theta | 0.613 | filter | P-B-BRPC-F-16384 / G0x4: +0.337 [+0.279, +0.390] | P-B-BRPC-F-16384+own / G0+SJx4: +0.495 [+0.415, +0.584] | 55-81 % |
| V5_55 | 16,384/2,048 | G0+SJx4 | theta | 0.613 | correction | G0x4 / G0+SJx4: +0.276 [+0.209, +0.345] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.117 [+0.065, +0.166] | 19-45 % |
| V5_55 | 16,384/2,048 | G0+SJx4 | response | 0.624 | filter | P-B-BRPC-F-16384 / G0x4: +0.377 [+0.358, +0.398] | P-B-BRPC-F-16384+own / G0+SJx4: +0.398 [+0.375, +0.424] | 60-64 % |
| V5_55 | 16,384/2,048 | G0+SJx4 | response | 0.624 | correction | G0x4 / G0+SJx4: +0.247 [+0.219, +0.275] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.225 [+0.202, +0.249] | 36-40 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | theta | 0.916 | filter | P-B-BRPC-F-16384 / G0x4: +0.337 [+0.279, +0.390] | P-B-BRPC-F-16384+own / G0+SJx4: +0.495 [+0.415, +0.584] | 37-54 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | theta | 0.916 | memory | G0x4 / GMx4: +0.405 [+0.359, +0.458] | G0+SJx4 / GM+SJx4: +0.303 [+0.238, +0.378] | 33-44 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | theta | 0.916 | correction | GMx4 / GM+SJx4: +0.174 [+0.110, +0.238] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.117 [+0.065, +0.166] | 13-19 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | response | 0.695 | filter | P-B-BRPC-F-16384 / G0x4: +0.377 [+0.358, +0.398] | P-B-BRPC-F-16384+own / G0+SJx4: +0.398 [+0.375, +0.424] | 54-57 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | response | 0.695 | memory | G0x4 / GMx4: +0.093 [+0.084, +0.103] | G0+SJx4 / GM+SJx4: +0.072 [+0.062, +0.083] | 10-13 % |
| V5_55 | 16,384/2,048 | GM+SJx4 | response | 0.695 | correction | GMx4 / GM+SJx4: +0.225 [+0.200, +0.249] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.225 [+0.202, +0.249] | 32-32 % |
| V5_55 | 4,096/512 | G0+SJ | theta | 0.581 | filter | P-B-BRPC-F-16384 / G0: +0.304 [+0.243, +0.361] | P-B-BRPC-F-16384+own / G0+SJ: +0.464 [+0.373, +0.559] | 52-80 % |
| V5_55 | 4,096/512 | G0+SJ | theta | 0.581 | correction | G0 / G0+SJ: +0.278 [+0.209, +0.351] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.117 [+0.065, +0.166] | 20-48 % |
| V5_55 | 4,096/512 | G0+SJ | response | 0.615 | filter | P-B-BRPC-F-16384 / G0: +0.366 [+0.346, +0.386] | P-B-BRPC-F-16384+own / G0+SJ: +0.390 [+0.366, +0.415] | 60-63 % |
| V5_55 | 4,096/512 | G0+SJ | response | 0.615 | correction | G0 / G0+SJ: +0.249 [+0.222, +0.275] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.225 [+0.202, +0.249] | 37-40 % |
| V5_55 | 4,096/512 | GM+SJ | theta | 0.875 | filter | P-B-BRPC-F-16384 / G0: +0.304 [+0.243, +0.361] | P-B-BRPC-F-16384+own / G0+SJ: +0.464 [+0.373, +0.559] | 35-53 % |
| V5_55 | 4,096/512 | GM+SJ | theta | 0.875 | memory | G0 / GM: +0.381 [+0.330, +0.444] | G0+SJ / GM+SJ: +0.294 [+0.218, +0.385] | 34-44 % |
| V5_55 | 4,096/512 | GM+SJ | theta | 0.875 | correction | GM / GM+SJ: +0.190 [+0.118, +0.265] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.117 [+0.065, +0.166] | 13-22 % |
| V5_55 | 4,096/512 | GM+SJ | response | 0.691 | filter | P-B-BRPC-F-16384 / G0: +0.366 [+0.346, +0.386] | P-B-BRPC-F-16384+own / G0+SJ: +0.390 [+0.366, +0.415] | 53-56 % |
| V5_55 | 4,096/512 | GM+SJ | response | 0.691 | memory | G0 / GM: +0.101 [+0.091, +0.111] | G0+SJ / GM+SJ: +0.076 [+0.067, +0.085] | 11-15 % |
| V5_55 | 4,096/512 | GM+SJ | response | 0.691 | correction | GM / GM+SJ: +0.224 [+0.199, +0.247] | P-B-BRPC-F-16384 / P-B-BRPC-F-16384+own: +0.225 [+0.202, +0.249] | 32-33 % |

## The archive against the regimes

Means over runs at the end of a stream (no arm sees the regimes' names): archived segments; of them with batches of two regimes; regimes seen; groups; regimes split over several groups; groups that hold several regimes; rho; cosines per input (median); the correction's own simulator work per batch in parameter vectors x rows, first with the additive tables, then for a simulator without them.

| cell | arm | archived | mixed | regimes | groups | split | merged | rho | cosines | work, tables | work, general |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V5_55 | G0+SJx4 | 14.3 | 0.1 | 5.0 | 5.0 | 0.1 | 0.0 | 0.78 | 5 | 8.8e+04 | 2.4e+06 |
| V5_55 | G0+SJ | 14.2 | 0.1 | 5.0 | 5.0 | 0.1 | 0.0 | 0.78 | 5 | 8.8e+04 | 2.4e+06 |
| V5_55 | P-B-BRPC-F-16384+own | 14.8 | 5.6 | 5.0 | 5.0 | 0.0 | 0.0 | 0.79 | 5 | - | - |
| S5 | G0+SJx4 | 14.0 | 0.0 | 5.0 | 5.0 | 0.0 | 0.0 | 0.05 | 40 | 6.9e+04 | 2.6e+06 |
| S5 | G0+SJ | 14.0 | 0.0 | 5.0 | 5.0 | 0.0 | 0.0 | 0.05 | 40 | 6.9e+04 | 2.6e+06 |
| V5_00 | G0+SJx4 | 14.5 | 0.1 | 5.0 | 5.0 | 0.0 | 0.0 | 0.12 | 5 | 8.1e+04 | 2.4e+06 |
| V5_00 | G0+SJ | 14.6 | 0.1 | 5.0 | 5.0 | 0.0 | 0.0 | 0.12 | 5 | 8.1e+04 | 2.4e+06 |
| V3_55 | G0+SJ | 14.0 | 0.1 | 5.0 | 5.0 | 0.1 | 0.1 | 0.82 | 5 | 6e+04 | 1.3e+06 |
| V5U | G0+SJx4 | 14.7 | 0.1 | 14.1 | 14.0 | 0.0 | 0.0 | 0.91 | 5 | 9.8e+04 | 2.4e+06 |
| V5U | G0+SJ | 14.7 | 0.1 | 14.1 | 14.0 | 0.0 | 0.0 | 0.91 | 5 | 9.7e+04 | 2.4e+06 |
| V5W | G0+SJx4 | 14.9 | 0.2 | 5.0 | 5.1 | 0.2 | 0.0 | 0.80 | 5 | 9.7e+04 | 2.4e+06 |
| V5W | G0+SJ | 14.6 | 0.3 | 5.0 | 5.1 | 0.1 | 0.0 | 0.80 | 5 | 9.5e+04 | 2.4e+06 |

## The streams' own shares

Of the regimes' discrepancies as the projection leaves them: the shared part of the mean square (one-way random effects), the whole; regimes drawn for one kept; median distance of a target from its generating theta (largest coordinate).

| cell | shared share | mean square | drawn per regime | moved |
|---|---|---|---|---|
| V5_55 | 0.46 | 0.236 | 13.6 | 0.19 |
| S5 | - | - | - | - |
| V5_00 | 0.01 | 0.233 | 11.6 | 0.18 |
| V3_55 | 0.49 | 0.276 | 2.3 | 0.12 |
| V5U | 0.46 | 0.239 | 13.5 | 0.19 |
| V5W | 0.46 | 0.281 | 1.0 | 0.29 |

## Raw errors

RMSE of theta against the projection: W0 segment 1; W1 later first visits, W2 returns (first two batches); W3, W4 their batches 3 to 10; W5 all batches after segment 1. Beside it W5 against the generating theta and the RMSE of the response forecast (batches 2-10 of a segment). x4: 16,384/2,048 stay/jump points, else 4,096/512.

### V5_55, 48 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 48 | 0.7317 | 0.7560 | 0.7512 | 0.7560 | 0.7512 | 0.7525 | 0.7730 | - |
| G0 | 48 | 0.2733 | 0.4395 | 0.4802 | 0.2217 | 0.2303 | 0.2924 | 0.3438 | 0.3668 |
| G0+AVG | 48 | 0.2733 | 0.4395 | 0.3475 | 0.2179 | 0.1409 | 0.2247 | 0.2693 | 0.2768 |
| G0+SH | 48 | 0.2733 | 0.4259 | 0.3618 | 0.1871 | 0.1390 | 0.2193 | 0.2715 | 0.2858 |
| G0+SJ | 48 | 0.2733 | 0.4285 | 0.3625 | 0.1869 | 0.1407 | 0.2204 | 0.2718 | 0.2829 |
| G0+b | 48 | 0.2534 | 0.3854 | 0.4208 | 0.2367 | 0.2351 | 0.2796 | 0.2859 | 0.2825 |
| GM | 48 | 0.2663 | 0.4489 | 0.2408 | 0.2192 | 0.1415 | 0.2055 | 0.2767 | 0.3335 |
| GM+SJ | 48 | 0.2663 | 0.4313 | 0.1497 | 0.1867 | 0.0975 | 0.1650 | 0.2299 | 0.2626 |
| R2 | 48 | 0.2733 | 0.4092 | 0.4540 | 0.1970 | 0.2195 | 0.2746 | 0.3279 | 0.3401 |
| R2+SJ | 48 | 0.2733 | 0.4063 | 0.3560 | 0.1693 | 0.1358 | 0.2113 | 0.2631 | 0.2702 |
| G0+SHx4 | 48 | 0.2711 | 0.4231 | 0.3624 | 0.1763 | 0.1342 | 0.2154 | 0.2666 | 0.2834 |
| G0+SJx4 | 48 | 0.2711 | 0.4204 | 0.3621 | 0.1775 | 0.1312 | 0.2142 | 0.2664 | 0.2808 |
| G0x4 | 48 | 0.2711 | 0.4314 | 0.4727 | 0.2019 | 0.2256 | 0.2845 | 0.3371 | 0.3633 |
| GM+SJx4 | 48 | 0.2625 | 0.4200 | 0.1468 | 0.1771 | 0.0937 | 0.1592 | 0.2269 | 0.2611 |
| GMx4 | 48 | 0.2625 | 0.4372 | 0.2267 | 0.2001 | 0.1370 | 0.1953 | 0.2691 | 0.3326 |
| R2+SJx4 | 48 | 0.2711 | 0.4015 | 0.3533 | 0.1715 | 0.1266 | 0.2072 | 0.2607 | 0.2701 |
| R2x4 | 48 | 0.2711 | 0.4068 | 0.4512 | 0.1919 | 0.2112 | 0.2691 | 0.3239 | 0.3393 |
| P-B-BRPC-F-1024 | 32 | 0.4741 | 0.7917 | 0.7981 | 0.5037 | 0.4877 | 0.5663 | 0.5918 | 0.5678 |
| P-B-BRPC-F-1024 clipped | 32 | 0.4741 | 0.7901 | 0.7974 | 0.4989 | 0.4847 | 0.5636 | 0.5894 | - |
| P-B-BRPC-F-16384 | 32 | 0.3243 | 0.6782 | 0.7056 | 0.2511 | 0.2699 | 0.3917 | 0.4338 | 0.5259 |
| P-B-BRPC-F-16384 clipped | 32 | 0.3243 | 0.6780 | 0.7052 | 0.2505 | 0.2693 | 0.3913 | 0.4334 | - |
| P-B-BRPC-F-16384+ours | 32 | 0.3243 | 0.6545 | 0.6434 | 0.2305 | 0.2124 | 0.3486 | 0.3861 | 0.4164 |
| P-B-BRPC-F-16384+ours clipped | 32 | 0.3243 | 0.6544 | 0.6424 | 0.2293 | 0.2119 | 0.3480 | 0.3856 | - |
| P-B-BRPC-F-16384+own | 32 | 0.3243 | 0.6733 | 0.6234 | 0.2555 | 0.2091 | 0.3483 | 0.3870 | 0.4199 |
| P-B-BRPC-F-16384+own clipped | 32 | 0.3243 | 0.6732 | 0.6218 | 0.2540 | 0.2079 | 0.3473 | 0.3862 | - |
| P-B-BRPC-F-16384-h0.02 | 32 | 0.3162 | 0.6361 | 0.6824 | 0.2275 | 0.2799 | 0.3824 | 0.4245 | 0.5196 |
| P-B-BRPC-F-16384-h0.02 clipped | 32 | 0.3162 | 0.6360 | 0.6820 | 0.2274 | 0.2793 | 0.3820 | 0.4242 | - |
| P-B-BRPC-F-8192 | 32 | 0.3162 | 0.7142 | 0.7208 | 0.2915 | 0.2970 | 0.4161 | 0.4551 | 0.5284 |
| P-B-BRPC-F-8192 clipped | 32 | 0.3162 | 0.7134 | 0.7198 | 0.2893 | 0.2959 | 0.4150 | 0.4541 | - |
| P-B-BRPC-F-8192+ours | 32 | 0.3162 | 0.6993 | 0.6740 | 0.2755 | 0.2261 | 0.3734 | 0.4094 | 0.4220 |
| P-B-BRPC-F-8192+ours clipped | 32 | 0.3162 | 0.6990 | 0.6730 | 0.2731 | 0.2256 | 0.3725 | 0.4088 | - |
| P-B-BRPC-F-8192+own | 32 | 0.3162 | 0.7017 | 0.6486 | 0.2715 | 0.2400 | 0.3715 | 0.4070 | 0.4247 |
| P-B-BRPC-F-8192+own clipped | 32 | 0.3162 | 0.7010 | 0.6480 | 0.2685 | 0.2392 | 0.3704 | 0.4062 | - |
| P-BRPC-F-1024 | 32 | 0.5334 | 1.2439 | 1.3343 | 1.2558 | 1.3394 | 1.3147 | 1.3267 | 0.7469 |
| P-BRPC-F-1024 clipped | 32 | 0.5267 | 1.1672 | 1.1775 | 1.1722 | 1.1740 | 1.1737 | 1.1874 | - |
| P-BRPC-F-16384 | 32 | 0.3417 | 1.1981 | 1.2543 | 1.2332 | 1.2637 | 1.2517 | 1.2654 | 0.7277 |
| P-BRPC-F-16384 clipped | 32 | 0.3408 | 1.1387 | 1.1355 | 1.1571 | 1.1328 | 1.1391 | 1.1532 | - |
| P-BRPC-F-8192 | 32 | 0.3521 | 1.1942 | 1.2853 | 1.2048 | 1.3067 | 1.2747 | 1.2904 | 0.7275 |
| P-BRPC-F-8192 clipped | 32 | 0.3512 | 1.1425 | 1.1233 | 1.1408 | 1.1262 | 1.1301 | 1.1469 | - |
| P-C-BRPC-F-1024 | 32 | 0.4984 | 0.7783 | 0.8114 | 0.6898 | 0.6320 | 0.6824 | 0.7070 | 0.6041 |
| P-C-BRPC-F-1024 clipped | 32 | 0.4940 | 0.7775 | 0.8100 | 0.6810 | 0.6267 | 0.6773 | 0.7020 | - |
| P-C-BRPC-F-16384 | 32 | 0.3590 | 0.7253 | 0.7246 | 0.4899 | 0.4365 | 0.5185 | 0.5484 | 0.5588 |
| P-C-BRPC-F-16384 clipped | 32 | 0.3584 | 0.7222 | 0.7230 | 0.4852 | 0.4309 | 0.5142 | 0.5443 | - |
| P-C-BRPC-F-8192 | 32 | 0.3785 | 0.7408 | 0.7199 | 0.4763 | 0.4911 | 0.5432 | 0.5719 | 0.5656 |
| P-C-BRPC-F-8192 clipped | 32 | 0.3779 | 0.7381 | 0.7186 | 0.4736 | 0.4864 | 0.5398 | 0.5687 | - |

### S5, 16 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 16 | 0.8204 | 0.8844 | 0.8720 | 0.8844 | 0.8720 | 0.8756 | 0.8756 | - |
| G0 | 16 | 0.0764 | 0.0863 | 0.1320 | 0.0402 | 0.0419 | 0.0655 | 0.0655 | 0.0826 |
| G0+AVG | 16 | 0.0764 | 0.0910 | 0.1303 | 0.0406 | 0.0416 | 0.0653 | 0.0653 | 0.0844 |
| G0+SH | 16 | 0.0764 | 0.0862 | 0.1321 | 0.0401 | 0.0419 | 0.0655 | 0.0655 | 0.0826 |
| G0+SJ | 16 | 0.0764 | 0.0864 | 0.1318 | 0.0402 | 0.0419 | 0.0654 | 0.0654 | 0.0824 |
| GM | 16 | 0.0764 | 0.0864 | 0.0376 | 0.0401 | 0.0386 | 0.0430 | 0.0430 | 0.0721 |
| GM+SJ | 16 | 0.0764 | 0.0866 | 0.0378 | 0.0401 | 0.0386 | 0.0430 | 0.0430 | 0.0722 |
| G0+SHx4 | 16 | 0.0777 | 0.0805 | 0.1330 | 0.0404 | 0.0414 | 0.0652 | 0.0652 | 0.0818 |
| G0+SJx4 | 16 | 0.0777 | 0.0812 | 0.1330 | 0.0404 | 0.0413 | 0.0652 | 0.0652 | 0.0818 |
| G0x4 | 16 | 0.0777 | 0.0805 | 0.1330 | 0.0404 | 0.0414 | 0.0652 | 0.0652 | 0.0819 |
| GM+SJx4 | 16 | 0.0777 | 0.0813 | 0.0377 | 0.0404 | 0.0387 | 0.0425 | 0.0425 | 0.0720 |
| GMx4 | 16 | 0.0777 | 0.0807 | 0.0375 | 0.0404 | 0.0387 | 0.0424 | 0.0424 | 0.0720 |

### V5_00, 16 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 16 | 0.7178 | 0.7371 | 0.7333 | 0.7371 | 0.7333 | 0.7343 | 0.7513 | - |
| G0 | 16 | 0.2787 | 0.4559 | 0.4820 | 0.1992 | 0.2099 | 0.2817 | 0.3122 | 0.3599 |
| G0+AVG | 16 | 0.2787 | 0.5271 | 0.4321 | 0.2606 | 0.1790 | 0.2764 | 0.3083 | 0.3374 |
| G0+SH | 16 | 0.2787 | 0.4479 | 0.4608 | 0.1988 | 0.1866 | 0.2659 | 0.2976 | 0.3469 |
| G0+SJ | 16 | 0.2787 | 0.4642 | 0.4702 | 0.2026 | 0.1907 | 0.2721 | 0.3037 | 0.3523 |
| GM | 16 | 0.2516 | 0.4605 | 0.2379 | 0.1875 | 0.1063 | 0.1863 | 0.2289 | 0.3272 |
| GM+SJ | 16 | 0.2516 | 0.4665 | 0.2249 | 0.1852 | 0.1038 | 0.1834 | 0.2269 | 0.3222 |
| G0+SHx4 | 16 | 0.2743 | 0.4556 | 0.4606 | 0.2040 | 0.1788 | 0.2645 | 0.2962 | 0.3458 |
| G0+SJx4 | 16 | 0.2743 | 0.4600 | 0.4695 | 0.2039 | 0.1845 | 0.2693 | 0.3007 | 0.3503 |
| G0x4 | 16 | 0.2743 | 0.4538 | 0.4796 | 0.2040 | 0.1995 | 0.2773 | 0.3080 | 0.3556 |
| GM+SJx4 | 16 | 0.2522 | 0.4574 | 0.2239 | 0.1899 | 0.0988 | 0.1815 | 0.2248 | 0.3210 |
| GMx4 | 16 | 0.2522 | 0.4542 | 0.2370 | 0.1896 | 0.1056 | 0.1855 | 0.2278 | 0.3253 |

### V3_55, 24 streams

| arm | streams | W0 | W1 | W2 | W3 | W4 | W5 | W5, generating | response |
|---|---|---|---|---|---|---|---|---|---|
| prior mean | 24 | 0.7659 | 0.7748 | 0.7730 | 0.7748 | 0.7730 | 0.7735 | 0.7712 | - |
| E | 24 | 0.3355 | 0.4224 | 0.4471 | 0.1747 | 0.1478 | 0.2412 | 0.2587 | - |
| E+SJ | 24 | 0.3355 | 0.3233 | 0.2448 | 0.1215 | 0.0783 | 0.1463 | 0.1724 | - |
| G0 | 24 | 0.3485 | 0.4222 | 0.4504 | 0.1791 | 0.1545 | 0.2452 | 0.2624 | 0.3517 |
| G0+SJ | 24 | 0.3485 | 0.3225 | 0.2422 | 0.1215 | 0.0781 | 0.1456 | 0.1720 | 0.2629 |
| GM | 24 | 0.3449 | 0.4186 | 0.3052 | 0.1655 | 0.1233 | 0.1956 | 0.2185 | 0.3336 |
| GM+SJ | 24 | 0.3449 | 0.3262 | 0.1521 | 0.1155 | 0.0693 | 0.1232 | 0.1542 | 0.2555 |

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

## Cost per arm and batch

forward, jacobian, rows, centres, general, search: v5.24's counts, means over the batches after segment 1 (the correction's own work is in the table of the archive). The paper's code: its simulator calls. ms: processor time over the stream.

### V5_55

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37971 | 1 | 13.0 |
| G0+AVG | 4864 | 832 | 128 | 57 | 36568 | 1 | 29.9 |
| G0+SH | 4864 | 832 | 128 | 58 | 36836 | 1 | 28.7 |
| G0+SJ | 4864 | 832 | 128 | 57 | 36777 | 1 | 28.1 |
| G0+b | 4864 | 832 | 128 | 57 | 36422 | 1 | 23.5 |
| GM | 6413 | 832 | 128 | 59 | 37971 | 1 | 14.6 |
| GM+SJ | 6281 | 832 | 128 | 57 | 36778 | 1 | 29.7 |
| R2 | 4813 | 832 | 128 | 59 | 37974 | 1 | 13.5 |
| R2+SJ | 4813 | 832 | 128 | 57 | 36768 | 1 | 28.5 |
| G0+SHx4 | 18688 | 832 | 128 | 58 | 36867 | 1 | 44.1 |
| G0+SJx4 | 18688 | 832 | 128 | 57 | 36769 | 1 | 43.6 |
| G0x4 | 18688 | 832 | 128 | 59 | 37979 | 1 | 28.2 |
| GM+SJx4 | 20057 | 832 | 128 | 57 | 36778 | 1 | 45.2 |
| GMx4 | 20178 | 832 | 128 | 59 | 37979 | 1 | 29.7 |
| R2+SJx4 | 18483 | 832 | 128 | 57 | 36773 | 1 | 46.1 |
| R2x4 | 18483 | 832 | 128 | 59 | 37980 | 1 | 30.7 |
| P-B-BRPC-F-1024 | 14137 | - | - | - | - | - | 74.7 |
| P-B-BRPC-F-16384 | 238264 | - | - | - | - | - | 474.6 |
| P-B-BRPC-F-16384+ours | 238725 | - | - | - | - | - | 462.1 |
| P-B-BRPC-F-16384+own | 238344 | - | - | - | - | - | 484.9 |
| P-B-BRPC-F-16384-h0.02 | 232412 | - | - | - | - | - | 462.9 |
| P-B-BRPC-F-8192 | 118463 | - | - | - | - | - | 226.9 |
| P-B-BRPC-F-8192+ours | 117666 | - | - | - | - | - | 223.3 |
| P-B-BRPC-F-8192+own | 118010 | - | - | - | - | - | 249.0 |
| P-BRPC-F-1024 | 4097 | - | - | - | - | - | 8.1 |
| P-BRPC-F-16384 | 65537 | - | - | - | - | - | 114.1 |
| P-BRPC-F-8192 | 32769 | - | - | - | - | - | 51.3 |
| P-C-BRPC-F-1024 | 4097 | - | - | - | - | - | 12.2 |
| P-C-BRPC-F-16384 | 65537 | - | - | - | - | - | 121.5 |
| P-C-BRPC-F-8192 | 32769 | - | - | - | - | - | 56.7 |

### S5

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 55 | 35045 | 0 | 13.3 |
| G0+AVG | 4864 | 832 | 128 | 55 | 35066 | 0 | 21.5 |
| G0+SH | 4864 | 832 | 128 | 55 | 35045 | 0 | 39.1 |
| G0+SJ | 4864 | 832 | 128 | 55 | 35048 | 0 | 21.2 |
| GM | 5940 | 832 | 128 | 55 | 35045 | 0 | 14.5 |
| GM+SJ | 5937 | 832 | 128 | 55 | 35047 | 0 | 22.5 |
| G0+SHx4 | 18688 | 832 | 128 | 55 | 35066 | 0 | 53.1 |
| G0+SJx4 | 18688 | 832 | 128 | 55 | 35068 | 0 | 37.1 |
| G0x4 | 18688 | 832 | 128 | 55 | 35066 | 0 | 29.6 |
| GM+SJx4 | 19766 | 832 | 128 | 55 | 35068 | 0 | 37.8 |
| GMx4 | 19753 | 832 | 128 | 55 | 35066 | 0 | 30.4 |

### V5_00

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| G0 | 4864 | 832 | 128 | 59 | 37866 | 1 | 13.2 |
| G0+AVG | 4864 | 832 | 128 | 59 | 37715 | 1 | 29.1 |
| G0+SH | 4864 | 832 | 128 | 59 | 37771 | 1 | 29.0 |
| G0+SJ | 4864 | 832 | 128 | 59 | 37817 | 1 | 25.8 |
| GM | 6357 | 832 | 128 | 59 | 37866 | 1 | 14.8 |
| GM+SJ | 6339 | 832 | 128 | 59 | 37814 | 1 | 27.0 |
| G0+SHx4 | 18688 | 832 | 128 | 59 | 37773 | 1 | 44.7 |
| G0+SJx4 | 18688 | 832 | 128 | 59 | 37790 | 1 | 41.2 |
| G0x4 | 18688 | 832 | 128 | 59 | 37848 | 1 | 29.2 |
| GM+SJx4 | 20146 | 832 | 128 | 59 | 37787 | 1 | 42.7 |
| GMx4 | 20163 | 832 | 128 | 59 | 37848 | 1 | 30.3 |

### V3_55

| arm | forward | jacobian | rows | centres | general | search | ms |
|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 34.4 |
| E+SJ | - | - | - | - | - | - | 34.5 |
| G0 | 4864 | 832 | 128 | 29 | 11221 | 1 | 10.6 |
| G0+SJ | 4864 | 832 | 128 | 27 | 10203 | 1 | 19.5 |
| GM | 6041 | 832 | 128 | 29 | 11221 | 1 | 11.3 |
| GM+SJ | 5999 | 832 | 128 | 27 | 10201 | 1 | 20.5 |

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

## To know

- W5 counts two things that the correction lowers: the error shared by all regimes and, when a regime returns, the 1/G of its own part that b^ holds. Only V5U (no regime returns) and the first visits (F) tell the first from the second, and they too only as far as no segment was closed too early: such a closing archives rows of the running regime.
- The best paper configuration of a cell is chosen after the run, over seven configurations and both readings, in the paper's favour; therefore the interval has to lie below 1 against every one. The full rule (ratio, interval, three quarters of the streams) is asked against the best one only.
- A missed no-harm limit means that no harm is not shown. Harm is said only where the whole interval of a missed ratio lies above 1.
- On the factory's rows the correction is NEGATIVE (pilot, 12 development streams of v5.25, true boundaries, the best case for sharing): nothing is common to the levels, and at levels not seen before the response error with the other levels' rows is 1.01 (R20) and 1.00 (R4) of that from own rows only. A constant offset is there nearly a shift of theta (squared cosine 0.84 to 0.99 at 15 to 30 min).
- The paper's code has no setting that carries a discrepancy over a restart of theta: a restart opens an expert with an empty one. BRPC-F, which has no detector, never drops it: P-BRPC-F-16384 is named beside the best one. The correction given to B-BRPC-F is therefore the only arm in which the paper's method borrows an error from earlier regimes.
- The three configurations with the published 1,024 particles are not to be quoted without the ratio against the best one.
- The main cell has the generator of the pilot: it can confirm the pilot, not widen it. Everything here is synthetic.
