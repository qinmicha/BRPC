# Public test beds for online calibration with returning regimes

2026-12-31. How I know each thing: **[R]** I read the text of the paper; **[P]** I read the page or code through a fetch tool that summarises, so check details before citing; **[S]** search result only; **[C]** I computed it (one niced process, seconds; scripts in `/private/tmp/claude-501/s/202570774666/scratchpad/check/`). No data set was downloaded.

## 1. Recommendation

| Role | Test bed | Why |
|---|---|---|
| Real data | **Causal Chambers wind tunnel**, file `wt_walks_v1`, experiment `regime_jumps_multi` | Real device, published simulators that are known to be too simple, hidden settings recorded, regimes that return by the authors' own protocol |
| Simulation 1 | **Three-station queueing network** (Dai, Nguyen, Reiman 1994): Whitt's QNA formula against event simulation | The formula's error is published; theta is physical (service times); products return in a factory |
| Simulation 2 | **Wind farm wakes**: Jensen's model against the Gaussian model of NREL's FLORIS | Statisticians already calibrate this parameter; it follows the weather, and day and night return |

If only one simulation can be built, take the queueing network.

## 2. The three in detail

### A. Wind tunnel (real)
- **Source.** Gamella, Peters, Bühlmann, *Nature Machine Intelligence* 7 (2025), [arXiv 2404.11341](https://arxiv.org/abs/2404.11341) [P]; [data](https://github.com/juangamella/causal-chamber) CC BY 4.0 [P]; [simulators](https://github.com/juangamella/causal-chamber-package) MIT [P]. `wt_walks_v1.zip` is 46 MB (header read only [C]).
- **Data [P].** 320,000 rows, 32 regimes of 10,000. The fan loads L_in, L_out follow random walks (the inputs x). In each regime 0 to 5 of 11 hidden settings are switched, and go back to base afterwards.
- **f [P].** Model C2: P_dw = P_amb + S_r(w_in) - S_r(w_out), S_r = pressure where the fan curve (S_max, Q_max) meets the impedance curve set by r. Model C3: r = r0 + beta H/45, H the hatch angle. Model B1: fan current = C_min + load^3 (C_max - C_min). Cost 0.01 microseconds a row [C].
- **theta.** r (moved by the hatch, 0 or 45 degrees) and the gains of the two current sensors (reference voltage 1.1 or 5 V); 3 parameters, or 4 with S_max.
- **Error.** Natural: linear fan curve, fans treated as independent, steady state; the authors say so.
- **Returns [C, from the published target list].** For hatch and both gains: 27 segments, 7 distinct settings, 20 of 26 changes go back to a setting seen before. For the hatch alone: 13 segments, 11 of 12. Settings that change only the noise (sensor averaging) act as decoys.
- **Truth.** The setting is recorded. Projected theta = least squares of f on all 10,000 rows of a setting.
- **Weaknesses.** One physical run of each protocol (`_multi`, `_single`), so streams made by drawing rows are not independent repeats. Each setting has two values. A gain changes by a factor of about 4 and is trivial to see; the hatch is the real test. With the paper's r0 = 0.7 and beta = 0.15, C2 gives 22 against 11 Pa at full intake load [C]. I have not seen the barometer noise or the real size of the hatch effect. **Look at this first.**

### B. Queueing network
- **Source.** Dai, Nguyen, Reiman, *Operations Research* 42 (1994) 119-136, [PDF](https://www2.isye.gatech.edu/~dai/publications/daiNguyenReiman94.pdf) [R, Section 3.1]; reused by Whitt and You, [arXiv 2003.11174](https://arxiv.org/abs/2003.11174) [P]; QNA is Whitt, *Bell System Technical Journal* 1983 [S; formulas from memory, checked below]. Formulas only, so no licence question.
- **Network.** Poisson arrivals at station 1; 1 to 2; 2 to 1 or 3 (half each); 3 to 2 or out (half each). Four published sets of mean service times: (1, 1, 1), (4/3, 3/4, 2), (4/3, 3/4, 1), (4/3, 3/4, 3/2). Five sets of service variability, A to E.
- **f.** QNA: a 3 x 3 linear system and one formula per station. My version gives the published totals for the 18 cases I compared (exact for A and C, within 1 % for the rest) [C]. 0.29 microseconds a row for all stations, on a busy machine [C].
- **Truth.** Event simulation, a short C program. Totals of 57.4, 57.9 and 137.3 against the published 55.8, 59.6 and 134.4 [C]; the published ones have intervals of 3 to 5 %.
- **Error.** Published: QNA's total time is off by -49 % to +97 % at arrival rate 0.225 [P]. Over a range of rates the fit absorbs part of it: root mean square error of log time 0.04 to 0.05 for D, 0.09 to 0.14 for E, 0.19 to 0.21 for E if f assumes exponential service [C].
- **theta.** 3 mean service times; 6 with their variabilities. **Two truths:** physical (known exactly) and projected. They differ by up to 0.1 for D and 0.2 for E [C]. Report both: it answers the usual objection to projected theta.
- **Information.** A row (one run of 2,000 time units) has noise sd 0.12 to 0.55 in log time; 4 rows give sd 0.05 to 0.16 per parameter, 32 rows 0.02 to 0.06 (local approximation) [C]. The noise is natural, not Gaussian and grows with load.
- **Weaknesses.** Stylised; f goes to infinity as load reaches 1, so the box must end below that; the four published sets are far apart, so recognition is easy (hence the second schedule below).

### C. Wind farm wakes
- **Source.** [FLORIS](https://github.com/NREL/floris), BSD-3 [P]. Low: Jensen, deficit 2a (R/(R + kx))^2 inside a cone. High: Gaussian wake with growth 0.38 TI + 0.004, TI the turbulence intensity (both from the code [P]).
- **Precedent.** Liu, Byon, Plumlee calibrate Jensen's k on real (confidential) farm data and find that it varies with wind speed [R]. A 2026 [preprint](https://wes.copernicus.org/preprints/wes-2026-120/) finds larger parameters in unstable and smaller ones in stable air [P].
- **theta.** k, plus a scale of the thrust and an exponent of the power curve: 1 to 3. x = wind speed, direction, turbine.
- **Truth.** Projected only. In a rough copy of both models (8 turbines) the best k went 0.063, 0.068, 0.113, 0.133 at TI 0.05, 0.08, 0.12, 0.16, with an error of 0.06 to 0.10 in relative power [C, a sketch, not FLORIS].
- **Real twin.** [Kelmarsh](https://zenodo.org/records/16807551): six turbines, 2016 to 2024, CC BY 4.0, 3.8 GB in yearly files [P]. No true theta there: forecast only.
- **Weaknesses.** With one parameter a grid solves it. TI can be measured, so a reviewer asks why it is not an input: a regression on TI must be a rival. f's speed is not measured; k can be tabulated.

## 3. Regime schedules

- **A.** Keep the published order of 32 regimes. Per regime 8 batches of 4 rows, spread evenly over its 10,000 rows (neighbouring rows have nearly equal x): 256 batches. Never show the regime flag. Use `_single` for all tuning and `_multi` once.
- **B, returns.** Products 1 2 3 4 1 3 2 4 1 4 2 3 1 2 4 3, 8 batches of 4 rows each: 128 batches, 15 changes, 12 returns. x = arrival rate uniform on 0.08 to 0.215 and the output (time at station 1, 2, 3 or in total). Variability D (mild error) and E (strong).
- **B, no returns.** 16 different products, mean service times uniform on the ranges that give the published loads 0.45 to 0.90. A second set with products closer together (about 2 posterior sds of one visit) tests false recognition.
- **C.** 14 days; night (TI 0.05) and day (TI 0.15), with 4 days drawn as overcast (0.10); 10 hourly batches of 6 ten-minute rows each: 28 segments, 25 of 27 changes are returns. Better: take the sequence of TI from Kelmarsh, so that we do not write the schedule. I have not checked that its files allow this.

## 4. What reviewers accepted

| Paper | Evidence |
|---|---|
| BRPC, NeurIPS 2026 [R] | sin(theta x) + 5x against 5x cos(wx/2) + 5x (1 parameter); a plant simulation, 1 parameter, through a neural network; a 5-parameter f linear in theta. Its limitations section says "further validation on real-world physical systems is needed" |
| RoPE, [ICML 2025](https://proceedings.mlr.press/v267/wehenkel25a.html), oral [P; oral S] | Four synthetic tasks and **two Causal Chambers tasks; in the wind tunnel the unknown is the hatch angle** |
| [BACON, NeurIPS 2024](https://arxiv.org/abs/2405.14440) [P] | Gaussian-process draw, source location, a gripper with 10 real measurements |
| Kisamori et al., AISTATS 2020 [R] | A cubic against a line; a production simulator with 4 parameters |
| [Xie and Xu](https://arxiv.org/abs/1803.01231), Bayesian projected calibration [P] | Three formulas; ion channel (19 points) and spot welding data |
| Sürer et al., Winter Simulation Conference 2025, changing parameters [R] | One synthetic example |

From these six: one controlled formula, one simulator the field knows and one real data set with labels would exceed the usual evidence. I found no paper on calibration with returning regimes, but searched only briefly.

## 5. Looked at and not chosen

| Candidate | Reason |
|---|---|
| sin(theta x) + 5x, theta x against 4x + x sin 5x | Toys. Keep BRPC's own one as a sanity check, nothing more |
| Borehole, piston, wing weight, OTL circuit ([SFU library](https://www.sfu.ca/~ssurjano/borehole.html) [P]) | Known to all, but no error of their own; the "low-fidelity" borehole only changes constants (from memory). Regimes would be ours. A reviewer would shrug |
| Ball drop, pendulum without friction, SIR | Toys. RoPE's authors themselves call their SIR task not very challenging [P] |
| Ion channel, spot welding | Real, but a few static points; nothing changes or returns |
| Battery: single-particle against Newman model (PyBaMM) [S] | Good natural error, **first reserve**. Needs an emulator; temperature, the natural regime, is usually measured |
| Farm in a tunnel, Ward et al. 2021 [R] | Closest real precedent (particle filter, ventilation changes), but I found no public data and theta is not known |
| Quadrotor in wind, [Neural-Fly](https://github.com/aerorobotics/neural-fly) [P] | Labelled winds, but the licence allows only personal and educational use |
| Traffic flow diagram, wet and dry [S] | Detector data exist, but no true theta, and rain is observed |
| Solar modules (NREL current-voltage curves) [S] | Licence and hidden regimes unclear |
| Bike or electricity demand | No mechanistic f: a reviewer sees concept drift, not calibration |

## 6. Order of work

1. Download `wt_walks_v1.zip` (46 MB; needs Michael's yes). On `_single`: noise of P_dw, size of the hatch effect, fit of C2 and C3. **If 32 rows cannot tell the hatch open from closed, the real study fails**; then try the light tunnel, for which the same package has a simulator and `lt_interventions_standard_v1` (4 MB) has randomised inputs.
2. Queueing network: replace the general 3 x 3 solve by its closed form, check the simulation at every published case, compute both truths.
3. Wakes last, and with FLORIS itself, not my sketch.
