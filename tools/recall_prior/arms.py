"""What a job of v5.32 computes on one stream, as plain numbers for its record.  Theta of C, K and N is in box units, that of R4 in minutes."""
from __future__ import annotations

import numpy as np

from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_compare import streams as S4
from tools.recall_learn.filters import Settings as Few
from tools.recall_refit import streams as SR
from tools.recall_several.filters import BOX, LARGE, Settings
from tools.recall_static.arms import EMULATORS            # noqa: F401
from tools.recall_static.filters import Plant

from . import filters, scores
from .laws import ARMS, Teller

REPETITIONS = 2                                           # of the ordinary runs and of the large ones, which have the random numbers of the repetitions after them
MANY = ("pooled", "ours", "ihmm")                         # arms with large runs


def of_run(r, arm: str, theta: np.ndarray, truth: np.ndarray, segments, width: float) -> dict:
    return dict(theta=theta.tolist(), evidence=float(r.lz.sum()), changes=int(r.changes), closures=[list(c) for c in r.closures], clouds=len(r.clouds), pairs=r.pairs.tolist() if arm == "ihmm" else None,
                seconds=r.seconds, **scores.probabilities(r, arm, theta, truth, segments, width))


def told(arm: str, theta: np.ndarray, segments):
    return Teller(theta, segments) if arm == "oracle" else None


def several(st, unit, settings: Settings = Settings(), large: dict = LARGE, arms=ARMS) -> dict:
    """{arm: [ordinary runs]} and {arm: [large runs]} of a stream of C, K or N."""
    seg = st.info["segments"]
    one = lambda arm, a, rep: of_run(r := filters.run(filters.Several(st, a, rep), arm, told(arm, st.theta, seg)), arm, r.mean, st.theta, seg, BOX)
    return dict(unit=list(unit), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in seg], width=BOX, runs={k: [one(k, settings, i) for i in range(REPETITIONS)] for k in arms},
                large={k: [one(k, settings._replace(**large), REPETITIONS + i) for i in range(REPETITIONS)] for k in MANY if k in arms})


def plant(st, unit, name: str, emu, sets: dict, freeze, arms=ARMS, batches: int = 0) -> dict:
    """An R4 redraw under one emulator: {arm: [one run by particles]} and {arm: [the grid]}.  batches: the first ones only, for the checks."""
    v = S4.seen(st)
    o = O.Ours(v, emu, freeze)                            # its guard: no network of E without v5.21's freeze record
    T, key, like = batches or len(v.batches), PF.key(v.part, v.seed, v.split, v.repetition), Plant(o.sh, name, sets.get(name))
    seg = [(int(a), int(min(n, T - a)), SR.LEVELS.index(v.level[a])) for a, n in v.segments if a < T]
    lo, hi = float(like.minutes(0.0)), float(like.minutes(BOX))
    truth = np.asarray(v.theta, float)[:T, None]
    out, box = dict(runs={}, grid={}), (truth - lo) / (hi - lo) * BOX
    for arm in arms:
        for k, r in (("runs", filters.run(filters.One(like, T, key, Few()), arm, told(arm, box, seg))), ("grid", filters.grid(o.sh, name, T, arm, told(arm, box, seg)))):
            out[k][arm] = [of_run(r, arm, lo + (hi - lo) * r.mean / BOX, truth, seg, hi - lo)]
    return dict(unit=list(unit), emulator=name, digest=S4.about(st)["digest"], truth=truth.tolist(), segments=[list(x) for x in seg], width=hi - lo, **out)
