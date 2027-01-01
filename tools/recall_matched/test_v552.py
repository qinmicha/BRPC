"""python -m tools.recall_matched.test_v552 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.52: the scenes, that the arms are the early studies' and POP the finished filter, entrances inside old
segments, the scores, the criteria's words, the runner; with --folder the report's ratios from the raw records."""
from __future__ import annotations

import argparse
import itertools
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from calib.recall import driver
from calib.recall import multiregime as MR
from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own

from . import arms as A
from . import entrance as E
from . import filters as F
from . import readings as X
from . import run_v552 as V
from . import scores as C
from . import streams as S

SEED = 57940
stream = lambda cell, n=0: S.make(S.Unit(cell, SEED), False, n)


def t_streams() -> None:
    t = np.linspace(0.0, 3.0, 3001)
    for c in S.CELLS:
        scene, rows = S.CELLS[c]
        if rows != 4:
            continue
        st, big = stream(c), stream(f"{scene}20")
        mr, v, seg = st.info["mr"], st.info["mr"].info["visits"], st.info["segments"]
        x = (np.arange(4000) + 0.5) / 4000
        b = mr.batches[len(st.X) // 2]
        away = [((MR.eta(x, b["phi"]) - np.sin(5.0 * q * x) - 5.0 * x) ** 2).mean() for q in t]
        ok(f"{c}: theta is the projection of the truth, found again on a fine grid", abs(t[int(np.argmin(away))] - b["th"]) < 2e-3)
        ok("... noise sd 0.2 about the truth; one input in every quarter; the same plan with 20 rows", abs(np.std(np.concatenate([q["y"] - q["f"] for q in mr.batches])) - 0.2) < 0.02 and all(sorted((q["x"] * 4).astype(int)) == [0, 1, 2, 3] for q in mr.batches)
           and big.info["segments"] == seg and np.array_equal(big.theta, st.theta) and big.X.shape[1] == 20)
        ok(f"... {S.SEGMENTS} segments, no label twice in a row, returns of {S.SHORT} to {S.LONG} batches", len(seg) == S.SEGMENTS and all(a[2] != q[2] for a, q in zip(seg, seg[1:])) and all(S.SHORT <= n <= S.LONG for _, n, _ in seg[1:] if n != 30) and sum(n for _, n, _ in seg) == len(st.X))
        theta = lambda k: st.theta[seg[k][0]:seg[k][0] + seg[k][1], 0]
        first = {q[1]: k for k, q in reversed([*enumerate(v)]) if q[4] == "first"}
        back = [k for k, q in enumerate(v) if q[4] == "return"]
        size = np.array([np.ptp(theta(k)) for k in range(len(v))])
        if scene in ("exact", "near", "new", "alike"):
            ok("... theta is constant in every segment", (size == 0.0).all())
        if scene in ("exact", "start", "middle", "mild"):
            ok("... a return repeats the old path's theta from its phase on, exactly", all(np.array_equal(theta(k), theta(first[v[k][1]])[v[k][2]:v[k][2] + v[k][3]][:len(theta(k))]) for k in back))
        if scene == "near":
            d = [abs(mr.regimes[v[k][0]].b0 - mr.regimes[v[k][1]].b0) for k in back]
            ok("... a return is a shifted copy, every one its own", min(d) >= S.NEAR[0][0] and max(d) <= S.NEAR[0][1] and len({v[k][0] for k in back}) == len(back))
        if scene in ("start", "middle"):
            whole = [size[k] for k in first.values()]
            ok(f"... theta moves by {min(whole):.2f} to {max(whole):.2f} along a path", min(whole) > 0.25)
        if scene in ("middle", "mild", "start"):
            p = [v[k][2] for k in back]
            ok(f"... returns begin at phases {min(p)} to {max(p)}", max(p) == 0 if scene == "start" else min(p) >= S.EARLIEST and len({*p}) > 8 and all(v[k][2] + v[k][3] <= MR.L_FULL + (k == len(v) - 1) for k in back))
        if scene == "alike":
            two = [(MR._l2(*(MR._mean_curve(mr.regimes[q]) for q in (i, i + 1))), abs(np.diff([MR.theta_star(mr.regimes[q].phi(0)) for q in (i, i + 1)])[0])) for i in range(0, len(mr.regimes), 2)]
            ok("... pairs: responses close, thetas far; the partner comes after its original and not next to it", all(d <= S.CLOSE + 1e-3 and e >= S.FAR for d, e in two) and all(v[k][1] - 1 in [q[1] for q in v[:k - 1]] for k in range(len(v)) if v[k][4] == "alike"))
    ok("the study's seeds are refused in development, and while the checks run", refused(lambda: S.make(S.Unit("exact4", S.SEEDS[0]))) and refused(lambda: S.make(S.Unit("exact4", S.SEEDS[0]), True)))
    u = S.units(True)
    ok(f"{len(u)} jobs: every cell on the first {S.FULL} seeds, the verdict's eight on all", len(u) == len({*u}) == 14 * S.FULL + 8 * (S.STREAMS - S.FULL) and sum(S.full(v) for v in u) == 14 * S.FULL)


def t_family() -> None:
    """The heads are the early studies', the pass is theirs, and entrances inside old segments are kept."""
    from calib.run_recall_multiregime import PS_LOCAL, _sr_name, heads_v4, heads_v41a, heads_v4o
    for d in ("given", "BOCPD"):
        src = E.SOURCES[d]
        h = {k.name: vars(k) for k in (*heads_v4o("p4oS6", _sr_name(src), E.tuned(), PS_LOCAL[src]), *heads_v41a("p41aS6", _sr_name(src), E.tuned(), PS_LOCAL[src]))}
        same = all({k: v for k, v in vars(E.chosen(d, a, f, E.Setting())).items() if k != "name"} == {k: v for k, v in h[_sr_name(src) + E.HEADS[a] + E.FORMS[f]].items() if k != "name"} for a in E.HEADS for f in E.FORMS)
        ok(f"{d}: with the early setting every head is the early studies', option by option", same)
    now = A.SETTING
    diff = {k for a in A.FAMILY for w in [(a if a != A.SIDE else A.MAIN, A.FORM)] for k, v in vars(E.chosen("given", *w, now)).items() if v != vars(E.chosen("given", *w, E.Setting()))[k]}
    ok(f"the chosen setting, {now.name}, changes only eps, beta and m ({sorted(diff)})", diff <= {"name", "eps", "beta", "m"})
    st = stream("middle20", 160)
    n, mr = len(st.X), st.info["mr"]
    r = E.run(mr, n, "given", [(A.MAIN, "hard", now), ("Flat", "hard", now)], SEED)
    rows, retr, _, meta = driver.run_pass(mr, driver.PassConfig(local_method=PS_LOCAL["oracle"], sigma_eps=0.2, tau_source="oracle", max_batches=n + 1), [driver.HeadSpec("off", disabled=True), E.chosen("given", A.MAIN, "hard", now), E.chosen("given", "Flat", "hard", now)], seed=SEED)
    mine, k = r["runs"][E.chosen("given", A.MAIN, "hard", now).name]["theta"], E.chosen("given", A.MAIN, "hard", now).name
    plain = [q["theta_filt"] for q in rows if q["method"] == k]
    ok(f"the pass gives what the driver alone gives (largest difference of theta {max(abs(a - b) for a, b in zip(mine, plain)):.1e})", np.allclose(mine, plain, atol=1e-6))
    ok("the order of the pass is that of the choice: Entrance hard, then mixed", A.wanted()[:2] == [(A.MAIN, "hard"), (A.MAIN, "mixed")] and len(A.wanted()) == 2 * len(E.HEADS))
    short = E.run(mr, r["restarts"][0], "given", [("Flat", "hard", now)], SEED)
    ok("a restart on the batch that nobody scores is not counted", short["restarts"] == [])
    ok("given: the restarts are the true changes", r["restarts"] == [a for a, *_ in st.info["segments"]][1:])
    m = E.matches(mr, n, r["restarts"], now)
    his = {(q["tau"], q["n"]): q for q in retr if q["head"] == k and q.get("n_ent")}
    ok(f"the {len(m)} searches asked again are the driver's: candidates, kept, weight on the right regime", len(m) == len(his) > 10 and all((his[a["tau"], a["n"]]["n_ent"], his[a["tau"], a["n"]]["n_sel"]) == (a["looked"], len(a["kept"])) for a in m)
       and all(abs(his[a["tau"], a["n"]]["sel_corr_w"] - (1.0 - a["of"]["wrong"])) < 1e-4 for a in C.related(m, mr, st.info["kinds"]) if a["of"]))
    inside = [mr.batches[a]["n_in_seg"] for v in m for a in v["kept"]]
    ok(f"entrances inside an old segment are kept: {np.mean(np.array(inside) > 1):.2f} of {len(inside)}", any(v > 1 for v in inside))
    tr = driver.Tracker(mr)
    tr.completed.append((0, 29))
    tr.tau = 30
    ok("candidates are every batch whose whole window lies in the finished segment", [*map(int, tr.entrances(now.m, 30, 0, now.m))] == [*range(0, 30 - now.m + 1)])


def t_pop() -> None:
    st = stream("exact4", 120)
    a, b = F.run(st, F.POP), F.F47.run(replace(st, family="A"), "A", "POP", 0)
    ok("POP is v5.47's run, to the last bit", a["theta"] == [v for v, in b["theta"]] and a["se"] == b["se"])
    true = [v for v, *_ in st.info["segments"]][1:]
    for arm in (F.POP, F.FORGETS):
        r = F.run(st, arm, true)
        ok(f"{arm}, given: a change at the true ones with probability 1 and nowhere else", all(abs(v - (t in true or not t)) < 1e-9 for t, v in enumerate(r["change"])))
    ok("... without a memory every segment has a label of its own", abs(r["labels"][-1] - len(true) - 1) < 1e-9)
    at = F.told(F.pop.Flagged, [5])(120)
    ok("... the chance of a change is the only thing replaced", at.chance("shared", 5)[0] == 1.0 and at.chance("shared", 6)[0] == 0.0 and {k for k in vars(type(at)) if not k.startswith("__")} == {"chance"})
    from tools.recall_rivals.models import Renewal
    z = F.SIZE["A"]["ordinary"]
    ahead = F.F47.Forecaster(st, [st.seed, 0, 0])
    old = own(F.F47.POP, watch=ahead.pop, Flagged=Renewal)(F.Q.world(st, "A", F.Settings()._replace(start=z.start), 0, exact=False), F.F47.GOES, F.F47.STICKS, z, F.NOISE ** 2, fit=F.pop.nobody)
    r = F.run(st, F.FORGETS)
    ok(f"without a memory and with room: the finished arm's estimates and forecasts to rounding while it is under 48 labels (here {r['labels'][-1]:.0f})", np.allclose(r["theta"], old.mean[:, 0], atol=1e-9) and np.allclose(r["se"], [v["se"] for v in ahead.rows], atol=1e-9))
    st = stream("exact4", 70)
    r = F.run(st, F.FORGETS, [*range(1, 70)])
    ok("... and it goes on beyond 48: a change at every batch gives 70 labels, whole forecasts", abs(r["labels"][-1] - 70.0) < 1e-9 and len(r["se"]) == 69)


def t_scores() -> None:
    seg, kinds = [(0, 4, 0), (4, 3, 1), (7, 5, 0), (12, 3, 2)], ["first", "first", "return", "alike"]
    at = C.places(seg, kinds)
    where = {k: [*map(int, np.flatnonzero(v))] for k, v in at.items()}
    ok("the places", where == dict(ALL=[*range(15)], EARLY=[7, 8], LATE=[9, 10, 11], FIRST=[4, 5], VISIT=[*range(7)], ALIKE=[12, 13]))
    e = np.arange(15.0) * np.where(np.arange(15) % 2, 1, -1)
    r = C.errors(dict(theta=(2.0 + e).tolist(), se=(np.arange(1, 15.0) ** 2).tolist()), np.full(15, 2.0), at)
    ok("MAE, RMSE and the forecast's RMSE by hand", r["mae"]["EARLY"] == 7.5 and abs(r["rmse"]["EARLY"] - math.sqrt((49 + 64) / 2)) < 1e-12 and abs(r["forecast"]["ALL"] - math.sqrt(np.mean(np.arange(1, 15.0) ** 2))) < 1e-12 and abs(r["forecast"]["VISIT"] - math.sqrt(np.mean(np.arange(1, 7.0) ** 2))) < 1e-12)
    from types import SimpleNamespace
    b = [dict(seg=0, reg=0, phase=i, n_in_seg=i + 1, th=float(i)) for i in range(10)] + [dict(seg=1, reg=1, phase=i, n_in_seg=i + 1, th=9.0) for i in range(5)] + [dict(seg=2, reg=0, phase=4 + i, n_in_seg=i + 1, th=4.0 + i) for i in range(5)]
    f = np.array([[v["th"]] * 4 for v in b])
    one = lambda tau, n, kept, w: dict(tau=tau, n=n, looked=9, near=4, kept=kept, weights=w, distances=w)
    r = C.related([one(15, 2, [3], [1.0]), one(15, 3, [3, 6, 10], [0.5, 0.25, 0.25]), one(10, 2, [], [])], SimpleNamespace(batches=b, f_grid=f, regimes=[MR.Regime(1.0, 5.0, 7.0)]), ["first", "first", "return"])
    ok("a search beside the truth by hand", r[1]["t"] == 17 and r[1]["since"] == 2 and r[1]["same"] == r[1]["same_end"] == [1, 1, 0] and r[1]["place"][:2] == [-1, 2] and r[1]["theta"] == [-1.0, 2.0, 3.0] and r[1]["inside"] == [1, 1, 0] and r[1]["true"][:2] == [1.0, 2.0]
       and r[1]["of"]["wrong"] == 0.25 and r[1]["of"]["theta"] == 1.75 and r[1]["of"]["loan"] == 0.75 and abs(r[1]["of"]["place"] - 1.0 / 0.75) < 1e-12 and r[2]["of"] is None)
    cross = dict(batches=b, f_grid=f)
    c = C.related([one(15, 3, [8], [1.0])], SimpleNamespace(**cross, regimes=[MR.Regime(1.0, 5.0, 5.0)]), ["first", "first", "return"])[0]
    ok("an entrance whose window crosses a true change is judged by its first batch; no place where theta stays", c["same"] == [1] and c["same_end"] == [0] and c["of"]["wrong"] == 0.0 and c["place"] == [] and c["of"]["place"] is None)
    q = C.matched(r)
    v = C.early(r, [(0, 10, 0), (10, 5, 1), (15, 5, 0)], ["first", "first", "return"])
    ok("the searches of the early revisit by hand: batch two has one, batch one none", v["1"]["batches"] == v["2"]["batches"] == 1 and v["1"]["searches"] == 0 and v["2"]["searches"] == v["2"]["matched"] == 1 and v["2"]["theta"] == [1, 1.0])
    ok("the summary takes the last search of a segment", q["return"]["searches"] == q["return"]["matched"] == 1 and q["return"]["wrong"] == [1, 0.25] and q["return"]["inside"] == [1, 0.75] and q["first"]["searches"] == 1 and q["first"]["matched"] == 0)


def t_words() -> None:
    g = lambda r, lo, hi: dict(ratio=r, low=lo, high=hi, n=9)
    ok("dynamic", [X.dynamic(v) for v in (g(0.95, 0.9, 0.99), g(0.94, 0.8, 1.0), g(0.96, 0.94, 0.98), g(0.98, 0.96, 1.01), g(1.2, 1.1, 1.3), X.NAN)] == [X.HOLDS, X.OPEN, X.OPEN, X.FAILS, X.FAILS, X.NONE])
    ok("static", [X.static(v) for v in (g(1.0, 0.95, 1.05), g(1.0, 0.9, 1.06), g(1.2, 1.06, 1.3), X.NAN)] == [X.HOLDS, X.OPEN, X.FAILS, X.NONE])
    D, T = dict(h=g(0.8, 0.7, 0.9), f=g(1.1, 1.0, 1.2), o=g(0.9, 0.7, 1.1)), dict(h=g(0.9, 0.8, 1.0), f=g(1.2, 1.1, 1.3), o=g(1.0, 0.9, 1.1))
    got = {a + b: X.verdict(D[a], T[b])[0] for a, b in itertools.product("hfo", repeat=2)}
    ok("five outcomes, one for every pair of words", got["hh"].startswith("entrance recall is") and got["fh"].startswith("no evidence") and got["hf"].startswith("keep") and got["ff"].startswith("reconsider") and {got[k] for k in ("oh", "ho", "oo", "of", "fo")} == {"still undecided"} and X.verdict(X.NAN, T["h"])[0] == "no reading")
    c = X.conflicts(dict(dynamic=("dynamic", D["f"]), static=("static", T["h"]), a=("dynamic", D["h"]), b=("static", T["h"])))
    ok("parts that differ from their class are named", "a 0.800" in c and "b 0.9" not in c)
    crit = (V.ROOT / V.CRITERIA).read_text()
    ok("the limits are the criteria's", f"R <= {X.GAIN}" in crit and f"R <= {X.LOSS}" in crit and f"estimate <= {X.GAIN} and upper end < 1" in crit)
    ok("the classes", X.GROUPS == dict(dynamic=("start4", "start20", "middle4", "middle20"), static=("exact4", "exact20", "near4", "near20")))
    v = dict(a={"1": 0.1, "2": 0.3}, b={"1": 0.3, "2": 0.1})
    ok("a class is the mean of its cells within a stream; a cell with other streams gives no reading", abs(X.pooled(v, "ab")["ratio"] - math.exp(0.2)) < 1e-12 and X.pooled(v, "ab")["sd"] < 1e-12 and math.isnan(X.pooled(dict(v, b={"1": 0.3}), "ab")["ratio"]))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s52/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") == V.V43.__name__ and hasattr(f, "__code__") and k != "imported"))
    b = V.basis({}, True)
    ok("the key covers the arms, the filters, the criteria and the early tuning", {f"tools/recall_{f}.py" for f in ("matched/streams", "matched/entrance", "matched/filters", "matched/arms", "matched/scores", "forecast/filters", "pop/pop", "rivals/models", "direct/run_v543")} <= {*b["code"]} and {*b["records"]} == {*V.RECORDS} and b["study"] == "v5.52")
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v552_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 57225\n")
    ok("the search finds a seed", len(own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()["used"]) == 1)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_dropped() -> None:
    """A made-up launch: one failed job takes its seed out of every cell; four take the verdict."""
    import json
    import tempfile
    from . import report
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        cells, seeds = [c for g in X.GROUPS.values() for c in g], range(57910, 57918)
        m = dict(plan=dict(units=[[c, s] for s in seeds for c in cells], choice=[], batches=0), key="k" * 64, commit="c" * 40, development=True)
        (d / "manifest.json").write_text(json.dumps(m))
        none = dict(batches=0, **C.summed([]))
        for i, (c, s) in enumerate(m["plan"]["units"]):
            (d / f"test_{c}_{s}.txt").write_text("x")
            if (c, s) in (("near4", 57911), ("exact4", 57912), ("exact4", 57913)):
                continue
            want = {k: {a: {q: {p: 1.0 + 0.01 * (s % 7) * (a == A.MAIN) for p in C.PLACES} for q in ("mae", "rmse", "forecast")} for a in A.ARMS if k == A.GIVEN or a != F.FORGETS or S.full(S.Unit(c, s))} for k in (A.DETECTED, A.GIVEN)[:1 + S.full(S.Unit(c, s))]}
            r = dict(name=f"test_{c}_{s}", manifest=m["key"], version=V.VERSION, unit=[c, s], digest=str(i), setting=[A.DETECTOR, A.FORM, *A.SETTING], errors=want, job_seconds=1.0, segments=[[0, 5, 0], [5, 5, 1]], family={k: dict(restarts=[5], matches={}, early={"1": none, "2": none}) for k in want})
            (d / f"test_{c}_{s}.json").write_text(json.dumps(r))
        lost = ["test_near4_57911", "test_exact4_57912", "test_exact4_57913", "test_exact4_57914"]
        ok("a job that is missing and not given up stops the report", refused(lambda: report.make(d, m, {})) and not V.ended(d, lost[0]))
        (d / "dropped.txt").write_text("\n".join(lost[:3]))
        r = report.make(d, m, {})
        ok("three dropped jobs: their seeds are out of both classes and named, the verdict stands on the other five", r["primary"]["static"]["n"] == r["primary"]["dynamic"]["n"] == 5 and all(str(s) not in r["levels"]["detected"]["POP"]["mae ALL"]["start4"] for s in (57911, 57912, 57913)) and "57911 (test_near4_57911)" in r["markdown"] and V.ended(d, lost[0]))
        (d / f"{lost[3]}.json").unlink()
        (d / "dropped.txt").write_text("\n".join(lost))
        ok("four: no verdict", report.make(d, m, {})["outcome"] == "no reading")
        (d / "dropped.txt").write_text("test_near4_57910")
        ok("a job with a record cannot be dropped", refused(lambda: V.dropped(d)))


def t_folder(folder: str) -> None:
    from scipy.stats import t as student
    read = lambda n: V.read_json(Path(folder) / f"{n}.json")
    m, rep, raw = read("manifest"), read("report"), {}
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        truth, early = np.array(r["truth"]), [t for (a, n, _), k in zip(r["segments"], r["kinds"]) if k == "return" for t in range(a, a + min(2, n))]
        if early:
            raw.setdefault(c, {})[s] = math.log(np.mean([abs(r["runs"]["detected"]["Entrance"]["theta"][t] - truth[t]) for t in early]) / np.mean([abs(r["runs"]["detected"]["POP"]["theta"][t] - truth[t]) for t in early]))
    for k, g in X.GROUPS.items():
        if {*g} <= {*raw}:
            v = np.mean([[raw[c][s] for s in sorted(raw[c])] for c in g], axis=0)
            h = student.ppf(0.975, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v)) if len(v) > 1 else math.nan
            p = rep["primary"][k]
            ok(f"{k}: R and its interval again from the raw estimates", len(v) < 2 and p["ratio"] is None or len(v) > 1 and abs(p["ratio"] - math.exp(v.mean())) < 1e-9 and abs(p["high"] - math.exp(v.mean() + h)) < 1e-9)
    text = (Path(folder) / "report.md").read_text()
    ok("the first line is the verdict", "OUTCOME: " + rep["outcome"] in text.split("\n")[0] and ("DEVELOPMENT, no result." in text) == bool(m["development"]))


TESTS = dict(streams=t_streams, family=t_family, pop=t_pop, scores=t_scores, words=t_words, dropped=t_dropped, runner=t_runner)


def main() -> None:
    import torch
    torch.set_num_threads(1)
    ap = argparse.ArgumentParser()
    os.environ[S.CHECKS] = "1"
    ap.add_argument("--folder")
    ap.add_argument("names", nargs="*", help=" ".join(TESTS))
    a = ap.parse_args()
    for k, f in TESTS.items():
        if k in a.names or not a.names and not a.folder:
            f()
    if a.folder:
        t_folder(a.folder)
    print(f"{len(failed)} failed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
