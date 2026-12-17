**No high-severity finding in the planned experiments.** I found no reason to rerun clean, completed jobs. The remaining issues concern restart safety, reporting, and some opt-in combinations.

### Medium severity

- **Stale results on restart** — `figs/recall/logs/s02_v44_run.sh:24,32`, `summarize_v44.py:159–175`. Resume checks file size, and completeness checks filenames. Run a smoke batch with `V44_EXTRA="--particles 32"` in the default output directory, then restart normally. Entire completed conditions can silently remain at 32 particles. **Results affected if overrides were reused.**
- **Different methods can be pooled** — `summarize_v44.py:92–99,132`. Without `--kappa`, both `--gate on` and `--gate off` become `None/floor`, and the configuration check ignores `gate`. Mixing those settings across seeds produces one misleading estimate. **Committed jobs unaffected.**
- **Oracle memory growth** — `quick_theta_screen.py:581–584`, `multiregime.py:678–682,693–703`. `--kappa alpha-oracle --cfg partial_share=1 partial_start=uniform` caches a 9.18 MiB simulator grid per distinct window. At 1,120 batches this approaches 10 GiB per worker. **Committed jobs unaffected.**

### Low severity

- **Unnecessary particle RNG changes** — `multiregime.py:434–437,613–619`. Adding `partial_start=uniform` to `partial_width_range=[0.2,0.9]` produces identical observations but different particle seeds. I reproduced different local estimates on seed 1020. The comparison check accepts both streams. **Committed comparisons unaffected.**
- **Incorrect query counts** — `summarize_v44.py:475–479,521–525`. Matched-only false-match metrics count all first visits. With `--allow_missing`, reference differences count queries from unpaired seeds too. I reproduced counts of six where three and four respectively contributed. **Existing CSV counts can change. Estimates and intervals remain unchanged.**
- **Drift interpretation** — `rolled_cusum_modeling_workdoc.md:6462–6463`, `multiregime.py:205–220`. Partners share drift signs but reflect independently. On cycle seed 1022, regimes 8 and 0 have shifted intercept separation 0.054 at batch 248, originally 0.3. **Existing drift results stand under the implemented reflection formula. Clarify the interpretation.**
- **Test gaps** — `test_screen_v44.py:370–382,437–453,601–615`. Reverting mean-curve fitting to fixed sigma, replacing the paired t interval with a normal interval, or breaking launcher resume could each escape these assertions. **No current numerical change.**

### Verified

- Coverage and likelihood formulas, guard handling, noise propagation, and separation of truth diagnostics from method inputs.
- All 122 job definitions and cycle counts on seeds 1020–1022, including short lag 2 and long lag 18.
- A small default stream against the parent commit, paired t arithmetic, and Holm duplicate/zero handling.
- Checks used the requested `.venv`, single-threaded with CUDA disabled. No files modified.

### Not checked

I did not run the full regression suite, inspect untracked experiment outputs, or interrupt running workers. Launcher restart conclusions are from code inspection.