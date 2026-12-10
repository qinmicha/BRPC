"""Consistency checks of the raw files of a fused-theta cell (runner profiles ``p2tf*``).

    python -m calib.recall.check_tf_raw --dir figs/recall/s02/v3/tf_S6 [--workers 8]

Every stream of the folder is read (raw/<job key>.csv.gz with meta/<job key>.json).  The row of batch t of a method is
its forecast of batch t.  "local" = the baseline row of the same batch: the local learner's forecast, which a head
shows while it holds no recalled learner and which the M1 mixture combines with the recalled learner.  "hard head" of
an M1 head = the hard-decision head that owns its recalled learner (same retrieval settings, see driver._run_pass).

(t) every method has exactly one row for every batch of the baseline and no other row, and the baseline has the
    batches 1 .. T - 1 (T from the meta file);
(a) theta_filt == theta_hat exactly in the baseline rows and in the rows of every hard-decision head whose forecast
    particles are its posterior (":off", ":e0.45", a fused head with tf_fc = "post");
(b) fused hard heads with tf_fc = "pred": theta_filt == theta_hat exactly where recall is off, and the two differ in
    every row with recall on.  Information, no check: least-squares slope of (theta_hat - theta_filt) on
    (1.5 - theta_filt) over the rows with recall on and 0.3 < theta_filt < 2.7, next to the reset hazard h (away from
    the ends of [0, 3] the transition moves the mean of theta by h (1.5 - mean));
(c) M1 heads, rows with recall on: theta_hat == pi_rec theta_hat(hard) + (1 - pi_rec) theta_hat(local) and
    theta_filt == pi_rec_filt theta_filt(hard) + (1 - pi_rec_filt) theta_filt(local); rows with recall off: theta_hat
    and theta_filt are exactly those of the local row, and pi_rec_filt is nan;
(d) M1 heads, the weights between two restarts of the local learner (rows with the same t - n_det + 1; rows with
    recall off do not touch them).  First row with recall on: pi_rec_filt == pi_rec (start weights).  Every later
    one: pi_rec_filt == the normalised update made at the previous such row, p ~ (1 - pi_rec, pi_rec) *
    exp(eta (lp_local, lp_hard)) with lp = ls_joint * N of that row's batch, and pi_rec == (1 - alpha) pi_rec_filt +
    alpha / 2 (alpha, eta from the meta file);
(e) every fused head records the same settings (tf_q, tf_h, tf_wflat, tf_fc) in all jobs of the folder (compared
    per head name: a folder may hold heads that differ in tf_fc by design, ":tf" and ":tfp" of figs/recall/s02/v2);
(f) information, no check: fused hard heads with tf_fc = "pred" on the streams with one local expert (tau source
    oracle or wcusum; with bocpd a row mixes the experts).  The retrieval file (retr/<job key>.csv.gz) holds tf_err
    = |mean of the fused grid posterior after batch t - theta*_t| for the batches of the search phase with a match;
    theta_filt in the row of batch t + 1 is the mean of the particles drawn from that posterior.  Printed: median
    and maximum of | |theta_filt - theta*_t| - tf_err | (the error of the draw).

Tolerance 1e-9 where not "exactly".  Files written before a column existed: the parts that need it are reported as
skipped ((a), (b) and the filtered parts of (c) need theta_filt; the filtered parts of (c) and (d) need pi_rec_filt).
Prints the maximal absolute error of every check over the folder.  Exit code: 0 = no check fails and none was
skipped for a missing column; 1 = a check fails; 2 = no check fails, but checks were skipped because files have no
column theta_filt or pi_rec_filt (without pi_rec_filt: the filtered checks of the M1 heads).
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

TOL = 1e-9
CHECKS = [("t", "(t) every method: one row per batch of the baseline, the baseline has batches 1 .. T - 1", 0.0),
          ("a", "(a) theta_filt == theta_hat: baseline, hard heads that forecast with their posterior", 0.0),
          ("b_off", "(b) fused hard heads, tf_fc = pred: theta_filt == theta_hat where recall is off", 0.0),
          ("b_on", "(b) fused hard heads, tf_fc = pred: theta_filt != theta_hat where recall is on", 0.0),
          ("c_hat", "(c) M1, recall on: theta_hat == pi_rec th(hard) + (1 - pi_rec) th(local)", TOL),
          ("c_filt", "(c) M1, recall on: theta_filt == pi_rec_filt tf(hard) + (1 - pi_rec_filt) tf(local)", TOL),
          ("c_off_hat", "(c) M1, recall off: theta_hat == theta_hat(local)", 0.0),
          ("c_off_filt", "(c) M1, recall off: theta_filt == theta_filt(local)", 0.0),
          ("c_off_pf", "(c) M1, recall off: pi_rec_filt is nan", 0.0),
          ("d_start", "(d) M1 weights, first row with recall on after a restart: pi_rec_filt == pi_rec", TOL),
          ("d_update", "(d) M1 weights: pi_rec_filt == normalised update of the previous row with recall on", TOL),
          ("d_share", "(d) M1 weights: pi_rec == (1 - alpha) pi_rec_filt + alpha / 2", TOL)]
NEEDS = dict(t=(), a=("theta_filt",), b_off=("theta_filt",), b_on=("theta_filt",), c_hat=(), c_filt=("theta_filt", "pi_rec_filt"),
             c_off_hat=(), c_off_filt=("theta_filt",), c_off_pf=("pi_rec_filt",),
             d_start=("pi_rec_filt",), d_update=("pi_rec_filt",), d_share=("pi_rec_filt",))
COUNTED = dict(b_on="equal in {n}", c_off_pf="a value in {n}", t="another set of batches in {n}")      # checks whose "error" is a 0 / 1 flag


def owners(heads: list, share: bool) -> dict:
    """Head name -> name of the head that owns its recalled learner (the rule of driver._run_pass)."""
    from calib.recall.driver import HeadSpec, is_dependent, retrieval_key
    first, out = {}, {}
    for h in heads:
        sp = HeadSpec(**{k: v for k, v in h.items() if k in HeadSpec.__dataclass_fields__})
        k = retrieval_key(sp)
        own = first.get(k) if (share or is_dependent(sp)) else None
        out[sp.name] = own or sp.name
        if own is None and not is_dependent(sp):
            first[k] = sp.name
    return out


def plain(h: dict) -> bool:
    """A search-phase head without the later mixture options (the heads of the fused-theta profiles)."""
    return h.get("cont", "R1") == "R1" and h.get("ctrl", "none") == "none" and h.get("vague", "none") == "none" and h.get("widen", 1.0) == 1.0


def one(arg) -> dict:
    raw_path, meta_path = arg
    key = Path(raw_path).name[:-len(".csv.gz")]
    out = dict(key=key, res={}, skip={}, slope={}, tf={}, post={}, cols=[], error="")
    if not Path(meta_path).exists():
        out["error"] = "no meta file (job not finished)"
        return out
    meta = json.loads(Path(meta_path).read_text())
    job, heads = meta["job"], meta.get("heads", [])
    df = pd.read_csv(raw_path, float_precision="round_trip")
    out["cols"] = [c for c in ("theta_filt", "pi_rec_filt") if c in df.columns]
    if job["local"] not in set(df.method):
        out["error"] = f"no rows of the baseline {job['local']}"
        return out
    loc = df[df.method == job["local"]].drop_duplicates("t").set_index("t").sort_index()
    # a missing row -> nan -> failure in the checks of its rows; a doubled or an extra row fails (t)
    M = {m: g.drop_duplicates("t").set_index("t").sort_index().reindex(loc.index) for m, g in df.groupby("method", sort=False)}
    res = out["res"]
    retr, rp = None, Path(raw_path).parent.parent / "retr" / Path(raw_path).name
    if job["tau_source"] in ("oracle", "wcusum") and rp.exists():          # one local expert: (f)
        retr = pd.read_csv(rp, usecols=lambda c: c in ("head", "t", "tf_err"))
        retr = retr[retr.tf_err.notna()] if {"head", "t", "tf_err"} <= set(retr.columns) else None

    def put(name: str, err, tol: float) -> None:
        if any(c not in out["cols"] for c in NEEDS[name]):
            out["skip"][name] = "no column " + " / ".join(c for c in NEEDS[name] if c not in out["cols"])
            return
        err = np.asarray(err() if callable(err) else err, float)
        r = res.setdefault(name, [0.0, 0, 0])            # max abs error, rows, rows failing
        if err.size:
            r[0] = max(r[0], float(np.where(np.isnan(err), np.inf, err).max()))
            r[1] += int(err.size)
            r[2] += int((~(err <= tol)).sum())           # nan fails

    lead = owners(heads, bool(job.get("share_learners", True)))
    byname = {h["name"]: h for h in heads}
    T0 = np.arange(1, int(meta["T"])) if "T" in meta else loc.index.to_numpy()
    for m, g in df.groupby("method", sort=False):        # 1 = the rows of the method are not exactly the batches T0
        put("t", [float(not (g.t.is_unique and np.array_equal(np.sort(g.t.to_numpy()), T0)))], 0.0)
    put("a", lambda: (loc.theta_filt - loc.theta_hat).abs(), 0.0)
    for h in heads:
        g = M.get(h["name"])
        if g is None or not plain(h):
            continue
        fused = h.get("th_fuse", "none") != "none"
        tag = h["name"].split("BRPC-F", 1)[-1].replace("-Gate", "")     # the head without the local learner
        if fused:
            out["tf"][tag] = (float(h["tf_q"]), float(h.get("tf_h", 0.1)), float(h["tf_wflat"]), str(h.get("tf_fc", "post")))
        on = (g.recall_on == 1).to_numpy()
        if h["mix"] == "M0" and not (fused and h.get("tf_fc", "post") == "pred"):
            put("a", lambda: (g.theta_filt - g.theta_hat).abs(), 0.0)
        elif h["mix"] == "M0":
            put("b_off", lambda: (g.theta_filt - g.theta_hat).abs()[~on], 0.0)
            put("b_on", lambda: (g.theta_filt == g.theta_hat).astype(float)[on], 0.0)      # 1 = equal = failure
            if "theta_filt" in out["cols"]:
                k = on & (g.theta_filt > 0.3).to_numpy() & (g.theta_filt < 2.7).to_numpy()
                x, y = (1.5 - g.theta_filt)[k].to_numpy(), (g.theta_hat - g.theta_filt)[k].to_numpy()
                out["slope"][tag] = [int(k.sum()), float(x.sum()), float(y.sum()), float((x * x).sum()), float((x * y).sum())]
                if retr is not None:                     # (f): the state after batch t writes the row of batch t + 1
                    q = retr[retr["head"] == h["name"]]
                    q = q[q.t.isin(loc.index) & (q.t + 1).isin(loc.index)]
                    d = np.abs(np.abs(g.theta_filt.reindex(q.t + 1).to_numpy() - loc.theta_star.reindex(q.t).to_numpy()) - q.tf_err.to_numpy())
                    out["post"][tag] = d[np.isfinite(d)].tolist()
        elif h["mix"] in ("M1", "M1T"):
            # without a recalled learner the row is the local forecast (a missing row counts as recall off and fails)
            put("c_off_hat", lambda: (g.theta_hat - loc.theta_hat).abs()[~on], 0.0)
            put("c_off_filt", lambda: (g.theta_filt - loc.theta_filt).abs()[~on], 0.0)
            put("c_off_pf", lambda: g.pi_rec_filt.notna().astype(float)[~on], 0.0)        # 1 = a value = failure
            hard = byname.get(lead[h["name"]])
            if hard is None or hard["name"] == h["name"] or hard["mix"] != "M0" or hard["name"] not in M:
                for c in ("c_hat", "c_filt", "d_start", "d_update", "d_share"):
                    out["skip"][c] = "the forecast of the recalled learner alone is not in the file (no hard head with the same learner)"
                continue
            r = M[hard["name"]]
            pr = g.pi_rec.to_numpy()
            put("c_hat", lambda: (g.theta_hat - (g.pi_rec * r.theta_hat + (1.0 - g.pi_rec) * loc.theta_hat)).abs()[on], TOL)
            put("c_filt", lambda: (g.theta_filt - (g.pi_rec_filt * r.theta_filt + (1.0 - g.pi_rec_filt) * loc.theta_filt)).abs()[on], TOL)
            if "pi_rec_filt" not in out["cols"]:
                for c in ("d_start", "d_update", "d_share"):
                    put(c, [], TOL)                      # records the skip
                continue
            # the weight chain of the driver's M1 branch, rebuilt from the stored columns: total joint log scores
            # lp = ls_joint * N of the local and of the hard-head row, forecast weights (1 - pi_rec, pi_rec)
            pf = g.pi_rec_filt.to_numpy()
            lp = np.stack([(loc.ls_joint * loc.N).to_numpy(), (r.ls_joint * r.N).to_numpy()], 1)
            tau = (g.index.to_numpy() - g.n_det.to_numpy())             # + 1 = start of the local learner's segment
            alpha, eta = float(h["alpha"]), (float(h["eta"]) if h["mix"] == "M1T" else 1.0)
            last, e0, e1, e2 = {}, [], [], []
            for i in np.flatnonzero(on):
                j = last.get(tau[i])
                if j is None:
                    e0.append(abs(pf[i] - pr[i]))
                else:
                    lw = np.log(np.maximum(np.array([1.0 - pr[j], pr[j]]), 1e-300)) + eta * lp[j]
                    p = np.exp(lw - lw.max())
                    e1.append(abs(pf[i] - p[1] / p.sum()))
                    e2.append(abs(pr[i] - ((1.0 - alpha) * pf[i] + alpha / 2.0)))
                last[tau[i]] = i
            put("d_start", e0, TOL)
            put("d_update", e1, TOL)
            put("d_share", e2, TOL)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="cell folder (with raw/ and meta/)")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    d = Path(a.dir)
    files = [f for f in sorted((d / "raw").glob("*.csv.gz")) if ".tmp." not in f.name]
    if not files:
        print(f"{d}: no raw file")
        return 1
    jobs = [(str(f), str(d / "meta" / (f.name[:-len(".csv.gz")] + ".json"))) for f in files]
    with ProcessPoolExecutor(max(1, min(a.workers, len(jobs)))) as ex:
        R = list(ex.map(one, jobs))
    ok = True
    n_filt, n_pf = sum("theta_filt" in r["cols"] for r in R), sum("pi_rec_filt" in r["cols"] for r in R)
    print(f"{d}: {len(R)} streams; with theta_filt: {n_filt}; with pi_rec_filt: {n_pf}")
    for r in R:
        if r["error"]:
            ok = False
            print(f"FAIL  {r['key']}: {r['error']}")
    n_skipped = 0
    for name, text, tol in CHECKS:
        got = [r["res"][name] for r in R if name in r["res"]]
        rows, n_bad, worst = sum(g[1] for g in got), sum(g[2] for g in got), max([g[0] for g in got], default=0.0)
        bad = [r["key"] for r in R if r["res"].get(name, [0, 0, 0])[2]]
        why = "; ".join(sorted({r["skip"][name] for r in R if name in r["skip"]}))
        n_skip = sum(name in r["skip"] for r in R)
        n_skipped += bool(n_skip)
        ok = ok and not n_bad
        if not rows:
            print(f"skipped {text}: {why} ({n_skip} of {len(R)} streams)" if n_skip else f"no rows {text}")
            continue
        num = COUNTED[name].format(n=n_bad) if name in COUNTED else ("a value is missing (nan)" if np.isinf(worst) else f"max abs error {worst:.3g}") + f" (tolerance {tol:g})"
        unit = "methods (all streams)" if name == "t" else "rows"
        print(f"{'FAIL' if n_bad else 'pass':<7} {text}: {unit} {rows}, {num}" + (f"; {n_bad} {unit.split()[0]} fail in {len(bad)} streams, e.g. {', '.join(bad[:3])}" if n_bad else "")
              + (f"; skipped in {n_skip} of {len(R)} streams: {why}" if n_skip else ""))
    tf = {}                             # head -> its settings over the jobs
    for r in R:
        for tag, v in r["tf"].items():
            tf.setdefault(tag, set()).add(tuple(v))
    differ = {tag: sorted(v) for tag, v in sorted(tf.items()) if len(v) > 1}
    if differ:
        ok = False
        print(f"FAIL    (e) fused heads whose settings (tf_q, tf_h, tf_wflat, tf_fc) differ between the jobs: {differ}")
    elif tf:
        sets = sorted({next(iter(v)) for v in tf.values()})
        print("pass    (e) every fused head has one setting in all jobs: " + "; ".join(
            f"tf_q {v[0]:g}, tf_h {v[1]:g}, tf_wflat {v[2]:g}, tf_fc {v[3]} ({', '.join(t for t in sorted(tf) if v in tf[t])})" for v in sets))
    else:
        print("no rows (e): no fused head in the meta files")
    for tag in sorted({t for r in R for t in r["slope"]}):
        n, sx, sy, sxx, sxy = (sum(r["slope"][tag][i] for r in R if tag in r["slope"]) for i in range(5))
        if n > 1 and sxx > 0 and n * sxx - sx * sx > 0:
            b1 = (n * sxy - sx * sy) / (n * sxx - sx * sx)
            print(f"info    (b) {tag}: slope of (theta_hat - theta_filt) on (1.5 - theta_filt) {sxy / sxx:.4f} through the origin, {b1:.4f} with the "
                  f"intercept {(sy - b1 * sx) / n:+.5f} ({n} rows); reset hazard h = " + ", ".join(f"{v[1]:g}" for v in sorted(tf.get(tag, []))))
    for tag in sorted({t for r in R for t in r["post"]}):
        e = np.concatenate([np.asarray(r["post"][tag], float) for r in R if tag in r["post"]])
        if e.size:
            print(f"info    (f) {tag}, oracle and wcusum streams: | |theta_filt in the row of batch t + 1 - theta*_t| - tf_err of batch t | "
                  f"median {np.median(e):.2g}, max {e.max():.2g} ({e.size} batches of the search phase with a match)")
    # a check skipped for a missing column was not made: its own exit code, so that a caller cannot take it for a pass
    old = sorted({c for r in R for w in r["skip"].values() if w.startswith("no column") for c in ("theta_filt", "pi_rec_filt") if c in w})
    print("CHECKS FAILED" if not ok else "ALL CHECKS PASS" if not n_skipped else f"NO CHECK FAILS; {n_skipped} of {len(CHECKS)} skipped in some or all streams (see above)")
    if ok and old:
        print(f"exit code 2, not 0: files have no column {' / '.join(old)}, and the checks that need a missing column were not made (the lines \"skipped\")")
    return 1 if not ok else 2 if old else 0


if __name__ == "__main__":
    sys.exit(main())
