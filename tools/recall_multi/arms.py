"""The arms of v5.24, stage 1, on one stream (docs/notes/v524_spec.md, "Arms", "The paper's code", "Streams").

    X    the existing filter (dim_screen.ThetaPF: coordinate jumps, blind)            B    joint jump, blind, half of the particles redrawn uniformly
    G0   guided jump sample, no memory                                                G0+  G0 with 256 more stay particles per regime of the family
    GP   G0 with memory as PROPOSAL (same target)                                     GM   memory as PRIOR
    R2   change points given: restart from the prior by a guided sample, then G0      R3   change points and regime names given
    R1, V1, V2   the independent review's own code (review_arms.py)
    GS   GM with, at every batch, the archive that GM had at that batch on the NEXT stream of its cell: the same number of clouds, no true recurrence
    G0t, GMt   G0 and GM with the Student mixture (2,048 points)                      E    exact filter, without change points and with restarts
    P..  the paper's code (paper_arms.py)
At d = 5 the arms of TWO run at two budgets (Amendment 2): the name alone is 4,096/512 stay/jump points, the name with "x4" 16,384/2,048.
Every arm computes, and is charged, the whole jump sample it uses."""
from __future__ import annotations

import math
import time
from dataclasses import replace

import numpy as np

from calib.recall.dim_screen import ThetaPF, norm_w, systematic as existing_systematic

from . import exact, filters, review_arms, streams
from .filters import ATOMS, Settings
from .jump import SEARCH, STEPS
from .model import H, Likelihood, normalised

REPS = 2
G0 = Settings()
LARGER = "x4"                                             # the end of an arm's name at the larger budget: four times the particles, and random numbers of its own
G0_LARGER = replace(G0, stay=16384, jump=2048, start=16384, size=4)
BLIND = 8192                                              # particles of X and B: not less than GM's evaluations with five clouds, a Jacobian call counted as two, in steps of 4,096 ...
BLIND_UNSEEN = 12288                                      # ... in family U, where GM holds up to fifteen clouds
BLIND_LARGER = 24576                                      # ... at the larger budget, by the same rule in every family
STUDENT_POINTS = 2048

EVERY = ("X", "B", "G0", "G0+", "GP", "GM", "R2", "R3")
EXTRA = ("R1", "V1", "V2", "GS", "G0t", "GMt")            # cells d = 5, S and D
TWO = (*EVERY, "GS")                                      # at d = 5 at both budgets; the review's code and the Student mixtures keep their one size
PAPER_CELLS, PAPER_STREAMS = ("S5", "D5"), 16
GATE_STREAMS = 4                                          # streams per cell with a second, larger run
LARGE = {3: ("G0", "G0+", "GP", "GM"), 5: ("G0", "GP", "GM")}


def regimes(st) -> int:
    return len(np.unique(st.order))


def split(name: str) -> tuple:
    """(arm, "" or LARGER)"""
    return (name[:-len(LARGER)], LARGER) if name.endswith(LARGER) else (name, "")


def blind_particles(st, budget: str = "") -> int:
    return BLIND_LARGER if budget else BLIND_UNSEEN if st.family == "U" else BLIND


def settings(name: str, st) -> Settings:
    """The guided arms and B."""
    arm, budget = split(name)
    g, n = G0_LARGER if budget else G0, blind_particles(st, budget)
    out = {"B": replace(g, stay=n // 2, jump=n // 2, start=n, proposal="blind"), "G0": g, "G0+": replace(g, stay=g.stay + ATOMS * regimes(st)),
           "GP": replace(g, memory="proposal"), "GM": replace(g, memory="prior"), "GS": replace(g, memory="prior"), "R2": replace(g, restart="prior"),
           "R3": replace(g, restart="identity")}
    if not budget:
        out |= {"G0t": replace(g, proposal="student", jump=STUDENT_POINTS), "GMt": replace(g, proposal="student", jump=STUDENT_POINTS, memory="prior")}
    return out[arm]


def of_cell(cell: str) -> tuple:
    """The particle arms of a cell."""
    one = ("G0",) if cell[0] == "F" else EVERY + EXTRA if cell in PAPER_CELLS else EVERY
    return one + tuple(a + LARGER for a in one if a in TWO and cell[1] == "5")


# ------------------------------------------------------------------------------------------------------------ particle arms
def existing(st, rep: int, budget: str = "") -> filters.Run:
    """X: ThetaPF as it is, its bootstrap filter over the whole stream with nothing given; the noise variance is the stream's."""
    pf = ThetaPF(st.fam, math.sqrt(st.s2.min()), M=blind_particles(st, budget), seed=(streams.TAG + 2, streams.LETTERS.index(st.family), st.d, st.seed, rep, *([4] if budget else [])))
    like, T = Likelihood(st), len(st.X)
    for t in range(T):
        pf.add_batch(st.X[t], st.Y[t], st.s2[t] * st.Y.shape[1])
        pf.data[t] = (*pf.data[t][:2], float(st.s2[t]), 1.0)             # the stream's number itself, not the quotient of a product
    mean, lz, th = np.empty((T, st.d)), np.empty(T), None
    for t in range(T):
        th = pf._start(pf.rng, pf.M) if t == 0 else pf.move(th[existing_systematic(w, pf.M, pf.rng.random())], pf.rng)
        l = pf.loglik(t, th)
        like.count(t, "forward", len(th))
        w, lz[t] = norm_w(l), normalised(l)[1] - math.log(len(th))
        mean[t] = w @ th
    return filters.Run(mean, lz, np.full(T, np.nan), np.zeros(T, bool), like.n, like.seconds(), [[]] * T)


def review(st, name: str, rep: int) -> filters.Run:
    like, T = Likelihood(st), len(st.X)
    rng = np.random.default_rng([streams.TAG + 3, streams.LETTERS.index(st.family), st.d, st.seed, rep, list(review_arms.ARMS).index(name)])
    mean, _ = review_arms.estimate(st, name, like, rng)
    return filters.Run(mean, np.full(T, np.nan), np.full(T, np.nan), np.zeros(T, bool), like.n, like.seconds(), [[]] * T)


def particle(st, name: str, rep: int, donor=None) -> filters.Run:
    """One run of a particle arm.  donor: for GS, the stream whose archives are used."""
    arm, budget = split(name)
    if arm == "X":
        return existing(st, rep, budget)
    if name in review_arms.ARMS:
        return review(st, name, rep)
    if arm == "GS":                                       # the donor's run has the same budget
        return filters.run(st, settings(name, st), rep, archives=filters.run(donor, settings("GM" + budget, donor), rep).archives)
    return filters.run(st, settings(name, st), rep)


def stored_where(st, r: filters.Run) -> dict:
    """The storing diagnostics of the specification: at the first batch of a segment, elsewhere, changes without a store."""
    return dict(at_changes=int((r.stored & st.change).sum()), elsewhere=int((r.stored & ~st.change).sum()), missed=int((st.change & ~r.stored).sum()),
                clouds=len(r.archives[-1]))


def record(st, runs: list) -> dict:
    """What a result file holds of the runs of a particle arm: [runs] first."""
    return dict(mean=np.array([r.mean for r in runs]), evidence=np.array([r.lz.sum() for r in runs]), jump_mass=np.array([r.jump_mass for r in runs]),
                cost=np.array([r.n for r in runs])[:, windows_of(st)["W5"]].mean(1), costs=list(Likelihood.COSTS), seconds=[r.seconds + st.search_seconds for r in runs],
                search_seconds=st.search_seconds, storing=[stored_where(st, r) for r in runs])


def windows_of(st) -> dict:
    return streams.windows(st.order, st.length)


def particle_record(st, name: str, donor=None) -> dict:
    return record(st, [particle(st, name, rep, donor) for rep in range(REPS)])


def large_record(st, name: str) -> dict:
    """The gate's second run: 16 times the stay particles, 8 times the points of every jump sample, random numbers of its own; once."""
    return record(st, [filters.run(st, settings(name, st).larger(), 0)])


def exact_record(st) -> dict:
    t0 = time.process_time()
    ref = exact.Factorised(st) if st.family == "F" else exact.Grid(st)
    (free, lz), (restarts, lr) = ref.run(), ref.run(restart=st.change)
    return dict(mean=free[None], evidence=[lz.sum()], restarts=restarts[None], evidence_restarts=[lr.sum()], points=len(ref.x), seconds=[time.process_time() - t0])


# ------------------------------------------------------------------------------------------------------------ the paper's code
METHODS = ("BRPC-E", "B-BRPC-E", "C-BRPC-E", "BRPC-F", "B-BRPC-F", "C-BRPC-F")
FIXED_NOISE, HAZARD = 0.2, H
PUBLISHED_PARTICLES, MORE_PARTICLES = 1024, 8192          # Amendment 1: as many particles as X and B, not as many calls (the paper's code asks for each one three times or more)
MOST_PARTICLES = 16384                                    # Amendment 2: configuration 4
# name: (method of paper_arms, noise: "fixed" = 0.2 | "matched" = our s_t of every batch, constant hazard or None, particles)
PAPER = {**{f"P1-{m}": (m, "fixed", None, PUBLISHED_PARTICLES) for m in METHODS}, **{f"P2-{m}": (m, "matched", None, PUBLISHED_PARTICLES) for m in METHODS},
         **{f"P3-{m}": (m, "matched", None, MORE_PARTICLES) for m in METHODS if m != "BRPC-E"}, **{f"P4-{m}": (m, "matched", None, MOST_PARTICLES) for m in METHODS if m != "BRPC-E"},
         **{f"PT-{m}": (f"{m} true", "matched", None, PUBLISHED_PARTICLES) for m in ("BRPC-E", "BRPC-F")}, "PT3-BRPC-F": ("BRPC-F true", "matched", None, MORE_PARTICLES),
         "PT4-BRPC-F": ("BRPC-F true", "matched", None, MOST_PARTICLES),
         **{f"PH-{m}": (m, "matched", HAZARD, PUBLISHED_PARTICLES) for m in ("B-BRPC-E", "B-BRPC-F")}}
PUBLISHED = tuple(k for k in PAPER if k[:2] in ("P1", "P2"))             # the twelve configurations with the published particle number and without change points
CONTEST = PUBLISHED + tuple(k for k in PAPER if k[:2] in ("P3", "P4", "PH"))   # ... those with 8,192 and 16,384 and the constant hazard: all that are not given the change points
#           P* is among CONTEST, and GM has to be better than every one of it
SMALL = tuple(k for k in CONTEST if PAPER[k][3] == PUBLISHED_PARTICLES)  # those with the published particle number: the best of them stands beside P*
READINGS = ("mean", "clipped")                            # theta as the paper's runner reports it, and the same clipped to the prior box; P* has the better one


def paper_runs(cell: str) -> dict:
    """{configuration: the one whose run it is}; a run that would give the same estimates number for number is not made twice.
    Without a detector BRPC-E and BRPC-F give the same theta (paper_arms.py: the weights never use the discrepancy), and BRPC-E is by far the dearest: BRPC-F is run.
    In family S our noise is 0.2 in every batch, so configuration 2 is configuration 1."""
    out = {}
    for k in PAPER:
        kind, method = k.split("-", 1)
        out[k] = f"{'P1' if cell[0] == 'S' and kind == 'P2' else kind}-{'BRPC-F' if k in ('P1-BRPC-E', 'P2-BRPC-E') else method}"
    return out


def paper_stream(st) -> dict:
    return dict(X=st.X, Y=st.Y, f=st.fam.ysim, box=(st.fam.lo, st.fam.hi), change=st.change)


def paper_record(st, name: str) -> dict:
    """One run of the paper's code.  mean: theta as its runner reports it (there theta_hist); clipped: the same clipped to the prior box, coordinate by coordinate;
    normalised: divided by the experts' total mass."""
    from . import paper_arms as P                         # PyTorch is loaded by these jobs only
    method, noise, hazard, particles = PAPER[name]
    r = P.run(method, P.Config(noise=np.sqrt(st.s2) if noise == "matched" else FIXED_NOISE, hazard=hazard, particles=particles), paper_stream(st), st.seed)
    out = {k: np.asarray(r[k]) for k in ("outside", "support", "experts", "mass", "noise", "restarted", "restart")}
    w = windows_of(st)["W5"]
    return dict(mean=r["theta"][None], clipped=np.clip(r["theta"], st.fam.lo, st.fam.hi)[None], normalised=r["theta_norm"][None], method=method, noise_rule=noise, hazard=hazard,
                particles=particles, **out,
                calls=float(r["evals"][w].mean()), search=int(st.searched and noise == "matched"),
                seconds=[float(r["cpu"].sum()) + st.search_seconds * (noise == "matched")])


# ------------------------------------------------------------------------------------------------------------ what the specification says a batch costs
def planned_cost(name: str, clouds: int = 0) -> dict:
    """Calls of an ordinary batch of G0, GP or GM: the numbers of the specification's cost paragraph."""
    screen, starts = SEARCH["profile"]
    return dict(forward=screen + G0.jump + G0.stay + (ATOMS * clouds if name == "GM" else 0), jacobian=starts * (1 + STEPS))
