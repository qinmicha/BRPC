# v5.24, stage 1: particle filter with a guided jump part and stored regimes, several calibration parameters

Specification docs/notes/v524_spec.md; commit a0ed9fc6924e, manifest 40f31dea758b; 200 streams.

## Outcome

- G holds. Checked were: the arms without memory as prior against the exact filter at three parameters, the factorised family against its exact filter at five, and the jump sample's integrals at five in S and D against an independent reference. The jump integrals come from four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run: they repeat a development result and say nothing new about the study's streams. That the filter at five parameters equals the posterior was not checked and is not claimed: the readings there are of the filter with the stated numbers of particles.
- S fails: without change points the candidate loses first visits against a restart. The study stops after stage 1, memory in the jump part is not adopted in this form, nothing is retuned.
- S in family D is a rule about harm relative to a restart, nothing more. On first visits (W1) the constant prior mean wins, RMSE over the constant's: R2 in D3 at 4,096/512 (1.03), R2 in D5 at 16,384/2,048 (1.05), R2 in D5 at 4,096/512 (1.05).
- GM gains at returns, and the interval of GM / GS lies below 1, at both budgets (S5, D5): the gain is more than shrinkage to the family's typical values.
- P: "clearly better than the paper's method" is not written: not every condition holds.
- At five parameters every reading was made at two budgets, and one that holds does so at both. The same decision at both is not a stable effect size: the changes between them are printed.

| reading | holds |
|---|---|
| G. Gate: exact comparisons at d = 3 and in the factorised family, jump integrals at d = 5 | yes |
| S. Stop rule: first visits against a restart that is given the change points | NO |
| M. Memory as prior at returns | yes |
| N. Near-returns | yes |
| U. No recurrence | yes |
| P. Headline: the paper's code | NO |

## G. Gate: exact comparisons at d = 3 and in the factorised family, jump integrals at d = 5

| condition | value | limit | holds |
|---|---|---|---|
| S3 G0, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0043 / 0.0372) | 0.117 | <= 0.25 | yes |
| S3 G0, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0069 / 0.0537) | 0.129 | <= 0.25 | yes |
| S3 G0, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0008 / 0.0022) | 0.342 | <= 0.5 | yes |
| S3 G0: absolute mean of the stream's log evidence minus the exact one (-0.53) | 0.531 | <= 3 | yes |
| S3 G0: sd of the same over 32 runs | 0.966 | <= 3 | yes |
| S3 G0+, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0036 / 0.0372) | 0.096 | <= 0.25 | yes |
| S3 G0+, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0067 / 0.0537) | 0.125 | <= 0.25 | yes |
| S3 G0+, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0007 / 0.0021) | 0.346 | <= 0.5 | yes |
| S3 G0+: absolute mean of the stream's log evidence minus the exact one (-0.16) | 0.160 | <= 3 | yes |
| S3 G0+: sd of the same over 32 runs | 0.984 | <= 3 | yes |
| S3 GP, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0041 / 0.0372) | 0.110 | <= 0.25 | yes |
| S3 GP, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0069 / 0.0537) | 0.128 | <= 0.25 | yes |
| S3 GP, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0008 / 0.0022) | 0.341 | <= 0.5 | yes |
| S3 GP: absolute mean of the stream's log evidence minus the exact one (-0.44) | 0.436 | <= 3 | yes |
| S3 GP: sd of the same over 32 runs | 1.273 | <= 3 | yes |
| D3 G0, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0538 / 0.2820) | 0.191 | <= 0.25 | yes |
| D3 G0, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0598 / 0.4130) | 0.145 | <= 0.25 | yes |
| D3 G0, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0149 / 0.0637) | 0.234 | <= 0.5 | yes |
| D3 G0+, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0535 / 0.2820) | 0.190 | <= 0.25 | yes |
| D3 G0+, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0576 / 0.4130) | 0.140 | <= 0.25 | yes |
| D3 G0+, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0138 / 0.0655) | 0.211 | <= 0.5 | yes |
| D3 GP, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0529 / 0.2820) | 0.188 | <= 0.25 | yes |
| D3 GP, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0562 / 0.4130) | 0.136 | <= 0.25 | yes |
| D3 GP, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0181 / 0.0677) | 0.267 | <= 0.5 | yes |
| N3 G0, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0022 / 0.0373) | 0.060 | <= 0.25 | yes |
| N3 G0, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0039 / 0.0523) | 0.075 | <= 0.25 | yes |
| N3 G0, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0007 / 0.0023) | 0.326 | <= 0.5 | yes |
| N3 G0: absolute mean of the stream's log evidence minus the exact one (-0.26) | 0.260 | <= 3 | yes |
| N3 G0: sd of the same over 32 runs | 0.565 | <= 3 | yes |
| N3 G0+, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0022 / 0.0373) | 0.058 | <= 0.25 | yes |
| N3 G0+, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0039 / 0.0523) | 0.075 | <= 0.25 | yes |
| N3 G0+, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0006 / 0.0023) | 0.273 | <= 0.5 | yes |
| N3 G0+: absolute mean of the stream's log evidence minus the exact one (-0.34) | 0.338 | <= 3 | yes |
| N3 G0+: sd of the same over 32 runs | 0.674 | <= 3 | yes |
| N3 GP, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0023 / 0.0373) | 0.061 | <= 0.25 | yes |
| N3 GP, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0041 / 0.0523) | 0.079 | <= 0.25 | yes |
| N3 GP, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0006 / 0.0024) | 0.260 | <= 0.5 | yes |
| N3 GP: absolute mean of the stream's log evidence minus the exact one (-0.14) | 0.136 | <= 3 | yes |
| N3 GP: sd of the same over 32 runs | 0.551 | <= 3 | yes |
| U3 G0, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0026 / 0.0372) | 0.071 | <= 0.25 | yes |
| U3 G0, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0052 / 0.0514) | 0.101 | <= 0.25 | yes |
| U3 G0, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0007 / 0.0022) | 0.302 | <= 0.5 | yes |
| U3 G0: absolute mean of the stream's log evidence minus the exact one (-0.11) | 0.108 | <= 3 | yes |
| U3 G0: sd of the same over 32 runs | 0.556 | <= 3 | yes |
| U3 G0+, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0025 / 0.0372) | 0.067 | <= 0.25 | yes |
| U3 G0+, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0051 / 0.0514) | 0.100 | <= 0.25 | yes |
| U3 G0+, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0006 / 0.0020) | 0.311 | <= 0.5 | yes |
| U3 G0+: absolute mean of the stream's log evidence minus the exact one (-0.05) | 0.051 | <= 3 | yes |
| U3 G0+: sd of the same over 32 runs | 0.516 | <= 3 | yes |
| U3 GP, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0021 / 0.0372) | 0.058 | <= 0.25 | yes |
| U3 GP, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0039 / 0.0514) | 0.075 | <= 0.25 | yes |
| U3 GP, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0008 / 0.0020) | 0.382 | <= 0.5 | yes |
| U3 GP: absolute mean of the stream's log evidence minus the exact one (-0.14) | 0.136 | <= 3 | yes |
| U3 GP: sd of the same over 32 runs | 0.426 | <= 3 | yes |
| F5 G0, W5: RMS distance to the exact mean / the exact filter's RMSE (0.0120 / 0.0853) | 0.140 | <= 0.25 | yes |
| F5 G0, W1+W2: RMS distance to the exact mean / the exact filter's RMSE (0.0257 / 0.1771) | 0.145 | <= 0.25 | yes |
| F5 G0, W5, 4 streams: distance with 16 times the stay particles and 8 times the jump points / distance (0.0022 / 0.0157) | 0.138 | <= 0.5 | yes |
| F5 G0: absolute mean of the stream's log evidence minus the exact one (-1.40) | 1.400 | <= 3 | yes |
| F5 G0: sd of the same over 16 runs | 2.617 | <= 3 | yes |
| S5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run: largest relative standard error of the reference (batch 9880) | 0.001 | <= 0.005 | yes |
| S5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 512 points over the reference: largest distance from 1 of 24, in combined standard errors (9880, theta_2 U L) | 1.182 | <= 3 | yes |
| S5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 512 points over the reference: largest distance from 1 of 24 (9882, theta_3 U L) | 0.015 | <= 0.05 | yes |
| S5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 2,048 points over the reference: largest distance from 1 of 24, in combined standard errors (9881, theta_3 U L) | 0.876 | <= 3 | yes |
| S5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 2,048 points over the reference: largest distance from 1 of 24 (9881, U L) | 0.004 | <= 0.05 | yes |
| D5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run: largest relative standard error of the reference (batch 9883) | 0.002 | <= 0.005 | yes |
| D5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 512 points over the reference: largest distance from 1 of 24, in combined standard errors (9881, theta_4 U L) | 1.378 | <= 3 | yes |
| D5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 512 points over the reference: largest distance from 1 of 24 (9881, theta_4 U L) | 0.004 | <= 0.05 | yes |
| D5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 2,048 points over the reference: largest distance from 1 of 24, in combined standard errors (9882, theta_5 U L) | 2.137 | <= 3 | yes |
| D5, jump integrals on four fixed development batches (seeds 9880-9883) with G0's proposal, known to pass before the run, mean of 400 samples of 2,048 points over the reference: largest distance from 1 of 24 (9882, theta_5 U L) | 0.004 | <= 0.05 | yes |

- S3, W5: distance of GP minus distance of G0 to the exact mean -0.0003 [-0.0007, +0.0000]
- D3 G0: log evidence minus the exact one, mean -2.56, sd 2.89 (pseudo-evidence, no limit)
- D3 G0+: log evidence minus the exact one, mean -2.10, sd 2.77 (pseudo-evidence, no limit)
- D3 GP: log evidence minus the exact one, mean -2.57, sd 2.79 (pseudo-evidence, no limit)
- D3, W5: distance of GP minus distance of G0 to the exact mean -0.0009 [-0.0059, +0.0044]
- N3, W5: distance of GP minus distance of G0 to the exact mean +0.0001 [-0.0001, +0.0002]
- U3, W5: distance of GP minus distance of G0 to the exact mean -0.0005 [-0.0013, +0.0001]
- F5 at 16,384/2,048 G0, W5: RMS distance to the exact mean / the exact filter's RMSE 0.060 (0.0051 / 0.0853)
- S3 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.066 (0.0023 / 0.0346)
- S3 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.066 (0.0023 / 0.0346)
- S3 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.075 (0.0024 / 0.0321)
- S5 at 16,384/2,048 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.476 (0.0453 / 0.0951)
- S5 at 4,096/512 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.201 (0.0160 / 0.0799)
- S5 at 16,384/2,048 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.147 (0.0113 / 0.0770)
- S5 at 4,096/512 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.270 (0.0228 / 0.0844)
- S5 at 16,384/2,048 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.305 (0.0139 / 0.0456)
- S5 at 4,096/512 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.181 (0.0076 / 0.0422)
- D3 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.215 (0.0622 / 0.2900)
- D3 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.226 (0.0669 / 0.2958)
- D3 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.205 (0.0530 / 0.2583)
- D5 at 16,384/2,048 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.447 (0.1557 / 0.3479)
- D5 at 4,096/512 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.524 (0.1847 / 0.3526)
- D5 at 16,384/2,048 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.432 (0.1528 / 0.3537)
- D5 at 4,096/512 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.518 (0.1942 / 0.3752)
- D5 at 16,384/2,048 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.507 (0.1247 / 0.2460)
- D5 at 4,096/512 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.614 (0.1626 / 0.2650)
- N3 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.063 (0.0023 / 0.0363)
- N3 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.067 (0.0024 / 0.0362)
- N3 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.130 (0.0045 / 0.0344)
- N5 at 16,384/2,048 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.151 (0.0119 / 0.0786)
- N5 at 4,096/512 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.642 (0.0672 / 0.1048)
- N5 at 16,384/2,048 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.346 (0.0300 / 0.0866)
- N5 at 4,096/512 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.427 (0.0376 / 0.0881)
- N5 at 16,384/2,048 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.206 (0.0111 / 0.0541)
- N5 at 4,096/512 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.220 (0.0113 / 0.0513)
- U3 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.061 (0.0022 / 0.0369)
- U3 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.055 (0.0020 / 0.0369)
- U3 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.064 (0.0023 / 0.0367)
- U5 at 16,384/2,048 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.179 (0.0092 / 0.0517)
- U5 at 4,096/512 G0, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.363 (0.0200 / 0.0551)
- U5 at 16,384/2,048 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.204 (0.0108 / 0.0530)
- U5 at 4,096/512 GP, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.421 (0.0244 / 0.0580)
- U5 at 16,384/2,048 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.182 (0.0094 / 0.0517)
- U5 at 4,096/512 GM, W5, 4 streams: RMS distance to one run with 65,536 stay particles and 4,096 jump points / its RMSE 0.364 (0.0201 / 0.0551)

## S. Stop rule: first visits against a restart that is given the change points

At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.

| condition | value | limit | holds |
|---|---|---|---|
| S3, first visits (W1): RMSE(GM) / RMSE(R2) | 1.112 | <= 1.1 | NO |
| S5 at 16,384/2,048, first visits (W1): RMSE(GM) / RMSE(R2) | 1.163 | <= 1.1 | NO |
| S5 at 4,096/512, first visits (W1): RMSE(GM) / RMSE(R2) | 1.182 | <= 1.1 | NO |
| D3, first visits (W1): RMSE(GM) / RMSE(R2) | 0.869 | <= 1.1 | yes |
| D5 at 16,384/2,048, first visits (W1): RMSE(GM) / RMSE(R2) | 0.925 | <= 1.1 | yes |
| D5 at 4,096/512, first visits (W1): RMSE(GM) / RMSE(R2) | 0.918 | <= 1.1 | yes |

Beside it, without a role:

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| S3 | 4,096/512 | W1 | GM / R2 | 1.112 [0.992, 1.235] | 1.010 | 6 / 10 of 16 | 1.66 (6004) | no statement that it is not worse: the interval's upper end is not below 1.10 |
| S3 | 4,096/512 | W1 | GM / G0 | 1.006 [0.980, 1.028] | 1.000 | 12 / 4 of 16 | 1.06 (6002) |  |
| S3 | 4,096/512 | W1 | G0 / R2 | 1.105 [1.002, 1.207] | 1.010 | 5 / 11 of 16 | 1.57 (6004) |  |
| S3 | 4,096/512 | W1 | GM / E | 1.111 [0.990, 1.234] | 1.004 | 5 / 11 of 16 | 1.67 (6004) |  |
| S5 | 16,384/2,048 | W1 | GM / R2 | 1.163 [1.028, 1.309] | 1.017 | 4 / 12 of 16 | 1.90 (6002) | no statement that it is not worse: the interval's upper end is not below 1.10 at both budgets |
| S5 | 16,384/2,048 | W1 | GM / G0 | 1.000 [1.000, 1.000] | 1.000 | 8 / 8 of 16 | 1.00 (6015) | a cost of the memory at first visits |
| S5 | 16,384/2,048 | W1 | G0 / R2 | 1.163 [1.028, 1.309] | 1.017 | 4 / 12 of 16 | 1.90 (6002) |  |
| S5 | 4,096/512 | W1 | GM / R2 | 1.182 [1.007, 1.381] | 1.025 | 4 / 12 of 16 | 1.67 (6010) | no statement that it is not worse: the interval's upper end is not below 1.10 at both budgets |
| S5 | 4,096/512 | W1 | GM / G0 | 1.000 [1.000, 1.001] | 1.000 | 8 / 8 of 16 | 1.01 (6015) | a cost of the memory at first visits |
| S5 | 4,096/512 | W1 | G0 / R2 | 1.182 [1.007, 1.381] | 1.024 | 4 / 12 of 16 | 1.67 (6010) |  |
| S5 | 4,096/512 | W1 | GM / R1 | 0.611 [0.452, 0.781] | 0.876 | 13 / 3 of 16 | 1.06 (6014) |  |
| S5 | 4,096/512 | W1 | V1 / R2 | 1.820 [1.402, 2.230] | 1.528 | 2 / 14 of 16 | 3.55 (6011) |  |
| S5 | 4,096/512 | W1 | V2 / R2 | 3.358 [2.660, 4.186] | 3.492 | 0 / 16 of 16 | 7.74 (6015) |  |
| D3 | 4,096/512 | W1 | GM / R2 | 0.869 [0.822, 0.911] | 0.892 | 47 / 17 of 64 | 1.76 (6047) | not worse than the restart |
| D3 | 4,096/512 | W1 | GM / G0 | 0.945 [0.913, 0.979] | 0.985 | 48 / 14 of 64 | 1.74 (6000) |  |
| D3 | 4,096/512 | W1 | G0 / R2 | 0.920 [0.874, 0.959] | 0.953 | 42 / 22 of 64 | 1.78 (6047) |  |
| D3 | 4,096/512 | W1 | GM / E | 0.861 [0.816, 0.903] | 0.878 | 49 / 15 of 64 | 1.73 (6047) |  |
| D3 | 4,096/512 | W1 | GM / prior mean | 0.894 [0.784, 1.001] | 0.754 | 43 / 21 of 64 | 2.25 (6004) |  |
| D3 | 4,096/512 | W1 | G0 / prior mean | 0.946 [0.830, 1.062] | 0.837 | 41 / 23 of 64 | 2.46 (6004) |  |
| D3 | 4,096/512 | W1 | R2 / prior mean | 1.029 [0.923, 1.137] | 0.944 | 37 / 27 of 64 | 2.31 (6004) | the constant wins |
| D3 | 4,096/512 | W1 | GM / family mean | 1.500 [1.320, 1.677] | 1.317 | 25 / 39 of 64 | 3.87 (6004) | the constant wins |
| D3 | 4,096/512 | W1 | G0 / family mean | 1.588 [1.400, 1.781] | 1.390 | 21 / 43 of 64 | 4.23 (6004) | the constant wins |
| D3 | 4,096/512 | W1 | R2 / family mean | 1.726 [1.553, 1.909] | 1.621 | 12 / 52 of 64 | 3.97 (6004) | the constant wins |
| D5 | 16,384/2,048 | W1 | GM / R2 | 0.925 [0.875, 0.969] | 0.969 | 20 / 12 of 32 | 1.07 (6004) | not worse than the restart |
| D5 | 16,384/2,048 | W1 | GM / G0 | 0.976 [0.947, 0.999] | 0.999 | 17 / 15 of 32 | 1.17 (6024) |  |
| D5 | 16,384/2,048 | W1 | G0 / R2 | 0.948 [0.905, 0.982] | 0.969 | 19 / 13 of 32 | 1.06 (6008) |  |
| D5 | 16,384/2,048 | W1 | GM / prior mean | 0.974 [0.888, 1.058] | 0.992 | 17 / 15 of 32 | 1.56 (6000) |  |
| D5 | 16,384/2,048 | W1 | G0 / prior mean | 0.998 [0.912, 1.082] | 0.983 | 17 / 15 of 32 | 1.62 (6000) |  |
| D5 | 16,384/2,048 | W1 | R2 / prior mean | 1.053 [0.972, 1.130] | 1.056 | 13 / 19 of 32 | 1.60 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | GM / family mean | 1.506 [1.367, 1.639] | 1.481 | 3 / 29 of 32 | 2.24 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | G0 / family mean | 1.543 [1.407, 1.674] | 1.533 | 4 / 28 of 32 | 2.33 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | R2 / family mean | 1.628 [1.498, 1.751] | 1.619 | 2 / 30 of 32 | 2.29 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | GM / R2 | 0.918 [0.862, 0.966] | 0.956 | 25 / 7 of 32 | 1.22 (6011) | not worse than the restart |
| D5 | 4,096/512 | W1 | GM / G0 | 0.979 [0.958, 0.996] | 0.991 | 19 / 13 of 32 | 1.04 (6004) |  |
| D5 | 4,096/512 | W1 | G0 / R2 | 0.937 [0.884, 0.979] | 0.961 | 23 / 9 of 32 | 1.24 (6011) |  |
| D5 | 4,096/512 | W1 | GM / prior mean | 0.967 [0.879, 1.053] | 0.943 | 16 / 16 of 32 | 1.55 (6000) |  |
| D5 | 4,096/512 | W1 | G0 / prior mean | 0.987 [0.904, 1.069] | 1.014 | 15 / 17 of 32 | 1.56 (6000) |  |
| D5 | 4,096/512 | W1 | R2 / prior mean | 1.054 [0.971, 1.136] | 1.040 | 14 / 18 of 32 | 1.62 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | GM / family mean | 1.496 [1.352, 1.629] | 1.408 | 6 / 26 of 32 | 2.22 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | G0 / family mean | 1.527 [1.390, 1.654] | 1.522 | 6 / 26 of 32 | 2.24 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | R2 / family mean | 1.630 [1.497, 1.763] | 1.584 | 3 / 29 of 32 | 2.33 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | GM / R1 | 0.905 [0.838, 0.966] | 0.924 | 22 / 10 of 32 | 1.29 (6021) |  |
| D5 | 4,096/512 | W1 | V1 / R2 | 1.131 [1.034, 1.237] | 1.117 | 10 / 22 of 32 | 2.52 (6021) |  |
| D5 | 4,096/512 | W1 | V2 / R2 | 1.049 [0.983, 1.121] | 1.069 | 11 / 21 of 32 | 1.68 (6010) |  |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| S5 | W1 | GM / R2 | -0.018 [-0.188, +0.211] | 16 |
| S5 | W1 | GM / G0 | -0.000 [-0.000, +0.000] | 16 |
| D5 | W1 | GM / R2 | +0.007 [-0.016, +0.031] | 32 |
| D5 | W1 | GM / G0 | -0.004 [-0.015, +0.007] | 32 |

## M. Memory as prior at returns

At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.

| condition | value | limit | holds |
|---|---|---|---|
| S3, returns (W2): GM / G0 | 0.577 | <= 0.8 | yes |
| S3, returns (W2): GM / G0, upper end of the interval | 0.680 | < 1 | yes |
| S3, returns (W2): streams in which GM is better than G0 | 16 | >= 0.75 x 16 | yes |
| S3, returns (W2): GM / G0+ | 0.579 | <= 0.8 | yes |
| S3, returns (W2): GM / G0+, upper end of the interval | 0.680 | < 1 | yes |
| S3, returns (W2): streams in which GM is better than G0+ | 16 | >= 0.75 x 16 | yes |
| S3, returns (W2): GM / R2 | 0.669 | <= 0.8 | yes |
| S3, returns (W2): GM / R2, upper end of the interval | 0.721 | < 1 | yes |
| S3, returns (W2): streams in which GM is better than R2 | 16 | >= 0.75 x 16 | yes |
| S5 at 16,384/2,048, returns (W2): GM / G0 | 0.260 | <= 0.8 | yes |
| S5 at 16,384/2,048, returns (W2): GM / G0, upper end of the interval | 0.413 | < 1 | yes |
| S5 at 16,384/2,048, returns (W2): streams in which GM is better than G0 | 16 | >= 0.75 x 16 | yes |
| S5 at 16,384/2,048, returns (W2): GM / G0+ | 0.261 | <= 0.8 | yes |
| S5 at 16,384/2,048, returns (W2): GM / G0+, upper end of the interval | 0.413 | < 1 | yes |
| S5 at 16,384/2,048, returns (W2): streams in which GM is better than G0+ | 16 | >= 0.75 x 16 | yes |
| S5 at 16,384/2,048, returns (W2): GM / R2 | 0.254 | <= 0.8 | yes |
| S5 at 16,384/2,048, returns (W2): GM / R2, upper end of the interval | 0.413 | < 1 | yes |
| S5 at 16,384/2,048, returns (W2): streams in which GM is better than R2 | 16 | >= 0.75 x 16 | yes |
| S5 at 4,096/512, returns (W2): GM / G0 | 0.268 | <= 0.8 | yes |
| S5 at 4,096/512, returns (W2): GM / G0, upper end of the interval | 0.400 | < 1 | yes |
| S5 at 4,096/512, returns (W2): streams in which GM is better than G0 | 16 | >= 0.75 x 16 | yes |
| S5 at 4,096/512, returns (W2): GM / G0+ | 0.267 | <= 0.8 | yes |
| S5 at 4,096/512, returns (W2): GM / G0+, upper end of the interval | 0.401 | < 1 | yes |
| S5 at 4,096/512, returns (W2): streams in which GM is better than G0+ | 16 | >= 0.75 x 16 | yes |
| S5 at 4,096/512, returns (W2): GM / R2 | 0.268 | <= 0.8 | yes |
| S5 at 4,096/512, returns (W2): GM / R2, upper end of the interval | 0.414 | < 1 | yes |
| S5 at 4,096/512, returns (W2): streams in which GM is better than R2 | 16 | >= 0.75 x 16 | yes |
| D3, returns (W2): GM / G0 | 0.710 | <= 0.8 | yes |
| D3, returns (W2): GM / G0, upper end of the interval | 0.759 | < 1 | yes |
| D3, returns (W2): streams in which GM is better than G0 | 60 | >= 0.75 x 64 | yes |
| D3, returns (W2): GM / G0+ | 0.715 | <= 0.8 | yes |
| D3, returns (W2): GM / G0+, upper end of the interval | 0.766 | < 1 | yes |
| D3, returns (W2): streams in which GM is better than G0+ | 59 | >= 0.75 x 64 | yes |
| D3, returns (W2): GM / R2 | 0.642 | <= 0.8 | yes |
| D3, returns (W2): GM / R2, upper end of the interval | 0.690 | < 1 | yes |
| D3, returns (W2): streams in which GM is better than R2 | 63 | >= 0.75 x 64 | yes |
| D5 at 16,384/2,048, returns (W2): GM / G0 | 0.579 | <= 0.8 | yes |
| D5 at 16,384/2,048, returns (W2): GM / G0, upper end of the interval | 0.642 | < 1 | yes |
| D5 at 16,384/2,048, returns (W2): streams in which GM is better than G0 | 31 | >= 0.75 x 32 | yes |
| D5 at 16,384/2,048, returns (W2): GM / G0+ | 0.577 | <= 0.8 | yes |
| D5 at 16,384/2,048, returns (W2): GM / G0+, upper end of the interval | 0.639 | < 1 | yes |
| D5 at 16,384/2,048, returns (W2): streams in which GM is better than G0+ | 31 | >= 0.75 x 32 | yes |
| D5 at 16,384/2,048, returns (W2): GM / R2 | 0.547 | <= 0.8 | yes |
| D5 at 16,384/2,048, returns (W2): GM / R2, upper end of the interval | 0.612 | < 1 | yes |
| D5 at 16,384/2,048, returns (W2): streams in which GM is better than R2 | 32 | >= 0.75 x 32 | yes |
| D5 at 4,096/512, returns (W2): GM / G0 | 0.581 | <= 0.8 | yes |
| D5 at 4,096/512, returns (W2): GM / G0, upper end of the interval | 0.641 | < 1 | yes |
| D5 at 4,096/512, returns (W2): streams in which GM is better than G0 | 31 | >= 0.75 x 32 | yes |
| D5 at 4,096/512, returns (W2): GM / G0+ | 0.581 | <= 0.8 | yes |
| D5 at 4,096/512, returns (W2): GM / G0+, upper end of the interval | 0.641 | < 1 | yes |
| D5 at 4,096/512, returns (W2): streams in which GM is better than G0+ | 32 | >= 0.75 x 32 | yes |
| D5 at 4,096/512, returns (W2): GM / R2 | 0.555 | <= 0.8 | yes |
| D5 at 4,096/512, returns (W2): GM / R2, upper end of the interval | 0.615 | < 1 | yes |
| D5 at 4,096/512, returns (W2): streams in which GM is better than R2 | 32 | >= 0.75 x 32 | yes |

Beside it, without a role:

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| S3 | 4,096/512 | W2 | GM / G0 | 0.577 [0.493, 0.680] | 0.651 | 16 / 0 of 16 | 0.76 (6006) |  |
| S3 | 4,096/512 | W2 | GM / G0+ | 0.579 [0.495, 0.680] | 0.651 | 16 / 0 of 16 | 0.76 (6006) |  |
| S3 | 4,096/512 | W2 | GM / R2 | 0.669 [0.618, 0.721] | 0.659 | 16 / 0 of 16 | 0.86 (6011) |  |
| S3 | 4,096/512 | W2 | GM / R3 | 1.054 [1.002, 1.148] | 1.014 | 3 / 13 of 16 | 1.59 (6011) |  |
| S3 | 4,096/512 | W2 | GP / G0 | 0.997 [0.992, 1.004] | 0.998 | 10 / 6 of 16 | 1.04 (6009) |  |
| S5 | 16,384/2,048 | W2 | GM / G0 | 0.260 [0.188, 0.413] | 0.470 | 16 / 0 of 16 | 0.60 (6001) |  |
| S5 | 16,384/2,048 | W2 | GM / G0+ | 0.261 [0.190, 0.413] | 0.469 | 16 / 0 of 16 | 0.60 (6001) |  |
| S5 | 16,384/2,048 | W2 | GM / R2 | 0.254 [0.182, 0.413] | 0.473 | 16 / 0 of 16 | 0.59 (6005) |  |
| S5 | 16,384/2,048 | W2 | GM / R3 | 1.014 [1.006, 1.021] | 1.012 | 5 / 11 of 16 | 1.04 (6014) |  |
| S5 | 16,384/2,048 | W2 | GP / G0 | 0.943 [0.881, 1.025] | 1.001 | 8 / 8 of 16 | 1.16 (6002) |  |
| S5 | 4,096/512 | W2 | GM / G0 | 0.268 [0.203, 0.400] | 0.453 | 16 / 0 of 16 | 0.58 (6005) |  |
| S5 | 4,096/512 | W2 | GM / G0+ | 0.267 [0.201, 0.401] | 0.452 | 16 / 0 of 16 | 0.58 (6005) |  |
| S5 | 4,096/512 | W2 | GM / R2 | 0.268 [0.200, 0.414] | 0.470 | 16 / 0 of 16 | 0.59 (6005) |  |
| S5 | 4,096/512 | W2 | GM / R3 | 1.010 [1.002, 1.020] | 1.004 | 6 / 10 of 16 | 1.06 (6010) |  |
| S5 | 4,096/512 | W2 | GP / G0 | 1.013 [0.963, 1.049] | 0.994 | 10 / 6 of 16 | 1.15 (6001) |  |
| D3 | 4,096/512 | W2 | GM / G0 | 0.710 [0.657, 0.759] | 0.711 | 60 / 4 of 64 | 1.06 (6039) |  |
| D3 | 4,096/512 | W2 | GM / G0+ | 0.715 [0.660, 0.766] | 0.706 | 59 / 5 of 64 | 1.08 (6027) |  |
| D3 | 4,096/512 | W2 | GM / R2 | 0.642 [0.591, 0.690] | 0.588 | 63 / 1 of 64 | 1.02 (6053) |  |
| D3 | 4,096/512 | W2 | GM / R3 | 1.820 [1.507, 2.364] | 3.640 | 7 / 57 of 64 | 10.89 (6056) |  |
| D3 | 4,096/512 | W2 | GP / G0 | 0.989 [0.981, 0.997] | 0.994 | 41 / 23 of 64 | 1.23 (6019) |  |
| D3 | 4,096/512 | W2 | GM / prior mean | 0.646 [0.578, 0.713] | 0.579 | 61 / 3 of 64 | 1.36 (6004) |  |
| D3 | 4,096/512 | W2 | G0 / prior mean | 0.909 [0.851, 0.971] | 0.891 | 44 / 20 of 64 | 1.53 (6004) |  |
| D3 | 4,096/512 | W2 | GM / family mean | 1.082 [0.967, 1.195] | 0.998 | 32 / 32 of 64 | 2.43 (6004) | the constant wins |
| D3 | 4,096/512 | W2 | G0 / family mean | 1.524 [1.424, 1.626] | 1.434 | 7 / 57 of 64 | 2.73 (6004) | the constant wins |
| D5 | 16,384/2,048 | W2 | GM / G0 | 0.579 [0.512, 0.642] | 0.528 | 31 / 1 of 32 | 1.05 (6019) |  |
| D5 | 16,384/2,048 | W2 | GM / G0+ | 0.577 [0.510, 0.639] | 0.529 | 31 / 1 of 32 | 1.04 (6019) |  |
| D5 | 16,384/2,048 | W2 | GM / R2 | 0.547 [0.478, 0.612] | 0.509 | 32 / 0 of 32 | 0.93 (6019) |  |
| D5 | 16,384/2,048 | W2 | GM / R3 | 1.610 [1.306, 2.129] | 1.647 | 3 / 29 of 32 | 8.20 (6011) |  |
| D5 | 16,384/2,048 | W2 | GP / G0 | 0.995 [0.985, 1.005] | 0.988 | 19 / 13 of 32 | 1.09 (6017) |  |
| D5 | 16,384/2,048 | W2 | GM / prior mean | 0.551 [0.464, 0.636] | 0.483 | 32 / 0 of 32 | 0.97 (6027) |  |
| D5 | 16,384/2,048 | W2 | G0 / prior mean | 0.953 [0.879, 1.025] | 0.926 | 20 / 12 of 32 | 1.35 (6021) |  |
| D5 | 16,384/2,048 | W2 | GM / family mean | 0.850 [0.717, 0.982] | 0.736 | 22 / 10 of 32 | 1.48 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / family mean | 1.468 [1.350, 1.581] | 1.483 | 4 / 28 of 32 | 2.06 (6021) | the constant wins |
| D5 | 4,096/512 | W2 | GM / G0 | 0.581 [0.516, 0.641] | 0.584 | 31 / 1 of 32 | 1.01 (6019) |  |
| D5 | 4,096/512 | W2 | GM / G0+ | 0.581 [0.517, 0.641] | 0.586 | 32 / 0 of 32 | 0.96 (6019) |  |
| D5 | 4,096/512 | W2 | GM / R2 | 0.555 [0.489, 0.615] | 0.532 | 32 / 0 of 32 | 0.94 (6019) |  |
| D5 | 4,096/512 | W2 | GM / R3 | 1.614 [1.374, 2.002] | 1.708 | 2 / 30 of 32 | 8.03 (6011) |  |
| D5 | 4,096/512 | W2 | GP / G0 | 1.003 [0.987, 1.018] | 1.008 | 15 / 17 of 32 | 1.11 (6002) |  |
| D5 | 4,096/512 | W2 | GM / prior mean | 0.560 [0.478, 0.638] | 0.475 | 32 / 0 of 32 | 0.90 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / prior mean | 0.965 [0.890, 1.040] | 0.885 | 18 / 14 of 32 | 1.41 (6025) |  |
| D5 | 4,096/512 | W2 | GM / family mean | 0.863 [0.735, 0.988] | 0.756 | 21 / 11 of 32 | 1.48 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / family mean | 1.486 [1.369, 1.602] | 1.464 | 4 / 28 of 32 | 2.06 (6025) | the constant wins |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| S5 | W2 | GM / G0 | -0.008 [-0.023, +0.021] | 16 |
| S5 | W2 | GM / G0+ | -0.005 [-0.018, +0.021] | 16 |
| S5 | W2 | GM / R2 | -0.013 [-0.023, +0.004] | 16 |
| D5 | W2 | GM / G0 | -0.002 [-0.030, +0.023] | 32 |
| D5 | W2 | GM / G0+ | -0.004 [-0.032, +0.021] | 32 |
| D5 | W2 | GM / R2 | -0.008 [-0.036, +0.016] | 32 |

The three comparisons together, by cell: S3 yes, S5 yes, D3 yes, D5 yes.

Control GS (at every batch the archive that GM had on another stream), returns; GM / GS separates true recurrence from shrinkage to the family's typical values:

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| S5 | 16,384/2,048 | W2 | GM / GS | 0.260 [0.188, 0.413] | 0.470 | 16 / 0 of 16 | 0.60 (6001) |  |
| S5 | 16,384/2,048 | W2 | GS / G0 | 1.000 [1.000, 1.000] | 1.000 | 9 / 7 of 16 | 1.00 (6014) |  |
| S5 | 4,096/512 | W2 | GM / GS | 0.268 [0.203, 0.400] | 0.453 | 16 / 0 of 16 | 0.58 (6005) |  |
| S5 | 4,096/512 | W2 | GS / G0 | 1.000 [1.000, 1.000] | 1.000 | 7 / 9 of 16 | 1.00 (6014) |  |
| D5 | 16,384/2,048 | W2 | GM / GS | 0.643 [0.573, 0.715] | 0.585 | 31 / 1 of 32 | 1.18 (6019) |  |
| D5 | 16,384/2,048 | W2 | GS / G0 | 0.899 [0.860, 0.930] | 0.910 | 29 / 3 of 32 | 1.04 (6006) |  |
| D5 | 4,096/512 | W2 | GM / GS | 0.651 [0.583, 0.718] | 0.621 | 31 / 1 of 32 | 1.13 (6019) |  |
| D5 | 4,096/512 | W2 | GS / G0 | 0.892 [0.857, 0.920] | 0.898 | 32 / 0 of 32 | 0.99 (6029) |  |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| S5 | W2 | GM / GS | -0.008 [-0.023, +0.021] | 16 |
| D5 | W2 | GM / GS | -0.008 [-0.041, +0.024] | 32 |

## N. Near-returns

At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.

| condition | value | limit | holds |
|---|---|---|---|
| N3, near-returns (W2): GM / G0 | 0.862 | <= 1.1 | yes |
| N3, near-returns (W4): GM / G0 | 0.986 | <= 1.05 | yes |
| N5 at 16,384/2,048, near-returns (W2): GM / G0 | 0.605 | <= 1.1 | yes |
| N5 at 16,384/2,048, near-returns (W4): GM / G0 | 0.977 | <= 1.05 | yes |
| N5 at 4,096/512, near-returns (W2): GM / G0 | 0.495 | <= 1.1 | yes |
| N5 at 4,096/512, near-returns (W4): GM / G0 | 0.773 | <= 1.05 | yes |

Beside it, without a role:

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| N3 | 4,096/512 | W2 | GM / G0 | 0.862 [0.782, 0.946] | 0.941 | 11 / 5 of 16 | 1.13 (6004) |  |
| N3 | 4,096/512 | W4 | GM / G0 | 0.986 [0.970, 0.997] | 0.993 | 11 / 5 of 16 | 1.02 (6001) |  |
| N3 | 4,096/512 | W2 | GM / R3 | 0.932 [0.888, 0.980] | 0.951 | 14 / 2 of 16 | 1.24 (6008) |  |
| N5 | 16,384/2,048 | W2 | GM / G0 | 0.605 [0.427, 0.815] | 0.769 | 16 / 0 of 16 | 0.99 (6015) |  |
| N5 | 16,384/2,048 | W4 | GM / G0 | 0.977 [0.958, 0.995] | 0.990 | 10 / 6 of 16 | 1.03 (6004) |  |
| N5 | 16,384/2,048 | W2 | GM / R3 | 1.160 [0.916, 1.498] | 0.933 | 11 / 5 of 16 | 2.85 (6003) |  |
| N5 | 4,096/512 | W2 | GM / G0 | 0.495 [0.326, 0.775] | 0.752 | 16 / 0 of 16 | 0.98 (6004) |  |
| N5 | 4,096/512 | W4 | GM / G0 | 0.773 [0.580, 0.992] | 0.998 | 10 / 6 of 16 | 1.04 (6004) |  |
| N5 | 4,096/512 | W2 | GM / R3 | 1.069 [0.891, 1.303] | 0.918 | 12 / 4 of 16 | 2.30 (6003) |  |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| N5 | W2 | GM / G0 | +0.110 [+0.010, +0.146] | 16 |
| N5 | W4 | GM / G0 | +0.204 [-0.005, +0.402] | 16 |

## U. No recurrence

At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.

| condition | value | limit | holds |
|---|---|---|---|
| U3, no recurrence (W5): GM / G0 | 1.000 | <= 1.03 | yes |
| U5 at 16,384/2,048, no recurrence (W5): GM / G0 | 1.002 | <= 1.03 | yes |
| U5 at 4,096/512, no recurrence (W5): GM / G0 | 1.012 | <= 1.03 | yes |

Beside it, without a role:

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| U3 | 4,096/512 | W5 | GM / G0 | 1.000 [0.997, 1.003] | 1.000 | 7 / 9 of 16 | 1.01 (6006) |  |
| U5 | 16,384/2,048 | W5 | GM / G0 | 1.002 [0.999, 1.005] | 1.000 | 8 / 8 of 16 | 1.01 (6013) |  |
| U5 | 4,096/512 | W5 | GM / G0 | 1.012 [0.997, 1.030] | 1.001 | 4 / 12 of 16 | 1.05 (6013) |  |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| U5 | W5 | GM / G0 | -0.011 [-0.025, +0.003] | 16 |

## P. Headline: the paper's code

At d = 5 every condition has to hold at both budgets; 16,384/2,048 stay/jump points is the main one. At d = 3 there is one, 4,096/512.

| condition | value | limit | holds |
|---|---|---|---|
| S5 at 16,384/2,048, all batches after segment 1 (W5): GM / P4-B-BRPC-F clipped | 0.164 | <= 0.85 | yes |
| S5 at 16,384/2,048, all batches after segment 1 (W5): GM / P4-B-BRPC-F clipped, upper end of the interval | 0.182 | < 1 | yes |
| S5 at 16,384/2,048, all batches after segment 1 (W5): streams in which GM is better than P4-B-BRPC-F clipped | 16 | >= 0.75 x 16 | yes |
| S5 at 16,384/2,048, W5: largest upper end of GM's intervals against the 34 eligible configurations and readings (P4-B-BRPC-E clipped) | 0.185 | < 1 | yes |
| S5 at 4,096/512, all batches after segment 1 (W5): GM / P4-B-BRPC-F clipped | 0.165 | <= 0.85 | yes |
| S5 at 4,096/512, all batches after segment 1 (W5): GM / P4-B-BRPC-F clipped, upper end of the interval | 0.181 | < 1 | yes |
| S5 at 4,096/512, all batches after segment 1 (W5): streams in which GM is better than P4-B-BRPC-F clipped | 16 | >= 0.75 x 16 | yes |
| S5 at 4,096/512, W5: largest upper end of GM's intervals against the 34 eligible configurations and readings (P4-B-BRPC-E clipped) | 0.188 | < 1 | yes |
| D5 at 16,384/2,048, all batches after segment 1 (W5): GM / P4-BRPC-F clipped | 0.734 | <= 0.85 | yes |
| D5 at 16,384/2,048, all batches after segment 1 (W5): GM / P4-BRPC-F clipped, upper end of the interval | 1.023 | < 1 | NO |
| D5 at 16,384/2,048, all batches after segment 1 (W5): streams in which GM is better than P4-BRPC-F clipped | 7 | >= 0.75 x 16 | NO |
| D5 at 16,384/2,048, W5: largest upper end of GM's intervals against the 44 eligible configurations and readings (P4-BRPC-F clipped) | 1.023 | < 1 | NO |
| D5 at 16,384/2,048, W2: GM / prior mean | 0.530 | < 1 | yes |
| D5 at 16,384/2,048, W5: GM / prior mean | 0.472 | < 1 | yes |
| D5 at 4,096/512, all batches after segment 1 (W5): GM / P4-BRPC-F clipped | 0.779 | <= 0.85 | yes |
| D5 at 4,096/512, all batches after segment 1 (W5): GM / P4-BRPC-F clipped, upper end of the interval | 1.091 | < 1 | NO |
| D5 at 4,096/512, all batches after segment 1 (W5): streams in which GM is better than P4-BRPC-F clipped | 7 | >= 0.75 x 16 | NO |
| D5 at 4,096/512, W5: largest upper end of GM's intervals against the 44 eligible configurations and readings (P4-BRPC-F clipped) | 1.091 | < 1 | NO |
| D5 at 4,096/512, W2: GM / prior mean | 0.556 | < 1 | yes |
| D5 at 4,096/512, W5: GM / prior mean | 0.501 | < 1 | yes |

Paired changes of the ratios, 16,384/2,048 minus 4,096/512 (the same decision at both budgets is not a stable effect size):

| cell | window | ratio | change [95 %] | streams |
|---|---|---|---|---|
| S5 | W5 | GM / P4-B-BRPC-F clipped | -0.001 [-0.011, +0.010] | 16 |
| S5 | W5 | GM / G0 | -0.035 [-0.082, +0.034] | 16 |
| D5 | W5 | GM / P4-BRPC-F clipped | -0.045 [-0.112, +0.003] | 16 |
| D5 | W5 | GM / G0 | -0.015 [-0.068, +0.032] | 16 |

- P1: noise 0.2; P2: our s_t of every batch; both with the published 1,024 particles. P3: P2 with 8,192 particles (Amendment 1). P4: P2 with 16,384 particles (Amendment 2). PT, PT3, PT4: given the true changes, matched noise, 1,024, 8,192 and 16,384 particles. PH: matched noise, constant hazard 0.02.
- P3 is equal to X and B in particles, not in simulator evaluations: the paper's code asks for 24,576 parameter vectors per batch at 8,192 particles, repeats included, and in the B- arms for about 93,000; twice that in P4. This favours the paper. The evaluations counted in this run are in the tables below.
- Two readings of every configuration: theta as the paper's runner reports it, and the same clipped to the prior box, coordinate by coordinate (the published random walk is not bounded; our particles stay inside, so clipping would change nothing in our arms). P* is the lowest W5 RMSE over configurations 1 to 4, the constant hazard (PH) and both readings, chosen once per cell: a choice after the run, in the paper's favour. Because of it, "clearly better" also needs GM's interval below 1 against every one of them. The ratio against the best configuration with 1,024 particles is not to be quoted without the ratio against P*.
- In the runner's number a dropped expert's mass is missing until the next batch; the normalised mean stands beside it.
- Plain BRPC-E was not run: without a detector it gives BRPC-F's theta number for number at the same seed, and its rows are BRPC-F's.
- The arms with given boundaries are NOT an upper bound for the paper's detectors: after a restart from 1,024 prior points the effective sample size of the restart batch has median 1.02 and the cloud stays near one point; B- does better (0.536 against 0.705, S, 16 development streams) because it restarts repeatedly.
- The B- arms keep partial restart and refresh on; the paper's own synthetic suite switches them off (development: 0.532 off, 0.525 on in S; 0.601 and 0.583 in D: no difference beyond stream noise). A refresh rebuilds the discrepancy with the current batch's noise. The constants that differ between the paper and its code (random walk 0.08 or 0.1, kernel) moved the result within stream noise.
- The fixed support of the -F methods is 128 as asked for; the code caps it by the rows of an expert's first batch. The -E methods keep every row of their expert. Median and largest support in use are given.

### S5

GM at 16,384/2,048: P* = P4-B-BRPC-F clipped, W5 RMSE 0.279. GM / P* 0.164 [0.149, 0.182]; beside it, GM / PH-B-BRPC-E clipped, the best configuration with 1,024 particles (0.542): 0.085 [0.075, 0.096]. GM / P* 0.164 = tracking G0 / P* 0.264 x borrowing GM / G0 0.623.

Simulator evaluations counted per batch after segment 1: P* 183,676, PH-B-BRPC-E clipped 9,899; GM 19,713 forward calls and 832 with derivatives, the other counters in section C.

GM at 4,096/512: P* = P4-B-BRPC-F clipped, W5 RMSE 0.279. GM / P* 0.165 [0.149, 0.181]; beside it, GM / PH-B-BRPC-E clipped, the best configuration with 1,024 particles (0.542): 0.085 [0.075, 0.100]. GM / P* 0.165 = tracking G0 / P* 0.251 x borrowing GM / G0 0.658.

Simulator evaluations counted per batch after segment 1: P* 183,676, PH-B-BRPC-E clipped 9,899; GM 5,893 forward calls and 832 with derivatives, the other counters in section C.

| configuration | run | RMSE W5 | RMSE W5 clipped | W1 | W1 clipped | W2 | W2 clipped | W5 normalised | mass outside the box | support, median / largest | restarts per stream | evaluations per batch |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1-BRPC-E | is P1-BRPC-F | 1.542 | 1.344 | 1.447 | 1.333 | 1.554 | 1.334 | 1.542 | 0.786 | 20 / 20 | 0.0 | 3,072 |
| P1-B-BRPC-E | own run | 0.563 | 0.559 | 0.876 | 0.874 | 0.820 | 0.818 | 0.563 | 0.145 | 60 / 240 | 25.8 | 10,054 |
| P1-C-BRPC-E | own run | 0.709 | 0.696 | 0.827 | 0.822 | 0.832 | 0.827 | 0.709 | 0.194 | 80 / 420 | 19.8 | 3,072 |
| P1-BRPC-F | own run | 1.542 | 1.344 | 1.447 | 1.333 | 1.554 | 1.334 | 1.542 | 0.786 | 20 / 20 | 0.0 | 3,072 |
| P1-B-BRPC-F | own run | 0.554 | 0.550 | 0.915 | 0.911 | 0.830 | 0.827 | 0.554 | 0.154 | 40 / 128 | 25.0 | 10,192 |
| P1-C-BRPC-F | own run | 0.718 | 0.707 | 0.842 | 0.835 | 0.838 | 0.833 | 0.718 | 0.194 | 20 / 20 | 19.9 | 3,072 |
| P2-BRPC-E | is P1-BRPC-F | 1.542 | 1.344 | 1.447 | 1.333 | 1.554 | 1.334 | 1.542 | 0.786 | 20 / 20 | 0.0 | 3,072 |
| P2-B-BRPC-E | is P1-B-BRPC-E | 0.563 | 0.559 | 0.876 | 0.874 | 0.820 | 0.818 | 0.563 | 0.145 | 60 / 240 | 25.8 | 10,054 |
| P2-C-BRPC-E | is P1-C-BRPC-E | 0.709 | 0.696 | 0.827 | 0.822 | 0.832 | 0.827 | 0.709 | 0.194 | 80 / 420 | 19.8 | 3,072 |
| P2-BRPC-F | is P1-BRPC-F | 1.542 | 1.344 | 1.447 | 1.333 | 1.554 | 1.334 | 1.542 | 0.786 | 20 / 20 | 0.0 | 3,072 |
| P2-B-BRPC-F | is P1-B-BRPC-F | 0.554 | 0.550 | 0.915 | 0.911 | 0.830 | 0.827 | 0.554 | 0.154 | 40 / 128 | 25.0 | 10,192 |
| P2-C-BRPC-F | is P1-C-BRPC-F | 0.718 | 0.707 | 0.842 | 0.835 | 0.838 | 0.833 | 0.718 | 0.194 | 20 / 20 | 19.9 | 3,072 |
| P3-B-BRPC-E | own run | 0.327 | 0.326 | 0.684 | 0.682 | 0.644 | 0.641 | 0.327 | 0.122 | 100 / 240 | 16.8 | 89,783 |
| P3-C-BRPC-E | own run | 0.556 | 0.548 | 0.784 | 0.781 | 0.699 | 0.698 | 0.556 | 0.162 | 80 / 280 | 19.4 | 24,576 |
| P3-BRPC-F | own run | 1.442 | 1.311 | 1.419 | 1.323 | 1.427 | 1.291 | 1.442 | 0.787 | 20 / 20 | 0.0 | 24,576 |
| P3-B-BRPC-F | own run | 0.321 | 0.319 | 0.621 | 0.619 | 0.635 | 0.633 | 0.321 | 0.123 | 40 / 128 | 16.8 | 89,673 |
| P3-C-BRPC-F | own run | 0.545 | 0.537 | 0.787 | 0.783 | 0.672 | 0.671 | 0.545 | 0.156 | 20 / 20 | 19.4 | 24,576 |
| P4-B-BRPC-E | own run | 0.280 | 0.279 | 0.621 | 0.618 | 0.565 | 0.563 | 0.280 | 0.124 | 100 / 220 | 15.0 | 183,559 |
| P4-C-BRPC-E | own run | 0.527 | 0.519 | 0.795 | 0.789 | 0.715 | 0.712 | 0.527 | 0.157 | 80 / 280 | 20.2 | 49,152 |
| P4-BRPC-F | own run | 1.625 | 1.336 | 1.469 | 1.353 | 1.652 | 1.320 | 1.625 | 0.805 | 20 / 20 | 0.0 | 49,152 |
| P4-B-BRPC-F (*) | own run | 0.280 | 0.279 | 0.666 | 0.664 | 0.561 | 0.559 | 0.280 | 0.124 | 40 / 128 | 14.9 | 183,676 |
| P4-C-BRPC-F | own run | 0.528 | 0.519 | 0.795 | 0.789 | 0.715 | 0.712 | 0.528 | 0.157 | 20 / 20 | 20.2 | 49,152 |
| PT-BRPC-E | own run | 0.649 | 0.633 | 0.668 | 0.667 | 0.641 | 0.640 | 0.649 | 0.214 | 110 / 200 | 14.0 | 3,072 |
| PT-BRPC-F | own run | 0.649 | 0.633 | 0.668 | 0.667 | 0.641 | 0.640 | 0.649 | 0.214 | 20 / 20 | 14.0 | 3,072 |
| PT3-BRPC-F | own run | 0.311 | 0.306 | 0.321 | 0.321 | 0.413 | 0.412 | 0.311 | 0.132 | 20 / 20 | 14.0 | 24,576 |
| PT4-BRPC-F | own run | 0.272 | 0.264 | 0.321 | 0.321 | 0.369 | 0.368 | 0.272 | 0.135 | 20 / 20 | 14.0 | 49,152 |
| PH-B-BRPC-E | own run | 0.543 | 0.542 | 0.796 | 0.795 | 0.797 | 0.796 | 0.543 | 0.138 | 60 / 240 | 27.7 | 9,899 |
| PH-B-BRPC-F | own run | 0.548 | 0.546 | 0.898 | 0.896 | 0.787 | 0.785 | 0.548 | 0.138 | 40 / 128 | 26.7 | 9,942 |

Ratios against the clipped reading, which is never the worse one, of every configuration with a run of its own (report.json has both readings):

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| S5 | 16,384/2,048 | W5 | GM / P1-B-BRPC-E clipped | 0.082 [0.075, 0.090] | 0.081 | 16 / 0 of 16 | 0.13 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P1-B-BRPC-E clipped | 0.131 [0.101, 0.166] | 0.099 | 16 / 0 of 16 | 0.27 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P1-B-BRPC-E clipped | 0.127 [0.097, 0.159] | 0.109 | 16 / 0 of 16 | 0.24 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P1-B-BRPC-E clipped | 0.127 [0.097, 0.159] | 0.109 | 16 / 0 of 16 | 0.24 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P1-B-BRPC-E clipped | 0.047 [0.044, 0.050] | 0.047 | 16 / 0 of 16 | 0.07 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P1-B-BRPC-E clipped | 0.180 [0.115, 0.247] | 0.111 | 16 / 0 of 16 | 0.51 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P1-C-BRPC-E clipped | 0.066 [0.059, 0.073] | 0.067 | 16 / 0 of 16 | 0.09 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P1-C-BRPC-E clipped | 0.106 [0.082, 0.129] | 0.093 | 16 / 0 of 16 | 0.19 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P1-C-BRPC-E clipped | 0.135 [0.101, 0.180] | 0.111 | 16 / 0 of 16 | 0.52 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P1-C-BRPC-E clipped | 0.135 [0.101, 0.180] | 0.111 | 16 / 0 of 16 | 0.52 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P1-C-BRPC-E clipped | 0.046 [0.041, 0.053] | 0.049 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P1-C-BRPC-E clipped | 0.178 [0.115, 0.236] | 0.115 | 16 / 0 of 16 | 0.37 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P1-BRPC-F clipped | 0.034 [0.031, 0.037] | 0.033 | 16 / 0 of 16 | 0.04 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P1-BRPC-F clipped | 0.055 [0.042, 0.070] | 0.041 | 16 / 0 of 16 | 0.14 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P1-BRPC-F clipped | 0.083 [0.065, 0.102] | 0.071 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P1-BRPC-F clipped | 0.083 [0.065, 0.102] | 0.071 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P1-BRPC-F clipped | 0.029 [0.027, 0.030] | 0.030 | 16 / 0 of 16 | 0.03 (6005) |  |
| S5 | 16,384/2,048 | W2 | G0 / P1-BRPC-F clipped | 0.110 [0.070, 0.152] | 0.063 | 16 / 0 of 16 | 0.33 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P1-B-BRPC-F clipped | 0.083 [0.075, 0.093] | 0.085 | 16 / 0 of 16 | 0.13 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P1-B-BRPC-F clipped | 0.134 [0.102, 0.173] | 0.109 | 16 / 0 of 16 | 0.34 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P1-B-BRPC-F clipped | 0.122 [0.094, 0.157] | 0.122 | 16 / 0 of 16 | 0.29 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P1-B-BRPC-F clipped | 0.122 [0.094, 0.157] | 0.122 | 16 / 0 of 16 | 0.29 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P1-B-BRPC-F clipped | 0.046 [0.043, 0.050] | 0.047 | 16 / 0 of 16 | 0.07 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P1-B-BRPC-F clipped | 0.178 [0.110, 0.250] | 0.109 | 16 / 0 of 16 | 0.57 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P1-C-BRPC-F clipped | 0.065 [0.058, 0.072] | 0.065 | 16 / 0 of 16 | 0.09 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P1-C-BRPC-F clipped | 0.104 [0.081, 0.127] | 0.091 | 16 / 0 of 16 | 0.19 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P1-C-BRPC-F clipped | 0.133 [0.098, 0.180] | 0.115 | 16 / 0 of 16 | 0.52 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P1-C-BRPC-F clipped | 0.133 [0.098, 0.180] | 0.115 | 16 / 0 of 16 | 0.52 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P1-C-BRPC-F clipped | 0.046 [0.041, 0.052] | 0.044 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P1-C-BRPC-F clipped | 0.177 [0.114, 0.241] | 0.113 | 16 / 0 of 16 | 0.42 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P3-B-BRPC-E clipped | 0.140 [0.128, 0.156] | 0.139 | 16 / 0 of 16 | 0.24 (6003) |  |
| S5 | 16,384/2,048 | W5 | G0 / P3-B-BRPC-E clipped | 0.225 [0.176, 0.278] | 0.183 | 16 / 0 of 16 | 0.41 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P3-B-BRPC-E clipped | 0.163 [0.126, 0.210] | 0.151 | 16 / 0 of 16 | 0.38 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P3-B-BRPC-E clipped | 0.163 [0.126, 0.210] | 0.151 | 16 / 0 of 16 | 0.38 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P3-B-BRPC-E clipped | 0.059 [0.055, 0.066] | 0.060 | 16 / 0 of 16 | 0.10 (6003) |  |
| S5 | 16,384/2,048 | W2 | G0 / P3-B-BRPC-E clipped | 0.229 [0.147, 0.308] | 0.140 | 16 / 0 of 16 | 0.52 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P3-C-BRPC-E clipped | 0.084 [0.074, 0.096] | 0.085 | 16 / 0 of 16 | 0.13 (6015) |  |
| S5 | 16,384/2,048 | W5 | G0 / P3-C-BRPC-E clipped | 0.134 [0.099, 0.176] | 0.103 | 16 / 0 of 16 | 0.32 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P3-C-BRPC-E clipped | 0.142 [0.102, 0.196] | 0.147 | 16 / 0 of 16 | 0.46 (6009) |  |
| S5 | 16,384/2,048 | W1 | G0 / P3-C-BRPC-E clipped | 0.142 [0.102, 0.196] | 0.147 | 16 / 0 of 16 | 0.46 (6009) |  |
| S5 | 16,384/2,048 | W2 | GM / P3-C-BRPC-E clipped | 0.055 [0.050, 0.061] | 0.055 | 16 / 0 of 16 | 0.09 (6001) |  |
| S5 | 16,384/2,048 | W2 | G0 / P3-C-BRPC-E clipped | 0.211 [0.130, 0.288] | 0.142 | 16 / 0 of 16 | 0.49 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P3-BRPC-F clipped | 0.035 [0.032, 0.038] | 0.035 | 16 / 0 of 16 | 0.04 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P3-BRPC-F clipped | 0.056 [0.042, 0.072] | 0.043 | 16 / 0 of 16 | 0.14 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P3-BRPC-F clipped | 0.084 [0.066, 0.102] | 0.070 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P3-BRPC-F clipped | 0.084 [0.066, 0.102] | 0.070 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P3-BRPC-F clipped | 0.030 [0.028, 0.031] | 0.030 | 16 / 0 of 16 | 0.04 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P3-BRPC-F clipped | 0.114 [0.072, 0.157] | 0.067 | 16 / 0 of 16 | 0.32 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P3-B-BRPC-F clipped | 0.143 [0.130, 0.161] | 0.142 | 16 / 0 of 16 | 0.24 (6003) |  |
| S5 | 16,384/2,048 | W5 | G0 / P3-B-BRPC-F clipped | 0.230 [0.182, 0.282] | 0.217 | 16 / 0 of 16 | 0.40 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P3-B-BRPC-F clipped | 0.179 [0.141, 0.229] | 0.169 | 16 / 0 of 16 | 0.38 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P3-B-BRPC-F clipped | 0.179 [0.141, 0.229] | 0.169 | 16 / 0 of 16 | 0.38 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P3-B-BRPC-F clipped | 0.060 [0.055, 0.068] | 0.061 | 16 / 0 of 16 | 0.12 (6013) |  |
| S5 | 16,384/2,048 | W2 | G0 / P3-B-BRPC-F clipped | 0.232 [0.152, 0.309] | 0.152 | 16 / 0 of 16 | 0.49 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P3-C-BRPC-F clipped | 0.085 [0.076, 0.097] | 0.089 | 16 / 0 of 16 | 0.13 (6015) |  |
| S5 | 16,384/2,048 | W5 | G0 / P3-C-BRPC-F clipped | 0.137 [0.101, 0.180] | 0.112 | 16 / 0 of 16 | 0.35 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P3-C-BRPC-F clipped | 0.142 [0.102, 0.195] | 0.147 | 16 / 0 of 16 | 0.43 (6007) |  |
| S5 | 16,384/2,048 | W1 | G0 / P3-C-BRPC-F clipped | 0.142 [0.102, 0.195] | 0.147 | 16 / 0 of 16 | 0.43 (6007) |  |
| S5 | 16,384/2,048 | W2 | GM / P3-C-BRPC-F clipped | 0.057 [0.052, 0.063] | 0.058 | 16 / 0 of 16 | 0.09 (6001) |  |
| S5 | 16,384/2,048 | W2 | G0 / P3-C-BRPC-F clipped | 0.219 [0.135, 0.307] | 0.150 | 16 / 0 of 16 | 0.59 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-E clipped | 0.164 [0.145, 0.185] | 0.182 | 16 / 0 of 16 | 0.23 (6003) |  |
| S5 | 16,384/2,048 | W5 | G0 / P4-B-BRPC-E clipped | 0.263 [0.198, 0.332] | 0.227 | 16 / 0 of 16 | 0.50 (6011) |  |
| S5 | 16,384/2,048 | W1 | GM / P4-B-BRPC-E clipped | 0.180 [0.152, 0.202] | 0.195 | 16 / 0 of 16 | 0.29 (6012) |  |
| S5 | 16,384/2,048 | W1 | G0 / P4-B-BRPC-E clipped | 0.180 [0.152, 0.202] | 0.195 | 16 / 0 of 16 | 0.29 (6012) |  |
| S5 | 16,384/2,048 | W2 | GM / P4-B-BRPC-E clipped | 0.068 [0.061, 0.077] | 0.069 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / P4-B-BRPC-E clipped | 0.261 [0.163, 0.354] | 0.189 | 16 / 0 of 16 | 0.61 (6011) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-C-BRPC-E clipped | 0.088 [0.078, 0.100] | 0.099 | 16 / 0 of 16 | 0.13 (6011) |  |
| S5 | 16,384/2,048 | W5 | G0 / P4-C-BRPC-E clipped | 0.142 [0.106, 0.183] | 0.139 | 16 / 0 of 16 | 0.30 (6011) |  |
| S5 | 16,384/2,048 | W1 | GM / P4-C-BRPC-E clipped | 0.141 [0.105, 0.185] | 0.144 | 15 / 1 of 16 | 1.01 (6007) |  |
| S5 | 16,384/2,048 | W1 | G0 / P4-C-BRPC-E clipped | 0.141 [0.105, 0.185] | 0.144 | 15 / 1 of 16 | 1.01 (6007) |  |
| S5 | 16,384/2,048 | W2 | GM / P4-C-BRPC-E clipped | 0.054 [0.047, 0.062] | 0.055 | 16 / 0 of 16 | 0.09 (6011) |  |
| S5 | 16,384/2,048 | W2 | G0 / P4-C-BRPC-E clipped | 0.206 [0.127, 0.285] | 0.145 | 16 / 0 of 16 | 0.58 (6011) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-BRPC-F clipped | 0.034 [0.031, 0.037] | 0.035 | 16 / 0 of 16 | 0.05 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / P4-BRPC-F clipped | 0.055 [0.041, 0.072] | 0.043 | 16 / 0 of 16 | 0.15 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / P4-BRPC-F clipped | 0.082 [0.064, 0.100] | 0.073 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / P4-BRPC-F clipped | 0.082 [0.064, 0.100] | 0.073 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / P4-BRPC-F clipped | 0.029 [0.027, 0.031] | 0.029 | 16 / 0 of 16 | 0.04 (6012) |  |
| S5 | 16,384/2,048 | W2 | G0 / P4-BRPC-F clipped | 0.111 [0.070, 0.154] | 0.067 | 16 / 0 of 16 | 0.33 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-F clipped | 0.164 [0.149, 0.182] | 0.161 | 16 / 0 of 16 | 0.23 (6003) |  |
| S5 | 16,384/2,048 | W5 | G0 / P4-B-BRPC-F clipped | 0.264 [0.201, 0.332] | 0.223 | 16 / 0 of 16 | 0.50 (6011) |  |
| S5 | 16,384/2,048 | W1 | GM / P4-B-BRPC-F clipped | 0.167 [0.135, 0.194] | 0.199 | 16 / 0 of 16 | 0.46 (6015) |  |
| S5 | 16,384/2,048 | W1 | G0 / P4-B-BRPC-F clipped | 0.167 [0.135, 0.194] | 0.199 | 16 / 0 of 16 | 0.46 (6015) |  |
| S5 | 16,384/2,048 | W2 | GM / P4-B-BRPC-F clipped | 0.068 [0.060, 0.079] | 0.077 | 16 / 0 of 16 | 0.11 (6001) |  |
| S5 | 16,384/2,048 | W2 | G0 / P4-B-BRPC-F clipped | 0.263 [0.168, 0.357] | 0.188 | 16 / 0 of 16 | 0.61 (6011) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-C-BRPC-F clipped | 0.088 [0.078, 0.100] | 0.099 | 16 / 0 of 16 | 0.13 (6011) |  |
| S5 | 16,384/2,048 | W5 | G0 / P4-C-BRPC-F clipped | 0.141 [0.106, 0.182] | 0.139 | 16 / 0 of 16 | 0.30 (6011) |  |
| S5 | 16,384/2,048 | W1 | GM / P4-C-BRPC-F clipped | 0.141 [0.105, 0.185] | 0.144 | 15 / 1 of 16 | 1.01 (6007) |  |
| S5 | 16,384/2,048 | W1 | G0 / P4-C-BRPC-F clipped | 0.141 [0.105, 0.185] | 0.144 | 15 / 1 of 16 | 1.01 (6007) |  |
| S5 | 16,384/2,048 | W2 | GM / P4-C-BRPC-F clipped | 0.054 [0.047, 0.062] | 0.055 | 16 / 0 of 16 | 0.09 (6011) |  |
| S5 | 16,384/2,048 | W2 | G0 / P4-C-BRPC-F clipped | 0.206 [0.127, 0.285] | 0.145 | 16 / 0 of 16 | 0.58 (6011) |  |
| S5 | 16,384/2,048 | W5 | GM / PT-BRPC-E clipped | 0.072 [0.064, 0.083] | 0.069 | 16 / 0 of 16 | 0.12 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / PT-BRPC-E clipped | 0.116 [0.087, 0.148] | 0.106 | 16 / 0 of 16 | 0.24 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / PT-BRPC-E clipped | 0.166 [0.129, 0.208] | 0.152 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / PT-BRPC-E clipped | 0.166 [0.129, 0.208] | 0.152 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / PT-BRPC-E clipped | 0.060 [0.054, 0.066] | 0.062 | 16 / 0 of 16 | 0.09 (6003) |  |
| S5 | 16,384/2,048 | W2 | G0 / PT-BRPC-E clipped | 0.230 [0.141, 0.317] | 0.150 | 16 / 0 of 16 | 0.60 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / PT-BRPC-F clipped | 0.072 [0.064, 0.083] | 0.069 | 16 / 0 of 16 | 0.12 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / PT-BRPC-F clipped | 0.116 [0.087, 0.148] | 0.106 | 16 / 0 of 16 | 0.24 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / PT-BRPC-F clipped | 0.166 [0.129, 0.208] | 0.152 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / PT-BRPC-F clipped | 0.166 [0.129, 0.208] | 0.152 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / PT-BRPC-F clipped | 0.060 [0.054, 0.066] | 0.062 | 16 / 0 of 16 | 0.09 (6003) |  |
| S5 | 16,384/2,048 | W2 | G0 / PT-BRPC-F clipped | 0.230 [0.141, 0.317] | 0.150 | 16 / 0 of 16 | 0.60 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / PT3-BRPC-F clipped | 0.150 [0.127, 0.192] | 0.166 | 16 / 0 of 16 | 0.49 (6006) |  |
| S5 | 16,384/2,048 | W5 | G0 / PT3-BRPC-F clipped | 0.240 [0.185, 0.306] | 0.247 | 16 / 0 of 16 | 0.58 (6006) |  |
| S5 | 16,384/2,048 | W1 | GM / PT3-BRPC-F clipped | 0.346 [0.271, 0.470] | 0.300 | 15 / 1 of 16 | 1.00 (6009) |  |
| S5 | 16,384/2,048 | W1 | G0 / PT3-BRPC-F clipped | 0.346 [0.271, 0.470] | 0.300 | 15 / 1 of 16 | 1.00 (6009) |  |
| S5 | 16,384/2,048 | W2 | GM / PT3-BRPC-F clipped | 0.093 [0.080, 0.111] | 0.099 | 16 / 0 of 16 | 0.25 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / PT3-BRPC-F clipped | 0.357 [0.242, 0.460] | 0.265 | 16 / 0 of 16 | 0.66 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / PT4-BRPC-F clipped | 0.174 [0.139, 0.238] | 0.214 | 16 / 0 of 16 | 0.47 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / PT4-BRPC-F clipped | 0.279 [0.219, 0.339] | 0.311 | 16 / 0 of 16 | 0.76 (6009) |  |
| S5 | 16,384/2,048 | W1 | GM / PT4-BRPC-F clipped | 0.346 [0.244, 0.511] | 0.493 | 15 / 1 of 16 | 1.32 (6002) |  |
| S5 | 16,384/2,048 | W1 | G0 / PT4-BRPC-F clipped | 0.346 [0.244, 0.511] | 0.493 | 15 / 1 of 16 | 1.32 (6002) |  |
| S5 | 16,384/2,048 | W2 | GM / PT4-BRPC-F clipped | 0.104 [0.088, 0.129] | 0.113 | 16 / 0 of 16 | 0.25 (6012) |  |
| S5 | 16,384/2,048 | W2 | G0 / PT4-BRPC-F clipped | 0.399 [0.268, 0.510] | 0.376 | 16 / 0 of 16 | 0.77 (6009) |  |
| S5 | 16,384/2,048 | W5 | GM / PH-B-BRPC-E clipped | 0.085 [0.075, 0.096] | 0.081 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / PH-B-BRPC-E clipped | 0.136 [0.102, 0.172] | 0.109 | 16 / 0 of 16 | 0.29 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / PH-B-BRPC-E clipped | 0.140 [0.104, 0.178] | 0.133 | 16 / 0 of 16 | 0.26 (6002) |  |
| S5 | 16,384/2,048 | W1 | G0 / PH-B-BRPC-E clipped | 0.140 [0.104, 0.178] | 0.133 | 16 / 0 of 16 | 0.26 (6002) |  |
| S5 | 16,384/2,048 | W2 | GM / PH-B-BRPC-E clipped | 0.048 [0.044, 0.053] | 0.045 | 16 / 0 of 16 | 0.08 (6009) |  |
| S5 | 16,384/2,048 | W2 | G0 / PH-B-BRPC-E clipped | 0.185 [0.116, 0.253] | 0.114 | 16 / 0 of 16 | 0.45 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / PH-B-BRPC-F clipped | 0.084 [0.077, 0.091] | 0.088 | 16 / 0 of 16 | 0.11 (6010) |  |
| S5 | 16,384/2,048 | W5 | G0 / PH-B-BRPC-F clipped | 0.135 [0.102, 0.174] | 0.110 | 16 / 0 of 16 | 0.35 (6000) |  |
| S5 | 16,384/2,048 | W1 | GM / PH-B-BRPC-F clipped | 0.124 [0.099, 0.155] | 0.121 | 16 / 0 of 16 | 0.26 (6010) |  |
| S5 | 16,384/2,048 | W1 | G0 / PH-B-BRPC-F clipped | 0.124 [0.099, 0.155] | 0.121 | 16 / 0 of 16 | 0.26 (6010) |  |
| S5 | 16,384/2,048 | W2 | GM / PH-B-BRPC-F clipped | 0.049 [0.045, 0.052] | 0.050 | 16 / 0 of 16 | 0.08 (6006) |  |
| S5 | 16,384/2,048 | W2 | G0 / PH-B-BRPC-F clipped | 0.187 [0.117, 0.263] | 0.110 | 16 / 0 of 16 | 0.57 (6000) |  |
| S5 | 16,384/2,048 | W5 | GM / G0 | 0.623 [0.484, 0.808] | 0.824 | 16 / 0 of 16 | 0.90 (6001) |  |
| S5 | 16,384/2,048 | W1 | GM / G0 | 1.000 [1.000, 1.000] | 1.000 | 8 / 8 of 16 | 1.00 (6015) |  |
| S5 | 16,384/2,048 | W2 | GM / G0 | 0.260 [0.188, 0.413] | 0.470 | 16 / 0 of 16 | 0.60 (6001) |  |
| S5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-E normalised | 0.164 [0.144, 0.185] | 0.182 | 16 / 0 of 16 | 0.23 (6003) | the normalised posterior mean, its own best configuration |
| S5 | 4,096/512 | W5 | GM / P1-B-BRPC-E clipped | 0.082 [0.073, 0.095] | 0.080 | 16 / 0 of 16 | 0.15 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P1-B-BRPC-E clipped | 0.125 [0.102, 0.149] | 0.099 | 16 / 0 of 16 | 0.21 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P1-B-BRPC-E clipped | 0.126 [0.092, 0.167] | 0.096 | 16 / 0 of 16 | 0.28 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P1-B-BRPC-E clipped | 0.126 [0.092, 0.167] | 0.096 | 16 / 0 of 16 | 0.28 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P1-B-BRPC-E clipped | 0.047 [0.044, 0.050] | 0.048 | 16 / 0 of 16 | 0.07 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P1-B-BRPC-E clipped | 0.174 [0.119, 0.229] | 0.115 | 16 / 0 of 16 | 0.44 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P1-C-BRPC-E clipped | 0.066 [0.059, 0.076] | 0.066 | 16 / 0 of 16 | 0.11 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P1-C-BRPC-E clipped | 0.101 [0.083, 0.117] | 0.090 | 16 / 0 of 16 | 0.15 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P1-C-BRPC-E clipped | 0.134 [0.097, 0.190] | 0.108 | 16 / 0 of 16 | 0.62 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P1-C-BRPC-E clipped | 0.134 [0.097, 0.190] | 0.108 | 16 / 0 of 16 | 0.62 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P1-C-BRPC-E clipped | 0.046 [0.041, 0.052] | 0.049 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P1-C-BRPC-E clipped | 0.172 [0.119, 0.221] | 0.120 | 16 / 0 of 16 | 0.32 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P1-BRPC-F clipped | 0.034 [0.031, 0.038] | 0.032 | 16 / 0 of 16 | 0.05 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P1-BRPC-F clipped | 0.052 [0.042, 0.063] | 0.041 | 16 / 0 of 16 | 0.11 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P1-BRPC-F clipped | 0.083 [0.062, 0.107] | 0.072 | 16 / 0 of 16 | 0.17 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P1-BRPC-F clipped | 0.083 [0.062, 0.107] | 0.072 | 16 / 0 of 16 | 0.17 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P1-BRPC-F clipped | 0.029 [0.027, 0.030] | 0.030 | 16 / 0 of 16 | 0.03 (6005) |  |
| S5 | 4,096/512 | W2 | G0 / P1-BRPC-F clipped | 0.107 [0.072, 0.140] | 0.068 | 16 / 0 of 16 | 0.28 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P1-B-BRPC-F clipped | 0.084 [0.074, 0.098] | 0.083 | 16 / 0 of 16 | 0.15 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P1-B-BRPC-F clipped | 0.127 [0.103, 0.155] | 0.112 | 16 / 0 of 16 | 0.27 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P1-B-BRPC-F clipped | 0.121 [0.087, 0.170] | 0.115 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P1-B-BRPC-F clipped | 0.121 [0.087, 0.170] | 0.115 | 16 / 0 of 16 | 0.35 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P1-B-BRPC-F clipped | 0.046 [0.043, 0.050] | 0.047 | 16 / 0 of 16 | 0.07 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P1-B-BRPC-F clipped | 0.172 [0.113, 0.233] | 0.116 | 16 / 0 of 16 | 0.50 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P1-C-BRPC-F clipped | 0.065 [0.058, 0.075] | 0.061 | 16 / 0 of 16 | 0.11 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P1-C-BRPC-F clipped | 0.099 [0.083, 0.115] | 0.090 | 16 / 0 of 16 | 0.15 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P1-C-BRPC-F clipped | 0.132 [0.092, 0.192] | 0.108 | 16 / 0 of 16 | 0.62 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P1-C-BRPC-F clipped | 0.132 [0.092, 0.192] | 0.108 | 16 / 0 of 16 | 0.62 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P1-C-BRPC-F clipped | 0.046 [0.041, 0.052] | 0.043 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P1-C-BRPC-F clipped | 0.171 [0.117, 0.224] | 0.117 | 16 / 0 of 16 | 0.37 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P3-B-BRPC-E clipped | 0.141 [0.125, 0.164] | 0.135 | 16 / 0 of 16 | 0.24 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P3-B-BRPC-E clipped | 0.215 [0.177, 0.250] | 0.187 | 16 / 0 of 16 | 0.33 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P3-B-BRPC-E clipped | 0.162 [0.115, 0.224] | 0.144 | 16 / 0 of 16 | 0.45 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P3-B-BRPC-E clipped | 0.162 [0.115, 0.224] | 0.144 | 16 / 0 of 16 | 0.45 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P3-B-BRPC-E clipped | 0.059 [0.055, 0.065] | 0.060 | 16 / 0 of 16 | 0.10 (6003) |  |
| S5 | 4,096/512 | W2 | G0 / P3-B-BRPC-E clipped | 0.222 [0.151, 0.287] | 0.150 | 16 / 0 of 16 | 0.46 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P3-C-BRPC-E clipped | 0.084 [0.073, 0.100] | 0.081 | 16 / 0 of 16 | 0.13 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P3-C-BRPC-E clipped | 0.128 [0.099, 0.160] | 0.106 | 16 / 0 of 16 | 0.27 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P3-C-BRPC-E clipped | 0.141 [0.094, 0.211] | 0.127 | 16 / 0 of 16 | 0.50 (6009) |  |
| S5 | 4,096/512 | W1 | G0 / P3-C-BRPC-E clipped | 0.141 [0.094, 0.211] | 0.127 | 16 / 0 of 16 | 0.50 (6009) |  |
| S5 | 4,096/512 | W2 | GM / P3-C-BRPC-E clipped | 0.055 [0.050, 0.061] | 0.055 | 16 / 0 of 16 | 0.08 (6001) |  |
| S5 | 4,096/512 | W2 | G0 / P3-C-BRPC-E clipped | 0.204 [0.135, 0.270] | 0.151 | 16 / 0 of 16 | 0.51 (6011) |  |
| S5 | 4,096/512 | W5 | GM / P3-BRPC-F clipped | 0.035 [0.032, 0.039] | 0.034 | 16 / 0 of 16 | 0.05 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P3-BRPC-F clipped | 0.053 [0.043, 0.064] | 0.043 | 16 / 0 of 16 | 0.11 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P3-BRPC-F clipped | 0.083 [0.063, 0.107] | 0.074 | 16 / 0 of 16 | 0.16 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P3-BRPC-F clipped | 0.083 [0.063, 0.107] | 0.074 | 16 / 0 of 16 | 0.16 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P3-BRPC-F clipped | 0.030 [0.028, 0.031] | 0.030 | 16 / 0 of 16 | 0.04 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P3-BRPC-F clipped | 0.110 [0.074, 0.145] | 0.069 | 16 / 0 of 16 | 0.28 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P3-B-BRPC-F clipped | 0.144 [0.127, 0.168] | 0.140 | 16 / 0 of 16 | 0.24 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P3-B-BRPC-F clipped | 0.219 [0.184, 0.252] | 0.221 | 16 / 0 of 16 | 0.32 (6003) |  |
| S5 | 4,096/512 | W1 | GM / P3-B-BRPC-F clipped | 0.178 [0.127, 0.248] | 0.153 | 16 / 0 of 16 | 0.45 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P3-B-BRPC-F clipped | 0.178 [0.127, 0.248] | 0.153 | 16 / 0 of 16 | 0.45 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P3-B-BRPC-F clipped | 0.060 [0.055, 0.067] | 0.060 | 16 / 0 of 16 | 0.12 (6013) |  |
| S5 | 4,096/512 | W2 | G0 / P3-B-BRPC-F clipped | 0.225 [0.155, 0.288] | 0.162 | 16 / 0 of 16 | 0.43 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P3-C-BRPC-F clipped | 0.086 [0.074, 0.101] | 0.088 | 16 / 0 of 16 | 0.13 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P3-C-BRPC-F clipped | 0.130 [0.102, 0.163] | 0.113 | 16 / 0 of 16 | 0.27 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P3-C-BRPC-F clipped | 0.141 [0.094, 0.210] | 0.127 | 16 / 0 of 16 | 0.44 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P3-C-BRPC-F clipped | 0.141 [0.094, 0.210] | 0.127 | 16 / 0 of 16 | 0.44 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P3-C-BRPC-F clipped | 0.057 [0.052, 0.063] | 0.057 | 16 / 0 of 16 | 0.08 (6001) |  |
| S5 | 4,096/512 | W2 | G0 / P3-C-BRPC-F clipped | 0.212 [0.139, 0.285] | 0.156 | 16 / 0 of 16 | 0.52 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P4-B-BRPC-E clipped | 0.165 [0.144, 0.188] | 0.164 | 16 / 0 of 16 | 0.23 (6003) |  |
| S5 | 4,096/512 | W5 | G0 / P4-B-BRPC-E clipped | 0.251 [0.201, 0.302] | 0.232 | 16 / 0 of 16 | 0.52 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P4-B-BRPC-E clipped | 0.179 [0.139, 0.217] | 0.174 | 16 / 0 of 16 | 0.27 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P4-B-BRPC-E clipped | 0.178 [0.139, 0.217] | 0.174 | 16 / 0 of 16 | 0.27 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P4-B-BRPC-E clipped | 0.068 [0.061, 0.077] | 0.067 | 16 / 0 of 16 | 0.10 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / P4-B-BRPC-E clipped | 0.253 [0.168, 0.333] | 0.193 | 16 / 0 of 16 | 0.65 (6011) |  |
| S5 | 4,096/512 | W5 | GM / P4-C-BRPC-E clipped | 0.089 [0.078, 0.102] | 0.091 | 16 / 0 of 16 | 0.13 (6004) |  |
| S5 | 4,096/512 | W5 | G0 / P4-C-BRPC-E clipped | 0.135 [0.108, 0.165] | 0.140 | 16 / 0 of 16 | 0.31 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P4-C-BRPC-E clipped | 0.140 [0.098, 0.195] | 0.126 | 16 / 0 of 16 | 0.99 (6007) |  |
| S5 | 4,096/512 | W1 | G0 / P4-C-BRPC-E clipped | 0.140 [0.098, 0.195] | 0.126 | 16 / 0 of 16 | 0.99 (6007) |  |
| S5 | 4,096/512 | W2 | GM / P4-C-BRPC-E clipped | 0.054 [0.048, 0.062] | 0.054 | 16 / 0 of 16 | 0.09 (6011) |  |
| S5 | 4,096/512 | W2 | G0 / P4-C-BRPC-E clipped | 0.200 [0.131, 0.267] | 0.153 | 16 / 0 of 16 | 0.62 (6011) |  |
| S5 | 4,096/512 | W5 | GM / P4-BRPC-F clipped | 0.034 [0.031, 0.039] | 0.033 | 16 / 0 of 16 | 0.05 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / P4-BRPC-F clipped | 0.052 [0.042, 0.064] | 0.042 | 16 / 0 of 16 | 0.12 (6000) |  |
| S5 | 4,096/512 | W1 | GM / P4-BRPC-F clipped | 0.082 [0.061, 0.106] | 0.069 | 16 / 0 of 16 | 0.17 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / P4-BRPC-F clipped | 0.082 [0.061, 0.106] | 0.069 | 16 / 0 of 16 | 0.17 (6010) |  |
| S5 | 4,096/512 | W2 | GM / P4-BRPC-F clipped | 0.029 [0.027, 0.031] | 0.029 | 16 / 0 of 16 | 0.04 (6012) |  |
| S5 | 4,096/512 | W2 | G0 / P4-BRPC-F clipped | 0.108 [0.072, 0.143] | 0.068 | 16 / 0 of 16 | 0.29 (6000) |  |
| S5 | 4,096/512 | W5 | GM / P4-B-BRPC-F clipped | 0.165 [0.149, 0.181] | 0.159 | 16 / 0 of 16 | 0.23 (6003) |  |
| S5 | 4,096/512 | W5 | G0 / P4-B-BRPC-F clipped | 0.251 [0.204, 0.301] | 0.224 | 16 / 0 of 16 | 0.52 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P4-B-BRPC-F clipped | 0.166 [0.126, 0.204] | 0.182 | 16 / 0 of 16 | 0.46 (6015) |  |
| S5 | 4,096/512 | W1 | G0 / P4-B-BRPC-F clipped | 0.166 [0.126, 0.204] | 0.182 | 16 / 0 of 16 | 0.45 (6015) |  |
| S5 | 4,096/512 | W2 | GM / P4-B-BRPC-F clipped | 0.068 [0.061, 0.079] | 0.077 | 16 / 0 of 16 | 0.10 (6001) |  |
| S5 | 4,096/512 | W2 | G0 / P4-B-BRPC-F clipped | 0.255 [0.172, 0.336] | 0.198 | 16 / 0 of 16 | 0.65 (6011) |  |
| S5 | 4,096/512 | W5 | GM / P4-C-BRPC-F clipped | 0.089 [0.078, 0.102] | 0.091 | 16 / 0 of 16 | 0.13 (6004) |  |
| S5 | 4,096/512 | W5 | G0 / P4-C-BRPC-F clipped | 0.135 [0.108, 0.164] | 0.140 | 16 / 0 of 16 | 0.31 (6011) |  |
| S5 | 4,096/512 | W1 | GM / P4-C-BRPC-F clipped | 0.140 [0.098, 0.195] | 0.126 | 16 / 0 of 16 | 0.99 (6007) |  |
| S5 | 4,096/512 | W1 | G0 / P4-C-BRPC-F clipped | 0.140 [0.098, 0.195] | 0.126 | 16 / 0 of 16 | 0.99 (6007) |  |
| S5 | 4,096/512 | W2 | GM / P4-C-BRPC-F clipped | 0.054 [0.048, 0.062] | 0.054 | 16 / 0 of 16 | 0.09 (6011) |  |
| S5 | 4,096/512 | W2 | G0 / P4-C-BRPC-F clipped | 0.200 [0.131, 0.267] | 0.153 | 16 / 0 of 16 | 0.62 (6011) |  |
| S5 | 4,096/512 | W5 | GM / PT-BRPC-E clipped | 0.073 [0.063, 0.086] | 0.065 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / PT-BRPC-E clipped | 0.111 [0.088, 0.133] | 0.107 | 16 / 0 of 16 | 0.19 (6000) |  |
| S5 | 4,096/512 | W1 | GM / PT-BRPC-E clipped | 0.165 [0.120, 0.224] | 0.153 | 16 / 0 of 16 | 0.41 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / PT-BRPC-E clipped | 0.165 [0.120, 0.224] | 0.152 | 16 / 0 of 16 | 0.41 (6010) |  |
| S5 | 4,096/512 | W2 | GM / PT-BRPC-E clipped | 0.060 [0.054, 0.066] | 0.060 | 16 / 0 of 16 | 0.09 (6003) |  |
| S5 | 4,096/512 | W2 | G0 / PT-BRPC-E clipped | 0.222 [0.145, 0.295] | 0.156 | 16 / 0 of 16 | 0.52 (6000) |  |
| S5 | 4,096/512 | W5 | GM / PT-BRPC-F clipped | 0.073 [0.063, 0.086] | 0.065 | 16 / 0 of 16 | 0.14 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / PT-BRPC-F clipped | 0.111 [0.088, 0.133] | 0.107 | 16 / 0 of 16 | 0.19 (6000) |  |
| S5 | 4,096/512 | W1 | GM / PT-BRPC-F clipped | 0.165 [0.120, 0.224] | 0.153 | 16 / 0 of 16 | 0.41 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / PT-BRPC-F clipped | 0.165 [0.120, 0.224] | 0.152 | 16 / 0 of 16 | 0.41 (6010) |  |
| S5 | 4,096/512 | W2 | GM / PT-BRPC-F clipped | 0.060 [0.054, 0.066] | 0.060 | 16 / 0 of 16 | 0.09 (6003) |  |
| S5 | 4,096/512 | W2 | G0 / PT-BRPC-F clipped | 0.222 [0.145, 0.295] | 0.156 | 16 / 0 of 16 | 0.52 (6000) |  |
| S5 | 4,096/512 | W5 | GM / PT3-BRPC-F clipped | 0.151 [0.123, 0.201] | 0.164 | 16 / 0 of 16 | 0.49 (6006) |  |
| S5 | 4,096/512 | W5 | G0 / PT3-BRPC-F clipped | 0.229 [0.187, 0.281] | 0.243 | 16 / 0 of 16 | 0.58 (6006) |  |
| S5 | 4,096/512 | W1 | GM / PT3-BRPC-F clipped | 0.344 [0.230, 0.516] | 0.334 | 15 / 1 of 16 | 1.09 (6009) |  |
| S5 | 4,096/512 | W1 | G0 / PT3-BRPC-F clipped | 0.344 [0.230, 0.516] | 0.334 | 15 / 1 of 16 | 1.09 (6009) |  |
| S5 | 4,096/512 | W2 | GM / PT3-BRPC-F clipped | 0.092 [0.080, 0.111] | 0.102 | 16 / 0 of 16 | 0.24 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / PT3-BRPC-F clipped | 0.345 [0.249, 0.431] | 0.280 | 16 / 0 of 16 | 0.57 (6000) |  |
| S5 | 4,096/512 | W5 | GM / PT4-BRPC-F clipped | 0.175 [0.137, 0.244] | 0.216 | 16 / 0 of 16 | 0.55 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / PT4-BRPC-F clipped | 0.266 [0.219, 0.332] | 0.295 | 16 / 0 of 16 | 0.80 (6009) |  |
| S5 | 4,096/512 | W1 | GM / PT4-BRPC-F clipped | 0.344 [0.229, 0.508] | 0.528 | 16 / 0 of 16 | 0.85 (6013) |  |
| S5 | 4,096/512 | W1 | G0 / PT4-BRPC-F clipped | 0.344 [0.229, 0.508] | 0.528 | 16 / 0 of 16 | 0.85 (6013) |  |
| S5 | 4,096/512 | W2 | GM / PT4-BRPC-F clipped | 0.103 [0.088, 0.129] | 0.112 | 16 / 0 of 16 | 0.25 (6012) |  |
| S5 | 4,096/512 | W2 | G0 / PT4-BRPC-F clipped | 0.387 [0.277, 0.475] | 0.373 | 16 / 0 of 16 | 0.80 (6009) |  |
| S5 | 4,096/512 | W5 | GM / PH-B-BRPC-E clipped | 0.085 [0.075, 0.100] | 0.081 | 16 / 0 of 16 | 0.16 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / PH-B-BRPC-E clipped | 0.129 [0.104, 0.155] | 0.108 | 16 / 0 of 16 | 0.23 (6000) |  |
| S5 | 4,096/512 | W1 | GM / PH-B-BRPC-E clipped | 0.139 [0.100, 0.184] | 0.122 | 16 / 0 of 16 | 0.31 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / PH-B-BRPC-E clipped | 0.139 [0.100, 0.184] | 0.122 | 16 / 0 of 16 | 0.31 (6010) |  |
| S5 | 4,096/512 | W2 | GM / PH-B-BRPC-E clipped | 0.048 [0.044, 0.053] | 0.045 | 16 / 0 of 16 | 0.08 (6009) |  |
| S5 | 4,096/512 | W2 | G0 / PH-B-BRPC-E clipped | 0.179 [0.121, 0.236] | 0.128 | 16 / 0 of 16 | 0.40 (6009) |  |
| S5 | 4,096/512 | W5 | GM / PH-B-BRPC-F clipped | 0.084 [0.076, 0.096] | 0.086 | 16 / 0 of 16 | 0.13 (6010) |  |
| S5 | 4,096/512 | W5 | G0 / PH-B-BRPC-F clipped | 0.128 [0.103, 0.156] | 0.109 | 16 / 0 of 16 | 0.27 (6000) |  |
| S5 | 4,096/512 | W1 | GM / PH-B-BRPC-F clipped | 0.123 [0.091, 0.168] | 0.112 | 16 / 0 of 16 | 0.31 (6010) |  |
| S5 | 4,096/512 | W1 | G0 / PH-B-BRPC-F clipped | 0.123 [0.091, 0.168] | 0.112 | 16 / 0 of 16 | 0.31 (6010) |  |
| S5 | 4,096/512 | W2 | GM / PH-B-BRPC-F clipped | 0.049 [0.046, 0.052] | 0.049 | 16 / 0 of 16 | 0.08 (6006) |  |
| S5 | 4,096/512 | W2 | G0 / PH-B-BRPC-F clipped | 0.181 [0.121, 0.243] | 0.118 | 16 / 0 of 16 | 0.50 (6000) |  |
| S5 | 4,096/512 | W5 | GM / G0 | 0.658 [0.548, 0.802] | 0.792 | 16 / 0 of 16 | 0.95 (6010) |  |
| S5 | 4,096/512 | W1 | GM / G0 | 1.000 [1.000, 1.001] | 1.000 | 8 / 8 of 16 | 1.01 (6015) |  |
| S5 | 4,096/512 | W2 | GM / G0 | 0.268 [0.203, 0.400] | 0.453 | 16 / 0 of 16 | 0.58 (6005) |  |
| S5 | 4,096/512 | W5 | GM / P4-B-BRPC-E normalised | 0.165 [0.144, 0.188] | 0.164 | 16 / 0 of 16 | 0.23 (6003) | the normalised posterior mean, its own best configuration |

### D5

GM at 16,384/2,048: P* = P4-BRPC-F clipped, W5 RMSE 0.300. GM / P* 0.734 [0.544, 1.023]; beside it, GM / PH-B-BRPC-F clipped, the best configuration with 1,024 particles (0.527): 0.417 [0.368, 0.475]. GM / P* 0.734 = tracking G0 / P* 0.991 x borrowing GM / G0 0.741.

Simulator evaluations counted per batch after segment 1: P* 49,152, PH-B-BRPC-F clipped 11,605; GM 20,048 forward calls and 832 with derivatives, the other counters in section C.

GM at 4,096/512: P* = P4-BRPC-F clipped, W5 RMSE 0.300. GM / P* 0.779 [0.575, 1.091]; beside it, GM / PH-B-BRPC-F clipped, the best configuration with 1,024 particles (0.527): 0.443 [0.386, 0.511]. GM / P* 0.779 = tracking G0 / P* 1.030 x borrowing GM / G0 0.756.

Simulator evaluations counted per batch after segment 1: P* 49,152, PH-B-BRPC-F clipped 11,605; GM 6,283 forward calls and 832 with derivatives, the other counters in section C.

| configuration | run | RMSE W5 | RMSE W5 clipped | W1 | W1 clipped | W2 | W2 clipped | W5 normalised | mass outside the box | support, median / largest | restarts per stream | evaluations per batch |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| prior mean | constant guess | 0.466 | 0.466 | 0.468 | 0.468 | 0.466 | 0.466 | - | - | - | - | - |
| family mean | constant guess | 0.300 | 0.300 | 0.299 | 0.299 | 0.300 | 0.300 | - | - | - | - | - |
| P1-BRPC-E | is P1-BRPC-F | 1.285 | 0.941 | 1.031 | 0.874 | 1.357 | 0.980 | 1.285 | 0.704 | 20 / 20 | 0.0 | 3,072 |
| P1-B-BRPC-E | own run | 0.744 | 0.725 | 0.818 | 0.805 | 0.749 | 0.734 | 0.744 | 0.224 | 40 / 380 | 27.8 | 8,640 |
| P1-C-BRPC-E | own run | 0.825 | 0.792 | 0.829 | 0.813 | 0.817 | 0.798 | 0.825 | 0.315 | 80 / 620 | 21.1 | 3,072 |
| P1-BRPC-F | own run | 1.285 | 0.941 | 1.031 | 0.874 | 1.357 | 0.980 | 1.285 | 0.704 | 20 / 20 | 0.0 | 3,072 |
| P1-B-BRPC-F | own run | 0.763 | 0.720 | 0.799 | 0.765 | 0.788 | 0.751 | 0.763 | 0.285 | 60 / 128 | 21.4 | 9,880 |
| P1-C-BRPC-F | own run | 0.858 | 0.812 | 0.845 | 0.814 | 0.846 | 0.816 | 0.858 | 0.357 | 20 / 20 | 17.9 | 3,072 |
| P2-BRPC-E | is P2-BRPC-F | 0.994 | 0.734 | 0.876 | 0.709 | 1.046 | 0.777 | 0.994 | 0.527 | 20 / 20 | 0.0 | 3,072 |
| P2-B-BRPC-E | own run | 0.548 | 0.537 | 0.611 | 0.596 | 0.607 | 0.599 | 0.548 | 0.142 | 100 / 2400 | 17.3 | 11,177 |
| P2-C-BRPC-E | own run | 0.678 | 0.655 | 0.736 | 0.716 | 0.666 | 0.660 | 0.678 | 0.229 | 100 / 440 | 16.7 | 3,072 |
| P2-BRPC-F | own run | 0.994 | 0.734 | 0.876 | 0.709 | 1.046 | 0.777 | 0.994 | 0.527 | 20 / 20 | 0.0 | 3,072 |
| P2-B-BRPC-F | own run | 0.627 | 0.584 | 0.597 | 0.573 | 0.691 | 0.646 | 0.627 | 0.209 | 80 / 128 | 13.9 | 11,678 |
| P2-C-BRPC-F | own run | 0.725 | 0.693 | 0.715 | 0.706 | 0.722 | 0.701 | 0.725 | 0.278 | 20 / 20 | 15.8 | 3,072 |
| P3-B-BRPC-E | own run | 0.369 | 0.362 | 0.440 | 0.439 | 0.437 | 0.434 | 0.369 | 0.077 | 120 / 1240 | 11.9 | 94,570 |
| P3-C-BRPC-E | own run | 0.546 | 0.524 | 0.558 | 0.555 | 0.579 | 0.577 | 0.546 | 0.151 | 100 / 440 | 16.1 | 24,576 |
| P3-BRPC-F | own run | 0.686 | 0.498 | 0.632 | 0.505 | 0.731 | 0.553 | 0.686 | 0.230 | 20 / 20 | 0.0 | 24,576 |
| P3-B-BRPC-F | own run | 0.350 | 0.341 | 0.443 | 0.439 | 0.455 | 0.449 | 0.350 | 0.072 | 100 / 128 | 10.0 | 98,384 |
| P3-C-BRPC-F | own run | 0.541 | 0.520 | 0.601 | 0.591 | 0.584 | 0.575 | 0.541 | 0.156 | 20 / 20 | 16.3 | 24,576 |
| P4-B-BRPC-E | own run | 0.327 | 0.320 | 0.459 | 0.456 | 0.430 | 0.425 | 0.327 | 0.052 | 120 / 2120 | 11.2 | 189,959 |
| P4-C-BRPC-E | own run | 0.517 | 0.495 | 0.618 | 0.608 | 0.572 | 0.566 | 0.517 | 0.146 | 100 / 440 | 16.6 | 49,152 |
| P4-BRPC-F (*) | own run | 0.345 | 0.300 | 0.308 | 0.307 | 0.446 | 0.396 | 0.345 | 0.090 | 20 / 20 | 0.0 | 49,152 |
| P4-B-BRPC-F | own run | 0.323 | 0.317 | 0.437 | 0.437 | 0.431 | 0.425 | 0.323 | 0.056 | 100 / 128 | 9.4 | 196,667 |
| P4-C-BRPC-F | own run | 0.525 | 0.496 | 0.616 | 0.606 | 0.570 | 0.557 | 0.525 | 0.150 | 20 / 20 | 16.6 | 49,152 |
| PT-BRPC-E | own run | 0.666 | 0.641 | 0.637 | 0.636 | 0.658 | 0.657 | 0.666 | 0.238 | 110 / 200 | 14.0 | 3,072 |
| PT-BRPC-F | own run | 0.666 | 0.641 | 0.637 | 0.636 | 0.658 | 0.657 | 0.666 | 0.238 | 20 / 20 | 14.0 | 3,072 |
| PT3-BRPC-F | own run | 0.448 | 0.433 | 0.559 | 0.559 | 0.536 | 0.536 | 0.448 | 0.115 | 20 / 20 | 14.0 | 24,576 |
| PT4-BRPC-F | own run | 0.432 | 0.420 | 0.573 | 0.573 | 0.538 | 0.538 | 0.432 | 0.097 | 20 / 20 | 14.0 | 49,152 |
| PH-B-BRPC-E | own run | 0.558 | 0.545 | 0.591 | 0.584 | 0.597 | 0.590 | 0.558 | 0.164 | 100 / 1820 | 18.1 | 11,033 |
| PH-B-BRPC-F | own run | 0.560 | 0.527 | 0.576 | 0.554 | 0.619 | 0.590 | 0.560 | 0.169 | 60 / 128 | 14.2 | 11,605 |

Ratios against the clipped reading, which is never the worse one, of every configuration with a run of its own (report.json has both readings):

| cell | stay / jump points | window | ratio | RMSE ratio [95 %] | per-stream median | better / worse of n | worst stream | note |
|---|---|---|---|---|---|---|---|---|
| D5 | 16,384/2,048 | W5 | GM / P1-B-BRPC-E clipped | 0.304 [0.267, 0.344] | 0.290 | 16 / 0 of 16 | 0.49 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P1-B-BRPC-E clipped | 0.410 [0.369, 0.461] | 0.389 | 16 / 0 of 16 | 0.69 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P1-B-BRPC-E clipped | 0.607 [0.527, 0.686] | 0.610 | 16 / 0 of 16 | 0.92 (6008) |  |
| D5 | 16,384/2,048 | W1 | G0 / P1-B-BRPC-E clipped | 0.624 [0.557, 0.695] | 0.615 | 16 / 0 of 16 | 0.97 (6008) |  |
| D5 | 16,384/2,048 | W2 | GM / P1-B-BRPC-E clipped | 0.336 [0.260, 0.413] | 0.299 | 16 / 0 of 16 | 0.61 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P1-B-BRPC-E clipped | 0.592 [0.542, 0.646] | 0.581 | 15 / 1 of 16 | 1.19 (6002) |  |
| D5 | 16,384/2,048 | W5 | GM / P1-C-BRPC-E clipped | 0.278 [0.246, 0.313] | 0.262 | 16 / 0 of 16 | 0.46 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P1-C-BRPC-E clipped | 0.375 [0.337, 0.421] | 0.369 | 16 / 0 of 16 | 0.66 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P1-C-BRPC-E clipped | 0.600 [0.509, 0.699] | 0.642 | 15 / 1 of 16 | 1.28 (6008) |  |
| D5 | 16,384/2,048 | W1 | G0 / P1-C-BRPC-E clipped | 0.618 [0.543, 0.707] | 0.648 | 15 / 1 of 16 | 1.35 (6008) |  |
| D5 | 16,384/2,048 | W2 | GM / P1-C-BRPC-E clipped | 0.310 [0.241, 0.369] | 0.309 | 16 / 0 of 16 | 0.48 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P1-C-BRPC-E clipped | 0.545 [0.490, 0.604] | 0.570 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W5 | GM / P1-BRPC-F clipped | 0.234 [0.186, 0.297] | 0.247 | 14 / 2 of 16 | 1.24 (6012) |  |
| D5 | 16,384/2,048 | W5 | G0 / P1-BRPC-F clipped | 0.316 [0.251, 0.398] | 0.322 | 14 / 2 of 16 | 2.31 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / P1-BRPC-F clipped | 0.559 [0.434, 0.720] | 0.684 | 13 / 3 of 16 | 1.66 (6012) |  |
| D5 | 16,384/2,048 | W1 | G0 / P1-BRPC-F clipped | 0.575 [0.456, 0.729] | 0.684 | 13 / 3 of 16 | 2.18 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P1-BRPC-F clipped | 0.252 [0.185, 0.330] | 0.209 | 16 / 0 of 16 | 0.98 (6012) |  |
| D5 | 16,384/2,048 | W2 | G0 / P1-BRPC-F clipped | 0.443 [0.373, 0.538] | 0.460 | 13 / 3 of 16 | 1.58 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P1-B-BRPC-F clipped | 0.306 [0.276, 0.339] | 0.289 | 16 / 0 of 16 | 0.45 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P1-B-BRPC-F clipped | 0.413 [0.377, 0.456] | 0.386 | 16 / 0 of 16 | 0.64 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P1-B-BRPC-F clipped | 0.638 [0.566, 0.713] | 0.618 | 15 / 1 of 16 | 1.10 (6001) |  |
| D5 | 16,384/2,048 | W1 | G0 / P1-B-BRPC-F clipped | 0.656 [0.592, 0.724] | 0.627 | 15 / 1 of 16 | 1.10 (6001) |  |
| D5 | 16,384/2,048 | W2 | GM / P1-B-BRPC-F clipped | 0.329 [0.259, 0.395] | 0.275 | 16 / 0 of 16 | 0.58 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P1-B-BRPC-F clipped | 0.579 [0.538, 0.624] | 0.584 | 16 / 0 of 16 | 0.78 (6000) |  |
| D5 | 16,384/2,048 | W5 | GM / P1-C-BRPC-F clipped | 0.271 [0.243, 0.301] | 0.256 | 16 / 0 of 16 | 0.40 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P1-C-BRPC-F clipped | 0.366 [0.328, 0.407] | 0.352 | 16 / 0 of 16 | 0.57 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P1-C-BRPC-F clipped | 0.600 [0.519, 0.689] | 0.617 | 16 / 0 of 16 | 0.95 (6008) |  |
| D5 | 16,384/2,048 | W1 | G0 / P1-C-BRPC-F clipped | 0.617 [0.541, 0.704] | 0.632 | 16 / 0 of 16 | 1.00 (6008) |  |
| D5 | 16,384/2,048 | W2 | GM / P1-C-BRPC-F clipped | 0.303 [0.235, 0.364] | 0.256 | 16 / 0 of 16 | 0.57 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P1-C-BRPC-F clipped | 0.533 [0.484, 0.575] | 0.536 | 16 / 0 of 16 | 0.68 (6009) |  |
| D5 | 16,384/2,048 | W5 | GM / P2-B-BRPC-E clipped | 0.410 [0.361, 0.463] | 0.429 | 16 / 0 of 16 | 0.67 (6012) |  |
| D5 | 16,384/2,048 | W5 | G0 / P2-B-BRPC-E clipped | 0.554 [0.494, 0.617] | 0.562 | 15 / 1 of 16 | 1.25 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / P2-B-BRPC-E clipped | 0.818 [0.725, 0.938] | 0.773 | 10 / 6 of 16 | 1.97 (6012) |  |
| D5 | 16,384/2,048 | W1 | G0 / P2-B-BRPC-E clipped | 0.842 [0.752, 0.955] | 0.805 | 10 / 6 of 16 | 2.60 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P2-B-BRPC-E clipped | 0.412 [0.312, 0.520] | 0.327 | 16 / 0 of 16 | 0.91 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P2-B-BRPC-E clipped | 0.726 [0.656, 0.804] | 0.701 | 14 / 2 of 16 | 1.19 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P2-C-BRPC-E clipped | 0.336 [0.297, 0.380] | 0.327 | 16 / 0 of 16 | 0.53 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P2-C-BRPC-E clipped | 0.454 [0.405, 0.511] | 0.432 | 16 / 0 of 16 | 0.75 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P2-C-BRPC-E clipped | 0.682 [0.591, 0.776] | 0.686 | 15 / 1 of 16 | 1.13 (6007) |  |
| D5 | 16,384/2,048 | W1 | G0 / P2-C-BRPC-E clipped | 0.702 [0.621, 0.788] | 0.713 | 15 / 1 of 16 | 1.13 (6007) |  |
| D5 | 16,384/2,048 | W2 | GM / P2-C-BRPC-E clipped | 0.374 [0.296, 0.446] | 0.337 | 16 / 0 of 16 | 0.65 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P2-C-BRPC-E clipped | 0.658 [0.609, 0.707] | 0.646 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W5 | GM / P2-BRPC-F clipped | 0.300 [0.240, 0.399] | 0.283 | 11 / 5 of 16 | 1.42 (6002) |  |
| D5 | 16,384/2,048 | W5 | G0 / P2-BRPC-F clipped | 0.405 [0.318, 0.551] | 0.361 | 10 / 6 of 16 | 2.57 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / P2-BRPC-F clipped | 0.689 [0.537, 0.930] | 0.925 | 8 / 8 of 16 | 2.10 (6000) |  |
| D5 | 16,384/2,048 | W1 | G0 / P2-BRPC-F clipped | 0.709 [0.560, 0.951] | 0.911 | 8 / 8 of 16 | 2.23 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P2-BRPC-F clipped | 0.318 [0.241, 0.410] | 0.331 | 15 / 1 of 16 | 1.07 (6012) |  |
| D5 | 16,384/2,048 | W2 | G0 / P2-BRPC-F clipped | 0.560 [0.462, 0.718] | 0.555 | 10 / 6 of 16 | 1.74 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P2-B-BRPC-F clipped | 0.377 [0.329, 0.435] | 0.373 | 16 / 0 of 16 | 0.70 (6015) |  |
| D5 | 16,384/2,048 | W5 | G0 / P2-B-BRPC-F clipped | 0.509 [0.446, 0.580] | 0.522 | 16 / 0 of 16 | 0.89 (6002) |  |
| D5 | 16,384/2,048 | W1 | GM / P2-B-BRPC-F clipped | 0.852 [0.711, 1.008] | 0.951 | 9 / 7 of 16 | 2.54 (6002) |  |
| D5 | 16,384/2,048 | W1 | G0 / P2-B-BRPC-F clipped | 0.877 [0.739, 1.034] | 0.924 | 9 / 7 of 16 | 2.48 (6002) |  |
| D5 | 16,384/2,048 | W2 | GM / P2-B-BRPC-F clipped | 0.383 [0.289, 0.475] | 0.331 | 16 / 0 of 16 | 0.84 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P2-B-BRPC-F clipped | 0.673 [0.602, 0.754] | 0.700 | 15 / 1 of 16 | 1.18 (6002) |  |
| D5 | 16,384/2,048 | W5 | GM / P2-C-BRPC-F clipped | 0.318 [0.278, 0.363] | 0.298 | 16 / 0 of 16 | 0.54 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P2-C-BRPC-F clipped | 0.429 [0.387, 0.481] | 0.408 | 16 / 0 of 16 | 0.76 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P2-C-BRPC-F clipped | 0.692 [0.579, 0.818] | 0.663 | 14 / 2 of 16 | 1.43 (6007) |  |
| D5 | 16,384/2,048 | W1 | G0 / P2-C-BRPC-F clipped | 0.712 [0.613, 0.833] | 0.669 | 14 / 2 of 16 | 1.44 (6008) |  |
| D5 | 16,384/2,048 | W2 | GM / P2-C-BRPC-F clipped | 0.352 [0.281, 0.418] | 0.318 | 16 / 0 of 16 | 0.60 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P2-C-BRPC-F clipped | 0.620 [0.575, 0.661] | 0.642 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W5 | GM / P3-B-BRPC-E clipped | 0.608 [0.535, 0.693] | 0.556 | 15 / 1 of 16 | 1.28 (6002) |  |
| D5 | 16,384/2,048 | W5 | G0 / P3-B-BRPC-E clipped | 0.822 [0.740, 0.914] | 0.807 | 13 / 3 of 16 | 1.86 (6002) |  |
| D5 | 16,384/2,048 | W1 | GM / P3-B-BRPC-E clipped | 1.111 [0.946, 1.327] | 1.093 | 7 / 9 of 16 | 3.40 (6002) |  |
| D5 | 16,384/2,048 | W1 | G0 / P3-B-BRPC-E clipped | 1.143 [0.992, 1.348] | 1.102 | 6 / 10 of 16 | 3.33 (6002) |  |
| D5 | 16,384/2,048 | W2 | GM / P3-B-BRPC-E clipped | 0.569 [0.455, 0.678] | 0.497 | 15 / 1 of 16 | 1.02 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P3-B-BRPC-E clipped | 1.001 [0.956, 1.053] | 1.027 | 6 / 10 of 16 | 1.30 (6002) |  |
| D5 | 16,384/2,048 | W5 | GM / P3-C-BRPC-E clipped | 0.420 [0.367, 0.471] | 0.448 | 16 / 0 of 16 | 0.56 (6011) |  |
| D5 | 16,384/2,048 | W5 | G0 / P3-C-BRPC-E clipped | 0.567 [0.501, 0.632] | 0.599 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P3-C-BRPC-E clipped | 0.880 [0.745, 1.011] | 0.900 | 10 / 6 of 16 | 1.44 (6006) |  |
| D5 | 16,384/2,048 | W1 | G0 / P3-C-BRPC-E clipped | 0.906 [0.795, 1.028] | 0.915 | 12 / 4 of 16 | 1.47 (6006) |  |
| D5 | 16,384/2,048 | W2 | GM / P3-C-BRPC-E clipped | 0.428 [0.335, 0.523] | 0.377 | 16 / 0 of 16 | 0.87 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P3-C-BRPC-E clipped | 0.754 [0.692, 0.818] | 0.733 | 14 / 2 of 16 | 1.06 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P3-BRPC-F clipped | 0.442 [0.299, 0.856] | 1.065 | 8 / 8 of 16 | 1.94 (6015) |  |
| D5 | 16,384/2,048 | W5 | G0 / P3-BRPC-F clipped | 0.597 [0.402, 1.171] | 1.444 | 6 / 10 of 16 | 2.79 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / P3-BRPC-F clipped | 0.967 [0.725, 1.560] | 1.612 | 5 / 11 of 16 | 2.36 (6000) |  |
| D5 | 16,384/2,048 | W1 | G0 / P3-BRPC-F clipped | 0.995 [0.745, 1.639] | 1.620 | 4 / 12 of 16 | 2.46 (6000) |  |
| D5 | 16,384/2,048 | W2 | GM / P3-BRPC-F clipped | 0.447 [0.295, 0.727] | 0.644 | 13 / 3 of 16 | 1.59 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P3-BRPC-F clipped | 0.786 [0.571, 1.241] | 1.409 | 6 / 10 of 16 | 1.88 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P3-B-BRPC-F clipped | 0.645 [0.553, 0.765] | 0.665 | 13 / 3 of 16 | 1.42 (6002) |  |
| D5 | 16,384/2,048 | W5 | G0 / P3-B-BRPC-F clipped | 0.871 [0.746, 1.035] | 0.819 | 10 / 6 of 16 | 2.07 (6002) |  |
| D5 | 16,384/2,048 | W1 | GM / P3-B-BRPC-F clipped | 1.112 [0.962, 1.298] | 1.171 | 6 / 10 of 16 | 2.47 (6002) |  |
| D5 | 16,384/2,048 | W1 | G0 / P3-B-BRPC-F clipped | 1.144 [0.994, 1.338] | 1.159 | 5 / 11 of 16 | 2.52 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P3-B-BRPC-F clipped | 0.550 [0.441, 0.649] | 0.490 | 16 / 0 of 16 | 0.91 (6012) |  |
| D5 | 16,384/2,048 | W2 | G0 / P3-B-BRPC-F clipped | 0.967 [0.892, 1.054] | 0.940 | 10 / 6 of 16 | 1.47 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P3-C-BRPC-F clipped | 0.424 [0.380, 0.472] | 0.397 | 16 / 0 of 16 | 0.65 (6015) |  |
| D5 | 16,384/2,048 | W5 | G0 / P3-C-BRPC-F clipped | 0.572 [0.522, 0.627] | 0.561 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P3-C-BRPC-F clipped | 0.827 [0.718, 0.939] | 0.827 | 11 / 5 of 16 | 1.28 (6008) |  |
| D5 | 16,384/2,048 | W1 | G0 / P3-C-BRPC-F clipped | 0.851 [0.755, 0.959] | 0.865 | 11 / 5 of 16 | 1.34 (6008) |  |
| D5 | 16,384/2,048 | W2 | GM / P3-C-BRPC-F clipped | 0.430 [0.345, 0.509] | 0.393 | 16 / 0 of 16 | 0.77 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P3-C-BRPC-F clipped | 0.756 [0.717, 0.792] | 0.750 | 16 / 0 of 16 | 0.88 (6015) |  |
| D5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-E clipped | 0.687 [0.603, 0.774] | 0.695 | 15 / 1 of 16 | 1.29 (6002) |  |
| D5 | 16,384/2,048 | W5 | G0 / P4-B-BRPC-E clipped | 0.928 [0.824, 1.041] | 0.886 | 10 / 6 of 16 | 1.88 (6002) |  |
| D5 | 16,384/2,048 | W1 | GM / P4-B-BRPC-E clipped | 1.071 [0.905, 1.271] | 1.113 | 7 / 9 of 16 | 1.86 (6005) |  |
| D5 | 16,384/2,048 | W1 | G0 / P4-B-BRPC-E clipped | 1.102 [0.954, 1.296] | 1.119 | 7 / 9 of 16 | 2.38 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P4-B-BRPC-E clipped | 0.580 [0.460, 0.699] | 0.496 | 16 / 0 of 16 | 0.94 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P4-B-BRPC-E clipped | 1.021 [0.973, 1.086] | 0.983 | 9 / 7 of 16 | 1.46 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P4-C-BRPC-E clipped | 0.445 [0.392, 0.499] | 0.427 | 16 / 0 of 16 | 0.62 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / P4-C-BRPC-E clipped | 0.601 [0.529, 0.677] | 0.609 | 16 / 0 of 16 | 0.88 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P4-C-BRPC-E clipped | 0.803 [0.722, 0.880] | 0.843 | 15 / 1 of 16 | 1.02 (6003) |  |
| D5 | 16,384/2,048 | W1 | G0 / P4-C-BRPC-E clipped | 0.826 [0.754, 0.900] | 0.872 | 13 / 3 of 16 | 1.08 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P4-C-BRPC-E clipped | 0.437 [0.350, 0.526] | 0.366 | 15 / 1 of 16 | 1.01 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P4-C-BRPC-E clipped | 0.768 [0.717, 0.827] | 0.782 | 15 / 1 of 16 | 1.16 (6011) |  |
| D5 | 16,384/2,048 | W5 | GM / P4-BRPC-F clipped | 0.734 [0.544, 1.023] | 1.102 | 7 / 9 of 16 | 1.63 (6003) |  |
| D5 | 16,384/2,048 | W5 | G0 / P4-BRPC-F clipped | 0.991 [0.722, 1.406] | 1.372 | 6 / 10 of 16 | 2.50 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / P4-BRPC-F clipped | 1.589 [1.375, 1.844] | 1.658 | 2 / 14 of 16 | 2.50 (6000) |  |
| D5 | 16,384/2,048 | W1 | G0 / P4-BRPC-F clipped | 1.635 [1.438, 1.874] | 1.647 | 1 / 15 of 16 | 2.60 (6000) |  |
| D5 | 16,384/2,048 | W2 | GM / P4-BRPC-F clipped | 0.623 [0.456, 0.807] | 0.645 | 13 / 3 of 16 | 1.27 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P4-BRPC-F clipped | 1.096 [0.856, 1.384] | 1.342 | 4 / 12 of 16 | 1.80 (6012) |  |
| D5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-F clipped | 0.694 [0.574, 0.847] | 0.789 | 11 / 5 of 16 | 1.51 (6002) |  |
| D5 | 16,384/2,048 | W5 | G0 / P4-B-BRPC-F clipped | 0.937 [0.777, 1.136] | 0.942 | 9 / 7 of 16 | 2.19 (6002) |  |
| D5 | 16,384/2,048 | W1 | GM / P4-B-BRPC-F clipped | 1.116 [0.967, 1.312] | 1.102 | 6 / 10 of 16 | 2.32 (6002) |  |
| D5 | 16,384/2,048 | W1 | G0 / P4-B-BRPC-F clipped | 1.149 [0.994, 1.357] | 1.153 | 5 / 11 of 16 | 2.27 (6002) |  |
| D5 | 16,384/2,048 | W2 | GM / P4-B-BRPC-F clipped | 0.581 [0.454, 0.723] | 0.518 | 15 / 1 of 16 | 1.19 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / P4-B-BRPC-F clipped | 1.023 [0.923, 1.145] | 1.010 | 8 / 8 of 16 | 1.63 (6008) |  |
| D5 | 16,384/2,048 | W5 | GM / P4-C-BRPC-F clipped | 0.444 [0.389, 0.503] | 0.439 | 16 / 0 of 16 | 0.67 (6011) |  |
| D5 | 16,384/2,048 | W5 | G0 / P4-C-BRPC-F clipped | 0.599 [0.524, 0.680] | 0.612 | 16 / 0 of 16 | 0.91 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / P4-C-BRPC-F clipped | 0.805 [0.723, 0.885] | 0.813 | 15 / 1 of 16 | 1.06 (6001) |  |
| D5 | 16,384/2,048 | W1 | G0 / P4-C-BRPC-F clipped | 0.829 [0.752, 0.904] | 0.831 | 13 / 3 of 16 | 1.17 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / P4-C-BRPC-F clipped | 0.443 [0.355, 0.525] | 0.375 | 16 / 0 of 16 | 0.88 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / P4-C-BRPC-F clipped | 0.780 [0.726, 0.833] | 0.803 | 15 / 1 of 16 | 1.02 (6011) |  |
| D5 | 16,384/2,048 | W5 | GM / PT-BRPC-E clipped | 0.343 [0.302, 0.384] | 0.354 | 16 / 0 of 16 | 0.47 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / PT-BRPC-E clipped | 0.464 [0.411, 0.517] | 0.479 | 16 / 0 of 16 | 0.67 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / PT-BRPC-E clipped | 0.767 [0.664, 0.876] | 0.830 | 15 / 1 of 16 | 1.24 (6007) |  |
| D5 | 16,384/2,048 | W1 | G0 / PT-BRPC-E clipped | 0.790 [0.694, 0.893] | 0.803 | 15 / 1 of 16 | 1.25 (6007) |  |
| D5 | 16,384/2,048 | W2 | GM / PT-BRPC-E clipped | 0.376 [0.300, 0.443] | 0.346 | 16 / 0 of 16 | 0.60 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / PT-BRPC-E clipped | 0.662 [0.606, 0.717] | 0.689 | 16 / 0 of 16 | 0.87 (6001) |  |
| D5 | 16,384/2,048 | W5 | GM / PT-BRPC-F clipped | 0.343 [0.302, 0.384] | 0.354 | 16 / 0 of 16 | 0.47 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / PT-BRPC-F clipped | 0.464 [0.411, 0.517] | 0.479 | 16 / 0 of 16 | 0.67 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / PT-BRPC-F clipped | 0.767 [0.664, 0.876] | 0.830 | 15 / 1 of 16 | 1.24 (6007) |  |
| D5 | 16,384/2,048 | W1 | G0 / PT-BRPC-F clipped | 0.790 [0.694, 0.893] | 0.803 | 15 / 1 of 16 | 1.25 (6007) |  |
| D5 | 16,384/2,048 | W2 | GM / PT-BRPC-F clipped | 0.376 [0.300, 0.443] | 0.346 | 16 / 0 of 16 | 0.60 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / PT-BRPC-F clipped | 0.662 [0.606, 0.717] | 0.689 | 16 / 0 of 16 | 0.87 (6001) |  |
| D5 | 16,384/2,048 | W5 | GM / PT3-BRPC-F clipped | 0.509 [0.463, 0.553] | 0.516 | 16 / 0 of 16 | 0.71 (6005) |  |
| D5 | 16,384/2,048 | W5 | G0 / PT3-BRPC-F clipped | 0.687 [0.628, 0.747] | 0.696 | 16 / 0 of 16 | 0.88 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / PT3-BRPC-F clipped | 0.874 [0.791, 0.960] | 0.883 | 13 / 3 of 16 | 1.26 (6006) |  |
| D5 | 16,384/2,048 | W1 | G0 / PT3-BRPC-F clipped | 0.899 [0.827, 0.974] | 0.902 | 13 / 3 of 16 | 1.28 (6006) |  |
| D5 | 16,384/2,048 | W2 | GM / PT3-BRPC-F clipped | 0.461 [0.366, 0.549] | 0.418 | 16 / 0 of 16 | 0.75 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / PT3-BRPC-F clipped | 0.811 [0.749, 0.867] | 0.842 | 15 / 1 of 16 | 1.01 (6007) |  |
| D5 | 16,384/2,048 | W5 | GM / PT4-BRPC-F clipped | 0.524 [0.476, 0.583] | 0.511 | 16 / 0 of 16 | 0.79 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / PT4-BRPC-F clipped | 0.707 [0.620, 0.805] | 0.693 | 15 / 1 of 16 | 1.12 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / PT4-BRPC-F clipped | 0.851 [0.767, 0.931] | 0.892 | 13 / 3 of 16 | 1.10 (6007) |  |
| D5 | 16,384/2,048 | W1 | G0 / PT4-BRPC-F clipped | 0.876 [0.796, 0.953] | 0.909 | 11 / 5 of 16 | 1.13 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / PT4-BRPC-F clipped | 0.459 [0.370, 0.543] | 0.416 | 16 / 0 of 16 | 0.80 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / PT4-BRPC-F clipped | 0.808 [0.745, 0.869] | 0.788 | 15 / 1 of 16 | 1.01 (6004) |  |
| D5 | 16,384/2,048 | W5 | GM / PH-B-BRPC-E clipped | 0.404 [0.357, 0.455] | 0.386 | 16 / 0 of 16 | 0.69 (6012) |  |
| D5 | 16,384/2,048 | W5 | G0 / PH-B-BRPC-E clipped | 0.546 [0.475, 0.625] | 0.500 | 15 / 1 of 16 | 1.28 (6012) |  |
| D5 | 16,384/2,048 | W1 | GM / PH-B-BRPC-E clipped | 0.836 [0.721, 0.975] | 0.821 | 11 / 5 of 16 | 2.21 (6002) |  |
| D5 | 16,384/2,048 | W1 | G0 / PH-B-BRPC-E clipped | 0.861 [0.746, 0.998] | 0.831 | 11 / 5 of 16 | 2.54 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / PH-B-BRPC-E clipped | 0.419 [0.325, 0.516] | 0.348 | 15 / 1 of 16 | 1.03 (6011) |  |
| D5 | 16,384/2,048 | W2 | G0 / PH-B-BRPC-E clipped | 0.737 [0.669, 0.812] | 0.707 | 14 / 2 of 16 | 1.19 (6011) |  |
| D5 | 16,384/2,048 | W5 | GM / PH-B-BRPC-F clipped | 0.417 [0.368, 0.475] | 0.419 | 15 / 1 of 16 | 1.27 (6005) |  |
| D5 | 16,384/2,048 | W5 | G0 / PH-B-BRPC-F clipped | 0.564 [0.502, 0.633] | 0.565 | 15 / 1 of 16 | 1.49 (6005) |  |
| D5 | 16,384/2,048 | W1 | GM / PH-B-BRPC-F clipped | 0.881 [0.765, 1.022] | 0.969 | 9 / 7 of 16 | 1.85 (6012) |  |
| D5 | 16,384/2,048 | W1 | G0 / PH-B-BRPC-F clipped | 0.907 [0.788, 1.050] | 0.955 | 9 / 7 of 16 | 2.44 (6012) |  |
| D5 | 16,384/2,048 | W2 | GM / PH-B-BRPC-F clipped | 0.418 [0.326, 0.513] | 0.340 | 16 / 0 of 16 | 0.84 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / PH-B-BRPC-F clipped | 0.736 [0.691, 0.790] | 0.738 | 16 / 0 of 16 | 0.96 (6015) |  |
| D5 | 16,384/2,048 | W5 | GM / G0 | 0.741 [0.693, 0.797] | 0.736 | 16 / 0 of 16 | 0.96 (6015) |  |
| D5 | 16,384/2,048 | W1 | GM / G0 | 0.972 [0.928, 1.003] | 0.995 | 10 / 6 of 16 | 1.06 (6004) |  |
| D5 | 16,384/2,048 | W2 | GM / G0 | 0.568 [0.463, 0.666] | 0.497 | 16 / 0 of 16 | 0.87 (6015) |  |
| D5 | 16,384/2,048 | W5 | GM / prior mean | 0.472 [0.420, 0.531] | 0.442 | 16 / 0 of 16 | 0.82 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / prior mean | 0.638 [0.567, 0.722] | 0.593 | 15 / 1 of 16 | 1.15 (6000) |  |
| D5 | 16,384/2,048 | W5 | GM / family mean | 0.735 [0.649, 0.827] | 0.711 | 14 / 2 of 16 | 1.17 (6000) |  |
| D5 | 16,384/2,048 | W5 | G0 / family mean | 0.993 [0.879, 1.120] | 0.950 | 10 / 6 of 16 | 1.65 (6000) |  |
| D5 | 16,384/2,048 | W1 | GM / prior mean | 1.043 [0.927, 1.154] | 1.029 | 7 / 9 of 16 | 1.56 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | G0 / prior mean | 1.073 [0.970, 1.175] | 1.029 | 6 / 10 of 16 | 1.62 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | GM / family mean | 1.630 [1.446, 1.795] | 1.648 | 0 / 16 of 16 | 2.24 (6000) | the constant wins |
| D5 | 16,384/2,048 | W1 | G0 / family mean | 1.678 [1.518, 1.828] | 1.677 | 0 / 16 of 16 | 2.33 (6000) | the constant wins |
| D5 | 16,384/2,048 | W2 | GM / prior mean | 0.530 [0.416, 0.636] | 0.464 | 16 / 0 of 16 | 0.90 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / prior mean | 0.933 [0.854, 1.009] | 0.961 | 11 / 5 of 16 | 1.28 (6000) |  |
| D5 | 16,384/2,048 | W2 | GM / family mean | 0.824 [0.640, 0.996] | 0.731 | 13 / 3 of 16 | 1.48 (6015) |  |
| D5 | 16,384/2,048 | W2 | G0 / family mean | 1.451 [1.312, 1.571] | 1.528 | 2 / 14 of 16 | 1.83 (6000) | the constant wins |
| D5 | 16,384/2,048 | W5 | GM / P4-B-BRPC-F normalised | 0.681 [0.561, 0.839] | 0.783 | 11 / 5 of 16 | 1.51 (6002) | the normalised posterior mean, its own best configuration |
| D5 | 4,096/512 | W5 | GM / P1-B-BRPC-E clipped | 0.322 [0.282, 0.362] | 0.299 | 16 / 0 of 16 | 0.47 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / P1-B-BRPC-E clipped | 0.426 [0.387, 0.466] | 0.426 | 16 / 0 of 16 | 0.64 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P1-B-BRPC-E clipped | 0.599 [0.528, 0.667] | 0.600 | 16 / 0 of 16 | 0.83 (6004) |  |
| D5 | 4,096/512 | W1 | G0 / P1-B-BRPC-E clipped | 0.611 [0.547, 0.671] | 0.609 | 16 / 0 of 16 | 0.85 (6008) |  |
| D5 | 4,096/512 | W2 | GM / P1-B-BRPC-E clipped | 0.353 [0.281, 0.423] | 0.308 | 16 / 0 of 16 | 0.60 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P1-B-BRPC-E clipped | 0.601 [0.550, 0.659] | 0.576 | 15 / 1 of 16 | 1.23 (6002) |  |
| D5 | 4,096/512 | W5 | GM / P1-C-BRPC-E clipped | 0.295 [0.260, 0.327] | 0.285 | 16 / 0 of 16 | 0.45 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / P1-C-BRPC-E clipped | 0.390 [0.351, 0.431] | 0.373 | 16 / 0 of 16 | 0.61 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P1-C-BRPC-E clipped | 0.592 [0.505, 0.683] | 0.632 | 15 / 1 of 16 | 1.12 (6008) |  |
| D5 | 4,096/512 | W1 | G0 / P1-C-BRPC-E clipped | 0.604 [0.527, 0.686] | 0.641 | 15 / 1 of 16 | 1.19 (6008) |  |
| D5 | 4,096/512 | W2 | GM / P1-C-BRPC-E clipped | 0.325 [0.257, 0.379] | 0.312 | 16 / 0 of 16 | 0.49 (6009) |  |
| D5 | 4,096/512 | W2 | G0 / P1-C-BRPC-E clipped | 0.554 [0.499, 0.612] | 0.556 | 16 / 0 of 16 | 0.83 (6000) |  |
| D5 | 4,096/512 | W5 | GM / P1-BRPC-F clipped | 0.248 [0.195, 0.317] | 0.254 | 14 / 2 of 16 | 1.50 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / P1-BRPC-F clipped | 0.328 [0.263, 0.413] | 0.318 | 14 / 2 of 16 | 2.09 (6012) |  |
| D5 | 4,096/512 | W1 | GM / P1-BRPC-F clipped | 0.551 [0.435, 0.703] | 0.623 | 14 / 2 of 16 | 1.67 (6001) |  |
| D5 | 4,096/512 | W1 | G0 / P1-BRPC-F clipped | 0.562 [0.454, 0.705] | 0.625 | 13 / 3 of 16 | 1.66 (6001) |  |
| D5 | 4,096/512 | W2 | GM / P1-BRPC-F clipped | 0.264 [0.199, 0.343] | 0.240 | 15 / 1 of 16 | 1.01 (6001) |  |
| D5 | 4,096/512 | W2 | G0 / P1-BRPC-F clipped | 0.451 [0.378, 0.550] | 0.472 | 13 / 3 of 16 | 1.45 (6012) |  |
| D5 | 4,096/512 | W5 | GM / P1-B-BRPC-F clipped | 0.324 [0.290, 0.358] | 0.300 | 16 / 0 of 16 | 0.45 (6005) |  |
| D5 | 4,096/512 | W5 | G0 / P1-B-BRPC-F clipped | 0.429 [0.393, 0.469] | 0.407 | 16 / 0 of 16 | 0.59 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P1-B-BRPC-F clipped | 0.629 [0.558, 0.705] | 0.616 | 15 / 1 of 16 | 1.18 (6001) |  |
| D5 | 4,096/512 | W1 | G0 / P1-B-BRPC-F clipped | 0.642 [0.578, 0.710] | 0.627 | 15 / 1 of 16 | 1.17 (6001) |  |
| D5 | 4,096/512 | W2 | GM / P1-B-BRPC-F clipped | 0.345 [0.277, 0.403] | 0.280 | 16 / 0 of 16 | 0.58 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P1-B-BRPC-F clipped | 0.588 [0.548, 0.634] | 0.565 | 16 / 0 of 16 | 0.81 (6000) |  |
| D5 | 4,096/512 | W5 | GM / P1-C-BRPC-F clipped | 0.288 [0.258, 0.314] | 0.283 | 16 / 0 of 16 | 0.39 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / P1-C-BRPC-F clipped | 0.380 [0.343, 0.417] | 0.369 | 16 / 0 of 16 | 0.53 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P1-C-BRPC-F clipped | 0.592 [0.519, 0.672] | 0.621 | 16 / 0 of 16 | 0.87 (6000) |  |
| D5 | 4,096/512 | W1 | G0 / P1-C-BRPC-F clipped | 0.604 [0.535, 0.678] | 0.640 | 16 / 0 of 16 | 0.88 (6008) |  |
| D5 | 4,096/512 | W2 | GM / P1-C-BRPC-F clipped | 0.317 [0.254, 0.374] | 0.260 | 16 / 0 of 16 | 0.55 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P1-C-BRPC-F clipped | 0.541 [0.492, 0.584] | 0.547 | 16 / 0 of 16 | 0.69 (6003) |  |
| D5 | 4,096/512 | W5 | GM / P2-B-BRPC-E clipped | 0.435 [0.381, 0.490] | 0.444 | 16 / 0 of 16 | 0.67 (6012) |  |
| D5 | 4,096/512 | W5 | G0 / P2-B-BRPC-E clipped | 0.576 [0.517, 0.633] | 0.603 | 15 / 1 of 16 | 1.13 (6012) |  |
| D5 | 4,096/512 | W1 | GM / P2-B-BRPC-E clipped | 0.808 [0.716, 0.932] | 0.762 | 10 / 6 of 16 | 1.53 (6006) |  |
| D5 | 4,096/512 | W1 | G0 / P2-B-BRPC-E clipped | 0.824 [0.734, 0.943] | 0.818 | 10 / 6 of 16 | 1.73 (6012) |  |
| D5 | 4,096/512 | W2 | GM / P2-B-BRPC-E clipped | 0.432 [0.336, 0.531] | 0.362 | 16 / 0 of 16 | 0.91 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P2-B-BRPC-E clipped | 0.737 [0.670, 0.810] | 0.732 | 14 / 2 of 16 | 1.09 (6012) |  |
| D5 | 4,096/512 | W5 | GM / P2-C-BRPC-E clipped | 0.357 [0.313, 0.398] | 0.338 | 16 / 0 of 16 | 0.51 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / P2-C-BRPC-E clipped | 0.472 [0.421, 0.523] | 0.479 | 16 / 0 of 16 | 0.69 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P2-C-BRPC-E clipped | 0.673 [0.581, 0.763] | 0.692 | 15 / 1 of 16 | 1.06 (6007) |  |
| D5 | 4,096/512 | W1 | G0 / P2-C-BRPC-E clipped | 0.687 [0.605, 0.772] | 0.697 | 15 / 1 of 16 | 1.06 (6007) |  |
| D5 | 4,096/512 | W2 | GM / P2-C-BRPC-E clipped | 0.392 [0.320, 0.455] | 0.365 | 16 / 0 of 16 | 0.65 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P2-C-BRPC-E clipped | 0.669 [0.619, 0.721] | 0.641 | 16 / 0 of 16 | 0.83 (6000) |  |
| D5 | 4,096/512 | W5 | GM / P2-BRPC-F clipped | 0.318 [0.250, 0.427] | 0.291 | 10 / 6 of 16 | 1.52 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / P2-BRPC-F clipped | 0.421 [0.335, 0.569] | 0.386 | 10 / 6 of 16 | 2.33 (6012) |  |
| D5 | 4,096/512 | W1 | GM / P2-BRPC-F clipped | 0.680 [0.540, 0.902] | 0.816 | 9 / 7 of 16 | 2.09 (6000) |  |
| D5 | 4,096/512 | W1 | G0 / P2-BRPC-F clipped | 0.693 [0.557, 0.917] | 0.877 | 8 / 8 of 16 | 2.10 (6000) |  |
| D5 | 4,096/512 | W2 | GM / P2-BRPC-F clipped | 0.333 [0.257, 0.427] | 0.371 | 15 / 1 of 16 | 1.07 (6001) |  |
| D5 | 4,096/512 | W2 | G0 / P2-BRPC-F clipped | 0.569 [0.465, 0.733] | 0.566 | 10 / 6 of 16 | 1.72 (6003) |  |
| D5 | 4,096/512 | W5 | GM / P2-B-BRPC-F clipped | 0.400 [0.358, 0.448] | 0.401 | 16 / 0 of 16 | 0.68 (6015) |  |
| D5 | 4,096/512 | W5 | G0 / P2-B-BRPC-F clipped | 0.529 [0.476, 0.588] | 0.547 | 16 / 0 of 16 | 0.81 (6002) |  |
| D5 | 4,096/512 | W1 | GM / P2-B-BRPC-F clipped | 0.841 [0.711, 0.979] | 0.940 | 10 / 6 of 16 | 2.20 (6002) |  |
| D5 | 4,096/512 | W1 | G0 / P2-B-BRPC-F clipped | 0.858 [0.735, 0.995] | 0.950 | 10 / 6 of 16 | 2.12 (6002) |  |
| D5 | 4,096/512 | W2 | GM / P2-B-BRPC-F clipped | 0.401 [0.320, 0.482] | 0.359 | 16 / 0 of 16 | 0.84 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P2-B-BRPC-F clipped | 0.684 [0.619, 0.761] | 0.703 | 15 / 1 of 16 | 1.21 (6002) |  |
| D5 | 4,096/512 | W5 | GM / P2-C-BRPC-F clipped | 0.337 [0.291, 0.385] | 0.310 | 16 / 0 of 16 | 0.56 (6006) |  |
| D5 | 4,096/512 | W5 | G0 / P2-C-BRPC-F clipped | 0.446 [0.403, 0.492] | 0.428 | 16 / 0 of 16 | 0.71 (6000) |  |
| D5 | 4,096/512 | W1 | GM / P2-C-BRPC-F clipped | 0.683 [0.574, 0.801] | 0.703 | 14 / 2 of 16 | 1.35 (6007) |  |
| D5 | 4,096/512 | W1 | G0 / P2-C-BRPC-F clipped | 0.696 [0.599, 0.807] | 0.694 | 14 / 2 of 16 | 1.34 (6007) |  |
| D5 | 4,096/512 | W2 | GM / P2-C-BRPC-F clipped | 0.370 [0.298, 0.432] | 0.353 | 16 / 0 of 16 | 0.60 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P2-C-BRPC-F clipped | 0.630 [0.577, 0.677] | 0.638 | 16 / 0 of 16 | 0.83 (6000) |  |
| D5 | 4,096/512 | W5 | GM / P3-B-BRPC-E clipped | 0.645 [0.564, 0.738] | 0.602 | 14 / 2 of 16 | 1.33 (6002) |  |
| D5 | 4,096/512 | W5 | G0 / P3-B-BRPC-E clipped | 0.854 [0.771, 0.938] | 0.920 | 14 / 2 of 16 | 1.69 (6002) |  |
| D5 | 4,096/512 | W1 | GM / P3-B-BRPC-E clipped | 1.096 [0.926, 1.302] | 1.084 | 7 / 9 of 16 | 2.94 (6002) |  |
| D5 | 4,096/512 | W1 | G0 / P3-B-BRPC-E clipped | 1.118 [0.957, 1.316] | 1.134 | 6 / 10 of 16 | 2.84 (6002) |  |
| D5 | 4,096/512 | W2 | GM / P3-B-BRPC-E clipped | 0.597 [0.495, 0.694] | 0.547 | 16 / 0 of 16 | 0.98 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P3-B-BRPC-E clipped | 1.017 [0.974, 1.067] | 1.010 | 7 / 9 of 16 | 1.34 (6002) |  |
| D5 | 4,096/512 | W5 | GM / P3-C-BRPC-E clipped | 0.446 [0.390, 0.504] | 0.457 | 16 / 0 of 16 | 0.64 (6006) |  |
| D5 | 4,096/512 | W5 | G0 / P3-C-BRPC-E clipped | 0.590 [0.528, 0.646] | 0.598 | 16 / 0 of 16 | 0.77 (6003) |  |
| D5 | 4,096/512 | W1 | GM / P3-C-BRPC-E clipped | 0.868 [0.748, 0.990] | 0.887 | 10 / 6 of 16 | 1.42 (6006) |  |
| D5 | 4,096/512 | W1 | G0 / P3-C-BRPC-E clipped | 0.886 [0.781, 1.001] | 0.872 | 10 / 6 of 16 | 1.47 (6006) |  |
| D5 | 4,096/512 | W2 | GM / P3-C-BRPC-E clipped | 0.449 [0.363, 0.532] | 0.383 | 16 / 0 of 16 | 0.84 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P3-C-BRPC-E clipped | 0.766 [0.707, 0.828] | 0.744 | 15 / 1 of 16 | 1.02 (6011) |  |
| D5 | 4,096/512 | W5 | GM / P3-BRPC-F clipped | 0.469 [0.320, 0.911] | 1.178 | 7 / 9 of 16 | 2.15 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / P3-BRPC-F clipped | 0.621 [0.422, 1.192] | 1.488 | 6 / 10 of 16 | 2.88 (6003) |  |
| D5 | 4,096/512 | W1 | GM / P3-BRPC-F clipped | 0.954 [0.723, 1.544] | 1.529 | 3 / 13 of 16 | 2.35 (6000) |  |
| D5 | 4,096/512 | W1 | G0 / P3-BRPC-F clipped | 0.973 [0.738, 1.610] | 1.585 | 3 / 13 of 16 | 2.36 (6000) |  |
| D5 | 4,096/512 | W2 | GM / P3-BRPC-F clipped | 0.468 [0.313, 0.762] | 0.679 | 13 / 3 of 16 | 1.59 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P3-BRPC-F clipped | 0.799 [0.583, 1.258] | 1.421 | 5 / 11 of 16 | 1.96 (6003) |  |
| D5 | 4,096/512 | W5 | GM / P3-B-BRPC-F clipped | 0.684 [0.570, 0.819] | 0.682 | 11 / 5 of 16 | 1.48 (6002) |  |
| D5 | 4,096/512 | W5 | G0 / P3-B-BRPC-F clipped | 0.905 [0.787, 1.049] | 0.918 | 10 / 6 of 16 | 1.88 (6002) |  |
| D5 | 4,096/512 | W1 | GM / P3-B-BRPC-F clipped | 1.097 [0.957, 1.270] | 1.159 | 6 / 10 of 16 | 2.14 (6002) |  |
| D5 | 4,096/512 | W1 | G0 / P3-B-BRPC-F clipped | 1.119 [0.981, 1.288] | 1.237 | 5 / 11 of 16 | 2.06 (6002) |  |
| D5 | 4,096/512 | W2 | GM / P3-B-BRPC-F clipped | 0.577 [0.472, 0.666] | 0.524 | 16 / 0 of 16 | 0.86 (6001) |  |
| D5 | 4,096/512 | W2 | G0 / P3-B-BRPC-F clipped | 0.983 [0.902, 1.074] | 1.014 | 8 / 8 of 16 | 1.35 (6002) |  |
| D5 | 4,096/512 | W5 | GM / P3-C-BRPC-F clipped | 0.449 [0.399, 0.505] | 0.403 | 16 / 0 of 16 | 0.74 (6006) |  |
| D5 | 4,096/512 | W5 | G0 / P3-C-BRPC-F clipped | 0.595 [0.551, 0.636] | 0.578 | 16 / 0 of 16 | 0.78 (6006) |  |
| D5 | 4,096/512 | W1 | GM / P3-C-BRPC-F clipped | 0.816 [0.721, 0.907] | 0.816 | 11 / 5 of 16 | 1.15 (6007) |  |
| D5 | 4,096/512 | W1 | G0 / P3-C-BRPC-F clipped | 0.832 [0.748, 0.920] | 0.812 | 11 / 5 of 16 | 1.18 (6008) |  |
| D5 | 4,096/512 | W2 | GM / P3-C-BRPC-F clipped | 0.451 [0.366, 0.523] | 0.404 | 16 / 0 of 16 | 0.77 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P3-C-BRPC-F clipped | 0.768 [0.723, 0.811] | 0.757 | 16 / 0 of 16 | 0.92 (6000) |  |
| D5 | 4,096/512 | W5 | GM / P4-B-BRPC-E clipped | 0.729 [0.632, 0.834] | 0.741 | 13 / 3 of 16 | 1.34 (6002) |  |
| D5 | 4,096/512 | W5 | G0 / P4-B-BRPC-E clipped | 0.964 [0.864, 1.066] | 0.993 | 8 / 8 of 16 | 1.71 (6002) |  |
| D5 | 4,096/512 | W1 | GM / P4-B-BRPC-E clipped | 1.057 [0.910, 1.250] | 1.072 | 6 / 10 of 16 | 1.91 (6005) |  |
| D5 | 4,096/512 | W1 | G0 / P4-B-BRPC-E clipped | 1.078 [0.946, 1.255] | 1.168 | 6 / 10 of 16 | 1.88 (6005) |  |
| D5 | 4,096/512 | W2 | GM / P4-B-BRPC-E clipped | 0.609 [0.500, 0.706] | 0.553 | 16 / 0 of 16 | 0.94 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P4-B-BRPC-E clipped | 1.038 [0.996, 1.094] | 1.028 | 6 / 10 of 16 | 1.46 (6002) |  |
| D5 | 4,096/512 | W5 | GM / P4-C-BRPC-E clipped | 0.472 [0.408, 0.539] | 0.440 | 16 / 0 of 16 | 0.83 (6006) |  |
| D5 | 4,096/512 | W5 | G0 / P4-C-BRPC-E clipped | 0.624 [0.547, 0.701] | 0.657 | 16 / 0 of 16 | 0.99 (6003) |  |
| D5 | 4,096/512 | W1 | GM / P4-C-BRPC-E clipped | 0.792 [0.716, 0.870] | 0.780 | 12 / 4 of 16 | 1.01 (6003) |  |
| D5 | 4,096/512 | W1 | G0 / P4-C-BRPC-E clipped | 0.808 [0.736, 0.881] | 0.791 | 14 / 2 of 16 | 1.04 (6009) |  |
| D5 | 4,096/512 | W2 | GM / P4-C-BRPC-E clipped | 0.458 [0.372, 0.540] | 0.397 | 16 / 0 of 16 | 0.97 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P4-C-BRPC-E clipped | 0.781 [0.727, 0.841] | 0.789 | 15 / 1 of 16 | 1.18 (6011) |  |
| D5 | 4,096/512 | W5 | GM / P4-BRPC-F clipped | 0.779 [0.575, 1.091] | 1.225 | 7 / 9 of 16 | 1.91 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / P4-BRPC-F clipped | 1.030 [0.758, 1.458] | 1.487 | 6 / 10 of 16 | 2.84 (6003) |  |
| D5 | 4,096/512 | W1 | GM / P4-BRPC-F clipped | 1.568 [1.356, 1.812] | 1.565 | 2 / 14 of 16 | 2.48 (6000) |  |
| D5 | 4,096/512 | W1 | G0 / P4-BRPC-F clipped | 1.599 [1.408, 1.835] | 1.599 | 1 / 15 of 16 | 2.50 (6000) |  |
| D5 | 4,096/512 | W2 | GM / P4-BRPC-F clipped | 0.653 [0.490, 0.832] | 0.697 | 14 / 2 of 16 | 1.22 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P4-BRPC-F clipped | 1.114 [0.870, 1.415] | 1.444 | 4 / 12 of 16 | 1.89 (6003) |  |
| D5 | 4,096/512 | W5 | GM / P4-B-BRPC-F clipped | 0.736 [0.601, 0.901] | 0.877 | 10 / 6 of 16 | 1.57 (6002) |  |
| D5 | 4,096/512 | W5 | G0 / P4-B-BRPC-F clipped | 0.974 [0.814, 1.164] | 1.063 | 6 / 10 of 16 | 1.99 (6002) |  |
| D5 | 4,096/512 | W1 | GM / P4-B-BRPC-F clipped | 1.102 [0.961, 1.282] | 1.057 | 7 / 9 of 16 | 2.01 (6002) |  |
| D5 | 4,096/512 | W1 | G0 / P4-B-BRPC-F clipped | 1.124 [0.983, 1.308] | 1.158 | 5 / 11 of 16 | 1.94 (6002) |  |
| D5 | 4,096/512 | W2 | GM / P4-B-BRPC-F clipped | 0.610 [0.487, 0.743] | 0.592 | 15 / 1 of 16 | 1.19 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / P4-B-BRPC-F clipped | 1.039 [0.936, 1.166] | 1.047 | 6 / 10 of 16 | 1.72 (6008) |  |
| D5 | 4,096/512 | W5 | GM / P4-C-BRPC-F clipped | 0.471 [0.403, 0.543] | 0.451 | 16 / 0 of 16 | 0.71 (6011) |  |
| D5 | 4,096/512 | W5 | G0 / P4-C-BRPC-F clipped | 0.623 [0.543, 0.702] | 0.696 | 16 / 0 of 16 | 0.90 (6011) |  |
| D5 | 4,096/512 | W1 | GM / P4-C-BRPC-F clipped | 0.795 [0.710, 0.881] | 0.818 | 14 / 2 of 16 | 1.14 (6001) |  |
| D5 | 4,096/512 | W1 | G0 / P4-C-BRPC-F clipped | 0.811 [0.728, 0.892] | 0.840 | 15 / 1 of 16 | 1.13 (6001) |  |
| D5 | 4,096/512 | W2 | GM / P4-C-BRPC-F clipped | 0.465 [0.378, 0.540] | 0.413 | 16 / 0 of 16 | 0.85 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / P4-C-BRPC-F clipped | 0.792 [0.736, 0.847] | 0.823 | 15 / 1 of 16 | 1.03 (6011) |  |
| D5 | 4,096/512 | W5 | GM / PT-BRPC-E clipped | 0.364 [0.315, 0.414] | 0.356 | 16 / 0 of 16 | 0.62 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / PT-BRPC-E clipped | 0.482 [0.426, 0.535] | 0.506 | 16 / 0 of 16 | 0.63 (6001) |  |
| D5 | 4,096/512 | W1 | GM / PT-BRPC-E clipped | 0.757 [0.647, 0.870] | 0.849 | 14 / 2 of 16 | 1.17 (6007) |  |
| D5 | 4,096/512 | W1 | G0 / PT-BRPC-E clipped | 0.772 [0.665, 0.881] | 0.846 | 14 / 2 of 16 | 1.17 (6007) |  |
| D5 | 4,096/512 | W2 | GM / PT-BRPC-E clipped | 0.394 [0.319, 0.458] | 0.346 | 16 / 0 of 16 | 0.62 (6001) |  |
| D5 | 4,096/512 | W2 | G0 / PT-BRPC-E clipped | 0.672 [0.616, 0.728] | 0.695 | 16 / 0 of 16 | 0.88 (6008) |  |
| D5 | 4,096/512 | W5 | GM / PT-BRPC-F clipped | 0.364 [0.315, 0.414] | 0.356 | 16 / 0 of 16 | 0.62 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / PT-BRPC-F clipped | 0.482 [0.426, 0.535] | 0.506 | 16 / 0 of 16 | 0.63 (6001) |  |
| D5 | 4,096/512 | W1 | GM / PT-BRPC-F clipped | 0.757 [0.647, 0.870] | 0.849 | 14 / 2 of 16 | 1.17 (6007) |  |
| D5 | 4,096/512 | W1 | G0 / PT-BRPC-F clipped | 0.772 [0.665, 0.881] | 0.846 | 14 / 2 of 16 | 1.17 (6007) |  |
| D5 | 4,096/512 | W2 | GM / PT-BRPC-F clipped | 0.394 [0.319, 0.458] | 0.346 | 16 / 0 of 16 | 0.62 (6001) |  |
| D5 | 4,096/512 | W2 | G0 / PT-BRPC-F clipped | 0.672 [0.616, 0.728] | 0.695 | 16 / 0 of 16 | 0.88 (6008) |  |
| D5 | 4,096/512 | W5 | GM / PT3-BRPC-F clipped | 0.540 [0.482, 0.596] | 0.528 | 16 / 0 of 16 | 0.77 (6001) |  |
| D5 | 4,096/512 | W5 | G0 / PT3-BRPC-F clipped | 0.714 [0.650, 0.774] | 0.748 | 16 / 0 of 16 | 0.90 (6005) |  |
| D5 | 4,096/512 | W1 | GM / PT3-BRPC-F clipped | 0.862 [0.772, 0.958] | 0.832 | 12 / 4 of 16 | 1.24 (6006) |  |
| D5 | 4,096/512 | W1 | G0 / PT3-BRPC-F clipped | 0.879 [0.795, 0.966] | 0.877 | 12 / 4 of 16 | 1.28 (6006) |  |
| D5 | 4,096/512 | W2 | GM / PT3-BRPC-F clipped | 0.483 [0.394, 0.561] | 0.422 | 16 / 0 of 16 | 0.73 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / PT3-BRPC-F clipped | 0.824 [0.759, 0.887] | 0.820 | 14 / 2 of 16 | 1.06 (6007) |  |
| D5 | 4,096/512 | W5 | GM / PT4-BRPC-F clipped | 0.556 [0.487, 0.633] | 0.519 | 16 / 0 of 16 | 0.94 (6006) |  |
| D5 | 4,096/512 | W5 | G0 / PT4-BRPC-F clipped | 0.735 [0.645, 0.828] | 0.753 | 15 / 1 of 16 | 1.04 (6000) |  |
| D5 | 4,096/512 | W1 | GM / PT4-BRPC-F clipped | 0.840 [0.756, 0.917] | 0.891 | 13 / 3 of 16 | 1.09 (6009) |  |
| D5 | 4,096/512 | W1 | G0 / PT4-BRPC-F clipped | 0.857 [0.780, 0.928] | 0.905 | 12 / 4 of 16 | 1.12 (6009) |  |
| D5 | 4,096/512 | W2 | GM / PT4-BRPC-F clipped | 0.481 [0.399, 0.556] | 0.433 | 16 / 0 of 16 | 0.78 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / PT4-BRPC-F clipped | 0.821 [0.754, 0.890] | 0.813 | 15 / 1 of 16 | 1.01 (6003) |  |
| D5 | 4,096/512 | W5 | GM / PH-B-BRPC-E clipped | 0.429 [0.376, 0.484] | 0.421 | 16 / 0 of 16 | 0.72 (6011) |  |
| D5 | 4,096/512 | W5 | G0 / PH-B-BRPC-E clipped | 0.567 [0.497, 0.643] | 0.546 | 15 / 1 of 16 | 1.16 (6012) |  |
| D5 | 4,096/512 | W1 | GM / PH-B-BRPC-E clipped | 0.826 [0.708, 0.955] | 0.826 | 11 / 5 of 16 | 1.91 (6002) |  |
| D5 | 4,096/512 | W1 | G0 / PH-B-BRPC-E clipped | 0.842 [0.725, 0.967] | 0.835 | 11 / 5 of 16 | 1.85 (6002) |  |
| D5 | 4,096/512 | W2 | GM / PH-B-BRPC-E clipped | 0.439 [0.350, 0.525] | 0.388 | 16 / 0 of 16 | 0.99 (6011) |  |
| D5 | 4,096/512 | W2 | G0 / PH-B-BRPC-E clipped | 0.749 [0.683, 0.824] | 0.720 | 15 / 1 of 16 | 1.20 (6011) |  |
| D5 | 4,096/512 | W5 | GM / PH-B-BRPC-F clipped | 0.443 [0.386, 0.511] | 0.449 | 15 / 1 of 16 | 1.36 (6005) |  |
| D5 | 4,096/512 | W5 | G0 / PH-B-BRPC-F clipped | 0.586 [0.524, 0.657] | 0.632 | 15 / 1 of 16 | 1.61 (6005) |  |
| D5 | 4,096/512 | W1 | GM / PH-B-BRPC-F clipped | 0.870 [0.760, 1.001] | 0.985 | 8 / 8 of 16 | 1.46 (6005) |  |
| D5 | 4,096/512 | W1 | G0 / PH-B-BRPC-F clipped | 0.887 [0.777, 1.020] | 0.978 | 9 / 7 of 16 | 1.62 (6012) |  |
| D5 | 4,096/512 | W2 | GM / PH-B-BRPC-F clipped | 0.439 [0.350, 0.527] | 0.376 | 16 / 0 of 16 | 0.84 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / PH-B-BRPC-F clipped | 0.748 [0.707, 0.794] | 0.768 | 16 / 0 of 16 | 0.95 (6015) |  |
| D5 | 4,096/512 | W5 | GM / G0 | 0.756 [0.692, 0.823] | 0.747 | 16 / 0 of 16 | 0.98 (6001) |  |
| D5 | 4,096/512 | W1 | GM / G0 | 0.980 [0.947, 1.005] | 0.997 | 8 / 8 of 16 | 1.04 (6004) |  |
| D5 | 4,096/512 | W2 | GM / G0 | 0.586 [0.483, 0.678] | 0.553 | 16 / 0 of 16 | 0.88 (6015) |  |
| D5 | 4,096/512 | W5 | GM / prior mean | 0.501 [0.442, 0.556] | 0.496 | 16 / 0 of 16 | 0.78 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / prior mean | 0.663 [0.590, 0.740] | 0.634 | 15 / 1 of 16 | 1.07 (6000) |  |
| D5 | 4,096/512 | W5 | GM / family mean | 0.780 [0.686, 0.870] | 0.782 | 14 / 2 of 16 | 1.12 (6000) |  |
| D5 | 4,096/512 | W5 | G0 / family mean | 1.032 [0.916, 1.150] | 1.014 | 7 / 9 of 16 | 1.53 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | GM / prior mean | 1.029 [0.913, 1.139] | 1.052 | 6 / 10 of 16 | 1.55 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | G0 / prior mean | 1.050 [0.947, 1.150] | 1.087 | 5 / 11 of 16 | 1.56 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | GM / family mean | 1.609 [1.427, 1.775] | 1.656 | 1 / 15 of 16 | 2.22 (6000) | the constant wins |
| D5 | 4,096/512 | W1 | G0 / family mean | 1.641 [1.480, 1.795] | 1.733 | 1 / 15 of 16 | 2.24 (6000) | the constant wins |
| D5 | 4,096/512 | W2 | GM / prior mean | 0.556 [0.449, 0.650] | 0.473 | 16 / 0 of 16 | 0.90 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / prior mean | 0.948 [0.868, 1.026] | 0.941 | 9 / 7 of 16 | 1.35 (6000) |  |
| D5 | 4,096/512 | W2 | GM / family mean | 0.865 [0.690, 1.019] | 0.755 | 12 / 4 of 16 | 1.48 (6015) |  |
| D5 | 4,096/512 | W2 | G0 / family mean | 1.474 [1.338, 1.602] | 1.531 | 1 / 15 of 16 | 1.92 (6000) | the constant wins |
| D5 | 4,096/512 | W5 | GM / P4-B-BRPC-F normalised | 0.723 [0.588, 0.893] | 0.868 | 10 / 6 of 16 | 1.57 (6002) | the normalised posterior mean, its own best configuration |

## Monte Carlo share of the RMSE

r = RMS difference of the two repetitions / sqrt 2 / RMSE; it adds r^2 of the squared error. Last column: GM / G0 x sqrt((1 - r_GM^2) / (1 - r_G0^2)), the ratio without it. This removes no systematic particle error; the readings use the scores of single runs.

| cell | stay / jump points | window | r G0 | r GM | r R2 | GM / G0 | GM / G0 without it |
|---|---|---|---|---|---|---|---|
| S3 | 4,096/512 | W1 | 0.21 | 0.21 | 0.04 | 1.006 | 1.006 |
| S3 | 4,096/512 | W2 | 0.07 | 0.11 | 0.04 | 0.577 | 0.575 |
| S3 | 4,096/512 | W5 | 0.10 | 0.10 | 0.04 | 0.881 | 0.881 |
| D3 | 4,096/512 | W1 | 0.08 | 0.11 | 0.07 | 0.945 | 0.943 |
| D3 | 4,096/512 | W2 | 0.15 | 0.20 | 0.08 | 0.710 | 0.704 |
| D3 | 4,096/512 | W5 | 0.17 | 0.19 | 0.14 | 0.826 | 0.824 |
| N3 | 4,096/512 | W1 | 0.08 | 0.09 | 0.05 | 1.006 | 1.005 |
| N3 | 4,096/512 | W2 | 0.07 | 0.20 | 0.04 | 0.862 | 0.847 |
| N3 | 4,096/512 | W5 | 0.06 | 0.11 | 0.05 | 0.956 | 0.952 |
| U3 | 4,096/512 | W1 | 0.09 | 0.10 | 0.03 | 1.001 | 1.000 |
| U3 | 4,096/512 | W5 | 0.06 | 0.07 | 0.04 | 1.000 | 1.000 |
| S5 | 16,384/2,048 | W1 | 0.31 | 0.31 | 0.10 | 1.000 | 1.000 |
| S5 | 16,384/2,048 | W2 | 0.15 | 0.17 | 0.05 | 0.260 | 0.258 |
| S5 | 16,384/2,048 | W5 | 0.29 | 0.19 | 0.08 | 0.623 | 0.639 |
| S5 | 4,096/512 | W1 | 0.19 | 0.19 | 0.19 | 1.000 | 1.000 |
| S5 | 4,096/512 | W2 | 0.19 | 0.18 | 0.22 | 0.268 | 0.268 |
| S5 | 4,096/512 | W5 | 0.18 | 0.16 | 0.20 | 0.658 | 0.661 |
| D5 | 16,384/2,048 | W1 | 0.18 | 0.21 | 0.08 | 0.976 | 0.970 |
| D5 | 16,384/2,048 | W2 | 0.18 | 0.31 | 0.09 | 0.579 | 0.559 |
| D5 | 16,384/2,048 | W5 | 0.30 | 0.36 | 0.22 | 0.741 | 0.724 |
| D5 | 4,096/512 | W1 | 0.29 | 0.33 | 0.14 | 0.979 | 0.965 |
| D5 | 4,096/512 | W2 | 0.23 | 0.35 | 0.15 | 0.581 | 0.559 |
| D5 | 4,096/512 | W5 | 0.40 | 0.46 | 0.31 | 0.734 | 0.714 |
| N5 | 16,384/2,048 | W1 | 0.40 | 0.40 | 0.07 | 1.000 | 1.000 |
| N5 | 16,384/2,048 | W2 | 0.11 | 0.22 | 0.07 | 0.605 | 0.593 |
| N5 | 16,384/2,048 | W5 | 0.20 | 0.26 | 0.07 | 0.817 | 0.806 |
| N5 | 4,096/512 | W1 | 0.26 | 0.26 | 0.20 | 1.000 | 1.000 |
| N5 | 4,096/512 | W2 | 0.14 | 0.24 | 0.08 | 0.495 | 0.485 |
| N5 | 4,096/512 | W5 | 0.17 | 0.20 | 0.11 | 0.695 | 0.690 |
| U5 | 16,384/2,048 | W1 | 0.22 | 0.22 | 0.11 | 1.002 | 1.002 |
| U5 | 16,384/2,048 | W5 | 0.20 | 0.20 | 0.10 | 1.002 | 1.001 |
| U5 | 4,096/512 | W1 | 0.23 | 0.23 | 0.16 | 1.001 | 1.001 |
| U5 | 4,096/512 | W5 | 0.23 | 0.27 | 0.16 | 1.012 | 1.001 |

## Raw errors: RMSE against the target

W0 segment 1; W1 later first visits, W2 returns (first two batches); W3, W4 their batches 3 to 10; W5 all batches after segment 1. E: exact filter without change points, E restarts: with a restart at every change. At d = 5 the main budget, 16,384/2,048 stay/jump points, comes first. Family D: prior mean = the constant guess 1.5; family mean = the constant mean target of the family, estimated on seeds 9700-9711, knowledge no arm has.

### S3, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| E | 0.0431 | 0.0501 | 0.0550 | 0.0319 | 0.0316 | 0.0372 |
| E restarts | 0.0431 | 0.0472 | 0.0480 | 0.0319 | 0.0315 | 0.0355 |
| X | 0.0442 | 0.7183 | 0.6776 | 0.1069 | 0.0609 | 0.3159 |
| B | 0.0406 | 0.0718 | 0.0754 | 0.0326 | 0.0343 | 0.0450 |
| G0 | 0.0430 | 0.0521 | 0.0556 | 0.0320 | 0.0320 | 0.0376 |
| G0+ | 0.0431 | 0.0522 | 0.0554 | 0.0321 | 0.0317 | 0.0375 |
| GP | 0.0430 | 0.0521 | 0.0555 | 0.0321 | 0.0319 | 0.0376 |
| GM | 0.0430 | 0.0524 | 0.0321 | 0.0321 | 0.0313 | 0.0332 |
| R2 | 0.0430 | 0.0471 | 0.0480 | 0.0319 | 0.0316 | 0.0355 |
| R3 | 0.0430 | 0.0471 | 0.0305 | 0.0319 | 0.0313 | 0.0324 |

### S5, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| X 16,384/2,048 | 0.1585 | 0.8892 | 0.9265 | 0.2094 | 0.2161 | 0.4522 |
| X 4,096/512 | 0.1880 | 0.9579 | 0.9814 | 0.2760 | 0.2735 | 0.5002 |
| B 16,384/2,048 | 0.1145 | 0.3632 | 0.3646 | 0.0949 | 0.1230 | 0.1930 |
| B 4,096/512 | 0.2102 | 0.5137 | 0.4441 | 0.2141 | 0.1918 | 0.2734 |
| G0 16,384/2,048 | 0.0496 | 0.1111 | 0.1470 | 0.0411 | 0.0462 | 0.0735 |
| G0 4,096/512 | 0.0506 | 0.1104 | 0.1424 | 0.0427 | 0.0395 | 0.0700 |
| G0+ 16,384/2,048 | 0.0495 | 0.1115 | 0.1461 | 0.0412 | 0.0445 | 0.0727 |
| G0+ 4,096/512 | 0.0504 | 0.1103 | 0.1430 | 0.0429 | 0.0394 | 0.0702 |
| GP 16,384/2,048 | 0.0496 | 0.1026 | 0.1387 | 0.0412 | 0.0393 | 0.0680 |
| GP 4,096/512 | 0.0506 | 0.1148 | 0.1443 | 0.0428 | 0.0399 | 0.0711 |
| GM 16,384/2,048 | 0.0496 | 0.1111 | 0.0382 | 0.0410 | 0.0374 | 0.0458 |
| GM 4,096/512 | 0.0506 | 0.1104 | 0.0381 | 0.0425 | 0.0376 | 0.0461 |
| R2 16,384/2,048 | 0.0496 | 0.0955 | 0.1500 | 0.0407 | 0.0398 | 0.0708 |
| R2 4,096/512 | 0.0506 | 0.0934 | 0.1424 | 0.0415 | 0.0394 | 0.0684 |
| R3 16,384/2,048 | 0.0496 | 0.0955 | 0.0376 | 0.0407 | 0.0374 | 0.0436 |
| R3 4,096/512 | 0.0506 | 0.0934 | 0.0377 | 0.0415 | 0.0374 | 0.0435 |
| R1 | 0.0743 | 0.1808 | 0.1414 | 0.0415 | 0.0833 | 0.0953 |
| V1 | 0.0531 | 0.1700 | 0.0399 | 0.0538 | 0.0377 | 0.0579 |
| V2 | 0.0527 | 0.3137 | 0.0384 | 0.0643 | 0.0377 | 0.0871 |
| GS 16,384/2,048 | 0.0496 | 0.1111 | 0.1470 | 0.0410 | 0.0470 | 0.0737 |
| GS 4,096/512 | 0.0506 | 0.1104 | 0.1424 | 0.0426 | 0.0394 | 0.0700 |
| G0t | 0.0544 | 0.0948 | 0.1374 | 0.0408 | 0.0401 | 0.0672 |
| GMt | 0.0544 | 0.0948 | 0.0384 | 0.0408 | 0.0375 | 0.0437 |

### D3, 64 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| prior mean | 0.4481 | 0.4521 | 0.4513 | 0.4521 | 0.4513 | 0.4515 |
| family mean | 0.2680 | 0.2695 | 0.2692 | 0.2695 | 0.2692 | 0.2693 |
| E | 0.2715 | 0.4294 | 0.4062 | 0.2242 | 0.2436 | 0.2820 |
| E restarts | 0.2715 | 0.4695 | 0.4524 | 0.2283 | 0.2520 | 0.3001 |
| X | 0.2919 | 0.4449 | 0.4108 | 0.2627 | 0.2714 | 0.3054 |
| B | 0.2652 | 0.4334 | 0.4122 | 0.2291 | 0.2442 | 0.2847 |
| G0 | 0.2747 | 0.4279 | 0.4102 | 0.2275 | 0.2433 | 0.2831 |
| G0+ | 0.2776 | 0.4293 | 0.4075 | 0.2261 | 0.2442 | 0.2829 |
| GP | 0.2747 | 0.4275 | 0.4058 | 0.2247 | 0.2447 | 0.2824 |
| GM | 0.2707 | 0.4043 | 0.2914 | 0.2114 | 0.2008 | 0.2339 |
| R2 | 0.2747 | 0.4653 | 0.4538 | 0.2282 | 0.2528 | 0.3004 |
| R3 | 0.2747 | 0.4653 | 0.1600 | 0.2282 | 0.1837 | 0.2173 |

### D5, 32 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| prior mean | 0.4577 | 0.4538 | 0.4546 | 0.4538 | 0.4546 | 0.4543 |
| family mean | 0.3018 | 0.2934 | 0.2951 | 0.2934 | 0.2951 | 0.2946 |
| X 16,384/2,048 | 0.3413 | 0.4318 | 0.4288 | 0.2939 | 0.2765 | 0.3168 |
| X 4,096/512 | 0.3546 | 0.4411 | 0.4308 | 0.2949 | 0.2789 | 0.3193 |
| B 16,384/2,048 | 0.3865 | 0.5049 | 0.4821 | 0.2961 | 0.3022 | 0.3464 |
| B 4,096/512 | 0.4570 | 0.5415 | 0.5360 | 0.3942 | 0.4056 | 0.4328 |
| G0 16,384/2,048 | 0.3226 | 0.4527 | 0.4332 | 0.2470 | 0.2418 | 0.2931 |
| G0 4,096/512 | 0.3458 | 0.4481 | 0.4384 | 0.2594 | 0.2551 | 0.3025 |
| G0+ 16,384/2,048 | 0.3263 | 0.4548 | 0.4347 | 0.2493 | 0.2407 | 0.2935 |
| G0+ 4,096/512 | 0.3478 | 0.4451 | 0.4385 | 0.2445 | 0.2518 | 0.2978 |
| GP 16,384/2,048 | 0.3275 | 0.4478 | 0.4310 | 0.2535 | 0.2422 | 0.2936 |
| GP 4,096/512 | 0.3478 | 0.4494 | 0.4396 | 0.2588 | 0.2575 | 0.3039 |
| GM 16,384/2,048 | 0.3240 | 0.4419 | 0.2507 | 0.2360 | 0.1585 | 0.2173 |
| GM 4,096/512 | 0.3362 | 0.4389 | 0.2546 | 0.2466 | 0.1630 | 0.2222 |
| R2 16,384/2,048 | 0.3226 | 0.4777 | 0.4580 | 0.2467 | 0.2497 | 0.3042 |
| R2 4,096/512 | 0.3458 | 0.4782 | 0.4584 | 0.2650 | 0.2593 | 0.3123 |
| R3 16,384/2,048 | 0.3226 | 0.4777 | 0.1557 | 0.2467 | 0.1466 | 0.2067 |
| R3 4,096/512 | 0.3458 | 0.4782 | 0.1577 | 0.2650 | 0.1544 | 0.2151 |
| R1 | 0.4311 | 0.4851 | 0.4924 | 0.2750 | 0.3301 | 0.3572 |
| V1 | 0.4316 | 0.5410 | 0.3295 | 0.3740 | 0.2690 | 0.3249 |
| V2 | 0.3858 | 0.5014 | 0.3068 | 0.3458 | 0.2159 | 0.2860 |
| GS 16,384/2,048 | 0.3218 | 0.4307 | 0.3896 | 0.2400 | 0.2226 | 0.2716 |
| GS 4,096/512 | 0.3441 | 0.4346 | 0.3911 | 0.2539 | 0.2441 | 0.2853 |
| G0t | 0.3476 | 0.4493 | 0.4309 | 0.2522 | 0.2494 | 0.2969 |
| GMt | 0.3536 | 0.4369 | 0.2600 | 0.2415 | 0.1643 | 0.2221 |

### N3, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| E | 0.0431 | 0.0506 | 0.0530 | 0.0320 | 0.0327 | 0.0373 |
| E restarts | 0.0431 | 0.0472 | 0.0508 | 0.0319 | 0.0327 | 0.0366 |
| X | 0.0488 | 0.7035 | 0.6698 | 0.0548 | 0.0473 | 0.3071 |
| B | 0.0432 | 0.0785 | 0.0730 | 0.0328 | 0.0338 | 0.0449 |
| G0 | 0.0430 | 0.0505 | 0.0532 | 0.0320 | 0.0327 | 0.0373 |
| G0+ | 0.0430 | 0.0508 | 0.0532 | 0.0320 | 0.0327 | 0.0374 |
| GP | 0.0430 | 0.0508 | 0.0531 | 0.0320 | 0.0326 | 0.0373 |
| GM | 0.0430 | 0.0508 | 0.0458 | 0.0320 | 0.0322 | 0.0357 |
| R2 | 0.0430 | 0.0470 | 0.0507 | 0.0321 | 0.0327 | 0.0366 |
| R3 | 0.0430 | 0.0470 | 0.0492 | 0.0321 | 0.0322 | 0.0360 |

### N5, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| X 16,384/2,048 | 0.1379 | 0.9757 | 0.9237 | 0.2564 | 0.2217 | 0.4684 |
| X 4,096/512 | 0.1899 | 0.9781 | 0.9419 | 0.2909 | 0.2594 | 0.4891 |
| B 16,384/2,048 | 0.1774 | 0.3423 | 0.3218 | 0.1037 | 0.0932 | 0.1700 |
| B 4,096/512 | 0.1693 | 0.4420 | 0.4706 | 0.2138 | 0.1964 | 0.2744 |
| G0 16,384/2,048 | 0.0493 | 0.1168 | 0.1231 | 0.0418 | 0.0400 | 0.0652 |
| G0 4,096/512 | 0.0495 | 0.1014 | 0.1408 | 0.0410 | 0.0504 | 0.0725 |
| G0+ 16,384/2,048 | 0.0495 | 0.1168 | 0.1225 | 0.0419 | 0.0399 | 0.0651 |
| G0+ 4,096/512 | 0.0493 | 0.1007 | 0.1408 | 0.0409 | 0.0533 | 0.0736 |
| GP 16,384/2,048 | 0.0493 | 0.1405 | 0.1217 | 0.0418 | 0.0400 | 0.0675 |
| GP 4,096/512 | 0.0495 | 0.1184 | 0.1281 | 0.0412 | 0.0400 | 0.0667 |
| GM 16,384/2,048 | 0.0493 | 0.1168 | 0.0744 | 0.0418 | 0.0391 | 0.0533 |
| GM 4,096/512 | 0.0495 | 0.1014 | 0.0696 | 0.0412 | 0.0390 | 0.0504 |
| R2 16,384/2,048 | 0.0493 | 0.0956 | 0.1165 | 0.0410 | 0.0400 | 0.0613 |
| R2 4,096/512 | 0.0495 | 0.1016 | 0.1268 | 0.0410 | 0.0403 | 0.0648 |
| R3 16,384/2,048 | 0.0493 | 0.0956 | 0.0642 | 0.0410 | 0.0391 | 0.0487 |
| R3 4,096/512 | 0.0495 | 0.1016 | 0.0652 | 0.0410 | 0.0391 | 0.0495 |

### U3, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| E | 0.0383 | 0.0514 | - | 0.0327 | - | 0.0372 |
| E restarts | 0.0383 | 0.0514 | - | 0.0327 | - | 0.0372 |
| X | 0.0403 | 0.6934 | - | 0.0700 | - | 0.3164 |
| B | 0.0432 | 0.0827 | - | 0.0330 | - | 0.0473 |
| G0 | 0.0383 | 0.0510 | - | 0.0327 | - | 0.0371 |
| G0+ | 0.0382 | 0.0510 | - | 0.0327 | - | 0.0371 |
| GP | 0.0383 | 0.0515 | - | 0.0328 | - | 0.0373 |
| GM | 0.0383 | 0.0511 | - | 0.0327 | - | 0.0371 |
| R2 | 0.0383 | 0.0514 | - | 0.0327 | - | 0.0372 |
| R3 | 0.0383 | 0.0514 | - | 0.0327 | - | 0.0372 |

### U5, 16 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| X 16,384/2,048 | 0.1287 | 0.9123 | - | 0.2124 | - | 0.4501 |
| X 4,096/512 | 0.1323 | 0.9288 | - | 0.2486 | - | 0.4711 |
| B 16,384/2,048 | 0.1143 | 0.3660 | - | 0.1235 | - | 0.1974 |
| B 4,096/512 | 0.1425 | 0.3939 | - | 0.1440 | - | 0.2183 |
| G0 16,384/2,048 | 0.0477 | 0.1233 | - | 0.0401 | - | 0.0658 |
| G0 4,096/512 | 0.0478 | 0.1309 | - | 0.0413 | - | 0.0692 |
| G0+ 16,384/2,048 | 0.0477 | 0.1232 | - | 0.0402 | - | 0.0658 |
| G0+ 4,096/512 | 0.0477 | 0.1307 | - | 0.0409 | - | 0.0689 |
| GP 16,384/2,048 | 0.0477 | 0.1255 | - | 0.0413 | - | 0.0672 |
| GP 4,096/512 | 0.0478 | 0.1277 | - | 0.0412 | - | 0.0680 |
| GM 16,384/2,048 | 0.0477 | 0.1235 | - | 0.0402 | - | 0.0659 |
| GM 4,096/512 | 0.0478 | 0.1310 | - | 0.0429 | - | 0.0700 |
| R2 16,384/2,048 | 0.0477 | 0.1225 | - | 0.0400 | - | 0.0654 |
| R2 4,096/512 | 0.0478 | 0.1240 | - | 0.0404 | - | 0.0662 |
| R3 16,384/2,048 | 0.0477 | 0.1225 | - | 0.0400 | - | 0.0654 |
| R3 4,096/512 | 0.0478 | 0.1240 | - | 0.0404 | - | 0.0662 |

### F5, 8 streams

| arm | W0 | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|---|
| E | 0.0962 | 0.1813 | 0.1754 | 0.0342 | 0.0359 | 0.0853 |
| E restarts | 0.0962 | 0.1813 | 0.1734 | 0.0342 | 0.0359 | 0.0847 |
| G0 16,384/2,048 | 0.0963 | 0.1796 | 0.1780 | 0.0343 | 0.0359 | 0.0859 |
| G0 4,096/512 | 0.0966 | 0.1822 | 0.1763 | 0.0348 | 0.0360 | 0.0858 |

## Storing diagnostics of GM

Per stream, mean of the repetitions: clouds stored at the first batch of a segment / stored elsewhere / changes without a store at their first batch.

| cell | stay / jump points | mean | streams |
|---|---|---|---|
| S3 | 4,096/512 | 13.8 / 0.0 / 0.2 | 6000: 14/0/0; 6001: 14/0/0; 6002: 13/0/1; 6003: 14/0/0; 6004: 13/0/1; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 13/0/1; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| S5 | 16,384/2,048 | 14.0 / 0.0 / 0.0 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| S5 | 4,096/512 | 14.0 / 0.0 / 0.0 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| D3 | 4,096/512 | 9.3 / 1.9 / 4.7 | 6000: 6/5/8; 6001: 4/0/10; 6002: 10.5/2/3.5; 6003: 7/4/7; 6004: 9/10/5; 6005: 4/1/10; 6006: 13/1/1; 6007: 7.5/2/6.5; 6008: 9/6.5/5; 6009: 13/1.5/1; 6010: 6/0/8; 6011: 10/0/4; 6012: 10/4/4; 6013: 5/4/9; 6014: 9/0/5; 6015: 5.5/2.5/8.5; 6016: 10/0/4; 6017: 12/0/2; 6018: 11/1/3; 6019: 13/0/1; 6020: 5/2/9; 6021: 11/7.5/3; 6022: 13/4/1; 6023: 12/3/2; 6024: 7/2/7; 6025: 12/3/2; 6026: 9/4/5; 6027: 1/0/13; 6028: 11/5/3; 6029: 8/0/6; 6030: 11/0/3; 6031: 13/3.5/1; 6032: 2.5/0/11.5; 6033: 6/0/8; 6034: 6/0/8; 6035: 8/1/6; 6036: 8/2/6; 6037: 13/1/1; 6038: 10/0/4; 6039: 9/2/5; 6040: 12/1/2; 6041: 3/3/11; 6042: 14/3.5/0; 6043: 6/0/8; 6044: 11/2/3; 6045: 12/2/2; 6046: 11/1/3; 6047: 9/1/5; 6048: 11/1.5/3; 6049: 8/2/6; 6050: 8/1/6; 6051: 11/0/3; 6052: 8/1/6; 6053: 14/1/0; 6054: 12/0/2; 6055: 13/0.5/1; 6056: 13/3/1; 6057: 8.5/5.5/5.5; 6058: 3/1/11; 6059: 11/3/3; 6060: 12/1/2; 6061: 11.5/2/2.5; 6062: 11/0/3; 6063: 10/0/4 |
| D5 | 16,384/2,048 | 11.8 / 2.9 / 2.2 | 6000: 13/3.5/1; 6001: 13/3.5/1; 6002: 11/3.5/3; 6003: 12/4/2; 6004: 13.5/2.5/0.5; 6005: 12.5/4/1.5; 6006: 10/4/4; 6007: 14/2/0; 6008: 14/2/0; 6009: 12/2/2; 6010: 12/1.5/2; 6011: 8/3/6; 6012: 9.5/4.5/4.5; 6013: 13/0/1; 6014: 13/4/1; 6015: 11/5/3; 6016: 11/0/3; 6017: 12/1/2; 6018: 13/2.5/1; 6019: 12/3/2; 6020: 13/2/1; 6021: 12/5.5/2; 6022: 8/1/6; 6023: 8/6.5/6; 6024: 12/7/2; 6025: 10/4/4; 6026: 14/1.5/0; 6027: 12/1/2; 6028: 12/0/2; 6029: 13/2/1; 6030: 11.5/1.5/2.5; 6031: 13/6/1 |
| D5 | 4,096/512 | 11.8 / 3.4 / 2.2 | 6000: 12.5/4/1.5; 6001: 13/4/1; 6002: 11/4/3; 6003: 12/4.5/2; 6004: 13.5/2.5/0.5; 6005: 12.5/4/1.5; 6006: 10.5/3.5/3.5; 6007: 14/2/0; 6008: 14/3.5/0; 6009: 13/3.5/1; 6010: 12/2/2; 6011: 8/2.5/6; 6012: 9/5.5/5; 6013: 13/1.5/1; 6014: 13/4/1; 6015: 11/5/3; 6016: 11/0/3; 6017: 12/2/2; 6018: 13/3/1; 6019: 12/4/2; 6020: 13/2/1; 6021: 12/6.5/2; 6022: 8/1.5/6; 6023: 8/9.5/6; 6024: 12/6.5/2; 6025: 10/3.5/4; 6026: 14/1.5/0; 6027: 12/1/2; 6028: 12/0/2; 6029: 13/2.5/1; 6030: 11.5/2/2.5; 6031: 13/6/1 |
| N3 | 4,096/512 | 13.6 / 0.0 / 0.4 | 6000: 14/0/0; 6001: 14/0/0; 6002: 13/0/1; 6003: 14/0/0; 6004: 13/0/1; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 12/0/2; 6009: 14/0/0; 6010: 14/0/0; 6011: 13.5/0/0.5; 6012: 13/0/1; 6013: 14/0/0; 6014: 14/0/0; 6015: 13/0/1 |
| N5 | 16,384/2,048 | 14.0 / 0.0 / 0.0 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| N5 | 4,096/512 | 14.0 / 0.0 / 0.0 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| U3 | 4,096/512 | 14.0 / 0.0 / 0.0 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 14/0/0; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| U5 | 16,384/2,048 | 13.9 / 0.0 / 0.1 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 13/0/1; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |
| U5 | 4,096/512 | 13.9 / 0.0 / 0.1 | 6000: 14/0/0; 6001: 14/0/0; 6002: 14/0/0; 6003: 14/0/0; 6004: 14/0/0; 6005: 14/0/0; 6006: 14/0/0; 6007: 14/0/0; 6008: 13/0/1; 6009: 14/0/0; 6010: 14/0/0; 6011: 14/0/0; 6012: 14/0/0; 6013: 14/0/0; 6014: 14/0/0; 6015: 14/0/0 |

## C. Cost per arm and batch, counted apart

Calls: means over the batches after segment 1. forward: simulator calls (one parameter vector, all rows); jacobian: calls that also return derivatives; rows and centres: the profile tables, possible because this simulator is additive; general: the forward calls that another simulator would need in their place; search: searches of the noise rule. Every arm is charged the whole jump sample it uses. Processor time is this machine's, the noise rule's search included and given apart.

### S3

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 64.3 | - |
| X | 8192 | 0 | 0 | 0 | 0 | 0 | 9.1 | 0.0 |
| B | 8192 | 0 | 0 | 0 | 0 | 0 | 7.9 | 0.0 |
| G0 | 4864 | 832 | 128 | 24 | 9166 | 0 | 11.5 | 0.0 |
| G0+ | 6144 | 832 | 128 | 24 | 9166 | 0 | 12.5 | 0.0 |
| GP | 4864 | 832 | 128 | 28 | 10709 | 0 | 11.2 | 0.0 |
| GM | 5883 | 832 | 128 | 24 | 9166 | 0 | 12.2 | 0.0 |
| R2 | 4813 | 832 | 128 | 24 | 9174 | 0 | 11.2 | 0.0 |
| R3 | 4795 | 773 | 119 | 22 | 8519 | 0 | 10.3 | 0.0 |

### S5

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| X 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 27.6 | 0.0 |
| X 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 0 | 11.2 | 0.0 |
| B 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 23.4 | 0.0 |
| B 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 0 | 8.6 | 0.0 |
| G0 16,384/2,048 | 18688 | 832 | 128 | 54 | 34700 | 0 | 30.0 | 0.0 |
| G0 4,096/512 | 4864 | 832 | 128 | 54 | 34758 | 0 | 14.2 | 0.0 |
| G0+ 16,384/2,048 | 19968 | 832 | 128 | 54 | 34700 | 0 | 31.1 | 0.0 |
| G0+ 4,096/512 | 6144 | 832 | 128 | 54 | 34758 | 0 | 15.5 | 0.0 |
| GP 16,384/2,048 | 18688 | 832 | 128 | 58 | 37331 | 0 | 30.6 | 0.0 |
| GP 4,096/512 | 4864 | 832 | 128 | 58 | 37327 | 0 | 14.3 | 0.0 |
| GM 16,384/2,048 | 19713 | 832 | 128 | 54 | 34700 | 0 | 31.6 | 0.0 |
| GM 4,096/512 | 5893 | 832 | 128 | 54 | 34758 | 0 | 14.8 | 0.0 |
| R2 16,384/2,048 | 18483 | 832 | 128 | 54 | 34705 | 0 | 32.2 | 0.0 |
| R2 4,096/512 | 4813 | 832 | 128 | 54 | 34762 | 0 | 13.9 | 0.0 |
| R3 16,384/2,048 | 18465 | 773 | 119 | 50 | 32235 | 0 | 30.1 | 0.0 |
| R3 4,096/512 | 4795 | 773 | 119 | 50 | 32281 | 0 | 13.1 | 0.0 |
| R1 | 5589 | 0 | 0 | 0 | 0 | 0 | 9.3 | 0.0 |
| V1 | 2591 | 0 | 0 | 0 | 0 | 0 | 5.2 | 0.0 |
| V2 | 6851 | 0 | 0 | 0 | 0 | 0 | 37.1 | 0.0 |
| GS 16,384/2,048 | 19713 | 832 | 128 | 54 | 34700 | 0 | 31.7 | 0.0 |
| GS 4,096/512 | 5893 | 832 | 128 | 54 | 34758 | 0 | 14.8 | 0.0 |
| G0t | 7773 | 6656 | 0 | 0 | 0 | 0 | 114.0 | 0.0 |
| GMt | 8806 | 6656 | 0 | 0 | 0 | 0 | 115.4 | 0.0 |
| P1-B-BRPC-E | 10054 | - | - | - | - | 0 | 182.1 | - |
| P1-C-BRPC-E | 3072 | - | - | - | - | 0 | 62.7 | - |
| P1-BRPC-F | 3072 | - | - | - | - | 0 | 5.2 | - |
| P1-B-BRPC-F | 10192 | - | - | - | - | 0 | 53.2 | - |
| P1-C-BRPC-F | 3072 | - | - | - | - | 0 | 8.7 | - |
| P3-B-BRPC-E | 89783 | - | - | - | - | 0 | 312.4 | - |
| P3-C-BRPC-E | 24576 | - | - | - | - | 0 | 85.4 | - |
| P3-BRPC-F | 24576 | - | - | - | - | 0 | 30.7 | - |
| P3-B-BRPC-F | 89673 | - | - | - | - | 0 | 153.1 | - |
| P3-C-BRPC-F | 24576 | - | - | - | - | 0 | 35.9 | - |
| P4-B-BRPC-E | 183559 | - | - | - | - | 0 | 497.7 | - |
| P4-C-BRPC-E | 49152 | - | - | - | - | 0 | 131.7 | - |
| P4-BRPC-F | 49152 | - | - | - | - | 0 | 77.1 | - |
| P4-B-BRPC-F | 183676 | - | - | - | - | 0 | 331.5 | - |
| P4-C-BRPC-F | 49152 | - | - | - | - | 0 | 82.8 | - |
| PT-BRPC-E | 3072 | - | - | - | - | 0 | 64.6 | - |
| PT-BRPC-F | 3072 | - | - | - | - | 0 | 8.3 | - |
| PT3-BRPC-F | 24576 | - | - | - | - | 0 | 37.4 | - |
| PT4-BRPC-F | 49152 | - | - | - | - | 0 | 79.6 | - |
| PH-B-BRPC-E | 9899 | - | - | - | - | 0 | 172.9 | - |
| PH-B-BRPC-F | 9942 | - | - | - | - | 0 | 54.2 | - |

### D3

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 64.5 | - |
| X | 8192 | 0 | 0 | 0 | 0 | 1 | 12.8 | 4.0 |
| B | 8192 | 0 | 0 | 0 | 0 | 1 | 11.6 | 4.0 |
| G0 | 4864 | 832 | 128 | 36 | 13671 | 1 | 15.2 | 4.0 |
| G0+ | 6144 | 832 | 128 | 36 | 13671 | 1 | 16.1 | 4.0 |
| GP | 4864 | 832 | 128 | 39 | 15092 | 1 | 14.9 | 4.0 |
| GM | 5856 | 832 | 128 | 36 | 13671 | 1 | 15.4 | 4.0 |
| R2 | 4813 | 832 | 128 | 36 | 13679 | 1 | 14.7 | 4.0 |
| R3 | 4795 | 773 | 119 | 33 | 12693 | 1 | 14.1 | 4.0 |

### D5

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| X 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 1 | 32.9 | 6.2 |
| X 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 1 | 14.7 | 6.2 |
| B 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 1 | 28.7 | 6.2 |
| B 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 1 | 13.4 | 6.2 |
| G0 16,384/2,048 | 18688 | 832 | 128 | 61 | 39088 | 1 | 35.7 | 6.2 |
| G0 4,096/512 | 4864 | 832 | 128 | 61 | 39098 | 1 | 18.8 | 6.2 |
| G0+ 16,384/2,048 | 19968 | 832 | 128 | 61 | 39088 | 1 | 37.0 | 6.2 |
| G0+ 4,096/512 | 6144 | 832 | 128 | 61 | 39098 | 1 | 20.1 | 6.2 |
| GP 16,384/2,048 | 18688 | 832 | 128 | 66 | 42357 | 1 | 36.3 | 6.2 |
| GP 4,096/512 | 4864 | 832 | 128 | 66 | 42541 | 1 | 19.1 | 6.2 |
| GM 16,384/2,048 | 20019 | 832 | 128 | 61 | 39088 | 1 | 37.6 | 6.2 |
| GM 4,096/512 | 6248 | 832 | 128 | 61 | 39098 | 1 | 20.3 | 6.2 |
| R2 16,384/2,048 | 18483 | 832 | 128 | 61 | 39093 | 1 | 38.7 | 6.2 |
| R2 4,096/512 | 4813 | 832 | 128 | 61 | 39098 | 1 | 19.5 | 6.2 |
| R3 16,384/2,048 | 18465 | 773 | 119 | 57 | 36290 | 1 | 36.5 | 6.2 |
| R3 4,096/512 | 4795 | 773 | 119 | 57 | 36293 | 1 | 18.7 | 6.2 |
| R1 | 4232 | 0 | 0 | 0 | 0 | 1 | 12.8 | 6.2 |
| V1 | 2522 | 0 | 0 | 0 | 0 | 1 | 11.1 | 6.2 |
| V2 | 5000 | 0 | 0 | 0 | 0 | 1 | 30.2 | 6.2 |
| GS 16,384/2,048 | 20019 | 832 | 128 | 61 | 39088 | 1 | 37.8 | 6.2 |
| GS 4,096/512 | 6248 | 832 | 128 | 61 | 39098 | 1 | 20.7 | 6.2 |
| G0t | 7422 | 6656 | 0 | 0 | 0 | 1 | 119.9 | 6.2 |
| GMt | 8776 | 6656 | 0 | 0 | 0 | 1 | 120.0 | 6.2 |
| P1-B-BRPC-E | 8640 | - | - | - | - | 0 | 178.7 | - |
| P1-C-BRPC-E | 3072 | - | - | - | - | 0 | 69.5 | - |
| P1-BRPC-F | 3072 | - | - | - | - | 0 | 5.8 | - |
| P1-B-BRPC-F | 9880 | - | - | - | - | 0 | 72.4 | - |
| P1-C-BRPC-F | 3072 | - | - | - | - | 0 | 8.9 | - |
| P2-B-BRPC-E | 11177 | - | - | - | - | 1 | 543.1 | - |
| P2-C-BRPC-E | 3072 | - | - | - | - | 1 | 81.7 | - |
| P2-BRPC-F | 3072 | - | - | - | - | 1 | 12.0 | - |
| P2-B-BRPC-F | 11678 | - | - | - | - | 1 | 148.0 | - |
| P2-C-BRPC-F | 3072 | - | - | - | - | 1 | 14.5 | - |
| P3-B-BRPC-E | 94570 | - | - | - | - | 1 | 556.5 | - |
| P3-C-BRPC-E | 24576 | - | - | - | - | 1 | 114.1 | - |
| P3-BRPC-F | 24576 | - | - | - | - | 1 | 42.6 | - |
| P3-B-BRPC-F | 98384 | - | - | - | - | 1 | 277.8 | - |
| P3-C-BRPC-F | 24576 | - | - | - | - | 1 | 46.1 | - |
| P4-B-BRPC-E | 189959 | - | - | - | - | 1 | 805.1 | - |
| P4-C-BRPC-E | 49152 | - | - | - | - | 1 | 156.0 | - |
| P4-BRPC-F | 49152 | - | - | - | - | 1 | 88.2 | - |
| P4-B-BRPC-F | 196667 | - | - | - | - | 1 | 439.8 | - |
| P4-C-BRPC-F | 49152 | - | - | - | - | 1 | 90.0 | - |
| PT-BRPC-E | 3072 | - | - | - | - | 1 | 74.4 | - |
| PT-BRPC-F | 3072 | - | - | - | - | 1 | 14.5 | - |
| PT3-BRPC-F | 24576 | - | - | - | - | 1 | 43.5 | - |
| PT4-BRPC-F | 49152 | - | - | - | - | 1 | 88.5 | - |
| PH-B-BRPC-E | 11033 | - | - | - | - | 1 | 410.8 | - |
| PH-B-BRPC-F | 11605 | - | - | - | - | 1 | 102.3 | - |

### N3

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 65.1 | - |
| X | 8192 | 0 | 0 | 0 | 0 | 0 | 9.1 | 0.0 |
| B | 8192 | 0 | 0 | 0 | 0 | 0 | 7.5 | 0.0 |
| G0 | 4864 | 832 | 128 | 24 | 9163 | 0 | 11.0 | 0.0 |
| G0+ | 6144 | 832 | 128 | 24 | 9163 | 0 | 11.8 | 0.0 |
| GP | 4864 | 832 | 128 | 29 | 11137 | 0 | 10.7 | 0.0 |
| GM | 6197 | 832 | 128 | 24 | 9163 | 0 | 11.7 | 0.0 |
| R2 | 4813 | 832 | 128 | 24 | 9164 | 0 | 10.6 | 0.0 |
| R3 | 4795 | 773 | 119 | 22 | 8518 | 0 | 9.7 | 0.0 |

### N5

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| X 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 25.4 | 0.0 |
| X 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 0 | 9.9 | 0.0 |
| B 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 20.9 | 0.0 |
| B 4,096/512 | 8192 | 0 | 0 | 0 | 0 | 0 | 7.9 | 0.0 |
| G0 16,384/2,048 | 18688 | 832 | 128 | 54 | 34796 | 0 | 27.6 | 0.0 |
| G0 4,096/512 | 4864 | 832 | 128 | 54 | 34782 | 0 | 13.6 | 0.0 |
| G0+ 16,384/2,048 | 19968 | 832 | 128 | 54 | 34796 | 0 | 29.1 | 0.0 |
| G0+ 4,096/512 | 6144 | 832 | 128 | 54 | 34782 | 0 | 14.8 | 0.0 |
| GP 16,384/2,048 | 18688 | 832 | 128 | 60 | 38572 | 0 | 28.1 | 0.0 |
| GP 4,096/512 | 4864 | 832 | 128 | 60 | 38601 | 0 | 13.9 | 0.0 |
| GM 16,384/2,048 | 20228 | 832 | 128 | 54 | 34796 | 0 | 29.2 | 0.0 |
| GM 4,096/512 | 6387 | 832 | 128 | 54 | 34782 | 0 | 14.7 | 0.0 |
| R2 16,384/2,048 | 18483 | 832 | 128 | 54 | 34821 | 0 | 29.6 | 0.0 |
| R2 4,096/512 | 4813 | 832 | 128 | 54 | 34811 | 0 | 13.1 | 0.0 |
| R3 16,384/2,048 | 18465 | 773 | 119 | 51 | 32333 | 0 | 27.5 | 0.0 |
| R3 4,096/512 | 4795 | 773 | 119 | 51 | 32321 | 0 | 12.1 | 0.0 |

### U3

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 64.2 | - |
| X | 12288 | 0 | 0 | 0 | 0 | 0 | 12.7 | 0.0 |
| B | 12288 | 0 | 0 | 0 | 0 | 0 | 10.4 | 0.0 |
| G0 | 4864 | 832 | 128 | 24 | 9308 | 0 | 10.0 | 0.0 |
| G0+ | 8704 | 832 | 128 | 24 | 9308 | 0 | 13.3 | 0.0 |
| GP | 4864 | 832 | 128 | 32 | 12185 | 0 | 10.3 | 0.0 |
| GM | 6755 | 832 | 128 | 24 | 9308 | 0 | 11.3 | 0.0 |
| R2 | 4813 | 832 | 128 | 24 | 9315 | 0 | 10.0 | 0.0 |
| R3 | 4813 | 832 | 128 | 24 | 9315 | 0 | 9.7 | 0.0 |

### U5

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| X 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 25.0 | 0.0 |
| X 4,096/512 | 12288 | 0 | 0 | 0 | 0 | 0 | 13.7 | 0.0 |
| B 16,384/2,048 | 24576 | 0 | 0 | 0 | 0 | 0 | 21.3 | 0.0 |
| B 4,096/512 | 12288 | 0 | 0 | 0 | 0 | 0 | 11.3 | 0.0 |
| G0 16,384/2,048 | 18688 | 832 | 128 | 54 | 34811 | 0 | 27.8 | 0.0 |
| G0 4,096/512 | 4864 | 832 | 128 | 54 | 34841 | 0 | 13.2 | 0.0 |
| G0+ 16,384/2,048 | 22528 | 832 | 128 | 54 | 34811 | 0 | 32.0 | 0.0 |
| G0+ 4,096/512 | 8704 | 832 | 128 | 54 | 34841 | 0 | 16.6 | 0.0 |
| GP 16,384/2,048 | 18688 | 832 | 128 | 62 | 39545 | 0 | 28.4 | 0.0 |
| GP 4,096/512 | 4864 | 832 | 128 | 62 | 39508 | 0 | 12.7 | 0.0 |
| GM 16,384/2,048 | 20576 | 832 | 128 | 54 | 34811 | 0 | 29.7 | 0.0 |
| GM 4,096/512 | 6752 | 832 | 128 | 54 | 34841 | 0 | 14.1 | 0.0 |
| R2 16,384/2,048 | 18483 | 832 | 128 | 54 | 34814 | 0 | 29.7 | 0.0 |
| R2 4,096/512 | 4813 | 832 | 128 | 54 | 34836 | 0 | 12.9 | 0.0 |
| R3 16,384/2,048 | 18483 | 832 | 128 | 54 | 34814 | 0 | 29.8 | 0.0 |
| R3 4,096/512 | 4813 | 832 | 128 | 54 | 34836 | 0 | 12.9 | 0.0 |

### F5

| arm | forward | jacobian | rows | centres | general | search | ms | of it search |
|---|---|---|---|---|---|---|---|---|
| E | - | - | - | - | - | - | 12.1 | - |
| G0 16,384/2,048 | 18688 | 832 | 128 | 49 | 31292 | 0 | 21.7 | 0.0 |
| G0 4,096/512 | 4864 | 832 | 128 | 49 | 31255 | 0 | 11.4 | 0.0 |

