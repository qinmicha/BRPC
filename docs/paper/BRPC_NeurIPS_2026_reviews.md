# NeurIPS 2026 BRPC Reviews

## Reviewer PdbZ

Summary:
The authors propose the Bayesian Recursive Projected Calibration as a method to address model calibration and discrepancy analysis with uncertainty, together with a way to handle regime changes via restarts. They specifically are interested in models with abrupt changes in behavior making classical methods (filtering under stationary assumptions) less accurate. The paper includes a lot of setup for the construction, with most experimental evidence given in the appendices. Together with the long appendix, the paper provides a method that seems to work well but may face significant difficulties with high-dimensional real-world systems. The authors present the methods clearly and manage to tell a compelling story.

Contribution Type: General: Most submissions will fall into this type.
Strengths And Weaknesses:
I have no complaints regarding quality or clarity. The writing is straightforward and readable. The paper uses good notation for the concepts and mostly presents minor advances to existing concepts to present a generally compelling algorithmic way for parameter and discrepancy estimation for nonstationary systems under drift / regime change.

I was not convinced about why the authors disentangled learning of \theta_t and \delta_t as a starting point. I would agree to a computational argument, especially if it was backed by experiments. Then again, for computational systems integrating multiple algorithms and techniques, it is fair that some design choices emerge from purely practical considerations. The discussion could be strengthened in this regard.

The work has potential to be quite significant, especially if the authors can convincingly provide a blueprint for scaling the algorithms to larger systems. The performance numbers in the appendices suggest changes to core algorithms are needed to make this happen.

The authors list a number of papers on which the present work builds, and I appreciated that they did not try to reinvent the wheel everywhere. As far as I know, the presented developments are original.

Quality: 4: excellent
Clarity: 3: good
Significance: 3: good
Originality: 3: good
Questions:
1 .As described in start of 4, the roles of \theta_t and \delta_t are separated, in order to avoid confounding. However, the separation appears artificial in the construction. Even if the \delta_t is calculated by conditioning on \theta_t, there is still an underlying joint distribution that governs the joint behavior. In that sense the sequential nature of inference seems to be more an algorithmic choice than a true separation. A clarification would be appreciated.

What is the role of the discrepancy model for the posterior update? It seems that none. How does this affect scenarios that are borderline between drift and regime shift?

The authors state Digital Twins as motivational context. Digital twins imply bidirectional flow of information between the digital and physical systems. I only see one direction in this paper. In order to make the DT connection stronger, and the paper more interesting to that audience, the discussion should be expanded.

The authors discuss multiple restart mechanisms, but no guiding principles for selecting the mechanisms.

Scalability is discussed only in appendices, that reveal that the proposed methods are two orders of magnitude slower than, for example, EnKF. The main paper should honestly discuss this in some detail, including implications for future work to scale up to high-dimensional systems.

Limitations:
The scalability of the methods to higher dimensional systems should be addressed more explicitly in the main paper. The restart mechanisms read as a list of methods with weak unified narrative. The changes don't need to be major, but even with length limitations, I would have liked to see more experimental results in the main paper, whereas some of the preceding discussion could have been more cursory.

Rating: 5: Accept: Technically solid paper, with high potential value on at least one sub-area of AI or moderate-to-high impact on more than one area of AI, with good-to-excellent evaluation, resources, reproducibility, and no unaddressed ethical considerations.
Confidence: 4: You are confident in your assessment, but not absolutely certain. It is unlikely, but not impossible, that you did not understand some parts of the submission or that you are unfamiliar with some pieces of related work.
Ethical Concerns: NO or VERY MINOR ethics concerns only
Paper Formatting Concerns:
Formatting is ok.

Code Of Conduct Acknowledgement: Yes
Responsible Reviewing Acknowledgement: Yes

---

## Reviewer z7XS

Official Review of Submission28413 by Reviewer z7XS
Official Reviewby Reviewer z7XS25 Jun 2026, 05:23 (modified: 23 Jul 2026, 09:33)Program Chairs, Senior Area Chairs, Area Chairs, Reviewers Submitted, Authors, Reviewer z7XSRevisions
Summary:
This paper proposes Bayesian Recursive Projected Calibration (BRPC), an online Bayesian calibration framework for computer simulators / digital twins under gradual drift and abrupt regime changes. The method extends projected calibration to streaming settings by first updating calibration parameters using a discrepancy-free likelihood, and then updating a Gaussian-process-style discrepancy model on the remaining residuals. To handle abrupt changes, the paper introduces restart mechanisms based on BOCPD-style multiple experts, CUSUM-style predictive-loss monitoring, and a residual re-anchoring variant. Experiments on synthetic and plant-simulation benchmarks show that BRPC variants improve over sliding-window Bayesian calibration and a data-assimilation baseline.

Contribution Type: General: Most submissions will fall into this type.
Strengths And Weaknesses:
Strengths

The problem is well motivated. Online calibration under nonstationarity is important for digital twins, and the paper clearly explains why offline calibration or fixed-window recalibration may be insufficient.

The framework is coherent. The two-stage update, first anchoring the simulator parameters, then learning discrepancy conditionally, preserves the motivation of projected calibration while making it usable in a streaming setting.

The empirical results are encouraging within the paper’s scope. The BRPC variants consistently improve over the reported baselines, and the different restart variants show interpretable trade-offs.

Weaknesses

I am not deeply familiar with the Bayesian calibration literature, so my assessment may miss some field-specific context. From a broader ML perspective, the novelty seems somewhat compositional: projected calibration, particle filtering, GP discrepancy modeling, BOCPD/CUSUM restart, and recursive Bayesian updates are all existing ingredients.

The baseline set is somewhat narrow. BC(80) and DA are relevant, but stronger online calibration baselines, different window sizes, or forgetting-factor / discounted Bayesian calibration would make the comparison more convincing.

The plant-simulation benchmark is useful, but the paper still lacks a real deployed digital-twin case or a larger high-dimensional simulator study. This leaves some uncertainty about practical scalability and impact.

Quality: 3: good
Clarity: 3: good
Significance: 3: good
Originality: 3: good
Questions:
Could the authors compare with or discuss additional online calibration baselines, such as multiple sliding-window sizes, discounted Bayesian calibration, or BOCPD combined with a simpler calibration model?
How sensitive are the restart results to hazard rates, CUSUM thresholds, drift allowance, and window size? A practical tuning discussion would be helpful.
When should practitioners prefer B-BRPC, C-BRPC, or B-BRPC-RRA? A clearer recommendation would improve usability.
How does the method scale with higher-dimensional inputs/outputs or more complex discrepancy models? I do not necessarily expect additional experiments, but a brief discussion of possible scaling strategies, approximation choices, or computational bottlenecks would make the practical scope of the method clearer.
Limitations:
yes

Rating: 4: Borderline accept: Technically solid paper where reasons to accept outweigh reasons to reject, e.g., limited evaluation. Please use sparingly.
Confidence: 2: You are willing to defend your assessment, but it is quite likely that you did not understand the central parts of the submission or that you are unfamiliar with some pieces of related work. Math/other details were not carefully checked.
Ethical Concerns: NO or VERY MINOR ethics concerns only
Paper Formatting Concerns:
no

Code Of Conduct Acknowledgement: Yes
Responsible Reviewing Acknowledgement: Yes

---

## Reviewer 2PbJ

Official Review of Submission28413 by Reviewer 2PbJ
Official Reviewby Reviewer 2PbJ18 Jun 2026, 11:32 (modified: 23 Jul 2026, 09:33)Program Chairs, Senior Area Chairs, Area Chairs, Reviewers Submitted, Authors, Reviewer 2PbJRevisions
Summary:
The paper proposes BRPC an online Bayesian calibration framework for streaming computer-model or digital-twin data under nonstationarity. It extends projected calibration to a sequential setting by updating the calibration-parameter posterior using a discrepancy-free projected likelihood, and updating a Gaussian-process discrepancy model conditionally on the calibrated parameter estimate. This is intended to preserve identifiability of projected calibration while allowing adaptation as the physical system evolves.

The paper further augments BRPC with restart mechanisms to handle abrupt regime changes and gradual drift. It considers BOCPD-style multi-expert restarts, a CUSUM-style score-based restart rule, and a residual re-anchoring variant that refits the discrepancy model using data from the current segment. The authors provide theoretical analysis for the recursive updates and for aspects of the restart behavior, including a tracking-style bound for the discrepancy update and diagnostic results explaining how discrepancy learning affects restart evidence. Experiments on synthetic and plant-simulation benchmarks compare the proposed variants against sliding-window Bayesian calibration and data-assimilation baselines, showing improved calibration and predictive performance across drifting, sudden-change, and mixed nonstationary scenarios.

Contribution Type: General: Most submissions will fall into this type.
Strengths And Weaknesses:
Bibliography [1] Kennedy and O'Hagan, Bayesian calibration of computer models, 2001. [2] Tuo and Wu, Efficient calibration for imperfect computer models, 2015. [3] Xie and Xu, Bayesian projected calibration of computer models, 2021.
[4] Ward et al., Continuous calibration of a digital twin: comparison of particle filter and Bayesian calibration approaches, 2021. [5] Adams and MacKay, Bayesian online changepoint detection, 2007. [6] Xie, Moustakides, and Xie, Window-limited CUSUM for sequential change detection, 2023.

Strengths.

The paper targets an important and well-motivated gap between Bayesian calibration and streaming digital-twin settings. Classical Bayesian calibration with discrepancy [1] is typically offline and can suffer from parameter--discrepancy confounding, while continuous calibration/data-assimilation approaches such as [4] are naturally online but do not directly enforce a projected calibration target. The paper's main contribution is to combine the identifiability motivation of projected calibration [2,3] with online recursive updating.

The core algorithmic decomposition is conceptually clean. The method first updates the calibration parameter using a discrepancy-free projected likelihood, and then updates the discrepancy conditionally on the calibrated parameter posterior. This matches the projected-calibration objective

and gives a clear separation between the simulator-alignment step and the bias-learning step. This separation is the most distinctive part of the paper relative to generic filtering or data-assimilation methods.

The recursive updates are mathematically transparent and mostly well justified. The KL-regularized parameter update has the expected tilted-posterior form
and the discrepancy update reduces to a tempered linear-Gaussian information-form update. These derivations are not surprising, but they make the method easy to inspect and implement.

The empirical results support the practical value of combining online projected calibration with restart mechanisms. In Table 1, the BRPC variants substantially improve both parameter RMSE and response RMSE over the sliding-window Bayesian calibration and data-assimilation baselines across synthetic and plant-simulation benchmarks. The restart diagnostics also reveal meaningful differences among variants: B-BRPC tends to obtain high recall but many restarts, C-BRPC is more conservative, and B-BRPC-RRA performs especially well in jump-dominated scenarios.

Weaknesses.

The theoretical guarantees are weaker than the paper's claim. The main tracking result controls the discrepancy mean conditional on the residual sequence, rather than proving joint tracking of the calibration parameter and discrepancy. In particular, the result bounds

but the residuals 
 depend on the parameter particles produced by the projected update. Thus, particle degeneracy, transition-kernel misspecification, or poor design coverage can still bias the residual sequence, and the theorem does not by itself establish full BRPC consistency or identifiability under nonstationarity.

The novelty is somewhat compositional. Projected calibration comes from [2,3], recursive particle/filtering ideas are standard in online calibration [4], and BOCPD/CUSUM-style restarts are from [5,6]. The new contribution is mainly the calibration-specific coupling of these components. The paper would be stronger if it emphasized this synthesis as the core novelty, rather than presenting the individual update and restart ingredients as new.

The baseline set does not fully isolate the source of the empirical gains. The paper compares mainly against sliding-window Bayesian calibration and a data-assimilation baseline, but stronger experiments are needed to determine whether the gains come from projected calibration, discrepancy modeling, or simply from resetting memory. Important missing comparisons include projected calibration with oracle changepoint segments, projected calibration with detected resets, BOCPD plus static Bayesian projected calibration, and an online filtering baseline with an explicit discrepancy state.

The restart mechanisms need clearer interpretation and stronger calibration. In the drifting scenarios, the proposed methods still produce many restarts even though there are no annotated abrupt changepoints. This may be useful as adaptive memory control, but then the restart count is not purely a changepoint-detection metric. The paper should distinguish false changepoint alarms from beneficial memory resets, and should report sensitivity to the restart hazard, CUSUM threshold, likelihood tempering, and GP discrepancy hyperparameters in the main text.

Quality: 3: good
Clarity: 3: good
Significance: 3: good
Originality: 3: good
Questions:
The most important weaknesses to address are the missing baselines and the scope of the theoretical claims. I could change the rating if the rebuttal shows that the empirical gains are not simply due to restart/resetting or stronger tuning. Adding a real physical digital-twin benchmark or proving full joint tracking of 
 and 
, are probably not easily fixable during rebuttal; for those, a precise limitation statement would still help. (In general the weaknesses section has more details, please refer to it if some question is not clear)

Can you add or report a projected-calibration-with-restarts baseline? For example, Bayesian projected calibration run on detected segments, oracle segments, or BOCPD/CUSUM-reset segments would help determine whether BRPC improves over a simpler "projected calibration + reset" strategy.

Can you add an online discrepancy-aware filtering baseline? A comparison against a particle/filtering method with an explicit GP discrepancy state, but without the projected update, would help isolate whether the gains come from projected identifiability rather than from online discrepancy modeling alone.

Can you clarify the exact scope of the tracking theorem? My understanding is that the theorem controls the discrepancy update conditional on the residual sequence, but does not prove joint tracking or identifiability of the full BRPC system. Please state whether this interpretation is correct and, if so, make this limitation explicit.

How sensitive are the main results to restart and discrepancy hyperparameters? A compact sensitivity table or plot for the restart hazard/threshold, likelihood tempering parameters 
, transition noise, and GP kernel hyperparameters would help assess robustness.

How should restarts in purely drifting scenarios be interpreted? The reported drifting settings still show multiple restarts despite no annotated abrupt changepoints. Are these false alarms, useful adaptive memory resets, or artifacts of the detector? Clarifying this distinction would make the restart metrics easier to interpret.

Limitations:
No. The authors do include a limitations section and are reasonably upfront about several important issues, including particle degeneracy, sensitivity to transition kernels and restart tuning, approximate discrepancy representations, and scaling to high-dimensional digital-twin systems. However, I do not think the limitations are fully addressed in the main paper.

I would encourage the authors to make the following limitations more explicit in the main text unless addressed during the rebuttal of course:

The tracking guarantee is conditional on the residual sequence and does not establish joint tracking or identifiability of the full BRPC system over both 
 and 
.

The method appears sensitive to transition noise, likelihood tempering, GP hyperparameters, restart hazards, and CUSUM thresholds. These choices are central to performance and should be discussed more directly.

Interpretation of restarts. In drifting settings, the method still triggers several restarts. The paper should clarify whether these should be viewed as false changepoint detections, useful adaptive memory resets, or both.

Empirical scope. The experiments are synthetic and simulation-based. This is acceptable, but the paper should avoid implying validation on deployed digital twins unless real physical-system evidence is provided.

Rating: 3: Borderline reject: Technically solid paper where reasons to reject, e.g., limited evaluation, outweigh reasons to accept, e.g., good evaluation. Please use sparingly.
Confidence: 4: You are confident in your assessment, but not absolutely certain. It is unlikely, but not impossible, that you did not understand some parts of the submission or that you are unfamiliar with some pieces of related work.
Ethical Concerns: NO or VERY MINOR ethics concerns only
Paper Formatting Concerns:
none

Code Of Conduct Acknowledgement: Yes
Responsible Reviewing Acknowledgement: Yes
