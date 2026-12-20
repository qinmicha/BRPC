"""Checks of the v5.2 borrow rules in the fast theta screen (specification docs/notes/v52_spec.md; workdoc section "v5.2
negative transfer (1-D screen)"; calib/recall/borrow_v52.py, calib/recall/borrow_rules.py, quick_theta_screen.py
--borrow v52 --borrow_full).
    python -m calib.recall.test_borrow_v52 [test ...]          (about a minute; names: only those)

1. interface: the rule list, parse_rule, is_v52, "v52", refusals; proj_log_value, logit_path (by hand, = lambda_path
   without share where that does not round, not absorbed where it does) and sgate_weights against loops;
2. old_unchanged: without a v5.2 rule and without --borrow_full the JSON (key order included) and the printed text of
   six command lines are those of the code at tag recall-v5.1 (a copy from git archive in a temporary folder, run in
   its own process), apart from times;
3. same_numbers: in a v5.2 run the v4.5 rules have the v4.5 path's entries (mix:log:0 up to rounding) and query fields; the
   rest of the output is
   that of a run without --borrow; wflat:0.02 = original and wflat:1 = flat = local at every n, after m too; pooled =
   the source all-always, oracle-cand = the source oracle-1 (where the grid rule fires) of a --horizon 6 run; the
   oracle-switch error is the smaller one; hmass, fired, k;
4. by_hand: for every record of a stream (n <= m and after m) every rule's prior from its definition written out, its
   filter from tau with the generator of the query n (after m: of the query n = m), the mix / pmix recursions and dL, de
   from a filter loop written out, hmass, fc_se and N_next;
   unshared_mix: lambda of a mix without share = the accumulated log odds, also where the v4.5 recursion sticks at 0 or 1;
5. truth_blind: theta*, regimes and true curves scrambled leave every rule but the two oracles unchanged;
6. mix_wflat: on a grid (exact filtering) mix:log:0 = wflat:0.51 to rounding, with tempered likelihoods, and not with a
   share or logpt; with many particles the two estimates differ by Monte Carlo error only;
7. no_hist: the segments without candidates are recorded with the local estimate, every batch of the stream once;
   gated: with alpha = 0 (--kappa inf) the adaptive weights stay at 1 / 2;
8. table: the printed NTR_0 and firing without a similar window, early and over all queries with history, against loops and
   against summarize_v52;
9. refusals, the jobs file figs/recall/logs/s02_v52.jobs (LF, ten conditions, the options of the earlier jobs, each line
   runs with the launcher's COMMON options on tiny streams), and the launcher: a job without its JSON is logged as MISSING
   and makes the exit code 1.
"""
from __future__ import annotations

import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp

from . import borrow_rules as BR
from . import borrow_v52 as BV
from . import quick_theta_screen as Q
from . import summarize_v52 as SV
from .alpha_rules import RULES as RULES_V43
from .multiregime import GRID_H
from .test_track_v44 import _main, _refused, _run
from .theta_fuse_pf import systematic

S = Q.load_settings()
ROOT = Path(__file__).resolve().parents[2]
TAG0 = "recall-v5.1"
OLD4 = ["original", "mix:log:0", "mix:log:0.1", "mix:logpt:0.1"]        # the v4.5 rules of the v5.2 list
KCOV = Q.kappa_value("cov-len:4")


def _stream(seed=1020, nseg=12, **kw):
    return Q.make_stream(seed, Q.make_cfg(dict(n_segments=nseg, phase_mode="reset", **kw)))


def _screen(st, rules=BR.RULES_V52, M=32, full=True, horizon=3, priors=("distance", "all", "flat"), kappa=KCOV):
    b = (BR.parse_rules(rules), 6) + ((True,) if full else ())
    return Q.screen_stream(1020, st.cfg, False, M, horizon, S, list(priors), stream=st, kappa=kappa, v42=True,
                           s2="floor", v44=True, borrow=b)


def _eq(a, b) -> bool:
    """Equal values (nan equals nan; dicts and lists entry by entry)."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return a == b


def _close(a: dict, b: dict) -> bool:
    """_eq up to rounding in the floats."""
    return a.keys() == b.keys() and all(_eq(a[k], b[k]) or (isinstance(a[k], float) and math.isclose(
        a[k], b[k], rel_tol=1e-9, abs_tol=1e-12)) for k in a)


def _capture(fn):
    """Runs fn() and returns (its result, the contexts and arguments of every borrow_v52.segment call)."""
    calls, orig = [], BV.segment

    def spy(c, tau, length, ents, visit):
        calls.append((c, tau, length, np.array(ents, int), visit))
        return orig(c, tau, length, ents, visit)

    BV.segment = spy
    try:
        return fn(), calls
    finally:
        BV.segment = orig


# ------------------------------------------------------------------------------------------------------------ tests
def test_interface():
    spec = ("original flat pooled last wflat:0 wflat:0.02 wflat:0.1 wflat:0.25 wflat:0.5 wflat:0.51 wflat:0.75 wflat:1 "
            "mix:log:0 mix:log:0.1 mix:logpt:0.1 pmix:0.25 pmix:1 pmix:4 sgate:8 sgate:all oracle-switch oracle-cand")
    assert BR.RULES_V52 == tuple(spec.split())
    assert [r["label"] for r in BR.parse_rules(["v52"])] == list(BR.RULES_V52)
    assert [r["label"] for r in BR.parse_rules(["strict:0.3,v52"])] == ["original", "strict:0.3"] + list(BR.RULES_V52[1:])
    assert [BR.is_v52(BR.parse_rule(x)) for x in BR.RULES_V52] == [x not in OLD4 for x in BR.RULES_V52]
    assert not any(BR.is_v52(BR.parse_rule(x)) for x in BR.RULES_V45)
    P = BR.parse_rule
    assert P("wflat:0.51") == dict(label="wflat:0.51", kind="wflat", W=0.51) and P("pmix:4")["C"] == 4.0
    assert P("sgate:8")["K"] == 8 and P("sgate:all")["K"] is None and P("flat") == dict(label="flat", kind="flat")
    assert P("oracle-cand")["oracle"] is True and P("oracle-switch")["oracle"] is True and "oracle" not in P("pooled")
    for s in ("wflat", "wflat:1.1", "wflat:-0.1", "wflat:nan", "pmix", "pmix:0", "pmix:-1", "pmix:inf", "sgate", "sgate:0",
              "sgate:2.5", "sgate:08", "flat:1", "last:2", "pooled:8", "oracle", "oracle-cand:1", "v52"):
        try:
            P(s)
        except ValueError:
            continue
        raise AssertionError(f"accepted {s!r}")
    try:
        BR.parse_rules(["v52", "flat"])
    except ValueError:
        pass
    else:
        raise AssertionError("a rule twice")
    # proj_log_value: alpha once, zero for a gated batch
    v = BR.proj_log_value([0.3, 0.5, 9.0], [20, 6, 10], [0.04, 0.09, float("nan")], [1.0, 0.0625, 0.0], 0.25)
    assert np.allclose(v, [-0.25 * 20 * 0.3 / 0.08, -0.25 * 0.0625 * 6 * 0.5 / 0.18, 0.0], rtol=1e-15) and v[2] == 0.0
    assert float(BR.proj_log_value(0.3, 20, 0.04, 1.0, 2.0)) == -2.0 * 20 * 0.3 / 0.08
    for bad in (dict(s2=0.0), dict(s2=float("nan")), dict(alpha=-0.5), dict(C=0.0)):
        kw = dict(dict(L=0.1, N=5, s2=0.04, alpha=1.0, C=1.0), **bad)
        try:
            BR.proj_log_value(**kw)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")
    # logit_path by hand: odds 1 : 1, then x u_rec / u_loc = 0.2 / 0.8, 0.1 / 0.5, 0.2 / 0.6
    lr, lo = np.log([0.2, 0.1, 0.2]), np.log([0.8, 0.5, 0.6])
    lam, od = BR.logit_path(lr, lo)
    assert np.allclose(lam, [1 / 5, 1 / 21, 1 / 61], rtol=1e-14) and np.allclose(od, -np.log([4, 20, 60]), rtol=1e-14)
    rng = np.random.default_rng(0)
    a, b = rng.normal(0, 2, (2, 9))
    for l0 in (0.5, 0.3):
        assert np.allclose(BR.logit_path(a, b, l0)[0], BR.lambda_path(a, b, l0), rtol=1e-12)
    for s in range(1, 10):                                    # a longer path starts with the shorter one
        assert np.array_equal(BR.logit_path(a[:s], b[:s])[1], BR.logit_path(a, b)[1][:s])
    up = [2000.0, -2000.0, -1.0]                              # rounds to 1: absorbing for lambda_path only
    assert BR.lambda_path(up, [0.0] * 3)[-1] == 1.0 and math.isclose(BR.logit_path(up, [0.0] * 3)[0][-1], 1 / (1 + math.e))
    assert np.array_equal(BR.logit_path([1.0, 2.0], [0.0, 0.0], 0.0)[0], [0.0, 0.0])
    assert BR.logit_path([-math.inf, 1.0], [-math.inf, 0.0])[1][-1] == 1.0
    # sgate_weights against loops (ties: the earlier position)
    D2 = np.array([0.3, 0.1, 0.1, 0.5, 0.0, 0.7])
    for K, n in ((3, 4), (None, 2), (50, 6), (1, 1)):
        pos, om, lam = BR.sgate_weights(D2, n, K, 1.0, 0.45)
        o = sorted(range(6), key=lambda i: (D2[i], i))[:K if K is not None else 6]
        sm = sum(math.exp(-D2[i]) for i in o) / len(o)
        w = [math.exp(-n * D2[i]) for i in o]
        assert list(pos) == o and np.allclose(om, np.array(w) / sum(w), rtol=1e-13)
        assert math.isclose(lam, sm / (sm + math.exp(-0.45 ** 2)), rel_tol=1e-13)
    assert math.isclose(BR.sgate_weights(np.zeros(5), 3, 8, 1.0, 0.45)[2], 1 / (1 + math.exp(-0.2025)), rel_tol=1e-14)
    assert BR.sgate_weights(np.zeros(0), 1, 8, 1.0, 0.45)[2] == 0.0
    far = BR.sgate_weights(np.array([800.0, 900.0]), 6, 8, 1.0, 0.45)          # exp(-D2) underflows: still finite weights
    assert np.allclose(far[1], [1.0, 0.0]) and 0.0 <= far[2] < 1e-300
    return dict(rules=len(BR.RULES_V52))


CMDS = [["--seeds", "1020", "--phase", "reset", "--particles", "32", "--n_segments", "8"],
        ["--seeds", "1020", "--particles", "32", "--n_segments", "8", "--kappa", "0.5", "--priors", "distance", "pop-fallback"],
        ["--seeds", "1020", "--phase", "reset", "--particles", "32", "--n_segments", "10", "--steps", "--priors", "distance",
         "all", "flat", "--kappa", "cov-len:4", "--s2", "floor", "--v44", "--track", "20"],
        ["--seeds", "1020", "--phase", "reset", "--particles", "32", "--n_segments", "10", "--steps", "--priors", "distance",
         "all", "flat", "--kappa", "cov-len:4", "--s2", "floor", "--v44", "--borrow_horizon", "6", "--borrow"]
        + list(BR.RULES_V45),
        ["--seeds", "1021", "--phase", "random", "--particles", "32", "--n_segments", "10", "--priors", "distance",
         "--kappa", "0", "--v44", "--cfg", "partial_share=1.0", "--borrow", "mix:log:0.1", "--borrow_horizon", "4"],
        ["--seeds", "1020", "--phase", "reset", "--particles", "32", "--cfg", "no_reuse=0.45", "--n_segments", "8", "--kappa",
         "cov-len:4", "--s2", "floor", "--v44", "--borrow", "original", "mix:log:0"]]
DRIVER = """
import contextlib, io, json, re, sys
from calib.recall import quick_theta_screen as Q
out = dict(file=Q.__file__, runs=[])
for i, args in enumerate(json.loads(sys.argv[1])):
    js = f"{sys.argv[2]}_{i}.json"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert Q.main(args + ["--json", js]) == 0
    d = json.load(open(js, encoding="utf-8"))
    d.pop("argv")
    for s in d["streams"]:
        s.pop("seconds")
    t = re.sub(r"wrote \\S+", "wrote X", re.sub(r"\\d+\\.\\d s", "X s", buf.getvalue()))
    out["runs"].append([json.dumps(d), t])
json.dump(out, open(sys.argv[2] + ".out", "w", encoding="utf-8"))
"""


def test_old_unchanged():
    tmp = Path(tempfile.mkdtemp(prefix="recall_v51_"))
    ar = subprocess.run(["git", "archive", "-o", str(tmp / "a.tar"), TAG0, "calib", "figs/recall/s02/v4o/tuned_v4o.json"],
                        cwd=ROOT, capture_output=True, text=True)
    if ar.returncode != 0:
        raise RuntimeError(f"no copy of {TAG0} to compare with (git fetch --tags): {ar.stderr.strip()}")
    with tarfile.open(tmp / "a.tar") as tf:
        tf.extractall(tmp / "ref", filter="data")
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PYTHONPATH="")
    pr = {k: subprocess.Popen([sys.executable, "-W", "ignore", "-c", DRIVER, json.dumps(CMDS), str(tmp / k)], cwd=d, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
          for k, d in (("new", ROOT), ("old", tmp / "ref"))}
    res = {}
    for k, p in pr.items():
        txt, _ = p.communicate(timeout=600)
        assert p.returncode == 0, (k, txt[-2000:])
        res[k] = json.loads((tmp / f"{k}.out").read_text(encoding="utf-8"))
    assert Path(res["old"]["file"]).resolve().is_relative_to((tmp / "ref").resolve()), res["old"]["file"]
    assert Path(res["new"]["file"]).resolve().is_relative_to(ROOT)
    for args, a, b in zip(CMDS, res["new"]["runs"], res["old"]["runs"]):
        assert a[0] == b[0], f"JSON differs from {TAG0}: {args}"
        assert a[1] == b[1], f"printed text differs from {TAG0}: {args}"
        assert "v52" not in a[0] and "no_hist" not in a[0] and "fc_se" not in a[0]
    return dict(command_lines=len(CMDS), json_bytes=sum(len(a[0]) for a in res["new"]["runs"]))


def test_same_numbers():
    st = _stream()
    more = ["strict:0.30", "accum:3", "mix:sq:0.1", "pred", "pred+mix", "pred-chi:0.9:sig", "ugate:0.9"]
    r = _screen(st, list(BR.RULES_V52) + more)
    old = Q.screen_stream(1020, st.cfg, False, 32, 6, S, ["distance", "all", "flat", "all-always", "oracle-1"], stream=st,
                          kappa=KCOV, v42=True, s2="floor", v44=True, borrow=(BR.parse_rules(OLD4 + more), 6))
    new = {(b["seg"], b["n"]): b for b in r["borrow"]}
    steps = {(q["seg"], q["n"]): q for q in old["steps"]}
    extra = {"hmass", "fc_se"}
    for b in old["borrow"]:                                    # the v4.5 path, rule entries and query fields
        a = new[(b["seg"], b["n"])]
        assert not a["no_hist"] and not a["frozen"]
        for k, v in b.items():
            if isinstance(v, dict):                            # mix:log:0: the same lambda by another sum
                same = _close if k == "mix:log:0" else _eq
                assert same(v, {x: y for x, y in a[k].items() if x not in extra}), (b["seg"], b["n"], k)
            else:
                assert _eq(v, a[k]), (b["seg"], b["n"], k)
    assert len(old["borrow"]) == sum(not b["no_hist"] and not b["frozen"] for b in r["borrow"])
    n = dict(records=len(r["borrow"]), v45=len(old["borrow"]), frozen=0, switch_rec=0, cand=0)
    for (sg, nn), b in new.items():
        o, f = b["original"], b["flat"]
        assert _eq(b["wflat:0.02"], {k: v for k, v in o.items() if k != "acc_bins"}), (sg, nn)
        assert _eq(b["wflat:1"], f) and not f["fired"] and f["hmass"] == 0.0 and f["k"] == 0
        assert f["est"] == b["est_local"] and f["err"] == b["err_local"] and _eq(f["fc_se"], b["fc_se_local"])
        e = min(b["err_local"], o["err"])
        assert b["oracle-switch"]["err"] == e and b["oracle-switch"]["fired"] == (o["err"] < b["err_local"])
        n["switch_rec"] += b["oracle-switch"]["fired"]
        n["frozen"] += b["frozen"]
        always = not b["no_hist"]
        for lab in ("pooled", "last", "sgate:8", "sgate:all", "oracle-cand"):
            assert b[lab]["fired"] == always and (b[lab]["hmass"] > 0) == always
        for lab in ("wflat:0", "wflat:0.51", "mix:log:0.1", "pmix:1"):
            assert b[lab]["fired"] == o["fired"] and b[lab]["k"] == o["k"]
        if always:
            assert b["sgate:8"]["k"] == min(8, b["n_cand"]) and b["sgate:all"]["k"] == b["pooled"]["k"] == b["n_cand"]
            assert b["sgate:8"]["hmass"] <= 1 / (1 + math.exp(-0.2025)) + 1e-12
        if always and not b["frozen"]:
            q = steps[(sg, nn)]
            keys = ("est", "err", "k", "wtrue", "has")
            assert all(_eq(b["pooled"][k], q["all-always"][k]) for k in keys), (sg, nn)
            if q["oracle-1"]["fired"]:
                assert all(_eq(b["oracle-cand"][k], q["oracle-1"][k]) for k in keys), (sg, nn)
                n["cand"] += 1
        h = dict(original=0.98, last=0.98, pooled=0.98, **{"wflat:0": 1.0, "wflat:0.51": 0.49, "mix:log:0": 0.49,
                                                           "pmix:4": 0.49, "oracle-cand": 0.98})
        for lab, v in h.items():
            assert math.isclose(b[lab]["hmass"], v if b[lab]["fired"] else 0.0, rel_tol=1e-12), (lab, b[lab]["hmass"])
    assert n["frozen"] and n["switch_rec"] and n["cand"]
    # the rest of a run's output does not change
    d0, _ = _run([])
    d1, p1 = _run(["--borrow", "v52", "--borrow_full"])
    v = d1["config"]["v44"].pop("v52")
    assert v == dict(version=BV.VERSION, full=True, m=6, wflat=0.02, lam0=0.5, beta=1.0, eps=0.45,
                     oracles=["oracle-switch", "oracle-cand"])
    assert d1["config"]["v44"].pop("borrow") == list(BR.RULES_V52) and d1["config"]["v44"].pop("borrow_horizon") == 6
    d1["config"]["v44"].pop("borrow_dtrue_bins")
    assert all(s.pop("borrow") for s in d1["streams"]) and d0 == d1 and "v5.2 borrow rules" in p1
    return n


def _hand(c, tau, n, ents, rl):
    """(history batches, weights, flat weight, history mass) of rule rl at the query after batch tau + n - 1, from its
    definition; None: it does not borrow.  For pmix, mix and oracle-switch the prior of rec (original)."""
    kind = rl["kind"]
    D2 = [sum(float(((c.mu[a + r] - c.mu[tau + r]) ** 2) @ GRID_H) for r in range(n)) / n for a in ents]
    D2s = Q.pair_e(c.spg, c.tr, c.mu, (ents[:, None] + np.arange(n)).reshape(-1),
                   np.tile(tau + np.arange(n), len(ents))).reshape(len(ents), n).mean(1)
    assert np.allclose(D2, D2s, rtol=1e-10)                   # the screen's own rounding from here on
    if kind in ("original", "wflat", "mix", "pmix", "oracle-switch"):
        W = rl["W"] if kind == "wflat" else 0.02
        inQ = [i for i in range(len(ents)) if D2[i] <= 0.45 ** 2]
        if not inQ or W == 1.0:
            return None
        s = [math.exp(-n * (D2[i] - min(D2))) for i in inQ]
        q = [x / sum(s) for x in s]
        o = sorted(range(len(inQ)), key=lambda i: -q[i])[:32]
        o = [i for i in o if q[i] >= 1e-4]
        w = [q[i] / sum(q[k] for k in o) for i in o]
        g = Q._rule(c.spg, D2s, n)
        assert list(g["pos"]) == [inQ[i] for i in o] and np.allclose(g["w"], w, rtol=1e-9)
        return ents[g["pos"]], g["w"], W, (1 - W) * (0.5 if kind in ("mix", "pmix") else 1.0)
    if kind == "last":
        return np.array([tau - 1]), np.ones(1), 0.02, 0.98
    if kind == "sgate":
        o = sorted(range(len(ents)), key=lambda i: (D2[i], i))[:rl["K"] or len(ents)]
        sm = sum(math.exp(-D2[i]) for i in o) / len(o)
        w = [math.exp(-n * D2[i]) for i in o]
        lam = sm / (sm + math.exp(-0.45 ** 2))
        pos, om, l2 = BR.sgate_weights(D2s, n, rl["K"], 1.0, 0.45)
        assert list(pos) == o and np.allclose(om, np.array(w) / sum(w), rtol=1e-9) and math.isclose(lam, l2, rel_tol=1e-12)
        return ents[pos], om, 1.0 - l2, lam
    if kind == "oracle-cand":
        d = [sum((c.th[tau + r] - c.th[a + r]) ** 2 for r in range(n)) / n for a in ents]
        tie = [i for i in range(len(ents)) if d[i] <= min(d) + 1e-18]
        i = min(tie, key=lambda k: D2[k])                     # ties: the nearest in the response distance
        return ents[[i]], np.ones(1), 0.02, 0.98
    raise ValueError(kind)                                    # pooled: its order is the source's (same_numbers)


def _loop(c, tau, th0, rng, steps):
    """The bootstrap filter written out: per batch the log mean of the tempered likelihood under the particles before it,
    their mean theta_j, the projected loss L_j and the weighted mean after it."""
    out, th, w = [], th0, None
    for s in range(tau, tau + steps):
        if w is not None:
            th, _ = c.pf.move(th[systematic(w, len(th), rng.random())], rng)
        b = c.batches[s]
        x, y = b["x"], b["y"]
        sse = ((y[None, :] - np.sin(5 * th[:, None] * x[None, :]) - 5 * x[None, :]) ** 2).sum(1)
        g = np.linspace(0, 3, 1201)
        s2 = max(0.04, ((y[None, :] - np.sin(5 * g[:, None] * x[None, :]) - 5 * x[None, :]) ** 2).sum(1).min() / len(x))
        a = 1.0 if b["hi"] - b["lo"] >= 1 else (b["hi"] - b["lo"]) ** 4        # cov-len:4
        ll = -a * sse / (2 * s2)
        assert np.allclose(ll, c.pf.loglik(s, th), rtol=1e-10)
        m = sum(th) / len(th)
        L = sum((yy - math.sin(5 * m * xx) - 5 * xx) ** 2 for xx, yy in zip(x, y)) / len(x)
        w = np.exp(c.pf.loglik(s, th) - c.pf.loglik(s, th).max())
        w /= w.sum()
        out.append(dict(lu=logsumexp(ll) - math.log(len(th)), m=m, L=L, est=float(w @ th), a=a, s2=s2, N=len(x)))
    return out


def test_by_hand():
    st = _stream()
    rules = [x for x in BR.RULES_V52 if x not in ("flat", "pooled", "wflat:1")]
    r, calls = _capture(lambda: _screen(st))
    rec = {(b["seg"], b["n"]): b for b in r["borrow"]}
    cnt = dict(filters=0, adaptive=0, frozen=0, fired_rules=0)
    seg_of = {s["tau"]: k for k, s in enumerate(st.segments)}
    for c, tau, length, ents, _ in calls:
        if not len(ents):
            continue
        hand = {}                                             # (query, rule) -> prior and filter of the query n <= m
        for n in range(1, length + 1):
            nq, t = min(n, 6), tau + n - 1                    # the query whose prior and generator are in use
            b = rec[(seg_of[tau], n)]
            assert b["frozen"] == (n > 6) and b["t"] == t

            def run(p):
                rng = np.random.default_rng([c.seed, c.sid, tau + nq - 1, Q.T_FILTER])
                th0, _ = c.pf.prior_sample([] if p is None else p[0], [] if p is None else p[1],
                                           0.02 if p is None else p[2], p is None, c.M, rng)
                return th0, rng
            th0, rng = run(None)
            assert b["est_local"] == float(np.dot(*c.pf.filter_from(th0, tau, t, rng)[:2]))
            loc = _loop(c, tau, *run(None), n)
            for lab in rules:
                rl = BR.parse_rule(lab)
                if (nq, lab) not in hand:
                    hand[(nq, lab)] = _hand(c, tau, nq, ents, rl)
                p, e = hand[(nq, lab)], b[lab]
                if rl["kind"] == "oracle-switch":
                    th0, rng = run(p)
                    er = abs(float(np.dot(*c.pf.filter_from(th0, tau, t, rng)[:2])) - c.th[t])
                    assert e["err"] == (min(er, b["err_local"]) if p is not None else b["err_local"])
                    continue
                assert e["fired"] == (p is not None), (tau, n, lab)
                if p is None:
                    assert e["est"] == b["est_local"] and e["hmass"] == 0.0 and e.get("lam", 0.0) == 0.0
                    continue
                cnt["fired_rules"] += 1
                assert math.isclose(e["hmass"], p[3], rel_tol=1e-12) and e["k"] == len(p[0])
                assert e["wtrue"] == float(np.asarray(p[1]) @ (c.reg[p[0]] == c.reg[t]))
                if rl["kind"] not in ("mix", "pmix"):
                    th0, rng = run(p)
                    assert e["est"] == float(np.dot(*c.pf.filter_from(th0, tau, t, rng)[:2])), (tau, n, lab)
                    cnt["filters"] += 1
                    cnt["frozen"] += n > 6
                    continue
                f = _loop(c, tau, *run(p), n)
                lo, lam = 0.0, 0.5
                for u, v in zip(f, loc):
                    if rl["kind"] == "pmix":                  # log u = -C alpha N L / (2 s^2)
                        lo += -rl["C"] * u["a"] * u["N"] * (u["L"] - v["L"]) / (2 * u["s2"])
                    else:
                        z = (u["lu"] - v["lu"]) / (u["N"] if rl["util"] == "logpt" else 1.0)
                        lo += z
                        lam = lam * math.exp(z) / (lam * math.exp(z) + 1 - lam)
                        lam = (1 - rl["share"]) * lam + rl["share"] * 0.5
                if rl["kind"] == "pmix" or not rl["share"]:       # accumulated log odds
                    lam = 1 / (1 + math.exp(-lo)) if lo > -700 else 0.0
                if rl["kind"] == "pmix":
                    assert math.isclose(e["logit"], lo, rel_tol=1e-9, abs_tol=1e-9), (tau, n, lab, e["logit"], lo)
                assert math.isclose(e["lam"], lam, rel_tol=1e-9, abs_tol=1e-12), (tau, n, lab, e["lam"], lam)
                est = (1 - lam) * loc[-1]["est"] + lam * f[-1]["est"]
                assert math.isclose(e["est"], est, rel_tol=1e-9), (tau, n, lab)
                if lab == "pmix:1":                           # the diagnostics at batch t, before the filters take it
                    assert math.isclose(b["dL"], f[-1]["L"] - loc[-1]["L"], rel_tol=1e-9, abs_tol=1e-12)
                    d = abs(f[-1]["m"] - st.batches[t]["th"]) - abs(loc[-1]["m"] - st.batches[t]["th"])
                    assert math.isclose(b["de"], d, rel_tol=1e-9, abs_tol=1e-12)
                cnt["adaptive"] += 1
            if not b["original"]["fired"]:
                assert math.isnan(b["dL"]) and math.isnan(b["de"])
            # the forecast of the next batch of the segment (theta only), coverage of the batch
            assert b["c_t"] == st.batches[t]["hi"] - st.batches[t]["lo"]
            if n == length:
                assert math.isnan(b["N_next"]) and all(math.isnan(b[x]["fc_se"]) for x in BR.RULES_V52)
            else:
                x, y = st.batches[t + 1]["x"], st.batches[t + 1]["y"]
                assert b["N_next"] == len(x)
                for lab in BR.RULES_V52:
                    se = sum((yy - math.sin(5 * b[lab]["est"] * xx) - 5 * xx) ** 2 for xx, yy in zip(x, y))
                    assert math.isclose(b[lab]["fc_se"], se, rel_tol=1e-9), (tau, n, lab)
    assert cnt["frozen"] and cnt["adaptive"]
    return cnt


def test_unshared_mix():
    """lambda of a mix without share in a v5.2 run = the accumulated log odds of its two filters (values from
    quick_theta_screen.filter_trace) at every n, also where the recursion of lambda itself sticks at 1 (two particles, no
    coverage weight: often); with a share, and in a run without v5.2 rules, that recursion to the last bit."""
    st, mixes = _stream(904), ["mix:log:0", "mix:logpt:0", "mix:sq:0", "mix:log:0.1"]

    def screen(rules, *full):
        return Q.screen_stream(904, st.cfg, False, 2, 3, S, ["distance"], stream=st, kappa=0.0, v42=True, s2="floor", v44=True,
                               borrow=(BR.parse_rules(rules), 6, *full))
    r, calls = _capture(lambda: screen(mixes + ["flat"], True))
    v45 = {(b["tau"], b["n"]): b for b in screen(mixes)["borrow"]}
    n = dict(fired=0, stuck=0, stuck_after_m=0)
    for c, tau, _, ents, _ in calls:
        for b in (x for x in r["borrow"] if x["tau"] == tau and x["original"]["fired"]):
            nq, p = min(b["n"], 6), _hand(c, tau, min(b["n"], 6), ents, BR.parse_rule("mix:log:0"))
            tr = []
            for hist, w, W, flat in ((p[0], p[1], p[2], False), ([], [], 0.02, True)):
                rng = np.random.default_rng([c.seed, c.sid, tau + nq - 1, Q.T_FILTER])
                th0, _ = c.pf.prior_sample(hist, w, W, flat, c.M, rng)
                th, wt, lu, lq, N = Q.filter_trace(c.pf, th0, tau, b["t"], rng, c.batches)
                tr.append(dict(log=np.asarray(lu), logpt=np.asarray(lu) / np.asarray(N), sq=np.asarray(lq), est=float(wt @ th)))
            for lab in mixes:
                rl, e = BR.parse_rule(lab), b[lab]
                a, z = (x[rl["util"]] for x in tr)
                rec, lo = float(BR.lambda_path(a, z, share=rl["share"])[-1]), sum(float(x) - float(y) for x, y in zip(a, z))
                lam = rec if rl["share"] else 1 / (1 + math.exp(-lo)) if lo > -700 else 0.0
                same = e["lam"] == lam if rl["share"] else math.isclose(e["lam"], lam, rel_tol=1e-9)
                assert same, (tau, b["n"], lab, e["lam"], lam)
                assert math.isclose(e["est"], (1 - lam) * tr[1]["est"] + lam * tr[0]["est"], rel_tol=1e-9), (tau, b["n"], lab)
                if b["n"] <= 6:
                    assert v45[(tau, b["n"])][lab]["lam"] == rec, (tau, b["n"], lab)
                n["fired"] += 1
                n["stuck"] += abs(rec - lam) > 0.5
                n["stuck_after_m"] += abs(rec - lam) > 0.5 and b["n"] > 6
    assert n["stuck"] > n["stuck_after_m"] > 0, n              # both at n <= m and after it
    return n


def test_truth_blind():
    st = _stream()
    r0 = _screen(st)
    st2 = copy.deepcopy(st)
    rng = np.random.default_rng(3)
    for b in st2.batches:
        b["th"] = float(rng.uniform(0, 3))
        b["reg"] = int(rng.integers(0, 9))
    st2.f_grid = np.asarray(st2.f_grid) + rng.normal(0, 1, np.shape(st2.f_grid))
    r1 = _screen(st2)
    truth = {"wtrue", "has", "err", "acc_bins"}               # evaluation of an entry, not what the rule does
    n = moved = 0
    assert len(r0["borrow"]) == len(r1["borrow"])
    for a, b in zip(r0["borrow"], r1["borrow"]):
        for k in ("seg", "n", "len", "tau", "t", "n_cand", "k_grid", "N_t", "alpha_t", "est_local", "no_hist", "frozen", "c_t",
                  "N_next", "fc_se_local", "dL"):
            assert _eq(a[k], b[k]), k
        for lab in BR.RULES_V52:
            x, y = ({k: v for k, v in q[lab].items() if k not in truth} for q in (a, b))
            if lab.startswith("oracle-"):
                moved += not _eq(x, y)
            else:
                assert _eq(x, y), (a["seg"], a["n"], lab)
                n += len(x)
    assert moved > 0, "the oracles do not react to the truth: the scramble does nothing"
    return dict(values=n, oracle_entries_changed=moved)


def _grid_identity():
    """Exact filtering on a grid: the trust-weighted estimate of two filters against one filter of the mixed prior."""
    g = np.linspace(0, 3, 401)
    T = np.exp(-0.5 * ((g[None, :] - g[:, None]) / 0.05) ** 2)
    T = 0.98 * T / T.sum(1, keepdims=True) + 0.02 / len(g)
    U = np.full(len(g), 1 / len(g))
    H = np.exp(-0.5 * ((g - 2.0) / 0.08) ** 2)                # the history law, away from the truth (1.2)
    H /= H.sum()
    rng = np.random.default_rng(1)
    al, LL = [1.0, 0.0625, 1.0, 0.0625, 0.4], []
    N = [6, 20, 10, 6, 20]
    for a, m in zip(al, N):                                   # tempered log likelihoods, the same for every filter
        x = rng.uniform(0, 1, m)
        y = np.sin(5 * 1.2 * x) + 5 * x + rng.normal(0, 0.2, m)
        LL.append(-a * ((y[None, :] - np.sin(5 * g[:, None] * x[None, :]) - 5 * x[None, :]) ** 2).sum(1) / (2 * 0.3))

    def filt(p):
        lu, est = [], []
        for s, ll in enumerate(LL):
            p = p if s == 0 else p @ T
            u = float(p @ np.exp(ll))
            p = p * np.exp(ll) / u
            lu.append(math.log(u))
            est.append(float(p @ g))
        return np.array(lu), np.array(est)
    lr, er = filt(0.98 * H + 0.02 * U)
    ll, el = filt(U)
    _, ew = filt(0.49 * H + 0.51 * U)
    _, e2 = filt(0.98 * H + 0.02 * U)
    lam = BR.lambda_path(lr, ll)
    d0 = np.abs((1 - lam) * el + lam * er - ew).max()
    lam4 = BR.lambda_path(lr, ll, 0.4)                         # another lambda_0: W = 1 - 0.98 lambda_0
    _, ew4 = filt(0.98 * 0.4 * H + (1 - 0.98 * 0.4) * U)
    d4 = np.abs((1 - lam4) * el + lam4 * er - ew4).max()
    ls, lp = BR.lambda_path(lr, ll, share=0.1), BR.lambda_path(lr / N, ll / N)
    ds, dp = (np.abs((1 - v) * el + v * er - ew).max() for v in (ls, lp))
    assert d0 < 1e-12 and d4 < 1e-12 and min(ds, dp) > 1e-3 and np.abs(e2 - ew).max() > 1e-2, (d0, d4, ds, dp)
    return d0, ds, dp


def test_mix_wflat():
    d0, ds, dp = _grid_identity()
    # particles: R independent generators per query, M particles per filter, the stream's history (256 particles)
    M, R, rows = 8192, 16, []
    orig = BV.segment

    def many(c, tau, length, ents, visit):
        out = orig(c, tau, length, ents, visit)
        fired = [b["n"] for b in out if b["original"]["fired"] and b["n"] <= 3]
        if fired and len(rows) < 15:
            reps = []
            for k in range(R):
                cc = SimpleNamespace(**dict(vars(c), M=M, bor_H=3, v52=SimpleNamespace(**dict(vars(c.v52), tag=9000 + k,
                                                                                              full=False))))
                reps.append(orig(cc, tau, length, ents, visit))
            for n in fired:
                e = {lab: np.array([x[n - 1][lab]["est"] for x in reps]) for lab in ("mix:log:0", "wflat:0.51", "original")}
                d = e["mix:log:0"] - e["wflat:0.51"], e["original"] - e["wflat:0.51"]
                rows.append([v.mean() / (v.std(ddof=1) / math.sqrt(R)) for v in d] + [np.abs(v).mean() for v in d])
        return out

    BV.segment = many
    try:
        _screen(_stream(nseg=14), ["original", "mix:log:0", "wflat:0.51"], M=256, full=False)
    finally:
        BV.segment = orig
    t_mix, t_orig, a_mix, a_orig = np.array(rows).T
    rms = [float(np.sqrt((v ** 2).mean())) for v in (t_mix, t_orig)]
    # an unbiased difference has t ~ t(R - 1): root mean square sqrt(15 / 13) = 1.07, +- 0.2 over 15 queries
    assert rms[0] < 1.8 and rms[1] > 3 * rms[0] and a_mix.mean() < 0.5 * a_orig.mean(), (rms, a_mix.mean(), a_orig.mean())
    return dict(grid=float(f"{d0:.1g}"), grid_share=round(float(ds), 4), grid_logpt=round(float(dp), 4), queries=len(rows),
                rms_t_mix=round(rms[0], 2), median_t_original=round(float(np.median(np.abs(t_orig))), 1),
                absdiff_mix=round(float(a_mix.mean()), 5),
                absdiff_original=round(float(a_orig.mean()), 5))


def test_no_hist():
    st = _stream()
    r, calls = _capture(lambda: _screen(st))
    lens = [s["len"] for s in st.segments]
    assert [(b["seg"], b["n"]) for b in r["borrow"]] == [(k, n) for k, L in enumerate(lens) for n in range(1, L + 1)]
    first = [b for b in r["borrow"] if b["no_hist"]]
    assert {b["seg"] for b in first} == {0} and len(first) == lens[0] > 6          # later segments have candidates
    c = calls[0][0]
    for b in first:
        t, nq = b["t"], min(b["n"], 6)
        rng = np.random.default_rng([c.seed, c.sid, nq - 1, Q.T_FILTER])
        th0, _ = c.pf.prior_sample([], [], 0.02, True, c.M, rng)
        e = float(np.dot(*c.pf.filter_from(th0, 0, t, rng)[:2]))
        assert b["est_local"] == e and b["err_local"] == abs(e - st.batches[t]["th"]) and b["visit"] == "first"
        assert b["n_cand"] == b["n_same"] == b["k_grid"] == 0 and math.isnan(b["dtrue_all"]) and math.isnan(b["dL"])
        assert b["reg"] == st.batches[t]["reg"] and b["frozen"] == (b["n"] > 6) and b["len"] == lens[0]
        for lab in BR.RULES_V52:
            v = b[lab]
            assert not v["fired"] and v["est"] == e and v["hmass"] == 0.0 and v["k"] == 0 and _eq(v["fc_se"], b["fc_se_local"])
            assert v.get("lam", 0.0) == 0.0 and ("lam" in v) == lab.startswith(("mix", "pmix"))
    # without --borrow_full: n <= 6 everywhere; the same records
    s = _screen(st, full=False)
    full = {(b["seg"], b["n"]): b for b in r["borrow"]}
    assert [(b["seg"], b["n"]) for b in s["borrow"]] == [(k, n) for k, L in enumerate(lens) for n in range(1, min(L, 6) + 1)]
    assert all(_eq(b, full[(b["seg"], b["n"])]) for b in s["borrow"])
    # a short first segment has a smoothed law for its last batch but no window of 6: still no history, last included
    st5 = Q.make_stream(1024, Q.make_cfg(dict(n_segments=6, phase_mode="reset", len_min=3, len_max=9)))
    k5 = 0
    (r5, calls) = _capture(lambda: _screen(st5))
    for (c, tau, L, ents, _), sg in zip(calls, st5.segments):
        rs = [b for b in r5["borrow"] if b["tau"] == tau]
        assert len(rs) == L == sg["len"] and all(b["no_hist"] == (len(ents) == 0) for b in rs)
        assert all(b["last"]["fired"] == (len(ents) > 0) for b in rs)
        k5 += tau > 0 and len(ents) == 0 and (tau - 1) in c.pf.smo
    assert k5 > 0
    return dict(records=len(r["borrow"]), no_hist=len(first), later_segments_without_candidates=k5)


def test_gated():
    """alpha = 0 (--kappa inf): a batch without all four quarters tells the filters and the adaptive weights nothing."""
    inf = Q.kappa_value("inf")
    r = _screen(_stream(nseg=8, partial_share=1.0), kappa=inf)             # every batch gated
    n = 0
    for b in r["borrow"]:
        assert b["alpha_t"] == 0.0
        for lab in ("mix:log:0", "mix:logpt:0.1", "pmix:0.25", "pmix:4"):
            e = b[lab]
            if e["fired"]:
                assert e["lam"] == 0.5 and e.get("logit", 0.0) == 0.0
                assert math.isclose(e["est"], 0.5 * (b["est_local"] + b["original"]["est"]), rel_tol=1e-12)
                assert math.isfinite(b["dL"])
                n += 1
    r = _screen(_stream(nseg=8), kappa=inf)                                 # full batches in between
    full = [b for b in r["borrow"] if b["alpha_t"] == 1.0 and b["pmix:1"]["fired"]]
    assert n and full and any(b["pmix:1"]["logit"] != 0.0 for b in full)
    return dict(fired=n, full=len(full))


def test_table():
    """The printed table against loops over the JSON and against the summary: NTR_0 and the firing without a similar window
    over the queries with n <= 3 (early) and over all queries with history."""
    js = Path(tempfile.mkdtemp()) / "t.json"
    txt = _main(["--seeds", "902", "--particles", "32", "--n_segments", "14", "--kappa", "cov-len:4", "--s2", "floor", "--v44",
                 "--priors", "distance", "--borrow", "v52", "--borrow_full", "--json", str(js)])
    recs = [b for s in json.loads(js.read_text(encoding="utf-8"))["streams"] for b in s["borrow"]]
    ends = np.cumsum([2, 22, 10, 12, 9, 13, 12, 8, 18, 12, 8, 8])
    rows = [[x[i:j].strip() for i, j in zip(ends, ends[1:])] for x in txt[txt.index(BV.VERSION + " rules"):].splitlines()[1:24]]
    assert rows[0] == ["rule", "early rev", "early first", "all n", "early fcRMSE", "early NTR_0", "NTR_0", "early fired nosim",
                       "fired nosim", "hmass", "lam"]
    assert [x[0].replace(" [ORACLE]", "") for x in rows[1:]] == list(BR.RULES_V52)
    elig = [b for b in recs if not b["no_hist"]]
    q = SV._queries_1d(recs, BR.RULES_V52)
    M, moved = SV.masks(q), [0, 0]
    for lab, row in zip(BR.RULES_V52, rows[1:]):
        cells, L = dict(zip(rows[0], row)), SV.levels(q, lab, M)
        for w, pre, b in (("early", "early ", [b for b in elig if b["n"] <= 3]), ("all", "", elig)):
            nos = [x for x in b if x["dtrue_all"] > 0.45]
            ntr = sum(x[lab]["err"] - x["err_local"] >= 1e-9 for x in b) / len(b)
            fn = sum(x[lab]["fired"] for x in nos) / len(nos)
            assert cells[pre + "NTR_0"] == f"{ntr:.3f}" == f"{L[('ntr0', w, 'all')]:.3f}", (lab, w, cells, ntr)
            assert cells[pre + "fired nosim"] == f"{fn:.3f}" == f"{L[('fired', w, 'nosim')]:.3f}", (lab, w, cells, fn)
        moved[0] += cells["early NTR_0"] != cells["NTR_0"]
        moved[1] += cells["early fired nosim"] != cells["fired nosim"]
    assert min(moved) > 0 and any(b["frozen"] for b in elig) and len(elig) < len(recs)
    return dict(rows=len(rows) - 1, ntr_differs=moved[0], nosim_differs=moved[1])


def test_refusals():
    b = ["--seeds", "1020", "--phase", "reset", "--particles", "16", "--n_segments", "6"]
    _refused(b + ["--v44", "--borrow_full"], "--borrow_full needs --borrow")
    _refused(b + ["--borrow", "v52", "--borrow_full"], "v4.4 run")
    _refused(b + ["--v44", "--borrow", "v52", "--borrow_full", "--borrow_horizon", "4"], "n = m = 6")
    _refused(b + ["--v44", "--borrow", "pmix:0"], "borrow rule")
    _refused(b + ["--v44", "--borrow", "v52", "flat"], "twice")
    _refused(b + ["--v44", "--borrow", "v52", "--kappa", "alpha-pop"], "v4.3")
    _refused(b + ["--v44", "--borrow_full", "--grid", "s2=floor,nofloor"], "2")       # argparse: exit status 2
    # gates that read the truth: alpha-oracle by the v5.2 check, the v4.3 oracles with every --borrow
    orc = [k for k, v in RULES_V43.items() if v["oracle"]]
    _refused(b + ["--v44", "--borrow", "v52", "--kappa", "alpha-oracle"], "its alphas read the truth")
    _refused(b + ["--v44", "--borrow", "original", "flat", "--kappa", "alpha-oracle:0.1"], "its alphas read the truth")
    _refused(b + ["--v44", "--borrow", "original", "--borrow_full", "--kappa", "alpha-oracle"], "its alphas read the truth")
    for k in orc:
        _refused(b + ["--v44", "--borrow", "v52", "--kappa", k], "v4.3")
    p = Q.plan_screen([1020], ["reset"], dict(n_segments=6), None, 16, 3, S, kappa="alpha-oracle", v44=True,
                      borrow=["original", "mix:log:0"])                              # v4.5 rules: as before
    assert len(orc) > 3 and [rl["label"] for rl in p["borrow"][0]] == ["original", "mix:log:0"]
    return dict(refused=10 + len(orc))


def test_jobs():
    root = ROOT / "figs" / "recall" / "logs"
    raw = (root / "s02_v52.jobs").read_bytes()
    assert b"\r" not in raw, "CRLF in the jobs file"
    lines = [x for x in raw.decode("utf-8").splitlines() if x.strip() and not x.startswith("#")]
    earlier = {}
    for f in ("s02_v44_batch1.jobs", "s02_v44_batch2_noncyclic.jobs"):
        for x in (root / f).read_text(encoding="utf-8").splitlines():
            if "|" in x and not x.startswith("#"):
                earlier[x.split("|")[0]] = x.split("|")[1]
    want = {f"{k}__covlen4_floor": earlier[f"{k}__covlen4_floor"]
            for k in ("H", "P", "H_nr10", "P_nr10", "H_nr18w", "P_nr18w", "H_stairs80", "P_stairs80")}
    for k in ("H", "P"):
        want[f"{k}__k0_floor"] = want[f"{k}__covlen4_floor"].replace("--kappa cov-len:4", "--kappa 0")
    tail = " --borrow_horizon 6 --borrow_full --borrow v52"
    assert {x.split("|")[0]: x.split("|")[1] for x in lines} == {k: v + tail for k, v in want.items()} and len(lines) == 10
    common = re.search(r'COMMON="([^$"]*)', (root / "s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    n = {}
    for x in lines:
        name, opts = x.split("|")
        js = Path(tempfile.mkdtemp()) / "j.json"
        _main(["--seeds", "1020"] + opts.split() + common + ["--particles", "8", "--n_segments", "4", "--phase", "reset",
                                                             "--json", str(js)])
        d = json.loads(js.read_text(encoding="utf-8"))
        v = d["config"]["v44"]
        assert v["borrow"] == list(BR.RULES_V52) and v["v52"]["full"] and v["borrow_horizon"] == 6
        bs = d["streams"][0]["borrow"]
        assert len(bs) == d["streams"][0]["T"] and all(set(BR.RULES_V52) <= set(b) for b in bs)
        n[name] = len(bs)
        al = {b["alpha_t"] for b in bs}
        assert al == {1.0} if "k0" in name else al <= {1.0, 0.0625}
        if name.startswith("P"):
            assert all(b["c_t"] == 0.5 for b in bs)
    return dict(jobs=len(lines), records=sum(n.values()))


STUB = """#!/bin/bash
# stand-in for the screen: writes the JSON, but job B fails at seed 2 and job C writes nothing at seed 1 (until ./fixed)
while [ $# -gt 0 ]; do
  case "$1" in --seeds) s=$2 ;; --job) j=$2 ;; --json) f=$2 ;; esac
  shift
done
[ -e fixed ] || case "$j$s" in B2) exit 3 ;; C1) exit 0 ;; esac
echo "{}" > "$f"
"""


def test_launcher():
    """The launcher in a copy of its folders with a stand-in for the screen: every job x seed without its JSON is logged as
    MISSING before ALLDONE and makes the exit code 1; the rerun runs those only and exits with 0."""
    if shutil.which("bash") is None:
        return dict(skipped="no bash")
    tmp = Path(tempfile.mkdtemp())
    logs, py, nox = tmp / "figs" / "recall" / "logs", tmp / ".venv" / "Scripts" / "python", tmp / "nox" / "xargs"
    for d in (logs, py.parent, nox.parent):
        d.mkdir(parents=True)
    shutil.copy(ROOT / "figs" / "recall" / "logs" / "s02_v44_run.sh", logs)
    (logs / "s02_v44_t.jobs").write_bytes(b"# a comment\nA__x|--job A\n\nB__x|--job B\nC__x|--job C\n")
    for f, txt in ((py, STUB), (nox, "#!/bin/bash\nexit 1\n")):
        f.write_bytes(txt.encode())
        f.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith("V44_")}
    shim = [str(ROOT / "tools" / "mac" / "bin")] if sys.platform == "darwin" else []

    def go(path, **kw):
        e = dict(env, V44_SEEDS="1 2", V44_P="2", PATH=os.pathsep.join(path + [env["PATH"]]), **kw)
        rc = subprocess.run(["bash", str(logs / "s02_v44_run.sh"), "t"], env=e, capture_output=True, timeout=120).returncode
        log = [x.split()[:3] for x in (tmp / kw.get("V44_LOG", "figs/recall/logs/s02_v44_t.log")).read_text().splitlines()]
        return rc, log
    out = tmp / "figs" / "recall" / "s02" / "v4.4" / "t"
    rc, log = go(shim)
    assert rc == 1 and [x[0] for x in log] == ["START"] + ["DONE"] * 6 + ["MISSING"] * 2 + ["ALLDONE"], (rc, log)
    assert [x[1:] for x in log[7:9]] == [["B__x", "s2"], ["C__x", "s1"]]
    assert sorted(x.name for x in out.glob("*.json")) == ["A__x__s1.json", "A__x__s2.json", "B__x__s1.json", "C__x__s2.json"]
    (tmp / "fixed").touch()
    rc, log = go(shim)
    assert rc == 0 and [x[0] for x in log[10:]] == ["START", "DONE", "DONE", "ALLDONE"], (rc, log[10:])
    assert {tuple(x[1:]) for x in log[11:13]} == {("B__x", "s2"), ("C__x", "s1")} and len(list(out.glob("*.json"))) == 6
    rc, log = go([str(nox.parent)], V44_OUT="out2", V44_LOG="log2")                   # an xargs that runs nothing
    assert rc == 1 and [x[0] for x in log] == ["START"] + ["MISSING"] * 6 + ["ALLDONE"], (rc, log)
    return dict(runs=3)


TESTS = (test_interface, test_old_unchanged, test_same_numbers, test_by_hand, test_unshared_mix, test_truth_blind,
         test_mix_wflat, test_no_hist, test_gated, test_table, test_refusals, test_jobs, test_launcher)

if __name__ == "__main__":
    names = [a if a.startswith("test_") else "test_" + a for a in sys.argv[1:]]
    unknown = set(names) - {f.__name__ for f in TESTS}
    if unknown:
        sys.exit(f"unknown tests {sorted(unknown)}: {', '.join(f.__name__ for f in TESTS)}")
    for f in TESTS:
        if names and f.__name__ not in names:
            continue
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "", flush=True)
