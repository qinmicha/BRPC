"""What a job of v5.31 computes on one stream, as plain numbers for its record.  Response errors are mean squares per batch against the noiseless responses; nothing here is averaged over batches."""
from __future__ import annotations

import numpy as np

from . import grid, rivals
from . import streams as S
from .filters import BOX, LARGE, Settings, run
from .forecast import Forecaster

ARMS = {"learn": Settings(), "learn m=0": Settings(memory=0.0)}
REPETITIONS, FIRST_LARGE = 2, 1                           # of our arms; of the large runs, with random numbers of their own
clean = lambda v: np.where(np.isfinite(v), v, None).tolist()


def errors(st, f: np.ndarray) -> list:
    return clean(((np.asarray(f, float) - st.info["clean"]) ** 2).mean(1))


def about(st, u: S.Unit) -> dict:
    return dict(unit=list(u), digest=st.digest, truth=st.theta.tolist(), segments=[list(v) for v in st.info["segments"]])


def of_run(st, r) -> dict:
    return dict(theta=r.mean.tolist(), response={k: errors(st, v) for k, v in r.pred.items()}, evidence=float(r.lz.sum()), still=float(r.scale[:, 0].mean()), hazard=float(r.hazard[-1]),
                changes=[list(v) for v in r.changes], closed=[list(v) for v in r.closed], clouds=len(r.clouds), stores=int(r.stores), kernel=list(r.kernels[-1][2]) if r.kernels else None, accepted=float(r.accepted), seconds=r.seconds)


def ours(st, u: S.Unit, large: bool = True) -> dict:
    """{arm: [repetitions]} of `learn` and `learn m=0`, the same with four times the particles, and the stream's audit."""
    runs = {k: [of_run(st, run(st, a, i, Forecaster())) for i in range(REPETITIONS)] for k, a in ARMS.items()}
    many = {k: [of_run(st, run(st, a._replace(**LARGE), REPETITIONS + i, Forecaster())) for i in range(FIRST_LARGE * large)] for k, a in ARMS.items()}
    return dict(about(st, u), s2=st.s2.tolist(), runs=runs, large=many, audit=S.audit(st))


def on_grid(st, u: S.Unit) -> dict:
    """d = 2: `learn` on the grid and by particles, theta alone."""
    g = grid.run(st)
    return dict(about(st, u), grid=dict(theta=g.mean.tolist(), evidence=float(g.lz.sum()), still=float(g.scale[:, 0].mean()), changes=[list(v) for v in g.changes]),
                runs=[of_run(st, run(st, rep=i)) for i in range(REPETITIONS)], audit=S.audit(st))


def paper(st, u: S.Unit, configs) -> dict:
    """{configuration: record}.  A run that broke down has `failed`, the batch and the words, and its last valid state carried forward (rivals.carried)."""
    out = {}
    for c in configs:
        r = rivals.run(st, c, u.seed)
        out[c.name] = dict(theta=r["theta"].tolist(), response=errors(st, r["forecast_mean"]), restarts=r["restarts"], support=r["support"], seconds=r["seconds"],
                           **({"failed": f"batch {r['broke'][0]}, {r['broke'][1]}"} if r["broke"] else {}))
    return dict(about(st, u), runs=out)


def clipped(theta) -> np.ndarray:
    return np.clip(np.asarray(theta, float), 0.0, BOX)
