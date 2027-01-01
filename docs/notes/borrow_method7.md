# A return that begins in the middle of an old segment: what bears on the entrance method (2027-01-01)

The regime-and-position model that this note was to propose is withdrawn by the owner: an entrance of the original method may be any batch of a closed segment, so a return can already join an old path in its middle. Kept here is only what I found that bears on the original method. It comes from a linear Gaussian toy, not from study code: 5 parameters, one regime whose theta moves on a straight path, 6 visits of 10 batches, 300 streams a cell (scratchpad: path_toy.py, path_out.json, method7_gate.md, written before the run).

## 1. Can 4 rows over a window of m batches tell the position?

Unit: **delta** = how far theta moves per batch along the old path, in one-batch sds along the path; the same number is how far the mean response at the batch's inputs moves per batch, in noise sds.

- One batch tells the position to about 1 / delta batches, a window of m batches to 1 / (delta sqrt(m)). The evidence between two entrances k batches apart grows as m delta^2 k^2 / 2 nats.
- v5.43's drifts are delta = 0.24 (size 3) and 0.71 (size 9), by my conversion of the study's sizes (k sqrt(5) sds of one visit of 10 batches, in 9 steps). So one batch of 4 rows places a return within about 4 and 1.4 batches, the window of 6 within 1.7 and 0.6.
- Toy, 4 rows, posterior sd of the start after 1, 4, 9 batches: 2.0, 1.1, 0.85 at delta = 0.6 (formula 1.7, 0.83, 0.56) and 1.0, 0.57, 0.44 at delta = 1.2 (0.83, 0.42, 0.28). It is 1.2 to 1.6 times the formula, because the old path is itself estimated; my gate allowed 1.5 and was missed at 9 batches. With 20 rows: 0.83, 0.49, 0.34 at delta = 1.3 (0.75, 0.37, 0.25).
- What an error of position costs in theta is delta times that error: 1 / sqrt(m) one-batch sds along the path, whatever delta. A slow path cannot be located and need not be.
- With 4 rows and 5 parameters a single batch does not identify theta at all. Position is told by the response, not by a per-batch theta.

## 2. The nearest entrance against averaging

Stand-in for the method in the toy: every batch of every earlier visit is an entrance with its smoothed law; an entrance's distance is the squared distance of the responses seen so far from its aligned laws; `nearest` takes the least, `averaged` weighs all entrances by exp(-distance / 2).

| RMSE of theta, `nearest` / `averaged` | theta constant | delta 0.2 | 0.6 | 1.2 |
|---|---|---|---|---|
| 4 rows, visits start at the beginning; at random places | 1.20; 1.20 | 1.10; 1.06 | 1.06; 1.03 | 1.06; 1.02 |
| 20 rows (delta 2.2 times larger) | 1.19; 1.21 | 1.02; 1.04 | 1.02; 1.02 | 1.04; 1.01 |

- Intervals are within 0.01 of each value. The nearest single batch found anew at every batch loses more against the weighted batches: 1.35 where theta is constant, 1.03 to 1.18 where it moves.
- Reason: among many entrances of the same place the nearest is the one whose own error looks most like the current batch's noise, and its law then repeats that noise. Where one batch pins the position (20 rows, fast path) the two agree.
- The 1-parameter toys of recall_theory.md say the same for returns: with four earlier visits the nearest entrance alone leaves 0.089 of the local squared error at the first batch, uniform weights 0.037, the code's softmax 0.037, one fixed visit 0.079.
- A limit of my stand-in, not a finding about the method: it used the aligned law for the whole visit and held the last law past the end of a stored visit. With starts at random places and a fast path it then lost to a tracker without memory (1.2 to 1.5 at 20 rows). The original method goes on with BRPC's own update after the window.

## 3. Prior work

Verified = opened or seen in search results on 2027-01-01. Memory = not checked.

- The nearest past state, then what followed it: analog forecasting (Lorenz 1969, through secondary sources). Weighted ensembles of analogs beat the single nearest: [Zhao and Giannakis](https://arxiv.org/abs/1412.3831), verified from the search summary.
- Entering a stored sequence at any place: local alignment in profile hidden Markov models (HMMER), verified through a paper that uses it; Eddy's 1998 review not opened.
- One latent trace, and positions along it to which noisy series are aligned: continuous profile models, [Listgarten et al. 2004](https://papers.nips.cc/paper/2721-multiple-alignment-of-continuous-time-series), verified.
- States whose mean is a trend in the time since entry, with a time origin and warping: trended HMMs (Deng et al. 1994) and segment models (Ostendorf et al. 1996), both verified from search summaries only.
- Duration as part of the state: [Johnson and Willsky](https://www.jmlr.org/papers/v14/johnson13a.html), verified. Regime-specific dynamics: switching linear dynamical systems, [Fox et al.](https://arxiv.org/abs/1003.3829), verified. Resets of the continuous state: [Bracegirdle and Barber](https://proceedings.mlr.press/v15/bracegirdle11a.html), abstract verified.
- Alignment with Gaussian processes: [Kazlauskaite et al.](https://arxiv.org/abs/1803.02603), abstract verified. Memory only: recurrent switching linear dynamical systems (Linderman et al. 2017), left-to-right models in Rabiner's tutorial.

So "a return may start anywhere on a stored path" is old. The original method's aligned window is an analog method with a soft choice of analogs; that is how it should be described.

The gates of the withdrawn model, for the record: G1 to G4 and G6 passed, G5 as said above.
