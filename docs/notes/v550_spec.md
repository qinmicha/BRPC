# v5.50 specification: may the method take the published transitions?

Status: 2027-01-01 (Chicago). Design and code, reviewed twice and changed, not launched, no study stream built.
POP, the method so far, is a switching filter with two parts of ours: a law T learned on the earlier products, from which new regimes may be born, and transitions (SW's) that remember which product followed which. v5.48 found no difference above 3 % between SW's transitions and the published ones of Stimberg, Ruttor and Opper (2012), a Chinese restaurant over segments, at about half the time. There all products were alike and the order was random. May the method be `CRP + T`?
Code: tools/recall_final/. Results: figs/recall/s50/.

## Cells
The first five kinds are finished builders with new seeds.
- v5.46's builder: 15 regimes x 8 batches x 4 rows. Families A, B (five parameters) and D (the queue, three). `c0`, `c10`: products alike, 0 or 10 of 14 changes are returns. `u0`, `u10`: products spread. `h0`, A and B alone: two groups of products.
- v5.45's queue: 16 regimes x 8 batches x 4 rows: `Dret`, `Eret` (four products four times), `Dnew`, `Enew` (16 products), `Enear` (four products close together).
- **New: the order of the products**, alike as in `c10`. 30 regimes, 5 products, 6 rounds, families A, B, D. There the memory of passages has time to learn.
  - `r30`: a fixed order that repeats, A B C D E A B C ..
  - `s30`: the same first round, then every round shuffled by itself. A round that would put a product twice in a row is drawn again.
  - Products, first round, inputs and noise are the same in both, and so are the responses wherever the same product stands.

Test: 16 streams a cell, 55000-55015 for A, 55100-55115 for B, 55200-55215 for D, 55250-55265 for Dret and Dnew, 55300-55315 for E. Development: 55900-55949. 53000-53399 was asked for, but v5.23 holds 52300-53299 and v5.26 used 54000-54024. Nothing is tuned.

## The arms
v5.48's filters, their budget and settings. 2 runs an arm in c0 and c10, 1 elsewhere.
- `CRP + T` and `POP` in every cell.
- `CRP` where products are spread or in two groups. It is the honest guard: the same transitions without T, so it shows what T does there. SW would differ in two things.
- `popular + T` in both orders: SW's restaurant alone (v5.42's setting `popular`), with T. It remembers no passages and counts every segment, like the CRP; like SW it leaves the present label out of a change. So `CRP + T` against it shows the present label, and it against `POP` shows the passages, **with the counts of the restaurant, which change with them**.
- `SW` in Dnew and Enew, for v5.47's safeguard.
- `change-point + T`, no return, in c0 and c10.
- `BRPC` in v5.47's cells, with the configuration and the form of forecast chosen in v5.47 for that cell (figs/recall/s47/pick.json). No new choice.

In v5.47's cells (the queue's five, Ac10, Bc10) our filters also forecast every batch, by v5.47's code. One run gives theta and forecast; the forecaster's time is taken off.

## Readings, fixed now
`CRP + T` over the other arm: RMSE of theta on ALL batches, CRPS, processor seconds. Paired by stream, geometric mean, 95 % interval (t on logarithms), families with the same weight, not adjusted for the number of comparisons. Each claim stands for itself.
(1) **Main: non-inferiority to POP on the mean of each of 10 groups**, upper end at most 1.03. Theta: c10; c0; u0 and u10; h0; r30; s30. CRPS: Dret and Eret; Dnew and Enew; Enear; Ac10 and Bc10.
(2) **Time** against POP on the mean of each group: interval below 1. "Half the time" is no claim: the size is reported.
(3) Against `CRP`: on the mean of u0 and u10 upper end at most 1.03; in each of Ah0, Bh0 upper end at most 1.05 (v5.46's limits).
(4) CRPS, v5.47's gates on **the standard queue schedules**: against BRPC interval below 1 on the mean of Dret and Eret (four products four times each), and of Dnew and Enew (16 products once each); against SW on the mean of Dnew and Enew upper end at most 1.03. Not "wherever products return": in Enear they return too.
(5) Against `change-point + T`: on the mean of c10 ratio at most 0.95 and interval below 1; on the mean of c0 upper end at most 1.03.
A claim about a mean fails too if in one of its cells the whole interval lies above 1.03.

**The order, fixed now.** For each family and stream: log ratio of the RMSE in r30 minus that in s30; mean with equal weights, interval as above. Above all for `popular + T` / `POP`; also for `CRP + T` / `popular + T` and for `CRP + T` / `POP`.
- That a part of SW depends on the order is said only if the lower end of its difference is above 0 (of the ratio of ratios: above 1).
- The first tells of the passages, the second of the present label. The passages are named in the report only if the first shows it.

**Kill rule.** If (1) fails in any group, the method stays POP, and the paper says in which groups. "SW's transitions are better there" only where the whole interval lies above 1. A cell that alone breaks a group is named as shown worse there. Otherwise a loss was only not excluded. If (1) holds and (2) fails, there is no reason to change. If both hold, the method may take the CRP's transitions, and SW's stay as an ablation.
(3), (4), (5) do not decide that. What fails there is not said of `CRP + T`, also where an earlier study showed it for POP.
A difference within 3 % that is shown in POP's favour is named, also when (1) holds.
No claim: Enear against BRPC, where POP lost by 9 % in v5.47; it has a line of its own at the head of the report. Also described: errors at returns, evidence, labels, coverage, log density.

## Does the proposition hold with the CRP?
docs/notes/borrow_method6.md, section 3, compares two **exact** filters with the same law on histories, one with births from U, one from J = (1 - w) U + w T. Here they are `CRP` and `CRP + T`.

**A history** is now a sequence of segments, each with a label; two neighbours may have the same one. Let M be the segments so far, m_k those of label k, c = M - 1 the jumps. Before batch t
- a jump comes with chance (1 + c) / (20 + t - 1);
- it goes to label k with m_k / (M + gamma), **the present one included**, or to a new one with gamma / (M + gamma).

**The jump to the same label** counts as a jump and as a segment: c and m_k grow by one. It opens no label and draws no theta. So the chance to leave label j is h (1 - m_j / (M + gamma)), less than the hazard h.

**The premises.** The chance Pi(H) of a history rests on c, m, t and gamma alone: not on theta, nor on the origin of a label. So it is the same in both filters, and so is the cap on the labels. Given H, and given the origins of the labels (or the share w), with the laws T_b fixed as functions of the past, the labels are independent, and the evidence of label k rests on the SET D_k of its batches. Without the origins they are not: a share that is learned couples them. The learned share is therefore treated by its all-uniform term below. A jump to the same label changes Pi(H) and no D_k. The proof uses nothing else of the transitions.
- **(a), (b), (d)** speak of one label and its data. They hold as they stand.
- **(c)** holds with K the number of LABELS, not of segments: m_(CRP+T)(y) >= sum over H of Pi(H) (1 - w)^K prod m_U(D_k).
- **With the learned share** the count runs over births that had a T. The opening label has none, so there are B <= K - 1, and all of them are U-born with chance 1 / (B + 1) >= 1 / K. By Jensen: **log m_(CRP+T)(y) >= log m_CRP(y) - log E_CRP[K | y].** That is a little better than the note's log(1 + E[K]).

**What it does not give.** It compares the CRP with and without T. It says nothing of CRP + T against POP: these have different laws on histories, and neither bounds the other by a constant. That comparison is this study's. **It is a bound for exact filters, and our runs can miss it**: in development one run in Au10 (55901, the first) has 6 nats less than the bound. The note's reservations stay: particles are not exact, the law of a new label's variance comes from the filter's own clouds, and nothing here bounds the error of theta.

**In the code.** v5.48 checked evidence, theta, jumps, births and labels against the sum over all segmentations, jumps to the same label included. New here: with one row a batch the forecast's density equals the filter's evidence, also with the CRP's transitions; the bound in (c) held on three other development streams, which is no check of it in general.

## Development (NOT EVIDENCE)
First design, 2 streams a cell, 55900 and 55901, 2 runs an arm (1 in Enear). It had a fixed order of 15 regimes and 3 products in the place of s30. `CRP + T` / `POP`, and the processor time:

| group | ratio | time |
|---|---|---|
| alike, ten returns | 1.000 [0.930, 1.076] | 0.51 |
| alike, no returns | 1.012 [0.906, 1.129] | 0.62 |
| spread | 0.997 [0.977, 1.019] | 0.62 |
| two groups | 0.989 [0.785, 1.246] | 0.71 |
| fixed order, 15 regimes | 1.007 [0.898, 1.129] | 0.47 |
| **r30** | **1.113 [0.910, 1.362]** | 0.61 |
| CRPS, Dret and Eret | 1.003 [0.956, 1.053] | 0.64 |
| CRPS, Dnew and Enew | 1.000 [0.989, 1.011] | 0.80 |
| CRPS, Enear | 0.996 [0.970, 1.023] | 0.16 |
| CRPS, Ac10 and Bc10 | 1.001 [0.985, 1.018] | 0.50 |

- In r30 POP was better in all six streams, its evidence 23 to 36 nats higher. The review found the loss at twice the budget too. So the kill rule is expected to fire there.
- Time is saved in every group, half of it only in some. The first draft of (2) asked for a quarter less in every group; that was given up after the first stream of each cell.
- Against `CRP`: 0.994 spread, 0.898 two groups. Against BRPC: 0.854 and 0.933; Enear 1.090. Against `change-point + T`: 0.900 and 1.020.

The order, the design as it is now: 4 streams a cell (55900-55903), 1 run an arm, RMSE of theta:

| | r30, fixed | s30, shuffled | fixed over shuffled |
|---|---|---|---|
| `popular + T` / `POP` | 1.049 [1.014, 1.085] | 0.991 [0.966, 1.016] | **1.058 [1.026, 1.091]** |
| `CRP + T` / `popular + T` | 1.021 [0.997, 1.044] | 1.004 [0.983, 1.025] | 1.017 [0.984, 1.050] |
| `CRP + T` / `POP` | 1.070 [1.027, 1.116] | 0.995 [0.969, 1.022] | 1.076 [1.029, 1.125] |

In these streams the loss comes with the order and goes with the passages; in shuffled rounds the three are alike. That leaving the present label out adds to it is not shown. The two first streams of r30 are those of the table above.

## What may not be said
Not that the two transition models are the same. Not that the order of products never matters: one fixed and one shuffled order were tried, with five alike products. Not that the CRP's transitions are ours. Not that our filter is the authors' program. Not that the passages alone make a difference, even if the order's reading is shown: the counts of SW's restaurant change with them. Two of the three families are ours. BRPC is tuned for its forecast.

## Run
80 jobs of levels, 400 test jobs, the report. About 3 h on six workers, from the times of the development jobs, 3.5 h at most.
Launcher figs/recall/logs/s50_v550_run.sh; checks tools/recall_final/test_v550.py. Needs a C compiler (`cc`).
