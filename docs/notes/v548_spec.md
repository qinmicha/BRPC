# v5.48 specification: does our transition model matter, or only the births?

Status: 2026-12-31 (Chicago). Design and code, reviewed twice and changed, not launched, no study stream built.
POP is a switching filter (SW) whose new regimes are also drawn from a law learned from the products so far (T). Others have published online change-point detection with an unknown hazard, and change points with reusable states. Is POP's gain its transitions, its births, or both?
Code: tools/recall_rivals/. Results: figs/recall/s48/.

## The arms: three transition models, each with and without T
| | uniform births | births from T too |
|---|---|---|
| change-point, no return | `change-point` | `change-point + T` |
| CRP over segments | `CRP` | `CRP + T` |
| ours | `SW` | `POP` |

All six run the same loop (tools/recall_pop/pop.py): likelihood, a variance for every label, clouds and their moves, the optimal resampling, the law T and its learned share. Only the chances of the next label, given a change, differ. The chance of a change is learned by counting: Beta(1, 19).
Budget, the same for the six: 128 or 192 histories, 1536 or 2048 points a cloud, 6144 or 10240 places for a new label (A; B and D). 2 runs an arm.

**`change-point`: Wilson, Nassar and Gold 2010**, without their hierarchy. A change always opens a new label.
- As there: the hazard is constant and unknown; its law follows from the count of changes in each history; a new segment owes nothing to the old ones.
- Ours: Beta(1, 19) for the hazard; theta by weighted points, since f is not conjugate; the optimal resampling where they merge nodes that are alike; variances that pass on a law to new labels, so segments are not quite independent.
- Theirs, not here: a hazard that itself changes, with several levels. Our streams have regimes of one length, so nothing here asks for it.

**`CRP`: Stimberg, Ruttor and Opper 2012.** A change takes the value of an earlier segment, each segment with the same chance, or a new value with weight gamma. The present segment counts too: a change can leave the value as it is.
- As there: equation 8, one rate of change.
- Ours: the base law uniform on the box, where theirs is free in the model and Gaussian in their examples; **an online particle filter for what they sample offline by MCMC**; batches instead of continuous time; the rate learned, where theirs is given; gamma is learned on five values from 0.5 to 128, SW's, where theirs is fixed in a run; our response model and variances.
- Theirs, not here: the latent Ornstein-Uhlenbeck process between parameters and observations; smoothing, so that later data correct earlier labels. Our scores are online.

**How close is this to ours? Very close.** v5.42's setting `popular` is the CRP of 2012 but for the present label, which it leaves out; its errors were within about 1 % of SW's. SW itself first looks at the passages already seen from the present label, and only then at a CRP. That CRP counts only the draws that came from it, where theirs counts every segment. **So reusable states with a CRP are not our idea, and SW's uniform-birth form is close to a published model with an online filter.** What can be ours: the law T inside it, the online filter for a simulator that is not conjugate, and the evidence.
T is not part of either paper; both `+ T` arms are our additions to them.

## Cells
v5.46's, products alike: each theta normal, sd 0.05 of the box's side, around a centre that no arm is told. 15 regimes x 8 batches x 4 rows, 14 changes.
Ac0, Bc0, Dc0: nothing returns. Ac10, Bc10, Dc10: 10 of the 14 changes are returns. A, B: our two simulators, 5 parameters; D: the queueing network, 3.
Thetas (in D products) outside 0.2 to 2.8, closer than 0.15 to another, or not identified are drawn again, so they are not quite normal; in D the law draws the product, and the target is its projection, where the simulator fits it best.
Test: 40 streams a cell, 51000-51039 for A, 51100-51139 for B, 51200-51239 for D. Development: 51900-51949. The launch looks for earlier uses. Nothing is tuned or chosen.
**Why 40:** the decisive reading is whether POP and `CRP + T` are the same within 3 %. With the spread of POP / `mix learned` in v5.46 and true equality, a review computed a chance of 0.48 to 0.65 to show it with 20 streams and 0.96 with 40; for claim 3 0.72 to 0.81 and 0.98. The true spread is not known.

## Readings, fixed now
RMSE of theta on ALL batches. Ratios paired by stream, geometric mean, 95 % interval (t on logarithms), the three families with the same weight; not adjusted for the number of comparisons.
**Claims, all on the mean over the three families, in this order; the first that is not shown ends them.**
(1) Nothing returns: T helps in **each** of the three transition models: interval of `+ T` / uniform below 1, three times.
(2) Ten returns: POP better than `change-point + T`, by an estimated 5 % or more: ratio at most 0.95 and its interval below 1. Nothing returns: its upper end at most 1.03.
(3) POP / `CRP + T`: upper end at most 1.03, with ten returns and without.
Each fails too if in one of its cells the whole interval lies above 1.03.
In (2) the 5 % is an estimate. That size counts as shown only if the upper end, too, is no more than 0.95; the report says which.

**Kill rules; they do not wait for the order.** A claim that fails is **not shown**; that the effect is absent does not follow.
- K1, (1) not shown: the paper names the transition models in which it is shown that T helps; if there is none, T is dropped.
- K2, (2) not shown: the paper does not claim that reuse of regimes adds to population births.
- K3, (3) not shown: if POP is shown worse in a group of cells and T is shown to help in the CRP, `CRP + T` takes POP's place as the method. Otherwise the paper shows both and prefers neither. If K1 drops T, K3 chooses nothing.
- What claim 2 shows of POP is never carried over to a replacement: that needs a test of its own.

**What is said of our transitions, the decisive reading.** (3) is only a check against a loss. For POP / `CRP + T` the report answers two questions for each group of cells, ten returns and none, always both: better, worse or undecided; and whether the interval lies within 0.97 to 1.03.
- No claim of a gain rests on SW's own transitions unless POP is better with ten returns.
- "The choice among reusable transition models does not matter here" needs both intervals within that range and no single cell whose whole interval lies outside it.

The first lines of the report: claims, kill rules, transitions, harm (each cell where the interval of POP over another arm lies above 1). Without a claim: RET, LATE, FIRST, the physical theta of the queue, evidence, labels merged and found, seconds, and how often a history reached the cap of 48 labels (it can then open no other, and `change-point` loses that mass).

## Warnings, written before the study
- Claim 2 compares a filter that can return with one that cannot, in cells where 10 of 14 changes return. A gain is expected; its size is the question, since T alone already places a returning product near its theta.
- We think that the CRP fits our streams as well as SW does: our returns follow no fixed order, so the passages that SW counts carry little.
- We expect no difference between POP and `CRP + T`.

## Development (NOT EVIDENCE)
Full length: **two** streams in Ac0 and Bc0 (51900, 51901), **one** in the other cells. Ratios of RMSE on ALL, geometric means; no intervals.

| | Ac0 | Bc0 | Dc0 | mean | Ac10 | Bc10 | Dc10 | mean |
|---|---|---|---|---|---|---|---|---|
| `change-point + T` / `change-point` | 0.89 | 0.78 | 0.80 | 0.821 | 0.80 | 0.92 | 0.86 | 0.857 |
| `CRP + T` / `CRP` | 0.93 | 0.90 | 0.86 | 0.896 | 0.94 | 0.96 | 1.01 | 0.969 |
| POP / SW | 1.01 | 0.92 | 0.86 | 0.925 | 0.90 | 0.98 | 1.00 | 0.963 |
| POP / `change-point + T` | 1.06 | 1.00 | 1.01 | 1.021 | 0.94 | 0.90 | 0.82 | 0.887 |
| POP / `CRP + T` | 1.03 | 1.01 | 1.00 | 1.015 | 0.97 | 1.02 | 0.98 | 0.990 |
| SW / `CRP` | 0.96 | 0.99 | 1.00 | 0.983 | 1.01 | 1.00 | 0.98 | 0.996 |

In Ac0 the two streams disagree: POP / `CRP + T` is 0.95 and 1.13, POP / SW 0.90 and 1.13. If family A scatters like that (sd 0.12 of the logarithm) and the others by 0.02, 40 streams give the mean an interval of about 1.3 % to each side, still enough to show equality within 3 %. Two streams fix no spread.
Much of it is the filter's own chance: on 51901 the two runs of `CRP + T` have errors 0.37 and 0.19, those of POP 0.35 and 0.30. Both runs are averaged; the intervals hold this noise.

## What may not be said
Not that these are the authors' programs, or that we beat their papers: both models run in our filter, with our changes. Not that T belongs to their models. Nothing about products that are not alike, or a plant: v5.46 has the other laws of the products. Not that two arms are equal, unless the interval lies within 3 %.

## Run
120 jobs of levels, 240 test jobs, the report. About 4 h on six workers: test jobs took 237 to 394 s each on a busy machine, a job of levels 20 to 75 s.
Launcher figs/recall/logs/s48_v548_run.sh; checks tools/recall_rivals/test_v548.py. Needs a C compiler (`cc`).
