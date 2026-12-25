"""The arms of v5.28 on one stream under one emulator (docs/notes/v528_spec.md, binding).

    memory            the method: filters.run with m = 1/2
    static            the same filter without memory, m = 0
    free, free-q      v5.22's arms, by its own code and with its random numbers
    .. grid           the same models on 1,201 points: numerical reference, no arm
    RIVALS            the paper's code as recall_compare.methods runs it, its own detectors, every configuration of v5.22's stage 2; for C-E also the detector with a warm-up of one
                      batch, stage 1's lowest on R4 under A, with noise 0.10 and with adaptive noise, under every emulator
Nobody is given a change point."""
from __future__ import annotations

import contextlib
import time
from typing import Dict, Optional

import numpy as np

from tools.recall_compare import methods as M
from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF

from . import fail, filters
from . import streams as S

OURS = {"memory": filters.Settings(), "static": filters.Settings(memory=0.0)}
OLDER = ("free", "free-q")
ARMS = (*OURS, *OLDER)
EMULATORS = ("A", "E 52100", "E 52120", "E 52140", "E 52160", "E 52180")                   # v5.22's stage 2: the ensembles 1, 5, 9, 13, 17
CELLS = ("published", "prior", "prior fixed", "prior matched")
ADDED = "warm-up 1, adaptive noise"                       # not among v5.22's settings: put there while a run is made
EXTRA = {"C-E": ("warm-up 1, noise 0.10", ADDED)}


def ours(st, name: str, emu, sets: dict, freeze: Optional[dict]) -> dict:
    """The record of our arms: laws {arm: posterior means [batches], minutes}, the noise s_t^2, the evidences, what was stored, seconds."""
    v = S.seen(st)
    o = O.Ours(v, emu, freeze)                           # its guard: no network of E without v5.21's freeze record
    key, T = PF.key(v.part, v.seed, v.split, v.repetition), len(v.batches)
    laws, sec, about = {}, {}, {}
    for arm, a in OURS.items():
        t0 = time.perf_counter()
        r = filters.run(filters.Plant(o.sh, name, sets.get(name)), T, key, a)
        sec[arm], g = time.perf_counter() - t0, filters.grid(o.sh, name, T, a)
        laws[arm], laws[f"{arm} grid"] = r.mean.tolist(), g.mean.tolist()
        about[arm] = dict(pseudo_evidence=float(r.lz.sum()), pseudo_evidence_grid=float(g.lz.sum()), stored=r.stored, stored_grid=g.stored, clouds=r.clouds, clouds_grid=g.clouds, accepted=r.accepted)
    f = o.free([name])[name]
    laws.update({k: f[k] for k in (*OLDER, *(f"{k} grid" for k in OLDER))})
    sec.update({k: o.seconds[name, k] for k in OLDER})
    if any(len(x) != T or not np.isfinite(x).all() for x in laws.values()):
        fail(f"{st.unit.name}, {name}: an estimate is missing or not finite")
    return dict(S.about(st), emulator=name, laws=laws, s2=o.s2[name], filters=about, seconds=sec)


def cells(method: str) -> tuple:
    """The configurations of a method of the paper, the same under every emulator."""
    return CELLS + EXTRA.get(method, ())


@contextlib.contextmanager
def added():
    """Inside, recall_compare.methods knows ADDED: C-E, prior [1, 30], warm-up of one batch, noise s_t."""
    keep = M.SETTINGS["C-E"]
    M.SETTINGS["C-E"] = dict(keep, **{ADDED: (M.CUSUM(warmup_batches=1), M.ADAPTIVE)})
    try:
        yield
    finally:
        M.SETTINGS["C-E"] = keep


def rivals(st, method: str, names, noise: Dict[str, list], sets: dict, freeze: Optional[dict], only: Optional[str] = None) -> list:
    """The runs of a method under these emulators, all its configurations or `only` one.  noise {emulator: s_t^2 of our filters}: that of the configurations with adaptive noise."""
    keep = ("method", "cell", "emulator", "theta", "restarts", "seconds")
    with added():
        runs = [M.run(method, c, sets.get(e, e), st, noise[e], freeze) for e in names for c in (cells(method) if only is None else (only,))]
    return [{k: r[k] for k in keep} for r in runs]
