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
