"""What a job of v5.46 computes on one stream, as plain numbers for its record (docs/notes/v546_spec.md, Arms).  SW and `mix learned` are the finished filters with v5.43's settings; POP is pop.py with SW's particle numbers;
the queue has the world and the numbers of family B, as in v5.45.  Ordinary runs alone."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from tools.recall_direct import arms as A43
from tools.recall_direct.arms import GOES, MIX, REPETITIONS, START, STICKS, SW, about               # noqa: F401
from tools.recall_fast import filters as Q
from tools.recall_queue import simulator as M45
from tools.recall_queue import walk
from tools.recall_several.filters import Settings
from tools.recall_several.streams import NOISE
from tools.recall_share import arms as A40
from tools.recall_switch.arms import SIZE

from . import pop, rival
from . import streams as S

POP, RIVAL, POOL = "POP", "BRPC", "BRPC-pool"
HALF = "POP half"                                        # POP with the chance of a T-born label fixed at 1/2: one run, a reading alone
ARMS = (SW, POP, MIX, RIVAL, POOL)


def arms(cell: str) -> tuple:
    c = S.CELLS[cell]
    if c.law == "m":
        return SW, POP, MIX
    return (*ARMS, HALF) if not c.returns else ARMS if c.law == "c" else tuple(a for a in ARMS if a != POOL)          # without BRPC-pool in u10, for the time


times = lambda arm: 1 if arm == HALF else REPETITIONS
OUTSIDE = "clipped"                                      # what BRPC gets for the queue's f outside the box, v5.45's choice for it; the simulators of A and B are defined everywhere

family = lambda cell: "A" if S.CELLS[cell].family == "A" else "B"


def wide(st, f: str, rep: int, share=None) -> dict:
    z = SIZE[f]["ordinary"]
    r = pop.run(Q.world(st, f, Settings()._replace(start=z.start), rep, exact=False), GOES, STICKS, z, NOISE ** 2, share=share)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), born=r.born.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], share=float(r.share[-1]), kept=float(r.kept.mean()),
                evidence=float(r.lz.sum()), seconds=r.seconds)


def one(st, f: str, arm: str, rep: int) -> dict:
    return wide(st, f, rep, 0.5 if arm == HALF else None) if arm in (POP, HALF) else A43.switching(st, f, False, rep) if arm == SW else A43.ours(st, f, arm, False, rep)


def paper(st, seeds, names, pool: bool = False) -> dict:
    """{configuration: a run for every seed}"""
    if isinstance(st.fam, M45.Network):
        st = replace(st, fam=M45.Network(st.fam.scv, OUTSIDE))
    return rival.runs(st, [walk.BY_NAME[c] for c in names], seeds, pool)


def tried(st, u: S.Unit, names) -> dict:
    """One run of every configuration on a choice stream."""
    return dict(about(st, u), rivals=paper(st, [u.seed], names) if names else {})


def test(st, u: S.Unit, config: str) -> dict:
    """{arm: [runs]}; config: BRPC's configuration, without its reading; BRPC-pool has the same."""
    f, seeds, i = family(u.cell), [u.seed + k * A40.AGAIN for k in range(REPETITIONS)], st.info
    get = lambda arm: paper(st, seeds, [config], arm == POOL)[config] if arm in (RIVAL, POOL) else [one(st, f, arm, n) for n in range(times(arm))]
    return dict(about(st, u), told=i["told"].tolist(), wrong=i["wrong"].tolist(), drawn=i["drawn"], groups=i["groups"].tolist(), physical=i["physical"].tolist() if "physical" in i else None, config=config, runs={a: get(a) for a in arms(u.cell)})


def merged(run: dict, segments) -> dict:
    """What a filter with labels made of the regimes, by its heaviest history at the end: share of the new products (without the first) whose most frequent label was that of an earlier batch of another product, and of the
    returns whose most frequent label is their product's; nan where there are none."""
    best, new, back, owner = run["best"], [], [], {}
    for i, (a, n, o) in enumerate(segments):
        part = list(best[a:a + n])
        k = max(dict.fromkeys(part), key=part.count)
        known = {best[t]: q for b, m, q in segments[:i] for t in range(b, b + m)}
        if o in owner:
            back.append(k == owner[o])
        else:
            if i:
                new.append(k in known)
            owner[o] = k
    return dict(merged=float(np.mean(new)) if new else math.nan, found=float(np.mean(back)) if back else math.nan, labels=float(run["labels"][-1]))
