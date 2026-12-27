# v5.35 specification: over which range does borrowing help a returning theta, and where does it start to do harm?

Status: 2026-12-27 (Chicago). Design and code written after v5.33's result; after v5.34's (its fixed rule recommends the mixed prior) the arm `mix` was added on the coordinator's request. Reviewed twice; the changes of the reviews are in. Not launched, no study stream built. First of at most two rounds.
Code: tools/recall_range/, results figs/recall/s35/. calib/ and the other packages are imported, not changed. RESERVED, never used: everything v5.33 and v5.34 list, and their own seeds.

## Question
v5.32 and v5.33 showed that recognising a returning theta helps in one setting: five parameters, 20 rows a batch, exact return. **How far does that carry when the conditions change, and where does borrowing start to do harm?** Three factors, each varied alone around one base.
The filter is not changed. **Two laws for the prior at a change are asked the same questions, both with theta's evidence alone (rho = 0):**
- `theta`: 1/2 on the uniform law, 1/(2C) on each of the C stored clouds. v5.33's rule, v5.32's and v5.34's `ours`.
- `mix`: 1/4 uniform, 1/4 one pooled law, 1/(2C) on each stored cloud. v5.33's arm of that name, v5.32's and v5.34's `both`.

v5.34 recommends `mix`; whether it becomes the main prior is the owner's decision and open. **So every question below is asked of each law by itself and v5.35 can be read under either choice.** Once the prior is chosen, its answers are the result and the other's stay in the report. If it is not chosen, both are given side by side.

## Cells
- **BASE**: 5 parameters, 20 rows, exact returns; 5 levels x 3 visits x 10 batches, noise sd 0.2, error of nominal mean square 0.10. v5.33's cell A, new seeds.
- **Rows a batch**: 20, 10, 4, 2. A cell with fewer rows uses the FIRST rows of the base's batches: same thetas, same inputs, same noise.
- **Offset of the return**: 0, 0.5, 1, 2, 4, 8 local reference posterior sd (below), 20 rows. **8 was added to the five values that were asked for**, from arithmetic and not from a result: at 4 sd the stored cloud, moved once by the kernel (sd 0.05 of 3 in every coordinate), still has about exp(12.6) times
  the density of the uniform law at the new theta with five parameters, at 8 sd about exp(5), at 16 sd (planned, then cut for time) exp(-28). So up to 4 the old place still speaks for the new theta, and the end of the range had to lie beyond.
- **Parameters**: 5, 2, 1. Streams of their own.
- Two cells beside the question, **without a word**. **N4**: 4 rows, and the filter is told the residual variance (one number a stream, the mean over the levels). **C4**: 1 parameter, 4 rows: two factors at once, what the replay of the real plant has. It says nothing by itself about the plant.

**What changes with the rows is two things.** The noise rule s_t^2 = max(0.04, least SSE of the batch / rows) finds a residual near 0 when a batch has no more rows than parameters, but it is too low before that: a batch's own best fit takes up part of the error. On development stream 35900 the mean s_t^2 is 0.063 with 20 rows, 0.046 with 10 and 0.040 with 4 and 2, where the residual variance is 0.096. So the filter is too sure of every batch in the base already, and more so with fewer rows.
The rule stays, because it is the filter's. N4 is R4 with the rule replaced by the true value: it measures that replacement at 4 rows, not how much of a loss comes from the rows.

**The offset, exactly.** Let theta be the value in the level's visit before, X that visit's rows (10 batches x rows), J the simulator's gradient at theta in them, v = 0.04 + the mean square of the simulator's error at theta. V = v (sum J J')^-1 is the Gauss-Newton covariance of the posterior of theta after that visit, given
its rows, a uniform prior, known change points and known residual variance, taken at theta: the **local reference posterior sd**, called sd below. With L L' = V the next visit has theta + k L u, u uniform on the unit sphere. So k is a Mahalanobis distance, the same in every direction. In a well determined direction the step is small, in a poor one large.
- V falls as 1 / rows, the sd as 1 / sqrt(rows): 1 sd with 4 rows would be 2.2 times the step with 20. The offsets are run with 20 rows only.
- In five parameters a draw from the posterior itself is 2.2 sd from its centre in this distance, in one parameter 1. That compares lengths; it does not say that an offset up to 2 cannot be told from 0.
- Not the filter's own posterior: its s_t^2 and its closed regimes differ. The third visit starts from the second; its distance from the first is not fixed and can be shorter or longer than k.
- Length of 1 sd with five parameters, random directions, the 60 visits of development streams 35900-35903: median 0.030 of 3; its largest coordinate 0.022; sd of a coordinate 0.02 to 0.04 in the middle 80 %, up to 0.08.
- **At 8 sd most returns are as far away as another level.** On development stream 35900, 8 of 10 returns moved a coordinate by 0.15 or more, the distance at which this study itself calls two levels different. One fixed sentence says so next to every word about 8 sd, and the report gives the share of such returns for every offset.
- The direction is drawn again while the new theta is outside [0.2, 2.8], within 0.15 of another level or not identified (below); after 40 directions the stream's levels are drawn anew. Both are counted, and the report shows the redraws for every cell; a stream with redrawn levels has other thetas than the base's of that seed. So long offsets are a selection of directions.

**Which thetas are allowed.** v5.33's two checks, for every theta of every visit: no better basin and no close second minimum of a coordinate's profile, and every basin farther than 0.15 in some coordinate, all coordinates refitted, leaves at least 20 % more misfit. The error function is projected again at every theta,
so theta stays the least-squares target. The target of every score is this generating theta, one that passed the stated screens; other minima the search did not find are possible. The error is one smooth function of theta for a stream: at an offset it changes a little too.

Seeds. With five parameters: 24 streams, 35000-35023; two: 24 streams, 35100-35123; one: 24 streams, 35200-35223. **The ten cells with five parameters are the same 24 streams under ten conditions**, so their curves are paired, and so are their errors: an unlucky set of streams moves the whole curve.
Development: 35900-35949. The search of 2026-12-27 found no use of 35000-35299 and 35900-35949; the launch repeats it.

## Arms
`reset` (nothing borrowed), `pooled` (1/2 uniform, 1/2 one broad law fitted to all stored clouds), `theta`, `mix`: all four in every cell. Same tries for all as in v5.33: tries in batch t: 512 + 512 min(24, floor(t / 4)), large runs 2,048 in place of the first 512.
Two ordinary runs of each arm in every cell, squared errors averaged. Two large runs (16,384 stay particles in place of 4,096) **of all four arms in the four cells of the rows and at 8 sd, and nowhere else.** They still move only 256 atoms of every stored cloud: agreement of the two kinds of runs checks the particle budget, not that the tails of the stored clouds have converged, and at 8 sd the tails are what matters.
**Not covered by large runs, then:** every claim, gain or harm, of either law about offsets of 0.5 to 4 or about 2 and 1 parameters. Every sentence about them is marked "ordinary runs alone". In v5.33 and v5.34 the two kinds of runs differed by a few per cent in a cell's mean ratio, with five parameters and 20 rows.

## Scores
Theta RMSE per stream. RET: the first two batches of returns; LATE: the other eight; FIRST: the first two of new regimes without the opening one; ALL. Arms are compared by the ratio, paired by stream: geometric mean, Student's t on the logarithms. Two batches are 40 rows in the base and 4 with 2 rows a batch: RET is by batches, because that is when a
user needs theta. Beside them, no word: the ratio batch by batch after a return, P(right level), false returns, recorded changes, each ratio over the base's, and `mix` / `theta`.

## Readings, fixed now, for each law by itself
Below, "the law" is `theta` in one set of answers and `mix` in the other: 8 answers each.
**The result is the curves**: ratio and absolute RMSE at every tested value, in a figure and tables. No number is formed over several cells, and none may be quoted without its condition.
- **Many cells.** Along a factor the values are asked in a fixed order, from the base outwards, and the claim ends at the first that is not BETTER. Then nothing need be adjusted inside a factor. For the three factors the intervals have 1 - 0.05 / 3. The base opens all three: without it there is no claim.
- **Two laws.** Nothing is adjusted for there being two: the choice between them comes from v5.34 and the owner, not from here. Whoever would pick the law by these answers would have to adjust. **No word compares the laws**: that one range is longer than the other is no finding.
- **W.** Where both arms have large runs, a word needs the same from them, else WITHHELD, which ends the claim and says nothing in either direction.
- **Q1, against `reset`, per factor:** the range over which borrowing helps on RET. BETTER: the upper end of the adjusted interval < 1. The text lists the tested values and nothing between them. A value beyond the end gets no claim even if its interval lies below 1; the text then says that this is so.
- **Q2, against `pooled`:** the same, a second family of its own: for `theta` the range over which RECOGNISING pays and not only knowing where thetas have been. **Not for `mix`:** it puts 3/4 on borrowed laws and `pooled` 1/2, so the comparison does not isolate recognition; the text says so with every such answer.
- **Q3, harm, as loud as the gain.** Against `reset` and against `pooled`, on RET, FIRST and ALL, in every cell of the question: HARM if the plain 95 % interval lies above 1. 66 comparisons for each law, unadjusted on purpose, so that harm is found more easily than gain; with no difference anywhere about 1.7 for each law would come out by chance, an upper bound because W can only take words away. The text says so.
  **The word lists every flagged value**, "HARM at these tested values: ...", score by score. No "starts at" and no "from": harm at 2 and at 8 says nothing about 4. Where harm is found only on FIRST or ALL and a cell of RET is WITHHELD: "harm detected elsewhere, RET unresolved". No harm shown: the text says whether the geometric mean ratio is
  bounded at a 10 % loss (upper 95 % end is <= 1.10, by the large runs too where there are any). These bounds are pointwise, one value at a time, and about the mean ratio, not about single streams.
- **Marks.** A sentence is about cells with large runs or about cells without, never both, and the second kind says "ordinary runs alone".
- Without a word: LATE, N4, C4, gain beyond the end of a range, the changes against the base, everything about recognition. report.json keeps their numbers as `diagnostic`. The tables show the adjusted upper end that decides Q1 and Q2.

**What would go against us, for either law:** the range of the rows ends before 4, the number of the plant's replay; harm on RET at an offset of 2 or less; harm over ALL in any cell; no gain found with one parameter. (That would not mean that nothing is left to gain there.)

## Power
SDs of log(law / rival) per stream, not from new runs. `theta`, v5.32 (C) and v5.33 (A): RET 0.55 and 0.56 against `reset`, 0.55 and 0.54 against `pooled`; ALL 0.22 and 0.18, 0.20 and 0.16; FIRST 0.04 to 0.14. `mix`, from the intervals of v5.34 (C): RET 0.46 against `reset`, 0.43 against `pooled`; ALL 0.17 against `reset`; so its power lies near the second line. They are for five parameters and 20 rows; nobody knows them elsewhere. With 24 streams:
| SD | adjusted half width | BETTER at a true 0.6; 0.7; 0.8 | HARM at a true 1.1; 1.2; 1.25; 1.5 | 10 % loss excluded at a true 1 |
|---|---|---|---|---|
| 0.55 (RET, `theta`) | 1.34 | 0.97; 0.72; 0.30 | 0.13; 0.34; 0.48; 0.93 | 0.13 |
| 0.43 (RET, `mix` / `pooled`) | 1.25 | 1.00; 0.92; 0.50 | 0.18; 0.51; 0.68; 0.99 | 0.18 |
| 0.35 | 1.20 | 1.00; 0.99; 0.70 | 0.25; 0.69; 0.85; 1.00 | 0.25 |
| 0.20 (ALL as known) | 1.11 | 1.00; 1.00; 1.00 | 0.61; 0.99; 1.00; 1.00 | 0.61 |

Large runs too (correlation 0.9, SD 0.55): 0.95 and 0.66 in place of 0.97 and 0.72. The power of a whole range is below that of its weakest step. **So a gain of a third or more is mostly seen, one of a fifth at most half of the time. A true harm of 20 % at returns is seen with 0.34 (`theta`) to 0.51 (`mix` against `pooled`), one of 10 % with 0.13 to 0.18.** The end of a claimed range is where this study can no longer see the gain, not where the gain ends.

## Expected, so that nobody reads it as a surprise
Written from v5.32, v5.33 and the arithmetic above, but after the first runs on development stream 35900 had been seen; no cell, value or limit was changed after the full development run below.
- BASE, both laws: 0.3 against `reset`, 0.35 to 0.45 against `pooled`. Offsets up to 2: nearly the same, because the stored cloud is wider than the offset. 4: smaller gain. 8: open, the place where harm is most likely, for `theta` above all against `pooled`; `mix` has the pooled law as a part and should lose less there.
- Rows: the ratio comes nearer to 1 with fewer rows. With 4 a gain is likely, with 2 uncertain: more false changes and clouds in wrong basins.
- Parameters: with one, 40 rows determine theta well by themselves, so the gain is probably small, and FIRST may be worse. No gain found there would not show that nothing is left to gain.

## Development (one synthetic stream, 35900; NOT EVIDENCE, no reading, nothing tuned)
Every cell through the launcher, filter and streams as frozen; afterwards 16 sd and large runs outside the rows and 8 sd were cut for time, and words, tables and figure of the report changed. RMSE on RET, ordinary runs, `reset`, `pooled`, `theta`, `mix`:
BASE .230 .188 .128 .069; R10 .373 .300 .189 .167; R4 .632 .571 .418 .423; R2 .673 .634 .636 .649; 0.5 sd .240 .191 .075 .084; 1 sd .240 .191 .059 .147; 2 sd .250 .196 .122 .063; 4 sd .242 .201 .083 .068; 8 sd .203 .108 .172 .098;
P2 .078 .073 .036 .036; P1 .024 .024 .021 .021; N4 .618 .533 .358 .356; C4 .178 .166 .137 .125.
Two runs of one arm can differ more than two cells do (BASE `theta`: ordinary .128, large .058). s_t^2 0.063 in the base and 0.040 with 4 and 2 rows, true residual variance 0.096 (10 rows: 0.046).

## What may not be said
Nothing about values between or beyond the tested ones. Nothing about two factors at once: few rows AND few parameters, few rows AND an offset. C4 is one such cell and has no word. Not "robust to near returns" without the offset, its unit and the 20 rows in the same sentence; an offset in posterior sd is not one in the unit of a parameter.
Nothing about other lengths or numbers of regimes, clustered levels, errors that change (v5.33: D), drift, real plants. Not "no harm" for "harm not shown". Not one ratio for the whole range. That the ratio falls or rises along a factor is description, without a word. Not that rows alone cause a loss, at any number of rows, without the noise rule in the same sentence; and not, from N4, how much comes from which. Not that `mix` against `pooled` shows what recognition is worth.
Not that one law's range is longer than the other's. **Which law becomes the main method is the owner's decision.**

## Run
312 jobs, 13 cells x 24 streams, in the order rows, offset, parameters, N4, C4, so that an early stop leaves the rows complete. Measured on the development stream with five processes and the large runs at 8 sd: 3,740 s for the 13 cells of one stream, so **24.9 processor hours, 4.2 h on six workers**; somewhat more if six slow each other down.
Launcher figs/recall/logs/s35_v535_run.sh; checks tools/recall_range/test_v535.py; planted faults faults_v535.py. Manifest, key, resuming and refusal of changed code as in v5.33.
**Cut when `mix` came in** (everything planned would have taken 4.9 h): the cell 16 sd, an addition of this specification; the large runs with 2 and 1 parameters; the large runs at 4 sd. In the order asked for: factor 3, then factor 2, factor 1 whole. The large runs at 8 sd were cut too and came back after the reviews. No cell that was asked for is cut, and `mix` nowhere.
Never planned: an offset with 4 rows, C4 as a full cell. If the time must fall further, first C4 and N4 (0.2 h), then 8 sd. Never: the rows, either law, the large runs of the rows.

## Settled after the reviews
8 sd, N4 and C4 stay. Mahalanobis distance is the unit. The offset goes from the visit before. The noise rule is unchanged although it is too low in every cell. Harm is unadjusted, gain adjusted. No adjustment for two laws. Large runs at 8 sd, not at 4 sd or with fewer parameters.
