"""What a job of v5.36 computes on one stream, as plain numbers for its record.  An arm is a prior and a noise law, "theta learned".  Theta is in box units, that of the plant in minutes."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_compare import streams as S4
from tools.recall_learn.filters import Settings as Few
from tools.recall_prior.scores import probabilities
from tools.recall_refit import streams as SR
from tools.recall_several.filters import BOX, LARGE, Settings
from tools.recall_several.streams import NOISE
from tools.recall_static.arms import EMULATORS            # noqa: F401
from tools.recall_static.filters import Plant as Seen

from . import filters as F
from . import streams as S

PRIORS, NOISES = tuple(F.PRIORS), F.NOISES
REPETITIONS = 2                                           # of the ordinary runs, numbers 0 and 1, and of the large ones, 2 and 3
MANY = dict(R4=("rule", "learned", "running"), R20=("rule", "learned", "running"))      # {cell: noise laws with large runs}
KEEP = ("brier", "change_bins", "label")

name = lambda prior, noise: f"{prior} {noise}"


def of_run(r: F.Run, prior: str, theta: np.ndarray, truth: np.ndarray, segments, width: float) -> dict:
    p = probabilities(r, F.PRIORS[prior], theta, truth, segments, width)
    return dict(theta=theta.tolist(), noise=r.noise.tolist(), change=[float(v) for v in r.now.sum(1)], recorded=int(r.changes), evidence=float(r.lz.sum()), closures=[list(c) for c in r.closures], seconds=r.seconds, **{k: p[k] for k in KEEP})


def told(st):
    return replace(st, s2=np.array(st.info["told"], float))


def one(st, prior: str, noise: str, a: Settings, rep: int) -> F.Run:
    return F.run(F.Several(told(st) if noise == "told" else st, a, rep), prior, noise, NOISE ** 2)


def several(st, unit, settings: Settings = Settings(), large: dict = LARGE, many: dict = MANY, priors=PRIORS, noises=NOISES) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and what is known of the stream."""
    seg, i = st.info["segments"], st.info
    go = lambda p, q, a, n: of_run(r := one(st, p, q, a, n), p, r.mean, st.theta, seg, BOX)
    return dict(unit=list(unit), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in seg], told=i["told"].tolist(), rule=st.s2.tolist(), drawn=i["drawn"],
                runs={name(p, q): [go(p, q, settings, n) for n in range(REPETITIONS)] for q in noises for p in priors},
                large={name(p, q): [go(p, q, settings._replace(**large), REPETITIONS + n) for n in range(REPETITIONS)] for q in many.get(unit.cell, ()) for p in priors})


def plant(st, unit, emulator: str, emu, sets: dict, freeze, batches: int = 0, priors=PRIORS, noises=NOISES[:3]) -> dict:
    """A redraw of the plant's rows under one emulator, one run an arm.  Nobody knows its residual variance, so there is no `told`.  batches: the first ones only, for the checks."""
    v = S4.seen(st)
    o = O.Ours(v, emu, freeze)                            # its guard: no network of E without v5.21's freeze record
    T, key, like = batches or len(v.batches), PF.key(v.part, v.seed, v.split, v.repetition), Seen(o.sh, emulator, sets.get(emulator))
    seg = [(int(a), int(min(n, T - a)), SR.LEVELS.index(v.level[a])) for a, n in v.segments if a < T]
    lo, hi = float(like.minutes(0.0)), float(like.minutes(BOX))
    truth, runs, floor = np.asarray(v.theta, float)[:T, None], {}, float(o.sh.lik.s2f)
    for q in noises:
        for p in priors:
            r = F.run(F.Plant(like, T, key, Few()), p, q, floor)
            runs[name(p, q)] = [of_run(r, p, lo + (hi - lo) * r.mean / BOX, truth, seg, hi - lo)]
    return dict(unit=list(unit), emulator=emulator, digest=S4.about(st)["digest"], truth=truth.tolist(), segments=[list(x) for x in seg], width=hi - lo, floor=floor, rule=[float(x) for x in o.sh.s2[emulator][:T]], runs=runs)
