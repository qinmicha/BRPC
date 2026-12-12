Gated cell figs/recall/s02/v3p/tf_H: prior-only states of the local learner.  A state (after batch s) is prior-only when no batch from the last restart of the local learner up to s has passed the gate (inputs in all four quarters of [0, 1]): the baseline's theta particles are still the prior sample.  theta_err = |E[theta | batches up to s] - theta*_s| of the state after batch s, as in the fused-theta tables; subset rev3 = the states after 1 to 3 batches of a true revisit segment.  Mean [95% t interval] over seeds, per seed the mean over its streams.
Streams: 120 (tau source oracle: 60, wcusum: 60; bocpd is not read), seeds: 30.  Code version (profile.json): f07f782
Check of the marking: the baseline's theta_hat has mean 1.4998 over the 12498 prior-only states that write a row (prior mean 1.5) and is the same number in 6119 of the 6119 pairs of consecutive prior-only states of one learner.

| | all | rev3 |
|---|---|---|
| share of prior-only states | 0.093 [0.090, 0.096] | 0.244 [0.236, 0.253] |
| part of the baseline's summed theta_err that comes from them | 0.395 [0.360, 0.431] | 0.582 [0.550, 0.614] |

## theta_err, subset all

| | prior-only states | other states | all states |
|---|---|---|---|
| PS (level) | 0.388 [0.353, 0.423] | 0.068 [0.055, 0.080] | 0.097 [0.084, 0.110] |
| tfpflat (level) | 0.387 [0.352, 0.422] | 0.054 [0.046, 0.062] | 0.085 [0.076, 0.094] |
| tfp (level) | 0.098 [0.090, 0.106] | 0.035 [0.031, 0.039] | 0.041 [0.037, 0.045] |
| tfpflat:M1 (level) | 0.387 [0.352, 0.422] | 0.055 [0.046, 0.064] | 0.086 [0.076, 0.095] |
| tfp:M1 (level) | 0.167 [0.155, 0.179] | 0.041 [0.035, 0.047] | 0.053 [0.047, 0.059] |
| tf:M1 (level) | 0.167 [0.154, 0.179] | 0.041 [0.035, 0.047] | 0.053 [0.047, 0.059] |
| tfp:M1 - PS | -0.221 [-0.247, -0.195] | -0.026 [-0.034, -0.019] | -0.044 [-0.052, -0.036] |
| tfp:M1 - tfpflat:M1 | -0.220 [-0.246, -0.194] | -0.014 [-0.017, -0.011] | -0.033 [-0.037, -0.028] |
| tfp - PS | -0.290 [-0.323, -0.257] | -0.033 [-0.042, -0.024] | -0.056 [-0.066, -0.046] |
| tfp - tfpflat | -0.289 [-0.322, -0.256] | -0.019 [-0.023, -0.015] | -0.044 [-0.049, -0.038] |
| tf:M1 - PS | -0.221 [-0.247, -0.195] | -0.027 [-0.034, -0.019] | -0.044 [-0.052, -0.036] |