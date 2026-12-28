"""What a job of v5.37 computes on one stream, as plain numbers for its record.  An arm of ours is a prior and a noise law of v5.36, "mix learned" (tools/recall_noise); theta is in box units."""
from __future__ import annotations

import numpy as np

from tools.recall_noise.arms import of_run, one
from tools.recall_noise.filters import PRIORS                # noqa: F401
from tools.recall_several.filters import BOX, LARGE, Settings

from . import rivals
from . import streams as S

PRESENT, CANDIDATE = "mix rule", "mix learned"            # the main method (its prior is `mix` by the owner's decision), and the same with learned noise
ARMS = ("reset rule", "mix rule", "reset learned", "mix learned")                       # in every cell; `reset`: the same filter without history
REPETITIONS, MORE = 2, 1                                  # ordinary runs, numbers 0 and 1; large ones, number 2
AGAIN = 1000000                                           # the rival's repetition k on a test stream has the seed: stream + k AGAIN


def about(st, u: S.Unit) -> dict:
    return dict(unit=list(u), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in st.info["segments"]])


def ours(st, u: S.Unit, settings: Settings = Settings(), large: dict = LARGE, more: int = MORE) -> dict:
    """{arm: [ordinary runs]}, {arm: [large runs]} and what is known of the stream."""
    def go(arm, a, n):
        p, q = arm.split()
        r = one(st, p, q, a, n)
        return of_run(r, p, r.mean, st.theta, st.info["segments"], BOX)
    return dict(about(st, u), told=st.info["told"].tolist(), rule=st.s2.tolist(), share=st.info["share"], drawn=st.info["drawn"], runs={k: [go(k, settings, n) for n in range(REPETITIONS)] for k in ARMS},
                large={k: [go(k, settings._replace(**large), REPETITIONS + n) for n in range(more)] for k in ARMS})


def paper(st, configs, seeds) -> dict:
    """{configuration: [a run for every seed]}"""
    out = {}
    for c in configs:
        out[c.name] = [dict(theta=r["theta"].tolist(), mass=r["mass"].tolist(), noise=r["noise"].tolist(), restarts=r["restarts"], broke=r["broke"], seconds=r["seconds"]) for r in (rivals.run(st, c, s) for s in seeds)]
    return out


def large(st, configs, seeds) -> dict:
    """{configuration: [a run for every seed]}, with rivals.LARGE particles in place of its own.  Two that differ in their particles alone share the same run, under both names."""
    done = {}
    for c in configs:
        big = c._replace(particles=rivals.LARGE)
        if big not in done:
            done[big] = paper(st, [big], seeds)[big.name]
    return {c.name: done[c._replace(particles=rivals.LARGE)] for c in configs}


def clipped(theta) -> np.ndarray:
    return np.clip(np.asarray(theta, float), 0.0, BOX)
