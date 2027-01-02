"""Checks of v5.54, the theta-only adaptation of entrance recall, on trial streams:   python -m tools.recall_plantold.test_v554"""
from __future__ import annotations

import sys
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D

from . import arms as A
from . import scores
from . import streams as S

bad = []


def ok(what: str, yes) -> None:
    print("ok  " if yes else "FAIL", what, flush=True)
    if not yes:
        bad.append(what)


def refused(f) -> bool:
    try:
        f()
    except SystemExit:
        return True
    return False


def cut(st, n: int) -> SimpleNamespace:
    """The first n segments."""
    seg = st.segments[:n]
    return SimpleNamespace(**{**vars(st), "segments": seg, "batches": st.batches[:seg[-1]["tau"] + seg[-1]["len"]]})


def main() -> int:
    ok("a seed of the study is no trial, and the reserved seeds are refused", refused(lambda: S.make("replay", 59010, True)) and refused(lambda: S.make("replay", 1090)) and refused(lambda: S.P.guard(0, 500)))
    whole = S.make("replay", S.TRIAL[5], True)
    st = cut(whole, 8)
    n, changes = len(st.batches), [s["tau"] for s in st.segments][1:]
    ok("replay: 24 segments of 12 batches of 4 rows, every level four times", len(whole.batches) == 288 and all(len(b["y"]) == 4 for b in whole.batches) and sorted(s["reg"] for s in whole.segments) == sorted([*range(6)] * 4))
    paper = S.make("paper", S.TRIAL[5], True)
    ok("paper: 60 batches of 20 rows, 5 to 30 min, nothing returns", S.minutes(paper).round(6).tolist() == np.repeat([5.0, 10, 15, 20, 25, 30], 10).tolist() and not any(s["revisit"] for s in paper.segments))

    f = S.filters_form(st)
    th, X = np.random.default_rng(1).uniform(0, 3, (300, 1)), f.X[:30].reshape(-1, 5)
    ok("POP's simulator is the network to 0.01 noise sd", np.abs(f.fam.ysim(X, th) - f.fam.network(X, th)).max() < 0.002)
    ok("its theta is in minutes what the stream says", np.allclose(f.fam.minutes(f.theta), S.minutes(st)) and np.allclose(f.fam.minutes([0, 3]), [1, 30]))
    ok("its noise rule is the recall arms', times 4", np.allclose(f.s2 / 4, [max(0.01, st.fam.min_sse(b["x"], b["y"]) / 4) for b in st.batches], rtol=1e-3))

    got, searches = A.recall(st, changes)
    # the finished rules with the same settings are these arms for n <= m
    old = B.Borrow(["original", "flat", "mix:log:0"])
    told = SimpleNamespace(**{**vars(st), "segments": [dict(s, reg=-1, revisit=False) for s in st.segments]})
    rec = D.screen_stream(told, dict(D.load_settings(), eps=A.EPS, beta=A.BETA, m=A.M), M=1024, horizon=A.M, s2_modes=["floor"], cov_modes=["none"], seed=st.seed, phase="real", sources=["flat"], M_query=1024, borrow=old)
    t, res = np.array(rec["queries"]["t"]), rec["borrow"]["res"]["floor|none"]
    fired = np.array(res["original"]["fired"])
    same = lambda arm, rule, q: np.array_equal(got[arm][t[q]], st.fam.err_zero + st.fam.err_scale * np.array(res[rule]["est"])[q, 0])
    ok(f"Flat, Entrance hard and Entrance are the finished rules number for number ({fired.sum()} of {len(t)} searches matched)", len(t) and same("Flat", "flat", fired | True) and same("Entrance, hard", "original", fired | True) and same("Entrance", "mix:log:0", fired | True))
    # v5.52's definitions of the other two
    eps, A.EPS = A.EPS, 1e-6
    try:
        none, _ = A.recall(st, changes)
    finally:
        A.EPS = eps
    ok("Pooled reads no distance: with eps near 0 it stays as it is, Entrance and Oracle become Flat", all(np.array_equal(none[a], got[a]) for a in ("Pooled", "Pooled, hard")) and all(np.array_equal(none[a], got["Flat"]) for a in got if "Entrance" in a or "Oracle" in a))
    ok("Pooled is another arm than Flat and Entrance", not np.array_equal(got["Pooled, hard"], got["Entrance, hard"]) and not np.array_equal(got["Pooled, hard"], got["Flat"]))
    ok("no entrance leaves its closed segment", all(a + A.M <= next(c for c in [*changes, n] if c > a) <= q["tau"] for q in searches for a in q["kept"]))
    first = slice(0, changes[0])
    ok("without a history every recall arm is Flat", all(np.array_equal(got[a][first], got["Flat"][first]) for a in got))

    scrambled = SimpleNamespace(**{**vars(st), "batches": [dict(b, th=b["th"][::-1] * 0 + (i % 5) / 5, reg=i % 3) for i, b in enumerate(st.batches)]})
    other, _ = A.recall(scrambled, changes)
    ok("no arm but Oracle reads the truth", all(np.array_equal(got[a], other[a]) for a in got if "Oracle" not in a) and not np.array_equal(got["Oracle"], other["Oracle"]))
    k = changes[5]
    later = SimpleNamespace(**{**vars(st), "batches": [b if i < k + 5 else dict(b, y=b["y"][::-1] + 1.0) for i, b in enumerate(st.batches)]})
    early, _ = A.recall(later, changes)
    ok("no arm reads a later batch", all(np.array_equal(got[a][:k + 5], early[a][:k + 5]) for a in got))
    odd = [5, 6, 20, 47, 49, 80]
    ok("restarts of a detector, segments shorter than m too: an estimate for every batch", all(np.isfinite(v).all() for v in A.recall(st, odd)[0].values()))

    r = dict(truth=S.minutes(st).tolist(), segments=A.P.segments_of(st), runs={"given": {"x": (S.minutes(st) + 1.0).tolist()}}, searches={"given": searches}, modes={"BRPC B-E": {**{str(c): "full" for c in changes[:2]}, **{str(c + 1): "full" for c in changes[1:4]}, str(changes[4]): "delta_only", str(changes[4] + 1): "full", str(changes[5] + 2): "full"}})
    e, at, m = scores.errors(r, "given")["x"], scores.places(r), scores.matches(r, "given")
    ok("an error of one minute has every score one", all(v is None or abs(v - 1.0) < 1e-9 for s in ("mae", "rmse") for v in e[s].values()))
    ok("EARLY: two batches of every return", at["EARLY"].sum() == 2 * sum(s["revisit"] for s in st.segments) and at["EARLY"].any())
    ok("on a first visit all weight is wrong", all(v["wrong"] > 0.999 and v["top"] for v in m if v["place"] == "FIRST" and v["matched"]))
    ok("a restart in the second batch meets a change, one in the third does not", scores.met(r, [c + d for c in changes for d in (1, 2)]) == [14, 7, 7] and scores.met(r, [c + 2 for c in changes])[2] == 0)
    want = [0, 0, 1, 1, 2, 3, 3]                          # of the changes, returns or not
    full = dict(r, segments=[dict(s, revisit=s["tau"] > 0) for s in r["segments"]])
    ok("the first alarm of B-E: full at once, one batch late, delta-only, neither", scores.alarms(full) == [(scores.ALARMS[w], c) for w, c in zip(want, changes)])
    ok("... and the mean over returns is EARLY", abs(np.mean([scores.head(r, "given", "x", t) for _, t in scores.alarms(r)]) - e["mae"]["EARLY"]) < 1e-12)
    print(f"{len(bad)} failed")
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
