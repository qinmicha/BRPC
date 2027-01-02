# Consultations of the external reviewer (GPT 6.3 Astra, reasoning effort max, read-only)

Every question put to the reviewer and its answer, verbatim, newest last. Command:
`codex exec -s read-only -m gpt-6.3-astra -c model_reasoning_effort=max -C <repo> -o <answer> - < <prompt>`.
What was done with each answer follows it under **Action**.

## 1. v5.2 design review (2026-12-20)

### Question

````
You are reviewing an experiment design, read only. Read docs/notes/v52_spec.md, then docs/notes/recall_versions.md from "## v4.5" on, calib/recall/borrow_rules.py and _borrow_query in calib/recall/quick_theta_screen.py (and calib/recall/dim_borrow.py as needed). Do not edit files. Decide, concretely and briefly:
1. Are the formulas sound (projected mixture pmix incl. the N_s/(2 s_s^2) scaling and the alpha weighting; soft gate sgate incl. lambda <= 0.55; H1's equivalence claim incl. tempering, moves and fixed share)?
2. Is the choice rule / success criterion fair and not gameable; anything that would bias it (winner's curse, 3 seeds, common random numbers, dropped queries, freezing at m)?
3. Metrics: false recall, NTR, seed-level inference: errors?
4. Any one change you would make before running (no new method families; the owner asked to stop adding methods). Give at most 6 required changes, each with the exact replacement text, and say which are optional.
````

### Answer

**Verdict — proceed after tightening the evaluation protocol.** The proposed methods are reasonable. The biggest risk is declaring negative transfer solved through averaging, selection noise, or inconsistent denominators.

##### 1. Formulas

- **pmix — sound as a loss-based update.** \(N_sL_j\) restores the batch SSE, so the scaling matches the fuser. Apply \(\alpha_s\) exactly once. Evaluating the simulator at the predictive mean theta is intentionally different from averaging simulator outputs. This is a plug-in score, not predictive evidence. Retrieval uses the same observations subsequently scored, so the diagnostic is in-sample with respect to selection.
- **sgate — sound.** The exact maximum is \(0.5504527\). The stated 0.55 is rounded. Consequently, `lam > 0.5` measures relatively strong agreement with history under this particular gate. The different exponents for gating and within-history weighting are coherent design choices.
- **H1 — essentially correct, with an important correction.** The original prior already contains 2% uniform mass. Thus `mix:log:0` corresponds to **`wflat:0.51`**, absent from the proposed grid. Identical tempered likelihood potentials and common Markov transitions preserve the equivalence exactly in ideal filtering. Finite-particle resampling introduces approximation error. Fixed share and `logpt` generally break the equivalence.

##### 2. Experimental fairness

The validation/fresh split is appropriate. The regret subtraction is constant across rules, so it produces exactly the same ranking as normalized MAE. Equal family weighting is defensible.

Three weaknesses matter:

- The validation winner is optimistically selected. Fresh evaluation addresses this only if exactly one challenger and one fixed comparator are frozen.
- Averaging allows improvements in easy settings to conceal serious negative transfer elsewhere. The revisit criterion is also undefined when original has no gain. This already occurred on 20-row replay in v4.5 (0.508 versus 0.466).
- Both existing screens skip segments without eligible history ([1-D](calib/recall/quick_theta_screen.py#L1251), [PlantSim](calib/recall/dim_screen.py#L1013)). This matters especially for first-visit reporting.

Common random numbers are appropriate. Freezing retrieval at \(m\) is fair across rules provided the filters continue from their actual states at \(m\).

##### 3. Required changes — exact replacement text

**1. H1 and fixed grid**

> Conditional on the selected history law H, rec = 0.98 H + 0.02 U. With common transition kernels and identical possibly tempered likelihood potentials, unshared whole-batch log-score mixing is equivalent under exact filtering to wflat:W with W = 1 − 0.98 lambda_0. At lambda_0 = 0.5, W = 0.51. Include 0.51 in the fixed grid. The identity does not generally extend to fixed share or logpt.

**2. pmix update**

> log u_j = −C alpha_s N_s L_j / (2 s_s²). For alpha_s = 0 both log utilities are zero. Accumulate log odds directly and apply the logistic transform for reporting and estimation.

The existing [`lambda_update`](calib/recall/borrow_rules.py#L153) makes rounded endpoints absorbing, a real concern with large batch scores.

**3. Query population and implementation**

> Evaluate every rule on identical queries, including non-firing queries with their exact local estimate. Report history-eligible results and all-segment MAE separately, using local fallback when no history exists. Preserve query-level common random numbers. Include the flat weight and actual history indices in prior-cache keys. After m continue particles, weights, adaptive log odds and RNG state from m.

The current memoization keys omit the flat weight in [both](calib/recall/quick_theta_screen.py#L1056) [screens](calib/recall/dim_borrow.py#L288).

**4. Choice and success — my highest-priority change**

> On validation seeds 1020–1022 select one fixed W and one adaptive challenger by the stated score. Eligible challengers are the two shared mixes, pmix and sgate:8. Resolve ties by listed order. Freeze both choices before evaluating seeds 1030–1032. Only the frozen challenger may claim success. Require (a) early first-visit MAE ≤ 1.02 times flat in each setting, (b) in each recurring setting, MAE_flat − MAE_rule ≥ (2/3) max(0, MAE_flat − MAE_original) on early revisits, and (c) a strictly smaller aggregate score than the frozen W. Report each condition separately.

I deliberately recommend stricter, setting-wise safeguards here.

**5. False recall and NTR**

> Define false recall as P(fired | nosim) on history-eligible queries. Report first-visit firing separately. Report prior history mass and posterior expert weight separately. NTRδ = mean 1{err_rule − err_flat > δ} over all eligible queries, including ties and non-firings. Report δ = 0 and 0.02 in each screen’s stated theta units, plus mean max(Delta, 0).

The proposed `lam` conflates different quantities. PlantSim errors are in minutes. First visits can have truly similar history.

**6. Inference**

> Pool phases within seed. Compute paired differences per seed before summarizing across seeds. Report individual differences, descriptive t intervals and two-sided sign-flip p-values under sign symmetry. With three nonzero pairs the minimum p is 0.25. Fixed plant1 results are descriptive only. Replay inference concerns randomized orders of the same observations. All fresh-seed conclusions are screening evidence.

##### Optional

- Increase fresh seeds to at least 10 if affordable. Three cannot establish convincing superiority.
- Replace `oracle-cand`’s “bound for which” with “truth-informed candidate benchmark, without a guaranteed error bound.”
- Report pmix sign agreement only on fired queries, with ties counted separately.

**No additional method families are needed.** I would prioritize change 4 over expanding the experiment further. No files were edited.
**Action.** All 6 required changes adopted in docs/notes/v52_spec.md before any run; the optional >= 10 fresh seeds not adopted (owner: 3 seeds).

## 2. v5.2 code review (2026-12-20)

### Question

````
Code review, read only (do not edit files; do not open results in figs/recall/s02/v5.2 and do not print any result of seeds 1020-1022 or 1030-1032). Review the v5.2 change on branch recall-v5.2 against tag recall-v5.1 (git diff recall-v5.1..HEAD -- calib figs/recall/logs docs/notes). Binding specification: docs/notes/v52_spec.md. Files: calib/recall/borrow_rules.py, borrow_v52.py, quick_theta_screen.py, dim_borrow.py, dim_screen.py and their tests, the job launchers. Look for: formula errors, truth or future-data leakage into non-oracle rules, index and cache-key errors, unequal random numbers between rules, errors in the continuation after n = 6, errors in forecast error / no-history handling, changed behaviour of old runs, and anything that would make the comparison between rules unfair. Verify each suspicion by reading the code paths fully. Report only findings you are confident in, ranked by severity, with file:line, the concrete failure and the fix. If there are none, say so.
````

### Answer

1. **Medium — `calib/recall/borrow_v52.py:256`, `quick_theta_screen.py:1201`, `dim_borrow.py:594` — `mix:log:0` can become permanently saturated.** Both screens use `lambda_path`, which makes a rounded weight of 1 absorbing. I reproduced this with synthetic seed 902, two particles, and `--kappa 0`. At \(n=17\), the reported weight was 1 despite accumulated log odds implying approximately \(1.6\times10^{-17}\). This introduces numerical error beyond particle approximation. Use `logit_path` for unshared mixing in v5.2, including continuation, while preserving legacy runs.

2. **Medium — `figs/recall/logs/s02_v52.jobs:2`, `s02_v44_run.sh:40–44` — Failed 1-D jobs can be reported as complete.** The reused launcher logs the Python failure, removes the partial JSON, and returns success through its final `echo`. Consequently, `tools/mac/job.sh:415–417` can mark an incomplete experiment done and disable automatic resumption. Add a v5.2 completion check for every expected condition–seed JSON and return nonzero if any are missing.

3. **Medium — `calib/recall/borrow_v52.py:377–395` — The displayed negative-transfer and false-recall rates use the wrong population.** Both `NTR_0` and `fired nosim` exclude every query after \(n=3\), whereas the specification defines these rates over history-eligible queries. Use the complete eligible population for these columns, retaining the early subset for explicitly early metrics.

4. **Low — `calib/recall/dim_screen.py:103–104`, `dim_borrow.py:730` — The documented PlantSim summary rejects valid v5.2 records.** `dim_borrow_summarize.py:56–57` requires `"v4.5 borrow"`. I verified that an otherwise matching v5.2 record fails this check, causing the summary to mark the stream incomplete and suppress replay intervals. Dispatch version validation according to the requested rules, or document a v5.2-compatible summary command.

5. **Low — `calib/recall/borrow_v52.py:379–399`, `quick_theta_screen.py:1685` — Oracle-gated runs are incompletely labelled.** `--v44 --borrow v52 --kappa alpha-oracle` is accepted. Changing the truth changes even the flat estimate, yet the new table marks only the two explicit oracle rules. Propagate `config.oracle_gate` to the table header and every affected row, or reject this combination for v5.2. The supplied job lists do not use this gate.
**Action.** All 5 findings fixed (commit 32fa4ed), re-reviewed internally.

## 3. diagnosis of the two open v5.2 problems (2026-12-20)

### Question

````
You are asked for a diagnosis and concrete next steps on two open problems of the BRPC recall v5.2 round. Read-only: change no file, start no long run (short python reads of the JSONs with .venv/Scripts/python are fine). Check the claims below against the code and the raw data instead of trusting them, and say where they are wrong.

Read first: docs/notes/v52_spec.md (rules, metrics, success conditions); docs/notes/recall_versions.md (last two sections: second review of v4.5, v5.2 results); figs/recall/s02/v5.2/fresh/tables.md and choice/tables.md; code calib/recall/borrow_rules.py, borrow_v52.py, dim_borrow.py, dim_screen.py, summarize_v52.py. Raw JSONs: figs/recall/s02/v5.2/borrow (1-D), real (PlantSim), real_M8192 (8192 query particles); seeds 1020-1022 validation, 1030-1032 fresh (now used).

Context: a changing calibration parameter theta, filter restarted at each segment; recall builds the prior of the new segment from smoothed theta laws of matched past segments plus a flat component. "flat" never borrows. Early = first 3 batches.

Problem 1. No adaptive trust rule beats the best fixed flat weight. Score (smaller better, fresh): wflat:0.1 0.7820, sgate:8 (soft gate with local as a candidate) 0.7876, wflat:0.25 0.7888, original 0.7953, pmix:4 0.7970, oracle-switch 0.7102. sgate:8 removes the first-visit loss (12/12 settings within 1.02 x flat) but costs about 0.01 at 1-D revisits on every seed; its lambda is capped at 0.5505 (beta 1, eps 0.45). pmix moves lambda to about 1 on PlantSim and equals original there. mix:log:0 is equivalent to wflat:0.51.
Problem 2. plant1-replay at 20 rows per batch: at revisits every borrowing rule is worse than flat (flat 0.467, original 0.509, sgate:8 0.489 min). Our reading from validation seeds: nearly all of the excess is one level, theta* = 5 min (flat 0.382, recall 0.675), where theta is weakly identified and the history's entrance batch is an outlier (smoothed mean about 1.25 min too low); the other levels are about level with flat. Replay seeds only reorder the same rows.

Constraints from the owner: stop inventing new methods, focus on negative transfer and credibility; an adaptive rule must beat the best tuned fixed weight to be worth keeping; 3 seeds per round, seed is the unit of inference.

Answer:
A. Problem 1: why does adaptivity not pay? Separate (i) a limit of the information in n <= 3 batches, (ii) a design fault of these rules (cap, calibration, what lambda is computed from), (iii) a property of the score or settings. How much of the gap to oracle-switch is reachable at all (the oracle uses the realised error of each query)? Give numbers computed from the raw data where you can.
B. Problem 2: is our diagnosis right? Is it the history law being overconfident, emulator bias, the matching, or something else? Is it a real failure or an effect of one batch of one data set, and what would tell them apart?
C. Is condition (b) at 20 rows a sensible test, given that original itself has no gain there? Do not recommend loosening a criterion after the fact as a way to claim success.
D. Next steps, ranked, at most 4, each with: what exactly to run or change, the expected outcome under each explanation, the decision it settles, the rough cost. State whether adaptivity should be dropped in favour of a fixed weight, and which weight, with the evidence.
E. What may be claimed now in a paper, and what may not.
Be concrete and brief (about 900 words), and mark what you computed versus what you infer.
````

### Answer

**Recommendation: drop adaptive trust as the main method and retain `wflat:0.1` as the score-selected baseline.** Keep `wflat:0.25` as the more conservative sensitivity comparison. Neither solves both problems.

I checked the [specification](docs/notes/v52_spec.md), implementation, tables and raw JSONs. I also independently reconstructed the PlantSim likelihood and smoothed entrance law by numerical quadrature using the stored emulator and physical rows. All calculations were read-only.

##### A. Why adaptivity does not pay

**Computed.** I reproduced the reported scores. The fresh `sgate:8` minus `wflat:0.1` score differences by seed are −0.0042, +0.0161 and +0.0060. The descriptive paired 95% interval is [−0.0193, +0.0313], sign-flip \(p=0.50\). There is no demonstrated adaptive advantage, and insufficient evidence to establish general inferiority.

**(i) Information limitation.** The reported pmix diagnostic measures the wrong target for deciding whether borrowing helped. `de` compares **pre-assimilation** estimates, whereas the score uses post-assimilation errors.

I recomputed Spearman correlations on fired early queries, averaging within-seed correlations.

| Setting | dL vs pre-update error difference | dL vs actual post-update difference |
|---|---:|---:|
| H, full batches | 0.94 | 0.18 |
| H, partial batches | 0.76 | 0.47 |
| P | 0.79 | 0.36 |
| Replay 4 | 0.71 | 0.18 |
| Replay 20 | 0.78 | 0.04 |

The signal exists, but predicting which updated estimate wins is substantially harder. At H/P revisits, original already wins approximately 71%/74% of fired queries.

**(ii) Rule design.** [borrow_rules.py](calib/recall/borrow_rules.py) confirms the gate cap. More importantly, fresh H/P revisit history masses average 0.532/0.533, with SD approximately 0.014. At H, the means when original helps versus hurts are 0.5323 versus 0.5331. The gate provides almost constant dilution, with virtually no discrimination. It also changes candidate selection, so the cap alone cannot explain everything. Its H/P revisit penalties against W=0.1 are 0.0096/0.0116.

Pmix compares projected point predictions, initially including the flat prior's midpoint of 15.5 minutes. At the five-minute replay revisit, its first `pmix:4` log odds exceed **2,500** on every fresh seed. Subsequent batches barely matter. Retrieval itself uses the current prefix before refiltering it, further limiting the interpretation as independent predictive evidence.

Two corrections:

- Pmix does **not** equal original everywhere on PlantSim. Four-row plant1 has mean fired λ=0.778 and MAE 0.5730 versus 0.5705.
- `mix:log:0` equals W=0.51 under exact filtering conditional on the selected history and common potentials. Finite-particle estimates differ by over 0.02 minutes on 22% of fired early four-row replay queries.

**(iii) Score composition.** Sgate loses 0.0234 in the 1-D family and gains 0.0122 in PlantSim. The two stairs settings alone contribute +0.0141 to its overall deficit of +0.0056. Excluding stairs descriptively reverses the ranking, 0.8153 versus 0.8246. Smooth drift rewards strong borrowing despite being labelled first visits. The specified score remains binding.

**Oracle headroom.** The W-to-switch gap is 0.07184, of which 57% occurs at batch one. Choosing original or flat separately per setting using validation results gives fresh 0.7741, recovering 11% of that gap. Even hindsight selection by setting × visit × n gives 0.7611, recovering 29%. These are diagnostic comparisons. The remaining fraction's attainability is unknown. Oracle-switch observes realised errors and bounds only binary endpoint selection.

##### B. What actually fails at 20 rows

**Computed from JSONs.**

| Early revisit MAE, minutes | Flat | Original | Sgate |
|---|---:|---:|---:|
| Validation, 5 min | 0.382 | 0.675 | 0.573 |
| Fresh, 5 min | 0.389 | 0.685 | 0.556 |
| Fresh, other five levels | 0.483 | 0.474 | 0.475 |

The five-minute level explains **117% of original's net excess**. Other levels offset some damage. Its original match is exclusively correct on all nine fresh queries. Oracle-cand gives 0.5099 overall against original's 0.5094. Increasing query particles to 8192 leaves validation excess at +0.0418 minutes, although history particles remain 1024.

**Independent quadrature diagnostic.** Reconstructing [dim_screen.py](calib/recall/dim_screen.py)'s transition and likelihood gives:

- First historical batch's flat posterior mean 2.557 minutes.
- Smoothed entrance mean 3.739, SD 0.556, central 95% interval [2.49, 4.69]. Approximately 99.6% of its mass lies below truth.
- Five-minute revisit excess +0.295. Masking only the first historical likelihood reduces it to +0.060. Recentring the same law at truth while preserving spread gives −0.094, an oracle diagnostic.
- Rotating the six historical batches produces excesses ranging from −0.068 to +0.295.

**Inference.** The dominant mechanism is a badly centred, concentrated entrance law under weak identification. Emulator mismatch contributes. The SSE-minimising θ over all 200 five-minute rows is approximately 4.46. One missed interval cannot establish systematic overconfidence.

The failure is genuine for this split but highly entrance-sensitive. Replay changes chunk order, available alternatives and particle randomness. It never redraws the historical batches. Four-row replay actually improves at five minutes, 0.662→0.584, and changes history availability as well as batch size.

##### C. Is condition (b) sensible?

Yes, as a **no-harm stress test**. When original has negative gain, the required gain is zero. It cannot measure gain retention there. Sgate misses by 0.0216 minutes. Keep the failure recorded. Incidentally, `mix:logpt:0.1` is marginally better than sgate there, 0.48848 versus 0.48869. Every genuine non-oracle borrower still loses to flat in the main fresh screen.

##### D. Ranked next steps

1. **Reblock history and revisit separately.** Three paired seeds each, preserving disjoint 120/80 rows per level. Hold revisit fixed while reshuffling history, then reverse. Entrance-driven damage should vary mainly with history. Persistent losses implicate shared bias or the borrowing design. About 3–5 CPU minutes.

2. **Audit calibration on existing levels.** Log entrance mean, SD, truth percentile, likelihood profile and local simulator sensitivity. Repeat with emulator-generated responses at truth plus controlled noise. Disappearing bias implicates emulator mismatch. Persistent undercoverage implicates the likelihood or smoother. Minutes for quadrature.

3. **Obtain independent PlantSim rows.** Three independent datasets, same frozen comparisons and original criteria. Recurring five-minute damage supports a structural failure. Variable or disappearing damage supports split sensitivity. Approximately five CPU minutes for the PlantSim screens, plus data generation.

W=0.1 wins both rounds. W=0.25 meets (a) 12/12 in both, costs 0.0068 fresh score, and still fails (b). Prefer it prospectively if first-visit protection takes priority.

##### E. Paper claims

Claim early synthetic revisit gains, reduced aggregate first-visit damage, the conditional mixing identity, and a documented negative-transfer counterexample despite correct retrieval.

Do not claim adaptive superiority, elimination of negative transfer, established posterior calibration, independent real-data replication, or full BRPC forecast improvement. Three seeds permit minimum two-sided sign-flip \(p=0.25\). Both rounds are now consumed screening evidence.
**Action.** Key numbers re-computed (match). Steps 1-2 run as v5.3 (docs/notes/v53_spec.md); step 3 needs new PlantSim output.

## 4. v5.3 code review (2026-12-20)

### Question

````
Code review, read-only. Change no file; start no long run (one or two short dim_screen runs on seed 999 and a split id of at least 910 into your own temp space are fine if the sandbox allows). Do NOT open figs/recall/s03/v5.3: evaluation runs are being written there and the verdict must not be seen before the review ends.

Review the v5.3 change of BRPC recall: `git diff 942ba24..HEAD`. Specification with amendments: docs/notes/v53_spec.md. Code: calib/recall/dim_real.py (row redraws, emulator responses), dim_screen.py (flags), dim_borrow.py (calibration record), summarize_v53.py (fixed readings), test_v53.py, launcher figs/recall/logs/s03_v53_run.sh. Background: your earlier diagnosis suggested reblocking history and revisit separately and auditing calibration.

Find errors that would make a conclusion wrong: wrong rows permuted or reused, theta* or level misaligned, emu noise or units wrong, estimates or random draws changed against v5.2, wrong particles / weights / time index in the calibration numbers, wrong weighted quantile or PIT, wrong grouping by seed and split, wrong sign or branch in the readings, missing runs hidden. Also judge the design itself: does each fixed reading (Q1 structural and source, Q2, Q3, Q4) mean what it says, what confounds it (emu noise sd 0.10 against the real residual sd per level; overlapping redraws of one data set; unequal 120/80 rows), and how should results be worded so nothing is overclaimed?
Output: findings ranked by severity with file:line and a concrete failure scenario; for each, whether it changes the data produced or only the summary. Say plainly if there is none that blocks. At most 700 words.
````

### Answer

**No blocker for the evaluation runs.** I found two reproducible summary defects and one validation gap. None changes the generated estimates or calibration records. The causal interpretations of Q2 and Q3 need qualification.

###### Findings, ranked by severity

1. **High — Q2/Q3 overstate causal identification. Interpretation only.** `calib/recall/summarize_v53.py:210–220,289–296`, `dim_screen.py:699–702,755–764`.

   A4 simultaneously removes systematic emulator error and replaces the residual distribution with independent Gaussian noise. Its SD is 0.10 against real residual SDs of 0.123, 0.193, 0.039, 0.025, 0.023 and 0.024. Even at 5 min, the variance decreases by 34%. I independently measured a correlation of −0.49 between the real residual and R there.

   Moreover, the fuser estimates batch variance subject to a floor and assumes particle motion and jumps despite constant within-segment truth. A4 has an exact observation simulator, but the complete inference model remains approximate. Disappearing excess or improved coverage cannot uniquely establish emulator mismatch as the cause.

2. **Medium — floating-point comparisons can select the wrong fixed reading. Summary only.** `calib/recall/summarize_v53.py:166–171,199–206,217–220`.

   I reproduced A4 entrance coverage of exactly 135/150, with seed totals 41, 46 and 48. Nested averaging produced `0.8999999999999999`. With A3 coverage 0.80, Q3 returns “undecided” despite meeting the 0.90 threshold. The table prints 0.9000.

   Likewise, repeated seed values E0 = 0.30, A1 = 0.10, A2 = 0.20 return “both / undecided” instead of “history driven.” Use a small numerical tolerance at inclusive decision boundaries and test through aggregation.

3. **Medium — incomplete entrance records can inflate coverage silently. Summary only.** `calib/recall/summarize_v53.py:102–110,134–142,166–171`.

   Entrance arrays escape the finiteness checks applied to posterior arrays. I replaced one uncovered entrance with JSON `null`. Coverage rose from 0.80 to 1.00 while the reported count remained five. Validate entrance arrays, binary coverage and expected query/entrance counts before aggregation.

4. **Low — resumed runs can mix settings. Summary/input validation only.** `figs/recall/logs/s03_v53_run.sh:55–60`, `calib/recall/summarize_v53.py:81–90`.

   Any nonempty JSON is skipped. A synthetic record with altered transition parameters `q=1`, `h=0.98` and `n_eval=8` passed validation. A stale run could contaminate an arm. Entirely missing JSONs are correctly rejected.

###### How to report the fixed readings

- **Q1 structural** (`summarize_v53.py:191–196`). Report persistence of positive *mean* excess across these seed-specific redraws. A negative overall mean can conceal persistent harm at 5 min. Three seeds, overlapping redraws of one dataset and minimum sign-flip p of 0.25 support descriptive screening.
- **Q1 source** (`dim_real.py:257–258`, `summarize_v53.py:199–206`). Say which reblocking reduces excess more. History changes 120 rows and potentially every competing candidate. Revisit changes 80 rows, including which 60 enter early scoring. A3 additionally reallocates rows between chunks. These comparisons cannot isolate an exclusive cause. The source criterion was informed by the development example.
- **Q2/Q3.** Report whether excess and undercoverage persist under synthetic responses. Distinguish bias from excessive concentration. Mean PIT near 0.5 alone cannot establish calibration. Excluding 30 min is appropriate.
- **Q4** (`summarize_v53.py:223–233`). The five conditions, gain signs and tie preference are correct. Report a screening preference by condition count. Neither superiority nor reversal of v5.2 follows.

**Verification.** Row assignments, noise indexing, units, weighted quantiles, PIT, posterior timing and seed grouping checked out. Two short in-memory BRPC runs on seed 999, split 910 matched v5.2 across 896 captured particle draws/moves and all non-timing, non-calibration outputs. No files changed. Evaluation outputs remained unopened.
**Action.** No blocker; 3 summary fixes and the wording made as spec amendments 10-11 before any result was read.

## 5. next step: discrepancy term or alternatives (2026-12-21)

### Question

````
Advice, read-only: change no file; short python reads of existing JSONs with .venv/Scripts/python and small quadrature checks are fine; no long runs.

Context: BRPC recall work. Read docs/notes/recall_versions.md (last three sections: second review of v4.5, v5.2, v5.3), docs/notes/v53_spec.md, figs/recall/s03/v5.3/tables.md (summary.json beside it, raw JSONs in figs/recall/s03/v5.3/A*.json), and the code of the theta filter in the PlantSim screen: calib/recall/dim_screen.py (ThetaPF, s2_value, MeanCurves), calib/recall/dim_real.py (PlantSim emulator, sigma 0.10 floor), calib/recall/dim_borrow.py, borrow_rules.py. Also look at how the full BRPC method (not the screen) treats model discrepancy, e.g. calib/ (run_plantSim_v3_std.py, the BRPC fuser / restart code, any GP discrepancy or "delta" term), so the advice fits the actual method.

Finding to act on (v5.3, PlantSim, redraws of one physical data set, 3 seeds x 10 splits): 95 % intervals of the theta posterior cover the truth 0.78 (recall original), 0.85 (flat), entrance laws 0.87 at theta* < 30 min, with real responses; with emulator-generated responses (y = y_sim(x, theta*) + N(0, 0.10^2)) coverage is 0.97 for all. With real responses the entrance means are biased low by 0.14-0.70 min at 5-25 min; the residual y_s - y_sim(x, theta*) has mean +0.011 ... +0.040 and sd 0.023-0.193 by level; correlation -0.49 between residual and R at 5 min. The fuser's likelihood uses s2 = max(0.10^2, min SSE / N), no discrepancy. Theta moves between batches by a random-walk/jump kernel. Recall borrows smoothed laws of past segments with a fixed flat weight (now preferring 0.25).

Owner's goals: negative transfer and credibility, no proliferation of methods; 3 seeds per round; any method change needs his approval.

Questions:
1. Is a discrepancy term in the theta filter the right next step to fix the coverage? Compare concretely with alternatives: (a) a constant / x-linear bias term delta(x) estimated jointly or per segment (identifiability with theta!), (b) a GP discrepancy as in KOH / BRPC, (c) inflating the likelihood variance (estimated s2 without the floor, a tempered / power likelihood, or a sandwich-type correction), (d) recalibrating the emulator offline on held-out simulator rows, (e) anything better. For each: what it fixes (bias vs over-concentration), what it risks (confounding with theta, loss of the revisit gain, more tuning), cost, and whether it is a "new method" or a correction within BRPC.
2. Using the existing JSONs: how much of the undercoverage is bias vs too-narrow spread (e.g. the PIT distribution, |bias|/sd)? Would variance inflation alone reach 0.95, and at what cost in MAE? Compute what you can and mark computed vs inferred.
3. Does the emulator mismatch also explain the first-visit loss and the 20-row revisit loss, i.e. would fixing it reduce negative transfer, or are these separate problems?
4. Recommend ONE next experiment (3 seeds, existing PlantSim rows plus the synthetic-response control), with fixed readings stated before running, its cost, and what result would make you drop the idea. Also say what new PlantSim output (how many rows, which levels, which design) would make an independent check worth it.
Be concrete, at most about 900 words.
````

### Answer

**Recommendation: test an offline emulator correction before introducing discrepancy into the θ filter.** The evidence suggests systematic bias accounts for most of the coverage deficit, with a separate uncertainty problem at 10 minutes. Neither fully explains negative transfer.

##### 1. Which correction fits BRPC?

The distinction in the implementation matters. `run_plantSim_v3_std.py` sets `use_discrepancy=False` and `bocpd_use_discrepancy=True`. The hybrid restart code uses discrepancy for predictive scoring and updates it after the PF step. Likewise, `theta_fuse_pf.py` carries borrowed discrepancy for forecasting while weighting θ without it. The screen’s `MeanCurves` GP serves retrieval.

Putting an estimated discrepancy into θ weights would therefore change the method.

| Option | Benefit | Risk, cost and status |
|---|---|---|
| Constant or linear \(\delta(x)\) | Can remove systematic response bias and explain the R association. | A segment intercept can absorb θ almost completely where the response is flat in x. Five slopes are ambitious with four rows. Cheap with Gaussian marginalization, but requires shrinkage and changes the PF method. |
| KOH-style GP | Models nonlinear residual structure and propagates its uncertainty. | Stronger confounding, kernel and prior sensitivity, potentially much weaker revisit information. Dense GP costs \(O(N^3)\) per fit. A substantial new weighting method. |
| Variance or power likelihood | Reduces concentration. \(L^\alpha\) corresponds to \(s^2/\alpha\). | Leaves the likelihood optimum biased and gives a wrong historical prior more influence. Cheap, compatible with existing tempering machinery. Removing the floor actually **sharpens** most batches. |
| Sandwich correction | Adjusts uncertainty for misspecified or heterogeneous errors. | Targets uncertainty around the fitted projection, which can differ from physical θ. Unstable with few batches. Moderate cost, an interval correction if kept outside filtering. |
| Offline emulator recalibration | Can correct bias while retaining BRPC’s separation of θ and discrepancy. | Limited simulator validation data and possible extrapolation. Cheap for a frozen intercept or ridge regression. An emulator correction within BRPC. |

One particularly useful diagnostic is the local projection bias \(b_\theta\approx g^\top r/(g^\top g)\), with \(g=\partial y_{\rm sim}/\partial\theta\). It explains why response residual means alone are insufficient. The saved table actually gives **−0.026 at 10 minutes**, despite the low θ estimates. An orthogonal GP would also leave the component parallel to \(g\) unresolved.

##### 2. How much is bias?

**Computed from the raw A3 JSONs**, using v5.3’s split-then-seed averaging, all eligible queries with \(\theta^*<30\).

| Law | Coverage | Mean PIT | Bias (min) | Coverage after recentering | Width multiplier for 95% |
|---|---:|---:|---:|---:|---:|
| Entrance | .873 | .822 | −.397 | .920 | 1.24 |
| Flat | .848 | .786 | −.382 | .919 | 1.38 |
| Original | .781 | .806 | −.385 | .911 | 1.58 |
| wflat:0.25 | .815 | .800 | −.381 | .924 | 1.36 |

Recentering translates each interval by the negative mean error of that law at that level, estimated from the other two seeds. This is an **oracle diagnostic** using overlapping physical data. It closes approximately 77% of original’s nominal coverage gap and 81% of wflat:0.25’s.

Further evidence:

- Original’s PIT exceeds .975 in 20.3% of queries and falls below .025 in only 1.6%.
- At 25 min, original’s bias is −.702 against mean posterior SD .362. Coverage rises from .402 to .983 after recentering.
- At 10 min, bias is −.109 against SD .148, but the empirical SD of estimation errors is .259. Recentered coverage remains .716.

The width multipliers stretch saved quantiles about the posterior mean. They achieve approximately .95 marginal coverage **at exactly zero MAE cost**, but original’s average interval grows from 1.22 to 1.93 minutes. Its synthetic coverage becomes .994.

Actual likelihood tempering changes estimates, histories and smoothing. Its MAE cost cannot be recovered from these JSONs. The median A3 unfloored batch variance is about .00085 versus the .01 floor.

##### 3. Negative transfer is partly separate

**First visits:** four-row replay original/flat MAE ratios are 1.096 real and **1.363 synthetic**. For wflat:0.25 they are 1.018 and 1.102. Perfect emulator specification does not eliminate harmful borrowing. On monotone plant1, 30 minutes alone accounts for 84% of original’s excess and 73% of wflat:0.25’s. The prior boundary deserves separate reporting.

**Twenty-row revisits:** original’s excess moves from +.042 on the original split to −.035 on redraws and −.050 synthetic. The anomalous 5-minute history entrance explains much of the original failure. Correcting shared bias should improve absolute MAE, but there is no established structural revisit loss to cure.

##### 4. One next experiment

**Subject to approval, test one frozen simulator-derived intercept.** The 24 held-out simulator rows inside the physical design box already give mean residual +.0224 and RMS .103. Add .0224 to the emulator in both history and query likelihoods, recomputing minimum SSE consistently. Freeze retrieval, motion, floor and borrowing. No physical truth enters estimation.

Reuse seeds 1040–1042 and their ten splits, A3–A7, comparing flat, original and wflat:0.25. For synthetic responses, estimate the same intercept from 24 independent synthetic calibration errors per split, testing the cost of correcting nonexistent bias.

**Proposed readings fixed beforehand**, with wflat:0.25 primary:

- A3 coverage ≥.90, absolute mean PIT deviation halved, MAE reduced ≥10%.
- Synthetic coverage ≥.93 and MAE deterioration ≤.02 min.
- Real revisit gain ≥.078 min at four rows and nonnegative at twenty. First-visit ratios must not worsen by more than .02.

Drop the intercept if any condition fails. Report 5, 10 and 25 minutes separately. Estimated cost is 150 additional runs, roughly 8–10 minutes with five workers.

For an independent check, request **3,600 fresh rows minimum**, three independent 200-row panels per level at 5–30 minutes, randomized across the physical five-input box with balanced R coverage and disjoint 120/80 history/revisit partitions. For meaningful level-specific coverage assessment, prefer 36,000 rows, giving 30 independent twenty-row history entrances per level.

No files changed or models run.
**Action.** Coverage 0.781 and bias -0.385 min (original, A3) re-computed: match. Recommendation adopted as v5.4 (frozen emulator intercept; docs/notes/v54_spec.md), under the owner's instruction (2026-12-20 Chicago) to let these consultations settle decisions; withdrawn after consultation 6.


## 6. run, amend or abandon v5.4 (2026-12-20)

### Question

````
Decision question, read-only (change no file; small quadrature or JSON reads are fine; do not open figs/recall/s04 and do not run seeds 1040-1042).

You recommended (consultation 5 in docs/notes/astra_consults.md) a frozen emulator intercept c estimated from the 24 held-out simulator rows in the physical box, tested with readings K1-K6 (docs/notes/v54_spec.md). It is implemented (uncommitted diff in calib/recall: dim_screen.lik_sim, dim_real.emu_intercept, summarize_v54.py) and an internal review found no code defect, but two problems with the design, BEFORE the 150 evaluation runs:

1. c = +0.0224 with standard error about 0.021 (24 rows, RMS 0.103): the correction is not distinguishable from zero. In the synthetic arms c is drawn with sd 0.020, and at the upper levels a 0.02 shift in y moves theta by tenths of a minute. Smoke (seed 999, 9 splits, wflat:0.25): A4 Delta early MAE +0.142 (limit 0.02), coverage 0.973 -> 0.831; A6 +0.094, 0.989 -> 0.961. So K4 fails almost by construction.
2. The bias is level dependent. Local projection bias b = g'r/g'g from the physical rows, minutes, without -> with c: 5 min -0.35 -> -0.64, 10 min -0.10 -> -0.14, 25 min -0.72 -> -0.24. Smoke A3 wflat:0.25: 5 min bias -0.63 -> -0.99, coverage 0.78 -> 0.47, early MAE 0.75 -> 1.07; 25 min -0.70 -> -0.24, coverage 0.66 -> 1.00, MAE 0.71 -> 0.24. Pooled K3 passes (-28 %) and K2 barely (0.1592 vs 0.1595) while 5 min gets clearly worse; smoke verdict overall: drop (K1 0.842, K4).

Decide, concretely:
A. Run v5.4 as specified (it will very likely read "drop"), amend the readings first (e.g. per-level no-harm), or abandon the frozen intercept before running? Note the owner wants few new methods, decisions settled by you, every amendment made before results are seen.
B. If the emulator correction is still the right direction, what correction can be estimated well enough from simulator rows only (the npz in calib data: factory_aggregated.npz, train / test split in dim_real.PlantSimEmulator; only 24 test rows lie in the physical box; the emulator was trained on the rest), e.g. theta-dependent intercept, more rows from a wider box, refit? Or is the honest conclusion that this emulator's mismatch cannot be corrected from available simulator data, and the next step is variance-side (e.g. the width calibration you computed: multiplier 1.36-1.58) or new PlantSim output?
C. If you recommend a run, give the exact spec change (readings with limits, arms, rules) so it can be implemented without further questions; if you recommend stopping, say what to record and what the next round should be instead.
At most about 700 words; mark computed vs inferred.
````

### Answer

##### A. Abandon v5.4 before the 150 runs.

I withdraw my recommendation in consultation 5. I underestimated both the uncertainty of the estimated correction and the importance of the sign of the simulator derivative.

**Computed.** I reproduced \(c=0.02240\), SE \(0.02094\), and the projection biases. The approximate 95% t interval for \(c\) is [−0.021, +0.066]. More importantly, the local projection biases as functions of the correction are

| Level | \(b_\theta(c)\), minutes |
|---|---:|
| 5 | −0.353 − 12.99c |
| 10 | −0.098 − 1.93c |
| 15 | −0.288 + 12.01c |
| 20 | −0.292 + 15.66c |
| 25 | −0.719 + 21.19c |

**Inference.** Zero is the only constant correction that avoids increasing absolute projection bias at both 5 and 25 minutes. Even knowing the global intercept perfectly would leave this conflict. K4 is a legitimate safeguard against calibration noise. Adding per-level safeguards would strengthen the verdict without rescuing the estimator.

##### B. There is an estimable upper-level correction.

**Computed from the NPZ test split**, with no training residuals used:

| Simulator test rows | N | Mean residual | SE |
|---|---:|---:|---:|
| Inside, θ < 15 | 13 | +.0182 | .0391 |
| Inside, θ ≥ 15 | 11 | +.0273 | .0057 |
| Outside, θ ≥ 15 | 198 | +.0353 | .0021 |

All 209 upper-level test rows have negative simulator derivatives. Applying the outside-box upper mean to the 11 inside-box upper rows reduces response RMS from .0327 to .0196. Conversely, leave-one-out RMS across the 24 inside rows is .1029 uncorrected, .1048 with an intercept and .1093 with a linear θ correction.

**Inference.** Pooling across the wider box is defensible at high θ. The available evidence is insufficient for correcting low θ. I would skip a network refit and further discrepancy families.

There is an important limit. **Computed from existing v5.3 JSONs**, A3 `wflat:0.25` coverage at 5 and 10 is .800 and .727. Holding those unchanged, perfect coverage at 15–25 gives **.8964 overall**, still below K1. An upper correction alone is unlikely to solve calibration.

The 1.36 interval multiplier gives .9505 overall, but .853 at 10 and .997 overall synthetic. Mean width grows from 1.259 to 1.713 minutes. Keep this as a descriptive sensitivity analysis. Bias, PIT and MAE remain unchanged.

##### C. Close this round and obtain independent output.

Record v5.4 as **withdrawn after development smoke, before evaluation**. Preserve the original specification, supplied seed-999 results, projection calculation and reason for withdrawal. Record no formal K1–K6 verdict. Keep the correction disabled.

For the next round, freeze **one** candidate now:

\[
d(\theta)=0.02815\,\mathrm{clip}((\theta-12)/3,0,1).
\]

The amplitude is the outside-box upper mean soft-thresholded by one synthetic-noise SE, \(0.10/\sqrt{198}\). Use candidate θ in minutes, never stream truth. Its synthetic null RMS is .00276, computed analytically. This is an exploratory design informed by the present diagnostics.

- Obtain 3,600 fresh PlantSim rows, three independent 200-row panels per level, randomized over the physical box with balanced R.
- Run paired baseline and corrected A3–A7, seeds 1050–1052, one panel per seed, ten redraws each. Retain v5.4's rules and primary `wflat:0.25`.
- Synthetic correction uses the same soft threshold on 198 independent calibration errors per split. Allow identical paired results when the correction is zero.
- Retain K1–K6 unchanged against the fresh baseline. Add K7 requiring, separately at each level in A3 and A5, early MAE deterioration ≤.02 minutes and coverage deterioration ≤.05 absolute (coverage excludes 30). Require all seven.

Without fresh output, I would stop here. The existing evidence already supports reporting the calibration limitation.

No files changed, evaluation seeds executed or excluded figures accessed.

**Action.** v5.4 withdrawn before any evaluation run (docs/notes/v54_spec.md, last section). Projection-bias slopes and c's standard error match the internal review. The next round waits for new PlantSim output.


## 7. cross-fitting on the existing PlantSim rows (2026-12-20)

The owner asked why new data is needed and approved trying cross-fitting on the existing rows first.

### Question

````
Design question, read-only (change no file; small JSON / CSV reads and quadrature are fine; no evaluation runs).

Background: docs/notes/astra_consults.md (your consultations 5 and 6), docs/notes/v53_spec.md, docs/notes/v54_spec.md (withdrawn; last section), docs/notes/recall_versions.md (v5.3, v5.4), code calib/recall/dim_real.py, dim_screen.py (lik_sim, --emu_intercept), dim_borrow.py, summarize_v53.py / summarize_v54.py. Data: physical_data.csv mode 1 = 6 levels x 200 rows (theta* 5..30 min, constant per level), x = (W, R, M1, M2, Q), y = NetRevenue; emulator = NN on factory_aggregated.npz.

The owner asked: why new PlantSim data, can the old data not be used? He approved trying CROSS-FITTING on the existing data first: estimate a theta-dependent emulator correction on some folds, evaluate theta coverage and MAE on held-out folds, and see whether there is any signal before asking a colleague for the PlantSim model file to generate new rows. He also asked that you settle the design decisions; I implement with the usual review flow; 3 seeds per round.

Decide concretely, so it can be implemented without further questions:
1. What may estimate the correction: the physical rows' residuals y_s - y_sim(x, theta*) (uses the true theta of the calibration folds, i.e. a "labelled calibration data" scenario), the 222 npz simulator test rows, or both? State the deployment scenario each one corresponds to and whether its result would be a fair claim.
2. Fold design: by row within level (same levels in train and test: optimistic, but a plant with labelled rows at the same settings), leave-one-level-out (correction must interpolate in theta: the honest test of a theta-dependent correction), or both. How to keep folds disjoint from the rows each screen run uses (replay chunks, history vs revisit) so nothing is used to estimate and evaluate at once; whether the screen should run on the held-out rows only (then fewer rows per level) or on all rows with the correction for each level estimated without that level.
3. Correction family, ONE primary, frozen: e.g. d(theta) per level, piecewise-linear in theta with knots at the levels and shrinkage, your d(theta) = a clip((theta - 12)/3, 0, 1), or an x-linear term; how it enters (y_sim(x, theta) + d(theta) in every likelihood path, NOT in retrieval, as --emu_intercept does now but theta-dependent: note d depends on the particle's theta, not the truth).
4. Synthetic control (emulator responses, A4 / A6 style) so a correction of a nonexistent bias is costed.
5. Arms, seeds (fresh seeds, e.g. 1050-1052), rules (primary wflat:0.25; others descriptive), and readings with limits fixed before the run, including per-level no-harm (your K7) and the keep / drop rule; also what result would justify asking for new PlantSim data and what result would mean it is not worth it.
6. The cost, and anything that makes the whole idea not worth running (then say so and stop).
At most about 900 words; mark computed vs inferred.
````

### Answer

**Run the cross-fitting experiment on the existing data first.** I revise consultation 6 on the timing of the request for new data. The existing rows can establish whether a correction transfers across settings. Independent PlantSim output is needed for confirmation because these same rows informed the choice of correction.

##### 1. Calibration data

Use **labelled physical calibration rows only** to estimate the correction in this round.

| Source | Fair deployment claim |
|---|---|
| Physical residuals at known θ | A plant has commissioning or calibration observations at known settings, then estimates unknown θ online. |
| NPZ simulator test residuals | Offline emulator recalibration without labelled physical observations. Fair for that scenario, although the test rows become calibration data. |
| Both | A hybrid calibration procedure requiring both resources. Its success cannot establish that either source suffices alone. |

Keep the NN, its transformations and the existing noise floor frozen. Do not pool NPZ residuals into this experiment. That would obscure the value of the physical calibration observations.

##### 2. Cross-fitting design

**Primary analysis — leave one level out of correction fitting. Secondary analysis — within-level row holdout.** Obtain both from the same runs.

For each seed \(s=1050,1051,1052\), use ten splits \(j=0,\ldots,9\), with \(K=100+10(s-1050)+j\).

- At each upper level (15, 20, 25, 30), permute the 200 original row IDs using `default_rng([56,s,level_index])`. Block \(j\) of 20 rows is reserved for calibration. The other 180 enter the screen.
- At 5 and 10, calibration is unnecessary because the correction is constrained to zero there. Select 180 rows for screening. **Computed:** the 5-minute observations at \(t=47,180\) are exact duplicates. Discard \(t=180\) before selection.
- Independently shuffle each level's screening rows using `[53,K,level_index]`, starting from sorted eligible IDs. Share these orders across arms.

Use the following screening geometry.

| Arm | Response | Rows per level |
|---|---|---|
| A3/A4 | Real/emu | Replay, 20 per batch, chunks 120 + 60 |
| A5/A6 | Real/emu | Replay, 4 per batch, four 45-row chunks using the first 44 each |
| A7 | Real | Monotone, 4 per batch, all 180 |

Preserve `replay_order`, \(m=6\), horizon 6. The 20-row revisit retains all three early batches.

Run five corrected versions of each stream. Four exclude respectively 15, 20, 25 or 30 from fitting, scoring only that excluded level. The fifth fits all four upper levels and supplies the primary scores at 5 and 10. Its scores across all six levels also provide the secondary within-level analysis.

Each version uses **one frozen function throughout the entire stream**, including all competing histories. Assemble the primary results by held-out level afterward. Never select a correction using the current segment's truth. Assert calibration and screening IDs are disjoint.

##### 3. One frozen correction

Retain consultation 6's shape, re-estimating its amplitude.

\[
d(\theta)=a\,\mathrm{clip}((\theta-12)/3,0,1),
\qquad
a=\operatorname{sign}(\bar r)
\left(|\bar r|-\frac{0.10}{\sqrt N}\right)_+ .
\]

Here \(\bar r\) averages standardized physical residuals at the labelled calibration truths, \(N=60\) or 80. No fitted slopes, alternative knots or tuning.

**Computed from v5.3 residual means:** the expected unthresholded mean excluding 25 is .02644, giving a plug-in amplitude .01353. The earlier projection calculation predicts 25-minute bias moving from −.719 to approximately −.432 minutes. This is an encouraging approximation, not a filtering result.

Extend `lik_sim` with the correction evaluated at each candidate's θ in minutes, broadcasting over observations. Include every history, smoothing, query, predictive and minimum-SSE path. Leave retrieval, GP mean curves, true-curve diagnostics, motion and floor unchanged. Keep `--emu_intercept` off.

##### 4. Synthetic control

Generate A4/A6 responses for all original rows using the existing `[54,K]` generator and uncorrected emulator. Estimate the amplitude from the reserved synthetic calibration rows using exactly the same estimator. Noise is indexed by original row ID.

**Computed analytically:** under zero bias, soft-thresholded amplitude RMS is .00501 for 60 rows and .00434 for 80. Permit identical corrected and baseline outputs when \(a=0\).

##### 5. Frozen readings and decision

Run a fresh uncorrected baseline on identical screening rows, with common random numbers. Retain all seven v5.3 rules, 1024 particles, `floor|none`, `--calib`. Only `wflat:0.25` determines the verdict.

Use v5.4 aggregation after assembling held-out queries, early \(n\le3\), calibration over all eligible queries below 30 minutes, split means then seed means, tolerance \(10^{-9}\). Report every level separately.

| Reading | Required result |
|---|---|
| K1 | A3 coverage ≥ .90 |
| K2 | A3 absolute mean PIT deviation from .5 at least halved |
| K3 | A3 early MAE reduced ≥10% |
| K4 | A4 and A6 each coverage ≥.93 and MAE increase ≤.02 min |
| K5 | Corrected flat-minus-rule revisit gain ≥.078 min A5 and ≥0 A3 |
| K6 | First-visit rule/flat MAE ratio increase ≤.02 in each A3, A5, A7 |
| K7 | Separately at every level in A3 and A5, MAE increase ≤.02 min and coverage decrease ≤.05, excluding 30 from coverage |

**Keep only if all seven pass.** Request independent PlantSim output if all pass, or if K1 alone fails while coverage improves ≥.04 and all other readings pass. Otherwise drop this candidate and defer the data request. The secondary analysis cannot rescue a failure.

**Computed:** unchanged v5.3 low-level coverage with perfect upper-level coverage gives .8964 overall under the old geometry. This motivates the separate follow-up threshold.

##### 6. Cost and limits

Five arms × 30 splits × six versions = **900 runs**, approximately 49 minutes with five workers, inferred from the recorded v5.3 timings.

If warranted, request 3,600 fresh rows as previously specified. Three seeds and overlapping redraws remain exploratory evidence. The experiment is worthwhile for the labelled-calibration scenario, with no claim of eliminating negative transfer or establishing calibration independently.

No files changed or evaluation runs executed.

**Action.** Adopted as v5.5 (docs/notes/v55_spec.md), with the details the answer left open fixed there before any run.


## 8. the retrieval threshold eps (2026-12-20)

The owner suspected eps = 0.45 was too wide; a sweep on the v5.3 redraws (scratchpad, not committed) supported it. Question: real effect or selection, and a confirmatory round.

### Question

````
Decision question, read-only (no file changes; short JSON reads fine; no long runs).

The owner suspected that the first-visit negative transfer comes from a too-wide distance threshold eps (retrieval accepts candidates with D_n^2 <= eps^2,
eps = 0.45 tuned in the 1-D synthetic screen, response scale matched for PlantSim; calib/recall/dim_screen.py rule(), borrow_rules.py strict:E). I ran a sweep
on the v5.3 redraws (seeds 1040-1042, 10 splits each, the same rows and splits as A5 / A7; JSONs in
/private/tmp/claude-501/s/202570774666/scratchpad/epsweep, rules original (eps 0.45), flat, strict:E):

4 rows per batch, early (n <= 3) MAE / flat MAE, firing at first visits, (seed values):
| eps | replay revisit | replay first visit | fired at first | plant1 first visit |
| 0.8 | 0.828 | 1.126 | 0.81 | 1.286 |
| 0.6 | 0.828 | 1.139 | 0.72 | 1.279 |
| 0.45 | 0.827 (0.83, 0.84, 0.81) | 1.096 (1.20, 1.09, 0.98) | 0.40 | 1.262 |
| 0.35 | 0.830 | 1.103 | 0.26 | 1.256 |
| 0.3 | 0.830 | 1.082 | 0.20 | 1.237 |
| 0.25 | 0.832 | 1.079 | 0.18 | 1.215 |
| 0.2 | 0.830 (0.83, 0.84, 0.82) | 1.012 (1.00, 1.03, 1.01) | 0.01 | 1.035 (1.00, 1.03, 1.08) |
| 0.15 | 0.842 | 1.000 | 0.00 | 1.000 |
Revisits fire at 0.95 with eps 0.2. v4.5 on seeds 1020-1022 (original split) had strict:0.20 at 4 rows: revisit 0.528 vs original 0.510 vs flat 0.582; first 0.703 = flat.
Not yet checked: 20 rows per batch, the 1-D synthetic settings (where eps was tuned and where every rule was below flat at first visits), interaction with the
flat weight (wflat:0.25 preferred in v5.3), dimension screens.

Context: docs/notes/astra_consults.md (all earlier consultations), recall_versions.md, v52_spec.md, v53_spec.md, v55_spec.md (cross-fitting round, being
implemented now; do not change it). The owner wants few new methods, negative transfer and credibility, 3 seeds, decisions settled by you.

Decide concretely:
1. Is this a real effect or post hoc selection on reused rows? What mechanism (distance between adjacent levels' mean curves vs within-level distance at n <= 3) and
   how to check it from the JSONs (d2_same_min, d2_diff_min in queries)?
2. A confirmatory round (call it v5.6): which eps candidates (one primary, frozen), combined with which flat weight; which settings (1-D H, P, nr10, nr18w,
   stairs80; PlantSim 4 and 20 rows, replay and plant1, redraws; any eps-scale issue between the 1-D and PlantSim response scales), fresh seeds, rules, readings
   with limits fixed before the run and the keep / drop rule. Also whether eps should be expressed relative to something (e.g. the noise level / per-n) rather
   than a constant. It should be implementable with existing options (strict:E, wflat:W, row splits) where possible.
3. Cost, and whether it should run before or after v5.5.
At most about 800 words; mark computed vs inferred.
````

### Answer

**Decision: run v5.6 with ε = 0.20 and W = 0.25 as the sole primary challenger.** Target PlantSim. Retain ε = 0.45 as the general default pending evidence of portability. Freeze the design now and run after v5.5.

##### 1. Mechanism and evidence

**Computed.** I checked the sweep JSONs and the existing v5.3 and dimension-screen records. For history-eligible queries at \(n\le3\), define \(S=\sqrt{\texttt{d2_same_min}}\) and \(D=\sqrt{\texttt{d2_diff_min}}\), treating missing minima as infinity.

| Admission event | ε = .45 | ε = .20 |
|---|---:|---:|
| A5 replay first, \(D\le ε\) | 180/450 | 6/450 |
| A7 plant1 first, \(D\le ε\) | 241/450 | 4/450 |
| A5 revisit, \(S\le ε\) | 1620/1620 | 1540/1620 |
| A5 revisit, \(D\le ε\) | 1000/1620 | 36/1620 |
| A3 replay 20-row revisit, \(S\le ε\) | 537/540 | 438/540 |

A5's revisit \(S\) has median .033 and 95th percentile .1995. First-visit \(D\)'s fifth percentile is .219 in A5 and .213 in A7. There is a useful separation around .20.

The scaled simulator distances between 20–25 and 25–30 minutes are .394 and .307. Both qualify under .45 despite different θ. At 30 minutes in A7, fitted nearest-history distance has median .223. Of 90 queries, 89 qualify at .25 and four at .20. Those four are all at \(n=1\), each costing 1.80–2.75 minutes of additional absolute error. They explain the entire remaining 3.5% excess.

A5's mean correct-regime weight conditional on firing rises from .751 to .996. Even .15 fires once on first visits, hidden by rounding.

**Inference.** The owner's mechanism is convincing on these rows. A permissive threshold admits genuinely similar response curves with materially different θ, and the 98% history prior makes those mistakes expensive. The location of the cutoff remains post hoc. v4.5 supplies earlier supporting evidence, but all PlantSim experiments reuse physical observations.

Two important warnings:

- **Computed:** At 20 rows, ε=.20 admits same-level history on only 3/90 ten-minute revisits. Its actual MAE needs rerunning.
- **Computed:** v4.4dim, fixed 20 points, \((d_x,d_\theta)=(5,5)\): revisit firing would collapse from 960/1260 to 4/1260. In v4.5 1-D, .20 retains 73%/83% of H/P revisit gains, but H first-visit MAE deteriorates from .102 to .172 (flat .183).

##### 2. Frozen v5.6 design

**Recommended specification**

- Seeds **1060–1062**, ten PlantSim redraws each, `--row_split both`, \(K=200+10(s-1060)+j,\ j=0,\ldots,9\).
- PlantSim real responses, replay and plant1 at 4 and 20 rows. Include replay synthetic-response controls at both sizes. No emulator correction.
- All eight v5.2 1-D settings, H/P and both versions of nr10, nr18w and stairs80. Both phases, `cov-len:4`. Retain 1024 particles, floor, horizon six.
- Flat plus the factorial \(\varepsilon\in\{.20,.45\}\times W\in\{.02,.25\}\). Sensitivities .15 and .25 at W=.25 only. No adaptive challengers.

Implementation: `strict:E` and `wflat:W` are separate rules. Use two paired `--tuned` configurations differing only in `tf.wflat`, with `--borrow flat original strict:0.20` and the sensitivities in the .25 run. Label results by both parameters. Add `strict:0.20` to `CALIB_RULES` for calibration reporting only.

**Keep the primary for PlantSim only if all four conditions pass:**

1. Early first-visit MAE ≤1.02 × flat in each real setting.
2. In each real replay setting, retain ≥⅔ of the positive original (.45,.02) revisit gain, requiring at least zero gain otherwise.
3. Mean first-visit ratio across the two four-row settings improves by ≥.01 against (.45,.25), with improvement in at least two seeds.
4. Real replay 95% posterior coverage declines by ≤.02 against (.45,.25) at each batch size, using eligible \(n\le6,\theta^*<30\).

Otherwise drop it. Sensitivities cannot rescue failure. Report per-level harm, NTR, positive excess, PIT, width and firing by \(n\). Synthetic-response controls are diagnostic. For 1-D portability require conditions 1–2 and a lower eight-setting mean early MAE ratio than (.45,.25). Keep dimension results separate.

Average splits within seeds, then seeds, then form ratios. Report all three paired differences. Fresh redraws remain screening evidence.

**Scale.** Keep ε constant in the existing scaled coordinates. PlantSim already multiplies responses by 1.5033, matching \(S_{1D}=.6135\). Thus .20 equals .326 response-scale units. Do not divide by noise or \(\sqrt n\). \(D_n^2\) already averages aligned squared distances, and fitted-curve uncertainty varies substantially by level and design.

##### 3. Cost and order

**Estimated:** 408 jobs including both weight configurations and synthetic controls, roughly 22–30 minutes with five workers, extrapolating recorded timings. Finish v5.5 unchanged first. Its calibration question remains separate from retrieval selection.

No files changed or model runs launched.

**Action.** Adopted as v5.6 (docs/notes/v56_spec.md), to run after v5.5.


## 9. code review of v5.5 (2026-12-20)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 .venv/Scripts/python -m calib.recall.test_v55` and small runs with seed 999 / split ids >= 950 only; never seeds 1050-1052).

Commit 9e15121 on branch recall-v5.2 (diff against fb83e7c) implements docs/notes/v55_spec.md, the cross-fitting design you gave in consultation 7
(docs/notes/astra_consults.md): row geometry with calibration blocks (calib/recall/dim_real.py v55_rows, cal_residuals, emu_corr, PlantProblem.corr),
d(theta) = a clip((theta-12)/3,0,1) at particle theta via lik_sim (calib/recall/dim_screen.py), the launcher figs/recall/logs/s05_v55_run.sh (900 runs),
the summary calib/recall/summarize_v55.py (validation, primary leave-one-level-out / secondary assembly, K1-K7, keep / ask / drop) and calib/recall/test_v55.py.
An independent review found nothing serious (minor: resume by file existence, now with the commit in the START line; K7 vacuous for B3 at 5/10 min since d = 0 there).
Smoke output: /private/tmp/claude-501/s/202570774666/scratchpad/v55_smoke.

Find anything that would make the 900-run study wrong or the verdict misleading relative to your design and the spec: geometry, a, where d acts, common random
numbers across versions, assembly, measures, K1-K7 thresholds and the keep / ask / drop logic. Ranked list, file:line, concrete failure, fix; or say it is ready to run.
At most 600 words.
````

### Answer

**Ready to run.** I found no blocking defect in `9e15121` against the specification and consultation 7. Two low-severity findings remain.

1. **Low — `calib/recall/dim_borrow.py:230`, `summarize_v55.py:480–483` — K2 precision.** The inherited calibration record rounds each PIT to six decimals before aggregation, despite the decision tolerance of \(10^{-9}\). I reproduced a boundary case with baseline PIT 0.700000 and corrected PIT 0.6000004. K2 fails at full precision and passes after recording, changing the verdict from drop to ask when the other smoke readings are retained. The maximum displacement of the K2 margin is \(7.5\times10^{-7}\). This is unlikely to matter. Preserve unrounded PIT for v5.5 decisions, or flag results within that margin for verification.

2. **Low — `calib/recall/summarize_v55.py:571–578` — Misleading K2 comparison column.** The table displays the primary rule’s K2 limit alongside every descriptive rule, although each has its own baseline PIT. In the smoke output, the displayed limit is 0.1390, whereas original’s actual limit is 0.1379 and sgate:8’s is 0.1392. The underlying calculations and primary verdict are correct. Label the column “primary limit” or display each rule’s own K2 limit.

**Verified.** The calibration blocks, duplicate removal, screening permutations, chunks, synthetic noise indexing, amplitude estimator and particle-level correction agree with the design. Retrieval stays unchanged, and the random-number streams are shared across versions. Both assemblies, eligibility masks, aggregation order, K1–K7 thresholds and keep/ask/drop branches are correct.

One qualification to the independent review: **K7 at 5/10 minutes is not mathematically vacuous** (`dim_real.py:227–231`, `dim_screen.py:691–693`). Although \(d(\theta^*)=0\), particles above 12 minutes and corrected competing histories can affect estimates. B3 tied exactly in both supplied splits, but B5’s 5-minute coverage changed by −0.0208. Retain those checks.

I independently reconstructed the measures and decisions from all 60 supplied smoke JSONs. Both assemblies matched, including the primary failure of K1 and K2 despite a 0.0556 coverage increase. The targeted `t_paths` test also passed in BRPC.

No files changed. No evaluation seeds were run.

**Action.** Study launched from 9e15121. Finding 2 fixed (each rule's own K2 limit shown); finding 1: the tables now flag that a K2 margin within 7.5e-7 must be recomputed. K7 at 5/10 min kept.


## 10. code review of v5.6 (2026-12-20)

### Question

````
Code review, read-only (no file changes, no patch applied in the main tree: a study is running from it). You may read files and the smoke JSONs; do not run seeds 1060-1062.

v5.6 implements docs/notes/v56_spec.md, the eps confirmation round you designed in consultation 8 (docs/notes/astra_consults.md). Uncommitted on recall-v5.2 (HEAD cdcdf97):
new calib/recall/summarize_v56.py, calib/recall/test_v56.py, figs/recall/logs/s06_v56_run.sh, figs/recall/s06/tuned_v56_wflat0.25.json, a workdoc section; and the patch
/private/tmp/claude-501/s/202570774666/scratchpad/v56_patch.diff (CALIB_RECORD = CALIB_RULES + ("strict:0.20",) in calib/recall/dim_borrow.py, used where the calib record is written).
Choices: two tuned configurations w02 (default) and w25 (tf.wflat 0.25 only); cells flat / (0.45,0.02) = original w02 / (0.20,0.02) = strict:0.20 w02 /
(0.45,0.25) = original w25 / (0.20,0.25) = strict:0.20 w25 (primary) / sensitivities strict:0.15, strict:0.25 in w25. Reading 3 per seed = mean of R4 and P4
first ratios, strictly lower by 1e-9; reading 4 over all visits, theta* < 30, n <= 6; 1-D portability = reading 1 in all eight settings, reading 2 in H and P only
(the others have no revisits), eight-setting mean early ratio strictly lower. An independent review found nothing serious (it verified original w25 = wflat:0.25 w02
number for number, and that strict:E reads wflat from the tuned file); launcher development-override guards and precheck stderr were then fixed.
Observation from the smoke: (0.20, 0.25) never fired on early first visits, so its first ratio was exactly 1 and reading 3 then hinges on (0.45, 0.25) >= 1.01.
Smoke: /private/tmp/claude-501/s/202570774666/scratchpad/v56_smoke; review notes /private/tmp/claude-501/s/202570774666/scratchpad/rev56.

Find anything that would make the study wrong or the verdict misleading relative to your design. Ranked list with file:line and fix, or say ready to run. At most 500 words.
````

### Answer

**Ready to run once the supplied patch is applied.** I found no blocking defect in the 408-run design or the keep/drop logic. Three findings remain, ranked by consequence.

1. **Medium — `calib/recall/summarize_v56.py:284–343` — Incomplete 1-D records can change a portability reading silently.** Validation checks phase metadata and agreement between configurations, but never checks that each phase contains its full sequence of borrow records. In memory, I retained only the first four segments of both phases in both H configurations. Validation passed, while reading 2 changed from passing (gain 0.07264 against 0.06565) to failing (0.04487 against 0.11803). Require each phase’s borrow records to cover `t = 0..T−1` exactly once, with consistent segment and within-segment indices. The supplied smoke records are complete.

2. **Low — `calib/recall/summarize_v56.py:608–615` — Rounding hides rare negative transfer.** One or two firings among 450 early first visits display as `0.00`. Consultation 8 specifically identified this problem for ε = 0.15. Print firing and NTR to four decimals, preferably with event counts and denominators. This affects interpretation only.

3. **Low — `calib/recall/test_v56.py:229–232`, `figs/recall/logs/s06_v56_run.sh:41–45` — Stale launcher test.** The `99x` test supplies only the seed override. The new three-variable guard rejects it before numeric validation, so stderr no longer contains `99x`. I confirmed this with the guard alone. Supply all three development overrides for that test and test incomplete overrides separately.

**Verified independently.** All 40 smoke JSONs reproduced the summary’s measures and 21 reading conditions. PlantSim firing agreed with the recorded distance minima, and posterior coverage agreed with the saved intervals. The primary fired on 0/120 early real first visits. Reading 3’s reference mean was 1.013691, clearing the margin but necessarily failing the two-seed requirement in this one-seed smoke. R20 coverage was exactly 0.79 versus 0.81, correctly passing.

Keep the frozen thresholds unchanged. No files changed or evaluation seeds run.

**Action.** All three fixed before the run (1-D record completeness in summarize_v56, NTR / firing to 4 decimals with counts, launcher tests; also path-canonical study-folder guard). Thresholds unchanged.


## 11. after v5.5 was dropped (2026-12-20)

The owner asked what Astra advises after v5.5.

### Question

````
Decision question, read-only (no file changes; reading JSONs and small computations fine; no long runs, never seeds 1050-1052 / 1060-1062 new runs).

v5.5 (your consultation 7 design, docs/notes/v55_spec.md, results figs/recall/s05/v5.5/{tables.md, summary.json}, raw JSONs in figs/recall/s05/v5.5/*.json,
entry in docs/notes/recall_versions.md) was dropped: K1, K3, K4, K5, K7 pass; K2 fails (B3 |mean PIT - 0.5| 0.307 -> 0.192, limit 0.154) and K6 fails on B7 (plant1
first ratio 1.070 -> 1.092, change 0.0225 > 0.02). Bias at 15 / 20 min nearly removed, at 25 / 30 min only partly (-0.70 -> -0.42, -1.04 -> -0.77 min): d(theta) is
constant above 15 min while the bias keeps growing with theta. a per held-out version +0.011 to +0.019. v5.6 (eps 0.20 confirmation, docs/notes/v56_spec.md) is
running now; K6's failure is plausibly the eps false-trigger issue (consultation 8), not the correction.

The owner asks what to do now. Decide concretely:
1. Is the K2 failure a shape problem (d saturating), a scale problem (a too small; the shrinkage 0.10/sqrt N), a width problem (posterior too narrow even when centred),
   or the prior box edge at 30 min? Use the JSONs (calib records: posterior / entrance-law mean, sd, PIT per level) to separate them; give numbers.
2. Is a revised correction (e.g. d linear or piecewise in theta, or per-level a with smoothing, or a width inflation) testable honestly on the same rows with the same
   leave-one-level-out cross-fitting, given that the v5.5 results have now been seen? If yes, give a frozen v5.7 design (shape, estimator, which readings, which seeds,
   what counts as evidence vs screening, how to avoid overfitting to v5.5); if no, say what new PlantSim data would be needed (which theta levels, rows, x design)
   and how to ask for it.
3. How K6 / v5.6 interacts: should v5.7 wait for v5.6's verdict and use its eps?
At most about 700 words; mark computed vs inferred.
````

### Answer

**Decision — freeze one final v5.7 screen now, run it after v5.6, and stop adapting corrections on these rows afterward.** The principal problem is residual location bias, with both excessive shrinkage and an inadequate shape. There is a separate width problem at 10 minutes.

##### 1. Diagnosis

**Computed from the raw v5.5 JSONs.** B3, primary leave-one-level-out assembly, `wflat:0.25`. Each triple gives corrected bias in minutes, mean SD in minutes, and mean PIT.

| θ | Posterior | Entrance law |
|---|---|---|
| 5 | −.503 / .541 / .745 | −.388 / .508 / .721 |
| 10 | −.147 / .155 / .657 | −.206 / .168 / .720 |
| 15 | −.078 / .256 / .620 | −.064 / .259 / .606 |
| 20 | +.010 / .286 / .485 | +.032 / .301 / .455 |
| 25 | −.420 / .377 / .857 | −.420 / .374 / .858 |
| 30 | −.775 / .387 / 1.000 | −.724 / .398 / 1.000 |

Using the actual split-then-seed aggregation, the contributions to K2's .1923 are respectively **+.0546, +.0343, +.0265, −.0018, +.0787, zero**.

- **Edge.** Thirty minutes is excluded from K2. Even B4's uncorrected synthetic posterior has bias −.417 and PIT 1 there. The boundary matters for MAE, but cannot directly explain K2.
- **Width.** I translated each saved interval by the negative level bias estimated from the other two seeds, an oracle diagnostic. Corrected coverage becomes .919, .700, 1.000, 1.000, 1.000 at 5–25. At 10, empirical error SD is .266 against posterior SD .155. At 25 it is .108 against .377. Global inflation is unjustified.
- **Scale versus shape.** From the saved local projections, the following standardized response corrections would approximately zero projection bias.

| θ | Fitted \(a\) | Without shrinkage | Required |
|---|---:|---:|---:|
| 15 | .0172 | .0301 | .0240 |
| 20 | .0187 | .0316 | .0186 |
| 25 | .0135 | .0264 | .0339 |
| 30 | .0112 | .0241 | .0399 |

**Inference.** At 25, shrinkage accounts for approximately .274 of the .432 minutes remaining projected bias, pooling for .159. Removing shrinkage alone would overcorrect 20 by approximately .204 minutes. A Gaussian approximation using saved posterior moments and local sensitivities puts K2 near .145 if shrinkage were removed at 25 alone, enough to pass. This is a sensitivity calculation, not a filtering result.

##### 2. Frozen v5.7 proposal

**Yes, as an exploratory screen only.** Cross-fitting protects estimation against direct leakage. It cannot undo the use of held-out results to design the next candidate.

Freeze one coefficient with a rising upper-level shape:

\[
h(t)=\frac{t}{20}\operatorname{clip}((t-12)/3,0,1),
\qquad d(t)=a h(t).
\]

On the permitted labelled calibration rows, let \(r_i=y_{s,i}-y_{\rm sim}(x_i,\theta_i^*)\), \(S=\sum_i h_i^2\), and

\[
b=\frac{\sum_i h_i r_i}{S},\qquad
\tau=\frac{\sqrt{\sum_L n_L h(L)^2s_L^2}}{S},
\qquad a=\operatorname{sign}(b)(|b|-\tau)_+ .
\]

Here \(s_L\) is the sample SD of calibration residuals within level \(L\). This retains one-SE shrinkage while estimating the actual calibration noise. Synthetic controls use exactly the same estimator.

- Seeds **1070–1072**, ten splits each, \(K=300+10(s-1070)+j\).
- Preserve v5.5's B3–B7, row exclusions, six versions, paired randomness, assembly, likelihood hooks and synthetic controls. No width adjustment.
- Retain **K1–K7 and every numerical limit unchanged**, including the K1-only data-request exception. Report per-level PIT and mean absolute levelwise PIT deviation to expose cancellation.
- No alternative slopes, knots, thresholds or rescue analyses. Failure closes this correction programme on existing rows.

A pass justifies requesting 3,600 independent PlantSim rows, three 200-row panels at each of 5–30 minutes in five-minute increments, randomized across the existing physical input box with balanced R. Reserve those panels for independent confirmation of the frozen design.

##### 3. K6 and v5.6

**Computed.** B7 firing was identical before and after correction, 244/450 early queries. Only 11/450 satisfy ε=.20. Absolute rule-minus-flat MAE changed from .04193 to .04337 minutes, while flat MAE fell from .60333 to .47125. The shrinking denominator explains .0195 of the .0225 ratio increase, holding original excess fixed.

**Recommendation.** Wait for v5.6. Use ε=.20 if accepted, otherwise .45, always \(W=.25\), identically in corrected and baseline runs. Preserve K6. The existing evidence supports the false-trigger explanation, although tighter retrieval still needs its own verdict.

No files changed or model runs launched.

**Action.** v5.7 to be specified as above after v5.6's verdict (its eps), as the last correction screen on the existing rows.


## 12. a data-adaptive distance threshold (2026-12-21)

The owner proposed a data-point-adaptive distance / threshold after v5.6.

### Question

````
Decision question, read-only (no file changes; reading JSONs and small computations fine; no new study runs).

v5.6 (consultation 8 design, docs/notes/v56_spec.md) is done: figs/recall/s06/v5.6/{tables.md, summary.json}, raw JSONs figs/recall/s06/v5.6/*.json, entry in
docs/notes/recall_versions.md. Verdict drop: (0.20, 0.25) P4 first ratio 1.0207 > 1.02; R20 revisit gain 0.0234 < 0.0274 (original 0.0411); 1-D eight-setting mean early
ratio 0.754 vs 0.553 for (0.45, 0.25) (1-D first visits benefit from borrowing, e.g. stairs80 0.29 with 0.45 vs 0.58 with 0.20). eps 0.45 stays. Consultation 11 (in
docs/notes/astra_consults.md) froze a v5.7 correction screen to use v5.6's eps (so 0.45, W 0.25).

The owner now proposes a data-point-adaptive distance / threshold: the same eps cannot be right for 4-row and 20-row batches (noise in D_n differs) or for the
1-D vs PlantSim response geometry. Candidates I see: (a) eps_n from the within-regime (same-level) null distribution of D_n at that batch size / n, e.g. a quantile,
calibrated on something other than the test rows (the history itself? simulated from the emulator at the candidate's fitted theta with the noise floor?); (b) a
standardised distance D_n / se(D_n) with se from the batch size, x coverage and the fitted curves' uncertainty, compared to a fixed chi-square-type cutoff;
(c) a predictive-density test (the earlier pred / pred-chi rules exist: calib/recall/borrow_rules.py, results in v4.6-v4.8 entries of docs/notes/recall_versions.md);
(d) a theta-space distance (candidate's theta law vs current local posterior) instead of y-space. Note PlantSim's problem is that different theta levels have similar
y curves (scaled distance 20-25 min 0.39, 25-30 0.31), so a y-space test with its own null may still accept them.

Decide concretely:
1. Is a data-adaptive threshold sound here, and which form (one primary, frozen), with its calibration fixed without using the v5.3-v5.6 test rows? Note which
   existing code / rules already implement something close (pred-chi, ugate, ...), so we do not re-invent.
2. A test design (v5.8, after v5.7) with readings and limits fixed in advance, across PlantSim 4 / 20 rows and the 1-D settings, seeds, cost; and how it relates
   to v5.7 (run v5.7 first unchanged? or fold?).
3. Anything in v5.6 that changes consultation 11's v5.7 plan.
At most about 800 words; mark computed vs inferred.
````

### Answer

**Decision — run v5.7 unchanged. Freeze one v5.8 challenger combining the existing ε=.45 retrieval with a predictive-evidence veto on borrowing.** Keep \(W=.25\). I would pursue adaptivity, but would not estimate a new ε from the same-level distance distribution.

##### 1. Mechanism and choice

**Computed from the v5.6 raw JSONs**, early history-eligible queries:

- P4 at (.20,.25) fired 12/450 times. Eleven were at \(n=1\), accounting for **99.9% of the net excess MAE**. At (.45,.25), batch one still accounts for 96.5%.
- R20 loses .0152 minutes of revisit gain going from .45 to .20 at fixed W=.25. The five-minute level accounts for 78% of that loss, ten minutes for 23%.
- R4 revisits have 14 same-level candidate entrances on average, R20 exactly one. Their nearest-distance distributions therefore differ even apart from observation noise.

The synthetic control exposes a problem with emulator-based null calibration. Median early same-level \(D_n\) at R20, where there is exactly one such candidate:

| θ (min) | Real | Emulator + noise |
|---|---:|---:|
| 5 | .179 | .223 |
| 10 | .328 | .205 |
| 20 | .035 | .205 |
| 25 | .026 | .213 |
| 30 | .035 | .221 |

**Inference.** A same-level quantile controls rejection of genuine matches. It offers no corresponding guarantee against accepting different levels. The emulator null also misses substantial level-dependent variation. Historical calibration has few independent windows and, in 1-D, segments need not be stationary. A scalar \(D_n/\mathrm{se}(D_n)\) has no obvious chi-square law given correlated grid errors, nonlinear fitting and candidate selection.

The existing [borrow rules](calib/recall/borrow_rules.py) already explore much of this territory. In the [v4.5 PlantSim results](figs/recall/s02/v4.5/real/summary.md), `pred-chi:0.9` and `:sig` fired on 82% of plant1 four-row queries, `ugate:0.9` on none. `pred:nodelta` is closer to the desired test.

###### Frozen primary — predictive-evidence veto

Let \(H_n\) be the existing .45-selected, distance-weighted entrance law, \(U\) flat, and \(R_n=.75H_n+.25U\). Let \(Z_n(P)\) be the prefix normalizing constant under prior \(P\), using the fuser's existing transitions, whole-batch likelihoods, coverage tempering and floor.

**Use the recalled posterior iff**
\[
H_n\text{ exists and }\quad
\log Z_n(R_n)-\log Z_n(U)>\log(1/2).
\]
Otherwise use the flat posterior. Refresh through \(n=6\), then freeze the choice.

The cutoff follows analytically from requiring majority posterior history mass. Conditional on the selected history, that mass under exact filtering is \(1-.25Z_n(U)/Z_n(R_n)\). No additional calibration rows or fitted constants are needed.

The score adapts to row count, input design, identification and θ-law uncertainty. Weak evidence preserves potentially useful borrowing. Strong conflict vetoes it. Selection already uses the prefix, so this is an empirical decision rule, without an independent Bayes-factor interpretation.

**Implementation:** use the v5.6 w25 tuned file with `--borrow flat original wflat:0.02 mix:log:0`. The existing `mix:log:0` records precisely the needed score through \(\lambda\). Select `original` iff fired and \(\lambda>1/3\), otherwise `flat`, including the corresponding saved posterior intervals. No additional filter is required.

**Computed supporting evidence:** v5.2 seeds 1030–32, conditional mean early `mix:log:0` λ at the old W=.02 was .027/.879 on R4 first/revisit and .847/.762 on H/P stairs. Encouraging separation, with the proposed W=.25 veto still untested.

##### 2. Frozen v5.8 screen

- Seeds **1080–1082**, ten redraws each, `--row_split both`, \(K=400+10(s-1080)+j\), \(j=0,\ldots,9\).
- Repeat v5.6 R4/R20/P4/P20 and diagnostic E4/E20, without correction. All eight 1-D settings, both phases, `cov-len:4`, 1024 particles, floor, horizon six.
- **204 jobs**, estimated 8–11 minutes with five workers. The 408-job v5.6 log records 16m35s.

Retain v5.6 aggregation and tolerance. Require all four PlantSim readings:

1. Early first MAE ≤1.02 × flat in each real setting.
2. Each real replay revisit gain ≥⅔ of the positive (.45,.02) gain, otherwise ≥0.
3. Mean R4/P4 first ratio improves ≥.01 over (.45,.25), lower in at least two seeds.
4. R4 and R20 posterior 95% coverage declines ≤.02 against (.45,.25), eligible \(n\le6,\theta^*<30\).

For general adoption additionally require readings 1–2 across applicable 1-D settings and a strictly lower eight-setting mean early ratio. Otherwise retain only a PlantSim pass, if earned.

Report veto counts by \(n\), level and visit, lost beneficial matches, NTR, positive excess, PIT, width and paired seed differences. No rescue variants. Reused rows support screening conclusions only.

##### 3. v5.7

**No amendment.** Use (.45,.25) identically in baseline and corrected arms. Preserve consultation 11's estimator, seeds, cross-fitting and K1–K7. Report absolute first-visit excess alongside K6 to expose denominator effects. Folding the veto into v5.7 would confound correction and retrieval.

No files changed or studies launched.

**Action.** v5.7 unchanged; v5.8 specified as above (docs/notes/v58_spec.md).


## 13. code review of v5.7 (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 .venv/Scripts/python -m calib.recall.test_v57` and small runs with seed 999 / split ids >= 950 only; never seeds 1070-1072).

Commit ecde298 on branch recall-v5.2 (diff against c2e7700) implements docs/notes/v57_spec.md, the v5.7 design you froze in consultation 11 (docs/notes/astra_consults.md):
calib/recall/dim_real.py (h57, v57_estimate, emu_corr_v57, corr_form), dim_screen.py (--emu_corr_form v57), calib/recall/summarize_v57.py (reuses summarize_v55's validation,
assembly, measures and K1-K7 verdict; adds the estimator recomputation and per-level PIT / mean |level PIT - 0.5|), calib/recall/test_v57.py, figs/recall/logs/s07_v57_run.sh
(900 runs, seeds 1070-1072, K = 300 + 10(s-1070) + j). An independent review found nothing serious (it recomputed rows, b, tau, a and lik_sim = y_sim + a h(theta) to 1e-16).
Smoke: /private/tmp/claude-501/s/202570774666/scratchpad/v57_smoke. Retrieval eps 0.45, primary rule wflat:0.25 (v5.6 dropped eps 0.20).

Find anything that would make the study wrong or the verdict misleading relative to your design. Ranked list with file:line and fix, or say ready to run. At most 500 words.
````

### Answer

**Ready to run.** No blocking defect in `ecde298` against the frozen v5.7 design. Two low-severity findings remain.

1. **K2 rounding can still flip a borderline verdict** — `calib/recall/dim_borrow.py:236`, `summarize_v57.py:249–253,409`. The inherited six-decimal PIT rounding permits a K2 margin error of \(7.5\times10^{-7}\). The Markdown warns about this, but the JSON still issues an unconditional verdict. I reproduced a hypothetical drop-to-ask flip with baseline PIT 0.720000 and corrected PIT 0.6100003. **Fix:** retain full-precision PIT or automatically flag borderline verdicts for recomputation. The smoke K2 margin is comfortably clear at 0.057631.

2. **K6 denominator diagnostic missing** — `calib/recall/summarize_v57.py:275–281,435–445`. The reported positive excess averages \(\max(\Delta,0)\). Consultation 12 additionally recommended reporting first-visit MAE(rule) − MAE(flat) in minutes alongside K6. In the B7 smoke, this excess rises from 0.01504 to 0.01743 while flat MAE falls from 0.59790 to 0.40020. The shrinking denominator alone explains 0.01242 of the 0.01839 ratio increase. **Fix:** display both flat MAEs and signed excesses alongside K6. Preserve the frozen decision rule.

**Verified:** estimator, likelihood hooks, unchanged retrieval (\(\varepsilon=.45,W=.25\)), paired randomness, row exclusions, launcher arithmetic, both assemblies, PIT cancellation diagnostic, thresholds and decision logic. Independent reconstruction from all 60 smoke JSONs matched the reported measures to \(6.7\times10^{-16}\). The primary assembly correctly yields ask, while the secondary yields drop.

Targeted BRPC shape, likelihood-path and verdict tests passed. No files changed by me. No evaluation seeds run.

**Action.** Study launched from 656ab37 (v5.7 code = ecde298; the two dirty files are the untracked v5.8 summary and test, not imported by runs). Both findings are reporting-only and are fixed in summarize_v57 (no change to the decision rule).


## 14. code review of v5.8 (2026-12-21)

### Question

````
Code review, read-only (no file changes; a v5.7 study is running from this tree; you may run `OMP_NUM_THREADS=1 .venv/Scripts/python -m calib.recall.test_v58`, one process, and read smoke output; never seeds 1080-1082).

Commit 4c463f1 on recall-v5.2 implements docs/notes/v58_spec.md (with amendments 1-2), the v5.8 veto you froze in consultation 12 (docs/notes/astra_consults.md):
calib/recall/summarize_v58.py, calib/recall/test_v58.py, figs/recall/logs/s08_v58_run.sh (204 jobs). The veto is composed per query from existing rules under the w25 tuned file:
original iff fired and mix:log:0's lambda > 1/3, else flat. The implementer and an independent review verified in the code that the recorded lambda is Z(R_n)/(Z(R_n)+Z(U))
with lambda_0 = 1/2, refreshed per n <= 6 in PlantSim and 1-D, so that lambda > 1/3 <=> posterior history mass h = 1 - W Z(U)/Z(R) > 1/2 at W = 1/4 (your text called lambda
the history mass; amendment 2 corrects the wording). Comparison rows sgate:8 and pmix:1 (pmix:1 on original's W = 0.25 filter, not v5.2's W = 0.02). Smoke (seed 999, two splits):
/private/tmp/claude-501/s/202570774666/scratchpad/v58_smoke and the re-summary /private/tmp/claude-501/s/202570774666/scratchpad/v58_dev/smoke_summary2; the veto never borrowed at
PlantSim first visits (lambda ~0.20 = W/(1+W)) and always at revisits; 1-D eight-setting condition narrowly failed on the smoke.

Find anything that would make the study wrong or the verdict misleading relative to your design; also say whether the smoke behaviour (reading 1 trivially met, reading 3
decided by the (0.45, 0.25) reference) is what you intended. Ranked list with file:line and fix, or say ready to run. At most 500 words.
````

### Answer

**Ready to run.** No blocking defect in `4c463f1` against the frozen v5.8 design. Three findings, ranked by consequence.

1. **Medium — Reading 3 is dominated by the upper boundary in the smoke.** `calib/recall/summarize_v58.py:560–570,705–709`. Of the 0.013691 improvement over (0.45, 0.25), **96.7% comes from θ*=30**, and 87.9% from that level’s first batch alone. R4 and P4 also share those first-batch rows within each split (`dim_real.py:376–382,588–606`). Excluding 30 diagnostically reduces the improvement to 0.000790. **Fix:** report the boundary contribution alongside reading 3. Preserve the frozen all-level decision.

2. **Low — Ambiguous general-adoption flag.** `calib/recall/summarize_v58.py:590–596`, `test_v58.py:1131–1133`. JSON `general` can be true when PlantSim drops the veto. The prose verdict correctly requires both passes. **Fix:** expose `one_d_met` and `adopt_generally = keep and one_d_met` separately.

3. **Low — Fired-query errors lack a consistency check.** `calib/recall/summarize_v58.py:258–276,287–308`. A hypothetical substitution of flat’s MAE for original’s at `P4_s999_k951`, query index 24, evades these checks and reduces the reference mean to 1.009807, reversing reading 3’s margin condition. **Fix:** validate absolute errors against estimates and truth, allowing for rounded posterior means. The supplied records are consistent.

**Smoke behaviour — yes, intended.** The veto should reject strongly incompatible history while preserving useful revisits. Across real PlantSim early queries it borrowed on 0/120 first visits and 144/144 revisits. It blocked 49 matches, sacrificing 17 beneficial ones. First-visit λ ranged from 0.1963 to 0.2070, comfortably below the cutoff. The 25 estimates below 0.20 are consistent with particle approximation error.

With this separation, reading 1 is automatic and reading 3 tests whether the reference incurs enough avoidable harm. The smoke clears the numerical margin at 1.013691 but cannot satisfy the two-seed requirement. The 1-D failure is genuine, 0.576321 versus 0.573949, with eight beneficial matches lost among eleven early vetoes. Keep every threshold unchanged.

**Verified independently:** all 21 reading conditions from the 20 raw smoke JSONs, coverage from saved intervals, veto counts, aggregation, launcher arithmetic and evidence mapping. I inspected the existing passing test log without rerunning it. No files changed or evaluation seeds run.

**Action.** All three fixed in the summary before the run (per-level contributions to reading 3 and a 30-min-excluded diagnostic, no role; separate one_d_met / adopt_generally; error-versus-estimate consistency check). Thresholds unchanged.


## 15. next rounds after v5.7 and v5.8 (2026-12-21)

### Question

````
Decision question, read-only (no file changes; reading JSONs and small computations fine; no new study runs).

Results since consultation 12 (all in docs/notes/recall_versions.md and the folders named there; consultations in docs/notes/astra_consults.md):
- v5.7 (figs/recall/s07/v5.7): rising correction; K1-K5, K7 pass (B3 coverage 0.841 -> 0.906, |PIT-0.5| 0.289 -> 0.110, early MAE -44 %); K6 fails (B5 first-ratio change +0.033:
  the first-visit excess of wflat:0.25 over flat rose 0.010 -> 0.022 min; B7 +0.021, 78 % denominator). By its spec this closes correction work on the existing rows.
- v5.8 (figs/recall/s08/v5.8): predictive-evidence veto KEPT for PlantSim (all four readings; borrows 0/201 first visits, 1617/1620 revisits at R4), but 97 % of reading 3's
  improvement comes from theta* = 30 (margin +0.0015 without 30); 1-D adoption fails narrowly (0.5835 vs 0.5788).
The owner wants a continuous research loop (experiment -> diagnose -> ask you -> next round) until the goal is reached or new data is needed; the goal is a recall method that
borrows when it helps, avoids negative transfer, and is credibly calibrated, on 1-D and PlantSim.

Decide concretely:
1. The natural next step is the combination: v5.7's correction with v5.8's veto, since K6 failed through first-visit wrong borrowing, which the veto removes. Is a combined
   round on these rows legitimate after the v5.7 spec said its failure closes correction work, or does that require new PlantSim data? If legitimate, give a frozen design
   (seeds, arms, readings, limits, what it can and cannot claim). If not, specify the data request exactly (levels, rows, x design, replication, what it is reserved for), written
   so the owner can forward it to whoever runs PlantSim.
2. The theta* = 30 boundary dominates several readings (prior box [1, 30] with truth at the edge, emulator trained on 1..30). Simple remedies (box widened? report 30 separately?
   exclude it?) and whether any should be frozen into the next rounds.
3. 1-D: is there a cheap, honest next step for the veto there (e.g. the narrow miss is in which settings), or should 1-D keep eps 0.45 / W 0.25 and the loop focus on PlantSim?
4. Rank the next 2-3 rounds of the loop.
At most about 800 words; mark computed vs inferred.
````

### Answer

**Decision — require new PlantSim data for the combination. Keep the v5.8 veto on PlantSim and ε = 0.45, W = 0.25 without the veto on 1-D.** The combination is scientifically promising, but its apparent justification is less direct than it first looks.

##### 1. Combination and the stopping rule

**Computed from the v5.7 raw JSONs**, primary leave-one-level-out assembly, early first visits:

| Diagnostic | B5 | B7 |
|---|---:|---:|
| K6 ratio change, all levels | +0.03263 | +0.02132 |
| Recomputed excluding 30 | +0.03711 | +0.00289 |
| Increase in absolute excess, minutes | +0.01182 | +0.00180 |

The surprising result is that **25 minutes accounts for 92.1% of B5’s increase in absolute excess**, with its first batch alone accounting for 90.0%. At 25, borrowing’s excess over flat changes from −0.0353 to +0.0463 minutes.

In v5.8, the veto blocked all 30 fired early R4 first-visit queries at 25, sacrificing 23 beneficial matches. Those queries came from just one stream seed.

**Inference.** The combination could work particularly well at 25. But correction changes both the recalled and flat likelihoods, hence the evidence deciding whether to borrow. We cannot assume the original veto decisions survive correction.

The [v5.7 specification](docs/notes/v57_spec.md) and [recorded consequence](figs/recall/s07/v5.7/tables.md#L8) explicitly close further rescue analyses. Changing retrieval after observing precisely which safeguard failed would constitute such a rescue. Fresh seeds and cross-fitting cannot restore independence. Preserve the drop verdict and its failed data-request criterion. The subsequent independent retrieval result motivates a **new joint hypothesis** for fresh data.

###### Forwardable PlantSim request

> Please generate 3,600 fresh PlantSim observations using the same model, operating conditions, simulation horizon and NetRevenue definition as `physical_data.csv`, mode 1.
>
> Generate three independently randomized panels. Each panel contains 200 observations at each fixed CustomerLbd setting of 5, 10, 15, 20, 25 and 30 minutes, giving 1,200 observations per panel.
>
> Sample integer inputs uniformly within the existing physical design ranges W = 10–15, R = 50–100, M1 and M2 = 1–3, Q = 50–100, inclusive. Within each panel and setting, randomly assign four R values three observations each and the remaining 47 values four observations each. Randomize the other inputs independently.
>
> Use fresh, distinct input combinations within each setting across panels, excluding existing physical observations at that setting. Generate one raw response per combination. Retain the original simulation randomness convention and record seeds where applicable.
>
> Return CSV columns `panel_id,t,mode,W,R,M1,M2,Q,NetRevenue,CustomerLbd_sec,CustomerLbd_min`, with unique row identifiers and the design seeds. Reserve the complete delivery for the prespecified joint evaluation. Please do not use it for emulator training or exploratory tuning.

##### 2. The boundary

**Computed.** Even v5.7’s synthetic B4 has PIT 1 and central 95% coverage zero at 30. In v5.8, excluding 30 leaves reading 3’s margin +0.00154, positive in only one seed. Nevertheless, interior revisit gains remain +0.0641 and +0.0315 minutes at R4 and R20.

**Recommendation.** Freeze [1,30]. Widening requires emulator training and validation beyond 30. Retain all levels for operational MAE, report 30 separately, and require the interior reading 3 to pass independently before claiming broadly effective first-visit protection. Keep calibration restricted to 5–25, reporting levelwise coverage, PIT and width. Corrected B3 coverage at 5 and 10 remains only .789 and .785 despite pooled .906.

##### 3. The 1-D miss

**Computed.** Contributions to the +0.004638 mean-ratio deterioration:

| Setting | Veto minus fixed ratio | Share |
|---|---:|---:|
| H_nr18w | +.02181 | 59% |
| P_nr10 | +.00656 | 18% |
| H | +.00514 | 14% |
| H_stairs80 | +.00383 | 10% |

Only 18 of 6,070 early fired queries were blocked, losing 14 beneficial matches. Matching saved posterior intervals to decisions gives equal-setting mean nominal 90% coverage of .9552 fixed and .9549 veto.

**Inference.** The veto rarely acts and usually hurts when it does. Keep fixed borrowing. No threshold search.

##### 4. Ranked next rounds

1. **Freeze and commission the joint PlantSim evaluation.** Seeds 1090–1092, one independent panel each, ten paired redraws. Reserve 20 labelled rows per upper level, screen 180 per level, preserve v5.7 leave-one-level-out fitting and synthetic controls. Cross correction on/off with veto on/off, matched flat and W=.02 references. Require unchanged K1–K7 comparing the two veto arms and unchanged v5.8 readings comparing corrected retrieval rules, including monotone P20.
2. **While awaiting data**, replicate fixed 1-D calibration on seeds 1100–1102, both phases and all eight settings. Examine interval tails and width. No veto rescue.
3. **If the joint candidate passes**, prioritize independent level-specific calibration validation, particularly at 5–10 minutes. Prefer 30 independent panels per level (36,000 rows) for that stronger claim. Three panels support a limited replication.

No files changed or study runs launched.

**Action.** v5.7's drop stands; the PlantSim request is put to the owner; v5.9 (1-D calibration replication) specified next (consultation 16).


## 16. v5.9 design: 1-D calibration audit (2026-12-21)

### Question

````
Design question, read-only (no file changes; reading JSONs fine; no new study runs).

Following your consultation 15 (docs/notes/astra_consults.md), round 2 of the loop: "while awaiting data, replicate fixed 1-D calibration on seeds 1100-1102, both phases
and all eight settings; examine interval tails and width; no veto rescue". Give a frozen v5.9 design I can implement with existing code (the 1-D screen used in v5.6 / v5.8:
figs/recall/logs/s06_v56_run.sh and s08_v58_run.sh, the eight settings, cov-len:4, the calibration records the 1-D screen writes; see summarize_v58.py for how 1-D intervals
are read). Specify: rules (flat, original eps 0.45 W 0.02, W 0.25, anything else), which intervals (nominal levels available in the record), measures (coverage by n / visit /
setting, tail asymmetry, PIT, width, interval score), readings with limits fixed in advance and what each outcome means (credible calibration claim vs a problem to fix
and which), cost. Also: is anything in PlantSim worth running meanwhile on the existing rows that is not a rescue (e.g. the level-specific calibration at 5-10 min with the
veto, as a descriptive replication on fresh seeds), or should the loop wait for data there?
At most about 600 words; mark computed vs inferred.
````

### Answer

**Freeze v5.9 as a calibration audit of \((\epsilon,W)=(0.45,0.25)\).** No method selection, veto, threshold search or recalibration in this round.

###### 1. Computed evidence motivating the design

I recomputed the early (\(n\le3\)) intervals from the historical JSONs, pooling phases within seed, averaging seeds, then weighting settings equally. Each round has 6,624 eligible queries per rule.

| Round / rule | Coverage | Below | Above | Width | Interval score |
|---|---:|---:|---:|---:|---:|
| v5.6 W=.02 | .9204 | .0647 | .0149 | .487 | .612 |
| v5.6 W=.25 | .9559 | .0398 | .0043 | .627 | .686 |
| v5.8 W=.25 | .9552 | .0411 | .0036 | .631 | .696 |
| v5.8 flat | .9784 | .0204 | .0012 | 1.234 | 1.273 |

Below/above means truth below/above the interval. Nominal is .05 each.

The asymmetry replicates remarkably closely. In v5.8, `P_nr18w` has .9085 coverage with **all 28 misses below**, whereas `H_stairs80` covers .9979. W=.25 substantially improves sharpness against flat but costs efficiency against W=.02.

###### 2. Frozen runs and records — proposed

- Seeds **1100–1102**, reset and random, exactly the eight `oned()` settings of s06/s08. Preserve `cov-len:4`, floor, 1024 particles, known boundaries.
- Two paired tuned configurations as in s06, W=.02 and W=.25, both ε=.45. Use `--borrow flat original --borrow_horizon 6 --borrow_full --steps --priors distance all flat --by_n --v44`. Set **`--horizon 6`** instead of 3. Primary \(n=1..3\), secondary \(4..6\).
- **Record limitation verified.** [quick_theta_screen.py](calib/recall/quick_theta_screen.py#L1338) saves only central **90%** filtered θ intervals, weighted Q05/Q95, in `streams[].steps`. Use `distance.lo/hi` when fired, otherwise `lo_local/hi_local`. Flat always uses local. Match against `borrow` by phase and t, checking truth, estimates and firing. Verify identical flat endpoints across configurations.
- [summarize_v58.read_1d](calib/recall/summarize_v58.py#L447) actually returns `cal={}`. Neither full PIT nor 95% intervals are saved. Report the two endpoint tail frequencies as coarse PIT diagnostics. No reconstructed Gaussian PIT. Two configurations are necessary for both W intervals.

###### 3. Measures and frozen readings — proposed

All history-eligible queries, including nonfires. Report counts, coverage, both tails, signed tail difference, mean width and interval score by setting × visit × n, plus fired-only and full/partial-window diagnostics. Revisits apply to H/P only. Preserve the aggregation above and show paired seed differences.

For truth \(x\), score \(S=U-L+20[(L-x)_++(x-U)_+]\). Lower is better.

Require for W=.25 on primary queries:

1. **Marginal calibration.** Coverage [.87,.93], each tail [.02,.08], absolute tail difference ≤.03. Require these jointly in the aggregate and at least two seeds.
2. **Heterogeneity.** Each setting-by-visit aggregate and each marginal n has coverage [.84,.96] and absolute tail difference ≤.06.
3. **Usefulness.** Mean width ≤ flat and mean score ≤.95 × flat, with score improvement in at least two seeds. Report score relative to W=.02 separately, without selection.

Passing all supports approximate early 90% calibration on this generator, with three-seed screening uncertainty. Excess coverage with balanced tails suggests excessive dispersion. Persistent below-side excess suggests location or posterior-shape error. Shared flat failures implicate the common likelihood/tempering; additional fired-only failures implicate borrowing. Avoid global narrowing when conditional undercoverage coexists. Score failure limits usefulness even if coverage passes.

**Cost inferred:** 48 jobs, approximately 5–7 minutes with five workers. The historical s06 1-D block took 4m01s at horizon three.

###### 4. PlantSim — wait for data

**Computed** from existing v5.8 veto posteriors, eligible \(n\le6\), nominal 95%:

| Level | R4 coverage / PIT | R20 coverage / PIT |
|---|---|---|
| 5 | .904 / .707 | .765 / .783 |
| 10 | .760 / .505 | .740 / .626 |

At 10, R4 has nearly balanced misses (.118/.122), suggesting insufficient dispersion. At 5, directional bias dominates.

**Inference:** document these diagnostics now. Fresh redraws would add little independent evidence. Preserve v5.7’s stopping rule and reserve the joint evaluation for new panels.

No files changed or studies launched.

**Action.** Adopted as v5.9 (docs/notes/v59_spec.md). PlantSim waits for the requested data.


## 17. code review of v5.9 (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 .venv/Scripts/python -m calib.recall.test_v59` and read the smoke; never seeds 1100-1102).

HEAD on recall-v5.2 implements docs/notes/v59_spec.md, the v5.9 1-D calibration audit you froze in consultation 16 (docs/notes/astra_consults.md):
figs/recall/logs/s09_v59_run.sh (48 jobs, --horizon 6), calib/recall/summarize_v59.py, calib/recall/test_v59.py. An independent review verified, by hooking the filters
in real runs, that lo_local/hi_local and distance.lo/hi are Q05/Q95 of the right posteriors (flat-only prior; W = run's W over the retained entries), ~0.90 mass at 1024
particles, matching to borrow records exact, horizon 6 leaving n <= 3 records identical, every measure recomputed by loops; it flagged that reading 2's small cells
(54 primary queries per seed, correlated within segments) make +/-0.06 only ~1.5-2.5 SE, so a calibrated prior can fail reading 2 by chance (10 of 26 conditions failed on
the one-seed smoke). Smoke: /private/tmp/claude-501/s/202570774666/scratchpad/v59_smoke.

Find anything that would make the audit wrong or its verdict misleading relative to your design; and say whether reading 2's power problem should change the frozen
design before the run (e.g. pooling cells), or be handled only in interpretation. Ranked list with file:line, or say ready to run. At most 400 words.
````

### Answer

**Ready to run the frozen design.** No defect found that changes the three formal readings. Two issues worth addressing, ranked by importance.

1. **Medium — The interpretation aids can misattribute failures.** `calib/recall/summarize_v59.py:526–536,592–603`. The “shared by flat” flag compares failed metric names, discarding direction. Opposite coverage errors could therefore count as shared. The “only where it fires” flag compares selected populations without checking flat on those same fired queries. In the smoke, fired queries span eight settings and nonfires only six. Use direction-matched failures and paired fired-only comparisons against flat before attributing an error to borrowing. The smoke actually supports additional borrowing-induced asymmetry on that comparison (signed tail difference .0680 versus flat’s .0123). These flags have no formal verdict role.

2. **Low — Estimate validation is incomplete.** `calib/recall/summarize_v59.py:193–200,270–275` and `calib/recall/summarize_v56.py:242–243,362–363`. Flat and nonfiring original are checked through absolute errors. An estimate reflected across the truth would pass. Check their estimates directly against local. I verified all 9,804 corresponding eligible smoke comparisons agree exactly.

**Reading 2 — retain it unchanged.** Pooling would weaken the specific protection against conditional miscalibration that motivated the audit. In the smoke, P first visits cover .7222 while P overall covers .8502. The distinction matters.

For scale, under ideal independent outcomes with probabilities (.05, .90, .05), exact multinomial enumeration gives a **3.1%** chance of failing either reading-2 condition in one 162-query cell. With perfectly correlated triples and otherwise independent segments, that rises to **27.7%**. Actual dependence is more complicated. The smoke’s 10/26 failures cannot estimate this false-failure rate.

A reading-2-only failure should withhold the calibration claim while leaving the cause unresolved. Report magnitudes, directions and seed consistency. Reserve stronger conclusions for independent replication with more seeds.

**Verification:** Independently recomputed 3,024 summary values across 4,416 smoke queries without discrepancies. The test suite was blocked by Matplotlib’s writable-cache requirement and the approval request failed. No files changed or study seeds run.

**Action.** Study launched from 95f6b82 with reading 2 unchanged. Both findings (interpretation flags, estimate checks; no verdict role) fixed in the summary.


## 18. diagnosis of v5.9 (2026-12-21)

### Question

````
Decision question, read-only (no file changes; reading JSONs and small computations fine; no new study runs).

v5.9 (your consultation 16 design; results figs/recall/s09/v5.9/tables.md, summary.json, entry in docs/notes/recall_versions.md) gives no calibration claim:
(0.45, 0.25) early coverage 0.949 with tails 0.044 below / 0.007 above; flat 0.978 with 0.017 / 0.005; at n = 4..6 every rule 0.957-0.965 with above-tail ~0.001;
revisits have zero upper misses. Borrowing adds below-side misses where it fires (paired +0.045). Usefulness passes (width half of flat's, score -45 %).

Diagnose before designing (simple causes first): why does the common filter over-cover and almost never miss above? Candidates to check against the screen code
(calib/recall/quick_theta_screen.py and the 1-D generators): the truth on a grid / boundary of the prior box (truth near the upper bound so the interval cannot miss above?),
the s2 floor or tempering (cov-len:4) inflating spread, particle quantiles of a discretised theta, the stream design (e.g. levels drawn so that the truth sits at the top
of the support), a reflection or clipping. Compute what you can from the saved records (e.g. where truths sit in the prior box; misses by truth level; width vs level).
Then: is there a non-rescue next round that would fix or explain it (e.g. a tempering / floor ablation as a pre-specified audit on fresh seeds 1110-1112, or a
boundary-aware interval), with frozen readings? Rank it against waiting for PlantSim data. At most about 700 words; mark computed vs inferred.
````

### Answer

**Decision: keep v5.9’s no-calibration conclusion.** The strongest explanation is excessive likelihood dispersion combined with directional error from partial-window projection. I would authorize one explanatory audit while awaiting PlantSim, with no method selection.

###### 1. Computed — simple causes first

I recomputed the v5.9 aggregates from the saved steps and reproduced the reported numbers.

**Boundary and discretisation are unlikely explanations.** The prior is uniform on [0, 3]. Across the 6,624 early queries, truths range from 1.124 to 2.790, with median 1.804. Revisit truths range from 1.292 to 2.380.

Early diagnostics below are pooled query counts, unlike the equally weighted headline aggregates. B/A means truth below/above the interval.

| Truth | Queries | Flat B/A | Flat width | W=.25 B/A | W=.25 width |
|---|---:|---:|---:|---:|---:|
| <1.5 | 1,046 | 15/8 | 1.161 | 87/5 | 0.507 |
| 1.5–2 | 3,332 | 63/8 | 1.190 | 75/6 | 0.502 |
| 2–2.5 | 2,150 | 33/8 | 1.340 | 29/11 | 0.560 |
| ≥2.5 | 96 | 0/2 | 1.502 | 1/3 | 1.043 |

The generator defines truth by full-domain squared-error projection on a 0.001 grid. The filter uses weighted quantiles of 1,024 particles, with continuous truncated-normal motion and uniform jumps. No endpoint ties occurred. No upper endpoint was within 0.0005 of truth, even including batches 4–6. Generator reflection is inactive. Clipping safeguards the truncated transition.

**The floor itself looks minor.** Across 48 distinct streams, the median of stream medians of \(s_t^2/0.04\) is 6.19. Every stream’s fifth percentile exceeds one. The floor therefore binds infrequently.

###### 2. Computed — a stronger explanation

I reconstructed input-window locations from the existing design seeds, checking against saved batch sizes and widths. No filters were rerun.

| Early window history | Queries | Flat B/A | Mean width |
|---|---:|---:|---:|
| Any full window | 2,302 | 10/16 | 0.389 |
| Partial only, includes [0.25,0.75] | 2,214 | 99/4 | 1.270 |
| Partial only, excludes [0.25,0.75] | 2,108 | 2/6 | 2.133 |

At batches 4–6 the corresponding partial-only counts are **191/4 versus 2/1**.

Using the saved staircase parameters, I also calculated the noiseless projection separately on each input window. Across all 237 eligible seed-by-stair levels, the middle window shifts the optimum **upward every time**, median +0.120. The right window shifts it downward every time, median −0.024.

###### 3. Inferred — mechanism

The [particle likelihood](calib/recall/theta_fuse_pf.py) uses

\[
\log L_t=-\frac{\alpha_t\,\mathrm{SSE}_t}{2s_t^2},
\qquad s_t^2=\max(0.04,\min\mathrm{SSE}_t/N_t).
\]

Structural simulator discrepancy enters the residual scale. That scale need not represent sampling uncertainty around the full-domain projection. Half windows additionally receive \(\alpha=1/16\). Motion SD 0.05 also exceeds the observed 95th percentile of within-segment truth increments, 0.007.

Even full-window flat at \(n=1\), before motion or tempering, covers 534/541 (98.7%). Thus tempering alone cannot explain overcoverage. Middle-window projection supplies a convincing directional mechanism. Borrowing compounds it, particularly at low truths.

###### 4. Proposed frozen audit

Seeds 1110–1112, eight settings, both phases, fixed W=.25 and flat. Cross existing `--lam 1` / `0` (discrepant / correct simulator) with `--kappa cov-len:4` / `cov-len:0`, retaining the floor. Add one `nofloor` control at the original configuration. 120 jobs.

Freeze these explanatory readings, requiring aggregate agreement and the same direction in at least two seeds.

- **Tempering:** removing it reduces partial-only early flat width ≥20% and coverage ≥0.02.
- **Discrepancy:** removing discrepancy reduces full-window \(n=1\) excess coverage ≥0.03 and middle-window \(n=1\) signed tail imbalance ≥0.03 at K=0.
- **Floor:** negligible if original versus nofloor changes aggregate coverage <0.01 and width <5%.

Report all arms, including failures, and retain v5.9’s calibration and usefulness criteria unchanged. No winner selection, global narrowing or boundary correction.

**Priority:** fresh PlantSim panels first, this audit second while waiting, further synthetic tuning last. The audit can explain a failure independently of rescuing the method.

No files changed or studies launched.

**Action.** Adopted as v5.10, an explanatory audit (docs/notes/v510_spec.md).


## 19. code review of v5.10 (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 MPLCONFIGDIR=/private/tmp/claude-501/s/202570774666/scratchpad/mpl .venv/Scripts/python -m calib.recall.test_v510`
and read the smoke; never seeds 1110-1112).

HEAD on recall-v5.2 implements docs/notes/v510_spec.md, the explanatory audit from your consultation 18: figs/recall/logs/s10_v510_run.sh (120 jobs), calib/recall/summarize_v510.py,
calib/recall/test_v510.py. Smoke (seed 999): /private/tmp/claude-501/s/202570774666/scratchpad/v510_smoke. An independent review found nothing serious and noted:
lam changes the stream number (no common particle draws across lam; data, inputs, noise and theta* are common; measured effect on reading 2 sd ~0.003-0.011, not cheap to
avoid without screen changes); the two-seed rule is per condition not joint; reading 2's full-window n = 1 condition rests on the four H settings (one H_nr10 query moves a
seed by 0.025; smoke 0.053 vs limit 0.03); reading 3 near-vacuous at lam 1 (floor rarely binds), binds on >half the batches at lam 0; "partial-side" pools [0, 0.5]
(projection shift median -1.43 at lam 1) with [0.5, 1] (-0.02).
Find anything that would make the audit wrong or misleading relative to your design; say whether any of the noted points should change the frozen design before the run
(e.g. split partial-side, joint seed rule, report the floor at lam 0), or be handled in interpretation only. Ranked list with file:line, or say ready to run. At most 400 words.
````

### Answer

**Ready to run.** Keep the 120 jobs, five arms, thresholds and per-condition seed rule frozen. I found no error affecting the numerical decisions, but four reporting issues deserve attention.

1. **Reading 2 needs a narrower interpretation** — `calib/recall/summarize_v510.py:389–397`, `calib/recall/multiregime.py:578–633`. The λ intervention changes both projection bias and residual dispersion. It cannot identify their separate contributions. Moreover, H and H_stairs80 share input and noise draws. In the smoke, their full-window coverage reductions were 0.100 and 0.1125, while both shorter settings contributed zero. Report all four contributions and treat a borderline aggregate cautiously. Keep the existing particle streams.

2. **Split partial-side descriptively** — `calib/recall/summarize_v510.py:215–226`. I independently reconstructed the smoke windows. At λ=1, K=0, n=1, equally weighted flat coverage was **0.309 left versus 0.888 right**, with signed imbalances +0.198 versus −0.112. Pooling conceals substantial heterogeneity. Add left-only, right-only and mixed-side diagnostics without changing any reading.

3. **Correct the Markdown and statistical labels** — `calib/recall/summarize_v510.py:351–372,400–402,444–454`. Unescaped absolute-value pipes break all twelve reading-3 table rows. Reading 1’s paired width statistic is relative despite the caption promising A−B (smoke 0.7942 versus 1.3769). Also clarify that two seeds need positive reductions per condition, even if different seeds qualify. Keep that rule and optionally report joint counts.

4. **Scope the floor conclusion** — `calib/recall/summarize_v510.py:398–405`, `calib/recall/quick_theta_screen.py:545–558`. Reading 3 legitimately tests the original configuration. Report floor activity at both λ values descriptively. Every λ=0 smoke stream had median scale ratio 1, versus 3.62–9.18 at λ=1. The saved `below` statistic uses 0.25, so it cannot measure floor activation directly. No additional arm needed.

I independently reproduced all 400 all-visit smoke aggregates and ten aggregate conditions. The test module was blocked by Matplotlib’s writable-cache requirement. No files changed or study seeds run.

**Action.** Study launched from 26c2b4b unchanged; the four reporting points fixed in the summary only (no reading changes).


## 20. after v5.10 (2026-12-21)

### Question

````
Decision question, read-only (no file changes; reading JSONs and small computations fine; no new study runs).

v5.10 (your consultation 18 design; figs/recall/s10/v5.10/tables.md, summary.json; entry in docs/notes/recall_versions.md): all three explanatory readings met.
Tempering removal narrows partial-only flat intervals 76-79 %; at lam 1 coverage collapses (0.969 -> 0.519), at lam 0 only 1.000 -> 0.935. Discrepancy removal (cov-len:0)
cuts full-window n = 1 excess coverage 0.096 -> 0.039 and partial-mid imbalance +0.676 -> -0.030. Floor negligible. (0.45, 0.25) early: l0k0 coverage 0.898, tails
0.048 / 0.054, but its score 0.131 is worse than flat's 0.116; l1k4 (v5.9 config) 0.952, 0.044 / 0.005, score 0.72 vs flat 1.27.

So tempering is compensating for discrepancy-driven projection shift, and with discrepancy the target theta* (full-domain projection) is not what a partial window
estimates. Decide the next round of the loop concretely:
1. Is there a principled fix for discrepant partial windows (e.g. window-specific discrepancy variance / a modular or power likelihood calibrated by a criterion fixed in
   advance, a known-projection-shift correction, or redefining the target per window), testable as a pre-specified round on fresh seeds (1120-1122) with frozen readings
   against v5.9's criteria? Or is the honest conclusion to report intervals as conservative under discrepancy and stop tuning 1-D?
2. Why does recall lose to flat on score at l0k0 (correct simulator, no tempering)? Is borrowing miscalibrated there (W 0.25 too strong once the likelihood is sharp),
   and does that matter for the method's claim?
3. Does this change anything for PlantSim (real data, discrepancy present, half windows?) or the data request?
Give a frozen design for the recommended round (arms, seeds, readings, limits, what it can claim), or a stop. At most about 700 words; mark computed vs inferred.

My own diagnosis for question 2 (computed from figs/recall/s10/v5.10/tables.md, l0k0 aggregate by window/visit/n): recall's score loss is concentrated at FIRST visits,
n = 1: coverage 0.824 vs flat 0.930, score 0.186 vs 0.138, misses above 185 vs 61 (pooled). At n = 2 it is almost gone (0.108 vs 0.106), n = 4..6 identical; revisits
recall wins (0.115 vs 0.119). So it looks like first-visit wrong borrowing (the problem v5.8's veto targets) showing up once the likelihood is sharp. Consider whether the
v5.8 veto should be part of the next 1-D round under l0k0 / l1k0 (it narrowly failed 1-D adoption under the v5.9 configuration l1k4).
````

### Answer

**Decision — stop tuning the 1-D discrepancy likelihood. Authorize one final, frozen v5.11 screen of the v5.8 veto under sharp likelihoods.** Keep the existing 1-D default and PlantSim data request unchanged.

##### 1. Discrepant partial windows

**Computed.** Under `l1k4`, early recall coverage is .982 with a full window, .921 on partial-middle windows and .997 on right-only windows. Partial-middle misses are 159 below versus 1 above. Under `l1k0`, left-only flat coverage is .284 versus .906 right-only.

There is also relevant prior evidence. The [v4.3 held-out experiment](docs/notes/recall_versions.md#L540) already tested a history-estimated projection-bias likelihood weight. It improved MAE in six of seven conditions but worsened `pw25`, with substantial individual first-visit failures.

**Inferred.** A window-specific variance or power can accommodate uncertainty about projection bias. It cannot generally correct its signed location error. Two physical curves identical on the observed window can have different full-domain projections. Recovering the latter requires assumptions or information about the unobserved domain.

A principled extension would model the **signed, correlated projection shifts** across windows using independent full-domain calibration data. The generator supplies an oracle version, whose success would establish little about operational feasibility. Redefining \(\theta^*\) per window changes the scientific target and complicates historical borrowing.

Report `l1k4` as **useful, marginally conservative, conditionally heterogeneous and directionally miscalibrated**. Retain the full-domain target. The discrepancy intervention changes residual dispersion and projection bias together, so their individual contributions remain unidentified.

##### 2. Why `l0k0` loses

**Computed from the saved v5.10 JSONs**, using v5.9 aggregation. Your first-visit diagnosis holds, with an important refinement.

| First visits, \(n=1\) | Flat score | Recall score |
|---|---:|---:|
| Four no-reuse settings | .1341 | .2321 |
| Two staircases | .1437 | .1371 |
| All eight settings | .1379 | .1860 |

The staircases account for **105 of 124 additional upper misses**, yet improve mean score. The four no-reuse settings account for 112% of the aggregate early score deterioration, offset by gains elsewhere. Their six-observation first batches alone account for 65% of the total deterioration.

Across first visits at \(n=1\), borrowing saves .0136 in width but adds .0617 in miss penalties.

**Inferred.** This supports harmful borrowing when history is misleading and the batch is small. W=.25 assigns 75% prior mass to history. The evidence implicates that borrowing design, without identifying W itself as the cause. The revisit benefit survives. The defensible claim is conditional benefit from recurrence, with a negative-transfer risk under novelty.

One caution about the veto's prospects. **Computed:** even an oracle choosing the lower-scoring saved interval at every first-visit \(n=1\) query, leaving everything else unchanged, achieves .9528 times flat's overall score, narrowly failing v5.9's .95 requirement. At `l1k0`, an oracle choosing whichever interval covers truth achieves at most .648 coverage.

##### 3. Frozen v5.11 design

- **Runs:** seeds 1120–1122, eight settings, both phases, 1024 particles, floor, horizon six. `l0k0` primary, `l1k0` diagnostic. **48 jobs.**
- **Rules:** flat, fixed (.45, .25), unchanged v5.8 veto (`mix:log:0` weight strictly above ⅓), W=.02 MAE reference.
- **Primary mitigation reading:** at first visits \(n=1\), eliminate at least half the fixed rule's positive aggregate score excess over flat, improve upon fixed in at least two seeds, and achieve coverage ≥.84. Retain at least two-thirds of fixed's positive early revisit score gain in H/P combined, otherwise require nonnegative gain.
- **Calibration and usefulness:** apply [v5.9 readings 1–3](docs/notes/v59_spec.md) unchanged to both configurations. Report veto counts, harmful and beneficial matches blocked, score decomposition by setting, batch size and visit. Preserve v5.8's MAE adoption checks.
- **Limit:** mitigation alone supports a narrow negative-transfer claim. All v5.9 readings are required for the calibration-and-usefulness claim. No threshold search, rescue variants or reversal of the original `l1k4` verdict. Stop afterward.

##### 4. PlantSim

**Verified:** [dim_real.py](calib/recall/dim_real.py#L89) uses no input windows, \(\alpha_t=1\). Its target is labelled CustomerLbd. Emulator discrepancy remains relevant, but the synthetic half-window mechanism does not directly transfer.

Keep the PlantSim veto and [3,600-row request](docs/notes/plantsim_data_request.md). Reserve fresh panels for the joint correction × veto evaluation. Preserve v5.7's stopping rule on existing rows.

No files changed or studies launched.

**Action.** 1-D discrepancy-likelihood tuning stops; v5.11 (veto under sharp likelihoods, final 1-D screen) specified in docs/notes/v511_spec.md.


## 21. code review of v5.11 (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 MPLCONFIGDIR=/private/tmp/claude-501/s/202570774666/scratchpad/mpl .venv/Scripts/python -m calib.recall.test_v511`
and read the smoke; never seeds 1120-1122).

HEAD on recall-v5.2 implements docs/notes/v511_spec.md (your consultation 20): figs/recall/logs/s11_v511_run.sh (48 jobs: l0k0, l1k0 x 8 settings x 1120-1122; one
configuration per arm with --borrow flat original wflat:0.02 mix:log:0, so W 0.02 has MAE only, no intervals), calib/recall/summarize_v511.py (veto via v5.8's compose),
calib/recall/test_v511.py. Smoke seed 999: /private/tmp/claude-501/s/202570774666/scratchpad/v511_smoke, summary in v511_sum. An independent review recomputed everything
from raw JSONs and found nothing serious. Points to rule on before launch:
(a) In l0k0 the veto blocked 0 of 840 early revisits, so reading 2 there only tests the sign of the fixed rule's revisit gain (v5.10 seeds +0.0047, smoke -0.0015);
equal negative gains -> not met (code: veto gain >= (2/3) max(0, fixed gain)). Confirm this interpretation, to be written into the spec as amendment 1 before launch.
(b) Reading 1's premise S_fixed > S_flat made an explicit condition (not met if false).
(c) Calibration claim uses the veto's v5.9 readings in l0k0 only; l1k0 reported. Lenient vs "both configurations".
Find anything else that would make the screen wrong or misleading. Ranked list with file:line, or say ready to run. At most 350 words.
````

### Answer

**Ready to run after Amendment 1.** No launch-blocking defect found. Ranked findings and rulings:

1. **Claim scope (c)** — `docs/notes/v511_spec.md:20–22`, `calib/recall/summarize_v511.py:551–566`. Accept the primary-only interpretation because consultation 20 explicitly designated `l1k0` diagnostic. Freeze the distinction explicitly. Mitigation plus all three v5.9 veto readings in `l0k0` supports a calibration-and-usefulness claim **limited to the correct simulator**. A claim spanning both configurations requires `calibration_both`. Fixed remains a comparator. At lines 611–612, clarify that “also in l1k0” concerns the v5.9 readings alone.

2. **Aggregation can reverse the apparent conclusion** — `summarize_v511.py:416–418,692–709`. The blocked-score table correctly pools queries, whereas the readings weight settings equally. In smoke `l1k0`, early first-visit veto-minus-fixed score is **−0.0011 pooled versus +0.0511 equally weighted**. Label the pooled net explicitly as descriptive. Use the decomposition for claims.

3. **Revisit retention (a)** — `summarize_v511.py:506–516`. Confirmed. With zero blocks, reading 2 reduces to nonnegative fixed gain within tolerance. Equal gains of −0.001549 fail. Equal positive gains pass, as does zero. Describe a pass with zero blocks as preservation by identical decisions, without attributing an improvement to the veto.

4. **Positive-excess premise (b)** — `summarize_v511.py:494–502`. Correct. Require `S_fixed > S_flat + 1e-9`. Suppress “share removed” when the premise fails. Currently a negative denominator can produce a misleading positive fraction.

5. **Minor reporting issue** — `summarize_v511.py:601–603`. The smoke report says “three seeds” despite containing one. Derive this from `len(seeds)`.

I independently recomputed interval metrics, MAEs, reading 4 quantities and score decompositions from all 16 smoke JSONs. They agree. Launcher syntax passed. The sandbox blocked the Python tests at Matplotlib initialization. No files changed or study seeds run.

**Action.** Rulings written as amendment 1 of docs/notes/v511_spec.md before launch; reporting points 1, 2, 4, 5 fixed in the summary (no reading change).


## 22. what is left without new data (2026-12-21)

### Question

````
Decision question, read-only (no file changes; reading files fine; no new study runs).

v5.11 is done (figs/recall/s11/v5.11; entry at the end of docs/notes/recall_versions.md): the veto does not mitigate first-visit loss under sharp 1-D likelihoods
(removes 3 % of the excess; at n = 1 it blocks 83 of 1315 matches, 36 beneficial vs 35 harmful). Per your consultation 20, 1-D tuning stops. PlantSim keeps the veto and
waits for the 3,600-row request (docs/notes/plantsim_data_request.md), reserved for the joint correction x veto evaluation.

The owner asked for a continuous research loop until the goal is met or only new data can move it. Decide:
1. Is there any remaining round worth running WITHOUT new data that is not a rescue of a closed verdict (e.g. preparing and freezing the joint PlantSim evaluation's
   code and spec now so it runs the day data arrives, tested on emulator-generated panels; a power analysis for the 3-panel design; anything on the recall method's
   theory)? Rank by value; give a frozen design for the top one, or say the loop should pause.
2. What should the consolidated write-up of v5.5-v5.11 state as the current, defensible claims and non-claims of the recall method (1-D and PlantSim), in a few lines?
At most about 600 words; mark computed vs inferred.
````

### Answer

**Decision (inferred) — one worthwhile round remains. Freeze and validate the joint PlantSim evaluation, then pause the research loop until the fresh data arrive.** The empirical goal remains unmet, but further tuning on existing evidence would weaken the credibility of the eventual result.

##### 1. Remaining work, ranked

**1. Prepare v5.12, the prospective joint evaluation.** Highest value. This preserves independence and makes the experiment executable upon delivery.

**2. Write a short theoretical limitations section.** Conditional on the selected history \(H\), the exact-filter veto at \(W=.25\) accepts borrowing whenever
\[
Z(H)/Z(U)>1/3.
\]
Consequently, even equally predictive history and flat priors permit borrowing. The veto detects sufficiently strong conflict. It offers no guarantee of improved estimation loss. Moreover, retrieval already uses the observed prefix, limiting a conventional Bayes-factor interpretation. This explains why usefulness and negative-transfer protection are distinct claims.

**3. Document statistical resolution.** With three independent panels, even unanimous improvement gives a minimum two-sided exact sign-flip \(p=0.25\) (computed). Ten redraws per panel improve estimation within panels but supply no additional independent replication. A detailed power simulation would depend on presently unknown between-panel variability. Retain the 3,600-row request for limited replication and the 36,000-row recommendation for stronger level-specific validation.

###### Frozen v5.12 design (recommended)

- **Data.** Seeds 1090–1092, one fresh panel each, ten paired splits, IDs 500–529. Preserve v5.7's rotating 20 labelled calibration rows per upper level, 180 screening rows per level, leave-one-level-out assembly and common random numbers.
- **Arms.** Real replay and monotone streams at 4 and 20 rows, synthetic replay controls at both sizes. Six correction versions as in v5.7. Cross correction off/on with fixed borrowing/veto, retaining matched flat and \(W=.02\) references. Recompute veto evidence under each correction. **1,080 jobs** by construction.
- **Decision.** Require unchanged [K1–K7](docs/notes/v55_spec.md#L41) comparing corrected versus uncorrected veto, and unchanged [v5.8 readings 1–4](docs/notes/v58_spec.md) comparing corrected retrieval rules. All must pass. Report the paired correction × veto interaction and absolute first-visit excess alongside ratios.
- **Boundary.** Keep [1,30]. All levels determine operational MAE. Calibration covers 5–25 with levelwise reporting. Require reading 3 independently without 30 before claiming broad first-visit protection.
- **Preparation only.** Test on independently generated emulator panels with development seeds, including zero and known injected correction. Verify panel isolation, disjoint calibration, pairing, assembly, and verdict logic. Freeze code, specification and manifest before delivery. Synthetic performance cannot change thresholds.

**Verified in code:** [dim_real.py](calib/recall/dim_real.py#L397) currently assumes the historical duplicate, lacks panel-specific residual caching and excludes cross-fitted monotone P20. These are genuine preparation tasks.

##### 2. Consolidated write-up

**Computed findings.** In the known-boundary, theta-only screens:

- **1-D:** Fixed recall (\(\epsilon=.45,W=.25\)) improves early estimation and interval usefulness under the default discrepancy/tempering configuration. Nominal 90% coverage is .949, tails .044/.007, interval score .757 versus flat 1.370. Tempering protects against discrepancy-driven undercoverage. Under sharp correct likelihoods, first-visit negative transfer persists despite the veto.
- **PlantSim:** Both corrections failed their safeguards despite substantial accuracy improvements. Tightening \(\epsilon\) failed. The veto passed all four retrieval readings, retaining revisit gains of .099/.032 minutes, but 97% of its first-visit improvement came from 30 minutes.

**Important reporting correction.** The v5.11 split of 36 beneficial versus 35 harmful concerns MAE. By interval score, the [83 blocked matches](figs/recall/s11/v5.11/tables.md#L390) comprise 55 harmful, 22 beneficial and six ties. Accepted matches retain .0460 of the .0475 score excess.

**Defensible inference.** Recall offers conditional benefits under recurrence. Neither general negative-transfer protection nor calibrated uncertainty is established. PlantSim's veto remains a screening-supported choice on reused rows. Joint effectiveness awaits independent evaluation.

No files changed or studies launched.

**Action.** v5.11 entry corrected (blocked matches by score); v5.12 preparation specified in docs/notes/v512_spec.md; the loop pauses after it until the data arrive.


## 23. review of the v5.12 preparation (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 MPLCONFIGDIR=/private/tmp/claude-501/s/202570774666/scratchpad/mpl .venv/Scripts/python -m calib.recall.test_v512`
(about 2 min); dev runs only with dev seeds; never seeds 1090-1092 or ids 500-529).

HEAD on recall-v5.2 implements the preparation deliverables of docs/notes/v512_spec.md (your consultation 22): calib/recall/panels_v512.py (loader, checks, manifest,
dev-panel generator), calib/recall/summarize_v512.py, calib/recall/test_v512.py, figs/recall/logs/s12_v512_run.sh, opt-in changes to dim_real.py, dim_screen.py,
summarize_v57.py, summarize_v58.py (default paths proven bit-identical), workdoc section "v5.12 preparation". An independent review recomputed the decision from raw
JSONs (agrees), found only small guard / loader issues (fixed), and ran a dev set at noise 0.03 with injected correction 0.025 (tau 0.0028-0.0036 like v5.7's real
data): passes end to end; at noise 0.10 the dev "real" arms behave like synthetic controls and fail reading 1 R4. Dev sets: scratchpad/v512_smoke_zero, v512_smoke_inj,
rev512/lown_runs. Decisions taken: physical-overlap check over all modes; 180 screened rows at 5/10 min (20 never read); t unique within (panel, level); CSV and manifest
committed at freeze with -text attributes, frozen code tagged first.
Is the prepared evaluation faithful to your consultation 22 design and ready to freeze (tag) pending data? Anything that would make the future verdict wrong or
misleading? Ranked list with file:line, or say ready to freeze. At most 400 words.
````

### Answer

**Faithful to consultation 22. I’d fix two validation gaps before tagging.** No change to the experimental design or thresholds is warranted.

1. **Medium — Duplicate CSV headers silently accepted.** `calib/recall/panels_v512.py:122–125,154–158`. Pandas renames duplicate columns before the uniqueness check. I reproduced this with two `NetRevenue` columns, the first containing zeros. All checks passed and all three panels used the zeros, ignoring the genuine responses. Validate the raw CSV header before pandas parsing and add a regression test.

2. **Medium — Inconsistent coverage can reverse the verdict.** `calib/recall/summarize_v58.py:268–279`, `summarize_v512.py:318–321`. In memory, I changed only original’s `cov[24]` from 1 to 0 in `R20_s1391_k950_V20.json`. The saved interval [19.530112, 20.486483] plainly covers 20. Validation accepted it, K7 coverage change became −0.1111, and the low-noise dev verdict flipped from pass to fail. Check coverage against saved quantiles and truth, allowing for six-decimal rounding.

3. **Low — Freeze provenance.** `figs/recall/logs/s12_v512_run.sh:91,133–140`, `panels_v512.py:368–381`, `summarize_v512.py:209–223`. A clean later code revision can resume earlier JSONs. Verification ignores the recorded physical-file digest, and the summary accepts altered prior bounds and noise settings. Compare relevant code and emulator artifacts against the frozen tag, allowing the subsequent data commit. Validate `[1,30]` and both 0.10 noise settings explicitly.

4. **Low — Development reporting.** `summarize_v512.py:125–129,559–566`. The low-noise development report declares confirmation on fresh panels and describes ten splits despite using one. Give development verdicts distinct wording and derive the split count.

**Verified:** All 324 development JSONs re-summarized in BRPC with the reported verdicts. All 69,984 saved query intervals agreed with their coverage flags. The low-noise pass correctly denies broad protection. Its veto borrowed on 0/180 real early first visits, and 30 minutes accounted for 90.0% of reading 3’s improvement.

The overlap, row allocation, time-index and tag-before-data decisions are sound. No files changed or study seeds or IDs run.

**Action.** All four points fixed before tagging the frozen code.


## 24. generated data while waiting for PlantSim (2026-12-21)

### Question

````
Decision question, read-only (no file changes; reading files and small computations fine; no new study runs; never seeds 1090-1092 or split ids 500-529).

State: v5.12 (joint correction x veto evaluation) is frozen (tag recall-v5.12-frozen) and waits for 3,600 fresh PlantSim rows; its code, thresholds and data request must
not change. 1-D tuning is closed (docs/notes/recall_status_v511.md, consultations 20-22). In consultation 22 you said the loop should pause after v5.12's preparation.
The owner now asks: what is worth doing before the new data arrive, and can DATA GENERATION make better use of the old data? They also asked for a derivation of how the
retrieval threshold eps should depend on batch size (in progress separately: docs/notes/eps_batch_derivation.md, both error types, explaining why v5.6 found eps 0.2 better
at 4 rows and too strict at 20).

Candidate ideas to criticise (unverified; check them against the repo and data):
1. Semi-synthetic streams: emulator + a discrepancy fitted to the real physical residuals (as a function of theta and x) + resampled real residual noise. Would allow
   theta between the six levels, gradual drift, near-repeats that do not return exactly, any batch size; could test eps(n, b) and the veto away from the 30-min boundary.
2. factory_aggregated.npz (2000 simulator rows, integer theta 1-30, used to train the emulator): hold out some theta values, refit the emulator without them, use the
   held-out rows as streams with more levels.
3. Regrouping old real rows (physical_data.csv mode 1) into new level orders and segment lengths; first check how much the existing replay already does this.

Please answer:
A. For each idea: what question it can answer honestly, what it cannot (generated data inherit our assumed discrepancy and noise; the old rows were already seen by
   v5.3-v5.8), contamination risks (does idea 2 leak emulator training into the test? is the simulator noise-free / does it have replication?), and whether it duplicates
   existing replay arms. Any better way to use the old data that we missed?
B. Rank them, and give ONE frozen design for the most valuable round (seeds, generator, arms, readings with limits, what it may claim: exploratory / method-development
   only, never a substitute for v5.12), including how it would test eps(n, b) and the veto if that is the best use.
C. Which findings, if any, could legitimately change what we do after v5.12, and which must not.
At most about 800 words; mark computed vs inferred.
````

### Answer

**Decision (inferred) — keep the confirmation loop paused, but authorize one exploratory methods round.** The best use of the old data is to generate controlled retrieval comparisons while retaining measured responses. Finish the separate ε derivation first.

##### A. Ranking and evidence

###### 1. Idea 3, redesigned — controlled replay

**Verified.** [dim_real.py](calib/recall/dim_real.py) already implements substantial regrouping:

- Seeded, nonconsecutive level orders, four visits per level at 4 rows and two at 20.
- History-only, revisit-only and whole-level row permutations.
- Monotone controls, emulator responses and cross-fitted replay with different segment lengths.

More random permutations offer little. A controlled change in the number of eligible historical windows offers considerably more.

**Computed from the saved v5.6 JSONs**, early queries with history, ε=.20:

| Retrieval diagnostic | 4 rows | 20 rows |
|---|---:|---:|
| Mean same-level candidates per revisit | 14 | 1 |
| Same-level history admitted | 1550/1620 | 426/540 |
| First visits admitting history | 5/450 | 0/450 |

At 20 rows, all 114 missed same-level matches occur at 5 or 10 minutes. At 10 minutes only **1/90** survives.

More importantly, at \(n=3,b=20\), retaining 90% of same-level matches requires ε≥.3196, which admits history on 30/150 first visits. Thus even an \(n,b\)-specific scalar cannot simultaneously achieve 10% misses and 5% false admissions on these observations.

**Inference.** Batch size, candidate multiplicity and level-dependent fingerprint error are confounded. Separating them is worth doing.

###### 2. Idea 1 — semi-synthetic generation

Useful for controlled near-recurrence, drift, arbitrary batch sizes and failure mechanisms. It cannot establish real-world calibration or general protection.

**Verified.** The existing emulator-response controls already generate independent .10 Gaussian noise. The [v5.12 development generator](calib/recall/panels_v512.py) additionally supports injected correction and configurable noise.

A richer generator should fit standardized residuals, cross-fit by input combination, check interpolation by withholding entire θ levels, and resample centered out-of-fold residuals conditionally. Real residual SD ranges from .023 to .193 across levels. Treating that dispersion as independent measurement noise risks double-counting structured emulator error.

**Better overlooked resource — computed.** Mode 0 contains 1,200 observations along three sinusoidal cycles spanning 3–20 minutes, with 201 distinct θ values after rounding. **All 1,200 input vectors match mode 1 at the same time index.** This permits measured, paired response contrasts and an interpolation audit. Mode 0 was already explored in v4.4–4.5, and its quarter boundaries are artificial.

###### 3. Idea 2 — held-out simulator levels

**Computed.** The NPZ contains 2,000 distinct \((x,\theta)\) combinations, 34–70 rows per integer level. Only 157 rows lie inside the physical input box, at most 11 per level. The existing 1,600-row training split contains every level.

Using the frozen NN leaks training information. A genuine level holdout requires retraining the NN, transforms and error-scale estimation exclusively outside the held-out levels. Even then, a six-batch history at \(b=20\) requires 120 rows per level.

The code describes deterministic responses. The NPZ provides no replicated combinations to establish that empirically. The one duplicated mode-1 combination has identical revenue.

**Inference.** Useful for emulator interpolation and wider-domain stress testing, weak for physical retrieval evaluation.

##### B. One frozen exploratory design

**Proposed — matched-history retrieval audit.**

- **Seeds:** 2300–2302, ten redraws each. Separate experimental workspace. No correction.
- **Generator:** Deduplicate mode 1. For each level 5–25, draw six historical batches and three disjoint query batches, \(b=4,10,20\), nested across sizes. Compare one exact-level historical entrance against separately constructed single-entrance adjacent-level histories, both directions. Keep 30 as a separate diagnostic.
- **Multiplicity control:** At \(b=4\), use identical twelve-batch histories with one versus all seven eligible entrances.
- **Near-repeat diagnostic:** At 10 and 15 minutes, substitute paired mode-0 responses whose θ is .5–2 minutes lower. There are respectively 24 and 22 eligible rows, sufficient for one batch at every size. Score against actual batch-mean θ.
- **Rules:** Flat and ε=.20, .45, and the separately derived fixed \(\varepsilon(n,b)\), each with/without the unchanged v5.8 veto, \(W=.25\). Freeze the numerical schedule before drawing. The derivation file is absent from this checkout.

**Proposed readings.** At every \(n=1,2,3\) and batch size, test ≤10% missed exact matches and ≤5% adjacent-level admissions, before and after veto. Report feasible ε intervals without selecting new thresholds. Require early novel-level MAE ≤1.02×flat and retention of ≥⅔ of the positive .45 revisit gain. Report absolute harm, beneficial matches blocked, levelwise results and paired seed differences. Near-repeats are descriptive. No rescue variants.

##### C. What could change afterward

A persistent multiplicity effect could justify candidate-count-aware retrieval research. Overlapping distance distributions could justify abandoning scalar thresholds. Interior veto failures could motivate an independent near-recurrence study.

None can change v5.12, rescue earlier verdicts, reopen 1-D tuning or establish independent replication. Even a perfect exploratory result only prioritizes a subsequent prospective experiment.

No files changed or studies launched.

**Action.** One exploratory round, the matched-history retrieval audit (v5.13), after the eps(n, b) derivation has fixed its numerical schedule. v5.12 unchanged.


## 25. eps derivation review; v5.13 and v5.14 designs (2026-12-21)

### Question

````
Review, read-only (no file changes; small computations fine; never seeds 1090-1092 or split ids 500-529).

Part 1. Check the derivation docs/notes/eps_batch_derivation.md (HEAD): how the retrieval threshold eps should depend on rows per batch b, batches seen n and same-segment
candidate windows K. An independent review reproduced the distance definition (calib/recall/dim_screen.py:1061-1067), E D_n^2, the non-monotone S_L(b) and the fixed
schedule's bounds with its own code; wording was then corrected (v5.6 attribution depends on order; rates are per matched comparison; K = 1 cells have no margin; constants
are a calibration table for this plant, not a law). Find any remaining error in the maths, any overclaim, and say whether "one scalar eps(n, b, K) cannot protect
against wrong levels in general, so an outside check such as the veto is still needed" is justified. Is there a cleaner result worth stating (e.g. a proper two-sample
test statistic with the curve covariance, instead of a raw distance threshold)?

Part 2. Freeze the v5.13 design you proposed in consultation 24 (matched-history retrieval audit) using the note's schedule: confirm or amend arms, K = 1 vs 7 (at b = 20
K = 7 needs 240 history rows per level, more than the 200 that exist: what to do), readings and limits given the note's warning that 10 % / 5 % limits pass only about half
the time in 30 redraws even if the constants are exact, mode-0 near-repeats, seeds 2300-2302.

Part 3. The owner also asks to run the unchanged v5.8 veto on a PlantSim-like synthetic, to see when it works: multi-dimensional x from the real design, emulator responses
plus noise (known truth), levels away from the prior boundary, varying level separation (e.g. 1, 2, 3, 5 min) and b = 4, 10, 20. v5.8 already has emulator-response arms
at 5-min separation (E4 / E20: veto borrows wrongly 6/450 and 0/450 early first visits vs 194 and 113 for the original rule; revisit gains kept). Give a frozen v5.14
design (levels, streams, seeds, readings, limits, whether to add an injected discrepancy arm, what it may claim). Could v5.13 and v5.14 share one runner?
At most about 900 words; mark computed vs inferred.
````

### Answer

**Recommendation [I] — freeze both rounds as exploratory studies.** The scalar-threshold limitation is justified, with qualifications. The derivation identifies a useful calibration strategy, but does not establish its optimality or the veto’s safety.

[C] = computed or verified against HEAD `cc708f1`, saved records or the emulator. [I] = inference, derivation or proposed design.

##### 1. Mathematical review

**[C] The strongest correction concerns 25 versus 30 minutes.** In saved v5.6 R20 at \(n=3\), across all 60 revisits to those two levels, the largest same-level minimum distance is .04449 and the smallest wrong-level distance is .27807. They are readily distinguishable. The conflict arises because retaining 90% across **all six levels** requires .31961, admitting 30/150 first visits. The largest threshold satisfying 5% false admissions must be strictly below .28700.

Remaining issues in [the derivation](docs/notes/eps_batch_derivation.md):

- **[I] §§2–3.** Under Gaussian independent batches, the exact null distribution is \(2\sum_j\lambda_j\chi^2_{n,j}/n\), using eigenvalues of the covariance of \(\mu/\sqrt{64}\). The moment-matched single-window lower bound is
  \[
  \epsilon_{\rm lo}\approx\sqrt{2S_L\,\chi^2_{\nu n,.90}/(\nu n)}.
  \]
  The stated quantile misses the square root and normalization. For a single level this approaches its limit **from above**. Neither increasing ε with \(n\) nor the fitted \(c_K\) follows generally. Disjoint sampling without replacement also introduces covariance terms.
- **[I] §2.** The spectral noise-gain formula is an approximation for the nonlinear fitted curve. The posterior-width identity assumes independent posterior draws. Equal-noise simulation also removes structured emulator error, so it cannot isolate heteroscedasticity causally.
- **[I] §3.** The cost optimum assumes constant conditional gains and losses, equal floors in the displayed Gaussian formula, and an interior optimum. The exponential survival calculation is a simplified likelihood comparison, not a bound for the moving particle filter. “More batches do not help” exceeds the tested range.
- **[C] §7.** The binomial calculations check out at their assumed alternatives. However, 134 blocks give 81.5% power at 8% misses against 15%, falling to 68.0% at 9%. Relaxing the scientific target is optional.

**[I] Cleaner result.** Scalar feasibility requires an ε satisfying \(F_{\rm same}(\epsilon)\ge .90\) and \(F_{\rm adjacent}(\epsilon)\le .05\), for the appropriate minimum-distance distributions. Their ordering can reverse across levels. An additional safeguard is therefore justified. The veto itself accepts \(Z(R)/Z(U)>.5\), even when flat predicts better. Retrieval reuses the prefix. Setting ε by misses alone remains unproven.

For stationary segments, test the difference \(d\) of the two **average fitted curves**, using \(h\) historical batches:

\[
T=d^\top(C_{\rm current}/n+C_{\rm history}/h)^\dagger d.
\]

With known sampling covariances and independent Gaussian curves, the null law is chi-square with covariance rank degrees of freedom. Estimate covariance externally, regularize and calibrate selection jointly over windows. For safe admission, invert an equivalence test with a prespecified consequential separation. Failure to reject equality is insufficient.

##### 2. Frozen v5.13 [I]

- Seeds **2300–2302**, ten paired redraws each. Deduplicate mode 1. Reserve six historical and three query blocks of 20 rows per level, nesting smaller batches. Compare exact histories and each adjacent history separately, both directions, equally weighted over 5–25. Keep 30 diagnostic.
- **K=1** everywhere. At 4 and 10 also construct twelve historical batches using the unused ten rows of each historical block. Compare first entrance alone against all seven on the identical fully smoothed history. Keep natural six-batch controls. Omit real \(b=20,K=7\) entirely.
- Flat and .20, .45, [§6’s literal schedule](docs/notes/eps_batch_derivation.md#6-proposed-rule-and-the-fixed-schedule-for-the-matched-history-audit), each retrieval rule with/without veto, \(W=.25\). Recompute evidence for each selection. No correction.
- At each \(n=1,2,3\), report pre/post-veto misses and adjacent admissions against 10%/5%, feasible intervals, levelwise results and paired redraw uncertainty. Treat these as diagnostic targets, with no all-cell pass requirement. Operational readings per configuration, early MAE ratio ≤1.02 and exact-revisit gain ≥⅔ of positive unvetoed .45 gain, otherwise ≥0. Report absolute harm and beneficial matches blocked.
- **[C]** Mode-0 eligible counts are 24 and 22 at 10 and 15. **[I]** Reserve paired queries first, exclude their indices from history, substitute responses .5–2 minutes lower, score actual batch-mean θ, \(n=1\) only. Descriptive.

##### 3. Frozen v5.14 [I]

**[C] Important baseline:** all six E4 veto admissions harmed estimation, averaging 1.3875 minutes excess each. Five had \(\lambda<.5\). The first ratio was **1.0354**, already failing 1.02.

Use seeds **2400–2499**, one independent permutation/noise realization each. Draw without replacement from the 1,192 distinct real five-dimensional inputs. Generate standardized emulator responses plus independent Gaussian .10 noise. Pair inputs, noise and filter randomness across conditions.

- Midpoints 12.5, 17.5, 22.5 minutes, levels midpoint ± half-gap, gaps 1,2,3,5. Both directions, \(b=4,10,20\). Streams \(A_{12}B_{12}A'_6\), plus matched \(A_{12}A'_6\) controls. Seven entrances per closed segment.
- Flat, unchanged [.45/.25 veto](docs/notes/v58_spec.md), original and .45/.02 reference. Add paired diagnostic \(+.025h_{57}(\theta)\) discrepancy, without correction.
- Per midpoint/gap/b, require first ratio ≤1.02, revisit gain ≥⅔ of positive .02-reference gain, coverage loss ≤.02 versus original. Claim mitigation separately only with ≥.01 ratio improvement. Report paired seed intervals, firing, harm avoided/lost and results by \(n\).

**[C/I]** For 22 versus 23, emulator KL averages .13777 nats/row. Twelve rows provide 1.65 nats, below the 2.376 necessary for 90% acceptance versus 5% false acceptance even with known shared history. Some near-repeat failures are unavoidable.

**One runner, yes.** Share matched-history construction, filtering and diagnostics, with separate generators, manifests and verdicts. Neither study changes frozen v5.12 or establishes physical validation.

Read-only review completed using BRPC. No files changed or studies launched.

**Action.** Derivation note corrected; v5.13 and v5.14 specified (docs/notes/v513_spec.md, v514_spec.md) with one runner outside calib/ (the frozen v5.12 check covers calib/).


## 26. fallback simulator if PlantSim is unavailable (2026-12-21)

### Question

````
Decision question, read-only (no file changes).

The PlantSim data request (docs/notes/plantsim_data_request.md; for the frozen v5.12) may not be fulfilled: the model file DBCsystem_v3.spp and the licensed Windows software
(ProgID ...RemoteControl.24.4, calib/project2_plantsim.py, calib/PS_py.py) belong to a colleague, who suggests "just have the AI generate it". We are preparing a script
for that colleague to run. We will not use emulator output as v5.12 confirmation data.

Fallback if PlantSim never becomes available: write our own small discrete-event factory simulator (bicycle line as in docs/paper/Online_Bayesian_Calibration.pdf App. E.2:
assembly, cleaning (M1), inspection (M2), two buffers, (R, Q) inventory policy, customer inter-arrival theta, 10-day net revenue) as a separate, clearly labelled testbed,
with an imperfect emulator trained on its own runs.
1. Is it worth building, and what claim could it support that neither the existing 1-D generator, the emulator-response arms, nor v5.14's synthetic can? What could it never
   support?
2. How should "simulator vs physical" mismatch arise without us choosing the answer (e.g. a coarse simulator for the emulator and a finer one as the physical system, with
   processing-time variation, breakdowns, travel time), so discrepancy is structural, not an additive term shaped like our own correction h(theta)?
3. Should the v5.12 joint evaluation (correction x veto, unchanged thresholds) be run on it as a separately named study, and what would pass/fail mean? Calibration of the
   testbed to look like PlantSim (noise by level, separation of levels): allowed, or tuning?
4. A frozen minimal design (levels, rows, batch sizes, seeds, emulator training, verification of the simulator itself), ranked against waiting.
At most about 600 words; mark computed vs inferred.
````

### Answer

**Decision (inferred) — yes, build it if PlantSim availability remains uncertain.** Its scientific value is an independently executable test of calibration under mechanistic model misspecification. Keep the PlantSim request open and v5.12 frozen.

##### 1. What evidence would it add?

| Experiment | Source of discrepancy |
|---|---|
| Existing 1-D | Analytically specified response functions |
| Emulator-response controls | Independent observation noise |
| v5.14 | Emulator plus noise, optionally prescribed \(h(\theta)\) |
| Proposed factory | Queueing, inventory, capacity and omitted operating mechanisms, plus emulator approximation |

The distinctive claim would be that **correction and selective borrowing remain effective when discrepancy emerges from an independently specified production process**, with known generating \(\theta\), heterogeneous operating conditions and potentially weak identifiability at capacity limits.

It could never establish performance on DBCsystem_v3.spp, reproduce the original PlantSim experiment, validate a real factory, or establish general negative-transfer protection.

Appendix E.2 specifies the topology and surrogate training design but leaves insufficient operational detail to reconstruct the original simulator. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/paper/Online_Bayesian_Calibration.pdf" purpose="source"}

##### 2. Generate mismatch mechanistically

**Proposed.** Implement two nested simulators sharing arrivals, routing, inventory policy, accounting and initial conditions.

- **Coarse:** exponential customer inter-arrivals of mean \(\theta\), FIFO queues, deterministic processing, assembly time \(W/2\), cleaning and inspection times \(W\) minutes, respective parallel capacities \(M_1,M_2\).
- **Fine:** lognormal processing times with unchanged means and CV 0.3, cleaning failures after exponentially distributed 480 operating minutes, 30-minute repairs with interrupted work resumed.
- Give coarse cleaning the corresponding average downtime allowance, \(510/480\). This isolates variability and congestion effects beyond average capacity.
- Freeze replenishment lead time, costs, initial inventory, terminal accounting and the 10-day horizon before examining calibration results.

Train exclusively on coarse runs. On independent replicated diagnostic inputs, decompose residuals into

\[
Y_F-\hat f_C =
(\mu_F-\mu_C)+(\mu_C-\hat f_C)+(Y_F-\mu_F).
\]

Report structural discrepancy, emulator error and operating randomness separately, including their dependence on \(x,\theta\). Measure alignment with \(h\) after freezing, never optimize it.

**Important inference:** congestion may produce the strongest discrepancy at 5–10 minutes, precisely where v5.7's correction vanishes. That makes this a genuinely challenging transfer test.

##### 3. Evaluation and tuning

**Computed from historical mode 1.** Among 1,200 rows, 1,199 distinct \((x,\theta)\) combinations exist. The sole duplicate has identical revenue. Consequently, levelwise residual dispersion cannot reliably identify intrinsic simulator noise. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/physical_data.csv" purpose="source"}

Matching broad operating ranges and plausible congestion is legitimate. Matching historical residual SDs or level separation is generator tuning. Permit that only as a separately labelled PlantSim-informed sensitivity study.

Run **FactoryDES-1**, with unchanged joint thresholds, including K1–K7, all four veto readings and the interior boundary check. Report the interaction and absolute harm. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/v512_spec.md" purpose="source"}

- **Pass:** limited evidence of transfer to this independently generated factory.
- **Fail:** the frozen combination fails to transfer under these conditions. Diagnose which requirement fails. For example, K5's 0.078-minute gain is mathematically impossible if flat revisit MAE is already below 0.078.
- Neither outcome changes v5.12 or reverses earlier verdicts.

##### 4. Minimal frozen design (proposed)

| Component | Specification |
|---|---|
| Training | 2,000 coarse Latin-hypercube designs, four replications each, Appendix E.2 MLP, 90/10 split, training-only transforms |
| Verification | 100 independent designs × 30 paired coarse/fine replications |
| Evaluation | Three independent panels × six levels (5–30 by 5) × 200 distinct rows, original input ranges and balanced R |
| Seeds | Training 3500, network 3501, verification 3502, panels 3510–3512, splits 700–729 |
| Protocol | Ten paired splits per panel, 20 rotating upper-level calibration rows, 180 screening rows, leave-one-level-out, batches 4/20, all six arms, 1,024 particles |
| Isolation | Separate code, artifacts, manifests and verdicts |

Verify hand-calculated event traces, inventory and customer conservation, reproducibility, capacity limits, and exact coarse/fine agreement when extra mechanisms are disabled.

**Computed:** 3,600 evaluation observations, 1,080 joint jobs. Three panels still give minimum two-sided sign-flip \(p=0.25\).

**Priority:** genuine PlantSim delivery first, FactoryDES-1 second if delivery is uncertain, passive indefinite waiting third. Further emulator-generated confirmation attempts have no priority.

No files changed or studies launched.

**Action.** FactoryDES-1 accepted as a separate testbed, queued after v5.13 / v5.14; the PlantSim request stays first and v5.12 stays frozen.


## 27. review of the PlantSim generation kit (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `.venv/Scripts/python tools/plantsim_generate/test_generate.py`).

tools/plantsim_generate/ (HEAD) is a self-contained folder a colleague will run on Windows with Plant Simulation 24.4 and DBCsystem_v3.spp to produce the 3,600 rows of
docs/notes/plantsim_data_request.md for the frozen v5.12 (loader calib/recall/panels_v512.py). It mirrors the COM calls of calib/project2_plantsim.py. An independent
review recomputed the design (correct) and its findings are fixed: settings recorded before a failed verification, simulation-time check never silently off, a run that never
starts cannot write the previous value, UNC paths, locked files, README. It has never run against the real software.
Find anything that could (1) yield wrong, stale or partial responses without a visible failure, (2) break the frozen v5.12's assumptions (levels, panels, isolation, t), or
(3) waste the colleague's time. In particular: random-number handling. physical_data.csv mode 1 has one duplicated input pair with identical revenue (deterministic per input),
so the script demands exact reproduction of 12 old rows. Is a fixed random stream across all 3,600 runs acceptable for the study (common random numbers across rows: the
'noise' is then a deterministic function of the input), and should the request keep that convention? Ranked list with file:line, or say ready to send. At most 350 words.
````

### Answer

**Keep the randomness convention, but fix the runner before sending.**

A fixed stream reset for every row is appropriate **if that reproduces mode 1** (`docs/notes/plantsim_data_request.md:11–12`, `calib/recall/dim_real.py:17–19`). The three panels replicate input designs. Performance, including any learned correction, remains conditional on one realization of simulator randomness. No inference across independent simulator seeds is justified. The historical duplicate supports determinism without establishing it. Keep the 12 reference checks and avoid introducing fresh seeds or averaging.

###### Ranked findings

All runner references below are to `tools/plantsim_generate/run_plantsim.py`.

1. **High — Randomness verification is advisory** (`490–495,598–616`). Two repeats differing by 0.8 can both pass the ±0.5 tolerance. `repeatable=False` still permits production. Settings are sampled only after verification, then that simulator is discarded. Require identical repeats, confirm the [variant and reset policy](https://www.utwente.nl/en/bms/iems/staff/mes/plantsimulation/tutorialplantsimulation2404-v20250502.pdf#page=47) during the trial, and check consistency across production restarts.

2. **High — Incomplete runs can pass** (`205–234,493–495`). A constant zero or empty `SimTime` passes verification if running was observed. Subsequent early stops can then pass too. Require a valid horizon strictly beyond reset time. Read back all six inputs before starting to catch silently ineffective assignments.

3. **Medium — Resume silently accepts altered revenue** (`307–312,375–382,561–569`). Any finite replacement passes, and completion overwrites the previous checksum. Verify the previously recorded CSV prefix before accepting resumed data.

4. **Medium — Wrong process termination** (`129–139,149–176,190–195`). A failed process listing counts as empty. An unrelated visible instance could subsequently be identified as owned and forcibly terminated. Require positive ownership evidence.

5. **Medium — Lost provenance** (`363–372,567–570,626–633`). Locked metadata can lose an entire session’s verification history. Relaunch restores counts and hashes only.

**Verified:** All 3,600 inputs, balance, isolation, panel-local `t`, historical references and hashes agree. The sandbox blocked temporary files, and approval for the test rerun failed. Real COM remains untested. No files changed.

**Action.** Randomness convention kept; all five runner findings fixed before the kit is sent.


## 28. code review of v5.13 / v5.14 (2026-12-21)

### Question

````
Code review, read-only (no file changes; you may run `OMP_NUM_THREADS=1 MPLCONFIGDIR=/private/tmp/claude-501/s/202570774666/scratchpad/mpl .venv/Scripts/python -m tools.recall_explore.test_recall_explore`;
never seeds 2300-2302, 2400-2499, 1090-1092).

HEAD on recall-v5.2 implements docs/notes/v513_spec.md and docs/notes/v514_spec.md (your consultation 25): tools/recall_explore/ and figs/recall/logs/s13_v513_run.sh,
s14_v514_run.sh. An independent review rebuilt 1,050 v5.13 evaluations and v5.14 conditions from the frozen primitives (bit-identical), and found: v5.13 reading 1 does not
discriminate inside 5-25 min (eps 0.45 admits only 20<->25; conditional harm ~1 %), harm is at 30<-25 and in the near-repeats, where the veto lets borrowing through
(nominal 15 min, truth ~13.75: +0.15..+0.29 min at b 4); reading 2 there is carried by the 5-min level; v5.14's coverage reading rarely binds. The v5.13 summary now leads
with rates and harm rather than a verdict.
Choices to confirm are listed in the workdoc section (last part of rolled_cusum_modeling_workdoc.md). Anything wrong or misleading before launch? Ranked list with file:line,
or say ready to run (each separately). At most 350 words.
````

### Answer

**v5.13 — Ready to generate.** Confirm choices 1–4. Equal ordered-pair weighting matches the derivation’s §6. Retain the equal-query sensitivity. Leading with rates and conditional harm is the right change.

1. **Conditional-harm intervals target a different mean.** `tools/recall_explore/summarize_v513.py:264–265,400`. The point estimate weights each admission equally, whereas the interval weights each admitting redraw equally. These differ whenever admission counts vary. Bootstrap whole redraws and recompute the pooled conditional mean, excluding resamples with zero admissions.
2. **Headline counts mix populations.** `summarize_v513.py:366–376`. The displayed harm concerns ε=.45, K1, selected pairs. `left()` counts every rule, configuration and potentially every pair. Restrict it to the displayed population or explicitly label the broader count.
3. Say **almost exclusively** 20↔25. Development records show 840/867 admissions (`rolled_cusum_modeling_workdoc.md:8669`).

**v5.14 — Ready to generate.** Confirm choices 5–7, including pooled early coverage and six-batch descriptive trajectories.

1. **The information-bound claim overreaches.** `tools/recall_explore/summarize_v514.py:54–55`, `docs/notes/astra_consults.md:1719`. The 1.65 nats calculation concerns 22 versus 23 minutes specifically. It precludes simultaneous 90%/5% discrimination under shared history. It establishes no necessary failure of the MAE, gain or coverage readings.
2. **Revisit counts have different denominators.** `summarize_v514.py:143–145,275–277`. Right borrowing lost requires a right-level window, whereas the adjacent harmful/beneficial/tie breakdown includes every blocked revisit. Align or distinguish those populations.

**Shared launch caveat.** `run.py:83–86`, `s13_v513_run.sh:80,115`, `s14_v514_run.sh:78,111`. Workers compute their manifest key without checking the launch manifest. Mid-run code or data changes can leave incompatible JSONs that resume silently skips. Summaries catch this later. Keep both fixed throughout.

Eight read-only BRPC test groups and both launcher syntax checks passed. Full-suite temporary-directory approval failed. No files changed or excluded seeds run.

**Action.** v5.13 run from 3b30412; summary and text points fixed before v5.14 starts.


## Consultation 29 (2026-12-21): near-repeats, v5.15 design

### Question

````
Method design consultation 29, read-only (no file changes; never seeds 1090-1092 or splits 500-529). Repo: BRPC, branch recall-v5.2.

Results since consultation 28 (docs/notes/recall_versions.md, entries v5.13 and v5.14; figs/recall/s13/v5.13/tables.md, figs/recall/s14/v5.14/tables.md):
- v5.13: near-repeats in real mode-0 responses (theta* ~1.3 min below a stored 15-min level) are borrowed 70-100 %, the veto passes 70-97 %, error +0.11..+0.24 min over flat.
- v5.14 synthetic (100 seeds): all readings hold in 16 of 36 settings, every failure is the first-visit ratio (limit 1.02). Worst: gap 2, b 4: ratios 1.31 / 1.59 / 1.63 at
  midpoints 12.5 / 17.5 / 22.5 (excess up to +0.37 min, against revisit gains of +0.07..+0.13). Safe at gap 5 (b 4: 1.00 / 1.00 / 1.04), gap 3 for b >= 10.
  The veto loses 0-6 of 600 right borrowings. In several close-gap settings what it blocks is mostly beneficial, so a stricter threshold alone looks wrong.
  At revisits up to half the retrieved weight sits on the neighbouring level, costing up to half of the control's gain.
- The error is concentrated at n = 1 (e.g. 17.5 min, gap 2, b 4: flat 0.638, veto 1.146; n = 3: 0.343 / 0.432).

The current model treats a borrowed level as exactly equal: prior = (1-W) history laws + W flat. Reality has near-repeats, so the history law may be too narrow for the claim it makes.
Candidate I lean to: replace each history law H_j by a scale mixture sum_k pi_k (H_j * N(0, tau_k^2)), tau in e.g. {0, 0.5, 1, 2} min (truncated to [1,30]), weights updated by
the segment's own evidence (commensurate / robust MAP prior in the sequential setting), keeping W flat and the frozen veto rule for v5.12 untouched.

Questions, please decide:
1. Is this the right next method, or is something else better (an explicit equivalence margin; pooling windows into level clusters first; a cap on borrowed effective sample size;
   an n-dependent rule)? Consider simple causes first. What can no rule achieve at b = 4, n = 1, given the bound, and what trade-off between exact-revisit gain and
   near-repeat harm should we therefore accept?
2. Precise definition: tau grid and prior pi_k, how the flat component and the veto interact with it, how two neighbouring retrieved levels are handled. Avoid free constants fitted
   on these same rows; say where each constant comes from.
3. A small pre-registered screen: arms (at least flat, original, v5.8 veto, fixed single tau, the mixture), data (fresh seeds of the v5.14 generator, real mode-0 near-repeats, R4/P4
   regression check), readings with numeric limits, and a stopping rule if it fails. Runtime budget about 2 h on 6 cores (v5.14 took 2 h for 100 seeds x 2 arms on 4).
4. Should this be done before PlantSim data arrive, given v5.12 is frozen and tests only the v5.8 veto? How should a paper describe the 1-3 min gap region if it is not solved?
At most 700 words.
````

### Answer

#### 1. Decision

**Run one exploratory v5.15 screen of the scale mixture, with a variance-matched single-scale challenger.** Keep v5.12 frozen.

The immediate problem is excessive borrowing strength. First visits in v5.14 have only one historical level, so clustering cannot fix them. An equivalence test needs an externally justified margin. An ESS cap controls precision indirectly, whereas between-visit dispersion has an interpretable unit.

I recomputed two simpler alternatives from the 100 saved v5.14 seeds. Across the nine \(b=4\), gap 1–3 settings, equally weighted, early results in minutes are

| Rule | Mean positive first excess¹ | Revisit gain |
|---|---:|---:|
| v5.8 veto | .141 | .111 |
| Flat at \(n=1\), then veto | .049 | .037 |
| Average flat and veto estimates equally | .052 | .063 |

¹ Positive part of each setting’s mean excess. Both alternatives fail v5.14’s gain requirement in **all 36 settings**.

**Information limit.** I evaluated the emulator on all 1,192 designs. With shared history, four rows yield KL of .551 nats for 22 versus 23 minutes, and 2.219 for 21.5 versus 23.5. Both fall below the 2.376 required for 90% acceptance and 5% false acceptance. For the first pair, binary KL bounds acceptance at 39.8% if false acceptance is 5%. This establishes a discrimination limit only. MAE can still improve through partial borrowing.

I would sacrifice up to one-third of revisit gain for at least halving near-repeat harm. Even that warrants a mitigation claim only. At 22.5, gap 2, current borrowing needs a revisit frequency above \( .3656/(.3656+.1263)=74.3\%\) to break even against flat under equal per-visit costs.

#### 2. Freeze the following definition

Retain the existing \(\epsilon=.45\) selection and normalized entrance weights \(a_{jn}\). Define

\[
P_n=.25U+.75\sum_j a_{jn}\sum_k\pi_k H_{jk},
\]
\[
x\sim H_j,\qquad
\theta_1\mid x,k\sim TN_{[1,30]}(x,\tau_k^2).
\]

- Use \(\tau=(0,.5,1,2)\) minutes and \(\pi_k=1/4\). Zero reproduces the stored law. Positive endpoints come from v5.13’s prespecified near-repeat band, with their geometric midpoint. Equal masses are a design choice.
- Fixed challenger uses \(\tau=\sqrt{1.3125}=1.146\) minutes, matching the mixture’s added variance before truncation.
- Apply dispersion once at entrance. Retain existing transitions, likelihood and six-batch refresh. At each refresh replay the prefix once, with posterior component weights proportional to \(.75a_{jn}\pi_kZ_n(H_{jk})\) and \(.25Z_n(U)\).
- Keep both neighbouring levels as competing components. Never average their locations before filtering. Record posterior neighbour mass alongside selection mass.
- **Hold the original veto decisions fixed** for the primary comparison. Require original retrieval and \(Z_n(.75H_n+.25U)/Z_n(U)>.5\). Otherwise return flat. Report separately how many decisions recomputing the veto under dispersion would reopen. This isolates strength and protects distant-level rejection.

#### 3. Preregistered screen

- **Arms** include flat, original, v5.8, W=.02 reference, fixed dispersion and mixture.
- **Synthetic** uses fresh seeds 2500–2559, all 36 settings, both orders and matched controls, no discrepancy, \(n=1..3\). Share histories and use one 1,024-particle filter per arm with component ancestry. This leaves substantial headroom within two hours on six cores.
- **Real** repeats v5.13’s 30 near-repeat redraws and v5.8’s R4/P4 redraws, without correction.

Require all four readings on paired point estimates.

1. Across the nine close-gap \(b=4\) settings, halve mean positive first excess versus veto at both \(n=1\) and \(n\le3\).
2. Retain ≥⅔ of positive aggregate veto revisit gain there, separately with and without the neighbour.
3. Halve positive excess at nominal 15 minutes, equally weighting v5.13 configurations. Report 10 separately.
4. Preserve every passing synthetic gap-5 setting under v5.14’s readings. R4/P4 first ratios ≤1.02, R4 gain ≥⅔ of positive W=.02 gain, coverage loss ≤.02 versus original.

Report all 36 original readings and paired seed intervals. Prefer fixed if both pass. If neither passes, stop without retuning.

#### 4. Timing and paper

Run before delivery as separate exploratory research. Leave `calib/` and v5.12 untouched.

Describe 1–3 minutes as a **resolution-dependent negative-transfer region**. Report the conditional gain–harm map and acknowledge failures even at gap 5, \(b=4\), midpoint 22.5. Avoid universal separation or protection claims.

Read-only analysis completed in BRPC. No files changed or reserved seeds or splits used.

**Action.** Adopted as docs/notes/v515_spec.md; v5.12 stays frozen; new code in tools/recall_explore/.


## Consultation 30 (2026-12-21): review of the comparison with the paper's methods

### Question

````
Review 30, read-only (no file changes; never seeds 1090-1092 or splits 500-529). Repo BRPC, branch recall-v5.2, HEAD.

Files: tools/compare_brpc_plantsim.py, tools/test_compare_brpc_plantsim.py, figs/recall/s13/brpc_compare/{tables.md, summary.json, runs/}, entry "Comparison with the paper's
methods on PlantSim" at the end of docs/notes/recall_versions.md. Ignore the uncommitted v5.15 files in tools/recall_explore/ (work in progress).
Purpose: is our PlantSim theta error lower than that of the paper's methods (B-BRPC-E, C-BRPC-E, B-BRPC-RRA), and why? An independent reviewer recomputed all headline numbers from
runs/ and found no code bug.

1. Is the matched-noise comparison like for like (change points, prior, noise, particle count, scoring)? Anything that still handicaps their methods or ours?
2. Are the conclusions in recall_versions.md and the tables.md notes supported, without overclaiming? In particular "practically equal" on the paper's stream and "the gain is recall
   at revisits" on R4.
3. RRA's Table 1 mean is not reproduced (1.499 +- 0.401 against 1.048 +- 0.411): 7 of our 10 runs redraw theta from U[3, 21] while the truth is 30 min. Can you find a cause in the
   repo (RNG or seeding, profile, network file, batch handling, version differences)?
4. What comparison would a referee ask for next, and is it worth running before the new PlantSim data arrive?
Ranked findings with file:line. At most 500 words.
````

### Answer

#### Review 30 — ranked findings

**Verdict:** No convincing advantage on the paper’s stream. On R4, the advantage over all three BRPC variants is credible, conditional on known change points and repeated levels.

#### 1. High — “Matched noise” overstates comparability

`tools/compare_brpc_plantsim.py:349–351,459–461,702–706`, `calib/recall/dim_screen.py:742–745`

Rows, change points, uniform base prior, 1,024 particles per filter and post-update scoring match. BRPC fixes σ at 0.10. Recall exceeds it in **18/60 PAPER batches and 668/5,184 R4 batches**.

I replayed C-E’s oracle particle filter in memory, reproducing every saved estimate exactly, then supplied recall’s adaptive noise.

| RMSE (min) | PAPER | R4 |
|---|---:|---:|
| C-E, fixed | 0.701 | 0.780 |
| C-E, adaptive | **0.691** | 0.774 |
| Flat | 0.695 | 0.775 |
| Veto | 0.695 | **0.735** |

This strengthens both substantive conclusions. Rename the comparison “matched noise floor.”

Other differences remain. Recall uses bounded moves, stratified initialization and repeated filtering from segment starts. BRPC uses unbounded ESS-triggered moves. B-E/RRA additionally suffer the acknowledged mass-normalization issue (`tables.md:110`). Compute budgets differ.

#### 2. High — The R4 explanation holds, with important limits

`docs/notes/recall_versions.md:1040–1044`, `tables.md:32–43,82–84,356–358`

“Practically equal” is defensible descriptively. The observed PAPER differences are under one second, without a prespecified equivalence margin.

On R4, veto equals flat on **all 1,296 first-visit batches** and borrows on 3,884/3,888 revisit batches. It beats flat on 17/18 redraws. Original already achieves 0.738, so borrowing supplies nearly all the benefit.

However, 5 and 30 minutes account for more than the entire net squared-error reduction. Restricting to 10–25 minutes gives veto 0.487 versus flat 0.479. Report this heterogeneity and retain the reused-data caveat.

#### 3. Medium — RRA’s mechanism is explained, its reproduction gap remains unresolved

`calib/restart_bocpd_hybrid_260319_gpytorch.py:262–334`, `tables.md:100,108`

All seven costly runs restart fully at zero-based batch 51. The other three restart discrepancy-only at 50. Instrumented replays confirmed the distinction for seeds 2 and 3.

Method-order RNG cannot explain RRA because it runs first (`calib/run_plantSim_v3_std.py:175–177,996–1014`). The historical 50-batch cap yields 0.775 and excludes the fifth change.

The strongest provenance discrepancy is the paper’s 256–256–128 network versus the committed 128–64–32 network (`calib/v3_utils.py:1657–1669`, `calib/run_plantSim_v3_std.py:802–804`, Appendix E.2 of :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/paper/Online_Bayesian_Calibration.pdf" purpose="source"}). Causality remains unverified.

#### 4. Next comparison

`tools/compare_brpc_plantsim.py:27–31,380–400`

A referee should request a constant-θ Bayesian baseline within known segments. My in-memory uniform-grid check gives **0.738 R4 RMSE**, nearly tying veto, although early revisit MAE remains 0.662 versus 0.558.

Prioritize that baseline and a common detected-boundary comparison on fresh data. Further redraw sweeps have little value.

Read-only review completed in BRPC. Reserved seeds and splits were untouched.

**Action.** Noise wording corrected; heterogeneity by level and a constant-theta baseline added to recall_versions.md (tools/diag_constant_theta.py); follow-up in consultation 31.


## Consultation 31 (2026-12-21): constant theta inside a segment, v5.16 design

### Question

````
Method design consultation 31, read-only (no file changes; never seeds 1090-1092, 2500-2559 or splits 500-529). Repo BRPC, branch recall-v5.2.

Following your constant-theta baseline in consultation 30, I ran an exact 1-D grid posterior with theta constant inside each known segment, same likelihood, on the 30 R4 redraws
(tools/diag_constant_theta.py; reused rows; history taken from the TRUE level, 0.25 U + 0.75 posterior of its last visit):
RMSE  all levels: moving filter flat 0.774, veto 0.732 | constant flat 0.741, constant + last visit 0.666, + all visits pooled 0.661
      10-25 min:  flat 0.479, veto 0.482 | constant flat 0.439, + last visit 0.419
early revisit MAE: flat 0.659, veto 0.560 | constant flat 0.654, + last visit 0.527.   P20: moving 0.641, constant 0.627.
So the filter's artificial motion (q 0.05 of [0,3] per batch = about 0.48 min, uniform hazard 0.02) costs about as much as recall gains, and it also blurs the stored history.
The v5.15 dispersion screen (consultation 29) is implemented with the moving transition and is in code review; not run.

Questions, please decide:
1. Is this the simplest real improvement: constant theta inside a segment (exact grid for one-dimensional theta), dispersion only between visits? Or keep a small motion? Consider the
   paper's drifting streams, missed change points and late change points: how should motion be handled honestly there? Which streams must a screen include to show the cost?
2. How do retrieval (D_n^2 <= 0.45^2) and the veto (posterior history mass > 1/2) carry over to stored constant-theta posteriors, which are narrower? Expect near-repeats to get worse
   without dispersion; does this change the v5.15 design, and should v5.15 run as it is first (25 min of compute) or be replaced by a combined constant-theta screen?
3. A small pre-registered v5.16 screen: arms, data, numeric readings, stopping rule.
4. Does it affect frozen v5.12? I assume not: v5.12 runs unchanged when the data arrive, and v5.16 would be a separate exploratory arm.
At most 600 words.
````

### Answer

**Run v5.15 unchanged after review. Preregister v5.16 before seeing its results.** The 25 minutes buy a clean answer about dispersion under the existing filter.

#### 1. Constant theta is the right next improvement

For known piecewise-constant segments, adopt \(q=h=0\) with a 1,201-point grid. Put uncertainty about recurrence into between-visit dispersion. I would avoid an arbitrary small positive \(q\).

The R4 flat improvement of 0.033 min is comparable to the moving veto’s 0.042 gain. However, the diagnostic changes diffusion, uniform resets and numerical approximation simultaneously. The 0.666 result additionally uses oracle retrieval. Neither effect is fully isolated yet.

Keep the moving model for general deployment. Diffusion accommodates drift, while the uniform hazard provides insurance against missed changes. Include a **hazard-only bridge** \(q=0,h=.02\) to distinguish their contributions.

The cost of constancy can be severe. With equal-information Gaussian batches, after 12 old batches and three following an undetected jump, the constant estimate retains 80% of the old-level error.

Test synthetic slope and mixed trajectories, PlantSim sinusoidal mode 0 and mixed mode 2, alongside sudden changes (Appendix E of :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/paper/Online_Bayesian_Calibration.pdf" purpose="source"}). Use uninterrupted pure drift, common causal detected boundaries, and controlled delays of two batches and missed jumps. Score from the true change onward, including subsequent memory contamination. Never choose dynamics using the true stream type in a general-method comparison.

#### 2. Retrieval and veto

- Keep \(D_n^2\le .45^2\) and existing entrance weights. The response curves are independent of the stored theta posterior.
- Store each closed segment’s **flat-start, full-segment posterior**. All its entrances share that law. Sum their selected weights, without multiplying their posteriors or recursively storing borrowed evidence.
- Recompute the undispersed veto under constant dynamics. Its exact condition remains \(Z_n(H_n)/Z_n(U)>1/3\). Hold that decision fixed across constant dispersion arms, recording counterfactual reopenings and closures.
- Retain six-batch refresh, replaying each prefix once, then freeze selection and veto while continuing likelihood updates.

Narrower histories increase the pull of admitted near-repeats but may reject more conflicting ones. Net harm is empirical. This strengthens the rationale for v5.15.

#### 3. Proposed v5.16 preregistration

**Arms.** Cross moving and constant grids with flat, veto, veto + fixed, veto + mixture. Use v5.15’s scales unchanged. Add hazard-only flat and existing moving PF flat/veto references. Same likelihood throughout.

**Data.** Thirty existing R4/R20/P4/P20 redraws, v5.13 near-repeats, and 40 fresh synthetic seeds 2600–2639 using v5.14’s 12 four-row settings, both orders and matched controls. Add the drift and boundary stresses above. No correction.

**Require each constant borrowing candidate to pass all four readings**, using paired point estimates and reporting seed intervals. Gains and excesses use each model’s own flat baseline.

1. R4 overall and 10–25 RMSE below constant flat and at least 2% below moving-grid veto.
2. Every real first-visit ratio ≤1.02. R4/R20 early revisit gains ≥⅔ of positive moving-veto gains.
3. Halve moving-veto mean positive close-gap excess at \(n=1\) and \(n\le3\), and real nominal-15 excess. Retain ≥⅔ of positive synthetic revisit gain with and without neighbours.
4. Real 95% coverage loss ≤.02 versus moving veto at 5–25 minutes. Report early and late separately.

Prefer undispersed, then fixed, then mixture among passes. Otherwise stop without retuning. A general tracking claim additionally requires RMSE ≤1.05 times moving veto in every stress family. Failure there limits adoption to known stationary segments.

#### 4. Frozen evaluation

**v5.12 runs unchanged.** Keep v5.16 exploratory and outside `calib/`, with no influence on frozen decisions.

Read-only review completed. No experiments run or reserved seeds or splits used.

**Action.** v5.15 runs unchanged after its review; docs/notes/v516_spec.md written before any v5.15 result.


## Consultation 32 (2026-12-21): v5.15 code review

### Question

````
Code review 32, read-only (no file changes). Repo BRPC, branch recall-v5.2, HEAD: the v5.15 screen, docs/notes/v515_spec.md (your consultation 29), code
tools/recall_explore/{disperse,gen_v515,run_v515,summarize_v515,test_v515}.py, figs/recall/logs/s15_v515_run.sh, workdoc section "v5.15" at the end of rolled_cusum_modeling_workdoc.md.
The run has been started while you review; its results stay unread until your answer. DO NOT open anything in figs/recall/s15/ and never run seeds 1090-1092, 2500-2559, 2600-2639
or splits 500-529 (smoke seeds 9000+ are fine).
An independent review verified by its own grid integration, bit-identity with saved runs and a loop recomputation of the readings that prior, replay, veto and summary are right.
Choices to confirm: reading 3's positive excess = positive part per configuration after averaging over redraws; coverage loss in v5.8's scope (theta* < 30, all visits, n <= 6), R4 and
P4 each; particle allocation from the original rule's own draw with stratified shifts.
Anything that would make the results wrong or misleading? Ranked list with file:line, or say the results can be read. At most 350 words.
````

### Answer

**The results can be read.** I found no defect that changes the four readings or the decision. Three reporting issues, ranked by potential to mislead:

1. **Coverage horizon.** `summarize_v515.py:459–461,512–521` — The headline table says \(n\le3\) unless specified, but its R4/P4 coverage-loss rows silently use \(n\le6\), all eligible visits, \(\theta^*<30\). Label these rows explicitly. The calculation is correct.

2. **Gain threshold in the prediction.** `rolled_cusum_modeling_workdoc.md:8792–8794` — The prediction compares retained fractions of the veto’s gain with 67%. Reading 4 actually requires two-thirds of the **reference’s** positive gain. For R4, the documented numbers imply approximately 72% of the veto’s gain. The implementation uses the correct denominator.

3. **Overstated reproduction claim.** `summarize_v515.py:111–116,643–649` — `saved_text` implies that flat, original and reference all reproduce v5.13’s near-repeat redraws bit for bit. Only flat and original have saved counterparts there. The reference is new, as the workdoc correctly states.

**All three implementation choices are sound.**

- Reading 3 follows consultation 29’s positive-part convention, with equal configuration weights. Retain the per-redraw positive excess as a complementary diagnostic.
- Applying v5.8’s coverage scope separately to R4 and P4 is a defensible, conservative interpretation of the specification.
- Reusing the original systematic draw, randomizing scale assignments within blocks and independently rotating the shift sequences preserves the intended prior marginals and pairing. Unbiased allocation refers to prior particle counts.

BRPC smoke checks passed for zero-dispersion identity, random-stream isolation and reading boundaries. An additional 400 development draws per arm confirmed allocation within two particles.

No files changed, protected seeds or splits executed, or v5.15 results accessed.

**Action.** The three label and wording points fixed before the results were summarised.

## Consultation 33 (2026-12-22): code review of the v5.16 screen

### Question
Code review 33, read-only (no file changes). Repo BRPC, branch recall-v5.2, HEAD: the v5.16 screen (constant theta inside a segment), docs/notes/v516_spec.md (your consultation 31, plus ten
decisions made before the run), code tools/recall_const/{grid,arms,stress,gen_v516,run_v516,summarize_v516,test_v516}.py, figs/recall/logs/s16_v516_run.sh, workdoc section "v5.16" at the end of
rolled_cusum_modeling_workdoc.md. The run has been started while you review; its results stay unread until your answer. DO NOT open anything in figs/recall/s16/ and never run seeds
1090-1092, 2500-2559, 2600-2639 or splits 500-529 (development seeds 9000+ are fine).
An independent review reimplemented the grid filter, stored laws, refresh, veto, dispersion and boundary conditions and recomputed every reading and family from development records: no defect
there. It found that the particle filter's own noise could trip the precondition; decision 4 was amended (95 % of batches within 0.05 min instead of an sd limit) before any study run.
Disclosure: while checking the development smoke on two redraws, the implementer saw that all constant arms fail the two R4 boundary families; no code changed after that because of it.
Choices to confirm: decisions 1-10; one shared flat-start law per segment under constant dynamics even when a missed change merges two levels; PlantSim mode 2 counting although a third of its
rows recur; the general claim asked of families that hardly use memory.
Anything that would make the results wrong or misleading? Ranked list with file:line, or say the results can be read. At most 350 words.

### Answer
**The results can be read.** I found one numerical issue that could affect reading 4 and three interpretation issues, ranked below.

1. **Coverage can be overstated.** `tools/recall_const/grid.py:67–75`, `rolled_cusum_modeling_workdoc.md:8884`  
   `np.interp` linearly interpolates the CDF. The documented piecewise-linear density requires quadratic inversion within each cell. On development P20 seed 9003, split 953, batch 14, the upper endpoint is 10.00209 min versus 9.99944 with exact inversion and 9.99744 with 24,001 points. Truth is 10. Across four development redraws, this understated every candidate’s coverage loss by 0.005 in both P20 and R20. Preserve the frozen calculation and check sensitivity before accepting a borderline pass. For same-grid inversion, only saved endpoints within 0.00605 min of truth can flip.

2. **Stress replication needs qualification.** `gen_v516.py:185–190`, `summarize_v516.py:473–496,703–714`  
   Keep mode 2. Across development seeds 9000–9019, repeated rows averaged 34.2% overall and **39.9% of scored rows**. Their benefit need not be equal across dynamics. Label mode 2 as replay stress and mode 0 as one dataset. R4’s boundary intervals resample 30 redraws sharing three orders and the same physical rows.

3. **Missing promised intervals.** `docs/notes/v516_spec.md:31`, `summarize_v516.py:519–535`  
   Reading 2 supplies seed values and reading 4 supplies aggregate coverage. Add paired seed intervals for both, explicitly descriptive given three seeds.

4. **Inherited synthetic dependence.** `calib/run_synthetic_mixed_thetaCmp.py:121–125,174–176,199–201`  
   Identically seeded generators couple jump timing to inputs. I recovered both change batches from the two smallest first-batch inputs on 100/100 development seeds. Neither arm explicitly exploits this.

**Decisions 1–10 are defensible**, including amended decision 4. One shared posterior after a missed change correctly exposes constant dynamics’ failure mode. Low-memory families legitimately test general tracking, although they establish little about retrieval. The disclosed development preview warrants no redesign.

Read-only BRPC checks completed. Study results and protected seeds/splits remained untouched.

### Action
Results can be read. Outcome: reading 4 fails by 0.126 or more of coverage, so point 1 (about 0.005) cannot matter and the promised extra intervals (point 3) were not added; the qualifiers of
point 2 are in the v5.16 entry of recall_versions.md. Point 4 is inherited from the paper's generator and noted.

## Consultation 34 (2026-12-22): what to do next after v5.15 and v5.16

### Question
Consultation 34, read-only. Repo BRPC, branch recall-v5.2, HEAD. Results of the last two exploratory rounds: docs/notes/recall_versions.md entries v5.15 and v5.16 (tables in
figs/recall/s15/v5.15/tables.md and figs/recall/s16/v5.16/tables.md). Neither round passes; both stop without retuning. v5.12 (correction x veto) stays frozen and waits for new PlantSim rows
from a third party; date unknown.
What we now know: (a) about 70-85 % of the veto's squared error on real rows under true boundaries is systematic underestimation per level (emulator discrepancy), which v5.12's correction
targets; retrieval cannot remove it. (b) Near-repeats against exact revisits is a trade-off: dispersion pays only when exact revisits are a minority of borrowings. (c) q and h protect
against wrong boundaries and overconfidence. (d) Exact grid filtering of the unchanged moving model has 6-13 % lower RMSE than 1,024 particles when theta moves without a boundary, and the
same under true boundaries.
Questions.
1. Are (a)-(d) fairly read? Name any overclaim.
2. What is the best next piece of work that needs no new PlantSim data? Candidates: FactoryDES-1 (your consultation 26: an independent factory simulator, where discrepancy is structural, for
   correction and selective borrowing; never a substitute for v5.12); a pre-specified check of the grid filter as a drop-in for the particle filter (fair particle counts and resampling
   variants); a common causally detected-boundary comparison of recall with the paper's methods; anything better. Pick one, say why, and rank the rest.
3. For the pick, give a specification we can implement: data and seeds, arms, the pass criteria fixed in advance, what a failure means, what would make it misleading, cost on 6 cores.
Constraints: exploratory only; seeds 1090-1092 and splits 500-529 never; no retuning of tau, pi, W, eps, q or h on rows already used; new code outside calib/. At most 900 words.

### Answer
#### Consultation 34 — recommendation

**Run one prespecified numerical audit of the moving grid filter next.** Then build FactoryDES-1. Leave v5.12 frozen regardless of either outcome.

#### 1. Reading the evidence

I independently recomputed the following diagnostics from the saved records at HEAD `bfb5c73`.

**(a) Substantially right, with an important attribution caveat.** The fraction of squared error accounted for by level-specific mean errors, \(\sum_l n_l\bar e_l^2/\sum_i e_i^2\), is:

| Moving veto | All levels | Excluding 30 min |
|---|---:|---:|
| R4 | 69.4% | 51.0% |
| R20 | 83.4% | 71.0% |
| P4 | 69.8% | 50.3% |
| P20 | 84.0% | 71.7% |

This establishes systematic error on these rows. It does not identify its entire cause as emulator discrepancy. The prior boundary alone forces underestimation at 30. That level contributes 38% of total R4 squared error through its mean bias alone. The correction targets upper-level response discrepancy and vanishes below 12 minutes. Retrieval has demonstrated little ability to repair the shared bias, but impossibility is too strong.

**(b) The trade-off is real. “Only when exact revisits are a minority” is false.** I recomputed v5.15's nine close-gap settings using signed MAE differences, main streams, \(n\le3\).

- Among accepted queries, first visits save 0.1545 minutes with the mixture, revisits lose 0.0403.
- The implied break-even revisit fraction is **79.3% among accepted queries**, or 66.5% among all queries.
- Actually, 3,230 of 4,904 accepted queries were revisits (65.9%). The mixture still reduced their pooled MAE from 0.450 to 0.424.

The workdoc's approximate 63% uses positive-part aggregates. None of these fractions is universal. The seven lost gap-5 settings remain decisive against adoption.

**(c) Right jointly.** The hazard-only flat bridge is informative. On missed R4 its RMSE is 0.771, moving flat 0.790, constant flat 8.916. The hazard provides substantial jump protection by itself. Diffusion contributes strongly to coverage and continuous tracking. Neither component's individual necessity in the borrowing arm is established.

**(d) Right as a descriptive PlantSim result.** The grid is exact for its discretized model. True-boundary RMSE is practically indistinguishable. Stress improvements are 5.7–12.5% on PlantSim, considerably smaller on synthetic slope/mixed trajectories.

Especially revealing, **98.5% of the delayed-R4 grid advantage in pooled squared error occurs in the first two batches after changes**, and 81.3% of the missed-R4 advantage occurs in those two batches at missed changes. This suggests a numerical jump-recovery problem.

Sources include the [v5.15 tables](figs/recall/s15/v5.15/tables.md) and [v5.16 tables](figs/recall/s16/v5.16/tables.md).

#### 2. Ranking

1. **Moving-grid audit.** A bounded experiment could establish a better scalar filtering implementation without changing the statistical model. At 1,024 particles, the probability that *no uniform-redraw particle* lands in a specified one-minute interval is \((1-.02/29)^{1024}=49.3\%\). At 4,096 it is 5.9%. This gives a concrete competing explanation to test.
2. **FactoryDES-1.** Highest scientific value for independent transfer. Retain consultation 26's design. Its implementation and verification cost more, and it cannot settle the numerical question or confirm PlantSim.
3. **Common causal boundaries against the paper.** Necessary before a general comparative claim. Resolve numerical comparability first. Historical redraws remain weak evidence of superiority.

I would undertake no further borrowing-rule development now.

#### 3. Proposed v5.17 specification

**Scope.** New `tools/recall_grid/` package. Moving dynamics, unchanged likelihood, noise floor, selection, smoothing, six-batch refresh and veto. No correction or dispersion. Flat and veto throughout.

**Data.**

- 24 fresh seeds 2700–2723. Use v5.14's emulator-plus-noise generator, distinct inputs sampled without replacement. Four-row streams of eight 12-batch segments, a random permutation of levels 7, 14, 16, 24 repeated twice. True, two-batch-late and alternate-missed boundaries as v5.16.
- Same seeds, 50 uninterrupted 20-row batches with \(\theta_t=11.5+8.5\sin(2\pi t/20+\phi)\), independently uniform phase. Independent input, noise and phase generators.
- Historical R4/R20/P4/P20 controls, seeds 2800–2805 paired respectively with splits 600–605. Include delayed/missed R4 and uninterrupted mode 0 separately.

**Arms.**

- Grid 1,201 and numerical reference 4,801. Keep the likelihood's minimum-SSE grid unchanged. Invert the piecewise-linear density correctly for interval endpoints.
- Systematic-resampling PF at 512, 1,024, 1,201 and 4,096 particles, matching history and query counts.
- At 1,024 additionally test stratified ancestor resampling and, separately, systematic ancestors with stratified uniform redraws, randomized rounding of \(Mh\) and randomized assignment preserving the transition marginals.
- Four independent PF repetitions per stream. Include the existing implementation as a reference. Benchmark efficient sequential continuation after refresh for both implementations.

**Frozen decision.** Require all four:

1. Against 4,801 points, posterior-mean RMS difference ≤0.005 minutes, 99th-percentile endpoint difference ≤0.01 and ≥99.5% veto agreement among fired queries.
2. Every true-boundary setting versus standard 1,024 PF has RMSE and early first/revisit MAE degradation ≤0.01 minutes, coverage loss ≤0.01 at 5–25 minutes.
3. Across fresh delayed, missed and drift families, equally weighted mean RMSE ratio ≤0.95 against standard 1,024 PF, paired bootstrap upper 95% bound below one, and each family ≤1.02 times its best PF comparator. Require separately for flat and veto.
4. End-to-end processing time no greater than efficient 1,024 PF, including smoothing and likelihood evaluation.

Score each PF repetition before averaging. Resample independent stream seeds. Report recovery by lag, redraw counts, ESS, memory and latency. Historical results are descriptive.

Failure of (1) invalidates the numerical comparison. Failure elsewhere retains the grid as a reference only. If stratification closes the gap, credit finite-particle approximation. Avoid claiming improved retrieval or multidimensional scalability.

**Cost:** approximately 1–2 hours on six single-thread workers. My BRPC development timing measured 0.19–0.22 seconds per smoothed batch at 4,096 particles, the dominant expense.

Read-only review completed. No files changed or reserved seeds/splits used.

### Action
Recomputed (a) and (b) from the records: they agree; the two entries in recall_versions.md and the messages to Michael were corrected. Next: v5.17, the moving-grid audit
(docs/notes/v517_spec.md), then FactoryDES-1.

## Consultation 35 (2026-12-22): code review of the v5.17 grid audit

### Question
Code review 35, read-only (no file changes). Repo BRPC, branch recall-v5.2, HEAD: the v5.17 screen (numerical audit of the moving grid filter), docs/notes/v517_spec.md (your consultation 34 plus ten
decisions made before the run), code tools/recall_grid/{particles,exact,arms,gen_v517,timing,run_v517,summarize_v517,noise_v517,test_v517}.py, figs/recall/logs/s17_v517_run.sh, workdoc section
"v5.17" at the end of rolled_cusum_modeling_workdoc.md. The run has been started while you review; its results stay unread until your answer. DO NOT open anything in figs/recall/s17/, never run
seeds 1090-1092, 2700-2723, 2800-2805 or splits 500-529, 600-605 (development seeds 9000+ are fine), and keep any computation light until about 80 minutes from now have passed: a timing step runs at the end.
An independent review reimplemented the grid arm, the interval inversion and all four readings, checked by simulation that the three sampling schemes target the same model with unbiased evidence, and
confirmed that the standard 1,024 arm is the existing filter: no defect.
Choices to confirm: decisions 1-10, in particular reading 2 on the fresh setting only, reading 4 on total time (the grid is slower on drift in the smoke) with the 0.90 undecided zone.
Anything that would make the results wrong or misleading? Ranked list with file:line, or say the results can be read. At most 350 words.

### Answer
**The accuracy results can be read.** I endorse decisions 1–8, including fresh-only reading 2 and aggregate-time reading 4. Decisions 9–10 are reasonable safeguards, but require manual enforcement.

Ranked findings, with Python paths relative to `tools/recall_grid/`.

1. **High — Reading 4 can falsely pass.** `summarize_v517.py:62,411–427`, `test_v517.py:688–695`. The verdict still uses 1.00. I confirmed that a synthetic ratio of 0.91 produces “all four readings hold.” Apply decision 9 manually. Above 0.90, report undecided and withhold adoption. The margin is reasonable given the development timing, although it provides no mathematical guarantee.

2. **High — Timing validity and retry are manual.** `summarize_v517.py:184–189`, `figs/recall/logs/s17_v517_run.sh:42–45,60–65`. I confirmed that CPU/wall 0.80 and final load 3.2 pass validation. Check the unrounded diagnostics before interpreting timing, perform the specified single retry if necessary, and retain the second result.

3. **Medium — Equivalence after refresh is overstated.** `arms.py:118–124,144–152`, `test_v517.py:253–272`, `rolled_cusum_modeling_workdoc.md:9001–9005`. Continuation retains the particles that determined the frozen veto. Replay draws fresh particles conditional on the stored history. Consequently, the selected estimate can have a different marginal distribution even though each component separately preserves its law. The test examines components separately. A small BRPC toy experiment confirmed this possibility. Keep the comparison, but qualify the equivalence and the claimed direction of RMSE bias.

4. **Low — Development noise calculation reverses coverage’s failure tail.** `noise_v517.py:109–112`. Coverage needs standard minus grid. The actual study summary gets this right.

Report any drift slowdown explicitly and avoid calling the timed PF the fastest possible implementation (`summarize_v517.py:472–473,540`).

No files changed, study outputs opened, or prohibited seeds or splits run.

### Action
Accuracy results can be read. Decisions 9 and 10 are applied by hand when the timing is read (points 1 and 2); the frozen summary is not edited. The equivalence after the refresh (point 3) and the
reversed coverage tail of the development noise tool (point 4) are stated in the v5.17 entry of recall_versions.md.

## Consultation 36 (2026-12-22): FactoryDES-1, the open details

### Question
Consultation 36, read-only (no file changes). Repo BRPC, branch recall-v5.2, HEAD. v5.17 (docs/notes/recall_versions.md) passed all four readings: the 1,201-point grid replaces the particle filter in new
code; v5.12 keeps its frozen filter. Next is FactoryDES-1, your consultation 26 (docs/notes/astra_consults.md) confirmed in 34. No simulator code and no factory output exist yet, so everything
can still be fixed blind. Please give the details consultation 26 left open, so that we can write docs/notes/v518_spec.md and implement it without choosing anything after seeing a result.
1. The factory. From Appendix E.2 of docs/paper/Online_Bayesian_Calibration.pdf state exactly what is given (topology, input ranges for simulator training and physical data, theta range, horizon, MLP)
   and what is not. Then fix every missing constant with units: arrivals and order size, meaning of R and Q, assembly / cleaning / inspection times and servers, buffers and blocking, raw material,
   lead time, initial inventory and warm-up, unmet demand (lost or backordered), price, costs, machine and holding costs, terminal accounting, event ties, random streams (common random numbers between
   coarse and fine). Justify the constants by operating logic and utilisation at theta 1-30 min computed by hand, not by any resemblance to PlantSim results. Say where revenue would be flat in theta.
2. Verification and a blind viability gate. Which properties of the simulators (never of the calibration) must hold before the study runs, for example that revenue identifies theta over part of the
   range, that emulator error is small against structural discrepancy? What do we do if the gate fails, without tuning?
3. The study. Input domain of the evaluation rows; response transform; noise floor (0.10 standardised for PlantSim; what here, decided from coarse runs only?); retrieval constants unchanged (eps 0.45,
   W 0.25, veto) or not. K1-K7 and the v5.8 readings contain absolute limits in minutes from PlantSim (K5 0.078 min and others): keep, or replace by scale-free ones fixed now? Grid filter or frozen
   particle code: the v5.12 code is frozen in calib/ and may be imported but not edited; which is right for a transfer test, and what is the least new code?
4. What pass, fail, and "gate failed" may each be claimed to mean, and the main way this could mislead.
Exploratory; new code only in tools/factory_des/; seeds and splits as in consultation 26; cost must fit six cores in a few hours. Prefer the simplest version that still answers the question; mark
computed against inferred. At most 1,500 words.

### Answer
#### Consultation 36 — FactoryDES-1 (v5.18)

**Recommendation — inferred.** Build the nested simulators proposed in consultation 26. Keep the joint decision thresholds, adopt the 1,201-point moving grid, and introduce a simulator-only viability gate before generating evaluation responses. Freeze the entire specification before the first production run.

Reviewed `recall-v5.2` at `8d45a2b`. No files changed or factory simulations run.

#### 1. The factory

#### What is given

**Verified from Appendix E.2, pp. 36–37, Figure 1 and Table 3.** :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/paper/Online_Bayesian_Calibration.pdf" purpose="source"}

A bicycle line with stochastic arrivals and processing, Assembly, Cleaning, Inspection, CustomerBuffer, KitBuffer and an \((R,Q)\) policy. The response is ten-day net revenue.

**Computed from the archived input columns.** E.2 gives one control box, without distinguishing training and physical ranges. The actual designs differ.

| Input | E.2 | Archived simulator | Physical mode 1 |
|---|---|---|---|
| W | 10–15 | 10–30 | 10–15 |
| R, Q | 50–100 | 50–150 | 50–100 |
| M1, M2 | 1–3 | 1–3 | 1–3 |
| θ | No overall range | 1–30 | 5, 10, …, 30 |

All these archived values are integers. E.2 calls θ an arrival-rate parameter and gives a sinusoidal example spanning 3–20. Its interpretation as mean interarrival minutes comes from the repository. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/factory_aggregated.npz" purpose="source"} :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/physical_data.csv" purpose="source"}

E.2 specifies 2,000 Latin-hypercube runs, inputs \((W,R,M1,M2,Q,\theta)\), MLP 6–256–256–128–1, hidden ReLUs, signed log1p response, training-only standardization, 90/10 split, AdamW, MSE, batch 128, learning rate \(10^{-3}\), weight decay \(10^{-6}\), maximum 400 epochs and validation-based early stopping.

It leaves the operational laws, financial ledger, initialization, precise buffer semantics, randomization, log scale and stopping patience unspecified. The archived recall network also differs from the paper's architecture.

#### Proposed constants — freeze all

Retain consultation 26's mechanisms. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/astra_consults.md" purpose="source"}

| Component | FactoryDES-1 specification |
|---|---|
| Clock | Continuous minutes, 24-hour operation, \([0,14400)\), zero warm-up. Independent fresh factory per row. |
| Demand | Independent exponential gaps of mean θ, first arrival after one gap. One bicycle per customer. |
| CustomerBuffer | Six waiting places, FIFO. Reject arrivals finding all six occupied after possible dispatch. Accepted orders wait indefinitely. |
| Material | One purchased kit per bicycle, consumed at assembly start. No other input constraint. |
| Inventory | KitBuffer capacity and initial stock \(R+Q\) kits. After each issue, if on-hand plus outstanding stock ≤ R, order Q kits. Unlimited outstanding orders, deterministic 480-minute lead. |
| Routing | Customer plus kit → one assembler → M1 cleaners → M2 inspectors → immediate shipment. No intermediate waiting space. Completed jobs block their server until transferred. |
| Coarse service | Deterministic \(W/2,\;17W/16,\;W\) minutes respectively. |
| Fine service | Independent lognormal times with means \(W/2,W,W\), CV 0.30. Each cleaner fails after exponential mean 480 productive minutes, repairs for exactly 30 minutes, resumes interrupted work. Independent repairs. |
| Initial state | All machines available, queues empty, no WIP or outstanding purchases. |
| Dispatch | Work-conserving, downstream first, completed jobs FIFO by completion time, ties by machine ID. Lowest available machine ID first. |
| Simultaneous events | Accrue holding cost, receive deliveries, finish services and repairs, dispatch to exhaustion, process customer arrivals by ID with dispatch after each. Completion wins a failure tie. |

For fine service, log variance is \(\log(1.09)\). A simpler equivalent implementation adds \(30K\) minutes to each cleaning duration \(D\), with \(K\mid D\sim\operatorname{Poisson}(D/480)\). Failures consume productive time only.

**Accounting.** Dollars, with \(S\) shipments, \(A\) assembly starts, \(O\) purchase orders placed and \(I(t)\) raw kits on hand,

\[
Y=500S-300A-50O
-20(1+M_1+M_2)240
-\frac{0.20}{1440}\int_0^{14400}I(t)\,dt.
\]

Machine costs cover every installed hour including downtime. No other charges, refunds, salvage, lost-sale penalties or terminal draining. Unfinished bicycles retain their material charge.

These illustrative economics give a $200 gross contribution, modest ordering overhead and approximately 24% annual raw-stock carrying cost. The eight-hour delivery lead covers 64–96 kits at full assembly capacity, deliberately straddling the reorder-point range. Six waiting places absorb roughly half an hour of peak assembly demand.

#### Utilisation — computed by hand

Nominal bottleneck minutes per bicycle are

\[
p=W\max\{1/2,17/(16M_1),1/M_2\}.
\]

Offered bottleneck utilisation is \(p/\theta\). Cleaning's downtime multiplier follows from \(1+30/480=17/16\).

| θ, min | Offered utilisation range | Configurations ≥100%, of 54 |
|---:|---:|---:|
| 1 | 5.00–15.94 | 54 |
| 5 | 1.00–3.19 | 54 |
| 10 | 0.50–1.59 | 30 |
| 15 | 0.33–1.06 | 5 |
| 20 | 0.25–0.80 | 0 |
| 25 | 0.20–0.64 | 0 |
| 30 | 0.17–0.53 | 0 |

These are nominal loads before blocking and stockouts. Expect nearly flat revenue under sustained saturation, especially θ=1–5 and some θ=10 configurations. Lost sales carry no artificial θ-dependent charge. At θ=20–30, throughput should largely follow demand.

#### 2. Verification and blind viability

**Randomness.** PCG64 via `default_rng([seed,design_id,rep,tag])`, tags 1–5 for arrivals, assembly, cleaning, inspection and failures. Index shocks by potential customer ID. Share arrival gaps exactly across coarse/fine pairs. Reserve tag zero for design generation.

**Mandatory correctness tests.** Check hand traces, simultaneous events, stockout/reorder recovery, blocking, repeatability, nonnegative stocks and conservation of customers, jobs and kits. With W=10 and one forced customer at zero, coarse shipment occurs at 25.625 minutes. With variability and failures disabled and coarse downtime allowance removed, the two traces must agree exactly.

**Proposed numerical gate.** Seed 3502, 100 independent uniform physical-box designs, θ cycling through 5–30, 30 paired replications each. Exclude training combinations. Work in transformed standardized units.

For design \(i\), write \(C,F\) for responses, \(f_i\) for the trained emulator, \(s^2\) for within-design sample variance, and brackets for averaging designs. Estimate

\[
D^2=\left\langle(\bar F-\bar C)^2-s_{F-C}^2/30\right\rangle,
\quad
E^2=\left\langle(\bar C-f_i)^2-s_C^2/30\right\rangle.
\]

Require all three:

1. For each simulator, mean revenue decreases over both 15→20 and 20→25 by at least one pooled within-level SD of individual responses, including input variation.
2. \(D^2>0\) and \(D^2\ge4\max(0,E^2)\). Emulator RMS error must be at most half structural RMS.
3. \(D^2\ge\langle s_F^2\rangle/4\). Structural discrepancy must reach at least half one-run operating SD.

These are proposed engineering thresholds. Report the decomposition by level. Never gate on alignment with the correction, retrieval, posterior accuracy or coverage.

A correctness defect requires repair and repeat verification. A numerical gate failure ends FactoryDES-1. Publish the diagnostics, leave evaluation responses ungenerated, and make no rescue adjustment.

#### 3. Study

**Training.** Use the physical control box for training too, deliberately concentrating approximation accuracy on the transfer domain. Integer Latin hypercube including θ=1–30, seed 3500, 2,000 distinct designs × four coarse replications. Random 1,800/200 design split. Use E.2's network, CPU seed 3501, AdamW defaults otherwise, patience 30, earliest minimum validation MSE.

Transform individual revenues by \(\operatorname{sign}(Y)\log(1+|Y|/c)\), with \(c\) the median nonzero absolute training revenue. Fit population standardizers on training data. Train against four-replicate means of transformed standardized responses.

**Noise.** Freeze before examining fine results:

\[
\sigma^2=\frac1{3000}\sum_{i,r}(C_{ir}-f_i)^2.
\]

This independent coarse-only prediction error includes operating randomness and approximation error. Use σ in retrieval, the existing likelihood floor and emulator-response controls.

**Evaluation.** Seeds 3510–3512, one fine observation per combination, 200 distinct rows per level per panel, uniform integer physical inputs. Balance R with four randomly chosen values occurring three times and 47 occurring four times. Exclude repeated design–θ combinations across all datasets.

Use \(K=700+10(s-3510)+j,\ j=0,\ldots,9\). Preserve v5.12's rotating 20 labelled upper-level rows, 180 screening rows, six versions, leave-one-level-out assembly, true boundaries, R4/R20/P4/P20/E4/E20 and paired controls. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/v512_spec.md" purpose="source"}

**Method.** Keep automatic response scaling, 64 Sobol points, ε=0.45, β=1, flat weights 0.25 and 0.02, \(q=0.05\), hazard 0.02, six-batch refresh and the v5.7 estimator unchanged. Recompute likelihoods, minimum SSE, smoothing and veto evidence under each correction. Retrieval curves remain uncorrected. Borrow iff fired and \(Z(H)/Z(U)>1/3\).

Use v5.17's grid. Import the existing grid dynamics, exact interval inversion, selection, split and estimator functions. Add a factory problem adapter, grid PIT integration, mixture summaries and factory-specific validation under `tools/factory_des/`. Cache network predictions on the grid. Leave `calib/` and v5.12 untouched. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/tools/recall_grid/arms.py" purpose="source"} :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/calib/recall/dim_real.py" purpose="source"}

**Decision.** Keep K1–K7 and all four v5.8 readings unchanged. The parameter, units and five-minute spacing remain identical. K5's 0.078 minutes equals 1.56% of the spacing, and the 0.02-minute caps equal 0.4%. Report relative gains alongside them. No alternate verdict. Preserve the interior reading-3 requirement for broad protection. :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/v55_spec.md" purpose="source"} :codex-file-citation{path="/Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/v58_spec.md" purpose="source"}

**Computed cost:** 17,600 DES runs, 1,080 filter jobs, 172,800 batches. At one CPU-second per DES and 0.1 per filter batch, approximately 97 minutes on six workers plus training and I/O. This is an unmeasured budget.

#### 4. Interpretation

- **Pass:** limited evidence of joint transfer to this independently specified factory.
- **Fail:** the frozen combination misses at least one operational requirement here. Identify which, including whether K5 was mathematically unattainable.
- **Gate failed:** the proposed testbed did not establish the intended scientific contrast. No calibration verdict.

**Main danger:** structural discrepancy may concentrate at saturated 5–10-minute settings, where the correction vanishes, while emulator error dominates the upper levels where it acts. Even a pass could therefore misattribute the benefit. Report levelwise decomposition, correction alignment, interaction and absolute first-visit harm.

Three panels still give minimum two-sided sign-flip \(p=0.25\). Neither outcome confirms PlantSim, validates a real factory or changes v5.12.

### Action
Accepted except for one point put back in consultation 37: by hand calculation the upper levels may have almost no structural discrepancy to correct.

## Consultation 37 (2026-12-22): FactoryDES-1, is there any discrepancy at the upper levels?

### Question
Consultation 37, read-only. Follow-up to 36 (last entry of docs/notes/astra_consults.md): FactoryDES-1. Still no code and no factory run; one design problem before we freeze it.
By hand: at theta 20-30 min no configuration reaches 100 % utilisation (0.17-0.80), six customers may wait, so coarse and fine both ship nearly every order and earn nearly the same. Variability and
failures change queueing, not throughput. Structural discrepancy then sits at 5-15 min; at 15 min only configurations with M1 = 1 or M2 = 1 and large W contribute. Rough size there: a few per cent of
about $190,000 against a one-run operating SD of about $6,000. The correction acts at 15-30 min only, so K1-K3 (bias halved, early MAE down 10 %) would fail simply because there is nothing to correct, and the gate of
36 (D^2 pooled over all levels) would not notice.
1. Is this right? Correct the arithmetic if not.
2. Which remedy, chosen now by operating logic and not by the outcome: (a) keep the factory, add a gate item that the structural discrepancy at 15-30 min itself is large enough, and accept that it may well end
   there; (b) add one omitted mechanism that a real line has at every load, e.g. inspection rejects (scrap or rework with new material) or customers who cancel, which the coarse simulator ignores; (c) redefine
   the study so that correction is not asked, only retrieval under structural mismatch; (d) something else.
   For (b): which mechanism, with what constant and what independent justification for its size, and how do we avoid having chosen the answer? Say which sign of theta error it causes at each level and whether
   v5.7's h(theta) could or could not fit it.
3. The amended gate, exactly. Any reading of K1-K7 that then becomes impossible or automatic?
At most 600 words.

### Answer
#### Consultation 37 — FactoryDES-1

**Choose (a).** Keep the factory unchanged, strengthen the gate and accept a potentially early stop. The scientific question remains joint transfer under independently specified structural mismatch.

#### 1. Arithmetic

**Computed.** Your nominal utilisation calculation is correct. At 15 minutes, five of 54 configurations reach 100%, and 20 reach 80%. At 20–30 minutes none reaches 80%.

There is one important qualification. With \(M_1=M_2=1\), no intermediate buffer, and continuous supply, successive transfers to inspection are separated by at least the maximum of the next cleaning time and the current inspection time. Even ignoring repairs, independent lognormal durations give

\[
E[\max(D_1,D_2)]
=2W\Phi\!\left(\sqrt{\log(1.09)/2}\right)
=1.1644W.
\]

At \(W=15\), that is 17.47 minutes before repairs, already implying 87% effective offered load at θ=20. Six waiting places cannot eliminate overflow.

At θ=15, demand is 960 bicycles. The $192,000 is gross contribution. Average installed-machine cost is $24,000, leaving approximately $167,000 before congestion and terminal losses. The demand-limited operating SD is \(200\sqrt{960}=\$6,197\).

**Inferred.** Your concentration argument is persuasive, especially at 25–30. The magnitude remains uncertain. For illustration, a 3% throughput loss confined to five configurations gives only $533 mean discrepancy and $1,753 RMS across 54 configurations. The pooled gate could indeed miss the problem.

#### 2. Why decline (b) and (c)?

An independent benchmark exists. [MERIDA’s 2025 Sustainability Report](https://financialfilings.com/filings/mic-9914/environmental-social-information/2026/73461798/) reports a finished-bicycle defect rate of 0.10%, against a 0.25% target. Neither establishes a scrap rate.

For a concrete hypothetical (b), independently scrap each completed fine bicycle with probability 0.001, retain material costs, lose the sale, and make no replacement. Even this severe treatment costs only $480 at θ=15 and $240 at θ=30 in demand-limited operation. Choosing a substantially higher probability to clear the gate would undermine independence.

The induced uncorrected θ error would be:

- **5:** poorly identified under saturation.
- **10:** positive where demand-sensitive, otherwise poorly identified.
- **15, 20, 25:** positive, approximately \(2.5p\theta\) minutes under demand limitation.
- **30:** upward pressure against the prior ceiling, with posterior mean error necessarily nonpositive.

A negative \(a\) captures the upper-level response sign. However, the dollar loss decreases approximately as \(1/\theta\), whereas v5.7’s \(h\) increases from 0.75 to 1.5. The signed-log transform moderates this mismatch. Exact representation is unlikely, and \(h=0\) at 5 and 10.

Option (c) abandons the original joint question.

#### 3. Freeze the amended gate

Retain consultation 36’s verification, seeds, replication counts and all three numerical requirements. Additionally:

1. Repeat requirements 2–3 on \(U=\{15,20,25,30\}\) alone.
2. At **at least two of 15, 20, 25**, require
\[
\bar d_L^2-s_{d,L}^2/n_L
\ge\max\{V_L/20,\;4\max(0,E_L^2)\},
\]
where \(d_i=\bar F_i-\bar C_i\), \(n_L\) counts designs, \(s_{d,L}^2\) is their sample variance, and \(V_L=\langle s_F^2\rangle_L\). Use 36’s standardized units throughout.

This requires systematic discrepancy exceeding one 20-row batch’s operating standard error at multiple interior levels. Gate on neither sign nor alignment with \(h\). Failure ends the study without rescue.

**No K reading becomes automatic or impossible from this gate.** K1 is absolute coverage. K2 concerns pooled PIT and excludes 30, permitting cancellation. K3 still requires sufficient reducible overall error. K4–K7 remain substantive, although K5 is impossible if corrected flat R4 revisit MAE is below 0.078 minutes, and its R20 component follows from veto reading 2.

No files changed or factory runs performed.

### Action
Accepted: factory unchanged, gate strengthened. docs/notes/v518_spec.md freezes consultations 36 and 37; the study code is written only if the gate passes.

## Consultation 38 (2026-12-22): code review of FactoryDES-1, stage 1

### Question
Code review 38, read-only (no file changes). Repo BRPC, branch recall-v5.2, HEAD: stage 1 of v5.18 (FactoryDES-1), docs/notes/v518_spec.md (your consultations 36 and 37 plus five decisions made before
any run), code tools/factory_des/{factory,reference,designs,emulator,gate,run_v518,test_v518,faults_v518}.py, launcher figs/recall/logs/s18_v518_gate.sh, workdoc section "v5.18 FactoryDES-1, stage 1" at the
end of rolled_cusum_modeling_workdoc.md. The study has NOT been started: a numerical gate failure ends it without a rerun, so it waits for your answer. Never run seeds 3500-3502, 3510-3512 or 1090-1092;
development seeds 9100+ only; do not compute gate statistics or coarse / fine revenue differences on the specified factory.
An independent reviewer wrote a third simulator from the specification alone: 5,700 runs agree bit for bit; the gate formulas, emulator training and random streams were recomputed. No defect in the verdict logic.
Decide: 1. gate item 1 pools the SD over the two levels compared (your text was silent; over all six levels it would fail by nominal arithmetic): is this what you meant? 2. Are the workdoc's listed open
choices acceptable? 3. Anything that would make the gate verdict wrong or misleading? Ranked list with file:line, or say "launch". At most 350 words.

### Answer
**Launch.** Reviewed `recall-v5.2` at `bceed15`. No verdict-changing defect found. No files changed, simulations run or gate statistics computed.

**1. Pooling — yes.** `tools/factory_des/gate.py:45–61` implements the intended comparison. Each adjacent revenue fall should be measured against the individual-response dispersion at those two levels, including input variation. Saturation at 5 and 10 minutes has no bearing on whether 20 and 25 are distinguishable. The original wording was ambiguous. The explicitly recorded pre-run resolution is defensible.

**2. Open choices — accept all fourteen.** `rolled_cusum_modeling_workdoc.md:9237–9258`. In particular, independent gate sampling with replacement, training-only standardization, the Poisson representation of failures, design-weighted averages and freezing the coarse noise estimate before fine simulation are appropriate.

**3. Ranked nonblocking findings**

1. **Interpretation** — `tools/factory_des/gate.py:135–137`, `docs/notes/v518_spec.md:61–62`. “Does not contain the intended contrast” overstates what failure establishes. Prefer “did not establish the intended contrast under the prespecified gate.” Sampling variability or excessive emulator error can cause failure even when structural discrepancy exists. The stopping rule remains absolute.
2. **Uncertainty** — `tools/factory_des/gate.py:90–99`. Deleting a design changes its level’s weight. For a linear pooled mean, the implemented jackknife variance is \(\sum_L (n_L-1)^2s_L^2/[n_L(N-1)^2]\), whereas fixed-stratum weighting gives \(\sum_L n_Ls_L^2/N^2\). The reported SE is slightly understated here. Treat margin ratios as approximate diagnostics, especially near a maximum’s switching point.
3. **Unbiasedness** — `rolled_cusum_modeling_workdoc.md:9212–9214`. Restrict that claim to the corrected mean-square and operating-variance components. Replications share designs, so the flattened item-1 variance slightly underestimates marginal population variance. Keep the frozen empirical threshold.

None warrants changing the gate, delaying launch or permitting a numerical rerun.

### Action
Launched as reviewed. The wording of point 1 and the caveats of points 2 and 3 are used in the v5.18 entry of recall_versions.md.

## Consultation 39 (2026-12-22): the PlantSim emulator's own misfit, and v5.19

### Question
Consultation 39, read-only. Repo BRPC, branch recall-v5.2, HEAD. Read the last two entries of docs/notes/recall_versions.md (v5.18 gate failed as you and we feared; and a quick diagnostic,
tools/diag_emulator_bias.py). The diagnostic: the frozen PlantSim NN (nn_std.bundle.joblib, 2,000 simulator rows of factory_aggregated.npz) misses its own simulator's held-out rows at theta >= 17 min by a mean of +0.035,
as much as it misses physical mode-1 rows; a GP fitted to the same 1,600 training rows removes most of the bias there (first-order theta shift at 25 min -0.71 -> +0.07, at 30 min -1.05 -> +0.12) without any physical row.
1. Check it yourself. Is the bias we attributed to simulator / plant discrepancy (v5.3-v5.7, v5.10's analogue, the correction h) really emulator misfit? What stays structural, at 5 and 10 min in particular?
2. Design v5.19: a better emulator from simulator rows only. Candidates, selection rule (nested cross-validation on simulator rows only; which loss, since the congested region dominates RMSE while the bias at low
   load drives theta error), treatment of input-dependent emulator uncertainty in the likelihood, noise floor. No choice may use a physical row.
3. The filter study with it: arms (old NN, old NN + v5.7 correction as reference, new emulator; flat and veto; grid filter), streams (R4, R20, P4, P20; the paper's mode 0), seeds, readings with limits fixed now
   (accuracy, coverage at 5-25 min, first-visit protection, revisit gain kept). The rows have been used many times: what may be claimed?
4. Consequences: does the frozen v5.12 still ask a sensible question, and should the delivery's use be redesigned BEFORE data arrive (a new, separately frozen evaluation with the better emulator beside the old one)? Also for
   the comparison with the paper's methods, which use the same NN.
Exploratory; new code outside calib/. At most 1,100 words; mark computed against inferred.

### Answer
#### Consultation 39 — PlantSim emulator and v5.19

**Recommendation: proceed with v5.19.** The upper-level bias is largely attributable to emulator fitting. This materially changes the interpretation of the correction programme and the priority of the next experiment.

Reviewed `recall-v5.2` at `e75bfa8`. Computations used the BRPC environment. No files changed.

#### 1. What the diagnostic establishes

**Computed.** I reproduced `tools/diag_emulator_bias.py` and independently examined the original simulator test split.

| Simulator test rows | N | NN mean residual | GP mean residual | NN / GP RMSE |
|---|---:|---:|---:|---:|
| All | 400 | +.0279 | +.0018 | .189 / .258 |
| θ ≥ 17 | 180 | +.0351 | +.0011 | .045 / .011 |
| θ ≥ 17, inside physical box | 9 | +.0250 | −.0002 | .031 / .012 |
| θ = 1–7 | 93 | −.0173 | −.0178 | .211 / .441 |

The strongest evidence concerns **the actual correction shape**. Regressing residuals on v5.7’s \(h(\theta)\), without shrinkage, at θ ≥ 15 gives

| Source | NN coefficient | GP coefficient |
|---|---:|---:|
| Simulator test, 209 rows | +.0311 | +.0006 |
| Physical mode 1, 800 rows | +.0251 | −.0055 |

The simulator-only NN coefficient reduces physical upper-level response RMSE from .0411 to .0299. Fitting that coefficient directly on physical observations gives .0290.

**One important correction.** The diagnostic divides mean residual by mean derivative. The local least-squares projection is \(g^\top r/g^\top g\). I also minimized the actual whole-level SSE over [1,30], removing the historical duplicate.

| True θ | NN minimizing shift | GP minimizing shift |
|---:|---:|---:|
| 5 | −.546 | −.022 |
| 10 | −.104 | +.055 |
| 15 | −.258 | +.146 |
| 20 | −.293 | +.164 |
| 25 | −.710 | +.017 |
| 30 | −1.050 | .000 |

Minutes. These are response projections, before filtering. The diagnostic’s positive NN shift at 5 is misleading.

**Inferred.** Most upper-level systematic error is avoidable emulator error. Consultation 6 already found the simulator-side signal. I withdraw its recommendation against refitting.

Structural plant discrepancy remains unidentified. There are zero exact simulator/physical input-and-θ matches. At 5 and 10 the GP still leaves physical response RMSE .106 and .173, respectively. At 5 its SSE has competing minima near 4 and 5. Congestion, configuration-dependent sensitivities, weak identification, nonlinear inversion, boundary effects and wrong borrowing remain problems. Establishing a genuine simulator–plant difference requires matched runs, preferably replicated.

v5.3’s coverage finding survives. v5.7’s correction largely compensates for the NN. v5.10’s controlled 1-D discrepancy result survives independently. FactoryDES-1 established no PlantSim mechanism.

#### 2. v5.19 emulator selection — proposed freeze

Use `tools/recall_emulator/`. No physical observations in training, selection, variance estimation or stopping decisions.

**Candidates**

1. Refit the existing NN recipe, as comparator.
2. Five-network ensemble with the diagnostic’s nine features.
3. Diagnostic ARD Matérn-5/2 GP.
4. Smooth ensemble–GP blend, GP weight \(3u^2-2u^3\), \(u=\mathrm{clip}((\theta-10)/10,0,1)\).

Use the original 1,600 rows for equal training budgets. Five outer folds, four inner folds, grouped by input vector and balanced by integer θ and design-box membership. Seeds 3600–3604. Refit transformations and every learned component inside folds. The previously examined 400 rows remain descriptive.

**Selection.** Pool out-of-fold squared-error curves within each true integer level, weighting in-box rows fourfold. Define

\[
d_L=\arg\min_{t\in[1,30]}\sum_{i:\theta_i=L}
w_i[y_i-\hat f_{-i}(x_i,t)]^2-L.
\]

Minimize RMS \(d_L\) over 15–29, subject to response RMSE in each of 1–7, 8–14, 15–30 and the physical design box being ≤1.05 times the refitted NN’s. Require the same safeguard for RMS displacement at 1–14. Break ties by candidate order.

Outer validation must retain every safeguard and reduce upper displacement RMS ≥20%. Otherwise stop. Reapply selection to all 1,600 and freeze. Report signed residuals at 30 separately. Only 133 training rows are in-box.

**Likelihood.** Fit a regularized log-link variance regression to cross-fitted squared residuals using θ splines, both load ratios and machine counts. Floor predicted SD at its simulator cross-fitted tenth percentile. Treat this as total emulator predictive error, including simulator variability where present.

For \(v_i(t)\) so obtained, use

\[
\ell(t)=-\tfrac12\sum_i[\log v_i(t)+r_i(t)^2/v_i(t)].
\]

Keep the normalization term. Do not add the old .10 floor or minimum-SSE variance again. Conditional independence is an approximation, particularly for coherent emulator errors. Audit simulator predictive coverage by load. The diagnostic GP nugget reached its lower bound.

#### 3. Filter study — proposed freeze

Cross flat and veto with four arms:

- Frozen NN.
- Frozen NN + v5.7 cross-fitted correction, labelled reference only.
- New mean with legacy adaptive noise.
- New mean with conditional variance, **primary**.

Use v5.17’s moving 1,201-point grid, exact interval ends, unchanged dynamics, ε=.45, W=.25 and six-batch refresh. Keep retrieval fingerprints fixed across arms to isolate likelihood changes. Recompute history, smoothing and veto evidence per arm.

R4/R20/P4/P20, true boundaries, v5.7’s deduplicated 180-row screening geometry plus P20. Seeds 3610–3612, ten paired splits each, IDs 800–829. Mode 0 uninterrupted, 60 batches of 20, once, uncorrected arms only.

**All readings required**, comparing primary against uncorrected NN.

1. Flat and veto separately, all-batch RMSE ≥5% lower in each staircase/replay stream. At 5 and 10 separately deterioration ≤.05 min. Mode 0 ratio ≤1.05.
2. Each stream, both rules, central 95% coverage at 5–25 ≥.90, loss ≤.02 overall and ≤.05 per level. Interval score no worse. Report PIT, width and early/late coverage.
3. Each stream, early first-visit veto/flat MAE ≤1.02, excluding the initial segment. Report absolute excess and results excluding 30.
4. R4 and R20 separately, early revisit gain ≥⅔ of the positive old-veto gain, otherwise ≥0.

Early means \(n\le3\). Average splits within seeds first. No rescue arm or retuning. Historical results establish exploratory performance on reused observations only.

#### 4. Delivery and paper comparison

**Keep v5.12 unchanged.** Its frozen question remains meaningful — can labelled commissioning observations repair this particular deployed NN while preserving retrieval safety? Its answer cannot establish structural discrepancy.

**Add a separately frozen companion evaluation before delivery.** Amend the delivery reservation explicitly. Freeze simulator-selected weights, variance model, code, thresholds and manifest before exposure. Use identical panels and splits, with paired old/new grid comparisons. Preserve separate verdicts. Three independent panels still give minimum two-sided sign-flip \(p=.25\).

For B-E, C-E and RRA, retain the original reproduction and rerun every method with the same improved emulator, matched boundaries, prior and noise wherever supported. Report emulator gains within method and retrieval gains within emulator separately. Preserve the paper-setting comparison independently.

A better shared emulator could substantially improve every method while reducing the apparent advantage of recall. That is precisely the comparison worth making.

### Action
Accepted; the whole-level minimisers were recomputed (tools/diag_emulator_bias.py) and agree. Specification docs/notes/v519_spec.md. v5.12 stays unchanged; a separately frozen companion evaluation is prepared
only after v5.19 has a result.

## Consultation 40 (2026-12-22): code review of v5.19, stage 1

### Question
Consultation 40, code review before launch, read-only. Repo BRPC, branch recall-v5.2, HEAD. Specification docs/notes/v519_spec.md (your design, consultation 39); code tools/recall_emulator/, launcher
figs/recall/logs/s19_v519_select.sh, last section of rolled_cusum_modeling_workdoc.md. An independent reviewer found no blocking defect and rebuilt folds, d_L, choice and verdict separately.
1. Look for defects that could change the choice, the outer verdict, the frozen file or the variance. Do not run study seeds 3600-3604, do not score candidates on real, held-out or physical rows.
2. Judge the readings where the specification was silent: (a) each seed is a complete nested cross-validation with its own outer folds; every choice, the final one included, pools the squared errors of five repeated
   four-fold cross-validations inside its training set; the outer check pools the five seeds; (b) a pass also needs a final choice other than candidate 1; (c) the final fit uses the first seed only;
   (d) GP noise lower bound 1e-5 kept; (e) the rule for numerical stops at the end of the workdoc section.
3. The author's simulation says a candidate better above 14 min and merely equal below loses a safeguard by luck in about half the cases. Limits stay as they are. If the outer check fails on a low-theta safeguard only, what may
   be concluded, and what would be a legitimate next step rather than a rescue?
End with "Launch" or "Do not launch" and the blocking points. At most 600 words; mark computed against inferred.

### Answer
#### Consultation 40 — v5.19 pre-launch review

Reviewed `recall-v5.2` at `4df2584`. Read-only, using BRPC. No study seeds, simulator responses, held-out data or physical rows used. The specification precheck and synthetic `t_measure` and `t_choice` checks passed.

#### 1. Findings

**Blocking — outer-fold leakage into selection. Computed.** `run_v519.py:333–336,370–377` fits the common scoring scale on all 1,600 responses, including the 320 excluded from each choice.

The mean and standard deviation cancel from comparisons. The median \(c\) inside the signed logarithm does not. It changes relative error weights, potentially changing both safeguards and displacement minima.

I constructed 1,280 artificial rows with fixed prediction curves and changed only the other 320 responses. Using the production evaluation and choice functions, with five pooled repeats, I obtained

| Common \(c\) | Candidate 2 / NN RMSE, 1–7 | Choice |
|---:|---:|---:|
| 99 | 1.05581 | 1 |
| 101 | 1.04378 | 2 |

The existing leakage test (`test_v519.py:512–515`) explicitly permits this dependence and verifies invariance in dollars only.

**Inferred.** The actual effect is unknown. This violates the requirement that the choosing procedure operate entirely within its outer training set. Fit the inner scoring scale on those 1,280 rows, consistently for predictions, targets and curves. Retain the 1,600-row scale for pooled outer evaluation and final selection. Test invariance of the inner measures and choice themselves.

**Variance — qualification.** The regression, ridge, averaging of squared residuals and SD floor implement the documented formulas. However, `variance.py:107–114` cross-fits the regression on previously constructed residuals. Other folds’ residuals can depend on the omitted fold’s responses through their mean fits. I reproduced this dependence with an artificial mean estimator. The audit therefore lacks end-to-end fold independence. Acceptable as a descriptive audit if explicitly qualified. For fully independent SD predictions, use residuals generated entirely within each outer training set.

**Freezing — hardening.** In a mocked, in-memory runner test, changing `choice.json`’s `passed` to true while retaining `outer.passed=false` produced a frozen file satisfying the report’s digest checks. Validate the decision before freezing. Also, the choice digest includes elapsed seconds, so identical fitted models can produce different artifact hashes. Neither affects an uninterrupted, unmodified launch.

#### 2. Specification readings

**Inferred judgments**

- **(a) Accept.** The outer check evaluates the same repeated selection procedure used finally. Pool squared displacements and residuals before taking roots.
- **(b) Accept.** Distinguish an outer pass from eligibility to proceed with a new emulator.
- **(c) Accept.** A predetermined first seed preserves the single-fit target. No seed shopping.
- **(d) Accept.** Retain the diagnostic’s numerical nugget and report boundary hits. Its value supplies no predictive variance.
- **(e) Accept in principle.** Require demonstrated numerical justification for guard changes. The manifest currently rejects changed final-fit code, so a final-only repair needs an explicitly linked repair manifest preserving the original choice and CV hashes.

#### 3. Low-theta safeguard failure

**Computed from the workdoc.** The four upper-only improvement scenarios give 42 safeguard failures in 80 correlated cases across 20 worlds. This cannot estimate the probability that an observed failure was accidental.

**Inferred.** Report the upper-region improvement and failure to establish low-region protection. Genuine deterioration remains possible. Stop v5.19, with no freeze or filter study.

A legitimate successor would preregister a better-powered evaluation using fresh simulator rows, particularly replicated low-theta and in-box designs, retaining the limits. No additional seed draws on these rows to reverse the verdict.

**Do not launch — blocking point: outer responses can change the inner choice through the nonlinear scoring scale.**

### Action
Blocking point accepted: every choice is now measured on the scale of its own training rows; tested bit for bit, checked again by the independent reviewer (who had seen the path and wrongly rated it harmless), all 132 injected
faults caught. A contradictory choice.json is refused; the variance audit is called descriptive; the repair rule asks for a second manifest. Launched after consultation 41 was sent, results unread until its answer.

## Consultation 41 (2026-12-23): the scale fix of v5.19, stage 1

### Question
Consultation 41, read-only follow-up to consultation 40. Repo BRPC, branch recall-v5.2, HEAD (git diff 4df2584 HEAD). You blocked v5.19 stage 1 because outer responses could change an inner choice through the scoring scale.
Now cv_job and choice_job measure every choice on the scale of its own training rows; outer check and final choice stay on that of the 1,600. Tests ask for bit equality of the inner predictions and errors under changed
outer rows, and for the numbers behind each inner choice. Is the blocking point closed, and did the change open another? Same prohibitions as before (no study seeds, no real scores; do not read figs/recall/s19: a run is on
and its results are unread until you answer). End with "OK, results can be read" or "Blocking" and the points. At most 250 words.

### Answer
**Consultation 41 — v5.19 stage 1**

Reviewed `4df2584..2d5f89b` on `recall-v5.2`, read-only.

**Blocking point closed.** `cv_job` now evaluates inner predictions and displacement curves on the 1,280-row scale. `choice_job` independently reconstructs that same scale for the response targets. Outer evaluation, final selection and variance residuals retain the 1,600-row scale.

**Computed in BRPC.** I constructed 1,600 synthetic rows with fixed prediction curves and changed only the 320 excluded responses. The previous scoring rule reproduced the failure.

| Global \(c\) | Previous RMSE ratio | Previous choice | Patched choice |
|---|---:|---:|---:|
| 99 | 1.05849 | 1 | 1 |
| 101 | 1.04364 | 2 | 1 |

The patched ratio remained 1.051. Inner predictions and squared errors were byte-identical, and the complete inner choice record was unchanged. An independent calculation also reproduced the inner squared errors across all four candidates, five repeats, 30 levels and 1,451 grid points. Synthetic `t_measure` and `t_choice` passed.

**No new blocker found.** The separate scales never enter a pooled comparison together. The freeze consistency check is sensible, and the variance audit now states its dependence limitation explicitly.

No study seeds, real scores or running-study outputs were accessed.

**OK, results can be read**

### Action
Results read after this answer.

## Consultation 42 (2026-12-23): the defective weight file, and v5.20

### Question
Consultation 42, read-only. Repo BRPC, branch recall-v5.2, HEAD. Read the last two entries of docs/notes/recall_versions.md, figs/recall/s19/select/select.md and tools/diag_frozen_nn.py.
v5.19 stage 1 failed its outer check (12 % against 20 %) because its reference, a refit of the network's own recipe, is already almost unbiased at high theta. The file in use, nn_std.bundle.joblib, has a mean residual of +0.035 at
theta 17-30 even on the 1,600 rows it was presumably trained on, displacement about -0.3 to -1.0 min; refits have 0.003-0.013 in size and under 0.1 min. So the bias we corrected since v5.3 is a defect of one weight file.
v5.19 ends and is not rescued. Questions:
1. Check the finding on simulator rows yourself. Could anything else produce it (another split, other scalers, other data, last instead of best epoch), and can the weights tell which? Any mistake of ours in loading the file?
2. Design v5.20, short: the filter study of v5.19's stage 2 with the plain refitted recipe in place of the file. My proposal: primary emulator = the recorded recipe fitted to the 1,600 rows, no selection, several prespecified
   training seeds (each used as an emulator of its own, so that the result is not one lucky file), old adaptive noise; the average of those networks and candidate 2 as secondary arms without a role. Say how many seeds, which seed
   numbers, the readings and limits, what is averaged over what, and how variation between training seeds is judged. Is it honest to leave out v5.19's variance model now? No physical row has met a refit yet.
3. What happens to v5.12 (tag frozen, waiting for new PlantSim data) and to the comparison with the paper's methods, which use the same file? Which second, separately frozen evaluation should stand ready before the data come?
4. What exactly should we ask the author of the file about its training?
At most 900 words; mark computed against inferred. Do not evaluate refits on physical rows.

### Answer
#### Consultation 42 — the frozen network and v5.20

Reviewed `recall-v5.2` at `506daf1`. Computations used BRPC, CPU. No files changed. No refit was evaluated on physical rows.

#### 1. The finding

**Computed.** I confirm the offset, with one important correction to the diagnostic.

| Emulator | Mean residual, 17–30 | RMSE, 17–30 | RMS displacement, 17–29 |
|---|---:|---:|---:|
| Frozen, training split | +.0353 | .0427 | .687 min |
| Three refits, training split | −.0039 | .0175 | .141 min |
| Three five-fold refits, unseen rows | +.0033 | .0316 | .215 min |

[diag_frozen_nn.py, line 42](tools/diag_frozen_nn.py#L42) averages signed displacements across repetitions **before squaring**. Its .09 and .08 therefore benefit from cancellation. I pooled squares as v5.19 does. The improvement survives, but individual refits cannot generally be credited with errors below .1 min.

**Loading is correct.** I compared the original runner’s transform and network classes with `dim_real`. Identical weights, standardized inputs, responses and predictions on all 1,600 rows. Independent double-precision evaluation differed by at most \(7.0\times10^{-7}\). The simulator CSV and NPZ agree exactly.

**Further computed checks.**

- Under the recorded split, frozen RMSE at θ 1–14 is .128 on the 1,440 optimization rows, .238 on the 160 validation rows and .269 on the 400 test rows. This strongly supports the recorded partition. Upper-level mean residuals are +.0356, +.0320 and +.0351 respectively.
- Applying scalers from 100 alternative 80/20 splits to the frozen weights gives upper residuals from +.0068 to +.0794, measured on the original scale. Scaling provenance matters.
- I ran the original recipe with **64 Torch seeds, 0–63**, validation split fixed at zero. Best-checkpoint upper residuals ranged from −.0308 to +.0216, median absolute .0084. Final checkpoints ranged from −.0355 to +.0221.
- **A shorter training budget can reproduce the phenomenon.** Among 16 exploratory 50-epoch fits, seed 12 gave +.0350, RMSE .0441 and displacement RMS .741 min. With 200 epochs allowed, its best checkpoint gave −.0168 and .376 min.

**Inferred.** The deployed emulator has an unusually large coherent error. Insufficient training is a credible explanation. Different data, transformations, optimization randomness or checkpointing remain possible. The recorded runner correctly clones and restores the best state. The bundle contains only eight CUDA-saved parameter tensors. They establish dimensions, but cannot identify training provenance.

One additional clue: `notebooks/simulation_trial.ipynb` saves the same filename with hidden widths 128–128–64. That recorded run cannot have produced these 128–64–32 weights.

#### 2. v5.20 — proposed freeze

Close v5.19 permanently. Ask whether drawing an ordinary refit improves filtering relative to the deployed file.

**Primary.** Twenty separate six-input networks, Torch seeds **52000–52019**, fixed original 1,600 rows, fixed validation split zero, recorded 200-epoch recipe and best checkpoint. Deterministic CPU. Freeze every network and digest before physical evaluation. No exclusions or selection.

Comparators, each flat and veto:

- A, frozen file, primary reference.
- B, frozen file plus v5.7 leave-one-level-out correction, descriptive.
- C, each ordinary refit, primary.
- Mean prediction of the twenty C networks and candidate 2 (five nine-feature networks, seeds 52020–52024), descriptive only.

Retain v5.19’s stage-2 grid, dynamics, exact intervals, frozen retrieval fingerprints and six-batch refresh. Recompute smoothing, history, veto evidence and adaptive variance \(\max(.10^2,\min_\theta SSE/N)\) per emulator.

R4/R20/P4/P20, true boundaries, deduplicated 180-row geometry, seeds 3610–3612, paired splits 800–829. Uninterrupted mode 0, 60 batches of 20, once per uncorrected emulator.

**All readings required**, C against A.

1. Each stream, flat and veto separately, all-batch RMSE ratio ≤.95. At 5 and 10 separately, deterioration ≤.05 min. Mode 0 ratio ≤1.05.
2. Each stream and rule, central 95% coverage over 5–25 ≥.90, loss ≤.02 overall and ≤.05 per level. Interval score no worse.
3. Each stream, early first-visit veto/flat MAE ≤1.02, excluding the initial segment.
4. R4 and R20 separately, early revisit gain (flat minus veto MAE) ≥⅔ of A’s positive gain, otherwise ≥0.

Early means \(n\le3\). Report signed level errors, PIT, width, early/late coverage, absolute first-visit excess and results excluding 30.

**Aggregation.** Score each run first, average splits within stream seed, then stream seeds, then training seeds equally. Form ratios afterward. Never average primary predictions. Additionally require ≥16/20 networks individually improve RMSE across all eight stream/rule combinations. Publish every seed’s readings, SD, range and leave-one-training-seed-out verdicts. Training variation supplies no independent physical replication.

**Omitting conditional variance is honest.** This new experiment isolates mean replacement under the existing noise rule. Declare the change now, retain every calibration safeguard, and make no conditional-variance claim. No rescue or retuning.

#### 3. Delivery and paper

Keep `recall-v5.12-frozen` unchanged. It tests whether labelled commissioning data repair this deployed emulator while preserving borrowing safety. Structural discrepancy remains unidentified.

Before delivery, explicitly amend the reservation and separately freeze **the paired A-versus-C grid evaluation** on the same three panels and splits, including weights, code, thresholds and aggregation. Separate verdicts, no selection between studies. Three independent panels still imply minimum two-sided sign-flip \(p=.25\).

Preserve the original paper reproduction. Rerun B-E, C-E and RRA with every identical refit, matching information and noise wherever supported. Separate within-method emulator gains from within-emulator recall gains.

#### 4. Ask the author

For bundle SHA256 `d66ba37b83c0…`, request:

- Exact generating script, commit, command and whether an existing checkpoint was reused.
- Simulator version, NPZ hash, row order, training/validation/test indices, feature order and units.
- Saved scaler means and SDs, signed-log constant and transformation order.
- Architecture, optimizer, learning rate, batches, epoch budget, patience, best and final epochs, validation-loss trace and actual saved checkpoint.
- Initialization and shuffle seeds, Torch/CUDA versions, device, and several reference predictions on identified simulator rows.

The original training log and scaler objects would be especially valuable.

### Action
Accepted. The diagnostic's RMS displacements of the refits were too small (signed displacements averaged over repetitions before squaring); corrected. Specification docs/notes/v520_spec.md.

## Consultation 43 (2026-12-23): code review of v5.20 before the launch

### Question
Consultation 43, code review before launch, read-only. Repo BRPC, branch recall-v5.2, HEAD. Specification docs/notes/v520_spec.md (your design, consultation 42); code tools/recall_refit/, launcher
figs/recall/logs/s20_v520_run.sh, last section of rolled_cusum_modeling_workdoc.md. An independent reviewer rebuilt the filter and the 96 conditions and found no difference. The study is NOT started.
1. Look for defects that could change a score, a condition or the verdict, or let anything about a refit's performance on physical rows out before the freeze. Do not use training seeds 52000-52024, stream seeds 3610-3612 or
   splits 800-829, and do not evaluate any refit on physical responses.
2. Judge the readings of open points: "at least 16 of 20" = the network's mean RMSE over the eight stream-rule combinations below A's; 16 of 19 with one seed left out; P20 on v5.8's 200-row stream; "0.05 min worse at 5 / 10" on RMSE
   at that level; interval score over 5-25 min; B undefined for P20 and mode 0.
3. All 96 conditions are required and the interval score has no margin. Say now, before results, how a failure by one or two narrow conditions with a clear RMSE gain is to be read, so that nobody argues it afterwards.
End with "Launch" or "Do not launch" and the blocking points. At most 600 words; mark computed against inferred.

### Answer
#### Consultation 43 — v5.20 pre-launch review

**Computed.** Reviewed `recall-v5.2`, HEAD `5486e0b`, read-only. I used BRPC for in-memory checks with fabricated inputs. No prohibited seeds or splits, no physical-response evaluation, no file changes.

#### Findings

1. **High — the freeze guard accepts a substitute record.** `filters.py:87–94`. I confirmed with a dummy object that `{"development": False}` alone gets past the guard. Even a study manifest could therefore be mistaken for a freeze record. `test_v520.py:546` explicitly accepts this substitute. The actual launcher is protected by `run_v520.py:309–335`, which checks the digests before constructing the stream. I found no premature evaluation through that route. Require a verified freeze tied to the loaded networks at the real-response interface.

2. **High — the automatic scientific conclusion is too strong.** `report.py:23–37`, specification lines 38–40, and `test_v520.py:879–881`. A single interval-score miss currently produces the categorical conclusion that the simulator offset does not limit the filter. That conclusion does not follow. Amend all three before results.

3. **Computed — the 96 conditions work individually.** I independently constructed 96 fabricated cases, each violating exactly one distinct condition. Every case failed correctly (26 + 64 + 4 + 2). However, `scores.py:169–172` and `run_v520.py:381–385` also accept an incomplete list of 95 passing conditions. The current builder supplies all 96. Add a completeness assertion as protection against future omissions.

4. **Computed — two reporting details.** With exactly 16 improving networks, removing a winner correctly changes PASS to FAIL, but `report.py:68–74` displays no changed condition. Also, an interval-score increase of \(5\times10^{-10}\) passes and \(2\times10^{-9}\) fails. I accept the documented \(10^{-9}\) numerical tolerance. No additional margin.

5. **Computed — launch readiness.** HEAD's fault 64 has zero matching source strings. The existing uncommitted correction in `faults_v520.py:101` fixes that mismatch. I confirmed the launch guard currently refuses the dirty checkout.

#### Open points — inferred judgment

I accept all six readings.

- Strictly lower arithmetic mean of the eight RMSEs in minutes, with 16/20 required and 16/19 after omission.
- P20 uses v5.8's 200 rows per level, including the duplicate. Record this departure from consultation 42 explicitly.
- The 0.05-minute safeguard applies to level-specific RMSE at 5 and 10 separately.
- Interval score and coverage safeguards use 5–25 minutes.
- B remains undefined for P20 and mode 0.

I found no further score-changing discrepancy in the training, filter, pairing or aggregation paths.

#### Interpretation fixed before results

**One or two narrow misses still mean FAIL.** A clear RMSE gain establishes exploratory evidence that replacing the deployed file improves point estimation on these rows. The joint claim remains unestablished. Report each missed condition, its exact excess and leave-one-out sensitivity. Neither dismiss the misses as chance nor infer that the emulator is irrelevant. No rescue, retuning, or change to v5.12.

**Do not launch** — strengthen the freeze guard, correct the predetermined outcome language, and commit the outstanding fault-test correction.

### Action
All points taken before the launch: refits meet real responses only with the freeze record that names exactly the loaded networks by digest; the failure text of the specification, the report and the tests amended (marked in
the specification); the 96 conditions must be complete; a turn of the "16 of 20" condition is shown; every miss is printed with its excess; the fault text corrected.

## Consultation 44 (2026-12-23): the changes to v5.20 before its results were read

### Question
Consultation 44, read-only follow-up to consultation 43. Repo BRPC, branch recall-v5.2, HEAD (git diff 5486e0b HEAD). Your three launch conditions for v5.20: the freeze guard is tied to the loaded networks by digest
(filters.frozen_in, networks.Emulators.digests); the failure language is amended in docs/notes/v520_spec.md, report.py and the tests; the fault text is corrected. Also a completeness check of the 96 conditions, the turn of the
16-of-20 condition, and a line with every miss and its excess. Are the points closed, and did the change open another? Same prohibitions as before; do not read figs/recall/s20: the run is on and its results stay unread until you
answer. End with "OK, results can be read" or "Blocking" and the points. At most 250 words.

### Answer
**Consultation 44 — HEAD `6653eef`**

Read-only review completed in BRPC with fabricated inputs. No prohibited seeds or splits, no refit evaluated on physical responses, and `figs/recall/s20` remained unread.

**All three launch conditions are closed for the study.**

- **Freeze.** Verified digest matching for C and E, including rejection of missing, additional and altered networks. The runner independently verifies the freeze before constructing the stream.
- **Interpretation.** Specification, report and tests agree. A fabricated single interval-score excess of \(2\times10^{-9}\) produced FAIL, retained the exploratory point-estimation finding and left the joint claim unestablished.
- **Faults.** All 167 edit targets across 165 faults matched exactly once. The corrected coverage fault, now numbered 68, was caught.

**Additional checks passed.** All 96 individual omissions and duplicate replacements were rejected. The 16/20 condition correctly turns when an improving network is omitted. All 96 fabricated excesses printed correctly.

**Two nonblocking limitations.**

1. `networks.py:172` collapses duplicate network seeds into one digest entry. I reproduced acceptance of an extra E network sharing another's seed. The study's prescribed, disjoint seeds exclude this case. The standalone guard also relies on the runner to establish freeze provenance.
2. `run_v520.py:383–385` checks distinct counts per reading, so an invented condition replacing a required one can escape detection. The current builder supplies exactly the specified conditions.

I found no new defect affecting this study's scores, blindness or verdict.

**OK, results can be read**

### Action
Results read after this answer. The two limitations are not reachable in this study (disjoint seeds, fixed builder); to be closed if the code is used again.

## Consultation 45 (2026-12-23): v5.20 read, v5.21 and a companion for the new plant data

### Question
Consultation 45, read-only. Repo BRPC, branch recall-v5.2, HEAD. Read the last entry of docs/notes/recall_versions.md and figs/recall/s20/report.md.
v5.20 FAILED (59 of 96): ordinary refits remove the bias at 15-30 min but are much worse at 5 min and vary strongly between training seeds. Arm E, without a role, the mean of five networks on nine features (candidate 2 of v5.19, simulator
rows only), has 42 to 50 % lower RMSE than the file in all four streams, 14 % in mode 0, coverage 0.94-0.96 (0.83 in mode 0).
1. Check the report and the reading. Is there any way E's advantage is an artefact (leak, features that encode the design, distances from A, one lucky draw)? Why should 1/theta and the load ratios help at 5 min?
2. Design v5.21, with E's recipe primary: fresh training seeds, how many ensembles of five, fresh splits, comparators (the file; the file + v5.7 correction; perhaps six inputs averaged over five, to separate features from
   averaging), readings and limits. The physical rows are the same: what can this round establish beyond a lucky draw, and what not? v5.19 rejected this candidate by 1.057 (1.153 on all rows) against 1.05 on the
   low-theta displacement: how is that to be treated honestly?
3. Is it time to freeze a companion evaluation for the new plant data (v5.12 stays): emulator file or files, filter, arms, readings, and its place relative to v5.12? Should it wait for v5.21?
4. The comparison with the paper's methods: they use the same file. Should B-E, C-E and RRA be rerun with E's emulator, separately, and when?
At most 900 words; mark computed against inferred.

### Answer
#### Consultation 45 — v5.20 and the next evaluation

**Recommendation — inferred.** Give E its own round. The evidence for better point estimation is unusually strong. The evidence for calibrated uncertainty and preserved recall benefits is considerably weaker. Freeze the companion evaluation before seeing v5.21's results.

#### 1. Audit of v5.20

**Computed.** Read-only at `28b18c1`, using BRPC. Verified the freeze, network and result digests. Independently reconstructed the scores from all 121 filter records. Across 1,110 comparisons with `report.json`, maximum disagreement was \(1.8\times10^{-15}\). C misses exactly 18, 39, 0 and 2 conditions.

E beats A on **all 240 paired stream-rule redraws**. Even its worst RMSE ratio is 0.770. Excluding 30 minutes, its aggregate ratios remain 0.545–0.649. It beats B by 16.5–31.0% wherever B exists.

I independently rebuilt E's flat filter from the saved weights and raw observations for all P4, P20 and mode 0 runs. Posterior means agree within \(2\times10^{-14}\) minutes.

| Removing each E member in turn | A RMSE | E RMSE | Four-member range |
|---|---:|---:|---:|
| P4 flat | .734 | .424 | .387–.469 |
| P20 flat | .637 | .317 | .258–.397 |
| Mode 0 | .872 | .750 | .664–.850 |

No single member explains the overall result. However, P20's 5-minute RMSE ranges from .428 to .867 after omission, against A's .769.

**Important qualification.** Applying v5.20's 95 conditions evaluable for one ensemble, E misses six.

- Four coverage conditions at 10 minutes, R20 and P20, both rules. Coverage falls from approximately .77 to .69–.70.
- R4 early first-visit ratio 1.0264 exceeds 1.02, although absolute excess is only .0078 minutes.
- R20 early revisit gain .01184 misses .01312. Without 30 minutes it becomes −.00116.

Mode 0 coverage is 40/48 eligible batches. On the twelve batches below 5 minutes, RMSE **worsens from 1.264 to 1.409**. Also, the repository's Table 1 reproduction uses original-order mode 1. Mode 0 is the sinusoidal drift experiment.

**Computed — leakage.** No exact five-input matches between the 1,600 training rows and either physical mode. Training and early stopping use simulator responses exclusively. `networks.py` evaluates features at each proposed theta. The constants 100 and 10 disappear under standardisation. A supplies common retrieval distances, while each emulator supplies its own likelihood, adaptive variance, smoothing and evidence. Flat's improvement survives without retrieval altogether.

**Inferred mechanism.** Reciprocal theta represents arrival intensity. \(W/(M_j\theta)\) approximates station utilisation when processing demand scales with W. At 5 minutes these proxies span .67–3, crossing saturation, versus .17–.75 at 20. They make congestion and interactions easier to learn from sparse data. They supply no new observations. The exact plant mechanism remains uncertain.

Identification at 5 remains weak. On the 199 distinct historical rows, E's standardized response RMSE is .0596 at its minimizing theta of 3.65 versus .0601 at 5. Improved inversion can coexist with substantial ambiguity.

#### 2. v5.21 — proposed specification

**Inferred.** Freeze and hash everything before physical scoring.

- **Primary E:** 20 disjoint ensembles of five, seeds 52100–52199 in consecutive groups. Same 1,600 rows and v5.19 training recipe.
- **F:** 20 matched five-network six-input ensembles. Match validation subsets, training budget, batch permutations and evaluation precision. C used fixed validation split zero, whereas E varied it. D consequently cannot isolate the feature effect.
- **A and B:** unchanged. B descriptive on R4, R20, P4 only. Retain v5.20's 200-row P20.
- Stream seeds 3700–3702, ten paired splits each, IDs 830–859. Mode 0 once per ensemble. Retain the complete v5.20 moving-grid filter and A fingerprints.

Average predictions within each five, score each run, average splits, stream seeds and ensembles equally, then form ratios.

**Keep all four existing readings and limits.**

1. Eight RMSE ratios ≤.95, deterioration ≤.05 minutes separately at 5 and 10, mode 0 ratio ≤1.05. At least 16/20 ensembles improve mean RMSE across eight settings. Report unanimous-setting wins separately.
2. Coverage ≥.90 over 5–25, loss ≤.02 overall and ≤.05 per level, interval score no worse.
3. Early first-visit veto/flat MAE ≤1.02.
4. Early R4 and R20 revisit gains ≥ two-thirds of positive A gains, otherwise ≥0.

Report ensemble distributions, omission verdicts, PIT, widths, absolute excess, results excluding 30, and mode 0 below 5 separately. Give E/F and E/B paired results separate conclusions. No rescue or retuning.

This tests training and redraw robustness conditional on historical observations. Even 16/20 wins gives a one-sided 95% binomial lower bound of only .599. Physical replication remains outstanding.

**Computed — v5.19.** Rebuilding its displacement curves gives the following exploratory decomposition.

| RMS displacement | Refit | Candidate 2 |
|---|---:|---:|
| Outer, 1–4 | 1.321 | 1.577 |
| Outer, 5–14 | .503 | .260 |
| All-row CV, 5–14 | .593 | .315 |

The excess originates at 1–3. Both original failures, 1.057 and 1.153, stand. Explicitly identify v5.21 as a new, post-selection physical-filter question. Never retrospectively narrow v5.19's safeguard.

#### 3. Fresh panels

**Inferred.** Amend the delivery reservation now and separately freeze the companion before delivery and v5.21 scoring. Use the same twenty frozen E ensembles, averaging scores, alongside A and cross-fitted B, flat and veto, moving grid, identical v5.12 panels and splits, including its 180-row P20. Apply the four readings above without mode 0. Report every panel separately.

Keep v5.12 primary and unchanged, including its particle filter. Publish both verdicts regardless of outcome. Three panels supply three independent design replicates.

#### 4. Paper comparison

**Inferred.** Yes, after v5.21, separately on historical streams. Preserve the original reproduction. Cross B-E, C-E and RRA with A and the identical frozen E ensembles. Report published configurations and matched boundaries, prior and adaptive noise separately. Distinguish emulator gains within method from recall gains within emulator. Keep the unresolved RRA reproduction discrepancy visible.

### Action
Accepted. Specifications docs/notes/v521_spec.md and docs/notes/v521_companion_spec.md, both written before any v5.21 score. Mode 0 is no longer called the paper's setting.

## Consultation 46 (2026-12-23): v5.21 and the companion, code review before launch

### Question
Consultation 46, read-only code review before launch. Repo BRPC, branch recall-v5.2, HEAD (git show HEAD). Two studies you asked for in consultation 45, not run yet: v5.21 (docs/notes/v521_spec.md) and the companion of v5.12 on the delivered panels (docs/notes/v521_companion_spec.md). Code: tools/recall_nine/, launchers figs/recall/logs/s21_v521_run.sh and s21_companion_run.sh, last section of rolled_cusum_modeling_workdoc.md.
Prohibitions: do not compute or look at theta errors of any new network on the plant's real responses; never use training seeds 52000-52199, stream seeds 3610-3612 or 3700-3702, or splits 800-859; 1090-1092 and 500-529 only as names. Artificial responses, training seeds 9450+, stream seeds 9550+ and splits 950+ are fine. Do not edit files.
State: an independent reviewer checked it twice. First round: the scores and the blinding were right; the companion's network guard depended on the bytes numpy writes, so a library update before the delivery would have stopped every job. That and seven smaller points are repaired and checked again (stand-in delivery run through v5.12's own freeze procedure in a clone). The author's tests: 315 checks, 274 injected faults all caught. The tests were not repeated after a last edit of one workdoc sentence and one launcher comment. Not exercised by anybody: v5.21's study path with real responses and the study's seeds.
Interpretations where the specifications were silent, please judge them:
a. E against F and E against B "better" = ratio of mean RMSE <= 0.95 and at least 80 % of the ensembles lower than their partner.
b. The generator is set to E's state before F's first epoch, so batch orders match; F's initial weights are its own.
c. The companion may start only after v5.12's full study launch, recognised by the START line in v5.12's log (1,080 runs, frozen tag and commit, this file). Its results are not required to exist.
d. A network's identity is the sha256 of its file; the companion needs v5.21's freeze record and E's 100 files committed and unchanged.
e. v5.21's freeze step closes both studies: from then on neither code nor specifications change. v5.21's score is known before the companion runs; the companion is reported whatever v5.21 shows.
Questions: 1. Does the code do what both specifications say: networks, pairing, arms, the 96 and 95 conditions, aggregation, the comparisons E/F and E/B, leave-one-out? 2. Can anything let a score influence a choice, or let a failed or partial run end as a verdict? 3. Is anything in the companion going to be regretted after the delivery, when it can no longer be changed? 4. Is anything in (a) to (e) wrong?
End with, for each study, "OK to launch" / "OK to freeze" or "Blocking" and the points. At most 500 words.

### Answer
#### Consultation 46 — pre-launch review

Reviewed `recall-v5.2`, HEAD `5ff9bd1`. No files changed. No prohibited seeds or real-response errors used.

**1. Specification compliance — yes.**

- E reproduces v5.19 candidate 2 through v5.20’s training function. F matches validation subsets, batch permutations, budget and evaluation precision. Predictions are averaged within ensembles, scores across ensembles.
- A, cross-fitted B, E and F are assembled correctly. B’s exclusion from v5.21 P20 and inclusion in the companion P20 are both correct.
- The moving grid, adaptive variance, A-based fingerprints, emulator-specific likelihoods, memory and veto are consistent with v5.20.
- Aggregation, ratios last, all 96/95 conditions, first-visit exclusions, revisit limits, omission verdicts requiring 16/19, descriptive comparisons and panel-level reporting are correct.

I independently exercised both scoring and reporting paths in BRPC using artificial records covering 121 and 120 jobs. The condition counts, comparison scopes, omission boundary and nonfinite-value rejection checked out. I also verified matching batch orders for 50 permitted training-seed pairs across 200 epochs. I did not repeat the complete author suite.

**2. Blinding and failures.** I found no score-dependent choice in either study. A freshly computed verdict requires complete, validated inputs. Two operational qualifications remain.

- Both launchers’ `there()` predicates (lines 43 and 38 respectively) trust nonempty files. I reproduced a simulated resume that skipped a missing filter NPZ because its JSON and both report files existed. An already-written verdict can therefore survive subsequent input loss or corruption. Both study directories are currently absent. This does not compromise the initial calculation. If recovering damaged outputs, regenerate the report after restoring the inputs.
- The companion checks the freeze record against current HEAD, without independently establishing when that record was committed. Preserve the original freeze commit and record its full SHA-256 before inspecting results. Compare the freeze digests of both reports at publication.

**3. Delivery risk.** The network-byte repair is sound. The frozen v5.12 paths match its tag. Preserve the BRPC environment, and use the same library versions for v5.12 and its companion to maintain identical stream generation. I found no delivery-specific blocker.

**4. Interpretations.** I accept (a) through (e). The symmetric descriptive comparison is defensible. F’s independent initialization is appropriate. A genuine full-study START satisfies the ordering requirement. File-level identity is appropriate. Unconditional publication and the pre-score freeze remain essential procedural commitments.

**v5.21 — OK to launch.** No blocking findings. Preserve the freeze commit and observe the recovery qualification.

**Companion — OK to freeze.** No blocking findings. Retain the frozen artifacts, run `ready` after committing them, and publish regardless of either earlier outcome.

### Action
Launched as committed (5ff9bd1); the test file passed again on that commit. The freeze record and E's files are committed as soon as the freeze step ends, before any score is read, and the record's sha256 is written into docs/notes/recall_versions.md. If an output is ever lost and restored, both report files are deleted and made again. Library versions: docs/notes/v521_environment.txt.

## Consultation 47 (2026-12-23): the comparison with the paper's methods with two emulators, design

### Question
Consultation 47, read-only design review, before any code. Repo BRPC, branch recall-v5.2, HEAD. v5.21 is running: do NOT read figs/recall/s21 except freeze.json/manifest.json, and compute no theta error of its networks on the plant's responses. Never use seeds 1090-1092 or splits 500-529.

Subject: the comparison with the paper's methods (tools/compare_brpc_plantsim.py; entry "Comparison with the paper's methods on PlantSim" in docs/notes/recall_versions.md; consultations 30, 39, 42, 45) again, with two emulators. The purpose: how much of our lead over B-E, C-E and RRA is the filter and recall, and how much would be the emulator if ours used a better one. Specified now, before v5.21's scores are read, and run whatever v5.21 shows.

Proposal (v5.22, descriptive, no pass/fail rule):
1. Emulators: A (the frozen file) and E (v5.21's twenty frozen ensembles, by digest, scored one by one). The paper's methods get E by replacing only the emulator's predict/sim_func behind the runner's classes; discrepancy, detector, prior, particles, seeds unchanged. With A the wrapper must reproduce every saved estimate of s13 exactly.
2. Streams: the paper's own stream (mode 1, 20 rows, original order; particle seeds 0-9 with A), P20, R4 as headline; R20, P4 secondary, on the s13 redraws (stream seeds 1080-1082, splits 400-429), all methods on the same subset of splits.
3. Configurations of B-E, C-E, RRA: (i) as published; (ii) true change points and prior [1, 30], noise 0.05; (iii) the same with the 0.10 floor; (iv) the same with our adaptive noise scale s_t^2 = max(0.10^2, smallest SSE/N) computed from the emulator under test. Ours: flat, veto (moving grid of v5.17/v5.21) and, because consultation 30 asked for it, the constant-theta grid posterior within known segments.
4. Reported: a factorial table method x emulator, RMSE, early MAE at first visits and revisits, by level; the gain split into emulator (A to E at fixed method), change points, prior, noise, rest of the filter, recall. Conclusions about methods only within the same emulator; about emulators only within the same method. Never "our method with E against their published numbers" as a method comparison.
5. RRA's Table 1 discrepancy stays visible (1.499 against 1.048), and no reproduction is replaced.
6. The rows are the historical ones, used many times, and E was chosen after looking at them: all numbers optimistic, no confirmation.

Questions: 1. Is the design fair and does it answer the purpose? Name what you would drop or add. 2. Must the paper's methods as published also be compared under a common DETECTED boundary for ours (their detector's restarts handed to our filter), so that known change points are not our private advantage? 3. For the paper's own stream there is one fixed row order: how should the 20 ensembles and particle seeds be combined and the spread reported? 4. How many ensembles and splits are enough if one R4 run of a paper method takes minutes? 5. Which one sentence could this study support in a paper, for each likely outcome (E helps all methods equally; E helps theirs more; E helps ours more)?
At most 500 words, with a proposed final specification.

### Answer
#### Consultation 47 — proposed v5.22 specification

**Verdict.** Fair and worth running, with three amendments. Freeze the specification now, irrespective of v5.21’s outcome. The estimand is the emulator–filter interaction on historical observations.

#### 1. Comparisons and attribution

- Keep all proposed methods, including the constant-θ posterior with uniform prior, online updates and no recall.
- Restore s13’s full **detected/true boundaries × narrow/wide prior** factorial at σ=.05. Your configurations (i)–(ii) confound these effects. On PAPER, giving B-E true boundaries increased RMSE by 1.023 min with the narrow prior and decreased it by .123 with the wide prior. Report both decomposition orders.
- Add fixed .10 and adaptive noise under true boundaries and wide prior. Compute identical batch scales on the same 1,201-point grid for every method. Keep retrieval fingerprints from A, recomputing history and veto evidence per emulator.
- **Resolve extrapolation before launch.** `tools/recall_nine/networks.py:161` clips θ to [1,30], whereas s13 particles reach negative values and exceed 33. Preserve E’s clipping, record out-of-domain mass and add an A-with-identical-clipping sensitivity. Leave particle motion unchanged.
- Require exact s13 reproduction for legacy paths. Preserve RRA’s 1.499 versus 1.048, B-E’s median-only agreement and the expert-mass caveat.

For each matched method \(M\), report the gap \(G_e=RMSE(M,e)-RMSE(veto,e)\), split through flat. Report \(G_E-G_A\) as the interaction. Avoid assigning unique percentages to interacting components.

Keep the proposed metrics, early \(n\le3\), excluding the initial segment from early first visits. Include 10–25 minutes separately.

#### 2. Detected boundaries

**Yes as a secondary comparison**, essential for operational claims. Replay each method’s actual θ-redrawing alarms into flat and veto, separately per emulator and particle seed. Ignore discrepancy-only restarts. Respect alarm timing without retrospective correction. Score against true visits. Known-boundary comparisons remain primary for isolating filters.

#### 3. PAPER aggregation

Cross all twenty frozen ensembles with all ten particle seeds, pairing against A’s corresponding seed. Score runs individually, average particle seeds then ensembles. Deterministic grids run once per emulator. Report ensemble means, SD and range of paired gains, and within-ensemble particle SD separately. One physical stream remains one stream.

#### 4. Budget

Keep all twenty ensembles for published and fully matched endpoints. Use six common splits each for R4 and P20, three each for R20 and P4, balanced across stream seeds, taking the first available IDs. Particle seed equals split ID.

Restrict intermediate decomposition cells to every fourth ensemble starting with the first, recomputing endpoint contrasts on that subset. At s13’s median R4 RRA runtime, its two endpoints alone cost approximately 14 serial hours. These are descriptive budgets, without precision guarantees.

#### 5. Possible paper sentences

- **Equal gains.** “Emulator replacement improved all filters similarly, leaving their relative performance largely unchanged.”
- **Theirs greater.** “Improved emulation reduced the apparent advantage of historical recall over conventional calibration.”
- **Ours greater.** “Improved emulation amplified the advantage of the recall-based filter under matched information.”

Qualify each by stream and observed component. Historical reuse and post-selection preclude confirmation.

### Action
All three amendments accepted: docs/notes/v522_spec.md, written before any v5.21 score was read.

## Consultation 48 (2026-12-23): v5.21 read, the 5-min level and what next

### Question
Consultation 48, read-only. Repo BRPC, branch recall-v5.2, HEAD. v5.21 has been read: figs/recall/s21/report.md; entry v5.21 at the end of docs/notes/recall_versions.md with a diagnostic (tools/diag_low_theta.py, tools/diag_low_theta_curve.py). The arrays are in figs/recall/s21/. Never use seeds 1090-1092 or splits 500-529. v5.12 and its companion stay frozen.
In short: FAIL, 12 of 96. E's RMSE is 0.71-0.74 of A's everywhere, 18 of 20 ensembles better, but 5 min is worse in R20 and P20 and differs strongly between training draws. My diagnosis: revenue hardly depends on theta below about 6 min at the plant's inputs, so at 5 min any small emulator error becomes minutes. The best-fit shift of a whole level has mean -0.75 and sd 1.04 at 5 min, at most 0.07 and 0.10 elsewhere. The mean of all 100 networks has no such shift. The constant noise floor 0.10 is far too wide from 15 min on.
1. Recompute what matters and check the diagnosis. Is it identifiability, emulator error, or the prior [1, 30] pulling the posterior mean down on a flat likelihood? Quantify the parts, and give the information bound at 5 min for 4 and 20 rows if you can.
2. Is there a well-founded next method for historical data? Candidates:
   (a) one emulator from all networks, with their spread as emulator uncertainty in the likelihood (correlated over the rows of a batch and over the batches of a segment, not independent noise);
   (b) a noise scale that depends on inputs and theta, estimated by cross-validation on simulator rows only, instead of the constant 0.10;
   (c) mixture of the filters over the networks, weighted by evidence;
   (d) nothing more on these rows, because they are used up.
   Give the likelihood in formulas for what you recommend, the costs, and prespecified readings that a study on the same rows could still support honestly.
3. Is it worth asking the owner of the plant model for a second output of every run (work in progress, throughput, mean time in system, utilisation), since revenue saturates at low theta? The delivered file may carry extra columns; v5.12 would ignore them. What would be the smallest useful request?
4. v5.22 (docs/notes/v522_spec.md) is being implemented. Does v5.21's outcome change anything in it? It was fixed to run whatever came out.
At most 600 words.

### Answer
#### Consultation 48 — recommendation

**1. Weak identification amplifies emulator error. The posterior mean contributes materially too.**

I reproduced the 12/96 misses, 18/20 wins and whole-level shifts of −0.748 ± 1.037 minutes at 5. The 100-network mean gives −0.05.

An additional check on 333 historical mode-0 rows with \(3\leq\theta<6\) gives standardized revenue RMSE 0.0638 using true θ and 0.0645 using fixed θ=5. At 7–8 minutes those numbers become 0.073 and 0.168. Saturation is credible, although the true plant derivative remains unknown.

I replayed the moving flat filter on the 5-minute segments, reproducing saved estimates within \(2\times10^{-14}\). Mean posterior estimates, in minutes:

| Emulator and response | P4 | P20 |
|---|---:|---:|
| 100-network mean, own noiseless response | 4.550 | 4.738 |
| Same emulator, observed response | 4.331 | 4.448 |
| Five-network ensembles, observed response | 4.204 | 4.237 |

Thus P20’s −0.763 bias decomposes along this path into −0.262 from posterior geometry and dynamics, −0.289 from observed residuals, and −0.211 from using smaller ensembles. This decomposition is order-dependent. Training variation at fixed queries accounts for **50% of P20 and 51% of R20 veto squared error** at 5.

The uniform prior gives a long lower likelihood tail room to pull the mean down. With noiseless pooled predictions and independent single-batch starts, posterior means are 4.27/4.54 despite modes near 5.

**Information bound.** At the 200 five-minute inputs, the pooled emulator’s RMS derivative is 0.02325 standardized units/min. Under known emulator and independent Gaussian noise 0.10,

\[
I_B=\sum_i f_{\theta,i}^2/0.10^2,\qquad
I_B^{-1/2}\approx 2.15,\;0.96\text{ min}
\]

for 4 and 20 rows. These are local unbiased-estimation bounds under assumed noise. The claim that 20 rows cannot distinguish 2 from 6 is too strong. Their ideal equal-prior classification error averages 5.2%, versus 33.7% for 4 versus 5.

**2. Pursue (a)+(b), descriptively.**

For a segment, stack predictions along its θ path. Let \(U\) contain centered network predictions normalized to unit row norm, and \(S=\operatorname{diag}s(x_i,\theta_i)\). Use

\[
y\mid\theta_{1:t}\sim N\!\left(\bar f,\;
S[(1-\rho)I+\rho UU^\top]S\right).
\]

Estimate total residual scale and correlation strength through simulator-only out-of-fold prediction, retaining the log determinant. Pool aggressively. Only 133 training rows are in-box, six at 5. Network spread needs calibration. E’s observed RMS residual is 0.012–0.022 above 10.

Use conditional batch likelihoods from successive joint densities, or shared Gaussian latent coefficients throughout each segment. \(K\) coefficient draws cost approximately \(K\) grid filters plus 100-network prediction. Raw evidence mixtures (c) risk concentrating on accidentally favorable networks.

Prespecify pooled mean, heteroscedastic diagonal, then correlated likelihood. Report paired prequential log score, levelwise RMSE, coverage, interval score and early recall gains. Historical rows support mechanism and sensitivity claims only.

**3. Yes.** Request one counter of attempted customer arrivals, including rejected arrivals, over the unchanged horizon. It measures demand directly. If operationally unavailable, request lost customers or time-averaged customer queue length. Pilot matched simulator inputs at 4/5/6 minutes. Preserve randomness and verify unchanged revenue. The generator needs an extra read even though the loader accepts extra columns. Keep delivered outputs outside both frozen evaluations.

**4. Run v5.22 unchanged.** Retain all twenty E ensembles, clipping sensitivity and levelwise reporting. Describe E as the alternative emulator with lower aggregate historical RMSE. Its joint safeguards failed.

Read-only at `b2a999a`, using BRPC. No reserved seeds or splits used.

### Action
Diagnosis corrected in docs/notes/recall_versions.md. v5.22 unchanged. Pooled emulator with simulator-calibrated, correlated uncertainty: v5.23, specification next. A second output of the plant model: optional question to Michael, never a condition for the delivery.

## Consultation 49 (2026-12-23): v5.23, design details

### Question
Consultation 49, read-only, design details of v5.23 before any code (your recommendation (a)+(b) in consultation 48). Repo BRPC, branch recall-v5.2, HEAD. Never use seeds 1090-1092 or splits 500-529; v5.12 and its companion stay frozen.
My proposal, please correct it:
1. Emulator P: mean of E's 100 frozen networks (figs/recall/s21). Nothing is trained on or selected by plant rows.
2. Out-of-fold residuals: 10 folds of the 1,600 simulator rows (stratified by theta level), 100 networks of the same recipe per training part, their mean predicts the held-out rows (1,000 trainings, minutes on this machine), and their centred predictions give the spread. New training seeds.
3. Scale: s^2(x, theta) = c0^2 + c1^2 v(x, theta), v = variance between networks, two numbers c0, c1 by Gaussian maximum likelihood on the out-of-fold residuals, rows inside the plant's box weighted 4 (as in v5.19), no floor of 0.10. Is two parameters right, or should it depend on theta directly, given 133 in-box rows and six at 5 min?
4. Correlation share rho in [0, 1] by maximum likelihood of the joint density of held-out blocks of rows with the same theta level, S[(1-rho) I + rho U U'] S. Does a block of simulator rows with different inputs outside the box identify the rho that matters for 4 or 20 rows of the plant? If not, what would?
5. Filter: latent coefficients z ~ N(0, I) shared by a whole segment, K = 64 draws (scrambled Sobol, antithetic), one grid filter per draw with predictions f + s sqrt(rho) U z and independent noise s sqrt(1-rho), mixture by evidence, update by update. Checked against the exact joint Gaussian at constant theta. Is K = 64 enough when evidence concentrates over 12 batches of 4 or 10 of 20? What diagnostic (effective number of draws) should stop the study?
6. Recall: the emulator's error is the same function on every visit of a level, so history and query are not independent given theta. v5.8 ignores that. With z known to be shared by the whole stream instead of a segment, z could be learnt online over all levels. Is that right, better, or dangerous (it would learn real plant discrepancy through the wrong basis)? As main arm, as secondary arm, or leave out?
7. Arms: A; P with the 0.10 floor; P with s(x, theta) independent; P with the correlated likelihood; each flat and veto. Streams R4, R20, P4, P20, mode 0, fresh redraws (stream seeds 3800-3802, splits 860-889). Descriptive, readings fixed beforehand: paired prequential log score, RMSE by level, coverage by level and interval score, early revisit gain; each step judged against the one before. Which limits would you write down, honestly, given that these rows were used many times?
8. What result would make you say: stop working on the emulator?
At most 600 words, formulas where needed, ending with the final specification.

### Answer
#### Consultation 49 — v5.23 design

Read-only review at `b317595`. No experiments run. Both frozen evaluations remain untouched.

**Proceed, with the independent calibrated likelihood primary and correlation conditional on numerical validation.**

#### 1. Emulator and scale

Accept P. Verify all 100 E digests. Its fitting is simulator-only, although the decision to pool follows inspection of plant results.

Accept 1,000 trainings, seeds 52300–53299. Refit transformations and early stopping within folds. Convert predictions to the common response scale before calibration. Group identical inputs.

Keep two nonnegative parameters,

\[
s_i^2=a+bv_i,\qquad v_i=\frac1{99}\sum_j(f_{ij}-\bar f_i)^2.
\]

Fit by weighted Gaussian likelihood as proposed. No .10 floor. Spread already depends on θ. Report signed and standardized residuals by load, θ band and box membership. Six observations cannot support a separate five-minute scale.

#### 2. Correlation

**Change the folds.** The [simulator counts](figs/recall/s19/select/select.md#L64) show that ordinary balanced tenfold stratification could leave zero same-level in-box pairs.

Hold each level’s in-box rows together, balancing remaining rows across folds. This yields **28 blocks, 301 within-block pairs**, maximum block size ten.

Fit one \(\rho\) by summed in-box block log likelihood, fixing \(s\), normalizing each centered network vector \(U_i\) to unit norm, retaining the determinant. Require \(0\le\rho<1\). Report the likelihood profile and leave-one-level-out estimates.

Outside-box blocks identify the target only under a transport assumption. Even the proposed blocks cannot validate twenty-row or long-segment dependence. That requires fresh simulator batches at plant-design inputs, preferably with independent repetitions separating simulator variability from emulator error.

#### 3. Integration

K=64 is a pilot. For each prior separately, monitor cumulative evidence weights

\[
w_{kt}=Z_{kt}/\sum_jZ_{jt},\qquad ESS_t=1/\sum_kw_{kt}^2.
\]

Mix before computing the veto. Smooth each draw and combine using final segment evidence.

The [actual geometry](calib/recall/dim_real.py#L65) includes P4’s 45 batches and uninterrupted mode 0’s 60. Test both.

My proposed numerical limits are minimum ESS 16, independent scrambles agreeing within .005 min RMS posterior mean, .01 min 99th-percentile interval endpoints, .001 nat/row mean log score and 99.5% veto agreement. Check exact constant-θ Gaussian integration and finer grids too. Escalate 64→256→1,024 before reading comparative results. Failure stops the correlated arm.

#### 4. Recall

Reset \(z\) per segment. A stream-wide coefficient is scientifically plausible but confounds emulator error, genuine discrepancy and θ. It also requires joint history conditioning to avoid double counting. Leave it out of v5.23.

#### 5. Readings and stopping

The [legacy adaptive variance](tools/recall_refit/filters.py#L5) consumes current responses. Use fixed .10 A/P for proper prequential comparisons, retaining adaptive A/P as historical references. Forecast before current retrieval or veto refresh, using the preceding decision.

Prespecify descriptive margins per stream and rule.

- Log-score gain ≥.01 nat/row, interval score no worse.
- Overall RMSE deterioration ≤2%, at 5 and 10 minutes ≤.05 min each.
- Central 95% coverage ≥90% over 5–25, reported individually.
- Early first-visit ratio ≤1.02, revisit gain retaining two-thirds of positive predecessor gain.

Report every contrast. Redraws measure sensitivity, never independent confirmation.

**Stop emulator development** if pooling removes upper-level bias and neither uncertainty extension materially improves prediction and five-minute inversion. Pursue an additional observable. If both improve, freeze and await independent validation.

#### Final specification

A(.10) → P(.10) → calibrated diagonal → segment-correlated, flat and veto, plus adaptive references. Preserve v5.21 dynamics, A fingerprints and refresh. R4/R20/P4/P20, seeds 3800–3802, splits 860–889, mode 0 once without recall. Simulator-only calibration, numerical gates before scoring, no retuning or adoption verdict.

### Action
Accepted throughout: docs/notes/v523_spec.md, written before any code.

## Consultation 50 (2026-12-24, Chicago): the independent review and the comparison without change points

### Question
1. Check the central claims against code and outputs. Which hold, which are overstated, which are wrong? In particular: is the comparison without change points fair to BRPC (estimate timing, information about h, noise rule, box prior, whether our estimate uses the current batch exactly as theirs does)?
2. Is the second amendment of the v5.22 spec sound and complete? List concrete corrections, only those that matter.
3. "Memory as the jump proposal" uses stored posteriors in the proposal. Is the reported gain a gain of the proposal or of a changed prior (the model now giving mass h to old regimes)? How must it be stated and tested in a study with 2-8 parameters, and which baselines are obligatory?
4. Is the review's ranking right (1 comparison without change points; 2 memory in several parameters; 3 recalled discrepancy; 4 regime memory for theta with an emulator error term)? Which one most directly shows that BORROWING HISTORY beats BRPC, and what is the cheapest decisive experiment for it now?
Answer concisely with numbered points and file references.

### Answer
**The tie is real, but the explanation is too strong.** The review identifies a promising improvement in tracking, a promising model of recurrence, and a promising use of historical discrepancy. These are three different contributions.

I checked the code and independently reaggregated the saved results. No files changed and no experiments ran. Below, `F/` denotes the [independent review folder](/private/tmp/claude-501/s/202570774666/scratchpad/fable_review).

#### 1. Which claims survive?

| Claim | Verdict |
|---|---|
| Given change points, 0.695 vs 0.701 | **Correct.** With genuinely matched adaptive noise, C-E gets 0.691. PAPER has no revisits and the veto accepts history zero times across all ten runs. |
| Emulator offset accounts for 58–84% | **Plausible diagnosis, invalid decomposition.** The percentages are reproducible ratios, not attributable fractions or lower bounds. |
| Without change points, 0.695 vs 0.880–0.949 | **Correct descriptively.** The proposed particle allocation reproduces the grid result. The explanation involving delayed restarts is wrong. |
| Memory halves multidimensional return error | **Promising, substantially overstated.** The target distribution changes, and BRPC was never run in this experiment. |
| Recalled discrepancy improves response by 42–51% | **Correct for an oracle experiment.** Its relevance to an implementable PF remains untested. |

**Emulator offset.** Let \(b=\theta_{\rm projected}-\theta_{\rm nominal}\) and \(r=\hat\theta-\theta_{\rm projected}\). The review overlooks the cross term. My recomputation on R4 gives

\[
0.600=\underbrace{0.345}_{E[b^2]}+
\underbrace{0.203}_{E[r^2]}+
\underbrace{0.051}_{2E[br]}.
\]

The projected target is estimated using all 200 labeled rows per level. It is neither an identified emulator-only error nor an irreducible error floor. Likewise, the claimed 86% recovery is relative to one particular oracle implementation. Emulator error is nevertheless strongly supported by the refit experiments.

`F/code/a2_summary.py:65–79`, `F/out/a2_summary.txt:170–185`, `F/out/a4b_same_simulator.txt:2–8`, [recall_versions.md:1100–1133](docs/notes/recall_versions.md#L1100).

**Fairness without change points.**

- **Timing is fair.** Both estimate \(\theta_t\) after observing \(Y_t\). C-E can restart before processing the alarming batch. B-E/RRA also update the newly restarted PF with that batch. The review's statement that BRPC necessarily waits until the next batch is false. Its response forecasts, separately, precede the update.
- **The mechanism matters.** From the ten saved PAPER runs, C-E restarted immediately at 26 of 50 true changes. Its change-batch RMSE was **0.397 when it restarted and 2.848 when it missed**. Across all three BRPC methods, the five change batches explain 85–86% of their excess MSE against `free`.
- **Information is unequal.** Our \(h=.02\) was fixed on earlier synthetic validation, so there is no oracle leakage. BRPC uses \(1/(200+r)\), with \(r\) measured in rows. The review's “1/20” actually means \(1/(20+r)\). Our \(p=.25\) is a proposal allocation, distinct from \(h\).
- **Noise and support differ.** Ours uses current-batch adaptive noise with floor .10. BRPC generally uses .05. Both receive the wide initial prior in the quoted comparison, but BRPC's subsequent moves are unbounded. Its published prior is [3,21].
- **0.862 is not the best demonstrated BRPC result.** It is the best of ten B-E/C-E configurations on three seeds. On those same three seeds, saved default wide-prior RRA averages **0.836**. The review also mixes mean RMSE with root-mean-MSE aggregation.

References: [runner:1374–1403](calib/run_plantSim_v3_std.py#L1374), [C-E:343–365](calib/single_segment_controller.py#L343), [B-E/RRA:262–375](calib/restart_bocpd_hybrid_260319_gpytorch.py#L262), [hazard:134–147](calib/configs.py#L134), `F/code/a10_pf_plant.py:17–41`, `F/out/a9_brpc_detector.log:122–162`, `figs/recall/s13/brpc_compare/runs/`.

#### 2. Is the second v5.22 amendment sound?

**Keep it, with five corrections.**

1. Add detected-boundary BRPC with **the same adaptive noise** and fixed .10. Include a genuinely constant \(h=.02\) B-E/RRA sensitivity. Preserve published settings separately.
2. Retain the dropped **common-alarm flat/veto comparison**. It answers the crucial question of whether borrowing helps with imperfect detection. `free` cannot answer that.
3. Run our PF with all ten PAPER and MODE0 particle seeds. Use paired per-run RMSE consistently. Check trajectory agreement and change-batch error against the grid in addition to mean RMSE.
4. Describe `free-q` as adaptive evidence weighting. Including the current batch in both the component posterior and model probabilities is valid mixture filtering. The response-dependent noise makes its evidence a pseudo-likelihood score. MODE0's 0.769 is also achieved by fixed \(q=2\).
5. Distinguish the repository implementation from the paper's mathematical algorithm. The runner computes new-expert mass from existing experts' predictive likelihoods, whereas paper Eq. 30 specifies fresh-expert predictive evidence. This difference could materially affect the jump comparison.

The current implementation still contains the old alarm-replay design and only one PAPER particle run for ours.

[Spec:56–73](docs/notes/v522_spec.md#L56), [scores.py:8–14](tools/recall_compare/scores.py#L8), [methods.py:46–51](tools/recall_compare/methods.py#L46), [BOCPD:173–197](calib/restart_bocpd_hybrid_260319_gpytorch.py#L173), `F/paper/brpc.txt:1804–1828`, `F/out/a12_q_by_evidence.txt`.

#### 3. Memory changes the prior

The actual transition once memory exists is

\[
T_M=(1-h)K_q+\frac h2U+\frac h2M_t,
\]

where \(M_t\) is the jittered archive. With \(h=.02\), old regimes receive **.01 unconditional prior mass**. The weights correct allocation frequencies but never divide out the archive density. Call this a **recurrent-regime transition prior implemented by a particle filter**.

A proposal-only experiment retaining the original uniform jump prior and sampling from \(Q=(U+M_t)/2\) requires the additional jump weight \(U(\theta)/Q(\theta)\).

`F/code/a7_pf.py:120–145`.

The effect sizes need qualification. Removing just synthetic stream 8804 in the three-parameter exact-simulator experiment changes the return comparison from 0.0942 vs 0.0311 to **0.0415 vs 0.0306**. At five parameters, small births worsen first-visit RMSE from 0.0644 to 0.1735. The discrepancy experiment additionally uses an oracle noise scale calculated from all regimes.

`F/out/a7_pf.log:97–104,203–218`, `F/out/a7_pf_sbirth.txt`, `F/code/a7b_pf_discrepancy.py:18–36`.

**Obligatory baselines for 2–8 parameters**

- Original coordinate-jump PF and joint-jump PF.
- Uniform-prior PF with stratified jumps and with data-guided tempered births.
- Memory proposal with density correction, preserving the uniform target.
- Memory prior with identical birth machinery and matched computational budget.
- Actual BRPC with detected and true boundaries, including the paper's high-dimensional BRPC-F and C-BRPC-F.
- Oracle restart and oracle regime identity as separate references.

Test exact returns, near-returns, unseen regimes, no recurrence, drift and discrepancy. Report paired early-return, first-visit and overall errors, failures, coverage, likelihood evaluations and wall time. Use independently calibrated noise. Set \(d_x\ge8\), since the review's fixed \(d_x=6\) cannot support eight parameters.

#### 4. Ranking and cheapest decisive experiment

For the owner's **borrowing-history** objective, I would prioritize **3 → 2 → 4**, while completing 1 separately as a tracking benchmark.

**Direction 3 offers the fastest direct test.** But `a11` uses true regime identity, pooled least-squares theta and a GP selected on historical results. Its “all batches” are exclusively revisit batches. Against the strongest tested BRPC variant, the gain including first revisit batches is 5.59% on R4 and **−0.39% on R20**.

`F/code/a11_brpc_response.py:38–61,85–101`, `F/out/a11_brpc_response.log:29–46`.

**Cheapest decisive experiment now:** use the existing R4/R20 comparison streams, emulator A, true boundaries initially, actual online retrieval, and the 1,024-particle filter. Freeze one GP specification and compare four otherwise identical PF arms.

| Arm | Borrow θ | Borrow discrepancy |
|---|---|---|
| Local | No | No |
| Current method | Yes | No |
| Discrepancy only | No | Yes |
| Both | Yes | Yes |

Keep PF weighting discrepancy-free. Retrieve using information available through batch \(t\), then predict \(t+1\). Compare against all three BRPC implementations with prediction enabled. Report revisit \(n\ge2\), first visits, and the entire forecast stream separately. Repeat on common detected alarms if successful.

**For nominal θ specifically, the cheapest evidence already exists.** On 18 paired R4 redraws, early revisit MAE is **0.558 veto, 0.656 flat, 0.669 C-E**. Veto beats flat and C-E individually in 17/18 redraws. The advantage is concentrated at 5 and 30 minutes. Repeating that comparison with matched adaptive noise and common alarms is more directly relevant to historical θ borrowing than the proposed `free` headline.

[Existing R4 results](figs/recall/s13/brpc_compare/tables.md#L28), [adaptive-noise check](docs/notes/astra_consults.md#L2028), [v5.23 design](docs/notes/v523_spec.md#L21).

All these historical comparisons remain exploratory. The fresh panels are still needed for confirmation.

### Action
Accepted. v522_spec.md, third amendment: alarm replay kept, own detectors with matched noise, ten particle seeds, change-batch analysis. The review's share of 58-84 % is a ratio of two errors, not a decomposition (R4: 0.345 + 0.203 + 0.051 cross term);
its 0.862 is not the best of BRPC (RRA has 0.836 on the same three seeds, 0.880 on ten). The memory result goes into the several-parameter design as a change of the prior, with a proposal-only arm. The four-arm experiment
(borrow theta x borrow discrepancy, actual retrieval, response one batch ahead) is specified next as v5.25, before the regime memory.

## Consultation 51 (2026-12-24, Chicago): v5.24, the filter for several parameters

### Question
1. Is the filter derivation correct: the jump sample from a frozen adaptive proposal shared by several filters on the same batch, unbiased evidence, the borrowed prior with shared components, the two-filter smoother with truncated kernels? Point to any wrong formula.
2. The memory rule stores a cloud when the jump part takes more than half of the posterior mass, from the posterior BEFORE that batch, replacing nearby clouds. Does using the same data in the archive and later in the filter count anything twice, and is the claim "recurrent-regime prior" right for it?
3. Are the arms, references, sample sizes, stop rule (first visits at most 1.10 of a restart that is given the change points) and the other readings sound? In particular the fairness to the paper's code, and the likelihood evaluations as a cost measure when the profile proposal uses one-dimensional profiles and Jacobians of the simulator.
4. Which corrections are needed before coding? Separate must-fix from optional. The study should fit in one night on six cores.
Answer concisely with numbered points and file references.

### Answer
**Proceed with the filter, but revise the specification before coding.** The strongest development result survives my reaggregation. At five parameters, GM/G0 early-return RMSE is **0.408 in S and 0.547 in D**, with GM winning all six streams in each. Whether it beats BRPC remains untested.

I reviewed the notes, consultation 50, implementation and saved development results. No files changed or experiments ran. Below, `F/` denotes the scratch `pf_design/` directory.

#### 1. Derivation

**The main importance-sampling and smoothing formulas are correct.** Four qualifications matter.

- **Adaptive proposal.** Replace independence condition (C) with conditional proper weighting, \(E[\widehat J_t(f)\mid\mathcal F_{t-1},q_t]=\int fUL_t\). This permits history-dependent exploration. Sharing fresh draws across filters is valid when their proposal is identical. GP needs its own proposal draws. G0 and GM currently start with identical random seeds but diverge after storage. Use a separate batch-indexed birth generator.
- **Evidence.** The product estimator is unbiased for fixed target transitions and potentials. This guarantee excludes the self-generated GM archive discussed below. Log evidence, normalized estimates and evidence ratios have finite-sample bias. D's adaptive noise produces pseudo-evidence.
- **Borrowed prior.** The linear decomposition, balance weights and \(1/3\) threshold are correct. Shared later components still contribute ratio variance through their different entering masses. Giving atomic \(H\) a kernel density changes the prior.
- **Smoother.** The reverse factor \(\prod_k Z_k(\theta'_k)/Z_k(\theta_k)\) has the correct direction. The omitted \(1/U\) in the combination is constant. This derivation applies to the flat transition.

One explicit formula error at line 85: with \(M\) stay particles, a jump share \(p\) requires \(M_b=pM/(1-p)\).

References: `v524_derivation.md:47–93,124–142,164–171`; `F/pfd2.py:32–99,269–303,346–376`; `F/pfd3.py:110–135`.

#### 2. Memory and double counting

**No observation likelihood is multiplied twice.** The archive and continuation are alternative transition components. The alarm at \(t\) stores the pre-update cloud for use from \(t+1\).

“History-dependent recurrent-regime prior” is accurate. It is an empirical, observation-driven transition with possible reinforcement of previous mistakes. It does not establish Bayesian inference over persistent latent regime identities.

The crucial correction is that storage, merging and replacement depend on the filter's own random particles. Consequently, the fixed-transition induction does **not** establish unbiased GM stream evidence. Claim conditional correctness of its step. An independently generated, frozen archive would restore the fixed-target argument.

`v524_derivation.md:184–190,201–227`; `F/pfd3.py:74–136`.

#### 3. Must-fix study design

- **Numerical gate.** The saved adaptive-D, three-parameter runs already miss the proposed all-batch gate. I obtain G0 **0.265** and GP **0.273** against the limit 0.25. Resolve this on development data before freezing. Check the 97-point grid against finer resolution near box edges. At five parameters compare trajectories and evidence against larger runs, including GM sensitivity. Aggregate truth RMSE agreement alone is inadequate. GP and G0 can legitimately have different finite-particle errors.
- **First visits.** Keep 1.10 as an engineering stop rule. Also assess GM/G0. In development D3, GM/R2 is **1.065**, but GM/G0 is **1.113**. Leaving out one stream moves GM/R2 between **0.924 and 1.126**. Sixteen or 32 streams support screening, with paired stream-bootstrap intervals. A noninferiority claim requires an upper confidence bound below 1.10.
- **References.** R2 and R3 are useful oracle references, neither is a mathematical ceiling. R3 stores 1,024 particles versus GM's 256. Remove the ceiling-share statistic when its denominator is nonpositive or negligible.
- **Scoring.** Freeze whether the initial segment counts. The scratch scorer excludes it and pools later first visits with later returns. Separate those for N, define near-return behavior at box edges, and handle U's empty revisit set.

`v524_spec.md:61–111`; `F/results/mem_3_2_20_9740.json` through `9745.json`; `F/pfd3.py:43–54,150–192`; `F/sum_mem_key.py:34`.

#### 4. Must-fix BRPC comparison

**Make P compulsory for the owner's headline.** Add plain **BRPC-F**, omitted from the arm table despite winning parameter tracking in all three scenarios of the paper's Appendix F.10. Use its published 1,024 particles, requested support 128 and \(\lambda_\delta=1\). The diagnostic runner defaults to 32 and 2. Record actual support size, which the implementation caps by initialization rows.

- Preserve published settings separately. Include matched noise, update cached discrepancy noise, and include a constant-hazard .02 sensitivity. Report out-of-box particle mass.
- Score every method after assimilating the current batch. Explicitly implement true-boundary restarts. The ordinary BRPC-E entry simply disables detection.
- Report GM/P, G0/P and GM/G0 on identical return windows. Require the proposed 0.85 and three-quarter-win criterion against the strongest non-oracle paper configuration, including plain F. This distinguishes tracking from incremental borrowing.

`docs/paper/Online_Bayesian_Calibration.pdf`, Appendix F.10, Table 10; `calib/run_synthetic_highdim_projected_diag.py:583–646,816–830,919–925,1256–1258`; `calib/delta_gp.py:463–474,1704–1710`; `astra_consults.md:3434–3485`.

#### 5. Must-fix cost and overnight feasibility

The 3,600 figure is an **AddSin-specific cost proxy**. A general simulator needs up to \(64\times5\times128=40,960\) evaluations for profiles alone, plus 832 Jacobians per ordinary batch. Count forward calls, Jacobians, profile construction, adaptive-noise search and CPU time separately. Avoid cross-arm cache discounts. Include a budget-matched G0 since GM spends another 256 evaluations per cloud.

The paper budget is understated. At the assumed two minutes, \(48\times5\times2\) noise settings \(\times2\) repetitions costs **32 CPU-hours**, rising to 38.4 with plain F. Including the other estimated work gives approximately **7.3 hours on six cores under ideal utilization**.

Benchmark the adapter on development streams, vectorize simulator evaluation with parity checks, and use six single-thread workers. Prioritize P over V1/V2 and duplicate exploratory proposals if time is tight.

`F/pfd.py:150–163,809–837,858–910`; `F/exp_mem.py:12–50`; `calib/recall/dim_screen.py:706–739`; `calib/emulator.py:20–36`; `v524_spec.md:113–117`.

#### 6. Optional

Add a no-memory tempered birth without supplied boundaries, a shuffled-archive control, and storage-trigger diagnostics. Defer smoothing, veto redesign, drift and eight dimensions to stage 2.

**The decisive experiment is five-parameter S and D, with validated BRPC comparators and matched-cost G0.** The development evidence justifies that experiment now.

### Action
The specification is revised before coding: cause of the gate miss at three parameters in the discrepant family (development data only), jump share formula, conditional proper weighting, no unbiasedness claim for the self-built archive,
first visits against both references with bootstrap intervals, the paper's code compulsory including plain BRPC-F at its published settings, separate cost counts and a G0 at the memory filter's budget. The adapter for the paper's code is written in parallel.

## Consultation 52 (2026-12-24, Chicago): v5.25, borrowing the discrepancy

### Question
1. Are the design and the pilot code free of look-ahead, double counting and unfair advantage (mode 0 kernel values, the history check, the way the paper's prediction is produced)? Are rows of the same physical observation ever in both the stored history and the predicted batch, which would make the discrepancy gain a memory of rows instead of a regime? Check this in the stream construction explicitly.
2. Is the primary metric (n >= 2) defensible to a referee, and how should the whole-stream result stand beside it?
3. What must be fixed before coding, what is optional? Is a near-return or a held-out-rows variant needed now, using only existing data?
4. Does this experiment, together with the several-parameter study v5.24, support the claim "borrowing history beats BRPC"? State the strongest wording that would be honest if both come out as in their pilots.
Answer concisely with numbered points and file references.

### Answer
1. **The forecasting logic passes, with one genuine duplicate-row exception.**

   - Both methods respect the forecast clock. The four arms use closed segments and observations through \(t\). BRPC calls `predict_batch(newX)` before updating, and the oracle restart occurs inside `step_batch`. The response supplied to `predict_complete` is for diagnostics. See `pilot/p10_final.py:128–184`, `calib/run_plantSim_v3_std.py:1369–1389`, `tools/compare_brpc_plantsim.py:194–225`.
   - **Physical observations can repeat.** R4 uses four disjoint 48-row chunks per level, R20 uses 120+80. Row IDs are unique, but mode-1 observations **t=47 and t=180 are identical**, including revenue and theta. The existing duplicate exclusion applies only to v5.5. See `calib/recall/dim_real.py:372–373,393–399,764–779` and `physical_data.csv:1248,1381`.
   - I checked the saved particle forecasts. The duplicate entered borrowed history before its twin was predicted in **4/6 streams of each type**. Rescoring with both copies excluded changed the primary gains by less than 0.02 percentage points. Even excluding all 16 rows with repeated input vectors gives −28.1% / −21.3%. These are scoring exclusions without refitting. Row memorization cannot plausibly explain the gain.
   - Mode 0 supplies legitimate external training information, albeit an advantage. I verified identical input designs and zero common \((x,\theta)\) pairs. The gate is causal but in-sample because LOCAL theta already uses the checked responses. There is no duplicated GP likelihood in PF weighting. Describe the procedure as adaptive, modular prediction and qualify the blanket “no double counting” assertion. Arm 3 versus arm 1 is the cleanest attribution. See `pilot/p01_mode0_hyper.py:13–18`, `pilot/p10_final.py:92–125`.

2. **Keep \(n\ge2\) as the conditional primary endpoint.** It answers a legitimate question about prediction after observing the new segment once. Include every first visit and revisit, regardless of retrieval success. Give ALL equal visibility in the abstract and main table, alongside N1 and its squared-error share. Avoid saying the first batch is intrinsically unpredictable.

   One important metric distinction emerged from rescoring the six paired particle runs.

   | RMSE aggregation | R4 | R20 |
   |---|---:|---:|
   | Within-segment, \(n\ge2\) | −28.0% | −21.1% |
   | Whole-stream, pooled rows | −4.0% | −0.7% |
   | Whole-stream, mean of batch RMSEs | −19.0% | −6.0% |

   The runner calls the last quantity `y_rmse`, while its global RMS-normalized `y_rel_rmse` derives from pooled rows. Retain the specified pooled measure and report both explicitly. See `calib/run_plantSim_v3_std.py:885–924`. The comparator also changes from RRA 0.10 to RRA 0.05 for pooled ALL.

3. **Before coding, fix the following.**
   - Freeze a duplicate-handling rule common to every method, with an explicit physical-observation uniqueness check. Preserve the original replay as a comparability sensitivity.
   - Extend the future-response perturbation test to BRPC and verify complete theta trajectories. `pilot/p12_nolook.py` tests our methods only, and `p13_checks.py:10–27` compares rounded BRPC RMSEs.
   - Declare the study exploratory. Earlier `fable_review/code/a6_response.py:31–38` already examined 15 of the 30 proposed scoring splits per type. Report paired ranges and seed summaries without inferential confidence claims.

   **Optional now:** a fixed-kernel sensitivity without mode-0 fitting, followed by common detected alarms. A new held-out-row partition cannot undo previous exposure. Near-returns are unnecessary for the narrow exact-recurrence claim, but necessary before extending it to approximate recurrence. W tests wrong-level rejection only.

4. **No general claim that borrowing history beats BRPC.** The strongest honest wording, conditional on replication, is:

   > Under exact regime recurrence, historical information substantially improved two distinct online calibration tasks. On PlantSim replays with supplied change points, recalled discrepancy reduced one-batch-ahead response RMSE from the second batch onward by 28% and 21% against the strongest tested BRPC configurations, including 38% and 48% at revisits. Whole-stream reductions were 4% and 0.7%. Borrowed theta contributed little additional predictive accuracy. In separate three- and five-parameter synthetic experiments, a memory-based jump prior reduced early-return parameter RMSE by 27–58% against a guided restart supplied with change points.

   The last comparison is against R2. A direct multidimensional BRPC claim requires v5.24’s P comparison to succeed independently. See `docs/notes/v524_spec.md:36–39,86–111` and `v524_development.md:139–181`.

Read-only review completed. No experiments or reserved seeds/splits were run.

### Action
docs/notes/v525_spec.md with an amendment: the one repeated observation is left out of every score, three response measures side by side (the runner's y_rmse is the mean of batch RMSEs), look-ahead test for the paper's methods too,
exploratory wording, a kernel sensitivity without mode 0. Coding starts.

## Consultation 53 (2026-12-25, Chicago): v5.24, the gate at five parameters

### Question
You are consulted on the online calibration project in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, run no study seeds (1090-1092, splits 500-529, synthetic 6000-6999).
Read docs/notes/v524_spec.md (with Amendment 1 at its end), docs/notes/v524_derivation.md, and the uncommitted code in tools/recall_multi/ (readings.py, filters.py, jump.py, exact.py, streams.py). Your previous advice is consultation 51 in docs/notes/astra_consults.md. The study has not been run; seeds below are development seeds.
An independent review found no fault in the code, but the gate G as specified fails at d = 5 before anything else can be read: distance of a run to one much larger run divided by the arm's W5 RMSE, limit 0.25, is 0.42-0.54 in family D (d = 5), 0.20-0.37 in S, 0.27 in U, 0.20-0.33 in D at d = 3. The d = 3 conditions against the exact filter pass (at most 0.20; halving condition 0.30-0.47, limit 0.5).
Measured afterwards, 8 development streams per cell, two repetitions; columns = stay particles / jump points: 4,096/512; 16,384/512; 16,384/2,048; 65,536/512.
Monte Carlo share of the W5 RMSE (RMS difference of two repetitions / sqrt 2 / RMSE): D5 G0 .35 .30 .25 .26, GM .29 .26 .25 .28; S5 G0 .35 .26 .15 .20, GM .15 .15 .10 .10; D3 G0 .17 .11 .07 .13, GM .19 .12 .11 .21; U5 .14 .13 .18 .18 for both. In D5, 5 % of the batches carry 77-91 % of the squared Monte Carlo error.
Ratios: GM/G0 on W2: D5 .578 .580 .560 .571; S5 .356 .354 .385 .361; D3 .683 .653 .665 .648. GM/R2 on W1: D5 1.039 1.060 1.041 1.054; S5 1.065 .903 .918 .933; D3 .952 .953 .946 .916. GM/G0 on W5 in D5: .755 .781 .786 .793 (change +.038 [.005, .072]: G0's own noise flatters GM a little).
Seconds per run: 2, 4, 5, 11. The paper's code, W5 RMSE at 8,192 / 16,384 particles: BRPC-F D5 .713/.969, S5 1.721/1.670; B-BRPC-F D5 .468/.410, S5 .321/.305 (one run per stream).
Second finding, family D: in D5 the constant guess "prior mean" has RMSE .468/.475/.473 on W1/W2/W5; G0 has .553/.485/.335, R2 .515/.518/.328, GM .535/.281/.253. On first visits every filter, the restart that is told the change points included, is worse than the constant, also at d = 3. The mean target of the family (needs knowledge no arm has) scores .31 on all windows (.28 at d = 3).
My proposal:
(a) d = 3: gate unchanged. d = 5 and GM: the distance condition is replaced by (i) the factorised family and an unbiasedness test of the jump sample in S5 and D5; (ii) stability of the readings: every ratio used in S, M and P is computed at two sizes, 4,096/512 and 16,384/2,048, and a reading holds only if it holds at both; the Monte Carlo share from repetitions is printed. The study then speaks of the filter with a stated number of particles, not of the exact posterior at d = 5.
(b) our main size at d = 5 is 16,384/2,048; the paper's methods run at 8,192 and at 16,384 particles, the lower of them enters P*.
(c) family D: both constants are printed in every table; the headline "clearly better" also requires GM to beat the prior mean on W5 and W2 in D; on W1 in D the text says that no filter beats a constant, and the stop rule there is read as "no harm relative to a restart", nothing more.
Questions:
1. Is (a) legitimate as an amendment made before the study with development data only, and sound? If not, what gate should replace it? Is there an error in the reasoning that a Monte Carlo share of 0.25-0.35 does not matter for the ratios?
2. In D5, a few batches carry nearly all Monte Carlo error. What is the likely cause (multimodal posterior after a jump, the noise rule s_t^2 from the current batch, jump-evidence underestimates) and is there a cheap, principled remedy, or is it better left alone?
3. Why is every filter worse than the prior mean in the first two batches of a visit in D? Is it the misspecified likelihood (discrepancy treated as white noise) being overconfident, and would a tempered likelihood or a discrepancy term belong in the flat model? Does this undermine family D as a test of borrowing?
4. Are (b) and (c) fair to the paper's methods? Anything else that must change before the run? Separate must-fix from optional, and prefer the smallest change.
Answer concisely with numbered points and file references.

### Answer
**I would adopt (a)–(c) with a few amendments, and leave the filter itself unchanged.** The development results justify a study of finite-particle performance. They no longer justify claiming numerical fidelity to the exact posterior at five parameters.

1. **Gate G — legitimate, with two must-fixes.**

   Record Amendment 2 before the study, including the original gate failures and the development results motivating the change. Retain the exact-reference gate for the three-dimensional flat arms and F5. Retain the original larger-run distances as reported diagnostics, including GM at both dimensions.

   - For S5 and D5, check repeated estimates of both \(\int UL_t\) and \(\int\theta UL_t\) against independent high-precision references using different proposals. Prespecify batches, precision and tolerances. This checks the implementation empirically. Unbiasedness follows from the conditional weighting argument.
   - Require **every existing condition** of each decisive reading at both budgets, including confidence limits and stream wins. Include N and U, particularly given U's tight 1.03 threshold. Report paired changes between budgets. Agreement of decisions alone does not establish stability of effect sizes. S5 W1 moves from 1.065 to 0.918.

   The Monte Carlo share **does matter**. For share \(r\), repetition variance contributes \(r^2\) of MSE, or 6–12% here. Assuming independent repetitions, the corresponding ratio of conditional-mean errors is estimated by
   \[
   R_{\rm mean}=R_{\rm run}\sqrt{\frac{1-r_{\rm GM}^2}{1-r_{\rm G0}^2}}.
   \]
   D5 W5 at the smallest budget becomes **0.771 instead of 0.755**. At the proposed main budget it remains 0.786. This diagnostic cannot remove systematic particle bias. Print shares separately for W1, W2 and W5. Keep ordinary single-run risk as the primary score.

   References: `v524_spec.md:104–131`, `v524_derivation.md:49–73,97–109`, `readings.py:37–79,185–197`, `scores.py:41–74`, `exact.py:97–137`.

2. **D5 concentration — likely loss of competing modes during propagation.**

   My leading explanation is that a weak, multimodal first batch leaves several plausible regions. A later batch favours one that resampling has nearly extinguished. The small motion of 0.05 cannot readily recover it. GM adds the discontinuous storage decision and permanently finite 256-atom clouds.

   The noise rule can amplify this effect, but is identical across repetitions. Jump-evidence underestimation remains possible despite unbiasedness. The supplied aggregates cannot distinguish these mechanisms conclusively.

   **Optional cheap diagnostic:** locate the first divergence in the worst development episodes. Compare jump evidence, jump posterior means, stay ESS, jump mass and storage decisions. Repeat with jump randomness fixed and stay randomness varied, then reverse. The generator design already supports this.

   Leave the algorithm alone for stage 1. If the second-batch propagation is responsible, §5b's properly weighted two-batch refresh is the principled next experiment.

   References: `filters.py:54–55,92–105`, `jump.py:121–140`, `v524_derivation.md:122–136`, `v524_development.md:271–301`.

3. **Family D — a valid borrowing experiment with a weak first-visit estimator.**

   D draws a restricted population of projections, whereas the filter starts uniformly over the entire box. The target is a population \(L^2\) projection. Twenty random rows can favour a substantially different empirical projection, especially with structured discrepancy. The fitted minimum-SSE noise scale can further overstate information.

   Overconfidence is plausible, but point-estimate RMSE alone cannot establish it. The exact-filter results at three parameters already implicate statistical modelling rather than particle accuracy alone.

   **Keep the flat likelihood unchanged.** Tempering or modelling discrepancy would introduce another statistical model and complicate attribution. Reserve both for separate ablations.

   Print both constants, estimating the family mean independently of study targets. Make the existing shuffled-archive comparison GM/GS prominent in D5. It distinguishes useful recurrence from generic shrinkage toward the family's concentrated parameter distribution. GM's development W2 error of 0.281 even beats the informed constant's 0.31.

   References: `streams.py:106–127,138–154`, `calib/recall/dim_screen.py:281–315,332–370`, `readings.py:123–129`.

4. **Paper comparison — fair, subject to these must-fixes.**

   - Adopt 16,384/2,048. Preserve Amendment 1's published configurations, raw and clipped readings, and add the 16,384-particle matched-noise configurations. Choose P* once per cell by lowest pooled W5 RMSE across eligible configurations, including both larger budgets. Use identical streams throughout.
   - Account for P* selection in the uncertainty calculation. The simplest conservative solution is to require the upper confidence limit below one against every eligible configuration. The current code selects the winner before bootstrapping.
   - Keep G0+ budget-matched at both sizes. Report actual simulator, derivative and processor costs. Particle counts alone establish no cost equivalence.
   - Adopt the additional D headline conditions. On W1 retain 1.10 as an engineering stop rule. Claim noninferiority only when the upper confidence limit is below 1.10. Report whether the constant wins from the study results.
   - Update the specification, manifest checks and generated outcome language together. The current successful-gate sentence would overclaim.

   References: `v524_spec.md:180–199`, `arms.py:44–50,127–167`, `readings.py:153–177,193–212`, `run_v524.py:142–203`.

**Bottom line:** the early-return improvement looks robust enough to test. The first-visit comparison remains the vulnerable result. Freeze the amended design now, without further model tuning.

Read-only review completed. No files changed and no seeds were run.

### Action
docs/notes/v524_spec.md, Amendment 2: gate at d = 5 by the factorised family and repeated jump integrals, every reading at two particle budgets, configuration 4 for the
paper's methods, the upper interval end below 1 against every eligible configuration, constants beside family D, GM / GS required at d = 5. The filter is unchanged.

## Consultation 54 (2026-12-25, Chicago): v5.26, a model that predicts theta directly

### Question
You are consulted on the online calibration project in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, run no study seeds (1090-1092, splits 500-529).
The owner asked why we do not directly train a model that predicts theta (customer interarrival time) from the inputs and the response. Read docs/notes/v526_spec.md, the design of that baseline (pilot scripts and numbers in /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/), and for context docs/notes/v522_spec.md with its fourth amendment and tools/recall_compare/.
Questions:
1. Is the form right (ratio network over 30 levels with theta as an input; a batch as the sum of log ratios divided by 1 + (N-1) rho), and is it a fair representative of "directly predict theta", or would a reviewer say we built a weak opponent? Which stronger but still simple inverse model would they name?
2. Is INV10 (trained with response noise 0.10) rightly the main one and INV0 the alternative, given that the choice was made after a pilot on artificial data and the plant's noise is part of our own filter's knowledge?
3. Is the 2 x 2 comparison (inverse or forward, batch alone or in the filter) clean, and the rule for "better" sound? Any leak of plant rows?
4. Is anything larger than needed? The owner asked for a small exploratory run. What can be cut?
Separate must-fix from optional; answer concisely with numbered points and file references.

### Answer
**Keep the ratio network.** It is a credible inverse baseline. The biggest reviewer risk is making INV10 alone represent the entire inverse approach when the pilot already suggests INV0 could be considerably stronger on this plant.

#### Must-fix

1. **Qualify the mathematics.** Candidate θ as an input is legitimate. The network learns a posterior over candidates without receiving the true θ at inference. The product of \(q_i/\pi\) is correct under conditional independence and an independent simulator design. Between integer levels, the ratio is a learned interpolation. Dividing by \(1+(N-1)\rho\) is reasonable empirical tempering, with no guarantee that \(\rho\) represents an actual correlation. The single-network log probabilities of −1.15 versus −1.57 support the shared-logit architecture. [v526_spec.md:11–32](docs/notes/v526_spec.md#L11) · [pilot inv.py]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/inv.py#L94) · [p02.txt]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/p02.txt#L14)

2. **Fix the batch cross-validation.** The pilot pools out-of-fold predictions across folds before constructing batches. I verified that each fold contains only 5–13 held-out rows per level. Every 20-row batch therefore mixes different fitted ensembles, weakening the shared-error effect that \(\rho\) is intended to correct. Reaggregating saved predictions into same-fold four-row batches gave INV10 RMSE 0.87 versus the pilot's 1.05. Validate using one fitted ensemble per held-out batch, or retain the pilot constants as exploratory choices and remove the mandatory reproduction thresholds. [p03_levels.py:30–54]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/p03_levels.py#L30) · [v526_spec.md:99–100](docs/notes/v526_spec.md#L99)

3. **Give INV0 equal prominence.** INV10 is defensible as the primary comparison under the filter's assumed noise. But 0.10 originates from the old emulator's error on 24 held-out simulator rows. It is not measured plant observation noise. The pilot makes the distinction consequential.

   | Pilot RMSE, minutes | INV0 | INV10 | FWD |
   |---|---:|---:|---:|
   | Clean simulator, 20 rows | 0.52 | 0.69 | 0.47 |
   | Clean simulator, 4 rows | 0.64 | 1.05 | 0.75 |
   | Added noise 0.10, 4 rows, θ≥10 | 9.23 | 0.89 | 0.86 |

   The artificial pilot justifies robustness testing. It cannot establish which noise assumption fits the plant. Report both upfront and reserve an unqualified forward-superiority claim for agreement against both. [dim_real.py:100–103](calib/recall/dim_real.py#L100) · [p07.txt]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/p07.txt#L2) · [p06.txt]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/p06.txt#L6)

4. **Keep the 2×2, clarify its interpretation.** The shared filter and absence of supplied change points are sound. FWD alone adapts its noise to current responses, so this compares complete estimation procedures. Use fixed-noise FWD10 if claiming to isolate model form. Add the missing direct contrast **INV alone versus FWD free**. That answers whether the owner could dispense with filtering. Remove the claim that FWD's batch estimate can only be beaten through emulator misspecification. [v526_spec.md:36–41,66–79](docs/notes/v526_spec.md#L36) · [filters.py:48–58](tools/recall_refit/filters.py#L48)

5. **Repair the verdict and coverage rules.** The 0.05-minute threshold and four-of-five agreement are reasonable descriptive conventions. Report training-draw and particle variability separately. The proposed crossed SE double-counts the interaction component. Keep MODE0 outside the verdict as in v5.22, since θ varies within its batches. Most importantly, continuous central intervals cannot cover θ=30. PAPER's maximum coverage after excluding change batches is \(46/55=83.6\%\), making the proposed 85% threshold impossible. Judge coverage at 5–25 minutes and report 30 separately. [v526_spec.md:71–83](docs/notes/v526_spec.md#L71) · [v522_spec.md:100–107](docs/notes/v522_spec.md#L100) · [exact.py:36–46](tools/recall_grid/exact.py#L36)

6. **Correct the leakage wording.** I verified zero input-vector matches between all 2,400 plant rows and all 2,000 simulator rows. I found no plant-response training leakage into the inverse networks. However, the audit reads actual responses, and even artificial stream construction loads and standardizes them before replacement. Plant inputs and true trajectories also inform the pilots. Describe this as historical exploratory evaluation with frozen models. Keep whole-level targets strictly post hoc. [d00_facts.py:23–47]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/d00_facts.py#L23) · [dim_real.py:730–742](calib/recall/dim_real.py#L730) · [streams.py:95–105](tools/recall_compare/streams.py#L95)

#### Optional improvements and cuts

7. **The strongest simple reviewer suggestion is Deep Sets** — a small shared row encoder, mean pooling plus batch size, and a regression head predicting θ. Train on resampled same-level simulator subsets, splitting rows before assembling sets. Limited in-box support is a genuine weakness, but “cannot be trained” overstates it. A bin-integrated mixture-density network is another viable alternative. I would leave both for follow-up. Also drop the leave-level sensitivity unless omitted classes are removed from the training softmax denominator. Currently they remain negative examples. [v526_spec.md:14–16,88–90](docs/notes/v526_spec.md#L14) · [inv.py:96–114]( /private/tmp/claude-501/s/202570774666/scratchpad/v526_design/inv.py#L96)

8. **Make the exploration smaller.** Keep PAPER, five matched training draws, three particle seeds, INV0/INV10/FWD alone and free, NAIVE alone, A free, and the grid check. Keep R4 as an optional robustness table. Cut stage 2, MODE0 as a decision criterion, projected targets, additional artificial references, NAIVE intervals, and the paper-method competition. The latter also depends on v5.22 records absent from this checkout. [v526_spec.md:102–107](docs/notes/v526_spec.md#L102) · [stages.py:28–34](tools/recall_compare/stages.py#L28)

No files changed, networks trained, or study seeds run. The additional numerical checks used only existing saved predictions and input vectors.

### Action
docs/notes/v526_spec.md, amendment: one small stage (PAPER, R4 beside it), INV0 and INV10 side by side, FWD10 added, the question "can the filter be dispensed with" first, no combined SE, coverage at 5-25 min.

## Consultation 55 (2026-12-25, Chicago): code review of v5.25

### Question
Review code before a study run, in this repository (BRPC, branch recall-v5.2, last commit). Read-only: change nothing, do not start the study, run no scored stream (seeds 1090-1092, 1080-1082, splits 500-529 and those the spec scores).
Code: tools/recall_memory/, figs/recall/logs/s25_v525_run.sh, and tools/recall_compare/{__init__,emulators,particles}.py. Specification: docs/notes/v525_spec.md (its amendment wins); consultation 52 in docs/notes/astra_consults.md is your previous advice on it; the coder's choices are in tools/recall_memory/WORKDOC.md. One review already found no fault that affects the result.
Find what would make a conclusion wrong or unfair: use of future data or of knowledge other arms lack; wrong Gaussian-process algebra, noise, checks or weights for the borrowed discrepancy; the paper's methods run or forecast differently from their own runner, or the best configuration chosen unfairly; the repeated observation not left out everywhere; scores, intervals, pairing or readings that differ from the spec; a report sentence that claims more than was measured; a launcher or resume fault that would lose or mix results.
Answer with numbered findings, each with file:line, a concrete failure and severity (must fix before the run, or can wait), then one line: ready to run or not. Be concise.

### Answer
1. **Must fix before the run** — `tools/recall_memory/test_v525.py:757–760`. The mandatory grid check asserts only arms 1–4, excluding W despite its role in reading 6. It also reverses the specified denominator. A mock comparison passed with W differing by 16.7% and another passed with arm 4 differing by 1.005%.

2. **Must fix before the run** — `tools/recall_memory/memory.py:188–191,204–209`, `scores.py:52`. Arms 1k and 3k receive advance knowledge of the first boundary. Their N1 and ALL sensitivity comparisons include that privileged forecast. Exclude it from all four sensitivity arms. The primary readings are unaffected.

3. **Can wait** — `tools/recall_memory/report.py:58–61`. The success sentence attributes the entire arm 4/Best advantage to memory. I verified with invented scores that all readings can pass while memory *increases* PRED RMSE by 3.2% against arm 1. Attribute the incremental effect using arm 4/1 or 3/1.

4. **Can wait** — `tools/recall_memory/run_v525.py:166–169`, `figs/recall/logs/s25_v525_run.sh:35–41`. A missing manifest can be recreated over existing results. The launcher then skips nonempty files, including an old report, potentially declaring success under a different manifest.

5. **Can wait** — `figs/recall/logs/s25_v525_run.sh:47,61`. The worker override accepts values above two, violating the specification’s concurrency limit. The default is correct.

6. **Can wait** — `tools/recall_memory/scores.py:150–152`, `report.py:149–154`. The kernel sensitivity discards measures b and c despite amendment 2 requiring all three measures for every arm.

**Not ready to run.** Reviewed `cf8a087` read-only. No streams were run.

### Action
All six points are fixed before the run (commit after this one).

## Consultation 56 (2026-12-25, Chicago): code review of v5.27 (running)

### Question
Code review in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, never run seeds 1090-1092, 1080-1082, 7000-7999 or splits 500-529. Another study is running on this machine, so use one process at most.
v5.27: the simulator's error shared by all regimes, learned over closed regimes, in a particle filter for several parameters. Specification docs/notes/v527_spec.md, code tools/recall_shared/ (WORKDOC.md there says how it is built), launcher figs/recall/logs/s27_v527_run.sh. Its stage 1 has just been started and no result has been read; a flaw found now can still be reported before the results are. Two rules (C and STOP) were changed after development and before the run; say whether that is defensible.
One review found no fault that must be fixed.
Find what would make a conclusion wrong or unfair: use of future data, of the truth or of knowledge that other arms lack; wrong algebra or weights; the paper's methods run differently from their own code or their best configuration chosen unfairly; wrong scores, windows, pairing, intervals or readings that differ from the specification; reports that say more than the numbers. Answer with numbered findings, each with file:line, a concrete failure and severity (changes a conclusion, or minor), then one line with your verdict. Be concise.

### Answer
1. **Changes a conclusion** — `tools/recall_shared/readings.py:307–311`, `report.py:139–153`. Failed G suppresses only the outcome paragraph. Both reports still disclose every subsequent verdict and score, violating “nothing else is read.”

2. **Changes a conclusion** — `tools/recall_shared/readings.py:226–236`. A selects PB by the best raw or clipped RMSE, then strips `clipped` before calculating attribution. The selected size can have worse raw RMSE than its competitor, inflating the apparent filter advantage.

3. **Changes a conclusion** — `tools/recall_shared/readings.py:203–206,377`. P checks the 75% win requirement against P* alone, then declares superiority over every configuration. Another configuration can lose on aggregate RMSE and still win 12 of 32 streams.

4. **Changes a conclusion** — `tools/recall_shared/filters.py:118–120`, `readings.py:387–391`. A false closure after four batches can put the current regime’s own residuals into the archive for subsequent batches. Even V5U and first visits therefore cannot conclusively isolate learning across regimes.

5. **Changes a conclusion** — `tools/recall_shared/readings.py:318,360`. Missing N is described as demonstrated harm. A ratio of 0.99 with an upper bound of 1.11 fails V5_00’s W5 limit despite a favorable point estimate. Harm remains uncertain.

6. **Changes a conclusion** — `tools/recall_shared/streams.py:111–120`, `test_v527.py:479–486`. V5T mixes independent Gaussian curves without orthogonalizing or equalizing their norms. Constant magnitude and a 90° turn hold in expectation only. The test tolerates a 1.8-fold coefficient-norm difference.

7. **Changes a conclusion** — `tools/recall_shared/readings.py:253–261`, `docs/notes/v527_spec.md:116–117`. S specifies the candidate’s ratios, but GM can independently veto V5_25 even when G0 passes every limit.

8. **Minor** — `tools/recall_shared/report.py:111–118`, `docs/notes/v527_spec.md:146`. The mandatory negative factory finding is absent from the generated report.

**Verdict** — Correct the readings before disclosure. C and STOP are defensible on untouched streams as a directional claim and candidate-only adoption rule respectively, with both changes disclosed. I found no future-data leak or incorrect particle weighting. No study was run or result inspected.

### Action
Readings and report are corrected before any result of the run is read; no file that makes records changes. V5T's design stays, its text is corrected.

## Consultation 57 (2026-12-25, Chicago): review of v5.22 (ended)

### Question
Code review in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, never run seeds 1090-1092, 1080-1082, 7000-7999 or splits 500-529. Another study is running on this machine, so use one process at most.
v5.22: our particle filter and the paper's methods, nobody told a change point, under the old emulator and five new ensembles. Specification docs/notes/v522_spec.md with its amendments, code tools/recall_compare/, launcher figs/recall/logs/s22_v522_run.sh, results figs/recall/s22/stage1/tables.md and stage2/tables.md. The study has ended; your findings decide whether its conclusions stand.
Find what would make a conclusion wrong or unfair: use of future data, of the truth or of knowledge that other arms lack; wrong algebra or weights; the paper's methods run differently from their own code or their best configuration chosen unfairly; wrong scores, windows, pairing, intervals or readings that differ from the specification; reports that say more than the numbers. Answer with numbered findings, each with file:line, a concrete failure and severity (changes a conclusion, or minor), then one line with your verdict. Be concise.

### Answer
1. **Changes a conclusion** — `tools/recall_compare/report.py:215-220`, `scores.py:374-379`. Restart-conditioned RMSE pools changes but compares against `free` averaged over all changes. On P20/A, published RRA appears better at immediate restarts (0.325 versus 0.671). On those same six changes, `free` wins (0.310 versus 0.325). The secondary comparison reverses.

2. **Minor** — `figs/recall/s22/stage2/tables.md:648`. C-E on R4/E shows 100% immediate restarts and 0% missed. Actually 344 of 345 were immediate, with one missed change and 2.147 minutes of error. Integer rounding conceals the miss.

3. **Minor** — `tools/recall_compare/report.py:151-158`, `figs/recall/s22/stage1/tables.md:780-783`. R4 displays the union of A and Ac winners beside ours. This exposes a nonwinning configuration in each column despite the lowest-only rule (`docs/notes/v522_spec.md:109-110`). The verdict itself uses the correct winner.

4. **Minor** — `tools/recall_compare/report.py:361-374`. The staged reports omit the specified paired emulator gains and their particle variability, nominal early-visit MAE, and separate 10–25-minute aggregate (`docs/notes/v522_spec.md:31-33`). The underlying scores exist, but the requested comparisons are missing from the tables.

5. **Minor** — `figs/recall/s22/stage2/tables.md:94`. Calling E’s competitor weaker overstates the evidence. The candidate set is smaller, but the excluded A winner was never tested under E. Its advantage under A actually reverses under Ac.

**Verdict — The headline conclusions stand, including overall unclear.** I independently reproduced all six headline decisions from saved trajectories and found no consequential leakage, weighting, baseline, or pairing defect. The restart-conditioned comparison needs correction.

### Action
The headline stands. Minor points go into the next revision of the report; the table by restart case (finding 1) is not to be quoted for a comparison with free.

## Consultation 58 (2026-12-25, Chicago): review of v5.24 (ended)

### Question
Code review in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, never run seeds 1090-1092, 1080-1082, 7000-7999 or splits 500-529. Another study is running on this machine, so use one process at most.
v5.24: a particle filter with several calibration parameters against the paper's code on synthetic streams. Specification docs/notes/v524_spec.md, code tools/recall_multi/, results figs/recall/s24/report.md. The study has ended; your findings decide whether its conclusions stand.
Find what would make a conclusion wrong or unfair: use of future data, of the truth or of knowledge that other arms lack; wrong algebra or weights; the paper's methods run differently from their own code or their best configuration chosen unfairly; wrong scores, windows, pairing, intervals or readings that differ from the specification; reports that say more than the numbers. Answer with numbered findings, each with file:line, a concrete failure and severity (changes a conclusion, or minor), then one line with your verdict. Be concise.

### Answer
1. **Minor — Near-return gains are overstated.** `tools/recall_multi/streams.py:154–157` shifts each return independently from the original regime. Consequently, 11/160 N3 and 8/160 N5 returns exactly repeat an earlier shifted state. Excluding these from the saved scores changes N5 W2 GM/G0 from 0.605 to 0.735 and from 0.495 to 0.696. N still passes.

2. **Minor — GS intervals ignore dependence.** `tools/recall_multi/run_v524.py:309–311`, `scores.py:82–83`. Each stream supplies the next comparison’s archive, violating independent-stream bootstrap assumptions. Rechecking disjoint donor–recipient pairs still gives upper bounds below 0.81, supporting the recurrence conclusion.

3. **Minor — The equal-budget control is imperfect.** `tools/recall_multi/arms.py:62`, `filters.py:98–100`. G0+ budgets five clouds, while GM can retain 24. D5 GM averages 6,248 versus 6,144 forward calls at the smaller budget (`report.md:1481–1485`). Strict computational matching is unproven.

4. **Minor — The first-visit conclusion needs qualification.** `figs/recall/s24/report.md:8,159–168`. S fails on sharp streams, while D passes. In S5, GM/G0 is actually 1.000043 and 1.000117. Almost the entire restart disadvantage already exists without memory. The stop decision is correct.

5. **Minor — The exact comparator is mislabeled.** `tools/recall_multi/readings.py:177`, `report.md:162,175`. Rows labeled GM/E actually use E with restarts. Against ordinary E, the ratios are 1.045 and 0.941, versus the displayed 1.111 and 0.861.

6. **Minor — Paper diagnostics are inconsistent.** `tools/recall_multi/report.py:156–163`, `calib/run_synthetic_highdim_projected_diag.py:1114`. The report counts only particle restarts, whereas the runner counts all restart events. S5 P* therefore shows 14.9 instead of 39.4. Plain E also inherits F’s support diagnostics despite their different support mechanisms.

**Verdict — The prespecified decisions stand: G, M, N and U pass; S and P fail. I found no consequential leakage, weighting error or unfair P* selection. Stop after stage 1 and retain the qualified return-gain finding.**

### Action
The preset verdicts stand. Corrected reading: on first visits the filter with memory equals the one without (S5 GM/G0 1.00); the 11-18 % are against a restart that is told the change points. Near-return gains are to be quoted without the exact repeats (N3 0.735, N5 0.696).

## Consultation 59 (2026-12-25, Chicago): review of v5.26 (ended)

### Question
Code review in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, never run seeds 1090-1092, 1080-1082, 7000-7999 or splits 500-529. Another study is running on this machine, so use one process at most.
v5.26: a network that predicts theta directly from inputs and response, alone and inside our filter. Specification docs/notes/v526_spec.md, results figs/recall/s26/tables.md; find its code from the specification and its launcher in figs/recall/logs. The study has ended; your findings decide whether its conclusions stand.
Find what would make a conclusion wrong or unfair: use of future data, of the truth or of knowledge that other arms lack; wrong algebra or weights; the paper's methods run differently from their own code or their best configuration chosen unfairly; wrong scores, windows, pairing, intervals or readings that differ from the specification; reports that say more than the numbers. Answer with numbered findings, each with file:line, a concrete failure and severity (changes a conclusion, or minor), then one line with your verdict. Be concise.

### Answer
1. **Minor — Mislabelled log-score medians.** `tools/recall_inverse/scores.py:90,238–241` averages run medians. On PAPER at 5 minutes, `figs/recall/s26/tables.md:179–183` ranks INV10 free above FWD free (−1.997 vs −2.107). The pooled medians reverse that ranking (−1.914 vs −1.709).

2. **Minor — Filtering benefit needs qualification.** `figs/recall/s26/tables.md:75,131–138` says filtering helps all three models on R4. At the first batch after a change, filtering worsens RMSE in all five draws for each model. INV10 rises from 0.802 to 2.305 minutes.

3. **Minor — Training randomness is only partly matched.** `tools/recall_inverse/WORKDOC.md:50` claims identical initialization and batch order. `tools/recall_inverse/networks.py:76–84,141–143` uses different input widths, advancing PyTorch’s generator differently before shuffling. Validation rows match, minibatch orders do not.

4. **Minor — Cross-validation shares response information.** `tools/recall_inverse/cross.py:75–83` uses responses standardized with all 1,600 rows, including the held-out fold. This affects the independence of the simulator diagnostic only. No plant responses enter training.

5. **Minor — Paper comparison is stale.** `figs/recall/s26/tables.md:123,148,321` predates the completed v5.22 records. All six overlapping A trajectories match exactly. The amendment at `docs/notes/v526_spec.md:125` correctly excludes these methods from the verdict.

**Verdict — The four amended descriptive RMSE conclusions stand.** All reproduce from saved predictions, with no conclusion-changing leakage, weighting, pairing or scoring defect found.

### Action
The conclusions stand. Do not say that the filter helps at the first batch after a change on R4: there it hurts.

## Consultation 60 (2026-12-25, Chicago): review of v5.28 (before its run)

### Question
Code and design review before a study run, in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, never run seeds 1090-1092, 7000-7999, splits 500-529 or the new redraws 4100-4135. Another study is running on this machine, so use one process at most.
v5.28: a particle filter with theta constant inside a regime, jumps with hazard 0.05 and a jump law that remembers closed regimes, no change point given, against the paper's code on new redraws of the plant's rows, four rows a batch. Specification docs/notes/v528_spec.md, code tools/recall_static/, launcher figs/recall/logs/s28_v528_run.sh (all uncommitted). The idea came from three old redraws; v5.22 (docs/notes/v522_spec.md, figs/recall/s22/stage2/tables.md) is the study it follows.
Find what would make a conclusion wrong or unfair: use of future data, of the truth or of knowledge that other arms lack; a wrong particle algorithm (weights of the guided jumps, the Metropolis step, storing of a regime, evidence); the paper's methods run differently from their own code or the best configuration chosen unfairly (rule: the first 12 streams choose, all 24 judge); wrong scores, pairing, intervals or readings that differ from the specification; report sentences that say more than the numbers.
Two questions beside: (1) the expected gain under the new networks is 0.03 min and the limit for "clearly" is 0.05: is there a cheap, principled improvement of the filter that should be made before the run, in particular at the first two batches of a regime never seen before, where the paper's C-E is better (0.58 against 0.72)? (2) Which claim would this study support at best, given that every redraw reuses the same 1,200 rows?
Answer with numbered findings, each with file:line, a concrete failure and severity (must fix before the run, or can wait), then the two answers, then one line: ready to run or not. Be concise.

### Answer
1. **Must fix before the run — rival selection.** `docs/notes/v528_spec.md:31-33`, `tools/recall_static/readings.py:85-91`, `run_v528.py:84-87`. The code follows the spec but violates your stated rule. C-E is reselected using all 24, while a winning B-E or RRA is judged on only 12. A synthetic counterexample changed CLEARLY BETTER to UNDECIDED. Freeze the winning configuration at 12 and run it on all 24. Update the tests at `test_v528.py:314-326` too.

2. **Must fix before the run — inference after selection.** `readings.py:53-65,83-96`. The paired t calculation is correct for a fixed rival. Reusing the selection streams favours the rival and removes the usual 95% coverage guarantee. Prespecify the all-24 interval as descriptive and report the independent last-12 comparison alongside it.

3. **Can wait — asymmetric tuning.** `arms.py:27-28`, `figs/recall/s22/stage2/tables.md:94`. A's winning warm-up configuration is excluded under E. This follows the spec but weakens the comparator search. Include it under E too if affordable, or disclose the omission prominently.

4. **Can wait — invalid readings survive.** `report.py:84-99,124-125,154-158`. JSON assigns N to MODE0 and retains positive verdicts after R fails. Markdown also prints unqualified ensemble gains after failure. Suppress invalid verdicts in both outputs.

5. **Can wait — evidence terminology.** `filters.py:137-164`, `test_v528.py:105-115`. The test compares mean log evidence with the grid. It cannot establish unbiasedness, especially with adaptive Metropolis scales and particle-derived memory. Call this approximate pseudo-evidence.

6. **Can wait — overinterpretation.** `docs/notes/v528_spec.md:73-78`, `report.py:103-115`. An undecided M cannot attribute P to constant theta. A positive mean interval does not establish consistent gains across streams. State the exact-return assumption and describe NO HARM as within the specified tolerance.

I found no substantive error in the guided weights, Metropolis target, birth-time memory, storage timing, causal likelihood, paired scoring or paper-runner wiring. I checked saved records and synthetic scoring only, without running a study or changing files.

**1. Improve the filter before running?** No change to the primary method. Matching 0.58 instead of 0.72 on those ten of 288 batches would improve overall RMSE by approximately **0.008 min**, holding everything else fixed. A worthwhile separate variant would learn the memory share from past jumps' posterior probabilities of being returns. This preserves more uniform jump mass early, without knowing which regimes are new. Keep the 0.05 threshold.

**2. Strongest defensible claim.** Conditional on these historical rows, frozen emulators and the specified replay mechanism, the filter achieves lower mean theta RMSE than the selected published-code configuration on unseen row groupings and regime orders, with exact recurring levels and no supplied boundaries. R4 uses 1,152 of the 1,200 rows per redraw (`calib/recall/dim_real.py:372`). Generalization to new plant observations remains untested.

**Not ready to run.**

### Action
Not started. Points 1 and 2 are fixed before the run (rival frozen on the first 12 streams and run on all 24; the last 12 give the independent comparison); points 3 to 6 are fixed or disclosed in the same revision.

## Consultation 61 (2026-12-25, Chicago): second review of v5.28 (before its run)

### Question
Second review, before the run, in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, build or score no redraw 4100-4123 or 4130-4135, never run seeds 1090-1092 or 1080-1082 or splits 500-529. One process at most.
v5.28 (docs/notes/v528_spec.md, tools/recall_static/, launcher figs/recall/logs/s28_v528_run.sh) was corrected after your first review, which is consultation 60 in docs/notes/astra_consults.md. The rival is now chosen by tools/recall_static/choice.py on the first 12 R4 redraws among 14 configurations per emulator, written once to selection.json, and the winner alone runs on the other 12; the verdict on all 24 is descriptive and the last 12 stand beside it. C-E with warm-up 1 (noise 0.10, and adaptive noise) is a rival under A and E.
Check: (a) whether your points 1 to 6 are really fixed; (b) new errors in the selection step, the runner's five parts, stop and resume, the paired readings on 24 and on the last 12, and the sentences of the report; (c) whether the added adaptive-noise configuration runs the paper's own code correctly and fairly. Do not repeat the review of the filter.
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then one line: ready to run or not. Be concise.

### Answer
Consultation 60’s six points are addressed. Synthetic checks confirmed correct selection and paired intervals for all three possible winning methods. The adaptive C-E configuration uses the paper’s detector and the correct emulator-specific noise.

1. **Must fix before the run.** `tools/recall_static/faults_v528.py:71`, `test_v528.py:337`, `streams.py:38-42`. Fault 41 disables the guard, so its test actually builds real redraw 4100 before failing. Mock the underlying stream builder. This violates the pre-run specification even though it produces no score.

2. **Can wait.** `run_v528.py:298-301`, `report.py:69-73`. A damaged `selection.json` can dispatch an unselected configuration, even oracle `C-E matched`, before the report detects it. Validate the frozen choice before winner execution.

3. **Can wait.** `run_v528.py:108-111`. If a winner record disappears after a completed report, resuming regenerates that record but skips the existing report. Its numbers and consistency checks can remain stale.

4. **Can wait.** `report.py:95-99`. Losing all three MODE0 jobs for one ensemble produces an E comparison averaged over four ensembles. Losing just one job suppresses E entirely. Require the complete planned group.

5. **Can wait.** `report.py:112-117,153-154`. The introductory definition attributes gains to beating the published-code rival, although M measures improvement over `static`. Name M’s comparator explicitly.

The review was read-only. No study or prohibited redraw was run.

**Not ready to run.**

### Action
All five points fixed before the launch and the changes reviewed again. Redraw 4100 had been built five times in memory by a planted fault, without a score; the specification says so and the redraw stays in the study.

## Consultation 62 (2026-12-25, Chicago): review of v5.29 (before its run)

### Question
Code review before a 5-6 hour run, in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, build or score no redraw 4300-4341, never run seeds 1090-1092, 7000-7999 or splits 500-529. One process at most.
v5.29: with no method told the change points, does borrowing the learned discrepancy (response minus emulator) from remembered regimes beat the paper's BRPC in predicting the response, without hurting theta, on replayed plant rows (4 rows per batch, main; 20 rows per batch)? Specification docs/notes/v529_spec.md, code tools/recall_borrow/, launcher figs/recall/logs/s29_v529_run.sh. It reuses tools/recall_static/ (v5.28, which you reviewed; report figs/recall/s28/report.md) and follows v5.25 (docs/notes/v525_spec.md).
Find what would make a record or a conclusion wrong or unfair: the predictive mixture and the kernel fits (algebra, data used, timing); look-ahead or duplicated rows; the paper's forecast scored at another moment or with other information than ours; the 14 configurations not run fairly; the choice on the first half for response and for theta, frozen; readings, intervals, pairing, limits and their qualifications; the runner's resume and frozen-choice logic; a report that says more than the numbers.
Also answer: (1) from the second batch after a change ours is ahead by 35-40 % in development, over the whole stream by 0-3 %, because the first batch after a change carries over 90 % of the squared error. What is the strongest claim that a hostile referee would accept? (2) Is there a fairer or more useful score than either?
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then the two answers, then one line: ready to run or not. Be concise.

### Answer
## Findings

1. **Must fix before the run** — `tools/recall_borrow/run_v529.py:176–180`, `figs/recall/logs/s29_v529_run.sh:12–15`. The package, specification and launcher are absent from HEAD. The study will refuse to start. Commit all three, including the gitignored launcher.

2. **Must fix before the run** — `tools/recall_borrow/discrepancy.py:53–56`, `tools/recall_memory/streams.py:110–114`. Both copies of observation 47/180 survive when they occur together in borrowed history and neither occurs in the current or forecast batch. I reproduced this. The implementation follows v5.25’s narrower exclusion rule, whereas v5.29 promises that a copy is never borrowed. Resolve that discrepancy before freezing.

3. **Must fix before the run** — `tools/recall_borrow/run_v529.py:262–269`, `report.py:40–65`. Selection takes row IDs from one emulator’s record. Reporting overwrites them with the last emulator’s. A damaged row ordering can silently mispair forecasts and truth despite matching stored digests. I reproduced this with synthetic records. Require identical row IDs, segments and truth across emulators before selection and reporting.

4. **Can wait** — `tools/recall_memory/kernel.py:72–78`, `tools/recall_borrow/arms.py:40–47`. The likelihood gradient checks out, but an unsuccessful optimizer termination with a finite objective can win. Record convergence and check all six fits. Mode 0 also shares all 1,200 input vectors with mode 1, although no identical input–theta pair. This is an offline information advantage over BRPC.

5. **Can wait** — `tools/recall_borrow/discrepancy.py:44–68`, `laws.py:94–96`. The specified mixture is implemented correctly. It averages theta and store membership separately, losing their dependence. A two-particle example gives different modular and joint forecasts. Describe it as modular prediction, avoiding claims of an exact Bayesian posterior predictive mean.

6. **Can wait** — `tools/recall_borrow/test_v529.py:335–348`. The look-ahead test reuses the original adaptive noise trajectory after changing future responses and skips the explicitly adaptive configuration. Recompute noise and cover B-E and RRA too. Inspection found the actual forecast timing correct (`calib/run_plantSim_v3_std.py:1374–1389`).

7. **Can wait** — `tools/recall_borrow/readings.py:72–76,121–131`. I reproduced `YES` with history helping REV but harming PRED and FIRST. This follows the frozen rule, yet an unrestricted headline would overclaim. Also, `LOSS NOT EXCLUDED` suppresses a conflicting later-half `LOSS`. Print both readings and retain the explicit tolerances.

8. **Can wait** — `tools/recall_borrow/report.py:95–102`, `calib/recall/dim_real.py:353–373`. The report unconditionally says the whole stream hardly moves and that nothing predicts a change. R4 changes every 12 batches. Both methods actually forecast N1. Describe their failure to anticipate it, and identify the ALL comparator as the PRED-selected rival.

I found no other material defect in the 14-configuration allocation, separate first-half Y/T choices, winner dispatch, ordinary interruption recovery, ensemble averaging, pairing or Student-t calculation. All eight v5.28 grid checks passed. Review and synthetic checks were read-only. No study or reserved redraw was run.

## 1. Strongest defensible claim

Conditional on these replayed rows, exact recurrences and frozen emulators, the **complete procedure** improves one-batch-ahead RMSE from the second batch of a true regime onward. Development suggests 35–40% against BRPC, with borrowing alone contributing approximately 19% on R4 and 12–14% on R20 under E. Whole-stream improvement is small.

Claim theta noninferiority within 0.05 minutes only if the frozen later-half test passes. No claim about new plant data or general forecasting superiority.

## 2. A more useful score

Use **mean per-batch RMSE over every forecast batch** as a prespecified secondary endpoint. It includes changes without requiring boundary labels and reduces their disproportionate influence. It is also the paper runner’s actual `y_rmse` (`calib/run_plantSim_v3_std.py:885–886`).

In v5.25, R4’s whole-stream ratio was 0.814 by this measure versus 0.963 by pooled RMSE (`figs/recall/s25/tables.md:36–39`). Keep both original endpoints and the frozen rival. No additional forecasts are needed.

**Not ready to run.**

### Action
Not started. Findings 1 to 8 are fixed before the run; the mean per-batch RMSE over every forecast batch is added as a secondary endpoint fixed in advance.

## Consultation 63 (2026-12-25, Chicago): second review of v5.29 (before its run)

### Question
Second review, before the run, in this repository (BRPC, branch recall-v5.2). Read-only: change nothing, start no study, build or score no redraw 4300-4341, never run seeds 1090-1092, 7000-7999 or splits 500-529. One process at most.
v5.29 (docs/notes/v529_spec.md, tools/recall_borrow/, launcher figs/recall/logs/s29_v529_run.sh) was corrected after your first review, consultation 62 in docs/notes/astra_consults.md. Main changes: discrepancy.history (repeated observation borrowed at most once), run_v529.paired (same rows, segments and truth in all records of a stream), arms.kernel (convergence), choice.response (secondary score: mean per-batch RMSE over every forecast batch), report.outcome, readings.but and together, the look-ahead test for all 14 configurations.
Check: (a) whether your findings 1 to 8 are really fixed; (b) new errors in the changed code; (c) whether anything in checks or planted faults can build a study redraw. Do not repeat the rest of the review.
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then one line: ready to run or not. Be concise.

### Answer
Findings 1, 3–6 are fixed. The secondary BATCH score is correct, and the look-ahead check recomputes noise for all 14 configurations.

1. **Can wait** — `tools/recall_borrow/laws.py:72–76`, `discrepancy.py:38–42`. Finding 2 is functionally fixed. Merging stores can produce regime order 2,1,3,4, retaining the later duplicate. Only one survives, and the observations are identical.
2. **Can wait** — `tools/recall_borrow/readings.py:68–70,123–127`. Finding 7’s later-half loss is fixed, but FIRST ratio 1.010 [1.005, 1.015] produces both `HARMS` and `NO PRICE`. Print the 1.02 tolerance explicitly.
3. **Can wait** — `tools/recall_borrow/report.py:104–111`. Finding 8 is partly fixed. PRED 0.900 with N1 error shares of 25% and 5% gives ALL 1.013. The report still claims one batch outweighs the others, despite neither share exceeding half and the advantage reversing.

No listed check or planted fault can build a study redraw. The independent builder guard catches the disabled outer guard (`test_v529.py:47–59,424–428`, `faults_v529.py:74–78`). Static review only. No runs or changes.

**Ready to run.**

### Action
Points 2 and 3 (two sentences of the report) corrected before the launch; point 1 changes no number.

## Consultation 64 (2026-12-26, Chicago): design of v5.30 (before it is coded)

### Question
Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC. Read only: change no file, start no study job, do not open figs/recall/s29 (a study is running).
Review the DESIGN in docs/notes/v530_spec.md (draft, not coded yet) before it is coded. Context: docs/notes/v528_spec.md, tools/recall_static/, figs/recall/s28/report.md, docs/notes/v522_spec.md, docs/notes/astra_consults.md entries 57-63. Development scripts: /private/tmp/claude-501/s/202570774666/scratchpad/v530/.
Aim: one particle filter for constant, returning and drifting theta with nothing set per data set; the owner's larger goal is to beat the paper's BRPC clearly by borrowing history.
Answer, most important first:
1. Is the probability model and its particle version correct (a movement scale per regime, plug-in hazard and scale prior, stratified ancestors with at least 64 per scale, new regimes carried with all seven scales, Metropolis step at q = 0)? Any double use of data in the plug-in counts, any weight error?
2. Is the drift test SWING fair and informative (sorting the 1,200 rows of mode 0 along sine paths; ties; choice of the rival on 12 redraws)? Does re-ordering rows create anything a filter or a rival profits from wrongly?
3. Are the readings K, F, G, P and the YES rule sound, are the tolerances 0.02 and 0.05 min defensible? 
4. WALK and MIX have no rival: keep, change or drop?
5. Is the study worth about five hours, given that a win over BRPC under drift is unlikely under the new emulators? If something else has clearly more value for the aim with the old data, name the one thing and say why.
Give concrete corrections to the text and formulas. Separate what must change before coding from what is optional. At most 700 words.

### Answer
**Revise before coding, then run.** The filter is fundamentally sound as an adaptive, plug-in particle filter. The biggest experimental omission is a comparison that isolates what borrowing history contributes to `learn`.

## Must change before coding

1. **Correct the hazard and define the counts precisely** (`v530_spec.md:16–19`, development `pf.py:19,50–56`). With zero-based batches, force a birth at batch 0. Before batch \(t\ge1\), there have been \(t-1\) possible transitions, so use
   \[
   h_t=\frac{1+n_t}{20+t-1}.
   \]
   The prototype gives \(1/21\) at the first transition instead of \(1/20\). Count every recorded change, including short regimes. For each eligible closure ending at \(e\), add exactly once
   \[
   c_q\leftarrow c_q+\sum_i w_{e,i}\mathbf1(q_i=q).
   \]
   Retain counts when clouds are replaced. Apply updates only from the batch after detection. This is the **marginal** scale posterior across all surviving births, whereas the draft implies conditioning on the recorded regime. Earlier observations can influence multiple votes. No likelihood is multiplied twice, but this feedback can reinforce mistakes. Call these empirical pseudo-counts.

2. **Write the complete particle weights** (`:22–25`). For class mass \(W_q\), allocation \(N_q\), and \(C\) clouds, the unnormalized weights are
   \[
   w_{\rm stay}=(1-h_t)W_qL_t/N_q,
   \quad w_U=h_t(1-m)p_t(q)v_j,
   \quad w_M=h_tm p_t(q)L_t/(256C).
   \]
   Here \(v_j\) already includes likelihood and proposal correction. Set \(m=0\) without clouds. The floor of 64 and sevenfold birth expansion are correct. No extra factor of seven. For \(q=0\), target the frozen \(J_b\prod_{s=b}^{t-1}L_s\) before weighting by \(L_t\). The prototype’s component-conditional Metropolis step is also valid **if its extra origin indicator is retained**. Compute the diversity trigger within the zero class. Special-case \(Q=\{0\}\) with prior 1 (`pf.py:15` divides by zero). Remove unnormalized birth pruning from the reference grid (`gf.py:25–26`). Simulator costs can differ through Metropolis and storage.

3. **Make SWING reproducible** (`:45–59`). Permute intact \((x,y,\theta)\) rows. I verified 201 theta levels after rounding to nine decimals, 199 occurring six times. Randomize ties independently on both rankings. Implement the omitted period rejection (`dgen.py:22`). Rank matching produces a distorted sine when cycles are incomplete. Report realized batch steps and within-batch theta SD by period. Faster paths increase model mismatch and can advantage adaptive noise. Neither filter receives improper information from sorting itself. Ensure the rival adapter actually reads mode 0 (`recall_compare/streams.py:130`).

4. **Tighten the verdict** (`:65–72`). K and F are reasonable noninferiority tests. Their margins are defensible historical conventions, without demonstrated operational significance. Use upper bound below margin for PASS, lower bound above margin for EXCESS LOSS, otherwise INCONCLUSIVE. Retain G and the conjunctive YES for R4/SWING only. Require R for `free-q` too and check paired particle/grid contrasts, since opposite 0.02 errors permit 0.04 distortion. Failed R means WITHHELD. Freeze the rival after 12 as proposed. Make the last 12 primary for SWING P and all 24 descriptive. R4’s frozen comparison can use all 24.

## Optional changes and priority

5. **Keep MIX, demote WALK.** MIX uniquely tests switching within one stream. Randomize nearest-row ties and report realized paths and early return losses separately. WALK is expendable. Reflection followed by rank matching neither preserves its stated SD nor reproduces the filter’s truncated transition.

6. **Highest-value change — replace `memory h` with `learn m=0` if budget binds.** Keep hazard and scale learning identical. Measure borrowing on R4 and MIX, including first visits. In v5.28, E’s descriptive BRPC advantage was 0.240 minutes, while memory contributed 0.049. Moreover, all three MODE0 prototype runs stored zero clouds (`p2.txt`). A drift win there cannot demonstrate borrowing.

Five hours are worthwhile for unification and the independently frozen R4 comparison. A YES alone would leave the owner’s larger question unanswered.

Read-only review. No jobs started, files changed, or s29 results accessed.

### Action
All four required changes accepted. WALK dropped, MIX kept without a rival, `memory h` replaced by `learn m=0` with a reading of its own (what borrowing adds). Coding started.

## Consultation 65 (2026-12-26, Chicago): code review of v5.30 (before its run)

### Question
Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC. Read only: change nothing, start no study, never build or score redraws 4500-4599, never run seeds 1090-1092, 7000-7999 or splits 500-529. One process at most.
Review v5.30 before its run: docs/notes/v530_spec.md, tools/recall_learn/, launcher figs/recall/logs/s30_v530_run.sh (all uncommitted). Your design review was consultation 64 in docs/notes/astra_consults.md.
Check: (a) whether your four required changes and the new arm `learn m=0` are correctly done in text and code; (b) errors in weights, hazard, pseudo-counts, look-ahead, streams (SWING, MIX), the rival's input rows and selection, readings and the report's words; (c) whether any test, planted fault or trial can build a study redraw; (d) particles were 0.009 min worse than the grid on synthetic SWING in the mean of 6 runs (one up to 0.028), and reading R withholds a word above 0.02: enough particles, or a flaw?
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then one line: ready to run or not. Be concise.

### Answer
1. **Must fix before the run** — `tools/recall_learn/streams.py:64–68,91–107,115–121,136–147`. The redraw guard lives in `make` alone. A direct development call to `own`, `swing` or `mix` can construct a reserved order. Guard the underlying builders too. I found no such escape in the supplied tests, planted faults or launcher trials. The test wrappers intercept the deliberate probes (`test_v530.py:42–53,392–396`).

2. **Must fix before the run** — `docs/notes/v530_spec.md:79,89`, `tools/recall_static/choice.py:23–28`. The specification omits the exclusion of the opening regime from first visits. The code consequently scores five first visits on R4 and three on MIX. State that convention explicitly before freezing.

3. **Must fix before the run** — `docs/notes/v530_spec.md:64–66`, `tools/recall_learn/run_v530.py:115–132,152–161`, `figs/recall/logs/s30_v530_run.sh:45–49`. The promised repeat search for previously used seeds is absent from the launch checks. Digest comparisons cover earlier streams, but cannot establish seed freshness. Repeat the search manually or add it to preflight.

4. **Can wait** — `v530_spec.md:131`, `report.py:125–127,142–144,151–154`. “Both sets” is ambiguous. The headline can say BETTER on the last 12 while all 24 are UNDECIDED or WITHHELD. Specify the two sets, show both outcomes together and print R separately for each.

5. **Can wait** — `report.py:180–187`, `tools/recall_static/choice.py:20–28`. MIX’s `late` combines 96 drifting batches with 80 constant batches. Label it explicitly or separate them. The MODE0 heading can also claim every configuration ran after an optional rival job failed.

6. **Can wait** — `v530_spec.md:35`, `filters.py:39,101`, `test_v530.py:75–81`. Draw-for-draw equivalence requires overriding the generator tag. Qualify the claim. Otherwise the corrected hazard, pseudo-counts, weights, Metropolis target, grid pooling and `learn m=0` are sound. I found no look-ahead, SWING ordering, rival-input or selection error.

7. **Can wait** — `v530_spec.md:111–112`, `readings.py:38–43`, `test_v530.py:202–213`. Keep 1,024 stay particles. R checks mean errors and paired contrasts, so one 0.028 discrepancy does not fail it. The 0.009 mean warrants attention, but six runs under one ensemble cannot establish systematic bias. Replicated synthetic comparisons at twice the particles would strengthen assurance.

**Not ready to run.**

### Action
Findings 1 to 6 are fixed before the launch; 1,024 particles kept (a second reviewer measured particles minus grid -0.002 min, SD 0.015 per run).

## Consultation 66 (2026-12-26, Chicago): second review of v5.30 (before its run)

### Question
Second review, before the run, in this repository (BRPC, branch recall-v5.2). Read only: change nothing, start no study, build or score no redraw 4500-4599, never run seeds 1090-1092, 7000-7999 or splits 500-529. One process at most.
v5.30 (docs/notes/v530_spec.md, tools/recall_learn/, launcher figs/recall/logs/s30_v530_run.sh) was corrected after consultation 65 in docs/notes/astra_consults.md: guards in own/swing/mix, a preflight search for used seeds (unused.py), the opening regime in the specification, P shown on the last 12 and on all 24 with separate R, labels of MIX and MODE0, launcher.
Check: (a) whether findings 1 to 6 are really fixed; (b) new errors in the changed code, including whether the seed search can stop a resumed run because of the study's own records; (c) the launch path. Do not repeat the rest of the review.
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then one line: ready to run or not. Be concise.

### Answer
Consultation 65 findings **2, 4, 5 and 6 are fixed**. Findings 1 and 3 remain incomplete.

1. **Must fix before the run** — `tools/recall_learn/streams.py:49–55,74–77,102–105`. The guard covers only 66 integers. Direct builders accept reserved gaps such as 4524. A string `"4530"` also bypasses the guard before conversion to an integer.

2. **Must fix before the run** — `tools/recall_learn/unused.py:20–22`. The search misses `{"unit":["R4",1080,4500,4500]}` in a generically named record and `{"seeds":[4530]}`. The current scan found zero uses. **Resume is safe** because `run_v530.py:186–196` returns before searching and `unused.py:17,31` excludes `s30`.

3. **Must fix before the run** — `figs/recall/logs/s30_v530_run.sh:34–37`. A check invoking the launcher without both development variables selects study mode and clears `V530_CHECKS`, defeating the safety interlock. The supplied development tests avoid this path.

4. **Must fix before the run** — `tools/recall_learn/run_v530.py:59,177–179`, `.gitignore:10`. The package and specification remain untracked, and the ignored launcher is absent from HEAD. The launch will refuse this checkout. Commit all three, force-adding the launcher.

**Not ready to run.**

### Action
Findings 1 and 2 fixed (the guard covers the whole block 4500-4599 and numbers given as text; the search reads lists of seeds and units; still 0 uses). Finding 3: calling the launcher without the development settings is how the study is started; left as it is. Finding 4: committed.

## Consultation 67 (2026-12-26, Chicago): design of v5.31 (before it is coded)

### Question
Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC. Read only: change no file, start no study job, do not open figs/recall/s30 (a study is running). One process at most. Never run seeds 1090-1092, 7000-7999, splits 500-529, or build streams 31100-31599 or redraws 4500-4599.
Review the DESIGN in docs/notes/v531_spec.md (draft, not coded). Context: v5.24, v5.27, v5.29 and v5.30 specifications in docs/notes, their packages under tools/, docs/notes/astra_consults.md entries 56-66. Prototypes: /private/tmp/claude-501/s/202570774666/scratchpad/v531/.
Aim: a particle filter with several parameters that beats the paper's BRPC clearly by borrowing history.
My own decision so far, please judge it: the YES rule was written after development had shown that BRPC-F is about level with us under pure drift, and it compares D with a weaker shared rival. I want to drop the single YES. Instead: one answer for streams with returning levels (C, M, I), and a separate answer for D against D's OWN best rival; the shared rival ONE only as a table row.
Answer, most important first:
1. Is the guided move with its ancestor choice and weights correct (including truncation, the mixture bound, two Gauss-Newton steps, the class floors)? Is the forecast coherent (residuals at the theta of their own batch, pi_0 for a store, the kernel chosen on the last four closed regimes, no look-ahead)?
2. Are the generator, the discrepancy (projection at theta_t, mean square 0.10, additive features against an additive kernel) and cell I fair to the paper's code? What would a sceptical reader call rigged, and which single change removes most of it?
3. Is the paper's code used at its best (configurations, particles, s_t, clipping, rivals per cell)?
4. Readings, limits, my change above, power with 12 streams for P; multiplicity.
5. R at d = 5: single runs are 10 to 40 % of the RMSE away from a 65,536-particle run. Is a check on the mean RMSE enough?
6. Is the study worth coding now, or does something else serve the aim better? What can be cut without loss?
Give concrete corrections; separate what must change before coding from what is optional. At most 800 words.

### Answer
**Drop the single YES. I support your proposed split.** The development-informed rule gives D an easier comparator precisely where the method struggles. Separate conclusions for recurrence and pure drift are scientifically stronger. Keep ONE as the deployment comparison in the table.

**Worth coding after the following revisions, conditional on v5.30’s outcome.**

## Must change before coding

### 1. Particle filter and forecast

**The guided move is correct.** Conditional on the first systematic resampling, the expected sum of weighted contributions is
\[
(1-h)\frac{W_q}{N}\sum_i\int K_q(x_i,u)L_t(u)f(u)\,du.
\]
The second systematic selection has the required expected offspring counts. Both factors of \(N\) are correct. The bound of 25 holds. Two uphill Gauss–Newton steps are sufficient for validity. The missing truncation adjustment in the Laplace ancestor score affects efficiency only. Keep the Student proposal untruncated, with zero weight outside the box, as in `pf31.py:67–78`.

Class floors, birth replication and the frozen-birth Metropolis target are correct. Specify the covariance regularizer and count distinct **vectors**, rather than first coordinates (`pf31.py:118`).

**The forecast is causal and reasonable as a modular continuation forecast.** Own-path residuals and birth-time store responsibilities are right. Three corrections are needed.

- `pf31.py:148–158`, `fc32.py:63–65` mix the current response with a stored path already averaged over both static and moving particles. If \(\pi_0\) represents static membership, condition the other component on \(q>0\), with consistent conditioning on which particles cover that row. For a moving return, use birth theta for the static-store reconstruction. Alternatively declare the existing interpolation heuristic. Never substitute zero simulator response when no surviving path covers a row.
- `fc32.py:45–48` detects new history by its length. At the archive cap, replacement can leave that unchanged. Trigger kernel selection by closure identity. Specify the pre-closure refitting schedule. Keep kernel learning identical in `m=0`.
- `tools/recall_shared/paper.py:47–48` installs \(s_t(Y_t)\) before forecasting \(t\). The current fixed-support forecast mean is unaffected, but variance sees future information. Predict first, then install noise and assimilate. Test future-response perturbations with noise recomputed.

### 2. Generator and fairness

**Delete the assertion that tangent projection makes generating theta the global L2 target.** Orthogonality establishes stationarity on the reference design. Another basin can win. `gen32.py:34–55` searches approximately, checks drift every fifth batch and permits failures. Score generating theta explicitly and independently audit projection disagreement across all batches. Report rejection rates and realized discrepancy energy. The 0.10, 55% and interaction shares are nominal expectations before projection and selection.

A sceptic will see exact returns, screened ambiguity, reduced discrepancy and a kernel added after seeing additive development results. I helps, but retains half the favorable structure.

**My single strongest change would be to replace I’s discrepancy with full-input random Fourier features from the BRPC runner’s RBF construction**, retaining the recurrence design and nominal energy. Freeze it without development tuning. This gives the rival a genuinely favorable discrepancy family.

### 3. Paper comparison

The eight F configurations are credible, but insufficient for an unrestricted best-BRPC response claim. Include expanding-support B-BRPC-E and C-BRPC-E at 16,384 in selection, plus fixed-noise 0.2 sensitivity. F’s requested 128 support points normally become 20. Also correct “isotropic” — BRPC fits ARD lengthscales (`calib/delta_gp.py:369`).

Keep matched adaptive noise, raw and clipped theta, separate frozen T/Y winners per cell, and independent evaluation halves. Select by geometric mean consistently. Report actual computational costs.

### 4. Readings and power

Require P and Y on C/M, Y on I, H on C and B on C/M/I for the recurrence conclusion. Report H on M regardless. Give D independent P/Y conclusions against its own winners. Report actual storage on D — development `out/t4.txt` already shows false closures.

On five development M streams, I calculate `recall/own` **0.62 on REV but 0.97 on PRED**. Show both, alongside ALL and first visits. Attribute only the measured incremental gain to history.

Keep the practical thresholds, but claiming *at least* 15% or 10% requires the upper interval endpoint below 0.85 or 0.90. For separate confirmatory claims use Holm adjustment. A strictly conjunctive claim needs no internal multiplicity adjustment.

At 12 streams, approximate unadjusted power for M superiority at 0.60 is 99% with log-SD 0.36, falling to 61% at 0.72. D noninferiority within 10% has only 10–13% power at equality. Expect inconclusiveness.

### 5. Numerical reliability

**Mean RMSE alone is insufficient.** On development M 31001, two 4,096-particle runs scored 0.246 and 0.273 against BRPC’s 0.256, reversing the winner. Restore v5.24’s two-budget checks for headline contrasts, including `m=0` and forecasts. Report replicate disagreement and basin switches. Withhold unstable conclusions.

## Optional cuts

Cut d=2 rival runs first, retaining the grid checks. Then cut K. Redirect savings to numerical replication and more held-out M streams. Preserve the borrowing ablations.

Read-only review completed without study execution or accessing s30. One file-listing command briefly used a two-process pipeline.

### Action
The single YES is dropped for two answers (returning levels; drift against its own best rival). All required corrections accepted; cell I gets a full-input discrepancy of the kind the paper's code assumes, frozen without development runs. d = 2 rivals, cell V and reading K cut, more held-out M streams. Coding started.

## Consultation 68 (2026-12-26, Chicago): code review of v5.31 (before its run)

### Question
Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC. Read only: change nothing, start no study, build no stream with seeds 31100-31599, never run seeds 1090-1092, 7000-7999 or splits 500-529, build no redraw 4500-4599. One process at most.
Review v5.31 before its run: docs/notes/v531_spec.md, tools/recall_several/, launcher figs/recall/logs/s31_v531_run.sh (all uncommitted). Your design review was consultation 67 in docs/notes/astra_consults.md. v5.30 has ended with YES (figs/recall/s30/report.md).
Check: (a) whether your required changes are correctly done in text and code; (b) errors in the guided move, weights, counts, forecast (moving theta, pi_0, rows no particle covers), kernel choice, look-ahead for us and for every rival; (c) generator and cell I (the coder reports a mean square of .05-.08 after projection, 45-55 % of it still additive: is this cell still an honest test?); (d) the paper's code called at its best, E and F variants; (e) selection, held-out halves, readings, Holm, the check at the larger budget, the report's words; (f) whether any test or planted fault can build a study stream.
Answer with numbered findings, each with file:line, a concrete failure and "must fix before the run" or "can wait", then one line: ready to run or not. Be concise.

### Answer
1. **Must fix before the run** — `tools/recall_several/report.py:107–126`. R checks mean **theta** RMSE across every stream, even for Y and B. Forecast RMSE could move 20% and still pass. Check each contrast’s actual endpoints on its own scoring streams, including both recall and own for B.

2. **Must fix before the run** — `readings.py:102–119`, `docs/notes/v531_spec.md:70–73`. Holm uses ordinary-budget p-values alone. With DRIFT ineligible, RETURNING can pass at ordinary p = 0.020 despite large-budget p = 0.040. Require the larger p across budgets for each component. The existing Holm step-down itself is correct.

3. **Must fix before the run** — `report.py:141–153`, `readings.py:24–25`. RETURNING can say YES despite theta being WORSE on I and borrowing hurting theta on M. Its headline implies success throughout. Name the required cells and endpoints explicitly. Holm protects the positive answers only; label NO as triggered by an unadjusted adverse contrast.

4. **Must fix before the run** — `docs/notes/v531_spec.md:58–59,97,106`, `streams.py:96–106,228–239`, `report.py:142–143`. **Keep I unchanged.** It is an honest challenge. Even the unprojected RBF here naturally has about 60% of its expected centered variance in additive effects. Projection and screening change its covariance. The reported 45–55% is in-sample centered additive R². Remove the exact-kernel and no-advantage claims.

5. **Must fix before the run** — `streams.py:234–239`, `report.py:193–195`. The largest reported gain includes nearby improvements. The report can show zero better distant basins alongside a positive “largest gain of it.” Restrict that gain to qualifying distant basins.

6. **Must fix before the run** — `docs/notes/v531_spec.md:117`, `arms.py:29–33`, `report.py:47–52,182–184`. The promised six-hour fallback dropping large `learn m=0` on D breaks reporting. Remove that fallback or implement explicit missing-budget handling.

7. **Must fix before the run** — `run_v531.py:138–148`, `.gitignore:10`. The acknowledged uncommitted checkout will refuse launch. Commit the reviewed package and specification, including the force-added launcher.

8. **Can wait** — `forecast.py:103–120`. Particles below the weight cutoff retain their weights but receive zero simulator predictions. Evaluate them or renormalize. Otherwise the guided move, weights, floors, counts, birth target, moving paths, row-conditioned static share, uncovered rows and kernel schedule check out.

9. **Can wait** — `rivals.py:32–54`, `run_v531.py:196–214,241–246`. Detector-free BRPC-E is absent and could improve response despite matching BRPC-F’s theta. Say “best of ten.” The requested B/C E and F variants, adaptive noise timing, geometric selection and held-out allocation are correct. I found no forecast look-ahead.

10. **Can wait** — `report.py:29,174`. The literal `| raw` or `| clipped` in T’s name splits its Markdown table row and shifts every score.

11. **Can wait** — `test_v531.py:39–52,385–391,678–688`, `faults_v531.py:72–76`, `figs/recall/logs/s31_v531_run.sh:32–35`. No supplied test or planted fault can build a study stream. The launcher still deliberately clears the checks interlock in study mode. Static review only, one process, no study execution or changes.

**Not ready to run.**

### Action
Findings 1 to 6, 8, 9 and 10 are fixed before the launch, 7 by the commit. Finding 11: calling the launcher without the development settings is how the study is started.

## Consultation 69 (2026-12-26, Chicago): code review of v5.32 (before its run)

### Question
Review of study v5.32 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v532_spec.md, all of tools/recall_prior/, figs/recall/logs/s32_v532_run.sh, and what they import from tools/recall_learn, tools/recall_several and tools/recall_multi. Do not open figs/recall/s31 and do not run study streams.

Question of the study: with the particle filter otherwise identical, does a prior after a change made of each stored regime (`ours`) beat one broad prior fitted to all stored regimes (`pooled`), a reset, the last regime only, and sticky iHMM weights?

There is ONE review round, so report only what matters, ordered by severity:
1. Errors that can change an answer: the law weights and importance weights, the pooled Student law (derivation, truncation constant), the iHMM counts, table counts and evidence weighting of the concentrations, k = j excluded, what the oracle is told and when, the origins of particles after stay/Metropolis moves, RET/FIRST assignment, ratio directions, the words of Q1 to Q4 and W.
2. Unfairness: is `pooled` a fair and strong version of the critical rival? Is `ihmm` fair? Do the arms really differ in the jump law only? Is cell K a fair decisive cell?
3. Sentences the spec would allow that the design cannot support.
For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part you checked and found right. Do not ask for more tests or safeguards unless an answer depends on them. At most 900 words.

### Answer
**Pre-launch verdict — revise before launching.** The principal concern is whether the comparison isolates the jump law. I also found a discrepancy in how `ihmm` learns its concentrations.

Read-only review completed. No study streams were run, and `figs/recall/s31` was left unopened. Bare Python filenames below refer to `tools/recall_prior/`. Spec references are to `docs/notes/v532_spec.md`.

## Findings, in severity order

1. **High — Unequal sampling budgets confound Q1.** `filters.py:165–172`, `recall_several/filters.py:40–49`, spec 14–16, 31–32. With five clouds, `ours` evaluates 1,792 jump locations against `pooled`’s 512. Even large runs give 3,328 versus 2,048. A narrow returning basin missed by the guided proposal gets 256 dedicated attempts under `ours`. Correct importance weights do not eliminate finite-sample differences. W cannot exclude this explanation. **Fix:** use a common, fixed-budget proposal combining guided and cloud draws, weighting every arm by its own \(J_t/r_t\), where \(r_t\) is the proposal density.

2. **High — Concentration evidence differs from the probabilities actually served.** `laws.py:96–108,155–159,173–175`, `filters.py:126,178–184`, spec 37–38. Consider A→B→A→D, with promptly detected closures, \(a=g=1\), and the returning A recognised confidently. At D’s birth, the A row gives new-state probability \(1/5\). Closing A adds B→A. When D closes, its evidence uses \(1/6\). It also substitutes a hard predecessor for the probability mixture originally used. **Fix:** retain each pair’s predictive probabilities at the inferred birth and score those upon closure. Alternatively, explicitly define this as retrospective evidence on the sequence of closed states.

3. **High — Merging states loses current-state probability.** `laws.py:77–85,155–159,169–176`. Clouds centred at 0.50 and 0.70 merge upon storing 0.59. Counts transfer to the first state, while particle origin mass on the second becomes “none”. Consequently a regime originating entirely from the second can jump back to its merged identity despite \(k=j\) exclusion. **Fix:** maintain state aliases and aggregate `who` through them before computing weights, preserving historical birth laws.

4. **Medium — Self-passages affect table counts despite being impossible under the jump rule.** `laws.py:89–94,103–108`. A→A after a false closure contributes another incoming table, although its evidence is skipped. With START→A and \(g=1\), the probability of A from an unknown state rises from ½ to ⅔. Merges can create the same effect. **Fix:** exclude diagonal passages from jump counts and tables, including after merges.

5. **Medium — W changes replication as well as particle count.** `arms.py:18–19,35–36`, `scores.py:39–43`, `report.py:94–99`. An arm with equally likely RMSEs 1 and 3 has two-run RMS \(\sqrt5\) when one of each occurs, versus single-run geometric mean \(\sqrt3\). A stable rival at 2.1 can reverse the comparison without any particle-count effect. **Fix:** match repetition counts and aggregation for W.

6. **Medium — The four-way Brier score is improper.** `scores.py:71–78`, spec 63. With three equally probable returning levels, truthful probabilities give loss \(8/9\). Assigning 0.30 to each and 0.10 to an impossible stay improves it to 0.86. Grouping wrong states using the realised truth causes this. The bins also omit zero-probability states, hiding `last`’s unsupported returns. **Fix:** score fixed categories by true level, aggregating duplicate clouds, and include every active state in the bins.

## Fairness and permissible conclusions

7. **`pooled` is credible but deliberately diffuse in K.** `laws.py:52–57`, `streams.py:65–84`, spec 28–32, 48–49. With five accurately estimated clouds having sample SD 0.30 and centred at the box centre, its untruncated predictive SD is already 0.465 before within-cloud inflation. K also repeats a finite, separated set exactly. **Fix:** describe K as a fair clustered exact-return challenge against this particular regularised prior. Remove the assertions that pooling is correctly specified there and costs no efficiency.

8. **`ihmm` is a reasonable plug-in rival, with limited interpretation.** `laws.py:87–99`, `report.py:166`, spec 34–40, 98–100. Three identical passages contribute one table, whereas [Yiu et al., equation 31](https://arxiv.org/pdf/2604.14322) allow multiple tables. Random ordering still forbids consecutive repeats and fixes visit totals. **Fix:** call it an HDP-inspired weighting heuristic. Remove the inference that large \(a\) proves order teaches nothing.

9. **Some decision sentences overreach.** `readings.py:29–46`, spec 73–79, 114–115. Q3 can declare harm solely from ALL in N, even with improved FIRST in K. Q4 can say “NO DIFFERENCE SHOWN” with BETTER in C and WORSE in K. **Fix:** name the specific winning windows, report conflicting effects explicitly, and restrict Q1 to the first two batches of exact returns. Q4 alone establishes nothing specifically about return-time performance.

10. **Oracle timing conveys change information.** `laws.py:193–201`, spec 41–42. Receiving NEW identifies a true boundary even though hazard remains unchanged. **Fix:** say the oracle receives boundary-timed information without forcing a jump.

## No finding

- **Law and importance-weight algebra**, including \(T/U\), cloud weights and movement-scale replication (`filters.py:130–172`).
- **Student derivation and truncation formula** (`laws.py:51–66`). The covariance inflation is a plug-in approximation. The truncation probability uses 40,000 fixed Monte Carlo draws.
- **Ordinary passage direction, specified table convention, conditional self-exclusion, oracle selection and fallback, stay ancestry and accepted Metropolis origins.**
- **RET/FIRST assignment, squared-error aggregation, ratio directions, Q1/Q2 conjunction and ordinary-versus-large word comparison.**

### Action
Finding 1: every arm gets the same number of tries. 2: kept, named retrospective evidence. 3 to 6: fixed. 7 to 10: wording. One review round, as agreed.

## 70. Review of v5.33 before the launch (2026-12-26, effort xhigh)

### Question
Review of study v5.33 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v533_spec.md, all of tools/recall_apart/, figs/recall/logs/s33_v533_run.sh, and what they import from tools/recall_prior, tools/recall_learn, tools/recall_several and tools/recall_multi. Do not run study streams (seeds 33100-33229). Tests and planted faults are being run by someone else.

Question of the study: when theta and the simulator's discrepancy return apart, does the particle filter still recognise the right old theta, how much does borrowing help or harm theta, and which evidence should decide: theta alone (rho = 0), the whole response (rho = 1), or both (rho = 1/2)?

There is ONE review round, so report only what matters, ordered by severity:
1. Errors that can change an answer: the bracket and its weights, B_k (conditioning, tau^2, same residual theta), the cut c_t, whether any row counts twice, the Metropolis target, moving particles, the importance weights after equalising the tries, the streams (projection of every new error at the same theta, the construction and check of D's masked regimes, who counts as a return), RET / FIRST / MASK assignment, ratio directions, the words of W and Q1 to Q4.
2. Unfairness: does any arm get an advantage beyond its rule? Is `response` a fair stand-in for recognition by the whole response? Is D a fair worst case, and is theta identifiable enough there for the error against the generating theta to mean harm?
3. Sentences the specification would allow that the design cannot support.
For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part you checked and found right. Do not ask for more tests or safeguards unless an answer depends on them. At most 900 words.

### Answer
**I would fix the mask selection and origin scoring before launch.** The main filter equations check out. The larger concern is what the study can conclude from its scores.

Read-only review, including numerical examination of D’s six development seeds in BRPC. No study streams, filter runs, tests or planted faults were run. File references below are relative to `tools/recall_apart/` unless otherwise indicated.

## Findings, in severity order

1. **D can have nearly indistinguishable competing projection targets.** `streams.py:97–101,203–211`, `tools/recall_shared/streams.py:66–76`, `docs/notes/v533_spec.md:12–16`. Development seed 33002, masked level 8, passes with a 25.1% coordinate-profile gap. Integrating over the uniform input law by quadrature and refitting all five coordinates from both starting points gives losses 0.056523 and 0.057540, only **1.8% apart**, with one coordinate differing by 1.83. The audit only detects a *better* distant fit. D is a fair stress case for generating-theta RMSE. A claim of harm to a clearly identifiable projection is much weaker. **Fix** the interpretation or require the 20% gap against jointly refitted competing basins. Report masked ambiguity separately from base ambiguity.

2. **D ranks and accepts copies using the wrong distance.** `streams.py:85–92,127–137,167–180`. The search uses 800 rows, the projection 3,000. After projection the response difference contains the additional tangent correction, so `(1-c)²m` is no longer its squared distance. Development 33002, level 8, records 0.05428 versus 0.05845 under the input law. Rankings and the 0.08 cutoff can change. Compute the distance from the constructed curves on common reference rows, including in pruning. The 24-candidate restriction also precludes claiming the nearest possible response. Say “closest found among screened candidates.”

3. **Second-batch recognition can relabel an earlier birth.** `scores.py:68–72`, `filters.py:68–73,171–179`, `tools/recall_prior/laws.py:195–197`. Suppose state 2 represented A when a particle was born. That batch closes B, whose mistaken estimate replaces A’s cloud under state 2. At the next batch the particle’s earlier A mass is scored as B. Map `before[t]` using `levels_of(..., t-1)` and `now[t]` using `levels_of(..., t)`, then add by level.

4. **Equal tries are conditional on each arm’s archive size.** `filters.py:150–160`, `arms.py:33–38`, `tools/recall_prior/filters.py:168`. If `reset` distinguishes six levels and `theta` merges a mask into five, their ordinary budgets are 3,584 and 3,072. This can favour `reset` in D. Use a common predetermined total per batch and subtract each arm’s atom count from its guided allocation, or qualify the equal-budget claim. No privileged truth access found.

5. **The bracket has an uncontrolled tail approximation.** `evidence.py:24–25,115–142`. `density` drops the error term before evaluating its gain, while `gain` retains it. For \(a_kS_k=10^{-26}U\) and \(\log B_k=62\), the omitted contribution at rho 1 is approximately \(8.4U\). This can change origins and Metropolis acceptance. Prune using a bound on the product or evaluate it in log space. I have no evidence this case occurs frequently.

6. **Q2(a) overclaims what `response` establishes.** `readings.py:51–60`, specification lines 41–46,77–78,84. It is a fair comparison within this modular family. Its integrated evidence contains the working likelihood divided by the fresh GP density, and the cut suppresses direct change evidence. It cannot establish that whole-response recognition generally fails or that an ordinary iHMM suffices. Also, BETTER in A and an interval of [0.9,1.5] in B produces “enough.” Require a noninferiority bound or say B is undecided.

7. **Q1 and Q4 do not isolate their claimed mechanisms.** `readings.py:43–50,87–92`, `forecast.py:13–23`, specification line 124. Lower RET RMSE can coexist with wrong origin labels. Describe Q1 as borrowing benefit and give right-level probabilities alongside. Q4 changes the fitted filter and pools closures differently. `theta` own/recall errors of 1/1.2 and `both` errors of 2/2 can pass B despite worse absolute forecasts. Restrict the conclusion to the measured within-arm ratios. The proposed hybrid of theta-only recognition and separate discrepancy recognition was never run.

8. **MASK10 cannot establish persistence.** `readings.py:25,71–81`, specification line 108. Doubling error in batches 1–2 alone worsens MASK10. Say “averaged over ten batches” or separately score batches 3–10 before claiming lasting harm.

## No finding

- `evidence.py:41–113`, `filters.py:103–169`. Mixture coefficients, closure averaging, GP conditioning, nugget, common residual theta, cut arithmetic, Metropolis history, moving-particle ancestry and importance corrections check out. No duplicated likelihood factor. The cut guarantee is conditional on current history. \(B/A\) is reciprocal posterior mean precision, incorrectly called the inverse-gamma mean in `test_v533.py:153`.
- `streams.py:68–77,142–200`, `scores.py:23–51`, `readings.py:16–37`. Reprojection at each returning theta, visit ordering, mask identities, RET/FIRST/MASK assignment, repetition averaging, ratio directions, W and the prescribed Q1–Q4 decision logic check out, subject to the interpretation issues above.
### Action
Finding 1: confirmed; every level and copy must beat its jointly refitted rivals by 20 %. 2 to 5: fixed. 6 to 8: wording, and batches 3 to 10 of masked regimes as a score without a word. One review round, as agreed.

## 71. Review of v5.34 before the launch (2026-12-26, effort xhigh)

### Question
Review of study v5.34 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v534_spec.md, all of tools/recall_mix/, figs/recall/logs/s34_v534_run.sh, what they import from tools/recall_prior, and figs/recall/s32/report.md. Do not open figs/recall/s33 and do not run study streams.

Question: does the mixed prior after a change (1/4 uniform, 1/4 pooled Student law, 1/2 over the stored regimes), found promising in v5.32 without a reading fixed for it, keep the gain at returns and reduce the cost where nothing returns, on new synthetic streams? The rule recommends a switch only if (a) `both`/`ours` on ALL in N is BETTER, (b) the upper end on RET in C and K is <= 1.05, (c) the large runs agree.

There is ONE review round, so report only what matters, by severity: errors that can change the answer (arm mapping, weights, budgets, seeds, streams equal in law to v5.32's, score and ratio directions, the decision rule and W); unfairness; the power calculation; sentences the specification allows that the design cannot support. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Verdict — The implementation matches the intended decision rule on complete records.** I would correct the power calculation and narrow the claims before launch. No study streams were run, and `s33` remained unopened.

### High severity

**1. Power is overstated for the required agreement.**  
`docs/notes/v534_spec.md:40–48`

The published numbers reproduce single-budget noncentral-t power almost exactly. The correlation assumed between ordinary and large runs is unspecified. Requiring both to pass reduces power.

I independently simulated one million normal-log experiments per scenario, assuming correlation 0.8 between budgets and independent cells.

| True RET ratio | Stated joint RET power | Recalculated with W |
|---|---:|---:|
| 0.970 | 0.94 | 0.901 |
| 0.985 | 0.75 | 0.657 |
| 1.000 | 0.42 | 0.305 |

N at 0.96 gives 0.704 versus the stated 0.78. At RET 0.97 and N 0.96, overall switch probability is approximately 0.634.

The historical SDs check out. Smallest fix — specify correlation, simulate all six inequalities jointly, and report sensitivity to correlation. Qualify the 0.025 boundary guarantee by the normal-log assumption.

**2. Retaining the gain over pooled is untested by the decision rule.**  
`docs/notes/v534_spec.md:8,32–37`, `tools/recall_mix/readings.py:35`

Suppose RET `ours/pooled` is 0.99 and `both/ours` is 1.03 with narrow intervals. The switch can pass even though `both/pooled` is 1.020. Likewise, N improvement need not eliminate the pooled advantage. v5.32 already illustrates this with 1.016 [0.989, 1.045] (`s32/report.md:74`).

Smallest fix — describe success as superiority over `ours` in clustered N and 5% noninferiority to `ours` on early exact returns, specifically for geometric-mean RMSE ratios. Avoid claiming preserved superiority over pooled, zero loss, or per-stream guarantees.

### Medium severity

**3. Incomplete records can reverse the recommendation.**  
`tools/recall_mix/report.py:20–40`, `tools/recall_several/readings.py:47–54`

With fabricated records, 23 N ratios of 0.95 and one of 1.90 gave KEEP. Removing the adverse large repetition gave SWITCH. A null theta coordinate also gave SWITCH because the resulting NaN pair was silently discarded. The normal writer is atomic, limiting exposure.

Smallest fix — require exactly two repetitions, finite correctly shaped estimates, and the planned paired sample size for every decisive contrast.

**4. Equal budget is conditional on archive size.**  
`docs/notes/v534_spec.md:23–24`, `tools/recall_prior/filters.py:168–175`, `tools/recall_several/filters.py:40–49`

v5.32 N archive counts imply approximately 2,181 versus 2,114 ordinary jump candidates per batch for `both` and `ours` (`s32/report.md:177,180`). Large runs use 2,048 + 256C.

Smallest fix — document both budgets and report realized counts. Avoid claiming identical computational expenditure.

### No finding

- Arm mapping, mixture weights, empty-memory fallback, shared random numbers and distinct repetitions.
- Seed allocation, development separation, and generator equivalence to v5.32.
- RET/FIRST/ALL selection, squared-error averaging, paired ratio direction and t intervals.
- Strict `<1`, inclusive `≤1.05`, W, WITHHELD, conjunction and multiplicity treatment. All 15,625 fabricated threshold combinations passed.

**Launch prerequisite:** `run_v534.py:103–105` will currently refuse the uncommitted package and specification. Commit both and force-add the ignored launcher before starting.

### Action
Finding 1: confirmed; power recomputed with both kinds of runs, streams raised to C 48, K 140, N 36. 2: claims narrowed. 3: the report stops on incomplete records. 4: both budgets stated.

## 72. Review of v5.35 before the launch (2026-12-27, effort xhigh)

### Question
Review of study v5.35 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v535_spec.md, all of tools/recall_range/, figs/recall/logs/s35_v535_run.sh, and what they import from tools/recall_apart and tools/recall_prior; for background figs/recall/s33/report.md and figs/recall/s34/report.md. Do not build or run study streams (seeds 35000-35299).

Question: over which range of rows per batch (20, 10, 4, 2), offset of the returning theta (0 to 8 posterior sd) and number of parameters (5, 2, 1) does borrowing help theta, and where does it start to do harm? Two laws, `theta` and `mix`, are asked the same questions separately.

There is ONE review round, so report only what matters, by severity: errors that can change the answer (offset and its covariance, subsetting of rows, projection of the true theta, checks of identification, arm mapping, budgets, score and ratio directions, order of the claims, W, harm); unfairness between arms; the power calculation; sentences the specification allows that the design cannot support. Say also whether large runs at 8 sd are needed for the harm reading there. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Verdict — keep the design, tighten the claims before launch.** I found no error in the primary numerical comparisons. The main risks concern interpreting harm, the offset scale and what the comparisons establish.

### High severity

1. **Harm onset is overstated.** `tools/recall_range/readings.py:89–105`, `test_v535.py:277–281`, `docs/notes/v535_spec.md:56–57`. The test itself produces “HARM at returns, offset: from 2” when only 2 and 8 show harm. Four does not. “HARM, not at returns” also appears when a RET comparison is WITHHELD. With 66 unadjusted comparisons per law, the first positive result cannot establish an onset. Replace these headlines with “First tested RET harm signal” and “Harm detected elsewhere, RET unresolved.” List all flagged values and mark ordinary-only findings individually. Describe 10% exclusions as pointwise bounds on geometric mean ratios.

2. **Posterior SD and identification are oversold.** `v535_spec.md:25–34`, `recall_range/streams.py:98–144`, `recall_several/streams.py:97–118`. The implemented covariance is the specified Gauss–Newton approximation. Projection guarantees stationarity on 3,000 reference rows. On development K8 seed 35900, level 1’s first noiseless visit refitted 2.15 nominal SDs away, reducing SSE from 8.000 to 7.650. The finite basin search cannot guarantee global identification either. Call the unit a *local reference posterior SD* and the target the generating theta passing the stated screens. Remove the assertions that 2 SD is indistinguishable and that visit three must be farther from visit one than \(k\). Opposing steps can cancel.

3. **K8 needs a sensitivity check for a substantive harm conclusion.** `recall_range/arms.py:12–14`, `recall_apart/filters.py:163–170`, `recall_multi/filters.py:23`. Ordinary runs suffice for the explicitly qualified exploratory reading. I recommend adding K8 to `MANY` for all four arms before launch and applying W. Earlier studies tested different conditions. Large runs still move only 256 atoms per cloud, so agreement checks particle-budget sensitivity without establishing convergence of tail sampling.

### Medium severity

4. **Unsupported attribution.** `v535_spec.md:22–23,55,60,76`. N4 measures replacing the variance rule at four rows. Separating the loss due to rows requires a corresponding told-variance BASE. Likewise `mix` versus `pooled` changes total borrowed mass from ½ to ¾, so Q2 cannot isolate recognition. An inconclusive P1 cannot establish nothing remains to gain. Restrict each sentence to the observed comparison.

5. **Power interpretation.** `v535_spec.md:63–70`, `recall_range/report.py:206–210`. The single-comparison power table reproduces correctly. At log-SD 0.43, however, power for 20% harm is 0.512, contradicting the blanket below-25% statement. The expected 1.65 false harm calls is an upper bound before W. With correlation 0.9, approximately 1.40 survive. Qualify both statements.

6. **JSON exposes forbidden readings.** `recall_range/report.py:69–84,234`. N4, C4 and LATE can receive BETTER/WORSE labels, as can gains beyond a stopped sequence. Store these as diagnostic statistics and explicitly distinguish eligible claims.

### No finding

Previous-visit covariance calculation and Cholesky direction, row/noise subsetting, reprojection, application of both identification screens, arm mapping, equal try budgets, truth blindness, RMSE aggregation, ratio directions, fixed claim order, W and harm thresholds all checked correctly.

BRPC development checks passed. No study streams were built or run. No files changed.

### Action
All six findings accepted. 1: harm is listed by tested value, no onset. 2: unit called a local reference posterior sd, two claims removed. 3: large runs added at 8 sd. 4: attribution to the rows and to recognition removed. 5: power sentences corrected. 6: no words stored for diagnostic cells.


## 73. Review of v5.36 (learned residual variance) before launch

### Question
Review of study v5.36 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v536_spec.md, all of tools/recall_noise/, figs/recall/logs/s36_v536_run.sh, and what they import from tools/recall_range, tools/recall_apart and tools/recall_prior; for background figs/recall/s35/report.md. Do not build or run study streams (seeds 36000-36299, redraws 4800-4839).

Question: does learning the residual variance inside the particle filter (`learned`: variance integrated out per particle; `running`: one plug-in number per stream) recover the loss that the present `rule` has with few rows per batch, without harm at 20 rows, and does borrowing history still help under it?

There is ONE review round, so report only what matters, by severity: errors that can change the answer (the marginal density and its truncation at the noise floor, sufficient-statistic updates, resampling and moves, the variance law at a birth and its cap, whether P(birth) is a true Bayes factor, use of a batch before it is scored, arm mapping, budgets, score and ratio directions, order of the claims, large runs, harm); unfairness between arms; sentences the specification allows that the design cannot support. Say also whether adding the noise floor after a development run on old plant redraw 1080 is disclosed well enough, and whether the fixed rule that recommends `running` or `learned` is sound. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Verdict — revise the decision rules before launch.** The filter implementation looks sound. The study can answer the recovery and borrowing questions, subject to the qualifications below. Its results remain unknown.

### High severity — can change the answer

1. **Q2 and recommendation disagree.** `readings.py:74–76,86`, spec:74,79. I reproduced this with fabricated results. An R20 ratio of 1.04 with narrow intervals for every prior passes Q2 but disqualifies the law. With 1.04 for `theta` and 0.97 for the others, it passes and can be recommended despite demonstrated harm. Use one eligibility predicate and explicitly specify whether **any** significant R20 loss vetoes recommendation.

2. **Q2 can withhold an established bound.** `readings.py:38–46,74–76`, spec:72–74. Ordinary [0.81,0.99] and large [0.95,1.04] both exclude 10% loss, yet Q2 returns WITHHELD because superiority differs. Apply W to the 1.10 decision itself. Report superiority separately.

3. **The fixed recommendation is asymmetric.** `readings.py:49–51,86–89`, `report.py:99`. If both qualify, `learned` wins R4 unanimously and loses V4 unanimously, `running` wins automatically. Conversely, a substantial loss for one prior disappears into UNDECIDED. Return NONE for conflicting decisive results and check individual-prior losses explicitly. The simplicity preference is reasonable as a heuristic. Q5’s unadjusted R4-or-V4 selection provides no simultaneous superiority guarantee.

### Fairness and interpretation

4. **Unequal robustness requirements.** `arms.py:24,48–49`, `readings.py:86`. Identical ordinary evidence can qualify `running` while large-run disagreement eliminates `learned`. Add large `running` runs in R4/R20 or qualify both using ordinary runs and report robustness separately.

5. **The recovery benchmark changed.** `recall_range/streams.py:188`, `recall_noise/streams.py:104`, spec:7,14–16,75. v5.35 supplied one stream-wide variance. Here levels with 0.10 and 0.14 receive different values. Q3 measures recovery against a stronger-information reference. Explicitly distinguish the benchmarks or retain the earlier reference alongside it.

6. **Unsupported mathematical assurances.** Spec:25,30,41–42,49–50. Discounting preserves `b/a`. At the floor, `(105,4.2)→(5,0.2)` raises the truncated variance mean from 0.0434 to 0.0657. A concentrated theta prior also invalidates the claimed least-SSE-plus-degrees-of-freedom identity. Describe both as intuitions and leave coverage empirical. Development kurtosis cannot establish posterior calibration.

7. **Misleading report wording.** `report.py:141,163`, spec:77,92. A significant `told` ratio of 0.99 prints “told gains nothing.” Remove the 0.98 cutoff. Two chance harms is an expected count, not a ceiling. Q1 power depends on effect size and joint success across priors.

### Checks passed

**No finding** on truncated marginal density, sufficient statistics, ancestor indexing, resampling, Metropolis targets, birth cap, proposal correction, batch timing, arm mapping, matched birth budgets, RMSE aggregation, ratio directions, Q1/Q4 stopping order, or harm enumeration (`filters.py:119–262`, `report.py:65–99`). The predictive ratio is a model Bayes factor. `P(birth)` combines it with hazard odds.

**Floor disclosure — adequate** (spec:33–34,103–105). Replace “nothing was tuned” at line 94 with the explicit development exception.

BRPC density, running, brute-force, scoring and reading checks passed. No study streams were built or run. `run_v536.py:127–129` currently blocks launch until the untracked package, specification and launcher are committed.

### Action
All seven findings accepted. 1: one eligibility test (gain in R4, 10 % bound in R20); a smaller loss does not veto but must be named. 2: Q2 uses the bound alone. 3: conflicting results give no recommendation, single priors checked. 4: large runs added for `running`. 5: the two `told` benchmarks told apart. 6, 7: wording corrected.


## 74. Review of v5.37 (direct comparison with BRPC) before the launch (2026-12-27, effort xhigh)

### Question
Review of study v5.37 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v537_spec.md, all of tools/recall_versus/, figs/recall/logs/s37_v537_run.sh, and what they import from tools/recall_noise, tools/recall_several, tools/recall_range and tools/recall_apart; for background docs/notes/v531_spec.md and figs/recall/s36/report.md. Do not build or run study streams (seeds 37000-37299).

Question: does our particle filter with the mixed prior, with the present noise rule and with learned residual variance, beat BRPC (the paper's code) in theta where regimes return, at 20 and 4 rows a batch with 5 parameters; how much of it is due to borrowing; what happens where nothing returns; and is learned variance harmful when the simulator's error is shared inside a batch?

There is ONE review round, so report only what matters, by severity: errors that can change the answer; fairness to BRPC in both directions (configurations, noise variance, hazard, clipping, particle budget, choice on separate streams, handling of a breakdown, what each side is told, whether BRPC's own code is used correctly at 4 rows); streams and cells (N as a control for R, the shared error); arm mapping, score and ratio directions, order of claims, large runs, the 15 % margin, harm, the fixed rule; sentences the specification allows that the design cannot support. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Hold launch for one reproducible blocker.** Read-only review completed. I used mock records in BRPC and checked seed usage. No study stream was built or run. File names below are relative to `tools/recall_versus/` unless indicated.

## Blocker

- **Large-run collision** — `run_v537.py:233`, `arms.py:37`, `report.py:41`. I reproduced RET choosing C-BRPC-F 1,024 σ=.5 and ALL choosing 16,384 σ=.5. Both become the same 65,536 dictionary key. `zip` loses the second winner and the report rejects the completed study. Key each large result by its original configuration, reusing identical evaluations. Add this regression case before freezing.

## High

- **Shared-error interpretation** — `streams.py:105–113`, `v537_spec.md:33,47,79`. Clustering all eight inputs also makes the four simulator Jacobian rows similar, reducing information about five parameters. Even with zero discrepancy, this intervention changes inference. The paired interaction measures the effect of clustered inputs. Rename the claim accordingly or vary error dependence at fixed inputs. Remove the asserted causal explanations in line 79.

- **The 5% guarantee is overstated** — `readings.py:35–53`, `report.py:132–134,174`, spec lines 41–47. Four genuine 10% gains can pass the superiority sequence while offering four opportunities to falsely claim 15%. Q4 also searches two scores in two cells. Restrict the guarantee to each ordered superiority sequence. Label margins, subsequent table words and other individual tests nominal, or adjust them separately.

- **Breakdowns can manufacture a win** — `rivals.py:66–83`, `../recall_several/rivals.py:35`, `report.py:64,165`. A Torch allocation RuntimeError or wrapper ValueError can freeze BRPC for 149 batches or eliminate a choice configuration. Propagate infrastructure and adapter failures. Report genuine numerical failures by budget, repetition and batch, with the complete-stream sensitivity comparison alongside the prescribed primary result.

## Material qualifications

- **BRPC choice** — `run_v537.py:172,228–233`, `../recall_several/readings.py:94–106`. Selection uses one repetition while testing pools two. Variable RMSEs .1 and .9 have geometric mean .30 but pooled RMSE .64, reversing comparison with stable .40. Match repetitions. Prefer clipped on ties since clipping cannot increase squared error inside the box.

- **Fairness** — `rivals.py:39–42`, `../recall_apart/filters.py:68–71`, spec lines 21–27. The former winning .02 hazard gets only `rule`, and .05 lacks σ=.7. Document the exact grid or complete those crossings. Our ordinary filter eventually tries 12,800 births plus 4,096 stays, with derivatives and additive profiles. BRPC gets particles per expert and cell-specific supervised tuning. Disclose both advantages and avoid equal-compute claims.

- **Attribution and coverage** — spec lines 44,47,51, `report.py:113–115`. Failed Q2(b) leaves borrowing unresolved. `mix` combines pooling and stored regimes, so their contributions remain inseparable. Coverage of 82% can earn NOT TOO SURE despite nominal 90%, using ordinary runs alone. Report the 80% threshold literally and specify that exception.

## No finding

`arms.py:13–30`, `streams.py:34–37,90–113`, `report.py:60–119`, `readings.py:23–29,67–82` — arm mapping, R/N pairing, nested rows, separate frozen choice, score and interaction directions, superiority order, large-run agreement, numerical margins, harm counts and fixed-rule eligibility.

`rivals.py:46–79`, `../recall_multi/paper_arms.py:117–165`, `calib/configs.py:208` — BRPC’s own four-row update, noise units, running estimate and hazard wiring are correct. Four rows clear its three-point minimum.

### Action
All findings accepted: the collision of the large runs, breakdowns limited to numerical failures, repetitions of the choice matched, the grid completed, Q4 renamed to clustered inputs, error guarantee limited to the ordered sequences, compute and tuning disclosed.


## 75. The v5.38 diagnosis and the noise floor for new plant data (2026-12-29, effort xhigh)

### Question
Review of an exploratory diagnosis, v5.38. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v538_diagnosis.md, tools/recall_noise_plant/, figs/recall/s38/report.md, and the parts of tools/recall_noise and docs/notes/v536_spec.md they rest on. Do not run the filter.

Question 1: on the old plant rows, learned residual variance gains nothing. The diagnosis says the assumed noise floor (0.10^2) is above the real residual at most levels, so there is little to learn, and that the small loss at returns comes from too large a variance in the first batch of a regime. Do the code and the numbers support this? Look for errors in the measurement (standardisation, true theta, emulator, the `told` and `told low` arms, attribution by previous level) and for another simple explanation that was not ruled out.

Question 2: new PlantSim data will come later; part of it is locked and tested once. Which choice about the noise floor and the learned variance should be fixed before the data arrive, and what should be measured on the unlocked part, so that nothing is tuned on the locked part?

ONE round. By severity, with file and line, concrete case, smallest fix; "no finding" where right. At most 500 words.

### Answer
**Verdict.** The floor diagnosis and the location of the loss hold. The explanation of its cause is plausible but incomplete. One measurement error materially exaggerates the evidence.

### Question 1 — Findings by severity

**High — The slope at 30 minutes is halved.** `tools/recall_noise_plant/run_v538.py:50–53`, `tools/recall_static/filters.py:70–72`. The emulator clips 30.1 to 30, but the difference is divided by 0.2. Correct slopes are **0.0380 (A) and 0.0341 (E)**. Both reported theta SDs and the linearised shifts should halve. A’s shift becomes −1.05 minutes, agreeing with its actual least-squares optimum of 28.95. E’s optimum at 5 is 3.939, so −0.65 is only a local approximation (`v538_diagnosis.md:47`). Use one-sided differences and report constrained grid minima for actual shifts.

**High — Boundary bias remains untested.** `v538_diagnosis.md:10,78`, `figs/recall/s38/report.md:280–287`. At the upper bound, a broader posterior pulls its mean inward even with perfect change recognition. For E, a locally linear, unbiased response and uniform reset prior predict a first-batch inward shift of approximately \(0.798(0.10)/(2\times0.0341)=1.17\) minutes. Observed `reset rule` bias is −1.19. Cross flatness with boundary versus interior truth in the proposed synthetic test.

**Medium — Carry-over and uncertainty are insufficiently isolated.** `run_v538.py:67–81`, `tools/recall_noise/filters.py:164–175,199–205,252`. `plug` reuses the **post-batch** median, which already reflects recognition failure. In A redraw 4853, batch index 168, 10→15 alone contributes +19.45 min². Birth probability is 0.152 versus 0.974. Compare against independent variance initialization at each birth, holding the floor fixed, and record pre-batch birth and continuation variances. Withdraw the exclusion at `v538_diagnosis.md:58`.

**Low — Detection label.** `tools/recall_noise_plant/report.py:40,139`. Batch two includes births one batch late. Exact A learned recognition is 0.964 versus the displayed 0.990. Use `before` alone or relabel.

**No finding** on standardisation, true theta, emulator selection, either `told` arm or previous-level attribution (`run_v538.py:46–70`, `report.py:34–35,101–113`). Independent reconstruction confirms 4/6 and 5/6 below floor. Batch one accounts for 79.59/82.40 and 6.93/7.23 min² respectively. The oracle gains are descriptive, not bounds.

### Question 2 — Freeze before delivery

I recommend retaining `mix rule` at 0.01 as primary and `mix learned` as a prespecified secondary comparison. Freeze both laws, initialization, KEEP, emulators, scores and decision thresholds. Preserve the existing reserved evaluations unchanged (`v521_companion_spec.md:6–16`).

On separate unlocked rows, measure independent fixed-input replicate variance, residual mean and mean square by level and emulator, constrained theta bias, tails, dependence and floor activation. Compare both laws at matched floors, including a lower floor, on ALL, RET, FIRST and false changes. The historical 0.10 came from emulator error (`dim_real.py:100–103`). Reserve any resulting redesign for independent confirmation.

Read-only review in BRPC. No filter run.

### Action
Question 1: all findings accepted; the slope at 30 min is corrected, the bound of the box is named as the cause at 30 min, the exclusion of the uncertainty is withdrawn. Question 2: used in docs/notes/plantsim_plan_v2.md; which law is the main one stays with Michael.


## 76. Review of v5.39 before the launch, and the levels for the new plant data (2026-12-29, effort xhigh)

### Question
Review of study v5.39 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v539_spec.md, all of tools/recall_floor/, figs/recall/logs/s39_v539_run.sh, and what they import from tools/recall_noise and tools/recall_versus; for background docs/notes/v538_diagnosis.md. Do not build or run study streams (seeds 39000-39299).

Question: with one parameter and 4 rows a batch, does the filter with learned residual variance lose to the present rule when the true residual lies below the assumed floor; is the loss at an end level due to the bound of the box or to a flat response; does a noisy regime slow recognition; does the gain of borrowing depend on the bound?

There is ONE review round, so report only what matters, by severity: errors that can change the answer (the simulator and its crossing of bound and slope, whether bound and interior cells differ in anything else, noise and floor units, arms, scores, ratio directions, order of claims, agreement of large runs, harm); whether v5.38's reading can really be refuted; decision lines that the design cannot carry, given that most residuals lie below the floor by design; choices made after development data and their disclosure. Then one design question outside the study: docs/notes/plantsim_plan_v2.md replaces 30 min by 27 but keeps 25, two levels 2 min apart on the flat part of the response. Which six levels inside a box of 1 to 30 min would you ask for, and why? For each finding: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Hold launch until Q2 and the attribution claims are corrected.** I verified the decision logic with fabricated intervals in BRPC. No study streams were built or run.

Paths below are relative to `tools/recall_floor/` and `docs/notes/` unless otherwise indicated.

### High severity

1. **Q2 can support 27 after failing its third test.** `readings.py:49–57,92–97`, `test_v539.py:145–146`, `v539_spec.md:21,29`. With WORSE at the bound and on the contrast, but inside [0.90,1.10], the result still starts `THE BOUND` and triggers `SUPPORTED`. Bound [1.01,1.04] can also produce `THE BOUND` despite excluding a loss above 5%. An inconclusive bound hides a demonstrated interior loss. Make refutations explicit, resolve overlapping criteria, require all three passes for support, and replace prefix matching with exact outcomes. Correct the tests too.

2. **Bound and jump size are confounded.** `streams.py:24–28,40–54,116–120`, `report.py:106–118`. From 20 minutes, the flat RMS response jump is 0.40 at 30 versus 0.28 at 27, steep 2.01 versus 1.20. Recognition difficulty and memory distances both change. Even 27 is only 2.4 floor SDs from the flat bound. Call this endpoint sensitivity. To isolate truncation, replay identical observations with only upper support changed, keeping physical motion scales fixed.

3. **The claimed refutation exceeds the experiment.** `v538_diagnosis.md:10,80`, `v539_spec.md:21–23`. A 2% interior loss alongside 20% at the bound remains consistent with the bound explaining most loss. Interior loss under both slopes would undermine the flatness explanation. Add paired flat/steep contrasts and their interaction with location. Restrict refutation to the synthetic predictions. Q4’s relative gains also cannot establish where most aggregate squared-error savings arose.

4. **Q4 bypasses its ordering.** `readings.py:66–73`, `v539_spec.md:23–25`. Tight mix/reset ratios of 1.20 bound and 1.10 inside yield `MORE GAIN INSIDE` despite two losses. Inside [0.96,0.99] permits `ONLY AT THE BOUND` despite demonstrated gain. Gate ordered claims, label reverse contrasts nominal, require actual gain and state the 5% margin.

### Medium severity

5. **Decision and harm summaries overstate certainty.** `readings.py:76–97`, `report.py:109–122`, `v539_spec.md:28–34`. A withheld END loss and one ALL win can yield `SPEAKS FOR`. HARM counts withheld comparisons as assessed when none flag. Report withheld counts separately and show both contrast intervals. Mixed cells have 14/17 quiet visits. Treat nominal findings as evidence of conditional costs, insufficient to select the plant noise law or validate 27.

6. **Q3 measures relative recognition.** `report.py:91–113`. Learned improving 0.05 while rule improves 0.15 yields `SLOWER`. Add learned’s own paired change. The 10→11 step also lies within the archive’s 1.45-minute merger radius (`tools/recall_static/filters.py:14`). Show reset alongside.

**No finding** on local slopes, shared draws, noise and floor units, arms, score windows, ratio directions, individual large-run agreement or the 96 harm comparisons. `v539_spec.md:13,37` discloses the development-driven 15→11 change and mixed Q2 addition. Repeat both disclosures in the report.

### PlantSimulation

**Request 5, 10, 12, 15, 20, 25 minutes** (`plantsim_plan_v2.md:24,57`). Preserve five original settings and place the short gap on the steep response. Across all five frozen E ensembles evaluated on the old 1,200 mode-1 inputs, minimum pairwise RMS response separation rises from **0.080 to 0.244** standardized units. Every proposed level clears the two-SD boundary criterion.

### Action
All findings accepted: the bound is isolated by changing only the box, outcomes are made exclusive, Q4 is gated, the decision lines are dropped, withheld harm is counted, disclosures added. The proposed levels are checked on the old inputs before they enter the plan.


## 77. Which experiment next, before new plant data (2026-12-29, effort xhigh)

### Question
A question about direction. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read figs/recall/s36, s37 and s39/report.md (the answers), docs/notes/v538_diagnosis.md, docs/notes/plantsim_plan_v2.md, and skim figs/recall/s29, s31, s33 and s35/report.md. Do not run anything.

Setting: a particle filter for the calibration parameter theta that, at a change, borrows stored regimes (mixed prior: 1/4 uniform, 1/4 pooled law, 1/2 stored regimes). Goal of the paper: borrowed history clearly beats BRPC; theta is the main line, discrepancy a supplement; the method stays a particle filter; the questions are when to borrow (same, new, returning regime). Learned residual variance is supported on synthetic streams and awaits the owner's decision. New plant data will not come for some time. Rules: old plant rows are exploratory only; at most two rounds of changes per idea.

Known weak places: at 4 rows a batch and 5 parameters the filter is 5-12 % worse than BRPC in the first batches of new regimes and only level with it where nothing returns; a new theta whose response resembles a stored one costs 1.5 times the error of not borrowing (v5.33); no comparison with BRPC under drift or in the response's forecast with the present method; everything is synthetic from one generator family.

Question: which ONE experiment is worth most now, before new data, for the paper's claim, and which two come after it? For each: the question, why it could change what we claim or do, arms and cells in two lines, what result would go against us, rough cost on six workers. Say also what is NOT worth doing. At most 500 words.

### Answer
**I would spend the next run on finding how often regimes must return before borrowing beats BRPC, on a second simulator family.** That would give the paper a positive claim with an explicit domain of usefulness.

### 1. Where does borrowing pay? — 6–9 hours

v5.37 gives us the endpoints. At four rows, `mix learned` / BRPC is 0.752 overall with returns and 1.004 without them. We do not know what happens between them, or whether the advantage survives a genuinely different simulator.

- **Arms** — BRPC tuned on separate streams, `reset`, `mix`, and a pooled-only prior with the same ¾ borrowed mass. Run both noise laws, keeping the owner's choice open.
- **Cells** — Independent nonlinear simulator with interacting inputs, five parameters, four rows, interior levels, 0, 3, 7 or 10 returns among 14 changes. 30 streams each. Repeat the middle case at 20 rows.

Primary score is whole-stream θ RMSE. Report first visits, early returns and continuation separately. Require a clear lead over BRPC and a gain over matched `reset`.

**Against us:** only very frequent returns pay, the advantage disappears on the second family, or pooling explains the entire gain. Each changes the paper's central claim.

### 2. Can the filter recognise when borrowing is dangerous? — 4–6 hours

The 1.499 loss in v5.33 was for the older `theta` prior under deliberately constructed masking. Establish how much survives in `mix` before designing a repair.

- **Arms** — BRPC, matched `reset`, current `mix`. Record posterior probabilities of change and stored-regime membership after batches one and two.
- **Cells** — Fork identical histories into continuation, genuine return, ordinary novelty and masked novelty at several response distances. Four and twenty rows, five parameters, 24 paired streams.

**Against us:** substantial masking harm persists and the filter assigns equally confident return probabilities to genuine and false returns. That would argue for an explicit limitation. If they separate, try one conservative borrowing rule, with at most two development rounds.

### 3. Does memory become a liability under drift? — 4–6 hours

v5.31 left θ against BRPC undecided under drift. This determines whether the paper can speak about gradual evolution.

- **Arms** — Tuned BRPC, `reset`, `mix`, both noise laws.
- **Cells** — Slow and fast continuous drift, plus returns to drifting levels. Four and twenty rows, 24 streams each.

**Against us:** memory systematically increases tracking lag or RMSE against `reset`, even where the complete filter beats BRPC.

### What I would skip

Further floor tuning, old-plant redraws, wider offset grids, and another discrepancy-recognition mechanism. v5.35–39 already give diminishing returns there. I would schedule the current one-step response comparison afterward as a supplement.

Costs are approximate six-worker wall times extrapolated from the reports, including BRPC selection and particle-count checks, excluding implementation. No experiments were run.

### Action
Accepted in this order: v5.40 share of returns on a second simulator family; then masked returns under the mixed prior; then drift against BRPC.


## 78. Review of v5.40 (share of returns, second simulator family) before the launch (2026-12-29, effort xhigh)

### Question
Review of study v5.40 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v540_spec.md, all of tools/recall_share/, figs/recall/logs/s40_v540_run.sh, and what they import from tools/recall_versus, tools/recall_noise and the v5.24 proposal; for background figs/recall/s37/report.md. Do not build or run study streams (seeds 40000-40399).

Question: on a second simulator family with interacting parameters, 5 parameters and 4 rows a batch, how often must regimes return (0, 4, 7, 10 of 14 changes) before our filter beats BRPC in theta on all batches, before borrowing beats the same filter without it, and before stored regimes beat a pooled prior of equal mass?

There is ONE review round, so report only what matters, by severity: errors that can change the answer (simulator, simulator error and projection, the true theta, nesting of the returns, number of levels against share, the changed proposal for new regimes and its importance weights, the pooled arm's mass, arm mapping, budgets, BRPC's choice per cell, scores, ratio directions, order of claims, large runs, harm); fairness to BRPC, also given that our proposal was changed for this simulator and BRPC was not; whether the family is really different in kind and was fixed without looking at our method's errors; the power; sentences the design cannot support. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right. At most 600 words.

### Answer
**Hold launch for one numerical fix.** The design otherwise supports the three intended comparisons at the tested shares, subject to the interpretation and power limits below. No study streams were built or run.

### High severity

- **Rejected proposals can destroy an entire run.** `tools/recall_share/arms.py:36–39`, `tools/recall_multi/jump.py:123–129`, `tools/recall_noise/filters.py:197–206,243–250`, `simulator.py:35–42`. Student draws outside the box receive zero weight but still reach the simulator. I reproduced NaN posterior means under **both** noise laws with a manufactured draw having θ₃ = −65, x₃ = x₄ = .99 and negative v. The float32 exponential overflows. With billions of proposal slots, this deserves fixing before launch. Replace rejected coordinates with an interior point **after** computing weights, retaining −∞ log weight. Add this regression case. I verified that replacement restores finite means.

- **Q3 overclaims recognition.** `readings.py:20,38–42`, `report.py:116,223–224`. Even S0 can print “RECOGNITION PAYS,” although no regime returns. Different prior shapes, subsequent archives and particle allocations can explain a win. Replace this with “MIX BEATS POOL.” Correct identification requires separate evidence.

### Medium severity

- **Power is weak for the main question.** `docs/notes/v540_spec.md:59–67,79`. The single-comparison power table checks out. But with log SD .20 and true ratio .95, 48 streams give only **41% power** before large-run agreement or sequential stopping. Approximately 122 streams give 80%. Remove “a little lower,” give this example and explicitly acknowledge unknown Q3 power. A failed S10 gate cannot establish a minimum required return share.

- **BRPC fairness needs narrower wording.** `v540_spec.md:36–40`, `tools/recall_versus/rivals.py:39–41`, `calib/run_synthetic_highdim_projected_diag.py:614–615`. Separate per-cell tuning is substantial and defensible. However, our proposal was adapted while BRPC retains its .08 motion scale and original proposal. Its grid was screened on the first family. Twelve selection streams do not guarantee the stronger rival. Describe the result as against this tuned implementation. Ideally add a prespecified BRPC motion-scale sensitivity. `report.py:74–75` also averages RET and ALL configurations’ times. Report them separately.

- **Share does not isolate recurrence.** `streams.py:78–104`, `report.py:214`. S10/S7/S4/S0 necessarily contain 5/8/11/15 distinct levels. Actual archive sizes depend on detections and mergers. Report those counts and say “potentially more stored regimes.” The endpoint trend cannot establish monotonicity.

- **Q4 wording.** `readings.py:45–51`, `figs/recall/s37/report.md:80`. RET BETTER plus ALL WITHHELD produces “A LEAD AT RETURNS ONLY.” Say “RET benefit shown, ALL unresolved.” The main method’s previous ALL lead was itself withheld.

### Other checks

- **Family and provenance.** `v540_spec.md:14–20,81`, `simulator.py:82–106`. Genuine structural difference confirmed, approximately 48% nonadditive variance over the box. Selection before inspecting θ errors is documented but independently unverifiable. Specify finite-feature GP approximation, stationarity on 3,000 reference rows, and generating θ sampled inside [.2,2.8]⁵.

- **No finding** on simulator formula/Jacobian, projection implementation, generating targets, nested returns, importance-weight algebra, pooled mass, arm mapping, budgets, BRPC selection, primary scores, ratio directions, sequential gates, large-run agreement or harm enumeration. FIRST excludes the opening regime (`tools/recall_prior/scores.py:26–36`). Clarify its caption.

- **Launch prerequisite.** `run_v540.py:122–132`. Current files are untracked and launcher ignored. Commit all three paths, force-adding the launcher.

### Action
All findings accepted; draws outside the box are replaced after weighting, the motion scale of BRPC enters its choice if it can be set from outside.


## 79. A better way to borrow history: independent proposals (2026-12-30, effort xhigh)

### Question
A question about method. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v534_spec.md, v536_spec.md, v537_spec.md, v540_spec.md, the answers in figs/recall/s31, s32, s33, s35, s37 and s39/report.md, and the filter code they use. Do not run anything or read figs/recall/s40.

Setting: online Bayesian calibration of a biased simulator, y = f(x, theta_t) + delta(x) + noise, in small batches; theta changes abruptly and may return to an earlier value. Our particle filter carries change, new and return hypotheses; at a change it proposes from a mixed prior (1/4 uniform, 1/4 pooled law of past thetas, 1/2 stored regime posteriors). BRPC, the published method, does not store regimes. Weak places: 4 rows a batch; first two batches of new regimes 5-12 % worse than BRPC; a new theta whose biased response resembles a stored one costs 1.5 times the error of not borrowing; mixture weights fixed by hand; stored posteriors are frozen after a regime ends.

New plant data are delayed. The owner now wants a better way of borrowing history, at the standard of a main-track paper at a top machine learning conference. It must stay a particle filter, work for several parameters and be judged first on the error of theta.

Question: propose at most THREE candidate methods, the best first. For each: the model or algorithm in formulas exact enough to implement; the one idea that is new and the closest published work you know (name it, and say if unsure); a theorem that is plausible and worth having, with its assumptions and a proof idea; why it should help at the weak places above; computing cost; the cheapest decisive experiment and the result that would kill it. Then say which you would back and why, and which obvious ideas a reviewer would call incremental. At most 900 words.

### Answer
**I would back the first of two methods.** The opportunity is to make borrowing a decision about parameter error under ambiguity.

The strongest evidence is s37. At four rows, `mix learned` / `reset learned` is **0.701 on RET, 1.064 on FIRST**. In s33 D, `mix` falsely recognises 62% of masked regimes, and its RMSE ratio against reset is still 1.510 over batches 3–10. The problem extends beyond early detection.

## 1. Minimax borrowing against competing inverse solutions

**Idea.** Remember how a stored regime could be mistaken for another parameter value. Use those alternatives to determine how much borrowing the current experimental design can support.

At closure \(k\), retain the existing cloud \(S_k\). Additionally, run multistart least squares on its archived observations. Keep the best distinct competing basin

\[
u_k=\arg\min_{\text{other local minima }u}
\|Y_k-f(X_k,u)\|^2,
\quad \|u-\bar\theta_k\|_\infty>0.15.
\]

Construct \(A_k\) around it using the existing truncated Gaussian memory kernel. These represent possible **new** regimes.

Before observing \(Y_t\), given \(X_t\), form normalized branch laws \(P_j(\theta,Y)\) for continuation, uniform, pooled, each return and each competing basin. Split continuation by recent birth origin to protect second batches. Use v5.36's integrated noise likelihood. Write \(p_j(y)\) and \(m_j(y)\) for each branch's predictive density and posterior mean.

Define \(R_j(a)=E_j\|a(Y)-\theta\|^2\). Set benchmark \(b_j\) to the risk of the existing `mix` estimator on returns and established continuations, and `reset` on fresh and competing regimes. Solve

\[
\min_a\max_j\{R_j(a)-b_j\}.
\]

The solution is a PF with a least-favourable prior,

\[
a_\pi(y)=
\frac{\sum_j\pi_jp_j(y)m_j(y)}
{\sum_j\pi_jp_j(y)}.
\]

Find \(\pi\) by simplex ascent using simulated batches and gradient \(R_j(a_\pi)-b_j\). Keep separate particle populations per branch, with proposal corrections, then propagate their posterior masses. This changes the statistical prior, including continuation odds.

**Theorem to pursue.** For finite branches, bounded parameters and positive predictive densities, the optimal excess risk equals

\[
\max_{\pi\in\Delta}\left[
\sum_j\pi_j(R_j(m_j)-b_j)
+\sum_{i<j}\pi_i\pi_j
\int\frac{p_ip_j}{p_\pi}\|m_i-m_j\|^2dy
\right].
\]

Prove by minimax duality and conditional variance decomposition. Develop finite-particle bounds and matching impossibility results. The second term quantifies exactly when observational overlap makes simultaneous protection impossible. If two indistinguishable point regimes are distance \(D\) apart, worst-case MSE is at least \(D^2/4\). Guarantees depend on the candidate laws covering actual discrepancies.

**Novelty.** Closest are [No and Weissman's minimax filtering](https://doi.org/10.1109/TIT.2014.2323069) and [Vermaak et al.'s mixture tracking](https://lear.inrialpes.fr/people/triggs/events/iccv03/cdrom/iccv03/1110_vermaak.pdf). The proposed contribution is constructing the adversary from historical inverse ambiguities and deriving a design-dependent frontier for safe transfer.

**Cost.** With \(N\) total particles, \(M\) simulated batches, \(G\) branches and \(L\) optimization iterations, roughly \(O(MN(n+d)+LMGd)\) after caching simulator outputs. Basin searches happen at closure.

**Kill test.** Eight paired streams each of R4, N4, s33 B and D, including D subsampled to four rows. Add masks generated independently of the basin-search recipe. Kill if MASK/reset remains above 1.15 or RET/mix exceeds 1.05. Ablate competing basins and minimax weighting separately.

## 2. Recalibrate the archive through shared discrepancy geometry

**Idea.** A genuinely new regime can improve estimates of previous regimes by identifying simulator bias that was previously confounded with their parameters.

Use particles carrying regime assignments \(z\), distinct parameters \(\theta_k\), and a shared bias

\[
y_t=f(X_t,\theta_{z_t})+B_t\beta+\epsilon_t,\qquad
\beta\sim N(0,\tau^2I_r).
\]

Use fixed Fourier features \(B\). At changes, learn return probability with a Beta-Bernoulli model per lineage, choose uniformly among eligible old identities, otherwise draw a fresh parameter. Retain the existing hazard mechanism.

Integrate \(\beta\) analytically. With stacked residuals \(e=y-f_z\),

\[
H=\tau^{-2}I+B^\top B/\sigma^2,\quad c=B^\top e/\sigma^2,
\]
\[
\log L=-\tfrac12(e^\top e/\sigma^2-c^\top H^{-1}c+\log|H|).
\]

Weight by incremental likelihood ratios. After resampling, rejuvenate archived parameters against this joint target using their original rows. This explicitly changes PF weighting.

**Theorem to pursue.** Under correct assignments and locally linear Gaussian models, information about shared bias after eliminating unrestricted regime parameters is

\[
I_\beta=\sigma^{-2}\sum_k B_k^\top(I-P_{J_k})B_k,
\]

where \(P_{J_k}\) projects onto the simulator Jacobian. Prove by Schur complements. If its smallest eigenvalue grows proportionally to historical rows, excess parameter MSE from unknown bias decays inversely with those rows for well-conditioned target regimes. Diverse regimes can therefore outperform repeated identical ones.

**Novelty and cost.** Closest are [Bugallo et al.'s biased-sensor PF](https://www.eurasip.org/Proceedings/Eusipco/Eusipco2007/Papers/b2l-b04.pdf) and [Plumlee's orthogonal calibration](https://www.tandfonline.com/doi/abs/10.1080/01621459.2016.1211016). The contribution would be cross-regime identifiability and retrospective correction. Incremental cost is \(O(Nnr^2)\), plus historical likelihood evaluations during rejuvenation.

**Kill test.** Cross shared versus independently redrawn discrepancy with diverse versus repeated regimes. Kill if shared-bias diversity fails to improve FIRST, or changing discrepancy destroys RET. The repository generators' theta-dependent discrepancies make this a substantial risk.

## Recommendation

Back **1**, with the impossibility frontier as the paper's central result. Validate on both simulator families against tuned BRPC, reset and equal-mass pooling, reporting ALL, FIRST, RET and MASK separately.

Reviewers would likely call learned transition counts (already weak in s32), Dirichlet mixture weights, cloud inflation, exponential forgetting, ordinary posterior merging, improved proposals and residual Bayes-factor gates incremental. Neither proposed novelty claim is established priority.

I used read-only inspection, ran no experiments and did not access s40 results.

### Action
Compared with docs/notes/borrow_method.md in consult 80.


## 80. Referee of the candidate methods in docs/notes/borrow_method.md (2026-12-30, effort xhigh)

### Question
Referee question. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/borrow_method.md (three candidate methods for borrowing history, by another author, with toy calculations; scripts in /private/tmp/claude-501/s/202570774666/scratchpad/borrow/), docs/notes/v533_spec.md with figs/recall/s33/report.md, tools/recall_apart/evidence.py and filters.py, tools/recall_noise/filters.py. Earlier you proposed, without seeing this, (1) minimax borrowing against competing inverse solutions and (2) a shared discrepancy that recalibrates the archive: /private/tmp/claude-501/s/202570774666/scratchpad/astra79.out. Do not run anything or read figs/recall/s40.

The owner's rules: a particle filter; theta is the main line and the discrepancy must not explain what theta should explain; top conference standard; one careful study decides.

1. Is candidate 1 (fingerprint memory) right as written? Check the birth weights, the group factors F_s, the update of rho, double counting of rows between the working likelihood and the ratio B_s, stored rows at the particle's own theta rather than the stored one, Theorem 1 and Propositions 2 and 3. Give the smallest correction for each error.
2. Is its gain real or an artefact: does the toy's advantage need an additive error, an exact return, the same inputs or the known kernel? Which cell would expose that at once?
3. Which is the better paper: candidate 1, your minimax method, or candidate 1 with your frontier as its limit theorem? Decide, with the reason in three sentences.
4. For the chosen one: the arms and cells you would insist on in the first and only study, at most five arms and five cells, and the kill rule.
At most 700 words.

### Answer
## 1. Candidate 1 needs revision

**Birth weights.** The memory formula is correct for one jittered draw per equally weighted atom, apart from the existing motion-scale probability \(p(q)\). Fresh draws from proposal \(g\) need \(hp(q)(\pi_U U+\pi_PT)L/(Ng)\). Keep the learned-noise ancestor and proposal corrections. Track U/P responsibilities separately for counting.

**Group evidence and double counting.** Let \(a_i\) be predictive particle weights including proposal corrections, \(L_i\) the working likelihood increment, and \(p_{Di}\) the conditional GP density. The proposed factor is
\[
F_D=\frac{\sum a_i L_i B_i}{\sum a_iL_i}.
\]
This is valid as a modular score. Archived rows merely condition predictions. But \(L_iB_i\) retains an extra current-data tilt \(L_i/p_{\emptyset i}\), because the learned inverse-gamma likelihood differs from the GP denominator. For proper group forecasts use
\[
F_D=\frac{\sum a_i p_{Di}}{\sum a_iL_i},
\]
including empty histories. Apply \(L_i\) once. Average \(p_D/L\) over working-posterior draws without weighting them again. Avoid the 0.001 cutoff for evidence claims.

**Rho.** The recursion is right under the cut. Start with odds \(\pi_R/\pi_\Theta\), multiply once per batch by \(F_{\mathrm{own}+k}/F_{\mathrm{own}}\), including birth. The birth bracket becomes \(\pi_\Theta F_\emptyset+\pi_RF_k\). Merge using joint mass \(P(R_k)\), not conditional rho.

**Stored residuals and Proposition 2.** Same-theta residuals are correct under an exactly shared latent theta. With genuine movement they let the GP absorb simulator differences. Anchor archived residuals at archived projection draws, use own historical paths, and remove the simulator tangent under the reference input law. Proposition 2 holds conditional on fixed group and archive only. Metropolis must target that component’s prior, replacing `served[b].density` in `recall_noise/filters.py`. Discrepancy still changes marginal PF weights.

**Theorem 1.** Both Gaussian expectations check out for known fixed theta and correctly specified covariances. The growth claims overreach. Linear information requires sustained per-row conditional variance reduction. A fixed noisy archive bounds total mutual information. The \(d\log n/2\) rate requires growing information in all directions and a point return. Wrong fingerprints lose *in expectation*, without guaranteed rejection.

**Proposition 3.** Add \(\log C_t\) per named return. Path domination requires an unpruned mixture with common available histories. The Dirichlet regret bound requires actual origin counts or exact integration over histories. Fractional filter counts do not inherit it. The 4.3 nats are a simulation average.

## 2. Real signal, overstated gain

`toyA3.py` uses fresh random inputs. The wrong kernel still improves 0.431 to 0.369, versus 0.271 with generator features. Toy B shows changed errors can help through better rejection of staying. Near returns remain untested.

Crucially, the toy uses truth-initialized stores, known variances, fixed fitted residuals **and fingerprint-weighted theta means**. Its importance sampler also draws approximately equal component shares while evaluating a 30/70 proposal. Correct that mismatch. These numbers are neither exact nor ceilings for FM.

The decisive cell is four-row near returns with independently sampled inputs, persistent interaction-dominated error, audited projection targets and a kernel learned solely from past closures.

## 3. Paper choice

Choose **corrected FM with the minimax frontier as its limit theorem**. FM attacks the demonstrated recognition bottleneck, whereas operational minimax weighting depends on finding credible adversaries. The frontier connects predictive overlap to unavoidable theta risk, provided it is quantitatively informative on actual masked prefixes.

## 4. One study

- **Arms:** tuned BRPC, `reset`, `mix`, FM with own-regime GP only, full FM.
- **Cells:** R4, B4, N4, the decisive near-return cell above on a second public simulator, and screened D4 masks.
- **Design:** paired streams, equal proposal budgets, learned noise, ordinary and large PF runs, preregistered stream-level log-RMSE intervals.

**Kill** unless FM improves R4 RET by at least 15% over `mix`, significantly beats both `mix` and own-only on both return cells, and passes both particle budgets. Require 95% upper ratios against `mix` ≤1.10 on B4 RET, ≤1.05 on N4 ALL and D4 MASK/MASK3, and recorded changes ≤1.25×. Report masked harm against `reset` alongside the frontier. A vacuous frontier cannot excuse persistent harm.

### Action
The corrected fingerprint memory is chosen for one study (v5.41); its toy is repeated with the corrections first. The frontier is kept as the limit theorem.


## 81. Referee of partial change, docs/notes/borrow_method2.md (2026-12-30, effort xhigh)

### Question
Referee question. Read /private/tmp/claude-501/s/202570774666/scratchpad/borrow/method2.md, /private/tmp/claude-501/s/202570774666/scratchpad/borrow/method2_gate_record.md and the scripts they name in /private/tmp/claude-501/s/202570774666/scratchpad/borrow/ (pc_*.py and others). Repository for the filter they build on: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only; tools/recall_noise/filters.py, tools/recall_multi). Your report on the first candidate, which found that its toy was wrong: /private/tmp/claude-501/s/202570774666/scratchpad/astra80.out. Do not run anything or read figs/recall/s40.

The method "partial change" (PC): at a change only some coordinates of theta move, the others are kept from the current regime, and the filter proposes such births beside whole-regime births.
Owner's rules: a particle filter; theta error first; top conference standard; at most two rounds per idea.

1. Is the algorithm right: prior mass, proposal densities and weights of partial births, no double counting of the current regime's rows, the hazard, the estimate? Smallest correction for each error.
2. Is the toy's gain (0.76 where one coordinate moves, 0.89 where two move, at 4 rows) real or an artefact: does the filter get anything from the truth, does the comparison give both arms the same budget, are 6 streams enough, does the gain come only from more frequent re-estimation (it records 19-28 changes where 14 are true)?
3. Is the theorem right as stated and worth having?
4. The nearest published work you know and what stays new. Be blunt.
5. Which guard for false partial births would you use, and is it principled inside a particle filter? Are the two rules proposed for stage 0 right?
6. Go, change, or stop? If go: the arms, cells and kill rule of the one decisive study, with the strongest rival arm you can think of.
At most 700 words.

### Answer
**Verdict — STOP as the paper’s main method.** The theta improvement is credible. The algorithm is substantially sound. The novelty is thin, the explanation of the gain remains untested, and the two permitted versions have already failed their gates.

### 1. Algorithm

For the tested five-dimensional configuration, the birth weights are correct. Given ancestor \(i\), support \(S\), and proposal \(q_i(S,u)\), the weight is

\[
\frac{h_t\pi_s p(Q)}{n_s}
\frac{P_s(S)\prod_{k\in S}g_k(u_k)}{q_i(S,u)}
L_t^{\rm learned}(\theta').
\]

Systematic ancestor selection already accounts for \(w_i\). The single and joint-pair cancellations check out, including coarse-to-fine sampling. Both full-birth components receive \(\pi_{\rm full}\).

No explicit double counting. The inherited posterior carries earlier information, the discounted noise law initializes the new regime, and its likelihood accumulation starts afresh. Masked Metropolis correctly conditions on inherited coordinates. The weighted mean is appropriate for squared theta loss.

Three qualifications:

- `pairs=False` loses prior mass. Renormalize over enabled kinds. Likewise, proposed top-B screening needs a full-support proposal component.
- The hazard \((1+n)/(19+t)\) is the repository’s empirical rule. Recorded boundaries feed back into future births. Hazard, kind and coordinate counts are heuristic learning, without a hierarchical posterior guarantee.
- Add a defensive prior component to the partial proposals. The Gaussian guide can severely undersample the learned likelihood’s heavier tails. The quadrature check tests only the Gaussian likelihood.

### 2. Toy

**Real preliminary gain, mechanism unresolved.** I found no truth leakage through the filter computations. Both arms know the noise floor. Truth determines stream screening and scoring. X uses a truth-initialized local projection whose global optimality needs auditing.

Equal proposed points, unequal computation. The pair tables alone evaluate up to 327,680 additional parameter vectors per batch. F cannot establish that extra computation is harmless elsewhere.

Six unanimous paired wins give a two-sided sign-test \(p=0.03125\) per cell. Encouraging, insufficient for robust effect sizes, multiple claims or safety certification. One PF realization per stream compounds uncertainty.

The strongest evidence against a pure frequency explanation is `pc_20.log`. Seeds 43060 and 43061 record **15 changes in both arms**, with RMSE ratios 0.711 and 0.719. Still, equal recorded counts need not imply equal effective rejuvenation.

More troubling, P1 books approximately eight pairs and eight singles per stream despite exclusively single-coordinate truth. PC learns useful flexibility without reliably identifying sparsity.

### 3. Theory

Theorem 1 is a standard Gaussian affinity union bound. Correct under **actual** independent Gaussian errors of variance \(v\). A working Gaussian likelihood alone is insufficient. With discrepancy \(b(x)\), Gaussian measurement variance \(\sigma^2\), and competitor-minus-truth response \(\Delta\), replace the affinity by

\[
E_x\exp\{(4b\Delta-\Delta^2)/(8\sigma^2)\}.
\]

That extension is more interesting for calibration. The Fano rate requires an explicit packing and divergence control. Discretization needs approximation error.

Proposition 2 overclaims. Include support odds and joint curvature. Remembered kernels have continuous resolution costs. Mean-one Bayes factors under a correct null do not establish the claimed multiclass posterior bound or false-alarm rate. Delete those claims.

Proposition 3 needs twice the displayed derivative with the stated Hessian, plus interior uniqueness and nonsingularity. Keep the projection analysis.

### 4. Novelty

The major missed precedent is [Nemeth, Fearnhead and Mihaylova (2014), equation 10](https://arxiv.org/pdf/1510.02604), already retaining fixed components and redrawing others inside a particle filter. [Giordani and Kohn](https://ideas.repec.org/a/bes/jnlbes/v26y2008p66-77.html) cover parameter-specific breaks. [Kolter and Jaakkola](https://proceedings.mlr.press/v22/zico12.html) exploit one-at-a-time latent changes.

The plausible contribution is unknown changing supports combined with coordinate and regime memory under simulator discrepancy. Its distinctive benefit remains unproved.

### 5. Guard and decision

Prefer particle-specific change and kind counts, with posterior averaging as in [Bayesian hazard learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC2966286/). Use fixed-lag ancestry smoothing for reporting.

A is a legitimate duration prior if forbidden mass returns to stay and ancestor weights reflect eligibility. B is biased bookkeeping. Majority survival discards short changes and leaves false births affecting theta immediately.

**Stop.** Stage 0 would be round three. The strongest missing rival is compute-matched `mix learned` with aggressive coordinate-wise posterior-preserving rejuvenation and a development-tuned hazard. Without beating that rival, PC cannot claim its structural mechanism explains the improvement.

Static review only. No experiments run.

### Action
Partial change stopped as the main method. Next: standing input rows (idea c, docs/notes/idea3_repeated_inputs.md), second round, with inexact returns.


## 82. The main line of the paper after v5.40, and the next study (2026-12-30, effort xhigh)

### Question
A question about direction. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read figs/recall/s40/report.md (new result), figs/recall/s37/report.md (answers), docs/notes/borrow_method.md with its addition, borrow_method2.md, borrow_method3.md, consults 79 to 81 in docs/notes/astra_consults.md, and docs/notes/plantsim_plan_v2.md. Do not run anything.

Where we stand. The filter with learned noise and the mixed prior (`mix learned`) beats a tuned BRPC in theta at every share of returns at 4 rows (0.63, 0.75, 0.84, 0.94) and at 20 rows (0.66) on a second simulator family; borrowing itself gives 0.71, 0.83, 0.94 and costs 1.05 where nothing returns. Three new ideas (discrepancy as fingerprint, partial change, standing rows) did not beat the present filter in toys. In several cells BRPC's chosen setting lies at an end of its list (sigma 0.35, motion scale 0.16 at 20 rows, hazard 0.40). New plant data are delayed without a date. The owner wants a paper at top-conference standard whose core is borrowing history, theta first, a particle filter.

1. What should the paper's main line be now, in one sentence, and what is its technical core (method, theorem, or both)? Is there a theorem about THIS filter that is true, not trivial, and explains the curve over the share of returns (a break-even share: gain per return against cost per new regime)? State it with assumptions and a proof idea, or say that there is none.
2. What does a hostile reviewer attack first, and which ONE study answers it best: BRPC with a wider list of settings, other rivals (which: online iHMM or switching filters, BOCPD with a simulator, multi-task or mixture priors), public simulators (name them, with parameters that jump and return, and why they are credible), drift, or something else? Give arms, cells, kill rule, rough cost on six workers.
3. Is any fresh idea for the method worth another round, given what the three failures show? At most one, with the reason it would not fail the same way.
At most 600 words.

### Answer
## 1. The paper

**Main line:** A particle filter that remembers past calibration posteriors can substantially reduce parameter error when regimes recur, even with fewer observations per batch than parameters, and the price of borrowing determines how often recurrence must occur.

I would promote `mix learned` to the main method. The contribution is **method plus a conditional risk theorem**. Learned noise makes the memory usable. S40's `reset learned` already beats BRPC everywhere, so the scientific comparison is `mix` against `reset` and `pool`.

**A theorem worth pursuing.** Take a uniformly sampled batch of a post-change visit. Let \(M,Z\) be the actual finite-particle estimates from `mix learned` and `reset learned`. Write \(M=wA+(1-w)F\), splitting particles by archived versus fresh origin using their posterior responsibilities.

Under a balanced population \(B\) of returning and new visits, define

\[
d^2=E_B\|M-Z\|^2,\qquad
e^2=E_B\|M-E_B[\theta\mid w,A,F,Z]\|^2.
\]

Let \(C>0\) be borrowing's excess MSE on new visits and \(G\) its MSE saving on returns. Then

\[
\boxed{|G-C-2d^2|\le4de.}
\]

Consequently, if \(e<d/2\) and the two conditional populations remain stable as the return share \(p\) changes, borrowing wins whenever

\[
p>\frac{C}{2(C+d^2-2de)}.
\]

With perfect conditional calibration the threshold is exactly \(C/[2(C+d^2)]\), below one half.

*Proof.* Expand the balanced excess risk as

\[
(C-G)/2=-d^2+2E_B[(M-Z)^\top(M-\theta)].
\]

Condition on the filter outputs and apply Cauchy–Schwarz.

The interesting result is that sufficiently calibrated borrowing must save more on returns than it costs on new visits. The proof is elementary. Its value depends on demonstrating that the bound is informative. Measure the signed cross-term directly and predict held-out shares.

There is **no unconditional threshold theorem** here. S40 changes archive size and regime diversity with recurrence. Its geometric-mean RMSE ratios also differ from this theorem's arithmetic MSE. Do not interpolate a threshold from S40.

## 2. The one study

**The first attack:** “You beat a method that cannot remember. Would an ordinary recurrent switching model do equally well?”

I would answer that before widening BRPC's grid. Grid boundaries threaten the BRPC headline, but leave the borrowing comparison intact.

- **Arms:** `mix learned`, `reset learned`, `pool learned`, and an online sticky switching PF with particle-specific regime histories, reusable parameter posteriors, and learned transition counts and new-state probability. Give it the same simulator, learned-noise likelihood and guided proposals. S32's plug-in transition rule is insufficient.
- **Cells:** both families, four rows, 10/14, 4/14 and zero returns. Thirty-two fresh paired streams per cell. Tune eight switching configurations on twelve separate streams per cell. Match processor budgets. Two ordinary repetitions and one large run.
- **Kill rule:** abandon the claim of methodological superiority unless `mix` beats the switching rival by at least 5% on ALL at 10/14 in both families, with paired 95% intervals supporting that margin at both budgets. Require zero-return harm against reset bounded below 10%. Publish FIRST and RET separately.
- **Cost:** approximately 45–52 processor hours, **8–9 hours on six workers**, assuming comparable optimized runtimes, excluding implementation.

## 3. Another method round?

**No.** Fingerprints needed kernel knowledge, partial changes bought flexibility with excessive alarms, and standing rows sacrificed information for estimating theta. The present filter has earned a serious adversarial comparison. Spend the next round establishing what is distinctive about its borrowing.

### Action
No further idea for the method now. v5.42: an online sticky switching filter as rival with a memory, BRPC with a wider list on the streams of v5.40, and the quantities of the break-even identity.


## 83. Review of v5.42 (a switching filter as rival) before the launch (2026-12-30, effort xhigh)

### Question
Review of study v5.42 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v542_spec.md, all of tools/recall_switch/, figs/recall/logs/s42_v542_run.sh and what they import; your advice that led to it: consult 82 in docs/notes/astra_consults.md; development report (not evidence): /private/tmp/claude-501/s/202570774666/scratchpad/v542/dev/report.md. Do not build or run study streams (seeds 44000-44399).

Question of the study: is our filter's borrowing (`mix learned`) better in theta than an ordinary online sticky switching particle filter (SW) with reusable regimes, learned transitions and a learned chance of a new one? Development streams suggest that SW is as good or slightly better. Part B: BRPC with wider lists on v5.40's streams. Part C: quantities of the break-even identity.

There is ONE review round, so report only what matters, by severity: errors that can change the answer (SW's marginal likelihoods, integration of theta over all visits, transition counts and concentrations, birth weights, resampling of histories, shared clouds; information one arm has and the other lacks; choice of settings per cell; budgets; scores, ratio directions, the fixed rule and its first line; large runs); whether SW is the strongest honest version and whether anything still handicaps it or favours it unfairly; part B's reuse of seen streams and its search; part C's bounds; the power; sentences the design cannot support. For each: file and line, a concrete case, the smallest fix. Say "no finding" for a part checked and found right.
Last, in three sentences: if SW equals or beats our filter, what remains as the paper's contribution?
At most 600 words.

### Answer
**Recommendation: fix two Part A issues before launch.** SW is a serious, honest rival. I found no reason to weaken it. This was a read-only review. No study stream was built or run.

### High severity

1. **SW silently loses its opening-batch budget.** `tools/recall_switch/arms.py:43`, `switch.py:185`, `tools/recall_prior/filters.py:69–70`, `tools/recall_share/arms.py:38–41`. Both proposals ignore `more` at batch zero. SW always draws 4,096 points, including large B where 16,384 were specified. Large `mix` actually gets 16,384. A poor initial cloud can affect every subsequent return. Pass `Settings(start=size.start)` and assert the actual draw count in both families.

2. **The selected rival need not answer the stated question.** `switch.py:125–145`, `run_v542.py:257–266`. Only `hdp` learns source-specific destinations and novelty together. `half` learns neither, and won development A10. Keep the eight-way competition, but also test the choice-stream winner of the two `hdp` settings at A10/B10 when displaced. Require superiority against both before claiming superiority over learned switching.

### Medium severity

3. **Compute matching is approximate and favours SW at the primary cells.** `arms.py:24`, development `report.md:146–161`. Large A10 takes 63 versus 45 seconds, large B10 74 versus 55. B's cloud remains 2,048 points at both budgets. Report processor ratios explicitly, call this approximate matching, and avoid claiming numerical convergence. Per-cell tuning also favours SW, appropriately for this adversarial comparison.

4. **Clarify the probabilistic interpretation.** `switch.py:127–130,163,230–236`. `share` counts the compulsory first departure as evidence for novelty, making its next probability 2/3 despite no previous choice. Exclude compulsory events from those counts. Birth variance is pooled across histories, so histories with different predecessor variances receive the same birth evidence. This matches the intended empirical transfer, but document it explicitly. The enumeration test (`test_v542.py:109–115,183`) disables that transfer.

5. **Part B can overstate robustness.** `readings.py:49–55`, `report.py:167–170`. An old BETTER BY AT LEAST 15% becoming merely BETTER still prints STANDS. Compare the 0.85 margin separately using v5.40's `said`. The walk establishes local coverage only. No finding on seen-stream disclosure, search mechanics, stored records, repetitions or seeds.

6. **Part C estimates bounds.** `breakeven.py:75–109`, `report.py:122–133`. The population inequality and recalibration gain are correct. Sampling variation can give positive estimated gain even when \(e=0\). Label YES/NO descriptive, replace “true” with “observed”, and suppress crossover estimates unless \(C,G>0\).

7. **Power is limited for the likely result.** `v542_spec.md:30,48`. At SD 0.11, 32 streams give 77% power for ratio 0.90 against 0.95, but only 17% for detecting SW superiority at 1.02, per budget. Joint power is lower. Preserve the rule and explicitly disallow equivalence conclusions.

**No finding** on marginal-likelihood arithmetic, all-visit integration, HDP counts and concentrations, importance weights, history resampling, cloud sharing, future-information leakage, score definitions, ratio directions, large-run separation, fixed-rule logic or first-line priority.

### If SW matches or wins

The contribution remains online calibration with reusable posterior information under severe data scarcity. The controlled reset and pool comparisons establish what memory buys and what it costs on these synthetic families. SW can become the principal estimator if it wins, with the risk identity explaining the trade-off conditionally and no claim of uniquely superior borrowing.

### Action
All findings accepted.


## 84. Review of tools/recall_fast (faster filters, same numbers) (2026-12-30, effort xhigh)

### Question
Short review of a speed-up package. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only), tools/recall_fast/ (489 lines). It gives faster versions of finished functions (cloud_density in tools/recall_several/filters.py:79, proposal densities in tools/recall_multi and tools/recall_share, SW in tools/recall_switch/switch.py, stream screening) and reuses finished loops through private copies of functions with other names bound. Claim: with exact=True whole runs equal the old ones to 1e-12. Do not run studies; static reading is enough.

Look only for what can make a new study wrong without anyone noticing: the proof of the neglected part of cloud_density (truncation at the box, small or no uniform part, log of a zero density, d = 1, large runs), caching by identity, private function copies that still see old names, the finite sum for log P(a, x), screened answers kept from another version or setting, float32 in exact=False. By severity, with file, line, concrete case, smallest fix; "no finding" for a part found right. At most 350 words.

### Answer
Static review only. No studies run. **The `exact=True` whole-run guarantee is unsupported.**

### High

- **Stale screening** — `recall_fast/screened.py:15–29`. Changing `GAP` or the truth generator while retaining TAG and seed silently reuses previous decisions. Moreover, the copied `world` inherits `KNOWN`, bypassing screening altogether (`recall_switch/streams.py:102`). Include a version and configuration fingerprint in the cache key and bind `KNOWN={}` privately.

- **Incorrect importance weights with `exact=False`** — `recall_fast/filters.py:47–51`, `recall_multi/jump.py:128`, `recall_noise/filters.py:245`, `recall_switch/switch.py:198`. The proposal includes the original simulator’s log likelihood, but both loops subtract the Torch simulator’s version. Their difference survives in the weights, particularly at small variance. Override `Additive.log` to return `self.like.log(t, x)` so cancellation uses identical arithmetic.

### Medium

- **Whole-run equivalence** — `recall_fast/kernels.py:142–147`, `recall_static/filters.py:110`. For two equal log weights of −20, original normalization gives approximately 0.5000000000000009 each, versus exactly 0.5. One newer particle can therefore trigger a different closure. Large runs offer more opportunities for divergence. `test_fast.py:100–105,124` checks only 40 batches, ordinary sizes, mean and evidence at `1e-8`. Retain original arithmetic for strict replay or narrow the claim.

- **Zero-uniform prior** — `recall_prior/laws.py:141–142`. With all atoms at zero and \(x=3,d=1\), even unpruned exponentials underflow. The floor prevents `log(0)` but silently returns all-zero origin probabilities. Use log-space normalization before supporting such priors. Existing arms are unaffected.

### Low

- **Identity cache** — `recall_fast/kernels.py:59–67`. Strong references prevent ID reuse, but modifying a cached cloud in place returns stale densities. Freeze stored arrays or bypass caching writable inputs.

### No finding

The omitted-mass proof correctly handles box truncation, small uniform shares, \(d=1\), and fixed-size clouds in large runs. Zero uniform disables pruning. The finite gamma sum is sound for finite positive inputs. The remaining private bindings correctly reach their intended implementations.

### Action
Weights with exact=False, kept answers and the claim corrected; stored clouds read-only.


## 85. Review of v5.43 before its launch (2026-12-30, effort xhigh)

### Question
Review of study v5.43 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v543_spec.md, tools/recall_direct/, figs/recall/logs/s43_v543_run.sh and what they import (tools/recall_switch, tools/recall_fast, tools/recall_versus); background figs/recall/s42/report.md. Do not build or run study streams (seeds 46000-46399).

Question of the study: does the switching filter SW, with ONE setting for all cells, have a smaller error of theta than tuned BRPC and than the same kind of filter without a memory, at 10, 4 and 0 returns of 14 changes in two simulator families; and does it break under drift inside a regime or near returns?

There is ONE review round: only what can change the answer, by severity: streams (drift, near returns, pairing), SW's fixed setting and its source, the fast code's use, BRPC's reuse and choice on 8 streams, score and ratio directions, order of claims, ordinary and large runs, the harm line, power, launcher, sentences the design cannot support. File and line, concrete case, smallest fix; "no finding" for a part found right. At most 400 words.

### Answer
## Launch blocker

- `tools/recall_direct/run_v543.py:139–141`, `tools/recall_nine/runner.py:90–98`. The new package and specification are untracked, and the launcher is gitignored. The study will refuse to start. Commit all three, force-adding the launcher.

## High severity

- `tools/recall_direct/arms.py:37–45`, `tools/recall_noise/filters.py:192–220`. **The comparison cannot isolate memory.** `reset learned` also learns within-regime motion, handles hazard differently and uses different particle budgets. Even an A0 win could reflect SW’s constant-theta assumption. Describe this as a comparison against `reset learned`, or add SW forced to open a fresh label at every change.

- `tools/recall_direct/report.py:65–67,86–89`. **“Does SW break?” remains undefined.** SW could deteriorate substantially while still beating BRPC. Furthermore, drift diagnostics compare 16 attacked streams against 24 controls. Define failure beforehand and report paired attack/control SW RMSE ratios and label-split differences on the same 16 seeds. Near-return conclusions cover B alone here.

## Medium severity

- `docs/notes/v543_spec.md:21–23`, `tools/recall_direct/run_v543.py:51,201–209`. Memorylessness does not imply identical optimal BRPC settings. Near returns change observations and restart evidence. Tune Bn1/Bn3 separately or explicitly call these transferred configurations. The eight-stream search also supports conclusions conditional on the selected configuration. Applying its initial grid to historical v5.37 N4 records produced four different winners across the 495 eight-stream subsets. Report selection stability.

- `docs/notes/v543_spec.md:45`, `figs/recall/s42/report.md:74,125`. Using historical log-ratio effects and SDs, estimated large-run power at 24 streams is 60% in A0 and 61% in B0. Joint power is at most approximately 37%, before ordinary-run agreement. B0 previously used another setting. Consider 50 streams per zero-return cell or explicitly accept low power.

- `tools/recall_direct/streams.py:144`, `report.py:89`. Near-return movement includes five zero first visits and measures third visits from the original level. Record the ten successive return displacements instead.

## No finding

Drift construction, near-return generation, pairing, fast-filter wiring, BRPC search arithmetic, score and ratio directions, claim order, ordinary/large agreement and specified harm rule. Keep harm explicitly nominal. Recomputed `hdp shared` choice gaps were 0.512% average and 1.291% maximum.

Shell syntax and independent seed search passed. Cache permissions prevented full precheck. No study streams were built or run.

### Action
Break defined beforehand, paired ratio against the cell without the attack, claims ordered by returns, wording limited, displacements recorded; more streams at 0 returns declined for time, low power stated.


## 86. Review of v5.44 before its launch, and of the theorem on the learned variance (2026-12-30, effort xhigh)

### Question
Review of study v5.44 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v544_spec.md, tools/recall_variance/, figs/recall/logs/s44_v544_run.sh and what they import (tools/recall_direct, tools/recall_switch, tools/recall_fast); background docs/notes/borrow_method4.md, sections 3, 4 and 6. Do not build or run study streams (seeds 47000-47399, 46000-46399). The order of the claims is being changed right now: four times the error first, then the usual error; files may differ by that.

Question of the study: in online calibration with a memory of regimes and a biased simulator, does the residual variance decide how many regimes the filter sees and how good theta is: variance learned by label, one learned for the stream, or held at the noise?

There is ONE review round. (A) Only what can change the answer, by severity: truth and projection at four times the error, the screen, the arm with one variance (nine whole runs averaged by evidence: is that Bayes' rule here?), the arm at the noise (is it a fair opponent?), BRPC with sigma held, label counts and the cap of 48, score and ratio directions, claims, kill rule, launcher, sentences the design cannot support. File and line, concrete case, smallest fix; "no finding" for a part found right. (B) Is the theorem in borrow_method4.md section 3 right as stated? Name any wrong step or missing assumption (inputs i.i.d. from one law inside a regime, max over split points and over many labels, evidence rather than maximised likelihood, n smaller than d). At most 500 words.

### Answer
## A. Pre-launch review

**Hold for two interpretation fixes and one reporting bug.** Paths below are relative to `tools/` unless indicated.

1. **High — Projection and screen.** `recall_variance/streams.py:75–86,104`, `recall_range/streams.py:98–121`, `recall_shared/shared.py:95–115`. Doubling the discrepancy correctly quadruples its mean square. But descent from an exactly stationary point also stays at a saddle. The screen ignores nearby rivals within 0.15. Development example B, seed 47945, all coordinates 1.5, passes both screens. Refitting on the common rows moves coordinate five to 1.483 and 1.451 respectively, improving SSE. Score against **generating theta** and remove the guarantee of an unchanged population projection. Check positive curvature if claiming a local minimum. Screening alone cannot establish easier discrimination.

2. **High — Kill rule.** `recall_variance/readings.py:39–48`. All means below 1.03 can coexist with substantial plausible losses and incorrect label counts. Call this a decision about observed theta RMSE. Require every upper bound ≤1.03 for statistical noninferiority. The failure message also checks only cells above 1.03. I reproduced “NO interval excludes 1” with A10x4 1.050 [0.946,1.165] and B10x4 1.020 [1.012,1.028]. Check all cells, distinguishing directions.

3. **High — Saturation.** `recall_switch/switch.py:129,147–150,294`. At 48, new labels become impossible and transitions renormalize, potentially changing theta itself. All four development x4 means saturate. Report cap-hit frequency and timing, and run a higher-cap sensitivity before generalizing. Mean counts can conceal offsetting errors.

4. **Medium — SW one.** `recall_variance/arms.py:27–36,51–71`, `recall_switch/switch.py:186–209,267–271`. **No finding** on sequential Bayes weighting. Normalizers are included. The held law approximates a point; the grid omits 9.6% of the continuous prior above 16× noise. The development example reaches 17.66×. Check endpoint mass and grid sensitivity. `recall_range/streams.py:125–127` reports residual mean square, not centered variance.

5. **No finding** on matched SW-noise ablation, held BRPC sigma and renewed tuning, ALL RMSE, paired ratio directions, distinct-level counts, or revised claim order. BRPC’s usual-error tuning population differs as disclosed. Beating noise alone cannot establish that variance must be learned.

**Launcher:** `recall_direct/run_v543.py:139–143`. Commit the currently untracked package, specification and ignored launcher before starting. The prerequisite pick exists.

## B. Theorem

**Incorrect as stated** (`docs/notes/borrow_method4.md:33–43`).

- **(a)** Linearization is approximate. Conditional Gaussian noise with systematic discrepancy gives a noncentral quadratic form. Central chi-square requires spherical centered residuals independent of the projector. With \(n<d\), full row rank permits linearized interpolation, while bounded nonlinear fitting and integrated evidence differ. The cost depends on data, priors, history and competing labels.
- **(b)** A fixed growing split admits the proposed Laplace penalty under regularity, interior identification and suitable priors. The sandwich matrix needs the full Hessian and variance score. Pointwise convergence cannot establish consistency over searched splits, short segments, recurrent allocations or proliferating labels.
- **(c)** The stated threshold requires balanced groups, common local curvature and variance, and a quadratic approximation.

Read-only review. BRPC development checks only. Neither study range was built or run.

### Action
Screen, kill rule, cap and wording changed; cells with unequal error sizes added; the theorem is called a heuristic until it is restated and proved.


## 87. Proof check of the restated theorem (docs/notes/borrow_theorem5.md) (2026-12-31, effort xhigh)

### Question
Check the proofs in /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC/docs/notes/borrow_theorem5.md line by line (read only; no filter runs, small numerical checks of an inequality are fine). It replaces a theorem you found wrong in docs/notes/astra_consults.md, consult 86, part B. Setting: a switching particle filter with reusable regime labels for online calibration of a biased simulator; the working variance s^2 is held at the noise or learned.

1. For each of Theorems 1, 2, 3a, 3b and Corollary 2: right, right after a named repair, or wrong; with the exact line and a counterexample where wrong. Look at conditioning on data, prior on labels, priors of new labels, recurrent histories in the union bound, the power alpha, n < d.
2. Is Theorem 3b (a constant price per change gives false one-batch labels in proportion to the length of the stream, whatever the variance) known, e.g. for product partition or Bayesian change-point models, hidden Markov models or Dirichlet processes? Name the closest results and what remains new.
3. A practical consequence: should the filter's prior price of a change grow with log T, or should a minimum visit length be required? Which one is better founded for regimes of unknown length, and what does it cost in delay at 4 rows per batch? One recommendation, exact enough to code as a small change of the filter's prior (tools/recall_switch/switch.py).
4. Is this worth a place in a paper at all: main text, appendix or not?
At most 700 words.

### Answer
**Verdict: appendix, after repairs.** The replacement fixes most of consult 86B. The biggest remaining problem is the interpretation of Theorem 3b. A constant change hazard is insufficient.

### 1. Proof audit

Line numbers refer to `docs/notes/borrow_theorem5.md`.

**Common repair (7–18).** Fix \(s^2>0\) independently of the observations, use a data-independent prior on partitions and identical independent parameter priors for every label. Completing the square (18–20) is correct. The deterministic inequalities survive common plug-in variance substitution. Conditioning on a variance learned from these data does not preserve independence or A5. The inherited priors in SW (77) need separate analysis.

**Theorem 1 — right after centering and zero-rank repairs.** Lines 30–34 establish both inequalities, including \(n<d\). Define the rank-zero case separately, with \(\log BF=0\). Lines 28 and 34 incorrectly infer \(E[rr'|X]=vI\) from independence. Take \(n=2,d=1,\phi=x,\ y=1\), with \(x=-1,2\) having probabilities \(2/3,1/3\). Then \(\theta^*=0,r=1\), yet \(ED=6/5>v=1\). Require \(Er=0\).

**Theorem 2 — right.** Lines 47–51 correctly bound integrated evidence, and the strong-law argument works for fixed \(k,d\) and supported histories. Line 14’s simplified price requires isolated interior batches and unchanged destination factors. The last batch costs only one transition. Line 53 correctly limits the conclusion.

**Theorem 3a — right.** Lines 59–63 correctly handle determinants, fractional powers and recurrent histories. At change \(j\), at most \(j\) destinations exist, counting one fresh label. Their powered probabilities contribute at most \((k!)^{1-\alpha}\). Marginalize auxiliary urn choices first. Line 66’s Gaussian moment requires centered independent Gaussian residuals and \(\alpha v<s^2\). Matching variance alone does not establish A5.

**Theorem 3b — right under A6, wrong as advertised (3, 66).** Lines 57–64 correctly establish linear posterior *expected singleton count*. A6 must cover zero-mass singleton refinements too. It already requires conditional prior singleton probability at least \(1/(1+e^\rho)\) given every remaining partition. Counterexample to the headline: a symmetric two-state Markov chain with constant hazard has at most two singleton labels. Future destination probabilities can also change when inserting a label. Line 66’s necessary price concerns aggregate reassignment odds, not directly each switch.

**Corollary 2 — right after replacing the uniform eigenvalue condition.** Lines 69–71 have the correct noncentral law and means. But with i.i.d. rows and \(n\ge2\), two feature vectors can be arbitrarily close with positive probability, precluding uniform \(\omega>1\). For example, use Gaussian features in five dimensions with four rows. Replace line 70’s sufficient threshold by

\[
E[(1-2/(1+\omega_t))(n+\lambda_t)]
>2(\bar\rho+EO_t+\|a\|^2/\tau^2),
\]

where \(\lambda_t\) is line 69’s noncentrality. The probability \(p\) measures oracle BF exceedance, not actual openings.

### 2. Novelty

[Lau and Green, §3.1](https://www.asc.ohio-state.edu/xu.214/stat882/Papers/LauGreen.pdf) give essentially the reassignment identity. [Miller and Harrison, Lemma 13](https://jmlr.csail.mit.edu/papers/volume15/miller14a/miller14a.pdf) use singleton splitting for inconsistency. [Camerlenghi et al., Proposition 4](https://arxiv.org/pdf/2108.11997) establish linear singleton growth under contaminated priors. [Fox et al.](https://arxiv.org/abs/0905.2592) document redundant HMM switching. [Barry–Hartigan](https://www.tandfonline.com/doi/abs/10.1080/01621459.1993.10594323) require contiguous blocks, excluding the interior reassignment.

I found no exact equivalent of 3b’s datawise posterior bound. Its novelty is modest.

### 3. Recommendation

**Add a soft \(\log T\) surcharge on new labels only.** Unknown visit lengths make a hard minimum unjustified. Preserve recall of established regimes. In `switch.py`, after line 265, behind an opt-in flag:

```python
p[:, :, MOST] /= T
p /= p.sum(axis=(1, 2), keepdims=True)
```

This preserves return-versus-stay odds. It is a practical heuristic outside 3a’s guarantee.

With RMS mean separation \(\Delta\), four Gaussian rows supply approximately \(2\Delta^2/s^2\) nats. At \(T=150\), the extra evidence costs approximately **2.5 batches** for \(\Delta=s\), **10 batches** for \(\Delta=s/2\), before parameter uncertainty.

### 4. Paper

Keep Theorem 2 and repaired Corollary 2 as the calibration explanation. Put proofs and 3a–3b in the appendix. Avoid claiming a consistency theorem for SW.

Read-only review. No filter runs.

### Action
Repairs listed at the head of the note; material for an appendix. The surcharge on new labels is not tried: v5.42 and v5.43 show about the right number of labels without drift, and it would delay new regimes.


## 88. Review of v5.45 before its launch (public queueing network) (2026-12-31, effort xhigh)

### Question
Review of study v5.45 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v545_spec.md, tools/recall_queue/ (with queue.c), figs/recall/logs/s45_v545_run.sh and what they import (tools/recall_direct, tools/recall_switch, tools/recall_fast, tools/recall_noise); background docs/notes/public_simulators.md section 2B and figs/recall/s43/report.md. Do not build or run study streams (seeds 48000-48399, 47000-47399).

Question of the study: on a public three-station queueing network (f = Whitt's QNA formula, truth = event simulation, theta = 3 mean service times, returning products), does the switching filter SW, unchanged, have a smaller error of theta than tuned BRPC and than the filter without a memory? In development our older filter `mix learned` is ahead of SW by up to 15 % where nothing returns.

There is ONE review round: only what can change the answer, by severity:
1. QNA as coded against Whitt 1983 (systems B, D, E come out 0.1 to 0.8 % too high where arrival streams have a squared coefficient of variation above 1: which formula or correction is missing?); the event simulator (warm-up, the start of a row, dependence between outputs of one row).
2. The response's scale rule (y = log(time)/UNIT, UNIT from 40 development products), what each method is told, fairness to BRPC, its choice on 5 streams; the continuation of f outside the box.
3. Physical and projected truth; streams, returns, near products; scores, ratio directions, claims, harm, power, launcher.
4. Why could `mix learned` beat SW here: name the most likely cause visible in the code or the design (merging of labels, constant theta, hazard, inherited variance, Student or Gaussian noise, 8 batches a visit), and one cheap check for it.
File and line, concrete case, smallest fix; "no finding" for a part found right. At most 550 words.

### Answer
**Hold launch until the QNA version is settled.** I found the correction that reproduces the published tables numerically.

### 1. High — QNA is a hybrid of two versions

`tools/recall_queue/network.py:37,46` — [Whitt 1983, equations 27, 42 and 45](https://www.columbia.edu/~ww2040/QNA_1983.pdf#page=19) floors service SCV at 0.2 **in departures only**, and sets \(g=1\) for arrival SCV \(a\ge1\). The code omits that floor, affecting D.

[Dai et al., Tables II–III](https://people.orie.cornell.edu/jdai/publications/daiNguyenReiman94.pdf#page=10) are reproduced by retaining unfloored departures and replacing the upper branch with

\[
g=\exp\!\left[-\frac{(1-r)(a-1)}{(1+r)(a+10c^2)}\right],
\]

where \(c\) is already service SCV. This is my inferred correction. I independently verified **20/20 totals to five significant digits and 12/12 D station times to three decimals**. At E1, rate 0.215, station 3 changes from 2.593 to 2.231, a **0.273** response shift.

Freeze either literal Whitt or the table-matching variant, identify it precisely, regenerate UNIT and projections, and replace `test_v545.py:42–43` accordingly.

### 2. High — BRPC sensitivity

`simulator.py:61–69`, `tools/recall_versus/rivals.py:75–105` — The tangent is continuous, but BRPC alone extrapolates. At D, rate 0.215, means (4/3, 0.75, 2.28), stepping 0.08 beyond coordinate 3 adds **5.01 response units**. Post-resampling moves can consequently inflate running sigma. Record outside posterior mass and check a clipped-input continuation on development.

`simulator.py:153–158` — UNIT algebra is sound, but its exact development seed and unrounded quantile are missing. Freeze both. The 0.2 is a learned-variance floor or running initialization. Fixed BRPC configurations use their selected sigma. No truth leakage found.

`recall_direct/arms.py:19,53–55` — Five streams, one repetition and adaptive search risk an unstable winner. Check leave-one-stream-out winner stability and repeat finalists before freezing.

### 3. Medium — interpretation and inference

- `simulator.py:119–131`, `streams.py:86–89` — Near distances use physical coordinates and a sandwich approximation. Report realized projected distances too. `report.py:81` incorrectly guarantees physical ratios approach one. The error cross-term can reverse rankings. Remove that guarantee.
- `readings.py:11–14`, `report.py:64–72` — No finding on pairing, direction, claim order or harm coverage. Label the 60 projected comparisons individually unadjusted. With 20 streams, assumed log-ratio SD 0.10 and true ratio 0.95, single-test power is only 59%.
- `queue.c:33–58`, `simulator.py:103–105` — No finding on routing, empty starts, completion windows or row independence. Verify warm-up sensitivity by doubling it for heavy E products. Returns and seed separation look correct.

### 4. Most likely explanation for `mix learned`

`recall_prior/laws.py:47–65,165–166`, `recall_switch/switch.py:3–8` — New physical products occupy only 3.3% of the box. Mix learns a broad Student prior there, while SW must choose between diffuse births and constant old labels. Eight batches magnify recognition mistakes. Both integrate learned noise. **Cheap check:** compare `mix` against `theta` on development, removing only the broad prior contribution.

**Launch blocker:** `run_v545.py:35` requires committed files. The package, spec and ignored launcher are absent from HEAD. Commit all three. Shell syntax passed. Matplotlib’s writable-cache requirement blocked full precheck here. No streams built or run.

### Action
Table-matching QNA to be used and named, BRPC checked outside the box, wording corrected; the explanation (a broad law for new thetas) is tested on development streams.


## 89. Review of v5.46 (POP) before its launch, and of the proposition on borrowing (2026-12-31, effort xhigh)

### Question
Review of study v5.46 before its launch. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only). Read docs/notes/v546_spec.md, tools/recall_pop/, figs/recall/logs/s46_v546_run.sh and what they import (tools/recall_switch, tools/recall_fast, tools/recall_direct, tools/recall_queue); background docs/notes/borrow_method6.md, sections 2 to 4. Do not build or run study streams (seeds 49000-49399, 48000-48399). Being changed right now: claims 2 to 4 are judged on the mean over the claim's cells with families weighted equally, and fail also if one cell's whole interval lies above 1.03; that difference is no finding.

The filter POP: the online switching particle filter SW with reusable regime labels, where a new label's theta comes from the uniform law on the box or from a population law (Student t of a normal-inverse-Wishart fitted to the clouds of the existing labels), the origin being a flag of the label and the share learned.

There is ONE review round. (A) By severity, only what can change the answer: is POP a valid sequential Bayesian filter as coded (no look ahead, same density in evidence, weights and cloud moves, normalisation on the box, learned share by history, resampling of flags, one population law for all histories, fit including labels born from it); streams (clustered, uniform, two clusters, returns); BRPC-pool as a fair rival; transferred BRPC choices; two runs a stream; scores, ratios, claims, kill rules, power; launcher; sentences the design cannot support. File and line, concrete case, smallest fix; "no finding" for a part found right. (B) The proposition of borrow_method6.md section 3: right as stated and proved? Does it hold for POP as coded? (C) Is there prior work that already does this online for calibration or change-point problems (name it), and is "new but similar" worth a claim of its own in a paper? At most 600 words.

### Answer
## A. Pre-launch review — hold

Paths below are relative to `tools/recall_pop/` unless qualified.

**1. Blocker — K1 is unenforced.** `v546_spec.md:3`, `s46_v546_run.sh:37–49`, `run_v546.py:48–71`. The launcher proceeds without v5.45’s verdict. Its report was absent at review time. Require both Dnew and Enew projection comparisons to show **SW / SW pop WORSE** before creating the study manifest, and record the report hash. The package, specification and launcher also still need committing. The four-hour limit has no enforcement.

**2. High — BRPC-pool receives incorrect variances.** `rival.py:87`, `calib/online_calibrator.py:347–354`. The inherited covariance centres each expert on a partially accumulated mean. I reproduced variance 0.5 with two equally weighted point masses both at 2, whose variance is zero. This artificially broadens the rival’s population. Compute its covariance separately from normalized particle and expert weights around the final mean. The half-population sampler and restart bookkeeping have no finding.

**3. High — the stream laws change the scientific question.** `streams.py:88–110,137–147`, `recall_several/streams.py:42`. Uniform means screened, separated draws from [0.2,2.8]⁽ᵈ⁾, excluding 51% of SW’s five-dimensional prior volume. This favors central borrowing. Separation also inflated clustered D’s mean coordinate SD from nominal 0.15 to 0.183 in 2,000 independent generator-only trials with 15 products. D’s projection changes it further. Two-cluster rejection can suppress one group. Document realized spreads and group counts, and use unrestricted uniform draws for a genuine prior-matched control. Return construction has no finding.

**4. Medium — normalization is approximate.** `recall_prior/laws.py:59–66`. With one five-dimensional central label and covariance \(0.25I\), numerical integration gives total density 0.99296. This affects birth odds and evidence, although the constant cancels in moves. Use tolerance-controlled box integration or quantify sensitivity.

**5. Medium — interpretation and power.** `readings.py:32–36,99–100`, `v546_spec.md:36–44`. A significant 2% loss can pass claim 2. K2 cannot establish queue-only benefit, and K3 cannot establish failed evidence insurance. State the margins and decisions literally. Five pilot streams give fragile power estimates. Using the printed uniform ratios and independent Gaussian log-ratios with SD 0.10, I obtained 62% claim-2 power in 30,000 simulations. Publish sensitivity to scatter and within-family correlation.

**No finding** on look-ahead, birth/continuation weights, Metropolis targets, history-specific eligible-birth counts, flag resampling, or the shared past-only fit including T-born labels (`pop.py:108–242`, `recall_switch/switch.py:112–114`). POP is a coherent approximate sequential filter. No finding on transferred configuration lookup, two-run squared-error aggregation, paired ratios, revised pooling, claim order or kill-rule arithmetic. Transfer remains descriptive. Separate clouds invalidate a zero-extra-simulator-cost claim.

## B. Proposition

`borrow_method6.md:38–49`. **(a)–(c) correct** conditional on common component likelihoods and fixed birth laws. With \(B\le K\) eligible births, the all-uniform probability is \(1/(B+1)\), preserving the bound.

**(d) needs qualification.** Require continuity at the concentrated parameter and appropriate convergence for expectations. The KL gain is asymptotic. With uninformative observations, \(G=1\) regardless of KL.

**No production guarantee.** `pop.py:180–186` inherits variance from POP’s own weighted clouds, which diverge from SW’s. Even exact integration would leave this difference. Particle pruning adds another failure route. Label `report.py:101–105` diagnostic only.

## C. Novelty

[Yıldırım, Singh and Doucet](https://www.stats.ox.ac.uk/~doucet/yildirim_singh_doucet_OnlineEMforChangepointModels.pdf) learn new-segment normal-inverse-gamma parameters online. [Xu et al.](https://arxiv.org/pdf/2006.11441) combine recurring experts with online-learned initialization. I found no exact calibration counterpart.

**Worth a distinct empirical contribution** for recurrent projected calibration. Add a fixed-half-share, correctly moved POP ablation before attributing gains to share learning or claiming methodological novelty.

Read-only BRPC toy enumeration and revised decision tests passed with plotting imports stubbed. No study streams were built or run.

### Action
K1 enforced, covariance of the pooled rival corrected, fixed-share ablation added, wording of claims and limits corrected.


## 90. The evidence after v5.46 judged as a reviewer would (2026-12-31, effort xhigh)

### Question
You are the most demanding but fair reviewer of a paper we could write now (UAI, AISTATS, or a statistics journal such as Technometrics). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only, no runs). Read figs/recall/s42/report.md to s46/report.md (first lines, main tables, "What may not be said"), docs/notes/borrow_method6.md, borrow_theorem5.md and public_simulators.md.

The paper: online Bayesian calibration of a biased simulator whose parameter theta jumps between regimes. Method POP: a particle filter over regime histories with reusable labels; residual variance learned by regime; a new regime's theta from a uniform law or from a population law learned from earlier regimes, share learned. It borrows from the same regime, a returning one, and a new but similar one. Rival: BRPC (NeurIPS 2026), no memory; also no-memory, pooled and older mixture filters. Evidence: two synthetic simulator families and one public queueing network. No real data yet; a public wind tunnel data set is waiting for permission to download, real plant simulation data are delayed.

Answer, ranked by weight:
1. The three objections most likely to sink it, each with what in our reports supports or answers it.
2. Which ONE or TWO experiments, possible now without new data, would remove most doubt? Candidates: published change-point or multi-task rivals adapted to calibration (name which, exactly), BRPC tuned in every cell, forecast of the response beside theta, drift inside regimes with POP, sensitivity to particles, d, batch size, longer streams, wall time against accuracy. For each chosen: cells, arms, claim, kill rule, at most 4 h on six cores.
3. The exact statement of contributions you would accept, in three sentences, and a title.
4. Which venue, honestly, and what real data would change.
At most 700 words.

### Answer
**Verdict: weak reject at UAI/AISTATS today, but a credible paper is emerging.** The strongest result is that borrowing helps even when nothing returns. I would build the paper around that finding.

## 1. Three objections, ranked

**1. What is actually new? (40%)**

A [sticky HDP-HMM](https://arxiv.org/abs/0905.2592) with a [robust historical prior](https://pubmed.ncbi.nlm.nih.gov/25355546/) is an established combination of ideas. Most of the impressive gains over BRPC already belong to SW. In s42 the ordinary switching model defeated your earlier method. In s43 SW/BRPC was 0.687 and 0.551 at ten returns.

The compelling answer is s46. With similar products and **zero returns**, POP/SW was 0.882, 0.888 and 0.729, all intervals below one. All five prespecified claims passed. However, the corresponding pooled advantage over `mix learned` was only 3.3%, at 2–5 times its computational cost. The incremental value of learning the share remains modest.

**2. Are you solving a practically important calibration problem? (35%)**

A and B construct the desired calibration target. The queue is genuinely valuable independent evidence, but its regime schedule is yours. In s45 Dret, SW/BRPC rises from 0.561 against projected θ to 0.854 against physical θ. In Eret it rises from 0.715 to 0.933. SW actually loses Enear by 11% against the projection.

No report establishes better response forecasting. A practitioner can reasonably ask what the improved parameter estimate buys.

**3. The robustness story outruns the evidence and theory. (25%)**

S44 is excellent evidence that residual variance matters. In B10x4, fixing it at measurement noise creates 77 labels for five regimes, versus 5.11 when learned. Yet `borrow_theorem5` covers a restricted linear model and still requires repairs.

The population insurance proposition concerns exact predictive log scores. In s46 Au10, seven of twenty particle runs exceed its diagnostic loss threshold. Bu0 shows significant 1.2% RMSE harm. S43's severe drift destroys SW's advantage in A. Report these boundaries prominently.

## 2. The two experiments I would fund

### A. Published rivals and a factorial ablation — highest priority

- **Cells:** Ac0, Bc0, Dc0, Ac10, Bc10, Dc10. Twenty fresh paired streams each.
- **Arms:** Three transition models, each with uniform and POP birth priors. Use [Wilson, Nassar & Gold (2010)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2966286/) learned-hazard BOCPD, [Stimberg, Ruttor & Opper (AISTATS 2012)](https://proceedings.mlr.press/v22/stimberg12.html) reusable-state CRP adapted to online particles, and SW. Match likelihood, variance learning and particle budgets. Identify adaptations explicitly.
- **Claim:** Population borrowing helps without recurrence, and recurrence adds value beyond population borrowing.
- **Kill:** Require POP/population-BOCPD ≤0.95 with upper 95% interval below one at ten returns, pooled equally across families. Require upper bound ≤1.03 without returns. If the population CRP matches POP, drop any claim that sophisticated transition modeling is essential.
- **Budget:** Approximately 8 processor-hours at 40 seconds per fit, allowing substantial overhead within four hours.

### B. Genuine prospective response prediction

- **Cells:** Dret, Eret, Dnew, Enew, Enear, twenty fresh streams each.
- **Arms:** POP, SW, `mix learned`, per-cell tuned BRPC.
- **Scores:** Before observing each batch, forecast its responses conditional on its inputs. Report CRPS, RMSE, interval coverage and both θ targets.
- **Claim:** Better calibration delivers predictive utility.
- **Kill:** Require pooled CRPS superiority over BRPC on returns and exclude a loss exceeding 3% against SW on new products. Otherwise withdraw the predictive-benefit claim.
- **Budget:** Approximately 4–5 processor-hours before forecasting overhead, using s45 timings.

I would prioritize these over further dimensional sweeps or exhaustive BRPC retuning.

## 3. Title and contributions

**Online Bayesian Calibration with Returning and Related Regimes**

We develop a sequential calibration filter that reuses previously inferred regimes and learns a population prior for newly encountered regimes under simulator misspecification. We derive a cumulative predictive log-loss bound for the corresponding exact-filter construction with learned borrowing weights. Across two synthetic simulator families and a published queueing network, we identify when regime reuse, population borrowing and residual-variance learning improve calibration accuracy.

## 4. Venue

**Technometrics is my first choice**, especially with real data. UAI is the better conference gamble if experiment A succeeds. AISTATS needs a stronger methodological or theoretical contribution.

The wind tunnel would materially improve credibility through independently imposed, recorded returns. Preserve chronological order, tune on `_single`, test once on `_multi`, and emphasize hatch recovery. Plant data containing genuinely new, related products would address the more distinctive POP claim and could change my recommendation to accept.

### Action
Both proposed experiments are built: v5.47 forecasts of the response on the queue, v5.48 published rivals times birth laws. Title, venue and main method are decisions of the owner.


## 91. Review of v5.47, one-step forecasts, before the run (2026-12-31, effort xhigh)

### Question
Review of a study before it runs (read only; you may run small computations in memory, no study streams: seeds 50000-50399 are forbidden, 50900-50949 allowed). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Specification docs/notes/v547_spec.md, code tools/recall_forecast/ (arms.py, readings.py, streams.py, run_v547.py, report.py, test_v547.py). It answers your experiment B of consult 90 (docs/notes/astra_consults.md): one-step forecasts of the response by POP, SW, `mix learned` and BRPC tuned for the forecast. Numbers in the spec still marked DEVTABLE and RUNTIME are being filled in; ignore them. This is the only review round of yours.

Questions, answer each with the evidence (file and line, or a computation):
1. Is each arm's forecast the law that the method itself implies for the next batch, given only the past and the inputs: label chances, new labels, theta's walk, variance laws, BRPC's experts, discrepancy and young expert? Does anything from the batch itself leak in? Is any arm handicapped, above all BRPC?
2. Are CRPS, log score, coverage and the split into FIRST, NEXT, LATE computed correctly, with the same rows for all arms? Is the Monte Carlo size enough for the differences that matter, and is the CRPS estimator unbiased across different numbers of draws?
3. Do the claims, order and kill rule answer the question fairly, and is the oracle described correctly?
4. Anything that would make the result wrong or unusable. Separate what must be changed before launch from what is only better.
At most 500 words.

### Answer
**Verdict: hold launch for two scoring fixes and a correction to BRPC’s interpretation.** The prospective comparison itself is sound. I reviewed read-only and ran small in-memory checks in BRPC using development seeds only.

### 1. Forecast laws and leakage

POP and SW correctly marginalize histories, stay/return probabilities and label clouds. POP splits births between uniform and truncated Student laws. Both carry forward the appropriate truncated inverse-gamma variance laws. `mix learned` correctly applies the motion-class walk, hazard, uniform, population and archived-cloud jumps (`filters.py:46–55,82–116`; `recall_pop/pop.py:180–216`; `recall_noise/filters.py:172–251`).

**No leakage found.** Although POP’s hook executes after some current-batch calculations, it reads preceding state and transition probabilities. Changing all four final responses and the batch-derived variance from 0.04 to 3 on a synthetic example (50922) changed every arm’s forecast means, SDs and weights by exactly zero.

BRPC’s mixture correctly includes normalized expert and particle weights, discrepancy and observation variance. Its Gaussian alternative faithfully reproduces the code’s omission of between-expert variance. Motion already occurs after resampling (`rival.py:22–39`; `calib/online_calibrator.py:216–245`; `calib/pf.py:157–164`). Per-cell tuning of both forms is fair.

**Correct the young-expert description** (`v547_spec.md:14–17`; `report.py:104`). B-BRPC’s newborn has already assimilated the preceding batch. Pruning and restarts alter its normalized mass. At hazard 0.05 on Dret 50940 I observed 0.05127 and 1.0. C-BRPC has one expert and no prospective hazard mixture (`calib/restart_bocpd_hybrid_260319_gpytorch.py:183–205,305–380`; `single_segment_controller.py:314–369`). Keep the native forecasts.

### 2. Scores and Monte Carlo

Coverage, negative log-density arithmetic, Gaussian CRPS and common masks are correct. FIRST/NEXT/LATE contain 15/32/80 queue batches and 14/30/75 synthetic batches (`scores.py:25–68`; `report.py:44–52`).

**Fix CRPS bias.** The distinct-pair correction assumes independent draws; antithetic pairs and systematic sampling violate this (`scores.py:19–36`). For identical standard normals at zero, relative bias is exactly −1/(2N−1). Use independently generated ensembles for the cross-distance term.

Sixteen redraws over 39 scored Dret batches (50940) gave POP/BRPC and POP/SW log-ratio SDs of 0.135% and 0.194%. Encouraging for 3%, insufficient assurance for marginal superiority.

**Fix mixture log scoring.** Against full-particle B-BRPC (hazard 0.05, noise 0.35), subsampling inflated negative log scores by 0.131 nats/row overall and 1.279 on FIRST. Use full BRPC particles and check convergence for other arms.

### 3. Claims and oracle

Order, equal-family pooling, cell veto and kill rule faithfully implement consult 90 (`readings.py:11–40`; `recall_pop/readings.py:41–68`). They establish predictive utility, without establishing causation through θ. The oracle correctly uses projected θ and input-averaged residual mean square; it is beatable (`arms.py:35–37`; `recall_queue/simulator.py:123–135`).

### 4. Further improvements

Restore both θ-target RMSE tables requested in `astra_consults.md:5404`. Records already contain both (`arms.py:44`). Report sensitivity to BRPC breakdowns and disclose that archived-cloud components receive 150 draws (`filters.py:115`).

### Action
All points taken: wording on the young expert, independent draws in the CRPS, all particles in the log score, theta errors reported beside the forecasts.


## 92. Review of v5.48, published transition models, before the run (2026-12-31, effort xhigh)

### Question
Review of a study before it runs (read only; small computations in memory allowed, no study streams: seeds 51000-51399 forbidden, 51900-51949 allowed; the cores are busy, so stay small). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Specification docs/notes/v548_spec.md, code tools/recall_rivals/ (models.py, arms.py, streams.py, readings.py, report.py, run_v548.py, test_v548.py). It is your experiment A of consult 90 (docs/notes/astra_consults.md): three transition models (learned-hazard change-point detection after Wilson, Nassar and Gold 2010; reusable CRP states after Stimberg, Ruttor and Opper 2012; our SW/POP), each with uniform births and with births from the learned population law. This is the only review round.

Answer each with evidence (file and line, equation, or computation):
1. Are arms (a) and (b) fair versions of the published models? Check against the papers' equations, above all the hazard learning in (a) and the change law in (b). Is the spec right that SW is Stimberg's model except for the exclusion of the present label and the memory of passages between labels? Is any arm handicapped?
2. Do claims, limits and kill rules follow from the question, and do the report's sentences follow from the readings? 20 streams a cell take about 2 h; is 40 (4 h) needed for claim 3 (loss above 3 % excluded) and for the equivalence reading 0.97 to 1.03?
3. What may the paper still call its own if POP and (b) with the population law tie? One exact sentence.
4. Anything that would make the result wrong. Separate "must" from "better".
At most 500 words.

### Answer
**Verdict. Keep all six arms. Fix the interpretation and report before launch. I would choose 40 streams if equivalence matters to the paper.**

## 1. Fairness

**(a) Fair.** [Wilson et al., equations 3.4–3.10](https://citeseerx.ist.psu.edu/document?doi=2a3432758e603d75500e206839df2d4218a9fb80&repid=rep1&type=pdf#page=8) require a posterior over change counts, with hazard conditional on each count. With Beta(1,19), after \(c\) changes among \(n\) opportunities, this gives \((1+c)/(20+n)\), exactly `switch.py:116–119,162–169`. The opening batch correctly contributes no opportunity. Variance inheritance is a disclosed adaptation.

**(b) Fair, with one attribution correction.** [Stimberg et al., equations 5–8 and §§4–5](https://proceedings.mlr.press/v22/stimberg12/stimberg12.pdf) draw Poisson events, then select among **all previous segments**, including the current one. `models.py:35–42` implements this correctly. Self-jumps increment both segment and hazard counts. Their experimental base distributions were Gaussian. Uniform is your adaptation (`v548_spec.md:23`).

The SW comparison holds for `popular`. Full SW also counts only franchise draws in its global urn, whereas CRP counts every segment (`switch.py:137–169`). For history ABAB with the last passage locally reused, I obtain counts (2,1) versus (2,2).

No obvious budget handicap. CRP’s initial effective label-change probability is 3.85% versus 5% for SW, owing to legitimate self-jumps. The schedule forbids adjacent repeats.

## 2. Claims and sample size

The ordered claims, equal-family pooling and veto implement the question and consult 90 (`astra_consults.md:5394–5397`, `readings.py:29–51`). Claim 3 establishes pooled noninferiority only.

**Power calculation.** Assuming normal paired log-ratios, true equality and family SDs borrowed from v5.46 POP/`mix learned` (`s46/report.md:15–20`), I integrated the Welch intervals. Approximate probabilities of passing both groups, allowing unknown dependence and ignoring vetoes and earlier gates, are

| Streams/cell | Claim 3 | Equivalence |
|---|---:|---:|
| 20 | 72–81% | 48–65% |
| 40 | 98% | 96–97% |

These are sensitivity calculations. The actual rival SD is unknown. At SD 0.046 throughout, twenty already gives over 99% for both. One development stream cannot settle this. Fix sample size before launch.

## 3. Contribution if tied

“We develop an online particle filter for nonconjugate simulator calibration that learns how strongly to borrow from previously inferred regimes when initializing a new one, and experimentally separate population borrowing from regime reuse.”

## 4. Corrections

**Must**

- `readings.py:31` supports an **estimated** gain of at least 5%. Establishing that magnitude requires upper bound ≤0.95.
- Lines 62–67 suppress equivalence whenever superiority holds. Report both independently. My synthetic example produced pooled intervals [0.996,1.002] and [0.997,1.003] despite one cell [1.044,1.056]. K3 fired while the report declared transitions immaterial.
- Failed K1/K2 tests mean insufficient evidence. Resolve K1 dropping T while K3 selects CRP+T. Never transfer POP’s claim 2 to its replacement.

**Better**

Monitor the 48-label cap. Renewal silently loses probability mass there (`models.py:27–28`). Document screened theta draws and D’s projected target (`recall_pop/streams.py:89–114,150`).

Read-only review completed in BRPC. No streams generated.

### Action
All "must" points taken; 40 streams a cell.


## 93. After v5.47 and v5.48: what next (2027-01-01, effort xhigh)

### Question
Your two experiments of consult 90 are done. Repository /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC (read only, no runs). Read figs/recall/s47/report.md, figs/recall/s48/report.md, and docs/notes/astra_consults.md, consults 89 to 92. Also docs/notes/public_simulators.md; figs/recall/ reports of v5.25 (borrowing the discrepancy) if useful.

Short summary. v5.47: one-step CRPS POP / BRPC 0.866 with returns, 0.934 with all new products, but 1.089 (BRPC better) where products are close together. v5.48: births from the population law help in all three transition models (0.77 to 0.84 without returns); reuse adds 10 % on returns; POP equals the published reusable CRP with the same births within 3 %, and that CRP takes half the processor time.

No real data yet (a public wind tunnel file waits for the owner's permission; plant data delayed). Answer, ranked:
1. Did any statement in the two headline paragraphs go beyond the evidence?
2. The next ONE study that adds most to the paper, and why: (a) POP with a discrepancy shared across regimes, aimed at the loss where products are close, and its risk for theta (confounding); (b) a second public simulator of another field (wind farm wakes); (c) where the gain of the population law ends: spread of products, number of earlier regimes, dimension of theta, as a map; (d) something else. Cells, arms, claim, kill rule, at most 4 h on six cores.
3. Should the paper's method use the published CRP transitions (simpler, half the time, no claim lost), with the population births as the one new part? Which checks would that change need?
4. Does your venue verdict change?
At most 600 words.

### Answer
## 1. Do the headlines overreach?

**Both studies pass their prespecified tests. I would change three statements, in order of importance.**

1. **v5.47.** “Where products return” is too broad. Enear also has returns and POP loses by 8.9% [6.9%, 11.0%]. Say “on the two standard queue return schedules.” The result concerns one-step marginal response CRPS. It establishes neither joint predictive accuracy nor recovery of physical θ.
2. **v5.48.** “The choice among reusable transition models does not matter” is defensible for pooled θ RMSE on these schedules. Individual equivalence is unproved (Ac0 upper bound 1.034). The schedules also give SW little opportunity to exploit transition order.
3. **Attribution.** The 13.4% forecast improvement over BRPC on returns is largely already present in SW. POP improves upon SW by 0.4% there and 4.3% without returns. Conversely, the v5.48 population effect is substantial, but that experiment does not isolate the value of *learning the share*.

The estimated 10.4% reuse gain is sound, and even a 5% gain is established.

## 2. Next study — (c), then (b), then (a)

**I would fund the map, with a stronger control than v5.46.** The remaining scientific question is whether learning the relationship between products helps when their individual marginal distribution already matches the baseline prior.

**Design.** No returns. Fifteen regimes, eight batches of four rows. Generate each coordinate independently across dimensions by

\[
\theta_k=3\Phi(\sqrt{\rho}\,Z+\sqrt{1-\rho}\,\epsilon_k),
\]

with independent standard normals and \(Z\) shared across products. Every product is marginally uniform on the entire box. Vary \(\rho=0,.5,.85,.97\).

- **Cells.** AddSin at dimensions 3 and 5, queue D at dimension 3. For AddSin use a centered interaction discrepancy orthogonal to additive functions, avoiding identification screening. For D generate physical products and report realized projected spreads.
- **Arms.** CRP with uniform births, fixed-half population births, learned population births. Twenty-four fresh paired streams per cell, two runs each.
- **Scores.** Projected θ RMSE overall and after 1–3, 4–7 and 8–14 previous regimes. Report inferred label counts, false mergers, learned share and physical queue RMSE.
- **Kill.** Require pooled upper 95% bounds below 0.95 at .97 and below 1.03 at zero, plus a significant paired interaction between these extremes. Otherwise withdraw the corresponding benefit or robustness claim. Intermediate cells describe the boundary.

Budget about 10 processor-hours at 20 seconds per fit, leaving substantial overhead within 24.

Wakes add external credibility. Shared discrepancy addresses a secondary weakness. v5.25’s exploratory gains concerned remembered discrepancies on revisits. Sharing across different products introduces a further confounding problem for θ.

## 3. Adopt CRP + T?

**Yes, provisionally.** It consumes approximately 53% of POP’s processor time. Its own ratios against change-point + T are already encouraging, 0.898 [0.883, 0.914] and 1.003 [0.996, 1.011].

Before switching:

- Confirm those two comparisons prospectively under K2.
- Repeat v5.47’s forecast gates, including Enear, and v5.46’s spread and two-cluster safeguards.
- Check structured, predictable returns where SW’s transition memory could matter.
- Verify self-jump accounting, predictive probabilities and the exact-filter proposition under CRP.

Credit Stimberg et al. explicitly. Claim the online calibration construction, population borrowing and empirical separation of its effects. Retain SW as an ablation.

## 4. Venue

**UAI moves from weak reject to borderline.** Both requested experiments succeeded. AISTATS remains a weak reject on methodological novelty. Technometrics remains my first choice. Wind-tunnel hatch recovery would strengthen practical credibility. Genuine new-but-related plant products would address the paper’s most distinctive remaining uncertainty.

### Action
v5.49 = the map of the gain over the similarity of products and the dimension, with CRP transitions. The switch of the method to CRP + T waits for the owner and for the checks named above.


## 94. Review of v5.49, the map, before the run (2027-01-01, effort xhigh)

### Question
Review of a study before it runs (read only; small computations in memory allowed; no study streams: the seed ranges in the specification are forbidden, 52900-52949 allowed). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Specification docs/notes/v549_spec.md, code tools/recall_map/. It is your map of consult 93 (end of docs/notes/astra_consults.md): gain of population births over the similarity rho of products, dimensions 3 and 5 and the queue. Development report (not evidence): /private/tmp/claude-501/s/202570774666/scratchpad/v549/dev/report.md. There the gain was largest at rho .85, not .97; at .97 plain CRP gives most new products an old label. This is the only review round.

Answer each with evidence (file and line, or computation):
1. Are the thetas, the simulators, the orthogonal discrepancy and the projections right, and is every product uniform on the box at every rho? Is theta in dimension 5 identified well enough for the comparison to mean something?
2. Do claims at the extremes and their kill rules still ask the right question, given the development numbers? What exactly may be said if the gain peaks in between, and can the study tell the two explanations apart (borrowing by merging labels against borrowing by the law)?
3. Is 24 streams enough; the run takes only about 1.5 h of the allowed 4 h: what is the best use of the rest, if any?
4. Anything that would make the result wrong. Separate "must" from "better".
At most 500 words.

### Answer
**Verdict: run it, with two changes to the interpretation and one additional control.** I used BRPC for read-only computations on development seeds 52900–52903 only. All development numbers below are diagnostics, not evidence.

### 1. Generation and identification

- **Correct.** Each latent coordinate is standard normal, independently across coordinates. Applying \(3\Phi\) gives the uniform box marginal at every ρ, without screening. Pairing across ρ is correct (`streams.py:100–129`). I reproduced all 720 development product draws.
- AddSin is genuinely additive, including its θ-dependent intercept (`calib/recall/dim_screen.py:215–247`). Every interaction has zero conditional mean given any single input (`streams.py:77–97`). Consequently the population projection is exactly θ, uniquely, since equality of the sine functions on an interval identifies their frequencies. The 0.10 mean square and 0.55 constant share hold **in expectation**.
- **Five dimensions are adequate but difficult.** My independent 64-start least-squares check on 60 development regimes gave RMSE 0.251 after 32 rows, versus 0.835 predicting the box centre. Nine regimes missed by over 0.5 in some coordinate. This supports the comparison and warrants reporting ambiguity.
- D correctly uses event simulation and a bounded numerical projection using 16 rates × 100 runs (`recall_queue/simulator.py:107–135`). All 240 saved projections matched. **Only physical D products are uniform.** At zero, three of 60 projections hit a boundary.

### 2. Claims and kill rules

**Must.** Retain all three endpoint tests and thresholds (`v549_spec.md:49–62`). Restrict K1 to .97, K2 to pooled noninferiority, and K3 to the endpoint interaction. Failure establishes no absence. Report the matched-prior AddSin result separately because D's projected marginal differs. At zero the θ draws are independent, although discrepancy remains shared.

Under the current plan say “the largest estimated gain among four tested similarities occurred at .85.” No established optimum, monotonicity or causal explanation follows. If stronger language matters, prespecify paired .85 contrasts against all three alternatives now. My development .85/.97 contrast is 0.928 [0.821, 1.050].

**Mechanism remains unresolved.** Merger counts use one final history (`recall_pop/arms.py:71–85`). At true .97 boundaries, plain CRP's mean posterior probability of *no change* was 87% and 91% in dimensions 3 and 5. Missed changes alone can pool products.

### 3. Budget — better

Twenty-four is defensible. Projecting development log variances through `recall_pop/readings.py:41–60` gives approximate 95% half-widths of 3.3%, 0.7% and 3.1% for claims 1–3. Four pilot streams estimate variance poorly.

I would use **32 streams and add change-point ±T and forced-true-boundary fresh-label ±T at .85 and .97**. Compare paired changes in T's advantage across these controls. They separate explicit reuse from missed boundaries and isolate borrowing with correct segmentation. Estimated total about 3.2 hours at development costs.

### 4. Remaining checks

No fatal scoring or pairing bug found. Preserve the cell-harm veto and report individual harms prominently. Commit the specification, code and ignored launcher before launch (`run_v543.py:133–143`).

### Action
All points taken: 32 streams, controls with change points and with true boundaries, a fixed reading for the largest gain.


## 95. Review of v5.50, the published transitions in place of ours, before the run (2027-01-01, effort xhigh)

### Question
Review of a study before it runs (read only; small computations allowed, cores are busy until 09:00; no study streams: seeds 55000-55399 forbidden, 55900-55949 allowed). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Specification docs/notes/v550_spec.md, code tools/recall_final/. It carries out your checks of consult 93, part 3: may the method take the published CRP transitions (CRP + T) in place of SW's (POP)? Development report (not evidence): /private/tmp/claude-501/s/202570774666/scratchpad/v550/dev2/report.md. There CRP + T ties POP in nine of ten groups but is about 11 % worse where products return in a fixed order over 30 regimes, so the kill rule will probably fire there.

Answer each with evidence:
1. Is the comparison fair and correct (arms, forecasts, BRPC with v5.47's configurations, the fixed-order cells, pairing)? Is the proposition's half page for the CRP right, the jump to the same label included?
2. Given what development shows, is the study asked the right way? Should an arm be added in the 30-regime cells that separates SW's memory of passages from leaving the present label out (v5.42's `popular` with T), and a cell where the order is random with the same products and rounds as the fixed one? What may then be dropped to stay within 4 h?
3. What should the paper's method be if the loss in the fixed order is confirmed: POP always, or CRP + T with passages as an option? One recommendation.
4. Anything that would make the result wrong. "Must" apart from "better".
At most 500 words.

### Answer
**Verdict. Keep the replacement test, but add both controls before launch. If the fixed-order loss is confirmed, retain POP as the paper’s method.**

## 1. Fairness and proposition

The comparison is fair. `recall_rivals/models.py:32–67` gives both arms the same filter, particle budget, hazard prior, likelihood and learned births. The forecast uses pre-update probabilities, including both ways of retaining the current label (`recall_forecast/filters.py:90–104`). CRPS scores marginal responses, excluding the opening batch.

I independently recomputed RMSE, CRPS and all 28 pooled intervals from the 50 development records. All matched. All seven BRPC configurations and forecast forms matched `s47/pick.json`. The fixed orders and repeated θ values checked out. Pairing correctly averages shared-seed cells within families before combining independent families with Welch intervals.

**The proposition is sound with qualifications.** [Stimberg et al., equation 8](https://proceedings.mlr.press/v22/stimberg12/stimberg12.pdf) includes every previous segment. Self-jumps increment \(c,m_j\), without another birth (`switch.py:162–169`). The hazard formula uses zero-based batch indexing. At 48 labels the code renormalizes over existing labels.

The all-uniform contribution \(1/(B+1)\ge1/K\) gives the stated Jensen bound. Qualify label independence by conditioning on the share or origins and fixing the past-dependent birth laws. Integrating out the shared weight couples labels.

## 2. Better design

**Yes to both additions.** Development’s r30 ratio is 1.113 [0.910, 1.362], with all six paired ratios above one. That motivates a mechanism test.

- Replace r15 with randomized r30 in A, B and D. Keep the same five products, first round, inputs and noise. Independently permute subsequent rounds, rejecting adjacent repeats across boundaries.
- Run `CRP + T`, `popular + T` and POP in both orders. The first contrast isolates self-exclusion. The second measures passage reinforcement together with its changed franchise counts (`switch.py:137–169`).
- Prespecify the paired fixed-minus-random difference in log RMSE ratios, especially `popular + T` / POP. Require its lower confidence bound above zero to claim order dependence.

Keep 16 streams and two repetitions in c0/c10. Use one repetition elsewhere. Development timings imply approximately **3.2 hours on six workers**, including levels, assuming `popular` costs as much as POP. Allow for launch overhead.

## 3. Paper method

**POP throughout.** It already matches CRP on v5.48’s random schedules and would protect against predictable returns without requiring advance knowledge of the schedule. Present CRP + T as the cheaper ablation.

## 4. Must correct

- v5.47’s all-new forecast safeguard compared against SW. Restore that arm in Dnew/Enew or withdraw any claim of repeating that gate. Restrict BRPC superiority to the standard queue schedules. Enear also has returns.
- Keep the bound explicitly theoretical. Development `Au10_55901`, repetition zero, violates its particle analogue by **6.10 nats**.

Read-only review in BRPC. No streams generated.

### Action
All points taken: a random order beside the fixed one, a third arm that separates the memory of passages, SW in the new-product forecast cells.


## 96. Review of v5.51, the forecast supplement, before the run (2027-01-01, effort xhigh)

### Question
Review of a small study before it runs (read only; small computations allowed; study seeds 56000-56399 forbidden, 56900-56949 allowed). Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Specification docs/notes/v551_spec.md, code tools/recall_supplement/. Background: in v5.47 (figs/recall/s47/report.md) BRPC forecast 9 % better than POP where products are close together. A diagnosis on development streams showed that this lead comes from BRPC's discrepancy. The supplement adds the ridge mean of past residuals to POP's forecast; theta and the filter stay untouched.

Answer each with evidence:
1. Is the supplement computed from the past only and correctly (residuals, features, penalty by marginal likelihood, variance kept)? Is it a fair, simple form, and is its standing beside BRPC described honestly?
2. Are the harm cells (products that share no simulator error) a real test, and are claims, limits and kill rule right? Is 20 streams enough for claim 1 (upper end of CRPS ratio to BRPC at most 1.03 in Enear); the run takes about 1.5 h, up to 3 h is allowed: 40 streams in Enear?
3. Anything that would make the result wrong. "Must" apart from "better".
At most 400 words.

### Answer
**Verdict — run it, with 40 streams in Enear and 20 elsewhere.** I found no leakage or scoring error affecting the three primary claims.

### 1. Supplement and fairness

**Correct.** `supplement.py:21–47` implements the specified 12/17 features, four-batch wait, and marginal likelihood including the zero model. I independently reproduced the selected penalties using the multivariate Student-t density and the coefficients by direct ridge solves.

`arms.py:31–47` uses each batch’s filtered posterior mean, fits only preceding residuals, and shifts every component while preserving weights, variances and scoring randomness. On development seed 56940, perturbing responses from batch 8 onward left forecasts through batch 8 identical in both harm cells. POP’s theta, evidence and original scores matched v5.47 exactly.

This is a fair, simple, forecast-only discrepancy correction. The novelty and theta disclaimers are appropriate. BRPC retains its independently selected configuration, although Enear’s winning hazard and motion were at unexplored grid boundaries (`s47/report.md`). Claim 1 establishes noninferiority against that configuration only.

### 2. Harm and power

Both harm cells are meaningful. On 56940, cross-product error similarity dropped from 0.703 to −0.086 in Eown, and was −0.053 in Bown. Returning products still permit learning their realized average error. Neither cell tests systematically opposing errors or continual replacement.

The paired log intervals, equal-family means, individual-cell safeguard and kill rule match the specification (`readings.py:25–60`). The separate-claim interpretation is appropriate. The harm headline counts only intervals wholly above one.

Using the five-stream development interval, estimated log-ratio SD is 0.050. Noncentral-t power for claim 1 is approximately:

| True ratio | 20 streams | 40 streams |
|---|---:|---:|
| 0.988 | 94% | >99% |
| 1.000 | 71% | 95% |
| 1.010 | 38% | 68% |

**Better:** Freeze 40 now. The pilot SD is uncertain, and the extra Enear jobs should comfortably fit three hours.

### 3. Must fix or qualify

- **Eown oracle:** `streams.py:147–155` retains Eret’s `told` variance despite replacing its discrepancy. Recompute or label it approximate. The subtraction itself uses an interpolated Monte Carlo estimate, so zero shared error is approximate.
- Describe 0.04 as the queue’s assumed variance floor, not known physical noise.
- Commit the currently untracked specification and package, including the ignored launcher, before launch.

Read-only checks used BRPC with plotting disabled. No study streams were accessed.

### Action
All points taken; 40 streams in Enear.

## Consultation 97 (2027-01-01): review of the recall theory (docs/notes/recall_theory.md)

Question:

Review, as a careful theory referee, the draft theory section docs/notes/recall_theory.md in this repository (read it in full; read calib/recall code only where a claim is about "the code"). Context: the paper's one method is entrance recall for online Bayesian calibration: after a change, compare the fitted response curve over a window of batches with archived batches ("entrances", any batch of an old segment with a full window), weight them by a softmax, borrow their smoothed theta posterior (and discrepancy) as prior with a small flat part, then go on with the usual updates. The theory should explain when borrowing lowers the calibration error, when it does not, and when it harms. No new mechanism is wanted.
1. Check every theorem and lemma: is the statement correct under the stated assumptions, is the proof complete, is a condition missing (uniqueness of the projection, boundary of the box, curvature, batches of unequal information)? Give the exact line and the repair.
2. Which statements are standard, which would a referee accept as a contribution, and is the chain "response similarity => parameter similarity => lower calibration error" now closed? What is the weakest link?
3. Which one or two statements should be the theorems of the paper, in one sentence each?
4. Which predictions should be tested on the coming study's records, and which would be unfair tests?
Be concrete and short, errors first. Do not change files.

Answer:

**Referee verdict — major revision of the theory, no change to the method.** The draft has a useful explanation of borrowing, but two mathematical errors and a gap between the idealized estimator and entrance recall itself.

## 1. Errors and repairs

| Lines | Finding and repair |
|---|---|
| **38–44, Lemma 2** | **The curvature cancellation is false in general.** Theorem 1 uses uniform \(B,\lambda\), whereas the variance uses pointwise \(B_r,\lambda_r\). Multiply the RHS of line 40 by \(B\lambda_r/(\lambda B_r)\), or claim cancellation only to first order. The sandwich variance is asymptotic and requires independent rows, a consistent interior solution, finite score variance and positive curvature. |
| **113–120, Theorem 6** | **The finite-box formula is incorrect.** For local estimate \(X\), the flat evidence is \(wZ/R\), where \(Z=\Pr\{N(X,v_j)\in\mathrm{box}\}\), and its posterior mean is the truncated-normal mean. Replace \(\Lambda_j\) by \(\Lambda_j-\log Z\) and account for the mean shift. The proof of (b) is otherwise sound in the untruncated approximation. A wide box alone cannot justify “every outcome.” |
| **16, 48–50, 74–80, Theorems 3–4** | A normal sampling distribution does not imply a Gaussian likelihood with matching precision. Explicitly assume that likelihood, an unbiased checkpoint centre, independence and a fixed, preselected checkpoint. State **expected squared error**, averaged over both visits. The algebra is correct under these additions. |
| **78, 88–90** | Part (iii) inherits Lemma 2's error. A valid sufficient condition is \(\|\zeta_a-\zeta_t\|<(\lambda/B)\kappa\sqrt{v_1}\). Equality guarantees only non-increase. The table itself spans 0.42–1.03, so 0.5–0.8 is illustrative. |
| **94–108, Theorem 5** | Correct moments for independent, fixed pairs with common covariance. Complete the proof using \(\operatorname{Var}\|d+Z\|^2=2\operatorname{tr}\Sigma^2+4d^\top\Sigma d\). The floor is an expectation. Retention requires a quantile. The increase \(B^2\Delta^2\) requires extra assumptions about fitted-curve bias and linearity. Neither the harmful band nor its width follows from these moments. |
| **14–15, 24–35, Theorem 1** | Correct proof for stationary points. Specify a unique projection or consistently chosen isolated branch for each regime. At box boundaries the stability inequality survives by constrained optimality inequalities, but the quadratic remainder need not. Line 35's automatic missed return is unjustified. |

A concrete counterexample to Lemma 2 is \(f(\theta)=\theta^2\) on a positive box, with exact responses 9 and 4 and parameters 3 and 2. A3 holds between them. At the first regime line 40 requires \(6\le5\), after cancelling \(\sqrt N/\sigma\).

**Unequal information, lines 53–64 and 172.** Let \(v_j\) be the actual cumulative local variance and \(a_j=v_j/(v_j+v_a)\). The corrected excess MSE is

\[
R_{\rm borrow}-R_{\rm local}
=a_j^2(\Delta^2-v_j-v_a).
\]

Sum this expression over the horizon, conditioning on design where the calibration assumptions hold. I recomputed both numerical tables and they agree with the equal-information formulas. The drift formulas on line 54 require steady-state linear Gaussian filtering and interior two-sided smoothing.

**Lines 135–140.** Keep the summed cost and basin duration as heuristics. The latter assumes fixed Gaussian working variance and simple competing hypotheses. Small curvature alone implies neither a narrow basin nor nearby alternative minima.

## 2. Is the chain closed?

**No. The weakest link is selection on the same noisy rows used for calibration.** Even independently generated checkpoint and local errors become dependent after admission. Theorem 5 describes marginal distances, while Theorem 4 needs the joint errors after selection. Moreover, fitted mean curves need not equal true responses.

A5, line 17, also idealizes the implementation. The [driver](calib/recall/driver.py#L1165) repeats selection and [truncates the candidate set](calib/recall/driver.py#L429). The [particle estimator](calib/recall/theta_fuse_pf.py#L6) uses batch-dependent likelihood scales and state transitions. Label the Gaussian analysis a benchmark.

Theorem 1, the sandwich variance, conjugacy, shrinkage and quadratic-form moments are standard. See [Tuo and Wu, §4](https://arxiv.org/pdf/1507.07280) and [Viele et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC3951812/). The segment threshold is a useful corollary. A repaired mixture bound and the quantitative connection between retrieval resolution and borrowing risk are the strongest contribution candidates. Avoid priority claims.

## 3. The two paper theorems

1. **Benefit and harm.** Within one identified basin, calibrated Gaussian borrowing lowers cumulative calibration MSE exactly when the squared parameter mismatch is below the information-weighted threshold above, with a sufficient condition in true response distance.
2. **Protection against erroneous recall.** Under a common likelihood and fixed flat weight, any selected entrance mixture shifts the posterior mean from the flat posterior by at most the largest corresponding single-entrance shift, because its posterior mean is an evidence-weighted average of those single-entrance posterior means.

The second statement accommodates data-dependent mixture weights and a proper box without changing the method.

## 4. What v5.52 can fairly test

**Test** paired theta-MSE gains at early versus later exact returns, deterioration on near returns, harm on look-alikes, and differences between 4 and 20 rows. Separate given from detected changes. Use `Flat, delta` to isolate theta borrowing and `Flat` for the broader comparison.

**Unfair as theorem refutations** are the exact numerical ratios, universal crossover or worst-loss distance, monotonicity with raw segment length, dynamic-regime performance, and POP-relative MAE.

There is also a records limitation. The [saved match diagnostics](tools/recall_matched/scores.py#L47) aggregate only the last search. They cannot establish early entrance-specific distances or the distance floor by window length. The [study arms](tools/recall_matched/entrance.py#L32) also lack smoothing-off, `top1` and alternative flat-weight comparisons. Remove those proposed refutations from lines 146–151.

No files changed.

Taken: all repairs go into the note; the records of v5.52 keep the distances of every search.

## Consultation 98 (2027-01-01): review of v5.52 before the run

Question:

Review, before the run, study v5.52 in this repository: docs/notes/v552_criteria.md (the owner's limits, fixed, not to be changed), docs/notes/v552_spec.md, tools/recall_matched/ (all files), figs/recall/logs/s52_v552_run.sh; calib/recall where the entrance arms come from; tools/recall_pop for POP. Development report: /private/tmp/claude-501/s/202570774666/scratchpad/v552/dev1/report.md. Question of the study: does the paper's proposed method, entrance recall, beat POP (a strong baseline) in theta MAE in the first two batches after a return, in dynamic and static regimes? Development says no (R about 1.3 in both classes), while entrance beats BRPC.
1. Errors in code that change a number: truth, scenes, seeds, which batches are EARLY, pairing, the verdict, the detector's restarts, leakage of the truth into a non-oracle arm, given against detected.
2. Fairness in BOTH directions: is entrance recall run in its faithful, best documented form (smoothing, window, softmax, mixed form, discrepancy), or handicapped by a choice here; is POP given an advantage (it learns its variance, finds changes by itself, uses changes the other arms cannot)? How much of the gap is the detector, the estimator, the retrieval, and can the records separate them as planned? 12 streams carry the told changes: enough?
3. Is the specification's meaning of "fails" and the primary combination a fair reading of the criteria?
4. Sizes: 60 streams, 552 jobs, about 4 h on six workers.
No new methods and no change of limits. Errors first with file and line, then what should change before the run, then what may wait. Short. Change no file.

Answer:

## Errors first

1. **POP without memory breaks down on moving regimes.** `tools/recall_rivals/models.py:26–29`, `tools/recall_matched/filters.py:35–45`. At 48 labels, histories cannot change again. All four full dynamic 20-row development runs reach this cap. In 78 of 192 EARLY batches the control was effectively stuck. Its MAE there was 0.235 versus 0.049 elsewhere. Renormalizing forecasts does not repair theta. This compromises the explanatory decomposition, though the primary POP comparison survives.
2. **Different particle draws from tuning.** `tools/recall_matched/arms.py:20–28`, `calib/recall/driver.py:759–762`, development `tune2.py:5`. Tuning puts hard first, the study mixed first. They share the first learner's random stream. I reproduced the difference and recovered the tuning estimates exactly by reversing the order.
3. **Extra restarts.** `entrance.py:73,84`, `report.py:47`. Seven development records count a restart on the extra, unscored batch. Filter to `t < batches`.
4. **Unequal advance information for `given` forecasts.** `calib/recall/driver.py:812–835`, `tools/recall_forecast/filters.py:90–104`. POP knows the change before forecasting, Entrance restarts afterward. Theta scoring is aligned.

I independently reproduced the primary development results, **1.321 [1.114, 1.567] dynamic and 1.278 [1.055, 1.549] static**. EARLY, pairing, seeds, class intervals and verdict check out. Masking truth in a development replay changed only Oracle.

## Before the run

- Fix the control's capacity problem, restore tuning order and remove extra restarts. Commit the currently untracked study files and ignored launcher, otherwise the launch guard refuses them.
- Keep Entrance's chosen setting. It genuinely won tuning (0.072799). Smoothing, W0, softmax, mixed form and borrowed discrepancy are faithful. Its fused likelihood also adapts variance (`theta_fuse_pf.py:223`). POP's learned variance and independent changes are legitimate advantages in an end-to-end comparison.
- Report retrieval during EARLY. `scores.py:70` currently takes the last search. Only 181 of 1,630 dynamic return summaries fall inside EARLY. Development dynamic R is **1.42 on batch one, 0.99 on batch two**.
- Compare detected and given on identical seeds. Twelve are adequate for exploration only. Given also prevents POP from subdividing moving regimes. The product is descriptive, not a causal separation. Oracle/POP remains about 1.20 in both classes, so retrieval alone looks insufficient.

## Decision and size

The specification's failure rule and equal-weight, detected primary combination are fair readings of the fixed criteria. Preserve both. Explicitly flag conflicting cells beside the verdict.

**60 seeds, 552 jobs, 24.3 worker-hours** check out. Allow slightly over four hours on six workers. Expected primary precision is roughly ±5–6%.

## May wait

Finer projection checks for `alike`, zero-mass forecast warnings, and deeper mechanism analysis.

Read-only review using BRPC, with plotting disabled for selected checks. No files changed or study streams run.

Taken: all four errors corrected before the run; setting, limits and verdict unchanged.

## Consultation 99 (2027-01-01): review before the run

Question:

Review study v5.53 (real wind tunnel data) before its freeze: docs/notes/v553_spec.md, docs/notes/wind_tunnel_split.md, tools/recall_tunnel/ (all), figs/recall/logs/s53_v553_run.sh. Train report: /private/tmp/claude-501/s/202570774666/scratchpad/v553b/train_report.md. ABSOLUTE RULE: never open, list the contents of, unpack or stream any test file of ../wind_tunnel/raw/wt_walks_v1.zip; only ../wind_tunnel/train may be read. The proposed method, entrance recall (v5.52's code and frozen setting, simulator rebound by an adapter), is compared with tuned BRPC and POP.
1. Any leak of test into choices, or a hole by which the test could be opened early or twice by accident? Anything computed on test rows that should come from train (zero, units, truth map)?
2. Errors that change a number: response, simulator, lag, truth r per segment, EARLY, pairing, change information, BRPC tuning, interval by segments, verdict words.
3. Is the comparison fair to both sides, and are the claims stated beforehand modest enough for one device and about 30 returns? Is "HOLDS" from three to ten jump returns too easy?
4. What must change before the freeze, what may wait. No new methods, v5.52's limits stay.
Errors first with file and line. Short. Change no file; at most one process, a study is running.

Answer:

**Do not freeze yet.** I found no test-to-tuning leak, but there are four issues worth fixing first.

### Must fix before freeze

1. **False returns at recording joins.** `streams.py:88–102,125–143`. I verified that both train square recordings start and finish their scored portions at 45°. Concatenation counts 45°→45° as a true change and return. POP given must leave its current label. This affects EARLY, detection and BRPC tuning. Define the recording-boundary policy and regenerate affected train results.

2. **The gate protects extraction, but allows duplicate experiments.** `gate.py:86–123`, `run_v553.py:74–84,105–118`, `s53_v553_run.sh:25–36`. Concurrent launches can run the same jobs. After opening, direct jobs can use development seeds, overwrite completed records, or generate a partial report. Require exclusive job ownership, exact study seeds, verified freeze and complete records before reporting. Freeze should also verify that choices came from the intended three draws.

3. **BRPC tuning objective differs from scoring.** `run_v553.py:54–71`, `recall_switch/wide.py:51–59`, `recall_several/readings.py:94–106`. Selection uses geometric mean across draws, reporting uses arithmetic mean. Align them or explicitly preregister the difference. Report numerical breakdowns, currently silently scored using carried-forward estimates.

4. **Invalid pairs can disappear silently.** `scores.py:57–61`, `report.py:51–62`. Equal remaining counts do not guarantee identical segment identities. Validate complete, finite, aligned records before issuing a verdict.

### Interpretation and fairness

- `streams.py:78–91` — recording-specific zero is legitimate prospective calibration. Enforce that scored stretches begin after its window. I independently reproduced the train projections and walk map. Pressure sign, causal lag, units, adapter and EARLY indexing look correct.
- `v553_spec.md:25–32` — \(r\) is an airflow ratio, inversely related to resistance. The simulator also omits A1’s minimum-load floor. Describe this simplification explicitly. [Published models](https://arxiv.org/html/2404.11341v1).
- `arms.py:46–55` — given BRPC can still restart internally. POP knows changes before forecasting, Entrance afterward. Restore v5.52’s qualification about forecast fairness.
- `scores.py:15,65–73` — **HOLDS is too easy to overinterpret.** Three jumps correctly produce NO READING. Four already permit a verdict. Ten returns from one run still give that run half the static weight. The projected 91% HOLDS rate is not credible power evidence.

Keep the 1.05 limit. Restrict HOLDS to the prespecified aggregate on these recordings, show both scenes prominently, and avoid attributing success to borrowing. The detected comparison is otherwise reasonable. Additional sensitivity analyses can wait.

No files changed. Train-only checks used BRPC, one process at a time. The archive and test files were untouched.

Taken: the points were fixed before the run; limits unchanged.

## Consultation 100 (2027-01-01): review before the run

Question:

Review, before its run, the small exploratory study v5.54: docs/notes/v554_spec.md, tools/recall_plantold/ (all), figs/recall/logs/s54_v554_run.sh, and calib/recall/dim_screen.py, dim_real.py, dim_borrow.py where the arms come from. Trial report: /private/tmp/claude-501/s/202570774666/scratchpad/v554/trial2/report.md. It runs the theta part of entrance recall, BRPC, Flat, Pooled, Oracle and POP on OLD PlantSim rows that were used for development, for the owner's report; it is not confirmation and v5.52 alone decides between entrance and POP. Questions: (1) errors that change a number (levels, minutes, EARLY, detected restarts, scaling, POP's table of the emulator, leakage of truth or later batches); (2) is BRPC treated fairly, in particular the very large gap under detected changes (B-E restarting one batch late); should the same restart floor or another scoring be shown beside it; (3) are the claims and labels honest (theta part only, not v5.52's whole method). Must fix before the run, then may wait. Short, file and line. No new methods. Change no file; never touch seeds 1090-1092 or split ids 500-529; at most one process.

Answer:

**Fix before running.** I found two definite numerical issues and one material fairness issue.

1. **BRPC restart semantics** — `arms.py:104–106`, `calib/restart_bocpd_hybrid_260319_gpytorch.py:294–307`. Recall resets theta even when B-E reports `delta_only` and retains its theta particles. Save restart modes and use `full` for shared theta restarts. I reproduced both trial B-E traces exactly. This materially affects the interpretation.

2. **POP restart counts** — `arms.py:113`, `tools/recall_pop/pop.py:178`. Initialization counts as a change. Exclude `t == 0`. Trial replay counts should be 25.5 and 26.0, respectively, instead of 26.5 and 27.0.

3. **Oracle definition** — `arms.py:63–66`, `calib/recall/oracle.py:87,112–125`. v5.54 uses absolute distance and nearest-first sampling order. v5.52 uses squared distance and restores response order. The distance alone changed four detected trial selections. Align them or explicitly document the difference.

**BRPC fairness**

Trial detected EARLY MAE, minutes, grouped by B-E's first alarm across 36 returns:

| Alarm | Returns | B-E | Flat | Entrance |
|---|---:|---:|---:|---:|
| Immediate full | 19 | 0.730 | 0.734 | 0.621 |
| One batch late | 11 | 5.503 | 0.632 | 0.613 |
| Immediate delta-only | 2 | 18.404 | 1.058 | 0.912 |
| Neither batch | 4 | 1.747 | 0.422 | 0.421 |

Keep BRPC unchanged. Show this breakdown alongside unconditional EARLY and `given`. The 2% uniform particle transition is a genuine estimator difference. Entrance/Flat remains the history comparison.

**May wait until reporting**

- `report.py:49–52,60`, `v554_spec.md:27,33,44–45` — Label Entrance **theta-only adaptation**, explain the different mixture, and distinguish fixed BRPC noise from recall's noise floor. Delete “history can only mislead.” Detected restarts can create same-level history even on the paper stream.
- `report.py:64` — RMSE FIRST and LATE promised by the spec are omitted.
- `arms.py:63–66` — Pooled uses distance ordering and gating, unlike v5.52's distance-free Pooled.

**Checked clean:** levels, minutes, EARLY masks, scaling, POP interpolation, and no apparent non-Oracle truth or future-batch leakage. POP's maximum midpoint interpolation error across all rows was 0.0046 noise SD.

Read-only review in BRPC, one process at a time. No study jobs launched or reserved seeds/splits touched.

Taken: the points were fixed before the run; limits unchanged.

## Consultation 101 (2027-01-02): review of v5.55 before the run

Question:

Review one study before its run. Read only; change nothing. Repository: /Users/haitongqin/Projects/Online_Bayesian_Experiment/BRPC.
Study v5.55 asks why the Entrance recall method loses to the baseline POP (v5.52, figs/recall/s52/report.md), by ablations of the two existing methods, and where the order flips over rows per batch and drift. Spec docs/notes/v555_spec.md, code tools/recall_why/, launcher figs/recall/logs/s55_v555_run.sh. It imports tools/recall_matched and older packages, which are finished. A tuned BRPC (16384 particles) is being chosen on trial seeds by running processes; brpc_choice.json may be missing or provisional. No ablation is a candidate method.
Find defects that could change a conclusion: a switch that changes something other than its cause; readings that do not test what they say; truth leaking into an arm that is not labelled so; unfair comparison of Entrance, POP and the tuned BRPC; seeds, pairing, scores, intervals, or words (supported, refuted) that do not follow from the numbers; 12 streams a cell being too few for a stated word; launcher failures. Do not propose new methods, new arms beyond what is needed to repair a reading, or more safeguards. For every issue: file and line, a concrete case in which it gives a wrong reading, and the smallest repair. Rank them. Say also what you checked and found right. Be brief. Do not run anything longer than a minute; other jobs use the machine.

Answer:

**Do not launch yet.** I found one reproducible run blocker and several defects that could change the diagnosis. Ranked by impact below. File names without directories refer to `tools/recall_why/`.

| Rank | Finding and concrete consequence | Smallest repair |
|---|---|---|
| **1 — Blocker** | `streams.py:26,44`, `tools/recall_matched/streams.py:92–107`, launcher `:25–27`. Seed **60008** accepts only five large-drift regimes in 100,000 attempts. All five row counts fail deterministically, preventing the report. | In v5.55’s large-drift maker, discard the incomplete set and continue the same generator. Six were accepted in the next 993 draws. |
| **2 — High** | `filters.py:32,63–72`. H1b discards the population birth prior and samples variance parameters using weights informed by discarded visits. In a controlled check, identical retained batches produced theta means **2.52 versus 2.04** solely from different earlier posterior weights. | Preserve the original birth prior and variance distribution, apply only the retained visit’s likelihood, and trim before fitting `known()`. |
| **3 — High** | `docs/notes/v555_spec.md:31–33`, `calib/restart_bocpd_hybrid_260319_gpytorch.py:326–380`. Both restart routes assimilate the triggering batch. The external route also replaces BOCPD’s expert mixture with one expert and changes particle seeds (`theta_fuse_pf.py:385–398`). Identical restart times on trial 60940 produced different stored errors. | Correct the explanation, match particle seeds across routes, and describe H3w as the controller-route effect. |
| **4 — High** | `report.py:23,100,130–135`. The variance × restart interaction uses `own` where H3 uses `route`. An effect entirely due to changing controller can therefore appear as detector synergy. | Add only the missing `v\|route` comparison and use `route` as both interaction references. |
| **5 — High** | `report.py:69–81`, spec `:43–58`. A ratio of 1.10 [0.92, 1.32] becomes SMALL. Two such readings yield REFUTED. Conversely, 0.94 [0.92, 0.96] demonstrates a benefit despite permitting “would not help.” | Require the specified upper bound for SMALL. Restrict REFUTED to excluding a 10% improvement. An open LAST result cannot establish compensation. |
| **6 — High** | `entrance.py:97–105`. H1a replaces an entire posterior with a point mass. Even a perfectly centred posterior changes, potentially hurting adaptation to a shifted return. | Interpret this as the effect of an exact, zero-uncertainty loan. Remove the inference that failure locates the loss downstream. |
| **7 — Medium** | `filters.py:82–93`. POP’s supposedly fixed variance remains an updated inverse-gamma law. Identical current residuals can receive different likelihoods after different earlier residuals. | Use the exact fixed-variance log likelihood throughout the ruled loop. |
| **8 — Medium** | `report.py:39–41,145–147`. POP’s reported stored-label error is its mixture estimate and omits the final segment. Two equally weighted labels straddling truth can score zero while both are inaccurate. | Measure the specified label cloud, or rename the statistic accurately and include the final endpoint. |
| **9 — Medium** | `report.py:164–168`, spec `:69`. The map lists Entrance-winning cells without testing adjacency. An isolated win surrounded by undecided cells establishes no flip. | Report adjacent opposite winners explicitly and distinguish isolated wins. |

**Twelve streams.** Recomputing v5.52’s saved scores, the four-scene 20-row Entrance/POP ratio was **1.053 [0.977, 1.134]** over 60 streams and **0.973 [0.813, 1.165]** over its first 12. Even the direction changes. Describe switch effects separately from explaining an established 20-row loss. Twelve can resolve strongly paired effects, but cannot reliably establish the map’s boundary.

**Checked and correct.** The 288-job count, overlapping cells, seed separation, early-revisit mask, paired log averaging, t intervals, and BRPC tuning objective and particle count. A short BRPC-environment trial reproduced v5.52’s unchanged Entrance, hard, POP and fixed BRPC outputs exactly. I found no unlabelled truth leakage.

Read-only throughout. No study streams were built. The tuned BRPC runtime check was blocked by Torch’s temporary-directory requirement, and the unfinished choice was not evaluated.

Taken: all nine points, with the smallest repair; part A raised from 12 to 30 streams.
