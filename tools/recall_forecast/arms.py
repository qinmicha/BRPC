"""What a job of v5.47 computes on one stream, as plain numbers for its record (docs/notes/v547_spec.md, Arms)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from tools.recall_direct.arms import START, about                               # noqa: F401
from tools.recall_queue import simulator as M
from tools.recall_queue import walk
from tools.recall_share import arms as A40

from . import filters, rival, scores
from . import streams as S

POP, SW, MIX, RIVAL = "POP", "SW", "mix learned", "BRPC"
ARMS = (POP, SW, MIX, RIVAL)
REPETITIONS, FEWER, OUTSIDE = 2, 1, "clipped"            # runs of an arm; in FEW, a cell without a claim whose runs are the longest; what BRPC gets for the queue's f outside the box, as in v5.45

FEW = ("Enear",)

times = lambda cell: FEWER if cell in FEW else REPETITIONS
family = lambda cell: "A" if S.CELLS[cell].family == "A" else "B"


def paper(st, seeds, names) -> dict:
    """{configuration: a run for every seed}"""
    if isinstance(st.fam, M.Network):
        st = replace(st, fam=M.Network(st.fam.scv, OUTSIDE))
    return rival.runs(st, [walk.BY_NAME[c] for c in names], seeds)


def tried(st, u: S.Unit, names) -> dict:
    """One run of every configuration on a choice stream."""
    return dict(about(st, u), rivals=paper(st, [u.seed], names) if names else {})


def oracle(st) -> dict:
    """The reference: told theta, the projection, and the residual variance about f there.  No bound: the simulator's error could be learned, and the variance differs between inputs."""
    return scores.columns([scores.normal(st.fam.ysim(st.X[t], st.theta[t][None])[0], np.full(len(st.Y[t]), float(np.sqrt(st.info["told"][t]))), st.Y[t]) for t in range(1, len(st.X))])


def test(st, u: S.Unit, config: str) -> dict:
    """{arm: [runs]}; config: BRPC's configuration, without the kind of its forecast."""
    get = lambda arm: paper(st, [u.seed + k * A40.AGAIN for k in range(times(u.cell))], [config])[config] if arm == RIVAL else [filters.run(st, family(u.cell), arm, n) for n in range(times(u.cell))]
    i = st.info
    return dict(about(st, u), told=i["told"].tolist(), physical=i["physical"].tolist() if "physical" in i else None, config=config, runs={a: get(a) for a in ARMS}, oracle=oracle(st))
