# v5.11: the v5.8 veto under sharp 1-D likelihoods (final 1-D screen)

48 runs: eight settings x 3 stream seeds (1120, 1121, 1122) x two arms (l0k0 primary, l1k0 diagnostic), the W = 0.25 tuned file, --borrow flat original wflat:0.02 mix:log:0. Specification docs/notes/v511_spec.md; definitions calib/recall/summarize_v511.py. No threshold search, no rescue variants, no reversal of the l1k4 verdict. Interval [L, U] = the central 90 % filtered theta interval after batch t; x = theta* at batch t. Every history-eligible query; n = 1..6 (intervals), early n <= 3. Seeds: phases pooled; settings weighted equally (v5.9 aggregation). Score S = (U - L) + 20 [(L - x)+ + (x - U)+]. W = 0.02 is the MAE reference only (same runs; the screen records intervals of the run's W only). Screening evidence: three seeds of one generator.


| cell | interval / value | role |
|---|---|---|
| flat | lo_local / hi_local; flat | reference: the local filter (no history) |
| (0.45, 0.25) | distance.lo / hi where original fires, else local; original | the fixed rule (eps 0.45, W 0.25) = original |
| veto | original's (distance's) where original fires and lam of mix:log:0 > 1/3, else flat's | PRIMARY: the v5.8 veto (original iff it fires and lam of mix:log:0 > 1/3, else flat) |
| (0.45, 0.02) | wflat:0.02 (MAE only) | MAE reference (eps 0.45, W 0.02) = wflat:0.02; no interval |


| arm | lam | kappa | s2 | what |
|---|---|---|---|---|
| l0k0 | 0 | cov-len:0 | floor | lam 0, cov-len:0, floor (correct simulator, no tempering): PRIMARY |
| l1k0 | 1 | cov-len:0 | floor | lam 1, cov-len:0, floor (discrepant simulator, no tempering): diagnostic |

## Claims (l0k0)

- **no mitigation claim: reading 1 not met in l0k0**
- **no calibration-and-usefulness claim for the veto: the mitigation readings and v5.9's readings 2, 3 of the veto not met in l0k0**

Mitigation (readings 1 and 2, l0k0): no. Calibration and usefulness, limited to the correct simulator (readings 1 and 2 and v5.9's readings 1-3 of the veto, all in l0k0): no. v5.9's readings 1-3 of the veto in l1k0 (those readings alone; l1k0's readings 1 and 2 have no role): no. A claim spanning both configurations (the l0k0 claim and those readings in l1k0): no. The fixed rule is a comparator only. Reading 4 is reported without a role (Amendment 1).

## Readings 1 and 2 (l0k0 decides; l1k0 reported, no role)


| arm | reading | scope | what | value | limit | met |
|---|---|---|---|---|---|---|
| l0k0 | 1 | aggregate | premise: score of (0.45, 0.25) above flat's by more than 1e-9 (a positive excess to mitigate) | 0.1859 | > 0.1383 | yes |
| l0k0 | 1 | aggregate | a: score removed by the veto, S_fixed - S_veto, against half the excess, 0.5 (S_fixed - S_flat) | 0.0015 | >= 0.0238 | no |
| l0k0 | 1 | seeds | b: seeds whose veto score is below (<) the fixed rule's | 3 | >= 2 | yes |
| l0k0 | 1 | aggregate | c: coverage of the veto | 0.8071 | >= 0.8400 | no |
| l0k0 | 2 | H and P | revisit gain of the veto (S_flat - S_veto) against (2/3) max(0, gain of (0.45, 0.25)) | 0.0104 | >= 0.0070 | yes |
| l1k0 | 1 | aggregate | premise: score of (0.45, 0.25) above flat's by more than 1e-9 (a positive excess to mitigate) | 2.7405 | > 2.8402 | no |
| l1k0 | 1 | aggregate | a: score removed by the veto, S_fixed - S_veto, against half the excess, 0.5 (S_fixed - S_flat) | -0.0092 | >= -0.0498 | yes |
| l1k0 | 1 | seeds | b: seeds whose veto score is below (<) the fixed rule's | 0 | >= 2 | no |
| l1k0 | 1 | aggregate | c: coverage of the veto | 0.6005 | >= 0.8400 | no |
| l1k0 | 2 | H and P | revisit gain of the veto (S_flat - S_veto) against (2/3) max(0, gain of (0.45, 0.25)) | 0.0134 | >= 0.0217 | no |

Reading 1 (first visits, n = 1, eight settings): scores, the excess S_fixed - S_flat, the part removed S_fixed - S_veto and its share of the excess ('-' where the premise S_fixed > S_flat + 1e-9 is not met: no excess to share), coverage, and per seed flat / fixed / veto (veto below fixed?):

| arm | S_flat | S_fixed | S_veto | excess | removed | share removed | coverage flat / fixed / veto | per seed |
|---|---|---|---|---|---|---|---|---|
| l0k0 | 0.1383 | 0.1859 | 0.1843 | +0.0475 | +0.0015 | 0.0325 | 0.9077 / 0.8095 / 0.8071 | 1120: 0.1457 / 0.2039 / 0.2016 (yes); 1121: 0.1431 / 0.2081 / 0.2072 (yes); 1122: 0.1262 / 0.1457 / 0.1442 (yes) |
| l1k0 | 2.8402 | 2.7405 | 2.7497 | -0.0997 | -0.0092 | - | 0.6325 / 0.6056 / 0.6005 | 1120: 3.3635 / 3.3596 / 3.3692 (no); 1121: 2.8658 / 2.7593 / 2.7711 (no); 1122: 2.2913 / 2.1026 / 2.1089 (no) |

Reading 2 (revisits, n <= 3, H and P combined): scores flat / fixed / veto, gains over flat, per seed fixed / veto gains, and the revisits the veto blocks (of the queries; H = original fires):

| arm | score flat / fixed / veto | gain fixed | gain veto | branch | per seed (fixed / veto) | queries | blocked revisits |
|---|---|---|---|---|---|---|---|
| l0k0 | 0.1196 / 0.1092 / 0.1092 | +0.0104 | +0.0104 | fixed gain positive: 2/3 of it | 1120: +0.0139 / +0.0139; 1121: +0.0121 / +0.0121; 1122: +0.0052 / +0.0052 | 2520 | 0 of 2520 (2520 H) |
| l1k0 | 2.6264 / 2.5939 / 2.6130 | +0.0325 | +0.0134 | fixed gain positive: 2/3 of it | 1120: +0.0134 / -0.0381; 1121: -0.2013 / -0.2016; 1122: +0.2854 / +0.2799 | 2520 | 26 of 2520 (2505 H) |

- l0k0: the veto blocks none of the 2520 early revisits in H and P: there its decisions are the fixed rule's and the two gains identical, so reading 2 reduces to a nonnegative fixed gain; a pass is preservation by identical decisions, not an improvement by the veto.

## Reading 3: v5.9's readings 1-3 on the veto and the fixed rule (both arms)

n = 1..3, all visits, all eight settings (summarize_v59.reading1, reading2, reading3 unchanged: 1 marginal calibration, 2 heterogeneity, 3 usefulness against flat). v5.9's score against (0.45, 0.02): not available (no W = 0.02 interval).

| arm | cell | 1 | 2 (conditions met) | 3 | cov / below / above / width / score | flat cov / below / above / width / score | statement |
|---|---|---|---|---|---|---|---|
| l0k0 | veto | yes | no (24/26) | no | 0.9040 / 0.0358 / 0.0602 / 0.0931 / 0.1212 | 0.9340 / 0.0286 / 0.0374 / 0.1006 / 0.1127 | veto: v5.9's readings 2, 3 not met |
| l0k0 | (0.45, 0.25) | yes | no (23/26) | no | 0.9057 / 0.0350 / 0.0593 / 0.0938 / 0.1215 | 0.9340 / 0.0286 / 0.0374 / 0.1006 / 0.1127 | (0.45, 0.25): v5.9's readings 2, 3 not met |
| l1k0 | veto | no | no (0/26) | no | 0.6014 / 0.3331 / 0.0655 / 0.2810 / 2.5241 | 0.6104 / 0.3336 / 0.0559 / 0.3554 / 2.5760 | veto: v5.9's readings 1, 2, 3 not met |
| l1k0 | (0.45, 0.25) | no | no (0/26) | no | 0.6040 / 0.3311 / 0.0649 / 0.2849 / 2.5007 | 0.6104 / 0.3336 / 0.0559 / 0.3554 / 2.5760 | (0.45, 0.25): v5.9's readings 1, 2, 3 not met |

Every condition (v5.9's numbering):

| arm | cell | v5.9 reading | scope | what | value | limit | met |
|---|---|---|---|---|---|---|---|
| l0k0 | veto | 1 | aggregate | coverage | 0.9040 | in [0.87, 0.93] | yes |
| l0k0 | veto | 1 | aggregate | below-tail (x < L) | 0.0358 | in [0.02, 0.08] | yes |
| l0k0 | veto | 1 | aggregate | above-tail (x > U) | 0.0602 | in [0.02, 0.08] | yes |
| l0k0 | veto | 1 | aggregate | abs(below - above) | 0.0244 | <= 0.0300 | yes |
| l0k0 | veto | 1 | seeds | seeds whose aggregate meets all four | 2 | >= 2 | yes |
| l0k0 | veto | 2 | H first | coverage | 0.8765 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | H first | abs(below - above) | 0.0000 | <= 0.0600 | yes |
| l0k0 | veto | 2 | H rev | coverage | 0.9135 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | H rev | abs(below - above) | 0.0024 | <= 0.0600 | yes |
| l0k0 | veto | 2 | P first | coverage | 0.8827 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | P first | abs(below - above) | 0.0556 | <= 0.0600 | yes |
| l0k0 | veto | 2 | P rev | coverage | 0.9190 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | P rev | abs(below - above) | 0.0032 | <= 0.0600 | yes |
| l0k0 | veto | 2 | H_nr10 first | coverage | 0.9136 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | H_nr10 first | abs(below - above) | 0.0123 | <= 0.0600 | yes |
| l0k0 | veto | 2 | P_nr10 first | coverage | 0.8765 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | P_nr10 first | abs(below - above) | 0.0000 | <= 0.0600 | yes |
| l0k0 | veto | 2 | H_nr18w first | coverage | 0.8889 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | H_nr18w first | abs(below - above) | 0.0392 | <= 0.0600 | yes |
| l0k0 | veto | 2 | P_nr18w first | coverage | 0.9118 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | P_nr18w first | abs(below - above) | 0.0229 | <= 0.0600 | yes |
| l0k0 | veto | 2 | H_stairs80 first | coverage | 0.9015 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | H_stairs80 first | abs(below - above) | 0.0759 | <= 0.0600 | no |
| l0k0 | veto | 2 | P_stairs80 first | coverage | 0.9156 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | P_stairs80 first | abs(below - above) | 0.0563 | <= 0.0600 | yes |
| l0k0 | veto | 2 | n = 1 | coverage | 0.8274 | in [0.84, 0.96] | no |
| l0k0 | veto | 2 | n = 1 | abs(below - above) | 0.0498 | <= 0.0600 | yes |
| l0k0 | veto | 2 | n = 2 | coverage | 0.9468 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | n = 2 | abs(below - above) | 0.0177 | <= 0.0600 | yes |
| l0k0 | veto | 2 | n = 3 | coverage | 0.9378 | in [0.84, 0.96] | yes |
| l0k0 | veto | 2 | n = 3 | abs(below - above) | 0.0058 | <= 0.0600 | yes |
| l0k0 | veto | 3 | aggregate | mean width against flat's | 0.0931 | <= 0.1006 | yes |
| l0k0 | veto | 3 | aggregate | mean interval score against 0.95 x flat's | 0.1212 | <= 0.1070 | no |
| l0k0 | veto | 3 | seeds | seeds whose aggregate score is below flat's | 0 | >= 2 | no |
| l0k0 | (0.45, 0.25) | 1 | aggregate | coverage | 0.9057 | in [0.87, 0.93] | yes |
| l0k0 | (0.45, 0.25) | 1 | aggregate | below-tail (x < L) | 0.0350 | in [0.02, 0.08] | yes |
| l0k0 | (0.45, 0.25) | 1 | aggregate | above-tail (x > U) | 0.0593 | in [0.02, 0.08] | yes |
| l0k0 | (0.45, 0.25) | 1 | aggregate | abs(below - above) | 0.0244 | <= 0.0300 | yes |
| l0k0 | (0.45, 0.25) | 1 | seeds | seeds whose aggregate meets all four | 2 | >= 2 | yes |
| l0k0 | (0.45, 0.25) | 2 | H first | coverage | 0.8765 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | H first | abs(below - above) | 0.0000 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | H rev | coverage | 0.9135 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | H rev | abs(below - above) | 0.0024 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | P first | coverage | 0.8889 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | P first | abs(below - above) | 0.0617 | <= 0.0600 | no |
| l0k0 | (0.45, 0.25) | 2 | P rev | coverage | 0.9190 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | P rev | abs(below - above) | 0.0032 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | H_nr10 first | coverage | 0.9136 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | H_nr10 first | abs(below - above) | 0.0123 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | P_nr10 first | coverage | 0.8827 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | P_nr10 first | abs(below - above) | 0.0062 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | H_nr18w first | coverage | 0.8856 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | H_nr18w first | abs(below - above) | 0.0425 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | P_nr18w first | coverage | 0.9216 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | P_nr18w first | abs(below - above) | 0.0261 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | H_stairs80 first | coverage | 0.9015 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | H_stairs80 first | abs(below - above) | 0.0759 | <= 0.0600 | no |
| l0k0 | (0.45, 0.25) | 2 | P_stairs80 first | coverage | 0.9156 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | P_stairs80 first | abs(below - above) | 0.0563 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | n = 1 | coverage | 0.8299 | in [0.84, 0.96] | no |
| l0k0 | (0.45, 0.25) | 2 | n = 1 | abs(below - above) | 0.0522 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | n = 2 | coverage | 0.9494 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | n = 2 | abs(below - above) | 0.0151 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 2 | n = 3 | coverage | 0.9378 | in [0.84, 0.96] | yes |
| l0k0 | (0.45, 0.25) | 2 | n = 3 | abs(below - above) | 0.0058 | <= 0.0600 | yes |
| l0k0 | (0.45, 0.25) | 3 | aggregate | mean width against flat's | 0.0938 | <= 0.1006 | yes |
| l0k0 | (0.45, 0.25) | 3 | aggregate | mean interval score against 0.95 x flat's | 0.1215 | <= 0.1070 | no |
| l0k0 | (0.45, 0.25) | 3 | seeds | seeds whose aggregate score is below flat's | 0 | >= 2 | no |
| l1k0 | veto | 1 | aggregate | coverage | 0.6014 | in [0.87, 0.93] | no |
| l1k0 | veto | 1 | aggregate | below-tail (x < L) | 0.3331 | in [0.02, 0.08] | no |
| l1k0 | veto | 1 | aggregate | above-tail (x > U) | 0.0655 | in [0.02, 0.08] | yes |
| l1k0 | veto | 1 | aggregate | abs(below - above) | 0.2676 | <= 0.0300 | no |
| l1k0 | veto | 1 | seeds | seeds whose aggregate meets all four | 0 | >= 2 | no |
| l1k0 | veto | 2 | H first | coverage | 0.6852 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | H first | abs(below - above) | 0.2407 | <= 0.0600 | no |
| l1k0 | veto | 2 | H rev | coverage | 0.7270 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | H rev | abs(below - above) | 0.1730 | <= 0.0600 | no |
| l1k0 | veto | 2 | P first | coverage | 0.4691 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | P first | abs(below - above) | 0.3827 | <= 0.0600 | no |
| l1k0 | veto | 2 | P rev | coverage | 0.4738 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | P rev | abs(below - above) | 0.3373 | <= 0.0600 | no |
| l1k0 | veto | 2 | H_nr10 first | coverage | 0.6914 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | H_nr10 first | abs(below - above) | 0.1481 | <= 0.0600 | no |
| l1k0 | veto | 2 | P_nr10 first | coverage | 0.4383 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | P_nr10 first | abs(below - above) | 0.3642 | <= 0.0600 | no |
| l1k0 | veto | 2 | H_nr18w first | coverage | 0.6993 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | H_nr18w first | abs(below - above) | 0.1503 | <= 0.0600 | no |
| l1k0 | veto | 2 | P_nr18w first | coverage | 0.4837 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | P_nr18w first | abs(below - above) | 0.3464 | <= 0.0600 | no |
| l1k0 | veto | 2 | H_stairs80 first | coverage | 0.7722 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | H_stairs80 first | abs(below - above) | 0.1997 | <= 0.0600 | no |
| l1k0 | veto | 2 | P_stairs80 first | coverage | 0.5309 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | P_stairs80 first | abs(below - above) | 0.4086 | <= 0.0600 | no |
| l1k0 | veto | 2 | n = 1 | coverage | 0.6135 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | n = 1 | abs(below - above) | 0.2161 | <= 0.0600 | no |
| l1k0 | veto | 2 | n = 2 | coverage | 0.6199 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | n = 2 | abs(below - above) | 0.2644 | <= 0.0600 | no |
| l1k0 | veto | 2 | n = 3 | coverage | 0.5708 | in [0.84, 0.96] | no |
| l1k0 | veto | 2 | n = 3 | abs(below - above) | 0.3222 | <= 0.0600 | no |
| l1k0 | veto | 3 | aggregate | mean width against flat's | 0.2810 | <= 0.3554 | yes |
| l1k0 | veto | 3 | aggregate | mean interval score against 0.95 x flat's | 2.5241 | <= 2.4472 | no |
| l1k0 | veto | 3 | seeds | seeds whose aggregate score is below flat's | 2 | >= 2 | yes |
| l1k0 | (0.45, 0.25) | 1 | aggregate | coverage | 0.6040 | in [0.87, 0.93] | no |
| l1k0 | (0.45, 0.25) | 1 | aggregate | below-tail (x < L) | 0.3311 | in [0.02, 0.08] | no |
| l1k0 | (0.45, 0.25) | 1 | aggregate | above-tail (x > U) | 0.0649 | in [0.02, 0.08] | yes |
| l1k0 | (0.45, 0.25) | 1 | aggregate | abs(below - above) | 0.2662 | <= 0.0300 | no |
| l1k0 | (0.45, 0.25) | 1 | seeds | seeds whose aggregate meets all four | 0 | >= 2 | no |
| l1k0 | (0.45, 0.25) | 2 | H first | coverage | 0.6852 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | H first | abs(below - above) | 0.2407 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | H rev | coverage | 0.7278 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | H rev | abs(below - above) | 0.1738 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | P first | coverage | 0.4753 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | P first | abs(below - above) | 0.3889 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | P rev | coverage | 0.4738 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | P rev | abs(below - above) | 0.3373 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | H_nr10 first | coverage | 0.6914 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | H_nr10 first | abs(below - above) | 0.1481 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | P_nr10 first | coverage | 0.4383 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | P_nr10 first | abs(below - above) | 0.3642 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | H_nr18w first | coverage | 0.7026 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | H_nr18w first | abs(below - above) | 0.1536 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | P_nr18w first | coverage | 0.4967 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | P_nr18w first | abs(below - above) | 0.3333 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | H_stairs80 first | coverage | 0.7736 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | H_stairs80 first | abs(below - above) | 0.1983 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | P_stairs80 first | coverage | 0.5323 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | P_stairs80 first | abs(below - above) | 0.4072 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | n = 1 | coverage | 0.6185 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | n = 1 | abs(below - above) | 0.2111 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | n = 2 | coverage | 0.6199 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | n = 2 | abs(below - above) | 0.2675 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 2 | n = 3 | coverage | 0.5736 | in [0.84, 0.96] | no |
| l1k0 | (0.45, 0.25) | 2 | n = 3 | abs(below - above) | 0.3200 | <= 0.0600 | no |
| l1k0 | (0.45, 0.25) | 3 | aggregate | mean width against flat's | 0.2849 | <= 0.3554 | yes |
| l1k0 | (0.45, 0.25) | 3 | aggregate | mean interval score against 0.95 x flat's | 2.5007 | <= 2.4472 | no |
| l1k0 | (0.45, 0.25) | 3 | seeds | seeds whose aggregate score is below flat's | 2 | >= 2 | yes |

## Reading 4: v5.8's 1-D MAE adoption checks (reported, no role)

l0k0: not met, l1k0: not met.

| arm | reading | setting | what | value | limit | met |
|---|---|---|---|---|---|---|
| l0k0 | 4 (1-D 1) | H | first ratio of the veto | 1.0269 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | P | first ratio of the veto | 1.2320 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | H_nr10 | first ratio of the veto | 1.1671 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | P_nr10 | first ratio of the veto | 1.1653 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | H_nr18w | first ratio of the veto | 1.1720 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | P_nr18w | first ratio of the veto | 1.1155 | <= 1.0200 | no |
| l0k0 | 4 (1-D 1) | H_stairs80 | first ratio of the veto | 0.9466 | <= 1.0200 | yes |
| l0k0 | 4 (1-D 1) | P_stairs80 | first ratio of the veto | 0.9500 | <= 1.0200 | yes |
| l0k0 | 4 (1-D 2) | H | revisit gain of the veto against (2/3) max(0, gain of (0.45, 0.02)) | 0.0017 | >= 0.0011 | yes |
| l0k0 | 4 (1-D 2) | P | revisit gain of the veto against (2/3) max(0, gain of (0.45, 0.02)) | 0.0023 | >= 0.0016 | yes |
| l0k0 | 4 (1-D 3) | eight settings | mean early MAE ratio (all visits) of the veto against that of (0.45, 0.25) | 1.0482 | < 1.0521 | yes |
| l1k0 | 4 (1-D 1) | H | first ratio of the veto | 1.0151 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | P | first ratio of the veto | 0.9470 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | H_nr10 | first ratio of the veto | 0.9824 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | P_nr10 | first ratio of the veto | 0.9943 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | H_nr18w | first ratio of the veto | 0.9872 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | P_nr18w | first ratio of the veto | 0.9879 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | H_stairs80 | first ratio of the veto | 0.7915 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 1) | P_stairs80 | first ratio of the veto | 0.8431 | <= 1.0200 | yes |
| l1k0 | 4 (1-D 2) | H | revisit gain of the veto against (2/3) max(0, gain of (0.45, 0.02)) | 0.0267 | >= 0.0199 | yes |
| l1k0 | 4 (1-D 2) | P | revisit gain of the veto against (2/3) max(0, gain of (0.45, 0.02)) | 0.0010 | >= 0.0001 | yes |
| l1k0 | 4 (1-D 3) | eight settings | mean early MAE ratio (all visits) of the veto against that of (0.45, 0.25) | 0.9303 | < 0.9250 | no |

Early MAE (n <= 3) by cell: first / ratio to flat (per seed) / rev / gain / all / all ratio (seed means).

| arm | setting | cell | MAE first | first ratio (seeds) | MAE rev | gain | MAE all | all ratio |
|---|---|---|---|---|---|---|---|---|
| l0k0 | H | flat | 0.0227 | 1.0000 (1.0000, 1.0000, 1.0000) | 0.0209 | +0.0000 | 0.0211 | 1.0000 |
| l0k0 | H | (0.45, 0.02) | 0.0252 | 1.1113 (1.3857, 0.8886, 1.1504) | 0.0191 | +0.0017 | 0.0198 | 0.9416 |
| l0k0 | H | (0.45, 0.25) | 0.0237 | 1.0421 (1.1716, 0.9111, 1.0947) | 0.0192 | +0.0017 | 0.0197 | 0.9349 |
| l0k0 | H | veto | 0.0233 | 1.0269 (1.1143, 0.9149, 1.0939) | 0.0192 | +0.0017 | 0.0197 | 0.9330 |
| l0k0 | P | flat | 0.0216 | 1.0000 (1.0000, 1.0000, 1.0000) | 0.0223 | +0.0000 | 0.0222 | 1.0000 |
| l0k0 | P | (0.45, 0.02) | 0.0277 | 1.2833 (1.4917, 1.2280, 1.1152) | 0.0199 | +0.0024 | 0.0208 | 0.9356 |
| l0k0 | P | (0.45, 0.25) | 0.0265 | 1.2271 (1.3718, 1.1931, 1.1066) | 0.0200 | +0.0023 | 0.0207 | 0.9352 |
| l0k0 | P | veto | 0.0266 | 1.2320 (1.3729, 1.1967, 1.1166) | 0.0200 | +0.0023 | 0.0208 | 0.9358 |
| l0k0 | H_nr10 | flat | 0.0197 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0197 | 1.0000 |
| l0k0 | H_nr10 | (0.45, 0.02) | 0.0281 | 1.4272 (1.5215, 1.5295, 1.1798) | - | - | 0.0281 | 1.4272 |
| l0k0 | H_nr10 | (0.45, 0.25) | 0.0238 | 1.2045 (1.2626, 1.2850, 1.0276) | - | - | 0.0238 | 1.2045 |
| l0k0 | H_nr10 | veto | 0.0230 | 1.1671 (1.2252, 1.2189, 1.0307) | - | - | 0.0230 | 1.1671 |
| l0k0 | P_nr10 | flat | 0.0247 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0247 | 1.0000 |
| l0k0 | P_nr10 | (0.45, 0.02) | 0.0315 | 1.2735 (1.2825, 1.4137, 1.1203) | - | - | 0.0315 | 1.2735 |
| l0k0 | P_nr10 | (0.45, 0.25) | 0.0285 | 1.1543 (1.0663, 1.2810, 1.1218) | - | - | 0.0285 | 1.1543 |
| l0k0 | P_nr10 | veto | 0.0288 | 1.1653 (1.0919, 1.2864, 1.1225) | - | - | 0.0288 | 1.1653 |
| l0k0 | H_nr18w | flat | 0.0192 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0192 | 1.0000 |
| l0k0 | H_nr18w | (0.45, 0.02) | 0.0250 | 1.3025 (1.3471, 1.3495, 1.1980) | - | - | 0.0250 | 1.3025 |
| l0k0 | H_nr18w | (0.45, 0.25) | 0.0225 | 1.1722 (1.1810, 1.2257, 1.0988) | - | - | 0.0225 | 1.1722 |
| l0k0 | H_nr18w | veto | 0.0225 | 1.1720 (1.1949, 1.2034, 1.1098) | - | - | 0.0225 | 1.1720 |
| l0k0 | P_nr18w | flat | 0.0218 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0218 | 1.0000 |
| l0k0 | P_nr18w | (0.45, 0.02) | 0.0271 | 1.2436 (1.1876, 1.2969, 1.2447) | - | - | 0.0271 | 1.2436 |
| l0k0 | P_nr18w | (0.45, 0.25) | 0.0244 | 1.1190 (1.1026, 1.1436, 1.1100) | - | - | 0.0244 | 1.1190 |
| l0k0 | P_nr18w | veto | 0.0243 | 1.1155 (1.1148, 1.1396, 1.0910) | - | - | 0.0243 | 1.1155 |
| l0k0 | H_stairs80 | flat | 0.0201 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0201 | 1.0000 |
| l0k0 | H_stairs80 | (0.45, 0.02) | 0.0190 | 0.9482 (0.9589, 0.9840, 0.9027) | - | - | 0.0190 | 0.9482 |
| l0k0 | H_stairs80 | (0.45, 0.25) | 0.0190 | 0.9466 (0.9604, 0.9799, 0.9007) | - | - | 0.0190 | 0.9466 |
| l0k0 | H_stairs80 | veto | 0.0190 | 0.9466 (0.9604, 0.9799, 0.9007) | - | - | 0.0190 | 0.9466 |
| l0k0 | P_stairs80 | flat | 0.0220 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.0220 | 1.0000 |
| l0k0 | P_stairs80 | (0.45, 0.02) | 0.0208 | 0.9473 (0.9445, 0.9394, 0.9584) | - | - | 0.0208 | 0.9473 |
| l0k0 | P_stairs80 | (0.45, 0.25) | 0.0209 | 0.9500 (0.9505, 0.9402, 0.9598) | - | - | 0.0209 | 0.9500 |
| l0k0 | P_stairs80 | veto | 0.0209 | 0.9500 (0.9505, 0.9402, 0.9598) | - | - | 0.0209 | 0.9500 |
| l1k0 | H | flat | 0.1651 | 1.0000 (1.0000, 1.0000, 1.0000) | 0.1736 | +0.0000 | 0.1726 | 1.0000 |
| l1k0 | H | (0.45, 0.02) | 0.1703 | 1.0320 (1.0796, 0.9869, 1.0219) | 0.1437 | +0.0299 | 0.1468 | 0.8502 |
| l1k0 | H | (0.45, 0.25) | 0.1673 | 1.0134 (1.0353, 0.9902, 1.0138) | 0.1461 | +0.0275 | 0.1485 | 0.8604 |
| l1k0 | H | veto | 0.1676 | 1.0151 (1.0391, 0.9907, 1.0136) | 0.1469 | +0.0267 | 0.1493 | 0.8647 |
| l1k0 | P | flat | 0.2361 | 1.0000 (1.0000, 1.0000, 1.0000) | 0.2633 | +0.0000 | 0.2602 | 1.0000 |
| l1k0 | P | (0.45, 0.02) | 0.2182 | 0.9242 (0.9615, 0.9530, 0.8551) | 0.2632 | +0.0002 | 0.2580 | 0.9916 |
| l1k0 | P | (0.45, 0.25) | 0.2150 | 0.9109 (0.9544, 0.9881, 0.7986) | 0.2622 | +0.0011 | 0.2568 | 0.9869 |
| l1k0 | P | veto | 0.2236 | 0.9470 (0.9551, 0.9891, 0.9063) | 0.2623 | +0.0010 | 0.2579 | 0.9910 |
| l1k0 | H_nr10 | flat | 0.1845 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.1845 | 1.0000 |
| l1k0 | H_nr10 | (0.45, 0.02) | 0.1838 | 0.9961 (0.9465, 1.0199, 1.0278) | - | - | 0.1838 | 0.9961 |
| l1k0 | H_nr10 | (0.45, 0.25) | 0.1814 | 0.9830 (0.9393, 0.9879, 1.0288) | - | - | 0.1814 | 0.9830 |
| l1k0 | H_nr10 | veto | 0.1813 | 0.9824 (0.9322, 0.9944, 1.0278) | - | - | 0.1813 | 0.9824 |
| l1k0 | P_nr10 | flat | 0.2880 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.2880 | 1.0000 |
| l1k0 | P_nr10 | (0.45, 0.02) | 0.2677 | 0.9293 (0.8840, 0.9934, 0.9909) | - | - | 0.2677 | 0.9293 |
| l1k0 | P_nr10 | (0.45, 0.25) | 0.2862 | 0.9937 (1.0009, 0.9793, 0.9884) | - | - | 0.2862 | 0.9937 |
| l1k0 | P_nr10 | veto | 0.2864 | 0.9943 (1.0063, 0.9676, 0.9884) | - | - | 0.2864 | 0.9943 |
| l1k0 | H_nr18w | flat | 0.1760 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.1760 | 1.0000 |
| l1k0 | H_nr18w | (0.45, 0.02) | 0.1708 | 0.9708 (0.9504, 0.9617, 1.0009) | - | - | 0.1708 | 0.9708 |
| l1k0 | H_nr18w | (0.45, 0.25) | 0.1706 | 0.9695 (0.9321, 0.9681, 1.0023) | - | - | 0.1706 | 0.9695 |
| l1k0 | H_nr18w | veto | 0.1737 | 0.9872 (0.9960, 0.9700, 1.0053) | - | - | 0.1737 | 0.9872 |
| l1k0 | P_nr18w | flat | 0.2690 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.2690 | 1.0000 |
| l1k0 | P_nr18w | (0.45, 0.02) | 0.2657 | 0.9880 (0.9137, 1.0036, 1.0717) | - | - | 0.2657 | 0.9880 |
| l1k0 | P_nr18w | (0.45, 0.25) | 0.2631 | 0.9783 (0.9358, 1.0171, 0.9883) | - | - | 0.2631 | 0.9783 |
| l1k0 | P_nr18w | veto | 0.2657 | 0.9879 (0.9377, 1.0251, 1.0107) | - | - | 0.2657 | 0.9879 |
| l1k0 | H_stairs80 | flat | 0.1096 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.1096 | 1.0000 |
| l1k0 | H_stairs80 | (0.45, 0.02) | 0.0836 | 0.7630 (0.8242, 0.8109, 0.6614) | - | - | 0.0836 | 0.7630 |
| l1k0 | H_stairs80 | (0.45, 0.25) | 0.0862 | 0.7869 (0.8440, 0.8277, 0.6957) | - | - | 0.0862 | 0.7869 |
| l1k0 | H_stairs80 | veto | 0.0867 | 0.7915 (0.8472, 0.8290, 0.7045) | - | - | 0.0867 | 0.7915 |
| l1k0 | P_stairs80 | flat | 0.1873 | 1.0000 (1.0000, 1.0000, 1.0000) | - | - | 0.1873 | 1.0000 |
| l1k0 | P_stairs80 | (0.45, 0.02) | 0.1554 | 0.8298 (0.7580, 0.8902, 0.8373) | - | - | 0.1554 | 0.8298 |
| l1k0 | P_stairs80 | (0.45, 0.25) | 0.1576 | 0.8413 (0.7771, 0.8913, 0.8519) | - | - | 0.1576 | 0.8413 |
| l1k0 | P_stairs80 | veto | 0.1579 | 0.8431 (0.7816, 0.8913, 0.8530) | - | - | 0.1579 | 0.8431 |

## Veto counts (borrow records, MAE)

Pooled over the seeds (and settings: all): borrows / blocked (of the blocked lost = a beneficial match blocked: original's error below flat's by more than 1e-9 / avoided = a harmful match blocked), by visit and n (summarize_v58.counts).

| arm | setting | visit | n = 1 | n = 2 | n = 3 | n = 4 | n = 5 | n = 6 | n <= 3 |
|---|---|---|---|---|---|---|---|---|---|
| l0k0 | H | first | 39 / 9 (5 / 4) | 39 / 9 (5 / 4) | 38 / 9 (7 / 2) | 39 / 8 (5 / 3) | 39 / 8 (4 / 4) | 40 / 7 (2 / 5) | 116 / 27 (17 / 10) |
| l0k0 | H | rev | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 1260 / 0 (0 / 0) |
| l0k0 | P | first | 42 / 5 (3 / 1) | 42 / 5 (2 / 3) | 41 / 5 (3 / 2) | 41 / 7 (4 / 3) | 41 / 5 (2 / 3) | 41 / 6 (4 / 2) | 125 / 15 (8 / 6) |
| l0k0 | P | rev | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 420 / 0 (0 / 0) | 1260 / 0 (0 / 0) |
| l0k0 | H_nr10 | first | 32 / 16 (5 / 7) | 29 / 17 (6 / 11) | 28 / 16 (11 / 5) | 27 / 19 (11 / 8) | 27 / 19 (11 / 8) | 29 / 17 (9 / 8) | 89 / 49 (22 / 23) |
| l0k0 | P_nr10 | first | 36 / 10 (4 / 4) | 34 / 12 (7 / 5) | 32 / 13 (6 / 7) | 34 / 12 (4 / 8) | 34 / 12 (8 / 4) | 34 / 12 (8 / 4) | 102 / 35 (17 / 16) |
| l0k0 | H_nr18w | first | 70 / 19 (10 / 7) | 69 / 17 (7 / 10) | 66 / 20 (9 / 11) | 68 / 17 (7 / 10) | 69 / 14 (5 / 9) | 68 / 16 (10 / 6) | 205 / 56 (26 / 28) |
| l0k0 | P_nr18w | first | 65 / 24 (9 / 12) | 64 / 22 (10 / 12) | 64 / 21 (12 / 9) | 64 / 20 (7 / 13) | 63 / 22 (7 / 15) | 63 / 19 (12 / 7) | 193 / 67 (31 / 33) |
| l0k0 | H_stairs80 | first | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 1422 / 0 (0 / 0) |
| l0k0 | P_stairs80 | first | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 474 / 0 (0 / 0) | 1422 / 0 (0 / 0) |
| l0k0 | all | first | 1232 / 83 (36 / 35) | 1225 / 82 (37 / 45) | 1217 / 84 (48 / 36) | 1221 / 83 (38 / 45) | 1221 / 80 (37 / 43) | 1223 / 77 (45 / 32) | 3674 / 249 (121 / 116) |
| l0k0 | all | rev | 840 / 0 (0 / 0) | 840 / 0 (0 / 0) | 840 / 0 (0 / 0) | 840 / 0 (0 / 0) | 840 / 0 (0 / 0) | 840 / 0 (0 / 0) | 2520 / 0 (0 / 0) |
| l1k0 | H | first | 38 / 1 (1 / 0) | 31 / 4 (2 / 2) | 27 / 1 (0 / 1) | 19 / 2 (1 / 1) | 19 / 0 (0 / 0) | 17 / 1 (1 / 0) | 96 / 6 (3 / 3) |
| l1k0 | H | rev | 418 / 1 (1 / 0) | 409 / 8 (7 / 1) | 410 / 6 (4 / 2) | 400 / 6 (4 / 1) | 387 / 8 (5 / 3) | 374 / 8 (2 / 6) | 1237 / 15 (12 / 3) |
| l1k0 | P | first | 42 / 3 (2 / 1) | 32 / 4 (3 / 1) | 26 / 4 (2 / 2) | 25 / 0 (0 / 0) | 19 / 0 (0 / 0) | 18 / 2 (2 / 0) | 100 / 11 (7 / 4) |
| l1k0 | P | rev | 418 / 2 (2 / 0) | 413 / 3 (1 / 2) | 411 / 6 (2 / 2) | 402 / 10 (3 / 4) | 385 / 13 (5 / 4) | 372 / 10 (5 / 2) | 1242 / 11 (5 / 4) |
| l1k0 | H_nr10 | first | 28 / 7 (6 / 1) | 16 / 2 (0 / 2) | 12 / 1 (0 / 1) | 10 / 1 (0 / 1) | 6 / 0 (0 / 0) | 4 / 0 (0 / 0) | 56 / 10 (6 / 4) |
| l1k0 | P_nr10 | first | 32 / 7 (3 / 3) | 21 / 8 (2 / 6) | 10 / 10 (3 / 5) | 5 / 5 (1 / 3) | 4 / 4 (2 / 1) | 3 / 3 (0 / 2) | 63 / 25 (8 / 14) |
| l1k0 | H_nr18w | first | 63 / 5 (4 / 0) | 43 / 2 (2 / 0) | 33 / 4 (2 / 2) | 21 / 4 (2 / 2) | 17 / 2 (1 / 0) | 13 / 3 (0 / 1) | 139 / 11 (8 / 2) |
| l1k0 | P_nr18w | first | 70 / 6 (4 / 2) | 52 / 5 (4 / 1) | 44 / 10 (6 / 3) | 29 / 6 (2 / 4) | 17 / 4 (2 / 1) | 7 / 3 (1 / 0) | 166 / 21 (14 / 6) |
| l1k0 | H_stairs80 | first | 466 / 7 (5 / 2) | 466 / 6 (5 / 1) | 461 / 7 (2 / 4) | 453 / 9 (2 / 6) | 440 / 9 (3 / 3) | 424 / 10 (3 / 5) | 1393 / 20 (12 / 7) |
| l1k0 | P_stairs80 | first | 468 / 4 (3 / 1) | 465 / 5 (5 / 0) | 462 / 4 (0 / 3) | 451 / 11 (4 / 5) | 434 / 16 (6 / 5) | 402 / 23 (6 / 10) | 1395 / 13 (8 / 4) |
| l1k0 | all | first | 1207 / 40 (28 / 10) | 1126 / 36 (23 / 13) | 1075 / 41 (15 / 21) | 1013 / 38 (12 / 22) | 956 / 35 (14 / 10) | 888 / 45 (13 / 18) | 3408 / 117 (66 / 44) |
| l1k0 | all | rev | 836 / 3 (3 / 0) | 822 / 11 (8 / 3) | 821 / 12 (6 / 4) | 802 / 16 (7 / 5) | 772 / 21 (10 / 7) | 746 / 18 (7 / 8) | 2479 / 26 (17 / 7) |

Early (n <= 3): queries, H, borrows, blocked = lost + avoided + ties; lam < 1/5 and |lam - 1/3| < 1e-9 among H; lost / avoided early MAE (summarize_v58.lost: seed means; net = MAE(veto) - MAE((0.45, 0.25))).

| arm | setting | visit | queries | H | borrows | blocked | lost | avoided | ties | lam < 1/5 | lam = 1/3 | lost MAE | avoided MAE | net |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| l0k0 | H | first | 162 | 143 | 116 | 27 | 17 | 10 | 0 | 3 | 0 | 0.0001 | 0.0004 | -0.0003 |
| l0k0 | H | rev | 1260 | 1260 | 1260 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0000 | 0.0000 | +0.0000 |
| l0k0 | P | first | 162 | 140 | 125 | 15 | 8 | 6 | 1 | 3 | 0 | 0.0002 | 0.0000 | +0.0001 |
| l0k0 | P | rev | 1260 | 1260 | 1260 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0000 | 0.0000 | +0.0000 |
| l0k0 | H_nr10 | first | 162 | 138 | 89 | 49 | 22 | 23 | 4 | 6 | 0 | 0.0002 | 0.0009 | -0.0007 |
| l0k0 | P_nr10 | first | 162 | 137 | 102 | 35 | 17 | 16 | 2 | 8 | 0 | 0.0004 | 0.0002 | +0.0003 |
| l0k0 | H_nr18w | first | 306 | 261 | 205 | 56 | 26 | 28 | 2 | 7 | 0 | 0.0002 | 0.0002 | -0.0000 |
| l0k0 | P_nr18w | first | 306 | 260 | 193 | 67 | 31 | 33 | 3 | 12 | 0 | 0.0003 | 0.0004 | -0.0001 |
| l0k0 | H_stairs80 | first | 1422 | 1422 | 1422 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0000 | 0.0000 | +0.0000 |
| l0k0 | P_stairs80 | first | 1422 | 1422 | 1422 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0000 | 0.0000 | +0.0000 |
| l1k0 | H | first | 162 | 102 | 96 | 6 | 3 | 3 | 0 | 0 | 0 | 0.0005 | 0.0002 | +0.0003 |
| l1k0 | H | rev | 1260 | 1252 | 1237 | 15 | 12 | 3 | 0 | 5 | 0 | 0.0009 | 0.0001 | +0.0008 |
| l1k0 | P | first | 162 | 111 | 100 | 11 | 7 | 4 | 0 | 1 | 0 | 0.0094 | 0.0009 | +0.0085 |
| l1k0 | P | rev | 1260 | 1253 | 1242 | 11 | 5 | 4 | 2 | 3 | 0 | 0.0002 | 0.0001 | +0.0001 |
| l1k0 | H_nr10 | first | 162 | 66 | 56 | 10 | 6 | 4 | 0 | 1 | 0 | 0.0005 | 0.0006 | -0.0001 |
| l1k0 | P_nr10 | first | 162 | 88 | 63 | 25 | 8 | 14 | 3 | 9 | 0 | 0.0010 | 0.0009 | +0.0002 |
| l1k0 | H_nr18w | first | 306 | 150 | 139 | 11 | 8 | 2 | 1 | 4 | 0 | 0.0032 | 0.0001 | +0.0031 |
| l1k0 | P_nr18w | first | 306 | 187 | 166 | 21 | 14 | 6 | 1 | 3 | 0 | 0.0027 | 0.0001 | +0.0026 |
| l1k0 | H_stairs80 | first | 1422 | 1413 | 1393 | 20 | 12 | 7 | 1 | 2 | 0 | 0.0006 | 0.0001 | +0.0005 |
| l1k0 | P_stairs80 | first | 1422 | 1408 | 1395 | 13 | 8 | 4 | 1 | 3 | 0 | 0.0004 | 0.0001 | +0.0003 |

## Harmful and beneficial matches blocked, by the interval score (interval queries, n <= 6; pooled, descriptive)

Descriptive only (Amendment 1): the counts and the net pool the queries over the seeds and settings, so settings with many queries weigh more; the claims use the equally weighted aggregates (v5.9 aggregation), shown beside the net and decomposed below; the two can differ in sign. d = S_fixed - S_flat per query (|d| < 1e-9 a tie). Blocked (original fires, lam <= 1/3): harmful (d > 0: blocking helped) / beneficial (d < 0: blocking hurt) / ties; borrowed alike. avoided / lost = the sums of d+ / d- over the blocked over the queries (pooled); net (pooled) = lost - avoided = mean S_veto - mean S_fixed over the pooled queries; veto - fixed (equally weighted) = S_veto - S_fixed of the same queries per run, seed mean, settings weighted equally (a setting: its seed mean).

| arm | setting | visit | n | queries | H | borrows | blocked (harmful / beneficial / ties) | borrowed harmful / beneficial / ties | avoided | lost | net (pooled) | veto - fixed (equally weighted) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| l0k0 | H | first | 1 | 54 | 48 | 39 | 9 (6 / 3 / 0) | 18 / 20 / 1 | 0.0036 | 0.0008 | -0.0029 | -0.0029 |
| l0k0 | H | first | early | 162 | 143 | 116 | 27 (15 / 12 / 0) | 54 / 61 / 1 | 0.0013 | 0.0003 | -0.0010 | -0.0010 |
| l0k0 | H | rev | 1 | 420 | 420 | 420 | 0 (0 / 0 / 0) | 46 / 374 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | H | rev | early | 1260 | 1260 | 1260 | 0 (0 / 0 / 0) | 400 / 860 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | P | first | 1 | 54 | 47 | 42 | 5 (3 / 1 / 1) | 15 / 27 / 0 | 0.0019 | 0.0001 | -0.0018 | -0.0018 |
| l0k0 | P | first | early | 162 | 140 | 125 | 15 (8 / 6 / 1) | 53 / 72 / 0 | 0.0011 | 0.0003 | -0.0007 | -0.0007 |
| l0k0 | P | rev | 1 | 420 | 420 | 420 | 0 (0 / 0 / 0) | 43 / 377 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | P | rev | early | 1260 | 1260 | 1260 | 0 (0 / 0 / 0) | 412 / 848 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | H_nr10 | first | 1 | 54 | 48 | 32 | 16 (12 / 1 / 3) | 18 / 14 / 0 | 0.0042 | 0.0001 | -0.0041 | -0.0041 |
| l0k0 | H_nr10 | first | early | 162 | 138 | 89 | 49 (28 / 18 / 3) | 48 / 41 / 0 | 0.0018 | 0.0002 | -0.0016 | -0.0016 |
| l0k0 | P_nr10 | first | 1 | 54 | 46 | 36 | 10 (7 / 2 / 1) | 21 / 15 / 0 | 0.0040 | 0.0002 | -0.0037 | -0.0037 |
| l0k0 | P_nr10 | first | early | 162 | 137 | 102 | 35 (21 / 13 / 1) | 52 / 50 / 0 | 0.0017 | 0.0013 | -0.0004 | -0.0004 |
| l0k0 | H_nr18w | first | 1 | 102 | 89 | 70 | 19 (11 / 7 / 1) | 42 / 28 / 0 | 0.0029 | 0.0004 | -0.0025 | -0.0025 |
| l0k0 | H_nr18w | first | early | 306 | 261 | 205 | 56 (30 / 25 / 1) | 109 / 96 / 0 | 0.0012 | 0.0002 | -0.0010 | -0.0010 |
| l0k0 | P_nr18w | first | 1 | 102 | 89 | 65 | 24 (16 / 8 / 0) | 28 / 37 / 0 | 0.0032 | 0.0059 | +0.0027 | +0.0027 |
| l0k0 | P_nr18w | first | early | 306 | 260 | 193 | 67 (42 / 25 / 0) | 91 / 102 / 0 | 0.0015 | 0.0021 | +0.0006 | +0.0006 |
| l0k0 | H_stairs80 | first | 1 | 474 | 474 | 474 | 0 (0 / 0 / 0) | 80 / 394 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | H_stairs80 | first | early | 1422 | 1422 | 1422 | 0 (0 / 0 / 0) | 483 / 939 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | P_stairs80 | first | 1 | 474 | 474 | 474 | 0 (0 / 0 / 0) | 73 / 401 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | P_stairs80 | first | early | 1422 | 1422 | 1422 | 0 (0 / 0 / 0) | 457 / 965 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | first | 1 | 1368 | 1315 | 1232 | 83 (55 / 22 / 6) | 295 / 936 / 1 | 0.0010 | 0.0005 | -0.0005 | -0.0015 |
| l0k0 | all | first | 2 | 1368 | 1307 | 1225 | 82 (48 / 34 / 0) | 438 / 787 / 0 | 0.0001 | 0.0002 | +0.0000 | +0.0002 |
| l0k0 | all | first | 3 | 1368 | 1301 | 1217 | 84 (41 / 43 / 0) | 614 / 603 / 0 | 0.0002 | 0.0001 | -0.0001 | -0.0002 |
| l0k0 | all | first | 4 | 1368 | 1304 | 1221 | 83 (43 / 40 / 0) | 596 / 625 / 0 | 0.0001 | 0.0001 | -0.0000 | -0.0000 |
| l0k0 | all | first | 5 | 1368 | 1301 | 1221 | 80 (50 / 30 / 0) | 604 / 617 / 0 | 0.0001 | 0.0001 | -0.0001 | -0.0002 |
| l0k0 | all | first | 6 | 1368 | 1300 | 1223 | 77 (33 / 44 / 0) | 622 / 601 / 0 | 0.0001 | 0.0001 | +0.0001 | +0.0002 |
| l0k0 | all | first | early | 4104 | 3923 | 3674 | 249 (144 / 99 / 6) | 1347 / 2326 / 1 | 0.0004 | 0.0003 | -0.0002 | -0.0005 |
| l0k0 | all | rev | 1 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 89 / 751 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | 2 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 313 / 527 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | 3 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 410 / 430 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | 4 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 435 / 405 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | 5 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 438 / 402 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | 6 | 840 | 840 | 840 | 0 (0 / 0 / 0) | 421 / 419 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l0k0 | all | rev | early | 2520 | 2520 | 2520 | 0 (0 / 0 / 0) | 812 / 1708 / 0 | 0.0000 | 0.0000 | +0.0000 | +0.0000 |
| l1k0 | H | first | 1 | 54 | 39 | 38 | 1 (1 / 0 / 0) | 7 / 31 / 0 | 0.0002 | 0.0000 | -0.0002 | -0.0002 |
| l1k0 | H | first | early | 162 | 102 | 96 | 6 (3 / 3 / 0) | 28 / 66 / 2 | 0.0004 | 0.0156 | +0.0152 | +0.0152 |
| l1k0 | H | rev | 1 | 420 | 419 | 418 | 1 (0 / 1 / 0) | 32 / 386 / 0 | 0.0000 | 0.0066 | +0.0066 | +0.0066 |
| l1k0 | H | rev | early | 1260 | 1252 | 1237 | 15 (4 / 8 / 3) | 225 / 982 / 30 | 0.0005 | 0.0395 | +0.0390 | +0.0390 |
| l1k0 | P | first | 1 | 54 | 45 | 42 | 3 (2 / 1 / 0) | 17 / 25 / 0 | 0.0006 | 0.0002 | -0.0005 | -0.0005 |
| l1k0 | P | first | early | 162 | 111 | 100 | 11 (4 / 7 / 0) | 37 / 56 / 7 | 0.0007 | 0.2351 | +0.2344 | +0.2344 |
| l1k0 | P | rev | 1 | 420 | 420 | 418 | 2 (1 / 1 / 0) | 117 / 301 / 0 | 0.0004 | 0.0007 | +0.0003 | +0.0003 |
| l1k0 | P | rev | early | 1260 | 1253 | 1242 | 11 (4 / 4 / 3) | 410 / 766 / 66 | 0.0017 | 0.0009 | -0.0008 | -0.0008 |
| l1k0 | H_nr10 | first | 1 | 54 | 35 | 28 | 7 (2 / 5 / 0) | 15 / 13 / 0 | 0.0041 | 0.0197 | +0.0156 | +0.0156 |
| l1k0 | H_nr10 | first | early | 162 | 66 | 56 | 10 (5 / 5 / 0) | 26 / 30 / 0 | 0.0101 | 0.0066 | -0.0035 | -0.0035 |
| l1k0 | P_nr10 | first | 1 | 54 | 39 | 32 | 7 (3 / 4 / 0) | 17 / 15 / 0 | 0.0050 | 0.0029 | -0.0021 | -0.0021 |
| l1k0 | P_nr10 | first | early | 162 | 88 | 63 | 25 (9 / 12 / 4) | 34 / 28 / 1 | 0.0026 | 0.0028 | +0.0002 | +0.0002 |
| l1k0 | H_nr18w | first | 1 | 102 | 68 | 63 | 5 (2 / 3 / 0) | 22 / 41 / 0 | 0.0017 | 0.0175 | +0.0157 | +0.0157 |
| l1k0 | H_nr18w | first | early | 306 | 150 | 139 | 11 (4 / 6 / 1) | 40 / 95 / 4 | 0.0007 | 0.0956 | +0.0949 | +0.0949 |
| l1k0 | P_nr18w | first | 1 | 102 | 76 | 70 | 6 (3 / 3 / 0) | 30 / 40 / 0 | 0.0119 | 0.0184 | +0.0065 | +0.0065 |
| l1k0 | P_nr18w | first | early | 306 | 187 | 166 | 21 (8 / 9 / 4) | 69 / 92 / 5 | 0.0048 | 0.0134 | +0.0086 | +0.0086 |
| l1k0 | H_stairs80 | first | 1 | 474 | 473 | 466 | 7 (0 / 7 / 0) | 22 / 444 / 0 | 0.0000 | 0.0237 | +0.0237 | +0.0237 |
| l1k0 | H_stairs80 | first | early | 1422 | 1413 | 1393 | 20 (1 / 18 / 1) | 205 / 1159 / 29 | 0.0000 | 0.0156 | +0.0155 | +0.0155 |
| l1k0 | P_stairs80 | first | 1 | 474 | 472 | 468 | 4 (1 / 3 / 0) | 56 / 412 / 0 | 0.0005 | 0.0157 | +0.0151 | +0.0151 |
| l1k0 | P_stairs80 | first | early | 1422 | 1408 | 1395 | 13 (4 / 8 / 1) | 294 / 1052 / 49 | 0.0019 | 0.0107 | +0.0088 | +0.0088 |
| l1k0 | all | first | 1 | 1368 | 1247 | 1207 | 40 (14 / 26 / 0) | 186 / 1021 / 0 | 0.0016 | 0.0172 | +0.0156 | +0.0092 |
| l1k0 | all | first | 2 | 1368 | 1162 | 1126 | 36 (11 / 23 / 2) | 212 / 870 / 44 | 0.0010 | 0.0342 | +0.0333 | +0.0403 |
| l1k0 | all | first | 3 | 1368 | 1116 | 1075 | 41 (13 / 19 / 9) | 335 / 687 / 53 | 0.0023 | 0.0310 | +0.0287 | +0.0908 |
| l1k0 | all | first | 4 | 1368 | 1051 | 1013 | 38 (17 / 12 / 9) | 432 / 519 / 62 | 0.0016 | 0.0018 | +0.0003 | +0.0001 |
| l1k0 | all | first | 5 | 1368 | 991 | 956 | 35 (12 / 10 / 13) | 430 / 476 / 50 | 0.0008 | 0.0003 | -0.0005 | -0.0001 |
| l1k0 | all | first | 6 | 1368 | 933 | 888 | 45 (14 / 17 / 14) | 399 / 448 / 41 | 0.0012 | 0.0011 | -0.0001 | +0.0014 |
| l1k0 | all | first | early | 4104 | 3525 | 3408 | 117 (38 / 68 / 11) | 733 / 2578 / 97 | 0.0016 | 0.0275 | +0.0259 | +0.0468 |
| l1k0 | all | rev | 1 | 840 | 839 | 836 | 3 (1 / 2 / 0) | 149 / 687 / 0 | 0.0002 | 0.0036 | +0.0034 | +0.0034 |
| l1k0 | all | rev | 2 | 840 | 833 | 822 | 11 (4 / 6 / 1) | 200 / 581 / 41 | 0.0024 | 0.0559 | +0.0535 | +0.0535 |
| l1k0 | all | rev | 3 | 840 | 833 | 821 | 12 (3 / 4 / 5) | 286 / 480 / 55 | 0.0008 | 0.0011 | +0.0003 | +0.0003 |
| l1k0 | all | rev | 4 | 840 | 818 | 802 | 16 (8 / 4 / 4) | 316 / 409 / 77 | 0.0053 | 0.0006 | -0.0047 | -0.0047 |
| l1k0 | all | rev | 5 | 840 | 793 | 772 | 21 (8 / 8 / 5) | 364 / 320 / 88 | 0.0009 | 0.0414 | +0.0405 | +0.0405 |
| l1k0 | all | rev | 6 | 840 | 764 | 746 | 18 (8 / 7 / 3) | 345 / 312 / 89 | 0.0044 | 0.0007 | -0.0037 | -0.0037 |
| l1k0 | all | rev | early | 2520 | 2505 | 2479 | 26 (8 / 12 / 6) | 635 / 1748 / 96 | 0.0011 | 0.0202 | +0.0191 | +0.0191 |

Equally weighted veto - (0.45, 0.25) beside the pooled net (summarize_v511.decompose over all settings with such queries; first visits: eight settings, revisits: H and P): total score (width / below / above), its contribution by setting and by the veto's state (veto and fixed differ only where the veto blocks).

| arm | visit | n | net (pooled) | veto - fixed, equally weighted: score (width / below / above) | by setting (contribution) | by state: borrows / blocked / not fired |
|---|---|---|---|---|---|---|
| l0k0 | first | 1 | -0.0005 | -0.0015 (-0.0024 / +0.0008 / +0.0001) | H -0.0004; P -0.0002; H_nr10 -0.0005; P_nr10 -0.0005; H_nr18w -0.0003; P_nr18w +0.0003; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / -0.0015 / +0.0000 |
| l0k0 | first | 2 | +0.0000 | +0.0002 (-0.0004 / +0.0000 / +0.0005) | H -0.0000; P +0.0001; H_nr10 -0.0001; P_nr10 +0.0003; H_nr18w -0.0000; P_nr18w -0.0001; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / +0.0002 / +0.0000 |
| l0k0 | first | 3 | -0.0001 | -0.0002 (-0.0000 / +0.0000 / -0.0001) | H +0.0000; P -0.0001; H_nr10 -0.0000; P_nr10 +0.0000; H_nr18w -0.0000; P_nr18w -0.0000; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / -0.0002 / +0.0000 |
| l0k0 | first | 4 | -0.0000 | -0.0000 (-0.0000 / +0.0000 / -0.0000) | H +0.0000; P -0.0001; H_nr10 +0.0000; P_nr10 +0.0001; H_nr18w +0.0000; P_nr18w -0.0000; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / -0.0000 / +0.0000 |
| l0k0 | first | 5 | -0.0001 | -0.0002 (-0.0000 / +0.0000 / -0.0002) | H -0.0000; P +0.0001; H_nr10 +0.0000; P_nr10 -0.0002; H_nr18w -0.0000; P_nr18w -0.0000; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / -0.0002 / +0.0000 |
| l0k0 | first | 6 | +0.0001 | +0.0002 (+0.0001 / +0.0001 / +0.0001) | H +0.0000; P +0.0001; H_nr10 +0.0001; P_nr10 +0.0000; H_nr18w +0.0000; P_nr18w -0.0000; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / +0.0002 / +0.0000 |
| l0k0 | first | early | -0.0002 | -0.0005 (-0.0009 / +0.0003 / +0.0001) | H -0.0001; P -0.0001; H_nr10 -0.0002; P_nr10 -0.0000; H_nr18w -0.0001; P_nr18w +0.0001; H_stairs80 +0.0000; P_stairs80 +0.0000 | +0.0000 / -0.0005 / +0.0000 |
| l0k0 | rev | 1 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | 2 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | 3 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | 4 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | 5 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | 6 | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l0k0 | rev | early | +0.0000 | +0.0000 (+0.0000 / +0.0000 / +0.0000) | H +0.0000; P +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| l1k0 | first | 1 | +0.0156 | +0.0092 (-0.0031 / +0.0125 / -0.0002) | H -0.0000; P -0.0001; H_nr10 +0.0020; P_nr10 -0.0003; H_nr18w +0.0020; P_nr18w +0.0008; H_stairs80 +0.0030; P_stairs80 +0.0019 | +0.0000 / +0.0092 / +0.0000 |
| l1k0 | first | 2 | +0.0333 | +0.0403 (-0.0036 / +0.0118 / +0.0321) | H +0.0054; P +0.0012; H_nr10 -0.0029; P_nr10 +0.0001; H_nr18w +0.0307; P_nr18w +0.0011; H_stairs80 +0.0027; P_stairs80 +0.0021 | +0.0000 / +0.0403 / +0.0000 |
| l1k0 | first | 3 | +0.0287 | +0.0908 (-0.0101 / +0.0153 / +0.0855) | H +0.0004; P +0.0868; H_nr10 -0.0004; P_nr10 +0.0003; H_nr18w +0.0029; P_nr18w +0.0013; H_stairs80 +0.0002; P_stairs80 -0.0007 | +0.0000 / +0.0908 / +0.0000 |
| l1k0 | first | 4 | +0.0003 | +0.0001 (-0.0002 / +0.0003 / -0.0000) | H -0.0000; P +0.0000; H_nr10 -0.0003; P_nr10 +0.0004; H_nr18w +0.0000; P_nr18w -0.0001; H_stairs80 +0.0000; P_stairs80 +0.0001 | +0.0000 / +0.0001 / +0.0000 |
| l1k0 | first | 5 | -0.0005 | -0.0001 (-0.0000 / -0.0001 / +0.0000) | H +0.0000; P +0.0000; H_nr10 +0.0000; P_nr10 +0.0000; H_nr18w -0.0000; P_nr18w -0.0000; H_stairs80 +0.0001; P_stairs80 -0.0002 | +0.0000 / -0.0001 / +0.0000 |
| l1k0 | first | 6 | -0.0001 | +0.0014 (-0.0002 / +0.0016 / +0.0000) | H +0.0000; P +0.0017; H_nr10 +0.0000; P_nr10 -0.0000; H_nr18w -0.0000; P_nr18w +0.0000; H_stairs80 +0.0000; P_stairs80 -0.0003 | +0.0000 / +0.0014 / +0.0000 |
| l1k0 | first | early | +0.0259 | +0.0468 (-0.0056 / +0.0132 / +0.0392) | H +0.0019; P +0.0293; H_nr10 -0.0004; P_nr10 +0.0000; H_nr18w +0.0119; P_nr18w +0.0011; H_stairs80 +0.0019; P_stairs80 +0.0011 | +0.0000 / +0.0468 / +0.0000 |
| l1k0 | rev | 1 | +0.0034 | +0.0034 (-0.0003 / +0.0034 / +0.0003) | H +0.0033; P +0.0001 | +0.0000 / +0.0034 / +0.0000 |
| l1k0 | rev | 2 | +0.0535 | +0.0535 (-0.0031 / +0.0003 / +0.0563) | H +0.0552; P -0.0017 | +0.0000 / +0.0535 / +0.0000 |
| l1k0 | rev | 3 | +0.0003 | +0.0003 (-0.0001 / +0.0004 / +0.0000) | H -0.0000; P +0.0004 | +0.0000 / +0.0003 / +0.0000 |
| l1k0 | rev | 4 | -0.0047 | -0.0047 (-0.0002 / -0.0051 / +0.0006) | H -0.0002; P -0.0046 | +0.0000 / -0.0047 / +0.0000 |
| l1k0 | rev | 5 | +0.0405 | +0.0405 (-0.0022 / -0.0010 / +0.0436) | H +0.0413; P -0.0009 | +0.0000 / +0.0405 / +0.0000 |
| l1k0 | rev | 6 | -0.0037 | -0.0037 (-0.0023 / -0.0014 / +0.0000) | H -0.0042; P +0.0005 | +0.0000 / -0.0037 / +0.0000 |
| l1k0 | rev | early | +0.0191 | +0.0191 (-0.0012 / +0.0014 / +0.0189) | H +0.0195; P -0.0004 | +0.0000 / +0.0191 / +0.0000 |

## Score decomposition

The aggregate difference of the score in a scope, split additively (module text): by setting (contribution = the setting's difference / the settings with such queries), by batch size N_t of the query's batch, by visit, by the veto's state (borrows / blocked / original does not fire). Each value: score (width / 20 x below-miss / 20 x above-miss).
### l0k0, first, n = 1: veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0015 (-0.0024 / +0.0008 / +0.0001) |
| setting H | 54 | -0.0004 (-0.0004 / +0.0000 / +0.0000) (setting -0.0029) |
| setting P | 54 | -0.0002 (-0.0002 / +0.0000 / +0.0000) (setting -0.0018) |
| setting H_nr10 | 54 | -0.0005 (-0.0005 / +0.0000 / +0.0000) (setting -0.0041) |
| setting P_nr10 | 54 | -0.0005 (-0.0005 / +0.0000 / +0.0000) (setting -0.0037) |
| setting H_nr18w | 102 | -0.0003 (-0.0003 / +0.0000 / -0.0000) (setting -0.0025) |
| setting P_nr18w | 102 | +0.0003 (-0.0004 / +0.0007 / +0.0000) (setting 0.0027) |
| setting H_stairs80 | 474 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| setting P_stairs80 | 474 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| N 6 | 341 | -0.0006 (-0.0010 / +0.0004 / +0.0000) |
| N 10 | 368 | -0.0007 (-0.0010 / +0.0003 / +0.0000) |
| N 20 | 334 | -0.0003 (-0.0003 / +0.0000 / -0.0000) |
| N 40 | 325 | +0.0000 (-0.0001 / +0.0000 / +0.0001) |
| visit first | 1368 | -0.0015 (-0.0024 / +0.0008 / +0.0001) |
| state borrows | 1232 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state blocked | 83 | -0.0015 (-0.0024 / +0.0008 / +0.0001) |
| state not fired | 53 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, first, n = 1: veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0460 (-0.0171 / +0.0267 / +0.0364) |
| setting H | 54 | +0.0039 (-0.0014 / +0.0005 / +0.0048) (setting 0.0315) |
| setting P | 54 | +0.0118 (-0.0028 / +0.0136 / +0.0010) (setting 0.0943) |
| setting H_nr10 | 54 | +0.0097 (-0.0005 / +0.0036 / +0.0066) (setting 0.0776) |
| setting P_nr10 | 54 | +0.0097 (-0.0006 / +0.0073 / +0.0029) (setting 0.0775) |
| setting H_nr18w | 102 | +0.0095 (-0.0015 / +0.0033 / +0.0078) (setting 0.0760) |
| setting P_nr18w | 102 | +0.0027 (-0.0013 / +0.0010 / +0.0031) (setting 0.0212) |
| setting H_stairs80 | 474 | -0.0009 (-0.0044 / -0.0012 / +0.0047) (setting -0.0070) |
| setting P_stairs80 | 474 | -0.0004 (-0.0046 / -0.0012 / +0.0054) (setting -0.0031) |
| N 6 | 341 | +0.0211 (-0.0073 / +0.0177 / +0.0107) |
| N 10 | 368 | +0.0154 (-0.0057 / +0.0051 / +0.0160) |
| N 20 | 334 | +0.0038 (-0.0030 / +0.0002 / +0.0067) |
| N 40 | 325 | +0.0057 (-0.0011 / +0.0038 / +0.0030) |
| visit first | 1368 | +0.0460 (-0.0171 / +0.0267 / +0.0364) |
| state borrows | 1232 | +0.0460 (-0.0171 / +0.0267 / +0.0364) |
| state blocked | 83 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state not fired | 53 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, first, n = 1: (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0475 (-0.0148 / +0.0260 / +0.0363) |
| setting H | 54 | +0.0043 (-0.0009 / +0.0004 / +0.0048) (setting 0.0343) |
| setting P | 54 | +0.0120 (-0.0026 / +0.0136 / +0.0010) (setting 0.0962) |
| setting H_nr10 | 54 | +0.0102 (+0.0000 / +0.0036 / +0.0066) (setting 0.0817) |
| setting P_nr10 | 54 | +0.0102 (-0.0001 / +0.0073 / +0.0029) (setting 0.0813) |
| setting H_nr18w | 102 | +0.0098 (-0.0012 / +0.0033 / +0.0078) (setting 0.0786) |
| setting P_nr18w | 102 | +0.0023 (-0.0009 / +0.0003 / +0.0030) (setting 0.0185) |
| setting H_stairs80 | 474 | -0.0009 (-0.0044 / -0.0012 / +0.0047) (setting -0.0070) |
| setting P_stairs80 | 474 | -0.0004 (-0.0046 / -0.0012 / +0.0054) (setting -0.0031) |
| N 6 | 341 | +0.0216 (-0.0063 / +0.0172 / +0.0107) |
| N 10 | 368 | +0.0161 (-0.0047 / +0.0048 / +0.0160) |
| N 20 | 334 | +0.0041 (-0.0027 / +0.0002 / +0.0067) |
| N 40 | 325 | +0.0057 (-0.0010 / +0.0037 / +0.0029) |
| visit first | 1368 | +0.0475 (-0.0148 / +0.0260 / +0.0363) |
| state borrows | 1232 | +0.0460 (-0.0171 / +0.0267 / +0.0364) |
| state blocked | 83 | +0.0015 (+0.0024 / -0.0008 / -0.0001) |
| state not fired | 53 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, rev, n <= 3 (H, P): veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| setting H | 1260 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| setting P | 1260 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| N 6 | 639 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| N 10 | 655 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| N 20 | 621 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| N 40 | 605 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| visit rev | 2520 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state borrows | 2520 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, rev, n <= 3 (H, P): veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0104 (-0.0127 / +0.0017 / +0.0005) |
| setting H | 1260 | -0.0051 (-0.0066 / +0.0008 / +0.0007) (setting -0.0102) |
| setting P | 1260 | -0.0053 (-0.0060 / +0.0009 / -0.0002) (setting -0.0106) |
| N 6 | 639 | -0.0054 (-0.0062 / +0.0012 / -0.0003) |
| N 10 | 655 | -0.0032 (-0.0039 / +0.0003 / +0.0004) |
| N 20 | 621 | -0.0012 (-0.0018 / +0.0004 / +0.0003) |
| N 40 | 605 | -0.0007 (-0.0007 / -0.0001 / +0.0002) |
| visit rev | 2520 | -0.0104 (-0.0127 / +0.0017 / +0.0005) |
| state borrows | 2520 | -0.0104 (-0.0127 / +0.0017 / +0.0005) |

### l0k0, rev, n <= 3 (H, P): (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0104 (-0.0127 / +0.0017 / +0.0005) |
| setting H | 1260 | -0.0051 (-0.0066 / +0.0008 / +0.0007) (setting -0.0102) |
| setting P | 1260 | -0.0053 (-0.0060 / +0.0009 / -0.0002) (setting -0.0106) |
| N 6 | 639 | -0.0054 (-0.0062 / +0.0012 / -0.0003) |
| N 10 | 655 | -0.0032 (-0.0039 / +0.0003 / +0.0004) |
| N 20 | 621 | -0.0012 (-0.0018 / +0.0004 / +0.0003) |
| N 40 | 605 | -0.0007 (-0.0007 / -0.0001 / +0.0002) |
| visit rev | 2520 | -0.0104 (-0.0127 / +0.0017 / +0.0005) |
| state borrows | 2520 | -0.0104 (-0.0127 / +0.0017 / +0.0005) |

### l0k0, all, n <= 3: veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0003 (-0.0007 / +0.0003 / +0.0001) |
| setting H | 1422 | -0.0000 (-0.0000 / +0.0000 / +0.0000) (setting -0.0001) |
| setting P | 1422 | -0.0000 (-0.0000 / +0.0000 / -0.0000) (setting -0.0001) |
| setting H_nr10 | 162 | -0.0002 (-0.0002 / +0.0000 / +0.0000) (setting -0.0016) |
| setting P_nr10 | 162 | -0.0000 (-0.0002 / +0.0000 / +0.0001) (setting -0.0004) |
| setting H_nr18w | 306 | -0.0001 (-0.0001 / +0.0000 / -0.0000) (setting -0.0010) |
| setting P_nr18w | 306 | +0.0001 (-0.0002 / +0.0002 / +0.0000) (setting 0.0006) |
| setting H_stairs80 | 1422 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| setting P_stairs80 | 1422 | +0.0000 (+0.0000 / +0.0000 / +0.0000) (setting 0.0000) |
| N 6 | 1679 | -0.0001 (-0.0003 / +0.0001 / +0.0001) |
| N 10 | 1722 | -0.0002 (-0.0003 / +0.0001 / +0.0000) |
| N 20 | 1623 | -0.0001 (-0.0001 / +0.0000 / -0.0000) |
| N 40 | 1600 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| visit first | 4104 | -0.0003 (-0.0007 / +0.0003 / +0.0001) |
| visit rev | 2520 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state borrows | 6194 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state blocked | 249 | -0.0003 (-0.0007 / +0.0003 / +0.0001) |
| state not fired | 181 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, all, n <= 3: veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0085 (-0.0075 / +0.0050 / +0.0111) |
| setting H | 1422 | -0.0010 (-0.0015 / +0.0002 / +0.0004) (setting -0.0078) |
| setting P | 1422 | -0.0007 (-0.0014 / +0.0007 / -0.0000) (setting -0.0058) |
| setting H_nr10 | 162 | +0.0032 (-0.0001 / +0.0012 / +0.0022) (setting 0.0260) |
| setting P_nr10 | 162 | +0.0032 (-0.0002 / +0.0025 / +0.0009) (setting 0.0255) |
| setting H_nr18w | 306 | +0.0034 (-0.0005 / +0.0011 / +0.0028) (setting 0.0272) |
| setting P_nr18w | 306 | +0.0011 (-0.0005 / +0.0003 / +0.0012) (setting 0.0085) |
| setting H_stairs80 | 1422 | -0.0004 (-0.0016 / -0.0005 / +0.0017) (setting -0.0029) |
| setting P_stairs80 | 1422 | -0.0003 (-0.0017 / -0.0005 / +0.0019) (setting -0.0025) |
| N 6 | 1679 | +0.0029 (-0.0033 / +0.0029 / +0.0034) |
| N 10 | 1722 | +0.0029 (-0.0024 / +0.0008 / +0.0046) |
| N 20 | 1623 | +0.0011 (-0.0012 / +0.0001 / +0.0022) |
| N 40 | 1600 | +0.0015 (-0.0006 / +0.0012 / +0.0009) |
| visit first | 4104 | +0.0108 (-0.0047 / +0.0046 / +0.0109) |
| visit rev | 2520 | -0.0023 (-0.0028 / +0.0004 / +0.0001) |
| state borrows | 6194 | +0.0085 (-0.0075 / +0.0050 / +0.0111) |
| state blocked | 249 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state not fired | 181 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l0k0, all, n <= 3: (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0088 (-0.0068 / +0.0047 / +0.0109) |
| setting H | 1422 | -0.0010 (-0.0015 / +0.0002 / +0.0004) (setting -0.0077) |
| setting P | 1422 | -0.0007 (-0.0014 / +0.0007 / -0.0000) (setting -0.0057) |
| setting H_nr10 | 162 | +0.0034 (+0.0001 / +0.0012 / +0.0022) (setting 0.0275) |
| setting P_nr10 | 162 | +0.0032 (+0.0000 / +0.0024 / +0.0007) (setting 0.0258) |
| setting H_nr18w | 306 | +0.0035 (-0.0004 / +0.0011 / +0.0028) (setting 0.0282) |
| setting P_nr18w | 306 | +0.0010 (-0.0003 / +0.0001 / +0.0012) (setting 0.0079) |
| setting H_stairs80 | 1422 | -0.0004 (-0.0016 / -0.0005 / +0.0017) (setting -0.0029) |
| setting P_stairs80 | 1422 | -0.0003 (-0.0017 / -0.0005 / +0.0019) (setting -0.0025) |
| N 6 | 1679 | +0.0030 (-0.0030 / +0.0027 / +0.0032) |
| N 10 | 1722 | +0.0031 (-0.0021 / +0.0007 / +0.0046) |
| N 20 | 1623 | +0.0013 (-0.0011 / +0.0001 / +0.0023) |
| N 40 | 1600 | +0.0015 (-0.0006 / +0.0012 / +0.0009) |
| visit first | 4104 | +0.0111 (-0.0040 / +0.0043 / +0.0108) |
| visit rev | 2520 | -0.0023 (-0.0028 / +0.0004 / +0.0001) |
| state borrows | 6194 | +0.0085 (-0.0075 / +0.0050 / +0.0111) |
| state blocked | 249 | +0.0003 (+0.0007 / -0.0003 / -0.0001) |
| state not fired | 181 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, first, n = 1: veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0092 (-0.0031 / +0.0125 / -0.0002) |
| setting H | 54 | -0.0000 (-0.0000 / +0.0000 / +0.0000) (setting -0.0002) |
| setting P | 54 | -0.0001 (-0.0001 / +0.0000 / +0.0000) (setting -0.0005) |
| setting H_nr10 | 54 | +0.0020 (-0.0005 / +0.0024 / +0.0001) (setting 0.0156) |
| setting P_nr10 | 54 | -0.0003 (+0.0003 / +0.0000 / -0.0005) (setting -0.0021) |
| setting H_nr18w | 102 | +0.0020 (-0.0002 / +0.0021 / +0.0001) (setting 0.0157) |
| setting P_nr18w | 102 | +0.0008 (-0.0025 / +0.0031 / +0.0002) (setting 0.0065) |
| setting H_stairs80 | 474 | +0.0030 (+0.0005 / +0.0025 / +0.0000) (setting 0.0237) |
| setting P_stairs80 | 474 | +0.0019 (-0.0005 / +0.0025 / -0.0001) (setting 0.0151) |
| N 6 | 341 | +0.0047 (-0.0002 / +0.0046 / +0.0003) |
| N 10 | 368 | +0.0004 (-0.0032 / +0.0036 / +0.0000) |
| N 20 | 334 | +0.0018 (-0.0001 / +0.0018 / +0.0001) |
| N 40 | 325 | +0.0024 (+0.0006 / +0.0024 / -0.0006) |
| visit first | 1368 | +0.0092 (-0.0031 / +0.0125 / -0.0002) |
| state borrows | 1207 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state blocked | 40 | +0.0092 (-0.0031 / +0.0125 / -0.0002) |
| state not fired | 121 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, first, n = 1: veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0904 (-0.1572 / +0.0236 / +0.0432) |
| setting H | 54 | -0.0339 (-0.0096 / -0.0244 / +0.0001) (setting -0.2716) |
| setting P | 54 | -0.0208 (-0.0157 / -0.0073 / +0.0022) (setting -0.1664) |
| setting H_nr10 | 54 | +0.0070 (-0.0177 / +0.0185 / +0.0062) (setting 0.0563) |
| setting P_nr10 | 54 | +0.0255 (-0.0223 / +0.0463 / +0.0015) (setting 0.2036) |
| setting H_nr18w | 102 | +0.0010 (-0.0138 / +0.0132 / +0.0015) (setting 0.0078) |
| setting P_nr18w | 102 | +0.0098 (-0.0110 / +0.0130 / +0.0077) (setting 0.0785) |
| setting H_stairs80 | 474 | -0.0432 (-0.0354 / -0.0161 / +0.0083) (setting -0.3454) |
| setting P_stairs80 | 474 | -0.0358 (-0.0317 / -0.0198 / +0.0156) (setting -0.2864) |
| N 6 | 341 | -0.0129 (-0.0957 / +0.0804 / +0.0024) |
| N 10 | 368 | -0.0530 (-0.0377 / -0.0189 / +0.0036) |
| N 20 | 334 | -0.0243 (-0.0185 / -0.0145 / +0.0087) |
| N 40 | 325 | -0.0002 (-0.0052 / -0.0234 / +0.0284) |
| visit first | 1368 | -0.0904 (-0.1572 / +0.0236 / +0.0432) |
| state borrows | 1207 | -0.0904 (-0.1572 / +0.0236 / +0.0432) |
| state blocked | 40 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state not fired | 121 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, first, n = 1: (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0997 (-0.1541 / +0.0111 / +0.0433) |
| setting H | 54 | -0.0339 (-0.0096 / -0.0244 / +0.0001) (setting -0.2713) |
| setting P | 54 | -0.0207 (-0.0156 / -0.0073 / +0.0022) (setting -0.1659) |
| setting H_nr10 | 54 | +0.0051 (-0.0172 / +0.0162 / +0.0061) (setting 0.0407) |
| setting P_nr10 | 54 | +0.0257 (-0.0226 / +0.0463 / +0.0020) (setting 0.2058) |
| setting H_nr18w | 102 | -0.0010 (-0.0135 / +0.0112 / +0.0014) (setting -0.0079) |
| setting P_nr18w | 102 | +0.0090 (-0.0085 / +0.0099 / +0.0075) (setting 0.0720) |
| setting H_stairs80 | 474 | -0.0461 (-0.0359 / -0.0185 / +0.0083) (setting -0.3691) |
| setting P_stairs80 | 474 | -0.0377 (-0.0312 / -0.0222 / +0.0157) (setting -0.3016) |
| N 6 | 341 | -0.0176 (-0.0955 / +0.0757 / +0.0021) |
| N 10 | 368 | -0.0534 (-0.0345 / -0.0225 / +0.0036) |
| N 20 | 334 | -0.0260 (-0.0184 / -0.0163 / +0.0086) |
| N 40 | 325 | -0.0026 (-0.0058 / -0.0258 / +0.0290) |
| visit first | 1368 | -0.0997 (-0.1541 / +0.0111 / +0.0433) |
| state borrows | 1207 | -0.0904 (-0.1572 / +0.0236 / +0.0432) |
| state blocked | 40 | -0.0092 (+0.0031 / -0.0125 / +0.0002) |
| state not fired | 121 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, rev, n <= 3 (H, P): veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0191 (-0.0012 / +0.0014 / +0.0189) |
| setting H | 1260 | +0.0195 (-0.0011 / +0.0018 / +0.0188) (setting 0.0390) |
| setting P | 1260 | -0.0004 (-0.0000 / -0.0005 / +0.0001) (setting -0.0008) |
| N 6 | 639 | +0.0004 (-0.0001 / +0.0005 / +0.0000) |
| N 10 | 655 | +0.0004 (-0.0000 / +0.0004 / +0.0000) |
| N 20 | 621 | +0.0003 (-0.0000 / +0.0000 / +0.0004) |
| N 40 | 605 | +0.0180 (-0.0011 / +0.0005 / +0.0185) |
| visit rev | 2520 | +0.0191 (-0.0012 / +0.0014 / +0.0189) |
| state borrows | 2479 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state blocked | 26 | +0.0191 (-0.0012 / +0.0014 / +0.0189) |
| state not fired | 15 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, rev, n <= 3 (H, P): veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0134 (-0.1032 / -0.0633 / +0.1531) |
| setting H | 1260 | -0.0697 (-0.0607 / -0.0320 / +0.0230) (setting -0.1394) |
| setting P | 1260 | +0.0563 (-0.0425 / -0.0313 / +0.1301) (setting 0.1126) |
| N 6 | 639 | -0.0660 (-0.0532 / -0.0030 / -0.0098) |
| N 10 | 655 | +0.0857 (-0.0330 / -0.0140 / +0.1327) |
| N 20 | 621 | -0.0496 (-0.0109 / -0.0250 / -0.0136) |
| N 40 | 605 | +0.0165 (-0.0061 / -0.0213 / +0.0439) |
| visit rev | 2520 | -0.0134 (-0.1032 / -0.0633 / +0.1531) |
| state borrows | 2479 | -0.0134 (-0.1032 / -0.0633 / +0.1531) |
| state blocked | 26 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state not fired | 15 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, rev, n <= 3 (H, P): (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0325 (-0.1020 / -0.0647 / +0.1342) |
| setting H | 1260 | -0.0892 (-0.0596 / -0.0339 / +0.0043) (setting -0.1784) |
| setting P | 1260 | +0.0567 (-0.0425 / -0.0308 / +0.1300) (setting 0.1134) |
| N 6 | 639 | -0.0664 (-0.0531 / -0.0035 / -0.0098) |
| N 10 | 655 | +0.0854 (-0.0330 / -0.0144 / +0.1327) |
| N 20 | 621 | -0.0499 (-0.0109 / -0.0250 / -0.0140) |
| N 40 | 605 | -0.0015 (-0.0051 / -0.0218 / +0.0254) |
| visit rev | 2520 | -0.0325 (-0.1020 / -0.0647 / +0.1342) |
| state borrows | 2479 | -0.0134 (-0.1032 / -0.0633 / +0.1531) |
| state blocked | 26 | -0.0191 (+0.0012 / -0.0014 / -0.0189) |
| state not fired | 15 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, all, n <= 3: veto - (0.45, 0.25)

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | +0.0233 (-0.0039 / +0.0090 / +0.0182) |
| setting H | 1422 | +0.0045 (-0.0003 / +0.0006 / +0.0042) (setting 0.0363) |
| setting P | 1422 | +0.0033 (-0.0002 / +0.0002 / +0.0033) (setting 0.0260) |
| setting H_nr10 | 162 | -0.0004 (-0.0001 / -0.0003 / -0.0000) (setting -0.0035) |
| setting P_nr10 | 162 | +0.0000 (+0.0000 / +0.0001 / -0.0001) (setting 0.0002) |
| setting H_nr18w | 306 | +0.0119 (-0.0005 / +0.0015 / +0.0108) (setting 0.0949) |
| setting P_nr18w | 306 | +0.0011 (-0.0028 / +0.0036 / +0.0002) (setting 0.0086) |
| setting H_stairs80 | 1422 | +0.0019 (+0.0001 / +0.0018 / +0.0000) (setting 0.0155) |
| setting P_stairs80 | 1422 | +0.0011 (-0.0001 / +0.0012 / -0.0000) (setting 0.0088) |
| N 6 | 1679 | +0.0125 (-0.0012 / +0.0028 / +0.0108) |
| N 10 | 1722 | +0.0034 (-0.0010 / +0.0012 / +0.0032) |
| N 20 | 1623 | +0.0011 (-0.0001 / +0.0010 / +0.0002) |
| N 40 | 1600 | +0.0063 (-0.0016 / +0.0040 / +0.0040) |
| visit first | 4104 | +0.0191 (-0.0036 / +0.0087 / +0.0141) |
| visit rev | 2520 | +0.0042 (-0.0003 / +0.0003 / +0.0042) |
| state borrows | 5887 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state blocked | 143 | +0.0233 (-0.0039 / +0.0090 / +0.0182) |
| state not fired | 594 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, all, n <= 3: veto - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0520 (-0.0744 / -0.0015 / +0.0239) |
| setting H | 1422 | -0.0165 (-0.0139 / -0.0078 / +0.0051) (setting -0.1324) |
| setting P | 1422 | +0.0103 (-0.0097 / -0.0089 / +0.0289) (setting 0.0826) |
| setting H_nr10 | 162 | +0.0023 (-0.0061 / +0.0063 / +0.0021) (setting 0.0181) |
| setting P_nr10 | 162 | -0.0163 (-0.0065 / +0.0183 / -0.0282) (setting -0.1306) |
| setting H_nr18w | 306 | -0.0024 (-0.0066 / +0.0036 / +0.0006) (setting -0.0193) |
| setting P_nr18w | 306 | +0.0069 (-0.0047 / +0.0081 / +0.0034) (setting 0.0551) |
| setting H_stairs80 | 1422 | -0.0197 (-0.0141 / -0.0084 / +0.0028) (setting -0.1577) |
| setting P_stairs80 | 1422 | -0.0164 (-0.0128 / -0.0129 / +0.0092) (setting -0.1315) |
| N 6 | 1679 | -0.0122 (-0.0424 / +0.0319 / -0.0017) |
| N 10 | 1722 | -0.0288 (-0.0197 / -0.0109 / +0.0018) |
| N 20 | 1623 | -0.0205 (-0.0089 / -0.0122 / +0.0006) |
| N 40 | 1600 | +0.0095 (-0.0034 / -0.0103 / +0.0232) |
| visit first | 4104 | -0.0490 (-0.0515 / +0.0125 / -0.0100) |
| visit rev | 2520 | -0.0030 (-0.0229 / -0.0140 / +0.0339) |
| state borrows | 5887 | -0.0520 (-0.0744 / -0.0015 / +0.0239) |
| state blocked | 143 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |
| state not fired | 594 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

### l1k0, all, n <= 3: (0.45, 0.25) - flat

| part | queries | score (width / below / above) |
|---|---|---|
| total | - | -0.0753 (-0.0705 / -0.0105 / +0.0057) |
| setting H | 1422 | -0.0211 (-0.0136 / -0.0084 / +0.0009) (setting -0.1686) |
| setting P | 1422 | +0.0071 (-0.0094 / -0.0091 / +0.0256) (setting 0.0566) |
| setting H_nr10 | 162 | +0.0027 (-0.0060 / +0.0066 / +0.0021) (setting 0.0217) |
| setting P_nr10 | 162 | -0.0164 (-0.0065 / +0.0182 / -0.0280) (setting -0.1308) |
| setting H_nr18w | 306 | -0.0143 (-0.0061 / +0.0020 / -0.0102) (setting -0.1143) |
| setting P_nr18w | 306 | +0.0058 (-0.0019 / +0.0045 / +0.0032) (setting 0.0465) |
| setting H_stairs80 | 1422 | -0.0217 (-0.0142 / -0.0102 / +0.0028) (setting -0.1733) |
| setting P_stairs80 | 1422 | -0.0175 (-0.0127 / -0.0141 / +0.0092) (setting -0.1403) |
| N 6 | 1679 | -0.0247 (-0.0413 / +0.0291 / -0.0125) |
| N 10 | 1722 | -0.0322 (-0.0186 / -0.0121 / -0.0014) |
| N 20 | 1623 | -0.0216 (-0.0088 / -0.0132 / +0.0004) |
| N 40 | 1600 | +0.0032 (-0.0018 / -0.0143 / +0.0193) |
| visit first | 4104 | -0.0681 (-0.0479 / +0.0038 / -0.0241) |
| visit rev | 2520 | -0.0072 (-0.0226 / -0.0143 / +0.0297) |
| state borrows | 5887 | -0.0520 (-0.0744 / -0.0015 / +0.0239) |
| state blocked | 143 | -0.0233 (+0.0039 / -0.0090 / -0.0182) |
| state not fired | 594 | +0.0000 (+0.0000 / +0.0000 / +0.0000) |

## Oracle (consultation 20; descriptive)

Per first-visit n = 1 query the lower-scoring of the fixed rule's and flat's intervals, the fixed rule's elsewhere: its aggregate score over n = 1..3, all visits, against flat's.

| arm | oracle score | flat score | ratio | fixed / flat | veto / flat |
|---|---|---|---|---|---|
| l0k0 | 0.1052 | 0.1127 | 0.9339 | 1.0784 | 1.0756 |
| l1k0 | 2.4499 | 2.5760 | 0.9510 | 0.9708 | 0.9798 |

## Paired seed differences (score scopes of readings 1-3)

Per seed (the seed's aggregate), a minus b: mean [95% t interval] sign-flip p (seed values); |difference| < 1e-9 counts as 0.

| arm | scope | pair | coverage | below | above | below - above | width | score |
|---|---|---|---|---|---|---|---|---|
| l0k0 | first, n = 1 | veto - (0.45, 0.25) | -0.0025 [-0.0077, +0.0028] p=0.50 (+0.0000, -0.0037, -0.0037) | +0.0025 [-0.0028, +0.0077] p=0.50 (+0.0037, +0.0037, +0.0000) | -0.0000 [-0.0091, +0.0091] p=1.00 (-0.0037, +0.0000, +0.0037) | +0.0025 [-0.0115, +0.0164] p=0.75 (+0.0074, +0.0037, -0.0037) | -0.0024 [-0.0040, -0.0008] p=0.25 (-0.0030, -0.0023, -0.0017) | -0.0015 [-0.0033, +0.0002] p=0.25 (-0.0023, -0.0009, -0.0014) |
| l0k0 | rev, n <= 3 (H, P) | veto - (0.45, 0.25) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) |
| l0k0 | all, n <= 3 | veto - (0.45, 0.25) | -0.0017 [-0.0065, +0.0031] p=0.50 (+0.0000, -0.0038, -0.0012) | +0.0008 [-0.0009, +0.0026] p=0.50 (+0.0012, +0.0012, +0.0000) | +0.0009 [-0.0039, +0.0056] p=0.75 (-0.0012, +0.0026, +0.0012) | -0.0000 [-0.0054, +0.0053] p=1.00 (+0.0025, -0.0014, -0.0012) | -0.0007 [-0.0014, -0.0000] p=0.25 (-0.0009, -0.0008, -0.0004) | -0.0003 [-0.0010, +0.0004] p=0.25 (-0.0006, -0.0000, -0.0004) |
| l0k0 | first, n = 1 | veto - flat | -0.1006 [-0.1336, -0.0675] p=0.25 (-0.0904, -0.1156, -0.0957) | +0.0282 [-0.0008, +0.0573] p=0.25 (+0.0237, +0.0195, +0.0415) | +0.0724 [+0.0188, +0.1259] p=0.25 (+0.0667, +0.0962, +0.0542) | -0.0441 [-0.1237, +0.0354] p=0.25 (-0.0431, -0.0767, -0.0127) | -0.0171 [-0.0202, -0.0140] p=0.25 (-0.0172, -0.0183, -0.0158) | +0.0460 [-0.0149, +0.1069] p=0.25 (+0.0559, +0.0640, +0.0181) |
| l0k0 | rev, n <= 3 (H, P) | veto - flat | -0.0083 [-0.0365, +0.0199] p=0.25 (-0.0012, -0.0024, -0.0214) | +0.0087 [-0.0152, +0.0326] p=0.50 (+0.0000, +0.0071, +0.0190) | -0.0004 [-0.0099, +0.0091] p=1.00 (+0.0012, -0.0048, +0.0024) | +0.0091 [-0.0138, +0.0321] p=0.50 (-0.0012, +0.0119, +0.0167) | -0.0127 [-0.0149, -0.0104] p=0.25 (-0.0119, -0.0124, -0.0136) | -0.0104 [-0.0218, +0.0009] p=0.25 (-0.0139, -0.0121, -0.0052) |
| l0k0 | all, n <= 3 | veto - flat | -0.0300 [-0.0512, -0.0087] p=0.25 (-0.0214, -0.0385, -0.0300) | +0.0071 [-0.0083, +0.0226] p=0.25 (+0.0063, +0.0014, +0.0137) | +0.0228 [-0.0079, +0.0535] p=0.25 (+0.0151, +0.0371, +0.0163) | -0.0157 [-0.0594, +0.0280] p=0.25 (-0.0088, -0.0357, -0.0025) | -0.0075 [-0.0087, -0.0063] p=0.25 (-0.0072, -0.0072, -0.0081) | +0.0085 [-0.0135, +0.0305] p=0.25 (+0.0038, +0.0187, +0.0030) |
| l0k0 | first, n = 1 | (0.45, 0.25) - flat | -0.0981 [-0.1280, -0.0683] p=0.25 (-0.0904, -0.1120, -0.0920) | +0.0258 [-0.0085, +0.0600] p=0.25 (+0.0200, +0.0158, +0.0415) | +0.0724 [+0.0155, +0.1292] p=0.25 (+0.0704, +0.0962, +0.0505) | -0.0466 [-0.1356, +0.0424] p=0.25 (-0.0504, -0.0804, -0.0090) | -0.0148 [-0.0175, -0.0120] p=0.25 (-0.0142, -0.0160, -0.0141) | +0.0475 [-0.0133, +0.1084] p=0.25 (+0.0582, +0.0649, +0.0195) |
| l0k0 | rev, n <= 3 (H, P) | (0.45, 0.25) - flat | -0.0083 [-0.0365, +0.0199] p=0.25 (-0.0012, -0.0024, -0.0214) | +0.0087 [-0.0152, +0.0326] p=0.50 (+0.0000, +0.0071, +0.0190) | -0.0004 [-0.0099, +0.0091] p=1.00 (+0.0012, -0.0048, +0.0024) | +0.0091 [-0.0138, +0.0321] p=0.50 (-0.0012, +0.0119, +0.0167) | -0.0127 [-0.0149, -0.0104] p=0.25 (-0.0119, -0.0124, -0.0136) | -0.0104 [-0.0218, +0.0009] p=0.25 (-0.0139, -0.0121, -0.0052) |
| l0k0 | all, n <= 3 | (0.45, 0.25) - flat | -0.0283 [-0.0448, -0.0117] p=0.25 (-0.0214, -0.0347, -0.0288) | +0.0063 [-0.0107, +0.0234] p=0.25 (+0.0050, +0.0002, +0.0137) | +0.0220 [-0.0051, +0.0490] p=0.25 (+0.0163, +0.0345, +0.0151) | -0.0156 [-0.0577, +0.0264] p=0.25 (-0.0113, -0.0343, -0.0013) | -0.0068 [-0.0087, -0.0049] p=0.25 (-0.0062, -0.0064, -0.0077) | +0.0088 [-0.0126, +0.0302] p=0.25 (+0.0044, +0.0188, +0.0033) |
| l1k0 | first, n = 1 | veto - (0.45, 0.25) | -0.0050 [-0.0176, +0.0075] p=0.25 (-0.0008, -0.0106, -0.0037) | +0.0050 [-0.0075, +0.0176] p=0.25 (+0.0008, +0.0106, +0.0037) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0050 [-0.0075, +0.0176] p=0.25 (+0.0008, +0.0106, +0.0037) | -0.0031 [-0.0144, +0.0083] p=0.50 (-0.0023, +0.0011, -0.0080) | +0.0092 [+0.0023, +0.0161] p=0.25 (+0.0096, +0.0118, +0.0063) |
| l1k0 | rev, n <= 3 (H, P) | veto - (0.45, 0.25) | -0.0004 [-0.0021, +0.0013] p=1.00 (-0.0012, +0.0000, +0.0000) | +0.0000 [+0.0000, +0.0000] p=1.00 (+0.0000, +0.0000, +0.0000) | +0.0004 [-0.0013, +0.0021] p=1.00 (+0.0012, +0.0000, +0.0000) | -0.0004 [-0.0021, +0.0013] p=1.00 (-0.0012, +0.0000, +0.0000) | -0.0012 [-0.0054, +0.0031] p=0.50 (-0.0031, +0.0000, -0.0004) | +0.0191 [-0.0508, +0.0890] p=0.25 (+0.0514, +0.0004, +0.0055) |
| l1k0 | all, n <= 3 | veto - (0.45, 0.25) | -0.0026 [-0.0097, +0.0045] p=0.50 (+0.0006, -0.0050, -0.0032) | +0.0020 [-0.0071, +0.0110] p=0.50 (-0.0021, +0.0050, +0.0030) | +0.0006 [-0.0014, +0.0026] p=0.50 (+0.0015, +0.0000, +0.0003) | +0.0014 [-0.0096, +0.0124] p=0.75 (-0.0035, +0.0050, +0.0027) | -0.0039 [-0.0093, +0.0016] p=0.25 (-0.0023, -0.0029, -0.0064) | +0.0233 [-0.0282, +0.0749] p=0.25 (+0.0464, +0.0062, +0.0174) |
| l1k0 | first, n = 1 | veto - flat | -0.0320 [-0.0776, +0.0136] p=0.25 (-0.0318, -0.0137, -0.0504) | +0.0009 [-0.0419, +0.0438] p=0.75 (+0.0009, -0.0163, +0.0182) | +0.0311 [+0.0283, +0.0338] p=0.25 (+0.0309, +0.0300, +0.0322) | -0.0301 [-0.0703, +0.0100] p=0.25 (-0.0299, -0.0464, -0.0141) | -0.1572 [-0.2371, -0.0773] p=0.25 (-0.1886, -0.1244, -0.1586) | -0.0904 [-0.3244, +0.1435] p=0.50 (+0.0057, -0.0946, -0.1824) |
| l1k0 | rev, n <= 3 (H, P) | veto - flat | -0.0060 [-0.0283, +0.0164] p=0.50 (-0.0071, -0.0143, +0.0036) | +0.0040 [+0.0006, +0.0074] p=0.25 (+0.0024, +0.0048, +0.0048) | +0.0020 [-0.0210, +0.0250] p=0.75 (+0.0048, +0.0095, -0.0083) | +0.0020 [-0.0221, +0.0261] p=1.00 (-0.0024, -0.0048, +0.0131) | -0.1032 [-0.1293, -0.0771] p=0.25 (-0.0926, -0.1035, -0.1136) | -0.0134 [-0.6217, +0.5949] p=1.00 (+0.0381, +0.2016, -0.2799) |
| l1k0 | all, n <= 3 | veto - flat | -0.0090 [-0.0342, +0.0161] p=0.50 (-0.0199, +0.0001, -0.0073) | -0.0006 [-0.0279, +0.0267] p=1.00 (+0.0086, -0.0128, +0.0025) | +0.0096 [-0.0009, +0.0200] p=0.25 (+0.0113, +0.0127, +0.0048) | -0.0102 [-0.0430, +0.0226] p=0.25 (-0.0028, -0.0254, -0.0023) | -0.0744 [-0.0922, -0.0566] p=0.25 (-0.0825, -0.0689, -0.0718) | -0.0520 [-0.2196, +0.1156] p=0.50 (-0.0681, +0.0221, -0.1099) |
| l1k0 | first, n = 1 | (0.45, 0.25) - flat | -0.0269 [-0.0819, +0.0280] p=0.25 (-0.0310, -0.0031, -0.0467) | -0.0041 [-0.0564, +0.0482] p=1.00 (+0.0001, -0.0270, +0.0145) | +0.0311 [+0.0283, +0.0338] p=0.25 (+0.0309, +0.0300, +0.0322) | -0.0352 [-0.0848, +0.0145] p=0.25 (-0.0307, -0.0570, -0.0177) | -0.1541 [-0.2301, -0.0781] p=0.25 (-0.1863, -0.1255, -0.1506) | -0.0997 [-0.3298, +0.1304] p=0.25 (-0.0038, -0.1064, -0.1888) |
| l1k0 | rev, n <= 3 (H, P) | (0.45, 0.25) - flat | -0.0056 [-0.0278, +0.0166] p=0.50 (-0.0060, -0.0143, +0.0036) | +0.0040 [+0.0006, +0.0074] p=0.25 (+0.0024, +0.0048, +0.0048) | +0.0016 [-0.0210, +0.0242] p=0.75 (+0.0036, +0.0095, -0.0083) | +0.0024 [-0.0211, +0.0259] p=1.00 (-0.0012, -0.0048, +0.0131) | -0.1020 [-0.1317, -0.0724] p=0.25 (-0.0894, -0.1035, -0.1132) | -0.0325 [-0.6383, +0.5734] p=0.75 (-0.0134, +0.2013, -0.2854) |
| l1k0 | all, n <= 3 | (0.45, 0.25) - flat | -0.0065 [-0.0387, +0.0258] p=0.75 (-0.0205, +0.0051, -0.0040) | -0.0026 [-0.0381, +0.0330] p=0.75 (+0.0106, -0.0178, -0.0005) | +0.0090 [-0.0012, +0.0193] p=0.25 (+0.0099, +0.0127, +0.0045) | -0.0116 [-0.0528, +0.0297] p=0.50 (+0.0008, -0.0304, -0.0050) | -0.0705 [-0.0913, -0.0497] p=0.25 (-0.0801, -0.0660, -0.0654) | -0.0753 [-0.2721, +0.1215] p=0.50 (-0.1145, +0.0159, -0.1273) |

## l0k0: aggregate by visit and n

lam 0, cov-len:0, floor (correct simulator, no tempering): PRIMARY. Settings with such queries; queries (H, original fires) pooled; rev: H and P. Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both phases pooled within a seed); '-' = no such query.

| visit | n | settings | queries (H) | flat | (0.45, 0.25) | veto | oracle (first n = 1) |
|---|---|---|---|---|---|---|---|
| first | 1-3 | 8 | 4104 (3923) | 0.9302 / 0.0326 / 0.0372 / 0.1009 / 0.1135 [121/157] | 0.8983 / 0.0418 / 0.0600 / 0.0958 / 0.1296 [95/295] | 0.8959 / 0.0426 / 0.0615 / 0.0949 / 0.1291 [97/297] | 0.9353 / 0.0289 / 0.0359 / 0.0958 / 0.1072 [74/177] |
| first | 4-6 | 8 | 4104 (3905) | 0.9395 / 0.0332 / 0.0273 / 0.0893 / 0.1001 [135/92] | 0.9373 / 0.0342 / 0.0285 / 0.0893 / 0.1000 [138/94] | 0.9389 / 0.0342 / 0.0269 / 0.0893 / 0.1000 [138/92] | 0.9373 / 0.0342 / 0.0285 / 0.0893 / 0.1000 [138/94] |
| first | 1 | 8 | 1368 (1315) | 0.9077 / 0.0469 / 0.0454 / 0.1175 / 0.1383 [59/74] | 0.8095 / 0.0727 / 0.1178 / 0.1027 / 0.1859 [42/204] | 0.8071 / 0.0751 / 0.1178 / 0.1004 / 0.1843 [44/204] | 0.9206 / 0.0339 / 0.0456 / 0.1028 / 0.1187 [21/86] |
| first | 2 | 8 | 1368 (1307) | 0.9540 / 0.0159 / 0.0301 / 0.0932 / 0.0982 [22/42] | 0.9543 / 0.0178 / 0.0280 / 0.0924 / 0.0990 [17/50] | 0.9496 / 0.0178 / 0.0326 / 0.0921 / 0.0992 [17/52] | 0.9543 / 0.0178 / 0.0280 / 0.0924 / 0.0990 [17/50] |
| first | 3 | 8 | 1368 (1301) | 0.9288 / 0.0350 / 0.0361 / 0.0921 / 0.1041 [40/41] | 0.9310 / 0.0349 / 0.0341 / 0.0922 / 0.1040 [36/41] | 0.9310 / 0.0349 / 0.0341 / 0.0922 / 0.1038 [36/41] | 0.9310 / 0.0349 / 0.0341 / 0.0922 / 0.1040 [36/41] |
| first | 4 | 8 | 1368 (1304) | 0.9426 / 0.0259 / 0.0315 / 0.0883 / 0.1000 [42/35] | 0.9438 / 0.0256 / 0.0306 / 0.0883 / 0.0998 [41/35] | 0.9438 / 0.0256 / 0.0306 / 0.0883 / 0.0998 [41/35] | 0.9438 / 0.0256 / 0.0306 / 0.0883 / 0.0998 [41/35] |
| first | 5 | 8 | 1368 (1301) | 0.9447 / 0.0311 / 0.0243 / 0.0895 / 0.0991 [42/23] | 0.9372 / 0.0337 / 0.0292 / 0.0895 / 0.0993 [44/26] | 0.9418 / 0.0337 / 0.0245 / 0.0895 / 0.0991 [44/24] | 0.9372 / 0.0337 / 0.0292 / 0.0895 / 0.0993 [44/26] |
| first | 6 | 8 | 1368 (1300) | 0.9313 / 0.0427 / 0.0260 / 0.0902 / 0.1012 [51/34] | 0.9310 / 0.0433 / 0.0257 / 0.0902 / 0.1008 [53/33] | 0.9310 / 0.0433 / 0.0257 / 0.0902 / 0.1010 [53/33] | 0.9310 / 0.0433 / 0.0257 / 0.0902 / 0.1008 [53/33] |
| rev | 1-3 | 2 | 2520 (2520) | 0.9246 / 0.0345 / 0.0409 / 0.1017 / 0.1196 [87/103] | 0.9163 / 0.0433 / 0.0405 / 0.0891 / 0.1092 [109/102] | 0.9163 / 0.0433 / 0.0405 / 0.0891 / 0.1092 [109/102] | 0.9163 / 0.0433 / 0.0405 / 0.0891 / 0.1092 [109/102] |
| rev | 4-6 | 2 | 2520 (2520) | 0.9440 / 0.0337 / 0.0222 / 0.0916 / 0.1002 [85/56] | 0.9413 / 0.0345 / 0.0242 / 0.0916 / 0.1002 [87/61] | 0.9413 / 0.0345 / 0.0242 / 0.0916 / 0.1002 [87/61] | 0.9413 / 0.0345 / 0.0242 / 0.0916 / 0.1002 [87/61] |
| rev | 1 | 2 | 840 (840) | 0.9083 / 0.0405 / 0.0512 / 0.1211 / 0.1468 [34/43] | 0.8881 / 0.0583 / 0.0536 / 0.0857 / 0.1191 [49/45] | 0.8881 / 0.0583 / 0.0536 / 0.0857 / 0.1191 [49/45] | 0.8881 / 0.0583 / 0.0536 / 0.0857 / 0.1191 [49/45] |
| rev | 2 | 2 | 840 (840) | 0.9238 / 0.0298 / 0.0464 / 0.0925 / 0.1087 [25/39] | 0.9226 / 0.0369 / 0.0405 / 0.0902 / 0.1051 [31/34] | 0.9226 / 0.0369 / 0.0405 / 0.0902 / 0.1051 [31/34] | 0.9226 / 0.0369 / 0.0405 / 0.0902 / 0.1051 [31/34] |
| rev | 3 | 2 | 840 (840) | 0.9417 / 0.0333 / 0.0250 / 0.0916 / 0.1033 [28/21] | 0.9381 / 0.0345 / 0.0274 / 0.0913 / 0.1034 [29/23] | 0.9381 / 0.0345 / 0.0274 / 0.0913 / 0.1034 [29/23] | 0.9381 / 0.0345 / 0.0274 / 0.0913 / 0.1034 [29/23] |
| rev | 4 | 2 | 840 (840) | 0.9310 / 0.0429 / 0.0262 / 0.0927 / 0.1046 [36/22] | 0.9286 / 0.0429 / 0.0286 / 0.0927 / 0.1046 [36/24] | 0.9286 / 0.0429 / 0.0286 / 0.0927 / 0.1046 [36/24] | 0.9286 / 0.0429 / 0.0286 / 0.0927 / 0.1046 [36/24] |
| rev | 5 | 2 | 840 (840) | 0.9536 / 0.0262 / 0.0202 / 0.0906 / 0.0982 [22/17] | 0.9536 / 0.0250 / 0.0214 / 0.0908 / 0.0980 [21/18] | 0.9536 / 0.0250 / 0.0214 / 0.0908 / 0.0980 [21/18] | 0.9536 / 0.0250 / 0.0214 / 0.0908 / 0.0980 [21/18] |
| rev | 6 | 2 | 840 (840) | 0.9476 / 0.0321 / 0.0202 / 0.0914 / 0.0979 [27/17] | 0.9417 / 0.0357 / 0.0226 / 0.0914 / 0.0980 [30/19] | 0.9417 / 0.0357 / 0.0226 / 0.0914 / 0.0980 [30/19] | 0.9417 / 0.0357 / 0.0226 / 0.0914 / 0.0980 [30/19] |
| all | 1-3 | 8 | 6624 (6443) | 0.9340 / 0.0286 / 0.0374 / 0.1006 / 0.1127 [208/260] | 0.9057 / 0.0350 / 0.0593 / 0.0938 / 0.1215 [204/397] | 0.9040 / 0.0358 / 0.0602 / 0.0931 / 0.1212 [206/399] | 0.9352 / 0.0268 / 0.0380 / 0.0937 / 0.1052 [183/279] |
| all | 4-6 | 8 | 6624 (6425) | 0.9408 / 0.0339 / 0.0253 / 0.0898 / 0.0996 [220/148] | 0.9387 / 0.0350 / 0.0263 / 0.0898 / 0.0995 [225/155] | 0.9395 / 0.0350 / 0.0255 / 0.0898 / 0.0995 [225/153] | 0.9387 / 0.0350 / 0.0263 / 0.0898 / 0.0995 [225/155] |
| all | 1 | 8 | 2208 (2155) | 0.9161 / 0.0395 / 0.0444 / 0.1175 / 0.1369 [93/117] | 0.8299 / 0.0589 / 0.1112 / 0.0980 / 0.1638 [91/249] | 0.8274 / 0.0614 / 0.1112 / 0.0963 / 0.1628 [93/249] | 0.9183 / 0.0345 / 0.0472 / 0.0978 / 0.1150 [70/131] |
| all | 2 | 8 | 2208 (2147) | 0.9473 / 0.0184 / 0.0342 / 0.0931 / 0.1006 [47/81] | 0.9494 / 0.0177 / 0.0329 / 0.0921 / 0.1002 [48/84] | 0.9468 / 0.0177 / 0.0354 / 0.0918 / 0.1003 [48/86] | 0.9494 / 0.0177 / 0.0329 / 0.0921 / 0.1002 [48/84] |
| all | 3 | 8 | 2208 (2141) | 0.9385 / 0.0281 / 0.0335 / 0.0911 / 0.1006 [68/62] | 0.9378 / 0.0282 / 0.0340 / 0.0912 / 0.1005 [65/64] | 0.9378 / 0.0282 / 0.0340 / 0.0912 / 0.1005 [65/64] | 0.9378 / 0.0282 / 0.0340 / 0.0912 / 0.1005 [65/64] |
| all | 4 | 8 | 2208 (2144) | 0.9396 / 0.0313 / 0.0291 / 0.0888 / 0.0994 [78/57] | 0.9403 / 0.0310 / 0.0287 / 0.0888 / 0.0992 [77/59] | 0.9403 / 0.0310 / 0.0287 / 0.0888 / 0.0992 [77/59] | 0.9403 / 0.0310 / 0.0287 / 0.0888 / 0.0992 [77/59] |
| all | 5 | 8 | 2208 (2141) | 0.9487 / 0.0307 / 0.0205 / 0.0898 / 0.0988 [64/40] | 0.9433 / 0.0330 / 0.0237 / 0.0898 / 0.0989 [65/44] | 0.9459 / 0.0330 / 0.0211 / 0.0898 / 0.0987 [65/42] | 0.9433 / 0.0330 / 0.0237 / 0.0898 / 0.0989 [65/44] |
| all | 6 | 8 | 2208 (2140) | 0.9341 / 0.0396 / 0.0263 / 0.0908 / 0.1006 [78/51] | 0.9325 / 0.0409 / 0.0266 / 0.0908 / 0.1005 [83/52] | 0.9325 / 0.0409 / 0.0266 / 0.0908 / 0.1006 [83/52] | 0.9325 / 0.0409 / 0.0266 / 0.0908 / 0.1005 [83/52] |

## l0k0: by setting and visit

lam 0, cov-len:0, floor (correct simulator, no tempering): PRIMARY. n = 1, 1..3 and 4..6. Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both phases pooled within a seed); '-' = no such query.

| setting | visit | n | queries (H) | flat | (0.45, 0.25) | veto |
|---|---|---|---|---|---|---|
| H | first | 1 | 54 (48) | 0.8519 / 0.0556 / 0.0926 / 0.1158 / 0.1401 [3/5] | 0.7593 / 0.1111 / 0.1296 / 0.1082 / 0.1744 [6/7] | 0.7593 / 0.1111 / 0.1296 / 0.1047 / 0.1716 [6/7] |
| H | first | 1-3 | 162 (143) | 0.9074 / 0.0432 / 0.0494 / 0.0989 / 0.1186 [7/8] | 0.8765 / 0.0617 / 0.0617 / 0.0961 / 0.1305 [10/10] | 0.8765 / 0.0617 / 0.0617 / 0.0949 / 0.1295 [10/10] |
| H | first | 4-6 | 162 (141) | 0.9444 / 0.0370 / 0.0185 / 0.0862 / 0.0972 [6/3] | 0.9383 / 0.0370 / 0.0247 / 0.0860 / 0.0978 [6/4] | 0.9444 / 0.0370 / 0.0185 / 0.0861 / 0.0978 [6/3] |
| H | rev | 1 | 420 (420) | 0.9238 / 0.0310 / 0.0452 / 0.1196 / 0.1381 [13/19] | 0.8857 / 0.0643 / 0.0500 / 0.0821 / 0.1119 [27/21] | 0.8857 / 0.0643 / 0.0500 / 0.0821 / 0.1119 [27/21] |
| H | rev | 1-3 | 1260 (1260) | 0.9246 / 0.0325 / 0.0429 / 0.0991 / 0.1150 [41/54] | 0.9135 / 0.0444 / 0.0421 / 0.0858 / 0.1048 [56/53] | 0.9135 / 0.0444 / 0.0421 / 0.0858 / 0.1048 [56/53] |
| H | rev | 4-6 | 1260 (1260) | 0.9405 / 0.0349 / 0.0246 / 0.0888 / 0.0978 [44/31] | 0.9381 / 0.0365 / 0.0254 / 0.0888 / 0.0976 [46/32] | 0.9381 / 0.0365 / 0.0254 / 0.0888 / 0.0976 [46/32] |
| H | all | 1 | 474 (468) | 0.9156 / 0.0338 / 0.0506 / 0.1192 / 0.1383 [16/24] | 0.8713 / 0.0696 / 0.0591 / 0.0851 / 0.1190 [33/28] | 0.8713 / 0.0696 / 0.0591 / 0.0847 / 0.1187 [33/28] |
| H | all | 1-3 | 1422 (1403) | 0.9226 / 0.0338 / 0.0436 / 0.0990 / 0.1154 [48/62] | 0.9093 / 0.0464 / 0.0443 / 0.0870 / 0.1078 [66/63] | 0.9093 / 0.0464 / 0.0443 / 0.0868 / 0.1076 [66/63] |
| H | all | 4-6 | 1422 (1401) | 0.9409 / 0.0352 / 0.0239 / 0.0885 / 0.0977 [50/34] | 0.9381 / 0.0366 / 0.0253 / 0.0885 / 0.0976 [52/36] | 0.9388 / 0.0366 / 0.0246 / 0.0885 / 0.0976 [52/35] |
| P | first | 1 | 54 (47) | 0.8889 / 0.0926 / 0.0185 / 0.1264 / 0.1664 [5/1] | 0.8333 / 0.1296 / 0.0370 / 0.1057 / 0.2626 [7/2] | 0.8333 / 0.1296 / 0.0370 / 0.1038 / 0.2607 [7/2] |
| P | first | 1-3 | 162 (140) | 0.9074 / 0.0617 / 0.0309 / 0.1076 / 0.1283 [10/5] | 0.8889 / 0.0864 / 0.0247 / 0.1000 / 0.1610 [14/4] | 0.8827 / 0.0864 / 0.0309 / 0.0994 / 0.1603 [14/5] |
| P | first | 4-6 | 162 (141) | 0.9321 / 0.0247 / 0.0432 / 0.0928 / 0.1078 [4/7] | 0.9321 / 0.0247 / 0.0432 / 0.0926 / 0.1069 [4/7] | 0.9321 / 0.0247 / 0.0432 / 0.0927 / 0.1071 [4/7] |
| P | rev | 1 | 420 (420) | 0.8929 / 0.0500 / 0.0571 / 0.1225 / 0.1554 [21/24] | 0.8905 / 0.0524 / 0.0571 / 0.0892 / 0.1263 [22/24] | 0.8905 / 0.0524 / 0.0571 / 0.0892 / 0.1263 [22/24] |
| P | rev | 1-3 | 1260 (1260) | 0.9246 / 0.0365 / 0.0389 / 0.1044 / 0.1242 [46/49] | 0.9190 / 0.0421 / 0.0389 / 0.0924 / 0.1135 [53/49] | 0.9190 / 0.0421 / 0.0389 / 0.0924 / 0.1135 [53/49] |
| P | rev | 4-6 | 1260 (1260) | 0.9476 / 0.0325 / 0.0198 / 0.0944 / 0.1027 [41/25] | 0.9444 / 0.0325 / 0.0230 / 0.0944 / 0.1029 [41/29] | 0.9444 / 0.0325 / 0.0230 / 0.0944 / 0.1029 [41/29] |
| P | all | 1 | 474 (467) | 0.8924 / 0.0549 / 0.0527 / 0.1230 / 0.1567 [26/25] | 0.8840 / 0.0612 / 0.0549 / 0.0911 / 0.1418 [29/26] | 0.8840 / 0.0612 / 0.0549 / 0.0909 / 0.1416 [29/26] |
| P | all | 1-3 | 1422 (1400) | 0.9226 / 0.0394 / 0.0380 / 0.1047 / 0.1246 [56/54] | 0.9156 / 0.0471 / 0.0373 / 0.0932 / 0.1189 [67/53] | 0.9149 / 0.0471 / 0.0380 / 0.0932 / 0.1188 [67/54] |
| P | all | 4-6 | 1422 (1401) | 0.9459 / 0.0316 / 0.0225 / 0.0942 / 0.1033 [45/32] | 0.9430 / 0.0316 / 0.0253 / 0.0942 / 0.1033 [45/36] | 0.9430 / 0.0316 / 0.0253 / 0.0942 / 0.1033 [45/36] |
| H_nr10 | first | 1 | 54 (48) | 0.9444 / 0.0370 / 0.0185 / 0.1053 / 0.1133 [2/1] | 0.8333 / 0.0741 / 0.0926 / 0.1053 / 0.1950 [4/5] | 0.8333 / 0.0741 / 0.0926 / 0.1012 / 0.1909 [4/5] |
| H_nr10 | first | 1-3 | 162 (138) | 0.9444 / 0.0247 / 0.0309 / 0.0933 / 0.0993 [4/5] | 0.9136 / 0.0370 / 0.0494 / 0.0937 / 0.1268 [6/8] | 0.9136 / 0.0370 / 0.0494 / 0.0921 / 0.1252 [6/8] |
| H_nr10 | first | 4-6 | 162 (138) | 0.9198 / 0.0370 / 0.0432 / 0.0854 / 0.0980 [6/7] | 0.9198 / 0.0370 / 0.0432 / 0.0853 / 0.0977 [6/7] | 0.9198 / 0.0370 / 0.0432 / 0.0853 / 0.0980 [6/7] |
| P_nr10 | first | 1 | 54 (46) | 0.9630 / 0.0370 / 0.0000 / 0.1249 / 0.1311 [2/0] | 0.7963 / 0.1111 / 0.0926 / 0.1242 / 0.2123 [6/5] | 0.7963 / 0.1111 / 0.0926 / 0.1204 / 0.2086 [6/5] |
| P_nr10 | first | 1-3 | 162 (137) | 0.9321 / 0.0370 / 0.0309 / 0.1065 / 0.1154 [6/5] | 0.8827 / 0.0617 / 0.0556 / 0.1068 / 0.1413 [10/9] | 0.8765 / 0.0617 / 0.0617 / 0.1052 / 0.1409 [10/10] |
| P_nr10 | first | 4-6 | 162 (138) | 0.9506 / 0.0247 / 0.0247 / 0.0921 / 0.1012 [4/4] | 0.9383 / 0.0309 / 0.0309 / 0.0921 / 0.1020 [5/5] | 0.9444 / 0.0309 / 0.0247 / 0.0922 / 0.1017 [5/4] |
| H_nr18w | first | 1 | 102 (89) | 0.9020 / 0.0294 / 0.0686 / 0.1064 / 0.1277 [3/7] | 0.7549 / 0.0882 / 0.1569 / 0.0965 / 0.2063 [9/16] | 0.7647 / 0.0882 / 0.1471 / 0.0940 / 0.2038 [9/15] |
| H_nr18w | first | 1-3 | 306 (261) | 0.9412 / 0.0131 / 0.0458 / 0.0931 / 0.1022 [4/14] | 0.8856 / 0.0359 / 0.0784 / 0.0898 / 0.1305 [11/24] | 0.8889 / 0.0359 / 0.0752 / 0.0889 / 0.1295 [11/23] |
| H_nr18w | first | 4-6 | 306 (252) | 0.9510 / 0.0359 / 0.0131 / 0.0834 / 0.0917 [11/4] | 0.9510 / 0.0359 / 0.0131 / 0.0835 / 0.0912 [11/4] | 0.9510 / 0.0359 / 0.0131 / 0.0835 / 0.0913 [11/4] |
| P_nr18w | first | 1 | 102 (89) | 0.9118 / 0.0392 / 0.0490 / 0.1243 / 0.1417 [4/5] | 0.8431 / 0.0588 / 0.0980 / 0.1167 / 0.1602 [6/10] | 0.8137 / 0.0784 / 0.1078 / 0.1135 / 0.1629 [8/11] |
| P_nr18w | first | 1-3 | 306 (260) | 0.9444 / 0.0229 / 0.0327 / 0.1061 / 0.1139 [7/10] | 0.9216 / 0.0261 / 0.0523 / 0.1037 / 0.1218 [8/16] | 0.9118 / 0.0327 / 0.0556 / 0.1023 / 0.1224 [10/17] |
| P_nr18w | first | 4-6 | 306 (251) | 0.9216 / 0.0425 / 0.0359 / 0.0927 / 0.1066 [13/11] | 0.9248 / 0.0425 / 0.0327 / 0.0930 / 0.1059 [13/10] | 0.9248 / 0.0425 / 0.0327 / 0.0929 / 0.1058 [13/10] |
| H_stairs80 | first | 1 | 474 (474) | 0.8987 / 0.0443 / 0.0570 / 0.1146 / 0.1373 [21/27] | 0.8143 / 0.0063 / 0.1793 / 0.0794 / 0.1303 [3/85] | 0.8143 / 0.0063 / 0.1793 / 0.0794 / 0.1303 [3/85] |
| H_stairs80 | first | 1-3 | 1422 (1422) | 0.9290 / 0.0281 / 0.0429 / 0.0974 / 0.1113 [40/61] | 0.9015 / 0.0113 / 0.0872 / 0.0849 / 0.1084 [16/124] | 0.9015 / 0.0113 / 0.0872 / 0.0849 / 0.1084 [16/124] |
| H_stairs80 | first | 4-6 | 1422 (1422) | 0.9473 / 0.0295 / 0.0232 / 0.0883 / 0.0962 [42/33] | 0.9451 / 0.0316 / 0.0232 / 0.0882 / 0.0961 [45/33] | 0.9451 / 0.0316 / 0.0232 / 0.0882 / 0.0961 [45/33] |
| P_stairs80 | first | 1 | 474 (474) | 0.9008 / 0.0401 / 0.0591 / 0.1224 / 0.1489 [19/28] | 0.8418 / 0.0021 / 0.1561 / 0.0859 / 0.1458 [1/74] | 0.8418 / 0.0021 / 0.1561 / 0.0859 / 0.1458 [1/74] |
| P_stairs80 | first | 1-3 | 1422 (1422) | 0.9353 / 0.0302 / 0.0345 / 0.1046 / 0.1192 [43/49] | 0.9156 / 0.0141 / 0.0703 / 0.0913 / 0.1167 [20/100] | 0.9156 / 0.0141 / 0.0703 / 0.0913 / 0.1167 [20/100] |
| P_stairs80 | first | 4-6 | 1422 (1422) | 0.9494 / 0.0345 / 0.0162 / 0.0937 / 0.1022 [49/23] | 0.9494 / 0.0338 / 0.0169 / 0.0937 / 0.1021 [48/24] | 0.9494 / 0.0338 / 0.0169 / 0.0937 / 0.1021 [48/24] |

## l1k0: aggregate by visit and n

lam 1, cov-len:0, floor (discrepant simulator, no tempering): diagnostic. Settings with such queries; queries (H, original fires) pooled; rev: H and P. Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both phases pooled within a seed); '-' = no such query.

| visit | n | settings | queries (H) | flat | (0.45, 0.25) | veto | oracle (first n = 1) |
|---|---|---|---|---|---|---|---|
| first | 1-3 | 8 | 4104 (3525) | 0.6101 / 0.3386 / 0.0513 / 0.3459 / 2.5437 [1418/127] | 0.5994 / 0.3399 / 0.0606 / 0.2943 / 2.4227 [1352/157] | 0.5963 / 0.3419 / 0.0618 / 0.2887 / 2.4694 [1360/159] | 0.6150 / 0.3313 / 0.0537 / 0.3017 / 2.3653 [1334/136] |
| first | 4-6 | 8 | 4104 (2975) | 0.6084 / 0.3539 / 0.0377 / 0.2494 / 1.8315 [1510/97] | 0.6090 / 0.3539 / 0.0371 / 0.2514 / 1.8307 [1502/99] | 0.6083 / 0.3538 / 0.0379 / 0.2512 / 1.8312 [1501/100] | 0.6090 / 0.3539 / 0.0371 / 0.2514 / 1.8307 [1502/99] |
| first | 1 | 8 | 1368 (1247) | 0.6325 / 0.3135 / 0.0540 / 0.5238 / 2.8402 [421/41] | 0.6056 / 0.3094 / 0.0850 / 0.3697 / 2.7405 [394/71] | 0.6005 / 0.3144 / 0.0850 / 0.3666 / 2.7497 [398/71] | 0.6523 / 0.2835 / 0.0643 / 0.3919 / 2.5685 [376/50] |
| first | 2 | 8 | 1368 (1162) | 0.6157 / 0.3346 / 0.0497 / 0.2781 / 2.4960 [476/44] | 0.6125 / 0.3391 / 0.0485 / 0.2679 / 2.3507 [454/43] | 0.6128 / 0.3376 / 0.0497 / 0.2643 / 2.3910 [456/44] | 0.6125 / 0.3391 / 0.0485 / 0.2679 / 2.3507 [454/43] |
| first | 3 | 8 | 1368 (1116) | 0.5822 / 0.3676 / 0.0502 / 0.2357 / 2.2948 [521/42] | 0.5802 / 0.3713 / 0.0485 / 0.2452 / 2.1768 [504/43] | 0.5755 / 0.3738 / 0.0508 / 0.2352 / 2.2675 [506/44] | 0.5802 / 0.3713 / 0.0485 / 0.2452 / 2.1768 [504/43] |
| first | 4 | 8 | 1368 (1051) | 0.5905 / 0.3773 / 0.0322 / 0.2436 / 1.7223 [525/27] | 0.5906 / 0.3772 / 0.0322 / 0.2511 / 1.7273 [521/27] | 0.5906 / 0.3772 / 0.0322 / 0.2509 / 1.7274 [521/27] | 0.5906 / 0.3772 / 0.0322 / 0.2511 / 1.7273 [521/27] |
| first | 5 | 8 | 1368 (991) | 0.6172 / 0.3425 / 0.0403 / 0.2584 / 1.6778 [495/38] | 0.6160 / 0.3435 / 0.0405 / 0.2573 / 1.6717 [495/39] | 0.6160 / 0.3435 / 0.0405 / 0.2573 / 1.6716 [495/39] | 0.6160 / 0.3435 / 0.0405 / 0.2573 / 1.6717 [495/39] |
| first | 6 | 8 | 1368 (933) | 0.6175 / 0.3420 / 0.0405 / 0.2462 / 2.0943 [490/32] | 0.6204 / 0.3409 / 0.0387 / 0.2456 / 2.0930 [486/33] | 0.6183 / 0.3407 / 0.0410 / 0.2454 / 2.0944 [485/34] | 0.6204 / 0.3409 / 0.0387 / 0.2456 / 2.0930 [486/33] |
| rev | 1-3 | 2 | 2520 (2505) | 0.6063 / 0.3234 / 0.0702 / 0.3812 / 2.6264 [815/177] | 0.6008 / 0.3274 / 0.0718 / 0.2791 / 2.5939 [825/181] | 0.6004 / 0.3274 / 0.0722 / 0.2779 / 2.6130 [825/182] | 0.6008 / 0.3274 / 0.0718 / 0.2791 / 2.5939 [825/181] |
| rev | 4-6 | 2 | 2520 (2375) | 0.5881 / 0.3508 / 0.0611 / 0.2595 / 2.2904 [884/154] | 0.5857 / 0.3544 / 0.0599 / 0.2597 / 2.2950 [893/151] | 0.5857 / 0.3532 / 0.0611 / 0.2581 / 2.3057 [890/154] | 0.5857 / 0.3544 / 0.0599 / 0.2597 / 2.2950 [893/151] |
| rev | 1 | 2 | 840 (839) | 0.6619 / 0.2738 / 0.0643 / 0.6061 / 2.9023 [230/54] | 0.6417 / 0.2833 / 0.0750 / 0.3443 / 2.9971 [238/63] | 0.6417 / 0.2833 / 0.0750 / 0.3440 / 3.0005 [238/63] | 0.6417 / 0.2833 / 0.0750 / 0.3443 / 2.9971 [238/63] |
| rev | 2 | 2 | 840 (833) | 0.5798 / 0.3440 / 0.0762 / 0.2953 / 2.6070 [289/64] | 0.5798 / 0.3476 / 0.0726 / 0.2534 / 2.5295 [292/61] | 0.5786 / 0.3476 / 0.0738 / 0.2502 / 2.5831 [292/62] | 0.5798 / 0.3476 / 0.0726 / 0.2534 / 2.5295 [292/61] |
| rev | 3 | 2 | 840 (833) | 0.5774 / 0.3524 / 0.0702 / 0.2421 / 2.3699 [296/59] | 0.5810 / 0.3512 / 0.0679 / 0.2397 / 2.2550 [295/57] | 0.5810 / 0.3512 / 0.0679 / 0.2396 / 2.2553 [295/57] | 0.5810 / 0.3512 / 0.0679 / 0.2397 / 2.2550 [295/57] |
| rev | 4 | 2 | 840 (818) | 0.5690 / 0.3798 / 0.0512 / 0.2812 / 2.1997 [319/43] | 0.5679 / 0.3810 / 0.0512 / 0.2797 / 2.2222 [320/43] | 0.5679 / 0.3798 / 0.0524 / 0.2795 / 2.2175 [319/44] | 0.5679 / 0.3810 / 0.0512 / 0.2797 / 2.2222 [320/43] |
| rev | 5 | 2 | 840 (793) | 0.6107 / 0.3298 / 0.0595 / 0.2552 / 2.2262 [277/50] | 0.6083 / 0.3333 / 0.0583 / 0.2539 / 2.2291 [280/49] | 0.6060 / 0.3333 / 0.0607 / 0.2517 / 2.2696 [280/51] | 0.6083 / 0.3333 / 0.0583 / 0.2539 / 2.2291 [280/49] |
| rev | 6 | 2 | 840 (764) | 0.5845 / 0.3429 / 0.0726 / 0.2423 / 2.4452 [288/61] | 0.5810 / 0.3488 / 0.0702 / 0.2455 / 2.4338 [293/59] | 0.5833 / 0.3464 / 0.0702 / 0.2432 / 2.4301 [291/59] | 0.5810 / 0.3488 / 0.0702 / 0.2455 / 2.4338 [293/59] |
| all | 1-3 | 8 | 6624 (6030) | 0.6104 / 0.3336 / 0.0559 / 0.3554 / 2.5760 [2233/304] | 0.6040 / 0.3311 / 0.0649 / 0.2849 / 2.5007 [2177/338] | 0.6014 / 0.3331 / 0.0655 / 0.2810 / 2.5241 [2185/341] | 0.6168 / 0.3245 / 0.0587 / 0.2917 / 2.4499 [2159/317] |
| all | 4-6 | 8 | 6624 (5350) | 0.6026 / 0.3558 / 0.0416 / 0.2445 / 2.0033 [2394/251] | 0.6020 / 0.3565 / 0.0415 / 0.2454 / 2.0035 [2395/250] | 0.6020 / 0.3561 / 0.0419 / 0.2450 / 2.0059 [2391/254] | 0.6020 / 0.3565 / 0.0415 / 0.2454 / 2.0035 [2395/250] |
| all | 1 | 8 | 2208 (2086) | 0.6438 / 0.3003 / 0.0559 / 0.5476 / 2.7832 [651/95] | 0.6185 / 0.2963 / 0.0852 / 0.3577 / 2.7529 [632/134] | 0.6135 / 0.3013 / 0.0852 / 0.3547 / 2.7630 [636/134] | 0.6570 / 0.2765 / 0.0665 / 0.3780 / 2.6004 [614/113] |
| all | 2 | 8 | 2208 (1995) | 0.6190 / 0.3226 / 0.0584 / 0.2863 / 2.6460 [765/108] | 0.6199 / 0.3238 / 0.0563 / 0.2648 / 2.5024 [746/104] | 0.6199 / 0.3223 / 0.0578 / 0.2609 / 2.5488 [748/106] | 0.6199 / 0.3238 / 0.0563 / 0.2648 / 2.5024 [746/104] |
| all | 3 | 8 | 2208 (1949) | 0.5685 / 0.3780 / 0.0535 / 0.2323 / 2.2988 [817/101] | 0.5736 / 0.3732 / 0.0532 / 0.2321 / 2.2468 [799/100] | 0.5708 / 0.3757 / 0.0535 / 0.2274 / 2.2604 [801/101] | 0.5736 / 0.3732 / 0.0532 / 0.2321 / 2.2468 [799/100] |
| all | 4 | 8 | 2208 (1869) | 0.5750 / 0.3855 / 0.0394 / 0.2339 / 1.9895 [844/70] | 0.5749 / 0.3857 / 0.0394 / 0.2378 / 1.9977 [841/70] | 0.5749 / 0.3854 / 0.0397 / 0.2376 / 1.9968 [840/71] | 0.5749 / 0.3857 / 0.0394 / 0.2378 / 1.9977 [841/70] |
| all | 5 | 8 | 2208 (1784) | 0.6171 / 0.3417 / 0.0412 / 0.2552 / 1.7909 [772/88] | 0.6154 / 0.3435 / 0.0412 / 0.2538 / 1.7853 [775/88] | 0.6148 / 0.3435 / 0.0417 / 0.2533 / 1.7941 [775/90] | 0.6154 / 0.3435 / 0.0412 / 0.2538 / 1.7853 [775/88] |
| all | 6 | 8 | 2208 (1697) | 0.6157 / 0.3400 / 0.0443 / 0.2444 / 2.2296 [778/93] | 0.6157 / 0.3402 / 0.0440 / 0.2446 / 2.2275 [779/92] | 0.6163 / 0.3395 / 0.0443 / 0.2440 / 2.2267 [776/93] | 0.6157 / 0.3402 / 0.0440 / 0.2446 / 2.2275 [779/92] |

## l1k0: by setting and visit

lam 1, cov-len:0, floor (discrepant simulator, no tempering): diagnostic. n = 1, 1..3 and 4..6. Each cell: coverage / below / above / width / score [misses below/above] (summarize_v59.cs5), seed means (both phases pooled within a seed); '-' = no such query.

| setting | visit | n | queries (H) | flat | (0.45, 0.25) | veto |
|---|---|---|---|---|---|---|
| H | first | 1 | 54 (39) | 0.7222 / 0.2222 / 0.0556 / 0.4696 / 3.3562 [12/3] | 0.7222 / 0.2222 / 0.0556 / 0.3931 / 3.0849 [12/3] | 0.7222 / 0.2222 / 0.0556 / 0.3929 / 3.0846 [12/3] |
| H | first | 1-3 | 162 (102) | 0.7222 / 0.2407 / 0.0370 / 0.3385 / 1.9229 [39/6] | 0.6852 / 0.2778 / 0.0370 / 0.3079 / 1.8300 [45/6] | 0.6852 / 0.2778 / 0.0370 / 0.3067 / 1.8453 [45/6] |
| H | first | 4-6 | 162 (58) | 0.7654 / 0.2222 / 0.0123 / 0.2824 / 0.6437 [36/2] | 0.7654 / 0.2222 / 0.0123 / 0.2931 / 0.6511 [36/2] | 0.7654 / 0.2222 / 0.0123 / 0.2930 / 0.6510 [36/2] |
| H | rev | 1 | 420 (419) | 0.7690 / 0.1881 / 0.0429 / 0.6100 / 2.2205 [79/18] | 0.7690 / 0.1857 / 0.0452 / 0.3180 / 2.0384 [78/19] | 0.7690 / 0.1857 / 0.0452 / 0.3177 / 2.0450 [78/19] |
| H | rev | 1-3 | 1260 (1252) | 0.7230 / 0.2254 / 0.0516 / 0.3785 / 1.9211 [284/65] | 0.7278 / 0.2230 / 0.0492 / 0.2594 / 1.7427 [281/62] | 0.7270 / 0.2230 / 0.0500 / 0.2571 / 1.7817 [281/63] |
| H | rev | 4-6 | 1260 (1183) | 0.7310 / 0.2190 / 0.0500 / 0.2506 / 1.6147 [276/63] | 0.7310 / 0.2214 / 0.0476 / 0.2561 / 1.6110 [279/60] | 0.7310 / 0.2190 / 0.0500 / 0.2533 / 1.6357 [276/63] |
| H | all | 1 | 474 (458) | 0.7637 / 0.1920 / 0.0443 / 0.5940 / 2.3499 [91/21] | 0.7637 / 0.1899 / 0.0464 / 0.3266 / 2.1576 [90/22] | 0.7637 / 0.1899 / 0.0464 / 0.3263 / 2.1634 [90/22] |
| H | all | 1-3 | 1422 (1354) | 0.7229 / 0.2271 / 0.0499 / 0.3739 / 1.9213 [323/71] | 0.7229 / 0.2293 / 0.0478 / 0.2649 / 1.7527 [326/68] | 0.7222 / 0.2293 / 0.0485 / 0.2627 / 1.7889 [326/69] |
| H | all | 4-6 | 1422 (1241) | 0.7349 / 0.2194 / 0.0457 / 0.2542 / 1.5040 [312/65] | 0.7349 / 0.2215 / 0.0436 / 0.2603 / 1.5017 [315/62] | 0.7349 / 0.2194 / 0.0457 / 0.2578 / 1.5235 [312/65] |
| P | first | 1 | 54 (45) | 0.5000 / 0.4444 / 0.0556 / 0.5285 / 2.9630 [24/3] | 0.4444 / 0.4630 / 0.0926 / 0.4035 / 2.7971 [25/5] | 0.4444 / 0.4630 / 0.0926 / 0.4030 / 2.7966 [25/5] |
| P | first | 1-3 | 162 (111) | 0.4877 / 0.4506 / 0.0617 / 0.3382 / 3.0378 [73/10] | 0.4753 / 0.4568 / 0.0679 / 0.3353 / 2.6531 [74/11] | 0.4691 / 0.4568 / 0.0741 / 0.3186 / 2.8875 [74/12] |
| P | first | 4-6 | 162 (64) | 0.4630 / 0.4630 / 0.0741 / 0.2808 / 2.3855 [75/12] | 0.4691 / 0.4630 / 0.0679 / 0.2800 / 2.3786 [75/11] | 0.4630 / 0.4630 / 0.0741 / 0.2798 / 2.3830 [75/12] |
| P | rev | 1 | 420 (420) | 0.5548 / 0.3595 / 0.0857 / 0.6022 / 3.5841 [151/36] | 0.5143 / 0.3810 / 0.1048 / 0.3706 / 3.9558 [160/44] | 0.5143 / 0.3810 / 0.1048 / 0.3702 / 3.9561 [160/44] |
| P | rev | 1-3 | 1260 (1253) | 0.4897 / 0.4214 / 0.0889 / 0.3838 / 3.3317 [531/112] | 0.4738 / 0.4317 / 0.0944 / 0.2989 / 3.4451 [544/119] | 0.4738 / 0.4317 / 0.0944 / 0.2988 / 3.4443 [544/119] |
| P | rev | 4-6 | 1260 (1192) | 0.4452 / 0.4825 / 0.0722 / 0.2684 / 2.9660 [608/91] | 0.4405 / 0.4873 / 0.0722 / 0.2633 / 2.9790 [614/91] | 0.4405 / 0.4873 / 0.0722 / 0.2630 / 2.9758 [614/91] |
| P | all | 1 | 474 (465) | 0.5485 / 0.3692 / 0.0823 / 0.5938 / 3.5133 [175/39] | 0.5063 / 0.3903 / 0.1034 / 0.3744 / 3.8238 [185/49] | 0.5063 / 0.3903 / 0.1034 / 0.3740 / 3.8240 [185/49] |
| P | all | 1-3 | 1422 (1364) | 0.4895 / 0.4248 / 0.0858 / 0.3786 / 3.2982 [604/122] | 0.4740 / 0.4346 / 0.0914 / 0.3031 / 3.3548 [618/130] | 0.4733 / 0.4346 / 0.0921 / 0.3011 / 3.3808 [618/131] |
| P | all | 4-6 | 1422 (1256) | 0.4473 / 0.4803 / 0.0724 / 0.2699 / 2.8999 [683/103] | 0.4437 / 0.4845 / 0.0717 / 0.2652 / 2.9106 [689/102] | 0.4430 / 0.4845 / 0.0724 / 0.2649 / 2.9083 [689/103] |
| H_nr10 | first | 1 | 54 (35) | 0.7222 / 0.2222 / 0.0556 / 0.6050 / 2.5639 [12/3] | 0.6481 / 0.2222 / 0.1296 / 0.4673 / 2.6046 [12/7] | 0.6296 / 0.2407 / 0.1296 / 0.4632 / 2.6202 [13/7] |
| H_nr10 | first | 1-3 | 162 (66) | 0.7284 / 0.2160 / 0.0556 / 0.3593 / 2.4633 [35/9] | 0.6914 / 0.2284 / 0.0802 / 0.3112 / 2.4849 [37/13] | 0.6914 / 0.2284 / 0.0802 / 0.3102 / 2.4814 [37/13] |
| H_nr10 | first | 4-6 | 162 (21) | 0.6852 / 0.2778 / 0.0370 / 0.2260 / 1.5079 [45/6] | 0.6852 / 0.2778 / 0.0370 / 0.2262 / 1.5120 [45/6] | 0.6852 / 0.2778 / 0.0370 / 0.2262 / 1.5113 [45/6] |
| P_nr10 | first | 1 | 54 (39) | 0.4630 / 0.4444 / 0.0926 / 0.5168 / 3.9308 [24/5] | 0.4259 / 0.4444 / 0.1296 / 0.3361 / 4.1366 [24/7] | 0.4259 / 0.4444 / 0.1296 / 0.3382 / 4.1344 [24/7] |
| P_nr10 | first | 1-3 | 162 (88) | 0.4568 / 0.4568 / 0.0864 / 0.3460 / 4.0995 [74/14] | 0.4383 / 0.4630 / 0.0988 / 0.2939 / 3.9687 [75/16] | 0.4383 / 0.4630 / 0.0988 / 0.2939 / 3.9689 [75/16] |
| P_nr10 | first | 4-6 | 162 (24) | 0.5123 / 0.4321 / 0.0556 / 0.2446 / 3.0418 [70/9] | 0.5123 / 0.4321 / 0.0556 / 0.2445 / 3.0432 [70/9] | 0.5123 / 0.4321 / 0.0556 / 0.2444 / 3.0443 [70/9] |
| H_nr18w | first | 1 | 102 (68) | 0.7745 / 0.1765 / 0.0490 / 0.4247 / 2.3118 [18/5] | 0.6667 / 0.2353 / 0.0980 / 0.3165 / 2.3039 [24/10] | 0.6667 / 0.2353 / 0.0980 / 0.3145 / 2.3196 [24/10] |
| H_nr18w | first | 1-3 | 306 (150) | 0.7386 / 0.2026 / 0.0588 / 0.3198 / 2.4374 [62/18] | 0.7026 / 0.2255 / 0.0719 / 0.2706 / 2.3232 [69/22] | 0.6993 / 0.2255 / 0.0752 / 0.2670 / 2.4181 [69/23] |
| H_nr18w | first | 4-6 | 306 (60) | 0.7745 / 0.1961 / 0.0294 / 0.2359 / 1.4238 [60/9] | 0.7712 / 0.1993 / 0.0294 / 0.2444 / 1.4346 [61/9] | 0.7712 / 0.1993 / 0.0294 / 0.2444 / 1.4346 [61/9] |
| P_nr18w | first | 1 | 102 (76) | 0.5196 / 0.3824 / 0.0980 / 0.5296 / 4.0205 [39/10] | 0.5490 / 0.3333 / 0.1176 / 0.4618 / 4.0924 [34/12] | 0.5294 / 0.3529 / 0.1176 / 0.4418 / 4.0989 [36/12] |
| P_nr18w | first | 1-3 | 306 (187) | 0.4837 / 0.4379 / 0.0784 / 0.3648 / 3.4321 [134/24] | 0.4967 / 0.4183 / 0.0850 / 0.3498 / 3.4786 [128/26] | 0.4837 / 0.4314 / 0.0850 / 0.3274 / 3.4872 [132/26] |
| P_nr18w | first | 4-6 | 306 (66) | 0.4510 / 0.4837 / 0.0654 / 0.2921 / 3.3867 [148/20] | 0.4477 / 0.4869 / 0.0654 / 0.2877 / 3.3801 [149/20] | 0.4477 / 0.4869 / 0.0654 / 0.2877 / 3.3798 [149/20] |
| H_stairs80 | first | 1 | 474 (473) | 0.7722 / 0.2236 / 0.0042 / 0.5506 / 1.3536 [106/2] | 0.7996 / 0.1835 / 0.0169 / 0.2630 / 0.9845 [87/8] | 0.7996 / 0.1835 / 0.0169 / 0.2670 / 1.0082 [87/8] |
| H_stairs80 | first | 1-3 | 1422 (1413) | 0.7433 / 0.2461 / 0.0105 / 0.3363 / 1.0509 [350/15] | 0.7736 / 0.2124 / 0.0141 / 0.2228 / 0.8777 [302/20] | 0.7722 / 0.2138 / 0.0141 / 0.2235 / 0.8932 [304/20] |
| H_stairs80 | first | 4-6 | 1422 (1345) | 0.7504 / 0.2412 / 0.0084 / 0.1949 / 0.6813 [343/12] | 0.7546 / 0.2363 / 0.0091 / 0.1958 / 0.6814 [336/13] | 0.7539 / 0.2370 / 0.0091 / 0.1956 / 0.6818 [337/13] |
| P_stairs80 | first | 1 | 474 (472) | 0.5865 / 0.3924 / 0.0211 / 0.5658 / 2.2217 [186/10] | 0.5886 / 0.3713 / 0.0401 / 0.3163 / 1.9202 [176/19] | 0.5865 / 0.3734 / 0.0401 / 0.3124 / 1.9353 [177/19] |
| P_stairs80 | first | 1-3 | 1422 (1408) | 0.5204 / 0.4578 / 0.0218 / 0.3643 / 1.9054 [651/31] | 0.5323 / 0.4374 / 0.0302 / 0.2629 / 1.7651 [622/43] | 0.5309 / 0.4388 / 0.0302 / 0.2622 / 1.7738 [624/43] |
| P_stairs80 | first | 4-6 | 1422 (1337) | 0.4655 / 0.5155 / 0.0190 / 0.2385 / 1.5811 [733/27] | 0.4662 / 0.5134 / 0.0204 / 0.2391 / 1.5645 [730/29] | 0.4677 / 0.5120 / 0.0204 / 0.2387 / 1.5634 [728/29] |
