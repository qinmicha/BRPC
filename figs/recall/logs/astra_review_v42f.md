**No serious bug found in the six default experiment profiles or the default PF execution path.** I found two medium-severity issues in the summary and several smaller edge cases.

## Findings

### Medium

1. **Cross-cell pairing can compare different experiments.** `calib/recall/summarize_v42.py:278–303, 360–363, 774–782`  
   Pairing checks seed, phase, controller and selected truth columns, but ignores `lam` and other experiment settings. I reproduced identical checked truth with different observations using `lam=0` versus `lam=1`. These cells would pass the stream check. Even a detected truth mismatch only appears in `checks.md` after the comparison tables are produced.

2. **Unmatched observations can silently change the estimand.** `calib/recall/summarize_v42.py:231–246, 419–428, 531–536, 638, 683`  
   Levels exclude nonfinite values, differences exclude only NaNs, and undefined detection metrics disappear from paired comparisons. The `dropped` column is always empty. For example, if one controller detects nothing, its false-alarm difference disappears for that stream. Markdown reports the maximum seed count across columns, potentially overstating individual comparisons. Additionally, subset differences use the union of matching batch indices if cells disagree on subset membership.

### Low

3. **Invalid or extreme local K can corrupt weights.** `calib/pf.py:146–149, 180–189`  
   Direct configuration accepts negative and NaN K. I reproduced `alpha=2` for K=-1 and NaN weights for K=NaN. With float32, K=160, two quarters and one `-inf` likelihood, the positive Python alpha underflows during tensor multiplication and produces all-NaN weights. Default float64 K=4 is unaffected.

4. **The P prior-only label is too broad.** `calib/recall/summarize_v42.py:43–44, 130–132, 666–680`; `calib/recall/driver.py:918–937`  
   In P and Pk, `ref@kinf` still uses the updating local learner on no-recall rows, and M1 mixes it during recall. I reproduced changing filtered theta on those rows. Only the fuser likelihood is universally disabled. The CSV tables and detection lines also lack the promised individual floor markings.

5. **Legacy metadata changes despite unchanged signatures.** `calib/run_recall_multiregime.py:1073, 1105–1117`; `calib/recall/test_recall_v42f.py:388–393`  
   Earlier heads now serialize `"tf_kappa": null`. The pinned digest excludes the full head metadata, so it passes despite this output change.

6. **Suffix validation is asymmetric.** `calib/recall/local.py:66–85, 114–121`  
   `split_tgate` accepts decimal forms that `tgate_suffix` refuses. A sufficiently long integer silently becomes infinity. Reversed `-Gk4-Gate` and malformed suffixes raise `KeyError` rather than a descriptive validation error.

7. **Documentation omissions.** `rolled_cusum_modeling_workdoc.md:5571–5588`  
   Commands omit the required BRPC conda invocation and optional CLI flags. The claim that cross-cell intervals are necessarily wider is unsupported.

## Verified

- Default PF arithmetic and RNG consumption are unchanged.
- Short runtime checks confirmed both endpoint identities across Oracle, wCUSUM and BOCPD, including RNG state and detected change points.
- Only the theta log-weight increment is tempered. Evidence remains untempered. Resampling and random-walk moves follow updated weights. **The discrepancy receives the full residual**, including on binary-skipped batches. Hyperparameter fitting and detection follow the resulting state.
- Per-K fuser and retrieval isolation, grid diagnostics, and rejection of unspecified head K under tempered local learning are correctly wired. No new truth leakage found.
- All six profile definitions passed the targeted options test. The 1,020 legacy heads and pinned job-signature digest passed. Default output folders and resume logic are sound.
- Ordinary complete-data comparisons correctly pair by stream and batch despite differing detections, use true-segment subsets, preserve A−B signs, aggregate by seed, and separate H from P.

## Not checked

I used the supplied `.venv` interpreter for short, read-only checks. I did not run the full regression suite, file-writing resume tests, or long experiments. The published numerical results remain independently unverified. No files were modified.