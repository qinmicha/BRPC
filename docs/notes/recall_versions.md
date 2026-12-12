# Soft historical recall: versions

One section per version of the recall method and its code (calib/recall/, calib/run_recall_multiregime.py). Results
of different versions live in different folders and must not be mixed in one table. The detailed record of every
change is the workdoc (rolled_cusum_modeling_workdoc.md, section "Soft Historical Recall"); this file is the index.

Common to all versions: MultiRegime streams (calib/recall/multiregime.py, 80 segments, 10 regimes, designs S and H),
local learners PS-Oracle/C/B-BRPC-F (with "-Gate" in design H + gate), sigma_eps = 0.2, test seeds 0-29, validation
seeds 1000-1009; settings tuned on validation seeds only (figs/recall/s02/v3/tuned_tf.json).

## v3: fused theta on a grid (tag `recall-v3`, commit 514c156, 2026-12-10)

- Method: the recalled learner's theta posterior is the fused posterior of the current segment's batches with a prior
  mixture (1 - wflat) sum_a q_a s_a + wflat U[0, 3] of the smoothed histories s_a of the retained entrances, held on a
  1201-point grid (calib/recall/theta_fuse.py, `ThetaFuser`); the discrepancy is borrowed from the archived
  checkpoints; the forecast uses the propagated posterior (tf_fc = "pred"); settings q = 0.05, h = 0.02,
  wflat = 0.02 tuned on the validation seeds (figs/recall/s02/v3/tuned_tf.json).
- Code: HeadSpec fields th_fuse, tf_q, tf_wflat, tf_h, tf_fc; profiles p2tfS, p2tfH, p2tfS6, p2tfS10, p2tfHn, yxc;
  heads ":e0.45" (theta and delta pooled, no fusion), ":e0.45:tf" (fused, history prior), ":e0.45:tfflat" (flat
  prior, delta borrowed), each with ":M1"; summaries summarize_tf.py, summarize_tf_cells.py, check_tf_raw.py,
  diag_tf_gate.py.
- Results: figs/recall/s02/v3/{tf_S, tf_H, tf_S6, tf_S10, tf_Hn} (30 test seeds; runs written by code d3d7253),
  figs/recall/s02/v3/yxc (5 seeds, d3d7253 + uncommitted changes), tables figs/recall/s02/v3/summary*,
  summary_yxc (tracked in git with `-f`; the raw folders are not tracked).

## v3p: particle representation of the fused theta (tag `recall-v3p`, commit f07f782, 2026-12-11)

- Method: as v3, with every density of the fused theta held by M = 1024 weighted particles (bootstrap filter,
  FFBSm history, systematic prior mixture draws, each particle keeps its discrepancy through resampling and moves);
  no new tuned value (q, h, wflat of v3; M and random-stream positions fixed a priori).
- Code: calib/recall/theta_fuse_pf.py; HeadSpec fields tf_rep ("grid" | "particle"), tf_M, tf_pseed; tuned block
  tf.particle (figs/recall/pf/tuned_pf.json, tuned_pf_rep.json) adds to the p2tf* profiles the heads
  ":e0.45:tfp[:M1]", ":e0.45:tfpflat[:M1]" and replicates ":e0.45:tfp:r<k>"; pfdiag/<job>.csv.gz diagnostics;
  summarize_pf.py, pf_filter_only.py. The v3 heads in the same jobs are byte-identical to v3.
- Results: 5-seed side experiment (seeds 5-9) in figs/recall/pf/{tf_*, rep_*, summary, filter_only} as described in
  the workdoc (only the tuned files are tracked; the run folders were not found in the working tree on 2026-12-11);
  30-seed run in figs/recall/s02/v3p/{tf_S6, tf_S, tf_H, tf_Hn, tf_S10} (profiles p2tf*, code f07f782,
  tuned_pf.json; running on 2026-12-11).

## v4: method of Soft_Recall_BRPC_new.tex (particle fused theta) plus Phase 1 diagnostics (2026-12-11; tag `recall-v4` after review)

- Method: the method note Soft_Recall_BRPC_new.tex (not in the repository) with the v3p particle fused theta as the
  base ("both" = theta prior from history and delta borrowed). Known differences between the note and the code
  (unchanged from v3p): entrance labels of the borrowed discrepancy by systematic allocation and a random
  permutation (the note: independent draws); the random walk of the learners' particle filter on theta is not restricted
  to [0, 3] unless the "-Refl" learner is used (the fuser's transition is); the M1 start weight clip(1 - Dmin / eps, 0.05, 0.95) and the fixed share 0.2 are not in the note;
  the fused heads exist only after a match. Nothing of
  v3 / v3p changes: every new behaviour is opt-in and the v3 / v3p heads give the same numbers (checked byte for byte
  on smoke streams of every p2tf* profile and yxc against f07f782).
- New options (all opt-in; HeadSpec / PassConfig / MRConfig fields; defaults = the earlier behaviour):
  - HeadSpec.dist = "grid" | "obs": for a current batch whose inputs do not reach all four quarters of [0, 1],
    e(i, j) = (1 / N_i) sum_{x in X_i} (mu_i(x) - mu_j(x))^2 with the mean curves evaluated exactly at the inputs
    (fingerprint.Fingerprinter.fit / design, driver.ObsDist); otherwise the J-grid integral. eps and beta unchanged.
  - HeadSpec.qw = "softmax" | "uniform" | "top1": weights on the retained entrances (driver.select_q).
  - HeadSpec.tf_delta = "borrow" | "fresh" and tf_on = "match" | "always": the 2 x 2 ablation of the fused head
    (theta prior from history yes / no x delta borrowed yes / no) and the fused estimator without any history
    ("improved local", active at every batch).
  - PassConfig.theta_ci: central 90% interval of the filtered theta posterior in every row (th_lo90, th_hi90).
  - PassConfig.seg_diag: distance of the row's regime to the nearest regime of an earlier segment (dmin_prev).
  - MRConfig.recur = r: streams with controlled recurrence (exactly round(r (n_segments - 1)) segments revisit a regime
    seen before, every other segment opens a new one; lengths, phases, designs, inputs and noise draws as the base
    stream; new regimes keep >= min_sep from the previous segment's regime and >= min_sep / 2 from every earlier
    regime, NEW_SEP_FRAC = 1/2 fixed a priori).
- Code: driver.py, fingerprint.py, learner.py (from_fused delta="fresh"), predictive.py (theta atoms), theta_fuse_pf.py
  (stream id with recur / sid_extra; norm_w and systematic edge cases), multiregime.py, run_recall_multiregime.py
  (profiles p4S6, p4S, p4H, p4Hn, p4S6r0, p4S6r25, p4S6r50, p4Hr0, p4Hr25, p4Hr50; yxc2), summarize_v4.py (new),
  summarize_pf.py (fixes of the outside review), test_recall_v4.py (new).
- New head tags (none of them was used by v3 / v3p): ":e0.45:tfp:dfresh" (theta only), ":e0.45:tfpflat:dfresh"
  (neither, after a match), ":tfploc" (neither, every batch), ":e0.45:tfp:quni", ":e0.45:tfp:qtop1",
  ":e0.45:tfp:dobs", grid versions ":e0.45:tf:dfresh", ":e0.45:tfflat:dfresh", ":tfloc"; each with ":M1". The v4 jobs
  also run the v3p heads ":off", ":e0.45", ":e0.45:tfp", ":e0.45:tfpflat" (same names, same settings, same random
  streams: on the same stream they reproduce the v3p numbers).
- Common random numbers: every variant head draws on the random-stream positions of the head it is compared with
  (":tfp" variants dfresh / quni / qtop1 / dobs at 60/61, ":tfpflat:dfresh" at 62/63, grid dfresh variants at 40/41 and
  42/43; ":tfploc" 84/85 and ":tfloc" 104/105 have their own). Each head keeps generator objects of its own, so no head
  consumes another's numbers. The theta of a hard particle fused head never reads the discrepancy: thonly = both and
  neither = donly in every theta column row by row, and the discrepancy factor shows only in the forecast metrics (for
  M1 heads also in theta, through the mixture weights). This holds for the particle heads (the default groups) only:
  a grid fused head draws its theta sample from the torch generator after the borrowed discrepancy's entrance labels,
  so the grid thonly and both (neither and donly) differ slightly in theta. The first version of the v4 patch had the variants on positions 80-91 /
  100-103; no v4 result was produced with it.
- Recurrence cells: r0 means "no exact recurrence, dense near-twins", not a control without information from history:
  with 80 regimes most new regimes have an earlier regime close by (seeds 10-14: 92% of the r0 first visits within
  0.45 of an earlier regime, 81% within 0.25; base streams: 58% within 0.45). r0 / r25 / r50 are presented as a series
  in the share of exact revisits (summarize_v4 series.md), with first visits split by dmin_prev <= eps / > eps.
  A more separated r0 is not feasible: with 80 regimes the greedy generator reaches a mutual separation of about
  0.6 min_sep = 0.15 at most (0.65 min_sep: 70-75 regimes), still far inside eps = 0.45; no extra profile.
- Tables (summarize_v4): levels and paired differences (95% t intervals over seeds, "too wide" when the interval
  contains 0), the differences split by the recall state of the two heads (both on / reference on only / other on only
  / both off, with row shares), retrieval diagnostics per head and cell (recall-on share, match rate, |Q_t|, retained
  entrances, weight on the true regime at revisits, first-visit false recall near / far), the dmin_prev distribution
  per cell, the recurrence series; pooled lines name the seeds they drop.
- Outside review of the v4 commit (2026-12-11), known limitations (workdoc v4 item 12): common random numbers last
  only while two heads take the same decisions: ":tfp:dobs" and ":tfp" can match on different batches, and after their
  first different decision the both-on part of obs - both holds Monte Carlo noise (judge it against the replicate noise
  floor); the theta interval of a grid fused head is exact only with tf_fc = "pred" (with "post" it comes from sampled
  particles; the p4 profiles use "pred"); the weighted 5% quantile can land one atom high on an exact tie of the
  cumulative weight (20 equal atoms: Q05 = 2); the fresh discrepancy gets one extra Markov propagation at its first
  update (first covariance about 1.00001 K_ZZ); four retrieval flag columns (top1_match, any_match, top1_reg_ok,
  any_reg) are written as floats in v4 files (values equal). Summary fixes after that review (no run output changes):
  a head in several folders is checked on every column (union) and row of its raw and retrieval files, duplicate keys
  stop the tables, missing raw / retrieval files stop the tables or (with --allow_incomplete) skip and list the job,
  runtime.md reads only the meta files of the jobs in the tables, "|" in table headers is escaped, summarize_pf reads
  header-only pfdiag files and rows without the grid columns.
- Thread variables: launch v4 runs with OMP_NUM_THREADS = MKL_NUM_THREADS = OPENBLAS_NUM_THREADS = NUMEXPR_NUM_THREADS
  = 1 exported. The runner sets them only after numpy / torch are imported, which reaches the pool workers but not a
  run with --workers 1 (main process): such a run differs in the last digits unless the variables are exported. Not
  changed for any profile (existing numbers would change).
- Tuned file: figs/recall/s02/v4/tuned_v4.json (no new tuned value: the v3 settings and the v3p particle block;
  tf.v4.groups selects head groups). Every raw row of a v4 job carries the column version = "v4"; the meta files
  carry job.version.
- Results: figs/recall/s02/v4/<cell> (cell = S6, S, H, Hn, S6r0, Hr0, ...; seeds 10-14 for Phase 1), tables by
  summarize_v4.py (they print the version and the code commit of the runs).
- Not comparable across versions: v4 cells with recurrence control (S6r0, Hr0, ...) are other streams than any v3
  cell; the v4 theta-interval and dmin_prev columns do not exist in v3 / v3p files; summarize_pf tables made with the
  v4 code pair the differences per stream (v3p tables subtracted per-seed means of all streams; equal when every
  stream has both heads, which holds for the v3p folders) and label heads from their settings.

## v4o: retrieval diagnostics of the particle fused head (2026-12-11; on top of v4)

- Purpose: diagnose the retrieval of the v4 method (":e0.45:tfp"): would the theta prior and the borrowed
  discrepancy gain from a retrieval by the true theta / the true discrepancy, what do random and all-history
  retrievals give, and what do the current batches add to theta at a search step. Not a new method. The oracle heads
  are DIAGNOSTIC ORACLES: their retrieval reads the simulation's true per-batch quantities (theta*_b and
  delta*_b(x) = f_b(x) - y_sim(x, theta*_b)) at run time; they carry HeadSpec.oracle = True and the tags ":oth" /
  ":odl". No other head reads the truth for a decision, and a head without the oracle flag may not read an oracle
  head (an oracle leader or vague_head stops the pass).
- New options (all opt-in; defaults = the earlier behaviour; particle fused heads with the response search only):
  - HeadSpec.ret_theta = "resp" | "otheta" | "random" | "all" (entrances and weights of the theta prior),
    ret_delta = "resp" | "odelta" (of the borrowed discrepancy), ret_sel = "match" | "top1" (oracle: the k_t nearest
    candidates with the response rule's retained weights in oracle order, or the nearest alone), oracle (required
    with, and only with, otheta / odelta), tf_prior = "start" | "end" (window-end prior: the smoothed laws at
    a + n - 1, the historical batch aligned with t; only batch t absorbed). The search, k_t (the number of entrances
    the response rule retains), the recall timing and the M1 start weight are always the response rule's; a step with
    k_t = 0 has no recall for every head.
  - PassConfig.oracle_diag: evaluation-only retrieval columns (n_true; o_*: response-, theta- and
    discrepancy-nearest candidates and their regimes, disagreement flags, true distances d_theta / d_delta of the
    response top 1, the best candidate, the response set, the oracle set and all candidates; per head o_th_* / o_dl_*,
    among them o_th_ddl = d_delta of the theta-prior set, for ":rnd" that of its random entrances) and the raw columns
    o_same / o_gov_t of the heads with a set of their own (on exactly their rows with recall).
- Distances over the aligned pairs (tau + r, a + r) of the response rule: d_theta^2 = mean of (theta*_{tau+r} -
  theta*_{a+r})^2, d_delta^2 = mean of int_0^1 (delta*_{tau+r} - delta*_{a+r})^2 (midpoint rule, 400 points).
  Formulas, weights, the window-end prior and the common-random-number analysis: workdoc section "v4o".
- Code: calib/recall/oracle.py (new), driver.py (HeadSpec / PassConfig fields, validate_v4o, retrieval key,
  _v4o_sources), theta_fuse_pf.py (search_build: separate discrepancy set, window-end prior), run_recall_multiregime.py
  (profiles p4oS6, p4oS, p4oH, p4oHn; heads_v4o), summarize_v4o.py (new), test_recall_v4o.py (new).
- Heads (all on the random positions of ":e0.45:tfp", 60/61, common random numbers): ":e0.45:tfp:oth",
  ":e0.45:tfp:odl", ":e0.45:tfp:oth:odl", ":e0.45:tfp:oth:top1", ":e0.45:tfp:odl:top1" (oracles), ":e0.45:tfp:rnd"
  (theta prior from k_t random candidates, a selection generator of its own), ":e0.45:tfp:hall" (from all
  candidates), ":e0.45:tfp:wend" (window-end prior); each with ":M1"; plus ":off", ":e0.45:tfp[:M1]",
  ":e0.45:tfpflat[:M1]" with the v4 specs. The hard ":odl" heads have the reference's theta in every row (theta
  differences exactly 0; the theta of a hard particle head never reads the discrepancy).
- Checks: earlier profiles byte-identical to 49547fa (p2tf*, yxc, p4*; 400-batch jobs; after the review fixes again
  p4S6, p2tfS6 and the vague-pool profile p2w); the base heads of a p4o job equal those of the p4 job on the same
  stream (four cells, 400 batches, and one whole stream of H). summarize_v4o stops on a missing or inconsistent o_same,
  compares the hard oracle-dl theta estimates themselves, accepts streams without search steps and times only the
  jobs it uses.
- Tuned file: figs/recall/s02/v4o/tuned_v4o.json (= tuned_v4.json, no new tuned value; tf.v4o.groups selects the head
  groups base, oracle, ctrl). Job field and raw column version = "v4o".
- Results: figs/recall/s02/v4o/<cell> (cell = S6, S, H, Hn; seeds 10-14), tables by summarize_v4o.py (levels,
  differences vs the reference and vs tfpflat, split by no recall / identical / different retrieval sets,
  disagreement and distance statistics, the share of search steps with a candidate of the current regime (first
  visits included: a spurious restart or a late detection can make the visit's own batches candidates), decision table
  oracle - response / response - random / response - all-history, checks).
- Not comparable / not readable elsewhere: summarize_v4 does not read v4o folders (the oracle heads would get the
  label "both"); the v4o base heads equal the p4 heads of the same job, so v4o and v4 folders of a cell agree on those
  heads only.

## Results on record (2026-12-12)

Summary tables are committed; the per-stream raw files stay local (about 3 GB). theta_err = |E[theta | batches up
to t - 1] - theta*_{t-1}|; mean [95% t interval over seeds].

- v3p (code f07f782, seeds 0-29, cells S6, S10, S, H+gate, Hn): figs/recall/s02/v3p/summary (overview.md first),
  summary/gate_pf (prior-only split of the gated cell), summary_yxc (cyclic sudden variant, seeds 0-4, code 49547fa).
  Particle fused - grid fused, pooled: -0.003 [-0.004, -0.002], almost all from Hn (-0.015); particle fused - PS,
  pooled: -0.051 [-0.057, -0.044]. The heads shared with the grid run v3 are identical row by row.
- v4 (code 49547fa, seeds 10-14, ten cells): figs/recall/s02/v4/summary (series.md first). Improved local - fused:
  S6 +0.031 [+0.016, +0.046], S -0.003 [-0.011, +0.005], H+gate +0.037 [+0.025, +0.049], Hn -0.002 [-0.008, +0.003].
  Observed-input distance - grid distance: H+gate -0.004 [-0.008, -0.001], Hn -0.009 [-0.013, -0.005]. Uniform
  weights = softmax weights in theta_err (0.000); top 1 equal in theta_err, worse in rmse_f (+0.013 to +0.024). 0%
  recurrence: fused - PS -0.087 (S6r0), -0.045 (Hr0); 92% of the new regimes there have an earlier regime within
  the threshold, so this is not a no-information control. Coverage of the 90% theta interval: 0.96-0.99 in all
  cells except Hn (0.73, the same for PS).
- v4o (code 466af41, seeds 10-14, cells S6, S, H+gate, Hn): figs/recall/s02/v4o/summary (decision.md first). Pooled:
  response - flat prior -0.023 [-0.028, -0.017]; random entrances - flat prior -0.017 [-0.023, -0.012]; random -
  response +0.006 [+0.004, +0.007] (H+gate +0.018 [+0.014, +0.022]); oracle theta - response -0.003 [-0.004, -0.002];
  oracle discrepancy - response in rmse_f -0.007 [-0.008, -0.006]; window-end prior - response +0.002 [+0.001, +0.002].
