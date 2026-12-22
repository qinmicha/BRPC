# PlantSim theta error: the paper's BRPC methods and the recall methods on the same streams (brpc_compare 1)

Minutes.  Definitions, arms, configurations: the module text of tools/compare_brpc_plantsim.py.  Runs averaged within a stream seed, then over the seeds.  The recall methods were developed on these 1200 rows (P20 ... R4 are redraws of them): their numbers are optimistic.  The recall methods and every 'oracle' configuration are given the true change points; 'detect' = the paper's own detector.

## Headline table A: the paper's setting (20 rows per batch, monotone stream, no level repeats)

| method | change points | prior, min | noise | recalls history | Table 1 | RMSE, the paper's own stream | RMSE, P20 | MAE, P20 | early MAE (n <= 3), P20 | MAE n > 3, P20 | veto - method, RMSE per seed, P20 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flat | given | [1, 30] | >= 0.10 | no |  | 0.695 | 0.641 | 0.528 | 0.507 | 0.515 | +0.000 / +0.000 / +0.000 |
| original | given | [1, 30] | >= 0.10 | yes |  | 0.695 | 0.641 | 0.528 | 0.507 | 0.515 | -0.000 / -0.000 / -0.000 |
| veto | given | [1, 30] | >= 0.10 | yes |  | 0.695 | 0.641 | 0.528 | 0.507 | 0.515 |  |
| B-E, as published | found by its detector | [3, 21] | 0.05 | no | 0.957 | 1.123 | 1.211 | 0.809 | 1.180 | 0.675 | -0.341 / -0.517 / -0.851 |
| C-E, as published | found by its detector | [3, 21] | 0.05 | no | 1.056 | 0.962 | 0.984 | 0.683 | 1.003 | 0.560 | -0.358 / -0.292 / -0.377 |
| RRA, as published | found by its detector | [3, 21] | 0.05 | no | 1.048 | 1.499 | 1.336 | 0.811 | 1.424 | 0.591 | -0.712 / -0.727 / -0.645 |
| B-E, our information | given | [1, 30] | 0.05 | no |  | 0.728 | 0.709 | 0.569 | 0.511 | 0.570 | -0.056 / -0.069 / -0.078 |
| C-E, our information | given | [1, 30] | 0.05 | no |  | 0.718 | 0.696 | 0.560 | 0.510 | 0.557 | -0.046 / -0.057 / -0.061 |
| RRA, our information | given | [1, 30] | 0.05 | no |  | 0.722 | 0.701 | 0.562 | 0.509 | 0.561 | -0.049 / -0.058 / -0.073 |
| **B-E, matched noise** | given | [1, 30] | 0.10 | no |  | 0.710 | 0.669 | 0.548 | 0.507 | 0.544 | -0.022 / -0.033 / -0.030 |
| **C-E, matched noise** | given | [1, 30] | 0.10 | no |  | 0.701 | 0.662 | 0.543 | 0.510 | 0.535 | -0.016 / -0.025 / -0.021 |
| **RRA, matched noise** | given | [1, 30] | 0.10 | no |  | 0.708 | 0.666 | 0.546 | 0.509 | 0.540 | -0.021 / -0.025 / -0.027 |

Reading the rows.  *As published*: their detector, prior and noise.  *Our information*: their filter given the true change points and our prior [1, 30], their noise sigma_eps 0.05.  *Matched noise*: the same with sigma_eps 0.10 = the floor of our noise scale (our filter uses s_t^2 = max(0.10^2, smallest SSE of the batch / N)).  0.10 is our constant (the emulator's error on held-out simulator rows), not theirs.  The matched-noise rows are the like-for-like comparison: same rows, change points, prior and noise floor (ours exceeds the floor in 11-30 % of batches, theirs is fixed); what is left is the rest of the filter and, for original and veto, recall.

Reference on the paper's own stream: the Table 1 column, not our reruns.  The veto's 0.695 is 0.262 (B-E), 0.361 (C-E), 0.353 (RRA) below it; our rerun of RRA (1.499) does not reproduce its Table 1 mean (1.048) and that of B-E (1.123) only in the median (0.957 against 0.957): see the reproduction.  The published methods find the change points themselves and have the narrower prior, so that distance is not a comparison of filters.

P20: 30 of 30 splits per method.  The paper's own stream: 10 particle seeds on one fixed stream.  No level comes back, so recall cannot help.  On the monotone P20 the levels come in the same order for every seed: a stream seed only groups ten splits.  All arms are redraws of the same 1200 rows, so the per-seed differences are not independent replications.  First-visit columns leave out the stream's first segment (as the v5.8 tables do); RMSE, MAE and MAE n > 3 over all batches include it.

## Headline table B: our setting (4 rows per batch, replay stream, every level visited 4 times)

| method | change points | prior, min | noise | recalls history | RMSE | MAE | RMSE first visits / revisits | MAE first visits / revisits | early MAE (n <= 3), first visits | early MAE (n <= 3), revisits | veto - method, RMSE per seed | veto - method, early MAE at revisits per seed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat | given | [1, 30] | >= 0.10 | no | 0.775 | 0.607 | 0.779 / 0.770 | 0.603 / 0.603 | 0.659 | 0.656 | -0.034 / -0.047 / -0.038 | -0.066 / -0.105 / -0.123 |
| original | given | [1, 30] | >= 0.10 | yes | 0.738 | 0.581 | 0.789 / 0.717 | 0.608 / 0.568 | 0.675 | 0.558 | -0.003 / -0.005 / +0.000 | +0.001 / +0.000 / +0.000 |
| veto | given | [1, 30] | >= 0.10 | yes | 0.735 | 0.581 | 0.779 / 0.717 | 0.603 / 0.568 | 0.659 | 0.558 |  |  |
| B-E, as published (x) | found by its detector | [3, 21] | 0.05 | no | 4.009 | 1.900 | 4.306 / 3.962 | 2.114 / 1.885 | 3.606 | 3.703 | -3.382 / -3.515 / -2.923 | -3.332 / -3.559 / -2.543 |
| C-E, as published (x) | found by its detector | [3, 21] | 0.05 | no | 4.460 | 1.915 | 4.536 / 4.251 | 2.087 / 1.915 | 3.945 | 3.695 | -3.788 / -4.055 / -3.330 | -3.855 / -3.350 / -2.206 |
| RRA, as published (x) | found by its detector | [3, 21] | 0.05 | no | 3.794 | 1.576 | 3.433 / 3.862 | 1.532 / 1.617 | 3.748 | 4.077 | -2.920 / -3.422 / -2.832 | -3.600 / -4.142 / -2.817 |
| B-E, our information | given | [1, 30] | 0.05 | no | 0.870 | 0.667 | 0.829 / 0.868 | 0.643 / 0.664 | 0.675 | 0.682 | -0.114 / -0.174 / -0.116 | -0.105 / -0.131 / -0.137 |
| C-E, our information | given | [1, 30] | 0.05 | no | 0.841 | 0.651 | 0.823 / 0.832 | 0.638 / 0.645 | 0.682 | 0.677 | -0.108 / -0.116 / -0.092 | -0.102 / -0.117 / -0.137 |
| RRA, our information | given | [1, 30] | 0.05 | no | 0.844 | 0.657 | 0.826 / 0.839 | 0.642 / 0.653 | 0.679 | 0.676 | -0.108 / -0.128 / -0.091 | -0.099 / -0.120 / -0.134 |
| **B-E, matched noise** | given | [1, 30] | 0.10 | no | 0.788 | 0.622 | 0.799 / 0.781 | 0.621 / 0.618 | 0.668 | 0.671 | -0.049 / -0.060 / -0.049 | -0.086 / -0.125 / -0.127 |
| **C-E, matched noise** | given | [1, 30] | 0.10 | no | 0.780 | 0.615 | 0.789 / 0.773 | 0.614 / 0.611 | 0.673 | 0.669 | -0.042 / -0.046 / -0.045 | -0.080 / -0.120 / -0.136 |
| **RRA, matched noise** | given | [1, 30] | 0.10 | no | 0.784 | 0.620 | 0.798 / 0.777 | 0.622 / 0.615 | 0.669 | 0.670 | -0.051 / -0.057 / -0.039 | -0.086 / -0.125 / -0.125 |

Reading the rows.  *As published*: their detector, prior and noise.  *Our information*: their filter given the true change points and our prior [1, 30], their noise sigma_eps 0.05.  *Matched noise*: the same with sigma_eps 0.10 = the floor of our noise scale (our filter uses s_t^2 = max(0.10^2, smallest SSE of the batch / N)).  0.10 is our constant (the emulator's error on held-out simulator rows), not theirs.  The matched-noise rows are the like-for-like comparison: same rows, change points, prior and noise floor (ours exceeds the floor in 11-30 % of batches, theirs is fixed); what is left is the rest of the filter and, for original and veto, recall.

(x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  R4: 4 rows per batch (the paper: 20), segments of 12 batches, levels in random order: consecutive levels differ by up to 25 min (5 min on the paper's stream).  C-BRPC's detector cannot alarm before the 5th batch after its last restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum (2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the six levels (25 and 30 min).

R4: 18 of 30 splits, the first 6 of every seed.  Recall can help at revisits only.  A stream seed sets the order of the levels and groups its splits.  All arms are redraws of the same 1200 rows, so the per-seed differences are not independent replications.  First-visit columns leave out the stream's first segment (as the v5.8 tables do); RMSE, MAE and MAE n > 3 over all batches include it.

## Secondary: R20 = 20 rows per batch, replay (every level twice); P4 = 4 rows per batch, monotone

| method | change points | prior, min | noise | R20: RMSE | R20: MAE | R20: early MAE, first visits / revisits | P4: RMSE | P4: MAE | P4: early MAE, first visits |
|---|---|---|---|---|---|---|---|---|---|
| flat | given | [1, 30] | >= 0.10 | 0.680 | 0.549 | 0.510 / 0.612 | 0.709 | 0.571 | 0.553 |
| original | given | [1, 30] | >= 0.10 | 0.641 | 0.525 | 0.510 / 0.537 | 0.710 | 0.571 | 0.563 |
| veto | given | [1, 30] | >= 0.10 | 0.643 | 0.526 | 0.510 / 0.540 | 0.708 | 0.571 | 0.546 |
| B-E, as published (x) | found by its detector | [3, 21] | 0.05 | 6.074 | 3.027 | 4.253 / 4.305 | 2.128 | 1.177 | 1.910 |
| C-E, as published (x) | found by its detector | [3, 21] | 0.05 | 5.844 | 2.816 | 2.507 / 5.597 | 1.692 | 0.937 | 2.152 |
| RRA, as published (x) | found by its detector | [3, 21] | 0.05 | 6.346 | 3.295 | 4.651 / 4.106 | 1.168 | 0.721 | 2.056 |
| B-E, our information | given | [1, 30] | 0.05 | 0.724 | 0.571 | 0.520 / 0.615 | 0.813 | 0.653 | 0.548 |
| C-E, our information | given | [1, 30] | 0.05 | 0.719 | 0.570 | 0.526 / 0.616 | 0.794 | 0.637 | 0.551 |
| RRA, our information | given | [1, 30] | 0.05 | 0.721 | 0.569 | 0.522 / 0.614 | 0.788 | 0.639 | 0.553 |
| **B-E, matched noise** | given | [1, 30] | 0.10 | 0.693 | 0.554 | 0.512 / 0.604 | 0.713 | 0.595 | 0.560 |
| **C-E, matched noise** | given | [1, 30] | 0.10 | 0.696 | 0.555 | 0.512 / 0.606 | 0.677 | 0.566 | 0.565 |
| **RRA, matched noise** | given | [1, 30] | 0.10 | 0.692 | 0.554 | 0.516 / 0.601 | 0.701 | 0.585 | 0.542 |

(x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  R20: segments of only 6 or 4 batches (the paper's stream: 10), levels in random order: consecutive levels differ by up to 25 min (5 min on the paper's stream).  P4: 4 rows per batch (the paper: 20).  C-BRPC's detector cannot alarm before the 5th batch after its last restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum (2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the six levels (25 and 30 min).

R20: 9 of 30 splits, the first 3 of every seed.  P4: 3 of 30 splits, the first of every seed.  On the monotone P4 a stream seed only groups splits.  All arms are redraws of the same 1200 rows, so the per-seed differences are not independent replications.  First-visit columns leave out the stream's first segment (as the v5.8 tables do); RMSE, MAE and MAE n > 3 over all batches include it.

## What explains the difference (RMSE; one change at a time, the columns add up)

| stream | method | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto |
|---|---|---|---|---|---|---|---|---|
| PAPER | B-E | 1.123 | -0.175 | -0.220 | -0.018 | -0.015 (-0.026 to -0.004) | +0.000 | 0.695 |
| PAPER | C-E | 0.962 | -0.048 | -0.196 | -0.016 | -0.006 (-0.014 to +0.004) | +0.000 | 0.695 |
| PAPER | RRA | 1.499 | -0.623 | -0.155 | -0.014 | -0.013 (-0.022 to -0.005) | +0.000 | 0.695 |
| P20 | B-E | 1.211 | -0.360 | -0.142 | -0.039 | -0.028 (-0.022 / -0.033 / -0.030) | +0.000 | 0.641 |
| P20 | C-E | 0.984 | -0.129 | -0.159 | -0.034 | -0.021 (-0.016 / -0.025 / -0.021) | +0.000 | 0.641 |
| P20 | RRA | 1.336 | -0.486 | -0.149 | -0.035 | -0.025 (-0.021 / -0.025 / -0.027) | +0.000 | 0.641 |
| R4 | B-E | 4.009 | -1.038 | -2.101 | -0.082 | -0.013 (-0.015 / -0.013 / -0.010) | -0.040 | 0.735 |
| R4 | C-E | 4.460 | -0.890 | -2.729 | -0.061 | -0.005 (-0.008 / +0.001 / -0.007) | -0.040 | 0.735 |
| R4 | RRA | 3.794 | -0.416 | -2.534 | -0.060 | -0.009 (-0.017 / -0.010 / -0.001) | -0.040 | 0.735 |
| R20 | B-E | 6.074 | -0.794 | -4.556 | -0.031 | -0.013 (-0.015 / -0.019 / -0.005) | -0.038 | 0.643 |
| R20 | C-E | 5.844 | +0.194 | -5.319 | -0.023 | -0.015 (-0.016 / -0.025 / -0.005) | -0.038 | 0.643 |
| R20 | RRA | 6.346 | +0.498 | -6.123 | -0.029 | -0.012 (-0.013 / -0.017 / -0.007) | -0.038 | 0.643 |
| P4 | B-E | 2.128 | -1.235 | -0.080 | -0.100 | -0.004 (-0.017 / +0.024 / -0.021) | -0.000 | 0.708 |
| P4 | C-E | 1.692 | -0.848 | -0.050 | -0.117 | +0.032 (+0.034 / +0.040 / +0.021) | -0.000 | 0.708 |
| P4 | RRA | 1.168 | -0.336 | -0.044 | -0.087 | +0.008 (-0.008 / +0.039 / -0.007) | -0.000 | 0.708 |

Step 4 is flat minus the matched-noise row, in brackets per seed (the paper's stream: range over 10 particle seeds).  The published value of the paper's stream is our rerun.  Steps 1 and 2 interact: true restarts from the prior [3, 21] are harmful at 25 and 30 min (the other order is in the tables per arm).

## Reproduction of Table 1, Sudden(5) (the paper's runner unchanged, mode 1, batch 20, 1024 particles, seeds 0-9)

| method | seeds | theta-RMSE, 60 batches | paper (its B- / C-BRPC / RRA) | median | runs that redraw theta from [3, 21] at 30 min: their mean / the other runs' mean | first 50 batches (5-25 min) | restarts | precision@2 | recall@2 |
|---|---|---|---|---|---|---|---|---|---|
| B-E | 10 | 1.123 +- 0.585 | 0.957 +- 0.086 | 0.957 | 1: 2.777 / 0.939 | 0.818 +- 0.099 | 8.0 +- 0.9 | 0.478 | 0.760 |
| C-E | 10 | 0.962 +- 0.073 | 1.056 +- 0.238 | 0.965 | 0: - / 0.962 | 0.835 +- 0.088 | 4.2 +- 0.8 | 0.753 | 0.640 |
| RRA | 10 | 1.499 +- 0.401 | 1.048 +- 0.411 | 1.704 | 7: 1.746 / 0.923 | 0.775 +- 0.061 | 5.0 +- 0.0 | 1.000 | 1.000 |
| B-E-k3e-03 | 10 | 1.036 +- 0.274 | 0.957 +- 0.086 | 0.954 | 1: 1.770 / 0.954 | 0.838 +- 0.116 | 7.6 +- 0.5 | 0.554 | 0.840 |
| C-E-k3e-03 | 10 | 0.953 +- 0.069 | 1.056 +- 0.238 | 0.935 | 0: - / 0.953 | 0.821 +- 0.083 | 4.2 +- 0.8 | 0.753 | 0.640 |
| B-E-k1e-02 | 10 | 1.039 +- 0.268 | 0.957 +- 0.086 | 0.969 | 1: 1.771 / 0.958 | 0.847 +- 0.105 | 7.6 +- 0.5 | 0.564 | 0.860 |
| C-E-k1e-02 | 10 | 0.953 +- 0.069 | 1.056 +- 0.238 | 0.935 | 0: - / 0.953 | 0.821 +- 0.083 | 4.2 +- 0.8 | 0.753 | 0.640 |
| B-E-k3e-02 | 10 | 1.115 +- 0.313 | 0.957 +- 0.086 | 0.974 | 2: 1.700 / 0.968 | 0.826 +- 0.083 | 6.8 +- 0.8 | 0.618 | 0.840 |
| C-E-k3e-02 | 10 | 0.953 +- 0.069 | 1.056 +- 0.238 | 0.935 | 0: - / 0.953 | 0.821 +- 0.083 | 4.2 +- 0.8 | 0.753 | 0.640 |

C-E is reproduced within the noise of 10 runs (0.962 against 1.056).  B-E matches only in the median (0.957 against the paper's mean 0.957): seed 9 is 2.777 and lifts the mean to 1.123.  **RRA's Table 1 mean is not reproduced** (1.499 against 1.048), although its restarts, precision and recall are the paper's: 7 of our 10 runs redraw theta from [3, 21] while the truth is 30 min and average 1.746, the others 0.923; why our runs do so more often than the paper's mean allows is not known.  The -k rows are the variants of profile markov_q_sweep; Table 1 does not name its variant, so every B- (C-) row is set against the same Table 1 value.  The paper's +- are the standard deviations over its 10 plant-simulation runs as printed in Table 1; ours are sample standard deviations over 10 seeds.

Note: B-E and RRA keep at most 5 experts (_prune_keep_anchor) and the runner's posterior mean (_aggregate_particles) sums the kept experts' masses without renormalising them, so the estimate shrinks towards the standardisation mean 15.59 min.  In the runs looked at (seed 0 of the paper's stream, two splits of P20, one of R20, one of R4) the kept mass falls to about 0.98-0.99 and the shift reaches about 0.1-0.2 min, always towards 15.6 min; it raises B-E's RMSE there by 0.003-0.011 min with the true change points (RRA's by up to 0.008).  This is their code, left unchanged; C-E has one expert and is not affected, so C-E is the cleanest matched-noise row.

## Details, arm P20: plant1, 20 rows per batch, v5.8 streams

30 runs common to every method (recall methods: 30 runs in all).  

| method | RMSE, all batches | MAE, all batches | early MAE, first visits | early MAE, revisits | MAE, n > 3 | veto - method, RMSE (per seed) | veto - method, MAE |
|---|---|---|---|---|---|---|---|
| flat | 0.641 | 0.528 | 0.507 | - | 0.515 | +0.000 (+0.000 / +0.000 / +0.000) | +0.000 |
| original | 0.641 | 0.528 | 0.507 | - | 0.515 | -0.000 (-0.000 / -0.000 / -0.000) | -0.000 |
| veto | 0.641 | 0.528 | 0.507 | - | 0.515 |  |  |
| B-E, prior [3, 21], detect | 1.211 | 0.809 | 1.180 | - | 0.675 | -0.570 (-0.341 / -0.517 / -0.851) | -0.281 |
| B-E, prior [1, 30], detect | 0.851 | 0.644 | 0.811 | - | 0.570 | -0.210 (-0.205 / -0.234 / -0.190) | -0.116 |
| B-E, prior [3, 21], oracle | 2.146 | 1.219 | 1.833 | - | 1.028 | -1.505 (-1.495 / -1.515 / -1.505) | -0.691 |
| B-E, prior [1, 30], oracle | 0.709 | 0.569 | 0.511 | - | 0.570 | -0.067 (-0.056 / -0.069 / -0.078) | -0.041 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.669 | 0.548 | 0.507 | - | 0.544 | -0.028 (-0.022 / -0.033 / -0.030) | -0.020 |
| C-E, prior [3, 21], detect | 0.984 | 0.683 | 1.003 | - | 0.560 | -0.342 (-0.358 / -0.292 / -0.377) | -0.155 |
| C-E, prior [1, 30], detect | 0.854 | 0.636 | 0.809 | - | 0.560 | -0.213 (-0.179 / -0.220 / -0.241) | -0.108 |
| C-E, prior [3, 21], oracle | 1.720 | 0.893 | 1.824 | - | 0.566 | -1.079 (-1.068 / -1.096 / -1.072) | -0.365 |
| C-E, prior [1, 30], oracle | 0.696 | 0.560 | 0.510 | - | 0.557 | -0.055 (-0.046 / -0.057 / -0.061) | -0.032 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.662 | 0.543 | 0.510 | - | 0.535 | -0.021 (-0.016 / -0.025 / -0.021) | -0.015 |
| RRA, prior [3, 21], detect | 1.336 | 0.811 | 1.424 | - | 0.591 | -0.695 (-0.712 / -0.727 / -0.645) | -0.283 |
| RRA, prior [1, 30], detect | 0.850 | 0.640 | 0.825 | - | 0.560 | -0.209 (-0.184 / -0.203 / -0.239) | -0.113 |
| RRA, prior [3, 21], oracle | 1.727 | 0.902 | 1.836 | - | 0.574 | -1.086 (-1.077 / -1.096 / -1.084) | -0.374 |
| RRA, prior [1, 30], oracle | 0.701 | 0.562 | 0.509 | - | 0.561 | -0.060 (-0.049 / -0.058 / -0.073) | -0.034 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.666 | 0.546 | 0.509 | - | 0.540 | -0.025 (-0.021 / -0.025 / -0.027) | -0.018 |

From the published configuration to the veto, one change at a time (the columns add up):

| method | metric | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto | steps 1 and 2 in the other order (restarts, then prior) |
|---|---|---|---|---|---|---|---|---|---|
| B-E | rmse | 1.211 | -0.360 | -0.142 | -0.039 | -0.028 | +0.000 | 0.641 | +0.935, then -1.438 |
| B-E | mae | 0.809 | -0.165 | -0.075 | -0.021 | -0.020 | +0.000 | 0.528 | +0.410, then -0.650 |
| C-E | rmse | 0.984 | -0.129 | -0.159 | -0.034 | -0.021 | +0.000 | 0.641 | +0.736, then -1.024 |
| C-E | mae | 0.683 | -0.047 | -0.077 | -0.017 | -0.015 | +0.000 | 0.528 | +0.209, then -0.333 |
| RRA | rmse | 1.336 | -0.486 | -0.149 | -0.035 | -0.025 | +0.000 | 0.641 | +0.391, then -1.026 |
| RRA | mae | 0.811 | -0.170 | -0.079 | -0.016 | -0.018 | +0.000 | 0.528 | +0.091, then -0.340 |

By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside both priors):

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | RMSE 5-20 min |
|---|---|---|---|---|---|---|---|
| flat | 0.663 / 0.818 | 0.221 / 0.215 | 0.258 / 0.271 | 0.285 / 0.294 | 0.695 / 0.682 | 1.045 / 1.073 | 0.467 |
| original | 0.663 / 0.818 | 0.221 / 0.215 | 0.258 / 0.271 | 0.285 / 0.294 | 0.696 / 0.683 | 1.045 / 1.073 | 0.467 |
| veto | 0.663 / 0.818 | 0.221 / 0.215 | 0.258 / 0.271 | 0.285 / 0.294 | 0.695 / 0.682 | 1.045 / 1.073 | 0.467 |
| B-E, prior [3, 21], detect | 0.811 / 0.824 | 0.328 / 0.502 | 0.420 / 0.801 | 0.374 / 0.576 | 1.019 / 1.703 | 1.901 / 2.321 | 0.732 |
| B-E, prior [1, 30], detect | 0.825 / 0.845 | 0.385 / 0.679 | 0.390 / 0.702 | 0.339 / 0.449 | 0.766 / 0.853 | 1.162 / 1.373 | 0.735 |
| B-E, prior [3, 21], oracle | 0.811 / 0.824 | 0.247 / 0.231 | 0.268 / 0.287 | 0.295 / 0.294 | 1.127 / 2.052 | 4.566 / 6.302 | 0.567 |
| B-E, prior [1, 30], oracle | 0.813 / 0.845 | 0.246 / 0.228 | 0.267 / 0.284 | 0.296 / 0.297 | 0.719 / 0.691 | 1.073 / 1.055 | 0.570 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.721 / 0.815 | 0.240 / 0.213 | 0.252 / 0.269 | 0.291 / 0.292 | 0.710 / 0.681 | 1.075 / 1.080 | 0.502 |
| C-E, prior [3, 21], detect | 0.801 / 0.819 | 0.277 / 0.324 | 0.401 / 0.730 | 0.292 / 0.312 | 0.982 / 1.613 | 1.347 / 2.035 | 0.646 |
| C-E, prior [1, 30], detect | 0.812 / 0.836 | 0.276 / 0.321 | 0.403 / 0.733 | 0.290 / 0.302 | 0.785 / 0.959 | 1.252 / 1.728 | 0.654 |
| C-E, prior [3, 21], oracle | 0.798 / 0.819 | 0.247 / 0.228 | 0.267 / 0.283 | 0.286 / 0.299 | 1.101 / 2.006 | 2.657 / 6.301 | 0.559 |
| C-E, prior [1, 30], oracle | 0.805 / 0.836 | 0.247 / 0.227 | 0.266 / 0.281 | 0.287 / 0.301 | 0.705 / 0.688 | 1.048 / 1.053 | 0.564 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.728 / 0.814 | 0.246 / 0.226 | 0.256 / 0.271 | 0.281 / 0.293 | 0.696 / 0.682 | 1.051 / 1.079 | 0.505 |
| RRA, prior [3, 21], detect | 0.805 / 0.824 | 0.324 / 0.492 | 0.384 / 0.671 | 0.339 / 0.475 | 0.983 / 1.575 | 2.029 / 3.909 | 0.688 |
| RRA, prior [1, 30], detect | 0.814 / 0.845 | 0.404 / 0.756 | 0.388 / 0.678 | 0.349 / 0.503 | 0.781 / 0.932 | 1.106 / 1.254 | 0.749 |
| RRA, prior [3, 21], oracle | 0.805 / 0.824 | 0.248 / 0.232 | 0.269 / 0.289 | 0.286 / 0.294 | 1.121 / 2.039 | 2.681 / 6.326 | 0.563 |
| RRA, prior [1, 30], oracle | 0.814 / 0.845 | 0.247 / 0.231 | 0.267 / 0.284 | 0.285 / 0.293 | 0.709 / 0.685 | 1.048 / 1.052 | 0.571 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.726 / 0.815 | 0.240 / 0.219 | 0.255 / 0.274 | 0.285 / 0.289 | 0.706 / 0.682 | 1.063 / 1.082 | 0.503 |

Mean signed error by level:

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| flat | -0.583 | -0.106 | -0.258 | -0.285 | -0.695 | -1.045 |
| original | -0.583 | -0.106 | -0.258 | -0.285 | -0.696 | -1.045 |
| veto | -0.583 | -0.106 | -0.258 | -0.285 | -0.695 | -1.045 |
| B-E, prior [3, 21], detect | -0.557 | -0.199 | -0.420 | -0.374 | -1.019 | -1.901 |
| B-E, prior [1, 30], detect | -0.573 | -0.262 | -0.390 | -0.339 | -0.766 | -1.162 |
| B-E, prior [3, 21], oracle | -0.555 | -0.112 | -0.268 | -0.295 | -1.127 | -4.566 |
| B-E, prior [1, 30], oracle | -0.565 | -0.111 | -0.267 | -0.296 | -0.719 | -1.073 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.601 | -0.113 | -0.252 | -0.291 | -0.710 | -1.075 |
| C-E, prior [3, 21], detect | -0.543 | -0.149 | -0.401 | -0.292 | -0.982 | -1.347 |
| C-E, prior [1, 30], detect | -0.558 | -0.145 | -0.403 | -0.290 | -0.785 | -1.252 |
| C-E, prior [3, 21], oracle | -0.546 | -0.114 | -0.267 | -0.286 | -1.101 | -2.657 |
| C-E, prior [1, 30], oracle | -0.552 | -0.114 | -0.266 | -0.287 | -0.705 | -1.048 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.602 | -0.116 | -0.255 | -0.281 | -0.696 | -1.051 |
| RRA, prior [3, 21], detect | -0.552 | -0.198 | -0.384 | -0.339 | -0.983 | -2.029 |
| RRA, prior [1, 30], detect | -0.563 | -0.285 | -0.388 | -0.349 | -0.781 | -1.106 |
| RRA, prior [3, 21], oracle | -0.552 | -0.113 | -0.269 | -0.286 | -1.121 | -2.681 |
| RRA, prior [1, 30], oracle | -0.563 | -0.114 | -0.267 | -0.285 | -0.709 | -1.048 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -0.602 | -0.118 | -0.254 | -0.285 | -0.706 | -1.063 |

Particles and the prior range (means over the runs):

| method | particles from / to, whole run | restarts: all / that redraw theta | true changes with a restart in 3 batches: theta redrawn / any | abs. error at 25 min: n = 1 / 2 / 3 / last batch | at 30 min | largest particle at 25, 30 min | share of batches with most mass outside the prior, 25, 30 min |
|---|---|---|---|---|---|---|---|
| B-E, prior [3, 21], detect | -0.3 to 32.3 | 8.6 / 4.4 | 0.55 / 0.80 | 3.24 / 1.11 / 0.75 / 0.76 | 3.63 / 1.92 / 1.41 / 1.44 | 27.8, 32.3 | 0.96, 0.97 |
| B-E, prior [1, 30], detect | -0.6 to 32.6 | 8.1 / 4.7 | 0.72 / 0.79 | 1.15 / 0.72 / 0.69 / 0.77 | 1.96 / 1.13 / 1.02 / 1.08 | 27.9, 32.6 | 0.00, 0.00 |
| B-E, prior [3, 21], oracle | -0.3 to 32.3 | 5.0 / 5.0 | 1.00 / 1.00 | 4.02 / 1.37 / 0.77 / 0.75 | 9.02 / 6.26 / 3.63 / 4.02 | 27.8, 32.3 | 0.93, 0.92 |
| B-E, prior [1, 30], oracle | -0.7 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.69 / 0.68 / 0.70 / 0.74 | 1.10 / 1.04 / 1.03 / 1.06 | 27.9, 32.7 | 0.00, 0.00 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.1 to 32.8 | 5.0 / 5.0 | 1.00 / 1.00 | 0.68 / 0.67 / 0.68 / 0.73 | 1.14 / 1.06 / 1.04 / 1.05 | 28.1, 32.8 | 0.00, 0.00 |
| C-E, prior [3, 21], detect | 0.1 to 32.5 | 4.5 / 4.5 | 0.58 / 0.58 | 3.12 / 1.01 / 0.71 / 0.75 | 3.29 / 1.58 / 1.23 / 1.07 | 27.6, 32.5 | 0.97, 1.00 |
| C-E, prior [1, 30], detect | 0.1 to 32.4 | 4.4 / 4.4 | 0.59 / 0.59 | 1.46 / 0.73 / 0.68 / 0.75 | 2.90 / 1.23 / 1.05 / 1.06 | 27.7, 32.4 | 0.00, 0.00 |
| C-E, prior [3, 21], oracle | 0.1 to 32.3 | 5.0 / 5.0 | 1.00 / 1.00 | 4.03 / 1.26 / 0.73 / 0.74 | 9.02 / 6.29 / 3.60 / 1.06 | 27.6, 32.3 | 0.91, 0.94 |
| C-E, prior [1, 30], oracle | 0.1 to 32.5 | 5.0 / 5.0 | 1.00 / 1.00 | 0.70 / 0.68 / 0.68 / 0.74 | 1.10 / 1.04 / 1.02 / 1.06 | 27.6, 32.5 | 0.00, 0.00 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.1 to 32.3 | 5.0 / 5.0 | 1.00 / 1.00 | 0.69 / 0.68 / 0.68 / 0.73 | 1.14 / 1.06 / 1.04 / 1.05 | 27.6, 32.3 | 0.00, 0.00 |
| RRA, prior [3, 21], detect | -0.3 to 32.5 | 5.2 / 2.9 | 0.57 / 1.00 | 3.02 / 0.98 / 0.72 / 0.75 | 4.16 / 4.46 / 3.11 / 1.08 | 27.8, 32.5 | 0.97, 0.96 |
| RRA, prior [1, 30], detect | -0.7 to 32.6 | 5.3 / 3.8 | 0.73 / 1.00 | 1.43 / 0.68 / 0.68 / 0.75 | 1.70 / 1.04 / 1.02 / 1.05 | 27.9, 32.6 | 0.00, 0.00 |
| RRA, prior [3, 21], oracle | -0.3 to 32.5 | 5.0 / 5.0 | 1.00 / 1.00 | 4.02 / 1.35 / 0.75 / 0.75 | 9.01 / 6.31 / 3.66 / 1.07 | 27.8, 32.5 | 0.92, 0.94 |
| RRA, prior [1, 30], oracle | -0.7 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.69 / 0.68 / 0.68 / 0.75 | 1.09 / 1.04 / 1.02 / 1.05 | 27.9, 32.7 | 0.00, 0.00 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -1.2 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.69 / 0.67 / 0.69 / 0.73 | 1.14 / 1.06 / 1.04 / 1.05 | 28.1, 32.7 | 0.00, 0.00 |

## Details, arm PAPER: the paper's own stream (mode 1 in its original order); seeds = particle noise only

10 runs common to every method (recall methods: 10 runs in all).  

| method | RMSE, all batches | MAE, all batches | early MAE, first visits | early MAE, revisits | MAE, n > 3 | veto - method, RMSE (per seed) | veto - method, MAE |
|---|---|---|---|---|---|---|---|
| flat | 0.695 | 0.555 | 0.476 | - | 0.512 | +0.000 (+0.000 to +0.000) | +0.000 |
| original | 0.695 | 0.554 | 0.476 | - | 0.512 | +0.000 (-0.002 to +0.002) | +0.000 |
| veto | 0.695 | 0.555 | 0.476 | - | 0.512 |  |  |
| B-E, prior [3, 21], detect | 1.123 | 0.776 | 1.123 | - | 0.621 | -0.428 (-2.083 to -0.152) | -0.222 |
| B-E, prior [1, 30], detect | 0.948 | 0.705 | 0.990 | - | 0.538 | -0.253 (-0.301 to -0.213) | -0.151 |
| B-E, prior [3, 21], oracle | 2.119 | 1.203 | 1.810 | - | 0.985 | -1.424 (-1.498 to -1.327) | -0.649 |
| B-E, prior [1, 30], oracle | 0.728 | 0.579 | 0.482 | - | 0.539 | -0.033 (-0.042 to -0.024) | -0.024 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.710 | 0.568 | 0.486 | - | 0.528 | -0.015 (-0.026 to -0.004) | -0.013 |
| C-E, prior [3, 21], detect | 0.962 | 0.688 | 1.032 | - | 0.527 | -0.267 (-0.349 to -0.174) | -0.133 |
| C-E, prior [1, 30], detect | 0.914 | 0.668 | 0.872 | - | 0.528 | -0.219 (-0.296 to -0.118) | -0.114 |
| C-E, prior [3, 21], oracle | 1.714 | 0.890 | 1.817 | - | 0.535 | -1.018 (-1.078 to -0.969) | -0.335 |
| C-E, prior [1, 30], oracle | 0.718 | 0.570 | 0.481 | - | 0.527 | -0.023 (-0.032 to -0.016) | -0.015 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.701 | 0.561 | 0.491 | - | 0.517 | -0.006 (-0.014 to +0.004) | -0.006 |
| RRA, prior [3, 21], detect | 1.499 | 0.862 | 1.578 | - | 0.581 | -0.804 (-1.160 to -0.199) | -0.308 |
| RRA, prior [1, 30], detect | 0.877 | 0.656 | 0.811 | - | 0.532 | -0.181 (-0.332 to -0.094) | -0.102 |
| RRA, prior [3, 21], oracle | 1.700 | 0.889 | 1.790 | - | 0.544 | -1.005 (-1.072 to -0.942) | -0.335 |
| RRA, prior [1, 30], oracle | 0.722 | 0.573 | 0.484 | - | 0.530 | -0.027 (-0.034 to -0.017) | -0.019 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.708 | 0.566 | 0.492 | - | 0.524 | -0.013 (-0.022 to -0.005) | -0.012 |

From the published configuration to the veto, one change at a time (the columns add up):

| method | metric | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto | steps 1 and 2 in the other order (restarts, then prior) |
|---|---|---|---|---|---|---|---|---|---|
| B-E | rmse | 1.123 | -0.175 | -0.220 | -0.018 | -0.015 | +0.000 | 0.695 | +0.996, then -1.391 |
| B-E | mae | 0.776 | -0.071 | -0.127 | -0.011 | -0.013 | +0.000 | 0.555 | +0.427, then -0.625 |
| C-E | rmse | 0.962 | -0.048 | -0.196 | -0.016 | -0.006 | +0.000 | 0.695 | +0.752, then -0.996 |
| C-E | mae | 0.688 | -0.020 | -0.098 | -0.009 | -0.006 | +0.000 | 0.555 | +0.202, then -0.320 |
| RRA | rmse | 1.499 | -0.623 | -0.155 | -0.014 | -0.013 | +0.000 | 0.695 | +0.201, then -0.978 |
| RRA | mae | 0.862 | -0.206 | -0.083 | -0.007 | -0.012 | +0.000 | 0.555 | +0.027, then -0.316 |

By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside both priors):

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | RMSE 5-20 min |
|---|---|---|---|---|---|---|---|
| flat | 0.829 / 1.546 | 0.228 / 0.159 | 0.246 / 0.230 | 0.283 / 0.230 | 0.701 / 0.730 | 1.041 / 1.030 | 0.574 |
| original | 0.829 / 1.546 | 0.228 / 0.159 | 0.246 / 0.230 | 0.283 / 0.230 | 0.700 / 0.730 | 1.041 / 1.030 | 0.574 |
| veto | 0.829 / 1.546 | 0.228 / 0.159 | 0.246 / 0.230 | 0.283 / 0.230 | 0.701 / 0.730 | 1.041 / 1.030 | 0.574 |
| B-E, prior [3, 21], detect | 0.765 / 1.223 | 0.335 / 0.429 | 0.392 / 0.696 | 0.402 / 0.596 | 0.980 / 1.636 | 1.785 / 2.258 | 0.682 |
| B-E, prior [1, 30], detect | 0.891 / 1.620 | 0.557 / 1.176 | 0.379 / 0.647 | 0.423 / 0.671 | 0.789 / 0.995 | 1.194 / 1.463 | 0.875 |
| B-E, prior [3, 21], oracle | 0.765 / 1.223 | 0.259 / 0.177 | 0.260 / 0.247 | 0.294 / 0.230 | 1.117 / 2.075 | 4.524 / 6.320 | 0.501 |
| B-E, prior [1, 30], oracle | 0.875 / 1.620 | 0.261 / 0.177 | 0.258 / 0.245 | 0.294 / 0.229 | 0.711 / 0.737 | 1.072 / 1.021 | 0.612 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.810 / 1.531 | 0.253 / 0.166 | 0.243 / 0.242 | 0.297 / 0.232 | 0.720 / 0.707 | 1.082 / 1.083 | 0.576 |
| C-E, prior [3, 21], detect | 0.756 / 1.215 | 0.255 / 0.168 | 0.552 / 1.227 | 0.282 / 0.225 | 0.989 / 1.691 | 1.293 / 1.848 | 0.691 |
| C-E, prior [1, 30], detect | 0.874 / 1.617 | 0.255 / 0.169 | 0.551 / 1.226 | 0.284 / 0.223 | 0.790 / 1.026 | 1.255 / 1.714 | 0.773 |
| C-E, prior [3, 21], oracle | 0.756 / 1.215 | 0.256 / 0.168 | 0.258 / 0.246 | 0.283 / 0.232 | 1.113 / 2.102 | 2.672 / 6.337 | 0.495 |
| C-E, prior [1, 30], oracle | 0.874 / 1.617 | 0.256 / 0.169 | 0.260 / 0.251 | 0.280 / 0.226 | 0.705 / 0.734 | 1.044 / 1.025 | 0.608 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.808 / 1.525 | 0.255 / 0.175 | 0.245 / 0.245 | 0.285 / 0.234 | 0.710 / 0.720 | 1.062 / 1.080 | 0.572 |
| RRA, prior [3, 21], detect | 0.766 / 1.223 | 0.338 / 0.429 | 0.300 / 0.394 | 0.378 / 0.543 | 0.967 / 1.585 | 2.423 / 4.940 | 0.617 |
| RRA, prior [1, 30], detect | 0.885 / 1.620 | 0.336 / 0.427 | 0.307 / 0.413 | 0.400 / 0.612 | 0.786 / 1.001 | 1.222 / 1.604 | 0.727 |
| RRA, prior [3, 21], oracle | 0.766 / 1.223 | 0.255 / 0.171 | 0.254 / 0.246 | 0.286 / 0.231 | 1.112 / 2.068 | 2.663 / 6.235 | 0.498 |
| RRA, prior [1, 30], oracle | 0.885 / 1.620 | 0.255 / 0.172 | 0.250 / 0.237 | 0.285 / 0.226 | 0.712 / 0.751 | 1.052 / 1.032 | 0.610 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.815 / 1.531 | 0.254 / 0.177 | 0.250 / 0.246 | 0.287 / 0.230 | 0.721 / 0.726 | 1.071 / 1.081 | 0.576 |

Mean signed error by level:

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| flat | -0.829 | -0.126 | -0.246 | -0.283 | -0.701 | -1.041 |
| original | -0.829 | -0.126 | -0.246 | -0.283 | -0.700 | -1.041 |
| veto | -0.829 | -0.126 | -0.246 | -0.283 | -0.701 | -1.041 |
| B-E, prior [3, 21], detect | -0.460 | -0.229 | -0.392 | -0.402 | -0.980 | -1.785 |
| B-E, prior [1, 30], detect | -0.573 | -0.466 | -0.379 | -0.423 | -0.789 | -1.194 |
| B-E, prior [3, 21], oracle | -0.460 | -0.150 | -0.260 | -0.294 | -1.117 | -4.524 |
| B-E, prior [1, 30], oracle | -0.571 | -0.150 | -0.258 | -0.294 | -0.711 | -1.072 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.686 | -0.148 | -0.243 | -0.297 | -0.720 | -1.082 |
| C-E, prior [3, 21], detect | -0.457 | -0.147 | -0.552 | -0.282 | -0.989 | -1.293 |
| C-E, prior [1, 30], detect | -0.575 | -0.145 | -0.551 | -0.284 | -0.790 | -1.255 |
| C-E, prior [3, 21], oracle | -0.457 | -0.145 | -0.258 | -0.283 | -1.113 | -2.672 |
| C-E, prior [1, 30], oracle | -0.575 | -0.145 | -0.260 | -0.280 | -0.705 | -1.044 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.682 | -0.143 | -0.245 | -0.285 | -0.710 | -1.062 |
| RRA, prior [3, 21], detect | -0.461 | -0.231 | -0.300 | -0.378 | -0.967 | -2.423 |
| RRA, prior [1, 30], detect | -0.582 | -0.233 | -0.307 | -0.400 | -0.786 | -1.222 |
| RRA, prior [3, 21], oracle | -0.461 | -0.145 | -0.254 | -0.286 | -1.112 | -2.663 |
| RRA, prior [1, 30], oracle | -0.582 | -0.145 | -0.250 | -0.285 | -0.712 | -1.052 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -0.691 | -0.146 | -0.250 | -0.287 | -0.721 | -1.071 |

Particles and the prior range (means over the runs):

| method | particles from / to, whole run | restarts: all / that redraw theta | true changes with a restart in 3 batches: theta redrawn / any | abs. error at 25 min: n = 1 / 2 / 3 / last batch | at 30 min | largest particle at 25, 30 min | share of batches with most mass outside the prior, 25, 30 min |
|---|---|---|---|---|---|---|---|
| B-E, prior [3, 21], detect | 0.3 to 32.2 | 8.0 / 4.2 | 0.54 / 0.76 | 2.72 / 1.27 / 0.92 / 0.77 | 3.51 / 2.03 / 1.24 / 1.24 | 27.9, 32.2 | 0.96, 0.97 |
| B-E, prior [1, 30], detect | -0.9 to 32.6 | 9.1 / 3.7 | 0.50 / 0.66 | 1.44 / 0.74 / 0.80 / 0.79 | 2.02 / 1.44 / 0.93 / 0.93 | 28.1, 32.6 | 0.00, 0.00 |
| B-E, prior [3, 21], oracle | 0.3 to 32.4 | 5.0 / 5.0 | 1.00 / 1.00 | 4.02 / 1.36 / 0.84 / 0.77 | 9.02 / 6.33 / 3.61 / 4.23 | 27.9, 32.4 | 0.93, 0.95 |
| B-E, prior [1, 30], oracle | -0.9 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.75 / 0.68 / 0.78 / 0.77 | 0.85 / 1.31 / 0.90 / 0.89 | 28.0, 32.7 | 0.00, 0.00 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.2 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.71 / 0.68 / 0.73 / 0.75 | 0.93 / 1.24 / 1.08 / 1.04 | 28.2, 32.7 | 0.00, 0.00 |
| C-E, prior [3, 21], detect | 0.5 to 32.5 | 4.2 / 4.2 | 0.64 / 0.64 | 3.19 / 1.08 / 0.80 / 0.77 | 3.06 / 1.54 / 0.94 / 0.87 | 27.6, 32.5 | 0.97, 1.00 |
| C-E, prior [1, 30], detect | -0.7 to 32.4 | 4.2 / 4.2 | 0.64 / 0.64 | 1.53 / 0.75 / 0.80 / 0.78 | 2.69 / 1.50 / 0.95 / 0.88 | 27.6, 32.4 | 0.00, 0.00 |
| C-E, prior [3, 21], oracle | 0.5 to 32.2 | 5.0 / 5.0 | 1.00 / 1.00 | 4.03 / 1.44 / 0.84 / 0.76 | 9.03 / 6.35 / 3.63 / 0.89 | 27.6, 32.2 | 0.93, 0.93 |
| C-E, prior [1, 30], oracle | -0.7 to 32.3 | 5.0 / 5.0 | 1.00 / 1.00 | 0.72 / 0.70 / 0.78 / 0.77 | 0.85 / 1.32 / 0.91 / 0.89 | 27.6, 32.3 | 0.00, 0.00 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.0 to 32.3 | 5.0 / 5.0 | 1.00 / 1.00 | 0.73 / 0.68 / 0.75 / 0.74 | 0.93 / 1.24 / 1.08 / 1.05 | 27.7, 32.3 | 0.00, 0.00 |
| RRA, prior [3, 21], detect | 0.3 to 32.4 | 5.0 / 3.3 | 0.66 / 1.00 | 2.90 / 1.03 / 0.82 / 0.80 | 3.40 / 6.78 / 4.64 / 0.92 | 27.9, 32.4 | 0.98, 0.96 |
| RRA, prior [1, 30], detect | -0.9 to 32.6 | 5.0 / 4.1 | 0.82 / 1.00 | 1.53 / 0.69 / 0.79 / 0.78 | 2.54 / 1.35 / 0.92 / 0.88 | 27.9, 32.6 | 0.00, 0.00 |
| RRA, prior [3, 21], oracle | 0.3 to 32.5 | 5.0 / 5.0 | 1.00 / 1.00 | 4.02 / 1.32 / 0.86 / 0.77 | 9.02 / 6.17 / 3.51 / 0.93 | 27.8, 32.5 | 0.93, 0.92 |
| RRA, prior [1, 30], oracle | -0.9 to 32.7 | 5.0 / 5.0 | 1.00 / 1.00 | 0.74 / 0.71 / 0.81 / 0.76 | 0.87 / 1.32 / 0.91 / 0.91 | 27.9, 32.7 | 0.00, 0.00 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -1.2 to 32.6 | 5.0 / 5.0 | 1.00 / 1.00 | 0.74 / 0.69 / 0.75 / 0.74 | 0.93 / 1.24 / 1.08 / 1.06 | 28.2, 32.6 | 0.00, 0.00 |

## Details, arm R4: plant1-replay, 4 rows per batch, v5.8 streams

18 runs common to every method (recall methods: 30 runs in all).  (x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  R4: 4 rows per batch (the paper: 20), segments of 12 batches, levels in random order: consecutive levels differ by up to 25 min (5 min on the paper's stream).  C-BRPC's detector cannot alarm before the 5th batch after its last restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum (2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the six levels (25 and 30 min).

| method | RMSE, all batches | MAE, all batches | early MAE, first visits | early MAE, revisits | MAE, n > 3 | veto - method, RMSE (per seed) | veto - method, MAE |
|---|---|---|---|---|---|---|---|
| flat | 0.775 | 0.607 | 0.659 | 0.656 | 0.588 | -0.040 (-0.034 / -0.047 / -0.038) | -0.026 |
| original | 0.738 | 0.581 | 0.675 | 0.558 | 0.578 | -0.002 (-0.003 / -0.005 / +0.000) | -0.001 |
| veto | 0.735 | 0.581 | 0.659 | 0.558 | 0.578 |  |  |
| B-E, prior [3, 21], detect | 4.009 | 1.900 | 3.606 | 3.703 | 1.331 | -3.273 (-3.382 / -3.515 / -2.923) | -1.319 |
| B-E, prior [1, 30], detect | 2.970 | 1.112 | 2.323 | 2.608 | 0.655 | -2.235 (-2.076 / -2.698 / -1.932) | -0.531 |
| B-E, prior [3, 21], oracle | 2.062 | 1.193 | 1.929 | 1.813 | 0.978 | -1.327 (-1.241 / -1.402 / -1.338) | -0.612 |
| B-E, prior [1, 30], oracle | 0.870 | 0.667 | 0.675 | 0.682 | 0.658 | -0.134 (-0.114 / -0.174 / -0.116) | -0.086 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.788 | 0.622 | 0.668 | 0.671 | 0.605 | -0.052 (-0.049 / -0.060 / -0.049) | -0.042 |
| C-E, prior [3, 21], detect | 4.460 | 1.915 | 3.945 | 3.695 | 1.330 | -3.725 (-3.788 / -4.055 / -3.330) | -1.334 |
| C-E, prior [1, 30], detect | 3.570 | 1.317 | 3.001 | 2.464 | 0.919 | -2.834 (-2.965 / -2.713 / -2.826) | -0.737 |
| C-E, prior [3, 21], oracle | 2.000 | 1.025 | 1.994 | 1.824 | 0.746 | -1.265 (-0.933 / -1.626 / -1.234) | -0.444 |
| C-E, prior [1, 30], oracle | 0.841 | 0.651 | 0.682 | 0.677 | 0.638 | -0.105 (-0.108 / -0.116 / -0.092) | -0.070 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.780 | 0.615 | 0.673 | 0.669 | 0.596 | -0.044 (-0.042 / -0.046 / -0.045) | -0.035 |
| RRA, prior [3, 21], detect | 3.794 | 1.576 | 3.748 | 4.077 | 0.796 | -3.058 (-2.920 / -3.422 / -2.832) | -0.995 |
| RRA, prior [1, 30], detect | 3.378 | 1.311 | 2.883 | 3.376 | 0.690 | -2.642 (-2.652 / -3.094 / -2.182) | -0.730 |
| RRA, prior [3, 21], oracle | 1.790 | 0.973 | 1.904 | 1.823 | 0.684 | -1.055 (-0.950 / -1.140 / -1.074) | -0.393 |
| RRA, prior [1, 30], oracle | 0.844 | 0.657 | 0.679 | 0.676 | 0.647 | -0.109 (-0.108 / -0.128 / -0.091) | -0.076 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.784 | 0.620 | 0.669 | 0.670 | 0.602 | -0.049 (-0.051 / -0.057 / -0.039) | -0.039 |

From the published configuration to the veto, one change at a time (the columns add up):

| method | metric | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto | steps 1 and 2 in the other order (restarts, then prior) |
|---|---|---|---|---|---|---|---|---|---|
| B-E | rmse | 4.009 | -1.038 | -2.101 | -0.082 | -0.013 | -0.040 | 0.735 | -1.946, then -1.193 |
| B-E | mae | 1.900 | -0.788 | -0.445 | -0.044 | -0.016 | -0.026 | 0.581 | -0.707, then -0.526 |
| C-E | rmse | 4.460 | -0.890 | -2.729 | -0.061 | -0.005 | -0.040 | 0.735 | -2.460, then -1.159 |
| C-E | mae | 1.915 | -0.597 | -0.666 | -0.036 | -0.009 | -0.026 | 0.581 | -0.890, then -0.374 |
| RRA | rmse | 3.794 | -0.416 | -2.534 | -0.060 | -0.009 | -0.040 | 0.735 | -2.003, then -0.946 |
| RRA | mae | 1.576 | -0.265 | -0.654 | -0.037 | -0.013 | -0.026 | 0.581 | -0.603, then -0.316 |

By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside both priors):

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | RMSE 5-20 min |
|---|---|---|---|---|---|---|---|
| flat | 0.898 / 1.084 | 0.367 / 0.364 | 0.263 / 0.296 | 0.265 / 0.250 | 0.675 / 0.632 | 1.172 / 1.344 | 0.656 |
| original | 0.804 / 0.851 | 0.356 / 0.318 | 0.261 / 0.286 | 0.272 / 0.276 | 0.681 / 0.652 | 1.114 / 1.163 | 0.613 |
| veto | 0.805 / 0.852 | 0.356 / 0.318 | 0.261 / 0.286 | 0.272 / 0.273 | 0.682 / 0.657 | 1.108 / 1.142 | 0.613 |
| B-E, prior [3, 21], detect | 1.735 / 3.840 | 0.703 / 1.250 | 0.495 / 1.115 | 0.525 / 1.212 | 2.002 / 5.393 | 5.936 / 8.829 | 2.311 |
| B-E, prior [1, 30], detect | 1.664 / 3.521 | 0.647 / 1.090 | 0.433 / 0.866 | 0.522 / 1.205 | 1.507 / 3.847 | 1.897 / 4.352 | 2.147 |
| B-E, prior [3, 21], oracle | 1.033 / 1.046 | 0.469 / 0.431 | 0.287 / 0.296 | 0.288 / 0.274 | 1.175 / 2.439 | 3.906 / 6.548 | 0.754 |
| B-E, prior [1, 30], oracle | 1.145 / 1.362 | 0.469 / 0.429 | 0.293 / 0.307 | 0.288 / 0.274 | 0.712 / 0.665 | 1.094 / 1.114 | 0.831 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.895 / 1.155 | 0.425 / 0.401 | 0.267 / 0.291 | 0.272 / 0.250 | 0.697 / 0.624 | 1.178 / 1.324 | 0.669 |
| C-E, prior [3, 21], detect | 1.707 / 2.546 | 0.544 / 0.711 | 0.641 / 1.502 | 0.803 / 1.792 | 2.055 / 5.136 | 5.740 / 10.331 | 2.264 |
| C-E, prior [1, 30], detect | 1.189 / 1.370 | 0.474 / 0.438 | 0.610 / 1.332 | 0.899 / 1.835 | 1.880 / 4.415 | 2.853 / 5.695 | 1.666 |
| C-E, prior [3, 21], oracle | 1.015 / 1.042 | 0.468 / 0.432 | 0.291 / 0.299 | 0.280 / 0.276 | 1.263 / 2.497 | 2.830 / 6.613 | 0.745 |
| C-E, prior [1, 30], oracle | 1.107 / 1.342 | 0.470 / 0.432 | 0.295 / 0.312 | 0.281 / 0.274 | 0.689 / 0.666 | 1.064 / 1.114 | 0.801 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.903 / 1.150 | 0.421 / 0.399 | 0.270 / 0.293 | 0.266 / 0.251 | 0.681 / 0.629 | 1.151 / 1.328 | 0.671 |
| RRA, prior [3, 21], detect | 2.248 / 5.378 | 0.792 / 1.567 | 0.480 / 1.051 | 0.589 / 1.473 | 1.949 / 5.254 | 3.397 / 8.778 | 2.838 |
| RRA, prior [1, 30], detect | 1.997 / 4.657 | 1.046 / 2.498 | 0.499 / 1.117 | 0.535 / 1.265 | 1.692 / 4.537 | 2.094 / 4.964 | 2.657 |
| RRA, prior [3, 21], oracle | 1.012 / 1.041 | 0.470 / 0.428 | 0.291 / 0.298 | 0.284 / 0.275 | 1.174 / 2.448 | 2.608 / 6.561 | 0.745 |
| RRA, prior [1, 30], oracle | 1.093 / 1.338 | 0.471 / 0.431 | 0.295 / 0.311 | 0.286 / 0.270 | 0.705 / 0.668 | 1.091 / 1.111 | 0.794 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.884 / 1.146 | 0.424 / 0.401 | 0.268 / 0.298 | 0.273 / 0.253 | 0.695 / 0.624 | 1.173 / 1.322 | 0.665 |

Mean signed error by level:

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| flat | -0.657 | -0.030 | -0.249 | -0.263 | -0.675 | -1.172 |
| original | -0.616 | -0.033 | -0.251 | -0.272 | -0.681 | -1.114 |
| veto | -0.615 | -0.033 | -0.251 | -0.271 | -0.682 | -1.108 |
| B-E, prior [3, 21], detect | +0.467 | +0.203 | -0.417 | -0.519 | -2.002 | -5.936 |
| B-E, prior [1, 30], detect | +0.210 | +0.143 | -0.341 | -0.479 | -1.502 | -1.897 |
| B-E, prior [3, 21], oracle | -0.338 | -0.026 | -0.259 | -0.284 | -1.175 | -3.906 |
| B-E, prior [1, 30], oracle | -0.481 | -0.027 | -0.264 | -0.283 | -0.712 | -1.094 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.600 | -0.032 | -0.250 | -0.270 | -0.697 | -1.178 |
| C-E, prior [3, 21], detect | +0.418 | +0.031 | -0.557 | -0.752 | -2.051 | -5.740 |
| C-E, prior [1, 30], detect | -0.462 | -0.038 | -0.584 | -0.872 | -1.877 | -2.853 |
| C-E, prior [3, 21], oracle | -0.359 | -0.032 | -0.264 | -0.276 | -1.263 | -2.830 |
| C-E, prior [1, 30], oracle | -0.474 | -0.032 | -0.267 | -0.277 | -0.689 | -1.064 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.624 | -0.041 | -0.254 | -0.264 | -0.681 | -1.151 |
| RRA, prior [3, 21], detect | +0.979 | +0.312 | -0.409 | -0.577 | -1.948 | -3.397 |
| RRA, prior [1, 30], detect | +0.563 | +0.588 | -0.282 | -0.467 | -1.680 | -2.094 |
| RRA, prior [3, 21], oracle | -0.350 | -0.023 | -0.263 | -0.280 | -1.174 | -2.608 |
| RRA, prior [1, 30], oracle | -0.451 | -0.022 | -0.267 | -0.282 | -0.705 | -1.091 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -0.600 | -0.030 | -0.253 | -0.270 | -0.695 | -1.173 |

Particles and the prior range (means over the runs):

| method | particles from / to, whole run | restarts: all / that redraw theta | true changes with a restart in 3 batches: theta redrawn / any | abs. error at 25 min: n = 1 / 2 / 3 / last batch | at 30 min | largest particle at 25, 30 min | share of batches with most mass outside the prior, 25, 30 min |
|---|---|---|---|---|---|---|---|
| B-E, prior [3, 21], detect | -2.1 to 32.6 | 40.6 / 31.9 | 0.81 / 0.91 | 9.78 / 4.31 / 2.09 / 0.71 | 13.42 / 8.13 / 4.93 / 3.96 | 28.1, 32.3 | 0.87, 0.79 |
| B-E, prior [1, 30], detect | -2.8 to 33.5 | 32.5 / 25.0 | 0.87 / 0.92 | 8.04 / 2.71 / 0.79 / 0.71 | 8.87 / 3.00 / 1.18 / 1.08 | 28.8, 33.1 | 0.00, 0.00 |
| B-E, prior [3, 21], oracle | -2.1 to 32.8 | 23.0 / 23.0 | 1.00 / 1.00 | 4.31 / 2.02 / 0.99 / 0.70 | 9.29 / 6.56 / 3.80 / 2.75 | 28.1, 32.8 | 0.92, 0.92 |
| B-E, prior [1, 30], oracle | -2.9 to 33.0 | 23.0 / 23.0 | 1.00 / 1.00 | 0.63 / 0.67 / 0.69 / 0.69 | 1.15 / 1.10 / 1.09 / 1.04 | 28.8, 33.0 | 0.00, 0.00 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -2.5 to 33.0 | 23.0 / 23.0 | 1.00 / 1.00 | 0.58 / 0.63 / 0.66 / 0.70 | 1.52 / 1.26 / 1.19 / 1.05 | 30.6, 33.0 | 0.00, 0.00 |
| C-E, prior [3, 21], detect | -2.1 to 32.6 | 33.6 / 33.6 | 0.78 / 0.78 | 7.10 / 4.99 / 3.32 / 0.69 | 12.78 / 10.48 / 7.73 / 3.51 | 28.1, 32.5 | 0.87, 0.82 |
| C-E, prior [1, 30], detect | -2.3 to 32.6 | 30.8 / 30.8 | 0.83 / 0.83 | 5.01 / 4.55 / 3.69 / 0.69 | 6.80 / 5.60 / 4.69 / 1.04 | 28.1, 32.6 | 0.00, 0.00 |
| C-E, prior [3, 21], oracle | -1.7 to 32.5 | 23.0 / 23.0 | 1.00 / 1.00 | 4.30 / 1.94 / 1.25 / 0.69 | 9.28 / 6.58 / 3.98 / 1.41 | 27.8, 32.5 | 0.91, 0.93 |
| C-E, prior [1, 30], oracle | -1.7 to 32.5 | 23.0 / 23.0 | 1.00 / 1.00 | 0.63 / 0.68 / 0.69 / 0.68 | 1.15 / 1.10 / 1.09 / 1.04 | 28.2, 32.5 | 0.00, 0.00 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.9 to 32.6 | 23.0 / 23.0 | 1.00 / 1.00 | 0.59 / 0.64 / 0.67 / 0.70 | 1.53 / 1.27 / 1.19 / 1.06 | 29.8, 32.6 | 0.00, 0.00 |
| RRA, prior [3, 21], detect | -2.2 to 33.4 | 26.9 / 21.0 | 0.77 / 1.00 | 8.74 / 5.48 / 1.54 / 0.73 | 11.84 / 9.42 / 5.08 / 1.10 | 28.2, 32.6 | 0.88, 0.92 |
| RRA, prior [1, 30], detect | -3.1 to 33.3 | 26.6 / 21.1 | 0.80 / 1.00 | 7.53 / 4.78 / 1.30 / 0.69 | 7.80 / 5.26 / 1.84 / 1.07 | 29.2, 33.1 | 0.00, 0.00 |
| RRA, prior [3, 21], oracle | -2.4 to 32.7 | 23.0 / 23.0 | 1.00 / 1.00 | 4.32 / 2.03 / 1.00 / 0.70 | 9.29 / 6.63 / 3.76 / 1.08 | 28.1, 32.7 | 0.92, 0.93 |
| RRA, prior [1, 30], oracle | -3.1 to 33.0 | 23.0 / 23.0 | 1.00 / 1.00 | 0.64 / 0.68 / 0.69 / 0.69 | 1.14 / 1.10 / 1.09 / 1.05 | 28.7, 33.0 | 0.00, 0.00 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -2.5 to 33.1 | 23.0 / 23.0 | 1.00 / 1.00 | 0.58 / 0.63 / 0.66 / 0.70 | 1.52 / 1.26 / 1.19 / 1.05 | 30.4, 33.1 | 0.00, 0.00 |

## Secondary arm R20: plant1-replay, 20 rows per batch, v5.8 streams

9 runs common to every method (recall methods: 30 runs in all).  (x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  R20: segments of only 6 or 4 batches (the paper's stream: 10), levels in random order: consecutive levels differ by up to 25 min (5 min on the paper's stream).  C-BRPC's detector cannot alarm before the 5th batch after its last restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum (2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the six levels (25 and 30 min).

| method | RMSE, all batches | MAE, all batches | early MAE, first visits | early MAE, revisits | MAE, n > 3 | veto - method, RMSE (per seed) | veto - method, MAE |
|---|---|---|---|---|---|---|---|
| flat | 0.680 | 0.549 | 0.510 | 0.612 | 0.518 | -0.038 (-0.032 / -0.024 / -0.057) | -0.023 |
| original | 0.641 | 0.525 | 0.510 | 0.537 | 0.515 | +0.002 (+0.000 / +0.005 / +0.000) | +0.001 |
| veto | 0.643 | 0.526 | 0.510 | 0.540 | 0.515 |  |  |
| B-E, prior [3, 21], detect | 6.074 | 3.027 | 4.253 | 4.305 | 1.477 | -5.431 (-4.534 / -4.886 / -6.872) | -2.501 |
| B-E, prior [1, 30], detect | 5.280 | 2.192 | 3.555 | 3.373 | 0.644 | -4.637 (-3.928 / -4.568 / -5.416) | -1.666 |
| B-E, prior [3, 21], oracle | 2.527 | 1.414 | 1.637 | 1.702 | 1.030 | -1.884 (-1.823 / -1.898 / -1.931) | -0.887 |
| B-E, prior [1, 30], oracle | 0.724 | 0.571 | 0.520 | 0.615 | 0.555 | -0.081 (-0.057 / -0.100 / -0.087) | -0.045 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.693 | 0.554 | 0.512 | 0.604 | 0.535 | -0.051 (-0.047 / -0.043 / -0.062) | -0.028 |
| C-E, prior [3, 21], detect | 5.844 | 2.816 | 2.507 | 5.597 | 1.077 | -5.201 (-5.213 / -3.215 / -7.175) | -2.290 |
| C-E, prior [1, 30], detect | 6.038 | 2.762 | 1.919 | 5.853 | 1.229 | -5.395 (-6.583 / -2.551 / -7.052) | -2.235 |
| C-E, prior [3, 21], oracle | 2.336 | 1.234 | 1.650 | 1.707 | 0.576 | -1.693 (-1.637 / -1.740 / -1.703) | -0.708 |
| C-E, prior [1, 30], oracle | 0.719 | 0.570 | 0.526 | 0.616 | 0.548 | -0.076 (-0.054 / -0.095 / -0.080) | -0.044 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.696 | 0.555 | 0.512 | 0.606 | 0.535 | -0.053 (-0.048 / -0.049 / -0.062) | -0.029 |
| RRA, prior [3, 21], detect | 6.346 | 3.295 | 4.651 | 4.106 | 2.047 | -5.703 (-5.150 / -6.444 / -5.516) | -2.769 |
| RRA, prior [1, 30], detect | 6.844 | 3.421 | 5.093 | 4.015 | 2.272 | -6.202 (-5.982 / -6.303 / -6.320) | -2.894 |
| RRA, prior [3, 21], oracle | 2.343 | 1.238 | 1.653 | 1.698 | 0.584 | -1.700 (-1.682 / -1.705 / -1.713) | -0.712 |
| RRA, prior [1, 30], oracle | 0.721 | 0.569 | 0.522 | 0.614 | 0.549 | -0.079 (-0.056 / -0.099 / -0.081) | -0.042 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.692 | 0.554 | 0.516 | 0.601 | 0.534 | -0.050 (-0.045 / -0.041 / -0.064) | -0.028 |

From the published configuration to the veto, one change at a time (the columns add up):

| method | metric | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto | steps 1 and 2 in the other order (restarts, then prior) |
|---|---|---|---|---|---|---|---|---|---|
| B-E | rmse | 6.074 | -0.794 | -4.556 | -0.031 | -0.013 | -0.038 | 0.643 | -3.547, then -1.803 |
| B-E | mae | 3.027 | -0.835 | -1.621 | -0.016 | -0.006 | -0.023 | 0.526 | -1.614, then -0.843 |
| C-E | rmse | 5.844 | +0.194 | -5.319 | -0.023 | -0.015 | -0.038 | 0.643 | -3.508, then -1.617 |
| C-E | mae | 2.816 | -0.054 | -2.192 | -0.015 | -0.007 | -0.023 | 0.526 | -1.582, then -0.664 |
| RRA | rmse | 6.346 | +0.498 | -6.123 | -0.029 | -0.012 | -0.038 | 0.643 | -4.003, then -1.622 |
| RRA | mae | 3.295 | +0.125 | -2.852 | -0.015 | -0.005 | -0.023 | 0.526 | -2.057, then -0.669 |

By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside both priors):

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | RMSE 5-20 min |
|---|---|---|---|---|---|---|---|
| flat | 0.777 / 0.885 | 0.227 / 0.238 | 0.253 / 0.239 | 0.284 / 0.281 | 0.696 / 0.692 | 1.057 / 1.080 | 0.535 |
| original | 0.657 / 0.697 | 0.215 / 0.219 | 0.254 / 0.242 | 0.284 / 0.282 | 0.694 / 0.689 | 1.047 / 1.064 | 0.464 |
| veto | 0.662 / 0.706 | 0.216 / 0.219 | 0.254 / 0.242 | 0.284 / 0.282 | 0.694 / 0.689 | 1.047 / 1.064 | 0.467 |
| B-E, prior [3, 21], detect | 3.779 / 5.214 | 0.691 / 0.988 | 0.521 / 0.676 | 1.345 / 2.043 | 1.805 / 2.452 | 10.022 / 12.993 | 3.754 |
| B-E, prior [1, 30], detect | 3.695 / 5.301 | 1.080 / 1.641 | 1.005 / 1.486 | 1.713 / 2.660 | 0.883 / 0.996 | 4.777 / 7.265 | 4.391 |
| B-E, prior [3, 21], oracle | 0.831 / 0.903 | 0.250 / 0.253 | 0.265 / 0.252 | 0.293 / 0.286 | 1.515 / 2.035 | 5.328 / 6.288 | 0.591 |
| B-E, prior [1, 30], oracle | 0.858 / 0.943 | 0.244 / 0.247 | 0.263 / 0.253 | 0.292 / 0.284 | 0.710 / 0.704 | 1.058 / 1.058 | 0.609 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.781 / 0.869 | 0.244 / 0.250 | 0.254 / 0.243 | 0.282 / 0.281 | 0.699 / 0.688 | 1.067 / 1.073 | 0.555 |
| C-E, prior [3, 21], detect | 3.678 / 5.379 | 0.322 / 0.380 | 0.495 / 0.635 | 2.354 / 3.484 | 1.600 / 2.193 | 8.447 / 11.783 | 4.049 |
| C-E, prior [1, 30], detect | 3.709 / 5.692 | 0.310 / 0.358 | 0.772 / 1.070 | 4.034 / 5.222 | 1.929 / 2.338 | 5.816 / 8.022 | 4.677 |
| C-E, prior [3, 21], oracle | 0.836 / 0.904 | 0.254 / 0.260 | 0.270 / 0.262 | 0.288 / 0.289 | 1.499 / 2.031 | 4.260 / 6.297 | 0.590 |
| C-E, prior [1, 30], oracle | 0.860 / 0.942 | 0.255 / 0.261 | 0.268 / 0.259 | 0.288 / 0.288 | 0.701 / 0.702 | 1.050 / 1.056 | 0.606 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.800 / 0.883 | 0.242 / 0.246 | 0.257 / 0.240 | 0.280 / 0.277 | 0.692 / 0.685 | 1.061 / 1.082 | 0.564 |
| RRA, prior [3, 21], detect | 7.798 / 7.679 | 0.692 / 0.995 | 0.588 / 0.797 | 1.670 / 2.585 | 1.767 / 2.452 | 7.256 / 10.254 | 5.627 |
| RRA, prior [1, 30], detect | 8.862 / 9.004 | 2.770 / 3.636 | 0.882 / 1.240 | 0.980 / 1.434 | 1.307 / 1.700 | 5.723 / 8.106 | 6.730 |
| RRA, prior [3, 21], oracle | 0.833 / 0.900 | 0.244 / 0.247 | 0.259 / 0.245 | 0.284 / 0.278 | 1.524 / 2.059 | 4.283 / 6.315 | 0.590 |
| RRA, prior [1, 30], oracle | 0.859 / 0.946 | 0.244 / 0.248 | 0.263 / 0.251 | 0.286 / 0.282 | 0.709 / 0.709 | 1.051 / 1.055 | 0.608 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.775 / 0.860 | 0.242 / 0.250 | 0.258 / 0.250 | 0.283 / 0.280 | 0.697 / 0.684 | 1.069 / 1.082 | 0.553 |

Mean signed error by level:

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| flat | -0.650 | -0.093 | -0.253 | -0.284 | -0.696 | -1.057 |
| original | -0.547 | -0.078 | -0.254 | -0.284 | -0.694 | -1.047 |
| veto | -0.541 | -0.078 | -0.254 | -0.284 | -0.694 | -1.047 |
| B-E, prior [3, 21], detect | +2.675 | +0.326 | -0.521 | -1.345 | -1.805 | -10.022 |
| B-E, prior [1, 30], detect | +2.493 | +0.767 | -0.020 | -1.670 | -0.883 | -4.777 |
| B-E, prior [3, 21], oracle | -0.567 | -0.094 | -0.265 | -0.293 | -1.515 | -5.328 |
| B-E, prior [1, 30], oracle | -0.596 | -0.094 | -0.263 | -0.292 | -0.710 | -1.058 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.610 | -0.094 | -0.254 | -0.282 | -0.699 | -1.067 |
| C-E, prior [3, 21], detect | +2.611 | -0.021 | -0.401 | -2.259 | -1.600 | -8.447 |
| C-E, prior [1, 30], detect | +2.603 | -0.025 | -0.182 | -3.969 | -1.929 | -5.816 |
| C-E, prior [3, 21], oracle | -0.556 | -0.091 | -0.269 | -0.288 | -1.499 | -4.260 |
| C-E, prior [1, 30], oracle | -0.578 | -0.091 | -0.268 | -0.288 | -0.701 | -1.050 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.628 | -0.096 | -0.256 | -0.280 | -0.692 | -1.061 |
| RRA, prior [3, 21], detect | +7.056 | +0.366 | +0.053 | -1.615 | -1.767 | -7.256 |
| RRA, prior [1, 30], detect | +8.181 | +2.533 | +0.358 | -0.933 | -1.307 | -5.723 |
| RRA, prior [3, 21], oracle | -0.567 | -0.093 | -0.259 | -0.284 | -1.524 | -4.283 |
| RRA, prior [1, 30], oracle | -0.600 | -0.092 | -0.263 | -0.286 | -0.709 | -1.051 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -0.605 | -0.096 | -0.257 | -0.283 | -0.697 | -1.069 |

Particles and the prior range (means over the runs):

| method | particles from / to, whole run | restarts: all / that redraw theta | true changes with a restart in 3 batches: theta redrawn / any | abs. error at 25 min: n = 1 / 2 / 3 / last batch | at 30 min | largest particle at 25, 30 min | share of batches with most mass outside the prior, 25, 30 min |
|---|---|---|---|---|---|---|---|
| B-E, prior [3, 21], detect | -0.0 to 30.7 | 16.2 / 12.2 | 0.91 / 0.96 | 4.44 / 1.90 / 1.01 / 0.93 | 18.72 / 13.61 / 6.64 / 5.66 | 27.8, 30.7 | 0.80, 0.70 |
| B-E, prior [1, 30], detect | -0.5 to 32.4 | 14.6 / 10.9 | 0.90 / 0.95 | 1.37 / 0.90 / 0.72 / 0.72 | 13.32 / 7.45 / 1.03 / 1.07 | 27.9, 32.4 | 0.00, 0.00 |
| B-E, prior [3, 21], oracle | -0.2 to 32.2 | 11.0 / 11.0 | 1.00 / 1.00 | 4.02 / 1.27 / 0.82 / 0.73 | 9.00 / 6.17 / 3.69 / 3.90 | 27.8, 32.2 | 0.84, 0.89 |
| B-E, prior [1, 30], oracle | -0.6 to 32.6 | 11.0 / 11.0 | 1.00 / 1.00 | 0.69 / 0.69 / 0.74 / 0.72 | 1.13 / 1.01 / 1.03 / 1.05 | 28.1, 32.6 | 0.00, 0.00 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.2 to 32.7 | 11.0 / 11.0 | 1.00 / 1.00 | 0.68 / 0.68 / 0.70 / 0.71 | 1.16 / 1.04 / 1.03 / 1.05 | 28.0, 32.7 | 0.00, 0.00 |
| C-E, prior [3, 21], detect | -0.3 to 31.9 | 9.1 / 9.1 | 0.74 / 0.74 | 4.08 / 1.60 / 0.89 / 0.72 | 15.11 / 11.42 / 8.82 / 5.70 | 27.5, 31.9 | 0.88, 0.72 |
| C-E, prior [1, 30], detect | -0.6 to 32.4 | 9.2 / 9.2 | 0.73 / 0.73 | 3.24 / 1.80 / 1.97 / 1.94 | 11.17 / 7.54 / 5.36 / 3.99 | 27.5, 32.4 | 0.00, 0.00 |
| C-E, prior [3, 21], oracle | -0.2 to 31.8 | 11.0 / 11.0 | 1.00 / 1.00 | 4.03 / 1.29 / 0.78 / 0.71 | 9.01 / 6.29 / 3.58 / 1.23 | 27.7, 31.8 | 0.86, 0.86 |
| C-E, prior [1, 30], oracle | -0.3 to 32.3 | 11.0 / 11.0 | 1.00 / 1.00 | 0.69 / 0.68 / 0.74 / 0.71 | 1.13 / 1.02 / 1.02 / 1.05 | 27.8, 32.3 | 0.00, 0.00 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.3 to 32.5 | 11.0 / 11.0 | 1.00 / 1.00 | 0.67 / 0.68 / 0.71 / 0.71 | 1.17 / 1.04 / 1.03 / 1.04 | 28.0, 32.5 | 0.00, 0.00 |
| RRA, prior [3, 21], detect | -0.1 to 32.1 | 11.9 / 7.4 | 0.68 / 1.00 | 4.34 / 2.01 / 1.00 / 0.75 | 14.17 / 10.90 / 5.70 / 2.32 | 27.8, 32.1 | 0.82, 0.73 |
| RRA, prior [1, 30], detect | -0.6 to 32.6 | 12.0 / 7.3 | 0.67 / 1.00 | 2.66 / 1.50 / 0.94 / 0.73 | 11.98 / 9.01 / 3.33 / 1.85 | 28.0, 32.6 | 0.00, 0.00 |
| RRA, prior [3, 21], oracle | -0.3 to 32.2 | 11.0 / 11.0 | 1.00 / 1.00 | 4.03 / 1.35 / 0.80 / 0.73 | 9.02 / 6.36 / 3.57 / 1.24 | 27.9, 32.2 | 0.83, 0.88 |
| RRA, prior [1, 30], oracle | -0.6 to 32.7 | 11.0 / 11.0 | 1.00 / 1.00 | 0.69 / 0.70 / 0.74 / 0.72 | 1.12 / 1.01 / 1.03 / 1.07 | 28.1, 32.7 | 0.00, 0.00 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -1.0 to 32.7 | 11.0 / 11.0 | 1.00 / 1.00 | 0.66 / 0.68 / 0.71 / 0.71 | 1.17 / 1.04 / 1.03 / 1.05 | 28.1, 32.7 | 0.00, 0.00 |

## Secondary arm P4: plant1, 4 rows per batch, v5.8 streams

3 runs common to every method (recall methods: 30 runs in all).  (x) Outside the paper's setting, shown for completeness and not as a comparison; compare with the matched-noise rows.  P4: 4 rows per batch (the paper: 20).  C-BRPC's detector cannot alarm before the 5th batch after its last restart (3 warm-up batches, then one more), so a change soon after a restart is seen late; B-E and RRA have a shorter minimum (2 batches, 3 at 4 rows: a cooldown of 10 rows); after a missed change C-E's particles only move by a random walk of sd 0.84 min per resampled batch (B-E and RRA also get a fresh prior expert every batch); the prior [3, 21] leaves out two of the six levels (25 and 30 min).

| method | RMSE, all batches | MAE, all batches | early MAE, first visits | early MAE, revisits | MAE, n > 3 | veto - method, RMSE (per seed) | veto - method, MAE |
|---|---|---|---|---|---|---|---|
| flat | 0.709 | 0.571 | 0.553 | - | 0.568 | -0.000 (+0.000 / -0.001 / +0.000) | -0.000 |
| original | 0.710 | 0.571 | 0.563 | - | 0.568 | -0.002 (-0.003 / -0.002 / -0.000) | -0.001 |
| veto | 0.708 | 0.571 | 0.546 | - | 0.568 |  |  |
| B-E, prior [3, 21], detect | 2.128 | 1.177 | 1.910 | - | 1.141 | -1.420 (-2.239 / -0.189 / -1.831) | -0.606 |
| B-E, prior [1, 30], detect | 0.893 | 0.678 | 1.119 | - | 0.651 | -0.184 (-0.094 / -0.204 / -0.255) | -0.108 |
| B-E, prior [3, 21], oracle | 1.203 | 0.777 | 1.901 | - | 0.717 | -0.495 (-0.493 / -0.455 / -0.536) | -0.207 |
| B-E, prior [1, 30], oracle | 0.813 | 0.653 | 0.548 | - | 0.654 | -0.105 (-0.098 / -0.077 / -0.139) | -0.082 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.713 | 0.595 | 0.560 | - | 0.594 | -0.005 (-0.017 / +0.023 / -0.021) | -0.024 |
| C-E, prior [3, 21], detect | 1.692 | 0.937 | 2.152 | - | 0.874 | -0.984 (-1.394 / -0.826 / -0.731) | -0.367 |
| C-E, prior [1, 30], detect | 0.845 | 0.663 | 0.905 | - | 0.646 | -0.136 (-0.120 / -0.150 / -0.139) | -0.092 |
| C-E, prior [3, 21], oracle | 1.057 | 0.701 | 1.897 | - | 0.636 | -0.349 (-0.342 / -0.338 / -0.367) | -0.130 |
| C-E, prior [1, 30], oracle | 0.794 | 0.637 | 0.551 | - | 0.637 | -0.086 (-0.066 / -0.097 / -0.095) | -0.066 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.677 | 0.566 | 0.565 | - | 0.562 | +0.031 (+0.034 / +0.039 / +0.021) | +0.005 |
| RRA, prior [3, 21], detect | 1.168 | 0.721 | 2.056 | - | 0.649 | -0.460 (-1.022 / -0.185 / -0.173) | -0.151 |
| RRA, prior [1, 30], detect | 0.832 | 0.664 | 0.972 | - | 0.643 | -0.123 (-0.119 / -0.125 / -0.126) | -0.093 |
| RRA, prior [3, 21], oracle | 1.055 | 0.705 | 1.845 | - | 0.644 | -0.347 (-0.320 / -0.349 / -0.372) | -0.135 |
| RRA, prior [1, 30], oracle | 0.788 | 0.639 | 0.553 | - | 0.639 | -0.080 (-0.080 / -0.076 / -0.083) | -0.068 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.701 | 0.585 | 0.542 | - | 0.585 | +0.008 (-0.008 / +0.038 / -0.007) | -0.015 |

From the published configuration to the veto, one change at a time (the columns add up):

| method | metric | published | 1. prior [3, 21] -> [1, 30] | 2. detected -> true change points | 3. noise 0.05 -> 0.10 | 4. rest of the filter (-> flat) | 5. recall (flat -> veto) | veto | steps 1 and 2 in the other order (restarts, then prior) |
|---|---|---|---|---|---|---|---|---|---|
| B-E | rmse | 2.128 | -1.235 | -0.080 | -0.100 | -0.004 | -0.000 | 0.708 | -0.925, then -0.390 |
| B-E | mae | 1.177 | -0.498 | -0.025 | -0.058 | -0.024 | -0.000 | 0.571 | -0.399, then -0.124 |
| C-E | rmse | 1.692 | -0.848 | -0.050 | -0.117 | +0.032 | -0.000 | 0.708 | -0.635, then -0.263 |
| C-E | mae | 0.937 | -0.275 | -0.025 | -0.071 | +0.005 | -0.000 | 0.571 | -0.237, then -0.064 |
| RRA | rmse | 1.168 | -0.336 | -0.044 | -0.087 | +0.008 | -0.000 | 0.708 | -0.113, then -0.267 |
| RRA | mae | 0.721 | -0.058 | -0.025 | -0.054 | -0.014 | -0.000 | 0.571 | -0.016, then -0.066 |

By true level (minutes): MAE over all batches / over n <= 3; last column: RMSE over the batches at 5-20 min (inside both priors):

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min | RMSE 5-20 min |
|---|---|---|---|---|---|---|---|
| flat | 0.723 / 0.959 | 0.381 / 0.285 | 0.267 / 0.208 | 0.266 / 0.291 | 0.678 / 0.556 | 1.112 / 1.424 | 0.566 |
| original | 0.723 / 0.959 | 0.379 / 0.250 | 0.267 / 0.208 | 0.266 / 0.291 | 0.678 / 0.558 | 1.116 / 1.510 | 0.566 |
| veto | 0.723 / 0.959 | 0.379 / 0.250 | 0.267 / 0.208 | 0.266 / 0.291 | 0.678 / 0.556 | 1.112 / 1.424 | 0.566 |
| B-E, prior [3, 21], detect | 0.967 / 0.835 | 0.551 / 1.424 | 0.342 / 0.730 | 0.290 / 0.550 | 0.770 / 1.669 | 4.142 / 5.179 | 0.782 |
| B-E, prior [1, 30], detect | 1.032 / 1.073 | 0.550 / 1.390 | 0.334 / 0.475 | 0.315 / 0.765 | 0.734 / 1.273 | 1.107 / 1.693 | 0.844 |
| B-E, prior [3, 21], oracle | 0.979 / 0.835 | 0.484 / 0.293 | 0.308 / 0.245 | 0.282 / 0.304 | 0.809 / 2.258 | 1.803 / 6.405 | 0.722 |
| B-E, prior [1, 30], oracle | 1.018 / 1.073 | 0.485 / 0.314 | 0.313 / 0.240 | 0.296 / 0.312 | 0.723 / 0.620 | 1.083 / 1.253 | 0.744 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.734 / 0.882 | 0.417 / 0.323 | 0.277 / 0.178 | 0.289 / 0.252 | 0.723 / 0.570 | 1.129 / 1.478 | 0.552 |
| C-E, prior [3, 21], detect | 0.966 / 0.824 | 0.528 / 1.061 | 0.341 / 0.748 | 0.280 / 0.310 | 0.766 / 2.139 | 2.743 / 6.500 | 0.754 |
| C-E, prior [1, 30], detect | 1.052 / 1.067 | 0.558 / 1.525 | 0.346 / 0.773 | 0.282 / 0.289 | 0.688 / 0.627 | 1.051 / 1.308 | 0.813 |
| C-E, prior [3, 21], oracle | 0.955 / 0.824 | 0.483 / 0.318 | 0.318 / 0.247 | 0.279 / 0.310 | 0.796 / 2.287 | 1.374 / 6.322 | 0.710 |
| C-E, prior [1, 30], oracle | 0.992 / 1.067 | 0.483 / 0.308 | 0.320 / 0.252 | 0.282 / 0.318 | 0.697 / 0.607 | 1.049 / 1.271 | 0.730 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | 0.660 / 0.900 | 0.413 / 0.302 | 0.270 / 0.220 | 0.278 / 0.297 | 0.695 / 0.532 | 1.079 / 1.475 | 0.515 |
| RRA, prior [3, 21], detect | 0.972 / 0.835 | 0.533 / 1.153 | 0.333 / 0.564 | 0.285 / 0.425 | 1.042 / 5.385 | 1.164 / 2.754 | 0.767 |
| RRA, prior [1, 30], detect | 0.967 / 1.073 | 0.513 / 0.801 | 0.365 / 1.041 | 0.304 / 0.627 | 0.729 / 0.940 | 1.105 / 1.454 | 0.757 |
| RRA, prior [3, 21], oracle | 0.958 / 0.835 | 0.484 / 0.313 | 0.311 / 0.240 | 0.279 / 0.287 | 0.808 / 2.228 | 1.394 / 6.158 | 0.710 |
| RRA, prior [1, 30], oracle | 0.967 / 1.073 | 0.486 / 0.306 | 0.316 / 0.267 | 0.288 / 0.294 | 0.708 / 0.612 | 1.071 / 1.284 | 0.711 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | 0.723 / 0.882 | 0.414 / 0.291 | 0.283 / 0.203 | 0.279 / 0.260 | 0.714 / 0.563 | 1.100 / 1.394 | 0.547 |

Mean signed error by level:

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| flat | -0.468 | -0.020 | -0.254 | -0.265 | -0.678 | -1.112 |
| original | -0.468 | -0.018 | -0.254 | -0.265 | -0.678 | -1.116 |
| veto | -0.468 | -0.018 | -0.254 | -0.265 | -0.678 | -1.112 |
| B-E, prior [3, 21], detect | -0.317 | -0.051 | -0.302 | -0.285 | -0.770 | -4.142 |
| B-E, prior [1, 30], detect | -0.347 | -0.036 | -0.295 | -0.312 | -0.734 | -1.107 |
| B-E, prior [3, 21], oracle | -0.288 | +0.032 | -0.268 | -0.278 | -0.809 | -1.803 |
| B-E, prior [1, 30], oracle | -0.383 | +0.030 | -0.270 | -0.293 | -0.723 | -1.083 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.535 | +0.015 | -0.261 | -0.289 | -0.723 | -1.129 |
| C-E, prior [3, 21], detect | -0.208 | -0.029 | -0.304 | -0.277 | -0.766 | -2.743 |
| C-E, prior [1, 30], detect | -0.246 | -0.061 | -0.306 | -0.278 | -0.688 | -1.051 |
| C-E, prior [3, 21], oracle | -0.303 | +0.025 | -0.278 | -0.274 | -0.796 | -1.374 |
| C-E, prior [1, 30], oracle | -0.281 | +0.024 | -0.282 | -0.278 | -0.697 | -1.049 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -0.455 | +0.004 | -0.254 | -0.277 | -0.695 | -1.079 |
| RRA, prior [3, 21], detect | -0.313 | -0.028 | -0.291 | -0.281 | -1.042 | -1.164 |
| RRA, prior [1, 30], detect | -0.311 | +0.000 | -0.327 | -0.299 | -0.729 | -1.105 |
| RRA, prior [3, 21], oracle | -0.293 | +0.031 | -0.276 | -0.276 | -0.808 | -1.394 |
| RRA, prior [1, 30], oracle | -0.311 | +0.033 | -0.273 | -0.283 | -0.708 | -1.071 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -0.519 | +0.016 | -0.271 | -0.279 | -0.714 | -1.100 |

Particles and the prior range (means over the runs):

| method | particles from / to, whole run | restarts: all / that redraw theta | true changes with a restart in 3 batches: theta redrawn / any | abs. error at 25 min: n = 1 / 2 / 3 / last batch | at 30 min | largest particle at 25, 30 min | share of batches with most mass outside the prior, 25, 30 min |
|---|---|---|---|---|---|---|---|
| B-E, prior [3, 21], detect | -1.9 to 32.1 | 23.7 / 15.3 | 0.47 / 0.67 | 3.00 / 1.25 / 0.76 / 0.81 | 7.28 / 5.06 / 3.20 / 3.56 | 28.2, 32.1 | 0.99, 0.85 |
| B-E, prior [1, 30], detect | -2.4 to 33.1 | 16.3 / 7.0 | 0.60 / 0.67 | 1.96 / 1.07 / 0.79 / 0.78 | 2.01 / 1.66 / 1.40 / 1.14 | 28.6, 33.1 | 0.00, 0.00 |
| B-E, prior [3, 21], oracle | -1.6 to 32.6 | 5.0 / 5.0 | 1.00 / 1.00 | 4.06 / 1.78 / 0.93 / 0.81 | 9.04 / 6.32 / 3.86 / 1.11 | 28.1, 32.6 | 0.98, 0.98 |
| B-E, prior [1, 30], oracle | -2.6 to 33.1 | 5.0 / 5.0 | 1.00 / 1.00 | 0.60 / 0.63 / 0.63 / 0.78 | 0.99 / 1.41 / 1.36 / 1.13 | 28.5, 33.1 | 0.00, 0.00 |
| B-E, prior [1, 30], oracle, sigma_eps 0.1 | -2.9 to 33.1 | 5.0 / 5.0 | 1.00 / 1.00 | 0.52 / 0.59 / 0.60 / 0.75 | 1.53 / 1.49 / 1.41 / 1.14 | 31.0, 33.1 | 0.00, 0.00 |
| C-E, prior [3, 21], detect | -1.0 to 32.6 | 21.0 / 21.0 | 0.80 / 0.80 | 4.07 / 1.53 / 0.82 / 0.77 | 9.03 / 6.49 / 3.98 / 1.21 | 28.0, 32.6 | 0.98, 0.90 |
| C-E, prior [1, 30], detect | -1.2 to 33.0 | 15.3 / 15.3 | 0.73 / 0.73 | 0.59 / 0.65 / 0.65 / 0.75 | 1.10 / 1.44 / 1.39 / 1.06 | 28.2, 33.0 | 0.00, 0.00 |
| C-E, prior [3, 21], oracle | -1.7 to 32.5 | 5.0 / 5.0 | 1.00 / 1.00 | 4.06 / 1.84 / 0.96 / 0.78 | 9.02 / 6.32 / 3.63 / 1.14 | 27.7, 32.5 | 0.98, 0.99 |
| C-E, prior [1, 30], oracle | -1.8 to 32.6 | 5.0 / 5.0 | 1.00 / 1.00 | 0.57 / 0.63 / 0.62 / 0.76 | 1.04 / 1.41 / 1.36 / 1.12 | 28.1, 32.6 | 0.00, 0.00 |
| C-E, prior [1, 30], oracle, sigma_eps 0.1 | -1.3 to 32.6 | 5.0 / 5.0 | 1.00 / 1.00 | 0.46 / 0.56 / 0.58 / 0.72 | 1.52 / 1.49 / 1.42 / 1.11 | 29.0, 32.6 | 0.00, 0.00 |
| RRA, prior [3, 21], detect | -2.2 to 32.3 | 7.0 / 3.7 | 0.60 / 1.00 | 2.90 / 6.78 / 6.48 / 0.77 | 4.14 / 2.44 / 1.69 / 1.13 | 28.0, 32.3 | 0.97, 1.00 |
| RRA, prior [1, 30], detect | -3.2 to 33.1 | 6.3 / 3.7 | 0.73 / 1.00 | 1.68 / 0.56 / 0.58 / 0.81 | 1.53 / 1.48 / 1.36 / 1.13 | 28.5, 33.1 | 0.00, 0.00 |
| RRA, prior [3, 21], oracle | -2.3 to 32.4 | 5.0 / 5.0 | 1.00 / 1.00 | 4.06 / 1.71 / 0.91 / 0.77 | 9.05 / 5.87 / 3.55 / 1.14 | 28.1, 32.4 | 0.98, 0.98 |
| RRA, prior [1, 30], oracle | -3.2 to 33.0 | 5.0 / 5.0 | 1.00 / 1.00 | 0.58 / 0.63 / 0.62 / 0.76 | 1.08 / 1.42 / 1.36 / 1.11 | 28.9, 33.0 | 0.00, 0.00 |
| RRA, prior [1, 30], oracle, sigma_eps 0.1 | -2.9 to 33.0 | 5.0 / 5.0 | 1.00 / 1.00 | 0.51 / 0.58 / 0.60 / 0.73 | 1.40 / 1.42 / 1.37 / 1.08 | 31.1, 33.0 | 0.00, 0.00 |

## Checks

- 77040 saved v5.8 values (estimates, errors, lam, firing; n <= 6 and the first segment) reproduced exactly in 120 runs.
- 18 early MAE of flat, original and veto (all runs of an arm) against figs/recall/s08/v5.8/summary.json: largest difference 7.77e-16 min.
- 210 runs of the paper's methods on our streams: every batch's standardised inputs, responses, theta and order equal to the recall stream's (checked at every batch; digests equal).
- 30 runs of the published configurations fed through our stream wrapper equal the unchanged runner's runs number for number.
