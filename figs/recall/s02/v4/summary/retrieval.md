# Version v4 (Phase 1 diagnostics): tables

Runs: S6: figs\recall\s02\v4\S6 (profile p4S6, version v4, code 49547fa, 30 of 30 jobs); S: figs\recall\s02\v4\S (profile p4S, version v4, code 49547fa, 30 of 30 jobs); H: figs\recall\s02\v4\H (profile p4H, version v4, code 49547fa, 30 of 30 jobs); Hn: figs\recall\s02\v4\Hn (profile p4Hn, version v4, code 49547fa, 30 of 30 jobs); S6r0: figs\recall\s02\v4\S6r0 (profile p4S6r0, version v4, code 49547fa, 30 of 30 jobs); Hr0: figs\recall\s02\v4\Hr0 (profile p4Hr0, version v4, code 49547fa, 30 of 30 jobs); S6r25: figs\recall\s02\v4\S6r25 (profile p4S6r25, version v4, code 49547fa, 30 of 30 jobs); S6r50: figs\recall\s02\v4\S6r50 (profile p4S6r50, version v4, code 49547fa, 30 of 30 jobs); Hr25: figs\recall\s02\v4\Hr25 (profile p4Hr25, version v4, code 49547fa, 30 of 30 jobs); Hr50: figs\recall\s02\v4\Hr50 (profile p4Hr50, version v4, code 49547fa, 30 of 30 jobs).
Seeds: 10, 11, 12, 13, 14.  Version line: v4 (docs/notes/recall_versions.md); code commit(s) of the runs as above.  First-visit split at dmin_prev = 0.45.

Every job of every folder is finished and every job of a cell has the same heads.

Heads in each cell: S6: PS, both, both:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; S: PS, both, both:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; H: PS, both, both:M1, both:obs, both:obs:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; Hn: PS, both, both:M1, both:obs, both:obs:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; S6r0: PS, both, both:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; Hr0: PS, both, both:M1, both:obs, both:obs:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; S6r25: PS, both, both:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; S6r50: PS, both, both:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; Hr25: PS, both, both:M1, both:obs, both:obs:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1; Hr50: PS, both, both:M1, both:obs, both:obs:M1, both:top1, both:top1:M1, both:uni, both:uni:M1, donly, donly:M1, loc, loc:M1, neither, neither:M1, off, old, old:M1, thonly, thonly:M1.

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:   PS       the restart baseline of the cell (the local learner);   old      theta and delta pooled from history, the particle-filter step (no fused theta; ":e0.45");   both     fused theta with the history prior, delta borrowed (":e0.45:tfp", the method);   thonly   fused theta with the history prior, delta not borrowed (tf_delta = "fresh");   donly    flat theta prior, delta borrowed (":e0.45:tfpflat");   neither  flat theta prior, delta not borrowed, after a match (same timing as the three above);   loc      flat theta prior, delta not borrowed, at every batch (tf_on = "always": the fused estimator without history);   modifiers ":uni" / ":top1" (retrieval weights), ":obs" (observed-input distance), ":grid" (grid posterior instead of   particles), ":r<k>" (particle replicate), ":M1" (mixture with the local learner; else hard decision). The theta of a hard particle head does not read its discrepancy: with the runner's common random numbers thonly = both and neither = donly in theta_err, th_cov90 and th_w90 row by row; the discrepancy factor shows only in the forecast metrics (and, for M1 heads, in theta through the mixture weights).  Not for the grid heads (":grid"): their theta draws come from the torch generator after the borrowed discrepancy's labels, so theta differs slightly. Metrics (row of batch t = the state after batch t - 1): theta_err = |E[theta | batches up to t - 1] - theta*_{t-1}| (summarize_tf.rows); th_cov90 = 1 if theta*_{t-1} lies in the central 90% interval [th_lo90, th_hi90] of the same filtered posterior, th_w90 = th_hi90 - th_lo90 (no value in the first row of a stream, as theta_err); rmse_f, ls_joint, cov90 (predictive interval coverage) of the forecast of batch t. Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4) | first (first visits of a regime, segments after the first) | first3 (first visits, n_true 2-4) | first_near / first_far (first visits whose regime has an earlier regime at mean-curve distance dmin_prev <= eps / > eps; --eps, default 0.45 = the search threshold of the e0.45 heads). Paired differences A - B (obs / uni / top1 - both; each ablation - both; thonly, donly - neither and - loc; neither - loc; both - old; each head - PS; the same with ":M1"; B is the reference): rows of A and B of the same stream and batch with a value of both; per stream the mean of the differences, per seed the mean over its streams, then mean and 95% t interval over the seeds.  Levels likewise without pairing.  Pooled: per seed the mean over the cells (where both heads exist) of the per-seed values; a seed without a value in one of those cells is dropped from the pooled line and named there.  Every line gives n rows / n streams / n seeds; "call": A < B or A > B when the interval excludes 0, "too wide" when it contains 0. By recall state (differences_by_state.md; subsets all, rev, first): the rows of a difference split by whether each head holds a recalled / fused learner (raw column recall_on; PS and off never): both on | reference on only | other on only | both off, with the share of the rows; an effect of switching estimators (one head recalled, the other not) is then apart from the effect of the factor when both run the same kind of estimator.  For X - loc (loc is on in every row) the split is the split by X's recall_on. Retrieval (retrieval.md): per head and cell, rows with recall on; at the search steps (retrieval rows with entrances available) the share with a match (Q_t not empty; all, at revisits, at first visits), mean |Q_t| and the number of retained entrances at matched steps; the weight of the retained entrances on the true regime at matched steps of revisits and on other regimes at matched steps of first visits; first visits: rows with recall on (including a recalled learner carried over from the previous segment until the change is detected) and segments with a false recall (a matched search step with weight > 1/2 on other regimes; a match to the segment's own earlier batches after a spurious change point is not one), split by dmin_prev <= eps / > eps. Streams: recurrence rate, distribution of dmin_prev of the first visits; recurrence series (series.md): the cells of a design ordered by recurrence rate (r0, r25, r50 and the base cell).

## Retrieval and recall per head and cell: mean over seeds of the per-stream values (95% t-CI in v4_tables.csv, kind rdiag).  Search steps: retrieval rows with entrances available; M1 heads share the search of their M0 head (no retrieval rows of their own).

| head | cell | recall on (rows) | match rate (search steps) | match rate, revisits | match rate, first visits | mean \|Q_t\| | retained entrances (matched steps) | weight on the true regime (matched, revisits) | weight on other regimes (matched, first visits) | first-visit rows with recall on | first-visit segments with false recall | same, dmin_prev <= eps | same, dmin_prev > eps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| both | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.588 | 0.869 | 0.401 | 0.685 | 0.923 | 0.375 |
| both | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.585 | 0.870 | 0.412 | 0.711 | 0.930 | 0.428 |
| both | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| both | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.340 | 0.972 | 0.794 | 0.940 | 0.976 | 0.489 |
| both | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.350 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| both | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.751 | 0.904 | 0.580 | 0.596 | 0.918 | 0.158 |
| both | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.661 | 0.915 | 0.497 | 0.637 | 0.891 | 0.294 |
| both | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.965 | 0.896 | 0.932 | 0.967 | 0.526 |
| both | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.369 | 0.961 | 0.883 | 0.928 | 0.962 | 0.507 |
| both | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.393 | 0.954 | 0.866 | 0.898 | 0.954 | 0.404 |
| both | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.935 | 0.691 | 0.821 | 0.947 | 0.431 |
| both | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.505 |  |  |  |  |  |
| both:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| both:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| both:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| both:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| both:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| both:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| both:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| both:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| both:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| both:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| both:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| both:obs | H | 0.904 | 0.929 | 0.977 | 0.564 | 40.786 | 22.683 | 0.613 | 0.868 | 0.531 | 0.737 | 0.929 | 0.486 |
| both:obs | Hn | 0.898 | 0.928 | 0.973 | 0.566 | 38.298 | 22.094 | 0.604 | 0.874 | 0.528 | 0.767 | 0.960 | 0.517 |
| both:obs | Hr0 | 0.886 | 0.917 |  | 0.918 | 31.135 | 19.924 |  | 0.972 | 0.896 | 0.961 | 0.986 | 0.658 |
| both:obs | Hr25 | 0.888 | 0.922 | 0.960 | 0.910 | 32.725 | 20.233 | 0.346 | 0.971 | 0.883 | 0.951 | 0.980 | 0.580 |
| both:obs | Hr50 | 0.901 | 0.928 | 0.970 | 0.884 | 35.234 | 20.678 | 0.361 | 0.964 | 0.869 | 0.938 | 0.974 | 0.627 |
| both:obs | pooled(H+Hn+Hr0+Hr25+Hr50) | 0.895 | 0.925 |  | 0.768 | 35.636 | 21.123 |  | 0.930 | 0.741 | 0.871 | 0.966 | 0.573 |
| both:obs | pooled(H+Hn+Hr25+Hr50) |  |  | 0.970 |  |  |  | 0.481 |  |  |  |  |  |
| both:obs:M1 | H | 0.904 |  |  |  |  |  |  |  | 0.531 |  |  |  |
| both:obs:M1 | Hn | 0.898 |  |  |  |  |  |  |  | 0.528 |  |  |  |
| both:obs:M1 | Hr0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| both:obs:M1 | Hr25 | 0.888 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| both:obs:M1 | Hr50 | 0.901 |  |  |  |  |  |  |  | 0.869 |  |  |  |
| both:obs:M1 | pooled(H+Hn+Hr0+Hr25+Hr50) | 0.895 |  |  |  |  |  |  |  | 0.741 |  |  |  |
| both:top1 | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 1.000 | 0.746 | 0.852 | 0.401 | 0.685 | 0.923 | 0.375 |
| both:top1 | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 1.000 | 0.748 | 0.855 | 0.412 | 0.704 | 0.917 | 0.428 |
| both:top1 | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 1.000 |  | 0.960 | 0.806 | 0.945 | 0.979 | 0.551 |
| both:top1 | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 1.000 | 0.498 | 0.956 | 0.794 | 0.937 | 0.974 | 0.483 |
| both:top1 | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 1.000 | 0.515 | 0.955 | 0.777 | 0.930 | 0.972 | 0.573 |
| both:top1 | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 1.000 | 0.903 | 0.832 | 0.580 | 0.578 | 0.886 | 0.158 |
| both:top1 | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 1.000 | 0.796 | 0.885 | 0.497 | 0.630 | 0.880 | 0.294 |
| both:top1 | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 1.000 |  | 0.947 | 0.896 | 0.930 | 0.963 | 0.530 |
| both:top1 | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 1.000 | 0.551 | 0.938 | 0.883 | 0.926 | 0.961 | 0.494 |
| both:top1 | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 1.000 | 0.571 | 0.929 | 0.866 | 0.896 | 0.951 | 0.404 |
| both:top1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 1.000 |  | 0.911 | 0.691 | 0.816 | 0.941 | 0.429 |
| both:top1 | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.666 |  |  |  |  |  |
| both:top1:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| both:top1:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| both:top1:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| both:top1:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| both:top1:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| both:top1:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| both:top1:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| both:top1:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| both:top1:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| both:top1:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| both:top1:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| both:uni | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.579 | 0.870 | 0.401 | 0.685 | 0.923 | 0.375 |
| both:uni | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.576 | 0.871 | 0.412 | 0.707 | 0.930 | 0.417 |
| both:uni | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| both:uni | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.331 | 0.972 | 0.794 | 0.940 | 0.976 | 0.483 |
| both:uni | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.341 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| both:uni | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.736 | 0.908 | 0.580 | 0.596 | 0.918 | 0.158 |
| both:uni | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.652 | 0.917 | 0.497 | 0.637 | 0.891 | 0.294 |
| both:uni | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.966 | 0.896 | 0.932 | 0.967 | 0.526 |
| both:uni | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.356 | 0.962 | 0.883 | 0.928 | 0.962 | 0.507 |
| both:uni | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.381 | 0.955 | 0.866 | 0.897 | 0.954 | 0.398 |
| both:uni | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.936 | 0.691 | 0.820 | 0.947 | 0.429 |
| both:uni | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.494 |  |  |  |  |  |
| both:uni:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| both:uni:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| both:uni:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| both:uni:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| both:uni:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| both:uni:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| both:uni:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| both:uni:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| both:uni:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| both:uni:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| both:uni:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| donly | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.588 | 0.869 | 0.401 | 0.685 | 0.923 | 0.375 |
| donly | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.585 | 0.870 | 0.412 | 0.711 | 0.930 | 0.428 |
| donly | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| donly | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.340 | 0.972 | 0.794 | 0.940 | 0.976 | 0.489 |
| donly | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.350 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| donly | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.751 | 0.904 | 0.580 | 0.596 | 0.918 | 0.158 |
| donly | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.661 | 0.915 | 0.497 | 0.637 | 0.891 | 0.294 |
| donly | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.965 | 0.896 | 0.932 | 0.967 | 0.526 |
| donly | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.369 | 0.961 | 0.883 | 0.928 | 0.962 | 0.507 |
| donly | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.393 | 0.954 | 0.866 | 0.898 | 0.954 | 0.404 |
| donly | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.935 | 0.691 | 0.821 | 0.947 | 0.431 |
| donly | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.505 |  |  |  |  |  |
| donly:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| donly:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| donly:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| donly:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| donly:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| donly:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| donly:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| donly:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| donly:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| donly:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| donly:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| loc | H | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | Hn | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | Hr0 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | Hr25 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | Hr50 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | S | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | S6 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | S6r0 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | S6r25 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | S6r50 | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 1.000 |  |  |  |  |  |  |  | 1.000 | 0.000 | 0.000 | 0.000 |
| loc:M1 | H | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | Hn | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | Hr0 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | Hr25 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | Hr50 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | S | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | S6 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | S6r0 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | S6r25 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | S6r50 | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| loc:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 1.000 |  |  |  |  |  |  |  | 1.000 |  |  |  |
| neither | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.588 | 0.869 | 0.401 | 0.685 | 0.923 | 0.375 |
| neither | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.585 | 0.870 | 0.412 | 0.711 | 0.930 | 0.428 |
| neither | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| neither | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.340 | 0.972 | 0.794 | 0.940 | 0.976 | 0.489 |
| neither | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.350 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| neither | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.751 | 0.904 | 0.580 | 0.596 | 0.918 | 0.158 |
| neither | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.661 | 0.915 | 0.497 | 0.637 | 0.891 | 0.294 |
| neither | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.965 | 0.896 | 0.932 | 0.967 | 0.526 |
| neither | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.369 | 0.961 | 0.883 | 0.928 | 0.962 | 0.507 |
| neither | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.393 | 0.954 | 0.866 | 0.898 | 0.954 | 0.404 |
| neither | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.935 | 0.691 | 0.821 | 0.947 | 0.431 |
| neither | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.505 |  |  |  |  |  |
| neither:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| neither:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| neither:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| neither:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| neither:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| neither:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| neither:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| neither:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| neither:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| neither:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| neither:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| old | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.588 | 0.869 | 0.401 | 0.685 | 0.923 | 0.375 |
| old | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.585 | 0.870 | 0.412 | 0.711 | 0.930 | 0.428 |
| old | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| old | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.340 | 0.972 | 0.794 | 0.940 | 0.976 | 0.489 |
| old | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.350 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| old | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.751 | 0.904 | 0.580 | 0.596 | 0.918 | 0.158 |
| old | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.661 | 0.915 | 0.497 | 0.637 | 0.891 | 0.294 |
| old | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.965 | 0.896 | 0.932 | 0.967 | 0.526 |
| old | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.369 | 0.961 | 0.883 | 0.928 | 0.962 | 0.507 |
| old | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.393 | 0.954 | 0.866 | 0.898 | 0.954 | 0.404 |
| old | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.935 | 0.691 | 0.821 | 0.947 | 0.431 |
| old | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.505 |  |  |  |  |  |
| old:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| old:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| old:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| old:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| old:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| old:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| old:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| old:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| old:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| old:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| old:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
| thonly | H | 0.826 | 0.879 | 0.934 | 0.460 | 20.178 | 16.449 | 0.588 | 0.869 | 0.401 | 0.685 | 0.923 | 0.375 |
| thonly | Hn | 0.827 | 0.879 | 0.929 | 0.476 | 19.239 | 16.052 | 0.585 | 0.870 | 0.412 | 0.711 | 0.930 | 0.428 |
| thonly | Hr0 | 0.797 | 0.855 |  | 0.855 | 13.438 | 13.255 |  | 0.974 | 0.806 | 0.947 | 0.980 | 0.556 |
| thonly | Hr25 | 0.798 | 0.861 | 0.893 | 0.851 | 14.802 | 13.835 | 0.340 | 0.972 | 0.794 | 0.940 | 0.976 | 0.489 |
| thonly | Hr50 | 0.818 | 0.874 | 0.927 | 0.819 | 15.770 | 14.337 | 0.350 | 0.968 | 0.777 | 0.930 | 0.972 | 0.573 |
| thonly | S | 0.916 | 0.941 | 0.983 | 0.607 | 64.044 | 27.665 | 0.751 | 0.904 | 0.580 | 0.596 | 0.918 | 0.158 |
| thonly | S6 | 0.904 | 0.934 | 0.979 | 0.568 | 48.183 | 25.010 | 0.661 | 0.915 | 0.497 | 0.637 | 0.891 | 0.294 |
| thonly | S6r0 | 0.886 | 0.918 |  | 0.917 | 30.759 | 21.771 |  | 0.965 | 0.896 | 0.932 | 0.967 | 0.526 |
| thonly | S6r25 | 0.887 | 0.917 | 0.957 | 0.904 | 31.660 | 22.405 | 0.369 | 0.961 | 0.883 | 0.928 | 0.962 | 0.507 |
| thonly | S6r50 | 0.898 | 0.925 | 0.970 | 0.880 | 35.422 | 22.585 | 0.393 | 0.954 | 0.866 | 0.898 | 0.954 | 0.404 |
| thonly | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 | 0.898 |  | 0.734 | 29.349 | 19.336 |  | 0.935 | 0.691 | 0.821 | 0.947 | 0.431 |
| thonly | pooled(S6+S+H+Hn+S6r25+S6r50+Hr25+Hr50) |  |  | 0.946 |  |  |  | 0.505 |  |  |  |  |  |
| thonly:M1 | H | 0.826 |  |  |  |  |  |  |  | 0.401 |  |  |  |
| thonly:M1 | Hn | 0.827 |  |  |  |  |  |  |  | 0.412 |  |  |  |
| thonly:M1 | Hr0 | 0.797 |  |  |  |  |  |  |  | 0.806 |  |  |  |
| thonly:M1 | Hr25 | 0.798 |  |  |  |  |  |  |  | 0.794 |  |  |  |
| thonly:M1 | Hr50 | 0.818 |  |  |  |  |  |  |  | 0.777 |  |  |  |
| thonly:M1 | S | 0.916 |  |  |  |  |  |  |  | 0.580 |  |  |  |
| thonly:M1 | S6 | 0.904 |  |  |  |  |  |  |  | 0.497 |  |  |  |
| thonly:M1 | S6r0 | 0.886 |  |  |  |  |  |  |  | 0.896 |  |  |  |
| thonly:M1 | S6r25 | 0.887 |  |  |  |  |  |  |  | 0.883 |  |  |  |
| thonly:M1 | S6r50 | 0.898 |  |  |  |  |  |  |  | 0.866 |  |  |  |
| thonly:M1 | pooled(S6+S+H+Hn+S6r0+Hr0+S6r25+S6r50+Hr25+Hr50) | 0.856 |  |  |  |  |  |  |  | 0.691 |  |  |  |
