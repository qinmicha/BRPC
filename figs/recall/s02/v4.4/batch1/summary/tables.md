# v4.4 screen summary

Seeds: [1020, 1021, 1022].

Jobs check: figs\recall\s02\v4.4\batch1\jobs.txt (64 jobs) x 3 seeds = 192 JSONs expected; all present.

MAE = mean theta error per seed, then mean over seeds [95% t interval of the per-seed MAEs: between seeds, not paired].  Differences (paired) per seed, then mean [t interval of the per-seed differences] and Holm-adjusted p.  Holm families over the variants: (condition, split) for distance - flat and for all - flat; (condition, source, split) for variant - reference; m = family size; a test whose per-seed values are all exactly 0 leaves its family (zero); tests with bit-identical per-query inputs count once (identical to X: X's adjusted p).  A source that does not fire keeps the local estimate.  local = flat.


## H

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df.


### H: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9536 | 0.0438 [0.0217, 0.0660] | 0.0628 [0.0373, 0.0882] | 0.1325 [0.0676, 0.1974] | -0.0887 [-0.1389, -0.0384] | 0.0805 | -0.0697 [-0.1265, -0.0129] | 0.1700 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9536 | 0.0438 [0.0217, 0.0660] | 0.0628 [0.0373, 0.0882] | 0.1325 [0.0676, 0.1974] | -0.0887 [-0.1389, -0.0384] | 0.0805 (identical to 4/floor) | -0.0697 [-0.1265, -0.0129] | 0.1700 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1422 | 0.9536 | 0.0438 [0.0219, 0.0657] | 0.0628 [0.0373, 0.0882] | 0.1324 [0.0673, 0.1976] | -0.0886 [-0.1393, -0.0380] | 0.0805 | -0.0697 [-0.1268, -0.0125] | 0.1700 | -0.0000 [-0.0003, 0.0002] | 0.8742 | -0.0001 [-0.0002, 0.0001] | 0.6730 |
| cov-len:4/nofloor-df | 1422 | 0.9536 | 0.0429 [0.0230, 0.0628] | 0.0628 [0.0375, 0.0880] | 0.1345 [0.0699, 0.1990] | -0.0916 [-0.1436, -0.0395] | 0.0805 | -0.0717 [-0.1306, -0.0128] | 0.1700 | -0.0009 [-0.0038, 0.0019] | 0.8742 | 0.0020 [0.0003, 0.0036] | 0.1119 |
| cov-range:4/floor | 1422 | 0.9536 | 0.0418 [0.0253, 0.0583] | 0.0667 [0.0426, 0.0908] | 0.1444 [0.0795, 0.2092] | -0.1026 [-0.1592, -0.0459] | 0.0805 | -0.0777 [-0.1433, -0.0120] | 0.1700 | -0.0020 [-0.0088, 0.0048] | 0.8742 | 0.0119 [0.0097, 0.0140] | 0.0070 |
| cov-range-adj:4/floor | 1422 | 0.9536 | 0.0441 [0.0218, 0.0664] | 0.0631 [0.0381, 0.0882] | 0.1326 [0.0670, 0.1983] | -0.0885 [-0.1395, -0.0375] | 0.0805 | -0.0695 [-0.1287, -0.0103] | 0.1700 | 0.0003 [-0.0004, 0.0010] | 0.8742 | 0.0001 [-0.0027, 0.0029] | 0.8586 |
| 4/nofloor | 1422 | 0.9536 | 0.0438 [0.0219, 0.0657] | 0.0628 [0.0373, 0.0882] | 0.1324 [0.0673, 0.1976] | -0.0886 [-0.1393, -0.0380] | 0.0805 (identical to cov-len:4/nofloor) | -0.0697 [-0.1268, -0.0125] | 0.1700 (identical to cov-len:4/nofloor) | -0.0000 [-0.0003, 0.0002] | 0.8742 (identical to cov-len:4/nofloor) | -0.0001 [-0.0002, 0.0001] | 0.6730 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1422 | 0.9536 | 0.0429 [0.0230, 0.0628] | 0.0628 [0.0375, 0.0880] | 0.1345 [0.0699, 0.1990] | -0.0916 [-0.1436, -0.0395] | 0.0805 (identical to cov-len:4/nofloor-df) | -0.0717 [-0.1306, -0.0128] | 0.1700 (identical to cov-len:4/nofloor-df) | -0.0009 [-0.0038, 0.0019] | 0.8742 (identical to cov-len:4/nofloor-df) | 0.0020 [0.0003, 0.0036] | 0.1119 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor -0.0000 [-0.0002, 0.0002] (Holm 1.0000); cov-len:4/nofloor-df -0.0000 [-0.0032, 0.0031] (Holm 1.0000); cov-range:4/floor 0.0039 [-0.0044, 0.0123] (Holm 0.7206); cov-range-adj:4/floor 0.0004 [-0.0005, 0.0012] (Holm 0.7206); 4/nofloor -0.0000 [-0.0002, 0.0002] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df -0.0000 [-0.0032, 0.0031] (Holm 1.0000 (identical to cov-len:4/nofloor-df))

Holm families (split all): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6605 | 0.1017 [-0.0112, 0.2147] | 0.1087 [-0.0054, 0.2228] | 0.1827 [-0.0375, 0.4030] | -0.0810 [-0.2132, 0.0512] | 0.4274 | -0.0740 [-0.2227, 0.0746] | 0.6171 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6605 | 0.1017 [-0.0112, 0.2147] | 0.1087 [-0.0054, 0.2228] | 0.1827 [-0.0375, 0.4030] | -0.0810 [-0.2132, 0.0512] | 0.4274 (identical to 4/floor) | -0.0740 [-0.2227, 0.0746] | 0.6171 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 162 | 0.6605 | 0.1017 [-0.0113, 0.2148] | 0.1086 [-0.0053, 0.2225] | 0.1828 [-0.0375, 0.4030] | -0.0810 [-0.2132, 0.0511] | 0.4274 | -0.0742 [-0.2236, 0.0752] | 0.6171 | -0.0000 [-0.0002, 0.0001] | 1.0000 | 0.0000 [-0.0000, 0.0001] | 1.0000 |
| cov-len:4/nofloor-df | 162 | 0.6605 | 0.1004 [-0.0033, 0.2042] | 0.1059 [0.0028, 0.2091] | 0.1827 [-0.0292, 0.3946] | -0.0822 [-0.2083, 0.0438] | 0.4274 | -0.0767 [-0.2257, 0.0722] | 0.6171 | -0.0013 [-0.0125, 0.0099] | 1.0000 | -0.0001 [-0.0084, 0.0083] | 1.0000 |
| cov-range:4/floor | 162 | 0.6605 | 0.0961 [0.0102, 0.1819] | 0.1034 [0.0188, 0.1880] | 0.1894 [-0.0011, 0.3800] | -0.0934 [-0.2190, 0.0323] | 0.4274 | -0.0861 [-0.2298, 0.0577] | 0.6171 | -0.0057 [-0.0348, 0.0235] | 1.0000 | 0.0067 [-0.0251, 0.0385] | 1.0000 |
| cov-range-adj:4/floor | 162 | 0.6605 | 0.1032 [-0.0134, 0.2198] | 0.1073 [-0.0075, 0.2220] | 0.1841 [-0.0334, 0.4017] | -0.0809 [-0.2012, 0.0393] | 0.4274 | -0.0769 [-0.2235, 0.0697] | 0.6171 | 0.0015 [-0.0031, 0.0061] | 1.0000 | 0.0014 [-0.0117, 0.0144] | 1.0000 |
| 4/nofloor | 162 | 0.6605 | 0.1017 [-0.0113, 0.2148] | 0.1086 [-0.0053, 0.2225] | 0.1828 [-0.0375, 0.4030] | -0.0810 [-0.2132, 0.0511] | 0.4274 (identical to cov-len:4/nofloor) | -0.0742 [-0.2236, 0.0752] | 0.6171 (identical to cov-len:4/nofloor) | -0.0000 [-0.0002, 0.0001] | 1.0000 (identical to cov-len:4/nofloor) | 0.0000 [-0.0000, 0.0001] | 1.0000 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 162 | 0.6605 | 0.1004 [-0.0033, 0.2042] | 0.1059 [0.0028, 0.2091] | 0.1827 [-0.0292, 0.3946] | -0.0822 [-0.2083, 0.0438] | 0.4274 (identical to cov-len:4/nofloor-df) | -0.0767 [-0.2257, 0.0722] | 0.6171 (identical to cov-len:4/nofloor-df) | -0.0013 [-0.0125, 0.0099] | 1.0000 (identical to cov-len:4/nofloor-df) | -0.0001 [-0.0084, 0.0083] | 1.0000 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor -0.0001 [-0.0008, 0.0006] (Holm 1.0000); cov-len:4/nofloor-df -0.0028 [-0.0142, 0.0087] (Holm 1.0000); cov-range:4/floor -0.0053 [-0.0393, 0.0286] (Holm 1.0000); cov-range-adj:4/floor -0.0015 [-0.0087, 0.0058] (Holm 1.0000); 4/nofloor -0.0001 [-0.0008, 0.0006] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df -0.0028 [-0.0142, 0.0087] (Holm 1.0000 (identical to cov-len:4/nofloor-df))

Holm families (split first): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9913 | 0.0364 [0.0210, 0.0518] | 0.0569 [0.0360, 0.0778] | 0.1260 [0.0778, 0.1743] | -0.0897 [-0.1324, -0.0469] | 0.0602 | -0.0692 [-0.1172, -0.0212] | 0.1251 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9913 | 0.0364 [0.0210, 0.0518] | 0.0569 [0.0360, 0.0778] | 0.1260 [0.0778, 0.1743] | -0.0897 [-0.1324, -0.0469] | 0.0602 (identical to 4/floor) | -0.0692 [-0.1172, -0.0212] | 0.1251 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1260 | 0.9913 | 0.0363 [0.0211, 0.0516] | 0.0569 [0.0359, 0.0778] | 0.1260 [0.0775, 0.1744] | -0.0896 [-0.1328, -0.0464] | 0.0602 | -0.0691 [-0.1174, -0.0207] | 0.1251 | -0.0000 [-0.0003, 0.0003] | 0.6574 | -0.0001 [-0.0003, 0.0001] | 0.6407 |
| cov-len:4/nofloor-df | 1260 | 0.9913 | 0.0355 [0.0199, 0.0510] | 0.0572 [0.0349, 0.0795] | 0.1282 [0.0791, 0.1774] | -0.0928 [-0.1380, -0.0475] | 0.0602 | -0.0710 [-0.1213, -0.0208] | 0.1251 | -0.0009 [-0.0031, 0.0013] | 0.6574 | 0.0022 [0.0006, 0.0038] | 0.0816 |
| cov-range:4/floor | 1260 | 0.9913 | 0.0348 [0.0225, 0.0472] | 0.0620 [0.0395, 0.0845] | 0.1386 [0.0883, 0.1888] | -0.1037 [-0.1534, -0.0540] | 0.0602 | -0.0766 [-0.1337, -0.0195] | 0.1251 | -0.0015 [-0.0061, 0.0030] | 0.6574 | 0.0125 [0.0067, 0.0184] | 0.0468 |
| cov-range-adj:4/floor | 1260 | 0.9913 | 0.0365 [0.0213, 0.0518] | 0.0575 [0.0375, 0.0774] | 0.1260 [0.0781, 0.1739] | -0.0895 [-0.1332, -0.0458] | 0.0602 | -0.0685 [-0.1186, -0.0184] | 0.1251 | 0.0001 [-0.0001, 0.0004] | 0.4357 | -0.0000 [-0.0048, 0.0047] | 0.9800 |
| 4/nofloor | 1260 | 0.9913 | 0.0363 [0.0211, 0.0516] | 0.0569 [0.0359, 0.0778] | 0.1260 [0.0775, 0.1744] | -0.0896 [-0.1328, -0.0464] | 0.0602 (identical to cov-len:4/nofloor) | -0.0691 [-0.1174, -0.0207] | 0.1251 (identical to cov-len:4/nofloor) | -0.0000 [-0.0003, 0.0003] | 0.6574 (identical to cov-len:4/nofloor) | -0.0001 [-0.0003, 0.0001] | 0.6407 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1260 | 0.9913 | 0.0355 [0.0199, 0.0510] | 0.0572 [0.0349, 0.0795] | 0.1282 [0.0791, 0.1774] | -0.0928 [-0.1380, -0.0475] | 0.0602 (identical to cov-len:4/nofloor-df) | -0.0710 [-0.1213, -0.0208] | 0.1251 (identical to cov-len:4/nofloor-df) | -0.0009 [-0.0031, 0.0013] | 0.6574 (identical to cov-len:4/nofloor-df) | 0.0022 [0.0006, 0.0038] | 0.0816 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0002, 0.0002] (Holm 1.0000); cov-len:4/nofloor-df 0.0003 [-0.0019, 0.0026] (Holm 1.0000); cov-range:4/floor 0.0051 [0.0001, 0.0102] (Holm 0.1961); cov-range-adj:4/floor 0.0006 [-0.0006, 0.0018] (Holm 0.5116); 4/nofloor 0.0000 [-0.0002, 0.0002] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0003 [-0.0019, 0.0026] (Holm 1.0000 (identical to cov-len:4/nofloor-df))

Holm families (split rev): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9662 | 0.0533 [0.0313, 0.0753] | 0.0905 [0.0622, 0.1188] | 0.2039 [0.1165, 0.2913] | -0.1506 [-0.2406, -0.0606] | 0.0921 | -0.1134 [-0.2161, -0.0108] | 0.2050 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9662 | 0.0533 [0.0313, 0.0753] | 0.0905 [0.0622, 0.1188] | 0.2039 [0.1165, 0.2913] | -0.1506 [-0.2406, -0.0606] | 0.0921 (identical to 4/floor) | -0.1134 [-0.2161, -0.0108] | 0.2050 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9662 | 0.0534 [0.0314, 0.0753] | 0.0906 [0.0622, 0.1190] | 0.2039 [0.1166, 0.2913] | -0.1506 [-0.2406, -0.0606] | 0.0921 | -0.1133 [-0.2162, -0.0105] | 0.2050 | 0.0000 [-0.0001, 0.0002] | 1.0000 | 0.0000 [-0.0001, 0.0001] | 0.5801 |
| cov-len:4/nofloor-df | 474 | 0.9662 | 0.0532 [0.0316, 0.0748] | 0.0914 [0.0625, 0.1203] | 0.2079 [0.1191, 0.2967] | -0.1547 [-0.2467, -0.0627] | 0.0921 | -0.1165 [-0.2224, -0.0106] | 0.2050 | -0.0001 [-0.0006, 0.0003] | 1.0000 | 0.0040 [0.0014, 0.0066] | 0.0877 |
| cov-range:4/floor | 474 | 0.9662 | 0.0527 [0.0335, 0.0720] | 0.0965 [0.0665, 0.1266] | 0.2223 [0.1264, 0.3182] | -0.1696 [-0.2702, -0.0690] | 0.0921 | -0.1258 [-0.2447, -0.0068] | 0.2050 | -0.0006 [-0.0034, 0.0022] | 1.0000 | 0.0184 [0.0028, 0.0339] | 0.1097 |
| cov-range-adj:4/floor | 474 | 0.9662 | 0.0541 [0.0299, 0.0782] | 0.0908 [0.0636, 0.1181] | 0.2062 [0.1189, 0.2936] | -0.1521 [-0.2423, -0.0620] | 0.0921 | -0.1154 [-0.2191, -0.0116] | 0.2050 | 0.0007 [-0.0023, 0.0038] | 1.0000 | 0.0023 [-0.0046, 0.0092] | 0.5801 |
| 4/nofloor | 474 | 0.9662 | 0.0534 [0.0314, 0.0753] | 0.0906 [0.0622, 0.1190] | 0.2039 [0.1166, 0.2913] | -0.1506 [-0.2406, -0.0606] | 0.0921 (identical to cov-len:4/nofloor) | -0.1133 [-0.2162, -0.0105] | 0.2050 (identical to cov-len:4/nofloor) | 0.0000 [-0.0001, 0.0002] | 1.0000 (identical to cov-len:4/nofloor) | 0.0000 [-0.0001, 0.0001] | 0.5801 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9662 | 0.0532 [0.0316, 0.0748] | 0.0914 [0.0625, 0.1203] | 0.2079 [0.1191, 0.2967] | -0.1547 [-0.2467, -0.0627] | 0.0921 (identical to cov-len:4/nofloor-df) | -0.1165 [-0.2224, -0.0106] | 0.2050 (identical to cov-len:4/nofloor-df) | -0.0001 [-0.0006, 0.0003] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0040 [0.0014, 0.0066] | 0.0877 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0001 [-0.0002, 0.0004] (Holm 0.6173); cov-len:4/nofloor-df 0.0009 [-0.0004, 0.0023] (Holm 0.2982); cov-range:4/floor 0.0060 [0.0000, 0.0120] (Holm 0.1973); cov-range-adj:4/floor 0.0003 [-0.0008, 0.0014] (Holm 0.6173); 4/nofloor 0.0001 [-0.0002, 0.0004] (Holm 0.6173 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0009 [-0.0004, 0.0023] (Holm 0.2982 (identical to cov-len:4/nofloor-df))

Holm families (split n1): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9578 | 0.0439 [0.0226, 0.0653] | 0.0574 [0.0386, 0.0762] | 0.1205 [0.0544, 0.1866] | -0.0766 [-0.1227, -0.0305] | 0.0950 | -0.0632 [-0.1119, -0.0144] | 0.1534 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9578 | 0.0439 [0.0226, 0.0653] | 0.0574 [0.0386, 0.0762] | 0.1205 [0.0544, 0.1866] | -0.0766 [-0.1227, -0.0305] | 0.0950 (identical to 4/floor) | -0.0632 [-0.1119, -0.0144] | 0.1534 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9578 | 0.0438 [0.0227, 0.0649] | 0.0574 [0.0388, 0.0760] | 0.1206 [0.0545, 0.1867] | -0.0768 [-0.1233, -0.0302] | 0.0950 | -0.0632 [-0.1120, -0.0143] | 0.1534 | -0.0001 [-0.0007, 0.0004] | 1.0000 | 0.0000 [-0.0001, 0.0001] | 0.4397 |
| cov-len:4/nofloor-df | 474 | 0.9578 | 0.0418 [0.0264, 0.0572] | 0.0562 [0.0404, 0.0719] | 0.1218 [0.0551, 0.1885] | -0.0800 [-0.1327, -0.0274] | 0.0950 | -0.0657 [-0.1204, -0.0109] | 0.1534 | -0.0021 [-0.0081, 0.0038] | 1.0000 | 0.0013 [-0.0018, 0.0044] | 0.4397 |
| cov-range:4/floor | 474 | 0.9578 | 0.0395 [0.0298, 0.0492] | 0.0594 [0.0485, 0.0703] | 0.1297 [0.0614, 0.1980] | -0.0902 [-0.1521, -0.0282] | 0.0950 | -0.0702 [-0.1348, -0.0057] | 0.1534 | -0.0045 [-0.0179, 0.0090] | 1.0000 | 0.0091 [0.0059, 0.0124] | 0.0263 |
| cov-range-adj:4/floor | 474 | 0.9578 | 0.0437 [0.0237, 0.0638] | 0.0573 [0.0411, 0.0736] | 0.1183 [0.0496, 0.1870] | -0.0746 [-0.1252, -0.0240] | 0.0950 | -0.0610 [-0.1155, -0.0065] | 0.1534 | -0.0002 [-0.0028, 0.0024] | 1.0000 | -0.0022 [-0.0052, 0.0008] | 0.2667 |
| 4/nofloor | 474 | 0.9578 | 0.0438 [0.0227, 0.0649] | 0.0574 [0.0388, 0.0760] | 0.1206 [0.0545, 0.1867] | -0.0768 [-0.1233, -0.0302] | 0.0950 (identical to cov-len:4/nofloor) | -0.0632 [-0.1120, -0.0143] | 0.1534 (identical to cov-len:4/nofloor) | -0.0001 [-0.0007, 0.0004] | 1.0000 (identical to cov-len:4/nofloor) | 0.0000 [-0.0001, 0.0001] | 0.4397 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9578 | 0.0418 [0.0264, 0.0572] | 0.0562 [0.0404, 0.0719] | 0.1218 [0.0551, 0.1885] | -0.0800 [-0.1327, -0.0274] | 0.0950 (identical to cov-len:4/nofloor-df) | -0.0657 [-0.1204, -0.0109] | 0.1534 (identical to cov-len:4/nofloor-df) | -0.0021 [-0.0081, 0.0038] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0013 [-0.0018, 0.0044] | 0.4397 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0003, 0.0004] (Holm 1.0000); cov-len:4/nofloor-df -0.0012 [-0.0078, 0.0054] (Holm 1.0000); cov-range:4/floor 0.0021 [-0.0121, 0.0162] (Holm 1.0000); cov-range-adj:4/floor -0.0000 [-0.0031, 0.0030] (Holm 1.0000); 4/nofloor 0.0000 [-0.0003, 0.0004] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df -0.0012 [-0.0078, 0.0054] (Holm 1.0000 (identical to cov-len:4/nofloor-df))

Holm families (split n2): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9367 | 0.0342 [0.0006, 0.0678] | 0.0404 [0.0039, 0.0770] | 0.0730 [0.0153, 0.1307] | -0.0388 [-0.0687, -0.0089] | 0.1223 | -0.0326 [-0.0614, -0.0038] | 0.1720 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9367 | 0.0342 [0.0006, 0.0678] | 0.0404 [0.0039, 0.0770] | 0.0730 [0.0153, 0.1307] | -0.0388 [-0.0687, -0.0089] | 0.1223 (identical to 4/floor) | -0.0326 [-0.0614, -0.0038] | 0.1720 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9367 | 0.0342 [0.0006, 0.0679] | 0.0403 [0.0034, 0.0773] | 0.0728 [0.0146, 0.1311] | -0.0386 [-0.0694, -0.0078] | 0.1223 | -0.0325 [-0.0621, -0.0030] | 0.1720 | 0.0000 [-0.0003, 0.0003] | 1.0000 | -0.0002 [-0.0009, 0.0004] | 0.8754 |
| cov-len:4/nofloor-df | 474 | 0.9367 | 0.0336 [0.0020, 0.0653] | 0.0407 [0.0050, 0.0764] | 0.0736 [0.0152, 0.1321] | -0.0400 [-0.0711, -0.0089] | 0.1223 | -0.0330 [-0.0617, -0.0042] | 0.1720 | -0.0005 [-0.0029, 0.0018] | 1.0000 | 0.0006 [-0.0040, 0.0053] | 1.0000 |
| cov-range:4/floor | 474 | 0.9367 | 0.0332 [0.0020, 0.0644] | 0.0441 [0.0088, 0.0795] | 0.0811 [0.0227, 0.1396] | -0.0479 [-0.0805, -0.0153] | 0.1207 | -0.0370 [-0.0673, -0.0067] | 0.1720 | -0.0010 [-0.0062, 0.0042] | 1.0000 | 0.0081 [0.0007, 0.0154] | 0.1675 |
| cov-range-adj:4/floor | 474 | 0.9367 | 0.0346 [0.0008, 0.0683] | 0.0412 [0.0037, 0.0787] | 0.0733 [0.0139, 0.1328] | -0.0388 [-0.0705, -0.0071] | 0.1223 | -0.0321 [-0.0626, -0.0016] | 0.1720 | 0.0004 [-0.0002, 0.0009] | 0.4775 | 0.0003 [-0.0022, 0.0028] | 1.0000 |
| 4/nofloor | 474 | 0.9367 | 0.0342 [0.0006, 0.0679] | 0.0403 [0.0034, 0.0773] | 0.0728 [0.0146, 0.1311] | -0.0386 [-0.0694, -0.0078] | 0.1223 (identical to cov-len:4/nofloor) | -0.0325 [-0.0621, -0.0030] | 0.1720 (identical to cov-len:4/nofloor) | 0.0000 [-0.0003, 0.0003] | 1.0000 (identical to cov-len:4/nofloor) | -0.0002 [-0.0009, 0.0004] | 0.8754 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9367 | 0.0336 [0.0020, 0.0653] | 0.0407 [0.0050, 0.0764] | 0.0736 [0.0152, 0.1321] | -0.0400 [-0.0711, -0.0089] | 0.1223 (identical to cov-len:4/nofloor-df) | -0.0330 [-0.0617, -0.0042] | 0.1720 (identical to cov-len:4/nofloor-df) | -0.0005 [-0.0029, 0.0018] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0006 [-0.0040, 0.0053] | 1.0000 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor -0.0001 [-0.0007, 0.0004] (Holm 0.8389); cov-len:4/nofloor-df 0.0002 [-0.0014, 0.0018] (Holm 0.8389); cov-range:4/floor 0.0037 [-0.0013, 0.0086] (Holm 0.2727); cov-range-adj:4/floor 0.0008 [-0.0001, 0.0017] (Holm 0.2727); 4/nofloor -0.0001 [-0.0007, 0.0004] (Holm 0.8389 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0002 [-0.0014, 0.0018] (Holm 0.8389 (identical to cov-len:4/nofloor-df))

Holm families (split n3): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### H: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0695 [0.0011, 0.1378] | 0.1914 [-0.0679, 0.4507] | -0.1219 [-0.3130, 0.0691] | 0.3170 [0.2714, 0.3625] |
| cov-len:4/floor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0695 [0.0011, 0.1378] | 0.1914 [-0.0679, 0.4507] | -0.1219 [-0.3130, 0.0691] | 0.3170 [0.2714, 0.3625] |
| cov-len:4/nofloor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0694 [0.0009, 0.1379] | 0.1914 [-0.0679, 0.4507] | -0.1220 [-0.3129, 0.0689] | 0.3170 [0.2714, 0.3625] |
| cov-len:4/nofloor-df | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0683 [-0.0049, 0.1416] | 0.1923 [-0.0609, 0.4454] | -0.1240 [-0.3067, 0.0588] | 0.3170 [0.2714, 0.3625] |
| cov-range:4/floor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0628 [-0.0026, 0.1281] | 0.2037 [-0.0350, 0.4424] | -0.1409 [-0.3237, 0.0418] | 0.3170 [0.2714, 0.3625] |
| cov-range-adj:4/floor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0716 [-0.0049, 0.1481] | 0.1936 [-0.0562, 0.4434] | -0.1221 [-0.2966, 0.0525] | 0.3170 [0.2714, 0.3625] |
| 4/nofloor | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0694 [0.0009, 0.1379] | 0.1914 [-0.0679, 0.4507] | -0.1220 [-0.3129, 0.0689] | 0.3170 [0.2714, 0.3625] |
| 4/nofloor-df | 162 | 107 | 0.6605 [0.5902, 0.7308] | 0.0683 [-0.0049, 0.1416] | 0.1923 [-0.0609, 0.4454] | -0.1240 [-0.3067, 0.0588] | 0.3170 [0.2714, 0.3625] |

### H: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0000 / 7.7717 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0000 / 7.7717 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0012 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0003 / 7.7717 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0006 / 8.4940; N=10: 0.0000 / 8.3407; N=20: 0.0000 / 8.8201; N=40: 0.0000 / 8.2767; N=all: 0.0001 / 8.4484 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0000 / 7.7717 | 0 | 0.7253 (1.0000) | 0.0452 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0000 / 7.7717 | 0 | 0.9406 (0.5052) | 0.0632 |
| 4/nofloor | 1.0000 | N=6: 0.0012 / 7.0783; N=10: 0.0000 / 7.5067; N=20: 0.0000 / 8.3791; N=40: 0.0000 / 8.0698; N=all: 0.0003 / 7.7717 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0006 / 8.4940; N=10: 0.0000 / 8.3407; N=20: 0.0000 / 8.8201; N=40: 0.0000 / 8.2767; N=all: 0.0001 / 8.4484 | 0 | - | - |

## Ha5

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df.


### Ha5: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9065 | 0.0363 [0.0149, 0.0576] | 0.0776 [0.0419, 0.1134] | 0.1386 [0.1147, 0.1625] | -0.1024 [-0.1410, -0.0637] | 0.0269 | -0.0610 [-0.1187, -0.0032] | 0.1897 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9065 | 0.0363 [0.0149, 0.0576] | 0.0776 [0.0419, 0.1134] | 0.1386 [0.1147, 0.1625] | -0.1024 [-0.1410, -0.0637] | 0.0269 (identical to 4/floor) | -0.0610 [-0.1187, -0.0032] | 0.1897 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1422 | 0.9065 | 0.0363 [0.0150, 0.0575] | 0.0777 [0.0419, 0.1134] | 0.1386 [0.1147, 0.1625] | -0.1024 [-0.1410, -0.0638] | 0.0269 | -0.0610 [-0.1188, -0.0032] | 0.1897 | -0.0000 [-0.0000, 0.0000] | 0.4587 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 1422 | 0.9065 | 0.0368 [0.0154, 0.0582] | 0.0803 [0.0414, 0.1192] | 0.1458 [0.1217, 0.1699] | -0.1090 [-0.1477, -0.0703] | 0.0269 | -0.0655 [-0.1263, -0.0047] | 0.1897 | 0.0006 [-0.0000, 0.0011] | 0.2106 | 0.0072 [0.0060, 0.0084] | 0.0039 |
| cov-range:4/floor | 1422 | 0.9065 | 0.0390 [0.0159, 0.0620] | 0.0890 [0.0403, 0.1376] | 0.1682 [0.1447, 0.1917] | -0.1292 [-0.1678, -0.0906] | 0.0240 | -0.0792 [-0.1475, -0.0109] | 0.1897 | 0.0027 [-0.0019, 0.0073] | 0.3768 | 0.0296 [0.0229, 0.0362] | 0.0039 |
| cov-range-adj:4/floor | 1422 | 0.9065 | 0.0369 [0.0159, 0.0579] | 0.0797 [0.0416, 0.1178] | 0.1437 [0.1198, 0.1676] | -0.1068 [-0.1467, -0.0670] | 0.0269 | -0.0640 [-0.1248, -0.0032] | 0.1897 | 0.0006 [-0.0015, 0.0027] | 0.4587 | 0.0051 [0.0043, 0.0059] | 0.0039 |
| 4/nofloor | 1422 | 0.9065 | 0.0363 [0.0150, 0.0575] | 0.0777 [0.0419, 0.1134] | 0.1386 [0.1147, 0.1625] | -0.1024 [-0.1410, -0.0638] | 0.0269 (identical to cov-len:4/nofloor) | -0.0610 [-0.1188, -0.0032] | 0.1897 (identical to cov-len:4/nofloor) | -0.0000 [-0.0000, 0.0000] | 0.4587 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 1422 | 0.9065 | 0.0368 [0.0154, 0.0582] | 0.0803 [0.0414, 0.1192] | 0.1458 [0.1217, 0.1699] | -0.1090 [-0.1477, -0.0703] | 0.0269 (identical to cov-len:4/nofloor-df) | -0.0655 [-0.1263, -0.0047] | 0.1897 (identical to cov-len:4/nofloor-df) | 0.0006 [-0.0000, 0.0011] | 0.2106 (identical to cov-len:4/nofloor-df) | 0.0072 [0.0060, 0.0084] | 0.0039 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.4540); cov-len:4/nofloor-df 0.0027 [-0.0006, 0.0059] (Holm 0.2742); cov-range:4/floor 0.0113 [-0.0021, 0.0248] (Holm 0.2742); cov-range-adj:4/floor 0.0021 [-0.0015, 0.0056] (Holm 0.2742); 4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.4540 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0027 [-0.0006, 0.0059] (Holm 0.2742 (identical to cov-len:4/nofloor-df))

Holm families (split all): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.4630 | 0.0794 [0.0374, 0.1213] | 0.1064 [0.0688, 0.1441] | 0.1225 [0.0875, 0.1575] | -0.0431 [-0.0907, 0.0046] | 0.2995 | -0.0160 [-0.0645, 0.0324] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 162 | 0.4630 | 0.0794 [0.0374, 0.1213] | 0.1064 [0.0688, 0.1441] | 0.1225 [0.0875, 0.1575] | -0.0431 [-0.0907, 0.0046] | 0.2995 (identical to 4/floor) | -0.0160 [-0.0645, 0.0324] | 1.0000 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 162 | 0.4630 | 0.0794 [0.0376, 0.1212] | 0.1065 [0.0690, 0.1440] | 0.1225 [0.0875, 0.1575] | -0.0431 [-0.0906, 0.0044] | 0.2995 | -0.0160 [-0.0644, 0.0324] | 1.0000 | -0.0000 [-0.0001, 0.0001] | 0.8865 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 162 | 0.4630 | 0.0834 [0.0446, 0.1222] | 0.1110 [0.0750, 0.1470] | 0.1299 [0.0977, 0.1621] | -0.0465 [-0.0978, 0.0049] | 0.2995 | -0.0189 [-0.0710, 0.0332] | 1.0000 | 0.0040 [-0.0004, 0.0085] | 0.2349 | 0.0074 [-0.0000, 0.0149] | 0.1440 |
| cov-range:4/floor | 162 | 0.4630 | 0.0976 [0.0663, 0.1290] | 0.1281 [0.0943, 0.1619] | 0.1548 [0.1219, 0.1877] | -0.0571 [-0.1212, 0.0070] | 0.2995 | -0.0267 [-0.0934, 0.0400] | 1.0000 | 0.0183 [-0.0093, 0.0459] | 0.3132 | 0.0323 [0.0007, 0.0639] | 0.1440 |
| cov-range-adj:4/floor | 162 | 0.4630 | 0.0832 [0.0503, 0.1162] | 0.1109 [0.0815, 0.1404] | 0.1277 [0.0960, 0.1594] | -0.0445 [-0.0945, 0.0056] | 0.2995 | -0.0167 [-0.0672, 0.0338] | 1.0000 | 0.0038 [-0.0075, 0.0152] | 0.5660 | 0.0052 [-0.0040, 0.0144] | 0.1440 |
| 4/nofloor | 162 | 0.4630 | 0.0794 [0.0376, 0.1212] | 0.1065 [0.0690, 0.1440] | 0.1225 [0.0875, 0.1575] | -0.0431 [-0.0906, 0.0044] | 0.2995 (identical to cov-len:4/nofloor) | -0.0160 [-0.0644, 0.0324] | 1.0000 (identical to cov-len:4/nofloor) | -0.0000 [-0.0001, 0.0001] | 0.8865 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 162 | 0.4630 | 0.0834 [0.0446, 0.1222] | 0.1110 [0.0750, 0.1470] | 0.1299 [0.0977, 0.1621] | -0.0465 [-0.0978, 0.0049] | 0.2995 (identical to cov-len:4/nofloor-df) | -0.0189 [-0.0710, 0.0332] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0040 [-0.0004, 0.0085] | 0.2349 (identical to cov-len:4/nofloor-df) | 0.0074 [-0.0000, 0.0149] | 0.1440 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0001, 0.0002] (Holm 0.5703); cov-len:4/nofloor-df 0.0046 [0.0015, 0.0076] (Holm 0.0942); cov-range:4/floor 0.0217 [-0.0039, 0.0472] (Holm 0.2024); cov-range-adj:4/floor 0.0045 [-0.0066, 0.0156] (Holm 0.4454); 4/nofloor 0.0000 [-0.0001, 0.0002] (Holm 0.5703 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0046 [0.0015, 0.0076] (Holm 0.0942 (identical to cov-len:4/nofloor-df))

Holm families (split first): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9635 | 0.0307 [0.0100, 0.0514] | 0.0739 [0.0348, 0.1131] | 0.1407 [0.1182, 0.1631] | -0.1100 [-0.1487, -0.0713] | 0.0234 | -0.0668 [-0.1272, -0.0064] | 0.1786 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9635 | 0.0307 [0.0100, 0.0514] | 0.0739 [0.0348, 0.1131] | 0.1407 [0.1182, 0.1631] | -0.1100 [-0.1487, -0.0713] | 0.0234 (identical to 4/floor) | -0.0668 [-0.1272, -0.0064] | 0.1786 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1260 | 0.9635 | 0.0307 [0.0100, 0.0514] | 0.0739 [0.0348, 0.1131] | 0.1407 [0.1182, 0.1631] | -0.1100 [-0.1486, -0.0713] | 0.0234 | -0.0667 [-0.1272, -0.0063] | 0.1786 | -0.0000 [-0.0000, 0.0000] | 0.5568 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 1260 | 0.9635 | 0.0308 [0.0100, 0.0517] | 0.0764 [0.0339, 0.1188] | 0.1479 [0.1245, 0.1712] | -0.1170 [-0.1558, -0.0783] | 0.0234 | -0.0715 [-0.1354, -0.0076] | 0.1786 | 0.0001 [-0.0000, 0.0002] | 0.3630 | 0.0072 [0.0050, 0.0094] | 0.0103 |
| cov-range:4/floor | 1260 | 0.9635 | 0.0314 [0.0092, 0.0536] | 0.0839 [0.0325, 0.1354] | 0.1699 [0.1440, 0.1958] | -0.1385 [-0.1769, -0.1000] | 0.0207 | -0.0860 [-0.1578, -0.0141] | 0.1786 | 0.0007 [-0.0011, 0.0025] | 0.5568 | 0.0292 [0.0185, 0.0399] | 0.0103 |
| cov-range-adj:4/floor | 1260 | 0.9635 | 0.0309 [0.0102, 0.0516] | 0.0757 [0.0343, 0.1171] | 0.1458 [0.1226, 0.1689] | -0.1149 [-0.1545, -0.0752] | 0.0234 | -0.0701 [-0.1336, -0.0065] | 0.1786 | 0.0002 [-0.0007, 0.0011] | 0.5568 | 0.0051 [0.0044, 0.0058] | 0.0030 |
| 4/nofloor | 1260 | 0.9635 | 0.0307 [0.0100, 0.0514] | 0.0739 [0.0348, 0.1131] | 0.1407 [0.1182, 0.1631] | -0.1100 [-0.1486, -0.0713] | 0.0234 (identical to cov-len:4/nofloor) | -0.0667 [-0.1272, -0.0063] | 0.1786 (identical to cov-len:4/nofloor) | -0.0000 [-0.0000, 0.0000] | 0.5568 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 1260 | 0.9635 | 0.0308 [0.0100, 0.0517] | 0.0764 [0.0339, 0.1188] | 0.1479 [0.1245, 0.1712] | -0.1170 [-0.1558, -0.0783] | 0.0234 (identical to cov-len:4/nofloor-df) | -0.0715 [-0.1354, -0.0076] | 0.1786 (identical to cov-len:4/nofloor-df) | 0.0001 [-0.0000, 0.0002] | 0.3630 (identical to cov-len:4/nofloor-df) | 0.0072 [0.0050, 0.0094] | 0.0103 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.5871); cov-len:4/nofloor-df 0.0024 [-0.0009, 0.0058] (Holm 0.2942); cov-range:4/floor 0.0100 [-0.0024, 0.0224] (Holm 0.2942); cov-range-adj:4/floor 0.0018 [-0.0010, 0.0045] (Holm 0.2942); 4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.5871 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0024 [-0.0009, 0.0058] (Holm 0.2942 (identical to cov-len:4/nofloor-df))

Holm families (split rev): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9451 | 0.0446 [0.0196, 0.0697] | 0.1156 [0.0752, 0.1559] | 0.2218 [0.1688, 0.2748] | -0.1772 [-0.2487, -0.1056] | 0.0336 | -0.1062 [-0.1989, -0.0135] | 0.1834 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9451 | 0.0446 [0.0196, 0.0697] | 0.1156 [0.0752, 0.1559] | 0.2218 [0.1688, 0.2748] | -0.1772 [-0.2487, -0.1056] | 0.0336 (identical to 4/floor) | -0.1062 [-0.1989, -0.0135] | 0.1834 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9451 | 0.0446 [0.0196, 0.0696] | 0.1156 [0.0752, 0.1559] | 0.2218 [0.1688, 0.2748] | -0.1772 [-0.2487, -0.1057] | 0.0336 | -0.1062 [-0.1989, -0.0135] | 0.1834 | -0.0000 [-0.0001, 0.0001] | 1.0000 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 474 | 0.9451 | 0.0450 [0.0200, 0.0700] | 0.1183 [0.0747, 0.1619] | 0.2298 [0.1758, 0.2837] | -0.1847 [-0.2573, -0.1122] | 0.0336 | -0.1115 [-0.2079, -0.0150] | 0.1834 | 0.0004 [-0.0005, 0.0013] | 0.7750 | 0.0080 [0.0062, 0.0098] | 0.0085 |
| cov-range:4/floor | 474 | 0.9451 | 0.0455 [0.0201, 0.0709] | 0.1262 [0.0726, 0.1798] | 0.2510 [0.1967, 0.3054] | -0.2056 [-0.2785, -0.1327] | 0.0336 | -0.1249 [-0.2307, -0.0190] | 0.1834 | 0.0008 [-0.0028, 0.0045] | 1.0000 | 0.0293 [0.0205, 0.0380] | 0.0095 |
| cov-range-adj:4/floor | 474 | 0.9451 | 0.0451 [0.0208, 0.0694] | 0.1176 [0.0754, 0.1597] | 0.2272 [0.1722, 0.2822] | -0.1821 [-0.2559, -0.1084] | 0.0336 | -0.1096 [-0.2063, -0.0130] | 0.1834 | 0.0005 [-0.0017, 0.0027] | 1.0000 | 0.0055 [0.0033, 0.0076] | 0.0095 |
| 4/nofloor | 474 | 0.9451 | 0.0446 [0.0196, 0.0696] | 0.1156 [0.0752, 0.1559] | 0.2218 [0.1688, 0.2748] | -0.1772 [-0.2487, -0.1057] | 0.0336 (identical to cov-len:4/nofloor) | -0.1062 [-0.1989, -0.0135] | 0.1834 (identical to cov-len:4/nofloor) | -0.0000 [-0.0001, 0.0001] | 1.0000 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 474 | 0.9451 | 0.0450 [0.0200, 0.0700] | 0.1183 [0.0747, 0.1619] | 0.2298 [0.1758, 0.2837] | -0.1847 [-0.2573, -0.1122] | 0.0336 (identical to cov-len:4/nofloor-df) | -0.1115 [-0.2079, -0.0150] | 0.1834 (identical to cov-len:4/nofloor-df) | 0.0004 [-0.0005, 0.0013] | 0.7750 (identical to cov-len:4/nofloor-df) | 0.0080 [0.0062, 0.0098] | 0.0085 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0000, 0.0000] (Holm 0.6595); cov-len:4/nofloor-df 0.0027 [-0.0008, 0.0063] (Holm 0.3020); cov-range:4/floor 0.0106 [-0.0027, 0.0239] (Holm 0.3020); cov-range-adj:4/floor 0.0020 [-0.0007, 0.0048] (Holm 0.3020); 4/nofloor 0.0000 [-0.0000, 0.0000] (Holm 0.6595 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0027 [-0.0008, 0.0063] (Holm 0.3020 (identical to cov-len:4/nofloor-df))

Holm families (split n1): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9156 | 0.0322 [0.0088, 0.0555] | 0.0671 [0.0264, 0.1077] | 0.1217 [0.1071, 0.1363] | -0.0896 [-0.1113, -0.0678] | 0.0106 | -0.0546 [-0.0979, -0.0113] | 0.1262 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9156 | 0.0322 [0.0088, 0.0555] | 0.0671 [0.0264, 0.1077] | 0.1217 [0.1071, 0.1363] | -0.0896 [-0.1113, -0.0678] | 0.0106 (identical to 4/floor) | -0.0546 [-0.0979, -0.0113] | 0.1262 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9156 | 0.0322 [0.0089, 0.0554] | 0.0671 [0.0265, 0.1077] | 0.1217 [0.1071, 0.1363] | -0.0896 [-0.1113, -0.0678] | 0.0106 | -0.0546 [-0.0979, -0.0113] | 0.1262 | 0.0000 [-0.0000, 0.0000] | 0.9230 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 474 | 0.9156 | 0.0326 [0.0092, 0.0560] | 0.0698 [0.0262, 0.1134] | 0.1299 [0.1159, 0.1439] | -0.0973 [-0.1189, -0.0757] | 0.0106 | -0.0601 [-0.1062, -0.0140] | 0.1262 | 0.0004 [-0.0000, 0.0009] | 0.2439 | 0.0082 [0.0075, 0.0088] | 0.0011 |
| cov-range:4/floor | 474 | 0.9156 | 0.0353 [0.0093, 0.0613] | 0.0796 [0.0281, 0.1311] | 0.1558 [0.1367, 0.1748] | -0.1204 [-0.1431, -0.0978] | 0.0095 | -0.0762 [-0.1292, -0.0231] | 0.1262 | 0.0032 [-0.0018, 0.0082] | 0.3360 | 0.0341 [0.0274, 0.0407] | 0.0041 |
| cov-range-adj:4/floor | 474 | 0.9156 | 0.0328 [0.0085, 0.0571] | 0.0696 [0.0257, 0.1135] | 0.1274 [0.1112, 0.1436] | -0.0946 [-0.1172, -0.0720] | 0.0106 | -0.0578 [-0.1042, -0.0114] | 0.1262 | 0.0007 [-0.0009, 0.0022] | 0.4097 | 0.0057 [0.0038, 0.0076] | 0.0062 |
| 4/nofloor | 474 | 0.9156 | 0.0322 [0.0089, 0.0554] | 0.0671 [0.0265, 0.1077] | 0.1217 [0.1071, 0.1363] | -0.0896 [-0.1113, -0.0678] | 0.0106 (identical to cov-len:4/nofloor) | -0.0546 [-0.0979, -0.0113] | 0.1262 (identical to cov-len:4/nofloor) | 0.0000 [-0.0000, 0.0000] | 0.9230 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 474 | 0.9156 | 0.0326 [0.0092, 0.0560] | 0.0698 [0.0262, 0.1134] | 0.1299 [0.1159, 0.1439] | -0.0973 [-0.1189, -0.0757] | 0.0106 (identical to cov-len:4/nofloor-df) | -0.0601 [-0.1062, -0.0140] | 0.1262 (identical to cov-len:4/nofloor-df) | 0.0004 [-0.0000, 0.0009] | 0.2439 (identical to cov-len:4/nofloor-df) | 0.0082 [0.0075, 0.0088] | 0.0011 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.5014); cov-len:4/nofloor-df 0.0027 [-0.0008, 0.0061] (Holm 0.2423); cov-range:4/floor 0.0125 [-0.0014, 0.0264] (Holm 0.2423); cov-range-adj:4/floor 0.0025 [-0.0012, 0.0062] (Holm 0.2423); 4/nofloor 0.0000 [-0.0001, 0.0001] (Holm 0.5014 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0027 [-0.0008, 0.0061] (Holm 0.2423 (identical to cov-len:4/nofloor-df))

Holm families (split n2): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.8586 | 0.0320 [0.0162, 0.0479] | 0.0502 [0.0219, 0.0785] | 0.0724 [0.0626, 0.0821] | -0.0403 [-0.0647, -0.0160] | 0.0569 | -0.0221 [-0.0601, 0.0159] | 0.4694 | (reference) | | | |
| cov-len:4/floor | 474 | 0.8586 | 0.0320 [0.0162, 0.0479] | 0.0502 [0.0219, 0.0785] | 0.0724 [0.0626, 0.0821] | -0.0403 [-0.0647, -0.0160] | 0.0569 (identical to 4/floor) | -0.0221 [-0.0601, 0.0159] | 0.4694 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.8586 | 0.0320 [0.0162, 0.0478] | 0.0503 [0.0219, 0.0787] | 0.0724 [0.0626, 0.0821] | -0.0404 [-0.0647, -0.0160] | 0.0569 | -0.0221 [-0.0602, 0.0160] | 0.4694 | -0.0000 [-0.0001, 0.0000] | 0.6732 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 474 | 0.8586 | 0.0329 [0.0167, 0.0490] | 0.0528 [0.0216, 0.0841] | 0.0778 [0.0686, 0.0870] | -0.0449 [-0.0682, -0.0216] | 0.0569 | -0.0249 [-0.0654, 0.0155] | 0.4694 | 0.0008 [0.0004, 0.0013] | 0.0608 | 0.0054 [0.0033, 0.0075] | 0.0165 |
| cov-range:4/floor | 474 | 0.8586 | 0.0361 [0.0180, 0.0542] | 0.0612 [0.0193, 0.1030] | 0.0977 [0.0929, 0.1025] | -0.0616 [-0.0831, -0.0401] | 0.0325 | -0.0366 [-0.0829, 0.0097] | 0.3833 | 0.0041 [-0.0014, 0.0096] | 0.2542 | 0.0254 [0.0192, 0.0315] | 0.0094 |
| cov-range-adj:4/floor | 474 | 0.8586 | 0.0327 [0.0178, 0.0476] | 0.0520 [0.0208, 0.0831] | 0.0765 [0.0654, 0.0877] | -0.0438 [-0.0698, -0.0178] | 0.0569 | -0.0245 [-0.0646, 0.0156] | 0.4694 | 0.0007 [-0.0027, 0.0040] | 0.6732 | 0.0041 [-0.0013, 0.0096] | 0.0826 |
| 4/nofloor | 474 | 0.8586 | 0.0320 [0.0162, 0.0478] | 0.0503 [0.0219, 0.0787] | 0.0724 [0.0626, 0.0821] | -0.0404 [-0.0647, -0.0160] | 0.0569 (identical to cov-len:4/nofloor) | -0.0221 [-0.0602, 0.0160] | 0.4694 (identical to cov-len:4/nofloor) | -0.0000 [-0.0001, 0.0000] | 0.6732 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 474 | 0.8586 | 0.0329 [0.0167, 0.0490] | 0.0528 [0.0216, 0.0841] | 0.0778 [0.0686, 0.0870] | -0.0449 [-0.0682, -0.0216] | 0.0569 (identical to cov-len:4/nofloor-df) | -0.0249 [-0.0654, 0.0155] | 0.4694 (identical to cov-len:4/nofloor-df) | 0.0008 [0.0004, 0.0013] | 0.0608 (identical to cov-len:4/nofloor-df) | 0.0054 [0.0033, 0.0075] | 0.0165 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0000 [-0.0003, 0.0003] (Holm 0.7356); cov-len:4/nofloor-df 0.0026 [-0.0004, 0.0056] (Holm 0.2645); cov-range:4/floor 0.0109 [-0.0028, 0.0246] (Holm 0.2645); cov-range-adj:4/floor 0.0017 [-0.0036, 0.0070] (Holm 0.5971); 4/nofloor 0.0000 [-0.0003, 0.0003] (Holm 0.7356 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0026 [-0.0004, 0.0056] (Holm 0.2645 (identical to cov-len:4/nofloor-df))

Holm families (split n3): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Ha5: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0404 [0.0099, 0.0708] | 0.1326 [0.0051, 0.2602] | -0.0923 [-0.1902, 0.0057] | 0.2955 [0.0432, 0.5479] |
| cov-len:4/floor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0404 [0.0099, 0.0708] | 0.1326 [0.0051, 0.2602] | -0.0923 [-0.1902, 0.0057] | 0.2955 [0.0432, 0.5479] |
| cov-len:4/nofloor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0404 [0.0096, 0.0711] | 0.1326 [0.0051, 0.2602] | -0.0923 [-0.1899, 0.0054] | 0.2955 [0.0432, 0.5479] |
| cov-len:4/nofloor-df | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0405 [0.0096, 0.0714] | 0.1400 [0.0049, 0.2751] | -0.0995 [-0.2046, 0.0057] | 0.2955 [0.0432, 0.5479] |
| cov-range:4/floor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0399 [0.0108, 0.0690] | 0.1622 [0.0031, 0.3214] | -0.1223 [-0.2541, 0.0094] | 0.2955 [0.0432, 0.5479] |
| cov-range-adj:4/floor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0406 [0.0097, 0.0715] | 0.1358 [0.0033, 0.2683] | -0.0952 [-0.1987, 0.0082] | 0.2955 [0.0432, 0.5479] |
| 4/nofloor | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0404 [0.0096, 0.0711] | 0.1326 [0.0051, 0.2602] | -0.0923 [-0.1899, 0.0054] | 0.2955 [0.0432, 0.5479] |
| 4/nofloor-df | 162 | 75 | 0.4630 [0.4170, 0.5090] | 0.0405 [0.0096, 0.0714] | 0.1400 [0.0049, 0.2751] | -0.0995 [-0.2046, 0.0057] | 0.2955 [0.0432, 0.5479] |

### Ha5: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0000 / 63.7886; N=10: 0.0000 / 63.3021; N=20: 0.0000 / 60.7763; N=40: 0.0000 / 60.1642; N=all: 0.0000 / 61.5370 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | 0.7255 (1.0000) | 0.0452 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | 0.9407 (0.5051) | 0.0632 |
| 4/nofloor | 1.0000 | N=6: 0.0000 / 53.1571; N=10: 0.0000 / 56.9718; N=20: 0.0000 / 57.7375; N=40: 0.0000 / 58.6601; N=all: 0.0000 / 56.9175 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0000 / 63.7886; N=10: 0.0000 / 63.3021; N=20: 0.0000 / 60.7763; N=40: 0.0000 / 60.1642; N=all: 0.0000 / 61.5370 | 0 | - | - |

## Hu

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): none.


### Hu: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9634 | 0.0584 [0.0288, 0.0879] | 0.0700 [0.0460, 0.0939] | 0.1134 [0.0414, 0.1854] | -0.0551 [-0.1158, 0.0057] | 0.3014 | -0.0435 [-0.1021, 0.0152] | 0.5232 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9634 | 0.0423 [0.0211, 0.0635] | 0.0637 [0.0503, 0.0771] | 0.1275 [0.0394, 0.2155] | -0.0851 [-0.1637, -0.0066] | 0.3014 | -0.0638 [-0.1391, 0.0116] | 0.5232 | -0.0160 [-0.0264, -0.0056] | 0.1388 | 0.0140 [-0.0123, 0.0404] | 0.6542 |
| cov-len:4/nofloor | 1422 | 0.9634 | 0.0424 [0.0212, 0.0636] | 0.0624 [0.0487, 0.0760] | 0.1276 [0.0395, 0.2156] | -0.0851 [-0.1639, -0.0064] | 0.3014 | -0.0652 [-0.1442, 0.0139] | 0.5232 | -0.0160 [-0.0263, -0.0057] | 0.1388 | 0.0141 [-0.0123, 0.0405] | 0.6542 |
| cov-len:4/nofloor-df | 1422 | 0.9634 | 0.0395 [0.0219, 0.0571] | 0.0623 [0.0514, 0.0732] | 0.1297 [0.0412, 0.2182] | -0.0903 [-0.1741, -0.0064] | 0.3014 | -0.0675 [-0.1483, 0.0134] | 0.5232 | -0.0189 [-0.0309, -0.0069] | 0.1388 | 0.0163 [-0.0119, 0.0445] | 0.6542 |
| cov-range:4/floor | 1422 | 0.9634 | 0.0363 [0.0247, 0.0479] | 0.0644 [0.0591, 0.0697] | 0.1366 [0.0533, 0.2198] | -0.1003 [-0.1835, -0.0170] | 0.2822 | -0.0722 [-0.1557, 0.0114] | 0.5232 | -0.0221 [-0.0402, -0.0039] | 0.1388 | 0.0231 [-0.0074, 0.0537] | 0.4964 |
| cov-range-adj:4/floor | 1422 | 0.9634 | 0.0392 [0.0214, 0.0570] | 0.0606 [0.0497, 0.0716] | 0.1257 [0.0408, 0.2106] | -0.0865 [-0.1667, -0.0063] | 0.3014 | -0.0651 [-0.1444, 0.0143] | 0.5232 | -0.0192 [-0.0309, -0.0074] | 0.1388 | 0.0123 [-0.0093, 0.0338] | 0.6542 |
| 4/nofloor | 1422 | 0.9634 | 0.0584 [0.0288, 0.0881] | 0.0699 [0.0461, 0.0938] | 0.1135 [0.0416, 0.1853] | -0.0550 [-0.1157, 0.0056] | 0.3014 | -0.0435 [-0.1024, 0.0153] | 0.5232 | 0.0001 [-0.0000, 0.0002] | 0.1388 | 0.0000 [-0.0001, 0.0002] | 0.6542 |
| 4/nofloor-df | 1422 | 0.9634 | 0.0564 [0.0312, 0.0817] | 0.0689 [0.0476, 0.0903] | 0.1145 [0.0429, 0.1862] | -0.0581 [-0.1211, 0.0050] | 0.3014 | -0.0456 [-0.1072, 0.0161] | 0.5232 | -0.0019 [-0.0066, 0.0027] | 0.2134 | 0.0011 [0.0004, 0.0018] | 0.1666 |

all - ref: cov-len:4/floor -0.0063 [-0.0236, 0.0111] (Holm 1.0000); cov-len:4/nofloor -0.0076 [-0.0192, 0.0040] (Holm 0.6407); cov-len:4/nofloor-df -0.0077 [-0.0221, 0.0067] (Holm 0.7425); cov-range:4/floor -0.0056 [-0.0248, 0.0136] (Holm 1.0000); cov-range-adj:4/floor -0.0093 [-0.0223, 0.0037] (Holm 0.6352); 4/nofloor -0.0000 [-0.0004, 0.0003] (Holm 1.0000); 4/nofloor-df -0.0010 [-0.0045, 0.0024] (Holm 1.0000)

Holm families (split all): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hu: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7160 | 0.0602 [0.0370, 0.0833] | 0.0721 [0.0096, 0.1347] | 0.1029 [-0.0579, 0.2637] | -0.0427 [-0.1863, 0.1009] | 0.9411 | -0.0308 [-0.1317, 0.0702] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7160 | 0.0623 [0.0285, 0.0961] | 0.0769 [0.0455, 0.1082] | 0.1112 [-0.0033, 0.2257] | -0.0488 [-0.1362, 0.0385] | 0.8805 | -0.0343 [-0.1179, 0.0493] | 1.0000 | 0.0022 [-0.0112, 0.0155] | 1.0000 | 0.0083 [-0.0651, 0.0816] | 1.0000 |
| cov-len:4/nofloor | 162 | 0.7160 | 0.0623 [0.0285, 0.0962] | 0.0769 [0.0454, 0.1084] | 0.1112 [-0.0033, 0.2257] | -0.0488 [-0.1361, 0.0384] | 0.8805 | -0.0342 [-0.1177, 0.0493] | 1.0000 | 0.0022 [-0.0112, 0.0155] | 1.0000 | 0.0083 [-0.0651, 0.0816] | 1.0000 (identical to cov-len:4/floor) |
| cov-len:4/nofloor-df | 162 | 0.7160 | 0.0637 [0.0275, 0.0998] | 0.0790 [0.0473, 0.1107] | 0.1143 [-0.0006, 0.2292] | -0.0506 [-0.1362, 0.0349] | 0.8805 | -0.0353 [-0.1194, 0.0487] | 1.0000 | 0.0035 [-0.0115, 0.0185] | 1.0000 | 0.0114 [-0.0610, 0.0838] | 1.0000 |
| cov-range:4/floor | 162 | 0.7160 | 0.0680 [0.0275, 0.1085] | 0.0844 [0.0538, 0.1151] | 0.1233 [0.0102, 0.2364] | -0.0553 [-0.1391, 0.0285] | 0.8397 | -0.0389 [-0.1216, 0.0439] | 1.0000 | 0.0078 [-0.0118, 0.0275] | 1.0000 | 0.0204 [-0.0464, 0.0872] | 1.0000 |
| cov-range-adj:4/floor | 162 | 0.7160 | 0.0619 [0.0282, 0.0956] | 0.0764 [0.0405, 0.1123] | 0.1071 [-0.0187, 0.2329] | -0.0452 [-0.1414, 0.0509] | 0.8805 | -0.0307 [-0.1212, 0.0597] | 1.0000 | 0.0017 [-0.0091, 0.0126] | 1.0000 | 0.0042 [-0.0553, 0.0637] | 1.0000 |
| 4/nofloor | 162 | 0.7160 | 0.0602 [0.0373, 0.0831] | 0.0721 [0.0097, 0.1345] | 0.1029 [-0.0579, 0.2637] | -0.0427 [-0.1866, 0.1011] | 0.9411 | -0.0308 [-0.1319, 0.0703] | 1.0000 | 0.0000 [-0.0002, 0.0002] | 1.0000 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 162 | 0.7160 | 0.0613 [0.0374, 0.0851] | 0.0734 [0.0127, 0.1341] | 0.1055 [-0.0559, 0.2669] | -0.0442 [-0.1868, 0.0984] | 0.9411 | -0.0321 [-0.1344, 0.0702] | 1.0000 | 0.0011 [-0.0004, 0.0026] | 0.5829 | 0.0026 [0.0005, 0.0047] | 0.1686 |

all - ref: cov-len:4/floor 0.0047 [-0.0265, 0.0360] (Holm 1.0000); cov-len:4/nofloor 0.0048 [-0.0262, 0.0359] (Holm 1.0000); cov-len:4/nofloor-df 0.0069 [-0.0240, 0.0378] (Holm 1.0000); cov-range:4/floor 0.0123 [-0.0196, 0.0442] (Holm 1.0000); cov-range-adj:4/floor 0.0042 [-0.0225, 0.0310] (Holm 1.0000); 4/nofloor -0.0000 [-0.0002, 0.0002] (Holm 1.0000); 4/nofloor-df 0.0013 [-0.0017, 0.0043] (Holm 1.0000)

Holm families (split first): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 5; cov-len:4/nofloor identical to cov-len:4/floor; zero (left out): 4/nofloor.

### Hu: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9952 | 0.0581 [0.0257, 0.0906] | 0.0697 [0.0487, 0.0907] | 0.1148 [0.0517, 0.1779] | -0.0566 [-0.1164, 0.0031] | 0.2789 | -0.0451 [-0.1039, 0.0137] | 0.4816 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9952 | 0.0398 [0.0168, 0.0628] | 0.0620 [0.0509, 0.0731] | 0.1296 [0.0443, 0.2148] | -0.0898 [-0.1702, -0.0094] | 0.2789 | -0.0676 [-0.1423, 0.0072] | 0.4816 | -0.0184 [-0.0287, -0.0080] | 0.1163 | 0.0148 [-0.0107, 0.0403] | 0.5330 |
| cov-len:4/nofloor | 1260 | 0.9952 | 0.0399 [0.0168, 0.0629] | 0.0605 [0.0488, 0.0722] | 0.1297 [0.0443, 0.2150] | -0.0898 [-0.1705, -0.0092] | 0.2789 | -0.0692 [-0.1483, 0.0100] | 0.4816 | -0.0183 [-0.0286, -0.0080] | 0.1163 | 0.0149 [-0.0107, 0.0404] | 0.5330 |
| cov-len:4/nofloor-df | 1260 | 0.9952 | 0.0364 [0.0166, 0.0561] | 0.0601 [0.0518, 0.0685] | 0.1317 [0.0458, 0.2176] | -0.0953 [-0.1820, -0.0087] | 0.2789 | -0.0716 [-0.1526, 0.0095] | 0.4816 | -0.0218 [-0.0347, -0.0088] | 0.1163 | 0.0169 [-0.0103, 0.0442] | 0.5330 |
| cov-range:4/floor | 1260 | 0.9952 | 0.0322 [0.0176, 0.0469] | 0.0618 [0.0566, 0.0671] | 0.1383 [0.0572, 0.2193] | -0.1060 [-0.1935, -0.0186] | 0.2789 | -0.0764 [-0.1615, 0.0086] | 0.4816 | -0.0259 [-0.0460, -0.0058] | 0.1163 | 0.0235 [-0.0050, 0.0520] | 0.4267 |
| cov-range-adj:4/floor | 1260 | 0.9952 | 0.0363 [0.0169, 0.0557] | 0.0586 [0.0500, 0.0673] | 0.1281 [0.0475, 0.2086] | -0.0918 [-0.1730, -0.0106] | 0.2789 | -0.0695 [-0.1483, 0.0093] | 0.4816 | -0.0218 [-0.0353, -0.0084] | 0.1163 | 0.0133 [-0.0070, 0.0336] | 0.5330 |
| 4/nofloor | 1260 | 0.9952 | 0.0582 [0.0257, 0.0908] | 0.0697 [0.0486, 0.0907] | 0.1148 [0.0519, 0.1778] | -0.0566 [-0.1162, 0.0030] | 0.2789 | -0.0451 [-0.1041, 0.0139] | 0.4816 | 0.0001 [-0.0000, 0.0002] | 0.1195 | 0.0000 [-0.0001, 0.0002] | 0.5330 |
| 4/nofloor-df | 1260 | 0.9952 | 0.0558 [0.0282, 0.0834] | 0.0684 [0.0496, 0.0872] | 0.1157 [0.0531, 0.1783] | -0.0599 [-0.1210, 0.0013] | 0.2789 | -0.0473 [-0.1087, 0.0141] | 0.4816 | -0.0023 [-0.0078, 0.0031] | 0.2052 | 0.0009 [0.0001, 0.0017] | 0.2651 |

all - ref: cov-len:4/floor -0.0077 [-0.0261, 0.0107] (Holm 0.8141); cov-len:4/nofloor -0.0092 [-0.0205, 0.0021] (Holm 0.4372); cov-len:4/nofloor-df -0.0095 [-0.0237, 0.0046] (Holm 0.5068); cov-range:4/floor -0.0079 [-0.0260, 0.0103] (Holm 0.8141); cov-range-adj:4/floor -0.0111 [-0.0235, 0.0013] (Holm 0.4293); 4/nofloor -0.0000 [-0.0004, 0.0004] (Holm 0.9206); 4/nofloor-df -0.0013 [-0.0050, 0.0023] (Holm 0.8141)

Holm families (split rev): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hu: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9747 | 0.0563 [0.0465, 0.0661] | 0.0821 [0.0702, 0.0940] | 0.1538 [0.0489, 0.2586] | -0.0974 [-0.2056, 0.0107] | 0.3175 | -0.0717 [-0.1734, 0.0301] | 0.6295 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9747 | 0.0462 [0.0328, 0.0596] | 0.0891 [0.0814, 0.0967] | 0.1866 [0.0527, 0.3205] | -0.1404 [-0.2785, -0.0022] | 0.3175 | -0.0975 [-0.2317, 0.0368] | 0.6295 | -0.0101 [-0.0139, -0.0063] | 0.0373 | 0.0328 [0.0016, 0.0640] | 0.1617 |
| cov-len:4/nofloor | 474 | 0.9747 | 0.0463 [0.0331, 0.0595] | 0.0892 [0.0813, 0.0970] | 0.1866 [0.0526, 0.3206] | -0.1403 [-0.2783, -0.0023] | 0.3175 | -0.0975 [-0.2317, 0.0368] | 0.6295 | -0.0100 [-0.0138, -0.0063] | 0.0373 | 0.0329 [0.0017, 0.0641] | 0.1617 |
| cov-len:4/nofloor-df | 474 | 0.9747 | 0.0453 [0.0354, 0.0552] | 0.0897 [0.0822, 0.0971] | 0.1912 [0.0560, 0.3263] | -0.1459 [-0.2859, -0.0059] | 0.3175 | -0.1015 [-0.2395, 0.0365] | 0.6295 | -0.0110 [-0.0117, -0.0103] | 0.0015 | 0.0374 [0.0040, 0.0708] | 0.1617 |
| cov-range:4/floor | 474 | 0.9747 | 0.0430 [0.0337, 0.0523] | 0.0960 [0.0836, 0.1085] | 0.2080 [0.0753, 0.3407] | -0.1650 [-0.3059, -0.0241] | 0.2976 | -0.1120 [-0.2558, 0.0318] | 0.6295 | -0.0133 [-0.0186, -0.0080] | 0.0373 | 0.0543 [0.0162, 0.0923] | 0.1530 |
| cov-range-adj:4/floor | 474 | 0.9747 | 0.0451 [0.0333, 0.0569] | 0.0893 [0.0836, 0.0950] | 0.1870 [0.0586, 0.3154] | -0.1419 [-0.2766, -0.0073] | 0.3175 | -0.0977 [-0.2288, 0.0334] | 0.6295 | -0.0112 [-0.0139, -0.0086] | 0.0176 | 0.0332 [0.0083, 0.0581] | 0.1530 |
| 4/nofloor | 474 | 0.9747 | 0.0564 [0.0465, 0.0663] | 0.0821 [0.0699, 0.0944] | 0.1538 [0.0489, 0.2587] | -0.0974 [-0.2054, 0.0107] | 0.3175 | -0.0716 [-0.1734, 0.0301] | 0.6295 | 0.0001 [-0.0001, 0.0002] | 0.4566 | 0.0000 [-0.0000, 0.0001] | 0.4291 |
| 4/nofloor-df | 474 | 0.9747 | 0.0547 [0.0483, 0.0611] | 0.0826 [0.0726, 0.0925] | 0.1570 [0.0514, 0.2626] | -0.1023 [-0.2125, 0.0079] | 0.3175 | -0.0744 [-0.1805, 0.0317] | 0.6295 | -0.0016 [-0.0066, 0.0034] | 0.4566 | 0.0032 [0.0013, 0.0051] | 0.1259 |

all - ref: cov-len:4/floor 0.0070 [0.0022, 0.0118] (Holm 0.1566); cov-len:4/nofloor 0.0071 [0.0024, 0.0117] (Holm 0.1566); cov-len:4/nofloor-df 0.0076 [0.0006, 0.0145] (Holm 0.2135); cov-range:4/floor 0.0140 [0.0004, 0.0275] (Holm 0.2135); cov-range-adj:4/floor 0.0072 [-0.0013, 0.0157] (Holm 0.2135); 4/nofloor 0.0000 [-0.0003, 0.0004] (Holm 1.0000); 4/nofloor-df 0.0005 [-0.0033, 0.0043] (Holm 1.0000)

Holm families (split n1): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hu: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9578 | 0.0618 [0.0189, 0.1048] | 0.0688 [0.0433, 0.0943] | 0.1074 [0.0256, 0.1892] | -0.0456 [-0.1019, 0.0108] | 0.2885 | -0.0386 [-0.0979, 0.0207] | 0.4972 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9578 | 0.0439 [0.0144, 0.0735] | 0.0592 [0.0443, 0.0742] | 0.1212 [0.0315, 0.2109] | -0.0773 [-0.1469, -0.0076] | 0.2885 | -0.0620 [-0.1413, 0.0174] | 0.4972 | -0.0179 [-0.0315, -0.0043] | 0.2074 | 0.0138 [0.0048, 0.0228] | 0.1492 |
| cov-len:4/nofloor | 474 | 0.9578 | 0.0441 [0.0148, 0.0734] | 0.0581 [0.0478, 0.0684] | 0.1214 [0.0318, 0.2109] | -0.0773 [-0.1470, -0.0075] | 0.2885 | -0.0633 [-0.1433, 0.0167] | 0.4972 | -0.0177 [-0.0315, -0.0039] | 0.2074 | 0.0140 [0.0051, 0.0229] | 0.1492 |
| cov-len:4/nofloor-df | 474 | 0.9578 | 0.0393 [0.0195, 0.0590] | 0.0566 [0.0494, 0.0637] | 0.1234 [0.0352, 0.2115] | -0.0841 [-0.1615, -0.0067] | 0.2885 | -0.0668 [-0.1479, 0.0142] | 0.4972 | -0.0226 [-0.0460, 0.0008] | 0.2544 | 0.0160 [0.0050, 0.0270] | 0.1492 |
| cov-range:4/floor | 474 | 0.9578 | 0.0353 [0.0231, 0.0476] | 0.0583 [0.0536, 0.0630] | 0.1269 [0.0467, 0.2070] | -0.0915 [-0.1662, -0.0169] | 0.2730 | -0.0686 [-0.1444, 0.0073] | 0.4816 | -0.0265 [-0.0573, 0.0042] | 0.2544 | 0.0195 [-0.0036, 0.0426] | 0.2050 |
| cov-range-adj:4/floor | 474 | 0.9578 | 0.0382 [0.0186, 0.0578] | 0.0541 [0.0488, 0.0595] | 0.1172 [0.0344, 0.2001] | -0.0790 [-0.1525, -0.0056] | 0.2885 | -0.0631 [-0.1409, 0.0147] | 0.4972 | -0.0236 [-0.0475, 0.0002] | 0.2544 | 0.0098 [0.0020, 0.0177] | 0.1492 |
| 4/nofloor | 474 | 0.9578 | 0.0619 [0.0192, 0.1047] | 0.0687 [0.0436, 0.0939] | 0.1075 [0.0260, 0.1889] | -0.0455 [-0.1017, 0.0107] | 0.2885 | -0.0387 [-0.0983, 0.0208] | 0.4972 | 0.0001 [-0.0001, 0.0004] | 0.2842 | 0.0001 [-0.0003, 0.0005] | 1.0000 |
| 4/nofloor-df | 474 | 0.9578 | 0.0595 [0.0199, 0.0991] | 0.0666 [0.0439, 0.0893] | 0.1068 [0.0281, 0.1856] | -0.0473 [-0.1036, 0.0090] | 0.2885 | -0.0403 [-0.1002, 0.0197] | 0.4972 | -0.0023 [-0.0066, 0.0019] | 0.2842 | -0.0006 [-0.0042, 0.0031] | 1.0000 |

all - ref: cov-len:4/floor -0.0096 [-0.0340, 0.0149] (Holm 0.7245); cov-len:4/nofloor -0.0107 [-0.0307, 0.0092] (Holm 0.7245); cov-len:4/nofloor-df -0.0123 [-0.0325, 0.0079] (Holm 0.7245); cov-range:4/floor -0.0105 [-0.0343, 0.0133] (Holm 0.7245); cov-range-adj:4/floor -0.0147 [-0.0349, 0.0055] (Holm 0.6215); 4/nofloor -0.0001 [-0.0008, 0.0006] (Holm 0.7245); 4/nofloor-df -0.0022 [-0.0063, 0.0018] (Holm 0.7245)

Holm families (split n2): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hu: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9578 | 0.0570 [0.0182, 0.0957] | 0.0590 [0.0215, 0.0965] | 0.0791 [0.0255, 0.1328] | -0.0222 [-0.0436, -0.0007] | 0.2576 | -0.0202 [-0.0411, 0.0007] | 0.2770 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9578 | 0.0369 [0.0129, 0.0609] | 0.0427 [0.0164, 0.0690] | 0.0746 [0.0269, 0.1223] | -0.0377 [-0.0676, -0.0079] | 0.2576 | -0.0319 [-0.0553, -0.0085] | 0.2230 | -0.0201 [-0.0447, 0.0045] | 0.2760 | -0.0045 [-0.0472, 0.0382] | 1.0000 |
| cov-len:4/nofloor | 474 | 0.9578 | 0.0368 [0.0128, 0.0609] | 0.0398 [0.0115, 0.0681] | 0.0747 [0.0268, 0.1225] | -0.0378 [-0.0683, -0.0074] | 0.2576 | -0.0348 [-0.0678, -0.0019] | 0.2770 | -0.0201 [-0.0442, 0.0039] | 0.2760 | -0.0045 [-0.0473, 0.0384] | 1.0000 |
| cov-len:4/nofloor-df | 474 | 0.9578 | 0.0339 [0.0085, 0.0593] | 0.0406 [0.0178, 0.0634] | 0.0747 [0.0253, 0.1241] | -0.0408 [-0.0774, -0.0041] | 0.2576 | -0.0340 [-0.0640, -0.0040] | 0.2770 | -0.0231 [-0.0406, -0.0055] | 0.2095 | -0.0045 [-0.0463, 0.0374] | 1.0000 |
| cov-range:4/floor | 474 | 0.9578 | 0.0306 [0.0127, 0.0485] | 0.0388 [0.0291, 0.0486] | 0.0748 [0.0269, 0.1227] | -0.0442 [-0.0820, -0.0064] | 0.2576 | -0.0359 [-0.0762, 0.0044] | 0.2770 | -0.0264 [-0.0477, -0.0050] | 0.2095 | -0.0043 [-0.0369, 0.0282] | 1.0000 |
| cov-range-adj:4/floor | 474 | 0.9578 | 0.0344 [0.0095, 0.0592] | 0.0385 [0.0142, 0.0627] | 0.0728 [0.0211, 0.1245] | -0.0385 [-0.0730, -0.0040] | 0.2576 | -0.0344 [-0.0679, -0.0008] | 0.2770 | -0.0226 [-0.0407, -0.0046] | 0.2095 | -0.0063 [-0.0401, 0.0275] | 1.0000 |
| 4/nofloor | 474 | 0.9578 | 0.0570 [0.0181, 0.0959] | 0.0590 [0.0218, 0.0961] | 0.0792 [0.0255, 0.1329] | -0.0221 [-0.0435, -0.0008] | 0.2576 | -0.0202 [-0.0416, 0.0013] | 0.2770 | 0.0000 [-0.0001, 0.0002] | 0.5486 | 0.0000 [-0.0001, 0.0001] | 1.0000 |
| 4/nofloor-df | 474 | 0.9578 | 0.0551 [0.0215, 0.0886] | 0.0576 [0.0238, 0.0915] | 0.0797 [0.0258, 0.1336] | -0.0246 [-0.0522, 0.0029] | 0.2576 | -0.0221 [-0.0478, 0.0036] | 0.2770 | -0.0019 [-0.0074, 0.0036] | 0.5486 | 0.0006 [-0.0023, 0.0034] | 1.0000 |

all - ref: cov-len:4/floor -0.0163 [-0.0455, 0.0130] (Holm 0.4402); cov-len:4/nofloor -0.0192 [-0.0356, -0.0027] (Holm 0.2631); cov-len:4/nofloor-df -0.0183 [-0.0434, 0.0068] (Holm 0.4402); cov-range:4/floor -0.0201 [-0.0486, 0.0083] (Holm 0.4402); cov-range-adj:4/floor -0.0205 [-0.0383, -0.0027] (Holm 0.2631); 4/nofloor 0.0000 [-0.0005, 0.0005] (Holm 0.9951); 4/nofloor-df -0.0013 [-0.0051, 0.0025] (Holm 0.5433)

Holm families (split n3): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hu: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0608 [0.0439, 0.0777] | 0.1227 [-0.0935, 0.3389] | -0.0619 [-0.2719, 0.1481] | 0.3492 [0.2477, 0.4507] |
| cov-len:4/floor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0546 [0.0241, 0.0851] | 0.1241 [0.0000, 0.2481] | -0.0695 [-0.1988, 0.0597] | 0.3492 [0.2477, 0.4507] |
| cov-len:4/nofloor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0546 [0.0242, 0.0850] | 0.1241 [0.0000, 0.2481] | -0.0695 [-0.1985, 0.0595] | 0.3492 [0.2477, 0.4507] |
| cov-len:4/nofloor-df | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0550 [0.0256, 0.0844] | 0.1270 [0.0040, 0.2501] | -0.0721 [-0.1991, 0.0550] | 0.3492 [0.2477, 0.4507] |
| cov-range:4/floor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0566 [0.0259, 0.0874] | 0.1352 [0.0154, 0.2550] | -0.0786 [-0.2046, 0.0475] | 0.3492 [0.2477, 0.4507] |
| cov-range-adj:4/floor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0541 [0.0249, 0.0833] | 0.1188 [-0.0192, 0.2567] | -0.0647 [-0.2059, 0.0766] | 0.3492 [0.2477, 0.4507] |
| 4/nofloor | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0608 [0.0442, 0.0775] | 0.1227 [-0.0935, 0.3389] | -0.0619 [-0.2722, 0.1484] | 0.3492 [0.2477, 0.4507] |
| 4/nofloor-df | 162 | 116 | 0.7160 [0.6458, 0.7863] | 0.0610 [0.0438, 0.0782] | 0.1250 [-0.0894, 0.3393] | -0.0640 [-0.2726, 0.1447] | 0.3492 [0.2477, 0.4507] |

### Hu: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0000 / 7.5451 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0000 / 7.5451 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0012 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0003 / 7.5451 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0006 / 8.5133; N=10: 0.0000 / 8.3876; N=20: 0.0000 / 8.0237; N=40: 0.0000 / 8.1049; N=all: 0.0001 / 8.2044 | 0 | 1.0000 (0.0000) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0000 / 7.5451 | 0 | 0.7205 (1.0000) | 0.0450 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0000 / 7.5451 | 0 | 0.9407 (0.4962) | 0.0631 |
| 4/nofloor | 1.0000 | N=6: 0.0012 / 7.0944; N=10: 0.0000 / 7.5489; N=20: 0.0000 / 7.6225; N=40: 0.0000 / 7.9023; N=all: 0.0003 / 7.5451 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0006 / 8.5133; N=10: 0.0000 / 8.3876; N=20: 0.0000 / 8.0237; N=40: 0.0000 / 8.1049; N=all: 0.0001 / 8.2044 | 0 | - | - |

## Hw

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): none.


### Hw: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9459 | 0.0560 [0.0297, 0.0823] | 0.0616 [0.0436, 0.0795] | 0.1210 [0.0337, 0.2084] | -0.0651 [-0.1297, -0.0004] | 0.3707 | -0.0594 [-0.1349, 0.0161] | 0.5815 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9459 | 0.0350 [0.0310, 0.0390] | 0.0541 [0.0501, 0.0580] | 0.1216 [0.0244, 0.2188] | -0.0866 [-0.1822, 0.0091] | 0.3707 | -0.0675 [-0.1635, 0.0285] | 0.5815 | -0.0210 [-0.0448, 0.0028] | 0.4210 | 0.0006 [-0.0147, 0.0159] | 1.0000 |
| cov-len:4/nofloor | 1422 | 0.9459 | 0.0350 [0.0310, 0.0391] | 0.0541 [0.0505, 0.0578] | 0.1216 [0.0248, 0.2183] | -0.0865 [-0.1818, 0.0088] | 0.3707 | -0.0674 [-0.1633, 0.0285] | 0.5815 | -0.0209 [-0.0448, 0.0029] | 0.4210 | 0.0005 [-0.0146, 0.0157] | 1.0000 |
| cov-len:4/nofloor-df | 1422 | 0.9459 | 0.0352 [0.0304, 0.0400] | 0.0552 [0.0513, 0.0591] | 0.1242 [0.0267, 0.2217] | -0.0891 [-0.1847, 0.0066] | 0.3707 | -0.0690 [-0.1655, 0.0274] | 0.5815 | -0.0208 [-0.0443, 0.0027] | 0.4210 | 0.0032 [-0.0140, 0.0204] | 1.0000 |
| cov-range:4/floor | 1422 | 0.9459 | 0.0352 [0.0311, 0.0393] | 0.0591 [0.0564, 0.0617] | 0.1361 [0.0317, 0.2406] | -0.1010 [-0.2030, 0.0011] | 0.3707 | -0.0771 [-0.1801, 0.0259] | 0.5815 | -0.0208 [-0.0440, 0.0025] | 0.4210 | 0.0151 [-0.0100, 0.0403] | 0.8567 |
| cov-range-adj:4/floor | 1422 | 0.9459 | 0.0346 [0.0307, 0.0385] | 0.0538 [0.0495, 0.0582] | 0.1216 [0.0249, 0.2183] | -0.0870 [-0.1818, 0.0078] | 0.3707 | -0.0678 [-0.1624, 0.0269] | 0.5815 | -0.0214 [-0.0450, 0.0023] | 0.4210 | 0.0006 [-0.0172, 0.0184] | 1.0000 |
| 4/nofloor | 1422 | 0.9459 | 0.0563 [0.0297, 0.0829] | 0.0627 [0.0426, 0.0829] | 0.1214 [0.0350, 0.2078] | -0.0650 [-0.1287, -0.0013] | 0.3707 | -0.0586 [-0.1307, 0.0134] | 0.5815 | 0.0004 [-0.0005, 0.0012] | 0.4210 | 0.0003 [-0.0013, 0.0020] | 1.0000 |
| 4/nofloor-df | 1422 | 0.9459 | 0.0556 [0.0297, 0.0815] | 0.0615 [0.0441, 0.0789] | 0.1229 [0.0350, 0.2109] | -0.0673 [-0.1320, -0.0027] | 0.3707 | -0.0614 [-0.1381, 0.0152] | 0.5815 | -0.0004 [-0.0009, 0.0001] | 0.4210 | 0.0019 [-0.0023, 0.0061] | 1.0000 |

all - ref: cov-len:4/floor -0.0075 [-0.0224, 0.0074] (Holm 1.0000); cov-len:4/nofloor -0.0074 [-0.0227, 0.0079] (Holm 1.0000); cov-len:4/nofloor-df -0.0064 [-0.0215, 0.0087] (Holm 1.0000); cov-range:4/floor -0.0025 [-0.0181, 0.0130] (Holm 1.0000); cov-range-adj:4/floor -0.0077 [-0.0219, 0.0064] (Holm 1.0000); 4/nofloor 0.0011 [-0.0014, 0.0036] (Holm 1.0000); 4/nofloor-df -0.0001 [-0.0014, 0.0012] (Holm 1.0000)

Holm families (split all): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6296 | 0.0504 [0.0401, 0.0607] | 0.0606 [0.0342, 0.0870] | 0.1051 [0.0528, 0.1574] | -0.0547 [-0.1060, -0.0034] | 0.1252 | -0.0445 [-0.1194, 0.0304] | 0.5244 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6296 | 0.0456 [0.0208, 0.0703] | 0.0618 [0.0161, 0.1075] | 0.1058 [0.0869, 0.1247] | -0.0603 [-0.0983, -0.0222] | 0.1252 | -0.0440 [-0.1032, 0.0151] | 0.5244 | -0.0049 [-0.0227, 0.0130] | 1.0000 | 0.0007 [-0.0327, 0.0341] | 1.0000 |
| cov-len:4/nofloor | 162 | 0.6296 | 0.0455 [0.0209, 0.0702] | 0.0618 [0.0160, 0.1076] | 0.1057 [0.0869, 0.1245] | -0.0602 [-0.0982, -0.0221] | 0.1252 | -0.0439 [-0.1031, 0.0152] | 0.5244 | -0.0049 [-0.0228, 0.0131] | 1.0000 | 0.0006 [-0.0329, 0.0341] | 1.0000 |
| cov-len:4/nofloor-df | 162 | 0.6296 | 0.0464 [0.0185, 0.0743] | 0.0635 [0.0141, 0.1129] | 0.1097 [0.0926, 0.1268] | -0.0633 [-0.0989, -0.0276] | 0.1170 | -0.0462 [-0.1039, 0.0115] | 0.5244 | -0.0040 [-0.0245, 0.0165] | 1.0000 | 0.0046 [-0.0312, 0.0404] | 1.0000 |
| cov-range:4/floor | 162 | 0.6296 | 0.0504 [0.0197, 0.0812] | 0.0707 [0.0173, 0.1242] | 0.1228 [0.1058, 0.1398] | -0.0724 [-0.1071, -0.0377] | 0.0973 | -0.0521 [-0.1119, 0.0078] | 0.5162 | 0.0000 [-0.0225, 0.0225] | 1.0000 | 0.0177 [-0.0192, 0.0546] | 1.0000 |
| cov-range-adj:4/floor | 162 | 0.6296 | 0.0449 [0.0213, 0.0685] | 0.0609 [0.0165, 0.1053] | 0.1047 [0.0827, 0.1267] | -0.0598 [-0.1025, -0.0170] | 0.1252 | -0.0438 [-0.1070, 0.0194] | 0.5244 | -0.0055 [-0.0230, 0.0120] | 1.0000 | -0.0004 [-0.0324, 0.0316] | 1.0000 |
| 4/nofloor | 162 | 0.6296 | 0.0506 [0.0413, 0.0598] | 0.0608 [0.0344, 0.0871] | 0.1053 [0.0536, 0.1570] | -0.0547 [-0.1059, -0.0035] | 0.1252 | -0.0445 [-0.1191, 0.0301] | 0.5244 | 0.0002 [-0.0009, 0.0013] | 1.0000 | 0.0002 [-0.0007, 0.0011] | 1.0000 |
| 4/nofloor-df | 162 | 0.6296 | 0.0510 [0.0401, 0.0619] | 0.0613 [0.0328, 0.0899] | 0.1071 [0.0594, 0.1547] | -0.0561 [-0.1034, -0.0088] | 0.1252 | -0.0457 [-0.1181, 0.0266] | 0.5244 | 0.0006 [-0.0002, 0.0015] | 0.5817 | 0.0020 [-0.0026, 0.0066] | 1.0000 |

all - ref: cov-len:4/floor 0.0012 [-0.0209, 0.0233] (Holm 1.0000); cov-len:4/nofloor 0.0012 [-0.0210, 0.0233] (Holm 1.0000); cov-len:4/nofloor-df 0.0029 [-0.0230, 0.0288] (Holm 1.0000); cov-range:4/floor 0.0101 [-0.0191, 0.0393] (Holm 1.0000); cov-range-adj:4/floor 0.0003 [-0.0205, 0.0211] (Holm 1.0000); 4/nofloor 0.0002 [-0.0002, 0.0006] (Holm 1.0000); 4/nofloor-df 0.0007 [-0.0014, 0.0029] (Holm 1.0000)

Holm families (split first): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9865 | 0.0567 [0.0257, 0.0877] | 0.0617 [0.0409, 0.0825] | 0.1231 [0.0254, 0.2207] | -0.0664 [-0.1361, 0.0034] | 0.4154 | -0.0614 [-0.1419, 0.0192] | 0.6148 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9865 | 0.0336 [0.0282, 0.0391] | 0.0531 [0.0466, 0.0596] | 0.1236 [0.0141, 0.2331] | -0.0900 [-0.1947, 0.0147] | 0.4154 | -0.0705 [-0.1736, 0.0325] | 0.6148 | -0.0231 [-0.0487, 0.0026] | 0.3695 | 0.0005 [-0.0140, 0.0150] | 1.0000 |
| cov-len:4/nofloor | 1260 | 0.9865 | 0.0337 [0.0283, 0.0391] | 0.0532 [0.0471, 0.0592] | 0.1236 [0.0146, 0.2326] | -0.0899 [-0.1943, 0.0144] | 0.4154 | -0.0704 [-0.1734, 0.0325] | 0.6148 | -0.0230 [-0.0488, 0.0028] | 0.3695 | 0.0005 [-0.0137, 0.0148] | 1.0000 |
| cov-len:4/nofloor-df | 1260 | 0.9865 | 0.0337 [0.0272, 0.0402] | 0.0541 [0.0474, 0.0608] | 0.1261 [0.0156, 0.2366] | -0.0924 [-0.1974, 0.0126] | 0.4154 | -0.0720 [-0.1758, 0.0318] | 0.6148 | -0.0230 [-0.0478, 0.0018] | 0.3695 | 0.0030 [-0.0136, 0.0196] | 1.0000 |
| cov-range:4/floor | 1260 | 0.9865 | 0.0332 [0.0264, 0.0401] | 0.0576 [0.0502, 0.0650] | 0.1379 [0.0191, 0.2566] | -0.1046 [-0.2169, 0.0076] | 0.4154 | -0.0803 [-0.1919, 0.0313] | 0.6148 | -0.0235 [-0.0476, 0.0007] | 0.3695 | 0.0148 [-0.0113, 0.0408] | 0.9420 |
| cov-range-adj:4/floor | 1260 | 0.9865 | 0.0333 [0.0280, 0.0386] | 0.0529 [0.0457, 0.0602] | 0.1238 [0.0155, 0.2321] | -0.0905 [-0.1940, 0.0130] | 0.4154 | -0.0708 [-0.1720, 0.0303] | 0.6148 | -0.0234 [-0.0492, 0.0023] | 0.3695 | 0.0007 [-0.0157, 0.0172] | 1.0000 |
| 4/nofloor | 1260 | 0.9865 | 0.0571 [0.0259, 0.0883] | 0.0630 [0.0396, 0.0864] | 0.1234 [0.0268, 0.2200] | -0.0664 [-0.1351, 0.0024] | 0.4154 | -0.0605 [-0.1371, 0.0161] | 0.6148 | 0.0004 [-0.0005, 0.0013] | 0.3695 | 0.0004 [-0.0015, 0.0022] | 1.0000 |
| 4/nofloor-df | 1260 | 0.9865 | 0.0562 [0.0255, 0.0868] | 0.0615 [0.0415, 0.0815] | 0.1250 [0.0263, 0.2236] | -0.0688 [-0.1390, 0.0014] | 0.4154 | -0.0634 [-0.1456, 0.0188] | 0.6148 | -0.0005 [-0.0011, 0.0001] | 0.3695 | 0.0019 [-0.0022, 0.0060] | 1.0000 |

all - ref: cov-len:4/floor -0.0086 [-0.0233, 0.0060] (Holm 0.8021); cov-len:4/nofloor -0.0085 [-0.0237, 0.0066] (Holm 0.8021); cov-len:4/nofloor-df -0.0076 [-0.0222, 0.0070] (Holm 0.8021); cov-range:4/floor -0.0041 [-0.0196, 0.0113] (Holm 0.8021); cov-range-adj:4/floor -0.0088 [-0.0228, 0.0052] (Holm 0.8021); 4/nofloor 0.0013 [-0.0015, 0.0040] (Holm 0.8021); 4/nofloor-df -0.0002 [-0.0014, 0.0010] (Holm 0.8021)

Holm families (split rev): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9641 | 0.0655 [0.0360, 0.0950] | 0.0760 [0.0664, 0.0855] | 0.1725 [0.0591, 0.2858] | -0.1069 [-0.1909, -0.0230] | 0.2467 | -0.0965 [-0.2036, 0.0106] | 0.4719 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9641 | 0.0430 [0.0369, 0.0490] | 0.0795 [0.0724, 0.0865] | 0.1856 [0.0447, 0.3265] | -0.1426 [-0.2895, 0.0042] | 0.2467 | -0.1061 [-0.2498, 0.0376] | 0.4719 | -0.0226 [-0.0578, 0.0126] | 0.6251 | 0.0131 [-0.0196, 0.0458] | 0.7581 |
| cov-len:4/nofloor | 474 | 0.9641 | 0.0430 [0.0369, 0.0491] | 0.0794 [0.0723, 0.0865] | 0.1855 [0.0449, 0.3261] | -0.1425 [-0.2891, 0.0042] | 0.2467 | -0.1061 [-0.2496, 0.0374] | 0.4719 | -0.0226 [-0.0578, 0.0127] | 0.6251 | 0.0130 [-0.0195, 0.0455] | 0.7581 |
| cov-len:4/nofloor-df | 474 | 0.9641 | 0.0430 [0.0369, 0.0491] | 0.0811 [0.0743, 0.0879] | 0.1906 [0.0498, 0.3313] | -0.1476 [-0.2943, -0.0008] | 0.2467 | -0.1095 [-0.2536, 0.0347] | 0.4719 | -0.0225 [-0.0578, 0.0127] | 0.6251 | 0.0181 [-0.0148, 0.0510] | 0.7092 |
| cov-range:4/floor | 474 | 0.9641 | 0.0429 [0.0364, 0.0494] | 0.0872 [0.0809, 0.0936] | 0.2100 [0.0665, 0.3535] | -0.1671 [-0.3171, -0.0172] | 0.2467 | -0.1227 [-0.2681, 0.0226] | 0.4719 | -0.0227 [-0.0584, 0.0131] | 0.6251 | 0.0375 [0.0024, 0.0727] | 0.2654 |
| cov-range-adj:4/floor | 474 | 0.9641 | 0.0429 [0.0377, 0.0481] | 0.0793 [0.0723, 0.0863] | 0.1872 [0.0472, 0.3273] | -0.1444 [-0.2895, 0.0008] | 0.2467 | -0.1079 [-0.2498, 0.0339] | 0.4719 | -0.0227 [-0.0569, 0.0116] | 0.6251 | 0.0148 [-0.0177, 0.0472] | 0.7581 |
| 4/nofloor | 474 | 0.9641 | 0.0661 [0.0386, 0.0936] | 0.0760 [0.0667, 0.0853] | 0.1727 [0.0608, 0.2846] | -0.1066 [-0.1911, -0.0221] | 0.2467 | -0.0967 [-0.2027, 0.0094] | 0.4719 | 0.0005 [-0.0014, 0.0025] | 0.6251 | 0.0002 [-0.0014, 0.0018] | 0.7581 |
| 4/nofloor-df | 474 | 0.9641 | 0.0649 [0.0353, 0.0945] | 0.0770 [0.0680, 0.0860] | 0.1765 [0.0609, 0.2921] | -0.1115 [-0.1978, -0.0253] | 0.2467 | -0.0995 [-0.2083, 0.0094] | 0.4719 | -0.0006 [-0.0014, 0.0002] | 0.5289 | 0.0040 [0.0006, 0.0074] | 0.2516 |

all - ref: cov-len:4/floor 0.0035 [-0.0047, 0.0117] (Holm 0.7302); cov-len:4/nofloor 0.0034 [-0.0048, 0.0117] (Holm 0.7302); cov-len:4/nofloor-df 0.0051 [-0.0038, 0.0140] (Holm 0.6589); cov-range:4/floor 0.0113 [0.0039, 0.0187] (Holm 0.1558); cov-range-adj:4/floor 0.0033 [-0.0038, 0.0104] (Holm 0.7302); 4/nofloor 0.0001 [-0.0003, 0.0004] (Holm 0.7302); 4/nofloor-df 0.0010 [-0.0005, 0.0025] (Holm 0.5737)

Holm families (split n1): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9473 | 0.0570 [0.0298, 0.0843] | 0.0598 [0.0327, 0.0869] | 0.1144 [0.0126, 0.2162] | -0.0574 [-0.1325, 0.0177] | 0.5745 | -0.0546 [-0.1331, 0.0239] | 0.6550 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9473 | 0.0331 [0.0317, 0.0345] | 0.0465 [0.0462, 0.0468] | 0.1098 [0.0075, 0.2121] | -0.0767 [-0.1777, 0.0242] | 0.5745 | -0.0633 [-0.1659, 0.0393] | 0.6550 | -0.0239 [-0.0498, 0.0019] | 0.3484 | -0.0046 [-0.0212, 0.0121] | 1.0000 |
| cov-len:4/nofloor | 474 | 0.9473 | 0.0332 [0.0322, 0.0342] | 0.0467 [0.0459, 0.0474] | 0.1099 [0.0082, 0.2117] | -0.0767 [-0.1775, 0.0240] | 0.5745 | -0.0633 [-0.1657, 0.0392] | 0.6550 | -0.0238 [-0.0501, 0.0025] | 0.3484 | -0.0044 [-0.0216, 0.0127] | 1.0000 |
| cov-len:4/nofloor-df | 474 | 0.9473 | 0.0339 [0.0304, 0.0374] | 0.0479 [0.0474, 0.0484] | 0.1122 [0.0081, 0.2163] | -0.0783 [-0.1791, 0.0226] | 0.5745 | -0.0643 [-0.1680, 0.0394] | 0.6550 | -0.0231 [-0.0471, 0.0009] | 0.3484 | -0.0022 [-0.0217, 0.0173] | 1.0000 |
| cov-range:4/floor | 474 | 0.9473 | 0.0340 [0.0294, 0.0386] | 0.0520 [0.0484, 0.0555] | 0.1239 [0.0100, 0.2378] | -0.0899 [-0.1994, 0.0197] | 0.5745 | -0.0719 [-0.1855, 0.0417] | 0.6550 | -0.0230 [-0.0459, -0.0001] | 0.3484 | 0.0095 [-0.0149, 0.0339] | 1.0000 |
| cov-range-adj:4/floor | 474 | 0.9473 | 0.0324 [0.0317, 0.0331] | 0.0467 [0.0440, 0.0493] | 0.1098 [0.0039, 0.2156] | -0.0773 [-0.1827, 0.0280] | 0.5745 | -0.0631 [-0.1665, 0.0403] | 0.6550 | -0.0246 [-0.0513, 0.0021] | 0.3484 | -0.0046 [-0.0296, 0.0203] | 1.0000 |
| 4/nofloor | 474 | 0.9473 | 0.0569 [0.0296, 0.0843] | 0.0617 [0.0279, 0.0954] | 0.1149 [0.0163, 0.2136] | -0.0580 [-0.1299, 0.0139] | 0.5745 | -0.0533 [-0.1232, 0.0167] | 0.6550 | -0.0001 [-0.0006, 0.0004] | 0.7396 | 0.0005 [-0.0033, 0.0044] | 1.0000 |
| 4/nofloor-df | 474 | 0.9473 | 0.0565 [0.0306, 0.0823] | 0.0595 [0.0348, 0.0842] | 0.1158 [0.0152, 0.2165] | -0.0594 [-0.1342, 0.0155] | 0.5745 | -0.0563 [-0.1347, 0.0220] | 0.6550 | -0.0006 [-0.0027, 0.0016] | 0.7396 | 0.0014 [-0.0050, 0.0079] | 1.0000 |

all - ref: cov-len:4/floor -0.0133 [-0.0406, 0.0141] (Holm 1.0000); cov-len:4/nofloor -0.0131 [-0.0409, 0.0146] (Holm 1.0000); cov-len:4/nofloor-df -0.0119 [-0.0388, 0.0149] (Holm 1.0000); cov-range:4/floor -0.0078 [-0.0357, 0.0201] (Holm 1.0000); cov-range-adj:4/floor -0.0132 [-0.0377, 0.0113] (Holm 1.0000); 4/nofloor 0.0018 [-0.0048, 0.0085] (Holm 1.0000); 4/nofloor-df -0.0003 [-0.0027, 0.0021] (Holm 1.0000)

Holm families (split n2): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9262 | 0.0453 [0.0117, 0.0790] | 0.0490 [0.0180, 0.0800] | 0.0762 [0.0269, 0.1255] | -0.0309 [-0.0799, 0.0181] | 0.4797 | -0.0272 [-0.0796, 0.0252] | 0.8344 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9262 | 0.0289 [0.0143, 0.0436] | 0.0363 [0.0173, 0.0552] | 0.0693 [0.0174, 0.1213] | -0.0404 [-0.0869, 0.0061] | 0.4797 | -0.0331 [-0.0850, 0.0189] | 0.8344 | -0.0164 [-0.0355, 0.0028] | 0.4159 | -0.0069 [-0.0114, -0.0023] | 0.1286 |
| cov-len:4/nofloor | 474 | 0.9262 | 0.0289 [0.0140, 0.0438] | 0.0364 [0.0181, 0.0546] | 0.0693 [0.0178, 0.1207] | -0.0403 [-0.0863, 0.0056] | 0.4797 | -0.0329 [-0.0845, 0.0187] | 0.8344 | -0.0164 [-0.0353, 0.0025] | 0.4159 | -0.0070 [-0.0114, -0.0025] | 0.1286 |
| cov-len:4/nofloor-df | 474 | 0.9262 | 0.0286 [0.0137, 0.0435] | 0.0366 [0.0182, 0.0549] | 0.0699 [0.0188, 0.1210] | -0.0413 [-0.0876, 0.0049] | 0.4797 | -0.0333 [-0.0840, 0.0173] | 0.8344 | -0.0168 [-0.0356, 0.0020] | 0.4159 | -0.0063 [-0.0131, 0.0005] | 0.2292 |
| cov-range:4/floor | 474 | 0.9262 | 0.0286 [0.0145, 0.0427] | 0.0380 [0.0210, 0.0550] | 0.0746 [0.0156, 0.1335] | -0.0459 [-0.0966, 0.0048] | 0.4797 | -0.0366 [-0.0918, 0.0187] | 0.8344 | -0.0167 [-0.0363, 0.0029] | 0.4159 | -0.0016 [-0.0225, 0.0192] | 1.0000 |
| cov-range-adj:4/floor | 474 | 0.9262 | 0.0285 [0.0132, 0.0438] | 0.0356 [0.0178, 0.0534] | 0.0679 [0.0187, 0.1170] | -0.0393 [-0.0828, 0.0041] | 0.4797 | -0.0322 [-0.0819, 0.0174] | 0.8344 | -0.0168 [-0.0353, 0.0017] | 0.4159 | -0.0084 [-0.0131, -0.0036] | 0.1171 |
| 4/nofloor | 474 | 0.9262 | 0.0460 [0.0099, 0.0821] | 0.0505 [0.0209, 0.0801] | 0.0765 [0.0255, 0.1275] | -0.0305 [-0.0797, 0.0187] | 0.4797 | -0.0260 [-0.0751, 0.0231] | 0.8344 | 0.0006 [-0.0019, 0.0031] | 0.7831 | 0.0003 [-0.0023, 0.0028] | 1.0000 |
| 4/nofloor-df | 474 | 0.9262 | 0.0454 [0.0104, 0.0803] | 0.0480 [0.0163, 0.0797] | 0.0765 [0.0262, 0.1267] | -0.0311 [-0.0787, 0.0165] | 0.4797 | -0.0284 [-0.0821, 0.0253] | 0.8344 | 0.0000 [-0.0013, 0.0013] | 0.9389 | 0.0003 [-0.0040, 0.0045] | 1.0000 |

all - ref: cov-len:4/floor -0.0127 [-0.0251, -0.0004] (Holm 0.3307); cov-len:4/nofloor -0.0126 [-0.0257, 0.0005] (Holm 0.3307); cov-len:4/nofloor-df -0.0124 [-0.0255, 0.0007] (Holm 0.3307); cov-range:4/floor -0.0110 [-0.0257, 0.0037] (Holm 0.3307); cov-range-adj:4/floor -0.0134 [-0.0270, 0.0003] (Holm 0.3307); 4/nofloor 0.0015 [-0.0022, 0.0052] (Holm 0.4384); 4/nofloor-df -0.0010 [-0.0039, 0.0020] (Holm 0.4384)

Holm families (split n3): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Hw: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0490 [0.0208, 0.0773] | 0.1401 [0.0236, 0.2566] | -0.0911 [-0.2101, 0.0280] | 0.3363 [0.1640, 0.5085] |
| cov-len:4/floor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0470 [0.0147, 0.0793] | 0.1461 [0.0761, 0.2161] | -0.0992 [-0.1954, -0.0029] | 0.3363 [0.1640, 0.5085] |
| cov-len:4/nofloor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0470 [0.0150, 0.0791] | 0.1460 [0.0759, 0.2162] | -0.0990 [-0.1953, -0.0027] | 0.3363 [0.1640, 0.5085] |
| cov-len:4/nofloor-df | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0473 [0.0140, 0.0806] | 0.1512 [0.0835, 0.2190] | -0.1039 [-0.1980, -0.0098] | 0.3363 [0.1640, 0.5085] |
| cov-range:4/floor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0478 [0.0148, 0.0808] | 0.1663 [0.0958, 0.2367] | -0.1185 [-0.2152, -0.0218] | 0.3363 [0.1640, 0.5085] |
| cov-range-adj:4/floor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0468 [0.0151, 0.0786] | 0.1455 [0.0696, 0.2215] | -0.0987 [-0.2021, 0.0047] | 0.3363 [0.1640, 0.5085] |
| 4/nofloor | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0493 [0.0224, 0.0761] | 0.1404 [0.0246, 0.2561] | -0.0911 [-0.2100, 0.0278] | 0.3363 [0.1640, 0.5085] |
| 4/nofloor-df | 162 | 102 | 0.6296 [0.4188, 0.8404] | 0.0491 [0.0227, 0.0756] | 0.1422 [0.0323, 0.2521] | -0.0930 [-0.2059, 0.0199] | 0.3363 [0.1640, 0.5085] |

### Hw: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0000 / 8.1293 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0000 / 8.1293 | 0 | 1.0000 (0.0000) | 0.1638 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0006 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0001 / 8.1293 | 0 | 1.0000 (0.0000) | 0.1638 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0000 / 9.2183; N=10: 0.0000 / 8.8730; N=20: 0.0000 / 8.7994; N=40: 0.0000 / 8.5114; N=all: 0.0000 / 8.8100 | 0 | 1.0000 (0.0000) | 0.1638 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0000 / 8.1293 | 0 | 0.7226 (1.0000) | 0.1177 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0000 / 8.1293 | 0 | 0.9428 (0.4924) | 0.1661 |
| 4/nofloor | 1.0000 | N=6: 0.0006 / 7.6819; N=10: 0.0000 / 7.9857; N=20: 0.0000 / 8.3594; N=40: 0.0000 / 8.2986; N=all: 0.0001 / 8.1293 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0000 / 9.2183; N=10: 0.0000 / 8.8730; N=20: 0.0000 / 8.7994; N=40: 0.0000 / 8.5114; N=all: 0.0000 / 8.8100 | 0 | - | - |

## P

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df.


### P: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9662 | 0.0937 [0.0740, 0.1134] | 0.1280 [0.0817, 0.1743] | 0.2007 [0.1646, 0.2369] | -0.1071 [-0.1616, -0.0525] | 0.0614 | -0.0728 [-0.1522, 0.0067] | 0.2752 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9662 | 0.0937 [0.0740, 0.1134] | 0.1280 [0.0817, 0.1743] | 0.2007 [0.1646, 0.2369] | -0.1071 [-0.1616, -0.0525] | 0.0614 (identical to 4/floor) | -0.0728 [-0.1522, 0.0067] | 0.2752 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1422 | 0.9662 | 0.0939 [0.0739, 0.1138] | 0.1282 [0.0818, 0.1746] | 0.2010 [0.1654, 0.2365] | -0.1071 [-0.1613, -0.0529] | 0.0614 | -0.0728 [-0.1515, 0.0060] | 0.2752 | 0.0002 [-0.0004, 0.0007] | 1.0000 | 0.0002 [-0.0007, 0.0011] | 0.4295 |
| cov-len:4/nofloor-df | 1422 | 0.9662 | 0.0941 [0.0753, 0.1128] | 0.1299 [0.0825, 0.1773] | 0.2064 [0.1672, 0.2457] | -0.1124 [-0.1687, -0.0561] | 0.0614 | -0.0766 [-0.1607, 0.0076] | 0.2752 | 0.0004 [-0.0021, 0.0028] | 1.0000 | 0.0057 [0.0021, 0.0093] | 0.0618 |
| cov-range:4/floor | 1422 | 0.9662 | 0.0922 [0.0712, 0.1133] | 0.1356 [0.0863, 0.1849] | 0.2234 [0.1783, 0.2685] | -0.1312 [-0.1943, -0.0680] | 0.0614 | -0.0878 [-0.1803, 0.0047] | 0.2752 | -0.0014 [-0.0089, 0.0060] | 1.0000 | 0.0227 [0.0115, 0.0338] | 0.0516 |
| cov-range-adj:4/floor | 1422 | 0.9662 | 0.0941 [0.0751, 0.1131] | 0.1280 [0.0804, 0.1757] | 0.1995 [0.1622, 0.2367] | -0.1054 [-0.1587, -0.0520] | 0.0614 | -0.0715 [-0.1528, 0.0099] | 0.2752 | 0.0004 [-0.0033, 0.0041] | 1.0000 | -0.0013 [-0.0035, 0.0009] | 0.2602 |
| 4/nofloor | 1422 | 0.9662 | 0.0939 [0.0739, 0.1138] | 0.1282 [0.0818, 0.1746] | 0.2010 [0.1654, 0.2365] | -0.1071 [-0.1613, -0.0529] | 0.0614 (identical to cov-len:4/nofloor) | -0.0728 [-0.1515, 0.0060] | 0.2752 (identical to cov-len:4/nofloor) | 0.0002 [-0.0004, 0.0007] | 1.0000 (identical to cov-len:4/nofloor) | 0.0002 [-0.0007, 0.0011] | 0.4295 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1422 | 0.9662 | 0.0941 [0.0753, 0.1128] | 0.1299 [0.0825, 0.1773] | 0.2064 [0.1672, 0.2457] | -0.1124 [-0.1687, -0.0561] | 0.0614 (identical to cov-len:4/nofloor-df) | -0.0766 [-0.1607, 0.0076] | 0.2752 (identical to cov-len:4/nofloor-df) | 0.0004 [-0.0021, 0.0028] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0057 [0.0021, 0.0093] | 0.0618 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [0.0000, 0.0004] (Holm 0.0700); cov-len:4/nofloor-df 0.0019 [0.0006, 0.0032] (Holm 0.0682); cov-range:4/floor 0.0076 [0.0043, 0.0110] (Holm 0.0412); cov-range-adj:4/floor 0.0000 [-0.0014, 0.0015] (Holm 0.9376); 4/nofloor 0.0002 [0.0000, 0.0004] (Holm 0.0700 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0019 [0.0006, 0.0032] (Holm 0.0682 (identical to cov-len:4/nofloor-df))

Holm families (split all): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7284 | 0.1642 [0.0544, 0.2741] | 0.1843 [0.0820, 0.2866] | 0.2578 [0.1735, 0.3421] | -0.0936 [-0.1595, -0.0276] | 0.0923 | -0.0735 [-0.1493, 0.0023] | 0.1903 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7284 | 0.1642 [0.0544, 0.2741] | 0.1843 [0.0820, 0.2866] | 0.2578 [0.1735, 0.3421] | -0.0936 [-0.1595, -0.0276] | 0.0923 (identical to 4/floor) | -0.0735 [-0.1493, 0.0023] | 0.1903 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 162 | 0.7284 | 0.1643 [0.0543, 0.2744] | 0.1845 [0.0825, 0.2865] | 0.2579 [0.1738, 0.3420] | -0.0936 [-0.1596, -0.0275] | 0.0923 | -0.0734 [-0.1491, 0.0023] | 0.1903 | 0.0001 [-0.0006, 0.0009] | 1.0000 | 0.0001 [-0.0005, 0.0007] | 0.8453 |
| cov-len:4/nofloor-df | 162 | 0.7284 | 0.1644 [0.0552, 0.2735] | 0.1869 [0.0880, 0.2857] | 0.2635 [0.1811, 0.3458] | -0.0991 [-0.1650, -0.0332] | 0.0923 | -0.0766 [-0.1510, -0.0022] | 0.1903 | 0.0002 [-0.0018, 0.0021] | 1.0000 | 0.0057 [0.0035, 0.0079] | 0.0323 |
| cov-range:4/floor | 162 | 0.7284 | 0.1656 [0.0644, 0.2668] | 0.1947 [0.0971, 0.2922] | 0.2761 [0.1994, 0.3527] | -0.1104 [-0.1671, -0.0538] | 0.0696 | -0.0814 [-0.1517, -0.0110] | 0.1903 | 0.0014 [-0.0107, 0.0135] | 1.0000 | 0.0183 [0.0051, 0.0315] | 0.0814 |
| cov-range-adj:4/floor | 162 | 0.7284 | 0.1653 [0.0599, 0.2708] | 0.1849 [0.0781, 0.2917] | 0.2571 [0.1752, 0.3390] | -0.0918 [-0.1547, -0.0288] | 0.0923 | -0.0722 [-0.1507, 0.0063] | 0.1903 | 0.0011 [-0.0036, 0.0058] | 1.0000 | -0.0007 [-0.0036, 0.0023] | 0.8453 |
| 4/nofloor | 162 | 0.7284 | 0.1643 [0.0543, 0.2744] | 0.1845 [0.0825, 0.2865] | 0.2579 [0.1738, 0.3420] | -0.0936 [-0.1596, -0.0275] | 0.0923 (identical to cov-len:4/nofloor) | -0.0734 [-0.1491, 0.0023] | 0.1903 (identical to cov-len:4/nofloor) | 0.0001 [-0.0006, 0.0009] | 1.0000 (identical to cov-len:4/nofloor) | 0.0001 [-0.0005, 0.0007] | 0.8453 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 162 | 0.7284 | 0.1644 [0.0552, 0.2735] | 0.1869 [0.0880, 0.2857] | 0.2635 [0.1811, 0.3458] | -0.0991 [-0.1650, -0.0332] | 0.0923 (identical to cov-len:4/nofloor-df) | -0.0766 [-0.1510, -0.0022] | 0.1903 (identical to cov-len:4/nofloor-df) | 0.0002 [-0.0018, 0.0021] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0057 [0.0035, 0.0079] | 0.0323 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [-0.0008, 0.0011] (Holm 1.0000); cov-len:4/nofloor-df 0.0026 [-0.0017, 0.0069] (Holm 0.3740); cov-range:4/floor 0.0104 [-0.0022, 0.0230] (Holm 0.2858); cov-range-adj:4/floor 0.0006 [-0.0045, 0.0057] (Holm 1.0000); 4/nofloor 0.0002 [-0.0008, 0.0011] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0026 [-0.0017, 0.0069] (Holm 0.3740 (identical to cov-len:4/nofloor-df))

Holm families (split first): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9968 | 0.0846 [0.0687, 0.1005] | 0.1207 [0.0776, 0.1639] | 0.1934 [0.1458, 0.2410] | -0.1088 [-0.1625, -0.0551] | 0.0610 | -0.0727 [-0.1538, 0.0084] | 0.2917 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9968 | 0.0846 [0.0687, 0.1005] | 0.1207 [0.0776, 0.1639] | 0.1934 [0.1458, 0.2410] | -0.1088 [-0.1625, -0.0551] | 0.0610 (identical to 4/floor) | -0.0727 [-0.1538, 0.0084] | 0.2917 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1260 | 0.9968 | 0.0848 [0.0691, 0.1005] | 0.1210 [0.0777, 0.1642] | 0.1936 [0.1465, 0.2408] | -0.1088 [-0.1623, -0.0554] | 0.0610 | -0.0727 [-0.1531, 0.0077] | 0.2917 | 0.0002 [-0.0005, 0.0008] | 1.0000 | 0.0002 [-0.0008, 0.0012] | 0.4301 |
| cov-len:4/nofloor-df | 1260 | 0.9968 | 0.0850 [0.0685, 0.1016] | 0.1226 [0.0783, 0.1668] | 0.1991 [0.1484, 0.2498] | -0.1141 [-0.1696, -0.0586] | 0.0610 | -0.0766 [-0.1633, 0.0101] | 0.2917 | 0.0004 [-0.0022, 0.0030] | 1.0000 | 0.0057 [0.0015, 0.0099] | 0.0829 |
| cov-range:4/floor | 1260 | 0.9968 | 0.0828 [0.0618, 0.1038] | 0.1280 [0.0820, 0.1741] | 0.2166 [0.1599, 0.2734] | -0.1338 [-0.1980, -0.0696] | 0.0610 | -0.0886 [-0.1850, 0.0078] | 0.2917 | -0.0018 [-0.0087, 0.0051] | 1.0000 | 0.0232 [0.0091, 0.0373] | 0.0773 |
| cov-range-adj:4/floor | 1260 | 0.9968 | 0.0849 [0.0673, 0.1026] | 0.1207 [0.0767, 0.1647] | 0.1921 [0.1428, 0.2413] | -0.1071 [-0.1599, -0.0543] | 0.0610 | -0.0714 [-0.1542, 0.0115] | 0.2917 | 0.0003 [-0.0032, 0.0039] | 1.0000 | -0.0014 [-0.0035, 0.0008] | 0.2306 |
| 4/nofloor | 1260 | 0.9968 | 0.0848 [0.0691, 0.1005] | 0.1210 [0.0777, 0.1642] | 0.1936 [0.1465, 0.2408] | -0.1088 [-0.1623, -0.0554] | 0.0610 (identical to cov-len:4/nofloor) | -0.0727 [-0.1531, 0.0077] | 0.2917 (identical to cov-len:4/nofloor) | 0.0002 [-0.0005, 0.0008] | 1.0000 (identical to cov-len:4/nofloor) | 0.0002 [-0.0008, 0.0012] | 0.4301 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1260 | 0.9968 | 0.0850 [0.0685, 0.1016] | 0.1226 [0.0783, 0.1668] | 0.1991 [0.1484, 0.2498] | -0.1141 [-0.1696, -0.0586] | 0.0610 (identical to cov-len:4/nofloor-df) | -0.0766 [-0.1633, 0.0101] | 0.2917 (identical to cov-len:4/nofloor-df) | 0.0004 [-0.0022, 0.0030] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0057 [0.0015, 0.0099] | 0.0829 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [0.0001, 0.0003] (Holm 0.0454); cov-len:4/nofloor-df 0.0018 [-0.0000, 0.0036] (Holm 0.1015); cov-range:4/floor 0.0073 [0.0043, 0.0102] (Holm 0.0354); cov-range-adj:4/floor -0.0000 [-0.0010, 0.0009] (Holm 0.8613); 4/nofloor 0.0002 [0.0001, 0.0003] (Holm 0.0454 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0018 [-0.0000, 0.0036] (Holm 0.1015 (identical to cov-len:4/nofloor-df))

Holm families (split rev): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9789 | 0.1022 [0.0803, 0.1241] | 0.1560 [0.1080, 0.2040] | 0.2660 [0.2313, 0.3008] | -0.1639 [-0.2204, -0.1073] | 0.0311 | -0.1100 [-0.1927, -0.0274] | 0.1456 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9789 | 0.1022 [0.0803, 0.1241] | 0.1560 [0.1080, 0.2040] | 0.2660 [0.2313, 0.3008] | -0.1639 [-0.2204, -0.1073] | 0.0311 (identical to 4/floor) | -0.1100 [-0.1927, -0.0274] | 0.1456 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9789 | 0.1023 [0.0804, 0.1242] | 0.1561 [0.1074, 0.2048] | 0.2662 [0.2322, 0.3003] | -0.1639 [-0.2197, -0.1080] | 0.0311 | -0.1101 [-0.1928, -0.0274] | 0.1456 | 0.0001 [-0.0003, 0.0006] | 1.0000 | 0.0002 [-0.0006, 0.0009] | 0.8722 |
| cov-len:4/nofloor-df | 474 | 0.9789 | 0.1021 [0.0816, 0.1225] | 0.1578 [0.1086, 0.2071] | 0.2722 [0.2325, 0.3119] | -0.1701 [-0.2303, -0.1100] | 0.0311 | -0.1144 [-0.2033, -0.0255] | 0.1456 | -0.0001 [-0.0028, 0.0026] | 1.0000 | 0.0062 [0.0012, 0.0112] | 0.1348 |
| cov-range:4/floor | 474 | 0.9789 | 0.0997 [0.0788, 0.1206] | 0.1642 [0.1166, 0.2118] | 0.2892 [0.2323, 0.3461] | -0.1895 [-0.2666, -0.1123] | 0.0311 | -0.1250 [-0.2293, -0.0206] | 0.1456 | -0.0025 [-0.0140, 0.0091] | 1.0000 | 0.0231 [0.0003, 0.0460] | 0.1463 |
| cov-range-adj:4/floor | 474 | 0.9789 | 0.1025 [0.0834, 0.1217] | 0.1564 [0.1062, 0.2065] | 0.2655 [0.2268, 0.3041] | -0.1629 [-0.2206, -0.1052] | 0.0311 | -0.1091 [-0.1977, -0.0204] | 0.1456 | 0.0003 [-0.0048, 0.0055] | 1.0000 | -0.0006 [-0.0045, 0.0033] | 0.8722 |
| 4/nofloor | 474 | 0.9789 | 0.1023 [0.0804, 0.1242] | 0.1561 [0.1074, 0.2048] | 0.2662 [0.2322, 0.3003] | -0.1639 [-0.2197, -0.1080] | 0.0311 (identical to cov-len:4/nofloor) | -0.1101 [-0.1928, -0.0274] | 0.1456 (identical to cov-len:4/nofloor) | 0.0001 [-0.0003, 0.0006] | 1.0000 (identical to cov-len:4/nofloor) | 0.0002 [-0.0006, 0.0009] | 0.8722 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9789 | 0.1021 [0.0816, 0.1225] | 0.1578 [0.1086, 0.2071] | 0.2722 [0.2325, 0.3119] | -0.1701 [-0.2303, -0.1100] | 0.0311 (identical to cov-len:4/nofloor-df) | -0.1144 [-0.2033, -0.0255] | 0.1456 (identical to cov-len:4/nofloor-df) | -0.0001 [-0.0028, 0.0026] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0062 [0.0012, 0.0112] | 0.1348 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0001 [-0.0007, 0.0009] (Holm 1.0000); cov-len:4/nofloor-df 0.0018 [0.0005, 0.0032] (Holm 0.0854); cov-range:4/floor 0.0082 [0.0060, 0.0104] (Holm 0.0154); cov-range-adj:4/floor 0.0004 [-0.0018, 0.0026] (Holm 1.0000); 4/nofloor 0.0001 [-0.0007, 0.0009] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0018 [0.0005, 0.0032] (Holm 0.0854 (identical to cov-len:4/nofloor-df))

Holm families (split n1): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9620 | 0.0913 [0.0728, 0.1098] | 0.1234 [0.0812, 0.1655] | 0.1943 [0.1457, 0.2430] | -0.1030 [-0.1701, -0.0360] | 0.0780 | -0.0710 [-0.1573, 0.0153] | 0.2705 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9620 | 0.0913 [0.0728, 0.1098] | 0.1234 [0.0812, 0.1655] | 0.1943 [0.1457, 0.2430] | -0.1030 [-0.1701, -0.0360] | 0.0780 (identical to 4/floor) | -0.0710 [-0.1573, 0.0153] | 0.2705 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9620 | 0.0915 [0.0726, 0.1104] | 0.1237 [0.0820, 0.1653] | 0.1945 [0.1465, 0.2426] | -0.1031 [-0.1700, -0.0362] | 0.0780 | -0.0709 [-0.1558, 0.0141] | 0.2705 | 0.0002 [-0.0003, 0.0007] | 0.9308 | 0.0002 [-0.0007, 0.0011] | 0.6831 |
| cov-len:4/nofloor-df | 474 | 0.9620 | 0.0918 [0.0746, 0.1089] | 0.1257 [0.0830, 0.1684] | 0.2007 [0.1513, 0.2501] | -0.1089 [-0.1754, -0.0425] | 0.0780 | -0.0750 [-0.1635, 0.0135] | 0.2705 | 0.0005 [-0.0018, 0.0027] | 1.0000 | 0.0064 [0.0034, 0.0093] | 0.0449 |
| cov-range:4/floor | 474 | 0.9620 | 0.0905 [0.0716, 0.1093] | 0.1318 [0.0843, 0.1793] | 0.2203 [0.1736, 0.2670] | -0.1298 [-0.1950, -0.0646] | 0.0667 | -0.0885 [-0.1804, 0.0034] | 0.2682 | -0.0008 [-0.0080, 0.0063] | 1.0000 | 0.0259 [0.0140, 0.0379] | 0.0449 |
| cov-range-adj:4/floor | 474 | 0.9620 | 0.0920 [0.0746, 0.1095] | 0.1236 [0.0799, 0.1673] | 0.1932 [0.1460, 0.2403] | -0.1011 [-0.1649, -0.0374] | 0.0780 | -0.0696 [-0.1554, 0.0163] | 0.2705 | 0.0007 [-0.0028, 0.0042] | 1.0000 | -0.0012 [-0.0053, 0.0029] | 0.6831 |
| 4/nofloor | 474 | 0.9620 | 0.0915 [0.0726, 0.1104] | 0.1237 [0.0820, 0.1653] | 0.1945 [0.1465, 0.2426] | -0.1031 [-0.1700, -0.0362] | 0.0780 (identical to cov-len:4/nofloor) | -0.0709 [-0.1558, 0.0141] | 0.2705 (identical to cov-len:4/nofloor) | 0.0002 [-0.0003, 0.0007] | 0.9308 (identical to cov-len:4/nofloor) | 0.0002 [-0.0007, 0.0011] | 0.6831 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9620 | 0.0918 [0.0746, 0.1089] | 0.1257 [0.0830, 0.1684] | 0.2007 [0.1513, 0.2501] | -0.1089 [-0.1754, -0.0425] | 0.0780 (identical to cov-len:4/nofloor-df) | -0.0750 [-0.1635, 0.0135] | 0.2705 (identical to cov-len:4/nofloor-df) | 0.0005 [-0.0018, 0.0027] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0064 [0.0034, 0.0093] | 0.0449 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0003 [-0.0003, 0.0009] (Holm 0.3251); cov-len:4/nofloor-df 0.0023 [0.0016, 0.0030] (Holm 0.0184); cov-range:4/floor 0.0084 [0.0027, 0.0142] (Holm 0.0731); cov-range-adj:4/floor 0.0002 [-0.0023, 0.0027] (Holm 0.7359); 4/nofloor 0.0003 [-0.0003, 0.0009] (Holm 0.3251 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0023 [0.0016, 0.0030] (Holm 0.0184 (identical to cov-len:4/nofloor-df))

Holm families (split n2): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9578 | 0.0876 [0.0647, 0.1105] | 0.1046 [0.0558, 0.1533] | 0.1419 [0.1113, 0.1724] | -0.0543 [-0.0965, -0.0120] | 0.1268 | -0.0373 [-0.1086, 0.0341] | 0.6281 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9578 | 0.0876 [0.0647, 0.1105] | 0.1046 [0.0558, 0.1533] | 0.1419 [0.1113, 0.1724] | -0.0543 [-0.0965, -0.0120] | 0.1268 (identical to 4/floor) | -0.0373 [-0.1086, 0.0341] | 0.6281 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9578 | 0.0878 [0.0646, 0.1110] | 0.1048 [0.0558, 0.1537] | 0.1421 [0.1119, 0.1724] | -0.0543 [-0.0965, -0.0121] | 0.1268 | -0.0373 [-0.1079, 0.0332] | 0.6281 | 0.0002 [-0.0007, 0.0011] | 1.0000 | 0.0003 [-0.0009, 0.0014] | 0.4163 |
| cov-len:4/nofloor-df | 474 | 0.9578 | 0.0883 [0.0655, 0.1112] | 0.1061 [0.0558, 0.1565] | 0.1464 [0.1118, 0.1810] | -0.0581 [-0.1027, -0.0135] | 0.1268 | -0.0403 [-0.1176, 0.0370] | 0.6281 | 0.0007 [-0.0017, 0.0032] | 1.0000 | 0.0046 [0.0003, 0.0089] | 0.1339 |
| cov-range:4/floor | 474 | 0.9578 | 0.0865 [0.0612, 0.1119] | 0.1108 [0.0576, 0.1640] | 0.1607 [0.1178, 0.2036] | -0.0742 [-0.1260, -0.0224] | 0.1268 | -0.0499 [-0.1343, 0.0344] | 0.6281 | -0.0010 [-0.0053, 0.0032] | 1.0000 | 0.0189 [0.0065, 0.0312] | 0.0895 |
| cov-range-adj:4/floor | 474 | 0.9578 | 0.0878 [0.0640, 0.1116] | 0.1041 [0.0549, 0.1532] | 0.1398 [0.1069, 0.1727] | -0.0520 [-0.0939, -0.0101] | 0.1268 | -0.0357 [-0.1078, 0.0363] | 0.6281 | 0.0002 [-0.0024, 0.0028] | 1.0000 | -0.0021 [-0.0052, 0.0011] | 0.2090 |
| 4/nofloor | 474 | 0.9578 | 0.0878 [0.0646, 0.1110] | 0.1048 [0.0558, 0.1537] | 0.1421 [0.1119, 0.1724] | -0.0543 [-0.0965, -0.0121] | 0.1268 (identical to cov-len:4/nofloor) | -0.0373 [-0.1079, 0.0332] | 0.6281 (identical to cov-len:4/nofloor) | 0.0002 [-0.0007, 0.0011] | 1.0000 (identical to cov-len:4/nofloor) | 0.0003 [-0.0009, 0.0014] | 0.4163 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9578 | 0.0883 [0.0655, 0.1112] | 0.1061 [0.0558, 0.1565] | 0.1464 [0.1118, 0.1810] | -0.0581 [-0.1027, -0.0135] | 0.1268 (identical to cov-len:4/nofloor-df) | -0.0403 [-0.1176, 0.0370] | 0.6281 (identical to cov-len:4/nofloor-df) | 0.0007 [-0.0017, 0.0032] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0046 [0.0003, 0.0089] | 0.1339 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [-0.0002, 0.0006] (Holm 0.3199); cov-len:4/nofloor-df 0.0016 [-0.0002, 0.0033] (Holm 0.1859); cov-range:4/floor 0.0062 [0.0003, 0.0121] (Holm 0.1809); cov-range-adj:4/floor -0.0005 [-0.0018, 0.0008] (Holm 0.3199); 4/nofloor 0.0002 [-0.0002, 0.0006] (Holm 0.3199 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0016 [-0.0002, 0.0033] (Holm 0.1859 (identical to cov-len:4/nofloor-df))

Holm families (split n3): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### P: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1287 [0.0769, 0.1806] | 0.2577 [0.2167, 0.2988] | -0.1290 [-0.2188, -0.0391] | 0.3976 [0.1083, 0.6870] |
| cov-len:4/floor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1287 [0.0769, 0.1806] | 0.2577 [0.2167, 0.2988] | -0.1290 [-0.2188, -0.0391] | 0.3976 [0.1083, 0.6870] |
| cov-len:4/nofloor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1287 [0.0767, 0.1808] | 0.2577 [0.2167, 0.2988] | -0.1290 [-0.2190, -0.0390] | 0.3976 [0.1083, 0.6870] |
| cov-len:4/nofloor-df | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1285 [0.0759, 0.1810] | 0.2651 [0.2242, 0.3060] | -0.1367 [-0.2268, -0.0465] | 0.3976 [0.1083, 0.6870] |
| cov-range:4/floor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1291 [0.0750, 0.1831] | 0.2816 [0.2499, 0.3133] | -0.1525 [-0.2359, -0.0691] | 0.3976 [0.1083, 0.6870] |
| cov-range-adj:4/floor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1297 [0.0789, 0.1804] | 0.2563 [0.2168, 0.2957] | -0.1266 [-0.2139, -0.0394] | 0.3976 [0.1083, 0.6870] |
| 4/nofloor | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1287 [0.0767, 0.1808] | 0.2577 [0.2167, 0.2988] | -0.1290 [-0.2190, -0.0390] | 0.3976 [0.1083, 0.6870] |
| 4/nofloor-df | 162 | 118 | 0.7284 [0.5425, 0.9143] | 0.1285 [0.0759, 0.1810] | 0.2651 [0.2242, 0.3060] | -0.1367 [-0.2268, -0.0465] | 0.3976 [0.1083, 0.6870] |

### P: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.1569; N=10: 0.0000 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0000 / 5.7203 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.1569; N=10: 0.0000 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0000 / 5.7203 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0012 / 5.1569; N=10: 0.0006 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0004 / 5.7203 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0012 / 6.1883; N=10: 0.0000 / 6.4551; N=20: 0.0000 / 6.2430; N=40: 0.0000 / 6.1441; N=all: 0.0003 / 6.2595 | 0 | - (no full window) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 5.1569; N=10: 0.0000 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0000 / 5.7203 | 0 | - (no full window) | 0.0452 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 5.1569; N=10: 0.0000 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0000 / 5.7203 | 0 | - (no full window) | 0.0635 |
| 4/nofloor | 1.0000 | N=6: 0.0012 / 5.1569; N=10: 0.0006 / 5.8096; N=20: 0.0000 / 5.9308; N=40: 0.0000 / 5.9905; N=all: 0.0004 / 5.7203 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0012 / 6.1883; N=10: 0.0000 / 6.4551; N=20: 0.0000 / 6.2430; N=40: 0.0000 / 6.1441; N=all: 0.0003 / 6.2595 | 0 | - | - |

## Pa5

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df.


### Pa5: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9051 | 0.1833 [0.1478, 0.2188] | 0.2229 [0.1865, 0.2593] | 0.2690 [0.2106, 0.3275] | -0.0858 [-0.1282, -0.0433] | 0.0632 | -0.0461 [-0.1122, 0.0199] | 0.4706 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9051 | 0.1833 [0.1478, 0.2188] | 0.2229 [0.1865, 0.2593] | 0.2690 [0.2106, 0.3275] | -0.0858 [-0.1282, -0.0433] | 0.0632 (identical to 4/floor) | -0.0461 [-0.1122, 0.0199] | 0.4706 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1422 | 0.9051 | 0.1836 [0.1469, 0.2204] | 0.2231 [0.1864, 0.2597] | 0.2691 [0.2103, 0.3279] | -0.0855 [-0.1272, -0.0437] | 0.0632 | -0.0460 [-0.1120, 0.0199] | 0.4706 | 0.0004 [-0.0011, 0.0018] | 0.9321 | 0.0001 [-0.0003, 0.0004] | 0.8453 |
| cov-len:4/nofloor-df | 1422 | 0.9051 | 0.1837 [0.1484, 0.2190] | 0.2246 [0.1879, 0.2612] | 0.2718 [0.2118, 0.3318] | -0.0881 [-0.1333, -0.0429] | 0.0632 | -0.0472 [-0.1164, 0.0219] | 0.4706 | 0.0004 [0.0002, 0.0007] | 0.0751 | 0.0028 [0.0000, 0.0055] | 0.1712 |
| cov-range:4/floor | 1422 | 0.9051 | 0.1823 [0.1508, 0.2138] | 0.2269 [0.1904, 0.2634] | 0.2800 [0.2193, 0.3407] | -0.0977 [-0.1507, -0.0446] | 0.0632 | -0.0531 [-0.1286, 0.0224] | 0.4706 | -0.0009 [-0.0059, 0.0041] | 0.9321 | 0.0110 [0.0009, 0.0210] | 0.1712 |
| cov-range-adj:4/floor | 1422 | 0.9051 | 0.1827 [0.1490, 0.2164] | 0.2228 [0.1871, 0.2585] | 0.2690 [0.2081, 0.3300] | -0.0863 [-0.1308, -0.0419] | 0.0632 | -0.0462 [-0.1158, 0.0233] | 0.4706 | -0.0006 [-0.0025, 0.0013] | 0.9321 | -0.0000 [-0.0025, 0.0025] | 0.9941 |
| 4/nofloor | 1422 | 0.9051 | 0.1836 [0.1469, 0.2204] | 0.2231 [0.1864, 0.2597] | 0.2691 [0.2103, 0.3279] | -0.0855 [-0.1272, -0.0437] | 0.0632 (identical to cov-len:4/nofloor) | -0.0460 [-0.1120, 0.0199] | 0.4706 (identical to cov-len:4/nofloor) | 0.0004 [-0.0011, 0.0018] | 0.9321 (identical to cov-len:4/nofloor) | 0.0001 [-0.0003, 0.0004] | 0.8453 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1422 | 0.9051 | 0.1837 [0.1484, 0.2190] | 0.2246 [0.1879, 0.2612] | 0.2718 [0.2118, 0.3318] | -0.0881 [-0.1333, -0.0429] | 0.0632 (identical to cov-len:4/nofloor-df) | -0.0472 [-0.1164, 0.0219] | 0.4706 (identical to cov-len:4/nofloor-df) | 0.0004 [0.0002, 0.0007] | 0.0751 (identical to cov-len:4/nofloor-df) | 0.0028 [0.0000, 0.0055] | 0.1712 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [-0.0004, 0.0008] (Holm 0.6437); cov-len:4/nofloor-df 0.0017 [0.0011, 0.0022] (Holm 0.0266); cov-range:4/floor 0.0040 [0.0011, 0.0069] (Holm 0.0828); cov-range-adj:4/floor -0.0001 [-0.0019, 0.0017] (Holm 0.8391); 4/nofloor 0.0002 [-0.0004, 0.0008] (Holm 0.6437 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0017 [0.0011, 0.0022] (Holm 0.0266 (identical to cov-len:4/nofloor-df))

Holm families (split all): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### Pa5: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.4938 | 0.2348 [0.2009, 0.2687] | 0.2618 [0.2184, 0.3052] | 0.2646 [0.1255, 0.4038] | -0.0298 [-0.1553, 0.0956] | 1.0000 | -0.0028 [-0.1311, 0.1255] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 162 | 0.4938 | 0.2348 [0.2009, 0.2687] | 0.2618 [0.2184, 0.3052] | 0.2646 [0.1255, 0.4038] | -0.0298 [-0.1553, 0.0956] | 1.0000 (identical to 4/floor) | -0.0028 [-0.1311, 0.1255] | 1.0000 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 162 | 0.4938 | 0.2349 [0.2005, 0.2694] | 0.2619 [0.2182, 0.3057] | 0.2646 [0.1255, 0.4038] | -0.0297 [-0.1548, 0.0954] | 1.0000 | -0.0027 [-0.1308, 0.1254] | 1.0000 | 0.0001 [-0.0004, 0.0007] | 0.8453 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 162 | 0.4938 | 0.2380 [0.2074, 0.2686] | 0.2658 [0.2254, 0.3061] | 0.2692 [0.1275, 0.4109] | -0.0311 [-0.1556, 0.0933] | 1.0000 | -0.0034 [-0.1308, 0.1240] | 1.0000 | 0.0032 [-0.0036, 0.0100] | 0.5374 | 0.0045 [0.0001, 0.0090] | 0.0957 |
| cov-range:4/floor | 162 | 0.4938 | 0.2473 [0.2235, 0.2710] | 0.2757 [0.2392, 0.3122] | 0.2823 [0.1486, 0.4161] | -0.0351 [-0.1553, 0.0852] | 1.0000 | -0.0066 [-0.1278, 0.1146] | 1.0000 | 0.0125 [0.0006, 0.0243] | 0.1820 | 0.0177 [0.0070, 0.0284] | 0.0577 |
| cov-range-adj:4/floor | 162 | 0.4938 | 0.2354 [0.2063, 0.2645] | 0.2628 [0.2235, 0.3021] | 0.2646 [0.1380, 0.3912] | -0.0292 [-0.1503, 0.0920] | 1.0000 | -0.0018 [-0.1276, 0.1241] | 1.0000 | 0.0006 [-0.0077, 0.0089] | 0.8453 | -0.0001 [-0.0127, 0.0126] | 0.9857 |
| 4/nofloor | 162 | 0.4938 | 0.2349 [0.2005, 0.2694] | 0.2619 [0.2182, 0.3057] | 0.2646 [0.1255, 0.4038] | -0.0297 [-0.1548, 0.0954] | 1.0000 (identical to cov-len:4/nofloor) | -0.0027 [-0.1308, 0.1254] | 1.0000 (identical to cov-len:4/nofloor) | 0.0001 [-0.0004, 0.0007] | 0.8453 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 162 | 0.4938 | 0.2380 [0.2074, 0.2686] | 0.2658 [0.2254, 0.3061] | 0.2692 [0.1275, 0.4109] | -0.0311 [-0.1556, 0.0933] | 1.0000 (identical to cov-len:4/nofloor-df) | -0.0034 [-0.1308, 0.1240] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0032 [-0.0036, 0.0100] | 0.5374 (identical to cov-len:4/nofloor-df) | 0.0045 [0.0001, 0.0090] | 0.0957 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0001 [-0.0003, 0.0005] (Holm 0.8453); cov-len:4/nofloor-df 0.0039 [-0.0018, 0.0097] (Holm 0.2965); cov-range:4/floor 0.0139 [0.0049, 0.0229] (Holm 0.0867); cov-range-adj:4/floor 0.0010 [-0.0091, 0.0110] (Holm 0.8453); 4/nofloor 0.0001 [-0.0003, 0.0005] (Holm 0.8453 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0039 [-0.0018, 0.0097] (Holm 0.2965 (identical to cov-len:4/nofloor-df))

Holm families (split first): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Pa5: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9579 | 0.1767 [0.1408, 0.2125] | 0.2179 [0.1804, 0.2554] | 0.2696 [0.2184, 0.3208] | -0.0929 [-0.1249, -0.0610] | 0.0302 | -0.0517 [-0.1104, 0.0070] | 0.3153 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9579 | 0.1767 [0.1408, 0.2125] | 0.2179 [0.1804, 0.2554] | 0.2696 [0.2184, 0.3208] | -0.0929 [-0.1249, -0.0610] | 0.0302 (identical to 4/floor) | -0.0517 [-0.1104, 0.0070] | 0.3153 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 1260 | 0.9579 | 0.1770 [0.1398, 0.2142] | 0.2181 [0.1803, 0.2559] | 0.2697 [0.2181, 0.3213] | -0.0926 [-0.1238, -0.0615] | 0.0302 | -0.0516 [-0.1102, 0.0070] | 0.3153 | 0.0004 [-0.0012, 0.0020] | 0.8923 | 0.0001 [-0.0003, 0.0005] | 0.8453 |
| cov-len:4/nofloor-df | 1260 | 0.9579 | 0.1767 [0.1403, 0.2131] | 0.2193 [0.1806, 0.2579] | 0.2721 [0.2197, 0.3246] | -0.0954 [-0.1305, -0.0604] | 0.0302 | -0.0529 [-0.1150, 0.0093] | 0.3153 | 0.0000 [-0.0009, 0.0010] | 0.8923 | 0.0025 [-0.0001, 0.0051] | 0.2074 |
| cov-range:4/floor | 1260 | 0.9579 | 0.1740 [0.1409, 0.2070] | 0.2206 [0.1815, 0.2597] | 0.2797 [0.2264, 0.3330] | -0.1057 [-0.1501, -0.0613] | 0.0302 | -0.0591 [-0.1291, 0.0109] | 0.3153 | -0.0027 [-0.0073, 0.0020] | 0.5315 | 0.0101 [-0.0009, 0.0211] | 0.2074 |
| cov-range-adj:4/floor | 1260 | 0.9579 | 0.1759 [0.1416, 0.2102] | 0.2177 [0.1812, 0.2541] | 0.2696 [0.2144, 0.3248] | -0.0937 [-0.1286, -0.0588] | 0.0302 | -0.0520 [-0.1152, 0.0113] | 0.3153 | -0.0007 [-0.0031, 0.0016] | 0.8923 | 0.0000 [-0.0044, 0.0044] | 0.9986 |
| 4/nofloor | 1260 | 0.9579 | 0.1770 [0.1398, 0.2142] | 0.2181 [0.1803, 0.2559] | 0.2697 [0.2181, 0.3213] | -0.0926 [-0.1238, -0.0615] | 0.0302 (identical to cov-len:4/nofloor) | -0.0516 [-0.1102, 0.0070] | 0.3153 (identical to cov-len:4/nofloor) | 0.0004 [-0.0012, 0.0020] | 0.8923 (identical to cov-len:4/nofloor) | 0.0001 [-0.0003, 0.0005] | 0.8453 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 1260 | 0.9579 | 0.1767 [0.1403, 0.2131] | 0.2193 [0.1806, 0.2579] | 0.2721 [0.2197, 0.3246] | -0.0954 [-0.1305, -0.0604] | 0.0302 (identical to cov-len:4/nofloor-df) | -0.0529 [-0.1150, 0.0093] | 0.3153 (identical to cov-len:4/nofloor-df) | 0.0000 [-0.0009, 0.0010] | 0.8923 (identical to cov-len:4/nofloor-df) | 0.0025 [-0.0001, 0.0051] | 0.2074 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [-0.0005, 0.0009] (Holm 0.6320); cov-len:4/nofloor-df 0.0014 [0.0001, 0.0026] (Holm 0.1708); cov-range:4/floor 0.0027 [-0.0005, 0.0060] (Holm 0.2053); cov-range-adj:4/floor -0.0002 [-0.0016, 0.0011] (Holm 0.6320); 4/nofloor 0.0002 [-0.0005, 0.0009] (Holm 0.6320 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0014 [0.0001, 0.0026] (Holm 0.1708 (identical to cov-len:4/nofloor-df))

Holm families (split rev): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### Pa5: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9684 | 0.1806 [0.1684, 0.1927] | 0.2320 [0.1988, 0.2652] | 0.3002 [0.2395, 0.3609] | -0.1196 [-0.1828, -0.0565] | 0.0719 | -0.0682 [-0.1605, 0.0241] | 0.4169 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9684 | 0.1806 [0.1684, 0.1927] | 0.2320 [0.1988, 0.2652] | 0.3002 [0.2395, 0.3609] | -0.1196 [-0.1828, -0.0565] | 0.0719 (identical to 4/floor) | -0.0682 [-0.1605, 0.0241] | 0.4169 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9684 | 0.1808 [0.1680, 0.1937] | 0.2321 [0.1990, 0.2653] | 0.3002 [0.2395, 0.3609] | -0.1194 [-0.1822, -0.0566] | 0.0719 | -0.0681 [-0.1603, 0.0242] | 0.4169 | 0.0002 [-0.0006, 0.0011] | 1.0000 | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor-df | 474 | 0.9684 | 0.1807 [0.1676, 0.1937] | 0.2328 [0.1993, 0.2663] | 0.3031 [0.2394, 0.3668] | -0.1224 [-0.1897, -0.0551] | 0.0719 | -0.0703 [-0.1662, 0.0256] | 0.4169 | 0.0001 [-0.0010, 0.0012] | 1.0000 | 0.0029 [-0.0004, 0.0062] | 0.1297 |
| cov-range:4/floor | 474 | 0.9684 | 0.1782 [0.1651, 0.1912] | 0.2339 [0.1989, 0.2689] | 0.3126 [0.2419, 0.3833] | -0.1345 [-0.2116, -0.0574] | 0.0719 | -0.0787 [-0.1831, 0.0257] | 0.4169 | -0.0024 [-0.0056, 0.0008] | 0.3322 | 0.0124 [0.0012, 0.0237] | 0.1249 |
| cov-range-adj:4/floor | 474 | 0.9684 | 0.1806 [0.1675, 0.1937] | 0.2322 [0.1997, 0.2648] | 0.3013 [0.2378, 0.3648] | -0.1207 [-0.1836, -0.0577] | 0.0719 | -0.0691 [-0.1633, 0.0251] | 0.4169 | 0.0000 [-0.0028, 0.0028] | 1.0000 | 0.0011 [-0.0030, 0.0051] | 0.3674 |
| 4/nofloor | 474 | 0.9684 | 0.1808 [0.1680, 0.1937] | 0.2321 [0.1990, 0.2653] | 0.3002 [0.2395, 0.3609] | -0.1194 [-0.1822, -0.0566] | 0.0719 (identical to cov-len:4/nofloor) | -0.0681 [-0.1603, 0.0242] | 0.4169 (identical to cov-len:4/nofloor) | 0.0002 [-0.0006, 0.0011] | 1.0000 (identical to cov-len:4/nofloor) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| 4/nofloor-df | 474 | 0.9684 | 0.1807 [0.1676, 0.1937] | 0.2328 [0.1993, 0.2663] | 0.3031 [0.2394, 0.3668] | -0.1224 [-0.1897, -0.0551] | 0.0719 (identical to cov-len:4/nofloor-df) | -0.0703 [-0.1662, 0.0256] | 0.4169 (identical to cov-len:4/nofloor-df) | 0.0001 [-0.0010, 0.0012] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0029 [-0.0004, 0.0062] | 0.1297 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0001 [-0.0002, 0.0004] (Holm 0.5738); cov-len:4/nofloor-df 0.0008 [0.0001, 0.0014] (Holm 0.1345); cov-range:4/floor 0.0019 [-0.0002, 0.0041] (Holm 0.1851); cov-range-adj:4/floor 0.0002 [-0.0004, 0.0009] (Holm 0.5738); 4/nofloor 0.0001 [-0.0002, 0.0004] (Holm 0.5738 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0008 [0.0001, 0.0014] (Holm 0.1345 (identical to cov-len:4/nofloor-df))

Holm families (split n1): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 3; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor, cov-len:4/nofloor, 4/nofloor.

### Pa5: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9135 | 0.1826 [0.1366, 0.2285] | 0.2226 [0.1818, 0.2633] | 0.2739 [0.2005, 0.3473] | -0.0914 [-0.1257, -0.0571] | 0.0310 | -0.0514 [-0.1101, 0.0074] | 0.2492 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9135 | 0.1826 [0.1366, 0.2285] | 0.2226 [0.1818, 0.2633] | 0.2739 [0.2005, 0.3473] | -0.0914 [-0.1257, -0.0571] | 0.0310 (identical to 4/floor) | -0.0514 [-0.1101, 0.0074] | 0.2492 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.9135 | 0.1829 [0.1356, 0.2303] | 0.2228 [0.1815, 0.2641] | 0.2740 [0.2002, 0.3478] | -0.0911 [-0.1243, -0.0579] | 0.0310 | -0.0512 [-0.1102, 0.0078] | 0.2492 | 0.0004 [-0.0012, 0.0019] | 0.9501 | 0.0001 [-0.0003, 0.0005] | 0.8453 |
| cov-len:4/nofloor-df | 474 | 0.9135 | 0.1829 [0.1374, 0.2285] | 0.2245 [0.1832, 0.2659] | 0.2766 [0.2052, 0.3481] | -0.0937 [-0.1275, -0.0599] | 0.0310 | -0.0521 [-0.1108, 0.0066] | 0.2492 | 0.0004 [-0.0002, 0.0010] | 0.4072 | 0.0027 [-0.0006, 0.0060] | 0.2919 |
| cov-range:4/floor | 474 | 0.9135 | 0.1819 [0.1422, 0.2216] | 0.2276 [0.1888, 0.2664] | 0.2848 [0.2221, 0.3475] | -0.1029 [-0.1379, -0.0679] | 0.0310 | -0.0572 [-0.1139, -0.0004] | 0.2467 | -0.0006 [-0.0072, 0.0059] | 0.9501 | 0.0109 [-0.0031, 0.0248] | 0.2919 |
| cov-range-adj:4/floor | 474 | 0.9135 | 0.1817 [0.1385, 0.2250] | 0.2222 [0.1816, 0.2628] | 0.2740 [0.2015, 0.3465] | -0.0922 [-0.1278, -0.0567] | 0.0310 | -0.0517 [-0.1125, 0.0090] | 0.2492 | -0.0008 [-0.0035, 0.0019] | 0.9501 | 0.0000 [-0.0010, 0.0010] | 0.9049 |
| 4/nofloor | 474 | 0.9135 | 0.1829 [0.1356, 0.2303] | 0.2228 [0.1815, 0.2641] | 0.2740 [0.2002, 0.3478] | -0.0911 [-0.1243, -0.0579] | 0.0310 (identical to cov-len:4/nofloor) | -0.0512 [-0.1102, 0.0078] | 0.2492 (identical to cov-len:4/nofloor) | 0.0004 [-0.0012, 0.0019] | 0.9501 (identical to cov-len:4/nofloor) | 0.0001 [-0.0003, 0.0005] | 0.8453 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.9135 | 0.1829 [0.1374, 0.2285] | 0.2245 [0.1832, 0.2659] | 0.2766 [0.2052, 0.3481] | -0.0937 [-0.1275, -0.0599] | 0.0310 (identical to cov-len:4/nofloor-df) | -0.0521 [-0.1108, 0.0066] | 0.2492 (identical to cov-len:4/nofloor-df) | 0.0004 [-0.0002, 0.0010] | 0.4072 (identical to cov-len:4/nofloor-df) | 0.0027 [-0.0006, 0.0060] | 0.2919 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0003 [-0.0003, 0.0009] (Holm 0.3694); cov-len:4/nofloor-df 0.0020 [0.0014, 0.0026] (Holm 0.0199); cov-range:4/floor 0.0051 [0.0025, 0.0076] (Holm 0.0391); cov-range-adj:4/floor -0.0003 [-0.0028, 0.0022] (Holm 0.6335); 4/nofloor 0.0003 [-0.0003, 0.0009] (Holm 0.3694 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0020 [0.0014, 0.0026] (Holm 0.0199 (identical to cov-len:4/nofloor-df))

Holm families (split n2): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### Pa5: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.8333 | 0.1867 [0.1372, 0.2362] | 0.2141 [0.1704, 0.2578] | 0.2330 [0.1736, 0.2923] | -0.0463 [-0.0809, -0.0116] | 0.1406 | -0.0189 [-0.0703, 0.0326] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 474 | 0.8333 | 0.1867 [0.1372, 0.2362] | 0.2141 [0.1704, 0.2578] | 0.2330 [0.1736, 0.2923] | -0.0463 [-0.0809, -0.0116] | 0.1406 (identical to 4/floor) | -0.0189 [-0.0703, 0.0326] | 1.0000 (identical to 4/floor) | 0.0000 [0.0000, 0.0000] | zero (left out) | 0.0000 [0.0000, 0.0000] | zero (left out) |
| cov-len:4/nofloor | 474 | 0.8333 | 0.1872 [0.1361, 0.2382] | 0.2143 [0.1702, 0.2584] | 0.2331 [0.1731, 0.2931] | -0.0459 [-0.0798, -0.0121] | 0.1406 | -0.0188 [-0.0697, 0.0321] | 1.0000 | 0.0005 [-0.0015, 0.0025] | 1.0000 | 0.0002 [-0.0005, 0.0008] | 0.7708 |
| cov-len:4/nofloor-df | 474 | 0.8333 | 0.1875 [0.1387, 0.2362] | 0.2163 [0.1724, 0.2603] | 0.2357 [0.1726, 0.2987] | -0.0482 [-0.0868, -0.0097] | 0.1406 | -0.0194 [-0.0758, 0.0371] | 1.0000 | 0.0007 [-0.0001, 0.0015] | 0.2261 | 0.0027 [-0.0014, 0.0069] | 0.3183 |
| cov-range:4/floor | 474 | 0.8333 | 0.1869 [0.1434, 0.2305] | 0.2192 [0.1769, 0.2614] | 0.2425 [0.1767, 0.3084] | -0.0556 [-0.1052, -0.0060] | 0.1406 | -0.0234 [-0.0920, 0.0453] | 1.0000 | 0.0002 [-0.0065, 0.0070] | 1.0000 | 0.0096 [-0.0023, 0.0215] | 0.2975 |
| cov-range-adj:4/floor | 474 | 0.8333 | 0.1857 [0.1401, 0.2313] | 0.2139 [0.1726, 0.2552] | 0.2318 [0.1689, 0.2948] | -0.0461 [-0.0858, -0.0065] | 0.1406 | -0.0179 [-0.0756, 0.0398] | 1.0000 | -0.0010 [-0.0050, 0.0030] | 1.0000 | -0.0011 [-0.0056, 0.0033] | 0.7708 |
| 4/nofloor | 474 | 0.8333 | 0.1872 [0.1361, 0.2382] | 0.2143 [0.1702, 0.2584] | 0.2331 [0.1731, 0.2931] | -0.0459 [-0.0798, -0.0121] | 0.1406 (identical to cov-len:4/nofloor) | -0.0188 [-0.0697, 0.0321] | 1.0000 (identical to cov-len:4/nofloor) | 0.0005 [-0.0015, 0.0025] | 1.0000 (identical to cov-len:4/nofloor) | 0.0002 [-0.0005, 0.0008] | 0.7708 (identical to cov-len:4/nofloor) |
| 4/nofloor-df | 474 | 0.8333 | 0.1875 [0.1387, 0.2362] | 0.2163 [0.1724, 0.2603] | 0.2357 [0.1726, 0.2987] | -0.0482 [-0.0868, -0.0097] | 0.1406 (identical to cov-len:4/nofloor-df) | -0.0194 [-0.0758, 0.0371] | 1.0000 (identical to cov-len:4/nofloor-df) | 0.0007 [-0.0001, 0.0015] | 0.2261 (identical to cov-len:4/nofloor-df) | 0.0027 [-0.0014, 0.0069] | 0.3183 (identical to cov-len:4/nofloor-df) |

all - ref: cov-len:4/floor 0.0000 [0.0000, 0.0000] (Holm zero (left out)); cov-len:4/nofloor 0.0002 [-0.0010, 0.0014] (Holm 1.0000); cov-len:4/nofloor-df 0.0022 [0.0011, 0.0033] (Holm 0.0516); cov-range:4/floor 0.0050 [-0.0016, 0.0117] (Holm 0.2487); cov-range-adj:4/floor -0.0002 [-0.0036, 0.0033] (Holm 1.0000); 4/nofloor 0.0002 [-0.0010, 0.0014] (Holm 1.0000 (identical to cov-len:4/nofloor)); 4/nofloor-df 0.0022 [0.0011, 0.0033] (Holm 0.0516 (identical to cov-len:4/nofloor-df))

Holm families (split n3): distance - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. all - flat m = 5; cov-len:4/floor identical to 4/floor; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df. distance - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. all - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor. flat - ref m = 4; 4/nofloor identical to cov-len:4/nofloor; 4/nofloor-df identical to cov-len:4/nofloor-df; zero (left out): cov-len:4/floor.

### Pa5: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2091 [0.1599, 0.2584] | 0.2679 [0.0611, 0.4747] | -0.0588 [-0.3110, 0.1934] | 0.4079 [0.2579, 0.5579] |
| cov-len:4/floor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2091 [0.1599, 0.2584] | 0.2679 [0.0611, 0.4747] | -0.0588 [-0.3110, 0.1934] | 0.4079 [0.2579, 0.5579] |
| cov-len:4/nofloor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2094 [0.1603, 0.2585] | 0.2679 [0.0611, 0.4747] | -0.0585 [-0.3102, 0.1931] | 0.4079 [0.2579, 0.5579] |
| cov-len:4/nofloor-df | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2098 [0.1654, 0.2542] | 0.2712 [0.0636, 0.4788] | -0.0614 [-0.3108, 0.1880] | 0.4079 [0.2579, 0.5579] |
| cov-range:4/floor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2117 [0.1670, 0.2564] | 0.2812 [0.0827, 0.4796] | -0.0695 [-0.3101, 0.1712] | 0.4079 [0.2579, 0.5579] |
| cov-range-adj:4/floor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2097 [0.1653, 0.2540] | 0.2673 [0.0652, 0.4693] | -0.0576 [-0.3013, 0.1861] | 0.4079 [0.2579, 0.5579] |
| 4/nofloor | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2094 [0.1603, 0.2585] | 0.2679 [0.0611, 0.4747] | -0.0585 [-0.3102, 0.1931] | 0.4079 [0.2579, 0.5579] |
| 4/nofloor-df | 162 | 80 | 0.4938 [0.3981, 0.5896] | 0.2098 [0.1654, 0.2542] | 0.2712 [0.0636, 0.4788] | -0.0614 [-0.3108, 0.1880] | 0.4079 [0.2579, 0.5579] |

### Pa5: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0000 / 44.2698; N=10: 0.0000 / 40.5371; N=20: 0.0000 / 38.2784; N=40: 0.0000 / 39.0588; N=all: 0.0000 / 39.9641 | 0 | - (no full window) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - (no full window) | 0.0452 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - (no full window) | 0.0635 |
| 4/nofloor | 1.0000 | N=6: 0.0000 / 36.8915; N=10: 0.0000 / 36.4833; N=20: 0.0000 / 36.3645; N=40: 0.0000 / 38.0824; N=all: 0.0000 / 36.8081 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0000 / 44.2698; N=10: 0.0000 / 40.5371; N=20: 0.0000 / 38.2784; N=40: 0.0000 / 39.0588; N=all: 0.0000 / 39.9641 | 0 | - | - |

## Pu

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): none.


### Pu: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9677 | 0.1213 [0.1041, 0.1386] | 0.1348 [0.1033, 0.1664] | 0.1605 [0.1494, 0.1715] | -0.0391 [-0.0674, -0.0108] | 0.2160 | -0.0256 [-0.0681, 0.0169] | 0.8398 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9677 | 0.1045 [0.0734, 0.1356] | 0.1396 [0.1007, 0.1784] | 0.1818 [0.1535, 0.2100] | -0.0773 [-0.1345, -0.0201] | 0.2160 | -0.0422 [-0.1063, 0.0219] | 0.8398 | -0.0169 [-0.0307, -0.0030] | 0.2323 | 0.0213 [0.0020, 0.0406] | 0.2694 |
| cov-len:4/nofloor | 1422 | 0.9677 | 0.1048 [0.0743, 0.1353] | 0.1395 [0.1003, 0.1787] | 0.1819 [0.1536, 0.2103] | -0.0771 [-0.1337, -0.0206] | 0.2160 | -0.0425 [-0.1068, 0.0219] | 0.8398 | -0.0165 [-0.0299, -0.0032] | 0.2323 | 0.0215 [0.0022, 0.0408] | 0.2694 |
| cov-len:4/nofloor-df | 1422 | 0.9677 | 0.1045 [0.0734, 0.1357] | 0.1413 [0.1020, 0.1806] | 0.1867 [0.1541, 0.2194] | -0.0822 [-0.1443, -0.0201] | 0.2160 | -0.0454 [-0.1147, 0.0239] | 0.8398 | -0.0168 [-0.0307, -0.0029] | 0.2323 | 0.0263 [0.0034, 0.0491] | 0.2694 |
| cov-range:4/floor | 1422 | 0.9677 | 0.1028 [0.0685, 0.1371] | 0.1469 [0.1090, 0.1849] | 0.2011 [0.1516, 0.2506] | -0.0983 [-0.1803, -0.0163] | 0.2160 | -0.0542 [-0.1393, 0.0309] | 0.8398 | -0.0185 [-0.0356, -0.0015] | 0.2323 | 0.0407 [0.0014, 0.0799] | 0.2694 |
| cov-range-adj:4/floor | 1422 | 0.9677 | 0.1039 [0.0726, 0.1351] | 0.1385 [0.0991, 0.1779] | 0.1808 [0.1462, 0.2154] | -0.0769 [-0.1387, -0.0152] | 0.2160 | -0.0423 [-0.1105, 0.0258] | 0.8398 | -0.0175 [-0.0315, -0.0034] | 0.2323 | 0.0204 [-0.0064, 0.0471] | 0.2694 |
| 4/nofloor | 1422 | 0.9677 | 0.1214 [0.1044, 0.1385] | 0.1350 [0.1032, 0.1667] | 0.1606 [0.1493, 0.1718] | -0.0391 [-0.0674, -0.0109] | 0.2160 | -0.0256 [-0.0685, 0.0173] | 0.8398 | 0.0001 [-0.0006, 0.0008] | 0.7944 | 0.0001 [-0.0001, 0.0003] | 0.2694 |
| 4/nofloor-df | 1422 | 0.9677 | 0.1199 [0.0985, 0.1412] | 0.1356 [0.1036, 0.1675] | 0.1615 [0.1498, 0.1732] | -0.0416 [-0.0740, -0.0093] | 0.2160 | -0.0259 [-0.0696, 0.0177] | 0.8398 | -0.0015 [-0.0074, 0.0045] | 0.7944 | 0.0010 [-0.0009, 0.0030] | 0.2694 |

all - ref: cov-len:4/floor 0.0047 [-0.0077, 0.0171] (Holm 1.0000); cov-len:4/nofloor 0.0046 [-0.0086, 0.0179] (Holm 1.0000); cov-len:4/nofloor-df 0.0065 [-0.0070, 0.0200] (Holm 1.0000); cov-range:4/floor 0.0121 [0.0002, 0.0240] (Holm 0.3418); cov-range-adj:4/floor 0.0036 [-0.0098, 0.0171] (Holm 1.0000); 4/nofloor 0.0001 [-0.0003, 0.0005] (Holm 1.0000); 4/nofloor-df 0.0007 [-0.0019, 0.0033] (Holm 1.0000)

Holm families (split all): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.7222 | 0.1203 [0.0823, 0.1583] | 0.1271 [0.0876, 0.1666] | 0.1499 [0.1076, 0.1922] | -0.0296 [-0.1081, 0.0489] | 0.8222 | -0.0228 [-0.1016, 0.0561] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 162 | 0.7222 | 0.1154 [0.0744, 0.1564] | 0.1336 [0.0919, 0.1752] | 0.1666 [0.0901, 0.2432] | -0.0512 [-0.1415, 0.0390] | 0.8222 | -0.0331 [-0.1512, 0.0851] | 1.0000 | -0.0049 [-0.0142, 0.0044] | 1.0000 | 0.0167 [-0.0402, 0.0737] | 1.0000 |
| cov-len:4/nofloor | 162 | 0.7222 | 0.1159 [0.0752, 0.1566] | 0.1340 [0.0942, 0.1737] | 0.1668 [0.0895, 0.2441] | -0.0509 [-0.1398, 0.0379] | 0.8222 | -0.0328 [-0.1498, 0.0841] | 1.0000 | -0.0045 [-0.0158, 0.0068] | 1.0000 | 0.0169 [-0.0406, 0.0744] | 1.0000 |
| cov-len:4/nofloor-df | 162 | 0.7222 | 0.1174 [0.0763, 0.1586] | 0.1362 [0.0958, 0.1766] | 0.1714 [0.0962, 0.2467] | -0.0540 [-0.1416, 0.0335] | 0.8222 | -0.0352 [-0.1508, 0.0804] | 1.0000 | -0.0029 [-0.0138, 0.0080] | 1.0000 | 0.0215 [-0.0346, 0.0777] | 1.0000 |
| cov-range:4/floor | 162 | 0.7222 | 0.1187 [0.0790, 0.1585] | 0.1403 [0.0969, 0.1836] | 0.1823 [0.1106, 0.2540] | -0.0636 [-0.1494, 0.0222] | 0.6875 | -0.0420 [-0.1560, 0.0720] | 1.0000 | -0.0016 [-0.0129, 0.0097] | 1.0000 | 0.0324 [-0.0171, 0.0819] | 0.6380 |
| cov-range-adj:4/floor | 162 | 0.7222 | 0.1146 [0.0755, 0.1537] | 0.1324 [0.0981, 0.1667] | 0.1658 [0.0780, 0.2535] | -0.0512 [-0.1453, 0.0430] | 0.8222 | -0.0333 [-0.1552, 0.0885] | 1.0000 | -0.0058 [-0.0208, 0.0093] | 1.0000 | 0.0158 [-0.0500, 0.0817] | 1.0000 |
| 4/nofloor | 162 | 0.7222 | 0.1208 [0.0838, 0.1578] | 0.1276 [0.0900, 0.1653] | 0.1501 [0.1071, 0.1931] | -0.0293 [-0.1070, 0.0485] | 0.8222 | -0.0225 [-0.1002, 0.0553] | 1.0000 | 0.0005 [-0.0011, 0.0021] | 1.0000 | 0.0002 [-0.0006, 0.0010] | 1.0000 |
| 4/nofloor-df | 162 | 0.7222 | 0.1215 [0.0814, 0.1615] | 0.1284 [0.0927, 0.1642] | 0.1520 [0.1075, 0.1965] | -0.0306 [-0.1119, 0.0508] | 0.8222 | -0.0236 [-0.1013, 0.0541] | 1.0000 | 0.0011 [-0.0031, 0.0054] | 1.0000 | 0.0021 [-0.0003, 0.0045] | 0.4489 |

all - ref: cov-len:4/floor 0.0064 [-0.0069, 0.0198] (Holm 0.8338); cov-len:4/nofloor 0.0069 [-0.0070, 0.0207] (Holm 0.8338); cov-len:4/nofloor-df 0.0091 [-0.0056, 0.0238] (Holm 0.7359); cov-range:4/floor 0.0132 [-0.0068, 0.0331] (Holm 0.7359); cov-range-adj:4/floor 0.0053 [-0.0099, 0.0205] (Holm 0.8338); 4/nofloor 0.0005 [-0.0014, 0.0023] (Holm 0.8338); 4/nofloor-df 0.0013 [-0.0024, 0.0050] (Holm 0.8338)

Holm families (split first): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9992 | 0.1215 [0.1069, 0.1360] | 0.1358 [0.1038, 0.1679] | 0.1618 [0.1541, 0.1695] | -0.0403 [-0.0625, -0.0182] | 0.1273 | -0.0260 [-0.0654, 0.0135] | 0.8424 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9992 | 0.1031 [0.0731, 0.1331] | 0.1403 [0.0973, 0.1833] | 0.1837 [0.1585, 0.2089] | -0.0806 [-0.1354, -0.0259] | 0.1273 | -0.0434 [-0.1098, 0.0230] | 0.8424 | -0.0184 [-0.0339, -0.0029] | 0.2433 | 0.0219 [0.0031, 0.0407] | 0.2613 |
| cov-len:4/nofloor | 1260 | 0.9992 | 0.1034 [0.0740, 0.1328] | 0.1402 [0.0965, 0.1839] | 0.1839 [0.1586, 0.2092] | -0.0805 [-0.1348, -0.0262] | 0.1273 | -0.0437 [-0.1108, 0.0234] | 0.8424 | -0.0181 [-0.0330, -0.0032] | 0.2433 | 0.0221 [0.0032, 0.0410] | 0.2613 |
| cov-len:4/nofloor-df | 1260 | 0.9992 | 0.1029 [0.0728, 0.1330] | 0.1420 [0.0980, 0.1859] | 0.1887 [0.1578, 0.2196] | -0.0858 [-0.1465, -0.0251] | 0.1273 | -0.0467 [-0.1198, 0.0264] | 0.8424 | -0.0186 [-0.0342, -0.0030] | 0.2433 | 0.0269 [0.0028, 0.0510] | 0.2613 |
| cov-range:4/floor | 1260 | 0.9992 | 0.1008 [0.0670, 0.1345] | 0.1478 [0.1049, 0.1906] | 0.2035 [0.1539, 0.2531] | -0.1028 [-0.1856, -0.0199] | 0.1273 | -0.0557 [-0.1458, 0.0343] | 0.8424 | -0.0207 [-0.0400, -0.0015] | 0.2433 | 0.0417 [-0.0012, 0.0847] | 0.2613 |
| cov-range-adj:4/floor | 1260 | 0.9992 | 0.1025 [0.0718, 0.1332] | 0.1393 [0.0951, 0.1834] | 0.1827 [0.1530, 0.2125] | -0.0803 [-0.1391, -0.0214] | 0.1273 | -0.0435 [-0.1129, 0.0259] | 0.8424 | -0.0190 [-0.0353, -0.0027] | 0.2433 | 0.0209 [-0.0037, 0.0456] | 0.2613 |
| 4/nofloor | 1260 | 0.9992 | 0.1215 [0.1071, 0.1360] | 0.1359 [0.1035, 0.1683] | 0.1619 [0.1541, 0.1698] | -0.0404 [-0.0626, -0.0182] | 0.1273 | -0.0260 [-0.0659, 0.0139] | 0.8424 | 0.0000 [-0.0005, 0.0006] | 0.7608 | 0.0001 [-0.0000, 0.0003] | 0.2613 |
| 4/nofloor-df | 1260 | 0.9992 | 0.1197 [0.1006, 0.1387] | 0.1365 [0.1034, 0.1695] | 0.1627 [0.1549, 0.1705] | -0.0431 [-0.0696, -0.0165] | 0.1273 | -0.0262 [-0.0671, 0.0146] | 0.8424 | -0.0018 [-0.0080, 0.0044] | 0.6687 | 0.0009 [-0.0010, 0.0028] | 0.2613 |

all - ref: cov-len:4/floor 0.0045 [-0.0111, 0.0201] (Holm 1.0000); cov-len:4/nofloor 0.0044 [-0.0122, 0.0210] (Holm 1.0000); cov-len:4/nofloor-df 0.0061 [-0.0108, 0.0231] (Holm 1.0000); cov-range:4/floor 0.0119 [-0.0039, 0.0278] (Holm 0.5855); cov-range-adj:4/floor 0.0034 [-0.0131, 0.0200] (Holm 1.0000); 4/nofloor 0.0001 [-0.0006, 0.0008] (Holm 1.0000); 4/nofloor-df 0.0006 [-0.0020, 0.0033] (Holm 1.0000)

Holm families (split rev): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9768 | 0.1267 [0.0976, 0.1559] | 0.1490 [0.0984, 0.1995] | 0.2005 [0.1526, 0.2485] | -0.0738 [-0.1485, 0.0009] | 0.2547 | -0.0516 [-0.1498, 0.0466] | 0.6378 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9768 | 0.1097 [0.0748, 0.1447] | 0.1640 [0.1216, 0.2065] | 0.2506 [0.1726, 0.3286] | -0.1409 [-0.2538, -0.0280] | 0.2547 | -0.0866 [-0.2070, 0.0338] | 0.6378 | -0.0170 [-0.0392, 0.0052] | 0.5024 | 0.0501 [0.0172, 0.0830] | 0.1517 |
| cov-len:4/nofloor | 474 | 0.9768 | 0.1101 [0.0759, 0.1443] | 0.1639 [0.1214, 0.2065] | 0.2507 [0.1725, 0.3290] | -0.1407 [-0.2531, -0.0283] | 0.2547 | -0.0868 [-0.2076, 0.0340] | 0.6378 | -0.0167 [-0.0392, 0.0058] | 0.5024 | 0.0502 [0.0170, 0.0834] | 0.1517 |
| cov-len:4/nofloor-df | 474 | 0.9768 | 0.1098 [0.0749, 0.1446] | 0.1665 [0.1239, 0.2092] | 0.2574 [0.1752, 0.3396] | -0.1476 [-0.2645, -0.0307] | 0.2547 | -0.0908 [-0.2156, 0.0339] | 0.6378 | -0.0169 [-0.0391, 0.0052] | 0.5024 | 0.0568 [0.0189, 0.0947] | 0.1517 |
| cov-range:4/floor | 474 | 0.9768 | 0.1077 [0.0694, 0.1460] | 0.1738 [0.1361, 0.2115] | 0.2752 [0.1816, 0.3687] | -0.1675 [-0.2992, -0.0357] | 0.2547 | -0.1014 [-0.2325, 0.0298] | 0.6378 | -0.0191 [-0.0423, 0.0042] | 0.5024 | 0.0746 [0.0266, 0.1227] | 0.1517 |
| cov-range-adj:4/floor | 474 | 0.9768 | 0.1090 [0.0728, 0.1451] | 0.1626 [0.1198, 0.2054] | 0.2488 [0.1661, 0.3315] | -0.1398 [-0.2587, -0.0210] | 0.2547 | -0.0862 [-0.2114, 0.0391] | 0.6378 | -0.0178 [-0.0399, 0.0043] | 0.5024 | 0.0482 [0.0129, 0.0836] | 0.1517 |
| 4/nofloor | 474 | 0.9768 | 0.1270 [0.0988, 0.1552] | 0.1489 [0.0985, 0.1993] | 0.2007 [0.1524, 0.2489] | -0.0737 [-0.1479, 0.0005] | 0.2547 | -0.0518 [-0.1502, 0.0466] | 0.6378 | 0.0002 [-0.0008, 0.0013] | 0.8057 | 0.0001 [-0.0002, 0.0005] | 0.2785 |
| 4/nofloor-df | 474 | 0.9768 | 0.1225 [0.0935, 0.1514] | 0.1504 [0.1010, 0.1997] | 0.2031 [0.1506, 0.2557] | -0.0807 [-0.1621, 0.0008] | 0.2547 | -0.0528 [-0.1544, 0.0488] | 0.6378 | -0.0043 [-0.0217, 0.0132] | 0.8057 | 0.0026 [-0.0021, 0.0073] | 0.2785 |

all - ref: cov-len:4/floor 0.0151 [-0.0029, 0.0331] (Holm 0.2750); cov-len:4/nofloor 0.0150 [-0.0039, 0.0338] (Holm 0.2750); cov-len:4/nofloor-df 0.0176 [-0.0004, 0.0356] (Holm 0.2603); cov-range:4/floor 0.0248 [0.0068, 0.0429] (Holm 0.1919); cov-range-adj:4/floor 0.0136 [-0.0059, 0.0332] (Holm 0.2750); 4/nofloor -0.0001 [-0.0011, 0.0009] (Holm 0.8005); 4/nofloor-df 0.0014 [0.0002, 0.0027] (Holm 0.2351)

Holm families (split n1): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9662 | 0.1198 [0.1126, 0.1270] | 0.1309 [0.0993, 0.1626] | 0.1477 [0.1221, 0.1733] | -0.0279 [-0.0528, -0.0029] | 0.1641 | -0.0167 [-0.0440, 0.0105] | 0.9457 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9662 | 0.1034 [0.0806, 0.1262] | 0.1364 [0.1048, 0.1679] | 0.1619 [0.1439, 0.1799] | -0.0585 [-0.0954, -0.0216] | 0.1641 | -0.0255 [-0.0708, 0.0197] | 0.9457 | -0.0164 [-0.0332, 0.0004] | 0.3286 | 0.0142 [-0.0247, 0.0532] | 1.0000 |
| cov-len:4/nofloor | 474 | 0.9662 | 0.1036 [0.0812, 0.1260] | 0.1361 [0.1040, 0.1683] | 0.1621 [0.1439, 0.1803] | -0.0585 [-0.0952, -0.0219] | 0.1641 | -0.0260 [-0.0719, 0.0199] | 0.9457 | -0.0162 [-0.0328, 0.0004] | 0.3286 | 0.0144 [-0.0244, 0.0533] | 1.0000 |
| cov-len:4/nofloor-df | 474 | 0.9662 | 0.1033 [0.0805, 0.1261] | 0.1378 [0.1067, 0.1689] | 0.1664 [0.1421, 0.1906] | -0.0630 [-0.1067, -0.0193] | 0.1641 | -0.0286 [-0.0800, 0.0229] | 0.9457 | -0.0165 [-0.0335, 0.0005] | 0.3286 | 0.0187 [-0.0236, 0.0610] | 1.0000 |
| cov-range:4/floor | 474 | 0.9662 | 0.1019 [0.0762, 0.1276] | 0.1433 [0.1113, 0.1752] | 0.1806 [0.1339, 0.2273] | -0.0787 [-0.1475, -0.0098] | 0.1641 | -0.0373 [-0.1132, 0.0386] | 0.9457 | -0.0179 [-0.0379, 0.0022] | 0.3286 | 0.0329 [-0.0266, 0.0924] | 0.9836 |
| cov-range-adj:4/floor | 474 | 0.9662 | 0.1029 [0.0810, 0.1249] | 0.1354 [0.1033, 0.1676] | 0.1608 [0.1351, 0.1864] | -0.0579 [-0.0977, -0.0181] | 0.1641 | -0.0253 [-0.0743, 0.0236] | 0.9457 | -0.0169 [-0.0332, -0.0006] | 0.3286 | 0.0131 [-0.0346, 0.0608] | 1.0000 |
| 4/nofloor | 474 | 0.9662 | 0.1197 [0.1123, 0.1270] | 0.1310 [0.0985, 0.1635] | 0.1478 [0.1221, 0.1734] | -0.0281 [-0.0535, -0.0027] | 0.1641 | -0.0168 [-0.0445, 0.0109] | 0.9457 | -0.0001 [-0.0005, 0.0002] | 0.4670 | 0.0001 [-0.0001, 0.0003] | 1.0000 |
| 4/nofloor-df | 474 | 0.9662 | 0.1193 [0.1109, 0.1277] | 0.1310 [0.0994, 0.1626] | 0.1480 [0.1256, 0.1704] | -0.0287 [-0.0507, -0.0067] | 0.1641 | -0.0170 [-0.0453, 0.0112] | 0.9457 | -0.0005 [-0.0017, 0.0007] | 0.4670 | 0.0004 [-0.0030, 0.0037] | 1.0000 |

all - ref: cov-len:4/floor 0.0054 [-0.0210, 0.0318] (Holm 1.0000); cov-len:4/nofloor 0.0052 [-0.0225, 0.0329] (Holm 1.0000); cov-len:4/nofloor-df 0.0068 [-0.0207, 0.0343] (Holm 1.0000); cov-range:4/floor 0.0123 [-0.0135, 0.0381] (Holm 1.0000); cov-range-adj:4/floor 0.0045 [-0.0234, 0.0324] (Holm 1.0000); 4/nofloor 0.0001 [-0.0008, 0.0009] (Holm 1.0000); 4/nofloor-df 0.0001 [-0.0040, 0.0041] (Holm 1.0000)

Holm families (split n2): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9599 | 0.1175 [0.0812, 0.1539] | 0.1246 [0.0893, 0.1600] | 0.1331 [0.1138, 0.1525] | -0.0156 [-0.0333, 0.0021] | 0.2517 | -0.0085 [-0.0253, 0.0083] | 1.0000 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9599 | 0.1003 [0.0641, 0.1365] | 0.1183 [0.0740, 0.1625] | 0.1327 [0.1045, 0.1610] | -0.0324 [-0.0592, -0.0056] | 0.2517 | -0.0145 [-0.0420, 0.0131] | 1.0000 | -0.0172 [-0.0427, 0.0083] | 0.6260 | -0.0004 [-0.0115, 0.0108] | 1.0000 |
| cov-len:4/nofloor | 474 | 0.9599 | 0.1008 [0.0650, 0.1365] | 0.1184 [0.0739, 0.1629] | 0.1330 [0.1047, 0.1612] | -0.0322 [-0.0574, -0.0070] | 0.2517 | -0.0146 [-0.0418, 0.0127] | 1.0000 | -0.0168 [-0.0406, 0.0071] | 0.6260 | -0.0002 [-0.0113, 0.0110] | 1.0000 |
| cov-len:4/nofloor-df | 474 | 0.9599 | 0.1005 [0.0638, 0.1372] | 0.1197 [0.0734, 0.1659] | 0.1365 [0.1105, 0.1624] | -0.0360 [-0.0656, -0.0064] | 0.2517 | -0.0168 [-0.0491, 0.0154] | 1.0000 | -0.0170 [-0.0418, 0.0078] | 0.6260 | 0.0034 [-0.0081, 0.0148] | 1.0000 |
| cov-range:4/floor | 474 | 0.9599 | 0.0988 [0.0585, 0.1391] | 0.1237 [0.0770, 0.1705] | 0.1476 [0.1220, 0.1731] | -0.0488 [-0.0961, -0.0014] | 0.2517 | -0.0239 [-0.0725, 0.0247] | 1.0000 | -0.0187 [-0.0445, 0.0071] | 0.6260 | 0.0144 [-0.0089, 0.0378] | 0.7030 |
| cov-range-adj:4/floor | 474 | 0.9599 | 0.0997 [0.0629, 0.1366] | 0.1174 [0.0728, 0.1620] | 0.1329 [0.1017, 0.1641] | -0.0331 [-0.0648, -0.0015] | 0.2517 | -0.0155 [-0.0473, 0.0164] | 1.0000 | -0.0178 [-0.0430, 0.0074] | 0.6260 | -0.0003 [-0.0162, 0.0157] | 1.0000 |
| 4/nofloor | 474 | 0.9599 | 0.1177 [0.0811, 0.1543] | 0.1251 [0.0909, 0.1592] | 0.1333 [0.1139, 0.1527] | -0.0156 [-0.0336, 0.0025] | 0.2517 | -0.0082 [-0.0236, 0.0072] | 1.0000 | 0.0002 [-0.0006, 0.0010] | 0.6260 | 0.0001 [0.0000, 0.0002] | 0.1817 |
| 4/nofloor-df | 474 | 0.9599 | 0.1178 [0.0815, 0.1542] | 0.1253 [0.0866, 0.1641] | 0.1333 [0.1118, 0.1548] | -0.0155 [-0.0311, 0.0000] | 0.2517 | -0.0080 [-0.0265, 0.0105] | 1.0000 | 0.0003 [-0.0003, 0.0009] | 0.6260 | 0.0002 [-0.0019, 0.0023] | 1.0000 |

all - ref: cov-len:4/floor -0.0064 [-0.0294, 0.0167] (Holm 1.0000); cov-len:4/nofloor -0.0062 [-0.0289, 0.0164] (Holm 1.0000); cov-len:4/nofloor-df -0.0050 [-0.0282, 0.0182] (Holm 1.0000); cov-range:4/floor -0.0009 [-0.0240, 0.0221] (Holm 1.0000); cov-range-adj:4/floor -0.0072 [-0.0307, 0.0162] (Holm 1.0000); 4/nofloor 0.0004 [-0.0010, 0.0018] (Holm 1.0000); 4/nofloor-df 0.0007 [-0.0031, 0.0045] (Holm 1.0000)

Holm families (split n3): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pu: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1289 [0.1014, 0.1565] | 0.1693 [0.0879, 0.2508] | -0.0404 [-0.1489, 0.0681] | 0.3846 [0.2800, 0.4891] |
| cov-len:4/floor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1143 [0.0774, 0.1513] | 0.1851 [0.0894, 0.2808] | -0.0707 [-0.1955, 0.0540] | 0.3846 [0.2800, 0.4891] |
| cov-len:4/nofloor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1147 [0.0788, 0.1506] | 0.1851 [0.0894, 0.2808] | -0.0703 [-0.1931, 0.0524] | 0.3846 [0.2800, 0.4891] |
| cov-len:4/nofloor-df | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1148 [0.0777, 0.1520] | 0.1894 [0.0968, 0.2821] | -0.0746 [-0.1955, 0.0463] | 0.3846 [0.2800, 0.4891] |
| cov-range:4/floor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1122 [0.0705, 0.1538] | 0.2000 [0.1169, 0.2830] | -0.0878 [-0.2059, 0.0303] | 0.3846 [0.2800, 0.4891] |
| cov-range-adj:4/floor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1129 [0.0763, 0.1494] | 0.1835 [0.0834, 0.2837] | -0.0707 [-0.2008, 0.0595] | 0.3846 [0.2800, 0.4891] |
| 4/nofloor | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1293 [0.1029, 0.1557] | 0.1693 [0.0879, 0.2508] | -0.0400 [-0.1475, 0.0674] | 0.3846 [0.2800, 0.4891] |
| 4/nofloor-df | 162 | 117 | 0.7222 [0.6762, 0.7682] | 0.1297 [0.1035, 0.1558] | 0.1714 [0.0848, 0.2580] | -0.0417 [-0.1542, 0.0707] | 0.3846 [0.2800, 0.4891] |

### Pu: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - (no full window) | 0.0625 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0000 / 6.4609; N=10: 0.0000 / 6.3530; N=20: 0.0000 / 6.2000; N=40: 0.0000 / 6.0547; N=all: 0.0000 / 6.2593 | 0 | - (no full window) | 0.0625 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - (no full window) | 0.0452 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - (no full window) | 0.0634 |
| 4/nofloor | 1.0000 | N=6: 0.0000 / 5.3841; N=10: 0.0000 / 5.7177; N=20: 0.0000 / 5.8900; N=40: 0.0000 / 5.9033; N=all: 0.0000 / 5.7407 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0000 / 6.4609; N=10: 0.0000 / 6.3530; N=20: 0.0000 / 6.2000; N=40: 0.0000 / 6.0547; N=all: 0.0000 / 6.2593 | 0 | - | - |

## Pw

Variants: 4/floor, cov-len:4/floor, cov-len:4/nofloor, cov-len:4/nofloor-df, cov-range:4/floor, cov-range-adj:4/floor, 4/nofloor, 4/nofloor-df; reference: 4/floor.
Variants with bit-identical per-query results (every source, every seed): none.


### Pw: split all

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1422 | 0.9543 | 0.1034 [0.0820, 0.1248] | 0.1174 [0.0925, 0.1423] | 0.1683 [0.1284, 0.2082] | -0.0649 [-0.1219, -0.0079] | 0.3007 | -0.0509 [-0.1098, 0.0080] | 0.5182 | (reference) | | | |
| cov-len:4/floor | 1422 | 0.9543 | 0.0768 [0.0476, 0.1059] | 0.1125 [0.0784, 0.1467] | 0.1654 [0.1006, 0.2302] | -0.0886 [-0.1781, 0.0008] | 0.3007 | -0.0529 [-0.1431, 0.0374] | 0.5617 | -0.0266 [-0.0357, -0.0176] | 0.0396 | -0.0029 [-0.0281, 0.0222] | 1.0000 |
| cov-len:4/nofloor | 1422 | 0.9543 | 0.0768 [0.0479, 0.1058] | 0.1125 [0.0787, 0.1463] | 0.1654 [0.1008, 0.2300] | -0.0886 [-0.1779, 0.0007] | 0.3007 | -0.0530 [-0.1432, 0.0373] | 0.5617 | -0.0265 [-0.0355, -0.0176] | 0.0396 | -0.0029 [-0.0277, 0.0219] | 1.0000 |
| cov-len:4/nofloor-df | 1422 | 0.9543 | 0.0771 [0.0486, 0.1057] | 0.1151 [0.0815, 0.1488] | 0.1713 [0.1044, 0.2382] | -0.0941 [-0.1862, -0.0021] | 0.3007 | -0.0561 [-0.1494, 0.0371] | 0.5617 | -0.0262 [-0.0352, -0.0172] | 0.0396 | 0.0029 [-0.0241, 0.0299] | 1.0000 |
| cov-range:4/floor | 1422 | 0.9543 | 0.0777 [0.0483, 0.1070] | 0.1230 [0.0905, 0.1556] | 0.1898 [0.1100, 0.2695] | -0.1121 [-0.2182, -0.0061] | 0.3007 | -0.0667 [-0.1721, 0.0386] | 0.5617 | -0.0257 [-0.0360, -0.0154] | 0.0396 | 0.0215 [-0.0184, 0.0613] | 0.7426 |
| cov-range-adj:4/floor | 1422 | 0.9543 | 0.0768 [0.0483, 0.1054] | 0.1124 [0.0777, 0.1471] | 0.1657 [0.0992, 0.2322] | -0.0889 [-0.1798, 0.0020] | 0.3007 | -0.0533 [-0.1456, 0.0389] | 0.5617 | -0.0266 [-0.0352, -0.0179] | 0.0396 | -0.0026 [-0.0293, 0.0241] | 1.0000 |
| 4/nofloor | 1422 | 0.9543 | 0.1040 [0.0839, 0.1242] | 0.1178 [0.0935, 0.1420] | 0.1686 [0.1288, 0.2083] | -0.0645 [-0.1201, -0.0089] | 0.3007 | -0.0508 [-0.1093, 0.0077] | 0.5182 | 0.0007 [-0.0007, 0.0020] | 0.2586 | 0.0002 [-0.0002, 0.0006] | 0.7426 |
| 4/nofloor-df | 1422 | 0.9543 | 0.1038 [0.0827, 0.1248] | 0.1187 [0.0940, 0.1434] | 0.1711 [0.1307, 0.2115] | -0.0673 [-0.1251, -0.0095] | 0.3007 | -0.0523 [-0.1135, 0.0088] | 0.5182 | 0.0004 [-0.0003, 0.0011] | 0.2586 | 0.0028 [0.0014, 0.0042] | 0.0944 |

all - ref: cov-len:4/floor -0.0049 [-0.0143, 0.0045] (Holm 0.8717); cov-len:4/nofloor -0.0050 [-0.0141, 0.0042] (Holm 0.8717); cov-len:4/nofloor-df -0.0023 [-0.0114, 0.0068] (Holm 0.8717); cov-range:4/floor 0.0056 [-0.0026, 0.0138] (Holm 0.6877); cov-range-adj:4/floor -0.0050 [-0.0149, 0.0049] (Holm 0.8717); 4/nofloor 0.0003 [-0.0004, 0.0011] (Holm 0.8717); 4/nofloor-df 0.0013 [-0.0019, 0.0046] (Holm 0.8717)

Holm families (split all): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: split first

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 0.6728 | 0.1384 [0.0874, 0.1894] | 0.1500 [0.0923, 0.2077] | 0.1790 [0.1281, 0.2299] | -0.0406 [-0.0416, -0.0396] | 0.0002 | -0.0289 [-0.0370, -0.0208] | 0.0294 | (reference) | | | |
| cov-len:4/floor | 162 | 0.6728 | 0.1158 [0.0924, 0.1392] | 0.1350 [0.0919, 0.1780] | 0.1731 [0.1153, 0.2310] | -0.0573 [-0.1283, 0.0136] | 0.3688 | -0.0382 [-0.1370, 0.0607] | 1.0000 | -0.0226 [-0.0890, 0.0439] | 1.0000 | -0.0059 [-0.0149, 0.0031] | 0.6453 |
| cov-len:4/nofloor | 162 | 0.6728 | 0.1161 [0.0931, 0.1390] | 0.1351 [0.0931, 0.1771] | 0.1726 [0.1135, 0.2318] | -0.0566 [-0.1290, 0.0159] | 0.3688 | -0.0375 [-0.1371, 0.0620] | 1.0000 | -0.0223 [-0.0882, 0.0436] | 1.0000 | -0.0063 [-0.0152, 0.0025] | 0.6413 |
| cov-len:4/nofloor-df | 162 | 0.6728 | 0.1198 [0.1018, 0.1378] | 0.1402 [0.1034, 0.1770] | 0.1806 [0.1111, 0.2501] | -0.0608 [-0.1369, 0.0153] | 0.3688 | -0.0404 [-0.1459, 0.0651] | 1.0000 | -0.0186 [-0.0769, 0.0397] | 1.0000 | 0.0016 [-0.0170, 0.0202] | 1.0000 |
| cov-range:4/floor | 162 | 0.6728 | 0.1291 [0.1174, 0.1407] | 0.1534 [0.1291, 0.1777] | 0.2026 [0.1011, 0.3041] | -0.0735 [-0.1701, 0.0230] | 0.3688 | -0.0492 [-0.1750, 0.0765] | 1.0000 | -0.0093 [-0.0551, 0.0364] | 1.0000 | 0.0236 [-0.0274, 0.0747] | 0.9233 |
| cov-range-adj:4/floor | 162 | 0.6728 | 0.1163 [0.0916, 0.1411] | 0.1363 [0.0947, 0.1779] | 0.1780 [0.1079, 0.2481] | -0.0617 [-0.1469, 0.0236] | 0.3688 | -0.0417 [-0.1521, 0.0687] | 1.0000 | -0.0221 [-0.0902, 0.0461] | 1.0000 | -0.0010 [-0.0205, 0.0185] | 1.0000 |
| 4/nofloor | 162 | 0.6728 | 0.1405 [0.0838, 0.1973] | 0.1519 [0.0862, 0.2176] | 0.1805 [0.1237, 0.2373] | -0.0399 [-0.0407, -0.0392] | 0.0002 | -0.0286 [-0.0380, -0.0192] | 0.0344 | 0.0022 [-0.0037, 0.0081] | 1.0000 | 0.0015 [-0.0044, 0.0074] | 1.0000 |
| 4/nofloor-df | 162 | 0.6728 | 0.1415 [0.0859, 0.1972] | 0.1534 [0.0857, 0.2211] | 0.1854 [0.1176, 0.2532] | -0.0439 [-0.0567, -0.0310] | 0.0275 | -0.0320 [-0.0341, -0.0299] | 0.0019 | 0.0032 [-0.0015, 0.0079] | 0.7119 | 0.0064 [-0.0114, 0.0243] | 1.0000 |

all - ref: cov-len:4/floor -0.0151 [-0.1152, 0.0851] (Holm 1.0000); cov-len:4/nofloor -0.0149 [-0.1141, 0.0842] (Holm 1.0000); cov-len:4/nofloor-df -0.0098 [-0.1039, 0.0842] (Holm 1.0000); cov-range:4/floor 0.0033 [-0.0786, 0.0853] (Holm 1.0000); cov-range-adj:4/floor -0.0137 [-0.1126, 0.0852] (Holm 1.0000); 4/nofloor 0.0018 [-0.0063, 0.0100] (Holm 1.0000); 4/nofloor-df 0.0034 [-0.0067, 0.0134] (Holm 1.0000)

Holm families (split first): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: split rev

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 1260 | 0.9905 | 0.0989 [0.0689, 0.1289] | 0.1132 [0.0784, 0.1481] | 0.1669 [0.1233, 0.2106] | -0.0681 [-0.1323, -0.0039] | 0.3451 | -0.0537 [-0.1202, 0.0128] | 0.5891 | (reference) | | | |
| cov-len:4/floor | 1260 | 0.9905 | 0.0717 [0.0383, 0.1052] | 0.1096 [0.0749, 0.1444] | 0.1644 [0.0932, 0.2355] | -0.0926 [-0.1920, 0.0067] | 0.3451 | -0.0547 [-0.1519, 0.0424] | 0.6030 | -0.0271 [-0.0397, -0.0145] | 0.0802 | -0.0026 [-0.0301, 0.0249] | 1.0000 |
| cov-len:4/nofloor | 1260 | 0.9905 | 0.0718 [0.0386, 0.1050] | 0.1096 [0.0750, 0.1441] | 0.1645 [0.0934, 0.2356] | -0.0927 [-0.1921, 0.0066] | 0.3451 | -0.0550 [-0.1522, 0.0423] | 0.6030 | -0.0271 [-0.0397, -0.0144] | 0.0802 | -0.0024 [-0.0299, 0.0250] | 1.0000 |
| cov-len:4/nofloor-df | 1260 | 0.9905 | 0.0716 [0.0383, 0.1050] | 0.1119 [0.0772, 0.1466] | 0.1701 [0.0963, 0.2439] | -0.0984 [-0.2009, 0.0040] | 0.3451 | -0.0581 [-0.1586, 0.0423] | 0.6030 | -0.0272 [-0.0400, -0.0145] | 0.0802 | 0.0031 [-0.0270, 0.0332] | 1.0000 |
| cov-range:4/floor | 1260 | 0.9905 | 0.0710 [0.0365, 0.1056] | 0.1191 [0.0848, 0.1535] | 0.1881 [0.0996, 0.2767] | -0.1171 [-0.2348, 0.0006] | 0.3451 | -0.0690 [-0.1826, 0.0447] | 0.6030 | -0.0278 [-0.0408, -0.0149] | 0.0802 | 0.0212 [-0.0237, 0.0661] | 1.0000 |
| cov-range-adj:4/floor | 1260 | 0.9905 | 0.0717 [0.0390, 0.1045] | 0.1094 [0.0741, 0.1446] | 0.1642 [0.0912, 0.2372] | -0.0924 [-0.1931, 0.0083] | 0.3451 | -0.0548 [-0.1533, 0.0437] | 0.6030 | -0.0271 [-0.0399, -0.0144] | 0.0802 | -0.0028 [-0.0321, 0.0266] | 1.0000 |
| 4/nofloor | 1260 | 0.9905 | 0.0994 [0.0699, 0.1288] | 0.1134 [0.0783, 0.1485] | 0.1670 [0.1236, 0.2105] | -0.0677 [-0.1305, -0.0048] | 0.3451 | -0.0536 [-0.1200, 0.0127] | 0.5891 | 0.0005 [-0.0006, 0.0016] | 0.3886 | 0.0001 [-0.0004, 0.0005] | 1.0000 |
| 4/nofloor-df | 1260 | 0.9905 | 0.0989 [0.0689, 0.1290] | 0.1143 [0.0789, 0.1497] | 0.1692 [0.1247, 0.2138] | -0.0703 [-0.1353, -0.0054] | 0.3451 | -0.0550 [-0.1242, 0.0143] | 0.5891 | 0.0000 [-0.0002, 0.0003] | 0.5673 | 0.0023 [0.0012, 0.0034] | 0.0893 |

all - ref: cov-len:4/floor -0.0036 [-0.0131, 0.0060] (Holm 0.9918); cov-len:4/nofloor -0.0037 [-0.0135, 0.0061] (Holm 0.9918); cov-len:4/nofloor-df -0.0013 [-0.0112, 0.0086] (Holm 0.9918); cov-range:4/floor 0.0059 [-0.0029, 0.0148] (Holm 0.7169); cov-range-adj:4/floor -0.0039 [-0.0122, 0.0045] (Holm 0.9272); 4/nofloor 0.0002 [-0.0001, 0.0004] (Holm 0.8355); 4/nofloor-df 0.0011 [-0.0021, 0.0043] (Holm 0.9918)

Holm families (split rev): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: split n1

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9810 | 0.1060 [0.0884, 0.1236] | 0.1309 [0.1016, 0.1602] | 0.2234 [0.1400, 0.3069] | -0.1174 [-0.2138, -0.0210] | 0.2695 | -0.0926 [-0.1896, 0.0044] | 0.4262 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9810 | 0.0830 [0.0484, 0.1176] | 0.1402 [0.0987, 0.1817] | 0.2376 [0.1258, 0.3494] | -0.1545 [-0.2961, -0.0130] | 0.2695 | -0.0974 [-0.2311, 0.0363] | 0.4262 | -0.0230 [-0.0412, -0.0048] | 0.1832 | 0.0141 [-0.0148, 0.0431] | 0.5684 |
| cov-len:4/nofloor | 474 | 0.9810 | 0.0831 [0.0486, 0.1175] | 0.1401 [0.0990, 0.1813] | 0.2377 [0.1249, 0.3506] | -0.1547 [-0.2969, -0.0125] | 0.2695 | -0.0976 [-0.2318, 0.0366] | 0.4262 | -0.0230 [-0.0409, -0.0050] | 0.1832 | 0.0143 [-0.0157, 0.0443] | 0.5684 |
| cov-len:4/nofloor-df | 474 | 0.9810 | 0.0829 [0.0493, 0.1165] | 0.1433 [0.1041, 0.1825] | 0.2451 [0.1289, 0.3613] | -0.1622 [-0.3074, -0.0170] | 0.2695 | -0.1018 [-0.2385, 0.0350] | 0.4262 | -0.0231 [-0.0402, -0.0060] | 0.1832 | 0.0216 [-0.0113, 0.0546] | 0.5288 |
| cov-range:4/floor | 474 | 0.9810 | 0.0824 [0.0489, 0.1159] | 0.1523 [0.1181, 0.1865] | 0.2661 [0.1397, 0.3924] | -0.1837 [-0.3391, -0.0283] | 0.2695 | -0.1138 [-0.2576, 0.0300] | 0.4262 | -0.0236 [-0.0404, -0.0069] | 0.1832 | 0.0426 [-0.0003, 0.0856] | 0.3540 |
| cov-range-adj:4/floor | 474 | 0.9810 | 0.0826 [0.0484, 0.1167] | 0.1396 [0.0962, 0.1830] | 0.2378 [0.1287, 0.3470] | -0.1553 [-0.2941, -0.0165] | 0.2695 | -0.0983 [-0.2302, 0.0336] | 0.4262 | -0.0235 [-0.0413, -0.0057] | 0.1832 | 0.0144 [-0.0118, 0.0406] | 0.5684 |
| 4/nofloor | 474 | 0.9810 | 0.1063 [0.0901, 0.1224] | 0.1313 [0.1023, 0.1603] | 0.2235 [0.1401, 0.3069] | -0.1172 [-0.2122, -0.0222] | 0.2695 | -0.0922 [-0.1876, 0.0032] | 0.4262 | 0.0002 [-0.0012, 0.0017] | 1.0000 | 0.0001 [-0.0001, 0.0002] | 0.5684 |
| 4/nofloor-df | 474 | 0.9810 | 0.1057 [0.0860, 0.1254] | 0.1331 [0.1033, 0.1630] | 0.2265 [0.1412, 0.3119] | -0.1208 [-0.2195, -0.0221] | 0.2695 | -0.0934 [-0.1913, 0.0045] | 0.4262 | -0.0003 [-0.0028, 0.0021] | 1.0000 | 0.0031 [-0.0004, 0.0066] | 0.3776 |

all - ref: cov-len:4/floor 0.0093 [-0.0037, 0.0224] (Holm 0.3545); cov-len:4/nofloor 0.0092 [-0.0035, 0.0219] (Holm 0.3545); cov-len:4/nofloor-df 0.0124 [0.0017, 0.0232] (Holm 0.1903); cov-range:4/floor 0.0214 [0.0158, 0.0271] (Holm 0.0262); cov-range-adj:4/floor 0.0087 [-0.0060, 0.0234] (Holm 0.3545); 4/nofloor 0.0004 [-0.0012, 0.0021] (Holm 0.3813); 4/nofloor-df 0.0022 [0.0015, 0.0029] (Holm 0.0317)

Holm families (split n1): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: split n2

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9494 | 0.1051 [0.0799, 0.1304] | 0.1159 [0.0857, 0.1462] | 0.1552 [0.1284, 0.1821] | -0.0501 [-0.1022, 0.0019] | 0.3935 | -0.0393 [-0.0964, 0.0178] | 0.7746 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9494 | 0.0778 [0.0534, 0.1022] | 0.1098 [0.0775, 0.1421] | 0.1462 [0.0837, 0.2087] | -0.0684 [-0.1501, 0.0133] | 0.3935 | -0.0364 [-0.1238, 0.0509] | 0.7746 | -0.0273 [-0.0334, -0.0213] | 0.0105 | -0.0091 [-0.0486, 0.0305] | 1.0000 |
| cov-len:4/nofloor | 474 | 0.9494 | 0.0778 [0.0538, 0.1019] | 0.1096 [0.0781, 0.1410] | 0.1456 [0.0852, 0.2061] | -0.0678 [-0.1475, 0.0119] | 0.3935 | -0.0361 [-0.1214, 0.0493] | 0.7746 | -0.0273 [-0.0332, -0.0214] | 0.0105 | -0.0096 [-0.0469, 0.0277] | 1.0000 |
| cov-len:4/nofloor-df | 474 | 0.9494 | 0.0782 [0.0539, 0.1025] | 0.1122 [0.0795, 0.1449] | 0.1522 [0.0911, 0.2134] | -0.0740 [-0.1554, 0.0074] | 0.3935 | -0.0400 [-0.1278, 0.0478] | 0.7746 | -0.0269 [-0.0317, -0.0220] | 0.0105 | -0.0030 [-0.0406, 0.0345] | 1.0000 |
| cov-range:4/floor | 474 | 0.9494 | 0.0787 [0.0507, 0.1066] | 0.1195 [0.0840, 0.1551] | 0.1739 [0.1002, 0.2476] | -0.0952 [-0.1929, 0.0024] | 0.3935 | -0.0544 [-0.1560, 0.0473] | 0.7746 | -0.0265 [-0.0303, -0.0226] | 0.0080 | 0.0187 [-0.0315, 0.0689] | 1.0000 |
| cov-range-adj:4/floor | 474 | 0.9494 | 0.0779 [0.0534, 0.1024] | 0.1093 [0.0755, 0.1431] | 0.1461 [0.0809, 0.2114] | -0.0682 [-0.1538, 0.0173] | 0.3935 | -0.0368 [-0.1297, 0.0560] | 0.7746 | -0.0272 [-0.0324, -0.0220] | 0.0105 | -0.0091 [-0.0504, 0.0322] | 1.0000 |
| 4/nofloor | 474 | 0.9494 | 0.1058 [0.0820, 0.1295] | 0.1164 [0.0869, 0.1459] | 0.1557 [0.1279, 0.1835] | -0.0499 [-0.1015, 0.0016] | 0.3935 | -0.0393 [-0.0964, 0.0178] | 0.7746 | 0.0007 [-0.0012, 0.0025] | 0.5098 | 0.0005 [-0.0015, 0.0025] | 1.0000 |
| 4/nofloor-df | 474 | 0.9494 | 0.1049 [0.0789, 0.1308] | 0.1174 [0.0854, 0.1493] | 0.1579 [0.1312, 0.1846] | -0.0530 [-0.1056, -0.0005] | 0.3935 | -0.0405 [-0.0991, 0.0181] | 0.7746 | -0.0002 [-0.0024, 0.0019] | 0.6695 | 0.0026 [0.0008, 0.0045] | 0.1694 |

all - ref: cov-len:4/floor -0.0061 [-0.0206, 0.0083] (Holm 1.0000); cov-len:4/nofloor -0.0064 [-0.0198, 0.0071] (Holm 1.0000); cov-len:4/nofloor-df -0.0037 [-0.0169, 0.0095] (Holm 1.0000); cov-range:4/floor 0.0036 [-0.0115, 0.0188] (Holm 1.0000); cov-range-adj:4/floor -0.0066 [-0.0206, 0.0074] (Holm 1.0000); 4/nofloor 0.0005 [-0.0020, 0.0030] (Holm 1.0000); 4/nofloor-df 0.0015 [-0.0027, 0.0056] (Holm 1.0000)

Holm families (split n2): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: split n3

| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | all - flat | p Holm | distance - ref (4/floor) | p Holm | flat - ref | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4/floor | 474 | 0.9325 | 0.0990 [0.0733, 0.1246] | 0.1055 [0.0800, 0.1310] | 0.1263 [0.1133, 0.1392] | -0.0273 [-0.0526, -0.0020] | 0.3271 | -0.0208 [-0.0455, 0.0039] | 0.5467 | (reference) | | | |
| cov-len:4/floor | 474 | 0.9325 | 0.0695 [0.0411, 0.0979] | 0.0876 [0.0558, 0.1194] | 0.1124 [0.0914, 0.1333] | -0.0429 [-0.0906, 0.0048] | 0.3271 | -0.0248 [-0.0762, 0.0267] | 0.8700 | -0.0295 [-0.0441, -0.0149] | 0.0811 | -0.0139 [-0.0289, 0.0011] | 0.4011 |
| cov-len:4/nofloor | 474 | 0.9325 | 0.0696 [0.0414, 0.0979] | 0.0877 [0.0555, 0.1199] | 0.1129 [0.0913, 0.1345] | -0.0433 [-0.0921, 0.0055] | 0.3271 | -0.0252 [-0.0781, 0.0277] | 0.8700 | -0.0293 [-0.0445, -0.0142] | 0.0811 | -0.0134 [-0.0299, 0.0032] | 0.4448 |
| cov-len:4/nofloor-df | 474 | 0.9325 | 0.0702 [0.0426, 0.0979] | 0.0899 [0.0574, 0.1224] | 0.1165 [0.0913, 0.1416] | -0.0462 [-0.0986, 0.0062] | 0.3271 | -0.0266 [-0.0838, 0.0306] | 0.8700 | -0.0287 [-0.0449, -0.0125] | 0.0811 | -0.0098 [-0.0307, 0.0110] | 0.7209 |
| cov-range:4/floor | 474 | 0.9325 | 0.0719 [0.0452, 0.0986] | 0.0973 [0.0655, 0.1291] | 0.1294 [0.0880, 0.1708] | -0.0575 [-0.1250, 0.0100] | 0.3271 | -0.0321 [-0.1045, 0.0403] | 0.8700 | -0.0270 [-0.0447, -0.0094] | 0.0811 | 0.0031 [-0.0317, 0.0379] | 1.0000 |
| cov-range-adj:4/floor | 474 | 0.9325 | 0.0700 [0.0428, 0.0972] | 0.0884 [0.0582, 0.1186] | 0.1133 [0.0878, 0.1387] | -0.0433 [-0.0935, 0.0069] | 0.3271 | -0.0249 [-0.0781, 0.0284] | 0.8700 | -0.0290 [-0.0425, -0.0154] | 0.0811 | -0.0130 [-0.0310, 0.0050] | 0.4481 |
| 4/nofloor | 474 | 0.9325 | 0.1001 [0.0741, 0.1260] | 0.1056 [0.0794, 0.1317] | 0.1264 [0.1136, 0.1393] | -0.0264 [-0.0501, -0.0027] | 0.3271 | -0.0209 [-0.0458, 0.0040] | 0.5467 | 0.0011 [-0.0007, 0.0028] | 0.2290 | 0.0002 [-0.0009, 0.0012] | 1.0000 |
| 4/nofloor-df | 474 | 0.9325 | 0.1007 [0.0780, 0.1235] | 0.1057 [0.0819, 0.1296] | 0.1288 [0.1192, 0.1385] | -0.0281 [-0.0563, 0.0001] | 0.3271 | -0.0231 [-0.0538, 0.0076] | 0.5467 | 0.0018 [-0.0012, 0.0047] | 0.2290 | 0.0026 [-0.0062, 0.0113] | 1.0000 |

all - ref: cov-len:4/floor -0.0179 [-0.0368, 0.0011] (Holm 0.3362); cov-len:4/nofloor -0.0177 [-0.0371, 0.0016] (Holm 0.3362); cov-len:4/nofloor-df -0.0156 [-0.0354, 0.0042] (Holm 0.3362); cov-range:4/floor -0.0082 [-0.0283, 0.0120] (Holm 0.6679); cov-range-adj:4/floor -0.0171 [-0.0334, -0.0007] (Holm 0.3221); 4/nofloor 0.0001 [-0.0014, 0.0015] (Holm 1.0000); 4/nofloor-df 0.0003 [-0.0060, 0.0065] (Holm 1.0000)

Holm families (split n3): distance - flat m = 8. all - flat m = 8. distance - ref m = 7. all - ref m = 7. flat - ref m = 7.

### Pw: matches at first visits (false matches; every query when the stream has no revisit)

| variant | first-visit queries | matched | share matched | err distance (matched) | err local (matched) | distance - local (matched) | dtrue_top (matched) |
|---|---|---|---|---|---|---|---|
| 4/floor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.1197 [0.1149, 0.1245] | 0.1802 [0.1663, 0.1941] | -0.0605 [-0.0714, -0.0496] | 0.3973 [0.2780, 0.5166] |
| cov-len:4/floor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.0940 [0.0333, 0.1547] | 0.1810 [0.1194, 0.2426] | -0.0870 [-0.2082, 0.0342] | 0.3973 [0.2780, 0.5166] |
| cov-len:4/nofloor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.0942 [0.0336, 0.1549] | 0.1801 [0.1169, 0.2433] | -0.0859 [-0.2090, 0.0373] | 0.3973 [0.2780, 0.5166] |
| cov-len:4/nofloor-df | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.0943 [0.0355, 0.1532] | 0.1865 [0.1154, 0.2577] | -0.0922 [-0.2218, 0.0374] | 0.3973 [0.2780, 0.5166] |
| cov-range:4/floor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.0955 [0.0398, 0.1512] | 0.2072 [0.0989, 0.3156] | -0.1117 [-0.2756, 0.0522] | 0.3973 [0.2780, 0.5166] |
| cov-range-adj:4/floor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.0942 [0.0329, 0.1554] | 0.1880 [0.1038, 0.2721] | -0.0938 [-0.2379, 0.0503] | 0.3973 [0.2780, 0.5166] |
| 4/nofloor | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.1208 [0.1128, 0.1288] | 0.1803 [0.1661, 0.1946] | -0.0595 [-0.0693, -0.0498] | 0.3973 [0.2780, 0.5166] |
| 4/nofloor-df | 162 | 109 | 0.6728 [0.5571, 0.7886] | 0.1183 [0.1043, 0.1323] | 0.1839 [0.1651, 0.2027] | -0.0656 [-0.0940, -0.0372] | 0.3973 [0.2780, 0.5166] |

### Pw: s_t^2 / noise variance by batch size (share below 0.25, mean of the stream medians), guard hits; alpha of the cov-* rules

| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows (share < 1) | alpha partial windows |
|---|---|---|---|---|---|
| 4/floor | 1.0000 | N=6: 0.0000 / 5.7916; N=10: 0.0000 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0000 / 6.2410 | 0 | - | - |
| cov-len:4/floor | 1.0000 | N=6: 0.0000 / 5.7916; N=10: 0.0000 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0000 / 6.2410 | 0 | - (no full window) | 0.1694 |
| cov-len:4/nofloor | 1.0000 | N=6: 0.0029 / 5.7916; N=10: 0.0006 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0009 / 6.2410 | 0 | - (no full window) | 0.1694 |
| cov-len:4/nofloor-df | 1.0000 | N=6: 0.0029 / 6.9499; N=10: 0.0006 / 6.7790; N=20: 0.0000 / 6.7692; N=40: 0.0000 / 6.6833; N=all: 0.0009 / 6.7915 | 0 | - (no full window) | 0.1694 |
| cov-range:4/floor | 1.0000 | N=6: 0.0000 / 5.7916; N=10: 0.0000 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0000 / 6.2410 | 0 | - (no full window) | 0.1228 |
| cov-range-adj:4/floor | 1.0000 | N=6: 0.0000 / 5.7916; N=10: 0.0000 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0000 / 6.2410 | 0 | - (no full window) | 0.1725 |
| 4/nofloor | 1.0000 | N=6: 0.0029 / 5.7916; N=10: 0.0006 / 6.1011; N=20: 0.0000 / 6.4307; N=40: 0.0000 / 6.5162; N=all: 0.0009 / 6.2410 | 0 | - | - |
| 4/nofloor-df | 1.0000 | N=6: 0.0029 / 6.9499; N=10: 0.0006 / 6.7790; N=20: 0.0000 / 6.7692; N=40: 0.0000 / 6.6833; N=all: 0.0009 / 6.7915 | 0 | - | - |
