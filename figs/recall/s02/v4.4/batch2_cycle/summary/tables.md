# v4.4 screen summary

Seeds: [1020, 1021, 1022].

Jobs check: figs\recall\s02\v4.4\batch2_cycle\jobs.txt (8 jobs) x 3 seeds = 24 JSONs expected; all present.

MAE = mean theta error per seed, then mean over seeds [95% t interval of the per-seed MAEs: between seeds, not paired].  Differences (paired) per seed, then mean [t interval of the per-seed differences] and Holm-adjusted p.  Holm families over the variants: (condition, split) for distance - flat and for all - flat; (condition, source, split) for variant - reference; m = family size; a test whose per-seed values are all exactly 0 leaves its family (zero); tests with bit-identical per-query inputs count once (identical to X: X's adjusted p).  A source that does not fire keeps the local estimate.  local = flat.


## H_cyc

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
Cycle: super-cycle of 20 segments; short_late / long_late = short- / long-lag revisits in the super-cycles after the first (seg >= 20); short - long table below.


### H_cyc: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9571 | 0.0463 [-0.0287, 0.1212] | 0.0637 [-0.0064, 0.1337] | 0.1015 [-0.0033, 0.2063] | -0.0552 [-0.0866, -0.0238] | 0.0170 | -0.0378 [-0.0766, 0.0009] | 0.0523 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9571 | 0.0463 [-0.0287, 0.1212] | 0.0637 [-0.0064, 0.1337] | 0.1015 [-0.0033, 0.2063] | -0.0552 [-0.0866, -0.0238] | 0.0170 (identical to 4/floor) | -0.0378 [-0.0766, 0.0009] | 0.0523 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7037 | 0.0872 [-0.0535, 0.2279] | 0.0858 [-0.0342, 0.2057] | 0.1055 [-0.0317, 0.2427] | -0.0183 [-0.0415, 0.0048] | 0.0764 | -0.0198 [-0.0495, 0.0100] | 0.1039 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7037 | 0.0872 [-0.0535, 0.2279] | 0.0858 [-0.0342, 0.2057] | 0.1055 [-0.0317, 0.2427] | -0.0183 [-0.0415, 0.0048] | 0.0764 (identical to 4/floor) | -0.0198 [-0.0495, 0.0100] | 0.1039 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9897 | 0.0410 [-0.0255, 0.1075] | 0.0608 [-0.0028, 0.1245] | 0.1010 [0.0003, 0.2017] | -0.0600 [-0.0950, -0.0249] | 0.0180 | -0.0402 [-0.0807, 0.0004] | 0.0508 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9897 | 0.0410 [-0.0255, 0.1075] | 0.0608 [-0.0028, 0.1245] | 0.1010 [0.0003, 0.2017] | -0.0600 [-0.0950, -0.0249] | 0.0180 (identical to 4/floor) | -0.0402 [-0.0807, 0.0004] | 0.0508 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split rev): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split short

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 720 | 0.9889 | 0.0349 [-0.0134, 0.0833] | 0.0538 [0.0068, 0.1008] | 0.0875 [0.0074, 0.1676] | -0.0526 [-0.0883, -0.0168] | 0.0241 | -0.0337 [-0.0752, 0.0079] | 0.0734 | (reference) | | | |
| cov-len:4/floor | 720 | 0.9889 | 0.0349 [-0.0134, 0.0833] | 0.0538 [0.0068, 0.1008] | 0.0875 [0.0074, 0.1676] | -0.0526 [-0.0883, -0.0168] | 0.0241 (identical to 4/floor) | -0.0337 [-0.0752, 0.0079] | 0.0734 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split long

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9907 | 0.0491 [-0.0417, 0.1399] | 0.0701 [-0.0158, 0.1560] | 0.1189 [-0.0135, 0.2514] | -0.0698 [-0.1117, -0.0279] | 0.0189 | -0.0488 [-0.0956, -0.0020] | 0.0462 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9907 | 0.0491 [-0.0417, 0.1399] | 0.0701 [-0.0158, 0.1560] | 0.1189 [-0.0135, 0.2514] | -0.0698 [-0.1117, -0.0279] | 0.0189 (identical to 4/floor) | -0.0488 [-0.0956, -0.0020] | 0.0462 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9747 | 0.0632 [-0.0329, 0.1593] | 0.1010 [0.0235, 0.1785] | 0.1665 [0.0475, 0.2855] | -0.1033 [-0.1364, -0.0703] | 0.0055 | -0.0655 [-0.1172, -0.0139] | 0.0320 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9747 | 0.0632 [-0.0329, 0.1593] | 0.1010 [0.0235, 0.1785] | 0.1665 [0.0475, 0.2855] | -0.1033 [-0.1364, -0.0703] | 0.0055 (identical to 4/floor) | -0.0655 [-0.1172, -0.0139] | 0.0320 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9599 | 0.0406 [-0.0281, 0.1093] | 0.0519 [-0.0210, 0.1248] | 0.0855 [-0.0376, 0.2085] | -0.0449 [-0.1006, 0.0108] | 0.0741 | -0.0336 [-0.0876, 0.0204] | 0.1157 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9599 | 0.0406 [-0.0281, 0.1093] | 0.0519 [-0.0210, 0.1248] | 0.0855 [-0.0376, 0.2085] | -0.0449 [-0.1006, 0.0108] | 0.0741 (identical to 4/floor) | -0.0336 [-0.0876, 0.0204] | 0.1157 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9367 | 0.0350 [-0.0269, 0.0969] | 0.0381 [-0.0228, 0.0991] | 0.0525 [-0.0275, 0.1325] | -0.0175 [-0.0360, 0.0010] | 0.0557 | -0.0144 [-0.0334, 0.0047] | 0.0834 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9367 | 0.0350 [-0.0269, 0.0969] | 0.0381 [-0.0228, 0.0991] | 0.0525 [-0.0275, 0.1325] | -0.0175 [-0.0360, 0.0010] | 0.0557 (identical to 4/floor) | -0.0144 [-0.0334, 0.0047] | 0.0834 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split short_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9981 | 0.0274 [0.0025, 0.0523] | 0.0460 [0.0161, 0.0760] | 0.0772 [0.0099, 0.1445] | -0.0497 [-0.0957, -0.0038] | 0.0431 | -0.0312 [-0.0734, 0.0111] | 0.0866 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9981 | 0.0274 [0.0025, 0.0523] | 0.0460 [0.0161, 0.0760] | 0.0772 [0.0099, 0.1445] | -0.0497 [-0.0957, -0.0038] | 0.0431 (identical to 4/floor) | -0.0312 [-0.0734, 0.0111] | 0.0866 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: split long_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9907 | 0.0491 [-0.0417, 0.1399] | 0.0701 [-0.0158, 0.1560] | 0.1189 [-0.0135, 0.2514] | -0.0698 [-0.1117, -0.0279] | 0.0189 | -0.0488 [-0.0956, -0.0020] | 0.0462 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9907 | 0.0491 [-0.0417, 0.1399] | 0.0701 [-0.0158, 0.1560] | 0.1189 [-0.0135, 0.2514] | -0.0698 [-0.1117, -0.0279] | 0.0189 (identical to 4/floor) | -0.0488 [-0.0956, -0.0020] | 0.0462 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cyc: short-lag - long-lag revisits (per seed MAE short - MAE long, then mean [t interval], Holm over the variants within source and restriction)

| variant | restriction | short queries | long queries | distance | p Holm | all | p Holm | flat | p Holm |
|---|---|---|---|---|---|---|---|---|---|
| 4/floor | all super-cycles | 720 | 540 | -0.0142 [-0.0570, 0.0286] | 0.2899 | -0.0163 [-0.0552, 0.0226] | 0.2135 | -0.0315 [-0.0971, 0.0342] | 0.1752 |
| cov-len:4/floor | all super-cycles | 720 | 540 | -0.0142 [-0.0570, 0.0286] | 0.2899 (identical to 4/floor) | -0.0163 [-0.0552, 0.0226] | 0.2135 (identical to 4/floor) | -0.0315 [-0.0971, 0.0342] | 0.1752 (identical to 4/floor) |
| 4/floor | after the first (seg >= 20) | 540 | 540 | -0.0217 [-0.0894, 0.0460] | 0.3020 | -0.0241 [-0.0835, 0.0353] | 0.2231 | -0.0418 [-0.1401, 0.0566] | 0.2091 |
| cov-len:4/floor | after the first (seg >= 20) | 540 | 540 | -0.0217 [-0.0894, 0.0460] | 0.3020 (identical to 4/floor) | -0.0241 [-0.0835, 0.0353] | 0.2231 (identical to 4/floor) | -0.0418 [-0.1401, 0.0566] | 0.2091 (identical to 4/floor) |

Holm families: all super-cycles, distance: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, all: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, flat: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), distance: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), all: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), flat: m = 1; cov-len:4/floor identical to 4/floor.

### H_cyc: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 114 | 0.7037 [0.6577, 0.7497] | 0.0525 [-0.0203, 0.1252] | 0.0785 [-0.0020, 0.1590] | -0.0260 [-0.0588, 0.0068] | 0.3329 [0.2503, 0.4155] |
| cov-len:4/floor | 162 | 114 | 0.7037 [0.6577, 0.7497] | 0.0525 [-0.0203, 0.1252] | 0.0785 [-0.0020, 0.1590] | -0.0260 [-0.0588, 0.0068] | 0.3329 [0.2503, 0.4155] |

### H_cyc: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.0909; N=10: 0.0000 / 7.7322; N=20: 0.0000 / 8.1494; N=40: 0.0000 / 8.1601; N=all: 0.0000 / 7.8111 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.0909; N=10: 0.0000 / 7.7322; N=20: 0.0000 / 8.1494; N=40: 0.0000 / 8.1601; N=all: 0.0000 / 7.8111 | 0 | 1.0000 (0.0000) | 0.0625 |

## H_cycd2.5

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
Cycle: super-cycle of 20 segments; short_late / long_late = short- / long-lag revisits in the super-cycles after the first (seg >= 20); short - long table below.


### H_cycd2.5: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9480 | 0.0454 [0.0038, 0.0869] | 0.0615 [0.0249, 0.0981] | 0.0987 [0.0280, 0.1694] | -0.0534 [-0.0826, -0.0241] | 0.0159 | -0.0372 [-0.0714, -0.0031] | 0.0425 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9480 | 0.0454 [0.0038, 0.0869] | 0.0615 [0.0249, 0.0981] | 0.0987 [0.0280, 0.1694] | -0.0534 [-0.0826, -0.0241] | 0.0159 (identical to 4/floor) | -0.0372 [-0.0714, -0.0031] | 0.0425 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6420 | 0.0873 [-0.0460, 0.2205] | 0.0890 [-0.0384, 0.2165] | 0.1082 [-0.0390, 0.2554] | -0.0209 [-0.0695, 0.0276] | 0.2051 | -0.0192 [-0.0752, 0.0369] | 0.2789 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6420 | 0.0873 [-0.0460, 0.2205] | 0.0890 [-0.0384, 0.2165] | 0.1082 [-0.0390, 0.2554] | -0.0209 [-0.0695, 0.0276] | 0.2051 (identical to 4/floor) | -0.0192 [-0.0752, 0.0369] | 0.2789 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9873 | 0.0400 [0.0100, 0.0699] | 0.0579 [0.0327, 0.0832] | 0.0975 [0.0358, 0.1592] | -0.0575 [-0.0903, -0.0248] | 0.0170 | -0.0396 [-0.0769, -0.0023] | 0.0448 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9873 | 0.0400 [0.0100, 0.0699] | 0.0579 [0.0327, 0.0832] | 0.0975 [0.0358, 0.1592] | -0.0575 [-0.0903, -0.0248] | 0.0170 (identical to 4/floor) | -0.0396 [-0.0769, -0.0023] | 0.0448 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split rev): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split short

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 720 | 0.9847 | 0.0370 [0.0013, 0.0728] | 0.0546 [0.0339, 0.0753] | 0.0861 [0.0446, 0.1276] | -0.0491 [-0.0595, -0.0386] | 0.0025 | -0.0315 [-0.0550, -0.0079] | 0.0290 | (reference) | | | |
| cov-len:4/floor | 720 | 0.9847 | 0.0370 [0.0013, 0.0728] | 0.0546 [0.0339, 0.0753] | 0.0861 [0.0446, 0.1276] | -0.0491 [-0.0595, -0.0386] | 0.0025 (identical to 4/floor) | -0.0315 [-0.0550, -0.0079] | 0.0290 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split long

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9907 | 0.0439 [0.0201, 0.0676] | 0.0623 [0.0284, 0.0962] | 0.1127 [0.0211, 0.2044] | -0.0689 [-0.1430, 0.0053] | 0.0573 | -0.0504 [-0.1175, 0.0168] | 0.0840 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9907 | 0.0439 [0.0201, 0.0676] | 0.0623 [0.0284, 0.0962] | 0.1127 [0.0211, 0.2044] | -0.0689 [-0.1430, 0.0053] | 0.0573 (identical to 4/floor) | -0.0504 [-0.1175, 0.0168] | 0.0840 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9684 | 0.0624 [0.0144, 0.1104] | 0.0957 [0.0616, 0.1297] | 0.1582 [0.0651, 0.2513] | -0.0958 [-0.1419, -0.0497] | 0.0123 | -0.0625 [-0.1219, -0.0031] | 0.0454 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9684 | 0.0624 [0.0144, 0.1104] | 0.0957 [0.0616, 0.1297] | 0.1582 [0.0651, 0.2513] | -0.0958 [-0.1419, -0.0497] | 0.0123 (identical to 4/floor) | -0.0625 [-0.1219, -0.0031] | 0.0454 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9557 | 0.0405 [-0.0044, 0.0854] | 0.0509 [0.0051, 0.0967] | 0.0842 [0.0103, 0.1581] | -0.0437 [-0.0744, -0.0131] | 0.0255 | -0.0333 [-0.0615, -0.0052] | 0.0365 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9557 | 0.0405 [-0.0044, 0.0854] | 0.0509 [0.0051, 0.0967] | 0.0842 [0.0103, 0.1581] | -0.0437 [-0.0744, -0.0131] | 0.0255 (identical to 4/floor) | -0.0333 [-0.0615, -0.0052] | 0.0365 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9198 | 0.0332 [0.0007, 0.0656] | 0.0378 [0.0042, 0.0714] | 0.0537 [0.0010, 0.1064] | -0.0206 [-0.0424, 0.0013] | 0.0560 | -0.0159 [-0.0360, 0.0042] | 0.0769 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9198 | 0.0332 [0.0007, 0.0656] | 0.0378 [0.0042, 0.0714] | 0.0537 [0.0010, 0.1064] | -0.0206 [-0.0424, 0.0013] | 0.0560 (identical to 4/floor) | -0.0159 [-0.0360, 0.0042] | 0.0769 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split short_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9944 | 0.0299 [0.0229, 0.0369] | 0.0473 [0.0440, 0.0505] | 0.0772 [0.0587, 0.0957] | -0.0473 [-0.0616, -0.0329] | 0.0049 | -0.0299 [-0.0494, -0.0103] | 0.0223 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9944 | 0.0299 [0.0229, 0.0369] | 0.0473 [0.0440, 0.0505] | 0.0772 [0.0587, 0.0957] | -0.0473 [-0.0616, -0.0329] | 0.0049 (identical to 4/floor) | -0.0299 [-0.0494, -0.0103] | 0.0223 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: split long_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9907 | 0.0439 [0.0201, 0.0676] | 0.0623 [0.0284, 0.0962] | 0.1127 [0.0211, 0.2044] | -0.0689 [-0.1430, 0.0053] | 0.0573 | -0.0504 [-0.1175, 0.0168] | 0.0840 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9907 | 0.0439 [0.0201, 0.0676] | 0.0623 [0.0284, 0.0962] | 0.1127 [0.0211, 0.2044] | -0.0689 [-0.1430, 0.0053] | 0.0573 (identical to 4/floor) | -0.0504 [-0.1175, 0.0168] | 0.0840 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_cycd2.5: short-lag - long-lag revisits (per seed MAE short - MAE long, then mean [t interval], Holm over the variants within source and restriction)

| variant | restriction | short queries | long queries | distance | p Holm | all | p Holm | flat | p Holm |
|---|---|---|---|---|---|---|---|---|---|
| 4/floor | all super-cycles | 720 | 540 | -0.0068 [-0.0246, 0.0110] | 0.2399 | -0.0077 [-0.0279, 0.0125] | 0.2425 | -0.0266 [-0.0831, 0.0298] | 0.1793 |
| cov-len:4/floor | all super-cycles | 720 | 540 | -0.0068 [-0.0246, 0.0110] | 0.2399 (identical to 4/floor) | -0.0077 [-0.0279, 0.0125] | 0.2425 (identical to 4/floor) | -0.0266 [-0.0831, 0.0298] | 0.1793 (identical to 4/floor) |
| 4/floor | after the first (seg >= 20) | 540 | 540 | -0.0140 [-0.0308, 0.0029] | 0.0704 | -0.0151 [-0.0516, 0.0215] | 0.2181 | -0.0356 [-0.1240, 0.0529] | 0.2257 |
| cov-len:4/floor | after the first (seg >= 20) | 540 | 540 | -0.0140 [-0.0308, 0.0029] | 0.0704 (identical to 4/floor) | -0.0151 [-0.0516, 0.0215] | 0.2181 (identical to 4/floor) | -0.0356 [-0.1240, 0.0529] | 0.2257 (identical to 4/floor) |

Holm families: all super-cycles, distance: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, all: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, flat: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), distance: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), all: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), flat: m = 1; cov-len:4/floor identical to 4/floor.

### H_cycd2.5: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 104 | 0.6420 [0.5462, 0.7377] | 0.0468 [-0.0282, 0.1219] | 0.0797 [-0.0541, 0.2135] | -0.0329 [-0.1122, 0.0465] | 0.2950 [0.1208, 0.4692] |
| cov-len:4/floor | 162 | 104 | 0.6420 [0.5462, 0.7377] | 0.0468 [-0.0282, 0.1219] | 0.0797 [-0.0541, 0.2135] | -0.0329 [-0.1122, 0.0465] | 0.2950 [0.1208, 0.4692] |

### H_cycd2.5: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.4352; N=10: 0.0000 / 7.9977; N=20: 0.0000 / 8.3820; N=40: 0.0000 / 8.3080; N=all: 0.0000 / 8.0017 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.4352; N=10: 0.0000 / 7.9977; N=20: 0.0000 / 8.3820; N=40: 0.0000 / 8.3080; N=all: 0.0000 / 8.0017 | 0 | 1.0000 (0.0000) | 0.0625 |

## P_cyc

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
Cycle: super-cycle of 20 segments; short_late / long_late = short- / long-lag revisits in the super-cycles after the first (seg >= 20); short - long table below.


### P_cyc: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9627 | 0.0842 [0.0583, 0.1101] | 0.1293 [0.0932, 0.1654] | 0.1794 [0.1077, 0.2510] | -0.0951 [-0.1480, -0.0422] | 0.0163 | -0.0501 [-0.1239, 0.0238] | 0.1002 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9627 | 0.0842 [0.0583, 0.1101] | 0.1293 [0.0932, 0.1654] | 0.1794 [0.1077, 0.2510] | -0.0951 [-0.1480, -0.0422] | 0.0163 (identical to 4/floor) | -0.0501 [-0.1239, 0.0238] | 0.1002 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7407 | 0.1441 [0.0863, 0.2018] | 0.1843 [0.1452, 0.2234] | 0.1765 [0.0967, 0.2563] | -0.0324 [-0.0556, -0.0093] | 0.0265 | 0.0078 [-0.0510, 0.0667] | 0.6248 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7407 | 0.1441 [0.0863, 0.2018] | 0.1843 [0.1452, 0.2234] | 0.1765 [0.0967, 0.2563] | -0.0324 [-0.0556, -0.0093] | 0.0265 (identical to 4/floor) | 0.0078 [-0.0510, 0.0667] | 0.6248 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9913 | 0.0765 [0.0544, 0.0987] | 0.1222 [0.0861, 0.1584] | 0.1797 [0.1040, 0.2555] | -0.1032 [-0.1628, -0.0435] | 0.0176 | -0.0575 [-0.1370, 0.0220] | 0.0896 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9913 | 0.0765 [0.0544, 0.0987] | 0.1222 [0.0861, 0.1584] | 0.1797 [0.1040, 0.2555] | -0.1032 [-0.1628, -0.0435] | 0.0176 (identical to 4/floor) | -0.0575 [-0.1370, 0.0220] | 0.0896 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split rev): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split short

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 720 | 0.9889 | 0.0778 [0.0517, 0.1038] | 0.1251 [0.0745, 0.1756] | 0.1882 [0.1145, 0.2618] | -0.1104 [-0.1671, -0.0537] | 0.0139 | -0.0631 [-0.1540, 0.0277] | 0.0960 | (reference) | | | |
| cov-len:4/floor | 720 | 0.9889 | 0.0778 [0.0517, 0.1038] | 0.1251 [0.0745, 0.1756] | 0.1882 [0.1145, 0.2618] | -0.1104 [-0.1671, -0.0537] | 0.0139 (identical to 4/floor) | -0.0631 [-0.1540, 0.0277] | 0.0960 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split long

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9944 | 0.0749 [0.0575, 0.0923] | 0.1184 [0.0964, 0.1405] | 0.1684 [0.0899, 0.2470] | -0.0935 [-0.1575, -0.0296] | 0.0243 | -0.0500 [-0.1162, 0.0162] | 0.0830 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9944 | 0.0749 [0.0575, 0.0923] | 0.1184 [0.0964, 0.1405] | 0.1684 [0.0899, 0.2470] | -0.0935 [-0.1575, -0.0296] | 0.0243 (identical to 4/floor) | -0.0500 [-0.1162, 0.0162] | 0.0830 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9705 | 0.0926 [0.0684, 0.1167] | 0.1701 [0.1378, 0.2024] | 0.2503 [0.0955, 0.4051] | -0.1577 [-0.3057, -0.0097] | 0.0444 | -0.0802 [-0.2377, 0.0773] | 0.1599 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9705 | 0.0926 [0.0684, 0.1167] | 0.1701 [0.1378, 0.2024] | 0.2503 [0.0955, 0.4051] | -0.1577 [-0.3057, -0.0097] | 0.0444 (identical to 4/floor) | -0.0802 [-0.2377, 0.0773] | 0.1599 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9684 | 0.0809 [0.0515, 0.1103] | 0.1183 [0.0667, 0.1700] | 0.1713 [0.1212, 0.2213] | -0.0904 [-0.1227, -0.0580] | 0.0068 | -0.0529 [-0.1269, 0.0210] | 0.0911 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9684 | 0.0809 [0.0515, 0.1103] | 0.1183 [0.0667, 0.1700] | 0.1713 [0.1212, 0.2213] | -0.0904 [-0.1227, -0.0580] | 0.0068 (identical to 4/floor) | -0.0529 [-0.1269, 0.0210] | 0.0911 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9494 | 0.0792 [0.0515, 0.1069] | 0.0995 [0.0695, 0.1294] | 0.1165 [0.0769, 0.1561] | -0.0373 [-0.0695, -0.0050] | 0.0381 | -0.0171 [-0.0299, -0.0042] | 0.0291 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9494 | 0.0792 [0.0515, 0.1069] | 0.0995 [0.0695, 0.1294] | 0.1165 [0.0769, 0.1561] | -0.0373 [-0.0695, -0.0050] | 0.0381 (identical to 4/floor) | -0.0171 [-0.0299, -0.0042] | 0.0291 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split short_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 1.0000 | 0.0731 [0.0391, 0.1071] | 0.1174 [0.0431, 0.1917] | 0.1816 [0.1199, 0.2432] | -0.1085 [-0.1446, -0.0724] | 0.0059 | -0.0642 [-0.1419, 0.0134] | 0.0707 | (reference) | | | |
| cov-len:4/floor | 540 | 1.0000 | 0.0731 [0.0391, 0.1071] | 0.1174 [0.0431, 0.1917] | 0.1816 [0.1199, 0.2432] | -0.1085 [-0.1446, -0.0724] | 0.0059 (identical to 4/floor) | -0.0642 [-0.1419, 0.0134] | 0.0707 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: split long_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9944 | 0.0749 [0.0575, 0.0923] | 0.1184 [0.0964, 0.1405] | 0.1684 [0.0899, 0.2470] | -0.0935 [-0.1575, -0.0296] | 0.0243 | -0.0500 [-0.1162, 0.0162] | 0.0830 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9944 | 0.0749 [0.0575, 0.0923] | 0.1184 [0.0964, 0.1405] | 0.1684 [0.0899, 0.2470] | -0.0935 [-0.1575, -0.0296] | 0.0243 (identical to 4/floor) | -0.0500 [-0.1162, 0.0162] | 0.0830 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cyc: short-lag - long-lag revisits (per seed MAE short - MAE long, then mean [t interval], Holm over the variants within source and restriction)

| variant | restriction | short queries | long queries | distance | p Holm | all | p Holm | flat | p Holm |
|---|---|---|---|---|---|---|---|---|---|
| 4/floor | all super-cycles | 720 | 540 | 0.0028 [-0.0075, 0.0132] | 0.3571 | 0.0066 [-0.0320, 0.0453] | 0.5385 | 0.0197 [0.0136, 0.0259] | 0.0052 |
| cov-len:4/floor | all super-cycles | 720 | 540 | 0.0028 [-0.0075, 0.0132] | 0.3571 (identical to 4/floor) | 0.0066 [-0.0320, 0.0453] | 0.5385 (identical to 4/floor) | 0.0197 [0.0136, 0.0259] | 0.0052 (identical to 4/floor) |
| 4/floor | after the first (seg >= 20) | 540 | 540 | -0.0018 [-0.0219, 0.0183] | 0.7389 | -0.0011 [-0.0624, 0.0602] | 0.9461 | 0.0132 [-0.0229, 0.0492] | 0.2575 |
| cov-len:4/floor | after the first (seg >= 20) | 540 | 540 | -0.0018 [-0.0219, 0.0183] | 0.7389 (identical to 4/floor) | -0.0011 [-0.0624, 0.0602] | 0.9461 (identical to 4/floor) | 0.0132 [-0.0229, 0.0492] | 0.2575 (identical to 4/floor) |

Holm families: all super-cycles, distance: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, all: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, flat: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), distance: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), all: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), flat: m = 1; cov-len:4/floor identical to 4/floor.

### P_cyc: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 120 | 0.7407 [0.6487, 0.8327] | 0.1216 [0.0656, 0.1776] | 0.1654 [0.0820, 0.2488] | -0.0438 [-0.0751, -0.0125] | 0.3462 [0.2521, 0.4402] |
| cov-len:4/floor | 162 | 120 | 0.7407 [0.6487, 0.8327] | 0.1216 [0.0656, 0.1776] | 0.1654 [0.0820, 0.2488] | -0.0438 [-0.0751, -0.0125] | 0.3462 [0.2521, 0.4402] |

### P_cyc: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.3506; N=10: 0.0000 / 5.7068; N=20: 0.0000 / 5.7785; N=40: 0.0000 / 6.0176; N=all: 0.0000 / 5.7136 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.3506; N=10: 0.0000 / 5.7068; N=20: 0.0000 / 5.7785; N=40: 0.0000 / 6.0176; N=all: 0.0000 / 5.7136 | 0 | - (no full window) | 0.0625 |

## P_cycd2.5

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
Cycle: super-cycle of 20 segments; short_late / long_late = short- / long-lag revisits in the super-cycles after the first (seg >= 20); short - long table below.


### P_cycd2.5: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9543 | 0.0910 [0.0590, 0.1230] | 0.1305 [0.0936, 0.1674] | 0.1857 [0.1777, 0.1937] | -0.0947 [-0.1237, -0.0657] | 0.0050 | -0.0552 [-0.0858, -0.0246] | 0.0162 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9543 | 0.0910 [0.0590, 0.1230] | 0.1305 [0.0936, 0.1674] | 0.1857 [0.1777, 0.1937] | -0.0947 [-0.1237, -0.0657] | 0.0050 (identical to 4/floor) | -0.0552 [-0.0858, -0.0246] | 0.0162 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7099 | 0.1277 [0.0795, 0.1758] | 0.1658 [0.1516, 0.1800] | 0.1707 [0.1002, 0.2412] | -0.0430 [-0.0951, 0.0090] | 0.0706 | -0.0049 [-0.0880, 0.0782] | 0.8237 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7099 | 0.1277 [0.0795, 0.1758] | 0.1658 [0.1516, 0.1800] | 0.1707 [0.1002, 0.2412] | -0.0430 [-0.0951, 0.0090] | 0.0706 (identical to 4/floor) | -0.0049 [-0.0880, 0.0782] | 0.8237 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9857 | 0.0863 [0.0477, 0.1249] | 0.1260 [0.0858, 0.1661] | 0.1876 [0.1705, 0.2047] | -0.1013 [-0.1274, -0.0752] | 0.0036 | -0.0617 [-0.0855, -0.0378] | 0.0080 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9857 | 0.0863 [0.0477, 0.1249] | 0.1260 [0.0858, 0.1661] | 0.1876 [0.1705, 0.2047] | -0.1013 [-0.1274, -0.0752] | 0.0036 (identical to 4/floor) | -0.0617 [-0.0855, -0.0378] | 0.0080 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split rev): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split short

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 720 | 0.9861 | 0.0834 [0.0563, 0.1105] | 0.1256 [0.1026, 0.1486] | 0.1873 [0.1562, 0.2184] | -0.1039 [-0.1585, -0.0493] | 0.0146 | -0.0617 [-0.1049, -0.0185] | 0.0255 | (reference) | | | |
| cov-len:4/floor | 720 | 0.9861 | 0.0834 [0.0563, 0.1105] | 0.1256 [0.1026, 0.1486] | 0.1873 [0.1562, 0.2184] | -0.1039 [-0.1585, -0.0493] | 0.0146 (identical to 4/floor) | -0.0617 [-0.1049, -0.0185] | 0.0255 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split long

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9852 | 0.0901 [0.0360, 0.1442] | 0.1264 [0.0627, 0.1902] | 0.1881 [0.1248, 0.2513] | -0.0979 [-0.1111, -0.0848] | 0.0010 | -0.0616 [-0.0850, -0.0382] | 0.0077 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9852 | 0.0901 [0.0360, 0.1442] | 0.1264 [0.0627, 0.1902] | 0.1881 [0.1248, 0.2513] | -0.0979 [-0.1111, -0.0848] | 0.0010 (identical to 4/floor) | -0.0616 [-0.0850, -0.0382] | 0.0077 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9705 | 0.0986 [0.0700, 0.1271] | 0.1639 [0.1117, 0.2161] | 0.2413 [0.1839, 0.2986] | -0.1427 [-0.2096, -0.0758] | 0.0117 | -0.0774 [-0.1221, -0.0328] | 0.0175 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9705 | 0.0986 [0.0700, 0.1271] | 0.1639 [0.1117, 0.2161] | 0.2413 [0.1839, 0.2986] | -0.1427 [-0.2096, -0.0758] | 0.0117 (identical to 4/floor) | -0.0774 [-0.1221, -0.0328] | 0.0175 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9557 | 0.0888 [0.0555, 0.1221] | 0.1243 [0.0882, 0.1604] | 0.1820 [0.1657, 0.1982] | -0.0932 [-0.1126, -0.0738] | 0.0023 | -0.0577 [-0.0818, -0.0336] | 0.0093 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9557 | 0.0888 [0.0555, 0.1221] | 0.1243 [0.0882, 0.1604] | 0.1820 [0.1657, 0.1982] | -0.0932 [-0.1126, -0.0738] | 0.0023 (identical to 4/floor) | -0.0577 [-0.0818, -0.0336] | 0.0093 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9367 | 0.0857 [0.0502, 0.1212] | 0.1033 [0.0665, 0.1402] | 0.1338 [0.1051, 0.1625] | -0.0481 [-0.0811, -0.0151] | 0.0244 | -0.0305 [-0.0680, 0.0070] | 0.0729 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9367 | 0.0857 [0.0502, 0.1212] | 0.1033 [0.0665, 0.1402] | 0.1338 [0.1051, 0.1625] | -0.0481 [-0.0811, -0.0151] | 0.0244 (identical to 4/floor) | -0.0305 [-0.0680, 0.0070] | 0.0729 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split short_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 1.0000 | 0.0837 [0.0545, 0.1129] | 0.1217 [0.1032, 0.1402] | 0.1816 [0.1580, 0.2052] | -0.0979 [-0.1248, -0.0709] | 0.0041 | -0.0599 [-0.0809, -0.0389] | 0.0066 | (reference) | | | |
| cov-len:4/floor | 540 | 1.0000 | 0.0837 [0.0545, 0.1129] | 0.1217 [0.1032, 0.1402] | 0.1816 [0.1580, 0.2052] | -0.0979 [-0.1248, -0.0709] | 0.0041 (identical to 4/floor) | -0.0599 [-0.0809, -0.0389] | 0.0066 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split short_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: split long_late

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 540 | 0.9852 | 0.0901 [0.0360, 0.1442] | 0.1264 [0.0627, 0.1902] | 0.1881 [0.1248, 0.2513] | -0.0979 [-0.1111, -0.0848] | 0.0010 | -0.0616 [-0.0850, -0.0382] | 0.0077 | (reference) | | | |
| cov-len:4/floor | 540 | 0.9852 | 0.0901 [0.0360, 0.1442] | 0.1264 [0.0627, 0.1902] | 0.1881 [0.1248, 0.2513] | -0.0979 [-0.1111, -0.0848] | 0.0010 (identical to 4/floor) | -0.0616 [-0.0850, -0.0382] | 0.0077 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split long_late): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_cycd2.5: short-lag - long-lag revisits (per seed MAE short - MAE long, then mean [t interval], Holm over the variants within source and restriction)

| variant | restriction | short queries | long queries | distance | p Holm | all | p Holm | flat | p Holm |
|---|---|---|---|---|---|---|---|---|---|
| 4/floor | all super-cycles | 720 | 540 | -0.0067 [-0.0341, 0.0207] | 0.4037 | -0.0009 [-0.0430, 0.0412] | 0.9387 | -0.0008 [-0.0906, 0.0891] | 0.9746 |
| cov-len:4/floor | all super-cycles | 720 | 540 | -0.0067 [-0.0341, 0.0207] | 0.4037 (identical to 4/floor) | -0.0009 [-0.0430, 0.0412] | 0.9387 (identical to 4/floor) | -0.0008 [-0.0906, 0.0891] | 0.9746 (identical to 4/floor) |
| 4/floor | after the first (seg >= 20) | 540 | 540 | -0.0064 [-0.0335, 0.0208] | 0.4178 | -0.0047 [-0.0533, 0.0438] | 0.7160 | -0.0064 [-0.0645, 0.0517] | 0.6803 |
| cov-len:4/floor | after the first (seg >= 20) | 540 | 540 | -0.0064 [-0.0335, 0.0208] | 0.4178 (identical to 4/floor) | -0.0047 [-0.0533, 0.0438] | 0.7160 (identical to 4/floor) | -0.0064 [-0.0645, 0.0517] | 0.6803 (identical to 4/floor) |

Holm families: all super-cycles, distance: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, all: m = 1; cov-len:4/floor identical to 4/floor. all super-cycles, flat: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), distance: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), all: m = 1; cov-len:4/floor identical to 4/floor. after the first (seg >= 20), flat: m = 1; cov-len:4/floor identical to 4/floor.

### P_cycd2.5: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 115 | 0.7099 [0.5357, 0.8840] | 0.1063 [0.0828, 0.1299] | 0.1687 [0.0709, 0.2665] | -0.0624 [-0.1488, 0.0240] | 0.3348 [0.3139, 0.3557] |
| cov-len:4/floor | 162 | 115 | 0.7099 [0.5357, 0.8840] | 0.1063 [0.0828, 0.1299] | 0.1687 [0.0709, 0.2665] | -0.0624 [-0.1488, 0.0240] | 0.3348 [0.3139, 0.3557] |

### P_cycd2.5: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.3481; N=10: 0.0000 / 5.7683; N=20: 0.0000 / 5.8455; N=40: 0.0000 / 6.0472; N=all: 0.0000 / 5.7858 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.3481; N=10: 0.0000 / 5.7683; N=20: 0.0000 / 5.8455; N=40: 0.0000 / 6.0472; N=all: 0.0000 / 5.7858 | 0 | - (no full window) | 0.0625 |
