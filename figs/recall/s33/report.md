# v5.33: when theta and the simulator's error return apart, which evidence should say that a regime is back?

Specification: docs/notes/v533_spec.md.  Commit 051c4f7eeb41, key 9dac51387dfb.  78 different streams, 22.4 processor hours.

A: theta and the error return together.  B: theta returns with an error function never seen before.  D: besides true returns, regimes whose theta is new and whose response is the closest to an old one found among the screened candidates: a WORST CASE by construction, with five such regimes in fifteen by our choice, so ALL in D depends on that number.  Ratios below 1 favour the arm named first; cells are never pooled.  The rules say what is supported, forbidden and recommended; which law becomes the main method is the owner's decision.

## The answers

| question | word | what the text says |
| --- | --- | --- |
| Q1 | SUPPORTED | A benefit of borrowing in theta: with theta's evidence, theta is estimated better than with nothing borrowed in the first two batches of a return although the simulator's error has changed; over all batches of B it is better too.  Probability of the RIGHT level at these returns, after the first and after the second batch: `theta` 0.94 and 0.97. |
| Q2(a) | THE RESPONSE ALONE IS THE WRONG EVIDENCE | When the error can change, the response alone is the wrong evidence for WHICH regime is back.  `response` is our modular rule with the cut: theta still says WHETHER a regime is born; this is no statement about an iHMM. |
| Q2(b) | RECOMMENDED: theta | `both` is not recommended; we recommend the simpler `theta`.  What is missing for `both`: beyond the limit: returns in B (limit 1.10); no word: all batches in B (limit 1.05). |
| Q3 | HARM | `theta` HARMS theta in the first two batches of masked regimes and in the average over the ten batches of masked regimes. `both` HARMS theta in the first two batches of masked regimes and in the average over the ten batches of masked regimes. Protection by the error's evidence is not shown. |
| Q4 | SUPPORTED | Lend the error only with evidence of its own.  The ratios `recall` / `own` are inside each arm; the absolute errors stand beside them.  Recognising theta by theta alone together with a separate probability for the error was not run as an arm of its own.  A supplement: one repetition, no large runs behind it.  RMSE against the noiseless response on REV, `recall` and `own`: in B `theta` 0.298 and 0.190, `both` 0.192 and 0.190; in A `theta` 0.113 and 0.179, `both` 0.108 and 0.174. |

|  | ratio | score | geometric mean, 95 % | median; streams below 1 | with large runs | asked | word | mean RMSE, large / ordinary runs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q1 | `theta` / `reset` | RET in B | 0.352 [0.286, 0.433] | 0.371; 24 of 24 | 0.335 [0.274, 0.409] | its side of 1 | BETTER | `theta` 0.95, `reset` 1.00 |
| Q1 | `theta` / `reset` | ALL in B | 0.717 [0.652, 0.788] | 0.736; 23 of 24 | 0.709 [0.656, 0.767] | its side of 1 | BETTER | `theta` 0.98, `reset` 1.00 |
| Q2(a) | `response` / `theta` | RET in B | 2.672 [2.156, 3.312] | 2.504; 0 of 24 | 2.804 [2.271, 3.462] | its side of 1 | WORSE | `response` 1.00, `theta` 0.95 |
| Q2(a) | `response` / `theta` | RET in B | 2.672 [2.156, 3.312] | 2.504; 0 of 24 | 2.804 [2.271, 3.462] | upper end <= 1.10 | NOT WITHIN | `response` 1.00, `theta` 0.95 |
| Q2(a) | `response` / `theta` | RET in A | 0.672 [0.535, 0.842] | 0.857; 21 of 24 | 0.678 [0.555, 0.828] | its side of 1 | BETTER | `response` 1.03, `theta` 1.04 |
| Q2(b) | `both` / `theta` | RET in A | 0.682 [0.553, 0.840] | 0.848; 21 of 24 | 0.693 [0.578, 0.831] | its side of 1 | BETTER | `both` 1.04, `theta` 1.04 |
| Q2(b) | `both` / `theta` | RET in B | 1.067 [1.002, 1.136] | 1.030; 4 of 24 | 1.101 [1.041, 1.165] | upper end <= 1.10 | NOT WITHIN | `both` 0.98, `theta` 0.95 |
| Q2(b) | `both` / `theta` | MASK in D | 1.013 [0.995, 1.032] | 0.997; 17 of 30 | 1.006 [0.988, 1.025] | upper end <= 1.05 | WITHIN | `both` 1.00, `theta` 1.01 |
| Q2(b) | `both` / `theta` | ALL in A | 0.884 [0.833, 0.938] | 0.926; 23 of 24 | 0.889 [0.832, 0.950] | upper end <= 1.05 | WITHIN | `both` 1.00, `theta` 1.00 |
| Q2(b) | `both` / `theta` | ALL in B | 1.010 [0.960, 1.061] | 1.006; 7 of 24 | 1.015 [1.003, 1.028] | upper end <= 1.05 | WITHHELD | `both` 0.99, `theta` 0.98 |
| Q2(b) | `both` / `theta` | ALL in D | 1.003 [0.987, 1.020] | 0.997; 16 of 30 | 0.991 [0.977, 1.006] | upper end <= 1.05 | WITHIN | `both` 0.99, `theta` 1.00 |
| Q3 | `theta` / `reset` | MASK in D | 1.499 [1.279, 1.758] | 1.342; 2 of 30 | 1.518 [1.298, 1.774] | its side of 1 | WORSE | `theta` 1.01, `reset` 0.99 |
| Q3 | `theta` / `reset` | MASK10 in D | 1.483 [1.302, 1.690] | 1.339; 0 of 30 | 1.495 [1.316, 1.697] | its side of 1 | WORSE | `theta` 1.00, `reset` 0.99 |
| Q3 | `both` / `reset` | MASK in D | 1.520 [1.295, 1.783] | 1.349; 1 of 30 | 1.527 [1.306, 1.786] | its side of 1 | WORSE | `both` 1.00, `reset` 0.99 |
| Q3 | `both` / `reset` | MASK10 in D | 1.524 [1.329, 1.748] | 1.377; 0 of 30 | 1.521 [1.333, 1.735] | its side of 1 | WORSE | `both` 0.99, `reset` 0.99 |
| Q3 | `both` / `theta` | MASK in D | 1.013 [0.995, 1.032] | 0.997; 17 of 30 | 1.006 [0.988, 1.025] | its side of 1 | UNDECIDED | `both` 1.00, `theta` 1.01 |
| Q3 | `both` / `theta` | MASK10 in D | 1.027 [1.008, 1.048] | 1.017; 11 of 30 | 1.017 [1.001, 1.034] | its side of 1 | WORSE | `both` 0.99, `theta` 1.00 |
| Q4 | `recall` of `theta` / `own` of `theta` | REV in B | 1.572 [1.532, 1.612] | 1.596; 0 of 24 | no large runs | its side of 1 | WORSE | - |
| Q4 | `recall` of `both` / `own` of `both` | REV in B | 1.009 [0.998, 1.022] | 1.001; 9 of 24 | no large runs | upper end <= 1.05 | WITHIN | - |
| Q4 | `recall` of `both` / `recall` of `theta` | REV in A | 0.966 [0.935, 0.999] | 0.978; 17 of 24 | no large runs | upper end <= 1.05 | WITHIN | - |

W: a word about theta stands only where the large runs give the same one, or the same side of the limit; else WITHHELD, which supports nothing in either direction.  Q1 and Q2(b) need all their parts; Q2(a), Q3 and Q4 are unadjusted.

## Theta, mean RMSE over the streams, box units (0 to 3)

| cell | arm | RET, ordinary | RET, large | MASK, ordinary | MASK, large | MASK10, ordinary | MASK10, large | MASK3, ordinary | MASK3, large | FIRST, ordinary | FIRST, large | ALL, ordinary | ALL, large |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | `reset` | 0.327 | 0.325 | - | - | - | - | - | - | 0.295 | 0.297 | 0.189 | 0.186 |
| A | `pooled` | 0.273 | - | - | - | - | - | - | - | 0.304 | - | 0.171 | - |
| A | `mix` | 0.114 | - | - | - | - | - | - | - | 0.303 | - | 0.129 | - |
| A | `theta` | 0.114 | 0.118 | - | - | - | - | - | - | 0.295 | 0.292 | 0.130 | 0.130 |
| A | `response` | 0.071 | 0.074 | - | - | - | - | - | - | 0.295 | 0.294 | 0.117 | 0.116 |
| A | `both` | 0.072 | 0.075 | - | - | - | - | - | - | 0.293 | 0.295 | 0.116 | 0.117 |
| B | `reset` | 0.326 | 0.325 | - | - | - | - | - | - | 0.293 | 0.291 | 0.189 | 0.189 |
| B | `pooled` | 0.257 | - | - | - | - | - | - | - | 0.287 | - | 0.168 | - |
| B | `mix` | 0.118 | - | - | - | - | - | - | - | 0.287 | - | 0.131 | - |
| B | `theta` | 0.132 | 0.126 | - | - | - | - | - | - | 0.294 | 0.296 | 0.138 | 0.135 |
| B | `response` | 0.310 | 0.309 | - | - | - | - | - | - | 0.293 | 0.295 | 0.181 | 0.181 |
| B | `both` | 0.141 | 0.138 | - | - | - | - | - | - | 0.293 | 0.293 | 0.138 | 0.138 |
| D | `reset` | 0.331 | 0.330 | 0.423 | 0.420 | 0.334 | 0.329 | 0.302 | 0.296 | 0.334 | 0.332 | 0.267 | 0.264 |
| D | `pooled` | 0.281 | - | 0.444 | - | 0.352 | - | 0.320 | - | 0.336 | - | 0.268 | - |
| D | `mix` | 0.164 | - | 0.587 | - | 0.468 | - | 0.428 | - | 0.334 | - | 0.311 | - |
| D | `theta` | 0.164 | 0.164 | 0.590 | 0.594 | 0.466 | 0.465 | 0.424 | 0.421 | 0.329 | 0.332 | 0.310 | 0.310 |
| D | `response` | 0.113 | 0.108 | 0.558 | 0.559 | 0.454 | 0.454 | 0.420 | 0.418 | 0.330 | 0.331 | 0.298 | 0.297 |
| D | `both` | 0.122 | 0.110 | 0.597 | 0.596 | 0.478 | 0.472 | 0.440 | 0.431 | 0.330 | 0.333 | 0.311 | 0.307 |

RET, MASK, FIRST: the first two batches of returns, of masked regimes, of other new regimes without the opening one.  MASK10: averaged over the ten batches of a masked regime, so it says nothing about how long a harm lasts; MASK3: batches 3 to 10 of it, no word.  ALL: all batches.

## Beside them, no word

A, theta and error return; ordinary runs:

| ratio | RET | FIRST | ALL |
| --- | --- | --- | --- |
| `theta` / `reset` | 0.298 [0.235, 0.378], 24 of 24 | 1.003 [0.977, 1.029], 8 of 24 | 0.679 [0.630, 0.732], 24 of 24 |
| `response` / `reset` | 0.200 [0.165, 0.243], 24 of 24 | 1.008 [0.988, 1.029], 8 of 24 | 0.601 [0.540, 0.668], 24 of 24 |
| `both` / `reset` | 0.203 [0.167, 0.246], 24 of 24 | 1.001 [0.975, 1.027], 9 of 24 | 0.600 [0.541, 0.666], 24 of 24 |
| `pooled` / `reset` | 0.825 [0.786, 0.867], 24 of 24 | 1.059 [1.000, 1.122], 10 of 24 | 0.901 [0.874, 0.928], 24 of 24 |
| `mix` / `reset` | 0.302 [0.242, 0.376], 24 of 24 | 1.062 [0.991, 1.138], 10 of 24 | 0.675 [0.629, 0.725], 24 of 24 |
| `mix` / `theta` | 1.013 [0.923, 1.110], 15 of 24 | 1.059 [0.998, 1.124], 10 of 24 | 0.994 [0.967, 1.021], 14 of 24 |
| `response` / `theta` | 0.672 [0.535, 0.842], 21 of 24 | 1.005 [0.982, 1.030], 8 of 24 | 0.885 [0.830, 0.943], 22 of 24 |
| `both` / `theta` | 0.682 [0.553, 0.840], 21 of 24 | 0.998 [0.985, 1.012], 8 of 24 | 0.884 [0.833, 0.938], 23 of 24 |
| `theta` / `pooled` | 0.361 [0.287, 0.454], 24 of 24 | 0.947 [0.896, 1.001], 13 of 24 | 0.754 [0.706, 0.805], 24 of 24 |
| `both` / `pooled` | 0.246 [0.202, 0.300], 24 of 24 | 0.945 [0.896, 0.997], 14 of 24 | 0.666 [0.606, 0.732], 24 of 24 |

B, theta returns, error new; ordinary runs:

| ratio | RET | FIRST | ALL |
| --- | --- | --- | --- |
| `theta` / `reset` | 0.352 [0.286, 0.433], 24 of 24 | 1.001 [0.991, 1.010], 13 of 24 | 0.717 [0.652, 0.788], 23 of 24 |
| `response` / `reset` | 0.939 [0.887, 0.995], 19 of 24 | 0.998 [0.990, 1.007], 16 of 24 | 0.957 [0.923, 0.992], 19 of 24 |
| `both` / `reset` | 0.375 [0.306, 0.460], 24 of 24 | 1.000 [0.991, 1.009], 15 of 24 | 0.724 [0.676, 0.775], 24 of 24 |
| `pooled` / `reset` | 0.768 [0.723, 0.815], 24 of 24 | 0.980 [0.963, 0.997], 18 of 24 | 0.886 [0.862, 0.910], 24 of 24 |
| `mix` / `reset` | 0.318 [0.260, 0.389], 24 of 24 | 0.978 [0.959, 0.997], 16 of 24 | 0.684 [0.632, 0.741], 24 of 24 |
| `mix` / `theta` | 0.905 [0.852, 0.961], 20 of 24 | 0.977 [0.963, 0.991], 19 of 24 | 0.954 [0.914, 0.997], 20 of 24 |
| `response` / `theta` | 2.672 [2.156, 3.312], 0 of 24 | 0.998 [0.995, 1.001], 12 of 24 | 1.336 [1.223, 1.458], 1 of 24 |
| `both` / `theta` | 1.067 [1.002, 1.136], 4 of 24 | 0.999 [0.997, 1.002], 14 of 24 | 1.010 [0.960, 1.061], 7 of 24 |
| `theta` / `pooled` | 0.458 [0.376, 0.558], 24 of 24 | 1.021 [1.004, 1.039], 7 of 24 | 0.809 [0.740, 0.885], 23 of 24 |
| `both` / `pooled` | 0.489 [0.406, 0.588], 24 of 24 | 1.021 [1.003, 1.039], 7 of 24 | 0.817 [0.771, 0.866], 23 of 24 |

D, masked: theta new, response nearly old; ordinary runs:

| ratio | RET | MASK | MASK10 | MASK3 | ALL |
| --- | --- | --- | --- | --- | --- |
| `theta` / `reset` | 0.424 [0.348, 0.516], 29 of 30 | 1.499 [1.279, 1.758], 2 of 30 | 1.483 [1.302, 1.690], 0 of 30 | 1.497 [1.330, 1.685], 0 of 30 | 1.178 [1.107, 1.253], 4 of 30 |
| `response` / `reset` | 0.304 [0.243, 0.380], 30 of 30 | 1.414 [1.206, 1.658], 2 of 30 | 1.449 [1.265, 1.660], 1 of 30 | 1.498 [1.310, 1.712], 0 of 30 | 1.134 [1.068, 1.203], 6 of 30 |
| `both` / `reset` | 0.327 [0.260, 0.410], 30 of 30 | 1.520 [1.295, 1.783], 1 of 30 | 1.524 [1.329, 1.748], 0 of 30 | 1.567 [1.366, 1.797], 0 of 30 | 1.182 [1.107, 1.261], 5 of 30 |
| `pooled` / `reset` | 0.830 [0.779, 0.884], 28 of 30 | 1.082 [1.009, 1.161], 10 of 30 | 1.078 [1.024, 1.135], 7 of 30 | 1.072 [1.025, 1.121], 7 of 30 | 1.006 [0.981, 1.032], 16 of 30 |
| `mix` / `reset` | 0.430 [0.351, 0.527], 28 of 30 | 1.492 [1.269, 1.754], 2 of 30 | 1.489 [1.305, 1.698], 0 of 30 | 1.510 [1.343, 1.698], 0 of 30 | 1.183 [1.110, 1.260], 4 of 30 |
| `mix` / `theta` | 1.014 [0.942, 1.092], 19 of 30 | 0.995 [0.983, 1.007], 17 of 30 | 1.004 [0.989, 1.019], 10 of 30 | 1.009 [0.989, 1.029], 9 of 30 | 1.004 [0.994, 1.014], 11 of 30 |
| `response` / `theta` | 0.717 [0.579, 0.888], 20 of 30 | 0.943 [0.903, 0.985], 21 of 30 | 0.977 [0.951, 1.004], 22 of 30 | 1.001 [0.953, 1.050], 21 of 30 | 0.963 [0.944, 0.981], 24 of 30 |
| `both` / `theta` | 0.770 [0.632, 0.938], 20 of 30 | 1.013 [0.995, 1.032], 17 of 30 | 1.027 [1.008, 1.048], 11 of 30 | 1.047 [1.004, 1.092], 11 of 30 | 1.003 [0.987, 1.020], 16 of 30 |
| `theta` / `pooled` | 0.511 [0.422, 0.619], 29 of 30 | 1.386 [1.247, 1.540], 2 of 30 | 1.376 [1.248, 1.516], 0 of 30 | 1.396 [1.253, 1.555], 0 of 30 | 1.171 [1.107, 1.238], 3 of 30 |
| `both` / `pooled` | 0.394 [0.313, 0.496], 29 of 30 | 1.404 [1.262, 1.563], 1 of 30 | 1.413 [1.274, 1.568], 0 of 30 | 1.462 [1.281, 1.668], 0 of 30 | 1.174 [1.105, 1.248], 4 of 30 |

## Which regime is it, ordinary runs

| cell | arm | Brier, change or same, per true change | origin score, per true change | recorded changes a run | false returns, new regimes | false returns, masked regimes |
| --- | --- | --- | --- | --- | --- | --- |
| A | `reset` | 0.132 | does not say | 16.9 | does not say | does not say |
| A | `pooled` | 0.127 | does not say | 16.8 | does not say | does not say |
| A | `mix` | 0.152 | 0.363 | 18.8 | 0 % (0 of 192) | - |
| A | `theta` | 0.147 | 0.349 | 18.9 | 0 % (0 of 192) | - |
| A | `response` | 0.134 | 0.275 | 19.0 | 0 % (0 of 192) | - |
| A | `both` | 0.133 | 0.272 | 19.2 | 0 % (0 of 192) | - |
| B | `reset` | 0.118 | does not say | 16.8 | does not say | does not say |
| B | `pooled` | 0.118 | does not say | 16.7 | does not say | does not say |
| B | `mix` | 0.142 | 0.334 | 18.7 | 0 % (0 of 192) | - |
| B | `theta` | 0.148 | 0.344 | 19.0 | 0 % (0 of 192) | - |
| B | `response` | 0.281 | 1.542 | 21.4 | 0 % (0 of 192) | - |
| B | `both` | 0.148 | 0.354 | 19.0 | 0 % (0 of 192) | - |
| D | `reset` | 0.179 | does not say | 18.5 | does not say | does not say |
| D | `pooled` | 0.191 | does not say | 18.9 | does not say | does not say |
| D | `mix` | 0.345 | 1.283 | 24.0 | 0 % (0 of 240) | 62 % (185 of 300) |
| D | `theta` | 0.334 | 1.273 | 23.5 | 0 % (0 of 240) | 63 % (188 of 300) |
| D | `response` | 0.334 | 1.166 | 23.8 | 0 % (0 of 240) | 57 % (172 of 300) |
| D | `both` | 0.323 | 1.240 | 23.8 | 0 % (0 of 240) | 65 % (195 of 300) |

Mean probabilities at the true changes, after the first and after the second batch of the regime.  Right: the level that is there; at a new or masked regime right is `new`.

| cell | arm | the regime is | the right level | a wrong level | new | the error is back |
| --- | --- | --- | --- | --- | --- | --- |
| A | `mix` | return | 0.92 / 0.97 | 0.00 / 0.00 | 0.07 / 0.03 | does not say |
| A | `mix` | first | 0.00 / 0.00 | 0.01 / 0.00 | 0.97 / 0.97 | does not say |
| A | `theta` | return | 0.93 / 0.98 | 0.00 / 0.00 | 0.06 / 0.02 | does not say |
| A | `theta` | first | 0.00 / 0.00 | 0.01 / 0.00 | 0.97 / 0.97 | does not say |
| A | `response` | return | 0.99 / 0.99 | 0.00 / 0.00 | 0.00 / 0.01 | 0.99 / 0.99 |
| A | `response` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.97 / 0.98 | 0.00 / 0.00 |
| A | `both` | return | 0.99 / 0.99 | 0.00 / 0.00 | 0.01 / 0.01 | 0.98 / 0.98 |
| A | `both` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.97 / 0.98 | 0.00 / 0.00 |
| B | `mix` | return | 0.93 / 0.96 | 0.00 / 0.00 | 0.07 / 0.04 | does not say |
| B | `mix` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 0.99 | does not say |
| B | `theta` | return | 0.94 / 0.97 | 0.00 / 0.00 | 0.06 / 0.03 | does not say |
| B | `theta` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 0.99 | does not say |
| B | `response` | return | 0.27 / 0.34 | 0.00 / 0.00 | 0.73 / 0.66 | 0.27 / 0.34 |
| B | `response` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 0.99 | 0.00 / 0.00 |
| B | `both` | return | 0.93 / 0.96 | 0.00 / 0.00 | 0.07 / 0.03 | 0.06 / 0.05 |
| B | `both` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 0.99 | 0.00 / 0.00 |
| D | `mix` | return | 0.70 / 0.74 | 0.24 / 0.21 | 0.06 / 0.05 | does not say |
| D | `mix` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.98 / 1.00 | does not say |
| D | `mix` | masked | 0.00 / 0.00 | 0.67 / 0.60 | 0.33 / 0.40 | does not say |
| D | `theta` | return | 0.71 / 0.75 | 0.23 / 0.21 | 0.06 / 0.05 | does not say |
| D | `theta` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 1.00 | does not say |
| D | `theta` | masked | 0.00 / 0.00 | 0.68 / 0.61 | 0.31 / 0.38 | does not say |
| D | `response` | return | 0.81 / 0.81 | 0.18 / 0.18 | 0.01 / 0.01 | 0.99 / 0.99 |
| D | `response` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.99 / 1.00 | 0.00 / 0.00 |
| D | `response` | masked | 0.00 / 0.00 | 0.58 / 0.56 | 0.42 / 0.44 | 0.58 / 0.56 |
| D | `both` | return | 0.79 / 0.78 | 0.20 / 0.21 | 0.01 / 0.01 | 0.98 / 0.97 |
| D | `both` | first | 0.00 / 0.00 | 0.00 / 0.00 | 0.98 / 1.00 | 0.00 / 0.00 |
| D | `both` | masked | 0.00 / 0.00 | 0.71 / 0.64 | 0.29 / 0.36 | 0.40 / 0.38 |

Observed share (entries) in ten bins of the probability of "return to state k", after the batch, one entry per state in the archive, zeros too:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| A | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| A | `mix` | 0.00 (30043) | 0.05 (171) | 0.11 (79) | 0.20 (51) | 0.24 (33) | 0.38 (24) | 0.44 (16) | 0.69 (16) | 0.80 (25) | 0.99 (407) |
| A | `theta` | 0.00 (30482) | 0.06 (157) | 0.10 (80) | 0.22 (45) | 0.19 (42) | 0.47 (19) | 0.53 (17) | 0.79 (14) | 0.79 (19) | 0.98 (415) |
| A | `response` | 0.00 (29651) | 0.05 (181) | 0.03 (68) | 0.11 (47) | 0.19 (31) | 0.26 (23) | 0.38 (13) | 0.40 (10) | 0.44 (18) | 0.97 (465) |
| A | `both` | 0.00 (29931) | 0.01 (161) | 0.08 (76) | 0.16 (58) | 0.08 (26) | 0.17 (12) | 0.46 (24) | 0.45 (11) | 0.30 (10) | 0.97 (467) |
| B | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| B | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| B | `mix` | 0.00 (31744) | 0.10 (150) | 0.23 (53) | 0.34 (32) | 0.21 (28) | 0.33 (15) | 0.48 (25) | 0.67 (18) | 0.88 (32) | 0.97 (409) |
| B | `theta` | 0.00 (31907) | 0.07 (157) | 0.16 (51) | 0.23 (30) | 0.35 (20) | 0.21 (24) | 0.50 (20) | 0.58 (24) | 0.81 (27) | 0.97 (420) |
| B | `response` | 0.01 (33577) | 0.16 (88) | 0.20 (54) | 0.31 (36) | 0.23 (22) | 0.23 (22) | 0.38 (16) | 0.57 (23) | 0.75 (16) | 0.88 (104) |
| B | `both` | 0.00 (31938) | 0.08 (158) | 0.25 (59) | 0.19 (26) | 0.37 (30) | 0.38 (16) | 0.36 (25) | 0.48 (27) | 0.86 (43) | 0.97 (397) |
| D | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| D | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| D | `mix` | 0.00 (52324) | 0.03 (249) | 0.03 (119) | 0.08 (84) | 0.11 (73) | 0.06 (62) | 0.08 (53) | 0.20 (55) | 0.16 (73) | 0.41 (446) |
| D | `theta` | 0.00 (50898) | 0.03 (247) | 0.02 (124) | 0.11 (55) | 0.05 (64) | 0.05 (57) | 0.09 (65) | 0.16 (62) | 0.20 (69) | 0.41 (448) |
| D | `response` | 0.00 (51289) | 0.00 (199) | 0.00 (130) | 0.03 (65) | 0.00 (60) | 0.00 (38) | 0.02 (42) | 0.06 (52) | 0.02 (52) | 0.48 (500) |
| D | `both` | 0.00 (50708) | 0.00 (241) | 0.00 (117) | 0.02 (60) | 0.05 (57) | 0.03 (59) | 0.02 (51) | 0.04 (49) | 0.02 (48) | 0.44 (523) |

Observed share (entries) in ten bins of the probability of "the error of a stored regime is back", after the batch, one entry per batch:

| cell | arm | 0.0 to 0.1 | 0.1 to 0.2 | 0.2 to 0.3 | 0.3 to 0.4 | 0.4 to 0.5 | 0.5 to 0.6 | 0.6 to 0.7 | 0.7 to 0.8 | 0.8 to 0.9 | 0.9 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| A | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| A | `mix` | does not say | - | - | - | - | - | - | - | - | - |
| A | `theta` | does not say | - | - | - | - | - | - | - | - | - |
| A | `response` | 0.00 (6316) | 0.01 (171) | 0.00 (64) | 0.00 (40) | 0.00 (28) | 0.00 (18) | 0.00 (9) | 0.22 (9) | 0.00 (11) | 0.98 (486) |
| A | `both` | 0.00 (6335) | 0.00 (150) | 0.01 (71) | 0.00 (44) | 0.04 (27) | 0.08 (12) | 0.25 (16) | 0.22 (9) | 0.36 (11) | 0.97 (477) |
| B | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| B | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| B | `mix` | does not say | - | - | - | - | - | - | - | - | - |
| B | `theta` | does not say | - | - | - | - | - | - | - | - | - |
| B | `response` | 0.00 (6778) | 0.00 (87) | 0.00 (49) | 0.00 (34) | 0.00 (21) | 0.00 (21) | 0.00 (16) | 0.00 (22) | 0.00 (15) | 0.00 (109) |
| B | `both` | 0.00 (7025) | 0.00 (46) | 0.00 (12) | 0.00 (15) | 0.00 (8) | 0.00 (8) | 0.00 (7) | 0.00 (11) | 0.00 (8) | 0.00 (12) |
| D | `reset` | does not say | - | - | - | - | - | - | - | - | - |
| D | `pooled` | does not say | - | - | - | - | - | - | - | - | - |
| D | `mix` | does not say | - | - | - | - | - | - | - | - | - |
| D | `theta` | does not say | - | - | - | - | - | - | - | - | - |
| D | `response` | 0.00 (7828) | 0.00 (191) | 0.00 (116) | 0.00 (61) | 0.00 (51) | 0.00 (35) | 0.00 (38) | 0.00 (43) | 0.00 (52) | 0.56 (525) |
| D | `both` | 0.00 (7937) | 0.00 (203) | 0.00 (115) | 0.00 (51) | 0.00 (51) | 0.00 (45) | 0.04 (45) | 0.05 (39) | 0.20 (46) | 0.69 (408) |

`mix`, a reference without a word: v5.32's law `both`, theta evidence alone, with half of the uniform part on one broad law fitted to all stored regimes; `new` includes that law.  `theta` and `mix` do not ask whether the error is back.  In B and at masked regimes the error never comes back.

## Response against the noiseless one, a supplement: one repetition

| cell | rule | score | RMSE, simulator | RMSE, own | RMSE, recall | `recall` / `own` | `recall` / `recall` of `theta` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | `theta` | REV | 0.294 | 0.179 | 0.113 | 0.621 [0.587, 0.656] | - |
| A | `response` | REV | 0.293 | 0.174 | 0.107 | 0.613 [0.586, 0.640] | 0.961 [0.931, 0.992] |
| A | `both` | REV | 0.292 | 0.174 | 0.108 | 0.615 [0.589, 0.642] | 0.966 [0.935, 0.999] |
| B | `theta` | REV | 0.303 | 0.190 | 0.298 | 1.572 [1.532, 1.612] | - |
| B | `response` | REV | 0.318 | 0.212 | 0.242 | 1.140 [1.113, 1.168] | 0.811 [0.789, 0.834] |
| B | `both` | REV | 0.304 | 0.190 | 0.192 | 1.009 [0.998, 1.022] | 0.644 [0.626, 0.664] |
| D | `theta` | REV | 0.311 | 0.206 | 0.149 | 0.713 [0.690, 0.736] | - |
| D | `theta` | MREV | 0.222 | 0.175 | 0.168 | 0.964 [0.943, 0.985] | - |
| D | `response` | REV | 0.309 | 0.198 | 0.133 | 0.665 [0.644, 0.688] | 0.897 [0.859, 0.937] |
| D | `response` | MREV | 0.222 | 0.175 | 0.167 | 0.957 [0.936, 0.978] | 0.992 [0.974, 1.011] |
| D | `both` | REV | 0.308 | 0.198 | 0.134 | 0.670 [0.651, 0.690] | 0.907 [0.876, 0.940] |
| D | `both` | MREV | 0.224 | 0.175 | 0.167 | 0.955 [0.941, 0.970] | 0.993 [0.971, 1.015] |

REV: batches 2 to 10 of a return.  MREV: of a masked regime.  These ratios compare inside one arm: read the absolute errors beside them.  `theta` lends the error whenever theta is back; `response` and `both` lend it with the probability that the error is back.

## The streams, audited afterwards

| cell | streams | levels drawn | batches where another basin fits better | largest gain there | mean square of the error | additive share |
| --- | --- | --- | --- | --- | --- | --- |
| A | 24 | 181 | 0.00 % | 0.000 | 0.078 | 1.00 |
| B | 24 | 403 | 0.83 % | 0.020 | 0.080 | 1.00 |
| D | 30 | 340 | 0.89 % | 0.050 | 0.069 | 0.99 |

Identified: every other basin, all five coordinates refitted, leaves at least 20 % more misfit.  Levels that passed the older check of one coordinate at a time, and of these refused as not identified: A 122, 2; B 128, 8; D 208, 8.

D's levels are SELECTED: of 200 base levels that passed both checks, 50 were refused for want of a masked copy with c >= 0.3 and a response distance <= 0.08; 2 of them had only copies whose theta the response does not identify.  The kept copies (minimum, median, maximum): mean square distance of the responses 0.017, 0.052, 0.080; c 0.300, 0.500, 0.600; largest move of a coordinate of theta 0.330, 1.596, 2.389; mean square of the error 0.011, 0.032, 0.079.

## What may not be said

Nothing about how often errors or masked changes occur in a plant; about partly changed errors, near returns of theta, an error that drifts inside a regime, other numbers of rows or parameters.  Not "robust to discrepancy change" without D in the same sentence.  Not "Bayesian recognition of the error" without "modular" and the cut.  Not that an iHMM fails, nor that one would do: `response` is our modular rule with the cut, in which theta still says whether a regime is born, not the published method.  Not that D is typical.  Scores are against the generating theta.  The errors are additive, which suits our kernel.
