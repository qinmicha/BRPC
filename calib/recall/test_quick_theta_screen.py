"""Checks of the fast theta screen (calib/recall/quick_theta_screen.py; workdoc section "v4.1 fast screen").
    python -m calib.recall.test_quick_theta_screen          (about a minute)

1. --cfg values: JSON parsing, the types of the MRConfig fields, a field MRConfig gains later is accepted, an unknown
   field is refused;
2. short real stream (design H with the gate, 16 segments, 32 particles), every source:
   - deterministic (two runs give the same queries);
   - the history of a query is the closed segments only (number of candidates);
   - triggers and counts: a grid source fires exactly when the grid rule matches, the obs sources with the observed-input
     rule, all-always at every query; k = k_t of the rule (random-k, oracle-k, obs-rank, ...), 1 for the single-entrance
     sources, every candidate for all / all-always, k_t of the independent stream for ind-random-k;
   - the excluding random sources never hold an entrance of the current true regime;
   - common random numbers: flat = local, all = all-always where the grid rule matches, top1 = distance where k_t = 1,
     the oracle-theta sets have the smallest d_theta (oracle-1 <= top1, oracle-k <= distance);
   - the informed flat range lies in [0, 3];
3. truth isolation: perturbing the current stream's true theta and regime labels changes only the oracle sources'
   estimates; leaving out the independent-stream and random sources changes no other source's estimate;
4. obs sources: by default computed exactly when some batch misses a quarter of [0, 1] (design S: batch 6 never, left
   out; batch 5 sometimes, computed); with full coverage they equal distance at every query, with partial coverage
   they differ somewhere;
5. empty selections (every candidate of the current true regime: the excluding sources select nothing): U[0, 3] alone,
   equal to the local estimate, also with w_flat = 0;
6. repeated seeds or phases are refused;
7. --grid: values split at top-level commas only (JSON lists), an invalid gate value refused before any run,
   phase_mode = phase, the series table has the columns of every run (blank where a run has none: design H,S and
   recur 0,0.5), the JSON is written before any table;
8. summaries on synthetic queries (match, MAE, gate split, paired differences with the local estimate where a source does
   not fire), the t interval over seeds (also by n, and printed with --by_n), the command line (JSON before the tables,
   determinism, unknown --cfg field).
"""
from __future__ import annotations

import contextlib
import copy
import dataclasses
import io
import json
import math
import re
import tempfile
import time
from pathlib import Path

import numpy as np

from . import quick_theta_screen as Q
from .multiregime import MRConfig, make_stream

S = Q.load_settings()
CFG = dict(K=5, n_segments=16)
M = 32
_STREAMS = {}


def _stream(seed=3, **kw):
    """A stream of the test configuration (cached: the streams are read only)."""
    key = (seed, tuple(sorted(kw.items())))
    if key not in _STREAMS:
        _STREAMS[key] = make_stream(seed, Q.make_cfg(dict(CFG, phase_mode="reset", **kw)))
    return _STREAMS[key]


def _run(cfg_kw=None, priors=None, gate=True, stream=None, seed=3, S_=None):
    cfg = Q.make_cfg(dict(CFG, phase_mode="reset", **(cfg_kw or {})))
    pr = list(priors) if priors else list(Q.PRIORS)
    st = stream if stream is not None else _stream(seed, **(cfg_kw or {}))
    return Q.screen_stream(seed, cfg, gate, M, 3, S_ or S, pr, stream=st), pr


def _main(args) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert Q.main(args) == 0
    return buf.getvalue()


def _refused(args, word=None) -> str:
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            Q.main(args)
    except SystemExit as e:
        assert word is None or word in str(e), (args, str(e))
        return buf.getvalue()
    raise AssertionError(f"{args} accepted")


def _load(path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d.pop("argv")                              # differs by the output file name
    for r in d.get("grid", {}).get("runs", [d]):
        for s in r["streams"]:
            s.pop("seconds")
    return d


def test_cfg():
    assert Q.parse_value("0.5") == 0.5 and Q.parse_value("[6, 10]") == [6, 10] and Q.parse_value("H") == "H"
    assert Q.parse_value("true") is True and Q.parse_value("null") is None
    c = Q.make_cfg(dict(K=4, lam=1, batch_sizes_H=[6, 10], recur=0.5, design="S", n_segments=12.0))
    assert c.K == 4 and isinstance(c.lam, float) and c.batch_sizes_H == (6, 10) and c.recur == 0.5 and c.design == "S"
    assert isinstance(c.n_segments, int)
    try:
        Q.make_cfg(dict(no_such_field=1))
    except SystemExit as e:
        assert "no_such_field" in str(e)
    else:
        raise AssertionError("unknown field accepted")

    @dataclasses.dataclass
    class Later(MRConfig):                     # a generator option added to MRConfig later
        coverage: float = 1.0
    old = Q.MRConfig
    Q.MRConfig = Later
    try:
        assert Q.make_cfg(dict(coverage=0.5)).coverage == 0.5
    finally:
        Q.MRConfig = old


def test_queries():
    r, pr = _run()
    r2, _ = _run()
    assert json.dumps(Q._clean(r["steps"])) == json.dumps(Q._clean(r2["steps"])), "not deterministic"
    st = _stream()
    m = S["m"]
    seg_of = {s["tau"]: i for i, s in enumerate(st.segments)}
    ind = Q.independent_history(3, st.cfg, True, M, S)
    n_first = n_rev = 0
    for q in r["steps"]:
        i = seg_of[q["tau"]]
        assert q["n_cand"] == sum(max(0, s["len"] - m + 1) for s in st.segments[:i]), "history: closed segments only"
        assert q["visit"] == ("rev" if st.segments[i]["revisit"] else "first")
        n_rev += q["visit"] == "rev"
        n_first += q["visit"] == "first"
        kg, ko = q["k_grid"], q["k_obs"]
        for p in pr:
            d = q[p]
            trig = Q.PRIORS[p][0]
            assert d["fired"] == {"grid": kg > 0, "obs": ko > 0, "always": True}[trig], (p, q["t"])
            if not d["fired"]:
                continue
            want = {"distance": kg, "random-k": kg, "oracle-k": kg, "obs-rank": kg, "top1": 1, "random-1": 1, "oracle-1": 1,
                    "random-1-of-k": 1,
                    "all": q["n_cand"], "all-always": q["n_cand"], "obs": ko, "grid-rank": ko,
                    "ind-all": len(ind.ents), "ind-random-k": min(kg, len(ind.ents))}.get(p)
            if want is not None:
                assert d["k"] == want, (p, d["k"], want)
            if p in ("random-k-x", "random-1-x"):
                assert d["k"] <= (kg if p == "random-k-x" else 1) and d["has"] == 0 and d["wtrue"] == 0, (p, d)
            assert 0.0 <= d["est"] <= 3.0
        if kg:
            assert q["flat"]["est"] == q["est_local"]
            assert q["all-always"]["est"] == q["all"]["est"]
            assert q["oracle-1"]["dth"] <= q["top1"]["dth"] + 1e-12 and q["oracle-k"]["dth"] <= q["distance"]["dth"] + 1e-12
            if kg == 1:
                assert q["top1"]["est"] == q["distance"]["est"]
        assert 0.0 <= q["flat_lo"] <= q["flat_hi"] <= 3.0
    assert n_rev and n_first and any(q["skipped"] for q in r["steps"]) and any(q["k_grid"] == 1 for q in r["steps"]) \
        and any(q["k_obs"] != q["k_grid"] for q in r["steps"])
    return dict(queries=len(r["steps"]), rev=n_rev, first=n_first)


def test_isolation():
    st = _stream()
    r, pr = _run(stream=st)
    sp = copy.deepcopy(st)
    K = max(b["reg"] for b in sp.batches) + 1
    for i, b in enumerate(sp.batches):         # another truth: shifted theta*, relabelled regimes (data unchanged)
        b["th"] = float(b["th"]) + 0.2 * math.sin(0.7 * i)
        b["reg"] = (int(b["reg"]) + 1 + i % 2) % K
    rp, _ = _run(stream=sp)
    orc = {p for p in pr if Q.PRIORS[p][1]}
    changed = set()
    for a, b in zip(r["steps"], rp["steps"]):
        assert a["est_local"] == b["est_local"]
        for p in pr:
            if a[p]["est"] != b[p]["est"] and not (math.isnan(a[p]["est"]) and math.isnan(b[p]["est"])):
                assert p in orc, f"{p} reads the truth"
                changed.add(p)
    assert changed, "the oracle sources did not change"
    keep = ["distance", "top1", "all", "oracle-k", "obs"]
    rk, _ = _run(stream=st, priors=keep)
    for a, b in zip(r["steps"], rk["steps"]):
        for p in keep:
            assert a[p]["est"] == b[p]["est"] or (math.isnan(a[p]["est"]) and math.isnan(b[p]["est"])), p
    return dict(oracle_changed=sorted(changed))


def test_coverage():
    p6 = Q.plan_screen([3], ["reset"], dict(CFG, design="S", batch_size=6), "auto", M, 3, S)
    p5 = Q.plan_screen([3], ["reset"], dict(CFG, design="S", batch_size=5), "auto", M, 3, S)
    assert p6["n_partial"] == 0 and not any(p in p6["priors"] for p in Q.OBS_PRIORS) and p6["gate"] is False
    assert 0 < p5["n_partial"] < p5["n_batches"] and all(p in p5["priors"] for p in Q.OBS_PRIORS)
    pl = Q.plan_screen([3], ["reset"], dict(CFG, design="S", batch_size=6), "auto", M, 3, S, priors=["obs"])
    assert "obs" in pl["priors"]                               # listed: computed whatever the coverage
    listed = ["distance"] + list(Q.OBS_PRIORS)
    r6, _ = _run(cfg_kw=dict(design="S", batch_size=6), priors=listed, gate=False, stream=p6["streams"][0][2])
    r5, _ = _run(cfg_kw=dict(design="S", batch_size=5), priors=listed, gate=False, stream=p5["streams"][0][2])
    n = 0
    for q in r6["steps"]:                      # full coverage: the observed-input distance is the grid distance
        for p in Q.OBS_PRIORS:
            assert q[p]["fired"] == q["distance"]["fired"], (p, q["t"])
            if q[p]["fired"]:
                assert q[p]["k"] == q["distance"]["k"] and q[p]["est"] == q["distance"]["est"], (p, q["t"])
                n += 1
    assert n
    assert any(q["k_obs"] != q["k_grid"] or (q["obs"]["fired"] and q["obs"]["est"] != q["distance"]["est"])
               for q in r5["steps"]), "partial coverage: the obs sources never differ from distance"
    return dict(checked=n, partial_batches_b5=p5["n_partial"])


def test_empty_selection():
    sp = copy.deepcopy(_stream())
    for b in sp.batches:                       # every candidate of the current true regime: nothing left to exclude to
        b["reg"] = 0
    n = 0
    for wflat in (0.0, S["wflat"]):
        r, _ = _run(priors=["distance", "random-k-x", "random-1-x", "all", "flat"], stream=sp, S_=dict(S, wflat=wflat))
        for q in r["steps"]:
            for p in ("random-k-x", "random-1-x"):
                if q[p]["fired"]:
                    assert q[p]["k"] == 0 and q[p]["est"] == q["est_local"] and math.isnan(q[p]["dth"]), (p, q[p])
                    n += 1
            assert not q["distance"]["fired"] or 0.0 <= q["distance"]["est"] <= 3.0
    assert n
    return dict(checked=n)


def test_seeds():
    base = ["--K", "5", "--n_segments", "12", "--particles", "16"]
    for args in (["--seeds", "3", "3"], ["--seeds", "3", "4", "3"], ["--seeds", "3", "--phase", "reset", "reset"]):
        _refused(base + args, "repeated")
    try:
        Q.plan_screen([3, 3], ["reset"], dict(CFG), "auto", M, 3, S)
    except SystemExit:
        pass
    else:
        raise AssertionError("repeated seeds accepted")


def _cell(block: str, value: str, col: str) -> str:
    """The text of column col in the row of value of a printed series table."""
    lines = block.splitlines()
    head = next(x for x in lines if "MAE dist" in x)
    m = re.search(r"(?<= )" + re.escape(col) + r"(?= |$)", head)
    assert m, f"no column {col!r} in {head!r}"
    nxt = re.search(r"\S", head[m.end():])
    end = m.end() + nxt.start() if nxt else None
    row = next(x for x in lines if x.split() and x.split()[0] == value)
    return row[m.start():end].strip()


def test_grid():
    assert Q.split_top("[6,10],[20,40]") == ["[6,10]", "[20,40]"] and Q.split_top('"a,b",c') == ['"a,b"', "c"]
    assert Q.split_top("0, 0.25,1") == ["0", "0.25", "1"]
    for bad in ("[6,10", "1,,2", "a]", '"x'):
        try:
            Q.split_top(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad!r} accepted")
    assert Q.parse_grid("batch_sizes_H=[6,10],[20,40]") == ("batch_sizes_H", [[6, 10], [20, 40]])
    assert Q.parse_grid("phase_mode=reset,random") == ("phase", ["reset", "random"])
    tmp = Path(tempfile.mkdtemp())
    base = ["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "12"]
    out = _refused(base + ["--grid", "gate=on,typo"], "typo")            # refused before the first run
    assert "=== gate" not in out and "seed=3" not in out
    _refused(base + ["--cfg", "phase_mode=random"])
    # design H,S: the obs columns come from the H run (blank for S, where they are left out); JSON before any table
    seen, o_screen, o_grid = [], Q.print_screen, Q.print_grid
    js = tmp / "d.json"

    def chk_screen(*a, **k):
        seen.append(js.exists())
        return o_screen(*a, **k)

    def chk_grid(*a, **k):
        seen.append(js.exists())
        return o_grid(*a, **k)
    Q.print_screen, Q.print_grid = chk_screen, chk_grid
    try:
        out = _main(base + ["--grid", "design=H,S", "--json", str(js)])
    finally:
        Q.print_screen, Q.print_grid = o_screen, o_grid
    assert len(seen) == 3 and all(seen), seen
    d = _load(js)["grid"]
    assert [("obs" in r["config"]["priors"]) for r in d["runs"]] == [True, False]
    rev = out.split("grid design: revisits")[1].split("grid design: first visits")[0]
    assert _cell(rev, "H", "obs") != "" and _cell(rev, "S", "obs") == "" and _cell(rev, "S", "top1") != ""
    # recur 0,0.5: the first run has no revisit; the revisit table keeps the columns of the second
    out = _main(base + ["--priors", "random-k", "--grid", "recur=0,0.5"])
    rev = out.split("grid recur: revisits")[1].split("grid recur: first visits")[0]
    assert _cell(rev, "0", "random-k") == "" and _cell(rev, "0.5", "random-k") != "" and _cell(rev, "0.5", "flat") != ""
    # phase_mode = phase
    _main(base + ["--priors", "random-k", "--grid", "phase_mode=random", "--json", str(tmp / "p1.json")])
    _main(base + ["--priors", "random-k", "--grid", "phase=random", "--json", str(tmp / "p2.json")])
    p1, p2 = _load(tmp / "p1.json"), _load(tmp / "p2.json")
    assert p1 == p2 and p1["grid"]["key"] == "phase" and p1["grid"]["runs"][0]["config"]["phases"] == ["random"]
    # a JSON list per value
    _main(base + ["--priors", "random-k", "--grid", "batch_sizes_H=[6,10],[20,40]", "--json", str(tmp / "b.json")])
    g = _load(tmp / "b.json")["grid"]
    assert g["values"] == [[6, 10], [20, 40]] and [r["config"]["cfg"]["batch_sizes_H"] for r in g["runs"]] == g["values"]
    assert g["runs"][0]["aggregate"] != g["runs"][1]["aggregate"]


def _step(visit, n, skipped, loc, errs):
    s = dict(visit=visit, n=n, skipped=skipped, err_local=loc, k_grid=int(errs["distance"] is not None), theta_star=1.0,
             flat_lo=0.5, flat_hi=1.5)
    for p, e in errs.items():
        s[p] = dict(fired=e is not None, err=float("nan") if e is None else e, k=2 if e is not None else float("nan"),
                    dth=0.1, wtrue=0.5, has=1.0)
    return s


def test_summary():
    steps = [_step("rev", 1, True, 0.5, dict(distance=0.1, all=0.3, top1=None)),
             _step("rev", 2, False, 0.4, dict(distance=None, all=None, top1=0.2)),
             _step("rev", 3, False, 0.2, dict(distance=0.05, all=0.15, top1=0.1)),
             _step("first", 1, False, 0.3, dict(distance=0.2, all=0.25, top1=0.3))]
    s = Q.summarize_steps(steps, ["distance", "all", "top1"], "rev", 3)
    d, t = s["priors"]["distance"], s["priors"]["top1"]
    assert s["n_steps"] == 3 and s["n_noupd"] == 1 and abs(s["match_grid"] - 2 / 3) < 1e-12
    assert abs(d["mae"] - 0.075) < 1e-12 and abs(d["mae_noupd"] - 0.1) < 1e-12 and abs(d["mae_upd"] - 0.05) < 1e-12
    # top1 fires at queries 2 and 3; at query 1 it keeps the local 0.5; distance keeps the local 0.4 at query 2
    assert abs(t["mae"] - 0.15) < 1e-12 and abs(t["match"] - 2 / 3) < 1e-12
    assert abs(t["dist_minus"] - ((0.1 - 0.5) + (0.4 - 0.2) + (0.05 - 0.1)) / 3) < 1e-12
    assert abs(t["all_minus"] - ((0.3 - 0.5) + (0.4 - 0.2) + (0.15 - 0.1)) / 3) < 1e-12
    assert abs(t["dist_minus_noupd"] - (0.1 - 0.5)) < 1e-12 and abs(t["mae_n"][2] - 0.2) < 1e-12
    assert Q.summarize_steps(steps, ["distance", "all", "top1"], "first", 3)["n_steps"] == 1
    x = [0.1, -0.2, 0.05, 0.3]
    lo, hi = Q.tint(x)
    from scipy.stats import t as tdist
    h = tdist.ppf(0.975, 3) * np.std(x, ddof=1) / 2.0
    assert abs(lo - (np.mean(x) - h)) < 1e-12 and abs(hi - (np.mean(x) + h)) < 1e-12
    assert all(math.isnan(v) for v in Q.tint([0.1, 0.2]))
    c = Q.combine([s, s, s])
    assert c["n_seeds"] == 3 and abs(c["priors"]["top1"]["dist_minus"] - t["dist_minus"]) < 1e-12
    ci = c["priors"]["top1"]["dist_minus_ci"]               # three equal seeds: the interval is the point
    assert abs(ci[0] - t["dist_minus"]) < 1e-12 and abs(ci[1] - t["dist_minus"]) < 1e-12
    # by n: the t interval of the seeds' differences at each n, printed with --by_n
    per = [copy.deepcopy(s) for _ in range(3)]
    for v, x_ in zip([0.1, -0.2, 0.05], per):
        x_["priors"]["top1"]["dist_minus_n"][1] = v
    c3 = Q.combine(per)
    lo, hi = Q.tint([0.1, -0.2, 0.05])
    assert np.allclose(c3["priors"]["top1"]["dist_minus_n_ci"][1], [lo, hi])
    assert abs(c3["priors"]["top1"]["dist_minus_n"][1] - (-0.05 / 3)) < 1e-12
    assert all(math.isnan(v) for v in Q.combine(per[:2])["priors"]["top1"]["dist_minus_n_ci"][1])
    buf = io.StringIO()
    Q.print_table("by n", c3, by_n=True, file=buf)
    row = [x for x in buf.getvalue().splitlines() if x.strip().startswith("top1")][-1]
    assert f"[{lo:+.4f}, {hi:+.4f}]" in row, row


def test_cli():
    tmp = Path(tempfile.mkdtemp())
    base = ["--seeds", "3", "--phase", "reset", "--particles", "16", "--K", "5", "--n_segments", "12", "--priors", "random-k", "top1"]
    outs = []
    o_screen = Q.print_screen
    for k in range(2):
        js, seen = tmp / f"a{k}.json", []

        def chk_screen(*a, **kw):
            seen.append(js.exists())
            return o_screen(*a, **kw)
        Q.print_screen = chk_screen
        try:
            _main(base + ["--json", str(js)])
        finally:
            Q.print_screen = o_screen
        assert seen == [True], "the JSON is written before the tables"
        d = json.loads(js.read_text(encoding="utf-8"))
        assert d["argv"][-1].endswith(f"a{k}.json")
        outs.append(_load(js))
    assert outs[0] == outs[1], "not deterministic"
    assert outs[0]["config"]["priors"] == ["distance", "top1", "random-k", "all", "flat"]
    out = _main(base + ["--grid", "lam=0.5,1", "--json", str(tmp / "g.json")])
    g = _load(tmp / "g.json")["grid"]
    assert g["key"] == "lam" and g["values"] == [0.5, 1] and len(g["runs"]) == 2
    assert "grid lam: revisits" in out
    _refused(base + ["--cfg", "no_such_field=1"], "no_such_field")


if __name__ == "__main__":
    for f in (test_cfg, test_queries, test_isolation, test_coverage, test_empty_selection, test_seeds, test_grid,
              test_summary, test_cli):
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "")
