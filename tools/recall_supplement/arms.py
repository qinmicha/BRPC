"""What a job of v5.51 computes on one stream, as plain numbers for its record (docs/notes/v551_spec.md, The arms).  One run of POP, by v5.47's code, gives three arms: its own forecasts, and the same mixtures with the
supplement, scored with the same random numbers.  BRPC has the configuration that v5.47 chose for the same cell."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from tools.recall_direct.arms import about
from tools.recall_fast.filters import own
from tools.recall_final.arms import CHOSEN, chosen                              # noqa: F401
from tools.recall_forecast import arms as A47
from tools.recall_forecast import filters as F47
from tools.recall_forecast import scores

from . import streams as S
from . import supplement as P

POP, MEAN, NARROW, RIVAL = "POP", "POP + mean", "POP + mean, narrowed", "BRPC"
OURS = (POP, MEAN, NARROW)
REPETITIONS, FEWER, FEW = 2, 1, ("Enear",)               # runs of a filter, as in v5.47
times = lambda cell: FEWER if cell in FEW else REPETITIONS
family = lambda cell: "A" if S.CELLS[cell].family == "A" else "B"
arms = lambda cell: (*OURS, *((RIVAL,) if cell not in S.OWN else ()))


def one(st, f: str, rep: int) -> dict:
    """{theta [batches, d], evidence, seconds, ahead {arm: {score: [batches from 1 on]}}, ratio [batches], factor [batches], added: mean square of what was added}"""
    kept = []

    def mixture(sets, y, g):
        kept.append((sets, g.bit_generator.state))
        return scores.mixture(sets, y, g)
    keeping = type("Keeping", (F47.Forecaster,), dict(score=own(F47.Forecaster.score, scores=SimpleNamespace(mixture=mixture))))
    r = own(F47.run, Forecaster=keeping)(st, f, POP, rep)
    left = st.Y - np.array([st.fam.ysim(x, np.asarray(th)[None])[0] for x, th in zip(st.X, r["theta"])])
    more, ratio = P.means(st.X, left, isinstance(st.fam, S.M.Network))
    factor = P.narrowing(left, more)

    def again(t: int, c: float) -> dict:
        sets, state = kept[t - 1]
        g = np.random.default_rng()
        g.bit_generator.state = state
        return scores.mixture([(m + more[t], s if c == 1.0 else np.sqrt(np.maximum(c * s ** 2, np.minimum(s ** 2, P.FLOOR))), w) for m, s, w in sets], st.Y[t], g)
    at = range(1, len(st.X))
    return dict(theta=r["theta"], evidence=r["evidence"], seconds=r["seconds"], ratio=ratio.tolist(), factor=factor.tolist(), added=float((more[1:] ** 2).mean()),
                ahead={POP: {k: r[k] for k in scores.KEYS}, MEAN: scores.columns([again(t, 1.0) for t in at]), NARROW: scores.columns([again(t, float(factor[t])) for t in at])})


def test(st, u: S.Unit) -> dict:
    """{runs: POP's with the three arms' forecasts; rival: BRPC's, in its form of forecast}"""
    n, config = times(u.cell), chosen()[u.cell] if u.cell not in S.OWN else None
    rival = A47.paper(st, [u.seed + k * A47.A40.AGAIN for k in range(n)], config[:1])[config[0]] if config else []
    return dict(about(st, u), told=st.info["told"].tolist(), config=config, runs=[one(st, family(u.cell), k) for k in range(n)], rival=[dict(ahead=w["ahead"][config[1]], broke=w["broke"], seconds=w["seconds"]) for w in rival], oracle=A47.oracle(st))
