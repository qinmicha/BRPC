"""Checks of v5.20 (networks.py, streams.py, filters.py, scores.py, report.py, run_v520.py, the launcher; specification docs/notes/v520_spec.md).  Run from
the repository root:

    python -m tools.recall_refit.test_v520 [t_rows ...]

Development seeds only: networks 9400 .., streams 9500 .., split ids 900 ...  Every refit here has learned A's own curve + noise and meets artificial
responses only; the plant's responses are filtered with emulator A alone, against v5.17's record of the same stream, and no error is printed.
BRPC_V520_SMOKE = the folder of a development launch adds t_smoke.  faults_v520.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from tools.recall_const import stress as T
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_emulator import test_v519 as T19
from tools.recall_emulator.test_v519 import near, ok, patched, quiet, recipe, whole
from tools.recall_explore import core as C
from tools.recall_grid import arms as A
from tools.recall_grid import gen_v517 as G

from . import filters as F
from . import networks as N
from . import report as P
from . import run_v520 as RUN
from . import scores as SC
from . import streams as S

NET, SEED, SPLIT = 9400, 9500, 900
LAUNCHER = RUN.ROOT / RUN.LAUNCHER
E = R.emulator
same = lambda a, b: bool(np.array_equal(np.asarray(a), np.asarray(b), equal_nan=np.asarray(a).dtype.kind == "f"))
equal = lambda a, b: len(a) == len(b) and all(np.array_equal(x, y) for p, q in zip(a, b) for x, y in zip(p, q))          # weights ((W, b), ..)


def refused(f, words: str) -> bool:
    """f stops with these words; any other error is no refusal."""
    try:
        return T19.refused(f, words)
    except Exception:
        return False


def stops(f) -> str:
    """The words with which f stops, "" if it does not."""
    try:
        f()
    except SystemExit as e:
        return str(e) or "no words"
    return ""


# ------------------------------------------------------------------------------------------------ rows and networks
@lru_cache(None)
def artificial():
    return N.rows(NET)


def short(kind: str, seed: int, rows: int = 320, epochs: int = 12) -> N.Net:
    """A network on a part of the artificial rows, trained for a moment: for checks of what is done with it."""
    r, u = artificial()
    with patched((N, "EPOCHS", epochs)):
        return N.fit(kind, seed, r.take(np.arange(rows)), u[:rows])[0]


@lru_cache(None)
def nets() -> tuple:
    """({seed: network of C}, [networks of E])"""
    return {s: short(N.REFIT, s) for s in (NET, NET + 1, NET + 2)}, [short(N.NINE, s) for s in (NET + 20, NET + 21)]


AMPLITUDES = dict(V15=0.21, V20=-0.13, V25=0.08, V30=0.30, Vall=-0.17)          # v5.7's estimator gives almost zero on A's own responses


def amplitudes(st) -> dict:
    """The corrections of a stream with made-up amplitudes; none where B is not defined."""
    probs = S.corrections(st)[0]
    for v, p in probs.items():
        p.corr_a = AMPLITUDES[v]
    return probs


def all_emulators(st=None) -> N.Emulators:
    return N.Emulators(*nets(), amplitudes(st) if st is not None else None)


def pair_by_pair(net, x_s, theta_s) -> np.ndarray:
    """A PyTorch network on (x, theta), one pair at a time, single precision: [thetas, inputs]."""
    import torch
    with torch.no_grad():
        return np.array([[float(net(torch.tensor([[*x, t]], dtype=torch.float32))) for x in x_s] for t in theta_s])


def t_rows():
    from sklearn.model_selection import train_test_split
    raw, e = np.load(C.ROOT / "factory_aggregated.npz", allow_pickle=True), E()
    i = train_test_split(np.arange(2000), test_size=0.2, random_state=0, shuffle=True)[0]
    y = raw["y"].astype(float).reshape(-1)[i]
    c = sorted(abs(v) for v in y if v)
    c = (c[len(c) // 2] + c[(len(c) - 1) // 2]) / 2
    z = np.array([math.copysign(math.log(1 + abs(v) / c), v) if v else 0.0 for v in y])
    r, u = N.rows()
    ok("the study's rows: the 1,600 of the recorded split in its order, all theta levels; their responses standardised by hand", len(u) == 1600
       and same(r.X, raw["X"][i].astype(float)) and same(r.theta, raw["theta"][i].astype(float).reshape(-1)) and near(u, (z - z.mean()) / z.std(), 1e-6)
       and set(r.theta) == set(range(1, 31)))
    r2, v = artificial()
    k, g = np.random.default_rng(1).permutation(1600)[:60], np.random.default_rng([520, 1, NET]).standard_normal(1600)
    f = np.array([pair_by_pair(e.net, e.x_s(r.X[[j]]), [e.theta_s(r.theta[j])])[0, 0] for j in k])
    ok("a development run's rows: the same inputs, as responses A's own curve + 0.10 e, other e for another number", same(r2.X, r.X) and same(r2.theta, r.theta)
       and near(v[k], f + 0.10 * g[k], 1e-6) and not near(N.rows(NET + 1)[1], v, 0.05) and same(N.rows(NET)[1], v))
    with patched((DA, "training", lambda *a, real=DA.training: (lambda q: q._replace(y=q.y[::-1] + 7.0))(real(*a)))):
        ok("... no response of the simulator enters them", same(N.rows(NET)[1], v) and not near(N.rows()[1], u, 0.5))
    j = np.argmax(np.abs(r.y))
    other = r.y.copy()
    other[j] *= 1.001
    ok("the transforms of the rows are A's, bit for bit; one row less, another response or another constant of A is noticed", N.same_transforms(r) is None
       and refused(lambda: N.same_transforms(r.take(np.arange(1599))), "not those of the file in use")
       and refused(lambda: N.same_transforms(r._replace(y=other)), "not those of the file in use"))
    for k in ("theta_mu", "theta_sd", "c"):
        with patched((e, k, np.nextafter(getattr(e, k), 1e9))):
            ok(f"... {k} in its last digit", refused(lambda: N.same_transforms(r), "not those of the file in use"))
    with patched((L, "features", lambda X, t, f=L.features: f(X, t)[:, [1, 0, 2, 3, 4, 5, 6, 7, 8]])):
        ok("... the first six of the nine features are the recorded inputs", refused(lambda: N.same_transforms(r), "nine features"))


def t_recipe():
    """C and E against the training code of calib/run_plantSim_v3_std.py, which knows nothing of this package."""
    mod, _ = recipe()
    import torch

    def theirs(Z, u, seed, split, epochs=200):
        torch.set_num_threads(1)
        torch.manual_seed(seed)
        n = mod.NNModelTorchStd(input_dim=Z.shape[1], device="cpu")
        n.fit(Z, u, epochs=epochs, seed=split, verbose_every=0)
        return [p.detach().numpy() for p in n.model.parameters()]
    r, u = artificial()
    gt = mod.GlobalTransformSep().fit(r.X, r.theta, r.y)
    Z6 = np.concatenate([gt.X_base_to_s(r.X), gt.theta_raw_to_s(r.theta).reshape(-1, 1)], axis=1)
    flat = lambda w: [v for wb in w for v in wb]
    is_ = lambda net, p: len(p) == 8 and all(np.array_equal(a, b) for a, b in zip(flat(net.weights), p))
    for n, seed in ((300, NET), (300, NET + 3), (1600, NET + 1)):
        net, rec = N.fit(N.REFIT, seed, r.take(np.arange(n)), u[:n])
        ok(f"C, {n} rows, training seed {seed}: the weights of NNModelTorchStd.fit bit for bit on the recorded pipeline's inputs, with this seed for PyTorch and 0 for "
           "the validation rows", is_(net, theirs(Z6[:n], u[:n], seed, 0)) and rec["seed"] == seed == net.seed and rec["split"] == 0 and net.mean is None
           and [w.shape for w, _ in net.weights] == [(128, 6), (64, 128), (32, 64), (1, 32)] and rec["epochs"] <= 200 and rec["validation_rows"] == n // 10)
        if n == 300:
            ok("... not with this seed for both, nor with 0 for both", not is_(net, theirs(Z6[:n], u[:n], seed, seed)) and not is_(net, theirs(Z6[:n], u[:n], 0, 0)))
    F9 = L.features(r.X, r.theta)
    Z9 = (F9 - F9.mean(0)) / F9.std(0)
    net, rec = N.fit(N.NINE, NET + 20, r, u)
    ok("E, 1,600 rows: the same training code on the nine standardised features of v5.19, one number for PyTorch and the validation rows", is_(
        net, theirs(Z9, u, NET + 20, NET + 20)) and rec["seed"] == rec["split"] == NET + 20 and same(net.mean, F9.mean(0)) and same(net.sd, F9.std(0))
        and net.weights[0][0].shape == (128, 9))
    a, b = short(N.REFIT, NET), short(N.REFIT, NET)
    ok("the same training twice: the same bytes; another seed: other weights", a.content() == b.content() != short(N.REFIT, NET + 1).content())
    real = torch.manual_seed
    ok("the exchange of the seed: refused where the training does not seed PyTorch exactly once with 0, undone afterwards, also after a failure", refused(
        lambda: _with(N.torch_seed(5), lambda: None), "not once with 0") and refused(lambda: _with(N.torch_seed(5), lambda: torch.manual_seed(1)), "not once with 0")
        and refused(lambda: _with(N.torch_seed(5), lambda: N.fail("x")), "x") and torch.manual_seed is real)


def _with(c, f):
    with c:
        f()


def t_files():
    c, e = nets()
    with tempfile.TemporaryDirectory() as td:
        for net in (c[NET], e[0]):
            p, content = Path(td) / "n.npz", net.content()
            p.write_bytes(content)
            back, digest = N.load(p, hashlib.sha256(content).hexdigest()), hashlib.sha256(content).hexdigest()
            ok(f"a saved network ({net.kind}): kind, seed, weights and feature scaling read back, equal content = equal bytes", back.content() == content
               and (back.kind, back.seed) == (net.kind, net.seed) and equal(back.weights, net.weights) and all(w.dtype == np.float32 for wb in back.weights for w in wb)
               and (back.mean is None) == (net.mean is None))
            r = []
            for other in (net._replace(seed=net.seed + 1).content(), content[:-9] + b"x" + content[-8:]):
                p.write_bytes(other)
                r += [refused(lambda: N.load(p, digest), "is not the file with sha256")] if all(r) else []
            ok("... another network's file under this digest, one with a changed byte and a missing one are refused", r == [True, True]
               and refused(lambda: N.load(Path(td) / "none.npz", digest), "is missing"))


# ------------------------------------------------------------------------------------------------ the emulators' interface
def t_emulators():
    import joblib
    import torch
    e, g = E(), np.random.default_rng([520, 9, 1])
    before = [p.clone() for p in e.net.parameters()]
    X = np.column_stack([g.uniform(10, 15, 7), g.uniform(50, 100, 7), g.integers(1, 4, 7), g.integers(1, 4, 7), g.uniform(50, 100, 7)])
    minutes = np.r_[1.0, g.uniform(1, 30, 30), 12.0, 15.0, 30.0]
    x, t = e.x_s(X), e.theta_s(minutes)
    probs = amplitudes(S.make("R20", SEED, SPLIT, False))
    c, nine = nets()
    emu = N.Emulators(c, nine, probs)
    out = emu.at(x, t)
    ok("one interface: names in order, [thetas, inputs]", list(out) == emu.names == ["A", *(f"B {v}" for v in ("V15", "V20", "V25", "V30", "Vall")),
       *(f"C {s}" for s in c), "D", "E"] and all(v.shape == (34, 7) and v.dtype == np.float64 for v in out.values()) and emu.refitted and not N.Emulators().refitted)
    ok("A = the file in use evaluated pair by pair by PyTorch", near(out["A"], pair_by_pair(e.net, x, t), 1e-6) and same(out["A"], e.y_sim(x, t)))
    with tempfile.TemporaryDirectory() as td:
        for s, net in c.items():
            f = Path(td) / f"{s}.joblib"
            joblib.dump(dict(state_dict={f"net.{2 * k}.{n}": torch.from_numpy(v.copy()) for k, wb in enumerate(net.weights) for n, v in zip(("weight", "bias"), wb)}), f)
            own = R.PlantSimEmulator(bundle=str(f))
            ok(f"C {s} = PlantSimEmulator built from a bundle with its weights, bit for bit; pair by pair and in double precision the same", same(
                out[f"C {s}"], own.y_sim(x, t)) and near(out[f"C {s}"], pair_by_pair(own.net, x, t), 1e-6) and near(
                    out[f"C {s}"], [[L.forward(net.weights, [[*a, b]])[0] for a in x] for b in t], 2e-6) and not near(out[f"C {s}"], out["A"], 0.05))
    ok("D = the mean of the predictions of C, not a network with mean weights", near(out["D"], (out[f"C {NET}"] + out[f"C {NET + 1}"] + out[f"C {NET + 2}"]) / 3, 1e-12)
       and not near(out["D"], np.array([[_mean_net(c, a, b) for a in x] for b in t]), 1e-3))
    nf = lambda q, m: [*q, m, 100 / m, 10 * q[0] / (q[2] * m), 10 * q[0] / (q[3] * m)]
    want = np.array([[np.mean([L.forward(n.weights, [(np.array(nf(q, m)) - n.mean) / n.sd])[0] for n in nine]) for q in X] for m in minutes])
    ok("E = the mean of the networks on (W, R, M1, M2, Q, theta, 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta)) of the raw inputs, on A's response scale",
       near(out["E"], want, 2e-5) and near(e.y_s(DA.Scale(e.c, float(e.ys.mean_[0]), float(e.ys.scale_[0])).dollars(want[:, 0])), want[:, 0], 1e-6))
    h = lambda m: m / 20 * min(max((m - 12) / 3, 0), 1)
    for v, p in probs.items():
        fam = R.make_real_stream("plant1-replay", SEED, 20, "v55", SPLIT, "emu", corr=v, corr_form="v57").fam
        fam.corr_a = AMPLITUDES[v]
        ok(f"B {v} with the amplitude {AMPLITUDES[v]} = the likelihood's simulator of v5.7's own corrected stream (dim_screen.lik_sim), bit for bit, and "
           "A + a (theta / 20) clip((theta - 12) / 3, 0, 1)", same(out[f"B {v}"], D.lik_sim(fam, x, t[:, None]))
           and near(out[f"B {v}"], out["A"] + AMPLITUDES[v] * np.array([h(m) for m in minutes])[:, None], 1e-9) and not near(out[f"B {v}"], out["A"], 1e-2))
    ok("A itself is untouched by all this", all(torch.equal(a, b) for a, b in zip(before, e.net.parameters())) and C.context().prob.corr_a == 0
       and same(N.Emulators().at(x, t)["A"], out["A"]) and N.Emulators().names == ["A"])
    ok("a network under another seed or of the other kind is refused, and so are networks of E on other features", refused(
        lambda: N.Emulators({NET: c[NET + 1]}), "not the refit of its training seed") and refused(lambda: N.Emulators({NET + 20: nine[0]}), "not the refit")
        and refused(lambda: N.Emulators(nine=[c[NET]]), "nine features") and refused(lambda: N.Emulators(nine=[nine[0], nine[1]._replace(sd=nine[1].sd * 2)]), "nine"))


def _mean_net(c, x, t) -> float:
    w = tuple((np.mean([n.weights[k][0] for n in c.values()], axis=0), np.mean([n.weights[k][1] for n in c.values()], axis=0)) for k in range(4))
    return L.forward(w, [[*x, t]])[0]


def t_diagnostics():
    r, u = artificial()
    on = np.sort(np.random.default_rng([520, 9, 2]).permutation(1600)[:240])
    on = np.unique(np.r_[on, [np.flatnonzero(r.theta == v)[0] for v in range(1, 31)], np.flatnonzero(DA.in_box(r.X))[:20]])
    r, u, e, emu = r.take(on), u[on], E(), all_emulators()
    got, grid = N.diagnostics(emu, r, u, ["A", f"C {NET}", "D", "E"], chunk=7), np.linspace(1, 30, 1451)
    for k in got:
        full = np.array([emu.at(e.x_s(r.X[[i]]), e.theta_s(grid))[k][:, 0] for i in range(len(u))])           # [rows, grid]
        res = np.array([u[i] - full[i, int(round((r.theta[i] - 1) * 50))] for i in range(len(u))])
        w, d = [4 if b else 1 for b in DA.in_box(r.X)], []
        for v in range(1, 31):
            sse = sum(w[i] * (u[i] - full[i]) ** 2 for i in range(len(u)) if r.theta[i] == v)
            d.append(grid[int(np.argmin(sse))] - v)
        rms = lambda v: math.sqrt(sum(q * q for q in v) / len(v))
        band = lambda a, b: [q for q, m in zip(res, r.theta) if a <= m <= b]
        ok(f"{k}: residuals by theta band, RMSE, inside the box, and the displacement per level by loops over rows and grid", near(
            [got[k]["residual"][f"{a}-{b}"] for a, b in ((1, 7), (8, 14), (15, 30), (17, 30))], [np.mean(band(*q)) for q in ((1, 7), (8, 14), (15, 30), (17, 30))], 1e-9)
            and near([got[k]["rmse"][f"{a}-{b}"] for a, b in ((1, 7), (15, 30))], [rms(band(1, 7)), rms(band(15, 30))], 1e-9)
            and near(got[k]["rmse_box"], rms([q for q, b in zip(res, DA.in_box(r.X)) if b]), 1e-9) and near(got[k]["displacement"], d, 1e-9)
            and near(list(got[k]["moved"].values()), [rms(d[:14]), rms(d[14:29]), rms(d[16:29])], 1e-9))


# ------------------------------------------------------------------------------------------------ streams
def t_streams():
    e, d = E(), R.plant_frame(1)
    X, y, minutes = e.x_s(d[list(R.X_COLS)].to_numpy(float)), e.y_s(d["NetRevenue"].to_numpy(float)), d["CustomerLbd_min"].to_numpy(float)
    made = {}
    for part, (batches, segments, size) in dict(R4=(264, 24, 4), R20=(54, 12, 20), P4=(270, 6, 4), P20=(60, 6, 20)).items():
        real, art = S.make(part, SEED, SPLIT, True), S.make(part, SEED, SPLIT, False)
        rows = [b["rows"] for b in real.batches]
        at = [i for b in rows for i in b]
        fake = R.emu_response(SPLIT, X, e.theta_s(minutes))
        ok(f"{part}: {batches} batches of {size} different rows in {segments} segments; inputs, responses (the plant's; in development A's curve + 0.10 e of the "
           "split) and theta are those of its rows", len(rows) == batches and len(real.segments) == segments and {len(b) for b in rows} == {size}
           and len(set(at)) == len(at) and rows == [b["rows"] for b in art.batches] and all(
               same(b["x"], X[b["rows"]]) and same(b["y"], y[b["rows"]]) and same(a["y"], fake[b["rows"]]) and same(a["x"], b["x"]) for b, a in zip(
                   real.batches, art.batches)) and near(real.theta, [minutes[b[0]] for b in rows], 1e-9) and all(len(set(minutes[b])) == 1 for b in rows)
           and real.level.tolist() == [int(minutes[b[0]]) for b in rows] and real.real and not art.real)
        per = {v: [i for i in at if minutes[i] == v] for v in S.LEVELS}
        cal = {v: R.v55_rows(SEED, SPLIT)[i][0].tolist() for i, v in enumerate(S.LEVELS)}
        if part == "P20":
            ok("... P20: all 200 rows of every level, v5.8's stream", all(sorted(v) == list(range(200 * i, 200 * i + 200)) for i, v in enumerate(per.values())))
        else:
            ok(f"... on the 180 screened rows of a level: never the duplicate (row 179), at 15-30 min none of the split's 20 calibration rows; {len(per[5])} used",
               all(len(v) == dict(R4=176, R20=180, P4=180)[part] and 179 not in v and not {*v} & {*cal[k]} for k, v in per.items())
               and [len(v) for v in cal.values()] == [0, 0, 20, 20, 20, 20])
        q, seen, want = S.queries(real), set(), []
        for g, (tau, n) in enumerate(real.segments):
            visit = 0 if g == 0 else 2 if real.level[tau] in seen else 1
            seen.add(real.level[tau])
            want += [(g, visit, tau + i, i + 1, real.level[tau], real.theta[tau + i]) for i in range(n)]
            assert set(real.level[tau:tau + n]) == {real.level[tau]} and (g == 0 or real.level[tau - 1] != real.level[tau])
        ok("... one query per batch: segment, start / new level / level seen before, batch, n, level and theta, by a loop", [tuple(v) for v in zip(
            *(q[k].tolist() for k in ("seg", "visit", "t", "n", "level", "theta")))] == want and len(want) == batches and (2 in [w[1] for w in want]) == (part[0] == "R"))
        made[part] = rows
        b, c = S.make(part, SEED, SPLIT + 1, False), S.make(part, SEED + 1, SPLIT, False)
        ok("... the same again for the same seeds, other rows for another split and the same order of levels, another order for another stream seed", all(
            v == w for v, w in zip(rows, [q["rows"] for q in S.make(part, SEED, SPLIT, False).batches])) and [v["rows"] for v in b.batches] != rows
            and same(b.level, real.level) and (part[0] == "P" or not same(c.level, real.level)))
        ok("... the stream seed changes the rows, except for P20, where only the split id counts; P4 and P20 have the levels in the order 5, 10 .. 30", ([v["rows"] for v in c.batches] == rows)
           == (part == "P20") and (part[0] == "R" or real.level.tolist() == sorted(real.level.tolist())))
    d0 = R.plant_frame(0)
    X0, y0, m0 = e.x_s(d0[list(R.X_COLS)].to_numpy(float)), e.y_s(d0["NetRevenue"].to_numpy(float)), d0["CustomerLbd_min"].to_numpy(float)
    real, art = S.make(S.MODE0, SEED, None, True), S.make(S.MODE0, SEED + 1, None, False)
    g = np.random.default_rng([520, 2]).standard_normal(1200)
    f = np.array([pair_by_pair(e.net, X0[[i]], [e.theta_s(m0[i])])[0, 0] for i in range(0, 1200, 40)])
    ok("mode 0: the 1,200 rows in order, 60 batches of 20, one segment, no boundary; a batch's theta is the mean of its rows'", len(real.batches) == 60
       and real.segments == [(0, 60)] and same(np.concatenate([b["x"] for b in real.batches]), X0) and same(np.concatenate([b["y"] for b in real.batches]), y0)
       and near(real.theta, m0.reshape(60, 20).mean(1), 1e-9) and set(S.queries(real)["visit"]) == {0} and set(real.level) == {0}
       and S.queries(real)["n"].tolist() == list(range(1, 61)))
    ok("... in development A's curve at every row's own theta + 0.10 e", near(np.concatenate([b["y"] for b in art.batches])[::40], f + 0.10 * g[::40], 1e-6)
       and same(np.concatenate([b["x"] for b in art.batches]), X0) and same(art.theta, real.theta))
    for part in S.CORRECTED:
        st = S.make(part, SEED, SPLIT, False)
        probs, rec = S.corrections(st)
        used, own = {i for b in st.batches for i in b["rows"]}, R.v55_rows(SEED, SPLIT)
        good = []
        for v, levels in (("V15", (20, 25, 30)), ("V20", (15, 25, 30)), ("V25", (15, 20, 30)), ("V30", (15, 20, 25)), ("Vall", (15, 20, 25, 30))):
            rows = np.sort(np.concatenate([own[k // 5 - 1][0] for k in levels]))
            res = R.emu_response(SPLIT, X, e.theta_s(minutes))[rows] - np.array([e.y_sim(X[[i]], [e.theta_s(minutes[i])])[0, 0] for i in rows])
            w = R.v57_estimate(res, minutes[rows])
            good.append(near([probs[v].corr_a, rec[v]["b"], rec[v]["tau"]], [w["a"], w["b"], w["tau"]], 1e-6) and rec[v]["a"] == probs[v].corr_a and w["b"] != 0
                        and probs[v].corr_form == "v57" and tuple(rec[v]["levels"]) == levels and rec[v]["N"] == len(rows) and not used & {*rows.tolist()})
        ok(f"B on {part}: five versions, each with v5.7's estimate from the split's calibration rows of its levels under the stream's kind of responses", all(good))
        asked = []
        with patched((R, "emu_corr", lambda *a, **k: (asked.append((*a, *k.values())), (0.5, dict(a=0.5, b=0, tau=0, N=1, levels=[], rows=[179])))[1])):
            q = S.corrections(S.make(part, SEED, SPLIT, True))[0]
        ok("... asked for with the stream's seed and split, and with the plant's residuals for a stream of the plant's responses", asked == [
            (v, SEED, SPLIT, "real", "v57") for v in S.VERSIONS] and all(p.corr_a == 0.5 for p in q.values()))
        with patched((R, "emu_corr", lambda *a, **k: (0.5, dict(a=0.5, b=0, tau=0, N=1, levels=[], rows=[st.batches[0]["rows"][0]])))):
            ok("... a calibration row in the stream stops the job", refused(lambda: S.corrections(st), "are missing or in the stream"))
    ok("... not defined for P20 and mode 0; every level is judged with a version that has not seen it", S.corrections(S.make("P20", SEED, SPLIT, False)) == ({}, {})
       == S.corrections(real) and S.PLAN == {5: "Vall", 10: "Vall", 15: "V15", 20: "V20", 25: "V25", 30: "V30"} and all(
           L_ not in R.EMU_CORR[v] for L_, v in S.PLAN.items()))
    ok("v5.12's seeds and splits are refused in any kind of run", all(refused(lambda: S.make(p, s, k, real), "kept for v5.12") for p in ("R4", "P20", S.MODE0)
       for s, k in ((1090, 900), (1092, 900), (9500, 500), (9500, 529)) for real in (True, False)))


# ------------------------------------------------------------------------------------------------ the filter
def v517(part: str) -> SimpleNamespace:
    """A stream of v5.17 (all 200 rows of a level, the plant's responses) in this package's form."""
    st = G.make(part, SEED, SPLIT)
    n = len(st.theta)
    segments = T.segments(st.changes, n)
    return SimpleNamespace(part=part, seed=SEED, split=SPLIT, real=True, batches=st.batches, segments=segments, theta=np.asarray(st.theta, float),
                           level=np.zeros(n, int), visits=[0] * len(segments))


def t_v517():
    """The arm with emulator A: v5.17's grid record of the same stream.  Nothing of an error is printed."""
    for part in ("R20", "P20", S.MODE0, "R4", "P4"):
        a, _ = F.record(v517(part), N.Emulators())
        rec = G.record(part, SEED, SPLIT, reps=0, arms=(), points=(1201,), conditions=G.CONDITIONS[part][:1])
        old, q, got = rec["grid"]["1201"], rec["queries"], a["stat"][0]
        num = lambda v: np.array([math.nan if x is None else float(x) for x in v])
        same_law = all(same(got[i, :, 0], num(old[law]["mean"])) and all(same(np.round(got[i, :, k], 6), num(old[law][n])) for k, n in ((1, "sd"), (2, "q025"), (3, "q975")))
                       for i, law in enumerate(("flat", "borrow")))
        ev = num(old["borrow"]["ev"])
        ok(f"{part}, {len(ev)} queries, the plant's responses, emulator A: means bit for bit v5.17's, sd and interval ends to the six decimals it kept, flat and "
           "borrowing; the log evidence, where the rule fires, the distances and the selection bit for bit", same_law and rec["part"] == part
           and same(np.where(np.isnan(ev), -np.inf, ev), a["ev"][0]) and a["fired"].tolist() == q["fired"] and a["win"].tolist() == q["win"] and a["k"].tolist() == q["k"]
           and same(num(q["d2"]), a["d2"]) and a["t"].tolist() == q["t"] and near(a["theta"], q["theta"], 0) and (a["fired"].any() or part == S.MODE0 or part[0] == "P"))
    st = S.make("R20", SEED, SPLIT, False)                                    # this package's geometry through v5.17's own classes
    sh = A.Shared(st.batches)
    rows, _ = A.run(sh, st.segments, dict(g=A.GridArm(sh, 1201)))
    a, _ = F.record(st, N.Emulators())
    ok("R20 on the 180 rows: the numbers of v5.17's classes called directly", all(a["stat"][0, 0, i, :4].tolist() == list(r["out"]["g"]["flat"])
       and a["stat"][0, 1, i, :4].tolist() == list(r["out"]["g"]["borrow"] or r["out"]["g"]["flat"]) and (r["out"]["g"]["ev"] is None) == (a["ev"][0, i] == -np.inf)
       and a["ev"][0, i] == (r["out"]["g"]["ev"] if r["sel"] else -np.inf) for i, r in enumerate(rows)) and a["fired"].sum() > 10)


def by_hand(st, curves: dict) -> dict:
    """The whole filter written once more, with plain matrices and from the definitions; curves {emulator: f(x, minutes) -> [points, inputs]}."""
    lo, hi, q, h = 1.0, 30.0, 0.05 * 29 / 3, 0.02
    x = np.linspace(lo, hi, 1201)
    w = np.r_[0.5, np.ones(1199), 0.5] / 1200
    Q = np.exp(-0.5 * ((x[None, :] - x[:, None]) / q) ** 2) * w
    Q = (1 - h) * Q / Q.sum(1, keepdims=True) + h * w
    mu, _ = C.curves(st.batches)                                               # the mean curves of A: v5.8's, for every emulator the same
    out = dict(stat=[], ev=[], s2=[], fired=[])
    choice, ents = {}, []
    for g, (tau, n) in enumerate(st.segments):                                 # the selection at n = 1 .. 6, then kept
        sel = None
        for i in range(n):
            if ents and i < 6:
                d2 = np.array([np.mean([np.mean((mu[a + j] - mu[tau + j]) ** 2) for j in range(i + 1)]) for a in ents])
                on = d2 <= 0.45 ** 2
                sel = None
                if on.any():
                    v = np.where(on, np.exp(-(i + 1) * (d2 - d2[on].min())), 0.0)
                    v = v / v.sum()
                    first = [k for k in np.argsort(-v, kind="stable")[:32] if v[k] >= 1e-4]
                    sel = [(ents[k], v[k] / v[first].sum()) for k in first]
            choice[tau + i] = sel
        ents = ents + list(range(tau, tau + n - 5))
    for f in curves.values():
        like, s2 = [], []
        for b in st.batches:
            sse = ((np.asarray(b["y"])[None] - f(b["x"], x)) ** 2).sum(1)
            s2.append(max(0.01, sse.min() / len(b["y"])))
            v = -0.5 * sse / s2[-1]
            like.append((np.exp(v - v.max()), v.max()))
        smooth, stat, ev = {}, [], []

        def go(p, a, b, c=0.0):                                                # filters p through the batches a .. b: (law, log Z)
            for t in range(a, b + 1):
                p = (p @ Q if t > a else p) * like[t][0]
                c += math.log(p.sum()) + like[t][1]
                p = p / p.sum()
            return p, c
        for tau, n in st.segments:
            for i in range(n):
                t = tau + i
                flat, zu = go(w, tau, t)
                law, e = flat, -math.inf
                if choice[t]:
                    hist = sum(a * smooth[k] for k, a in choice[t])
                    rec, zh = go(hist, tau, t)
                    e = zh - zu
                    r = 0.75 / (0.75 + 0.25 * math.exp(-e))                    # the mixture's share of the history after the data
                    law = r * rec + (1 - r) * flat
                stat.append([_summary(x, w, p, st.theta[t]) for p in (flat, law)])
                ev.append(e)
            alpha, beta = [], np.ones(1201)                                    # forward, then backward
            for i in range(n):
                alpha.append(go(w, tau, tau + i)[0])
            for i in range(n - 1, -1, -1):
                p = alpha[i] * beta
                smooth[tau + i] = p / p.sum()
                beta = Q @ (like[tau + i][0] * beta)
                beta = beta / beta.max()
        out["stat"].append(np.array(stat).transpose(1, 0, 2))
        out["ev"].append(ev)
        out["s2"].append(s2)
    return dict(stat=np.array(out["stat"]), ev=np.array(out["ev"]), s2=np.array(out["s2"]), fired=np.array([choice[t] is not None for t in range(len(st.batches))]),
                k=np.array([len(choice[t] or []) for t in range(len(st.batches))]))


def _summary(x, w, p, truth) -> list:
    """Mean, sd, 2.5 % and 97.5 % points and P(theta <= truth): the last three from the density p / w, linear between the points."""
    f = p / w
    m = float(p @ x)
    d = x[1] - x[0]
    cells = d * (f[1:] + f[:-1]) / 2
    C_ = np.r_[0.0, np.cumsum(cells)] / cells.sum()

    def at(v):
        i = min(int((v - x[0]) / d), 1199)
        u = v - x[i]
        return C_[i] + (f[i] * u + (f[i + 1] - f[i]) * u * u / (2 * d)) / cells.sum()

    def inverse(c):
        a, b = 1.0, 30.0
        for _ in range(60):
            a, b = ((a + b) / 2, b) if at((a + b) / 2) < c else (a, (a + b) / 2)
        return a
    return [m, math.sqrt(p @ (x - m) ** 2), inverse(0.025), inverse(0.975), at(float(truth))]


def cut(st, segments: int, batches=None) -> SimpleNamespace:
    n = sum(v[1] for v in st.segments[:segments])
    out = copy.copy(st)
    out.batches, out.segments, out.theta, out.level, out.visits = st.batches[:n], st.segments[:segments], st.theta[:n], st.level[:n], st.visits[:segments]
    return out


def t_arms():
    """Every arm of a job against by_hand with its emulator evaluated on its own."""
    e, h = E(), lambda m: m / 20 * np.clip((m - 12) / 3, 0, 1)
    c, nine = nets()
    own = lambda net: (lambda x, m: _double(net, x, e.theta_s(m)))
    raw = lambda x: np.asarray(x) * e.xs.scale_ + e.xs.mean_

    def e_curve(x, m):
        f = np.array([L.features(raw(x), np.full(len(x), v)) for v in m])
        return np.mean([L.forward(n.weights, ((f - n.mean) / n.sd).reshape(-1, 9)).reshape(len(m), len(x)) for n in nine], axis=0)
    curves = dict(A=lambda x, m: e.y_sim(x, e.theta_s(m)))
    curves.update({f"B {v}": (lambda x, m, a=a: e.y_sim(x, e.theta_s(m)) + a * h(m)[:, None]) for v, a in AMPLITUDES.items()})
    curves.update({f"C {s}": own(n) for s, n in c.items()})
    curves.update(D=lambda x, m: np.mean([own(n)(x, m) for n in c.values()], axis=0), E=e_curve)
    for part, segments, names in (("R20", 8, list(curves)), ("R4", 7, ["A", f"C {NET + 1}", "D", "E"])):
        st = cut(S.make(part, SEED, SPLIT, False), segments)
        st.theta = st.theta - 0.1 * (np.arange(len(st.theta)) % 5)             # truths that move within a segment: only the PIT reads them
        emu = all_emulators(st)
        a, _ = F.record(st, emu)
        i = [emu.names.index(k) for k in names]
        want = by_hand(st, {k: curves[k] for k in names})
        off = np.abs(a["stat"][i] - want["stat"]).max((0, 1, 2))
        fired = want["fired"]
        ok(f"{part}, {segments} segments, {len(names)} emulators: which queries have a history and from how many entrances", same(a["fired"], fired) and same(a["k"], want["k"])
           and fired.sum() > 5 and (part == "R20" or (fired & (a["n"] > 6)).any()))
        ok("... noise variances, means, sds, interval ends (minutes) and PIT of both laws, and log Z(H) / Z(U), of every emulator = the filter written once more with "
           "plain matrices from the emulator's own curves and A's distances", near(a["s2"][i], want["s2"], 1e-7) and (off < [2e-5, 2e-5, 5e-5, 5e-5, 2e-5]).all()
           and near(a["ev"][i][:, fired], want["ev"][:, fired], 1e-4) and np.isneginf(a["ev"][:, ~fired]).all(), f"{off} {np.abs(a['ev'][i][:, fired] - want['ev'][:, fired]).max():.1g}")
        ok("... and the emulators differ in all of these", all(np.ptp(a["stat"][:, law, :, 0], axis=0).max() > 0.05 for law in (0, 1)) and np.ptp(a["ev"][:, fired], axis=0).max() > 0.1
           and np.ptp(a["s2"], axis=0).max() > 1e-4)


def _double(net, x, t) -> np.ndarray:
    t, x = np.asarray(t, float), np.asarray(x, float)
    return L.forward(net.weights, np.column_stack([np.tile(x, (len(t), 1)), np.repeat(t, len(x))])).reshape(len(t), len(x))


def t_blind():
    st = S.make("R20", SEED, SPLIT, False)
    c, nine = nets()
    probs = amplitudes(st)
    a, _ = F.record(st, N.Emulators(c, nine, probs))
    alone, _ = F.record(st, N.Emulators())
    ok("A in a job with all emulators = A alone, bit for bit", all(same(a[k][0], alone[k][0]) for k in ("stat", "ev", "s2")) and all(
        same(a[k], alone[k]) for k in ("fired", "win", "k", "d2", "t", "n", "seg", "visit", "level", "theta")))
    other = copy.copy(st)
    other.theta, other.level = st.theta[::-1] * 0.9 + 1.0, st.level * 0
    b, _ = F.record(other, N.Emulators(c, nine, probs))
    ok("other truths and levels: not one estimate, interval end, evidence, noise variance or selection moves; the PIT, and only it, does", same(
        a["stat"][..., :4], b["stat"][..., :4]) and all(same(a[k], b[k]) for k in ("ev", "s2", "fired", "win", "k", "d2")) and not near(a["stat"][..., 4], b["stat"][..., 4], 1e-3))
    new = {**c, NET: short(N.REFIT, NET + 5)._replace(seed=NET)}
    b, _ = F.record(st, N.Emulators(new, nine, probs))
    names = N.Emulators(c, nine, probs).names
    moved = [k for i, k in enumerate(names) if not same(a["stat"][i], b["stat"][i])]
    ok("another network in the place of one: its own arm and the mean of all move, no other arm and no retrieval", moved == [f"C {NET}", "D"] and all(
        same(a[k], b[k]) for k in ("fired", "win", "k", "d2")), str(moved))
    ok("one job = one stream: all emulators of a (part, stream seed, split) see the same rows", a["stat"].shape == (len(names), 2, 54, 5) and all(
        same(x["x"], y["x"]) and same(x["y"], y["y"]) for x, y in zip(st.batches, S.make("R20", SEED, SPLIT, False).batches)))


def t_real():
    """Refits never meet the plant's responses outside the study: shown with artificial responses that only call themselves real."""
    st = cut(S.make("R20", SEED, SPLIT, False), 1)
    st.real = True
    c, nine = nets()
    words = "only in the study, after the freeze"
    ok("refits on a stream marked real: refused without a freeze record and with a development run's", all(refused(lambda: F.record(st, emu, z), words)
       for emu in (N.Emulators(c), N.Emulators(nine=nine)) for z in (None, {}, dict(development=True), dict(development=None))))
    emu = N.Emulators(c)
    good = dict(development=False, name="freeze", networks={f"net_{s}": dict(sha256=hashlib.sha256(n.content()).hexdigest()) for s, n in c.items()})
    k, one = f"net_{NET}", dict(sha256="0" * 64)
    less = {a: v for a, v in good["networks"].items() if a != k}
    ok("... refused with a study's manifest, without the networks, with another network, one less or one more", all(refused(lambda: F.record(st, emu, z), words) for z in (
        dict(development=False), dict(good, name="manifest"), {**good, "networks": None}, dict(good, networks={**good["networks"], k: one}), dict(good, networks=less),
        dict(good, networks={**good["networks"], "net_1": one}), dict(good, development=True))))
    ok("... accepted with the freeze record of these networks; A needs none", F.record(st, emu, good)[0]["stat"].shape[0] == 5 and F.record(st, N.Emulators())[0]["s2"].shape == (1, 6))
    W, b = c[NET].weights[-1]
    st.real, broken = False, c[NET]._replace(weights=(*c[NET].weights[:-1], (W, b * np.nan)))
    ok("a network that gives no number stops the job", refused(lambda: F.record(st, N.Emulators({NET: broken})), "not finite"))


def t_pit():
    g = A.grid_of(C.context().prob, 1201)
    r, worst = np.random.default_rng([520, 9, 3]), 0.0
    for k in range(60):
        a = np.log(r.gamma(0.3 + k % 3, size=1201) + 1e-12) - 0.5 * ((g.x - r.uniform(g.x[0], g.x[-1])) / r.uniform(0.01, 1)) ** 2 + g.U
        lo, mid, hi = A.E.ends(g, a, (0.025, 0.5, 0.975))
        worst = max(worst, abs(F.below(g, a, lo) - 0.025), abs(F.below(g, a, mid) - 0.5), abs(F.below(g, a, hi) - 0.975))
    ok("PIT: the inverse of the interval ends on 60 rough laws", worst < 1e-9, f"{worst:.1g}")
    x = np.linspace(g.x[0], g.x[-1], 77)
    ok("... of the uniform law (theta - 1) / 29; 0 and 1 at the ends of the box and beyond", near([F.below(g, g.U, v) for v in x], np.linspace(0, 1, 77), 1e-12)
       and [F.below(g, g.U, v) for v in (g.x[0] - 1, g.x[-1] + 1)] == [0.0, 1.0])


# ------------------------------------------------------------------------------------------------ scores and readings, by loops
CUT = math.log(1 / 3)
LEVEL_OF_B = {5: "Vall", 10: "Vall", 15: "V15", 20: "V20", 25: "V25", 30: "V30"}
mean = lambda v: sum(v) / len(v) if len(v) else math.nan


def made_run(names, seed: int, moving: bool = False) -> dict:
    """The arrays of a run with made-up numbers around the truth: segments longer and shorter than six, levels that come back."""
    g = np.random.default_rng([520, 9, 4, seed])
    order = [0] if moving else [5, 30, 15, 5, 20, 10, 25, 30, 15]
    length = [12] if moving else [int(v) for v in g.integers(3, 10, len(order))]
    q = dict(seg=[], visit=[], t=[], n=[], level=[], theta=[])
    for i, (level, k) in enumerate(zip(order, length)):
        for n in range(1, k + 1):
            for key, v in dict(seg=i, visit=0 if i == 0 else 2 if level in order[:i] else 1, t=len(q["t"]), n=n, level=level,
                               theta=float(level) if level else float(g.uniform(3, 27))).items():
                q[key].append(v)
    q = {k: np.array(v) for k, v in q.items()}
    T_ = len(q["t"])
    fired = (g.random(T_) < 0.7) & (q["seg"] > 0)
    est = q["theta"] + g.normal(0, 1.0, (len(names), 2, T_))
    sd = g.uniform(0.2, 1.0, est.shape)
    lo, hi = np.maximum(est - 1.7 * sd, 1.0), np.minimum(est + 1.7 * sd, 30.0)
    stat = np.stack([est, sd, lo, hi, g.random(est.shape)], -1)
    stat[:, 1][:, ~fired] = stat[:, 0][:, ~fired]
    ev = np.where(fired, g.normal(CUT, 1.0, (len(names), T_)), -np.inf)
    ev[0, np.flatnonzero(fired)[:3]] = CUT                                     # exactly at the cut: not above it
    return dict(q, fired=fired, win=fired * 3, k=fired * 2, d2=np.zeros(T_), stat=stat, ev=ev, s2=np.ones((len(names), T_)) * 0.01)


def laws_by_loops(names, a) -> dict:
    out = {}
    for i, name in enumerate(names):
        z, kept = [], {}
        for t in range(len(a["n"])):
            if a["n"][t] <= 6:
                kept[a["seg"][t]] = bool(a["fired"][t]) and a["ev"][i][t] > CUT
            z.append(a["stat"][i][1 if kept[a["seg"][t]] else 0][t])
        out[name] = dict(flat=list(a["stat"][i][0]), veto=z)
    if "B V15" in names:
        out["B"] = {law: [out["B " + LEVEL_OF_B[a["level"][t]]][law][t] for t in range(len(a["n"]))] for law in ("flat", "veto")}
        out = {k: v for k, v in out.items() if k[:2] != "B "}
    return out


def score_by_loops(a, z, without=()) -> dict:
    rows = [(a["theta"][t], a["n"][t], a["level"][t], a["visit"][t], *z[t]) for t in range(len(z)) if a["level"][t] not in without]
    hit = lambda r: r[6] - 1e-9 <= r[0] <= r[7] + 1e-9
    iv = lambda r: r[7] - r[6] + 40 * (max(r[6] - r[0], 0) + max(r[0] - r[7], 0))
    rms = lambda v: math.sqrt(mean([q * q for q in v])) if v else math.nan
    inside = [r for r in rows if 5 <= r[0] <= 25]
    out = dict(rmse=rms([r[4] - r[0] for r in rows]), coverage=mean([hit(r) for r in inside]), width=mean([r[7] - r[6] for r in inside]), score=mean([iv(r) for r in inside]),
               pit=mean([r[8] for r in inside]), first=mean([abs(r[4] - r[0]) for r in rows if r[1] <= 3 and r[3] == 1]),
               rev=mean([abs(r[4] - r[0]) for r in rows if r[1] <= 3 and r[3] == 2]))
    out.update({"coverage early": mean([hit(r) for r in inside if r[1] <= 3]), "coverage late": mean([hit(r) for r in inside if r[1] > 3]), "score all": mean([iv(r) for r in rows]),
                "pit low": mean([r[8] < 0.1 for r in inside]), "pit high": mean([r[8] > 0.9 for r in inside])})
    for v in (5, 10, 15, 20, 25, 30):
        at = [r for r in rows if r[2] == v]
        out.update({f"rmse {v}": rms([r[4] - r[0] for r in at]), f"bias {v}": mean([r[4] - r[0] for r in at]), f"coverage {v}": mean([hit(r) for r in at])})
    return out


close = lambda a, b, tol=1e-9: (math.isnan(a) and math.isnan(b)) or abs(a - b) <= tol


def t_scores():
    names = ["A", *(f"B {v}" for v in S.VERSIONS), "C 1", "C 2", "D", "E"]
    bad, held, seen = [], 0, set()
    for seed in range(12):
        a = made_run(names, seed, moving=seed % 4 == 3)
        who = names if seed % 4 != 3 else [n for n in names if n[0] != "B"]
        a = dict(a, stat=a["stat"][[names.index(n) for n in who]], ev=a["ev"][[names.index(n) for n in who]])
        got, want = SC.laws(who, a), laws_by_loops(who, a)
        bad += [seed] * (set(got) != set(want) or any(not same(got[k][i], want[k][law]) for k in want for i, law in enumerate(("flat", "veto"))))
        held += sum(not same(got[k][0], got[k][1]) for k in got)
        for without in ((), (30,)):
            for k in want:
                for i, law in enumerate(("flat", "veto")):
                    s, w = SC.score(a, got[k][i], ~np.isin(a["level"], without)), score_by_loops(a, want[k][law], without)
                    bad += [(seed, k, law, q) for q in w if not close(s[q], w[q])] + [(seed, "names")] * (set(s) != set(w))
                    seen |= {q for q in w if not math.isnan(w[q])}
    ok("12 made-up runs: the veto (own evidence above log 1/3 where the rule fires, decided at n = 1 .. 6, then kept), B put together level by level, every score, also "
       "without 30 min, by loops", not bad and held > 40 and len(seen) == 12 + 18, str(bad[:4]))
    z = np.array([[10.0, 1, 9.0, 11.0, 0.5]] * 3)
    a = dict(theta=np.array([9.0 - 5e-10, 11.0 + 2e-9, 30.0]), n=np.array([1, 4, 1]), level=np.array([10, 10, 30]), visit=np.array([1, 1, 1]))
    s = SC.score(a, z, np.ones(3, bool))
    ok("... a truth on an interval end is covered (to 1e-9); 30 min counts in the RMSE, not in the coverage", s["coverage"] == 0.5 and near(s["score"], 2 + 40 * 1e-9, 1e-7)
       and near(s["rmse"], math.sqrt((1 + 1 + 400) / 3), 1e-6) and math.isnan(s["rev"]) and near(s["first"], (1 + 20) / 2, 1e-6))


def made_table(seeds, g, change=None) -> dict:
    """Averages that meet every condition, spread over three stream seeds and ten splits (and over the networks) with noise that averages to zero.
    change {(kind, part, law, score): value}, kind A or C, or one network C <seed>."""
    base = {"rmse": (1.0, .80), "coverage": (.95, .94), "width": (2.0, 1.9), "score": (2.5, 2.4), "pit": (.5, .5), "first": (1.0, 1.0), "rev": (1.0, .9), "coverage early": (.9, .9),
            "coverage late": (.96, .96), "score all": (3.0, 3.0), "pit low": (.1, .1), "pit high": (.1, .1)}
    for v in S.LEVELS:
        base.update({f"rmse {v}": (.5, .45), f"bias {v}": (-.1, .1), f"coverage {v}": (.95, .94) if v < 30 else (0., 0.)})
    out, zero = {}, lambda size: (lambda v: v - v.mean())(g.normal(0, .02, size))
    for who in ("A", "B", *(f"C {s}" for s in seeds), "D", "E"):
        for part in (*S.STREAMS, S.MODE0):
            if who == "B" and part in ("P20", S.MODE0):
                continue
            for law in ("flat", "veto"):
                for what, v in base.items():
                    v = v[who[0] in "CDE"]
                    if law == "veto" and what == "rev":
                        v = v - .3
                    for k in ((who[0], part, law, what), (who, part, law, what)):
                        v = (change or {}).get(k, v)
                    out[who, part, law, what] = np.full((3, 10), v) + zero((3, 10))
    return out


def by_loops(T_, seeds) -> list:
    """The conditions of the specification, in the order of the report: (reading, setting, value, op, limit, met)."""
    one = lambda who, *k: mean([mean(list(v)) for v in T_[(who, *k)]])
    c, a = (lambda *k: mean([one(f"C {s}", *k) for s in seeds])), (lambda *k: one("A", *k))
    out, laws = [], ("flat", "veto")
    le = lambda r, where, v, limit: out.append((r, where, v, "<=", limit, v <= limit + 1e-9))
    ge = lambda r, where, v, limit: out.append((r, where, v, ">=", limit, v >= limit - 1e-9))
    streams = ("R4", "R20", "P4", "P20")
    for p in streams:
        for law in laws:
            le("1", f"{p} {law}", c(p, law, "rmse") / a(p, law, "rmse"), .95)
            for v in (5, 10):
                le("1", f"{p} {law}", c(p, law, f"rmse {v}") - a(p, law, f"rmse {v}"), .05)
    le("1", "mode 0", c("mode0", "flat", "rmse") / a("mode0", "flat", "rmse"), 1.05)
    eight = lambda who: mean([one(who, p, law, "rmse") for p in streams for law in laws])
    ge("1", "all eight", sum(eight(f"C {s}") < eight("A") for s in seeds), next(k for k in range(len(seeds) + 1) if 5 * k >= 4 * len(seeds)))
    for p in streams:
        for law in laws:
            ge("2", f"{p} {law}", c(p, law, "coverage"), .90)
            le("2", f"{p} {law}", a(p, law, "coverage") - c(p, law, "coverage"), .02)
            for v in (5, 10, 15, 20, 25):
                le("2", f"{p} {law}", a(p, law, f"coverage {v}") - c(p, law, f"coverage {v}"), .05)
            le("2", f"{p} {law}", c(p, law, "score") - a(p, law, "score"), 0)
    for p in streams:
        le("3", p, c(p, "veto", "first") / c(p, "flat", "first"), 1.02)
    for p in ("R4", "R20"):
        ref = a(p, "flat", "rev") - a(p, "veto", "rev")
        ge("4", p, c(p, "flat", "rev") - c(p, "veto", "rev"), 2 / 3 * ref if ref > 0 else ref * 0)
    return out


def agree(r: dict, want: list) -> bool:
    got = r["conditions"]
    met = {k: all(w[5] for w in want if w[0] == k) for k in "1234"}
    return len(got) == len(want) and all((c["reading"], c["setting"], c["op"], c["met"]) == (w[0], w[1], w[3], w[5]) and close(c["value"], w[2]) and close(c["limit"], w[4])
                                         for c, w in zip(got, want)) and r["met"] == met and r["passed"] == all(met.values()) \
        and r["failed"] == [k for k in "1234" if not met[k]] and (r["missed"], r["asked"]) == (sum(not w[5] for w in want), len(want))


def knob(i: int, w: tuple, eps: float, seeds) -> dict:
    """What to change in made_table so that condition i alone sits eps beyond (eps > 0) or inside its limit."""
    r, where, _, op, limit, _ = w
    p, law = (where.split() + [None])[:2]
    if r == "3":
        return {("C", p, "veto", "first"): 1.02 + eps}
    if r == "4":
        return {("C", p, "veto", "rev"): .9 - (limit - eps)}
    if where == "mode 0":
        return {("C", "mode0", "flat", "rmse"): 1.05 + eps}
    if where == "all eight":                                                   # four networks no better than A: 16 are left; five: 15
        return {(f"C {s}", q, l, "rmse"): 1.0 + 1e-6 for s in seeds[:4 + (eps > 0)] for q in S.STREAMS for l in ("flat", "veto")}
    if r == "1":
        what = ("rmse", "rmse 5", "rmse 10")[i % 3]
        return {("C", p, law, what): (.95 if what == "rmse" else .55) + eps}
    what = ("coverage", "lost", "coverage 5", "coverage 10", "coverage 15", "coverage 20", "coverage 25", "score")[(i - 26) % 8]
    if what == "coverage":
        return {("A", p, law, what): .91, ("C", p, law, what): .90 - eps}
    if what == "lost":
        return {("C", p, law, "coverage"): .93 - eps}
    return {("C", p, law, what): 2.5 + eps if what == "score" else .90 - eps}


def t_readings():
    seeds, g = list(range(1, 21)), np.random.default_rng([520, 9, 5])
    T_ = made_table(seeds, g)
    want = by_loops(T_, seeds)
    r = SC.readings(T_, seeds)
    count = {k: sum(w[0] == k for w in want) for k in "1234"}
    ok(f"a made-up table that meets everything: PASS; {len(want)} conditions ({count}) with the values and limits of loops over the specification's words", r["passed"] and agree(r, want)
       and count == {"1": 26, "2": 64, "3": 4, "4": 2} and r["failed"] == [])
    bad = []
    for i, w in enumerate(want):
        asked = seeds if w[1] == "all eight" else seeds[:3]
        for eps in (1e-6, -1e-6, 1e-10):                                       # beyond, inside, within the tolerance
            T_ = made_table(asked, g, knob(i, w, eps, asked))
            r, ref = SC.readings(T_, asked), by_loops(T_, asked)
            missed = [j for j, c in enumerate(r["conditions"]) if not c["met"]]
            good = missed == [i] and not r["passed"] and r["failed"] == [w[0]] if eps == 1e-6 else missed == [] and r["passed"]
            bad += [(i, w[1], eps, missed)] * (not good or not agree(r, ref)) if where_exact(w, eps) else []
    ok("every condition alone just beyond its limit: it alone is missed, its reading fails, the verdict is FAIL; just inside or within 1e-9: PASS", not bad, str(bad[:3]))
    for change, limit in (({("A", "R4", "veto", "rev"): 1.0, ("C", "R4", "veto", "rev"): .9}, 0.0), ({("A", "R4", "veto", "rev"): 1.2, ("C", "R4", "veto", "rev"): .9 + 1e-6}, 0.0),
                          ({("A", "R4", "veto", "rev"): .4, ("C", "R4", "veto", "rev"): .5}, .4)):
        T_ = made_table(seeds, g, change)
        c = next(c for c in SC.readings(T_, seeds)["conditions"] if c["reading"] == "4")
        ok(f"the revisit gain where A's is {1 - change['A', 'R4', 'veto', 'rev']:+.1f}: asked is {limit:.1f}", near(c["limit"], limit, 1e-9) and agree(SC.readings(T_, seeds), by_loops(T_, seeds)))
    T_ = made_table(seeds, g)
    T_["C 7", "P4", "veto", "coverage"][1, 3] = math.nan
    r = SC.readings(T_, seeds)
    ok("a value that is no number fails", [c["setting"] for c in r["conditions"] if not c["met"]] == ["P4 veto"] * 2 and not r["passed"])
    ok("16 of 20 are the smallest number that is at least 80 %: of 19 it is 16, of 1 it is 1", [SC.needed(n) for n in (20, 19, 10, 5, 3, 2, 1)] == [16, 16, 8, 4, 3, 2, 1])
    seen, bad = set(), 0
    for k in range(30):                                                        # everything moves, near the limits
        few = seeds[:20 if k < 2 else (5, 2)[k % 2]]
        T_ = made_table(few, g, {(w, p, law, q): v + g.normal(0, s) for w, m in (("A", 0), ("C", 1)) for p in (*S.STREAMS, S.MODE0) for law in ("flat", "veto") for q, v, s in (
            ("rmse", (1, .93)[m], .02), ("rmse 5", (.5, .54)[m], .02), ("rmse 10", (.5, .54)[m], .02), ("coverage", (.93, .915)[m], .01), ("score", (2.5, 2.49)[m], .02),
            ("first", 1.0, .02), ("rev", (1.0, .9)[m] - .3 * (law == "veto"), .05), *((f"coverage {v}", (.93, .89)[m], .02) for v in (5, 10, 15, 20, 25)))})
        for s in few:                                                          # networks that differ
            for p in S.STREAMS:
                T_[f"C {s}", p, "flat", "rmse"] += g.normal(0, .15)
                for law in ("flat", "veto"):
                    T_[f"C {s}", p, law, "first"] += g.normal(0, .1)
        r = SC.readings(T_, few)
        bad += not agree(r, by_loops(T_, few))
        seen |= {(i, c["met"]) for i, c in enumerate(r["conditions"])}
        sp = SC.spread(T_, few)
        bad += any(not agree(sp["alone"][s], by_loops(T_, [s])) or not agree(sp["left_out"][s], by_loops(T_, [q for q in few if q != s])) for s in few)
        rows = [[w[2] for w in by_loops(T_, [s])] for s in few]
        for i, e in enumerate(sp["each"]):
            v = [q[i] for q in rows]
            m = mean(v)
            bad += not (close(e["mean"], m) and close(e["sd"], math.sqrt(sum((q - m) ** 2 for q in v) / (len(v) - 1)), 1e-8) and close(e["low"], min(v)) and close(e["high"], max(v))
                        and e["met"] == sum(by_loops(T_, [s])[i][5] for s in few))
        b = SC.better(T_, few)
        one = lambda who, p, law: mean([mean(list(v)) for v in T_[who, p, law, "rmse"]])
        for s in few:
            wins = [one(f"C {s}", p, law) - one("A", p, law) for p in S.STREAMS for law in ("flat", "veto")]
            bad += (b[s]["average"], b[s]["separately"]) != (mean(wins) < 0, sum(w < 0 for w in wins))
    ok(f"30 random tables of 20, 5 and 2 networks: conditions, readings and verdict of all networks, of each alone and with each left out; mean, sd, range and number of networks "
       "that meet a condition; the networks better than A on average and in each of the eight, by loops", not bad and len(seen) > 150, f"{bad} {len(seen)}")
    ok("one network has no verdict without itself", SC.spread(made_table([4], g), [4])["left_out"] == {})


def where_exact(w, eps) -> bool:
    return not (w[1] == "all eight" and eps == 1e-10)                          # a count has no tolerance to sit in


def t_aggregate():
    """From runs to values: splits, stream seeds, training seeds, then ratios; unequal on purpose."""
    names, runs = ["A", *(f"B {v}" for v in S.VERSIONS), "C 1", "C 2", "C 3", "D", "E"], {}
    who = {p: names if p in S.CORRECTED else [n for n in names if n[0] != "B"] for p in (*S.STREAMS, S.MODE0)}
    for i, (p, s, k) in enumerate([*((p, s, 10 * s + k) for p in S.STREAMS for s in (2, 1) for k in (2, 0, 1)), (S.MODE0, 1, None)]):
        a = made_run(names, 100 + i, moving=p == S.MODE0)
        on = [names.index(n) for n in who[p]]
        runs[p, s, k] = who[p], dict(a, stat=a["stat"][on], ev=a["ev"][on])
    bad, n = [], 0
    for without in ((), (30,)):
        T_ = SC.table(dict(sorted(runs.items(), key=lambda v: str(v[0])[::-1])), without)
        for p in who:
            each = {k: (laws_by_loops(*v), v[1]) for k, v in runs.items() if k[0] == p}
            for a in ("A", "B", "C", "D", "E"):
                if a == "B" and p not in S.CORRECTED:
                    bad += [p] * (not math.isnan(SC.value(T_, "B", p, "flat", "rmse")))
                    continue
                for law in ("flat", "veto"):
                    for what in ("rmse", "coverage", "score", "first", "rev", "bias 15", "rmse 5", "pit", "coverage early"):
                        nets_ = [mean([mean([score_by_loops(each[k][1], each[k][0][q][law], without)[what] for k in each if k[1] == s]) for s in sorted({k[1] for k in each})])
                                 for q in (["C 1", "C 2", "C 3"] if a == "C" else [a])]
                        got = SC.value(T_, [1, 2, 3] if a == "C" else a, p, law, what)
                        bad += [(p, a, law, what)] * (not close(got, mean(nets_)))
                        n += 1
    ok(f"{n} values from 25 made-up runs: every run scored, splits averaged within a stream seed, then stream seeds, then training seeds, by loops, whatever the order of the runs", not bad,
       str(bad[:3]))
    T_ = SC.table(runs)
    c = {(c["setting"], c["what"]): c["value"] for c in SC.conditions(T_, [1, 2, 3])}
    v = lambda a, law, w: SC.value(T_, a, "R4", law, w)
    per = np.mean([v([s], "flat", "rmse") / v("A", "flat", "rmse") for s in (1, 2, 3)]), np.mean(T_["C 1", "R4", "veto", "first"] / T_["C 1", "R4", "flat", "first"])
    ok("... ratios last: of the averages, not averages of ratios", near(c["R4", "early first-visit MAE of C, veto / flat"], v([1, 2, 3], "veto", "first") / v([1, 2, 3], "flat", "first"), 1e-12)
       and near(c["R4 flat", "RMSE, C / A"], v([1, 2, 3], "flat", "rmse") / v("A", "flat", "rmse"), 1e-12) and abs(per[1] - v([1], "veto", "first") / v([1], "flat", "first")) > 1e-4)
    ok("... one stream seed with fewer splits is refused", refused(lambda: SC.table({k: q for k, q in runs.items() if k != ("R4", 1, 11)}), "equally many splits"))


# ------------------------------------------------------------------------------------------------ the report
def tables(md: str) -> list:
    """[(the heading above, [row as {column: cell}])] of every table."""
    out, head, on = [], "", None
    for line in md.splitlines():
        if line.startswith("#"):
            head = line.lstrip("# ")
        if not line.startswith("|"):
            on = None
        elif on is None:
            on = [v.strip() for v in line.strip("|").split("|")]
            out.append((head, []))
        elif not line.startswith("|---"):
            out[-1][1].append(dict(zip(on, [v.strip() for v in line.strip("|").split("|")])))
    return out


def made_report(T_, T30, seeds, development: bool = False) -> tuple:
    r = RUN.results(dict(all=T_, no30=T30), seeds)
    d = dict(residual={f"{a}-{b}": .01 for a, b in N.BANDS}, rmse={f"{a}-{b}": .1 for a, b in N.BANDS}, rmse_box=.1, moved={f"{a}-{b}": .2 for a, b in N.MOVED})
    r["simulator"] = [("A, the file in use", d, None), *((f"C {s}", d, dict(epochs=90, best_epoch=60, validation_mse=.01)) for s in seeds)]
    m = dict(development=development, commit="c" * 40, key="k" * 64, versions=dict(python="3", torch="2"), spec=dict(file=RUN.SPEC, sha256="s" * 64), data=dict(x="d" * 64),
             seeds=dict(refits=seeds, nine=[31, 32], streams=[7, 8, 9], splits=[[70, 71], [80, 81], [90, 91]]))
    return r, P.report(r, m, dict(sha256="f" * 12, networks=len(seeds) + 2))


def t_report():
    seeds, g, f4, sg = list(range(1, 21)), np.random.default_rng([520, 9, 6]), "{:.4f}".format, "{:+.4f}".format
    for what, change, readings, words in (
            ("everything met", {}, [], "**PASS: all four readings hold for C, the 20 ordinary refits, against A"),
            ("one reading missed", {("C", "P4", "veto", "first"): 1.05}, ["3"], "**FAIL: reading 3 (first visits not harmed by the memory) of four does not hold"),
            ("three missed", {("C", "R4", "flat", "rmse"): 1.2, ("C", "P20", "veto", "coverage"): .8, ("C", "R20", "veto", "rev"): .85,
                              **{("A", p, "veto", "first"): .9 for p in S.STREAMS}, ("C 3", "P4", "flat", "rmse 5"): 3.0}, ["1", "2", "4"],
             "**FAIL: readings 1 (theta error), 2 (honest intervals), 4 (the memory's gain at revisits kept) of four do not hold")):
        T_, T30 = made_table(seeds, g, change), made_table(seeds, g, {**change, ("C", "R4", "flat", "rmse"): .5})
        for (who, p, law, q), v in list(T_.items()):                           # the networks differ
            if who == "C 5" and q == "rmse":
                T_[who, p, law, q] = v + .5
        r, text = made_report(T_, T30, seeds)
        line, want, want30 = text.split("\n"), by_loops(T_, seeds), by_loops(T30, seeds)
        ok(f"{what}: the report begins with the verdict, which names the readings that fail, says what the specification says it means and that v5.12 stays", line[0].startswith("# v5.20")
           and line[2].startswith(words) and ("largely from one badly fitted file" in line[2] and "no independent physical replication" in line[2]) == (not readings)
           and ("The joint claim is not established" in line[2] and "does not show that the emulator is irrelevant" in line[2]) == bool(readings)
           and ("Reading 1 holds: exploratory evidence" in line[2]) == (bool(readings) and "1" not in readings)
           and next(v for v in line if v.startswith("Missed: ")).count(", excess ") == sum(not w[5] for w in want) and "v5.12 is not changed by either outcome" in line[2] and "DEVELOPMENT" not in text)
        t = tables(text)
        first, every = t[0][1], t[1][1]
        ok("... the four readings with the number of their conditions, of the missed ones and yes or no", [(v["reading"], v["conditions"], v["missed"], v["holds"]) for v in first] == [
            (k, str(sum(w[0] == k for w in want)), str(sum(w[0] == k and not w[5] for w in want)), "no" if k in readings else "yes") for k in "1234"])
        num = lambda v, w: str(int(w)) if v["setting"] == "all eight" else {f4(w), sg(w)} & {v["value"]} and v["value"]
        alone = [by_loops(T_, [s]) for s in seeds]
        bad = [i for i, (v, w, w30) in enumerate(zip(every, want, want30)) if not (
            v["value"] == num(v, w[2]) and v["holds"] == ("yes" if w[5] else "no") and v["limit"].split()[0] == w[3] and abs(float(v["limit"].split()[1]) - w[4]) < 5.1e-5
            and v["networks that meet it alone"] == str(sum(a[i][5] for a in alone)) and abs(float(v["smallest"]) - min(a[i][2] for a in alone)) < 5.1e-5
            and abs(float(v["largest"]) - max(a[i][2] for a in alone)) < 5.1e-5 and abs(float(v["sd over C's networks"]) - np.std([a[i][2] for a in alone], ddof=1)) < 5.1e-5
            and abs(float(v["value without 30 min"]) - w30[2]) < 5.1e-5)]
        ok("... every condition with value, limit, yes or no, the sd, range and number of single networks that meet it, and its value without 30 min", len(every) == 96 and not bad, str(bad[:3]))
    named = {h: v for h, v in t}
    net, out = named["Every training seed alone"], named["The verdict with every training seed left out"]
    ok("... every training seed's readings, the one that is worse shown as such", [v["training seed"] for v in net] == [str(s) for s in seeds] and all(
        v["lower than A averaged over the eight"] == ("no" if v["training seed"] == "5" else "yes") and v["RMSE / A's, P4 veto"] == f"{by_loops(T_, [int(v['training seed'])])[9][2]:.3f}"
        and v["all four"] == ("yes" if all(w[5] for w in by_loops(T_, [int(v["training seed"])])) else "no") for v in net) and net[4]["lower separately in"] == "0 of 8"
        and "19 networks have a lower RMSE than A" in text)
    ok("... the verdict with every training seed left out, and which conditions turn", [v["left out"] for v in out] == [str(s) for s in seeds] and all(
        v["verdict"] == ("PASS" if all(w[5] for w in by_loops(T_, [q for q in seeds if q != int(v["left out"])])) else "FAIL") for v in out)
       and all(sum(a[5] != b[5] for a, b in zip(want, by_loops(T_, [q for q in seeds if q != int(v["left out"])]))) == (0 if v["conditions that turn"] == "-" else len(
           v["conditions that turn"].split(";"))) for v in out) and "asked of 16 of the 19 networks left" in text)
    one = lambda who, *k: mean([mean(list(v)) for v in T_[(who, *k)]])
    is_ = lambda cell, v, tol=5.1e-5: abs(float(cell) - v) < tol                # rounding of the last digit
    val = lambda a, *k: mean([one(f"C {s}", *k) for s in seeds]) if a == "C" else one(a, *k)
    rm = named["RMSE"]
    ok("... RMSE of A to E per stream and rule and their ratios to A, B not defined for P20 and mode 0", [v[""] for v in rm] == [*(f"{p} {l}" for p in S.STREAMS for l in ("flat", "veto")), "mode 0"]
       and all(v[a] == ("-" if a == "B" and (v[""].startswith("P20") or v[""] == "mode 0") else f4(val(a, *(v[""].split() if v[""] != "mode 0" else ("mode0", "flat")), "rmse")))
               for v in rm for a in "ABCDE") and rm[0]["C / A"] == f"{val('C', 'R4', 'flat', 'rmse') / val('A', 'R4', 'flat', 'rmse'):.3f}")
    bias, iv, mem = named["Mean signed error by level"], named["Intervals and PIT at 5-25 min"], next(v for h, v in t if h.startswith("Early batches"))
    ok("... signed errors by level; coverage early and late, width, interval score, PIT; first-visit ratio and excess, revisit gain, for every emulator", len(bias) == 8 * 5 - 2 and len(iv) == 9 * 5 - 3
       and len(mem) == 4 * 5 - 1 and all(is_(v["25 min"], val(v["emulator"], *v[""].split(), "bias 25")) for v in bias) and all(
           is_(v[c], val(v["emulator"], *(v[""].split() if v[""] != "mode 0" else ("mode0", "flat")), q)) for v in iv for c, q in (
               ("coverage", "coverage"), ("early (n <= 3)", "coverage early"), ("late", "coverage late"), ("width, min", "width"), ("interval score", "score"), ("mean PIT", "pit"), ("PIT < 0.1", "pit low")))
       and all(is_(v["excess (veto - flat)"], val(v["emulator"], v[""], "veto", "first") - val(v["emulator"], v[""], "flat", "first"))
               and is_(v["gain (flat - veto)"], val(v["emulator"], v[""], "flat", "rev") - val(v["emulator"], v[""], "veto", "rev"))
               and is_(v["veto / flat"], val(v["emulator"], v[""], "veto", "first") / val(v["emulator"], v[""], "flat", "first"), 5.1e-4) for v in mem))
    n30 = [v for h, v in t if h == "Without 30 min"]
    ok("... the same without 30 min; every condition for every network at the end; every table whole; seeds, commit, versions, digests", n30[0][0]["C"] == f4(.5) and len(n30) == 2 and len(t[-1][1]) == 96
       and all((c[str(s)].endswith("!")) == (not a[i][5]) for i, c in enumerate(t[-1][1]) for s, a in zip(seeds, alone)) and whole(text)
       and all(w in text for w in ("C 1, 2, 3", "E 31, 32", "7, 8, 9", "70, 71, 80, 81, 90, 91", "c" * 40, "k" * 12, "f" * 12, "torch 2", "s" * 12, "the plant's")))
    broken = made_table(seeds, g)
    broken["C 5", "R4", "flat", "coverage 20"][1, 3] = np.nan
    ok("a condition without a number is no verdict: refused, which one is said", stops(lambda: RUN.numbers(r["main"])) == "" and stops(
        lambda: RUN.numbers(RUN.results(dict(all=broken, no30=broken), seeds)["main"])) == "recall_refit: no number, so no verdict: R4 flat, coverage at 20 min, A - C")
    cut_ = lambda f: dict(r["main"], conditions=f(r["main"]["conditions"]))
    ok("a condition that is missing, or stands there twice in the place of another, is no verdict", all("not the conditions of the specification" in stops(lambda: RUN.numbers(cut_(f)))
       for f in (lambda v: v[:-1], lambda v: v[1:], lambda v: [v[1], *v[1:]], lambda v: [*v, v[0]])))
    T16 = made_table(seeds, g)                           # exactly 16 networks better than A: without one of them the condition turns
    for s in (17, 18, 19, 20):
        for p in S.STREAMS:
            for law in ("flat", "veto"):
                T16[f"C {s}", p, law, "rmse"] = T16["A", p, law, "rmse"] + 1e-6
    x = made_report(T16, T16, seeds)[0]
    turns = {v["left out"]: v["conditions that turn"] for v in dict(tables(made_report(T16, T16, seeds)[1]))["The verdict with every training seed left out"]}
    ok("... the number of better networks is among the conditions that can turn", next(c["value"] for c in x["main"]["conditions"] if "networks" in c["what"]) == 16
       and all(("networks" in turns[str(s)]) == (s <= 16) for s in seeds), str(turns))
    dev = made_report(T_, T30, seeds, True)[1].split("\n")
    ok("a development run says in the title and before anything else that it says nothing about the refits", "artificial responses" in dev[0]
       and dev[2].startswith("**DEVELOPMENT RUN ON ARTIFICIAL RESPONSES, nothing about the plant or the refits.**") and "v5.12" not in dev[2])


# ------------------------------------------------------------------------------------------------ the specification, seeds and jobs
def t_spec():
    words = stops(RUN.precheck)
    ok("the constants of the code are the specification's", words == "", words)
    lim = lambda **k: (SC, "LIMITS", dict(SC.LIMITS, **k))
    other = [(RUN, "SEEDS", dict(RUN.SEEDS, refits=tuple(range(52000, 52019)))), (RUN, "SEEDS", dict(RUN.SEEDS, refits=(*range(52000, 52018), 52020, 52019))),
             (RUN, "SEEDS", dict(RUN.SEEDS, nine=tuple(range(52021, 52026)))), (RUN, "SEEDS", dict(RUN.SEEDS, streams=(3611, 3612, 3613))), (RUN, "SPLITS", 9), (RUN, "SPLIT_FROM", 810),
             (N, "SPLIT", 1), (N, "EPOCHS", 100), (L, "HIDDEN", (128, 64)), (F, "POINTS", 4801), (SC, "EARLY", 2), (SC, "INSIDE", (5, 30)), (SC, "PENALTY", 20.0), (SC, "LOW", (5, 15)),
             (SC, "LAWS", ("flat",)), (S, "STREAMS", ("R4", "R20", "P4")), (S, "NEVER", dict(seeds=(1090, 1091), splits=range(500, 530))), (DA, "N_TRAIN", 1500),
             *(lim(**{k: v}) for k, v in dict(rmse=.97, low=.1, mode0=1.1, networks=15 / 20, coverage=.85, lost=.03, lost_level=.1, score=.1, first=1.05, gain=.5).items())]
    bad = []
    for o in other:
        with patched(o):
            bad += [(o[1], str(o[2])[:70])] * (not refused(RUN.precheck, "the constants are not those"))
    ok(f"{len(other)} other constants in the code: every one refused", not bad, str(bad))
    with patched((RUN, "BUNDLE_SHA", "d66ba37b83c1")):
        ok("another weight file than the one consultation 42 names: no manifest, so no job", refused(lambda: RUN.basis({}, False), "is not the file in use"))
    text = (RUN.ROOT / RUN.SPEC).read_text(encoding="utf-8")
    edits = [("Twenty networks", "Ten networks"), ("200 epochs", "100 epochs"), ("52000-52019", "52000-52018"), ("1,600 rows", "1,500 rows"), ("random state 0", "random state 1"),
             ("52020-52024", "52020-52023"), ("1,201-point", "601-point"), ("eps 0.45", "eps 0.40"), ("W 0.25", "W 0.5"), ("six-batch", "five-batch"), ("max(0.10^2", "max(0.20^2"),
             ("180-row", "200-row"), ("3610-3612", "3610-3613"), ("ten paired", "five paired"), ("800-829", "800-839"), ("60 batches of 20", "30 batches of 40"), ("1090-1092", "1090-1093"),
             ("early = n <= 3", "early = n <= 2"), ("ratio <= 0.95;", "ratio <= 0.90;"), ("at 5 and at 10 min", "at 5 and at 15 min"), ("0.05 min worse", "0.10 min worse"), ("ratio <= 1.05", "ratio <= 1.10"),
             ("at least 16 of the 20", "at least 15 of the 20"), ("central 95 %", "central 90 %"), ("5-25 min >= 0.90", "5-25 min >= 0.85"), ("at most 0.02 overall", "at most 0.03 overall"),
             ("0.05 at any level", "0.10 at any level"), ("veto / flat <= 1.02", "veto / flat <= 1.05"), ("2/3 of A's", "1/2 of A's"), ("else >= 0.", "else >= 1.")]
    with tempfile.TemporaryDirectory() as td:
        bad, f = [], Path(td) / "spec.md"
        for old, new in edits:
            f.write_text(text.replace(old, new, 1), encoding="utf-8")
            with patched((RUN, "SPEC", str(f))):
                bad += [new] * (text.count(old) < 1 or not refused(RUN.precheck, ""))
        ok(f"{len(edits)} other numbers in the specification: every one refused", not bad, str(bad))


def t_seeds():
    good = dict(refits=[9400, 9401], nine=[9499], streams=[9500, 9599], splits=[[900, 901, 902], [910, 911, 912]])
    ok("split ids: ten numbers for every stream seed, from the first on", RUN.split_ids(900, [9500, 9599], 3) == good["splits"] and RUN.split_ids(800, [1, 2, 3], 10)
       == [list(range(v, v + 10)) for v in (800, 810, 820)])
    ok("development seeds: accepted as given", RUN.check_seeds(good, False) == good)
    forbidden = [dict(good, refits=[v]) for v in (52000, 52013, 52019, 52020, 52024, 9399, 9500, 3600, 1090)] + [dict(good, nine=[v]) for v in (52000, 52020, 52024, 9500)] \
        + [dict(good, streams=[v, 9500]) for v in (3610, 3611, 3612, 1090, 1091, 1092, 9499, 9600)]
    ok("... the study's training seeds 52000-52024, its stream seeds 3610-3612, v5.12's 1090-1092 and any other are refused", all(refused(lambda: RUN.check_seeds(v, False), "from 9") for v in forbidden))
    ids = [[[800, 801, 802], [810, 811, 812]], [[500, 501, 502], [510, 511, 512]], [[529], [900]], [[900, 901], [910]], [[900, 901, 902], [903, 904, 905]], [[900, 902], [910, 912]], [[], []],
           [[900 + i for i in range(11)], [910 + i for i in range(11)]], [[900]]]
    ok("... split ids other than 900 + 10 i + j, j < 10, too: 800-829, 500-529, unequal numbers, more than ten", all(refused(lambda: RUN.check_seeds(dict(good, splits=v), False), "--splits")
       for v in ids))
    ok("... a seed twice, also between C and E, and a missing kind", refused(lambda: RUN.check_seeds(dict(good, refits=[9400, 9400]), False), "twice")
       and refused(lambda: RUN.check_seeds(dict(good, nine=[9401]), False), "twice") and all(refused(lambda: RUN.check_seeds(dict(good, **{k: []}), False), f"--{k}") for k in RUN.SEEDS))
    m = RUN.check_seeds({}, True)
    ok("the study's: C 52000-52019, E 52020-52024, streams 3610-3612, splits 800-809, 810-819, 820-829; it takes no others", m == dict(refits=list(range(52000, 52020)), nine=list(range(52020, 52025)),
       streams=[3610, 3611, 3612], splits=[list(range(v, v + 10)) for v in (800, 810, 820)]) and RUN.check_seeds(m, True) == m and refused(lambda: RUN.check_seeds(good, True), "specification's seeds"))
    n = {p: RUN.jobs(p, m) for p in RUN.PARTS}
    ok("the study's parts and jobs in order: 25 fits, one freeze, 4 x 3 x 10 streams and mode 0, one report; every name once", RUN.PARTS == ("fit", "freeze", "filter", "report")
       and n["fit"] == [f"net_{s}" for s in range(52000, 52025)] and n["freeze"] == ["freeze"] and n["report"] == ["report"] and len(n["filter"]) == 121 and n["filter"][-1] == "mode0"
       and set(n["filter"][:-1]) == {f"{p}_s{s}_k{k}" for p in S.STREAMS for s, a in ((3610, 800), (3611, 810), (3612, 820)) for k in range(a, a + 10)})
    ok("... a name gives its stream back; what is no job is refused", [RUN.stream_of(v, m) for v in ("R20_s3611_k817", "P4_s3612_k820", "mode0")] == [("R20", 3611, 817), ("P4", 3612, 820), ("mode0", 3610, None)]
       and all(refused(lambda: RUN.part_of(v, m), "not a job") for v in ("net_52025", "R4_s3610_k810", "R4_s3613_k800", "mode1", "", "manifest")))
    m = dict(seeds=m)
    ok("... which emulators a stream has", RUN.names_of("P20", m) == ["A", *(f"C {s}" for s in range(52000, 52020)), "D", "E"] == RUN.names_of(S.MODE0, m)
       and RUN.names_of("R4", m)[:7] == ["A", *(f"B {v}" for v in ("V15", "V20", "V25", "V30", "Vall")), "C 52000"])


# ------------------------------------------------------------------------------------------------ the runner
class Small:
    """The runner as a study, with stand-ins: development seeds, a folder of its own, everything committed, networks of three epochs that learn artificial responses, and
    short streams that call themselves real but carry artificial ones.  The study's seeds, rows and the plant's responses are never used."""

    def __init__(self, folder):
        self.folder, self.calls = folder, []

    def make(self, part, seed, split, real, made=S.make):
        self.calls.append(("make", part, seed, split, real))
        st = made(part, seed, split, False)
        if part == S.MODE0:
            st.batches, st.theta, st.level, st.segments = st.batches[:15], st.theta[:15], st.level[:15], [(0, 15)]
        else:
            st = cut(st, 6 if part == "R20" else 2)
        st.real = real
        return st

    def __enter__(self):
        r, u = artificial()
        on = np.arange(320)
        log = lambda name, f: (lambda *a, **k: (self.calls.append((name, *a)), f(*a, **k))[1])
        blind = lambda st, f=S.corrections: f(SimpleNamespace(**{**vars(st), "real": False}))
        self.p = patched((RUN, "SEEDS", dict(refits=(NET, NET + 1), nine=(NET + 20,), streams=(SEED, SEED + 1))), (RUN, "SPLITS", 1), (RUN, "SPLIT_FROM", SPLIT), (RUN, "DIR", str(self.folder)),
                         (RUN, "uncommitted", lambda root=None: []), (RUN, "precheck", lambda: self.calls.append(("precheck",))), (N, "EPOCHS", 3), (S, "make", self.make),
                         (S, "corrections", blind), (N, "rows", lambda number=None: (self.calls.append(("rows", number)), (r.take(on), u[on]))[1]), (N, "same_transforms", lambda r: None),
                         (N, "fit", log("fit", N.fit)), (RUN, "no_physical", lambda: self.calls.append(("no_physical",))),
                         (RUN, "numbers", lambda main: self.calls.append(("numbers", len(main["conditions"])))))          # short streams lack levels
        self.p.__enter__()
        return self

    def __exit__(self, *a):
        self.p.__exit__(*a)


def t_runner():
    go = lambda *v: RUN.main([str(x) for x in v])
    with tempfile.TemporaryDirectory() as td:
        out = Path(td).resolve() / "study"
        with Small(out) as small:
            run = lambda n, where=out: go("run", n, "--out", where, "--study")
            quiet(go, "manifest", "--out", out, "--study")
            m = json.loads((out / "manifest.json").read_text())
            names = {p: RUN.jobs(p, m["seeds"]) for p in RUN.PARTS}
            streams = [f"{p}_s{s}_k{k}" for p in ("P4", "R4", "P20", "R20") for s, k in ((SEED, 900), (SEED + 1, 901))]
            ok("a small study with stand-ins: its jobs, constants checked at the launch", m["jobs"] == ["net_9400", "net_9401", "net_9420", "freeze", *streams, "mode0", "report"]
               and small.calls == [("precheck",)] and not m["development"])
            early = [n for n in ("freeze", "mode0", *streams[:2], "report") if not refused(lambda: run(n), "comes after fit")]
            said = [quiet(run, n) for n in names["fit"][:2]]
            early += [n for n, w in (("freeze", "1 jobs are not there yet (net_9420)"), ("mode0", "2 jobs are not there yet (net_9420 freeze)")) if not refused(lambda: run(n), w)]
            small.calls.clear()
            said.append(quiet(run, "net_9420"))
            ok("... a fit job shuts out the plant's file before it reads a row or trains", [c[0] for c in small.calls] == ["no_physical", "rows", "fit"] and small.calls[1] == ("rows", None))
            early += [n for n in ("mode0", "R4_s9500_k900", "report") if not refused(lambda: run(n), "comes after fit, freeze")]
            ok("... order of the parts: no freeze before every network is there, no filter job before the freeze record, no report before both", not early, str(early))
            _freeze_guards(out, run, small)
            said.append(quiet(run, "freeze"))
            fz = json.loads((out / "freeze.json").read_text())
            ok("... the freeze record: every network with its digest and that of its record, the file in use, data, code, specification, versions, seeds and commit; the simulator diagnostics of A, D "
               "and E", {n: (v["kind"], v["seed"], v["sha256"], v["record"]) for n, v in fz["networks"].items()} == {n: ("nine" if n == "net_9420" else "refit", int(n[4:]), RUN.sha256(out / f"{n}.npz"), RUN.sha256(
                   out / f"{n}.json")) for n in names["fit"]} and fz["files"][RUN.BUNDLE] == RUN.sha256(RUN.ROOT / RUN.BUNDLE) == "d66ba37b83c0dd9f85a2ffb736d224681e7f13085fa1d6e6f40e4711cbd008e0"
               and set(fz["files"]) == set(C.DATA) and all(v == RUN.sha256(RUN.ROOT / k) for k, v in fz["files"].items()) and set(fz["code"]) == {*RUN.CODE, "calib/**/*.py"}
               and all(fz[k] == m[k] for k in ("code", "spec", "versions", "seeds", "commit")) and set(fz["simulator"]) == {"A", "D", "E"} and fz["development"] is False)
            ok("... the networks are saved as they were trained: each file = the training repeated", all(N.fit(RUN.kind_of(int(n[4:]), m), int(n[4:]), *N.rows())[0].content() == (out / f"{n}.npz").read_bytes()
               for n in names["fit"]) and json.loads((out / "net_9401.json").read_text())["simulator"]["rmse_box"] > 0)
            ok("... after the freeze no network is fitted again", refused(lambda: run("net_9400"), "none is fitted again"))
            _digest_guards(out, run)
            ok("... no report while a filter job is missing", refused(lambda: run("report"), "9 jobs are not there yet"))
            small.calls.clear()
            said += [quiet(run, n) for n in names["filter"]]
            ok("... the filter jobs take the real streams of their names, in development artificial ones", [c for c in small.calls if c[0] == "make"] == [
                ("make", *RUN.stream_of(n, m["seeds"]), True) for n in names["filter"]])
            ok("... once a filter job is there no freeze: a new freeze record is refused", _without(out / "freeze.json", lambda: refused(lambda: run("freeze"), "has already left files")))
            small.calls.clear()
            quiet(run, "report")
            ok("... the report looks for conditions without a number before it writes anything", [c for c in small.calls if c[0] == "numbers"] == [("numbers", 96)])
            said.append(quiet(run, "report"))
            ok("... what the jobs print names no result", all(v.startswith("v5.20 ordinary refits: ") and v.strip().endswith(" s") and len(v.split()) == 6 for v in said))
            _oracle(out, m, names)
            _tampered(out, go, run, m)
        dev = Path(td).resolve() / "dev"
        with Small(out) as small:
            quiet(go, "manifest", "--out", dev, "--refits", NET, "--nine", NET + 20, "--streams", SEED, "--splits", 1)
            for n in ("net_9400", "net_9420", "freeze", "P20_s9500_k900"):
                quiet(go, "run", n, "--out", dev)
            ok("a development run: artificial rows numbered by its first network, artificial streams, never the real ones; marked in every record", {c[1] for c in small.calls if c[0] == "rows"} == {NET}
               and {c[-1] for c in small.calls if c[0] == "make"} == {False} and all(json.loads((dev / f"{n}.json").read_text())["development"] for n in ("net_9400", "freeze", "P20_s9500_k900")))
            ok("... its folder is no study folder and the study's no development folder", refused(lambda: RUN.read_manifest(dev, True), "that of a development folder")
               and refused(lambda: RUN.read_manifest(out, False), "that of a study folder") and refused(lambda: go("run", "mode0", "--out", dev, "--study"), "writes to")
               and refused(lambda: go("manifest", "--out", out / "x", "--refits", NET, "--nine", NET + 20, "--streams", SEED, "--splits", 1), "may not write")
               and refused(lambda: go("manifest", "--out", out, "--study", "--splits", 1), "takes no seeds"))


def _without(path, f):
    content = path.read_bytes()
    path.unlink()
    try:
        return f()
    finally:
        path.write_bytes(content)


def _changed(path, content: bytes, f):
    old = path.read_bytes()
    path.write_bytes(content)
    try:
        return f()
    finally:
        path.write_bytes(old)


def _record(out, name, f, /, **change):
    p = out / f"{name}.json"
    return _changed(p, json.dumps({**json.loads(p.read_text()), **change}).encode(), f)


def _flip(path) -> bytes:
    b = path.read_bytes()
    return b[:-200] + bytes([b[-200] ^ 1]) + b[-199:]


def _freeze_guards(out, run, small) -> None:
    f, freeze = out / "net_9401.npz", lambda words: (lambda: refused(lambda: run("freeze"), words))
    ok("... the freeze refuses a network file that is not the one its job wrote, a missing one and a record of another launch", _changed(f, _flip(f), freeze("is not the file with sha256"))
       and _without(f, freeze("is missing")) and _record(out, "net_9401", freeze("not that job of this launch (manifest)"), manifest="0")
       and _record(out, "net_9401", freeze("not that job of this launch (development)"), development=True) and not (out / "freeze.json").exists())
    (out / "R4_s9500_k900.npz").write_bytes(b"x")
    a = refused(lambda: run("freeze"), "has already left files")
    (out / "R4_s9500_k900.npz").rename(out / "mode0.json")
    b = refused(lambda: run("freeze"), "has already left files")
    (out / "mode0.json").unlink()
    ok("... and a folder in which a filter job has left anything", a and b)
    small.calls.clear()


def _digest_guards(out, run) -> None:
    """Every filter job compares every file of the freeze record with its digest before it starts."""
    job, net, fz = "P20_s9500_k900", out / "net_9400.npz", json.loads((out / "freeze.json").read_text())
    stop = lambda words, n=job: (lambda: refused(lambda: run(n), words))
    no = lambda **change: dict(fz, **change)
    r = dict(network=_changed(net, _flip(net), stop("not as frozen: net_9400")), other=_changed(net, (out / "net_9401.npz").read_bytes(), stop("not as frozen: net_9400")),
             nine=_changed(out / "net_9420.npz", _flip(out / "net_9420.npz"), stop("not as frozen: net_9420", "mode0")), missing=_without(net, stop("not as frozen: net_9400")),
             record=_record(out, "net_9401", stop("not as frozen: net_9401"), seconds=0))
    for what, change, words in (("digest", dict(networks={**fz["networks"], "net_9400": dict(fz["networks"]["net_9400"], sha256="0")}), "not as frozen: net_9400"),
                                ("one less", dict(networks={k: v for k, v in fz["networks"].items() if k != "net_9401"}), "networks"), ("code", dict(code={}), "code"), ("spec", dict(spec={}), "spec"),
                                ("commit", dict(commit="0"), "commit"), ("versions", dict(versions={}), "versions"), ("seeds", dict(seeds={}), "seeds"), ("manifest", dict(manifest="0"), "manifest"),
                                ("bundle", dict(files={**fz["files"], RUN.BUNDLE: "0" * 64}), f"data {RUN.BUNDLE}"), ("development", dict(development=True), "development"),
                                ("seed", dict(networks={**fz["networks"], "net_9400": dict(fz["networks"]["net_9400"], seed=9401)}), "net_9400"),
                                ("kind", dict(networks={**fz["networks"], "net_9400": dict(fz["networks"]["net_9400"], kind="nine")}), "net_9400")):
        r[what] = _changed(out / "freeze.json", json.dumps(no(**change)).encode(), stop(words))
    ok("... a filter job refuses to start when a network's file or record, the freeze record's digests, seeds, kinds, code, data, specification or versions are not as frozen, or without the record",
       all(r.values()) and _without(out / "freeze.json", stop("comes after fit, freeze")) and not (out / f"{job}.json").exists() and not (out / f"{job}.npz").exists(), str(r))


def _runs(out, m) -> dict:
    """{(part, seed, split): (names, arrays)} read directly."""
    files = {n: json.loads((out / f"{n}.json").read_text()) for n in RUN.jobs("filter", m["seeds"])}
    return {(v["part"], v["seed"], v["split"]): (v["names"], dict(np.load(out / f"{n}.npz"))) for n, v in files.items()}


def _report_by_loops(out, m) -> bool:
    """report.json against the filters' arrays: laws, scores, averages and readings by loops."""
    got, runs, T_ = json.loads((out / "report.json").read_text()), _runs(out, m), {}
    for without, key in (((), "main"), ((30,), "no30")):
        T_ = {}
        for (p, s, k), (names, a) in runs.items():
            for who, z in laws_by_loops(names, a).items():
                for law in ("flat", "veto"):
                    for what, v in score_by_loops(a, z[law], without).items():
                        T_.setdefault((who, p, law, what), {}).setdefault(s, []).append(v)
        T_ = {k: list(v.values()) for k, v in T_.items()}
        num = lambda v: math.nan if v is None else v
        want = by_loops(T_, m["seeds"]["refits"])
        if not agree(dict(got[key], conditions=[dict(c, value=num(c["value"]), limit=num(c["limit"])) for c in got[key]["conditions"]]), want):
            return False
        some = got["values"]["all" if key == "main" else "no30"]
        for a in "ADE":
            if not all(close(num(some[a][p][law][q]), mean([mean(v) for v in T_[a, p, law, q]])) for p in (*S.STREAMS, S.MODE0) for law in ("flat", "veto") for q in ("rmse", "bias 20", "pit", "rev", "width")):
                return False
    return True


def _oracle(out, m, names) -> None:
    fz, digest = json.loads((out / "freeze.json").read_text()), RUN.sha256(out / "freeze.json")
    recs = {n: json.loads((out / f"{n}.json").read_text()) for n in names["filter"]}
    ok("... every filter record names the freeze record, its arrays and its emulators", all(v["freeze"] == digest and v["arrays"] == RUN.sha256(out / f"{n}.npz") and v["manifest"] == m["key"]
       and v["names"] == RUN.names_of(v["part"], m) for n, v in recs.items()) and recs["R4_s9500_k900"]["corrections"].keys() == set(S.VERSIONS) and recs["mode0"]["corrections"] == {})
    st = S.make("R20", SEED, 900, True)
    a, _ = F.record(st, RUN.emulators(out, fz, m, S.corrections(st)[0]), fz)
    z = np.load(out / "R20_s9500_k900.npz")
    ok("... the arrays of a job = its stream filtered once more with the frozen networks, bit for bit", set(z.files) == set(a) and all(same(a[k], z[k]) for k in a))
    ok("... report.json = laws, scores, averages, readings and verdict from the arrays by loops, with and without 30 min", _report_by_loops(out, m))
    text, r = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
    ok("... report.md begins with the verdict of report.json, holds its digest and the freeze record's", text.split("\n")[2].startswith("**PASS" if r["passed"] else "**FAIL") and whole(text)
       and r["text"] == hashlib.sha256(text.encode()).hexdigest() and digest[:12] in text and r["freeze"] == digest and "DEVELOPMENT" not in text)


def _tampered(out, go, run, m) -> None:
    stop = lambda words, n="report": (lambda: refused(lambda: run(n), words))
    job, f = "R20_s9500_k900", out / "R20_s9500_k900.npz"
    r = dict(manifest=_record(out, job, stop("(manifest)"), manifest="0"), name=_record(out, job, stop("(name)"), name="x"), freeze=_record(out, job, stop("(freeze)"), freeze="0"),
             split=_record(out, job, stop("(split)"), split=901), real=_record(out, job, stop("(real)"), real=False), names=_record(out, job, stop("(names)"), names=["A"]),
             arrays=_changed(f, _flip(f), stop("(arrays)")), missing=_without(f, stop("(arrays)")), network=_changed(out / "net_9400.npz", _flip(out / "net_9400.npz"), stop("not as frozen: net_9400")),
             gone=_without(out / "mode0.json", stop("1 jobs are not there yet (mode0)")))
    z = dict(np.load(f))
    on = np.flatnonzero(z["fired"])[0]
    off = np.flatnonzero(~z["fired"])[0]

    def put(k, at, v, word=None):
        a = {q: np.array(w) for q, w in z.items()}
        a[k][at] = v
        buffer = io.BytesIO()
        np.savez(buffer, **a)
        content = buffer.getvalue()
        return _changed(f, content, lambda: _record(out, job, stop(f"does not hold what this run writes ({word or k})"), arrays=hashlib.sha256(content).hexdigest()))
    r.update(theta=put("theta", 3, 5.5), level=put("level", 0, 7), visit=put("visit", 7, 9), n=put("n", 2, 1), nan=put("stat", (1, 0, on, 0), np.nan, "intervals"),
             order=put("stat", (2, 0, on, 2), 29.9, "intervals"), above=put("stat", (2, 0, on, 3), 31.0, "intervals"), below=put("stat", (2, 1, on, 2), 0.5, "intervals"),
             pit=put("stat", (0, 0, on, 4), 1.5, "pit"), flat=put("stat", (0, 1, off, 0), 3.0, "flat"), quiet=put("ev", (0, off), 0.0, "flat"), evidence=put("ev", (0, on), np.nan, "evidence"))
    ok("the report refuses records of another launch, freeze, stream or network list, arrays that are not the ones written, and arrays with another design, borrowed laws where the rule does not fire, "
       "intervals out of order or outside the box, a PIT or evidence that is none", all(r.values()), str([k for k, v in r.items() if not v]))
    mf = out / "manifest.json"
    old, r = json.loads(mf.read_text()), {}
    for part, name in (("code", "tools/recall_refit/filters.py"), ("code", "calib/**/*.py"), ("data", RUN.BUNDLE), ("data", "physical_data.csv"), ("versions", "torch"), ("versions", "pandas"), ("versions", "joblib"),
                       ("design", "limits"), ("design", "network")):
        new = json.dumps({**old, part: {**old[part], name: "0"}}).encode()
        r[name] = _changed(mf, new, lambda: refused(lambda: go("manifest", "--out", out, "--study"), f"{part} {name}") and refused(lambda: run("mode0"), f"{part} {name}")
                           and refused(lambda: run("report"), "changed since the launch"))
    for k, v in (("key", "0" * 64), ("spec", dict(file=RUN.SPEC, sha256="0")), ("commit", None)):
        r[k] = k == "commit" or _changed(mf, json.dumps({**old, k: v}).encode(), stop("changed since the launch"))
    ok("an edit of code, data, constants or specification, or another library, stops the jobs that have not started and a later launch", all(r.values()), str(r))
    before = mf.stat().st_mtime_ns
    quiet(go, "manifest", "--out", out, "--study")
    ok("... a resumed launch finds its manifest and leaves it", mf.stat().st_mtime_ns == before)
    with patched((RUN, "uncommitted", lambda root=None: [" M tools/recall_refit/filters.py"])):
        ok("--study with uncommitted files: refused at the launch and at every job", all(refused(lambda: go(*v, "--out", out, "--study"), "equal to HEAD):  M tools/recall_refit/filters.py")
           for v in (("manifest",), ("run", "net_9400"), ("run", "freeze"), ("run", "mode0"), ("run", "report"))))
    ok("... and in another folder than the study's", refused(lambda: go("manifest", "--out", out.parent / "x", "--study"), "writes to") and refused(lambda: run("mode0", out.parent / "x"), "writes to"))


def t_physical():
    """A fit job in a process of its own: the plant's file cannot be opened from before the training on.  And: two processes, the same network."""
    code = ("import sys, json\nfrom tools.recall_refit import networks as N, run_v520 as R\nN.EPOCHS = 2\nm = dict(seeds=dict(refits=[9400], nine=[9420]), development=True)\n"
            "open('physical_data.csv').close()\nseen, fit = [], N.fit\n\ndef shut():\n    try:\n        open('physical_data.csv').close()\n        return 'open'\n    except SystemExit as e:\n"
            "        return 'shut' if 'no physical row' in str(e) else 'other'\n\nN.fit = lambda *a: (seen.append(shut()), fit(*a))[1]\n"
            "r = R.fit_job('net_9400', sys.argv[1], m)\nprint(seen, shut(), r['sha256'])")
    with tempfile.TemporaryDirectory() as td:
        got = [subprocess.run([sys.executable, "-W", "ignore", "-c", code, td], capture_output=True, text=True, cwd=RUN.ROOT, env=dict(os.environ, PYTHONPATH=f"{RUN.ROOT}:{C.ROOT}")) for _ in range(2)]
        digest = hashlib.sha256((Path(td) / "net_9400.npz").read_bytes()).hexdigest()
    ok("a fit job cannot open the plant's file from before the training to its end; two processes save the same bytes", all(v.stdout.strip() == f"['shut'] shut {digest}" for v in got),
       got[0].stdout + got[0].stderr[-600:])


# ------------------------------------------------------------------------------------------------ committed files and the launcher
GUARDED = ("calib/recall/dim_real.py", "tools/recall_refit/filters.py", "tools/recall_emulator/learners.py", "tools/recall_grid/arms.py", "tools/recall_const/arms.py", "tools/recall_explore/core.py",
           RUN.SPEC, *C.DATA)


def sandbox(root: Path, add: bool = True):
    """A repository with small stand-ins for the guarded files and the launcher in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\n"), *((f, "x") for f in GUARDED)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / RUN.LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(LAUNCHER, root / RUN.LAUNCHER)
    git("init", "-q")
    git("config", "core.excludesFile", "/dev/null")      # nothing depends on what this machine ignores everywhere
    git("add", "-A")
    git("add", "-f", *(f for f in GUARDED if f.startswith("figs/")), *[RUN.LAUNCHER] * add)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", RUN.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("the launcher not added (figs/ is ignored, git status alone is empty): named as not in HEAD", git("status", "--porcelain").stdout == "" and RUN.uncommitted(root) == [f"not in HEAD: {RUN.LAUNCHER}"])
        git("add", "-f", RUN.LAUNCHER)
        git("commit", "-q", "-m", "launcher")
        (root / "docs/notes/other.md").write_text("x")
        ok("everything guarded committed: nothing, whatever else is new", RUN.uncommitted(root) == [])
        for name in (*GUARDED, RUN.LAUNCHER):
            f = root / name
            old, seen = f.read_text(), []
            f.write_text(old + "# x")
            seen.append(RUN.uncommitted(root))
            f.unlink()
            seen.append(RUN.uncommitted(root))
            f.write_text(old)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen) and RUN.uncommitted(root) == [])
        for f in ("new.py", "x.DS_Store", ".DS_Store.py", ".DS_Store"):
            (root / "tools/recall_refit" / f).write_text("x")
        ok("... new files in the package are named, Finder's .DS_Store alone is left out", sorted(RUN.uncommitted(root)) == sorted(f"?? tools/recall_refit/{f}" for f in ("new.py", "x.DS_Store", ".DS_Store.py")))
    listed = LAUNCHER.read_text().split('CODE="')[1].split('"')[0].replace("$SELF", RUN.LAUNCHER).split()
    ok("the launcher counts uncommitted files of the same list as the runner", sorted(listed) == sorted(RUN.COMMITTED))


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$5" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; echo x > "$out/manifest.json"; exit 0 ;;
  jobs) case "$6" in fit) for i in 1 2 3 4 5 6 7 8; do echo "net_$i"; done ;; filter) for p in P4 R4 P20 R20; do for k in 1 2 3; do echo "${p}_s1_k$k"; done; done; echo mode0 ;; *) echo "$6" ;; esac; exit 0 ;;
esac
[ "$6" = "$STUB_FAIL" ] && exit 3
sleep 0.02
echo "end $6" >> "$STUB_LOG"
echo x > "$out/$6.json"
'''


def t_launcher():
    parts = [[f"net_{i}" for i in range(1, 9)], ["freeze"], [*(f"{p}_s1_k{k}" for p in ("P4", "R4", "P20", "R20") for k in (1, 2, 3)), "mode0"], ["report"]]
    every = [n for p in parts for n in p]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        git = sandbox(root)
        (root / ".venv/Scripts").mkdir(parents=True)
        py = root / ".venv/Scripts/python"
        py.write_text(STUB, encoding="utf-8")
        py.chmod(0o755)
        calls = root / "calls"

        def go(fail="", no="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(calls))
            return subprocess.run(["/bin/bash", str(root / RUN.LAUNCHER)], capture_output=True, text=True, env=dict(base, **{f"BRPC_V520_{k}": v for k, v in env.items()}))
        out, log, mod = root / RUN.DIR, root / "figs/recall/logs/s20_v520_run.log", "-W ignore::FutureWarning -m tools.recall_refit.run_v520"
        there, name = (lambda d=None: {p.stem for p in (d or out).glob("*.json")} - {"manifest"}), lambda c: c.split()[5]
        for fail, stay, left in (("net_3", {*parts[0]} - {"net_3"}, "PART freeze"), ("freeze", {*parts[0]}, "PART filter"), ("R20_s1_k2", {*every} - {"R20_s1_k2", "report"}, "PART report")):
            r = go(fail=fail, WORKERS="3")
            ok(f"{fail} fails: logged, MISSING, exit code 1; the other jobs of its part are there, no later part starts", r.returncode == 1 and there() == stay and f"DONE {fail} rc=3" in log.read_text()
               and log.read_text().count("MISSING") == 1 and left not in log.read_text(), r.stderr)
            log.unlink()
        t, n0 = (out / "net_1.json").stat().st_mtime_ns, len(calls.read_text().splitlines())
        r = go()
        text, new = log.read_text(), calls.read_text().splitlines()[n0:]
        ok("... launched again: only what is missing runs, exit code 0; START with commit, 0 uncommitted files, 6 workers by default", r.returncode == 0 and there() == set(every)
           and (out / "net_1.json").stat().st_mtime_ns == t and [name(c) for c in new if " run " in c] == ["R20_s1_k2", "report"]
           and f"commit {git('rev-parse', 'HEAD').stdout.strip()} dirty 0 workers 6" in text and "DEVELOPMENT" not in text and text.count("ALLDONE") == 1)
        ok("... every job with --study into the study's folder, the manifest first", new[0] == f"{mod} manifest --out {RUN.DIR} --study"
           and all(c == f"{mod} run {name(c)} --out {RUN.DIR} --study" for c in new if " run " in c))
        dev = root / "dev"
        n0 = len(calls.read_text().splitlines())
        (root / "tools/recall_refit/new.py").write_text("x")
        (root / "tools/recall_refit/.DS_Store").write_text("x")
        kind = dict(REFITS="9400 9401", NINE="9420", STREAMS="9500", SPLITS="3", OUT=str(dev))
        r = go(**kind, WORKERS="4")
        new = calls.read_text().splitlines()[n0:]
        starts, ends = ({c.split()[k]: i for i, c in enumerate(new) if c.startswith(w)} for k, w in ((5, f"{mod} run"), (1, "end")))
        dlog = (dev / "s20_v520_run.log").read_text()
        ok("a development launch: its seeds, folder and log, no --study, marked DEVELOPMENT, uncommitted files counted; a part starts after the last job of the part before has ended", r.returncode == 0
           and there(dev) == set(every) and all(max(ends[n] for n in a) < min(starts[n] for n in b) for a, b in zip(parts, parts[1:]))
           and new[0] == f"{mod} manifest --out {dev} --refits 9400 9401 --nine 9420 --streams 9500 --splits 3" and not any("--study" in c for c in new) and log.read_text() == text
           and "dirty 1 workers 4 DEVELOPMENT refits 9400 9401 nine 9420 streams 9500 splits 3" in dlog and [v.split()[1] for v in dlog.splitlines() if v.startswith("PART")] == list(RUN.PARTS))
        state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), sum(" run " in c for c in calls.read_text().splitlines()))
        s0 = state()
        for env, w in (*(({q: v for q, v in kind.items() if q != k}, "together") for k in kind), (dict(OUT=str(root / "dev2")), "together"), (dict(WORKERS="0"), "WORKERS 0"), (dict(WORKERS="two"), "WORKERS two")):
            r = go(**env)
            ok(f"... with {', '.join(env)} only: refused, nothing started", r.returncode == 1 and w in r.stderr and "Nothing started" in r.stderr and state() == s0)
        r = go(no="1")
        ok("... a refusal of the manifest step (seeds, folder, committed files, constants, other code): its words shown, nothing started", r.returncode == 1 and "manifest said no" in r.stderr
           and "Nothing started" in r.stderr and state() == s0)


def t_smoke():
    d = os.environ.get("BRPC_V520_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V520_SMOKE to the folder of a development launch")
        return
    d, m = Path(d), RUN.read_manifest(d, False)
    rec = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}
    ok(f"a development launch of the launcher: {len(rec)} jobs there, all on artificial responses", all(r["development"] for r in rec.values()) and not any(rec[n]["real"] for n in RUN.jobs("filter", m["seeds"])))
    s = m["seeds"]["refits"][-1]
    ok("... one training again: the same bytes", N.fit(N.REFIT, s, *N.rows(m["seeds"]["refits"][0]))[0].content() == (d / f"net_{s}.npz").read_bytes())
    ok("... its report = loops over the arrays of the filter jobs, begins with the verdict of artificial responses, is whole", _report_by_loops(d, m) and whole((d / "report.md").read_text())
       and (d / "report.md").read_text().split("\n")[2].startswith("**DEVELOPMENT RUN"))
    log = (d / "s20_v520_run.log").read_text().splitlines()
    ok("... the log and the jobs' words hold no number of a result", all(v.split()[0] in ("START", "PART", "DONE", "ALLDONE") for v in log) and all(
        len((d / f"{n}.txt").read_text().split()) == 6 for n in m["jobs"]))


TESTS = (t_rows, t_recipe, t_files, t_emulators, t_diagnostics, t_streams, t_v517, t_arms, t_blind, t_real, t_pit, t_scores, t_readings,
         t_aggregate, t_report, t_spec, t_seeds, t_runner, t_physical, t_committed, t_launcher, t_smoke)


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*names} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
