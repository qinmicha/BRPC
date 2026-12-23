# v5.18 specification: FactoryDES-1, an independent factory testbed (exploratory)

Status: written 2026-12-22 (Chicago) before any factory code or factory run; design from consultations 26, 36 and 37 (docs/notes/astra_consults.md). A separate testbed: it never replaces the PlantSim
delivery, never changes v5.12, and says nothing about DBCsystem_v3.spp or a real factory. calib/ stays frozen. Code in tools/factory_des/, outputs in figs/recall/s18/.

## Question
Do the frozen v5.7 correction and the v5.8 veto still help when the discrepancy comes from an independently specified production process rather than from a term we chose?

## Two stages
Stage 1: simulators, their verification, emulator, blind gate. Stage 2 (evaluation data and calibration study) is implemented and run only if the gate passes. If a numerical gate item fails, FactoryDES-1
ends there: the diagnostics are published, no evaluation response is generated, nothing is adjusted and rerun. A correctness defect is repaired and the whole verification repeated.

## Factory (minutes, dollars; frozen)
- Clock: continuous, 24 hours a day, [0, 14400), no warm-up; an independent fresh factory for every row. Inputs W, R, M1, M2, Q (integers) and theta = mean customer interarrival time.
- Demand: independent exponential gaps of mean theta, the first arrival after one gap; one bicycle per customer.
- CustomerBuffer: six waiting places, FIFO; an arrival that finds all six occupied after possible dispatch is lost; accepted orders wait indefinitely.
- Material: one kit per bicycle, consumed at assembly start. KitBuffer capacity and initial stock R + Q. After each issue, if on-hand plus outstanding <= R, order Q kits; any number of outstanding orders;
  lead time 480 min.
- Routing: customer and kit -> one assembler -> M1 cleaners -> M2 inspectors -> immediate shipment. No intermediate waiting space; a completed job blocks its server until it can move.
- Coarse service: deterministic W/2, 17W/16, W (the 17/16 is the mean downtime allowance 1 + 30/480).
- Fine service: independent lognormal, means W/2, W, W, CV 0.30 (log variance log 1.09). Each cleaner fails after exponential productive time of mean 480 min, repaired in exactly 30 min, interrupted work resumed;
  equivalently cleaning D takes D + 30 K, K | D ~ Poisson(D / 480).
- Start: all machines free, no queue, no work in progress, no outstanding order.
- Dispatch: work-conserving, downstream first; completed jobs FIFO by completion time, ties by machine id; lowest free machine id first.
- Simultaneous events: accrue holding cost, receive deliveries, finish services and repairs, dispatch until nothing moves, then arrivals by id with dispatch after each. Completion wins a tie with a failure.
- Response: Y = 500 S - 300 A - 50 O - 20 (1 + M1 + M2) 240 - (0.20 / 1440) * integral of on-hand kits, with S shipments, A assembly starts, O purchase orders placed before the end. No refund, salvage,
  lost-sale penalty or draining; unfinished bicycles keep their material cost.
- Random numbers: PCG64, default_rng([seed, design_id, rep, tag]), tags 1-5 = arrivals, assembly, cleaning, inspection, failures; 0 = design generation. Shocks indexed by potential customer id; arrival gaps
  shared exactly by a coarse / fine pair.

## Emulator (coarse runs only)
Integer Latin hypercube over W 10-15, R 50-100, M1 and M2 1-3, Q 50-100, theta 1-30 (integers): seed 3500, 2,000 distinct designs, four replications each. Transform sign(Y) log(1 + |Y| / c), c = median
non-zero |Y| of the training split, then population standardisation from the training split. Random 1,800 / 200 split of the designs. MLP 6-256-256-128-1, ReLU, seed 3501 on the CPU, trained on the means of the four
transformed standardised responses: AdamW, learning rate 1e-3, weight decay 1e-6, MSE, batch 128, at most 400 epochs, patience 30, earliest minimum of the validation MSE.

## Correctness (must hold)
Hand-computed traces; simultaneous events; stock-out and recovery; blocking; repeatability; non-negative stocks; conservation of customers, jobs and kits. W = 10 and one forced customer at 0: coarse shipment at
25.625 min. Without variability, failures and the downtime allowance the coarse and fine traces agree exactly.

## Numerical gate (seed 3502; 100 independent designs, uniform over the physical box, theta cycling through 5, 10, ..., 30; 30 paired replications; no training combination)
Transformed standardised units. Per design i: means C_i, F_i of the coarse and fine responses, f_i the emulator, s^2 the variance within the design; < > averages designs.
D^2 = < (F_i - C_i)^2 - s_{F-C,i}^2 / 30 >,  E^2 = < (C_i - f_i)^2 - s_{C,i}^2 / 30 >.
1. For each simulator the mean revenue (dollars) falls from 15 to 20 and from 20 to 25 min by at least one pooled within-level SD of single responses (input variation included).
2. D^2 > 0 and D^2 >= 4 max(0, E^2): over all levels, and over 15-30 min alone.
3. D^2 >= < s_F^2 > / 4: over all levels, and over 15-30 min alone.
4. At two or more of 15, 20, 25 min: dbar_L^2 - s_{d,L}^2 / n_L >= max{ V_L / 20, 4 max(0, E_L^2) }, with d_i = F_i - C_i, n_L designs, s_{d,L}^2 their sample variance, V_L = < s_F^2 >_L.
All four required. Reported by level without a role: structural part, emulator error, operating noise, throughput, utilisation, lost customers. Never gated on, and not computed before the gate is decided:
alignment with the correction's shape, retrieval, posterior accuracy, coverage.
Expected difficulty, stated in advance: at 20-30 min no configuration reaches full use and six customers may wait, so coarse and fine may earn nearly the same there and the gate may fail.

## Stage 2, only after a pass
- Noise sd: sigma^2 = mean over the 3,000 coarse gate runs of (C_ir - f_i)^2, used in retrieval, the likelihood floor and the emulator-response controls. Frozen before any fine result is examined.
- Data: panels 3510, 3511, 3512; six levels of 200 distinct rows, one fine response each, integers uniform in the box, R balanced (four values three times, 47 four times); no design-theta combination used before.
- Study as docs/notes/v512_spec.md: K = 700 + 10 (seed - 3510) + j; 20 rotating labelled rows per upper level, 180 screening rows, six correction versions, leave one level out, true boundaries, R4 / R20 / P4 /
  P20 / E4 / E20, matched controls. Retrieval eps 0.45, W 0.25 and 0.02, q 0.05, h 0.02, six-batch refresh, v5.7 estimator, veto Z(H) / Z(U) > 1/3 recomputed under each correction. Moving model on the
  1,201-point grid with exact interval ends.
- Decision: K1-K7 (docs/notes/v55_spec.md) and the four v5.8 readings with unchanged limits; relative gains beside them; interior reading 3 for a broad claim. Levelwise decomposition, alignment with the
  correction, interaction and absolute first-visit harm reported.

## What the outcomes mean
Pass: limited evidence of transfer to this factory. Fail: the frozen combination misses a requirement here; say which, and whether K5 was attainable. Gate failed: this testbed does not contain the intended
contrast; no verdict on calibration. Three panels give a smallest two-sided sign-flip p of 0.25.

## Decisions made after the code was written and before any study run (2026-12-22)
No simulator output on revenue, throughput or a coarse / fine difference had been seen. 1. Gate item 1: the SD is pooled over the two levels compared, by degrees of freedom. The text was ambiguous and the choice
matters: by nominal arithmetic (no simulator) the falls are about $47,000 and $29,000 against an SD of about $8,000 within the two levels, but $52,000 over all six, inflated by saturation at 5 and 10 min that
has no part in the comparison. 2. sigma^2 is computed and hashed between the coarse and the fine gate runs. 3. "Completion wins a tie with a failure" has no effect in the form D + 30 K. 4. Averages are over designs; no
tolerance; the estimates' own noise is reported beside a limit, and a result near a limit counts as it falls. 5. Network inputs are standardised on the training designs. The other defaults (listed in the
workdoc section "v5.18 FactoryDES-1, stage 1") are accepted.
