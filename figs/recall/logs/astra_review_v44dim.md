**No critical filter bug or truth leakage found under the launcher defaults.** I found two issues affecting interpretation of the results, a measurable likelihood approximation, and several smaller defects.

### Findings

**Medium**

- `dim_screen.py:671–688`, `test_dim_screen.py:183–193` — The four-start SSE search misses better grid points at `(5,5)`. Seed 1020, fixed, reset, revisit `t=540` returns SSE 3.393818, whereas grid indices `[686,505,902,37,19]` give 3.117976. The likelihood variance is inflated by 8.85%. Flat MAE changes from 0.061481 to 0.061726 on that query. **Existing estimates would change.** Aggregate impact unknown. The SSE test covers only `(2,2)`.

- `s02_v44dim_ess.sh:23`, `dim_summarize.py:448–455`, `docs/notes/recall_versions.md:622–624` — The promised 4096-history secondary comparison cannot be recovered from the particle check. It runs only `nofloor|mean`, fixed batches, reset phase. The prespecified comparison requires `floor|mean`, both phases and both batch designs. **Existing main results remain at 1024.** The 4096 results support a sensitivity check only.

- `dim_summarize.py:69–70,139–153,440–455` — Completeness can falsely pass. I supplied an in-memory wrong-version `(5,5)` record for a `(2,2)` job with matching seed, phase and particle counts. The checker reported complete, while `load` would discard it. Incomplete data still receive inference, with Holm over available finite tests. **Could change reported means and adjusted p-values** if stale or missing records exist.

**Low**

- `dim_summarize.py:425,461,509` — Unescaped `|` in variant names shifts Markdown columns in ESS and PlantSim tables. For example, `floor|none` occupies two cells. **Rendered results are misaligned.** Raw numbers survive.
- `dim_screen.py:738–741`, `rolled_cusum_modeling_workdoc.md:6903–6905` — Float32 does change results. At the same `t=540`, float64 changed 10 of 65,536 final particles and MAE by 0.00000334. **Small observed effect**, disproving exact numerical equivalence.
- `dim_screen.py:1004–1009,1071` — `--horizon 7` permits the last historical entrance to include the current segment’s first batch in its distance. The original screen rejects horizons above `m=6`. **Default runs unaffected.**
- `dim_summarize.py:371` — Retrieval-only JSON has no variants and reproducibly raises `IndexError`. **Main summaries unaffected.**
- `s02_v44dim_all.cmd:10`, `s02_v44dim_run.sh:49–51` — Killing the supervising Bash process while Python workers survive allows a restart to duplicate unfinished jobs. Atomic JSON protects completed files, but duplicate workers can exhaust resources. **No expected numerical change.**

### Verified

Normalization, theta objective, coordinate updates, coverage, observation scaling, product transition, query eligibility, common random numbers, source reuse and fallback. Independent five-dimensional checks agreed with the GP mean to \(9\times10^{-14}\) and backward smoother to \(1.2\times10^{-7}\). Checked the committed PlantSim CSV boundaries, units and all three replay orders. Reviewed seed pooling, paired tests, Holm arithmetic and fixed-data interval suppression.

### Not checked

Full experiments, aggregate sensitivity to SSE or float32, live kill/restart, and untracked outputs. Five-dimensional global theta uniqueness remains unproven by the multistart checks. All checks were read-only, using the requested `.venv` interpreter and resource settings.