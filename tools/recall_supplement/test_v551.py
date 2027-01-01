"""python -m tools.recall_supplement.test_v551 [NAME ..] [--folder FINISHED DEVELOPMENT FOLDER]: checks of what is new in v5.51: the ridge, what it may see, POP untouched, the cells without a shared error, readings, runner;
with --folder the scores of the report from the raw records."""
from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from tools.recall_direct.test_v543 import failed, ok, refused
from tools.recall_fast.filters import own

from . import arms as A
from . import readings as X
from . import run_v551 as V
from . import streams as S
from . import supplement as P

SEED = 56940
KNOWN = str(Path(os.environ.get("TMPDIR", "/tmp")) / "v551_checks")


def stream(cell: str, batches: int = 0):
    return S.cut(S.make(S.Unit(cell, SEED), False, KNOWN), batches)


def t_ridge() -> None:
    r = np.random.default_rng(3)
    for queue in (True, False):
        n = 60
        x = S.M.inputs(r.uniform(*S.M.RATES, n), r.integers(4, size=n)) if queue else r.random((n, 8))
        F = P.features(x, queue)
        ok(f"{'the queue' if queue else 'A and B'}: {F.shape[1]} features, 1, z and z^2 {'of every output' if queue else 'and no products of inputs'}", F.shape[1] == (12 if queue else 17) and np.linalg.matrix_rank(F) == F.shape[1] and ((np.count_nonzero(F, 1) <= 3).all() if queue else (F[:, 0] == 1.0).all()))
        y = F @ r.standard_normal(F.shape[1]) * 0.1 + 0.2 * r.standard_normal(n)
        w, a = P.fitted(F, y)

        def direct(a):
            C = np.eye(n) + a * F @ F.T
            return -0.5 * (n + P.START) * math.log(P.START * P.FLOOR + y @ np.linalg.solve(C, y)) - 0.5 * np.linalg.slogdet(C)[1]
        best = max(P.RATIOS, key=direct)
        ok(f"the ratio {a:.3g} has the largest marginal likelihood, computed with the whole matrix; the weights solve the ridge's equations", a == best > 0.0 and np.allclose(w, np.linalg.solve(F.T @ F + np.eye(F.shape[1]) / a, F.T @ y), atol=1e-10))
    from scipy.stats import multivariate_t
    g = lambda a: multivariate_t.logpdf(y, np.zeros(n), P.FLOOR * (np.eye(n) + a * F @ F.T), P.START)
    ok("... which is the Student t of the specification's law", abs((g(0.3) - g(0.01)) - (direct(0.3) - direct(0.01))) < 1e-8)
    none = [P.fitted(F, 0.2 * r.standard_normal(n))[1] for _ in range(300)]
    ok(f"residuals without a pattern: no supplement in {np.mean(np.array(none) == 0.0):.2f} of 300 draws, median ratio {np.median(none):.3g}", np.median(none) < 0.01)
    Z, e = r.random((40, 4, 8)), 0.1 * r.standard_normal((40, 4)) + 0.2
    m, a = P.means(Z, e, False)
    later = e.copy()
    later[20:] += 5.0
    ok("before batch t only the batches before it are seen", np.array_equal(P.means(Z, later, False)[0][:21], m[:21]) and not np.array_equal(P.means(Z, later, False)[0][21:], m[21:]))
    ok(f"none before {P.WAIT} batches; a constant 0.2 is found", (m[:P.WAIT] == 0.0).all() and (m[P.WAIT] != 0.0).any() and abs(m[30:].mean() - 0.2) < 0.03)
    f = P.narrowing(e, m)
    slow = [min(1.0, (P.START * P.FLOOR + ((e - m)[P.WAIT:t] ** 2).sum()) / (P.START * P.FLOOR + (e[P.WAIT:t] ** 2).sum())) for t in range(40)]
    ok("the factor of the variance is the ratio of the sums before the batch, 1 at the start", np.allclose(f, slow) and (f[:P.WAIT + 1] == 1.0).all() and (P.narrowing(e, -m) == 1.0).all())


def t_same() -> None:
    """POP's run and forecast are v5.47's."""
    from types import SimpleNamespace
    for cell, n in (("Enear", 24), ("Bc10", 24)):
        st, f = stream(cell, n), A.family(cell)
        a, b = A.one(st, f, 0), A.F47.run(st, f, "POP", 0)
        ok(f"{cell}: theta, evidence and POP's own scores are those of v5.47's code, to the last bit", a["theta"] == b["theta"] and a["evidence"] == b["evidence"] and all(a["ahead"][A.POP][k] == b[k] for k in A.scores.KEYS))
        none = own(A.one, P=SimpleNamespace(**dict(vars(P), means=lambda x, r, q: (np.zeros(r.shape), np.zeros(len(r))))))(st, f, 0)
        ok("... with nothing added the supplemented forecast is POP's, to the last bit", none["ahead"][A.MEAN] == none["ahead"][A.POP] == none["ahead"][A.NARROW] and none["theta"] == a["theta"])
        c = lambda arm, k="crps": np.array(a["ahead"][arm][k])
        ok(f"... the first {P.WAIT - 1} forecasts are POP's, later ones are not; the width is that of POP but for the draws", np.array_equal(c(A.MEAN)[:P.WAIT - 1], c(A.POP)[:P.WAIT - 1]) and (c(A.MEAN)[P.WAIT - 1:] != c(A.POP)[P.WAIT - 1:]).any() and np.allclose(c(A.MEAN, "width"), c(A.POP, "width"), rtol=1e-9) and (c(A.NARROW, "width") <= c(A.POP, "width") + 1e-9).all())
        left = st.Y - np.array([st.fam.ysim(x, np.array(t)[None])[0] for x, t in zip(st.X, a["theta"])])
        m = P.means(st.X, left, cell == "Enear")[0]
        shifted = A.scores.mixture
        seen = []
        own(A.one, scores=SimpleNamespace(**dict(vars(A.scores), mixture=lambda s, y, g: (seen.append(s), shifted(s, y, g))[1])))(st, f, 0)
        d = np.array([v[0][0][0] - u[0][0][0] for u, v in zip(seen[:n - 1], seen[n - 1:2 * n - 2])])
        ok("... what is added to every component is the ridge's mean from batch residuals about theta after the batch", np.allclose(d, m[1:], atol=1e-12))


def t_streams() -> None:
    got = {c: stream(c) for c in S.CELLS}
    e, r, b, c = got["Eown"], got["Eret"], got["Bown"], got["Bc10"]
    ok("Eown: Eret's products, inputs, order and theta, other responses", np.array_equal(e.X, r.X) and np.array_equal(e.theta, r.theta) and np.array_equal(e.order, r.order) and not np.array_equal(e.Y, r.Y) and np.array_equal(r.Y, S.make.__wrapped__(S.Unit("Eret", SEED), False, KNOWN).Y))
    g, errors = np.random.default_rng(1), e.info["errors"]
    X1 = S.M.inputs(g.uniform(*S.M.RATES, 4000), g.integers(4, size=4000))
    at = {k: e.theta[int(np.argmax(np.repeat(e.order, 8) == k))] for k in errors}
    put, kept = np.array([errors[k].put(X1) for k in errors]), np.array([errors[k].known(X1) for k in errors])
    size = lambda v: (v ** 2).mean(1)
    ok(f"... the error put in is as large as the network's: root of the mean square {np.sqrt(size(put)).round(3)}, {np.sqrt(size(kept)).round(3)}", np.allclose(np.sqrt(size(put)), np.sqrt(size(kept)), rtol=0.12))
    J = {k: e.fam.jacobian(X1, at[k])[0] for k in errors}
    ok("... orthogonal to the simulator's tangent at theta", max(np.abs(np.linalg.lstsq(J[k], v, rcond=None)[0]).max() for k, v in zip(errors, put)) < 0.03)
    from scipy.optimize import least_squares
    far = [np.abs(least_squares(lambda t: e.fam.ysim(X1, t)[0] - e.fam.ysim(X1, at[k])[0] - v, at[k], bounds=(0.0, S.M.BOX)).x - at[k]).max() for k, v in zip(errors, put)]
    ok(f"... so the projection stays where it was: {max(far):.3f}", max(far) < 2 * S.NEARBY)
    swap = np.concatenate([(errors[k].put(e.X[t]) - errors[k].known(e.X[t]))[None] for a, n, k in e.info["segments"] for t in range(a, a + n)])
    left = np.array([e.info["told"][a] - errors[k].square() for a, _, k in e.info["segments"]]) - np.array([r.info["told"][a] - r.info["error"][k] for a, _, k in r.info["segments"]])
    ok(f"... the told residual variance has the error put in, and the same noise: error {np.array(e.info['error']).round(4)} there, {size(put).round(4)} on other inputs, {np.array(r.info['error']).round(4)} in Eret", np.abs(left).max() < 1e-12 and np.allclose(e.info["error"], size(put), rtol=0.08))
    res = (e.Y - np.array([e.fam.ysim(x, t[None])[0] for x, t in zip(e.X, e.theta)])) ** 2
    ok(f"... mean square of the residuals about f at theta {res.mean():.4f}, told {e.info['told'].mean():.4f}", abs(res.mean() / e.info["told"].mean() - 1.0) < 4 * res.std() / math.sqrt(res.size) / res.mean())
    ok("... the responses changed by the exchange and nothing else", np.allclose(e.Y - r.Y, swap, atol=1e-12))

    def shared(v):
        K = v @ v.T / v.shape[1]
        n = len(K)
        return float((K.sum() - np.trace(K)) / (n - 1) / np.trace(K))
    many, rng = [], np.random.default_rng(5)
    for _ in range(300):
        v = rng.standard_normal((4, 12)) @ P.features(X1, True).T
        many.append(shared(v))
    ok(f"the share of the error that products have in common: kept {shared(kept):.2f}, put in {shared(put):+.2f}, mean of 300 sets of such functions {np.mean(many):+.3f}", shared(kept) > 0.5 and abs(np.mean(many)) < 0.03 and shared(put) < 0.45)
    w = b.info["errors"]
    first = lambda st: [st.theta[st.order.tolist().index(k) * 8] for k in range(5)]
    ds = np.array([w.delta(w.X, t) for t in first(b)])
    dc = [S.M40.Truth((S.TAG, SEED, 0)).delta(w.X, t) for t in first(c)]
    ok(f"Bown: five products, five processes of Bc10's law, whose draws differ in size: mean square of the error {size(ds).mean():.3f} there, {np.mean(np.square(dc)):.3f} in Bc10; in common {shared(ds):+.2f}, in Bc10 {shared(np.array(dc)):+.2f}", len({w.of[t.tobytes()] for t in first(b)}) == 5 and abs(shared(ds)) < 0.2 and np.array_equal(b.X, c.X) and 1 / 3 < size(ds).mean() / np.mean(np.square(dc)) < 3.0)
    res = b.Y - np.array([w(x, t) for x, t in zip(b.X, b.theta)])
    ok(f"... the responses are the product's own process and the noise: sd {res.std():.3f}", abs(res.std() / S.S46.S5.NOISE - 1.0) < 0.12)
    fit = lambda v, queue, x: 1.0 - np.mean((v - P.features(x, queue) @ np.linalg.lstsq(P.features(x, queue), v, rcond=None)[0]) ** 2) / np.mean(v ** 2)
    ok(f"what the ridge could learn of a product's error: {np.mean([fit(v, True, X1) for v in put]):.2f} of its mean square in Eown, {np.mean([fit(v, False, w.X) for v in ds]):.2f} in Bown, {np.mean([fit(v, False, w.X) for v in dc]):.2f} in Bc10", True)
    from tools.recall_forecast import streams as S47
    mine = own(S47.make.__wrapped__, TAG=S.TAG, TRIAL=(SEED,), mine=own(S47.mine, TAG=S.TAG))
    same = [cell for cell in S.CELLS if cell not in S.OWN and mine(S47.Unit(cell, SEED), False, KNOWN).digest != got[cell].digest]
    ok(f"with this study's tag v5.47's builder makes the same seven streams {same}", not same)
    ok("nine different streams", len({v.digest for v in got.values()}) == 9)
    ok("the same stream with and without the folder", S.make.__wrapped__(S.Unit("Bc10", SEED)).digest == c.digest)
    ok("a study stream is refused in development, and while checks run also to the study", refused(lambda: S.make(S.Unit("Bown", 56300))) and refused(lambda: S.make(S.Unit("Bown", 56300), True)))
    real = S.units(True)
    ok("40 test streams in Enear, 20 in the other 8 cells, all different, in the study's block", len(real) == len({*real}) == 200 and {c: sum(u.cell == c for u in real) for c in S.CELLS} == {c: 40 if c == "Enear" else 20 for c in S.CELLS} and all(56000 <= s <= 56399 for _, s in real))


def t_words() -> None:
    """Made-up intervals alone."""
    g = lambda r, half: dict(ratio=r, low=r - half, high=r + half, n=20, below=0, sd=0.1)
    means = {(*p, c): g(0.96, 0.02) for p in X.PAIRS for c in X.GROUPS.values()}
    table = {(*p, c): g(0.96, 0.02) for p in X.PAIRS for c in S.CELLS}

    def read(m=(), t=()):
        m, t = {**means, **dict(m)}, {**table, **dict(t)}
        return *X.claims(t, m), *X.kill(t, m)
    held, said, yes, rule = read()
    ok("all hold: the paper may name it, for forecasts alone", held == [True] * 3 and yes is True and "3 OF 3" in said and "forecasts alone." in rule)
    held, _, yes, rule = read({(A.MEAN, A.RIVAL, X.CLOSE): g(1.01, 0.03)}, {(A.MEAN, A.RIVAL, "Enear"): g(1.01, 0.03)})
    ok("claim 1 fails: no supplement", held == [False, True, True] and yes is False and "claim 1.  DECISION: no supplement" in rule)
    held, _, yes, rule = read((), {(A.MEAN, A.POP, "Eown"): g(1.02, 0.02)})
    ok("claim 3 is asked of each cell: no supplement", held == [True, True, False] and yes is False and "claim 3." in rule and "Eown" in X.claims({**table, (A.MEAN, A.POP, "Eown"): g(1.02, 0.02)}, means)[1])
    held, _, yes, rule = read({(A.MEAN, A.POP, X.NEW): g(0.99, 0.02)})
    ok("claim 2 alone fails: allowed, and no gain on the standard schedules may be claimed", held == [True, False, True] and yes is True and "may not be claimed" in rule)
    ok("... a cell wholly above 1.03 breaks the mean", read((), {(A.MEAN, A.POP, "Dret"): g(1.06, 0.02)})[0] == [True, False, True])
    ok("nothing there: no reading", X.claims({}, {})[0] == [False] * 3 and X.kill({}, {})[0] is None)
    ok("harm names the cells where it is worse, of the main arm alone", "WORSE at 1 of 2 places: Bown / POP" in X.harm({(A.MEAN, A.POP, "Bown"): g(1.02, 0.01), (A.MEAN, A.POP, "Eown"): g(1.0, 0.01), (A.POP, A.RIVAL, "Dret"): g(1.2, 0.01)}))
    ok("the groups cover every cell once", sorted(c for v in X.GROUPS.values() for c in v) == sorted(S.CELLS))


def t_runner() -> None:
    V.precheck()
    ok("the code's constants are the specification's", True)
    ok("a development launch may not write to a study's folder, the study only to its own", refused(lambda: V.check_launch(str(V.ROOT / "figs/recall/s51/x"), False)) and refused(lambda: V.check_launch("/tmp/x", True)))
    ok("every function of the runner sees this study's names", all(f.__globals__ is vars(V) for k, f in vars(V).items() if callable(f) and getattr(f, "__module__", "") in (V.V48.__name__, V.V48.V43.__name__) and hasattr(f, "__code__") and k != "imported"))
    b = V.basis({}, True)
    ok("the key covers the supplement, the filters, the forecasts, BRPC, the queue, the runners it borrows, and v5.47's choice", {f"tools/recall_{f}.py" for f in ("supplement/supplement", "supplement/streams", "supplement/arms", "rivals/run_v548", "forecast/filters", "forecast/rival", "forecast/scores", "pop/pop", "pop/streams", "queue/streams", "queue/simulator", "share/simulator", "direct/run_v543", "final/run_v550", "final/streams", "final/arms")} | {"tools/recall_queue/queue.c"} <= {*b["code"]}
       and [*b["records"]] == [A.CHOSEN] and b["study"] == "v5.51" and len(b["plan"]["units"]) == 200)
    lines = (V.ROOT / V.LAUNCHER).read_text().split("\n")
    loop, code = (next(v for v in lines if v.startswith(k)) for k in ("for part in ", "CODE="))
    ok("the launcher runs the parts of the runner in its order and looks at all its code", tuple(loop[len("for part in "):].split(";")[0].split()) == V.PARTS and {*V.COMMITTED} - {V.LAUNCHER} <= {*code[6:-1].split()})
    d = Path(os.environ.get("TMPDIR", "/tmp")) / "v551_used"
    d.mkdir(exist_ok=True)
    (d / "a.py").write_text("seed = 56225\n")
    ok("the search finds a seed", len(own(V.used, own=lambda f, **k: lambda: own(f, **k)(d))()["used"]) == 1)
    r = V.used()
    ok(f"no earlier use of the seeds in {r['files']} files {r['used'][:3]}", not r["used"])


def t_folder(folder: str) -> None:
    read = lambda n: V.read_json(Path(folder) / f"{n}.json")
    m, rep, bad, logs = read("manifest"), read("report"), [], {}
    for c, s in m["plan"]["units"]:
        r = read(f"test_{c}_{s}")
        v = {a: np.mean([w["ahead"][a]["crps"] for w in r["runs"]]) for a in A.OURS}
        if r["rival"]:
            v[A.RIVAL] = np.mean([w["ahead"]["crps"] for w in r["rival"]])
        bad += [(c, s, a) for a, x in v.items() if abs(x - rep["cells"][c]["scores"]["crps"][a][str(s)]) > 1e-9]
        for a, x in v.items():
            logs.setdefault(a, {}).setdefault(c, []).append(math.log(x))
    ok(f"every CRPS again from the raw records {bad[:3]}", not bad)
    here = [(a, b, g) for a, b in X.PAIRS for g in X.GROUPS.values() if {*g} <= {*logs[b]} and len(logs[a][g[0]]) > 1]
    by = lambda a, g: np.mean([np.mean([np.mean(logs[a][c]) for c in g if c[0] == f]) for f in {c[0] for c in g}])
    ok(f"... and the means of {len(here)} comparisons, families with equal weight", all(abs(math.exp(by(a, g) - by(b, g)) - rep["means"][f"{a} | {b} | {'+'.join(g)}"]["ratio"]) < 1e-9 for a, b, g in here))
    text = (Path(folder) / "report.md").read_text().split("\n")
    ok("the first lines are the claims, the kill rule and the harm", all(k in text[2 * i] for i, k in enumerate(("CLAIMS", "KILL", "HARM"))))


TESTS = dict(ridge=t_ridge, same=t_same, streams=t_streams, words=t_words, runner=t_runner)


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
