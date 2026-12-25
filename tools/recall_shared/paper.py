"""The paper's code with the shared error taken out (docs/notes/v527_spec.md, "Arms": P, P+SJ own, P+SJ ours).  Its settings, simulator wrapper, noise handling and state are those of
tools/recall_multi/paper_arms.py, which is imported and not changed; without a correction run() returns paper_arms.run's fields number for number (test_v527 t_paper).

    own    the code's OWN restarts of theta (its record says full, wcusum or given) end a segment: batches [start, t) go to an archive of its own, the batch of the restart opens the next
           segment, and b^ changes from the batch after it.  Responses assimilated earlier keep the b^ they were shown.
    ours   the code is shown what one of our filters was shown: the same corrected responses and noise scales.
In both the noise the code is told is the root of s_t^2 = max(noise^2 + v, min SSE of the CORRECTED rows / rows) with the v of the archive that made b^ (own: its own)."""
from __future__ import annotations

import contextlib
import io
import time
from typing import Optional

import numpy as np
import torch

from calib.online_calibrator import OnlineBayesCalibrator
from tools.recall_multi import paper_arms as P

from .filters import corrected
from .shared import Archive


def run(method: str, st, seed: int, particles: int, archive: Optional[Archive] = None, shown: Optional[tuple] = None, noise: float = 0.2, hazard: Optional[float] = None) -> dict:
    """archive: an empty shared.Archive, "own"; shown: (b [batches, rows], s2 [batches]), "ours".  hazard: a constant one
    in the place of the published function.
    paper_arms.run's fields, and shown, s2, closed (batches at which a segment entered the archive)."""
    if P.METHODS[method][1]:
        raise ValueError(f"{method} is given the change points")
    if archive is not None and shown is not None:
        raise ValueError("one correction at a time")
    T, lo, hi = len(st.X), st.fam.lo, st.fam.hi
    b, s2 = (np.zeros(st.Y.shape), np.array(st.s2, float)) if shown is None else (np.array(v, float) for v in shown)
    config = P.Config(noise=np.sqrt(s2), particles=particles, hazard=hazard, forecast=True)
    sim, rows, closed, start = P.Simulator(st.fam.ysim, st.fam.dth), [], [], 0
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(int(seed))
        with contextlib.redirect_stdout(io.StringIO()):      # the constructor prints its mode
            calib = OnlineBayesCalibrator(P.settings(method, config), sim, P.box_prior(lo, hi))
        for t in range(T):
            t0, before = time.process_time(), (sim.evals, sim.points)
            if archive is not None and archive.active:
                b[t] = archive.b(st.X[t])
                s2[t] = corrected(st, t, b[t], archive.v, noise)[1]
            x, y = torch.tensor(st.X[t]), torch.tensor(st.Y[t] - b[t])
            P.set_noise(calib, float(np.sqrt(s2[t])))
            pred = calib.predict_batch(x) if t else None
            word = P.event(calib.step_batch(x, y))
            r = P.state(calib, lo, hi)
            r.update(restart=word, evals=sim.evals - before[0], points=sim.points - before[1])
            r.update({f"forecast_{k}": np.full(len(y), np.nan) if pred is None else pred[v].numpy().copy() for k, v in (("mean", "mu"), ("var", "var"))})
            r["forecast_mean"] = r["forecast_mean"] + b[t]
            if archive is not None and word in P.THETA_RESTARTS and t:
                if archive.close(st.X[start:t].reshape(-1, st.fam.dx), st.Y[start:t].reshape(-1), np.clip(rows[-1]["theta"], lo, hi), (start, t)):
                    closed.append(t)
                start = t
            r["cpu"] = time.process_time() - t0
            rows.append(r)
    out = {k: np.array([r[k] for r in rows]) for k in rows[0]}
    out["restarted"] = np.isin(out["restart"], P.THETA_RESTARTS)
    if not np.isfinite(out["theta"]).all():
        raise FloatingPointError(f"{method}: an estimate is not finite")
    return dict(out, shown=b, s2=s2, closed=np.array(closed, int))
