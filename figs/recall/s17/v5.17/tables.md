# v5.17: numerical audit of the moving grid filter (exploratory)

**All four readings hold: the grid is supported as the scalar implementation of the same filter in new code; nothing follows about retrieval, several calibration parameters, or v5.12, which keeps its particle filter. No retuning.**

Runs: 24 fresh seeds (four rows per batch under three kinds of boundaries, and a drifting stream of 20 rows per batch: SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2)); historical rows, no role: 6 R4, 6 R20, 6 P4, 6 P20, 6 times mode 0 (one data set). 4 repetitions of every particle arm. Specification docs/notes/v517_spec.md; definitions tools/recall_grid/summarize_v517.py.

One model, several implementations. Minutes. flat = no history; veto = 0.75 history + 0.25 flat where the arm's own evidence lets it. Every repetition is scored, then averaged, then the stream seeds.

## Readings (all four required; point values decide)

- reading 1: **yes**, reading 2: **yes**, reading 3: **yes**, reading 4: **yes**

| reading | law | what | limit | value | met |
|---|---|---|---|---|---|
| 1 | flat | RMS difference of the posterior means, min | <= 0.005 | 0.00001 | yes |
| 1 | flat | 99th percentile of the interval-end differences, min | <= 0.01 | 0.00104 | yes |
| 1 | veto | RMS difference of the posterior means, min | <= 0.005 | 0.00001 | yes |
| 1 | veto | 99th percentile of the interval-end differences, min | <= 0.01 | 0.00104 | yes |
| 1 | veto | equal vetoes among the fired queries, n <= 6 | >= 0.995 | 1.00000 | yes |
| 2 | flat | RMSE, true boundaries: grid minus standard, min | <= 0.01 | -0.0006 [-0.0012, +0.0001] | yes |
| 2 | flat | early first-visit MAE, true boundaries: grid minus standard, min | <= 0.01 | +0.0001 [-0.0012, +0.0014] | yes |
| 2 | flat | early revisit MAE, true boundaries: grid minus standard, min | <= 0.01 | -0.0006 [-0.0016, +0.0004] | yes |
| 2 | flat | coverage, 5-25 min, true boundaries: standard minus grid | <= 0.01 | -0.0011 [-0.0026, +0.0004] | yes |
| 2 | veto | RMSE, true boundaries: grid minus standard, min | <= 0.01 | -0.0005 [-0.0012, +0.0002] | yes |
| 2 | veto | early first-visit MAE, true boundaries: grid minus standard, min | <= 0.01 | +0.0000 [-0.0021, +0.0021] | yes |
| 2 | veto | early revisit MAE, true boundaries: grid minus standard, min | <= 0.01 | +0.0003 [-0.0011, +0.0018] | yes |
| 2 | veto | coverage, 5-25 min, true boundaries: standard minus grid | <= 0.01 | -0.0005 [-0.0021, +0.0010] | yes |
| 3 | flat | mean RMSE ratio to the standard over the three families | <= 0.95 | 0.8262 [0.8078, 0.8449] | yes |
| 3 | flat | upper end of its 95 % interval | < 1 | 0.8449 | yes |
| 3 | flat | RMSE over the best particle arm's, four, delayed | <= 1.02 | 0.9878 (best: PF 4,096) | yes |
| 3 | flat | RMSE over the best particle arm's, four, missed | <= 1.02 | 0.9899 (best: PF 4,096) | yes |
| 3 | flat | RMSE over the best particle arm's, drift, uninterrupted | <= 1.02 | 0.9632 (best: PF 4,096) | yes |
| 3 | veto | mean RMSE ratio to the standard over the three families | <= 0.95 | 0.8213 [0.8033, 0.8405] | yes |
| 3 | veto | upper end of its 95 % interval | < 1 | 0.8405 | yes |
| 3 | veto | RMSE over the best particle arm's, four, delayed | <= 1.02 | 0.9872 (best: PF 4,096) | yes |
| 3 | veto | RMSE over the best particle arm's, four, missed | <= 1.02 | 0.9888 (best: PF 4,096) | yes |
| 3 | veto | RMSE over the best particle arm's, drift, uninterrupted | <= 1.02 | 0.9632 (best: PF 4,096) | yes |
| 4 | both | time over the efficient 1,024 filter's, all fresh settings | <= 1 | 0.6785 (single repeats 0.6800, 0.6739, 0.6735) | yes |

In brackets: 95 % intervals over the stream seeds (readings 2 and 3), the single repeats (reading 4). They have no role except the upper end in reading 3. Reading 2 is asked of the fresh streams with true boundaries, the only such setting with a role; the historical ones are at the end. Reading 4 is asked of the four fresh settings together; in the drifting stream alone, without memory, the ratio is 1.0718.

Share of the grid's gain over the standard that other particle filters reach (no limit, no verdict): flat: PF 1,024, stratified ancestors 0 %, PF 1,024, stratified redraws 72 %, PF 4,096 91 %; veto: PF 1,024, stratified ancestors 0 %, PF 1,024, stratified redraws 72 %, PF 4,096 91 %. What stratification reaches is credited to the finite-particle approximation, not to the grid as such (specification).

## Fresh families without a (timely) boundary: RMSE

Ratio to the standard with its interval over the stream seeds; the last columns: mean ratio over the three families, share of the grid's gain.
### flat

| arm | four, delayed | four, missed | drift, uninterrupted | mean ratio | gain reached |
|---|---|---|---|---|---|
| grid 1,201 | 0.5800; 0.8604 [0.8308, 0.8902] | 0.5198; 0.8854 [0.8547, 0.9164] | 0.4972; 0.7328 [0.7118, 0.7533] | 0.8262 [0.8078, 0.8449] | 100 % [100 %, 100 %] |
| grid 4,801 | 0.5800; 0.8604 [0.8308, 0.8902] | 0.5198; 0.8854 [0.8547, 0.9164] | 0.4972; 0.7328 [0.7118, 0.7533] | 0.8262 [0.8078, 0.8449] | 100 % [100 %, 100 %] |
| PF 512 | 0.9306; 1.3804 [1.2893, 1.4806] | 0.7659; 1.3044 [1.2307, 1.3829] | 0.9683; 1.4272 [1.3707, 1.4904] | 1.3707 [1.3267, 1.4161] | -213 % [-251 %, -181 %] |
| PF 1,024 (standard) | 0.6741; 1.0000 [1.0000, 1.0000] | 0.5871; 1.0000 [1.0000, 1.0000] | 0.6785; 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 0 % [0 %, 0 %] |
| PF 1,201 | 0.6298; 0.9343 [0.9034, 0.9654] | 0.5732; 0.9764 [0.9309, 1.0269] | 0.6383; 0.9408 [0.9188, 0.9663] | 0.9505 [0.9292, 0.9723] | 28 % [17 %, 38 %] |
| PF 4,096 | 0.5871; 0.8709 [0.8427, 0.9002] | 0.5251; 0.8944 [0.8659, 0.9229] | 0.5162; 0.7609 [0.7411, 0.7810] | 0.8421 [0.8245, 0.8600] | 91 % [89 %, 93 %] |
| PF 1,024, stratified ancestors | 0.6601; 0.9792 [0.9541, 1.0056] | 0.5855; 0.9973 [0.9507, 1.0486] | 0.6933; 1.0218 [0.9871, 1.0601] | 0.9995 [0.9747, 1.0247] | 0 % [-15 %, 14 %] |
| PF 1,024, stratified redraws | 0.5927; 0.8792 [0.8492, 0.9102] | 0.5286; 0.9003 [0.8686, 0.9340] | 0.5724; 0.8437 [0.8270, 0.8601] | 0.8744 [0.8546, 0.8951] | 72 % [67 %, 76 %] |
| existing, 1,024 | 0.6549; 0.9714 [0.9376, 1.0074] | 0.5841; 0.9949 [0.9437, 1.0569] | 0.6810; 1.0038 [0.9741, 1.0357] | 0.9901 [0.9619, 1.0224] | 6 % [-14 %, 20 %] |

### veto

| arm | four, delayed | four, missed | drift, uninterrupted | mean ratio | gain reached |
|---|---|---|---|---|---|
| grid 1,201 | 0.5657; 0.8554 [0.8258, 0.8855] | 0.4878; 0.8756 [0.8451, 0.9084] | 0.4972; 0.7328 [0.7118, 0.7533] | 0.8213 [0.8033, 0.8405] | 100 % [100 %, 100 %] |
| grid 4,801 | 0.5657; 0.8554 [0.8258, 0.8855] | 0.4878; 0.8756 [0.8451, 0.9084] | 0.4972; 0.7328 [0.7118, 0.7533] | 0.8213 [0.8033, 0.8405] | 100 % [100 %, 100 %] |
| PF 512 | 0.9040; 1.3670 [1.2821, 1.4588] | 0.7404; 1.3290 [1.2511, 1.4099] | 0.9683; 1.4272 [1.3707, 1.4904] | 1.3744 [1.3297, 1.4208] | -209 % [-248 %, -177 %] |
| PF 1,024 (standard) | 0.6613; 1.0000 [1.0000, 1.0000] | 0.5571; 1.0000 [1.0000, 1.0000] | 0.6785; 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 0 % [0 %, 0 %] |
| PF 1,201 | 0.6161; 0.9317 [0.9005, 0.9631] | 0.5432; 0.9752 [0.9272, 1.0291] | 0.6383; 0.9408 [0.9188, 0.9663] | 0.9492 [0.9270, 0.9723] | 28 % [17 %, 39 %] |
| PF 4,096 | 0.5730; 0.8665 [0.8383, 0.8961] | 0.4933; 0.8856 [0.8558, 0.9154] | 0.5162; 0.7609 [0.7411, 0.7810] | 0.8376 [0.8204, 0.8562] | 91 % [89 %, 93 %] |
| PF 1,024, stratified ancestors | 0.6474; 0.9790 [0.9529, 1.0067] | 0.5558; 0.9977 [0.9485, 1.0532] | 0.6933; 1.0218 [0.9871, 1.0601] | 0.9995 [0.9735, 1.0268] | 0 % [-16 %, 14 %] |
| PF 1,024, stratified redraws | 0.5790; 0.8755 [0.8457, 0.9066] | 0.4971; 0.8923 [0.8592, 0.9282] | 0.5724; 0.8437 [0.8270, 0.8601] | 0.8705 [0.8510, 0.8916] | 72 % [67 %, 76 %] |
| existing, 1,024 | 0.6426; 0.9718 [0.9375, 1.0088] | 0.5557; 0.9975 [0.9426, 1.0657] | 0.6810; 1.0038 [0.9741, 1.0357] | 0.9910 [0.9619, 1.0247] | 5 % [-15 %, 20 %] |

## Fresh, true boundaries

In brackets: difference to the standard and its interval over the stream seeds.
### flat

| arm | RMSE | MAE first, n <= 3 | MAE rev, n <= 3 | coverage, 5-25 min |
|---|---|---|---|---|
| grid 1,201 | 0.5135 (-0.0006 [-0.0012, +0.0001]) | 0.4908 (+0.0001 [-0.0012, +0.0014]) | 0.5487 (-0.0006 [-0.0016, +0.0004]) | 0.9809 (+0.0011 [-0.0004, +0.0026]) |
| grid 4,801 | 0.5135 (-0.0006 [-0.0012, +0.0001]) | 0.4908 (+0.0001 [-0.0012, +0.0014]) | 0.5487 (-0.0006 [-0.0016, +0.0004]) | 0.9809 (+0.0011 [-0.0004, +0.0026]) |
| PF 512 | 0.5134 (-0.0007 [-0.0019, +0.0006]) | 0.4904 (-0.0003 [-0.0021, +0.0016]) | 0.5501 (+0.0008 [-0.0003, +0.0019]) | 0.9791 (-0.0008 [-0.0029, +0.0014]) |
| PF 1,024 (standard) | 0.5141 (+0.0000 [+0.0000, +0.0000]) | 0.4907 (+0.0000 [+0.0000, +0.0000]) | 0.5492 (+0.0000 [+0.0000, +0.0000]) | 0.9798 (+0.0000 [+0.0000, +0.0000]) |
| PF 1,201 | 0.5135 (-0.0006 [-0.0015, +0.0003]) | 0.4909 (+0.0002 [-0.0009, +0.0013]) | 0.5489 (-0.0003 [-0.0011, +0.0005]) | 0.9796 (-0.0002 [-0.0016, +0.0012]) |
| PF 4,096 | 0.5137 (-0.0004 [-0.0012, +0.0004]) | 0.4910 (+0.0003 [-0.0012, +0.0018]) | 0.5491 (-0.0001 [-0.0012, +0.0009]) | 0.9805 (+0.0007 [-0.0002, +0.0015]) |
| PF 1,024, stratified ancestors | 0.5139 (-0.0002 [-0.0011, +0.0007]) | 0.4913 (+0.0006 [-0.0010, +0.0023]) | 0.5485 (-0.0007 [-0.0017, +0.0003]) | 0.9800 (+0.0002 [-0.0006, +0.0011]) |
| PF 1,024, stratified redraws | 0.5138 (-0.0003 [-0.0011, +0.0005]) | 0.4903 (-0.0004 [-0.0014, +0.0006]) | 0.5490 (-0.0003 [-0.0011, +0.0005]) | 0.9799 (+0.0001 [-0.0007, +0.0009]) |
| existing, 1,024 | 0.5137 (-0.0004 [-0.0011, +0.0003]) | 0.4907 (+0.0000 [+0.0000, +0.0000]) | 0.5492 (+0.0000 [+0.0000, +0.0000]) | 0.9800 (+0.0002 [-0.0003, +0.0008]) |

### veto

| arm | RMSE | MAE first, n <= 3 | MAE rev, n <= 3 | coverage, 5-25 min |
|---|---|---|---|---|
| grid 1,201 | 0.4786 (-0.0005 [-0.0012, +0.0002]) | 0.5631 (+0.0000 [-0.0021, +0.0021]) | 0.3390 (+0.0003 [-0.0011, +0.0018]) | 0.9783 (+0.0005 [-0.0010, +0.0021]) |
| grid 4,801 | 0.4786 (-0.0005 [-0.0012, +0.0002]) | 0.5631 (+0.0000 [-0.0021, +0.0021]) | 0.3390 (+0.0003 [-0.0011, +0.0018]) | 0.9783 (+0.0005 [-0.0010, +0.0021]) |
| PF 512 | 0.4791 (-0.0001 [-0.0014, +0.0013]) | 0.5648 (+0.0017 [-0.0024, +0.0058]) | 0.3400 (+0.0014 [-0.0006, +0.0034]) | 0.9779 (+0.0001 [-0.0014, +0.0016]) |
| PF 1,024 (standard) | 0.4792 (+0.0000 [+0.0000, +0.0000]) | 0.5631 (+0.0000 [+0.0000, +0.0000]) | 0.3386 (+0.0000 [+0.0000, +0.0000]) | 0.9778 (+0.0000 [+0.0000, +0.0000]) |
| PF 1,201 | 0.4787 (-0.0004 [-0.0014, +0.0005]) | 0.5639 (+0.0008 [-0.0016, +0.0031]) | 0.3391 (+0.0005 [-0.0007, +0.0016]) | 0.9784 (+0.0007 [-0.0007, +0.0020]) |
| PF 4,096 | 0.4787 (-0.0005 [-0.0013, +0.0004]) | 0.5634 (+0.0002 [-0.0021, +0.0026]) | 0.3394 (+0.0007 [-0.0007, +0.0022]) | 0.9788 (+0.0011 [-0.0002, +0.0024]) |
| PF 1,024, stratified ancestors | 0.4793 (+0.0002 [-0.0007, +0.0010]) | 0.5651 (+0.0019 [-0.0004, +0.0043]) | 0.3402 (+0.0015 [+0.0000, +0.0030]) | 0.9783 (+0.0005 [-0.0009, +0.0020]) |
| PF 1,024, stratified redraws | 0.4787 (-0.0004 [-0.0013, +0.0004]) | 0.5630 (-0.0001 [-0.0020, +0.0018]) | 0.3392 (+0.0005 [-0.0013, +0.0023]) | 0.9782 (+0.0004 [-0.0007, +0.0016]) |
| existing, 1,024 | 0.4787 (-0.0005 [-0.0013, +0.0004]) | 0.5631 (+0.0000 [+0.0000, +0.0000]) | 0.3386 (+0.0000 [+0.0000, +0.0000]) | 0.9782 (+0.0004 [-0.0001, +0.0010]) |

## Recovery by lag after a change (fresh, no role)

Root mean square error at the batch of the change (lag 0), the next ones, and all later ones. Two batches late: the boundary comes at lag 2. First two: the share of the standard's extra squared error over the grid's that falls at lags 0 and 1.
### flat

| changes | arm | lag 0 | lag 1 | lag 2 | lag 3 | lag 4 | lag 5 | > 5 | first two |
|---|---|---|---|---|---|---|---|---|---|
| four, delayed: every change | grid 1,201 | 1.0833 | 0.6326 | 0.8655 | 0.6016 | 0.5611 | 0.4480 | 0.3916 |  |
| four, delayed: every change | grid 4,801 | 1.0833 | 0.6326 | 0.8655 | 0.6016 | 0.5611 | 0.4480 | 0.3916 |  |
| four, delayed: every change | PF 512 | 2.7305 | 1.3417 | 0.8653 | 0.6027 | 0.5610 | 0.4467 | 0.3935 |  |
| four, delayed: every change | PF 1,024 (standard) | 1.4947 | 0.9344 | 0.8654 | 0.6022 | 0.5637 | 0.4477 | 0.3924 | 100 % |
| four, delayed: every change | PF 1,201 | 1.3010 | 0.8102 | 0.8654 | 0.6017 | 0.5616 | 0.4476 | 0.3918 |  |
| four, delayed: every change | PF 4,096 | 1.1182 | 0.6559 | 0.8655 | 0.6013 | 0.5609 | 0.4471 | 0.3916 |  |
| four, delayed: every change | PF 1,024, stratified ancestors | 1.4220 | 0.9076 | 0.8654 | 0.6015 | 0.5601 | 0.4483 | 0.3912 |  |
| four, delayed: every change | PF 1,024, stratified redraws | 1.1390 | 0.6811 | 0.8654 | 0.6016 | 0.5600 | 0.4468 | 0.3915 |  |
| four, delayed: every change | existing, 1,024 | 1.3406 | 0.9531 | 0.8654 | 0.6022 | 0.5637 | 0.4477 | 0.3921 |  |
| four, missed: missed changes | grid 1,201 | 1.1207 | 0.5753 | 0.4498 | 0.4129 | 0.4295 | 0.3751 | 0.3866 |  |
| four, missed: missed changes | grid 4,801 | 1.1207 | 0.5753 | 0.4498 | 0.4129 | 0.4295 | 0.3751 | 0.3866 |  |
| four, missed: missed changes | PF 512 | 2.7317 | 1.2717 | 0.7855 | 0.5631 | 0.5131 | 0.4103 | 0.3909 |  |
| four, missed: missed changes | PF 1,024 (standard) | 1.5557 | 0.8312 | 0.5737 | 0.4649 | 0.4594 | 0.3839 | 0.3902 | 87 % |
| four, missed: missed changes | PF 1,201 | 1.4883 | 0.7837 | 0.5557 | 0.4515 | 0.4574 | 0.3873 | 0.3888 |  |
| four, missed: missed changes | PF 4,096 | 1.1567 | 0.5895 | 0.4603 | 0.4146 | 0.4321 | 0.3794 | 0.3873 |  |
| four, missed: missed changes | PF 1,024, stratified ancestors | 1.4741 | 0.9377 | 0.5752 | 0.4715 | 0.4716 | 0.3869 | 0.3882 |  |
| four, missed: missed changes | PF 1,024, stratified redraws | 1.1635 | 0.6176 | 0.4778 | 0.4264 | 0.4316 | 0.3765 | 0.3873 |  |
| four, missed: missed changes | existing, 1,024 | 1.5735 | 0.8481 | 0.5752 | 0.4639 | 0.4688 | 0.3864 | 0.3889 |  |
| four, missed: told changes | grid 1,201 | 0.9729 | 0.6865 | 0.6224 | 0.5142 | 0.5564 | 0.4630 | 0.3875 |  |
| four, missed: told changes | grid 4,801 | 0.9729 | 0.6865 | 0.6224 | 0.5142 | 0.5564 | 0.4630 | 0.3875 |  |
| four, missed: told changes | PF 512 | 0.9731 | 0.6876 | 0.6244 | 0.5127 | 0.5586 | 0.4609 | 0.3873 |  |
| four, missed: told changes | PF 1,024 (standard) | 0.9730 | 0.6865 | 0.6212 | 0.5153 | 0.5536 | 0.4627 | 0.3876 | -2 % |
| four, missed: told changes | PF 1,201 | 0.9730 | 0.6864 | 0.6215 | 0.5136 | 0.5569 | 0.4656 | 0.3879 |  |
| four, missed: told changes | PF 4,096 | 0.9729 | 0.6871 | 0.6216 | 0.5134 | 0.5567 | 0.4639 | 0.3876 |  |
| four, missed: told changes | PF 1,024, stratified ancestors | 0.9730 | 0.6864 | 0.6226 | 0.5168 | 0.5559 | 0.4636 | 0.3886 |  |
| four, missed: told changes | PF 1,024, stratified redraws | 0.9730 | 0.6863 | 0.6189 | 0.5163 | 0.5589 | 0.4628 | 0.3887 |  |
| four, missed: told changes | existing, 1,024 | 0.9730 | 0.6865 | 0.6212 | 0.5153 | 0.5536 | 0.4627 | 0.3878 |  |

### veto

| changes | arm | lag 0 | lag 1 | lag 2 | lag 3 | lag 4 | lag 5 | > 5 | first two |
|---|---|---|---|---|---|---|---|---|---|
| four, delayed: every change | grid 1,201 | 1.0833 | 0.6326 | 0.8133 | 0.5817 | 0.5141 | 0.4340 | 0.3884 |  |
| four, delayed: every change | grid 4,801 | 1.0833 | 0.6326 | 0.8133 | 0.5817 | 0.5141 | 0.4340 | 0.3884 |  |
| four, delayed: every change | PF 512 | 2.5967 | 1.3418 | 0.8133 | 0.5858 | 0.5142 | 0.4325 | 0.3897 |  |
| four, delayed: every change | PF 1,024 (standard) | 1.4949 | 0.9345 | 0.8130 | 0.5834 | 0.5163 | 0.4353 | 0.3891 | 99 % |
| four, delayed: every change | PF 1,201 | 1.3002 | 0.8100 | 0.8135 | 0.5820 | 0.5142 | 0.4330 | 0.3881 |  |
| four, delayed: every change | PF 4,096 | 1.1183 | 0.6560 | 0.8131 | 0.5816 | 0.5144 | 0.4336 | 0.3884 |  |
| four, delayed: every change | PF 1,024, stratified ancestors | 1.4220 | 0.9073 | 0.8136 | 0.5830 | 0.5141 | 0.4329 | 0.3883 |  |
| four, delayed: every change | PF 1,024, stratified redraws | 1.1395 | 0.6812 | 0.8131 | 0.5827 | 0.5134 | 0.4322 | 0.3883 |  |
| four, delayed: every change | existing, 1,024 | 1.3402 | 0.9530 | 0.8130 | 0.5834 | 0.5163 | 0.4353 | 0.3888 |  |
| four, missed: missed changes | grid 1,201 | 1.1207 | 0.5753 | 0.4498 | 0.4129 | 0.4295 | 0.3751 | 0.3866 |  |
| four, missed: missed changes | grid 4,801 | 1.1207 | 0.5753 | 0.4498 | 0.4129 | 0.4295 | 0.3751 | 0.3866 |  |
| four, missed: missed changes | PF 512 | 2.7249 | 1.2709 | 0.7857 | 0.5634 | 0.5138 | 0.4102 | 0.3911 |  |
| four, missed: missed changes | PF 1,024 (standard) | 1.5558 | 0.8309 | 0.5736 | 0.4648 | 0.4602 | 0.3841 | 0.3904 | 87 % |
| four, missed: missed changes | PF 1,201 | 1.4889 | 0.7842 | 0.5560 | 0.4516 | 0.4574 | 0.3871 | 0.3888 |  |
| four, missed: missed changes | PF 4,096 | 1.1567 | 0.5896 | 0.4608 | 0.4147 | 0.4319 | 0.3793 | 0.3872 |  |
| four, missed: missed changes | PF 1,024, stratified ancestors | 1.4739 | 0.9375 | 0.5751 | 0.4714 | 0.4722 | 0.3871 | 0.3882 |  |
| four, missed: missed changes | PF 1,024, stratified redraws | 1.1646 | 0.6182 | 0.4786 | 0.4266 | 0.4318 | 0.3767 | 0.3872 |  |
| four, missed: missed changes | existing, 1,024 | 1.5822 | 0.8477 | 0.5750 | 0.4642 | 0.4685 | 0.3866 | 0.3889 |  |
| four, missed: told changes | grid 1,201 | 0.6700 | 0.4962 | 0.5129 | 0.4887 | 0.5358 | 0.4538 | 0.3856 |  |
| four, missed: told changes | grid 4,801 | 0.6700 | 0.4962 | 0.5129 | 0.4887 | 0.5358 | 0.4538 | 0.3856 |  |
| four, missed: told changes | PF 512 | 0.6630 | 0.4976 | 0.5106 | 0.4865 | 0.5377 | 0.4523 | 0.3857 |  |
| four, missed: told changes | PF 1,024 (standard) | 0.6614 | 0.4975 | 0.5085 | 0.4895 | 0.5321 | 0.4524 | 0.3853 | 50 % |
| four, missed: told changes | PF 1,201 | 0.6626 | 0.4970 | 0.5137 | 0.4861 | 0.5375 | 0.4551 | 0.3860 |  |
| four, missed: told changes | PF 4,096 | 0.6693 | 0.4982 | 0.5119 | 0.4868 | 0.5364 | 0.4554 | 0.3857 |  |
| four, missed: told changes | PF 1,024, stratified ancestors | 0.6628 | 0.4966 | 0.5145 | 0.4890 | 0.5358 | 0.4523 | 0.3865 |  |
| four, missed: told changes | PF 1,024, stratified redraws | 0.6705 | 0.4961 | 0.5115 | 0.4881 | 0.5398 | 0.4531 | 0.3858 |  |
| four, missed: told changes | existing, 1,024 | 0.6614 | 0.4975 | 0.5085 | 0.4895 | 0.5321 | 0.4524 | 0.3851 |  |

## Redraws and effective sample size (fresh, no role)

Flat filter. none: share of the transitions without a redrawn particle within 0.5 min of the truth (expected: from the scheme alone); at a change: of the transitions into a new level that carry no boundary. Effective sample size as a share of the particles: median, 5 % point, median at such a change; borrowing filter: median where the rule fires.

| setting | arm | redraws | none | none, at a change | expected | ess | ess, 5 % | ess, at a change | ess, borrowing |
|---|---|---|---|---|---|---|---|---|---|
| four, true | PF 512 | 10.3 | 70 % | - | 70 % | 0.755 | 0.342 | - | 0.744 |
| four, true | PF 1,024 (standard) | 20.5 | 48 % | - | 49 % | 0.754 | 0.341 | - | 0.743 |
| four, true | PF 1,201 | 24.0 | 44 % | - | 44 % | 0.754 | 0.342 | - | 0.743 |
| four, true | PF 4,096 | 82.0 | 7 % | - | 6 % | 0.753 | 0.341 | - | 0.744 |
| four, true | PF 1,024, stratified ancestors | 20.5 | 49 % | - | 49 % | 0.755 | 0.341 | - | 0.744 |
| four, true | PF 1,024, stratified redraws | 20.5 | 34 % | - | 35 % | 0.754 | 0.339 | - | 0.743 |
| four, delayed | PF 512 | 10.2 | 71 % | 75 % | 70 % | 0.719 | 0.004 | 0.003 | 0.709 |
| four, delayed | PF 1,024 (standard) | 20.6 | 49 % | 48 % | 49 % | 0.721 | 0.003 | 0.003 | 0.710 |
| four, delayed | PF 1,201 | 24.0 | 43 % | 43 % | 44 % | 0.720 | 0.003 | 0.002 | 0.711 |
| four, delayed | PF 4,096 | 81.8 | 6 % | 5 % | 6 % | 0.721 | 0.003 | 0.002 | 0.710 |
| four, delayed | PF 1,024, stratified ancestors | 20.5 | 49 % | 49 % | 49 % | 0.721 | 0.003 | 0.002 | 0.711 |
| four, delayed | PF 1,024, stratified redraws | 20.5 | 35 % | 38 % | 35 % | 0.720 | 0.003 | 0.002 | 0.709 |
| four, missed | PF 512 | 10.2 | 70 % | 73 % | 70 % | 0.739 | 0.060 | 0.003 | 0.742 |
| four, missed | PF 1,024 (standard) | 20.5 | 48 % | 48 % | 49 % | 0.744 | 0.123 | 0.002 | 0.745 |
| four, missed | PF 1,201 | 24.0 | 44 % | 42 % | 44 % | 0.744 | 0.133 | 0.002 | 0.748 |
| four, missed | PF 4,096 | 81.9 | 6 % | 5 % | 6 % | 0.745 | 0.153 | 0.002 | 0.748 |
| four, missed | PF 1,024, stratified ancestors | 20.4 | 50 % | 50 % | 49 % | 0.743 | 0.122 | 0.002 | 0.746 |
| four, missed | PF 1,024, stratified redraws | 20.5 | 34 % | 34 % | 35 % | 0.744 | 0.154 | 0.002 | 0.749 |
| drift, uninterrupted | PF 512 | 10.3 | 69 % | - | 70 % | 0.022 | 0.002 | - | - |
| drift, uninterrupted | PF 1,024 (standard) | 20.5 | 50 % | - | 49 % | 0.020 | 0.001 | - | - |
| drift, uninterrupted | PF 1,201 | 24.1 | 44 % | - | 44 % | 0.020 | 0.001 | - | - |
| drift, uninterrupted | PF 4,096 | 81.9 | 6 % | - | 6 % | 0.018 | 0.000 | - | - |
| drift, uninterrupted | PF 1,024, stratified ancestors | 20.4 | 50 % | - | 49 % | 0.021 | 0.001 | - | - |
| drift, uninterrupted | PF 1,024, stratified redraws | 20.5 | 35 % | - | 35 % | 0.022 | 0.001 | - | - |

## 1,201 against 4,801 points

Reading 1 is asked of flat and veto in the first block (fresh, pooled). borrow: the borrowing filters where the rule fires, whatever the vetoes say (no role).

| setting | law | batches | means: RMS | largest | interval ends: 99 % | largest | equal vetoes |
|---|---|---|---|---|---|---|---|
| fresh | flat | 8112 | 0.00001 | 0.00009 | 0.00104 | 0.00183 |  |
| fresh | veto | 8112 | 0.00001 | 0.00004 | 0.00104 | 0.00183 | 1784 of 1784 |
| fresh | borrow | 4202 | 0.00000 | 0.00004 | 0.00058 | 0.00087 |  |
| four, true | flat | 2304 | 0.00001 | 0.00004 | 0.00057 | 0.00087 |  |
| four, true | veto | 2304 | 0.00001 | 0.00004 | 0.00057 | 0.00087 | 721 of 721 |
| four, true | borrow | 1441 | 0.00000 | 0.00004 | 0.00060 | 0.00087 |  |
| four, delayed | flat | 2304 | 0.00001 | 0.00009 | 0.00056 | 0.00087 |  |
| four, delayed | veto | 2304 | 0.00001 | 0.00004 | 0.00057 | 0.00087 | 721 of 721 |
| four, delayed | borrow | 1393 | 0.00001 | 0.00004 | 0.00059 | 0.00087 |  |
| four, missed | flat | 2304 | 0.00001 | 0.00004 | 0.00057 | 0.00087 |  |
| four, missed | veto | 2304 | 0.00001 | 0.00004 | 0.00057 | 0.00087 | 342 of 342 |
| four, missed | borrow | 1368 | 0.00000 | 0.00004 | 0.00053 | 0.00085 |  |
| drift, uninterrupted | flat | 1200 | 0.00001 | 0.00004 | 0.00138 | 0.00183 |  |
| drift, uninterrupted | veto | 1200 | 0.00001 | 0.00004 | 0.00138 | 0.00183 | 0 of 0 |
| R4, true | flat | 1728 | 0.00001 | 0.00004 | 0.00067 | 0.00101 |  |
| R4, true | veto | 1728 | 0.00001 | 0.00004 | 0.00068 | 0.00101 | 711 of 711 |
| R4, true | borrow | 1419 | 0.00001 | 0.00004 | 0.00066 | 0.00101 |  |
| R4, delayed | flat | 1728 | 0.00001 | 0.00006 | 0.00066 | 0.00101 |  |
| R4, delayed | veto | 1728 | 0.00001 | 0.00006 | 0.00067 | 0.00101 | 714 of 714 |
| R4, delayed | borrow | 1410 | 0.00001 | 0.00006 | 0.00066 | 0.00101 |  |
| R4, missed | flat | 1728 | 0.00001 | 0.00006 | 0.00067 | 0.00101 |  |
| R4, missed | veto | 1728 | 0.00001 | 0.00006 | 0.00067 | 0.00101 | 343 of 343 |
| R4, missed | borrow | 1369 | 0.00001 | 0.00006 | 0.00066 | 0.00101 |  |
| R20, true | flat | 360 | 0.00001 | 0.00004 | 0.00102 | 0.00126 |  |
| R20, true | veto | 360 | 0.00001 | 0.00004 | 0.00106 | 0.00127 | 190 of 190 |
| R20, true | borrow | 190 | 0.00001 | 0.00003 | 0.00104 | 0.00127 |  |
| P4, true | flat | 1800 | 0.00001 | 0.00006 | 0.00069 | 0.00101 |  |
| P4, true | veto | 1800 | 0.00001 | 0.00006 | 0.00069 | 0.00101 | 87 of 87 |
| P4, true | borrow | 615 | 0.00002 | 0.00004 | 0.00015 | 0.00051 |  |
| P20, true | flat | 360 | 0.00001 | 0.00004 | 0.00103 | 0.00126 |  |
| P20, true | veto | 360 | 0.00001 | 0.00004 | 0.00103 | 0.00126 | 72 of 72 |
| P20, true | borrow | 120 | 0.00001 | 0.00003 | 0.00025 | 0.00026 |  |
| mode0, uninterrupted | flat | 360 | 0.00001 | 0.00002 | 0.00060 | 0.00073 |  |
| mode0, uninterrupted | veto | 360 | 0.00001 | 0.00002 | 0.00060 | 0.00073 | 0 of 0 |

## Vetoes (fired queries, n <= 6): share decided as grid 1,201 does (no role)

| setting | fired | grid borrows | grid 4,801 | PF 512 | PF 1,024 (standard) | PF 1,201 | PF 4,096 | PF 1,024, stratified ancestors | PF 1,024, stratified redraws | existing, 1,024 |
|---|---|---|---|---|---|---|---|---|---|---|
| four, true | 721 | 648 | 100.00 % | 98.86 % | 99.10 % | 99.24 % | 99.55 % | 99.45 % | 99.48 % | 99.10 % |
| four, delayed | 721 | 645 | 100.00 % | 99.31 % | 99.51 % | 99.76 % | 99.86 % | 99.55 % | 99.48 % | 99.51 % |
| four, missed | 342 | 305 | 100.00 % | 98.39 % | 98.83 % | 98.83 % | 99.20 % | 98.03 % | 99.12 % | 98.83 % |
| R4, true | 711 | 646 | 100.00 % | 99.79 % | 99.79 % | 99.79 % | 99.96 % | 99.79 % | 99.79 % | 99.79 % |
| R4, delayed | 714 | 647 | 100.00 % | 99.89 % | 99.86 % | 99.93 % | 99.93 % | 99.86 % | 99.86 % | 99.86 % |
| R4, missed | 343 | 317 | 100.00 % | 99.56 % | 99.27 % | 99.56 % | 99.85 % | 98.69 % | 99.85 % | 99.27 % |
| R20, true | 190 | 140 | 100.00 % | 99.87 % | 99.87 % | 100.00 % | 100.00 % | 100.00 % | 99.87 % | 99.87 % |
| P4, true | 87 | 0 | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % |
| P20, true | 72 | 0 | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % | 100.00 % |

## Time, latency, memory

4 fresh seeds, 3 passes, one thread, measured alone after the runs (load of the machine 3.1 before, 3.5 after). Reading 4 compares the first two rows. The grid evaluates its own likelihoods although the min-SSE search has evaluated the same points (grid shared saves that); pf1024 is the fastest valid form of the standard filter.

| implementation | seconds | processor s | ratio to pf1024 | four, true: s; ratio | four, delayed: s; ratio | four, missed: s; ratio | drift, uninterrupted: s; ratio |
|---|---|---|---|---|---|---|---|
| grid | 13.76 | 13.72 | 0.6785 | 2.82; 0.5359 | 2.82; 0.5351 | 2.78; 0.5829 | 5.34; 1.0718 |
| pf1024 | 20.28 | 20.23 | 1.0000 | 5.26; 1.0000 | 5.27; 1.0000 | 4.77; 1.0000 | 4.98; 1.0000 |
| grid shared | 8.59 | 8.57 | 0.4236 | 1.87; 0.3545 | 1.88; 0.3566 | 1.81; 0.3805 | 3.03; 0.6088 |
| pf1024 scored | 23.30 | 23.24 | 1.1491 | 6.22; 1.1809 | 6.26; 1.1880 | 5.23; 1.0980 | 5.60; 1.1234 |


| implementation | retrieval and noise scale, s | filters, s | smoothing, s | one batch, ms: median / 95 % / largest | closing a segment, ms |
|---|---|---|---|---|---|
| grid | 6.85 | 6.27 | 0.63 | 6.8 / 26.8 / 28.7 | 7.7 / 16.3 / 17.2 |
| pf1024 | 6.63 | 7.59 | 6.12 | 7.3 / 25.0 / 27.0 | 75.4 / 155.9 / 163.0 |
| grid shared | 6.90 | 1.07 | 0.63 | 4.2 / 15.1 / 17.4 | 7.7 / 16.0 / 17.3 |
| pf1024 scored | 6.64 | 10.58 | 6.12 | 7.7 / 26.3 / 76.3 | 75.7 / 155.6 / 163.0 |

existing (every query replayed, first seed, one pass): 25.9 s against 5.1 s of pf1024. Building the grid's transition matrix, once: 11 ms. Peak of the arrays of a pass, MB: grid: four true 22, drift uninterrupted 22; pf1024: four true 15, drift uninterrupted 1. Kept per closed batch: grid 9.6 kB, pf1024 16.4 kB.

## Historical rows (seen before; descriptive, no role)

RMSE; ratio to the standard with its interval over the streams (mode 0: one data set, the interval holds the particles' noise only).
### flat

| arm | R4, true | R4, delayed | R4, missed | R20, true | P4, true | P20, true | mode0, uninterrupted |
|---|---|---|---|---|---|---|---|
| grid 1,201 | 0.7790; 0.9999 [0.9976, 1.0016] | 0.8396; 0.9058 [0.8714, 0.9317] | 0.7876; 0.8901 [0.8320, 0.9362] | 0.6763; 0.9986 [0.9973, 0.9998] | 0.7386; 0.9990 [0.9976, 1.0002] | 0.6595; 0.9986 [0.9968, 1.0006] | 0.8716; 0.8795 [0.8492, 0.9113] |
| grid 4,801 | 0.7790; 0.9999 [0.9976, 1.0016] | 0.8395; 0.9058 [0.8714, 0.9316] | 0.7876; 0.8901 [0.8320, 0.9362] | 0.6763; 0.9986 [0.9973, 0.9998] | 0.7386; 0.9990 [0.9976, 1.0002] | 0.6595; 0.9986 [0.9968, 1.0006] | 0.8716; 0.8795 [0.8492, 0.9113] |
| PF 512 | 0.7801; 1.0012 [0.9984, 1.0044] | 1.2653; 1.3652 [1.2255, 1.5217] | 1.0378; 1.1729 [1.1196, 1.2449] | 0.6785; 1.0018 [0.9989, 1.0044] | 0.7392; 0.9999 [0.9968, 1.0027] | 0.6610; 1.0009 [0.9977, 1.0037] | 1.1396; 1.1499 [1.0919, 1.2111] |
| PF 1,024 (standard) | 0.7791; 1.0000 [1.0000, 1.0000] | 0.9268; 1.0000 [1.0000, 1.0000] | 0.8848; 1.0000 [1.0000, 1.0000] | 0.6773; 1.0000 [1.0000, 1.0000] | 0.7393; 1.0000 [1.0000, 1.0000] | 0.6604; 1.0000 [1.0000, 1.0000] | 0.9910; 1.0000 [1.0000, 1.0000] |
| PF 1,201 | 0.7793; 1.0002 [0.9967, 1.0024] | 0.8998; 0.9709 [0.9491, 0.9956] | 0.8694; 0.9826 [0.9295, 1.0399] | 0.6784; 1.0017 [0.9996, 1.0039] | 0.7366; 0.9963 [0.9939, 0.9986] | 0.6595; 0.9987 [0.9956, 1.0010] | 0.9518; 0.9604 [0.9320, 0.9902] |
| PF 4,096 | 0.7793; 1.0002 [0.9981, 1.0020] | 0.8442; 0.9109 [0.8800, 0.9339] | 0.7972; 0.9010 [0.8484, 0.9465] | 0.6769; 0.9994 [0.9988, 1.0001] | 0.7378; 0.9980 [0.9960, 0.9996] | 0.6607; 1.0004 [0.9986, 1.0022] | 0.8804; 0.8884 [0.8577, 0.9198] |
| PF 1,024, stratified ancestors | 0.7783; 0.9990 [0.9967, 1.0006] | 0.9513; 1.0265 [0.9982, 1.0579] | 0.8802; 0.9947 [0.9575, 1.0483] | 0.6774; 1.0002 [0.9970, 1.0033] | 0.7369; 0.9967 [0.9947, 0.9988] | 0.6613; 1.0013 [0.9998, 1.0031] | 0.9868; 0.9958 [0.9628, 1.0305] |
| PF 1,024, stratified redraws | 0.7791; 1.0000 [0.9975, 1.0022] | 0.8454; 0.9121 [0.8789, 0.9377] | 0.8036; 0.9082 [0.8782, 0.9398] | 0.6761; 0.9983 [0.9967, 0.9998] | 0.7381; 0.9984 [0.9968, 1.0003] | 0.6595; 0.9986 [0.9964, 1.0011] | 0.9057; 0.9139 [0.8850, 0.9449] |
| existing, 1,024 | 0.7790; 0.9999 [0.9972, 1.0015] | 0.9696; 1.0462 [0.9755, 1.1590] | 0.8832; 0.9982 [0.9588, 1.0351] | 0.6773; 1.0000 [1.0000, 1.0000] | 0.7408; 1.0020 [0.9994, 1.0055] | 0.6600; 0.9994 [0.9982, 1.0008] | 0.9942; 1.0032 [0.9637, 1.0454] |

### veto

| arm | R4, true | R4, delayed | R4, missed | R20, true | P4, true | P20, true | mode0, uninterrupted |
|---|---|---|---|---|---|---|---|
| grid 1,201 | 0.7309; 0.9992 [0.9966, 1.0014] | 0.7975; 0.8960 [0.8588, 0.9240] | 0.7605; 0.8828 [0.8231, 0.9282] | 0.6729; 1.0009 [0.9984, 1.0046] | 0.7386; 0.9990 [0.9976, 1.0002] | 0.6595; 0.9986 [0.9968, 1.0006] | 0.8716; 0.8795 [0.8492, 0.9113] |
| grid 4,801 | 0.7309; 0.9992 [0.9966, 1.0014] | 0.7975; 0.8960 [0.8588, 0.9240] | 0.7605; 0.8828 [0.8231, 0.9282] | 0.6729; 1.0009 [0.9984, 1.0046] | 0.7386; 0.9990 [0.9976, 1.0002] | 0.6595; 0.9986 [0.9968, 1.0006] | 0.8716; 0.8795 [0.8492, 0.9113] |
| PF 512 | 0.7319; 1.0006 [0.9977, 1.0041] | 1.2371; 1.3899 [1.2416, 1.5427] | 1.0187; 1.1825 [1.1264, 1.2558] | 0.6737; 1.0021 [0.9993, 1.0049] | 0.7392; 0.9999 [0.9968, 1.0027] | 0.6610; 1.0009 [0.9977, 1.0037] | 1.1396; 1.1499 [1.0919, 1.2111] |
| PF 1,024 (standard) | 0.7314; 1.0000 [1.0000, 1.0000] | 0.8900; 1.0000 [1.0000, 1.0000] | 0.8615; 1.0000 [1.0000, 1.0000] | 0.6723; 1.0000 [1.0000, 1.0000] | 0.7393; 1.0000 [1.0000, 1.0000] | 0.6604; 1.0000 [1.0000, 1.0000] | 0.9910; 1.0000 [1.0000, 1.0000] |
| PF 1,201 | 0.7312; 0.9996 [0.9963, 1.0020] | 0.8597; 0.9659 [0.9390, 0.9932] | 0.8449; 0.9807 [0.9240, 1.0433] | 0.6751; 1.0041 [0.9992, 1.0085] | 0.7366; 0.9963 [0.9939, 0.9986] | 0.6595; 0.9987 [0.9956, 1.0010] | 0.9518; 0.9604 [0.9320, 0.9902] |
| PF 4,096 | 0.7311; 0.9995 [0.9975, 1.0014] | 0.8027; 0.9019 [0.8705, 0.9275] | 0.7703; 0.8942 [0.8417, 0.9393] | 0.6722; 0.9998 [0.9988, 1.0008] | 0.7378; 0.9980 [0.9960, 0.9996] | 0.6607; 1.0004 [0.9986, 1.0022] | 0.8804; 0.8884 [0.8577, 0.9198] |
| PF 1,024, stratified ancestors | 0.7307; 0.9989 [0.9962, 1.0012] | 0.9137; 1.0266 [0.9950, 1.0630] | 0.8626; 1.0013 [0.9581, 1.0685] | 0.6732; 1.0013 [0.9984, 1.0055] | 0.7369; 0.9967 [0.9947, 0.9988] | 0.6613; 1.0013 [0.9998, 1.0031] | 0.9868; 0.9958 [0.9628, 1.0305] |
| PF 1,024, stratified redraws | 0.7324; 1.0014 [0.9982, 1.0040] | 0.8038; 0.9032 [0.8678, 0.9319] | 0.7764; 0.9013 [0.8709, 0.9317] | 0.6723; 1.0000 [0.9964, 1.0048] | 0.7381; 0.9984 [0.9968, 1.0003] | 0.6595; 0.9986 [0.9964, 1.0011] | 0.9057; 0.9139 [0.8850, 0.9449] |
| existing, 1,024 | 0.7312; 0.9996 [0.9964, 1.0017] | 0.9330; 1.0483 [0.9712, 1.1734] | 0.8604; 0.9987 [0.9552, 1.0406] | 0.6723; 1.0000 [1.0000, 1.0000] | 0.7408; 1.0020 [0.9994, 1.0055] | 0.6600; 0.9994 [0.9982, 1.0008] | 0.9942; 1.0032 [0.9637, 1.0454] |

### True boundaries: the measures of reading 2, difference to the standard

| setting | law | arm | MAE first, n <= 3 | MAE rev, n <= 3 | coverage, 5-25 min |
|---|---|---|---|---|---|
| R4, true | flat | grid 1,201 | 0.6700 (+0.0031) | 0.6773 (+0.0004) | 0.9257 (+0.0002) |
| R4, true | flat | grid 4,801 | 0.6700 (+0.0031) | 0.6773 (+0.0004) | 0.9257 (+0.0002) |
| R4, true | flat | PF 512 | 0.6703 (+0.0033) | 0.6776 (+0.0007) | 0.9236 (-0.0019) |
| R4, true | flat | PF 1,024 (standard) | 0.6669 (+0.0000) | 0.6769 (+0.0000) | 0.9255 (+0.0000) |
| R4, true | flat | PF 1,201 | 0.6706 (+0.0037) | 0.6770 (+0.0001) | 0.9255 (+0.0000) |
| R4, true | flat | PF 4,096 | 0.6684 (+0.0015) | 0.6772 (+0.0003) | 0.9250 (-0.0005) |
| R4, true | flat | PF 1,024, stratified ancestors | 0.6691 (+0.0022) | 0.6769 (-0.0000) | 0.9247 (-0.0009) |
| R4, true | flat | PF 1,024, stratified redraws | 0.6701 (+0.0032) | 0.6770 (+0.0001) | 0.9243 (-0.0012) |
| R4, true | flat | existing, 1,024 | 0.6669 (+0.0000) | 0.6769 (+0.0000) | 0.9252 (-0.0003) |
| R4, true | veto | grid 1,201 | 0.6700 (+0.0031) | 0.5663 (-0.0025) | 0.9299 (+0.0003) |
| R4, true | veto | grid 4,801 | 0.6700 (+0.0031) | 0.5663 (-0.0025) | 0.9299 (+0.0003) |
| R4, true | veto | PF 512 | 0.6703 (+0.0033) | 0.5679 (-0.0009) | 0.9286 (-0.0009) |
| R4, true | veto | PF 1,024 (standard) | 0.6669 (+0.0000) | 0.5688 (+0.0000) | 0.9295 (+0.0000) |
| R4, true | veto | PF 1,201 | 0.6706 (+0.0037) | 0.5666 (-0.0022) | 0.9302 (+0.0007) |
| R4, true | veto | PF 4,096 | 0.6684 (+0.0015) | 0.5668 (-0.0019) | 0.9293 (-0.0002) |
| R4, true | veto | PF 1,024, stratified ancestors | 0.6691 (+0.0022) | 0.5673 (-0.0015) | 0.9285 (-0.0010) |
| R4, true | veto | PF 1,024, stratified redraws | 0.6701 (+0.0032) | 0.5685 (-0.0002) | 0.9281 (-0.0014) |
| R4, true | veto | existing, 1,024 | 0.6669 (+0.0000) | 0.5688 (+0.0000) | 0.9285 (-0.0010) |
| R20, true | flat | grid 1,201 | 0.5839 (+0.0009) | 0.5223 (-0.0002) | 0.8867 (+0.0158) |
| R20, true | flat | grid 4,801 | 0.5839 (+0.0009) | 0.5223 (-0.0002) | 0.8867 (+0.0158) |
| R20, true | flat | PF 512 | 0.5854 (+0.0024) | 0.5249 (+0.0024) | 0.8683 (-0.0025) |
| R20, true | flat | PF 1,024 (standard) | 0.5830 (+0.0000) | 0.5225 (+0.0000) | 0.8708 (+0.0000) |
| R20, true | flat | PF 1,201 | 0.5860 (+0.0029) | 0.5238 (+0.0013) | 0.8733 (+0.0025) |
| R20, true | flat | PF 4,096 | 0.5852 (+0.0022) | 0.5221 (-0.0003) | 0.8808 (+0.0100) |
| R20, true | flat | PF 1,024, stratified ancestors | 0.5846 (+0.0016) | 0.5225 (+0.0001) | 0.8742 (+0.0033) |
| R20, true | flat | PF 1,024, stratified redraws | 0.5845 (+0.0015) | 0.5219 (-0.0005) | 0.8742 (+0.0033) |
| R20, true | flat | existing, 1,024 | 0.5830 (+0.0000) | 0.5225 (+0.0000) | 0.8708 (+0.0000) |
| R20, true | veto | grid 1,201 | 0.5839 (+0.0009) | 0.5161 (+0.0015) | 0.8600 (+0.0150) |
| R20, true | veto | grid 4,801 | 0.5839 (+0.0009) | 0.5161 (+0.0015) | 0.8600 (+0.0150) |
| R20, true | veto | PF 512 | 0.5854 (+0.0024) | 0.5167 (+0.0021) | 0.8417 (-0.0033) |
| R20, true | veto | PF 1,024 (standard) | 0.5830 (+0.0000) | 0.5146 (+0.0000) | 0.8450 (+0.0000) |
| R20, true | veto | PF 1,201 | 0.5860 (+0.0029) | 0.5177 (+0.0031) | 0.8408 (-0.0042) |
| R20, true | veto | PF 4,096 | 0.5852 (+0.0022) | 0.5141 (-0.0005) | 0.8583 (+0.0133) |
| R20, true | veto | PF 1,024, stratified ancestors | 0.5846 (+0.0016) | 0.5153 (+0.0006) | 0.8508 (+0.0058) |
| R20, true | veto | PF 1,024, stratified redraws | 0.5845 (+0.0015) | 0.5139 (-0.0007) | 0.8458 (+0.0008) |
| R20, true | veto | existing, 1,024 | 0.5830 (+0.0000) | 0.5146 (+0.0000) | 0.8450 (+0.0000) |
| P4, true | flat | grid 1,201 | 0.5941 (-0.0013) | - (-) | 0.9313 (+0.0012) |
| P4, true | flat | grid 4,801 | 0.5941 (-0.0013) | - (-) | 0.9313 (+0.0012) |
| P4, true | flat | PF 512 | 0.5918 (-0.0036) | - (-) | 0.9295 (-0.0007) |
| P4, true | flat | PF 1,024 (standard) | 0.5954 (+0.0000) | - (-) | 0.9302 (+0.0000) |
| P4, true | flat | PF 1,201 | 0.5921 (-0.0033) | - (-) | 0.9315 (+0.0013) |
| P4, true | flat | PF 4,096 | 0.5939 (-0.0015) | - (-) | 0.9313 (+0.0012) |
| P4, true | flat | PF 1,024, stratified ancestors | 0.5908 (-0.0046) | - (-) | 0.9320 (+0.0018) |
| P4, true | flat | PF 1,024, stratified redraws | 0.5916 (-0.0038) | - (-) | 0.9305 (+0.0003) |
| P4, true | flat | existing, 1,024 | 0.5954 (+0.0000) | - (-) | 0.9295 (-0.0007) |
| P4, true | veto | grid 1,201 | 0.5941 (-0.0013) | - (-) | 0.9313 (+0.0012) |
| P4, true | veto | grid 4,801 | 0.5941 (-0.0013) | - (-) | 0.9313 (+0.0012) |
| P4, true | veto | PF 512 | 0.5918 (-0.0036) | - (-) | 0.9295 (-0.0007) |
| P4, true | veto | PF 1,024 (standard) | 0.5954 (+0.0000) | - (-) | 0.9302 (+0.0000) |
| P4, true | veto | PF 1,201 | 0.5921 (-0.0033) | - (-) | 0.9315 (+0.0013) |
| P4, true | veto | PF 4,096 | 0.5939 (-0.0015) | - (-) | 0.9313 (+0.0012) |
| P4, true | veto | PF 1,024, stratified ancestors | 0.5908 (-0.0046) | - (-) | 0.9320 (+0.0018) |
| P4, true | veto | PF 1,024, stratified redraws | 0.5916 (-0.0038) | - (-) | 0.9305 (+0.0003) |
| P4, true | veto | existing, 1,024 | 0.5954 (+0.0000) | - (-) | 0.9295 (-0.0007) |
| P20, true | flat | grid 1,201 | 0.5170 (-0.0002) | - (-) | 0.8767 (+0.0108) |
| P20, true | flat | grid 4,801 | 0.5170 (-0.0002) | - (-) | 0.8767 (+0.0108) |
| P20, true | flat | PF 512 | 0.5165 (-0.0006) | - (-) | 0.8642 (-0.0017) |
| P20, true | flat | PF 1,024 (standard) | 0.5171 (+0.0000) | - (-) | 0.8658 (+0.0000) |
| P20, true | flat | PF 1,201 | 0.5169 (-0.0002) | - (-) | 0.8642 (-0.0017) |
| P20, true | flat | PF 4,096 | 0.5171 (-0.0001) | - (-) | 0.8750 (+0.0092) |
| P20, true | flat | PF 1,024, stratified ancestors | 0.5174 (+0.0003) | - (-) | 0.8700 (+0.0042) |
| P20, true | flat | PF 1,024, stratified redraws | 0.5167 (-0.0004) | - (-) | 0.8667 (+0.0008) |
| P20, true | flat | existing, 1,024 | 0.5171 (+0.0000) | - (-) | 0.8658 (+0.0000) |
| P20, true | veto | grid 1,201 | 0.5170 (-0.0002) | - (-) | 0.8767 (+0.0108) |
| P20, true | veto | grid 4,801 | 0.5170 (-0.0002) | - (-) | 0.8767 (+0.0108) |
| P20, true | veto | PF 512 | 0.5165 (-0.0006) | - (-) | 0.8642 (-0.0017) |
| P20, true | veto | PF 1,024 (standard) | 0.5171 (+0.0000) | - (-) | 0.8658 (+0.0000) |
| P20, true | veto | PF 1,201 | 0.5169 (-0.0002) | - (-) | 0.8642 (-0.0017) |
| P20, true | veto | PF 4,096 | 0.5171 (-0.0001) | - (-) | 0.8750 (+0.0092) |
| P20, true | veto | PF 1,024, stratified ancestors | 0.5174 (+0.0003) | - (-) | 0.8700 (+0.0042) |
| P20, true | veto | PF 1,024, stratified redraws | 0.5167 (-0.0004) | - (-) | 0.8667 (+0.0008) |
| P20, true | veto | existing, 1,024 | 0.5171 (+0.0000) | - (-) | 0.8658 (+0.0000) |
