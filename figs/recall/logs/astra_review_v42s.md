**No high-severity defect found in the filter or the standard v4.2 experiment settings.** I found two medium-severity issues and three lower-severity issues.

## Findings

| Severity | File:line | Finding and failing scenario |
|---|---|---|
| Medium | `quick_theta_screen.py:230,237,294–295,991,1124` | **Numeric canonicalization changes experiment inputs.** `%g` rounds to six significant digits before values are parsed again. I reproduced `--grid kappa=1.000001,1.000002` becoming two runs at `1`. Likewise, `three-layer:0.9800001` becomes `0.98` and escapes the weight-limit refusal. Preserve full precision through validation and execution. |
| Medium | `quick_theta_screen.py:995–1024` | **Oracle warning disappears from grid summaries.** I reproduced `--kappa alpha-oracle --grid horizon=1,2`. The final series tables contain no oracle indication, although every estimate uses truth. Per-run tables and JSON correctly flag it. |
| Low | `quick_theta_screen.py:831,846,319` | Default sources bypass the layer-weight validation. With a custom tuned file setting `wflat=0.8`, `--kappa 1` includes `three-layer:0.3`, yielding negative `w_rec=-0.1` on matches. `prior_sample` drops negative components and renormalizes, so the sampled prior differs from the reported weights. The supplied tuned file is unaffected. |
| Low | `quick_theta_screen.py:1093–1099,1133–1142` | `--grid_cols three-layer:0.99` passes initial syntax validation. The weight-range refusal happens only after the entire grid runs and potentially writes JSON. This contradicts the upfront-validation claim. |
| Low | `rolled_cusum_modeling_workdoc.md:5279–5280` | Calling alpha-oracle a **bound** is unsupported. Its fixed bias threshold does not minimize posterior MAE. The document's own design H first-visit results at line 5216 show K=2 beating the oracle, 0.0797 versus 0.0964. Call it an oracle diagnostic. |

## Verified

- **Tempering:** History filtering, FFBSm, query filtering and particle-head updates consistently use tempered weights. Noise estimation and transition kernels remain unchanged. ESS is diagnostic, and resampling consumes fixed draws. Zero-alpha batches follow the existing gated path.
- **Backward compatibility:** Reviewed every changed fuser branch and the driver construction. Both pinned default fuser digests passed. No additional random draws occur with `kappa=None`.
- **Priors:** Closed-segment eligibility, population weights, retained-set variance, fallback branches and common filtering draws are correct under the supplied settings. The 360 particle-allocation checks passed. The source test passed across 39 matched and six unmatched queries.
- **Truth isolation:** No non-oracle estimation path appears to consume truth beyond the screen's explicitly known segment boundaries. Oracle alpha construction is isolated.
- **Coverage:** Lower weighted quantiles use the filtered particles after batch `t`, before resampling. Endpoints are inclusive. Non-firing sources use local intervals. Phases are pooled within seeds, then seed statistics are averaged equally. Synthetic coverage checks passed.
- **Pairing:** Finite K values share the ungated stream number and fixed draw schedule. Infinity uses the gated stream number, so comparisons against infinity do **not** share filtering random numbers. This matches the stated design.
- **CLI:** Standard negative, NaN, `given`, null-grid and conflicting gate refusals appear correct.

## Not checked

I did not rerun the full test suite, the 1024-particle experiments, or the published numerical tables. I used the specified `.venv` interpreter and external tuned file for short, read-only checks. `git diff --cached --check` passed. No files were modified.