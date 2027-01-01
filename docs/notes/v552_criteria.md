# v5.52: the criteria, fixed before any result

Written 2027-01-01, before the code was finished and before any test stream was run. Not changed after results.

## Set by the project owner

R = MAE of theta of entrance recall / MAE of theta of POP.

| scene | criterion | meaning |
| --- | --- | --- |
| dynamic regime (theta evolves inside a regime) | R <= 0.95 | entrance lowers the error by at least 5 % |
| static regime (theta constant inside a regime) | R <= 1.05 | entrance raises it by at most 5 % |

Main score: theta MAE in the early revisit, the first two batches after a return. Beside it: overall MAE, first-visit MAE, RMSE of the forecast. Paired confidence intervals.

- Both hold: entrance recall is the main method.
- Dynamic fails, static holds: no evidence of an advantage; look further.
- Dynamic holds, static fails: keep entrance recall, state its range, analyse the cost.
- Both fail: reconsider the main method.

No new method is added before the result, and the criteria are not moved.

## How the interval enters (proposed to the owner, who has not answered; the owner's word replaces it if it comes before the run)

- R is paired by stream; geometric mean over streams; 95 % interval.
- Dynamic holds: estimate <= 0.95 and upper end < 1.
- Static holds: upper end <= 1.05.
- An interval too wide to tell holds or fails: no conclusion, which is neither. The number of streams is computed from the scatter on development streams and not raised after results.
- The early revisit counts from the true change, so a late detection is part of the error.
- Which scenes are dynamic and which static is written in the specification before the run. Alike responses with different theta are reported apart and enter neither.
