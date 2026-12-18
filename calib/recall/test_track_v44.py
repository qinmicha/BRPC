"""Checks of the v4.4 track (workdoc section "v4.4 track"; calib/recall/quick_theta_screen.py --track,
calib/recall/plot_stage_gain.py).
    python -m calib.recall.test_track_v44          (about a minute)

1. defaults: without --track the JSON and the printed tables of a v4.4 run are those of the code before the option
   (pinned digests, taken with that code; skipped with other numpy / scipy versions), have no track field, and equal a
   tracked run apart from the track records, the config's track keys and the stream line's track note;
2. n <= horizon: every tracked error is the error of the query of the steps (the source's, or the local one where it
   does not fire), number for number; horizon < n <= F: the steps of a run with --horizon F; n > F: frozen;
3. frozen prior: for a segment longer than F where distance fires at F, the tracked estimate at every n > F equals
   filter_from of the prior that query F drew (captured from prior_sample) over tau..t with the generator of query F,
   bit for bit, for distance and for flat (= the local prior); the refreshed query at n gives other numbers; no
   retrieval after F;
4. refusals: --track without a v4.4 run, a freeze point outside 1..m or above N_MAX, a v4.3 rule;
5. the jobs file figs/recall/logs/s02_v44_track.jobs: LF, H / P / Ha5 / Pa5 with --track 20, each line runs with the
   launcher's COMMON options (tiny streams);
6. plot_stage_gain on a tiny hand-made input (3 seeds, two phases for one seed): per-seed MAE and RMSE (sqrt of the
   mean squared error over the seed's records of both phases), means over seeds, t intervals (2 df), paired gains,
   stage pooling, segment counts and the axis cut, the figure files.
"""
from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import json
import math
import re
import tempfile
import time
from pathlib import Path

import numpy as np
import scipy

from . import plot_stage_gain as PG
from . import quick_theta_screen as Q

S = Q.load_settings()
BASE = ["--seeds", "1020", "--phase", "reset", "--particles", "32", "--n_segments", "12", "--steps",
        "--priors", "distance", "all", "flat", "--kappa", "cov-len:4", "--s2", "floor", "--v44"]
PINNED_WITH = ("2.4.6", "1.17.1")          # numpy, scipy of the pinned digests
# taken with the code before --track (commit 64d6304): the JSON (without argv and seconds) and the printed tables
PIN = dict(json="22ba9333cf36d83051b06e436c47d4dd814d67e3ce493e272a17dcb3d3d419d7",
           stdout="792e69e13c18f31829d2aa402db29a174440579b4ee49623ad70e5d954223928")


def _main(args) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert Q.main(args) == 0
    return buf.getvalue()


def _run(extra) -> tuple:
    js = Path(tempfile.mkdtemp()) / "r.json"
    out = _main(BASE + list(extra) + ["--json", str(js)])
    d = json.loads(js.read_text(encoding="utf-8"))
    d.pop("argv")
    for s in d["streams"]:
        s.pop("seconds")
    return d, re.sub(r"wrote \S+", "wrote X", re.sub(r"\d+\.\d s", "X s", out))


def _digest(x) -> str:
    return hashlib.sha256((x if isinstance(x, str) else json.dumps(x, sort_keys=True)).encode()).hexdigest()


def _refused(args, word) -> None:
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            Q.main(args)
    except SystemExit as e:
        assert word in str(e), (word, str(e))
        return
    raise AssertionError(f"accepted: {args}")


# ------------------------------------------------------------------------------------------------------------ tests
def test_defaults():
    d0, p0 = _run([])
    d1, p1 = _run(["--track", "20"])
    assert all("track" not in s for s in d0["streams"]) and "track" not in d0["config"]["v44"]
    assert d1["config"]["v44"].pop("track") == 20 and d1["config"]["v44"].pop("track_freeze") == S["m"]
    assert all(s.pop("track") for s in d1["streams"])
    assert d0 == d1, "a tracked run changed the untracked output"
    assert p0 == re.sub(r"; track: \d+ records \(n <= 20, retrieval frozen after n = 6\)", "", p1)
    got = dict(json=_digest(d0), stdout=_digest(p0))
    if (np.__version__, scipy.__version__) != PINNED_WITH:
        return f"SKIPPED the pinned digests (pinned with numpy {PINNED_WITH[0]}, scipy {PINNED_WITH[1]})"
    bad = [k for k in PIN if got[k] != PIN[k]]
    assert not bad, f"default outputs changed: {bad} {got}"
    return dict(pinned=len(PIN))


def _eff(q: dict, p: str) -> float:
    return q[p]["err"] if q[p]["fired"] else q["err_local"]


def test_horizon():
    d1, _ = _run(["--track", "20"])
    d6, _ = _run(["--horizon", str(S["m"])])
    tr, st3 = d1["streams"][0]["track"], {(q["seg"], q["n"]): q for q in d1["streams"][0]["steps"]}
    st6 = {(q["seg"], q["n"]): q for q in d6["streams"][0]["steps"]}
    k3 = k6 = kf = 0
    for r in tr:
        for p in Q.TRACK_SOURCES:
            if r["n"] <= 3:
                assert r[p]["err"] == _eff(st3[(r["seg"], r["n"])], p), (r["seg"], r["n"], p)
                k3 += 1
            if r["n"] <= S["m"]:
                assert r[p]["err"] == _eff(st6[(r["seg"], r["n"])], p), (r["seg"], r["n"], p)
                k6 += 1
        assert r["frozen"] == (r["n"] > min(S["m"], r["len"])) and r["n_freeze"] == min(S["m"], r["len"])
        kf += r["frozen"]
        q = st6[(r["seg"], min(r["n"], r["n_freeze"]))]
        assert r["matched"] == (q["k_grid"] > 0) and r["matched_F"] == (st6[(r["seg"], r["n_freeze"])]["k_grid"] > 0)
    segs = {r["seg"]: r["len"] for r in tr}
    assert len(tr) == sum(min(n, 20) for n in segs.values()) and kf > 0
    return dict(records=len(tr), checked_h3=k3, checked_h6=k6, frozen=kf)


def test_frozen():
    st = Q.make_stream(1020, Q.make_cfg(dict(n_segments=12, phase_mode="reset")))
    F = S["m"]
    done, orig_ts, orig_q = [], Q.track_segment, Q._query
    nq = {"after": 0}

    def count_q(c, tau, n, *a, **k):          # no retrieval (query) after the freeze point
        if n > F:
            nq["after"] += 1
        return orig_q(c, tau, n, *a, **k)

    def wrap(c, tau, length, ents, visit, recs, n_max, Fz, keep):
        out = orig_ts(c, tau, length, ents, visit, recs, n_max, Fz, keep)
        if done or length < F + 3 or not out[F - 1]["distance"]["fired"]:
            return out
        calls, porig = [], c.pf.prior_sample

        def rec(*a, **k):
            r = porig(*a, **k)
            calls.append(r[0].copy())
            return r
        c.pf.prior_sample = rec
        try:
            qF = orig_q(c, tau, F, ents, visit)
        finally:
            del c.pf.prior_sample
        assert qF["distance"]["fired"] and qF["distance"]["est"] == out[F - 1]["distance"]["est"]
        th0 = dict(flat=calls[0], distance=calls[1])          # local (flat_only) first, then distance (fired)
        diff = 0
        for n in range(F + 1, min(length, n_max) + 1):
            t = tau + n - 1
            for p in ("distance", "flat"):
                rng = np.random.default_rng([c.seed, c.sid, tau + F - 1, Q.T_FILTER])
                rng.random()                                  # the draw of prior_sample
                th, w, _ = c.pf.filter_from(th0[p], tau, t, rng)
                assert float(w @ th) == out[n - 1][p]["est"], (tau, n, p)
            qn = orig_q(c, tau, n, ents, visit)
            diff += qn["distance"]["est"] != out[n - 1]["distance"]["est"]
        assert diff > 0, "the refreshed queries equal the frozen values"
        done.append((tau, length))
        return out

    Q.track_segment, Q._query = wrap, count_q
    try:
        Q.screen_stream(1020, st.cfg, False, 32, 3, S, ["distance", "all", "flat"], stream=st,
                        kappa=Q.kappa_value("cov-len:4"), v42=True, s2="floor", v44=True, track=(20, F))
    finally:
        Q.track_segment, Q._query = orig_ts, orig_q
    assert done, "no segment longer than F + 2 with distance firing at F"
    assert nq["after"] == 0
    return dict(segment=done[0])


def test_refusals():
    b = ["--seeds", "1020", "--phase", "reset", "--particles", "16", "--n_segments", "6"]
    _refused(b + ["--track", "20"], "v4.4 run")
    _refused(b + ["--v44", "--track_freeze", "3"], "needs --track")
    _refused(b + ["--v44", "--track", "20", "--track_freeze", str(S["m"] + 1)], "1..m")
    _refused(b + ["--v44", "--track", "20", "--track_freeze", "0"], "1..m")
    _refused(b + ["--v44", "--track", "4"], "freeze point")
    _refused(b + ["--v44", "--track", "20", "--kappa", "alpha-pop"], "v4.3")
    return dict(refused=6)


def test_jobs():
    root = Path(__file__).resolve().parents[2] / "figs" / "recall" / "logs"
    b = (root / "s02_v44_track.jobs").read_bytes()
    assert b"\r" not in b, "CRLF in the jobs file"
    lines = [x for x in b.decode("utf-8").splitlines() if x.strip() and not x.startswith("#")]
    names = [x.split("|")[0] for x in lines]
    assert names == ["H__covlen4_floor", "P__covlen4_floor", "Ha5__covlen4_floor", "Pa5__covlen4_floor"], names
    common = re.search(r'COMMON="([^$"]*)', (root / "s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    for x in lines:
        opts = x.split("|")[1].split()
        assert opts[-2:] == ["--track", "20"], x
        js = Path(tempfile.mkdtemp()) / "j.json"
        _main(["--seeds", "1020"] + opts + common + ["--particles", "8", "--n_segments", "4", "--phase", "reset",
                                                     "--json", str(js)])
        d = json.loads(js.read_text(encoding="utf-8"))
        assert d["config"]["v44"]["track"] == 20 and d["config"]["horizon"] == 3 and d["streams"][0]["track"]
    return dict(jobs=len(lines))


# ------------------------------------------------------------------------------------------------- plot_stage_gain
def _rec(seg, n, visit, e):
    return dict(seg=seg, visit=visit, vkind=None, n=n, len=4, tau=0, t=n - 1, theta_star=1.0, frozen=n > 2, n_freeze=2,
                matched=True, matched_F=True, **{p: dict(fired=True, est=1.0 + e[i], err=abs(e[i]))
                                                  for i, p in enumerate(("distance", "all", "flat"))})


def test_plot():
    from scipy.stats import t as tdist
    tmp = Path(tempfile.mkdtemp())
    d = tmp / "runs"
    d.mkdir()
    # errors (distance, all, flat) per seed, phase, segment, n
    E = {1020: {"reset": {(1, 1): (0.1, 0.2, 0.4), (1, 2): (0.1, 0.1, 0.3), (2, 1): (0.3, 0.2, 0.2)},
                "random": {(1, 1): (0.5, 0.1, 0.6)}},
         1021: {"reset": {(1, 1): (0.2, 0.2, 0.2), (1, 2): (0.0, 0.1, 0.1), (2, 1): (0.4, 0.3, 0.9)}},
         1022: {"reset": {(1, 1): (0.1, 0.4, 0.3), (1, 2): (0.2, 0.2, 0.2), (2, 1): (0.0, 0.1, 0.5),
                          (2, 9): (0.3, 0.3, 0.3)}}}
    for s, ph in E.items():
        streams = [dict(seed=s, phase=p, track=[_rec(sg, n, "rev", e) for (sg, n), e in recs.items()]
                        + [_rec(7, 1, "first", (0.9, 0.9, 0.9))]) for p, recs in ph.items()]
        js = dict(version="v4.4 screen", config=dict(kappa="4", particles=8, v44=dict(s2="floor", track=9,
                                                                                      track_freeze=2)), streams=streams)
        (d / f"X__k4__s{s}.json").write_text(json.dumps(js), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        assert PG.main(["--dir", str(d), "--seeds", "1020", "1021", "1022", "--out", str(tmp / "o")]) == 0
    cur = list(csv.DictReader(open(tmp / "o" / "curves.csv", encoding="utf-8")))
    stg = list(csv.DictReader(open(tmp / "o" / "stages.csv", encoding="utf-8")))

    def cell(rows, **kw):
        r = [x for x in rows if all(x[k] == str(v) for k, v in kw.items())]
        assert len(r) == 1, kw
        return r[0]

    def errs(s, i, keep):
        return [e[i] for p in E[s].values() for (sg, n), e in p.items() if keep(n)]

    t2 = float(tdist.ppf(0.975, 2))
    for met, f in (("mae", lambda x: float(np.mean(x))), ("rmse", lambda x: math.sqrt(float(np.mean(np.square(x)))))):
        for keep, row in ((lambda n: n == 1, lambda **k: cell(cur, visit="rev", n=1, metric=met, **k)),
                          (lambda n: 1 <= n <= 3, lambda **k: cell(stg, visit="rev", stage="early", metric=met, **k))):
            per = {s: [f(errs(s, i, keep)) for i in range(3)] for s in E}
            for i, p in enumerate(("distance", "all", "flat")):
                x = np.array([per[s][i] for s in E])
                r = row(quantity=p)
                se = x.std(ddof=1) / math.sqrt(3)
                assert abs(float(r["mean"]) - x.mean()) < 2e-6 and abs(float(r["hi"]) - (x.mean() + t2 * se)) < 2e-6
            g = np.array([per[s][0] - per[s][2] for s in E])            # distance - flat, paired by seed
            r = row(quantity="distance-flat")
            se = g.std(ddof=1) / math.sqrt(3)
            assert abs(float(r["mean"]) - g.mean()) < 2e-6 and abs(float(r["lo"]) - (g.mean() - t2 * se)) < 2e-6
            assert abs(float(r["p"]) - 2 * float(tdist.sf(abs(g.mean()) / se, 2))) < 2e-6
    # RMSE pools the seed's records of both phases (not the mean of the per-phase RMSEs)
    pooled = math.sqrt(np.mean(np.square([0.1, 0.3, 0.5])))
    by_phase = (math.sqrt(np.mean(np.square([0.1, 0.3]))) + 0.5) / 2
    assert abs(pooled - by_phase) > 1e-3
    per0 = [pooled, math.sqrt(np.mean(np.square([0.2, 0.4]))), math.sqrt(np.mean(np.square([0.1, 0.0])))]
    assert abs(float(cell(cur, visit="rev", n=1, metric="rmse", quantity="distance")["mean"]) - np.mean(per0)) < 2e-6
    # segment counts, the axis cut (n = 9 has 1 of 7 segments: below a third), late stage, first visits apart
    assert cell(cur, visit="rev", n=1, metric="mae", quantity="flat")["n_segments"] == "7"
    assert cell(cur, visit="rev", n=2, metric="mae", quantity="flat")["shown"] == "True"
    assert cell(cur, visit="rev", n=9, metric="mae", quantity="flat")["shown"] == "False"
    late = cell(stg, visit="rev", stage="late", metric="mae", quantity="distance")
    assert late["n_seeds"] == "1" and late["n_records"] == "1" and abs(float(late["mean"]) - 0.3) < 2e-6
    assert abs(float(cell(stg, visit="first", stage="early", metric="mae", quantity="flat")["mean"]) - 0.9) < 2e-6
    figs = sorted(p.name for p in (tmp / "o").glob("X__*"))
    assert figs == ["X__4_floor__first.pdf", "X__4_floor__first.png", "X__4_floor__rev.pdf", "X__4_floor__rev.png"], figs
    return dict(curves=len(cur), stages=len(stg))


if __name__ == "__main__":
    for f in (test_defaults, test_horizon, test_frozen, test_refusals, test_jobs, test_plot):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
