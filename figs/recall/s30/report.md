# v5.30: one particle filter for constant and for drifting theta

Commit of the launch b5feecf7dba1, key 97e7072df5c8. RMSE of theta in minutes against the mean theta of a batch's rows; per run, then the mean. E: mean over the ensembles, then over the streams.
Changed since the launch, not in the key: nothing.

All streams are new orders of the same 2,400 plant rows (modes 0 and 1), seen in many studies: this is about other orders, not about new plant data, and it is no confirmation. An interval is over orders;
every SWING redraw holds the same 1,200 rows, so an error of the emulator at low theta is in all of them. SWING's paths are smooth and, when a cycle is not complete, bent sines. E was chosen after
looking at these rows. The hazard and the scales are learned by plug-in counts, not by an exact Bayesian model. K, F and N are tolerances: no loss within one does not say "better".
MODE0 and PAPER were seen before, with `learn` too: they enter no reading. The paper's code runs with its published detector settings, apart from the prior, the noise and C-E's warm-up named in a
configuration; batches of four rows (R4) are outside the design it was published for. No rival runs on MIX and P20: nothing is said there about the paper.

## Answer, under E

**YES: one filter, with nothing set per data set, kept up with `memory` where theta is constant and returns and with `free-q` where it drifts, within the tolerances, and was better than `memory` there.** Beside it, against the paper's code under drift (P, last 12 redraws of SWING, E): UNDECIDED, gain 0.174 [-0.016, 0.364], median 0.045, 11 of 12 positive, SD 0.299; on all 24, the choice among them: CLEARLY BETTER, gain 0.119 [0.022, 0.216], median 0.045, 20 of 24 positive, SD 0.230; what borrowing closed regimes adds (H, R4, E): BETTER, gain 0.046 [0.040, 0.052], median 0.042, 24 of 24 positive, SD 0.015.

## Readings

| reading | result | numbers |
| --- | --- | --- |
| K, E (R4) | NO LOSS WITHIN THE TOLERANCE | tolerance 0.02 min; loss of learn against memory 0.002 [-0.002, 0.007], median 0.006, 17 of 24 positive, SD 0.011 |
| F, E (SWING) | NO LOSS WITHIN THE TOLERANCE | tolerance 0.05 min; loss of learn against free-q 0.010 [-0.006, 0.026], median 0.014, 18 of 24 positive, SD 0.038 |
| G, E (SWING) | CLEARLY BETTER | memory 0.822, learn 0.613; gain of learn 0.209 [0.182, 0.237], median 0.192, 24 of 24 positive, SD 0.065; ensembles on our side 5 of 5 |
| P, E, SWING, the last 12 | UNDECIDED | MAIN reading of P under drift, independent of the choice: B-E prior 0.789, learn 0.615; gain of learn 0.174 [-0.016, 0.364], median 0.045, 11 of 12 positive, SD 0.299; ensembles on our side 5 of 5 |
| P, E, SWING, all 24 | descriptive: CLEARLY BETTER | the redraws of the choice are among them, which favours the rival: B-E prior 0.732, learn 0.613; gain of learn 0.119 [0.022, 0.216], median 0.045, 20 of 24 positive, SD 0.230; ensembles on our side 5 of 5 |
| P, E, R4 | CLEARLY BETTER | rival frozen in v5.28, nothing chosen here: C-E warm-up 1, adaptive noise 0.667, learn 0.407; gain of learn 0.260 [0.101, 0.419], median 0.079, 24 of 24 positive, SD 0.376; ensembles on our side 5 of 5 |
| H, E (R4), what borrowing adds | BETTER | learn m=0 0.453, learn 0.407; gain of learn 0.046 [0.040, 0.052], median 0.042, 24 of 24 positive, SD 0.015; ensembles on our side 5 of 5 |
| beside H, E: first two batches of returns | no word | 0.147 [0.133, 0.162], median 0.140, 24 of 24 positive, SD 0.035 |
| beside H, E: first two batches of first visits | no word | -0.022 [-0.041, -0.004], median -0.003, 5 of 24 positive, SD 0.043 |
| beside H, E: MIX, learn m=0 minus learn | no word | all batches 0.004 [-0.011, 0.020], median 0.011, 8 of 12 positive, SD 0.024; returns 0.055 [0.012, 0.098], median 0.072, 10 of 12 positive, SD 0.068; first visits -0.022 [-0.048, 0.003], median -0.014, 3 of 12 positive, SD 0.040 |
| beside H, E: MIX, memory minus learn | no word | all batches 0.037 [0.028, 0.045], median 0.039, 12 of 12 positive, SD 0.013; returns 0.020 [-0.060, 0.100], median 0.053, 9 of 12 positive, SD 0.126; first visits 0.010 [-0.036, 0.056], median -0.005, 4 of 12 positive, SD 0.073 |
| beside H, E: MIX, free-q minus learn | no word | all batches 0.011 [-0.008, 0.030], median 0.010, 7 of 12 positive, SD 0.030; returns 0.099 [0.014, 0.185], median 0.123, 10 of 12 positive, SD 0.134; first visits 0.053 [0.006, 0.101], median 0.027, 9 of 12 positive, SD 0.075 |
| N, E (P20), beside the answer | NO LOSS WITHIN THE TOLERANCE | tolerance 0.05 min; loss of learn against memory 0.001 [-0.008, 0.010], median 0.001, 3 of 6 positive, SD 0.008 |
| K, A (R4) | NO LOSS WITHIN THE TOLERANCE | tolerance 0.02 min; loss of learn against memory 0.004 [-0.007, 0.015], median 0.010, 13 of 24 positive, SD 0.026 |
| F, A (SWING) | NO LOSS WITHIN THE TOLERANCE | tolerance 0.05 min; loss of learn against free-q -0.009 [-0.021, 0.003], median -0.004, 7 of 24 positive, SD 0.028 |
| G, A (SWING) | CLEARLY BETTER | memory 0.926, learn 0.791; gain of learn 0.134 [0.105, 0.164], median 0.139, 24 of 24 positive, SD 0.070 |
| P, A, SWING, the last 12 | UNDECIDED | MAIN reading of P under drift, independent of the choice: B-E prior fixed 0.842, learn 0.791; gain of learn 0.051 [-0.047, 0.149], median 0.007, 6 of 12 positive, SD 0.155 |
| P, A, SWING, all 24 | descriptive: CLEARLY BETTER | the redraws of the choice are among them, which favours the rival: B-E prior fixed 0.847, learn 0.791; gain of learn 0.055 [0.001, 0.110], median 0.013, 14 of 24 positive, SD 0.129 |
| P, A, R4 | CLEARLY BETTER | rival frozen in v5.28, nothing chosen here: C-E warm-up 1, adaptive noise 1.326, learn 0.747; gain of learn 0.579 [0.287, 0.871], median 0.186, 23 of 24 positive, SD 0.692 |
| H, A (R4), what borrowing adds | BETTER | learn m=0 0.788, learn 0.747; gain of learn 0.041 [0.036, 0.047], median 0.039, 24 of 24 positive, SD 0.014 |
| beside H, A: first two batches of returns | no word | 0.133 [0.118, 0.147], median 0.132, 24 of 24 positive, SD 0.035 |
| beside H, A: first two batches of first visits | no word | -0.018 [-0.039, 0.003], median -0.004, 9 of 24 positive, SD 0.049 |
| beside H, A: MIX, learn m=0 minus learn | no word | all batches 0.027 [0.016, 0.038], median 0.026, 12 of 12 positive, SD 0.017; returns 0.098 [0.030, 0.166], median 0.093, 10 of 12 positive, SD 0.107; first visits -0.032 [-0.072, 0.007], median -0.012, 3 of 12 positive, SD 0.062 |
| beside H, A: MIX, memory minus learn | no word | all batches 0.015 [-0.010, 0.041], median 0.020, 9 of 12 positive, SD 0.041; returns -0.025 [-0.113, 0.063], median 0.019, 7 of 12 positive, SD 0.139; first visits -0.048 [-0.120, 0.023], median -0.033, 4 of 12 positive, SD 0.113 |
| beside H, A: MIX, free-q minus learn | no word | all batches 0.015 [-0.010, 0.041], median 0.027, 8 of 12 positive, SD 0.040; returns 0.105 [0.013, 0.198], median 0.099, 9 of 12 positive, SD 0.146; first visits 0.031 [-0.060, 0.121], median 0.009, 6 of 12 positive, SD 0.143 |
| N, A (P20), beside the answer | NO LOSS WITHIN THE TOLERANCE | tolerance 0.05 min; loss of learn against memory 0.009 [-0.024, 0.041], median 0.013, 4 of 6 positive, SD 0.031 |
| R for K, R4, A | AGREE | particles minus grid: learn -0.0003, memory -0.0002, learn minus memory -0.0001 |
| R for P, R4, A | AGREE | particles minus grid: learn -0.0003 |
| R for H, R4, A | AGREE | particles minus grid: learn m=0 +0.0017, learn -0.0003, learn m=0 minus learn +0.0020 |
| R for K, R4, E | AGREE | particles minus grid: learn +0.0011, memory +0.0014, learn minus memory -0.0003 |
| R for P, R4, E | AGREE | particles minus grid: learn +0.0011 |
| R for H, R4, E | AGREE | particles minus grid: learn m=0 +0.0018, learn +0.0011, learn m=0 minus learn +0.0007 |
| R for F, SWING, A | AGREE | particles minus grid: learn -0.0018, free-q -0.0014, learn minus free-q -0.0003 |
| R for G, SWING, A | AGREE | particles minus grid: memory +0.0023, learn -0.0018, memory minus learn +0.0040 |
| R for P, the last 12, SWING, A | AGREE | particles minus grid: learn -0.0023 |
| R for P, all 24, SWING, A | AGREE | particles minus grid: learn -0.0018 |
| R for F, SWING, E | AGREE | particles minus grid: learn +0.0013, free-q +0.0012, learn minus free-q +0.0001 |
| R for G, SWING, E | AGREE | particles minus grid: memory +0.0003, learn +0.0013, memory minus learn -0.0010 |
| R for P, the last 12, SWING, E | AGREE | particles minus grid: learn +0.0001 |
| R for P, all 24, SWING, E | AGREE | particles minus grid: learn +0.0013 |
| R for N, P20, A | AGREE | particles minus grid: learn +0.0017, memory +0.0025, learn minus memory -0.0008 |
| R for N, P20, E | AGREE | particles minus grid: learn +0.0023, memory +0.0016, learn minus memory +0.0006 |

K on R4 per ensemble: E 52100 0.003; E 52120 0.001; E 52140 0.005; E 52160 0.002; E 52180 0.001.
F on SWING per ensemble: E 52100 0.005; E 52120 0.023; E 52140 0.010; E 52160 0.006; E 52180 0.006.
G on SWING per ensemble: E 52100 0.198; E 52120 0.249; E 52140 0.211; E 52160 0.173; E 52180 0.215.
P on SWING per ensemble: E 52100 0.118; E 52120 0.304; E 52140 0.104; E 52160 0.127; E 52180 0.216.
P on R4 per ensemble: E 52100 0.257; E 52120 0.229; E 52140 0.349; E 52160 0.250; E 52180 0.215.
H on R4 per ensemble: E 52100 0.028; E 52120 0.055; E 52140 0.064; E 52160 0.057; E 52180 0.026.

A lead under A alone, however clear, is no evidence for E. The reading under E is the main one.

## What `learn` learned and stored

| kind | emulators | constant regimes per run | changes recorded, particles | changes recorded, grid | runs in which these differ | regimes stored | clouds at the end | last hazard | last prior weight of q = 0 | posterior mass of q > 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PAPER | E | 6.0 | 5.0 | 5.0 | 0 of 15 | 5.0 | 5.0 | 0.077 | 0.63 | 0.40 |
| PAPER | A | 6.0 | 5.0 | 5.0 | 0 of 3 | 5.0 | 5.0 | 0.077 | 0.63 | 0.41 |
| P20 | E | 6.0 | 5.0 | 5.0 | 0 of 30 | 5.0 | 5.0 | 0.077 | 0.72 | 0.30 |
| P20 | A | 6.0 | 5.0 | 5.0 | 0 of 6 | 5.0 | 5.0 | 0.077 | 0.67 | 0.36 |
| MODE0 | E | 0.0 | 0.2 | 0.0 | 2 of 15 | 0.2 | 0.2 | 0.015 | 0.46 | 0.97 |
| MODE0 | A | 0.0 | 0.0 | 0.0 | 0 of 3 | 0.0 | 0.0 | 0.013 | 0.50 | 0.97 |
| SWING | E | 0.0 | 1.5 | 1.1 | 49 of 120 | 1.2 | 0.9 | 0.032 | 0.36 | 0.93 |
| SWING | A | 0.0 | 1.1 | 1.0 | 10 of 24 | 0.9 | 0.8 | 0.027 | 0.39 | 0.93 |
| MIX | E | 8.0 | 14.8 | 14.6 | 34 of 60 | 14.0 | 5.5 | 0.075 | 0.49 | 0.51 |
| MIX | A | 8.0 | 15.1 | 14.8 | 6 of 12 | 14.2 | 5.8 | 0.077 | 0.45 | 0.57 |
| R4 | E | 24.0 | 23.4 | 23.4 | 19 of 120 | 23.2 | 6.1 | 0.080 | 0.75 | 0.27 |
| R4 | A | 24.0 | 24.3 | 24.0 | 9 of 24 | 23.5 | 6.3 | 0.083 | 0.68 | 0.34 |

Under slow drift a recorded change is a knife-edge: it needs more than half of the mass on later births, and a small difference between particles and grid can decide it; n_t and the counts feed on it, so the two can part from there on.

Runs under drift in which `learn` stored no regime at all: MODE0, E: 13 of 15 runs; MODE0, A: 3 of 3 runs; SWING, E: 48 of 120 runs; SWING, A: 12 of 24 runs. A win under drift without stored clouds is no evidence for borrowing: there `learn` and `learn m=0` are the same filter.

## R4, A

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.747 | 0.824 | 0.926 | 0.721 | 1.128 |
| learn m=0 | 0.788 | 0.956 | 0.908 | 0.749 | 1.189 |
| memory | 0.743 | 0.830 | 0.928 | 0.714 | 1.117 |
| free-q | 0.800 | 1.042 | 0.945 | 0.743 | 1.227 |
| learn grid | 0.747 | 0.827 | 0.929 | 0.720 | 1.127 |
| learn m=0 grid | 0.786 | 0.956 | 0.909 | 0.747 | 1.184 |
| memory grid | 0.743 | 0.833 | 0.928 | 0.714 | 1.120 |
| free-q grid | 0.800 | 1.040 | 0.945 | 0.744 | 1.226 |
| C-E warm-up 1, adaptive noise | 1.326 | 2.165 | 2.143 | 0.854 | 2.297 |

| stream | learn | learn m=0 | memory | free-q | C-E warm-up 1, adaptive noise |
| --- | --- | --- | --- | --- | --- |
| R4_s4500_k4500 | 0.757 | 0.831 | 0.786 | 0.841 | 0.865 |
| R4_s4501_k4501 | 0.825 | 0.859 | 0.847 | 0.866 | 1.001 |
| R4_s4502_k4502 | 0.747 | 0.768 | 0.715 | 0.770 | 0.745 |
| R4_s4503_k4503 | 0.807 | 0.841 | 0.824 | 0.885 | 0.938 |
| R4_s4504_k4504 | 0.714 | 0.762 | 0.677 | 0.754 | 0.762 |
| R4_s4505_k4505 | 0.777 | 0.816 | 0.786 | 0.812 | 2.583 |
| R4_s4506_k4506 | 0.705 | 0.744 | 0.677 | 0.712 | 1.022 |
| R4_s4507_k4507 | 0.862 | 0.898 | 0.890 | 0.949 | 1.758 |
| R4_s4508_k4508 | 0.732 | 0.745 | 0.689 | 0.756 | 3.258 |
| R4_s4509_k4509 | 0.736 | 0.801 | 0.746 | 0.897 | 0.831 |
| R4_s4510_k4510 | 0.691 | 0.734 | 0.681 | 0.727 | 0.865 |
| R4_s4511_k4511 | 0.757 | 0.804 | 0.765 | 0.822 | 2.225 |
| R4_s4512_k4512 | 0.706 | 0.731 | 0.680 | 0.759 | 1.168 |
| R4_s4513_k4513 | 0.767 | 0.799 | 0.749 | 0.824 | 0.879 |
| R4_s4514_k4514 | 0.718 | 0.771 | 0.708 | 0.794 | 1.813 |
| R4_s4515_k4515 | 0.756 | 0.811 | 0.734 | 0.800 | 1.199 |
| R4_s4516_k4516 | 0.721 | 0.771 | 0.696 | 0.753 | 0.916 |
| R4_s4517_k4517 | 0.716 | 0.750 | 0.734 | 0.739 | 2.304 |
| R4_s4518_k4518 | 0.651 | 0.699 | 0.623 | 0.687 | 1.409 |
| R4_s4519_k4519 | 0.802 | 0.841 | 0.809 | 0.868 | 0.810 |
| R4_s4520_k4520 | 0.725 | 0.781 | 0.702 | 0.813 | 0.847 |
| R4_s4521_k4521 | 0.755 | 0.779 | 0.817 | 0.796 | 0.825 |
| R4_s4522_k4522 | 0.723 | 0.776 | 0.727 | 0.791 | 0.808 |
| R4_s4523_k4523 | 0.767 | 0.804 | 0.756 | 0.787 | 1.989 |

## R4, E

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.407 | 0.453 | 0.558 | 0.384 | 0.471 |
| learn m=0 | 0.453 | 0.601 | 0.536 | 0.415 | 0.572 |
| memory | 0.404 | 0.458 | 0.558 | 0.379 | 0.449 |
| free-q | 0.471 | 0.682 | 0.570 | 0.414 | 0.604 |
| learn grid | 0.406 | 0.453 | 0.555 | 0.383 | 0.470 |
| learn m=0 grid | 0.451 | 0.599 | 0.532 | 0.414 | 0.569 |
| memory grid | 0.403 | 0.457 | 0.553 | 0.378 | 0.449 |
| free-q grid | 0.471 | 0.682 | 0.571 | 0.414 | 0.604 |
| C-E warm-up 1, adaptive noise | 0.667 | 1.025 | 1.047 | 0.430 | 0.896 |

| stream | learn | learn m=0 | memory | free-q | C-E warm-up 1, adaptive noise |
| --- | --- | --- | --- | --- | --- |
| R4_s4500_k4500 | 0.431 | 0.480 | 0.467 | 0.539 | 0.489 |
| R4_s4501_k4501 | 0.386 | 0.427 | 0.377 | 0.445 | 0.436 |
| R4_s4502_k4502 | 0.394 | 0.433 | 0.381 | 0.432 | 0.426 |
| R4_s4503_k4503 | 0.384 | 0.423 | 0.378 | 0.454 | 0.459 |
| R4_s4504_k4504 | 0.386 | 0.452 | 0.379 | 0.466 | 0.665 |
| R4_s4505_k4505 | 0.414 | 0.447 | 0.419 | 0.457 | 0.457 |
| R4_s4506_k4506 | 0.379 | 0.430 | 0.374 | 0.441 | 0.524 |
| R4_s4507_k4507 | 0.414 | 0.473 | 0.405 | 0.503 | 1.460 |
| R4_s4508_k4508 | 0.383 | 0.421 | 0.378 | 0.423 | 1.339 |
| R4_s4509_k4509 | 0.493 | 0.566 | 0.511 | 0.683 | 0.580 |
| R4_s4510_k4510 | 0.432 | 0.515 | 0.423 | 0.553 | 0.490 |
| R4_s4511_k4511 | 0.408 | 0.466 | 0.406 | 0.465 | 0.462 |
| R4_s4512_k4512 | 0.376 | 0.398 | 0.366 | 0.395 | 0.837 |
| R4_s4513_k4513 | 0.396 | 0.427 | 0.396 | 0.470 | 0.478 |
| R4_s4514_k4514 | 0.394 | 0.443 | 0.398 | 0.460 | 0.424 |
| R4_s4515_k4515 | 0.408 | 0.467 | 0.405 | 0.461 | 0.621 |
| R4_s4516_k4516 | 0.418 | 0.449 | 0.408 | 0.472 | 0.434 |
| R4_s4517_k4517 | 0.423 | 0.458 | 0.418 | 0.455 | 1.793 |
| R4_s4518_k4518 | 0.399 | 0.427 | 0.389 | 0.440 | 1.117 |
| R4_s4519_k4519 | 0.414 | 0.452 | 0.406 | 0.451 | 0.435 |
| R4_s4520_k4520 | 0.406 | 0.449 | 0.391 | 0.453 | 0.414 |
| R4_s4521_k4521 | 0.421 | 0.478 | 0.423 | 0.483 | 0.475 |
| R4_s4522_k4522 | 0.394 | 0.436 | 0.392 | 0.433 | 0.573 |
| R4_s4523_k4523 | 0.411 | 0.456 | 0.416 | 0.466 | 0.611 |

## SWING, A, all 24 runs

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.791 | - | - | - | - |
| learn m=0 | 0.794 | - | - | - | - |
| memory | 0.926 | - | - | - | - |
| free-q | 0.800 | - | - | - | - |
| learn grid | 0.793 | - | - | - | - |
| learn m=0 grid | 0.793 | - | - | - | - |
| memory grid | 0.923 | - | - | - | - |
| free-q grid | 0.802 | - | - | - | - |
| B-E prior fixed | 0.847 | - | - | - | - |

## SWING, A, the 12 on which every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.792 | - | - | - | - |
| learn m=0 | 0.794 | - | - | - | - |
| memory | 0.930 | - | - | - | - |
| free-q | 0.802 | - | - | - | - |
| learn grid | 0.793 | - | - | - | - |
| learn m=0 grid | 0.792 | - | - | - | - |
| memory grid | 0.925 | - | - | - | - |
| free-q grid | 0.805 | - | - | - | - |
| B-E prior fixed | 0.851 | - | - | - | - |
| RRA prior fixed | 0.856 | - | - | - | - |
| B-E prior matched | 0.865 | - | - | - | - |
| C-E warm-up 1, adaptive noise | 0.880 | - | - | - | - |
| C-E warm-up 1, noise 0.10 | 0.881 | - | - | - | - |
| RRA published | 0.883 | - | - | - | - |
| C-E prior matched | 0.886 | - | - | - | - |
| B-E published | 0.887 | - | - | - | - |
| C-E prior fixed | 0.898 | - | - | - | - |
| B-E prior | 0.898 | - | - | - | - |
| RRA prior matched | 0.912 | - | - | - | - |
| RRA prior | 0.929 | - | - | - | - |
| C-E published | 0.946 | - | - | - | - |
| C-E prior | 1.010 | - | - | - | - |

| stream | period, rows | mean step | largest step | SD of theta in a batch | learn | learn m=0 | memory | free-q | B-E prior fixed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SWING_s4550_k4550 | 223 | 2.94 | 4.67 | 0.88 | 0.769 | 0.769 | 1.041 | 0.788 | 1.164 |
| SWING_s4539_k4539 | 226 | 2.88 | 4.49 | 0.86 | 0.922 | 0.922 | 1.089 | 0.912 | 1.233 |
| SWING_s4542_k4542 | 236 | 2.81 | 4.36 | 0.84 | 0.729 | 0.729 | 0.888 | 0.731 | 1.070 |
| SWING_s4541_k4541 | 299 | 2.25 | 3.51 | 0.66 | 0.839 | 0.839 | 0.899 | 0.806 | 0.983 |
| SWING_s4532_k4532 | 465 | 1.49 | 2.39 | 0.44 | 0.814 | 0.814 | 1.015 | 0.801 | 0.767 |
| SWING_s4546_k4546 | 469 | 1.53 | 2.65 | 0.45 | 0.887 | 0.893 | 0.974 | 0.904 | 0.883 |
| SWING_s4533_k4533 | 472 | 1.43 | 2.22 | 0.41 | 0.767 | 0.767 | 0.914 | 0.768 | 0.775 |
| SWING_s4552_k4552 | 482 | 1.46 | 2.61 | 0.43 | 0.745 | 0.745 | 1.032 | 0.750 | 0.769 |
| SWING_s4547_k4547 | 488 | 1.43 | 2.57 | 0.42 | 0.702 | 0.700 | 0.854 | 0.709 | 0.663 |
| SWING_s4531_k4531 | 489 | 1.42 | 2.21 | 0.41 | 0.785 | 0.781 | 0.986 | 0.772 | 0.818 |
| SWING_s4534_k4534 | 591 | 1.15 | 1.77 | 0.33 | 0.723 | 0.718 | 0.930 | 0.724 | 0.790 |
| SWING_s4553_k4553 | 602 | 1.12 | 1.77 | 0.33 | 0.859 | 0.859 | 0.879 | 0.891 | 0.815 |
| SWING_s4551_k4551 | 607 | 1.13 | 1.78 | 0.33 | 0.853 | 0.853 | 0.926 | 0.868 | 0.871 |
| SWING_s4540_k4540 | 667 | 1.01 | 1.76 | 0.29 | 0.749 | 0.744 | 0.839 | 0.726 | 0.726 |
| SWING_s4548_k4548 | 689 | 1.10 | 1.77 | 0.32 | 0.926 | 0.926 | 0.950 | 0.930 | 0.822 |
| SWING_s4530_k4530 | 809 | 0.86 | 1.33 | 0.25 | 0.725 | 0.725 | 0.901 | 0.716 | 0.715 |
| SWING_s4544_k4544 | 821 | 0.90 | 1.59 | 0.26 | 0.751 | 0.756 | 0.875 | 0.757 | 0.778 |
| SWING_s4549_k4549 | 849 | 0.85 | 1.33 | 0.24 | 0.714 | 0.714 | 0.865 | 0.714 | 0.776 |
| SWING_s4538_k4538 | 865 | 0.84 | 1.33 | 0.24 | 0.790 | 0.785 | 0.867 | 0.845 | 0.855 |
| SWING_s4545_k4545 | 903 | 0.80 | 1.45 | 0.24 | 0.845 | 0.848 | 0.922 | 0.824 | 0.796 |
| SWING_s4543_k4543 | 957 | 0.74 | 1.33 | 0.22 | 0.714 | 0.726 | 0.853 | 0.722 | 0.703 |
| SWING_s4537_k4537 | 1051 | 0.67 | 1.22 | 0.19 | 0.771 | 0.787 | 0.906 | 0.818 | 0.945 |
| SWING_s4535_k4535 | 1074 | 0.65 | 1.14 | 0.19 | 0.856 | 0.859 | 0.913 | 0.877 | 0.857 |
| SWING_s4536_k4536 | 1077 | 0.69 | 1.33 | 0.20 | 0.756 | 0.782 | 0.895 | 0.856 | 0.745 |

## SWING, E, all 24 runs

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.613 | - | - | - | - |
| learn m=0 | 0.614 | - | - | - | - |
| memory | 0.822 | - | - | - | - |
| free-q | 0.603 | - | - | - | - |
| learn grid | 0.612 | - | - | - | - |
| learn m=0 grid | 0.613 | - | - | - | - |
| memory grid | 0.822 | - | - | - | - |
| free-q grid | 0.602 | - | - | - | - |
| B-E prior | 0.732 | - | - | - | - |

## SWING, E, the 12 on which every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.611 | - | - | - | - |
| learn m=0 | 0.611 | - | - | - | - |
| memory | 0.803 | - | - | - | - |
| free-q | 0.599 | - | - | - | - |
| learn grid | 0.608 | - | - | - | - |
| learn m=0 grid | 0.609 | - | - | - | - |
| memory grid | 0.802 | - | - | - | - |
| free-q grid | 0.598 | - | - | - | - |
| B-E prior | 0.675 | - | - | - | - |
| B-E published | 0.699 | - | - | - | - |
| RRA prior | 0.699 | - | - | - | - |
| RRA published | 0.704 | - | - | - | - |
| B-E prior fixed | 0.712 | - | - | - | - |
| RRA prior fixed | 0.716 | - | - | - | - |
| RRA prior matched | 0.729 | - | - | - | - |
| C-E prior | 0.735 | - | - | - | - |
| C-E published | 0.738 | - | - | - | - |
| B-E prior matched | 0.744 | - | - | - | - |
| C-E warm-up 1, adaptive noise | 0.785 | - | - | - | - |
| C-E warm-up 1, noise 0.10 | 0.792 | - | - | - | - |
| C-E prior fixed | 0.808 | - | - | - | - |
| C-E prior matched | 0.827 | - | - | - | - |

| stream | period, rows | mean step | largest step | SD of theta in a batch | learn | learn m=0 | memory | free-q | B-E prior |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SWING_s4550_k4550 | 223 | 2.94 | 4.67 | 0.88 | 0.608 | 0.608 | 0.970 | 0.711 | 1.550 |
| SWING_s4539_k4539 | 226 | 2.88 | 4.49 | 0.86 | 0.654 | 0.654 | 0.956 | 0.675 | 1.068 |
| SWING_s4542_k4542 | 236 | 2.81 | 4.36 | 0.84 | 0.670 | 0.670 | 1.043 | 0.714 | 1.306 |
| SWING_s4541_k4541 | 299 | 2.25 | 3.51 | 0.66 | 0.645 | 0.645 | 0.795 | 0.618 | 0.703 |
| SWING_s4532_k4532 | 465 | 1.49 | 2.39 | 0.44 | 0.584 | 0.584 | 0.770 | 0.567 | 0.664 |
| SWING_s4546_k4546 | 469 | 1.53 | 2.65 | 0.45 | 0.604 | 0.604 | 0.809 | 0.602 | 0.714 |
| SWING_s4533_k4533 | 472 | 1.43 | 2.22 | 0.41 | 0.618 | 0.612 | 0.818 | 0.607 | 0.696 |
| SWING_s4552_k4552 | 482 | 1.46 | 2.61 | 0.43 | 0.580 | 0.580 | 0.909 | 0.579 | 0.765 |
| SWING_s4547_k4547 | 488 | 1.43 | 2.57 | 0.42 | 0.636 | 0.636 | 0.792 | 0.619 | 0.705 |
| SWING_s4531_k4531 | 489 | 1.42 | 2.21 | 0.41 | 0.645 | 0.643 | 0.810 | 0.628 | 0.635 |
| SWING_s4534_k4534 | 591 | 1.15 | 1.77 | 0.33 | 0.529 | 0.530 | 0.745 | 0.508 | 0.567 |
| SWING_s4553_k4553 | 602 | 1.12 | 1.77 | 0.33 | 0.662 | 0.663 | 0.875 | 0.653 | 0.709 |
| SWING_s4551_k4551 | 607 | 1.13 | 1.78 | 0.33 | 0.604 | 0.617 | 0.816 | 0.570 | 0.632 |
| SWING_s4540_k4540 | 667 | 1.01 | 1.76 | 0.29 | 0.620 | 0.623 | 0.779 | 0.616 | 0.691 |
| SWING_s4548_k4548 | 689 | 1.10 | 1.77 | 0.32 | 0.605 | 0.612 | 0.781 | 0.558 | 0.648 |
| SWING_s4530_k4530 | 809 | 0.86 | 1.33 | 0.25 | 0.588 | 0.585 | 0.782 | 0.556 | 0.624 |
| SWING_s4544_k4544 | 821 | 0.90 | 1.59 | 0.26 | 0.643 | 0.647 | 0.825 | 0.578 | 0.628 |
| SWING_s4549_k4549 | 849 | 0.85 | 1.33 | 0.24 | 0.557 | 0.557 | 0.737 | 0.552 | 0.566 |
| SWING_s4538_k4538 | 865 | 0.84 | 1.33 | 0.24 | 0.556 | 0.559 | 0.753 | 0.582 | 0.628 |
| SWING_s4545_k4545 | 903 | 0.80 | 1.45 | 0.24 | 0.596 | 0.603 | 0.785 | 0.575 | 0.629 |
| SWING_s4543_k4543 | 957 | 0.74 | 1.33 | 0.22 | 0.616 | 0.618 | 0.754 | 0.577 | 0.616 |
| SWING_s4537_k4537 | 1051 | 0.67 | 1.22 | 0.19 | 0.586 | 0.587 | 0.775 | 0.597 | 0.581 |
| SWING_s4535_k4535 | 1074 | 0.65 | 1.14 | 0.19 | 0.616 | 0.617 | 0.821 | 0.637 | 0.622 |
| SWING_s4536_k4536 | 1077 | 0.69 | 1.33 | 0.20 | 0.691 | 0.690 | 0.835 | 0.596 | 0.624 |

## MIX, A: switching, no rival; visits are those of the constant stretches; `late` = the 96 drifting batches and the 80 later batches of the constant stretches together

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.769 | 0.650 | 0.596 | 0.771 | - |
| learn m=0 | 0.796 | 0.748 | 0.564 | 0.796 | - |
| memory | 0.784 | 0.625 | 0.548 | 0.790 | - |
| free-q | 0.784 | 0.756 | 0.627 | 0.781 | - |
| learn grid | 0.771 | 0.660 | 0.594 | 0.773 | - |
| learn m=0 grid | 0.798 | 0.755 | 0.566 | 0.798 | - |
| memory grid | 0.785 | 0.628 | 0.555 | 0.790 | - |
| free-q grid | 0.786 | 0.755 | 0.637 | 0.782 | - |

| stream | period, rows | mean step | largest step | SD of theta in a batch | learn | learn m=0 | memory | free-q |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MIX_s4580_k4580 | - | 0.66 | 15.17 | 0.02 | 0.583 | 0.602 | 0.515 | 0.566 |
| MIX_s4581_k4581 | - | 0.59 | 14.70 | 0.01 | 0.849 | 0.893 | 0.858 | 0.885 |
| MIX_s4582_k4582 | - | 0.65 | 14.79 | 0.01 | 0.713 | 0.749 | 0.704 | 0.789 |
| MIX_s4583_k4583 | - | 0.63 | 15.45 | 0.02 | 0.850 | 0.898 | 0.885 | 0.897 |
| MIX_s4584_k4584 | - | 0.54 | 12.94 | 0.01 | 0.968 | 1.024 | 0.989 | 1.017 |
| MIX_s4585_k4585 | - | 0.65 | 12.83 | 0.01 | 0.691 | 0.719 | 0.701 | 0.700 |
| MIX_s4586_k4586 | - | 0.74 | 14.46 | 0.02 | 0.935 | 0.936 | 0.988 | 0.929 |
| MIX_s4587_k4587 | - | 0.59 | 13.38 | 0.01 | 0.732 | 0.742 | 0.794 | 0.692 |
| MIX_s4588_k4588 | - | 0.59 | 11.76 | 0.02 | 0.728 | 0.752 | 0.797 | 0.750 |
| MIX_s4589_k4589 | - | 0.70 | 14.70 | 0.01 | 0.788 | 0.804 | 0.807 | 0.819 |
| MIX_s4590_k4590 | - | 0.68 | 14.22 | 0.02 | 0.703 | 0.711 | 0.658 | 0.641 |
| MIX_s4591_k4591 | - | 0.61 | 12.56 | 0.02 | 0.683 | 0.721 | 0.712 | 0.721 |

## MIX, E: switching, no rival; visits are those of the constant stretches; `late` = the 96 drifting batches and the 80 later batches of the constant stretches together

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.636 | 0.491 | 0.441 | 0.643 | - |
| learn m=0 | 0.640 | 0.545 | 0.419 | 0.646 | - |
| memory | 0.672 | 0.510 | 0.452 | 0.682 | - |
| free-q | 0.647 | 0.590 | 0.495 | 0.649 | - |
| learn grid | 0.634 | 0.486 | 0.443 | 0.642 | - |
| learn m=0 grid | 0.639 | 0.549 | 0.421 | 0.645 | - |
| memory grid | 0.673 | 0.514 | 0.449 | 0.683 | - |
| free-q grid | 0.647 | 0.584 | 0.492 | 0.649 | - |

| stream | period, rows | mean step | largest step | SD of theta in a batch | learn | learn m=0 | memory | free-q |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MIX_s4580_k4580 | - | 0.66 | 15.17 | 0.02 | 0.514 | 0.536 | 0.550 | 0.499 |
| MIX_s4581_k4581 | - | 0.59 | 14.70 | 0.01 | 0.654 | 0.621 | 0.692 | 0.622 |
| MIX_s4582_k4582 | - | 0.65 | 14.79 | 0.01 | 0.647 | 0.642 | 0.687 | 0.713 |
| MIX_s4583_k4583 | - | 0.63 | 15.45 | 0.02 | 0.758 | 0.784 | 0.781 | 0.782 |
| MIX_s4584_k4584 | - | 0.54 | 12.94 | 0.01 | 0.746 | 0.756 | 0.788 | 0.771 |
| MIX_s4585_k4585 | - | 0.65 | 12.83 | 0.01 | 0.602 | 0.586 | 0.646 | 0.589 |
| MIX_s4586_k4586 | - | 0.74 | 14.46 | 0.02 | 0.673 | 0.693 | 0.720 | 0.673 |
| MIX_s4587_k4587 | - | 0.59 | 13.38 | 0.01 | 0.668 | 0.627 | 0.721 | 0.648 |
| MIX_s4588_k4588 | - | 0.59 | 11.76 | 0.02 | 0.644 | 0.645 | 0.649 | 0.680 |
| MIX_s4589_k4589 | - | 0.70 | 14.70 | 0.01 | 0.680 | 0.718 | 0.705 | 0.729 |
| MIX_s4590_k4590 | - | 0.68 | 14.22 | 0.02 | 0.526 | 0.545 | 0.566 | 0.521 |
| MIX_s4591_k4591 | - | 0.61 | 12.56 | 0.02 | 0.513 | 0.525 | 0.562 | 0.533 |

## P20, A

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.628 | - | 0.621 | 0.619 | 1.069 |
| learn m=0 | 0.628 | - | 0.622 | 0.620 | 1.068 |
| memory | 0.619 | - | 0.621 | 0.613 | 1.066 |
| free-q | 0.636 | - | 0.618 | 0.631 | 1.068 |
| learn grid | 0.626 | - | 0.618 | 0.619 | 1.063 |
| learn m=0 grid | 0.626 | - | 0.618 | 0.619 | 1.063 |
| memory grid | 0.617 | - | 0.620 | 0.610 | 1.064 |
| free-q grid | 0.636 | - | 0.618 | 0.630 | 1.064 |

## P20, E

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.341 | - | 0.221 | 0.325 | 0.264 |
| learn m=0 | 0.341 | - | 0.221 | 0.325 | 0.265 |
| memory | 0.340 | - | 0.217 | 0.324 | 0.248 |
| free-q | 0.338 | - | 0.217 | 0.323 | 0.262 |
| learn grid | 0.338 | - | 0.216 | 0.323 | 0.258 |
| learn m=0 grid | 0.338 | - | 0.216 | 0.323 | 0.259 |
| memory grid | 0.338 | - | 0.216 | 0.323 | 0.249 |
| free-q grid | 0.338 | - | 0.216 | 0.322 | 0.257 |

## PAPER, A: seen before, enters no reading

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.693 | - | 0.579 | 0.599 | 1.032 |
| learn m=0 | 0.697 | - | 0.581 | 0.603 | 1.043 |
| memory | 0.718 | - | 0.571 | 0.630 | 1.037 |
| free-q | 0.693 | - | 0.580 | 0.599 | 1.044 |
| learn grid | 0.696 | - | 0.580 | 0.602 | 1.045 |
| learn m=0 grid | 0.697 | - | 0.580 | 0.602 | 1.045 |
| memory grid | 0.718 | - | 0.576 | 0.631 | 1.044 |
| free-q grid | 0.692 | - | 0.579 | 0.598 | 1.044 |

## PAPER, E: seen before, enters no reading

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.331 | - | 0.211 | 0.329 | 0.268 |
| learn m=0 | 0.331 | - | 0.211 | 0.328 | 0.265 |
| memory | 0.326 | - | 0.209 | 0.319 | 0.254 |
| free-q | 0.335 | - | 0.210 | 0.332 | 0.261 |
| learn grid | 0.333 | - | 0.213 | 0.329 | 0.270 |
| learn m=0 grid | 0.333 | - | 0.213 | 0.329 | 0.270 |
| memory grid | 0.325 | - | 0.212 | 0.319 | 0.256 |
| free-q grid | 0.337 | - | 0.213 | 0.334 | 0.266 |

## MODE0, A: seen before, enters no reading, all 3 runs

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.760 | - | - | - | - |
| learn m=0 | 0.760 | - | - | - | - |
| memory | 0.937 | - | - | - | - |
| free-q | 0.769 | - | - | - | - |
| learn grid | 0.757 | - | - | - | - |
| learn m=0 grid | 0.757 | - | - | - | - |
| memory grid | 0.934 | - | - | - | - |
| free-q grid | 0.769 | - | - | - | - |

## MODE0, A: seen before, enters no reading, the 1 on which every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.758 | - | - | - | - |
| learn m=0 | 0.758 | - | - | - | - |
| memory | 0.943 | - | - | - | - |
| free-q | 0.763 | - | - | - | - |
| learn grid | 0.757 | - | - | - | - |
| learn m=0 grid | 0.757 | - | - | - | - |
| memory grid | 0.934 | - | - | - | - |
| free-q grid | 0.769 | - | - | - | - |
| B-E prior | 0.789 | - | - | - | - |
| B-E published | 0.791 | - | - | - | - |
| RRA prior | 0.798 | - | - | - | - |
| RRA published | 0.799 | - | - | - | - |
| C-E prior | 0.803 | - | - | - | - |
| RRA prior fixed | 0.806 | - | - | - | - |
| B-E prior fixed | 0.807 | - | - | - | - |
| C-E published | 0.834 | - | - | - | - |
| C-E prior matched | 0.857 | - | - | - | - |
| C-E warm-up 1, adaptive noise | 0.857 | - | - | - | - |
| B-E prior matched | 0.859 | - | - | - | - |
| C-E prior fixed | 0.874 | - | - | - | - |
| C-E warm-up 1, noise 0.10 | 0.874 | - | - | - | - |
| RRA prior matched | 0.901 | - | - | - | - |

## MODE0, E: seen before, enters no reading, all 3 runs

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.599 | - | - | - | - |
| learn m=0 | 0.599 | - | - | - | - |
| memory | 0.775 | - | - | - | - |
| free-q | 0.595 | - | - | - | - |
| learn grid | 0.597 | - | - | - | - |
| learn m=0 grid | 0.597 | - | - | - | - |
| memory grid | 0.776 | - | - | - | - |
| free-q grid | 0.592 | - | - | - | - |

## MODE0, E: seen before, enters no reading, the 1 on which every configuration ran

| arm | rmse | revisit | first | late | at 30 |
| --- | --- | --- | --- | --- | --- |
| learn | 0.600 | - | - | - | - |
| learn m=0 | 0.600 | - | - | - | - |
| memory | 0.775 | - | - | - | - |
| free-q | 0.593 | - | - | - | - |
| learn grid | 0.597 | - | - | - | - |
| learn m=0 grid | 0.597 | - | - | - | - |
| memory grid | 0.776 | - | - | - | - |
| free-q grid | 0.592 | - | - | - | - |
| RRA published | 0.673 | - | - | - | - |
| B-E prior | 0.674 | - | - | - | - |
| RRA prior | 0.681 | - | - | - | - |
| B-E published | 0.687 | - | - | - | - |
| RRA prior fixed | 0.705 | - | - | - | - |
| C-E prior | 0.710 | - | - | - | - |
| C-E published | 0.718 | - | - | - | - |
| B-E prior fixed | 0.738 | - | - | - | - |
| RRA prior matched | 0.757 | - | - | - | - |
| B-E prior matched | 0.798 | - | - | - | - |
| C-E prior fixed | 0.822 | - | - | - | - |
| C-E warm-up 1, noise 0.10 | 0.822 | - | - | - | - |
| C-E prior matched | 0.850 | - | - | - | - |
| C-E warm-up 1, adaptive noise | 0.850 | - | - | - | - |

Choice of the rival under A on 12 redraws of SWING, mean RMSE: B-E prior fixed 0.851; RRA prior fixed 0.856; B-E prior matched 0.865; C-E warm-up 1, adaptive noise 0.880; C-E warm-up 1, noise 0.10 0.881; RRA published 0.883; C-E prior matched 0.886; B-E published 0.887; C-E prior fixed 0.898; B-E prior 0.898; RRA prior matched 0.912; RRA prior 0.929; C-E published 0.946; C-E prior 1.010.

Choice of the rival under E on 12 redraws of SWING, mean RMSE: B-E prior 0.675; B-E published 0.699; RRA prior 0.699; RRA published 0.704; B-E prior fixed 0.712; RRA prior fixed 0.716; RRA prior matched 0.729; C-E prior 0.735; C-E published 0.738; B-E prior matched 0.744; C-E warm-up 1, adaptive noise 0.785; C-E warm-up 1, noise 0.10 0.792; C-E prior fixed 0.808; C-E prior matched 0.827.

## Checks and cost

Values of free-q and of memory equal to the records of v5.22 and v5.28 of the same runs (PAPER and MODE0, in development the old redraws): 8640. Redraws that differ from each other and from those of v5.22 and v5.28: 66.

| kind | emulator | arm or method | seconds per run |
| --- | --- | --- | --- |
| MIX | A | free-q | 1.7 |
| MIX | A | learn | 4.5 |
| MIX | A | learn m=0 | 1.5 |
| MIX | A | memory | 6.3 |
| MIX | E | free-q | 14.0 |
| MIX | E | learn | 19.2 |
| MIX | E | learn m=0 | 12.2 |
| MIX | E | memory | 31.6 |
| MODE0 | A | B-E | 17.1 |
| MODE0 | A | C-E | 6.4 |
| MODE0 | A | RRA | 25.0 |
| MODE0 | A | free-q | 2.3 |
| MODE0 | A | learn | 1.7 |
| MODE0 | A | learn m=0 | 1.7 |
| MODE0 | A | memory | 4.0 |
| MODE0 | E | B-E | 53.9 |
| MODE0 | E | C-E | 14.2 |
| MODE0 | E | RRA | 65.6 |
| MODE0 | E | free-q | 19.2 |
| MODE0 | E | learn | 14.7 |
| MODE0 | E | learn m=0 | 14.0 |
| MODE0 | E | memory | 31.2 |
| P20 | A | free-q | 2.1 |
| P20 | A | learn | 2.9 |
| P20 | A | learn m=0 | 2.0 |
| P20 | A | memory | 4.2 |
| P20 | E | free-q | 19.3 |
| P20 | E | learn | 21.0 |
| P20 | E | learn m=0 | 16.0 |
| P20 | E | memory | 33.8 |
| PAPER | A | free-q | 2.0 |
| PAPER | A | learn | 2.6 |
| PAPER | A | learn m=0 | 1.8 |
| PAPER | A | memory | 4.0 |
| PAPER | E | free-q | 17.1 |
| PAPER | E | learn | 18.0 |
| PAPER | E | learn m=0 | 13.5 |
| PAPER | E | memory | 29.4 |
| R4 | A | C-E | 6.5 |
| R4 | A | free-q | 2.5 |
| R4 | A | learn | 8.6 |
| R4 | A | learn m=0 | 2.2 |
| R4 | A | memory | 10.7 |
| R4 | E | C-E | 12.9 |
| R4 | E | free-q | 20.8 |
| R4 | E | learn | 31.3 |
| R4 | E | learn m=0 | 17.7 |
| R4 | E | memory | 47.3 |
| SWING | A | B-E | 22.4 |
| SWING | A | C-E | 8.8 |
| SWING | A | RRA | 37.1 |
| SWING | A | free-q | 2.1 |
| SWING | A | learn | 1.8 |
| SWING | A | learn m=0 | 1.7 |
| SWING | A | memory | 3.9 |
| SWING | E | B-E | 65.0 |
| SWING | E | C-E | 18.8 |
| SWING | E | RRA | 87.2 |
| SWING | E | free-q | 18.9 |
| SWING | E | learn | 15.7 |
| SWING | E | learn m=0 | 14.3 |
| SWING | E | memory | 32.0 |
