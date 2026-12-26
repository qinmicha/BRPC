# v5.28: static theta with remembered regimes against the paper's code

Commit of the launch a06b6860272e, key 63e312ee66fa. RMSE of theta in minutes against the nominal theta; per run, then the mean. E: mean over the ensembles, then over the streams.
Changed since the launch, not in the key: nothing.

What a gain in reading P means: conditional on these historical rows, on the frozen emulators and on this way of replaying the rows, the filter has a lower mean RMSE of theta than the chosen
configuration of the paper's published code, on groupings of rows and orders of regimes that no study had used, with no change point given. The streams suit it: theta is constant inside a
regime and a level that comes back is exactly the old one. The paper's code runs with its published detector settings, apart from the prior, the noise and C-E's warm-up named in a
configuration; batches of four rows (R4) are outside the design it was published for. R4 and P20 are redraws of the same 1,200 plant rows of mode 1, PAPER is these rows in their order,
MODE0 is mode 0's own rows, no redraw of the 1,200. E was chosen after looking at the 1,200 rows, and the idea came from three R4 redraws of them. An interval is over redraws, not over new
plant data: nothing here is a confirmation on new data. A positive interval of a mean does not say that every stream gains: see the median and the counts.
Only P is about the paper's code. M compares `memory` with `static`, the same filter without memory; N compares it with `free`, v5.22's filter, and R the particles with the grid.

## Readings

| reading | result | numbers |
| --- | --- | --- |
| P, E | CLEARLY BETTER ON ALL 24 (descriptive); THE LAST 12 ALONE: NOT DECIDED | rival chosen on the first 12 and frozen: C-E warm-up 1, adaptive noise |
| P, E, all 24 redraws | CLEARLY BETTER | descriptive, the 12 of the choice are among them, which favours the rival: rival 0.658, memory 0.418; gain 0.240 [0.084, 0.396], median 0.118, 24 of 24 positive, SD 0.370; ensembles on our side 5 of 5 |
| P, E, the last 12 alone | NOT DECIDED | independent of the choice: rival 0.664, memory 0.418; gain 0.246 [-0.026, 0.518], median 0.121, 12 of 12 positive, SD 0.428 |
| M, E, all batches | HELPS | `static` minus `memory` 0.049 [0.041, 0.058], median 0.052, 24 of 24 positive, SD 0.019 |
| M, E, revisits, first two batches | HELPS | `static` minus `memory` 0.163 [0.148, 0.178], median 0.156, 24 of 24 positive, SD 0.036 |
| M, E, first visits, first two batches | LOSS, WITHIN THE TOLERANCE OF 0.15 MIN | loss of `memory` against `static` 0.040 [0.020, 0.061], median 0.011, 21 of 24 positive, SD 0.048 |
| P, A | CLEARLY BETTER | rival chosen on the first 12 and frozen: C-E warm-up 1, adaptive noise |
| P, A, all 24 redraws | CLEARLY BETTER | descriptive, the 12 of the choice are among them, which favours the rival: rival 1.308, memory 0.746; gain 0.562 [0.294, 0.829], median 0.282, 24 of 24 positive, SD 0.634 |
| P, A, the last 12 alone | BETTER | independent of the choice: rival 1.325, memory 0.769; gain 0.555 [0.222, 0.888], median 0.282, 12 of 12 positive, SD 0.524 |
| M, A, all batches | HELPS | `static` minus `memory` 0.041 [0.034, 0.048], median 0.043, 24 of 24 positive, SD 0.017 |
| M, A, revisits, first two batches | HELPS | `static` minus `memory` 0.131 [0.107, 0.154], median 0.125, 24 of 24 positive, SD 0.056 |
| M, A, first visits, first two batches | LOSS, WITHIN THE TOLERANCE OF 0.15 MIN | loss of `memory` against `static` 0.057 [0.020, 0.095], median 0.010, 19 of 24 positive, SD 0.089 |
| N, P20, E | NO HARM WITHIN THE TOLERANCE OF 0.05 MIN | loss against free -0.023 [-0.033, -0.014], median -0.027, 0 of 6 positive, SD 0.009 |
| N, P20, A | HARM NOT EXCLUDED | loss against free -0.009 [-0.070, 0.052], median -0.024, 1 of 6 positive, SD 0.058 |
| N, PAPER, E | NO HARM WITHIN THE TOLERANCE OF 0.05 MIN | loss against free -0.053 [-0.058, -0.048], median -0.054, 0 of 3 positive, SD 0.002 (one physical stream; the spread is particle noise) |
| N, PAPER, A | LOSS, WITHIN THE TOLERANCE OF 0.05 MIN | loss against free 0.023 [0.019, 0.027], median 0.022, 3 of 3 positive, SD 0.002 (one physical stream; the spread is particle noise) |
| beside N: MODE0, E | no reading | known limitation, theta drifts there: loss of memory against free 0.029 [0.026, 0.033], median 0.030, 3 of 3 positive, SD 0.002 (one physical stream; the spread is particle noise) |
| beside N: MODE0, A | no reading | known limitation, theta drifts there: loss of memory against free 0.058 [0.041, 0.075], median 0.058, 3 of 3 positive, SD 0.007 (one physical stream; the spread is particle noise) |
| R, R4, A | AGREE | memory +0.0030, static +0.0009; RMS distance of the trajectories 0.024, 0.025 |
| R, R4, E | AGREE | memory +0.0010, static +0.0009; RMS distance of the trajectories 0.020, 0.024 |
| R, P20, A | AGREE | memory -0.0037, static -0.0032; RMS distance of the trajectories 0.011, 0.011 |
| R, P20, E | AGREE | memory -0.0013, static -0.0014; RMS distance of the trajectories 0.010, 0.010 |
| R, PAPER, A | AGREE | memory -0.0006, static -0.0001; RMS distance of the trajectories 0.009, 0.009 |
| R, PAPER, E | AGREE | memory +0.0011, static +0.0010; RMS distance of the trajectories 0.009, 0.009 |
| R, MODE0, A | AGREE | memory +0.0028, static +0.0008; RMS distance of the trajectories 0.033, 0.034 |
| R, MODE0, E | AGREE | memory -0.0007, static +0.0002; RMS distance of the trajectories 0.021, 0.027 |

Under E, on the 12 redraws after the choice alone, the gain is 0.246 min [-0.026, 0.518]; its interval includes 0: they alone do not show a lead.
So "clearly better" holds on all 24 redraws, which is descriptive, and not on the last 12: it may not be written without saying so.

Under A, on the 12 redraws after the choice alone, the gain is 0.555 min [0.222, 0.888]; its interval excludes 0: the lead is there without the redraws of the choice.

Gain over the frozen rival per ensemble, all redraws: E 52100 0.199; E 52120 0.108; E 52140 0.398; E 52160 0.270; E 52180 0.226.

A lead under A alone, however clear, is no evidence for E. The reading under E is the main one.

M says what the memory adds. If it is UNDECIDED, it is open whether a lead in P comes from the memory or from the constant theta.

## R4, E: the choice of the rival on the first 12 redraws, and every method's lowest there (memory 0.419)

Mean RMSE: C-E warm-up 1, adaptive noise 0.653; C-E prior matched 0.793; C-E warm-up 1, noise 0.10 0.819; C-E prior fixed 0.982; C-E prior 1.762; B-E prior 2.649; B-E prior fixed 2.755; B-E prior matched 2.777; RRA prior fixed 2.803; RRA prior matched 2.882; RRA prior 2.887; RRA published 3.441; C-E published 3.627; B-E published 3.947.

| method | configuration | RMSE | gain of memory |
| --- | --- | --- | --- |
| RRA | prior fixed | 2.803 | 2.385 [2.011, 2.758], median 2.482, 12 of 12 positive, SD 0.587 |
| B-E | prior | 2.649 | 2.231 [1.824, 2.637], median 2.248, 12 of 12 positive, SD 0.640 |
| C-E | warm-up 1, adaptive noise | 0.653 | 0.234 [0.030, 0.438], median 0.110, 12 of 12 positive, SD 0.321 |

## R4, A: the choice of the rival on the first 12 redraws, and every method's lowest there (memory 0.723)

Mean RMSE: C-E warm-up 1, adaptive noise 1.291; C-E warm-up 1, noise 0.10 1.426; C-E prior matched 1.700; C-E prior fixed 2.113; B-E prior matched 2.862; B-E prior fixed 3.036; RRA prior fixed 3.061; RRA prior matched 3.117; B-E prior 3.260; RRA prior 3.318; C-E prior 3.506; RRA published 3.615; B-E published 4.169; C-E published 4.287.

| method | configuration | RMSE | gain of memory |
| --- | --- | --- | --- |
| RRA | prior fixed | 3.061 | 2.338 [1.910, 2.765], median 2.200, 12 of 12 positive, SD 0.673 |
| B-E | prior matched | 2.862 | 2.139 [1.813, 2.464], median 2.114, 12 of 12 positive, SD 0.512 |
| C-E | warm-up 1, adaptive noise | 1.291 | 0.568 [0.090, 1.046], median 0.319, 12 of 12 positive, SD 0.752 |

## R4, A, all 24 streams

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.746 | 0.866 | 1.028 | 0.708 | 1.122 |
| static | 0.788 | 0.997 | 0.971 | 0.739 | 1.176 |
| free | 0.838 | 1.164 | 1.121 | 0.757 | 1.305 |
| free-q | 0.806 | 1.069 | 1.068 | 0.741 | 1.216 |
| memory grid | 0.743 | 0.861 | 1.028 | 0.705 | 1.120 |
| static grid | 0.787 | 0.996 | 0.974 | 0.738 | 1.175 |
| free grid | 0.834 | 1.164 | 1.119 | 0.752 | 1.302 |
| free-q grid | 0.802 | 1.066 | 1.064 | 0.737 | 1.214 |
| C-E warm-up 1, adaptive noise | 1.308 | 2.357 | 1.524 | 0.961 | 1.942 |

## R4, A, the first 12 streams, where every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.723 | 0.818 | 0.993 | 0.692 | 1.108 |
| static | 0.762 | 0.942 | 0.942 | 0.721 | 1.150 |
| free | 0.825 | 1.140 | 1.117 | 0.746 | 1.298 |
| free-q | 0.781 | 1.002 | 1.056 | 0.725 | 1.185 |
| memory grid | 0.720 | 0.811 | 0.990 | 0.689 | 1.103 |
| static grid | 0.761 | 0.940 | 0.947 | 0.720 | 1.152 |
| free grid | 0.822 | 1.139 | 1.114 | 0.742 | 1.296 |
| free-q grid | 0.778 | 1.001 | 1.050 | 0.721 | 1.181 |
| C-E warm-up 1, adaptive noise | 1.291 | 2.329 | 1.384 | 0.974 | 2.249 |
| C-E warm-up 1, noise 0.10 | 1.426 | 3.088 | 1.354 | 0.848 | 2.246 |
| C-E prior matched | 1.700 | 2.983 | 1.732 | 1.327 | 2.684 |
| C-E prior fixed | 2.113 | 4.261 | 2.406 | 1.399 | 3.769 |
| B-E prior matched | 2.862 | 7.196 | 5.089 | 0.766 | 3.484 |
| B-E prior fixed | 3.036 | 7.714 | 4.865 | 0.848 | 3.711 |
| RRA prior fixed | 3.061 | 7.509 | 5.813 | 0.935 | 4.550 |
| RRA prior matched | 3.117 | 7.308 | 6.584 | 1.125 | 4.291 |
| B-E prior | 3.260 | 8.180 | 6.270 | 0.845 | 4.755 |
| RRA prior | 3.318 | 8.038 | 6.307 | 1.273 | 4.532 |
| C-E prior | 3.506 | 6.888 | 4.839 | 2.337 | 4.538 |
| RRA published | 3.615 | 8.092 | 8.151 | 1.583 | 5.548 |
| B-E published | 4.169 | 8.574 | 7.018 | 2.716 | 7.603 |
| C-E published | 4.287 | 8.068 | 5.918 | 3.165 | 7.161 |

| stream | memory | static | free | free-q | C-E warm-up 1, adaptive noise |
| --- | --- | --- | --- | --- | --- |
| R4_s4100_k4100 | 0.752 | 0.799 | 0.876 | 0.828 | 0.801 |
| R4_s4101_k4101 | 0.710 | 0.751 | 0.778 | 0.761 | 2.061 |
| R4_s4102_k4102 | 0.696 | 0.751 | 0.797 | 0.768 | 1.545 |
| R4_s4103_k4103 | 0.821 | 0.839 | 0.846 | 0.840 | 0.851 |
| R4_s4104_k4104 | 0.729 | 0.754 | 0.789 | 0.748 | 0.767 |
| R4_s4105_k4105 | 0.690 | 0.718 | 0.782 | 0.756 | 1.286 |
| R4_s4106_k4106 | 0.688 | 0.757 | 0.842 | 0.736 | 0.737 |
| R4_s4107_k4107 | 0.692 | 0.766 | 0.837 | 0.846 | 1.164 |
| R4_s4108_k4108 | 0.663 | 0.701 | 0.719 | 0.716 | 3.238 |
| R4_s4109_k4109 | 0.729 | 0.772 | 1.008 | 0.778 | 0.897 |
| R4_s4110_k4110 | 0.722 | 0.746 | 0.794 | 0.798 | 0.817 |
| R4_s4111_k4111 | 0.786 | 0.795 | 0.837 | 0.800 | 1.332 |
| R4_s4112_k4112 | 0.743 | 0.759 | 0.793 | 0.771 | 0.878 |
| R4_s4113_k4113 | 0.738 | 0.793 | 0.818 | 0.813 | 1.515 |
| R4_s4114_k4114 | 0.759 | 0.813 | 0.842 | 0.848 | 0.807 |
| R4_s4115_k4115 | 0.790 | 0.811 | 0.817 | 0.808 | 2.049 |
| R4_s4116_k4116 | 0.719 | 0.763 | 0.799 | 0.772 | 1.660 |
| R4_s4117_k4117 | 0.676 | 0.715 | 0.782 | 0.734 | 0.777 |
| R4_s4118_k4118 | 0.820 | 0.874 | 0.948 | 0.932 | 1.094 |
| R4_s4119_k4119 | 1.078 | 1.112 | 1.142 | 1.112 | 1.333 |
| R4_s4120_k4120 | 0.807 | 0.852 | 0.898 | 0.868 | 0.882 |
| R4_s4121_k4121 | 0.702 | 0.755 | 0.792 | 0.769 | 2.300 |
| R4_s4122_k4122 | 0.692 | 0.752 | 0.775 | 0.745 | 0.981 |
| R4_s4123_k4123 | 0.709 | 0.752 | 0.790 | 0.793 | 1.619 |

## R4, E, all 24 streams

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.418 | 0.479 | 0.682 | 0.384 | 0.455 |
| static | 0.468 | 0.641 | 0.642 | 0.417 | 0.559 |
| free | 0.562 | 0.845 | 0.831 | 0.477 | 0.836 |
| free-q | 0.489 | 0.710 | 0.743 | 0.420 | 0.608 |
| memory grid | 0.417 | 0.479 | 0.678 | 0.383 | 0.455 |
| static grid | 0.467 | 0.642 | 0.638 | 0.416 | 0.559 |
| free grid | 0.560 | 0.845 | 0.832 | 0.475 | 0.834 |
| free-q grid | 0.488 | 0.710 | 0.742 | 0.418 | 0.608 |
| C-E warm-up 1, adaptive noise | 0.658 | 1.207 | 0.642 | 0.453 | 0.710 |

## R4, E, the first 12 streams, where every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.419 | 0.469 | 0.737 | 0.380 | 0.455 |
| static | 0.462 | 0.623 | 0.686 | 0.410 | 0.550 |
| free | 0.560 | 0.803 | 0.882 | 0.478 | 0.832 |
| free-q | 0.482 | 0.669 | 0.788 | 0.415 | 0.593 |
| memory grid | 0.417 | 0.468 | 0.735 | 0.379 | 0.455 |
| static grid | 0.463 | 0.624 | 0.685 | 0.411 | 0.553 |
| free grid | 0.559 | 0.805 | 0.886 | 0.476 | 0.830 |
| free-q grid | 0.481 | 0.671 | 0.785 | 0.415 | 0.594 |
| C-E warm-up 1, adaptive noise | 0.653 | 1.201 | 0.749 | 0.427 | 0.881 |
| C-E prior matched | 0.793 | 1.276 | 1.003 | 0.609 | 0.975 |
| C-E warm-up 1, noise 0.10 | 0.819 | 1.362 | 1.521 | 0.488 | 1.011 |
| C-E prior fixed | 0.982 | 1.563 | 1.872 | 0.637 | 1.023 |
| C-E prior | 1.762 | 3.318 | 2.396 | 1.178 | 2.276 |
| B-E prior | 2.649 | 6.629 | 4.878 | 0.542 | 3.332 |
| B-E prior fixed | 2.755 | 6.960 | 5.138 | 0.495 | 3.771 |
| B-E prior matched | 2.777 | 6.907 | 5.667 | 0.579 | 3.825 |
| RRA prior fixed | 2.803 | 7.126 | 4.767 | 0.591 | 3.745 |
| RRA prior matched | 2.882 | 7.198 | 5.452 | 0.666 | 3.777 |
| RRA prior | 2.887 | 7.317 | 5.013 | 0.630 | 3.588 |
| RRA published | 3.441 | 8.296 | 6.623 | 1.228 | 5.589 |
| C-E published | 3.627 | 6.056 | 4.623 | 2.991 | 6.736 |
| B-E published | 3.947 | 7.781 | 7.191 | 2.600 | 7.472 |

| stream | memory | static | free | free-q | C-E warm-up 1, adaptive noise |
| --- | --- | --- | --- | --- | --- |
| R4_s4100_k4100 | 0.443 | 0.538 | 0.626 | 0.564 | 0.528 |
| R4_s4101_k4101 | 0.374 | 0.412 | 0.497 | 0.416 | 0.437 |
| R4_s4102_k4102 | 0.373 | 0.426 | 0.520 | 0.450 | 0.459 |
| R4_s4103_k4103 | 0.406 | 0.462 | 0.507 | 0.462 | 0.540 |
| R4_s4104_k4104 | 0.493 | 0.498 | 0.559 | 0.513 | 0.562 |
| R4_s4105_k4105 | 0.408 | 0.459 | 0.561 | 0.484 | 1.240 |
| R4_s4106_k4106 | 0.508 | 0.519 | 0.642 | 0.553 | 0.550 |
| R4_s4107_k4107 | 0.409 | 0.468 | 0.545 | 0.480 | 0.559 |
| R4_s4108_k4108 | 0.402 | 0.439 | 0.539 | 0.471 | 1.388 |
| R4_s4109_k4109 | 0.416 | 0.449 | 0.670 | 0.455 | 0.619 |
| R4_s4110_k4110 | 0.403 | 0.444 | 0.523 | 0.481 | 0.427 |
| R4_s4111_k4111 | 0.388 | 0.431 | 0.533 | 0.449 | 0.521 |
| R4_s4112_k4112 | 0.444 | 0.497 | 0.588 | 0.518 | 0.608 |
| R4_s4113_k4113 | 0.419 | 0.478 | 0.550 | 0.485 | 0.450 |
| R4_s4114_k4114 | 0.484 | 0.540 | 0.542 | 0.554 | 0.491 |
| R4_s4115_k4115 | 0.371 | 0.422 | 0.509 | 0.443 | 0.400 |
| R4_s4116_k4116 | 0.390 | 0.442 | 0.545 | 0.465 | 0.854 |
| R4_s4117_k4117 | 0.370 | 0.416 | 0.538 | 0.446 | 0.394 |
| R4_s4118_k4118 | 0.395 | 0.452 | 0.585 | 0.503 | 0.647 |
| R4_s4119_k4119 | 0.496 | 0.579 | 0.689 | 0.625 | 0.598 |
| R4_s4120_k4120 | 0.392 | 0.432 | 0.554 | 0.458 | 0.412 |
| R4_s4121_k4121 | 0.403 | 0.441 | 0.538 | 0.460 | 1.943 |
| R4_s4122_k4122 | 0.400 | 0.474 | 0.534 | 0.477 | 0.582 |
| R4_s4123_k4123 | 0.446 | 0.499 | 0.583 | 0.520 | 0.586 |

## P20, A

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.621 | - | 0.588 | 0.618 | 1.042 |
| static | 0.625 | - | 0.588 | 0.622 | 1.044 |
| free | 0.630 | - | 0.594 | 0.629 | 1.043 |
| free-q | 0.627 | - | 0.592 | 0.625 | 1.043 |
| memory grid | 0.625 | - | 0.589 | 0.622 | 1.043 |
| static grid | 0.628 | - | 0.589 | 0.625 | 1.043 |
| free grid | 0.630 | - | 0.593 | 0.629 | 1.041 |
| free-q grid | 0.627 | - | 0.593 | 0.624 | 1.043 |

## P20, E

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.348 | - | 0.203 | 0.330 | 0.251 |
| static | 0.348 | - | 0.203 | 0.330 | 0.251 |
| free | 0.372 | - | 0.220 | 0.358 | 0.400 |
| free-q | 0.350 | - | 0.205 | 0.328 | 0.261 |
| memory grid | 0.350 | - | 0.203 | 0.331 | 0.251 |
| static grid | 0.350 | - | 0.203 | 0.331 | 0.251 |
| free grid | 0.373 | - | 0.220 | 0.360 | 0.398 |
| free-q grid | 0.351 | - | 0.205 | 0.329 | 0.259 |

## PAPER, A: rivals from v5.22's records

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.718 | - | 0.571 | 0.630 | 1.037 |
| static | 0.718 | - | 0.571 | 0.630 | 1.036 |
| free | 0.695 | - | 0.588 | 0.597 | 1.049 |
| free-q | 0.693 | - | 0.580 | 0.599 | 1.044 |
| memory grid | 0.718 | - | 0.576 | 0.631 | 1.044 |
| static grid | 0.718 | - | 0.577 | 0.631 | 1.044 |
| free grid | 0.695 | - | 0.591 | 0.595 | 1.043 |
| free-q grid | 0.692 | - | 0.579 | 0.598 | 1.044 |
| RRA prior matched | 0.799 | - | 1.141 | 0.589 | 1.301 |
| B-E prior matched | 0.810 | - | 1.161 | 0.595 | 1.223 |
| RRA prior | 0.836 | - | 1.195 | 0.620 | 1.290 |
| RRA prior fixed | 0.875 | - | 1.404 | 0.605 | 1.224 |
| C-E prior matched | 0.876 | - | 1.436 | 0.596 | 1.697 |
| C-E prior | 0.897 | - | 1.450 | 0.618 | 1.339 |
| C-E published | 0.928 | - | 1.712 | 0.620 | 1.395 |
| B-E prior fixed | 0.929 | - | 1.563 | 0.620 | 1.424 |
| B-E prior | 0.938 | - | 1.566 | 0.635 | 1.202 |
| B-E published | 0.971 | - | 1.798 | 0.647 | 1.408 |
| C-E prior fixed | 0.978 | - | 1.753 | 0.617 | 1.618 |
| RRA published | 1.498 | - | 2.821 | 1.027 | 3.156 |

## PAPER, E: rivals from v5.22's records

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.326 | - | 0.209 | 0.319 | 0.254 |
| static | 0.326 | - | 0.209 | 0.319 | 0.254 |
| free | 0.379 | - | 0.226 | 0.385 | 0.403 |
| free-q | 0.335 | - | 0.210 | 0.332 | 0.261 |
| memory grid | 0.325 | - | 0.212 | 0.319 | 0.256 |
| static grid | 0.325 | - | 0.211 | 0.319 | 0.256 |
| free grid | 0.378 | - | 0.225 | 0.385 | 0.399 |
| free-q grid | 0.337 | - | 0.213 | 0.334 | 0.266 |
| RRA prior matched | 0.502 | - | 0.775 | 0.392 | 0.592 |
| RRA prior fixed | 0.513 | - | 0.792 | 0.391 | 0.627 |
| B-E prior fixed | 0.519 | - | 0.837 | 0.396 | 0.575 |
| B-E prior matched | 0.520 | - | 0.821 | 0.396 | 0.632 |
| C-E prior fixed | 0.633 | - | 1.221 | 0.409 | 0.960 |
| C-E prior matched | 0.633 | - | 1.221 | 0.409 | 0.960 |
| B-E prior | 0.642 | - | 0.947 | 0.538 | 0.739 |
| C-E prior | 0.657 | - | 1.090 | 0.516 | 0.860 |
| RRA prior | 0.720 | - | 1.169 | 0.536 | 0.753 |
| C-E published | 0.813 | - | 1.624 | 0.509 | 0.885 |
| B-E published | 1.200 | - | 2.060 | 0.906 | 1.977 |
| RRA published | 1.263 | - | 2.581 | 0.747 | 2.250 |

## MODE0, A: drift, a known limitation (theta constant inside a regime does not suit it); enters no reading

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.937 | - | - | - | - |
| static | 0.898 | - | - | - | - |
| free | 0.879 | - | - | - | - |
| free-q | 0.769 | - | - | - | - |
| memory grid | 0.934 | - | - | - | - |
| static grid | 0.898 | - | - | - | - |
| free grid | 0.872 | - | - | - | - |
| free-q grid | 0.769 | - | - | - | - |
| RRA published | 0.783 | - | - | - | - |
| RRA prior | 0.785 | - | - | - | - |
| B-E prior | 0.795 | - | - | - | - |
| B-E published | 0.798 | - | - | - | - |
| C-E prior | 0.808 | - | - | - | - |
| C-E published | 0.816 | - | - | - | - |

## MODE0, E: drift, a known limitation (theta constant inside a regime does not suit it); enters no reading

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| memory | 0.775 | - | - | - | - |
| static | 0.765 | - | - | - | - |
| free | 0.746 | - | - | - | - |
| free-q | 0.595 | - | - | - | - |
| memory grid | 0.776 | - | - | - | - |
| static grid | 0.764 | - | - | - | - |
| free grid | 0.745 | - | - | - | - |
| free-q grid | 0.592 | - | - | - | - |
| RRA published | 0.670 | - | - | - | - |
| B-E prior | 0.680 | - | - | - | - |
| RRA prior | 0.687 | - | - | - | - |
| B-E published | 0.688 | - | - | - | - |
| C-E prior | 0.711 | - | - | - | - |
| C-E published | 0.714 | - | - | - | - |

## Checks and cost

Values of free and free-q equal to v5.22's records of the same runs (PAPER and MODE0, in development the old redraws too): 8640. Redraws that differ from each other and from v5.22's: 30. The choice of the rival, made again from its records, is the one the runs were made with.

| kind | regimes per run | stored per run | clouds at the end |
| --- | --- | --- | --- |
| R4 | 24.0 | 24.0 | 6.1 |
| P20 | 6.0 | 5.0 | 5.0 |
| PAPER | 6.0 | 5.7 | 5.0 |
| MODE0 | 0.0 | 6.0 | 2.0 |

| kind | emulator | arm or method | seconds per run |
| --- | --- | --- | --- |
| MODE0 | A | free | 0.7 |
| MODE0 | A | free-q | 2.2 |
| MODE0 | A | memory | 3.9 |
| MODE0 | A | static | 3.1 |
| MODE0 | E | free | 6.7 |
| MODE0 | E | free-q | 20.0 |
| MODE0 | E | memory | 33.9 |
| MODE0 | E | static | 28.6 |
| P20 | A | free | 0.7 |
| P20 | A | free-q | 2.2 |
| P20 | A | memory | 4.2 |
| P20 | A | static | 3.0 |
| P20 | E | free | 6.6 |
| P20 | E | free-q | 19.9 |
| P20 | E | memory | 34.6 |
| P20 | E | static | 26.3 |
| PAPER | A | free | 0.7 |
| PAPER | A | free-q | 2.1 |
| PAPER | A | memory | 4.2 |
| PAPER | A | static | 3.0 |
| PAPER | E | free | 5.9 |
| PAPER | E | free-q | 17.9 |
| PAPER | E | memory | 31.0 |
| PAPER | E | static | 23.6 |
| R4 | A | B-E | 31.1 |
| R4 | A | C-E | 5.9 |
| R4 | A | RRA | 139.2 |
| R4 | A | free | 0.8 |
| R4 | A | free-q | 2.5 |
| R4 | A | memory | 10.5 |
| R4 | A | static | 3.2 |
| R4 | E | B-E | 63.8 |
| R4 | E | C-E | 12.5 |
| R4 | E | RRA | 199.6 |
| R4 | E | free | 7.2 |
| R4 | E | free-q | 21.7 |
| R4 | E | memory | 49.4 |
| R4 | E | static | 27.9 |
