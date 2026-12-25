# v5.22, stage 1: our filter and the paper's methods, nobody told a change point

## The paper's methods with theta clipped to [1, 30] min: Ac - A (RMSE, minutes; below 0: clipping helps)

| stream | configuration | A | Ac | Ac - A |
|---|---|---|---|---|
| PAPER | B-E, as published: detector, prior [3, 21], noise 0.05 | 1.123 | 1.123 | -0.000 |
| PAPER | C-E, as published: detector, prior [3, 21], noise 0.05 | 0.962 | 0.962 | -0.000 |
| PAPER | RRA, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 1.499 | +0.000 |
| PAPER | B-E, detector, prior [1, 30], noise 0.05 | 0.948 | 0.948 | -0.000 |
| PAPER | C-E, detector, prior [1, 30], noise 0.05 | 0.914 | 0.914 | -0.000 |
| PAPER | RRA, detector, prior [1, 30], noise 0.05 | 0.877 | 0.877 | +0.000 |
| PAPER | B-E, detector, prior [1, 30], noise 0.10 | 0.918 | 0.910 | -0.008 |
| PAPER | C-E, detector, prior [1, 30], noise 0.10 | 0.975 | 0.972 | -0.003 |
| PAPER | RRA, detector, prior [1, 30], noise 0.10 | 0.816 | 0.776 | -0.040 |
| PAPER | B-E, detector, prior [1, 30], adaptive noise | 0.854 | 0.794 | -0.060 |
| PAPER | C-E, detector, prior [1, 30], adaptive noise | 0.900 | 0.898 | -0.003 |
| PAPER | RRA, detector, prior [1, 30], adaptive noise | 0.852 | 0.841 | -0.012 |
| PAPER | B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.969 | 0.969 | +0.000 |
| PAPER | B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.947 | 0.946 | -0.000 |
| PAPER | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.927 | 0.926 | -0.000 |
| PAPER | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.852 | 0.855 | +0.003 |
| PAPER | B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.964 | 0.964 | -0.000 |
| PAPER | B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.860 | 0.873 | +0.014 |
| PAPER | C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.897 | 0.897 | -0.001 |
| PAPER | C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.905 | 0.905 | -0.001 |
| PAPER | C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.835 | 0.820 | -0.015 |
| PAPER | C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.907 | 0.903 | -0.004 |
| PAPER | RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.857 | 0.857 | -0.000 |
| PAPER | RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.839 | 0.834 | -0.005 |
| P20 | B-E, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 1.499 | +0.000 |
| P20 | C-E, as published: detector, prior [3, 21], noise 0.05 | 0.867 | 0.866 | -0.001 |
| P20 | RRA, as published: detector, prior [3, 21], noise 0.05 | 1.443 | 1.443 | -0.000 |
| P20 | B-E, detector, prior [1, 30], noise 0.05 | 0.854 | 0.854 | +0.000 |
| P20 | C-E, detector, prior [1, 30], noise 0.05 | 0.841 | 0.840 | -0.001 |
| P20 | RRA, detector, prior [1, 30], noise 0.05 | 0.859 | 0.859 | -0.000 |
| P20 | B-E, detector, prior [1, 30], noise 0.10 | 0.856 | 0.851 | -0.005 |
| P20 | C-E, detector, prior [1, 30], noise 0.10 | 0.932 | 0.928 | -0.004 |
| P20 | RRA, detector, prior [1, 30], noise 0.10 | 0.755 | 0.747 | -0.008 |
| P20 | B-E, detector, prior [1, 30], adaptive noise | 0.879 | 0.872 | -0.006 |
| P20 | C-E, detector, prior [1, 30], adaptive noise | 0.931 | 0.928 | -0.003 |
| P20 | RRA, detector, prior [1, 30], adaptive noise | 0.734 | 0.728 | -0.006 |
| P20 | B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.819 | 0.818 | -0.001 |
| P20 | B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.854 | 0.853 | -0.001 |
| P20 | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.814 | 0.813 | -0.001 |
| P20 | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.802 | 0.795 | -0.007 |
| P20 | B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.844 | 0.842 | -0.002 |
| P20 | B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.831 | 0.826 | -0.005 |
| P20 | C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.823 | 0.823 | -0.000 |
| P20 | C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.816 | 0.815 | -0.000 |
| P20 | C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.873 | 0.873 | -0.000 |
| P20 | C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.869 | 0.864 | -0.005 |
| P20 | RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.861 | 0.860 | -0.000 |
| P20 | RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.737 | 0.732 | -0.005 |
| R4 | C-E, detector, prior [1, 30], adaptive noise | 1.249 | 1.236 | -0.012 |
| R4 | C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 1.019 | 2.135 | +1.116 |
| MODE0 | B-E, as published: detector, prior [3, 21], noise 0.05 | 0.808 | 0.808 | -0.000 |
| MODE0 | C-E, as published: detector, prior [3, 21], noise 0.05 | 0.809 | 0.809 | +0.000 |
| MODE0 | RRA, as published: detector, prior [3, 21], noise 0.05 | 0.788 | 0.788 | +0.000 |
| MODE0 | B-E, detector, prior [1, 30], noise 0.05 | 0.803 | 0.803 | +0.000 |
| MODE0 | C-E, detector, prior [1, 30], noise 0.05 | 0.804 | 0.804 | +0.000 |
| MODE0 | RRA, detector, prior [1, 30], noise 0.05 | 0.784 | 0.784 | +0.000 |

## What this is

Descriptive, no pass or fail. The question is how emulator and filter act together on historical observations: the rows were used many times, so every number is optimistic and nothing here is a confirmation.

- Read methods against each other only inside one emulator, emulators only inside one method.
- Ac is A with theta clipped to [1, 30] min as E does it (sensitivity). For our filters, which stay inside, it is A.
- Ours, free and free-q, is a particle filter: 1,024 particles, of which every step redraws 25 % with importance weights; 10 particle seeds on PAPER and MODE0, paired with those of the paper's methods, one on every redraw, the same under every emulator. The same model on a grid of 1,201 points stands in a table of its own, a numerical reference that no difference or verdict uses. Where the two RMSE differ by more than 0.02 min, the particle filter's number is not used ("-").
- RMSE is that of a run, then the mean over runs, everywhere.
- B-E, C-E and RRA are the authors' published code. Its runner takes the mass of a new expert from the existing experts' predictive likelihoods, the paper's Eq. 30 from the new expert's own: the results hold for that code.
- P20 and R4 are redraws of the 1,200 rows of PAPER, not new data; PAPER is one stream, whatever the number of particle seeds.
- B-E as published on PAPER, with A: RMSE mean 1.123, median 0.957 over 10 particle seeds; Table 1 of the paper: 0.957. B-E's is reproduced only in the median.
- C-E as published on PAPER, with A: RMSE mean 0.962, median 0.965 over 10 particle seeds; Table 1 of the paper: 1.056.
- RRA as published on PAPER, with A: RMSE mean 1.499, median 1.704 over 10 particle seeds; Table 1 of the paper: 1.048. **RRA's Table 1 mean is not reproduced.**
- Note: B-E and RRA keep at most 5 experts (_prune_keep_anchor) and the runner's posterior mean (_aggregate_particles) sums the kept experts' masses without renormalising them, so the estimate shrinks towards the standardisation mean 15.59 min.  In the runs looked at (seed 0 of the paper's stream, two splits of P20, one of R20, one of R4) the kept mass falls to about 0.98-0.99 and the shift reaches about 0.1-0.2 min, always towards 15.6 min; it raises B-E's RMSE there by 0.003-0.011 min with the true change points (RRA's by up to 0.008).  This is their code, left unchanged; C-E has one expert and is not affected, so C-E is the cleanest matched-noise row.
- Values of A's runs that s13 holds too and that were compared one by one, all equal: 20,764.

- Nobody is told a change here. free: one particle filter over the whole stream, no segment, no history. free-q: three of them with q = 0.05, 0.4833 and 2.0 min per batch, averaged with weights from all their past one-step evidences; the noise scale is set from the responses, so that evidence is a pseudo-likelihood score and free-q an adaptive weighting by it.
- These arms were chosen after an independent review had looked at the historical rows, with their approximate result known: they describe, they do not confirm.
- The paper's methods run with their own detectors. They can restart in the batch that raises the alarm, and then estimate it from the prior and this batch alone; the tables of the change batches show when they did. The code's hazard is 1 / (lambda + run length in rows), lambda = 200 as published; "constant hazard 0.02" is 0.02 for every batch.
- "Lowest" is the configuration with the lowest RMSE of ALL that ran on the stream with their own detector, of B-E, C-E and RRA together. It is chosen on the scored rows, so it favours the paper's methods.
- On PAPER and P20 the published settings are the paper's own design and the comparison is direct. On R20, R4 and P4 the published detector is outside its design: there only the lowest configuration is set against ours, and the others are in one table at the end.
- free-q costs three times what free does, one filter for every step size; measured, median seconds of a run: A 0.8 and 2.3.

## Verdicts

D = RMSE of theirs - RMSE of free, paired by run; theirs is the lowest of their configurations on the stream, chosen on the scored runs. The rule was fixed before any run of the study.

- Clear for one side on a stream: |D| at least 0.05 min, every run on that side, and |D| at least 2 standard errors over the runs. Level: |D| at most 0.02 min and 2 standard errors at most 0.05 min. Otherwise unclear.
- Clear overall: PAPER, P20 and R4 give the same verdict under A; under E the mean of the five ensembles gives it too, with at least 4 of the five on that side; free is within 0.02 min of the grid.
- PAPER is one physical stream: its standard error is particle noise only. The three streams are rows of the same factory: "clear" means clear on these rows. Ac is shown and decides nothing.

| stream | emulator | theirs: the lowest | of | theirs | free | D | two standard errors | runs on that side | ensembles on that side | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| PAPER | A | RRA, detector, prior [1, 30], noise 0.10 | 24 | 0.816 | 0.695 | +0.121 | 0.041 | 10 of 10 | - | clear for ours |
| PAPER | Ac | RRA, detector, prior [1, 30], noise 0.10 | 24 | 0.776 | 0.695 | +0.081 | 0.037 | 10 of 10 | - | clear for ours |
| P20 | A | RRA, detector, prior [1, 30], adaptive noise | 24 | 0.734 | 0.624 | +0.110 | 0.117 | 3 of 3 | - | unclear |
| P20 | Ac | RRA, detector, prior [1, 30], adaptive noise | 24 | 0.728 | 0.624 | +0.104 | 0.119 | 3 of 3 | - | unclear |
| R4 | A | C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 24 | 1.019 | 0.752 | +0.267 | 0.530 | 2 of 3 | - | unclear |
| R4 | Ac | C-E, detector, prior [1, 30], adaptive noise | 24 | 1.236 | 0.752 | +0.485 | 1.004 | 1 of 3 | - | unclear |

- **PAPER, emulator A: clear for ours on these rows.** Lowest of their 24 configurations: RRA, detector, prior [1, 30], noise 0.10, RMSE 0.816; free 0.695; D +0.121 min, two standard errors 0.041 (particle noise only: one physical stream), 10 of 10 runs on that side. D of the others: as published B-E +0.428, C-E +0.267, RRA +0.804; with prior [1, 30] B-E +0.253, C-E +0.219, RRA +0.182.
- **P20, emulator A: unclear.** Lowest of their 24 configurations: RRA, detector, prior [1, 30], adaptive noise, RMSE 0.734; free 0.624; D +0.110 min, two standard errors 0.117, 3 of 3 runs on that side. D of the others: as published B-E +0.875, C-E +0.243, RRA +0.819; with prior [1, 30] B-E +0.230, C-E +0.216, RRA +0.235.
- **R4, emulator A: unclear.** Lowest of their 24 configurations: C-E, detector, prior [1, 30]: warm-up 1, noise 0.10, RMSE 1.019; free 0.752; D +0.267 min, two standard errors 0.530, 2 of 3 runs on that side.

**Overall: open.** The rule asks for the five ensembles too. Stage 2 has them, and it runs whatever the numbers above are.

## PAPER: the paper's own stream, 20 rows per batch, original order: one physical stream

### PAPER, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac |
|---|---|---|
| ours, free | 0.695 | 0.695 |
| ours, free-q (three step sizes) | 0.693 | 0.693 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.123 | 1.123 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.962 | 0.962 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 1.499 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.948 | 0.948 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.914 | 0.914 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.877 | 0.877 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.918 | 0.910 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.975 | 0.972 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.816 | 0.776 |
| B-E, detector, prior [1, 30], adaptive noise | 0.854 | 0.794 |
| C-E, detector, prior [1, 30], adaptive noise | 0.900 | 0.898 |
| RRA, detector, prior [1, 30], adaptive noise | 0.852 | 0.841 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.969 | 0.969 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.947 | 0.946 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.927 | 0.926 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.852 | 0.855 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.964 | 0.964 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.860 | 0.873 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.897 | 0.897 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.905 | 0.905 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.835 | 0.820 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.907 | 0.903 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.857 | 0.857 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.839 | 0.834 |

### PAPER, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: RRA, detector, prior [1, 30], noise 0.10; under Ac: RRA, detector, prior [1, 30], noise 0.10.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac |
|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.428 | 0.370 | 10 of 10 | +0.428 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.267 | 0.047 | 10 of 10 | +0.267 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | +0.804 | 0.253 | 10 of 10 | +0.804 |
| B-E, detector, prior [1, 30], noise 0.05 | free | +0.253 | 0.017 | 10 of 10 | +0.253 |
| C-E, detector, prior [1, 30], noise 0.05 | free | +0.219 | 0.030 | 10 of 10 | +0.219 |
| RRA, detector, prior [1, 30], noise 0.05 | free | +0.182 | 0.050 | 10 of 10 | +0.182 |
| B-E, detector, prior [1, 30], noise 0.10 | free | +0.223 | 0.047 | 10 of 10 | +0.215 |
| C-E, detector, prior [1, 30], noise 0.10 | free | +0.280 | 0.014 | 10 of 10 | +0.277 |
| RRA, detector, prior [1, 30], noise 0.10 | free | +0.121 | 0.041 | 10 of 10 | +0.081 |
| B-E, detector, prior [1, 30], adaptive noise | free | +0.160 | 0.059 | 10 of 10 | +0.099 |
| C-E, detector, prior [1, 30], adaptive noise | free | +0.205 | 0.018 | 10 of 10 | +0.203 |
| RRA, detector, prior [1, 30], adaptive noise | free | +0.157 | 0.037 | 10 of 10 | +0.146 |
| **lowest configuration of each column** | free | +0.121 | 0.041 | 10 of 10 | +0.081 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.431 | 0.370 | 10 of 10 | +0.430 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.269 | 0.046 | 10 of 10 | +0.269 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.807 | 0.253 | 10 of 10 | +0.807 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.256 | 0.017 | 10 of 10 | +0.256 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.222 | 0.030 | 10 of 10 | +0.222 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.184 | 0.050 | 10 of 10 | +0.184 |
| B-E, detector, prior [1, 30], noise 0.10 | free-q | +0.225 | 0.047 | 10 of 10 | +0.217 |
| C-E, detector, prior [1, 30], noise 0.10 | free-q | +0.283 | 0.014 | 10 of 10 | +0.280 |
| RRA, detector, prior [1, 30], noise 0.10 | free-q | +0.124 | 0.042 | 10 of 10 | +0.084 |
| B-E, detector, prior [1, 30], adaptive noise | free-q | +0.162 | 0.060 | 10 of 10 | +0.101 |
| C-E, detector, prior [1, 30], adaptive noise | free-q | +0.208 | 0.018 | 10 of 10 | +0.205 |
| RRA, detector, prior [1, 30], adaptive noise | free-q | +0.160 | 0.038 | 10 of 10 | +0.148 |
| **lowest configuration of each column** | free-q | +0.124 | 0.042 | 10 of 10 | +0.084 |

| ours minus ours | A | Ac |
|---|---|---|
| free-q - free | -0.002 | -0.002 |

### PAPER, every configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 5 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.123 | 0.776 | 0.786 | 4.2 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.962 | 0.688 | 0.647 | 4.2 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 0.862 | 1.168 | 3.3 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.948 | 0.705 | 0.667 | 3.7 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.914 | 0.668 | 0.609 | 4.2 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.877 | 0.656 | 0.565 | 4.1 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.918 | 0.680 | 0.582 | 3.9 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.975 | 0.702 | 0.636 | 3.2 |
| RRA, detector, prior [1, 30], noise 0.10 ** | 0.816 | 0.628 | 0.486 | 4.3 |
| B-E, detector, prior [1, 30], adaptive noise | 0.854 | 0.637 | 0.503 | 3.4 |
| C-E, detector, prior [1, 30], adaptive noise | 0.900 | 0.632 | 0.528 | 3.2 |
| RRA, detector, prior [1, 30], adaptive noise | 0.852 | 0.628 | 0.507 | 4.6 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.969 | 0.724 | 0.676 | 3.8 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.947 | 0.705 | 0.668 | 3.8 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.927 | 0.700 | 0.640 | 4.5 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 * | 0.852 | 0.650 | 0.516 | 5.0 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.964 | 0.724 | 0.666 | 4.2 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.860 | 0.650 | 0.507 | 5.0 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.897 | 0.661 | 0.588 | 5.9 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.905 | 0.668 | 0.602 | 6.3 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 * | 0.835 | 0.624 | 0.508 | 5.0 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.907 | 0.649 | 0.542 | 4.3 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.857 | 0.647 | 0.548 | 4.1 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.839 | 0.629 | 0.483 | 4.6 |

### PAPER, by batch since the change, no change point given (RMSE, A)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 1.046 | 0.547 | 0.627 | 0.590 | 0.605 |
| ours, free-q (three step sizes) | 1.036 | 0.548 | 0.609 | 0.595 | 0.607 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.858 | 2.440 | 1.146 | 0.745 | 0.859 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.849 | 2.416 | 0.870 | 0.590 | 0.618 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.858 | 2.309 | 3.100 | 2.150 | 0.781 |
| B-E, detector, prior [1, 30], noise 0.05 | 1.116 | 2.141 | 0.770 | 0.587 | 0.629 |
| C-E, detector, prior [1, 30], noise 0.05 | 1.104 | 1.980 | 0.781 | 0.589 | 0.619 |
| RRA, detector, prior [1, 30], noise 0.05 | 1.111 | 1.761 | 0.706 | 0.579 | 0.621 |
| B-E, detector, prior [1, 30], noise 0.10 | 1.036 | 1.981 | 0.864 | 0.658 | 0.630 |
| C-E, detector, prior [1, 30], noise 0.10 | 1.031 | 2.254 | 1.030 | 0.661 | 0.621 |
| RRA, detector, prior [1, 30], noise 0.10 | 1.038 | 1.459 | 0.691 | 0.609 | 0.623 |
| B-E, detector, prior [1, 30], adaptive noise | 1.004 | 1.642 | 0.838 | 0.648 | 0.624 |
| C-E, detector, prior [1, 30], adaptive noise | 0.994 | 1.897 | 0.998 | 0.666 | 0.621 |
| RRA, detector, prior [1, 30], adaptive noise | 1.005 | 1.764 | 0.698 | 0.600 | 0.618 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 1.118 | 2.198 | 0.780 | 0.582 | 0.652 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 1.117 | 2.129 | 0.767 | 0.583 | 0.630 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 1.118 | 1.968 | 0.742 | 0.580 | 0.655 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 1.034 | 1.601 | 0.736 | 0.634 | 0.658 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 1.118 | 2.081 | 0.749 | 0.580 | 0.695 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 1.002 | 1.551 | 0.704 | 0.621 | 0.708 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 1.117 | 1.865 | 0.799 | 0.586 | 0.619 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 1.117 | 1.912 | 0.799 | 0.585 | 0.620 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 1.105 | 1.473 | 0.776 | 0.591 | 0.618 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 1.031 | 1.881 | 1.013 | 0.657 | 0.624 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 1.111 | 1.640 | 0.706 | 0.575 | 0.625 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 1.005 | 1.574 | 0.694 | 0.606 | 0.652 |

### PAPER, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 0.547 under A.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 42 | 2.497 | 18 | 2.691 | 40 | 2.566 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 50 | 1.802 | 14 | 3.133 | 36 | 2.854 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 50 | 1.616 | 16 | 3.538 | 34 | 2.505 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 36 | 0.596 | 24 | 2.740 | 40 | 2.586 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 52 | 0.397 | 12 | 3.153 | 36 | 2.739 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 52 | 0.400 | 30 | 2.563 | 18 | 2.619 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 44 | 0.508 | 26 | 2.642 | 30 | 2.653 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 44 | 0.472 | 0 | - | 56 | 2.986 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 62 | 0.567 | 24 | 2.260 | 14 | 2.524 |
| B-E, detector, prior [1, 30], adaptive noise | A | 56 | 0.547 | 10 | 2.636 | 34 | 2.488 |
| C-E, detector, prior [1, 30], adaptive noise | A | 64 | 0.373 | 0 | - | 36 | 3.131 |
| RRA, detector, prior [1, 30], adaptive noise | A | 52 | 0.517 | 40 | 2.527 | 8 | 2.532 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | A | 28 | 0.565 | 28 | 2.663 | 44 | 2.520 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | A | 36 | 0.593 | 22 | 2.782 | 42 | 2.543 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | A | 42 | 0.619 | 26 | 2.631 | 32 | 2.480 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | A | 62 | 0.601 | 22 | 2.664 | 16 | 2.262 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 38 | 0.599 | 28 | 2.732 | 34 | 2.517 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 64 | 0.652 | 26 | 2.577 | 10 | 2.234 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | A | 58 | 0.403 | 4 | 3.329 | 38 | 2.800 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | A | 54 | 0.420 | 12 | 3.166 | 34 | 2.646 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | A | 72 | 0.396 | 4 | 2.867 | 24 | 2.818 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 66 | 0.381 | 0 | - | 34 | 3.193 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 58 | 0.465 | 24 | 2.460 | 18 | 2.619 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 60 | 0.575 | 32 | 2.465 | 8 | 2.532 |

### PAPER, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.695 | 0.695 | +0.000 | 0.013 | -0.001 |
| ours, free-q (three step sizes) | A | 0.693 | 0.692 | +0.000 | 0.011 | +0.000 |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.60 / 0.61, 0.35 / 0.34, 0.05 / 0.05.

### PAPER, against the projected target of the emulator (A)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator.

| method | RMSE | MAE | early MAE, first visits |
|---|---|---|---|
| ours, free | 0.306 | 0.130 | 0.074 |
| ours, free-q (three step sizes) | 0.315 | 0.122 | 0.053 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.786 | 0.384 | 0.684 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.647 | 0.308 | 0.606 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.168 | 0.470 | 1.139 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.667 | 0.317 | 0.557 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.609 | 0.289 | 0.451 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.565 | 0.276 | 0.395 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.582 | 0.263 | 0.501 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.636 | 0.284 | 0.595 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.486 | 0.218 | 0.328 |
| B-E, detector, prior [1, 30], adaptive noise | 0.503 | 0.234 | 0.408 |
| C-E, detector, prior [1, 30], adaptive noise | 0.528 | 0.234 | 0.412 |
| RRA, detector, prior [1, 30], adaptive noise | 0.507 | 0.230 | 0.397 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.676 | 0.332 | 0.598 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.668 | 0.317 | 0.555 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.640 | 0.310 | 0.508 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.516 | 0.236 | 0.352 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.666 | 0.332 | 0.542 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.507 | 0.247 | 0.337 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.588 | 0.280 | 0.409 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.602 | 0.287 | 0.434 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.508 | 0.249 | 0.286 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.542 | 0.235 | 0.403 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.548 | 0.268 | 0.357 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.483 | 0.228 | 0.348 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |

### PAPER, by level

RMSE at a level under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 1.046 | 0.272 | 0.251 | 0.289 | 0.700 | 1.045 |
| ours, free-q (three step sizes) | 1.036 | 0.240 | 0.249 | 0.280 | 0.717 | 1.045 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.858 | 0.490 | 0.596 | 0.556 | 1.191 | 1.928 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.849 | 0.315 | 0.999 | 0.296 | 1.247 | 1.433 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.858 | 0.492 | 0.367 | 0.512 | 1.180 | 3.169 |
| B-E, detector, prior [1, 30], noise 0.05 | 1.116 | 0.995 | 0.553 | 0.604 | 0.842 | 1.261 |
| C-E, detector, prior [1, 30], noise 0.05 | 1.104 | 0.315 | 0.990 | 0.297 | 0.856 | 1.367 |
| RRA, detector, prior [1, 30], noise 0.05 | 1.111 | 0.490 | 0.392 | 0.563 | 0.852 | 1.317 |
| B-E, detector, prior [1, 30], noise 0.10 | 1.036 | 0.356 | 0.901 | 0.576 | 0.832 | 1.377 |
| C-E, detector, prior [1, 30], noise 0.10 | 1.031 | 0.314 | 0.955 | 0.614 | 0.758 | 1.606 |
| RRA, detector, prior [1, 30], noise 0.10 | 1.038 | 0.432 | 0.535 | 0.574 | 0.798 | 1.131 |
| B-E, detector, prior [1, 30], adaptive noise | 1.004 | 0.409 | 0.491 | 0.615 | 0.926 | 1.221 |
| C-E, detector, prior [1, 30], adaptive noise | 0.994 | 0.299 | 0.254 | 0.531 | 0.836 | 1.621 |
| RRA, detector, prior [1, 30], adaptive noise | 1.005 | 0.358 | 0.492 | 0.691 | 0.846 | 1.266 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 1.118 | 0.955 | 0.547 | 0.658 | 0.924 | 1.310 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 1.117 | 0.996 | 0.555 | 0.602 | 0.865 | 1.232 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 1.118 | 0.955 | 0.548 | 0.548 | 0.886 | 1.199 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 1.034 | 0.352 | 0.887 | 0.435 | 0.844 | 1.179 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 1.118 | 0.982 | 0.548 | 0.618 | 0.880 | 1.314 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 1.002 | 0.361 | 0.859 | 0.593 | 0.807 | 1.216 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 1.117 | 0.315 | 0.852 | 0.298 | 0.798 | 1.388 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 1.117 | 0.315 | 0.983 | 0.300 | 0.810 | 1.351 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 1.105 | 0.315 | 0.405 | 0.297 | 0.803 | 1.372 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 1.031 | 0.314 | 0.249 | 0.518 | 0.767 | 1.669 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 1.111 | 0.489 | 0.392 | 0.564 | 0.816 | 1.253 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 1.005 | 0.358 | 0.491 | 0.681 | 0.844 | 1.227 |

Bias (estimate - truth) under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.829 | -0.126 | -0.246 | -0.282 | -0.699 | -1.043 |
| ours, free-q (three step sizes) | -0.762 | -0.092 | -0.245 | -0.278 | -0.717 | -1.044 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | -0.460 | -0.229 | -0.392 | -0.402 | -0.980 | -1.785 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | -0.457 | -0.147 | -0.552 | -0.282 | -0.989 | -1.293 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | -0.461 | -0.231 | -0.300 | -0.378 | -0.967 | -2.423 |
| B-E, detector, prior [1, 30], noise 0.05 | -0.573 | -0.466 | -0.379 | -0.423 | -0.789 | -1.194 |
| C-E, detector, prior [1, 30], noise 0.05 | -0.575 | -0.145 | -0.551 | -0.284 | -0.790 | -1.255 |
| RRA, detector, prior [1, 30], noise 0.05 | -0.582 | -0.233 | -0.307 | -0.400 | -0.786 | -1.222 |
| B-E, detector, prior [1, 30], noise 0.10 | -0.686 | -0.168 | -0.510 | -0.421 | -0.782 | -1.283 |
| C-E, detector, prior [1, 30], noise 0.10 | -0.682 | -0.143 | -0.553 | -0.437 | -0.739 | -1.419 |
| RRA, detector, prior [1, 30], noise 0.10 | -0.691 | -0.205 | -0.370 | -0.405 | -0.762 | -1.110 |
| B-E, detector, prior [1, 30], adaptive noise | -0.714 | -0.193 | -0.345 | -0.444 | -0.839 | -1.179 |
| C-E, detector, prior [1, 30], adaptive noise | -0.697 | -0.139 | -0.246 | -0.399 | -0.780 | -1.426 |
| RRA, detector, prior [1, 30], adaptive noise | -0.717 | -0.166 | -0.351 | -0.448 | -0.783 | -1.194 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | -0.572 | -0.453 | -0.375 | -0.448 | -0.846 | -1.233 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | -0.571 | -0.467 | -0.379 | -0.419 | -0.804 | -1.174 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | -0.572 | -0.453 | -0.377 | -0.403 | -0.822 | -1.161 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | -0.680 | -0.166 | -0.495 | -0.363 | -0.803 | -1.162 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | -0.571 | -0.462 | -0.375 | -0.438 | -0.832 | -1.254 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | -0.704 | -0.166 | -0.486 | -0.447 | -0.794 | -1.196 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | -0.567 | -0.143 | -0.501 | -0.287 | -0.755 | -1.273 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | -0.567 | -0.143 | -0.556 | -0.288 | -0.763 | -1.250 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | -0.577 | -0.143 | -0.315 | -0.285 | -0.759 | -1.257 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | -0.682 | -0.143 | -0.241 | -0.391 | -0.743 | -1.455 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | -0.582 | -0.233 | -0.307 | -0.403 | -0.771 | -1.182 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | -0.716 | -0.166 | -0.350 | -0.452 | -0.799 | -1.184 |

### PAPER, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.54 | 17.6 | 13.7 | -0.0 to 32.8 | 0.05 | 9.17 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.55 | 17.9 | 13.7 | -0.0 to 32.7 | 0.05 | 9.27 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.70 | 18.2 | 15.0 | 0.0 to 32.8 | 0.06 | 10.16 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.68 | 17.8 | 15.0 | 0.0 to 32.6 | 0.06 | 10.05 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 1.27 | 17.4 | 11.5 | -0.0 to 32.9 | 0.05 | 7.59 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.27 | 18.1 | 11.5 | -0.0 to 33.0 | 0.05 | 7.59 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 1.96 | 17.0 | 17.3 | -1.1 to 33.0 | 0.87 | 10.88 |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 1.97 | 17.5 | 17.3 | -1.1 to 33.5 | 0.87 | 10.94 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 1.84 | 17.5 | 16.8 | -1.6 to 33.0 | 0.84 | 10.22 |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 1.87 | 17.8 | 16.8 | -1.6 to 33.1 | 0.84 | 10.36 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 1.93 | 18.2 | 16.8 | -1.1 to 33.0 | 0.87 | 10.73 |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 1.95 | 18.2 | 16.8 | -1.1 to 33.8 | 0.87 | 10.84 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 0.96 | 21.4 | 12.8 | -1.5 to 33.2 | 1.09 | 4.65 |
| B-E, detector, prior [1, 30], noise 0.10 | Ac | 1.12 | 21.4 | 15.5 | -2.1 to 34.0 | 1.10 | 5.63 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 0.87 | 13.5 | 12.2 | -1.6 to 32.5 | 1.11 | 4.11 |
| C-E, detector, prior [1, 30], noise 0.10 | Ac | 1.04 | 14.0 | 15.5 | -1.6 to 32.6 | 1.12 | 5.10 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 1.14 | 22.9 | 13.0 | -1.5 to 33.3 | 1.09 | 5.77 |
| RRA, detector, prior [1, 30], noise 0.10 | Ac | 1.31 | 22.9 | 17.2 | -2.1 to 34.1 | 1.10 | 6.75 |
| B-E, detector, prior [1, 30], adaptive noise | A | 1.06 | 19.6 | 13.3 | -1.5 to 33.0 | 1.17 | 5.17 |
| B-E, detector, prior [1, 30], adaptive noise | Ac | 1.26 | 18.7 | 17.7 | -2.4 to 32.8 | 1.18 | 6.39 |
| C-E, detector, prior [1, 30], adaptive noise | A | 0.87 | 13.8 | 13.0 | -1.3 to 32.7 | 1.19 | 4.05 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 1.04 | 15.7 | 15.3 | -1.3 to 33.0 | 1.21 | 5.06 |
| RRA, detector, prior [1, 30], adaptive noise | A | 1.03 | 20.1 | 13.2 | -1.5 to 33.1 | 1.17 | 5.04 |
| RRA, detector, prior [1, 30], adaptive noise | Ac | 1.23 | 20.1 | 17.5 | -2.4 to 34.2 | 1.18 | 6.21 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | A | 1.97 | 17.0 | 17.3 | -1.1 to 33.0 | 0.87 | 10.97 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | Ac | 1.97 | 17.2 | 17.3 | -1.1 to 33.1 | 0.87 | 10.94 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | A | 2.00 | 18.6 | 17.5 | -1.1 to 33.1 | 0.87 | 11.11 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | Ac | 2.00 | 18.6 | 17.5 | -1.1 to 33.7 | 0.87 | 11.14 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | A | 2.09 | 18.6 | 17.8 | -1.1 to 32.9 | 0.87 | 11.67 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | Ac | 2.10 | 18.6 | 17.8 | -1.1 to 33.2 | 0.87 | 11.72 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | A | 1.08 | 18.8 | 13.8 | -1.5 to 33.4 | 1.09 | 5.40 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | Ac | 1.24 | 18.8 | 16.3 | -2.1 to 33.9 | 1.10 | 6.31 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 2.04 | 20.0 | 17.5 | -1.1 to 33.1 | 0.87 | 11.37 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | Ac | 2.03 | 20.0 | 17.5 | -1.1 to 33.7 | 0.87 | 11.33 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 1.14 | 19.2 | 14.2 | -1.5 to 32.9 | 1.17 | 5.68 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | Ac | 1.33 | 21.1 | 18.3 | -2.4 to 34.1 | 1.19 | 6.79 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | A | 1.80 | 16.8 | 16.7 | -1.6 to 33.0 | 0.84 | 9.99 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | Ac | 1.82 | 17.8 | 16.7 | -1.6 to 33.8 | 0.84 | 10.11 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | A | 1.84 | 18.7 | 16.8 | -1.6 to 32.9 | 0.84 | 10.18 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | Ac | 1.85 | 18.7 | 16.8 | -1.6 to 33.6 | 0.84 | 10.23 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | A | 1.86 | 17.8 | 16.8 | -1.6 to 33.0 | 0.84 | 10.30 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | Ac | 1.88 | 17.8 | 16.8 | -1.6 to 33.8 | 0.84 | 10.46 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 0.86 | 13.2 | 11.8 | -1.6 to 32.9 | 1.11 | 4.05 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | Ac | 1.03 | 14.0 | 15.3 | -1.6 to 32.9 | 1.12 | 5.05 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 1.99 | 18.2 | 17.2 | -1.1 to 33.0 | 0.87 | 11.07 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | Ac | 2.01 | 18.2 | 17.2 | -1.1 to 33.8 | 0.87 | 11.17 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 1.10 | 20.1 | 13.2 | -1.5 to 33.0 | 1.17 | 5.41 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | Ac | 1.22 | 21.1 | 18.3 | -2.4 to 33.0 | 1.19 | 6.12 |

## P20: 20 rows per batch, every level once

### P20, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac |
|---|---|---|
| ours, free | 0.624 | 0.624 |
| ours, free-q (three step sizes) | 0.632 | 0.632 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 1.499 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.867 | 0.866 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.443 | 1.443 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.854 | 0.854 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.841 | 0.840 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.859 | 0.859 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.856 | 0.851 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.932 | 0.928 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.755 | 0.747 |
| B-E, detector, prior [1, 30], adaptive noise | 0.879 | 0.872 |
| C-E, detector, prior [1, 30], adaptive noise | 0.931 | 0.928 |
| RRA, detector, prior [1, 30], adaptive noise | 0.734 | 0.728 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.819 | 0.818 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.854 | 0.853 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.814 | 0.813 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.802 | 0.795 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.844 | 0.842 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.831 | 0.826 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.823 | 0.823 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.816 | 0.815 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.873 | 0.873 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.869 | 0.864 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.861 | 0.860 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.737 | 0.732 |

### P20, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: RRA, detector, prior [1, 30], adaptive noise; under Ac: RRA, detector, prior [1, 30], adaptive noise.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac |
|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.875 | 1.253 | 3 of 3 | +0.875 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.243 | 0.057 | 3 of 3 | +0.242 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | +0.819 | 0.512 | 3 of 3 | +0.819 |
| B-E, detector, prior [1, 30], noise 0.05 | free | +0.230 | 0.057 | 3 of 3 | +0.230 |
| C-E, detector, prior [1, 30], noise 0.05 | free | +0.216 | 0.020 | 3 of 3 | +0.216 |
| RRA, detector, prior [1, 30], noise 0.05 | free | +0.235 | 0.114 | 3 of 3 | +0.235 |
| B-E, detector, prior [1, 30], noise 0.10 | free | +0.232 | 0.147 | 3 of 3 | +0.227 |
| C-E, detector, prior [1, 30], noise 0.10 | free | +0.308 | 0.056 | 3 of 3 | +0.304 |
| RRA, detector, prior [1, 30], noise 0.10 | free | +0.131 | 0.074 | 3 of 3 | +0.123 |
| B-E, detector, prior [1, 30], adaptive noise | free | +0.254 | 0.115 | 3 of 3 | +0.248 |
| C-E, detector, prior [1, 30], adaptive noise | free | +0.307 | 0.048 | 3 of 3 | +0.303 |
| RRA, detector, prior [1, 30], adaptive noise | free | +0.110 | 0.117 | 3 of 3 | +0.104 |
| **lowest configuration of each column** | free | +0.110 | 0.117 | 3 of 3 | +0.104 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.867 | 1.253 | 3 of 3 | +0.868 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.235 | 0.063 | 3 of 3 | +0.235 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.812 | 0.513 | 3 of 3 | +0.811 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.222 | 0.053 | 3 of 3 | +0.222 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.209 | 0.022 | 3 of 3 | +0.208 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.228 | 0.113 | 3 of 3 | +0.227 |
| B-E, detector, prior [1, 30], noise 0.10 | free-q | +0.225 | 0.141 | 3 of 3 | +0.220 |
| C-E, detector, prior [1, 30], noise 0.10 | free-q | +0.300 | 0.060 | 3 of 3 | +0.296 |
| RRA, detector, prior [1, 30], noise 0.10 | free-q | +0.123 | 0.070 | 3 of 3 | +0.115 |
| B-E, detector, prior [1, 30], adaptive noise | free-q | +0.247 | 0.119 | 3 of 3 | +0.240 |
| C-E, detector, prior [1, 30], adaptive noise | free-q | +0.299 | 0.051 | 3 of 3 | +0.296 |
| RRA, detector, prior [1, 30], adaptive noise | free-q | +0.103 | 0.111 | 3 of 3 | +0.096 |
| **lowest configuration of each column** | free-q | +0.103 | 0.111 | 3 of 3 | +0.096 |

| ours minus ours | A | Ac |
|---|---|---|
| free-q - free | +0.008 | +0.008 |

### P20, every configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 5 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 0.911 | 1.125 | 5.7 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.867 | 0.645 | 0.542 | 3.3 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.443 | 0.827 | 1.119 | 3.0 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.854 | 0.639 | 0.553 | 4.3 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.841 | 0.632 | 0.519 | 3.7 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.859 | 0.641 | 0.552 | 3.3 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.856 | 0.641 | 0.536 | 4.7 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.932 | 0.665 | 0.598 | 3.3 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.755 | 0.591 | 0.439 | 4.7 |
| B-E, detector, prior [1, 30], adaptive noise | 0.879 | 0.657 | 0.526 | 3.3 |
| C-E, detector, prior [1, 30], adaptive noise | 0.931 | 0.671 | 0.590 | 2.7 |
| RRA, detector, prior [1, 30], adaptive noise ** | 0.734 | 0.578 | 0.367 | 5.0 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.819 | 0.631 | 0.511 | 5.0 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.854 | 0.643 | 0.560 | 4.3 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.814 | 0.632 | 0.498 | 5.0 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 * | 0.802 | 0.616 | 0.452 | 5.3 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.844 | 0.649 | 0.524 | 5.0 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.831 | 0.644 | 0.441 | 4.3 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.823 | 0.610 | 0.492 | 5.0 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 * | 0.816 | 0.605 | 0.487 | 6.0 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.873 | 0.645 | 0.552 | 4.0 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.869 | 0.626 | 0.517 | 4.7 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.861 | 0.644 | 0.550 | 3.3 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.737 | 0.587 | 0.354 | 5.0 |

### P20, by batch since the change, no change point given (RMSE, A)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 0.697 | 0.671 | 0.627 | 0.547 | 0.605 |
| ours, free-q (three step sizes) | 0.701 | 0.672 | 0.640 | 0.587 | 0.609 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.908 | 2.714 | 1.475 | 0.966 | 1.386 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.896 | 1.957 | 0.716 | 0.538 | 0.629 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.913 | 1.916 | 2.934 | 2.124 | 0.791 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.908 | 1.885 | 0.645 | 0.513 | 0.635 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.902 | 1.826 | 0.691 | 0.533 | 0.626 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.909 | 1.932 | 0.617 | 0.508 | 0.626 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.790 | 1.912 | 0.768 | 0.590 | 0.633 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.807 | 2.240 | 0.984 | 0.629 | 0.624 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.794 | 1.440 | 0.642 | 0.567 | 0.620 |
| B-E, detector, prior [1, 30], adaptive noise | 0.797 | 1.971 | 0.865 | 0.606 | 0.636 |
| C-E, detector, prior [1, 30], adaptive noise | 0.801 | 2.257 | 0.954 | 0.622 | 0.617 |
| RRA, detector, prior [1, 30], adaptive noise | 0.797 | 1.288 | 0.627 | 0.552 | 0.616 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.910 | 1.507 | 0.618 | 0.527 | 0.670 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.908 | 1.865 | 0.646 | 0.521 | 0.639 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.909 | 1.490 | 0.626 | 0.513 | 0.669 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.796 | 1.595 | 0.703 | 0.559 | 0.660 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.910 | 1.519 | 0.618 | 0.528 | 0.716 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.782 | 1.438 | 0.796 | 0.573 | 0.726 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.902 | 1.728 | 0.711 | 0.518 | 0.621 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.902 | 1.682 | 0.700 | 0.529 | 0.624 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.902 | 2.004 | 0.710 | 0.519 | 0.622 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.807 | 1.942 | 0.947 | 0.610 | 0.618 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.911 | 1.922 | 0.617 | 0.508 | 0.632 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.800 | 1.205 | 0.626 | 0.552 | 0.649 |

### P20, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 0.671 under A.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 60 | 3.290 | 13 | 2.171 | 27 | 2.439 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 40 | 0.312 | 0 | - | 60 | 2.518 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 40 | 0.325 | 20 | 2.404 | 40 | 2.531 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 47 | 0.596 | 33 | 2.596 | 20 | 2.447 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 47 | 0.377 | 0 | - | 53 | 2.478 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 40 | 0.446 | 27 | 2.665 | 33 | 2.393 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 53 | 0.755 | 20 | 2.765 | 27 | 2.810 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 47 | 0.460 | 0 | - | 53 | 3.045 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 73 | 0.771 | 20 | 2.311 | 7 | 3.199 |
| B-E, detector, prior [1, 30], adaptive noise | A | 47 | 0.628 | 13 | 2.187 | 40 | 2.838 |
| C-E, detector, prior [1, 30], adaptive noise | A | 40 | 0.440 | 0 | - | 60 | 2.899 |
| RRA, detector, prior [1, 30], adaptive noise | A | 73 | 0.654 | 27 | 2.466 | 0 | - |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | A | 67 | 0.777 | 27 | 2.698 | 7 | 2.216 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | A | 47 | 0.774 | 33 | 2.636 | 20 | 2.228 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | A | 60 | 0.787 | 27 | 2.380 | 13 | 2.316 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | A | 67 | 0.639 | 20 | 2.676 | 13 | 2.571 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 67 | 0.777 | 27 | 2.739 | 7 | 2.189 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 73 | 0.641 | 7 | 2.311 | 20 | 3.163 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | A | 60 | 0.326 | 7 | 2.457 | 33 | 2.769 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | A | 67 | 0.378 | 7 | 2.457 | 27 | 2.984 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | A | 40 | 0.315 | 7 | 2.396 | 53 | 2.601 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 60 | 0.368 | 7 | 2.646 | 33 | 3.121 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 40 | 0.446 | 27 | 2.636 | 33 | 2.393 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 73 | 0.650 | 27 | 2.230 | 0 | - |

### P20, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.624 | 0.625 | -0.001 | 0.016 | +0.002 |
| ours, free-q (three step sizes) | A | 0.632 | 0.629 | +0.003 | 0.012 | +0.003 |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.67 / 0.67, 0.29 / 0.29, 0.03 / 0.04.

### P20, against the projected target of the emulator (A)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator.

| method | RMSE | MAE | early MAE, first visits |
|---|---|---|---|
| ours, free | 0.233 | 0.137 | 0.092 |
| ours, free-q (three step sizes) | 0.223 | 0.119 | 0.085 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.125 | 0.544 | 0.749 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.542 | 0.284 | 0.459 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.119 | 0.457 | 1.034 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.553 | 0.280 | 0.440 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.519 | 0.274 | 0.412 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.552 | 0.292 | 0.478 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.536 | 0.257 | 0.474 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.598 | 0.286 | 0.576 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.439 | 0.210 | 0.294 |
| B-E, detector, prior [1, 30], adaptive noise | 0.526 | 0.265 | 0.505 |
| C-E, detector, prior [1, 30], adaptive noise | 0.590 | 0.285 | 0.596 |
| RRA, detector, prior [1, 30], adaptive noise | 0.367 | 0.191 | 0.244 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.511 | 0.267 | 0.352 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.560 | 0.284 | 0.451 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.498 | 0.268 | 0.360 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.452 | 0.234 | 0.329 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.524 | 0.284 | 0.355 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.441 | 0.251 | 0.345 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.492 | 0.255 | 0.352 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.487 | 0.253 | 0.330 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.552 | 0.288 | 0.472 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.517 | 0.250 | 0.437 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.550 | 0.292 | 0.476 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.354 | 0.197 | 0.227 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |

### P20, by level

RMSE at a level under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 0.697 | 0.307 | 0.270 | 0.298 | 0.699 | 1.050 |
| ours, free-q (three step sizes) | 0.701 | 0.274 | 0.268 | 0.302 | 0.694 | 1.085 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.908 | 0.498 | 0.432 | 0.303 | 1.108 | 3.080 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.896 | 0.343 | 0.816 | 0.300 | 0.994 | 1.352 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.913 | 0.335 | 0.626 | 0.409 | 1.049 | 3.052 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.908 | 0.557 | 0.836 | 0.458 | 0.815 | 1.233 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.902 | 0.348 | 0.809 | 0.301 | 0.880 | 1.327 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.909 | 0.465 | 0.620 | 0.702 | 0.814 | 1.305 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.790 | 0.338 | 0.880 | 0.622 | 0.904 | 1.237 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.807 | 0.326 | 0.701 | 0.744 | 0.693 | 1.685 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.794 | 0.335 | 0.539 | 0.781 | 0.709 | 1.071 |
| B-E, detector, prior [1, 30], adaptive noise | 0.797 | 0.326 | 0.630 | 0.637 | 1.003 | 1.364 |
| C-E, detector, prior [1, 30], adaptive noise | 0.801 | 0.326 | 0.678 | 0.766 | 0.870 | 1.565 |
| RRA, detector, prior [1, 30], adaptive noise | 0.797 | 0.326 | 0.281 | 0.544 | 0.808 | 1.190 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 0.910 | 0.557 | 0.688 | 0.666 | 0.744 | 1.123 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 0.908 | 0.557 | 0.836 | 0.672 | 0.762 | 1.169 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 0.909 | 0.542 | 0.648 | 0.585 | 0.840 | 1.121 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 0.796 | 0.336 | 0.662 | 0.326 | 0.996 | 1.202 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.910 | 0.557 | 0.696 | 0.684 | 0.774 | 1.193 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.782 | 0.331 | 0.562 | 0.486 | 0.984 | 1.315 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 0.902 | 0.347 | 0.465 | 0.297 | 0.888 | 1.393 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 0.902 | 0.346 | 0.470 | 0.302 | 0.804 | 1.418 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 0.902 | 0.348 | 0.809 | 0.301 | 1.008 | 1.366 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.807 | 0.319 | 0.480 | 0.448 | 0.802 | 1.584 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 0.911 | 0.465 | 0.620 | 0.703 | 0.824 | 1.303 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 0.800 | 0.326 | 0.280 | 0.544 | 0.847 | 1.173 |

Bias (estimate - truth) under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.527 | -0.080 | -0.254 | -0.291 | -0.697 | -1.045 |
| ours, free-q (three step sizes) | -0.528 | -0.073 | -0.258 | -0.300 | -0.694 | -1.082 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | -0.498 | -0.154 | -0.330 | -0.291 | -0.923 | -2.881 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | -0.488 | -0.092 | -0.496 | -0.290 | -0.876 | -1.236 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | -0.501 | -0.089 | -0.412 | -0.338 | -0.912 | -2.321 |
| B-E, detector, prior [1, 30], noise 0.05 | -0.495 | -0.185 | -0.487 | -0.360 | -0.768 | -1.164 |
| C-E, detector, prior [1, 30], noise 0.05 | -0.489 | -0.094 | -0.494 | -0.291 | -0.805 | -1.221 |
| RRA, detector, prior [1, 30], noise 0.05 | -0.499 | -0.146 | -0.415 | -0.450 | -0.765 | -1.192 |
| B-E, detector, prior [1, 30], noise 0.10 | -0.523 | -0.098 | -0.493 | -0.445 | -0.824 | -1.179 |
| C-E, detector, prior [1, 30], noise 0.10 | -0.541 | -0.090 | -0.444 | -0.495 | -0.690 | -1.445 |
| RRA, detector, prior [1, 30], noise 0.10 | -0.527 | -0.096 | -0.372 | -0.491 | -0.707 | -1.067 |
| B-E, detector, prior [1, 30], adaptive noise | -0.577 | -0.084 | -0.415 | -0.454 | -0.884 | -1.268 |
| C-E, detector, prior [1, 30], adaptive noise | -0.577 | -0.091 | -0.431 | -0.504 | -0.794 | -1.370 |
| RRA, detector, prior [1, 30], adaptive noise | -0.581 | -0.095 | -0.262 | -0.396 | -0.761 | -1.129 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | -0.497 | -0.184 | -0.430 | -0.448 | -0.736 | -1.111 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | -0.495 | -0.185 | -0.486 | -0.444 | -0.743 | -1.129 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | -0.495 | -0.173 | -0.422 | -0.420 | -0.790 | -1.109 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | -0.528 | -0.096 | -0.405 | -0.316 | -0.901 | -1.160 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | -0.497 | -0.184 | -0.432 | -0.469 | -0.762 | -1.169 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | -0.568 | -0.090 | -0.379 | -0.390 | -0.906 | -1.273 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | -0.489 | -0.092 | -0.339 | -0.286 | -0.806 | -1.249 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | -0.489 | -0.086 | -0.344 | -0.289 | -0.755 | -1.264 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | -0.489 | -0.093 | -0.490 | -0.291 | -0.876 | -1.235 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | -0.541 | -0.089 | -0.340 | -0.361 | -0.757 | -1.386 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | -0.499 | -0.146 | -0.414 | -0.452 | -0.776 | -1.193 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | -0.582 | -0.096 | -0.260 | -0.401 | -0.800 | -1.140 |

### P20, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.22 | 18.4 | 11.1 | -0.2 to 32.4 | 0.10 | 7.20 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.26 | 19.1 | 11.1 | -0.2 to 32.4 | 0.10 | 7.44 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.81 | 18.5 | 15.6 | 0.1 to 32.7 | 0.10 | 10.74 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.82 | 18.9 | 15.6 | 0.1 to 32.9 | 0.09 | 10.80 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 1.34 | 16.1 | 12.2 | -0.8 to 32.7 | 0.14 | 7.91 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.33 | 15.5 | 12.2 | -0.8 to 33.0 | 0.14 | 7.82 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 1.89 | 18.9 | 16.1 | -0.5 to 32.6 | 0.09 | 11.27 |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 1.91 | 20.0 | 16.1 | -0.5 to 32.8 | 0.09 | 11.39 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 1.84 | 18.8 | 15.6 | -0.5 to 33.3 | 0.10 | 10.94 |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 1.86 | 19.9 | 15.6 | -0.5 to 33.3 | 0.10 | 11.06 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 1.94 | 20.4 | 16.1 | -0.5 to 32.9 | 0.12 | 11.53 |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 1.95 | 20.3 | 16.1 | -0.5 to 32.9 | 0.12 | 11.59 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 0.75 | 13.7 | 10.6 | -2.2 to 32.9 | 0.03 | 4.50 |
| B-E, detector, prior [1, 30], noise 0.10 | Ac | 1.05 | 14.5 | 16.1 | -2.2 to 32.9 | 0.03 | 6.26 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 0.75 | 14.4 | 10.6 | -0.3 to 33.1 | 0.03 | 4.46 |
| C-E, detector, prior [1, 30], noise 0.10 | Ac | 0.93 | 15.1 | 13.9 | -0.3 to 33.1 | 0.03 | 5.54 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 0.97 | 15.7 | 11.7 | -2.2 to 33.0 | 0.03 | 5.77 |
| RRA, detector, prior [1, 30], noise 0.10 | Ac | 1.23 | 16.5 | 16.7 | -2.2 to 33.0 | 0.03 | 7.34 |
| B-E, detector, prior [1, 30], adaptive noise | A | 0.83 | 14.7 | 12.2 | -1.9 to 32.7 | 0.19 | 4.80 |
| B-E, detector, prior [1, 30], adaptive noise | Ac | 1.05 | 15.4 | 15.0 | -1.9 to 33.4 | 0.19 | 6.13 |
| C-E, detector, prior [1, 30], adaptive noise | A | 0.81 | 14.2 | 11.1 | -0.2 to 32.5 | 0.11 | 4.72 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 0.98 | 14.1 | 15.0 | -0.2 to 32.8 | 0.11 | 5.75 |
| RRA, detector, prior [1, 30], adaptive noise | A | 0.81 | 15.1 | 10.6 | -1.9 to 32.7 | 0.07 | 4.79 |
| RRA, detector, prior [1, 30], adaptive noise | Ac | 1.03 | 15.1 | 15.6 | -1.9 to 33.4 | 0.07 | 6.11 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | A | 2.03 | 18.3 | 17.2 | -0.5 to 32.6 | 0.10 | 12.06 |
| B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | Ac | 2.03 | 19.5 | 17.2 | -0.5 to 33.0 | 0.10 | 12.11 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | A | 1.92 | 18.9 | 16.7 | -0.5 to 32.5 | 0.09 | 11.42 |
| B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | Ac | 1.93 | 20.0 | 16.7 | -0.5 to 32.7 | 0.09 | 11.51 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | A | 2.04 | 18.3 | 17.2 | -0.5 to 32.6 | 0.10 | 12.16 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | Ac | 2.07 | 19.5 | 17.2 | -0.5 to 33.0 | 0.10 | 12.30 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | A | 0.93 | 15.1 | 12.2 | -2.2 to 32.6 | 0.04 | 5.52 |
| B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | Ac | 1.23 | 15.7 | 16.1 | -2.2 to 33.1 | 0.04 | 7.31 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 2.03 | 18.2 | 17.2 | -0.5 to 32.5 | 0.10 | 12.06 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | Ac | 2.03 | 19.4 | 17.2 | -0.5 to 33.2 | 0.10 | 12.11 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 0.80 | 15.0 | 11.7 | -1.9 to 33.3 | 0.11 | 4.72 |
| B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | Ac | 0.99 | 15.1 | 15.6 | -1.9 to 33.3 | 0.11 | 5.85 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | A | 1.82 | 17.7 | 15.6 | -0.5 to 33.0 | 0.10 | 10.79 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | Ac | 1.81 | 17.7 | 15.6 | -0.5 to 33.0 | 0.10 | 10.75 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | A | 1.80 | 17.6 | 15.6 | -0.5 to 32.3 | 0.10 | 10.68 |
| C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | Ac | 1.79 | 18.0 | 15.6 | -0.5 to 32.7 | 0.10 | 10.63 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | A | 1.86 | 18.8 | 15.6 | -0.5 to 33.0 | 0.10 | 11.06 |
| C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | Ac | 1.88 | 19.9 | 15.6 | -0.5 to 33.0 | 0.10 | 11.17 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 0.75 | 14.3 | 11.1 | -0.3 to 32.4 | 0.03 | 4.46 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | Ac | 0.97 | 15.6 | 14.4 | -0.3 to 32.8 | 0.03 | 5.81 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | A | 1.94 | 20.4 | 16.1 | -0.5 to 32.9 | 0.12 | 11.54 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | Ac | 1.95 | 20.3 | 16.1 | -0.5 to 32.9 | 0.12 | 11.60 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | A | 0.90 | 15.0 | 11.7 | -1.9 to 33.3 | 0.09 | 5.32 |
| RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | Ac | 1.11 | 15.1 | 16.1 | -1.9 to 33.4 | 0.09 | 6.54 |

## R4: 4 rows per batch, levels come back

### R4, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac |
|---|---|---|
| ours, free | 0.752 | 0.752 |
| ours, free-q (three step sizes) | 0.734 | 0.734 |
| C-E, detector, prior [1, 30], adaptive noise | 1.249 | 1.236 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 1.019 | 2.135 |

### R4, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: C-E, detector, prior [1, 30]: warm-up 1, noise 0.10; under Ac: C-E, detector, prior [1, 30], adaptive noise. The published detector is outside its design on this stream, so nothing but the lowest is set against ours.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac |
|---|---|---|---|---|---|
| **lowest configuration of each column** | free | +0.267 | 0.530 | 2 of 3 | +0.485 |
| **lowest configuration of each column** | free-q | +0.285 | 0.549 | 3 of 3 | +0.503 |

| ours minus ours | A | Ac |
|---|---|---|
| free-q - free | -0.018 | -0.018 |

### R4, the lowest configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 23 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise | 1.249 | 0.722 | 0.960 | 25.0 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 ** | 1.019 | 0.655 | 0.759 | 29.7 |

### R4, by batch since the change, no change point given (RMSE, A)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 0.725 | 1.190 | 0.737 | 0.682 | 0.692 |
| ours, free-q (three step sizes) | 0.754 | 1.118 | 0.723 | 0.715 | 0.675 |
| C-E, detector, prior [1, 30], adaptive noise | 0.761 | 2.275 | 1.838 | 1.441 | 0.906 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.839 | 2.261 | 0.772 | 0.810 | 0.734 |

### R4, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 1.190 under A.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise | A | 91 | 1.132 | 1 | 9.943 | 7 | 9.189 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 93 | 1.113 | 4 | 12.737 | 3 | 2.549 |

### R4, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.752 | 0.753 | -0.001 | 0.028 | -0.002 |
| ours, free-q (three step sizes) | A | 0.734 | 0.728 | +0.006 | 0.048 | -0.003 |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.55 / 0.56, 0.44 / 0.43, 0.01 / 0.01.

### R4, against the projected target of the emulator (A)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator.

| method | RMSE | MAE | early MAE, first visits | early MAE, revisits |
|---|---|---|---|---|
| ours, free | 0.446 | 0.256 | 0.383 | 0.356 |
| ours, free-q (three step sizes) | 0.416 | 0.230 | 0.372 | 0.328 |
| C-E, detector, prior [1, 30], adaptive noise | 0.960 | 0.384 | 1.308 | 0.560 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 0.759 | 0.311 | 0.745 | 0.448 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |

### R4, by level

RMSE at a level under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 0.976 | 0.481 | 0.307 | 0.296 | 0.692 | 1.236 |
| ours, free-q (three step sizes) | 0.974 | 0.430 | 0.293 | 0.302 | 0.695 | 1.187 |
| C-E, detector, prior [1, 30], adaptive noise | 1.016 | 0.550 | 0.428 | 0.810 | 0.724 | 2.442 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 1.149 | 0.537 | 0.483 | 0.669 | 0.684 | 1.789 |

Bias (estimate - truth) under A.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.492 | +0.020 | -0.258 | -0.254 | -0.630 | -1.207 |
| ours, free-q (three step sizes) | -0.520 | +0.002 | -0.252 | -0.267 | -0.659 | -1.171 |
| C-E, detector, prior [1, 30], adaptive noise | -0.468 | +0.035 | -0.301 | -0.381 | -0.616 | -1.727 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | -0.547 | +0.016 | -0.322 | -0.325 | -0.673 | -1.275 |

### R4, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise | A | 1.02 | 17.1 | 17.5 | -2.0 to 32.6 | 1.13 | 5.00 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 1.49 | 19.7 | 18.5 | -2.0 to 33.7 | 1.16 | 7.76 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | A | 1.31 | 58.0 | 19.8 | -4.1 to 32.7 | 2.09 | 5.80 |
| C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | Ac | 1.81 | 46.0 | 20.0 | -3.1 to 33.7 | 2.15 | 8.71 |

## MODE0: the paper's drifting mode, 20 rows per batch, original order: one physical stream

Theta moves with every row; the truth of a batch is the mean theta of its rows, as in the paper's runner. It has no segments and no visits, and enters no verdict.

- MODE0, emulator A: ours, free 0.875, free-q 0.770. The paper's methods as published: B-E 0.808, C-E 0.809, RRA 0.788, with prior [1, 30]: B-E 0.803, C-E 0.804, RRA 0.784. Table 1 of the paper, Drifting: B-E 0.800, C-E 0.809, RRA 0.788.

**MODE0, RMSE**

| method | A | Ac |
|---|---|---|
| ours, free | 0.875 | 0.875 |
| ours, free-q (three step sizes) | 0.770 | 0.770 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.808 | 0.808 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.809 | 0.809 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.788 | 0.788 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.803 | 0.803 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.804 | 0.804 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.784 | 0.784 |

**MODE0, MAE**

| method | A | Ac |
|---|---|---|
| ours, free | 0.709 | 0.709 |
| ours, free-q (three step sizes) | 0.579 | 0.579 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.601 | 0.601 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.601 | 0.601 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.575 | 0.575 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.591 | 0.591 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.597 | 0.597 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.570 | 0.570 |

**MODE0, bias (estimate - truth)**

| method | A | Ac |
|---|---|---|
| ours, free | -0.001 | -0.001 |
| ours, free-q (three step sizes) | +0.013 | +0.013 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | +0.098 | +0.098 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | +0.099 | +0.099 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | +0.101 | +0.101 |
| B-E, detector, prior [1, 30], noise 0.05 | +0.098 | +0.098 |
| C-E, detector, prior [1, 30], noise 0.05 | +0.099 | +0.099 |
| RRA, detector, prior [1, 30], noise 0.05 | +0.106 | +0.106 |

### MODE0, theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by particle seed.

| configuration | minus | A | Ac |
|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | -0.066 | -0.066 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | -0.066 | -0.066 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | -0.087 | -0.087 |
| B-E, detector, prior [1, 30], noise 0.05 | free | -0.072 | -0.072 |
| C-E, detector, prior [1, 30], noise 0.05 | free | -0.070 | -0.070 |
| RRA, detector, prior [1, 30], noise 0.05 | free | -0.091 | -0.091 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.039 | +0.039 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.039 | +0.039 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.018 | +0.018 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.033 | +0.033 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.035 | +0.035 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.014 | +0.014 |
| free-q - free | ours | -0.105 | -0.105 |

### MODE0, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.875 | 0.872 | +0.003 | 0.053 | - |
| ours, free-q (three step sizes) | A | 0.770 | 0.769 | +0.001 | 0.028 | - |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.01 / 0.01, 0.01 / 0.01, 0.99 / 0.99.

### MODE0, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.3 | 0.0 | -0.2 to 23.2 | - | - |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.3 | 0.0 | -0.2 to 23.2 | - | - |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.2 | 0.0 | 0.6 to 23.1 | - | - |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | 0.6 to 23.1 | - | - |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.2 | 0.0 | -0.0 to 23.3 | - | - |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | -0.0 to 23.3 | - | - |
| B-E, detector, prior [1, 30], noise 0.05 | A | 0.01 | 2.5 | 0.3 | -0.8 to 23.5 | - | - |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 0.01 | 2.5 | 0.3 | -0.8 to 23.5 | - | - |
| C-E, detector, prior [1, 30], noise 0.05 | A | 0.00 | 0.2 | 0.0 | 0.4 to 23.5 | - | - |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | 0.4 to 23.5 | - | - |
| RRA, detector, prior [1, 30], noise 0.05 | A | 0.00 | 0.3 | 0.0 | -1.3 to 23.1 | - | - |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 0.00 | 0.3 | 0.0 | -1.3 to 23.1 | - | - |

## The other configurations with their own detectors

Streams where the published detector is outside its design. RMSE unless the column says otherwise.

| stream | configuration | A | Ac | Ac - A | A: MAE | A: first batch after a change | A: alarms per run |
|---|---|---|---|---|---|---|---|
| R4 | B-E, as published: detector, prior [3, 21], noise 0.05 | 3.642 | 3.617 | -0.024 | 1.729 | 9.583 | 30.7 |
| R4 | C-E, as published: detector, prior [3, 21], noise 0.05 | 5.470 | 4.691 | -0.779 | 2.158 | 9.606 | 33.3 |
| R4 | RRA, as published: detector, prior [3, 21], noise 0.05 | 3.519 | 3.753 | +0.234 | 1.543 | 8.646 | 20.7 |
| R4 | B-E, detector, prior [1, 30], noise 0.05 | 3.097 | 3.181 | +0.084 | 1.140 | 9.750 | 26.3 |
| R4 | C-E, detector, prior [1, 30], noise 0.05 | 5.074 | 4.300 | -0.773 | 1.735 | 8.669 | 30.7 |
| R4 | RRA, detector, prior [1, 30], noise 0.05 | 3.574 | 3.036 | -0.538 | 1.321 | 9.097 | 21.7 |
| R4 | B-E, detector, prior [1, 30], noise 0.10 | 3.537 | 3.551 | +0.015 | 1.206 | 10.567 | 21.7 |
| R4 | C-E, detector, prior [1, 30], noise 0.10 | 1.449 | 1.433 | -0.017 | 0.755 | 3.115 | 26.0 |
| R4 | RRA, detector, prior [1, 30], noise 0.10 | 3.056 | 2.931 | -0.124 | 1.156 | 9.826 | 22.7 |
| R4 | B-E, detector, prior [1, 30], adaptive noise | 3.536 | 3.483 | -0.053 | 1.219 | 10.206 | 20.0 |
| R4 | RRA, detector, prior [1, 30], adaptive noise | 2.773 | 2.805 | +0.032 | 1.031 | 9.237 | 23.3 |
| R4 | B-E, detector, prior [1, 30]: lambda 20, noise 0.05 | 3.193 | 3.088 | -0.105 | 1.256 | 10.088 | 26.0 |
| R4 | B-E, detector, prior [1, 30]: margin 0, cooldown 0, noise 0.05 | 3.220 | 3.396 | +0.175 | 1.221 | 9.682 | 23.3 |
| R4 | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.05 | 3.233 | 3.233 | -0.001 | 1.257 | 10.082 | 25.0 |
| R4 | B-E, detector, prior [1, 30]: lambda 20, margin 0, cooldown 0, noise 0.10 | 3.369 | 3.057 | -0.312 | 1.192 | 10.281 | 22.7 |
| R4 | B-E, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 3.068 | 3.007 | -0.062 | 1.165 | 9.426 | 25.3 |
| R4 | B-E, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 2.988 | 3.033 | +0.045 | 1.057 | 9.314 | 20.7 |
| R4 | C-E, detector, prior [1, 30]: warm-up 1, noise 0.05 | 2.076 | 2.075 | -0.001 | 0.859 | 6.132 | 38.0 |
| R4 | C-E, detector, prior [1, 30]: warm-up 1, threshold 0.10, kappa 0.10, noise 0.05 | 3.090 | 3.088 | -0.002 | 1.115 | 6.902 | 38.7 |
| R4 | C-E, detector, prior [1, 30]: warm-up 2, noise 0.05 | 3.787 | 3.775 | -0.012 | 1.366 | 8.386 | 32.7 |
| R4 | RRA, detector, prior [1, 30]: constant hazard 0.02, noise 0.05 | 3.181 | 2.992 | -0.189 | 1.270 | 8.102 | 22.0 |
| R4 | RRA, detector, prior [1, 30]: constant hazard 0.02, adaptive noise | 2.719 | 2.539 | -0.180 | 1.047 | 8.946 | 21.7 |

## Run

| what | value |
|---|---|
| stage | 1 |
| responses | the plant's |
| ensembles | none |
| v5.21's freeze record | not used |
| manifest | 85679355fbcc |
| commit of the launch | b2b897673c98 |
| runs of the paper's methods | 888 |
| made by | scores.py 758f8748efd2, report.py d564ea888309, summary.py de88f93c4955; commit b62805abdbf9 |
