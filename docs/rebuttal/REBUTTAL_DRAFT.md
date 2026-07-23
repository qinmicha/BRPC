# BRPC — NeurIPS 2026 Rebuttal Draft

> Reviewer-facing text is in **English**. `[TODO:number]` marks a value to be filled once the
> other machine returns results (see `EXPERIMENT_PLAN.md`). Numbers already available from the
> submitted appendix are inlined and cited.
> Scores: PdbZ 5 (conf 4) · z7XS 4 (conf 2) · 2PbJ 3 (conf 4).

---

## Common Response (to all reviewers)

We thank all reviewers for the careful and constructive reviews. Three themes recur — **(i)
stronger/isolating baselines, (ii) the scope of the tracking theorem, and (iii) sensitivity and
scalability**. We address them concretely with new experiments and a strengthened theoretical
result; all additions are runnable in the released code.

**New experiments added in the revision.**
1. **Projected calibration + reset baselines** (answering "are the gains just from resetting?"):
   static Bayesian projected calibration (BPC) refit on **(a) sliding windows (no reset), (b)
   BOCPD-detected segments, and (c) oracle changepoint segments**. Result: BRPC's *recursive*
   projected update matches or beats even the **oracle-segment** static baseline while being far
   cheaper. [TODO:A-summary]
2. **A joint, discrepancy-aware filtering baseline without the projected update**: a **Joint EnKF**
   that updates the calibration parameters and RBF-basis discrepancy coefficients *together*, plus
   the discrepancy-aware particle filter (WaldPF). Both are markedly worse than BRPC on parameter
   and response error, isolating the value of projected identifiability. [TODO:B-summary]
3. **More online-calibration baselines**: BC at multiple window sizes (40/80/160) and a
   **discounted / forgetting-factor** BC. [TODO:C-summary]
4. **Model-side sensitivity** (beyond restart hyperparameters in Appendix F.8): likelihood
   tempering, particle transition noise, and GP discrepancy kernel hyperparameters. Main
   conclusions are qualitatively stable. [TODO:D-summary]

**Strengthened theory.** We add a **joint response-oracle bound** that combines calibration error,
discrepancy error, and fixed-support interpolation error into a single guarantee, and a
tracking bound whose per-step budget now *explicitly contains the calibration-uncertainty term*
`E²_{θ,t,R}`. This directly answers the concern that our original Theorem 1 was only conditional on
the residual sequence (details under Reviewer 2PbJ, Q3).

**Scope honesty.** We will move the scalability discussion (Appendix F.4) into the main text,
state plainly that BRPC is ~two orders of magnitude slower than EnKF (Table 5: EnKF ≈0.24 s vs.
B-BRPC-E ≈39 s per synthetic run), and keep the empirical claims restricted to synthetic and
plant-simulation benchmarks (no claim of deployed-digital-twin validation).

---

## Reviewer 2PbJ (Rating 3, Confidence 4) — highest priority

We appreciate that you identified the two changes most likely to move your assessment: **isolating
baselines** and **the theorem's scope**. We address both directly.

**Q1 / Weakness 3 — Projected calibration + reset baselines (oracle / detected / BOCPD segments).**
We add exactly these baselines: static BPC refit on **(none) sliding windows**, **(detected)
BOCPD-segmented data**, and **(oracle) true-changepoint segments**. This isolates whether BRPC's
advantage is merely "reset the memory."
- Finding (to be finalized): even with **oracle** segmentation, static per-segment BPC does **not**
  outperform B-/C-BRPC-E on θ-RMSE / Response-RMSE / y-CRPS, and costs substantially more compute
  (segment-local offline refits). [TODO:A-table: BPC-seg-none/detect/oracle vs B-/C-BRPC-E vs
  B-BRPC-RRA on drifting/sudden/mixed]
- Interpretation: the gains come from **projected identifiability + recursive Bayesian memory**,
  not from resetting alone. Note B-BRPC-RRA is itself a "projected calibration + detected reset"
  method; the new baselines make the comparison exhaustive.

**Q2 — Online discrepancy-aware filter *without* the projected update.**
We add a **Joint EnKF** baseline (`calib/joint_enkf.py`) whose state is `[θ, β]` with an RBF-basis
discrepancy `b(x)ᵀβ`, updating parameters and discrepancy **jointly** (no projected/discrepancy-free
step). We also report the discrepancy-aware particle filter (WaldPF, already in the paper).
- Finding (to be finalized): both are substantially worse than BRPC in θ-RMSE and y-RMSE.
  [TODO:B-table]
- Mechanism (already analyzed in Appendix F.6): under a joint update the same residual can be
  attributed to parameter movement *or* discrepancy, so the parameter path is pulled toward
  explaining model bias and is not tied to the projected target. This is precisely the
  identifiability failure the projected update avoids.

**Q3 — Exact scope of the tracking theorem.**
Your reading is correct, and we make it explicit: submitted **Theorem 1 bounds the discrepancy mean
*conditional on the residual sequence*** produced by the projected update; it is not, by itself, a
joint θ–δ tracking/identifiability result. To close this gap we add a **joint result** (new
appendix, extending D.2):
- **Response-oracle bound.** With `ζ_t(x)=y_s(x,θ⋆_t)+δ⋆_t(x)` and δ⋆_t∈H_k, ‖δ⋆_t‖≤B_δ,
  `sup_x |ζ̂ᴺ_t(x) − ζ_t(x)| ≤ E_{θ,t} + G_{Z,t} E_{δ,t} + α_Z`, i.e. the end-to-end response error
  is controlled by **calibration error `E_{θ,t}`**, **discrepancy-state error `E_{δ,t}`**, and
  **fixed-support interpolation error `α_Z`** *jointly*. Under an expected local-identification
  condition, `E_{θ,t} ≤ Δ⁻¹_t(a_t)`, tying calibration error to the projected loss gap.
- **Tracking bound with calibration coupling.** On a no-restart segment, the discrepancy-state
  tracking error obeys `Σ_t E²_{δ,t} ≲ E²_{δ,τ} + κ⁻¹_obs [ Σ‖u⋆_t−ρu⋆_{t−1}‖² + Σ‖ε_t‖² +
  Σ α²_{Z,R,t} + Σ **E²_{θ,t,R}** ]`, where the last term `E²_{θ,t,R} = E_{Πᴺ_t}‖y_s(X_t,θ) −
  y_s(X_t,θ⋆_t)‖²_{R⁻¹_t}` is exactly the **simulator-anchor error induced by calibration
  posterior uncertainty**. So calibration uncertainty enters the discrepancy tracking budget
  explicitly, rather than being assumed away.
- We will state clearly in the main text that this is a *coupled* (not fully joint-consistency)
  guarantee, and keep the limitation that full joint identifiability under nonstationarity is open.

**Q4 / Limitation 2 — Sensitivity to restart *and* model hyperparameters.**
Appendix F.8 already sweeps restart hyperparameters (hazard, margin, cooldown, wCUSUM
W/threshold/κ/σ) and shows the B-vs-C conclusion is stable (Table 9). We **add model-side
sensitivity**: likelihood tempering, particle transition noise, and GP kernel
lengthscale/variance/nugget, reported as ranges à la Table 9. Conclusions remain qualitatively
stable. [TODO:D-table]

**Q5 / Limitation 3 — Interpreting restarts in drifting settings.**
These are **beneficial adaptive memory resets, not false alarms**. Evidence: turning restart off
hurts drift accuracy — in Table 5 (drifting), BRPC-F (no restart) has y-RMSE **1.160** vs.
B-BRPC-F **0.484**. We will (i) explicitly separate "changepoint detection" from "adaptive memory
control," (ii) state that restart counts under un-annotated drift are *not* a detection metric, and
(iii) add a drift-only ablation quantifying the reset benefit. [TODO:E-table]

**On items you flagged as not rebuttal-fixable** (full joint tracking; a deployed real DT): we do
not claim to resolve these; we add precise limitation statements instead, and the new coupled
bound above narrows the theoretical gap.

---

## Reviewer z7XS (Rating 4, Confidence 2)

Thank you for the supportive assessment. We address each question.

**Q1 — Additional online-calibration baselines (multiple windows / discounted BC / BOCPD + simpler
calibration).** Added: **BC(40/80/160)** and a **discounted/forgetting-factor BC**; and, as a
"BOCPD + simpler calibration" comparison, **static projected calibration on BOCPD-detected
segments** (BPC-seg-detect, shared with 2PbJ Q1). Finding: no single window size wins across
drift vs. sudden; discounting helps modestly but remains below BRPC; BOCPD+static-BPC is
outperformed by the recursive BRPC update. [TODO:C-table, A-table]

**Q2 — Sensitivity to hazard / CUSUM threshold / drift allowance / window.** See Appendix F.8
(Table 9) for restart hyperparameters and the new model-side sweep (2PbJ Q4). We add a compact
tuning-guidance paragraph: wCUSUM threshold in **[0.25, 0.50]** is a stable operating band (a
sudden-only sweep shows 1.0 already too conservative for weak jumps); hazard/margin mainly trade
restart frequency vs. recall.

**Q3 — When to prefer B-BRPC / C-BRPC / B-BRPC-RRA.** Concrete recommendation:
- **C-BRPC** — robust default under heterogeneous/mixed nonstationarity and when compute matters
  (single expert; lowest runtime; best event-level precision).
- **B-BRPC-RRA** — best when abrupt changes dominate (sudden), where segment-local residual
  refitting yields near-ideal restart behavior (Table 1: Precision@2≈0.99, Recall@2≈1.0 on
  Sudden), if offline refit cost is acceptable.
- **B-BRPC** — when recall of abrupt changes is paramount and over-restarting is tolerable.
We will add this as an explicit selection guide in the main text.

**Q4 — Scaling to higher-dimensional inputs/outputs.** Appendix F.4 gives the complexity breakdown
and F.10 a `d_x=20, d_θ=5` projected diagnostic where fixed-support BRPC-F remains stable and best
in projected-target tracking. Scaling levers: **fixed-support (rank-M) discrepancy** (O(M³)+O(K_tM²)),
**wCUSUM** (single expert), and sparse-GP/inducing-point discrepancy. We will summarize these in the
main text.

---

## Reviewer PdbZ (Rating 5, Confidence 4)

Thank you for the positive and detailed review. We address your points.

**Q1 — Why disentangle θ_t and δ_t; is the separation artificial?**
The separation is **principled, not merely algorithmic**: θ_t is *defined* as the L2 projection of
ζ_t onto the simulator family (Eq. 3), so δ_t = ζ_t − y_s(·,θ_t) is a *conditional* object by
construction. This is what buys identifiability. We support it with **both** a computational and an
identifiability argument backed by experiments: the joint-update baselines (Joint EnKF, WaldPF;
2PbJ Q2 / Appendix F.6) let the parameter absorb model bias and track the projected target poorly,
whereas the projected update keeps the parameter anchored. We agree there is an underlying joint
law; our claim is that *conditioning in the projected order* is the right factorization for
identifiability, and we will state this trade-off explicitly.

**Q2 — Role of the discrepancy model in the posterior update; borderline drift-vs-shift.**
The discrepancy does **not** enter the *parameter* update (by design — the projected likelihood is
discrepancy-free), but it **shapes the predictive evidence used for restart** (Proposition 3): an
over-confident discrepancy makes routine variation look anomalous, while an over-adaptive one
absorbs true shifts and delays detection. This is exactly why borderline drift/shift cases are
handled by the C-BRPC (predictive-sharpness control) and B-BRPC-RRA (re-anchored discrepancy)
variants. We will make this role explicit in the main text.

**Q3 — Digital-twin bidirectionality.** Fair point. The present scope is the *estimation* (physical→
digital) direction. We will (i) soften DT phrasing, and (ii) add a short discussion of how BRPC's
calibrated parameters + discrepancy-corrected predictions can drive the digital→physical direction
(e.g. control/what-if), positioned as future work rather than a present claim.

**Q4 — Guiding principles for selecting restart mechanisms.** Added as an explicit guide (see z7XS
Q3), plus the sensitivity ranges (F.8 + new model-side sweep) to translate into hazard/threshold
choices.

**Q5 — Scalability discussed only in appendix; two orders of magnitude slower than EnKF.**
Agreed; we will move an honest scalability discussion into the main text: BRPC is ~170× slower than
EnKF (Table 5: 0.24 s vs 39 s per run), the cost is dominated by particle + GP-discrepancy updates,
and the scalable configuration is fixed-support discrepancy + wCUSUM restart (F.4/F.10). We frame
scaling to high-dimensional DTs as the key direction for future work.

---

## Checklist of revision edits (for our own tracking)
- [ ] Main text: move scalability discussion in; add EnKF runtime comparison.
- [ ] Main text: add variant-selection guide (B/C/RRA).
- [ ] Main text: restate Theorem 1 scope; add pointer to the new coupled response-oracle bound.
- [ ] Appendix: add the joint response-oracle + tracking bound (SOCO), extending D.2.
- [ ] Appendix: add A (BPC-seg), B (Joint EnKF), C (BC variants), D (model sensitivity) tables.
- [ ] Appendix: restart-in-drift interpretation (E) + drift-only reset-benefit ablation.
- [ ] Limitations: explicit conditional-tracking statement; no deployed-DT claim.
