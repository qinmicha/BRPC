# v5.22, stage 2: our filter and the paper's methods, nobody told a change point

## The paper's methods with theta clipped to [1, 30] min: Ac - A (RMSE, minutes; below 0: clipping helps)

| stream | configuration | A | Ac | Ac - A |
|---|---|---|---|---|
| PAPER | B-E, as published: detector, prior [3, 21], noise 0.05 | 0.971 | 0.971 | -0.000 |
| PAPER | C-E, as published: detector, prior [3, 21], noise 0.05 | 0.928 | 0.928 | +0.000 |
| PAPER | RRA, as published: detector, prior [3, 21], noise 0.05 | 1.498 | 1.498 | +0.000 |
| PAPER | B-E, detector, prior [1, 30], noise 0.05 | 0.938 | 0.938 | -0.000 |
| PAPER | C-E, detector, prior [1, 30], noise 0.05 | 0.897 | 0.897 | +0.000 |
| PAPER | RRA, detector, prior [1, 30], noise 0.05 | 0.836 | 0.836 | -0.000 |
| PAPER | B-E, detector, prior [1, 30], noise 0.10 | 0.929 | 0.907 | -0.022 |
| PAPER | C-E, detector, prior [1, 30], noise 0.10 | 0.978 | 0.974 | -0.004 |
| PAPER | RRA, detector, prior [1, 30], noise 0.10 | 0.875 | 0.794 | -0.081 |
| PAPER | B-E, detector, prior [1, 30], adaptive noise | 0.810 | 0.759 | -0.051 |
| PAPER | C-E, detector, prior [1, 30], adaptive noise | 0.876 | 0.880 | +0.004 |
| PAPER | RRA, detector, prior [1, 30], adaptive noise | 0.799 | 0.799 | -0.000 |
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
| R4 | C-E, detector, prior [1, 30], adaptive noise | 1.249 | 1.236 | -0.012 |
| MODE0 | B-E, as published: detector, prior [3, 21], noise 0.05 | 0.798 | 0.798 | -0.000 |
| MODE0 | C-E, as published: detector, prior [3, 21], noise 0.05 | 0.816 | 0.816 | +0.000 |
| MODE0 | RRA, as published: detector, prior [3, 21], noise 0.05 | 0.783 | 0.783 | +0.000 |
| MODE0 | B-E, detector, prior [1, 30], noise 0.05 | 0.795 | 0.795 | -0.000 |
| MODE0 | C-E, detector, prior [1, 30], noise 0.05 | 0.808 | 0.808 | +0.000 |
| MODE0 | RRA, detector, prior [1, 30], noise 0.05 | 0.785 | 0.785 | -0.000 |

## What this is

Descriptive, no pass or fail. The question is how emulator and filter act together on historical observations: the rows were used many times and E was chosen after looking at them, so every number is optimistic and nothing here is a confirmation.

- Read methods against each other only inside one emulator, emulators only inside one method. Ours with E is not to be set against published numbers as a comparison of methods.
- E is 5 emulators, each the mean of five networks, scored one by one; E's columns give mean, SD and range over them. They are E 52100, E 52120, E 52140, E 52160, E 52180 of v5.21's twenty.
- Ac is A with theta clipped to [1, 30] min as E does it (sensitivity). For our filters, which stay inside, it is A.
- Ours, free and free-q, is a particle filter: 1,024 particles, of which every step redraws 25 % with importance weights; 3 particle seeds on PAPER and MODE0, paired with those of the paper's methods, one on every redraw, the same under every emulator. The same model on a grid of 1,201 points stands in a table of its own, a numerical reference that no difference or verdict uses. Where the two RMSE differ by more than 0.02 min, the particle filter's number is not used ("-").
- RMSE is that of a run, then the mean over runs, everywhere.
- B-E, C-E and RRA are the authors' published code. Its runner takes the mass of a new expert from the existing experts' predictive likelihoods, the paper's Eq. 30 from the new expert's own: the results hold for that code.
- P20 and R4 are redraws of the 1,200 rows of PAPER, not new data; PAPER is one stream, whatever the number of particle seeds.
- B-E as published on PAPER, with A: RMSE mean 0.971, median 1.023 over 3 particle seeds; Table 1 of the paper: 0.957. B-E's is reproduced only in the median. (Over ten seeds, stage 1.)
- C-E as published on PAPER, with A: RMSE mean 0.928, median 0.897 over 3 particle seeds; Table 1 of the paper: 1.056.
- RRA as published on PAPER, with A: RMSE mean 1.498, median 1.746 over 3 particle seeds; Table 1 of the paper: 1.048. **RRA's Table 1 mean is not reproduced.** (Over ten seeds, stage 1.)
- Note: B-E and RRA keep at most 5 experts (_prune_keep_anchor) and the runner's posterior mean (_aggregate_particles) sums the kept experts' masses without renormalising them, so the estimate shrinks towards the standardisation mean 15.59 min.  In the runs looked at (seed 0 of the paper's stream, two splits of P20, one of R20, one of R4) the kept mass falls to about 0.98-0.99 and the shift reaches about 0.1-0.2 min, always towards 15.6 min; it raises B-E's RMSE there by 0.003-0.011 min with the true change points (RRA's by up to 0.008).  This is their code, left unchanged; C-E has one expert and is not affected, so C-E is the cleanest matched-noise row.
- Values of A's runs that s13 holds too and that were compared one by one, all equal: 15,475.

- Nobody is told a change here. free: one particle filter over the whole stream, no segment, no history. free-q: three of them with q = 0.05, 0.4833 and 2.0 min per batch, averaged with weights from all their past one-step evidences; the noise scale is set from the responses, so that evidence is a pseudo-likelihood score and free-q an adaptive weighting by it.
- These arms were chosen after an independent review had looked at the historical rows, with their approximate result known: they describe, they do not confirm.
- The paper's methods run with their own detectors. They can restart in the batch that raises the alarm, and then estimate it from the prior and this batch alone; the tables of the change batches show when they did. The code's hazard is 1 / (lambda + run length in rows), lambda = 200 as published; "constant hazard 0.02" is 0.02 for every batch.
- "Lowest" is the configuration with the lowest RMSE of ALL that ran on the stream with their own detector, of B-E, C-E and RRA together. It is chosen on the scored rows, so it favours the paper's methods.
- On PAPER and P20 the published settings are the paper's own design and the comparison is direct. On R20, R4 and P4 the published detector is outside its design: there only the lowest configuration is set against ours, and the others are in one table at the end.
- free-q costs three times what free does, one filter for every step size; measured, median seconds of a run: A 0.7 and 2.2; E 5.4 and 16.3.

## Verdicts

D = RMSE of theirs - RMSE of free, paired by run; theirs is the lowest of their configurations on the stream, chosen on the scored runs. The rule was fixed before any run of the study.

- Clear for one side on a stream: |D| at least 0.05 min, every run on that side, and |D| at least 2 standard errors over the runs. Level: |D| at most 0.02 min and 2 standard errors at most 0.05 min. Otherwise unclear.
- Clear overall: PAPER, P20 and R4 give the same verdict under A; under E the mean of the five ensembles gives it too, with at least 4 of the five on that side; free is within 0.02 min of the grid.
- PAPER is one physical stream: its standard error is particle noise only. The three streams are rows of the same factory: "clear" means clear on these rows. Ac is shown and decides nothing.
- Under A the verdict is that of stage 1, which has more particle seeds and all configurations; A and Ac on the runs of this stage stand beside E.

| stream | emulator | theirs: the lowest | of | theirs | free | D | two standard errors | runs on that side | ensembles on that side | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| PAPER | A, stage 1 | RRA, detector, prior [1, 30], noise 0.10 | 24 | 0.816 | 0.695 | +0.121 | 0.041 | 10 of 10 | - | clear for ours |
| PAPER | A, these runs | RRA, detector, prior [1, 30], adaptive noise | 12 | 0.799 | 0.695 | +0.104 | 0.053 | 3 of 3 | - | clear for ours |
| PAPER | Ac | B-E, detector, prior [1, 30], adaptive noise | 12 | 0.759 | 0.695 | +0.064 | 0.008 | 3 of 3 | - | clear for ours |
| PAPER | E, mean of 5 | RRA, detector, prior [1, 30], adaptive noise | 12 | 0.502 | 0.379 | +0.123 | 0.072 | 3 of 3 | 5 of 5 | clear for ours |
| P20 | A, stage 1 | RRA, detector, prior [1, 30], adaptive noise | 24 | 0.734 | 0.624 | +0.110 | 0.117 | 3 of 3 | - | unclear |
| P20 | A, these runs | RRA, detector, prior [1, 30], adaptive noise | 12 | 0.734 | 0.624 | +0.110 | 0.117 | 3 of 3 | - | unclear |
| P20 | Ac | RRA, detector, prior [1, 30], adaptive noise | 12 | 0.728 | 0.624 | +0.104 | 0.119 | 3 of 3 | - | unclear |
| P20 | E, mean of 5 | RRA, detector, prior [1, 30], noise 0.10 | 12 | 0.523 | 0.363 | +0.160 | 0.086 | 3 of 3 | 5 of 5 | clear for ours |
| R4 | A, stage 1 | C-E, detector, prior [1, 30]: warm-up 1, noise 0.10 | 24 | 1.019 | 0.752 | +0.267 | 0.530 | 2 of 3 | - | unclear |
| R4 | A, these runs | C-E, detector, prior [1, 30], adaptive noise | 12 | 1.249 | 0.752 | +0.497 | 0.995 | 2 of 3 | - | unclear |
| R4 | Ac | C-E, detector, prior [1, 30], adaptive noise | 12 | 1.236 | 0.752 | +0.485 | 1.004 | 1 of 3 | - | unclear |
| R4 | E, mean of 5 | C-E, detector, prior [1, 30], adaptive noise | 12 | 0.428 | 0.526 | -0.098 | 0.049 | 3 of 3 | 5 of 5 | clear for theirs |

- **PAPER, emulator A, stage 1: clear for ours on these rows.** Lowest of their 24 configurations: RRA, detector, prior [1, 30], noise 0.10, RMSE 0.816; free 0.695; D +0.121 min, two standard errors 0.041 (particle noise only: one physical stream), 10 of 10 runs on that side. D of the others: as published B-E +0.428, C-E +0.267, RRA +0.804; with prior [1, 30] B-E +0.253, C-E +0.219, RRA +0.182.
- **PAPER, E, mean of the 5 ensembles: clear for ours on these rows.** Lowest of their 12 configurations: RRA, detector, prior [1, 30], adaptive noise, RMSE 0.502; free 0.379; D +0.123 min, two standard errors 0.072 (particle noise only: one physical stream), 3 of 3 runs on that side, 5 of 5 ensembles. D of the others: as published B-E +0.821, C-E +0.434, RRA +0.884; with prior [1, 30] B-E +0.263, C-E +0.278, RRA +0.341.
- **P20, emulator A, stage 1: unclear.** Lowest of their 24 configurations: RRA, detector, prior [1, 30], adaptive noise, RMSE 0.734; free 0.624; D +0.110 min, two standard errors 0.117, 3 of 3 runs on that side. D of the others: as published B-E +0.875, C-E +0.243, RRA +0.819; with prior [1, 30] B-E +0.230, C-E +0.216, RRA +0.235.
- **P20, E, mean of the 5 ensembles: clear for ours on these rows.** Lowest of their 12 configurations: RRA, detector, prior [1, 30], noise 0.10, RMSE 0.523; free 0.363; D +0.160 min, two standard errors 0.086, 3 of 3 runs on that side, 5 of 5 ensembles. D of the others: as published B-E +1.045, C-E +0.448, RRA +0.964; with prior [1, 30] B-E +0.273, C-E +0.239, RRA +0.268.
- **R4, emulator A, stage 1: unclear.** Lowest of their 24 configurations: C-E, detector, prior [1, 30]: warm-up 1, noise 0.10, RMSE 1.019; free 0.752; D +0.267 min, two standard errors 0.530, 2 of 3 runs on that side.
- **R4, E, mean of the 5 ensembles: clear for theirs on these rows.** Lowest of their 12 configurations: C-E, detector, prior [1, 30], adaptive noise, RMSE 0.428; free 0.526; D -0.098 min, two standard errors 0.049, 3 of 3 runs on that side, 5 of 5 ensembles.

In our favour: their lowest configuration under A is a detector setting that did not run with the ensembles, on R4 (C-E, detector, prior [1, 30]: warm-up 1, noise 0.10). There E is judged against a weaker candidate.

**Overall: unclear.** PAPER under A: clear for ours; PAPER under E: clear for ours, with 5 of 5 ensembles on that side; P20 under A: unclear; P20 under E: clear for ours, with 5 of 5 ensembles on that side; R4 under A: unclear; R4 under E: clear for theirs, with 5 of 5 ensembles on that side. Stage 3 would need a new amendment of the specification that names the cells.

## PAPER: the paper's own stream, 20 rows per batch, original order: one physical stream

### PAPER, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | 0.695 | 0.695 | 0.379 | 0.104 | 0.216 to 0.482 |
| ours, free-q (three step sizes) | 0.693 | 0.693 | 0.335 | 0.113 | 0.153 to 0.428 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.971 | 0.971 | 1.200 | 0.586 | 0.719 to 2.117 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.928 | 0.928 | 0.813 | 0.082 | 0.696 to 0.921 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.498 | 1.498 | 1.263 | 0.394 | 0.721 to 1.687 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.938 | 0.938 | 0.642 | 0.119 | 0.550 to 0.843 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.897 | 0.897 | 0.657 | 0.076 | 0.579 to 0.771 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.836 | 0.836 | 0.720 | 0.215 | 0.534 to 0.991 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.929 | 0.907 | 0.519 | 0.065 | 0.418 to 0.580 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.978 | 0.974 | 0.633 | 0.110 | 0.477 to 0.763 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.875 | 0.794 | 0.513 | 0.080 | 0.415 to 0.616 |
| B-E, detector, prior [1, 30], adaptive noise | 0.810 | 0.759 | 0.520 | 0.067 | 0.422 to 0.598 |
| C-E, detector, prior [1, 30], adaptive noise | 0.876 | 0.880 | 0.633 | 0.110 | 0.477 to 0.763 |
| RRA, detector, prior [1, 30], adaptive noise | 0.799 | 0.799 | 0.502 | 0.092 | 0.414 to 0.637 |

### PAPER, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: RRA, detector, prior [1, 30], adaptive noise; under Ac: B-E, detector, prior [1, 30], adaptive noise; under E: RRA, detector, prior [1, 30], adaptive noise.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac | E, mean (SD; range) | ensembles above 0 |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.276 | 0.126 | 3 of 3 | +0.276 | +0.821 (SD 0.539; +0.375 to +1.686) | 5 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.233 | 0.092 | 3 of 3 | +0.233 | +0.434 (SD 0.085; +0.352 to +0.572) | 5 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | +0.803 | 0.607 | 3 of 3 | +0.803 | +0.884 (SD 0.303; +0.506 to +1.265) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free | +0.243 | 0.009 | 3 of 3 | +0.243 | +0.263 (SD 0.085; +0.185 to +0.362) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free | +0.202 | 0.014 | 3 of 3 | +0.202 | +0.278 (SD 0.062; +0.234 to +0.382) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free | +0.141 | 0.059 | 3 of 3 | +0.141 | +0.341 (SD 0.153; +0.189 to +0.510) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.10 | free | +0.234 | 0.113 | 3 of 3 | +0.212 | +0.140 (SD 0.049; +0.071 to +0.202) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.10 | free | +0.283 | 0.036 | 3 of 3 | +0.279 | +0.253 (SD 0.084; +0.133 to +0.363) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.10 | free | +0.180 | 0.067 | 3 of 3 | +0.099 | +0.134 (SD 0.103; +0.042 to +0.291) | 5 of 5 |
| B-E, detector, prior [1, 30], adaptive noise | free | +0.115 | 0.104 | 3 of 3 | +0.064 | +0.141 (SD 0.040; +0.102 to +0.206) | 5 of 5 |
| C-E, detector, prior [1, 30], adaptive noise | free | +0.181 | 0.008 | 3 of 3 | +0.185 | +0.253 (SD 0.084; +0.133 to +0.363) | 5 of 5 |
| RRA, detector, prior [1, 30], adaptive noise | free | +0.104 | 0.053 | 3 of 3 | +0.104 | +0.123 (SD 0.071; +0.045 to +0.224) | 5 of 5 |
| **lowest configuration of each column** | free | +0.104 | 0.053 | 3 of 3 | +0.064 | +0.123 (SD 0.071; +0.045 to +0.224) | 5 of 5 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.278 | 0.125 | 3 of 3 | +0.278 | +0.865 (SD 0.528; +0.421 to +1.716) | 5 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.235 | 0.090 | 3 of 3 | +0.235 | +0.478 (SD 0.095; +0.398 to +0.635) | 5 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.805 | 0.607 | 3 of 3 | +0.805 | +0.927 (SD 0.293; +0.568 to +1.291) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.245 | 0.007 | 3 of 3 | +0.245 | +0.307 (SD 0.098; +0.212 to +0.415) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.204 | 0.015 | 3 of 3 | +0.204 | +0.322 (SD 0.075; +0.268 to +0.445) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.143 | 0.059 | 3 of 3 | +0.143 | +0.385 (SD 0.157; +0.216 to +0.563) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.10 | free-q | +0.236 | 0.113 | 3 of 3 | +0.214 | +0.184 (SD 0.053; +0.124 to +0.265) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.10 | free-q | +0.285 | 0.035 | 3 of 3 | +0.281 | +0.297 (SD 0.092; +0.179 to +0.425) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.10 | free-q | +0.182 | 0.068 | 3 of 3 | +0.101 | +0.178 (SD 0.111; +0.068 to +0.353) | 5 of 5 |
| B-E, detector, prior [1, 30], adaptive noise | free-q | +0.117 | 0.105 | 3 of 3 | +0.066 | +0.185 (SD 0.053; +0.128 to +0.269) | 5 of 5 |
| C-E, detector, prior [1, 30], adaptive noise | free-q | +0.183 | 0.010 | 3 of 3 | +0.187 | +0.297 (SD 0.092; +0.179 to +0.426) | 5 of 5 |
| RRA, detector, prior [1, 30], adaptive noise | free-q | +0.106 | 0.054 | 3 of 3 | +0.106 | +0.167 (SD 0.084; +0.071 to +0.287) | 5 of 5 |
| **lowest configuration of each column** | free-q | +0.106 | 0.054 | 3 of 3 | +0.066 | +0.167 (SD 0.084; +0.071 to +0.287) | 5 of 5 |

| ours minus ours | A | Ac | E, mean of 5 | E, SD | E, range | ensembles above 0 |
|---|---|---|---|---|---|---|
| free-q - free | -0.002 | -0.002 | -0.044 | 0.015 | -0.063 to -0.026 | 0 of 5 |

### PAPER, every configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 5 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.971 | 0.709 | 0.640 | 4.3 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.928 | 0.676 | 0.609 | 4.0 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.498 | 0.865 | 1.161 | 3.7 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.938 | 0.706 | 0.656 | 4.0 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.897 | 0.661 | 0.590 | 4.0 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.836 | 0.633 | 0.520 | 4.3 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.929 | 0.684 | 0.595 | 4.0 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.978 | 0.702 | 0.636 | 3.3 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.875 | 0.658 | 0.545 | 4.0 |
| B-E, detector, prior [1, 30], adaptive noise * | 0.810 | 0.612 | 0.461 | 3.7 |
| C-E, detector, prior [1, 30], adaptive noise * | 0.876 | 0.607 | 0.501 | 4.0 |
| RRA, detector, prior [1, 30], adaptive noise ** | 0.799 | 0.595 | 0.435 | 4.7 |

### PAPER, by batch since the change, no change point given (RMSE, A / mean of E)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 1.042 / 0.788 | 0.548 / 0.245 | 0.625 / 0.206 | 0.587 / 0.211 | 0.608 / 0.204 |
| ours, free-q (three step sizes) | 1.034 / 0.729 | 0.548 / 0.237 | 0.610 / 0.178 | 0.597 / 0.159 | 0.609 / 0.137 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.858 / 0.966 | 2.173 / 2.549 | 1.216 / 1.123 | 0.710 / 0.571 | 0.632 / 0.796 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.839 / 0.976 | 2.273 / 2.226 | 0.832 / 0.538 | 0.595 / 0.226 | 0.618 / 0.295 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.858 / 0.971 | 2.440 / 2.630 | 3.000 / 2.219 | 2.107 / 1.265 | 0.799 / 0.433 |
| B-E, detector, prior [1, 30], noise 0.05 | 1.122 / 1.012 | 2.084 / 1.295 | 0.748 / 0.281 | 0.582 / 0.226 | 0.632 / 0.336 |
| C-E, detector, prior [1, 30], noise 0.05 | 1.102 / 1.004 | 1.897 / 1.530 | 0.780 / 0.174 | 0.589 / 0.215 | 0.617 / 0.301 |
| RRA, detector, prior [1, 30], noise 0.05 | 1.117 / 1.014 | 1.533 / 1.492 | 0.701 / 0.557 | 0.562 / 0.210 | 0.618 / 0.330 |
| B-E, detector, prior [1, 30], noise 0.10 | 1.032 / 0.716 | 2.017 / 1.158 | 0.904 / 0.222 | 0.654 / 0.154 | 0.635 / 0.269 |
| C-E, detector, prior [1, 30], noise 0.10 | 1.032 / 0.728 | 2.247 / 1.658 | 1.044 / 0.479 | 0.661 / 0.159 | 0.627 / 0.282 |
| RRA, detector, prior [1, 30], noise 0.10 | 1.034 / 0.721 | 1.847 / 1.104 | 0.724 / 0.170 | 0.602 / 0.134 | 0.621 / 0.259 |
| B-E, detector, prior [1, 30], adaptive noise | 0.994 / 0.716 | 1.438 / 1.126 | 0.789 / 0.266 | 0.629 / 0.153 | 0.622 / 0.268 |
| C-E, detector, prior [1, 30], adaptive noise | 0.985 / 0.728 | 1.764 / 1.658 | 1.006 / 0.479 | 0.646 / 0.159 | 0.624 / 0.282 |
| RRA, detector, prior [1, 30], adaptive noise | 0.992 / 0.721 | 1.452 / 1.082 | 0.698 / 0.167 | 0.597 / 0.135 | 0.620 / 0.261 |

### PAPER, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs, E over all its ensembles. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 0.548 under A, 0.245 under E.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 40 | 1.634 | 20 | 2.450 | 40 | 2.542 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | E | 44 | 3.064 | 19 | 2.713 | 37 | 2.176 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 47 | 1.525 | 13 | 3.079 | 40 | 2.693 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | E | 55 | 2.176 | 11 | 2.525 | 35 | 2.238 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 60 | 1.899 | 13 | 4.021 | 27 | 2.629 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | E | 53 | 2.913 | 21 | 3.114 | 25 | 2.134 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 33 | 0.675 | 27 | 2.468 | 40 | 2.535 |
| B-E, detector, prior [1, 30], noise 0.05 | E | 64 | 0.162 | 11 | 2.964 | 25 | 1.993 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 53 | 0.392 | 7 | 3.105 | 40 | 2.682 |
| C-E, detector, prior [1, 30], noise 0.05 | E | 55 | 0.144 | 11 | 2.515 | 35 | 2.207 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 60 | 0.394 | 27 | 2.381 | 13 | 2.485 |
| RRA, detector, prior [1, 30], noise 0.05 | E | 59 | 0.147 | 35 | 2.822 | 7 | 2.066 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 47 | 0.541 | 27 | 2.694 | 27 | 2.833 |
| B-E, detector, prior [1, 30], noise 0.10 | E | 68 | 0.259 | 4 | 2.171 | 28 | 2.155 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 47 | 0.429 | 0 | - | 53 | 3.056 |
| C-E, detector, prior [1, 30], noise 0.10 | E | 48 | 0.155 | 0 | - | 52 | 2.337 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 40 | 0.459 | 40 | 2.322 | 20 | 2.496 |
| RRA, detector, prior [1, 30], noise 0.10 | E | 65 | 0.251 | 32 | 2.102 | 3 | 2.020 |
| B-E, detector, prior [1, 30], adaptive noise | A | 67 | 0.586 | 7 | 2.353 | 27 | 2.469 |
| B-E, detector, prior [1, 30], adaptive noise | E | 67 | 0.240 | 7 | 2.105 | 27 | 2.150 |
| C-E, detector, prior [1, 30], adaptive noise | A | 80 | 0.410 | 0 | - | 20 | 3.857 |
| C-E, detector, prior [1, 30], adaptive noise | E | 48 | 0.155 | 0 | - | 52 | 2.337 |
| RRA, detector, prior [1, 30], adaptive noise | A | 67 | 0.488 | 27 | 2.548 | 7 | 2.060 |
| RRA, detector, prior [1, 30], adaptive noise | E | 68 | 0.251 | 31 | 2.072 | 1 | 2.203 |

### PAPER, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. E: mean (range) over its ensembles. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.695 | 0.695 | +0.000 | 0.013 | +0.000 |
| ours, free | E | 0.379 | 0.378 | +0.001 (-0.000 to +0.002) | 0.013 (0.011 to 0.016) | +0.003 (+0.003 to +0.004) |
| ours, free-q (three step sizes) | A | 0.693 | 0.692 | +0.001 | 0.010 | +0.000 |
| ours, free-q (three step sizes) | E | 0.335 | 0.337 | -0.001 (-0.002 to -0.000) | 0.011 (0.009 to 0.018) | -0.004 (-0.006 to -0.002) |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.60 / 0.61, 0.35 / 0.34, 0.05 / 0.05; E 0.62 / 0.63, 0.35 / 0.35, 0.03 / 0.03.

### PAPER, against the projected target of the emulator (A / mean of E)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator. E: all the ensembles a method has.

| method | RMSE | MAE | early MAE, first visits |
|---|---|---|---|
| ours, free | 0.304 / 0.251 | 0.128 / 0.156 | 0.073 / 0.129 |
| ours, free-q (three step sizes) | 0.314 / 0.202 | 0.121 / 0.112 | 0.052 / 0.105 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.640 / 1.149 | 0.317 / 0.550 | 0.642 / 0.963 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.609 / 0.752 | 0.294 / 0.370 | 0.557 / 0.707 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.161 / 1.220 | 0.474 / 0.519 | 1.144 / 1.246 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.656 / 0.585 | 0.317 / 0.309 | 0.550 / 0.390 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.590 / 0.596 | 0.282 / 0.311 | 0.423 / 0.440 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.520 / 0.671 | 0.255 / 0.334 | 0.309 / 0.498 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.595 / 0.437 | 0.267 / 0.224 | 0.511 / 0.348 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.636 / 0.561 | 0.283 / 0.277 | 0.590 / 0.541 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.545 / 0.430 | 0.252 / 0.219 | 0.458 / 0.338 |
| B-E, detector, prior [1, 30], adaptive noise | 0.461 / 0.437 | 0.213 / 0.227 | 0.321 / 0.356 |
| C-E, detector, prior [1, 30], adaptive noise | 0.501 / 0.561 | 0.211 / 0.277 | 0.322 / 0.541 |
| RRA, detector, prior [1, 30], adaptive noise | 0.435 / 0.420 | 0.200 / 0.214 | 0.273 / 0.315 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |
| E, mean of 5 (range) | 4.65 (3.94 to 5.91) | 10.00 (9.92 to 10.06) | 14.99 (14.90 to 15.10) | 19.95 (19.85 to 20.09) | 24.91 (24.77 to 25.00) | 29.98 (29.90 to 30.00) |

### PAPER, by level

RMSE at a level under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 1.042 / 0.788 | 0.270 / 0.175 | 0.249 / 0.062 | 0.289 / 0.090 | 0.701 / 0.092 | 1.049 / 0.403 |
| ours, free-q (three step sizes) | 1.034 / 0.729 | 0.238 / 0.163 | 0.247 / 0.061 | 0.279 / 0.092 | 0.726 / 0.093 | 1.044 / 0.261 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.858 / 0.966 | 0.495 / 0.340 | 0.270 / 0.686 | 0.764 / 0.345 | 1.389 / 1.125 | 1.408 / 1.977 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.839 / 0.976 | 0.317 / 0.183 | 0.964 / 0.769 | 0.297 / 0.124 | 1.169 / 1.219 | 1.395 / 0.885 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.858 / 0.971 | 0.494 / 0.548 | 0.261 / 0.564 | 0.487 / 0.204 | 1.319 / 1.157 | 3.156 / 2.250 |
| B-E, detector, prior [1, 30], noise 0.05 | 1.122 / 1.012 | 0.928 / 0.350 | 0.603 / 0.500 | 0.592 / 0.263 | 0.913 / 0.234 | 1.202 / 0.739 |
| C-E, detector, prior [1, 30], noise 0.05 | 1.102 / 1.004 | 0.318 / 0.182 | 0.971 / 0.769 | 0.294 / 0.095 | 0.810 / 0.293 | 1.339 / 0.860 |
| RRA, detector, prior [1, 30], noise 0.05 | 1.117 / 1.014 | 0.495 / 0.711 | 0.256 / 0.467 | 0.483 / 0.266 | 0.781 / 0.268 | 1.290 / 0.753 |
| B-E, detector, prior [1, 30], noise 0.10 | 1.032 / 0.716 | 0.454 / 0.181 | 0.915 / 0.474 | 0.460 / 0.385 | 0.824 / 0.245 | 1.424 / 0.575 |
| C-E, detector, prior [1, 30], noise 0.10 | 1.032 / 0.728 | 0.311 / 0.178 | 1.002 / 0.074 | 0.484 / 0.542 | 0.784 / 0.638 | 1.618 / 0.960 |
| RRA, detector, prior [1, 30], noise 0.10 | 1.034 / 0.721 | 0.488 / 0.181 | 0.643 / 0.183 | 0.607 / 0.426 | 0.886 / 0.390 | 1.224 / 0.627 |
| B-E, detector, prior [1, 30], adaptive noise | 0.994 / 0.716 | 0.292 / 0.181 | 0.406 / 0.293 | 0.800 / 0.384 | 0.712 / 0.342 | 1.223 / 0.632 |
| C-E, detector, prior [1, 30], adaptive noise | 0.985 / 0.728 | 0.297 / 0.179 | 0.257 / 0.074 | 0.291 / 0.542 | 0.715 / 0.638 | 1.697 / 0.960 |
| RRA, detector, prior [1, 30], adaptive noise | 0.992 / 0.721 | 0.294 / 0.181 | 0.403 / 0.152 | 0.463 / 0.465 | 0.759 / 0.346 | 1.301 / 0.592 |

Bias (estimate - truth) under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.826 / -0.423 | -0.124 / -0.004 | -0.244 / -0.017 | -0.282 / -0.032 | -0.699 / -0.074 | -1.047 / -0.402 |
| ours, free-q (three step sizes) | -0.762 / -0.383 | -0.090 / +0.010 | -0.243 / -0.015 | -0.278 / -0.041 | -0.726 / -0.088 | -1.043 / -0.243 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | -0.462 / -0.467 | -0.229 / -0.080 | -0.259 / -0.222 | -0.492 / -0.141 | -1.097 / -0.526 | -1.296 / -1.006 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | -0.459 / -0.461 | -0.148 / -0.001 | -0.545 / -0.262 | -0.284 / -0.054 | -0.951 / -0.551 | -1.272 / +0.222 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | -0.463 / -0.472 | -0.233 / -0.174 | -0.252 / -0.183 | -0.365 / -0.089 | -1.035 / -0.538 | -2.430 / -0.775 |
| B-E, detector, prior [1, 30], noise 0.05 | -0.571 / -0.503 | -0.442 / -0.084 | -0.408 / -0.164 | -0.421 / -0.119 | -0.829 / -0.148 | -1.151 / +0.443 |
| C-E, detector, prior [1, 30], noise 0.05 | -0.577 / -0.488 | -0.144 / -0.001 | -0.555 / -0.261 | -0.282 / -0.042 | -0.762 / -0.158 | -1.243 / +0.250 |
| RRA, detector, prior [1, 30], noise 0.05 | -0.589 / -0.504 | -0.235 / -0.253 | -0.246 / -0.151 | -0.366 / -0.109 | -0.746 / -0.150 | -1.209 / +0.407 |
| B-E, detector, prior [1, 30], noise 0.10 | -0.675 / -0.368 | -0.219 / -0.001 | -0.512 / -0.167 | -0.370 / -0.160 | -0.788 / -0.156 | -1.310 / +0.264 |
| C-E, detector, prior [1, 30], noise 0.10 | -0.679 / -0.376 | -0.142 / -0.000 | -0.577 / -0.014 | -0.384 / -0.226 | -0.762 / -0.327 | -1.427 / +0.066 |
| RRA, detector, prior [1, 30], noise 0.10 | -0.682 / -0.372 | -0.237 / +0.000 | -0.415 / -0.058 | -0.411 / -0.155 | -0.810 / -0.182 | -1.174 / +0.205 |
| B-E, detector, prior [1, 30], adaptive noise | -0.697 / -0.368 | -0.137 / -0.002 | -0.318 / -0.101 | -0.530 / -0.160 | -0.710 / -0.201 | -1.174 / +0.232 |
| C-E, detector, prior [1, 30], adaptive noise | -0.684 / -0.376 | -0.139 / -0.001 | -0.248 / -0.014 | -0.282 / -0.226 | -0.715 / -0.327 | -1.466 / +0.066 |
| RRA, detector, prior [1, 30], adaptive noise | -0.694 / -0.372 | -0.139 / -0.001 | -0.311 / -0.046 | -0.363 / -0.171 | -0.742 / -0.173 | -1.214 / +0.231 |

### PAPER, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.71 | 17.3 | 15.0 | -0.0 to 32.5 | 0.05 | 10.19 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.72 | 17.2 | 15.0 | -0.0 to 32.5 | 0.05 | 10.26 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | E | 9.40 | 96.6 | 13.1 | -1.1 to 35.2 | 0.16 | 56.23 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.68 | 17.5 | 15.0 | 0.0 to 32.8 | 0.05 | 10.06 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.69 | 17.0 | 15.0 | 0.0 to 32.6 | 0.05 | 10.07 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | E | 11.73 | 96.5 | 15.8 | -2.3 to 34.4 | 0.17 | 70.18 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 1.27 | 16.4 | 11.7 | -0.0 to 32.9 | 0.05 | 7.56 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.28 | 17.6 | 11.7 | -0.0 to 33.0 | 0.05 | 7.62 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | E | 9.69 | 95.6 | 13.4 | -1.6 to 35.4 | 0.15 | 57.96 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 2.05 | 16.9 | 17.8 | -1.1 to 32.9 | 0.93 | 11.38 |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 2.06 | 17.2 | 17.8 | -1.1 to 32.8 | 0.93 | 11.44 |
| B-E, detector, prior [1, 30], noise 0.05 | E | 12.63 | 97.4 | 17.1 | -1.8 to 34.7 | 0.24 | 75.51 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 1.81 | 16.8 | 16.7 | -0.6 to 33.0 | 0.83 | 10.02 |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 1.85 | 16.7 | 16.7 | -0.6 to 32.6 | 0.83 | 10.25 |
| C-E, detector, prior [1, 30], noise 0.05 | E | 11.83 | 97.5 | 16.3 | -1.7 to 34.4 | 0.22 | 70.77 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 1.92 | 16.4 | 16.7 | -1.1 to 32.7 | 0.93 | 10.60 |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 1.94 | 17.0 | 16.7 | -1.1 to 32.6 | 0.93 | 10.68 |
| RRA, detector, prior [1, 30], noise 0.05 | E | 12.29 | 97.7 | 17.0 | -1.8 to 35.0 | 0.24 | 73.47 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 0.97 | 18.3 | 12.8 | -1.5 to 33.2 | 1.09 | 4.75 |
| B-E, detector, prior [1, 30], noise 0.10 | Ac | 1.13 | 18.3 | 15.6 | -1.5 to 34.0 | 1.10 | 5.65 |
| B-E, detector, prior [1, 30], noise 0.10 | E | 10.59 | 91.3 | 17.1 | -2.0 to 34.9 | 0.09 | 63.43 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 0.85 | 13.2 | 12.8 | -1.3 to 32.3 | 1.07 | 4.01 |
| C-E, detector, prior [1, 30], noise 0.10 | Ac | 1.06 | 14.0 | 16.1 | -1.0 to 32.5 | 1.07 | 5.31 |
| C-E, detector, prior [1, 30], noise 0.10 | E | 9.88 | 90.9 | 16.0 | -1.1 to 34.6 | 0.08 | 59.22 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 1.09 | 19.2 | 13.3 | -1.5 to 32.6 | 1.08 | 5.48 |
| RRA, detector, prior [1, 30], noise 0.10 | Ac | 1.16 | 19.2 | 17.2 | -1.5 to 32.8 | 1.09 | 5.87 |
| RRA, detector, prior [1, 30], noise 0.10 | E | 10.31 | 90.9 | 16.9 | -2.0 to 34.7 | 0.09 | 61.75 |
| B-E, detector, prior [1, 30], adaptive noise | A | 1.13 | 18.6 | 13.9 | -1.5 to 33.0 | 1.17 | 5.63 |
| B-E, detector, prior [1, 30], adaptive noise | Ac | 1.25 | 18.6 | 17.8 | -1.5 to 32.8 | 1.16 | 6.36 |
| B-E, detector, prior [1, 30], adaptive noise | E | 10.44 | 91.3 | 16.9 | -2.0 to 34.9 | 0.09 | 62.55 |
| C-E, detector, prior [1, 30], adaptive noise | A | 0.86 | 13.2 | 12.8 | -1.0 to 32.3 | 1.11 | 4.07 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 1.06 | 13.9 | 15.0 | -1.3 to 32.7 | 1.12 | 5.25 |
| C-E, detector, prior [1, 30], adaptive noise | E | 9.88 | 90.9 | 16.0 | -1.1 to 34.6 | 0.08 | 59.22 |
| RRA, detector, prior [1, 30], adaptive noise | A | 1.10 | 15.2 | 14.4 | -1.5 to 32.7 | 1.17 | 5.44 |
| RRA, detector, prior [1, 30], adaptive noise | Ac | 1.35 | 15.2 | 16.7 | -1.5 to 34.2 | 1.16 | 6.96 |
| RRA, detector, prior [1, 30], adaptive noise | E | 10.43 | 90.9 | 17.0 | -2.0 to 34.6 | 0.09 | 62.47 |

## P20: 20 rows per batch, every level once

### P20, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | 0.624 | 0.624 | 0.363 | 0.108 | 0.202 to 0.479 |
| ours, free-q (three step sizes) | 0.632 | 0.632 | 0.343 | 0.124 | 0.150 to 0.457 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 1.499 | 1.407 | 0.623 | 0.727 to 2.060 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.867 | 0.866 | 0.811 | 0.196 | 0.688 to 1.159 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.443 | 1.443 | 1.327 | 0.114 | 1.124 to 1.390 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.854 | 0.854 | 0.636 | 0.106 | 0.492 to 0.776 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.841 | 0.840 | 0.602 | 0.073 | 0.526 to 0.694 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.859 | 0.859 | 0.631 | 0.095 | 0.553 to 0.782 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.856 | 0.851 | 0.552 | 0.076 | 0.465 to 0.641 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.932 | 0.928 | 0.634 | 0.095 | 0.534 to 0.755 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.755 | 0.747 | 0.523 | 0.052 | 0.458 to 0.571 |
| B-E, detector, prior [1, 30], adaptive noise | 0.879 | 0.872 | 0.580 | 0.129 | 0.421 to 0.769 |
| C-E, detector, prior [1, 30], adaptive noise | 0.931 | 0.928 | 0.620 | 0.080 | 0.544 to 0.736 |
| RRA, detector, prior [1, 30], adaptive noise | 0.734 | 0.728 | 0.558 | 0.095 | 0.477 to 0.716 |

### P20, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: RRA, detector, prior [1, 30], adaptive noise; under Ac: RRA, detector, prior [1, 30], adaptive noise; under E: RRA, detector, prior [1, 30], noise 0.10.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac | E, mean (SD; range) | ensembles above 0 |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.875 | 1.253 | 3 of 3 | +0.875 | +1.045 (SD 0.678; +0.367 to +1.858) | 5 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | +0.243 | 0.057 | 3 of 3 | +0.242 | +0.448 (SD 0.236; +0.248 to +0.827) | 5 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | +0.819 | 0.512 | 3 of 3 | +0.819 | +0.964 (SD 0.199; +0.645 to +1.188) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free | +0.230 | 0.057 | 3 of 3 | +0.230 | +0.273 (SD 0.021; +0.251 to +0.298) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free | +0.216 | 0.020 | 3 of 3 | +0.216 | +0.239 (SD 0.064; +0.177 to +0.329) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free | +0.235 | 0.114 | 3 of 3 | +0.235 | +0.268 (SD 0.057; +0.219 to +0.351) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.10 | free | +0.232 | 0.147 | 3 of 3 | +0.227 | +0.189 (SD 0.070; +0.133 to +0.306) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.10 | free | +0.308 | 0.056 | 3 of 3 | +0.304 | +0.271 (SD 0.064; +0.173 to +0.347) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.10 | free | +0.131 | 0.074 | 3 of 3 | +0.123 | +0.160 (SD 0.081; +0.091 to +0.256) | 5 of 5 |
| B-E, detector, prior [1, 30], adaptive noise | free | +0.254 | 0.115 | 3 of 3 | +0.248 | +0.218 (SD 0.053; +0.155 to +0.290) | 5 of 5 |
| C-E, detector, prior [1, 30], adaptive noise | free | +0.307 | 0.048 | 3 of 3 | +0.303 | +0.257 (SD 0.052; +0.211 to +0.342) | 5 of 5 |
| RRA, detector, prior [1, 30], adaptive noise | free | +0.110 | 0.117 | 3 of 3 | +0.104 | +0.195 (SD 0.085; +0.096 to +0.292) | 5 of 5 |
| **lowest configuration of each column** | free | +0.110 | 0.117 | 3 of 3 | +0.104 | +0.160 (SD 0.081; +0.091 to +0.256) | 5 of 5 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.867 | 1.253 | 3 of 3 | +0.868 | +1.064 (SD 0.683; +0.382 to +1.910) | 5 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.235 | 0.063 | 3 of 3 | +0.235 | +0.468 (SD 0.243; +0.242 to +0.841) | 5 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.812 | 0.513 | 3 of 3 | +0.811 | +0.983 (SD 0.208; +0.667 to +1.240) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.222 | 0.053 | 3 of 3 | +0.222 | +0.293 (SD 0.038; +0.245 to +0.342) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.209 | 0.022 | 3 of 3 | +0.208 | +0.259 (SD 0.082; +0.172 to +0.380) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.228 | 0.113 | 3 of 3 | +0.227 | +0.288 (SD 0.077; +0.213 to +0.402) | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.10 | free-q | +0.225 | 0.141 | 3 of 3 | +0.220 | +0.209 (SD 0.085; +0.148 to +0.357) | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.10 | free-q | +0.300 | 0.060 | 3 of 3 | +0.296 | +0.290 (SD 0.077; +0.189 to +0.398) | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.10 | free-q | +0.123 | 0.070 | 3 of 3 | +0.115 | +0.179 (SD 0.096; +0.090 to +0.308) | 5 of 5 |
| B-E, detector, prior [1, 30], adaptive noise | free-q | +0.247 | 0.119 | 3 of 3 | +0.240 | +0.237 (SD 0.063; +0.171 to +0.312) | 5 of 5 |
| C-E, detector, prior [1, 30], adaptive noise | free-q | +0.299 | 0.051 | 3 of 3 | +0.296 | +0.276 (SD 0.072; +0.205 to +0.393) | 5 of 5 |
| RRA, detector, prior [1, 30], adaptive noise | free-q | +0.103 | 0.111 | 3 of 3 | +0.096 | +0.215 (SD 0.103; +0.090 to +0.344) | 5 of 5 |
| **lowest configuration of each column** | free-q | +0.103 | 0.111 | 3 of 3 | +0.096 | +0.179 (SD 0.096; +0.090 to +0.308) | 5 of 5 |

| ours minus ours | A | Ac | E, mean of 5 | E, SD | E, range | ensembles above 0 |
|---|---|---|---|---|---|---|
| free-q - free | +0.008 | +0.008 | -0.020 | 0.021 | -0.052 to +0.006 | 1 of 5 |

### P20, every configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 5 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.499 | 0.911 | 1.125 | 5.7 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.867 | 0.645 | 0.542 | 3.3 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.443 | 0.827 | 1.119 | 3.0 |
| B-E, detector, prior [1, 30], noise 0.05 * | 0.854 | 0.639 | 0.553 | 4.3 |
| C-E, detector, prior [1, 30], noise 0.05 * | 0.841 | 0.632 | 0.519 | 3.7 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.859 | 0.641 | 0.552 | 3.3 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.856 | 0.641 | 0.536 | 4.7 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.932 | 0.665 | 0.598 | 3.3 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.755 | 0.591 | 0.439 | 4.7 |
| B-E, detector, prior [1, 30], adaptive noise | 0.879 | 0.657 | 0.526 | 3.3 |
| C-E, detector, prior [1, 30], adaptive noise | 0.931 | 0.671 | 0.590 | 2.7 |
| RRA, detector, prior [1, 30], adaptive noise ** | 0.734 | 0.578 | 0.367 | 5.0 |

### P20, by batch since the change, no change point given (RMSE, A / mean of E)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 0.697 / 0.741 | 0.671 / 0.227 | 0.627 / 0.206 | 0.547 / 0.203 | 0.605 / 0.204 |
| ours, free-q (three step sizes) | 0.701 / 0.757 | 0.672 / 0.232 | 0.640 / 0.172 | 0.587 / 0.153 | 0.609 / 0.129 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.908 / 0.796 | 2.714 / 2.913 | 1.475 / 1.224 | 0.966 / 0.665 | 1.386 / 1.143 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.896 / 0.790 | 1.957 / 2.063 | 0.716 / 0.585 | 0.538 / 0.312 | 0.629 / 0.425 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.913 / 0.800 | 1.916 / 2.623 | 2.934 / 2.397 | 2.124 / 1.545 | 0.791 / 0.480 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.908 / 0.799 | 1.885 / 1.583 | 0.645 / 0.182 | 0.513 / 0.225 | 0.635 / 0.325 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.902 / 0.796 | 1.826 / 1.421 | 0.691 / 0.184 | 0.533 / 0.232 | 0.626 / 0.321 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.909 / 0.804 | 1.932 / 1.572 | 0.617 / 0.188 | 0.508 / 0.213 | 0.626 / 0.319 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.790 / 0.722 | 1.912 / 1.306 | 0.768 / 0.282 | 0.590 / 0.155 | 0.633 / 0.265 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.807 / 0.714 | 2.240 / 1.690 | 0.984 / 0.439 | 0.629 / 0.142 | 0.624 / 0.279 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.794 / 0.726 | 1.440 / 1.143 | 0.642 / 0.174 | 0.567 / 0.135 | 0.620 / 0.251 |
| B-E, detector, prior [1, 30], adaptive noise | 0.797 / 0.722 | 1.971 / 1.454 | 0.865 / 0.273 | 0.606 / 0.156 | 0.636 / 0.262 |
| C-E, detector, prior [1, 30], adaptive noise | 0.801 / 0.714 | 2.257 / 1.610 | 0.954 / 0.448 | 0.622 / 0.147 | 0.617 / 0.289 |
| RRA, detector, prior [1, 30], adaptive noise | 0.797 / 0.726 | 1.288 / 1.339 | 0.627 / 0.174 | 0.552 / 0.134 | 0.616 / 0.247 |

### P20, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs, E over all its ensembles. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 0.671 under A, 0.227 under E.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 60 | 3.290 | 13 | 2.171 | 27 | 2.439 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | E | 51 | 3.812 | 13 | 2.538 | 36 | 2.179 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 40 | 0.312 | 0 | - | 60 | 2.518 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | E | 56 | 2.152 | 0 | - | 44 | 2.232 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 40 | 0.325 | 20 | 2.404 | 40 | 2.531 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | E | 55 | 3.153 | 21 | 2.288 | 24 | 2.451 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 47 | 0.596 | 33 | 2.596 | 20 | 2.447 |
| B-E, detector, prior [1, 30], noise 0.05 | E | 48 | 0.157 | 13 | 2.682 | 39 | 2.155 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 47 | 0.377 | 0 | - | 53 | 2.478 |
| C-E, detector, prior [1, 30], noise 0.05 | E | 57 | 0.124 | 0 | - | 43 | 2.272 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 40 | 0.446 | 27 | 2.665 | 33 | 2.393 |
| RRA, detector, prior [1, 30], noise 0.05 | E | 52 | 0.161 | 35 | 2.118 | 13 | 2.976 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 53 | 0.755 | 20 | 2.765 | 27 | 2.810 |
| B-E, detector, prior [1, 30], noise 0.10 | E | 60 | 0.246 | 12 | 2.187 | 28 | 2.186 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 47 | 0.460 | 0 | - | 53 | 3.045 |
| C-E, detector, prior [1, 30], noise 0.10 | E | 55 | 0.137 | 0 | - | 45 | 2.542 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 73 | 0.771 | 20 | 2.311 | 7 | 3.199 |
| RRA, detector, prior [1, 30], noise 0.10 | E | 63 | 0.262 | 32 | 1.982 | 5 | 2.446 |
| B-E, detector, prior [1, 30], adaptive noise | A | 47 | 0.628 | 13 | 2.187 | 40 | 2.838 |
| B-E, detector, prior [1, 30], adaptive noise | E | 60 | 0.239 | 16 | 2.860 | 24 | 2.211 |
| C-E, detector, prior [1, 30], adaptive noise | A | 40 | 0.440 | 0 | - | 60 | 2.899 |
| C-E, detector, prior [1, 30], adaptive noise | E | 55 | 0.106 | 0 | - | 45 | 2.421 |
| RRA, detector, prior [1, 30], adaptive noise | A | 73 | 0.654 | 27 | 2.466 | 0 | - |
| RRA, detector, prior [1, 30], adaptive noise | E | 59 | 0.268 | 36 | 2.278 | 5 | 2.389 |

### P20, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. E: mean (range) over its ensembles. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.624 | 0.625 | -0.001 | 0.016 | +0.002 |
| ours, free | E | 0.363 | 0.363 | -0.000 (-0.002 to +0.002) | 0.012 (0.011 to 0.013) | -0.007 (-0.009 to -0.005) |
| ours, free-q (three step sizes) | A | 0.632 | 0.629 | +0.003 | 0.012 | +0.003 |
| ours, free-q (three step sizes) | E | 0.343 | 0.344 | -0.001 (-0.002 to +0.001) | 0.010 (0.009 to 0.011) | -0.003 (-0.004 to -0.002) |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.67 / 0.67, 0.29 / 0.29, 0.03 / 0.04; E 0.88 / 0.89, 0.10 / 0.09, 0.02 / 0.02.

### P20, against the projected target of the emulator (A / mean of E)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator. E: all the ensembles a method has.

| method | RMSE | MAE | early MAE, first visits |
|---|---|---|---|
| ours, free | 0.233 / 0.212 | 0.137 / 0.138 | 0.092 / 0.126 |
| ours, free-q (three step sizes) | 0.223 / 0.158 | 0.119 / 0.092 | 0.085 / 0.110 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 1.125 / 1.349 | 0.544 / 0.625 | 0.749 / 1.065 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.542 / 0.739 | 0.284 / 0.343 | 0.459 / 0.656 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 1.119 / 1.278 | 0.457 / 0.510 | 1.034 / 1.316 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.553 / 0.569 | 0.280 / 0.287 | 0.440 / 0.492 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.519 / 0.526 | 0.274 / 0.266 | 0.412 / 0.414 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.552 / 0.557 | 0.292 / 0.278 | 0.478 / 0.459 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.536 / 0.455 | 0.257 / 0.228 | 0.474 / 0.409 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.598 / 0.558 | 0.286 / 0.260 | 0.576 / 0.516 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.439 / 0.414 | 0.210 / 0.208 | 0.294 / 0.346 |
| B-E, detector, prior [1, 30], adaptive noise | 0.526 / 0.496 | 0.265 / 0.231 | 0.505 / 0.428 |
| C-E, detector, prior [1, 30], adaptive noise | 0.590 / 0.541 | 0.285 / 0.257 | 0.596 / 0.494 |
| RRA, detector, prior [1, 30], adaptive noise | 0.367 / 0.461 | 0.191 / 0.217 | 0.244 / 0.388 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |
| E, mean of 5 (range) | 4.65 (3.94 to 5.91) | 10.00 (9.92 to 10.06) | 14.99 (14.90 to 15.10) | 19.95 (19.85 to 20.09) | 24.91 (24.77 to 25.00) | 29.98 (29.89 to 30.00) |

### P20, by level

RMSE at a level under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 0.697 / 0.741 | 0.307 / 0.174 | 0.270 / 0.069 | 0.298 / 0.087 | 0.699 / 0.096 | 1.050 / 0.393 |
| ours, free-q (three step sizes) | 0.701 / 0.757 | 0.274 / 0.146 | 0.268 / 0.063 | 0.302 / 0.087 | 0.694 / 0.088 | 1.085 / 0.256 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.908 / 0.796 | 0.498 / 0.441 | 0.432 / 0.485 | 0.303 / 0.305 | 1.108 / 1.057 | 3.080 / 2.737 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.896 / 0.790 | 0.343 / 0.180 | 0.816 / 0.545 | 0.300 / 0.120 | 0.994 / 0.970 | 1.352 / 1.192 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.913 / 0.800 | 0.335 / 0.334 | 0.626 / 0.465 | 0.409 / 0.329 | 1.049 / 1.133 | 3.052 / 2.644 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.908 / 0.799 | 0.557 / 0.535 | 0.836 / 0.431 | 0.458 / 0.419 | 0.815 / 0.358 | 1.233 / 0.759 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.902 / 0.796 | 0.348 / 0.181 | 0.809 / 0.653 | 0.301 / 0.117 | 0.880 / 0.308 | 1.327 / 0.873 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.909 / 0.804 | 0.465 / 0.459 | 0.620 / 0.526 | 0.702 / 0.337 | 0.814 / 0.293 | 1.305 / 0.750 |
| B-E, detector, prior [1, 30], noise 0.10 | 0.790 / 0.722 | 0.338 / 0.203 | 0.880 / 0.362 | 0.622 / 0.401 | 0.904 / 0.451 | 1.237 / 0.621 |
| C-E, detector, prior [1, 30], noise 0.10 | 0.807 / 0.714 | 0.326 / 0.177 | 0.701 / 0.346 | 0.744 / 0.509 | 0.693 / 0.275 | 1.685 / 1.011 |
| RRA, detector, prior [1, 30], noise 0.10 | 0.794 / 0.726 | 0.335 / 0.204 | 0.539 / 0.262 | 0.781 / 0.467 | 0.709 / 0.383 | 1.071 / 0.563 |
| B-E, detector, prior [1, 30], adaptive noise | 0.797 / 0.722 | 0.326 / 0.339 | 0.630 / 0.412 | 0.637 / 0.398 | 1.003 / 0.338 | 1.364 / 0.676 |
| C-E, detector, prior [1, 30], adaptive noise | 0.801 / 0.714 | 0.326 / 0.176 | 0.678 / 0.174 | 0.766 / 0.475 | 0.870 / 0.368 | 1.565 / 1.027 |
| RRA, detector, prior [1, 30], adaptive noise | 0.797 / 0.726 | 0.326 / 0.322 | 0.281 / 0.256 | 0.544 / 0.492 | 0.808 / 0.421 | 1.190 / 0.556 |

Bias (estimate - truth) under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.527 / -0.402 | -0.080 / -0.010 | -0.254 / -0.018 | -0.291 / -0.032 | -0.697 / -0.076 | -1.045 / -0.392 |
| ours, free-q (three step sizes) | -0.528 / -0.409 | -0.073 / +0.006 | -0.258 / -0.019 | -0.300 / -0.044 | -0.694 / -0.071 | -1.082 / -0.239 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | -0.498 / -0.333 | -0.154 / -0.120 | -0.330 / -0.156 | -0.291 / -0.131 | -0.923 / -0.507 | -2.881 / -1.835 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | -0.488 / -0.328 | -0.092 / -0.011 | -0.496 / -0.180 | -0.290 / -0.054 | -0.876 / -0.447 | -1.236 / -0.035 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | -0.501 / -0.342 | -0.089 / -0.079 | -0.412 / -0.156 | -0.338 / -0.132 | -0.912 / -0.541 | -2.321 / -1.029 |
| B-E, detector, prior [1, 30], noise 0.05 | -0.495 / -0.331 | -0.185 / -0.163 | -0.487 / -0.135 | -0.360 / -0.169 | -0.768 / -0.197 | -1.164 / +0.377 |
| C-E, detector, prior [1, 30], noise 0.05 | -0.489 / -0.333 | -0.094 / -0.009 | -0.494 / -0.222 | -0.291 / -0.053 | -0.805 / -0.160 | -1.221 / +0.295 |
| RRA, detector, prior [1, 30], noise 0.05 | -0.499 / -0.341 | -0.146 / -0.129 | -0.415 / -0.175 | -0.450 / -0.131 | -0.765 / -0.162 | -1.192 / +0.345 |
| B-E, detector, prior [1, 30], noise 0.10 | -0.523 / -0.397 | -0.098 / -0.023 | -0.493 / -0.119 | -0.445 / -0.172 | -0.824 / -0.246 | -1.179 / +0.234 |
| C-E, detector, prior [1, 30], noise 0.10 | -0.541 / -0.390 | -0.090 / -0.018 | -0.444 / -0.117 | -0.495 / -0.214 | -0.690 / -0.162 | -1.445 / +0.029 |
| RRA, detector, prior [1, 30], noise 0.10 | -0.527 / -0.405 | -0.096 / -0.020 | -0.372 / -0.086 | -0.491 / -0.171 | -0.707 / -0.186 | -1.067 / +0.225 |
| B-E, detector, prior [1, 30], adaptive noise | -0.577 / -0.397 | -0.084 / -0.073 | -0.415 / -0.135 | -0.454 / -0.163 | -0.884 / -0.196 | -1.268 / +0.199 |
| C-E, detector, prior [1, 30], adaptive noise | -0.577 / -0.390 | -0.091 / -0.020 | -0.431 / -0.052 | -0.504 / -0.205 | -0.794 / -0.205 | -1.370 / +0.042 |
| RRA, detector, prior [1, 30], adaptive noise | -0.581 / -0.405 | -0.095 / -0.064 | -0.262 / -0.084 | -0.396 / -0.183 | -0.761 / -0.199 | -1.129 / +0.219 |

### P20, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.22 | 18.4 | 11.1 | -0.2 to 32.4 | 0.10 | 7.20 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.26 | 19.1 | 11.1 | -0.2 to 32.4 | 0.10 | 7.44 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | E | 7.70 | 97.5 | 11.0 | -0.5 to 34.6 | 0.06 | 46.12 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 1.81 | 18.5 | 15.6 | 0.1 to 32.7 | 0.10 | 10.74 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.82 | 18.9 | 15.6 | 0.1 to 32.9 | 0.09 | 10.80 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | E | 11.23 | 97.2 | 14.7 | -0.2 to 34.4 | 0.03 | 67.37 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 1.34 | 16.1 | 12.2 | -0.8 to 32.7 | 0.14 | 7.91 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 1.33 | 15.5 | 12.2 | -0.8 to 33.0 | 0.14 | 7.82 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | E | 9.02 | 95.3 | 12.9 | -0.5 to 34.6 | 0.05 | 54.08 |
| B-E, detector, prior [1, 30], noise 0.05 | A | 1.89 | 18.9 | 16.1 | -0.5 to 32.6 | 0.09 | 11.27 |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 1.91 | 20.0 | 16.1 | -0.5 to 32.8 | 0.09 | 11.39 |
| B-E, detector, prior [1, 30], noise 0.05 | E | 12.30 | 97.9 | 16.1 | -1.4 to 36.1 | 0.05 | 73.73 |
| C-E, detector, prior [1, 30], noise 0.05 | A | 1.84 | 18.8 | 15.6 | -0.5 to 33.3 | 0.10 | 10.94 |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 1.86 | 19.9 | 15.6 | -0.5 to 33.3 | 0.10 | 11.06 |
| C-E, detector, prior [1, 30], noise 0.05 | E | 11.97 | 97.1 | 15.4 | -0.5 to 34.4 | 0.05 | 71.79 |
| RRA, detector, prior [1, 30], noise 0.05 | A | 1.94 | 20.4 | 16.1 | -0.5 to 32.9 | 0.12 | 11.53 |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 1.95 | 20.3 | 16.1 | -0.5 to 32.9 | 0.12 | 11.59 |
| RRA, detector, prior [1, 30], noise 0.05 | E | 11.90 | 96.7 | 16.3 | -1.1 to 35.2 | 0.05 | 71.32 |
| B-E, detector, prior [1, 30], noise 0.10 | A | 0.75 | 13.7 | 10.6 | -2.2 to 32.9 | 0.03 | 4.50 |
| B-E, detector, prior [1, 30], noise 0.10 | Ac | 1.05 | 14.5 | 16.1 | -2.2 to 32.9 | 0.03 | 6.26 |
| B-E, detector, prior [1, 30], noise 0.10 | E | 10.51 | 91.5 | 16.9 | -1.2 to 34.9 | 0.08 | 63.00 |
| C-E, detector, prior [1, 30], noise 0.10 | A | 0.75 | 14.4 | 10.6 | -0.3 to 33.1 | 0.03 | 4.46 |
| C-E, detector, prior [1, 30], noise 0.10 | Ac | 0.93 | 15.1 | 13.9 | -0.3 to 33.1 | 0.03 | 5.54 |
| C-E, detector, prior [1, 30], noise 0.10 | E | 9.78 | 91.3 | 15.6 | -0.5 to 34.6 | 0.07 | 58.60 |
| RRA, detector, prior [1, 30], noise 0.10 | A | 0.97 | 15.7 | 11.7 | -2.2 to 33.0 | 0.03 | 5.77 |
| RRA, detector, prior [1, 30], noise 0.10 | Ac | 1.23 | 16.5 | 16.7 | -2.2 to 33.0 | 0.03 | 7.34 |
| RRA, detector, prior [1, 30], noise 0.10 | E | 10.41 | 92.9 | 16.8 | -1.5 to 34.6 | 0.08 | 62.37 |
| B-E, detector, prior [1, 30], adaptive noise | A | 0.83 | 14.7 | 12.2 | -1.9 to 32.7 | 0.19 | 4.80 |
| B-E, detector, prior [1, 30], adaptive noise | Ac | 1.05 | 15.4 | 15.0 | -1.9 to 33.4 | 0.19 | 6.13 |
| B-E, detector, prior [1, 30], adaptive noise | E | 10.36 | 91.5 | 16.7 | -1.2 to 34.8 | 0.08 | 62.09 |
| C-E, detector, prior [1, 30], adaptive noise | A | 0.81 | 14.2 | 11.1 | -0.2 to 32.5 | 0.11 | 4.72 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 0.98 | 14.1 | 15.0 | -0.2 to 32.8 | 0.11 | 5.75 |
| C-E, detector, prior [1, 30], adaptive noise | E | 9.76 | 91.3 | 15.6 | -0.5 to 34.6 | 0.07 | 58.47 |
| RRA, detector, prior [1, 30], adaptive noise | A | 0.81 | 15.1 | 10.6 | -1.9 to 32.7 | 0.07 | 4.79 |
| RRA, detector, prior [1, 30], adaptive noise | Ac | 1.03 | 15.1 | 15.6 | -1.9 to 33.4 | 0.07 | 6.11 |
| RRA, detector, prior [1, 30], adaptive noise | E | 10.36 | 89.8 | 16.8 | -1.5 to 34.6 | 0.08 | 62.09 |

## R4: 4 rows per batch, levels come back

### R4, no change point given: RMSE inside one emulator (minutes; read down a column)

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | 0.752 | 0.752 | 0.526 | 0.068 | 0.436 to 0.608 |
| ours, free-q (three step sizes) | 0.734 | 0.734 | 0.457 | 0.078 | 0.351 to 0.546 |
| C-E, detector, prior [1, 30], adaptive noise | 1.249 | 1.236 | 0.428 | 0.074 | 0.326 to 0.506 |

### R4, no change point given: theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by stream and particle seed. Lowest under A: C-E, detector, prior [1, 30], adaptive noise; under Ac: C-E, detector, prior [1, 30], adaptive noise; under E: C-E, detector, prior [1, 30], adaptive noise. The published detector is outside its design on this stream, so nothing but the lowest is set against ours.

| configuration | minus | A | A: two standard errors | A: runs on that side | Ac | E, mean (SD; range) | ensembles above 0 |
|---|---|---|---|---|---|---|---|
| **lowest configuration of each column** | free | +0.497 | 0.995 | 2 of 3 | +0.485 | -0.098 (SD 0.010; -0.110 to -0.085) | 0 of 5 |
| **lowest configuration of each column** | free-q | +0.515 | 1.014 | 3 of 3 | +0.503 | -0.029 (SD 0.011; -0.040 to -0.013) | 0 of 5 |

| ours minus ours | A | Ac | E, mean of 5 | E, SD | E, range | ensembles above 0 |
|---|---|---|---|---|---|---|
| free-q - free | -0.018 | -0.018 | -0.069 | 0.012 | -0.085 to -0.056 | 0 of 5 |

### R4, the lowest configuration with its own detector, under A

Alarms that renew theta, per run after the first batch; there are 23 true changes. * the lowest of the method, ** the lowest of all.

| configuration | RMSE | MAE | RMSE against the projected target | alarms per run |
|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise ** | 1.249 | 0.722 | 0.960 | 25.0 |

### R4, by batch since the change, no change point given (RMSE, A / mean of E)

Start: the stream's first segment, before any change.

| method | start | first | second | third | fourth and later |
|---|---|---|---|---|---|
| ours, free | 0.725 / 0.312 | 1.190 / 0.914 | 0.737 / 0.571 | 0.682 / 0.518 | 0.692 / 0.457 |
| ours, free-q (three step sizes) | 0.754 / 0.306 | 1.118 / 0.820 | 0.723 / 0.524 | 0.715 / 0.477 | 0.675 / 0.378 |
| C-E, detector, prior [1, 30], adaptive noise | 0.761 / 0.289 | 2.275 / 0.688 | 1.838 / 0.484 | 1.441 / 0.424 | 0.906 / 0.378 |

### R4, the change batch: did the method restart theta in it, later in the segment, or never?

Share of the true changes (%) and RMSE of the change batch in each case, pooled over the runs, E over all its ensembles. A renewal of the discrepancy alone is no restart of theta. For comparison, RMSE of the change batch of free: 1.190 under A, 0.914 under E.

| configuration | emulator | at once, % | at once, RMSE | later, % | later, RMSE | never, % | never, RMSE |
|---|---|---|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise | A | 91 | 1.132 | 1 | 9.943 | 7 | 9.189 |
| C-E, detector, prior [1, 30], adaptive noise | E | 100 | 0.687 | 0 | - | 0 | 2.147 |

### R4, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. E: mean (range) over its ensembles. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.752 | 0.753 | -0.001 | 0.028 | -0.002 |
| ours, free | E | 0.526 | 0.525 | +0.001 (-0.003 to +0.004) | 0.025 (0.023 to 0.030) | -0.003 (-0.007 to +0.001) |
| ours, free-q (three step sizes) | A | 0.734 | 0.728 | +0.006 | 0.048 | -0.003 |
| ours, free-q (three step sizes) | E | 0.457 | 0.457 | +0.000 (-0.002 to +0.002) | 0.021 (0.018 to 0.023) | +0.000 (-0.001 to +0.002) |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.55 / 0.56, 0.44 / 0.43, 0.01 / 0.01; E 0.94 / 0.94, 0.06 / 0.06, 0.01 / 0.01.

### R4, against the projected target of the emulator (A / mean of E)

Projected target: the theta in [1, 30] min that minimises the squared error of the emulator over all 200 rows of a level, its own responses included. A second yardstick, estimated from labelled rows: the difference to the error above is no share of the error that belongs to the emulator. E: all the ensembles a method has.

| method | RMSE | MAE | early MAE, first visits | early MAE, revisits |
|---|---|---|---|---|
| ours, free | 0.446 / 0.474 | 0.256 / 0.287 | 0.383 / 0.451 | 0.356 / 0.384 |
| ours, free-q (three step sizes) | 0.416 / 0.396 | 0.230 / 0.224 | 0.372 / 0.401 | 0.328 / 0.346 |
| C-E, detector, prior [1, 30], adaptive noise | 0.960 / 0.367 | 0.384 / 0.216 | 1.308 / 0.318 | 0.560 / 0.310 |

| projected target of | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| A, Ac | 4.45 | 9.90 | 14.74 | 19.71 | 24.29 | 28.95 |
| E, mean of 5 (range) | 4.65 (3.94 to 5.91) | 10.00 (9.92 to 10.06) | 14.99 (14.90 to 15.10) | 19.95 (19.85 to 20.09) | 24.91 (24.77 to 25.00) | 29.98 (29.89 to 30.00) |

### R4, by level

RMSE at a level under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | 0.976 / 0.880 | 0.481 / 0.288 | 0.307 / 0.086 | 0.296 / 0.108 | 0.692 / 0.309 | 1.236 / 0.798 |
| ours, free-q (three step sizes) | 0.974 / 0.856 | 0.430 / 0.216 | 0.293 / 0.078 | 0.302 / 0.095 | 0.695 / 0.241 | 1.187 / 0.599 |
| C-E, detector, prior [1, 30], adaptive noise | 1.016 / 0.866 | 0.550 / 0.317 | 0.428 / 0.108 | 0.810 / 0.096 | 0.724 / 0.113 | 2.442 / 0.435 |

Bias (estimate - truth) under A / mean of E.

| method | 5 min | 10 min | 15 min | 20 min | 25 min | 30 min |
|---|---|---|---|---|---|---|
| ours, free | -0.492 / -0.610 | +0.020 / +0.009 | -0.258 / -0.017 | -0.254 / +0.002 | -0.630 / -0.007 | -1.207 / -0.750 |
| ours, free-q (three step sizes) | -0.520 / -0.554 | +0.002 / +0.023 | -0.252 / -0.017 | -0.267 / -0.013 | -0.659 / -0.041 | -1.171 / -0.528 |
| C-E, detector, prior [1, 30], adaptive noise | -0.468 / -0.586 | +0.035 / +0.017 | -0.301 / -0.021 | -0.381 / -0.006 | -0.616 / -0.057 | -1.727 / -0.037 |

### R4, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| C-E, detector, prior [1, 30], adaptive noise | A | 1.02 | 17.1 | 17.5 | -2.0 to 32.6 | 1.13 | 5.00 |
| C-E, detector, prior [1, 30], adaptive noise | Ac | 1.49 | 19.7 | 18.5 | -2.0 to 33.7 | 1.16 | 7.76 |
| C-E, detector, prior [1, 30], adaptive noise | E | 7.98 | 76.4 | 19.0 | -3.0 to 34.6 | 0.66 | 47.24 |

## MODE0: the paper's drifting mode, 20 rows per batch, original order: one physical stream

Theta moves with every row; the truth of a batch is the mean theta of its rows, as in the paper's runner. It has no segments and no visits, and enters no verdict.

- MODE0, emulator A: ours, free 0.879, free-q 0.769. The paper's methods as published: B-E 0.798, C-E 0.816, RRA 0.783, with prior [1, 30]: B-E 0.795, C-E 0.808, RRA 0.785. Table 1 of the paper, Drifting: B-E 0.800, C-E 0.809, RRA 0.788.
- MODE0, E, mean of the 5 ensembles: ours, free 0.746, free-q 0.595. The paper's methods as published: B-E 0.688, C-E 0.714, RRA 0.670, with prior [1, 30]: B-E 0.680, C-E 0.711, RRA 0.687.

**MODE0, RMSE**

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | 0.879 | 0.879 | 0.746 | 0.162 | 0.640 to 1.024 |
| ours, free-q (three step sizes) | 0.769 | 0.769 | 0.595 | 0.118 | 0.466 to 0.781 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.798 | 0.798 | 0.688 | 0.180 | 0.497 to 0.983 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.816 | 0.816 | 0.714 | 0.171 | 0.526 to 0.991 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.783 | 0.783 | 0.670 | 0.181 | 0.479 to 0.968 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.795 | 0.795 | 0.680 | 0.167 | 0.511 to 0.958 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.808 | 0.808 | 0.711 | 0.167 | 0.524 to 0.982 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.785 | 0.785 | 0.687 | 0.181 | 0.483 to 0.974 |

**MODE0, MAE**

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | 0.713 | 0.713 | 0.544 | 0.090 | 0.492 to 0.701 |
| ours, free-q (three step sizes) | 0.578 | 0.578 | 0.385 | 0.054 | 0.326 to 0.467 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | 0.593 | 0.593 | 0.436 | 0.091 | 0.337 to 0.583 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | 0.606 | 0.606 | 0.470 | 0.087 | 0.369 to 0.606 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | 0.569 | 0.569 | 0.420 | 0.088 | 0.326 to 0.561 |
| B-E, detector, prior [1, 30], noise 0.05 | 0.586 | 0.586 | 0.427 | 0.078 | 0.349 to 0.557 |
| C-E, detector, prior [1, 30], noise 0.05 | 0.594 | 0.594 | 0.465 | 0.084 | 0.363 to 0.595 |
| RRA, detector, prior [1, 30], noise 0.05 | 0.573 | 0.573 | 0.427 | 0.091 | 0.323 to 0.573 |

**MODE0, bias (estimate - truth)**

| method | A | Ac | E, mean of 5 | E, SD | E, range |
|---|---|---|---|---|---|
| ours, free | +0.009 | +0.009 | +0.129 | 0.163 | +0.002 to +0.375 |
| ours, free-q (three step sizes) | +0.014 | +0.014 | +0.088 | 0.120 | -0.030 to +0.254 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | +0.116 | +0.116 | +0.145 | 0.151 | +0.033 to +0.387 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | +0.119 | +0.119 | +0.179 | 0.133 | +0.060 to +0.392 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | +0.104 | +0.104 | +0.174 | 0.136 | +0.061 to +0.389 |
| B-E, detector, prior [1, 30], noise 0.05 | +0.107 | +0.107 | +0.144 | 0.133 | +0.039 to +0.348 |
| C-E, detector, prior [1, 30], noise 0.05 | +0.128 | +0.128 | +0.171 | 0.122 | +0.066 to +0.360 |
| RRA, detector, prior [1, 30], noise 0.05 | +0.100 | +0.100 | +0.163 | 0.146 | +0.037 to +0.371 |

### MODE0, theirs minus ours (RMSE; above 0: ours has the smaller error)

Paired by particle seed.

| configuration | minus | A | Ac | E, mean of 5 | E, SD | E, range | ensembles above 0 |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | free | -0.081 | -0.081 | -0.058 | 0.056 | -0.150 to -0.010 | 0 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free | -0.063 | -0.063 | -0.032 | 0.055 | -0.121 to +0.015 | 2 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free | -0.096 | -0.096 | -0.076 | 0.056 | -0.168 to -0.028 | 0 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free | -0.084 | -0.084 | -0.066 | 0.047 | -0.137 to -0.018 | 0 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free | -0.071 | -0.071 | -0.035 | 0.057 | -0.123 to +0.024 | 2 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free | -0.094 | -0.094 | -0.058 | 0.077 | -0.164 to +0.040 | 1 of 5 |
| B-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.029 | +0.029 | +0.093 | 0.065 | +0.031 to +0.203 | 5 of 5 |
| C-E, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.047 | +0.047 | +0.119 | 0.056 | +0.060 to +0.210 | 5 of 5 |
| RRA, as published: detector, prior [3, 21], noise 0.05 | free-q | +0.014 | +0.014 | +0.075 | 0.066 | +0.013 to +0.188 | 5 of 5 |
| B-E, detector, prior [1, 30], noise 0.05 | free-q | +0.025 | +0.025 | +0.085 | 0.054 | +0.045 to +0.177 | 5 of 5 |
| C-E, detector, prior [1, 30], noise 0.05 | free-q | +0.039 | +0.039 | +0.116 | 0.054 | +0.058 to +0.201 | 5 of 5 |
| RRA, detector, prior [1, 30], noise 0.05 | free-q | +0.016 | +0.016 | +0.093 | 0.069 | +0.017 to +0.193 | 5 of 5 |
| free-q - free | ours | -0.110 | -0.110 | -0.151 | 0.064 | -0.243 to -0.081 | 0 of 5 |

### MODE0, numerical reference: our particle filter against the grid

The same model, segments, emulator and noise. RMSE of both and their difference (limit 0.02 min, mean over the runs), the root mean square distance of the two trajectories, and the difference of the RMSE of the first batch after a change. E: mean (range) over its ensembles. The grid is one-dimensional and no arm of the study.

| ours | emulator | particles | grid | difference | distance of the trajectories | first batch after a change: difference |
|---|---|---|---|---|---|---|
| ours, free | A | 0.879 | 0.872 | +0.008 | 0.054 | - |
| ours, free | E | 0.746 | 0.745 | +0.001 (-0.005 to +0.004) | 0.059 (0.048 to 0.079) | - |
| ours, free-q (three step sizes) | A | 0.769 | 0.769 | +0.000 | 0.028 | - |
| ours, free-q (three step sizes) | E | 0.595 | 0.592 | +0.003 (+0.001 to +0.006) | 0.030 (0.025 to 0.033) | - |

Mean weight of the three step sizes in free-q (0.05, 0.4833, 2.0 min per batch), particles / grid: A 0.01 / 0.01, 0.01 / 0.01, 0.99 / 0.99; E 0.01 / 0.01, 0.01 / 0.01, 0.99 / 0.99.

### MODE0, posterior mass outside [1, 30] min (%)

After every batch; there A extrapolates, Ac and E answer as at the nearer end. E: all runs of its ensembles together. Ours: none by construction.

| method | emulator | mean | worst batch | batches above 1 % | particles, min | mean at 5 min | mean at 30 min |
|---|---|---|---|---|---|---|---|
| B-E, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.2 | 0.0 | -0.2 to 23.1 | - | - |
| B-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | -0.2 to 23.1 | - | - |
| B-E, as published: detector, prior [3, 21], noise 0.05 | E | 0.04 | 8.0 | 1.0 | -2.0 to 23.9 | - | - |
| C-E, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.2 | 0.0 | 0.6 to 22.6 | - | - |
| C-E, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | 0.6 to 22.6 | - | - |
| C-E, as published: detector, prior [3, 21], noise 0.05 | E | 0.04 | 8.5 | 1.1 | -1.0 to 23.2 | - | - |
| RRA, as published: detector, prior [3, 21], noise 0.05 | A | 0.00 | 0.2 | 0.0 | 0.4 to 23.2 | - | - |
| RRA, as published: detector, prior [3, 21], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | 0.4 to 23.2 | - | - |
| RRA, as published: detector, prior [3, 21], noise 0.05 | E | 0.05 | 8.3 | 1.0 | -1.1 to 23.6 | - | - |
| B-E, detector, prior [1, 30], noise 0.05 | A | 0.01 | 0.4 | 0.0 | -0.5 to 23.5 | - | - |
| B-E, detector, prior [1, 30], noise 0.05 | Ac | 0.01 | 0.4 | 0.0 | -0.5 to 23.5 | - | - |
| B-E, detector, prior [1, 30], noise 0.05 | E | 0.06 | 8.5 | 1.3 | -1.3 to 23.9 | - | - |
| C-E, detector, prior [1, 30], noise 0.05 | A | 0.00 | 0.2 | 0.0 | 0.4 to 23.0 | - | - |
| C-E, detector, prior [1, 30], noise 0.05 | Ac | 0.00 | 0.2 | 0.0 | 0.4 to 23.0 | - | - |
| C-E, detector, prior [1, 30], noise 0.05 | E | 0.03 | 6.1 | 1.1 | -0.8 to 23.6 | - | - |
| RRA, detector, prior [1, 30], noise 0.05 | A | 0.00 | 0.1 | 0.0 | -0.9 to 23.0 | - | - |
| RRA, detector, prior [1, 30], noise 0.05 | Ac | 0.00 | 0.1 | 0.0 | -0.9 to 23.0 | - | - |
| RRA, detector, prior [1, 30], noise 0.05 | E | 0.09 | 10.3 | 1.8 | -2.1 to 23.5 | - | - |

## Every ensemble, no change point given

**PAPER, RMSE, no change point given**

| emulator | free | free-q | B-E, published | C-E, published | RRA, published | B-E, prior | C-E, prior | RRA, prior | B-E, prior fixed | C-E, prior fixed | RRA, prior fixed | B-E, prior matched | C-E, prior matched | RRA, prior matched |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.695 | 0.693 | 0.971 | 0.928 | 1.498 | 0.938 | 0.897 | 0.836 | 0.929 | 0.978 | 0.875 | 0.810 | 0.876 | 0.799 |
| Ac | 0.695 | 0.693 | 0.971 | 0.928 | 1.498 | 0.938 | 0.897 | 0.836 | 0.907 | 0.974 | 0.794 | 0.759 | 0.880 | 0.799 |
| E 52100 | 0.482 | 0.428 | 0.993 | 0.921 | 1.565 | 0.843 | 0.771 | 0.991 | 0.553 | 0.763 | 0.566 | 0.598 | 0.763 | 0.637 |
| E 52120 | 0.422 | 0.396 | 1.427 | 0.848 | 1.687 | 0.607 | 0.664 | 0.612 | 0.580 | 0.648 | 0.464 | 0.524 | 0.648 | 0.467 |
| E 52140 | 0.216 | 0.153 | 0.743 | 0.788 | 0.721 | 0.565 | 0.598 | 0.552 | 0.418 | 0.578 | 0.506 | 0.422 | 0.579 | 0.440 |
| E 52160 | 0.345 | 0.298 | 0.719 | 0.696 | 1.028 | 0.550 | 0.579 | 0.534 | 0.493 | 0.477 | 0.415 | 0.493 | 0.477 | 0.414 |
| E 52180 | 0.431 | 0.401 | 2.117 | 0.812 | 1.311 | 0.646 | 0.672 | 0.909 | 0.552 | 0.696 | 0.616 | 0.561 | 0.696 | 0.551 |

**P20, RMSE, no change point given**

| emulator | free | free-q | B-E, published | C-E, published | RRA, published | B-E, prior | C-E, prior | RRA, prior | B-E, prior fixed | C-E, prior fixed | RRA, prior fixed | B-E, prior matched | C-E, prior matched | RRA, prior matched |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0.624 | 0.632 | 1.499 | 0.867 | 1.443 | 0.854 | 0.841 | 0.859 | 0.856 | 0.932 | 0.755 | 0.879 | 0.931 | 0.734 |
| Ac | 0.624 | 0.632 | 1.499 | 0.866 | 1.443 | 0.854 | 0.840 | 0.859 | 0.851 | 0.928 | 0.747 | 0.872 | 0.928 | 0.728 |
| E 52100 | 0.479 | 0.457 | 0.858 | 0.747 | 1.124 | 0.776 | 0.694 | 0.782 | 0.623 | 0.755 | 0.570 | 0.769 | 0.736 | 0.716 |
| E 52120 | 0.360 | 0.345 | 0.727 | 0.748 | 1.380 | 0.616 | 0.641 | 0.606 | 0.524 | 0.534 | 0.477 | 0.516 | 0.618 | 0.477 |
| E 52140 | 0.202 | 0.150 | 2.060 | 0.714 | 1.390 | 0.492 | 0.531 | 0.553 | 0.508 | 0.549 | 0.458 | 0.421 | 0.544 | 0.494 |
| E 52160 | 0.332 | 0.318 | 1.383 | 1.159 | 1.351 | 0.605 | 0.526 | 0.554 | 0.465 | 0.631 | 0.571 | 0.576 | 0.549 | 0.567 |
| E 52180 | 0.441 | 0.446 | 2.009 | 0.688 | 1.388 | 0.691 | 0.618 | 0.659 | 0.641 | 0.699 | 0.536 | 0.619 | 0.651 | 0.536 |

**R4, RMSE, no change point given**

| emulator | free | free-q | C-E, prior matched |
|---|---|---|---|
| A | 0.752 | 0.734 | 1.249 |
| Ac | 0.752 | 0.734 | 1.236 |
| E 52100 | 0.608 | 0.546 | 0.506 |
| E 52120 | 0.494 | 0.429 | 0.390 |
| E 52140 | 0.436 | 0.351 | 0.326 |
| E 52160 | 0.518 | 0.440 | 0.428 |
| E 52180 | 0.576 | 0.520 | 0.491 |

**MODE0, RMSE, no change point given**

| emulator | free | free-q | B-E, published | C-E, published | RRA, published | B-E, prior | C-E, prior | RRA, prior |
|---|---|---|---|---|---|---|---|---|
| A | 0.879 | 0.769 | 0.798 | 0.816 | 0.783 | 0.795 | 0.808 | 0.785 |
| Ac | 0.879 | 0.769 | 0.798 | 0.816 | 0.783 | 0.795 | 0.808 | 0.785 |
| E 52100 | 0.668 | 0.587 | 0.658 | 0.683 | 0.640 | 0.639 | 0.675 | 0.708 |
| E 52120 | 1.024 | 0.781 | 0.983 | 0.991 | 0.968 | 0.958 | 0.982 | 0.974 |
| E 52140 | 0.750 | 0.607 | 0.680 | 0.715 | 0.664 | 0.670 | 0.709 | 0.654 |
| E 52160 | 0.647 | 0.466 | 0.497 | 0.526 | 0.479 | 0.511 | 0.524 | 0.483 |
| E 52180 | 0.640 | 0.532 | 0.620 | 0.652 | 0.598 | 0.622 | 0.664 | 0.618 |

## The other configurations with their own detectors

Streams where the published detector is outside its design. RMSE unless the column says otherwise.

| stream | configuration | A | Ac | E, mean of 5 | E, SD | E, range | Ac - A | A: MAE | A: first batch after a change | A: alarms per run |
|---|---|---|---|---|---|---|---|---|---|---|
| R4 | B-E, as published: detector, prior [3, 21], noise 0.05 | 3.642 | 3.617 | 3.981 | 0.072 | 3.871 to 4.041 | -0.024 | 1.729 | 9.583 | 30.7 |
| R4 | C-E, as published: detector, prior [3, 21], noise 0.05 | 5.470 | 4.691 | 3.139 | 0.475 | 2.318 to 3.507 | -0.779 | 2.158 | 9.606 | 33.3 |
| R4 | RRA, as published: detector, prior [3, 21], noise 0.05 | 3.519 | 3.753 | 3.202 | 0.333 | 2.735 to 3.675 | +0.234 | 1.543 | 8.646 | 20.7 |
| R4 | B-E, detector, prior [1, 30], noise 0.05 | 3.097 | 3.181 | 3.057 | 0.265 | 2.652 to 3.395 | +0.084 | 1.140 | 9.750 | 26.3 |
| R4 | C-E, detector, prior [1, 30], noise 0.05 | 5.074 | 4.300 | 1.878 | 0.802 | 0.845 to 2.714 | -0.773 | 1.735 | 8.669 | 30.7 |
| R4 | RRA, detector, prior [1, 30], noise 0.05 | 3.574 | 3.036 | 3.086 | 0.421 | 2.560 to 3.568 | -0.538 | 1.321 | 9.097 | 21.7 |
| R4 | B-E, detector, prior [1, 30], noise 0.10 | 3.537 | 3.551 | 3.270 | 0.199 | 2.951 to 3.473 | +0.015 | 1.206 | 10.567 | 21.7 |
| R4 | C-E, detector, prior [1, 30], noise 0.10 | 1.449 | 1.433 | 0.586 | 0.088 | 0.469 to 0.705 | -0.017 | 0.755 | 3.115 | 26.0 |
| R4 | RRA, detector, prior [1, 30], noise 0.10 | 3.056 | 2.931 | 3.536 | 0.247 | 3.262 to 3.932 | -0.124 | 1.156 | 9.826 | 22.7 |
| R4 | B-E, detector, prior [1, 30], adaptive noise | 3.536 | 3.483 | 3.368 | 0.171 | 3.189 to 3.593 | -0.053 | 1.219 | 10.206 | 20.0 |
| R4 | RRA, detector, prior [1, 30], adaptive noise | 2.773 | 2.805 | 3.656 | 0.204 | 3.471 to 3.969 | +0.032 | 1.031 | 9.237 | 23.3 |

## Run

| what | value |
|---|---|
| stage | 2 |
| responses | the plant's |
| ensembles | E 52100, E 52120, E 52140, E 52160, E 52180 |
| v5.21's freeze record | sha256 10f3ecf860f3 |
| manifest | d0d37513e8f7 |
| commit of the launch | b62805abdbf9 |
| runs of the paper's methods | 882 |
| made by | scores.py 758f8748efd2, report.py d564ea888309, summary.py de88f93c4955; commit ba7a6c674d75 |
| stage 1 | manifest 85679355fbcc; scores of the same runs under A and Ac that are equal in both stages: 10,796 |
