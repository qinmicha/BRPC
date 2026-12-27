# v5.34 specification: a mixed prior in place of the present one? A confirmation on new streams

Status: FINAL before the run, one review round of each kind done, 2026-12-26 (Chicago). Written after v5.32's result and while v5.33 was running, without looking at v5.33's records; code in tools/recall_mix/; nothing of the study has run.
Round two, the last one for this idea.

## Question
v5.32 compared seven priors for the theta of a new regime inside one filter. `both` gives 1/4 to the uniform law U, 1/4 to one broad law T learned from all stored regimes together, and 1/(2C) to each of the C stored clouds; `ours`, the
present prior, gives 1/2 to U and 1/(2C) to each cloud. `both` / `ours`, error in theta, 95 %: RET 0.985 [0.933, 1.039] in C and 0.947 [0.875, 1.026] in K; ALL 0.980 [0.963, 0.998], 0.947 [0.916, 0.980], and 0.909 [0.886, 0.933] in N. It
had no reading fixed in advance: a table row "without a word", seen among several. **On new streams: is the gain there again where nothing returns and the levels are clustered (N), and is at most 5 % lost in the first two batches of exact
returns?**

## What had been tried before: mixing was not good
The fast screen of v4.2 (2026-12-12, rolled_cusum_modeling_workdoc.md, section "v4.2 screen") had a three-layer prior: recalled laws, a population layer of weight 0.1 or 0.3, a flat part of 0.02; one parameter. **On revisits the
population layer made theta worse.** Three seeds, designs H and H with partial_width 0.75, gate exponent 4 (called K there; not our cell K), mean absolute error, loss against `pop-fallback` with 95 % interval over seeds
(figs/recall/s02/v4.2/screen3, H.txt and pw75.txt; not reported in that document):
| revisits | `pop-fallback` | `three-layer:0.1` | `three-layer:0.3` |
|---|---|---|---|
| H | 0.0345 | 0.0349, loss 0.0005 [-0.0002, 0.0011] | 0.0368, **loss 0.0023 [0.0014, 0.0033]**, 7 % |
| H, partial_width 0.75 | 0.0281 | 0.0286, loss 0.0004 [-0.0004, 0.0013] | 0.0297, **loss 0.0016 [0.0006, 0.0026]**, 6 % |

On a matched query `pop-fallback` has no population layer; on an unmatched one, about a third of first visits, that layer is its whole prior, so there the row without it is `distance`. On first visits nothing was shown: H, `distance`
0.0780, `pop-fallback` 0.0883, `three-layer:0.3` 0.0865, gain over `pop-fallback` 0.0018 [-0.0130, 0.0165]; without any revisits (nr60w.txt) 0.1498, 0.1403, 0.1382, gain 0.0021 [-0.0082, 0.0124]. The document's own table (item 7) is seed
1000 alone and agrees: H on revisits 0.0374, 0.0377 (0.1), 0.0399 (0.3). **This speaks against the idea at returns, and part (b) below is the test of it.** It is not the same prior: the middle layer was the mixture of all archived laws,
not one broad law, and it took its mass from the recalled laws; here it comes from the uniform part, and the clouds keep their 1/2.

## Design
Filter, laws, scores, generator and random numbers are v5.32's, imported from tools/recall_prior, nothing there changed. Places tried for a new regime: 512 + 256 C in ordinary runs, 2,048 + 256 C in large ones, C the number of clouds in
the arm's OWN archive at that batch, so two arms can differ where their archives do. Four arms: `ours`, `both`, `pooled`, `reset`; two ordinary runs each; two large runs (16,384 stay particles) for `ours` and `both`. Squared errors of two
repetitions are averaged. Exact returns, five parameters, 150 batches of 20 rows, a simulator with a discrepancy.
- **C**: 5 levels spread over the box, 3 visits. 48 streams, 34000-34047.
- **K**: the same with levels normal around a centre, sd 0.3. 140 streams, 34100-34239.
- **N**: 15 levels as in K, one visit each: nothing returns. 36 streams, 34250-34285.

The search of 2026-12-26 (names in s33, contents elsewhere) found no use of 34000-34299 and 34900-34949; the launch repeats it. Development seeds 34900-34949, for checks of the code only: nothing is tuned.

## Reading, fixed now
`both` / `ours`, paired by stream, geometric mean, two-sided 95 % interval of Student's t on the logarithms; RET: the first two batches of exact returns; ALL: all batches.
- **"Switch to the mixed prior" is RECOMMENDED only if (a)** on ALL in N the interval lies wholly below 1, **and (b)** on RET in C and in K the upper end <= 1.05, **and (c)** each of these three holds with the ordinary and with the large runs.
- **Otherwise "keep the present prior"**, and the text names every part that failed; a part that only one kind of runs supports is WITHHELD and counts as failed.
- Without a word: ALL in C and K, FIRST, `both` / `pooled` everywhere, everything with `reset`, and the probabilities.

**What a switch would mean:** as geometric means over streams, `both` has a smaller error than `ours` where nothing returns and the levels are clustered, and one at most 5 % larger in the first two batches of exact returns. Not "as good",
and nothing about keeping the gain over `pooled`, which is printed beside it. A part has a word only with the planned number of streams, two repetitions of each kind and finite estimates; else the report stops. Nothing is adjusted, since
all parts are needed. **Which law becomes the main method is the owner's decision**; v5.32 and v5.34 are not pooled.

## Number of streams
SD of the logarithm of `both` / `ours` in v5.32: RET 0.128 (C, 24 streams), 0.237 (K, 36); ALL in N 0.061 (24), taken as 0.07. Simulated with normal logarithms, ALL SIX inequalities (three parts, ordinary and large). v5.32 had no large
runs of `both`: they get the same SD and a correlation with the ordinary ones of 0.6 to 0.9 (`ihmm` / `ours` on RET had 0.63 in C, 0.89 in K). 48, 140 and 36 streams, probability at correlation 0.6 to 0.9:
| true ratio, RET in C and K; ALL in N | (b) | (a) | whole rule |
|---|---|---|---|
| 0.97; 0.96 | 0.93-0.95 | 0.88-0.90 | **0.82-0.85** |
| 0.985; 0.96 | 0.71-0.76 | 0.88-0.90 | 0.63-0.69 |
| 1.00; 0.96 | 0.33-0.41 | 0.88-0.90 | 0.29-0.37 |
| v5.32's estimates: 0.985 (C), 0.947 (K); 0.909 | 0.87-0.90 | 1.00 | **0.87-0.90** |

The first plan, 40, 130 and 24 streams, had 0.60 to 0.66 in the first row; its power was first computed for one kind of runs alone and so stated too high. With an SD of 0.28 in K, K alone has 0.86 to 0.89 at 0.97. At a true 1.05 a cell
passes with probability below 0.02. **"Keep" does not show that `both` is worse: with no difference at returns it comes out about two times in three.**

## Run
v5.32's times on six workers: 13 to 15 s an ordinary run, 43 to 47 s a large one, so about 285 s a stream of C or K and 310 s one of N: 65,000 processor seconds, **about 3.0 h on six workers**. Launcher: figs/recall/logs/s34_v534_run.sh.
Checks: test_v534.py; planted faults in the reading and in the mapping of the arms: faults_v534.py. Manifest, key, resuming and refusal of changed code as in v5.32.

## What stays untested
Masked regimes, a new theta that answers like an old one: v5.33 is testing them, with this law under the name `mix`, and its development streams show no protection by the mixture (error in the first two batches 1.34 of `reset`'s,
`theta`'s own prior 1.37). Approximate returns; plants; responses; other numbers of rows or parameters; other weights than 1/4, 1/4, 1/2. Not that mixing or recognition is new.
