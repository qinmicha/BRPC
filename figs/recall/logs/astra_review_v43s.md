**One high-severity issue under your stated online requirement.** I found no direct truth leakage into the online alpha calculations and no regression in the legacy outputs I checked. I disagree with the first review’s unqualified conclusion about causality.

## Findings

### High

1. **Weights use information unavailable before the batch being tempered.** `calib/recall/alpha_rules.py:385,435–454`, `quick_theta_screen.py:507–523`.

   The default online rules use current responses through `batch_s2`. Additionally, `alpha-match`, `alpha-match-s0` and `alpha-cum` retrospectively reweight earlier batches using later observations in the query window.

   Reproduced with seed 3, reset, K=5, five segments, M=32.

   | Perturbation | Affected weight | Before → after |
   |---|---|---|
   | Add 1 to \(y_{15}\) | Stored `alpha-pop` at 15 | 0.04441 → 0.04783 |
   | Add 2 to \(y_{51}\) | `alpha-match-s0` at 50, query 51 | 0.29992 → 0.03321 |
   | Add 2 to \(y_{33}\) | `alpha-cum` at 32, query 33 | 0.06477 → 0.20699 |

   These are causal **as of the query**, but violate the stricter pre-batch requirement. `test_alpha_rules_v43.py:257–277` cannot detect this distinction. Use predictable scales and freeze each batch’s weight, or explicitly classify these as retrospective query rules.

### Medium

2. **The adjacent-pair estimator is not generally unbiased.** `alpha_rules.py:312–341,345–348`, `theta_fuse_pf.py:255–274`, `rolled_cusum_modeling_workdoc.md:5360,5400,5722–5723`.

   Even with perfect curves, the product estimates a lag-one cross-moment. In design H, seed 1000 reset, batches 8 and 9 have exact signed biases on `[0,0.5]` of **+0.357 and −2.194**. Their product is −0.783, while their mean squared bias is 2.470. Clipping a negative estimate can consequently give full weight to severely biased data.

   Parity also fails to isolate estimation errors because both residuals use the same segment smoother. Adding 0.5 to batch 1’s responses changed batch 2’s linear bias from 0.000085 to 0.00946 in my small stream. The parity test at `test_alpha_rules_v43.py:284–300` holds the smoother fixed. Reprojection only cancels a common error along the chosen derivative, with no general second-order guarantee for patched curves.

3. **The oracle weights do not minimize MSE for the implemented likelihood.** `alpha_rules.py:194–201,385–397`, `theta_fuse_pf.py:211–230`.

   Let \(G=\sum g_i^2\), \(J_f=G/s_t^2\), and \(J_0=G/\sigma_\epsilon^2\). Under the independent, calibrated-prior linear approximation, treating the scale as fixed, the constrained optimum is

   \[
   \alpha^*=\min\left(1,\frac{s_t^2}{\sigma_\epsilon^2+G b^2}\right).
   \]

   Replace \(b^2\) with \(\tau^2\) for random bias under the corresponding independence assumptions. For \(s_t^2=5\sigma_\epsilon^2\) and \(J_0b^2=4\), the optimum is 1, the true-noise oracle gives 0.2, and the fuser-scale oracle gives 0.556. With response-dependent scales and nonlinear multimodal likelihoods, even this optimum requires additional assumptions. I agree with the first review here.

4. **Exact projection can select a different mode solely from quadrature.** `alpha_rules.py:350–368`, `multiregime.py:467–480`.

   Seed 3, five-segment stream, batch 31, interval `[0.75,1]`, noiseless curve. The online 25-midpoint projection gives bias **+1.400**, versus **−0.043** on the oracle’s 401-point grid. A 3,000-midpoint check supports the latter. The grid argmin arithmetic is correct, but the approximation can substantially alter the estimated second moment. Add a near-tied-mode regression case.

5. **`--add` can produce invalid paired comparisons without any warning.** `summarize_v43.py:46–58,98–104,151–163`.

   An extra sweep containing only a new rule, with matching seed IDs but different phases, particle counts or stream configuration, is paired against the main reference. No duplicate row is necessary, so no `DIFFERS` note appears. The documented second sweep has five conditions without a repeated reference. Validate configuration and stream identities before merging.

   Separately, `--source oracle-k` produces `oracle=False` for an online gate because line 57 ignores the source’s oracle status. I reproduced this with an in-memory fixture.

### Low

6. **Reported changes and missing-value intervals are misleading.** `alpha_rules.py:455–459,493–496`, `summarize_v43.py:101–105`.

   `alpha-cum` counted 18 overridden batch/query pairs in my stream, although only 11 weights changed above \(10^{-12}\). Also, differences `[1,2,3,NaN]` produce a NaN mean alongside a finite interval because `tint` filters missing values and `np.mean` does not.

## Verified

- Perturbing truth fields and future inputs/responses preserved earlier stored weights, query weights and distance estimates for all eight online rules in the small stream.
- History closure, cache scope, running-filter ordering and independent RNG tags look correct. The screen explicitly assumes known true segment boundaries.
- Common random numbers with K=4 are correctly wired. Legacy `None`, `4`, `inf` and `alpha-oracle` outputs matched `HEAD` exactly after excluding elapsed time.
- Linear reprojection, Fisher numerator, matched indexing and normalized weights implement the documented formulas. Union cancellation requires balanced coverage multiplicity and a common derivative. Overlapping intervals alone do not ensure cancellation.
- The paired t calculation is correct for complete, genuinely paired seed vectors. Valid nonempty quarter masks have adequate derivative energy on the supported theta grid.

## Could not check

The v4.3 sweep artifacts were absent from this checkout, so I could not independently reproduce the reported tables, paired intervals or three-seed conclusions. I used the requested interpreter for short read-only checks and did not run the full suite. No files were modified.