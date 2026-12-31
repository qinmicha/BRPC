"""What a job of v5.45 computes on one stream, as plain numbers for its record (docs/notes/v545_spec.md, Arms).  SW, `reset learned` and `mix learned` are the finished filters with v5.43's settings, SW with the particle
numbers of its second family; the network takes the place of that family's simulator and nothing else is set anew.  `SW pop` is SW with another law for a new label (pop.py).  BRPC is the paper's code run as in v5.43,
with a watch on its particles: how much of its posterior lies outside the box after every batch."""
from __future__ import annotations

import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from tools.recall_direct import arms as A43
from tools.recall_direct.arms import GOES, MIX, MORE, REPETITIONS, RESET, RIVAL, START, STICKS, SW, about, split          # noqa: F401
from tools.recall_fast import filters as Q
from tools.recall_several.filters import LARGE, Settings                        # noqa: F401
from tools.recall_several.streams import NOISE
from tools.recall_share import arms as A40                                      # noqa: F401
from tools.recall_share.motion import by_scale
from tools.recall_switch.arms import SIZE
from tools.recall_versus import arms as A37
from tools.recall_versus import rivals

from . import pop, walk
from . import simulator as M
from . import streams as S

WORLD = "B"                                              # the finished world whose proposal asks a simulator for nothing but values and derivatives
POP = "SW pop"
ARMS = (SW, POP, RESET, MIX, RIVAL)
OUTSIDE = "clipped"                                      # what BRPC gets for f outside the box: the better one for it on development streams (docs/notes/v545_spec.md)


def large(cell: str) -> tuple:
    """The arms with a large run: those of the claims, in the claims' cells."""
    return (SW, RESET, RIVAL) if cell in S.CLAIMS else ()


def wide(st, big: bool, rep: int) -> dict:
    z = SIZE[WORLD]["large" if big else "ordinary"]
    r = pop.switching(Q.world(st, WORLD, Settings()._replace(start=z.start), rep, exact=False), GOES, STICKS, z, NOISE ** 2)
    return dict(theta=r.mean.tolist(), change=r.change.tolist(), new=r.new.tolist(), labels=r.labels.tolist(), best=[int(v) for v in r.best], evidence=float(r.lz.sum()), seconds=r.seconds)


def one(st, arm: str, big: bool, rep: int) -> dict:
    return A43.switching(st, WORLD, big, rep) if arm == SW else wide(st, big, rep) if arm == POP else A43.ours(st, WORLD, arm, big, rep)


# ------------------------------------------------------------------------------------------------------------ the paper's code
def watched(st, configs, seeds) -> dict:
    """tools/recall_versus/arms.py: paper, every run with `outside` [batches up to a breakdown], the posterior mass outside the box.  Called where the scale of the walk is set (by_scale): the functions are taken as they are then."""
    seen, kept = [], []

    def state(*a):
        s = rivals.P.state(*a)
        seen.append(float(s["outside"]))
        return s
    inner = Q.own(rivals.run, step=Q.own(rivals.step, P=SimpleNamespace(**{**vars(rivals.P), "state": state})))

    def run(*a):
        seen.clear()
        r = inner(*a)
        kept.append(list(seen))
        return r
    out = Q.own(A37.paper, rivals=SimpleNamespace(run=run))(st, configs, seeds)
    for c in configs:
        for r in out[c.name]:
            r["outside"] = kept.pop(0)
    return out


def paper(st, seeds, names, big: bool = False, outside: str = None) -> dict:
    """{configuration: a run for every seed}"""
    st = replace(st, fam=M.Network(st.fam.scv, outside or OUTSIDE))
    return by_scale(Q.own(A37.large, paper=watched) if big else watched, st, [walk.BY_NAME[c] for c in names], seeds)


def tried(st, u: S.Unit, names) -> dict:
    """One run of every configuration on a choice stream."""
    return dict(about(st, u), rivals=paper(st, [u.seed], names) if names else {})


def test(st, u: S.Unit, config: str) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]}; config: BRPC's configuration, without its reading."""
    def get(arm, big):
        reps = range(REPETITIONS, REPETITIONS + MORE) if big else range(REPETITIONS)
        return paper(st, [u.seed + k * A40.AGAIN for k in reps], [config], big)[config] if arm == RIVAL else [one(st, arm, big, n) for n in reps]
    i = st.info
    return dict(about(st, u), physical=i["physical"].tolist(), means=i["means"], told=i["told"].tolist(), error=i["error"], rival=[v if math.isfinite(v) else None for v in i["rival"]], apart=i["apart"], config=config,
                runs={a: get(a, False) for a in ARMS}, large={a: get(a, True) for a in large(u.cell)})


def escaped(runs: list) -> dict:
    """Of BRPC's runs: the mean over batches of the mass outside the box, and the largest."""
    v = [x for r in runs for x in r["outside"]]
    return dict(mean=float(np.mean(v)), most=float(np.max(v))) if v else dict(mean=math.nan, most=math.nan)
