# v5.49 specification: where does the gain of the learned births end?

Status: 2027-01-01 (Chicago). Design and code, reviewed twice and changed, not launched, no study stream built.
v5.46 and v5.48 show that new regimes drawn from a law learned on the earlier products (T) lower the error of theta. There the products lay close together. This is a map: from products that have nothing to do with each other to products that are nearly one.
Code: tools/recall_map/. Results: figs/recall/s49/.

## The law of the products
Each coordinate k of product i by itself: theta = 3 Phi(sqrt(rho) Z + sqrt(1 - rho) e), Z one normal number of the stream and the coordinate, e one of the product as well. The levels: rho = 0, 0.5, 0.85, 0.97.
**A product alone is uniform on the whole box at every rho; in the queue this holds for the physical product, not for its projection, theta.** That is the law from which the plain filter draws a new regime. So the map changes only how products relate, never where one of them lies. Nothing is screened.
The same Z, e, inputs, noise and simulator error serve all four rho of a seed: the cells are paired.

## Cells
15 regimes x 8 batches x 4 rows, 14 changes, every regime a new product.
- **3, 5**: the additive simulator with 3 or 5 parameters, eight inputs, noise sd 0.2. Its error is made of products of cosines of two inputs, mean square 0.1, a share 0.55 of it constant, the rest smooth in theta. For uniform inputs it is orthogonal to every function of one input, and the simulator is a sum of such functions. So theta is the best fit everywhere in the box, exactly, and no theta has to be refused.
- **D**: v5.45's queue, 3 parameters. The law draws the physical product; theta is its projection, where the simulator fits it best.

Test: 32 streams a cell, 52030-52061 for 3, 52210-52241 for 5, 52260-52291 for D. Development: 52900-52949. The launch looks for earlier uses; 52000-52024, 52100-52199 and 52300 had been used by v5.20, v5.21 and v5.23 and are left out. Nothing is tuned.

## The arms
v5.48's filter with the published transitions (`CRP`), its budget and settings. 2 runs an arm.
- `CRP`: births from the uniform law.
- `CRP + T`: from T too, with a learned share.
- `CRP + T half`: the share fixed at 1/2. It tells what learning the share is worth.

**Controls, at rho 0.85 and 0.97 alone**, each with and without T. No claim. `CRP` can borrow from an earlier product without T, by merging with it or by missing the change.
- `change-point`: v5.48's filter without reuse. It can only miss changes.
- `told`: given the true changes, a fresh label at each and nowhere else. Only T (and the variance's law, as in all arms) carries anything over.

## Checked before the design was fixed
**Is theta identified?** In the limit of many rows yes, exactly (3, 5). With the 32 rows of one regime only in part. A filter that is told the changes and the variance and knows nothing of other products has these RMSE after 1, 2, 4 and 8 batches, at rho 0:

| | 1 | 2 | 4 | 8 batches |
|---|---|---|---|---|
| 3 | 0.69 | 0.54 | 0.30 | 0.16 |
| 5 | 0.79 | 0.73 | 0.55 | 0.23 |
| D | 0.35 | 0.10 | 0.03 | 0.02 |

**In dimension 5 one regime's data are ambiguous: in 13 % of 60 regimes the best fit lies more than 0.5 away from theta** (3: 5 % of 60, D: none of 30). So the additive cells leave much to learn from other products, which is where T can help or harm; D leaves little after the second batch.
**Can T learn this law?** In part. T is a Student's t cut to the box, with one pseudo-product at the centre whose variance is the box's. Measured with the true thetas of earlier products, the log density of the next product under T, minus that under the uniform law, in nats:

| parameters, earlier products | rho 0 | 0.5 | 0.85 | 0.97 |
|---|---|---|---|---|
| 3, after 3 | -1.2 | 0.0 | 1.7 | 2.5 |
| 3, after 14 | -0.4 | 0.3 | 2.0 | 3.7 |
| 5, after 3 | -2.4 | -0.3 | 2.4 | 4.6 |
| 5, after 14 | -1.0 | 0.5 | 3.8 | 6.3 |

- At rho 0 T is a **wrong** law, worst after a few products and in more dimensions. So claim 2 is a real test: only the uniform half of the births and the learned share can limit the loss.
- **Near a side of the box the products lie closer together**: at rho 0.97 the sd in one coordinate runs from 0.03 to 0.24, mean 0.14. T cannot follow: after 14 products its scale is still about 0.34, held up by the pseudo-product, the more the farther the products are from the centre. So near a side T says too little, never that they are elsewhere: its advantage over the uniform law is even larger there (3.9 against 3.5 nats in dimension 3).
- The queue's projection moves the products by 0.14 (RMS). At rho 0, 7 % of them end on a side of the box.


## Readings, fixed now
RMSE of theta on ALL batches, CRP + T / CRP. Paired by stream, geometric mean, 95 % interval (t on logarithms), the three families with the same weight; not adjusted for the number of comparisons.
**Three claims. Each stands for itself.**
(1) rho 0.97: a gain of more than 5 %: upper end below 0.95.
(2) rho 0: a loss above 3 % is excluded: upper end below 1.03.
(3) The ratio at rho 0.97 over the ratio at rho 0, paired by stream: upper end below 1.
(1) and (2) fail too if in one of their cells the whole interval lies above 1.03.

**Kill rules.** Not shown does not mean shown to be absent.
- K1, (1) not shown: the paper does not claim a gain of 5 % at rho 0.97.
- K2, (2) not shown: the paper does not claim non-inferiority for unrelated products. Shown, it is non-inferiority **on the mean** of the three families, not in every cell. The report gives 3 and 5 together and D apart.
- K3, (3) not shown: the paper does not say that the gain differs between the two extremes.

**Shape, fixed now.** Two paired ratios, on the mean and by family: the gain at rho 0.85 over that at 0.97, and at 0.85 over that at 0.5.
- "The gain is largest in between" only if both intervals of the mean lie below 1.
- Otherwise: "the largest estimated gain among four similarities was at ..".
- In no case is an optimum located or a cause shown.

**Described, no claim:** rho 0.5 and 0.85; `half`; the controls, and how T's gain differs between them and `CRP`; the mean chance of "no change" that the filter gives at the true changes, after the batch, beside the merged share; the errors after 1-3, 4-7 and 8-14 earlier regimes; labels, false mergers, the learned share; the realised spread; the physical theta of the queue.
The first lines of the report: claims, kill rules, shape, harm (each cell where the interval of CRP + T over `CRP` or `half` lies above 1).

## Development (NOT EVIDENCE)
4 streams a cell, 52900-52903. CRP + T / CRP on ALL:

| rho | 3 | 5 | D | mean |
|---|---|---|---|---|
| 0 | 1.03 | 0.99 | 0.98 | 1.001 [0.981, 1.022] |
| 0.5 | 0.90 | 0.93 | 0.89 | 0.906 [0.866, 0.948] |
| 0.85 | 0.77 | 0.80 | 0.76 | 0.777 [0.684, 0.884] |
| 0.97 | 0.85 | 0.90 | 0.76 | 0.837 [0.761, 0.922] |

Claim 3: 0.836 [0.768, 0.911]. `+ T` / `half`: 0.989, 0.992, 0.942, 0.969 from rho 0 to 0.97. At rho 0 the learned share ends at 0.16 to 0.21.
**At rho 0 the families differ.** In 3 and 5, where theta has the plain filter's own law, the ratio is 1.011 [0.996, 1.027], in the cell 3 alone 1.03 [1.00, 1.05]; in D 0.98 [0.92, 1.05].
**Shape: not shown yet.** The largest estimated gain is at rho 0.85, but 0.85 over 0.97 is 0.928 [0.821, 1.050]; 0.85 over 0.5 is 0.858 [0.753, 0.978].

The controls, with T / without, mean over the families:

| | rho 0.85 | rho 0.97 |
|---|---|---|
| `CRP` | 0.777 [0.684, 0.884] | 0.837 [0.761, 0.922] |
| `change-point` | 0.685 [0.570, 0.822] | 0.740 [0.655, 0.835] |
| `told` | 0.608 [0.504, 0.735] | 0.485 [0.413, 0.570] |

- With the true changes told, the gain from T **grows** from 0.85 to 0.97 in these four streams. With the filters that must find the changes it does not.
- Without T, `told` is worse than `CRP`: 1.28 times the error at 0.85 and 1.84 times at 0.97. Not knowing the changes helps the plain filter there, since it pools the products.
- At the true changes `CRP` gives "no change" a mean chance of 0.87, 0.91 and 0.40 (3, 5, D) at rho 0.97, and `change-point`, which cannot merge, 0.95, 0.96 and 0.50. The merged shares of `CRP` are 0.87, 0.94 and 0.46. So much of what counts as merged may be missed changes.
These numbers describe four streams; the study has to show whether they last.

## What may not be said
Not that rho is known in a plant. Not that T is the right law for these products. Nothing about products that return. Not that the dimension alone makes the difference between 3 and 5: more parameters make the additive simulator another problem. Two of the three families are one simulator.

## Run
96 jobs of levels, 384 test jobs, the report. About 2.6 h on six workers: 48 such test jobs took 17.7 min there, a job of levels 2 min for D and seconds else.
Launcher figs/recall/logs/s49_v549_run.sh; checks tools/recall_map/test_v549.py. Needs a C compiler (`cc`).
