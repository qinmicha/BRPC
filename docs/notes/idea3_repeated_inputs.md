# Idea c, online experimental design with memory: "repeat an old experiment" (final note, 2026-12-25)

First worker: idea, first code, pilots; his note is kept as w2/NOTE_first_worker.md (its sections are cited as N1-N8). Second worker (this text): checks, one change
of method, the test on untouched seeds. Folder: /private/tmp/claude-501/s/202570774666/scratchpad/new_ideas/c/ (c/). The repository was only read.

## 1. Result in short
- **The first form (GMa4: after an alarm, repeat four stored rows of the likeliest remembered regime) does not work.** On 30 untouched streams GMa4 / GM is 1.002
  [0.837, 1.179] on returns and 1.031 [0.945, 1.126] on the whole stream. The pilot's 0.76 and 0.86 on four streams were luck of the rows.
- **The changed form (FP, "fingerprint": the same four input rows in EVERY batch) works when regimes return exactly.** FP / GM: 0.630 [0.565, 0.709] on the whole
  stream (29 of 30 streams), 0.217 [0.180, 0.266] on returns. Against the restart that is told the change points: 0.436, and 0.534 when that restart gets FP's own theta step.
- **It does not work when regimes return inexactly.** Truth moved by twice the noise at every return: FP / GM 1.032 on the stream, 1.116 on returns.
- One discrepant synthetic family with five parameters. It says nothing about the present one-parameter factory data (section 7).

## 2. The idea
BRPC and our filter recognise a regime through the simulator, the very thing that is wrong. At a repeated input the simulator's error is the same number as last time, so
"same regime or not" can be read from data against data. A few standing input rows are run in every batch; their responses are the regime's fingerprint. A recognised
regime brings back ALL its rows, and theta is estimated from old and new rows together. Requirement: the operator can set some inputs.

## 3. What was wrong with the first form (judgement before the test, confirmed by it)
1. It acts too late and too seldom: only after an alarm, which itself comes from the simulator's likelihood; it cannot act in the first batch of a return.
2. It asks one remembered regime only, the one the filter already believes in. Rows run in regime c say nothing about regime c'.
3. Identity is not theta (N4.5): a recognised regime gave back a cloud of 256 atoms, sometimes merged from several regimes, and one bad batch could still move it. In the
   pilots 43-63 % of the squared error sat in the 6-16 % of batches (3-10 of a visit) in which a false mode won; R3, told the names, had them too.
4. The reading fixed in N5 was sound, and right to demand GMa4n and opponents without memory. Four streams were far too few: redrawing all rows and noise of the same
   regimes moved a single stream's error by up to a factor 2.5. Also wrong in N3: two regimes' true responses differ by about 1.1 (rms), not 0.7.
His checks (p01_check.py) pass on the final rep.py: 4 identities with rm.filters.run exact, factor nothing without discrepancy, no look-ahead in 5 arms, rows answered by the
truth. Not checked: the label mode (GML, G0L), which was therefore not run.

## 4. The one change: FP (w2/fp.py)
Particles are regime histories z_1..z_t: every batch belongs to a stored regime or to a new one. Everything else is computed given the history.
- Transition: stay 1 - h; jump h: 1/2 to a new regime, 1/2 split evenly over the other stored ones. h = 0.02 and 1/2 are GM's constants.
- Weight, from the standing rows only: in a regime with n earlier batches and mean response ybar, prod_p N(y_p; ybar_p, s^2 (1 + 1/n)), s = 0.2. No simulator, no theta,
  no discrepancy model. **Proved** (normal algebra, flat prior on the regime's response) given: white noise of known sd, a response constant inside a regime and equal at returns.
  Expected log Bayes factor against a regime that differs by D_p: sum_p D_p^2 / (2 s^2 (1 + 1/n)); on the development regimes, n = 1: median 24-44 nats, minimum 1.9-12.
- A new regime: mean over 512 uniform theta of prod_p N(y_p; f(x_p, theta), v), v = mean noise-rule variance so far. **Plug-in**: only its order of size matters.
- theta given the history: U(theta) exp(-SSE / (2 s_r^2)) over all rows of the regime (its last 15 batches), the standing inputs once with their mean response,
  s_r^2 = max(s^2, min SSE / rows): the filter's guided importance sample, 1,024 points. No small motion: theta is constant inside a regime (an assumption GM does not make).
- The standing rows: greedy from 512 uniform inputs, so that the simulator's responses of random parameter vectors are easiest to tell apart. No data enter. It turned out not
  to matter (section 5, B8). Histories kept: the 32 best, at least 1e-6 (deterministic; no resampling noise).
- Why cut the simulator out of the regime weights: with a discrepancy its likelihood is overconfident and gives the false alarms (GM 2.5 per stream, FP 0.0).
Checks with known cases (w2/q03_check.py, all pass): the posterior over histories equals brute force over all 203 (32 without memory) histories of six batches to 1e-9; no
look-ahead in 5 arms; simulated log Bayes factor 2.351 against the formula's 2.344; told names give the directly pooled theta (0.002); two regimes with the same truth
are merged without harm; without memory no old regime is ever named. The pooled sample against a 16,384-point one: means within 0.07 (one batch), 0.003 (ten batches).

## 5. The test (reading fixed in w2/READING2.md, digests in w2/frozen.txt, both before the first run on seeds 9564-9599)
Family D of v5.24, d = 5, 20 rows, 150 batches, seeds 9570-9599, one repetition. FP was shaped on 9560-9563 only (one version, no constants tuned; the search was made
faster before the first full table). RMSE of theta; RET all return batches, RL0 their first batch, W1 / W3 batches 1-2 / 3-10 of later first visits, W5 all but segment 1.
| arm (30 streams) | RL0 | RET | W1 | W3 | W5 | false alarms |
|---|---|---|---|---|---|---|
| G0 no memory / GM memory as prior | .507 / .269 | .324 / .180 | .466 / .459 | .255 / .253 | .320 / .223 | 3.6 / 2.5 |
| R2 told changes / R3 told names too | .543 / .139 | .326 / .162 | .483 / .483 | .256 / .256 | .323 / .217 | |
| GMa4 / GMa4n (its rows, paired law off) | .278 / .277 | .182 / .166 | .476 / .467 | .268 / .273 | .230 / .222 | 2.7 / 2.8 |
| designed rows, no memory: G0d4 / R2d4 / G0riskA | .509 / .543 / .509 | .322 / .331 / .314 | .468 / .495 / .447 | .250 / .245 / .229 | .318 / .325 / .307 | |
| **FP** | **.072** | **.039** | **.432** | **.188** | **.141** | **0.0** |
| FPsim: FP's rows and theta step, regimes weighted by the simulator | .209 | .134 | .416 | .207 | .180 | 1.5 |
| FP0: FP without memory | .511 | .269 | .435 | .185 | .265 | 0.0 |
| R2p: told changes, 20 random rows, FP's theta step | .536 | .265 | .465 | .174 | .263 | |
| GMs: GM on FP's rows | .284 | .241 | .441 | .312 | .274 | 1.1 |
**A. GMa4, reading of N5.** Primary (RL1p at most 0.85): 1.002 [0.837, 1.179], 19 of 30: MISSED. First visits 1.065 (limit 1.05) MISSED, W1 1.038 holds. Whole stream
1.031 [0.945, 1.126]: no gain. Against its own rows without the paired law 1.128 [0.952, 1.299]: MISSED. More than design without memory: ratio of ratios 1.011
[0.844, 1.170]: MISSED. Against the best design without memory (G0riskA) 0.751 [0.663, 0.838]: holds, but that is GM's memory. Design alone: G0riskA / G0 0.958 [0.896, 1.024].
**B. FP.** Ratios of W5 unless said:
| | reading | result | |
|---|---|---|---|
| B1 | FP / GM at most 0.75, below 0.90, 22 of 30 | 0.630 [0.565, 0.709], 29 of 30, median 0.66; leaving one stream out 0.613-0.652 | HOLDS |
| B2 | the same on returns at most 0.60 | 0.217 [0.180, 0.266], 30 of 30; first batch of a return 0.266 [0.198, 0.345] | HOLDS |
| B3 | no harm at first visits, 1.05 | W1 0.941 [0.862, 1.022]; W3 0.742 [0.621, 0.875] | HOLDS |
| B4 | the pairing: FP / FPsim at most 0.90 | 0.780 [0.712, 0.852], 22 of 30, median 0.92; returns 0.290 [0.234, 0.371] | HOLDS |
| B5 | the memory: FP / FP0 at most 0.75 | 0.531 [0.489, 0.575], 30 of 30 | HOLDS |
| B6 | told changes: at most 0.75 | R2 0.436 [0.398, 0.477]; R2p 0.534 [0.489, 0.583]; 30 of 30 both | HOLDS |
| B7 | best other arm at most 0.85 | FPsim (0.180) 0.780 [0.712, 0.852]; PM (no design: 20 random rows, FP's histories and theta step, weighted by the simulator; 15 streams, .184) 0.739 [0.666, 0.820], 13 of 15 | HOLDS |
| B8 | luck: half of the gain at most | all rows and noise redrawn: GM 0.988, FP 1.156 [1.005, 1.350]; the gain is 3.2 times the larger in logs. Random standing inputs 1.03, 1.03 | HOLDS |
| B9 | the paper's code at most 0.75 | 8 streams (9570-9577, stopped by the budget, not by a result). Best: B-BRPC-F on random rows, .328 (FP .128, GM .204 there): FP 0.389 [0.321, 0.483], 8 of 8; GM / the same 0.621 [0.541, 0.719]. On FP's own rows it gets .406; C-BRPC-F .521 | HOLDS |
On the redrawn streams FP@1 / GM@1 is 0.738 [0.650, 0.847]: the size of the gain is 0.63-0.74, not 0.63 sharp.
On the 15 streams 9570-9584: FP .136, told names with FP's theta step (R3p) .144, FP / R3p 0.948 [0.901, 1.021]: FP recognises regimes as well as being told. GM with random stored rows after an
alarm, three draws, over GM: W5 0.994 / 0.965 / 0.974, RL1p 0.992 / 0.963 / 0.939 with intervals about +-0.2 on RL1p: the luck of four rows, which GMa4 does not leave.
**Found on the way, not a fixed reading:** PM / GM on W5 is 0.788 [0.691, 0.904], 14 of 15, returns .143 against .194. PM needs no design at all, only histories with pooled rows and a theta
constant inside a regime. It uses the same data as GM and deserves its own test, near-returns first.
**C. Near-returns** (seeds 9564-9573; at every return theta* moves by rms 0.10, the response by 0.38): FP / GM on W5 1.032 [0.941, 1.116] holds the limit of 1.10; on returns
1.116 [0.999, 1.248] MISSES it by 0.016. FP is still better than FP0 (returns 0.833 [0.775, 0.896]) and R2p (0.845 [0.735, 0.959]), but the simulator-based memory of GM is as good or better.

## 6. What it says, and its weak points
1. The gain has two parts: rows, pooled theta and histories without any paired comparison give FPsim / GM about 0.81; the paired comparison gives the other 0.78.
2. What is left for FP is first visits: 95 % of its squared error on W5 (54 % in their first two batches). No memory can help there; directions a and b aim at it.
3. **Exact returns are built into this family** (same truth, same noise law, theta constant inside a visit). FP uses all three; GM uses none of them fully. Test C shows the price: a
   returning regime that differs by two noise sds should be called new, and then nothing is borrowed. That little is borrowed is what FP / FP0 = 0.83 suggests; the names were not traced.
4. **White noise between batches is assumed.** By formula (rough: four rows, n = 5, a normal stand-in for the new regime's law): a shift common to a whole batch with sd 0.1 / 0.2 / 0.3 makes one batch in 500 / 23 / 7 of the SAME
   regime look new. Real plants have such shifts. The noise sd is taken as known (every arm's noise rule uses the same 0.2); the repeats could estimate it. Neither was run.
5. The comparison is not "same rows": FP designs a fifth of its rows. On FP's rows GM gets worse (0.274), so the rows alone do not explain the gain.
6. Two candidates were read on the same 30 seeds (GMa4 missed, FP held); FP's intervals are far from the limits, so this does not change the verdict.
7. FP keeps histories deterministically and draws theta by importance sampling: a Rao-Blackwellised particle filter, but not the small-motion filter of v5.24.

## 7. Relation to the project and to published work
- The factory table cannot answer a repeated row, and with one parameter v5.25 already recognises the level in 98-99 % of revisit batches and one batch fixes theta (N8, from the
  specifications): no gain for theta to be expected there. For new PlantSim panels four standing rows per batch cost nothing to ask for and would test points 3 and 4 above.
- Closest work, all from memory and unchecked: check standards and control samples in metrology and process control (the fingerprint itself is that old idea); Box and Hill 1967,
  Atkinson and Fedorov 1975 (discriminating designs); Adams and MacKay 2007, Fearnhead and Liu 2007 (exact online change points with pruned histories); sticky HDP-HMM, Fox et al.
  2011 (recurring regimes); Liu, Bayarri and Berger 2009, Plummer 2015 (cutting a wrong module out). New, as far as I know: using repeats to name a returning regime in online
  calibration so that the simulator's discrepancy cannot mislead the memory. No search was made; the novelty is modest.

## 8. Is a full study worthwhile?
Yes, a small one, if the owner accepts the condition that some inputs can be set. Not for GMa4: closed. Before any claim, in this order:
1. Inexact returns: a third choice "a neighbour of regime r" (theta from r's cloud with a wider prior, responses compared with an extra variance), judged on streams with exact
   returns, near-returns of 0.5, 1 and 2 noise sds, and slow drift inside a visit. Without this the method is for exact recurrence only.
2. Batch-wide shifts and unknown noise sd (estimated from the repeats); 2, 4, 8 standing rows of 20; 4-row batches; d = 1, 2, 3, 8; the sharp family (little to gain expected).
3. The paper's code with a fair use of the same knowledge: BRPC restarted by FP's own fingerprint alarms. That separates "better detection" from "borrowing".
Own probability of a clear win over BRPC in a full synthetic study: exact returns and inputs that can be set, about 90 %. With near-returns, drift and batch effects as equal cells: that an
arm of this kind still beats the paper's code clearly, about 75 %, but mostly by the filter (GM / B-BRPC-F is already 0.62); that the FINGERPRINT is what adds a clear gain there, about
35 %. On the present one-parameter factory rows: about 5 %.

## 9. Files and cost
- First worker: rep.py, rm/ (copies of tools/recall_multi), runner.py, score.py, p00-p04, out/pilot1-5. Test A: out/test/D5_<seed>.npz (runner.py, arms listed in w2/run_all.sh).
- w2/: fp.py (FP and its controls), runner2.py (sets fp, more, near, paper), score2.py (every table above), q01 (pilots' error), q02 + dev1.txt (development), q03 + check1.txt
  (checks), q04 (bootstrap: coverage 0.92 on lognormals), q05 (where the error sits), READING2.md, frozen.txt, run_all.sh, run_all.txt (log), out/.
- Run: c/w2/py.sh c/w2/runner2.py fp c/w2/out 9570 ...; then c/w2/py.sh c/w2/score2.py (full paths). FP takes about 4.6 s a stream (GM 2.5 s); FPsim 10 s.
- Processor time of the second worker: about 93 (20 for checks and development, 73 for the test) minutes, one process. Seeds never touched: 9574-9599 of the near family; all of 9564-9569 of family D as it is.
