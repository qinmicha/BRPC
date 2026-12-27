# v5.35: over which range does borrowing help a returning theta, and where does it start to do harm?

Specification: docs/notes/v535_spec.md.  Commit 10a8b2a1d569, key 9e0da83b5635.  312 streams under conditions, 25.1 processor hours.

## The answers

The same questions for the two priors that name a regime, `theta` (1/2 uniform, 1/2 stored) and `mix` (1/4 uniform, 1/4 pooled, 1/2 stored).  Each law's answers stand by themselves: read those of the prior that is chosen.  No word compares the two.

| question | word | what the text says |
| --- | --- | --- |
| `theta`, Q1, rows | 20, 10, 4, 2 of 20, 10, 4, 2 | In the first two batches of a return `theta` has a smaller error than borrowing nothing at 20, 10, 4, 2 rows a batch, the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `theta`, Q1, offset | 0, 0.5, 1, 2, 4, 8 of 0, 0.5, 1, 2, 4, 8 | In the first two batches of a return `theta` has a smaller error than borrowing nothing at 0, 8 local reference posterior sd of offset, the other factors as in the base; these tested values only.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of a return `theta` has a smaller error than borrowing nothing at 0.5, 1, 2, 4 local reference posterior sd of offset (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `theta`, Q1, parameters | 5, 2, 1 of 5, 2, 1 | In the first two batches of a return `theta` has a smaller error than borrowing nothing at 5 parameters, the other factors as in the base; these tested values only.  In the first two batches of a return `theta` has a smaller error than borrowing nothing at 2, 1 parameters (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `theta`, Q2, rows | 20, 10, 4 of 20, 10, 4, 2 | In the first two batches of a return `theta` has a smaller error than one pooled prior from all past regimes at 20, 10, 4 rows a batch, the other factors as in the base; these tested values only.  The claim ends before 2: ordinary and large runs disagree there, so nothing is said about it. |
| `theta`, Q2, offset | 0, 0.5, 1, 2, 4, 8 of 0, 0.5, 1, 2, 4, 8 | In the first two batches of a return `theta` has a smaller error than one pooled prior from all past regimes at 0, 8 local reference posterior sd of offset, the other factors as in the base; these tested values only.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of a return `theta` has a smaller error than one pooled prior from all past regimes at 0.5, 1, 2, 4 local reference posterior sd of offset (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `theta`, Q2, parameters | 5, 2, 1 of 5, 2, 1 | In the first two batches of a return `theta` has a smaller error than one pooled prior from all past regimes at 5 parameters, the other factors as in the base; these tested values only.  In the first two batches of a return `theta` has a smaller error than one pooled prior from all past regimes at 2, 1 parameters (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `theta`, Q3, against `reset` | SOME CELLS SAY NOTHING, no harm shown in the others | In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  In the first two batches of new regimes nothing is said about these tested values: rows a batch 4, 2.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1. |
| `theta`, Q3, against `pooled` | HARM at these tested values: FIRST: rows a batch 10 | In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  HARM in the first two batches of new regimes at these tested values: rows a batch 10.  The error of `theta` is larger there.  In the first two batches of new regimes nothing is said about these tested values: rows a batch 4, 2.  In the first two batches of new regimes no harm is shown, but the geometric mean ratio is not bounded at a 10 % loss either, at these tested values (ordinary runs alone): parameters 2.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 1.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1. |
| `mix`, Q1, rows | 20, 10, 4, 2 of 20, 10, 4, 2 | In the first two batches of a return `mix` has a smaller error than borrowing nothing at 20, 10, 4, 2 rows a batch, the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `mix`, Q1, offset | 0, 0.5, 1, 2, 4, 8 of 0, 0.5, 1, 2, 4, 8 | In the first two batches of a return `mix` has a smaller error than borrowing nothing at 0, 8 local reference posterior sd of offset, the other factors as in the base; these tested values only.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of a return `mix` has a smaller error than borrowing nothing at 0.5, 1, 2, 4 local reference posterior sd of offset (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `mix`, Q1, parameters | 5, 2, 1 of 5, 2, 1 | In the first two batches of a return `mix` has a smaller error than borrowing nothing at 5 parameters, the other factors as in the base; these tested values only.  In the first two batches of a return `mix` has a smaller error than borrowing nothing at 2, 1 parameters (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found. |
| `mix`, Q2, rows | 20, 10, 4, 2 of 20, 10, 4, 2 | In the first two batches of a return `mix` has a smaller error than one pooled prior from all past regimes at 20, 10, 4, 2 rows a batch, the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found.  `mix` puts 3/4 on borrowed laws and `pooled` 1/2, so this comparison does not isolate recognition. |
| `mix`, Q2, offset | 0, 0.5, 1, 2, 4, 8 of 0, 0.5, 1, 2, 4, 8 | In the first two batches of a return `mix` has a smaller error than one pooled prior from all past regimes at 0, 8 local reference posterior sd of offset, the other factors as in the base; these tested values only.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of a return `mix` has a smaller error than one pooled prior from all past regimes at 0.5, 1, 2, 4 local reference posterior sd of offset (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found.  `mix` puts 3/4 on borrowed laws and `pooled` 1/2, so this comparison does not isolate recognition. |
| `mix`, Q2, parameters | 5, 2, 1 of 5, 2, 1 | In the first two batches of a return `mix` has a smaller error than one pooled prior from all past regimes at 5 parameters, the other factors as in the base; these tested values only.  In the first two batches of a return `mix` has a smaller error than one pooled prior from all past regimes at 2, 1 parameters (ordinary runs alone), the other factors as in the base; these tested values only.  That is every tested value of this factor: the end of the range was not found.  `mix` puts 3/4 on borrowed laws and `pooled` 1/2, so this comparison does not isolate recognition. |
| `mix`, Q3, against `reset` | SOME CELLS SAY NOTHING, no harm shown in the others | In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  In the first two batches of new regimes nothing is said about these tested values: rows a batch 2.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1. |
| `mix`, Q3, against `pooled` | HARM at these tested values: FIRST: rows a batch 2 | In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of returns the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  HARM in the first two batches of new regimes at these tested values: rows a batch 2.  The error of `mix` is larger there.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In the first two batches of new regimes the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values: the base; rows a batch 10, 4, 2; local reference posterior sd of offset 8.  At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.  In all batches the geometric mean ratio is bounded at a 10 % loss, by a pointwise 95 % interval at each of these tested values (ordinary runs alone): local reference posterior sd of offset 0.5, 1, 2, 4; parameters 2, 1. |

Q1 (against borrowing nothing) and Q2 (against one pooled prior): inside a factor the tested values are asked in a fixed order from the base outwards and the claim ends at the first that is not BETTER; for the three factors the interval has 1 - 0.05 / 3. Q1 and Q2 are two families, and the laws are not adjusted for each other.  Q3 takes the plain 95 % interval everywhere, 66 comparisons for each law, unadjusted on purpose: with no difference anywhere about 1.7 would be called HARM by chance for each law, at most: where there are large runs they have to agree.  A sentence about cells without large runs is marked.  The bounds at a 10 % loss are pointwise, on geometric mean ratios, and are no statement about all values at once or about single streams.

Every other sentence must name the condition it was seen under.  The curves are the result: curves.png and the tables.

## Rows a batch

`theta` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| rows a batch | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 0.310 [0.247, 0.389]; 0.306 [0.240, 0.390] | 0.690 [0.597, 0.797]; 0.705 [0.644, 0.772] | 1.008 [0.994, 1.023]; 0.999 [0.990, 1.009] | 0.693 [0.629, 0.763]; 0.701 [0.649, 0.758] | 0.412; 0.415 | 24 of 24 | 1 |
| 10 | 0.665 [0.599, 0.738]; 0.675 [0.610, 0.746] | 0.776 [0.741, 0.813]; 0.774 [0.737, 0.812] | 0.991 [0.973, 1.011]; 1.000 [0.990, 1.010] | 0.819 [0.791, 0.848]; 0.825 [0.799, 0.851] | 0.758; 0.765 | 24 of 24 | 2.144 [1.710, 2.689] |
| 4 | 0.836 [0.805, 0.869]; 0.841 [0.804, 0.879] | 0.798 [0.755, 0.843]; 0.796 [0.759, 0.836] | 1.032 [1.010, 1.054]; 0.985 [0.960, 1.011] | 0.885 [0.863, 0.907]; 0.882 [0.858, 0.907] | 0.877; 0.889 | 24 of 24 | 2.696 [2.158, 3.368] |
| 2 | 0.954 [0.940, 0.967]; 0.949 [0.933, 0.965] | 0.888 [0.848, 0.931]; 0.884 [0.845, 0.925] | 1.018 [1.000, 1.036]; 1.019 [1.001, 1.038] | 0.948 [0.925, 0.971]; 0.944 [0.924, 0.964] | 0.970; 0.969 | 24 of 24 | 3.075 [2.445, 3.868] |

`theta` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| rows a batch | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 0.397 [0.316, 0.497]; 0.393 [0.309, 0.500] | 0.777 [0.691, 0.873]; 0.785 [0.733, 0.841] | 1.023 [0.968, 1.082]; 1.015 [0.956, 1.078] | 0.793 [0.729, 0.862]; 0.797 [0.752, 0.844] | 0.526; 0.531 | 24 of 24 | 1 |
| 10 | 0.757 [0.687, 0.833]; 0.767 [0.701, 0.839] | 0.870 [0.836, 0.904]; 0.858 [0.821, 0.897] | 1.021 [1.001, 1.043]; 1.025 [1.007, 1.044] | 0.894 [0.869, 0.920]; 0.895 [0.870, 0.920] | 0.853; 0.857 | 23 of 24 | 1.908 [1.527, 2.384] |
| 4 | 0.883 [0.851, 0.915]; 0.889 [0.852, 0.927] | 0.873 [0.832, 0.916]; 0.872 [0.836, 0.910] | 1.031 [1.004, 1.059]; 0.992 [0.971, 1.014] | 0.931 [0.911, 0.952]; 0.931 [0.910, 0.953] | 0.924; 0.937 | 22 of 24 | 2.226 [1.777, 2.789] |
| 2 | 0.986 [0.972, 1.001]; 0.973 [0.957, 0.989] | 0.924 [0.891, 0.959]; 0.931 [0.893, 0.970] | 1.013 [0.999, 1.028]; 1.018 [1.002, 1.033] | 0.970 [0.953, 0.987]; 0.971 [0.953, 0.989] | 1.005; 0.993 | 15 of 24 | 2.487 [1.987, 3.113] |

`mix` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| rows a batch | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 0.299 [0.241, 0.369]; 0.296 [0.240, 0.366] | 0.667 [0.592, 0.752]; 0.679 [0.613, 0.752] | 0.993 [0.934, 1.057]; 0.989 [0.933, 1.048] | 0.671 [0.612, 0.736]; 0.678 [0.626, 0.734] | 0.389; 0.386 | 24 of 24 | 1 |
| 10 | 0.632 [0.572, 0.698]; 0.625 [0.560, 0.698] | 0.735 [0.701, 0.771]; 0.749 [0.713, 0.786] | 0.966 [0.937, 0.995]; 0.981 [0.952, 1.012] | 0.786 [0.761, 0.811]; 0.796 [0.769, 0.824] | 0.716; 0.717 | 24 of 24 | 2.116 [1.721, 2.602] |
| 4 | 0.823 [0.792, 0.854]; 0.821 [0.783, 0.860] | 0.785 [0.741, 0.831]; 0.771 [0.734, 0.809] | 1.014 [0.989, 1.039]; 0.994 [0.960, 1.028] | 0.873 [0.849, 0.898]; 0.867 [0.844, 0.891] | 0.863; 0.870 | 24 of 24 | 2.755 [2.247, 3.378] |
| 2 | 0.948 [0.931, 0.965]; 0.938 [0.920, 0.956] | 0.877 [0.834, 0.923]; 0.867 [0.832, 0.904] | 1.034 [1.012, 1.056]; 1.029 [1.000, 1.059] | 0.945 [0.922, 0.969]; 0.934 [0.914, 0.955] | 0.969; 0.960 | 21 of 24 | 3.174 [2.548, 3.954] |

`mix` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| rows a batch | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 0.382 [0.309, 0.472]; 0.380 [0.306, 0.471] | 0.751 [0.686, 0.822]; 0.756 [0.702, 0.815] | 1.008 [0.995, 1.021]; 1.005 [0.994, 1.016] | 0.768 [0.708, 0.833]; 0.770 [0.724, 0.818] | 0.497; 0.497 | 24 of 24 | 1 |
| 10 | 0.719 [0.658, 0.785]; 0.711 [0.643, 0.786] | 0.824 [0.795, 0.854]; 0.830 [0.798, 0.864] | 0.995 [0.984, 1.006]; 1.006 [0.991, 1.022] | 0.858 [0.839, 0.877]; 0.864 [0.839, 0.889] | 0.803; 0.805 | 24 of 24 | 1.883 [1.539, 2.303] |
| 4 | 0.869 [0.841, 0.898]; 0.868 [0.831, 0.906] | 0.859 [0.821, 0.899]; 0.844 [0.810, 0.881] | 1.013 [0.990, 1.036]; 1.001 [0.978, 1.025] | 0.919 [0.902, 0.936]; 0.915 [0.895, 0.937] | 0.905; 0.915 | 24 of 24 | 2.275 [1.853, 2.794] |
| 2 | 0.980 [0.965, 0.996]; 0.961 [0.948, 0.975] | 0.913 [0.877, 0.950]; 0.913 [0.882, 0.946] | 1.030 [1.011, 1.049]; 1.027 [1.003, 1.053] | 0.967 [0.947, 0.987]; 0.961 [0.945, 0.978] | 0.999; 0.979 | 16 of 24 | 2.567 [2.071, 3.183] |

## Local reference posterior sd of offset

`theta` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| local reference posterior sd of offset | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.310 [0.247, 0.389]; 0.306 [0.240, 0.390] | 0.690 [0.597, 0.797]; 0.705 [0.644, 0.772] | 1.008 [0.994, 1.023]; 0.999 [0.990, 1.009] | 0.693 [0.629, 0.763]; 0.701 [0.649, 0.758] | 0.412; 0.415 | 24 of 24 | 1 |
| 0.5 | 0.308 [0.243, 0.391]; none | 0.693 [0.625, 0.768]; none | 1.004 [0.993, 1.015]; none | 0.691 [0.634, 0.753]; none | 0.415; none | 24 of 24 | 0.994 [0.951, 1.038] |
| 1 | 0.329 [0.266, 0.406]; none | 0.709 [0.637, 0.788]; none | 1.007 [0.995, 1.020]; none | 0.696 [0.639, 0.758]; none | 0.428; none | 24 of 24 | 1.060 [1.016, 1.106] |
| 2 | 0.362 [0.295, 0.445]; none | 0.683 [0.615, 0.759]; none | 1.003 [0.993, 1.013]; none | 0.698 [0.643, 0.759]; none | 0.468; none | 24 of 24 | 1.168 [1.073, 1.271] |
| 4 | 0.444 [0.372, 0.529]; none | 0.715 [0.641, 0.797]; none | 1.009 [0.996, 1.022]; none | 0.739 [0.695, 0.786]; none | 0.553; none | 24 of 24 | 1.431 [1.183, 1.731] |
| 8 | 0.611 [0.529, 0.706]; 0.609 [0.529, 0.700] | 0.830 [0.757, 0.910]; 0.832 [0.762, 0.909] | 1.005 [0.995, 1.016]; 0.995 [0.980, 1.009] | 0.818 [0.780, 0.858]; 0.817 [0.781, 0.856] | 0.732; 0.724 | 24 of 24 | 1.970 [1.567, 2.477] |

`theta` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| local reference posterior sd of offset | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.397 [0.316, 0.497]; 0.393 [0.309, 0.500] | 0.777 [0.691, 0.873]; 0.785 [0.733, 0.841] | 1.023 [0.968, 1.082]; 1.015 [0.956, 1.078] | 0.793 [0.729, 0.862]; 0.797 [0.752, 0.844] | 0.526; 0.531 | 24 of 24 | 1 |
| 0.5 | 0.398 [0.314, 0.504]; none | 0.775 [0.716, 0.839]; none | 1.018 [0.962, 1.077]; none | 0.787 [0.730, 0.848]; none | 0.534; none | 24 of 24 | 1.004 [0.957, 1.053] |
| 1 | 0.427 [0.348, 0.524]; none | 0.789 [0.726, 0.858]; none | 1.022 [0.966, 1.080]; none | 0.794 [0.736, 0.856]; none | 0.552; none | 24 of 24 | 1.078 [1.029, 1.129] |
| 2 | 0.487 [0.402, 0.591]; none | 0.790 [0.725, 0.861]; none | 1.019 [0.965, 1.076]; none | 0.812 [0.757, 0.871]; none | 0.620; none | 24 of 24 | 1.229 [1.119, 1.349] |
| 4 | 0.599 [0.508, 0.706]; none | 0.811 [0.737, 0.892]; none | 1.019 [0.965, 1.075]; none | 0.854 [0.809, 0.900]; none | 0.735; none | 24 of 24 | 1.510 [1.245, 1.832] |
| 8 | 0.783 [0.683, 0.898]; 0.783 [0.698, 0.879] | 0.925 [0.864, 0.989]; 0.921 [0.856, 0.991] | 1.015 [0.957, 1.077]; 1.010 [0.945, 1.079] | 0.930 [0.893, 0.967]; 0.926 [0.893, 0.961] | 0.929; 0.904 | 18 of 24 | 1.975 [1.551, 2.516] |

`mix` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| local reference posterior sd of offset | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.299 [0.241, 0.369]; 0.296 [0.240, 0.366] | 0.667 [0.592, 0.752]; 0.679 [0.613, 0.752] | 0.993 [0.934, 1.057]; 0.989 [0.933, 1.048] | 0.671 [0.612, 0.736]; 0.678 [0.626, 0.734] | 0.389; 0.386 | 24 of 24 | 1 |
| 0.5 | 0.307 [0.249, 0.378]; none | 0.678 [0.612, 0.752]; none | 0.997 [0.936, 1.061]; none | 0.684 [0.626, 0.746]; none | 0.398; none | 24 of 24 | 1.028 [0.987, 1.071] |
| 1 | 0.327 [0.268, 0.400]; none | 0.693 [0.624, 0.771]; none | 0.993 [0.933, 1.056]; none | 0.686 [0.630, 0.746]; none | 0.420; none | 24 of 24 | 1.096 [1.003, 1.198] |
| 2 | 0.340 [0.279, 0.414]; none | 0.675 [0.605, 0.753]; none | 0.993 [0.935, 1.054]; none | 0.687 [0.633, 0.746]; none | 0.435; none | 24 of 24 | 1.138 [1.012, 1.280] |
| 4 | 0.418 [0.351, 0.498]; none | 0.691 [0.616, 0.774]; none | 0.994 [0.934, 1.057]; none | 0.714 [0.666, 0.765]; none | 0.520; none | 24 of 24 | 1.400 [1.154, 1.699] |
| 8 | 0.539 [0.465, 0.624]; 0.539 [0.466, 0.624] | 0.808 [0.730, 0.895]; 0.815 [0.745, 0.892] | 0.999 [0.936, 1.066]; 0.988 [0.930, 1.048] | 0.784 [0.744, 0.826]; 0.784 [0.749, 0.821] | 0.647; 0.647 | 24 of 24 | 1.804 [1.445, 2.252] |

`mix` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| local reference posterior sd of offset | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.382 [0.309, 0.472]; 0.380 [0.306, 0.471] | 0.751 [0.686, 0.822]; 0.756 [0.702, 0.815] | 1.008 [0.995, 1.021]; 1.005 [0.994, 1.016] | 0.768 [0.708, 0.833]; 0.770 [0.724, 0.818] | 0.497; 0.497 | 24 of 24 | 1 |
| 0.5 | 0.397 [0.324, 0.486]; none | 0.758 [0.704, 0.816]; none | 1.011 [0.997, 1.025]; none | 0.779 [0.723, 0.839]; none | 0.511; none | 24 of 24 | 1.039 [0.998, 1.081] |
| 1 | 0.426 [0.351, 0.517]; none | 0.772 [0.712, 0.837]; none | 1.007 [0.996, 1.018]; none | 0.782 [0.728, 0.840]; none | 0.542; none | 24 of 24 | 1.115 [1.010, 1.230] |
| 2 | 0.457 [0.380, 0.550]; none | 0.781 [0.715, 0.852]; none | 1.008 [0.998, 1.018]; none | 0.799 [0.745, 0.857]; none | 0.576; none | 24 of 24 | 1.197 [1.064, 1.347] |
| 4 | 0.564 [0.481, 0.662]; none | 0.784 [0.707, 0.868]; none | 1.004 [0.991, 1.016]; none | 0.825 [0.779, 0.874]; none | 0.688; none | 24 of 24 | 1.478 [1.220, 1.790] |
| 8 | 0.691 [0.607, 0.786]; 0.694 [0.614, 0.784] | 0.900 [0.837, 0.969]; 0.902 [0.840, 0.969] | 1.009 [0.996, 1.022]; 1.003 [0.995, 1.011] | 0.890 [0.855, 0.927]; 0.889 [0.858, 0.920] | 0.812; 0.808 | 24 of 24 | 1.809 [1.437, 2.276] |

At 8 sd a return can move a coordinate by 0.15 or more, the distance at which this study itself calls two levels different; the share of such returns is in the table of the streams.

## Parameters

`theta` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| parameters | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 0.310 [0.247, 0.389]; 0.306 [0.240, 0.390] | 0.690 [0.597, 0.797]; 0.705 [0.644, 0.772] | 1.008 [0.994, 1.023]; 0.999 [0.990, 1.009] | 0.693 [0.629, 0.763]; 0.701 [0.649, 0.758] | 0.412; 0.415 | 24 of 24 | 1 |
| 2 | 0.574 [0.521, 0.632]; none | 0.833 [0.803, 0.863]; none | 1.045 [0.997, 1.095]; none | 0.797 [0.740, 0.858]; none | 0.647; none | 24 of 24 | 1.851 [1.452, 2.359] |
| 1 | 0.814 [0.784, 0.845]; none | 0.926 [0.913, 0.940]; none | 1.017 [0.996, 1.039]; none | 0.910 [0.893, 0.927]; none | 0.853; none | 24 of 24 | 2.625 [2.087, 3.301] |

`theta` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| parameters | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 0.397 [0.316, 0.497]; 0.393 [0.309, 0.500] | 0.777 [0.691, 0.873]; 0.785 [0.733, 0.841] | 1.023 [0.968, 1.082]; 1.015 [0.956, 1.078] | 0.793 [0.729, 0.862]; 0.797 [0.752, 0.844] | 0.526; 0.531 | 24 of 24 | 1 |
| 2 | 0.609 [0.562, 0.661]; none | 0.835 [0.807, 0.863]; none | 1.049 [0.998, 1.102]; none | 0.829 [0.788, 0.873]; none | 0.675; none | 24 of 24 | 1.537 [1.212, 1.949] |
| 1 | 0.823 [0.794, 0.853]; none | 0.922 [0.908, 0.937]; none | 1.015 [0.991, 1.039]; none | 0.914 [0.898, 0.929]; none | 0.860; none | 24 of 24 | 2.075 [1.652, 2.607] |

`mix` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| parameters | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 0.299 [0.241, 0.369]; 0.296 [0.240, 0.366] | 0.667 [0.592, 0.752]; 0.679 [0.613, 0.752] | 0.993 [0.934, 1.057]; 0.989 [0.933, 1.048] | 0.671 [0.612, 0.736]; 0.678 [0.626, 0.734] | 0.389; 0.386 | 24 of 24 | 1 |
| 2 | 0.563 [0.499, 0.634]; none | 0.829 [0.796, 0.864]; none | 1.041 [0.995, 1.089]; none | 0.785 [0.721, 0.855]; none | 0.653; none | 24 of 24 | 1.885 [1.485, 2.394] |
| 1 | 0.813 [0.782, 0.845]; none | 0.931 [0.917, 0.944]; none | 1.017 [0.996, 1.038]; none | 0.909 [0.890, 0.929]; none | 0.853; none | 24 of 24 | 2.722 [2.196, 3.375] |

`mix` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| parameters | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 0.382 [0.309, 0.472]; 0.380 [0.306, 0.471] | 0.751 [0.686, 0.822]; 0.756 [0.702, 0.815] | 1.008 [0.995, 1.021]; 1.005 [0.994, 1.016] | 0.768 [0.708, 0.833]; 0.770 [0.724, 0.818] | 0.497; 0.497 | 24 of 24 | 1 |
| 2 | 0.598 [0.548, 0.652]; none | 0.831 [0.801, 0.863]; none | 1.045 [0.998, 1.095]; none | 0.817 [0.773, 0.864]; none | 0.666; none | 24 of 24 | 1.565 [1.249, 1.962] |
| 1 | 0.822 [0.792, 0.852]; none | 0.927 [0.913, 0.941]; none | 1.015 [0.994, 1.036]; none | 0.913 [0.896, 0.931]; none | 0.860; none | 24 of 24 | 2.152 [1.737, 2.666] |

## Two cells beside the question, no word

`theta` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| cell | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 rows, residual variance told | 0.679 [0.650, 0.709]; none | 0.433 [0.379, 0.495]; none | 1.023 [0.995, 1.051]; none | 0.737 [0.705, 0.771]; none | 0.717; none | 24 of 24 | 2.188 [1.769, 2.707] |
| 1 parameter, 4 rows | 0.882 [0.834, 0.933]; none | 0.900 [0.852, 0.951]; none | 1.072 [1.011, 1.137]; none | 0.949 [0.920, 0.980]; none | 0.946; none | 22 of 24 | 2.844 [2.255, 3.588] |

`theta` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| cell | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 rows, residual variance told | 0.736 [0.703, 0.771]; none | 0.552 [0.486, 0.626]; none | 1.017 [0.986, 1.048]; none | 0.818 [0.782, 0.855]; none | 0.780; none | 24 of 24 | 1.857 [1.503, 2.295] |
| 1 parameter, 4 rows | 0.917 [0.877, 0.959]; none | 0.945 [0.910, 0.981]; none | 1.032 [0.992, 1.074]; none | 0.975 [0.954, 0.996]; none | 0.970; none | 22 of 24 | 2.313 [1.838, 2.909] |

`mix` / `reset`, geometric mean and 95 %: ordinary runs; large runs

| cell | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 rows, residual variance told | 0.661 [0.633, 0.691]; none | 0.397 [0.345, 0.456]; none | 1.038 [1.009, 1.067]; none | 0.727 [0.698, 0.757]; none | 0.698; none | 24 of 24 | 2.215 [1.816, 2.703] |
| 1 parameter, 4 rows | 0.857 [0.803, 0.915]; none | 0.864 [0.799, 0.935]; none | 1.110 [1.020, 1.209]; none | 0.932 [0.895, 0.970]; none | 0.930; none | 22 of 24 | 2.870 [2.303, 3.577] |

`mix` / `pooled`, geometric mean and 95 %: ordinary runs; large runs

| cell | RET | LATE | FIRST | ALL | RET: upper end that decides Q1 and Q2, 1 - 0.05 / 3 | RET: streams below 1 | RET: this ratio / the base's, 95 %, no word |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 rows, residual variance told | 0.718 [0.685, 0.752]; none | 0.506 [0.441, 0.579]; none | 1.032 [1.009, 1.055]; none | 0.806 [0.772, 0.841]; none | 0.760; none | 24 of 24 | 1.880 [1.545, 2.287] |
| 1 parameter, 4 rows | 0.891 [0.851, 0.933]; none | 0.907 [0.856, 0.961]; none | 1.070 [1.022, 1.119]; none | 0.957 [0.931, 0.984]; none | 0.943; none | 23 of 24 | 2.333 [1.881, 2.895] |

RET: the first two batches of returns; LATE: the other eight; FIRST: the first two of new regimes without the opening one; ALL: all batches.  Two batches are 40 rows in the base and 4 with 2 rows a batch.

## Theta, mean RMSE over the streams, box units (0 to 3): ordinary; large runs

| cell |  | arm | RET | LATE | FIRST | ALL | recorded changes a run, 14 true |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BASE | 20 rows a batch; 0 local reference posterior sd of offset; 5 parameters | `reset` | 0.329; 0.327 | 0.148; 0.148 | 0.291; 0.293 | 0.200; 0.201 | 16.4 |
| BASE | 20 rows a batch; 0 local reference posterior sd of offset; 5 parameters | `pooled` | 0.262; 0.261 | 0.127; 0.130 | 0.286; 0.289 | 0.175; 0.177 | 16.5 |
| BASE | 20 rows a batch; 0 local reference posterior sd of offset; 5 parameters | `theta` | 0.116; 0.119 | 0.100; 0.103 | 0.295; 0.294 | 0.141; 0.143 | 19.1 |
| BASE | 20 rows a batch; 0 local reference posterior sd of offset; 5 parameters | `mix` | 0.110; 0.110 | 0.097; 0.099 | 0.289; 0.290 | 0.138; 0.139 | 19.1 |
| R10 | 10 rows a batch | `reset` | 0.576; 0.576 | 0.352; 0.349 | 0.559; 0.560 | 0.411; 0.407 | 34.3 |
| R10 | 10 rows a batch | `pooled` | 0.509; 0.509 | 0.316; 0.316 | 0.543; 0.547 | 0.377; 0.376 | 34.8 |
| R10 | 10 rows a batch | `theta` | 0.398; 0.402 | 0.277; 0.274 | 0.554; 0.560 | 0.340; 0.339 | 38.0 |
| R10 | 10 rows a batch | `mix` | 0.378; 0.376 | 0.261; 0.265 | 0.541; 0.552 | 0.326; 0.328 | 37.9 |
| R4 | 4 rows a batch | `reset` | 0.717; 0.713 | 0.493; 0.493 | 0.684; 0.692 | 0.548; 0.545 | 38.0 |
| R4 | 4 rows a batch | `pooled` | 0.680; 0.675 | 0.453; 0.452 | 0.684; 0.688 | 0.522; 0.517 | 39.5 |
| R4 | 4 rows a batch | `theta` | 0.601; 0.603 | 0.399; 0.397 | 0.705; 0.683 | 0.486; 0.482 | 39.5 |
| R4 | 4 rows a batch | `mix` | 0.592; 0.588 | 0.392; 0.384 | 0.693; 0.687 | 0.480; 0.474 | 38.9 |
| R2 | 2 rows a batch | `reset` | 0.771; 0.764 | 0.604; 0.597 | 0.754; 0.757 | 0.642; 0.635 | 38.0 |
| R2 | 2 rows a batch | `pooled` | 0.746; 0.746 | 0.582; 0.568 | 0.759; 0.758 | 0.628; 0.618 | 38.9 |
| R2 | 2 rows a batch | `theta` | 0.735; 0.725 | 0.542; 0.532 | 0.769; 0.771 | 0.610; 0.601 | 38.8 |
| R2 | 2 rows a batch | `mix` | 0.731; 0.717 | 0.535; 0.522 | 0.780; 0.779 | 0.608; 0.595 | 38.3 |
| K0.5 | 0.5 local reference posterior sd of offset | `reset` | 0.331; - | 0.150; - | 0.291; - | 0.202; - | 16.5 |
| K0.5 | 0.5 local reference posterior sd of offset | `pooled` | 0.262; - | 0.132; - | 0.286; - | 0.177; - | 16.6 |
| K0.5 | 0.5 local reference posterior sd of offset | `theta` | 0.120; - | 0.104; - | 0.293; - | 0.143; - | 18.7 |
| K0.5 | 0.5 local reference posterior sd of offset | `mix` | 0.115; - | 0.101; - | 0.291; - | 0.141; - | 19.1 |
| K1 | 1 local reference posterior sd of offset | `reset` | 0.332; - | 0.151; - | 0.291; - | 0.202; - | 16.7 |
| K1 | 1 local reference posterior sd of offset | `pooled` | 0.262; - | 0.134; - | 0.286; - | 0.178; - | 16.8 |
| K1 | 1 local reference posterior sd of offset | `theta` | 0.124; - | 0.107; - | 0.294; - | 0.145; - | 19.3 |
| K1 | 1 local reference posterior sd of offset | `mix` | 0.122; - | 0.104; - | 0.289; - | 0.142; - | 19.3 |
| K2 | 2 local reference posterior sd of offset | `reset` | 0.341; - | 0.159; - | 0.291; - | 0.207; - | 17.0 |
| K2 | 2 local reference posterior sd of offset | `pooled` | 0.262; - | 0.138; - | 0.286; - | 0.180; - | 17.2 |
| K2 | 2 local reference posterior sd of offset | `theta` | 0.140; - | 0.111; - | 0.292; - | 0.148; - | 19.3 |
| K2 | 2 local reference posterior sd of offset | `mix` | 0.130; - | 0.109; - | 0.289; - | 0.146; - | 19.5 |
| K4 | 4 local reference posterior sd of offset | `reset` | 0.348; - | 0.164; - | 0.291; - | 0.210; - | 17.3 |
| K4 | 4 local reference posterior sd of offset | `pooled` | 0.267; - | 0.142; - | 0.287; - | 0.183; - | 17.4 |
| K4 | 4 local reference posterior sd of offset | `theta` | 0.173; - | 0.116; - | 0.294; - | 0.157; - | 19.0 |
| K4 | 4 local reference posterior sd of offset | `mix` | 0.163; - | 0.113; - | 0.290; - | 0.153; - | 18.9 |
| K8 | 8 local reference posterior sd of offset | `reset` | 0.350; 0.351 | 0.152; 0.149 | 0.291; 0.294 | 0.206; 0.206 | 17.1 |
| K8 | 8 local reference posterior sd of offset | `pooled` | 0.278; 0.278 | 0.134; 0.133 | 0.287; 0.288 | 0.181; 0.182 | 17.4 |
| K8 | 8 local reference posterior sd of offset | `theta` | 0.225; 0.224 | 0.123; 0.121 | 0.293; 0.293 | 0.168; 0.168 | 17.9 |
| K8 | 8 local reference posterior sd of offset | `mix` | 0.199; 0.200 | 0.119; 0.118 | 0.291; 0.289 | 0.161; 0.161 | 17.9 |
| P2 | 2 parameters | `reset` | 0.077; - | 0.035; - | 0.086; - | 0.050; - | 14.3 |
| P2 | 2 parameters | `pooled` | 0.071; - | 0.035; - | 0.085; - | 0.048; - | 14.2 |
| P2 | 2 parameters | `theta` | 0.043; - | 0.029; - | 0.089; - | 0.040; - | 14.7 |
| P2 | 2 parameters | `mix` | 0.042; - | 0.029; - | 0.089; - | 0.040; - | 14.6 |
| P1 | 1 parameters | `reset` | 0.052; - | 0.021; - | 0.037; - | 0.029; - | 14.1 |
| P1 | 1 parameters | `pooled` | 0.051; - | 0.021; - | 0.037; - | 0.029; - | 14.2 |
| P1 | 1 parameters | `theta` | 0.043; - | 0.020; - | 0.037; - | 0.027; - | 14.2 |
| P1 | 1 parameters | `mix` | 0.043; - | 0.020; - | 0.038; - | 0.027; - | 14.2 |
| N4 | 4 rows, residual variance told | `reset` | 0.711; - | 0.402; - | 0.677; - | 0.475; - | 20.3 |
| N4 | 4 rows, residual variance told | `pooled` | 0.656; - | 0.320; - | 0.681; - | 0.430; - | 19.6 |
| N4 | 4 rows, residual variance told | `theta` | 0.485; - | 0.185; - | 0.694; - | 0.353; - | 17.6 |
| N4 | 4 rows, residual variance told | `mix` | 0.473; - | 0.170; - | 0.703; - | 0.348; - | 17.3 |
| C4 | 1 parameter, 4 rows | `reset` | 0.371; - | 0.207; - | 0.449; - | 0.267; - | 20.6 |
| C4 | 1 parameter, 4 rows | `pooled` | 0.362; - | 0.197; - | 0.459; - | 0.261; - | 20.6 |
| C4 | 1 parameter, 4 rows | `theta` | 0.337; - | 0.188; - | 0.475; - | 0.256; - | 19.9 |
| C4 | 1 parameter, 4 rows | `mix` | 0.328; - | 0.182; - | 0.486; - | 0.252; - | 20.2 |

## Batch by batch after a return, ordinary runs, no word

| cell | ratio | batch 1 | batch 2 | batch 3 | batch 4 | batch 5 | batch 6 | batch 7 | batch 8 | batch 9 | batch 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BASE | `theta` / `reset` | 0.28 | 0.32 | 0.50 | 0.63 | 0.64 | 0.76 | 0.67 | 0.80 | 0.72 | 0.83 |
| BASE | `theta` / `pooled` | 0.38 | 0.40 | 0.60 | 0.72 | 0.73 | 0.80 | 0.76 | 0.87 | 0.81 | 0.85 |
| BASE | `mix` / `reset` | 0.27 | 0.32 | 0.50 | 0.66 | 0.66 | 0.72 | 0.67 | 0.77 | 0.69 | 0.83 |
| BASE | `mix` / `pooled` | 0.36 | 0.40 | 0.61 | 0.75 | 0.75 | 0.76 | 0.75 | 0.83 | 0.77 | 0.85 |
| R10 | `theta` / `reset` | 0.66 | 0.62 | 0.67 | 0.72 | 0.70 | 0.77 | 0.71 | 0.83 | 0.73 | 0.74 |
| R10 | `theta` / `pooled` | 0.75 | 0.72 | 0.78 | 0.83 | 0.81 | 0.90 | 0.79 | 0.86 | 0.84 | 0.88 |
| R10 | `mix` / `reset` | 0.63 | 0.58 | 0.64 | 0.66 | 0.67 | 0.71 | 0.70 | 0.82 | 0.66 | 0.68 |
| R10 | `mix` / `pooled` | 0.72 | 0.67 | 0.74 | 0.76 | 0.78 | 0.84 | 0.78 | 0.85 | 0.77 | 0.81 |
| R4 | `theta` / `reset` | 0.86 | 0.79 | 0.77 | 0.75 | 0.76 | 0.80 | 0.79 | 0.80 | 0.80 | 0.81 |
| R4 | `theta` / `pooled` | 0.90 | 0.84 | 0.86 | 0.85 | 0.84 | 0.85 | 0.84 | 0.87 | 0.88 | 0.89 |
| R4 | `mix` / `reset` | 0.85 | 0.78 | 0.76 | 0.73 | 0.73 | 0.79 | 0.80 | 0.81 | 0.84 | 0.79 |
| R4 | `mix` / `pooled` | 0.89 | 0.83 | 0.85 | 0.83 | 0.80 | 0.84 | 0.85 | 0.88 | 0.92 | 0.86 |
| R2 | `theta` / `reset` | 0.97 | 0.94 | 0.90 | 0.89 | 0.88 | 0.88 | 0.89 | 0.89 | 0.88 | 0.88 |
| R2 | `theta` / `pooled` | 1.00 | 0.97 | 0.94 | 0.94 | 0.92 | 0.90 | 0.91 | 0.93 | 0.93 | 0.92 |
| R2 | `mix` / `reset` | 0.96 | 0.93 | 0.91 | 0.88 | 0.86 | 0.88 | 0.88 | 0.88 | 0.85 | 0.85 |
| R2 | `mix` / `pooled` | 0.99 | 0.97 | 0.94 | 0.93 | 0.90 | 0.90 | 0.91 | 0.92 | 0.90 | 0.89 |
| K0.5 | `theta` / `reset` | 0.28 | 0.31 | 0.52 | 0.65 | 0.64 | 0.76 | 0.68 | 0.77 | 0.73 | 0.85 |
| K0.5 | `theta` / `pooled` | 0.38 | 0.41 | 0.64 | 0.74 | 0.75 | 0.80 | 0.76 | 0.85 | 0.79 | 0.86 |
| K0.5 | `mix` / `reset` | 0.27 | 0.31 | 0.50 | 0.65 | 0.64 | 0.74 | 0.68 | 0.76 | 0.72 | 0.83 |
| K0.5 | `mix` / `pooled` | 0.37 | 0.41 | 0.61 | 0.74 | 0.74 | 0.78 | 0.76 | 0.83 | 0.77 | 0.85 |
| K1 | `theta` / `reset` | 0.30 | 0.34 | 0.53 | 0.62 | 0.67 | 0.76 | 0.73 | 0.79 | 0.77 | 0.85 |
| K1 | `theta` / `pooled` | 0.40 | 0.45 | 0.64 | 0.71 | 0.77 | 0.81 | 0.76 | 0.89 | 0.78 | 0.87 |
| K1 | `mix` / `reset` | 0.29 | 0.35 | 0.51 | 0.62 | 0.66 | 0.74 | 0.73 | 0.77 | 0.76 | 0.86 |
| K1 | `mix` / `pooled` | 0.39 | 0.47 | 0.62 | 0.70 | 0.76 | 0.78 | 0.76 | 0.86 | 0.77 | 0.87 |
| K2 | `theta` / `reset` | 0.32 | 0.37 | 0.50 | 0.62 | 0.65 | 0.75 | 0.70 | 0.76 | 0.77 | 0.87 |
| K2 | `theta` / `pooled` | 0.44 | 0.50 | 0.65 | 0.75 | 0.73 | 0.78 | 0.79 | 0.88 | 0.83 | 0.91 |
| K2 | `mix` / `reset` | 0.30 | 0.35 | 0.49 | 0.60 | 0.68 | 0.75 | 0.71 | 0.76 | 0.75 | 0.86 |
| K2 | `mix` / `pooled` | 0.42 | 0.47 | 0.64 | 0.73 | 0.76 | 0.78 | 0.80 | 0.88 | 0.81 | 0.90 |
| K4 | `theta` / `reset` | 0.41 | 0.43 | 0.54 | 0.65 | 0.67 | 0.74 | 0.74 | 0.80 | 0.82 | 0.86 |
| K4 | `theta` / `pooled` | 0.56 | 0.58 | 0.67 | 0.81 | 0.80 | 0.80 | 0.85 | 0.91 | 0.87 | 0.92 |
| K4 | `mix` / `reset` | 0.38 | 0.43 | 0.55 | 0.61 | 0.67 | 0.72 | 0.75 | 0.78 | 0.79 | 0.84 |
| K4 | `mix` / `pooled` | 0.52 | 0.58 | 0.69 | 0.75 | 0.80 | 0.78 | 0.86 | 0.89 | 0.84 | 0.90 |
| K8 | `theta` / `reset` | 0.56 | 0.63 | 0.75 | 0.80 | 0.75 | 0.87 | 0.91 | 0.93 | 0.94 | 0.94 |
| K8 | `theta` / `pooled` | 0.77 | 0.82 | 0.91 | 0.95 | 0.87 | 0.96 | 0.96 | 1.01 | 0.96 | 0.95 |
| K8 | `mix` / `reset` | 0.49 | 0.58 | 0.69 | 0.77 | 0.71 | 0.86 | 0.92 | 0.94 | 0.93 | 0.93 |
| K8 | `mix` / `pooled` | 0.67 | 0.74 | 0.84 | 0.91 | 0.82 | 0.95 | 0.97 | 1.02 | 0.95 | 0.94 |
| P2 | `theta` / `reset` | 0.52 | 0.68 | 0.75 | 0.81 | 0.85 | 0.85 | 0.86 | 0.89 | 0.90 | 0.91 |
| P2 | `theta` / `pooled` | 0.55 | 0.69 | 0.76 | 0.80 | 0.84 | 0.84 | 0.86 | 0.89 | 0.91 | 0.91 |
| P2 | `mix` / `reset` | 0.52 | 0.67 | 0.75 | 0.81 | 0.84 | 0.84 | 0.86 | 0.89 | 0.89 | 0.91 |
| P2 | `mix` / `pooled` | 0.55 | 0.68 | 0.76 | 0.80 | 0.84 | 0.84 | 0.86 | 0.89 | 0.90 | 0.91 |
| P1 | `theta` / `reset` | 0.79 | 0.86 | 0.90 | 0.91 | 0.93 | 0.93 | 0.95 | 0.94 | 0.96 | 0.96 |
| P1 | `theta` / `pooled` | 0.80 | 0.86 | 0.89 | 0.91 | 0.93 | 0.93 | 0.94 | 0.94 | 0.96 | 0.96 |
| P1 | `mix` / `reset` | 0.79 | 0.86 | 0.90 | 0.91 | 0.94 | 0.94 | 0.95 | 0.94 | 0.96 | 0.96 |
| P1 | `mix` / `pooled` | 0.80 | 0.86 | 0.90 | 0.91 | 0.93 | 0.93 | 0.94 | 0.94 | 0.96 | 0.96 |
| N4 | `theta` / `reset` | 0.75 | 0.54 | 0.42 | 0.36 | 0.39 | 0.43 | 0.41 | 0.42 | 0.49 | 0.50 |
| N4 | `theta` / `pooled` | 0.80 | 0.61 | 0.50 | 0.45 | 0.51 | 0.58 | 0.56 | 0.57 | 0.69 | 0.66 |
| N4 | `mix` / `reset` | 0.75 | 0.50 | 0.38 | 0.35 | 0.34 | 0.36 | 0.36 | 0.40 | 0.45 | 0.46 |
| N4 | `mix` / `pooled` | 0.79 | 0.57 | 0.45 | 0.44 | 0.44 | 0.48 | 0.49 | 0.54 | 0.63 | 0.62 |
| C4 | `theta` / `reset` | 0.90 | 0.87 | 0.82 | 0.88 | 1.02 | 0.92 | 0.90 | 0.92 | 0.92 | 0.92 |
| C4 | `theta` / `pooled` | 0.92 | 0.93 | 0.86 | 0.93 | 1.03 | 0.93 | 0.95 | 0.98 | 0.94 | 0.97 |
| C4 | `mix` / `reset` | 0.88 | 0.83 | 0.79 | 0.85 | 1.01 | 0.91 | 0.88 | 0.89 | 0.90 | 0.90 |
| C4 | `mix` / `pooled` | 0.90 | 0.89 | 0.83 | 0.89 | 1.01 | 0.92 | 0.93 | 0.94 | 0.93 | 0.95 |

## `mix` / `theta`, no word: ordinary; large runs, geometric mean and 95 %

| cell | RET | LATE | FIRST | ALL |
| --- | --- | --- | --- | --- |
| BASE | 0.963 [0.897, 1.034]; 0.968 [0.908, 1.032] | 0.967 [0.892, 1.049]; 0.963 [0.933, 0.993] | 0.985 [0.930, 1.044]; 0.990 [0.932, 1.052] | 0.969 [0.929, 1.010]; 0.966 [0.942, 0.991] |
| R10 | 0.950 [0.914, 0.988]; 0.927 [0.888, 0.968] | 0.947 [0.916, 0.980]; 0.968 [0.942, 0.994] | 0.974 [0.954, 0.994]; 0.982 [0.959, 1.005] | 0.960 [0.944, 0.975]; 0.965 [0.947, 0.984] |
| R4 | 0.984 [0.966, 1.002]; 0.976 [0.955, 0.998] | 0.984 [0.952, 1.018]; 0.968 [0.941, 0.996] | 0.982 [0.967, 0.998]; 1.009 [0.987, 1.030] | 0.986 [0.969, 1.004]; 0.983 [0.966, 1.001] |
| R2 | 0.994 [0.979, 1.009]; 0.988 [0.978, 0.999] | 0.988 [0.968, 1.007]; 0.981 [0.964, 0.998] | 1.016 [0.995, 1.038]; 1.009 [0.994, 1.025] | 0.997 [0.980, 1.014]; 0.990 [0.979, 1.002] |
| K0.5 | 0.996 [0.923, 1.076]; none | 0.979 [0.945, 1.014]; none | 0.993 [0.937, 1.051]; none | 0.990 [0.965, 1.015]; none |
| K1 | 0.996 [0.923, 1.075]; none | 0.978 [0.946, 1.012]; none | 0.986 [0.930, 1.044]; none | 0.985 [0.964, 1.007]; none |
| K2 | 0.938 [0.876, 1.005]; none | 0.988 [0.946, 1.032]; none | 0.990 [0.937, 1.046]; none | 0.984 [0.958, 1.011]; none |
| K4 | 0.942 [0.894, 0.992]; none | 0.967 [0.921, 1.014]; none | 0.985 [0.932, 1.042]; none | 0.967 [0.939, 0.995]; none |
| K8 | 0.882 [0.821, 0.947]; 0.886 [0.839, 0.936] | 0.974 [0.948, 1.000]; 0.979 [0.957, 1.002] | 0.994 [0.935, 1.055]; 0.993 [0.931, 1.059] | 0.958 [0.935, 0.981]; 0.959 [0.940, 0.979] |
| P2 | 0.981 [0.939, 1.025]; none | 0.996 [0.987, 1.005]; none | 0.996 [0.988, 1.005]; none | 0.985 [0.967, 1.004]; none |
| P1 | 0.999 [0.991, 1.007]; none | 1.005 [1.000, 1.009]; none | 1.000 [0.991, 1.009]; none | 1.000 [0.995, 1.004]; none |
| N4 | 0.975 [0.961, 0.989]; none | 0.916 [0.840, 0.998]; none | 1.015 [0.997, 1.033]; none | 0.986 [0.955, 1.017]; none |
| C4 | 0.971 [0.950, 0.993]; none | 0.960 [0.936, 0.986]; none | 1.036 [0.991, 1.083]; none | 0.982 [0.972, 0.992]; none |

## What the laws recognise

| cell | law | at a return: P(the right level), first / second batch | P(a wrong level) | at a new regime: P(new) | false returns |
| --- | --- | --- | --- | --- | --- |
| BASE | `theta` | 0.94 / 0.97 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| BASE | `mix` | 0.93 / 0.97 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| R10 | `theta` | 0.64 / 0.76 | 0.01 / 0.00 | 0.92 / 0.97 | 2 of 192 |
| R10 | `mix` | 0.62 / 0.75 | 0.01 / 0.00 | 0.93 / 0.97 | 2 of 192 |
| R4 | `theta` | 0.27 / 0.41 | 0.11 / 0.10 | 0.51 / 0.71 | 10 of 192 |
| R4 | `mix` | 0.28 / 0.42 | 0.09 / 0.09 | 0.53 / 0.72 | 8 of 192 |
| R2 | `theta` | 0.07 / 0.15 | 0.11 / 0.16 | 0.21 / 0.32 | 8 of 192 |
| R2 | `mix` | 0.06 / 0.13 | 0.11 / 0.17 | 0.20 / 0.32 | 8 of 192 |
| K0.5 | `theta` | 0.94 / 0.97 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K0.5 | `mix` | 0.93 / 0.97 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K1 | `theta` | 0.94 / 0.97 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K1 | `mix` | 0.93 / 0.96 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K2 | `theta` | 0.93 / 0.96 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K2 | `mix` | 0.92 / 0.96 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K4 | `theta` | 0.90 / 0.95 | 0.00 / 0.00 | 0.98 / 0.99 | 0 of 192 |
| K4 | `mix` | 0.89 / 0.94 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| K8 | `theta` | 0.78 / 0.83 | 0.00 / 0.00 | 0.98 / 0.99 | 0 of 192 |
| K8 | `mix` | 0.73 / 0.77 | 0.00 / 0.00 | 0.99 / 1.00 | 0 of 192 |
| P2 | `theta` | 0.91 / 0.94 | 0.01 / 0.00 | 0.91 / 0.95 | 5 of 192 |
| P2 | `mix` | 0.90 / 0.93 | 0.01 / 0.00 | 0.91 / 0.95 | 5 of 192 |
| P1 | `theta` | 0.69 / 0.75 | 0.01 / 0.01 | 0.94 / 0.95 | 4 of 192 |
| P1 | `mix` | 0.68 / 0.74 | 0.01 / 0.01 | 0.95 / 0.95 | 4 of 192 |
| N4 | `theta` | 0.36 / 0.64 | 0.08 / 0.06 | 0.47 / 0.66 | 20 of 192 |
| N4 | `mix` | 0.36 / 0.64 | 0.07 / 0.05 | 0.48 / 0.68 | 12 of 192 |
| C4 | `theta` | 0.31 / 0.40 | 0.08 / 0.08 | 0.53 / 0.67 | 14 of 192 |
| C4 | `mix` | 0.31 / 0.40 | 0.08 / 0.08 | 0.53 / 0.67 | 17 of 192 |

## The streams

| cell | s_t^2 used, mean | residual variance, truth | returns that move a coordinate by 0.15 or more | levels drawn anew after 40 directions | offset, largest coordinate, box units: min, median, max | levels refused | directions drawn, for returns | batches where another basin fits better |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BASE | 0.085 | 0.124 | - | 0, in 0 of 24 streams | - | 66 of 186 | - | 0.83 % |
| R10 | 0.052 | 0.124 | - | 0, in 0 of 24 streams | - | 66 of 186 | - | the base's |
| R4 | 0.041 | 0.124 | - | 0, in 0 of 24 streams | - | 66 of 186 | - | the base's |
| R2 | 0.040 | 0.124 | - | 0, in 0 of 24 streams | - | 66 of 186 | - | the base's |
| K0.5 | 0.085 | 0.124 | 0 of 240 | 0, in 0 of 24 streams | 0.01, 0.01, 0.05 | 66 of 186 | 264 for 240 | 0.56 % |
| K1 | 0.085 | 0.124 | 0 of 240 | 0, in 0 of 24 streams | 0.01, 0.02, 0.09 | 66 of 186 | 274 for 240 | 0.28 % |
| K2 | 0.085 | 0.124 | 0 of 240 | 0, in 0 of 24 streams | 0.03, 0.05, 0.15 | 66 of 186 | 319 for 240 | 0.28 % |
| K4 | 0.085 | 0.124 | 16 of 240 | 0, in 0 of 24 streams | 0.05, 0.09, 0.26 | 66 of 186 | 346 for 240 | 0.28 % |
| K8 | 0.085 | 0.125 | 196 of 240 | 0, in 0 of 24 streams | 0.10, 0.19, 0.82 | 66 of 186 | 553 for 240 | 0.83 % |
| P2 | 0.113 | 0.126 | - | 0, in 0 of 24 streams | - | 1 of 124 | - | 0.00 % |
| P1 | 0.134 | 0.140 | - | 0, in 0 of 24 streams | - | 0 of 160 | - | 0.00 % |
| N4 | 0.124 | 0.124 | - | 0, in 0 of 24 streams | - | 66 of 186 | - | the base's |
| C4 | 0.100 | 0.140 | - | 0, in 0 of 24 streams | - | 0 of 160 | - | the base's |

A stream whose levels were drawn anew has other thetas than the base's stream of that seed.

The noise rule's s_t^2 lies below the residual variance with 20 rows already and further below with fewer (table above), so the filter is too sure of every batch.  Factor "rows" therefore changes two things, the number of rows and the quality of s_t^2.  N4 is R4 with the rule replaced by the true residual variance: it measures that replacement at 4 rows and nothing else.

## What may not be said

Nothing about values between or beyond the tested ones, about two factors at once (C4 is one such cell, without a word), other lengths or numbers of regimes, clustered levels, errors that change (v5.33), drift, or a real plant.  An offset in local reference posterior sd is no offset in the unit of a parameter, and the sd is another one for other rows.  Where no gain is found with one parameter: not that nothing is left to gain.  Not that `mix` against `pooled` shows what recognition is worth.  "No harm shown" is not "no harm".  Not one number for the whole range.  Scores are against the generating theta, which passed the stated screens.  Not that one law holds over a wider range than the other: nobody asked that here (v5.34 did, about other things).  Which law becomes the main method is the owner's decision.
