"""What v5.53 computes on one stream (docs/notes/v553_spec.md, Arms).  No method is written here and no number of one is set here.

    the entrance family     v5.52's own call (tools/recall_matched/arms.py: family) of the early studies' code, with v5.52's detector, form and setting; adapter.py puts the tunnel's simulator in the place of theirs
    POP, POP no memory      v5.52's (tools/recall_matched/filters.py)
    BRPC                    the paper's code as tools/recall_versus/rivals.py runs it, with the configuration chosen on train
    BRPC as in v5.52        the learner inside the entrance family, 1024 particles and noise sd 0.2, not tuned
Readings: `detected`, every method finds the changes itself; `given`, the true first batches of the segments are told (the tuned BRPC starts afresh in every segment; POP infers still where a change goes)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from tools.recall_fast.filters import own
from tools.recall_matched import arms as A52
from tools.recall_matched import filters as F52
from tools.recall_queue import walk
from tools.recall_share import motion
from tools.recall_versus import rivals

from . import adapter

DETECTED, GIVEN = READINGS = A52.DETECTED, A52.GIVEN
MAIN, POP, FORGETS, BRPC, PLAIN = A52.MAIN, F52.POP, F52.FORGETS, "BRPC", "BRPC as in v5.52"
ARMS = (MAIN, POP, BRPC, PLAIN, *(a for a in A52.FAMILY if a != MAIN), FORGETS)


def family(st, reading: str) -> tuple:
    with adapter.under(adapter.Other(st.fam.ysim)):
        runs, more = A52.family(st, A52.DETECTOR if reading == DETECTED else GIVEN)
    return {PLAIN if a == A52.BRPC else a: r for a, r in runs.items()}, {k: more[k] for k in ("restarts", "seconds", "matches", "early")}


def _run(st, name: str, seed: int) -> dict:
    c, at = walk.BY_NAME[name], []

    def step(calib, s, t):
        got = rivals.step(calib, s, t)
        at.extend([t] * (got[2] in rivals.P.THETA_RESTARTS and t > 0))
        return got
    with motion.walking(c.scale):
        r = own(rivals.run, step=step)(st, c, seed)
    return dict(r, at=at)


def paper(st, name: str, seed: int, given: bool = False) -> dict:
    """theta: the mean of its posterior; its code gives no forecast"""
    pieces = [(a, a + n) for a, n, _ in st.info["segments"]] if given else [(0, len(st.X))]
    runs = [_run(replace(st, X=st.X[a:b], Y=st.Y[a:b], theta=st.theta[a:b], s2=st.s2[a:b]), name, seed + k) for k, (a, b) in enumerate(pieces)]
    theta = np.concatenate([r["theta"][:, 0] / r["mass"] for r in runs])
    return dict(theta=theta.tolist(), restarts=[a + t for (a, _), r in zip(pieces, runs) for t in r["at"]], broke=[r["broke"] for r in runs if r["broke"]], seconds=sum(r["seconds"] for r in runs))


def pop(st, arm: str, given: bool) -> dict:
    r = F52.run(replace(st, family="A"), arm, [a for a, *_ in st.info["segments"]][1:] if given else None)
    return {k: r[k] for k in ("theta", "se", "change", "labels", "seconds")}


def tests(st, config: dict) -> dict:
    """config {reading: BRPC's configuration}.  {runs {reading: {arm: theta [batches], se [batches - 1] where the method forecasts}}, family {reading: restarts, seconds, matches, early}}"""
    runs, more = {}, {}
    for reading in READINGS:
        got, more[reading] = family(st, reading)
        given = reading == GIVEN
        got.update({BRPC: paper(st, config[reading], st.seed, given), POP: pop(st, POP, given), FORGETS: pop(st, FORGETS, given)})
        runs[reading] = {a: got[a] for a in ARMS}
    return dict(runs=runs, family=more)
