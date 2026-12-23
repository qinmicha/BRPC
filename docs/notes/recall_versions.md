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

## v4.1 stream options: generator options for the v4.1 screens (2026-12-12; on top of v4o)

- Purpose: streams for the v4.1 questions (input coverage of partial batches, regime separation, non-recurring
  regimes, discrepancy strength) as plain MRConfig fields. No tracked runner exposes them yet: the screening tool
  (delivered separately) builds `make_stream(seed, MRConfig(**options))` from key=value options, the full runner builds
  MRConfig from a fixed set of arguments. No learner, head, runner or summary changes.
- New MRConfig fields (all opt-in, none in repr; with the defaults every stream and particle stream number is bit for
  bit the earlier one): partial_width = c (design "H" only: partial batches on [s, s + c], s uniform on {0, 0.25, ...,
  1 - c}, c one of 0.25, 0.5, 0.75, 1; None = 0.5 = design H), partial_share = p (design "H" only: share of partial
  batches; None = 1/2 = design H; 1 = every batch partial), no_reuse = d (non-recurring, separated regimes: each new
  regime at mean-curve distance > d >= 0 from all earlier ones; None = off), b0_lo / b0_hi (range of the a2 start of a
  new regime; 5 / 9.5; wide-theta* variant 3.5 / 11.5; another range is refused with drift). Options that change the
  stream go into Stream.sid_extra ("v41:..."), which theta_fuse_pf.stream_id appends.
- Evaluation-only helpers (pure functions of a stream): theta_star_interval and projection_bias (theta*_I =
  projection on the batch's input interval, b_I = |theta*_I - theta*|), quarters_reached (the gate's rule),
  window_match (noise-free search distance at every segment start: minimum over the earlier entrances of the aligned
  window distance of the true curves on the recall grid over the first n batches, and the share <= eps), stream_facts
  (separation, first visits, window matches, theta* spread, coverage, sampler draws).
- Facts: partial batches start on the quarter grid, so for c <= 0.75 the gate skips every partial batch (c = 1: none);
  for 0 <= lam <= 1 theta* does not depend on lam, and b_I = 0 at lam = 0 (b_I mean at c = 0.5: 0.046 / 0.096 / 0.364
  for lam = 0.25 / 0.5 / 1). min_sep with K = 10: 0.5 is the largest value feasible on 40 seeds (0.55 on 37, 0.75 and
  1.0 on none); the confusable partners keep 4 of 10 regimes within 0.45 at every min_sep; n_confusable = 0 with
  min_sep = 0.46 removes them (40 seeds). no_reuse = 0.45: 10 segments feasible on every seed with the base range, 18
  with b0 in [3.5, 11.5] (theta* q05-q95 1.18-2.68 against 1.37-2.33). Separation of the regimes' mean curves does not
  prevent matches of the search, which compares batch windows: at no_reuse = 0.45, 0.45-0.61 of the segment starts
  have a noise-free search window within 0.45 of an earlier entrance (seeds 1000-1009, phase modes random / reset);
  with no_reuse = 0.6 and b0 in [3.5, 11.5] (10 segments feasible on seeds 10-14 and 1000-1009) 0.03-0.07, with 0.8 /
  1.0 (3-6 segments) 0-0.07; in the base design 0.86-0.87 of the segment starts have a window of another regime within
  0.45 (window_match; workdoc item 5).
- Conditions as keywords: workdoc section "v4.1 stream options", item 7 (e.g. design=H partial_width=0.25;
  design=H partial_share=1.0 partial_width=0.5; min_sep=0.5; n_confusable=0 min_sep=0.46; no_reuse=0.45
  n_segments=10 [b0_lo=3.5 b0_hi=11.5]; no_reuse=0.6 n_segments=10 b0_lo=3.5 b0_hi=11.5; lam=0.25).
- Code: calib/recall/multiregime.py (fields, noreuse_plan, _partial_design, validation, helpers; sample_regimes and
  recurrence_plan read b0_lo / b0_hi), test_recall_v41g.py (new; pinned stream hashes of twelve earlier
  configurations).
- Formulas, feasibility tables, match shares and theta* ranges: workdoc section "v4.1 stream options".
## v4.1 fast screen (2026-12-12; new files only)

- Tool: calib/recall/quick_theta_screen.py, checks calib/recall/test_quick_theta_screen.py; workdoc section "v4.1 fast
  screen". No existing file, profile or output changes.
- What: a theta-only screen of retrieval priors on known (true) segment boundaries with the particle theta fuser alone
  (no local learner, discrepancy, forecast or M1; hard decisions). At the queries n = 1..3 (--horizon up to m) of
  revisits and first visits: the theta error after batch t (the estimator of a full run's theta_err in row t + 1) of
  the sources distance, top1, random-k, random-1, random-k-x / random-1-x (oracle: no entrance of the current true
  regime), all, all-always (no trigger), oracle-k / oracle-1 (oracle: true-theta distance), ind-all / ind-random-k (an
  independent stream, seed + 100000), flat (= local), flat-informed (U over the range of the smoothed historical theta
  means), obs, obs-rank, grid-rank (observed-input distance: own trigger; obs ranking with the grid trigger and count;
  the mirror; left out by default only when every batch reaches all four quarters of [0, 1], where they equal
  distance). Common random numbers across sources at a query; every random selection has a generator of its own; an
  empty selection is U[0, 3] alone.
- Not bit-exact with a full run: the screen draws every query's prior and filter afresh from a per-query generator, a
  full run's head carries persistent generators through the stream; same history (same fuser seed) and estimator,
  other draws, so agreement is statistical.
- Reported: match rate, mean k, matched MAE (split by no theta update yet / at least one), d_theta of the set, weight on
  and presence of the current true regime, distance - P and all - P over all queries; means over distinct seeds and
  paired 95% t intervals with >= 3 seeds (also by n with --by_n); --json (written before the tables); --grid (series
  over one option; values split at top-level commas, all checked before the first run, columns of every run);
  --cfg (any MRConfig field, also later ones).
- Check: reproduces the first screening script for distance, random-k and flat (and, as random-1-of-k, its random-1)
  to every printed digit on design H with the gate, seeds 10 and 11, both phases, 1024 particles. About 6.5 s per
  stream with 256 particles, 32 s with 1024 (every source).
- Cannot show: change detection (known boundaries only), discrepancy, forecasts, M1. Default 256 particles
  under-sample the uniform jumps of the transition; confirm a trend with 1024 before a full run.
## v4.1a: controls that replace more than the theta prior's source (2026-12-12; on top of v4o)

- Purpose: the v4o controls ":rnd" and ":hall" replace only the theta prior's entrances; their discrepancy is still
  the response retrieval's. v4.1a asks how much of the method's gain needs the response retrieval for theta AND the
  discrepancy, and whether an unconditional historical prior (no response distance anywhere) does as well. Not a new
  method. No v4.1a head reads the truth (oracle = False); the truth enters only the evaluation columns of
  PassConfig.oracle_diag, as in v4o.
- New options (opt-in; defaults = the earlier behaviour; particle fused heads with the response search, validate_v4o):
  - HeadSpec.ret_theta = "top1": the theta prior from the response rule's nearest retained entrance alone (the first
    of the retained set in select_q's order), weight 1; with ret_delta = "resp".
  - HeadSpec.ret_delta = "same" (with ret_theta "random" or "all"): the discrepancy from the theta-prior set itself
    (the same entrances and weights).
  - HeadSpec.ret_on = "match" | "cand": "cand" recalls at every search step with candidates (also where the response
    rule retains none); needs ret_theta "all", ret_delta "same" and pi_start "half" (no response distance read for
    any decision, nor for the order of its sets: entrance index ascending, oracle.canonical_rank).
  - HeadSpec.dl_cap (an int >= 0, its type checked first; 0 = none; with ret_theta "all" and ret_delta "same"): at a
    step with more than dl_cap candidates the discrepancy comes from a uniform random subset of dl_cap of them
    (Head.sub_rng, equal weights); the theta prior keeps every candidate.
  - Retrieval column o_dl_dth (evaluation only, v4.1a heads only): the weighted true-theta distance of the
    discrepancy set, next to the v4o columns o_th_dq, o_th_ddl, o_dl_dq, o_th_same, o_dl_same.
- Heads (random positions 60/61 = the reference's, hallA 64/65; each with ":M1"; trigger, k_t, M1 start weight of rnd2,
  hall2, top1th = the reference's): ":e0.45:tfp:rnd2" (theta prior and discrepancy from the same k_t random candidates,
  the entrances of ":rnd"), ":e0.45:tfp:hall2" (from all candidates; discrepancy capped at 32), ":e0.45:tfp:hallA"
  (as hall2 at every search step with candidates; M1 start weight 1/2), ":e0.45:tfp:top1th" (theta prior from the
  response top 1, discrepancy from the response set). With them in each job: ":off", ":e0.45:tfp[:M1]",
  ":e0.45:tfpflat[:M1]", ":e0.45:tfp:rnd[:M1]", ":e0.45:tfp:hall[:M1]" (specs of p4o) and ":tfploc[:M1]" (improved
  local, spec of p4). The hard rnd2 / hall2 heads have the theta of rnd / hall in every row (the theta of a hard
  particle head never reads the discrepancy), so rnd2 - rnd and hall2 - hall show the discrepancy source alone.
- Deviation, the cap: the discrepancy from all candidates costs about 12 times the reference's head (one H stream,
  1134 batches, mean 367 candidates at its 474 search steps: 352 s against 30 s; with the cap 48 s), so hall2 and
  hallA borrow it from at most 32 candidates (the method's top-k cap max_ent), a uniform random subset when there are
  more (most search steps); their theta prior keeps every candidate.
- Code: driver.py (HeadSpec fields ret_on, dl_cap and the new values; validate_v4o, retrieval_key, src_default;
  _v4o_sources; the "cand" trigger in head_step), oracle.py (select_resp_top1, select_subset, canonical_rank, SUB_TAG),
  run_recall_multiregime.py (profiles p41aS6, p41aS, p41aH, p41aHn; heads_v41a; job signature defaults),
  summarize_v41a.py (new), test_recall_v41a.py (new).
- Checks: the base heads of a p41a job equal those of the p4o job and ":tfploc[:M1]" those of the p4 job on the same
  stream (every column of raw, retr, labels and pfdiag; H and S6, 400 batches); a p4oH job is identical under this code
  and the code before v4.1a (job key, signature, every column; 400 batches); the hard rnd2 / hall2 theta equals the hard
  rnd / hall theta in every row (tests and the truncated jobs); test_recall_v41a and test_recall_v4o pass. Smoke: one
  full job of p41aH and of p41aS6 (668 s and 702 s on a fully loaded machine; workdoc section v4.1a, item 10).
- Fix after review (2026-12-12; workdoc section v4.1a, item 8b): hallA's sets follow the entrance index instead of the
  response rank (the order fixed its subset draw and particle allocation: a dependence on the response distance), and
  hallA draws on random positions of its own (64/65; on 60/61 its extra builds shifted the reference's random
  streams); hall2 keeps the response order (marginally uniform draw, order-dependent realisation; numbers unchanged).
  summarize_v41a checks that the raw rows cover every head and batch of the meta files and that the cells share a seed
  for the pooled lines ("no common seeds" with --allow_incomplete), and stops at a hallA written before the fix (on the
  reference's random positions; --allow_incomplete leaves it out); validate_v4o checks the type of dl_cap first. Meta
  files of fresh runs of earlier profiles list ret_on = "match" and dl_cap = 0 (signatures and resume unchanged).
  Checks: every head but hallA[:M1] identical to the code before the fix (400 batches of p41aH and p41aS6, every file);
  hallA unchanged by reversed or scaled response distances (test). hallA results written before the fix must be rerun
  (its random positions changed the job signature: the runner redoes the finished p41a jobs).
- Tuned file: figs/recall/s02/v4.1/tuned_v41a.json (= tuned_v4o.json, no new tuned value; dl_cap 32 is a code
  constant, P41A_DL_CAP). Job field and raw column version = "v4.1a". Output: figs/recall/s02/v4.1/a/<cell>.
- Not comparable / not readable elsewhere: summarize_v4o refuses v4.1a folders (version) and would label ":top1th"
  "ref"; summarize_v41a reads v4.1a folders only. The base heads of a p41a job equal those of the p4o job (and
  ":tfploc" those of the p4 job) on the same stream, so v4.1a, v4o and v4 folders of a cell agree on those heads only.
  hallA draws on random positions of its own (64/65). Before the fix after review (above; jobs with hallA on 60/61):
  hallA leaves the reference's random numbers after its first step without a response match.
## v4.2 screen: tempered coverage gate and three-layer theta priors in the fast screen (2026-12-12; on top of v4.1a)

- Purpose: two screen-only questions on the theta side of the particle fused head (no head, profile or full run uses
  them): (A) a coverage-tempered theta likelihood instead of the binary gate; (B) a three-layer theta prior (recalled
  laws, a population layer over all history, the flat part). Workdoc section "v4.2 screen".
- Fuser option (opt-in; None = the earlier code path): `ParticleThetaFuser(kappa=K)`: batch t enters theta with
  L_t^alpha_t, alpha_t = (q_t / 4) ** K, q_t = the quarters of [0, 1] its inputs reach (a full batch: 1 for every K).
  A batch with alpha_t = 0 is stored as a gated one (None); otherwise the ungated batch, alpha_t kept and applied in
  `loglik` (log weights times alpha_t, exact), so the forward filter and FFBSm smoother of the history and the query
  filter (`filter_from`) are all tempered; the transition reads no likelihood. K = 0 is gate=False and K = inf is
  gate=True bit for bit. K = "given": alpha_t passed with every batch. Needs gate=False.
- Screen options (opt-in): `--kappa K` (a number >= 0 or inf; replaces --gate, which must stay auto; stream number the
  gated job's for K = inf, the ungated job's otherwise, so K = 0 / inf reproduce --gate off / on exactly), also as
  `--grid kappa=...`; `--kappa alpha-oracle[:thr]` (ORACLE, an evaluation-only diagnostic, not a bound: alpha_t =
  1{b_I < thr}, b_I = multiregime.projection_bias, thr 0.05, on the batches whose interval is not [0, 1]; flagged in
  every table of its run, in its row of every --grid series table ([ORACLE]) and in the grid JSON). The numbers of
  the labels (kappa, threshold, three-layer w and v0) are written exactly (the %g form only when it reads back as the
  same number, else repr), so checks and runs use the full value; a value given twice in --grid kappa is refused.
  Sources, pi_t = w_rec sum_{a in R_t} q_a s_a + w_pop pi_pop + w_0 U[0, 3] with R_t, q_a the grid rule's retained set
  and weights, pi_pop the equal-weight mixture of every candidate entrance (the set of all / all-always), w_0 = w_flat
  = 0.02, trigger "always": pop-fallback (match (1 - w_0, 0) = distance, no match (0, 1 - w_0) = all-always),
  three-layer:<w> (match (1 - w_0 - w, w); w = 0.1, 0.3 predefined), three-layer-vh[:<v0>[:<w>]] (control: w_rec
  divided by 1 + V_t / v0, V_t the q-weighted variance of the retained laws' means, the rest to pi_pop; v0 = 0.01,
  w = 0), pop-only (w_rec = 0 always: an alias of all-always, same code and numbers). The layers are one stacked
  mixture for prior_sample (one systematic draw: every layer gets floor or ceil of M times its weight), with the
  query's common generator; no new generator tag (no random selection). Every three-layer source of a run (listed,
  the reference, the default list, --grid_cols) is checked against the tuned w_flat before anything runs (0 <= w_0
  <= 1, 0 <= w <= 1 - w_0, full precision; refused otherwise), so no layer weight is ever negative.
- Reports (a v4.2 run: --kappa or a v4.2 source listed): MAE over all queries, coverage and mean width of the central
  90% interval [Q(0.05), Q(0.95)] of the filtered particles after batch t (lower weighted quantiles, the rule of
  th_lo90 / th_hi90) over all queries (local interval where a source does not fire) and where it fires, mean layer
  weights, pop-fallback - P with paired t intervals over seeds next to distance - P, an "all queries" block, by n with
  --by_n (horizon up to m = 6), series of these with --grid; JSON version "v4.2 screen". pop-fallback is always
  computed in a v4.2 run; the default source list adds the five v4.2 rows.
- Code: calib/recall/theta_fuse_pf.py (quarters, parse_kappa, coverage_alpha; ParticleThetaFuser kappa, add_batch
  alpha, alpha_of, loglik), calib/recall/quick_theta_screen.py, calib/recall/test_theta_gate_v42.py (new).
- Unchanged: without --kappa and without a v4.2 source the screen computes, prints and writes exactly the v4.1 output
  (version "v4.1 fast screen"); the fuser without kappa, every head and profile as before.
- Checks: test_theta_gate_v42 (digests of the fuser, the screen's JSON and printed tables pinned before v4.2; K = 0 /
  inf = gate off / on bit for bit in the fuser and every screen query; tempering exact against an independent route;
  layer weights and per-layer particle counts; pop-fallback = distance where matched and all-always where not;
  pop-only = all-always; truth isolation of every non-oracle source; the coverage statistic; the command line; exact
  labels; the oracle flags of --grid; the weight checks against the tuned w_flat).
  Real streams (seed 1000, both phases, 1024 particles): every seed-1000 number of the v4.1 screen10 outputs Hg, Hn
  and c75_Hn is reproduced by K = inf / 0 (pop-only for all-always), and partial_width 0.75 with K = inf equals a run
  of the code before v4.2 with the gate on.
- Seed 1000 (workdoc section "v4.2 screen", item 7; one seed, no interval): on revisits distance's error falls from
  the gate off to K = 4 and is below the gate on's (design H 0.192 / 0.127 / 0.037 / 0.056 at K = 0 / 1 / 4 / inf;
  partial_width 0.75 0.066 / 0.052 / 0.028 / 0.050; alpha-oracle 0.031 / 0.017); first visits best at K = 2; 90%
  coverage rises with K (0.77 to 0.98 in design H). About 25 s per stream and K value (8 sources, 1024 particles).

## v4.2 full: no gate, the tempered gate and the binary gate, in the heads and in the local learner (2026-12-13; on top of v4.2 screen)

- Purpose: full passes (detected change points, theta, discrepancy and forecasts scored) that answer the method-level
  question of the v4.2 screen: no gate, the tempered gate K = 4 or the binary gate everywhere (local learner, change
  detection, archive and heads). Workdoc section "v4.2 full".
- Head option (opt-in; default None = the pass decides, as before): `HeadSpec.tf_kappa = K` (a number >= 0 or inf) on a
  particle fused head (th_fuse hist / flat, tf_rep particle, R1 without control learner): the head reads its theta
  likelihood from its own fuser ParticleThetaFuser(kappa=K, gate=False), batch t entering as L_t ** alpha_t, alpha_t =
  (q_t / 4) ** K, q_t the quarters of [0, 1] its inputs reach, whatever the pass's gate (design H partial batches: two
  quarters, alpha_t = 0.5 ** K). Fuser key (q, h, M, tf_pseed, K), seed of the fuser without K (fusers that differ only
  in K draw the same numbers); retrieval key group ("v42f", K); left out of the job signature and of the meta file's
  heads list while None (earlier meta files byte-identical apart from run-time fields); grid
  diagnostics only where the likelihoods agree (K = 0 without the gate, K = inf with it); history rows carry kappa.
  It changes the head's history prior, search-step filter and reweighting, hence its theta, theta interval,
  discrepancy (follows its theta particles), forecasts, M1 twin and pfdiag; not the local learner, change points,
  archive, mean curves, search, recall rows, k_t, labels, M1 start weight, other heads or draw counts.
- Local learner option (opt-in): method suffix `-Gk<K>` (calib/recall/local.py: tgate_suffix, split_tgate, inverse of
  each other: K as the shortest decimal form without exponent, 4, 0.5, inf; any other text from "-Gk" on, -Gk<K> with
  -Gate or a second -Gk raises a ValueError that names the problem) sets `PFConfig.theta_gate_x = (0, 1)` and
  `PFConfig.theta_gate_kappa = K` (calib/configs.py, default None; None or a number >= 0 or inf, checked by
  check_theta_gate_kappa: bool, text, nan, negative refused; needs theta_gate_x). In ParticleFilter.step_batch
  (calib/pf.py) the batch's theta log-likelihood enters the weights as alpha * loglik, alpha = (q / 4) ** K (alpha 0,
  also by underflow for a huge K: the binary gate's early return, so never 0 * (-inf); alpha 1: the full step). Only the
  theta weight increment follows alpha; the returned evidence (untempered), the resampling rule and the random-walk move
  are those of every step, and the discrepancy update, hyperparameter fit and change detectors read the filter's state,
  as with the binary gate. K = inf = -Gate and K = 0 = no suffix, bit for bit (step outputs and state; passes of
  PS-Oracle, PS-C, PS-B: every column and the change points). A pass with a tempered local learner takes particle fused
  heads with tf_kappa only (validate_v42f_local).
- Identities: K = 0 without the gate and K = inf with the gate = the head without K, bit for bit; the k0 heads of p42H =
  the p41aHn heads and the kinf heads of p42Hg = the p41aH heads, with the local learner and change points, in every
  column both write (p41a also writes oracle diagnostics; short runs and 400-batch real prefixes).
- Profiles p42H, p42Hg, p42Hk (design H) and p42P, p42Pg, p42Pk (design H, partial_share = 1: every batch partial; key
  suffix _ps1); local learner without the gate (H, P), with -Gate (Hg, Pg) or with -Gk4 (Hk, Pk; another gate refused);
  19 heads in every cell: loc, flat, ref, ref:M1, hall (theta from all candidates, discrepancy from the response set)
  at k0, k4, kinf, ref and ref:M1 at k2, k8, each the p41a head of its type plus tf_kappa, names with the local suffix;
  seeds 10-12, reset / random, oracle / wcusum / bocpd (18 jobs per profile, 108 in all), intervals, theta_ci,
  seg_diag, no oracle_diag, version "v4.2 full", folder figs/recall/s02/v4.2/full/<cell>, tuned file
  figs/recall/s02/v4.1/tuned_v41a.json. In P the binary gate never updates theta where it acts: the kinf heads of Pg
  (method kinf) are a "prior-only floor", those of P and Pk "fuser prior-only" (the local learner still updates), every
  line of Pg "local learner prior-only". S6 left out: every batch reaches the four quarters, so K has no effect there
  (checked).
- Summary `calib/recall/summarize_v42.py` (strict as summarize_v41a; cells grouped into families by design, one cell per
  local gate): method level (method <type>@K = head <type>@K of the cell with the local gate K, PS@K its local learner;
  differences paired across the cells by stream and batch, no common random numbers; k4 - kinf, k4 - k0, kinf - k0 for
  ref, ref:M1, PS, flat, hall, loc; ref - controls at each K; detection of the local learners: n_detected,
  det_within2, false_alarm) and fuser gate only (within a cell, labelled with its local gate; rmse_f, ls_joint, cov90
  and M1 lines marked not method-level). No line pools two cells or the two families; the three prior-only notes in
  every table, answer, CSV and detection line; coverage against 0.9. Metrics theta_err (theta MAE), th_cov90, th_w90,
  rmse_f, ls_joint, cov90 on all / rev / rev3 / first (from the truth only), per tau source and pooled (seeds weigh
  equally); 95% t intervals over seeds. Before any file is written it stops when the cells of a family differ for a
  stream in any MRConfig field (lam included), another job field, T, the true change points, the stream summary or the
  truth at any batch (also within a job, and within a cell for the settings but seed, phase, tau source). Differences use
  only the rows finite on both sides; every line reports seeds (used, missing; flagged when a seed is missing), rows
  (used, dropped, unmatched) and streams (used, dropped). Checks within a cell: search steps and recall rows at every K.
  No discrepancy-error metric exists in the raw rows.
- Code: calib/pf.py, calib/configs.py, calib/recall/local.py, calib/recall/driver.py, calib/recall/theta_fuse_pf.py,
  calib/run_recall_multiregime.py, calib/recall/summarize_v42.py (new), calib/recall/test_recall_v42f.py (new).
- Unchanged: every earlier head, local method, profile and output (400-batch prefixes of p41aH and p41aS6 identical
  before and after; digests of short p41aH / p41aS6 / p41aHn runs and of every p4 / p4o / p41a job signature pinned),
  the earlier tests.
- Checks: test_recall_v42f (about 3-4 min; the pinned digests of the earlier profiles also cover the whole meta file but
  its run-time fields).
- Time (full length, T = 1134, 1024 particles, three or four processes at a time): 336-390 s per stream; 18 jobs per
  profile with 6 workers about 20-25 min, the six profiles 2-2.5 h; about 0.76 GB per worker.
- Commands (H cells first, then P cells):

      conda run -n BRPC python -m calib.recall.test_recall_v42f
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42H --workers 6     # again to resume
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Hg --workers 6
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Hk --workers 6
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42P --workers 6
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Pg --workers 6
      conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Pk --workers 6
      conda run -n BRPC python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H \
          Hg=figs/recall/s02/v4.2/full/Hg Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P \
          Pg=figs/recall/s02/v4.2/full/Pg Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary

  Runner flags: --profile (required: p42H, p42Hg, p42Hk, p42P, p42Pg, p42Pk); optional --workers (8), --seeds (10 11
  12), --out_dir (figs/recall/s02/v4.2/full/<cell>), --tuned (figs/recall/s02/v4.1/tuned_v41a.json), --limit N,
  --no_fast_fit, --no_share_learners, --lam (MRConfig.lam, key suffix _lam<lam>), --allow_config_change. Outputs: raw/,
  retr/, labels/, pfdiag/, meta/ per job, profile.json. Summary flags: --cells name=folder ... and --out (required),
  --workers (4) and --allow_incomplete (optional); outputs method.md, gate.md, levels.md, differences.md, answers.md /
  .csv, checks.md / .csv, runtime.md, v42_tables.csv, v42_streams.csv.gz (workdoc section "v4.2 full", item 6).

## v4.3 screen: likelihood weights from the partial-projection bias in the fast screen (2026-12-13; on top of v4.2)

- Purpose: a screen-only question on the theta side of the particle fused head (no head, profile or full run uses
  it): weight the theta likelihood of a batch that misses a quarter of [0, 1] by a weight derived from the bias b_I
  that its partial input interval puts into theta, instead of the fixed (q / 4) ** K. Workdoc section "v4.3 screen".
  The repository's guardrail keeps PF weighting discrepancy-free unless a change introduces and documents another
  design; this one is documented there and confined to the screen.
- Weight: the fuser weights a batch by exp(-alpha SSE / (2 s_t^2)) with its batch scale s_t^2 = max(sigma_eps^2,
  min SSE / n), not the noise variance sigma^2. Under the linear model with a calibrated prior the mean-squared-error
  optimum is alpha* = min(1, s_t^2 / (sigma^2 + G b_I^2)), G = sum g(x_i)^2 (tau_I^2 = E b_I^2 for an unknown bias).
  The first round used alpha = 1 / (1 + J tau^2) with J on s_t^2 (online) or on the true noise (oracles), which is
  alpha* only where s_t^2 = sigma^2; the first-round oracles' weight is sigma^2 / s_t^2 times the uncapped alpha*
  (s_t^2 / sigma^2 averages 5.0 to 7.5 per stream in design H), so their gain over K = 4 is not the room of the
  derived optimum (second round: alpha-opt-*). alpha* is a one-batch optimum; n batches sharing one bias call for an
  n times smaller weight where the bias dominates.
- Screen option (opt-in): `--kappa <rule>` (also `--grid kappa=...`), alpha passed with every batch to the unchanged
  fuser (`ParticleThetaFuser(kappa="given")`), on the random numbers of every finite K. Online rules (data, inputs,
  closed segments; first round): alpha-pop (tau^2 = the pair estimate over the history of the linearised bias that
  the batch's quarters would have under each historical batch's discrepancy estimate; J_t = sum g(x_i; theta_cur)^2 /
  s_t^2 with a running filtered theta estimate), alpha-match (in every filter of a matched query the window's batches
  get tau^2 from the grid rule's retained entrances, q-weighted), alpha-cum (one alpha per query for the window's
  partial batches from the pooled bias of their intervals), alpha-pop-s0 / alpha-match-s0 (J on sigma_eps^2),
  alpha-pop-exact / alpha-pop-exact-s0 (the exact interval projection of each historical curve; post hoc, chosen after
  a look at seed 1000), alpha-pop-raw (raw second moment, a control); second round: alpha-opt (alpha* with alpha-pop's
  tau^2), alpha-opt-exact (with alpha-pop-exact's), alpha-pop-exact-rob / alpha-opt-exact-rob (tau^2 = max(pair
  estimate, m2 - nu): the raw second moment of the exact biases minus a bootstrap estimate of its noise part),
  alpha-pop-exact-fine (the exact projection on 100 instead of 25 points per quarter). ORACLE diagnostics (flagged like
  the alpha-oracle): alpha-bias-oracle (exact projection bias, true theta*, true noise sd), alpha-bias-oracle-lin,
  alpha-bias-oracle-lin-s2, alpha-pop-oracle-tau, alpha-pop-oracle-tau-exact (true per-type tau^2); second round
  alpha-opt-oracle (alpha* with the true bias), alpha-opt-oracle-tau (alpha* with the true per-type tau^2). No history:
  (q / 4) ** 4.
- What a weight reads (alpha_rules.depends, tested): the stored alphas of the online rules are causal (nothing after
  batch t); every online rule except the -s0 variants uses the batch's own responses via s_t^2; the query alphas of
  alpha-match / alpha-cum are causal as of the query and retrospective for the earlier batches of the window (they read
  the window's later observations). No online rule reads the truth, the regime labels or list, the segment flags or
  the interval labels.
- Corrections to the first round: the pair estimate of tau^2 (mean of b(a) b(a + 1) over adjacent historical batches)
  is a lag-one cross moment, not an unbiased second moment: neighbouring true biases can differ in sign (design H, seed
  1000, batches 8 / 9 on [0, 0.5]: +0.357 / -2.194), and both residuals of a pair share the segment's smoothed theta,
  so parity does not isolate their errors; the re-projection gives no second-order guarantee and none for the exact
  rule. The exact projection on 25 points per quarter can pick another branch near a tie (regression case in the
  checks: +1.400 against -0.043 on a fine grid).
- Reports: the stream line and JSON "alpha" add the alpha distribution of the batches that miss a quarter, fallback
  count, history size, tau^2, J, the share of negative (clipped) pair estimates, the running estimate's error
  (evaluation), the query filters' alphas and the share of window weights they change; JSON version "v4.3 screen",
  config v43 / alpha_rule. `calib/recall/summarize_v43.py` (new): the sweep tables (distance's MAE all / first /
  revisits, cov90, width; paired differences against K = 4 with 95% t intervals; alpha statistics); --add merges later
  sweeps of the same conditions and stops on another stream configuration or a duplicate row with other values.
- Code: calib/recall/alpha_rules.py (new), calib/recall/quick_theta_screen.py, calib/recall/summarize_v43.py (new),
  calib/recall/test_alpha_rules_v43.py (new). theta_fuse_pf.py, driver.py and every other module unchanged.
- Unchanged: a screen run without a rule computes, prints and writes exactly the v4.2 output (pinned digests computed
  with the code before v4.3; the v4.2 and v4.1 checks pass unchanged); every first-round rule gives its first-round
  numbers (18 pinned digests).
- Checks: test_alpha_rules_v43 (pinned outputs; alpha* as the minimum of the closed-form and of a simulated mean
  squared error with a mis-scaled likelihood; the linearised bias as the Gauss-Newton step; the exact bias against a
  brute-force argmin on both grids; the quadrature case; lam = 0; ORACLE flags; isolation from the truth, lam, the
  interval labels, segment flags and regime list; the dependence sets of every rule: later inputs and responses, the
  batch's own responses, earlier batches' query alphas (causality); the engine's parts; command line; the summary
  tool).
- Results (exploratory; `figs/recall/s02/v4.3/screen3/summary_r2.txt`, workdoc item 9): seeds 1000-1002 only, which
  are among the validation seeds (1000-1009) on which the fuser was tuned; 3 seeds give 2 degrees of freedom, and the
  273 paired intervals of the online rules are not corrected for multiplicity. alpha-pop-exact is post hoc (chosen
  after a look at seed 1000 in pw25), and the robust variant was chosen after its ps100 seed-1000 failure was known. No
  gain over K = 4 is significant. The derived optimum with the true bias beats K = 4 in every condition with a
  discrepancy (MAE all -9% to -38%) but, in five of six, by less than the first round's stronger bias oracle, which
  fits the shared-bias argument. Every linearised online rule (alpha-opt included) fails in pw25 (MAE all +0.21 to
  +0.23 against K = 4); alpha-pop-exact, alpha-pop-exact-s0, alpha-opt-exact and alpha-pop-exact-fine fail on ps100,
  seed 1000 (first visits 2.2 to 3.1 times K = 4's). Only alpha-pop-exact-rob and alpha-opt-exact-rob have no failing
  seed (per-seed MAE at most 1.18 times K = 4's), and neither beats K = 4 everywhere: alpha-pop-exact-rob is lower in
  six conditions for all queries (H a tie) and seven for first visits, and above K = 4 in pw25 (MAE all +0.0035
  +- 0.008); its cov90 at lam0 is 0.910 against 0.944 (nominal 0.9). The exact pair estimate is negative (clipped)
  for 0.01 to 0.04 of the batches that miss a quarter in H, wide and ps100, 0.18 to 0.19 in pw75, 0.23 in ps100pw75
  and 0.40 at lam0. K = 4 stays the default; alpha-pop-exact-rob is the candidate for a test on held-out seeds.

## v4.2 full, fresh seeds 30-39 (run 2026-12-13, summary 2026-12-15; no code change, code c9ded41)

- The six v4.2 full profiles (p42H, p42Hk, p42Hg, p42P, p42Pk, p42Pg) on test seeds 30-39, which no earlier run used;
  60 of 60 jobs per cell, no error (log figs/recall/logs/s02_v42f10.log, launcher s02_v42f10.cmd, auto-resume
  s02_v42f10_resume.cmd). Outputs figs/recall/s02/v4.2/full10/<cell> (meta/ and profile.json tracked), summary
  figs/recall/s02/v4.2/full10/summary (v42_streams.csv.gz not tracked).
- Commands:

      python -m calib.run_recall_multiregime --profile p42<C> --seeds 30 31 32 33 34 35 36 37 38 39 --workers 6 \
          --out_dir figs/recall/s02/v4.2/full10/<C>        # C in H Hk Hg P Pk Pg; again to resume
      python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full10/H Hg=figs/recall/s02/v4.2/full10/Hg \
          Hk=figs/recall/s02/v4.2/full10/Hk P=figs/recall/s02/v4.2/full10/P Pg=figs/recall/s02/v4.2/full10/Pg \
          Pk=figs/recall/s02/v4.2/full10/Pk --out figs/recall/s02/v4.2/full10/summary

- Headline (theta_err, subset all, tau sources pooled, 95% t interval over 10 seeds): ref k0 / k4 / kinf = H 0.131 /
  0.039 / 0.041, P 0.243 / 0.096 / 0.419 (P kinf: prior-only floor). ref k4 - k0: H -0.092 [-0.107, -0.076], P -0.147
  [-0.174, -0.120]; H ref k4 - kinf -0.003 [-0.007, +0.002] (rmse_f: kinf better by 0.016). ref - loc: k0 H -0.000,
  P +0.017; k4 H -0.019, P -0.040 (rev3 -0.053, -0.083).

## v4.3 screen, held-out seeds 1010-1019 (run 2026-12-16; no code change, code c9ded41)

- Question: does alpha-pop-exact-rob, chosen on seeds 1000-1002, beat K = 4 on seeds that neither the rule nor the
  fuser's settings used? Only these two kappas were run; 7 conditions, both phases, 1024 particles, source distance.
- Command: `bash figs/recall/logs/s02_v43_heldout.sh` (a finished condition is skipped), then
  `python -m calib.recall.summarize_v43 figs/recall/s02/v4.3/heldout10`. Outputs in that folder (summary.txt first).
- MAE all, rule - K = 4, mean [paired 95% t interval, 10 seeds], relative change, Holm-adjusted p over the seven
  conditions (the p values were computed from summary.json outside the summary tool):

      H          -0.0024 [-0.0042, -0.0006]   -7%   0.032
      pw75       -0.0035 [-0.0054, -0.0016]  -13%   0.012
      pw25       +0.0026 [+0.0011, +0.0040]   +5%   0.012   (worse)
      lam0       -0.0016 [-0.0022, -0.0009]   -7%   0.002
      wide       -0.0034 [-0.0058, -0.0010]   -9%   0.032
      ps100      -0.0292 [-0.0386, -0.0199]  -32%   0.0004
      ps100pw75  -0.0127 [-0.0217, -0.0038]  -24%   0.032

- First visits: lower on the mean in all seven, interval below 0 only in ps100 and lam0; single seeds reach 2.05 (wide)
  and 1.89 (ps100pw75) times K = 4's error. cov90: 0.916 to 0.977 (K = 4: 0.885 to 0.981).
- Screen only (known segment boundaries, sigma_eps equal to the true noise sd, no forecast): K = 4 stays the default.

## v4.4 screen: coverage by length, likelihood scale without the floor, generator options (2026-12-17; on top of v4.3)

- Purpose: the screen-side items of the plan of 2026-12-17, on validation seeds 1020-1022 (no earlier run used them):
  (1) weight a batch by the covered length of its input window instead of quarters reached / 4, and the fuser's
  likelihood scale s_t^2 without the floor sigma_eps^2 next to the floor; (2) noise levels (method told the true noise
  or left at 0.2), non-cyclic streams (theta* always increasing; no similar regime), long / short-term recurrence.
  Screen only (fast theta screen; no head, profile or full run uses it). Workdoc section "v4.4 screen".
- Options (all opt-in): `--kappa cov-len:K | cov-range:K | cov-range-adj:K` (alpha_t = c_t ** K; c_t = hi - lo of the
  design window, max(x) - min(x), min(1, (max(x) - min(x)) N / (N - 1)); 1 for c_t >= 1; not oracles; random numbers
  of every finite K); `--s2 floor | nofloor | nofloor-df` (s_t^2 = max(sigma_eps^2, min SSE / N), min SSE / N,
  min SSE / (N - 1); guard 1e-10, counted; `ParticleThetaFuser(s2_mode)`, default floor); `--sigma_eps X | true` (the
  fuser's sigma_eps and the mean-curve fit's sigma); `--v44` (query fields: segment, lag, visit kind, matched, true-curve
  distances; s_t^2 / noise variance report); MRConfig `partial_start = "uniform"`, `partial_width_range = [lo, hi]`,
  `a1_lo, a1_hi`, `noise_sd`, `trend = "stairs" | "ramp"`, `cycle = [P, R, G]` (repr=False; sid_extra "v44:..." when
  they change the stream). The v4.3 rules are refused with --s2 other than floor, --sigma_eps or v4.4 stream options.
- New: calib/recall/summarize_v44.py (per condition x kappa x s2: MAE per seed, then the mean and the between-seed 95%
  t interval (not paired); differences paired by seed: distance - flat, all - flat, variant - reference, short - long;
  splits first / revisit / short / long / n, sim / nosim (dtrue_all <= 0.45) in conditions without revisits,
  short_late / long_late (super-cycles after the first) in cycle conditions; match rate, false matches, s_t^2 report
  and cov alphas of the expected seeds; Holm within families, where all-zero tests leave and tests with bit-identical
  per-query inputs count once ("identical to X"), family sizes in every table; seed counts in cells with fewer seeds;
  a check that every job x seed of the jobs file has its JSON; the run settings (gate, particles, horizon, phases,
  sources, tuned settings) checked equal across every seed, variant and condition; query counts of the rows that come
  from the matched first visits or the paired seeds only; seeds.csv per seed; --compare A:B paired differences
  between conditions, refused unless both are the same streams (phase, t, n, theta*)), calib/recall/test_screen_v44.py,
  launcher figs/recall/logs/s02_v44_run.sh with s02_v44_{batch1, batch2_noise, batch2_noncyclic, batch2_cycle}.jobs.
- Notes for reading the results: cov-range-adj's cap min(1, .) also gives full batches weights below 1 (mean alpha
  about 0.94 at K = 4 on full windows); Ha5 / Pa5 are not paired with H / P (the a1 range changes the rejection
  sampling and with it the segment lengths); eps, beta, q, h and w_flat stay at their values tuned at noise 0.2 also
  when sigma_eps is told the truth; no_reuse separates phase-averaged curves, so a similar aligned window still exists
  for a third to over half of the segment starts (hence sim / nosim); in the cycle streams with drift the confusable
  partners share the drift sign but reflect independently, so their separation can shrink (seed 1022: 0.3 to 0.054).
- Commands: `bash figs/recall/logs/s02_v44_run.sh <batch>` (SEEDS in the script; a finished JSON is skipped), then
  `python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/<batch> --seeds 1020 1021 1022` (batch2_noise:
  add `--compare H_n0.1_sigtrue:H_n0.1_sig0.2 ...`).
- Unchanged: without a v4.4 option every stream, random number, table and JSON is the earlier one (twelve command
  lines against the code of 77df4d3: identical; the stored v4.3 held-out output reproduced for seed 1010; pinned
  digests of the v4.2 / v4.3 checks pass). cov-len:4 = kappa 4 bit for bit in design H with quarter-aligned windows.
- Code: quick_theta_screen.py, theta_fuse_pf.py (s2_mode, batch_scale; default path unchanged), multiregime.py
  (v4.4 fields and plans; defaults unchanged), summarize_v44.py (new), test_screen_v44.py (new). driver.py and the
  full runner unchanged.
- Results (validation seeds 1020-1022; theta MAE of the distance source; summaries in figs/recall/s02/v4.4/<batch>/summary;
  3 seeds, trends only):
  batch 1: covered length against quarters at K = 4: identical for quarter-aligned windows; uniform starts H 0.0584 -> 0.0423,
  P 0.1213 -> 0.1045; random widths H 0.0560 -> 0.0350, P 0.1034 -> 0.0768 (only the last survives Holm). No floor: changes
  of at most 0.0007. a1 = 5: H 0.0363 (flat 0.1386), P 0.1833 (flat 0.2690), 96% of the revisit queries matched.
  noise: H 0.0346 / 0.0438 / 0.0830 and P 0.0937 / 0.0937 / 0.0942 at noise 0.1 / 0.2 / 0.4 (sigma_eps true, floor); flat
  H 0.1076 / 0.1325 / 0.1851, P 0.1930 / 0.2007 / 0.2316. No floor: at most +0.0019.
  non-cyclic: increasing theta with 80 segments: distance 0.028 (H), 0.046 (P) against flat 0.091, 0.189 (a similar window,
  the segment just before, always exists). no_reuse: queries without a truly similar window are matched in 19-42% of the
  cases; distance - flat there -0.003, +0.012 (nr10 H, P), -0.007, -0.058 (nr18w H, P).
  cycle: distance - flat, after the first super-cycle: short lag -0.050 (H), -0.109 (P); long lag -0.070 (H), -0.094 (P);
  drift 2.5: short -0.047, -0.098; long -0.069, -0.098. Match rate at revisits 0.985 or more.

## v4.4 dim screen: dimension of theta and x, and real data (2026-12-17)

- Screen only, in its own files: calib/recall/dim_screen.py, dim_real.py, dim_summarize.py, test_dim_screen.py (no existing
  file changed). Workdoc section "v4.4 dim screen". Outputs figs/recall/s02/v4.4dim/ and v4.4dim_ess/ (particle check).
- Cases (dx, dtheta) = (1,1), (2,1), (2,2), (5,1), (5,2), (5,5), batches of 20 and 20 dx points; PlantSim: plant0 (drift
  example), plant1 (non-recurring control), plant1-replay (recurrence test, semi-synthetic). RCAM refused (theta = y - x
  on every row). Seeds 1020-1022; settings of v4o, alt e0.45, not retuned.
- Particles: query 65536 for dtheta >= 2, history 1024. At (5,5) history 1024 is adequate for distance but makes all
  worse by about 0.035. The history-4096 runs of the particle check (nofloor | mean, fixed, reset) are a sensitivity
  check only: they do not give the prespecified secondary comparison, which stays at history 1024 with that bias.
- Approximations (second review): Min SSE from 4 starts is a multistart approximation, not the grid minimum. Against
  64 starts on 150 evenly spaced batches per case (seed 1020, reset): identical at (2,2) and (5,2), fixed and grow;
  (5,5) fixed: 64 starts lower in 15.3% of the batches, relative excess of the 4-start value median 0, mean 0.5%, 95%
  quantile 3.0%, max 18.7%, above 2% in 5.3% and above 5% in 4.0% of the batches; (5,5) grow: lower in 2.7%, max 5.1%,
  above 2% in 1.3%; 128 starts never beat 64. The review's case ((5,5), seed 1020, fixed, reset, t = 540): 3.3938
  against 3.1180, s_t^2 8.8% too large. Effect on one 20-segment (5,5) fixed stream (seed 1020, reset, same random
  numbers, 64 starts patched in): variant floor | mean at revisits, MAE distance 0.1595 -> 0.1557, all 0.1639 ->
  0.1626, flat 0.2123 -> 0.2123, distance - flat -0.0528 -> -0.0566; over the 6 variants distance - flat moves by
  -0.0002 to -0.0039 (revisits and all queries), i.e. the 4-start search understates the gain slightly; (2,2) and
  (5,2) are unaffected. The float32 simulator in the particle likelihood at dtheta > 1 is not exact: it changes
  results very slightly (review: at (5,5), seed 1020, fixed, reset, t = 540, float64 changes 10 of the 65,536 final
  particles and the MAE by 3.3e-6). --horizon must stay <= m = 6 (a guard goes into the code after the runs). Killing
  only the supervising bash while its workers survive can duplicate unfinished jobs on restart.
- Fixed before the runs: primary = distance - flat at revisits, variant floor | mean; secondary = distance - all.
- Results (seeds 1020-1022; summary figs/recall/s02/v4.4dim/summary.md; 3 seeds, trends only). Revisits, floor | mean,
  theta MAE distance / all-always / flat, batch 20: (1,1) 0.030 / 0.049 / 0.100; (2,1) 0.069 / 0.082 / 0.139; (5,1)
  0.066 / 0.080 / 0.141; (2,2) 0.097 / 0.107 / 0.235; (5,2) 0.108 / 0.112 / 0.245; (5,5) 0.189 / 0.141 / 0.305 (match
  rate 0.76; batch 100: 0.081 / 0.064 / 0.165, match 0.87). distance - flat negative in all 11 cases (-0.027 to -0.138,
  every interval excludes 0; 3 survive Holm). At (5,5) distance is not better than all history: eps = 0.45 is too strict.
  PlantSim (minutes, floor): replay revisits distance - flat -0.073 [-0.088, -0.058], first visits +0.066; plant1 +0.082;
  plant0 revisits +0.085 (carry is the best learner there). Without the floor the replay gain is -0.029 (4-row batches).
  Particle check (fixed, reset, nofloor | mean, revisits): history 4096 instead of 1024 at (5,5): distance 0.202 -> 0.185,
  all-always 0.149 -> 0.139, flat 0.320 unchanged; (2,2), (5,2) change by at most 0.003. Query 16384 instead of 65536 at
  (5,5): flat 0.333 against 0.320, distance 0.200 against 0.202, so the flat prior is not fully converged at 65536 and the
  (5,5) gain over flat is, if anything, overstated; the ordering all-always < distance < flat is the same in every setting.

## v4.4 track: theta error through the whole segment, stage gain (2026-12-17; on top of v4.4 screen)

- Purpose: the gain of recall at the early, middle and late stage of a segment; the screen's queries stop at n = 3.
  Screen only. Workdoc section "v4.4 track".
- Option (opt-in, v4.4 runs only): `--track N_MAX [--track_freeze F]` of quick_theta_screen: estimate and |error| of
  distance, all, flat after every batch n = 1..min(length, N_MAX) of every segment with candidates. n <= F (default
  m = 6): the query at n (retrieval refreshed, as in the method's search phase); n > F: retrieval frozen at query F, its
  particles filtered on with the usual transition and its generator (common random numbers). JSON stream "track",
  config v44 track / track_freeze.
- New: calib/recall/plot_stage_gain.py (MAE / RMSE against n with between-seed t bands, gains distance - flat and
  distance - all paired by seed, segment counts, x axis to a third of the segments; stage table early 1-3, middle 4-8,
  late >= 9; PNG 200 dpi and PDF, curves.csv, stages.csv / .md), calib/recall/test_track_v44.py,
  figs/recall/logs/s02_v44_track.jobs (H, P, Ha5, Pa5 at cov-len:4 / floor, --track 20).
- Commands: `bash figs/recall/logs/s02_v44_run.sh track`, then `python -m calib.recall.plot_stage_gain --dir
  figs/recall/s02/v4.4/track --seeds 1020 1021 1022` (and summarize_v44 on the same folder for the queries).
- Unchanged: without --track every output is the earlier one (18 command lines against 64d6304 identical; pinned
  digests). Cost of --track 20: about 22-24 s a stream against 19.5 s (1024 particles, design H).
- Code: quick_theta_screen.py (track_segment, the keep argument of _query, flags), plot_stage_gain.py (new),
  test_track_v44.py (new). Launcher, driver.py and the full runner unchanged.
- Results (seeds 1020-1022, 1024 particles, revisits, theta MAE distance - flat; figs/recall/s02/v4.4/track/stage;
  3 seeds, trends only): H early -0.090 [-0.132, -0.047], middle -0.011 [-0.029, 0.007], late -0.001 [-0.003, 0.000];
  P early -0.109 [-0.163, -0.055], middle -0.021, late -0.005; Ha5 -0.110 / -0.007 / -0.000; Pa5 -0.093 / -0.013 / -0.004.
  The gain is in the first 3 batches. Notes: 40% of the middle-stage records (n = 7, 8) are after the freeze; the late stage
  pools records, so long segments weigh more (segment-equal weighting for H: -0.0013).
- Review: tables recomputed independently and identical; no truth or later data in a method; common random numbers after
  the freeze. Known test gaps (no result affected): the tests do not cover the source all, an unfired source, err after
  the freeze, segments shorter than F or longer than N_MAX, or --track_freeze other than m. --track N_MAX only needs
  N_MAX >= F (the module docstring's "m <= N_MAX" is too strict).

## v4.5: when to borrow (2026-12-17; borrow rules, screen only)

- Question: with few observations, when is history worth borrowing, which history, and how much.  Rules (all opt-in
  behind --borrow, constants fixed in advance, s2 = floor): original, strict:0.30, strict:0.20, accum:3, mix:log:0,
  mix:log:0.1, mix:logpt:0.1, mix:sq:0, mix:sq:0.1, pred, pred:nodelta, pred+mix, ugate:0.9; after the review also
  pred-chi:0.9 and pred-chi:0.9:sig (15 rules in borrow_rules.RULES_V45).  Shared formulas: calib/recall/borrow_rules.py.
- Dim screen, PlantSim streams (calib/recall/dim_borrow.py, dim_screen.py --borrow, dim_real.py --real_batch 20,
  dim_borrow_summarize.py, test_dim_borrow.py; launcher figs/recall/logs/s02_v45_real_run.sh, output
  figs/recall/s02/v4.5/real; workdoc "v4.5 borrow rules (PlantSim)"):
  - Streams: plant0 (drift example), plant1 (non-recurring control), plant1-replay (recurrence test, SEMI-SYNTHETIC) at 4
    rows per batch; 20-row control for plant1 (10 batches per level) and plant1-replay (redesigned: per level 6 + 4
    batches of 20, rows 0-119 then 120-199, each level visited twice, no row twice; with m = 6 only the 6-batch visit
    becomes history).  plant0 at 20 rows is not run (5-batch quarters: no candidate).  Seeds 1020-1022, horizon 6 (the
    rules with lambda at n = 4..6 too), history and query M = 1024, scaled mean curves, sources kept for reference.
  - Rules: the 15 of borrow_rules and accum-pool:3 (one mean curve on the pooled points of the aligned batches):
    --borrow all = 16.  pred-chi:0.9:sig uses sigma_fit^2 = 0.01, which is the fuser's s2 wherever the floor binds: the
    two pred-chi rules coincide at 0.56-0.87 of the queries and differ in decision or estimate at 0.36 (plant0) and
    0.23 (4-row replay) of the queries, never on the other streams (smoke, seed 1020).
  - Evaluation (never read by a rule; truth-scramble test): a truly similar window = a candidate window whose true
    curve (simulator at the true thetas, search points and scale) is within eps = 0.45, as the 1-D dtrue.  Mismatch
    rate proper = fired at queries without one (nosim), reported beside fired at first visits; on PlantSim they differ
    (plant1 levels 4-5 and 5-6 are 0.39 and 0.31 apart): the existing rule fires at 0.40 of the replay's first visits
    and at none of its nosim queries.  Accepted share of the candidates by true-distance bin (bins as 1-D).
  - Differences from the 1-D part that change what a rule means: pred's v = G C G^T / c^2 only (1-D adds the
    between-theta spread and the GP's conditional variance); the variance of pred's density is dominated by v here
    (median 0.11-0.15 at 4 rows, 0.03 at 20 rows, against s2 = 0.01) and by s2 in 1-D; mix "log" is untempered here
    (alpha = 1) and decisive (mix:log:0 lambda 0.02 with a wrong retained set at 20 rows and on plant1, 0.91-0.93 with
    a right one), tempered and weak in 1-D; lambda is in-sample with respect to the selection (both screens).
  - Default path: without --borrow the records are unchanged (pinned digest) except that --horizon > m = 6 is now
    refused and --real_batch other than 4 labels the stream [B<rows>] (new random numbers; 4-row streams unchanged).
  - Choices: pred uses the smoothed law of the candidate's aligned batch a + r, the mean curve's projected-process GP for
    d and v (scale c removed, Nystroem residual not in v), reference = the 301-point theta grid with the prior GP
    variance; pred weights without the 1e-4 floor (borrow_rules.pred_select).  The specification's third lambda of
    the hand example is 1/61 = 0.0164, not 0.0159.  mix:log:0 = one filter with w_flat 0.51 in expectation: checked,
    mean |difference| 0.009 min = the Monte Carlo scale.
  - Intervals: plant0 and plant1 fixed data (means only); replay over replay orders.
  - ugate:0.9 never fires on PlantSim (smoke): independent draws of the two curves inflate D^2 by 0.78 (4 rows) and
    0.32 (20 rows) > eps^2 = 0.2025.
  - Checks: python -m calib.recall.test_dim_borrow (62, about 20 s): pred / pred-chi / pred-chi:sig against brute force
    inside a run, truth scramble, lambda and the mix estimate recomputed from the filters' particle sets, accum-pool:3
    by hand, ugate from the stored draws, the truth flag, default unchanged, the 20-row designs, the summary.
  - Commands: `bash figs/recall/logs/s02_v45_real_run.sh` (refuses to start until dim_screen.py / dim_real.py have the
    v4.5 changes), then `python -m calib.recall.dim_borrow_summarize --dir figs/recall/s02/v4.5/real --seeds 1020 1021
    1022 --out figs/recall/s02/v4.5/real/summary.md`.
  - Time per stream with all 16 rules (one process): 14-50 s; the 15 streams take about 7 min of CPU.
- 1-D fast screen (calib/recall/quick_theta_screen.py --borrow, on top of v4.4; workdoc "v4.5 borrow rules (screen)"):
  - Option (opt-in, v4.4 runs): `--borrow RULE ...` `[--borrow_horizon H]` (default 6): every rule on the same queries
    n = 1..min(length, H) with common random numbers; JSON stream "borrow", config v44 borrow / borrow_horizon /
    borrow_dtrue_bins. Rules as above (no accum-pool) and, added after the review (in borrow_rules.RULES_V45, 15
    rules): pred-chi:0.9, pred's S for the ranking and weights, acceptance iff the responsibility-weighted
    chi-square statistic sum_r sum_i rho_ri z_ri(a) <= the 0.9 quantile of chi2(N_tot) (borrow_rules.pred_chi_quad /
    pred_chi, pred_chi_accept, pred_select_ok); pred-chi:0.9:sig, the same with the mean-curve fit's noise variance
    sigma_fit^2 (0.04) in place of the fuser's s2 in the density, S and the statistic (parse_rule sig = True; chosen
    after looking at the acceptance shares of one 40-segment stream of validation seed 1021: not blind).
  - New: calib/recall/borrow_rules.py (shared rule arithmetic), summarize_v45.py, test_borrow_rules.py,
    test_borrow_v45.py, figs/recall/logs/s02_v45_borrow.jobs (H, P, H_nr10, P_nr10, H_nr18w, P_nr18w at cov-len:4 /
    floor, the 15 rules). The launcher s02_v44_run.sh gained an opt-in V44_JOBS (default unchanged; refused without
    V44_OUT).
  - Specification notes: as above (1/61; w_flat 0.51, checked: 0.0033 against 0.0114 between that filter and
    original); pred's d_a, v_a are the theta-marginal posterior of the mean-curve fit's discrepancy (between-theta
    variance included), not conditional on the particle's theta; ugate draws use the Cholesky factor of C + 1e-12 I.
  - Review notes (before the run): mix:logpt:0.1, hence pred+mix, is close to a fixed 50/50 average in 1-D (lambda
    0.51-0.53 with a right or a wrong retained set); mix:log:0 separates weakly (0.83 wrong, 0.92 right); lambda is
    in-sample with respect to the selection (chosen and replayed on batches tau..t, no later data); pred's reference
    is lenient (it accepts 77-100% / 36-69% / 17-46% / 3-35% of the candidates at true distance 0.45-0.7 / 0.7-1.0 /
    1.0-1.5 / > 1.5, the existing rule 5-24% / 0.5-8% / 0.3-4% / 0-3%), and where pred helps without a similar window an
    unconditional population prior does about as well. pred-chi:0.9 as specified is more lenient still (seed 1021,
    40 segments: 0.84 / 0.61 / 0.43 / 0.18 against pred's 0.74 / 0.37 / 0.18 / 0.06): the fuser's s2 already absorbs
    the discrepancy (median 0.30 against the noise variance 0.04) and d_a, v_a model it again. pred-chi:0.9:sig
    (seed 1020 H job, n <= 3): 0.72 / 0.30 / 0.21 / 0.12 / 0.08 at <= 0.45 / 0.45-0.7 / 0.7-1.0 / 1.0-1.5 / > 1.5
    (pred-chi:0.9 0.99 / 0.89 / 0.77 / 0.45 / 0.27, pred 0.98 / 0.83 / 0.56 / 0.18 / 0.12, original 0.37 / 0.07 /
    0.02 / 0.01 / 0.002); its test rejects 0.10 of batches drawn from its own model (three real candidates).
  - Summary: per rule MAE, rule - original / - flat / - pop-fallback (the population comparator of the steps, n <= 3)
    with paired intervals; primary table nosim | rev, a first-visit table, "beats local at nosim in k of 3 seeds";
    mismatch and match rates; lambda by n and split and with a right / wrong retained set; the pred diagnostic; the
    accepted share by true distance.
  - Commands: `V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs V44_OUT=figs/recall/s02/v4.5/borrow
    V44_LOG=figs/recall/logs/s02_v45_borrow.log V44_P=4 bash figs/recall/logs/s02_v44_run.sh borrow`, then
    `python -m calib.recall.summarize_v45 --dir figs/recall/s02/v4.5/borrow --seeds 1020 1021 1022`.
  - Unchanged: without --borrow every output is the earlier one (18 command lines identical; pinned digests).
  - Cost (one process, 1024 particles, the 15 rules): design H 129-130 s a stream (112 s with 14 rules, 161-171 s
    with 13 rules; the machine's load differed) against 19.5 s without; P_nr18w 11-12 s. The batch: about 30-40
    minutes of one core.
- Results: none yet.

### Results (validation seeds 1020-1022, run 2026-12-17; trends only, 3 seeds)

x dimension 10 and 20 (`figs/recall/s02/v4.4dimx/summary.md`, launcher `figs/recall/logs/s02_v44dimx_run.sh`, same code as the v4.4 dim screen). theta MAE at revisits, distance / all-always / flat, and the share of revisit queries with a match:

| (d_x, d_theta) | batch | distance | all-always | flat | distance - flat [95% t] | match |
|---|---|---|---|---|---|---|
| (10, 1) | 20 | 0.086 | 0.091 | 0.150 | -0.063 [-0.091, -0.035] | 0.98 |
| (20, 1) | 20 | 0.093 | 0.092 | 0.158 | -0.065 [-0.124, -0.006] | 0.99 |
| (10, 1) | 200 | 0.034 | 0.037 | 0.049 | -0.016 [-0.028, -0.003] | 0.99 |
| (20, 1) | 400 | 0.050 | 0.050 | 0.062 | -0.012 [-0.030, +0.006] | 0.98 |
| (10, 4) | 20 | 0.170 | 0.136 | 0.295 | -0.126 [-0.183, -0.068] | 0.77 |
| (20, 5) | 20 | 0.208 | 0.178 | 0.314 | -0.105 [-0.171, -0.039] | 0.86 |

None of the six survives Holm at 3 seeds (smallest adjusted p 0.063). The picture of the v4.4 dim screen holds at d_x 10 and 20: the gain over flat stays, and at d_theta 4 and 5 all-always is better than distance.

v4.5 borrow rules, 1-D screen (`figs/recall/s02/v4.5/borrow/summary/tables.md`), theta MAE at n = 1..3:

| rule | H nosim | H rev | P nosim | P rev | H_nr10 | P_nr10 | H_nr18w | P_nr18w | fired at nosim (H / P) |
|---|---|---|---|---|---|---|---|---|---|
| local (flat) | 0.236 | 0.126 | 0.202 | 0.193 | 0.132 | 0.233 | 0.130 | 0.341 | - |
| pop-fallback | 0.156 | 0.037 | 0.267 | 0.084 | 0.131 | 0.171 | 0.137 | 0.296 | - |
| original | 0.189 | 0.036 | 0.215 | 0.085 | 0.129 | 0.245 | 0.123 | 0.284 | 0.17 / 0.34 |
| strict:0.30 | 0.236 | 0.042 | 0.213 | 0.087 | 0.128 | 0.246 | 0.132 | 0.330 | 0.00 / 0.19 |
| strict:0.20 | 0.236 | 0.061 | 0.197 | 0.103 | 0.129 | 0.239 | 0.133 | 0.342 | 0.00 / 0.07 |
| accum:3 | 0.237 | 0.113 | 0.209 | 0.175 | 0.133 | 0.233 | 0.129 | 0.342 | 0.03 / 0.09 |
| mix:log:0 | 0.223 | 0.054 | 0.206 | 0.096 | 0.126 | 0.236 | 0.121 | 0.306 | as original |
| mix:sq:0 | 0.209 | 0.060 | 0.201 | 0.096 | 0.128 | 0.234 | 0.123 | 0.308 | as original |
| mix:logpt:0.1 | 0.212 | 0.076 | 0.201 | 0.121 | 0.126 | 0.236 | 0.122 | 0.305 | as original |
| pred | 0.151 | 0.027 | 0.279 | 0.110 | 0.128 | 0.178 | 0.118 | 0.271 | 0.74 / 0.90 |
| pred:nodelta | 0.220 | 0.068 | 0.209 | 0.135 | 0.134 | 0.159 | 0.126 | 0.308 | 0.22 / 0.42 |
| pred+mix | 0.173 | 0.071 | 0.204 | 0.129 | 0.116 | 0.195 | 0.115 | 0.272 | as pred |
| pred-chi:0.9 | 0.155 | 0.027 | 0.274 | 0.110 | 0.128 | 0.174 | 0.129 | 0.289 | 0.95 / 0.98 |
| pred-chi:0.9:sig | 0.178 | 0.026 | 0.273 | 0.113 | 0.124 | 0.230 | 0.128 | 0.410 | 0.65 / 0.98 |
| ugate:0.9 | 0.236 | 0.109 | 0.202 | 0.193 | 0.132 | 0.233 | 0.130 | 0.341 | 0.00 / 0.00 |

Reading: (1) no rule beats original at revisits by more than 0.011 (pred, H) and every lambda rule costs 0.018 to 0.040 there; (2) at nosim queries the intervals of all differences from original contain 0 in most cells (3 seeds, few nosim queries); (3) pred and pred-chi borrow at 74 to 100 % of the nosim queries, so they behave as an always-on informative prior: close to pop-fallback everywhere (within 0.03), good where pop-fallback is good (H, P_nr10), bad where it is bad (P nosim 0.279 against local 0.202); (4) strict, accum and ugate fall back to local and lose most of the revisit gain (ugate all of it at P); (5) pred+mix is the most even rule at nosim (never worse than local by more than 0.002) at the price of 0.035 to 0.044 at revisits.

v4.5 borrow rules, PlantSim (`figs/recall/s02/v4.5/real/summary.md`), theta MAE in minutes at n <= 3:

| rule | replay 4 rows, rev | replay 4 rows, first | plant1 4 rows | replay 20 rows, rev | replay 20 rows, first | plant1 20 rows |
|---|---|---|---|---|---|---|
| flat | 0.582 | 0.703 | 0.489 | 0.466 | 0.566 | 0.478 |
| original | 0.510 | 0.769 | 0.571 | 0.508 | 0.566 | 0.486 |
| strict:0.20 | 0.528 | 0.703 | 0.504 | 0.511 | 0.566 | 0.478 |
| accum:3 | 0.560 | 0.699 | 0.486 | 0.474 | 0.567 | 0.480 |
| mix:log:0 | 0.506 | 0.704 | 0.492 | 0.500 | 0.566 | 0.478 |
| mix:sq:0 | 0.509 | 0.768 | 0.569 | 0.508 | 0.564 | 0.486 |
| pred | 0.530 | 0.770 | 0.569 | 0.508 | 0.566 | 0.486 |
| pred:nodelta | 0.512 | 0.703 | 0.493 | 0.508 | 0.566 | 0.478 |
| pred+mix | 0.525 | 0.720 | 0.515 | 0.487 | 0.565 | 0.482 |
| ugate:0.9 | 0.582 | 0.703 | 0.489 | 0.466 | 0.566 | 0.478 |

Reading: at 4 rows mix:log:0 keeps the revisit gain of original (0.506 against 0.510) and removes its first-visit loss (0.704 against 0.769, flat 0.703; plant1 0.492 against 0.571, flat 0.489); the squared-error update does not (lambda moves too little). At 20 rows per batch the recall estimate is WORSE than flat at revisits (0.508 against 0.466) and no rule beats flat: with 20 rows the local estimate needs no history. The 4-row replay's first-visit matches of original are to levels whose simulator curves are within eps (mismatch rate by the truth flag 0.02), so its first-visit loss is a loss from borrowing a truly similar curve with a different theta. ugate never fires.

Run interruptions of 2026-12-17 (18:37, 21:31, 22:57): the launcher opened a visible console window whose closing kills the run; later launches are hidden (ShowWindow 0) and wrapped in `figs/recall/logs/s02_v45_night.sh`, which repeats each step until every job has its JSON.

## v5.1 = state of 2026-12-17 (tag `recall-v5.1`; a name for the state, no code change)

v5.1 names everything up to and including the v4.5 borrow rules: v4.4 screen, v4.4 dim screen (with x dimension 10 and 20), v4.4 track, v4.5 borrow rules (1-D screen and PlantSim) with their results on validation seeds 1020-1022. Earlier entries keep their names (v4.4, v4.5); from here on rounds are numbered v5.x.

Review state at the tag: v4.4 code reviewed twice; v4.5 reviewed once; the v4.5 follow-ups (`pred-chi:0.9`, `pred-chi:0.9:sig`, PlantSim truth flag and tables) NOT yet reviewed (review started 2026-12-17 night); all test suites pass.

Round in progress after the tag, **v5.2** (negative transfer and credibility; written as "v4.6" in the first draft of the spec): projected adaptive mixture `pmix`, soft gate with local as a candidate `sgate`, baselines (original, flat, pooled, matched, last, fixed mixture grid, log-score mixture, oracle), metrics (early revisit / first-visit theta MAE, overall MAE, early forecast RMSE, negative transfer rate, false recall rate), seed as the unit of inference with paired t and exact sign-flip p, validation seeds 1020-1024. No v5.2 code is in the tag.

To continue on another machine: `git fetch <fork> recall-experiments --tags; git checkout recall-experiments; git pull`. Raw JSON outputs are not in the repository (summaries are); a run on another machine regenerates them (all launchers skip finished JSONs and are deterministic per seed). PlantSim needs the PlantSim data files of the repository as for the v4.4 dim screen. The v4.5 commands: 1-D `V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs V44_OUT=figs/recall/s02/v4.5/borrow V44_LOG=figs/recall/logs/s02_v45_borrow.log V44_P=<workers> bash figs/recall/logs/s02_v44_run.sh borrow`, then `python -m calib.recall.summarize_v45 --dir figs/recall/s02/v4.5/borrow --seeds 1020 1021 1022`; PlantSim `bash figs/recall/logs/s02_v45_real_run.sh`, then `python -m calib.recall.dim_borrow_summarize --dir figs/recall/s02/v4.5/real --seeds 1020 1021 1022 --out figs/recall/s02/v4.5/real/summary.md`. The launchers call `.venv/Scripts/python`; on the Mac the shim written by `setup_env.sh` (docs/notes/mac_setup.md) provides that path, and long runs go through `tools/mac/job.sh`.

## Mac support (2026-12-18, no experiment change)

- New: tools/mac/ (setup_env.sh, job.sh detached runs + LaunchAgent auto-resume at login, nosleep.sh for lid-closed runs,
  smoke.sh, bin/xargs shim for BSD xargs), docs/notes/mac_setup.md, .gitattributes (LF for tools/mac).
- Changed: calib/run_recall_multiregime.py `_peak_rss_mb` reads ru_maxrss as bytes on macOS (diagnostic only).
- Existing launchers in figs/recall/logs/ are unchanged; on the Mac they run through the `.venv/Scripts/python` shim.
- Pinned-digest tests (test_alpha_rules_v43, test_recall_v41g, test_theta_gate_v42::test_defaults) fail on the Mac and on
  Linux x86 because float bits differ across platforms; smoke.sh leaves them out.

## Second review of the v4.5 follow-ups (2026-12-20, code at tag `recall-v5.1`; no code change)

pred-chi, pred-chi:sig, the PlantSim truth flag, the summary tables and the 20-row replay design, the part the v5.1 entry lists
as not yet reviewed: no code bug. All published tables recompute from the JSONs. Corrections to the v4.5 text above, which is
left as written:

- 20-row replay, "recall is WORSE than flat" (0.508 against 0.466): the whole excess comes from ONE level, theta* = 5 min
  (flat 0.382, recall 0.675); levels 1-5 together give flat 0.482, recall 0.474. Over the 6 levels the mean difference has
  t = 0.82. At that level theta is weakly identified and the only history entrance batch is an outlier (smoothed mean 1.25 min
  too low). The other errors are mostly emulator bias that history and current data share, which no borrowing can remove.
- Every seed interval on plant1-replay is over replay orders of the same 18 revisit queries: it measures order and particle
  noise, not data variability.
- Reading (4): strict:0.30 keeps almost all of the revisit gain (H 0.042, P 0.087) and strict:0.20 about 73-83%; only accum:3 and
  ugate lose most of it. Reading (3) does not hold for pred-chi:0.9:sig (P_nr18w 0.410 against pop-fallback 0.296). Reading (1):
  at P the revisit cost of the lambda rules is 0.011 to 0.044.
- In the 1-D table the columns H_nr10, P_nr10, H_nr18w and P_nr18w are the nosim split.
- "All test suites pass" and "deterministic per seed" hold per machine: the pinned digests fail on the Mac (float differences of
  about 1e-8), which also stops test_dim_borrow at check 16 of 62; with the digest bypassed the other 61 pass.

## v5.2: negative transfer and credibility (2026-12-20; on top of v5.1, branch `recall-v5.2`; screens only)

Specification, written before the runs: docs/notes/v52_spec.md. Opt-in through `--borrow v52`; nothing else changes.

- New files: `calib/recall/borrow_v52.py`, `summarize_v52.py`, tests `test_borrow_v52.py`, `test_dim_borrow_v52.py`,
  `test_summarize_v52.py`; launchers `figs/recall/logs/s02_v52.jobs`, `s02_v52_real_run.sh`, `s02_v52_real_M8192.sh`.
- Changed: `borrow_rules.py` (rule kinds flat, pooled, last, wflat, pmix, sgate, the two oracles; log odds accumulated directly, so
  mix:log:0 no longer sticks at 0 or 1), `quick_theta_screen.py`, `dim_borrow.py`, `dim_screen.py`, `s02_v44_run.sh` (a failed job
  is logged MISSING and gives exit code 1).
- Reviews: internal code review of each part, external design review (6 changes, all adopted before the runs), external code
  review (5 findings, all fixed and re-reviewed). The mix:log:0 fix moves its estimates by at most 2e-13 on development seeds at
  full size; the validation runs predate it and were not repeated.

Commands (Mac; validation, then fresh with seeds 1030 1031 1032 in both variables):
`V44_JOBS=figs/recall/logs/s02_v52.jobs V44_OUT=figs/recall/s02/v5.2/borrow V44_LOG=figs/recall/logs/s02_v52.log V44_SEEDS="1020 1021 1022" V44_P=4 bash figs/recall/logs/s02_v44_run.sh borrow`;
`BRPC_V52_SEEDS="1020 1021 1022" bash figs/recall/logs/s02_v52_real_run.sh`; then `python -m calib.recall.summarize_v52` with
`--choose` (validation) or `--frozen figs/recall/s02/v5.2/choice/frozen.json` (fresh).

### Results (fresh seeds 1030-1032; tables `figs/recall/s02/v5.2/fresh/tables.md`; screening evidence, 3 seeds)

Frozen on seeds 1020-1022: W = wflat:0.1, challenger = sgate:8. Verdict of the challenger on the fresh seeds:
**(a) PASS 12/12, (b) FAIL (3/4, plant1-replay 20 rows), (c) FAIL (score 0.7876 against 0.7820). No success claim.**

Early MAE (n <= 3), revisits / first visits (1-D theta units, PlantSim minutes):

| setting | flat | original | wflat:0.1 | sgate:8 |
|---|---|---|---|---|
| H | 0.104 / 0.130 | 0.028 / 0.093 | 0.030 / 0.091 | 0.039 / 0.092 |
| P | 0.181 / 0.152 | 0.071 / 0.121 | 0.070 / 0.120 | 0.082 / 0.114 |
| replay 4 rows | 0.583 / 0.830 | 0.511 / 0.917 | 0.513 / 0.840 | 0.513 / 0.823 |
| plant1 4 rows | - / 0.483 | - / 0.571 | - / 0.497 | - / 0.484 |
| replay 20 rows | 0.467 / 0.658 | 0.509 / 0.655 | 0.509 / 0.658 | 0.489 / 0.658 |
| plant1 20 rows | - / 0.478 | - / 0.453 | - / 0.476 | - / 0.478 |
| score, all 12 settings | 1.000 | 0.795 | 0.782 | 0.788 |

1. The first-visit loss of original on PlantSim at 4 rows (replay +10 %, plant1 +18 %) is removed by sgate:8 (ratios 0.991, 1.002) and
   mostly by wflat:0.1 (1.012, 1.029), with the revisit gain at 4 rows kept. In 1-D original had no first-visit loss on average.
2. No adaptive rule beats the fixed weight: sgate:8 has the larger score on 2 of 3 fresh seeds and on the validation seeds; it costs
   about 0.01 at 1-D revisits on every seed.
3. 20-row replay: every borrowing rule is worse than flat at revisits (see the second review above: one level drives it).
4. H1 holds: mix:log:0 and wflat:0.51 agree in every 1-D, PlantSim cell within 0.0005 of early MAE at cov-len:4.
5. pmix: the loss difference does track the error difference (Spearman 0.65 to 0.94 early), but on PlantSim pmix:4 equals original,
   loss at first visits included (lambda near 1 where it fires on the replay).
6. Post hoc, not a claim: wflat:0.25 meets (a) 12/12 on both seed sets, (b) 3/4, score 0.7888 (wflat:0.1: (a) 11/12 on both).
7. 8192 query particles (validation seeds): the first-visit loss of original at 4 rows stays (plant1 0.567 against 0.486), so it is
   not particle noise.

Limits: 3 seeds (smallest sign-flip p 0.25); the forecast metric is theta-only; plant1 is one fixed data set, its seeds change only
particles; replay seeds change only the order of the same rows; the fresh seeds are not new PlantSim data. sgate always borrows a
little, so its firing rate at nosim is 1 by construction: read its prior history mass (at most 0.55) instead.

## v5.3: row redraws and calibration, PlantSim (2026-12-20; diagnostic on top of v5.2, no new rule)

Specification with 11 amendments: docs/notes/v53_spec.md. New: `--row_split`, `--split_id`, `--response`, `--calib` in `dim_screen.py` (code in `dim_real.py`,
`dim_borrow.py`), `summarize_v53.py`, `test_v53.py`, launcher `figs/recall/logs/s03_v53_run.sh`. Defaults are number for number v5.2.
Run: `bash tools/mac/job.sh start v53 -- bash figs/recall/logs/s03_v53_run.sh` (213 runs, about 12 minutes), then `python -m calib.recall.summarize_v53`.
Reviews: internal review (no fault in the data; readings 6-9 amended before the runs), external review (no blocker; tolerance, completeness and settings
checks, wording: amendments 10-11, made before any result was read), re-reviewed.

Results (`figs/recall/s03/v5.3/tables.md`; seeds 1040-1042, 10 splits each; redraws of one physical data set, screening evidence):

1. 20-row replay, Q1: **not structural**. Excess of original over flat at revisits: original split +0.042 min in every seed; 30 redraws -0.035 on average (seeds -0.016,
   -0.023, -0.066; > 0 in 27 % of the splits). The original split ranks 2, 2, 1 of 11 by harm. t interval [-0.102, +0.032]: no established gain either.
   Source at 5 min: both / undecided (E0 +0.293; history redrawn +0.082; revisit redrawn +0.107).
2. 4-row replay: original's revisit gain holds in 30 of 30 redraws (-0.117 min, 17 % of flat's error; wflat:0.1 -0.115, wflat:0.25 -0.110, sgate:8 -0.105).
3. First visits, plant1 4 rows, MAE / flat: original 1.262, wflat:0.1 1.087, wflat:0.25 1.038, sgate:8 1.022, wflat:0.5 1.016. The v5.2 statement that sgate:8 (1.002) and
   mostly wflat:0.1 (1.029) remove this loss was too favourable: it is reduced, not removed, and only w = 0.5 is inside 1.02 here.
4. Q4: wflat:0.25 over wflat:0.1 (4 against 3 of 5 conditions; sgate:8 3). Not a success claim; v5.2's verdict stands.
5. Q3 (theta* < 30), coverage of the 95 % intervals, real / emulator-generated responses: original's posterior 0.78 / 0.97, flat 0.85 / 0.97, entrance laws 0.87 / 0.97.
   Reading: consistent with emulator mismatch making the posteriors overconfident. With real responses the entrance means are 0.14 to 0.70 min too low at 5 to 25 min
   (a shared bias), with emulator responses within 0.09 min. Emu also changes the noise, so this is not proof of a single cause.
Open: independent PlantSim rows (needs new simulator output); no discrepancy term is in the theta filter, the natural place to act on 5.

## v5.4: frozen emulator intercept, WITHDRAWN before evaluation (2026-12-20)
Specification and the reason for withdrawal: docs/notes/v54_spec.md; the two consultations: docs/notes/astra_consults.md (5, 6). In short: the
intercept estimable from the 24 simulator rows in the box (+0.022, SE 0.021) cannot be told from zero, and the emulator's bias has opposite projection
on theta at low and high levels, so a constant correction would trade a gain at 15-30 min for a loss at 5-10 min. No run on the evaluation seeds. The
code is on the branch, off by default. Next: new PlantSim output (at least 3600 rows) to test one frozen theta-dependent correction; until then the
calibration limitation (coverage 0.78-0.87 at theta* < 30) is reported as it is.

## v5.5 (2026-12-20): cross-fitted theta-dependent emulator correction (PlantSim) - dropped by its readings
Spec docs/notes/v55_spec.md (consultation 7), code 9e15121 (reviews: independent, consultation 9), 900 runs, seeds 1050-1052 x 10 splits,
figs/recall/s05/v5.5/{tables.md, summary.json}. a from 20 labelled rows per upper level: +0.011 to +0.019 (y units) per held-out version, all > 0.
Primary (leave one level out), rule wflat:0.25: verdict **drop; defer the data request** (K2 and K6 fail).
- K1 B3 coverage 0.821 -> 0.901 (pass); K3 B3 early MAE 0.517 -> 0.373 min (-28 %, pass); K4 synthetic controls unharmed (pass); K5 revisit gain kept (pass);
  K7 no level harmed (15-30 min early MAE -0.13 to -0.28 min in B3 and B5).
- K2 B3 |mean PIT - 0.5| 0.307 -> 0.192, needed <= 0.154 (fail): bias at 25 / 30 min only partly removed (-0.70 -> -0.42, -1.04 -> -0.77 min).
- K6 B7 (plant1) first-visit ratio 1.070 -> 1.092, change 0.0225 > 0.02 (fail by 0.0025); sgate:8 would have passed (0.010).
Predicted and realised bias changes agree (e.g. 20 min +0.293 / +0.294). Secondary assembly reads the same.
Reading: the correction transfers to held-out levels and fixes most of the 15-20 min bias, but not enough at 25-30 min, and the plant1 first-visit loss
(the eps issue, v5.6) grows slightly.

## v5.6 (2026-12-20): retrieval threshold eps 0.20 - dropped by its readings
Spec docs/notes/v56_spec.md (consultation 8), code 93d8145 (reviews: independent, consultation 10), 408 runs, seeds 1060-1062, figs/recall/s06/v5.6/{tables.md, summary.json}.
Primary (0.20, 0.25): **drop** (reading 1 fails on P4, reading 2 fails on R20). eps 0.45 stays.
- P4 (plant1, 4 rows) first ratio: flat 1, (0.45, 0.02) 1.281, (0.45, 0.25) 1.043, (0.20, 0.25) 1.021 (limit 1.02), (0.15, 0.25) 1.005.
- R4 first ratio 1.001 (0.45, 0.25: 1.037); revisit gain 0.100 (original 0.115).
- R20 revisit gain 0.023 against the original's 0.041 (needed 0.027): at 20 rows 0.20 rejects much same-level history, as consultation 8 warned.
- 1-D: 0.20 loses much of the gain (eight-setting mean early ratio 0.754 against 0.553 for (0.45, 0.25)); e.g. stairs80 first ratio 0.29 -> 0.58.
Reading: a single constant eps cannot serve 4-row and 20-row PlantSim batches and the 1-D settings at once; the threshold should depend on the evidence in the batch.

## v5.7 (2026-12-21): rising theta-dependent correction, noise-based shrinkage - dropped by its readings (K6 only)
Spec docs/notes/v57_spec.md (consultation 11), code ecde298 (reviews: independent, consultation 13), 900 runs, seeds 1070-1072, figs/recall/s07/v5.7/{tables.md, summary.json}.
Verdict **drop; defer the data request**: K1-K5 and K7 pass, K6 fails (B5 first-ratio change +0.033, B7 +0.021, limit 0.02). Per the spec this closes the correction
programme on the existing PlantSim rows.
- B3 coverage 0.841 -> 0.906; |mean PIT - 0.5| 0.289 -> 0.110 (limit 0.144, pass, unlike v5.5); early MAE 0.505 -> 0.282 min (-44 %); 25 min early MAE 0.698 -> 0.147.
- Per-level cancellation (mean over 5-25 min of |level PIT - 0.5|) 0.300 -> 0.151; 20 min now over-corrected (PIT 0.83 -> 0.38).
- K6: B7's ratio change is 78 % the shrinking flat denominator (flat first MAE 0.581 -> 0.389); B5's is mostly a real rise of the first-visit excess of wflat:0.25 over
  flat (+0.010 -> +0.022 min): with the bias removed, wrong borrowing at first visits costs relatively more. That is the retrieval problem v5.8 addresses.

## v5.8 (2026-12-21): predictive-evidence veto on borrowing - KEPT for PlantSim (all four readings); 1-D adoption no
Spec docs/notes/v58_spec.md (consultation 12, amendments 1-2), code 116b921 (reviews: independent, consultation 14), 204 runs, seeds 1080-1082,
figs/recall/s08/v5.8/{tables.md, summary.json}. Veto = original (eps 0.45, W 0.25) iff fired and mix:log:0's lambda > 1/3 (posterior history mass > 1/2), else flat.
- Readings 1-4 pass: first ratios R4 1.000, R20 1.000, P4 0.999, P20 1.000; revisit gain R4 0.099 (limit 0.071), R20 0.032 (0.028); reading 3 R4/P4 mean 0.999 against
  (0.45, 0.25)'s 1.026, lower in 3 of 3 seeds; coverage R4 0.931, R20 0.833 (limits 0.911, 0.814).
- Separation: R4 early queries with history, veto borrows at 0 / 201 first visits and 1617 / 1620 revisits; sgate:8's lambda ~0.52 at both, pmix:1's ~1 at both.
- Caveat: 97 % of reading 3's improvement comes from theta* = 30 (91 % from its first batch); with 30 min excluded the margin is +0.0015 (diagnostic).
- 1-D: readings 1-2 pass in all settings, but the eight-setting mean early ratio 0.5835 is not below (0.45, 0.25)'s 0.5788: veto for PlantSim only.
Screening evidence (reused PlantSim rows, 3 seeds).

## v5.9 (2026-12-21): calibration audit of the 1-D recall prior (eps 0.45, W 0.25) - no calibration claim (readings 1, 2 fail; 3 passes)
Spec docs/notes/v59_spec.md (consultation 16), code 95f6b82 (+ summary-only fixes after consultation 17), 48 runs, seeds 1100-1102, figs/recall/s09/v5.9/{tables.md, summary.json}.
Early (n <= 3) central 90 % intervals, eight settings equally weighted:
- (0.45, 0.25): coverage 0.949, below-tail 0.044, above-tail 0.007 (reading 1 fails: too much coverage, no upper misses; 0 of 3 seeds). Reading 2: 19 / 26 conditions
  (over-coverage in H rev, H_nr10, stairs; below-side imbalance in P first, P_nr10, P_nr18w). Reading 3 passes: width 0.645 vs flat 1.245, score 0.757 vs 1.370 (3 of 3 seeds).
- flat: coverage 0.978, tails 0.017 / 0.005: the common filter over-covers; recall's over-coverage and missing upper tail are shared with flat.
- Where it fires (paired with flat on the same queries): below - above +0.045 above flat's: borrowing adds misses below (estimates too high).
- (0.45, 0.02): coverage 0.920 but below 0.068 / above 0.013; n = 1 first visits 0.843.
- n = 4..6: all rules 0.957-0.965, above-tail ~0.001: the over-coverage and one-sided misses persist after the first batches.
Reading: intervals are useful (half flat's width, score -45 %) but not calibrated: too wide overall (from the shared filter) and one-sided (truth almost never above).

## v5.10 (2026-12-21): explanatory audit of v5.9's over-coverage and one-sided misses - all three explanatory readings met
Spec docs/notes/v510_spec.md (consultation 18), code 26c2b4b (reviews: independent, consultation 19; reporting fixes after), 120 runs, seeds 1110-1112,
figs/recall/s10/v5.10/{tables.md, summary.json}.
- Tempering (reading 1): removing cov-len:4 narrows partial-only early flat intervals by 76 % (lam 1) / 79 % (lam 0); coverage falls 0.969 -> 0.519 (lam 1), 1.000 -> 0.935 (lam 0).
- Discrepancy (reading 2, at cov-len:0): lam 1 -> 0 lowers full-window n = 1 flat excess coverage 0.096 -> 0.039 and partial-mid n = 1 below - above +0.676 -> -0.030.
- Floor (reading 3): negligible in the v5.9 configuration (coverage change < 0.001, width < 0.3 %).
- Early (0.45, 0.25) coverage / below / above / score (flat's score): l1k4 0.952 / 0.044 / 0.005 / 0.72 (1.27); l1k0 0.615 / 0.292 / 0.093 / 3.14 (3.02);
  l0k4 0.955 / 0.020 / 0.026 / 0.22 (0.34); l0k0 0.898 / 0.048 / 0.054 / 0.131 (0.116: borrowing no longer beats flat on score).
Reading: the one-sided misses come from simulator discrepancy (partial-window projections of theta* shift upward); tempering is what keeps discrepant partial-window
likelihoods from collapsing the intervals, at the price of over-coverage. With a correct simulator and no tempering, the recall intervals are calibrated (0.898, balanced tails).

## v5.11 (2026-12-21): the v5.8 veto under sharp 1-D likelihoods (final 1-D screen) - mitigation not met; 1-D tuning stops
Spec docs/notes/v511_spec.md (consultation 20, amendment 1 from consultation 21), code 497f0e2 / 14bf10f (reviews: independent, consultation 21), 48 runs,
seeds 1120-1122, figs/recall/s11/v5.11/{tables.md, summary.json}.
- l0k0 (correct simulator, no tempering), first visits n = 1: flat 0.138, fixed 0.186, veto 0.184: the veto removes 0.0015 of the 0.0475 excess (3 %, limit 50 %);
  coverage 0.807 (limit 0.84); lower than fixed in 3 of 3 seeds. Reading 1 not met. Reading 2 met only as preservation (0 of 2520 revisits blocked).
- Why: at n = 1 the veto blocks only 83 of 1315 first-visit matches (none in the staircases). By MAE they split 36 beneficial / 35 harmful; by interval score
  (consultation 22) 55 harmful / 22 beneficial / 6 ties, so what it blocks is mostly right, but the matches it accepts keep 0.0460 of the 0.0475 excess: it blocks too few.
  At W 0.25 it accepts whenever Z(H)/Z(U) > 1/3, so it detects only strong conflict; one small batch rarely gives that.
- v5.9 readings: veto and fixed meet reading 1 in l0k0 (coverage 0.904, tails 0.036 / 0.060) but not 2 (24 / 26) or 3 (score 0.121 vs flat 0.113). l1k0 fails all.
Conclusion (per consultation 20): no mitigation claim; 1-D keeps eps 0.45 / W 0.25 without the veto and its l1k4 intervals are reported as useful, marginally
conservative, conditionally heterogeneous and directionally miscalibrated. 1-D tuning stops; PlantSim waits for the requested data.

## v5.13 (2026-12-21): matched-history retrieval audit (exploratory, adopts nothing)
Spec docs/notes/v513_spec.md (consultations 24, 25), code 3b30412 in tools/recall_explore/ (reviews: independent, consultation 28), 30 redraws of the 1,199 mode-1 rows,
seeds 2300-2302, figs/recall/s13/v5.13/{tables.md, summary.json}.
- Derived eps schedule (docs/notes/eps_batch_derivation.md section 6): misses 3-8 % with one history window, 2-6 % with seven; adjacent admissions 0-1 %.
  Fixed 0.20 misses 18-26 % / 6-17 %; fixed 0.45 misses 0-3 % / 0 % but admits 25-38 % of adjacent levels (almost only 20-25 min). At 10 min the schedule still misses 17-37 %
  with one window.
- With the batch size held fixed, seven windows instead of one cut the misses of 0.20 (e.g. b 4, n 1, 10 min: 60 % -> 13 %): the candidate count matters, as derived.
- Harm of a wrong 5-min-away level is about 1 % (20-25 pair) and only at 4 rows with 30 min involved (30 <- 25: +0.13 min); the veto removes it.
- Near-repeats (real mode-0 responses, theta* about 1.3 min below nominal 15): the rules borrow 70-100 %, the veto lets 70-97 % through, error +0.11 to +0.24 min over flat. This is
  the open weakness: retrieval and the veto separate levels 5 min apart, not levels about 1 min apart.
The constants were fitted on these same rows: a check of the arithmetic, not a confirmation.

## v5.14 (2026-12-21): when does the v5.8 veto work? PlantSim-like synthetic (exploratory, adopts nothing)
Spec docs/notes/v514_spec.md (consultations 25, 28), code 9607083 in tools/recall_explore/, 100 seeds 2400-2499 (synthetic: our emulator + N(0, 0.10^2)),
figs/recall/s14/v5.14/{tables.md, summary.json}. All three readings hold in 16 of 36 settings; every failure is reading 1 (first visits); readings 2 and 3 hold in 36 of 36.
- First-visit early MAE ratio of the veto to flat, midpoints 12.5 / 17.5 / 22.5 min:
  gap 1: b4 1.30 / 1.05 / 0.98, b10 1.25 / 1.37 / 1.26, b20 1.03 / 1.42 / 1.34; gap 2: b4 1.31 / 1.59 / 1.63, b10 1.02 / 1.27 / 1.63, b20 1.00 / 1.02 / 1.19;
  gap 3: b4 1.10 / 1.24 / 1.53, b10 1.00 / 1.00 / 1.06, b20 1.00 / 1.00 / 1.00; gap 5: b4 1.00 / 1.00 / 1.04, b10 and b20 1.00.
- Limit: safe from a gap of 5 min at 4 rows (1.04 at 22.5 min), about 3 min at 10 rows, 2-3 min at 20 rows. Worst excess +0.27 to +0.37 min (gap 2-3, b 4, 17.5-22.5 min).
- The veto improves on the original rule by at least 0.01 in 13 settings, but makes first visits slightly worse in several close-gap ones (gap 1 at 17.5-22.5 min, gap 2 at b 4):
  there it mostly blocks beneficial borrowing (e.g. 17.5 min, gap 1, b 10: blocked 1 harmful / 29 beneficial).
- Right borrowing is almost never lost (0-6 of 600). At revisits the retrieved mixture carries up to half its weight on the neighbouring level at small gaps, which costs up to
  about half of the control's gain.
- With the simulator discrepancy the map is nearly the same (17 of 36). The responses come from our own emulator: a statement about the rule, not about the factory.

## Comparison with the paper's methods on PlantSim (2026-12-21)
tools/compare_brpc_plantsim.py, figs/recall/s13/brpc_compare/{tables.md, summary.json} (independently recomputed). RMSE in minutes; two settings, never pooled:
- Paper's setting (20 rows per batch, no repeats): paper's own stream, ours 0.695 against Table 1's 0.957 / 1.056 / 1.048 (B-E / C-E / RRA), but we are given the change points
  and the prior [1, 30]. With the same change points, prior and noise their filter gets 0.710 / 0.701 / 0.708: practically equal. Recall does nothing there.
- Our setting (R4, 4 rows, replay, 18 redraws): veto 0.735, flat 0.775, their filter at equal information 0.788 / 0.780 / 0.784. The gain is recall at revisits (early MAE 0.558
  against 0.669 for C-E). On P4 (3 runs) their C-E at equal information is better (0.677 against 0.708).
- RRA's Table 1 mean is not reproduced (1.499 against 1.048); B-E's only in the median. Our methods were developed on these rows, so the comparison favours us.
- By level (consultation 30, recomputed): the R4 RMSE gain of the veto over flat comes from 5 and 30 min (1.123 -> 1.010, 1.181 -> 1.112); at 10-25 min there is none
  (0.479 -> 0.482; early revisit MAE 0.393 -> 0.389). "Matched noise" means the same floor; with our adaptive noise C-E gets 0.691 / 0.774 (paper's stream / R4, consultation 30).
- Constant theta inside a known segment (tools/diag_constant_theta.py; exact grid posterior, same likelihood; quick diagnostic on the reused rows, 30 R4 redraws, history taken
  from the true level, so no wrong retrieval is possible): R4 RMSE flat 0.741 (moving filter 0.774), with the last visit's history 0.666 (moving filter with veto 0.732); at
  10-25 min 0.439 / 0.419 against 0.479 / 0.482; P20 0.627 against 0.641. The filter's artificial motion inside a segment costs about as much as recall gains.

## v5.15 (2026-12-21): between-visit dispersion of borrowed history (exploratory) - neither arm passes; stop, no retuning
Spec docs/notes/v515_spec.md (consultation 29), code 5ebfb85 (reviews: independent, consultation 32), 150 runs, seeds 2500-2559 + real redraws,
figs/recall/s15/v5.15/{tables.md, summary.json}. Veto decisions held fixed; borrowed law widened by N(0, tau^2) once at entrance.
- Close gaps (1-3 min, b 4), positive first-visit excess n <= 3 / n = 1: veto 0.137 / 0.267, fixed 0.052 / 0.107, mixture 0.068 / 0.135 min. Revisit gain with / without the neighbour:
  veto 0.131 / 0.196, fixed 0.060 / 0.091 (46 %), mixture 0.090 / 0.137 (69-70 %).
- Real near-repeats at nominal 15 min: excess 0.144 -> 0.001 (fixed), 0.005 (mixture).
- Failures: fixed readings 2 and 4 (loses half the gain); mixture reading 1 at n = 1 (0.1347 against 0.1336) and reading 4 (R4 gain 0.0707 against 0.0712; 7 of 9 gap-5 settings lose
  too much gain, mostly at 10-20 rows). The first two misses are tiny, the gap-5 one is not.
- Reading: widening trades exact-revisit gain for near-repeat protection. Signed differences at b 4, gaps 1-3, n <= 3: per accepted query the mixture saves 0.1545 min at first visits and loses
  0.0403 at revisits, so it breaks even at 79 % revisits among accepted queries (66 % among all); the streams have 66 %, and there it lowers pooled MAE 0.450 -> 0.424. (Corrected on 2026-12-22,
  consultation 34; the first version said 63 %, from positive parts only.) Specific to this design. The gap-5 failures still rule out adoption. No arm is adopted.

## v5.16 (2026-12-22): constant theta inside a segment (exploratory) - no arm passes; stop, no retuning
Spec docs/notes/v516_spec.md (consultation 31, ten decisions before the run), code 7890e34 (reviews: independent twice, consultation 33), 260 runs, seeds 2600-2639 + real redraws,
figs/recall/s16/v5.16/{tables.md, summary.json}. All filters on a 1,201-point grid; precondition (grid = particle filter under true boundaries) holds in every part.
- Accuracy: constant veto R4 RMSE 0.678 against moving veto 0.731, at 10-25 min 0.433 against 0.481. The gain is at 5 and 10 min (10 min 0.472 -> 0.218), none at 15-30 min.
- Coverage of the 95 % interval, 5-25 min (reading 4): R4 0.931 -> 0.678, R20 0.825 -> 0.446, P4 0.929 -> 0.468, P20 0.847 -> 0.443. The intervals shrink around biased means. Every arm fails.
  Consultation 33's point on interval ends concerns about 0.005 of coverage, against losses of 0.126 and more: it cannot change this verdict.
- Near-repeats (reading 3): undispersed constant memory does more harm than the moving veto (n <= 3 excess 0.217 against 0.147; real 15 min 0.258 against 0.144); mixture keeps all of the
  moving veto's synthetic revisit gain (0.126 / 0.192 against 0.126 / 0.199) with 59 % of its excess (limit 50 %).
- General claim: fails in all twelve families, by 1.4 to 11.6 times, worst with missed changes (R4 8.92 min against 0.77) and even with boundaries two batches late (5.66 against 0.79).
  Mode 0 is one data set, mode 2 a replay stress (about 40 % of its scored rows recur), and R4's boundary intervals resample redraws of the same rows.
- Hence q and h are the protection against wrong boundaries and against overconfidence; they stay.
- By-product (no reading, needs its own check before use): the grid computes the same moving model more accurately. Equal to the particle filter under true boundaries; when theta moves without a
  boundary its RMSE is 6-13 % lower on the PlantSim streams (mode 0 uninterrupted 0.996 -> 0.872; R4 missed, veto, 0.878 -> 0.769; R4 late, veto, 0.847 -> 0.789).
- Error that remains (diagnostic, all batches, true boundaries): systematic error per level makes up 69 / 83 / 70 / 84 % (R4 / R20 / P4 / P20) of the moving veto's squared error, 51 / 72 / 50 / 72 %
  without 30 min, the edge of the box, where underestimation is forced. Mean error -0.64, -0.04, -0.26, -0.27, -0.68, -1.11 min at 5, 10, 15, 20, 25, 30 min on R4. The cause is not identified:
  emulator discrepancy is likely, not shown. Retrieval has done little against it; the frozen v5.12 correction targets the upper levels and vanishes below 12 min, so not the error at 5 min.

## v5.17 (2026-12-22): numerical audit of the moving grid filter (exploratory) - all four readings hold
Spec docs/notes/v517_spec.md (consultation 34, ten decisions before the run), code 5a856ed (reviews: independent, consultation 35), 78 runs, fresh seeds 2700-2723 + historical rows,
figs/recall/s17/v5.17/{tables.md, summary.json}. One model, several implementations; synthetic responses in every reading with a role.
- Reading 1: 1,201 against 4,801 points: means 0.00001 min, interval ends 0.001 min, all vetoes equal. Reading 2: under true boundaries no difference to 1,024 particles (RMSE -0.0006 min).
- Reading 3: late, missed and drift families, RMSE ratio to 1,024 particles: veto 0.855 / 0.876 / 0.733, mean 0.821 [0.803, 0.841]; flat mean 0.826. Slightly better than 4,096 particles too.
  Historical rows agree (veto): R4 late 0.896, R4 missed 0.883, mode 0 drift 0.880; true boundaries 0.999-1.001.
- Reading 4: total time 0.68 of the efficient 1,024 filter's. Slower on drift (1.07); most of the saving is in smoothing. Decision 10: the first timing had load 4.3 after it, so it was repeated once
  (0.673, then 0.679); the second stands, although its load (3.5) was above 2 as well. Processor / wall 0.998 both times. Not near decision 9's 0.90.
- Cause: with h = 0.02 too few particles land near the new level. Stratified redraws alone give 72 % of the gain at 1,024 particles, 4,096 particles 91 %, stratified ancestors nothing. So most
  of the gain is the removal of particle error, not a property of the grid. Under late boundaries all of it falls in the first two batches after a change; under missed ones 87 %.
- Caveats: the continuation after n = 6 keeps the particles that set the veto while the existing code redraws them, so the marginal law of the selected estimate can differ (consultation 35); measured,
  the two agree (0.991 [0.962, 1.025]). The development noise tool noise_v517.py takes coverage's tail in the wrong direction; the study summary does not use it.
- Consequence: new code uses the 1,201-point grid for one calibration parameter; where particles are needed, stratified redraws. v5.12 keeps its frozen particle filter. Nothing about retrieval.

## v5.18 (2026-12-22): FactoryDES-1, stage 1 - the blind gate failed (items 2, 3, 4); the testbed ends, no calibration verdict
Spec docs/notes/v518_spec.md (consultations 26, 36, 37), code bceed15 (reviews: independent with a third simulator, consultation 38), figs/recall/s18/gate/{gate.md, gate.json}.
- Revenue identifies theta (item 1 holds). At 15-30 min the structural part is 0.00027 against 0.0021 for four times the emulator error and 0.0012 for a quarter of the operating variance; no single upper level
  passes item 4 (margins -2 to -3 standard errors, approximate). At 5 min there is structure (0.038), at 25 and 30 min practically none.
- Meaning: the gate did not establish the intended contrast. Processing variability and failures change queueing, not ten-day revenue, once the line has spare capacity. No evaluation data were generated.

## Diagnostic (2026-12-22, quick, unreviewed): the PlantSim bias at 15-30 min is mostly the emulator's own fitting error
tools/diag_emulator_bias.py. Prompted by v5.18: if queueing leaves no trace at low load, why is PlantSim 0.7-1.1 min off there?
- The frozen NN misses its own simulator's held-out rows in the same direction: mean residual +0.035 (standardised) at theta >= 17 min, about as large as on physical rows (+0.017 to +0.040).
- A Gaussian process fitted to the same 1,600 simulator training rows (no physical row): first-order theta shift on physical rows -0.31 -> +0.18 (15 min), -0.28 -> +0.17 (20), -0.71 -> +0.07 (25),
  -1.05 -> +0.12 (30); at 5 and 10 min no clear gain (0.37 -> 0.46, -0.19 -> -0.03), and its overall test RMSE is worse (0.258 against 0.189, all in the congested region).
- So simulator and physical rows agree closely at low load; earlier rounds treated an emulator defect as discrepancy (v5.4 looked at 24 in-box test rows only and could not tell +0.022 from zero).
- Limits: first-order shifts, not filter runs; one GP, its features chosen by hand; physical rows seen before. Needs a prespecified round.
- Correction (same day, consultation 39): dividing mean residual by mean slope misleads at 5 min. The theta that minimises a whole level's squared error, minus the truth, at 5 / 10 / 15 / 20 / 25 / 30 min: NN -0.55 / -0.10 /
  -0.25 / -0.30 / -0.70 / -1.05; GP 0.00 / +0.05 / +0.15 / +0.15 / 0.00 / 0.00 (0.05 min grid). So 5 min improves as well, although two nearby values of theta fit it almost equally well there.

## v5.19 (2026-12-23): a better PlantSim emulator, stage 1 - the outer check failed; stage 2 is not run
Spec docs/notes/v519_spec.md (consultation 39), code 2d5f89b (independent review twice; consultations 40, blocked and fixed, and 41), figs/recall/s19/select/{select.md, select.json}.
- Against a refit of the network's own recipe the choosing procedure lowers the RMS theta displacement at 15-29 min by 12 % (0.132 against 0.150 min); 20 % was required. All safeguards hold. On all rows the
  procedure chooses the plain refit. By the specification v5.19 stops: nothing frozen, the 400 rows unread.
- Five networks on nine features have half the displacement (0.071 min, without a role) and 20-40 % lower response RMSE, but lose the low-theta displacement safeguard narrowly (1.057 against 1.05).
- The Gaussian process does badly here (response RMSE 1.4 to 2.9 times the refit's, many length scales at a bound): the good single fit of the diagnostic of 2026-12-22 was not representative.
- The surprise is the reference: refitted, the old recipe is almost unbiased at high theta. The bias is not in the recipe.

## Diagnostic (2026-12-23, quick, unreviewed, simulator rows only): the bias sits in the one frozen weight file
tools/diag_frozen_nn.py. nn_std.bundle.joblib against refits of its recorded recipe, theta 17-30 min:

| | mean residual (standardised) | RMSE | RMS theta displacement, 17-29 min |
|---|---|---|---|
| frozen file, on the 1,600 training rows | +0.0353 | 0.0427 | 0.69 min |
| 3 refits, on the rows they were fitted to | +0.0029, -0.0085, -0.0062 | 0.0175 | 0.14 min |
| 3 x 5 refits, on rows not seen | +0.0132, -0.0086, +0.0053 (means of five) | 0.0316 | 0.21 min |

- The frozen file misses its own training rows (theta displacement -0.32 / -0.52 / -0.86 min at 15 / 20 / 25 min); the refits do not. How the file was trained (seed, epochs, which epoch was kept, exact rows) is not recorded;
  the cause of its offset is therefore unknown.
- So v5.3-v5.7 corrected, and v5.12 is about to test the correction of, a defect of this file. The specification of v5.19 took the refit as reference, not the file in use; that is why it says little about the file.
- Not yet shown: that a refit removes the filter's theta error on physical rows. No refit has been evaluated on them.
- Corrected the same day (consultation 42): the refits' displacements were first given as 0.09 and 0.08 min, because signed values were averaged over the repetitions before squaring.
- Consultation 42 adds: our loading of the file is right; its errors on the recorded optimisation, validation and test rows fit the recorded split; 64 refits have mean residuals between -0.031 and +0.022, none as
  large as the file's +0.035; one of 16 fits stopped at 50 epochs has the same offset. Too short a training is a credible cause, not a proven one.

## v5.20 (2026-12-23): ordinary refits in place of the one weight file - FAIL (59 of 96 conditions); readings 1, 2, 4 missed, 3 holds
Spec docs/notes/v520_spec.md (consultation 42), code 6653eef (independent review twice; consultations 43 and 44), figs/recall/s20/{report.md, report.json}. 20 refits, 30 streams each of R4, R20, P4, P20, mode 0.
- RMSE of an ordinary refit against the file in use: 1.00 (R4 flat), 1.08 (R4 veto), 1.09 to 1.20 elsewhere, 1.41 in mode 0. Only 8 of 20 networks are better on average (16 required); they range from 0.50 to 1.89.
- The refits do remove the bias at 15-30 min (mean error at 25 min -0.68 -> -0.10; at 20 min -0.27 -> +0.10) but are worse at 5 min (mean error -0.6 -> -1.4 min, RMSE 1.0 -> 1.65 in P4), and differ much from one another there.
- So the file's offset is what limits the filter at high theta, and the low-theta fit of the six-input recipe is what limits it at 5 min. The file in use is a comparatively good draw at 5 min. The defect explains half of
  the problem only; the statement of 2026-12-23 that an ordinary refit is the cure was wrong.
- Without a role, seen after the fact: E, the mean of five networks on nine features (1/theta and the two load ratios added; candidate 2 of v5.19), simulator rows only:

| | A, file in use | B, A + v5.7 correction | C, refits | D, mean of the 20 | E, nine features |
|---|---|---|---|---|---|
| R4 veto, RMSE min | 0.745 | 0.593 | 0.802 | 0.765 | 0.423 |
| R20 veto | 0.640 | 0.410 | 0.761 | 0.690 | 0.342 |
| P4 veto | 0.734 | 0.579 | 0.802 | 0.765 | 0.424 |
| P20 veto | 0.637 | - | 0.763 | 0.676 | 0.317 |
| mode 0 (theta drifts all the time, batches of 20) | 0.872 | - | 1.233 | 0.841 | 0.750 |

  Coverage of E at 5-25 min 0.937 to 0.959 in the four streams (0.833 in mode 0), mean PIT 0.53 to 0.55; mean error at 25 min -0.04 to -0.06, at 5 min -0.51 to -0.65 (like A). It uses no plant label, B does.
- E is one draw of five training seeds, picked out after the results on rows used many times. It needs a round of its own with other training seeds, and new plant data.
- Consultation 45 (recomputed from the records): E beats A in all 240 paired runs, but as judged by v5.20's own conditions it misses 6 of 95: coverage at 10 min in R20 and P20 (0.77 -> about 0.70, four conditions), early
  first-visit ratio 1.026 in R4 (excess 0.008 min), early revisit gain in R20 (0.0118 against 0.0131 min). In mode 0 it is worse below 5 min (RMSE 1.26 -> 1.41). At 5 min in P20 it depends on single networks (0.43 to 0.87 with
  one left out). Mode 0 is the drift experiment, not the setting of the paper's Table 1 (mode 1 in the original order), as the table first said.

v5.21 launched 2026-12-23. Freeze record figs/recall/s21/freeze.json, sha256 `10f3ecf860f3a7058cc8d531b07fddc1a215482a2216da1445396a292df961e4`, committed while the filter jobs ran and before any score was read. The report of the companion must name the same digest.

## v5.21 (2026-12-23): nine-feature ensembles of five on fresh seeds - FAIL, 12 of 96 conditions missed (readings 1, 2, 4); not adopted, no retuning
Spec docs/notes/v521_spec.md, code 5ff9bd1 (independent review twice, consultation 46), run 10:21-12:39 CST, all 143 jobs, figs/recall/s21/report.md.
- Overall theta error clearly lower than with A: RMSE ratio E / A 0.71-0.74 in all eight stream-rule combinations, 0.889 in mode 0; 18 of 20 ensembles lower (16 asked).
  RMSE veto A -> E: R4 0.717 -> 0.521, R20 0.626 -> 0.452, P4 0.715 -> 0.529, P20 0.642 -> 0.458. From 15 to 25 min it falls from 0.27-0.70 to 0.06-0.12.
- Missed: RMSE at 5 min in R20, P20 (+0.20 to +0.27, limit +0.05) and P4 (+0.054); interval score at 20 rows (+0.51 to +0.75); early revisit gain R4 (0.0710, limit 0.0734) and R20 (0.0137, limit 0.0224).
  No verdict turns with one ensemble left out. 6 of 20 ensembles pass everything alone; the spread between training draws is large and sits at 5 min (E - A at 5 min from -0.56 to +1.75).
- v5.20's E had been a better than average draw at 5 min (R20 veto 0.342, now 0.452 on average over 20).
- E against F 0.80, 14 of 20 pairs: not separated by the rule (16 asked). E against B 0.98: not separated; B (uses plant labels) is better at 20 rows, E at 4 rows.
- Companion of v5.12: frozen as planned, unchanged by this result.

Diagnostic after the reading (exploratory; tools/diag_low_theta.py, tools/diag_low_theta_curve.py): the 5-min problem is weak identification that amplifies emulator error (corrected after consultation 48).
- At the plant's inputs the mean curve of the 100 networks changes by only 0.021 (4 min) and 0.037 (3 and 6 min) of the standardised response against 5 min; two ensembles differ there by 0.033, the noise floor is 0.10. At 10 min
  the slope is 0.16 per min. Revenue depends little on theta below about 6 min. With the known curve
  and noise 0.10 the ideal error of telling 3 from 6 min is 0.30 / 0.10 with 4 / 20 rows, 4 from 5 min 0.43 / 0.34; the local bound of one batch's sd at 5 min is 2.15 / 0.96 min (consultation 48).
- The theta that fits a whole level (200 rows) best, against the truth: 5 min mean -0.75, sd 1.04 over the ensembles; at 10-30 min mean at most 0.07, sd at most 0.10. A: -0.55, -0.10, -0.25, -0.30, -0.70, -1.05 at 5 ... 30 min.
- The mean of all 100 networks as one emulator: within 0.05 min of the truth at every level, 5 min included (there the fit is flat, so this is weak evidence).
- RMS residual of the ensembles at the truth is 0.06 / 0.12 / 0.02 / 0.01 / 0.01 / 0.01 at 5 ... 30 min: the constant floor 0.10 is far too wide from 15 min on (coverage 1.00 there).
- Consultation 48, P20 flat at 5 min, mean error -0.763 = -0.262 posterior geometry and dynamics (noiseless own response) - 0.289 observed residuals - 0.211 five networks instead of 100 (order-dependent). Training variation is
  50 % (P20) and 51 % (R20 veto) of the squared error there. So about half can be averaged away; the rest cannot be bought with more networks.
