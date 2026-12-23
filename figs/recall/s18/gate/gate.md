# v5.18 FactoryDES-1: numerical gate

**Gate failed: items 2, 3, 4.** FactoryDES-1 ends here; no evaluation response is generated and nothing is adjusted and rerun. This testbed does not contain the intended contrast; no verdict on calibration.

| item | requirement | holds |
| --- | --- | --- |
| 1 | revenue falls by at least one pooled SD of a single response (dollars) | yes |
| 2 | structural part D^2 > 0 and >= 4 max(0, E^2) | no |
| 3 | structural part D^2 >= operating variance / 4 | no |
| 4 | systematic difference at 2 or more of 15, 20, 25 min | no |

## Every inequality (holds if value >= limit; item 2 also needs its value D^2 > 0 strictly)

| item | where | value | limit | holds | value - limit (no role) | its standard error (no role) | ratio (no role) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | coarse, 15 to 20 min | 44,300 | 8,183 | yes | 36,118 | 2,294 | 15.7 |
| 1 | coarse, 20 to 25 min | 27,621 | 7,381 | yes | 20,241 | 2,068 | 9.8 |
| 1 | fine, 15 to 20 min | 43,162 | 7,707 | yes | 35,456 | 2,254 | 15.7 |
| 1 | fine, 20 to 25 min | 27,312 | 7,127 | yes | 20,185 | 1,987 | 10.2 |
| 2 | 5-30 min | 0.006744 | 0.003889 | yes | 0.002855 | 0.002959 | 1.0 |
| 2 | 15-30 min | 0.0002727 | 0.002085 | no | -0.001813 | 0.0003712 | -4.9 |
| 3 | 5-30 min | 0.006744 | 0.0009706 | yes | 0.005773 | 0.002633 | 2.2 |
| 3 | 15-30 min | 0.0002727 | 0.001248 | no | -0.0009751 | 0.0001366 | -7.1 |
| 4 | 15 min | 0.0003153 | 0.002247 | no | -0.001932 | 0.0009258 | -2.1 |
| 4 | 20 min | 1.611e-05 | 0.001632 | no | -0.001616 | 0.0005994 | -2.7 |
| 4 | 25 min | 1.836e-06 | 0.001813 | no | -0.001811 | 0.0006039 | -3.0 |

Item 1: dollars, SD pooled over the two levels compared. Items 2 to 4: transformed standardised units, squared.

The last three columns have NO ROLE in the decision; a result near a limit counts as it falls. They show the estimates' own noise: standard error of value - limit by a jackknife within levels, because theta is fixed by design: every design of the row's own set (item 1: the two levels compared; items 2 and 3: the levels averaged over; item 4: the level) is left out once, and the results are compared with the mean of their own level; and value - limit divided by it.

## By level, without a role

| theta | designs | mean F - C | structural part | emulator error | operating variance, fine | operating variance, coarse |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 17 | -0.1292 | 0.03808 | 0.002787 | 0.0007267 | 5.622e-05 |
| 10 | 17 | -0.01566 | 0.000529 | 0.0009087 | 0.002735 | 0.002515 |
| 15 | 17 | -0.01853 | 0.000784 | 0.0005618 | 0.004036 | 0.004246 |
| 20 | 17 | -0.00557 | 0.0002679 | 0.000408 | 0.005714 | 0.00584 |
| 25 | 16 | -0.001488 | 6.964e-06 | 0.0004532 | 0.005 | 0.005019 |
| 30 | 16 | -0.0004062 | 2.989e-07 | 0.0006668 | 0.005228 | 0.005266 |

Structural part and emulator error are unbiased estimates of mean squares and can be negative.

| theta | simulator | revenue | SD of a single response | shipments in ten days | lost customers | share of all customers |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | coarse | 277,925 | 92,236 | 1522.5 | 1346.5 | 46.8 % |
| 5 | fine | 262,523 | 83,417 | 1445.0 | 1423.9 | 49.5 % |
| 10 | coarse | 227,517 | 35,180 | 1281.4 | 154.4 | 10.7 % |
| 10 | fine | 225,965 | 35,202 | 1273.6 | 162.2 | 11.3 % |
| 15 | coarse | 161,755 | 8,687 | 937.8 | 20.0 | 2.1 % |
| 15 | fine | 160,209 | 8,143 | 930.1 | 27.5 | 2.9 % |
| 20 | coarse | 117,454 | 7,645 | 715.8 | 0.5 | 0.1 % |
| 20 | fine | 117,047 | 7,244 | 713.8 | 2.3 | 0.3 % |
| 25 | coarse | 89,833 | 7,089 | 572.6 | 0.1 | 0.0 % |
| 25 | fine | 89,735 | 7,000 | 572.2 | 0.4 | 0.1 % |
| 30 | coarse | 70,717 | 6,954 | 479.4 | 0.0 | 0.0 % |
| 30 | fine | 70,692 | 6,930 | 479.3 | 0.0 | 0.0 % |

| theta | simulator | in service: assembler | cleaners | inspectors | blocked: assembler | cleaners |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | coarse | 67.2 % | 82.5 % | 69.8 % | 28.6 % | 5.5 % |
| 5 | fine | 63.7 % | 78.4 % | 65.7 % | 33.9 % | 11.1 % |
| 10 | coarse | 53.7 % | 60.9 % | 52.1 % | 22.7 % | 9.2 % |
| 10 | fine | 53.3 % | 60.4 % | 51.8 % | 24.1 % | 10.0 % |
| 15 | coarse | 41.4 % | 60.1 % | 44.3 % | 20.9 % | 4.6 % |
| 15 | fine | 41.1 % | 59.4 % | 43.9 % | 23.4 % | 6.4 % |
| 20 | coarse | 30.5 % | 35.6 % | 38.2 % | 5.4 % | 2.4 % |
| 20 | fine | 30.4 % | 35.4 % | 38.0 % | 7.6 % | 4.0 % |
| 25 | coarse | 25.8 % | 35.6 % | 32.4 % | 6.2 % | 1.7 % |
| 25 | fine | 25.7 % | 35.5 % | 32.4 % | 8.0 % | 3.0 % |
| 30 | coarse | 21.4 % | 28.1 % | 24.5 % | 3.5 % | 0.9 % |
| 30 | fine | 21.4 % | 28.1 % | 24.5 % | 4.3 % | 1.4 % |

Shares of the installed machine time; in service includes repairs (coarse: the downtime allowance).

## What it rests on

- seeds: training runs 3500, network 3501, gate runs 3502
- commit: bceed15fe198ff20b3bfb0fdf18c233cb8f9e5a6
- versions: python 3.11.18, numpy 2.4.6, torch 2.15.0
- specification: docs/notes/v518_spec.md, sha256 dca97aacf9f2
- emulator: emulator.npz, sha256 6e28c003b7ee, weights of epoch 71 of 101, validation MSE 0.001919
- response: sign(Y) log(1 + |Y| / c), c = 154,360 dollars, minus 0.7193, divided by 0.2623
- sigma^2 for stage 2 (coarse gate runs only, frozen before the fine runs): 0.00477, sigma 0.06906
- runs: 6,000 gate runs; every one obeys the conservation laws and its revenue is the ledger of its counts
