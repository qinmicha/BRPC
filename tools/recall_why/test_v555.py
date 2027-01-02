"""Checks of v5.55 on a trial stream:   python -m tools.recall_why.test_v555"""
from __future__ import annotations

import os
import sys
from dataclasses import replace

import numpy as np

from tools.recall_matched import arms as A52
from tools.recall_matched import filters as F52
from tools.recall_matched import streams as S52

from . import brpc as T
from . import entrance as E
from . import filters as F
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


def main() -> int:
    os.environ[S.CHECKS] = "1"
    n, seed = 150, S.TRIAL[40]
    ok("a stream of the study is refused, as a trial and while the checks run", refused(lambda: S.make("exact4", 60000, False)) and refused(lambda: S.make("exact4", 60000, True)) and refused(lambda: S.make("exact4", 57000, False)))
    st = S.make("middle4", seed, False, n)
    old = S52.source(S52.Unit("middle4", seed))
    ok("v5.52's cells are v5.52's streams", all(np.array_equal(a["y"], b["y"]) and a["th"] == b["th"] for a, b in zip(old.batches[:n], st.info["mr"].batches)))
    moves = lambda c: [abs(g.b1 - g.b0) for g in S.make(c, seed, False, 40).info["mr"].regimes]
    ok("the drifts of the map", max(moves("exact7")) == 0 and all(0.8 <= v <= 1.6 for v in moves("small7")) and all(2 <= v <= 4 for v in moves("middle7")) and all(5 <= v <= 6.5 for v in moves("large40")) and S.make("large40", seed, False, 40).X.shape[1] == 40)
    tries = [0]

    def few(n):
        tries[0] += 1
        return range(60)
    got = S.drawn(S.DRIFTS["large"], range=few)("middle", np.random.default_rng(3))
    ok(f"regimes that leave no room are thrown away and drawn again ({tries[0]} sets)", tries[0] > 1 and len(got) == S52.REGIMES)

    fam, _ = A52.family(st, A52.DETECTOR)
    r = E.run(st, A52.DETECTED, [E.switch(""), E.switch("v"), E.switch("vrft")])
    ok("switches off: Entrance, both forms, and BRPC are v5.52's to the last bit", r["runs"]["-"]["mixed"] == fam["Entrance"] and r["runs"]["-"]["hard"] == fam["Entrance, hard"] and r["BRPC"] == fam["BRPC"])
    ok("a switch changes Entrance and not BRPC beside it", r["runs"]["v"]["mixed"]["theta"] != fam["Entrance"]["theta"])
    changes = [a for a, *_ in st.info["segments"]][1:]
    g52, _ = A52.family(st, A52.GIVEN)
    ok("true changes handed in: v5.52's `given` to the last bit", E.run(st, A52.GIVEN, [E.switch("")], changes, own_seeds=False)["runs"]["-"]["mixed"] == g52["Entrance"])
    route = E.run(st, A52.GIVEN, [E.switch("")], r["restarts"])
    ok("its own restarts handed in: the same seeds, so the same history is stored", route["restarts"] == r["restarts"] and route["stored"][""] == r["stored"][""])
    odd = [5, 6, 40, 77]
    ok("restarts handed in are the restarts", E.run(st, A52.GIVEN, [E.switch("")], odd)["restarts"] == odd)
    ok("the true theta is lent without error", max(v[1] for v in r["lent"]["vrft"]) == 0 < max(v[1] for v in r["lent"]["-"]))

    p52, p = F52.run(st, F52.POP), F.run(st)
    ok("switches off: POP is v5.52's to the last bit", p["theta"] == p52["theta"] and p["se"] == p52["se"] and p["change"] == p52["change"])
    ok("told changes: v5.52's `given` to the last bit", F.run(st, changes=changes)["theta"] == F52.run(st, F52.POP, changes)["theta"])
    ok("restarts from beliefs: at the batch after which the visit is known", F.restarts([0, 0, 1, 1, 1, 5, 6, 6]) == [2, 5, 6] and F.restarts([0, 0, 0, 1, 0, 2, 4]) == [3, 6])
    ok("the last visit", F.last_visit((0, 1, 2, 7, 8, 20)) == (20,) and F.last_visit((3, 4)) == (3, 4) and F.last_visit((0, 1, 5, 6)) == (5, 6))

    # the last visit's law and the fixed variance against a grid
    world, size = F.Q.world(st, "A", F.Settings(), 0, exact=False), F.SIZE["A"]["ordinary"]
    floor, x, one = F.NOISE ** 2, np.linspace(0, 3, 6001)[:, None], np.ones(world.T)
    bend = lambda b, x: 2.0 * x[:, 0] - b
    z, m = lambda a, b: F.learned(a, b, floor), 400
    mean, sd = lambda w, x: float(w @ x[:, 0]), lambda w, x: float(np.sqrt(w @ x[:, 0] ** 2 - (w @ x[:, 0]) ** 2))
    a, b = 1.0 + world.rows, floor + 0.5 * F.pop.sum_of(world, np.array([10, 11]), x, one)
    for lt in (None, np.zeros(m)):
        of, tilted = F.Batches((0, 1, 2, 10, 11), 0, np.ones(50), np.full(50, floor)), []
        for weights in (np.full(m, -np.log(m)), np.log(np.arange(1, m + 1) / (m * (m + 1) / 2))):          # what earlier visits said
            c = F.pop.Cloud(of, np.linspace(0, 3, m)[:, None], weights, np.full(m, 9.0), np.full(m, 9.0), np.zeros(m), np.zeros(m), lt)
            tilted += F.trimmed(world, [c], 20, size, z, bend)
        w = F.K.log_lower(np.full(len(b), a), b / floor) - a * np.log(b) + (0.0 if lt is None else bend(0, x))
        w = np.exp(w - w.max())
        w /= w.sum()
        t, other = tilted
        q = np.exp(t.lw)
        ok(f"the last visit's law is the exact one under the {'uniform' if lt is None else 'population'} prior (mean {mean(q, t.x):.4f} {mean(w, x):.4f}, sd {sd(q, t.x):.4f} {sd(w, x):.4f}) and knows nothing of earlier visits",
           t.of == (10, 11) and t.of.birth == 0 and abs(mean(q, t.x) - mean(w, x)) < 0.05 * sd(w, x) and abs(sd(q, t.x) / sd(w, x) - 1) < 0.05 and np.array_equal(t.x, other.x) and np.array_equal(t.lw, other.lw))
    ok("a visit that is not over is not trimmed", F.trimmed(world, [c], 12, size, z, bend)[0] is c)
    each = [world.sse(k, k, x, one) for k in (3, 4, 5)]
    world, _ = F.ruled(world, st.s2)
    k, want = 0.5 * world.rows, [-0.5 * e / v for e, v in zip(each, st.s2[3:6])]
    after = [F.fixed(1.0 + 3 * k, floor + 0.5 * world.sse(3, t, x, one), floor) for t in (3, 4, 5)]
    ok("the rule's variance: what a batch adds is Entrance's likelihood, whatever came before", all(np.allclose(np.diff([np.full(len(x), -floor), *after], axis=0)[i], want[i], rtol=1e-6, atol=1e-6) for i in range(3)))
    f = E.switched(st.info["mr"], [E.switch("")], {})(0.2, q=0.05, hazard=0.02, seed=(1,))
    for v in st.info["mr"].batches[:6]:
        f.add_batch(v["x"], v["y"])
    ok("... which has the same variances", np.allclose([v[2] for v in f.data], st.s2[:6], rtol=1e-3))
    short = S.make("middle4", seed, False, 70)
    c = T.START[0]
    b = T.run(short, c)
    later = T.run(replace(short, Y=np.r_[short.Y[:60], short.Y[60:] + 1.0]), c)
    ok("the tuned BRPC: an estimate for every batch, none reads a later one, the same again", len(b["theta"]) == 70 and np.isfinite(b["theta"]).all() and b["theta"][:60] == later["theta"][:60] and b["theta"] != later["theta"])
    ok("BRPC's draws are no streams of the study, and its configurations have 16384 particles", all(d in S.TRIAL for d in T.DRAWS) and all(T.walk.BY_NAME[v].particles == 16384 for v in (*T.START, *(T.frozen().values() if T.FROZEN.is_file() else ()))))
    print(f"{len(bad)} failed")
    return len(bad)


if __name__ == "__main__":
    sys.exit(main())
