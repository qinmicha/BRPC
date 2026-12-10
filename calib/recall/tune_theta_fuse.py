"""Tune the fused-theta settings (HeadSpec.tf_q, tf_h, tf_wflat) on validation seeds, without re-running learners.

    python -m calib.recall.tune_theta_fuse --dir figs/recall/s02/theta_val --tuned figs/recall/s02/tuned.json --out figs/recall/s02/tuned_tf.json

Input: a folder written by runner profile ``p2tv`` (baseline only; its meta files hold the restart times of the local
learner, its raw files the local theta estimate).  For every stream the script regenerates the batches, repeats the
search of the strict head (same entrances, threshold, weights and caps as calib/recall/driver.py) and runs the grid
filter of calib/recall/theta_fuse.py for every setting.  theta of the hard-decision fused head at a forecast = mean
of the grid posterior while the head holds a recalled learner, else the local estimate.  Criterion: mean absolute
theta error over all forecasts; per seed the mean over its streams, then the mean over seeds (both cells pooled).
Only observed batches and the restart times enter the estimate; theta* is used for the criterion alone.
``--crit filt``: the criterion is the filtered estimate against the same batch, |E[theta | batches up to t] - theta*_t|
(the definition of theta_err in calib.recall.summarize_tf); it does not depend on ``--fc``.
"""
from __future__ import annotations

import argparse
import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

Q_GRID = (0.01, 0.02, 0.05)
H_GRID = (0.02, 0.1, 0.3)
W_GRID = (0.02, 0.1, 0.3)


def fused_path(st, taus, cfgs, sp, gate: bool, G: int = 401, flat_only: bool = False, fc: str = "post"):
    """theta of the fused head after every batch (nan where it holds no recalled learner), one row per setting."""
    from calib.recall.fingerprint import FPConfig, fingerprints
    from calib.recall.multiregime import GRID_H
    from calib.recall.theta_fuse import ThetaFuser
    B = st.batches
    T = len(B)
    mu = fingerprints(B, FPConfig())
    m, eps, beta = int(sp["m"]), float(sp["eps"]), float(sp["beta"])
    restarts = set(int(t) for t in taus)
    fus = {}
    for (q, h, w) in cfgs:
        if (q, h) not in fus:
            fus[(q, h)] = ThetaFuser(0.2 if "sigma" not in sp else sp["sigma"], q=q, hazard=h, gate=gate, G=G)
    out = np.full((len(cfgs), T), np.nan)
    post = [None] * len(cfgs)
    completed, tau, decided = [], 0, False
    for t in range(T):
        for fu in fus.values():
            fu.add_batch(B[t]["x"], B[t]["y"])
        if t in restarts and t > 0:
            completed.append((tau, t - 1))
            for fu in fus.values():
                fu.close_segment(tau, t - 1)
            tau, decided = t, False
            post = [None] * len(cfgs)
        n = t - tau + 1
        if not completed:
            continue
        if n <= m and not decided:
            ents = [np.arange(s, min(e - m + 1, tau - max(m, n)) + 1) for (s, e) in completed if min(e - m + 1, tau - max(m, n)) >= s]
            ents = np.concatenate(ents) if ents else np.zeros(0, int)
            sel = None
            if ents.size:
                r = np.arange(n)
                d = mu[ents[:, None] + r[None, :]] - mu[(tau + r)[None, :]]
                D2 = ((d * d) @ GRID_H).mean(1)
                ok = D2 <= eps ** 2
                if ok.any():
                    s = -beta * n * D2[ok]
                    qq = np.exp(s - s.max()); qq /= qq.sum()
                    o = np.argsort(-qq)[:32]
                    keep = o[qq[o] >= 1e-4]
                    if keep.size == 0:
                        keep = o[:1]
                    sel = (ents[ok][keep], qq[keep] / qq[keep].sum())
            for c, (q, h, w) in enumerate(cfgs):
                post[c] = fus[(q, h)].posterior(tau, t, sel[0], sel[1], flat_only=flat_only, w_flat=w) if sel is not None else None
            if n == m:
                decided = True
        else:
            for c, (q, h, w) in enumerate(cfgs):
                if post[c] is not None:
                    post[c] = fus[(q, h)].advance(post[c], t)
        for c, (q, h, w) in enumerate(cfgs):
            if post[c] is not None:
                out[c, t] = fus[(q, h)].mean(fus[(q, h)].predict(post[c]) if fc == "pred" else post[c])
    return out


def one(arg):
    meta_path, sp, cfgs, G, fc, crit = arg
    from calib.recall.multiregime import MRConfig, make_stream
    meta = json.loads(Path(meta_path).read_text())
    j = meta["job"]
    st = make_stream(j["seed"], MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=j["phase"], design=j["design"], n_segments=j["n_segments"],
                                         **({"batch_size": int(j["sbs"])} if j.get("sbs") else {})))
    raw = pd.read_csv(Path(meta_path).parent.parent / "raw" / (meta["key"] + ".csv.gz"))
    raw = raw[raw.method == j["local"]].sort_values("t")
    loc = np.full(len(st.batches), np.nan)
    loc[raw.t.to_numpy()] = raw.theta_hat.to_numpy()           # forecast for batch t (state after t - 1)
    th = np.array([b["th"] for b in st.batches])
    fz = fused_path(st, meta["detected_taus"], cfgs, sp, gate=j["local"].endswith("-Gate"), G=G, fc="post" if crit == "filt" else fc)
    tt = np.arange(1, len(th))
    head = np.where(np.isnan(fz[:, tt - 1]), loc[tt][None, :], fz[:, tt - 1])      # the head after batch t - 1, t = 1..T-1
    # crit "fc": that state's theta for the forecast of batch t against theta*_t.
    # crit "filt": its filtered estimate against the same batch, |E[theta | batches up to t - 1] - theta*_{t-1}| (the
    # local estimate in the row of batch t is the local state after batch t - 1).  This covers the estimates after
    # batches 0..T-2; calib.recall.summarize_tf scores 1..T-2 (theta*_0 is not in a raw file).  After batch 0 the
    # head is the local learner, the same for every setting, so the order of the settings is not affected.
    ref = th[tt - 1] if crit == "filt" else th[tt]
    err = np.abs(head - ref[None, :]).mean(1)
    cell = j["design"] + ("+gate" if j["local"].endswith("-Gate") else "")
    return dict(seed=j["seed"], cell=cell, ts=j["tau_source"], loc=float(np.abs(loc[tt] - ref).mean()), err=err.tolist())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tuned", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--grid", type=int, default=401)      # theta grid points of the filter here; the driver's ThetaFuser has 1201
    ap.add_argument("--fc", default="post", choices=("post", "pred"), help="theta of the forecast (HeadSpec.tf_fc)")
    ap.add_argument("--crit", default="fc", choices=("fc", "filt"),
                    help="fc: theta of the forecast against theta* of the forecast batch; filt: filtered estimate against the same batch")
    ap.add_argument("--q", type=float, nargs="*", default=list(Q_GRID))
    ap.add_argument("--h", type=float, nargs="*", default=list(H_GRID))
    ap.add_argument("--w", type=float, nargs="*", default=list(W_GRID))
    a = ap.parse_args(argv)
    tuned = json.loads(Path(a.tuned).read_text())
    alt = [x for x in tuned["alt"] if x["name"] == "e0.45"][0]
    sp = dict(m=alt["m"], eps=alt["eps"], beta=alt["beta"], sigma=tuned.get("sigma_eps", 0.2))
    cfgs = list(itertools.product(a.q, a.h, a.w))
    metas = sorted(str(p) for p in (Path(a.dir) / "meta").glob("*.json"))
    with ProcessPoolExecutor(a.workers) as ex:
        R = list(ex.map(one, [(p, sp, cfgs, a.grid, a.fc, a.crit) for p in metas]))
    rows = [dict(seed=r["seed"], cell=r["cell"], q=q, h=h, wflat=w, err=e, loc=r["loc"]) for r in R for (q, h, w), e in zip(cfgs, r["err"])]
    d = pd.DataFrame(rows)
    ps = d.groupby(["q", "h", "wflat", "seed"])[["err", "loc"]].mean().reset_index()       # per seed: all its streams, both cells
    g = ps.groupby(["q", "h", "wflat"]).agg(err=("err", "mean"), se=("err", lambda v: v.std(ddof=1) / np.sqrt(len(v))), loc=("loc", "mean")).reset_index()
    bycell = d.groupby(["q", "h", "wflat", "cell"]).err.mean().unstack().reset_index()
    g = g.merge(bycell, on=["q", "h", "wflat"]).sort_values("err").reset_index(drop=True)
    best = g.iloc[0]
    res = dict(tuned, tf=dict(fc=a.fc, crit=a.crit, q=float(best.q), h=float(best.h), wflat=float(best.wflat), val_err=float(best.err), val_se=float(best.se),
                              val_err_local=float(best["loc"]), criterion=("mean |E[theta | batches up to t] - theta*_t|" if a.crit == "filt" else "mean |theta of the forecast - theta*| over all forecasts")
                              + " of the hard-decision fused head (local estimate where it holds no recalled learner), validation seeds, cells S (batch 20) and H+gate pooled", n_streams=len(R), grid=dict(q=a.q, h=a.h, wflat=a.w)))
    Path(a.out).write_text(json.dumps(res, indent=1))
    g.to_csv(Path(a.out).with_suffix(".grid.csv"), index=False)
    print(g.round(4).to_string())
    print("->", a.out, res["tf"])


if __name__ == "__main__":
    main()
