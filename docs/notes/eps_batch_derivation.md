# How the retrieval threshold eps should depend on the batch size (derivation and exploratory check)

Written 2026-12-21 (Chicago), revised the same day after two independent reviews (the first recomputed the definition, equation (1), the distances and the bounds with its own code). Every
PlantSim row used here was seen before (physical_data.csv mode 1; v5.6 and v5.8 records). Nothing is adopted; no code, run or frozen file was changed.
Marks: **[C]** computed (read from the code, taken from saved records, or the retrieval stage recomputed); **[I]** inferred, or derived under the assumptions stated there.
"Consultation N" = the consultation log in docs/notes.

## Summary

- eps should be lower while few rows of the current segment have been seen, and lower still when many history windows compete. The batch size matters mainly through the number of rows
  seen. After many batches the best value settles near 0.35 for batches of 4 to 25 rows.
- v5.6 liked 0.20 at 4 rows because the first 4 rows cannot yet correct a wrong match, and because several windows compete there, so a low threshold still finds a right one. At
  20 rows wrong matches do no harm, and there is only one right window, which 0.20 often rejects at the two noisy levels (5 and 10 min).
- One number cannot serve all six levels. At 20 rows, keeping 90 % of all matches needs eps of about 0.32, because of the noisiest level (10 min). 25 and 30 min are easy to tell apart (at
  n = 3 same-level distances there are at most 0.045 and wrong-level ones at least 0.278), but only with an eps below 0.28. Even without 30 min, with one window per past segment, the values
  in section 6 sit at the limit.
- The error rates in section 6 are per comparison of the current segment with one past segment. Over a stream, missed matches get rarer and wrong matches more frequent with every
  closed segment.
- The rule is an empirical fit, form and constants, to this plant's rows with known levels. The derivation explains its ingredients; it does not give a law. The next round can check it, not
  confirm it.
- A cleaner criterion is a two-sample test on averaged curves that uses each level's own scatter. On these rows it keeps all six levels apart, with more misses than planned (11-20 % instead
  of 10 %). To admit safely one must show that two levels are close (an equivalence test); not finding a difference is not enough. The v5.8 veto is an additional safeguard, not a guarantee.

Symbols: b = rows per batch; n = batches of the current segment seen so far, so n b = rows seen; K = number of possible history windows ("entrances") in **one** closed segment, i.e. its
length in batches - 5. The method knows K, because it knows the segment boundaries; it cannot know how many windows of a level exist in all. Level = a value of theta* (5, 10,
..., 30 min). D = the distance of section 1.

## 0. Results in numbers

1. Rule: **eps(n, b, K) = E(b) [1 - c_K / sqrt(n b)]**, E = 0.349, 0.339, 0.360 at b = 4, 10, 20; c_1 = 0.16, c_7 = 0.74 (an empirical fit [C]). One window: 0.32-0.33 at 4 rows
   and 0.35 at 20 rows; seven windows: 0.22-0.27 and 0.30-0.33.
2. In this fit eps rises with b at a fixed n (0.22, 0.26, 0.30 at b = 4, 10, 20 for n = 1 and K = 7; 0.32, 0.32, 0.35 for K = 1) and with n. That is a property of the target (an average over
   levels, best of K windows, an upper bound), not a law: for one level and one window the bound falls with n (section 3) [C]. The
   value for many batches, E(b), is flat between 4 and 25 rows; the same-level distance itself falls like 1/sqrt(b) only beyond about 33 rows per batch [C].
3. v5.6 changed two things together with b [C]: the number of windows (7-21 of the right level at 4 rows, 1 at 20) and the rows seen. A wrong match costs 0.11 min at 4 rows seen and less
   than 0.005 min from 8 rows on (real responses). The extra rejections at 20 rows come from fewer windows and from less scatter; how much is due to which depends on the order in
   which they are changed (K: 95 % if changed first, 36-41 % if changed last). At 5 min, which carries 78 % of the lost revisit gain, K accounts for all of it in either order.
4. Both limits (at most 10 % missed, at most 5 % admissions of an adjacent level, per comparison, averaged over levels 5-25 min) can be met with one eps at 4, 10 and 20 rows, but at K = 1 only
   just, above all at 4 and 20. Over all six levels one eps cannot meet them at K = 1 (4 and 20 rows), and for b <= 3 not even over 5-25 min [C]. That is a conflict between levels, not
   between neighbours: with an eps of its own every neighbouring pair can be separated from 6 rows per batch on, and at 4 rows every pair except 5-10 min at n = 1 [C].
5. At 10 and 20 rows the conflict comes from the noise, 8 times larger at some levels than at others: it appears when only the size of the noise is unequal and disappears when the real
   residuals are rescaled to equal size. At 4 rows one eps for all six levels fails even with equal noise [C].

## 1. The distance as implemented [C, read from the code]

    D_n(a)^2 = (1/n) sum_{r=0..n-1} (1/64) sum_{j=1..64} [ mu_{a+r}(p_j) - mu_{tau+r}(p_j) ]^2 ,      candidate a admitted iff D_n(a)^2 <= eps^2

tau = first batch of the current segment; a = a batch of a closed segment with a + 5 still inside it (window m = 6); p_j = the same 64 fixed points of the physical input box for
every batch, not the batch's own inputs. mu_j = the fitted response curve of batch j: the simulator averaged over a 301-point theta grid with tempered weights
exp(-0.1 SSE / (2 0.10^2)), plus the posterior mean of a Gaussian-process discrepancy, additive over the five inputs (total variance 0.5, length scale 0.15 of an input's
range), fitted to the batch's residuals with noise sd 0.10. Admitted windows get weights proportional to exp(-n D_n^2), at most 32 windows.

- mu_j is a **point estimate**. No posterior width enters D, the threshold or the weights.
- n enters as an average over aligned pairs of batches (and in the weights). b enters only through the fitted curves. eps is the same number for every n, b and K.
- Responses and simulator are multiplied by c = 1.5033 inside the curves only, so eps 0.20 and 0.45 are 0.133 and 0.299 in standardised y, and noise sd 0.10 is 0.150 in D's units.

| piece | file:line |
|---|---|
| distance; admission and weights | calib/recall/dim_screen.py:1061-1067; :963-968, :938-947 |
| fitted curve (theta weights :604, GP :606-618), its constants | dim_screen.py:599-618, :570-571 |
| the 64 points; scale c | dim_screen.py:621-628, dim_real.py:269-270; dim_screen.py:649-659 |
| noise sd 0.10; candidate windows; the rule strict:E | dim_real.py:135, :247; dim_screen.py:1132; dim_borrow.py:600-601, borrow_rules.py:9 |
| 1-D screen: same formula, 50 grid points, c = 1, noise sd 0.2 | quick_theta_screen.py:689-695, :1063-1064, :1153-1155; driver.py:412-421; fingerprint.py:49-72 |

Check [C]: recomputing D from the curves reproduces d2_same_min and d2_diff_min of the code exactly (three development streams, seed 999, 222 queries).

## 2. Distribution of D_n^2

**Mean.** For a batch of level L write mu_j = m_L(b) + u_j: m_L(b) = the average fitted curve over random batches of b rows (true curve plus emulator bias, pulled towards
the common prior curve because b is small), u_j = the deviation of this batch (noise, and which inputs it drew). Let ||g||^2 be the mean over the 64 points and
S_L(b) = E||u_j||^2. For independent batches [I]:

    E D_n^2 = ||m_L(b) - m_L'(b)||^2 + S_L(b) + S_L'(b)      same level (H0): 2 S_L(b);   other level (H1): Delta(b)^2 + S_L(b) + S_L'(b)        (1)

(Here batches are disjoint draws from 200 rows per level, so they are weakly dependent. S_L is measured on pairs from one redraw, which keeps (1) right on average for H0; for H1 it
overstates S_L by at most b / 200. Statements about spread and windows ignore the dependence.)

n does not appear: averaging squared distances of separately fitted curves does not remove their error. [C, saved records] With one candidate (R20) mean D^2 = 0.026, 0.025,
0.026, 0.026 at n = 1-4; with synthetic responses (E20) 0.047 at every n. Emulator bias is shared by two batches of one level, so under H0 only its variation with the inputs is
left (inside S_L); under H1 it shifts Delta, here by at most 0.04 [C].

**Spread.** With Gaussian deviations of covariance C_L (trace S_L) and d = m_L - m_L', Var D_n^2 = V / n with V = 2 tr(C_L + C_L')^2 + 4 d'(C_L + C_L')d [I]. Under H0
with independent Gaussian batches D_n^2 = 2 sum_j lambda_j chi^2_{n,j} / n exactly, lambda_j = the eigenvalues of C_L, the covariance of mu / sqrt(64) [I]; matching two moments gives
D_n^2 close to 2 S_L chi^2_{nu n} / (nu n), nu = (tr C_L)^2 / tr C_L^2. [C] For the 10 min level nu = 2, 6, 11 at b = 4, 10, 20, about 0.55 b, so the relative spread
depends on n b, the rows seen. This Gaussian model reproduces the upper bounds of section 3 within 0.005 and the lower ones within 0.03.

**What S_L(b) consists of.** Approximately 2 S_L(b) = I_L(b) + 2 tau_L^2 v(b) [I]:
- I_L(b): the batches drew different inputs, so with few rows they pin down theta and the curve differently. It falls roughly exponentially and is small from 10 rows.
- v(b): how strongly noise moves the fitted curve. The table gives the direct average of the squared Gaussian-process weights over random input draws [C]. A closed form, only an approximation
  (random-design theory for a linear smoother; the fitted curve is not linear, because of the theta weights) [I]: for prior eigenvalues eta_k and noise variance s^2 = (c 0.10)^2, kappa
  = s^2 + kappa sum_k eta_k / (b eta_k + kappa),
  gamma = b sum_k eta_k^2 / (b eta_k + kappa)^2, v = gamma / (1 - gamma). With few rows the curve stays at its prior and noise cannot move it; with more rows it follows the
  noise; only when b exceeds the number of free coefficients does v fall like 1/b. PlantSim's five-input curve has about 17-20 of them, and **v peaks at b = 20**; for one
  input the peak is at 5 rows [C, direct averages; for five inputs the closed form peaks at the same place and is up to 37 % too high].
- tau_L: 0.5-0.8 of the level's residual sd (times c). Residual sd (standardised y) at 5-30 min: 0.123, 0.193, 0.039, 0.025, 0.023, 0.024 [C].

Distance of one pair of batches, root mean square (random batches of the 200 rows per level, retrieval stage only) [C]:

| rows per batch b | 4 | 6 | 10 | 20 | 33 | 50 | 100 |
|---|---|---|---|---|---|---|---|
| noise gain v(b) | 0.27 | 0.39 | 0.67 | **1.03** | 0.76 | 0.48 | 0.23 |
| same level, simulator responses without noise (inputs only) | 0.112 | 0.060 | 0.030 | 0.019 | 0.013 | 0.008 | 0.003 |
| same level, simulator + 0.10 noise | 0.177 | 0.152 | 0.177 | 0.218 | 0.190 | 0.149 | 0.100 |
| same level, real responses, all levels | 0.16 | 0.14 | 0.14 | 0.16 | 0.14 | 0.12 | 0.08 |
| same level, real, 10 min (the noisiest): D_ref(b) | 0.33 | 0.30 | 0.30 | 0.34 | 0.29 | 0.24 | 0.16 |
| 20 against 25 min: Delta*(b) = sqrt(Delta^2 + S + S') | 0.367 | 0.373 | 0.376 | 0.377 | 0.376 | 0.376 | 0.375 |
| 25 against 30 min | 0.246 | 0.260 | 0.277 | 0.290 | 0.294 | 0.296 | 0.297 |
| posterior sd of one fitted curve (not used by D) | 0.63 | 0.57 | 0.51 | 0.41 | 0.36 | 0.34 | 0.33 |

At 4 rows the same-level distance is mostly the first part, at 20 rows mostly the second; their sizes happen to be equal. The scatter is not: at 10 min, n = 1, a fifth of the distances
lie below 0.16 at 4 rows, and 5 % below 0.21 at 20 rows [C]. Fit for 10 min, 4-100 rows, within 4 % [C]: D_ref(b)^2 = 0.205 exp(-b / 3.9) + 0.114 v(b).

**Posterior width.** If the two curve posteriors are independent, the expected squared distance of the true curves given the data is D^2 + V_a + V_tau (posterior variances) [I].
sqrt(V_a + V_tau) is 0.89, 0.72, 0.57 at 4, 10,
20 rows [C], always above eps. A small D says that two estimates agree, not that two curves are known to agree.

**Best of K windows.** "Missed" = no window of a same-level segment admitted, "false admission" = a window of an other-level segment admitted: both are about the smallest of K
distances. It lies below a typical distance by an amount that grows with K and with the spread, so it shrinks with n b. With several windows the smallest same-level distance therefore
*grows* with n towards sqrt(2 S_L) [C: R4, mean smallest D^2 0.007 at n = 1, 0.014 at n = 6].
The K windows are **not** independent, and in the tail not even approximately: all of them are compared with the same current batches, and if those are unusual every window is far.
At 4 rows and eps 0.20 the misses at 5 min are 4.8 % with 7 windows and 2.7 % with 21 (independent segments would give 0.01 %), at 10 min 36 % and 16 % (8 % if independent).
Admission saturates: 0.80, 0.93, 0.95, 0.97 with 1, 7, 14, 21 windows [C]. The dependence on K used below is an empirical fit for this reason.

| term | with n | with b |
|---|---|---|
| same-level floor 2 S_L(b), and its differences between levels | does not shrink | flat 4-25 rows, then falls |
| separation Delta(b) | does not change | 0.367 to 0.377 (20-25 min) |
| spread of D_n, shift from the best of K | 1/sqrt(n) | together about 1/sqrt(n b) |
| cost of a wrong match (section 3) | falls exponentially in n b | same |

## 3. Choosing eps

All rates in this section are per comparison: one query (n current batches) against one closed segment of a given level with K windows.

**Fixed miss rate.** eps_lo(n, b, K) = smallest eps with at most 10 % missed. For one level and one window it is the 90 % point of D_n [I]:

    eps_lo = sqrt( 2 S_L(b) chi^2_{nu n, 0.90} / (nu n) )      (moment match; within 0.03 of the direct value at 5 and 10 min [C])                           (2)

It approaches sqrt(2 S_L(b)) **from above**: at 10 min 0.51, 0.47, 0.45 at 4 rows and 0.44, 0.41, 0.40 at 20 rows for n = 1, 2, 3 [C]. So for one level and one window eps should fall
with n.
**Fixed false-admission rate.** eps_hi(n, b, K) = largest eps with at most 5 % admissions of an adjacent level: a lower tail point, which rises towards Delta*(b) as the scatter
shrinks [I]. From 8 rows seen the closest pair decides it (20-25 min: at least 95 % of the admissions at the bound). At 4 rows seen the 5-10 min pair takes part, far apart but poorly
identified: 15 % of the admissions at the bound for K = 1 and half for K = 7; at the schedule's own eps, half for K = 1 and nearly all for K = 7 [C].

**Why the fitted eps increases with n** [C]. From n = 1 to n = 3 the midpoint of the two bounds in section 6 rises by 3-5 % for K = 1 and by 10-22 % for K = 7. Three properties of the target
cause this; none is a general law:
- Averaging over levels: 10 % missed over five levels means about half the matches of the noisiest one, so the average target uses the median at 10 min, not its 90 % point. The median
  approaches its limit from below. For K = 1 this raises eps_lo by 2-8 %. With a limit of 10 % at every level, eps for K = 1 would fall with n.
- Best of K windows: the smallest of seven distances lies below a typical one by an amount that shrinks with n. For K = 7 eps_lo rises by 17-34 %, four fifths or more of the total rise.
- The upper bound rises to its limit from below, by 1-9 %.
The form E(b) [1 - c_K / sqrt(n b)] and c_K are an empirical description of these three effects together, for this target and this plant.

**Minimum expected cost.** With recurrence probability pi, gain G(n, b) of a right match, cost C(n, b) of a wrong one, and densities f0, f1 of the smallest same-level and other-level
distance, the best eps solves f1(eps) / f0(eps) = pi G / ((1 - pi) C), if G and C are the same for every match whatever its distance and the optimum is not at an end [I]. For normal D_n^2 with
the same floor 2 S(b) and the same variance V / n at both levels [I]:

    eps^2 = 2 S(b) + Delta(b)^2 / 2 + (V(b) / (n Delta(b)^2)) ln[ pi G / ((1 - pi) C) ]

- C depends on the rows seen, because new rows overturn a wrong prior. A simplified likelihood comparison of two fixed levels (independent noise 0.10; not a bound for the particle filter,
  whose theta moves and jumps) gives C = d Phi((Lambda - n b rho^2) / sqrt(2 n b rho^2)), d = distance between the levels, rho^2 = evidence per
  row = mean squared simulator difference / (2 0.10^2), Lambda = ln((1 - W) / W) + ln(29 min / (sqrt(2 pi) s_H)), s_H = sd of the history law [I]. With 2.1 nats per row for 25
  against 30 min and s_H = 0.53 min, a wrong match survives in at most 1 % of cases after 9 rows at W = 0.25 and 11 rows at W = 0.02, without any fitted constant [C]. The size is
  right to a factor of 3: predicted 0.78 min for a 30 min first visit at 4 rows, saved 0.52 (synthetic) and 0.26-0.28 (real) [C].
- Saved v5.6 records, W = 0.25, minutes per match [C]. 4 rows per batch, n = 1, 2, 3: C = 0.115, 0.003, 0.001; G = 0.182, 0.086, 0.050. 20 rows: C within 0.001 of
  zero; G = 0.086, 0.021, 0.010. The v5.8 records agree (C = 0.075, 0.005, 0.000 at 4 rows). So C / G is 0.63 at 4 rows seen and at most 0.04 from 8 rows on.
- As C goes to 0 the last term grows without bound: from 8 rows on eps only has to be large enough. [C, levels 5-25, pi = 0.5] The expected benefit stays within 5 % of its best
  for every eps from 0.19-0.37 (by cell) up to 0.60 when n b >= 8, but only for eps in 0.16-0.31 (best 0.24) at 4 rows seen with K = 7, and in 0.31-0.49 (best 0.40)
  with K = 1.

**Can one scalar control both errors?** Let F_same(e) and F_adj(e) be the shares of comparisons whose smallest distance is at most e, for same-level and adjacent-level segments (averaged over
the levels, or for one level). One eps works exactly if some e has **F_same(e) >= 0.90 and F_adj(e) <= 0.05**, that is if eps_lo <= eps_hi [I]. With several levels the order can
reverse: a same-level distance at one level can exceed a wrong-level distance at another. Worst error relative to its limit at the best possible eps, K = 1, smallest and largest over n = 1-3
(above 1 = impossible; last row: n = 1 / n = 3) [C]:

| rows per batch | 1 | 2 | 3 | 4 | 6 | 8 | 10 | 16 | 20 | 25 | 33 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| one eps, levels 5-25 | 3.8-4.4 | 2.4-2.8 | 1.3-1.4 | 0.7-0.8 | 0.3-0.5 | 0.2-0.4 | 0.3-0.5 | 0.4-0.6 | 0.5-0.6 | 0.4-0.6 | 0.0-0.2 |
| one eps, all six levels | 4.4-4.8 | 3.1-3.3 | 2.1-2.5 | 1.3-1.6 | 0.9-1.1 | 0.8-1.0 | 0.9-1.1 | 1.1-1.5 | 1.2-1.5 | 1.2-1.4 | 0.7 |
| an eps for each pair, worst pair | 5.9 / 5.0 | 3.9 / 2.3 | 2.3 / 0.8 | 1.2 / 0.2 | 0.5 / 0.0 | 0.2 / 0.0 | 0.1 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | | |

- One eps for all six levels fails at K = 1 for b <= 4 and for 12-25 rows (6-10 rows: borderline), and for b <= 3 even over 5-25 min. In the tested range n <= 3 more batches do not help [C];
  equation (1) suggests the same beyond it, because the floor stays [I]. With K = 7 one eps exists at 4 and 10 rows, and at 20 rows for n <= 2 [C].
- The failure is a conflict **between levels**. Every neighbouring pair can be separated with an eps of its own from 6 rows per batch on; at 4 rows only 5-10 min at n = 1 cannot (last
  row) [C]. 25 and 30 min are among the easy pairs: in the saved R20 runs at n = 3 the largest same-level distance at these levels is 0.0445 and the smallest wrong-level one 0.2781. But
  keeping 90 % of the matches of all six levels needs eps >= 0.3196, which admits history on 30 of 150 first visits; at most 5 % admissions needs eps < 0.2870 [C, consultations 24 and 25].
- What causes the conflict? The synthetic arms alone cannot show it, because they remove both the unequal size and the structure of the emulator error. Two controls separate them (same
  measure, six levels, K = 1) [C]:

| responses | 4 rows | 10 rows | 20 rows |
|---|---|---|---|
| real | 1.4-1.6 | 0.9-1.1 | 1.2-1.5 |
| simulator + Gaussian noise of each level's real size (unequal, no structure) | 1.6-1.8 | 1.5-1.6 | 2.0 |
| simulator + real residuals rescaled to sd 0.10 at every level (structure, equal size) | 1.1-1.4 | 0.0-0.3 | 0.0-0.1 |
| simulator + Gaussian noise 0.10 (the synthetic arms) | 1.1-1.5 | 0.1-0.6 | 0.1-0.5 |

  So at 10 and 20 rows the unequal size of the noise is enough to defeat one eps, and the structure is not. At 4 rows one eps fails with equal noise too: the part of the scatter that comes
  from the inputs still differs between levels, and at n = 1-2 25 and 30 min overlap when their noise is 0.10 instead of 0.024.

**A cleaner criterion** [I]. Two changes remove the weaknesses of a raw threshold: average the curves first, so that the floor shrinks too, and measure the difference in units of its own
scatter. For a stationary segment let d = (mean of the n current curves) - (mean of the h history curves) and

    T = d' (C_current / n + C_history / h)^+ d .                                                                                                           (3)

With known curve covariances C and independent Gaussian batches T is chi-square under H0, with as many degrees of freedom as the covariance has rank; at a separation delta it is
noncentral with parameter delta' (C_current / n + C_history / h)^+ delta, which grows with both n and h. The threshold is then a chi-square quantile for every b, n and level, and the
batch size decides only the power: 90 % kept and 5 % admitted need a noncentrality of about 21 for rank 10 and 25 for rank 17 [C].
- **Not rejecting is not enough.** With little data T rarely rejects, so "admit unless T rejects" is weakest exactly where wrong matches cost most. To admit safely, fix the smallest
  separation that would do harm and admit only if T lies below the lower 5 % point of its noncentral distribution at that separation (an equivalence test). Then, under
  these assumptions, wrong admissions are held at 5 % by construction and lack of data shows up as misses [I].
- Exploratory check, seen rows, all six levels, K = 1, h = 6; C from the history level on other rows (100 per level), restricted to the directions with 95 % of its variance; error rates on
  the remaining rows [C]. "Admit unless rejected at 10 %": missed 11-13 % at 4 rows and 20 % at 10 rows (n = 1-3), adjacent levels admitted at most 0.5 % (worst
  pair 4 %). Equivalence test at the closest neighbour's separation: missed at most 1.6 %, admitted 6-7 % on average but 17-22 % for the worst pair. At 20 rows there are too few rows to
  split; with C from other redraws of the same rows 12-15 % are missed and none admitted. So T separates levels that one eps cannot, but its chi-square size is only approximate here (C is
  estimated, and a neighbouring level has another C).
- It needs C for each level, from labelled or simulated rows, and the choice among several windows must be calibrated jointly. It has not been run through a filter.

**Implication** [I]. One raw-distance threshold cannot be the only safeguard when levels differ in noise. The v5.8 veto asks a different question: do the current rows support the recalled prior
against the flat one? Their evidence grows by 1-4 nats per row even for the closest pairs (20-25 and 25-30 min, real rows [C]). But it is an additional safeguard, not a guarantee: it admits
whenever Z(R) / Z(U) > 1/2, so also when the flat prior predicts better, and it uses the same rows that selected the history. In v5.8's synthetic arm at 4 rows it admitted 6 of 450 first
visits; all six did harm (1.39 min on average), five of them with Z(R) < Z(U), and the first-visit ratio was 1.035, above the 1.02 limit [C, saved records]. Whether eps may be set by the miss
side alone once the veto is in place is unproven.

## 4. v5.6's direction: competing explanations

v5.6 (W = 0.25), 0.45 -> 0.20 [C]. 4 rows: first-visit MAE falls by 0.013 (P4) and 0.023 min (R4), 93-98 % of it at n = 1; revisit gain falls by 0.006. 20 rows: first visits unchanged;
revisit gain falls by 0.015. Same-level history admitted at 0.20: 1550/1620 (R4), 426/540 (R20); all 114 misses at 20 rows are at 5 (25) or 10 min (89).

**First visits: wrong matches are overturned by data** (main cause there) [C]. The cost depends on the rows seen, not on b: 0.10-0.13 min at 4 rows seen, at most 0.004 from 8 rows, inside
the same 4-row arms; zero at 20 rows although 0.45 still admits history on 330 of 900 first visits. The levels being further apart at 20 rows (25-30 min: 0.25 -> 0.29) adds little: 0.20
admits 17/900 first visits at 4 rows and 0/900 at 20. The 40 % first-visit firing at 0.45 is not noise: it is the levels 25 and 30 min, whose neighbour is closer than 0.45 at any n and
b (P20: 60/150 at every n); only at 4 rows seen does noise add to it (P4: 104/150 at n = 1).

**Revisits: why does 0.20 reject more at 20 rows?**

| explanation | prediction | result [C] | verdict |
|---|---|---|---|
| measurement noise falling like 1/sqrt(b) | typical same-level distance at 20 rows 0.45 of that at 4; K = 1 admission rises from 0.80 to 0.98 | 10 min: 0.33 -> 0.34; admission 0.80 -> 0.79 | rejected for 4-25 rows |
| noise gain of the fitted curve peaks near 20 rows | typical same-level distance grows | synthetic responses: 0.18 -> 0.22; real: 0.16 -> 0.16, better identification makes up for it | real, visible only with equal noise |
| less scatter of D at 20 rows (section 2) | a noisy level loses its occasional small distances | 10 min, K = 1: admission 0.21 -> 0.02 | part of the cause, at 10 min only |
| fewer windows (K 7-21 -> 1) | admission falls with K, more so where D scatters more | K = 1 against 7: 0.80 and 0.93 at 4 rows, 0.79 and 0.84 at 20 rows | part of the cause, all of it at 5 min |
| different mix of levels | the arms weigh levels differently | equal weights | no |

The two causes, fewer windows and less scatter, interact, so their shares depend on which is changed first (admission at 0.20, six levels, n <= 3; recomputed 0.947 at 4 rows and
0.794 at 20, saved 0.957 and 0.789) [C]:

| order | first step | second step | share of K |
|---|---|---|---|
| K first | K 7-21 -> 1 at 4 rows: -0.145 | b 4 -> 20 at K = 1: -0.008 | 95 % |
| b first | b 4 -> 20 at K 7-21: -0.09 to -0.10 | K 7-21 -> 1 at 20 rows: -0.06 | 36-41 % |

- Average of the two orders: K about two thirds, b one third. Interaction (the b effect at K = 1 minus that at K = 7-21): +0.08 to +0.09. It comes from the scatter: at 10 min seven windows
  instead of one raise admission from 0.21 to 0.64 at 4 rows, but only from 0.02 to 0.07-0.10 at 20 rows, where few distances are small [C].
- The near-zero b effect at K = 1 is a cancellation: 10 min falls by 0.19, 15, 20, 25 and 30 min rise by 0.07, 0.04, 0.01 and 0.01, 5 min by 0.01 [C].
- By level, K accounts for the whole fall at 5 min in either order (-0.22 or -0.25 of -0.21), and for 74 % or 12-18 % of it at 10 min [C].
- On synthetic responses the split also depends on the order: K 30 % if changed first, 86 % if last [C].
- What the lost matches cost is a separate question. 78 % of R20's lost revisit gain is at 5 min and 22 % at 10 min: a lost match costs 0.26 min at 5 min and 0.02 at 10 min [C, saved
  records]. Weighting admissions by the saved gain per match gives K 84 % if changed first and 88-89 % if last, so for the reading that v5.6 failed at 20 rows K is the main cause in
  either order [I: it assumes that the gain per match does not depend on K, and the effect of K on theta error has not been measured].
- What the saved runs cannot separate: K, b and n b move together there. The split above rests on recomputing the retrieval stage with K set by hand on the same 1,200 rows; more than one
  window at 20 rows needs history batches that share rows, computed in two ways (hence the ranges). The first-visit cause is identified inside the 4-row arms, by n.

## 5. Exploratory check on rows already seen

Smallest distance per query, saved v5.6 records, n = 1 / 2 / 3 [C]:

| arm, windows in all | median | 95 % (same) or 5 % (other) point | admitted at 0.20 | at 0.45 |
|---|---|---|---|---|
| R4 same level, 7-21 | 0.028 / 0.037 / 0.042 | 0.166 / 0.192 / 0.213 | 1550/1620 | 1617/1620 |
| R20 same level, 1 | 0.049 / 0.048 / 0.046 | 0.370 / 0.349 / 0.359 | 426/540 | 535/540 |
| E4 same level, synthetic, 7-21 | 0.075 / 0.093 / 0.100 | 0.145 / 0.179 / 0.188 | 1583/1620 | 1620/1620 |
| E20 same level, synthetic, 1 | 0.211 / 0.214 / 0.214 | 0.289 / 0.264 / 0.257 | 173/540 | 540/540 |
| P4 first visits, other levels, 45-225 | 0.381 / 0.459 / 0.493 | 0.196 / 0.215 / 0.221 | 12/450 | 233/450 |
| R4 first visits, other levels | 0.416 / 0.498 / 0.540 | 0.209 / 0.223 / 0.227 | 5/450 | 209/450 |
| P20 first visits, other levels, 5-25 | 0.542 / 0.550 / 0.550 | 0.277 / 0.282 / 0.284 | 0/450 | 180/450 |
| R20 first visits, other levels | 0.654 / 0.658 / 0.659 | 0.288 / 0.286 / 0.287 | 0/450 | 150/450 |

- Fit of the constants [C]. The midpoint (in logs) of eps_lo and eps_hi follows E(b) [1 - c_K / sqrt(n b)] over the 18 cells of section 6 with rms error 0.002 (largest 0.006), with
  E(b) = sqrt(D_ref(b) Delta*(b)). K = 1 at b = 6, 8, 12, 16, 25, 33: within 0.009. c_K = 0.16 + 0.44 Phi^-1(2^(-1/K)) describes K = 1, 3, 7, 14, 21, 45 at b = 4 within 0.009. That is an
  empirical fit (the windows are not independent, section 2); do not use it beyond K = 45.
- Sampling error of E(b) from the 200 rows per level: 0.012, 0.014, 0.020 at 4, 10, 20 rows [C]. The same recipe on simulator curves with noise 0.10 at every level, no physical
  row, gives E = 0.32, 0.30, 0.34, c = 0.18, 0.87: about 10 % lower [C].
- Against v5.6, in-sample [C]. With K per segment the rule gives 0.22, 0.26, 0.27 for R4 (K = 7), 0.15, 0.21, 0.24 for P4 (K = 45), 0.35 for R20 (K = 1) and 0.31-0.33 for P20 (K = 5):
  v5.6's direction. Taking the saved cells next to these values: R20 revisit gain 0.035-0.039 (needed 0.027; 0.20 gave 0.023), first ratios 1.000 at 20 rows, 1.005-1.022 for P4 and
  1.002-1.036 for R4 (limit 1.02): the 20-row failure would be repaired, the 4-row reading stays open.

## 6. Proposed rule and the fixed schedule for the matched-history audit

**eps(n, b, K) = E(b) [1 - c_K / sqrt(n b)]**, c_K = 0.16 + 0.44 Phi^-1(2^(-1/K)), K = windows of the candidate's own closed segment (at most 45).

| b | 4 | 6 | 8 | 10 | 12 | 16 | 20 | 25 | 33 |
|---|---|---|---|---|---|---|---|---|---|
| E(b) [C] | 0.349 | 0.333 | 0.332 | 0.339 | 0.347 | 0.356 | 0.360 | 0.354 | 0.329 |

- This is an **empirical fit and a calibration table for this plant**, form and constants (section 3): E(b) = sqrt(D_ref(b) Delta*(b)) needs batches whose level is known (the noisiest level and
  the closest pair). For another plant it must be recomputed from labelled rows, or from the emulator with an assumed noise.
- Not beyond 33 rows per batch: there the two bounds move apart (0.16 and 0.375 at 100 rows), every eps between them meets both limits, and the falling midpoint has no meaning. Not under
  drift within a segment, which adds a term to H0 that is left out here.
- Why the midpoint: it keeps the same relative distance to both limits. It is also close to the cost optimum: at most 8 % of the expected benefit lost for pi = 0.3-0.8 at 4 and
  20 rows, against up to 31 % (0.20, K = 1, 4 rows), 38 % (0.20, K = 1, 20 rows) and 40 % (0.45, K = 7, 4 rows) [C, levels 5-25].

**Target of the table:** per comparison of one query with one closed segment of K windows, at most 10 % missed (segment of the same level) and at most 5 % admitted (segment of an adjacent
level), levels 5-25 min equally weighted, no veto; eps from the rule, rounded to 0.01. Use the eps column as it stands. The rates are predictions for redraws of the same rows [C]. "All" =
mean over levels or pairs; the pairs 10-15 and 15-20 min are admitted in at most 0.3 % of cases. The 25-30 min pair is outside the target: it is easy to separate, but only below these eps
values. The schedule is frozen in docs/notes/v513_spec.md.

| b | n | K | **eps** | lower - upper bound | missed: all | 5 min | 10 min | 15-25 min | admitted: all | 5-10 min | 20-25 min | 25-30 min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 1 | 1 | **0.32** | 0.308 - 0.342 | 0.092 | 0.069 | 0.349 | 0.013 | 0.014 | 0.025 | 0.027 | 0.98 |
| 4 | 2 | 1 | **0.33** | 0.317 - 0.351 | 0.089 | 0.036 | 0.400 | 0.003 | 0.005 | 0.002 | 0.018 | 0.98 |
| 4 | 3 | 1 | **0.33** | 0.315 - 0.353 | 0.088 | 0.016 | 0.420 | 0.000 | 0.001 | 0.000 | 0.005 | 0.99 |
| 4 | 1 | 7 | **0.22** | 0.155 - 0.315 | 0.041 | 0.040 | 0.126 | 0.013 | 0.008 | 0.032 | 0.000 | 0.44 |
| 4 | 2 | 7 | **0.26** | 0.198 - 0.338 | 0.033 | 0.026 | 0.120 | 0.006 | 0.001 | 0.002 | 0.000 | 0.97 |
| 4 | 3 | 7 | **0.27** | 0.218 - 0.345 | 0.034 | 0.011 | 0.153 | 0.001 | 0.000 | 0.000 | 0.000 | 0.98 |
| 10 | 1 | 1 | **0.32** | 0.273 - 0.364 | 0.064 | 0.001 | 0.318 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 10 | 2 | 1 | **0.33** | 0.289 - 0.368 | 0.057 | 0.000 | 0.283 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 10 | 3 | 1 | **0.33** | 0.295 - 0.369 | 0.055 | 0.000 | 0.277 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 10 | 1 | 7 | **0.26** | 0.189 - 0.351 | 0.032 | 0.000 | 0.162 | 0.000 | 0.000 | 0.000 | 0.000 | 0.39 |
| 10 | 2 | 7 | **0.28** | 0.221 - 0.360 | 0.028 | 0.000 | 0.141 | 0.000 | 0.000 | 0.000 | 0.000 | 0.93 |
| 10 | 3 | 7 | **0.29** | 0.239 - 0.364 | 0.024 | 0.000 | 0.119 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 20 | 1 | 1 | **0.35** | 0.324 - 0.369 | 0.073 | 0.000 | 0.365 | 0.000 | 0.001 | 0.000 | 0.006 | 1.00 |
| 20 | 2 | 1 | **0.35** | 0.334 - 0.371 | 0.079 | 0.000 | 0.395 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 20 | 3 | 1 | **0.35** | 0.339 - 0.372 | 0.079 | 0.000 | 0.395 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 20 | 1 | 7 | **0.30** | 0.247 - 0.360 | 0.039 | 0.000 | 0.196 | 0.000 | 0.000 | 0.000 | 0.000 | 0.99 |
| 20 | 2 | 7 | **0.32** | 0.277 - 0.366 | 0.031 | 0.000 | 0.155 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| 20 | 3 | 7 | **0.33** | 0.293 - 0.368 | 0.024 | 0.000 | 0.118 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |

- **The K = 1 cells are at the limit.** On random halves of the rows the expected miss rate of the schedule exceeds 10 % in 8-34 % of the halves per cell at 4 rows, 10-16 % at 10 rows (two
  separate computations) and 26-39 % at 20 rows (one computation, n = 1, 2); with K = 7 at 4 rows it never does [C]. In an audit of 30 redraws the chance that every observed rate stays inside
  its limit is about one half. A miss rate somewhat above 10 % at K = 1 would therefore not refute the rule.
- An average of 5-9 % hides 28-42 % missed at 10 min for K = 1. The levels should be reported separately.
- K = 7 at 20 rows needs 240 history rows per level; it was computed with overlapping history batches.
- Predictions that could fail in the audit [C]: 0.20 misses 18-26 % in every K = 1 cell; 0.45 admits 25-38 % of adjacent levels in every cell.
- The rows are the ones that gave the constants, and the audit's admission rates at K = 1 and 7 were in effect previewed here (retrieval stage only; no theta error was computed). So
  the audit can check the arithmetic and measure theta error; it cannot confirm the rule.

**Per query in a stream** [C]. A query meets every closed segment. Missed = no window of any same-level segment admitted; admitted = some window of any other-level segment admitted (one, two or
three closed segments of every level, same schedule, K per segment), mean over levels 5-25 min, n = 1 / 2 / 3:

| b, K per segment | closed segments per level | missed | wrong level admitted | the same at 5 min |
|---|---|---|---|---|
| 4, 7 | 1 | 0.042 / 0.029 / 0.028 | 0.017 / 0.001 / 0.000 | 0.053 / 0.003 / 0.001 |
| 4, 7 | 2 | 0.022 / 0.017 / 0.015 | 0.028 / 0.001 / 0.000 | 0.087 / 0.003 / 0.000 |
| 4, 7 | 3 | 0.017 / 0.010 / 0.009 | 0.041 / 0.002 / 0.000 | 0.136 / 0.004 / 0.000 |
| 10, 1 | 1 | 0.066 / 0.064 / 0.050 | 0.000 | 0.000 |
| 10, 1 | 2 | 0.031 / 0.025 / 0.022 | 0.000 | 0.000 |
| 20, 1 | 1 | 0.075 / 0.081 / 0.076 | 0.001 / 0.000 / 0.000 | 0.000 |
| 20, 1 | 3 | 0.026 / 0.028 / 0.028 | 0.007 / 0.000 / 0.000 | 0.000 |

- False admissions grow with the number of closed segments: at 4 rows seen from 1.7 to 4.1 %, at 5 min from 5 to 14 %. With 30 min in the history, 25 and 30 min first visits admit
  each other's history in 40-72 % of cases at n = 1 and in 95 % or more from n = 2 (4 rows, K = 7), and always at 10 rows (K = 1) and 20 rows.
- Long segments (K = 45, a monotone stream like P4, 0.15 / 0.21 / 0.24): first visits at 10-25 min are admitted in at most 1.2 %, but 30 min in 0 / 14 / 91 % at n = 1 / 2 / 3, because
  eps rises with n past the 25-30 min distance (about 0.22). By then a wrong match costs less than 0.01 min at W = 0.25, but 0.09-0.14 min at W = 0.02 (saved P4 records).

**A lead, not part of the schedule** [C, found after the fact on these rows]. Admit if D_n(a) <= t c s_a, s_a = residual sd of the candidate window's own six batches (min SSE / (b - 1),
pooled). At 10 and 20 rows with K = 1, any t in 1.7-2.1 keeps misses at every level below 10 % and admissions of every neighbouring pair, 25-30 min included, below 5 %. The range is narrow,
the 5-10 min pair sets its upper end, and it shrinks with more windows (K = 7, 10 rows, n = 1: 1.1-1.8). At 4 rows no t does it: there the same-level distance is not proportional to the
noise (1.1-2.0 times c x residual sd by level, against 0.8-1.2 at 10-20 rows). And it only tests for the same level: at the quiet levels it would mean eps of about 0.1 and would reject
near-repeats that might still help [I]. It has not been run through a filter.

## 7. What a pre-registered test needs (proposal)

- The schedule above, frozen before any row is drawn. No refit of E or c_K, no change of target. State whether a rate is per comparison or per query; for a rate per query, fix the number
  of closed segments per level.
- New PlantSim rows: neither physical_data.csv nor the 3,600 rows reserved for the frozen v5.12. Preferably levels other than multiples of 5 min, because E(b) rests on one noisy level
  (10 min) and one close pair (20-25 min).
- The unit is a block of disjoint rows: 3 current batches plus 6 (K = 1) or 12 (K = 7) history batches, i.e. 36, 90, 180 rows (K = 1) or 60, 150, 300 rows (K = 7) at b = 4, 10, 20.
- Size (exact binomial, 95 % one-sided bound, power 0.8) [C]: adjacent admissions <= 5 % at a true rate of 0.2 %: 59 blocks. Misses <= 10 % at a true rate of 5 %: 179 blocks. At
  K = 1 the expected 6-9 % cannot be told from 10 % (1,290 blocks at 8 %). Against a limit of 15 %, 134 blocks (4,824, 12,060, 24,120 rows at b = 4, 10, 20) give a power of 81.5 % if the
  true rate is 8 % but 68.0 % if it is 9 %, as expected at 4 rows; 80 % at 9 % needs 190 blocks (6,840, 17,100, 34,200 rows). Relaxing the limit to 15 % is a choice, not a consequence.
- K crossed with b, so that the two are not confounded again; 0.20 and 0.45 as references, and statistic (3) with an equivalence threshold as the principled alternative; error rates by level
  and by pair; theta error (first-visit ratio <= 1.02, at least 2/3 of the revisit gain) with the panel as the unit. Six panels are the least for a two-sided sign-flip p below 0.05.

## 8. What remains uncertain

- All constants come from the same 1,200 rows. The lower bound rests on the 10 min level; without it E is about 0.26 and the schedule would be stricter [C].
- The effect of K on theta error is unmeasured, so the statement that K is what cost v5.6 its 20-row reading is an inference.
- The schedule protects only pairs at least as far apart as 20-25 min. It admits the 25-30 min pair in most cells because its eps is set by the noisier levels, not because the pair is hard to
  separate. 30 min is also the edge of the prior box.
- The closed form of the noise gain, the moment-matched quantile (2), the posterior-width identity, the cost optimum and the survival formula are approximations under the assumptions stated
  with them; the bounds and the schedule do not use them.
- Costs and gains are from v5.6 at W = 0.25 for 4 and 20 rows; nothing was measured at 10 rows, and at W = 0.02 a wrong match at 4 rows costs about five times more.
- Which case a new plant resembles depends on whether its residual noise differs between levels. With equal noise the noise gain of the fitted curve matters more (E20).

How it was computed: mean curves of random disjoint batches of the 200 rows per level (generator tag 999; no particle filter, no study seed or split id), 60, 100, 150 redraws at
4, 10, 20 rows and 20 at the other sizes, 80 random halves for the row-sampling check, plus the saved v5.6 and v5.8 records. The scripts are outside the repository (scratch folder eps_n).
