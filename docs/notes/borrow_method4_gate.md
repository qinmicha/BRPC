# SW under a biased simulator: gates, written before any run (2026-12-30; this file's creation time is its date)

Kept as written; additions are dated and say what had been seen. The write-up is method4.md. Seeds 45000-45099 (development and timing on 45090-45099), two processes at most, two hours of computing, SW through tools/recall_fast, nothing of the truth in any arm, no repository change.

## What is asked, and what I expect before any number

Does an infinite-HMM filter open labels for ever when the simulator is biased? My derivation says: NOT with random inputs from one law and a learned residual variance (inside a regime the rows are then i.i.d., the working model is wrong in the same way on both sides of any split, and a split is paid for like any extra parameter); YES, at a rate that grows with the error, when the variance is held at the noise; and labels follow the INPUT LAW, not the plant, when that law shifts, because the projected theta depends on it. The toys test these three statements.

## Measurements on the generators (no filter, no gate; readings fixed now)

- **M1, over-dispersion.** At random identified theta, both families, error at its size and at four times its variance: the eigenvalues of (v G)^-1 K, G = E grad f grad f', K = E r^2 grad f grad f', r the residual at the projection, v = E r^2. Reading: largest eigenvalue below 1.5 (median over thetas): SW's working likelihood is calibrated for theta and no sandwich correction is proposed.
- **M2, the projection under another input law.** Two of the eight inputs get the density 1 + c (2x - 1), c = +-0.8; the least-squares theta under that law against the one under the uniform law. Reading: if the rms move of a coordinate is below one posterior sd of an 80-row label (sqrt(v / (80 G_kk))) at the error's own size in both families, a design correction cannot pay at 4 rows there, and toy S is run at four times the error variance only.

## Toy L: labels for ever? (the gate)

One constant regime (one identified theta), 150 batches of 4 rows, uniform inputs; families A (v5.37's) and B (v5.40's); the error at its size (x1) and at four times its variance (x4); 6 streams a cell, seeds 45000-45005; one run an arm.
- **SW**: as in v5.42 (`hdp shared`, learned variance, the study's ordinary size of the family).
- **SW-fixed**: the same code with the residual variance held at the noise variance 0.04 (its law made a point mass).
Read: the mean number of labels over histories at the end, and RMSE of theta over all batches.
- **L1** SW keeps at most 1.5 labels at the end, on average over streams, in all four cells.
- **L2** SW-fixed has at least twice SW's labels at x4 in both families.
- **L3** SW / SW-fixed on RMSE (geometric mean) at most 1.00 at x4 in both families.
All three: "learned variance is what keeps an infinite HMM from opening labels under a biased simulator". L1 failing: SW itself has the gap, and a correction is the candidate.

## Toy S: labels under a shifting input law (gate only where M2 allows)

One constant plant state, 15 visits of 10 batches of 4 rows; every visit has its own input law (two inputs and signs drawn per visit, tilt 0.8). Target: the projection under the uniform law (the generator's theta). 6 streams a cell, seeds 45010-45015.
- **SW**: as is.
- **SW-w**: rows weighted by 1 / density with the tilts told (a ceiling, not a method).
- **SW-we**: the tilts estimated from the inputs of the last 10 batches (c_j = 3 mean(2x_j - 1), shrunk by c^2 / (c^2 + se^2), all eight inputs), weights scaled to mean one over that window: nothing but inputs is used.
- **S1** SW-we / SW on RMSE over all batches at most 0.90 in both families, at the error sizes that M2 admits. Fail: the design correction is no method at this size; it stays a remark with its formula.
- Read beside it: labels at the end of SW (does it label input laws?).

Streams per cell may be cut for time; the number is written here before the cells start.

## Added before the gate cells started (2026-12-30; about 4 minutes of computing used)

Seen: the measurements (sw_measure.log). M1: largest eigenvalue of (vG)^-1 K, median over thetas, 1.04 in family A at both error sizes, 1.23 and 1.38 in family B (x1, x4): below 1.5, so no sandwich correction is proposed. M2: the projection moves under the tilted law by 0.024 and 0.047 rms a coordinate in A (x1, x4), 0.043 and 0.077 in B; that is 0.34, 0.57, 0.52, 0.80 of the posterior sd of an 80-row label: below one sd everywhere. By the reading fixed above toy S runs at four times the error variance only, and I expect it to FAIL S1 there too.
One development stream (seed 45090, family A, x4): SW kept 2.15 labels (best history 2) with RMSE 0.283; SW-fixed reached the cap of 48 labels with RMSE 0.814. So L2 and L3 will probably pass and L1 may fail at x4. Nothing was changed after it.

**Streams:** L: seeds 45000-45005, 6 a cell, four cells (A and B, x1 and x4). S: seeds 45010-45015, 6 a cell, x4 in A and B. Two processes, one a family.

## Added while the gate cells were running (seen: toy L in both families at x1, and the first streams at x4)

So far SW keeps 1.00 to 1.03 labels in every stream and SW-fixed 3 to 20 at x1 and 27 to 48 (the cap) at x4. My formula for the rate, P(chi^2_m > 2 c s^2 / v) with m = min(d, rows of a batch), says that this is not a matter of batches with fewer rows than parameters. One exploratory cell tests that, no gate: **toy L at 20 rows a batch**, family A, x1, seeds 45020-45022, the same two arms. Prediction written now: SW-fixed again opens several labels (more than 3 on average), SW keeps one.

## Added after toys L and S had ended, before one more measurement on the generators (no filter, no gate)

**M3**: how much the residual variance of the projection differs between thetas (30 random thetas a family, error at its size): if regimes differ in it, one variance for the whole stream cannot be right for all of them. It bears on whether the variance has to be learned by label.

## After the runs (2026-12-30)

L1, L2, L3 passed; S1 failed in both families, as expected above; the exploratory cell at 20 rows went as predicted (SW 1.00 labels in 3 streams, SW-fixed 4.2, 9.0, 6.0). M3: the projection's residual variance differs by a factor 1.7 (A) and 1.9 (B) between thetas. 102 minutes of computing in all. Tables: sw_gate.py; logs sw_A.log, sw_B.log, sw_20.log, sw_measure.log, sw_m3.log.
