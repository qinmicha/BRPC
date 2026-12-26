"""What v5.28's filter knows after every batch (docs/notes/v529_spec.md, "Method", 1-3): the law of theta for every birth batch, and what the closed regimes left.

THE FILTER is tools/recall_static/filters.run itself: its source with one line added that keeps the particles, weights, births and clouds of every batch (kept).  Same numbers bit for bit (tested), nothing
of it is written again; a change of that file is a change of the key.

ON THE GRID.  The point forecast is linear in the theta law, so a law is needed only through means of the emulator.  The particles of a birth batch are put on the 1,201 points of v5.17's grid, each on its two
neighbours in proportion, which is the emulator linear between points 0.024 min apart (tested against the emulator at the particles).

STORES.  When the filter closes a regime [a, b - 1] and stores its cloud after batch t, the store holds that regime's rows; if the cloud takes the place of older ones, their rows come with it.  It serves regimes
born from batch t + 1 on, as the cloud does.  density = the cloud moved once by the filter's kernel, on the grid.
WHICH REGIME CAME BACK (returned).  For the particles born at b, with the clouds k = 1 .. K that served batch b,

    J_b = (1 - m) U + m mean_k S_k          P(k | b) = mean over the particles born at b of (m / K) S_k(theta) / J_b(theta)          P(new | b) = 1 - sum_k P(k | b)
the filter's own posterior of k given b: theta | b is drawn from J_b, and k is one of its components.  No discrepancy, truth or level enters."""
from __future__ import annotations

import inspect
from typing import Dict, List, NamedTuple, Tuple

import numpy as np

from tools.recall_static import filters as F

from . import fail

LINE = "        laws.append((th, w))\n"


def _kept():
    """filters.run with the line that keeps (module text)."""
    text = inspect.getsource(F.run)
    if text.count(LINE) != 1 or not text.startswith("def run("):
        fail("v5.28's filter is not the one this study was written for")
    space = dict(F.__dict__, KEEP=[])
    exec(compile(text.replace(LINE, LINE + "        KEEP.append((th[:, 0], w, born, clouds))\n"), "recall_static.filters.run, laws kept", "exec"), space)
    return space["run"], space["KEEP"]


class Store(NamedTuple):
    regimes: Tuple[tuple, ...]                            # ((first, last batch), ..) of the regimes whose rows it holds
    density: np.ndarray                                   # [points], S_k per box unit
    after: int                                            # the batch after which it was stored


class Kept(NamedTuple):
    run: F.Run
    births: List[Dict[int, np.ndarray]]                   # [batches] {birth batch: mass on the grid points, summing to the posterior mass of that birth}
    stores: List[Store]
    served: List[tuple]                                   # [batches] numbers of the stores that serve a regime born in that batch
    memory: float                                         # m


def points(n: int = 1201) -> np.ndarray:
    return np.linspace(0.0, F.BOX, n)


def on_grid(th: np.ndarray, w: np.ndarray, n: int = 1201) -> np.ndarray:
    """Weights w at th (box units) shared out to the two neighbouring points."""
    at = np.clip(th / F.BOX * (n - 1), 0, n - 1)
    low = np.minimum(at.astype(int), n - 2)
    return np.bincount(low, w * (1 - (at - low)), n) + np.bincount(low + 1, w * (at - low), n)


def stores(clouds: List[list], closed: List[tuple]) -> tuple:
    """(stores, served) from the clouds that served every batch and the filter's record [(batch that stored, first batch of the closed regime, first batch of the new one)]."""
    out, number, served, events = [], {}, [], {t: (a, b - 1) for t, a, b in closed}
    for t, now in enumerate(clouds):
        for c in now:
            if id(c) not in number:                       # the cloud stored after batch t - 1
                if c is not now[-1] or t - 1 not in events:
                    fail(f"batch {t}: a cloud without a closed regime")
                near = [number[id(q)] for q in clouds[t - 1] if np.abs(q.mean(0) - c.mean(0)).max() <= F.SAME_REGIME]
                number[id(c)] = len(out)
                with np.errstate(divide="ignore"):
                    density = np.exp(F.log_jump(points()[:, None], [c], 1.0))
                out.append(Store((*(r for k in near for r in out[k].regimes), events[t - 1]), density, t - 1))
        served.append(tuple(number[id(c)] for c in now))
    return out, served


def keep(like: F.Plant, batches: int, key: tuple, a: F.Settings) -> Kept:
    """One run of the filter with what it knew after every batch (module text)."""
    run, kept = _kept()
    r = run(like, batches, key, a)
    births = [{int(b): on_grid(th[born == b], w[born == b]) for b in np.unique(born) if w[born == b].sum() > 0} for th, w, born, _ in kept]
    made, served = stores([c for *_, c in kept], r.stored if a.memory else [])
    return Kept(r, births, made, served, a.memory)


def returned(k: Kept, b: int, law: np.ndarray) -> Dict[int, float]:
    """{number of a store: P(it came back | born at b)} (module text).  law [points]: that of the particles born at b, any scale.  Empty: nothing was stored."""
    if not k.served[b]:
        return {}
    part = k.memory / len(k.served[b]) * np.stack([k.stores[i].density for i in k.served[b]])
    post = (part / ((1.0 - k.memory) / F.BOX + part.sum(0))) @ (law / law.sum())
    return dict(zip(k.served[b], post.tolist()))
