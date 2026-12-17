# v4.4 screen summary

Seeds: [1020, 1021, 1022].

Jobs check: figs\recall\s02\v4.4\batch2_noncyclic\jobs.txt (20 jobs) x 3 seeds = 60 JSONs expected; all present.

MAE = mean theta error per seed, then mean over seeds [95% t interval of the per-seed MAEs: between seeds, not paired].  Differences (paired) per seed, then mean [t interval of the per-seed differences] and Holm-adjusted p.  Holm families over the variants: (condition, split) for distance - flat and for all - flat; (condition, source, split) for variant - reference; m = family size; a test whose per-seed values are all exactly 0 leaves its family (zero); tests with bit-identical per-query inputs count once (identical to X: X's adjusted p).  A source that does not fire keeps the local estimate.  local = flat.


## H_nr10

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### H_nr10: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.5000 | 0.0986 [-0.0062, 0.2033] | 0.1200 [-0.0049, 0.2450] | 0.1210 [-0.0215, 0.2635] | -0.0224 [-0.0735, 0.0286] | 0.1992 | -0.0010 [-0.0402, 0.0382] | 0.9249 | (reference) | | | |
| cov-len:4/floor | 162 | 0.5000 | 0.0986 [-0.0062, 0.2033] | 0.1200 [-0.0049, 0.2450] | 0.1210 [-0.0215, 0.2635] | -0.0224 [-0.0735, 0.0286] | 0.1992 (identical to 4/floor) | -0.0010 [-0.0402, 0.0382] | 0.9249 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.5000 | 0.0986 [-0.0062, 0.2033] | 0.1200 [-0.0049, 0.2450] | 0.1210 [-0.0215, 0.2635] | -0.0224 [-0.0735, 0.0286] | 0.1992 | -0.0010 [-0.0402, 0.0382] | 0.9249 | (reference) | | | |
| cov-len:4/floor | 162 | 0.5000 | 0.0986 [-0.0062, 0.2033] | 0.1200 [-0.0049, 0.2450] | 0.1210 [-0.0215, 0.2635] | -0.0224 [-0.0735, 0.0286] | 0.1992 (identical to 4/floor) | -0.0010 [-0.0402, 0.0382] | 0.9249 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.6481 | 0.1604 [-0.0847, 0.4055] | 0.1991 [-0.0497, 0.4480] | 0.2137 [-0.0711, 0.4985] | -0.0533 [-0.1823, 0.0756] | 0.2172 | -0.0146 [-0.1185, 0.0894] | 0.6074 | (reference) | | | |
| cov-len:4/floor | 54 | 0.6481 | 0.1604 [-0.0847, 0.4055] | 0.1991 [-0.0497, 0.4480] | 0.2137 [-0.0711, 0.4985] | -0.0533 [-0.1823, 0.0756] | 0.2172 (identical to 4/floor) | -0.0146 [-0.1185, 0.0894] | 0.6074 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.5185 | 0.0786 [0.0045, 0.1526] | 0.1043 [-0.0155, 0.2242] | 0.0977 [-0.0367, 0.2321] | -0.0191 [-0.0833, 0.0451] | 0.3288 | 0.0066 [-0.0103, 0.0236] | 0.2341 | (reference) | | | |
| cov-len:4/floor | 54 | 0.5185 | 0.0786 [0.0045, 0.1526] | 0.1043 [-0.0155, 0.2242] | 0.0977 [-0.0367, 0.2321] | -0.0191 [-0.0833, 0.0451] | 0.3288 (identical to 4/floor) | 0.0066 [-0.0103, 0.0236] | 0.2341 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.3333 | 0.0567 [0.0478, 0.0656] | 0.0566 [0.0479, 0.0654] | 0.0516 [0.0429, 0.0603] | 0.0051 [0.0001, 0.0102] | 0.0491 | 0.0050 [0.0046, 0.0055] | 0.0005 | (reference) | | | |
| cov-len:4/floor | 54 | 0.3333 | 0.0567 [0.0478, 0.0656] | 0.0566 [0.0479, 0.0654] | 0.0516 [0.0429, 0.0603] | 0.0051 [0.0001, 0.0102] | 0.0491 (identical to 4/floor) | 0.0050 [0.0046, 0.0055] | 0.0005 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 65 | 0.8302 | 0.0886 [-0.0065, 0.1837] | 0.1320 [0.0063, 0.2577] | 0.1346 [0.0648, 0.2044] | -0.0460 [-0.0999, 0.0079] | 0.0669 | -0.0026 [-0.0804, 0.0752] | 0.8995 | (reference) | | | |
| cov-len:4/floor | 65 | 0.8302 | 0.0886 [-0.0065, 0.1837] | 0.1320 [0.0063, 0.2577] | 0.1346 [0.0648, 0.2044] | -0.0460 [-0.0999, 0.0079] | 0.0669 (identical to 4/floor) | -0.0026 [-0.0804, 0.0752] | 0.8995 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 97 | 0.2495 | 0.1287 [-0.0915, 0.3489] | 0.1386 [-0.0969, 0.3741] | 0.1320 [-0.0873, 0.3513] | -0.0033 [-0.0325, 0.0259] | 0.6735 | 0.0066 [-0.0330, 0.0462] | 0.5492 | (reference) | | | |
| cov-len:4/floor | 97 | 0.2495 | 0.1287 [-0.0915, 0.3489] | 0.1386 [-0.0969, 0.3741] | 0.1320 [-0.0873, 0.3513] | -0.0033 [-0.0325, 0.0259] | 0.6735 (identical to 4/floor) | 0.0066 [-0.0330, 0.0462] | 0.5492 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split nosim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr10: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 81 | 0.5000 [0.2892, 0.7108] | 0.0818 [0.0313, 0.1324] | 0.1236 [0.0570, 0.1901] | -0.0417 [-0.1373, 0.0538] | 0.4474 [0.1963, 0.6985] |
| cov-len:4/floor | 162 | 81 | 0.5000 [0.2892, 0.7108] | 0.0818 [0.0313, 0.1324] | 0.1236 [0.0570, 0.1901] | -0.0417 [-0.1373, 0.0538] | 0.4474 [0.1963, 0.6985] |

### H_nr10: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.9506; N=10: 0.0000 / 8.1863; N=20: 0.0000 / 8.0081; N=40: 0.0000 / 7.6755; N=all: 0.0000 / 7.8452 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.9506; N=10: 0.0000 / 8.1863; N=20: 0.0000 / 8.0081; N=40: 0.0000 / 7.6755; N=all: 0.0000 / 7.8452 | 0 | 1.0000 (0.0000) | 0.0625 |

## H_nr18w

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### H_nr18w: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 0.5098 | 0.0936 [-0.0240, 0.2113] | 0.1128 [0.0127, 0.2130] | 0.1425 [-0.0296, 0.3146] | -0.0489 [-0.1048, 0.0071] | 0.0640 | -0.0297 [-0.1016, 0.0423] | 0.2183 | (reference) | | | |
| cov-len:4/floor | 306 | 0.5098 | 0.0936 [-0.0240, 0.2113] | 0.1128 [0.0127, 0.2130] | 0.1425 [-0.0296, 0.3146] | -0.0489 [-0.1048, 0.0071] | 0.0640 (identical to 4/floor) | -0.0297 [-0.1016, 0.0423] | 0.2183 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 0.5098 | 0.0936 [-0.0240, 0.2113] | 0.1128 [0.0127, 0.2130] | 0.1425 [-0.0296, 0.3146] | -0.0489 [-0.1048, 0.0071] | 0.0640 | -0.0297 [-0.1016, 0.0423] | 0.2183 | (reference) | | | |
| cov-len:4/floor | 306 | 0.5098 | 0.0936 [-0.0240, 0.2113] | 0.1128 [0.0127, 0.2130] | 0.1425 [-0.0296, 0.3146] | -0.0489 [-0.1048, 0.0071] | 0.0640 (identical to 4/floor) | -0.0297 [-0.1016, 0.0423] | 0.2183 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.6569 | 0.1504 [-0.0579, 0.3586] | 0.1985 [0.0050, 0.3920] | 0.2499 [0.0048, 0.4949] | -0.0995 [-0.1522, -0.0469] | 0.0148 | -0.0513 [-0.1047, 0.0020] | 0.0537 | (reference) | | | |
| cov-len:4/floor | 102 | 0.6569 | 0.1504 [-0.0579, 0.3586] | 0.1985 [0.0050, 0.3920] | 0.2499 [0.0048, 0.4949] | -0.0995 [-0.1522, -0.0469] | 0.0148 (identical to 4/floor) | -0.0513 [-0.1047, 0.0020] | 0.0537 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.5196 | 0.0890 [-0.0881, 0.2661] | 0.0988 [-0.0519, 0.2496] | 0.1334 [-0.1670, 0.4337] | -0.0444 [-0.1688, 0.0800] | 0.2646 | -0.0345 [-0.1842, 0.1151] | 0.4254 | (reference) | | | |
| cov-len:4/floor | 102 | 0.5196 | 0.0890 [-0.0881, 0.2661] | 0.0988 [-0.0519, 0.2496] | 0.1334 [-0.1670, 0.4337] | -0.0444 [-0.1688, 0.0800] | 0.2646 (identical to 4/floor) | -0.0345 [-0.1842, 0.1151] | 0.4254 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.3529 | 0.0416 [-0.0152, 0.0983] | 0.0412 [-0.0203, 0.1026] | 0.0443 [-0.0071, 0.0956] | -0.0027 [-0.0103, 0.0049] | 0.2680 | -0.0031 [-0.0166, 0.0104] | 0.4258 | (reference) | | | |
| cov-len:4/floor | 102 | 0.3529 | 0.0416 [-0.0152, 0.0983] | 0.0412 [-0.0203, 0.1026] | 0.0443 [-0.0071, 0.0956] | -0.0027 [-0.0103, 0.0049] | 0.2680 (identical to 4/floor) | -0.0031 [-0.0166, 0.0104] | 0.4258 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 158 | 0.8149 | 0.0655 [-0.0175, 0.1486] | 0.0947 [0.0103, 0.1791] | 0.1647 [-0.1163, 0.4458] | -0.0992 [-0.2973, 0.0989] | 0.1641 | -0.0700 [-0.2697, 0.1296] | 0.2703 | (reference) | | | |
| cov-len:4/floor | 158 | 0.8149 | 0.0655 [-0.0175, 0.1486] | 0.0947 [0.0103, 0.1791] | 0.1647 [-0.1163, 0.4458] | -0.0992 [-0.2973, 0.0989] | 0.1641 (identical to 4/floor) | -0.0700 [-0.2697, 0.1296] | 0.2703 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 148 | 0.1875 | 0.1229 [-0.0030, 0.2489] | 0.1330 [0.0289, 0.2370] | 0.1297 [0.0340, 0.2254] | -0.0067 [-0.0441, 0.0306] | 0.5186 | 0.0033 [-0.0227, 0.0293] | 0.6412 | (reference) | | | |
| cov-len:4/floor | 148 | 0.1875 | 0.1229 [-0.0030, 0.2489] | 0.1330 [0.0289, 0.2370] | 0.1297 [0.0340, 0.2254] | -0.0067 [-0.0441, 0.0306] | 0.5186 (identical to 4/floor) | 0.0033 [-0.0227, 0.0293] | 0.6412 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split nosim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_nr18w: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 156 | 0.5098 [0.3637, 0.6559] | 0.1040 [-0.1264, 0.3344] | 0.2040 [-0.1677, 0.5758] | -0.1000 [-0.2426, 0.0425] | 0.4164 [0.2376, 0.5952] |
| cov-len:4/floor | 306 | 156 | 0.5098 [0.3637, 0.6559] | 0.1040 [-0.1264, 0.3344] | 0.2040 [-0.1677, 0.5758] | -0.1000 [-0.2426, 0.0425] | 0.4164 [0.2376, 0.5952] |

### H_nr18w: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.3156; N=10: 0.0000 / 7.6892; N=20: 0.0000 / 7.8583; N=40: 0.0000 / 7.2891; N=all: 0.0000 / 7.5209 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.3156; N=10: 0.0000 / 7.6892; N=20: 0.0000 / 7.8583; N=40: 0.0000 / 7.2891; N=all: 0.0000 / 7.5209 | 0 | 1.0000 (0.0000) | 0.0625 |

## H_ramp80

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### H_ramp80: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 | -0.0445 [-0.0578, -0.0312] | 0.0048 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 (identical to 4/floor) | -0.0445 [-0.0578, -0.0312] | 0.0048 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 | -0.0445 [-0.0578, -0.0312] | 0.0048 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 (identical to 4/floor) | -0.0445 [-0.0578, -0.0312] | 0.0048 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9979 | 0.0388 [0.0343, 0.0434] | 0.0787 [0.0650, 0.0924] | 0.1474 [0.1254, 0.1694] | -0.1086 [-0.1280, -0.0891] | 0.0017 | -0.0686 [-0.1023, -0.0350] | 0.0128 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9979 | 0.0388 [0.0343, 0.0434] | 0.0787 [0.0650, 0.0924] | 0.1474 [0.1254, 0.1694] | -0.1086 [-0.1280, -0.0891] | 0.0017 (identical to 4/floor) | -0.0686 [-0.1023, -0.0350] | 0.0128 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9979 | 0.0228 [0.0195, 0.0261] | 0.0365 [0.0320, 0.0411] | 0.0780 [0.0554, 0.1006] | -0.0552 [-0.0778, -0.0326] | 0.0089 | -0.0414 [-0.0598, -0.0231] | 0.0104 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9979 | 0.0228 [0.0195, 0.0261] | 0.0365 [0.0320, 0.0411] | 0.0780 [0.0554, 0.1006] | -0.0552 [-0.0778, -0.0326] | 0.0089 (identical to 4/floor) | -0.0414 [-0.0598, -0.0231] | 0.0104 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9916 | 0.0187 [0.0161, 0.0213] | 0.0236 [0.0168, 0.0304] | 0.0470 [0.0350, 0.0589] | -0.0283 [-0.0378, -0.0187] | 0.0062 | -0.0234 [-0.0287, -0.0181] | 0.0028 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9916 | 0.0187 [0.0161, 0.0213] | 0.0236 [0.0168, 0.0304] | 0.0470 [0.0350, 0.0589] | -0.0283 [-0.0378, -0.0187] | 0.0062 (identical to 4/floor) | -0.0234 [-0.0287, -0.0181] | 0.0028 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 | -0.0445 [-0.0578, -0.0312] | 0.0048 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0268 [0.0251, 0.0285] | 0.0463 [0.0384, 0.0542] | 0.0908 [0.0781, 0.1035] | -0.0640 [-0.0769, -0.0511] | 0.0022 (identical to 4/floor) | -0.0445 [-0.0578, -0.0312] | 0.0048 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_ramp80: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1416 | 0.9958 [0.9776, 1.0139] | 0.0262 [0.0222, 0.0303] | 0.0905 [0.0775, 0.1034] | -0.0643 [-0.0771, -0.0514] | 0.1137 [0.0940, 0.1334] |
| cov-len:4/floor | 1422 | 1416 | 0.9958 [0.9776, 1.0139] | 0.0262 [0.0222, 0.0303] | 0.0905 [0.0775, 0.1034] | -0.0643 [-0.0771, -0.0514] | 0.1137 [0.0940, 0.1334] |

### H_ramp80: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 8.0565; N=10: 0.0000 / 8.6054; N=20: 0.0000 / 9.2449; N=40: 0.0000 / 9.1471; N=all: 0.0000 / 8.8672 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 8.0565; N=10: 0.0000 / 8.6054; N=20: 0.0000 / 9.2449; N=40: 0.0000 / 9.1471; N=all: 0.0000 / 8.8672 | 0 | 1.0000 (0.0000) | 0.0625 |

## H_stairs10

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### H_stairs10: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7531 | 0.0845 [0.0158, 0.1532] | 0.1060 [-0.0020, 0.2140] | 0.1142 [-0.0210, 0.2494] | -0.0296 [-0.0969, 0.0376] | 0.1984 | -0.0082 [-0.0396, 0.0233] | 0.3798 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7531 | 0.0845 [0.0158, 0.1532] | 0.1060 [-0.0020, 0.2140] | 0.1142 [-0.0210, 0.2494] | -0.0296 [-0.0969, 0.0376] | 0.1984 (identical to 4/floor) | -0.0082 [-0.0396, 0.0233] | 0.3798 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7531 | 0.0845 [0.0158, 0.1532] | 0.1060 [-0.0020, 0.2140] | 0.1142 [-0.0210, 0.2494] | -0.0296 [-0.0969, 0.0376] | 0.1984 | -0.0082 [-0.0396, 0.0233] | 0.3798 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7531 | 0.0845 [0.0158, 0.1532] | 0.1060 [-0.0020, 0.2140] | 0.1142 [-0.0210, 0.2494] | -0.0296 [-0.0969, 0.0376] | 0.1984 (identical to 4/floor) | -0.0082 [-0.0396, 0.0233] | 0.3798 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.9444 | 0.1278 [0.0241, 0.2315] | 0.1738 [-0.0056, 0.3532] | 0.1921 [-0.0425, 0.4267] | -0.0643 [-0.1970, 0.0684] | 0.1726 | -0.0183 [-0.0876, 0.0511] | 0.3744 | (reference) | | | |
| cov-len:4/floor | 54 | 0.9444 | 0.1278 [0.0241, 0.2315] | 0.1738 [-0.0056, 0.3532] | 0.1921 [-0.0425, 0.4267] | -0.0643 [-0.1970, 0.0684] | 0.1726 (identical to 4/floor) | -0.0183 [-0.0876, 0.0511] | 0.3744 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.6852 | 0.0788 [0.0257, 0.1318] | 0.0950 [-0.0025, 0.1926] | 0.0987 [-0.0407, 0.2381] | -0.0199 [-0.1063, 0.0665] | 0.4259 | -0.0037 [-0.0460, 0.0386] | 0.7452 | (reference) | | | |
| cov-len:4/floor | 54 | 0.6852 | 0.0788 [0.0257, 0.1318] | 0.0950 [-0.0025, 0.1926] | 0.0987 [-0.0407, 0.2381] | -0.0199 [-0.1063, 0.0665] | 0.4259 (identical to 4/floor) | -0.0037 [-0.0460, 0.0386] | 0.7452 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.6296 | 0.0469 [-0.0028, 0.0967] | 0.0491 [0.0016, 0.0966] | 0.0517 [0.0177, 0.0857] | -0.0048 [-0.0226, 0.0131] | 0.3698 | -0.0026 [-0.0197, 0.0145] | 0.5835 | (reference) | | | |
| cov-len:4/floor | 54 | 0.6296 | 0.0469 [-0.0028, 0.0967] | 0.0491 [0.0016, 0.0966] | 0.0517 [0.0177, 0.0857] | -0.0048 [-0.0226, 0.0131] | 0.3698 (identical to 4/floor) | -0.0026 [-0.0197, 0.0145] | 0.5835 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 126 | 0.7654 | 0.0655 [0.0501, 0.0809] | 0.0789 [0.0620, 0.0957] | 0.0775 [0.0552, 0.0999] | -0.0121 [-0.0236, -0.0005] | 0.0459 | 0.0013 [-0.0177, 0.0204] | 0.7958 | (reference) | | | |
| cov-len:4/floor | 126 | 0.7654 | 0.0655 [0.0501, 0.0809] | 0.0789 [0.0620, 0.0957] | 0.0775 [0.0552, 0.0999] | -0.0121 [-0.0236, -0.0005] | 0.0459 (identical to 4/floor) | 0.0013 [-0.0177, 0.0204] | 0.7958 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 36 | 0.5000 (1/3 seeds) | 0.1449 (1/3 seeds) | 0.1965 (1/3 seeds) | 0.2319 (1/3 seeds) | -0.0871 (1/3 seeds) | - | -0.0354 (1/3 seeds) | - | (reference) | | | |
| cov-len:4/floor | 36 | 0.5000 (1/3 seeds) | 0.1449 (1/3 seeds) | 0.1965 (1/3 seeds) | 0.2319 (1/3 seeds) | -0.0871 (1/3 seeds) | - (identical to 4/floor) | -0.0354 (1/3 seeds) | - (identical to 4/floor) | 0.0000 (1/3 seeds) | zero (left out) | 0.0000 (1/3 seeds) | zero (left out) |

all - ref: cov-len:4/floor 0.0000 (1/3 seeds) (Holm zero (left out))

Holm families (split nosim): distance - flat m = 0; cov-len:4/floor identical to 4/floor. all - flat m = 0; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs10: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 122 | 0.7531 [0.2299, 1.2762] | 0.0659 [0.0559, 0.0760] | 0.1157 [-0.0390, 0.2704] | -0.0497 [-0.1948, 0.0953] | 0.4309 [0.2145, 0.6472] |
| cov-len:4/floor | 162 | 122 | 0.7531 [0.2299, 1.2762] | 0.0659 [0.0559, 0.0760] | 0.1157 [-0.0390, 0.2704] | -0.0497 [-0.1948, 0.0953] | 0.4309 [0.2145, 0.6472] |

### H_stairs10: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 8.3416; N=10: 0.0000 / 8.0784; N=20: 0.0000 / 9.0295; N=40: 0.0000 / 8.9518; N=all: 0.0000 / 8.7659 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 8.3416; N=10: 0.0000 / 8.0784; N=20: 0.0000 / 9.0295; N=40: 0.0000 / 8.9518; N=all: 0.0000 / 8.7659 | 0 | 1.0000 (0.0000) | 0.0625 |

## H_stairs80

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### H_stairs80: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 | -0.0432 [-0.0563, -0.0301] | 0.0049 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 (identical to 4/floor) | -0.0432 [-0.0563, -0.0301] | 0.0049 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 | -0.0432 [-0.0563, -0.0301] | 0.0049 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 (identical to 4/floor) | -0.0432 [-0.0563, -0.0301] | 0.0049 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9979 | 0.0417 [0.0374, 0.0460] | 0.0819 [0.0661, 0.0977] | 0.1483 [0.1303, 0.1663] | -0.1066 [-0.1218, -0.0914] | 0.0011 | -0.0664 [-0.0981, -0.0347] | 0.0121 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9979 | 0.0417 [0.0374, 0.0460] | 0.0819 [0.0661, 0.0977] | 0.1483 [0.1303, 0.1663] | -0.1066 [-0.1218, -0.0914] | 0.0011 (identical to 4/floor) | -0.0664 [-0.0981, -0.0347] | 0.0121 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9979 | 0.0228 [0.0190, 0.0267] | 0.0370 [0.0337, 0.0402] | 0.0774 [0.0546, 0.1002] | -0.0546 [-0.0794, -0.0297] | 0.0110 | -0.0404 [-0.0619, -0.0189] | 0.0149 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9979 | 0.0228 [0.0190, 0.0267] | 0.0370 [0.0337, 0.0402] | 0.0774 [0.0546, 0.1002] | -0.0546 [-0.0794, -0.0297] | 0.0110 (identical to 4/floor) | -0.0404 [-0.0619, -0.0189] | 0.0149 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9916 | 0.0190 [0.0171, 0.0209] | 0.0241 [0.0185, 0.0297] | 0.0469 [0.0353, 0.0584] | -0.0279 [-0.0382, -0.0175] | 0.0073 | -0.0228 [-0.0288, -0.0168] | 0.0037 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9916 | 0.0190 [0.0171, 0.0209] | 0.0241 [0.0185, 0.0297] | 0.0469 [0.0353, 0.0584] | -0.0279 [-0.0382, -0.0175] | 0.0073 (identical to 4/floor) | -0.0228 [-0.0288, -0.0168] | 0.0037 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 | -0.0432 [-0.0563, -0.0301] | 0.0049 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9958 | 0.0278 [0.0255, 0.0302] | 0.0476 [0.0394, 0.0558] | 0.0908 [0.0793, 0.1024] | -0.0630 [-0.0757, -0.0503] | 0.0022 (identical to 4/floor) | -0.0432 [-0.0563, -0.0301] | 0.0049 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### H_stairs80: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1416 | 0.9958 [0.9819, 1.0096] | 0.0273 [0.0230, 0.0317] | 0.0906 [0.0786, 0.1027] | -0.0633 [-0.0762, -0.0503] | 0.1257 [0.0929, 0.1585] |
| cov-len:4/floor | 1422 | 1416 | 0.9958 [0.9819, 1.0096] | 0.0273 [0.0230, 0.0317] | 0.0906 [0.0786, 0.1027] | -0.0633 [-0.0762, -0.0503] | 0.1257 [0.0929, 0.1585] |

### H_stairs80: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.9979; N=10: 0.0000 / 8.5714; N=20: 0.0000 / 9.2067; N=40: 0.0000 / 9.1136; N=all: 0.0000 / 8.8209 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.9979; N=10: 0.0000 / 8.5714; N=20: 0.0000 / 9.2067; N=40: 0.0000 / 9.1136; N=all: 0.0000 / 8.8209 | 0 | 1.0000 (0.0000) | 0.0625 |

## P_nr10

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### P_nr10: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6049 | 0.1933 [0.0353, 0.3513] | 0.2191 [0.0406, 0.3977] | 0.2180 [0.1268, 0.3093] | -0.0248 [-0.0933, 0.0438] | 0.2605 | 0.0011 [-0.0909, 0.0931] | 0.9637 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6049 | 0.1933 [0.0353, 0.3513] | 0.2191 [0.0406, 0.3977] | 0.2180 [0.1268, 0.3093] | -0.0248 [-0.0933, 0.0438] | 0.2605 (identical to 4/floor) | 0.0011 [-0.0909, 0.0931] | 0.9637 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6049 | 0.1933 [0.0353, 0.3513] | 0.2191 [0.0406, 0.3977] | 0.2180 [0.1268, 0.3093] | -0.0248 [-0.0933, 0.0438] | 0.2605 | 0.0011 [-0.0909, 0.0931] | 0.9637 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6049 | 0.1933 [0.0353, 0.3513] | 0.2191 [0.0406, 0.3977] | 0.2180 [0.1268, 0.3093] | -0.0248 [-0.0933, 0.0438] | 0.2605 (identical to 4/floor) | 0.0011 [-0.0909, 0.0931] | 0.9637 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.7593 | 0.2677 [0.0019, 0.5335] | 0.3146 [0.0584, 0.5708] | 0.3189 [0.1626, 0.4752] | -0.0512 [-0.2029, 0.1005] | 0.2835 | -0.0043 [-0.1384, 0.1298] | 0.9027 | (reference) | | | |
| cov-len:4/floor | 54 | 0.7593 | 0.2677 [0.0019, 0.5335] | 0.3146 [0.0584, 0.5708] | 0.3189 [0.1626, 0.4752] | -0.0512 [-0.2029, 0.1005] | 0.2835 (identical to 4/floor) | -0.0043 [-0.1384, 0.1298] | 0.9027 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.6111 | 0.1813 [0.0436, 0.3190] | 0.1914 [0.0602, 0.3226] | 0.1993 [0.1258, 0.2727] | -0.0179 [-0.0824, 0.0465] | 0.3536 | -0.0079 [-0.0751, 0.0594] | 0.6655 | (reference) | | | |
| cov-len:4/floor | 54 | 0.6111 | 0.1813 [0.0436, 0.3190] | 0.1914 [0.0602, 0.3226] | 0.1993 [0.1258, 0.2727] | -0.0179 [-0.0824, 0.0465] | 0.3536 (identical to 4/floor) | -0.0079 [-0.0751, 0.0594] | 0.6655 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.4444 | 0.1309 [0.0101, 0.2516] | 0.1514 [-0.0293, 0.3321] | 0.1360 [0.0304, 0.2416] | -0.0051 [-0.0419, 0.0317] | 0.6110 | 0.0155 [-0.0685, 0.0994] | 0.5114 | (reference) | | | |
| cov-len:4/floor | 54 | 0.4444 | 0.1309 [0.0101, 0.2516] | 0.1514 [-0.0293, 0.3321] | 0.1360 [0.0304, 0.2416] | -0.0051 [-0.0419, 0.0317] | 0.6110 (identical to 4/floor) | 0.0155 [-0.0685, 0.0994] | 0.5114 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 65 | 0.8707 | 0.1041 [0.0213, 0.1869] | 0.1451 [0.0394, 0.2508] | 0.1775 [0.0758, 0.2791] | -0.0734 [-0.1202, -0.0265] | 0.0213 | -0.0324 [-0.1336, 0.0689] | 0.3028 | (reference) | | | |
| cov-len:4/floor | 65 | 0.8707 | 0.1041 [0.0213, 0.1869] | 0.1451 [0.0394, 0.2508] | 0.1775 [0.0758, 0.2791] | -0.0734 [-0.1202, -0.0265] | 0.0213 (identical to 4/floor) | -0.0324 [-0.1336, 0.0689] | 0.3028 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 97 | 0.4149 | 0.2452 [0.1277, 0.3627] | 0.2630 [0.1269, 0.3991] | 0.2332 [0.1481, 0.3182] | 0.0120 [-0.0564, 0.0804] | 0.5280 | 0.0298 [-0.0356, 0.0953] | 0.1888 | (reference) | | | |
| cov-len:4/floor | 97 | 0.4149 | 0.2452 [0.1277, 0.3627] | 0.2630 [0.1269, 0.3991] | 0.2332 [0.1481, 0.3182] | 0.0120 [-0.0564, 0.0804] | 0.5280 (identical to 4/floor) | 0.0298 [-0.0356, 0.0953] | 0.1888 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split nosim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr10: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 98 | 0.6049 [0.4308, 0.7791] | 0.1461 [-0.0504, 0.3425] | 0.1847 [0.0953, 0.2741] | -0.0386 [-0.1465, 0.0693] | 0.5579 [0.2174, 0.8984] |
| cov-len:4/floor | 162 | 98 | 0.6049 [0.4308, 0.7791] | 0.1461 [-0.0504, 0.3425] | 0.1847 [0.0953, 0.2741] | -0.0386 [-0.1465, 0.0693] | 0.5579 [0.2174, 0.8984] |

### P_nr10: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.6489; N=10: 0.0000 / 5.8307; N=20: 0.0000 / 6.1471; N=40: 0.0000 / 6.3980; N=all: 0.0000 / 5.9687 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.6489; N=10: 0.0000 / 5.8307; N=20: 0.0000 / 6.1471; N=40: 0.0000 / 6.3980; N=all: 0.0000 / 5.9687 | 0 | - (no full window) | 0.0625 |

## P_nr18w

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### P_nr18w: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 0.6176 | 0.1963 [0.1321, 0.2604] | 0.2573 [0.1874, 0.3273] | 0.3054 [0.1872, 0.4235] | -0.1091 [-0.1668, -0.0514] | 0.0148 | -0.0481 [-0.1123, 0.0162] | 0.0846 | (reference) | | | |
| cov-len:4/floor | 306 | 0.6176 | 0.1963 [0.1321, 0.2604] | 0.2573 [0.1874, 0.3273] | 0.3054 [0.1872, 0.4235] | -0.1091 [-0.1668, -0.0514] | 0.0148 (identical to 4/floor) | -0.0481 [-0.1123, 0.0162] | 0.0846 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 0.6176 | 0.1963 [0.1321, 0.2604] | 0.2573 [0.1874, 0.3273] | 0.3054 [0.1872, 0.4235] | -0.1091 [-0.1668, -0.0514] | 0.0148 | -0.0481 [-0.1123, 0.0162] | 0.0846 | (reference) | | | |
| cov-len:4/floor | 306 | 0.6176 | 0.1963 [0.1321, 0.2604] | 0.2573 [0.1874, 0.3273] | 0.3054 [0.1872, 0.4235] | -0.1091 [-0.1668, -0.0514] | 0.0148 (identical to 4/floor) | -0.0481 [-0.1123, 0.0162] | 0.0846 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.7745 | 0.2118 [0.0717, 0.3518] | 0.3304 [0.2226, 0.4382] | 0.4044 [0.2494, 0.5594] | -0.1927 [-0.2155, -0.1699] | 0.0008 | -0.0741 [-0.1218, -0.0264] | 0.0217 | (reference) | | | |
| cov-len:4/floor | 102 | 0.7745 | 0.2118 [0.0717, 0.3518] | 0.3304 [0.2226, 0.4382] | 0.4044 [0.2494, 0.5594] | -0.1927 [-0.2155, -0.1699] | 0.0008 (identical to 4/floor) | -0.0741 [-0.1218, -0.0264] | 0.0217 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.6078 | 0.1907 [0.1163, 0.2651] | 0.2463 [0.1627, 0.3300] | 0.2873 [0.1710, 0.4035] | -0.0966 [-0.1781, -0.0150] | 0.0364 | -0.0409 [-0.1414, 0.0596] | 0.2218 | (reference) | | | |
| cov-len:4/floor | 102 | 0.6078 | 0.1907 [0.1163, 0.2651] | 0.2463 [0.1627, 0.3300] | 0.2873 [0.1710, 0.4035] | -0.0966 [-0.1781, -0.0150] | 0.0364 (identical to 4/floor) | -0.0409 [-0.1414, 0.0596] | 0.2218 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 102 | 0.4706 | 0.1864 [0.1096, 0.2632] | 0.1952 [0.0910, 0.2995] | 0.2244 [0.1036, 0.3452] | -0.0380 [-0.1115, 0.0354] | 0.1557 | -0.0292 [-0.0741, 0.0158] | 0.1080 | (reference) | | | |
| cov-len:4/floor | 102 | 0.4706 | 0.1864 [0.1096, 0.2632] | 0.1952 [0.0910, 0.2995] | 0.2244 [0.1036, 0.3452] | -0.0380 [-0.1115, 0.0354] | 0.1557 (identical to 4/floor) | -0.0292 [-0.0741, 0.0158] | 0.1080 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 158 | 0.8420 | 0.1215 [0.0607, 0.1822] | 0.1931 [0.0347, 0.3515] | 0.2912 [0.0395, 0.5430] | -0.1697 [-0.3637, 0.0242] | 0.0638 | -0.0981 [-0.3024, 0.1061] | 0.1747 | (reference) | | | |
| cov-len:4/floor | 158 | 0.8420 | 0.1215 [0.0607, 0.1822] | 0.1931 [0.0347, 0.3515] | 0.2912 [0.0395, 0.5430] | -0.1697 [-0.3637, 0.0242] | 0.0638 (identical to 4/floor) | -0.0981 [-0.3024, 0.1061] | 0.1747 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 148 | 0.3636 | 0.2837 [0.1799, 0.3876] | 0.3394 [0.1948, 0.4840] | 0.3413 [0.1903, 0.4923] | -0.0576 [-0.1050, -0.0101] | 0.0349 | -0.0019 [-0.1656, 0.1619] | 0.9653 | (reference) | | | |
| cov-len:4/floor | 148 | 0.3636 | 0.2837 [0.1799, 0.3876] | 0.3394 [0.1948, 0.4840] | 0.3413 [0.1903, 0.4923] | -0.0576 [-0.1050, -0.0101] | 0.0349 (identical to 4/floor) | -0.0019 [-0.1656, 0.1619] | 0.9653 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split nosim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_nr18w: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 306 | 189 | 0.6176 [0.3634, 0.8719] | 0.1350 [0.0743, 0.1957] | 0.3185 [0.1086, 0.5284] | -0.1835 [-0.3386, -0.0284] | 0.5165 [0.3102, 0.7228] |
| cov-len:4/floor | 306 | 189 | 0.6176 [0.3634, 0.8719] | 0.1350 [0.0743, 0.1957] | 0.3185 [0.1086, 0.5284] | -0.1835 [-0.3386, -0.0284] | 0.5165 [0.3102, 0.7228] |

### P_nr18w: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 4.7669; N=10: 0.0000 / 4.9197; N=20: 0.0000 / 5.4995; N=40: 0.0000 / 5.7264; N=all: 0.0000 / 5.2588 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 4.7669; N=10: 0.0000 / 4.9197; N=20: 0.0000 / 5.4995; N=40: 0.0000 / 5.7264; N=all: 0.0000 / 5.2588 | 0 | - (no full window) | 0.0625 |

## P_ramp80

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### P_ramp80: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 | -0.1235 [-0.1864, -0.0605] | 0.0138 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 (identical to 4/floor) | -0.1235 [-0.1864, -0.0605] | 0.0138 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 | -0.1235 [-0.1864, -0.0605] | 0.0138 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 (identical to 4/floor) | -0.1235 [-0.1864, -0.0605] | 0.0138 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0451 [0.0241, 0.0662] | 0.0901 [0.0787, 0.1015] | 0.2574 [0.1896, 0.3251] | -0.2122 [-0.2611, -0.1633] | 0.0029 | -0.1673 [-0.2458, -0.0888] | 0.0117 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0451 [0.0241, 0.0662] | 0.0901 [0.0787, 0.1015] | 0.2574 [0.1896, 0.3251] | -0.2122 [-0.2611, -0.1633] | 0.0029 (identical to 4/floor) | -0.1673 [-0.2458, -0.0888] | 0.0117 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0441 [0.0062, 0.0820] | 0.0582 [0.0409, 0.0756] | 0.1826 [0.0961, 0.2691] | -0.1385 [-0.1872, -0.0898] | 0.0066 | -0.1244 [-0.1940, -0.0547] | 0.0165 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0441 [0.0062, 0.0820] | 0.0582 [0.0409, 0.0756] | 0.1826 [0.0961, 0.2691] | -0.1385 [-0.1872, -0.0898] | 0.0066 (identical to 4/floor) | -0.1244 [-0.1940, -0.0547] | 0.0165 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0515 [0.0001, 0.1029] | 0.0476 [0.0237, 0.0715] | 0.1263 [0.0598, 0.1929] | -0.0748 [-0.0904, -0.0592] | 0.0023 | -0.0787 [-0.1216, -0.0359] | 0.0156 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0515 [0.0001, 0.1029] | 0.0476 [0.0237, 0.0715] | 0.1263 [0.0598, 0.1929] | -0.0748 [-0.0904, -0.0592] | 0.0023 (identical to 4/floor) | -0.0787 [-0.1216, -0.0359] | 0.0156 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 | -0.1235 [-0.1864, -0.0605] | 0.0138 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0469 [0.0102, 0.0837] | 0.0653 [0.0553, 0.0753] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.0034 (identical to 4/floor) | -0.1235 [-0.1864, -0.0605] | 0.0138 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_ramp80: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1422 | 1.0000 [1.0000, 1.0000] | 0.0469 [0.0102, 0.0837] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.1393 [0.1041, 0.1745] |
| cov-len:4/floor | 1422 | 1422 | 1.0000 [1.0000, 1.0000] | 0.0469 [0.0102, 0.0837] | 0.1888 [0.1164, 0.2611] | -0.1418 [-0.1776, -0.1061] | 0.1393 [0.1041, 0.1745] |

### P_ramp80: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.8095; N=10: 0.0000 / 6.2214; N=20: 0.0000 / 6.3544; N=40: 0.0000 / 6.3392; N=all: 0.0000 / 6.1795 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.8095; N=10: 0.0000 / 6.2214; N=20: 0.0000 / 6.3544; N=40: 0.0000 / 6.3392; N=all: 0.0000 / 6.1795 | 0 | - (no full window) | 0.0625 |

## P_stairs10

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### P_stairs10: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7778 | 0.1078 [-0.0620, 0.2777] | 0.1355 [-0.0247, 0.2957] | 0.2060 [0.0535, 0.3585] | -0.0982 [-0.1187, -0.0776] | 0.0024 | -0.0705 [-0.1159, -0.0251] | 0.0217 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7778 | 0.1078 [-0.0620, 0.2777] | 0.1355 [-0.0247, 0.2957] | 0.2060 [0.0535, 0.3585] | -0.0982 [-0.1187, -0.0776] | 0.0024 (identical to 4/floor) | -0.0705 [-0.1159, -0.0251] | 0.0217 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7778 | 0.1078 [-0.0620, 0.2777] | 0.1355 [-0.0247, 0.2957] | 0.2060 [0.0535, 0.3585] | -0.0982 [-0.1187, -0.0776] | 0.0024 | -0.0705 [-0.1159, -0.0251] | 0.0217 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7778 | 0.1078 [-0.0620, 0.2777] | 0.1355 [-0.0247, 0.2957] | 0.2060 [0.0535, 0.3585] | -0.0982 [-0.1187, -0.0776] | 0.0024 (identical to 4/floor) | -0.0705 [-0.1159, -0.0251] | 0.0217 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.9259 | 0.1109 [-0.0134, 0.2353] | 0.1618 [0.0100, 0.3136] | 0.2828 [0.1407, 0.4250] | -0.1719 [-0.2538, -0.0900] | 0.0120 | -0.1211 [-0.2317, -0.0105] | 0.0422 | (reference) | | | |
| cov-len:4/floor | 54 | 0.9259 | 0.1109 [-0.0134, 0.2353] | 0.1618 [0.0100, 0.3136] | 0.2828 [0.1407, 0.4250] | -0.1719 [-0.2538, -0.0900] | 0.0120 (identical to 4/floor) | -0.1211 [-0.2317, -0.0105] | 0.0422 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.7407 | 0.1108 [-0.1377, 0.3594] | 0.1363 [-0.0844, 0.3571] | 0.1946 [0.0023, 0.3870] | -0.0838 [-0.1528, -0.0148] | 0.0347 | -0.0583 [-0.0875, -0.0292] | 0.0132 | (reference) | | | |
| cov-len:4/floor | 54 | 0.7407 | 0.1108 [-0.1377, 0.3594] | 0.1363 [-0.0844, 0.3571] | 0.1946 [0.0023, 0.3870] | -0.0838 [-0.1528, -0.0148] | 0.0347 (identical to 4/floor) | -0.0583 [-0.0875, -0.0292] | 0.0132 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 54 | 0.6667 | 0.1017 [-0.0489, 0.2524] | 0.1083 [-0.0143, 0.2309] | 0.1405 [0.0128, 0.2681] | -0.0387 [-0.0619, -0.0156] | 0.0187 | -0.0322 [-0.0481, -0.0162] | 0.0130 | (reference) | | | |
| cov-len:4/floor | 54 | 0.6667 | 0.1017 [-0.0489, 0.2524] | 0.1083 [-0.0143, 0.2309] | 0.1405 [0.0128, 0.2681] | -0.0387 [-0.0619, -0.0156] | 0.0187 (identical to 4/floor) | -0.0322 [-0.0481, -0.0162] | 0.0130 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 126 | 0.7716 | 0.0875 [0.0034, 0.1717] | 0.1090 [0.0426, 0.1754] | 0.1770 [0.1478, 0.2062] | -0.0894 [-0.1446, -0.0343] | 0.0199 | -0.0680 [-0.1143, -0.0218] | 0.0241 | (reference) | | | |
| cov-len:4/floor | 126 | 0.7716 | 0.0875 [0.0034, 0.1717] | 0.1090 [0.0426, 0.1754] | 0.1770 [0.1478, 0.2062] | -0.0894 [-0.1446, -0.0343] | 0.0199 (identical to 4/floor) | -0.0680 [-0.1143, -0.0218] | 0.0241 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: split nosim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 36 | 0.5278 (1/3 seeds) | 0.2165 (1/3 seeds) | 0.2451 (1/3 seeds) | 0.3202 (1/3 seeds) | -0.1037 (1/3 seeds) | - | -0.0752 (1/3 seeds) | - | (reference) | | | |
| cov-len:4/floor | 36 | 0.5278 (1/3 seeds) | 0.2165 (1/3 seeds) | 0.2451 (1/3 seeds) | 0.3202 (1/3 seeds) | -0.1037 (1/3 seeds) | - (identical to 4/floor) | -0.0752 (1/3 seeds) | - (identical to 4/floor) | 0.0000 (1/3 seeds) | zero (left out) | 0.0000 (1/3 seeds) | zero (left out) |

all - ref: cov-len:4/floor 0.0000 (1/3 seeds) (Holm zero (left out))

Holm families (split nosim): distance - flat m = 0; cov-len:4/floor identical to 4/floor. all - flat m = 0; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs10: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 126 | 0.7778 [0.2032, 1.3523] | 0.0646 [0.0229, 0.1062] | 0.1977 [0.0839, 0.3116] | -0.1332 [-0.2228, -0.0436] | 0.4600 [0.2660, 0.6540] |
| cov-len:4/floor | 162 | 126 | 0.7778 [0.2032, 1.3523] | 0.0646 [0.0229, 0.1062] | 0.1977 [0.0839, 0.3116] | -0.1332 [-0.2228, -0.0436] | 0.4600 [0.2660, 0.6540] |

### P_stairs10: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.8266; N=10: 0.0000 / 6.3154; N=20: 0.0000 / 6.4214; N=40: 0.0000 / 6.1816; N=all: 0.0000 / 6.0571 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.8266; N=10: 0.0000 / 6.3154; N=20: 0.0000 / 6.4214; N=40: 0.0000 / 6.1816; N=all: 0.0000 / 6.0571 | 0 | - (no full window) | 0.0625 |

## P_stairs80

Variants: 4/floor, cov-len:4/floor; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor.
No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= 0.45) and nosim (dtrue_all > 0.45) below.


### P_stairs80: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 | -0.1220 [-0.1878, -0.0562] | 0.0154 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 (identical to 4/floor) | -0.1220 [-0.1878, -0.0562] | 0.0154 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split all): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 | -0.1220 [-0.1878, -0.0562] | 0.0154 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 (identical to 4/floor) | -0.1220 [-0.1878, -0.0562] | 0.0154 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split first): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0445 [0.0306, 0.0584] | 0.0934 [0.0829, 0.1039] | 0.2590 [0.1848, 0.3333] | -0.2145 [-0.2778, -0.1512] | 0.0047 | -0.1656 [-0.2497, -0.0816] | 0.0136 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0445 [0.0306, 0.0584] | 0.0934 [0.0829, 0.1039] | 0.2590 [0.1848, 0.3333] | -0.2145 [-0.2778, -0.1512] | 0.0047 (identical to 4/floor) | -0.1656 [-0.2497, -0.0816] | 0.0136 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n1): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0429 [0.0089, 0.0769] | 0.0589 [0.0422, 0.0757] | 0.1816 [0.0930, 0.2702] | -0.1387 [-0.1933, -0.0840] | 0.0083 | -0.1227 [-0.1950, -0.0504] | 0.0182 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0429 [0.0089, 0.0769] | 0.0589 [0.0422, 0.0757] | 0.1816 [0.0930, 0.2702] | -0.1387 [-0.1933, -0.0840] | 0.0083 (identical to 4/floor) | -0.1227 [-0.1950, -0.0504] | 0.0182 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n2): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 1.0000 | 0.0506 [0.0028, 0.0983] | 0.0477 [0.0238, 0.0717] | 0.1254 [0.0591, 0.1917] | -0.0748 [-0.0934, -0.0562] | 0.0033 | -0.0776 [-0.1203, -0.0350] | 0.0159 | (reference) | | | |
| cov-len:4/floor | 474 | 1.0000 | 0.0506 [0.0028, 0.0983] | 0.0477 [0.0238, 0.0717] | 0.1254 [0.0591, 0.1917] | -0.0748 [-0.0934, -0.0562] | 0.0033 (identical to 4/floor) | -0.0776 [-0.1203, -0.0350] | 0.0159 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split n3): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: split sim

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 | -0.1220 [-0.1878, -0.0562] | 0.0154 | (reference) | | | |
| cov-len:4/floor | 1422 | 1.0000 | 0.0460 [0.0143, 0.0777] | 0.0667 [0.0566, 0.0767] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.0051 (identical to 4/floor) | -0.1220 [-0.1878, -0.0562] | 0.0154 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out))

Holm families (split sim): distance - flat m = 1; cov-len:4/floor identical to 4/floor. all - flat m = 1; cov-len:4/floor identical to 4/floor. distance - ref m = 0; zero (left out): cov-len:4/floor. all - ref m = 0; zero (left out): cov-len:4/floor. flat - ref m = 0; zero (left out): cov-len:4/floor.

### P_stairs80: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 1422 | 1.0000 [1.0000, 1.0000] | 0.0460 [0.0143, 0.0777] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.1505 [0.1118, 0.1892] |
| cov-len:4/floor | 1422 | 1422 | 1.0000 [1.0000, 1.0000] | 0.0460 [0.0143, 0.0777] | 0.1887 [0.1133, 0.2641] | -0.1427 [-0.1867, -0.0986] | 0.1505 [0.1118, 0.1892] |

### P_stairs80: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.8357; N=10: 0.0000 / 6.2238; N=20: 0.0000 / 6.3706; N=40: 0.0000 / 6.3641; N=all: 0.0000 / 6.2050 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.8357; N=10: 0.0000 / 6.2238; N=20: 0.0000 / 6.3706; N=40: 0.0000 / 6.3641; N=all: 0.0000 / 6.2050 | 0 | - (no full window) | 0.0625 |
