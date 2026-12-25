# Rolled CUSUM Modeling Workdoc

## 1. Scope

This document is the maintained reference for the `rolled_cusum_260324` line.
It explains:

- what mathematical model the current code is implementing,
- which switches exist,
- how the discrepancy layer is parameterized,
- which options affect PF, BOCPD, restart, or discrepancy refresh,
- and which runner method names map to which modeling choice.

This document should be updated whenever the rolled-CUSUM path gains a new option or changes its semantics.

## 2. Layered view of the model

The code is easiest to understand as four layers.

### 2.1 Observation model

For scalar output, the working model is

$$
y_t(x) = \rho \, \eta(x, \theta_t) + \delta_t(x) + \varepsilon_t,
\qquad
\varepsilon_t \sim \mathcal N(0, \sigma_\varepsilon^2).
$$

Here:

- $\eta(x,\theta)$ is the emulator / simulator term,
- $\theta_t$ is the calibration latent state tracked by PF,
- $\delta_t(x)$ is the discrepancy term,
- $\rho$ is the simulator scale factor,
- $\sigma_\varepsilon^2$ is observation noise.

### 2.2 PF layer

The PF layer tracks $\theta_t$.
The intended design remains discrepancy-free PF weighting:

$$
w_t^{(i)} \propto w_{t-1}^{(i)}
\; p\!\left(Y_t \mid X_t, \theta_t^{(i)}, \text{simulator only}\right).
$$

Interpretation:

- PF is the latent calibration tracker.
- Discrepancy is not supposed to dominate particle identifiability.
- BOCPD-side discrepancy enrichment happens after or around PF, not inside PF weights.

### 2.3 BOCPD / expert layer

Each BOCPD expert maintains:

- a particle cloud for $\theta$,
- expert history,
- and a discrepancy state used for predictive scoring and/or refresh.

The BOCPD predictive object can be written as

$$
q_{e,t}(Y_t \mid X_t)
=
\int p(Y_t \mid X_t, \theta_t, \phi_t)
\, p(\phi_t \mid \theta_t, \mathcal D_{e,t-1})
\, p(\theta_t \mid \mathcal D_{e,t-1})
\, d\phi_t \, d\theta_t,
$$

where $\phi_t$ denotes the discrepancy-side latent object.

### 2.4 Refresh / restart layer

The code currently separates two decisions:

- BOCPD restart: structural decision about experts / restart behavior.
- Rolled-CUSUM refresh: discrepancy-memory maintenance decision.

This is important:

- the standardized gate or cumulative statistic is not meant to replace BOCPD,
- it is used to decide when discrepancy memory should be refreshed,
- and it should not change PF weights by itself.

## 3. Core discrepancy parameterizations

The current rolled-CUSUM path supports several discrepancy models through `particle_delta_mode`.

### 3.1 `shared_gp`

This is the original expert-shared discrepancy design.
For expert $e$, one residual target is formed using a PF-weighted simulator mean:

$$
r_e(x) = y(x) - \rho \sum_i w_i \, \eta(x, \theta_i).
$$

Then a single GP is fit to that expert-level residual history:

$$
\delta_e(\cdot) \sim \mathcal{GP}(0, k_\psi(\cdot,\cdot)).
$$

This gives one shared posterior for the whole expert.

### 3.2 `particle_gp_shared_hyper`

This is particle-specific discrepancy with one shared GP hyperparameter setting.

For each particle $\theta_i$, define particle-specific residuals

$$
r_e^{(i)}(x) = y(x) - \rho \, \eta(x, \theta_i).
$$

Conditioned on each particle, discrepancy is a GP posterior using the same kernel hyperparameters $\psi$:

$$
\delta_e^{(i)}(\cdot) \mid \theta_i, \mathcal D_e
\sim
\mathcal{GP\ posterior}(r_e^{(i)}, \psi).
$$

Implementation idea:

- fit one shared GP on the expert-shared residual to get a stable hyperparameter setting,
- reuse that hyperparameter set for all particle-specific residual posteriors,
- reuse kernel-factorization work across particles for efficiency.

### 3.3 `particle_gp_hyper_pool`

This keeps particle-specific residuals, but replaces a single shared hyperparameter setting by a small candidate pool.

For a small set of hyperparameters $\{\psi_h\}_{h=1}^H$,

$$
p(\delta \mid \theta_i, \mathcal D_e)
\approx
\sum_{h=1}^H \omega_{ih}
\, p(\delta \mid \theta_i, \mathcal D_e, \psi_h).
$$

Implementation intent:

- hyperparameter candidates are shared across experts / particles at configuration time,
- kernel matrices are reusable for each candidate,
- only the particle-specific residual vectors differ across particles.

This is meant to approximate a lightweight hyper-mixture without exploding cost.

### 3.4 `particle_basis`

This is the particle-specific basis-form discrepancy.

For each particle,

$$
\delta_e^{(i)}(x) = \phi(x)^\top \beta_e^{(i)}.
$$

A Bayesian linear / ridge-style posterior is fit using the particle-specific residuals:

$$
r_e^{(i)} = \Phi_e \beta_e^{(i)} + \xi,
\qquad
\xi \sim \mathcal N(0, \sigma_\delta^2 I).
$$

Current basis options:

- `particle_basis_kind="linear"`
- `particle_basis_kind="rbf"`

This branch is useful for fast ablations and for checking whether a lower-rank discrepancy parameterization behaves differently from GP discrepancy.

## 4. Prediction semantics

For a fixed expert and particle, the predictive law is approximately

$$
Y \mid X, \theta_i, \mathcal D_e
\sim
\mathcal N
\left(
\rho \, \mu_\eta(X,\theta_i) + \mu_{\delta,i}(X),
\rho^2 \sigma_\eta^2(X,\theta_i) + \sigma_{\delta,i}^2(X) + \sigma_\varepsilon^2
\right).
$$

Then the particle mixture is taken using the PF weights.

Important code-level note:

- shared discrepancy returns `mu_delta, var_delta` with batch shape,
- particle-specific discrepancy returns `mu_delta, var_delta` with batch-by-particle shape,
- the prediction path must preserve that distinction.

## 5. Restart and refresh options

### 5.1 `use_dual_restart`

Controls whether the BOCPD hybrid restart logic allows dual / partial restart behavior.
This is a BOCPD-side structural switch.

### 5.2 `use_cusum`

Master switch for the discrepancy refresh patch.
If `False`, the extra rolled-CUSUM refresh logic is inactive.

### 5.3 `cusum_mode`

Current supported values:

- `"cumulative"`
- `"standardized_gate"`

#### `cumulative`

This is the earlier cumulative drift statistic:

$$
d_t = (m_t - m_{t-1})^\top (\Sigma_{t-1} + \epsilon I)^{-1} (m_t - m_{t-1}),
$$

$$
G_t = G_{t-1} + d_t.
$$

If $G_t > h$, discrepancy memory is refreshed.

This is best interpreted as a cumulative standardized drift budget, not textbook centered CUSUM.

#### `standardized_gate`

This is the current preferred lightweight gate.
Define

$$
z_t = \sqrt{d_t},
$$

with the same Mahalanobis-type increment score $d_t$ above.
Then discrepancy memory is refreshed if the standardized move exceeds a threshold, for example:

$$
z_t > \tau_{gate}
$$

for one or more consecutive batches.

Current config controls:

- `standardized_gate_threshold`
- `standardized_gate_consecutive`

Interpretation:

- half-discrepancy handles weak sustained drift at the predictive level,
- the standardized gate is a safeguard for local latent moves that PF can absorb without BOCPD restart,
- gate-triggered action is discrepancy refresh, not full restart.

### 5.4 `cusum_recent_obs`

Controls how much recent discrepancy history is retained during a refresh.
The refresh truncates discrepancy training memory to the most recent observations instead of resetting the full expert or PF state.

## 6. Discrepancy-use switches

These are easy to confuse, so they should always be documented together.

### 6.1 `use_discrepancy`

This controls whether the main predictive side uses discrepancy.

### 6.2 `bocpd_use_discrepancy`

This controls whether BOCPD-side scoring / restart attribution uses discrepancy-aware predictive laws.

A useful interpretation is:

- `use_discrepancy=False, bocpd_use_discrepancy=False`
  means nodiscrepancy on both the predictive and BOCPD-side logic selected by that runner.
- `use_discrepancy=False, bocpd_use_discrepancy=True`
  is the half-discrepancy style split.
- `use_discrepancy=True, bocpd_use_discrepancy=True`
  is the fully discrepancy-aware variant.

When reading code or experiments, always check both switches together.

## 7. Current configuration summary

### 7.1 Restart / refresh controls

- `restart_impl`
  - use `rolled_cusum_260324` for this line.
- `use_dual_restart`
- `use_cusum`
- `cusum_mode`
- `cusum_threshold`
- `cusum_recent_obs`
- `cusum_cov_eps`
- `standardized_gate_threshold`
- `standardized_gate_consecutive`

### 7.2 Hybrid BOCPD controls

- `hybrid_tau_delta`
- `hybrid_tau_theta`
- `hybrid_tau_full`
- `hybrid_delta_share_rho`
- `hybrid_pf_sigma_mode`
- `hybrid_sigma_delta_alpha`
- `hybrid_sigma_ema_beta`
- `hybrid_sigma_min`
- `hybrid_sigma_max`

### 7.3 Discrepancy controls

- `use_discrepancy`
- `bocpd_use_discrepancy`
- `particle_delta_mode`
  - `shared_gp`
  - `particle_gp_shared_hyper`
  - `particle_gp_hyper_pool`
  - `particle_basis`
- `particle_gp_hyper_candidates`
- `particle_basis_kind`
- `particle_basis_num_features`
- `particle_basis_lengthscale`
- `particle_basis_ridge`
- `particle_basis_noise`

## 8. Current interface summary

### 8.1 BOCPD implementation file

Primary implementation:

- `calib/restart_bocpd_rolled_cusum_260324_gpytorch.py`

Key responsibilities:

- preserve the hybrid restart implementation,
- add refresh logic that is no-op-safe,
- construct discrepancy states according to `particle_delta_mode`,
- fall back to shared GP if richer discrepancy construction fails.

### 8.2 Discrepancy state file

Primary discrepancy extensions:

- `calib/particle_specific_discrepancy.py`

Current state classes:

- `ParticleSpecificGPDeltaState`
- `ParticleSpecificBasisDeltaState`

### 8.3 Likelihood hook

`calib/likelihood.py` must remain aware that discrepancy prediction can be either:

- shared across particles, or
- particle-specific via `predict_for_particles(...)`.

This is a backward-compatible interface hook, not a change of the likelihood formula itself.

## 9. Runner-level method naming

Current recommended naming style is ablation-oriented.
Examples:

- `RBOCPD_half_STDGate`
- `RBOCPD_half_STDGate_particleGP`
- `RBOCPD_half_STDGate_particleBasis`

Recommendation:

- add new variants rather than mutating these names,
- keep the method name descriptive enough that a results table is readable without digging into config.

## 10. Efficiency notes

The efficiency rationale for particle-specific discrepancy is:

- residual vectors differ across particles because $\theta_i$ changes,
- but kernel matrices only depend on $X$ and hyperparameters,
- so kernel factorizations can be shared whenever hyperparameters are shared,
- and even in a small hyper-pool, the expensive matrix work is reused candidate-by-candidate.

This is why particle-specific discrepancy is practical here despite many particles.

## 11. Recommended maintenance checklist

Whenever rolled-CUSUM code changes, update this document with:

1. the exact new config switch or method name,
2. whether it changes PF, BOCPD scoring, restart, or refresh only,
3. the mathematical object being approximated,
4. the fallback / backward-compatible behavior,
5. and at least one recommended smoke-test command.

## 12. Example smoke-test style

Use the `BRPC` environment.
Prefer a short synthetic run that exercises the modified branch, for example a small `run_one_slope(...)` call with one method entry.

The goal of the smoke test is not to validate final metrics.
It is to verify that:

- the new interface wires correctly,
- prediction shape logic is correct,
- and the modified branch can run through at least one prediction-update cycle.


## 13. Runner Invocation Reference

These are the current recommended command-line entrypoints for the synthetic rolled-CUSUM experiments.
Use the `BRPC` environment.

### 13.1 Gradual drift main/ablation/appendix

Runner:

- `calib.run_synthetic_slope_deltaCmp`

Supported profiles:

- `--profile main`
  - current default behavior for the slope script
- `--profile ablation`
  - fixed gradual-drift ablation setting
  - `mode=1`, `slope=0.0025`, `batch_size=20`, `seeds=[101,202,303,404,505]`
  - writes `ablation_gradual_metrics.csv/.xlsx`
- `--profile appendix`
  - fixed gradual appendix comparison for shared vs particle-specific discrepancy
  - writes `appendix_extension_gradual_metrics.csv/.xlsx`

Example commands:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_slope --profile main --out_dir figs/slope_main
conda run -n BRPC python -m calib.experiment_synthetic_slope --profile ablation --out_dir figs/slope_ablation
conda run -n BRPC python -m calib.experiment_synthetic_slope --profile appendix --out_dir figs/slope_appendix
```

### 13.2 Sudden change main/ablation

Runner:

- `calib.run_synthetic_suddenCmp_tryThm`

Supported profiles:

- `--profile main`
  - current default sudden-change grid behavior
- `--profile ablation`
  - fixed sudden-change ablation setting
  - `seg_len_L=80`, `delta_mag=2.0`, `batch_size=20`, `seeds=[101,202,303]`
  - writes `ablation_sudden_metrics.csv/.xlsx`
  - writes `ablation_sudden_restart_stats.csv/.xlsx`

Example commands:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_sudden --profile main --out_dir figs/sudden_main
conda run -n BRPC python -m calib.experiment_synthetic_sudden --profile ablation --out_dir figs/sudden_ablation
```

### 13.3 Mixed gradual-plus-sudden runner

Runner:

- `calib.run_synthetic_mixed_thetaCmp`

Supported profiles and preview entrypoints:

- `--profile main`
  - mixed scenario grid over `drift_scale x jump_scale x seed`
  - current defaults: `drift_scale in {0.006, 0.009}`, `jump_scale in {0.28, 0.38}`, `batch_size=20`
- `--profile ablation`
  - fixed mixed ablation setting
  - `drift_scale=0.008`, `jump_scale=0.35`, `batch_size=20`, `seeds=[101,202,303,404,505]`
- `--profile preview`
  - only generate true theta trajectories, no method run
- `--preview_only`
  - backdoor mode for visually checking the latent theta paths before launching the experiment
  - writes `mixed_theta_preview.png` and `mixed_theta_preview.csv`

Example commands:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_mixed --preview_only --out_dir figs/mixed_preview
conda run -n BRPC python -m calib.experiment_synthetic_mixed --profile main --out_dir figs/mixed_main
conda run -n BRPC python -m calib.experiment_synthetic_mixed --profile ablation --out_dir figs/mixed_ablation
```

### 13.4 Output conventions

For these runners, `--out_dir` is the main experiment artifact directory.
Typical outputs include:

- per-run `.pt` files,
- aggregate `all_metrics.csv/.xlsx`,
- `restart_mode_stats.csv/.xlsx` when restart histories are available,
- profile-specific ablation tables,
- plots saved under the chosen output directory.

When a runner gains a new profile or a new export file, update this section in the same code change.

## 12. Online Discrepancy Ablation (2026-03)

A new opt-in discrepancy-update family is available for half-discrepancy ablations.
The old behavior remains the default.

### 12.1 New switch

- `delta_update_mode="refit"`
  - existing behavior: recompute discrepancy from expert history using the current PF posterior.
- `delta_update_mode="online"`
  - new ablation behavior: discrepancy uses frozen residuals and append-only updates.
  - old residuals are not reinterpreted by future PF states.

### 12.2 Shared online discrepancy

For the shared discrepancy path, each arriving batch produces a frozen residual target

$$
\tilde r_t = y_t - \rho \sum_i w_{t,i} \eta(x_t, \theta_{t,i}),
$$

and the discrepancy GP appends these residuals over time.
Hyperparameters are fitted once on the initial frozen residual buffer and then held fixed.

This is exposed by method names such as:

- `R-BOCPD-PF-halfdiscrepancy-online`
- `RBOCPD_half_STDGate_online`

### 12.3 Particle online discrepancy

A new particle mode is available:

- `particle_delta_mode="particle_gp_online_shared_hyper"`

Its semantics are lineage-bound and frozen-residual:

- each current particle lineage owns its own discrepancy history,
- when PF resampling duplicates a parent, the children inherit the parent's discrepancy history,
- each child then appends its own new residuals from that point onward,
- old residuals are never recomputed using future particle locations.

The particle online methods use one shared GP hyperparameter setting fitted once from the shared frozen residual buffer, then keep it fixed while the particle-specific residual histories evolve online.

This is exposed by method names such as:

- `RBOCPD_half_particleGP_online`
- `RBOCPD_half_STDGate_particleGP_online`

### 12.4 Gate / refresh interpretation under online discrepancy

When `delta_update_mode="online"` is combined with the standardized gate path, gate-triggered refresh truncates the online discrepancy memory to the recent window instead of rebuilding discrepancy labels from scratch.
PF state and BOCPD structure are otherwise left unchanged by the online discrepancy update rule itself.

### 12.5 Runner coverage

The online ablation methods are wired into these runners:

- `conda run -n BRPC python -m calib.experiment_synthetic_mixed --profile ablation --out_dir ...`
- `conda run -n BRPC python -m calib.experiment_synthetic_sudden --profile ablation --out_dir ...`
- `conda run -n BRPC python -m calib.experiment_synthetic_slope --profile ablation --out_dir ...`

The CLI entrypoints are unchanged; the new behavior is selected by the method table entries inside each runner.



## 14. Dynamic Online Discrepancy Filtering (2026-03)

The repository now supports a second online discrepancy family in addition to the existing frozen-residual append-only mode.
The old default behavior is still unchanged.

### 14.1 Mode split

- `delta_update_mode="refit"`
  - original behavior.
  - discrepancy labels are rebuilt offline from the current PF posterior over the retained expert history.
- `delta_update_mode="online"`
  - existing frozen-residual append-only ablation.
  - new residuals are appended, but the latent discrepancy state is still the same static GP conditioned on all appended residuals.
- `delta_update_mode="online_dynamic"`
  - new dynamic filtering ablation.
  - previous discrepancy posterior is first propagated into the next-time prior, then updated by the new batch.

This `online_dynamic` mode is the one intended to represent the stronger assumption that the discrepancy itself drifts over time and that newer batches should matter more than remote history.

### 14.2 Shared dynamic discrepancy model

For the half-discrepancy path we approximate the latent discrepancy by a small RBF basis expansion

$$
\delta_t(x) = \phi(x)^\top \beta_t,
$$

where the basis centers are fixed from the initialization buffer and the basis dimension is kept small for computational ease.

The latent coefficients evolve according to

$$
\beta_t \mid \mathcal D_{1:t-1} \sim \mathcal N\left(\beta_{t-1},\; P_{t-1}/\lambda + q I\right),
$$

with:

- `lambda = delta_dynamic_forgetting`
  - covariance inflation / forgetting factor,
- `q = delta_dynamic_process_noise_scale * variance_delta`
  - process-noise scale,
- `variance_delta`
  - the discrepancy variance fitted once from the initialization buffer.

After the propagation step, the new batch residuals

$$
r_t = y_t - \rho \sum_i w_{t,i}\,\eta(x_t, \theta_{t,i})
$$

are assimilated by a linear-Gaussian update in the basis state.

So the dynamic online path is not just "append one more residual".
It is explicitly:

1. take the previous discrepancy posterior,
2. inflate / diffuse it into a new prior,
3. update that prior with the new batch,
4. keep the state dimension fixed to the basis size.

### 14.3 Why this is computationally easier than exact GP online filtering

The dynamic path does **not** grow its state with the history length.
Instead it keeps only:

- a mean vector over basis coefficients,
- a small covariance matrix over the same coefficients,
- a bounded recent buffer used only for initialization and gate-triggered hard refresh.

So the cost scales with the chosen basis size rather than the total number of discrepancy observations.
This is why the dynamic particle version is also practical.

### 14.4 Particle dynamic discrepancy semantics

A new particle mode is available:

- `particle_delta_mode="particle_gp_dynamic_shared_hyper"`

Its semantics are lineage-bound.
For each expert:

- each particle lineage carries its own discrepancy coefficient mean,
- the shared basis covariance is reused across particles,
- resampling copies a parent's discrepancy state into each child lineage,
- each child then continues its own online dynamic updates,
- old particle-specific residuals are not recomputed from future particle locations.

This keeps the intended particle-specific temporal semantics while avoiding one growing exact GP per particle.

### 14.5 Hyperparameter and basis policy

To keep the ablation clean, `online_dynamic` keeps the discrepancy hyperparameters fixed after initialization.
The fitted hyperparameters only determine:

- the RBF basis lengthscale,
- the discrepancy variance scale,
- the observation-noise scale.

They are fitted once from the initial frozen residual buffer using the same gpytorch fitting helper that the existing online ablation uses.
After that, dynamic behavior comes from the recursive propagation and update, not from repeated hyperparameter retraining.

### 14.6 Buffer and refresh semantics

The dynamic path keeps a bounded recent buffer controlled by:

- `delta_dynamic_buffer_max_points`

This buffer is used for:

- initialization before the dynamic state is live,
- standardized-gate hard refresh,
- safe fallback reconstruction if the state must be rebuilt.

Under `STDGate` / standardized-gate refresh:

- `online` truncates the exact frozen-residual GP memory and rebuilds that static state,
- `online_dynamic` truncates the recent buffer and rebuilds the dynamic basis filter from the recent window only.

So the refresh is still a hard memory reset, while the per-step update remains a soft dynamic filtering update.

### 14.7 New config interface

`ModelConfig` now supports these additional knobs for the dynamic path:

- `delta_dynamic_num_features`
- `delta_dynamic_forgetting`
- `delta_dynamic_process_noise_scale`
- `delta_dynamic_prior_var_scale`
- `delta_dynamic_buffer_max_points`

These are opt-in and only affect `delta_update_mode="online_dynamic"`.
The existing `refit` and `online` modes keep their previous behavior.

### 14.8 Runner method names

The synthetic runners now expose dynamic-online variants with explicit names such as:

- `R-BOCPD-PF-halfdiscrepancy-onlineDynamic`
- `RBOCPD_half_STDGate_onlineDynamic`
- `RBOCPD_half_particleGP_onlineDynamic`
- `RBOCPD_half_STDGate_particleGP_onlineDynamic`

The corresponding runner entrypoints remain the same:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_mixed --profile ablation --out_dir figs/mixed_ablation_dynamic
conda run -n BRPC python -m calib.experiment_synthetic_sudden --profile ablation --out_dir figs/sudden_ablation_dynamic
conda run -n BRPC python -m calib.experiment_synthetic_slope --profile ablation --out_dir figs/slope_ablation_dynamic
```

### 14.9 Interpretation summary

The three discrepancy interpretations are now:

- `refit`
  - discrepancy is a history-reinterpreting predictive law attached to the current PF posterior.
- `online`
  - discrepancy is a frozen-residual static online memory.
- `online_dynamic`
  - discrepancy is a time-varying latent state filtered recursively over batches.

## 15. Experiment Execution Standards

These are the default experiment conventions unless a run explicitly overrides them.

### 15.1 Default synthetic standards

- Default particle count for synthetic BOCPD / PF experiments: `1024`.
- Default `delta_bpc_lambda` for the online-BPC comparison suite: `2.0`.
- Default large synthetic seed range: `0..24`.
- Default large synthetic configuration grids:
  - `sudden`
    - `magnitudes = [0.5, 1.0, 2.0, 3.0]`
    - `batch_sizes = [20]`
    - `seg_lens = [80, 120, 200]`
  - `slope`
    - `batch_sizes = [20]`
    - `slopes = [0.0005, 0.001, 0.0015, 0.002, 0.0025]`
  - `mixed`
    - `batch_sizes = [20]`
    - `drift_scales = [0.008]`
    - `jump_scales = [0.28, 0.38, 0.58]`
    - `total_T = 600`

### 15.2 Default method set for the large synthetic CPD suite

Unless a run is explicitly narrowed, the synthetic suite should use:

- `Proxy_None`
- `Proxy_BOCPD`
- `Proxy_wCUSUM`
- `Exact_BOCPD`
- `Exact_wCUSUM`
- `FixedSupport_None`
- `FixedSupport_BOCPD`
- `FixedSupport_wCUSUM`
- `ParticleFixedSupport_None`
- `ParticleFixedSupport_BOCPD`
- `ParticleFixedSupport_wCUSUM`
- `PF-OGP`
- `SlidingWindow-KOH`
- `BOCPD-PF-OGP`

`Exact_None` is excluded by default from long large-suite runs because the expanding-support exact path is the most numerically fragile in single-segment mode and is not needed for the core comparison.

### 15.3 Required raw payload per seed/config/method

For every retained experiment run, save enough information to regenerate tracking plots without rerunning:

- method name
- scenario/config identifiers
- seed
- batch size
- `theta`
- `theta_oracle`
- `theta_var`
- `restart_mode_hist` if applicable
- `others`
- `top0_particles_hist` if applicable
- `rmse`
- `crps_hist`
- `X_batches`
- `Y_batches`
- `y_noiseless_batches`
- `pred_mu_batches`
- `pred_var_batches`
- elapsed/runtime field

The practical rule is:

- every large experiment should keep per-run `.pt` payloads,
- and the summary directory should also keep plot-ready `.csv` files whenever a downstream paper figure is likely.

### 15.4 Mandatory confirmation before large experiments

Before launching a large experiment, explicitly confirm with the user:

- exact method list
- seed range
- scenario/configuration grid
- particle count
- key hyperparameters such as `delta_bpc_lambda`
- controller / CPD variants
- whether per-seed raw payload and tracking outputs are required
- which final metrics must be tabulated

Do not assume a previous large-experiment spec silently carries over.

### 15.5 Smoke-test cleanup rule

After a smoke test has been analyzed, delete its output folder unless the user explicitly asks to keep it.

The intent is:

- smoke tests should validate a code path,
- not pollute `figs/` with stale result folders.

### 15.6 PlantSim conventions

- Default particle count for PlantSim comparison runs: `1024`.
- For seeded PlantSim runs, preserve `seed_runs/seedXX/plantSim_results_modeY.pt`.
- For explicit single-seed PlantSim runs, preserve or regenerate theta-tracking plots.
- If inline theta-tracking plotting is disabled in the runner, a companion postprocess path must be kept available.
- For exploratory single-seed PlantSim figure runs with `modes 0/1/2`, if the user has specified the standing truncation rule, `mode 1` must be capped with:
  - `--max-batches-by-mode 1:250`
  - do not silently run full `mode 1`
- If rerunning only a subset of modes into an existing PlantSim output folder, preserve the summary rows for untouched modes when rewriting `plant_method_mode_seed_summary.csv` and `plant_method_mode_summary.csv`.

`run_plantSim_v3_std.py` now supports:

- `--seeds`
- `--max-batches-by-mode`
- profile `half_exact_damove_bc`

Example:

```bash
conda run -n BRPC python -m calib.experiment_plantsim --out_dir figs/plantSim_example --profile half_exact_da_bc --modes 0 1 2 --batch_size 4 --num_particles 1024 --seeds 13 --max-batches-by-mode 1:250
```

Move-step DA variant example:

```bash
conda run -n BRPC python -m calib.experiment_plantsim --out_dir figs/plantSim_example_damove --profile half_exact_damove_bc --modes 0 1 2 --batch_size 4 --num_particles 1024 --seeds 13
```

For this profile, `DA` means the generalized Ward-style paper PF with move-step:

- `type="paper_pf"`
- PlantSim uses 5D standardized `x`
- `paper_pf_design_x_points = 32`
- `paper_pf_design_theta_points = 7`
- default `paper_pf_sigma_obs_var = sigma_eps_s^2`
- default `paper_pf_move_theta_std_s = 0.15 / theta_sd`
- `paper_pf_move_logl_std = 0.10`

### 15.7 Synthetic representative theta-tracking bundle

For one-off paper-style theta-tracking figures on synthetic data, use:

```bash
conda run -n BRPC python tools/run_synthetic_theta_tracking_bundle.py --out_dir figs/synthetic_theta_tracking_bundle_example --num-particles 1024 --delta-bpc-lambda 2
```

This tool runs one representative configuration for:

- `sudden`
- `slope`
- `mixed`

and compares:

- `HalfRefit`
- `Exact_BOCPD`
- `Exact_wCUSUM`
- `DA`
- `BC`

It writes:

- `*_results.pt`
- `*_meta.pt`
- `*_theta_tracking.csv`
- `*_theta_tracking.png`
- `selected_config_method_summary.csv`
- `selected_config_manifest.csv`

`DA` in this bundle should default to the Ward-style paper PF with the move-step diagnostic enabled:

- `type="paper_pf"`
- `paper_pf_sigma_obs_var = 0.04`
- `paper_pf_move_theta_std = 0.15`
- `paper_pf_move_logl_std = 0.10`

## 16. Ward et al. (2021) paper PF reproduction

### 16.1 New synthetic method path

- Added a fresh opt-in synthetic method branch:
  - `type="paper_pf"`
- Code hook:
  - `calib/paper_pf_digital_twin.py`
- Native runner wiring:
  - `calib/run_synthetic_suddenCmp_tryThm.py`
  - `calib/run_synthetic_slope_deltaCmp.py`
  - `calib/run_synthetic_mixed_thetaCmp.py`

### 16.2 Intended interpretation

- This path is meant to reproduce the PF described in:
  - Ward et al. (2021), *Continuous calibration of a digital twin: Comparison of particle filter and Bayesian calibration approaches*.
- Implemented paper semantics:
  - particles over `(theta, l)`
  - fixed `rho = 1`
  - fixed measurement variance
  - GP emulator built from prior simulator runs over the calibration range
  - model-discrepancy GP included in the particle likelihood
  - resample every step
  - no rejuvenation / move kernel after resampling
- This is intentionally different from the repo’s older `DA` / `PFWithGPPrediction` path, which:
  - uses simulator-only PF likelihood,
  - then refits a residual GP for prediction.

### 16.3 Explicit assumptions required by the paper’s missing details

- The paper does **not** specify the lognormal parameters used for the PF length-scale prior.
- Therefore the synthetic reproduction fixes:
  - `paper_pf_prior_l_median = 0.30`
  - `paper_pf_prior_l_logsd = 0.50`
  - `paper_pf_l_min = 0.05`
  - `paper_pf_l_max = 3.00`
- The paper wording around `sigma^2` is ambiguous because Table 1 is written in terms of precision hyperparameters. The current reproduction interprets the Gamma priors as precision priors and uses inverse prior-mean precisions as fixed variances:
  - emulator variance `= 1 / E[lambda_eta] = 1.0`
  - discrepancy variance `= 1 / E[lambda_b] ≈ 0.03`
  - measurement variance `= 1 / E[lambda_e] ≈ 0.003`
- These assumptions should be stated whenever this path is reported as a “paper PF reproduction,” because they are not fully recoverable from the article text alone.

### 16.4 Representative comparison command

- Tool:
  - `tools/run_ward_pf_vs_brpce.py`
- Purpose:
  - compare `WardPaperPF` against `BRPC-E`
  - where `BRPC-E` is exact online-BPC with no BOCPD and no wCUSUM:
    - `type="bocpd"`
    - `mode="single_segment"`
    - `controller_name="none"`
    - `delta_update_mode="online_bpc_exact"`

Example command:

```bash
conda run -n BRPC python tools/run_ward_pf_vs_brpce.py \
  --out_dir figs/wardpf_vs_brpce_20260425 \
  --num-particles 1024 \
  --delta-bpc-lambda 2 \
  --batch-size 20 \
  --sudden-seed 13 \
  --slope-seed 13 \
  --mixed-seed 202 \
  --sudden-mag 2.0 \
  --sudden-seg-len 120 \
  --slope 0.0015 \
  --mixed-drift-scale 0.008 \
  --mixed-jump-scale 0.38 \
  --mixed-total-T 600
```

Useful sensitivity flags for this tool:

- `--paper-pf-sigma-obs-var`
- `--paper-pf-discrepancy-var`
- `--paper-pf-emulator-var`
- `--paper-pf-prior-l-median`
- `--paper-pf-prior-l-logsd`
- `--include-move-variant`
- `--paper-pf-move-theta-std`
- `--paper-pf-move-logl-std`

These were added because the default paper-style `sigma^2` choice can be much smaller than the synthetic benchmark noise level (`noise_sd = 0.2`, variance `0.04`), which can cause the paper PF to collapse onto a nearly constant theta path after very few batches.

### 16.5 Move-step diagnostic variant

- A non-paper diagnostic variant is now available:
  - `WardPaperPF_Move`
- Interpretation:
  - same likelihood as `WardPaperPF`
  - after systematic resampling, apply a simple random-walk rejuvenation step:
    - `theta <- theta + N(0, move_theta_std^2)`
    - `l <- l * exp(N(0, move_logl_std^2))`
  - then clamp back to the configured feasible ranges
- This is **not** part of the original Ward et al. method. It is a diagnostic PF-plus-move variant used to test whether the paper PF under-tracks because of particle impoverishment.

### 16.6 Synthetic-comparison DA convention

For synthetic comparison bundles and synthetic-suite experiments, the default `DA` baseline should be interpreted as the move-step Ward-paper PF:

- `type="paper_pf"`
- `paper_pf_sigma_obs_var = 0.04`
- `paper_pf_move_theta_std = 0.15`
- `paper_pf_move_logl_std = 0.10`

This is a reporting convention for synthetic baseline comparisons. It does **not** require retroactively changing unrelated historical result folders.

### 16.7 DA-only synthetic suite command

To run the synthetic large-experiment grid for the default `DA` baseline only:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_cpd_suite \
  --out_dir figs/synthetic_cpd_suite_da_seed5_np1024 \
  --scenario all \
  --seed_count 5 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --methods DA
```

This uses the standard synthetic large-experiment grids:

- sudden:
  - `magnitudes = [0.5, 1.0, 2.0, 3.0]`
  - `seg_lens = [80, 120, 200]`
  - `batch_sizes = [20]`
- slope:
  - `slopes = [0.0005, 0.001, 0.0015, 0.002, 0.0025]`
  - `batch_sizes = [20]`
- mixed:
  - `drift_scales = [0.008]`
  - `jump_scales = [0.28, 0.38, 0.58]`
  - `total_T = 600`
  - `batch_sizes = [20]`

Expected outputs include:

- `raw/all_runs.csv`
- `raw/errors.csv`
- `raw_runs/<scenario>/*.pt`
- `summary/*.csv`
- `summary/raw_payload_manifest.csv`

Expected outputs:

- raw run payloads:
  - `*_results.pt`
  - `*_meta.pt`
- plot-ready tracking CSVs:
  - `*_theta_tracking.csv`
- theta-tracking figures:
  - `*_theta_tracking.png`
- summary tables:
  - `selected_config_method_summary.csv`
  - `selected_config_manifest.csv`

### 16.8 WardPF-move + R-BOCPD synthetic comparison

A new synthetic comparison method is available:

- `WardPFMove_BOCPD`

Interpretation:

- BOCPD controller over experts
- each expert carries a `WardPaperPFConfig` particle filter with move step
- default synthetic settings:
  - `type="bocpd_paper_pf"`
  - `paper_pf_sigma_obs_var = 0.04`
  - `paper_pf_move_theta_std = 0.15`
  - `paper_pf_move_logl_std = 0.10`

This path exists to compare BOCPD over Ward-style PF memory against exact online-BPC with BOCPD (`Exact_BOCPD`, i.e. B-BRPC-E).

Example 5-seed large-experiment command:

```bash
conda run -n BRPC python -m calib.experiment_synthetic_cpd_suite \
  --out_dir figs/wardpfmove_bocpd_vs_exact_seed5_np1024_lambda2 \
  --scenario all \
  --seed_count 5 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --methods WardPFMove_BOCPD Exact_BOCPD
```

This uses the standard synthetic large-experiment grids:

- sudden:
  - `magnitudes = [0.5, 1.0, 2.0, 3.0]`
  - `seg_lens = [80, 120, 200]`
  - `batch_sizes = [20]`
- slope:
  - `slopes = [0.0005, 0.001, 0.0015, 0.002, 0.0025]`
  - `batch_sizes = [20]`
- mixed:
  - `drift_scales = [0.008]`
  - `jump_scales = [0.28, 0.38, 0.58]`
  - `total_T = 600`
  - `batch_sizes = [20]`

### 16.9 Theta-tracking output rule

For any synthetic experiment that saves per-run raw payloads:

- theta-tracking must be treated as a required output, not an optional afterthought
- either:
  - the runner writes `*_theta_tracking.png` / `*_theta_tracking.csv` directly, or
  - the same turn must add and document a companion postprocess that reconstructs those plots from raw payloads
- for any single `seed x configuration` comparison involving multiple methods, the default presentation should be a **single combined theta-tracking figure** with all methods on that figure
- per-method theta-tracking figures may still be written for diagnostics, but they do not replace the combined per-seed/per-configuration figure
- raw payloads therefore must continue to preserve enough fields to redraw theta tracking later:
  - `theta`
  - `theta_oracle` and/or `theta_star_true`
  - `batch_size`
  - `cp_times` or `cp_batches` where applicable

Generic postprocess tool for suite-style outputs:

```bash
conda run -n BRPC python tools/plot_synthetic_theta_tracking_from_raw_runs.py \
  --suite_dir figs/<synthetic_suite_dir>
```

Expected outputs:

- `theta_tracking_plots/*.png`
- `theta_tracking_plots/*.csv`
- `theta_tracking_plots/theta_tracking_manifest.csv`

### 16.10 Moderate high-dimensional projected diagnostic

A dedicated high-dimensional synthetic diagnostic runner is available:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_projected_diag_brpcf \
  --scenarios all \
  --seed_count 5 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --num_support 32 \
  --total_batches 60 \
  --batch_size 64
```

Purpose:

- defensive appendix-style scale diagnostic, not a new main benchmark
- moderate-dimensional input channel:
  - `d_x = 20`
  - `d_theta = 5`
- simulator:
  - additive ridge response with 5 simulator features over the 20D input
- discrepancy:
  - orthogonalized random Fourier feature basis projected off the simulator feature span

Data generation modes:

- `--data_mode orthogonalized_rff`
  - default and backward-compatible
  - physical response is the simulator at the latent 5D path plus an orthogonalized RFF discrepancy
  - theta RMSE is evaluated against the latent 5D path, which is also the L2 projection target under the constructed orthogonality
- `--data_mode physical_projected`
  - opt-in projected-calibration stress test
  - physical response is generated from a different nonlinear function class:
    - `zeta_t(x) = sum_j a_{t,j} g_j(x) + 0.4 h(x)`
  - simulator remains `y_s(x, theta) = phi(x)^T theta`
  - theta RMSE is evaluated against the offline L2 projection target:
    - `theta_t^dagger = (Phi^T Phi + lambda I)^(-1) Phi^T zeta_t(X_ref)`
  - default reference design:
    - `--projection_ref_size 50000`
    - `--projection_ridge 1e-6`
  - this mode does not assume the physical response is simulator plus an orthogonal discrepancy

Supported methods in this runner:

- `FixedSupport_None`
  - paper label: `BRPC-F`
  - fixed-support online-BPC with no BOCPD and no wCUSUM
  - implementation uses the single-segment controller with `controller_name = "none"`
- `Proxy_BOCPD`
  - paper label: `B-BRPC-P`
- `Proxy_wCUSUM`
  - paper label: `C-BRPC-P`
- `FixedSupport_BOCPD`
  - paper label: `B-BRPC-F`
- `Exact_BOCPD`
  - paper label: `B-BRPC-E`
- `Exact_wCUSUM`
  - paper label: `C-BRPC-E`
- `HalfRefit_BOCPD`
  - paper label: `B-BRPC-RRA`
- `SlidingWindow-KOH`
  - paper label: `BC`

Why fixed support rather than proxy for the first-pass high-dimensional BRPC path:

- the original `Proxy_BOCPD` path keeps a growing shared support and is not a sensible first-pass high-dimensional stress test at `batch_size = 64`
- `B-BRPC-F` keeps the discrepancy state at a fixed support size and is the intended scalable BRPC path for this diagnostic

Default diagnostic scenarios:

- `slope`
  - smooth 5D drift with sinusoidal modulation
- `sudden`
  - 3 abrupt jumps at roughly `0.25`, `0.50`, and `0.75` of the stream
- `mixed`
  - smooth drift plus 2 abrupt jumps at roughly `0.35` and `0.70`

Default diagnostics and outputs:

- run-level summary:
  - `summary/run_level.csv`
- aggregated scenario summary:
  - `summary/scenario_summary.csv`
- raw payloads:
  - `raw_runs/*.pt`
- theta tracking:
  - `theta_tracking_plots/*_theta_tracking.png`
  - `theta_tracking_plots/*_theta_tracking.csv`
- manifest:
  - `summary/manifest.json`

Notes on scale:

- the GPT-proposed conceptual benchmark suggested `B = 64` and `T = 300 or 600`
- for the current first-pass BRPC-F diagnostic, the runner defaults to `total_batches = 60`
- this keeps the 20D input / 5D parameter structure intact while keeping BOCPD + PF runtime reasonable at `1024` particles

Representative multi-method command:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_projected_diag_compare \
  --scenarios all \
  --seed_count 1 \
  --seed_offset 13 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --num_support 32 \
  --total_batches 60 \
  --batch_size 64 \
  --methods Proxy_BOCPD Proxy_wCUSUM FixedSupport_BOCPD Exact_BOCPD Exact_wCUSUM HalfRefit_BOCPD SlidingWindow-KOH
```

Representative physical-projected command for `DA`, `BC`, and `C-BRPC-F(lambda=1,t=0.35)`:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_physical_projected_diag_l1_t035 \
  --data_mode physical_projected \
  --scenarios all \
  --seed_count 1 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 1 \
  --num_support 128 \
  --total_batches 60 \
  --batch_size 128 \
  --projection_ref_size 50000 \
  --methods DA SlidingWindow-KOH FixedSupport_wCUSUM \
  --wcusum_threshold 0.35 \
  --wcusum_window 4 \
  --wcusum_kappa 0.25 \
  --wcusum_sigma_floor 0.25
```

Stronger jump physical-projected variant:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_physical_projected_diag_strongjump_l1_t025_seed5 \
  --data_mode physical_projected \
  --scenarios sudden mixed \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 1 \
  --num_support 128 \
  --total_batches 60 \
  --batch_size 128 \
  --projection_ref_size 50000 \
  --sudden_jump_scale 1.2 \
  --mixed_jump_scale 1.0 \
  --methods DA SlidingWindow-KOH FixedSupport_wCUSUM \
  --wcusum_threshold 0.25 \
  --wcusum_window 4 \
  --wcusum_kappa 0.25 \
  --wcusum_sigma_floor 0.25
```

Strict high-dimensional WardPF-move DA plus wider BC-window rerun:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_physical_projected_diag_strongjump_strictda_l1_t035_bc4_seed5 \
  --data_mode physical_projected \
  --scenarios sudden mixed \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 1 \
  --num_support 128 \
  --total_batches 60 \
  --batch_size 128 \
  --projection_ref_size 50000 \
  --sudden_jump_scale 1.2 \
  --mixed_jump_scale 1.0 \
  --bc_window_batches 4 \
  --methods DA SlidingWindow-KOH FixedSupport_wCUSUM \
  --wcusum_threshold 0.35 \
  --wcusum_window 4 \
  --wcusum_kappa 0.25 \
  --wcusum_sigma_floor 0.25
```

BRPC-F no-controller high-dimensional run:

```bash
conda run -n BRPC python -m calib.experiment_highdim_projected \
  --out_dir figs/highdim_physical_projected_diag_strongjump_brpcf_l1_bc4_bs32_seed5 \
  --data_mode physical_projected \
  --scenarios slope sudden mixed \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 1 \
  --num_support 128 \
  --total_batches 60 \
  --batch_size 32 \
  --projection_ref_size 50000 \
  --sudden_jump_scale 1.2 \
  --mixed_jump_scale 1.0 \
  --bc_window_batches 4 \
  --methods FixedSupport_None
```

### 16.11 Joint EnKF 1D synthetic baseline

A joint Ensemble Kalman Filter baseline is available for representative 1D synthetic scenarios:

```bash
conda run -n BRPC python tools/run_1d_joint_enkf_synthetic.py \
  --out_dir figs/joint_enkf_1d_synthetic_seed5 \
  --scenarios all \
  --seed_count 5 \
  --seed_offset 0 \
  --batch_size 20 \
  --n_ensemble 512 \
  --theta_rw_sd 0.035 \
  --beta_rw_sd 0.015
```

Interpretation:

- method name: `JointEnKF`
- state is joint:
  - `z = [theta, beta_0, ..., beta_q]`
- observation law:
  - `y(x) = y_s(x, theta) + b(x)^T beta + eps`
- EnKF updates `theta` and discrepancy-basis coefficients `beta` together from each batch
- this is not a theta-only filter followed by a separate residual GP fit

Representative scenarios in this runner:

- `slope`
  - theta-driven slope path, `theta_slope = 0.0015`, `total_T = 600`
- `sudden`
  - `seg_len_L = 120`, `delta_mag = 2.0`, `total_T = 480`
- `mixed`
  - `drift_scale = 0.008`, `jump_scale = 0.38`, `total_T = 600`

Expected outputs:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/manifest.json`
- `raw_runs/*.pt`
- `theta_tracking_plots/*_theta_tracking.png`
- `theta_tracking_plots/*_theta_tracking.csv`

Sensitivity and selected-parameter run added for the reviewer-facing EnKF baseline:

```bash
conda run -n BRPC python tools/run_1d_joint_enkf_sensitivity.py \
  --out_dir figs/joint_enkf_1d_sensitivity_seed3_grid \
  --scenarios all \
  --seed_count 3 \
  --seed_offset 0 \
  --batch_size 20 \
  --n_ensemble 512 \
  --theta_rw_grid 0.015 0.035 0.07 \
  --beta_rw_grid 0.005 0.015 0.04 \
  --inflation_grid 1.0 1.02 1.08
```

The sensitivity helper writes:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/best_by_scenario.csv`
- `summary/manifest.json`

Selection rule used for the 5-seed appendix run:

- tune by mean theta-RMSE averaged over `slope`, `sudden`, and `mixed`
- do not tune separate EnKF parameters per scenario
- selected global setting:
  - `theta_rw_sd = 0.035`
  - `beta_rw_sd = 0.04`
  - `covariance_inflation = 1.0`

Top global sensitivity rows from `figs/joint_enkf_1d_sensitivity_seed3_grid`:

| theta_rw_sd | beta_rw_sd | inflation | avg theta-RMSE | avg y-RMSE | avg y-CRPS |
|---:|---:|---:|---:|---:|---:|
| 0.035 | 0.040 | 1.00 | 0.1467 | 0.7484 | 0.4421 |
| 0.035 | 0.040 | 1.02 | 0.1498 | 0.7432 | 0.4393 |
| 0.015 | 0.040 | 1.00 | 0.1549 | 0.7251 | 0.4316 |
| 0.015 | 0.040 | 1.02 | 0.1620 | 0.7135 | 0.4254 |

Formal 1D synthetic 5-seed EnKF run:

```bash
conda run -n BRPC python tools/run_1d_joint_enkf_synthetic.py \
  --out_dir figs/joint_enkf_1d_synthetic_best_global_seed5 \
  --scenarios all \
  --seed_count 5 \
  --seed_offset 0 \
  --batch_size 20 \
  --n_ensemble 512 \
  --theta_rw_sd 0.035 \
  --beta_rw_sd 0.04 \
  --covariance_inflation 1.0
```

5-seed summary:

| scenario | theta-RMSE | y-RMSE | y-CRPS |
|---|---:|---:|---:|
| slope | 0.1094 | 0.5481 | 0.2954 |
| sudden | 0.1600 | 0.9823 | 0.6005 |
| mixed | 0.3463 | 0.6540 | 0.3943 |

### 16.12 Empirical transport-stability diagnostic

Assumption 1 should be diagnosed with the pre-update transported predictive precision, not with the post-update precision after assimilating the current batch. The diagnostic script therefore reports two replay quantities:

```text
gamma_prior_t =
lambda_max(M_{t-1}^{-1/2} A_t^T (P_t^-)^{-1} A_t M_{t-1}^{-1/2})
```

and

```text
gamma_post_t =
lambda_max(M_{t-1}^{-1/2} A_t^T C_t^{-1} A_t M_{t-1}^{-1/2}).
```

Here `P_t^- = Q_t + A_t C_{t-1} A_t^T` is the transported predictive covariance and `C_t` is the covariance after the current-batch likelihood update. `gamma_prior` is the closest empirical analogue of Assumption 1. `gamma_post` measures posterior sharpening and can exceed one even when the transport step is stable.

The earlier one-column diagnostic used `C_t^{-1}` and should be interpreted as `gamma_post`, not as Assumption 1 verification.

### 16.13 Gaussian Markov discrepancy propagation for E/F online-BPC

The exact online-BPC (`BRPC-E`, `B-BRPC-E`, `C-BRPC-E`) and fixed-support online-BPC (`BRPC-F`, `B-BRPC-F`, `C-BRPC-F`) discrepancy states now use an explicit opt-in Gaussian Markov predictive prior before scoring or assimilating a new batch.

For a previous discrepancy posterior

```text
q_{t-1}^\delta(u_{t-1}) = N(m_{t-1}, C_{t-1}),
```

the pre-update prior is

```text
m_t^- = rho_delta m_{t-1}
P_t^- = rho_delta^2 C_{t-1} + Q_delta.
```

This is the modeling object used by both:

- prequential BOCPD / controller scoring through `delta_state.predict(...)`
- the subsequent KL-regularized Gaussian posterior update

The default runner-facing `ModelConfig` settings enable the new Markov prior:

```python
delta_bpc_markov_enabled = True
delta_bpc_markov_rho = 1.0
delta_bpc_markov_process_noise_scale = 1e-5
delta_bpc_markov_process_noise_type = "kernel"
```

With the default type,

```text
Q_delta = delta_bpc_markov_process_noise_scale * K_SS,
```

where `S` is the active exact support for `BRPC-E` or the fixed inducing support `Z` for `BRPC-F`.

With `delta_bpc_markov_process_noise_type = "identity"`,

```text
Q_delta = delta_bpc_markov_process_noise_scale * I.
```

The previous implementation is still available by setting either:

```python
delta_bpc_markov_enabled = False
```

or the limiting no-drift configuration:

```python
delta_bpc_markov_rho = 1.0
delta_bpc_markov_process_noise_scale = 0.0
```

That legacy limit corresponds to `u_t = u_{t-1}` and `P_t^- = C_{t-1}`. It should be described as a no-drift carry-over discrepancy, not as a random-walk discrepancy.

Implementation hooks:

- shared E path: `SharedExactOnlineBPCDeltaState`
- shared F path: `SharedFixedSupportOnlineBPCDeltaState`
- particle-specific E/F paths: `ParticleSpecificExactOnlineBPCDeltaState` and `ParticleSpecificFixedSupportOnlineBPCDeltaState`
- runner wiring: `delta_bpc_markov_*` fields in `ModelConfig`, passed through the restart / rolled-CUSUM BOCPD builders
- mixed synthetic runner wiring: `calib/run_synthetic_mixed_thetaCmp.py` reads method-level `delta_bpc_markov_*` metadata, so the default Markov-propagated E/F variants and the legacy carry-over variants can be compared in the same run

Comparison hygiene:

- `calib/run_synthetic_mixed_thetaCmp.py` resets the Torch and NumPy RNGs at the start of each method using the experiment seed.
- This keeps online-BPC ablations paired on the same initial theta particles and stochastic resampling stream; otherwise method order can create artificial theta differences even when the theta likelihood path is unchanged.
- PF rejuvenation moves now inherit the same `use_discrepancy` flag as the PF weight update. In particular, methods with `use_discrepancy=False` do not accidentally use discrepancy-aware likelihoods inside Laplace or PMCMC move proposals after resampling.

Small mixed paired sweep, `B-BRPC-E`, `drift_scale=0.008`, `jump_scale=0.38`, `batch_size=20`, `total_T=300`, `seeds=[101,202,303]`, `num_particles=256`, `Q_delta = scale * K_SS`:

| method | theta RMSE | theta CRPS | y RMSE | y CRPS | full restarts |
|---|---:|---:|---:|---:|---:|
| old carry-over | 0.016640 | 0.024626 | 0.586009 | 0.379408 | 5.67 |
| kernel scale 1e-2 | 0.016365 | 0.026061 | 0.565621 | 0.354663 | 1.33 |
| kernel scale 1e-3 | 0.028017 | 0.028821 | 0.584318 | 0.374377 | 4.00 |
| kernel scale 1e-4 | 0.015314 | 0.025206 | 0.579070 | 0.374080 | 5.00 |

This is a small smoke-level sweep, not a paper-grid result. It suggests that kernel-shaped process noise is more relevant than identity noise for prequential predictive calibration, and that `scale=1e-2` can substantially reduce restart frequency in this mixed setting while improving y predictive metrics.

Three-scenario paired smoke sweep, `B-BRPC-E`, `Q_delta = scale * K_SS`, `num_particles=256`, `seeds=[101,202,303]`:

- slope:
  - `slope=0.0015`, `total_T=300`, `batch_size=20`
- sudden:
  - `seg_len_L=80`, `delta_mag=2.0`, `batch_size=20`
- mixed:
  - `drift_scale=0.008`, `jump_scale=0.38`, `total_T=300`, `batch_size=20`

Scenario means:

| scenario | method | theta RMSE | theta CRPS | y RMSE | y CRPS | full restarts |
|---|---|---:|---:|---:|---:|---:|
| mixed | old | 0.016640 | 0.024626 | 0.586009 | 0.379408 | 5.67 |
| mixed | k=3e-5 | 0.016641 | 0.024531 | 0.583754 | 0.377801 | 5.67 |
| mixed | k=1e-4 | 0.015314 | 0.025206 | 0.579070 | 0.374080 | 5.00 |
| mixed | k=3e-4 | 0.021020 | 0.030620 | 0.578028 | 0.371286 | 4.00 |
| mixed | k=1e-3 | 0.028017 | 0.028821 | 0.584318 | 0.374377 | 4.00 |
| mixed | k=3e-3 | 0.016343 | 0.026551 | 0.567187 | 0.361386 | 2.67 |
| mixed | k=1e-2 | 0.016365 | 0.026061 | 0.565621 | 0.354663 | 1.33 |
| mixed | k=3e-2 | 0.016198 | 0.025400 | 0.565365 | 0.351277 | 1.33 |
| slope | old | 0.014245 | 0.024332 | 0.388767 | 0.237774 | 6.67 |
| slope | k=3e-5 | 0.014245 | 0.024345 | 0.385329 | 0.235169 | 6.67 |
| slope | k=1e-4 | 0.014245 | 0.024370 | 0.379700 | 0.230995 | 6.67 |
| slope | k=3e-4 | 0.014245 | 0.024399 | 0.371136 | 0.224674 | 6.67 |
| slope | k=1e-3 | 0.014146 | 0.031965 | 0.362895 | 0.216642 | 5.00 |
| slope | k=3e-3 | 0.014033 | 0.037777 | 0.354761 | 0.208555 | 3.33 |
| slope | k=1e-2 | 0.017965 | 0.036578 | 0.349916 | 0.199303 | 2.00 |
| slope | k=3e-2 | 0.014748 | 0.050733 | 0.345839 | 0.193349 | 0.00 |
| sudden | old | 0.044201 | 0.030161 | 1.014647 | 0.689199 | 4.67 |
| sudden | k=3e-5 | 0.044226 | 0.033545 | 1.006328 | 0.684240 | 4.33 |
| sudden | k=1e-4 | 0.050504 | 0.034276 | 1.013902 | 0.688813 | 4.33 |
| sudden | k=3e-4 | 0.035032 | 0.028760 | 1.002242 | 0.679914 | 4.00 |
| sudden | k=1e-3 | 0.030030 | 0.027357 | 0.968962 | 0.657083 | 3.67 |
| sudden | k=3e-3 | 0.024514 | 0.026861 | 0.955791 | 0.645687 | 3.33 |
| sudden | k=1e-2 | 0.021044 | 0.026530 | 1.033403 | 0.704714 | 3.67 |
| sudden | k=3e-2 | 0.023275 | 0.026006 | 0.859179 | 0.555318 | 2.00 |

Overall across these three scenarios, `k=3e-2` gives the best y-CRPS mean rank and the lowest average restart count. `k=3e-3` is a more conservative compromise: it improves y metrics and restarts in all three scenarios while avoiding the very large slope theta-CRPS inflation seen at `k=3e-2`.

Artifacts:

- `figs/qkernel_sweep_smoke_20260527/metrics.csv`
- `figs/qkernel_sweep_smoke_20260527/summary.csv`
- `figs/qkernel_sweep_smoke_20260527/run.log`

C-controller smoke sweep, `C-BRPC-E`, `Q_delta = scale * K_SS`, `num_particles=256`, same three scenarios and seeds, with wCUSUM parameters:

```text
controller_stat = log_surprise_mean
warmup_batches = 3
window = 4
threshold = 0.25
kappa = 0.25
sigma_floor = 0.25
```

Scenario means:

| scenario | method | theta RMSE | theta CRPS | y RMSE | y CRPS | refresh count |
|---|---|---:|---:|---:|---:|---:|
| mixed | old | 0.016286 | 0.024571 | 0.575355 | 0.370806 | 2.00 |
| mixed | k=3e-3 | 0.016286 | 0.024571 | 0.564449 | 0.359980 | 2.00 |
| mixed | k=1e-2 | 0.016286 | 0.024571 | 0.564718 | 0.354459 | 2.00 |
| mixed | k=3e-2 | 0.016286 | 0.024571 | 0.565649 | 0.351451 | 2.00 |
| slope | old | 0.013341 | 0.024211 | 0.508721 | 0.314000 | 2.00 |
| slope | k=3e-3 | 0.014170 | 0.024114 | 0.369694 | 0.216527 | 0.00 |
| slope | k=1e-2 | 0.014170 | 0.024114 | 0.352234 | 0.201129 | 0.00 |
| slope | k=3e-2 | 0.014170 | 0.024114 | 0.345875 | 0.193353 | 0.00 |
| sudden | old | 0.039515 | 0.029138 | 1.109244 | 0.735816 | 3.00 |
| sudden | k=3e-3 | 0.039452 | 0.029079 | 0.797233 | 0.509224 | 2.00 |
| sudden | k=1e-2 | 0.039452 | 0.029079 | 0.774884 | 0.491458 | 2.00 |
| sudden | k=3e-2 | 0.039452 | 0.029079 | 0.766160 | 0.483125 | 2.00 |

Overall means:

| method | theta RMSE | theta CRPS | y RMSE | y CRPS | refresh count |
|---|---:|---:|---:|---:|---:|
| old | 0.023047 | 0.025974 | 0.731107 | 0.473540 | 2.33 |
| k=3e-3 | 0.023302 | 0.025922 | 0.577125 | 0.361910 | 1.33 |
| k=1e-2 | 0.023302 | 0.025922 | 0.563945 | 0.349015 | 1.33 |
| k=3e-2 | 0.023302 | 0.025922 | 0.559228 | 0.342643 | 1.33 |

For this C-controller path, kernel Markov propagation mainly improves the predictive law and surprise calibration. Theta metrics are nearly unchanged, while y RMSE / y CRPS improve strongly and refresh count drops or stays unchanged. The larger `k=3e-2` remains best on y metrics in this smoke, without the C-path theta-CRPS penalty seen in the B-path slope sweep.

Artifacts:

- `figs/qkernel_cbrpce_sweep_smoke_20260527/metrics.csv`
- `figs/qkernel_cbrpce_sweep_smoke_20260527/summary.csv`
- `figs/qkernel_cbrpce_sweep_smoke_20260527/run.log`

Paper rerun hooks for the kernel-Q Markov exact variants:

- `calib.run_synthetic_cpd_suite` accepts `--markov_q_scales`.
- When this flag is supplied, the runner appends explicit method names:
  - `B-BRPC-E-new-k3e-03`
  - `B-BRPC-E-new-k1e-02`
  - `B-BRPC-E-new-k3e-02`
  - `C-BRPC-E-new-k3e-03`
  - `C-BRPC-E-new-k1e-02`
  - `C-BRPC-E-new-k3e-02`
- The synthetic runner now writes event metrics for abrupt-change scenarios:
  - `precision_at2`
  - `recall_at2`
  - `f1_at2`
  - `mean_delay_at2`
- The event-matching convention is forward matching within two batches. For drifting / slope scenarios these fields are `NaN` because there is no discrete ground-truth changepoint.
- Method metadata in `summary/method_registry.csv` records `delta_bpc_markov_enabled`, `delta_bpc_markov_rho`, `delta_bpc_markov_process_noise_scale`, and `delta_bpc_markov_process_noise_type`.

Main synthetic paper-grid command, local `jumpGP` environment:

```bash
conda run -n jumpGP python -m calib.experiment_synthetic_cpd_suite \
  --out_dir figs/paper_markov_q_rerun_20260527/synthetic \
  --scenario all \
  --seed_count 25 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --markov_q_scales 0.003 0.01 0.03 \
  --methods B-BRPC-E-new-k3e-03 B-BRPC-E-new-k1e-02 B-BRPC-E-new-k3e-02 C-BRPC-E-new-k3e-03 C-BRPC-E-new-k1e-02 C-BRPC-E-new-k3e-02
```

The same command in the GitHub / README environment replaces `jumpGP` with `BRPC`.

PlantSim has a matching profile:

```bash
conda run -n jumpGP python -m calib.experiment_plantsim \
  --out_dir figs/paper_markov_q_rerun_20260527/plantsim \
  --profile markov_q_sweep \
  --markov_q_scales 0.003 0.01 0.03 \
  --modes 0 1 2 \
  --batch_size 4 \
  --num_particles 1024 \
  --seeds 0 1 2 3 4 \
  --max-batches-by-mode 1:250
```

The PlantSim profile creates the same six explicit methods and passes the Markov propagation fields into `cfg.model`. PlantSim summaries include theta/y RMSE/CRPS and restart counts; `precision@2` / `recall@2` are not defined for the current PlantSim stream unless a future runner adds ground-truth event labels.

PlantSim aggregation note:

- `run_plantSim_v3_std.py` now groups multi-seed summaries with `dropna=False`.
- This is needed because modes without `--max-batches-by-mode` have `max_batches = NaN`; pandas' default grouping drops those rows.
- The corrected `plant_method_mode_summary.csv` therefore keeps modes `0`, `1`, and `2`, not only the capped mode `1`.
- PlantSim mode `1` and `2` precision/recall are now computed from ground-truth batch-mean theta jumps:
  - default event threshold: `abs(diff(gt_theta_hist)) > 4.0` minutes
  - event matching: forward detection within two batches, same convention as synthetic `precision@2` / `recall@2`
  - mode `0` remains `NA` because it is treated as drifting / no discrete event scoring
- If an older `plant_method_mode_summary.csv` is open in Excel, Windows may prevent overwriting it. In that case use `plant_method_mode_summary_with_events.csv`, which has the same rows plus event metrics.

Main rerun artifacts from 2026-05-27 local `jumpGP` run:

- synthetic:
  - `figs/paper_markov_q_rerun_20260527/synthetic/raw/all_runs.csv`
  - `figs/paper_markov_q_rerun_20260527/synthetic/summary/scenario_method_mean_summary.csv`
  - completed `3000 / 3000` method-runs with `0` errors
- PlantSim 5-seed:
  - `figs/paper_markov_q_rerun_20260527/plantsim_seed5/plant_method_mode_seed_summary.csv`
  - `figs/paper_markov_q_rerun_20260527/plantsim_seed5/plant_method_mode_summary.csv`
  - `figs/paper_markov_q_rerun_20260527/plantsim_seed5/plant_method_mode_summary_with_events.csv`
  - completed seeds `0..4`, modes `0,1,2`, six Markov-Q exact methods

Synthetic scenario means, 25 seeds:

| scenario | method | theta RMSE | theta CRPS | y RMSE | y CRPS | restarts | precision@2 | recall@2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| mixed | B-BRPC-E-new-k3e-03 | 0.0205 | 0.0373 | 0.4382 | 0.2700 | 5.23 | 0.348 | 0.880 |
| mixed | B-BRPC-E-new-k1e-02 | 0.0189 | 0.0343 | 0.4356 | 0.2653 | 2.55 | 0.709 | 0.847 |
| mixed | B-BRPC-E-new-k3e-02 | 0.0190 | 0.0315 | 0.4338 | 0.2632 | 1.40 | 0.704 | 0.607 |
| mixed | C-BRPC-E-new-k3e-03 | 0.0169 | 0.0247 | 0.4468 | 0.2766 | 3.27 | 0.456 | 0.767 |
| mixed | C-BRPC-E-new-k1e-02 | 0.0172 | 0.0247 | 0.4405 | 0.2691 | 3.24 | 0.468 | 0.780 |
| mixed | C-BRPC-E-new-k3e-02 | 0.0168 | 0.0246 | 0.4343 | 0.2635 | 3.11 | 0.488 | 0.780 |
| slope | B-BRPC-E-new-k3e-03 | 0.0147 | 0.0360 | 0.4500 | 0.2825 | 7.19 | NA | NA |
| slope | B-BRPC-E-new-k1e-02 | 0.0152 | 0.0415 | 0.4226 | 0.2572 | 3.19 | NA | NA |
| slope | B-BRPC-E-new-k3e-02 | 0.0154 | 0.0458 | 0.3945 | 0.2319 | 1.01 | NA | NA |
| slope | C-BRPC-E-new-k3e-03 | 0.0145 | 0.0242 | 0.4887 | 0.3079 | 1.44 | NA | NA |
| slope | C-BRPC-E-new-k1e-02 | 0.0145 | 0.0242 | 0.4651 | 0.2907 | 1.68 | NA | NA |
| slope | C-BRPC-E-new-k3e-02 | 0.0145 | 0.0242 | 0.4312 | 0.2621 | 0.89 | NA | NA |
| sudden | B-BRPC-E-new-k3e-03 | 0.0209 | 0.0345 | 0.5973 | 0.3937 | 4.78 | 0.624 | 0.896 |
| sudden | B-BRPC-E-new-k1e-02 | 0.0203 | 0.0337 | 0.5920 | 0.3862 | 2.76 | 0.657 | 0.682 |
| sudden | B-BRPC-E-new-k3e-02 | 0.0218 | 0.0335 | 0.5706 | 0.3686 | 1.95 | 0.577 | 0.474 |
| sudden | C-BRPC-E-new-k3e-03 | 0.0264 | 0.0270 | 0.5827 | 0.3784 | 3.19 | 0.734 | 0.709 |
| sudden | C-BRPC-E-new-k1e-02 | 0.0266 | 0.0270 | 0.5662 | 0.3640 | 3.19 | 0.749 | 0.713 |
| sudden | C-BRPC-E-new-k3e-02 | 0.0265 | 0.0270 | 0.5608 | 0.3602 | 3.06 | 0.733 | 0.691 |

PlantSim 5-seed overall means across modes `0,1,2`:

| method | theta RMSE | theta CRPS | y RMSE | y CRPS | y rel RMSE | y rel CRPS | restarts |
|---|---:|---:|---:|---:|---:|---:|---:|
| B-BRPC-E-new-k3e-03 | 1.1316 | 0.5749 | 58054.2 | 47976.4 | 0.3818 | 0.1290 | 17.47 |
| B-BRPC-E-new-k1e-02 | 1.1865 | 0.5684 | 58496.0 | 48526.9 | 0.3848 | 0.1311 | 18.27 |
| B-BRPC-E-new-k3e-02 | 1.2147 | 0.5823 | 58813.1 | 48584.5 | 0.3840 | 0.1293 | 15.80 |
| C-BRPC-E-new-k3e-03 | 1.1180 | 0.5547 | 58710.2 | 48383.5 | 0.3819 | 0.1314 | 20.20 |
| C-BRPC-E-new-k1e-02 | 1.1487 | 0.5665 | 58417.1 | 48103.3 | 0.3809 | 0.1299 | 18.40 |
| C-BRPC-E-new-k3e-02 | 1.1327 | 0.5633 | 57741.0 | 47561.4 | 0.3796 | 0.1283 | 17.53 |

PlantSim controller tuning check:

- Seed-0 mode-1/2 tuning suggested:
  - B side: `k=3e-2`, `hazard_lambda=800`, `restart_cooldown=30`
  - C side: `k=3e-2`, `controller_wcusum_threshold=1.0`
- Full 5-seed validation did not support making these the main PlantSim defaults:
  - tuned B reduced restart count but mode-2 recall@2 dropped to `0.40`
  - tuned C reduced restart count but mode-2 recall@2 dropped to `0.43`
- Keep the original `markov_q_sweep` PlantSim table as the main robustness result unless the reporting priority explicitly favors fewer false restarts over event recall.
- A diagnostic profile exists:

```bash
conda run -n jumpGP python -m calib.experiment_plantsim \
  --out_dir figs/plantsim_tuned_example \
  --profile markov_q_plantsim_tuned \
  --markov_q_scales 0.03 \
  --modes 0 1 2 \
  --batch_size 4 \
  --num_particles 1024 \
  --seeds 0 1 2 3 4 \
  --max-batches-by-mode 1:250
```

Tuned 5-seed artifacts:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_tuned/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_tuned/plant_method_mode_summary.csv`

PlantSim result payloads now store `restart_mode_hist` and `others` for BOCPD-style methods. This is needed to diagnose whether high restart counts are full BOCPD restarts, delta-only resets, or controller refreshes.

PlantSim batch-size check:

The high restart counts in the `batch_size=4` PlantSim run are strongly tied to decision frequency. A 5-seed rerun with `batch_size=20` and mode-1 capped at `50` batches was run with the same six `markov_q_sweep` methods:

```bash
conda run -n jumpGP python -m calib.experiment_plantsim \
  --out_dir figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20 \
  --profile markov_q_sweep \
  --markov_q_scales 0.003 0.01 0.03 \
  --modes 0 1 2 \
  --batch_size 20 \
  --num_particles 1024 \
  --seeds 0 1 2 3 4 \
  --max-batches-by-mode 1:50
```

Artifacts:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary.csv`

Compared with `batch_size=4`, the C-controller path becomes much less trigger-happy:

| mode | method | y rel CRPS | restarts | precision@2 | recall@2 |
|---:|---|---:|---:|---:|---:|
| 1 | C-BRPC-E-new-k3e-03 | 0.0870 | 3.4 | 0.693 | 0.600 |
| 1 | C-BRPC-E-new-k1e-02 | 0.0850 | 4.2 | 0.760 | 0.800 |
| 1 | C-BRPC-E-new-k3e-02 | 0.0838 | 4.4 | 0.770 | 0.850 |
| 2 | C-BRPC-E-new-k3e-03 | 0.3981 | 6.0 | 0.272 | 0.447 |
| 2 | C-BRPC-E-new-k1e-02 | 0.4006 | 6.0 | 0.350 | 0.647 |
| 2 | C-BRPC-E-new-k3e-02 | 0.3943 | 6.0 | 0.325 | 0.607 |

The B-BOCPD path also reduces false restarts in mode 1, but `batch_size=20` hurts mode-2 theta and y metrics. For PlantSim reporting, `batch_size=20` is a cleaner setting for event-detection metrics, especially for `C-BRPC-E-new-k3e-02`; `batch_size=4` should be interpreted as a high-frequency monitoring setting where many false positive restarts are expected.

Mode-2 legacy check:

Because `batch_size=20` produced large mode-2 theta RMSE, a mode-2-only legacy check was run with:

- `B-BRPC-RRA`
- `B-BRPC-E-old` with `delta_bpc_markov_enabled=False`
- `C-BRPC-E-old` with `delta_bpc_markov_enabled=False`

Command shape:

```bash
conda run -n jumpGP python -c "<mode2 legacy probe>"
```

Artifacts:

- `figs/paper_markov_q_rerun_20260527/plantsim_mode2_bs20_legacy_seed5/metrics.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_mode2_bs20_legacy_seed5/summary.csv`

Summary:

| method | theta RMSE | theta CRPS | y rel RMSE | y rel CRPS | restarts | precision@2 | recall@2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| B-BRPC-E-old | 2.1203 | 0.7687 | 1.2784 | 0.3643 | 12.2 | 0.269 | 0.960 |
| C-BRPC-E-old | 2.1489 | 0.9324 | 1.3189 | 0.4040 | 6.0 | 0.272 | 0.447 |
| B-BRPC-RRA | 2.7887 | 1.0307 | 1.4988 | 0.4293 | 13.0 | 0.219 | 0.860 |

Interpretation: the large mode-2 `batch_size=20` theta RMSE is not introduced by Markov-Q propagation. It is also present in the old carry-over exact path and the refit/RRA path. The likely cause is that mode 2 uses JumpPlan-driven nonmonotone jumps; with `batch_size=20`, a single update batch is more likely to contain heterogeneous pre/post-jump observations while the calibrator still represents the batch with one current theta state.

Diagnostic command:

```bash
conda run -n BRPC python tools/compute_transport_gamma_diagnostic.py \
  --out_dir figs/transport_gamma_true_prior_post_synth_plant012_seed5_dedup \
  --synthetic_raw_dir figs/synthetic_representative_sensitivity_seed5_np1024_20260426_234803/raw_runs \
  --include_plant \
  --plant_modes 0 1 2 \
  --plant_seed_count 5 \
  --plant_batch_size 4 \
  --plant_max_batches 250 \
  --lengthscale 1.0 \
  --variance 0.01 \
  --obs_noise 0.0025 \
  --lambda_delta 1.0
```

Outputs:

- `gamma_run_level.csv`
- `gamma_summary.csv`
- `manifest.json`

`lambda_delta` only affects `gamma_post` through the effective likelihood noise `R_eff = lambda_delta R`; `gamma_prior` is a transport-only quantity.

Summary from `figs/transport_gamma_true_prior_post_synth_plant012_seed5_dedup`:

| dataset | scenario | gamma_prior median | gamma_prior p90 | gamma_prior max | frac prior <= 1 | gamma_post median | gamma_post p90 | gamma_post max | frac post <= 1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PlantSim | mode0 | 0.1668 | 0.5630 | 0.9110 | 1.0000 | 0.5846 | 1.3127 | 2.1409 | 0.7510 |
| PlantSim | mode1 | 0.1668 | 0.5630 | 0.9110 | 1.0000 | 0.5846 | 1.3127 | 2.1409 | 0.7510 |
| PlantSim | mode2 | 0.1532 | 0.5278 | 0.9877 | 1.0000 | 0.5846 | 1.2799 | 2.1394 | 0.7726 |
| Synthetic 1D | slope | 0.9999 | 1.0000 | 1.0000 | 0.9724 | 1.0667 | 1.2990 | 1.9867 | 0.0000 |
| Synthetic 1D | sudden | 1.0000 | 1.0000 | 1.0000 | 0.9391 | 1.0836 | 1.3329 | 1.9844 | 0.0000 |
| Synthetic 1D | mixed | 0.9999 | 1.0000 | 1.0000 | 0.9517 | 1.0666 | 1.2990 | 1.9844 | 0.0000 |

By default, synthetic designs are deduplicated and reported as `exact_gp_replay` because this script replays a generic exact-GP transport on the saved `X_batches`; it is not a comparison of E/F/P internal state representations. Use `--keep_synthetic_methods` only to reproduce duplicate method labels from saved payloads.

### 16.13 Joint EnKF PlantSim baseline

PlantSim EnKF uses the same joint state idea as the 1D runner:

```text
z = [theta_s, beta_0, ..., beta_q],
```

where `theta_s` and `x` are in the standardized PlantSim space. The simulator channel is the trained standardized NN emulator, and the discrepancy channel uses RFF basis features over the standardized 5D plant input.

Runner:

```bash
conda run -n BRPC python tools/run_plantsim_joint_enkf.py \
  --out_dir figs/plantsim_joint_enkf_best_global_seed5 \
  --modes 0 1 2 \
  --seed_count 5 \
  --seed_offset 0 \
  --batch_size 4 \
  --max-batches-by-mode 1:250 \
  --n_ensemble 512 \
  --theta_rw_sd 0.035 \
  --beta_rw_sd 0.04 \
  --covariance_inflation 1.0 \
  --num_basis 32 \
  --basis_lengthscale 1.0
```

Outputs:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/manifest.json`
- `raw_runs/*.pt`
- `theta_tracking_plots/*_theta_tracking.png`
- `theta_tracking_plots/*_theta_tracking.csv`

5-seed summary from `figs/plantsim_joint_enkf_best_global_seed5`:

| scenario | theta-RMSE | y-RMSE | y-CRPS |
|---|---:|---:|---:|
| mode0 | 5.8881 | 115859.1509 | 96874.5835 |
| mode1 | 9.0465 | 82678.5437 | 68780.8173 |
| mode2 | 5.1040 | 122224.0745 | 101716.3782 |

`SlidingWindow-KOH` in this high-dimensional runner is implemented as a generalized sliding-window KOH profile step:

- simulator remains linear in the 5D calibration parameter
- discrepancy is modeled with an RBF GP over the 20D input
- at each update, the KOH parameter estimate is the generalized least-squares solution under the current GP covariance on the sliding window

Notes on the proxy path in this diagnostic:

- `Proxy_BOCPD` / `Proxy_wCUSUM` use the same `online_bpc_proxy_stablemean` memory parameterization as the main synthetic benchmark
- unlike fixed support, proxy still carries a growing support within each segment
- therefore these proxy variants are diagnostic-only here; they are not the preferred scalable high-dimensional path

Targeted fixed-support controller tuning helper:

```bash
conda run -n BRPC python tools/run_highdim_fixedsupport_tuning.py \
  --out_dir figs/highdim_fixedsupport_tuning \
  --scenarios all \
  --seed 13 \
  --delta_bpc_lambda 2 \
  --num_support 32 \
  --total_batches 60
```

This helper runs a targeted controller grid on the moderate high-dimensional diagnostic for:

- `FixedSupport_BOCPD` (`B-BRPC-F`)
- `FixedSupport_wCUSUM` (`C-BRPC-F`)

with:

- batch sizes:
  - `64`
  - `128`
- particle counts:
  - `1024`
  - `2048`

BOCPD tuning grid:

- `hazard_lambda = 200, restart_margin = 1, restart_cooldown = 10`
- `hazard_lambda = 400, restart_margin = 2, restart_cooldown = 20`
- `hazard_lambda = 800, restart_margin = 4, restart_cooldown = 20`
- `hazard_lambda = 1600, restart_margin = 4, restart_cooldown = 30`

wCUSUM tuning grid:

- `window = 4, threshold = 0.25, kappa = 0.25, sigma_floor = 0.25`
- `window = 4, threshold = 0.50, kappa = 0.25, sigma_floor = 0.25`
- `window = 8, threshold = 0.50, kappa = 0.50, sigma_floor = 0.50`
- `window = 8, threshold = 1.00, kappa = 0.50, sigma_floor = 0.50`

Selected multi-seed appendix helper for the moderate high-dimensional diagnostic:

```bash
conda run -n BRPC python tools/run_highdim_selected_appendix.py \
  --out_dir figs/highdim_selected_appendix \
  --scenarios all \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --num_support 32 \
  --total_batches 60 \
  --batch_size 128
```

This helper runs the selected appendix method set:

- `DA`
  - high-dimensional move-step direct-assimilation PF baseline
  - this is the default `DA` interpretation for the high-dimensional synthetic diagnostic
- `BC`
- `B-BRPC-F`
  - `hazard_lambda = 400`
  - `restart_margin = 2`
  - `restart_cooldown = 640`
  - note:
    - `restart_cooldown` is observation-level in the current R-BOCPD implementation
    - with `batch_size = 128`, this corresponds to a 5-batch cooldown
- `C-BRPC-F`
  - `window = 4`
  - `threshold = 0.25`
  - `kappa = 0.25`
  - `sigma_floor = 0.25`

Expected outputs:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/selected_manifest.json`
- `theta_tracking_plots/*.png`
- `theta_tracking_plots/*.csv`
- `theta_tracking_plots_combined/*.png`
- `theta_tracking_plots_combined/*.csv`

High-dimensional runner theta-tracking rule:

- every `calib.run_synthetic_highdim_projected_diag` run must write combined theta-tracking plots and CSVs, not only per-method plots
- required combined outputs:
  - `theta_tracking_plots_combined/*_theta_tracking.png`
  - `theta_tracking_plots_combined/*_theta_tracking.csv`
  - `theta_tracking_plots_combined/theta_tracking_manifest.csv`
- one combined figure should be written per `scenario x seed x data_mode x batch_size x total_batches`
- all methods run for that seed/configuration should appear on the same combined figure
- if a run is interrupted after raw payloads are written, regenerate combined plots from `summary/run_level.csv` and `raw_runs/*.pt` before reporting results

Standard-BOCPD variant of the selected high-dimensional appendix helper:

```bash
conda run -n BRPC python tools/run_highdim_selected_appendix.py \
  --out_dir figs/highdim_selected_appendix_standard \
  --scenarios all \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --num_support 128 \
  --total_batches 60 \
  --batch_size 128 \
  --fixedsupport_standard_bocpd
```

Interpretation:

- `B-BRPC-F` uses standard BOCPD:
  - `bocpd_mode = "standard"`
  - no hard restart controller
  - no cooldown semantics
  - `hazard_lambda = 400`
- `C-BRPC-F` remains the selected wCUSUM controller:
  - `window = 4`
  - `threshold = 0.25`
  - `kappa = 0.25`
  - `sigma_floor = 0.25`
- this selected standard-BOCPD appendix run uses `num_support = 128`
- `DA` and `BC` are included unchanged

Important correction on the high-dimensional `DA` baseline:

- the earlier high-dimensional `DA` path based on `HighDimMovePF` is **not** a strict WardPF implementation
- it is a direct-assimilation move-step PF analogue only
- it does **not** carry the discrepancy lengthscale inside the particle state
- it does **not** evaluate the Ward-style joint emulator-plus-discrepancy Gaussian likelihood
- therefore those earlier high-dimensional `DA` results must not be used as evidence for the joint-PF-vs-separated-discrepancy question

Strict high-dimensional `DA` correction workflow:

```bash
conda run -n BRPC python tools/rebuild_highdim_selected_appendix_strict_da.py \
  --source_dir figs/highdim_selected_appendix_standard_seed5_np1024_bs128_ns128_20260427_101723 \
  --out_dir figs/highdim_selected_appendix_standard_strictDA_seed5_np1024_bs128_ns128
```

This helper:

- copies the non-`DA` raw payloads from the source selected appendix directory
- reruns only `DA` under the strict high-dimensional WardPF generalization
- regenerates:
  - `summary/run_level.csv`
  - `summary/scenario_summary.csv`
  - `summary/selected_manifest.json`
  - `theta_tracking_plots/*.png`
  - `theta_tracking_plots/*.csv`
  - `theta_tracking_plots_combined/*.png`
  - `theta_tracking_plots_combined/*.csv`

Interpretation of the strict high-dimensional `DA`:

- particles over `(theta, l)`
- `theta` is vector-valued with `d_theta = 5`
- `l` is a shared scalar lengthscale carried in each particle and updated by log-random-walk move steps
- emulator likelihood is built from a GP over a prior simulator design on the joint `(x, theta)` input
- discrepancy enters through the Ward-style batch covariance term
- this is the correct high-dimensional baseline for any comparison about joint PF versus separated discrepancy updates

One-seed fixed-support support/cooldown sweep helper:

```bash
conda run -n BRPC python tools/run_highdim_fixedsupport_support_sweep.py \
  --out_dir figs/highdim_fixedsupport_support_sweep \
  --scenarios all \
  --seed 13 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --total_batches 60 \
  --batch_size 128
```

This helper is for pre-appendix tuning only. It runs:

- `B-BRPC-F_h400_m2_c20`
- `B-BRPC-F_h400_m2_c640`
- `C-BRPC-F_w4_t025_k025_sf025`

over:

- `num_support in {32, 64, 128, 256}`

Expected outputs:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/support_sweep_manifest.json`
- `theta_tracking_plots_combined/*_theta_tracking.png`
- `theta_tracking_plots_combined/*_theta_tracking.csv`

Plotting rule for this sweep:

- one combined theta-tracking figure per `scenario x seed x num_support`
- all competing methods for that support size must appear on the same figure

DA default rule for synthetic experiments:

- whenever a synthetic comparison includes `DA`, the default meaning is the move-step `WardPF_move` family baseline
- in one-dimensional synthetic experiments this is the existing `WardPF_move` path
- in the moderate high-dimensional diagnostic the default `DA` should be the strict high-dimensional WardPF generalization with particles over `(theta, l)`
- the old direct-assimilation move-step PF analogue should be treated as debug-only and, if needed, exposed under a separate non-default method name such as `DA_Analogue`

Representative one-dimensional sensitivity helper:

```bash
conda run -n BRPC python tools/run_synthetic_representative_sensitivity.py \
  --out_dir figs/synthetic_representative_sensitivity \
  --seed_count 5 \
  --seed_offset 0 \
  --num_particles 1024
```

This helper is intentionally not a full benchmark sweep. It runs representative controller-sensitivity experiments on the one-dimensional synthetic benchmark for:

- `B-BRPC-E` BOCPD settings:
  - `h200_m1_c10`
  - `h400_m2_c20`
  - `h800_m4_c20`
  - `h1600_m4_c30`
- `C-BRPC-E` wCUSUM settings:
  - `w4_t025_k025_sf025`
  - `w4_t050_k025_sf025`
  - `w8_t050_k050_sf050`
  - `w8_t100_k050_sf050`

Representative configurations:

- sudden:
  - `magnitude = 2.0`
  - `seg_len = 120`
  - `batch_size = 20`
- slope:
  - `slope = 0.0015`
  - `batch_size = 20`
  - uses the established theta-driven slope path (`mode = 1`)
- mixed:
  - `drift_scale = 0.008`
  - `jump_scale = 0.38`
  - `batch_size = 20`
  - `total_T = 600`

Expected outputs:

- `summary/run_level.csv`
- `summary/scenario_summary.csv`
- `summary/selected_manifest.json`
- `summary/theta_tracking_manifest.csv`
- `summary_plots/*.png`
- `theta_tracking_plots/*.png`
- `theta_tracking_plots/*.csv`

Event-quality postprocess for this representative sensitivity run:

```bash
conda run -n BRPC python tools/postprocess_synthetic_representative_sensitivity_cp.py \
  --results_dir figs/synthetic_representative_sensitivity_seed5_np1024_20260426_234803 \
  --tolerance 2
```

This postprocess reads the saved `raw_runs/*.pt` payloads and computes event-based
restart quality metrics for the representative one-dimensional sensitivity study
without rerunning the model experiments.

Metric definition:

- only `sudden` and `mixed` receive event metrics
- `slope` has no true discrete changepoints, so its event metrics are recorded as `NaN`
- a detection counts as a true positive only if it occurs in the forward window
  `[tau, tau + 2]` for a true changepoint batch `tau`
- no credit is given for early restarts

Expected outputs:

- `summary/cp_quality_run_level.csv`
- `summary/run_level_with_cp_quality.csv`
- `summary/cp_quality_scenario_summary.csv`
- `summary/cp_quality_family_range_summary.csv`

Current empirical takeaways from the completed representative one-dimensional sensitivity run
(`figs/synthetic_representative_sensitivity_seed5_np1024_20260426_234803`):

- the main qualitative controller conclusion is stable across the tested hyperparameter grids
- `B-BRPC-E` remains a high-restart controller family
  - slope restart range:
    - `13.2 -- 13.4`
  - sudden restart range:
    - `9.6 -- 9.8`
  - mixed restart range:
    - `12.6 -- 13.0`
- `C-BRPC-E` remains a lower-restart controller family
  - slope restart range:
    - `4.6 -- 5.0`
  - sudden restart range:
    - `3.0 -- 3.2`
  - mixed restart range:
    - `3.2 -- 3.4`
- event-quality metrics confirm that `C-BRPC-E` is not merely under-restarting
  - sudden:
    - `B-BRPC-E`
      - `precision@2 = 0.286 -- 0.293`
      - `recall@2 = 0.933`
      - `F1@2 = 0.436 -- 0.444`
      - `mean delay = 0.10 -- 0.17`
    - `C-BRPC-E`
      - `precision@2 = 0.700 -- 0.867`
      - `recall@2 = 0.733 -- 0.867`
      - `F1@2 = 0.714 -- 0.867`
      - `mean delay = 0.0`
  - mixed:
    - `B-BRPC-E`
      - `precision@2 = 0.154 -- 0.159`
      - `recall@2 = 1.0`
      - `F1@2 = 0.267 -- 0.275`
      - `mean delay = 0.2 -- 0.3`
    - `C-BRPC-E`
      - `precision@2 = 0.533 -- 0.600`
      - `recall@2 = 0.9 -- 1.0`
      - `F1@2 = 0.667 -- 0.747`
      - `mean delay = 0.1 -- 0.3`
- interpretation:
  - `B-BRPC-E` misses very few true changepoints but over-restarts heavily, so its precision is poor
  - `C-BRPC-E` substantially reduces restart burden and improves event-level quality, at the cost of a predictable `y`-RMSE tradeoff

Current empirical takeaways from the completed single-seed high-dimensional comparison
(`figs/highdim_projected_diag_compare_seed13_20260426`):

- the moderate-dimensional projected diagnostic does not break the projected-calibration story
- the main failure mode is still controller-side, not state-side
- in this generator, `BC` is competitive because:
  - the simulator is linear in the 5D calibration parameter
  - the discrepancy basis is explicitly orthogonalized against the simulator feature span
- fixed-support BRPC remains the more relevant scalable BRPC path than expanding-support Exact or Proxy

Single-seed comparison summary:

- slope:
  - `B-BRPC-F`
    - `theta_rmse = 0.139`
    - `y_rmse = 0.413`
    - `restart_count = 33`
  - `C-BRPC-E`
    - `theta_rmse = 0.155`
    - `y_rmse = 0.476`
    - `restart_count = 9`
  - `BC`
    - `theta_rmse = 0.042`
    - `y_rmse = 0.370`
    - `restart_count = 0`
- sudden:
  - `B-BRPC-F`
    - `theta_rmse = 0.151`
    - `y_rmse = 0.439`
    - `restart_count = 37`
    - `F1@2 = 0.150`
  - `C-BRPC-E`
    - `theta_rmse = 0.162`
    - `y_rmse = 0.478`
    - `restart_count = 9`
    - `F1@2 = 0.500`
  - `B-BRPC-RRA`
    - `theta_rmse = 0.104`
    - `y_rmse = 0.379`
    - `restart_count = 23`
  - `BC`
    - `theta_rmse = 0.093`
    - `y_rmse = 0.423`
    - `restart_count = 0`
- mixed:
  - `B-BRPC-F`
    - `theta_rmse = 0.100`
    - `y_rmse = 0.383`
    - `restart_count = 31`
    - `F1@2 = 0.121`
  - `C-BRPC-E`
    - `theta_rmse = 0.180`
    - `y_rmse = 0.502`
    - `restart_count = 9`
    - `F1@2 = 0.182`
  - `B-BRPC-RRA`
    - `theta_rmse = 0.113`
    - `y_rmse = 0.372`
    - `restart_count = 24`
  - `BC`
    - `theta_rmse = 0.071`
    - `y_rmse = 0.389`
    - `restart_count = 0`

Interpretation of this high-dimensional single-seed comparison:

- `B-BRPC-F` tracks reasonably in theta and y, so the projected fixed-support state is viable in `d_x=20, d_theta=5`
- the dominant issue is still over-restart under BOCPD-style control
- score-based control reduces restart burden sharply, but can be conservative and can sacrifice predictive accuracy
- because the generator is structured and orthogonalized, `BC` should be interpreted as a strong structured baseline here, not as evidence that sliding-window KOH dominates BRPC in general

Practical lesson from the recent high-dimensional tuning cycle:

- the first selected high-dimensional appendix setup with `num_support = 32` is too fragile to be treated as the default scalable fixed-support setting
- for the next multi-seed appendix pass, the selected fixed-support runs were moved to:
  - `num_support = 128`
  - `batch_size = 128`
  - `num_particles = 1024`
- the current appendix-standard run also switches `B-BRPC-F` from hard-restart R-BOCPD to standard BOCPD
  - motivation:
    - isolate the predictive-mixture effect without layering an additional hard-restart controller
    - avoid letting cooldown tuning dominate the appendix narrative
## 2026-05-28 PlantSim bs=20 final add-ons: RRA, BC(80), DA, and tracking export

After the main `plantsim_seed5_bs20` Markov-Q sweep, the bs=20 summary was extended with the requested legacy/non-BOCPD baselines and one tracking export.

### Added methods in the merged bs=20 summary

The merged PlantSimulation bs=20 summary now includes:

- `B-BRPC-E-new-k3e-03`
- `B-BRPC-E-new-k1e-02`
- `B-BRPC-E-new-k3e-02`
- `C-BRPC-E-new-k3e-03`
- `C-BRPC-E-new-k1e-02`
- `C-BRPC-E-new-k3e-02`
- `B-BRPC-RRA`
- `BC`
- `DA`

The main files are:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary_mean_std.csv`

`plant_method_mode_summary_mean_std.csv` is the preferred reporting table for the paper-style aggregation because it includes mean and standard deviation columns for theta RMSE/CRPS, y RMSE/CRPS, y relative RMSE/CRPS, restart counts, and event metrics where applicable.

### B-BRPC-RRA bs=20 rerun

`B-BRPC-RRA` was rerun for 5 seeds, modes 0/1/2, batch size 20, with the mode-1 cap matching the main bs=20 run. The standalone artifacts are:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_brrpc_rra/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_brrpc_rra/plant_method_mode_summary.csv`

The rows were then merged into the main `plantsim_seed5_bs20` summary files above.

### BC(80) and DA/WardPF bs=20 baselines

The 80-observation sliding-window KOH baseline was run as method `BC` with `window_size=80`. The Ward/Wald particle-filter data-assimilation baseline was run as method `DA` with `num_particles=1024`. Both were run for 5 seeds, modes 0/1/2, batch size 20, with the same mode-1 cap used by the main bs=20 run.

Standalone artifacts:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_bc80_da/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_bc80_da/plant_method_mode_summary.csv`

These rows were also merged into the main `plantsim_seed5_bs20` summary files.

### Theta tracking export

For a representative hard case, theta tracking was exported for mode 2, seed 2, batch size 20. The plotted methods are:

- true theta
- `BC(80)`
- `DA`
- `B-BRPC` using `B-BRPC-E-new-k1e-02`
- `C-BRPC` using `C-BRPC-E-new-k3e-02`
- `B-BRPC-RRA`

Outputs:

- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_mode2_bs20/theta_tracking_seed02_mode2_bs20.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_mode2_bs20/theta_tracking_seed02_mode2_bs20_wide.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_mode2_bs20/theta_tracking_seed02_mode2_bs20.png`

The long CSV stores `seed`, `mode`, `batch_size`, `batch_idx`, `obs_start`, `series`, `theta`, `is_true_cp`, and `did_restart`, so plotting style changes can be made without rerunning PlantSimulation.

### Three-mode theta tracking export

The same method set was also exported for all three PlantSimulation modes using seed 2 and batch size 20. Each mode has one PNG and both long/wide CSV files:

- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode0_bs20.png`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode0_bs20.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode0_bs20_wide.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode1_bs20.png`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode1_bs20.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode1_bs20_wide.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode2_bs20.png`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode2_bs20.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode2_bs20_wide.csv`

## 2026-05-28 WardPF / DA PlantSimulation diagnosis

The bad `DA` rows in the bs=20 PlantSimulation table were checked against the `paper_pf` branch in `calib/run_plantSim_v3_std.py`.

### Standardization status

The `paper_pf` path is not using raw PlantSimulation scale directly. It receives:

- `Xb_s = batch_X_base_to_s(gt, Xb)`
- `yb_s = batch_y_to_s(gt, yb)`
- standardized theta bounds `theta_lo_s`, `theta_hi_s`

Predictions are converted back to raw y through `_raw_pred_from_standardized(...)` for RMSE/CRPS reporting. Therefore the main issue is not missing y/X standardization.

### Identified tuning issue

The default WardPF move scale was:

```python
paper_pf_move_theta_std_s = 0.15 / gt.theta_sd
```

For the current PlantSimulation transform, `gt.theta_sd` is about `8.39`, so this is only about `0.0179` in standardized theta, or `0.15` raw minutes per batch. This is too small for mode 0/2 streams where theta can move over a large part of the `[3, 21]` minute range. The saved old DA trajectory for seed 2, mode 2 drifted toward the upper boundary and stayed near `20` while truth returned toward low theta values.

The original WardPF branch also hard-coded several GP/prior settings:

- `prior_l_median=0.30`
- `prior_l_logsd=0.50`
- `l_min=0.05`, `l_max=3.0`
- `discrepancy_var=1/(10/0.3)`
- `emulator_var=1.0`
- `x_domain=[(-3, 3)] * 5`

These are now exposed through method metadata in `calib/run_plantSim_v3_std.py` as:

- `paper_pf_emulator_var`
- `paper_pf_discrepancy_var`
- `paper_pf_x_domain_radius`
- `paper_pf_prior_l_median`
- `paper_pf_prior_l_logsd`
- `paper_pf_l_min`
- `paper_pf_l_max`

Existing behavior is preserved when these keys are not supplied.

### Sanity sweep

A diagnostic sweep was run on seed 2, mode 2, bs=20:

- output: `figs/paper_markov_q_rerun_20260527/wardpf_sanity_seed02_bs20/wardpf_sanity_seed02_bs20.csv`

With 128 particles, changing only the motion/noise/lengthscale settings gave:

- old-like DA: theta RMSE `10.72`, y_rel_CRPS `1.54`
- move `1.0` raw min: theta RMSE `3.96`, y_rel_CRPS `0.82`
- move `2.0`, sigma_obs `0.1`: theta RMSE `2.69`, y_rel_CRPS `0.59`
- move `3.0`, sigma_obs `0.2`, lengthscale median `1.0`: theta RMSE `2.08`, y_rel_CRPS `0.54`

A 1024-particle tuned check was then run for seed 2 and all modes:

- output: `figs/paper_markov_q_rerun_20260527/wardpf_tuned_seed02_bs20/wardpf_tuned_seed02_bs20.csv`
- tuned setting: move `3.0` raw min, `sigma_obs=0.2` in standardized y, lengthscale median `1.0`, `l_min=0.2`, `l_max=6.0`

Results:

- mode 0: theta RMSE `2.53`, y_rel_CRPS `0.45`
- mode 1: theta RMSE `3.18`, y_rel_CRPS `0.28`
- mode 2: theta RMSE `2.83`, y_rel_CRPS `0.59`

This confirms that the old DA/WardPF baseline was primarily undertuned for PlantSimulation, especially in theta random-walk/rejuvenation scale and GP lengthscale prior. It should not be reported as a well-tuned PlantSimulation WardPF baseline without a tuned variant or a clear note that it is the literal/default Ward-style implementation.

### 5-seed tuned WardPF rerun and summary replacement

The tuned WardPF setting was promoted to an explicit runner profile:

```bash
conda run -n BRPC python -m calib.run_plantSim_v3_std \
  --out_dir figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned \
  --profile wardpf_tuned \
  --modes 0 1 2 \
  --batch_size 20 \
  --num_particles 1024 \
  --seeds 0 1 2 3 4 \
  --max-batches-by-mode 1:50
```

The profile keeps the method label `DA` but uses the tuned WardPF settings:

- `paper_pf_move_theta_std_raw=3.0`
- `paper_pf_sigma_obs_var=0.20**2`
- `paper_pf_prior_l_median=1.0`
- `paper_pf_l_min=0.20`
- `paper_pf_l_max=6.0`
- `paper_pf_design_x_points=32`
- `paper_pf_design_theta_points=7`

Standalone tuned outputs:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned/plant_method_mode_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned/plant_method_mode_summary_mean_std.csv`

The main bs=20 summary tables had their old `DA` rows replaced with tuned `DA` rows for:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary.csv`

The old `DA` rows were backed up under:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/legacy_DA_before_wardpf_tuned_replacement/`

At replacement time, `plant_method_mode_summary_mean_std.csv` was locked by another program, so the tuned replacement table was written to:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary_mean_std_tuned_DA.csv`

The tuned 5-seed `DA` means are:

- mode 0: theta RMSE `2.1689`, theta RMSE std `0.3399`, y_rel_RMSE `0.8751`, y_rel_CRPS `0.3871`
- mode 1: theta RMSE `3.0774`, theta RMSE std `0.1533`, y_rel_RMSE `0.3497`, y_rel_CRPS `0.2540`
- mode 2: theta RMSE `2.7745`, theta RMSE std `0.7848`, y_rel_RMSE `1.0875`, y_rel_CRPS `0.4754`

Important metric note: the old `y_rel_rmse` column in `calib/run_plantSim_v3_std.py` was not `y_rmse / scale(y)`. It was a pointwise relative error:

```python
sqrt(mean(((y_pred - y_true) / max(abs(y_true), q05(abs(y_true))))**2))
```

This can reverse the ordering relative to absolute y RMSE when errors concentrate in different y-magnitude regions. A consistency check was written to:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/y_metric_consistency_check.csv`

For example, in mode 2:

- `B-BRPC-E-new-k3e-02`: pointwise y RMSE `185791`, current pointwise `y_rel_rmse` `1.246`, global RMS-normalized RMSE `0.261`
- tuned `DA`: pointwise y RMSE `253148`, current pointwise `y_rel_rmse` `1.088`, global RMS-normalized RMSE `0.355`

Thus tuned `DA` is worse under absolute y RMSE and global normalized RMSE even though the old pointwise relative-error column could look better.

The PlantSimulation summary code and current bs=20 tables were updated so:

- `y_rel_rmse = pointwise_y_rmse / rms(y_true)`
- `y_rel_crps = mean(pointwise_CRPS_raw) / rms(y_true)`
- old pointwise relative-error definitions are retained as `y_pointwise_rel_rmse` and `y_pointwise_rel_crps`
- `y_pointwise_rmse` is also written explicitly

Updated main tables:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_seed_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary.csv`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/plant_method_mode_summary_mean_std.csv`

Old versions were backed up under:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20/backup_before_global_yrel_update/`

The standalone rerun summaries were also recomputed with the same metric definition:

- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_brrpc_rra/`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_bc80_da/`
- `figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned/`

After the update, mode 2 examples are:

- `B-BRPC-E-new-k3e-02`: `y_rmse=149670`, `y_pointwise_rmse=185791`, `y_rel_rmse=0.2606`, old `y_pointwise_rel_rmse=1.2456`
- `C-BRPC-E-new-k3e-02`: `y_rmse=156096`, `y_pointwise_rmse=194797`, `y_rel_rmse=0.2732`, old `y_pointwise_rel_rmse=1.2949`
- tuned `DA`: `y_rmse=222631`, `y_pointwise_rmse=253148`, `y_rel_rmse=0.3550`, old `y_pointwise_rel_rmse=1.0875`

The three-mode theta tracking plots were regenerated with tuned `DA`:

- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode0_bs20.png`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode1_bs20.png`
- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20/theta_tracking_seed02_mode2_bs20.png`

## 2026-05-28 Synthetic DA/WardPF tuned-only rerun

Following the PlantSimulation WardPF diagnosis, the synthetic `DA` baseline was tuned on one seed only, then rerun as one explicit tuned configuration. No BOCPD-WardPF tuned variant is included in this rerun.

Runner hook:

```bash
conda run -n jumpGP python -m calib.run_synthetic_cpd_suite \
  --out_dir figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10_final \
  --scenario all \
  --seed_count 10 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --include_wardpf_tuned \
  --methods DA-tuned \
  --resume
```

The `--include_wardpf_tuned` flag appends only:

- `DA-tuned`

and preserves the existing `DA` method unchanged. The tuned synthetic DA metadata is:

```python
paper_pf_sigma_obs_var = 0.04
paper_pf_discrepancy_var = 1.0 / (10.0 / 0.3)
paper_pf_emulator_var = 1.0
paper_pf_design_x_points = 7
paper_pf_design_theta_points = 9
paper_pf_prior_l_median = 1.00
paper_pf_prior_l_logsd = 0.50
paper_pf_l_min = 0.10
paper_pf_l_max = 4.00
paper_pf_move_theta_std = 0.30
paper_pf_move_logl_std = 0.10
```

One-seed tuning artifacts:

- `figs/paper_markov_q_rerun_20260527/synthetic_da_tune_seed0/`

The selected setting was `paper_pf_move_theta_std=0.30` and `paper_pf_prior_l_median=1.00`. On seed 0, this was the best overall compromise across mixed/slope/sudden among the tested candidates; it was strongest on sudden and competitive on mixed/slope. A partial before/after 10-seed run that had included original `DA` was stopped and should not be used:

- `figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10/`

Final tuned-only 10-seed artifacts:

- `figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10_final/summary/scenario_method_mean_summary.csv`
- `figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10_final/summary/scenario_method_only_summary.csv`
- `figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10_final/raw/all_runs.csv`
- `figs/paper_markov_q_rerun_20260527/synthetic_da_tuned_seed10_final/progress.json`

Completion status:

```json
{"total_runs": 200, "completed_runs": 200, "skipped_runs": 0, "error_runs": 0}
```

Final 10-seed `DA-tuned` summary:

| scenario | theta RMSE | theta RMSE std | theta CRPS | theta CRPS std | y RMSE | y RMSE std | y CRPS | y CRPS std | restarts | precision@2 | recall@2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mixed | 0.2978 | 0.4064 | 0.2157 | 0.3294 | 1.8441 | 0.1228 | 1.1118 | 0.0949 | 0.0 | 0.000 | 0.000 |
| slope | 0.1400 | 0.1058 | 0.0980 | 0.0345 | 1.8576 | 0.0706 | 1.1175 | 0.0469 | 0.0 | NA | NA |
| sudden | 0.3004 | 0.4154 | 0.2247 | 0.3649 | 1.9498 | 0.0960 | 1.1813 | 0.0927 | 0.0 | 0.000 | 0.000 |

Interpretation note: `DA-tuned` has no restart controller, so restart count and event precision/recall are expected to be zero or not applicable. It should be compared as a no-BOCPD data-assimilation baseline, not as a changepoint detector.

## 2026-05-28 Theta tracking figures: PlantSimulation tuned DA and synthetic original DA

The PlantSimulation theta-tracking figures were regenerated as high-quality PDF/PNG from the existing seed-2 bs=20 tracking CSVs. These PlantSimulation figures use the tuned `DA` profile, matching the corrected PlantSimulation baseline decision.

PlantSimulation output directory:

- `figs/paper_markov_q_rerun_20260527/plantsim_tracking_seed02_all_modes_bs20_tunedDA_pdf/`

Files:

- `theta_tracking_seed02_mode0_bs20.pdf`
- `theta_tracking_seed02_mode1_bs20.pdf`
- `theta_tracking_seed02_mode2_bs20.pdf`
- matching `.png`, long `.csv`, and wide `.csv` files

The synthetic tracking figures were generated separately with original `DA`, not `DA-tuned`. The legend/order is kept consistent with the PlantSimulation figures:

```text
Truth, BC(80), DA, B-BRPC, C-BRPC, B-BRPC-RRA
```

The synthetic one-seed run used seed 0 and one representative setting per scenario:

- sudden: `delta_mag=2.0`, `seg_len=120`, `batch_size=20`
- slope: `slope=0.0015`, `batch_size=20`
- mixed: `drift_scale=0.008`, `jump_scale=0.38`, `total_T=600`, `batch_size=20`

Methods:

- `BC` plotted as `BC(80)`
- original `DA`
- `B-BRPC-RRA`
- `B-BRPC-E-new-k1e-02` plotted as `B-BRPC`
- `C-BRPC-E-new-k3e-02` plotted as `C-BRPC`

Synthetic run command:

```bash
conda run -n jumpGP python -m calib.run_synthetic_cpd_suite \
  --out_dir figs/paper_markov_q_rerun_20260527/synthetic_tracking_seed0_origDA_runs \
  --scenario all \
  --seed_count 1 \
  --num_particles 1024 \
  --delta_bpc_lambda 2 \
  --markov_q_scales 0.01 0.03 \
  --methods BC DA B-BRPC-RRA B-BRPC-E-new-k1e-02 C-BRPC-E-new-k3e-02 \
  --sudden_magnitudes 2.0 \
  --sudden_seg_lens 120 \
  --sudden_batch_sizes 20 \
  --slope_values 0.0015 \
  --slope_batch_sizes 20 \
  --mixed_batch_sizes 20 \
  --mixed_drift_scales 0.008 \
  --mixed_jump_scales 0.38 \
  --mixed_total_T 600 \
  --resume
```

Synthetic raw run output:

- `figs/paper_markov_q_rerun_20260527/synthetic_tracking_seed0_origDA_runs/`

Synthetic figure output:

- `figs/paper_markov_q_rerun_20260527/synthetic_tracking_seed0_origDA/theta_tracking_seed00_sudden.pdf`
- `figs/paper_markov_q_rerun_20260527/synthetic_tracking_seed0_origDA/theta_tracking_seed00_slope.pdf`
- `figs/paper_markov_q_rerun_20260527/synthetic_tracking_seed0_origDA/theta_tracking_seed00_mixed.pdf`
- matching `.png`, long `.csv`, and wide `.csv` files

Plotting script:

- `scratch/_tmp_plot_tracking_pdf_and_synthetic_orig_da.py`

## 2026-12 Soft Historical Recall (SR) on the MultiRegime environment

New, opt-in code only (no existing method or file changed): the package `calib/recall/` and the runner
`calib/run_recall_multiregime.py`.

### Math object and code hooks

- **Local learner** (`calib/recall/local.py`): an unchanged repository calibrator.
  `PS-Oracle-BRPC-F`, `PS-C-BRPC-F`, `PS-B-BRPC-F` use `particle_delta_mode = particle_gp_fixedsupport_online_bpc_shared_hyper`
  (the particle-specific restart baseline); `Oracle-BRPC-F`, `C-BRPC-F`, `B-BRPC-F`, `BRPC-F` use the shared discrepancy.
  `OracleSegmentController` (a `SingleSegmentController` subclass) restarts at given batch indices.
  The local learner drives detection. After every batch a float32 snapshot of its anchor expert
  (theta particles, log-weights, fixed-support GP means, covariance, support and hyperparameters) goes to the archive
  (`learner.snapshot`, `learner.Checkpoint`).
- **Mean curves** mu_hat_b (`fingerprint.py`; the module and its `FPConfig`, `Fingerprinter`, `fingerprints` keep their first names, and "mean curve" is the term used everywhere else): the reference file's `model_mean`, computed from (x, y) only; no learner state is used.
- **Search** (`driver.head_step`): after a restart at tau, for n = 1..m, entrances a in completed segments are scored by
  `-beta |R| D^2(a) + kappa log P_hat(c(a) | l_prev)`, with Q = {a : D^2 <= eps^2} and a softmax over Q.
  Windows: W0 `R = {0..n-1}`, W1 `R = {-n..n-1}`, W2 `R = {n-m..n-1}` (implemented, not run after the 2026-12-08 scope change).
  W3 is the transition-count prior with `gamma`, `kappa`, from oracle or estimated labels; it acts on entrance weights
  (label level), never on PF weights.
- **Recalled learner** (`learner.RecalledLearner`, `learner.PooledDelta`): particles of the selected checkpoints
  `archive[a+n-1]`, weighted by q(a)·w and systematically resampled to M; every entrance keeps its own repository
  `ParticleSpecificFixedSupportOnlineBPCDeltaState` (own support, hyperparameters, covariance), and particle labels ride along
  resampling. It then steps with the repository `ParticleFilter.step_batch` (discrepancy-free PF weights, as the guardrail
  requires) under a private torch RNG, so the local learner's random stream is untouched.
- **Forecast laws** (`predictive.py`): each expert/component is an exact Gaussian mixture over the batch with
  `Sigma = cond_cov + A P A^T + sigma_eps^2 I`. M0 substitutes the recalled learner for the anchor component
  (for B- it takes the anchor expert's BOCPD mass). M1/M1T mix the local and recalled forecasts with weights
  `pi ∝ pi · p_pre^eta`, then fixed share `pi <- (1-alpha) pi + alpha/2` (eta = 1 for M1). M2 switches hard on the last 3 scores.
- **Timing rule**: every batch is scored with the forecast frozen on X_t only, before Y_t is assimilated; `meta/*.json` holds the
  audit counters (`n_scored`, `tag_changed`).
- **Metrics**: `ls_joint` (exact joint mixture log score per point; primary), `ls_point` (moment-matched per-point Gaussian, as
  the repository reports), `crps`, `rmse_y`, `rmse_f`, `theta_hat` (theta* by grid search on the regime curve).
  Note: the repository's `predict_batch` mixes expert variances without the between-expert spread; `ls_joint` is the exact mixture.

### Speed-ups that do not change results (2026-12-08)

- `calib/recall/fastfit.py`: a numerically equivalent replacement for `delta_gp.fit_scale_rbf_gpytorch_hyper`
  (same objective, softplus parameterisation, float32 initialisation and Adam update; analytic gradients in numpy).
  It agrees with gpytorch to 5e-14 on the fitted hyperparameters and is about 15x faster per fit. It is installed by
  rebinding the name in `restart_bocpd_rolled_cusum_260324_gpytorch` and `restart_bocpd_debug_260115_gpytorch` at run time;
  no repository file is edited, and it falls back to the gpytorch fit if a Cholesky fails. `--no_fast_fit` disables it.
  Check: `python -m calib.recall.compare_runs figs/recall/pilot figs/recall/speed_check/fast_noshare`
  (28 full streams: identical restart times, largest per-batch score difference 3e-7).
- Heads with the same search settings share one recalled learner (`driver.retrieval_key`); followers keep only their own mixture
  weights. A follower's rows are bitwise identical to running that variant alone. `--no_share_learners` disables it.
- One thread per worker (torch and BLAS); parallelism is across streams.
- `learner.CachedPSState` (a subclass of the repository `ParticleSpecificFixedSupportOnlineBPCDeltaState`, used only for the
  recalled learner's components) caches kernel matrices per (support, hyperparameters) and the conditional mapping per batch,
  so entrances that share a discrepancy state do the linear algebra once. `predictive.stats` / `finish` / `mix_stats` let the
  mixture heads reuse the per-component scores.
- Net effect on the 28 pilot streams: 3550 s to 1326 s of compute (2.7x), identical restart times.

### Runner

Local fallback on this machine: `.venv\Scripts\python` instead of `conda run -n BRPC python`.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile <profile> [--workers 9] [--out_dir DIR]
        [--tuned figs/recall/tuned.json] [--seeds ...] [--limit N] [--no_fast_fit] [--no_share_learners]
        [--allow_config_change]

| Profile | What it runs |
|---|---|
| `pilot` | 2 validation seeds, both phase modes, sigma_eps in {0.05, 0.2}, all local learners, a few W0/M1 heads |
| `tune` | W0 grid m x eps x beta on validation seeds 1000-1009, oracle tau |
| `tune2` | Exp 2 mixing flags (alpha, start weight, eta) on the validation seeds, oracle and wCUSUM tau; needs `--tuned` |
| `p1` | 30 test seeds (0-29): oracle / wCUSUM / BOCPD tau, PS and shared baselines, heads off, default, M1, M1T, M2, W1, W3est, W3oracle, plus the stricter side settings in `tuned.json["alt"]` (`:<name>`, `:<name>:M1`) |
| `p2rho`, `p2delay`, `p2S`, `p2sigma` | rho_s sweep, delayed oracle tau, design S, sigma_eps = 0.2 |

**Resuming.** Every stream is one unit. Its three CSVs are written atomically and its `meta/<key>.json` is written last, with a
`signature` of the job and head settings. Rerunning the same command skips every unit whose signature matches and whose files
exist, and recomputes the rest, so a run interrupted by a shutdown continues where it stopped. `<out_dir>/profile.json` is the
manifest: the exact config (profile, tuned values, seeds, limit, speed flags), the job keys, and one entry per launch (time,
argv, workers, git commit and dirty flag). A launch whose config differs from the manifest is refused (exit code 2) unless
`--allow_config_change` is given.

Outputs: `figs/recall/<profile>/{raw,retr,labels}/*.csv.gz` (per-forecast rows, retrieval diagnostics, estimated labels),
`meta/*.json` (timing, archive bytes, peak memory, audit, detected and true tau), `errors/`.

    conda run -n BRPC python -m calib.recall.select --stage tune  --dir figs/recall/tune  --out figs/recall/tuned.json
    conda run -n BRPC python -m calib.recall.select --stage tune2 --dir figs/recall/tune2 --out figs/recall/tuned.json
    conda run -n BRPC python -m calib.recall.summarize --dir figs/recall/p1 [--no_fig]
    conda run -n BRPC python -m calib.recall.diag_theta --dir figs/recall/p1 [--pool_seeds 0 1 2]
    conda run -n BRPC python -m calib.recall.build_report --template calib/recall/report_p1.tmpl.md --tables figs/recall/p1/summary/tables.md figs/recall/p1/summary/theta_diag.md --out figs/recall/REPORT.md

`select` picks hyperparameters on validation seeds only (mean paired gain in `ls_joint` over the head with recall off).
It also records, as `alt`, the best (m, beta) at each grid eps below the selected one; these are fixed on validation seeds and
run on the test seeds as a strictness check, not as a second round of tuning.
`summarize` writes `summary/tables.md`, CSVs with paired differences and 95% t-intervals over seeds, and figures. Besides
the four metrics it reports `ls_joint_clip`, the joint log score per point with every forecast clipped below at -30
(`CLIP` in `summarize.py`), because at `sigma_eps` = 0.05 a few catastrophic forecasts carry a large share of the raw score.
It also splits the paired gains by position in the true segment (`pos1`, `firstk`, `late`, each for revisits and first
visits), by detection state of the forecast (`undetected`, `after_change`, `after_false_alarm`), and writes
`score_distribution.csv` (quantiles of the per-forecast score by method). About 2.5 minutes for the 420 runs of `p1`.
`build_report` fills a report template: a line `{{table: <heading substring> | keep=col1,col2 | where=<regex> | drop=<regex>}}`
is replaced by the table under the first heading of the `--tables` files (searched in the order given) that contains the
substring, with the listed columns and the rows whose cells (joined by ` | `) match `where` and do not match `drop`. No
number in `figs/recall/REPORT.md` is typed by hand in a table; the prose is in `calib/recall/report_p1.tmpl.md`.

**Theta diagnosis (`calib/recall/diag_theta.py`).** Reads `<dir>/raw` and `<dir>/retr`, regenerates the streams to get the
design of every batch, and writes `<dir>/summary/theta_diag.md`; about 3 minutes, nothing is rerun. It answers why
|theta_hat - theta*| is larger for SR than for PS restart. A forecast is called *low* when theta_hat < 0.9 (`LOW`); theta* is
never below 1.2 on MultiRegime, so a low forecast means the particles sit in another mode of the simulator-only likelihood,
near 0 or at negative theta. Tables: the split of the paired difference SR - PS into "only SR low", "only PS low" and
"same state"; shares of low and of negative theta_hat; which earlier batch fixes the state (first batch for PS restart,
batch m for SR); shares by retrieval weight on the true regime and by detection state; forecast quality by state.
Optional `--pool_seeds s1 s2 ...` reruns those seeds (both phase modes, oracle tau, default head, about 35 s per stream)
with wrappers around `ParticleFilter.step_batch`, `driver.head_step`, `driver.snapshot`, `RecalledLearner.from_checkpoints`
and `RecalledLearner.step` that only read tensors and are removed afterwards. They log what the pooled learner holds at
each rebuild, its state after the step, ESS and theta spread of both learners, and the range of the local learner's
discrepancy support. The rerun is checked against the stored theta_hat; the log goes to `summary/theta_diag_pool.csv.gz`
and is reused by later calls without the flag.

What the diagnosis found on P1 (details in `figs/recall/REPORT.md`, Section 3.6). The mechanism involves two repository
behaviours that the SR code leaves unchanged: PF weights are discrepancy-free with sd `sigma_eps`, so one batch decides
where the particles go, and `random_walk_move` has no bounds, so particles leave the prior range [0, 3]. The simulator-only
fit has a second mode near theta = 0 and at negative theta, which batches on [0, 0.5] (design H) prefer. A restart learner
meets it only at its first batch. A recalled learner is rebuilt from pooled checkpoints at each of the m search steps, the
pool often holds checkpoints of earlier learners that sat in that mode, and the batch of the last rebuild fixes the state
for the rest of the segment.

### P2 step 1 (2026-12-07): sigma_eps = 0.2, continued recall (R2) and control heads

All of it is opt-in. A `HeadSpec` with the default `cont="R1"`, `ctrl="none"` runs exactly the code of P1 (checked: the
rows of the local learner and of the heads `:off`, default and `:M1` are identical to the last digit with and without the
new heads in the same pass). PF weights stay discrepancy-free everywhere.

**Continued recall, `cont="R2"`** (`driver.r2_step`, `driver.r2_forecast`). The head follows an R1 head with the same
retrieval settings (its leader) and shares that head's search phase and recalled learner, so for n <= m it is the leader's
M1 mixture. For n > m, at every batch t:

- current window: the last m batches t-m+1..t; entrance a is a window a..a+m-1 inside one completed segment, its aligned
  checkpoint is `archive[a+m-1]`;
- `D^2(a) = (1/m) sum_r sum_j h_j (mu_{a+r}(g_j) - mu_{t-m+1+r}(g_j))^2`, `Q_t = {a : D^2 <= eps^2}`, `q_t` = softmax of
  `-beta m D^2` over `Q_t` (the same eps, beta, pool size 32 and weight floor as the search phase);
- a new match starts one more recalled expert: pooled from `Q_t` as in the search phase (`RecalledLearner.from_checkpoints`),
  then stepped on B_t. Existing experts are only stepped, never re-initialised;
- the forecast is the M1 mixture `sum_e pi_e p_e` over the local learner, the leader's recalled learner and the extra
  experts; `pi_e <- pi_e p_e(Y_t | X_t)`, normalised, then `pi <- (1 - alpha) pi + alpha / E`;
- a new expert enters with the fixed-share weight `alpha / E` (E counted with it), the others are scaled by `1 - alpha / E`;
- at most `k_e = 3` recalled experts: when the cap is reached, the recalled expert with the lowest pi is dropped first and
  the rest renormalised. The local learner is never dropped.

The prompt says "new matches spawn a new recalled expert" without defining "new". Three rules are implemented (`spawn`):

| `spawn` | A match at batch t is new when | Head |
|---|---|---|
| `each` | `Q_t` is nonempty (every batch) | `:R2each` |
| `label` | the top estimated regime label of `Q_t` (by `q_t`) is carried by no live recalled expert | `:R2lab` |
| `oracle` | the same test with the true regime labels of the source segments (diagnostic upper bound) | `:R2orc` |

The retrieval file gets one row per continued search with `event = "r2"`: `Qsize`, `qmax`, `corr_label_w` (weight of `Q_t`
on entrances of the current true regime), `top1_reg_ok`, `spawned`, `dropped`, `n_rec`, `rep_true` (a live recalled expert
already came from the current true regime). Per-forecast rows of an R2 head carry `n_rec` and `pi_extra` (weight on the
experts started after n = m) once such an expert exists.

**Control heads, `ctrl="matched" | "always"`** (`driver.ControlLearner`, `driver.ctrl_forecast`). One more restart learner
per pass: the repository's particle-specific restart learner (the `PS-Oracle-BRPC-F` construction) restarted from the prior
at exactly the batches at which the local learner restarts, on its own torch RNG stream. It uses no history. The control
head is the M1 mixture of the local learner and this second learner (same update and fixed share):

- `matched` (`:ctrl`): the second learner is in the mixture exactly when the leader's recalled learner is, and starts with
  the same weight (the distance-based start of the leader's match). The difference `:M1 - :ctrl` is then what the recalled
  state adds over a fresh second learner mixed in the same way;
- `always` (`:ctrlA`): it is in the mixture from every restart on, starting at (1/2, 1/2). This is the plain two-learner
  ensemble, also on first visits.

**Profiles.** `tune_eb`: retunes eps and beta only, on validation seeds 1000-1009, oracle and wCUSUM tau, at the m, the
mixture flags and the `sigma_eps` of the `--tuned` file; every grid point is run as hard decision and as M1 mixture
(eps in {0.3, 0.45, 0.6, 0.8, 1.0} x beta in {1, 3, 10, 30}). `tune_eb2`: the same with the grid extended outward, eps in
{1.0, 1.5, 2.5} x beta in {0.1, 0.3, 1.0}; it was added because the best point of `tune_eb` was the corner (1.0, 1).
`p2s1`: the P1 job list (30 test seeds, both phase modes, oracle / wCUSUM / BOCPD tau, PS and shared baselines) with the
heads `:off`, default, `:M1`, `:R2lab`, `:R2each`, `:R2orc`, `:ctrl`, `:ctrlA`, `:W1`, `:W1:M1`, and for every side
setting in `tuned["alt"]` the heads `:<name>`, `:<name>:M1`, `:<name>:R2lab`, `:<name>:R2each`, `:<name>:ctrl`. `sigma_eps` comes from the tuned file, and everything is recomputed from the raw data at that value: local
learners, checkpoints, detected tau. The mean curves do not depend on `sigma_eps` (they have used the reference file's noise
0.2 since P1), so the distances are the same as in P1.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile tune_eb --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune
    conda run -n BRPC python -m calib.run_recall_multiregime --profile tune_eb2 --workers 9 --tuned figs/recall/s02/tuned_in.json --out_dir figs/recall/s02/tune_ext
    conda run -n BRPC python -m calib.recall.select --stage tune_eb --dir figs/recall/s02/tune --more figs/recall/s02/tune_ext --base figs/recall/s02/tuned_in.json --out figs/recall/s02/tuned.json
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2s1 --workers 9 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step1
    conda run -n BRPC python -m calib.recall.summarize --dir figs/recall/s02/step1

`select --stage tune_eb` picks the (eps, beta) with the largest validation gain of the M1 mixture over recall off (mean over
the tau sources of the run) among the grid points of `--dir` and of the `--more` folders, writes every grid point for M0 and
M1 to `<dir>/selection_eb.csv`, and records eps = 0.45 at its best beta as the side setting `e0.45` when the selected eps is
another value. Result at sigma_eps = 0.2: eps = 1.5, beta = 0.3 (`figs/recall/s02/tuned.json`). The validation gain is flat
for eps >= 1.0 with beta <= 1 (all within 0.006 of each other), so with the M1 mixture the threshold does not bind: the 32
nearest windows are pooled at every search step and the mixture weight decides. A consequence for `spawn="label"`: when
every segment recalls something, every segment inherits the first label, so no match is ever new and `:R2lab` equals `:M1`
at this setting; the rule is informative at the strict side setting only. `summarize` adds, when the heads exist:
"W1 minus W0 by detection state" (also on the P1 folder), the step 1 tables (each head against the restart baseline, R2
against M1, M1 against the control heads; all forecasts, by subset and by detection state) and the counts of continued
searches, matches, new experts and drops. `build_report` markers accept `file=k` to quote the k-th `--tables` file.
The job signature leaves the new head options out while they have their defaults, so the P1 folder still counts as finished.

**Added control `p2s1b`: history pool without matching (2026-12-07).** At the selected eps = 1.5 nearly every past
entrance is inside the threshold, so `:M1 - :ctrl` compares "a learner started from pooled history" with "a learner
started from the prior". To see what matching adds on top of pooled history, the profile `p2s1b` runs, on the same
streams and local learners (30 test seeds, both phase modes, oracle / wCUSUM / BOCPD tau, PS learner only), the heads

| Head | Recalled learner for n <= m |
|---|---|
| `:nomatch` | pooled from every past entrance with equal weight: `eps = 1e6`, `beta = 0`, `max_ent = 10^6` (no threshold, no distance weighting, no cap); hard decision at n = m |
| `:nomatch:M1` | the same learner in the M1 mixture with the local learner (alpha and start weight rule as `:M1`; with `pi_start = dist` and eps = 1e6 the start weight is 0.95) |

and `:off`. No new code path: it is the existing search phase with these `HeadSpec` values. The rows of the local learner
and of `:off` are identical to those of the `p2s1` folder (checked by `summarize --more`, which prints the largest
difference).

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2s1b --workers 9 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step1b
    conda run -n BRPC python -m calib.recall.summarize --dir figs/recall/s02/step1 --more figs/recall/s02/step1b

`summarize --more DIR [DIR ...]` adds the forecasts of methods that exist only in the extra folders (same streams), after
comparing the rows the folders share. It then writes the section "Step 1 control: the M1 mixture with a history pool that
uses no matching" (`nomatch_paired.csv`): `nomatch:M1 - PS`, `M1 - nomatch:M1` and `<side setting>:M1 - nomatch:M1` for all
forecasts, by subset and by detection state. The step 1 tables also split the forecasts made before detection into the
change batch itself (`undetected_pos1`) and later batches (`undetected_later`). `diag_theta` now labels the default head
with the eps of the run's tuned file instead of a fixed "eps=0.6".

### P2 step 2 (2026-12-08): reflected theta random walk, pool weighted by the current segment

Step 2 keeps `sigma_eps` = 0.2 and the step 1 settings (m = 6, eps = 1.5, beta = 0.3, alpha = 0.2, distance-based start
weight; side setting `e0.45`) and changes one factor at a time. Both new options are opt-in; with their defaults every
earlier method and head gives the same numbers as before (checked: two `p2s1` jobs rerun with this code reproduce every
stored forecast of all 16 methods with largest difference 0, and the job signatures of the `p1`, `p2s1` and `p2s1b`
folders are unchanged).

**Option 1: reflected theta random walk (`PFConfig.theta_reflect_bounds`).** Math object: the particle filter's move step.
The repository's filter resamples when ESS < 0.5 N and then moves every particle by `theta' = theta + 0.1 xi`,
`xi ~ N(0, 1)`, with no bound, although the prior is uniform on [0, 3]. With `theta_reflect_bounds = (lo, hi)` and
`L = hi - lo`, a moved particle outside [lo, hi] is replaced by

    theta'' = lo + L - | ((theta' - lo) mod 2L) - L |,

its mirror image at the nearest bound (applied again if it is still outside). For [0, 3] and theta' in [-3, 6] this is the
toy's `reflect`: `th = |th|; th = 3 - |3 - th|`. Particles inside the interval are not touched, and no random numbers are
used, so the random streams of two runs with and without the option stay aligned. The likelihood and the PF weights
(discrepancy-free) are not changed. Default `None`: the unbounded move.

| Code hook | Role |
|---|---|
| `calib/configs.py`, `PFConfig.theta_reflect_bounds` | the switch, default `None` |
| `calib/resampling.py`, `reflect_into` | the formula above |
| `calib/pf.py`, `ParticleFilter._reflect_theta` | called at the end of `_maybe_move` and `_maybe_move_batch` (after any move strategy) |
| `calib/recall/local.py`, `REFL`, `split_variant`, `method_meta`, `build_cfg` | runner metadata: a method name with the suffix `-Refl` sets `pf_theta_reflect_bounds = (0, 3)` |

New method names (the names without the suffix are built exactly as before): `PS-Oracle-BRPC-F-Refl`, `PS-C-BRPC-F-Refl`,
`PS-B-BRPC-F-Refl` (and the shared-discrepancy names with the same suffix). In a pass whose local learner is a `-Refl`
method every learner uses the reflected move: all experts of the local controller (they share `cfg.pf`), every recalled
learner (built with `cal.cfg.pf`) and the control learner (`PS-Oracle-BRPC-F-Refl`). The SR heads of such a pass are named
`SR-Oracle-BRPC-F-Refl[:...]`, `SR-C-BRPC-F-Refl[:...]`, `SR-B-BRPC-F-Refl[:...]`.

**Option 2: pool weighted by all batches of the current segment (`HeadSpec.pool_w = "seg"`).** Math object: the weights with
which the recalled learner is drawn from the pooled checkpoints at a rebuild (search step n <= m, current segment
tau..t, n = t - tau + 1). Pooled particle i of entrance a has archived weight `w_i^(a)` and entrance weight `q_a`.

    pool_w = "last" (default):  log W_i = log q_a + log w_i^(a)
    pool_w = "seg":             log W_i = log q_a + log w_i^(a) + sum_{b = tau}^{t-1} log p(Y_b | X_b, theta_i)

with `p(Y | X, theta) = N(Y; eta(X, theta), sigma_eps^2 I)`, the same discrepancy-free likelihood the particle filter uses
(`loglik_and_grads(..., use_discrepancy=False)`). M particles are then drawn by systematic resampling and the learner
assimilates B_t by its ordinary step, in both cases. With "last" the learner rebuilt at step n has therefore been weighted by
the newest batch only (the earlier batches of the current segment enter through the mean-curve distance alone); with "seg"
by all n batches. The discrepancy state of a drawn particle is the checkpoint's in both cases, updated with B_t only.
`pool_w` is part of `retrieval_key` (heads with different values do not share a learner) and is defined for the search
phase only (`cont="R2"` with `pool_w="seg"` raises). Every rebuild now also records, in the retrieval rows (`retr/`), the
number of pooled particles (`pool_n`), the effective sample size of the pool weights (`pool_ess`) and the number of
distinct particles among the M drawn (`n_unique`); these three columns are diagnostics and do not affect the draw. Code: `calib/recall/learner.py` (`pool_loglik`,
`RecalledLearner.from_checkpoints(..., pre=, sigma_eps=)`), `calib/recall/driver.py` (`head_step`).

**Runner profile `p2s2`.** 30 test seeds, both phase modes, tau source oracle / wCUSUM / BOCPD, PS learner only; two
passes per stream (360 jobs), told apart by the local method name.

| Pass | Heads |
|---|---|
| local `PS-*-BRPC-F` (no reflection) | `:off`, `:wseg`, `:wseg:M1`, `:e0.45:wseg`, `:e0.45:wseg:M1`, `:nomatch:wseg`, `:nomatch:wseg:M1` |
| local `PS-*-BRPC-F-Refl` | `:off`, default (hard decision), `:M1`, `:R2each`, `:ctrl`, `:wseg`, `:wseg:M1`, `:e0.45`, `:e0.45:M1`, `:e0.45:R2lab`, `:e0.45:R2each`, `:e0.45:wseg`, `:e0.45:wseg:M1`, `:nomatch`, `:nomatch:M1` |

`:wseg` heads are the head of the same name without `:wseg` with `pool_w="seg"`; `:nomatch:wseg` is the unmatched pool of
`p2s1b` (`eps = 1e6`, `beta = 0`, no cap) with `pool_w="seg"`, that is, selection among all archived particles by the
likelihood of theta alone. The pass without reflection reruns the step 1 local learner (its rows are identical to the
step 1 folder), so its heads are compared with the step 1 heads in `figs/recall/s02/step1` and `figs/recall/s02/step1b`.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2s2 --workers 9 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step2
    conda run -n BRPC python -m calib.recall.summarize_s2 --dir figs/recall/s02/step2 --ref figs/recall/s02/step1 figs/recall/s02/step1b

Flags of the runner are unchanged (`--profile`, `--workers`, `--out_dir`, `--tuned`, `--seeds`, `--limit`, `--no_fast_fit`,
`--no_share_learners`, `--allow_config_change`); resume by rerunning the same command. Outputs as for the other profiles:
`raw/`, `retr/`, `labels/`, `meta/` per job and `profile.json` in the output folder. Cost measured on one seed (12 jobs,
9 processes): 270 to 375 s per stream for a `-Refl` pass, 280 to 505 s for a pass without reflection (most of it the
`:nomatch:wseg` pool, up to about one million pooled particles per rebuild), peak memory 0.6 to 0.7 GB per worker; with
360 jobs that is about four hours on 8 workers.

`calib/recall/summarize_s2.py` (flags `--dir`, `--ref DIR [DIR ...]`, `--workers`) reads only the passes with a PS local
learner, reduces every stream to the mean of each metric per method and subset (`summary/s2_agg.csv`), and writes
`summary/tables.md`, `s2_paired.csv` and `s2_runs.csv`. Methods are named `variant/head` (variant `plain` or `refl`).
Sections: 1. reflection (each method against itself without reflection; the step 1 comparisons side by side without and
with reflection, all forecasts and by subset), 2. `wseg` (each head against itself with the default weighting; against the
baseline and against the other pools), 3. levels, 4. detection and cost. Metrics: joint log score, CRPS, RMSE, theta
error and `low`, the share of forecasts with theta_hat < 0.9. Subsets defined by the detection state are used only for
methods with the same local learner. On this machine without conda: `.venv/Scripts/python -m ...`.

The job signature treats the options added per round as a group (`_LATER_HEAD_FIELDS` in the runner): a group is left out
while all its options have their defaults, so folders written before `pool_w` existed still count as finished.

### P2 step 2b (2026-12-08): random-history control, retrieval accuracy, interval diagnostics

Additions asked for before the step 2 report; all opt-in, no existing method or default changes. Reproduction check with
the final code (both BOCPD jobs of seed 0, full length): `--profile p2s1` gives every numeric column of all 16 methods
identical to `figs/recall/s02/step1` (largest absolute difference 0.0), and the six step 1 heads and the four `p2s1b` heads
that `p2s2b` runs again are identical to `figs/recall/s02/step1` and `figs/recall/s02/step1b` (0.0).

**Two metrics fixed in advance** (2026-12-08, before any `:rand` head was run on a test seed and before the subset `rev3`
had been computed for any method):

1. `ls_joint` over all forecasts: the next-batch joint log score per point, mean over the forecasts of a stream.
2. `rmse_f` on `rev3`: RMSE of the forecast mean against the noiseless curve, mean over the forecasts for batches with
   `n_true` in {2, 3, 4} of true segments whose regime was visited before. These are the first three forecasts made after
   the first batch of a true revisit has been observed. Every such forecast counts, whether or not the change was
   detected and whether or not recall was used.

Both are paired within seed on the 30 test seeds (0 to 29), never used for tuning: per seed the mean over the forecasts
of the subset per method, then the difference, then the mean over seeds with a 95% t-interval; tau sources and phase modes
are not pooled. What had already been seen when these were fixed: the step 1 tables of `M1`, `e0.45:M1` and `nomatch:M1`
on the same seeds (all forecasts and the subsets revisit, first, pos1, firstm, late). The tuned setting (eps = 1.5,
beta = 0.3), the strict setting (eps = 0.45, beta = 1) and the history pool without matching stay in one table.

**Random-history control (`HeadSpec.pick`, "dist" | "random", default "dist").** At search step n of a head (n <= m, no
decision yet) let E be the entrances available at that batch, D_a the mean-curve distance of entrance a, Q = {a in E:
D_a^2 <= eps^2} and q_a proportional to exp(-beta |R| D_a^2) on Q. The head pools the entrances a_1, ..., a_k of Q with the
largest q (at most `max_ent`, each with q >= `q_floor`) with the renormalised weights q_1 >= ... >= q_k. With
`pick="random"` the head computes the same Q, k and (q_1, ..., q_k), then replaces the entrances:

    (b_1, ..., b_k) = the first k elements of a uniform random permutation of E,   pooled with weights (q_1, ..., q_k).

The draw is from all available entrances, not from Q, and is repeated at every search step. Everything else is the head
without `pick`: when Q is empty there is no recalled learner (so the control borrows exactly when the method does), the
hard decision and the start weight of the M1 mixture use the same distances, the mixture rule is the same, and the pooled
particles are weighted and drawn in the same way. The draw uses the head's private random stream, so no other head changes.
`pick` is part of `retrieval_key`. The difference "method minus control" therefore measures what choosing the entrances by
distance adds, with fixed: when history is borrowed, how many entrances, and how concentrated the weights are. Heads
`:rand`, `:rand:M1`, `:e0.45:rand`, `:e0.45:rand:M1`. Code: `calib/recall/driver.py` (`head_step`).

**`HeadSpec.rng_index` (default None).** The random stream of a head is seeded with `seed * 1000 + 17 + i`, i the position
of the head in the list; `rng_index` sets i. `p2s2b` uses it to give each step 1 head the stream it had in `p2s1` / `p2s1b`,
so that those heads reproduce the stored forecasts and only the interval columns are new.

**Retrieval accuracy columns (`retr/`, true regime labels, evaluation only; never read by a method).** Per search step
with at least one available entrance: `sel_corr_w` = sum of the weights q_j of the pooled entrances whose batch belongs to
the current true regime (0 when nothing is pooled); `top1_reg_ok` = 1 if the best-scored available entrance belongs to
the current true regime (the column existed on continued-recall rows only); `any_reg` = 1 if any available entrance does;
`n_sel` = number of pooled entrances. With the columns already there (`Qsize`, `revisit`, `n`) this gives, for true
revisits with correct history available, the share of steps that borrow and the weight on the correct regime, and for
first visits the share of steps that borrow although no correct history exists.

**Interval diagnostics (`PassConfig.intervals`, default False; job option `intervals=True`; switch
`calib.recall.predictive.OPTS["pit"]`, set and restored by `run_pass`).** For a forecast that is a mixture over learners e
(weights pi_e) and particles p (weights w_p) with Gaussian components N(mu_ip, Sigma_ii) at point i, the exact marginal CDF
at the observation is

    PIT_i = sum_e pi_e sum_p w_p Phi((Y_i - mu_ip) / sqrt(Sigma_ii)),

and the mixture of two forecasts has the mixture of their PITs (`mix_stats`). New columns per forecast row:
`cov90` / `cov50` = share of the batch's points with PIT_i in [0.05, 0.95] / [0.25, 0.75], that is, inside the exact central
90% / 50% interval; `sd_pred` = mean over the points of the predictive standard deviation sd_i = sqrt(m2_i - m1_i^2);
`cov90_g` / `cov50_g` = share of points with |Y_i - m1_i| <= 1.645 sd_i / 0.674 sd_i, the interval of the moment-matched
Gaussian, whose 90% width is 3.29 sd_i. The width of the exact mixture interval is not computed (it needs a root search
per point and forecast); width is reported through `sd_pred`, coverage through both versions. Unit check: PIT equal to a
brute-force evaluation to 4e-16; PIT of a mixture from its parts equal to the direct one; with the switch on, every
earlier column unchanged; observations drawn from the forecast give coverage 0.897 and 0.499.

**Runner profile `p2s2b`.** 30 test seeds, both phase modes, tau source oracle / wCUSUM / BOCPD, one pass per stream with
the local learner `PS-*-BRPC-F` (no reflection) and `intervals=True` (180 jobs). Heads: `:off`; default (hard decision),
`:M1`, `:e0.45`, `:e0.45:M1` on their `p2s1` streams; `:nomatch`, `:nomatch:M1` on their `p2s1b` streams; `:rand`,
`:rand:M1`, `:e0.45:rand`, `:e0.45:rand:M1`.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2s2b --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/step2b
    conda run -n BRPC python -m calib.recall.summarize_s2 --dir figs/recall/s02/step2 --ref figs/recall/s02/step2b figs/recall/s02/step1 figs/recall/s02/step1b

Cost measured on the two BOCPD jobs of seed 0: about 305 s per stream; 180 jobs take about two hours on 8 workers. A job
option given to `build_jobs.add(..., **extra)` is stored in the job only when it is given, and `_LATER_HEAD_FIELDS` has a
third group (`pick`, `rng_index`), so the signatures of all earlier folders are unchanged.

**`summarize_s2` additions.** Sections 0 (main table: the two fixed metrics; each method minus the restart baseline,
contrasts between methods, levels; M1 mixture and hard decision), 0b (method minus random-history control, all forecasts
and by subset), 0c (strict against tuned threshold in two parts and split by which head is borrowing, see below), 0d (interval width and coverage, levels and
differences against the baseline, with the scores on the same subsets), 0e (retrieval accuracy from `retr/`, written to
`summary/s2_retr.csv`). New subsets: `rev3`, `first3` (batches 2
to 4 of a true revisit / first visit), `det3` (the first three forecasts after a restart of the local learner, `n_det` in
{2, 3, 4}), `det3_change` (the restart is within 2 batches after a true change), `det3_false` (the restart is a false
alarm), `det_late` (`n_det` >= 5), and `rev3_before` / `rev3_after`: the `rev3` forecasts with `n_det > n_true` (the local
learner has not restarted since the true change, so the forecast is made by the learner of the previous segment) / with
`n_det <= n_true` (it has restarted on the revisit). They split primary 2 by detection state as a secondary table (share
of the forecasts in each, each method minus the baseline, contrasts); with oracle tau all `rev3` forecasts are after the
restart. New metric `pi_rec`, the weight of the recalled learner in the M1 mixture. A method that
occurs in several folders is compared across them (the largest difference is printed in the header) and merged, taking
for each column the first folder that has it.

**Strict against tuned threshold in two parts (section 0c).** For a metric `S`, per seed,

    S(e0.45:M1) - S(M1) = [ (S(e0.45:M1) - S(e0.45:rand:M1)) - (S(M1) - S(rand:M1)) ] + [ S(e0.45:rand:M1) - S(rand:M1) ].

The first bracket ("choice of entrances") is how much more the choice of entrances by distance is worth at the strict
threshold than at the tuned one. The second bracket ("when, how many, how concentrated") is the difference between the two
thresholds when both pool randomly drawn entrances; the two random controls copy from their own threshold the steps at
which history is borrowed, the number of entrances and the weights, so this bracket holds everything except which
entrances are pooled. The three terms are computed per seed (`Tables.combo`, a signed sum of methods) and reported as
mean and 95% t-interval over seeds, for `rmse_f` and `ls_joint` on the subsets all, rev3, revisit, first3, first, pos1,
det3, det_late, undetected (M1 mixture) and all, rev3, first3 (hard decision). The rows are in `s2_paired.csv` with
`section` starting with "strict against tuned".

**Strict minus tuned threshold, split by which of the two is borrowing (section 0c, `split_file`, `split_table`,
`summary/s2_split.csv`).** Uses the per-forecast rows of the streams that have both heads without reflection (first folder
that has them). Every forecast `t` of a stream is put into one cell `c` by `recall_on` of the strict head and of the tuned
head at that batch (both borrow / only tuned borrows / only strict borrows / neither borrows) and by the true segment being
a revisit or a first visit. With `d_t = S_t(strict) - S_t(tuned)` for a per-forecast metric `S` (`rmse_f`, `ls_joint`) and
`N` forecasts in the stream,

    contribution(c) = (1 / N) * sum_{t in c} d_t,      sum_c contribution(c) = mean_t d_t = the difference over all forecasts.

A head with `recall_on = 0` forecasts with the local learner, so on those batches it equals the restart baseline (checked
on seed 0: largest absolute difference 0); in the cells "only tuned borrows" the difference is therefore the baseline minus
the tuned head. Tables: share of the forecasts per cell, contribution per cell with the total, and the mean of `d_t` inside
the cell; each as mean and 95% t-interval over seeds, for the M1 mixture (`e0.45:M1` against `M1`) and the hard decision
(`e0.45` against `M0`). The cells are defined by what the two heads do, not by the outcome, and the true visit type is
used for evaluation only.

### P2 step 2c (2026-12-08): slow-drift scenario

Question: does history go stale? One scenario, run separately from the 30-seed main experiment; the main experiment
is not enlarged. All opt-in; with `drift = 0` the stream generator returns the old streams bit for bit (checked against
the committed generator on 20 streams: 5 seeds x 2 phase modes x 2 designs).

**`MRConfig.drift` (default 0.0), `MRConfig.drift_lo = 4.7`, `MRConfig.drift_hi = 9.8`.** With `drift = v > 0` the
frequency parameter a2 of regime k for the batch with global index t (0-based) and phase s is

    a2 = b0_k + (b1_k - b0_k) s / 29 + D_k(t),      D_k(t) = reflect(b0_k + sign_k v t / 1000; lo, hi) - b0_k,

`reflect(u; lo, hi) = lo + L - |((u - lo) mod 2L) - L|`, L = hi - lo. [lo, hi] = [4.7, 9.8] is the range b0 is sampled
from (confusable partners included), so a2 stays in the range it has without drift. sign_k is +1 or -1 with probability
1/2 each from a random stream of its own (`default_rng([seed, 41])`); a confusable partner takes the sign of its base
regime, so the pair keeps its separation. a1, a3, the regimes at t = 0, the segment order, the segment lengths, the
phases, the batch designs (N, x) and the noise draws are those of the stream without drift (checked on the 30 test
seeds x 2 phase modes; the noise draws differ by at most 9e-16, rounding). theta* is recomputed for every batch.
`batches[t]["shift"]` holds D_k(t). Code: `calib/recall/multiregime.py` (`drift_signs`, `drift_shift`, `make_stream`).

**Rate.** `DRIFT_RATE = 2.5` a2 units per 1000 batches (`calib/run_recall_multiregime.py`), that is 0.0025 per batch and
at most 0.05 inside a segment; the phase already moves a2 by up to 0.034 per batch inside a segment, so the change
detectors and the local learner inside a segment see practically the same data. Between two visits of the same regime
the drift is, on the 2,100 revisits of the 30 test streams (gap = number of batches between the end of the previous
visit of the regime and the first batch of the revisit; quartiles 32, 71, 144):

| gap | a2 shift since the previous visit, median (10% to 90%) | L2 distance between the regime's curve then and now, median (10% to 90%) | change of theta*, median |
|---|---|---|---|
| gap <= 32 | 0.050 (0.028 to 0.077) | 0.035 (0.018 to 0.062) | 0.010 |
| 32 < gap <= 71 | 0.125 (0.091 to 0.170) | 0.091 (0.058 to 0.137) | 0.026 |
| 71 < gap <= 144 | 0.245 (0.188 to 0.330) | 0.174 (0.112 to 0.263) | 0.049 |
| gap > 144 | 0.510 (0.370 to 0.973) | 0.374 (0.210 to 0.757) | 0.108 |

For scale, without drift: two different regimes are 0.32 / 0.91 / 1.57 apart (10% / median / 90%), and one regime at
phase 0 and at phase 14 is 0.05 / 0.18 / 0.34 apart. So a revisit after a short gap finds the regime where it was, and a
revisit in the longest quarter finds it as far away as a neighbouring regime. On the reset-mode streams a2 stays in [4.29, 10.35] and theta* in
[1.23, 2.47] (random phase mode, seeds 0 to 2: theta* in [1.20, 2.47]); 176 of the 300 regimes reach a bound within the stream and turn back (the summary therefore also groups
by the actual shift). Rates 1.5 and 4.0 were computed for comparison (longest quarter: L2 0.23 and 0.57); 2.5 was kept
because short gaps stay negligible and long gaps are clearly stale. One rate only.

**Designs considered and not used** (computed, not run): a drift common to all regimes that leaves the family, either a
constant offset added to every curve or a change of the linear coefficient a3. Both would make all history stale with
age and leave the distances between simultaneous regimes unchanged, but in this simulator they move the best theta to
another mode: an offset of -1.0 changes theta* by more than 0.5 for 175 of 900 regime-and-phase cases (+0.5: 244 of
900), and a3 - 5 >= +1 sends most regimes to theta* < 0.7. The scenario would then test the two modes of the simulator
likelihood, not stale history. The a2 drift moves theta* smoothly.

**What the a2 drift can and cannot show.** The method matches by mean-curve distance over all archived entrances and
does not use regime identity, and the regimes share the same range of a2. A regime that has drifted can therefore
resemble an archived entrance of another regime. The scenario tests whether the method keeps its gain when the same
regime's own history is stale; it does not create a situation in which nothing in the archive is close.

**Evaluation columns added to the retrieval rows** (`retr/`, true noiseless curves, evaluation only): `sel_Dtrue` =
sum_j q_j Dtrue_j over the pooled entrances, where Dtrue_j is the distance already used for the retrieval diagnostics
(root mean over the aligned batches r = 0..n-1 of the squared L2 distance between the true curves of entrance j and of
the current detected segment); `min_Dtrue`, `mean_Dtrue` = the smallest and the average Dtrue over all available
entrances; `sel_age` = sum_j q_j (tau - a_j), the weighted number of batches between the pooled entrances and the start
of the current detected segment. Forecasts are unchanged by these columns (rerun of two full streams identical, 0.0).

**Runner profile `p2s2d`.** The `p2s2b` jobs (same heads, `intervals=True`) with `drift=DRIFT_RATE`: 30 test seeds x 2
phase modes x 3 tau sources = 180 jobs. A job with drift carries `_drift2.5` in its file name and a column `drift` in its
result files; jobs without drift keep their names and signatures.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2s2d --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/drift
    conda run -n BRPC python -m calib.recall.summarize_drift --dir figs/recall/s02/drift --ref figs/recall/s02/step2b

Cost: about 275 s per stream (two BOCPD streams of seed 0), about 2.5 hours for 180 jobs on 8 workers.

**`calib/recall/summarize_drift.py`** (flags `--dir`, `--ref`, `--workers`). `--ref` is the `p2s2b` folder: the same
heads on the same streams without drift. For every true revisit segment: gap (as above), a2 shift since the previous
visit, and per method `rmse3` (mean `rmse_f` over the forecasts of batches 2 to 4 of the segment, the second metric
fixed in advance), `ls3` (mean `ls_joint` over the same forecasts), `ls_seg` (mean `ls_joint` over all forecasts of
the segment) and `rmse3a` (mean `rmse_f` over those of the three `rmse3` forecasts made after the local learner has
restarted on the revisit, `n_det <= n_true`; a segment without such a forecast is left out; equal to `rmse3` with oracle
tau). Gain = method minus restart baseline on the same forecasts. Tables: gain by gap quartile without drift,
with drift, and the paired difference "with drift minus without" for the same segment of the same seed; the same by
a2 shift (<= 0.1, 0.1 to 0.3, 0.3 to 0.6, > 0.6); contrasts between methods by gap (method minus random-history control,
method minus pool without matching, strict minus tuned threshold); how much is borrowed by gap (share of forecasts
with recall on, mixture weight of the recalled learner, share of search steps with a match, number of pooled
entrances, weight on the regime's own entrances, true distance and age of the pooled entrances). Order of averaging:
forecasts of a segment, segments of a group within a seed, then seeds (mean and 95% t-interval). Output:
`summary/drift_tables.md`, `drift_seg.csv`, `drift_gain.csv`, `drift_paired.csv`.

### P2 pilot (2026-12-08): widened baseline, vague mixture component, theta x delta borrowing ablation

Why: in step 2 the log score gain of the recall mixtures did not need matching (the random-history control got all of
it), and the baseline's intervals are too narrow (90% coverage 0.78 to 0.83). This pilot asks, on 5 test seeds, (1) how
much of the gain a baseline with a wider predictive distribution gets without any history, (2) whether a mixture with an
explicit vague component separates "width" from "matched history", and (3) which part of a checkpoint carries the
benefit: the theta particles or the discrepancy. Everything is opt-in; with the defaults all earlier heads give the
same numbers (the `:e0.45`, `:e0.45:M1`, `:nomatch`, `:nomatch:M1` heads of the pilot reproduce the `p2s2b` folder, see
the reproduction line in `pilot_tables.md`).

**Widened forecast, `calib/recall/predictive.py::widen(fr, c)`.** The local forecast is a mixture over experts e and
particles p of N(mu_ep, Sigma_e). `widen` returns the mixture with the same weights and means and covariances
c^2 Sigma_e. The predictive mean, RMSE and theta_hat are unchanged; the spread between particle means is not scaled,
so the total predictive sd grows by somewhat less than c.

**New `HeadSpec` fields (`calib/recall/driver.py`).**

- `widen` (default 1.0): the factor c.
- `vague` (default `none`; `wide` | `pool`), `vague_head`, `pi_vague` (default 0.5).
  - `vague="none"` with `widen != 1` (requires `disabled=True`): the head is the widened baseline.
  - `vague="wide"`: mixture component "vague" = the widened local forecast.
  - `vague="pool"`: component "vague" = the recalled learner of the earlier head named `vague_head` (in the pilot the
    equal-weight history pool `:nomatch`), present while that head has a recalled learner.
  - Mixture (`vague_forecast`): components loc (local learner), rec (the head's own recalled learner, while there is
    one; never for a `disabled` head), vague. Forecast p = sum_k pi_k p_k. Weights restart at every restart of the local
    learner from pi_loc = 1. A component that appears enters with weight p and the others are multiplied by 1 - p
    (p = `pi_vague` for vague; for rec the head's M1 start weight, i.e. the distance rule clip(1 - D_min/eps, 0.05,
    0.95) or 1/2); if both appear at the same batch, vague enters first. A component that disappears is dropped and
    the rest renormalised. After each forecast: pi_k <- pi_k p_k(Y_t | X_t), normalise, then (1 - alpha) pi + alpha / K
    over the K components present (the M1 fixed-share update). New output columns `vague_on`, `pi_vague`.
- `borrow` (default `both`; `theta` | `delta`): what the recalled learner takes from the selected checkpoints
  (`RecalledLearner.from_checkpoints(borrow=..., local_ck=..., seg=...)` in `calib/recall/learner.py`). The search, the
  selected entrances, their weights q and the mixing rule are those of the method.
  - `theta`: the theta particles are pooled and drawn exactly as in the method; the discrepancy holds nothing from
    history: one block with the local learner's support and kernel hyperparameters at this batch, started at mean 0
    and the kernel covariance on the support, and updated with the earlier batches of the current segment under the
    pooled particles (`fresh_component`); the ordinary step then assimilates the newest batch.
  - `delta`: the theta particles and weights are the local learner's own after the newest batch; each is assigned to
    an entrance in proportion to q (systematic draw, random order) and receives the discrepancy mean of that
    checkpoint's particle with the nearest theta, with the checkpoint's support, hyperparameters and covariance. At
    the build the particle filter is not stepped again (the particles already hold the newest batch); the discrepancy
    is updated with the newest batch. Caveat: the historical discrepancy was fitted under the historical theta, so
    pairing it with a local theta that is far from every historical particle is a mismatch by construction.
  - As in the method the recalled learner is rebuilt at each of the first m batches of a segment and afterwards
    continues by its own particle filter and discrepancy updates. `borrow` is part of the retrieval key, so each
    ablation head owns its learner.

**Runner profile `p2w`** (`calib/run_recall_multiregime.py`; constants `WIDE_GRID = (1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2,
2.5)`, `VAGUE_GRID = (1.5, 2, 3)`). One pass per stream with the plain local learner and `intervals=True`; default
seeds are test seeds 0 to 4 (2 phase modes x 3 tau sources = 30 jobs). Heads: `:off`, `:wide<c>` (widened baseline),
`:LW<c>` (local + wide mixture, no history), `:e0.45`, `:e0.45:M1`, `:nomatch`, `:nomatch:M1` (as in `p2s2b`, same
random streams), `:e0.45:M3w<c>` (local + strict recall + wide), `:e0.45:M3p` (local + strict recall + equal-weight
pool), `:e0.45:thonly[:M1]`, `:e0.45:donly[:M1]` (ablation; with `:e0.45[:M1]` = borrow both and the baseline = borrow
nothing this is the 2 x 2). The factor c of each family is chosen on validation seeds only.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2w --workers 8 --tuned figs/recall/s02/tuned.json --seeds 1000 1001 1002 1003 1004 --out_dir figs/recall/s02/pilot_val
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2w --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/pilot
    conda run -n BRPC python -m calib.recall.summarize_pilot --dir figs/recall/s02/pilot --val figs/recall/s02/pilot_val --ref figs/recall/s02/step2b

**`calib/recall/summarize_pilot.py`** (flags `--dir`, `--val`, `--ref`, `--workers`). Chooses c per family as the value
with the best `ls_joint` over all forecasts, averaged over the six cells of the `--val` folder; then, on the `--dir`
seeds, paired differences with 95% t-intervals (metrics and subsets of `summarize_s2`): log score against the baseline,
against the widened baseline and against the local + wide mixture; `rmse_f` on `rev3`, `rev3_after`, `all`; interval
coverage and predictive sd; the ablation for the hard decision and for the M1 mixture. `--ref` supplies heads that the
pilot pass does not run (`:M1`, `:e0.45:rand:M1` from `p2s2b`, same seeds). Output: `summary/pilot_tables.md`,
`pilot_paired.csv`, `pilot_chosen.json`. With 5 seeds the intervals are wide; the pilot is for deciding what to
extend, not for claims.

**`calib/recall/build_summary_for_review.py`** (2026-12-08; flags `--template`, `--agg`, `--out`, all with defaults).
Builds `figs/recall/SUMMARY_FOR_REVIEW.md`, a self-contained summary of P1, P2 step 1, step 2, the slow-drift scenario
and the pilot for readers without the code or data, from `calib/recall/summary_for_review.tmpl.md`. Tables are copied,
not retyped: a marker `@@T|<source>|<anchor>|<k>@@` is replaced by the k-th table after the first line containing the
anchor in `figs/recall/REPORT_P2S2.md` (`s2`) or `figs/recall/s02/pilot/summary/pilot_tables.md` (`pilot`); `@@LEVELS@@`
is the baseline's level table from `figs/recall/s02/step2/summary/s2_agg.csv`. It runs no experiment and changes no
result file.

    conda run -n BRPC python -m calib.recall.build_summary_for_review

### P2 follow-up (2026-12-08): discrepancy-strength control, archive theta diagnostic, x coverage split

Added after an outside review of the pilot. Nothing here changes a forecast of an existing head: with the defaults
(`lam = 1`, no `--lam`) streams, job keys, result files and manifests are identical to before, and the new retrieval
columns are evaluation only (checked: a 120-batch oracle pass gives the same forecasts with and without them).

**Discrepancy strength lambda** (`calib/recall/multiregime.py`: `MRConfig.lam`, default 1; `truth(x, phi, th, lam)`).
With theta*_t the L2 projection of the truth f_t on [0, 1] (as before), the stream uses

    f_{t,lambda}(x) = y_sim(x, theta*_t) + lambda * (f_t(x) - y_sim(x, theta*_t)),      lambda in [0, 1].

lambda = 1 is the original truth, lambda = 0 a simulator that is exactly right at theta*_t. For every lambda the inputs
x, the noise draws, the regime sequence, the segment lengths and theta*_t are the same (the random draws do not depend
on lambda), and theta*_t is still the L2 projection of f_{t,lambda}: with r = f - y_sim(theta*) and
Delta = y_sim(theta*) - y_sim(theta), ||f_lambda - y_sim(theta)||^2 - ||f_lambda - y_sim(theta*)||^2
= (1 - lambda) ||Delta||^2 + lambda (||Delta + r||^2 - ||r||^2) >= 0. `f_grid` (mean curves on the grid, evaluation
only) uses the same f_lambda.

**Runner flag `--lam <value>`** (`calib/run_recall_multiregime.py`, any profile). Sets `lam` for every job; the job key
gets the suffix `_lam<value>`, the result files a column `lam`, the manifest `config["lam"]`. Without the flag nothing
changes. Thresholds, m, beta and the factors c are not tuned again for lambda < 1.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2w --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/lam1
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2w --workers 8 --tuned figs/recall/s02/tuned.json --lam 0.5 --out_dir figs/recall/s02/lam0.5
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2w --workers 8 --tuned figs/recall/s02/tuned.json --lam 0 --out_dir figs/recall/s02/lam0

(`lam1` is the pilot again, run after the diagnostic columns below were added.)

**Archive theta columns** (`calib/recall/driver.py`, retrieval rows of every search step; they use the true labels and
theta*_t and never enter a forecast). `Tracker.thbar[s]` is the posterior mean of theta of the local learner's
checkpoint after batch s. At search step n of a segment that the local learner started at tau (the last observed batch
is t = tau + n - 1), the checkpoint that belongs to an entrance a is `archive[a + n - 1]`, a learner that has also seen
n batches since its restart, and its error is e(a) = |thbar[a + n - 1] - theta*_t|.

| column | meaning |
|---|---|
| `th_loc_err` | error of the local learner, \|thbar[t] - theta*_t\| |
| `th_sel_err` | sum_a q_a e(a) over the pooled entrances (NaN when nothing is pooled) |
| `th_selmean_err` | error of the pooled mean, \|sum_a q_a thbar[a + n - 1] - theta*_t\| |
| `th_sel_best` | min of e(a) over the pooled entrances |
| `th_all_err`, `th_best_err` | mean and min of e(a) over all available entrances |
| `th_better` | share of all available entrances with e(a) < `th_loc_err` |
| `th_reg_err`, `th_reg_best`, `th_reg_better` | the same three over the entrances of the true regime |
| `th_regend_err`, `th_regend_best` | mean and min error of the last checkpoint of every earlier visit of the true regime |

`th_best_err` and `th_reg_best` are minima over many candidates chosen with theta*_t, so they are optimistic by
construction; the means and the shares are the fair comparison with the local learner.

**`calib/recall/summarize_followup.py`** (flags `--cov <folders>`, `--lam <value>=<folder> ...`, `--out`, `--wide`,
`--lw`, `--workers`). Offline; runs no experiment.

    conda run -n BRPC python -m calib.recall.summarize_followup --cov figs/recall/s02/step2b --lam 1=figs/recall/s02/lam1 0.5=figs/recall/s02/lam0.5 0=figs/recall/s02/lam0 --out figs/recall/s02/followup

- Part A, x coverage. The stream is regenerated from the seed (and checked against the stored theta*) to get the x
  range of every batch. For a forecast of batch t by a local learner with `n_det` = position in its detected segment,
  the learner has seen batches t - n_det + 1 .. t - 1. [0, 1] is cut into four quarters; `cover` = number of quarters
  covered by the union of the seen ranges: 2 "half" (one half interval only), 3 "three quarters", 4 "full".
  `inside` = 1 when the range of the forecast batch lies in that union. Tables by `n_det` group (2, 3, 4, 5-8, >= 9):
  theta error, `rmse_f`, `ls_joint` of the baseline and of the recall heads minus the baseline. At `n_det` = 2 one batch
  has been seen, full with probability 0.5 independently of everything else, so half against full is a randomized
  comparison there.
- Part B, archive theta: the columns above on the search steps of true revisits with an entrance of the true regime,
  by search step, with paired differences against the local learner.
- Part C, lambda: levels and the theta x delta ablation (M1 and hard decision) for every lambda, theta error on
  `all` / `det3` / `rev3`, `rmse_f` on `rev3` / `all`, `ls_joint` on `all`; the coverage tables by lambda.

Output: `<out>/followup_tables.md`, `cover_<folder>.csv`, `cover_lam<value>.csv`, `agg_lam<value>.csv`,
`archive_theta_lam<value>.csv`. Cells are means over seeds with 95% t-intervals; "mean of the six cells" averages the
six tau source x phase cells within a seed first.

**Opt-in gate on the recalled learner's theta step: `HeadSpec.pf_gate`** (`calib/recall/driver.py`, default `"none"` =
unchanged behaviour; added 2026-12-08 after Part B showed where the pooled theta is lost). At a search step n <= m the
head pools the checkpoints `archive[a + n - 1]` and then lets the pooled learner assimilate the newest batch B_t with
the ordinary step: the particle filter reweights (and moves) the theta particles with the discrepancy-free likelihood
of B_t, then B_t is added to every particle's discrepancy. When the inputs of B_t lie in a half interval, that
likelihood is maximal at the L2 projection of the truth on the half interval, not at theta*_t (projection on [0, 1]),
so the step pulls the pooled theta away from theta*_t. The gate skips the particle-filter part of the step and keeps
the discrepancy part (`RecalledLearner.skip_pf_once`):

| `pf_gate` | the recalled learner reweights theta on B_t ... |
|---|---|
| `none` | always |
| `cover` | only if the inputs of the current segment's batches B_tau..B_t reach all four quarters of [0, 1] |
| `batch` | only if the inputs of B_t itself reach all four quarters of [0, 1] |

The rule uses the observed inputs only (`driver.quarter_mask`), no labels and no theta*. It applies to the leader's
search steps and to its steps after the decision (not to continued recall R2 and not to the control learners, which no
gated head uses). `pf_gate` is part of `retrieval_key`, so gated and ungated heads never share a learner; retrieval
rows get `pf_skipped = 1` on search steps where the theta step was skipped. The local learner is not changed.

**Runner profile `p2g`** (`calib/run_recall_multiregime.py`; 5 test seeds x 2 phase modes x 3 tau sources = 30 jobs,
`intervals=True`). Heads: `:off`; `:e0.45[:M1]` and `:e0.45:thonly[:M1]` (the ungated heads of `p2w` with the same
random streams, `P2W_THONLY_POS`; they reproduce that folder); the same four with `:gc` (`pf_gate="cover"`) and `:gb`
(`pf_gate="batch"`), for example `:e0.45:gc:M1`, `:e0.45:thonly:gb`.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2g --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/gate
    conda run -n BRPC python -m calib.recall.summarize_followup --gate figs/recall/s02/gate --out figs/recall/s02/followup_gate

`summarize_followup --gate <folder>` adds Part D: gated against ungated heads and against the baseline (theta error on
`all` / `rev3` / `det3`, `rmse_f` on `rev3` / `all`, `ls_joint`), the same by x coverage at `n_det` = 2, and the Part B
table of the theta the head forecasts with.

**Opt-in gate in the particle filter itself: `PFConfig.theta_gate_x`** (`calib/configs.py`, `calib/pf.py`; default
`None` = every existing method unchanged, checked: ungated passes reproduce the stored results exactly). With
`theta_gate_x = (lo, hi)`, `ParticleFilter.step_batch` returns the batch evidence as before but leaves the theta
particles and their weights untouched (no reweighting, no resampling, no move; `ancestor_indices = None`,
`theta_step_skipped = True` in the returned dict) when the inputs of the batch (first coordinate) do not reach all four
quarters of [lo, hi]. The controller then updates the discrepancy of every particle as usual, and the run-length /
detector statistics use the returned evidence. PF weighting stays discrepancy-free; this only decides WHICH batches
weight theta. Reason: under a discrepancy-free likelihood a batch on a sub-interval pulls theta to the L2 projection
of the truth on that sub-interval, which differs from theta* (projection on the whole input range); see Part A of
`summarize_followup`.

**Local variant `-Gate`** (`calib/recall/local.py`: `GATE`, `split_gate`, `X_RANGE = (0, 1)`). A method name with the
suffix, for example `PS-Oracle-BRPC-F-Gate`, is the same repository method built with `PFConfig.theta_gate_x = (0, 1)`.
Because recalled learners are built with the pass's `PFConfig`, every learner of such a pass is gated (for a recalled
learner this equals `pf_gate="batch"`). Names without the suffix are built exactly as before.

**Runner profile `p2gb`** (5 test seeds x 2 phase modes x 3 tau sources = 30 jobs, local method `PS-*-BRPC-F-Gate`,
`intervals=True`). Heads `SR-*-BRPC-F-Gate:off`, `:e0.45[:M1]`, `:e0.45:thonly[:M1]`, `:e0.45:donly[:M1]` (the 2 x 2 at
the strict threshold with the random streams of `p2w`). With detected tau the gated local learner restarts at its own
detections.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2gb --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/gate_ps
    conda run -n BRPC python -m calib.recall.summarize_followup --cov figs/recall/s02/step2b --lam 1=figs/recall/s02/lam1 0.5=figs/recall/s02/lam0.5 0=figs/recall/s02/lam0 --gate figs/recall/s02/gate --gateps figs/recall/s02/gate_ps --out figs/recall/s02/followup

`summarize_followup --gateps <folder>` (needs `--gate`) adds Part E: methods of the gated pass get the prefix `G/`
(`summarize_s2.parse_method` now knows the variant `gate`); levels, `G/PS - PS`, recall heads against `G/PS` (the 2 x 2
on top of the gated baseline, M1 and hard decision), and the x coverage tables of the gated pass.

**Recall heads on the repository's own environments: runner profile `yx` (2026-12-08)** (opt-in; no existing profile or
method changes, checked: a `p2gb` job reproduces its stored result exactly). `calib/recall/yx_streams.py`
(`make_yx_stream`) draws a stream with the repository's generator classes, unchanged, and wraps it for the recall
driver: `sudden` = `SuddenChangeDataStream` with `build_phi_segments_centered(mag)` (4 segments of `L` observations,
a1 = a3 = 5, a2 = 7.5 + (-1.5, -0.5, 0.5, 1.5) * mag, strictly increasing), `mixed` = `MixedThetaDataStream`
(600 observations, 3 segments, drift 0.009, jump scale 0.28 / 0.38). In both every batch has a fixed size (20 here)
and is stratified on the whole of [0, 1], noise sd 0.2; no regime recurs, so every segment gets its own label and the
revisit subsets are empty. `theta_star` is the full-interval L2 projection.

Profile `yx`: sudden grid L in {80, 120, 200} x mag in {0.5, 1, 2, 3, 5}, seeds 0-4; mixed with the two jump scales,
seeds 101, 202, 303, 404, 505; three tau sources each (255 jobs, well under a minute on 8 workers); sigma_eps 0.2,
plain `PS-*-BRPC-F` local learner (no gate), `intervals=True`. Heads: `:off`, tuned threshold (hard decision and
`:M1`), `:e0.45[:M1]`, `:nomatch:M1`, `:e0.45:thonly:M1`, `:e0.45:donly:M1`. Job options `env`, `bs`, `L`, `mag`,
`total_T`, `drift`, `jump` are stored only for these jobs and appear in the file names.

    conda run -n BRPC python -m calib.run_recall_multiregime --profile yx --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/yx
    conda run -n BRPC python -m calib.recall.summarize_yx --dir figs/recall/s02/yx

`summarize_yx` writes `summary/yx_tables.md`: head minus PS (per seed the mean over the tau sources, 95% t interval
over 5 seeds) on the subsets all, chg (n_true = 1), first3 (n_true 2-4), det3 (n_det 2-4), late (n_true >= 5), pooled
and by jump size, segment length and tau source, plus the share of forecasts with recall on. With L = 80 a segment
has 4 batches, fewer than m = 6, and no head ever borrows.

**Coverage x gate comparison: runner profile `p2x` (2026-12-08)** (opt-in). 5 test seeds x design {H, S} x local
learner {`PS-*-BRPC-F`, `PS-*-BRPC-F-Gate`} x 2 phase modes x 3 tau sources = 120 jobs (about 20 min on 8 workers),
`intervals=True`, heads of `p2gb` (`:off`, `:e0.45[:M1]`, `:e0.45:thonly[:M1]`, `:e0.45:donly[:M1]`; names carry
`-Gate` in the gated passes). Design S: every batch of size 20 on the whole of [0, 1], so the gate never fires there
and the gated pass must equal the plain one (the summary reports the largest absolute difference; it is 0).

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2x --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/covgate
    conda run -n BRPC python -m calib.recall.summarize_covgate --dir figs/recall/s02/covgate

`summarize_covgate` writes `summary/covgate_tables.md`: levels of the baseline and of recall (theta + delta, M1) in
the four cells, recall minus the baseline of the same cell, gated minus ungated, mixed minus full coverage, and the
theta-only / delta-only heads; per seed the mean of the six streams, 95% t interval over the seeds.

**Fused theta for the recalled learner: `HeadSpec.th_fuse` (2026-12-08)** (opt-in, default `"none"`: every existing head
unchanged). Motivation: with the pooled-particles construction the recalled theta is overwritten by the particle-filter
step on the newest batch (likelihood with sigma_eps only, move with `random_walk_scale = 0.1`), so borrowing theta
never changed theta. `calib/recall/theta_fuse.py` (`ThetaFuser`) keeps, next to the particle filter, a grid posterior
of theta (1201 points on [0, 3]) that uses the observed batches only:

    l_t(theta) = exp(-SSE_t(theta) / (2 s_t^2)),   SSE_t(theta) = sum_i (y_i - y_sim(x_i, theta))^2,
    s_t^2      = max(sigma_eps^2, min_theta SSE_t(theta) / N_t)            (misfit-aware scale)
    transition: (1 - h) * N(theta, q^2) + h * flat,   q = HeadSpec.tf_q = 0.02,  h = 0.1
    segment complete: forward filter from a flat prior + backward pass -> hindsight posterior s_b(theta) of each batch b
    search step, entrances a with weights q_a, current segment tau..t:
        prior = (1 - tf_wflat) * sum_a q_a s_a + tf_wflat * flat,   p_t = filter of batches tau..t from that prior
    after the search phase: p_t = one filter step per batch from p_{t-1}

With a gated local method (`-Gate`) a batch that does not cover [0, 1] has l_t = 1. The recalled learner of a
`th_fuse` head takes its theta particles as draws from p_t (`RecalledLearner.from_fused`) and borrows the discrepancy
exactly as `borrow="delta"` does; its step only updates the discrepancy. After the search phase the theta particles are
replaced at every batch by a sample of p_t, assigned by rank so that each particle keeps its discrepancy
(`RecalledLearner.fuse_move`; the pilot `p2t` in `figs/recall/s02/theta` still used a reweighting of the particles by
log p_t - log p_{t-1}, which loses the posterior when it leaves the particles' support). `th_fuse="flat"` is the control: same estimator, same borrowed discrepancy, flat
prior (no theta from history). Retrieval column `tf_err` = |mean of p_t - theta*_t| (evaluation only).

**Runner profile `p2t`** (5 test seeds x 4 settings x 2 phase modes x 3 tau sources = 120 jobs, about 35 min on 8
workers): design S with batch size 20 and 6 (job option `sbs`, stored and shown in the file name only when not 20),
design H with the plain and the gated local learner. Heads at the strict threshold, hard decision and `:M1`:
`:e0.45` (theta + delta, method so far), `:e0.45:donly`, `:e0.45:tf` (`th_fuse="hist"`), `:e0.45:tfflat`
(`th_fuse="flat"`).

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2t --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/theta
    conda run -n BRPC python -m calib.recall.summarize_theta --dir figs/recall/s02/theta

`summarize_theta` writes `summary/theta_tables.md`: theta error levels per setting, paired differences (tf - PS,
tf - tfflat, tf - both, tfflat - PS, ...) for theta error, rmse_f and ls_joint on the subsets rev, rev3, revdet3
(revisit and n_det 2-4) and all, and theta error by tau source.

**Fused theta, official runs (2026-12-09).** `HeadSpec.tf_h` = reset hazard of the grid filter (default 0.1 as in
the pilot). Settings tuned on the validation seeds 1000-1009 without re-running learners:

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2tv --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/theta_val
    conda run -n BRPC python -m calib.recall.tune_theta_fuse --dir figs/recall/s02/theta_val --tuned figs/recall/s02/tuned.json --out figs/recall/s02/tuned_tf.json [--q ... --h ... --w ...]

`p2tv` runs the baseline only (design S with batch 20, design H with the gated learner; 120 jobs, 5 min).
`tune_theta_fuse` regenerates each stream, repeats the strict head's search with the stored restart times and runs
the grid filter for every (q, h, wflat); criterion = mean |theta_hat - theta*| of the hard-decision fused head over
all forecasts (local estimate where the head holds no recalled learner), per seed, then over seeds. Checked against
the real head on a pilot stream (mean difference 1e-4 under full coverage). Result in `figs/recall/s02/tuned_tf.json`
(key `tf`) and `tuned_tf.grid.csv`: q = 0.05, h = 0.02, wflat = 0.02. The criterion is flat below 0.02 in h and
wflat (grid optimum q 0.05, h 0.002, wflat 0.002, 0.0513 against 0.0531, one standard error 0.003); h = 0.02 is the
largest hazard on the grid within one standard error and wflat was set to the same value (wflat 0.1 at h 0.02 was
also within one standard error, 0.0541 against 0.0545; corrected statement, 2026-12-10).

Profiles (heads `:off`, `:e0.45[:M1]`, `:e0.45:tf[:M1]`, `:e0.45:tfflat[:M1]`, fused settings from `tuned["tf"]`):
`p2tfS` = 30 test seeds, design S, batch 20 (180 jobs); `p2tfH` = 30 test seeds, design H, gated local learner (180
jobs); `yxc` = cyclic version of the repository's sudden environment (`yx_streams`, env `sudden_cyc`: the four a2
values recur in the order 1, 2, 3, 4 for 5 cycles; L in {120, 200}, a2 jump in {1, 2, 3}, batch 20, 5 seeds, 90 jobs).

    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2tfS --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_S
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p2tfH --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_H
    conda run -n BRPC python -m calib.run_recall_multiregime --profile yxc   --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/yxc
    conda run -n BRPC python -m calib.recall.summarize_tf --S figs/recall/s02/tf_S --H figs/recall/s02/tf_H --Hplain figs/recall/s02/step2b --yxc figs/recall/s02/yxc --out figs/recall/s02/tf_summary

`summarize_tf` writes `tf_tables.md`: per cell the levels and paired differences (tf - PS, tf - tfflat, tf - both,
tfflat - PS, M1 versions; for the mixed cell also against the ungated baseline of the same streams from `step2b`)
of theta error, rmse_f, ls_joint and cov90 on the subsets all, rev, rev3, revdet3, and theta error by tau source.

Further official cells (30 test seeds each, same heads and tuned settings): profiles `p2tfS6`, `p2tfS10` (design S,
batch size 6 / 10, job option `sbs`) and `p2tfHn` (design H, no gate), output folders `figs/recall/s02/tf_S6`,
`tf_S10`, `tf_Hn`. `python -m calib.recall.summarize_tf_cells --root figs/recall/s02 --out figs/recall/s02/tf_summary`
writes `tf_cells.md`: levels and paired differences of all five cells side by side (M1 as the main version, hard
decision beside it), followed by the full block of each cell.

**Fused theta, corrections after review (2026-12-09, commit 1587c54 and the following one).**
- Transition direction. The kernel K of `ThetaFuser` is row-stochastic (K[i, j] = P(theta_{t+1} = grid j | theta_t =
  grid i)). The forward step is now p_{t+1|t} = (1 - h) K^T p_t + h U and the backward message
  b_{t-1} = (1 - h) K (l_t b_t) + h U^T (l_t b_t); before, K and K^T were swapped, which lost mass at the ends of the
  grid before the normalisation. All fused-theta results in `figs/recall/s02/theta` and `figs/recall/s02/tf_*` were
  produced with the swapped version; the corrected filter writes to `figs/recall/s02/v2/`. The runner's skip rule
  does not see code changes, so corrected runs must go to new folders.
- `HeadSpec.tf_fc` (default "post"): theta used for the forecast of the next batch. "post" = the particles drawn
  from the posterior q_t after the current batch (behaviour so far). "pred" = after the discrepancy update with the
  posterior theta, the particles are replaced by rank (`RecalledLearner.fuse_forecast`) with a sample of
  q_{t+1|t} = (1 - h) K^T q_t + h U (`ThetaFuser.predict`); each particle keeps its discrepancy; the stored posterior
  stays q_t and is advanced once when the next batch arrives. Tuned files: `tuned["tf"]["fc"]`; with
  `tuned["tf"]["fc_both"]` the profiles p2tf* add the heads `:e0.45:tfp[:M1]` and `:e0.45:tfflatp[:M1]`
  (tf_fc = "pred") next to the "post" heads. `tune_theta_fuse --fc pred` evaluates the mean of q_{t+1|t}.
- `freeze_expert`: a pooled source whose discrepancy component is None keeps its particles (simulator mean,
  observation noise) instead of being dropped from the predictive density.
- Rank moves use a stable sort; a search miss clears the stored posterior; th_fuse / tf_fc values are validated.
- Tests: `python -m calib.recall.test_theta_fuse` (mass at the grid ends, brute-force smoothing on 7 grid points and
  3 batches, posterior / advance / predict / gate / history prior, tie order of the rank move, None source).
- Check runs: `figs/recall/s02/v2/tuned_tf_post.json`, `tuned_tf_pred.json` (validation grids with the corrected
  filter) and `v2/tuned_tf.json` (settings kept: q 0.05, h 0.02, wflat 0.02, fc_both); five cells on the test seeds
  5-9 (not used in the pilot):

      for p in S6 S10 S Hn H: python -m calib.run_recall_multiregime --profile p2tf$p --seeds 5 6 7 8 9 --workers 8 --tuned figs/recall/s02/v2/tuned_tf.json --out_dir figs/recall/s02/v2/tf_$p
      python -m calib.recall.summarize_tf_v2 --old figs/recall/s02 --new figs/recall/s02/v2 --out figs/recall/s02/v2/summary

  `summarize_tf_v2` writes `tf_old_new.md`: the same streams before and after the correction, and the "pred" heads.
  Result: no change to three decimals in any cell or metric; "pred" against "post" (M1): theta error +0.000 to
  +0.002 (-0.003 for mixed coverage without the gate), ls_joint +0.05 to +0.11, cov90 +0.006 to +0.012.

**Fused theta, official forecast rule and theta error definition (2026-12-09/10, decided by Michael; commit d3d7253 and the following one).**
The official fused heads forecast batch t + 1 with theta drawn from the one-step predictive
q_{t+1|t} = (1 - h) K^T q_t + h U (`HeadSpec.tf_fc = "pred"`, set through `tuned["tf"]["fc"] = "pred"`), and the
theta error reported for every method is the filtered estimate against the truth of the same batch:

    theta_err    = |E[theta | batches up to s] - theta*_s|                 (state after batch s)
    theta_err_fc = |theta of that state's forecast of batch s + 1 - theta*_{s+1}|      (the definition of all tables before this entry)

- Raw column `theta_filt` (every method and row; `calib/recall/predictive.py`: `Component.theta_filt`,
  `Frozen.theta_filt()`, `freeze_expert(..., theta_filt=)`, `stats`, `mix_stats`, `finish`): posterior mean of theta
  of the state that makes the row's forecast, before any theta transition; the row of batch t + 1 holds
  E[theta | batches up to t]. It equals `theta_hat` except (1) heads with `tf_fc = "pred"`: `theta_hat` is the mean
  of the particles drawn from q_{t+1|t}, `theta_filt` the mean of the particles drawn from q_t
  (`RecalledLearner.fuse_forecast` stores it as `theta_post_mean`; a learner step clears it); (2) `:M1` / `:M1T`
  heads: `theta_hat` is mixed with the forecast weights pi_{t+1|t} = (1 - alpha) p_t + alpha / 2, `theta_filt` with
  the filtered weights p_t (normalised Bayes update before the fixed share; the start weights until the first
  update of the segment), `Head.pi_filt`, raw column `pi_rec_filt`. The vague / control / R2 mixture heads still mix
  `theta_filt` with their forecast weights (not used in the fused-theta profiles).
- What the rule means per learner (read in the code and replayed from raw files by an independent review):
  particle-filter learners (baseline with oracle / wCUSUM restarts, `:off`, `:e0.45`): the update of batch t
  reweights and, when the effective sample size is below N/2, resamples and adds N(0, 0.1^2) noise
  (`calib/pf.py` `step_batch`); nothing happens between the update and the next forecast, so one particle set gives
  both the estimate and the forecast and the rule changes nothing (the move shifts the particle mean by 1e-4 on
  average; resample-and-move fired in 97-100% of the updates checked, so the baseline forecasts with a spread of at
  least about 0.1 in theta). BOCPD baseline: the forecast of batch t + 1 is the mixture of at most five experts
  weighted by the run-length posterior after batch t; the hazard enters once inside the update and every expert
  has assimilated batch t, so theta_hat is a filtered mean. A recall head on a BOCPD stream replaces only the anchor
  expert's component (mass 0.94 on average), so its estimate includes the other experts' means. Gated learners: a
  batch that fails the gate leaves the particle filter unchanged; the fused filter treats it as a missing
  observation and applies the transition only. Fused heads: theta_filt is the mean of 1024 systematic draws from
  q_t (sampling error about 3e-4); the forecast kernel is a Gaussian renormalised on [0, 3], not mean-preserving
  near the ends.
- `summarize_tf` (and `summarize_tf_cells`, `summarize_tf_v2`, which use its loader): theta_err of a row =
  |theta_filt of the row - theta_star of the previous row of the same method| (no value in the first row of a
  stream or after a gap in t: batch 0 has no row, so the estimates after batch 0 and after the last batch are not
  scored). Subset flags are those of the row, so every metric of a subset refers to the same learner states:
  rev3 = the states after 1 to 3 batches of a true revisit segment (their filtered estimate and their forecast of
  the next batch). Files without `theta_filt`: theta_hat is used (`:tfp` / `:tfflatp` heads of
  `figs/recall/s02/v2` get no value); files without `pi_rec_filt`: the filtered M1 value is rebuilt from `pi_rec`,
  alpha and the component rows. The older summarizers (`summarize_theta`, `summarize_s2`, ...) keep the
  forecast-time definition under the name theta_err.
- `load()` stops on an incomplete folder (a job of `profile.json` without raw file, unequal streams per seed, no
  file); `--allow_incomplete` (both scripts) turns that into a warning that is also written into the tables.
  `ci` marks dropped seeds with `(n=K)` and prints a bound that would round to zero with more decimals. The header
  of `tf_cells.md` gives the code version of every cell from the launches recorded in `profile.json`; the runner
  prints a WARNING when a folder is resumed with another code version (finished jobs are skipped, so run-time code
  changes need a new `--out_dir`). `summarize_tf_cells --seeds 5 6 ...` keeps the given seeds; the main table has a
  `tfflat (level)` row.
- `python -m calib.recall.check_tf_raw --dir <cell folder> [--workers 8]`: integrity checks of the raw files of a
  fused-theta cell (theta_filt = theta_hat for baseline and non-fused heads; pred heads differ only with recall on;
  M1 identities for theta_hat and theta_filt; the weight chain start / Bayes update / fixed share; tf settings of
  the metas). Exit 0 = all pass, 1 = a check fails, 2 = M1 filtered checks skipped (file without `pi_rec_filt`).
  `python -m calib.recall.test_tf_report`: tests of the reporting path. `python -m calib.recall.diag_tf_gate --dir
  figs/recall/s02/v3/tf_H --out figs/recall/s02/v3/summary`: theta error of the gated cell split by "prior-only"
  states (the local learner has restarted and no batch has passed the gate since), `tf_gate_prior.md`.
- `tune_theta_fuse --crit filt` (default `fc`): criterion = mean |E[theta | batches up to t] - theta*_t| of the
  hard-decision fused head (local estimate where it holds no recalled learner), estimates after batches 0..T-2,
  independent of `--fc`; default grid 401 points (driver 1201).

      python -m calib.recall.tune_theta_fuse --dir figs/recall/s02/theta_val --tuned figs/recall/s02/tuned.json --out figs/recall/s02/v3/tuned_tf_grid.json --fc pred --crit filt --q 0.02 0.05 0.1 --h 0.002 0.02 0.1 --w 0.002 0.02 0.1

  Grid optimum q 0.05, h 0.002, wflat 0.002: 0.0280 (one standard error 0.0023). The settings in use (q 0.05, h 0.02,
  wflat 0.02, fixed earlier under the forecast criterion) give 0.0301, within one standard error, and were kept;
  baseline 0.0636. `figs/recall/s02/v3/tuned_tf.json` holds them with `fc = "pred"`.
- Official runs, 30 test seeds, all from commit d3d7253 (first seeds 5-9, then the rest with `--allow_config_change`,
  which only accepts the changed seed list; finished jobs are kept):

      for p in S6 S10 S Hn H: python -m calib.run_recall_multiregime --profile p2tf$p --workers 8 --tuned figs/recall/s02/v3/tuned_tf.json --out_dir figs/recall/s02/v3/tf_$p
      python -m calib.recall.summarize_tf_cells --root figs/recall/s02/v3 --out figs/recall/s02/v3/summary
      python -m calib.recall.summarize_tf_cells --root figs/recall/s02/v3 --seeds 5 6 ... 29 --out figs/recall/s02/v3/summary_seeds5-29

  theta_err over all batches, M1 version (mean [95% t interval], 30 seeds; `figs/recall/s02/v3/summary/tf_cells.md`):

  | | full, batch 6 | full, batch 10 | full, batch 20 | mixed, no gate | mixed, gate |
  |---|---|---|---|---|---|
  | baseline | 0.154 | 0.062 | 0.031 | 0.193 | 0.095 |
  | method before (`:e0.45:M1`) | 0.124 | 0.053 | 0.027 | 0.195 | 0.066 |
  | flat control | 0.109 | 0.048 | 0.023 | 0.155 | 0.087 |
  | fused theta | 0.082 | 0.036 | 0.019 | 0.151 | 0.053 |
  | fused - baseline | -0.072 [-0.079, -0.064] | -0.026 [-0.032, -0.019] | -0.012 [-0.017, -0.007] | -0.042 [-0.047, -0.037] | -0.042 [-0.049, -0.035] |
  | fused - flat control | -0.027 [-0.030, -0.024] | -0.012 [-0.014, -0.009] | -0.004 [-0.006, -0.002] | -0.004 [-0.005, -0.003] | -0.034 [-0.038, -0.029] |
  | same on rev3 | -0.058 [-0.064, -0.052] | -0.028 [-0.033, -0.023] | -0.010 [-0.015, -0.006] | -0.011 [-0.014, -0.009] | -0.081 [-0.090, -0.073] |

  fused M1 - baseline: rmse_f -0.052, -0.031, -0.016, -0.051, -0.040; ls_joint +0.69, +0.34, +0.26, +0.43, +0.30;
  cov90 +0.086, +0.042, +0.020, +0.071, +0.042 (all intervals exclude zero). fused M1 - method before: ls_joint
  +0.103, +0.101, +0.110, +0.099, +0.070; cov90 +0.003, -0.004, -0.006, +0.012, +0.002. Seeds 5-29 only (not seen
  in the pilot): fused - baseline -0.071, -0.026, -0.013, -0.043, -0.042, same conclusions.
- Effect of the forecast rule alone (seeds 5-9, same streams, posterior against propagated forecast, M1): theta_err
  unchanged within 0.001; ls_joint +0.04 to +0.11; cov90 +0.006 to +0.012; rmse_f +0.000 to +0.003.
- Caveat for the mixed + gate cell: a restart placed on a batch that fails the gate leaves the gated baseline at
  its prior sample (mean 1.5) until the next batch that passes; these prior-only states carry a large part of the
  baseline's theta error there (see `tf_gate_prior.md`), and the fused head holds its history prior in them.
- Mixed + gate cell split by prior-only states (`figs/recall/s02/v3/summary/tf_gate_prior.md`, oracle and wCUSUM
  streams, 30 seeds): prior-only states are 0.093 of all states and 0.244 of the rev3 states. Baseline theta_err
  0.388 on them and 0.068 elsewhere; fused M1 0.167 and 0.041; fused M1 - baseline -0.221 [-0.247, -0.195] on
  prior-only and -0.027 [-0.034, -0.019] on the other states; fused M1 - flat control M1 -0.221 and
  -0.014 [-0.017, -0.011]. The row "part of the baseline's summed theta_err that comes from them" (0.395 all,
  0.582 rev3) is the mean over seeds of the mean over streams of per-stream ratios; pooled over all states the
  ratio is 0.370 and 0.571 (rev3 by restart source: 0.698 oracle, 0.467 wCUSUM).
- Cyclic sudden environment under the official rule (5 seeds, no tuning on it):

      python -m calib.run_recall_multiregime --profile yxc --workers 8 --tuned figs/recall/s02/v3/tuned_tf.json --out_dir figs/recall/s02/v3/yxc
      python -m calib.recall.summarize_tf --yxc figs/recall/s02/v3/yxc --out figs/recall/s02/v3/summary_yxc

  theta_err, all batches: baseline 0.038, method before 0.038, flat control 0.029, fused M1 0.027;
  fused M1 - baseline -0.011 [-0.016, -0.006]; fused M1 - flat control M1 -0.002 [-0.002, -0.002]; most of the gain
  there comes from the fused estimator itself (flat control - baseline -0.009 [-0.013, -0.005]).
- Known limits of the reporting scripts (independent review, none occurs in the official folders): the M1 rebuild
  for files without `pi_rec_filt` assumes shared learners (not valid for `--no_share_learners` folders) and
  falls back to alpha 0.2 without notice when the meta file is missing; `diag_tf_gate` reads only the jobs listed
  in `profile.json`.

**Particle version of the fused theta (side experiment): `HeadSpec.tf_rep = "particle"` (2026-12-11)** (opt-in,
default `"grid"`: every existing head is unchanged; the shared heads of the runs below are byte-identical to the
official v3 files). Question: does the fused theta get worse when its posterior is held by weighted particles instead
of the 1201-point grid? `calib/recall/theta_fuse_pf.py` (`ParticleThetaFuser`; head side `search_build`,
`step_update`, `forecast_move`, called from `driver.head_step`) keeps everything else of the fused head (retrieval and
recall decisions, borrowed discrepancy, L_t with the misfit scale s_t^2 = max(sigma_eps^2, min SSE_t / N_t) over the
same grid, the gate, q, h, wflat, tf_fc = "pred") and holds every density by M = 1024 weighted particles:

- transition T(theta, theta') = (1 - h) phi((theta' - theta) / q) / (q Z(theta)) + h / 3 on [0, 3], Z(theta) =
  Phi((3 - theta) / q) - Phi(-theta / q): a truncated Gaussian step or a uniform jump (the grid: K renormalised over
  the grid, flat = 1 / G);
- history of a completed segment s..e: bootstrap filter from M stratified U[0, 3] draws (systematic resampling and a
  move by T at every batch), then the marginal smoother (FFBSm, O(M^2) per batch)
  w_i^{b|e} = w_i^b sum_j w_j^{b+1|e} T(theta_i^b, theta_j^{b+1}) / sum_k w_k^b T(theta_k^b, theta_j^{b+1});
- search step with a match: M particles from (1 - wflat) sum_a q_a s_a + wflat U[0, 3] (flat control: U alone) by one
  systematic draw over the mixture, filter over tau..t (no move before batch tau), E[theta] = the weighted mean before
  the resampling (theta_filt, tf_err), systematic resampling to the recalled learner's particles, discrepancy borrowed
  as for the grid head (`RecalledLearner.from_fused`);
- every later batch: the learner's particles (a sample of the forecast distribution) are reweighted by L_t, the
  weighted mean is theta_filt, systematic resampling (each particle's discrepancy follows its ancestor,
  `PooledDelta.resample`), the learner step adds B_t to the discrepancy, then every particle moves by T and keeps its
  discrepancy, also when it jumps (the grid head instead redraws all particles from the grid and hands each draw the
  discrepancy of the particle of the same rank).

Random numbers come from numpy streams of their own (fuser: (pass seed, 0x5046, 1, stream id, q, h, M, replicate);
head: (head seed, 0x5046, stream id, replicate); stream id = crc32 of the stream configuration and seed, local method
and tau source); the entrance labels of the borrowed discrepancy use the head's torch stream as for a grid head; no
existing stream is touched. `HeadSpec` fields: `tf_rep` ("grid" | "particle"; needs th_fuse "hist" or "flat" and
tf_fc "pred"), `tf_M` (0 = the learner's particle count), `tf_pseed` (replicate index). Runner:
`tuned["tf"]["particle"] = {"M": 0, "rng_index": 60, "flat": true, "m1": true, "reps": [...]}` adds to the p2tf*
profiles ":e0.45:tfp[:M1]" and ":e0.45:tfpflat[:M1]" (random-stream positions 60-63) and the replicates
":e0.45:tfp:r<k>" (positions 64, 65, ..., tf_pseed = k); `tuned["tf"]["tags"]` limits the other fused heads. Not
combinable with `fc_both`, whose heads in `figs/recall/s02/v2` are also called ":tfp". Extra outputs:
`pfdiag/<key>.csv.gz` (per batch of every particle head: ESS, share and weight of the particles that jumped, mean /
sd of the particle posterior against the grid posterior of the same batches and decisions, W1; "smooth" rows for the
history), `timing_heads` and `timing_tf` in the metas. Settings fixed a priori (no tuning on the test seeds): M =
1024 (the learner's particle count), q, h, wflat as `figs/recall/s02/v3/tuned_tf.json`.

    python -m calib.recall.test_theta_fuse_pf [--slow]
    for p in S6 S H Hn S10: python -m calib.run_recall_multiregime --profile p2tf$p --seeds 5 6 7 8 9 --workers 8 --tuned figs/recall/pf/tuned_pf.json --out_dir figs/recall/pf/tf_$p
    for p in S6 H Hn: python -m calib.run_recall_multiregime --profile p2tf$p --seeds 5 6 --workers 8 --tuned figs/recall/pf/tuned_pf_rep.json --out_dir figs/recall/pf/rep_$p
    python -m calib.recall.summarize_pf --cells S6=figs/recall/pf/tf_S6 S=figs/recall/pf/tf_S H=figs/recall/pf/tf_H Hn=figs/recall/pf/tf_Hn S10=figs/recall/pf/tf_S10 --reps S6=figs/recall/pf/rep_S6 H=figs/recall/pf/rep_H Hn=figs/recall/pf/rep_Hn --out figs/recall/pf/summary

- Runs: 5 cells x 30 streams (seeds 5-9) and replicate runs (seeds 5-6; S6, H, Hn), every job rc 0.  Shared heads
  identical to the official v3 files (every column of raw, retr and labels: 90 of 90 files per cell, 36 of 36 per
  replicate folder); the particle head of a replicate folder is identical to the one of the main folder (deterministic,
  independent of the other heads); `check_tf_raw` passes in every folder (tfp: the reported tf_err equals
  |theta_filt - theta*| to 4e-16; slope of theta_hat - theta_filt on 1.5 - theta_filt 0.020 = h).
- theta_err (`figs/recall/pf/summary/overview.md`, mean [95% t interval] over the 5 seeds; pooled: per seed the mean
  over the cells):

  | | full, batch 6 | full, batch 10 | full, batch 20 | mixed, no gate | mixed, gate | pooled |
  |---|---|---|---|---|---|---|
  | baseline (PS) | 0.177 | 0.072 | 0.033 | 0.199 | 0.102 | 0.117 |
  | fused, grid (tf) | 0.072 | 0.028 | 0.014 | 0.162 | 0.044 | 0.064 |
  | fused, particles (tfp) | 0.070 | 0.028 | 0.014 | 0.140 | 0.044 | 0.059 |
  | tfp - tf | -0.001 [-0.005, +0.002] | +0.000 [-0.001, +0.001] | +0.000 [+0.0003, +0.001] | -0.022 [-0.032, -0.011] | -0.001 [-0.003, +0.002] | -0.005 [-0.008, -0.001] |
  | same on rev3 | -0.001 [-0.002, +0.001] | +0.000 [-0.0003, +0.001] | +0.002 [+0.001, +0.003] | -0.019 [-0.034, -0.005] | +0.000 [-0.002, +0.002] | -0.003 [-0.007, -0.0002] |
  | same, M1 | -0.000 [-0.003, +0.002] | +0.001 [-0.0002, +0.001] | +0.000 [+0.0001, +0.001] | -0.011 [-0.016, -0.006] | +0.000 [-0.0005, +0.001] | -0.002 [-0.003, -0.001] |
  | flat controls: tfpflat - tfflat | -0.002 [-0.004, +0.001] | -0.000 [-0.001, +0.0004] | +0.001 [+0.0002, +0.001] | -0.018 [-0.026, -0.010] | -0.000 [-0.002, +0.001] | -0.004 [-0.006, -0.002] |
  | history, particles: tfp - tfpflat | -0.040 [-0.052, -0.027] | -0.017 [-0.030, -0.003] | -0.005 [-0.010, +0.001] | -0.009 [-0.015, -0.003] | -0.046 [-0.068, -0.024] | -0.023 [-0.034, -0.012] |
  | tfp - PS | -0.106 [-0.132, -0.080] | -0.044 [-0.081, -0.008] | -0.019 [-0.039, +0.001] | -0.059 [-0.079, -0.039] | -0.059 [-0.096, -0.021] | -0.057 [-0.080, -0.035] |
  | tf - PS | -0.105 [-0.128, -0.082] | -0.045 [-0.081, -0.008] | -0.019 [-0.039, +0.001] | -0.037 [-0.051, -0.023] | -0.058 [-0.093, -0.023] | -0.053 [-0.072, -0.033] |

  In the batch-20 cell tfp - tf is +0.0003 to +0.0005 in every seed (all batches).  Forecasts, tfp - tf (pooled, all
  batches): rmse_f -0.000 [-0.001, +0.0005] (cells -0.002 to +0.001; rev3 +0.001 [+0.0003, +0.001]), ls_joint
  +0.001 [-0.005, +0.007] (every cell's interval holds 0; rev3 -0.001 [-0.003, -0.0001]), cov90 +0.005
  [+0.005, +0.006] (+0.005 to +0.006 in every cell, all intervals above 0; M1 +0.003): slightly wider 90% intervals,
  closer to the nominal level (pooled tf 0.873, tfp 0.878; PS 0.837).  Not tested: the cause of the cov90 shift
  (candidate: a particle that moves keeps the discrepancy of its old theta, where the rank assignment moves every
  discrepancy by the smallest step).
- Particle against grid posterior, same rows and decisions (`diagnostics.md`): median ESS / M before the resampling
  0.78-1.0 at the search steps and later batches, 0.68-0.71 in the history (Hn 0.59-0.63 and 0.47); share of
  particles from the uniform jump 0.020 = h; median W1 0.0014-0.0051; |mean_p - mean_g| > 0.05 in 0.2-2.5% of the
  rows of the S cells and H, 7-10% in Hn.  In Hn the particle mean is the closer one: err_p - err_g -0.020
  [-0.030, -0.011] at the search steps and -0.034 [-0.050, -0.017] at the later batches, and the half-window batches
  (the ones the gate neutralises) carry 85-95% of it (-0.039, -0.057, history -0.037 on them; full windows -0.002,
  -0.011, -0.002); in H both windows are within 0.002.
- Offline filter alone (flat prior over the true segments, no learner; mean error over 11140 batches of 10 streams;
  particle rows: mean of 3 random seeds):

      python -m calib.recall.pf_filter_only --design S --seeds 5 6 7 8 9 --M 256 1024 4096 16384 --reps 3 > figs/recall/pf/filter_only/S.md
      python -m calib.recall.pf_filter_only --design H --seeds 5 6 7 8 9 --M 256 1024 4096 16384 --reps 3 > figs/recall/pf/filter_only/H_nogate.md
      python -m calib.recall.pf_filter_only --design H --gate --seeds 5 6 7 8 9 --M 256 1024 4096 16384 --reps 3 > figs/recall/pf/filter_only/H_gate.md

  | | grid | M = 256 | M = 1024 | M = 4096 | M = 16384 |
  |---|---|---|---|---|---|
  | design H, no gate | 0.1586 | 0.1185 | 0.1347 | 0.1523 | 0.1572 |
  | same, half-window batches | 0.2457 | 0.1712 | 0.2025 | 0.2351 | 0.2431 |
  | design H, gate | 0.0706 | 0.0706 | 0.0707 | 0.0704 | 0.0706 |
  | design S (batch 20) | 0.0143 | 0.0145 | 0.0144 | 0.0143 | 0.0143 |

  The particle filter converges to the grid filter as M grows, so the Hn gain is a property of the finite-M
  approximation, not of a better posterior, and the batch-20 penalty is a finite-M loss.  Interpretation, not tested
  further: with fewer particles the filter follows the misleading likelihoods of ungated half-window batches less than
  the exact posterior does (the gate removes those batches and the gap).
- Monte Carlo reference (three more particle replicates of the hard head, other draws everywhere, history included;
  same streams and decisions): in S6 and H the particle-grid differences behave as Monte Carlo noise (|z| > 3.18 in
  4.7-5.3% of the rows, the 4-run mean is half as far from the grid as one run); in Hn they do not average out (6.3-7.6%
  of the rows, the 4-run mean 0.8 times as far), and every replicate shows the same theta_err gain over tf (-0.015 to
  -0.019; 2 seeds, wide intervals).
- Runtime per stream (`runtime.md`, mean over the 30 streams of a cell): the four particle heads plus the particle
  fuser 56-85 s against 44-71 s for the four grid heads plus the grid fuser (ratio 1.20-1.29); the heads themselves
  take the same time (tf 22.4 s, tfp 22.4 s in S6), the difference is the history (particle fuser 11-13 s, FFBSm
  O(M^2), against 0.5-0.7 s); whole job 135-211 s, peak memory at most 649 MB.
- Answer: with the settings of the grid version (nothing tuned for the particles, M = 1024) the particle fused theta is
  not worse: equal within 0.002 in four cells (a significant +0.0004 with batch 20), better in the mixed cell without
  the gate (-0.022 [-0.032, -0.011]), which comes from the finite particle count, not from the estimator.

### v4 (2026-12-11): Phase 1 diagnostics on the particle fused theta

Version naming (docs/notes/recall_versions.md): v3 = grid fused theta (tag `recall-v3`, 514c156), v3p = particle
representation (tag `recall-v3p`, f07f782, its 30-seed run in `figs/recall/s02/v3p`), v4 = this section: the method of
Soft_Recall_BRPC_new.tex with the particle fused theta as the base, plus the Phase 1 diagnostics below. v4 results go
to `figs/recall/s02/v4/<cell>` only (runner profiles `p4<cell>`), every raw row of a v4 job carries `version = v4`,
and `summarize_v4` prints the version and the code commit of the runs. Every new behaviour is opt-in: all earlier
heads, profiles and outputs are unchanged (checks at the end). Tuned file `figs/recall/s02/v4/tuned_v4.json`: the v3
settings (`figs/recall/s02/v3/tuned_tf.json`) and the v3p particle block, no new tuned value.

**1. Observed-input distance, `HeadSpec.dist = "obs"`** (default `"grid"`). The search compares the current batch
i = tau + r with the historical batch j = a + r by

    e(i, j) = (1 / N_i) sum_{x in X_i} (mu_i(x) - mu_j(x))^2   if the inputs X_i miss a quarter of [0, 1]
    e(i, j) = sum_k h_k (mu_i(g_k) - mu_j(g_k))^2              otherwise (the J = 50 grid, as before)

with the gate's rule for "covers [0, 1]" (`quarter_mask(X_i) == 15`: a point in each of [0, .25), [.25, .5),
[.5, .75), [.75, 1]). D_n^2 = (1 / |R|) sum_{r in R} e(tau + r, a + r), eps and beta unchanged. The mean curve of a
batch is evaluated exactly at any input: `Fingerprinter.fit` returns the weights w_b on the 301-point theta grid and
the discrepancy means m_b,k on the 12-point support, and

    mu_b(x) = sum_k w_b,k y_sim(x, theta_k) + k(x, Z) K_ZZ^{-1} mbar_b,    mbar_b = sum_k w_b,k m_b,k,

so (w_b, mbar_b), 313 numbers per batch, are kept (`fingerprints_and_states`, `driver.ObsDist`; the grid mean curves
are the same numbers as before). Test (`test_recall_v4`): equal to a brute-force sum to 2e-12 (relative); a full batch
keeps the grid value exactly; a linear interpolation of the grid curves at the inputs would err by up to 0.009 in
mu (median 0.004) and by a median 0.3% (max 1.4%) in e(i, j). In design S every batch covers [0, 1] (batch sizes 6,
10, 20 are stratified on [0, 1]), so "obs" equals "grid" there; the v4 profiles run the obs head in design H only.

**2. Retrieval weights, `HeadSpec.qw`** (default `"softmax"`): the retained set is the one of the method (Q_t =
{D_n^2 <= eps^2}, softmax q of s = -beta n D_n^2, top `max_ent` = 32 by q with q >= `q_floor` = 1e-4, at least the
best); "softmax" renormalises q on it (the earlier arithmetic, `driver.select_q`), "uniform" puts 1 / |retained| on
every retained entrance, "top1" puts weight 1 on the first one of that order (largest q = smallest D_n^2 without a
label prior). The weights go everywhere the method uses q: the theta prior mixture of the fused heads, the entrance
labels of the borrowed discrepancy (systematic allocation in proportion to the weights), the pooled checkpoints of
the old method, the segment label (`_label_from_q`) and the retrieval diagnostics (qmax, sel_*). Not changed: the M1
start weight (pi_start = "dist" uses Dmin = min D_n, a distance, not a weight) and `corr_label_w` (weight of the true
regime under softmax q over Q_t, a diagnostic).

**3. 2 x 2 ablation of the fused head**, `HeadSpec.tf_delta` ("borrow" | "fresh") and `tf_on` ("match" | "always").
What the existing flat control does: `th_fuse = "flat"` (":tfflat", ":tfpflat") replaces only the theta prior by
U[0, 3]; the discrepancy is still borrowed (`RecalledLearner.from_fused` -> `_delta_only`: every particle gets an
entrance label by systematic allocation in proportion to the weights, randomly permuted, and the discrepancy mean of
that entrance's checkpoint particle nearest in theta, with the checkpoint's support, hyperparameters and covariance),
and it is built only when the search finds a match. So ":tfpflat" is "delta only". "Delta not borrowed"
(`tf_delta = "fresh"`, `from_fused(delta="fresh")`): no checkpoint of history is read; one discrepancy block (label 0,
entrance -1) with the local learner's support and kernel hyperparameters at batch t (`archive[t]`, the anchor expert
after B_t), prior mean 0 and covariance K_ZZ, updated with B_tau..B_{t-1} at the head's theta particles (as
`fresh_component` of the earlier borrow="theta" ablation); the learner step then adds B_t, later batches as for every
fused head (the discrepancy follows each particle through the resampling). If the local discrepancy is not
initialised yet, the block is built at the first later batch where it is (`refresh_fresh`; in the first 300 batches of
four streams, S6 and H + gate with bocpd, S and H + gate with wcusum, it was initialised at the first batch of every
segment). No random number is drawn for it. Entrance labels:
none (one label); the segment label of the leader still comes from the retrieval weights, as for every head.
`tf_on = "always"` (with th_fuse "flat", tf_delta "fresh"): no search; at the first batch of every segment of the local
learner (the stream start included) the head builds the fused learner from U[0, 3] filtered over that batch, then
continues every batch as a recalled learner after the decision; M1 start weight 1/2 (there is no distance).

| v4 head | theta prior | delta | active | HeadSpec |
|---|---|---|---|---|
| ":e0.45:tfp" (both, = v3p) | history | borrowed | after a match | th_fuse hist |
| ":e0.45:tfp:dfresh" (theta only) | history | fresh | after a match | th_fuse hist, tf_delta fresh |
| ":e0.45:tfpflat" (delta only, = v3p) | U[0, 3] | borrowed | after a match | th_fuse flat |
| ":e0.45:tfpflat:dfresh" (neither) | U[0, 3] | fresh | after a match | th_fuse flat, tf_delta fresh |
| ":tfploc" (neither, improved local) | U[0, 3] | fresh | every batch | + tf_on always |

The first four differ only in what they take from history (same search, same decisions, same estimator); ":tfploc"
is the estimator without any history and without the search. Grid versions (group "grid", off by default):
":e0.45:tf:dfresh", ":e0.45:tfflat:dfresh", ":tfloc". Each with ":M1".

**4. Controlled recurrence, `MRConfig.recur = r`** (default None: the stream is unchanged). Recurrence rate := share
of the segments after the first whose regime appeared in an earlier segment. The draws of the base stream are made
as before (segment lengths, phases, batch sizes, input windows, inputs and noise come from the same random streams in
the same order); the regimes and their order are replaced by `recurrence_plan` (own random stream (seed, 53)):
exactly R = round(r (n_segments - 1)) segments recur, at positions drawn without replacement from segments 3..80; a
recurring segment takes a regime seen before, uniformly among those at mean-curve distance >= min_sep (0.25) from the
regime before it; every other segment opens a new regime drawn from the base distribution (a1 ~ U[1.5, 3],
b0 ~ U[5, 9.5], b1 = b0 + U[-1, 1]) until it is >= min_sep from the regime before it and >= NEW_SEP_FRAC * min_sep
from every earlier regime. NEW_SEP_FRAC = 1/2 is a constant fixed a priori: the base rule (min_sep between all regimes)
is infeasible for up to 80 regimes (38 separated regimes could not be drawn in 200000 tries; at 0.2 about 50 of 80
in 300000), at 0.125 80 regimes take a few hundred draws. No confusable partners, no transition structure (pred_type
"uniform"). r = 0: 80 regimes, rev is empty; r = 0.25: 20 recurring segments, 60 regimes; r = 0.5: 40 and 40.
`revisit` and the first-visit subsets keep their meaning. `PassConfig.seg_diag` adds `dmin_prev` = distance of the
row's regime to the nearest regime of an earlier segment (0 on a revisit, nan in the first segment). The particle
heads' stream number includes r when it is set (`theta_fuse_pf.stream_id`; MRConfig.recur is not in the
configuration's text, so every earlier stream keeps its number). What r = 0 is: "no exact recurrence, dense
near-twins", not a control without information from history. With 80 regimes in this parameter space most new
regimes lie close to an earlier one (seeds 10-14, first visits of the r0 streams: 395, of which 81% at dmin_prev <=
min_sep = 0.25 and 92% at <= 0.45, the search threshold eps of the e0.45 heads; median 0.157, 90% quantile 0.36;
r25: 92% <= 0.45, median 0.18; r50: 89%, median 0.21; the base streams (K = 10 + 2 confusable partners): 45 first
visits, 16% <= 0.25, 58% <= 0.45, median 0.42). So r0 / r25 / r50 are a series in the share of exact revisits on a
background of near-twins, and the tables present them as a series (summarize_v4 `series.md`) with the first-visit
split by dmin_prev <= eps / > eps (item 9). How far apart 80 new regimes can be: item 10.

**5. Theta interval, `PassConfig.theta_ci`** (columns `th_lo90`, `th_hi90`): the central 90% interval [Q(0.05),
Q(0.95)] (lower weighted quantiles) of the filtered theta posterior of the state that makes the row's forecast, the
same state as `theta_filt`: local learner = the mixture of the experts' particles (weights: expert mass x particle
weight; the repository particle filter's particles after its step, i.e. after a resampling with its random-walk
move when that happened, as `theta_hat`); old method's recalled learner = its particles after the step; particle
fused head = the weighted particles before the resampling (`tf_p["th"], tf_p["w"]`); grid fused head = the grid
posterior; M0 head with recall = the mixture over the experts with the recalled learner in place of the anchor expert;
M1 = the two parts' filtered posteriors under the filtered weights (as theta_filt). Coverage in the summary: theta*
of the previous row inside the row's interval, the alignment of theta_err.

**6. Tables, `calib/recall/summarize_v4.py`** (heads labelled from their HeadSpec fields in the meta files; several
folders per cell allowed). Per cell and head: theta_err, th_cov90, th_w90, rmse_f, ls_joint, cov90 on all | rev | rev3 |
first | first3; paired differences (obs - both, uni - both, top1 - both, each ablation - both, - neither and - loc,
neither - loc, both - old, everything - PS; with ":M1"): rows of the same stream and batch, per-stream mean, per-seed
mean, 95% t interval over the seeds; pooled over the cells that have both heads. Every line gives n rows / n streams /
n seeds and "call" (A < B, A > B, or "too wide" when the interval contains 0); missing jobs or heads are listed;
incomplete folders stop the script unless `--allow_incomplete`. Additions after the review: item 9.

**7. Outside review of the particle code (v3p, 2026-12-11)**: summarize_pf now pairs differences per stream
before averaging (`per_seed_diff`: per stream the difference of the two heads' stream means, then per seed, then over
seeds; the replicate differences too), labels heads from the HeadSpec in the meta file (`label_spec`: tf / tfp by
tf_rep, only heads with tf_fc "pred"; names only as a fallback without meta), the replicate table uses only tfp and
tfp:r<k> and the 97.5% t quantile with runs - 1 degrees of freedom, ESS / M uses the fuser's M from the HeadSpec, a job
with particle heads but no (or an empty) pfdiag file is listed instead of failing or being skipped silently, and the
tables carry the version and code commit of the runs; the runner's resume check requires pfdiag for a job with
particle heads; `tuned["tf"]["particle"] = {}` now switches the particle heads on with defaults (it was read as off);
`norm_w` with all weights -inf returns equal weights; systematic positions are clipped below 1; profile `yxc2` = yxc
with the particle stream number also keyed by L, mag (`Stream.sid_extra`, opt-in; yxc unchanged). Not changed: the
offline filter `pf_filter_only` draws its flat start by stratified sampling (one uniform per stratum, as the history
filter `close_segment`), while the online flat control (`prior_sample` with flat_only) uses one systematic offset
(evenly spaced particles); both are unbiased; the offline numbers in the v3p section keep their meaning for the
history filter and are an approximation for the online search step.

**8. Common random numbers (follow-up after the independent review, 2026-12-11).** Head i of a job draws from
generator objects of its own, seeded by its position i (`HeadSpec.rng_index`, else the list position): the torch
generator `TorchRNG(seed * 1000 + 17 + i)` (driver.Head; swapped into the global torch state only while the head
works) and, for a particle fused head, `pf_rng = default_rng([seed * 1000 + 17 + i, TAG, stream_id, tf_pseed])`
(resampling and move of the head's theta particles). The fusers' history filters have streams of their own, keyed by
the fuser's settings and the stream, not by any head. Two heads on the same position therefore get the same
sequences and neither consumes the other's numbers. The v4 variants now use the positions of their reference:
":tfp:dfresh", ":tfp:quni", ":tfp:qtop1", ":tfp:dobs" at 60/61 (as ":tfp"), ":tfpflat:dfresh" at 62/63 (as
":tfpflat"); grid ":tf:dfresh" 40/41, ":tfflat:dfresh" 42/43. ":tfploc" (84/85) and ":tfloc" (104/105) keep positions
of their own (no search, no reference with the same draws). The base heads keep their positions and numbers.
Consequence for the 2 x 2 of the particle heads (the default groups): the theta of a hard particle fused head is a
function of pf_rng, the fuser and the decisions; it never reads the discrepancy (the borrowed discrepancy's entrance
labels come from the torch generator, the fresh block draws nothing). With equal positions thonly = both and neither =
donly in theta_filt, theta_hat, th_lo90, th_hi90, hence in theta_err, th_cov90 and th_w90, row by row. For hard
particle heads the discrepancy factor can only show in the forecast metrics (rmse_f, ls_joint, cov90); for M1 heads it
also reaches theta, through the mixture weights (which follow the forecasts). Not for the grid group (off by default):
a grid fused head draws its theta sample from the torch generator, after the borrowed discrepancy's entrance labels
have used that generator, so the grid thonly and both (neither and donly) draw theta from different parts of the same
sequence and differ slightly in theta (second review); common random numbers still align their other draws. Before the change these theta differences were pure Monte Carlo noise of different draws, about
the size of the effects of interest (independent review). Pairs on different positions (thonly - neither, both - old,
X - loc, X - PS) are as before. Independence where it matters: the seed enters every generator, so the seeds stay
independent replicates and the t intervals over seeds keep their meaning; within a seed a variant and its reference
are now positively correlated, which is the purpose; uni, top1 and obs share the draws of "both" (and each other's),
but no table compares two of them with each other. Learner sharing is unchanged: the share key (`retrieval_key`) holds
every option that changes the search or the learner (dist, qw, tf_delta, tf_on, th_fuse, ...) but not the position, and
each variant differs from its reference in an option, so none follows another (M1 heads follow their M0 head as
before). Common random numbers last only while the two heads take the same decisions (item 12 (a): obs against
both). Checks: `test_wiring` (positions as in heads_v4): thonly = both and neither = donly in recall_on, theta_filt,
theta_hat, th_lo90, th_hi90 in all 159 rows; rmse_f differs in 101 of the 101 rows with recall on and in no other row.
On the first 260 batches of p4S6 (seed 0, reset, bocpd) and p4H (seed 4, reset, oracle, gate): ":tfp:dfresh" =
":tfp" and ":tfpflat:dfresh" = ":tfpflat" in every theta column of all 259 rows; rmse_f differs in all 188 (S6) / 157
(H) rows with recall on; the M1 versions differ in theta_filt in 164 / 141 rows.

**9. Tables, additions (summarize_v4).**
- Subsets first_near / first_far: first visits whose regime has an earlier regime at dmin_prev <= eps / > eps
  (`--eps`, default 0.45 = the search threshold of the e0.45 heads, a setting of the method, not a tuned value).
- Streams table (head of levels.md): per cell the streams, mean segments, recurrence rate = revisits / (segments - 1),
  first visits, the share of first visits with dmin_prev <= min_sep (0.25) and <= eps, quantiles of dmin_prev.
- `differences_by_state.md`: every paired difference A - B (B = the reference) on the subsets all, rev and first, split
  by the recall state of the two heads in the row (raw column recall_on = the head holds a recalled or fused learner;
  PS and ":off" never): both on | reference on only | other on only | both off, with the share of the rows (mean over
  seeds of the per-seed share) and mean [95% t-CI] over seeds per state. "Both on" isolates the factor under study when
  both heads run the same kind of estimator; the one-sided states hold the effect of switching estimators (a recalled
  learner against the local learner). For X - loc (loc is on in every row) the split is the split by X's recall_on.
  Every line (a cell or the pool) uses the cells and seeds of the difference itself: share = per seed the rows of the
  state over the rows of the difference, averaged over the pooled cells, then over the seeds, a state without rows
  counting 0 (so the four shares of a line sum to 1); the mean only where the state has rows (pooled: per seed the mean
  over the pooled cells with rows of the state). A difference that is exactly 0 in every seed is called "identical"
  (in every table), not "too wide".
- `retrieval.md`: per head and cell: share of rows with recall on; at the search steps (retrieval rows with entrances
  available, n_ent > 0) the match rate (Q_t not empty) over all steps, at revisits and at first visits, and the mean
  |Q_t|; at matched steps the mean number of retained entrances (n_sel), at matched steps of revisits the weight of
  the retained entrances on the true regime (sel_corr_w, an evaluation column) and at matched steps of first visits
  the weight on other regimes (1 - sel_corr_w); first visits: share of rows with recall on (this includes a recalled
  learner carried over from the previous segment until the change is detected) and share of first-visit segments with
  a false recall = a matched search step in the segment with weight > 1/2 on other regimes (a match to the segment's
  own earlier batches after a spurious change point is not one), split by dmin_prev <= eps / > eps. Per stream, then
  the mean over a seed's streams, then over seeds (t intervals in v4_tables.csv, kind rdiag). M1 heads share the
  search of their M0 head (no retrieval rows of their own); ":tfploc" does not search.
- `series.md`: the cells of one design family (name without r<k>) ordered by recurrence rate (r0, r25, r50, base
  cell) with the share of near first visits, the levels of PS, both, neither, loc and the differences both - PS,
  neither - both, loc - both, thonly - both, donly - both, both - old (theta_err, rmse_f, ls_joint; subset all).
- A pooled line drops a seed that has no value in one of the pooled cells, and now names the dropped seeds.
- `v4_streams.csv.gz` (compressed; it was v4_streams.csv).

**10. How far apart can 80 new regimes be?** (A bound set by the generator, not by results.) The r0 streams need 80
regimes. The greedy rule of `recurrence_plan` (draw from the base distribution until the new regime is >= min_sep from
the previous one and >= f min_sep from every earlier one) was run for larger f with a vectorised copy of the same
sampler (a scratch script, not in the repository; own random stream; budget 2 million candidates per regime):
f = 0.6 (distance 0.15): all 40 seeds of the test and validation ranges (0-29, 1000-1009) reach 80 regimes, but the
hardest regime of a seed needed up to about 475000 candidates, more than the generator's cap of 200000; f = 0.65
(0.1625): none of seeds 10-14 reaches 80 (they stop at 70-75 regimes); earlier probes: f = 0.8 (0.2) about 50 of 80,
f = 1 (0.25) not even 38. The feasible bound is therefore about f = 0.6, barely above the value in use (0.5), and even
there every new regime would lie within about 0.15-0.2 of an earlier one, far inside the search threshold eps = 0.45.
An r0 control with new regimes beyond eps from all earlier ones cannot be built with 80 regimes in this regime space
(it would need a wider parameter range, i.e. another stream design). No profile is added; r0 keeps NEW_SEP_FRAC = 1/2
and is read as "no exact recurrence, dense near-twins" (item 4).

**11. Thread determinism and tests.** `main()` of the runner sets OMP / MKL / OPENBLAS / NUMEXPR_NUM_THREADS = 1 with
setdefault after numpy and torch are imported. Workers of a pool (`--workers N`, N > 1) start after that and inherit
the variables, so they run single-threaded BLAS; with `--workers 1` the jobs run in the main process, whose BLAS was
already initialised with its default threads, and multithreaded reductions differ in the last digits (the review found
such differences in pfdiag between --workers 1 and N; a matrix-vector product checked here gives other bits with 1
thread than with the default, and setting the variables after the import does not change them). Not changed for any
profile (it would change existing numbers); the v4 commands export the variables before Python starts, and runs with
one worker are byte-comparable with runs with N workers only when the variables are exported. The identity checks of
this section set them before any import. Test fix: the first version of this section described the wiring test as
"design H"; it uses design S (batch 6) without an obs head. `test_wiring_obs` adds the obs head: on 120 batches of a
design-H stream with the gate (seed 5, reset) the observed-input distance is evaluated, and only for current batches
that miss a quarter of [0, 1] (55 partial batches; 115 evaluations for 37 current batches); on 100 batches of a
design-S stream (every batch covers [0, 1]) the obs head equals the grid head in every row and every retrieval row
(Qsize, selections, decisions, forecasts) and the observed-input evaluation is never called.

**12. Outside review of the v4 commit (2026-12-11): limitations and summary fixes.** No run output changes.
- (a) Common random numbers hold only while two heads take the same decisions. ":tfp:dobs" and its reference ":tfp"
  measure different distances on partial batches (e.g. grid 0.773 against observed 0.407 on one synthetic batch), so
  one can match at eps = 0.45 where the other does not; the matching head then draws (the theta prior sample, the
  discrepancy labels) and the other does not, and from that batch on the two generators are out of step. After their
  match decisions first differ, the both-on rows of obs - both contain Monte Carlo noise of independent-like draws, to
  be judged against the replicate noise floor (the spread between independent particle replicates of the same head,
  tfp against tfp:r<k> in the v3p replicate tables; the p4 profiles run no replicate heads). The same holds for any
  pair whose decisions differ; thonly / both, neither / donly, uni / top1 / both share the search and its decisions.
- (b) The theta interval of a grid fused head is the exact grid quantile only with tf_fc = "pred" (the grid posterior
  is kept for the interval); with tf_fc = "post" it comes from the head's sampled particles (one review case: eight
  particles, a gated flat posterior: [0.178, 2.804] against the exact [0.150, 2.850]). The p4 profiles use "pred" for
  every fused head, grid group included.
- (c) The weighted lower 5% / 95% quantiles (`predictive.wquantile`) compare a floating cumulative sum of the weights
  with 0.05 / 0.95; on an exact tie of the cumulative weight with the level the rounding can pick the next atom (20
  equally weighted atoms 1..20: Q(0.05) = 2 instead of 1). It needs exactly tied weights (equal-weight atoms after a
  resampling); the effect is at most one atom.
- (d) The fresh discrepancy block (`tf_delta = "fresh"`) starts from mean 0 and covariance K_ZZ, and the first batch
  appended to it triggers one Markov propagation of the discrepancy before the update (the block has both mean and
  covariance set), so the first effective prior covariance is about 1.00001 K_ZZ instead of K_ZZ (default settings).
- (e) The retrieval files of v4 jobs write the flags top1_match, any_match, top1_reg_ok and any_reg as floats (1.0 /
  0.0): the ":tfploc" head writes retrieval rows without a search, where these flags are empty. Values are unchanged
  (the review compared a completed S6 job of both commits: every shared raw, retrieval, label and pfdiag value equal).
- Summary fixes (summarize_v4, summarize_pf; tests in the fast part of test_recall_v4, `test_summary_inputs`): a head
  present in several folders of a cell must have the same (method, t) rows and the same value in every column of the
  union of the raw files' columns there (numbers exactly after exact float parsing, `float_precision="round_trip"`, in
  these comparison reads only; NaN = NaN; a column missing in one file counts as NaN there, so a column that is NaN
  everywhere does not stop it; text equal; the message gives the largest absolute difference). Before, four columns on
  the common rows were compared, so a change of th_hi90 alone passed and the result depended on the folder order. The
  retrieval rows of such a head are compared by the same rule (rows matched by their order within the head) instead of
  keeping the first folder's silently. A (method, t) key in two rows of one raw file stops the script. A job is used
  only when every folder of the cell has its meta, raw and retrieval files: otherwise the script stops and names the
  missing files (at most 10 paths and a count), or with `--allow_incomplete` it skips the job in every folder (raw and
  retrieval alike) and lists it in the NOTES of every table (before, a job with meta but no raw file was scheduled and
  failed, and a missing retrieval file was skipped silently). runtime.md now reads only the meta files of the jobs in
  the tables: meta files of jobs outside the manifest's job_keys (or skipped as incomplete) are ignored. A "|" in a
  column name is escaped in every Markdown header ("mean |Q_t|" broke the retrieval table). summarize_pf reads a
  header-only v4 pfdiag file (column names without rows and without mean_g) as an empty diagnostics file and lists it
  (before: AttributeError), and rows without the grid columns get mean_g, sd_g, w1 = NaN.

**Runner** (`calib/run_recall_multiregime.py`): profiles p4S6 (design S, batch 6), p4S (batch 20), p4H (design H +
gate), p4Hn (design H, no gate), p4S6r0 / p4S6r25 / p4S6r50 and p4Hr0 / p4Hr25 / p4Hr50 (recurrence 0, 0.25, 0.5);
jobs = seeds (default 10-14) x phase (reset, random) x tau source (oracle, wcusum, bocpd), with intervals, theta_ci,
seg_diag, job field version = "v4" (and recur); default `--tuned figs/recall/s02/v4/tuned_v4.json`, default
`--out_dir figs/recall/s02/v4/<cell>`. Heads (`heads_v4`, groups `tuned["tf"]["v4"]["groups"]`, default base, abl, qw,
obs): base = ":off", ":e0.45[:M1]" (rng 10/11), ":e0.45:tfp[:M1]" (60/61), ":e0.45:tfpflat[:M1]" (62/63), the v3p heads
on their v3p random streams; abl = ":e0.45:tfp:dfresh[:M1]" (60/61), ":e0.45:tfpflat:dfresh[:M1]" (62/63),
":tfploc[:M1]" (84/85); qw = ":e0.45:tfp:quni[:M1]" (60/61), ":e0.45:tfp:qtop1[:M1]" (60/61); obs (design H only) =
":e0.45:tfp:dobs[:M1]" (60/61); grid (off by default) = ":e0.45:tf[:M1]" (40/41), ":e0.45:tfflat[:M1]" (42/43),
":e0.45:tf:dfresh[:M1]" (40/41), ":e0.45:tfflat:dfresh[:M1]" (42/43), ":tfloc[:M1]" (104/105). Every variant draws
on the positions of its reference (common random numbers, item 8); the first version of this section had the
variants on positions of their own (80-91, 100-103).

**Checks (2026-12-11, CPU, before any v4 run).** `python -m calib.recall.test_recall_v4` (fast part) and
`--slow` (`test_wiring`: 160 batches of a design-S stream with batch size 6 (seed 5, phase reset): which heads read
checkpoints of history, smoothed histories, the search distance, fresh discrepancy blocks; the head without history
is active from the first batch; adding the new heads leaves the shared heads' rows identical; theta_ci only adds
columns; common random numbers (item 8); `test_wiring_obs`: the observed-input distance on 120 batches of a design-H
stream with the gate and on 100 batches of a design-S stream, item 11) pass; `test_theta_fuse`,
`test_theta_fuse_pf`, `test_tf_report` pass. Earlier heads are byte-identical to the code of f07f782 (every column of
raw, retr, labels and pfdiag over the first 260 batches of one job per profile, 200 for yxc): p2tfS6, p2tfS, p2tfH,
p2tfHn, p2tfS10, yxc; with theta_ci and seg_diag on, the earlier columns are unchanged. The base heads of a p4 job
equal the same heads of the p2tf job on the same stream (p4S6 against p2tfS6 seed 0, p4H against p2tfH seed 4).
summarize_pf with the fixes writes byte-identical tables for the v3p H folder (180 jobs; every stream has both heads of
every pair there, so pairing per stream changes nothing), apart from the new version line.

**Smoke runs** (one full job per profile: seed 10, phase reset, tau source bocpd, the slowest kind; two jobs at a time
next to six other jobs on the machine; in a scratch copy of the repository, not kept): wall 230 s (p4S6),
277 s (p4S), 251 s (p4H), 248 s (p4Hn), 215 s (p4S6r0), 221 s (p4Hr0); the same jobs with the 11 v3p heads took
199, 264, 184, 188 s. Peak memory 540-680 MB per job. Per head (S6, head_step + head_forecast): ":e0.45" 32 s, tfp 35 s,
tfpflat 34 s, tfp:quni 35 s, tfp:qtop1 10.5 s, tfp:dfresh 8.6 s, tfpflat:dfresh 7.5 s, tfploc 5.3 s (one discrepancy
block instead of a pool is cheaper), every M1 follower 1.7 s and the local learner 23 s (0.5 s and 10 s in the v3p
runs, which had no theta interval and less load); tfp:dobs 37 s in H. The theta-interval columns have a value in
every row; the r0 streams have 80 regimes, recurrence rate 0, first visits at 0.125-0.98 (mean 0.22) from the nearest
earlier regime (base stream of the same seed: 9 first visits, 0.20-1.47, mean 0.54). One seed gives no interval; no
result is read from these runs. (These smoke jobs had the variants on their first positions, 80-91; item 8 changes
only which random numbers they draw, not the work, so the times stand.)

**Commands** (bash; export the thread variables first, item 11; in PowerShell `$env:OMP_NUM_THREADS = "1"` etc.).

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
    # unit tests
    python -m calib.recall.test_recall_v4 [--slow]
    # 1-seed smoke (one job; a smoke run must not use the folder of the real run: the manifest records seeds and limit;
    # with --workers 1 the job runs in the main process: byte-comparable with a run of N workers only with the exports)
    python -m calib.run_recall_multiregime --profile p4H --seeds 10 --limit 1 --workers 1 --out_dir figs/recall/s02/v4/smoke/H
    # Phase 1: seeds 10-14, 30 jobs per cell; tuned file figs/recall/s02/v4/tuned_v4.json and folder figs/recall/s02/v4/<cell> by default
    for c in S6 S H Hn S6r0 Hr0; do python -m calib.run_recall_multiregime --profile p4$c --seeds 10 11 12 13 14 --workers 6; done
    # optional: recurrence 0.25 / 0.5 (the series r0 / r25 / r50 of item 4)
    for c in S6r25 S6r50 Hr25 Hr50; do python -m calib.run_recall_multiregime --profile p4$c --seeds 10 11 12 13 14 --workers 6; done
    python -m calib.recall.summarize_v4 --cells S6=figs/recall/s02/v4/S6 S=figs/recall/s02/v4/S H=figs/recall/s02/v4/H \
        Hn=figs/recall/s02/v4/Hn S6r0=figs/recall/s02/v4/S6r0 Hr0=figs/recall/s02/v4/Hr0 --out figs/recall/s02/v4/summary
    # with the optional cells: add S6r25=figs/recall/s02/v4/S6r25 S6r50=... Hr25=... Hr50=... to --cells

Expected time with 6 workers on an otherwise idle machine (from the smoke jobs and the ratio of the mean job to the
bocpd job in the v3p folders, 0.82-0.95): 18-21 min per cell, about 2 h for the six cells, about 1.2 h more for the
four optional ones. No job is expected above 6 min (largest smoke job 277 s, design S batch 20). If jobs do take longer,
the head groups can run in two folders of the same cell without changing any number (every head draws from generator
objects of its own, seeded by its position, and the fusers do not depend on the other heads): copy tuned_v4.json twice with `tf.v4.groups` = ["base", "qw",
"obs"] and ["abl"], run each with `--tuned <file> --out_dir figs/recall/s02/v4/<cell>` and `.../<cell>_abl`, and give
summarize_v4 both folders (`H=figs/recall/s02/v4/H,figs/recall/s02/v4/H_abl`); each folder repeats the local
learner and the particle fuser (about 35-40 s per job).

### v4o (2026-12-11): retrieval diagnostics of the particle fused head (oracles, random controls, window-end prior)

Version naming (docs/notes/recall_versions.md): v4o = the v4 code plus the options below, used only to diagnose the
retrieval of the v4 method (the particle fused head ":e0.45:tfp", "both" in the v4 tables). The heads ":oth", ":odl"
and their combinations are DIAGNOSTIC ORACLES: their retrieval reads the simulation's true regime quantities at run
time, which no method can do. They show what a separate retrieval for theta and for the discrepancy could gain and
are never a candidate method; their names (":o..."), the HeadSpec flag `oracle = True` (required with, and only allowed
with, an oracle retrieval) and every table mark them. No other head reads the truth for a decision, and no other head
may read an oracle head's state: `_run_pass` refuses (ValueError) a head without `oracle = True` whose leader (the
shared learner, labels and retrieval; also the leader an R2 or control head follows) or vague component (vague = "pool":
the head named by vague_head and the head whose learner that is) is an oracle head. These are the only paths by which
a head reads another head's learner or forecast; the control learner, the fusers and the local learner read the
observed batches only. Results go to
`figs/recall/s02/v4o/<cell>` only (profiles `p4o<cell>`, job field version = "v4o"). Every new behaviour is opt-in:
all earlier heads, profiles and outputs are unchanged (checks, item 10). Tuned file
`figs/recall/s02/v4o/tuned_v4o.json`: a copy of tuned_v4.json with the head groups of v4o, no new tuned value.

**1. The search of every v4o head is the reference's (response retrieval).** At batch t of the search phase (n = t -
tau + 1 <= m = 6 batches of the current segment, tau = segment start of the tracker) the candidates are the entrances
a of completed segments (`Tracker.entrances`: a batch a of an earlier completed segment with a + m - 1 <= the
segment's end and a + max(m, n) - 1 < tau). The aligned window of a candidate is the set of pairs (tau + r, a + r),
r in R (W0: R = 0..n-1): the current segment's batches tau..t, each paired with the historical batch at the same
offset from the entrance, a..a + n - 1; a candidate's window is compared batch by batch with the current one, and
batch t is aligned with a + n - 1. D_n^2(a) = (1 / |R|) sum_r e(tau + r, a + r) (mean-curve distance on the J = 50
grid), Q_t = {a : D_n^2(a) <= eps^2}, q = softmax over Q_t of s = -beta |R| D_n^2, retained set = the top max_ent = 32
by q with q >= q_floor = 1e-4 (`driver.select_q`); k_t = its size (n_sel in the retrieval rows) = min(|Q_t|, 32): with
beta = 1, eps = 0.45 and |R| <= 6 every q in Q_t is >= exp(-1.215) / |Q_t| = 0.30 / |Q_t|, so the floor would bind
only for |Q_t| > 2900 candidates (smoke stream: 1134 batches; mean k_t 18 at its matched steps). The response order
of all candidates (`oracle.response_rank`): Q_t in the order of select_q (its first k_t are the retained entrances,
in the order the reference passes them), then the other candidates by D_n^2. The reference builds its learner from
the retained set: theta prior (1 - wflat) sum_a q_a s_a + wflat U[0, 3] with s_a the smoothed law of the entrance
batch a (aligned with tau), filtered over tau..t; the discrepancy borrowed from the checkpoints archive[a + n - 1]
(entrance labels by systematic allocation in proportion to q). A v4o head searches exactly so: the same Q_t and k_t,
recall at the same batches (none when k_t = 0), the same M1 start weight (pi_start "dist": clip(1 - D_min / eps,
0.05, 0.95), D_min = the smallest D_n over Q_t, the response distance) and the same retrieval rows. Only the entrance
sets (entrances and weights) that feed the theta prior and the discrepancy change (items 3, 4), or, for ":wend", the
batches of the prior (item 5).

**2. True quantities and distances** (`calib/recall/oracle.py`). Per batch b of a MultiRegime stream: theta*_b =
batches[b]["th"] = theta_star(phi_b) = argmin over the 3001-point grid on [0, 3] of the mean over 401 points of [0, 1]
of (y_sim(x, theta) - eta(x; phi_b))^2 (the theta* of every theta table), and the true discrepancy (rho = 1)

    delta*_b(x) = f_b(x) - y_sim(x, theta*_b) = lam (eta(x; phi_b) - sin(5 theta*_b x) - 5 x),

f_b = truth(x, phi_b, theta*_b, lam) the noiseless curve, eta(x; a1, a2, a3) = a1 x cos(a2 x) + a3 x, phi_b the
regime's parameters at the batch's phase (and drift shift): theta* and delta* change within a segment with the
phase. Distances of a candidate a at the search step of batch t, over the response rule's aligned pairs:

    d_theta^2(a) = (1 / |R|) sum_{r in R} (theta*_{tau+r} - theta*_{a+r})^2
    d_delta^2(a) = (1 / |R|) sum_{r in R} int_0^1 (delta*_{tau+r}(x) - delta*_{a+r}(x))^2 dx,

the integral by the midpoint rule on G = 400 points x_k = (k + 1/2) / 400 (relative error <= 5e-5 against adaptive
quadrature, test). Tables report d_theta = sqrt(d_theta^2) (theta units) and d_delta = sqrt(d_delta^2) (L2 on
[0, 1]). The truth (`OracleTruth`) is built once per pass, only when a head is an oracle or PassConfig.oracle_diag is
on (otherwise nothing can read it); the distances are cached per search step.

**3. Oracle retrievals**, `HeadSpec.ret_theta = "otheta"` (theta prior) and `ret_delta = "odelta"` (discrepancy),
default "resp", both need `oracle = True`; `ret_sel = "match" | "top1"` (default "match"). At a search step where the
response rule retains k_t >= 1 entrances:
- "match": the k_t candidates with the smallest d^2 (d_theta^2 or d_delta^2; ties: response order), any candidates of
  the step, inside or outside Q_t (only the count is matched with the response rule), weighted with the response
  rule's own retained weights q_(1) >= ... >= q_(k_t) in oracle order (the nearest gets q_(1));
- "top1": the single nearest candidate, weight 1.
k_t = 0: no recall, as the reference. Every set is passed in the response order, so a set with the reference's
entrances and weights gives the reference's arrays, and the head the reference's numbers. Why these weights: count
and weight profile are the reference's, so oracle - reference differs only in which entrances are used; weights from
the oracle distance (a softmax of -d^2 / T) would need a temperature T (a new constant without a tuning rule), and
equal weights would change the weights as well. Heads: ":oth" (theta prior from the true-theta retrieval,
discrepancy from the response), ":odl" (discrepancy from the true-discrepancy retrieval, theta prior from the
response), ":oth:odl" (each from its own oracle), ":oth:top1", ":odl:top1"; each with ":M1". First visits (the
segment's regime has no earlier true segment): mostly the candidates are other regimes' entrances and the oracle
takes the nearest of those; but the visit's own earlier batches become candidates when the detected boundaries differ
from the true ones (a spurious restart m or more batches into the visit, or a detection of the visit's start m or more
batches late, completes a detected segment that holds batches of the current regime), and the oracle can then take
them. The tables report first visits apart (subset first), with the share of their search steps that have a candidate
of the current true regime (retrieval column any_reg, item 9).

**4. Random-retrieval controls** (no truth), `HeadSpec.ret_theta = "random" | "all"`. At the same steps (k_t >= 1),
for the theta prior: "random" (":rnd") takes k_t candidates drawn uniformly without replacement from all candidates of
the step, equal weights 1 / k_t, with a generator of the head's own (`Head.sel_rng = default_rng([seed * 1000 + 17 + i,
SEL_TAG = 0x524E44, stream_id])`, i = the head's random-stream position 60, used for nothing else), so the head's other
draws are the reference's; "all" (":hall") takes every candidate of the step with weight 1 / (number of candidates).
The discrepancy is the response's. M1 twins as above.

**5. Window-end prior**, `HeadSpec.tf_prior = "end"` (":wend"; default "start"; with the response retrieval only). At
the search step of batch t (n batches tau..t, retained entrances a with weights q, w_flat as the reference):

    theta_t ~ (1 - w_flat) sum_a q_a s_{e(a)} + w_flat U[0, 3],   e(a) = a + n - 1 (the historical batch aligned with t),

then only batch t's likelihood is absorbed (no move before t; the batches tau..t-1 are not used for theta at this
step). If a + n - 1 ran past the last batch of a's segment, e(a) = that last batch and the case is counted
(retrieval column wend_clip); under the entrance rule (a + m - 1 <= segment end, n <= m) it cannot happen (count 0 in
the tests and the smoke run). The particle fuser stores the smoothed law of every batch of every completed segment
(ParticleThetaFuser.close_segment), so s_{e(a)} exists, as does the grid fuser's for the diagnostics. Later batches
continue as the reference (step_update after the search phase; at the next search step the prior is rebuilt by the
same rule). Discrepancy, retrieval, decisions, M1 start: the reference's. Common random numbers: the prior draw uses
the reference's first uniform, the (n - 1)(1 + 3 M) uniforms of the reference's filter over tau + 1..t are drawn and
discarded, the resampling uses the reference's last uniform: every later draw is the reference's. With n = 1 the head
is the reference (test: m = 1, every row equal). Reading: with theta constant within a regime, s_a = s_{a+n-1} up to
estimation noise (the smoothed laws of one segment estimate one theta), and :wend - :tfp isolates what the current
batches tau..t-1 add to theta at the search step. In these streams theta* moves with the phase (and the drift), so
s_{a+n-1} also carries the historical segment's own movement from a to a + n - 1, which the aligned window matches
with tau..t.

**6. Common random numbers.** Every oracle and control head is on the reference's positions (60/61; ":tfpflat" 62/63
as in v4). Draws of a particle fused leader at a search step with a match: pf_rng 1 (prior) + (n - 1)(1 + 3 M)
(filter) + 1 (resampling); torch 1 + randperm(P) for the discrepancy's entrance labels (`RecalledLearner._delta_only`,
the count does not depend on the number of entrances); after the search phase pf_rng 1 (step_update) + 3 M
(forecast_move) per batch. No count depends on the entrance sets, and the search (when a head builds, steps, moves) is
the reference's, so the generators of every v4o head stay in step with the reference's in every row (test: every
generator of every v4o leader ends a pass in the reference's state). Consequences:
- a hard head whose governing search step had the reference's sets and weights (raw o_same = 1) has the reference's
  row (every column); with an oracle distance that ranks like the response rule, every "match" oracle head equals the
  reference in every row, M1 included (test);
- the theta of a hard particle head never reads the discrepancy (the discrepancy's labels come from torch; theta
  from pf_rng, the fuser and the decisions; the learner step after a build only updates the discrepancy), so ":odl"
  and ":odl:top1" have the reference's theta_filt, theta_hat, th_lo90, th_hi90 in every row and their theta_err,
  th_cov90 and th_w90 differences are exactly 0 (test; summarize_v4o checks.md on the runs). Not for M1 heads: the
  mixture weight follows the forecasts;
- M1 heads start with the reference's weight but their weights follow their forecasts, so an M1 row can differ after
  an earlier difference in the segment even when its governing step had the reference's sets;
- where draws could fall out of step: nowhere in this code (generator states equal at the end of a pass; switching
  ":rnd" on or off leaves every other head unchanged). To watch if the code changes: a discrepancy draw whose count
  depended on the number of entrances would shift the torch stream of ":odl:top1" (one entrance) against the
  reference; the ":wend" discard must match the filter's draw pattern (systematic 1 + move 3 M per batch); a selection
  drawing from pf_rng or torch would shift everything after it (hence sel_rng).

**7. Columns.** `PassConfig.oracle_diag` (opt-in; on in the v4o jobs) adds to the retrieval row of every search step
with candidates of every searching head (evaluation only; no decision reads them): n_true (position of batch t in its
true segment, 1 = its first batch, as the raw column n_true; the existing columns revisit and seg_true_start say
whether t is in a true revisit segment and where it starts); o_resp1, o_th1, o_dl1 = the response-nearest candidate
(first in the response order), the true-theta- and the true-discrepancy-nearest (ties: response order), o_*_reg their
true regimes, o_ne_th / o_ne_dl = 1 if the oracle-nearest differs from the response-nearest, o_ne_th_reg /
o_ne_dl_reg = 1 if their regimes differ; distances o_dth_* (d_theta) and o_ddl_* (d_delta) of the response top 1
(_resp1), the best candidate (_best), the mean over all candidates with equal weights (_all, the ":hall" set) and, at
steps with k_t >= 1, the q-weighted retained set (_respq) and the oracle "match" set with the response weights (_oq,
the smallest weighted distance reachable with that count and those weights). Heads with a set of their own (oracle,
":rnd", ":hall"), at steps with k_t >= 1: o_th_n / o_dl_n (entrances of the theta / discrepancy set), o_th_same /
o_dl_same (1 = the response rule's entrances and weights), o_th_corr_w / o_dl_corr_w (weight on the current true
regime), o_th_dq / o_dl_dq (weighted d_theta / d_delta of the set; nan for ":rnd" / ":hall" without oracle_diag),
o_th_ddl (weighted d_delta of the theta-prior set: for ":rnd" the true-discrepancy distance of its random theta
entrances, whose own discrepancy is the response set's; evaluation only, no draw, written after the other columns;
nan without the truth). ":wend": wend_clip, wend_skip (= n - 1 batches not used). The existing column any_reg (1 if a
candidate of the step belongs to the current true regime) is read by the tables. Raw rows of the heads with a set of
their own and of their M1 twins: o_same (1 / 0: the search step that built the row's recalled learner had / had not
the reference's sets and weights) and o_gov_t (that step's batch), written on exactly the rows with recall
(recall_on = 1), nan on the others.

**8. Runner.** Profiles p4oS6, p4oS, p4oH, p4oHn (the cells of p4S6, p4S, p4H, p4Hn; jobs = seeds (default 10-14) x
phase (reset, random) x tau source (oracle, wcusum, bocpd) with intervals, theta_ci, seg_diag, oracle_diag, version
"v4o"; the job keys are those of the p4 jobs); default `--tuned figs/recall/s02/v4o/tuned_v4o.json`, default
`--out_dir figs/recall/s02/v4o/<cell>`. Heads (`heads_v4o`, groups `tuned["tf"]["v4o"]["groups"]`, default base,
oracle, ctrl): base ":off", ":e0.45:tfp[:M1]" (60/61, the reference), ":e0.45:tfpflat[:M1]" (62/63), with the specs of
the p4 job (same numbers); oracle ":e0.45:tfp:oth", ":e0.45:tfp:odl", ":e0.45:tfp:oth:odl", ":e0.45:tfp:oth:top1",
":e0.45:tfp:odl:top1"; ctrl ":e0.45:tfp:rnd", ":e0.45:tfp:hall", ":e0.45:tfp:wend"; each with ":M1", all at 60/61:
21 heads, 10 of them searching. The share key (`retrieval_key`) adds the v4o options when they are not the defaults,
so each v4o head leads and its M1 twin follows it. The job signature leaves the v4o fields out while they have their
defaults (`_LATER_HEAD_FIELDS`), so finished folders of earlier profiles stay finished; meta files now list the new
fields with their defaults.

**9. Tables, `calib/recall/summarize_v4o.py`** (one folder per cell; heads labelled from their HeadSpec fields: PS,
off, ref, flat, oracle-th, oracle-dl, oracle-th+dl, oracle-th-top1, oracle-dl-top1, rnd, hall, wend, with ":M1"):
- levels and paired differences of theta_err, th_cov90, th_w90, rmse_f, ls_joint, cov90 on all | rev | rev3 | first
  (summarize_v4.masks; rev3 = the rows n_true 2-4 of a revisit, the forecasts after 1-3 of its batches): oracle - ref,
  rnd - ref, hall - ref, wend - ref, rnd - flat, hall - flat, ref - flat, ref - PS, the same with ":M1"; rows of A and
  B of the same stream and batch, per stream the mean, per seed the mean over its streams, mean and 95% t interval
  over the seeds; pooled: per seed the mean over the cells (summarize_v4.aggregate, one name at a time);
- each X - ref difference of an oracle or random head split by the state of X's row: no recall (recall_on != 1) |
  sets identical (recall, o_same = 1) | different (recall, o_same = 0) (share of the rows; mean [CI] per state);
- retrieval.md, from ref's retrieval rows (every search step with candidates, and the matched ones; subsets all |
  rev | rev3 (the search steps at the batches n_true 1-3 of a revisit, which build the learners of the rev3 rows) |
  first): the share of steps with a candidate of the current true regime (any_reg; on first visits: steps whose
  candidates include the visit's own earlier batches, item 3), disagreement shares o_ne_th, o_ne_th_reg, o_ne_dl,
  o_ne_dl_reg, match share, k_t, the share of matched steps whose oracle-th / oracle-dl set equals the response set,
  and d_theta / d_delta of the response top 1, the best candidate, the response set, the oracle set, the random set
  (":rnd" row of the same step: o_th_dq and o_th_ddl) and all candidates;
- decision.md / decision.csv: block 1 oracle - ref, block 2 ref - rnd ("response - random") and ref - hall
  ("response - all-history"), theta_err and rmse_f on rev3 and all, hard and M1; call by the interval only: "gain"
  (upper end < 0: the first-named head is better), "no gain" (lower end >= 0, or 0 in every seed), "too wide";
- checks.md: max |difference| on the rows with identical sets (hard heads: 0 expected), hard oracle-dl theta = ref
  theta (theta_filt, theta_hat, th_lo90 and th_hi90 compared themselves in every row, a value on one side only counts
  as inf; 0 expected), o_same written on exactly the recall rows (0), entrance counts = k_t (n_ent for hall), k_t =
  ref's k_t at every step, window-end clipping (0);
- strict: every job of every folder finished (meta, raw and retr files), of version v4o with oracle_diag, the same
  heads in every job, the raw column o_same present for the heads with a set of their own (oracle, rnd, hall, with
  ":M1") and written on exactly their recall rows, the raw theta columns of the hard oracle-dl check present, the
  oracle diagnostics columns in ref's retrieval rows; otherwise it stops unless --allow_incomplete (then listed under
  NOTES; a stream without a usable o_same is left out of the split). A stream without search steps with candidates
  (no retrieval rows) is valid: zero search steps (Streams table), no retrieval statistic from it. Only the jobs of
  the folder's job list (profile.json) that the tables use enter any table, the runtime table included. Markdown cells
  escape "|"; v4o_tables.csv, v4o_streams.csv.gz, decision.csv, checks.csv. summarize_v4 does not read v4o folders
  (it would label the oracle heads "both" and stop on the duplicate label).

**10. Checks (2026-12-11, CPU, thread variables exported, before any v4o run).** Earlier profiles are byte-identical
to the code of 49547fa (every column of raw, retr, labels and pfdiag and the meta signature over the first 400
batches of one job per profile, the whole 120-batch stream for yxc): p2tfS6, p2tfS10, p2tfS, p2tfH, p2tfHn, yxc, p4S6,
p4S, p4Hn, p4S6r0, p4Hr25, p4H (the meta files list the new HeadSpec fields with their defaults, as for the fields of
earlier versions). The base heads of a p4o job equal the same heads of the p4 job on the same stream (every p4 column
of raw, retr, labels and pfdiag, for the local learner, ":off", ":e0.45:tfp[:M1]" and ":e0.45:tfpflat[:M1]"):
identical over 400 batches for p4oS6 / p4S6 (seed 10, reset, wcusum), p4oS / p4S (seed 11, random, bocpd), p4oH /
p4H (seed 12, random, oracle) and p4oHn / p4Hn (seed 10, reset, wcusum), and over the whole stream of the smoke job
(1133 rows per head). After the review fixes (reader isolation, o_th_ddl, summary strictness; same day): p4S6 and
p2tfS6 (400 batches) and p2w (the profile with vague = "pool", 200 batches) still byte-identical to 49547fa; the p4oS6
job (400 batches) has base heads identical to p4S6, and its raw, labels and pfdiag files are byte-identical to the
p4oS6 job before the fixes, its retr file too once the new column o_th_ddl is removed.

**11. Tests**, `python -m calib.recall.test_recall_v4o` (all pass, about 1.3 min with one thread; the pass tests run
one design-S stream with batch size 6, seed 5, phase reset, 120 batches, 64 particles, local learner PS-Oracle-BRPC-F):
- test_distances: d_theta^2 and d_delta^2 against adaptive quadrature of the true curves (lam 1 and 0.5; relative
  error <= 1e-4, observed <= 5e-5) and the step cache;
- test_selection: 300 random steps through the real select_q: match = k_t entrances with the retained weights in
  oracle order, top1, sets in the response order, candidates outside Q_t chosen when nearer; with the oracle distance
  equal to the response distance the oracle set is the response set (entrances and weights);
- test_options_and_runner: allowed and refused option combinations; the p4 heads keep their specs, share keys and
  job signatures; the base heads of a p4o job equal the p4 job's heads (every field); each v4o head is the reference
  but for its v4o fields and leads its share key with its M1 twin following; the p4o jobs are the p4 jobs (keys and
  fields) but for profile, version and oracle_diag;
- test_off_unchanged: the base heads are unchanged by the v4o heads and oracle_diag (raw, retr, labels, pfdiag);
  without them no new column appears and the truth is never built (also not for a pass with :rnd, :hall, :wend);
- test_counts_identity_crn: the same search as the reference (n, n_ent, Qsize, n_sel at every step), the entrance
  counts (k_t; 1 for top1; all candidates for hall), hard rows with identical sets = the reference's rows (every
  numeric column), ":odl" / ":odl:top1" theta = the reference's theta in every row, M1 start weights = the
  reference's, every generator of every v4o leader ends the pass in the reference's state, wend_clip = 0 and wend_skip
  = n - 1, diagnostics sanity (best <= response top 1, oracle set <= response set), o_th_ddl at exactly the matched
  steps (":hall" = the all-candidate mean o_ddl_all, the heads with the response theta prior = o_ddl_respq, ":rnd" not
  below the best candidate and not always the response set's);
- test_identity_when_oracle_ranks_like_response: with the oracle distance replaced by D^2 the three "match" oracle heads
  equal the reference in every row (M0 and M1, raw, retr, pfdiag);
- test_wend_n1: with m = 1 the window-end head equals the reference in every row (M0 and M1, raw, retr, pfdiag);
- test_rnd_and_truth_isolation: a pass without :rnd gives every other head the same rows; perturbing the truth
  changes the oracle heads only;
- test_reader_isolation: a head without the oracle flag with vague = "pool" and an oracle vague_head (":oth" or its M1
  twin), or with an oracle leader (forced by one retrieval key for every head), stops the pass (ValueError); a
  vague_head that is not an oracle is accepted;
- test_summary: summarize_v4o on two synthetic folders with known effects (levels, differences, split shares, decision
  calls, checks 0, markdown table structure with escaped pipes), and its refusals (a missing retr file, a v4 folder);
  a job left out is not timed;
- test_summary_strict: oracle-dl's theta mirrored at theta* (same errors, coverage and widths) is caught by the hard
  check; a stream without retrieval rows is valid (zero search steps, no retrieval statistic); a meta file outside the
  job list is not timed; the first-visit share of steps with a candidate of the current regime and the random set's
  d_delta are the values written; o_same missing in a stream, or not written on a recall row, stops the script, and
  with --allow_incomplete is noted and leaves that stream out of the split.

**Smoke run** (one full job, seed 10, phase reset, tau source bocpd, design H with the gate, p4oH next to the p4H job of
the same stream in the same code, two jobs at a time, other jobs on the machine; output in a scratch folder, not kept):
wall 299 s (p4oH) against 229 s (p4H); per head (head_step + head_forecast): ref 27.7 s, flat 23.5 s, the oracle
leaders 23.6-24.2 s, ":odl:top1" 12.3 s (one discrepancy block), rnd 24.0 s, hall 27.6 s, wend 23.0 s, every M1
follower 1.3 s, the local learner 24 s. The truncated identity jobs (400 batches, two at a time) took 69 / 112 / 70 /
63 s (p4oS6 / p4oS / p4oH / p4oHn) against 52 / 76 / 53 / 48 s for the p4 jobs. summarize_v4o on the smoke folder
writes every table; checks.md: all 0 for the hard heads (rows with identical sets; ":odl" and ":odl:top1"
theta_filt, theta_hat, th_lo90, th_hi90 equal to ref's in all 1133 rows; o_same on exactly the recall rows for the 14
heads with a set of their own; entrance counts at the 675 matched steps; k_t = ref's at the 731 search steps with
candidates; no window-end batch clipped). First visits of this stream: 6 of its 74 search steps with candidates (4 of
48 matched) had a candidate of the current regime. The smoke run predates o_th_ddl (no random-set d_delta line). One
seed gives no interval; no result is read from this run.

**Commands** (bash; export the thread variables first; in PowerShell `$env:OMP_NUM_THREADS = "1"` etc.).

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
    # unit tests (about 1.3 min)
    python -m calib.recall.test_recall_v4o
    # 1-seed smoke (one job; not the folder of the real run)
    python -m calib.run_recall_multiregime --profile p4oH --seeds 10 --limit 1 --workers 1 --out_dir figs/recall/s02/v4o/smoke/H
    # seeds 10-14, 30 jobs per cell; tuned file figs/recall/s02/v4o/tuned_v4o.json and folder figs/recall/s02/v4o/<cell> by default
    for c in S6 S H Hn; do python -m calib.run_recall_multiregime --profile p4o$c --seeds 10 11 12 13 14 --workers 6; done
    python -m calib.recall.summarize_v4o --cells S6=figs/recall/s02/v4o/S6 S=figs/recall/s02/v4o/S H=figs/recall/s02/v4o/H \
        Hn=figs/recall/s02/v4o/Hn --out figs/recall/s02/v4o/summary

Expected time with 6 workers on an otherwise idle machine: a v4o job takes 1.3-1.5 times the p4 job of the same
stream (smoke 1.31, truncated jobs 1.31-1.47), so about 25-30 min per cell (v4: 18-21 min) and 1.7-2 h for the four
cells; no job is expected above 7 min (largest v4 smoke job 277 s, design S batch 20, times 1.47). summarize_v4o reads
one folder per cell: keep the head groups of a cell in one folder (every pair is formed within a job).

**Limits.** The oracle heads show what a retrieval with the response rule's count, weights and timing gains when it
knows the truth; they are not a strict upper bound (an entrance nearer in the true theta can still carry a worse
estimated smoothed law, and another count, weights from the true distance or a search on the truth could do better or
worse). "Nearest" is over the aligned pairs of batches (theta* and delta* move with the phase), not by regime label;
the o_*_reg columns report the regimes. Only the particle fused head with the grid distance and softmax weights has
these options (validate_v4o refuses others); tested with the window W0 of the v4 heads (W1 / W2 give other aligned
pairs and are accepted, untested). k_t is the number of entrances the response rule retains (min(|Q_t|, 32) here), not
|Q_t|. The truth exists only for MultiRegime streams (batch fields phi and th); OracleTruth refuses other streams. The
window-end prior draws from the particle fuser's smoothed laws (ParticleThetaFuser.smo: every batch of every completed
segment, forward filter and backward smoothing at close_segment), as the reference's prior; its grid diagnostics in
pfdiag (mean_g, sd_g, w1) use the grid fuser's smoothed laws of the same batches times the grid likelihood of batch t.

### v4.1 stream options (2026-12-12): input coverage, regime separation, non-recurring regimes, discrepancy strength

Version naming (docs/notes/recall_versions.md): "v4.1 stream options" = options of the MultiRegime generator
(calib/recall/multiregime.py) for the v4.1 screens; no learner, head, runner or summary changes. Every option is a
plain MRConfig field. No tracked runner exposes them yet: the screening tool (delivered separately) builds
`make_stream(seed, MRConfig(**options))` from key=value options, while the full runner (run_recall_multiregime,
run_job) builds MRConfig from a fixed set of arguments. With the defaults every stream and its particle stream number
are bit for bit the earlier ones (checks, item 8).

**1. Fields.** None is in the configuration's text (repr), which seeds the particle heads' random streams
(theta_fuse_pf.stream_id). make_stream writes the options whose values change the stream into `Stream.sid_extra`
(e.g. "v41:partial_width=0.25", "v41:no_reuse=0.45;b0=3.5,11.5"; None for the defaults and the special values below),
which stream_id appends: a stream with options has a particle stream number of its own.

| field | default | meaning |
|---|---|---|
| partial_width = c | None (= 0.5) | design "H" only: a partial batch has its inputs on [s, s + c], s uniform on {0, 0.25, ..., 1 - c}; c one of 0.25, 0.5, 0.75, 1 |
| partial_share = p | None (= 0.5) | design "H" only: a batch is partial with probability p in [0, 1] (full when U < 1 - p, the U of design H); p = 1: every batch partial |
| no_reuse = d | None (off) | non-recurring, separated regimes: segment k opens regime k, whose mean curve is at distance > d >= 0 from that of every earlier regime; retrieval matches remain possible (item 5) |
| b0_lo, b0_hi | 5.0, 9.5 | start of the a2 path of a new regime, b0 ~ U[b0_lo, b0_hi], b1 = b0 + U[-1, 1] (sample_regimes, recurrence_plan, noreuse_plan) |

Design H draws per batch N from {6, 10, 20, 40}, U, and for U >= 1/2 a start s from {0, 0.25, 0.5} with width 0.5; the
inputs are stratified on [lo, hi] (x_i = lo + (hi - lo)(i + V_i) / N, shuffled). partial_width = 0.5 and
partial_share = 0.5 are therefore design H itself (the same draws and stream number). Refused (ValueError): a partial
option with a design other than "H" (also "h", which make_stream otherwise treats as H), a width other than 0.25,
0.5, 0.75, 1, a share outside [0, 1], recur together with no_reuse, a negative or non-finite no_reuse, a b0 range
that is not finite with b0_lo < b0_hi, and a b0 range other than 5, 9.5 together with drift != 0 (the drift reflects
a2 into [drift_lo, drift_hi] = [4.7, 9.8], which belongs to the base range; no rule moves these bounds with b0).

Common random numbers: at one share, the streams of the four widths have the same regimes, segments, theta*, batch
sizes, full / partial pattern, stratification draws and noise; only the interval of the partial batches differs
(c = 1 has one start and takes a bounded-integer draw in place of the start draw; the start draw of the default width
is repeated with probability 2^-32 per partial batch, which would end the coupling from there on). Streams of
different shares are coupled only up to the first batch that is full in one and partial in the other (a full batch
draws no start).

**2. Input coverage and the gate.** The gate (calib/pf.py `_x_gate_skip`, theta_fuse and theta_fuse_pf) leaves theta
unchanged for a batch whose inputs reach fewer than 4 of the quarters floor(4x) in {0, 1, 2, 3}. Every start lies on
the quarter grid, so a partial batch of width c reaches exactly 4c quarters (helper `quarters_reached`): for c <= 0.75
the gate skips every partial batch, as in design H; for c = 1 a partial batch is [0, 1] and nothing is skipped. With
the gate a width sweep reaches theta only through the full batches; the effect of coverage on theta needs the learner
without the gate (cell Hn). Measured (seeds 10-14, both phase modes): share of partial batches 0.49-0.52 at p = 1/2;
share of partial batches that miss a quarter 1.0 for c = 0.25, 0.5, 0.75 and none for c = 1; p = 1: every batch
partial.

**3. Partial-projection bias (evaluation only).** For a batch with input interval I = [lo, hi]:
theta*_I = argmin over the theta grid THG (3001 points on [0, 3]) of the mean over X_I = lo + (hi - lo) XG (401 points)
of (f_lam(x) - y_sim(x, theta))^2, and b_I = |theta*_I - theta*| with theta* the batch's full-interval projection
(batch field th). Helpers `theta_star_interval(phi, th, lam, lo, hi)` and `projection_bias(stream)` (arrays t, seg,
reg, N, lo, hi, theta_star, theta_star_I, b_I; the partial batches by default); no learner or head reads them. With
I = [0, 1] the arithmetic is that of theta_star (bit for bit at lam = 1). For 0 <= lam <= 1 theta* does not depend on
lam (other values of lam are accepted as before, without this property): with f_lam = (1 - lam) y_sim(theta*) +
lam eta, ||eta - y_sim(theta)|| <= ||f_lam - y_sim(theta)|| + (1 - lam) ||eta - y_sim(theta*)|| and
||eta - y_sim(theta)|| >= ||eta - y_sim(theta*)|| (theta* is the projection of eta) give ||f_lam - y_sim(theta)|| >=
lam ||eta - y_sim(theta*)|| = ||f_lam - y_sim(theta*)|| for every theta. The streams of different lam share regimes,
theta*, inputs and noise draws; only f and y change. lam = 0: b_I = 0.

b_I over the partial batches (design H, seeds 10-14 x phase modes reset and random, 5495 partial batches per row;
design S has none):

| c | lam | mean | median | p90 | p99 | max | share > 0.1 | share > 0.2 |
|---|---|---|---|---|---|---|---|---|
| any | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 0.25 | 0.25 | 0.176 | 0.059 | 0.556 | 1.460 | 1.486 | 0.34 | 0.26 |
| 0.25 | 0.5 | 0.469 | 0.152 | 1.464 | 1.861 | 1.993 | 0.57 | 0.39 |
| 0.25 | 1 | 0.754 | 0.399 | 1.882 | 2.290 | 2.370 | 0.72 | 0.63 |
| 0.5 (H) | 0.25 | 0.046 | 0.039 | 0.097 | 0.128 | 0.134 | 0.09 | 0 |
| 0.5 (H) | 0.5 | 0.096 | 0.075 | 0.216 | 0.264 | 0.277 | 0.40 | 0.14 |
| 0.5 (H) | 1 | 0.364 | 0.137 | 1.439 | 2.146 | 2.356 | 0.57 | 0.37 |
| 0.75 | 0.25 | 0.020 | 0.002 | 0.053 | 0.068 | 0.082 | 0 | 0 |
| 0.75 | 0.5 | 0.038 | 0.004 | 0.101 | 0.128 | 0.134 | 0.11 | 0 |
| 0.75 | 1 | 0.110 | 0.007 | 0.207 | 1.795 | 1.851 | 0.37 | 0.13 |

Values above 1 are other branches of sin(5 theta x) that fit a short interval.

**4. Regime separation (existing field min_sep).** K = 10: K - n_confusable = 8 base regimes at pairwise mean-curve
distance >= min_sep (rejection, at most SAMPLE_TRIES = 200000 draws; the error now names the number placed), then
n_confusable = 2 partners (a base regime's a2 path shifted by +-0.3). Feasibility over 40 seeds (0-29, 1000-1009):

| min_sep | seeds feasible | draws (median / max) |
|---|---|---|
| 0.25 (default) | 40 | 11 / 21 |
| 0.4 | 40 | 20 / 69 |
| 0.5 | 40 | 126 / 1132 |
| 0.55 | 37 (not 3, 22, 24) | 637 / 167122 |
| 0.6 | 23 (not 1, 2, 3, 5, 6, 10, 15, 16, 17, 21, 24, 27, 1001, 1002, 1004, 1006, 1007) | |
| 0.65 | 2 | |
| 0.7, 0.75, 1.0 | 0 (0.75 places 4-6 of 8, 1.0 places 3-5) | |

The largest value feasible on every seed is 0.5 (0.55 on the seeds 10-14). Realised on seeds 10-14 (design S, batch
size 6; min / mean / max over the five streams):

| min_sep | min pair | median pair | min pair without the confusable pairs | share with a neighbour within 0.45 | first visits with an earlier regime within 0.45 | theta* range | theta* sd |
|---|---|---|---|---|---|---|---|
| 0.25 | 0.13 / 0.19 / 0.25 | 0.86 / 0.94 / 1.03 | 0.20 / 0.27 / 0.32 | 0.7 / 0.86 / 0.9 | 0.56 / 0.58 / 0.67 | 1.35-2.36 | 0.25 |
| 0.4 | | 1.05 (mean) | | 0.78 (mean) | 0.49 (mean) | | |
| 0.5 | | 1.03 / 1.21 / 1.38 | 0.26 / 0.38 / 0.50 | 0.4 / 0.42 / 0.5 | 0.24 (mean) | 1.26-2.42 | 0.31 |
| 0.55 | | 1.21 (mean) | | 0.44 (mean) | | | 0.33 |

The confusable partners stay at distance 0.12-0.33 from their base regime at every min_sep (and a partner can be close
to other base regimes): the minimum pair does not grow with min_sep and at least 4 of the 10 regimes keep a neighbour
within eps = 0.45. A set without such neighbours uses the existing field n_confusable = 0 (10 base regimes):
min_sep = 0.46 is feasible on all 40 seeds (draws median 190, max 4008; 0.5 fails on 5 of 40, among them seed 13). On
seeds 10-14: min pair 0.461-0.474, median pair 1.08-1.31, no regime with another within 0.45, theta* 1.26-2.38, sd
0.30-0.36. The regimes still recur (80 segments over 10 regimes). All these distances are between regime mean curves;
the search compares batch windows, which can be much closer (item 5).

**5. Non-recurring, separated regimes (no_reuse = d).** `noreuse_plan` draws candidates from the base distribution
(a1 ~ U[1.5, 3], b0 ~ U[b0_lo, b0_hi], b1 = b0 + U[-1, 1]) on a random stream of its own (seed, 59), in blocks of
4096; the first candidate of a block whose mean curve is at distance > d from every earlier regime opens the next
segment (the rest of the block is discarded); at most 200000 candidates per regime, else RuntimeError naming the
number placed. As with recur, the other draws (segment lengths, phases, batches) are kept; the regimes are replaced
and the sequence is 0, 1, ..., n_segments - 1 (K = n_segments, no confusable partners, no transition structure,
pred_type "uniform"). Regimes placed at d = 0.45 (40 seeds): base range [5, 9.5]: 10-15 (median 13; 10 on seeds 10 and
25; seeds 10-14: 10, 14, 12, 13, 15), so n_segments = 10 is feasible on every seed; wide range [3.5, 11.5]: 18-22
(median 20; seeds 10-14: 18, 21, 19, 19, 20), n_segments up to 18. The streams are short (10 segments: 124-181
batches against about 1100 in the base design): compare per batch or per segment.

Separated regimes do not mean that the search finds no match. The separation is between the regimes' mean curves,
averaged over all 30 phases (Stream.regime_dist); the search compares aligned windows of batch curves at the phases a
segment visits (phase mode reset: every segment starts at phase 0 and visits 8-20 of the 30 phases), and these can be
much closer. Example (seed 10, design S, batch size 6, no_reuse = 0.45, 10 segments): the regimes of segments 2 and 0
are at distance 0.521, while the true curves of the first 4 batches of segment 2 are at window distance 0.059 from
segment 0 at its best entrance (0.063 from its start); 5 of the 9 segment starts have a true window within 0.45 (n = 1,
2 and 3). The realised match rate must therefore be measured. `window_match(stream, eps=0.45, m=6, ns=(1, 2, 3))`
(also in stream_facts, keys match_*) gives for every segment start tau the minimum over the earlier entrances a of the
noise-free aligned window distance over its first n batches,
D_n^2(a) = (1 / n) sum_{r < n} sum_g h_g (f_{tau+r}(g) - f_{a+r}(g))^2,
with the true curves f of the batches on the recall grid (J = 50 points, h_g = 1 / 50: the grid distance of the
method's heads, ":e0.45:tfp"; the driver's true-curve diagnostic Dtrue has the same arithmetic) and the entrances of
the search (the batches a of the earlier segments with a + m - 1 <= that segment's last batch, m = 6), and the share
of segment starts with D_n^2 <= eps^2 (a match at step n if the curves were known), also restricted to entrances of
other regimes and to first visits. The observed-input distance of the ":dobs" heads (partial batches) is not covered;
for a batch that reaches all four quarters (every batch of design S) it equals the grid value. With estimated curves
the search distance has an additional noise part.

Noise-free match shares, seeds 1000-1009 (design S, batch size 6; a share is over all segment starts after the first,
n = 1 / 2 / 3; "other" = an entrance of another regime within 0.45, "first" = first visits only):

| stream | regimes placed per seed: 1000-1009 min / median / max (10-14: min-max) | n_segments | segment starts | share, phase mode reset (n = 1 / 2 / 3) | share, phase mode random (n = 1 / 2 / 3) | median minimum distance, n = 1 (reset / random) |
|---|---|---|---|---|---|---|
| base design (K = 10, recurring) | | 80 | 790 | 0.96 / 0.96 / 0.96; other 0.86 / 0.86 / 0.87; first 0.64 / 0.64 / 0.64 | 0.96 / 0.96 / 0.96; other 0.87 / 0.86 / 0.86; first 0.64 / 0.61 / 0.61 | 0 / 0 |
| n_confusable = 0, min_sep = 0.46 | | 80 | 790 | 0.94 / 0.94 / 0.94; other 0.75 / 0.76 / 0.75; first 0.47 / 0.47 / 0.46 | 0.93 / 0.93 / 0.93; other 0.72 / 0.72 / 0.70; first 0.36 / 0.38 / 0.34 | 0 / 0 |
| no_reuse = 0.45 | 12 / 13 / 15 (10-15) | 12 | 110 | 0.61 / 0.60 / 0.60 | 0.45 / 0.45 / 0.46 | 0.42 / 0.46 |
| no_reuse = 0.6 | 7 / 7.5 / 9 (6-9) | 7 | 60 | 0.23 / 0.22 / 0.22 | 0.05 / 0.03 / 0.03 | 0.57 / 0.67 |
| no_reuse = 0.8 | 4 / 5 / 6 (5-6) | 4 | 30 | 0.07 / 0.07 / 0.03 | 0 / 0 / 0 | 1.00 / 0.94 |
| no_reuse = 1.0 | 3 / 4 / 4 (3-5) | 3 | 20 | 0 / 0 / 0 | 0 / 0 / 0 | 1.12 / 1.17 |
| no_reuse = 0.45, b0 in [3.5, 11.5] | 18 / 19 / 22 (18-21) | 18 | 170 | 0.52 / 0.52 / 0.51 | 0.44 / 0.43 / 0.42 | 0.44 / 0.47 |
| no_reuse = 0.6, b0 in [3.5, 11.5] | 10 / 12 / 13 (11-12) | 10 | 90 | 0.07 / 0.07 / 0.07 | 0.04 / 0.04 / 0.03 | 0.67 / 0.70 |
| no_reuse = 0.8, b0 in [3.5, 11.5] | 6 / 7.5 / 8 (6-8) | 6 | 50 | 0.04 / 0.04 / 0.04 | 0 / 0 / 0 | 0.93 / 1.01 |
| no_reuse = 1.0, b0 in [3.5, 11.5] | 5 / 5 / 6 (5-6) | 5 | 40 | 0 / 0 / 0 | 0 / 0 / 0 | 1.15 / 1.15 |

n_segments = the smallest number placed on seeds 1000-1009; with no_reuse every segment start is a first visit and
every entrance belongs to another regime, so the three shares coincide. In the base design the median minimum distance
is 0: a revisit usually finds the same regime at the same phase. Stricter settings: no_reuse = 0.6 with b0 in
[3.5, 11.5] keeps 10 segments on every seed above (11-12 on seeds 10-14) and lowers the noise-free match share to
0.07 (reset) / 0.03-0.04 (random), against 0.60 / 0.45 at 0.45 with the base range; 0.8 (6 segments) and 1.0 (5
segments) remove almost every match. With estimated curves the search distances carry an additional noise part, so
the rate in a run can differ in either direction; the retrieval rows of a run report it.

theta* over the batches (seeds 10-14, design S, batch size 6, pooled; min / q05 / median / q95 / max, sd):

| stream | theta* | sd | min pair | batches |
|---|---|---|---|---|
| base design (80 segments, recurring) | 1.346 / 1.418 / 1.831 / 2.244 / 2.356 | 0.257 | 0.13-0.25 | 1031-1134 |
| base design, b0 in [3.5, 11.5] | 1.160 / 1.224 / 1.864 / 2.505 / 2.708 | 0.414 | | (share within 0.45: 0.62) |
| no_reuse = 0.45, 10 segments | 1.276 / 1.372 / 1.897 / 2.327 / 2.371 | 0.310 | 0.453-0.465 | 128-181 |
| no_reuse = 0.45, 10 segments, b0 in [3.5, 11.5] | 1.137 / 1.181 / 1.905 / 2.675 / 2.753 | 0.486 | 0.461-0.503 | 124-150 |
| no_reuse = 0.45, 18 segments, b0 in [3.5, 11.5] | 1.088 / 1.138 / 1.913 / 2.702 / 2.789 | 0.513 | | 228-259 |

Choice of the wide range (theta* of a constant a2, a1 = 1.5, 1.875, ..., 3): for a2 in [2.5, 12.5] theta* rises
monotonically with a2 for every a1 and depends little on a1 (spread over a1 at most 0.035, at a2 = 2.5): about 1.0
at 2.5, 1.4 at 5, 2.0 at 8, 2.4 at 10, 2.8 at 12. Outside this interval theta* depends on a1: at a2 = 13-13.5 it sits
at the boundary 3 for every a1; at a2 = 14 it is 0.064 for a1 = 1.5 but 3.0 for a1 = 1.875 to 3 (the wrap to about 0
comes later for larger a1; at 14.5 it is 0.05-0.11 for every a1); at a2 = 2 it is 0.017 for a1 = 1.5 but 0.81-0.82
for a1 >= 1.875. b0 in [3.5, 11.5] keeps the a2 path in [2.5, 12.5] (the confusable partners of the base design can
leave it by 0.3).

**6. Stream facts (evaluation only).** `stream_facts(stream, eps=0.45, m=6, ns=(1, 2, 3))`: number of regimes,
segments, batches and visited regimes, revisit share; pairwise mean-curve distances (min, median, min without the
confusable pairs, the confusable pairs), share of regimes whose nearest other regime is within eps (among all
regimes; among the visited regimes, the neighbours also restricted to visited regimes), first visits with the
distance to the nearest earlier regime (min, median, share <= eps); window_match per segment start (match_dmin_n<n>)
and its shares (match_share_n<n>, match_share_other_n<n>, match_share_first_n<n>); theta* min / q05 / median / q95 /
max / sd / range; share of partial batches, their widths, share of batches (and of partial batches) that miss a
quarter; draws of the regime samplers (Stream.info, filled by make_stream: "sample_regimes" and "noreuse_plan" tries).

**7. Planned conditions as MRConfig keywords** (key=value options of the screening tool; the gate is a learner
setting: H+gate and Hn read the same streams):

| condition | keywords |
|---|---|
| base S6 / H | design=S batch_size=6 / design=H |
| discrepancy strength | add lam=0.0, lam=0.25, lam=0.5 or lam=1.0 (= base) |
| input coverage | design=H partial_width=0.25, 0.5 (= H), 0.75 or 1.0 |
| every batch partial | design=H partial_share=1.0 partial_width=0.25, 0.5 or 0.75 |
| separation | add min_sep=0.25 (= base), 0.4 or 0.5; without confusable pairs: n_confusable=0 min_sep=0.46 |
| non-recurring, separated regimes | add no_reuse=0.45 n_segments=10 (noise-free match share 0.45-0.61, item 5) |
| the same, wide theta* | add no_reuse=0.45 n_segments=10 b0_lo=3.5 b0_hi=11.5 (n_segments up to 18) |
| the same, stricter | add no_reuse=0.6 n_segments=10 b0_lo=3.5 b0_hi=11.5 (match share 0.03-0.07; 0.8: n_segments=6) |
| wide theta*, base design | add b0_lo=3.5 b0_hi=11.5 (not with drift) |

**8. Checks** (`python -m calib.recall.test_recall_v41g`, 2-6 minutes on one core): (1) hashes of the generated
streams (regimes, transition structure, segments, every batch's inputs, outputs, truth and fields, distance matrix,
truth on the grid) and particle stream numbers of twelve earlier configurations (designs S, S with batch size 6, H,
both phase modes, recur, lam, drift, min_sep, K = 6), pinned with the code before the options (numpy 2.4.6); (2) the
special values (partial_width = 0.5, partial_share = 0.5, lam = 1, min_sep = 0.25, b0 range 5 / 9.5 given explicitly)
reproduce those streams and numbers; (3) widths, starts, inputs inside the interval, quarters reached, partial share,
common random numbers across the widths, p = 1 and p = 0, refused values; (4) no_reuse: all pairs > 0.45, no revisit,
10 segments on seeds 10-14 for both ranges, wider theta* with the wide range, RuntimeError at 11 segments on seed 10;
min_sep = 0.5 feasible on seeds 10-14, 0.75 refused; (5) lam in 0, 0.25, 0.5, 1 with designs S and H: the same
regimes, theta*, inputs and noise, f by the formula; theta*_I = theta* on [0, 1]; b_I = 0 at lam = 0 and its mean
grows with lam; (6) stream_facts on known streams; (7) window_match against a brute-force evaluation on every segment
start of a no_reuse stream, the example above, the other-regime minimum never below the minimum; (8) the refused
values of item 1 (partial_width = 1e-14 and 0.25 + 1e-13, design "h", negative and non-finite no_reuse, infinite
b0_hi, another b0 range with drift; the default range with drift reproduces the pinned drift stream); (9) the
visited-neighbour share on a stream that visits part of its regimes, where it differs from the earlier definition
(neighbours among all regimes). The streams of the documented settings (item 7; 27 settings x seeds 10, 13, 1000)
were hashed before and after the review fixes: identical.
### v4.1 fast screen (2026-12-12): theta-only screen of retrieval priors

New files only: the tool `calib/recall/quick_theta_screen.py` and its checks `calib/recall/test_quick_theta_screen.py`
(no existing file, profile or output changes). Purpose: exploratory questions about the theta prior of the particle
fused head go through this screen first (1 seed, then 2-3 seeds, seconds per stream); a full run only once a trend is
clear. It keeps the logic of the first screening script (known boundaries, hard recall, particle fuser only, no
discrepancy, no forecasts, common filtering draws across priors per query, history only from closed segments) and
generalises its sources, evaluation steps, stream options and reports.

**1. What runs.** Per stream (seed x phase; a MultiRegime stream with the MRConfig of the options) only the particle
theta fuser of the particle fused head (`theta_fuse_pf.ParticleThetaFuser`; q, h, w_flat and the search settings eps,
beta, m of the tuned file, default figs/recall/s02/v4o/tuned_v4o.json, entry e0.45: eps = 0.45, beta = 1, m = 6), on
KNOWN segment boundaries (the true ones, i.e. the oracle tau source). No local learner, no discrepancy, no forecast, no
M1 mixture.
- History: at the end of every segment the fuser's filter and FFBSm smoother over it (`close_segment`). Candidate
  entrances of a later query: the batches a of closed segments with a + m - 1 <= segment end (the search-phase
  entrances of `driver.Tracker`). The current segment never enters its own history; the last segment of the stream is
  not closed.
- Query at batch t = tau + n - 1 of a segment, n = 1..horizon (default 3, at most m): the response rule of the method on
  the mean curves (`driver.pair_e` on the J-grid, window W0: D^2(a) = (1/n) sum_{r<n} e(tau + r, a + r);
  Q_t = {D^2 <= eps^2}; softmax of -beta n D^2 on Q_t, the top 32 with q >= 1e-4: `driver.select_q`). Then for every
  source S with entrance set A_S and weights w_S the prior
      pi_S = (1 - w_flat) sum_{a in A_S} w_a s_a + w_flat U[0, 3]       (s_a = smoothed law of batch a; flat sources: U alone)
  filtered over the batches tau..t (`prior_sample` + `filter_from`); estimate = E[theta | B_tau..B_t] (the weights
  before resampling), error = |estimate - theta*_t|. This is the estimator behind the theta_err of a full run's row of
  batch t + 1 (whose theta_filt is the posterior after batch t); revisits with n = 1..3 are the rows of "rev3". An
  empty selection (no candidate of another regime for random-k-x / random-1-x, an independent stream without
  entrances) is U[0, 3] alone (prior_sample's flat_only path: the same particles as the mixture whose only component is
  the flat part when w_flat > 0, and defined for w_flat = 0 too).
- Trigger: a "grid" source fires when the grid rule's Q_t is not empty (the method's search), an "obs" source when the
  observed-input rule's Q_t is not empty, "always" at every query (every query has candidates). A source that does
  not fire keeps the local estimate = the flat prior U[0, 3] filtered over tau..t: the local learner of the screen IS
  the flat source, so "local" is not listed separately.
- Common random numbers: at a query every source draws its particles and its filter moves from one generator,
  default_rng([seed, stream number, t, 712]), so two sources differ only through their sets and weights. Every random
  selection has a generator of its own, default_rng([seed, stream number, t, tag]) with tag 711 random-k, 713
  random-1, 714 random-k-x, 715 random-1-x, 716 ind-random-k. The stream number is `theta_fuse_pf.stream_id` of a full
  run's oracle job (local learner PS-Oracle-BRPC-F, with "-Gate" when the gate is on) and the fuser's seed is that job's
  fuser seed (tf_pseed 0): with --particles 1024 the smoothed history is exactly that job's.
- Not bit-exact with a full run: the screen draws the prior and the filter of every query afresh from the per-query
  generator above, whereas a head of a full run carries persistent generators through the whole stream (one for its
  prior and filter draws, one for its random selections). Same history, same estimator, other draws: a screen and a
  full run agree statistically (in the mean over queries and seeds), never query by query.

**2. Sources** (oracle = the selection reads the true regime labels or the true theta: a diagnostic, never a method;
flagged in every table):

| source | trigger | entrance set and weights |
|---|---|---|
| distance | grid | the grid rule's retained entrances and weights (the method) |
| top1 | grid | its response-nearest entrance alone, weight 1 |
| random-k | grid | k_t entrances (k_t = the grid rule's count) uniformly without replacement, equal weights |
| random-1 | grid | one entrance uniformly (a draw of its own) |
| random-k-x (oracle) | grid | k_t uniformly among the candidates whose regime differs from the current true regime (fewer if fewer exist; U[0, 3] alone if none) |
| random-1-x (oracle) | grid | one such |
| all | grid | every candidate entrance, equal weights (all history) |
| all-always | always | the same at every query: no distance, no trigger |
| oracle-k (oracle) | grid | the k_t candidates nearest in d_theta, the grid rule's weights in that order (the nearest gets the largest) |
| oracle-1 (oracle) | grid | the d_theta-nearest candidate, weight 1 |
| ind-all | grid | every entrance of an independent stream (seed + 100000, same configuration, its own fuser and stream number, every segment closed: its full history), equal weights |
| ind-random-k | grid | k_t of those uniformly, equal weights |
| flat | grid | U[0, 3] (= local) |
| flat-informed | grid | U[lo, hi], lo / hi = the smallest / largest smoothed theta mean over every batch of the closed segments so far |
| obs | obs | the observed-input rule of v4 (HeadSpec.dist = "obs" through `driver.pair_e`: the mean curves evaluated at the batch's own inputs where it misses a quarter of [0, 1]): its own trigger, count and weights |
| obs-rank | grid | ranking by the observed-input distance; trigger, count k_t and weights of the grid rule (weights in obs-rank order) |
| grid-rank | obs | ranking by the grid distance; trigger, count and weights of the observed-input rule |
| random-1-of-k | grid | only when listed in --priors: the random-1 of the first screening script, a uniform member of the random-k set drawn after it from the random-k generator (same law as random-1, other draws) |

d_theta(a)^2 = (1/n) sum_{r<n} (theta*_{tau+r} - theta*_{a+r})^2 (for the independent stream with its own theta*). The
observed-input distance differs from the grid distance only at current batches whose inputs miss a quarter of [0, 1].
When every batch of every stream of a run reaches all four quarters (with the stratified inputs of multiregime: design
S with batch_size 4 or >= 6), the obs sources equal distance and are left out unless listed; otherwise (design H;
design S with batch_size 5 or <= 3) they are computed. The line "obs sources" of a run says which, with the number of
batches that miss a quarter. The independent stream's sources never read the current stream's truth (it enters only
their d_theta, an evaluation column).

**3. Reports.** Per visit type: revisits, and first visits (segments of a regime not seen before; queries with at least
one candidate, so not the stream's first segment). Per source: match rate, mean k, matched MAE (queries where the
source fires), the same split by "no theta update yet" (every batch tau..t gated: no input reached all four quarters)
/ "at least one update", d_theta of the set (weighted with its weights), weight on the current true regime and the
share of sets holding it, and the paired differences

    distance - P = mean over all queries of (error of distance - error of P),     all - P likewise against all

(a source that does not fire counts with the local estimate, so two sources with the same trigger differ by 0 there;
negative = the reference has the smaller error). --by_n adds matched MAE and distance - P by n; flat-informed also
reports the mean range width and the share of queries with theta* inside the range. Seeds: the queries of a seed's
streams (phases) are pooled; with >= 2 seeds the table holds the means over seeds, with >= 3 also the paired 95% t
interval over seeds of every difference (with --by_n also of distance - P at every n), mean +- t_{0.975, S-1} sd /
sqrt(S). Seeds and phases must be distinct: a repeated seed is the same stream again and would narrow the interval
without new evidence, so it is refused. --json writes the configuration, settings, every stream's and seed's tables
and the aggregate (--steps: every query too), before any table is printed; --per_seed prints every seed's tables.

--grid KEY=V1,V2,... sweeps one option (an MRConfig field, or particles, gate, horizon, phase; phase_mode is taken as
phase) and prints a series table of distance - P per value (--grid_cols chooses the sources). The values are split at
the commas outside brackets and quotes (--grid batch_sizes_H=[6,10],[20,40] gives two values); every value is checked
and every stream built before the first run (an invalid value, e.g. gate=typo, stops before anything runs); the JSON
is written before the tables; the series table has a column for every source of any run, blank where a run has none
(the obs sources of a run with full coverage; every column of a run without revisits, e.g. recur = 0).

**4. Stream options.** --design, --batch_size, --gate auto|on|off (auto: on for design H, off for design S), --lam,
--recur, --min_sep, --K, --n_segments, --phase (default: reset random), and --cfg KEY=VALUE ... for any other MRConfig
field: the names are read from MRConfig itself at run time (a field added later is accepted, an unknown one refused),
values parsed as JSON (lists become tuples where the default is a tuple). --particles (default 256), --horizon,
--priors (a subset; distance, all and flat are always computed), --tuned, --alt. Deterministic for a given seed and
configuration.

Commands (repository root, the project's interpreter):

    python -m calib.recall.quick_theta_screen --seeds 10 11 --particles 1024            # design H with the gate
    python -m calib.recall.quick_theta_screen --design S --batch_size 6 --seeds 10 11 12
    python -m calib.recall.quick_theta_screen --grid lam=0,0.25,0.5,1 --seeds 10 11 12 --json lam.json
    python -m calib.recall.test_quick_theta_screen                                       # checks, about 1 min

**5. Checks.** test_quick_theta_screen: --cfg parsing and types (a field added to MRConfig later is accepted, an
unknown one refused); on a short real stream (design H with the gate, every source): deterministic, history from closed
segments only (candidate count), every trigger and count, the excluding random sources never hold an entrance of the
current true regime, the common random numbers (flat = local, all = all-always where the grid rule matches, top1 =
distance where k_t = 1, oracle-1 and oracle-k have the smallest weighted d_theta), the informed range in [0, 3];
truth isolation (another true theta and other regime labels change only the oracle sources' estimates; leaving out
the independent-stream and random sources changes no other source's estimate); coverage (design S batch 6: obs
sources left out by default and equal to distance when listed; batch 5: computed by default, different from distance
somewhere); empty selections (every candidate of the current regime: the excluding sources give U[0, 3] alone, equal
to the local estimate, with w_flat = 0 and 0.02); repeated seeds and phases refused; --grid (top-level comma split,
gate=on,typo refused before any run, phase_mode = phase, the columns of every run with blank cells for design H,S
and recur 0,0.5, the JSON written before any table); the summaries on synthetic queries, the t interval (also by n,
and printed with --by_n), the command line (JSON before the tables, determinism, an unknown --cfg field). Each of
the fixes for the --grid columns, the JSON order, phase_mode, repeated seeds, the comma split, the gate values, empty
selections and the by-n intervals was reverted once in a copy of the tool: the matching check fails.
Reproduction of the first screening script (design H with the gate, seeds 10 and 11, both phases, 1024 particles):
matched MAE and paired differences of distance, random-k and flat equal it to every printed digit on all four streams
(distance 0.0253 / 0.0309 / 0.0331 / 0.0310, random-k 0.0898 / 0.0647 / 0.0845 / 0.0871, flat 0.1349 / 0.0976 /
0.1922 / 0.1362 for seed 10 reset, seed 10 random, seed 11 reset, seed 11 random), and so does random-1-of-k (its
random-1: 0.1409 / 0.1167 / 0.1184 / 0.1246); random-1 itself is the same law with other draws (0.1319 / 0.1391 /
0.1412 / 0.1358). The gate split of the screen counts every query of the split (a no-match query, difference 0,
included); the first script counted the matched queries only.

Time per stream (one thread, every source, idle machine, building the stream included): about 6.5 s with 256
particles (design H with the gate; design S, batch 6), 32 s with 1024 particles (13-17 s with the sources of the
first script only), plus about 5 s of imports per command. The streams of a run are built first (1-3 s each; with
--grid those of every run), so the time a stream's line reports is the screen alone. On a busy machine all of this
takes 2-4 times longer.

**Limits (what the screen cannot show).** No change detection: known boundaries only (no wCUSUM or BOCPD tau source,
no spurious or late restart, no detection delay). No discrepancy, no forecast, no M1 mixture: the theta of a hard head
only, so rmse_f, ls_joint and coverage are out of reach, and so is everything a borrowed discrepancy changes. Hard
decisions only. First visits only at queries with candidates. Not bit-exact with a full run (other draws, see 1).
Small --particles (the default 256) under-samples the uniform-jump part of the transition (h = 0.02: about 5 of 256
particles per batch), which matters most where a few partial batches leave theta poorly identified (the
mixed-coverage cell without the gate); confirm a trend with --particles 1024 before a full run.
### v4.1a (2026-12-12): controls that replace more than the theta prior's source (no head reads the truth)

Version naming (docs/notes/recall_versions.md): v4.1a = the v4o code plus the options below. The v4o controls ":rnd"
and ":hall" (v4o item 4) replace the entrances of the theta prior only; their discrepancy is still borrowed from the
response retrieval's retained set. v4.1a adds controls that replace the discrepancy's source too, a control that reads
no response distance at all, and a theta prior from the response top 1. They are controls, not candidate methods. No
v4.1a head reads the truth (HeadSpec.oracle = False, validate_v4o); the truth enters only the evaluation columns of
PassConfig.oracle_diag (v4o item 7). Every new behaviour is opt-in: all earlier heads, profiles and outputs are
unchanged (item 8). Results go to `figs/recall/s02/v4.1/a/<cell>` (profiles `p41a<cell>`, job field version =
"v4.1a"); tuned file `figs/recall/s02/v4.1/tuned_v41a.json` = tuned_v4o.json, no new tuned value.

**1. Notation.** At the search step of batch t (n = t - tau + 1 <= m = 6, v4o item 1): C_t = the candidate entrances
(N_t = |C_t|), Q_t = {a : D_n^2(a) <= eps^2} (response distance over the aligned window), K_t = the retained set (the
top k_t = min(|Q_t|, 32) of Q_t by q = softmax(-beta |R| D_n^2), in select_q's order) with weights q, D_min = the
smallest D_n over Q_t. A particle fused head built from a theta set A with weights w and a discrepancy set B with
weights v: theta prior (1 - w_flat) sum_{a in A} w_a s_a + w_flat U[0, 3] (s_a the smoothed law of entrance batch a),
filtered over tau..t; the discrepancy borrowed from the checkpoints archive[b + n - 1], b in B, with entrance labels by
systematic allocation in proportion to v (`RecalledLearner._delta_only`). Reference ":e0.45:tfp": A = B = K_t, w = v =
q, recall iff k_t >= 1. v4o ":rnd": A = R_t (k_t candidates drawn uniformly without replacement from C_t, weights 1 /
k_t, generator sel_rng), B = K_t with q. v4o ":hall": A = C_t with 1 / N_t, B = K_t with q.

**2. Options** (HeadSpec; `validate_v4o` refuses every other combination; the v4o conditions still apply: particle
fused head, th_fuse "hist", tf_fc "pred", grid distance, softmax weights, R1, M0 or M1):
- `ret_theta = "top1"` (new value): A = {first entrance of K_t} (largest q, i.e. the smallest D_n^2: the response
  nearest), weight 1 (`oracle.select_resp_top1`); needs ret_delta = "resp";
- `ret_delta = "same"` (new value): B = A with v = w (the discrepancy from the theta-prior set); needs ret_theta
  "random" or "all";
- `ret_on = "match" | "cand"` (default "match"): "cand" builds at every search step with N_t >= 1, also where k_t = 0;
  needs ret_theta "all", ret_delta "same" and pi_start "half": the response distance enters no decision (trigger, sets,
  weights, M1 start weight) nor the order of its sets, which is the entrance index ascending (`oracle.canonical_rank`;
  the order fixes which subset is drawn and how the fuser allocates its particles, item 3; the other heads keep the
  response order). The response rule is still evaluated at those steps for the retrieval row's evaluation
  columns (Qsize, n_sel, qmax, auc and the others describe the response rule at that step; no decision reads them);
  the head's raw columns Qsize / qmax and its segment label describe its own pool C_t;
- `dl_cap` (an int >= 0, default 0, its type checked first: 0.5, 0.0 or True are refused; with ret_theta "all" and
  ret_delta "same"): N_t > dl_cap: B = a uniform random subset
  of dl_cap candidates (without replacement), v = 1 / dl_cap (`oracle.select_subset`, generator `Head.sub_rng =
  default_rng([seed * 1000 + 17 + i, SUB_TAG = 0x535542, stream_id])`, i = the head's random position, used for
  nothing else); N_t <= dl_cap: B = C_t with 1 / N_t; the theta prior keeps all of C_t.
Share key (`retrieval_key`) and `src_default` include ret_on and dl_cap when they are not the defaults; the job
signature leaves them out at their defaults (`_LATER_HEAD_FIELDS`), so finished folders of earlier profiles stay
finished. The meta file of a job lists every head's HeadSpec fields, so fresh runs of the earlier profiles now write
ret_on = "match" and dl_cap = 0 there (their signatures and resume are unchanged).

**3. Heads** (random positions 60/61 = the reference's, hallA 64/65; each with ":M1"; trigger, k_t, M1 start weight of
rnd2, hall2 and top1th are the reference's: recall iff k_t >= 1, pi_start "dist" = clip(1 - D_min / eps, 0.05, 0.95)):
- ":e0.45:tfp:rnd2": A = B = R_t, w = v = 1 / k_t (ret_theta "random", ret_delta "same"). sel_rng has the seed of
  ":rnd" and the same calls (one draw of k_t of N_t per matched step), so R_t is ":rnd"'s set at every step;
- ":e0.45:tfp:hall2": A = C_t with 1 / N_t; B = C_t with 1 / N_t, or 32 random candidates with 1 / 32 when N_t > 32
  (ret_theta "all", ret_delta "same", dl_cap 32 = P41A_DL_CAP = HeadSpec.max_ent, item 5). Its sets are in the response
  order, as ":hall"'s theta set: the subset is drawn from the candidates in that order and the fuser allocates its
  particles to the entrances in that order (systematic), so every candidate has the same chance to be drawn (marginally
  uniform) and the prior is the same mixture, but the realised subset and allocation depend on the response distances,
  a Monte Carlo dependence (kept: hall2's numbers do not change and its hard theta stays ":hall"'s; hallA has none);
- ":e0.45:tfp:hallA" ("always, no distance"): as hall2 at every search step with N_t >= 1 (ret_on "cand"), its sets in
  the order of the entrance index (item 2); M1 start weight 1/2 (as ":tfploc:M1"); random positions of its own, 64/65
  (item 4). Unlike the improved local ":tfploc" (flat prior, fresh discrepancy, no history) it uses history at every
  search step, with no distance;
- ":e0.45:tfp:top1th": A = {a_1}, the response-nearest retained entrance, weight 1; B = K_t with q.
Pairs and what they isolate: rnd2 - ref (theta prior and discrepancy from k_t random candidates against the response
set), rnd2 - rnd (the discrepancy source alone, random set against response set, the same random theta prior),
hall2 - ref, hall2 - hall (discrepancy from all history, capped, against the response set; the same all-history theta
prior), hallA - hall2 (recall at every search step against the response trigger, both all-history), hallA - ref (an
unconditional historical prior against the method), top1th - ref (theta prior from one entrance against the
retained set), ref - loc (the method against the improved local), each also against ":tfpflat" and with ":M1".

**4. Common random numbers.** Draw counts of a particle fused leader do not depend on its sets (v4o item 6): pf_rng
1 + (n - 1)(1 + 3 M) + 1 per build (prior, filter over tau + 1..t, resampling) and 3 M for the forecast move after the
learner step of that batch (`forecast_move`), so 1 + (n - 1)(1 + 3 M) + 1 + 3 M at a search step with a build; torch
1 + randperm(P) per build for the discrepancy labels; after the search phase 1 + 3 M per batch; the selections draw
from sel_rng / sub_rng only. rnd2, hall2 and top1th build exactly where the reference builds, so their generators stay
in step with the reference's in every row (test: their generators end the pass in the reference's state). The theta of
a hard particle head never reads its discrepancy (v4o item 6), hence:
- hard rnd2 has the theta of hard ":rnd", hard hall2 that of hard ":hall", hard top1th that of a v4 qw = "top1" head
  (theta_filt, theta_hat, th_lo90, th_hi90 equal in every row: test; summarize_v41a checks.md on the runs): rnd2 -
  rnd and hall2 - hall are exactly 0 in theta_err and th_cov90 and show the discrepancy source in rmse_f, ls_joint,
  cov90; not for M1 heads (the mixture weight follows the forecasts);
- hallA builds also at the steps with N_t >= 1 and k_t = 0 (the pf_rng and torch draws of a build more than the
  reference at each): on the reference's positions its later draws would be the reference's streams shifted (the same
  numbers used at other steps; neither common nor independent). So hallA and hallA:M1 draw on random positions of their
  own, 64/65 (r0 + P41A_HALLA_RI; no other head of a p41a job uses them): hallA - ref and hallA - hall2 pair heads with
  independent random numbers (independent Monte Carlo noise in the differences, no bias).

**5. Deviation: the discrepancy cap.** Requested: hall2 / hallA borrow the discrepancy from all candidates, capped at
the method's top-k cap (32) by a uniform random subset if that is computationally heavy. The recalled learner's
discrepancy is a mixture over its donors, and its cost grows with their number. Measured on one stream (design H with
the gate, seed 10, phase random, tau source oracle, 1134 batches; 474 search steps with candidates, N_t mean 367, max
723), head_step + head_forecast seconds: reference 30.4, ":hall" 30.3, hall2 with the cap 48.3, hall2 without the cap
352.2 (12 times the reference; the whole job with these five heads took 492 s); in the v4o runs N_t averages 167-367
per stream (max up to 723). So hall2 and hallA use dl_cap = 32: at most steps "all history" is, for the discrepancy, 32
history candidates drawn uniformly at random (equal weights), while the theta prior keeps every candidate. hall2
differs from rnd2 then by its theta prior (all candidates against k_t random ones) and its discrepancy count (32
against k_t).

**6. Columns.** Retrieval rows (oracle_diag; evaluation only): the v4o set columns for every v4.1a head at its steps
with sets (k_t >= 1; hallA every step with candidates): o_th_n / o_dl_n (entrance counts), o_th_same / o_dl_same
(1 = the response rule's entrances and weights), o_th_corr_w / o_dl_corr_w, o_th_dq (d_theta of the theta set),
o_th_ddl (d_delta of the theta set), o_dl_dq (d_delta of the discrepancy set) and, new and for v4.1a heads only (the v4o
heads keep their columns), o_dl_dth = the weighted true-theta distance of the discrepancy set; nan without the truth.
Raw o_same / o_gov_t as v4o item 7 (o_same = 1: both sets are the response rule's, e.g. top1th at a step with k_t = 1).

**7. Runner and tables.** Profiles p41aS6, p41aS, p41aH, p41aHn: the cells and jobs of p4oS6, p4oS, p4oH, p4oHn (seeds
default 10-14 x phase reset, random x tau source oracle, wcusum, bocpd; intervals, theta_ci, seg_diag, oracle_diag),
version "v4.1a", default `--tuned figs/recall/s02/v4.1/tuned_v41a.json`, default `--out_dir
figs/recall/s02/v4.1/a/<cell>`. Heads (`heads_v41a`): ":off"; ":e0.45:tfp[:M1]" (60/61, the reference),
":e0.45:tfpflat[:M1]" (62/63), ":e0.45:tfp:rnd[:M1]", ":e0.45:tfp:hall[:M1]" (60/61) with the specs of the p4o job;
":tfploc[:M1]" (84/85) with the spec of the p4 job; ":e0.45:tfp:rnd2", ":hall2", ":top1th" (60/61) and ":hallA"
(64/65), each with ":M1":
19 heads, 8 of them searching (and ":tfploc", which builds at every segment start). `calib/recall/summarize_v41a.py`
(one folder per cell; summarize_v4o.one_stream per stream; heads labelled from their HeadSpec fields: PS, off, ref,
flat, rnd, hall, loc, rnd2, hall2, hallA, top1th, with ":M1"): levels and paired differences of theta_err, th_cov90,
rmse_f, ls_joint, cov90 on all | rev | rev3 | first; pairs X - ref and X - flat for X in rnd2, hall2, hallA, top1th;
rnd2 - rnd, hall2 - hall, hallA - hall2; ref - loc; rnd - ref, hall - ref (context); hard and ":M1". Rows of A and B of
the same stream and batch; per stream the mean, per seed the mean over its streams, then the mean and 95% t interval
over the seeds (>= 2 seeds); with one seed the mean alone, marked "1 seed, no interval". Every table pooled over the tau
sources ("all") and per tau source (oracle, wcusum, bocpd); pooled over cells: per seed the mean over the cells.
answers.md: the decisive pairs on theta_err (all, rev3) and rmse_f (all), cells and tau sources pooled, call by the
interval ("A better" / "B better" / "too wide" / "identical" / "1 seed, no interval"). checks.md: the v4o checks for
":rnd" / ":hall" plus, per v4.1a head: o_same on exactly the recall rows, k_t = ref's k_t at every search step, recall
(tf_err written) exactly at its trigger steps, entrance counts (rnd2 k_t and k_t; hall2 / hallA N_t and min(N_t, cap);
top1th 1 and k_t), rnd2's theta set = rnd's (o_th_dq, o_th_ddl, o_th_corr_w), hard rnd2 theta = rnd theta and hard hall2
theta = hall theta (the four theta columns compared themselves; 0 expected). Strict as summarize_v4o (every job
finished, version v4.1a with oracle_diag, the same heads in every job, one dl_cap per head), and before any table: the
raw rows of every job cover every head of its meta file and the local learner at every batch t = 1..T-1, once; with
several cells, at least one seed is common to every cell (the pooled lines are per-seed means over the cells); no hallA
is on the reference's random positions (written before the fix, item 8b). Any gap stops it unless --allow_incomplete,
which lists the gaps under NOTES, leaves a stream with incomplete raw rows out of every table, writes "no common seeds"
on the pooled lines without a common seed (answers.md included) and leaves a hallA written before the fix out of its
job. The header lists the seeds per cell and those of the pooled lines; Markdown cells escape "|"; v41a_tables.csv,
v41a_streams.csv.gz, answers.csv, checks.csv, runtime.md.

**8. Checks (2026-12-12, CPU, thread variables exported).** The base heads of a p41a job equal the same heads of the p4o
job on the same stream, and ":tfploc[:M1]" those of the p4 job: every column of the p4o / p4 run's raw, retr, labels and
pfdiag rows of the local learner and of each of these heads (a column that only the other run's files have, e.g.
wend_clip of ":wend", must be empty in these rows; the new column o_dl_dth is empty for them), over 400 batches of p41aH
/ p4oH / p4H (seed 10, phase random, tau source oracle) and of p41aS6 / p4oS6 / p4S6 (seed 10, phase reset, tau source
bocpd): identical (23 (file, head) blocks against p4o and 6 against p4 per stream). On the same streams the hard rnd2
theta equals the hard ":rnd" theta and the hard hall2 theta the hard ":hall" theta in every row (four theta columns);
rnd2, hall2 and top1th have recall on as many rows as the reference (298 in H, 341 in S6), hallA on more (380, 393).
Earlier code: the p4oH job above (400 batches) under this code and under the code of 67e6029 (before v4.1a): the same
job key and signature, every column of raw, retr, labels and pfdiag identical. `python -m calib.recall.test_recall_v4o`
passes with this code.

**8b. Fix after review (2026-12-12).** (1) hallA read the response distance through the order of its sets: its
candidates were in the response rank, and the subset draw (positions in that order) and the fuser's systematic particle
allocation follow the order (reversing the distances of a step with 33 candidates and no match changed the omitted
donor and the sampled theta mean). hallA now orders its sets by the entrance index (`oracle.canonical_rank`, item 2)
and draws on random positions of its own (item 4); hall2 keeps the response order (item 3). (2) summarize_v41a checked
the jobs against their meta files only: raw rows that lacked a head passed with no warning, no check violation and no
line of that head; it now checks the raw coverage before any table (item 7). (3) Pooled lines of cells without a common
seed read n_seeds 0, nan and "1 seed, no interval"; now the script stops, or writes "no common seeds" (item 7). (4)
validate_v4o took dl_cap = 0.5 for the default (int(0.5) = 0); the type is now checked first (item 2). (5)
summarize_v41a stops at a hallA on the reference's random positions, the mark of a job written before the fix
(--allow_incomplete leaves hallA out of such a job; its other heads are what this code writes). Checks of the fix
(this code against the v4.1a code before it, seed 10, 400 batches of p41aH, phase random, tau source oracle, and of
p41aS6, phase reset, tau source bocpd): every head but hallA and hallA:M1 identical in raw, retr, labels and pfdiag
(44 (file, head) blocks per stream), hallA and hallA:M1 changed; the new tests fail on the code before the fix
(hallA's outputs move with the distances; raw rows without a head, cells without a common seed and dl_cap = 0.5 pass
there); on the smoke folders of item 10 (code before the fix) summarize_v41a stops, and with --allow_incomplete writes
every table without hallA (checks 0). hallA results written before this fix are not those of this definition and must
be rerun: hallA's random positions changed, hence the job signature of every p41a job, so the runner redoes the
finished p41a jobs of a folder (the other heads come out identical).

**9. Tests**, `python -m calib.recall.test_recall_v41a` (all pass, about 4 min with one thread; the pass tests run the
v4o test stream: design S, batch size 6, seed 5, phase reset, 120 batches, 64 particles, local learner
PS-Oracle-BRPC-F; the discrepancy cap there is 24, so that steps with more and with fewer candidates occur):
- test_options_and_runner: allowed and refused combinations of the new values and fields; every head of the p4 and p4o
  profiles keeps ret_on / dl_cap at the defaults, its share key and its job signature; the base heads of a p41a job
  equal the p4o heads (":tfploc" the p4 heads), every field; each new head is the reference but for its v4.1a fields
  and pi_start (1/2 for hallA:M1) and, for hallA, its random positions (64/65, no other head's), leading its share key
  with its M1 twin following; the p41a jobs are the p4o jobs (keys and fields) but for profile and version;
  P41A_DL_CAP = HeadSpec.max_ent; a dl_cap that is not a non-negative int (0.5, 0.0, True, "1") is refused, also on a
  head with no other option;
- test_off_unchanged_and_truth: adding the new heads leaves the local learner and every base head unchanged (raw, retr,
  labels, pfdiag; the new retrieval column o_dl_dth empty for them); without oracle_diag the truth is never built with
  the new heads in the pass; perturbing the truth (theta* and delta*) changes no head's rows;
- test_sets_and_crn: the sets passed to the particle fuser at every build (search_build wrapped): rnd2 theta set =
  discrepancy set = ":rnd"'s random set (k_t entrances, weights 1 / k_t); hall2 / hallA theta set = all candidates
  (1 / N_t), discrepancy set = all of them or, above the cap, a subset of cap distinct candidates (1 / cap), the
  checkpoints those of the discrepancy set; top1th theta set = the reference's first retained entrance (weight 1) =
  the entrance of a qw = "top1" head, discrepancy set = the reference's retained set and weights; the response rule
  evaluated as the reference's at every search step (n, n_ent, Qsize, n_sel); rnd2, hall2, top1th build exactly where
  the reference builds, hallA at every search step with candidates (20 steps more than the reference in the test
  stream, 51 rows with recall where the reference has none, never the converse); o_same on exactly the recall rows;
  generators of rnd2, hall2, top1th end in the reference's state, rnd2's selection generator in ":rnd"'s; hard rnd2
  theta = ":rnd" theta, hard hall2 theta = ":hall" theta, hard top1th theta = the qw = "top1" head's theta (four theta
  columns, every row), while rnd2's forecasts differ from ":rnd"'s; M1 start weights = the reference's for rnd2, hall2,
  top1th and 1/2 for hallA; hallA's sets in the order of the entrance index (hall2's in the response order);
- test_cand_distance_invariance: the window distances of every search reversed over the candidates (a permutation),
  or multiplied by 100 (the response rule retains none): every hallA and hallA:M1 output unchanged (raw rows but
  o_same, which compares its sets with the response rule's; retrieval rows but the response rule's columns; labels;
  pfdiag), while hall2's and ref's theta change (the test fails on the code before the fix);
- test_summary: labels of the p41a heads (and the v4o labels unchanged for the p4o heads); summarize_v41a on synthetic
  folders with known effects, three seeds and two cells (levels and differences pooled and per tau source, identical
  pairs exactly 0, answers calls, checks 0, Markdown tables with escaped pipes) and one seed (means only, marked "1
  seed, no interval" in levels, differences and answers); a hard rnd2 theta moved off ":rnd"'s is caught; a missing retr
  file and a v4o folder stop the script, --allow_incomplete lists the gap; raw rows without a head (or without two
  batches of one head) stop it, and --allow_incomplete leaves that stream out; two cells without a common seed stop it,
  and --allow_incomplete writes "no common seeds" on every pooled line; a hallA on the reference's random positions
  stops it, and --allow_incomplete leaves hallA out of those jobs.

**10. Smoke run and time.** One full job per cell with this code (seed 10, phase reset, tau source bocpd, the first job
of `--limit 1`; 1134 batches), one job at a time next to one other process of this work, on a machine fully loaded by
other jobs (CPU load about 99%: the local learner took 40-46 s against 24 s in the v4o smoke run, so these times are
about twice those of an idle machine): p41aH 668 s wall, p41aS6 702 s. Per head (head_step + head_forecast, H / S6): ref
61 / 72 s, flat 51 / 61, rnd 53 / 62, hall 60 / 70, tfploc 18 / 14, rnd2 55 / 67, hall2 88 / 80, hallA 93 / 82, top1th
51 / 62, every M1 follower 2-3 s, the local learner 46 / 40 s. Truncated 400-batch passes (identity checks, two
processes at a time): p41a 144 s, p4o 118 s, p4 107 s (H); 189, 165, 108 s (S6): a p41a job costs about 1.2 times the
p4o job of the same stream. Expected with 6 workers: about 30-40 min per cell on an idle machine (v4o: 25-30 min), 2-2.5
h for the four cells, about twice that under the present load; the one-seed run (6 jobs per cell, one round) about one
job time per cell. summarize_v41a on the two smoke folders writes every table (one seed: means only, marked).

**Commands** (bash; export the thread variables first; in PowerShell `$env:OMP_NUM_THREADS = "1"` etc.).

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
    # unit tests
    python -m calib.recall.test_recall_v41a
    # smoke (one job; not the folder of the real run)
    python -m calib.run_recall_multiregime --profile p41aH --seeds 10 --limit 1 --workers 1 --out_dir figs/recall/s02/v4.1/a/smoke/H
    # one seed, 6 jobs per cell; tuned file figs/recall/s02/v4.1/tuned_v41a.json and folder figs/recall/s02/v4.1/a/<cell> by default
    for c in S6 S H Hn; do python -m calib.run_recall_multiregime --profile p41a$c --seeds 10 --workers 6; done
    python -m calib.recall.summarize_v41a --cells S6=figs/recall/s02/v4.1/a/S6 S=figs/recall/s02/v4.1/a/S \
        H=figs/recall/s02/v4.1/a/H Hn=figs/recall/s02/v4.1/a/Hn --out figs/recall/s02/v4.1/a/summary_seed10
    # seeds 10-14 in the same folders (30 jobs per cell; the finished seed-10 jobs are skipped; the manifest records
    # the new seed list, hence --allow_config_change)
    for c in S6 S H Hn; do python -m calib.run_recall_multiregime --profile p41a$c --seeds 10 11 12 13 14 --workers 6 --allow_config_change; done
    python -m calib.recall.summarize_v41a --cells S6=figs/recall/s02/v4.1/a/S6 S=figs/recall/s02/v4.1/a/S \
        H=figs/recall/s02/v4.1/a/H Hn=figs/recall/s02/v4.1/a/Hn --out figs/recall/s02/v4.1/a/summary

**Limits.** The cap (item 5) makes hall2 / hallA's discrepancy a 32-candidate random draw at most steps, not the whole
history; hall2's subset draw and particle allocation follow the response order (item 3). hallA's raw Qsize / qmax
and its segment label describe its pool (all candidates); its retrieval rows keep
the response rule's evaluation columns. top1th's entrance is the first of the retained set in select_q's order (the
largest q; with the label prior off, as in these heads, the smallest D_n^2). Without oracle_diag the d_theta /
d_delta columns are nan (the truth is then not built). Tested with the window W0 of the v4 heads.

### v4.2 screen (2026-12-12): tempered coverage gate and three-layer theta priors in the fast screen

Two opt-in questions about the theta side of the particle fused head, asked through the fast screen (section "v4.1
fast screen"): (A) instead of dropping a batch whose inputs miss a quarter of [0, 1] (the binary gate) or using it in
full (gate off), give its theta likelihood a weight that grows with its input coverage; (B) a theta prior with three
layers, the recalled laws, a population layer over the whole history and the flat part, so that a query without a
response match gets the population prior instead of the flat one and a matched query can keep some population mass.
Not a new method: no head, profile or full run uses either option. Code: `calib/recall/theta_fuse_pf.py` (the fuser
option), `calib/recall/quick_theta_screen.py` (options, sources, reports), checks `calib/recall/test_theta_gate_v42.py`
(new). Everything is opt-in: the fuser without kappa, every head and profile, and a screen run without --kappa and
without a v4.2 source compute, print and write exactly what they did before (item 6).

**1. Tempered coverage gate** (`ParticleThetaFuser(..., kappa=K)`; default None = the gate argument decides, the earlier
code path). Batch t enters theta with the tempered likelihood

    L_t(theta)^alpha_t,   alpha_t = c_t ** K,   c_t = q_t / 4,   q_t = number of quarters of [0, 1] its inputs reach

(q_t: the gate's rule, floor(4 x) clipped to 0..3, `theta_fuse_pf.quarters`), i.e. the log weight
alpha_t log L_t(theta) = -alpha_t SSE_t(theta) / (2 s_t^2) with the batch scale s_t^2 = max(sigma_eps^2, min_g SSE_t(g)
/ N_t) of the untempered batch (unchanged). A batch that reaches all four quarters has alpha_t = 1 for every K;
K = 0 gives alpha_t = 1 for every batch (the gate off), K = inf gives alpha_t = 0 for every batch that misses a quarter
(the gate on). With c_t = 1/4, 1/2, 3/4: K = 0.5 gives 0.5, 0.707, 0.866; K = 1 gives 0.25, 0.5, 0.75; K = 2 gives
0.0625, 0.25, 0.5625; K = 4 gives 0.0039, 0.0625, 0.316. alpha_t depends on the batch's inputs only.
- Storage (`add_batch`): a batch with alpha_t = 0 is stored as None, exactly as a gated batch (log L_t = 0; the screen
  counts it as "no theta update"); every other batch as (x, y, s_t^2) with the arithmetic of the ungated branch, and
  alpha_t in `self.alpha` when 0 < alpha_t < 1. `loglik(t, theta)` returns alpha_t times the ungated log likelihood for
  those batches, the ungated one otherwise. `alpha_of(t)` gives the weight used (0 for a batch stored as None).
- Where it enters: every place that weights particles by a batch reads `loglik`. (i) The forward filter of
  `close_segment` (history): after the systematic resampling and the move by T, w_i^b is proportional to
  L_b(theta_i^b)^alpha_b. (ii) The FFBSm smoother of `close_segment`: w_i^{b|e} = w_i^b sum_j w_j^{b+1|e}
  T(theta_i^b, theta_j^{b+1}) / sum_k w_k^b T(theta_k^b, theta_j^{b+1}) reads only the (tempered) forward weights and T,
  so every smoothed law s_a of the history (the pi_a of a recalled prior) is the law of the tempered model. (iii)
  `filter_from` (the query's filter over tau..t): the same reweighting at every batch. (iv) Head side (`search_build`,
  `step_update`): also through `loglik`, but no head passes kappa. The transition T (`move`, `trans_pdf`) reads no
  likelihood and there is no other move step (no jitter or MCMC step weighted by a likelihood), so nothing else is
  tempered. The multiplication is exact (log weights times alpha_t, no approximation).
- K = 0 and K = inf reproduce gate=False and gate=True bit for bit (stored batches, smoothed laws, search-step priors
  and filters), because alpha_t = 1 stores the ungated batch with no entry in `self.alpha` and alpha_t = 0 stores None.
- K = "given": alpha_t comes with every batch (`add_batch(x, y, alpha)`, alpha in [0, 1]); used by the screen's
  alpha-oracle. kappa needs gate=False (K = inf is the gate); invalid values (negative, nan, a bool, text other than
  "inf" / "given") are refused, and so is an alpha passed to a fuser without kappa.

**2. Screen option --kappa.** `--kappa K` (a number >= 0, inf, or alpha-oracle[:thr]) replaces --gate: leave --gate at
auto (an explicit --gate on / off with --kappa is refused). The stream number (and so the fuser seed and every
per-query generator) is the gated oracle job's (PS-Oracle-BRPC-F-Gate) for K = inf and the ungated job's otherwise, so
K = 0 and K = inf reproduce --gate off and --gate on exactly (every query, every number), and every finite K runs on
the random numbers of the gate off (the tempering is the only difference at the start of each draw; the trajectories
then diverge with the weights). `--grid kappa=0,0.5,1,2,4,inf,alpha-oracle` sweeps it (the values are written as
exact labels: the %g form when it reads back as the same number, as 0, 0.5, inf, alpha-oracle:0.05, else Python's
repr, as 1.000001, so every check and every run uses the full value; a value given twice is refused; the same rule
writes the numbers of the three-layer names). The stream line reports kappa, the share of batches that miss a
quarter, their mean alpha_t and the share of them with alpha_t = 0; the JSON stream entry "alpha" holds these and the
smallest alpha_t of the batches that reach all quarters (always 1 for K).
- alpha-oracle[:thr] (ORACLE, evaluation only, default thr = 0.05): alpha_t = 1 if the partial-projection bias
  b_I(t) = |theta*_I - theta*| (`multiregime.projection_bias`: theta*_I the projection of the batch's true curve on
  its input interval, theta* the full-interval one) is below thr, else 0, for every batch whose input interval is not
  [0, 1], whatever its quarters; 1 for batches on [0, 1] (b_I = 0 there), also when their few inputs miss a quarter
  (design S with small batches). In design H the batches whose interval is not [0, 1] are exactly those that miss a
  quarter (interval starts and widths are multiples of 1/4, at most 3/4 wide; batches of 6 or more stratified inputs on
  [0, 1] reach every quarter). It reads the truth, so it is flagged wherever its numbers appear: every source row of
  its run ("oracle"), the titles and block headers of its tables ("ORACLE gate"), its row in every --grid series table
  ("[ORACLE]", with a note in the table's title) and the grid JSON ("oracle": one flag per value, next to each run's
  config oracle_gate). An oracle diagnostic, not a bound: its fixed bias threshold does not minimise the posterior
  error (on first visits in design H, K = 2 beats it for distance, all and flat, item 7). Stream number: the ungated
  job's.

**3. Three-layer prior sources.** The prior of a query at batch t is

    pi_t = w_rec sum_{a in R_t} q_a s_a + w_pop pi_pop + w_0 U[0, 3],      w_rec + w_pop + w_0 = 1,

with w_0 = w_flat of the tuned file (0.02), s_a the smoothed law of batch a (history), R_t and q_a the grid rule's
retained set and weights (the set and weights of distance; R_t is empty when Q_t is empty, "no match"), and

    pi_pop = (1 / N_t) sum_{a in C_t} s_a,      C_t = every candidate entrance of the query,

the batches a of the closed segments with a + m - 1 <= segment end (N_t of them): exactly the set and weights of the
sources all / all-always (`oracle.select_all` over the candidates, in the grid rule's response-rank order; the same
smoothed laws). Sources (trigger "always": every query has candidates, so they fire at every query):

| source | match (R_t not empty) | no match |
|---|---|---|
| pop-fallback | (w_rec, w_pop) = (1 - w_0, 0): the distance prior | (0, 1 - w_0): the all-always prior |
| three-layer:<w> | (1 - w_0 - w, w) | (0, 1 - w_0) |
| three-layer-vh[:<v0>[:<w>]] (control) | w_rec = (1 - w_0 - w) / (1 + V_t / v0), w_pop = 1 - w_0 - w_rec | (0, 1 - w_0) |
| pop-only | (0, 1 - w_0) | (0, 1 - w_0) |

- three-layer:<w>: predefined w = 0.1 and 0.3 (rows three-layer:0.1, three-layer:0.3), any 0 <= w <= 1 - w_0 on the
  command line (written exactly, as the kappa labels; a larger w is refused); three-layer:0 is pop-fallback.
- Weights checked before anything runs: every three-layer source of a run (listed, the reference pop-fallback, the
  default list, --grid_cols) against the w_flat of the tuned file, 0 <= w_0 <= 1 and 0 <= w <= 1 - w_0 compared at
  full precision, so that w_rec and w_pop are >= 0 at every query (prior_sample drops a component of negative weight
  and renormalises, so a negative layer weight would sample another prior than the one reported); otherwise the run is
  refused (with w_flat = 0.8, for example, the default list's three-layer:0.3 would have w_rec = -0.1).
  `layer_weights` also refuses a negative weight, for callers that skip the check.
- three-layer-vh: V_t = sum_{a in R_t} q_a (m_a - sum_b q_b m_b)^2, m_a = the mean of s_a (sum_i w_i theta_i over its
  particles): the q-weighted variance of the retained laws' means, the disagreement among the recalled entrances; the
  mass it removes from w_rec goes to pi_pop. Default v0 = 0.01 (a spread of 0.1 in the means halves w_rec) and w = 0,
  so with V_t = 0 (one retained entrance, or equal means) it is pop-fallback; "three-layer-vh" alone means
  three-layer-vh:0.01, three-layer-vh:<v0>:<w> starts from three-layer:<w> instead. A control, not a proposal.
- pop-only: w_rec = 0 at every query, so pi_t = (1 - w_0) pi_pop + w_0 U[0, 3], which IS the all-always prior: pop-only
  is an alias of all-always (the same code branch, identical numbers), kept as a row of its own for the tables.
- Sampling: the layers are stacked into one mixture for `prior_sample`: the components a in R_t with weight
  w_rec q_a / (w_rec + w_pop), then the components a in C_t with w_pop / N_t / (w_rec + w_pop) (an entrance in both
  layers appears twice), all times 1 - w_0, then the flat part w_0; one systematic draw over the stacked components
  with the query's common generator, as for the flat part of every prior. Each layer is a contiguous block of the
  cumulative weights, so it gets floor or ceil of M w_layer particles (and each component floor or ceil of M times
  its weight): the counts are fixed by the weights up to the draw's single offset, no multinomial noise. A layer of
  weight 0 is left out (no component of weight 0), so pop-fallback is the distance prior or the all-always prior to
  the last digit. The filter over tau..t then uses the same generator: common filtering draws across all sources at a
  query, as in v4.1. The sources make no random selection, so they need no generator tag (711-716 unchanged).
- Every source can be run under the gate off, the gate on, any K or the alpha-oracle (the history is the tempered
  fuser's).

**4. Reports** of a v4.2 run (one with --kappa or with a v4.2 source listed; the v4.1 run is unchanged):
- per source, next to the v4.1 columns: MAE over all queries (local estimate where the source does not fire), the
  coverage of the central 90% interval and its mean width, over all queries (the local interval where the source does
  not fire; cov90, width) and over the queries where it fires (cov90 m, width m), the mean layer weights w_rec, w_pop
  (three-layer sources), and popfb - P = mean over all queries of (error of pop-fallback - error of P), paired, next to
  dist - P (negative: pop-fallback has the smaller error); with >= 3 seeds the paired 95% t intervals over seeds of
  popfb - P too (as for dist - P);
- the interval after batch t: [Q(0.05), Q(0.95)] of the filtered particles (theta_i, w_i) of the query (the weights
  before any resampling), Q(p) = the smallest particle whose cumulative weight (particles sorted) reaches p
  (`predictive.wquantile`, the rule of a full run's th_lo90 / th_hi90); covered when theta*_t is inside, ends
  included;
- an "all queries" block (every query pooled) after the revisit and first-visit blocks;
- --by_n: MAE over all queries, cov90 and popfb - P by n (with intervals); --horizon up to m = 6;
- --grid: after the v4.1 series table, per visit block a series of popfb - P and one of MAE / cov90 / width, with
  distance and the run's v4.2 sources as columns by default (--grid_cols chooses); the row of a run with the
  alpha-oracle gate is marked [ORACLE] in every series table, and every table with such a row says so in its title;
- JSON: version "v4.2 screen", config kappa (label), v42 = true, oracle_gate; every query's lo, hi per source and
  lo_local, hi_local; w_rec, w_pop, V of the three-layer sources; each stream's alpha entry; a --grid file also
  grid.oracle (one flag per value).
- Sources: pop-fallback joins the references (always computed in a v4.2 run); the default list (no --priors) adds the
  five v4.2 rows pop-fallback, three-layer:0.1, three-layer:0.3, pop-only, three-layer-vh:0.01.

**5. Checks** (`python -m calib.recall.test_theta_gate_v42`, about 35 s; test_quick_theta_screen, test_theta_fuse_pf
and test_theta_fuse pass unchanged):
- defaults unchanged: sha256 digests pinned with the code before v4.2 (numpy 2.4.6, scipy 1.17.1; skipped with a note
  under other versions): the fuser without kappa, gate on and off (stored batches, smoothed laws, four search-step
  priors and filters of a synthetic stream with partial batches), the screen's JSON (short design H stream: gate auto,
  gate off, horizon 6) and its printed tables (one seed; three seeds with --by_n --per_seed and obs sources; a --grid
  with t intervals);
- alpha_t on inputs reaching 1, 2, 3, 4 quarters for K = 0, 0.5, 1, 2, 4, inf; the stored batch equals the ungated one
  and loglik equals alpha_t times the ungated loglik to the last digit; alpha_t = 0 stored as None; invalid kappa and
  alpha values refused;
- K = 0 equals gate off and K = inf equals gate on, bit for bit (fuser: also alpha passed with every batch; screen:
  every query of a stream with every v4.1 and v4.2 source, the independent stream included, and the stream numbers);
- exactness: a fuser whose loglik multiplies the ungated one by alpha_t (another route) gives the tempered fuser's
  smoothed laws, priors and filters to the last digit (K = 0.5, 1, 3); a one-batch filter has the weights of
  L_t^alpha_t;
- layer weights (sum 1 with w_0, match / no match, the vh formula, V = 0 and V = v0), mix_layers, and the particle
  count of every layer within floor / ceil of M w_layer over 360 draws (M = 37, 64, 1000);
- a real stream with K = 1: pop-fallback equals distance on every matched query and all-always on every unmatched one
  (estimate, interval, set size); three-layer:0 = pop-fallback; three-layer:<w> weights and set sizes; vh weights and
  V >= 0, V = 0 with one retained entrance and then vh = pop-fallback; pop-only = all-always at every query;
- truth isolation: another truth (theta*, regime labels, true curves, phi, phases, regimes of the segments; data and
  segment boundaries unchanged) changes no estimate, interval or layer weight of any non-oracle source (K = 1 and
  inf; the oracle sources change), and the alpha-oracle's weights are 1{b_I < 0.05} on the partial batches, 1
  elsewhere, and change with the truth;
- the coverage statistic on synthetic particles and queries (wquantile on exact weights and on a normal law; cov90,
  width, matched versions, MAE over all queries, popfb - P, by n) and the t interval of popfb - P over seeds (also
  printed);
- command line: --kappa values and refusals (negative, nan, "given", --gate with --kappa, also in --grid; unknown or
  out-of-range three-layer names), --grid kappa=0,inf equals --gate off / on in every v4.1 number (2600 numbers) and
  stream number, --kappa 1 with --horizon 6 and --by_n, the "all queries" block, JSON version and configuration, the
  alpha-oracle flags every source;
- exact labels: the documented labels unchanged; 614 values (random, subnormal, repr-only) read back exactly from
  their labels; --grid kappa=1.000001,1.000002 gives two runs at those values, kappa 1.000001 runs apart from 1 (fuser
  and command line), three-layer:0.9800001 is refused against 1 - w_flat = 0.98 while three-layer:0.98 is accepted
  with w_rec = 0, a value given twice in --grid kappa is refused;
- the alpha-oracle in --grid (--kappa alpha-oracle --grid horizon=1,2; --grid kappa=1,alpha-oracle): the note in the
  title of all 9 series tables, every oracle row marked and only those, the titles, block headers and rows of its
  per-run tables flagged, grid.oracle per value in the JSON (none in a v4.1 grid);
- weight checks (tuned files with w_flat = 0.8 and 1.2): the default list, listed sources and --grid_cols refused
  before the first stream, valid sources and v4.1 runs accepted, layer_weights refuses negative weights.
  Before / after these fixes, small runs (three seeds; every K value and three-layer source, the default list with
  K = 1, the gate on with v4.2 sources, the alpha-oracle with --grid horizon) give identical JSON numbers, and their
  printed output differs only by the oracle flags; the seed-1000 design H grid of item 7 (seven K values, eight
  sources, 1024 particles) reproduces all 23462 numbers of its earlier JSON (only grid.oracle is new).

**6. Real streams, identity.** Seed 1000, both phases, 1024 particles, design H and design H with partial_width =
0.75, `--grid kappa=0,0.5,1,2,4,inf,alpha-oracle` with the sources distance, all, flat, pop-fallback, three-layer:0.1,
three-layer:0.3, pop-only, three-layer-vh. Every seed-1000 number of the v4.1 screen10 outputs (folder
figs/recall/s02/v4.1/screen10, both visit types; distance, all, flat, and all-always against pop-only) is reproduced
exactly: K = inf against Hg (gate on), K = 0 against Hn (gate off), partial_width 0.75 with K = 0 against c75_Hn; and
partial_width 0.75 with K = inf against a run of the code before v4.2 with --gate on (no screen10 output exists for it):
118 numbers each, 0 differences, equal stream numbers. With horizon 6 and --by_n a design H stream (seed 1000, 256
particles, K = 1) runs in 9 s.

**7. Seed 1000** (one seed, both phases pooled: 420 revisit and 54 first-visit queries; one seed gives no interval,
so these are indications, not results). Cells: MAE on revisits / MAE on first visits (all queries; the local estimate
where a source does not fire) / coverage of the 90% interval over all queries.

Design H:

| source | gate off (K = 0) | K = 0.5 | K = 1 | K = 2 | K = 4 | gate on (K = inf) | alpha-oracle (ORACLE) |
|---|---|---|---|---|---|---|---|
| distance | 0.1920 / 0.1728 / 0.766 | 0.1592 / 0.1507 / 0.812 | 0.1266 / 0.1143 / 0.852 | 0.0656 / 0.0797 / 0.930 | 0.0374 / 0.1066 / 0.977 | 0.0558 / 0.1312 / 0.979 | 0.0313 / 0.0964 / 0.964 |
| all | 0.1937 / 0.1747 / 0.768 | 0.1561 / 0.1547 / 0.806 | 0.1227 / 0.1076 / 0.846 | 0.0618 / 0.0818 / 0.928 | 0.0513 / 0.1001 / 0.983 | 0.0811 / 0.1259 / 0.989 | 0.0476 / 0.0971 / 0.975 |
| flat | 0.2273 / 0.1852 / 0.755 | 0.2144 / 0.1743 / 0.795 | 0.2008 / 0.1618 / 0.835 | 0.1645 / 0.1293 / 0.920 | 0.1531 / 0.1373 / 0.992 | 0.2064 / 0.1930 / 0.992 | 0.1523 / 0.1569 / 0.975 |
| pop-fallback | 0.1920 / 0.1789 / 0.766 | 0.1592 / 0.1597 / 0.812 | 0.1266 / 0.1309 / 0.850 | 0.0656 / 0.1099 / 0.926 | 0.0374 / 0.1185 / 0.973 | 0.0558 / 0.1548 / 0.973 | 0.0313 / 0.0991 / 0.968 |
| three-layer:0.1 | 0.1896 / 0.1793 / 0.774 | 0.1592 / 0.1599 / 0.810 | 0.1268 / 0.1224 / 0.848 | 0.0655 / 0.1101 / 0.926 | 0.0377 / 0.1158 / 0.975 | 0.0575 / 0.1535 / 0.977 | 0.0324 / 0.0979 / 0.970 |
| three-layer:0.3 | 0.1897 / 0.1793 / 0.768 | 0.1580 / 0.1592 / 0.812 | 0.1264 / 0.1260 / 0.848 | 0.0625 / 0.1111 / 0.926 | 0.0399 / 0.1110 / 0.979 | 0.0628 / 0.1534 / 0.981 | 0.0346 / 0.0979 / 0.975 |
| pop-only | 0.1937 / 0.1808 / 0.768 | 0.1561 / 0.1637 / 0.806 | 0.1227 / 0.1243 / 0.844 | 0.0618 / 0.1120 / 0.924 | 0.0513 / 0.1120 / 0.979 | 0.0811 / 0.1496 / 0.983 | 0.0476 / 0.0997 / 0.979 |
| three-layer-vh:0.01 | 0.1854 / 0.1805 / 0.772 | 0.1531 / 0.1602 / 0.814 | 0.1165 / 0.1323 / 0.859 | 0.0577 / 0.1109 / 0.924 | 0.0386 / 0.1178 / 0.973 | 0.0544 / 0.1541 / 0.979 | 0.0351 / 0.0974 / 0.973 |

Design H, partial_width = 0.75:

| source | gate off (K = 0) | K = 0.5 | K = 1 | K = 2 | K = 4 | gate on (K = inf) | alpha-oracle (ORACLE) |
|---|---|---|---|---|---|---|---|
| distance | 0.0658 / 0.1032 / 0.920 | 0.0587 / 0.0987 / 0.928 | 0.0520 / 0.0902 / 0.937 | 0.0411 / 0.0812 / 0.958 | 0.0282 / 0.0829 / 0.981 | 0.0497 / 0.1416 / 0.989 | 0.0167 / 0.0457 / 0.992 |
| all | 0.0706 / 0.1032 / 0.918 | 0.0651 / 0.1006 / 0.928 | 0.0566 / 0.0939 / 0.945 | 0.0462 / 0.0859 / 0.960 | 0.0360 / 0.0878 / 0.985 | 0.0813 / 0.1480 / 0.992 | 0.0386 / 0.0521 / 0.992 |
| flat | 0.1385 / 0.1264 / 0.907 | 0.1367 / 0.1228 / 0.918 | 0.1343 / 0.1183 / 0.932 | 0.1293 / 0.1197 / 0.947 | 0.1224 / 0.1216 / 0.983 | 0.2063 / 0.1927 / 0.992 | 0.1291 / 0.0702 / 0.996 |
| pop-fallback | 0.0658 / 0.0769 / 0.916 | 0.0587 / 0.0801 / 0.924 | 0.0520 / 0.0728 / 0.932 | 0.0411 / 0.0642 / 0.951 | 0.0282 / 0.0604 / 0.973 | 0.0497 / 0.1231 / 0.979 | 0.0167 / 0.0404 / 0.987 |
| three-layer:0.1 | 0.0666 / 0.0767 / 0.914 | 0.0610 / 0.0803 / 0.928 | 0.0536 / 0.0725 / 0.937 | 0.0413 / 0.0649 / 0.949 | 0.0289 / 0.0608 / 0.970 | 0.0513 / 0.1211 / 0.981 | 0.0178 / 0.0391 / 0.989 |
| three-layer:0.3 | 0.0672 / 0.0770 / 0.916 | 0.0596 / 0.0804 / 0.926 | 0.0535 / 0.0738 / 0.937 | 0.0414 / 0.0653 / 0.954 | 0.0295 / 0.0602 / 0.975 | 0.0579 / 0.1222 / 0.981 | 0.0206 / 0.0400 / 0.987 |
| pop-only | 0.0706 / 0.0769 / 0.914 | 0.0651 / 0.0819 / 0.924 | 0.0566 / 0.0766 / 0.941 | 0.0462 / 0.0689 / 0.954 | 0.0360 / 0.0653 / 0.977 | 0.0813 / 0.1295 / 0.981 | 0.0386 / 0.0468 / 0.987 |
| three-layer-vh:0.01 | 0.0632 / 0.0770 / 0.914 | 0.0570 / 0.0803 / 0.932 | 0.0523 / 0.0729 / 0.939 | 0.0394 / 0.0640 / 0.956 | 0.0275 / 0.0604 / 0.977 | 0.0459 / 0.1205 / 0.981 | 0.0196 / 0.0397 / 0.987 |

Readings (one seed): on revisits (the grid rule matches every revisit query here, so pop-fallback = distance there)
the error of distance falls monotonically from the gate off to K = 4 and is lower at K = 4 than with the gate on
(design H 0.037 against 0.056; partial_width 0.75 0.028 against 0.050), with the alpha-oracle lower still (0.031,
0.017); on first visits K = 2 is best (0.080 and 0.081 against 0.131 and 0.142 with the gate on, 0.173 and 0.103
with the gate off). Coverage rises with K (design H 0.77 at the gate off, 0.93 at K = 2,
0.98 with the gate on); the mean width of distance's interval is 0.33 / 0.29 / 0.27 / 0.41 at K = 0 / 1 / 4 / inf
(design H), so the gate on covers with wide intervals. pop-fallback against distance (first visits, where they
differ): worse in design H (e.g. 0.155 against 0.131 with the gate on), better with partial_width 0.75 (0.123
against 0.142); three-layer:0.1 / 0.3 stay within 0.007 of pop-fallback over all queries; pop-only = all-always.
Per stream (T = 1133, 237 queries, 8 sources, 1024 particles, two or three processes at a time): 23-25 s (gate on
about 23.5 s, alpha-oracle about 25.6 s with its projection), plus about 1.2 s to build the stream and 5 s of imports
per command; with 256 particles and horizon 6, 9 s.

**8. Commands** (repository root, bash; at most three processes at a time):

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
    python -m calib.recall.test_theta_gate_v42                                          # checks, about 35 s
    python -m calib.recall.quick_theta_screen --seeds 1000 --particles 1024 --kappa 2 --by_n
    python -m calib.recall.quick_theta_screen --seeds 1000 --particles 1024 --grid kappa=0,0.5,1,2,4,inf,alpha-oracle \
        --priors distance all flat pop-fallback three-layer:0.1 three-layer:0.3 pop-only three-layer-vh --by_n --json k.json
    # sweep over stream conditions (3 seeds; for 10 seeds SEEDS="1000 1001 1002 1003 1004 1005 1006 1007 1008 1009"
    # and OUT=figs/recall/s02/v4.2/screen10)
    export PY=python SRC="distance all flat pop-fallback three-layer:0.1 three-layer:0.3 pop-only three-layer-vh"
    export SEEDS="1000 1001 1002" OUT=figs/recall/s02/v4.2/screen3
    mkdir -p $OUT
    printf '%s\n' "H|" "pw25|--cfg partial_width=0.25" "pw75|--cfg partial_width=0.75" "pw100|--cfg partial_width=1.0" \
        "lam0|--cfg lam=0.0" "lam50|--cfg lam=0.5" "wide|--cfg b0_lo=3.5 b0_hi=11.5" \
        "nr60w|--cfg no_reuse=0.6 n_segments=10 b0_lo=3.5 b0_hi=11.5" "ps100|--cfg partial_share=1.0" > $OUT/jobs.txt
    xargs -P 3 -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; $PY -m calib.recall.quick_theta_screen --design H $o \
        --seeds $SEEDS --particles 1024 --grid kappa=0,0.5,1,2,4,inf,alpha-oracle --priors $SRC --by_n \
        --json $OUT/$n.json > $OUT/$n.txt 2>&1' _ {} < $OUT/jobs.txt

no_reuse = 0.6 with the wide b0 range places at most 12 new regimes on seed 1000, so that condition uses 10 segments
(feasible on seeds 1000-1009, section "v4.1 stream options"; no revisits). partial_width = 1 makes every batch full
(K has no effect; K = inf differs from the other values only through the gated stream number, a pure random-number
contrast); partial_share = 1 makes every batch partial (with the gate on no batch updates theta). Expected time with
three processes: about 25 s per stream and K value (nr60w streams are about 8 times shorter), so about 18 min per
condition with 3 seeds and 1 h with 10 seeds; about 1 h for the 3-seed sweep, 3 h for the 10-seed sweep.

**Limits.** Screen only: no head uses kappa or the three-layer priors (no discrepancy, forecast, M1 or change
detection with them). The tempering is the per-batch power of the likelihood, not a model of the partial-projection
bias; alpha_t uses the quarter count only (not where the inputs lie or how many there are). The alpha-oracle reads the
truth (b_I): an oracle diagnostic, never a method, and not a bound (its fixed bias threshold does not minimise the
posterior error; on first visits in design H, K = 2 beats it for distance, all and flat, item 7). pop-only is
all-always (same prior); three-layer-vh is a control. One
seed in item 7: no interval; the sweeps of item 8 are the evidence. The pinned digests of the checks depend on the
numpy / scipy versions (and the platform's floating point); under other versions only the version-independent
identities run.

### v4.2 full (2026-12-13): no gate, the tempered gate and the binary gate, in the heads and in the local learner

The v4.2 screen (section "v4.2 screen") found on one seed of the fast screen that the tempered gate K = 4 gives the
distance prior a lower theta error on revisits than both the gate off and the binary gate. This version puts that
question to full passes (detected change points, theta, discrepancy and forecasts all scored) as a question about the
whole method: no gate, the tempered gate K = 4 or the binary gate everywhere, that is in the local learner (and so in
the change detection, the archive and the borrowed discrepancy) and in the heads. Two parts. (a) The gate set per head
(HeadSpec.tf_kappa): the reference ("ref", the particle fused head with the response retrieval, `:e0.45:tfp`) and its
controls run under every gate setting in one pass on one stream with the same random numbers. (b) The tempered gate in
the local learner (method suffix -Gk<K>). Six cells: design H or P (every batch partial) times a local learner without
the gate, with the binary gate (-Gate) or with the tempered gate (-Gk4); the method under the gate K is head <type>@K of
the cell whose local learner has the gate K. Code: `calib/pf.py` and `calib/configs.py` (PFConfig.theta_gate_kappa),
`calib/recall/local.py` (suffix -Gk<K>), `calib/recall/driver.py` (HeadSpec.tf_kappa, validate_v42f,
validate_v42f_local, one particle fuser per K), `calib/recall/theta_fuse_pf.py` (fuser_key, grid_matches, kappa_tag),
`calib/run_recall_multiregime.py` (profiles p42H, p42Hg, p42Hk, p42P, p42Pg, p42Pk), `calib/recall/summarize_v42.py`
(new), checks `calib/recall/test_recall_v42f.py` (new). Everything is opt-in: a head without tf_kappa, a local method
without -Gk<K>, every earlier head, profile, output and job signature are unchanged (item 7).

**1. How the gate entered before.** The gate was a property of the pass: the local method's suffix "-Gate" (cell H of
p4, p4o, p41a; cell Hn without it) sets cfg.pf.theta_gate_x = (0, 1), and then
- the local learner: `ParticleFilter.step_batch` returns early on a batch whose inputs miss a quarter of [0, 1]: no
  reweighting, no resampling, no move (it still computes and returns the log evidence of the batch, and
  theta_step_skipped). Everything after the step reads the particle filter's state: the discrepancy update runs with
  every batch at the current theta particles (per-particle discrepancies follow the ancestor indices after a
  resampling), the shared hyperparameter fit follows the state, and the change detectors (wCUSUM, BOCPD) score each
  batch by the predictive of the state before the batch. So the gate changes the local learner's theta, discrepancy and
  forecasts, the detectors' statistics and so the detected change points, the archive of checkpoints (theta and
  discrepancy that the heads borrow), the local hyperparameters from which tf_delta = "fresh" starts, the rows of every
  head without recall (the local learner's) and every M1 mixture;
- every theta fuser of the pass: the grid fuser (ThetaFuser(gate)) and every particle fuser (ParticleThetaFuser(gate))
  drop those batches: the history's smoothed laws, the search-step filters, the reweighting after the search;
- the control learner (the "-Gate" method), and the stream number: theta_fuse_pf.stream_id contains the local method,
  so every particle draw of a gated pass (fusers, head generators) differs from the ungated pass's;
- not the mean curves, the search (candidates, distances, k_t, entrance sets and weights) and the recall trigger, which
  read the observed batches only (under wCUSUM or BOCPD they start from the detected change points, which do depend on
  the gate); not the recalled learner's own PF step of a particle head (skipped: its theta moves only through the
  fuser's likelihood).

**2. The gate per head**, HeadSpec.tf_kappa (default None: the pass decides, as before). A particle fused head
(th_fuse "hist" or "flat", tf_rep "particle"; an R1 head without control learner) with tf_kappa = K reads its theta
likelihood from a fuser of its own, ParticleThetaFuser(kappa=K, gate=False), whatever the pass's gate:

    batch t enters theta as L_t(theta) ** alpha_t,   alpha_t = (q_t / 4) ** K,   q_t = quarters of [0, 1] its inputs reach

(section "v4.2 screen", item 1): K = 0 no gate, K = inf the binary gate, 0 < K < inf tempered; a full batch has
alpha_t = 1 for every K. In design H a partial batch lies on [c, c + 0.5] with c in {0, 0.25, 0.5} and always reaches
exactly two quarters, so alpha_t = 0.5 ** K there (K = 2: 0.25, K = 4: 0.0625, K = 8: 0.0039).
- Fuser: keyed (q, h, M, tf_pseed, K) (`theta_fuse_pf.fuser_key`; (q, h, M, tf_pseed) for a head without K), with the
  seed of the fuser without K (the driver leaves K out of the seed): the fusers of one pass that differ only in K draw
  the same uniforms (close_segment draws M + (e - s)(1 + 3 M) of them for a segment s..e, whatever the weights).
- Retrieval key: the group ("v42f", K), so heads with different K never share a recalled learner. Job signature: the
  field is left out while it is None (`_LATER_HEAD_FIELDS`), so every earlier folder still counts as finished. Job
  metadata: the heads list of the meta file leaves the field out while it is None (runner `_head_meta`), so the meta
  file of every earlier profile is byte for byte the one written before the field existed, apart from its run-time
  fields (timing, timing_heads, timing_tf, wall, peak_rss_mb, finished; checked by the pinned digests, item 7).
- Grid diagnostics (pfdiag mean_g, sd_g, w1): the pass's grid fuser keeps the pass's gate; a head or history row with
  K is compared with it only where the likelihoods agree (`grid_matches`: K = 0 in a pass without the gate, K = inf in
  a pass with it), else those columns stay empty. History rows (kind "smooth") of a fuser with K carry it in the column
  kappa; timing_tf.particle_fuser of the meta file has one entry per fuser key.
- Validation (`validate_v42f`, at the start of every pass): None, or an int or float >= 0 or inf (not a bool, text or
  nan), on a particle fused head; anything else stops the pass.
- Head names and table labels write K exactly (`kappa_tag`: k0, k2, k4, k8, kinf; the %g form only when it reads back
  as the same number, else repr).
What a per-head K changes, for that head only: its history prior (the tempered smoothed laws), its search-step filter
over tau..t-1 and the reweighting after every search, hence its theta particles and weights, the theta estimate
(theta_filt, theta_hat) and interval (th_lo90, th_hi90), its discrepancy (the particles' discrepancies follow theta
through the resampling and are updated at the head's theta particles; every batch still adds B_t), its forecasts
(rmse_f, ls_joint, cov90), the M1 twin's mixture weights and outputs, and its pfdiag rows. What it does not change: the
local learner, the change detectors and detected change points, the archive, the mean curves, the search and the recall
trigger (the rows with recall), k_t, the entrance sets and weights, the labels, the M1 start weight, the recalled
learner's PF configuration, the grid fuser, any other head (each head has its own generator objects and reads its own
fuser) and the number of random draws.

**3. The tempered gate in the local learner**, method suffix -Gk<K> (opt-in; `calib/recall/local.py`: TGATE,
`tgate_suffix`, `split_tgate`), for example PS-B-BRPC-F-Gk4.
- Suffix grammar: `tgate_suffix(K)` writes K as the shortest decimal form that reads back as the same float, without
  exponent, sign or trailing ".0" (0, 4, 0.5, 2.25, 0.3333333333333333, inf); a value without such a form is refused
  (negative, nan, bool, text; a number whose shortest form needs an exponent, as 1e-09 or 1e+20). `split_tgate` is its
  inverse: a name without "-Gk" parses as before (every earlier name); from "-Gk" on, the text must be exactly a suffix
  that `tgate_suffix` writes and the last part of the name; anything else raises a ValueError that names the problem
  (a malformed K such as -Gk04, -Gk4.0 or -Gk1e-09; a K that reads back as another number, such as a very long integer
  or extra digits; a suffix after it, such as -Gk4-Refl; a second -Gk; -Gk<K> with -Gate, which are not combined), in
  method_meta too. Checked on random values and random suffix texts (test_recall_v42f).
- method_meta sets pf_theta_gate_x = (0, 1) and pf_theta_gate_kappa = K, build_cfg sets PFConfig.theta_gate_kappa = K;
  every earlier name parses as before (no such key).
- PFConfig.theta_gate_kappa (`calib/configs.py`, default None): None, or a number >= 0 or inf
  (`check_theta_gate_kappa`: an int or a float, numpy's too; a bool, text, nan or a negative value raise a ValueError, in
  build_cfg and in every step); it needs theta_gate_x, else the step stops.

In `ParticleFilter.step_batch` (`calib/pf.py`):

    alpha = (q / 4) ** K,   q = quarters of [lo, hi] = theta_gate_x the batch's inputs reach (the rule of _x_gate_skip)
    alpha = 0 (K = inf, q < 4):   the binary gate's early return, unchanged
    alpha = 1 (q = 4, or K = 0):  the full step, unchanged
    0 < alpha < 1:                logw <- logw + alpha * loglik, then the step goes on as an ungated step

alpha lies in [0, 1] for every valid K, so it never overflows; a value below the smallest float underflows to 0.0 (two
quarters: K >= 1075) and takes the binary gate's early return, bit for bit (checked at K = 1075, 1e6, 1e300). The weights
therefore never get 0 * (-inf): a log-likelihood of -inf (a particle with likelihood 0) stays -inf under 0 < alpha <= 1
(weight 0), and no nan enters the weights, the particles, the evidence or the ESS (checked with -inf entries at every K
on 2, 3 and 4 quarters). K = 4 takes the same float expression as before, so its results are unchanged.

What follows alpha, exactly: the theta weight increment of the batch, nothing else. The rest mirrors the binary gate:
- the log evidence the step returns: that of the untempered step, logsumexp(logw + loglik), as the binary gate returns;
- the resampling rule (ESS < resample_ess_ratio * N, on the updated weights) and the move (random walk after a
  resampling; it reads no likelihood): those of every step; under the binary gate (alpha = 0) the batch neither
  reweights, resamples nor moves;
- the discrepancy update (every batch, at the current theta particles, following the ancestor indices), the shared
  hyperparameter fit and the change detectors' statistics (pre-update predictive of the state): unchanged code that
  reads the particle filter's state, so they follow alpha only through the state, as they follow the binary gate;
- the local learner's random numbers (torch.manual_seed(seed) at the start of the pass, whatever the method name).
Identities (bit for bit; test_recall_v42f): K = inf = the -Gate learner and K = 0 = the learner without suffix, in every
output of the step and its state (weights, particles, random-number state), and in passes without heads of PS-Oracle,
PS-C and PS-B (every column of the local learner's rows, the detected change points). The name differs, so the stream
number (theta_fuse_pf.stream_id) of a -Gk<K> pass differs from that of the -Gate pass: its fusers and heads draw other
random numbers, and every earlier name keeps its own. A pass with a tempered local learner takes particle fused heads
with tf_kappa only (`validate_v42f_local`, at the start of the pass): the pass-level gate that every other head reads
(the fusers of the heads without tf_kappa, a recalled learner's own particle filter, the control learner) is defined for
the binary gate or none. In such a pass theta_gate_x is set, so the grid diagnostics are kept for the kinf heads only.

**4. Identities and common random numbers.**
- Within a pass (every column of the raw, retrieval, label and pfdiag rows, the fuser's history rows; test_recall_v42f):
  tf_kappa = 0 in a pass without the gate = the head without tf_kappa; tf_kappa = inf in a pass with the gate = the
  head without tf_kappa; adding heads with tf_kappa changes no other head.
- Across profiles: the k0 heads of p42H = the heads of p41aHn, and the kinf heads of p42Hg = the heads of p41aH, with
  the local learner's rows, the detected change points and the fuser histories, in every column both runs write (the
  p41a jobs also write the oracle diagnostics, 24 columns): short runs through run_job (seed 10, 100 batches, 64
  particles; p42H reset wcusum, p42Hg random oracle; test_recall_v42f) and 400-batch prefixes of real streams (seed 10,
  reset, oracle, 1024 particles: p42H k0 against p41aHn, p42Hg kinf against p41aH).
- Common random numbers within a cell (the heads of one type at every K sit on the same random position: loc 84, flat
  62, ref 60 and its M1 twin 61, hall 60): the same stream, local learner, change points, archive, mean curves,
  searches and recall rows; head generators with the same seeds (pf_rng from the position, TAG, the stream number and
  tf_pseed; torch from the position), each head with its own generator objects; draw counts independent of K (one
  systematic draw per prior, the filter's resampling and move per batch, one uniform per reweighting), so the
  generators end in the same state (checked, in a pass without the gate and in one with it); fusers with the same seed
  and the same draws. Within a cell the theta trajectories of one type differ only through the weights.
- Across cells: the same data streams (seed, phase, tau source; checked by the summary at every batch: theta*, n_true,
  revisit, segment), but another local learner (rows without recall, borrowed discrepancy, hyperparameters of the
  fresh discrepancy, M1 mixtures and, under wCUSUM and BOCPD, the detected change points) and another stream number (it
  contains the local method): no common random numbers. With the stream number of the ungated pass forced on the gated
  pass (theta_fuse_pf.stream_id patched; checks only), the fuser histories and the theta columns (theta_filt,
  theta_hat, th_lo90, th_hi90) of the hard heads (ref, flat, hall, loc) at K = 0, 4 and inf are those of the ungated
  pass on every recall row under oracle change points: on recall rows a head's theta reads the data, the segments and
  the stream number, not the local learner. Sizes on a real stream (seed 10, reset, oracle, 400 batches), the kinf
  heads of p42H against those of p41aH, unpatched: ref theta_filt on the recall rows mean |d| 0.0037, max 0.038 (theta
  MAE there 0.0210 against 0.0219); on the 93 rows without recall the two local learners differ (theta MAE over all rows
  0.0399 against 0.0260); rmse_f differs by 0.081 on average on the recall rows (the discrepancy); the M1 twin's theta
  MAE 0.095 against 0.037 (it mixes with the local learner). This is why the gate settings of one cell are "fuser gate
  only" contrasts and the method level compares cells (item 6).

**5. Profiles p42<cell>** (runner; version "v4.2 full"; default folder figs/recall/s02/v4.2/full/<cell>, default tuned
file figs/recall/s02/v4.1/tuned_v41a.json: no new tuned value, the K values are fixed a priori, those of the v4.2
screen).
- Cells (P42_CELLS): H, Hg, Hk (design H) and P, Pg, Pk (design H with MRConfig.partial_share = 1: every batch partial;
  job field partial_share, key suffix _ps1, stream key "v41:partial_share=1.0"); the local learner of the tau source
  (PS-Oracle-BRPC-F, PS-C-BRPC-F, PS-B-BRPC-F) without suffix (H, P), with -Gate (Hg, Pg) or with -Gk4 (Hk, Pk;
  P42_LOCAL_KAPPA = 4). A local learner of another gate is refused.
- Heads (`heads_v42`, 19 per job, the same in every cell): for each gate setting g in k0, k4, kinf: loc (:tfploc:g: flat
  prior, fresh discrepancy, at every batch, nothing from history), flat (:e0.45:tfpflat:g), ref (:e0.45:tfp:g) with its
  M1 twin (:e0.45:tfp:g:M1), hall (:e0.45:tfp:hall:g: theta prior from all candidates, discrepancy from the response
  set; the all-history control of p4o / p41a, the cheapest one); and ref with its M1 twin at k2 and k8. Each has the
  spec and random position of the p41a head of its type (p41aH's in Hg and Pg), plus tf_kappa; the names carry the
  local learner's suffix after the base name (SR-B-BRPC-F-Gk4:e0.45:tfp:k4), as in heads_v41a.
- Jobs: H and P = the p41aHn jobs for seeds 10-12, Hg and Pg = the p41aH jobs, Hk and Pk = the p41aHn jobs with the
  local learner -Gk4 (checked), but for profile, version and oracle_diag off (the tables read no oracle column) and, in
  P*, partial_share: seeds 10, 11, 12 (--seeds overrides), phases reset and random, tau sources oracle, wcusum and
  bocpd: 18 jobs per profile, 108 in all; intervals, theta_ci, seg_diag.
- In P every batch is partial: alpha_t = 0.5 ** K for every batch, and the binary gate never updates theta where it
  acts. Three cases, marked in every table, answer and CSV line (item 6): the kinf heads of Pg (binary gate in the
  fuser and in the local learner; method kinf of family P) are the prior, a "prior-only floor", not a method; the kinf
  heads of P and Pk are "fuser prior-only" (the fuser never updates theta, so the recall rows hold the history prior,
  but the local learner updates theta on the rows without recall and the M1 twin mixes it); in Pg the local learner never
  updates theta, so PS, its change detection, every head's rows without recall, the M1 mixtures and the archive are
  "local learner prior-only" (the heads' fusers with K = 0 to 8 do update theta).
- S6 is left out: with 6 stratified inputs on [0, 1] every batch reaches the four quarters (checked on every batch of
  the p41aS6 streams of seeds 10-12), so alpha_t = 1 for every batch and every K gives the numbers of k0 (checked on a
  short pass: k4 and kinf equal k0 in every column but the grid diagnostics).
- Resumable as every profile: rerun the same command; a finished job (meta file with the same signature, all its files)
  is skipped (the rule compares signatures, not code); profile.json records the configuration and every launch.

**6. Summary** `calib/recall/summarize_v42.py`:

    conda run -n BRPC python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H \
        Hg=figs/recall/s02/v4.2/full/Hg Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P \
        Pg=figs/recall/s02/v4.2/full/Pg Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary

Required: --cells name=folder (one folder per cell, any number of cells) and --out (the output folder); optional:
--workers (default 4) and --allow_incomplete. Strict as summarize_v41a: profile.json; every job finished; version "v4.2
full"; the same heads and the same local gate in every job of a cell; raw rows that cover every head and the local
learner at every batch; the cells of a family (same design) with distinct local gates and the same streams;
--allow_incomplete lists what it lets through (a stream with incomplete raw rows is left out of every table, a stream
missing in a cell of its family out of every method-level line of the family). Labels from the HeadSpec fields, never from the
names: <type>@<gate> with type ref, ref:M1, flat, hall, loc and gate k0, k2, k4, k8, kinf; PS the local learner. The
local gate of a cell from its method suffix (none k0, -Gate kinf, -Gk<K> k<K>); the family from partial_share (H, P).
Metrics as summarize_v41a plus th_w90: theta_err (|E[theta] - theta*_{t-1}|, the theta MAE), th_cov90 and th_w90
(coverage and width of the central 90% theta interval), rmse_f, ls_joint, cov90 (90% predictive interval); subsets all,
rev, rev3 (revisits with n_true 2-4), first; every tau source and pooled over them. No discrepancy error: neither the
raw rows nor any earlier summary has one (the discrepancy enters through the forecast metrics only). Change-point
detection of the local learners, as summarize_s2.run_rows (the true change points before the job's last batch):
n_detected, det_within2 (share of the true change points detected within 2 batches after them), false_alarm (share of
the detections more than 2 batches from every true change point). Aggregation: per stream the mean over its batches,
per seed the mean over its streams (pooled over the tau sources: every stream of the seed, so the seeds weigh equally),
then the mean and a 95% t interval over the seeds (one seed: the mean alone, marked).
- Checks before any table (a failure stops the script, with or without --allow_incomplete, before any file is written):
  (a) stream settings: for every data stream (seed, phase, tau source) the jobs of the cells of a family have the same
  stream configuration (`stream_config`: the seed and every MRConfig field as run_job builds them from the job: design,
  phase, K, rho_s, n_segments, drift, batch size, recur, partial_share, lam and the defaults; checked equal to the
  configuration run_job passes to make_stream), the same other job fields but the profile and the local learner's gate
  suffix (sigma_eps, delay, the controller, fast_fit, ...), the same batch count T, true change points and stream summary
  of the meta file (visits, transitions, regime distances); within a cell every job has the same settings but seed,
  phase and tau source. (b) The truth: within a job every method has the local learner's truth (theta*, n_true,
  revisit, seg) at every batch, and every cell of a family has the same truth at every batch of a stream. The raw rows
  store no y or x (the meta file no hash of them): the truth columns and the stream summary stand for them. The subsets
  are defined from the truth only, so they are the same batches in every cell and for every head.
- Rows, streams and seeds (every line): a level uses the rows of the subset where the label has a finite value, a
  difference A - B the rows where both have one (nan and inf alike; a row with a value on one side only is
  "unmatched"); a stream without such a row is dropped from the line, a seed without such a stream too. Every line
  reports n_seeds, seeds, seeds_missing (seeds of its group without a value), n_rows, n_rows_dropped (rows of the subset
  not used; the first batch of a stream has no theta_err, th_cov90 or th_w90), n_unmatched, n_streams and
  n_streams_dropped (v42_tables.csv; answers.csv; the tables: per value column "n seeds", "rows dropped (unmatched)",
  "streams dropped"). A line with a value but without every seed of its group is flagged ("!seeds (missing ...)" in the
  tables, "SEEDS DIFFER" in the answers, listed in checks.md); a line without any value reads "no defined value"; the
  header says "SEEDS DIFFER between the groups" when the cells and method levels do not have the same seeds.
  Detection: one value per stream (undefined: false_alarm without detections, det_within2 without true change points
  before T); a difference needs both values (else the stream is dropped; unmatched when one side has a value).
- Prior-only notes (family P; item 5): "prior-only floor", "fuser prior-only", "local learner prior-only" per label, and
  per side of a difference ("ref@kinf: prior-only floor"), in the column note of v42_tables.csv and answers.csv, as tags
  in every table, and in the detection lines.
- Method level (method.md, answers.md first): per family, method <type>@K = head <type>@K of the cell with the local gate
  K, PS@K = that cell's local learner; levels; differences A - B (k4 - kinf, k4 - k0, kinf - k0 for ref, ref:M1, PS,
  flat, hall, loc; ref - loc, ref - flat, ref - hall at each K) paired across the cells by stream and batch, no common
  random numbers; the detection metrics per tau source (wcusum, bocpd) and their differences.
- Fuser gate only (gate.md; within a cell, labelled "fuser gate only (local learner: <g>)"): ref@k4 - ref@kinf, ref@k4 -
  ref@k0, ref@kinf - ref@k0, ref@k8 - ref@k4, ref@k2 - ref@k4 (and the M1 twins), ref - loc / flat / hall at each K, and
  as context the controls across K: the same stream, local learner, change points, archive and random numbers, only the
  head's theta likelihood differs. Rows without recall and the M1 mixtures carry the cell's local learner and archive,
  so rmse_f, ls_joint, cov90 and every M1 line are marked "not method-level".
- Never pooled: no line pools two cells, and the families H and P are never pooled with each other (in P the binary gate
  never updates theta where it acts, so pooling would make "K = 4 better than kinf" by construction).
- Coverage (th_cov90, cov90) against the nominal 0.9 (the answer gives both levels), not called by the sign.
- Files (in --out, written only after every check passed): method.md, gate.md, levels.md (per cell, columns = cells),
  differences.md (within-cell pairs), answers.md and answers.csv (section, family, cells, question, pair, metric,
  subset, mean, lo, hi, n_seeds, seeds, seeds_missing, n_rows, n_rows_dropped, n_unmatched, n_streams,
  n_streams_dropped, value, call, note: method level first, then fuser gate only; theta_err all and rev3, rmse_f,
  th_cov90 and cov90 all), checks.md and checks.csv (per stream: recall on the same rows and the same search steps at
  every gate setting within a cell, 0 expected; the cross-cell stream checks, all 0 since a difference stops the
  script; the lines with missing seeds and with unmatched rows), runtime.md (wall, local learner, fuser per K, per
  head), v42_tables.csv (every line with its counts and note), v42_streams.csv.gz (per stream and line: sum, rows used,
  dropped, unmatched).

**7. Checks** (`conda run -n BRPC python -m calib.recall.test_recall_v42f`, about 3-4 min; test_recall_v4, test_recall_v4o,
test_recall_v41a, test_recall_v41g, test_theta_gate_v42, test_theta_fuse_pf, test_theta_fuse, test_quick_theta_screen,
test_tf_report and calib.test_multidim_y pass unchanged):
- options and runner: accepted and refused tf_kappa values and heads (also by run_pass), retrieval keys, fuser keys,
  grid_matches, kappa_tag; the suffix -Gk<K> (item 3: tgate_suffix and split_tgate inverse on fixed, random values and
  random texts, the refusals and their messages; method_meta and build_cfg equal those of -Gate but for the kappa;
  check_theta_gate_kappa and build_cfg refuse bool, text, nan and negative values; every earlier local method name
  without it); validate_v42f_local (also by run_pass); the 1020 heads
  of the p4, p4o and p41a profiles have tf_kappa None, no "v42f" in their retrieval key, no tf_kappa in their signature;
  the heads of the six p42 profiles (spec of the p41a head of the type plus tf_kappa, the local suffix in the names;
  share keys) and jobs (item 5); a local learner of another gate refused in every cell;
- defaults bit-identical: sha256 digests pinned with the code before v4.2 full: the job keys and signatures of every
  job of the p4, p4o and p41a profiles, and short runs through run_job (100 batches, 64 particles) of one job each of
  p41aH, p41aS6 and p41aHn (raw, retrieval, label and pfdiag rows, and the whole meta file but its run-time fields, in
  its key order: job, signature, stream, detected change points, heads; numpy 2.4.6, scipy 1.17.1, torch 2.13.0+cpu,
  pandas 3.0.3, skipped with a note under other versions); the heads of those meta files carry every field but
  tf_kappa, in field order (any versions);
- the tempered local learner: one particle filter step with a fixed log-likelihood on batches reaching 2, 3 and 4
  quarters (K = inf = -Gate and K = 0 = no gate in every output and the state; K = 4 on two quarters: weights from
  0.0625 * loglik, the untempered evidence; alpha per batch; the full step on four quarters at every K; K without
  theta_gate_x refused; negative, nan, bool and text K refused; K = 1075, 1e6, 1e300 = the binary gate bit for bit, 1074
  still tempered; log-likelihoods with -inf entries: no nan anywhere, weight 0 for those particles under K = 4, a huge K =
  the binary gate, K = 0 = no gate); passes without heads of PS-Oracle, PS-C and PS-B (design H, 100 batches): -Gkinf = -Gate and
  -Gk0 = the learner without suffix in every column and the change points, -Gk4 different from both;
- short real stream (design H, K = 5, 120 batches, 64 particles), the four head types and the M1 twin at K None, 0, 4,
  inf: item 4's identities within a pass, the generators' end states, the same search steps and recall rows at every K
  (in a pass without the gate and in one with it), K = 4 and inf differ from 0 on recall rows while the hard heads
  equal each other on the rows without recall, the grid diagnostics only where the likelihoods agree; across the passes
  with the patched stream number, the fuser histories and the hard heads' theta on every recall row at K = 0, 4, inf;
- profile identities through run_job (item 4);
- S6 and the quarters: every batch of the p41aS6 streams of seeds 10-12 reaches 4 quarters, those of p42H 2 or 4 and of
  p42P 2 (alpha_t = 0.5 ** K); on an S6 pass K = 4 and inf equal K = 0;
- runner: a p42Pk job through main (40 batches): files, meta (version, partial_share, the local learner -Gk4, heads with
  tf_kappa and the suffix, a fuser per K), every batch partial, profile.json, and a second launch skips the finished job;
- summarize_v42 on synthetic folders of the six cells (the jobs of the six profiles) with known effects of the head's
  gate, the head type and the cell's local learner: the method-level differences carry the cell's effect and the
  fuser-gate-only ones do not; no pooled line; the three prior-only notes per cell, method level, CSV, tables, answers
  and detection lines; the detection metrics; coverage against 0.9; pooling over the tau sources weighs the seeds
  (streams of one seed with different effects and every seed the same mean give an interval of width 0); the counts of
  every line (the first batch without theta_err dropped); a gate check that is not 0 is reported; checks before any
  table: stream_config equals the configuration run_job passes to make_stream (p42H, p42P, a job with lam), the jobs of
  the six profiles pass the within-cell and cross-cell checks, and the script stops with nothing written for cells of a
  family with another lam, K, n_segments or sigma_eps, another theta* in one stream of one cell, another truth for one
  method of a job, and a job of a cell with another lam; nan and inf values on one side (unmatched rows), a head without
  values for one seed (flagged, n seeds per column) and a stream without detections (false_alarm undefined: dropped,
  unmatched at method level), every count and mean by hand; it stops on a folder without profile.json, a missing
  file, another version, a missing head, raw rows with a gap, two cells of a family with the same local gate, a
  stream missing in a cell of the family and a malformed local suffix, and --allow_incomplete lists them.

**8. Real streams** (seed 10, 1024 particles; one seed and one stream per cell: no interval, indications only).
- Existing profiles unchanged: 400-batch prefixes of p41aH (random, oracle) and p41aS6 (reset, bocpd) run with the code
  before and after this change: every raw, retrieval, label and pfdiag file identical, and the same meta key, job,
  signature and change points.
- 400-batch prefixes (reset, oracle; 85-101 s per stream with four processes at a time), method level, K = 0 / 4 / inf
  (the cells H / Hk / Hg and P / Pk / Pg; * prior-only floor, ** local learner prior-only):

| family, head | theta_err all | theta_err rev3 | rmse_f all | th_cov90 all |
|---|---|---|---|---|
| H, PS | 0.139 / 0.046 / 0.047 | 0.163 / 0.075 / 0.131 | 0.325 / 0.299 / 0.268 | 0.82 / 0.97 / 0.99 |
| H, ref | 0.089 / 0.028 / 0.026 | 0.075 / 0.023 / 0.034 | 0.313 / 0.298 / 0.280 | 0.78 / 0.97 / 0.99 |
| H, ref:M1 | 0.125 / 0.037 / 0.037 | 0.141 / 0.054 / 0.084 | 0.295 / 0.270 / 0.252 | 0.83 / 0.97 / 1.00 |
| H, loc | 0.100 / 0.035 / 0.044 | 0.104 / 0.110 / 0.131 | 0.322 / 0.291 / 0.267 | 0.74 / 0.99 / 1.00 |
| P, PS | 0.217 / 0.116 / 0.325** | 0.306 / 0.189 / 0.335** | 0.400 / 0.333 / 0.279** | 0.55 / 0.76 / 1.00** |
| P, ref | 0.187 / 0.097 / 0.330* | 0.230 / 0.134 / 0.332* | 0.385 / 0.299 / 0.241* | 0.44 / 0.83 / 1.00* |

  Fuser gate only, ref at K = 0 / 2 / 4 / 8 / inf, theta_err all: H 0.089 / 0.051 / 0.040 / 0.040 / 0.040, Hg 0.074 /
  0.037 / 0.026 / 0.026 / 0.026, Hk 0.076 / 0.041 / 0.028 / 0.028 / 0.028, P 0.187 / 0.147 / 0.116 / 0.109 / 0.238
  (fuser prior-only), Pg (every line local learner prior-only) 0.272 / 0.230 / 0.198 / 0.192 / 0.330 (prior-only
  floor), Pk 0.159 / 0.124 / 0.097 / 0.091 / 0.223 (fuser prior-only). Every check 0 (search steps and recall rows at
  every K within a cell, the same stream settings and truth across the cells); no unmatched row and no line with missing
  seeds (the summary with the checks of item 6 gives the same values as before them, to 3e-15).
- Full length (T = 1134; random, bocpd; H, Hg, Hk, P, Pk), method level, K = 0 / 4 / inf: H ref theta_err all 0.108 /
  0.039 / 0.037, rev3 0.112 / 0.072 / 0.078, rmse_f all 0.240 / 0.206 / 0.200, th_cov90 0.77 / 0.96 / 0.96; PS theta_err
  all 0.140 / 0.056 / 0.060; detection (79 true change points): n_detected 168 / 132 / 141, det_within2 0.886 / 0.772 /
  0.873, false_alarm 0.446 / 0.402 / 0.397. P (K = 0 / 4): ref theta_err all 0.231 / 0.096, rev3 0.218 / 0.140, rmse_f
  all 0.399 / 0.304; PS 0.373 / 0.185; n_detected 221 / 183, det_within2 0.835 / 0.785, false_alarm 0.584 / 0.590.
- Time (full length, three or four processes at a time): per stream (random, bocpd) H 376 s, Hg 390 s, Hk 384 s, P 336
  s, Pk 354 s; (reset, oracle) H 339 s; in each the local learner 5 s (oracle) to 26 s, each of the five fusers 12-14 s, each ref,
  flat or hall head 18-27 s, each loc 4-7 s, each M1 twin about 1 s; peak memory 0.71-0.76 GB per process. 18 jobs per
  profile with 6 workers: three rounds of about 6-7 min, about 20-25 min per profile, 2-2.5 h for the six profiles
  (more on a loaded machine; 6 workers need about 4.6 GB of memory).

**9. Commands** (repository root, bash; the H cells first, then the P cells):

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
    conda run -n BRPC python -m calib.recall.test_recall_v42f                       # checks, about 3-4 min
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42H --workers 6    # seeds 10-12, 18 jobs each
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Hg --workers 6
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Hk --workers 6
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42P --workers 6
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Pg --workers 6
    conda run -n BRPC python -m calib.run_recall_multiregime --profile p42Pk --workers 6
    # resume after an interruption: the same command again (finished jobs are skipped)
    conda run -n BRPC python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H \
        Hg=figs/recall/s02/v4.2/full/Hg Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P \
        Pg=figs/recall/s02/v4.2/full/Pg Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary

Runner (`calib.run_recall_multiregime`): --profile is required (here p42H, p42Hg, p42Hk, p42P, p42Pg or p42Pk);
optional --workers N (default 8), --seeds S ... (default 10 11 12), --out_dir DIR (default
figs/recall/s02/v4.2/full/<cell>), --tuned FILE (default figs/recall/s02/v4.1/tuned_v41a.json), --limit N (the first N
jobs only), --no_fast_fit (the repository's hyperparameter fit), --no_share_learners, --lam LAM (MRConfig.lam; job
field and key suffix _lam<LAM>; the summary refuses cells of a family with different lam) and --allow_config_change
(resume into a folder whose profile.json has another configuration). Outputs per job in the profile's folder: raw/,
retr/, labels/, pfdiag/ (<job key>.csv.gz), meta/<job key>.json (written last: a finished job), errors/ for a failed
job, and profile.json (configuration, job list, every launch). Summary: item 6 (flags and files).

**Limits.** The method-level differences compare cells: the same data streams (checked), but other local learners,
change points and random numbers (no common random numbers); the within-cell contrasts are clean but fuser gate only.
The tempered local learner tempers the theta weights only; its discrepancy, hyperparameters and detectors follow
through the state (item 3), as with the binary gate. In P the kinf method is a prior-only floor, the kinf heads of P
and Pk are fuser prior-only and every line of Pg is local learner prior-only (item 5). The stream check compares the
stream configuration, the truth columns and the stream summary, not y or x (not stored). No discrepancy-error metric. K = 2 and 8 only for ref and its M1 twin, and in the heads only (the
local learner at K = 4). The pinned run digests depend on the numpy, scipy, torch and pandas versions (and the
platform's floating point); under other versions only the job signatures and the version-independent identities are
checked. Item 8 is one seed: no interval; seeds 10-12 (three tau sources, two phases) are the evidence.

### v4.3 screen (2026-12-13): likelihood weights from the partial-projection bias in the fast screen

One opt-in question about the theta side of the particle fused head, asked through the fast screen (sections "v4.1
fast screen", "v4.2 screen"): replace the fixed tempering alpha_t = (q_t / 4) ** K of a batch that misses a quarter by
a weight derived from the bias that a partial input interval puts into theta. Not a new method: no head, profile or full
run uses it. Code: `calib/recall/alpha_rules.py` (new: rules, discrepancy estimates, running theta estimate),
`calib/recall/quick_theta_screen.py` (--kappa <rule>, reports), `calib/recall/summarize_v43.py` (new: sweep tables),
checks `calib/recall/test_alpha_rules_v43.py` (new). The fuser is unchanged: every rule passes alpha_t with the batch
(`ParticleThetaFuser(kappa="given")`, section "v4.2 screen", item 1). A screen run without a rule computes, prints and
writes exactly what it did before (item 8). The repository's guardrail keeps PF weighting discrepancy-free unless a
change explicitly introduces and documents another design: these rules weight the screen's fuser by discrepancy
estimates, this section is that documentation, and the design stays in the screen.

Two rounds. The first defined the rules and swept them (item 9, first round). After two reviews the second round
corrected the weight formula for the fuser's likelihood scale (item 1; new rules alpha-opt-*), stated and tested what
every weight reads (item 3), corrected the claims about the pair estimate of tau^2 and added a robust variant (item 6),
added a finer projection for a quadrature limit (item 6), made the summary tool stricter (item 7) and swept the new
rules on the same streams (item 9, second round). Every first-round rule gives the numbers it gave before (item 8).

**1. Model and weight.** A batch on the input interval I (inputs x_1..x_n): y = y_sim(x, theta*) + delta(x) + eps,
eps ~ N(0, sigma^2), sigma = 0.2, theta* the batch's full-interval L2 projection, so <g, delta>_[0,1] = 0 with
g(x) = d y_sim / d theta = 5 x cos(5 theta* x). The fuser weights batch t by exp(-alpha_t SSE_t(theta) / (2 s_t^2))
with its batch scale s_t^2 = max(sigma_eps^2, min over its theta grid of SSE_t / n) (`alpha_rules.batch_s2`;
sigma_eps = 0.2 is a setting of the fuser and equals sigma in these streams), not with sigma^2. Linearised, the
batch's least-squares estimate is theta* + b_I + e and the tempered likelihood is normal with precision
lambda = alpha G_I / s_t^2, where

    b_I = sum_i g(x_i) delta(x_i) / G_I,    e ~ N(0, sigma^2 / G_I),    G_I = sum_i g(x_i)^2.

With a calibrated prior N(theta* + e_0, 1 / P_0) (e_0 of variance 1 / P_0, independent of e) the posterior mean has
the mean squared error (P_0 + lambda^2 (b_I^2 + sigma^2 / G_I)) / (P_0 + lambda)^2, smallest at
lambda = G_I / (sigma^2 + G_I b_I^2) for every P_0, so

    alpha* = min(1, s_t^2 / (sigma^2 + G_I b_I^2))    (a random bias of second moment tau_I^2: tau_I^2 for b_I^2)

(`alpha_rules.alpha_opt`; the fuser's weights do not exceed 1). The first-round rules use alpha = 1 / (1 + J_I tau_I^2)
with J_I = G_I / s_t^2 (online rules), G_I / 0.2^2 (bias oracles) or G_I / sigma_eps^2 (-s0 variants); that is alpha*
only where s_t^2 = sigma^2. As s_t^2 >= sigma^2, the online form with J on s_t^2 is at most alpha*, and
alpha-bias-oracle's sigma^2 / (sigma^2 + G_I b_I^2) is sigma^2 / s_t^2 times the uncapped alpha* with the true bias:
where s_t^2 / sigma^2 is large (over the batches that miss a quarter, per-stream means 5.0 to 7.5 in design H and 6.5 to
9.0 in pw75; Table E of item 9 has their means) its weight is that many times smaller than the uncapped alpha*. The room
the first-round oracles show (their gain over K = 4) is therefore the room of that stronger tempering, not the room of
the derived optimum; alpha-opt-oracle measures the latter. The derivation assumes the linear model, a calibrated prior
and a fixed s_t^2. The screen's prior is the filtered law of earlier tempered batches and need not be calibrated (with
prior error variance V_0 the optimum is lambda = P_0 V_0 / (b_I^2 + sigma^2 / G_I)), and s_t^2 depends on the batch's
responses. A simulation of the linear model checks the formula (item 8). It is also a one-batch optimum: batches of one
regime and interval type have nearly the same bias, and the filter adds their likelihoods; with n batches of one bias
b_I (and the same G_I) the same algebra gives the per-batch optimum min(1, s_t^2 / (sigma^2 + n G_I b_I^2)): where the
bias dominates the noise, a bias shared by n batches calls for an n times smaller weight. No rule uses n (item 9
compares the one-batch optimum with the stronger first-round weights).

Inner products <u, v>_I are means over the points of XQ (100 midpoints of [0, 1], 25 per quarter) inside I. Online, I
is the union of the quarters the batch's inputs reach (the gate's rule); a batch that reaches all four quarters has
alpha = 1 under every rule. Biases of intervals that together cover [0, 1] with information in proportion to
<g, g>_I cancel in a pooled fit (sum_I J_I b_I = 0).

**2. Rules** (`--kappa <rule>`, also `--grid kappa=...`; registry `alpha_rules.RULES`). ORACLE = reads the truth
(flagged like the alpha-oracle: stream line "(ORACLE alphas)", [ORACLE] rows, grid JSON "oracle"); online = data,
inputs and closed segments only (item 3). First round:

- alpha-bias-oracle (ORACLE): b_I = theta*_I - theta* (`multiregime.projection_bias`, the exact projection of the
  batch's true curve on its design interval [lo, hi], 401 points), J_I = sum_i g(x_i; theta*)^2 / 0.2^2;
  alpha = 1 / (1 + J_I b_I^2); batches on [0, 1]: 1.
- alpha-bias-oracle-lin (ORACLE): the same J with the linearised b_I = <g, delta>_I / <g, g>_I - <g, delta> / <g, g>
  (true delta = noiseless curve - y_sim(., theta*), g at theta*, XQ points inside [lo, hi]; the second term is the
  full-interval part, 0 up to the theta grid).
- alpha-bias-oracle-lin-s2 (ORACLE diagnostic): alpha-bias-oracle-lin with J on the fuser's batch scale s_t^2.
- alpha-pop (online): alpha_t = 1 / (1 + J_t tau_t^2), J_t = sum_i g(x_i; theta_cur(t))^2 / s_t^2, theta_cur(t) the
  running estimate (item 5); tau_t^2 = the pair estimate (item 6) over the history of
  b_t(a) = <g, d_a>_I / <g, g>_I - <g, d_a> / <g, g>, the linearised bias that batch t's interval I would have under
  the discrepancy estimate d_a of historical batch a (item 4), re-projected so that <g, d_a>_[0,1] = 0, g at
  theta_cur(t).
- alpha-pop-raw (online control): tau_t^2 = the mean over the history of b_t(a)^2 (the raw second moment).
- alpha-pop-exact (online; chosen post hoc, after the seed-1000 look at pw25, item 9): alpha-pop's J_t, theta_cur(t)
  and pair estimate with the exact, non-linearised bias of the historical curve: b_I(a) = theta_I(f_a) -
  theta_[0,1](f_a), f_a = y_sim(., theta_hat_a) + d_a on XQ (d_a before the re-projection; for a batch that reaches all
  four quarters f_a is its own mean curve), theta_I(f) = the argmin over the oracle's grid THG (3001 points on [0, 3])
  of the sum over the points of XQ in I of (f - y_sim(., theta))^2. b does not use theta_cur.
- alpha-match (online): the stored alphas (history fuser, query filters without a match) are alpha-pop's. At a query
  (window tau..t) with a match of the grid rule (retained entrances a, weights q_a), every window batch s that misses a
  quarter gets alpha_s = 1 / (1 + J_s tau_s^2) in every filter of that query (each source's and the local one),
  tau_s^2 = sum_a q_a b_s(h_a) b_s(h'_a) / sum_a q_a over the entrances whose aligned batch h_a = a + (s - tau) and
  its neighbour h'_a (h_a + 1 in its closed segment, else h_a - 1) have estimates. No match, or no such pair: the
  stored alpha_s.
- alpha-cum (online): stored alphas as alpha-pop. At every query one common alpha for the window's batches P that miss
  a quarter: alpha = 1 / (1 + J_U tau_U^2), J_U = sum_{s in P} J_s, tau_U^2 = the pair estimate of the pooled bias
  b_U(a) = sum_{s in P} J_s b_s(a) / J_U (the bias of the pooled weighted least-squares fit over P).
- alpha-pop-s0, alpha-match-s0, alpha-pop-exact-s0 (online): alpha-pop / alpha-match / alpha-pop-exact with J on the
  fuser's noise floor sigma_eps^2 instead of s_t^2.
- alpha-pop-oracle-tau (ORACLE diagnostic): alpha-pop's formula, theta_cur and J with tau_I^2 = the true second moment
  of the linearised b_I over every batch of the stream (each with its own regime, phase, theta*, g and delta), per
  interval type (quarter set).
- alpha-pop-oracle-tau-exact (ORACLE diagnostic): the same with the exact theta*_I - theta* (projection on the hull of
  the quarters, 401 points).

Second round (new labels):

- alpha-opt-oracle (ORACLE): alpha* with the true bias, min(1, s_t^2 / (0.2^2 + G_I b_I^2)), alpha-bias-oracle's b_I,
  G_I = sum_i g(x_i; theta*)^2.
- alpha-opt-oracle-tau (ORACLE diagnostic): min(1, s_t^2 / (sigma_eps^2 + G_t tau_I^2)), G_t at theta_cur(t),
  tau_I^2 alpha-pop-oracle-tau-exact's (true per-type second moment of the exact bias).
- alpha-opt (online): min(1, s_t^2 / (sigma_eps^2 + G_t tau_t^2)) with alpha-pop's G_t, s_t^2 and tau_t^2.
- alpha-opt-exact (online): alpha-opt with alpha-pop-exact's tau_t^2.
- alpha-pop-exact-rob, alpha-opt-exact-rob (online): alpha-pop-exact / alpha-opt-exact with
  tau_t^2 = max(pair estimate, m2 - nu) (item 6).
- alpha-pop-exact-fine (online): alpha-pop-exact on XF (400 midpoints of [0, 1], 100 per quarter) instead of XQ: the
  mean curves evaluated exactly on XF, the patching and the argmin on XF (item 6).

Fallback: a rule with a pair estimate needs an adjacent pair of historical rows (two neighbouring batches of one closed
segment, both with an estimate), alpha-pop-raw one row. Without it (the first segment, and later segments until such a
pair exists) the online rules use alpha = (q_t / 4) ** 4 (K = 4). Every rule runs its own history fuser (closed with
its own alphas), on the random numbers of every finite K (the ungated stream number: fuser seed and per-query
generators shared; item 2 of "v4.2 screen").

**3. What each weight reads** (`alpha_rules.depends`, tested in item 8). Every engine rule computes the stored alpha_t
before batch t enters the fuser, on the segment boundaries the screen runs on (the stream's, the same for every
kappa). The parts:
- x_t: batch t's inputs (quarter mask, G_t);
- current: theta_cur(t), which reads batches tau..t - 1 of the current segment (inputs, responses, stored alphas), the
  population prior (smoothed laws of the closed segments' entrances) and the rule's own generator;
- closed: the closed segments: mean curves (each from its batch's own data) and smoothed theta (from the closed
  segments' data and stored alphas); the -rob rules also their bootstrap draws;
- y_t: batch t's own responses, through s_t^2;
- window: the query alphas of alpha-match / alpha-cum: at the query of batch t (window tau..t) the alpha of a window
  batch s < t also reads the window's later batches s + 1..t (alpha-match: the grid rule's retained set and weights at
  t; alpha-cum: J_U and b_U up to t);
- truth_t: theta*, phi, lam and the design interval [lo, hi] of batch t;
- truth_all: phi, theta* and lam of every batch of the stream, earlier and later ones.

| rule | reads |
|---|---|
| alpha-pop, alpha-pop-raw, alpha-pop-exact, alpha-pop-exact-fine | x_t, current, closed, y_t |
| alpha-opt, alpha-opt-exact, alpha-pop-exact-rob, alpha-opt-exact-rob | x_t, current, closed, y_t |
| alpha-pop-s0, alpha-pop-exact-s0 | x_t, current, closed |
| alpha-match, alpha-cum | x_t, current, closed, y_t, window |
| alpha-match-s0 | x_t, current, closed, window |
| alpha-bias-oracle, alpha-bias-oracle-lin (ORACLE) | x_t, truth_t |
| alpha-bias-oracle-lin-s2, alpha-opt-oracle (ORACLE) | x_t, truth_t, y_t |
| alpha-pop-oracle-tau, alpha-pop-oracle-tau-exact, alpha-opt-oracle-tau (ORACLE) | x_t, current, closed, y_t, truth_all |

So the stored alpha of every online rule is causal (nothing after batch t), and every online rule except the -s0
variants uses the batch's own responses via s_t^2 (the weight of a batch is a function of the data it weights). The
query alphas of alpha-match and alpha-cum are causal as of the query (nothing after t) and retrospective for the
earlier batches of the window: the weight of batch s at the query of t reads observations made after s. Neither is
truth leakage: no online rule reads theta*, phi, lam, the regime labels or list, the segment flags, the interval
labels lo / hi or the true curves.

**4. Discrepancy estimate of a historical batch.** Once segment [s, e] is closed: r_b = mu_b - y_sim(., theta_hat_b)
on XQ for every batch b of the segment, mu_b the batch's mean curve evaluated exactly on XQ from its mean-curve state
(the mean curve the search compares on its grid) and theta_hat_b its smoothed posterior mean (the rule's own history
fuser). d_a = in each quarter of [0, 1], r_b of the batch b of a's segment with the same parity of position as a that
reaches that quarter and is nearest to a (ties: the mean of the two). A batch that reaches all four quarters uses its
own residual; a batch is left out when some quarter is reached by no batch of its parity. The two curve estimates of
an adjacent pair (a, a + 1) come from disjoint batches (different parity); their residuals still share the segment's
smoothed theta (item 6). Design H, seed 1000 (reset phase; 1133 batches, 80 segments): when the last segment starts
the history holds 1117 estimates (555 their own full curve, 562 patched) and 1035 pairs.

**5. Running theta estimate (g and J of the online rules).** A bootstrap filter over the current segment with M
particles from the population prior (the all-always prior: every candidate entrance's smoothed law with equal weights,
1 - w_flat of the mass, w_flat U[0, 3]; U[0, 3] alone without history), the fuser's tempered likelihoods (the alphas
already stored) and the fuser's move, own generator (seed, stream number, tau, tag 720); theta_cur(t) = the filtered
mean after batch t - 1 (the prior mean at t = tau).

**6. The pair estimate, the robust variant and the quadrature.** Pair estimate: tau^2 = the mean over the adjacent
pairs (a, a + 1) of every closed segment of b(a) b(a + 1), clipped at 0 in the formula (a negative mean gives
alpha = 1). The first round called it a noise-corrected second moment, free of estimation noise; that holds neither for
the bias nor for the noise:
- It is a lag-one cross moment. For the true biases E[b(a) b(a + 1)] = (E b(a)^2 + E b(a + 1)^2) / 2 -
  E[(b(a) - b(a + 1))^2] / 2: the second moment only where neighbouring batches have the same bias, and less (also
  below 0) where they do not. theta* and delta move with the phase within a segment, and the exact projection jumps
  between branches of the SSE: the true curves of batches 8 and 9 of design H, seed 1000, reset phase (theta* 2.190
  and 2.194) have exact biases +0.357 and -2.194 on [0, 0.5] (the projection jumps from 2.547 to the grid edge 0), a
  negative product of two large biases.
- The parity patching makes the two curve estimates of a pair come from disjoint batches, but both residuals use the
  smoothed theta of the same segment fuser, which pools the whole segment: their errors are not independent, and
  parity does not isolate them.
- The re-projection onto g removes an error of theta_hat from the linearised bias to first order only (no
  second-order guarantee), and does nothing for the exact bias.
How often the estimate is negative and clipped: item 9, Table E ("clip"). With no discrepancy (lam = 0) the pair
estimate is centred near 0 and negative for 0.40 (exact) to 0.49 (linearised) of the batches that miss a quarter, which
is what keeps the online alphas near 1 there.

Robust variant (the -rob rules; chosen for the second round after the first round's ps100 seed-1000 failure was known,
not tuned): tau^2 = max(pair estimate, m2 - nu) with the exact biases. m2 = the mean over the history of b_I(a)^2 (the
raw second moment, which needs no two batches with the same bias); nu = the mean over the history of (b*_I(a) -
b_I(a))^2, where b*_I(a) is the exact bias of row a rebuilt from bootstrap curves: for every batch b, data mu_b(x_b) +
sigma_eps z (z standard normal from its own generator: seed, stream number, tag 721, b), the mean curve refitted with
the screen's mean-curve fit and evaluated on XQ, the row built with the same theta_hat and patch sources. nu estimates
the part of m2 that is estimation noise of the curves; with theta_hat held fixed it leaves out the noise of the smoothed
theta, and the bootstrap's white noise around the fitted curve need not reproduce the fit's real error, so m2 - nu is
approximate too. Taking the larger of two estimates leans to smaller alphas: with no discrepancy (lam = 0; design H,
seed 3, 5 regimes, 16 segments, 32 particles, the stream of the checks) alpha-pop-exact-rob has mean alpha 0.907 (median
0.95, minimum 0.32) against 0.961 (0.992, 0.59) for alpha-pop-exact; there nu has mean 0.015, m2 - nu mean -0.013, and
m2 - nu exceeds the pair estimate in 38% of the batches.

Quadrature. The exact rules' theta_I(f) is an argmin of a sum over the 25 points of XQ in each quarter, a quadrature of
the interval projection; where two branches of the SSE have nearly equal minima it can pick the other branch than a
fine grid. Regression case (checked in item 8): the true curve of batch 31 of the stream of seed 3 with 5 regimes and
5 segments (reset phase; theta* 1.552) projected on [0.75, 1] gives theta_I - theta* = +1.400 on XQ (and with 40 or 50
points per quarter; the two minima differ by 0.4% there) and -0.043 with 75 to 2000 points per quarter and in
theta_star_interval. alpha-pop-exact-fine (XF, 100 points per quarter) gives -0.043. A finer grid moves the problem to
closer ties, it does not remove it. The oracles project on 401 points per interval (theta_star_interval) and do not
use XQ. The first-round labels keep XQ (their numbers are pinned).

**7. Reports and the summary tool.** The stream line adds the alpha distribution of the batches that miss a quarter
(quartiles, minimum, mean by interval type), for the engine rules the fallback count and history size, for the rules
with a pair estimate the share of batches whose estimate is negative ("pair estimate < 0 (clipped) at ... of ...
batches"), for the -rob rules how often m2 - nu is the larger, for alpha-match / alpha-cum the quartiles of the alphas
their query filters use, the share of queries with a match ("query alphas at ... of queries") and the share of window
weights the rule actually changed (a query alpha that differs from the stored one). The JSON stream entry "alpha" holds
these (with tau^2, J, s_t^2 / sigma_eps^2 for the alpha-opt rules, the running estimate's mean absolute error against
theta* (evaluation only) and, for the oracle-tau rules, the true tau^2 per type). JSON version "v4.3 screen" and config
v43 / alpha_rule when a run uses a rule.

The summary tool,

    conda run -n BRPC python -m calib.recall.summarize_v43 DIR [--add DIR2 ..] [--source P] [--ref K] [--seeds S ..] \
        [--out D] [--name N]

reads DIR/jobs.txt (lines "name|options[|...]") and DIR/<name>.json of each condition and writes DIR/summary.txt and
DIR/summary.json (--out / --name: another folder or stem). Per condition and kappa row: the source's (--source,
default distance) MAE over all queries, first visits and revisits, cov90 and width, means over seeds of the finite
per-seed values ("(n=...)" where fewer seeds have one); the paired difference against --ref (default 4) over the seeds
where both values are finite, its mean and paired 95% t interval (none with fewer than 3 such seeds; not corrected for
multiplicity; the count of intervals is printed); the alpha statistics (means over the streams of the per-stream
numbers). A row is [ORACLE] when its kappa or the source reads the truth. --add merges sweeps run later on the same
conditions: every file of a condition must have the same stream configuration (seeds, phases, MRConfig options,
design, particles, horizon, tuned settings) and the source, and a kappa row present in two folders must have the same
values (the rules share the random numbers); otherwise the tool stops with an error. An identical duplicate takes its
alpha statistics from the later folder. The JSON has no NaN (null).

**8. Unchanged outputs and checks** (`conda run -n BRPC python -m calib.recall.test_alpha_rules_v43`, 2 to 3 min):
- a screen run without a rule computes, prints and writes exactly what v4.2 did: sha256 of the JSON of `--grid
  kappa=0,4,inf` (32 particles) and of `--grid kappa=0,4,inf,alpha-oracle --steps` (16 particles), pinned with the
  code before v4.3 (numpy 2.4.6, scipy 1.17.1); test_theta_gate_v42 (its 8 pinned digests) and test_quick_theta_screen
  pass unchanged;
- every first-round rule gives the numbers of the first round: 18 digests of stored alphas, query alphas and every
  query's estimates and intervals (13 rules on one stream, 5 on a second one with quarter-width random-phase batches),
  computed with the first round's code;
- formula: alpha_opt's limits; on a grid of alpha the closed-form mean squared error of the tempered posterior mean is
  smallest at alpha_opt for 9 settings of (s^2, sigma^2, G, b) and prior precisions 0.5, 10, 300 (and at
  1 / (1 + J b^2) when s^2 = sigma^2); a simulation of the linear model (20 inputs, 40000 draws of prior error and
  noise, 200 values of alpha, five settings with s^2 = 0.04 to 0.25, sigma^2 = 0.04) agrees with the closed form within
  3%, has its minimum at alpha* (within 0.5%), and 1 / (1 + J b^2) with J on s^2 is worse where the closed form says it
  is by more than 2% (mean squared error ratios 1.105 and 1.07); the linearised bias is the Gauss-Newton step of the
  batch's fit and 0 on [0, 1] after the re-projection; the pooled bias of [0, 0.5] and [0.5, 1] with J proportional to
  <g, g>_I is 0; fallback = K = 4; batch_s2 = the scale the fuser stores; alpha-bias-oracle-lin-s2 and alpha-opt-oracle
  recomputed from their parts; the linearised oracle bias against the exact projection bias at lam = 0.1 (median
  relative difference 3.5%, asserted below 10%); the exact bias equals a brute-force argmin of the SSE on XQ and on XF
  (rows added in two steps, as when segments close) and is 0 for simulator curves on the grid;
- quadrature: the regression case of item 6;
- lam = 0: every online rule's mean alpha above 0.95 and median above 0.99 (the -rob rules: above 0.85 and 0.9), the
  raw control below 0.9; every oracle rule gives alpha = 1 exactly;
- ORACLE flags: the oracle rules (and only they) are marked in the stream line, the grid headers and rows and the grid
  JSON; depends() of every rule;
- isolation: another truth (theta*, regime labels, true curves, phi, phases), another cfg.lam (stream number held),
  other interval labels lo / hi, other segment flags and another regime list, with the data unchanged, change no
  stored alpha, no query alpha and no estimate or interval of any online rule; the oracle rules change exactly where
  depends() says (truth_t: truth, lam, lo / hi; truth_all: truth, lam);
- causality: other responses, or other inputs, for every batch after t0 (mid-segment) change no stored alpha of
  batches <= t0 and no query of t <= t0 for any rule; the responses of one batch t1 change the stored alpha of t1 for
  exactly the rules whose depends() has y_t, nothing before t1, and for alpha-match / alpha-cum query alphas of earlier
  window batches at queries >= t1 (retrospective);
- the engine on a real stream: perturbing the mean curves of the odd positions of a closed segment changes only the
  estimates of odd positions (parity split); full batches use their own residual; pairs are (a, a + 1); alpha-match and
  alpha-cum query alphas recomputed by hand for every window; the changed count is the count of query alphas that differ
  from the stored ones; the query fuser (view) equals a fuser built from scratch with the same alphas; alpha-opt and the
  -rob tau^2 recomputed from their parts; the bootstrap curves are refits of mean curve plus noise from their own
  generator, and only the bootstrap rows depend on them; the clip count; the first segment has K = 4's alphas and the
  stream number of every finite K;
- command line: labels read back, an unknown rule, a rule given twice and --gate with a rule are refused; JSON version
  and config fields only with a rule; the clip share in the stream line; the independent-stream sources under an
  engine rule;
- summarize_v43 on synthetic files: oracle rows and oracle sources flagged, means and differences over the finite values
  with their counts, no NaN in the JSON, another stream configuration or a differing duplicate row refused.

**9. Results** (1024 particles, both phases, source distance; seeds 1000-1002, each seed pooling its two phases;
`figs/recall/s02/v4.3/screen3/summary_r2.txt`, which merges the first round's runs (`screen3`, `screen3x`) with the
second round's (`screen3r`: the new rules and kappa 4 again; `screen3q`: alpha-match and alpha-cum again;
`screen3p`: alpha-pop and alpha-pop-exact again). Every repeated row is identical to the first run's (the summary tool
checks it), so all rules share the random numbers. Seed 1000 alone, the first look at H, pw75 and pw25:
`screen1/summary.txt`. Conditions: H (design H), pw75 / pw25 (partial_width 0.75 / 0.25), lam0 (no discrepancy),
wide (b0 in [3.5, 11.5]), ps100 (every batch partial), ps100pw75 (every batch partial, width 0.75). Seeds 1000-1002
are among the validation seeds on which the fuser's settings were tuned, the first round's -s0, -lin-s2 and
alpha-pop-exact rules were added after a look at seed 1000, and the second round's rules after the first round's
results: every number below is exploratory. In Tables C and D alpha-match and alpha-cum show the stored alphas, which
are alpha-pop's (their own apply in the query filters).

Table A1: MAE all of distance, mean over seeds 1000-1002 ((r2): second round)

| kappa | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.161 | 0.051 | 0.398 | 0.020 | 0.200 | 0.232 | 0.095 |
| 4 | 0.040 | 0.032 | 0.057 | 0.022 | 0.047 | 0.079 | 0.053 |
| 8 | 0.045 | 0.030 | 0.058 | 0.025 | 0.053 | 0.147 | 0.049 |
| inf | 0.048 | 0.041 | 0.057 | 0.027 | 0.056 | 0.326 | 0.325 |
| alpha-oracle:0.05 (ORACLE) | 0.036 | 0.022 | 0.056 | 0.020 | 0.037 | 0.060 | 0.026 |
| alpha-bias-oracle (ORACLE) | 0.032 | 0.022 | 0.052 | 0.020 | 0.033 | 0.043 | 0.024 |
| alpha-bias-oracle-lin (ORACLE) | 0.033 | 0.022 | 0.287 | 0.020 | 0.035 | 0.048 | 0.024 |
| alpha-bias-oracle-lin-s2 (ORACLE) | 0.041 | 0.026 | 0.285 | 0.020 | 0.040 | 0.058 | 0.033 |
| alpha-pop-oracle-tau (ORACLE) | 0.035 | 0.024 | 0.206 | 0.020 | 0.038 | 0.054 | 0.033 |
| alpha-pop-oracle-tau-exact (ORACLE) | 0.033 | 0.023 | 0.056 | 0.020 | 0.034 | 0.049 | 0.029 |
| alpha-opt-oracle (ORACLE) (r2) | 0.036 | 0.026 | 0.052 | 0.020 | 0.035 | 0.049 | 0.037 |
| alpha-opt-oracle-tau (ORACLE) (r2) | 0.034 | 0.024 | 0.057 | 0.020 | 0.034 | 0.049 | 0.030 |
| alpha-pop | 0.041 | 0.028 | 0.277 | 0.020 | 0.044 | 0.062 | 0.041 |
| alpha-pop-s0 | 0.036 | 0.023 | 0.275 | 0.020 | 0.041 | 0.056 | 0.028 |
| alpha-pop-exact | 0.038 | 0.030 | 0.059 | 0.020 | 0.035 | 0.065 | 0.039 |
| alpha-pop-exact-s0 | 0.044 | 0.031 | 0.059 | 0.020 | 0.035 | 0.090 | 0.038 |
| alpha-match | 0.047 | 0.029 | 0.284 | 0.020 | 0.048 | 0.063 | 0.041 |
| alpha-match-s0 | 0.040 | 0.024 | 0.280 | 0.020 | 0.043 | 0.056 | 0.029 |
| alpha-cum | 0.042 | 0.030 | 0.267 | 0.020 | 0.048 | 0.077 | 0.044 |
| alpha-pop-raw | 0.039 | 0.028 | 0.268 | 0.020 | 0.043 | 0.062 | 0.041 |
| alpha-opt (r2) | 0.044 | 0.034 | 0.285 | 0.020 | 0.046 | 0.066 | 0.048 |
| alpha-opt-exact (r2) | 0.041 | 0.029 | 0.059 | 0.020 | 0.035 | 0.063 | 0.041 |
| alpha-opt-exact-rob (r2) | 0.040 | 0.031 | 0.060 | 0.020 | 0.036 | 0.050 | 0.041 |
| alpha-pop-exact-rob (r2) | 0.040 | 0.031 | 0.060 | 0.020 | 0.036 | 0.049 | 0.040 |
| alpha-pop-exact-fine (r2) | 0.042 | 0.029 | 0.059 | 0.020 | 0.035 | 0.065 | 0.039 |

Table A2: MAE first of distance, mean over seeds 1000-1002 ((r2): second round)

| kappa | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.181 | 0.077 | 0.461 | 0.025 | 0.301 | 0.227 | 0.109 |
| 4 | 0.078 | 0.063 | 0.103 | 0.040 | 0.097 | 0.124 | 0.085 |
| 8 | 0.091 | 0.067 | 0.103 | 0.052 | 0.132 | 0.184 | 0.084 |
| inf | 0.095 | 0.092 | 0.100 | 0.052 | 0.140 | 0.319 | 0.319 |
| alpha-oracle:0.05 (ORACLE) | 0.067 | 0.046 | 0.095 | 0.025 | 0.081 | 0.083 | 0.057 |
| alpha-bias-oracle (ORACLE) | 0.069 | 0.042 | 0.107 | 0.025 | 0.067 | 0.073 | 0.042 |
| alpha-bias-oracle-lin (ORACLE) | 0.073 | 0.043 | 0.346 | 0.025 | 0.081 | 0.095 | 0.050 |
| alpha-bias-oracle-lin-s2 (ORACLE) | 0.065 | 0.047 | 0.352 | 0.025 | 0.073 | 0.067 | 0.059 |
| alpha-pop-oracle-tau (ORACLE) | 0.064 | 0.046 | 0.282 | 0.025 | 0.057 | 0.068 | 0.056 |
| alpha-pop-oracle-tau-exact (ORACLE) | 0.065 | 0.046 | 0.085 | 0.025 | 0.056 | 0.065 | 0.054 |
| alpha-opt-oracle (ORACLE) (r2) | 0.072 | 0.045 | 0.101 | 0.025 | 0.050 | 0.060 | 0.049 |
| alpha-opt-oracle-tau (ORACLE) (r2) | 0.064 | 0.047 | 0.094 | 0.025 | 0.053 | 0.063 | 0.055 |
| alpha-pop | 0.080 | 0.045 | 0.346 | 0.025 | 0.068 | 0.074 | 0.065 |
| alpha-pop-s0 | 0.077 | 0.045 | 0.334 | 0.025 | 0.088 | 0.098 | 0.055 |
| alpha-pop-exact | 0.065 | 0.050 | 0.088 | 0.025 | 0.063 | 0.142 | 0.062 |
| alpha-pop-exact-s0 | 0.097 | 0.050 | 0.085 | 0.025 | 0.075 | 0.188 | 0.065 |
| alpha-match | 0.079 | 0.044 | 0.338 | 0.025 | 0.070 | 0.074 | 0.065 |
| alpha-match-s0 | 0.076 | 0.045 | 0.327 | 0.025 | 0.088 | 0.098 | 0.054 |
| alpha-cum | 0.082 | 0.054 | 0.307 | 0.025 | 0.071 | 0.079 | 0.065 |
| alpha-pop-raw | 0.076 | 0.045 | 0.321 | 0.026 | 0.064 | 0.080 | 0.064 |
| alpha-opt (r2) | 0.088 | 0.060 | 0.368 | 0.025 | 0.070 | 0.082 | 0.070 |
| alpha-opt-exact (r2) | 0.082 | 0.051 | 0.088 | 0.025 | 0.062 | 0.134 | 0.063 |
| alpha-opt-exact-rob (r2) | 0.076 | 0.050 | 0.090 | 0.025 | 0.069 | 0.065 | 0.063 |
| alpha-pop-exact-rob (r2) | 0.075 | 0.051 | 0.089 | 0.025 | 0.070 | 0.066 | 0.062 |
| alpha-pop-exact-fine (r2) | 0.087 | 0.050 | 0.088 | 0.025 | 0.063 | 0.142 | 0.061 |

Table A3: cov90 of distance, mean over seeds 1000-1002 ((r2): second round)

| kappa | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.729 | 0.893 | 0.530 | 0.912 | 0.698 | 0.509 | 0.747 |
| 4 | 0.980 | 0.972 | 0.982 | 0.944 | 0.977 | 0.945 | 0.897 |
| 8 | 0.984 | 0.989 | 0.983 | 0.943 | 0.990 | 1.000 | 0.981 |
| inf | 0.985 | 0.991 | 0.982 | 0.942 | 0.988 | 1.000 | 1.000 |
| alpha-oracle:0.05 (ORACLE) | 0.963 | 0.990 | 0.958 | 0.912 | 0.975 | 0.923 | 0.992 |
| alpha-bias-oracle (ORACLE) | 0.986 | 0.989 | 0.985 | 0.912 | 0.987 | 0.992 | 0.990 |
| alpha-bias-oracle-lin (ORACLE) | 0.984 | 0.989 | 0.866 | 0.912 | 0.987 | 0.995 | 0.992 |
| alpha-bias-oracle-lin-s2 (ORACLE) | 0.980 | 0.986 | 0.861 | 0.912 | 0.982 | 0.975 | 0.981 |
| alpha-pop-oracle-tau (ORACLE) | 0.980 | 0.987 | 0.925 | 0.912 | 0.977 | 0.969 | 0.977 |
| alpha-pop-oracle-tau-exact (ORACLE) | 0.980 | 0.986 | 0.980 | 0.912 | 0.980 | 0.968 | 0.973 |
| alpha-opt-oracle (ORACLE) (r2) | 0.976 | 0.979 | 0.980 | 0.912 | 0.981 | 0.968 | 0.949 |
| alpha-opt-oracle-tau (ORACLE) (r2) | 0.977 | 0.986 | 0.979 | 0.912 | 0.980 | 0.949 | 0.966 |
| alpha-pop | 0.957 | 0.974 | 0.844 | 0.913 | 0.958 | 0.906 | 0.939 |
| alpha-pop-s0 | 0.977 | 0.985 | 0.861 | 0.909 | 0.974 | 0.979 | 0.987 |
| alpha-pop-exact | 0.977 | 0.984 | 0.979 | 0.909 | 0.982 | 0.963 | 0.958 |
| alpha-pop-exact-s0 | 0.980 | 0.986 | 0.982 | 0.913 | 0.986 | 0.975 | 0.989 |
| alpha-match | 0.954 | 0.968 | 0.832 | 0.916 | 0.947 | 0.897 | 0.931 |
| alpha-match-s0 | 0.973 | 0.984 | 0.851 | 0.914 | 0.969 | 0.971 | 0.979 |
| alpha-cum | 0.960 | 0.975 | 0.852 | 0.912 | 0.948 | 0.910 | 0.942 |
| alpha-pop-raw | 0.961 | 0.976 | 0.865 | 0.923 | 0.963 | 0.911 | 0.940 |
| alpha-opt (r2) | 0.947 | 0.964 | 0.833 | 0.911 | 0.949 | 0.876 | 0.901 |
| alpha-opt-exact (r2) | 0.973 | 0.976 | 0.980 | 0.910 | 0.981 | 0.951 | 0.937 |
| alpha-opt-exact-rob (r2) | 0.975 | 0.976 | 0.981 | 0.909 | 0.984 | 0.958 | 0.937 |
| alpha-pop-exact-rob (r2) | 0.977 | 0.984 | 0.980 | 0.910 | 0.984 | 0.968 | 0.958 |
| alpha-pop-exact-fine (r2) | 0.976 | 0.982 | 0.980 | 0.909 | 0.982 | 0.962 | 0.959 |

Table B1: MAE all, online rule - kappa 4: mean +- half-width of the paired 95% t interval over the three seeds (2 df); *
= the interval excludes 0 (exploratory: uncorrected, see the count below)

| rule | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| alpha-pop | +0.002 +- 0.028 | -0.004 +- 0.008 | +0.220 +- 0.041* | -0.002 +- 0.002 | -0.003 +- 0.018 | -0.017 +- 0.023 | -0.012 +- 0.009* |
| alpha-pop-s0 | -0.004 +- 0.018 | -0.009 +- 0.009 | +0.219 +- 0.062* | -0.002 +- 0.002 | -0.006 +- 0.020 | -0.023 +- 0.020* | -0.025 +- 0.012* |
| alpha-pop-exact | -0.002 +- 0.009 | -0.002 +- 0.011 | +0.002 +- 0.010 | -0.002 +- 0.002 | -0.012 +- 0.026 | -0.014 +- 0.053 | -0.014 +- 0.016 |
| alpha-pop-exact-s0 | +0.004 +- 0.032 | -0.001 +- 0.023 | +0.002 +- 0.009 | -0.002 +- 0.002 | -0.011 +- 0.029 | +0.010 +- 0.165 | -0.015 +- 0.048 |
| alpha-match | +0.007 +- 0.009 | -0.003 +- 0.004 | +0.227 +- 0.051* | -0.002 +- 0.002 | +0.002 +- 0.029 | -0.016 +- 0.021 | -0.012 +- 0.011* |
| alpha-match-s0 | -0.000 +- 0.004 | -0.009 +- 0.008* | +0.223 +- 0.071* | -0.002 +- 0.002 | -0.003 +- 0.023 | -0.023 +- 0.015* | -0.024 +- 0.012* |
| alpha-cum | +0.002 +- 0.024 | -0.002 +- 0.005 | +0.210 +- 0.035* | -0.002 +- 0.002 | +0.002 +- 0.004 | -0.003 +- 0.041 | -0.009 +- 0.011 |
| alpha-pop-raw | -0.000 +- 0.024 | -0.004 +- 0.007 | +0.212 +- 0.034* | -0.002 +- 0.002* | -0.004 +- 0.018 | -0.017 +- 0.027 | -0.012 +- 0.009* |
| alpha-opt (r2) | +0.004 +- 0.027 | +0.002 +- 0.009 | +0.228 +- 0.020* | -0.002 +- 0.002 | -0.001 +- 0.019 | -0.013 +- 0.026 | -0.005 +- 0.018 |
| alpha-opt-exact (r2) | +0.001 +- 0.017 | -0.003 +- 0.006 | +0.002 +- 0.012 | -0.002 +- 0.002 | -0.012 +- 0.027 | -0.016 +- 0.043 | -0.012 +- 0.021 |
| alpha-opt-exact-rob (r2) | +0.000 +- 0.015 | -0.001 +- 0.010 | +0.003 +- 0.008 | -0.002 +- 0.002 | -0.011 +- 0.024 | -0.030 +- 0.015* | -0.012 +- 0.022 |
| alpha-pop-exact-rob (r2) | -0.000 +- 0.016 | -0.001 +- 0.014 | +0.003 +- 0.008 | -0.002 +- 0.002 | -0.011 +- 0.023 | -0.030 +- 0.014* | -0.013 +- 0.019 |
| alpha-pop-exact-fine (r2) | +0.003 +- 0.026 | -0.003 +- 0.007 | +0.002 +- 0.012 | -0.002 +- 0.002 | -0.012 +- 0.027 | -0.014 +- 0.053 | -0.014 +- 0.017 |

Table B2: MAE first, online rule - kappa 4: mean +- half-width of the paired 95% t interval over the three seeds (2 df);
* = the interval excludes 0 (exploratory: uncorrected, see the count below)

| rule | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| alpha-pop | +0.002 +- 0.057 | -0.018 +- 0.051 | +0.243 +- 0.033* | -0.015 +- 0.019 | -0.030 +- 0.049 | -0.050 +- 0.070 | -0.020 +- 0.024 |
| alpha-pop-s0 | -0.001 +- 0.047 | -0.018 +- 0.040 | +0.230 +- 0.114* | -0.015 +- 0.019 | -0.009 +- 0.019 | -0.026 +- 0.011* | -0.030 +- 0.066 |
| alpha-pop-exact | -0.013 +- 0.030 | -0.013 +- 0.045 | -0.016 +- 0.058 | -0.015 +- 0.018 | -0.035 +- 0.052 | +0.018 +- 0.314 | -0.023 +- 0.100 |
| alpha-pop-exact-s0 | +0.019 +- 0.080 | -0.013 +- 0.037 | -0.018 +- 0.057 | -0.015 +- 0.018 | -0.022 +- 0.044 | +0.064 +- 0.404 | -0.019 +- 0.083 |
| alpha-match | +0.001 +- 0.068 | -0.019 +- 0.054 | +0.235 +- 0.022* | -0.015 +- 0.018 | -0.027 +- 0.051 | -0.050 +- 0.071 | -0.020 +- 0.021 |
| alpha-match-s0 | -0.002 +- 0.054 | -0.018 +- 0.040 | +0.223 +- 0.117* | -0.015 +- 0.018 | -0.009 +- 0.023 | -0.026 +- 0.009* | -0.031 +- 0.061 |
| alpha-cum | +0.004 +- 0.046 | -0.009 +- 0.016 | +0.204 +- 0.063* | -0.015 +- 0.019 | -0.026 +- 0.024* | -0.045 +- 0.074 | -0.019 +- 0.033 |
| alpha-pop-raw | -0.002 +- 0.051 | -0.018 +- 0.045 | +0.217 +- 0.059* | -0.015 +- 0.015 | -0.033 +- 0.052 | -0.043 +- 0.090 | -0.020 +- 0.023 |
| alpha-opt (r2) | +0.010 +- 0.059 | -0.003 +- 0.006 | +0.264 +- 0.054* | -0.015 +- 0.019 | -0.027 +- 0.063 | -0.042 +- 0.092 | -0.015 +- 0.013* |
| alpha-opt-exact (r2) | +0.004 +- 0.070 | -0.012 +- 0.046 | -0.016 +- 0.059 | -0.015 +- 0.019 | -0.036 +- 0.055 | +0.010 +- 0.288 | -0.022 +- 0.105 |
| alpha-opt-exact-rob (r2) | -0.002 +- 0.051 | -0.013 +- 0.047 | -0.014 +- 0.049 | -0.015 +- 0.019 | -0.028 +- 0.031 | -0.059 +- 0.039* | -0.022 +- 0.105 |
| alpha-pop-exact-rob (r2) | -0.003 +- 0.052 | -0.012 +- 0.035 | -0.014 +- 0.052 | -0.015 +- 0.019 | -0.027 +- 0.029 | -0.058 +- 0.041* | -0.023 +- 0.101 |
| alpha-pop-exact-fine (r2) | +0.009 +- 0.095 | -0.013 +- 0.044 | -0.016 +- 0.058 | -0.015 +- 0.018 | -0.034 +- 0.052 | +0.019 +- 0.315 | -0.023 +- 0.101 |

Table B3: cov90, online rule - kappa 4: mean +- half-width of the paired 95% t interval over the three seeds (2 df); * =
the interval excludes 0 (exploratory: uncorrected, see the count below)

| rule | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| alpha-pop | -0.023 +- 0.046 | +0.002 +- 0.024 | -0.139 +- 0.040* | -0.031 +- 0.021* | -0.020 +- 0.035 | -0.039 +- 0.152 | +0.041 +- 0.079 |
| alpha-pop-s0 | -0.003 +- 0.026 | +0.013 +- 0.026 | -0.122 +- 0.058* | -0.035 +- 0.016* | -0.004 +- 0.029 | +0.034 +- 0.040 | +0.090 +- 0.063* |
| alpha-pop-exact | -0.004 +- 0.022 | +0.012 +- 0.008* | -0.004 +- 0.003* | -0.034 +- 0.018* | +0.004 +- 0.019 | +0.018 +- 0.008* | +0.060 +- 0.085 |
| alpha-pop-exact-s0 | -0.001 +- 0.016 | +0.014 +- 0.024 | -0.001 +- 0.006 | -0.031 +- 0.018* | +0.008 +- 0.014 | +0.030 +- 0.064 | +0.092 +- 0.053* |
| alpha-match | -0.026 +- 0.032 | -0.004 +- 0.032 | -0.150 +- 0.048* | -0.028 +- 0.012* | -0.030 +- 0.051 | -0.049 +- 0.139 | +0.034 +- 0.087 |
| alpha-match-s0 | -0.007 +- 0.022 | +0.012 +- 0.029 | -0.132 +- 0.058* | -0.030 +- 0.018* | -0.008 +- 0.033 | +0.026 +- 0.046 | +0.082 +- 0.076* |
| alpha-cum | -0.020 +- 0.029 | +0.003 +- 0.027 | -0.131 +- 0.024* | -0.032 +- 0.024* | -0.030 +- 0.060 | -0.035 +- 0.106 | +0.045 +- 0.080 |
| alpha-pop-raw | -0.020 +- 0.049 | +0.004 +- 0.029 | -0.117 +- 0.058* | -0.021 +- 0.014* | -0.015 +- 0.028 | -0.034 +- 0.149 | +0.043 +- 0.071 |
| alpha-opt (r2) | -0.033 +- 0.061 | -0.008 +- 0.047 | -0.149 +- 0.013* | -0.033 +- 0.021* | -0.028 +- 0.035 | -0.070 +- 0.191 | +0.004 +- 0.118 |
| alpha-opt-exact (r2) | -0.008 +- 0.018 | +0.004 +- 0.023 | -0.002 +- 0.009 | -0.034 +- 0.018* | +0.004 +- 0.021 | +0.006 +- 0.023 | +0.039 +- 0.168 |
| alpha-opt-exact-rob (r2) | -0.006 +- 0.015 | +0.004 +- 0.023 | -0.001 +- 0.012 | -0.034 +- 0.020* | +0.006 +- 0.023 | +0.013 +- 0.040 | +0.039 +- 0.168 |
| alpha-pop-exact-rob (r2) | -0.004 +- 0.011 | +0.012 +- 0.008* | -0.002 +- 0.014 | -0.034 +- 0.021* | +0.006 +- 0.018 | +0.023 +- 0.018* | +0.060 +- 0.085 |
| alpha-pop-exact-fine (r2) | -0.004 +- 0.023 | +0.011 +- 0.005* | -0.003 +- 0.006 | -0.034 +- 0.011* | +0.005 +- 0.017 | +0.017 +- 0.016* | +0.062 +- 0.080 |

(Tables B1-B3: 273 intervals of 13 online rules, none corrected for multiplicity; at 95% about 14 would exclude 0 by
chance if no rule differed from kappa 4.)

Table C: alpha of the batches that miss a quarter: mean (median) over the 6 streams of a condition, i.e. the mean over
streams of the per-stream mean (of the per-stream median)

| kappa | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0.062 | 0.316 | 0.004 | 0.062 | 0.062 | 0.062 | 0.316 |
| alpha-oracle:0.05 (ORACLE) | 0.343 | 0.516 | 0.157 | 1.000 | 0.341 | 0.363 | 0.530 |
| alpha-bias-oracle (ORACLE) | 0.155 (0.056) | 0.536 (0.533) | 0.082 (0.015) | 1.000 (1.000) | 0.157 (0.048) | 0.161 (0.063) | 0.549 (0.726) |
| alpha-bias-oracle-lin (ORACLE) | 0.105 (0.058) | 0.515 (0.473) | 0.121 (0.037) | 1.000 (1.000) | 0.098 (0.053) | 0.108 (0.059) | 0.529 (0.611) |
| alpha-bias-oracle-lin-s2 (ORACLE) | 0.301 (0.214) | 0.661 (0.850) | 0.189 (0.090) | 1.000 (1.000) | 0.294 (0.189) | 0.307 (0.219) | 0.667 (0.919) |
| alpha-pop-oracle-tau (ORACLE) | 0.257 (0.171) | 0.615 (0.644) | 0.110 (0.061) | 1.000 (1.000) | 0.258 (0.162) | 0.263 (0.176) | 0.624 (0.860) |
| alpha-pop-oracle-tau-exact (ORACLE) | 0.294 (0.147) | 0.549 (0.437) | 0.029 (0.010) | 1.000 (1.000) | 0.288 (0.110) | 0.305 (0.161) | 0.561 (0.689) |
| alpha-opt-oracle (ORACLE) (r2) | 0.425 (0.232) | 0.767 (1.000) | 0.159 (0.025) | 1.000 (1.000) | 0.414 (0.172) | 0.437 (0.258) | 0.768 (1.000) |
| alpha-opt-oracle-tau (ORACLE) (r2) | 0.375 (0.165) | 0.577 (0.530) | 0.034 (0.010) | 1.000 (1.000) | 0.360 (0.120) | 0.389 (0.179) | 0.587 (0.705) |
| alpha-pop | 0.353 (0.278) | 0.724 (0.909) | 0.169 (0.083) | 0.971 (0.996) | 0.352 (0.257) | 0.351 (0.282) | 0.723 (0.921) |
| alpha-pop-s0 | 0.130 (0.077) | 0.550 (0.601) | 0.081 (0.038) | 0.970 (0.996) | 0.134 (0.078) | 0.124 (0.075) | 0.555 (0.635) |
| alpha-pop-exact | 0.218 (0.095) | 0.416 (0.413) | 0.023 (0.010) | 0.959 (0.991) | 0.202 (0.076) | 0.239 (0.118) | 0.504 (0.591) |
| alpha-pop-exact-s0 | 0.096 (0.027) | 0.271 (0.218) | 0.012 (0.005) | 0.957 (0.990) | 0.078 (0.021) | 0.107 (0.035) | 0.394 (0.443) |
| alpha-match | 0.353 (0.278) | 0.724 (0.909) | 0.169 (0.083) | 0.971 (0.996) | 0.352 (0.257) | 0.351 (0.282) | 0.723 (0.921) |
| alpha-match-s0 | 0.130 (0.077) | 0.550 (0.601) | 0.081 (0.038) | 0.970 (0.996) | 0.134 (0.078) | 0.124 (0.075) | 0.555 (0.635) |
| alpha-cum | 0.353 (0.278) | 0.724 (0.909) | 0.169 (0.083) | 0.971 (0.996) | 0.352 (0.257) | 0.351 (0.282) | 0.723 (0.921) |
| alpha-pop-raw | 0.339 (0.262) | 0.711 (0.884) | 0.139 (0.069) | 0.645 (0.676) | 0.340 (0.244) | 0.346 (0.277) | 0.713 (0.912) |
| alpha-opt (r2) | 0.475 (0.349) | 0.825 (1.000) | 0.212 (0.084) | 0.975 (0.999) | 0.464 (0.320) | 0.476 (0.356) | 0.818 (1.000) |
| alpha-opt-exact (r2) | 0.269 (0.104) | 0.476 (0.501) | 0.025 (0.010) | 0.966 (0.996) | 0.256 (0.081) | 0.328 (0.151) | 0.559 (0.630) |
| alpha-opt-exact-rob (r2) | 0.257 (0.097) | 0.465 (0.495) | 0.022 (0.009) | 0.963 (0.996) | 0.246 (0.077) | 0.272 (0.114) | 0.557 (0.629) |
| alpha-pop-exact-rob (r2) | 0.200 (0.090) | 0.393 (0.382) | 0.021 (0.009) | 0.956 (0.991) | 0.191 (0.072) | 0.208 (0.102) | 0.502 (0.589) |
| alpha-pop-exact-fine (r2) | 0.225 (0.097) | 0.416 (0.413) | 0.023 (0.010) | 0.959 (0.991) | 0.202 (0.076) | 0.239 (0.118) | 0.504 (0.590) |

Table D: mean alpha by interval type (lam0 left out); types
H, wide, ps100: [0,0.5] / [0.25,0.75] / [0.5,1];
pw75, ps100pw75: [0,0.75] / [0.25,1];
pw25: [0,0.25] / [0.25,0.5] / [0.5,0.75] / [0.75,1]

| rule | H | pw75 | pw25 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|
| alpha-bias-oracle (ORACLE) | 0.01 / 0.10 / 0.37 | 0.12 / 0.97 | 0.02 / 0.01 / 0.22 / 0.09 | 0.01 / 0.09 / 0.38 | 0.01 / 0.09 / 0.37 | 0.12 / 0.97 |
| alpha-bias-oracle-lin (ORACLE) | 0.04 / 0.07 / 0.20 | 0.10 / 0.95 | 0.22 / 0.03 / 0.18 / 0.05 | 0.04 / 0.07 / 0.19 | 0.04 / 0.07 / 0.21 | 0.10 / 0.95 |
| alpha-opt-oracle (ORACLE) (r2) | 0.06 / 0.38 / 0.86 | 0.54 / 1.00 | 0.02 / 0.03 / 0.33 / 0.27 | 0.04 / 0.34 / 0.89 | 0.06 / 0.38 / 0.85 | 0.53 / 1.00 |
| alpha-pop-oracle-tau (ORACLE) | 0.14 / 0.14 / 0.49 | 0.26 / 0.99 | 0.08 / 0.04 / 0.15 / 0.18 | 0.13 / 0.14 / 0.52 | 0.15 / 0.14 / 0.49 | 0.25 / 0.99 |
| alpha-pop-oracle-tau-exact (ORACLE) | 0.01 / 0.20 / 0.69 | 0.12 / 1.00 | 0.02 / 0.02 / 0.07 / 0.00 | 0.01 / 0.15 / 0.73 | 0.01 / 0.19 / 0.69 | 0.12 / 1.00 |
| alpha-opt-oracle-tau (ORACLE) (r2) | 0.01 / 0.26 / 0.88 | 0.18 / 1.00 | 0.02 / 0.02 / 0.10 / 0.00 | 0.01 / 0.20 / 0.90 | 0.01 / 0.26 / 0.87 | 0.17 / 1.00 |
| alpha-pop | 0.17 / 0.34 / 0.56 | 0.48 / 0.98 | 0.14 / 0.06 / 0.18 / 0.30 | 0.16 / 0.30 / 0.60 | 0.16 / 0.33 / 0.55 | 0.46 / 0.98 |
| alpha-pop-s0 | 0.05 / 0.14 / 0.21 | 0.18 / 0.94 | 0.11 / 0.03 / 0.08 / 0.09 | 0.05 / 0.12 / 0.23 | 0.04 / 0.12 / 0.20 | 0.17 / 0.94 |
| alpha-pop-exact | 0.04 / 0.13 / 0.49 | 0.21 / 0.62 | 0.02 / 0.02 / 0.03 / 0.02 | 0.02 / 0.11 / 0.48 | 0.05 / 0.17 / 0.48 | 0.22 / 0.79 |
| alpha-pop-exact-s0 | 0.02 / 0.04 / 0.23 | 0.06 / 0.48 | 0.01 / 0.01 / 0.01 / 0.01 | 0.01 / 0.03 / 0.20 | 0.06 / 0.05 / 0.22 | 0.06 / 0.72 |
| alpha-opt (r2) | 0.22 / 0.46 / 0.76 | 0.66 / 0.99 | 0.15 / 0.06 / 0.23 / 0.42 | 0.20 / 0.41 / 0.80 | 0.21 / 0.45 / 0.75 | 0.64 / 0.99 |
| alpha-opt-exact (r2) | 0.05 / 0.17 / 0.60 | 0.29 / 0.67 | 0.02 / 0.02 / 0.04 / 0.02 | 0.02 / 0.14 / 0.62 | 0.06 / 0.23 / 0.67 | 0.30 / 0.82 |
| alpha-opt-exact-rob (r2) | 0.04 / 0.16 / 0.59 | 0.28 / 0.65 | 0.02 / 0.02 / 0.03 / 0.02 | 0.02 / 0.13 / 0.60 | 0.04 / 0.21 / 0.55 | 0.30 / 0.81 |
| alpha-pop-exact-rob (r2) | 0.04 / 0.13 / 0.45 | 0.21 / 0.58 | 0.02 / 0.02 / 0.02 / 0.02 | 0.02 / 0.11 / 0.46 | 0.04 / 0.16 / 0.42 | 0.22 / 0.78 |
| alpha-pop-exact-fine (r2) | 0.05 / 0.13 / 0.51 | 0.21 / 0.62 | 0.02 / 0.02 / 0.03 / 0.02 | 0.02 / 0.11 / 0.49 | 0.05 / 0.17 / 0.48 | 0.22 / 0.79 |

Table E: share of the batches that miss a quarter (with a pair estimate) whose pair estimate of tau^2 is negative
("clip": the pair rules clip it at 0; mean over the 6 streams); for the -rob rules also the share where m2 - nu is the
larger and replaces it (rob); for the alpha-opt rules the mean of s_t^2 / sigma_eps^2 over these batches (s2, the same
for every rule); alpha-match / alpha-cum: their stored alphas, which are alpha-pop's

| rule | H | pw75 | pw25 | lam0 | wide | ps100 | ps100pw75 |
|---|---:|---:|---:|---:|---:|---:|---:|
| alpha-pop | 0.00 | 0.00 | 0.00 | 0.49 | 0.00 | 0.00 | 0.00 |
| alpha-match | 0.00 | 0.00 | 0.00 | 0.49 | 0.00 | 0.00 | 0.00 |
| alpha-cum | 0.00 | 0.00 | 0.00 | 0.49 | 0.00 | 0.00 | 0.00 |
| alpha-pop-exact | 0.03 | 0.19 | 0.00 | 0.40 | 0.02 | 0.02 | 0.23 |
| alpha-opt (r2) | 0.00 (s2 6.2) | 0.00 (s2 7.8) | 0.00 (s2 4.1) | 0.49 (s2 1.1) | 0.00 (s2 6.3) | 0.00 (s2 6.3) | 0.00 (s2 7.8) |
| alpha-opt-exact (r2) | 0.02 (s2 6.2) | 0.19 (s2 7.8) | 0.00 (s2 4.1) | 0.40 (s2 1.1) | 0.02 (s2 6.3) | 0.03 (s2 6.3) | 0.23 (s2 7.8) |
| alpha-opt-exact-rob (r2) | 0.03 (rob 0.15) (s2 6.2) | 0.19 (rob 0.06) (s2 7.8) | 0.00 (rob 0.15) (s2 4.1) | 0.40 (rob 0.03) (s2 1.1) | 0.02 (rob 0.10) (s2 6.3) | 0.01 (rob 0.19) (s2 6.3) | 0.23 (rob 0.10) (s2 7.8) |
| alpha-pop-exact-rob (r2) | 0.03 (rob 0.14) | 0.18 (rob 0.06) | 0.00 (rob 0.15) | 0.40 (rob 0.03) | 0.02 (rob 0.10) | 0.01 (rob 0.19) | 0.23 (rob 0.10) |
| alpha-pop-exact-fine (r2) | 0.04 | 0.19 | 0.00 | 0.40 | 0.02 | 0.02 | 0.23 |

Table F: online rules against kappa 4 over the 7 conditions: conditions with a lower mean MAE all / MAE first; the
largest mean difference in MAE all and MAE first (condition); MAE intervals (all or first) above 0; the largest per-seed
ratio MAE / MAE of kappa 4 over the 21 (condition, seed) pairs, all queries and first visits; the lowest mean cov90
(condition; kappa 4: 0.897 in ps100pw75, 0.944 in lam0)

| rule | lower all / first | worst d MAE all | worst d MAE first | MAE intervals above 0 | worst seed ratio all | worst seed ratio first | lowest cov90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| alpha-pop | 5 / 5 | +0.2199 (pw25) | +0.243 (pw25) | 2 | 5.78 (pw25 1002) | 3.90 (pw25 1002) | 0.844 (pw25) |
| alpha-pop-s0 | 6 / 6 | +0.2186 (pw25) | +0.230 (pw25) | 2 | 5.55 (pw25 1002) | 3.36 (pw25 1001) | 0.861 (pw25) |
| alpha-pop-exact | 6 / 6 | +0.0023 (pw25) | +0.018 (ps100) | 0 | 1.17 (pw25 1002) | 2.35 (ps100 1000) | 0.909 (lam0) |
| alpha-pop-exact-s0 | 4 / 5 | +0.0104 (ps100) | +0.064 (ps100) | 0 | 2.07 (ps100 1000) | 3.07 (ps100 1000) | 0.913 (lam0) |
| alpha-match | 4 / 5 | +0.2268 (pw25) | +0.235 (pw25) | 2 | 6.02 (pw25 1002) | 3.81 (pw25 1002) | 0.832 (pw25) |
| alpha-match-s0 | 6 / 6 | +0.2231 (pw25) | +0.223 (pw25) | 2 | 5.67 (pw25 1002) | 3.27 (pw25 1001) | 0.851 (pw25) |
| alpha-cum | 4 / 5 | +0.2100 (pw25) | +0.204 (pw25) | 2 | 5.64 (pw25 1002) | 3.86 (pw25 1002) | 0.852 (pw25) |
| alpha-pop-raw | 6 / 6 | +0.2116 (pw25) | +0.217 (pw25) | 2 | 5.66 (pw25 1002) | 3.79 (pw25 1002) | 0.865 (pw25) |
| alpha-opt (r2) | 4 / 5 | +0.2279 (pw25) | +0.264 (pw25) | 2 | 6.25 (pw25 1002) | 4.61 (pw25 1002) | 0.833 (pw25) |
| alpha-opt-exact (r2) | 5 / 5 | +0.0024 (pw25) | +0.010 (ps100) | 0 | 1.20 (H 1000) | 2.18 (ps100 1000) | 0.910 (lam0) |
| alpha-opt-exact-rob (r2) | 5 / 7 | +0.0035 (pw25) | -0.002 (H) | 0 | 1.17 (pw25 1002) | 1.17 (H 1000) | 0.909 (lam0) |
| alpha-pop-exact-rob (r2) | 6 / 7 | +0.0035 (pw25) | -0.003 (H) | 0 | 1.17 (pw25 1002) | 1.18 (H 1000) | 0.910 (lam0) |
| alpha-pop-exact-fine (r2) | 5 / 5 | +0.0026 (H) | +0.019 (ps100) | 0 | 1.33 (H 1000) | 2.36 (ps100 1000) | 0.909 (lam0) |

First round (3 seeds, 2 degrees of freedom: wide intervals; relative changes are of the unrounded means; every * of
Tables B is exploratory):
- Room of the first-round oracles. With the true bias of every batch and the true noise in 1 / (1 + J b^2)
  (alpha-bias-oracle) distance's MAE over all queries is below K = 4 by 19% in H, 33% in pw75, 29% in wide, 46% in ps100
  and 55% in ps100pw75 (cov90 0.986 to 0.992); with the true second moment per interval type in the online formula
  (alpha-pop-oracle-tau-exact) by 16%, 28%, 28%, 39% and 45%. pw25: 8% and 1% (K = 4 already almost gates the quarter
  batches, alpha 0.004). lam0: every oracle gives alpha = 1 and equals K = 0 (0.020 against 0.022 for K = 4; first
  visits 0.025 against 0.040). This is the room of a weight up to s_t^2 / sigma^2 (about 5 to 9 here) times below alpha*
  (item 1), not the room of alpha*. Where every batch is partial a strong gate starves the filter: ps100 K = 8 / inf
  0.147 / 0.326, ps100pw75 K = inf 0.325.
- Linearisation on narrow intervals. The linearised bias fails on quarter intervals: in pw25 the linearised oracles
  (alpha-bias-oracle-lin 0.287, alpha-pop-oracle-tau 0.206) and every linearised online rule (alpha-pop 0.277,
  alpha-pop-s0 0.275, alpha-match 0.284, alpha-match-s0 0.280, alpha-cum 0.267, alpha-pop-raw 0.268; d +0.21 to +0.23;
  cov90 0.83 to 0.87) are 3.6 to 5.1 times worse than K = 4 (0.057). On a quarter the projection can move to another
  branch of sin(5 theta x): the exact bias is large where the linearised one is small (mean oracle alpha on [0, 0.25]
  0.02 with the exact bias, 0.22 with the linearised one), and the under-tempered batches also derail the running
  estimate (mean error of theta_cur 0.24, against 0.055 under the exact rules). With the exact projection of the
  historical curves (alpha-pop-exact, -exact-s0: mean alpha 0.023 / 0.012, the exact per-type oracle 0.029) pw25 ties
  with K = 4 (+0.002 +- 0.010, +0.002 +- 0.009). On half and three-quarter intervals the linearised and exact oracles
  agree (H 0.033 / 0.032, pw75 0.022 / 0.022, wide 0.035 / 0.033), although the exact bias there is not small either: on
  [0, 0.5] in H the projection moves theta by 1.44 / 0.50 / 1.52 at the median (reset phase, seeds 1000 / 1001 / 1002;
  [0.25, 0.75] 0.13, [0.5, 1] 0.03), and both oracles give those batches mean alphas of 0.01 (exact) and 0.04
  (linearised).
- J scale. J of the first-round online rules divides by the fuser's batch scale s_t^2, which absorbs the lack of fit
  (design H, seed 1000: s_t^2 / 0.2^2 about 5.1 on [0, 0.5], 5.0 on [0.25, 0.75], 8.8 on [0.5, 1] and 9.5 for full
  batches at lam = 1, 1.1 at lam = 0), so their J is 5 to 9 times smaller than the oracles' and their alphas larger
  (H: alpha-pop mean 0.35, linearised oracle 0.105). The linearised oracle on that scale (alpha-bias-oracle-lin-s2)
  loses a large part of its gain (H 0.041 against 0.033 with the true noise, ps100 0.058 against 0.048). On the noise
  floor sigma_eps^2 the linearised rules have lower means wherever the intervals are half or wider: alpha-pop-s0
  -0.004 +- 0.018 in H, -0.009 +- 0.009 in pw75, -0.006 +- 0.020 in wide, -0.023 +- 0.020* in ps100 and
  -0.025 +- 0.012* in ps100pw75 (alpha-pop: +0.002, -0.004, -0.003, -0.017, -0.012*), with cov90 0.974 to 0.987; but
  pw25 +0.219 +- 0.062*. So on these streams the stronger tempering did better, the opposite direction from the
  single-batch alpha* (item 1; see the second round). With the exact bias the noise floor over-tempers instead
  (alpha-pop-exact-s0 +0.004 in H, seed 1000 alone +0.019; mean alpha 0.10 against 0.29 for the exact per-type
  oracle): the online exact tau^2 is larger than the true one on [0.25, 0.75] and [0.5, 1] (alpha-pop-exact's mean
  alphas 0.13 / 0.49 there against 0.20 / 0.69 for the per-type oracle with the same J), and J on the noise floor
  multiplies that excess by 5 to 9.
- alpha-pop-exact (post hoc: chosen after the seed-1000 look at pw25). Its mean difference to K = 4 in MAE all is at
  most +0.002 in every condition (H -0.002 +- 0.009, pw75 -0.002 +- 0.011, pw25 +0.002 +- 0.010, lam0 -0.002 +- 0.002,
  wide -0.012 +- 0.026, ps100 -0.014 +- 0.053, ps100pw75 -0.014 +- 0.016); no interval excludes 0, so no gain is
  established. The three largest mean gains (wide, ps100, ps100pw75) are in the three conditions where the bias oracle's
  absolute gain is largest, but their intervals are as wide as the gains or wider. cov90 stays at 0.958 or above outside
  lam0. It fails on one seed: in ps100, seed 1000, its MAE over first visits is 0.285 against 0.122 for K = 4 (MAE all
  0.091 against 0.081; seeds 1001 / 1002: first visits 0.092 / 0.049 against 0.139 / 0.112), so its mean over the seeds
  in ps100 (MAE first 0.142 against 0.124, d +0.018 +- 0.314) hides a failing seed. The failure is early in the stream,
  where its pooled tau^2 is far too low (rerun stream by stream, segment by segment): random phase, segments 1 to 11
  alphas 0.26 to 0.59 against 0.08 to 0.27 for the exact bias oracle, first-visit errors 1.08 / 0.77 in segments 1 / 2
  (K = 4: 0.02 / 0.38), then alphas 0.01 to 0.06 and an error below K = 4's in each of the last four fifths of the
  stream; reset phase, mean alpha 0.46 / 0.42 / 0.36 / 0.21 / 0.11 by fifth of the stream (oracle 0.16 to 0.18),
  first-visit errors 0.88 / 1.32 in segments 2 / 3 (K = 4: 0.21 / 0.35). A likely reason, not checked: without full
  batches nothing anchors the smoothed estimates theta_hat_a, which follow the under-tempered partial batches, so the
  residuals d_a look less biased than they are and tau^2 stays low. In H, seed 1000, reset phase, the alphas of segments
  1 to 9 are 0.3 to 0.7 and 0.04 to 0.05 from segment 10; there the deficit comes later (error 0.071 / 0.099 / 0.048 in
  the last three fifths, K = 4 0.059 / 0.078 / 0.037).
- alpha-match: its per-query tau^2 follows the batch's own bias more closely than the population tau^2 (seed 1000, H:
  median |log(tau^2 / b^2)| 0.16 against 0.34), but it rests on a few retained entrances and loses on revisits (H: MAE
  rev 0.043 against 0.036 for alpha-pop and 0.035 for K = 4; d MAE all +0.007 +- 0.009); in every condition it is
  within 0.007 of alpha-pop and never better by more than 0.001 (alpha-match-s0 against alpha-pop-s0 likewise).
  alpha-cum (one alpha per window from the pooled bias) is never better than alpha-pop by more than 0.010 (pw25 0.267
  against 0.277, both failing) and worse where every batch is partial (ps100 0.077 against 0.062): pooling the window's
  intervals does not help here. alpha-pop-raw is within 0.009 of alpha-pop everywhere; its raw second moment costs
  nothing even at lam0 (mean alpha 0.645, MAE 0.020).
- lam0 (no discrepancy): every first-round online rule gives a mean alpha of 0.96 to 0.97 (raw 0.645) and reaches K =
  0's numbers (0.020 / 0.025 / 0.91); K = 4's tempering of unbiased batches costs 0.002 on all queries and 0.015 on
  first visits and raises cov90 to 0.944.

Second round (the same streams and random numbers; every * of Tables B is exploratory: 273 intervals of 13 online
rules, none corrected for multiplicity, about 14 of which would exclude 0 by chance):
- The derived optimum with the true bias (alpha-opt-oracle) has a lower MAE over all queries than K = 4 in every
  condition with a discrepancy (H -10%, pw75 -18%, pw25 -9%, wide -25%, ps100 -38%, ps100pw75 -30%), but in five of
  them less than the first round's alpha-bias-oracle (-19%, -33%, -8%, -29%, -46%, -55%), whose weight is up to
  s_t^2 / sigma_eps^2 times smaller (mean of that ratio over the batches that miss a quarter 6.2 in H, 7.8 in pw75,
  4.1 in pw25, Table E; mean alpha in H 0.43 against 0.16). On these streams the one-batch optimum tempers too
  little. That is what the shared bias of item 1 predicts (batches of one regime and interval type share their bias,
  in the history and in a window); it is an explanation that fits the numbers, not a tested one. With the true
  per-type tau^2 the two forms are close (alpha-opt-oracle-tau against alpha-pop-oracle-tau-exact: H -15% / -16%,
  wide -28% / -28%, ps100pw75 -43% / -45%).
- Online, the optimal form gives larger alphas than the first-round form with the same kind of tau^2 (H: alpha-opt
  0.48 against alpha-pop 0.35, alpha-opt-exact 0.27 against alpha-pop-exact 0.22) and is not better. alpha-opt
  (linearised tau^2) fails on quarter intervals like every linearised rule (pw25 +0.228*) and is worse than alpha-pop
  in all six conditions with a discrepancy (cov90 down to 0.876 in ps100). alpha-opt-exact against alpha-pop-exact
  (differences to K = 4 in MAE all): H +0.001 / -0.002, pw75 -0.003 / -0.002, ps100 -0.016 / -0.014, ps100pw75
  -0.012 / -0.014, with the same failing seed (ps100, seed 1000: first visits 0.265 against 0.122 for K = 4).
- How often the pair estimate is clipped (Table E). The exact rules' pair estimate is negative for 0.01 to 0.04 of
  the batches that miss a quarter in H, wide and ps100, 0.18 to 0.19 in pw75, 0.23 in ps100pw75, 0.003 or less in
  pw25 and 0.40 at lam0; the pair rules clip it at 0, which gives alpha = 1. The linearised pair
  estimate is negative for at most 0.003 of these batches where there is a discrepancy (0.49 at lam0). The shares
  differ a little between rules of one estimate because the alphas change the running estimate and the history.
- Robust variant (chosen after the first round's ps100 seed-1000 failure was known). The -rob rules take m2 - nu
  over the pair estimate for 0.06 to 0.19 of the batches that miss a quarter (0.03 at lam0). That removes the
  early-stream failure in ps100: alpha-pop-exact-rob's MAE over first visits there is 0.066 against 0.142 for
  alpha-pop-exact and 0.124 for K = 4 (seed 1000: 0.082 against 0.285 and 0.122), and its MAE over all queries is
  -0.030 +- 0.014* against K = 4. In the other conditions it is at most 0.0015 above alpha-pop-exact (H 0.0396
  against 0.0381), with a slightly lower mean alpha (H 0.200 against 0.218). alpha-opt-exact-rob behaves the same
  (ps100 -0.030 +- 0.015*).
- Finer projection. alpha-pop-exact-fine is within 0.001 of alpha-pop-exact in six conditions, worse in H (0.042
  against 0.038; seed 1000 0.060 against 0.048), and keeps the ps100 seed-1000 failure (first visits 0.286): the
  quadrature flip of item 6 is not what limits the exact rule on these streams.

Verdict (Table F). Here a rule fails where its mean MAE difference to K = 4 (all queries or first visits) has an
interval above 0, or where one seed's MAE is more than 1.5 times K = 4's (any threshold from 1.2 to 2.1 gives the
same split). Every linearised rule fails in pw25. alpha-pop-exact, alpha-pop-exact-s0, alpha-opt-exact and
alpha-pop-exact-fine fail on ps100, seed 1000 (first visits 2.2 to 3.1 times K = 4's). The two robust rules are the
only online rules without a failure (largest per-seed ratio 1.17 for all queries, 1.17 / 1.18 for first visits).
No online rule beats K = 4 in every condition: alpha-pop-exact-rob has a lower mean MAE over first visits in all
seven conditions and over all queries in six (H a tie, -0.00004), and is above K = 4 in pw25 (+0.0035, 6%,
+- 0.008); alpha-opt-exact-rob is above it in pw25 (+0.0035) and H (+0.0001). alpha-pop-exact-rob's intervals that
exclude 0: ps100 (MAE all -0.030*, first visits -0.058*, cov90 +0.023*), pw75 (cov90 +0.012*) and lam0 (cov90
-0.034*: 0.910 against 0.944, nominal 0.9; without a discrepancy K = 4's tempering widens the intervals). With rules
chosen after looking at these seeds, seeds among the fuser's tuning seeds and 273 uncorrected intervals, none of
these gains is established. alpha-pop-exact-rob is the candidate for a test on held-out seeds; K = 4 stays the
reference.

**10. Commands** (repository root, bash; at most two processes at a time):

    export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=""
    export PY="conda run -n BRPC python"
    $PY -m calib.recall.test_alpha_rules_v43                                       # checks, 2 to 3 min
    $PY -m calib.recall.quick_theta_screen --seeds 1000 --particles 1024 --kappa alpha-opt-exact --by_n
    # first round (seed 1000 first: SEEDS=1000, OUT=figs/recall/s02/v4.3/screen1, conditions H, pw75, pw25, KAP
    # without alpha-bias-oracle-lin-s2 and the -s0 rules):
    export SRC="distance all flat" SEEDS="1000 1001 1002" OUT=figs/recall/s02/v4.3/screen3
    K1="kappa=0,4,8,inf,alpha-oracle,alpha-bias-oracle,alpha-bias-oracle-lin,alpha-bias-oracle-lin-s2"
    K2="alpha-pop,alpha-match,alpha-cum,alpha-pop-s0,alpha-match-s0,alpha-pop-raw,alpha-pop-oracle-tau"
    export KAP="$K1,$K2,alpha-pop-oracle-tau-exact"
    mkdir -p $OUT
    printf '%s\n' "H|" "pw75|--cfg partial_width=0.75" "pw25|--cfg partial_width=0.25" "lam0|--cfg lam=0.0" \
        "wide|--cfg b0_lo=3.5 b0_hi=11.5" "ps100|--cfg partial_share=1.0" \
        "ps100pw75|--cfg partial_share=1.0 partial_width=0.75" > $OUT/jobs.txt
    run() {   # run DIR KAPPAS: one screen run per condition of $OUT/jobs.txt, two at a time
        mkdir -p $1; cp $OUT/jobs.txt $1/
        O=$1 K=$2 xargs -P 2 -I{} bash -c 'n="${1%%|*}"; o="${1#*|}"; $PY -m calib.recall.quick_theta_screen \
            --design H $o --seeds $SEEDS --particles 1024 --grid $K --priors $SRC --by_n --json $O/$n.json \
            > $O/$n.txt 2>&1' _ {} < $OUT/jobs.txt
    }
    run $OUT "$KAP"
    # alpha-pop-exact[-s0], run later on the same streams (common random numbers; the first round also ran kappa 4
    # again in pw25 and H: identical rows):
    run figs/recall/s02/v4.3/screen3x kappa=alpha-pop-exact,alpha-pop-exact-s0
    # second round: the new rules with kappa 4 again; alpha-match / alpha-cum again (the count of changed window
    # weights); alpha-pop / alpha-pop-exact again (the clip share): every repeated row must be identical
    K3="kappa=4,alpha-opt-oracle,alpha-opt-oracle-tau,alpha-opt,alpha-opt-exact,alpha-opt-exact-rob"
    run figs/recall/s02/v4.3/screen3r "$K3,alpha-pop-exact-rob,alpha-pop-exact-fine"
    run figs/recall/s02/v4.3/screen3q kappa=alpha-match,alpha-cum
    run figs/recall/s02/v4.3/screen3p kappa=alpha-pop,alpha-pop-exact
    V=figs/recall/s02/v4.3
    $PY -m calib.recall.summarize_v43 $OUT --add $V/screen3x $V/screen3r $V/screen3q $V/screen3p --name summary_r2
    $PY -m calib.recall.summarize_v43 $OUT --add $V/screen3x --name summary          # the first round's summary
    $PY -m calib.recall.summarize_v43 $V/screen1
    # the segment-by-segment numbers of item 9 (ps100 and H, seed 1000): quick_theta_screen.screen_stream on one stream
    # (its alpha_t and the errors of its steps by segment and by fifth of the stream); no tool of their own

**Limits.** Screen only: no head, forecast, M1 or change detection uses the rules. Every weight rests on the
linear-Gaussian model of one batch (item 1): the exact projection bias can be far larger than the linearised one and
jumps between branches of the SSE; the derived optimum also assumes a calibrated prior, which the screen's filtered
prior need not be; batches of one regime and interval type share one bias, which adds up over the partial batches of a
closed segment and of a window (only alpha-cum pools it, and only in the query window). The pair estimate is a lag-one
cross moment, not an unbiased second moment; the robust variant's nu leaves out the noise of the smoothed theta (item
6). The exact rules' argmin on 25 points per quarter can pick another branch near a tie (item 6); 100 points per
quarter only make such ties rarer. sigma_eps = 0.2 is a setting of the fuser and equals the true noise sd of these
streams, so the -s0 variants and the alpha-opt rules use a correct noise floor here; at another noise level they
would not. Post hoc choices: alpha-bias-oracle-lin-s2 and the -s0 variants were added after the seed-1000 look at H
(the J scale), alpha-pop-exact[-s0] after the seed-1000 look at pw25, the second-round rules after the first-round
results on seeds 1000-1002, which are also among the validation seeds (1000-1009) on which the fuser's settings were
tuned; no held-out seeds were run. Three seeds: 2 degrees of freedom in every t interval, none corrected for
multiplicity. The segment-by-segment numbers of item 9 are of seed 1000 only. The pinned digests depend on the
numpy / scipy versions.

### v4.4 screen (2026-12-17): coverage by length, likelihood scale without the floor, generator options, launcher

Opt-in extension of the fast screen (sections "v4.1 fast screen" to "v4.3 screen") for the plan of 2026-12-17: (1)
weight a batch by the length of its input window instead of quarters reached / 4, and the fuser's likelihood scale
s_t^2 without the floor sigma_eps^2, next to the floor; (2) noise levels, non-cyclic streams (theta* always increasing;
no similar regime), long / short-term recurrence. Screen only: no head, profile or full run reads any of it; the driver
never passes the new fuser argument. Code: `calib/recall/quick_theta_screen.py` (--kappa cov-*, --s2, --sigma_eps,
--v44, query fields, reports), `calib/recall/theta_fuse_pf.py` (`ParticleThetaFuser(s2_mode)`, `batch_scale`),
`calib/recall/multiregime.py` (MRConfig v4.4 fields, `v44_check`, `_v44_key`, `trend_plan`, `cycle_plan`),
`calib/recall/summarize_v44.py` (new), `calib/recall/test_screen_v44.py` (new), launcher
`figs/recall/logs/s02_v44_run.sh` with job files `figs/recall/logs/s02_v44_<batch>.jobs`.

**Unchanged by default.** With none of the new options every stream, every random number and every printed table and
JSON is what it was: checked against the code of commit 77df4d3 (HEAD extracted to a scratch folder) on twelve command
lines (default, --gate off, kappa 4, --grid kappa=0,4,inf, a v4.3 rule, the alpha-oracle, design S, partial share /
width, no_reuse, drift with ind-all, recur with --grid lam, the wide b0 range): JSON and stdout identical; the stored
v4.3 output figs/recall/s02/v4.3/heldout10/H.json (seed 1010, kappa 4 and alpha-pop-exact-rob, both phases) is
reproduced exactly; the pinned digests of test_theta_gate_v42 and test_alpha_rules_v43 pass. MRConfig's v4.4 fields
are not in repr; the ones that change a stream go into `Stream.sid_extra` ("v44:..." after the v4.1 key, joined by
"|"), so the particle stream number (theta_fuse_pf.stream_id) is the old one exactly when no v4.4 option changes the
stream.

**A. Coverage by length** (`--kappa`, also `--grid kappa=...`; labels written exactly as for the numeric kappa):

    cov-len:K        c_t = hi - lo of the batch's design window [lo, hi] (known to the experimenter; not the truth)
    cov-range:K      c_t = max(x) - min(x) of the observed inputs
    cov-range-adj:K  c_t = min(1, (max(x) - min(x)) N / (N - 1)); N = 1: c_t = 0
    alpha_t = c_t ** K, alpha_t = 1 for c_t >= 1 (any K, the arithmetic of coverage_alpha)

The inputs of a batch are stratified, one per stratum of its window: x_i = lo + (hi - lo)(i + u_i) / N, so
E[max - min] = (hi - lo)(1 - 1/N), which -adj corrects. cov-range gives a full batch with few points a weight below 1
(N = 6 on [0, 1]: c_t is about 0.83, alpha_t about 0.48 at K = 4). cov-range-adj corrects the mean of max - min, but
its cap min(1, .) cuts the batches above 1 and keeps those below, so it too gives full batches weights below 1 (batch1
H: about half of the full batches, mean alpha_t on full windows about 0.94 at K = 4). The alphas go to the fuser with
every batch (`ParticleThetaFuser(kappa="given")`, as the alpha-oracle) on the stream number of every
finite K (the ungated job's), so a cov-* run shares the random numbers of kappa = 4. None of them reads the truth
(`kappa_oracle` false). In design H with the quarter-aligned windows (partial windows [0, 0.5], [0.25, 0.75],
[0.5, 1], inputs reaching exactly two quarters) cov-len:K equals kappa = K bit for bit (tested for K = 4 and 0); with
partial_start uniform or partial_width_range a window of width 0.5 can reach three quarters, where the two differ.
Report (JSON stream "alpha"/"cov", stream line): c_t quantiles and mean alpha_t on full windows (share below 1) and on
partial windows.

**B. Likelihood scale** (`--s2 {floor, nofloor, nofloor-df}`, default floor = as before; also `--grid s2=...`):

    floor       s_t^2 = max(sigma_eps^2, min_theta SSE_t(theta) / N_t)
    nofloor     s_t^2 = max(min_theta SSE_t(theta) / N_t, 1e-10)
    nofloor-df  s_t^2 = max(min_theta SSE_t(theta) / (N_t - 1), 1e-10)     (a batch of one point is refused)

min over the fuser's 1201-point grid on [0, 3]. 1e-10 (`theta_fuse_pf.S2_GUARD`) is only a guard against division
by zero; `s2_guard_hits` counts the batches where it binds (JSON "v44"/"s2"/"guard_hits"). The fuser argument
`s2_mode` defaults to "floor", which keeps the old arithmetic line for line. Without the floor min SSE / N is biased low
(a minimum over theta of N squared residuals), so a batch of N = 6 can get a scale below the noise variance and an
over-sharp likelihood; with the discrepancy of these streams s_t^2 is mostly several times the noise variance. Report
per stream (JSON "v44"/"s2"): s_t^2 / noise_sd^2 by batch size N and over all batches (mean, quantiles 5/25/50/75/95%,
share below 0.25), sigma_eps^2 / noise_sd^2, the mode and the guard count; for a batch stored as None (alpha_t = 0) the
number it would store. The v4.3 rules (alpha_rules) assume the floor (their J and alpha-opt use s_t^2 >= sigma_eps^2),
the tuned sigma_eps, noise sd 0.2 (bias oracles: SIGMA) and windows on the quarter grid: the screen refuses them with
--s2 other than floor, with --sigma_eps and with any v4.4 stream option.

**C. Generator options** (MRConfig fields, repr=False, validated by `multiregime.v44_check`; through `--cfg` or `--grid`):

- `partial_start = "uniform"` (design H): the start of a partial window ~ U[0, 1 - width] instead of the quarter grid
  {0, 0.25, ..., 1 - width}; None or "grid" = the grid. One uniform draw from the design stream instead of the choice.
- `partial_width_range = [lo, hi]` (design H, 0 < lo <= hi <= 1): width ~ U[lo, hi], then start ~ U[0, 1 - width];
  excludes partial_width and partial_start = "grid". Window ends are clipped at 1 against rounding.
- `a1_lo, a1_hi` (default 1.5, 3.0; equal values allowed: 5, 5 = the fixed amplitude of the BRPC paper): a1 ~ U[a1_lo,
  a1_hi] in sample_regimes, recurrence_plan, noreuse_plan, trend_plan and cycle_plan (one draw per regime whatever the
  range, so the other draws keep their place). With the defaults the draw is the old rng.uniform(1.5, 3.0).
- `noise_sd` (default 0.2 = SIGMA): y = f + noise_sd z; inputs, curves and the noise draws z are those of the default
  stream, so streams at different noise levels are paired (the stream number differs: noise_sd is in sid_extra).
  Places that assume 0.2: the bias oracles of alpha_rules (SIGMA; refused, B), FPConfig.sigma (the mean-curve fit) and
  the tuned sigma_eps (both set by --sigma_eps, D).
- `trend = "stairs" | "ramp"`: a non-cyclic stream whose theta* never decreases. One a1 ~ U[a1_lo, a1_hi] per stream
  (own random stream (seed, 61)), a3 = 5, segment k = regime k (never a revisit; every query is a first visit).
  stairs: a2_k = b0_lo + (b0_hi - b0_lo) k / (n_segments - 1), constant inside segment k; ramp: a2(t) = b0_lo +
  (b0_hi - b0_lo) t / (T - 1) at global batch t (no jump at segment boundaries; the batches read a2(t) directly, so the
  phase mode changes only the design and noise draws). Segment lengths are those of the default stream. make_stream
  refuses the stream if theta*_t decreases anywhere (none of the a1 in [1.5, 3] or a1 = 5 on [5, 9.5] or [3.5, 11.5]
  did: theta* rises from about 1.39 to 2.34 on [5, 9.5], 1.13 to 2.71 on [3.5, 11.5]); Stream.info["trend"] holds a1
  and the realised theta* range. Excludes drift, recur, no_reuse and cycle.
- `cycle = [P, R, G]`: G groups of P regimes, K = P G regimes from sample_regimes (with K = P G and the other settings:
  min_sep, confusable partners, a1 / b0 ranges) on a stream of its own (seed, 67); a block plays group g's regimes in
  order R times; the blocks go through the groups in order; the super-cycle (G P R segments) repeats until n_segments.
  The base draws (regimes, transition structure, segment lengths) are taken as before and the regimes and order
  replaced, so segment lengths and design draws are those of the default stream. Visit kinds (segment field
  visit_kind, block in block): first, short (previous visit in the same block), long (previous visit in an earlier
  block: the first return in a new super-cycle). [2, 2, 5] with 80 segments: 10 regimes, 4 super-cycles, first 10,
  short 40 (lag 2 segments), long 30 (lag 18). Works with drift, but a confusable partner only shares the drift sign
  of its base regime: each reflects independently at the drift bounds, so their separation can shrink (seed 1022: from
  0.3 to 0.054). Refused: P G < 2 n_confusable, P = 1 with R > 1 or G = 1 (a regime in consecutive segments), recur,
  no_reuse.
- `no_reuse` (v4.1) covers "no similar regime"; it uses the a1 range. Its feasible n_segments at d = 0.45 (v4.1: 10
  with the base b0 range, 18 with b0 in [3.5, 11.5]) also holds for seeds 1020-1022 (smoke test). no_reuse separates
  the phase-averaged curves of the regimes, not the aligned windows the method compares: a similar aligned window
  (dtrue_all <= 0.45) still exists for a third to over half of the segment starts (smoke, seed 1020: 48% of the
  queries with 10 segments, 53% with 18 and the wide b0 range). In the trend streams nearly every query has one (the
  previous segment; smoke: all). The summary splits these conditions by it (E: sim / nosim).

**D. Noise the method assumes** (`--sigma_eps X`, X > 0 or "true" = the stream's noise_sd; also `--grid sigma_eps=`):
sets the fuser's sigma_eps (the floor of B) and FPConfig.sigma of the mean-curve fit; default the tuned file (0.2).
JSON settings sigma_eps and fp_sigma; config v44 sigma_eps_src = tuned | given | true. --sigma_eps 0.2 gives the
numbers of the default exactly (tested). eps, beta, q, h and w_flat stay at their values tuned at noise 0.2 also with
--sigma_eps true (only the fuser's sigma_eps and the mean-curve sigma follow the noise): a run told the true noise is
not a run retuned for it.

**Query fields and JSON** (`--v44`, set by every v4.4 option): every query record adds seg (segment index), lag
(segments since the last visit of its regime; null at a first visit), vkind (cycle streams: first / short / long),
reg, matched (the grid rule retains an entrance, = k_grid > 0), N_t and width_t (batch t), alpha_t (the fuser's
weight of batch t), and true-curve window distances on the recall grid, D(a) = sqrt(mean_{r < n} sum_g h_g
(f_{a+r}(g) - f_{tau+r}(g))^2) (the arithmetic of multiregime.window_match): dtrue_top (the rule's top retained
entrance), dtrue_ret (minimum over the retained ones), dtrue_all (over every candidate), dtrue_same (over the
candidates of the current true regime), n_same; with the estimates and errors of every source as before (--steps).
Stream entries add "v44" (s2 report, sid_extra, Stream.info trend / cycle facts); config adds v44 (s2, sigma_eps,
sigma_eps_src, fp_sigma, noise_sd, kappa_kind); JSON version "v4.4 screen"; table titles add "s2 = ..., sigma_eps =
...". `--s2 floor` alone (without another v4.4 option) changes nothing.

**E. Summary** `python -m calib.recall.summarize_v44 --dir <folder> [<folder> ...] [--seeds ...] [--ref 4/floor
cov-len:4/floor] [--allow_missing] [--compare A:B ...] [--jobs FILE ...] [--out DIR]` -> DIR/tables.md, DIR/summary.csv
and DIR/seeds.csv (per-seed MAE and match rate of every condition, variant, source and split; DIR default <first
folder>/summary). Condition = file-name prefix before "__"; variant = "<kappa>/<s2>". Per condition and variant:
- MAE of distance, all and flat (= local) per seed first (both phases pooled), then the mean over seeds and the 95% t
  interval of the per-seed MAEs: a between-seed interval, not paired (it carries the seed-to-seed spread of the level).
- Differences are paired: per seed first, then the mean, the t interval of the per-seed differences and the two-sided
  one-sample t-test p: distance - flat and all - flat; every variant - the reference (the first of --ref the condition
  has) for each source on the same seeds.
- Splits: all, first visits, revisits, short- and long-lag revisits, n = 1, 2, 3. Conditions without any revisit query
  (no_reuse, trend) add sim (a truly similar aligned window exists: dtrue_all <= 0.45) and nosim (dtrue_all > 0.45),
  each with count, match rate, MAE of distance / all / flat and the differences. Cycle conditions add short_late /
  long_late (short- / long-lag revisits in the super-cycles after the first, seg >= G P R: the short-lag visits of the
  first super-cycle have little history) and a table short - long (per seed MAE short - MAE long, paired by seed) on
  all super-cycles and after the first.
- Match rate; matches at first visits (false matches; in streams without recurrence every query): share matched, error
  of distance and of local on those queries, their difference, dtrue_top (query counts: first visits for the share,
  matched first visits for the others); s_t^2 / noise variance by batch size (pooled share below 0.25, mean of the
  stream medians, guard hits) and the alpha of the cov-* rules on full and partial windows, both on the streams of the
  expected seeds. n_queries in summary.csv counts the queries a row's numbers come from: for variant - reference and
  --compare only those of the seeds paired with the other side.
- Holm within a family over the variants: (condition, split) for distance - flat and for all - flat; (condition,
  source, split) for variant - reference; (condition, source, restriction) for short - long; (A:B, source, split) for
  --compare. A test whose per-seed values are all exactly 0 leaves its family ("zero"); tests with bit-identical
  per-query inputs (the error vectors that enter them, on the same seeds) count once: the first in the order reference,
  then file order, stays, the others carry its adjusted p as "identical to X" (batch1 H and P: cov-len:4 = kappa 4 at
  every s2). Every table states its family sizes m; summary.csv has p_holm, holm_m and holm_note. Each condition also
  lists the variants whose per-query results are bit-identical in every source.
- --compare A:B: paired differences A - B per variant both have, every source and split (e.g.
  H_n0.1_sigtrue:H_n0.1_sig0.2: the method told the true noise against 0.2). Both sides must be the same streams: for
  every variant and seed both have, the queries (phase, t, n, theta*) agree exactly, else the summary stops; stream
  options that differ with equal queries (e.g. another noise level: same theta path and noise draws, other
  observations) are named in the table.
- Seeds and jobs: expected seeds --seeds (default: all found). A (condition, variant) without one of them, or a job x
  seed of the jobs file without its JSON (each folder's jobs.txt, the launcher's copy, or --jobs FILE ... against all
  folders; the launcher logs ALLDONE whatever the return codes, so the summary checks the files; a .json.part is a run
  in progress), stops the summary unless --allow_missing: then tables.md and stdout name the missing ones, comparisons
  use the seeds both sides have, and every cell with fewer seeds than expected says how many entered ("(2/3 seeds)").
- Numbers to 4 decimals. It also stops on a non-v4.4 or --grid file; on run settings that differ between any two runs
  of the summary (every seed, variant and condition, all folders: gate, oracle gate, v4.2 path, particles, horizon,
  phases, sources, tuned settings with the tuned file; sigma_eps aside), so that e.g. a leftover smoke JSON with 32
  particles is refused; on two runs of one condition with different configurations apart from kappa and s2 (stream
  options, design, sigma_eps, mean-curve sigma, noise sd as well); and on a seed twice.

**Launcher** `bash figs/recall/logs/s02_v44_run.sh <batch>` (batch1, batch2_noise, batch2_noncyclic, batch2_cycle).
SEEDS = "1020 1021 1022" in the script (validation seeds no earlier run used; extend the list there: finished JSONs are
skipped). One job per (line of the jobs file, seed): `quick_theta_screen --seeds <seed> <job options> --particles
1024 --horizon 3 --steps --priors distance all flat --by_n --v44` (both phases), 6 at a time (xargs -P 6), one thread
each; output figs/recall/s02/v4.4/<batch>/<job>__s<seed>.json (written as .json.part, renamed after rc 0) and .txt;
log figs/recall/logs/s02_v44_<batch>.log (START, DONE <job> s<seed> rc=..., since v5.2 MISSING <job> s<seed> for a job
without its JSON, ALLDONE; exit code 1 if one is missing). Smoke overrides (environment):
V44_SEEDS, V44_OUT, V44_LOG, V44_EXTRA (appended options), V44_NSEG, V44_P. Jobs:

- batch1 (64 jobs x 3 seeds): conditions H, Hu (partial_start uniform), Hw (partial_width_range [0.2, 0.9]), P
  (partial_share 1), Pu, Pw, Ha5 (a1 = 5), Pa5; variants kappa 4, cov-len:4, cov-range:4, cov-range-adj:4 at s2 floor,
  and kappa 4, cov-len:4 at nofloor and nofloor-df. Ha5 / Pa5 are not paired with H / P: the a1 range changes the
  rejection sampling of the regimes and with it the segment lengths (compare levels, not per-seed differences).
- batch2_noise (30 x 3): H and P at noise_sd 0.1, 0.2, 0.4, sigma_eps true and 0.2 (one setting at 0.2), s2 floor,
  nofloor, nofloor-df, kappa cov-len:4. (The noise 0.2 runs repeat batch1's H / P cov-len:4 numbers.)
- batch2_noncyclic (20 x 3): trend stairs with 80 and with 10 segments, ramp with 80, no_reuse 0.45 with 10 segments,
  no_reuse 0.45 with 18 segments and b0 in [3.5, 11.5]; H and P; kappa 4 and cov-len:4.
- batch2_cycle (8 x 3): cycle [2, 2, 5] with drift 0 and 2.5 (the rate of the P2 step 2c drift scenario); H and P;
  kappa 4 and cov-len:4.
- summaries: `python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/<batch> --seeds 1020 1021 1022`
  (batch2_noise has only cov-len:4, which is the default fallback reference; add `--compare H_n0.1_sigtrue:H_n0.1_sig0.2
  H_n0.4_sigtrue:H_n0.4_sig0.2 P_n0.1_sigtrue:P_n0.1_sig0.2 P_n0.4_sigtrue:P_n0.4_sig0.2`).

**Checks.** `python -m calib.recall.test_screen_v44` (defaults unchanged; cov-len:4 = kappa 4 and cov-len:0 = kappa 0
bit for bit; c_t and alpha_t by hand; s_t^2 of each mode by hand, the guard, refusals; generator options, trend, cycle;
query fields by hand; summary numbers by hand, Holm families with identical and zero tests, the --compare stream
check, cov alphas of the expected seeds, seed counts, jobs check, sim / nosim and short_late / long_late by hand,
refusals; launcher LF and syntax), and the earlier checks
test_quick_theta_screen, test_theta_gate_v42, test_alpha_rules_v43.

**Limits.** Screen only: known segment boundaries, no change detection, no forecast, no mixture. cov-len reads the
design window, which a real experiment knows but the observed inputs only approximate (cov-range / -adj). Without the
floor the likelihood of a small batch can be over-sharp (B). The trend streams have one a1 and a3 = 5 per stream and
phases that do not change their curves. Three validation seeds give 2 degrees of freedom per t interval. The
cov-range-adj cap keeps full-window weights below 1 (mean about 0.94 at K = 4). Ha5 / Pa5 are not paired with H / P.
eps, beta, q, h and w_flat are those tuned at noise 0.2 at every noise level and sigma_eps. no_reuse leaves similar
aligned windows for a third to over half of the segment starts (read its results by sim / nosim). In the cycle streams
with drift the confusable partners share the drift sign but reflect independently, so their separation can shrink
(seed 1022: 0.3 to 0.054).

### v4.4 track (2026-12-17): theta error through the whole segment, stage gain

Purpose. The screen's queries stop at n = horizon (3 in the v4.4 batches). To show the gain of recall at the early,
middle and late stage of a segment, the opt-in `--track` follows the theta estimate of distance, all and flat after
every batch of every segment with candidates, and `calib/recall/plot_stage_gain.py` plots MAE / RMSE against the batch
number n within the segment. Screen only. Files: `calib/recall/quick_theta_screen.py` (the option),
`calib/recall/plot_stage_gain.py` (new), `calib/recall/test_track_v44.py` (new), `figs/recall/logs/s02_v44_track.jobs`
(new; the launcher is unchanged).

**Definition (the method's continuation).** The full method (driver.head_step, an R1 head) searches at every batch
n <= m = 6 of a segment: each search step rebuilds the recalled learner from that step's retrieval
(theta_fuse_pf.search_build: the prior at tau filtered over tau..t); at n = m the head decides; after it the same
particles are reweighted, resampled and moved at every batch (step_update, forecast_move), with no further retrieval.
The screen's query at n is that search step, so the track continues it:

    n <= n_F = min(F, segment length):  the screen's query at n (retrieval refreshed; prior drawn and filtered over
                                         tau..t with the query's generator (seed, stream number, t, T_FILTER))
    n >  n_F:  the particles (th_i, w_i) of query n_F after batch tau + n_F - 1, then for every later batch s:
               systematic resample, transition T (move), w_i proportional to L_s(th_i) (alpha_s as stored);
               estimate = sum_i w_i th_i; the generator of query n_F continues, so the value at n equals
               filter_from(prior of query n_F, tau, t) with that generator
    error_p(n) = |estimate_p(n) - theta*_t|,  t = tau + n - 1

F = `--track_freeze`, default m (the method's decision). With F = m the values at n <= horizon are the steps' and at
horizon < n <= m those of a run with `--horizon m`, number for number (tested). `--track_freeze 3` gives the variant
"retrieval frozen at the horizon". A source that does not fire at its query keeps the local estimate; after n_F it
continues the local particles (flat = local). The sources share the generator and differ only through their priors
(common random numbers). Sources: distance, all, flat (`TRACK_SOURCES` = the references). No method reads the truth
(theta* only enters the error).

**Flags.** `--track N_MAX`: n = 1..min(segment length, N_MAX); off by default; only in a v4.4 run (`--v44` or another
v4.4 option). `--track_freeze F`: 1 <= F <= m, default m; F <= N_MAX. Refused: without a v4.4 run, F outside 1..m or
above N_MAX, `--track_freeze` without `--track`, a v4.3 rule (alpha-match / alpha-cum give alphas defined at a query
only). Only segments with candidates (those of the queries; the first segment has none).

**Output.** JSON stream "track": one record per (segment, n): seg, visit (first / rev), vkind, n, len, tau, t,
theta_star, frozen (n > n_F), n_freeze, matched (grid match at the query that gave the value: n, or n_F after it),
matched_F (at the query n_F), and per source {fired, est, err}; config v44 track, track_freeze. The stream line adds
"track: K records (n <= N_MAX, retrieval frozen after n = F)". Without `--track` every number, line and file is the
earlier one (18 command lines, defaults and every v4.4 option, against the code of 64d6304: JSON and stdout identical;
pinned digests in test_track_v44). Cost at 1024 particles, design H, 80 segments: about 22-24 s a stream with
`--track 20` against 19.5 s without (two processes at once).

**Plot and tables.** `python -m calib.recall.plot_stage_gain --dir <folder> [<folder> ...] [--seeds ...]
[--allow_missing] [--min_share 0.333] [--out DIR] [--no_plot]` -> per (condition, variant) and visit type (revisits =
the main figure, first visits apart) `<condition>__<variant>__<visit>.png` (200 dpi) and `.pdf`; `curves.csv` (every
n), `stages.csv` and `stages.md` (DIR default `<first folder>/stage`).
- per seed s, visit type, n and source: MAE_s(n) = mean_r e_r and RMSE_s(n) = sqrt(mean_r e_r^2) over the seed's
  records at n (both phases pooled);
- levels: mean over seeds, band = 95% t interval of the per-seed values (between seeds; drawn with >= 3 seeds);
- gains: distance - flat and distance - all of MAE_s and of RMSE_s, paired by seed (band = t interval of the per-seed
  differences; below 0 = recall better);
- segments at n = the records at n (all seeds and phases); the x axis stops at the last n with at least --min_share
  (1/3) of the segments at n = 1 (design H segments last 8-20 batches: about n = 16-17), and the figure says where and
  how many remain after it; dashed line: retrieval frozen after n = F; dotted: stage boundaries;
- stage table: early n = 1-3, middle 4-8, late n >= 9 (to the end of the segment or N_MAX): per seed MAE / RMSE over
  the seed's records of the stage (pooled over its segments and n: a long segment weighs more in the late stage), mean
  over seeds with the t interval (levels between seeds, differences paired), two-sided t-test p of the differences (no
  multiplicity adjustment);
- colours: distance blue, all orange, flat aqua (the first three slots of the colour-blind-safe reference palette); a
  gain line takes the colour and marker of the source it is compared with; markers differ by source.

**Launcher.** `bash figs/recall/logs/s02_v44_run.sh track`: jobs H, P, Ha5, Pa5 at cov-len:4 / floor with
`--track 20`, seeds 1020 1021 1022, output `figs/recall/s02/v4.4/track/`. The launcher puts its COMMON options
(`--particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44`) after the job's, so the job line adds
only `--track 20`; no conflict, since the freeze point is m, not the horizon. Summaries:
`python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/track --seeds 1020 1021 1022` (the queries) and
`python -m calib.recall.plot_stage_gain --dir figs/recall/s02/v4.4/track --seeds 1020 1021 1022` (the track).

**Checks.** `python -m calib.recall.test_track_v44`: the default output pinned (taken with the code before the option)
and equal to a tracked run apart from the track fields; tracked errors at n <= 3 equal to the steps and at n <= 6 equal
to a run with --horizon 6; the frozen value equals filter_from of the captured query-F prior with the query-F
generator, bit for bit, for distance and flat, and no query runs after F; refusals; the jobs file (LF, the four
jobs, each runs with the launcher's COMMON options on tiny streams); the plot script's arithmetic on
hand-made records (per-seed MAE, RMSE pooled over the phases, t intervals, paired gains, stage pooling, counts, axis
cut, figure files). test_quick_theta_screen, test_theta_gate_v42, test_alpha_rules_v43 and test_screen_v44 pass.
Smoke run of the jobs at 128 particles (seeds 1020-1022, about 3.8 s a stream with 2 workers): H revisits, MAE
distance - flat early -0.088, middle -0.010, late -0.002 (a smoke check, not a result).

**Limits.** Screen only, known boundaries. The screen filters theta particles with its own likelihood; the full
method's learner (and its discrepancy) is not run. The method moves its particles after the forecast (forecast_move) and reweights at the next
batch; the screen resamples, moves and reweights at the next batch: the same law. A segment shorter than F never
freezes. Late-stage numbers come from the longer segments only (see the counts).

### v4.5 borrow rules (screen) (2026-12-17): when, what and how much history to borrow

Purpose. Recall helps where regimes recur and costs where they do not (no_reuse streams, first visits): the method
must also be able to refuse history. v4.5 screens fixed borrow rules in the 1-D fast theta screen, all on the same
queries and random numbers: when to borrow (strict, accum, ugate), which history (pred) and how much (mix, a trust
weight lambda between the recalled and the local filter). No constant is tuned; the floor of s_t^2 stays. Screen
only: `calib/recall/quick_theta_screen.py` (`--borrow`), `calib/recall/borrow_rules.py` (new: the rule arithmetic, pure
functions shared with the dimension screen), `calib/recall/summarize_v45.py` (new), `calib/recall/test_borrow_rules.py`
and `calib/recall/test_borrow_v45.py` (new), `figs/recall/logs/s02_v45_borrow.jobs` (new). driver.py, the fuser and the
full runner are unchanged.

**Notation (the screen as it is).** Segment start tau (known), query after batch t = tau + n - 1. Candidates a: the
entrances of aligned windows of closed segments (a + m - 1 <= segment end, m = 6). Mean curve mu_b of batch b
(fingerprint.Fingerprinter: tempered theta weights w_k on 301 grid values theta_k, eta_theta = 0.1, sigma 0.2;
discrepancy on 12 support points Z with an SE kernel of variance 0.5 and length 0.15; mu_b = sum_k w_k [y_sim(., theta_k)
+ k(., Z) K_ZZ^-1 m_k]) on the 50-point grid g with weights h = 1/50, y_sim(x, theta) = sin(5 theta x) + 5 x.

    D_n(a)^2 = (1/n) sum_{r<n} sum_g h_g (mu_{a+r}(g) - mu_{tau+r}(g))^2
    method:  Q = {a: D_n(a)^2 <= eps^2}, eps = 0.45;  q(a) = softmax over Q of -beta n D_n(a)^2 (beta = 1), the 32
             largest with q >= 1e-4, renormalised;  prior pi_rec = (1 - w_flat) sum_a q(a) s_a + w_flat U[0, 3],
             w_flat = 0.02, s_a = the smoothed theta law of batch a (pf.smo[a]);  local = U[0, 3]
    filter of a prior (filter_from): M particles by one systematic draw; weights by L_tau; for s = tau + 1..t:
             systematic resample, move by T (truncated normal step q = 0.05, uniform jump h = 0.02), weights by L_s;
             log L_s(theta) = -alpha_s SSE_s(theta) / (2 s_s^2) (alpha_s of cov-len:4, s_s^2 with the floor)
    generator of a query: (seed, stream number, t, T_FILTER = 712), fresh for every prior: common random numbers.

**Rules** (`--borrow`; constants of `borrow_rules`). A rule that does not borrow keeps the local estimate.
- `original`: the method (= the distance source of the screen, number for number).
- `strict:E`: the method with eps = E (0.30, 0.20).
- `accum:K`: does not borrow for n < K (counts with local); n >= K: the method (its rule over the n aligned batches; at
  n = K = 3 the three batches). The pooled variant (one mean curve of the pooled points of the 3 batches against the
  candidate's pooled window) is left out: it needs a new mean-curve fit of every candidate window at every query.
- `mix:U:A`: rec = the method's prior, loc = local, both filtered from tau with the query's generator; with the
  predictive values u_s of batch s under each filter's particles before it assimilates s (at s = tau the prior draw,
  after it the resampled and moved particles; equal weights):

      log:    u_s = (1/M) sum_i exp(log L_s(theta_i))          (the fuser's own tempered likelihood)
      logpt:  u_s^(1/N_s)
      sq:     u_s = exp(-e_s / (2 s_s^2)),  e_s = (1/N_s) sum_x (y_x - (1/M) sum_i y_sim(x, theta_i))^2   (no alpha_s)
      lambda_0 = 0.5 where rec fires (else lambda = 0: local);  for s = tau..t:
          lambda <- lambda u_rec / (lambda u_rec + (1 - lambda) u_loc);  lambda <- (1 - A) lambda + A * 0.5
      estimate = (1 - lambda_t) mean_loc + lambda_t mean_rec

  A gated batch (alpha 0, no data) has u = 1 for both. Rules mix:log:0, mix:log:0.1, mix:logpt:0.1, mix:sq:0,
  mix:sq:0.1. The update in logs (borrow_rules.lambda_update): only ratios of u enter, so constant factors cancel.
  Hand check (test): lambda_0 = 0.5 with u_rec / u_loc = 0.2/0.8, 0.1/0.5, 0.2/0.6 gives 1/5, 1/21, 1/61 = 0.2,
  0.0476, 0.0164 (the specification's 0.0159 is a rounding slip).
  Relation to the present prior: the product of the u_s is the evidence Z of the batches tau..t under a filter's prior,
  so lambda_t (A = 0) = 0.5 Z_rec / (0.5 Z_rec + 0.5 Z_loc) is the posterior weight of rec in the mixture prior
  0.5 pi_rec + 0.5 U, and the mix estimate is that mixture's posterior mean. Since pi_rec already holds w_flat = 0.02 of
  U, the mixture is (0.49) sum q s_a + 0.51 U: mix:log:0 is in expectation the present method with w_flat = 0.51
  (about 0.5). Numerically (test_mix_wflat, 512 particles, 58 queries with a match): mean |mix:log:0 - filter of the
  w_flat = 0.51 prior| = 0.0033 against 0.0114 between that filter and original; the rest is Monte Carlo error.
- `pred` / `pred:nodelta`: matching by predictive density. For candidate a and aligned batch r < n (current batch
  tau + r, candidate batch a + r: the specification's "a's smoothed law" read as the law aligned with the current batch,
  as in D_n):

      log p_r(a) = log sum_i w_i prod_x N(y_x; y_sim(x, theta_i) + d_a(x), s2 + v_a(x))
      (theta_i, w_i) = pf.smo[a + r] (M particles);  s2 = the fuser's s_s^2 of batch tau + r (with the floor)
      d_a(x) = g(x)^T mbar,  mbar = sum_k w_k m_k                      g(x) = K_ZZ^-1 k(Z, x)
      v_a(x) = g(x)^T [C + sum_k w_k (m_k - mbar)(m_k - mbar)^T] g(x) + k(x, x) - k(x, Z) K_ZZ^-1 k(Z, x)
               (w_k, m_k, C: the mean-curve fit of batch a + r; C = the posterior covariance of the support values,
               the same for every theta_k; the middle term is the between-theta variance of the fit's mixture, the last
               the GP's conditional variance given the support; nodelta: d = 0, v = 0)
      S_n(a) = -(1 / sum_r N_r) sum_{r<n} log p_r(a)
      S_n(0) = the same with the flat theta law (the fuser's 1201-point grid on [0, 3], equal weights), d = 0 and
               v = k(x, x) = 0.5 (nodelta: v = 0)
      retained: S_n(a) < S_n(0), the 32 smallest S;  omega(a) = exp(-20 (S_n(a) - min S)) normalised
      prior: (1 - w_flat) sum_a omega(a) s_a + w_flat U  (the method's mixture with these weights)

  The theta law of the density (smoothed particles) and the theta weights behind d_a, v_a (the mean-curve fit) are two
  different laws; a coherent joint law would use delta given theta_i (the fit's m at theta_i, variance
  g^T C g + conditional) - not run. Same batches for matching and update: pred chooses with the densities of batches
  tau..t and the chosen prior is then filtered over the same batches, so the data count twice; the evidence is
  untempered while the update is tempered (alpha_s, the floor). Only an untempered evidence used as the weight of each
  candidate's own filtered posterior (p(a | data) proportional to the evidence, with the update's likelihood) would be
  a coherent joint update.
  Diagnostic (pred with the discrepancy): v_a does not depend on theta_i, so S splits exactly into
  S_var(a) = (1 / sum N) sum_r sum_x 0.5 log(2 pi (s2 + v_a(x))) and S_fit = S - S_var; per query the record has the
  Spearman correlation over the candidates between the mean v_a and S (negative: wide v_a favoured), whether the best
  candidate stays when v_a is replaced by the median of v over the candidates and points of each aligned batch, the
  Jaccard overlap of the two retained sets, and S_var, S_fit of the best candidate and of the median candidate.
  Arithmetic: E_ix = y_x - y_sim(x, theta_i) once per candidate and particle, sum_x (E_ix - d_x)^2 / var_x expanded
  (borrow_rules.pred_logp_quad); the terms of an aligned batch are computed once per segment.
- `pred+mix`: pred's prior as rec, then mix:logpt:0.1.
- `pred-chi:0.9` (added after the review, before the run): pred's S_n(a) for the ranking and the weights; the
  acceptance S_n(a) < S_n(0) replaced by an absolute adequacy test fixed in advance. With component i of a's
  predictive mixture (pred's density, with the discrepancy) for aligned batch r:

      z_ri(a) = sum_x (y_x - y_sim(x, theta_i) - d_a(x))^2 / (s2 + v_a(x))
      rho_ri  = w_i prod_x N(y_x; y_sim(x, theta_i) + d_a(x), s2 + v_a(x)) / p_r(a)   (responsibilities given the batch)
      Q_r(a)  = sum_i rho_ri z_ri(a);   z2_n(a) = sum_{r<n} Q_r(a) / N_tot,  N_tot = sum_{r<n} N_r
      accept a iff N_tot z2_n(a) <= chi2_0.9(N_tot) (the 0.9 quantile, N_tot degrees of freedom);
      retained: the 32 smallest S_n among the accepted, omega(a) = exp(-20 (S_n(a) - min S)) as pred

  Why the responsibilities (the average that is a proper chi-square under a's own model): under the density the
  component I ~ w and y | I ~ N(y_sim(., theta_I) + d_a, diag(s2 + v_a)), so z_rI ~ chi2(N_r) given I. A component drawn
  from rho has the joint law of (I, y), so z at that draw is exactly chi2(N_r), and under the product density the
  batches are independent, so the sum over r is exactly chi2(N_tot). Q_r is the conditional mean of that draw given the
  data: mean N_r, less dispersed (exactly chi2 for a point-mass theta law). The prior-weighted mean sum_i w_i z_ri adds
  the theta spread a second time (mean above N_r); the residual of the mixture's mean over its total variance
  (s2 + v_a + the theta variance of y_sim) has mean N_r but is over-dispersed (the points of a batch share theta).
  Simulated share of the model's own batches that the 0.9 test rejects (N = 20, 64 particles, theta spread 0 to 0.3;
  scratch check and test_borrow_rules): responsibilities 0.09-0.10, mixture mean 0.10-0.17, prior-weighted mean
  0.09-1.00. Arithmetic: borrow_rules.pred_chi_quad on pred's quadratic forms (no extra pass over the particles),
  pred_chi_accept (statistic, threshold, accepted), pred_select_ok; pred_chi(R, var, w) from residuals.
  Measured before the run (diagnostic on the screen's queries, n <= 3, design H, reset; not a result): as specified the
  test is more lenient than pred's reference. Accepted share of the candidates by true-curve distance (<= 0.45 /
  0.45-0.7 / 0.7-1.0 / 1.0-1.5 / > 1.5):

      seed 1021, 40 segments, 1024 particles:  original 0.37 / 0.05 / 0.02 / 0.006 / 0.001
                                               pred     0.99 / 0.74 / 0.37 / 0.18 / 0.06
                                               pred-chi 0.99 / 0.84 / 0.61 / 0.43 / 0.18
      seed 1020, 16 segments, 128 particles:   pred     1.00 / 0.91 / 0.65 / 0.21 / 0.09
                                               pred-chi 1.00 / 0.93 / 0.79 / 0.41 / 0.27
      seed 1020, 80 segments, 1024 particles, both phases (the full H job): see pred-chi:0.9:sig below.

  Two reasons. (1) s2 is the fuser's s_s^2: the fuser has no discrepancy, so its scale absorbs it (median 0.30 in the
  16-segment run, against the noise variance 0.04 = the mean-curve fit's sigma^2; the mean square of y about
  y_sim(theta*) is 0.38), while d_a and v_a model the discrepancy again; for the truly nearest candidate Q/N has median
  0.38 per point, far below the threshold per point (1.2-1.4 for N_tot = 60-20). (2) The responsibilities let the
  best-fitting particles of a wide smoothed theta law carry Q. Two variants were measured in a scratch diagnostic, seed
  1021 as above: the fit's sigma^2 in place of s2 (the noise under which d_a and v_a are derived) 0.68 / 0.22 / 0.21 /
  0.11 / 0.05; with also the mixture-mean statistic 0.61 / 0.11 / 0.07 / 0.04 / 0.01 (its size is 0.10-0.17, not 0.10;
  not implemented). The jobs run pred-chi:0.9 as specified (it documents the double counting) and the first variant:
- `pred-chi:0.9:sig`: pred-chi with sigma_fit^2 = the noise variance of the mean-curve fit (fp.cfg.sigma^2, 0.04; the
  noise under which d_a and v_a are derived) in place of the fuser's s2 everywhere: the density (so S_n, the reference
  S_n(0) with variance sigma_fit^2 + k(x, x), the ranking and the weights) and z, rho, Q - one predictive model
  y | i ~ N(y_sim(., theta_i) + d_a, diag(sigma_fit^2 + v_a)). The statistic is the responsibilities' (exactly sized).
  Not blind: the variant was chosen after looking at the acceptance shares of one 40-segment stream of validation
  seed 1021 (the table above). Size under its own model, inside a run: batches drawn from the predictive mixtures of
  three real candidates (component ~ w, y = y_sim(x, theta_i) + d_a(x) + N(0, sigma_fit^2 + v_a(x)) at the current
  batch's points), 1500 each: 0.095, 0.106, 0.101 rejected (test_borrow_v45). In the seed 1020 H job (80 segments,
  both phases, 1024 particles, n <= 3) it accepts 0.72 / 0.30 / 0.21 / 0.12 / 0.08 of the candidates by true distance
  (<= 0.45 / 0.45-0.7 / 0.7-1.0 / 1.0-1.5 / > 1.5; pred-chi:0.9 0.99 / 0.89 / 0.77 / 0.45 / 0.27, pred 0.98 / 0.83 /
  0.56 / 0.18 / 0.12, original 0.37 / 0.07 / 0.02 / 0.01 / 0.002) and borrows at 9 of the 18 queries without a truly
  similar window (pred 13, pred-chi:0.9 18, original 1). parse_rule: sig = True (pred-chi:L: sig = False).
- `ugate:0.9`: the method's eps; a is accepted iff Pr(D_n(a) <= eps | data) >= 0.9; weights: the method's softmax over
  the accepted (top 32, q >= 1e-4). Draws: per batch b, 200 joint posterior draws of its mean curve on the grid:
  k ~ Categorical(w) (the fit's tempered theta weights), u | k ~ N(m_k, C) (support values of the discrepancy), curve
  = y_sim(g, theta_k) + k(g, Z) K_ZZ^-1 u (its expectation is mu_b; the Cholesky factor of C + 1e-12 I, as in the
  dimension screen); generator (seed, stream number, b, T_UGATE = 717),
  so a batch has the same draws in every query and draws of different batches are independent. With draw j of every
  batch: D_j^2(a) = (1/n) sum_{r<n} sum_g h_g (f^j_{a+r}(g) - f^j_{tau+r}(g))^2; Pr = share of j with D_j^2 <= eps^2.
  E[D_j^2] = D_n^2 + the posterior spread of both curves, so the rule is strict by construction.

**Review notes (2026-12-17, before the run).**
(i) mix:logpt:0.1, hence pred+mix, is close to a fixed 50/50 average in the 1-D screen: lambda 0.51-0.53 whether the
retained set is the right regime or the wrong one (the review; seed 1020 of the check run below: 0.533 right, 0.525
wrong; pred+mix 0.531 / 0.521). The per-point power 1/N_s of a tempered value moves lambda little per batch, and the
fixed share pulls it back towards 0.5 at every batch. mix:log:0 separates, but weakly, in 1-D: 0.83 wrong against 0.92
right (the review; seed 1020: 0.82 / 0.89); alpha is about 0.06 on partial windows, which flattens the predictive values
of both filters alike. The summary has lambda with a right / wrong retained set (truth: wtrue >= 0.5 / < 0.5).
(ii) lambda is in-sample with respect to the selection: at query n the recalled prior is chosen with the batches
tau..t (D_n, or pred's densities, read them) and lambda is then replayed over the same batches tau..t. No later data
enter, so the rules stay causal, but lambda scores the chosen prior on the data that chose it.
(iii) pred's reference is lenient: S_n(0) (flat theta law, variance s2 + 0.5, no discrepancy mean) is about 1.15 nats
per point (the review). Accepted share of the candidates by true-curve distance 0.45-0.7 / 0.7-1.0 / 1.0-1.5 / > 1.5
(the review): pred 77-100% / 36-69% / 17-46% / 3-35%, the existing rule 5-24% / 0.5-8% / 0.3-4% / 0-3%; pred fires at
71-100% of the queries without a truly similar window. Where pred lowers the error without a similar window, an
unconditional population prior does about as well (the summary now puts pop-fallback beside every rule).
pred-chi:0.9 is the review's absolute test; as specified it does not tighten the acceptance, pred-chi:0.9:sig does
(above).

**Flags.** `--borrow RULE [RULE ...]` (repeatable, commas allowed; original is always added first; each rule once):
only in a v4.4 run (`--v44` or another v4.4 option); refused with a v4.3 rule and with `--grid`. `--borrow_horizon H`:
queries n = 1..min(segment length, H), 1 <= H <= m, default m = 6 (independent of `--horizon`, which keeps the steps);
accum:K needs K <= H. Without `--borrow` every number, line and file is the earlier one.

**Output.** JSON stream "borrow": one record per (segment with candidates, n): seg, visit, vkind, n, len, tau, t,
theta_star, reg, n_cand, n_same, dtrue_all (true-curve distance of the nearest aligned window), dtrue_same, k_grid, N_t,
alpha_t, est_local, err_local, dtrue_bins, and per rule: fired, est, err, k (retained set size), wtrue (weight on the
true regime), has; mix rules lam (lambda_t, 0 where rec does not fire) and est_rec; pred S0, S_min, n_below and (with
the discrepancy) rho_vS, top1_same, jaccard, k_med, v_top, v_med, Svar_top, Svar_med, Sfit_top, Sfit_med; pred-chi S0,
S_min, n_below (pred's; with :sig those of its own S_n with sigma_fit^2), n_acc (accepted), thr_pt (threshold /
N_tot), z2_top (z2 of the smallest S), z2_min; ugate
n_acc and p_top (the probability of the candidate with the smallest D_n); original, strict, pred, pred-chi and ugate
acc_bins. dtrue_bins / acc_bins (evaluation only): the candidates / the candidates the rule accepts before the cap of 32
(original and strict D_n <= eps, pred S_n < S_n(0), pred-chi the chi-square test, ugate the probability) by true-curve
distance in (0, 0.45], (0.45, 0.7], (0.7, 1.0], (1.0, 1.5], above 1.5. Config v44 borrow (rule list), borrow_horizon,
borrow_dtrue_bins. The
stream line adds "borrow: K records (R rules, n <= H)"; after the tables, per rule MAE and borrow share pooled over
seeds and phases (n <= horizon and n <= H). The truth (theta*, regimes, true curves) enters only errors and
diagnostics (tested by scrambling it).

**Summary** `python -m calib.recall.summarize_v45 --dir <folder> [...] [--seeds ...] [--nmax N] [--allow_missing]
[--out DIR]` -> `tables.md`, `summary.csv`, `seeds.csv` (DIR default `<first folder>/summary`). Per condition, rule
and split (all, first, rev, sim = dtrue_all <= 0.45, nosim), queries n <= N (default the run's horizon 3), per seed
first (phases pooled), then over seeds: MAE (between-seed t interval), rule - original and rule - flat (paired by seed:
mean, t interval, two-sided t-test p), fired (in nosim and first: mismatch rate; in rev: match rate), wtrue, lambda
(0 where rec does not fire) and lambda where it fires, the pred diagnostic; by n (every n <= H): MAE, the differences,
fired, lambda. Primary table: nosim queries and revisit queries side by side per rule. No multiplicity adjustment.
Comparators beside every rule: local (flat) and pop-fallback, the population comparator of the same query from the
stream's steps (n <= the run's horizon 3; it keeps the local estimate where it does not fire), with rule - pop
(paired by seed) in the primary (nosim, rev) and first-visit tables; a line per condition "beats local at nosim": the
seeds with MAE(rule) < MAE(local) at nosim. mix rows: lambda where rec fires with a right / wrong retained set (truth:
wtrue >= 0.5 / < 0.5; per seed, then over seeds). Accepted share of the candidates by true distance (all / nosim
queries; per seed the sum of accepted over the sum of candidates of the bin) for original, strict, pred, pred-chi and
ugate.

**Launcher.** `figs/recall/logs/s02_v44_run.sh` gained an opt-in `V44_JOBS` (a jobs file instead of
`s02_v44_<batch>.jobs`; default unchanged; refused without `V44_OUT`). Jobs `s02_v45_borrow.jobs`: H, P (batch 1) and
H_nr10, P_nr10, H_nr18w, P_nr18w (batch 2 non-cyclic), all cov-len:4 / floor with the v4.4 options of those jobs,
`--borrow_horizon 6 --borrow` and the 15 rules (the specification's 13, pred-chi:0.9 and pred-chi:0.9:sig); seeds
of the launcher
(1020 1021 1022). Run:
`V44_JOBS=figs/recall/logs/s02_v45_borrow.jobs V44_OUT=figs/recall/s02/v4.5/borrow V44_LOG=figs/recall/logs/s02_v45_borrow.log V44_P=4 bash figs/recall/logs/s02_v44_run.sh borrow`,
then `python -m calib.recall.summarize_v45 --dir figs/recall/s02/v4.5/borrow --seeds 1020 1021 1022`.

**Checks.** `python -m calib.recall.test_borrow_rules` (lambda by hand, fixed share, log values, pred densities
against a brute-force product, pred_score with unequal batch sizes, selection, acceptance shares; pred-chi against
brute-force responsibilities, a point-mass law, the threshold, pred_select_ok, and its simulated size) and
`python -m calib.recall.test_borrow_v45`: default
output pinned and equal to a run with --borrow apart from the borrow fields; original and local = the steps (n <= 3)
and a --horizon 6 run (n <= 6), strict:0.45 = original, accum:3 = local then original; filter_trace = filter_from bit
for bit; every lambda and mix estimate recomputed from the two traces; a wrong match (history at theta 2.5, current
1.0): lambda below 0.15 from the first batch on, the mixture's error within 0.01 of local; a right one: lambda 0.97;
the w_flat = 0.51 equivalence; fit_post = Fingerprinter.fit, log p_r(a) and S_n(0) against brute force; at one
query inside a run every candidate's S_n, S_n(0), the retained set and weights (through the estimate of the filter they
start), the pred+mix lambda and estimate, pred-chi and pred-chi:0.9:sig (S_n, S_n(0) with sigma_fit^2 for the
latter; z2, threshold, accepted, estimate) recomputed by brute force, and the sig test's size under its own model;
ugate recomputed from the cached draws; truth scrambled -> every rule's estimate, firing, set and lambda unchanged;
refusals; jobs file and the launcher's V44_JOBS-without-V44_OUT refusal; summarize_v45 on hand-made records
(pop-fallback, beats local, lambda right / wrong, accepted shares included). The earlier checks pass (pinned digests
unchanged after pred-chi, pred-chi:sig, the acceptance bins and the Cholesky jitter); 18 default command lines against
the code before
the option identical (JSON and stdout; checked before this revision).

**Cost and smoke.** One process alone, 1024 particles, borrow horizon 6, design H (80 segments), seed 1020: with the
15 rules 130 s per stream (reset 130.0 s, random 128.6 s; job 268 s); with 14 rules (before pred-chi:0.9:sig) 112 s;
the first measurement with the 13 rules gave 171 s and 161 s (the machine's load from other jobs differs between these
measurements); 19.5 s without --borrow. P_nr18w 11-12 s per stream (13 rules). pred-chi adds no pass over the
particles (its statistic comes from pred's quadratic forms), only the filter of its retained set where that differs
from pred's; pred-chi:sig adds one more quadratic form per candidate and particle (sigma_fit^2) and its filter. pred's
densities (every candidate, particle and point) are about half of the cost. JSON of an H job 6.7 MB (1.0 MB without; the
acceptance bins added about 1 MB). The batch (6 conditions x 3 seeds = 18 jobs) needs about 30-40 minutes of one
core, H and P most of it; with V44_P=4 about 10-15 minutes. The acceptance shares of that H job: under
pred-chi:0.9:sig above.
Smoke run of the jobs through the launcher (64 particles, H and P with 12 segments by V44_NSEG, one worker): 18 jobs in
5.4 minutes, summary written. Seed 1020, 1024 particles, design H, both phases, n <= 3 (a check of the code, not a
result): MAE over all queries original 0.054, local 0.153, strict:0.30 0.056, strict:0.20 0.083, accum:3 0.137,
mix:log:0 0.078, mix:sq:0 0.079, mix:logpt:0.1 0.098, pred 0.036, pred:nodelta 0.093, pred+mix 0.088, ugate:0.9 0.138;
borrow share at revisits 0.99 (original), 0.30 (ugate:0.9), 1.00 (pred); at queries without a truly similar window
0.06 (original), 0.72 (pred). One seed only, and only 18 of its 474 queries (n <= 3) have no truly similar window
(1 and 13 of them borrowed): no conclusion on pred or on any rule.

**Limits.** Screen only, known boundaries. mix needs two filters per query and pred a density per candidate, particle
and point (the dominant cost). The predictive values of mix use the tempered likelihood (log, logpt) or no tempering
(sq), as specified; with cov-len:4 partial windows weigh little in both filters alike. pred's d_a, v_a and theta law
come from two fits (see above); its evidence counts the same batches as the update. ugate's draws include the fit's
tempered theta spread, which dominates D_j^2, so it rarely accepts. Three seeds: trends only.

### v5.2 negative transfer (1-D screen) (2026-12-20): flat weight, adaptive trust weights, soft gate

Purpose. Keep the early gain of recall at revisits without losing at first visits and on non-recurring streams (negative
transfer), and ask whether an adaptive trust weight beats the best FIXED flat weight. Questions, settings, metrics, the
choice on the validation seeds and the success conditions were fixed before any run: `docs/notes/v52_spec.md`. Opt-in
in the 1-D fast theta screen: `calib/recall/borrow_rules.py` (rule arithmetic, shared with the PlantSim screen:
`RULES_V52`, `is_v52`, `proj_log_value`, `logit_path`, `sgate_weights`), `calib/recall/borrow_v52.py` (new: filters, rules
and records of a v5.2 run), `calib/recall/quick_theta_screen.py` (`--borrow v52`, `--borrow_full`; hooks only),
`calib/recall/test_borrow_v52.py` (new), `figs/recall/logs/s02_v52.jobs` (new). The driver, the fuser and the full runner
are unchanged, and so is every run without a v5.2 rule and without `--borrow_full` (checked against tag recall-v5.1).

**Rules** (notation of "v4.5 borrow rules (screen)": query after batch t = tau + n - 1, D_n(a), s_a = the smoothed law of
batch a, U = U[0, 3], w_flat = 0.02). A rule with one filter starts it from the prior (1 - W) sum_a w_a s_a + W U:

    rule            history batches a and weights w_a                                        W            borrows
    flat            none                                                                    1            never (= local)
    original        the method's retained set and weights q(a)                              0.02         set not empty
    wflat:W         as original; W = 0, 0.02, 0.1, 0.25, 0.5, 0.51, 0.75, 1                 W            set not empty, W < 1
    pooled          every candidate, equal weights (= the source all-always)                0.02         always
    last            batch tau - 1, the last one of the previous segment                     0.02         always
    sgate:K, :all   the K smallest D_n(a)^2 without the threshold (all: every candidate),   1 - lambda   always
                    w_a proportional to exp(-beta n D_n(a)^2);  lambda = S / (S + exp(-beta eps^2)),
                    S = mean over them of exp(-beta D_n(a)^2);  beta = 1, eps = 0.45, so lambda <= 0.5505
    oracle-cand     ORACLE: argmin_a (1/n) sum_{r<n} (theta*_{tau+r} - theta*_{a+r})^2      0.02         always

wflat:0.02 is original and wflat:1 is flat, number for number. The other rules combine two filters, rec (original's
prior) and loc (U), with lambda_0 = 0.5 where rec borrows and lambda = 0 (local) where it does not:

    mix:U:A         v4.5: mix:log:0, mix:log:0.1, mix:logpt:0.1
    pmix:C          theta_{j,s} = the mean of filter j's particles before it assimilates batch s (j = rec, loc),
                    L_{j,s} = (1/N_s) sum_x (y_x - y_sim(x, theta_{j,s}))^2                      (no discrepancy)
                    logit lambda_t = logit lambda_0 - C sum_{s=tau..t} alpha_s N_s (L_{rec,s} - L_{loc,s}) / (2 s_s^2)
                    estimate = (1 - lambda_t) mean_loc + lambda_t mean_rec;   C = 0.25, 1, 4
    oracle-switch   ORACLE: loc or rec, whichever has the smaller |error| at this n (a tie: loc)

alpha_s (the coverage weight) enters pmix once; alpha_s = 0 leaves lambda unchanged. The log odds are summed and turned
into lambda only for the estimate, so a lambda that rounds to 0 or 1 can come back. In a v5.2 run this holds for mix without a
share too (mix:log:0; both screens, every n): the v4.5 recursion of lambda itself, kept in v4.5 runs, never leaves a
rounded 0 or 1 (seed 902 with two particles: lambda 1 where the log odds are -34).

**The identity behind the fixed-weight grid (H1).** rec's prior holds w_flat of U already, so with H = sum_a q(a) s_a

    lambda_0 [(1 - w_flat) H + w_flat U] + (1 - lambda_0) U  =  (1 - W) H + W U,    W = 1 - (1 - w_flat) lambda_0.

With one transition kernel and the same (possibly tempered) likelihood factors for both filters, the posterior weight of
rec after tau..t is lambda_0 Z_rec / (lambda_0 Z_rec + (1 - lambda_0) Z_loc), Z_j = prod_s u_{j,s}, which is the
recursion of mix:log:0. Under exact filtering mix:log:0 is therefore the fixed weight wflat:0.51 and adapts to nothing
that wflat:0.51 does not. Particles add resampling error. A fixed share or logpt changes the weights and breaks the
identity. Checks (test_mix_wflat): on a 401-point grid with tempered factors the largest difference is 7e-16 (share 0.1:
0.009; logpt: 0.063); with 8192 particles the difference is Monte Carlo error (t statistics over 16 generators: root mean
square 0.89 over 16 queries, 1.07 expected). On one H stream at 1024 particles (seed 10, neither a validation nor a fresh
seed) the mean |mix:log:0 - wflat:0.51| is 0.0014 to 0.0016 for n = 1, 2-3, 4-6 and above, and the mean signed difference
at most 2e-4 in size: differences between rules of this size are particle noise of a single query.

**Horizon.** n = 1..min(segment length, 6): retrieval refreshed at every batch, as before. `--borrow_full` adds n = 7..segment
length: the retained sets, their weights and sgate's lambda stay those of the query n = m = 6, and the filters of that
query go on (particles, weights and generator; nothing is drawn again), as do the log values behind lambda of mix and
pmix. The estimate at n > 6 is thus filter_from of the query-6 prior over tau..t with the generator of query 6.

**Queries.** Every rule is evaluated at the same queries with common random numbers (generator (seed, stream number, t,
712)); a rule that does not borrow has the exact local estimate. Segments without a candidate, skipped before, are
recorded with no_hist = true: every rule, pooled, last, sgate and the oracles included, is the local estimate. The filters
of a query are stored by flat weight, history batches and weights.

**Flags.** `--borrow v52` = `borrow_rules.RULES_V52`, or any of its rules, also together with v4.5 rules (which keep their
numbers; mix without a share up to rounding). `--borrow_full` needs `--borrow` and the borrow horizon m. A run with either
writes the fields below and is refused with `--kappa alpha-oracle` (the alphas read the truth, so every rule would). Example:
`conda run -n BRPC python -m calib.recall.quick_theta_screen --seeds 10 --particles 1024 --design H --kappa cov-len:4 --s2
floor --v44 --borrow v52 --borrow_full --json out.json` (writes out.json; prints the usual tables, then one pooled table
of the v5.2 rules as a reading aid; NTR_0 and the false recall "fired nosim" there for n <= 3, "early", and for all queries
with history).

**Output.** JSON stream "borrow", one record per segment and n, with the v4.5 fields and

    per query   no_hist, frozen (n > 6), c_t = hi - lo of the batch's input window (1 = full batch), N_next = points of the
                next batch of the same segment, fc_se_local, dL, de
    per rule    hmass, fc_se; pmix also logit (the log odds behind lam)

    fc_se   = sum_x (y_x - y_sim(x, est))^2 over the next batch (a theta-only forecast; fc_se_local: from est_local);
              null with N_next at the segment end
    dL, de  = L_rec - L_loc and |theta_rec - theta*_t| - |theta_loc - theta*_t| at batch t, both of the means before the
              filters assimilate it; null where original does not borrow (evaluation only)
    hmass   = history mass of the rule's prior: 0 where it does not borrow, else 1 - W (lambda for sgate);
              lambda_0 (1 - w_flat) = 0.49 for mix and pmix. lam (mix, pmix) is the posterior weight of rec.

no_hist records have null dtrue_all and dtrue_same and no dtrue_bins; frozen ones repeat dtrue_all, dtrue_same, k_grid, k, wtrue and has of
n = 6 and leave out dtrue_bins and acc_bins. Config v44.v52: version, full, m, wflat, lam0, beta, eps, oracles.

**Choices the specification leaves open.** (i) A rule borrows (`fired`) when its prior holds history, so wflat:1 never
does, and oracle-switch does only where it takes rec. (ii) hmass of mix and pmix is that of the mixture prior they are
(0.49, as wflat:0.51), not of rec's prior alone (0.98). (iii) Equal theta* distances in oracle-cand (windows of one regime
at the same phase are equal exactly) go to the smaller response distance, as in the source oracle-1. (iv)
`--borrow_full` with a borrow horizon below m is refused: the freeze point is n = m.

**Reading notes.** pmix compares two point predictions: at n = 1 loc's is y_sim at the mean of U (theta = 1.5), not the
spread of U, so the first step rewards rec for being nearer to the data than theta = 1.5. At n <= 6 rec is chosen with the
batches tau..t and lambda then replays the same batches (as in v4.5, review note ii); only the factors after n = 6 score a
retained set on batches that did not choose it. sgate always borrows, so its firing rate says nothing: use hmass.

**Launcher.** Ten jobs: H, P (recurring), H_nr10, P_nr10, H_nr18w, P_nr18w (non-recurring), H_stairs80, P_stairs80
(increasing drift) at cov-len:4 / floor with the options of the v4.4 jobs, and H, P at `--kappa 0` (`__k0_floor`: no
coverage weighting; flat is then the paper's Original BRPC). Validation seeds 1020-1022, fresh seeds 1030-1032 after the
choice is frozen; on the Mac with `tools/mac/bin` first on PATH, or through `tools/mac/job.sh`:
`V44_JOBS=figs/recall/logs/s02_v52.jobs V44_OUT=figs/recall/s02/v5.2/borrow V44_LOG=figs/recall/logs/s02_v52.log V44_SEEDS="1020 1021 1022" V44_P=4 bash figs/recall/logs/s02_v44_run.sh borrow`
(writes `<condition>__<variant>__s<seed>.json` and `.txt`; finished JSONs are skipped). At the end the launcher logs `MISSING
<job> s<seed>` for every job of the list without its JSON, then ALLDONE, and exits with 1 if there is one, so `job.sh` marks
only a complete run as done.

**Checks.** `python -m calib.recall.test_borrow_v52 [test ...]`: six command lines without v5.2 options give the JSON (key
order included) and the text of the code at recall-v5.1 (once also by hand at production size: H, 30 segments, 1024
particles, 15 v4.5 rules, the raw JSON equal up to its run times); in a v5.2 run the v4.5 rules keep their v4.5 entries (mix
without a share up to rounding; its lambda = the accumulated log odds also where the old recursion sticks at 1); every
rule's prior, filter (n <= 6 and after), lambda, log odds, hmass, fc_se, dL and de recomputed from the definitions at every
query of a stream; pooled = all-always, oracle-cand = oracle-1; truth scrambled: only the oracles change; the identity
above; no_hist records; alpha = 0; the printed table; refusals; the jobs file; the launcher's exit code.

**Cost.** One process of two on an M1 Pro (other jobs running), 1024 particles: 25-28 s per H or P stream of 80 segments
(1134 batches; the same stream without `--borrow`: 13 s), 2 s for nr10, 4 s for nr18w; JSON 15 MB per 80-segment job
(two phases). The ten jobs of one seed: 3.2 minutes with two workers, about 100 MB.

### v4.4 dim screen (2026-12-17): dimension of theta and x, and real data (PlantSim)

Purpose.  The fast theta screen of v4.1-v4.3 (calib/recall/quick_theta_screen.py) is one-dimensional.  The v4.4 dim
screen asks whether the method (retrieval of past windows by mean-curve distance, mixture of their smoothed theta laws
as the prior of the current segment) still lowers the theta error when x lives in [0, 1]^dx and theta in [0, 3]^dtheta,
for (dx, dtheta) = (1, 1), (2, 1), (2, 2), (5, 1), (5, 2), (5, 5); whether eps = 0.45 still separates same from
different regimes; how many particles the fuser needs; and how the screen behaves on the repository's real PlantSim
data.  Code: calib/recall/dim_screen.py (screen, problem family, fuser), calib/recall/dim_real.py (PlantSim adapter),
calib/recall/dim_summarize.py (tables), calib/recall/test_dim_screen.py (checks).  Nothing existing is changed; the
1-D modules are not imported by the screen (the tests compare against them).

#### Problem family (AddSinFamily)

Coordinate j of x belongs to theta group k(j) = j mod dtheta (n_k coordinates, w_k = n_k / dx).  With
s(theta) = E sin(5 theta X) = (1 - cos 5 theta) / (5 theta) and nu(a) = E X cos(aX) = (cos a - 1) / a^2 + sin(a) / a,
X ~ U[0, 1]:

    y_sim(x, theta) = (1/sqrt dx) sum_j [sin(5 theta_k(j) x_j) + 5 x_j] + (1/dx - 1/sqrt dx) sum_j [s(theta_k(j)) + 2.5]
    f(x; phi)       = (1/sqrt dx) sum_j [a1 x_j cos(a2_k(j) x_j) + 5 x_j] + (1/dx - 1/sqrt dx) sum_j [a1 nu(a2_k(j)) + 2.5]
    y = f(x; phi) + N(0, 0.2^2)

Normalisation.  The second sums are intercepts (constant in x) that replace the mean of each coordinate's term, so any
function of this form, h(x) = (1/sqrt dx) sum_j [h_j(x_j) - E h_j] + (1/dx) sum_j E h_j, has under U[0, 1]^dx

    E h = mean_j E h_j,   Var h = mean_j Var h_j,   ||h||^2 = (mean_j E h_j)^2 + mean_j Var h_j.

When every coordinate carries the same function these are the 1-D numbers.  Consequences: (1, 1) is the 1-D problem of
multiregime exactly; signal (sd over x of y_sim), discrepancy norm ||f - y_sim(theta*)|| and regime-to-regime distances
keep their 1-D size in every case (measured on seed 1020, reset:

    case        ||f - y_sim(theta*)|| (median)  sd_x y_sim (median)  regime distance min / median  median min SSE/N
    (1,1)       0.586                           1.471                0.074 / 0.973                 0.302
    (2,1),(5,1) = (1,1)                         = (1,1)              = (1,1)                       0.300 / 0.320
    (2,2)       0.536                           1.516                0.205 / 0.807                 0.246
    (5,2)       0.542                           1.527                0.204 / 0.780                 0.262
    (5,5)       0.503                           1.521                0.192 / 0.890                 0.146
); every (dx, 1) case has the 1-D objective,
so its theta* path and regime distances equal those of the 1-D regime; noise stays 0.2.  What does change with the
dimension: each theta_k is informed by its share w_k of the signal variance only, and a batch of N points covers
[0, 1]^dx more thinly.

Regimes: a1 ~ U[1.5, 3]; per group b0_k ~ U[5, 9.5], b1_k = b0_k + U[-1, 1], a2_k(s) = b0_k + (b1_k - b0_k) s / 29 at
phase s.  Structure as multiregime.make_stream (K = 10: 8 at pairwise mean-curve distance >= 0.25 plus 2 confusable
partners shifted by +-0.3 in every b; transitions rho_s 0.25, p_struct 0.9; 80 segments of 8-20 batches; phase mode
reset or random).  Batches: N = 20 (--batch fixed) or N = 20 dx (--batch grow); with probability 1/2 the window is
[0, 1]^dx, else every coordinate gets its own [c_j, c_j + 0.5], c_j uniform on {0, 0.25, 0.5}; inputs a Latin hypercube
in the window.  The (1, 1) stream equals make_stream(seed, MRConfig(design="H", batch_sizes_H=(20,))) bit for bit
(test).  Why not the repository's high-dimensional simulators: run_synthetic_orthog_highdim_deltaCmp.py
(sin(theta'x_{1:k}) + 0.15 theta'x_{1:k}) and run_synthetic_highdim_projected_diag.py (additive ridge features, linear
in theta) do not contain the 1-D problem as a case, so no case of theirs could be checked against the 1-D screen.

#### theta* and identifiability

theta* of a batch is the L2 projection on the full input domain:

    J(theta) = ||f - y_sim(theta)||^2 = (sum_k w_k m_k(theta_k))^2 + sum_k w_k V_k(theta_k),
    g_k(x; theta_k) = a1 x cos(a2_k x) - sin(5 theta_k x),  m_k = E g_k,  V_k = Var g_k,

(1-D means over 401 points, theta on the 3001-point grid of multiregime).  dtheta = 1: multiregime.theta_star's
arithmetic.  dtheta > 1: exact coordinate descent on the grid (each coordinate set to its exact grid minimiser given the
others until nothing changes; J couples the coordinates only through the scalar sum_k w_k m_k) from 2^dtheta starts
(the 2 best local minima of each group's own 1-D objective) and 32 Sobol starts; the best end point is theta*.
Identifiability: gap_rel = (J_2 - J_1) / J_1, J_2 the best local minimum farther than 0.05 from theta*_k of the profile
J(theta_k | theta*_{-k}), smallest over k.  Check (python -m calib.recall.dim_screen --check_theta --dx DX --dtheta DT
--seeds 1020 1021 1022 --n_segments 40; every (regime, phase) of 6 streams):

    case             (regime, phase)  check                     gap_rel min / q05 / median   share gap < 0.2  2nd minimum at
    (1,1)=(2,1)=(5,1)  1179           -                         0.164 / 0.218 / 0.985        0.031            1.78 (theta near 0)
    (2,2)            1246             brute force: identical    0.084 / 0.127 / 0.334        0.181            1.74
    (5,2)            1246             brute force: identical    0.077 / 0.117 / 0.345        0.211            1.74
    (5,5)            1171             +512 starts: identical    0.059 / 0.063 / 0.126        0.798            1.80

theta* is unique in every case (all starts end in the same point for dtheta > 1; brute force and the larger search
agree everywhere); no case has near-equal minima (no gap below 5%); the second minimum is always the far low mode
(theta_k near 0, the mode the 1-D fuser already knew).  The relative profile gap shrinks roughly like 1/dtheta: each
coordinate carries only w_k of the signal variance, so J_2 - J_1 along a coordinate is about w_k times the 1-D gap,
i.e. the data must work harder per coordinate, but theta error stays meaningful.  (2,1) and (5,1) have the 1-D objective
exactly (test: theta* = multiregime.theta_star).

#### Mean curves and distances

Generalised fingerprint.Fingerprinter: tempered weights w(theta) proportional to exp(-0.1 SSE(theta) / (2 0.2^2)) on
a theta set (dtheta = 1: the 301-point grid; dtheta > 1: 4096 scrambled Sobol points of [0, 3]^dtheta), plus the GP
discrepancy with an additive SE kernel sum_j (0.5 / dx) exp(-(u_j - u_j')^2 / (2 0.15^2)) and 12 support points per
coordinate (the Fingerprinter's projected-process fit per coordinate block; prior precision dx K_ZZ^{-1} per block,
residual covariance sum_j (1/dx)(k(X_j, X_j) - Q_j) + 0.2^2 I).  The mean curve is evaluated on a FIXED point set P:
64 scrambled Sobol points of [0, 1]^dx (seed 4242; --n_eval) instead of the 50 midpoints, and
e(i, j) = mean_P (mu_i - mu_j)^2, D^2(a) = mean_{r < n} e(tau + r, a + r).  With --eval mid and dx = 1 the mean curves
equal fingerprints() to 1e-14 (test).  Search unchanged: eps = 0.45, beta = 1, m = 6, top 32, q_floor 1e-4 (tuned
file figs/recall/s02/v4o/tuned_v4o.json, alt e0.45), not retuned.

#### Particle fuser in dtheta dimensions (ThetaPF)

    log L_t(theta) = -alpha_t SSE_t(theta) / (2 s_t^2)
    s_t^2:  floor       max(0.2^2, min SSE_t / N_t)       (the 1-D fuser's rule)
            nofloor     min SSE_t / N_t
            nofloor-df  min SSE_t / (N_t - dtheta)
    (In this family the floor almost never binds: min SSE_t / N_t has median 0.15-0.32 against 0.2^2 = 0.04, share below
     0.04: 0-0.4% for dtheta <= 2, 2% at (5, 5) with N = 20; where it never binds in a stream, floor and nofloor are the
     same fuser (aliased, computed once; one binding batch makes them separate fusers with nearly equal numbers), and
     the s_t^2 comparison is effectively nofloor vs nofloor-df.  The discrepancy (norm about 0.5-0.6) sets s_t^2.)
    min SSE_t: dtheta = 1 the 1201-point grid of [0, 3] (the fuser's); dtheta > 1 the 1201-point grid per coordinate,
               exact coordinate descent from the 4 best of 512 Sobol points (checked against brute force on the 301^2
               subgrid for dtheta = 2: never worse).
               Second review: min SSE from 4 starts is a multistart approximation, not the grid minimum.  Against 64
               starts on 150 evenly spaced batches per case (seed 1020, reset): identical at (2,2) and (5,2), fixed
               and grow; (5,5) fixed: 64 starts lower in 15.3% of the batches, relative excess of the 4-start value
               median 0, mean 0.5%, 95% quantile 3.0%, max 18.7%, above 2% in 5.3% and above 5% in 4.0% of the
               batches; (5,5) grow: lower in 2.7%, max 5.1%, above 2% in 1.3%; 128 starts never beat 64.  The review's
               case ((5,5), seed 1020, fixed, reset, t = 540): 3.3938 against 3.1180, s_t^2 8.8% too large. Effect on
               one 20-segment (5,5) fixed stream (seed 1020, reset, same random numbers, 64 starts patched in):
               variant floor | mean at revisits, MAE distance 0.1595 -> 0.1557, all 0.1639 -> 0.1626, flat 0.2123 ->
               0.2123, distance - flat -0.0528 -> -0.0566; over the 6 variants distance - flat moves by -0.0002 to
               -0.0039 (revisits and all queries), i.e. the 4-start search understates the gain slightly; (2,2) and
               (5,2) are unaffected.
    alpha_t = c_t^4 (--kappa 4; inf = binary gate), c_t of the batch's window:
            vol   c_t = prod_j (hi_j - lo_j)        mean  c_t = mean_j (hi_j - lo_j)
            (dx = 1: both = the window length = quarters / 4 for these windows; a full batch has c_t = 1.
             For a partial batch at dx = 2 / 5: vol 0.25 / 0.031 (alpha 0.0039 / 1e-6, practically gated),
             mean 0.5 (alpha 0.0625, as in 1-D).)
    transition (product density): per coordinate, independently, with prob 1 - h a Gaussian step sd q truncated to
            [0, 3], with prob h a uniform draw; q = 0.05, h = 0.02;
            T(theta, theta') = prod_k [(1 - h) phi((theta'_k - theta_k)/q) / (q Z_k(theta_k)) + h / 3].
            Jump hazard per particle and batch: 1 - (1 - h)^dtheta = 0.020 / 0.040 / 0.096 at dtheta = 1 / 2 / 5, i.e.
            at dtheta = 5 9.6% of the particles jump in some coordinate at every move (h is the 1-D tuned value, kept
            per coordinate, not rescaled; this widens every law, the borrowed ones included).
    history: bootstrap filter over each closed segment from M Latin-hypercube draws of [0, 3]^dtheta, then the FFBSm
            smoother with the product density (O(M^2 dtheta) per batch); M = --particles = 1024.
    query: prior (1 - 0.02) sum_a q_a s_a + 0.02 U[0, 3]^dtheta, M_query particles by one systematic draw, filter over
            tau..t, estimate = posterior mean after batch t.  M_query (--M_query) is separate from the history's M
            (only the FFBSm is O(M^2); the query filter is O(M_query)): 65536 for dtheta >= 2, M for dtheta = 1, the
            same for every source and case.  The first likelihood is evaluated once per distinct particle (the
            borrowed part repeats history particles; same numbers, test).
            Common random numbers: one generator per (seed, stream number, t) for every source and variant, and a
            second one (tag 713) for the coordinates k >= 1 of the flat component, whose number of draws depends on
            the source (it used to come from the first generator, so the filter noise differed between sources at
            dtheta >= 2; dtheta = 1 draws nothing from it).  The generator's state after a query is the same for
            every source (test).
    carry (baseline, source "carry"; default for the PlantSim streams, --sources ... carry elsewhere): one filter over the
            whole stream per variant, M_query particles, flat start at batch 0, then resample, move with the usual
            transition and reweight at every batch, no reset at the segment boundaries (its own generator, tag 714, the
            same for every variant); the query at t uses its posterior mean after batch t.
dtheta = 1 reproduces theta_fuse_pf.ParticleThetaFuser draw for draw (s_t^2, history filter and smoother, prior
sample, filter; test).  Sources: distance (the method), all (every candidate, equal weights, fires with the distance
rule), all-always (the same at every query with candidates), flat (U[0, 3]^dtheta = local), carry (above).  A source
that does not fire counts with flat.  Error per query: MAE = mean_k |est_k - theta*_k|, RMSE = sqrt(mean_k (est_k - theta*_k)^2).

Particle count.  First check (seed 1020, reset, 30 segments, batch 20, variant nofloor | mean; one M for history and
query; "bias" = mean over queries of MAE(1024) - MAE(4096) with its standard error):

    case   MAE flat 1024 / 4096   bias flat        bias distance    ESS after batch tau, flat prior (q05)
    (2,2)  0.2198 / 0.2172        +0.0026 (0.0062) +0.0014 (0.0029) 6 / 25 particles
    (5,2)  0.2722 / 0.2695        +0.0026 (0.0050) +0.0087 (0.0039) 6 / 17 particles
    (5,5)  0.3937 / 0.3269        +0.0668 (0.0208) +0.0673 (0.0187) 1 / 1 particle

M = 1024 for the query filter is NOT usable at dtheta = 5, for absolute errors or for comparisons between priors: a
review run found the gain distance - flat (mean over n) -0.157 at M = 1024 and -0.112 at M = 65536, with 4096 not
converged either (after the first batch from a flat prior the posterior is far narrower than [0, 3]^5 and almost all
particles get no weight).  Hence the query filter has its own count, M_query = 65536 for every dtheta >= 2 case and
every source; the history keeps M = 1024 (its FFBSm is O(M^2)).  With M_query = 65536 the median ESS / M_query after
batch tau at (5,5), N = 20 is 0.0007-0.0097 for the flat prior (about 45-640 particles) and 0.43-0.50 for the distance
prior (smoke runs, seed 1020).
History check at dtheta = 5 (seed 1020, reset, 30 segments, batch 20, variant nofloor | mean, M_query = 65536; flat is
identical in both runs, the history does not enter it; per query, 4096 minus 1024, standard error in brackets):

    source       revisits: MAE 1024 / 4096   difference       source - flat 1024 / 4096   all queries: difference
    distance     0.2046 / 0.1979              -0.0067 (0.0107)  -0.1109 / -0.1177          -0.0102 (0.0083)
    all-always   0.1563 / 0.1146              -0.0417 (0.0120)  -0.1593 / -0.2010          -0.0357 (0.0118)

History M = 1024 is adequate for the distance prior at dtheta = 5 (the change is inside the noise), but not for the
uniform mixture over all candidates: a better history lowers all-always (and all, which is the same where it fires) by
0.04, so at M = 1024 the secondary comparison distance - all at (5,5) is biased towards distance by about 0.035.  The
history filter itself is starved at its first batch as well (history ESS/M 5% quantile 0.002 at 1024, 0.001 at 4096).
History M = 4096 costs 241 s instead of 22 s per variant on this 30-segment stream (about +50-65 min per full (5,5)
stream with 4-6 variants); the main launcher keeps 1024 and has the switch HIST_M_D5; the particle launcher repeats the
check at full length on 3 seeds for (2,2), (5,2), (5,5) (history 1024 / 4096 at query 65536, and query 16384 / 65536).
These history-4096 runs (variant nofloor | mean, batch fixed, phase reset) are a sensitivity check only: they do not
give the prespecified secondary comparison (floor | mean, both phases, both batch designs), which comes from the main
runs at history 1024, with the bias above.

#### Agreement with the 1-D screen

(1, 1), seed 1020, 40 segments, M = 512, design H with batch 20, kappa 4, floor (test_dim_screen): the same 117
queries with identical retained-set sizes as quick_theta_screen.screen_stream on the midpoint set; mean errors
distance 0.0467 vs 0.0464, all 0.0531 vs 0.0520, flat 0.1395 vs 0.1389 (differences within Monte Carlo error: the two
use other random draws).  With the 64-point Sobol set the match rate is the same (0.949).

#### eps = 0.45 in higher dimensions (not retuned)

Retrieval only (mean curves and selections, no fuser; seeds 1020-1022 x reset / random, 80 segments; per seed, then
the mean over seeds; same-in-Q = share of the candidate windows of the current true regime inside Q, other-in-Q = share
of the other regimes' windows inside Q, wtrue = weight of the retained set on the true regime where Q is not empty):

    case   batch    revisits: match  same-in-Q  other-in-Q  wtrue  (n=1/2/3 match)      first visits: match  other-in-Q
    (1,1)  20                 0.997  0.474      0.075       0.564  1.000/1.000/0.990                  0.654  0.078
    (2,1)  20                 0.992  0.537      0.071       0.591  0.998/0.995/0.983                  0.623  0.102
    (2,1)  40                 0.994  0.565      0.074       0.609  0.998/0.995/0.988                  0.623  0.096
    (2,2)  20                 0.975  0.430      0.040       0.670  0.995/0.983/0.948                  0.519  0.060
    (2,2)  40                 0.973  0.453      0.041       0.681  1.000/0.979/0.940                  0.469  0.048
    (5,1)  20                 0.979  0.462      0.053       0.593  1.000/0.976/0.962                  0.574  0.057
    (5,1)  100                0.995  0.654      0.080       0.654  1.000/0.993/0.993                  0.611  0.098
    (5,2)  20                 0.932  0.384      0.035       0.658  0.983/0.943/0.869                  0.426  0.040
    (5,2)  100                0.970  0.607      0.052       0.728  0.993/0.960/0.957                  0.475  0.064
    (5,5)  20                 0.762  0.145      0.011       0.724  0.907/0.748/0.631                  0.173  0.007
    (5,5)  100                0.867  0.340      0.013       0.820  0.902/0.871/0.829                  0.191  0.012

Reading: eps = 0.45 still separates (the share of other-regime windows inside Q falls from 0.075 to 0.011-0.013 and the
weight on the true regime rises from 0.56 to 0.72-0.82), but it becomes stricter with dtheta: at (5,5) with N = 20 only
76% of revisit queries match (63% at n = 3) and 15% of the true regime's windows pass, because the mean curves of a
20-point batch in [0, 1]^5 are noisier (median smallest D^2 to a window of the true regime 0.021 at (1,1), 0.161 at
(5,5)).  Larger batches (N = 20 dx) restore part of it (match 0.87, same-in-Q 0.34).  At first visits (no window of the
true regime exists) the false-match rate falls from 0.65 to 0.17-0.19.  Not tuned, as asked; a per-dimension eps would
be a separate decision.  (Script: the --retrieval_only mode of dim_screen prints the same numbers per stream.)

#### Real data

Facts (physical_data.csv, factory_aggregated.npz, nn_std.bundle.joblib, calib/run_plantSim_v3_std.py,
calib/v3_utils.py; rcam_stream_windjump.csv, calib/run_rcam_bocpd_pf.py, calib/run_rcam6d_bocpd_pf.py):

PlantSim.  x = (W, R, M1, M2, Q), integers (W 10-15, R 50-100, M1 and M2 1-3, Q 50-100), i.i.d. rows, modes 0 and 1
use the same x at the same t; y = NetRevenue, signed log1p then standardised (y_s); theta = customer inter-arrival time
CustomerLbd_min, standardised (mean 15.5875, sd 8.3900 of the npz train split); simulator = the repository's MLP
emulator (6-128-64-32-1, ReLU) on [x_s, theta_s], trained on factory_aggregated.npz (2000 runs, theta 1-30 min integer,
x box W 10-30, R 50-150, Q 50-150; only 157 npz rows fall in the physical x box).  The bundle holds CUDA tensors: it is
loaded with map_location = cpu (on this CPU-only torch the runner's own loader fails).  The runner's batch is 4 rows
(300 batches per mode), its prior U[3, 21] min, sigma_eps 0.05, the truth of a batch = mean theta of its rows.
  mode 0: theta(t) = 11.5 + 8.5 sin(2 pi t / 400) min (3-20 min, period 400 rows = 100 batches, 3 periods): no
    changepoints; every level is passed 6 times (rising and falling), and the quarter-period paths repeat EXACTLY every
    400 rows on fresh rows (max difference between visits 0.0000 min).
  mode 1: staircase 5, 10, 15, 20, 25, 30 min, 200 rows each, changepoints at rows 200, 400, 600, 800, 1000 (batches
    50, 100, ...), every jump +5 min: monotone, NO level is revisited; 25 and 30 min lie outside the runner's prior.
  mode 2: not in the csv; the runner builds it from mode-0 rows with seeded jumps, and its backward jumps re-emit the
    same rows: not used.
  Noise: y is deterministic given (x, theta) (two mode-1 rows with equal x and theta give the same revenue); the
    effective noise is the emulator error.  Misfit y_s - y_sim(x, theta_true): mode 0 mean +0.010, RMS 0.120; mode 1 mean
    +0.016, RMS 0.100 (sd of y_s 0.70 / 0.56), i.e. about 17% of sd(y); per mode-1 level RMS 0.12, 0.19, 0.045, 0.030,
    0.040, 0.047 for 5 ... 30 min.  The response is not monotone in theta (peak near 13 min; above 15 min the curves
    are almost flat in x), so theta near 9 and near 19 min give the same mean level; small batches can leave the
    likelihood bimodal.
RCAM wind jump.  y = Va + theta exactly (closed-form simulator, no observation noise, no discrepancy): theta = y - x on
  every row; x = airspeed (3-d, nearly constant); theta = 3-d wind, a segment level plus N(0, 0.3^2) jitter per row;
  6 levels at rows 0, 600, ..., 3000 (jumps 2.5-15.5 m/s), rows 3000-5999 theta = 0 (an artifact of the generator,
  num_segments = 5); no level is revisited (closest pair 2.5 m/s apart).  The csv is the runner's output; its inputs
  (an external PSim-RCAM file) are not in the repository.  NOT suitable: nothing recurs, and theta is read off one row,
  so there is nothing for recall to do; dim_real refuses it with this reason.

Adapter (calib/recall/dim_real.py; --real NAME): PlantProblem (dx = 5, dtheta = 1, theta box in theta_s, errors
reported in minutes), batches of 4 consecutive rows in original order, truth = the runner's batch mean.  Physical x box
hard-coded as the design ranges W 10-15, R 50-100, M1 1-3, M2 1-3, Q 50-100 (physical_data.csv spans exactly this box).
    plant0         DRIFT EXAMPLE, NOT A RECALL TEST.  mode 0; segments = quarter periods (25 batches); theta is
                   continuous at the constructed boundaries t = 100, 200, ... (there is no changepoint, the boundaries
                   come from the known theta path); label = quarter type (4 types, 3 visits each); prior [3, 21] min.
    plant1         NON-RECURRING CONTROL.  mode 1; segments at the known changepoints; no revisit (every query a first
                   visit); prior widened to [1, 30] min (the npz range).
    plant1-replay  RECURRENCE TEST, SEMI-SYNTHETIC (label and every table): mode-1 rows cut into 4 disjoint 50-row
                   chunks per level (first 48 rows = 12 batches), the 24 chunks in a seeded order with no level twice in
                   a row, each level's chunks in their original order; no row is used twice (checked); every level
                   visited 4 times.
    Noise sd sigma = 0.10 in the mean curve AND as the floor of s_t^2: the emulator's held-out error, RMS of
    y_s - y_sim(x, theta) on the npz TEST rows of the runner's split that lie inside the physical x box: 0.1029 over 24
    rows (mean +0.022; all 400 test rows: 0.189, most outside the box).  This uses neither a physical row nor a true
    theta of a stream (the misfit at the true theta, 0.10-0.12, is evaluation information and is not used).
    Mean curve on the 64 Sobol points of the physical x box; GP part on x mapped to [0, 1]^5 by that box.  No input
    windows: --cov none (alpha_t = 1).
    Response scale (rule fixed in advance; simulator, prior box and evaluation points only): S^2 = mean over the 64
    points of Var_theta y_sim(x, theta), theta ~ U(prior box) (301-point grid); c = S_1D / S with S_1D = 0.6135 computed
    the same way for the 1-D problem (its 64 Sobol points, theta on [0, 3]).  plant0 S = 0.3520, c = 1.743; plant1 and
    plant1-replay S = 0.4081, c = 1.503.  y and y_sim are multiplied by c in the mean curves (so in the search);
    eps = 0.45, beta = 1 and k_var = 0.5 stay the synthetic values; the fuser is not scaled.  Every PlantSim stream is
    run scaled (primary) and unscaled (--mc_scale 1, label "[unscaled]", shown beside it; same random numbers).
    Carry-over baseline on every PlantSim stream (source carry): the posterior carried across the segment boundary with
    the usual transition, no reset.  On plant0 this is the natural learner (theta drifts continuously).
    Intervals: plant0 and plant1 are fixed data (the seeds change only the particle noise): means over seeds, no
    interval and no p value, plus a per-segment table of the differences.  plant1-replay: the interval is over replay
    orders of the same rows (one order per seed).
Smoke runs (seed 1020, M = 1024, all with sigma 0.10; not results; scaled / unscaled):
    plant0  other quarter types' windows inside Q at revisits 0.171 / 0.389, first visits 0.239 / 0.417 (match rate 1.0
            in both: neighbouring quarters share their theta values, so first visits always find a near window);
            MAE (floor | none, all queries) distance 0.938, flat 0.894, carry 0.776 min: the carry-over learner is the
            best on this drift stream, as expected.
    plant1  first-visit match rate 0.60 / 1.00, other levels' windows inside Q 0.139 / 0.322; the borrowed prior then
            starts with ESS/M 0.001-0.003 (history from other levels) and distance - flat is +0.06 to +0.08 min.
    plant1-replay  revisits: match 1.000 / 1.000, same level inside Q 0.976 / 1.000, other levels 0.116 / 0.294, wtrue
            0.818 / 0.684; first visits: match 0.40 / 0.60.
The scale makes the search selective on PlantSim (other-regime windows in Q fall by a factor 2-2.5); the errors move
little on these single-seed smoke runs.

#### Flags (python -m calib.recall.dim_screen)

--dx, --dtheta (1 <= dtheta <= dx); --batch fixed|grow, --batch_size 20 (grow: 20 dx); --seeds; --phase reset random;
--n_segments 80; --particles 1024 (history M); --M_query auto|NUMBER (query and carry filters; auto = 65536 for
dtheta >= 2, M for dtheta = 1); --horizon 3 (must stay <= m = 6: a longer horizon lets the last historical
entrance's window reach the current segment's first batch; a guard goes into the code after the runs);
--s2 floor nofloor nofloor-df; --cov vol mean (synthetic default) | none
(real default); --kappa 4 (inf = gate); --eval sobol|mid, --n_eval 64; --sources distance all all-always flat [carry]
(default: without carry for the synthetic family, with carry for the real streams); --mc_scale auto|NUMBER (response
scale of the mean curves; auto = S_1D / S for real streams, 1 for the family; 1 = unscaled, label "[unscaled]");
--real plant0|plant1|plant1-replay (rcam refused with the reason), --real_batch 4; --json PATH (atomic write; one
stream per file); --check_theta (theta* check); --retrieval_only (mean curves and selections, no fuser).  Variants
(--s2 x --cov) share stream, mean curves and selections; variants with the same likelihood are computed once
(dx = 1: vol = mean).

#### Commands

    python -m calib.recall.test_dim_screen            # all checks; --quick skips the 1-D comparison and PlantSim
    bash figs/recall/logs/s02_v44dim_run.sh           # main runs (84 streams, see below)
    bash figs/recall/logs/s02_v44dim_ess.sh           # particle check at dtheta >= 2: history 1024 vs 4096, query 16384 vs 65536
    python -m calib.recall.dim_summarize --dir figs/recall/s02/v4.4dim --seeds 1020 1021 1022 --out figs/recall/s02/v4.4dim/summary.md

Main launcher jobs: 11 synthetic case-batch combinations ((2,1), (2,2), (5,1), (5,2), (5,5) x fixed / grow, and (1,1)
fixed only: grow = fixed at dx = 1) x 3 seeds x reset / random = 66 streams, plus plant0, plant1, plant1-replay x 3
seeds x scaled / unscaled = 18 streams; history M = 1024, M_query = 65536 for dtheta >= 2.  Both launchers: SEEDS is
one variable (1020 1021 1022 now; extend it and rerun, finished JSONs are skipped), xargs -P 5 (main) and -P 4 (particle check), atomic JSON writes, the
job list in <out>/jobs.txt, log lines DONE <job> rc=<code> and ALLDONE (figs/recall/logs/s02_v44dim_run.log,
s02_v44dim_ess.log), LF line endings.  Do not kill only the supervising bash: its python workers survive, and a restart
starts their unfinished jobs again next to them (finished JSONs are safe, atomic writes; the duplicates waste CPU and
memory); stop the workers too before restarting.

#### Summary and the comparisons fixed before the runs

dim_summarize first checks completeness of (seed, phase) against the launcher's jobs.txt (every job's JSON, and
every record in it against the job: version, seed, phase, dx, dtheta, batch rule, N and segments or the real stream
and its rows per batch, label, M, M_query, scale, variants; the records load() discards are listed) and the consistency
of the settings inside every case and of the tuned settings over all cases; an incomplete case gets means only, no
interval, p value or Holm entry (the Holm family is then the complete cases, and the summary says so); variants that
are aliases in every record of a case (identical likelihoods) are one row (| escaped in table cells).
Per seed first (the queries of both phase modes pooled; --phase to split), then over seeds.
    primary    revisit queries (all n), variant floor | mean, MAE difference distance - flat: mean over the 3 seeds,
               paired 95% t interval and paired t test over seeds (2 degrees of freedom), Holm across the 11 synthetic
               case-batch combinations;
    secondary  the same for distance - all (Holm across the 11 within this comparison).
Everything else is labelled DESCRIPTIVE: other variants, first visits, the n = 1, 2, 3 split, RMSE, all-always and
carry, retrieval, ESS, and the real streams.  Real streams: plant0 and plant1 are fixed data (the seeds change only the
particle noise): means over seeds without interval or p value, and the per-segment differences (distance - flat,
distance - all, distance - all-always, distance - carry, carry - flat); plant1-replay: intervals labelled "over replay
orders of the same rows".  All numbers with 4 decimals.

Run time per stream (history M = 1024, M_query = 65536 for dtheta >= 2 and 1024 for dtheta = 1, all variants (4-6
distinct fusers), 80 segments, about 1100 batches; measured on 20-segment streams of seed 1020 (reset) with 2 of these
processes and other runs on the 12-thread machine, times 4.1; the PlantSim streams measured at full length):

    case   batch 20     batch 20 dx
    (1,1)  0.4 min      - (not run: = batch 20)
    (2,1)  1.3 min      1.0 min
    (5,1)  1.2 min      1.4 min
    (2,2)  10.6 min     9.6 min
    (5,2)  7.7 min      21.7 min
    (5,5)  18.3 min     26.8 min
    PlantSim  about 0.3 min per stream (15-19 s; 3 variants, 5 sources)

The query filters dominate at dtheta >= 2 (65536 particles; cost ~ N dx per likelihood).  Cost reductions that leave
the numbers unchanged: the first likelihood once per distinct particle, all = all-always where both fire (the same prior
and generator); the float32 simulator in the particle likelihood at dtheta > 1 is not exact: it changes results
very slightly (review: at (5,5), seed 1020, fixed, reset, t = 540, float64 changes 10 of the 65,536 final particles
and the MAE by 3.3e-6).  Main launcher (84 streams): about
10 h of CPU, about 1.7-2 h on 6 workers (heaviest first: the 12 (5,5) and 6 (5,2) grow streams start first; the
longest stream is about 27 min).  With HIST_M_D5 = 4096: about +11 h of CPU, about 3.5-4 h on 6 workers.  Particle
launcher (27 streams, one variant each): about 2.5 h of CPU, about 30 min on 6 workers (the (5,5) and dtheta = 2 history
4096 streams, about 12-13 min each, dominate).
Memory: peak working set 0.36 GB for a 10-segment (5,5) grow stream at M_query = 65536; the stored history laws
add about 54 MB per variant over a full stream, so about 0.6-0.7 GB per worker at full length (estimate), under 4.5 GB on
6 workers.

Run in order by figs/recall/logs/s02_v44dim_all.cmd (main runs, then the particle check; log s02_v44dim_all.log, ALLBATCHES
at the end; rerunning it resumes).  5 and 4 workers instead of the 6 of the time estimates above, to leave memory free.

#### v4.5 borrow rules (PlantSim)

Question (v4.5 "when to borrow"): with few observations, when is history worth borrowing, which history, and how much.
The rules of the v4.5 specification on the PlantSim streams of the dim screen; the 1-D screen has the same rules
(quick_theta_screen.py --borrow, section "v4.5 borrow rules (screen)"), and the formulas that do not depend on the
screen are shared (calib/recall/borrow_rules.py: rule parsing, lambda path with fixed share, predictive values, the
mixture estimate, pred densities / scores / selection, ugate acceptance).  Code here: calib/recall/dim_borrow.py (the
rules on the dim screen's filters, smoothed laws and mean curves), hooks in dim_screen.screen_stream (borrow=...:
setup before the first segment, query after the sources of every query, result into the record key "borrow"),
`--borrow RULE ...` (or all), default off: without it every record and number is unchanged (test: pinned digest of the
v4.4 code's record, and the sources' numbers are identical with and without --borrow).  Every rule's filter is the
screen's query filter with the screen's generators (common random numbers: original = the source distance, query by
query; two rules with the same prior give the same numbers).  No rule reads the truth; fired, retained set, weights,
lambda and estimate come from the data, the errors and match diagnostics are computed afterwards.

Notation: query after batch t = tau + n - 1 of a segment; candidates a = entrances of closed segments (windows of
m = 6 batches); D_n(a)^2 = mean_{r < n} e(tau + r, a + r) (mean curves, scaled responses); existing rule: Q = {D_n^2 <=
eps^2}, eps = 0.45, weights softmax(-beta n D_n^2) (beta = 1), top 32 with q >= 1e-4; prior of a selection (a_j, q_j):
rec = (1 - w_flat) sum_j q_j s_{a_j} + w_flat U(box) (s_a = smoothed theta law of the entrance batch, w_flat = 0.02);
loc = U(box) (the flat / local learner); the fuser's likelihood log L_s(theta) = -alpha_s SSE_s(theta) / (2 s_s^2)
(s2 = floor: s_s^2 = max(0.10^2, min SSE_s / N_s) on PlantSim, alpha_s = 1).
    original       the existing rule.
    strict:E       eps = E (0.30, 0.20).
    accum:3        no borrowing for n < 3 (counts with flat); for n >= 3 the existing rule on the n aligned batches.
    accum-pool:3   (added; cheap) for n >= 3 one mean curve fitted to the pooled points of the n aligned batches, the
                   candidate's pooled window likewise: D^2(a) = mean_P (mu_pool(tau..t) - mu_pool(a..a + n - 1))^2, then
                   the existing rule with this D^2 (weights softmax(-beta n D^2)).
    mix:U:A        two filters from tau with the query's generator: rec (the existing selection) and loc; lambda_0 = 0.5
                   where rec fires, else lambda = 0 (local).  For s = tau..t, before the filters use batch s:
                       lambda <- lambda u_rec / (lambda u_rec + (1 - lambda) u_loc),  lambda <- (1 - A) lambda + A / 2
                   u = the filter's predictive value of batch s under its particles before s (the prior draw at tau,
                   evaluated once per distinct particle with the counts as weights; equal weights after the
                   resample-move step at s > tau):
                       log    u = sum_i w_i exp(log L_s(theta_i))           (the fuser's own tempered likelihood)
                       logpt  u^(1 / N_s)
                       sq     u = exp(-e / (2 s_s^2)), e = mean over the batch of (y - sum_i w_i y_sim(x, theta_i))^2
                              (alpha does not enter; = 1 on PlantSim)
                   factors common to both filters cancel in the ratio.  Estimate after t: (1 - lambda_t) mean_loc +
                   lambda_t mean_rec, lambda_t after the update with batch t (recorded per query).  Runs: log:0, log:0.1,
                   logpt:0.1, sq:0, sq:0.1.
                   mix:log:0 is in expectation ONE filter from 0.5 rec + 0.5 U(box) (Bayesian model averaging with the
                   filters' evidence estimates, the product of the u's), i.e. the existing prior with w_flat = 0.51 (rec
                   itself holds 2% U).  Numerical check (plant1-replay, 4 and 20 rows, 2 seeds, 151 queries where rec
                   fires, same generator): |mix:log:0 - one filter w_flat 0.51| mean 0.0093 min (median 0.0057), the
                   Monte Carlo scale (one filter w_flat 0.51 vs 0.50: 0.0097); |mix:log:0 - original| 0.045 min.
    pred[:nodelta] matching by predictive density.  For candidate a and aligned batch r < n, b = a + r, c = tau + r:
                       p_r(a) = sum_i ws_i prod_{x in batch c} N(y; y_sim(x, theta_i) + d_b(x), s_c^2 + v_b(x))
                   (theta_i, ws_i) = the smoothed law of the candidate's ALIGNED batch b (choice: the spec's "a's
                   smoothed law" read per aligned batch, like the distance); d_b, v_b = posterior mean and variance at
                   x of batch b's fitted discrepancy, i.e. the mean curve's projected-process GP delta(x) = G(x) beta,
                   beta | data ~ N(mbar_b, C_b), divided by the response scale c (by c^2 for v); the Nystroem residual
                   of the projection (part of the mean curve's correlated noise) is not in v; mbar_b is the fit to the
                   residual of the mean curve's own tempered theta mixture.  s_c^2 = the fuser's s^2 of batch c.
                   ":nodelta": d = v = 0.
                       S_n(a) = -(1 / sum_r N_r) sum_r log p_r(a)
                   Reference S_n(0): the flat theta law (the mean curve's 301-point theta grid, equal weights), d = 0,
                   v = the prior variance of G(x) beta (G P0 G^T / c^2 = 0.5 / c^2 on PlantSim; nodelta: v = 0).  Retain a iff
                   S_n(a) < S_n(0), the 32 smallest, weights proportional to exp(-20 (S_n(a) - min S)) (no 1e-4 floor,
                   unlike the existing selection); prior of the existing form.  The same batches are used for matching
                   and then again by the filter's update: only an untempered evidence would be a coherent joint update
                   (here the score is a predictive density with the fitted discrepancy, the update the fuser's tempered
                   likelihood).  Diagnostic per query: S split into the fit term -(1 / sum N) sum_r log sum_i ws_i
                   exp(-0.5 sum_x R^2 / V) and the log-variance term (1 / sum N) sum_r 0.5 sum_x log(2 pi V), for the
                   best candidate and the reference; the ranking with v_b replaced by the median of v over candidates,
                   points and r (rank correlation, top-1 agreement, Jaccard of the retained sets); corr(mean v_a, S)
                   and mean v of the retained / median (wide v favoured if the correlation is negative and the ratio
                   above 1).
    pred+mix       pred for which history (retained set and weights), mix:logpt:0.1 for how much.
    pred-chi:0.9   (added after the review; in the shared module's rule list) pred's S_n(a) (with the discrepancy) for
                   the ranking and the weights; the acceptance S_n(a) < S_n(0) replaced by an absolute adequacy test:
                       z_ri(a) = sum_x (y - y_sim(x, theta_i) - d_b(x))^2 / (s_c^2 + v_b(x))   (component i, batch c)
                       rho_ri  = the responsibility of component i of a's predictive mixture given batch c
                       accept a iff sum_{r<n} sum_i rho_ri z_ri(a) <= chi2_0.9(N_tot),  N_tot = sum_r N_r
                   (borrow_rules.pred_chi_quad on pred's quadratic forms, pred_chi_accept, pred_select_ok); among the
                   accepted the 32 smallest S, weights exp(-20 (S - min S)).  Definition and why the responsibilities:
                   section "v4.5 borrow rules (screen)".
    pred-chi:0.9:sig  the same with sigma_fit^2 = prob.sigma^2 (the mean-curve fit's noise variance, 0.01 on PlantSim)
                   in place of s_c^2 everywhere: the density (S_n, the weights), the reference S_n(0) (variance
                   sigma_fit^2 + the prior variance of G(x) beta) and z, rho.  On PlantSim with s2 = floor the floor's
                   sigma is the fit's (0.10): s_c^2 = sigma_fit^2 wherever the floor binds, and the two rules coincide
                   at a query whose aligned batches all have the floor binding (record: chi_diag s2_is_sig).  Smoke
                   (seed 1020): the share of queries whose aligned batches all have the floor binding is 0.56
                   (plant0), 0.87 (plant1) and 0.73 (plant1-replay) at 4 rows, 0.80 and 0.78 at 20 rows; the two
                   rules' decisions or estimates differ at 0.36 (plant0) and 0.23 (plant1-replay, 4 rows) of the
                   queries and at none on the other three streams.
    ugate:0.9      eps kept; accept a iff Pr(D_n(a) <= eps | data) >= 0.9; weights as now (softmax(-beta n D_n^2) of
                   the plug-in distance) among the accepted.  The probability is the share of 200 paired draws with
                   D^2 <= eps^2; one draw of batch b's curve (scaled units, at the 64 evaluation points P):
                       theta_j ~ the mean curve's tempered weights w (categorical on its theta grid),
                       beta_j ~ N(mbar(theta_j), C), mbar(theta) = C G^T R^-1 (y - y_sim(x, theta)) (the mean curve's GP
                       posterior given theta; C, R as in the mean curve), curve_j = y_sim(P, theta_j) + G(P) beta_j;
                   its mean over draws is the mean curve (test).  Draws are independent between batches (generator
                   (seed, stream number, batch, 715)), so between windows; draw j of the current batch is paired with
                   draw j of the candidate's.  Diagnostic: largest acceptance probability and the inflation
                   E D^2_draw - D^2 (median over candidates).
                   Consequence (smoke, seed 1020): the two curves are drawn independently, so E D^2_draw = D^2 + the
                   mean over P of the two posterior curve variances; the inflation is 0.78 (4 rows) and 0.32 (20 rows)
                   in scaled units, above eps^2 = 0.2025, so Pr(D <= eps) <= 0.07 at every candidate and ugate:0.9
                   never fires on PlantSim (= flat).  As specified; not changed (a variant on the posterior of the
                   difference of the two mean curves, or a larger eps, would be a new rule).

Outputs (record key "borrow", version "v4.5 borrow"): per variant, rule and query: fired, estimate, MAE and RMSE (minutes),
retained-set size, weight on the true regime (evaluation), lambda (rules with lambda; 0 where rec does not fire, nan for
the others), ESS / M at t; pred diagnostics (with v_med, the median of v over candidates, points and aligned batches,
and s2_mean, the fuser's s2), pred-chi diagnostics per rule (S0, S_min, n_below, n_acc, thr_pt = threshold / N_tot,
z2_top, z2_min, s2_is_sig) and ugate diagnostics per query; truth (dtrue_all, dtrue_bins per query) and acc_bins per
variant and rule (below); seconds.  The existing truth diagnostics (n_same, n_same_in, n_diff_in, wtrue of the existing
rule) are in "queries".

Evaluation: a truly similar window (as the 1-D screen's dtrue; never read by a rule, test: scrambling the truth changes
no estimate, firing, retained set, weight or lambda).
    Dtrue_n(a)^2 = mean_{r<n} mean_P (c y_sim(P, theta*_{a+r}) - c y_sim(P, theta*_{tau+r}))^2
(the simulator at the batches' true thetas, the search's points P and scale c); a truly similar window exists iff
min_a Dtrue_n(a) <= eps = 0.45, else the query is "nosim".  dtrue_bins: the candidates per bin of Dtrue ((0, 0.45],
(0.45, 0.7], (0.7, 1.0], (1.0, 1.5], above 1.5; record key borrow_dtrue_bins, the 1-D screen's); acc_bins: per rule with
an acceptance set the accepted candidates per bin, before the cap of 32 (original and strict D_n^2 <= eps^2, accum-pool
its pooled D^2 <= eps^2 at n >= K, pred and pred+mix S_n < S_n(0), pred-chi the chi-square test, ugate Pr >= 0.9).
On PlantSim a first visit is not the same as nosim: plant1's true level curves 4 and 5 are 0.39 apart and 5 and 6 0.31
(scaled units; every other pair 0.55 or more), so a first visit of level 5 or 6 after the nearer level has a truly
similar window.  The mismatch rate proper is the share fired at nosim queries.  Counts (n <= 3, seed 1020):
first-visit queries / of them nosim: plant1 15 / 9 and plant1-replay 15 / 9 (4 and 20 rows), plant0 9 / 1; revisits
never nosim.  The existing rule fires at 0.40 of the first visits of plant1-replay (both batch sizes) and of plant1
[B20] but at none of their nosim queries (all its first-visit matches there are truly similar levels); plant1 at 4 rows:
0.60 of the first visits, 0.33 of the nosim queries.

Differences from the 1-D part that change what a rule means:
    pred's v       here v_b(x) = G(x) C_b G(x)^T / c^2 only: the posterior variance of the projected discrepancy given
                   batch b (C_b the same for every theta of the mean curve; mbar_b fitted to the residual of its
                   tempered theta mixture).  The 1-D screen adds the between-theta spread of the fit's discrepancy
                   means (sum_k w_k (m_k - mbar)(m_k - mbar)^T) and the GP's conditional variance given the support
                   points (here the Nystroem residual, left out).
    density        the variance of pred's density, s2 + v, is dominated by v here and by s2 in 1-D: median v
                   0.11-0.15 at 4 rows and 0.03 at 20 rows against s2 at the floor 0.01 (median; smoke, seed 1020).
                   So here the score weighs a candidate by its discrepancy fit and its v (corr(v_a, S) and the S split
                   in the pred table); in 1-D by the fit of y_sim under the fuser's wide s2 (median 0.30).
    mix "log"      untempered here: alpha_s = 1 on PlantSim (complete batches, --cov none), u is the full predictive
                   with s2 at the floor 0.01, and lambda is decisive: mix:log:0 gives lambda 0.93 / 0.91 with a right
                   retained set (plant1-replay at 20 / 4 rows) and 0.02 with a wrong one at 20 rows and on plant1
                   (first visits); the wrong sets of the 4-row replay (mostly revisit mixtures with weight < 0.5 on the
                   true level) get 0.48 (smoke, seed 1020; summary table "lambda where rec fires, by the retained
                   set").  In 1-D it is tempered (alpha about 0.06 on partial windows) and weak (0.83 with a wrong set
                   against 0.92 right).
    in-sample      lambda is in-sample with respect to the selection: the recalled prior is chosen with batches tau..t
                   (D_n or pred's densities read them) and lambda is replayed over the same batches tau..t; no later
                   data enter, so the rules stay causal, but lambda scores the chosen prior on the data that chose it.
    default path   without --borrow every record is unchanged, except: --horizon > m (= 6) is refused (no run used
                   it), and --real_batch other than 4 (new) labels the stream ...[B<rows>], which also changes its
                   stream number and so its random numbers; the 4-row streams keep their labels and numbers (test).

20-row control (--real_batch 20; the original paper's main PlantSim experiment uses 20 points per batch; labels end in
[B20], their own random numbers):
    plant1         10 batches of 20 per level, 6 segments, no revisit.
    plant1-replay  redesigned: 2 chunks per level, rows 0-119 and 120-199 of the level = 6 + 4 batches of 20, the 12
                   chunks in a seeded order without a level twice in a row, each level's chunks in order (replay_order
                   with 2 chunks); no row used twice; every level visited twice.  Reason: with m = 6 only a visit of
                   >= 6 batches becomes history, and 200 rows hold 10 batches, so one 6-batch visit (history, 1
                   entrance) and one 4-batch revisit per level is the most revisits without reusing rows.
    plant0         not run: its quarter segments hold 5 batches of 20 (< m), so no candidate ever exists.
Queries per stream (every seed; n <= 3 / n <= 6):
    stream                 rows  segments x batches     revisits         first visits
    plant0                 4     12 x 25                24 / 48          9 / 18
    plant1                 4     6 x 50                 0 / 0            15 / 30
    plant1-replay          4     24 x 12                54 / 108         15 / 30
    plant1 [B20]           20    6 x 10                 0 / 0            15 / 30
    plant1-replay [B20]    20    12 x (6 or 4)          18 / 24          15 / 30
Run: --s2 floor (sigma 0.10), --cov none, scaled mean curves (auto, as v4.4), history and query M = 1024, --horizon 6
(the rules with lambda are read at n = 4..6 too; the others at n <= 3, n = 4..6 shown for reference); seeds 1020 1021
1022; sources distance, all, all-always, flat and carry kept for reference.  --horizon > m (= 6) is now refused by
screen_stream (the guard announced for after the v4.4 runs).

Summary (calib/recall/dim_borrow_summarize.py): completeness with dim_summarize.check_jobs (version, seed, stream, rows
per batch, label, M, M_query, scale, variants of every record) plus the borrow version, rule list and horizon against the
job; per stream and rule: theta MAE (minutes) at revisits and first visits (n <= 3; n = 4..6 for the rules with lambda
and original), rule - original, rule - flat, rule - carry (paired per query); a rule that does not fire counts with flat;
mismatch = share fired at first visits (no same-regime candidate exists), share fired at nosim queries (the mismatch
rate proper) and at queries with a truly similar window, and at revisits the retained set's weight on other regimes
(1 - wtrue; for the rules with lambda also lambda (1 - wtrue)); the accepted share of the candidates by Dtrue bin (per
seed the sum of the accepted over the sum of the candidates of the bin, then the mean over seeds; all and nosim
queries); lambda by n and lambda with a right / wrong retained set (wtrue >= 0.5 / < 0.5); pred (with median v / mean
s2), pred-chi (with the queries where pred-chi:0.9 and pred-chi:0.9:sig coincide and the share where they differ) and
ugate diagnostics; seconds.
Intervals: plant0 and plant1 are fixed data (means only); plant1-replay: paired 95% t interval over the seeds =
over replay orders of the same rows.  Everything DESCRIPTIVE (3 seeds, no multiplicity adjustment).

Run time per stream with all 16 rules (seed 1020, one process, single thread, machine shared with 2 other runs):
wall (process) / in-record total / of which borrow rules: plant1-replay 50 / 44 / 37 s, plant0 38 / 32 / 26 s, plant1
25 / 19 / 14 s, plant1-replay [B20] 14 / 9 / 4 s, plant1 [B20] 16 / 11 / 7 s; 2.4 min per seed, about 7 min of CPU for
the 15 streams (about 4 min with 2 workers).  (The first smoke, 14 rules, took 79 / 61 / 32 / 22 / 28 s wall under a
heavier load: the load dominates the difference.)
Launcher figs/recall/logs/s02_v45_real_run.sh: 15 streams (5 stream designs x 3 seeds), --borrow all (16 rules), 2
workers, output figs/recall/s02/v4.5/real/, log figs/recall/logs/s02_v45_real_run.log (DONE per job, ALLDONE), resumable;
it refuses to start (message, nothing written) while dim_screen.py / dim_real.py lack the v4.5 changes.
Checks (python -m calib.recall.test_dim_borrow, 62 checks, about 20 s): rule list and parsing; lambda by hand with
different values in the log / logpt / sq columns and the share; _ll = ThetaPF.loglik, predictive values, gp_fit = the
mean curve, the draws' mean; default record pinned (v4.4 digest) and --borrow leaving every existing output unchanged;
original = distance, accum:3, strict nesting, lambda bounds; pred, pred:nodelta, pred-chi:0.9 and pred-chi:0.9:sig
at a revisit query inside a run against brute force (S_n of every candidate, S_n(0), responsibilities, chi-square
threshold, acceptance, selection and weights, the screen's retained k); pred-chi = pred-chi:sig where the floor binds
at every aligned batch; acceptance and truth counts against the screen's Q and n_cand; truth scrambled (16 rules, every
decision compared); one query's two filters against the screen's prior_sample + filter_from, their predictive values
recomputed from the kept particle sets, lambda by a plain loop and the mix estimate of every rule with lambda;
accum-pool:3 recomputed by hand at every query; ugate's probability recomputed from the stored draws by loops and its
selection on a constructed case; Dtrue by brute force and the plant1 level distances; the 20-row designs; a wrong
first-visit match that mix:log:0 recovers from; the summary (complete, incomplete, all tables).
Commands:
    python -m calib.recall.test_dim_borrow                     # checks (default unchanged, glue, pred brute force, ...)
    bash figs/recall/logs/s02_v45_real_run.sh
    python -m calib.recall.dim_borrow_summarize --dir figs/recall/s02/v4.5/real --seeds 1020 1021 1022 --out figs/recall/s02/v4.5/real/summary.md

#### v5.2 negative transfer (PlantSim)

The PlantSim part of the v5.2 question (2026-12-20): can the early gain at revisits be kept without a loss at first visits
and on the non-recurring stream. Questions, metrics, the choice on the validation seeds and the success conditions were
fixed before any run: `docs/notes/v52_spec.md`. The 22 rules, pmix's formulas, the identity mix:log:0 = wflat:0.51 and the
meaning of every field are those of section "v5.2 negative transfer (1-D screen)"; only what differs here is listed.
Code: `calib/recall/dim_borrow.py` (rules, records), a hook in `calib/recall/dim_screen.py` (queries without history),
`calib/recall/test_dim_borrow_v52.py` (new), `figs/recall/logs/s02_v52_real_run.sh` (new). Opt-in: a run without a v5.2
rule writes what the code at tag recall-v5.1 wrote.

**Rules on this screen.** U is the uniform law on the theta box, theta a vector (dtheta >= 1; 1 on PlantSim). pmix takes
the mean vector of each filter's particles before batch s; oracle-switch compares the mean absolute error over the
coordinates; oracle-cand sums the squared differences over them. theta* is constant within a regime, so several windows of
the current regime tie exactly: at every revisit query of the 4-row replay, where the smaller D_n then decides, and at
none with 20 rows (one window per regime). Horizon n <= m = 6 (no `--borrow_full`).

**Command.** `--borrow v52`, or single rules, also beside v4.5 rules. Example (writes out.json; prints the usual lines,
then MAE, share fired, history mass and lambda per rule, revisits / first visits):
`.venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 4 --seeds 900 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --borrow v52 --json out.json`

**Record.** `rec["borrow"]` keeps its v4.5 keys, with version "v5.2 borrow", and gains the fields marked +. V = variant
("floor|none"), R = rule. Every list has one entry per query, in the order of `rec["queries"]` (visit, n, t, tau, seg,
n_cand, ...); NaN is written as null; errors in minutes.

      res[V][R]          fired, est (a list of dtheta numbers), mae, rmse, k, wtrue, lam, ess_end
    +                    hmass, fc_se;  pmix:C also logit
    + N_next             points of the next batch of the same segment (null at its end, as fc_se)
    + pmix_diag[V]       dL, de (null where original does not borrow), c_t
    + no_hist            queries: visit, n, t, tau, seg, N_next;  res[V]: est, mae, rmse, fc_se, alias_of

lam is null for every rule but mix and pmix, and 0 where those do not borrow. no_hist holds the queries of the segments that
start before any candidate exists (on these streams the first one, 6 queries). They are kept apart, so `rec["queries"]` and
the sources' numbers stay as they were; every rule is the local estimate there (fired false, lam 0, hmass 0), so the MAE
over all segments averages both lists. fc_se is in the response's own units: the scale c of the mean curves is not applied.

**Reading notes** (development seed 900, one seed, 1024 particles; not a study result).
1. pmix is nearly `original` on PlantSim. At n = 1 loc's point prediction is y_sim at the centre of the box, so the first
   batch alone moves the log odds of pmix:1 by a median of +38 to +358; after it both filters have seen the same data, and
   all later batches together move them by a median below 0.1 (at most 1.5). Its lambda is above 0.99 at 79-100% of the
   queries where history is used (exactly 1.0 in floating point at 117 of 185: read logit). Where the retained set is
   mostly of another regime (wtrue < 0.5) it falls below 0.5 at 3 of 70 queries, so it rarely undoes a wrong recall.
   Without the first batch lambda would stay near 0.5 (5-95%: 0.32-0.64), i.e. near wflat:0.51.
2. Particle noise. mix:log:0 and wflat:0.51 are one law; their errors differ by 0.004-0.012 min on average and by more than
   0.02 min at up to 17% of the queries with history. NTR at d = 0 and 0.02 min therefore counts some noise.
3. plant1 is fixed data: its seeds differ in the particles only.

**Launcher.** plant1-replay and plant1 at 4 and 20 rows per batch; BRPC_V52_SEEDS (default "1020 1021 1022"),
BRPC_V52_WORKERS (default 5):

    bash tools/mac/job.sh start v52real -- bash figs/recall/logs/s02_v52_real_run.sh
    # fresh seeds, only after the choice on the validation seeds is frozen:
    BRPC_V52_SEEDS="1030 1031 1032" bash tools/mac/job.sh start v52real_fresh -- bash figs/recall/logs/s02_v52_real_run.sh

Output `figs/recall/s02/v5.2/real/<stream>_b<rows>_s<seed>.json` and `.txt`, log `figs/recall/logs/s02_v52_real_run.log`
(DONE rc=, MISSING, ALLDONE). Finished JSONs are skipped. jobs.txt keeps the lines of earlier seeds, so the completeness
check works for both seed sets. Exit code 1 if a JSON is missing. `calib.recall.dim_borrow_summarize` is for v4.5 records
only (version "v4.5 borrow") and marks v5.2 records as failed: summarise those with `calib.recall.summarize_v52` (section
"v5.2 summary").

**Cost** (seed 900, one process, other jobs running; total / borrow rules): plant1-replay 20-26 / 13-18 s, plant1 6-8 /
2-3 s, plant1-replay [B20] 18-21 / 13-14 s, plant1 [B20] 14-16 / 9-10 s; 1.1-1.3 minutes and 0.9 MB per seed.

**Checks.** `python -m calib.recall.test_dim_borrow_v52 [test ...]` (53 checks, 34 s): three command lines without v5.2 rules
give the JSON (key order included) and text of the code at recall-v5.1; sources and query list unchanged; wflat:0.02 =
original, wflat:1 = flat, pooled = all-always; mix:log:0 -> wflat:0.51 as the particles grow, its lambda = the accumulated
log odds; every prior rebuilt from the distances by loops, at n = 1 also against the exact posterior mean; pmix, its log odds, dL and de by loops over the particle
sets, for theta in 1-D and 2-D, with partial and with gated batches; truth scrambled: only the oracles change; no_hist;
fc_se; the command line. Twenty deliberate errors in scratch copies of the code each made a check fail.

### v5.2 summary (2026-12-20)

The metrics, inference, score, choice and success conditions of `docs/notes/v52_spec.md` over both families of v5.2 runs
(sections "v5.2 negative transfer (1-D screen)" and "v5.2 negative transfer (PlantSim)"). Code: `calib/recall/summarize_v52.py`
(every definition in its module text), `calib/recall/test_summarize_v52.py`. It reads JSONs and changes nothing else.

**Commands.** First the choice on the validation seeds, then the fresh seeds (commit the code before the choice: frozen.json
stores the commit and lists uncommitted files, with a warning):

    .venv/Scripts/python -m calib.recall.summarize_v52 --dir1 figs/recall/s02/v5.2/borrow --dirp figs/recall/s02/v5.2/real \
        --seeds 1020 1021 1022 --out figs/recall/s02/v5.2/choice --choose
    .venv/Scripts/python -m calib.recall.summarize_v52 --dir1 figs/recall/s02/v5.2/borrow --dirp figs/recall/s02/v5.2/real \
        --seeds 1030 1031 1032 --out figs/recall/s02/v5.2/fresh --frozen figs/recall/s02/v5.2/choice/frozen.json

Without `--choose` and `--frozen`: an inspection; one of the two folders is enough (its score is then that of one family and is
marked so). Files of other seeds in the folders are ignored.

**Output.** `tables.md`: at a glance (per setting the early MAE at revisits / first visits of flat, original, W, the challenger, the
best non-oracle rule and oracle-switch), the conditions for the frozen challenger (only with `--frozen`), the score ranking, (a), (b), (c) for every
other non-oracle rule (post hoc, not a claim), per setting the levels, the paired differences to flat, original and W, Original
BRPC (flat at kappa 0) next to flat, (a) and (b) at kappa 0 (descriptive), mix:log:0 against wflat:0.51, the loss tracking of pmix, MAE by n. `summary.csv`: every rule,
metric, window (early, all n, each n), split and per-seed value. `frozen.json`: W, challenger, scores of all rules, seeds, commit.

**Numbers.** Per seed first (both phases pooled), then over the seeds. MAE(rule) / MAE(flat) is a ratio of seed-pooled means
(numerator and denominator averaged over the seeds before the division), in the score and in (a). Score = half the mean ratio of
the 8 1-D settings + half that of the 4 PlantSim settings. plant1 gets no interval and no p. |Delta| and |paired difference| below
1e-9 count as ties (0): without this, rounding alone moves NTR_0 by up to 0.1 in small settings.

**Stops.** A setting x seed without its JSON (10 1-D jobs, 4 PlantSim streams); a stream twice, also under another seed; a file
that is not what its name says; files that differ in rules, particles, horizon, phases or tuned settings; records in which a rule
that does not fire is not the local estimate. `--choose` and `--frozen` need the specification's run settings (rules, 1024 particles,
n <= 6, eps 0.45, beta 1, m 6, w_flat 0.02). `--choose` does not overwrite a frozen.json. `--frozen` refuses seeds of the choice,
other run settings than the choice's, the choice's folder as `--out` and a frozen.json whose W or challenger is not the first
smallest of its own scores. The seeds 1030-1032 need `--frozen` with a choice made on exactly 1020-1022; without it they are
refused before a file is read.

**Choices the specification leaves open.** (i) First-visit MAE of (a) on history-eligible queries: the first segment of a stream
has no history, every rule equals flat there, and including it would only pull the ratio to 1. (ii) NTR, mean max(Delta, 0), false
recall, first-visit firing, hmass and lam are shown for n <= 3; for all n they are in summary.csv. (iii) hmass averages over all
queries (0 where not fired), lam over the queries where rec fires. (iv) Ties between values of W go to the smaller W.

**Checks.** `python -m calib.recall.test_summarize_v52 [test ...]` (15 s): the metrics of a seven-query seed, sign-flip p, t
interval, score, conditions at their limits and diagnostics by hand; choice and frozen evaluation on synthetic folders of all 14
jobs (only (a), only (b), only (c) fails, or none; one where other rules than the frozen ones are best); 56 refusals; tiny runs of both screens read and compared with a loop over the raw
JSON. Run by hand on full-size development runs (1-D and PlantSim, choice on seed 10, frozen evaluation on seed 11): 3 s per
seed. These two seeds were only used to check the program.

### v5.3 row redraws and calibration (PlantSim) (2026-12-20)

A diagnostic of the v5.2 result at 20 rows per batch: no new rule. Questions, arms, measures and readings were fixed before any
run on the evaluation seeds: `docs/notes/v53_spec.md`, with its amendments 1-11 (1-9 made after smoke runs on seed 999, 10-11 after the runs with no result read). Code: `calib/recall/dim_real.py` (row splits, synthetic responses), `dim_borrow.py` (calibration
record), flags in `dim_screen.py`, `summarize_v53.py` and `test_v53.py` (new), `figs/recall/logs/s03_v53_run.sh` (new, gitignored).
Opt-in: without the flags batches, records and text are those of v5.2.

**Flags of `calib.recall.dim_screen`** (with `--real plant1` or `plant1-replay`): `--row_split orig|hist|rev|both`, `--split_id K`
(needed by a split and by emu, refused without them), `--response real|emu` (emu = y_sim(x_s, theta*_s) + 0.10 e: SYNTHETIC
RESPONSE), `--calib` (needs `--borrow`). hist and rev: plant1-replay at 20 rows only. One run:

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 20 --seeds 999 --s2 floor --horizon 6 \
        --sources flat --borrow original flat wflat:0.1 sgate:8 --row_split both --split_id 900 --calib --json out.json

The stream label, and with it every random number of the filters, does not depend on the split or the response: the arms of a
seed differ in their batches only. The record: borrow / calib (module text of `dim_borrow.py`), split, id and response in real_info.

**Commands.** 213 runs (BRPC_V53_WORKERS default 5, BRPC_V53_ARMS default all), then the summary, which needs all of them:

    bash tools/mac/job.sh start v53 -- bash figs/recall/logs/s03_v53_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v53            # --dir / --out: default figs/recall/s03/v5.3

Output `figs/recall/s03/v5.3/<arm>_s<seed>_k<K>.json` and `.txt` (A0: `A0_s<seed>`), `tables.md`, `summary.json`; log
`figs/recall/logs/s03_v53_run.log` (DONE rc=, MISSING, ALLDONE; exit code 1 if a JSON is missing).

**theta* = 30 min.** It is the upper edge of the prior box [1, 30], so no equal-tailed interval of a law inside the box holds it:
coverage 0 and PIT 1 by construction, also in a well-specified run. The entrance laws at 20 rows (one per level) then reach at most
5/6 = 0.83, below the 0.85 of Q3. The summary reads Q3 on the levels below 30 min only (amendment 1); the numbers over all six
levels stand beside it without a verdict. The tables by position and by n are given for both sets of levels.

**Readings after the amendments** (D = revisit MAE of original minus flat, n <= 3; definitions in `summarize_v53.py`):

- Q1, structural or not (A3): needs D > 0 in A0 in all three seeds, else "the failure does not reproduce on these seeds". A0's rank
  among the 10 A3 splits of its seed is printed. An "undecided" A3 stays undecided when A0 fails the gate; the overall
  Q2 is read from A3's mean D alone.
- Q1, source at 5 min: r1 = D(A1) / D(A0), r2 = D(A2) / D(A0), means over the seeds. History driven: r1 <= 1/3 and r2 >= 1/3 + r1;
  revisit driven: the mirror image; else both / undecided; not readable if a seed of A0 has D <= 0. The split sds (pooled, within
  seed) have no role.
- Q2 (A3 against A4): close to a pure mismatch contrast at 5 min only, since emu has noise sd 0.10 at every level and the real rows
  0.02-0.19; the other lines carry this caveat.
- Q3: a verdict per law (entrance, flat, original); A3 < 0.85 with A4 in [0.85, 0.90) is "undecided".
- Q4: five conditions, (a') in A3, A5, A7 and the gain in A3 and A5.

**Checks.** `python -m calib.recall.test_v53 [test ...]`: defaults against the code at commit 942ba24 bit for bit; permutations,
responses, quantiles, PIT and the summary's numbers by loops; every branch of the readings; the launcher with a stand-in for python.

### v5.4 frozen emulator intercept (PlantSim) (2026-12-20)

**WITHDRAWN before the evaluation runs** (no run on seeds 1040-1042, no verdict): the intercept cannot be told from zero and a constant correction
helps 15-30 min but hurts 5-10 min. Reason and next step: `docs/notes/v54_spec.md`, last section. The flag stays off by default.

One correction of the simulator, fixed before any run: `docs/notes/v54_spec.md` (binding). Code: `calib/recall/dim_real.py`
(`emu_intercept`, `heldout_in_box`, `make_real_stream(..., intercept=)`), `dim_screen.py` (`lik_sim`, flag `--emu_intercept`),
`dim_borrow.py` (every likelihood path through `lik_sim`), `summarize_v54.py` and `test_v54.py` (new),
`figs/recall/logs/s04_v54_run.sh` (new, gitignored: `git add -f`). Opt-in: without the flag every batch, record and printed line is
that of v5.3 (checked bit for bit against commit 2a0bbed).

**The object.** A constant c added to the simulator wherever it enters a likelihood: y | x, theta ~ N(y_sim(x, theta) + c, s_t^2).
c is frozen before the stream, from data outside it:

- real responses: c = mean over the 24 npz test rows inside the physical x box of y_s - y_sim(x, theta) (`heldout_rms()['in_box']['mean']`,
  +0.022399);
- `--response emu`: the same 24 rows with synthetic calibration responses y = y_sim(x, theta) + 0.10 e, e from
  `default_rng([55, K])` (K = the split id; the responses of the stream use [54, K]), c = mean(y - y_sim): sd about 0.02 over K.

c acts in the fuser's log likelihood (`ThetaPF.loglik`, history, FFBSm smoother, carry), in min SSE (hence s_t^2 =
max(0.1^2, minSSE/N)), and in every borrow likelihood or projection of `dim_borrow.py` (the filters' `_ll`, pred, pmix,
mix, fc_se). It does not act in retrieval: the mean curves, their response scale and GP (`gp_fit`), ugate's draws,
accum-pool's pooled curves, nor in the evaluation's true-curve distances. Hence the label, the stream number, the queries
and every random number are those of the run without c. PF weighting stays discrepancy-free: c is a fixed shift of the
simulator, not a learned discrepancy. The value is in `real_info['emu_intercept']` (c, rows, response, source, rng) and in the
header line. The flag is refused without `--real` and with `--retrieval_only`.

**Commands.** 150 runs: arms A3-A7 of v5.3, seeds 1040-1042 with split ids 0-9, 10-19, 20-29, settings of v5.3 plus `--emu_intercept`
(BRPC_V54_WORKERS default 4, BRPC_V54_ARMS default "A3 A4 A5 A6 A7"). Then the summary, which needs all 150 runs and their 150 v5.3
pairs:

    bash tools/mac/job.sh start v54 -- bash figs/recall/logs/s04_v54_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v54     # --dir figs/recall/s04/v5.4 --base figs/recall/s03/v5.3 --out <dir>

One run (about 5-13 s at M = 1024 on one thread):

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 20 --row_split both --response real \
        --split_id 900 --seeds 999 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat \
        --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch --calib --emu_intercept --json out.json

Output `figs/recall/s04/v5.4/<arm>_s<seed>_k<K>.json` and `.txt`, `tables.md`, `summary.json`; log
`figs/recall/logs/s04_v54_run.log` (DONE rc=, MISSING, ALLDONE; exit code 1 if a JSON is missing).

**Summary.** Paired v5.4 - v5.3 per run (same rows, splits, random numbers), per level 5, 10, 25 min and overall: early MAE (all,
revisit, first visit), revisit gain flat - rule, first-visit ratio rule / flat, and coverage, mean PIT, bias and sd of the
posteriors and the entrance laws (theta* < 30). Beside it, the local projection bias per level: b = g'r / g'g (minutes),
g = d y_sim / d theta at theta* (central difference 0.01 min), r = y_s - y_sim(x, theta*) over the level's 200 rows, and the
same with r - c. Readings K1-K6 on wflat:0.25 (limits in `summarize_v54.LIMITS`, tolerance 1e-9): keep the intercept if all
hold, else drop it; original, flat, wflat:0.1 and sgate:8 are given beside without a role.

**Checks.** `python -m calib.recall.test_v54 [test ...]`: defaults against commit 2a0bbed bit for bit; c by loops (both responses);
lik_sim in min SSE, loglik and the borrow filters by loops; a simulator with a known offset corrected by c = the unbiased run to
1e-9 in every borrow path, flat and carry, and biased without c; retrieval unchanged by c; the summary's numbers by loops; every
K branch, the limits through the aggregation; the launcher with a stand-in for python.

### v5.5 cross-fitted theta-dependent emulator correction (PlantSim) (2026-12-20)

Fixed before any run: `docs/notes/v55_spec.md` (binding; design in consultation 7 of the consultation log in `docs/notes`). Code:
`calib/recall/dim_real.py` (`v55_rows`, `v55_check_frame`, `cal_residuals`, `emu_corr`, `PlantProblem.corr`,
`make_real_stream(..., row_split="v55", corr=)`), `dim_screen.py` (`lik_sim`, flags `--row_split v55`, `--emu_corr`),
`dim_borrow.py` (text only: its likelihood paths already go through `lik_sim`), `summarize_v55.py` and `test_v55.py` (new),
`figs/recall/logs/s05_v55_run.sh` (new, gitignored: `git add -f`). Opt-in: without the two flags every batch, record and printed
line is that of v5.4 (checked bit for bit against commit 040827c).

**Rows (`--row_split v55 --split_id K`, stream seed s).** Row id = t - 1 of mode 1 (level index l = 0..5 for 5..30 min). The 5-min
rows t = 47 and t = 180 are the only exact duplicates in mode 1: id 179 is discarded (checked against the frame at every stream).
Each level's eligible ids permuted by `default_rng([56, s, l])`; at 15-30 min block j = K mod 10 (positions 20 j .. 20 j + 19) is
the calibration block and the other 180 rows are screened; at 5 and 10 min the first 180 are screened. Screening order: the
sorted screening ids permuted by `default_rng([53, K, l])`. Calibration and screened ids disjoint (asserted, also against the
batches' rows). Chunks (`V55_CHUNKS`): plant1-replay at 20 rows 120 + 60 (6 + 3 batches), at 4 rows the first 44 of each 45
(11 batches), plant1 at 4 rows all 180 (45 batches, levels in order); level order `replay_order(seed)` with 2 or 4 chunks.
Responses as v5.3 (emu: `default_rng([54, K])` by row id). `real_info['v55']`: block, dropped id, per level the calibration ids
and the screening order, the row ids of the batches. Accepted only for plant1-replay at 20 or 4 rows and plant1 at 4 rows.

**Correction (`--emu_corr VERSION`, needs `--row_split v55`).** d(theta) = a clip((theta - 12) / 3, 0, 1), theta in minutes at each
particle (`PlantProblem.corr`, one value per row of TH, added to every observation of that particle in `lik_sim`); a = sign(rbar)
max(|rbar| - 0.10 / sqrt(N), 0), rbar = mean of y_s - y_sim(x, theta*) over the calibration rows of the version's levels (y_sim
of all mode-1 rows in one evaluation, as the emu responses), N = 60 or 80. Versions: V0 (none, a = 0; the run without the flag
number for number), V15 / V20 / V25 / V30 (the other three upper levels), Vall (all four). d acts where v5.4's c acted (fuser
log likelihood, history, smoother, carry, min SSE and s_t^2, every borrow likelihood or projection: filters, pred, pmix, mix,
fc_se); not in retrieval (mean curves, their scale, GP, ugate's draws, accum-pool), the true-curve distances, motion or floor.
Label, stream number and random numbers are those of the run without it. `real_info['emu_corr']`: version, a, rbar, N, the
threshold, levels, rows (and the generator for emu); the header names the block and a. Refused without `--real`, with
`--emu_intercept`, with `--retrieval_only`, without `--row_split v55`, for an unknown version; min SSE refuses d for a 2-D theta.

**Commands.** 900 runs: arms B3 (replay 20 rows, real), B4 (same, emu), B5 (replay 4 rows, real), B6 (same, emu), B7 (plant1 4 rows,
real), seeds 1050-1052 with K = 100 + 10 (seed - 1050) + j, j = 0..9, versions V0 V15 V20 V25 V30 Vall; settings of v5.3
(BRPC_V55_WORKERS default 5, BRPC_V55_ARMS default "B3 B4 B5 B6 B7", BRPC_V55_VERSIONS default all six). Then the summary, which
needs all 900:

    bash tools/mac/job.sh start v55 -- bash figs/recall/logs/s05_v55_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v55     # --dir figs/recall/s05/v5.5 --out <dir>

One run (process 8-19 s at M = 1024 on one thread: B7 8, B3 / B4 14, B5 / B6 19; the six versions alike; 900 runs on 5 workers
about 45 min):

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 20 --row_split v55 --response real \
        --split_id 950 --seeds 999 --emu_corr V25 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 \
        --sources flat --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch --calib --json out.json

Output `figs/recall/s05/v5.5/<arm>_s<seed>_k<K>_<version>.json` and `.txt`, `tables.md`, `summary.json`; log
`figs/recall/logs/s05_v55_run.log` (START with the counts, DONE rc=, MISSING, ALLDONE; exit code 1 if a JSON is missing).
A development set: `summarize_v55 --dir <runs> --seeds 999 --ids 950 951` (every seed with every id; marked in the tables).

**Summary.** Validation: settings, the design's queries and laws, the rows (recomputed from the specification), a recomputed from
the rows (tolerance 1e-9), disjointness, the versions of a stream equal where d cannot act (V0 numbers where a = 0), a equal
across arms of the same responses, no stream twice. Assembly: corrected (primary, leave one level out) = V15 ... V30 at their
level, Vall at 5 and 10 min; baseline V0; secondary = Vall at every level (descriptive). Measures as v5.4 per level and overall
(early MAE all / revisit / first visit, gain, first ratio, coverage, PIT, bias, sd of posteriors and entrance laws, paired
Delta), a per run and version, predicted (local projection, b = g'r / g'g with r - d(theta*)) and realised bias change per
level. Readings K1-K7 on wflat:0.25 (`summarize_v55.LIMITS`, tolerance 1e-9); verdict keep (and ask for data) if all hold, ask
for data if K1 alone fails while B3 coverage rises by >= 0.04, else drop and defer the data request; other rules and the
secondary assembly beside without a role.

**Checks.** `python -m calib.recall.test_v55 [test ...]`: defaults against commit 040827c bit for bit (v5.3 arms, v5.4 intercept,
plant1, the 2-D family); rows, chunks, responses and the duplicate by loops; a by loops for every version and both responses;
lik_sim, min SSE and the likelihoods with d at the particle theta by loops; a simulator with a known theta-dependent offset
corrected by d = the unbiased run to 1e-9 in every borrow path (true-curve distances those of the simulator, no d), biased
without d; retrieval unchanged; V0 = the run without the flag; the summary's checks on runs of each arm; the summary by loops;
every K branch and the ask limit through the aggregation, each verdict; the launcher with a stand-in for python.
Smoke (seed 999, ids 950-951, 60 runs, 4 workers): all ran, the summary validates them (development set).

### v5.6 retrieval threshold eps 0.20 (PlantSim and 1-D) (2026-12-20)

Fixed before any run: `docs/notes/v56_spec.md` (binding; design in consultation 8 of the consultation log in `docs/notes`). Code:
`calib/recall/summarize_v56.py` and `test_v56.py` (new), `figs/recall/logs/s06_v56_run.sh` and
`figs/recall/s06/tuned_v56_wflat0.25.json` (new, gitignored: `git add -f`), `dim_borrow.py` (`CALIB_V56 = ("strict:0.20",)`,
`CALIB_RECORD = CALIB_RULES + CALIB_V56`: the calibration record of `--calib` now also holds strict:0.20 when it is in the run;
`CALIB_RULES` itself unchanged, because the v5.3-v5.5 summaries compare it with each of their records). A run without
strict:0.20, or without `--calib`, writes what commit cdcdf97 wrote (checked bit for bit, JSON and text); with both, the same
plus strict:0.20's posteriors. The launcher refuses to start until `dim_borrow.CALIB_RECORD` holds strict:0.20 and the W = 0.25
tuned file passes `summarize_v56.check_tuned`.

**Cells.** eps (retrieval threshold, scaled mean-curve distance) x W (flat weight of the prior). strict:E and wflat:W are separate
rules, so every stream runs in two configurations that differ only in tf.wflat of the tuned file: w02 (the method's
`figs/recall/s02/v4o/tuned_v4o.json`, `--borrow flat original strict:0.20`) and w25 (`--tuned
figs/recall/s06/tuned_v56_wflat0.25.json`, the same JSON with tf.wflat 0.25 only, `--borrow flat original strict:0.20
strict:0.15 strict:0.25`). flat = flat of w02; (0.45, 0.02) = original of w02; (0.20, 0.02) = strict:0.20 of w02; (0.45, 0.25) =
original of w25; (0.20, 0.25) = strict:0.20 of w25 (primary); (0.15, 0.25), (0.25, 0.25) sensitivities. Identities (test_v56):
original of w25 = wflat:0.25 of w02 number for number (PlantSim errors, firing, history mass, posteriors; 1-D records apart from
original's own acc_bins), so (0.45, 0.25) is v5.3's preferred; strict:0.45 of w25 = its original; the two configurations agree
where W cannot act (queries, truth, flat, retrieval: fired and k of original and strict:0.20, entrance laws). (0.20, 0.25) has no
single-run equivalent without new code: hence the two configurations.

**Commands.** 408 runs: PlantSim arms R4 R20 (plant1-replay 4 / 20 rows, real), P4 P20 (plant1, real), E4 E20 (plant1-replay,
`--response emu`, diagnostic), `--row_split both --split_id K`, K = 200 + 10 (seed - 1060) + j, j = 0..9, settings of v5.3
(`--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib`); 1-D: the eight v5.2 settings
(options of `figs/recall/logs/s02_v52.jobs` and `s02_v44_run.sh`, cov-len:4, both phases, `--borrow_horizon 6 --borrow_full`);
stream seeds 1060-1062; each in w02 and w25. BRPC_V56_WORKERS default 5, BRPC_V56_PARTS default all fourteen parts; development
only: BRPC_V56_SEEDS, BRPC_V56_IDS, BRPC_V56_OUT (marked DEVELOPMENT in the START line). Then the summary, which needs all 408:

    bash tools/mac/job.sh start v56 -- bash figs/recall/logs/s06_v56_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v56     # --dir figs/recall/s06/v5.6 --out <dir>

One run (seconds per run at M = 1024 on one thread, measured with 7 of 8 cores busy; w02 and w25 alike): PlantSim R4 12-14,
R20 9-10, P4 6-7, P20 7-8, E4 12-17, E20 9-10 (about 14 s wall with start-up); 1-D H 42, P 41, H_nr10 10, P_nr10 9, H_nr18w 14,
P_nr18w 14, H_stairs80 44, P_stairs80 43. Total about 6300 run-seconds: about 21 min on 5 workers (the 1-D runs go first).

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 4 --row_split both --split_id 950 \
        --response real --seeds 999 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat \
        --calib --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original strict:0.20 strict:0.15 strict:0.25 \
        --json out.json

Output `figs/recall/s06/v5.6/<arm>_s<seed>_k<K>_<w02|w25>.json`, `<setting>_s<seed>_<w02|w25>.json` and `.txt`, `tables.md`,
`summary.json`; log `figs/recall/logs/s06_v56_run.log` (START with commit and counts, DONE rc=, MISSING, ALLDONE; exit code 1 if
a JSON is missing). A development set: `summarize_v56 --dir <runs> --seeds 999 --ids 950 951`.

**Summary.** Validation (stops, naming the run): settings of each run (stream, rows, response, split, K, seed, label, rules,
calibration record, particles, horizon, variant, sources, the settings block of its configuration; 1-D setting options,
cov-len:4, s2 floor, phases, horizon 6, full; no emulator intercept or correction), the design's queries, entrance laws and
values (PlantSim), flat never fires, non-firing = flat, history mass 1 - W where fired, the two configurations equal where W
cannot act, no stream twice. Measures (early n <= 3, history-eligible queries; runs averaged within a seed, then seeds, then
ratios): early MAE first / rev / all, first ratio (also per seed), gain; paired differences of (0.20, 0.25) minus flat, minus
(0.45, 0.02) and minus (0.45, 0.25) (t interval, sign-flip p); NTR_0, NTR_0.02, positive excess; firing by n and visit;
per-level harm (PlantSim); coverage, mean PIT, PIT tails, width and sd of the posteriors (PlantSim, n <= 6, theta* < 30 and all
levels; flat, original and strict:0.20 of both configurations). Readings 1-4 as the specification (`summarize_v56.LIMITS`,
tolerance 1e-9, nan fails): 1 first ratio <= 1.02 in R4 R20 P4 P20; 2 gain >= (2/3) max(0, gain of (0.45, 0.02)) in R4 R20;
3 mean first ratio over R4 and P4 <= that of (0.45, 0.25) - 0.01, and lower (by more than 1e-9) in at least two seeds, a seed's
value being the mean of its two ratios; 4 coverage (theta* < 30, all visits) >= that of (0.45, 0.25) - 0.02 in R4 and R20.
Keep (0.20, 0.25) for PlantSim if all hold, else drop. 1-D portability: reading 1 in all eight settings, reading 2 in the
recurring ones (H, P, as v5.2), and the eight-setting mean early MAE ratio (all visits) below that of (0.45, 0.25); it counts
only with a PlantSim keep (statement: replace 0.45 generally / PlantSim only / 0.45 stays).

**Checks.** `python -m calib.recall.test_v56 [test ...]` (about 40 s): the tuned pair (`check_tuned`, also its refusals);
defaults against commit cdcdf97 bit for bit (runs without strict:0.20 under `--calib`, v5.5 rows, plant1 without `--calib`)
and with strict:0.20 the old record plus its posteriors; the identities above on PlantSim and 1-D runs; the launcher with a
stand-in for python (the 408 command lines written out from the specification and the v5.2 jobs, parts, skip, MISSING / exit 1,
development options, refusals); the summary by loops on made-up records (every measure, the readings by hand, each stop);
every reading at its limit (at, within, beyond the tolerance; nan; the seed count; negative original gain; sensitivities and
emu without a role; each statement). test_v53 and test_v55 pass with the change. Smoke (seed 999, ids 950-951, 40 runs, 2
workers, 1024 particles): all ran, the summary validates them (development set; one seed, so reading 3's seed count fails by
construction there).

### v5.7 rising theta-dependent emulator correction with noise-based shrinkage (PlantSim) (2026-12-21)

Fixed before any run: `docs/notes/v57_spec.md` (binding; design in consultation 11 of the consultation log in `docs/notes`); all
it does not change is v5.5 (`docs/notes/v55_spec.md`). Exploratory: the shape was chosen after seeing v5.5's held-out results; a
failure closes the correction programme on the existing PlantSim rows. Code: `calib/recall/dim_real.py` (`CORR_FORMS`, `h57`,
`v57_estimate`, `emu_corr_v57`, `emu_corr(..., form=)`, `PlantProblem.corr_form`, `make_real_stream(..., corr_form=)`),
`dim_screen.py` (flag `--emu_corr_form`, the header; `lik_sim` unchanged: it already calls `PlantProblem.corr`), `dim_borrow.py`
(text only), `summarize_v57.py` and `test_v57.py` (new), `figs/recall/logs/s07_v57_run.sh` (new, gitignored: `git add -f`).
Opt-in: without `--emu_corr_form v57` (default `v55`) every batch, record and printed line is that of commit 65fd3c3 (checked
bit for bit: v5.5 correction runs of each arm kind, v5.4's intercept, plant1, the 2-D family; three runs of the v5.5 smoke at
M = 1024 reproduce their JSON and text).

**Correction (`--emu_corr VERSION --emu_corr_form v57`).** d(theta) = a h(theta), h(theta) = (theta / 20) clip((theta - 12) / 3,
0, 1), theta in minutes at each particle (`PlantProblem.corr` with `corr_form = "v57"`): 0 up to 12 min, theta / 20 from 15 min
(0.75, 1, 1.25, 1.5 at 15, 20, 25, 30). It acts where v5.5's d acts (fuser log likelihood, min SSE and s_t^2, every borrow
likelihood or projection, all through `lik_sim`); not in retrieval, the true-curve distances, motion or floor. Estimator on the
calibration rows of the version's levels (v5.5's rows, responses and versions): r_i = y_s,i - y_sim(x_i, theta*_i)
(`cal_residuals`), h_i = h(theta*_i), S = sum h_i^2, b = sum h_i r_i / S, tau = sqrt(sum_L n_L h(L)^2 s_L^2) / S (s_L the sample
sd, ddof 1, of the residuals of level L, n_L = 20 their number), a = sign(b) max(|b| - tau, 0) (`v57_estimate`). V0: a = 0, the
run without `--emu_corr` number for number. `real_info['emu_corr']`: version, form, shape, response, levels, cal_block (rng for
emu), a, b, tau, S, N, per_level {minutes: n, s, h}, rows; the header names a, b, tau and S. Refused: `--emu_corr_form v57`
without `--emu_corr`, an unknown form, and all v5.5 refuses. On the smoke (seed 999, K 950-951): real a +0.0195 .. +0.0258 (b
+0.0224 .. +0.0286, tau 0.0023-0.0036); synthetic a +0.0013 .. +0.0098 (tau 0.0096-0.0134); in test_v57's sample (seeds
998-999, five splits) 14 of 25 synthetic a are 0 (shrinkage) and some are negative.

**Commands.** 900 runs: arms B3-B7 of v5.5, seeds 1070-1072 with K = 300 + 10 (seed - 1070) + j, j = 0..9 (block j = K mod 10),
versions V0 V15 V20 V25 V30 Vall, settings of v5.5 plus `--emu_corr_form v57` (BRPC_V57_WORKERS default 5, BRPC_V57_ARMS,
BRPC_V57_VERSIONS; development only, all three together and never the study seeds or folder: BRPC_V57_SEEDS, BRPC_V57_IDS,
BRPC_V57_OUT, marked DEVELOPMENT in the START line). The launcher starts only if dim_real knows the v57 form. Then the summary,
which needs all 900:

    bash tools/mac/job.sh start v57 -- bash figs/recall/logs/s07_v57_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v57     # --dir figs/recall/s07/v5.7 --out <dir>

One run (screen seconds at M = 1024, one thread, 4 workers busy: B7 4.5, B3 / B4 8.6, B5 / B6 11.7; versions alike; about 3 s more
for start-up): the 60-run smoke took 164 s wall on 4 workers, so the 900 runs about 35 min on 5 workers.

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 20 --row_split v55 --response real \
        --split_id 950 --seeds 999 --emu_corr V25 --emu_corr_form v57 --s2 floor --particles 1024 --M_query 1024 \
        --mc_scale auto --horizon 6 --sources flat --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 \
        oracle-switch --calib --json out.json

Output `figs/recall/s07/v5.7/<arm>_s<seed>_k<K>_<version>.json` and `.txt`, `tables.md`, `summary.json`; log
`figs/recall/logs/s07_v57_run.log` (START with date, commit, changed files under calib and counts, DONE rc=, MISSING, ALLDONE;
exit code 1 if a JSON is missing). A development set: `summarize_v57 --dir <runs> --seeds 999 --ids 950 951`.

**Summary.** v5.5's validation, assembly, measures, readings K1-K7 (`summarize_v55.LIMITS`, tolerance 1e-9, nan fails) and
verdict, unchanged (its functions), on records with the v57 form; the correction check recomputes a, b, tau, S and per level n,
s, h from the rows (tolerance 1e-9) and the firing record of every rule is checked. Consequence: keep (all hold) or ask (K1 alone
fails while B3's coverage rises by >= 0.04): request new PlantSim output (three 200-row panels at each of 5-30 min, 3,600 rows,
x random in the physical box, balanced R; with ask the correction is not kept); drop: the correction programme on the existing
rows closes. Beside, without a role: b, tau, a per run and version (real, synthetic); mean PIT per level of every calibration rule
and of the entrance laws, baseline and corrected, with the mean over 5-25 min of |level mean PIT - 0.5| (cancellation; levels
without a law left out and counted: B7 has no 5-min query); NTR_0, NTR_0.02, positive excess and firing of every rule but flat
on early queries, baseline and corrected, per visit, to 4 decimals with (events / queries) pooled; bias change per level with
d = a h(theta*).

**Checks.** `python -m calib.recall.test_v57 [test ...]` (85 checks, about 85 s): h by hand; the estimator by loops for every
version, both responses, several seeds and splits, and on made-up residuals (a > 0, a < 0, the a = 0 shrinkage branch, b just
inside tau; refusals); lik_sim, min SSE, the fuser's and the borrow filters' likelihoods with a h(theta of the particle) by loops;
retrieval unchanged; a simulator with the known offset y_sim - 0.1 h(theta) corrected by the v57 d of a = 0.1 = the unbiased run
to 1e-9 in every borrow path, biased without d, and left biased at 25 min by v5.5's shape; V0 with v57 = the run without the
flag; `--emu_corr_form v55` = no flag; a version whose a is 0 = V0; the summary's checks accept runs of each arm; refusals; the
launcher with a stand-in for python (the 900 command lines from the specification, skip, MISSING / exit 1, development overrides
all or none, study seeds and folder refused, precheck stderr shown); the summary by loops on made-up records (every stop,
measures, b / tau / a, level PIT and cancellation, NTR and firing with counts, bias change); every K and the ask branch at their
limits (with and without the tolerance, 1e-6 beyond and inside), nan, the rules beside and the secondary assembly without a
role; defaults against commit 65fd3c3. test_v53 to test_v56 pass with the change. Smoke (seed 999, ids 950-951, 60 runs, 4
workers): all ran (rc 0), the summary validates them (development set: one seed, no reading counts).

### v5.8 predictive-evidence veto on borrowing (PlantSim and 1-D) (2026-12-21)

Fixed before any run: `docs/notes/v58_spec.md` (binding; design in consultation 12 of the consultation log in `docs/notes`). Code:
`calib/recall/summarize_v58.py` and `test_v58.py` (new), `figs/recall/logs/s08_v58_run.sh` (new, gitignored: `git add -f`). No
screen code: every run holds the rules the veto is composed from, and the summary composes it per query. The launcher starts only
if `summarize_v58.precheck` passes (the W = 0.25 tuned file by `summarize_v56.check_tuned`, `dim_borrow.CALIB_RECORD` holding
original, flat and sgate:8, lambda_0 = 1/2, the rules).

**What mix:log:0's lam is (checked in the code and recomputed from the particles, test_v58).** In a v5.2 run, at the query after
batch t = tau + n - 1 where original fires, lam_n = expit(logit lambda_0 + sum_{s = tau..t} [log u_s(R_n) - log u_s(U)]),
lambda_0 = 1/2 (`borrow_rules.LAM0`, no share), u_s(P) = the mean over the filter's equally weighted particles of the tempered
likelihood of the whole batch s (`borrow_rules.log_value`; PlantSim `dim_borrow.lam_after(..., log_odds=True)` over the steps
of `Borrow.run`, 1-D `borrow_v52.lam_at` over `Filt.lu`; both `borrow_rules.logit_path`); elsewhere lam = 0. R_n = 0.75 H_n +
0.25 U is original's prior (its filter, the same random numbers), U is flat's. So lam_n = Z_n(R_n) / (Z_n(R_n) + Z_n(U)), Z the
bootstrap filter's estimate of the prefix evidence (factors common to both filters cancel). lam is not the posterior history
mass: under exact filtering (the fuser's transition is Markov, so Z is linear in the prior) that is h_n = 1 - W Z_n(U) / Z_n(R_n)
= (5 lam - 1) / (4 lam) at W = 1/4 (lam 1/2 -> h 3/4, 1/3 -> 1/2, 1/5 -> 0). Hence log Z(R) - log Z(U) > log(1/2) <=> h > 1/2
<=> lam > 2 W / (1 + 2 W) = 1/3: consultation 12's cut is right, the specification's wording "lambda = the posterior history
mass" is loose. Exact filtering gives lam >= 1/5; the Monte Carlo estimates can go below (counted as "lam < 1/5").
Availability: PlantSim every query n = 1..6 (horizon 6); 1-D, n <= 6, retrieval and both filters are redone from tau at every n
(lam_n uses R_n); at n > 6 (`--borrow_full`) the recorded lam keeps accumulating with R_6's filter, so the veto there takes the
segment's n = 6 choice (no reading reads n > 6). Saved posteriors (PlantSim): original, flat, sgate:8 (`dim_borrow.CALIB_RECORD`
within the run's rules); the veto's interval, PIT and coverage are original's where it borrows, else flat's (original's equals
flat's where original does not fire: checked). wflat:0.02, mix:log:0 and pmix:1 have no saved posterior, so no coverage row
(recording them would change `dim_borrow.py`).

**Cells.** One configuration: `--tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02 mix:log:0
sgate:8 pmix:1`. flat; (0.45, 0.02) = wflat:0.02 (= original of a W = 0.02 run number for number, PlantSim and 1-D: test_v58);
(0.45, 0.25) = original; veto (primary) = original's value iff original fires and lam of mix:log:0 > 1/3, else flat's;
mix:log:0 (the veto's score as a soft weight), sgate:8 and pmix:1 (the v5.2 soft gate; pmix:1 here runs on original's W = 0.25 filter, so it is not number for number v5.2's, W = 0.02): descriptive
comparison rows without a role. Adding sgate:8 and pmix:1 changes no other number of a run (common random numbers: each prior's
filter draws from its own generator seeded by the query; PlantSim and 1-D, test_v58).

**Commands.** 204 runs: PlantSim arms R4 R20 (plant1-replay 4 / 20 rows, real), P4 P20 (plant1, real), E4 E20 (plant1-replay,
`--response emu`, diagnostic), `--row_split both --split_id K`, K = 400 + 10 (seed - 1080) + j, j = 0..9, settings of v5.3
(`--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib`); 1-D: the eight v5.2 settings
(options of `figs/recall/logs/s02_v52.jobs` and `s02_v44_run.sh`, cov-len:4, both phases, `--borrow_horizon 6 --borrow_full`);
stream seeds 1080-1082. BRPC_V58_WORKERS default 5, BRPC_V58_PARTS default all fourteen parts; development only, all three
together and never the study seeds or folder: BRPC_V58_SEEDS, BRPC_V58_IDS, BRPC_V58_OUT (marked DEVELOPMENT in the START line).
Then the summary, which needs all 204:

    bash tools/mac/job.sh start v58 -- bash figs/recall/logs/s08_v58_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v58     # --dir figs/recall/s08/v5.8 --out <dir>

    .venv/Scripts/python -m calib.recall.dim_screen --real plant1-replay --real_batch 4 --row_split both --split_id 950 \
        --response real --seeds 999 --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat \
        --calib --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02 mix:log:0 sgate:8 pmix:1 \
        --json out.json

One run (wall seconds with start-up at M = 1024, one thread, 2 workers busy, from the smoke): PlantSim R4 11, R20 11, P4 5,
P20 8, E4 10, E20 10; 1-D H 28, P 27, H_nr10 6, P_nr10 6, H_nr18w 8, P_nr18w 8, H_stairs80 30, P_stairs80 30. Total about 2100
run-seconds: about 7 min on 5 workers (the 1-D runs go first).

Output `figs/recall/s08/v5.8/<arm>_s<seed>_k<K>.json`, `<setting>_s<seed>.json` and `.txt`, `tables.md`, `summary.json`; log
`figs/recall/logs/s08_v58_run.log` (START with date, commit, changed files under calib and counts, DONE rc=, MISSING, ALLDONE;
exit code 1 if a JSON is missing). A development set: `summarize_v58 --dir <runs> --seeds 999 --ids 950 951`.

**Summary.** Validation (stops, naming the run): settings of each run (stream, rows, response, split, K, seed, label, rules,
calibration record, lambda_0, particles, horizon, variant, sources, the settings block; 1-D setting options, cov-len:4, s2
floor, phases, horizon 6, full; no emulator intercept or correction), the design's queries, entrance laws and values
(PlantSim), the 1-D layout (`summarize_v56.layout_1d`), flat never fires, non-firing = flat, history masses of each rule's
prior (0.75, 0.98, 0.375, sgate's lambda), mix:log:0 / pmix:1 / wflat:0.02 fire where original fires, lam in [0, 1] and 0
without H, mix:log:0 and pmix:1 = (1 - lam) flat + lam original (1e-9), est_rec = original's estimate (1-D), original's
posterior = flat's where it does not fire, no stream twice, revisits exactly in H and P (1-D). Measures (v5.6 aggregation:
early n <= 3, history-eligible queries, runs averaged within a seed, then seeds, then ratios) for every cell: early MAE first /
rev / all, first ratio (also per seed), gain; paired differences of the veto minus flat, (0.45, 0.02) and (0.45, 0.25) (t
interval, sign-flip p); NTR_0, NTR_0.02 (with events / queries), positive excess; firing by n and visit (with counts);
per-level harm (PlantSim); coverage, mean PIT, PIT tails, width and sd (PlantSim, n <= 6, theta* < 30 and all levels; flat,
(0.45, 0.25), veto, sgate:8). Veto: counts by visit and n (H, borrows, blocked, lost beneficial matches, avoided harm, ties,
lam < 1/5, lam = 1/3), by level (PlantSim), lost and avoided MAE (net = MAE(veto) - MAE((0.45, 0.25))); history weights at early
queries, first vs revisit, mean and share above 1/2 with counts, over eligible queries and over those with H: the veto's 0/1
weight, its score h, lam of mix:log:0 and pmix:1, sgate:8's lambda. Readings 1-4 as the specification (`summarize_v58.LIMITS`,
tolerance 1e-9, nan fails): 1 first ratio of the veto <= 1.02 in R4 R20 P4 P20; 2 gain >= (2/3) max(0, gain of (0.45, 0.02))
in R4 R20; 3 mean first ratio over R4 and P4 <= that of (0.45, 0.25) - 0.01, and lower (by more than 1e-9) in at least two
seeds (a seed's value the mean of its two ratios); 4 coverage (theta* < 30, all visits, n <= 6) >= that of (0.45, 0.25) - 0.02
in R4 and R20. Keep the veto for PlantSim if all hold, else drop. General adoption: also reading 1 in the eight 1-D settings,
reading 2 in H and P, and a lower eight-setting mean early MAE ratio (all visits) than (0.45, 0.25); it counts only with a
PlantSim keep.

**Checks.** `python -m calib.recall.test_v58 [test ...]` (110 checks, about 30 s; incl. the history-weight quartiles and the launcher refusing study split ids 400-429 in development runs): lam by exact filtering on a grid against
the joint (component, theta) filter (Z(R) = (1 - W) Z(H) + W Z(U), lam = Z(R) / (Z(R) + Z(U)) >= W / (1 + W), the history mass
1 - W Z(U) / Z(R), the three equivalent conditions for W = 0.25, 0.02, 0.1, 0.5, and at the cut with the evidence scaled to lam
= 1/3 -+ 1e-7); lam in real 64-particle runs recomputed from the particle sets of both filters (PlantSim R4: every query, the
R_n filter = original's; 1-D P: every record, after n = 6 too) and the cut equivalent on every query; the veto on those records
by loops (errors, interval, PIT, coverage; 1-D frozen choice); common random numbers (with sgate:8 and pmix:1 every other number
of a PlantSim and a 1-D run unchanged; wflat:0.02 of the W = 0.25 run = original of a W = 0.02 run); the precheck and its
refusals; the launcher with a stand-in for python (the 204 command lines from the specification and the v5.2 jobs, parts, skip,
MISSING / exit 1, development overrides all or none, study seeds and folder refused, precheck stderr shown); the summary by loops
on made-up records (every measure, the veto counts, lost / avoided with net = MAE(veto) - MAE((0.45, 0.25)), the history
weights, calibration, the readings and statement by hand, each stop); every reading at its limit (at, within and beyond the
tolerance; nan; the seed count; a negative (0.45, 0.02) gain; the rules without a role; each statement). Smoke (seed 999, ids
950-951, 20 runs, 2 workers, 1024 particles, 2 min): all ran (rc 0), the summary validates them (development set: one seed, so
reading 3's seed count fails by construction). On it the PlantSim veto never borrowed at a first visit (H at 13 / 6 / 18 / 12
early first-visit queries of R4 / R20 / P4 / P20, mean lam 0.20, i.e. h near 0, and lam < 1/5 at 25 of them) and borrowed at
every revisit (lam about 0.85-0.89); sgate:8's lambda sat at 0.32-0.55 at both visits (its cap 0.55), pmix:1's lam near 1
wherever H exists at both visits (P4 first visits 0.67).

### v5.9 calibration audit of the 1-D recall prior (eps 0.45, W 0.25) (2026-12-21)

Fixed before any run: `docs/notes/v59_spec.md` (binding; design in consultation 16 of the consultation log in `docs/notes`). An
audit: no method selection, veto, threshold search or recalibration. Code: `calib/recall/summarize_v59.py` and `test_v59.py`
(new), `figs/recall/logs/s09_v59_run.sh` (new, gitignored: `git add -f`). No screen code: the 1-D screen already records one
interval per query. The launcher starts only if `summarize_v59.precheck` passes (the W = 0.25 tuned file by
`summarize_v56.check_tuned`; `borrow_rules.parse_rules("flat original")` = original, flat).

**Intervals.** `quick_theta_screen` (`--steps`, v4.2 intervals) writes `streams[].steps`: for every segment with history, one
record per query n = 1..min(horizon, segment length), with the central 90 % filtered theta interval after batch t = tau + n - 1
(weighted Q05 / Q95, `predictive.wquantile`): `lo_local / hi_local` (the local filter) and per prior source `lo / hi` where it
fires (`distance` = the eps 0.45 grid rule with the run's W; `flat`'s trigger is the grid rule too, so it fires exactly where
distance does, with the local numbers, and is empty elsewhere). `--horizon 6` (not 3) gives records for n = 1..6 and changes
nothing else (the borrow records and the records n <= 3 identical: test_v59). The summary matches each interval record to the
run's borrow record by phase and t (n, segment, visit, truth exactly, local estimate, distance's firing and estimate against
original's, k_grid, width_t = c_t) and checks that the two configurations of a stream have identical flat endpoints. No PIT is
reconstructed: the below- and above-tail frequencies are the PIT diagnostic.

**Cells.** Two configurations per setting and seed, both `--borrow flat original`, eps 0.45: w02 = the method's tuned file (W =
0.02), w25 = `--tuned figs/recall/s06/tuned_v56_wflat0.25.json` (W = 0.25). flat = lo_local / hi_local; (0.45, 0.02) = w02's
distance interval where it fires, else local; (0.45, 0.25) = w25's likewise: the audited prior.

**Commands.** 48 runs: the eight v5.2 1-D settings (options of `figs/recall/logs/s02_v52.jobs` and `s02_v44_run.sh`, cov-len:4,
s2 floor, 1024 particles, both phases, `--borrow_horizon 6 --borrow_full --steps --priors distance all flat --by_n --v44`) with
`--horizon 6`, stream seeds 1100-1102, two configurations. BRPC_V59_WORKERS default 5, BRPC_V59_PARTS default all eight settings
(run longest first); development only, both together and never the study seeds (however written) or the study folder (or inside
it: symbolic links resolved, case ignored, and by identity when the study folder exists):
BRPC_V59_SEEDS, BRPC_V59_OUT (marked DEVELOPMENT in the START line, log in that folder). Then the summary,
which needs all 48:

    bash tools/mac/job.sh start v59 -- bash figs/recall/logs/s09_v59_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v59     # --dir figs/recall/s09/v5.9 --out <dir>

One run (wall seconds at 1024 particles, one thread, 4 workers busy, from the smoke): H 31, P 31, H_stairs80 33, P_stairs80 33,
H_nr18w 10, P_nr18w 9, H_nr10 7, P_nr10 7 (the same for w02 and w25). Total about 970 run-seconds: about 4 min on 5 workers.

Output `figs/recall/s09/v5.9/<setting>_s<seed>_<w02|w25>.json` and `.txt`, `tables.md`, `summary.json`; log
`figs/recall/logs/s09_v59_run.log` (START with date, commit, changed files under calib and counts, DONE rc=, MISSING, ALLDONE;
exit code 1 if a JSON is missing). A development set: `summarize_v59 --dir <runs> --seeds 999` (marked DEVELOPMENT SET; refused if its output folder is the
study folder or inside it, case ignored).

**Summary.** Validation (stops, naming the run): settings of each run (setting, cov-len:4, no gate, s2 floor, 1024 particles,
phases, seed, horizon 6, priors, v4.2, rules, borrow horizon 6, full, W and eps of its configuration, the settings block), the
layout (`summarize_v56.layout_1d`), the borrow records (`summarize_v56.contents_1d` and `identities`), the interval records
(fields, finite values, visits, n in 1..6, L <= U, distance's interval exactly where it fires, the flat source = local exactly
where distance fires and empty elsewhere), the matching above, the pair (queries, truth, flat's endpoints and estimate, flat's
borrow record, retrieval: firing and k), no stream twice, revisits exactly in H and P. Measures for every history-eligible query,
fired or not, by cell: coverage (closed interval), below-tail (x < L), above-tail (x > U), below - above, mean width, mean
interval score S = (U - L) + 20 [(L - x)+ + (x - U)+]; phases pooled within a seed, seeds averaged, settings weighted equally (a
seed's aggregate = the mean over the settings in that seed); tables by setting x visit (first, rev in H and P, all) x n (1..6,
primary 1-3, secondary 4-6) with counts (queries, fired, misses below / above), fired-only / not fired and full / partial window
(width_t of the query's batch = 1 or narrower) diagnostics, paired seed differences of (0.45, 0.25) minus flat and minus (0.45,
0.02) (`summarize_v52.agg`: mean, t interval, sign-flip p). Readings ((0.45, 0.25), n = 1..3, `summarize_v59.LIMITS`,
tolerance 1e-9, nan fails): 1 coverage in [0.87, 0.93], each tail in [0.02, 0.08], |below - above| <= 0.03, jointly in the
aggregate and in at least two seeds' aggregates; 2 every setting x visit (first in the eight settings, rev in H and P) and every
marginal n = 1, 2, 3 of the aggregate: coverage in [0.84, 0.96], |below - above| <= 0.06; 3 mean width <= flat's, mean score <=
0.95 x flat's, and the score below flat's (by more than 1e-9) in at least two seeds. All pass: approximate early 90 %
calibration on this generator (screening, 3 seeds). The score against (0.45, 0.02) is reported without a role; the
interpretation aids (too wide, a tail excess in the aggregate and two seeds, reading 1 failures shared by flat or only where it
fires) are descriptive.

**Checks.** `python -m calib.recall.test_v59 [test ...]` (119 checks, about 8 s; interpretation flags direction-matched and paired on fired queries after consultation 17; `BRPC_V59_SMOKE=<folder>` adds t_smoke): a
hand-built record (every interval, per-query measure and block mean by hand, truth on L or U covered; each disagreement stops it,
named, also within / beyond the tolerance; the pair catches flat endpoints, retrieval and truth that pass a run's own checks);
real 64-particle runs (seed 999, H, eight segments: matching exact, every interval and measure by loops, fired / not fired,
revisits, n 1..6, full and partial windows present, W changes the interval exactly where it fires, horizon 3 vs 6); the summary
on made-up records (48 runs, seeds 997-999) by loops (every measure, count, aggregate, seed value, fired / window diagnostics,
paired differences, readings and statement by hand, table formats, each stop, a development summary into the study folder
refused); every reading at its limits (at, within 1e-10,
beyond 1e-6; nan; the two-seed conditions of readings 1 and 3; cells without a role; statements; aids); the launcher with a
stand-in for python (the 48 command lines from the specification and the v5.2 jobs, oned() and options as s08, parts, skip,
MISSING / exit 1, the commit in START, longest first, development overrides both or none, study seeds 1100 / "999 1101" /
01102 refused and 1099 / 1103 allowed, the study folder refused in twelve spellings incl. a symlink, other case and the
firmlink path, and in other case before it exists, a folder beside it allowed,
precheck stderr shown). Smoke (seed 999, 16 runs, 4 workers, 1024 particles, 82 s): all ran (rc 0); the summary validates them
and every interval and measure matches the loops over the raw records (t_smoke, 4416 queries). Development set, one seed, so
the seed counts fail by construction; on it (0.45, 0.25), primary, all visits: coverage 0.941, below 0.056, above 0.003, width
0.69 (flat 1.25), score 0.87 (flat 1.51; (0.45, 0.02) 0.82); first visits coverage 0.917, below 0.080; fired-only coverage
0.922, below 0.073; flat itself over-covers (0.975) with almost no above-tail misses (0.005).

### v5.10 explanatory audit of the 1-D filter's over-coverage and one-sided misses (2026-12-21)

Fixed before any run: `docs/notes/v510_spec.md` (binding; design in consultation 18 of the consultation log in `docs/notes`).
Explanatory only: no winner selection, global narrowing or boundary correction; v5.9's calibration and usefulness readings are
reported for every arm without a role. Code: `calib/recall/summarize_v510.py` and `test_v510.py` (new),
`figs/recall/logs/s10_v510_run.sh` (new, gitignored: `git add -f`). No screen code: every arm is options the 1-D screen already
has (no file under `calib` other than the two new ones changed). The launcher starts only if `summarize_v510.precheck` passes
(v5.9's precheck, and the screen takes each arm's kappa label, s2 mode and lam).

**What the options do** (read in `multiregime.py`, `quick_theta_screen.py`, `theta_fuse_pf.py`; checked on real runs in
test_v510 t_real):
- `--lam L` = `MRConfig.lam`: noiseless curve f_L(x) = y_sim(x, theta*) + L (eta(x; phi) - y_sim(x, theta*)). L = 1 is the default
  (eta: the simulator is discrepant) and `--lam 1` computes exactly what no `--lam` does (every stream record, aggregate and seed
  table identical; only `config.cfg` gains `lam`). L = 0: the simulator is correct at theta*. theta* (full-window L2 projection),
  regimes, segments, windows, batch sizes, inputs and noise draws do not depend on L (`make_stream`'s design generator has its
  own seed), but the stream number (`theta_fuse_pf.stream_id`, from the MRConfig's text) does: the lam 0 arms have other particle
  draws, so there are no common random numbers across lam (there are within a lam).
- `--kappa cov-len:K`: alpha_t = c_t ** K with c_t = hi - lo of the batch's design window (1 on [0, 1]); K = 4 gives the half
  windows 1/16, K = 0 gives every batch alpha 1 (no tempering), in the history and in every query filter; same stream number for
  both K.
- `--s2 floor | nofloor` (v4.4, already there; no new flag): s_t^2 = max(0.04, min_g SSE_t(g) / N_t) | max(min_g SSE_t(g) / N_t,
  1e-10); the seed does not depend on it.

**Arms** (every run: the eight v5.9 settings, `oned()` of s09, 1024 particles, both phases, `--borrow_horizon 6 --borrow_full
--horizon 6 --steps --priors distance all flat --by_n --v44 --tuned figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat
original`): l1k4 `--lam 1 --kappa cov-len:4 --s2 floor` (the v5.9 configuration), l1k0 `--lam 1 --kappa cov-len:0 --s2 floor`,
l0k4 `--lam 0 --kappa cov-len:4 --s2 floor`, l0k0 `--lam 0 --kappa cov-len:0 --s2 floor`, l1k4nf `--lam 1 --kappa cov-len:4 --s2
nofloor`. Stream seeds 1110-1112: 120 runs. Cells as v5.9: flat = lo_local / hi_local; (0.45, 0.25) = distance's interval where it
fires, else local.

**Window classes.** The records hold each batch's c_t and N_t, not where its window lies, so the summary rebuilds each stream's
design from its seeds (`make_stream` with the setting's MRConfig; `summarize_v510.design`) and stops unless it agrees with every
run's records (number of batches, each segment's tau and length, each batch's N_t, c_t, theta* exactly, alpha_t = c_t ** K of the
arm, every window one of design H's four). Class of the query at t = tau + n - 1, from the windows of its segment's batches
tau..t: full (any [0, 1]), partial-mid (partial only, at least one [0.25, 0.75]), partial-side (partial only, [0, 0.5] and
[0.5, 1] only); groups also partial (= partial only) and all. On v5.9's study records this reproduces consultation 18's table
exactly (early flat: full 2302 queries, misses 10 below / 16 above, width 0.389; partial-mid 2214, 99/4, 1.270; partial-side
2108, 2/6, 2.133; at n = 4..6 partial-mid 191/4, partial-side 2/1; test_v510 t_v59).

**Commands.** BRPC_V510_WORKERS default 5, BRPC_V510_PARTS default all eight settings (run longest first, then seeds, then
arms); development only, both together and never the study seeds 1110-1112 (however written) or the study folder
`figs/recall/s10/v5.10` (or inside it: symbolic links resolved, case ignored, and by identity when it exists; the guards are s09's
verbatim): BRPC_V510_SEEDS, BRPC_V510_OUT (marked DEVELOPMENT in the START line, log in that folder). Then the summary, which
needs all 120:

    bash tools/mac/job.sh start v510 -- bash figs/recall/logs/s10_v510_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v510     # --dir figs/recall/s10/v5.10 --out <dir>

Per run (stream seconds at 1024 particles, one thread, 4 workers busy, from the smoke): H, P, H_stairs80, P_stairs80 about 29;
H_nr18w, P_nr18w about 5; H_nr10, P_nr10 about 3 (alike in every arm). Smoke wall 205 s for 40 runs on 4 workers, so the study is
about 8-9 min on 5 workers. Output `figs/recall/s10/v5.10/<setting>_s<seed>_<arm>.json` and `.txt`, `tables.md`, `summary.json`;
log `figs/recall/logs/s10_v510_run.log` (START with date, commit, changed files under calib, counts, arms; DONE rc=, MISSING,
ALLDONE; exit code 1 if a JSON is missing). A development set: `summarize_v510 --dir <runs> --seeds 999` (marked DEVELOPMENT SET;
refused into the study folder or inside it).

**Summary.** Validation (stops, naming the run): v5.9's description (`summarize_v59.check_1d`, W = 0.25) with the arm's lam,
kappa and s2 (config and the streams' s2 reports); v5.9's record checks (layout, borrow records, interval records, matching); the
design above; the arms of a stream agree on the queries and truth, and the arms of one lam on the retrieval (firing, k, k_grid)
and true-curve distances; no stream twice; revisits exactly in H and P. Measures: v5.9's (`summarize_v59.block` / `combine` on
the window group's queries) for flat and (0.45, 0.25), by arm x window group x visit x n (1..6, 1-3, 4-6), per setting and
aggregate. Readings (`summarize_v510.LIMITS`, tolerance 1e-9, nan fails; flat, all visits; each condition in the aggregate and,
per condition, in at least two seeds' aggregates: a reduction > 0 there, or for reading 3 the change within the limit too):
1 tempering, in both lam arms (K4 -> K0): partial-only n <= 3 mean width reduced by >= 20 % of K4's and coverage by >= 0.02;
2 discrepancy, at cov-len:0 (lam 1 -> 0): full-window n = 1 excess coverage (coverage - 0.90) reduced by >= 0.03 and the
partial-mid n = 1 signed below - above reduced by >= 0.03; 3 floor negligible: l1k4nf against l1k4, |early coverage change| <
0.01 and |mean width change| < 5 % of l1k4's, for flat and (0.45, 0.25). Also per arm v5.9's readings 1-3 on (0.45, 0.25)
(`summarize_v59.reading1/2/3`, no role) and the paired seed statistic of each comparison (`summarize_v52.agg`, descriptive).

**Reporting after the code review** (consultation 19: ready to run; the study was launched from 26c2b4b unchanged; these are
summary-only and descriptive, written before any study result; no reading, limit, condition or seed rule changed):
- Reading 2 by setting: the full-window n = 1 flat coverage reduction l1k0 -> l0k0 of each of the four H settings (P has no full
  window) and its contribution to the aggregate (reduction / 4: the contributions add up to reading 2's value), per seed too.
  Caption: lam 1 -> 0 removes the discrepancy's projection bias and its dispersion together, so their parts are not separately
  identified; H and H_stairs80 share every batch's input, window, size and noise draw and the segments (theta* differs), and
  H_nr10 / H_nr18w those of H's first batches (other segments and theta*), so the four contributions are not independent
  (`summarize_v510.SHARED`, checked on seeds 997-999 in t_classes).
- Partial-side split: left-only (only [0, 0.5] among the batches tau..t), right-only (only [0.5, 1]) and mixed-side (both), with
  v5.9's measures (coverage, below, above, below - above, width, score, counts) by arm x n x cell, all visits, aggregate.
- Markdown: '|' escaped in every table cell (reading 3's absolute values had broken twelve rows). The per-reading table names its
  paired statistic: reading 1's width the relative reduction (A - B) / A, reading 1's coverage and reading 2 A - B, reading 3 the
  signed change B - A (width in theta units). The two-seed rule is stated as per condition (different conditions may be met by
  different seeds), with the joint seeds per reading (in the direction of every condition; no role).
- Floor activity at both lam values: the records hold per stream only quantiles q05..q95 and the mean of s_t^2 / noise variance
  (`quick_theta_screen.s2_report`), not per-batch values, so binding is bracketed, not counted: a quantile at level l at the floor
  (floor arms: ratio 1 = sigma_eps^2 / 0.04; nofloor: under 1, where the floor would bind) puts at least floor((T - 1) l) + 1 of
  the T batches there, one above it at most ceil((T - 1) l). Per arm and setting: median of the streams' medians [min, max], mean
  bracket, streams at the floor on at least half their batches, guard hits. The report's `below` is the share under 0.25, not the
  floor. Reading 3's text now says it tests the floor in the original configuration (l1k4: lam 1, cov-len:4) only.
- A stream's s_t^2 report incomplete or not over its batches stops the summary.

**Checks.** `python -m calib.recall.test_v510 [test ...]` (165 checks with the smoke, about 92 s; without t_v59 and t_smoke about
35 s; `BRPC_V510_SMOKE=<folder>` adds t_smoke): window classes and sides by hand, the design independent of lam and equal to
`make_stream`'s, the shared draws of the H settings; the floor bracket by hand and on 3000 made-up streams (the true share always
inside); consultation 18's table from v5.9's records (t_v59); real 64-particle runs (`--lam 1` = no `--lam` bit for bit,
each arm's description, a run read as another arm named, the record checks, the design against every arm, alpha_t per K, stream
numbers per lam, arms_pair, each option changing the local estimates, classes and intervals by loops); the summary on made-up
records (120 runs, seeds 997-999) by loops (every measure, seed value, count and aggregate setting list per arm x window group x
visit x n x cell, window counts, the 20 reading conditions and v5.9's readings per arm, joint seeds and the paired statistics,
reading 2 by setting, the partial-side split, floor activity against the made-up streams' true shares, every table row's '|'
count, each stop incl. the design, the arms and the s_t^2 reports, a development summary into the study folder refused); every reading at its limits (at, within 1e-10, beyond 1e-6; the two-seed
conditions; nan; blocks a reading does not read); the launcher with a stand-in for python (the 120 command lines from the
specification, l1k4 = s09's W = 0.25 command with `--lam 1`, guards verbatim from s09, parts, skip, MISSING / exit 1, the commit
and arms in START, order, development overrides both or none, study seeds 1110 / "999 1111" / 01112 refused and 1109 / 1113
allowed, the study folder refused in twelve spellings incl. a symlink, other case and the firmlink path, and in other case before
it exists, a folder beside it allowed, workers not a number refused, precheck stderr shown; precheck refusing an arm's kappa or
s2).

**Smoke** (seed 999, 40 runs, 4 workers, all rc 0; one seed, so every two-seed condition fails by construction; the aggregate
conditions): reading 1: partial-only early flat width lam 1 1.734 -> 0.357 (-79 %), coverage 0.976 -> 0.498; lam 0 width 0.516
-> 0.105 (-80 %), coverage 1.000 -> 0.916. Reading 2: full-window n = 1 flat excess coverage 0.085 -> 0.032 (reduction 0.053);
partial-mid n = 1 flat below - above +0.642 -> -0.041 (reduction 0.683; at lam 1 without tempering every partial-mid n = 1 miss is
below, 127/0). Reading 3: early coverage change 0.0000 for both rules, width change 0.12 % (flat) and 0.09 % ((0.45, 0.25)). v5.9's
readings pass in no arm; (0.45, 0.25) early coverage l1k4 0.941 (below 0.057 / above 0.003), l1k0 0.585, l0k4 0.954, l0k0 0.911
(0.024 / 0.065), l1k4nf 0.941. The summary validates the smoke and every interval, window class and measure matches the loops
over the raw records and the rebuilt design (t_smoke, 4416 queries per arm). The added reporting on the smoke: reading 2's 0.053
comes from H (reduction 0.100, contribution 0.025) and H_stairs80 (0.1125, 0.028); H_nr10 (10 queries) and H_nr18w (21)
contribute 0. Partial-side at l1k0, n = 1 flat: left-only coverage 0.309 (below - above +0.198), right-only 0.888 (-0.112);
mixed-side has no n = 1 query. Floor: per-stream median s_t^2 / 0.04 at lam 1 3.62-9.18, every stream's q05 above the floor
(at it on at most about 5 % of the batches); at lam 0 1.00 in every stream (at the floor on about 50-75 % of the batches: q50 at
it, q75 above); l1k4nf has l1k4's medians and every stream's q05 at or above 1 (under it on at most about 5 % of the batches).

### v5.11 veto under sharp 1-D likelihoods (final 1-D screen) (2026-12-21)

Fixed before any run: `docs/notes/v511_spec.md` (binding; design in consultation 20 of the consultation log in `docs/notes`:
the last 1-D screen; no further tuning of the 1-D discrepancy likelihood). Code: `calib/recall/summarize_v511.py` and
`test_v511.py` (new), `figs/recall/logs/s11_v511_run.sh` (new, gitignored: `git add -f`). No screen code: every rule and arm is
an option the 1-D screen already has (no file under `calib` other than the two new ones changed). The launcher starts only if
`summarize_v511.precheck` passes (v5.10's precheck, the two arms equal to v5.10's, lambda_0 1/2, the cut 1/3 at W = 0.25, and
the rules below parsing to original, flat, wflat:0.02, mix:log:0 with mix:log:0 of share 0).

**Runs.** The eight 1-D settings of v5.9 / v5.10 (`oned()` of s10, verbatim), 1024 particles, both phases, `--borrow_horizon 6
--borrow_full --horizon 6 --steps --priors distance all flat --by_n --v44 --tuned figs/recall/s06/tuned_v56_wflat0.25.json
--borrow flat original wflat:0.02 mix:log:0`, in v5.10's arms l0k0 (`--lam 0 --kappa cov-len:0 --s2 floor`, PRIMARY: correct
simulator, no tempering) and l1k0 (`--lam 1 --kappa cov-len:0 --s2 floor`, diagnostic). Stream seeds 1120-1122: 48 runs.
W = 0.25 and W = 0.02 are carried by the same runs, no paired configurations: the screen evaluates every listed borrow rule per
run, original is the fixed rule (eps, W) = (0.45, 0.25) and wflat:0.02 is (0.45, 0.02) at the same eps. The screen records
intervals (`streams[].steps`) only for the run's own W (distance = original's), so (0.45, 0.02) has MAE only; the specification
uses it only as the MAE reference (reading 4), and v5.9's "score against (0.45, 0.02)" is reported as not available.

**Cells** (interval queries t = tau + n - 1, as v5.9): flat = lo_local / hi_local; (0.45, 0.25) = distance's interval where
original fires, else local; veto = the v5.8 veto unchanged: original's (distance's) interval where original fires and lam of
mix:log:0 > 1/3 (= 2 W / (1 + 2 W) at W = 0.25; strictly, no tolerance, as v5.8's code), else flat's; at n > 6 the segment's
n = 6 choice (frozen). The choice is composed per borrow record by v5.8's own `summarize_v58.compose` (through
`summarize_v511.compose_veto`) and carried to the interval query of the same phase and t. Oracle (consultation 20, descriptive):
at first-visit n = 1 the lower-scoring of the fixed rule's and flat's intervals, the fixed rule's elsewhere. MAE cells for
reading 4: flat, (0.45, 0.02) = wflat:0.02, (0.45, 0.25) = original, veto (v5.8's composition).

**Commands.** BRPC_V511_WORKERS default 5, BRPC_V511_PARTS default all eight settings (run longest first, then seeds, then
arms); development only, both together and never the study seeds 1120-1122 (however written) or the study folder
`figs/recall/s11/v5.11` (or inside it: symbolic links resolved, case ignored, and by identity when it exists; the guards are
s10's verbatim): BRPC_V511_SEEDS, BRPC_V511_OUT (marked DEVELOPMENT in the START line, log in that folder). Then the summary,
which needs all 48:

    bash tools/mac/job.sh start v511 -- bash figs/recall/logs/s11_v511_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v511     # --dir figs/recall/s11/v5.11 --out <dir>

Per run (1024 particles, one thread, 4 workers busy, from the smoke): H, P about 32 s, H_stairs80, P_stairs80 about 35 s,
H_nr18w, P_nr18w about 10 s, H_nr10, P_nr10 about 6 s (alike in both arms). Smoke wall 85 s for 16 runs on 4 workers, so the
study is about 4 min on 5 workers. Output `figs/recall/s11/v5.11/<setting>_s<seed>_<arm>.json` and `.txt`, `tables.md`,
`summary.json`; log `figs/recall/logs/s11_v511_run.log` (START with date, commit, changed files under calib, counts, arms; DONE
rc=, MISSING, ALLDONE; exit code 1 if a JSON is missing). A development set: `summarize_v511 --dir <runs> --seeds 999` (marked
DEVELOPMENT SET; refused into the study folder or inside it).

**Summary.** Validation (stops, naming the run): v5.10's description (`summarize_v510.check_run`) with v5.11's rules and
lambda_0; v5.9's record checks (layout, borrow records of original and flat, interval records, matching); the extra rules as
v5.8 checks them: wflat:0.02 fires exactly where original does, flat's error and estimate where it does not, history mass 0.98
(mix:log:0 0.375) where it fires and 0 elsewhere, every error |estimate - theta*|, lam in [0, 1] and 0 where original does not
fire, mix:log:0's estimate (1 - lam) flat + lam original, est_rec original's estimate where it fires, nan elsewhere; each
interval record's N_t its borrow record's, and the design's (v5.10's rebuilt design and s_t^2 report checks); the two arms of a
stream agree on the queries, N_t and truth; no stream twice; revisits exactly in H and P. Measures: v5.9's
(`summarize_v59.block` / `combine`; per run phases pooled, seed means, settings weighted equally) for flat, (0.45, 0.25), veto and
oracle, by arm x visit x n, per setting and aggregate, plus the H and P revisit aggregate. Readings (l0k0 decides; tolerance
1e-9, nan fails; `summarize_v511.LIMITS`):
1 mitigation, first visits n = 1, eight settings: premise S_fixed > S_flat + 1e-9 (a condition, Amendment 1: without a positive
excess there is nothing to mitigate, reading 1 is not met and no share removed is reported); a S_fixed - S_veto >= 0.5 (S_fixed -
S_flat); b the veto's score below the fixed rule's (by more than 1e-9) in at least two seeds; c the veto's coverage >= 0.84.
2 retention, revisits n <= 3, H and P combined: S_flat - S_veto >= (2/3) max(0, S_flat - S_fixed) (2/3 of the fixed rule's gain
when positive, else >= 0; nan if the fixed gain is nan). The blocked revisits of this scope are counted and printed; where the
veto blocks none, veto and fixed decisions there are identical, reading 2 reduces to a nonnegative fixed gain (equal negative
gains are not met), and a pass is named preservation by identical decisions, not an improvement by the veto (Amendment 1).
3 v5.9's readings 1-3 unchanged (`summarize_v59.reading1/2/3`) on the veto and on the fixed rule, in both arms.
4 v5.8's three 1-D MAE adoption checks (`summarize_v58.first_ratio_cond`, `gain_cond`; mean all-visit ratio of the veto below the
fixed rule's), reported without a role.
Claims (Amendment 1): readings 1 and 2 in l0k0 = the narrow negative-transfer mitigation claim; those and v5.9's readings 1-3
of the veto, all in l0k0, = a calibration-and-usefulness claim for the veto limited to the correct simulator; a claim spanning
both configurations also needs v5.9's readings 1-3 of the veto in l1k0 (`calibration_both`; the table's l1k0 line concerns
those v5.9 readings alone; l1k0's readings 1 and 2 have no role); the fixed rule is a comparator only. Reported besides: veto counts on the borrow records (`summarize_v58.counts`: borrows / blocked,
blocked lost / avoided by MAE, lam < 1/5, lam = 1/3) by arm x setting x visit x n; blocked and borrowed matches by the interval
score (d = S_fixed - S_flat per query: harmful d > 0 / beneficial d < 0 / ties; avoided, lost, net = S_veto - S_fixed) for
n <= 6, pooled over seeds and settings and so descriptive only (Amendment 1), with the equally weighted S_veto - S_fixed of the
same queries beside each row and its decomposition (by setting, by the veto's state) per visit and n (on the smoke, l1k0
first-visit n <= 3: pooled -0.0011, equally weighted +0.0511); the score decomposition of veto - fixed, veto - flat and fixed - flat in the scopes of readings 1, 2 and all n <= 3 (score
= width + below penalty + above penalty; by setting with its contribution, batch size N_t, visit, and veto state borrows /
blocked / not fired; every split adds up to the aggregate difference); the oracle against flat (consultation 20's 0.9528 x flat
on v5.10's records); paired seed differences (`summarize_v52.agg`, descriptive); both arms' aggregate and per-setting tables.

**Checks.** `python -m calib.recall.test_v511 [test ...]` (149 checks with the smoke, about 25 s; without it about 7 s;
`BRPC_V511_SMOKE=<folder>` adds t_smoke): the veto by hand (lam exactly 1/3 does not borrow, 1/3 + 1e-12 does, n > 6 frozen at
n = 6, no H no borrowing; lam > 1/3 <=> h > 1/2) and summarize_v511's constants equal to v5.8's; real 64-particle runs of both arms
(every record check, the veto equal to v5.8's own `queries_1d` + `read_1d` and to the hand rule on every record, intervals,
states, N_t and per-query measures by loops, a v5.10 record refused); v5.8's 24 1-D study records (30480 eligible queries): the
veto equal to v5.8's, query for query; the summary on made-up records (48 runs, seeds 997-999, lam at and around 1/3) by loops
(every measure, seed value, count and settings list per arm x visit x n x cell, readings 1-4 and v5.9's readings, veto counts,
blocked by score, decomposition, oracle, table rows, each stop incl. the rules, lambda_0, the arms, the extra rules' identities and
N_t; a development summary into the study folder refused); every reading at its limits (premise strict, a / c / 2 at, within
1e-10, beyond 1e-6; b's two seeds incl. equal, within 1e-9 and nan; reading 2's two branches and nan; reading 3 per arm and cell;
reading 4's limits; l1k0 without a role; Amendment 1: no share without the premise, incl. a negative excess; reading 2 with
no blocked revisit: equal positive and zero gains met and named preservation, equal negative gains not met; the l1k0 line and
the both-configurations statement; blocked revisits, the equally weighted values beside the pooled net and their decomposition
by loops; the seeds' wording from their number); the launcher with a stand-in for python (the 48 command lines from the specification,
each = v5.10's command of the arm with wflat:0.02 mix:log:0 added, guards verbatim from s10, parts, skip, MISSING / exit 1, the
commit and arms in START, order, development overrides both or none, study seeds 1120 / "999 1121" / 01122 refused and 1119 /
1123 allowed, the study folder refused in twelve spellings incl. a symlink, other case and the firmlink path, and in other case
before it exists, a folder beside it allowed, workers not a number refused, precheck stderr shown; precheck refusing an arm, the
rules in another order or mix with a share).

**Smoke** (seed 999, 16 runs, 4 workers, all rc 0; one seed, so every two-seed condition fails by construction). The summary
validates every run; the veto equals v5.8's code on all 16 records and every interval, state and measure matches the loops over
the raw records (t_smoke, 4416 queries per arm). l0k0: reading 1 premise met (first n = 1 score flat 0.1443, fixed 0.1741, veto
0.1720), a not met (removed 0.0021 of the excess 0.0298, share 0.07), c not met (veto coverage 0.825; flat 0.902, fixed 0.832);
reading 2 not met (fixed and veto gain -0.0015: in l0k0 the veto never blocks a revisit). l1k0: veto worse than fixed at first
n = 1 (3.957 against 3.781, flat 3.678), reading 2 met (0.0439 >= 0.0296). v5.9's readings: none met for either cell in either arm
(l0k0 veto early coverage 0.908, below 0.027 / above 0.065, score 0.1260 against flat's 0.1194; reading 2 24/26 conditions, fixed
23/26; l1k0 1/26). Reading 4 not met in either arm (l0k0 first ratio 1.10 in H, 1.10 H_nr10, 1.12 P_nr10). Veto counts l0k0 first
n = 1: 404 borrows, 29 blocked (12 lost / 16 avoided by MAE); none blocked in the stairs settings. Decomposition l0k0 first n = 1:
veto - fixed -0.0021, all from the blocked queries (width -0.0033, below +0.0022, above -0.0010). Oracle: l0k0 0.946 x flat (fixed
1.060, veto 1.055), l1k0 0.972.

**Amendment 1** (consultation 21, the code review; written into `docs/notes/v511_spec.md` before launch; summary-only, no
reading, limit or run changed): the premise and share, reading 2's identical-decisions case, the claim scope and the pooled
tables as above; the header's "three seeds" now follows the number of seeds (the smoke says "one seed"). On the smoke: l0k0 blocks
0 of 840 early revisits (so its reading 2 is the fixed rule's revisit gain, -0.0015: not met), l1k0 7 of 840.

### v5.12 preparation: joint correction x veto evaluation on fresh PlantSim panels (2026-12-21)

Fixed before any code: `docs/notes/v512_spec.md` (binding; design in consultation 22 of the consultation log in `docs/notes`;
the data request `docs/notes/plantsim_data_request.md`). This entry is the preparation (deliverables 1-4); the study waits for
the delivered panels and runs only on them. Code: `calib/recall/panels_v512.py`, `summarize_v512.py` and `test_v512.py` (new),
`figs/recall/logs/s12_v512_run.sh` (new, gitignored: `git add -f`); opt-in additions to `dim_real.py` (`V512`, `V512_CHUNKS`,
`v512_rows`, `panels_of`, `panel_arrays`, `panel_residuals`, `emu_corr_v512`, `make_panel_stream`; `make_real_stream(...,
panels=None)` dispatches only for `row_split="v512"`) and `dim_screen.py` (`--panels CSV`, `--row_split v512`, `--emu_corr` also
with v512 and its refusal texts naming v512, one header fragment only for v512 runs); `summarize_v57.estimate(..., res=None)`
and `summarize_v58.contents_plant(..., design=None)` take an optional argument (defaults unchanged).

**Opt-in proof.** Four existing configurations at 1024 particles (dev seed 999, ids 950 / 951: v5.7 B3 = plant1-replay 20
`--row_split v55` real V25 v57; v5.7 B6 = replay 4 emu Vall v57; v5.8 R4 and P20 = `--row_split both` with v5.8's tuned file and
rules) run with the code of a3d65a8 (git archive) and with this tree: JSON (run times and the `--json` path apart, key order
included) and printed text equal for all four. `test_v512 t_defaults` repeats this at 64 particles against 9d92925 (v5.7 real
and synthetic correction runs, v5.8 R4 and P20, a default plant1 run, five streams of seed 998 bit for bit).

**Panels (deliverable 1, `panels_v512.py`).** Delivered file `data/plantsim_v512/panels.csv`, manifest beside it
(`panels.manifest.json`). Checks: the raw header first (csv module, before pandas, which renames duplicates: exact names, none
twice, none empty), schema (columns, empties, numbers, whole t / mode / W / R / M1 / M2 / Q, finite responses, mode 1, levels
5-30, sec = 60 min, (panel_id, CustomerLbd_min, t) unique so t may run over the panel or restart at each level, row_id unique if
there), design (3 panels, 200 rows per level per panel, the physical box, R balanced per panel and level: 51 values, four three
times, 47 four times), isolation ((W, R, M1, M2, Q) distinct within a level over all panels and none equal to a
physical_data.csv row at the same level, of ANY mode: stricter than the request's mode-1 wording). In the delivered file the
panel ids in numeric (else text) order are the panels of seeds 1090, 1091, 1092; a development panel's seed is that of its id
DEV<seed>. Rows sorted by level then t are row ids 0..1199 (the same order under either t numbering). `freeze` (once, on
delivery) writes the manifest (sha256, bytes, per-panel digests and seeds, the facts of the checks, physical_data.csv's sha256,
commit, time, and `frozen_code`: the tag `recall-v5.12-frozen` and its commit), never overwrites, and needs the tag with calib,
the emulator files, physical_data.csv, the two tuned files and the launcher equal to the tag's (`frozen_code`: no changed,
deleted or new file); `verify` re-checks everything, physical_data.csv's sha256 included; `verify --study` and the study's
summary also run `frozen_check` (the recorded tag still the recorded commit, those files still the tag's; a later commit
touching none of them, the data commit, is allowed); `guard`: the delivered file gives only the study streams (seed s with K =
500 + 10 (s - 1090) + j), development files never a study seed or id. `generate` writes development panels with the same schema
and design from the emulator (`default_rng([512, s])`, panel ids DEV<s>, y_s = y_sim + A h57(theta) + 0.10 e, A = `--inject`,
`--noise`), with a development manifest; refused for study seeds and inside `data/plantsim_v512/`.

    .venv/Scripts/python -m calib.recall.panels_v512 freeze                           # on delivery, once
    .venv/Scripts/python -m calib.recall.panels_v512 verify --study
    .venv/Scripts/python -m calib.recall.panels_v512 generate <dir>/panels.csv --seeds 1190 1191 1192 [--inject 0.05] [--noise 0.03]

**Freeze procedure (on delivery, before any run).** (1) Add `.gitattributes` with `data/plantsim_v512/* -text` (no line-ending
conversion, so the sha256 stays the delivered bytes). (2) Commit the code as it stands and tag it `git tag recall-v5.12-frozen`
(the frozen code; freeze, `verify --study`, the launcher and the study's summary refuse without the tag or when the code or
emulator artifacts differ from it; the launcher also refuses a tree with changed or new files under calib). (3) Put the file at
`data/plantsim_v512/panels.csv`, run `panels_v512 freeze`, then `verify --study`. (4) Commit the CSV and its manifest together;
if the data may not be pushed, commit the manifest only and write the CSV's sha256 into this workdoc. (5) If freeze fails (any
check), return the delivery to its provider with the failing checks: no code change, no threshold change, no run.

**Streams (deliverable 2).** `--row_split v512 --panels CSV --split_id K`: v5.5's cross-fitting geometry on the panel of the
seed with no discard (200 ids per level): `default_rng([56, s, l])` permutation, calibration block j = K mod 10 (20 rows) at
15-30 min, the other 180 screened; 5 and 10 min the first 180 (the other 20 rows of those levels are never read, by design: the
same 180 screened rows per level everywhere); screening order `default_rng([53, K, l])`; v5.5's chunks (R20 120 + 60, R4 4 x 44,
P4 180) and P20 = plant1 at 20 rows, all 180 screened rows of a level in 9 batches (cross-fitted monotone). Residuals cached per
(file sha256, seed, response, K); the correction (v5.7's estimator only: `--emu_corr V --emu_corr_form v57`) from the panel's
own calibration rows (`real_info.emu_corr` records panel, file sha256, rows, a, b, tau, S, per level). Synthetic responses (E
arms): v5.5's `default_rng([54, K])` over the panel's rows. Labels as v5.5's, so the versions of a run share every random
number.

**Launcher (deliverable 3).** 1,080 jobs = 6 arms (R4 R20 P4 P20 E4 E20) x 3 panels x 10 splits x 6 versions (V0 V15 V20 V25 V30
Vall); fixed retrieval, the veto, flat and W 0.02 are rules within each run (v5.8's configuration `--tuned
figs/recall/s06/tuned_v56_wflat0.25.json --borrow flat original wflat:0.02 mix:log:0 sgate:8 pmix:1`), so the 2 x 2 of
correction and retrieval adds no runs: the specification's count, by construction (`s12_v512_run.sh --count` prints the
derivation). The study is refused unless `data/plantsim_v512/panels.csv` and its manifest exist and `panels_v512 verify --study`
and `summarize_v512.precheck` pass, and only from committed code (no changed or new file under calib) equal to the frozen tag's;
the START line records the tag and its commit. BRPC_V512_WORKERS (default 4), _ARMS, _VERSIONS; development only, all four
together: BRPC_V512_SEEDS, _IDS, _OUT, _PANELS (never study seeds 1090-1092, ids 500-529; the output never in the study folder
or the delivered folder; the panels never in the delivered folder, verified as development panels). A development summary
refuses --dir / --out in either folder (real paths without case, and by identity).

    bash tools/mac/job.sh start v512 -- bash figs/recall/logs/s12_v512_run.sh
    .venv/Scripts/python -m calib.recall.summarize_v512                    # --dir figs/recall/s12/v5.12 --out <dir>
    BRPC_V512_SEEDS="1190 1191 1192" BRPC_V512_IDS=950 BRPC_V512_OUT=<dir> BRPC_V512_PANELS=<dev panels.csv> \
        bash figs/recall/logs/s12_v512_run.sh                              # a development set
    .venv/Scripts/python -m calib.recall.summarize_v512 --dir <dir> --seeds 1190 1191 1192 --ids 950 --panels <dev panels.csv>

**Summary (`summarize_v512.py`).** Validation per run (stops at the first problem): settings (v5.8's, with split v512, K,
version, form v57, particles, the prior box [1, 30] and both noise settings 0.10), contents and identities (summarize_v58's,
with the v5.12 design), coverage (every saved coverage flag: the queries of original, flat and sgate:8, the entrance laws and
the no-history queries, against its saved 95% interval and the truth, where the truth is more than 1e-6 from both bounds: the
quantiles have six decimals; on the 324 development records no flag was within 1e-6), layout (panel sha256 / kind / id / seed,
block, chunks, calibration and screening ids per level, batch row ids recomputed from the specification; no calibration row
screened), the correction recomputed from the panel's residuals (`summarize_v57.estimate`), v5.5's version checks, a equal
between arms of the same responses. The veto is composed per record (evidence under each correction) and assembled with the
errors (corrected = V15-V30 held out, Vall at 5 and 10 min; baseline V0). Decision = K1-K7 of the veto, corrected against
uncorrected (`summarize_v55.kread`; B3 = R20, B4 = E20, B5 = R4, B6 = E4, B7 = P4), and v5.8's readings 1-4 on the corrected
assembly (reading 1 over R4 R20 P4 P20, P20 the cross-fitted monotone stream); all must pass. Broad first-visit claim: also
reading 3 without 30 min. K2's precision flag as v5.7 (`summarize_v57.BORDER` 7.5e-7: within it the six-decimal PITs do not
decide K2; reported with the verdict K2 the other way). Beside: correction x veto interaction per arm and visit (paired),
absolute first-visit excess with ratio and its paired change, levelwise calibration 5-25 min (coverage, PIT, tails, width, sd;
cancellation |PIT - 0.5|), b / tau / a per version, v5.8's tables for both assemblies, the secondary assembly's K1-K7. A
development set's report says "development check" (no confirmation, no claim) and states its own panels and splits.

**Development smokes (deliverable 4; dev panels only).** Verdicts on development panels test the code, not the method: they
carry no expectation for the study. Set 1 (noise 0.10, the model's sigma): panels seeds 1190-1192, A = 0 and A = 0.05, K = 950,
1024 particles, the launcher at 4 workers: 108 runs each in 4 min 13 s (zero) and 4 min 14 s (injected); summaries in 3 s.
Injected: a > 0 in every real run and version (V15-Vall means +0.031 to +0.036, b +0.041 to +0.049, tau 0.009 to 0.013),
synthetic-response arms a about 0; K3 (R20 early MAE reduction) 0.56, decision fail on K2 and reading 1 R4 (one split,
development data). Zero: real a mostly 0 (means -0.003 to 0), K3 -0.006 (fail), decision fail on K3, K7, reading 1 R4. Screen
seconds per run at 1024 particles (4 busy workers): R4 9.3, R20 7.6, P4 4.3, P20 6.0, E4 9.3, E20 7.8, plus about 2 s start-up:
the study's 1,080 runs take about 42 min on 4 workers (about 34 min on 5), the summary well under a minute. Set 2 (noise 0.03, A
= 0.025: about the residual sd and a of physical_data.csv in v5.7): panels seeds 1390-1392, K = 950, 108 runs (7.6 min on 2
workers): tau 0.0028-0.0036 per version (v5.7's real data 0.0025-0.0035), a +0.021 to +0.022 in every real run and version, K3
0.59; the decision passes end to end (K1-K7 and readings 1-4; reading 3 without 30 min not met, so no broad claim). On all three
sets (3 panels each) the independent recomputation of `test_v512` (`hand`: from the JSONs alone) gives every K1-K7 and reading
condition's value, limit and met of the summary, and the same decision.

**Checks.** `python -m calib.recall.test_v512` (about 2 min, 190 checks): loader checks (raw header: duplicate NetRevenue with
the first zeros, misspelled, spaced and empty names refused, a BOM passes; each schema / design / balance / repeat / physical
overlap problem found; row order irrelevant; t over the panel or per level), manifest (missing, changed file, changed manifest,
kind rules, never overwritten, delivered freeze with a temporary DELIVERED, guard's ids, development seeds from the ids in
non-ascending and different-digit orders, freeze and the study's summary and verify refused without the frozen tag, the recorded
physical_data.csv digest), frozen code (a temporary repository: a data commit allowed; a changed, new or deleted file, code
committed after the tag, a missing tag or another commit refused), rows (= specification, blocks partition each upper level,
disjoint, pairing of arms and versions, P20 9 batches per level, job count), isolation (another panel's change leaves a panel's
stream, residuals and correction unchanged), correction (= v5.7's estimator by loops; injected detected, synthetic and zero
not), CLI refusals, launcher (stand-in python: study refused without the delivered file and manifest, the 1,080 command lines,
development refusals including output in the delivered folder, a dirty tree in study mode; real verification refuses a changed
development file), decision truth table, K2 precision flag, the independent hand recomputation of every condition on the small
runs, and 2 x 36 small runs end to end with tampering stops (also a coverage flag flipped, the prior box, a noise setting),
development wording and the development summary's folder refusals. Unchanged and passing: test_v55 t_geometry t_value t_paths
t_v0 t_cli, test_v57 all but t_launcher and t_defaults, test_v58 all but t_launcher and t_lambda_real.

### Generating the v5.12 panels in Plant Simulation: tools/plantsim_generate (2026-12-21)

A folder to copy to a Windows PC with Plant Simulation and `DBCsystem_v3.spp`; it gives the rows of
docs/notes/plantsim_data_request.md. Uses nothing of the frozen code but `panels_v512`'s checks (design and tests only).

    .venv/Scripts/python tools/plantsim_generate/make_design.py          # here, once (done); again: checks the shipped files
    .venv/Scripts/python tools/plantsim_generate/test_generate.py        # stand-in for Plant Simulation, seconds
    RUN.bat [--model FILE.spp] [--prog_id ID] [--limit N]                # on the Windows PC (= py -3 run_plantsim.py ...)

`make_design.py`: design seed 20261221, streams [seed, panel], [seed, 0] (run order over all 3,600 rows), [seed, 9]
(verification rows); t = 1..1200 is the place in the run order within the panel. `run_plantsim.py` (standard library + pywin32):
the calls of `calib/project2_plantsim.py`; first 12 rows of physical_data.csv mode 1 must come back to 0.5 (and the first of them
again), else it stops; a run that fails or exceeds 300 s is tried once more after a restart, then stays missing; resumes. Writes
`outputs/panels.csv` (the columns of `panels_v512.COLUMNS`), `outputs/panels.meta.json`, `outputs/run_log.txt`. On delivery
panels.csv goes to `data/plantsim_v512/` unchanged, then `panels_v512 freeze`.

### v5.13 and v5.14 exploratory retrieval studies: tools/recall_explore (2026-12-21)

Specifications (binding, written before any run): `docs/notes/v513_spec.md` (matched-history retrieval audit on the real rows) and
`docs/notes/v514_spec.md` (the unchanged v5.8 veto on a PlantSim-like synthetic); design in consultations 24 and 25 of the
consultation log in `docs/notes`, eps schedule from section 6 of `docs/notes/eps_batch_derivation.md`. Exploratory: they adopt
nothing and change neither v5.12 nor an earlier verdict. No file under `calib/` or among the frozen paths of v5.12 is changed or
added (`panels_v512.frozen_code` still passes): all code is in `tools/recall_explore/`, which imports `calib`. Launchers
`figs/recall/logs/s13_v513_run.sh`, `s14_v514_run.sh` (new, gitignored: `git add -f`).

**Core (`core.py`, both studies).** `Bank` = one stream position by position around the screen's own functions: curves
`dim_screen.MeanCurves`, min SSE, `ThetaPF` (filter, FFBSm; seed `(seed, TAG, sid, 1024)`), selection `dim_screen.rule`, prior,
query filter and predictive values `dim_borrow.Borrow.run`, evidence `dim_borrow.lam_after`; v5.8's configuration (W = 0.25 tuned
file, s2 floor, prior box [1, 30] min, scaled curves, no correction). It exists because `screen_stream` always takes every entrance
of every closed segment and one eps: `Bank.query(tau, n, ents, {rule: (eps, W)})` takes any entrances and any eps, and gives for
each rule lam = Z(R_n) / (Z(R_n) + Z(flat)) of that rule's own prior. Its only own formula is the line that averages the squared
curve differences. The veto is composed in the summaries by `summarize_v58.compose` (borrow iff the rule fires and lam > 1/3).

**v5.13 (`gen_v513.py`).** Per seed (2300-2302), redraw (10) and level, `default_rng([513, seed, redraw, level])`: 6 history and 3
query blocks of 20 rows, disjoint, the duplicate (t = 180) removed; a batch of b rows = the first b of its block. At 10 and 15 min 20
of the 24 / 22 eligible near-repeat rows are reserved first and none of the eligible rows enters a history. Configurations: K1 (six
batches, one entrance; b = 4, 10, 20), K1of12 and K7of12 (b = 4, 10: those six batches, then six from positions 10-13 or 10-19 of the
same blocks; first entrance alone against all seven, on the very same smoothed laws). Each query (level, n) against the exact and
each adjacent level's history, one closed segment at a time; near-repeats (n = 1) with mode 0's responses and batch-mean theta.
Rules flat, eps 0.20, 0.45, schedule (`core.SCHEDULE` by b, K = number of candidate windows, n). Pairing: one stream number per
(seed, redraw); every history sits at positions 0-11 of its own bank, a query always at the same position, so its random numbers are
the same against every history, configuration, rule and b.

**v5.14 (`gen_v514.py`).** Per seed (2400-2499) one permutation of the 1,192 distinct mode-1 inputs and one noise vector; batch j owns
positions 20 j .. 20 j + 19 and uses the first b, so inputs, noise and filter randomness are shared by all midpoints (12.5, 17.5,
22.5), gaps (1, 2, 3, 5 min), orders, b (4, 10, 20) and arms. A(12) B(12) A'(6); the control A(12) A'(6) reuses A's smoothed laws and
A' with A's seven entrances only (= a stream without B, bit for bit). n = 1..6. Rules flat, (0.45, 0.25) with its evidence, (0.45,
0.02). Arm "discrepancy": + 0.025 h(theta*) in the responses, diagnostic.

**Commands.**

    bash tools/mac/job.sh start v513 -- bash figs/recall/logs/s13_v513_run.sh         # 30 runs (one per seed and redraw)
    .venv/Scripts/python -m tools.recall_explore.summarize_v513                       # --dir figs/recall/s13/v5.13 --out <dir>
    bash tools/mac/job.sh start v514 -- bash figs/recall/logs/s14_v514_run.sh         # 100 runs (one per seed)
    .venv/Scripts/python -m tools.recall_explore.summarize_v514                       # --dir figs/recall/s14/v5.14 --out <dir>
    BRPC_V513_SEEDS="999 998" BRPC_V513_OUT=<dir> [BRPC_V513_REDRAWS=2] bash figs/recall/logs/s13_v513_run.sh     # development
    BRPC_V514_SEEDS="999 998" BRPC_V514_OUT=<dir> bash figs/recall/logs/s14_v514_run.sh                           # development
    .venv/Scripts/python -m tools.recall_explore.summarize_v513 --dir <dir> --dev     # likewise summarize_v514
    .venv/Scripts/python -m tools.recall_explore.run v513 --seed 999 --redraw 0 --json <file>       # one run; v514 --seed 999
    .venv/Scripts/python -m tools.recall_explore.test_recall_explore [t_... ...]      # checks, half a minute

BRPC_V513_WORKERS / BRPC_V514_WORKERS default 5. The launchers have s11's guards: START with date, commit and the number of
uncommitted files, finished JSONs skipped, DONE / MISSING / ALLDONE, exit code 1 if a JSON is missing; development seeds and folder
together, never the study folder (or inside it). A development run of either study refuses the seeds of both (2300-2302 and
2400-2499, however written), in the launchers and in the runner. **The study runs only from committed code** (s12's rule): the
launcher and every `run ... --study` refuse when `calib`, `tools/recall_explore` or one of the two launchers differs from HEAD or is
not in it (`core.uncommitted`; the launchers need `git add -f`, and an unadded one is found although git ignores it). So commit first,
and do not edit these files while a study runs: the runs not yet started would stop (DONE rc=1, MISSING); after a commit a relaunch
resumes. Before anything starts the launchers run `run manifest`: v5.8's precheck, the schedule against the specification's text, and
`manifest.json` (design, sha256 of the code and data a record depends on, runs), written once; a later launch with other code, data,
design or runs is refused, and the summaries refuse a record with another manifest key. Changing `core.py`, `run.py` or a study's
generator after its launch therefore needs a new folder; the summaries are not in the key.

**Summaries.** Both check every record first (design, identities, errors against estimates, distances against firing).
v5.13, in this order: missed exact matches by level and admitted adjacent levels by ordered pair, per configuration, n and rule,
before / after the veto (with the 10 % / 5 % targets and 95 % t intervals over the redraws); the harm where a wrong level is
admitted, per pair: MAE ratio and minutes against flat pooled over only those comparisons (interval: whole redraws resampled, the
same pooled mean recomputed, resamples without an admission left out), and what of them the veto still borrows; the same with 30
min (diagnostic); near-repeats (descriptive): borrow rate of the rule and of the veto and error against flat, by b; feasible eps;
one window against seven; then, as a secondary table, readings 1 and 2 of the specification. No verdict is drawn on those two:
reading 1 averages over the comparisons without an admission, which have flat's error, and at eps 0.45 the admissions inside 5-25
min are almost exclusively of the pair 20-25 min, so it hardly tells the rules apart; reading 2 measures eps 0.45 without the veto
against itself, and its gain comes almost wholly from the 5-min level. The table prints both counts.
v5.14: the three readings per midpoint, gap and b with 95 % intervals over the seeds, the gap x b map, mitigation apart, firing,
wrong borrowing admitted / avoided, right borrowing lost (by error, of the matches with a right-level window only; other blocked
revisits apart), coverage, error by n, controls, the discrepancy arm. Reading 3 (coverage loss <= 0.02) rarely binds, because the
95 % intervals cover almost always whatever the rule: "all three hold" is in practice readings 1 and 2; the summary says so with
the number of settings where 3 fails and where it alone decides, and the coverages. The 1.65 against 2.376 nats of the
specification concern 22 against 23 min (midpoint 22.5, gap 1) at b = 4 only: no rule can accept the right level 90 % and the
wrong one at most 5 % of the time there, even with a known shared history; that does not by itself mean that the MAE, gain or
coverage readings must fail.

**Readings of the text (choices to confirm).** (1) Adjacent levels: the eight ordered pairs of 5-25 min equally weighted (the ratio
with the five query levels equally weighted is printed beside it). (2) The twelve-batch history = the natural six, then the six from
the unused rows, so its first entrance has the natural history's distances. (3) K in the schedule = the number of candidate windows
(K1of12: 1). (4) No eligible near-repeat row in any history, not only the 20 used. (5) v5.14's gain is of the main stream's A'; the
control is descriptive. (6) v5.14's coverage pools first visits and revisits, n <= 3. (7) n = 1..6 are run although the readings use
n <= 3 (A' has six batches; error by n is asked for).

**Checks** (`test_recall_explore`, 190 with the smokes, 31 s): rebuilt v5.8 R4 and R20 runs (seed 1080, split 400) = the saved
records of `figs/recall/s08/v5.8` bit for bit in distances, windows, estimates (flat, original, W 0.02), errors, evidence and
posteriors, and the veto = `summarize_v58.read_plant`'s; `screen_stream` on v5.14's main stream and on a v5.13 comparison at each eps
of the rules = the generators' numbers bit for bit; rows, nesting, near-repeat substitution; history isolation (another history or
query level changes nothing else); one window against seven on one smoothing; pairing and the control; every reading at its limits,
within and beyond the tolerance, nan; feasible eps by brute force; both summaries on made-up records and on the smokes = loops over
the raw JSONs, the harm where admitted and the near-repeats included; tampered records stop; manifests; both studies' seeds refused to
development runs of either; uncommitted, staged, deleted, new or unadded code refused in a temporary repository, by the runner and by
both launchers; launchers with a stand-in python.

**Smokes (development seeds 998, 999; not results).** v5.13, 2 x 10 redraws. They are redraws of the study's own rows, so they preview
it. Missed with one window: 18-28 % at eps 0.20, 0-3 % at 0.45, 1-9 % with the schedule, most of it at 10 min. Admitted: 0 % at 0.20,
0-1 % with the schedule, 25-35 % at 0.45, almost exclusively the pair 20-25 min (840 of 867); none after the veto. Where that pair is admitted
the harm is small: at b = 4, one window, ratio 1.011 (+0.008 min) for a 25-min query against 20 min and 0.990 the other way; at b = 10
and 20 within 0.4 % of flat. With 30 min (diagnostic), b = 4: 30 against 25 min 1.110 (+0.147 min), 25 against 30 min 0.921; the
veto removes both. **Near-repeats are where harm appears and the veto lets it through** (descriptive, n = 1, theta* about 1.3 min
lower). Nominal 15 min, error against flat with the veto: b = 4, the veto borrows in 70-100 % of the redraws, +0.15 to +0.29 min on a
flat error of 0.25; b = 10, 90-95 %, +0.06 to +0.07 min (flat 0.33); b = 20, 65-70 %, +0.09 min (flat 0.38). Nominal 10 min: b = 4,
the veto borrows in 5-50 % and the error falls by 0.02 to 0.25 min (flat 1.19); b = 10, 0-40 %, 0 to +0.04 min; b = 20, never.
v5.14, 2 seeds: readings 1 and 2 hold in 21 of 36 settings; reading 3 fails nowhere (coverage loss exactly 0 in all 36; early
coverage 0.98 flat, 0.99 original and veto), so all three hold in the same 21. The failures are at gaps of 1-2 min and one at 3 min
(22.5 min, b = 4), all of reading 1 (one also of reading 2). In the discrepancy arm coverage is 0.885-0.900 and reading 3 alone
decides one setting. Time: v5.13 about 12 s per run, under 2 min for the study on 5 workers; v5.14 about 4.4 min per seed with 7-8
busy processes, so about 75-90 min on 5 workers (n = 1..3 only: about 55 % of that). About 1 MB per v5.14 seed.

### The paper's methods and the recall methods on the same PlantSim streams: tools/compare_brpc_plantsim.py (2026-12-21)

Question: is our PlantSim theta error lower than the paper's (Table 1, Sudden(5)), and why? Everything wraps or patches
`calib.run_plantSim_v3_std` and `calib.recall` at run time; no file under calib/ changes. Definitions of arms, configurations and
metrics: the module text.

    .venv/Scripts/python tools/compare_brpc_plantsim.py jobs --parts P20 R4 --splits 6      # job lines (name|part|arm|seed|K|method)
    .venv/Scripts/python tools/compare_brpc_plantsim.py jobs --parts sigma                  # matched-noise jobs of the C-E runs in --dir
    .venv/Scripts/python tools/compare_brpc_plantsim.py one "<job line>"                    # one job; skipped if its JSON exists
    .venv/Scripts/python tools/compare_brpc_plantsim.py repro --method C-E --seed 0 --json OUT.json
    .venv/Scripts/python tools/compare_brpc_plantsim.py brpc --arm P20 --seed 1080 --split_id 400 --method RRA --json OUT.json
    .venv/Scripts/python tools/compare_brpc_plantsim.py ours --arm R4 --seed 1080 --split_id 400 --json OUT.json
    .venv/Scripts/python tools/compare_brpc_plantsim.py summary                             # tables.md, summary.json
    .venv/Scripts/python tools/test_compare_brpc_plantsim.py [--quick]                      # about 5 minutes

- Parts: `repro` (the unchanged runner, mode 1, batch 20, seeds 0-9), `PAPER` (the same 1200 rows as a recall stream), `P20 R20 P4
  R4` (the v5.8 streams), `sigma` (B-E and RRA with sigma_eps 0.10, true change points, prior [1, 30], on exactly the runs of the C-E
  records). Methods: `B-E C-E` (profile `cpd_ablation_plus`), `RRA` (`cpd_ablation`), `B-E-k* C-E-k*` (`markov_q_sweep`; `repro` only).
- Flags: `--dir` (default figs/recall/s13/brpc_compare), `--parts`, `--splits`, `--methods` (jobs); `--arm --seed --split_id --method
  --json` (single runs). Seeds 1090-1092 and split ids 500-529 are refused. OMP_NUM_THREADS=1 per process; jobs in parallel with
  `tools/mac/bin/xargs -P N -I{} .venv/Scripts/python tools/compare_brpc_plantsim.py one "{}"`.
- Outputs: `runs/<name>.json` per job, `tables.md` (headline table A: the paper's setting, 20 rows, monotone; table B: ours, 4 rows,
  replay; the secondary arms R20 and P4; what explains the difference; the reproduction; details per arm) and `summary.json`.
- Configuration = prior ([3, 21] or [1, 30], the runner's globals a_s, b_s) x restart (the paper's detector, or the true segment
  starts with the detector off), plus the matched-noise one. Compare our methods with the matched-noise rows only: the published rows
  find the change points themselves and have another prior and noise; on R4, R20 and P4 they are also outside the paper's setting.
- Result (RMSE over all batches, minutes): the paper's own stream, veto 0.695, matched noise 0.701-0.710, Table 1 0.957-1.056; P20 0.641
  against 0.662-0.669; R4 0.735 against 0.780-0.788 (flat 0.775: the rest is recall at revisits); R20 0.643 against 0.692-0.696; P4 0.708
  against 0.677-0.713. RRA's Table 1 mean is not reproduced (1.499 against 1.048), B-E's only in the median. All arms are redraws of
  the rows the recall methods were developed on.

### v5.15 between-visit dispersion of borrowed history: tools/recall_explore (2026-12-21)

Specification (binding, written before any code): `docs/notes/v515_spec.md`; design in consultation 29 of the consultation log in
`docs/notes`. Exploratory: v5.12 and `calib/` are untouched, and so is every file of v5.13 and v5.14 (their summaries still write
the same bytes). New files in `tools/recall_explore/`: `disperse.py`, `gen_v515.py`, `run_v515.py`, `summarize_v515.py`,
`test_v515.py`; launcher `figs/recall/logs/s15_v515_run.sh` (gitignored: `git add -f`). Implemented and tested; the study itself has
not been run.

**The prior (`disperse.py`).** At the query after batch n of a segment, with the unchanged selection (eps 0.45) and weights a_jn,

    P_n = 0.25 U + 0.75 sum_j a_jn (1/K) sum_k H_jk,    x ~ H_j,  theta_1 | x, k ~ N(x, tau_k^2) truncated to [1, 30] min,

fixed tau = sqrt(1.3125) = 1.146 min, mixture tau = 0, 0.5, 1, 2 min. One filter of 1,024 particles per arm replays the prefix once
from P_n with the unchanged transitions and likelihood (`dim_borrow.Borrow.run`, line by line); every particle carries its component
(j, k) or U through the resampling, so the final weight on a component's descendants estimates 0.75 a_jn Z_n(H_jk) / K or 0.25
Z_n(U) over their sum. Veto held fixed: both arms borrow where the unchanged v5.8 veto borrows (the original rule fires and
Z_n(0.75 H_n + 0.25 U) / Z_n(U) > 1/2, from the original rule's own filter), and are flat elsewhere.

**Commands.**

    bash tools/mac/job.sh start v515 -- bash figs/recall/logs/s15_v515_run.sh         # 150 runs, 6 workers (BRPC_V515_WORKERS)
    .venv/Scripts/python -m tools.recall_explore.summarize_v515                       # --dir figs/recall/s15/v5.15 --out <dir>
    BRPC_V515_SEEDS="9000 9001" BRPC_V515_OUT=<dir> [BRPC_V515_REAL=2] bash figs/recall/logs/s15_v515_run.sh      # development
    .venv/Scripts/python -m tools.recall_explore.summarize_v515 --dir <dir> --dev
    .venv/Scripts/python -m tools.recall_explore.run_v515 manifest --out <dir> --seeds 9000 [--real 1]            # then one run:
    .venv/Scripts/python -m tools.recall_explore.run_v515 run syn_s9000 --out <dir>   # near_s9000_r00, R4_s9000_k950, P4_s9000_k950
    .venv/Scripts/python -m tools.recall_explore.test_v515 [t_... ...]                # checks, about 2 min

Runs: `syn_s<seed>` (60 seeds 2500-2559 of v5.14's generator, 72 stream conditions, n = 1..3), `near_s<seed>_r<redraw>` (v5.13's 30
near-repeat redraws, seven configurations, nominal 10 and 15 min), `R4_` and `P4_s<seed>_k<split>` (v5.8's 30 redraws each, n =
1..6). Output `figs/recall/s15/v5.15/`: `manifest.json`, one JSON per run, `tables.md`, `summary.json`; log
`figs/recall/logs/s15_v515_run.log`. Guards as v5.14's: the study runs only when `calib`, `tools/recall_explore` and the launcher equal
HEAD (checked at the launch and by every run), finished JSONs are skipped, a manifest of other code, data, design or runs is refused.
New: every run also compares its own code, data and design with its folder's manifest before it starts, so an edit during a launch
cannot leave records of two versions (consultation 28). The key covers `core`, `disperse`, `gen_v513`, `gen_v514`, `gen_v515`,
`run_v515` and the five `calib` modules; the summary is not in it. Development runs refuse the study seeds of v5.8, v5.13, v5.14 and
v5.15 and the study's split ids; seeds 1090-1092 and splits 500-529 are refused always. v5.14's own runner, left unchanged, does not
know this study: do not start a v5.14 development run on seeds 2500-2559 before v5.15 has been summarised.

**Choices the specification left open.**
1. Positive excess (readings 1, 3): the positive part of each setting's (configuration's) mean excess after averaging over seeds
   (redraws), then the plain mean over settings. This is consultation 29's definition: it gives its 0.141, 0.049 and 0.052 on v5.14's
   saved runs. v5.13 used "excess" for the mean positive part of the single comparisons; that number is printed beside reading 3
   without a role.
2. Reading 1 at n <= 3 weights n = 1, 2, 3 and both orders equally; at n = 1 it takes the first query alone.
3. Reading 2: gains keep their sign and are averaged over the nine settings; the limit is 2/3 max(0, the veto's average).
4. Reading 3: seven configurations (b 4 and 10: K1, K1of12, K7of12; b 20: K1), eps 0.45 only.
5. Reading 4, gap 5: a setting counts if the veto meets all three of v5.14's readings on these seeds; the arm must then meet all three
   itself, with the limit from (0.45, 0.02).
6. Reading 4, R4 and P4: v5.8's aggregation (runs, seed means, seeds). First ratio and gain n <= 3; coverage loss in v5.8's scope
   (theta* < 30 min, all visits, n <= 6), asked of R4 and of P4. Hence n = 1..6 there.
7. The recomputed veto keeps the cut Z_n(P_n) / Z_n(U) > 1/2 (same W). Reported: decisions reopened, by the arm's error against
   flat's, and those it would close. The dispersed filters therefore run wherever the original rule fires, blocked queries included.
8. Particles: x, the entrance and U's share come from the original rule's own systematic draw; tau is dealt in random order to every
   four consecutive borrowed particles; the shifts are inverted from an evenly spread sequence with one random offset per tau. Every
   component's mass is unbiased and within two particles of its share. Monte Carlo sd of an estimate at n = 1, b = 4: 0.014 min for
   both arms (original 0.010; independent draws 0.025-0.029); from n = 2 on all schemes are alike (about 0.02).
9. The new random numbers have their own generator (tag 721), so no number of flat, original or reference moves.
10. Estimate, 95 % interval and evidence are those of the pooled weighted particles, U's included; tau is divided by the 8.39 min of
    the standardised theta, and the truncation is the filter's own box.
11. Stream numbers are those of the earlier studies (v5.14's function of the seed, v5.13's, v5.8's), so the existing arms reproduce
    their saved runs; the summary compares all 90 real redraws with them and stops at a difference (checked once before the run, with
    the existing arms only: all 90 agree bit for bit).
12. Neighbour mass: over the queries where the rule fires; selection = the selection's weight on the other level, posterior = the
    weight of its entrances' descendants, also for the original prior (the tau = 0 filter, which every run checks against the original
    rule bit for bit). For a near-repeat the history counts as its nominal level.
13. Intervals: t over seeds (redraws) for differences, 2,000 resamples of them for ratios and for the aggregates; R4 and P4 t over the
    three seed means, as v5.8. The readings use point values.
14. (0.45, 0.02) is also run on the near-repeats, where v5.13 had none (descriptive).

**Known before the run, and a prediction (c)** (existing arms and arithmetic only; no new arm was evaluated on a study seed or redraw). (a) The decisions
are the veto's. On v5.8's redraws, which R4 and P4 repeat, it borrows at 0 of 450 and 1 of 450 early first visits, and at 0 of 600 in
eight of v5.14's nine gap-5 settings: reading 4's first-visit limits can hardly fail, its gains and coverage decide. (b) Two limits
are already numbers: reading 3's is 0.072 min (half of the veto's 0.144 on v5.13's saved redraws), the R4 gain's 0.071 min (the veto
has 0.099). (c) Prediction: in a Gaussian model of an exact revisit, with v5.14's saved errors of flat and the veto at gap 5, one tau of 1.146
min keeps 8-53 % of the veto's gain and the mixture 57-74 %, against the 67 % that reading 2 asks for (reading 4: 2/3 of the
reference's gain, about 72 % of the veto's on R4): the fixed arm is not
expected to pass; the mixture is a close call, least likely at 20 rows. The model ignores the emulator's shape and the transitions.

**Checks** (`test_v515`, 158 with a smoke). Truncation (cdf at the quantile, edges of the box, no atom, clipping told apart);
allocation and unbiased small masses; tau = 0 alone, as one component and as four, = the original rule and the veto arm bit for bit
(syn, near, R4, P4); mixture posterior, component weights, evidence ratio and Z_n(H_jk) against exact integration on a 2,400-cell grid,
n = 1, 2, 3; existing arms unchanged by the new ones; one v5.14 seed, one v5.13 redraw and one v5.8 redraw of R4 and P4 = the saved runs
bit for bit, the veto included; v5.14's readings and the specification's 0.141 / 0.111, 0.049 / 0.037 and 0.052 / 0.063 from v5.14's
saved runs; every reading at its limit, within and beyond the tolerance and at nan; the summary = loops over the raw records on made-up
runs and on a smoke; the summary in study mode on 150 made-up runs; tampered records, seeds, manifests, uncommitted code, the launcher
with a stand-in python; v5.13's and v5.14's summaries byte for byte. Each of 22 faults injected on purpose (clipping, lost
ancestry, tau in the wrong unit, a shift per batch, the arm's own evidence deciding, wrong limits or settings, ...) made a check fail.

**Time.** On 2 workers: syn 80 s, R4 10 s, P4 4 s, near 2 s per run, 0.6 MB per syn run; about 95 min of processor time in all, so
some 16-25 min on 6 workers.

### v5.16 constant theta inside a segment: tools/recall_const (2026-12-21)

Specification (binding, written before any code; decisions 1-10 at its end, made before any run, settle what it had left open):
`docs/notes/v516_spec.md`; design in consultations 30 and 31 of the consultation log in `docs/notes`; the diagnostic that started it:
`tools/diag_constant_theta.py`. Exploratory: v5.12 and `calib/` are untouched, and so is `tools/recall_explore/` (v5.13-v5.15), which this
package only imports. The code is in a package of its own (decision 10), because the runs of v5.15 refuse any new file in
`tools/recall_explore/`. New: `tools/recall_const/` (`grid.py`, `arms.py`, `stress.py`, `gen_v516.py`, `run_v516.py`, `summarize_v516.py`,
`test_v516.py`) and the launcher `figs/recall/logs/s16_v516_run.sh` (gitignored: `git add -f`). Implemented and tested; the study itself has
not been run. The code was written without reading v5.15's results; they were known when decisions 1-10 were made.

**The filter (`grid.py`).** theta on 1,201 equally spaced points of the prior box, masses in logs:

    F_1 = P L_1,   F_n = (F_{n-1} T) L_n,   Z_n(P) = sum F_n,   posterior = F_n / Z_n,
    T = (1 - h) [N(theta, q^2) truncated to the box, normalised per row] + h U,   L_s = the particle filter's own batch likelihoods.

moving: the filter's q = 0.483 min and h = 0.02; constant: q = h = 0; hazard-only: q = 0, h = 0.02 (flat only). F_n is linear in the start law
P, so U and the three history laws are filtered separately and mixed afterwards. Logs, because under constant dynamics a level can lose
thousands of nats to one stretch of data and win them back (a missed jump); linear masses would have rounded it to 0 for good.

**The arms (`arms.py`).** With the unchanged selection (eps 0.45, weights a_jn, `dim_screen.rule` through `core.Bank`),

    P_n = 0.25 U + 0.75 sum_j a_jn H_j',   H_j' = H_j, or theta_1 | x, k ~ N(x, tau_k^2) truncated to the box with x ~ H_j (once, at entrance),

fixed tau 1.146 min, mixture 0, 0.5, 1, 2 min. Stored law H_j: moving = the smoothed law of the entrance batch (exact forward-backward, what
`ThetaPF.close_segment` estimates); constant = the flat-start posterior of the whole closed segment, one per segment, so the weights of its
entrances add up. Nothing borrowed is ever stored. n = 1..6: selection of that n, prefix replayed once from P_n; from n = 7 on the selection and
veto of n = 6 and the filter goes on. Veto per dynamics: the rule fires and Z_n(H_n) / Z_n(U) > 1/3 with the undispersed H_n (= v5.8's Z_n(0.75
H_n + 0.25 U) / Z_n(U) > 1/2); the dispersed arms of the same dynamics keep it. `Stream` takes inputs and responses only: no truth, level or kind
of stream reaches an arm.

**Commands.**

    bash tools/mac/job.sh start v516 -- bash figs/recall/logs/s16_v516_run.sh         # 260 runs, 6 workers (BRPC_V516_WORKERS)
    .venv/Scripts/python -m tools.recall_const.summarize_v516                         # --dir figs/recall/s16/v5.16 --out <dir>
    BRPC_V516_SEEDS="9000 9001" BRPC_V516_OUT=<dir> [BRPC_V516_REAL=2] bash figs/recall/logs/s16_v516_run.sh      # development
    .venv/Scripts/python -m tools.recall_const.summarize_v516 --dir <dir> --dev
    .venv/Scripts/python -m tools.recall_const.run_v516 manifest --out <dir> --seeds 9000 [--real 1]              # then one run:
    .venv/Scripts/python -m tools.recall_const.run_v516 run syn_s9000 --out <dir>     # stress_s9000, near_s9000_r00, R4_ .. R4bounds_s9000_k950
    .venv/Scripts/python -m tools.recall_const.test_v516 [t_... ...]                  # checks, about 8 min; BRPC_V516_SMOKE=<dir>: t_smoke too

Runs: `R4_ R20_ P4_ P20_s<seed>_k<split>` (v5.8's 30 redraws each, every batch), `R4bounds_s<seed>_k<split>` (R4's 30 redraws again under two
kinds of wrong boundaries), `near_s<seed>_r<redraw>` (v5.13's 30), `syn_s<seed>` and `stress_s<seed>` (seeds 2600-2639). Output
`figs/recall/s16/v5.16/`: `manifest.json`, one JSON per run, `tables.md` (verdict first), `summary.json`; log
`figs/recall/logs/s16_v516_run.log`. A record holds every filter as if its veto let it borrow, and the log evidence ratios of the three laws;
the summary composes the vetoes. Guards as v5.15's: the study runs only when `calib`, `tools/recall_explore`, `tools/recall_const`,
`tools/compare_brpc_plantsim.py`, the launcher and the specification equal HEAD (at the launch and at every run), finished JSONs are skipped,
every run compares its code, data and design with the folder's manifest. The key also covers `calib/*.py`, which run the detector. The
specification is not in the key; its sha256 stands beside it, and the summary refuses any other text than the launch's (a committed edit of
the notes does not stop the runs, but it stops the summary until it is taken back). Development runs refuse the study seeds of v5.8 and
v5.13-v5.16 and the study's split ids; seeds 1090-1092 and splits 500-529 are refused always.

**Choices the specification left open** (all confirmed before any run: its decisions 1-10; the first eight can move a reading).
1. Quadrature: U has half a share at the two end points (trapezoid rule). The diagnostic gives every point the same mass, so its end points
   count double: up to 0.007 min at n = 1 for a posterior that leans on 1 or 30 min, RMSE 0.0005 min on one R4 redraw. With its rule
   (`measure="points"`) the constant flat filter is the diagnostic's to 1e-13 min.
2. Reading 1: RMSE per run over all its batches (first segment and all n included), seed means, then the three seeds; "10-25 min" = the batches
   at 10, 15, 20 and 25 min. On the saved runs of the existing filter this gives the specification's 0.774 / 0.732 and 0.479 / 0.482.
3. Reading 2: first ratio <= 1.02 in each of R4, R20, P4 and P20 separately; n <= 3, the stream's first segment left out (v5.8).
4. Reading 3, excess: v5.15's definition (positive part of a setting's mean excess over the seeds, then the mean over settings), over the nine
   settings of gap 1-3; near: the seven configurations at nominal 15 min.
5. Reading 3, gain: the same nine settings and n <= 3, as in v5.15 (all twelve are printed without a role).
6. Reading 4: coverage over all batches at 5-25 min, asked of each of the four real parts separately; n <= 3 and n > 3 beside it.
7. Stress family = stream kind x boundary condition, twelve in all; the 1.05 is asked of each. RMSE per stream, mean over the settings of a
   kind and over the seeds (R4: over the 30 redraws, which are also the units of its interval).
8. Precondition (decision 4, amended on 2026-12-22 after the code review, before any study run and without any constant arm): the summary
   checks that the moving grid agrees with the particle filter, flat and veto: mean difference within 0.005 min over all batches of each real
   part and of syn; at least 95 % of the batches with a true level of 10-30 min within 0.05 min in each of R4, R20, P4 and P20; 97 % of the
   vetoes equal among the fired queries with n <= 6 in each real part and syn (a part without one is named and does not fail). If it does not
   hold, the verdict says so first, no reading counts and no arm is chosen. Printed without a role: the sd at 10-30 min, at 5 min and over all
   batches, the difference that 95 % of the batches at 10-30 min stay within, the largest one.
9. syn runs n = 1..6 (v5.14's horizon); the readings use n <= 3.
10. The particle references are run again everywhere, stress included; the summary compares them with the saved runs (every batch of
    `figs/recall/s13/brpc_compare`, v5.8's evidence, v5.13's near-repeats) and stops at a difference. Their random numbers are those
    studies'.
11. Intervals: quantiles of the piecewise linear density through the grid points. Reopened and closed decisions are counted at n <= 6 only.

**The stress streams (`stress.py`; decisions 5-9).** The paper's own drifting streams, by the repository's generators, 20 rows per batch, and R4
under wrong boundaries.
- slope: `ThetaDrivenSlopeDataStream` with its runner's five slopes (600 observations); mixed: `MixedThetaDataStream`, main profile (drift
  0.009, jumps 0.28 and 0.38); mode0: the 1,200 rows of PlantSim mode 0; mode2: the same rows with the runner's jump plan (plan seed = the
  seed).
- slope and mixed are the 1-D problem on [0, 3], not PlantSim: the grid has 1,201 points on that box, q and h are the filter's there, and the
  dispersion scales are the same shares of the box as on [1, 30] min (one minute = 1/29). Errors in theta units; only ratios are compared.
- Detected boundaries: the alarms of the paper's C-BRPC-E, run by its own runners with the published settings (windowed CUSUM of the batch
  log surprise; PlantSim prior [3, 21] min; 1,024 particles, seed = the seed), one set per stream for every arm. An alarm at batch i uses
  the batches up to i and opens a segment at i. Under drift it restarts every 4-10 batches, so memory plays almost no part on slope
  (development seeds: the rule fires at 1 of 300 batches; mixed 7-17 of 84, mode0 51 of 120, mode2 68-158 of 171).
- Delayed: every true change two batches late. Missed: every other true change, the first one included. Uninterrupted: pure drift only
  (slope, mode0); there no arm has memory, so the three candidates are the constant flat filter and the reference is moving flat.
- Scored from the first true change on (pure drift: all batches). True change = the batch with the first row after a jump; mode2's jumps fall
  inside batches (truth: the batch mean).
- One repair: the runners' map from theta* to the physical parameter ends at theta* = 1.087, the mixed generator goes down to 1.02; in
  between the responses are nan (2 of 400 development streams). The map is extended below; from 1.087 on it is theirs bit for bit.
- mode0 is one data set: a seed only moves the detector's and the reference filters' particles. mode2 shows rows again after a backward jump
  (on average 34 % of a stream's rows, 20 development seeds): there a borrowed law can hold the very rows it is combined with, in every
  dynamics.
- R4 (decision 9, part `R4bounds`): the 30 redraws of part R4, 24 segments of 12 batches, every level four times, with every boundary two
  batches late (14, 26, .., 278) and with every other true change missed (told: 24, 48, .., 264; not told: 12, 36, .., 276). Same arms, same
  seeds, scored from batch 12, the first true change. Two more families of the general claim; the four readings use part R4 alone, whose
  numbers this addition did not change.

**What wrong boundaries do to an arm.** The arms get the boundaries of the condition and nothing that depends on the true ones.
- Late by two: the first two batches of a level are filtered as the end of the old segment and stored with it; the query starts (n = 1) at the
  level's third batch. A stored segment holds ten batches of its own level and two of the next (the first one twelve and two), 7 entrances (9).
- Missed: nothing restarts. n runs on to 13, 14, .., 24, so there is no query and no retrieval at the new level, also where it is a revisit
  (28 of the 36 missed changes in the three stream seeds; the told ones: 26 of 33): selection and veto stay those of the merged segment's first
  six batches, and the filter carries its posterior of the old level, borrowed law included, into the new one. Moving dynamics can leave
  through q and h; constant ones average both levels.
- Memory of a merged segment: 19 entrances, one per window of six batches, windows across the missed change included. Under moving dynamics
  each has the smoothed law of its own first batch given all 24 batches, which follows the change; under constant dynamics all share one law,
  the flat-start posterior of the 24 batches of both levels. So under constant dynamics a later query can select windows of the right level
  and still get the law of two levels.

**Known before the run** (saved runs of the existing filter and arithmetic; no constant arm was evaluated on a study seed, and on the
study's redraws only against the diagnostic, one R4 redraw, differences printed). If the moving grid repeats the particle filter, reading 1
asks for an R4 RMSE of at most 0.717 (0.98 x 0.732) and, at 10-25 min, below the diagnostic's constant flat 0.439; reading 2 for gains of
0.066 (R4) and 0.021 min (R20); reading 3 for at most 0.072 min on the near-repeats. The general claim cannot be expected under
uninterrupted drift or missed changes: a constant theta averages the whole path, or both levels, whatever is borrowed. Seen by mistake in the
smoke's tables, after the code was final: on its two development redraws of R4 every constant arm is above the 1.05 under late and under
missed boundaries (yes / no only, no values).

**Why the precondition has no limit on the sd.** Where the posterior has several modes, one run of 1,024 particles is itself off: sd between
runs 0.48 min at a batch at 5 min, 1.7 min at one at 10 min (modes at 9.8 and 17.3 min), while four times the grid points move the grid's
number by less than 0.001 min and more particles approach it. A few such batches decide an sd. Simulated on ten development splits laid out as
the study (x 3 stream seeds; no constant arm), share of the sets that break a limit without any fault of the grid (range: these ten splits,
and ten drawn from them):

    limit (flat filters, 40 particle runs per redraw)      R4        P4        R20, P20   any part
    pooled sd <= 0.05 min (first version)                  26-27 %   38-45 %   0-5 %      46-59 %
    sd at 10-30 min <= 0.05 min (second version)           21-23 %   37-41 %   0          44-54 %
    95 % of the batches at 10-30 min within 0.05 min       0         0         0          0       (95 % point: 0.015-0.037 min)
    |mean difference| <= 0.005 min                         0         0         0          0

The whole precondition as amended (mean, 95 % and vetoes together; flat and veto; R4, R20, P4, P20 and syn; 3-40 particle runs per redraw, 24
synthetic seeds, 10,000 sets) is broken in 0 % of the sets of these ten splits and in 0.7 % of those drawn from them: always the mean limit, in
R20 or P20, and almost only where the one split with a difficult segment at 5 min is drawn three times or more. The closest any set came to the
other limits: 98.3 % of the batches within 0.05 min, 99.3 % of the vetoes equal. With an sd limit in place of the 95 % the same sets fail in
44-53 %.

What the limits notice: with the diffusion wrong by 20-25 % on purpose the 95 % is broken in every set of R4 and P4, the sd limit in 20-70 % of
them (neither in P20); a grid shifted by one step (0.024 min) breaks the mean limit in all. Known weak spot: a hazard twice or half as large goes
unnoticed (the sd limit only failed more often with twice the hazard, P4 64-70 % against 37-40 %). That is covered elsewhere: the code review
rebuilt the transition and the arms independently, and `test_v516` compares the streams' own transition with the filter's density (a doubled
hazard in the streams makes it fail).

**Checks** (`test_v516`, 245 with a smoke). Dispersion against scipy's truncated normal (from points at and near both edges; first two moments
from a stored law), mass conservation, the transition against `ThetaPF.trans_pdf`; the recursion, Z_n and the smoother against sums over all 41^4
paths; 1,201 against 3,601 points on R20, P20 and R4 redraws (narrowest posterior 0.042 min, 1.7 steps: means within 1e-4 min, interval ends
0.005, every veto the same); the constant flat filter, and one borrowed prior, against `tools/diag_constant_theta.py` itself on one R4 redraw;
the particle references = nine saved runs of v5.8, v5.13 and v5.14 bit for bit, the moving grid against them (mean difference -0.0002 +- 0.0007
min flat, -0.0007 +- 0.0009 veto; sd 0.014-0.016 above 5 min, 0.04-0.05 at 5 min) and against 50 repeats of smoother and filter, and at two
batches with several modes (5 and 10 min) against repeats with 1,024 and 4,096 particles (the error falls with their number, the grid is unmoved
by four times its points); the selection = `core.Bank.query`'s; Z(0.75 H + 0.25 U) / Z(U) > 1/2 iff Z(H) / Z(U) > 1/3 on 726 priors; one law per
segment, weights added, one replay per prior; only x and y of a batch are ever read; the stress streams = the runners' batches, the detector
causal, the 1-D problem = `dim_screen.screen_stream` bit for bit; R4 under wrong boundaries: the stream is part R4's; told the true boundaries
the same code gives part R4 in every number of all 288 batches; told the wrong ones it gets x, y, those boundaries, a seed, the stream number and
the particle count, nothing else, and other true changes and truths alter no number of a filter; before the first true change every filter has
part R4's numbers (the summary stops otherwise); a missed change starts no query; what a merged and a late segment store; the four readings do
not move when these families do; the summary's definitions on the saved runs of the existing filter = v5.8's and v5.14's summaries, 0.141 / 0.111
and 0.144; every reading at its limit, within and beyond the tolerance and at nan; preference, general claim, precondition (what has a limit and
what has no role); the summary = loops over the raw records on made-up runs and on a smoke; tampered records, seeds, manifests, another
specification than the launch's, uncommitted code or specification, the launcher with a stand-in python. Each of 77 faults injected on purpose
made a check fail.

**Time.** On 2 workers: stress 105-208 s, R4bounds 32 s, P4 26 s, syn 21 s, R4 14 s, P20 7 s, R20 6 s, near 3 s per run, plus 3 s to start;
about 2.9 hours of processor time in all, so some 30-45 min on 6 workers. About 0.7 MB per stress run, 70 MB in all.

### v5.17 numerical audit of the moving grid filter: tools/recall_grid (2026-12-22)

Specification (binding, committed before any code): `docs/notes/v517_spec.md`; design in consultation 34 of the consultation log in
`docs/notes`. Question: is a 1,201-point grid a better implementation than the particle filter of the SAME moving recall model? Nothing about
retrieval. Exploratory: v5.12 and `calib/` stay frozen, `tools/recall_explore/` and `tools/recall_const/` are only imported. New:
`tools/recall_grid/` (`particles.py`, `exact.py`, `arms.py`, `gen_v517.py`, `timing.py`, `run_v517.py`, `summarize_v517.py`, `noise_v517.py`,
`test_v517.py`) and the launcher `figs/recall/logs/s17_v517_run.sh` (gitignored: `git add -f`). Implemented and tested; the study itself has
not been run. How the grid compares in accuracy with the particle filters on the fresh families of the development smoke was neither read nor
printed.

**One model.** theta_{s+1} | theta_s ~ T(theta_s, .) = (1 - h) N(theta_s, q^2) truncated to the box + h U(box), q = 0.483 min, h = 0.02, the
batch likelihoods L_s with the noise scale max(0.10^2, min SSE / rows), the selection (eps 0.45), W = 0.25, six-batch refresh, smoothed stored
laws, and the veto Z(H) / Z(U) > 1/3. All of it is v5.8's / v5.16's code. What differs between the arms is how the integrals are computed:

- `grid1201` (candidate), `grid4801` (numerical reference): v5.16's `grid.Dynamics` (`predict`, `run`, `stored`). The min-SSE search keeps its
  own 1,201 points for every arm.
- `pf512`, `pf1024` (standard), `pf1201`, `pf4096`: systematic resampling, as many query as history particles.
- `pf1024 ancestors`, `pf1024 redraws`: the two stratified schemes below, in the history filter and in the query filters.
- `existing`: `tools/recall_explore/core.Bank` as it is, 1,024 particles.
- Four repetitions of every particle arm (other stream numbers), `existing` included.

**The standard arm and the existing implementation.** The existing code answers the query after batch t by replaying the segment from its
prior with the generator (seed, stream number, t, 712). At n = 1 .. 6 the standard arm does exactly that, for flat and for the borrowing
filter, so all its numbers (estimate, sd, interval, evidence, effective sample size, stored laws) are the existing ones bit for bit; the
summary checks this in every record and stops otherwise. From n = 7 on the selection is frozen and the standard arm goes on from the filter of
n = 6, one step per batch, where the existing code replays 7, 8, 9, .. batches with a new generator each time. The numbers then differ, the
law of every single estimate does not: both are the same bootstrap filter over the same batches (checked with 150 runs each way over 24
batches). Only the dependence between batches differs: errors of a continuing filter persist. A repetition's RMSE is the root of a mean, so
with more spread between repetitions its average is, if anything, slightly smaller: this favours the standard arm, not the grid.

**The schemes keep the model (derivation).** Let F be everything drawn before a step, W_j the normalised weights, A_i the ancestor and
theta'_i the new position of particle i. Two properties are enough:

    (A)  E[number of i with A_i = j | F] = M W_j;
    (B)  for every single i:  theta'_i | F, A_1 .. A_M  ~  T(theta_{A_i}, .).

They give E[(1/M) sum_i f(theta'_i) | F] = (1/M) sum_i E[(T f)(theta_{A_i}) | F] = sum_j W_j (T f)(theta_j) for any f. The evidence of a
filter from the prior P is prod_s u_s with u_s = (1/M) sum_i L_s(theta_i) before weighting. With f = L_t,  u_{t-1} E[u_t | F] = (1/M) sum_j
L_{t-1}(theta_j) (T L_t)(theta_j), and so on back to the first batch, where the systematic draw from P is unbiased for any f: E[prod_s u_s] =
Z_t(P). Nowhere do the particles have to be independent of each other, so Z(R) and Z(U), and with them lam = Z(R) / (Z(R) + Z(U)), remain
valid estimates (lam consistent, as before). The smoother uses the stored particles, their filter weights and the density of T only, which are
the same objects in every scheme.

- Stratified ancestors: u_i = (i + V_i) / M with independent V_i. The expected number of points in an interval of length W_j is M W_j: (A).
  Moves as before: (B).
- Stratified redraws: K = floor(M h + V), so E K = M h = 20.48 (20 or 21). The K redrawn particles are a random subset drawn independently of
  the ancestors, so P(i redrawn) = E K / M = h for every i. In random order they get lo + (hi - lo) (k + V_k) / K, k = 0 .. K - 1: given that
  i is chosen its k is uniform on 0 .. K - 1, so its position is uniform on the box. The others take the truncated Gaussian step: (B). Both
  random choices matter: systematic resampling leaves the particles in the order of their old positions' indices, so taking the first K
  particles, or handing out the strata in the particles' order, would tie the redraws to the old positions.
- What stratification can do: the chance that no redrawn particle falls into a given minute of the box is (1 - h / 29)^M = 49 % at 1,024
  independent draws, 44 % at 1,201, 70 % at 512, 6 % at 4,096, and 35 % for 1,024 with stratified redraws (strata of 1.4 min: 1 - 1/s + 1/(6
  s^3), s = 29 / K). The number of redraws does not change.

**Interval ends (`exact.py`).** Density f = p / w at the points (p the masses, w the trapezoid masses of U), linear between them. For the
target u in the cell [x_i, x_i + D] with mass C_i below it and r = u - C_i, the quantile is x_i + d with d = 2 r / (f_i + sqrt(f_i^2 + 2
(f_{i+1} - f_i) r / D)). v5.16's code, which interpolates the distribution function linearly, is unchanged; the two rules differ by up to
0.003 min. Mean and sd are v5.16's own numbers. For the particles the ends stay `dim_borrow.wquantile`'s.

**Data (`gen_v517.py`).** Fresh (SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2)), seeds 2700-2723. four: 384 of the 1,192 distinct input
combinations, four per batch; levels: a random permutation of 7, 14, 16, 24 min, then the same one again, 12 batches each; boundaries true,
all two batches late (14, 26, .., 86), every other one missed (told: 24, 48, 72). drift: 50 batches of 20 other combinations, theta_t = 11.5 +
8.5 sin(2 pi t / 20 + phi), one segment. Generators `default_rng([517, seed, k])`: k = 0, 1, 2 inputs, noise, order of four; 3, 4, 5 inputs,
noise, phase of drift. Historical, no role: v5.8's R4 (also late and missed), R20, P4, P20 at seeds 2800-2805 with splits 600-605, and mode 0
(one data set; the six seeds move the particles only).

**Commands.**

    bash tools/mac/job.sh start v517 -- bash figs/recall/logs/s17_v517_run.sh         # 78 runs on 6 workers (BRPC_V517_WORKERS), then the timing alone
    .venv/Scripts/python -m tools.recall_grid.summarize_v517                          # --dir figs/recall/s17/v5.17 --out <dir>
    BRPC_V517_SEEDS="9000 9001" BRPC_V517_OUT=<dir> bash figs/recall/logs/s17_v517_run.sh          # development, each seed once in every part
    .venv/Scripts/python -m tools.recall_grid.summarize_v517 --dir <dir> --dev        # written, not printed
    .venv/Scripts/python -m tools.recall_grid.run_v517 manifest --out <dir> --seeds 9000          # then one run, or the timing:
    .venv/Scripts/python -m tools.recall_grid.run_v517 run four_s9000 --out <dir>     # drift_s9000, mode0_s9000, R4_ R20_ P4_ P20_s9000_k950
    .venv/Scripts/python -m tools.recall_grid.run_v517 timing --out <dir>
    .venv/Scripts/python -m tools.recall_grid.noise_v517 <dir>/four_s*.json <dir>/drift_s*.json [--sims 4000]     # noise of the readings, development seeds only
    .venv/Scripts/python -m tools.recall_grid.test_v517 [t_... ...]                   # checks, about 6 min; BRPC_V517_SMOKE=<dir>: t_smoke too

Output `figs/recall/s17/v5.17/`: `manifest.json`, one JSON per run, `timing.json`, `tables.md` (verdict first), `summary.json`; log
`figs/recall/logs/s17_v517_run.log`. Guards as v5.16's: the study runs only when `calib`, `tools/recall_explore`, `tools/recall_const`,
`tools/recall_grid`, the launcher and the specification equal HEAD (at the launch and at every run); finished JSONs are skipped; every run
compares its code, data and design with the folder's manifest (the key covers all of `calib`); the specification's sha256 stands beside the
key and the summary refuses another text. Development runs need seeds and an output folder, refuse the study seeds of v5.8 and v5.13-v5.17 and
the studies' split ids, and never write into the study's folder; seeds 1090-1092 and splits 500-529 are refused always.

**Definitions of the readings** (`summarize_v517.py`; flat and veto separately, tolerance 1e-9, point values decide). RMSE of a repetition on
a stream = root of the mean squared error of the posterior mean over the scored batches. Every repetition is scored, then averaged, then the
stream seeds.

1. grid1201 - grid4801 over every batch of the four fresh settings pooled: RMS of the posterior means' differences; 99th percentile of the
   absolute differences of the interval ends (lower and upper pooled); share of equal vetoes among the fired queries with n <= 6 (later
   batches keep that decision). In the veto arm each grid keeps its own decisions.
2. Fresh, true boundaries: grid minus standard in RMSE (all batches), MAE at n <= 3 of first visits (without the stream's first segment) and
   of revisits, and coverage (all batches; every level lies in 5-25 min).
3. Per family (four late, four missed, drift): R = mean RMSE of the grid / mean RMSE of the standard. T = mean of the three R; its interval:
   2,000 resamples of the 24 seeds, the same ones for both arms and all families, percentiles. Each family: the grid's mean RMSE against the
   lowest mean RMSE of the six particle arms.
4. Time of the grid / time of the efficient 1,024 filter (below).

**Choices the specification leaves open** (defaults taken; the first seven can move a reading).
1. Reading 2, "every true-boundary setting": the historical results have no role by the specification, so the only setting asked is the fresh
   one. R4, R20, P4 and P20 are printed beside it with the same measures.
2. Reading 4 asks one number, the time over all four fresh settings together. In the drifting stream alone the grid is slower (1.08 times):
   nothing is stored or borrowed there, and 1,201 points cost more than 1,024 particles. It evaluates the emulator at the very points of the
   min-SSE search; a filter that shares those evaluations is faster there too (0.61). The reading uses the version without sharing.
3. Scored batches of the late and missed families: from the first true change on, v5.16's rule (before it all conditions are the same). Drift:
   all 50.
4. "Mean RMSE ratio": ratio of the means over the seeds in each family, then the plain mean of the three, not the mean of ratios per seed.
5. "Best particle arm": the lowest of six noisy means (the six arms of the specification; `existing` is a reference and does not count).
6. Reading 1: the four fresh settings pooled over batches; the borrowing filters where the rule fires are printed too.
7. "Repeated twice": one permutation, played twice, so every boundary is a real change; an independent second permutation could put the same
   level twice in a row.
8. The stratified ancestors act at every resampling step, not at the start and not at the draw from the borrowed prior: at n = 1 all arms with
   1,024 particles have the same flat particles.
9. The arms, and the three boundary conditions of a stream, share generators, so they are paired; repetitions do not.
10. `existing` gets four repetitions with the standard arm's stream numbers.
11. "Closes the gap" has no number in the specification. Printed: the share (1 - T_a) / (1 - T) of the grid's gain that arm a reaches; no
    verdict hangs on it.
12. Mode 0 is run for all six historical seeds, marked as one data set.

**Timing (`timing.py`).** Not measured while workers compete: the launcher starts it as one process after the last worker has ended, and it
refuses to start while a run of the study is going on or while one is missing. One thread (checked by the summary; load of the machine and
processor seconds are recorded). A pass takes a fresh stream from its first to its last batch and starts from nothing: per batch the mean
curve, min SSE, distances and selection, the likelihood evaluations of the implementation, both filters, the evidence, mean and interval; per
closed segment the forward filter and the smoother. First four seeds, all four fresh settings, three passes each in alternating order, median
per stream, sum. Reading 4 compares
- `grid`: one evaluation of 1,201 points per batch, used by the filters, the replays and the smoother;
- `pf1024`: the fastest valid form of the standard filter: flat in one pass, the borrowing filter replayed at n = 1 .. 6 from the generator of
  the segment's first batch (common random numbers with flat), then both go on. A new evaluation of 1,024 particles at every step (87 steps
  against 132 as scored for three segments of 12 batches, two of them closed). Beside them, without a role: the grid with shared evaluations,
  the filter as scored, `existing`; latency per batch and per closing, peak memory, bytes kept per batch.

**Could a reading fail through noise alone?** (`noise_v517.py`; run before the design was final on development seeds 9200-9247, all six
particle arms on the first 24 of them, fresh parts.) The tool may not tell how the grid compares with the particles in accuracy: it centres
every difference and rescales every ratio before it uses them, and a test makes sure its report does not change by a word when the grid's
errors are made smaller. A simulated study = 24 of these seeds drawn with replacement with all their scores, and for every seed and particle
arm four repetitions drawn anew from its own (the particles' noise so counts twice: the chances are on the safe side). 10,000 simulated
studies:

    reading  quantity                                  standard error in a study     limit    chance of failing through noise alone
    1        RMS of the means' differences             value 0.000006 min            0.005    none
             interval ends, 99th percentile            value 0.0005 (four) - 0.0015  0.01     none
             equal vetoes                              0 of 3,561 differ             99.5 %   about 0.1 % that even one differs (*)
    2        RMSE, first, rev, coverage                0.0007-0.0011                 0.01     < 0.1 % for all eight, also if the grid is truly 0.005 worse
    3        mean ratio T                              1.1-1.4 % of it               0.95     true ratio 0.90: 0 %; 0.92: 1 %; 0.93: 6 %; 0.94: 23 %; 0.95: 52 %
             upper end of its interval                                               1        at most 2 % (true ratio 0.95)
             best of six particle arms                 0.5-6 % of the ratios         1.02     0.1-0.3 % if the grid is exactly the limit of many particles (**)
    4        time ratio                                0.675-0.680 over the repeats  1        none

(*) The two grids' log evidence ratios differ by 1e-4 at most, 1e-5 as a rule; 4 % of the evidence lies within half a nat of the cut. One
differing veto would matter: a single batch 0.45 min apart already breaks the 0.005 over 8,112 batches. (**) The weak spot of the
specification. The reference is a minimum over six noisy means, and the noisy ones have standard errors of 2 % (1,024) to 6 % (512), so a
lucky one can undercut the rest. What protects the reading is that noisy filters are also less accurate: with every arm at its own level on
the development seeds (particles against particles; the levels are not printed) and the grid at that of 4,096 particles the reading fails in
0.1 % (flat) and 0.3 % (veto) of the studies; if the grid were truly 1 % worse than 4,096 particles, in 12 and 15 %, although the limit is 2
%. If all six arms and the grid were equally accurate, a case the development seeds do not support, it would fail in 92 %. No limit was
changed. For scale: v5.16's published ratios on the historical counterparts of the three families average 0.90 (flat) and 0.89 (veto).

**Checks** (`test_v517`, 250 with a smoke). Schemes: offspring counts (A), for every single one of 64 particles the redraw probability and the
uniform position of its redraws, K and the strata, random order, the whole law of a step from points at and near both edges, resampling and
moving together on a function only redraws reach; the scheme acts at every step of both filters. Evidence: the mean of 6,000 estimates from 64
particles over four batches with an unmarked change = the exact value, flat and borrowing, for every scheme (within 1-2 %); lam against the
grid's ratio on a development stream. Every scheme converges to the grid's posterior means also right after an unmarked change (a development
redraw of R4: one run's distance there falls from 4.2 / 3.6 / 1.6 min with 256 particles to 0.15 / 0.12 / 0.01 with 8,192; systematic,
ancestors, redraws). History filter and smoother = `ThetaPF.close_segment` bit for bit. Standard arm = `core.Bank` bit for bit at n <= 6
(fresh and R20 streams), the same law afterwards, and so has the version for the timing. Interval ends: a triangular density, 40 rough
densities with empty cells against a cell-by-cell integral, one-point laws at the edges, and consultation 33's case (9.99944 against 10.00209
by v5.16's rule, 9.99744 with 24,001 points). Grid arm = v5.16's moving grid on development redraws and on its saved study run R4_s1080_k400
with true, late and missed boundaries (selections equal, means within 1e-14 min, evidence 1e-14); the first repetition of the standard arm =
that run's saved particle filter at n <= 6. Streams: inputs, noise, order and phase recomputed from their generators. Boundaries and labels by
hand; the late and the missed code path told the true boundaries gives the true condition in every number of every arm; before the first true
change all conditions agree; a missed change starts no query; memory of merged segments. Only x and y of a batch are ever read; other truths
change no number. The readings: each of the 24 conditions at its limit, inside and beyond the tolerance and at nan; the summary = loops over
the raw records on made-up runs and on a smoke; historical rows and `existing` cannot move a reading; tampered records, manifests, seeds,
splits, another specification, uncommitted code, the launcher with a stand-in python (the timing runs last and alone). The noise tool gives
known chances back and its report does not change by a word when the grid's errors are made smaller. Each of 138 faults injected on purpose
made a check fail.

**Smoke and time.** The launcher on seeds 9000 and 9001 with two workers (14 runs and the timing): every record passed the summary's checks,
its measures and readings = loops over the raw records; its accuracy tables were not opened. Seconds per run: R4 840, P4 282, four 248, R20
159, P20 139, mode0 108, drift 83; the 78 runs of the study: 4.75 hours of processor time. v5.16's runs took 1.3 times as long on six workers
as on two, so about 60-70 min on six workers, then 4-5 min for the timing alone. 0.8-1.3 GB of memory per worker (the six R4 runs come first),
about 80 MB of output. Timing on the smoke's two seeds (seconds, not accuracy): grid 0.68 of pf1024 over the four settings (0.53 true, 0.53
late, 0.58 missed, 1.08 drift), 0.43 with shared evaluations (0.61 in drift); the filter as scored 1.15. Closing a segment: 8 ms against 75
ms; one batch: 6.7 against 7.1 ms (median). Transition matrix of the grid: 12 ms, once, 11.5 MB. `existing` needs 2.8 times pf1024's time on
the four-row streams and 11 times on 50 uninterrupted batches.

### v5.18 FactoryDES-1, stage 1: tools/factory_des (2026-12-22)

Specification `docs/notes/v518_spec.md` (binding, committed before this code); background: consultations 26, 36 and 37. An independent factory
testbed, exploratory: calib/ stays frozen, nothing of calib/ or tools/recall_* is imported or changed, and no result says anything about the
PlantSim plant. This is stage 1 only: the coarse and the fine simulator, their checks, the emulator of the coarse one and the blind numerical
gate. Stage 2 (panels, calibration study) is not written; it will be only if the gate passes. When this was written no study seed had been run.

**Commands** (repository root)

    bash tools/mac/job.sh start v518 -- bash figs/recall/logs/s18_v518_gate.sh     the study: seeds 3500-3502, six workers, figs/recall/s18/gate
    python -m tools.factory_des.run_v518 precheck                                  the constants of the code are those of the specification
    python -m tools.factory_des.test_v518 [t_hand ...]                             the checks
    python -m tools.factory_des.faults_v518 [number ...]                           faults the checks have to catch
    BRPC_V518_SEEDS="9100 9101 9102" BRPC_V518_OUT=/some/folder BRPC_V518_WORKERS=2 bash figs/recall/logs/s18_v518_gate.sh     development

The study starts only from committed code (tools/factory_des, the specification and the launcher equal to HEAD, checked at the launch and at every
job; files called .DS_Store, and only they, do not count). The launcher sits in the gitignored figs/: `git add -f
figs/recall/logs/s18_v518_gate.sh`. Read `gate.md` first; `gate.json` has every number.

**Files.** `factory.py` event loop, ledger, conservation laws, random numbers, service times; `designs.py` hypercube and gate designs;
`emulator.py`; `gate.py` the gate as functions of arrays, and its report; `run_v518.py` jobs, manifest, guards; `reference.py` a second simulator and
the recursions of a finished log, for the checks only; `test_v518.py`; `faults_v518.py`.

**The event loop.** One loop for both simulators; they differ only in the three service times it is given for every potential customer. An event is an
arrival, the end of a service or a delivery. At one instant, in this order: (1) holding cost up to now with the stock before now; (2) deliveries due
now; (3) services ending now, a finished inspection is the shipment; (4) dispatch: finished cleanings to free inspectors (first finished first, ties
by cleaner number), then the assembler's finished bicycle to a free cleaner, then the first waiting customer with a kit to the free assembler, always
the lowest free machine; one pass in this order suffices, because a move only makes room upstream of itself; (5) arrivals now, by id: lost if six are
waiting, else accepted, dispatch after each. A kit is taken at the start of assembly; right after it Q kits are ordered if on hand + outstanding <= R.
Events at 14,400 min or later do not happen. Y is the specification's ledger; every installed machine is paid for all 240 hours.

**Why cleaning takes D + 30 K.** The specification gives a process (a cleaner fails after exponential productive time, mean 480 min) and calls K | D ~
Poisson(D / 480) equivalent. It is. In a cleaner's own productive clock, which runs only while it cleans, the failures are a Poisson process of rate
1/480: the exponential law has no memory, so it does not matter that the clock goes on from one bicycle to the next. Dispatch looks only at the past,
so whichever cleaner gets a bicycle, and whenever, its next D productive minutes hold Poisson(D / 480) failures independent of everything before
(strong Markov property); the productive intervals of different bicycles do not overlap, so the K are independent given the D. Each failure adds 30
min, none happens during a repair, blocked or idle. A failure at the instant of completion has probability 0 and is not counted. Both halves are
checked (t_failures): the explicit process gives the same trace path by path, and its K have that law and are independent.

**Random numbers.** default_rng([seed, design, replication, tag]), tags 1-5 as specified. Customer n uses the n-th draw of every stream, also when
customers before him are lost. A coarse and a fine run of the same (seed, design, replication) get the same arrivals.

    training runs    [3500, i, 0-3, 1]        coarse only, i = row of the hypercube
    hypercube        [3500, 0, 0, 0]
    gate runs        [3502, i, 0-29, 1-5]     coarse: tag 1 only
    gate design i    [3502, i, 0, 0]
    split            [3501, 0, 0, 0]          network weights and batch order: torch seed 3501

**The gate.** C, F: transformed standardised responses, 100 designs x 30 replications; f: emulator; variances with divisor n - 1, which makes every
part an unbiased estimate. As specified: structural part (F_i - C_i)^2 - s^2_(F-C),i / 30, emulator error (C_i - f_i)^2 - s^2_C,i / 30, operating
variance s^2_F,i, averaged over the designs of a set. Eleven inequalities: item 1 four (two simulators, two steps), items 2 and 3 two each (all
levels, 15-30 min), item 4 one per level at 15, 20 and 25 min, of which two have to hold. No tolerance; a number that is not finite stops the job.

**Noise beside the limits, without a role** (decision 4 of the specification). For each of the eleven, gate.md and gate.json (`margins`) show value -
limit, its standard error and their ratio. The error is a jackknife WITHIN LEVELS, because theta is fixed by design (cycled, not drawn):

    se^2 = sum over the levels L of the row's own set of (n_L - 1) / n_L x sum over the n_L designs i of L of (d_(i) - m_L)^2

with d_(i) = value - limit computed again without design i and m_L = the mean of d_(i) over the designs of L. Own set: item 1 the two levels
compared, items 2 and 3 the levels averaged over, item 4 the level (the ordinary jackknife). The emulator is taken as given. `margins()` calls
`decide()`, never the other way round. On 400 artificial gates the reported error is 0.91 to 1.03 times the true spread of value - limit, with levels
alike and with a steep trend over the levels. A plain jackknife around the mean of the whole set, the first version, counts differences between
levels as noise: with that trend 2 to 5 times too much for items 2 and 3.

**Order, freezing, blinding.** train (40 jobs), emulator (1), coarse (10), noise (1), fine (10), gate (1); a part starts only when all jobs of the
part before have ended, and a job checks that by itself too. The emulator is hashed before any gate run exists. sigma^2 of stage 2 = mean (C_ir -
f_i)^2 over the 3,000 coarse gate runs is computed and hashed before any fine run exists: the specification lists it under stage 2 but wants it
frozen before any fine result is seen. Later jobs carry these digests; the gate stops if they are not one, recomputes sigma^2, every conservation law
and every revenue from the recorded counts, and only then decides. Neither the log nor a job's text holds a result. manifest.json holds seeds,
constants, digests of code and specification and the versions of Python, numpy and torch; an edit or an update during the study stops the jobs that
have not started, and a launch into a folder made with others is refused, naming what differs. DEVELOPMENT RUNS CANNOT UNBLIND THE GATE: they run the
real event loop with its conservation checks, then replace every number by one of an artificial factory before anything is written.

**Choices the specification leaves open** (defaults taken; all accepted in the decisions at its end, 1, 2, 4 and 5 by name)
1. Item 1, "one pooled within-level SD": pooled over the TWO LEVELS COMPARED, each with its degrees of freedom (decision 1). This choice decides the
   item, see below.
2. Variances have divisor n - 1; the within-level SD of item 1 is taken over all single responses of a level, designs and replications together.
3. < > averages designs, not levels: 17 designs at 5-20 min, 16 at 25 and 30 (100 designs over six levels).
4. Inequalities as they stand, no tolerance; D^2 > 0 strictly.
5. c, mean and SD of the transform: from the 7,200 single training responses of the 1,800 training designs. Inputs of the network (the
   specification does not mention a scaling): standardised with the population mean and SD of these designs.
6. Hypercube: every value of an input floor(2000 / L) or ceil(2000 / L) times, columns shuffled independently; a hypercube with a repeated row is
   thrown away as a whole and drawn again. All of it, theta included, from [3500, 0, 0, 0].
7. Split: the first 1,800 of a permutation from [3501, 0, 0, 0].
8. Gate design i alone from [3502, i, 0, 0], theta = level i mod 6; drawn again only if it is a training combination. Two gate designs may coincide.
9. K by inversion from one uniform per potential customer. Lognormal = mean x exp(s z - s^2 / 2), s^2 = log 1.09, z a standard normal draw. Gaps =
   theta x standard exponential draws.
10. An arrival, a shipment, a delivery and an order at exactly 14,400 min do not happen. Potential customers are those who come before the end.
11. Services that end at the same instant are finished one after the other before anything moves; their order changes nothing but the log.
12. The kit buffer's capacity R + Q needs no rule: on hand + outstanding never exceeds it. The order rule amounts to one order at every Q-th issue.
13. Network: PyTorch's default initial weights, single precision, a new batch order every epoch, the last batch of 8 kept, weight decay on
    weights and biases, validation error on the 200 designs' means after every epoch, "patience 30" = stop after 30 epochs without a new minimum. The
    stored network is evaluated with numpy in double precision.
14. Utilisation = machine-minutes in service, repairs included (coarse: the downtime allowance), over all installed machine-minutes of the stage;
    blocked time is listed separately.

**Weak points of the specification** (all four settled by its decisions 1 to 4)
- Item 1 hangs on choice 1. Arithmetic on nominal loads (no simulator, no random number: 200 dollars x min(14,400 / theta, 14,400 / p) - 4,800 (1 +
  M1 + M2) with p = W max(1/2, 17 / (16 M1), 1 / M2), all 54 configurations, orders and holding left out, demand noise added) gives falls of 47,373
  and 28,800 dollars. Against the SD of the two levels compared, 7,929 and 7,526, that is far more than enough; pooled over all six levels the SD
  is 51,626, because designs differ most at 5 and 10 min, and on these nominal numbers the item fails. The simulators may differ from them.
- "Completion wins a tie with a failure" has no role in the form D + 30 K; only the reference simulator has it.
- sigma^2 is listed under stage 2 but has to be frozen before the fine runs: moved into stage 1 (above).
- Items 2-4 compare estimates with limits and leave no margin for the estimates' own noise; near a limit the outcome is chance. It counts as it
  falls; the noise is shown beside it.

**Checks** (`test_v518`, 207 with a smoke, 46 s; development seeds only). By hand, for both simulators: W = 10 with one customer at 0 (out at 25.625
min, and its ledger); blocking behind the cleaner and behind a slow inspector, where one shipment moves the whole line at one instant; ties and
overtaking; the lowest free machine; six places, and an arrival at the instant one becomes free; stock-out with up to three orders on the way, and
recovery; shipment, delivery and arrival at exactly 14,400 min; two failures inside one cleaning, a failure at the instant of completion, a failure
clock that runs on from one bicycle to the next. Event by event against `reference.py`, which was written from the specification's sentences with
another construction (machines as objects, no event queue, one move at a time, failures and repairs as events, integer time): 120 runs of 60 random
designs, 300 designs far outside the box, 400 with whole minutes everywhere, where 64 % of the events share their instant with another one. Logs and
counts are equal bit for bit in doubles; in exact time, with every failure explicit, the counts are equal and the times agree to 1e-9 min. A third
view, recursions without a clock whose only solution is the work-conserving run, holds on all of them. Failures: 40 factories with explicit clocks
give the trace of D + 30 K; K given D is Poisson(D / 480), and so is the K the simulator draws. Laws, tags and pairing of all streams; the same run
in other processes. Without variability, failures and allowance: identical traces on 60 designs, while each mechanism alone changes all 60. Closed
forms: customers who never meet; a saturated coarse line, one bicycle per W max(1/2, 17 / (16 M1), 1 / M2); a line short of kits, 480 + 49 x 5 min
per 100 issues; a fine line with one cleaner and one inspector, E max of the two times without and with failures; M/M/1/7 losses. Accounting: 160
runs told again from their events alone, every law at every instant, the stock integral as a sum over kits. Emulator: transform and scales by loops,
three epochs written out separately, stopping rule, the same bytes from another process. Gate, on artificial numbers only: eleven inequalities and
verdicts = loops written from the specification; every part unbiased over 400 artificial gates; limits met exactly and just missed; not finite; each
item failing alone; equal simulators fail. Noise beside the limits: = every design of a row's own set left out by loops; the closed form where the
difference is a mean; the spread from gate to gate over 150 artificial gates, with and without a trend over the levels; no error, no ratio; and
whatever it says, "far below" or "far above", conditions, items and verdict stay those of `decide()`, passed or failed. Runner: order of the parts,
tampered records, digests, seeds, folders, uncommitted code (.DS_Store left out, names like it not, a module renamed to it neither), another numpy,
Python or torch, and that no number the factory gives in a development run reaches a file or the screen. Each of 144 faults injected on purpose was
caught (`faults_v518`, 256 s), 142 by a check that says so and two because the code itself stops. Found on the way and closed. In the code: a nan
emulator error counted as 0 in the gate's limits, and a record with a missing replication ended in a traceback. In the checks: a rise in revenue
under item 1 was not tried, nor a record with another design; M1 and M2 were only tried at equal values; the blinding check leaned on the
conservation laws; "no role" was only tried on a gate that failed anyway, and nothing asked whether reading the versions imports torch. The
independent review of this stage wrote a simulator of its own; it reports bit for bit the same results on 5,700 runs (its code is not part of this
package, and it was not rerun here).

**Smoke and time.** The launcher on seeds 9100, 9101, 9102 with two workers: exit code 0, 22 s, 40 s of processor time, 3.6 MB; its artificial gate =
loops over the raw records. Seconds of work: train 18, emulator 3, coarse 6, fine 6, the rest below 1. Six workers: about 15 s, at most half a minute
if the network needs all 400 epochs. `job.sh` itself was not tried. A run costs 2 to 3 ms, so the plain Python loop is the only implementation.

### v5.19 a better PlantSim emulator, stage 1: tools/recall_emulator (2026-12-22)

Specification `docs/notes/v519_spec.md` (binding, committed before this code); background: consultation 39 and `tools/diag_emulator_bias.py`.
Exploratory: calib/, `nn_std.bundle.joblib`, `factory_aggregated.npz`, v5.12 and the other tools/ stay as they are. This is stage 1 only: an emulator
of PlantSim chosen from simulator rows, its variance, and the file that holds both. No physical row is read. Stage 2 (the filter study) is not
written; it will import `frozen.py`. When this was written no study seed had been run and no candidate had been scored on a response of the simulator:
every run so far used artificial responses.

**Commands** (repository root; python = `conda run -n BRPC python`, on the Mac `.venv/Scripts/python`; by hand with OMP_NUM_THREADS=1, as the launcher
sets it)

    bash tools/mac/job.sh start v519 -- bash figs/recall/logs/s19_v519_select.sh     the study: seeds 3600-3604, six workers, figs/recall/s19/select
    BRPC_V519_SEEDS="9200 9201" BRPC_V519_OUT=/some/folder BRPC_V519_WORKERS=2 bash figs/recall/logs/s19_v519_select.sh     development
                                                                                     (BRPC_V519_BUDGET=full: with the study's budget)
    python -m tools.recall_emulator.test_v519 [t_folds ...]                          the checks (BRPC_V519_SMOKE=/some/folder: that development run too)
    python -m tools.recall_emulator.faults_v519 [number ...]                         faults the checks have to catch
    python -m tools.recall_emulator.noise_v519 run --out FOLDER --worlds 9300 9319 [--every 2 --from 0]     what noise does to the outer check, made-up
                                                                                     factories; one world_<w>.json each, existing ones are skipped
    python -m tools.recall_emulator.noise_v519 table --out FOLDER                    their summary; compare --worlds 9290 9291: its networks against ours

What the launcher calls, `python -m tools.recall_emulator.run_v519`:

    precheck                                                                         the constants of the code are those of the specification
    manifest --out FOLDER (--study | --seeds S .. [--budget small | full])           FOLDER/manifest.json, or the check that the one there is the same
    jobs cv | choice | final | report --out FOLDER                                   the names of a part's jobs
    run JOB --out FOLDER [--study]                                                   FOLDER/JOB.json; a cv job also JOB.npz (its predictions and errors),
                                                                                     final emulator.npz, report select.md and select.json

The study starts only from committed files (tools/recall_emulator, the specification, `factory_aggregated.npz` and the launcher equal to HEAD, checked
at the launch and at every job; files called .DS_Store do not count). The launcher sits in the gitignored figs/: `git add -f
figs/recall/logs/s19_v519_select.sh`. Read `select.md` first, its first sentence is the verdict; `select.json` has the numbers.

**Files.** `data.py` rows, box, response scale, folds, artificial responses; `learners.py` the four candidates and their curves; `choice.py` the
measure, the choice, the outer check; `variance.py` the variance and its audit; `frozen.py` the frozen emulator, the interface of stage 2; `report.py`
select.md; `run_v519.py` jobs, manifest, guards; `test_v519.py`; `faults_v519.py`; `noise_v519.py` the simulation below, without a role in the study.

**Rows and scale.** The 1,600 training rows of the frozen network's split (train_test_split 0.2, random state 0): inputs W, R, M1, M2, Q, theta in
whole minutes 1-30, y = net revenue in dollars. In the physical box (W 10-15, R 50-100, M1 and M2 1-3, Q 50-100, ends included, written down in the
code): 133 rows. Response scale, fitted again to the rows of every fit:

    z = sign(y) log(1 + |y| / c),   c = median |y| of the non-zero y        u = (z - mean z) / sd z   (population sd)

Errors of ALL candidates are measured on one common scale: in a choice that of the training set it is made from, in the outer check and the final
choice that of the 1,600 rows, which is the frozen network's. A prediction goes from the scale of its fit through dollars to the common one.

**The candidates.** Nine features: W, R, M1, M2, Q, theta, 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta); each minus its mean, divided by its
population sd over the rows of the fit.
1. The recipe of the frozen network, refitted: network 6-128-64-32-1 on the first six features.
2. The mean of five networks 9-128-64-32-1 on the nine features, trained by the same recipe with other seeds.
3. A Gaussian process on the nine: k(x, x') = C (1 + r + r^2 / 3) exp(-r) + s^2 [x = x'], r^2 = 5 sum_j (x_j - x'_j)^2 / l_j^2.
4. (1 - g) x (candidate 2) + g x (candidate 3), g = 3 v^2 - 2 v^3, v = clip((theta - 10) / 10, 0, 1), theta = the value at which the curve is
   evaluated.

THE RECIPE is that of `calib/run_plantSim_v3_std.py` (`init_pipeline`, `NNModelTorchStd.fit`), whose shapes the frozen file has: ReLU, PyTorch's
default initial weights, AdamW with learning rate 1e-3 and weight decay 1e-6, squared error, batches of 128 in a new order every epoch; 10 % of the
training rows of the fit, drawn at random, only decide when to stop: after 30 epochs in a row without a validation error lower by more than 1e-6, at
most 200 epochs; the weights of the best epoch. The outer and inner folds never enter this decision. With the same seeds the function here gives the
weights of `NNModelTorchStd.fit` bit for bit. NOT RECORDED for the frozen file: PyTorch's seed (the script sets none before it trains, so neither the
initial weights nor the batches can be reproduced; the 10 % come from seed 0), the device (the file holds CUDA tensors), the library versions, the
epoch that was kept, and whether the 200 epochs of the script were used. Defaults: one seed per network for PyTorch and for the 10 %, CPU, one thread,
deterministic kernels, 200.

THE PROCESS has the start (C 1, lengths 3, s^2 1e-3) and the bounds (1e-5 to 1e5) of the diagnostic and one L-BFGS-B run on the log marginal
likelihood in the logs of the parameters; mean 0 on the fit's scale; 1e-10 added to the diagonal. BOUNDS: a value that ends at one stays there and is
reported; no restart, no second fit. s^2 at its lower bound is a numerical nugget (0.3 % of the response's sd), no estimate. A bound of 1e-7 instead
was tried on artificial responses without noise: the matrix is then singular to double precision (reciprocal condition number 2e-16 against 2e-11),
and the predictions move by .001 sd at 15-30 min but by .1 to .3 sd over all theta, there for the better. So the nugget is not free where the response
bends sharply; it stays because the diagnostic had it and the smaller one cannot be computed reliably. Only the mean of the process is used.

**The measure.** f_-i = a fit that has not seen row i, u on the common scale, w = 4 in the box, else 1:

    d_L = argmin over t in {1, 1.02, .., 30} of  sum over the rows with theta_i = L of  w_i [u_i - f_-i(x_i, t)]^2,  minus L          L = 1 .. 30
    upper = RMS of d_L over L = 15 .. 29        lower = RMS of d_L over L = 1 .. 14
    response RMSE at theta 1-7, 8-14, 15-30 and in the box: every row counts once, f_-i at the row's own theta

Safeguards of a candidate: lower and the four RMSE at most 1.05 times candidate 1's. Choice: of the candidates that keep all five the one with the
smallest upper, ties by candidate order. Candidate 1 always keeps them, so it is chosen when no other does.

**The choosing procedure and the outer check.** The PROCEDURE on a training set: a four-fold cross-validation, repeated five times with other folds,
initial weights, batches and stopping rows; squares pooled over the five; one choice. Every seed 3600-3604 cuts the 1,600 rows into its own five outer
folds. In each of the 25 the procedure is applied to the 1,280 rows outside; the candidate it chooses and candidate 1 are refitted to these 1,280 and
predict the 320 left out. OUTER CHECK, pooled over the 25: upper of what was chosen at most 0.8 times candidate 1's, and the five safeguards. THE
CHOICE is the same procedure on all 1,600 rows, so the check judges what makes the choice. PASS = the outer check holds and the choice is not
candidate 1. Folds: rows with the same inputs go together; one row after the other goes to the fold with the fewest rows of its theta level on its
side of the box, then of its level, then of its side, then of all, ties by chance. All numbers per level and side differ by at most one between folds.

**The frozen file.** After a pass the chosen candidate is fitted once to the 1,600 rows (its parts only) and written with its variance and the old
emulator's transform constants to `emulator.npz`; its sha256 is in `final.json` and in the first line of `select.md`. Stage 2 uses it like this:

    from tools.recall_emulator.frozen import Frozen
    em = Frozen.load("figs/recall/s19/select/emulator.npz", sha256="...")      refuses another file
    mean, var = em.mean_var(x_s, theta_s)                                      [M, N] each: standardised inputs [N, 5], theta grid [M] or [M, 1]

x_s, theta_s and the standardised response are those of `PlantSimEmulator` (the constants and the single precision included, checked bit for bit), and
`em.y_sim(x_s, theta_s)` has the orientation of the old y_sim, so both arms score the same numbers. var is the total predictive variance v_i(t), floor
applied; the likelihood is -1/2 sum_i [log v_i(t) + (y_s,i - mean_i(t))^2 / v_i(t)], nothing added. theta outside 1-30 min is refused. It needs numpy
and scipy only. 20 inputs on 1,201 values of theta take 0.26 s with the process, 0.13 s without; fingerprints and grids do not change, so they can be
kept.

**Variance.** e_i^2 = mean over the five cross-validations on all rows of the squared residual of row i under the chosen candidate. Regression with
log link by the normal likelihood:

    log v(x, t) = b_0 + sum_j b_j z_j(x, t)      b minimises  sum_i (log v_i + e_i^2 / v_i) / 2  +  (1 / 2) sum_(j >= 1) b_j^2

z: nine cubic B-splines of theta (inner knots 5, 10, 15, 20, 25), log(1 + W / (M1 theta)), log(1 + W / (M2 theta)), M1, M2, each standardised. Floor:
the regression without each of four folds predicts the sds of the rows left out; the tenth percentile of these 1,600 is the smallest sd used. The
audit (no limit, no role), with cross-fitted means and sds: by load (the larger of the two ratios, seven classes), by theta band and in the box the
RMS residual, the predicted sd, the mean of r^2 / v and the coverage of the central 50, 80 and 95 % intervals. The same table for the 400 held-out
rows is descriptive.

**Random numbers.** A training set is (seed, k): the rows outside outer fold k = 0-4 of this seed; all rows are (3600, 5).

    outer folds of a seed              default_rng([5192, seed, 0])
    four folds, repeat r = 0 .. 4      default_rng([5192, seed, 1 + k, r])
    a network                          SeedSequence([5191, seed, k, r, j, m]) -> one number for PyTorch and for the 10 %;  j = the fold left out, m = 0
                                       candidate 1, m = 1-5 candidate 2;  refits and the final fit: r = 0, j = 4
    artificial responses               default_rng([seed, 5190])      development only

The process draws nothing. The same job gives the same bytes in another process.

**Order, freezing, blinding.** cv (26 jobs: 25 outer folds and all rows), choice, final, report, one job each; a part starts only when all jobs of the
part before have ended, and a job checks that by itself too. The report reads the 400 held-out rows, and only if `final.json` names a frozen file that
is there; after a failure nothing is fitted, frozen or read. Neither the log nor a job's text holds a result. manifest.json holds seeds, constants,
digests of code, data and specification and the versions of Python, numpy, scipy, scikit-learn and PyTorch; an edit or an update during the study
stops the jobs that have not started, and a launch into a folder made with others is refused, naming what differs. A job checks that the arrays it
reads are those their job wrote and that their rows and folds are the seeds'. NO PHYSICAL ROW: no module opens such a file, and a process of the
runner cannot open a file whose name contains "physical" or "panels". DEVELOPMENT RUNS SHOW NO SCORE: they use the real inputs and folds but
artificial responses; those of the simulator are not even read.

**Can the outer check pass or fail through noise alone?** Simulated with `noise_v519.py` in 20 made-up worlds (9300-9319, ten minutes each on one
core); no simulator response, no role in the study. A world is a new design of 1,600 rows like the real one, with responses of `data.artificial`;
folds, measure, choice and outer check are the study's own functions (theta grid 1/20 min, for speed), the networks those of the recipe. The
candidates have a KNOWN quality: candidate 1 is the refitted recipe, the others are more refits of it whose errors against the noise-free truth are
multiplied by a factor. "Everywhere": three refits, at every theta. "Above 14 min": the same three, only there, so they are merely equal to the
network where only the safeguards look. "Ensemble": one candidate, the mean of three refits, with the factor above 14 min. Shares of the worlds, for
the study and for two cheaper readings of the seeds (choice 1 below):

| the others | factor | upper / network's: median (10-90 %) | gain holds | a safeguard fails | PASS | PASS, one cross-validation per choice | PASS, one set of outer folds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| everywhere | 1 | 1.02 (0.88-1.26) | 0 % | 50 % | 0 % | 10 % | 15 % |
| everywhere | 0.9 | 0.90 (0.76-1.26) | 20 % | 15 % | 20 % | 15 % | 30 % |
| everywhere | 0.8 | 0.81 (0.57-1.02) | 50 % | 0 % | 50 % | 25 % | 60 % |
| everywhere | 0.7 | 0.71 (0.52-0.92) | 60 % | 0 % | 60 % | 50 % | 70 % |
| everywhere | 0.6 | 0.65 (0.45-0.81) | 85 % | 0 % | 85 % | 75 % | 100 % |
| everywhere | 0.5 | 0.56 (0.40-0.73) | 95 % | 0 % | 95 % | 90 % | 100 % |
| everywhere | 0.35 | 0.43 (0.35-0.62) | 100 % | 0 % | 100 % | 100 % | 100 % |
| above 14 min | 0.8 | 0.89 (0.73-1.07) | 30 % | 45 % | 20 % | 5 % | 30 % |
| above 14 min | 0.6 | 0.76 (0.63-0.98) | 55 % | 55 % | 15 % | 15 % | 30 % |
| above 14 min | 0.5 | 0.69 (0.56-0.92) | 80 % | 55 % | 35 % | 15 % | 35 % |
| above 14 min | 0.35 | 0.66 (0.50-0.90) | 85 % | 55 % | 30 % | 15 % | 40 % |
| ensemble | 1 | 0.76 (0.53-1.00) | 55 % | 0 % | 55 % | 20 % | 75 % |
| ensemble | 0.8 | 0.67 (0.46-0.83) | 85 % | 0 % | 85 % | 35 % | 95 % |
| ensemble | 0.6 | 0.56 (0.38-0.71) | 100 % | 0 % | 100 % | 45 % | 95 % |
| ensemble | 0.5 | 0.50 (0.36-0.68) | 100 % | 0 % | 100 % | 55 % | 95 % |
| ensemble | 0.35 | 0.46 (0.33-0.61) | 100 % | 0 % | 100 % | 60 % | 95 % |

- GOOD LUCK: candidates exactly as good as the network pass in 0 of 20 worlds (upper 95 % limit 14 %); with one cross-validation per choice in 2, with
  one set of outer folds in 3.
- BAD LUCK AT THE GAIN: with errors smaller by 20 to 40 % everywhere 65 % of the cases pass, with half the errors 95 %. Near the limit the check is a
  toss.
- BAD LUCK AT A SAFEGUARD: a candidate that is better above 14 min and merely equal below loses a safeguard in 52 % of the cases; with a third of the
  network's errors above 14 min it passes in only 30 % of the worlds. Without any choice an equal candidate is beyond 1.05 by chance in 10 to 45 % of
  the worlds, depending on the safeguard, and beyond at least one of the five in 60 %.
- AN AVERAGE HELPS ALREADY: the mean of three networks, without any other advantage, passes in 55 % and never loses a safeguard. That is a gain, not
  luck, but it needs neither the new features nor the process.
- THE DESIGN: with one cross-validation per choice the network is chosen over a clearly better ensemble in 39 instead of 8 % of the training sets, and
  better candidates pass in 43 instead of 64 % of the cases. One set of outer folds for all seeds lets more through, by luck (3 against 0 worlds) and
  with errors smaller by 20 to 40 % (77 against 65 %), at a quarter of the cost; 20 worlds do not establish either difference. Five sets stay, because
  each seed is then one complete nested cross-validation and the result does not hang on one division of the 133 rows in the box.

So a pass of the study is hardly luck; a failure can be, above all at a safeguard. No limit was changed after this. A share here has a standard error
of up to 11 points, all lines come from the same worlds, and how far the errors on the simulator's rows resemble these is not known (the network's
upper is 0.13 min here).

**Choices the specification leaves open** (defaults taken; none was made after a look at a score)
1. WHAT THE FIVE SEEDS REPEAT. Each seed is one complete nested cross-validation with its own outer folds, and every choice inside it is made as the
   final one is: from five pooled four-fold cross-validations. The specification only says "five outer, four inner folds ... seeds 3600-3604". Two
   cheaper readings were simulated beside it, see above: one four-fold cross-validation per choice, and one set of outer folds for all seeds.
2. Pooling: squares of d over seeds and levels, squared residuals over seeds and rows, then the root. The curves of the seeds are not averaged first:
   the frozen emulator is one fit, and an average would hide how much single fits scatter. Each seed alone is shown without a role.
3. PASS needs a choice other than candidate 1 on all rows. The specification does not cover a passed check followed by the choice of candidate 1:
   v5.19 would stop, because there is no new emulator to study.
4. No other candidate keeps the safeguards: candidate 1 is chosen; if that happens in every outer fold, the check fails with ratio 1.
5. After a failure: no final fit, no variance, the 400 rows stay unread.
6. Theta grid 1/50 min; the first of equal minima; d is kept in whole steps, so ties and limits met exactly are exact. No tolerance anywhere.
7. Response RMSE without the weight 4, which the specification gives to d_L only.
8. One common scale for all candidates: every choice is measured on the scale of its own training rows (consultation 40: the constant inside the
   logarithm changes the relative weight of errors, so with the scale of all rows the rows left out could change a choice), the outer check and the
   final choice on that of the 1,600 rows. The simulation of the outer check still uses the scale of all rows throughout. The mean of the five
   networks and the blend are taken on the standardised scale of the fit.
9. Whatever the recipe does not record (above); one seed per network for PyTorch and for the 10 % that stop the training.
10. The process: start, bounds and bound handling (above); the job stops if K a = y is solved worse than 1e-3 (rounding alone reaches 2e-5 at the
    worst corner of the bounds, 6e-4 for white noise); the largest residual, the smallest reciprocal condition number and the parameters that ended at
    a bound are in select.md.
11. The variance: cubic splines with these knots, loads as log(1 + W / (M theta)), M1 and M2 as numbers, ridge 1 on standardised columns; residuals
    averaged over the five cross-validations; its folds are those of the first one. The loads reach 26 while three quarters of the rows lie below 1.7:
    with a log link the plain ratios would let v grow exponentially along them.
12. The final fit is one fit with the first seed, not an average over seeds.
13. The frozen emulator refuses theta outside 1-30 min instead of extrapolating.

**Weak points of the specification**
- What the seeds repeat and how they are pooled is not said (choices 1 and 2), nor what a passed check with candidate 1 as the final choice means (3).
- THE SAFEGUARDS HAVE LITTLE ROOM FOR NOISE. A candidate that is merely as good as the network where only they look is often refused by chance (table
  above). Two of them rest on little: the RMSE in the box on 133 rows, whose large errors at short theta decide it, and d over 1-14 min on 14 levels.
- THE GAIN NEEDS MORE THAN 20 %: with a true ratio of 0.8 the check is a coin toss. It counts as it falls.
- Each d_L rests on the rows of one level: 48 to 62, at 1 and 30 min 26. In the box are 2 to 10 of them, none at 13 and 30 min; they count fourfold.
- d at 30 min can only be 0 or negative and d at 29 at most 1, because the curves end at 30; the specification leaves 30 out of the measure, 29 is in
  it.
- Candidates 3 and 4 are the same from 20 min on. Between them only 15-19 min and the safeguards decide.
- The candidates were made after a look at the 400 held-out and the physical rows (the diagnostic); cross-validation on the 1,600 does not undo that.
  The specification says so.
- The variance comes from fits on 1,200 rows, the frozen emulator from 1,600: it is a little too large, if anything.

**Checks** (`test_v519`; development seeds and artificial responses only; the 1,600 real responses are read in two places, to
compare the scale and the transforms with the old code). Rows, scale and box = the frozen network's code. Folds: on the real design and on one with
260 repeated input vectors, equal inputs together, numbers per level, side of the box and both even within the bound; over 400 draws every row is in
every fold equally often. Candidate 1: weights = `NNModelTorchStd.fit` bit for bit on 1,280, 300 and 150 rows, ended by the stopping rule and by the
last epoch. Candidate 3: hyperparameters, likelihood and predictions = scikit-learn's process as the diagnostic calls it, with noise and without; the
likelihood = a normal density whose covariance is built entry by entry, its gradient = finite differences. d_L, RMSE, safeguards, choice and outer
check = loops over the raw curves on made-up cases that end with each of the four candidates; equal minima, ties, limits met exactly and missed by one
step; every safeguard alone keeps a candidate out and fails the check; no candidate left gives candidate 1 and a failed check. LEAKAGE: other
responses AND inputs in the rows of an outer fold move no fit on the other rows, the refit included, not by a bit, nor the predictions and
errors a choice there is made from; other responses in one inner fold leave the fit without that fold as it is and move all others.
Variance: = scipy's optimiser, 300 random cases, floor and cross-fitting by loops, the audit by loops. Interface: file written, read back and compared
with the fit evaluated pair by pair for candidates 2, 3 and 4; its transforms = `PlantSimEmulator`'s bit for bit. Runner: a small study with stand-in
seeds told again from its arrays by independent loops, once with a pass, once with a failed check and once with candidate 1 as the final choice; order
of the parts, tampered records, arrays, frozen file; other code, data, specification, constants or libraries; seeds, folders, uncommitted files; the
400 rows are read once, by the report, after the file is there; no process of the runner can open a file of physical rows; the log and the jobs' texts
hold no result; the same fit in three processes, the same bytes.

Each of 132 faults injected on purpose is caught (`faults_v519`). Found on
the way and closed. In the code: the variance regression gave up on harmless residuals, because it waited for a step below 1e-9 where rounding already
hid every gain; the limit on the residual of K a = y, first 1e-5, would have stopped a job at the worst conditioned corner of the bounds through
rounding alone (now 1e-3). In the checks: the pooling of the cross-validations never changed a choice in the small study, and the choices of the
simulation were compared in one outer fold only, where one and five cross-validations agree; both now ask for a case in which they differ.

**Smoke and time.** The launcher with seed 9200, the study's budget and one worker beside one other process: exit code 0, 29 min; 253 to 280 s per
outer fold (mean 272), 340 s for `cv_all`, 2 s choice, 13 s final fit, 1 s report; 0.8 GB of memory per job, 8.5 MB of arrays. After it only the limit
just named was changed, which enters no number; on the final code the launcher ran again with the small budget (seeds 9200 and 9201, 12.7 min with one
worker, exit code 0). THE STUDY: 25 x 272 s + 340 s = 2 h of processor time, on six workers five rounds, 24 min if they do not slow each other down
(not tried: development used two processes at most). The real responses may take more steps: with 200 epochs for every network and twice the steps of
the process it would be 32 min. Expect about half an hour, at most 40 min. About 220 MB of arrays in `figs/recall/s19/select/`. `job.sh` itself was
not tried.

**If a numerical guard stops the study (written before the launch, after the independent review).** A stop in the cross-validation (residual of K a = y,
a value that is not finite): there is no choice yet; only the guard may be changed, the change is written here, and all 26 jobs run again in an empty
folder. A stop in the final part (variance regression, final fit): choice.json stands as it is and is not computed again with other numbers; only the
part that stopped may be repaired, with a written numerical reason and a second manifest that names the first and the digests of choice.json and the
cross-validations (by hand: no code for it exists). No candidate, budget, bound or limit changes in either case.

**Independent review.** No blocking finding. Choice, verdict and folds told again by a separate implementation, no disagreement. Then changed: the
gain needs a reference above zero; `Frozen.load` needs the digest; the report also gives the frozen process's numerics; one docstring.

**Consultation 40.** Blocked the first version: the scale of a choice (choice 8 above), now closed and tested bit for bit. Also: a choice.json that
contradicts itself is not frozen; the variance audit is descriptive, because the residuals behind a row's variance come from means that may have used
that row. choice.json holds the job's seconds, so the frozen file of a repeated run has the same numbers but another digest.

### v5.20 ordinary refits in place of the one weight file: tools/recall_refit (2026-12-23)

Specification `docs/notes/v520_spec.md` (binding, committed before this code); background: consultation 42 and the v5.19 section above. Question: does
an ordinary refit of the recorded recipe, in place of `nn_std.bundle.joblib`, lower the recall filter's theta error on PlantSim, with honest intervals
and with the veto's value kept? Exploratory: calib/, the file in use, v5.12 and the other tools/ stay as they are and are only imported. When this was
written no study seed had been run and NO REFIT HAD MET A RESPONSE OF THE PLANT: the networks of every run so far had learned A's own curve + noise
and filtered artificial responses. The plant's responses met emulator A only, in the comparison with v5.17's records, which says yes or no.

**Commands** (repository root; python = `conda run -n BRPC python`, on the Mac `.venv/Scripts/python`; by hand with OMP_NUM_THREADS=1, as the launcher
sets it)

    bash tools/mac/job.sh start v520 -- bash figs/recall/logs/s20_v520_run.sh        the study: six workers, figs/recall/s20
    BRPC_V520_REFITS="9400 9401" BRPC_V520_NINE="9420 9421" BRPC_V520_STREAMS="9500 9501" BRPC_V520_SPLITS=1 BRPC_V520_OUT=/some/folder \
        BRPC_V520_WORKERS=2 bash figs/recall/logs/s20_v520_run.sh                    development: all five settings or none; the workers are free
    python -m tools.recall_refit.test_v520 [t_rows ...]                              the checks (BRPC_V520_SMOKE=/some/folder: that development run too)
    python -m tools.recall_refit.faults_v520 [number ... | from-to]                  faults the checks have to catch

What the launcher calls, `python -m tools.recall_refit.run_v520`:

    precheck                                                                         the constants of the code are those of the specification
    manifest --out FOLDER (--study | --refits S .. --nine S .. --streams S .. --splits N)     FOLDER/manifest.json, or the check that the one there is
                                                                                     the same
    jobs fit | freeze | filter | report --out FOLDER                                 the names of a part's jobs
    run JOB --out FOLDER [--study]                                                   FOLDER/JOB.json; a fit job also the network and a filter job its
                                                                                     arrays (JOB.npz), report also report.md

The study starts only from committed files (calib, the five packages tools/recall_*, the specification, the four data files and the launcher equal to
HEAD, checked at the launch and at every job; files called .DS_Store do not count). The launcher sits in the gitignored figs/: `git add -f
figs/recall/logs/s20_v520_run.sh`. Read `report.md` first, its first sentence is the verdict; `report.json` has the numbers.

**Files.** `networks.py` rows, training, saved networks, the five emulators, their diagnostics on simulator rows; `streams.py` streams, visits, B's
corrections; `filters.py` one stream under every emulator; `scores.py` laws, scores, averages, readings; `report.py` report.md; `run_v520.py` jobs,
manifest, guards; `test_v520.py`; `faults_v520.py`.

**The emulators.** f(x, t) = the predicted standardised response at the inputs x and theta = t minutes:

    A      f_A, the file in use (sha256 d66ba37b83c0..), the reference
    B      f_A(x, t) + a h(t),   h(t) = (t / 20) clip((t - 12) / 3, 0, 1)                v5.7's correction, a by level, see below; descriptive
    C_s    the recorded recipe with training seed s = 52000 .. 52019; primary, each an emulator of its own
    D      (1 / 20) sum_s f_C_s(x, t)                                                    descriptive
    E      the mean of five networks on v5.19's nine features, s = 52020 .. 52024        descriptive

One interface for all, A's: y_sim(standardised x [N, 5], standardised theta [M]) -> [M, N] on A's standardised response. C_s IS `PlantSimEmulator` with
other weights: same class, transforms, single precision. E is v5.19's `learners.Fit` (nine features of the raw inputs, double precision). A's
constants (c of the signed logarithm; means and sds of inputs, theta and response) are those the recorded pipeline fits to the 1,600 rows, so a refit
has them anyway; every fit job checks this bit for bit and stops otherwise.

**Training.** The 1,600 rows of the recorded split, inputs and responses as `calib/run_plantSim_v3_std.init_pipeline` hands them to the training. The
recipe is v5.19's `learners.train_network` (ReLU 128-64-32, AdamW 1e-3 and weight decay 1e-6, batches of 128, squared error, 160 validation rows, stop
after 30 epochs without a gain of 1e-6, at most 200, weights of the best epoch, CPU, one thread, deterministic kernels), bit for bit
`NNModelTorchStd.fit`. That function has ONE number for PyTorch (initial weights, order of the batches) and for the draw of the validation rows. C needs
two: the training seed for PyTorch and the recorded 0 for the rows. So `torch_seed(s)` hands PyTorch s where the function asks for 0, and stops unless
it was asked exactly once. E keeps v5.19's convention, one number for both.

**The filter** is v5.17's grid arm, imported (`tools/recall_grid/arms.py`): theta on 1,201 points of [1, 30] min, U = uniform, moves
T(t, .) = 0.98 N(t, q^2) truncated to the box + 0.02 U, q = 0.05 x 29 / 3 = 0.483 min. For the batch b (x_i, y_i, i = 1 .. N) under emulator f:

    SSE_b(t) = sum_i (y_i - f(x_i, t))^2        s_b^2 = max(0.10^2, min_t SSE_b(t) / N)        log L_b(t) = -SSE_b(t) / (2 s_b^2)
    flat        after n batches of a segment: the filter from U
    history     H_n = sum_j a_jn S_j,  S_j = the stored smoothed law of batch j of an earlier closed segment;  borrowing: the filter from
                0.25 U + 0.75 H_n
    veto        borrow only if log Z(H_n) - log Z(U) > log(1 / 3), Z(P) = the likelihood of the segment's batches under the prior P; decided at
                n = 1 .. 6, then kept

FROM A IN EVERY ARM: the standardisation of the responses, the mean curves, the distances D^2_jn and with them the entrances and weights a_jn (D^2 <=
0.45^2, a ~ exp(-n D^2)). FROM THE ARM'S OWN EMULATOR: SSE, s_b^2, L_b, S_j, H_n's laws, both filters, Z(H_n), Z(U) and so the veto. An emulator's
evaluation at the 1,201 points serves the minimum and the likelihood; B adds a h(t) to A's, D averages C's. All emulators of a job get the same stream
object: that is the pairing. PIT = the share of a law below the truth, from the piecewise linear density that gives the interval ends (v5.17's
`exact.py`), so P(theta <= upper end) = 0.975 exactly.

**The streams** (the boundaries are the true ones):

| stream | rows | batches | segments | first visits + revisits scored |
| --- | --- | --- | --- | --- |
| R4 | 176 of the 180 screened rows of each level 5, 10 .. 30 min | 264 of 4 | 24 | 5 + 18 |
| R20 | the 180 screened rows of each level | 54 of 20 | 12 | 5 + 6 |
| P4 | the 180 screened rows of each level | 270 of 4 | 6 | 5 + 0 |
| P20 | all 200 rows of each level | 60 of 20 | 6 | 5 + 0 |
| mode 0 | the 1,200 rows in order, theta moves all the time | 60 of 20 | 1 | none: no history, veto = flat |

R4, R20, P4 are v5.7's streams (`make_real_stream`, `--row_split v55`): without the duplicate row (rows 47 and 180 of mode 1, at 5 min, are equal) and,
at 15-30 min, without the split's 20 calibration rows. In R4 and R20 the stream seed sets the order of the levels; P4 and P20 take them in the order
5, 10 .. 30. The stream seed also sets which 180 rows of a level are screened, the split id their order and the calibration block (its last digit). For
P20 the split id alone counts: its 30 streams differ, but the stream seed changes nothing. B's amplitude a comes from v5.7's code and calibration rows
(`emu_corr`, form v57), cross-fitted: batches at 15, 20, 25, 30 min from the version that has not seen the level, those at 5 and 10 min from the one
fitted to all upper levels; each version is a whole run with its own veto. B IS NOT DEFINED FOR P20, whose stream contains the calibration rows, nor
for mode 0 (the specification asks for no correction there); the report shows "-".

**Scores of a run.** e = posterior mean - truth in minutes (truth in mode 0: the mean theta of the batch's rows); early = n <= 3; [lo, hi] = the
central 95 % interval:

    RMSE              root mean square of e over all batches, or over those at one level
    coverage          share of the batches at 5-25 min with lo <= truth <= hi (to 1e-9), or of those at one level
    interval score    mean over the batches at 5-25 min of (hi - lo) + 40 [(lo - truth)+ + (truth - hi)+]
    first, revisits   mean |e| of the early batches of segments at a new level (without the stream's first segment) / at a level seen before

**Averages**, in this order and always with equal weights: the ten splits of a stream seed, the three stream seeds, for C the twenty training seeds;
ratios, differences and gains last, from these averages.

**The readings.** 96 conditions, all required, C against A, tolerance 1e-9:

    1 (26)    each of the eight stream-rule combinations: RMSE_C / RMSE_A <= 0.95; RMSE_C - RMSE_A <= 0.05 min at 5 and at 10 min
              mode 0: RMSE_C / RMSE_A <= 1.05
              at least 16 of the 20 networks: mean over the eight RMSE lower than A's
    2 (64)    each combination: coverage_C >= 0.90; coverage_A - coverage_C <= 0.02, and <= 0.05 at each of 5, 10 .. 25 min; score_C <= score_A
    3 (4)     each stream: first_C(veto) / first_C(flat) <= 1.02
    4 (2)     R4, R20:  g = revisits(flat) - revisits(veto):  g_C >= (2 / 3) g_A if g_A > 0, else g_C >= 0

Without a role: the same 96 for every network alone, with sd (n - 1), smallest and largest value and the number of networks that meet them; the verdict
with every training seed left out; the number of networks that are better in each of the eight combinations separately; A to E: RMSE, signed error,
RMSE and coverage by level, coverage early and late, width, interval score also with 30 min, mean PIT and its shares below 0.1 and above 0.9, first
visits with the absolute excess (veto minus flat), revisits; readings, RMSE and first visits / revisits without the batches at 30 min; the networks on
the 1,600 simulator rows (mean residual and RMSE at 8-14, 15-30, 17-30 min and in the physical box, v5.19's displacement as root mean square over the
levels, squares pooled, epochs, best epoch, validation error).

**Order, freezing, blinding.** Four parts, a part starts when all jobs of the part before have ended, and every job checks this by itself too:

1. fit (25 jobs): one network each, saved as `net_<seed>.npz`; its sha256 and its diagnostics in the JSON.
2. freeze (1): `freeze.json` with the sha256 of every network file and record, of the four data files, of the code and the specification, with commit,
   seeds and library versions, and the diagnostics of A, D and E. Refused if a filter job has left anything in the folder. Once it is there no network
   is fitted again.
3. filter (121): P4, R4, P20, R20 for three stream seeds and ten splits, mode 0. Every job first compares every file of the freeze record with its
   digest, and keeps the record's own digest.
4. report (1): checks the digests again, every run's launch, freeze record, arrays (sha256), stream (rebuilt), emulators; then scores. If one of the 96
   conditions has no number it stops: a defect is no verdict.

In the fit and freeze jobs the process cannot open a file of physical rows once the manifest is checked (its digest reads their bytes, no row). `filters.record` refuses refits on the plant's responses unless it gets the
freeze record of a study. Neither the log nor a job's words hold a result. The manifest holds seeds, constants, digests of code and data and the versions
of Python and six libraries; an edit or an update during the study stops the jobs that have not started, and a launch into a folder made with others is
refused, naming what differs. A launch after an interruption runs only what is missing; if a job fails, no later part starts, the log says MISSING, the
exit code is 1 and there is no report (only if the report job itself is cut off between its two files does report.md stand alone; report.json counts).
DEVELOPMENT RUNS ARE BLIND BY CONSTRUCTION: other seeds only (networks 9400-9499, streams 9500-9599, split ids from 900; the study's and v5.12's are
refused), another folder, artificial responses in the streams (A's curve + 0.10 e), and networks that have learned A's own curve + 0.10 e at the 1,600
inputs instead of the simulator's responses. So no development folder holds a score of a refit on the plant's rows, nor how far a refit of the
simulator lies from A. Their report says so in its first sentence. In them C must look worse than A, because A made the responses.

**Random numbers.** PyTorch: the training seed. Validation rows: `train_test_split(random_state=0)` for C, the training seed for E. Streams: those of
`make_real_stream` for (stream seed, split id); split ids of the study 800-809, 810-819, 820-829 for the stream seeds 3610, 3611, 3612, so the
calibration block of v5.7 is the last digit. Development: the artificial responses of the training rows `default_rng([520, 1, first training seed])`,
of mode 0 `default_rng([520, 2])`, of the other streams `dim_real.emu_response`. The filter draws nothing. The same job gives the same bytes in
another process.

**Choices the specification leaves open** (defaults taken before any refit met a response of the plant)
1. P20: the stream of v5.8 and v5.17, all 200 rows of a level. The specification names the 180-row geometry for R4, R20 and P4 "and P20" beside it;
   consultation 42 wanted all four on it, but v5.7's code has no such stream (it refuses 20 rows per batch there). So the one duplicate row stays in P20,
   as in every earlier P20 result.
2. B on P20 and mode 0: not defined, shown as "-", no substitute.
3. "At 5 and at 10 min at most 0.05 min worse": the RMSE over the batches at that level, C minus A.
4. "Interval score no worse": at 5-25 min like the coverage in the same reading; with the batches at 30 min it stands beside, without a role.
5. "Lost at any level": the five levels 5-25 min. At 30 min, the end of the box, a central interval cannot hold the truth.
6. Mode 0 has a role in reading 1 only (its ratio); its coverage and width are reported.
7. "Each have a lower RMSE than A averaged over the eight": the plain mean of the eight RMSE in minutes, not of ratios; strictly lower, without
   tolerance. With one training seed left out 80 % is kept: 16 of the 19 networks left (15 would be 79 %). For one network alone the condition is that
   network.
8. C's validation rows by random state 0, E's by the training seed (v5.19's convention, one number for both), because the specification gives E seeds
   only.
9. "Late" = n > 3. PIT: mean, and the shares in the two outer tenths.
10. The 400 held-out simulator rows stay unread; the diagnostics are on the 1,600 rows the networks were trained on, 160 of which chose the epoch.
11. What the specification does not name stays as in v5.17: at most 32 entrances, weights from 1e-4; an interval end within 1e-9 min of the truth
    covers it.

**What the study cannot tell.** The twenty networks share rows and validation rows, so their spread is that of initial weights and batches only. The 30
runs of a stream use the same 1,200 physical rows again and again; the averages are precise about these rows, not about the plant. All 96 conditions
are required and eight of them (interval score) have no margin: an emulator exactly as good as A would miss some of them by chance. How often a truly
better emulator misses one of the 96 was not simulated.

**Checks** (`test_v520`, 197 with the check of a development launch, a little over two minutes). NETWORKS: C's weights = `NNModelTorchStd.fit` on the
recorded pipeline's inputs bit for bit, with the training seed for PyTorch and 0 for the validation rows, and not with one number for both; E the same
training code on the nine features. EMULATORS against a direct evaluation: C = `PlantSimEmulator` built from a bundle with its weights (bit for bit),
pair by pair in double precision; E from its features by hand; B = the simulator of v5.7's own corrected stream; D = the mean of C's predictions, not
a network with mean weights. A AGAINST v5.17: R4, R20, P4, P20 and mode 0 of v5.17 (stream seed 9500, split 900, the plant's responses, emulator A):
means, log evidence, distances and selection bit for bit, sds and interval ends to the six decimals v5.17's record keeps; on the 180-row geometry the
numbers of v5.17's classes called directly. EVERY ARM: the whole filter written once more with plain matrices from each emulator's own curves and A's
distances (noise variances, means, sds, ends, PIT, evidence, for all emulators on a piece of R20, for four on a piece of R4). A among all emulators =
A alone, bit for bit; another network in the place of one moves its own arm and D, nothing else; other truths move the PIT only. STREAMS: rows,
responses, visits, geometry, calibration rows, seeds. SCORES, averages, the 96 conditions by loops: each alone just beyond its limit, just inside and
within the tolerance; 30 random tables; every network alone and left out. THE REPORT: verdict first, also after a pass and in a development run; every
value, limit and yes or no read back from its text. THE RUNNER: a complete small study with stand-ins (streams that call themselves real but hold
artificial responses): order of the parts, freeze, 18 ways to spoil a frozen file or the freeze record, 12 to spoil an array, edits of code, data,
constants, libraries and specification, uncommitted files, foreign folders, resuming; all seeds of the study and of v5.12 refused in development. A
fit job in a process of its own cannot open `physical_data.csv`; two processes save the same bytes. The launcher with a stand-in python. FAULTS:
`faults_v520` changes a copy of the package, the launcher or the specification in 161 ways; each text is there exactly once, each fault made a check
fail (three of them stop the code by its own words).

**Time.** Development launch with all 25 networks, two stream seeds, one split, two workers (artificial responses): 4 to 5 s per network, freeze 32 s;
per filter job, seconds: R4 31, P4 28, P20 24, R20 21, mode 0 21; report 1 s. The study: 30 sets of four streams = 52 minutes of processor time, so
about 10 to 15 minutes on six workers in all; at most 0.6 GB of memory per worker; about 60 MB of output. Emulators share the evaluations (B with A, D
with C), the mean curves, distances and selections; nothing had to be cut.

**Independent review.** No finding that changes a number. A separate filter and a separate implementation of the 96 conditions agree everywhere they were compared (300 made-up tables, a development launch). Changed after it: the
5-25 min mask has a tolerance, every imported module of the five packages is in the manifest, three sentences.

**Consultation 43, before the launch.** Refits meet the plant's responses only with the study's freeze record, and only if it names exactly the loaded networks by digest (`filters.frozen_in`). The report stops unless it has the 96
conditions, none twice; it lists every miss with its excess, shows when a left-out network turns the "16 of 20" condition, and says of a failure what the amended specification says. 165 injected faults, 197 checks with the
smoke; the study's numbers are bit for bit those of the code before (development launch).

### v5.21 nine-feature ensembles with fresh training seeds, and v5.12's companion: tools/recall_nine (2026-12-23)

Specifications `docs/notes/v521_spec.md` and `docs/notes/v521_companion_spec.md` (both binding, committed before this code); background: consultations
42 to 45 and the v5.20 section above, whose definitions hold here unless something else is said. Two studies in one package:

- **v5.21.** Is the gain of v5.20's arm E (the mean of five networks on nine features) a property of its recipe, or of the one set of training seeds
  that was drawn? Twenty new ensembles against A, the file in use, on the known physical rows. Exploratory.
- **The companion of v5.12.** The same twenty ensembles, by digest, on the delivered PlantSim panels, beside v5.12, which stays primary and unchanged.

calib/, the file in use, v5.12 and the other tools/ stay as they are and are only imported. When this was written no study seed had been run, NO
NETWORK OF THIS PACKAGE HAD MET A RESPONSE OF THE PLANT, and no panel had been delivered: every run so far had networks that learned A's own curve +
noise, and artificial responses.

**Commands** (repository root; python = `conda run -n BRPC python`, on the Mac `.venv/Scripts/python`; by hand with OMP_NUM_THREADS=1, as the
launchers set it)

    bash tools/mac/job.sh start v521 -- bash figs/recall/logs/s21_v521_run.sh             v5.21: six workers, figs/recall/s21
    bash tools/mac/job.sh start v521c -- bash figs/recall/logs/s21_companion_run.sh       the companion, only after v5.12's launch: figs/recall/s21_companion
    python -m tools.recall_nine.run_companion ready                                       would the companion run now, but for the delivery and v5.12's launch?
    BRPC_V521_ENSEMBLES="9400 9405" BRPC_V521_STREAMS="9500 9501" BRPC_V521_SPLITS=1 BRPC_V521_OUT=/some/folder BRPC_V521_WORKERS=2 \
        bash figs/recall/logs/s21_v521_run.sh                                             development of v5.21: all four settings or none; the workers are free
    BRPC_V521C_NETWORKS=/some/folder BRPC_V521C_PANELS=/dev/panels.csv BRPC_V521C_SPLITS=1 BRPC_V521C_OUT=/other/folder BRPC_V521C_WORKERS=2 \
        bash figs/recall/logs/s21_companion_run.sh                                        development of the companion, on a development folder of v5.21
    python -m tools.recall_nine.test_v521 [t_recipe ...]                                  the checks (BRPC_V521_SMOKE, BRPC_V521C_SMOKE = the folders of two
                                                                                          development launches: they too)
    python -m tools.recall_nine.faults_v521 [number ... | from-to]                        faults the checks have to catch

What the launchers call, `python -m tools.recall_nine.run_v521` and `... run_companion`, has v5.20's commands: `precheck`, `manifest`, `jobs`, `run`.
Both launchers sit in the gitignored figs/: `git add -f figs/recall/logs/s21_v521_run.sh figs/recall/logs/s21_companion_run.sh`. The first sentence of
a `report.md` is the verdict; `report.json` has the numbers.

**Files.** `networks.py` training, F's match with E, the emulators; `streams.py` the companion's streams (v5.21 has v5.20's); `scores.py` averages,
readings, the exact set of conditions, the rule for E against F and B; `report.py` report.md; `runner.py` manifest, guards, records, command line for
both studies; `run_v521.py` and `run_companion.py` seeds, jobs and constants of the two; `test_v521.py`; `faults_v521.py`.

**The emulators.** f(x, t) = the predicted standardised response at the raw inputs x = (W, R, M1, M2, Q) and theta = t minutes; g_s(z) = the network
of training seed s:

    A      the file in use (nn_std.bundle.joblib, sha256 d66ba37b83c0..), the reference
    B      f_A(x, t) + a h(t), v5.7's correction, a by level, cross-fitted; descriptive
    E_v    (1 / 5) sum_{s = v .. v + 4} g_s(z(x, t));  primary
           z = v5.19's nine features W, R, M1, M2, Q, t, 100 / t, 10 W / (M1 t), 10 W / (M2 t), each minus its mean, divided by its sd (1,600 rows)
    F_v    (1 / 5) sum_{s = v .. v + 4} g'_s(first six of z(x, t));  descriptive                 v = 52100, 52105 .. 52195 for both

ONE ENSEMBLE IS ONE EMULATOR, named by its first training seed ("E 52100"); there are twenty of E and twenty of F, 200 networks. E's networks come
from v5.20's own function (`recall_refit.networks.fit`: v5.19's `learners.train_network`, 1,600 simulator rows, 160 of them for validation, both draws
by the one training seed), so an ensemble at v5.20's seeds would be v5.20's arm E bit for bit. No ensemble is left out or chosen.

**F's match with E.** v5.19's training has ONE number for three things, and the same number alone does NOT match F to E:

    validation rows           depend on the number only: the same 160 for E and F
    initial weights           drawn first. Six inputs instead of nine: 3 x 128 = 384 random numbers fewer, so they cannot be E's
    order of the batches      drawn AFTERWARDS from the same generator, so with the same number F would see other batches than E in every epoch

So before the first epoch of F the generator is set to where E's training has it (`networks.batches`: the seed again, then the draws of a nine-input
network, thrown away). From there on every epoch has E's order. F's initial weights are the ones its own training seed gives. The cap of 200 epochs,
the stopping rule, the optimiser and the evaluation in double precision are the same code; where F stops is its own affair. Every fit job keeps a
digest of every epoch's order and stops if F's differs from E's within the epochs both have.

**The filter and the streams of v5.21** are v5.20's, called as they are (`recall_refit.filters.record`, `recall_refit.streams.make`): the grid filter
of v5.17 with fingerprints from A in every arm and everything else from the arm's own emulator. Stream seeds 3700, 3701, 3702 with the splits 830-839,
840-849, 850-859; mode 0 once for every ensemble. All emulators of a job get the same stream object: that is the pairing.

**The streams of the companion** are v5.12's own (`panels_v512.load`, `make_real_stream --row_split v512`), one panel per stream seed: 1090 with the
splits 500-509, 1091 with 510-519, 1092 with 520-529. Mind two differences from v5.21, both v5.12's design:

| | v5.21 | companion |
| --- | --- | --- |
| P20 | all 200 rows of a level, 10 batches per level; the stream seed changes nothing | the 180 screened rows, 9 batches per level |
| B | R4, R20, P4 (P20's stream holds the calibration rows) | all four streams, fitted to the panel's own 20 labelled rows per upper level |
| mode 0 | yes | no |

**Averages**, always in this order and with equal weights: the ten splits of a stream seed; the three stream seeds (companion: panels); the twenty
ensembles. They are averages of SCORES, never of predictions. Ratios, differences and gains last. The scores of a run are v5.20's.

**The readings.** E against A, all required, tolerance 1e-9; 96 conditions in v5.21, 95 in the companion (no mode 0):

    1 (26 / 25)   each of the eight stream-rule combinations: RMSE_E / RMSE_A <= 0.95; RMSE_E - RMSE_A <= 0.05 min at 5 and at 10 min
                  mode 0 (v5.21 only): RMSE_E / RMSE_A <= 1.05
                  at least 16 of the 20 ensembles: mean over the eight RMSE lower than A's
    2 (64)        each combination: coverage_E >= 0.90; coverage_A - coverage_E <= 0.02, and <= 0.05 at each of 5, 10 .. 25 min; score_E <= score_A
    3 (4)         each stream: first_E(veto) / first_E(flat) <= 1.02
    4 (2)         R4, R20:  g = revisits(flat) - revisits(veto):  g_E >= (2 / 3) g_A if g_A > 0, else g_E >= 0

A verdict needs EXACTLY these conditions: `scores.required` writes them out, setting and text, from the specification's words, and `scores.defects`
compares entry by entry (missing, not in the specification, twice, no number). What is asked is taken from the study and never from the results:
whether there is a condition on mode 0 is a constant of `run_v521` and of `run_companion`, which every launch compares with the specification, and the
number of ensembles is the manifest's. A report with a defect stops without a verdict. This closes one limitation of consultation 44; the other, two
networks under one entry of the digest map, is refused by `networks.groups` and `networks.Emulators`.

**E against F and E against B.** The rule was written before any number of either comparison was seen; neither conclusion has a part in a verdict. For
an ensemble e let

    R(e) = its RMSE over all batches, averaged over splits, stream seeds and the stream-rule combinations in which both are defined
           (F: the eight; B: the six of R4, R20 and P4 in v5.21, the eight in the companion)
    p(e) = its partner: F's ensemble of the same five training seeds, or B
    r    = mean_e R(e) / mean_e R(p(e))
    better          r <= 0.95  and  R(e) < R(p(e)) for at least 16 of the 20 (80 %)
    worse           the same with the two exchanged:  1 / r <= 0.95  and  R(e) > R(p(e)) for at least 16
    not separated   otherwise

Each case has one fixed sentence (`scores.WORDS`); "not separated" says that this does not show the two to be equal. Beside it, always: the number of
combinations whose own ratio is at most 0.95 and the largest ratio with its place (the rule speaks of the average, not of every stream), mean, sd and
range of R(e) - R(p(e)), differences of coverage and interval score, for F the ratio in mode 0, and the whole again without 30 min.

**Reported without a role:** the readings of every ensemble alone, with sd (n - 1), smallest and largest value and the number that meet each
condition; the verdict with every ensemble left out (16 of 19) and the conditions that turn; the number of ensembles that are lower in each of the
eight separately; the one-sided 95 % lower bound (Clopper-Pearson) for the share of training draws that are better on average; RMSE, signed error,
RMSE and coverage by level, coverage early and late, width, interval score also with 30 min, mean PIT and its outer tenths; first visits with their
absolute excess, revisits; mode 0 below and from 5 min on; everything without 30 min; the companion: every panel alone; v5.21: epochs and validation
errors of the training.

**Order, freezing, blinding of v5.21.** Four parts, a part starts when all jobs of the part before have ended, and every job checks this itself:

1. fit (20 jobs): the ten networks of one group of five training seeds, saved as `E_<seed>.npz` and `F_<seed>.npz`. Once the manifest is checked (its
   digests read bytes, no row) the process cannot open a file of physical rows; the freeze job neither.
2. freeze (1): `freeze.json`: the sha256 of all 200 network files and 20 training records, which five are an ensemble, and the digests of the code,
   the data files and BOTH specifications. SO THE COMPANION IS FROZEN HERE, before any filter job. Refused if a filter job has left anything in the
   folder; afterwards no network is fitted again. COMMIT IT AT ONCE (step 2 of the companion's procedure below).
3. filter (121): R4, R20, P4, P20 for three stream seeds and ten splits, and mode 0. Every job first compares every file of the freeze record with its
   digest and keeps the record's own; v5.20's guard (`filters.frozen_in`) also compares what is loaded.
4. report (1): `report.json`, then `report.md`. The job begins by removing both, so a text without its record is no verdict and a record without its
   text is MISSING.

THE DIGEST OF A NETWORK is the sha256 of the bytes of its file, taken when the file is written after the training and when it is read. It is never
that of a network written once more: another Python or numpy writes other bytes for the same numbers (measured: Python 3.10 with numpy 1.26 against
3.11 with 2.4). A network that was built in memory has no digest and is refused, in words, wherever a stream has responses of the plant, whatever a
freeze record says.

The guards are v5.20's: committed files only (calib, the six packages tools/recall_nine, _refit, _emulator, _grid, _const, _explore, both
specifications, the four data files, both launchers equal to HEAD, file modes too; Finder's `.DS_Store` files do not count); a manifest with seeds,
constants, versions, digests of every imported module, made again by every job; a launch after an interruption runs only what is missing; a missing
job means no later part, MISSING in the log, exit code 1 and no report; neither log nor a job's words hold a result. DEVELOPMENT RUNS ARE BLIND BY
CONSTRUCTION: training seeds 9400-9499, stream seeds 9500-9599, split ids from 900 (companion: panels with v5.12's development seeds 1190-1192,
1290-1292, 1390-1392, written by its generator), another folder, networks that have learned A's own curve + 0.10 e, responses made from A's curve. In
them E must look worse than A.

**What the companion starts from.** Checked at its launch and, but for the order, again by every job; anything else is refused:

1. networks: `figs/recall/s21/freeze.json`, the freeze record of the v5.21 STUDY. The code, both specifications and the data files must have the
   digests in it, and E's hundred network files too. F's files are not needed. The record and the hundred files must be in HEAD as they are here. They
   are read, and the guard of the filter jobs (`filters.frozen_in`) is asked about what was read: networks that the jobs would refuse stop the launch.
2. panels: `data/plantsim_v512/panels.csv` and nothing else, delivered, verified against v5.12's manifest by v5.12's `verify`, with v5.12's code and
   files as in its tag `recall-v5.12-frozen` (`frozen_check`).
3. order: when the companion's manifest is written, `figs/recall/logs/s12_v512_run.log` must hold a START line of v5.12's FULL study (1,080 runs, all
   six arms and six versions) with the sha256 of this very file and the frozen tag and commit. The line is noted for the report and not compared
   afterwards, so the log may go on, be moved or begin anew; what the jobs compare is v5.12's tag, its commit and the file's sha256.
4. files: committed, as for v5.21; folder: `figs/recall/s21_companion`; settings: none.

It does not ask how v5.21 or v5.12 ended.

**The companion after the delivery.** Nothing in this procedure edits code. Before the delivery:

1. Commit the package, this section, `.gitignore` and both launchers (`git add -f`), then run v5.21. Its freeze record freezes the companion.
2. COMMIT THE FREEZE RECORD AND E'S FILES; without this commit `ready`, the companion's launch and all its jobs refuse. As soon as v5.21's log says
   `DONE freeze rc=0`, while the filter jobs run (a commit does not disturb them), and in any case before v5.21's report is read: `git add -f
   figs/recall/s21/freeze.json figs/recall/s21/manifest.json figs/recall/s21/E_*.npz`, then commit (5 MB; git ignores that folder). Then `ready` (step
   5) for the first time.
3. DO NOT EDIT, until the companion has ended: calib/, the six packages named above, both specifications, the four data files, both launchers. New
   work goes into other files or packages. Finder may leave its `.DS_Store` files anywhere: `.gitignore` names them since this version, because one
   under calib/ would have stopped v5.12's own comparison with its tag. `python -m tools.recall_nine.run_companion ready` says at any time, without
   reading a result, whether everything is still as frozen. If a file had to change after all, run the companion from a second working copy (tried
   with a made-up delivery: the same manifest and arrays): `git clone` this repository, check out the commit of step 2, which holds the code, the
   freeze record and E's files, link `.venv`, `mkdir data`, and copy `data/plantsim_v512` and `figs/recall/logs/s12_v512_run.log` into it. A checkout
   that converts line ends (`core.autocrlf true`) changes every digest; `ready` refuses it.

After the delivery, in this order:

4. v5.12's freeze procedure and launch, unchanged, exactly as in "v5.12 preparation" above. `.gitattributes` and the tag `recall-v5.12-frozen`
   (a65bccd) are in place already. The file goes to `data/plantsim_v512/panels.csv`; `python -m calib.recall.panels_v512 freeze`; `python -m
   calib.recall.panels_v512 verify --study`; commit the CSV with its manifest; `bash tools/mac/job.sh start v512 -- bash
   figs/recall/logs/s12_v512_run.sh`, the whole study at once: a launch with BRPC_V512_ARMS or BRPC_V512_VERSIONS does not count as v5.12's start. If
   `freeze` refuses the file, it goes back to its provider, and the companion does not run either.
5. `python -m tools.recall_nine.run_companion ready`. It has to end with one line that names the freeze record and says that the filter jobs would
   admit the networks.
6. `bash tools/mac/job.sh start v521c -- bash figs/recall/logs/s21_companion_run.sh`. Allowed as soon as v5.12's log has its START line; after its
   ALLDONE the two do not share the processor. An interrupted run: the same command again. `figs/recall/logs/s21_companion_run.log` ends with ALLDONE;
   a line MISSING means that there is no verdict yet: read `figs/recall/s21_companion/<job>.txt`, remove the cause without changing a file of the list
   in 3, start again.
7. Publish both verdicts, v5.12's (`python -m calib.recall.summarize_v512`) and the companion's (`figs/recall/s21_companion/report.md`), whatever they
   are. The companion's report does not enter v5.12's. Each is run once: no second launch with other settings, and the launcher has none.

Refusals of step 5 or 6 and what they mean: "not in HEAD" or a changed file: commit it if it is a launcher that was never added, otherwise restore it;
"have to be committed as they are here": step 2 was left out, or a file of it has changed since; "not as v5.21 froze it": the files named differ from
the freeze record, restore them or use a second working copy; "v5.12 comes first": its log has no START line of the full study for this file; a
message of `panels_v512`: v5.12's own procedure is not finished. Other library versions than at the freeze do not stop the companion, neither at its
launch nor in its jobs (a network's digest is that of its file): the report names them.

**When something changed during a launch** (both studies; the jobs that have not started stop with words that name it, finished jobs stay, and the
same command goes on afterwards):

- a file of the list in 3 was edited: restore it (`git checkout -- FILE`).
- a launcher was made executable: git counts the file mode as a change. `chmod 644 figs/recall/logs/s21_v521_run.sh
  figs/recall/logs/s21_companion_run.sh`.
- a library or Python was updated ("changed since the launch: versions numpy"): bring back the versions that `manifest.json` names under `versions`.
  If that is impossible and there is no report yet, move the whole output folder aside, without deleting it, and launch anew, so that every job has
  the new versions; for v5.21 only before its freeze, because afterwards no network is fitted again. Never mix the records of two versions and never
  edit `manifest.json`.
- the report has to be made again (its text was lost, or its job was cut off): delete `report.json` and `report.md`, the same command. All other jobs are skipped.

**Random numbers.** PyTorch and the validation rows: the training seed. Streams: those of `make_real_stream` for (stream seed, split id); the
calibration block is the split id's last digit. The filter draws nothing. Development: the artificial responses of the training rows as in v5.20,
`default_rng([520, 1, first training seed])`, of the streams as in v5.20, of the panels as `panels_v512 generate` writes them.

**Choices the specifications leave open** (defaults taken before any network of this package met a response of the plant)
1. F's batches: matched as above, through the state of the generator; the initial weights are F's own.
2. F's means and sds are the first six of E's nine; a fit job makes E and F of an ensemble together.
3. "16 of 20" is "at least 80 %", rounded up: 16 of the 19 with one left out. Strictly lower, without tolerance; for one ensemble alone the condition
   is that ensemble.
4. P20 in v5.21: v5.8's stream, all 200 rows of a level, with the one duplicate row, as in v5.20.
5. B "wherever v5.12 defines it": all four streams of the companion.
6. "Lost at any level": 5, 10 .. 25 min; the interval score of the verdict at 5-25 min; at 30 min, the end of the box, a central interval cannot hold
   the truth.
7. Mode 0 "below 5 min": batches whose mean theta is below 5 min; the physical rows of the streams begin at 5 min.
8. "Everything without 30 min": without the batches at that level; the readings, the comparisons and every ensemble again. Mode 0 has no levels and
   stays.
9. The share of draws: Clopper-Pearson, one-sided, for "lower on average over the eight".
10. "v5.12 first" is asked of its log, once, when the companion's manifest is written: the start of its full study on this file, not its end. The
    companion may run beside it and never reads its results.
11. The companion checks E's network files only; F has no part in it.
12. Library versions: fixed within a launch; between v5.21's freeze and the companion a difference is reported, not refused, because the delivery may
    be months away. The networks are the same files whatever library reads them, and their digests are those of the files.
13. Panels alone are shown with all 95 conditions, without a role. The verdict says in how many of the three "the improvement" holds: E's RMSE,
    averaged over the eight combinations and the twenty ensembles, below A's.
14. The rule for E against F and B, above.

**Written again instead of imported.** v5.20 has its arm C in keys and texts and its runner reads constants of its own module, so these are v5.20's
words with the study or the ensembles as an argument: in `scores.py` value, better, conditions, readings, spread; in `report.py` the tables; in
`runner.py` manifest, guards, records, order, command line. Everything else is imported: training, filter, laws, scores of a run, tables, limits,
verdict, streams and B of v5.21, file functions, the bar on physical files.

**What the studies cannot tell.** v5.21 uses the 1,200 physical rows on which v5.20's arm E was seen to be good: a pass says that the recipe does it
again with other training seeds, not that another plant would show it. The twenty ensembles share the 1,600 simulator rows, and their spread is that
of training alone. All conditions are required and eight of them (interval score) have no margin, so narrow misses are possible for an emulator that
is truly better; how often was not simulated. The companion has new rows but three panels: an exact two-sided sign-flip p of 0.25 at best.

**Checks** (`test_v521`, 315 with those of the two development launches, 5 minutes). E'S RECIPE: on the training seeds 9400-9404 and all 1,600 rows
every network has the bytes and the training record of v5.20's nine-feature ensemble, and the ensemble its predictions bit for bit; by another path,
`NNModelTorchStd.fit` on the nine standardised features gives the same weights. F'S MATCH: the same function on the first six features with its
generator set by hand gives F's weights, and without that it does not; for every seed the same validation rows and the same order in every epoch that
both have, watched from inside the training; the same responses and budget. EMULATORS AND FILTER: A, B's versions and an ensemble of E give v5.20's
predictions, laws, evidence and variances bit for bit on pieces of all streams; E and F from their features by hand in double precision; the filter
once more with plain matrices; A among all others = A alone; another network moves its own ensemble only. A NETWORK'S DIGEST is that of the bytes
read: with a writer of network files that gives other bytes (`np.savez` exchanged for `np.savez_compressed`) the filter's guard gives the same
answers, and the companion's `ready`, launch, jobs and report go through with the same arrays; networks built in memory are refused whatever the
record says. THE COMPANION'S STREAMS on panels that v5.12's generator wrote (seeds 1190-1192): rows of every batch by v5.12's own geometry in
`summarize_v512`, inputs and responses those of the file, the streams, amplitudes, simulators and calibration rows of v5.12's own runs for all
versions, visits, split ids, P20 with 9 batches per level. CONDITIONS, readings, averages, ensembles alone and left out, panels alone, mode 0 by theta
and E against F and B by loops written from the specifications' words: each condition just beyond its limit, just inside and within the tolerance;
random tables; 11 wrong lists of conditions, with the right number or not, none of which ends as a verdict; nor do results that are whole in
themselves but were made without mode 0 or with 19 ensembles where the study asks for it or for twenty. THE REPORT read back from its text. BOTH
RUNNERS as complete small studies with stand-ins (streams that call themselves real but hold artificial responses): order, freeze, spoiled files,
records and sources, one after the other, resuming; the companion's launch with a made-up delivery, whose seeds every other study refuses as it does
v5.12's, before and after v5.12's start line, which v5.12's own launcher text writes: that of the full study counts, that of some arms or versions, of
a development launch, of another file or of other code does not; freeze record and network files in git, asked in a small repository of its own; the
report's two files in their order, and neither after a report job that failed. A fit job in a process of its own cannot open `physical_data.csv`. Both
launchers with a stand-in python. THE MANIFEST holds exactly the 35 files that the import statements of the two runners reach under tools/, but for
one script that only v5.16's detector would import, which neither study uses. FAULTS: `faults_v521` changes a copy of the package, the launchers, the
specifications or `.gitignore` in 274 ways; each text is there exactly once; every fault made a check fail or stopped the code by its own words (13 of
them). BESIDE THE CHECKS (1) a separate script without any module of this repository computed the conditions, verdicts and comparisons of six
development launches and of the made-up study run below from their arrays: the same. (2) THE COMPANION'S WHOLE STUDY PATH ran in a scratch clone, 120
jobs and the report, with a made-up delivery (v5.12's generator, development seeds 1290-1292) and a stand-in freeze record (100 small networks that
had learned A's curve + noise with the training seeds 9400-9499, under the names of the study's), through v5.12's own freeze and v5.12's own launcher.
It was refused before the freeze record, before its commit, before the delivery, before v5.12's freeze, before its launch and after launches of v5.12
with fewer arms or versions. An interruption, later commits, v5.12's log gone or going on, `.DS_Store` files in calib/, a lost report text and lost
jobs changed no number of the results. (3) The same path a second time from its beginning with the exchanged writer, and two of its jobs with E's
files as numpy 1.26.4 writes them: every array the same bit for bit. (4) A second working copy at the commit of step 2 gave the same manifest and
arrays. (5) Development launches with three of the twenty ensembles gave those three the same networks, arrays and scores bit for bit as the launches
with all twenty.

**Time.** Development launches with all 20 + 20 ensembles, one stream seed or three panels, one split, one worker beside another process (artificial
responses): 7 to 10 s per fit job of ten networks, freeze under 1 s; per filter job of v5.21 264 to 294 s, mode 0 284 s; per job of the companion 132
to 140 s; reports 1 to 2 s. Nearly all of it is the evaluation of the networks at the 1,201 points. The study: 9.3 hours of processor time for v5.21,
4.5 for the companion. v5.20's study took 1.6 times what its single jobs and six workers would give, so with six workers about 2.5 hours for v5.21 and
1.2 for the companion. Memory 0.8 GB per worker at most; about 100 MB of output for v5.21, 50 MB for the companion.

### v5.22 the paper's methods and ours with two emulators: tools/recall_compare (2026-12-24)

Specification `docs/notes/v522_spec.md` (binding) with its four amendments of 2026-12-24, all before any run of the study. First: our filter is a
particle filter again, the grid of v5.17 to v5.21 stands beside it as a numerical reference. Second and third: what does every method do when NOBODY
is told the change points (the new headline), other settings of the paper's detectors, the drift stream MODE0, projected targets, ten particle seeds
of ours. Fourth: the study runs in STAGES, with a rule for its verdict that was fixed before any run. Background: consultations 30, 45, 47 and 50, and
the v5.21 section above for the ensembles. The older question stays: how much of our lead over B-E, C-E and RRA on the historical plant rows is the
filter and its recall, how much is what we are told (change points, prior, noise), and does a better emulator change the gap between the methods?
Descriptive: no pass or fail, the rows were used many times and E was chosen after looking at them, so nothing in it is a confirmation.

calib/, the file in use, `tools/compare_brpc_plantsim.py` (the earlier comparison, "s13") and the other tools/ stay as they are and are only imported;
what the paper's runner needs is replaced at run time. The code was written while v5.21 ran, with A and Ac on the plant's responses and stand-in
networks (training seeds 9450-9459, which learned A's curve + noise) on artificial ones. After v5.21 had been read, its ensembles met the plant's
responses here in one check only (`t_study`: our filter against v5.21's, bit for bit); NO ERROR OF THETA OF A PAPER METHOD WITH E WAS COMPUTED before
the study.

**Commands** (repository root; python = `conda run -n BRPC python`, on the Mac `.venv/Scripts/python`; by hand with OMP_NUM_THREADS=1)

    BRPC_V522_STAGE=1 bash tools/mac/job.sh start v522-1 -- bash figs/recall/logs/s22_v522_run.sh
                                                                                          stage 1: six workers (BRPC_V522_WORKERS), figs/recall/s22/stage1; only
                                                                                          after v5.21's report is there. Read figs/recall/s22/stage1/tables.md
    BRPC_V522_STAGE=2 bash tools/mac/job.sh start v522-2 -- bash figs/recall/logs/s22_v522_run.sh
                                                                                          stage 2, when stage 1 has ended: figs/recall/s22/stage2
    BRPC_V522_DEV="--networks /a/development/folder/of/v5.21 --streams 9600" BRPC_V522_OUT=/some/folder BRPC_V522_WORKERS=2 BRPC_V522_STAGE=1 \
        bash figs/recall/logs/s22_v522_run.sh                                             development with stand-ins and artificial responses
    BRPC_V522_DEV="--plant --methods C-E" BRPC_V522_OUT=/some/folder BRPC_V522_STAGE=3 bash figs/recall/logs/s22_v522_run.sh
                                                                                          development with A and Ac alone on the study's streams
    python -m tools.recall_compare.test_v522 [t_paths ...]                                the checks (BRPC_V522_STANDINS, BRPC_V522_SMOKE, BRPC_V522_SMOKE_PLANT)
    python -m tools.recall_compare.faults_v522 [number ... | from-to]                     faults the checks have to catch

Both kinds of development launch take `--arms`, `--particles N`, `--splits N` and `--methods`, and stage 3 too, the full design below; each stage
writes to `stage<N>` in the folder. The study takes a stage, 1 or 2, and nothing else: seeds, splits, ensembles and configurations follow from it. The
launcher sits in the gitignored figs/: `git add -f figs/recall/logs/s22_v522_run.sh`. The study needs committed files, that launcher and v5.21's
freeze.json and E_*.npz among them.

**Files.** `emulators.py` A, Ac and E for the paper's runner; `streams.py` runs, streams, MODE0, artificial responses; `methods.py` the eight
configurations and the settings of the detectors, noise per batch, projected targets, alarms, comparison with s13; `particles.py` our filter;
`ours.py` flat, veto, free, free-q, the grid beside them, constant theta, replay of alarms; `stages.py` which runs, jobs and configurations a stage
has; `run_v522.py` manifest, guards, jobs, command line; `summary.py` from the records to the numbers and the text, with `scores.py` (scores,
averages, contrasts, the rule, the outcome) and `report.py` (tables.md); `test_v522.py`; `faults_v522.py`.

**Stages** (fourth amendment). In stages 1 and 2 NOBODY is told a change point: ours is free and free-q, the grid beside them, and the paper's methods
run with their own detectors.

| stage | emulators | the paper's methods | runs | jobs | runs of the paper's methods |
| --- | --- | --- | --- | --- | --- |
| 1 | A, Ac | published, prior, prior fixed, prior matched and all other settings of the detectors: 24 configurations | PAPER and MODE0 particle seeds 0-9; P20 and R4 splits 400, 410, 420 | 201 | 888 |
| 2 | A, Ac, ensembles 1, 5, 9, 13, 17 | the first four of these per method: 12 | the same with particle seeds 0-2 | 265 | 882 |
| 3 | A, Ac, all twenty | everything below, change points given too | all below | 1,559 | 7,980 |

Stage 2 runs after stage 1 whatever that shows. Stage 3 is not part of the study: it needs a new amendment that names the cells, and runs in
development launches alone. What follows on given boundaries, matched cells, flat, veto, constant theta, the replay, R20, P4 and the outcome belongs
to it.

**The rule** (fixed before any run). On a stream and under an emulator D = RMSE of theirs - RMSE of free, theirs being the lowest of their
configurations there, paired by run.

    clear for one side     |D| >= 0.05 min, every run has that sign, and |D| >= 2 standard errors over the runs
    level                  |D| <= 0.02 min and 2 standard errors <= 0.05 min            otherwise unclear
    clear overall          PAPER, P20 and R4 give the same verdict under A; under E the mean of the five ensembles gives it too, with at least four of the five on that side;
                           free within 0.02 min of the grid

A's verdicts are stage 1's (ten particle seeds, 24 configurations), E's stage 2's. Before stage 2 the overall verdict is "open". Level on every stream
is no clear result, so "unclear" overall, and the text says that it is this case. PAPER's standard error is particle noise only, and "clear" means
clear on these rows; both stand beside the word. Ac decides nothing: the column Ac - A comes before any sentence. MODE0 has a section of its own and
no verdict.

**The tables.** Whoever is told the change points says so in the name, in every table. On R4 (R20, P4) only the lowest configuration stands beside
free, the others are in one table at the end. The text of stages 1 and 2 has no word on recall: neither filter that ran uses the past.

**Emulators.** A the file in use. E v5.21's twenty ensembles, one by one, by the digests of `figs/recall/s21/freeze.json`. Ac = A at theta clipped to
[1, 30] min, as E clips it; the particles still move where they like. All that the runner knows of the emulator comes from two globals of its module:

    emu       PlantEmulatorNNStd.predict(x [B, 5], theta [N, 1]) -> [B, N]            B-E, C-E, RRA, everywhere
    nn_std    predict_y_s_from_Xfull_s([M, 6])                                       inside emu; and _sim_func_std_np: the types da, bc, paper_pf
              .model, through PlantEmulatorNNStdTorch.predict and .sim_func          the OGP methods (they need a GPU here)

`emulators.installed` replaces the two and the torch class for one run. E's stand-in takes the runner's standardised row back to raw units and
minutes, clips, builds the nine features and averages the five networks in double precision; its numbers are those of
`recall_nine.networks.Emulators.at` bit for bit. While E is installed every evaluation of A's network raises, and is counted, because the runner
catches exceptions in one place; the run stops if there was one. The documented second shape of PlantEmulatorNNStd (one theta per row) cannot be
reached in the runner: its first case catches such a call and gives [B, B]; the replacement does the same. Two savings that change no bit: E keeps the
values of a row under a set of particles (the last 12 sets; a third fewer evaluations for B-E and C-E, a seventh for RRA), and it evaluates 512 rows
at once instead of 4,096 (a fifth faster).

**Runs of the full design.** PAPER with the particle seeds 0-9; R4 and P20 with s13's splits 400, 401, 410, 411, 420, 421; R20 and P4 with 400, 410,
420; particle seed = split id. That is 28 runs per method, configuration and emulator, on 19 streams. MODE0, the paper's drifting mode (mode 0 of the
file, 20 rows, original order, particle seeds 0-9), adds ten: theta moves from row to row, the truth of a batch is the mean theta of its rows, as in
the paper's runner. MIND THE DIFFERENCE FROM v5.21: its R4, R20 and P4 leave out B's calibration rows (R4: 11 batches per visit, 264 in all), s13's
have all rows (12 and 288). Our filter's numbers on these streams are therefore not v5.21's, although the filter is; P20 has the same rows in both.

| cell | boundaries | prior | noise | emulators |
| --- | --- | --- | --- | --- |
| published | detector | [3, 21] | 0.05 | A, Ac, all twenty |
| boundaries | true | [3, 21] | 0.05 | A, Ac, five |
| prior | detector | [1, 30] | 0.05 | A, Ac, five; its alarms go into the replay |
| both | true | [1, 30] | 0.05 | A, Ac, five |
| fixed | true | [1, 30] | 0.10 | A, Ac, five |
| matched | true | [1, 30] | s_t | A, Ac, all twenty |
| prior fixed | detector | [1, 30] | 0.10 | A, Ac, five |
| prior matched | detector | [1, 30] | s_t | A, Ac, five |
| other settings of the detector | detector | [1, 30] | 0.05, some 0.10 or s_t | A (stage 1: A, Ac) |
| on MODE0: published and prior | detector | [3, 21], [1, 30] | 0.05 | A, Ac, five |

The five are the ensembles 1, 5, 9, 13, 17. The settings: C-E warm-up 1; warm-up 1 with threshold 0.10 and kappa 0.10; warm-up 2; warm-up 1 with noise
0.10. B-E lambda 20; margin 0 with cooldown 0; both; both with noise 0.10. B-E and RRA a constant hazard of 0.02 per batch, noise 0.05 and s_t. RRA
with noise 0.10 is the cell "prior fixed". The code's hazard is 1 / (lambda + run length in rows), lambda = 200 as published, so what the second
amendment calls hazard 1/20 is lambda = 20. The runner reads all of this from one dictionary per method; `methods.detector` changes the entries for
one run, and every run checks what its detector really had. With true boundaries C-E's discrepancy and detector change nothing (found in s13): they
are left out there, which gives the same numbers in a tenth of the time.

**Noise per batch.** s_t^2 = max(0.10^2, min over the 1,201 points of SSE_t / N), from the emulator under test: `Shared.s2` of our filter, bit for
bit. The runner reads its noise from one place (`cfg.model.sigma_eps`) whenever it needs it; a subclass of its calibrator sets s_t there before batch
t. Everything follows: particle weights and moves, expert masses, and, set separately, the noise in the exact discrepancy of experts born earlier.
RRA's discrepancy fits a noise of its own, as in the runner.

**Ours: a particle filter.** The model is unchanged: from batch to batch theta takes a Gaussian step q inside the box or, with probability h = 0.02,
is drawn anew from the box; prior of a segment 0.25 U + 0.75 history; veto, fingerprints and selection as before. New is only how 1,024 particles are
drawn (`particles.py`). At every step systematic ancestors, then a fixed share p = 0.25 of the particles, a random subset, is redrawn at stratified
places of the box, one in each of 256 strata; the others take the Gaussian step. Importance weights bring back the model:

    v = h / p = 0.08 for a redrawn particle, (1 - h) / (1 - p) = 1.307 for the others
    evidence of a batch   (1/M) sum v_i L(theta_i), unbiased      weights   proportional to v_i L(theta_i)      smoother   these weights, density of the model (h)

The old filter redrew M h = 20 particles, so after an unmarked change few or none was near the new level. The emulator is evaluated at every particle,
E through the same ensemble as in the paper's runner. Ten particle seeds on PAPER and MODE0, each paired with the paper's methods' run of the same
seed, one on every redraw; the same for all emulators, for true, detected and no boundaries. With p = h it is v5.17's particle arm with its scheme
"redraws", bit for bit.

THE GRID (1,201 points, v5.21's filter as it is, "flat grid" and "veto grid"; the same without boundaries, "free grid" and "free-q grid") runs beside
it with the same segments, noise and selection. It has a table of its own: RMSE of both, their difference, the root mean square distance of the two
trajectories, the difference in the first batch after a change. No gap, step, outcome or gain uses it. Where the RMSE, mean over the runs of a stream,
differ by more than 0.02 min under an emulator, the particle numbers of that law, stream and emulator are not used: "-" there and in everything that
needs them, "not decided" for an outcome, and a sentence in bold. Constant theta stays on the grid: inside a known segment, uniform prior on [1, 30]
at its first batch, then the product of the batches' likelihoods, no recall. Particles and grid stay in [1, 30], so Ac is A for all of them.

**No change point given.** "free": the filter above once over the whole stream, uniform start on [1, 30], no segment, no history, no veto. "free-q":
three of them with q = 0.05, 0.4833 and 2.0 min per batch; the estimate after batch t is the mean of their posterior means with weights exp(sum of
their log one-step evidences up to and with t), nothing forgotten, same s_t for all three. As s_t comes from the responses that evidence is a
pseudo-likelihood score. free-q costs three times free. Beside them the paper's methods with their own detectors. `tables.md` begins with this part
and says what may be said: the arms were chosen after an independent review had looked at the historical rows, with their approximate result known; on
PAPER and P20 the published settings stand against ours directly; on R20, R4 and P4, where the published detector is outside its design, the lowest
configuration alone, the one with the lowest RMSE of all that ran on the stream, chosen on the scored rows and so in favour of the paper's methods.
free uses no history, so nothing of this is evidence for recall. The results are those of the authors' published code: its runner takes the mass of a
new expert from the existing experts' predictive likelihoods, the paper's Eq. 30 from the new expert's own.

By batch since the change (first, second, third, fourth and later; the stream's first segment apart). For every true change: did the method renew
theta in the change batch itself, later in the segment, or never, and the error of the change batch in each case. The methods can restart in the
alarming batch, and then estimate it from the prior and this batch alone.

PROJECTED TARGET: for every level the theta in [1, 30] that minimises the squared error of the emulator under test over all 200 rows of the level. All
scores are given against it too; it is a second yardstick estimated from labelled rows, not a split of the error into shares.

**The replay.** An alarm counts if it renews theta: "full" (B-E, RRA) and "wcusum" (C-E); "delta_only" (B-E renews the discrepancy alone) does not.
The new expert sees the batch of the alarm first, in all three methods, so our new segment begins with that batch. Nothing earlier is corrected. The
errors are taken against the true visits. It is the only arm that asks whether borrowing helps when the changes are found imperfectly (the second
amendment had dropped it, the third brought it back).

**Scores and averages.** Every run is scored alone over all its batches, RMSE per run, then the mean over runs. PAPER and MODE0: particle seeds, then
ensembles; E's run beside A's with the same particle seed; SD and range over the ensembles, and beside them, never mixed in, the SD between particle
seeds inside an ensemble. Other streams: splits, stream seeds, ensembles. The headline streams PAPER, P20 and R4 are never pooled. For M matched and
emulator e:

    whole = M - veto      filter = M - flat      recall = flat - veto      interaction = the gap under E - the gap under A

The way from published to matched is given in both orders of boundaries and prior; what depends on the order ("crossed") belongs to neither.

**The outcome** (stage 3). The specification gives no number that decides between its three sentences; the rule taken here before any result: a
direction ("theirs larger", "ours larger") if the mean interaction and at least 16 of the 20 ensembles have it, otherwise "gains alike". The rule does
not look at the size. The gap to veto holds the filter and recall, so the sentences do not call it recall, and "narrows" or "widens our advantage" is
said only where ours has the smaller error under A and under E.

**Order and guards.** Six parts; a part starts when all jobs of the part before have ended (jobs in stages 1, 2 and 3):

1. ours (26, 12, 38): our filters, the grid beside them, s_t and the projected targets for one run; in stage 3 those with boundaries and constant
   theta too. The jobs of PAPER, and of MODE0, compute the same grid once per particle seed; the summary stops if two of them differ, or if two
   particle seeds have the same estimates.
2. ends (48, 108, 980): published, in stage 3 matched too. A and Ac first, then the ensembles; long jobs first.
3. settings (48, 0, 84): the other settings of the detectors.
4. drift (30, 36, 120): MODE0.
5. cells (48, 108, 336): the other configurations; in stage 3 the replay.
6. summary (1): `summary.json`, then `tables.md`.

Every stage refuses to start until `report.json` and `report.md` of v5.21 are there; it does not open them. Stage 2 starts only when stage 1 is over
beside it, with its text, made by the same code of the runs and on the same streams; A and Ac ran in both, and the summary stops unless every one of
their scores is the same in both. A run stops if it was given true change points without being a cell that is told them, or the other way round, and
if it did not draw with its own particle seed. Every job makes the manifest again (code, launcher, specification, data, s13's records, networks,
versions, constants) and compares. Every run with A that s13 holds is compared with s13 before its job may end. E on the plant's responses needs the
study's freeze record, by digest, at the run itself; a development record is refused. A job that needs some of the twenty hands the filter's guard the
freeze record cut to their networks, names and digests unchanged. The summary makes every stream again, compares digest, truths and runs of every
record with the design, and stops if one is missing. Neither the log nor a job's words hold a result.

**When something changed during a launch.** As for v5.21: restore the file (chmod 644 for a launcher made executable, the old versions for a library),
then the same command; finished jobs stay. THE SUMMARY HAS ITS OWN KEY: scores.py, report.py and summary.py are not in the manifest of the runs, no
job but the summary imports them. After a correction there, committed: delete `summary.json` and `tables.md` of the stage, the same command; no run is
made again. The record (`made_by`) and the last table of the text name the digests of the three files and the commit, and stage 2's text says if stage
1's was made by other code (then make that again too).

**Random numbers.** The runner's own, by the particle seed; the emulator and the noise per batch draw none. Our filter: `particles.key`, one pair per
stream and repetition, the repetition being the particle seed on PAPER and MODE0. Artificial responses: those of `make_real_stream(response="emu")`;
on MODE0 A's curve at every row's own theta + 0.10 e.

**Choices the specification leaves open** (defaults taken before any run of the study; those that belong to the amendments after v5.21 had been read)
1. The rule for the outcome, above.
2. The noise in the exact discrepancy follows s_t too, also for experts born earlier. With a constant 0.10 this is the runner's own option bit for
   bit.
3. Constant theta uses the grid's trapezoid weights for the uniform prior, as flat does; `diag_constant_theta` used equal weights.
4. The replay with Ac's alarms uses A's curves and noise, which are Ac's inside [1, 30]. Constant theta is not replayed.
5. An alarm at batch 0 is the start of the stream.
6. The grid's and constant theta's one run on PAPER stands beside every particle seed. s13's own "ours" was the old particle filter with other random
   numbers; ours equals it up to Monte Carlo noise only.
7. The weight of a particle is that of the component it was drawn from, h / p or (1 - h) / (1 - p), as the amendment says, not the density ratio at
   its place. The start of a segment and the draw from a borrowed prior are the existing ones. The flat and the borrowing filter are replayed at n = 1
   .. 6 with the generator of the batch and go on afterwards, as in v5.17's arm.
8. SDs with n - 1; the SD inside the ensembles pooled as a root mean square.
9. The mass outside [1, 30] is that of the weighted particles after each batch, all experts together.
10. s13's records are not in git; the manifest holds one digest over the folder.
11. Where a difference is exactly 0 (the recall part on PAPER and P20: no level comes back) an ensemble counts neither as above nor as below 0, and
    the label is "gains alike".
12. The limit of 0.02 min is applied per law, stream and emulator, to the replays too; a mean over ensembles is open as soon as one of them is.
13. "All configurations that ran" for the lowest one: those with the method's own detector (stage 1: 24 under A and Ac; stage 2: 12; stage 3: 24 under
    A, 12 otherwise). Those that are told
    the true boundaries are not among them. E's lowest is the one with the lowest mean over the five.
14. The first segment of a stream is a bin of its own by batch since the change ("start"), not n = 1 to 4. The change-batch table pools the changes of
    all runs, because a run may have none of a case. A renewal of B-E's discrepancy alone is no restart of theta.
15. The constant hazard of 0.02 is the runner's own hazard type "constant" with lambda = 50. Everything else stays as published.
16. Projected targets are searched on 0.1 min, then on 0.001 min; Ac's are A's.
17. The table of all configurations gives E over the five and over all it has, so that an endpoint is never read over twenty beside a cell over five.
18. Stage 1 runs the other settings of the detectors with Ac too, because Ac - A is asked for the lowest configuration, which may be one of them.
    MODE0 has the published settings and those with prior [1, 30] in every stage, as the second amendment says.
19. Under E the D of a run is the mean over the five ensembles, and the standard error is that over the runs. An ensemble is on a side by its own mean
    D.

**What the study cannot tell.** One plant, 1,200 rows used many times, one physical stream behind PAPER and redraws of its rows behind the others, a
second one behind MODE0. E was chosen on these rows. RRA's mean of Table 1 is not reproduced by s13 (1.499 against 1.048) and B-E's only in the
median, and the masses of s13's experts are not those of the paper's formulas: `tables.md` says all three first. The twenty ensembles share their
simulator rows; their spread is that of training alone.

**Checks** (`test_v522`, 363 checks with those of three finished development launches, 29 minutes).

- EMULATORS: E in the runner against `Emulators.at` bit for bit and by hand from the networks' weights; clipping; double precision; both shapes; the
  torch class with its gradient; the cache; everything back in place after a run.
- PATHS: every use of the runner's emulator in the text of `run_plantSim`, all holders of A's network in the process, and B-E, C-E, RRA, DA, BC and
  the paper's particle filter run with E under a counter on A's networks: no call; a call that is swallowed stops the run.
- MODE0: C-E as published on it through the harness is the runner's own run of mode 0, bit for bit.
- NOISE: s_t against our filter's; every update of every particle filter in short runs of all three methods has the batch's s_t, and its log
  likelihoods and weights are recomputed by hand.
- THE DETECTORS' SETTINGS: written out a second time from the specification and compared with what each run's detector had; the hazard at every call
  inside the runner against 1 / (lambda + rows) or 0.02.
- S13: C-E and B-E in full runs, value by value; a change in the last digit is noticed.
- REPLAY: at every alarm the particles are new and the alarm's batch is the first they see. Change batches by hand.
- OUR FILTER: one step from 64 weighted particles against the grid's transition, 20,000 times; the evidence, flat and borrowing, over an unmarked jump
  against the grid's exact value, 6,000 times (1.002 +- 0.004 and 0.996 +- 0.004 of it); the smoothed laws against the grid's; with p = h v5.17's arm
  bit for bit at 288 queries and 276 stored laws; four repetitions under true, late and missed boundaries, with A and with an ensemble: 0.03 min (root
  mean square) from the grid's estimates, their mean as near to it as Monte Carlo error alone allows, a stream's RMSE within 0.008 min of the grid's.
  Redraws of h alone are 0.086 min away under missed boundaries.
- FREE AND FREE-Q: the grid by hand in minutes with dense matrices, estimates, weights and evidence; particles 0.01 min from it, their log evidence of
  a batch within 0.6 at the changes too; with A on the plant the grid gives the independent review's numbers, from other code: PAPER 0.695 and 0.692,
  MODE0 0.872 and 0.769.
- THE GRID AND CONSTANT THETA: v5.21's filter bit for bit; constant theta by hand, and outside the tests on all 30 redraws of s13: 0.741 min on R4 and
  0.627 on P20, consultation 31's numbers.
- E ON THE PLANT (`t_study`): the study's own launch loads the twenty ensembles; on the grid flat, veto, noise and firing with two of them on s13's
  PAPER, P20 and R4 are those of `recall_refit.filters.record` with the networks as `recall_nine` loads them, bit for bit (4,896 values; once outside
  the tests for all twenty on the same three streams), and the particles keep to that grid. No error of theta is computed.
- SCORES, projected targets, contrasts, both orders, the best setting, the limit of 0.02 min and the report by loops on made-up tables; the grid
  changes nothing but its own table.
- THE RUNNER: a small launch job by job, spoiled records one after the other, a summary from made-up records of a design with several particle seeds
  and splits, the launcher with a stand-in python. The summaries of a finished development launch of stages 1 and 2 were recomputed from the records
  by a script that shares no code with the package, the rule and the verdicts included: 21,031 numbers, none different; the launch had been killed
  once and resumed.
- THE STAGES: jobs, runs and configurations of both written out a second time from the amendment; the rule on examples made by hand (clear, level,
  unclear, streams that disagree, a stream that is missing, a filter too far from the grid); stage 2 beside no stage 1, an unfinished one, one on
  other streams; a record that differs from stage 1's in the ninth digit; the summary made again by other code while the runs' manifest stays; that no
  job of a run imports the summary's files.
- THE TEXT of both stages on made-up numbers: Ac - A before any sentence, no word on recall, every arm that is told the change points marked in every
  table, on R4 the lowest configuration alone beside free.
- CHANGE POINTS AND SEEDS OF A RUN: a run with its own detector that was given the true changes, a cell that is told them and misses one or restarts
  elsewhere, another particle seed: each stops at the job.
- FAULTS: `faults_v522` changes a copy of the package, the launcher or the specification in 321 ways; every fault made a check fail or stopped the
  code by its own words.
- S13 AGAIN: theta, SD and alarms of A's runs against the saved ones. All 420 runs that s13 holds (28 per method, five cells) with the code before the
  amendments: 117,620 values (B-E 39,383, C-E 39,158, RRA 39,079). With the code before the stages C-E again in full (39,158), B-E and RRA on particle
  seed 0 of PAPER with all five cells (1,257) and B-E with prior [1, 30] on eleven more runs of PAPER, P20, R20 and R4 (2,876). After the stages,
  which added to `methods.py` the check of a run's change points and seed: C-E on the study's three runs of P20, 741 values. None differs. The cells
  matched, prior fixed and prior matched, the settings and MODE0 have no counterpart in s13.
- THE SETTINGS OF C-E AND B-E against the independent review's 120 runs with other code (RMSE and RMSE of the change batch): the same to 1e-14. RRA's,
  and the constant hazard, were not in that review.
- PARTICLES AGAINST THE GRID with A on all 38 runs of the study: the mean RMSE of flat, veto, free, free-q and of the replays with C-E's alarms differ
  by at most 0.0055 min on every stream (limit 0.02), those of the first batch after a change by at most 0.011.

**Time.** Seconds per run on the Mac (8 cores, 6 of them fast) beside other processes. A: medians of the reproduction over all runs of the arm for the
five cells that s13 holds; the two "prior" cells with other noise by their ratio to "prior" in the last development launches. E: A's plus the extra
time of E in the development launches (measured on PAPER and either R4 or R20; the other streams taken as the nearest of these). Smallest to largest
of the eight cells:

| | PAPER, A / E | P20, A / E | R4, A / E | R20, A / E | P4, A / E | MODE0, A / E |
| --- | --- | --- | --- | --- | --- | --- |
| RRA | 50-57 / 108-182 | 57-66 / 119-190 | 133-165 / 193-289 | 28-37 / 85-162 | 196-264 / 286-371 | 23 / 78 |
| B-E | 28-38 / 60-86 | 27-39 / 60-86 | 44-60 / 78-103 | 20-27 / 50-80 | 53-87 / 87-129 | 15 / 35 |
| C-E, its detector | 12 / 18-25 | 12 / 18-26 | 7 / 19-21 | 8 / 13-21 | 10 / 21-24 | 6 / 14-15 |
| C-E, true boundaries | 1 / 7 | 1 / 7 | 1 / 7-8 | 1 / 7 | 2 / 7-8 | - |

Ours, PAPER, A / E per ensemble: flat and veto together 3 / 24, free 0.7 / 6.6, free-q 2 / 20; the grid 0.1; about 3 s per ensemble for its curves and
2.6 for its projected targets. About 5 s of start per job. Processor time and time with six workers, when nothing else runs and the machine does not
sleep:

| | processor hours | of these RRA, B-E, C-E, ours | six workers |
| --- | --- | --- | --- |
| stage 1 | 8.2 | 4.0, 3.2, 0.9, 0.1 | 1.4 hours |
| stage 2 | 18.1 | 11.2, 4.9, 1.5, 0.6 | 3.0 hours |
| the full design | 185 | 112, 48, 9, 8 (starts and replays 7) | 31 hours |

The longest job takes 14 minutes. RRA's time is the fit of its Gaussian process, which cannot be made faster with the same numbers. Memory up to 1.3
GB per worker.
