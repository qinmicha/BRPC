# v5.55: why Entrance loses to POP, and where the order flips

Written 2027-01-01, before any stream of the study was built.  A diagnosis.  v5.52's verdict stands, no arm here is a candidate method, and nothing is tuned.  Code: tools/recall_why/, which imports v5.52's and changes nothing in it.

## Limits first

- Three switches use the truth: the told variance, the true theta that is lent, the true changes.  They show what a part costs, not what a method could reach.
- The switches cannot all be put on both sides.  POP has no motion, no reset and no flat part to take from it, and a label's theta cannot walk.  Those three are read from Entrance's side alone.
- Causes overlap.  Shares are not added up; every switch is read alone and after all others, and the interactions are printed.
- The words of part A are about what a switch changes.  They explain a loss only where there is one: at 20 rows v5.52 left Entrance / POP undecided, 1.05 [0.98, 1.13] over its 60 streams, so a word at 20 rows is no explanation of an established loss.
- Synthetic, one parameter, one family of curves, v5.52's scenes.

## Part A: the causes

Scenes exact, near (static), start, middle (dynamic), 4 and 20 rows, v5.52's maker.  Every arm of a job sees the same stream; the variants of Entrance share their random numbers.

| hypothesis | switched in Entrance | taken from POP |
| --- | --- | --- |
| H1a what is stored is inaccurate | t: the true theta of an entrance's batch is lent, without any uncertainty, in the place of the smoothed law; entrances and weights stay | none |
| H1b because it is one stretch of history and not all visits | none | `last visit`: a label drops the batches of earlier visits when a visit is over; its prior of theta and the law of its variance at birth stay |
| H2v the filter's variance rule | v: the residual variance of a batch is told | `rule`: POP gets Entrance's rule, batch by batch, as known variances, and learns none |
| H2m its motion, sd 0.05 a batch | m: 0.002 | none |
| H2r its reset, 2 % a batch | r: none | none |
| H2f the flat part of a match's prior, 2 % | f: none | none |
| H3 late, missed or needless restarts | c: restarts when POP comes to believe in a new visit | `BOCPD`: POP is told Entrance's restarts and has no others |
| H3w the way in which a restart comes | `route`: Entrance's own restarts, handed in from outside | none |

H2v was not in the brief.  Entrance takes max(0.04, least SSE over theta / rows) as the variance of each batch by itself.  With 4 rows one parameter can fit much of a batch, so a batch whose fit happens to be good counts for too much and can carry the filter to a wrong theta.  POP learns one variance for a label from all its rows.  Section 10 of the theory note did not name this.

Order.  FIRST: one switch alone in v5.52's Entrance.  LAST: the same switch after all the others, that is the arm with v, r, f, t, c against the one that lacks it; for c that is the arm with Entrance's own restarts handed in, for H3w that one against the same without the handing in.  The motion is not among `all the others`, because theta does move in two scenes; its LAST is m added to them.  Beside these: v with t; v with c; v where history is stored only, and in the present segment only.

Restarts handed in from outside take another way through the early code, its told local learner.  The early code then has another controller, one expert in the place of BOCPD's mixture of run lengths; the batch of the restart is used in both.  The particles of Entrance keep the same seeds.  So c is compared with `route`, and H3w, the effect of the controller's route, has its own line; it was added after the first trial stream.  v with c is read against v and nothing, both with Entrance's own restarts handed in.  c hands over times alone, at the batch after which POP's heaviest history first holds a visit that began later than the last restart.  POP may date a visit back; the entrance family cannot, which stays a difference.

Both forms run everywhere, the mixture with BRPC (v5.52's) and the recalled learner alone, so that the partner's part can be read off.

Stored error.  Mean absolute and squared error, and the share beyond 0.3, of the smoothed theta when a segment is closed, over all its batches and at its last one, for Entrance's own segments and under the true changes (the own segments include batches after a true change that was met late or never); POP's estimate, a mean over its histories, at the last batch of every true segment, which can be nearer to the truth than each label in it; and for the searches of the early revisit the weighted error of the thetas that are lent, each against its own batch's truth, and the distance of their mean from the present theta.

## Readings

Score: theta MAE in the early revisit, the first two batches of a return counted from the true change.  Mean of log ratios over the cells named, then mean and 95 % t interval over streams.  Every ratio is written so that below 1 means: the better part lowers the error.

| word | rule | says |
| --- | --- | --- |
| MATTERS | interval below 1 and estimate at most 0.90 | this part costs at least about a tenth of the error here |
| SMALL | the whole interval between 0.90 and 1.11 | a change of 10 % either way is excluded; a small gain may be there, and the interval shows it |
| NO GAIN OF 10 % | lower end above 0.90, interval holds 1, upper end above 1.11 | a gain of 10 % is excluded, a loss is not |
| WORSE | interval above 1 | the switch harms: the part is of use to Entrance here |
| open | else | too wide to say |

A hypothesis has up to three words, FIRST, LAST and from POP.
- SUPPORTED: all of them MATTERS.  Not for H1b, which has a reading from POP alone: it gets at most IN PART (from POP only).
- REFUTED: none MATTERS and none is open.  It says that a gain of 10 % is excluded in every reading, no more.
- IN PART: some MATTERS; the word names them and names what is open.  FIRST alone says that the others make up for the part only if LAST is not open; LAST alone that it is hidden until the rest is repaired only if FIRST is not open.
- OPEN: none MATTERS, some are open.

Decided on the four scenes together, at 4 rows and, apart, at 20.  Static and dynamic alone are printed beside and decide nothing.  Nothing is adjusted for the number of intervals.

What each would mean:
- H1a supported and H1b refuted: the error of the smoothed law of one stretch costs something, and pooling visits does not.
- H1a refuted: an exact theta of the same entrances, lent with no uncertainty, brings no 10 %.  It does not say where the loss sits: a loan without uncertainty can also hinder the adaptation to a return that has shifted.  A review lent the smoothed law with its centre moved to the truth and its spread kept, and found the same errors.
- H1b MATTERS from POP: the number of visits is a part of POP's advantage that entrance recall gives up by its definition.
- H2v supported: a large part of the gap belongs to the early estimator's noise rule, which is no part of the idea of entrance recall.  Whether a learned variance could take the place of a told one is not shown here.
- H2m, H2r, H2f refuted: section 10's conjecture finds no gain of 10 % for that part.
- H3 supported: the restart times matter.  Together with v5.52's `given` it says how much.
- The arm with all switches still behind POP, its interval above 1: something is not on the list.

## Part B: the map

Entrance and POP exactly as in v5.52, and BRPC, `detected`.  Rows 4, 7, 10, 20, 40; drift of theta inside a regime in four amounts: none (`exact`), and `middle` with a2 moving by 0.8 to 1.6, by 2 to 4 (v5.52's) and by 5 to 6.5.  The last needs a2 in 3 to 12 in the place of 4 to 11, and then a path can only begin near an end of the range, so its regimes are less varied.  Where v5.52's draw finds no room for a sixth regime in 100000 tries, the set is thrown away and the same generator goes on; a review found one such seed, 60008, by drawing its regimes alone.  Row counts are crossed with drift; the streams of one seed share their lengths and order, not their regimes.

Entrance / POP and both over BRPC, in the early revisit and over all batches.  A cell is Entrance's if its interval is below 1, POP's if above, else undecided.  The order flips between two neighbouring cells, one step in rows or in drift, if one is Entrance's and the other POP's; such pairs are named.  A cell of Entrance's without such a neighbour is named apart and is no flip.  If every cell is POP's it does not flip in this range; if some are undecided and none is Entrance's, no flip is shown.  20 intervals a table: one cell alone against its neighbours is no finding.

The BRPC of the map is v5.52's, not tuned.

**A tuned BRPC in v5.52's cells.** v5.52's BRPC has 1024 particles and fixed settings, and v5.53 showed Entrance ahead of that one and not of a tuned one. So the four scenes at 4 and 20 rows also have `BRPC, tuned`: the paper's code as in v5.53, 16384 particles, one configuration a cell. 12 configurations, then the neighbours of the best by v5.45's walk, at most 4 rounds, on the development streams 60920-60923, which nothing else reads, by theta MAE in the early revisit, geometric mean over the four. A configuration that breaks down on one of them is out. The result is frozen in tools/recall_why/brpc_choice.json before the study and is in every record's key.

Tuned for the cell and with the truth of its draws: this arm alone. Not tuned: v5.52's BRPC; Entrance, one setting for all cells from v5.52's development; POP, v5.46's constants. The comparison with the tuned one therefore leans to BRPC. `Entrance is better than a tuned BRPC` is said for a class and row count whose interval is below 1, `worse` if above, else undecided. Over all batches the tuned one stands beside v5.52's, since it was tuned for two batches only. Nothing here changes v5.52's verdict, which is about POP.

No `given` here: v5.52 has it at 4 and 20 rows, and a run more of POP in every cell does not fit the time.  Part A has Entrance under the true changes.

## Streams and time

Seeds 60000-60399 are this study's, 60900-60949 are for development; both were searched for earlier use first.  Part A: seeds 60000-60029 in its 8 cells, all its arms.  The 16 cells that only the map has: seeds 60000-60011.  The map's other four cells are cells of part A and have its 30 streams.  432 jobs, by the trial about 47 processor hours, 7.8 h on six workers.  Part A first had 12; the first 12 streams of v5.52 give 0.97 [0.81, 1.17] for Entrance / POP at 20 rows where all 60 give 1.05 [0.98, 1.13], so 12 are too few.  The map's single cells with 12 will often stay undecided (an interval of about plus or minus 20 to 25 %).  BRPC's choice runs before the study and is not in this time.

A record holds the digests of every file of the project that made it; the report refuses a mixture.  A job without a record is run again by the same command.  The numbers of streams are not raised after results.

## Development

Not evidence.  One trial stream, 60900, in every cell, so no interval anywhere, and single streams differ by a factor of two.  Two more (60901 at 4 rows, 60940 in the checks) were looked at on the way.  What was changed after seeing them: H2v was added, when a filter run outside the package on v5.52's trial stream 57911 showed the stored error fall with a told variance; H3w and the comparison with `route` were added.  No arm of v5.52 was changed and no number tuned.

- 4 rows: Entrance / POP 1.38.  Told variance alone brings it to 1.04, the true theta alone to 1.10, all switches to 0.86.  POP with Entrance's variance rule has 2.1 times POP's error; POP with the last visit alone 1.13.
- 20 rows: 1.41.  The variance and the true theta change nothing (1.42, 1.40).  POP's restarts bring it to 0.52, and POP told BOCPD's restarts has 4.2 times its error.
- Stored theta at a segment's last batch, exact, 4 rows: mean absolute error 0.23 for Entrance, 0.14 with the told variance, 0.013 for POP's label.
- No motion and no reset look harmful at 20 rows (1.30, 1.27); the flat part does next to nothing.
- These numbers come from the code before its review, which changed four things in them: `last visit` lost the prior at birth, `rule` was a very firm variance and not a fixed one, the handed-in restarts came with other seeds, and an arm with all three changes in POP was run.  It is dropped, since no word needs it.
- Seen again with the code of the study, stream 60900, exact: the handing in by itself is 1.31 at 4 rows and 1.08 at 20 over Entrance with its own restarts (0.64 before, at 20 rows, when its seeds were others: that was chance).
- So the expectation is two causes, one at each row count: the variance rule at 4 rows, the detector at 20.  It can fail.
