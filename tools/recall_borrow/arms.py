"""The arms of v5.29 on one stream under one emulator (docs/notes/v529_spec.md, binding).

    recall own simulator shifted     forecasts from the laws of v5.28's filter `memory` (discrepancy.py): one theta law, the same for all four
    static own                       the same filter without memory (m = 0), the regime's own rows
    told                             a reference that is given boundaries and levels, no arm
    memory, static, .. grid          their estimates of theta and those of the same models on 1,201 points
    RIVALS                           v5.28's 14 configurations of the paper's code (recall_static.arms.rivals), its own detectors, here with the runner's prediction switched on
Nobody but told is given a change point, a level or a label.

KERNEL of the discrepancy (kernel): v5.25's form and maximum likelihood on the 1,200 rows of mode 0 at their recorded theta, once per emulator.  No such row is in a stream, but mode 0 has the same 1,200 input vectors as
mode 1, at other theta (no input-theta pair is in both); l and rho, two numbers, are all that comes from it.  The optimizer's words for every start are kept; a chosen fit that did not converge stops the run.
PREDICTION ON (predicting): v5.22's harness runs the paper's code "fast", without forecasts.  Inside predicting() it runs with them; the runner asks for the forecast of batch t + 1 before it reads that batch.
Theta stays what it is without (tested against v5.22's records)."""
from __future__ import annotations

import contextlib
import time
from typing import Dict, Optional

import numpy as np

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as DR
from tools.recall_compare import ours as O
from tools.recall_compare import particles as PF
from tools.recall_memory import kernel as K
from tools.recall_memory import streams as MS
from tools.recall_static import arms as A28
from tools.recall_static import filters as F
from tools.recall_static.arms import EMULATORS, OURS, cells                              # noqa: F401

from . import discrepancy as D
from . import fail, laws
from . import streams as S

FORECASTS = (*D.ARMS, "static own", "told")


@contextlib.contextmanager
def optimizer(got: list):
    """Inside, what the optimizer of recall_memory.kernel returns for every start goes into got."""
    keep = K.minimize

    def kept(*a, **k):
        got.append(keep(*a, **k))
        return got[-1]
    K.minimize = kept
    try:
        yield
    finally:
        K.minimize = keep


def kernel(name: str, emu, sets: dict) -> dict:
    """l and rho for an emulator (module text); the fit's own fields with them, starts: what the optimizer said, chosen: which start gave the fit."""
    e, d = DR.emulator(), DR.plant_frame(0)
    x, y, th = e.x_s(d[list(DR.X_COLS)].to_numpy(float)), e.y_s(d["NetRevenue"].to_numpy(float)), e.theta_s(d["CustomerLbd_min"].to_numpy(float))
    got: list = []
    with optimizer(got):
        fit = K.fit_mode0() if name == "A" else K.fit(x, y - sets[name].predict_y_s_from_Xfull_s(np.column_stack([x, th])), th, K.MODE0_STARTS)
    if fit["edge"]:
        fail(f"{name}: the kernel's fit ends on the edge of its box")
    best = min(range(len(got)), key=lambda i: got[i].fun)                                  # the first of the lowest, as K.fit
    if len(got) != len(K.MODE0_STARTS) or float(got[best].fun) != fit["value"] or not got[best].success:
        fail(f"{name}: the chosen fit of the kernel did not converge")
    return dict(fit, chosen=best, starts=[dict(converged=bool(o.success), words=str(o.message), value=float(o.fun), gradient=float(np.abs(o.jac).max()), iterations=int(o.nit)) for o in got])


def ours(st, name: str, emu, sets: dict, freeze: Optional[dict], k: K.Kernel) -> dict:
    """The record of our arms: forecasts {arm: [rows of the batches 1 ..], raw NetRevenue}, theta {law: [batches], minutes}, the noise s_t^2 for the rivals, what the filter knew, seconds."""
    v, p = S.seen(st), MS.plant()
    o = O.Ours(v, emu, freeze)                           # its guard: no network of E without v5.21's freeze record
    key, T, rows = PF.key(v.part, v.seed, v.split, v.repetition), len(v.batches), [np.asarray(b["rows"], int) for b in v.batches]
    if not all(np.array_equal(b["y"], p.y[r]) and np.array_equal(b["x"], p.x[r]) for b, r in zip(v.batches, rows)):
        fail(f"{st.unit.name}: a batch does not hold the inputs and responses of its rows")
    table = np.concatenate([emu.at(p.x[i:i + 100], o.sh.points)[name] for i in range(0, len(p.x), 100)], 1).astype(float)
    segments, forecasts, theta, sec, known = S.about(st)["segments"], {}, {}, {}, {}
    for law, a in OURS.items():
        t0 = time.perf_counter()
        kept = laws.keep(F.Plant(o.sh, name, sets.get(name)), T, key, a)
        sec[law], t0 = time.perf_counter() - t0, time.perf_counter()
        got = D.forecasts(kept, table, p.x, p.y, rows, k)
        if law == "memory":
            known = D.facts(kept, segments)
            forecasts.update(got, told=D.told(kept, table, p.x, p.y, rows, segments, k))
        else:
            forecasts["static own"] = got["own"]
        sec[f"{law}, forecasts"] = time.perf_counter() - t0
        theta[law], theta[f"{law} grid"] = kept.run.mean.tolist(), F.grid(o.sh, name, T, a).mean.tolist()
    if any(len(f) != sum(map(len, rows[1:])) or not np.isfinite(f).all() for f in forecasts.values()) or any(len(x) != T or not np.isfinite(x).all() for x in theta.values()):
        fail(f"{st.unit.name}, {name}: a forecast or an estimate is missing or not finite")
    return dict(S.about(st), emulator=name, rows=[r.tolist() for r in rows], forecasts={a: MS.to_raw(forecasts[a]).tolist() for a in FORECASTS}, theta=theta, s2=o.s2[name], known=known, kernel=list(k), seconds=sec)


@contextlib.contextmanager
def predicting(got: list):
    """Inside, the harness runs the paper's code with its forecasts, and every run puts (forecasts, responses), raw NetRevenue, into got (module text)."""
    R, run, keep = C.runner(), C.run_brpc, C.runner().run_plantSim

    def kept(*a, **k):
        res = keep(*a, **k)
        (r,) = res.values()
        got.append((np.asarray(r["y_pred_hist"], float).tolist(), np.asarray(r["y_true_hist"], float)))
        return res
    C.run_brpc, R.run_plantSim = (lambda *a, **k: run(*a, **dict(k, fast=False))), kept
    try:
        yield
    finally:
        C.run_brpc, R.run_plantSim = run, keep


def rivals(st, method: str, names, noise: Dict[str, list], sets: dict, freeze: Optional[dict], only: Optional[str] = None) -> list:
    """The runs of a method under these emulators, all its configurations or `only` one, as recall_static.arms.rivals gives them, with the forecasts."""
    got, own = [], MS.plant().raw[np.concatenate([np.asarray(b["rows"], int) for b in st.batches[1:]])]
    with predicting(got):
        runs = A28.rivals(st, method, names, noise, sets, freeze, only)
    if len(got) != len(runs) or any(not np.array_equal(true, own) for _, true in got):
        fail(f"{method}, {st.unit.name}: the forecasts are not one per run, or not of our rows")
    if not all(np.isfinite(f).all() and len(f) == len(own) for f, _ in got):
        fail(f"{method}, {st.unit.name}: a forecast is missing or not finite")
    return [dict(r, forecast=f) for r, (f, _) in zip(runs, got)]
