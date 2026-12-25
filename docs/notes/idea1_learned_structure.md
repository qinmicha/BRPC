# new_ideas/a: a prior for a new regime learned from the regimes already seen (second worker, 2026-12-25; replaces the first handover note, kept in full as NOTE_first_worker.md)

Status: finished, nothing running. Synthetic streams only; the first worker's seeds 9500-9529, mine 9600-9641 and 9649 (debugging). About 92 minutes of one processor (v2/compute_log.txt;
first worker 21). The plant has ONE parameter: nothing here applies to its rows.

## 1. The idea, and the verdict
The filter keeps the regimes it has been through, notices which parameters never moved and how far the others spread, and starts a new regime from that instead of from the whole box.
- Sharp responses (simulator right): CONFIRMED on fresh seeds, d = 8 and d = 5, also when parameters start to move after a long rest. At d = 8 about half
  of the RMSE gain at first visits over the v5.24-size restart is a search gain (the restart with 4 times the search recovers it); the other half is information from the past.
- With a structured discrepancy (the realistic case, family DE): the gain over the present memory filter GM shrinks to 8 % [2, 13] at first visits, and a better sample adds nothing.
- Memory of regimes and learned structure do combine into one prior without a constant per case (H3, section 5); with a guided sample it is the best arm without given change points
  in every sharp cell with structure, and costs nothing against the filter without memory where there is none.

## 2. The arms
v5.24's filter: theta_t ~ (1 - h) K + h J_t; stay 4,096 particles, jump sample 512 points, h = 0.02. Nobody but R2, R2L, R2X, RS is told a change point.
| arm | jump law J_t, or what it is |
|---|---|
| G0 / GM | U / (U + M_t) / 2, M_t the stored clouds: the filter without memory / our present memory filter |
| R2, R2L, R2X | restart from the box, told the change points; guided sample of v5.24's size / 4 times / 16 times the search |
| RS | told the change points AND which coordinates move: redraws those from 4,096 blind points (a reference, not a bound: blind in four coordinates it is poor) |
| H (first form) | 1/2 U + 1/4 M_t + 1/4 P_t, P_t per coordinate a Student t: K - 1 degrees of freedom, centre = mean of the K regime means, scale^2 = (s_k^2 + vbar_k)(1 + 1/K) |
| H2 (second form, FROZEN) | third part: a particle of the present posterior, each coordinate replaced with probability rho_k by a draw of P_t; 4,096 blind draws |
| H3 (mine, exploratory) | 1/2 U + 1/2 [(1 - nu) M_t + nu S_t], closed form, guided sample (section 5) |
rho_k = (1 + sum_j c_jk) / (2 + J): c_jk = probability that coordinate k changed at jump j, from "same" N(0, v + v') against "changed" (difference of two uniform levels), equal odds.

## 3. Verification of H2 (v2/verify.py, output reproducible in 12 s)
- Own derivation of the population law and of rho_k against the code: 200 random archives, largest difference 4e-11. Draws of P_t against its density: largest z 2.1 over 25 cells.
- Known answer: on the factorised family every part of a batch's evidence is a finite sum of one-dimensional integrals. State of real runs intercepted at every batch, d = 2 and 3:
  used / exact, where the part matters: stay 1.00 / 1.00 / 0.99, U 1.01 / 1.00 / 1.00, third part 0.96 +- 0.08 / 1.02 +- 0.04 / 0.98 +- 0.10. No bias seen, but the BLIND third part is
  noisy already at d = 3 (sd of its log 0.32 and 0.49, 0.14 at d = 2, against 0.02-0.03 for the guided U part).
- No use of the truth: with theta, regime names, moving pair and segment length destroyed the run is identical number for number; with the future cut off, its past is identical.
- No knowledge of HOW MANY coordinates move: rho_k starts at 1/2 for each. Two assumptions of the model do match the generator: levels are uniform on the box when they change, and
  changes are along coordinates. The first is mild (any broad law gives the same odds); the second is what PL tests.
- Plug-in, not derived: regime means stand for the levels, vbar_k is counted twice on purpose (wide), coordinates independent.

## 4. Test of H2 as frozen (reading written first: v2/READING_2.md, digests v2/frozen_2.txt; tables v2/tables_2.md)
20 rows, 10 batches per visit, 15 segments, one run per arm. RMSE ratios pooled over streams, 95 % paired bootstrap. W1 = first two batches of later first visits, W5 = all after segment 1.
| cell (streams) | W1 H2 / R2 | W1 H2 / GM | W5 H2 / R2 | W5 H2 / GM |
|---|---|---|---|---|
| C2: two of eight move, PRIMARY (30) | 0.571 [0.493, 0.648], 29 of 30 | 0.546 [0.486, 0.601], 30 of 30 | 0.610 [0.542, 0.687] | 0.537 [0.488, 0.588] |
| C1: one of eight (12) | 0.608 [0.430, 0.806] | 0.715 [0.549, 0.837] | 0.759 [0.506, 1.027] | 0.774 [0.605, 0.875] |
| C4: four of eight (12) | 0.976 [0.873, 1.097] | 0.803 [0.741, 0.874] | 0.989 [0.898, 1.098] | 0.798 [0.738, 0.865] |
| C8: all eight, no structure (24) | 1.152 [1.064, 1.263] | 1.012 [0.999, 1.028] | 1.165 [1.071, 1.278] | 0.985 [0.962, 1.004] |
| E2: d = 5, two move (16) | 0.701 [0.612, 0.858] | 0.582 [0.431, 0.735] | 0.798 [0.715, 0.936] | 0.683 [0.571, 0.795] |
| PL: oblique plane, d = 8 (12) | 0.981 [0.868, 1.095] | 1.021 [0.960, 1.101] | 0.923 [0.810, 1.026] | 1.018 [0.964, 1.083] |
| MX: returns mixed with new regimes, two of eight (16) | 0.723 [0.539, 0.815] | 0.692 [0.499, 0.829] | 0.544 [0.435, 0.650] | 0.590 [0.487, 0.682] |
| DE: d = 5, discrepancy, two of five move (12) | 0.574 [0.490, 0.644] | 0.924 [0.868, 0.979] | 0.584 [0.512, 0.648] | 0.943 [0.897, 0.973] |
| E2w: d = 5, two move, 4 rows (8) | 0.786 [0.701, 0.901] | 0.870 [0.821, 0.926] | 0.811 [0.692, 0.968] | 0.720 [0.672, 0.788] |
| E5w: d = 5, all move, 4 rows (8) | 1.106 [1.057, 1.172] | 0.970 [0.950, 0.988] | 1.202 [1.090, 1.308] | 0.959 [0.927, 0.995] |
MX, returns (W2): H2 / GM 0.384 [0.242, 0.741], median 0.95: GM's few failures disappear.
- R1 (replication) HOLDS. R1b: H2 / H 0.931 [0.848, 1.007]: that the second form is better than the first is still not shown. By segment H2 / R2: 0.93 (2-3), 0.60 (4-6), 0.42 (7-15).
- R2 (search or prior), as written NOT MET on 8 streams: H2L / R2L 0.709 [0.422, 1.046]. On 20 streams (second look, amendment 2): H2 / R2L 0.760 [0.614, 0.933], W5 0.818 [0.694, 0.957],
  segments 7-15 0.511 [0.353, 0.706]. Four times the search takes 23 % off the restart (R2L / R2 0.772 [0.689, 0.847]); sixteen times only 3 % more (R2X / R2L 0.968): the restart is then
  at the floor of a flat prior (0.23, RS 0.08). QUOTE THE GAIN AGAINST R2L, not against R2.
- R3 (no structure) MISSES its first limit (1.152 > 1.10), but not because of the idea: H2 / G0 is 1.011 [0.999, 1.027], G0 / R2 itself 1.140 [1.060, 1.238]: our filter's 512 jump points
  against the restart's 4,096 at d = 8. The learned structure costs 1 % where there is none.
- R4 (LOCK-IN), segment 9, where a coordinate fixed for eight regimes moves for the first time (24 streams each):
| | H2 / GM, batches 1-2 | 3-10 | H2 / R2, batches 1-2 | 3-10 | late coordinate still wrong at the last batch: R2, G0, GM, H2 |
|---|---|---|---|---|---|
| BA: a third one starts to move | 0.933 [0.820, 1.031] | 0.715 [0.414, 1.420] | 1.303 [0.925, 1.983] | 0.817 [0.488, 1.326] | 1, 1, 1, 1 of 24 |
| BS: the roles are swapped | 1.026 [0.988, 1.079] | 0.439 [0.289, 0.964] | 1.050 [0.681, 1.595] | 1.228 [0.855, 1.801] | 1, 2, 4, 1 of 24 |
  Limits against GM hold, against R2 two of four are missed (no interval wholly above 1); the filter without any memory (G0) loses as much to R2 there (BA batches 1-2: 1.39, BS 3-10: 1.58). NO LOCK-IN FOUND: the
  uniform half catches the surprise, for that one change the gain is zero, and after it (segments 10-15) it is back: H2 / R2 0.80 [0.68, 0.95] and 0.77 [0.64, 0.94]. What was learned is
  forgotten slowly: seven regimes after the swap the coordinates that stopped moving still have rate 0.54 (from 0.78). With 4 rows a break was not tested;
  without structure 4 rows show no capture: E5w W1 H2 / G0 1.011 [1.004, 1.021].

## 5. One prior for memory and structure: H3 (v2/one_prior.py; exploratory, amendment 2; file frozen after one debugging run, nothing tuned)
"A jump starts from one of the B regimes seen so far and redraws some coordinates: none with probability 1 - nu (a return), otherwise coordinate k with probability rho_k."
M_t = 1/B sum_b prod_k N_bk;  S_t = 1/B sum_b prod_k [(1 - rho_k) N_bk + rho_k T_k];  N_bk the normal law of regime b's coordinate (cloud mean, variance + q^2), T_k = P_t's coordinate law.
nu = (1 + new) / (2 + new + returns), the same count as rho_k; the uniform half stays as guard. Memory is the case "nothing redrawn", learned structure the case "some redrawn", a restart
the case "all redrawn": one sentence, no constant per case. In the literature's terms an urn scheme (Blackwell and MacQueen 1973) with a learned base law (from memory, unchecked).
Because every term has a density the whole jump law gets one guided importance sample: ratio to the exact value 0.998 / 1.000 / 1.001 at d = 2 / 3 / 5 (31 archives each), sd of the log 0.01-0.03.
Do the shares matter? Saved H2 runs re-weighted by a factor of 8: 9 % of the changes would go to another part (C2), 24 % with returns (MX), 0 % without structure (C8).
| cell (streams) | W1 H3 / H2 | W1 H3 / best restart run | W5 H3 / GM | remark |
|---|---|---|---|---|
| C2, fresh seeds 9630-9641 (12) | 0.866 [0.802, 0.919] | R2L 0.673 [0.532, 0.877], 9 of 12 | 0.486 [0.434, 0.535] | segments 7-15: H3 / R2L 0.33 [0.24, 0.46], H3 / RS 1.15 [0.98, 1.35] |
| C4 (12) | 0.645 [0.503, 0.767] | R2 0.630 [0.496, 0.751] | 0.525 [0.447, 0.596] | four moving coordinates work with a guided sample |
| C1 (12) | 0.970 [0.937, 0.989] | R2 0.590 [0.411, 0.786] | 0.760 [0.583, 0.864] | |
| PL (12) | 0.641 [0.524, 0.779] | R2 0.629 [0.504, 0.757] | 0.691 [0.586, 0.817] | not predicted; spread of the levels and extra search, not separated |
| C8 (12) | 0.974 [0.879, 1.102] | R2 1.123 [1.000, 1.276] | 0.891 [0.790, 1.033] | G0 / R2 on the same streams 1.15 |
| MX (16) | 0.934 [0.831, 0.982] | R2 0.676 [0.465, 0.780] | 0.539 [0.443, 0.627] | returns H3 / GM 0.378 [0.240, 0.723] |
| E2 (8) | 0.912 [0.839, 0.929] | R2 0.572 [0.419, 0.707] | 0.668 [0.529, 0.786] | |
| DE (12) | 1.018 [0.952, 1.075] | R2 0.585 [0.487, 0.664] | 0.959 [0.901, 1.003] | no gain with discrepancy |
Its limits: H3 / H2 <= 0.80 missed on C2 (interval below 1), H3 / R2L holds, harm on C8 misses 1.10 against R2 (1.123) and holds against G0 and GM; BA and BS (12 each): W5 H3 / GM 0.51 and
0.53, segment 9 H3 / GM 0.83-0.96 (BS batches 3-10 0.24), no stream still wrong. H3 changes prior and sample at once; that the sample does most of it is an inference (C4, and the shares).

## 6. The paper's code (E2, d = 5, 8 streams; 8,192 particles, our noise, raw and clipped: v5.24's configuration 3; best after the run = B-BRPC-F clipped)
W5 RMSE: B-BRPC-F 0.304, C-BRPC-F 0.477, BRPC-F 0.919, G0 0.080, GM 0.076, R2 0.074, H2 0.054, H3 0.051. H2 / P* 0.176 [0.138, 0.205], 8 of 8; H3 / P* 0.166 [0.130, 0.194]. Most of it is
the filter's: G0 / P* 0.263 [0.197, 0.308]; the borrowing part is H2 / G0 0.671 [0.586, 0.830] on all batches, 0.572 [0.405, 0.686] on W1. More particles would help the paper's code
(v5.24, amendment 1: 0.10 at 65,536 with given boundaries). The first worker's d = 8 comparison (4 streams): H / P* 0.142, G0 / P* 0.260. Not run with discrepancy.

## 7. Where it fails, honestly
1. DISCREPANCY. In DE the error in the coordinates that never move is as large as in those that do (first two batches: 0.28 and 0.29 for H2), although their targets are constant to 0.01: the
   likelihood takes the structured discrepancy for white noise and pulls the filter off what it has learned. A constant guess, the mean of the stream's own earlier TRUE targets (no arm has it), gives 0.215
   in those two batches, H2 0.285, v5.24's family mean 0.308. As long as this holds, no better prior for theta helps much; the discrepancy has to be modelled first (v5.25's direction).
2. The first three regimes: nothing is learned yet (segments 2-3: H3 0.39 against R2L's 0.23 on C2), and a wrong start of an early regime can last the whole visit: in C1 three visits (segments 2 and 4)
   carry 69 % of H2's squared error in batches 3-10 (H2 / R2 1.39 [0.77, 2.03] there). More search in the flat part, as in R2L, is needed whatever the prior.
3. The first change that breaks the structure gains nothing. 4. Structure that is not along coordinates: H2 nothing; H3 something, not understood.
5. Every family here was generated by us with uniform, independent levels; that some parameters never move is often known to the engineer beforehand, who would then fix them.

## 8. A full study, if wanted
Order matters: only after v5.25 has a likelihood with a discrepancy term. Then d = 5 (validated range of v5.24; d = 8 only with R2L's search in every arm), arms G0, GM, H2, H3, "H2's prior with
H3's sampler" (separates prior from sample), R2L, RS, the paper's configurations 1-4; families C1-C5, BA, BS, MX, PL, D, DE, each with 20 and 4 rows, 32 streams, two repetitions, fresh seeds;
readings: W1 H3 / R2L <= 0.75 and H3 / GM <= 0.80 in the structured sharp cells, H3 / GM <= 0.90 in DE (the decisive one), <= 1.05 without structure, segment 9 of BA and BS <= 1.10 against
G0. Cost: H3 6-8 s a run, the paper's code 45 s for three methods: about 20 processor hours. Before it: rates that forget (rho_k from recent jumps) only if a break study asks for it.
My probabilities. Sharp, structured, several parameters: H3 clearly better than the paper's code 95 % (about 85 % that the borrowing part alone is clear against G0 and R2L). With discrepancy and
the present likelihood: whole filter against the paper's code about 80 % (parameter error only; not run here), this idea clear over GM 10 %. On the owner's plant rows (one parameter): 0.

## 9. The first worker's results in short (all in NOTE_first_worker.md, READING_FIXED.md, tables.md)
H on 12 + 8 streams: W1 H / R2 0.684 [0.479, 0.886] and 0.782 [0.539, 0.971]; H2 on 8: 0.605 [0.479, 0.749]; no structure H2 / GM 1.018; v5.24's family D 0.925 of GM; regimes on one segment: H2 / GM
0.956 [0.732, 1.157], GM alone does it. GM worse than the restart with sparse changes: replicated here (C2 W5 GM / R2 1.137 [1.032, 1.251], batches 3-10 1.485 [1.196, 1.792]).
Ideas considered and not taken: transition patterns of regimes, partial recurrence per coordinate, a shared discrepancy. Closest published work (from memory, unchecked): Carlin, Gelfand and
Smith 1992; Adams and MacKay 2007; Turner, Saatci and Rasmussen 2009; Caron, Doucet and Gottardo 2012; Fox et al. 2011 (sticky HDP-HMM).

## 10. Files (all in /private/tmp/claude-501/s/202570774666/scratchpad/new_ideas/a/)
v2/READING_2.md (reading, amendments 1-3), v2/tables_2.md (all tables), v2/verify.py and verify3.py (checks), v2/families.py (streams), v2/one_prior.py (H3), v2/run2.py, run3.py, run4.py
(runners), v2/report2.py, shares.py, const.py, look3.py, v2/out/ (every run), v2/frozen_*.txt (digests), v2/compute_log.txt; v2.sh runs a module: ./v2.sh v2.report2 [CELL]. rm/ is the first worker's code, unchanged.
Deviations: VP (another pair at every change) was cut for time; the clock time of the first line of compute_log.txt is typed by hand; the reading's extension of R2L to 9608-9619 was replaced
by 9630-9641 (amendment 2); two cells with 4 rows were added after the 20-row cells C2, C8, BA, BS, MX had been read (amendment 3).
