"""The arms of v5.30 on one stream under one emulator (docs/notes/v530_spec.md, binding).

    learn             the method: filters.run
    learn m=0         the same with hazard and scales learned alike and no stored regime in the jump law
    memory            v5.28's filter, by its code (recall_static.filters) and with its random numbers
    free-q            v5.22's arm, by its code and with its random numbers
    .. grid           the same models on a grid: numerical reference, no arm
    RIVALS            the paper's code as v5.28 ran it (recall_static.arms): its own detectors, 14 configurations; on SWING under the name that makes the runner read mode 0's rows
Nobody is given a change point."""
from __future__ import annotations

import time
from typing import Dict, Optional

import numpy as np

from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_static import arms as A8
from tools.recall_static import filters as F8
from tools.recall_static.arms import CELLS, EMULATORS, EXTRA, cells                        # noqa: F401

from . import fail, filters
from . import streams as S

OURS = {"learn": filters.Settings(), "learn m=0": filters.Settings(memory=0.0)}
ARMS = (*OURS, "memory", "free-q")
FROZEN = "C-E warm-up 1, adaptive noise"                  # v5.28's rival, chosen there on the redraws 4100-4111, under A and under E alike


def ours(st, name: str, emu, sets: dict, freeze: Optional[dict]) -> dict:
    """The record of our arms: laws {arm: posterior means [batches], minutes}, the noise s_t^2, what the filters learned and stored, seconds."""
    v = S.seen(st)
    o = O.Ours(v, emu, freeze)                            # its guard: no network of E without v5.21's freeze record
    key, T, like = PF.key(v.part, v.seed, v.split, v.repetition), len(v.batches), F8.Plant(o.sh, name, sets.get(name))
    laws, sec, facts = {}, {}, {}
    for arm in (*OURS, "memory"):
        t0 = time.perf_counter()
        r = filters.run(like, T, key, OURS[arm]) if arm in OURS else F8.run(like, T, key)
        sec[arm] = time.perf_counter() - t0
        g = filters.grid(o.sh, name, T, OURS[arm]) if arm in OURS else F8.grid(o.sh, name, T)
        laws[arm], laws[f"{arm} grid"] = r.mean.tolist(), g.mean.tolist()
        facts[arm] = {k: dict(pseudo_evidence=float(q.lz.sum()), stored=q.stored, clouds=q.clouds) for k, q in (("particles", r), ("grid", g))}
        if arm in OURS:
            for k, q in (("particles", r), ("grid", g)):
                facts[arm][k].update(changes=q.changes, hazard=q.hazard.tolist(), law=q.law[-1].tolist(), scale=q.scale.mean(0).tolist())
    f = o.free([name])[name]
    laws.update({k: f[k] for k in ("free-q", "free-q grid")})
    sec["free-q"] = o.seconds[name, "free-q"]
    if any(len(x) != T or not np.isfinite(x).all() for x in laws.values()):
        fail(f"{st.unit.name}, {name}: an estimate is missing or not finite")
    return dict(S.about(st), emulator=name, laws=laws, s2=o.s2[name], filters=facts, seconds=sec)


def rivals(st, method: str, names, noise: Dict[str, list], sets: dict, freeze: Optional[dict], only: Optional[str] = None) -> list:
    """The runs of a method under these emulators, all its configurations or `only` one (recall_static.arms.rivals)."""
    if st.unit.arm == "MIX":
        fail("no rival runs on MIX")
    return A8.rivals(S.as_mode0(st) if st.unit.arm == "SWING" else st, method, names, noise, sets, freeze, only)
