# v5.32 specification: does it help to recognise WHICH regime returns, or is any prior learned from the past enough?

Status: FINAL before the run, 2026-12-26 (Chicago). The study code exists (tools/recall_prior/). It was reviewed once, by two reviewers; the changes are in "After the review". Nothing of the study has run. Written while v5.31 was running, without its records. RESERVED, never used: stream seeds 1090-1092, 7000-7999, 31100-31599, splits
500-529, redraws 4100-4123, 4130-4135, 4300-4341, 4500-4599. Code: tools/recall_prior/, results figs/recall/s32/; calib/ and the other packages are imported, not changed.

## Question
The paper asks when regime-specific history improves online calibration of an imperfect simulator. Deciding online between the same, a new and a returning regime is known (online iHMM: Yiu et al. 2026, arXiv 2604.14322; COIN: Heald et
al. 2021; Rodriguez 2010). So is a prior for a new regime learned from ALL past regimes without telling them apart (Pesaran, Pettenuzzo, Timmermann 2006), and our law is a form of mixing past posteriors (Bousquet and Warmuth 2002;
Koolen 2012). **With everything else in the filter identical, does a prior made of each stored regime do better after a change than the alternatives, above all than one broad prior fitted to all of them?** v5.24 does not answer this.
Its 0.64 (family D, five parameters, first two batches of returns) is the error with the stream's OWN clouds over the error with ANOTHER stream's clouds; those foreign clouds had 0.90 of the error without memory. That rival was made of
narrow clouds in wrong places. The pooled law here has the right stream's history and is broad: a stronger rival, never run before.

## The filter, the same for all arms
v5.30's (one parameter) and v5.31's (five): scales of movement, learned hazard h_t and law p_t(q), storing (at least 4 batches; clouds of 256 atoms; one whose mean is within 5 % of the range in every coordinate is replaced; at most
24), likelihood, noise rule, guided samples, particle numbers, random numbers. One thing is added: **with C clouds in its archive every arm tries 512 + 256 C places for a new regime** (2,048 + 256 C in large runs).
Where the law draws from a cloud, 256 of them are that cloud's atoms; for every cloud that it does not draw from there are 256 more guided draws, weighted for the arm's own law. Before, `ours` had up to 3.5 times as many places as
`pooled`. Without these draws `reset` is v5.31's `learn m=0` number for number (a switch, for the test). h_t multiplies every law alike, so no arm expects more changes than another at the same counts. No forecast of the response: theta alone is scored.
**Only J_t changes: J_t = a_0 U + sum_k a_k S_k + b T.** U uniform on the box, S_k = stored cloud k moved once by v5.24's kernel, T the pooled law, C the number of clouds, a_0 + sum a_k + b = 1. While C = 0 all have J_t = U. The regime
that is running is not in the archive until its end is recorded; the cloud of its own earlier visit is.

| arm | a_0 | a_k | b |
|---|---|---|---|
| `reset` (`learn m=0`) | 1 | 0 | 0 |
| `pooled` | 1/2 | 0 | 1/2 |
| `last` | 1/2 | 1/2 for the regime closed last, else 0 | 0 |
| `ours` (`learn`) | 1/2 | 1/(2C) | 0 |
| `ihmm` | w_new | w_k, learned, see below | 0 |
| `oracle` | told new: 1; told k: 0.05 | told k: 0.95 for k, else 0 | 0 |

- **`pooled`**: T is the predictive law of the next regime when the regimes' means are draws from one normal law with unknown mean and covariance (normal-inverse-Wishart, as in the hierarchical prior of Pesaran et al., with plug-in
  regime moments). From the C cloud means m_k, their mean M and the clouds' covariances V_k: Psi = I R^2 / 12 + sum V_k + sum (m_k - M)(m_k - M)' + C / (C + 1) (M - c)(M - c)', c the centre of the box; f = C + 3 degrees of freedom (d +
  2 + C - d + 1); T = Student t_f with location (c + sum m_k) / (C + 1) and scale Psi (C + 2) / ((C + 1) f), cut to the box and normalised there. The prior is ONE pseudo-regime at the centre with the box's own variance; with it T
  starts near U and narrows as regimes arrive. Heavy tails and sum V_k are the inflation. Nothing is tuned. It keeps 1/2 of U, as `ours` does. Its particles are the guided sample for U L_t with weights h_t p_t(q) v_j (a_0 + b T / U).
- **`last`**: the regime closed last is the one BEFORE the present one, because the present one is not stored yet. It is not the one just left, it can return at once (A, B, A), and no rule of our own is needed: this is the fair choice.
- **`ihmm`**: states = clouds; a closed regime has the state whose cloud it replaces, otherwise a new one (two replaced clouds: the nearer one keeps the name and gets the counts of both). n_jk = recorded passages from j to k, a start
  state included; m_k = number of j with n_jk > 0 (one table per passage kind); beta_k = m_k / (sum m + g), beta_new = g / (sum m + g). Given a change out of j the weight of k is proportional to n_jk + a beta_k for k other than j, that
  of a new state to a beta_new, and k = j has 0: the sticky part (kappa of Fox et al., arXiv 0905.2592) is the hazard, which all arms share. j is not known: the weights are averaged over the filter's own probability that the present
  regime is state j (a particle at theta came from cloud k with probability a_k S_k / J at its birth); "none of them" uses n = 0. The concentrations are learned: 20 pairs, a in {1/4, 1, 4, 16, 64}, g in {1/4, 1, 4, 16}, equal prior,
  weighted by **retrospective evidence on the sequence of closed states**: when a regime of state k is closed after one of state j, a pair gets the weight that its rule gives to k out of j with the counts of that moment. j is the hard
  label of the regime closed before; these are not the probabilities served at the birth, which were averaged over the uncertainty about j with the counts of that time. A passage of a state to itself (after a false closure, or made by
  merging two states) counts neither in n nor in m. A merged state is an alias: a regime born from it is one of the surviving state, for the average and for k = j. Why fair: Yiu et al. use this predictive, (n + a beta) / (sum n + a), with a, g and beta sampled per particle under Gamma(1, 1) priors.
  Ours is an HDP-inspired plug-in weighting, not their sampler. With a = g = 1 it relied too much on passages seen once or twice (development), so a goes up to 64; a large learned a does not prove that order teaches nothing. Differences:
  a passage kind has one table here, several there; their state's parameters come from a conjugate Gaussian
  update that goes on over visits, ours from the last visit's cloud; their self-transition is by batches (kappa 0 or infinite).
- **`oracle`**: at the FIRST batch of a true regime, and only there, it is told whether the level is new, and if not, gets the nearest of the clouds that regimes of this level left; if there is none, and in all other batches, it has
  the law of `ours`. h_t is as in the others, so no jump is forced; but the note comes at the true boundary, so it carries the time of the change as well as the level. A
  reference, not a bound.
- One more, **`both`**, a table row without a word: a_0 = b = 1/4, a_k = 1/(2C). It says whether pooling and recognising add up. (Decided: it stays.)

## Streams
Levels spread evenly over the box are the pooled law's worst case: it can then learn nothing. R4 (5 to 30 min in steps of 5) and v5.31's cell C are both like that, so alone they would be an unfair test. Two cells are added.
- **C**, d = 5: v5.31's cell C, generator unchanged (5 levels x 3 visits x 10 batches of 20 rows, simulator with a discrepancy smooth in theta, exact returns). 24 streams, 32100-32123.
- **K**, d = 5, clustered, **the decisive cell** (decided, with sd 0.3): as C, but the levels are normal around a centre (uniform on [0.9, 2.1] in every coordinate) with sd 0.3 per coordinate (a tenth of the range), inside [0.2, 2.8], at least 0.15 apart,
  same check for rival basins. A clustered exact-return test against this one regularised pooled prior: a prior from all regimes is informative here, though it stays wide (five clouds with sd 0.3 give T an sd of about 0.47),
  and it is not the law of K, where a finite set of levels comes back. Telling levels apart is harder than in C. 36 streams, 32140-32175.
- **N**, d = 5, clustered, nothing returns: 15 levels from the law of K, one visit each. The pooled law's home, and the test of harm. 24 streams, 32200-32223.
- **R4**, exploratory: 12 new redraws, 4700-4711, 288 batches of 4 rows, 18 exact returns, one parameter, emulators E (five) and A.
- **Not in here:** a cell of approximate returns. It is needed before any general sentence, but it is a curve (offset of the return), the later study (ii). So every sentence of v5.32 says "exact returns". Searched on 2026-12-26 in
  code, notes, job lists, record heads and file names of the repository and the scratch folder (s31 left out, not opened): 32100-32299 and 4700-4739 have no use as a seed. The launch repeats it.
**R4 is exploratory and never evidence for the paper's final claim.** Its 1,200 rows were used in about fifteen earlier versions (v5.8, v5.15 to v5.23, v5.25, v5.26, v5.28 to v5.30 name R4), the form of the filter and of the jump law
was developed on them, and E was chosen on them. The report says so wherever an R4 number stands.

## Scores
Theta RMSE per stream (squared errors of two repetitions averaged), RET: the first two batches of returns; FIRST: of first visits, without the opening regime; ALL: all batches. Arms are compared by the ratio, paired by stream:
geometric mean, 95 % interval by Student's t on the logarithms, median, streams below 1. Cells are never pooled. BETTER: upper end < 1; WORSE: lower end > 1; else UNDECIDED.
**Probabilities.** After batch t the filter gives P(same) = mass of the births before t, and splits the births at t by a_0 U + b T (new) and a_k S_k (return to k). A cloud's true level is the level of most batches of the regime it came
from.
1. Every arm: change or same. Brier score over all batches, per true change, and a table of the forecast h_t and of P(change) after the batch in ten bins against the observed share.
2. `last`, `ours`, `ihmm`, `oracle`, `both`: quadratic score over fixed categories: same, new, and return to l for every true level l that has been there (clouds of one level added up, 0 for a level without a cloud), per true change. The categories do not
   depend on what came true, so the score is proper. Same table for "return to k", one entry per cloud in the archive and batch, zeros too. `reset` and `pooled` name no regime: they get "does not say", not a zero or the worst score.
3. False return, two forms. By LABEL (arms of 2 only): at a true first visit, after its second batch, particles born since the change from stored regimes hold more than half of ALL mass (not of the mass born since the
   change: a missed change is no false return). By ESTIMATE (all arms, the one that compares them): at a
  true first visit, after its second batch, the estimate is within 5 % of the range in every coordinate of an EARLIER true level. `reset` gives the rate that arises without any memory. At a true return the same counts for a wrong
  earlier level.

## Readings, fixed now
- **W** first: `ours` / `pooled` and `ihmm` / `ours` made with large runs (v5.31's 16,384 stay particles; two repetitions, their squared errors averaged as those of the ordinary ones) must give the same word, else WITHHELD. WITHHELD
  supports nothing: it is not BETTER, and it does not count as "not WORSE". The ratio of the mean RMSE, large / ordinary runs, has no limit; it is printed beside Q1 to Q4 for both arms, with the
  words "ALL is noisy" where on ALL it exceeds 1.10 for one of them (on two streams of K it was 1.07 to 1.26, from single jumps into another basin). R4: particles against the grid within 0.02 min, as in v5.30.
- **Q1, recognising at a return:** `ours` / `pooled` on RET, C and K. **SUPPORTED only if BETTER in both**, and then for the first two batches of exact returns, nothing else. Undecided or worse in K: the text may NOT claim that recognising the regime helps, whatever C and R4 say.
- **Q2, recognising over the whole stream:** the same on ALL. Supported per cell and named with it. If K is not BETTER, the text must say in the same sentence as Q1 that over all batches no gain over the pooled prior
  was shown when levels are clustered.
- **Q3, harm:** `ours` / `pooled` on FIRST in K and on ALL in N. HARM if one of them is WORSE; the text names which: the first two batches of new regimes in K, or all batches in N, where nothing
  returns. Of a WITHHELD one it says "ordinary and large runs disagree: nothing is said about harm".
- **Q4, weights:** `ihmm` / `ours` on ALL. RECOMMENDED: the learned weights, if BETTER in C or K and WORSE in none of C, K, N. If WORSE in one and BETTER in none: we recommend to keep 1/(2C). BETTER in one and WORSE in another: the text says that the
  words are opposite and in which cells, and we keep the simpler law. Else, a WITHHELD cell included: no gain shown, and we recommend the simpler law. It is about all batches, not about returns. If Q1 fails, we recommend the pooled law or `both` for a next study.
- Beside them, no word: `ours` / `reset`, `ours` / `last`, `both` / `pooled`, `both` / `ours`, `oracle` / `ours`, everything on R4.
**These rules say what the result supports, forbids and what we recommend. Which jump law becomes the main method is the owner's decision.** Q1 needs all its parts, so nothing is adjusted; Q2 to Q4 are unadjusted and called so. The paper's
code does not run here: it plays no part in the question.

## Development (one process; synthetic seeds 31010-31015, R4 redraws 1080-1082; one repetition; no reading)
Made again with the final code, after the review. Synthetic: geometric means (range) of paired ratios, 6 streams a cell; R4: grid, 3 redraws x 2 ensembles of E, not independent.
| ratio | C | K | N | R4, E |
|---|---|---|---|---|
| RET, `ours` / `pooled` | 0.29 (0.16-0.55) | **0.60 (0.45-0.99)** | - | 0.74 |
| ALL, `ours` / `pooled` | 0.79 (0.58-0.92) | **0.90 (0.75-1.14)** | **1.18 (1.00-1.51)** | 0.89 |
| FIRST, `ours` / `pooled` | 0.99 (0.76-1.24) | 1.20 (1.01-1.54) | 1.33 (1.18-1.58) | 1.03 |
| RET; ALL, `ours` / `reset` | 0.22; 0.71 | 0.41; 0.78 | -; 0.99 | 0.73; 0.89 |
| RET; ALL, `ours` / `last` | 0.25; 0.76 | 0.49; 0.87 | -; 1.02 | 0.81; 0.92 |
| RET; ALL, `ihmm` / `ours` | 0.91; 0.96 | 0.87; 0.94 | -; 0.97 | 0.88; 0.95 |
| RET; ALL, `oracle` / `ours` | 0.69; 0.98 | 0.75; 1.04 | -; 1.01 | 0.76; 0.92 |
| RET; ALL; FIRST, `both` / `pooled` | 0.30; 0.77; 0.98 | 0.68; 0.93; 1.02 | -; 0.97; 0.93 | 0.70; 0.89; 1.07 |
- **Is `pooled` numerically settled with the new budget?** Eight times as many guided draws, two repetitions, 4 streams each: RET 0.99 (K) and 0.99 (C) of the study's error, ALL 0.97 (K; one stream 0.88, from a transient jump) and 1.00
  (C), FIRST 1.02 and 0.99. Also trying the places of the stored clouds, weighted exactly for the pooled law, gave 1.00 and 1.00 on RET, 0.99 and 0.99 on ALL. All below the limit of 5 % set before, so the plain proposal stays.
- **At returns the answer looks clear in C, probable in K. Over all batches it is open in K, and where nothing returns it goes against us:** the pooled prior beats `ours` in all 6 streams of N, by its first visits. Recognising is worth
  something only where regimes come back.
- `both` looks like pooling at first visits and like recognising at returns, but in K one stream was much worse (2.75 times `ours` on RET).
- **`ihmm`: a small gain in all four.** Before the review, with a = g = 1 fixed, its evidence was 9 to 18 nats below `ours` (R4 E, C, N; 4 in K) and first visits on R4 were 6 % worse; the learned concentrations
  were added after seeing redraw 1080 and part of 1081 of R4 and before any synthetic stream; `both` after the first two streams of C and K. After that nothing was tuned. The fixed pair is not run in the study. The order of the visits is
  random here, except that no level follows itself and that the visits are three each.
- False returns in N: by label 11 % (`ours`), 12 % (`ihmm`), 4 % (`last`); by estimate 6, 6 and 1 %, 0 with `reset` and `pooled`. In C and K none. Brier score of change or same, per true change: `ours` 0.20 (C), 0.30 (K),
  `pooled` 0.17, 0.29, `ihmm` 0.13, 0.22. Which regime, per true change: `ours` 0.42 (C), 0.75 (K), `ihmm` 0.28, 0.58, `last` 1.44, 1.43.
- **ALL is noisy with one run:** a transient false change into another basin can carry a stream. Before the review, on two streams each of C and K with 16,384 particles `ours` / `pooled` on RET was 0.68, 0.31 and 0.61, 1.04, but `ihmm` on K 31012 went
  from 0.090 to 0.193 on ALL. The ranking of `ihmm` and `ours` is therefore not settled by these numbers.
- `oracle` had two earlier forms (all weight on one cloud; only a cloud within 5 %), both worse in some streams because a stored cloud can sit in a wrong basin. The numbers above are the final form's.

## Power
Half widths as factors, from the SDs of the logarithms over six streams (one repetition; they can be off by two). Q1: C 1.25 (SD 0.53), K 1.10 (0.29, 36 streams): with twice the SD on K 1.21, and 0.60 would still be BETTER; for a true
ratio of 0.87 the probability of BETTER is about 0.8. Q2: C 1.08, K 1.06 (0.16): 0.90 would be BETTER with probability above 0.9, with twice the SD about 0.5. Q3: FIRST in K 1.06 (0.17), ALL in N 1.07 (0.15). Q4: 1.02 (C), 1.02 (K),
1.01 (N); the disagreement of large and ordinary runs says that these three are too optimistic.

## Expected, so that nobody reads it as a surprise
- Q1 SUPPORTED: about 0.3 on C and 0.6 on K. Q2: BETTER on C, on K likely but small. Q3: WORSE, the pooled prior is better at really new regimes and where nothing returns, by 15 to 40 %. The sentence that would then be allowed:
  "recognising the regime helps when it returns exactly, and costs something against a pooled prior when it does not".
- Q4: a gain of 3 to 6 % for the learned weights, perhaps RECOMMENDED, perhaps WITHHELD. Too small to be a message of the paper.
- `last` and `reset` clearly worse than `ours` at returns. On R4 `pooled` about equal to `reset`: evenly spread levels teach it nothing.

## What may not be said
Not "recognition is new": it is known, only its value for calibrating a wrong simulator is asked. Nothing about approximate returns, responses, other numbers of rows or parameters, real plants, or the best possible pooled prior (this
one is one normal law; a mixture would be regimes again). Not that `ihmm` is the published method: it is an HDP-inspired plug-in weighting inside our filter. Not "calibrated" from a Brier score alone. No R4 number as evidence.

## Sources read, and not read
Read on the web, by extracted text: Yiu et al. 2026 (predictive, Gamma(1, 1) priors, batchwise kappa; no formula for the mass of a new state is written there, ours is the standard HDP one); Fox et al., arXiv 0905.2592 (kappa, rho =
kappa / (a + kappa); the counts' predictive is in a supplement that we did not see); Heald et al. 2021 (PMC8809113: sticky prior, g fixed at 0.1; the weights of the online rule are in a supplement that we did not see); Pesaran et al.
(working paper IZA 1196: regime coefficients normal around a common mean, normal and Wishart hyperpriors). NOT read here: Rodriguez 2010, Bousquet and Warmuth 2002, Koolen 2012; they are cited from the literature check. "One table per
passage kind" is our choice.

## Run
Timed on development streams beside six other jobs: a stream of C, K or N (7 laws x 2 repetitions, two large runs of `pooled`, `ours`, `ihmm`) 400 s on K, an N about a fifth more; a redraw of R4 (7 laws, particles and grid) 193 s under an
ensemble of E, about 70 s under A. 84 streams and 72 jobs on R4: about 50,000 processor seconds, **about 2.5 h on six workers**, 3.5 h at the outside. The paper's code is not run. Cut first, if need be: `both`. Never: K, N, `pooled`,
the large runs. Launcher: figs/recall/logs/s32_v532_run.sh. Checks (test_v532.py; planted faults: faults_v532.py): `reset` and `ours` equal v5.30's and v5.31's arms number for number; the weights of every law sum to 1; T
integrates to 1 on the box; particles against the grid with one parameter for every law; no arm but `oracle` can read a level; no test builds a study stream. Manifest, key, resuming and refusal of changed code as in v5.30.
**Decided on 2026-12-26 before the code:** K with sd 0.3 is the decisive cell; `both` stays, without a word; no rival on R4; W without a limit, its ratio beside Q1 to Q4.
**After the review, 2026-12-26, before any stream of the study:** the same number of tried places for every arm; merged states are aliases; a passage of a state to itself is not counted; two large repetitions; the score of which regime
has fixed categories, and the table of returns has every cloud, zeros too; the evidence for the concentrations is called retrospective; the wording of K, `ihmm`, `oracle` and of the answers to Q1, Q3 and Q4 is narrower. No tuning.
