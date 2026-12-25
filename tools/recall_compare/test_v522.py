"""Checks of v5.22 (docs/notes/v522_spec.md): emulators.py, streams.py, methods.py, ours.py, stages.py, scores.py, report.py,
summary.py, run_v522.py and the launcher.  From the repository root:

    python -m tools.recall_compare.test_v522 [t_emulators ...]

Networks of E's kind are stand-ins here: training seeds 9450-9459, trained by v5.21's own development path on A's curve + noise.  They meet ARTIFICIAL responses only.  A meets
the plant's responses where s13 did, for the reproduction.  t_study alone takes v5.21's own ensembles, by the study's launch, to the plant's responses (it was added after v5.21
had been read, and is left out while its report or its files are not there): our filter against v5.21's.  No check computes an error of theta for them.
BRPC_V522_STANDINS = a development folder of v5.21 with training seeds 9450 9455 (otherwise it is made, 40 s); BRPC_V522_SMOKE = the folder (BRPC_V522_OUT) of
finished development launches of the launcher with stand-ins and all three methods, BRPC_V522_SMOKE_PLANT = one with --plant: they add t_smoke.
faults_v522.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import contextlib
import copy
import gc
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zlib
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as D
from tools.recall_emulator import learners as L
from tools.recall_emulator.test_v519 import near, ok, patched, whole
from tools.recall_const import grid as TG
from tools.recall_grid import arms as GA
from tools.recall_nine import networks as N
from tools.recall_nine import run_companion as K
from tools.recall_refit import filters as F
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as RS
from tools.recall_refit.test_v520 import refused, stops

from . import emulators as EM
from . import ours as O
from . import particles as PF
from . import methods as M
from . import report as P
from . import run_v522 as V
from . import scores as X
from . import stages as G
from . import streams as S
from . import summary as U
from .emulators import A, AC

_TD = tempfile.TemporaryDirectory(prefix="test_v522_")
E1, E2 = "E 9450", "E 9455"
DEV = S.units((9600,), 900, {k: 1 for k in S.SPLITS}, (0, 1), 899)
unit = lambda name, us=DEV: next(u for u in us if u.name == name)
same = lambda a, b: np.array_equal(np.asarray(a), np.asarray(b))


# ------------------------------------------------------------------------------------------------ stand-ins and short streams
@lru_cache(None)
def folder() -> Path:
    """A development folder of v5.21: ten networks of E's kind, their freeze record."""
    d = os.environ.get("BRPC_V522_STANDINS")
    if d:
        return Path(d)
    d = Path(_TD.name) / "standins"
    run = lambda *a: subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_nine.run_v521", *a, "--out", str(d)], check=True, capture_output=True, cwd=V.ROOT)
    d.mkdir()
    run("manifest", "--ensembles", "9450", "9455", "--streams", "9550", "--splits", "1")
    for n in ("fit_9450", "fit_9455", "freeze"):
        run("run", n)
    return d


@lru_cache(None)
def standins() -> tuple:
    """(recall_nine's Emulators, {name: Ensemble}, the freeze record)"""
    rec, _ = K.ensembles(str(folder()), False)
    nets = V.R.load_networks(str(folder()), rec, (N.NINE,))
    return N.Emulators(nets), EM.ensembles(nets), N.only(rec, (N.NINE,))


@lru_cache(None)
def stream(name: str, real: bool = False, batches: int = 0, first: int = 0):
    """A stream, or its batches first .. first + batches - 1 as a stream of their own."""
    st = S.make(unit(name, S.units() if real else DEV), real)
    if batches:
        st = copy.copy(st)
        st.batches = st.batches[first:first + batches]
        cut = [(max(int(s["tau"]), first), min(int(s["tau"]) + int(s["len"]), first + batches), s) for s in st.segments]
        st.segments = [dict(s, tau=a - first, len=b - a, s0=0) for a, b, s in cut if b > a]
    return st


def inputs(n: int, seed: int = 1) -> np.ndarray:
    r = np.random.default_rng(seed)
    return D.emulator().x_s(np.column_stack([r.uniform(*v, n) for v in ((5, 20), (30, 90), (1, 5), (1, 5), (30, 100))]))


def std(minutes) -> np.ndarray:
    return D.emulator().theta_s(np.asarray(minutes, float))


def by_hand(nets, x_s, theta_s) -> np.ndarray:
    """[M, N] of an ensemble, from the definitions: raw units by D's scalers, clip, nine features, standardise, three hidden layers, mean of the five."""
    e, out = D.emulator(), np.empty((len(theta_s), len(x_s)))
    X = e.xs.inverse_transform(x_s)
    for i, t in enumerate(np.asarray(theta_s, float)):
        m = min(max(t * e.theta_sd + e.theta_mu, 1.0), 30.0)
        for j, (W, R_, M1, M2, Q) in enumerate(X):
            z = (np.array([W, R_, M1, M2, Q, m, 100 / m, 10 * W / (M1 * m), 10 * W / (M2 * m)]) - nets[0].mean) / nets[0].sd
            v = []
            for n in nets:
                h = z
                for k, (w, b) in enumerate(n.weights):
                    h = np.asarray(w, float) @ h + b
                    h = np.maximum(h, 0) if k < len(n.weights) - 1 else h
                v.append(float(h[0]))
            out[i, j] = np.mean(v)
    return out


T = lambda v: torch.tensor(np.asarray(v, float), dtype=torch.float64)
col = lambda th: T(th).reshape(-1, 1)


# ------------------------------------------------------------------------------------------------ the emulators
def t_emulators():
    R, (emu, sets, _) = C.runner(), standins()
    x, th = inputs(23), std(np.r_[np.random.default_rng(2).uniform(-6, 48, 300), 1, 30, 0.5, 31])
    minutes = th * R.gt.theta_sd + R.gt.theta_mu
    inside, want = (minutes >= 1) & (minutes <= 30), emu.at(x, th)
    a0 = R.emu.predict(T(x), col(th))[0].numpy()
    ok("the stand-ins: two ensembles of five; the runner's transforms are ours", list(sets) == [E1, E2] and same(R.gt.x_base_scaler.mean_, D.emulator().xs.mean_)
       and same(R.gt.x_base_scaler.scale_, D.emulator().xs.scale_) and R.gt.theta_mu == D.emulator().theta_mu and R.gt.theta_sd == D.emulator().theta_sd)
    for name in (E1, E2):
        with EM.installed(R, sets[name]) as e:
            mu, var = e.predict(T(x), col(th))
            again = R.emu.predict(T(x), col(th))[0]
            direct = R.nn_std.predict_y_s_from_Xfull_s(np.column_stack([np.tile(x, (len(th), 1)), np.repeat(th, len(x))])).reshape(len(th), -1)
            square, single = e.predict(T(x[:7]), col(th[:7]))[0].numpy(), e.predict(T(x[3:4]), col(th[5:6]))[0].numpy()
        ok(f"{name} in the runner: recall_nine's numbers bit for bit, [batch, particles], double precision, variance 0", same(mu.numpy(), want[name].T) and same(direct, want[name])
           and mu.dtype == torch.float64 and var.shape == mu.shape and not var.any() and same(again.numpy(), want[name].T))
        ok("... as many particles as rows gives [batch, batch] as the runner's own class does, one point alone the same number to rounding", same(square, want[name].T[:7, :7]) and square.shape == (7, 7)
           and R.emu.predict(T(x[:7]), col(th[:7]))[0].shape == (7, 7) and single.shape == (1, 1) and abs(single[0, 0] - want[name][5, 3]) < 1e-14)
    k = np.r_[0:12, -4:0]
    hand = by_hand(emu.sets[E1], x[:6], th[k])
    ok("... by hand from the networks' weights: raw units, clip, features, mean of the five", near(hand, want[E1][k][:, :6], 1e-11) and np.abs(hand - by_hand(emu.sets[E1][:1], x[:6], th[k])).max() > 1e-4)
    f32 = sets[E1].predict_y_s_from_Xfull_s(np.column_stack([x[:3], th[:3]]).astype(np.float32))
    ok("... the inputs are not rounded to single precision", not same(f32, want[E1][np.arange(3), np.arange(3)]))
    end = lambda e, v: e.predict(T(x), col(std([v])))[0].numpy()
    seen = {}
    for u in (A, AC, sets[E1]):
        with EM.installed(R, u) as e:
            seen[u if isinstance(u, str) else E1] = [np.abs(end(e, a) - end(e, b)).max() for a, b in ((-3, 1), (0.99, 1), (30.01, 30), (44, 30))], e.predict(T(x), col(th))[0].numpy()
    ok("outside [1, 30] min Ac and E answer as at the nearer end, A extrapolates", max(seen[AC][0]) < 1e-12 and max(seen[E1][0]) < 1e-12 and min(seen[A][0]) > 1e-6)
    ok("A is the runner's own object: nothing replaced; Ac is A bit for bit inside", same(seen[A][1], a0) and same(seen[AC][1][:, inside], a0[:, inside]) and not same(seen[AC][1], a0) and not inside.all())
    with EM.installed(R, A) as e:
        ok("... the same object", e is R.emu and type(e) is R.PlantEmulatorNNStd)
    ok("... on our grid Ac is A, point by point", stops(O.same_grid) == "" and same(M.curves(AC, x, GA.grid_of(GA.C.context().prob, 1201).x), M.curves(A, x, GA.grid_of(GA.C.context().prob, 1201).x)))
    ok("curves: for A, Ac and E the runner's numbers, [thetas, inputs]", same(M.curves(E1 and sets[E1], x, th), want[E1]) and near(M.curves(AC, x, th), seen[AC][1].T, 1e-12) and same(M.curves(A, x, th), want["A"]))
    ok("afterwards the runner has A's emulator again", same(R.emu.predict(T(x), col(th))[0].numpy(), a0) and type(R.emu) is R.PlantEmulatorNNStd and type(R.nn_std).__name__ == "NNModelTorchStd"
       and R.PlantEmulatorNNStdTorch.__name__ == "PlantEmulatorNNStdTorch")
    ok("other things are no emulator", all(refused(lambda u=u: EM.installed(R, u).__enter__(), "no emulator") for u in ("E 9450", "B", None)))
    mixed = [*emu.sets[E1][:4], emu.sets[E2][0]]
    ok("four of one ensemble and one of the other are none", bool(stops(lambda: EM.Ensemble(E1, mixed))) and refused(lambda: EM.Ensemble(E2, emu.sets[E1]), "not the five networks"))


def t_torch():
    """The differentiable class of the runner's OGP methods, which need a GPU themselves."""
    R, (emu, sets, _) = C.runner(), standins()
    x, th = inputs(9, 3), std(np.r_[np.linspace(2, 29, 12), -2, 40])
    grad_of = lambda f: torch.autograd.grad(f, v)[0].numpy()
    out = {}
    for u in (A, AC, sets[E1]):
        with EM.installed(R, u) as e:
            t = R.PlantEmulatorNNStdTorch(R.nn_std, R.gt, device="cpu")
            mu = t.predict(T(x), col(th))[0].numpy()
            v = col(th).requires_grad_(True)
            row, h = T(x[:1]).expand(len(th), -1), 1e-5
            y = t.sim_func(row, v)
            up, dn = (t.sim_func(row, col(th + s)).detach().numpy().reshape(-1) for s in (h, -h))
            out[u if isinstance(u, str) else E1] = np.abs(mu - e.predict(T(x), col(th))[0].numpy()).max(), grad_of(y.sum())[:, 0], (up - dn) / (2 * h)
    ok("the torch class gives the numbers of the numpy class, A and Ac bit for bit, E to rounding", out[A][0] == 0 and out[AC][0] == 0 and out[E1][0] < 1e-13, str({k: v[0] for k, v in out.items()}))
    ok("... with E's own gradient, zero outside [1, 30] min as Ac's, not as A's", near(out[E1][1], out[E1][2], 1e-4) and np.abs(out[E1][1][:12]).min() > 0 and not out[E1][1][12:].any()
       and not out[AC][1][12:].any() and out[A][1][12:].all() and near(out[AC][1][:12], out[A][1][:12], 0))


def t_cache():
    R, (emu, sets, _) = C.runner(), standins()
    x, th, tg = inputs(40, 4), std(np.linspace(-2, 33, 200)), std(np.linspace(2, 9, 200))
    want, wg = emu.at(x, th)[E1].T, emu.at(x, tg)[E1].T
    with EM.installed(R, sets[E1]) as e:
        calls, real = [], sets[E1].predict_y_s_from_Xfull_s
        with patched((sets[E1], "predict_y_s_from_Xfull_s", lambda z: (calls.append(len(z)), real(z))[1])):
            a = e.predict(T(x[:10]), col(th))[0]
            b = e.predict(T(x[5:25]), col(th))[0]
            c = e.predict(T(x[:10]), col(tg))[0]
            a[:] = 0.0                                   # what a caller does with a result
            d = e.predict(T(x[[3, 3, 30, 24]]), col(th))[0]
            asked, done = e.asked, e.evaluated
        ok("known rows are not evaluated again, and only for the particles they were evaluated for: 10, 15 of 20, 10, 1 of 4 rows", calls == [2000, 3000, 2000, 200] and (asked, done) == (44, 36), str(calls))
        ok("... and every number is the one without a cache, also after a caller has overwritten a result", same(b.numpy(), want[5:25]) and same(c.numpy(), wg[:10]) and same(d.numpy(), want[[3, 3, 30, 24]]))
        for s in range(EM.KEPT + 3):
            e.predict(T(x[:2]), col(th + s))
        ok(f"... the last {EM.KEPT} sets of particles are kept", len(e.sets) == EM.KEPT and same(e.predict(T(x), col(th))[0].numpy(), want))
        ok("... shapes that the runner refuses are refused", all(_raises(lambda v=v: e.predict(*v)) for v in ((T(x), T(th)), (T(x[:, :4]), col(th)))))
    with patched((EM, "BLOCK", 4096)):
        whole_ = M.curves(sets[E1], x, std(np.linspace(1, 30, 1201)))
    ok("... nor does it depend on the block in which the networks are evaluated: 512 rows or recall_nine's 4,096, on particles and on the grid", same(M.curves(sets[E1], x, std(np.linspace(1, 30, 1201))), whole_)
       and same(whole_, emu.at(x, std(np.linspace(1, 30, 1201)))[E1]))
    ok("one evaluation of many rows is many evaluations of one row, bit for bit", all(same(emu.at(x[i:i + 1], th)[E1][:, 0], want[i]) for i in range(0, 40, 7)))


def _raises(f) -> bool:
    try:
        f()
    except Exception:
        return True
    return False


def t_paths():
    """Every path of the runner to an emulator, and none to A while E is under test."""
    R, (emu, sets, _) = C.runner(), standins()
    text = (C.ROOT / "calib/run_plantSim_v3_std.py").read_text(encoding="utf-8")
    body = text[text.index("\ndef run_plantSim("):text.index('\nif __name__ == "__main__":')]
    code = "\n".join(v for v in body.splitlines() if not v.strip().startswith("#"))
    found = [(k, len(re.findall(rf"\b{k}\b", code))) for k in ("emu", "nn_std", "PlantEmulatorNNStd", "PlantEmulatorNNStdTorch")]
    ok("run_plantSim takes its emulator from the module's emu (once), nn_std (_sim_func_std_np and twice for the OGP methods) and PlantEmulatorNNStdTorch (twice)",
       found == [("emu", 1), ("nn_std", 3), ("PlantEmulatorNNStd", 0), ("PlantEmulatorNNStdTorch", 2)], str(found))
    gc.collect()
    hold = lambda o: sorted(type(v).__name__ for v in gc.get_referrers(o) if type(v).__name__ not in ("frame", "cell", "list_iterator"))
    ok("... and nothing else in the process holds A's emulator: nn_std is in the module and in emu, emu in the module", hold(R.nn_std) == ["PlantEmulatorNNStd", "dict"] and hold(R.emu) == ["dict"],
       f"{hold(R.nn_std)} {hold(R.emu)}")
    def reach(f):
        with EM.installed(R, sets[E1]):
            with contextlib.suppress(RuntimeError):      # the runner's ump_batch goes on after an exception
                f()
    z, net = np.zeros((2, 6)), R.nn_std
    ok("a call that reaches A's network while E is under test stops the run, also if the exception is swallowed: the runner's network and dim_real's", refused(
        lambda: reach(lambda: net.predict_y_s_from_Xfull_s(z)), "was asked 1 times in a run of E 9450") and refused(lambda: reach(lambda: D.emulator().y_sim(z[:, :5], z[:, 5])), "was asked 1 times"))
    ok("... and afterwards A answers again", not _raises(lambda: (net.predict_y_s_from_Xfull_s(z), D.emulator().y_sim(z[:, :5], z[:, 5]))))
    st, counts = stream("PAPER_p0", batches=5), {}
    kinds = dict(R.build_methods("cpd_ablation_plus"), **{f"{k} (paper_pf)": v for k, v in R.build_methods("half_exact_damove_bc").items() if v.get("type") == "paper_pf"},
                 **{k: v for k, v in R.build_methods("cpd_ablation").items() if k.endswith("RRA")})
    pick = {k: dict(v, num_particles=64) for k, v in kinds.items() if k in ("B-BRPC-E", "C-BRPC-E", "B-BRPC-RRA", "DA", "BC", "DA (paper_pf)")}
    ok("the runner's methods that run without a GPU: three of ours, DA, BC and the particle filter of Ward", len(pick) == 6)
    for name, meta in pick.items():
        n = {}
        for u in (A, sets[E1]):
            hits = []
            hooks = [m.register_forward_hook(lambda *_: hits.append(1)) for m in (R.nn_std.model, D.emulator().net)]
            k = "E" if u is not A else A
            n[k + " passes"], real = 0, L.forward
            count = lambda *a, **q: (n.__setitem__(k + " passes", n[k + " passes"] + 1), real(*a, **q))[1]
            try:
                with patched((L, "forward", count)), EM.installed(R, u), C.patched(R, st), S.fed(), contextlib.redirect_stdout(io.StringIO()):
                    r = R.run_plantSim(1, {name.split(" (")[0]: meta}, 20, csv_path=str(C.ROOT / "physical_data.csv"), seed=3, max_batches=5)
            finally:
                for h in hooks:
                    h.remove()
            n[k], n[k + " theta"] = len(hits), list(r.values())[0]["theta_hist"]
        counts[name] = n
    ok("... with E under test each of them evaluates E's networks and never A's; with A the reverse; other estimates come out", all(
        c["E"] == 0 and c["E passes"] > 0 and c[A] > 0 and c["A passes"] == 0 and c["E theta"] != c["A theta"] and len(c["E theta"]) == 5 for c in counts.values()),
       str({k: {q: w for q, w in v.items() if "theta" not in q} for k, v in counts.items()}))


# ------------------------------------------------------------------------------------------------ streams
def t_streams():
    us = S.units()
    count = lambda a: [u for u in us if u.arm == a]
    ok("the units: ten particle seeds on PAPER and MODE0, the first two splits of every stream seed on R4 and P20, the first on R20 and P4; the particle seed is the split id", [u.particle for u in count("PAPER")]
       == list(range(10)) == [u.particle for u in count("MODE0")] and all([(u.seed, u.split) for u in count(a)] == [(1080, 400), (1080, 401), (1081, 410), (1081, 411), (1082, 420), (1082, 421)] for a in ("R4", "P20"))
       and all([(u.seed, u.split) for u in count(a)] == [(1080, 400), (1081, 410), (1082, 420)] for a in ("R20", "P4")) and all(u.particle == u.split for u in us if u.arm not in S.ONCE) and len(us) == 38)
    ok("seeds and splits of v5.12 are refused", all(refused(lambda u=u: S.make(S.Unit(*u), False), "kept for v5.12") for u in (("R4", 1090, 400, 400), ("R4", 1080, 500, 500), ("P20", 9600, 529, 529), ("R4", 1080, 400, 1092)))
       and refused(lambda: S.units((1091,)), "kept for v5.12") and refused(lambda: S.units(first=495), "kept for v5.12"))
    for name in ("PAPER_p3", "R4_s1081_k411", "P20_s1080_k401"):
        st = stream(name, True)
        s = json.loads(M.saved_file("C-E", "both", st.unit).read_text())
        ok(f"{name} is s13's stream: digest, segments, thetas", (C.digest(st), C.segments_of(st), C.truth_minutes(st).tolist()) == (s["digest"], s["segments"], s["truth"]) and st.real and st.raw is None)
    st, plant = stream("R4_s9600_k900"), D.plant_frame(1)["NetRevenue"].to_numpy(float)
    rows = np.concatenate([b["rows"] for b in st.batches])
    f = D.emulator().y_sim(np.concatenate([b["x"] for b in st.batches]), np.unique([float(np.ravel(b["th"])[0]) for b in st.batches]))
    lev = np.concatenate([np.full(4, int(b["reg"])) for b in st.batches])
    res = np.concatenate([b["y"] for b in st.batches]) - f[lev, np.arange(len(rows))]
    ok("artificial responses are A's curve + 0.10 e, none is the plant's", not st.real and abs(res.std() - 0.1) < 0.005 and abs(res.mean()) < 0.01 and not np.isin(np.round(st.raw[rows], 6), np.round(plant, 6)).any())
    ok("... PAPER's too, with the same rows in the same order as the real stream", not stream("PAPER_p0").real and [b["rows"].tolist() if hasattr(b["rows"], "tolist") else list(b["rows"]) for b in stream("PAPER_p0").batches]
       == [b["rows"].tolist() if hasattr(b["rows"], "tolist") else list(b["rows"]) for b in stream("PAPER_p0", True).batches])
    R = C.runner()

    def feed(v, on):
        with S.fed() if on else contextlib.nullcontext():
            s = C.FedStream(v, R)
            for _ in v.batches:
                s.next(len(v.batches[0]["y"]))
    ok("the runner's own standardisation of the raw rows gives every batch element by element, real and artificial", _quiet(lambda: feed(st, True)) and _quiet(lambda: feed(stream("R4_s1080_k400", True), True)))
    ok("... the plant's responses in the place of the artificial ones are noticed", not _quiet(lambda: feed(st, False)))
    v = S.seen(st)
    ok("our filters' view: true thetas, levels, visits (start, new, seen before), segments", same(v.theta, C.truth_minutes(st)) and same(np.round(v.theta), v.level) and v.visits[0] == 0
       and v.visits[1:] == [2 if s["revisit"] else 1 for s in st.segments[1:]] and v.segments == [(s["tau"], s["len"]) for s in st.segments] and v.real is False and 2 in v.visits and 1 in v.visits)


def t_drift():
    """MODE0, the paper's drifting mode."""
    st, d = stream("MODE0_p1", True), D.plant_frame(0)
    y, th = d["NetRevenue"].to_numpy(float), d["CustomerLbd_min"].to_numpy(float)
    e = D.emulator()
    ok("MODE0: the 1,200 rows of mode 0 in the file's order, 60 batches of 20; the truth of a batch is the mean theta of its rows, which moves inside it", len(st.batches) == 60 and [list(b["rows"]) for b in st.batches]
       == [list(range(20 * t, 20 * t + 20)) for t in range(60)] and near(C.truth_minutes(st), th.reshape(60, 20).mean(1), 1e-9) and np.ptp(th[:20]) > 0 and near(np.concatenate([b["y"] for b in st.batches]), e.y_s(y), 1e-12))
    v = S.seen(st)
    ok("... it has no segments, levels, visits; our repetition is the particle seed", (v.segments, v.level, v.visits, v.repetition, C.segments_of(st)) == ([], None, [], 1, []) and S.seen(stream("PAPER_p1", True)).repetition == 1
       and S.seen(stream("R4_s1080_k400", True)).repetition == 0)
    R = C.runner()                                       # the runner by itself: its own mode 0 from the file, no harness of ours
    with contextlib.redirect_stdout(io.StringIO()):
        (r,) = R.run_plantSim(0, C.method_meta(R, "C-E"), 20, csv_path=str(C.ROOT / "physical_data.csv"), seed=1).values()
    q = M.run("C-E", "published", A, st)
    ok("... C-E as published on it is the runner's own run of mode 0 bit for bit: estimates, truths, alarms", same(r["theta_hist"], q["theta"]) and len(q["theta"]) == 60 and near(r["gt_theta_hist"], C.truth_minutes(st), 1e-9)
       and [[t, k] for t, k in enumerate(r["restart_mode_hist"]) if k != "none"] == q["restarts"] != [])
    a, b = stream("MODE0_p0"), stream("MODE0_p1")
    f = np.concatenate([np.diagonal(e.y_sim(q["x"], e.theta_s(th[q["rows"]]))) for q in a.batches])
    res = np.concatenate([q["y"] for q in a.batches]) - f
    ok("... artificial responses: A's curve at every row's own theta + 0.10 e, the same for every particle seed", not a.real and abs(res.std() - 0.1) < 0.006 and abs(res.mean()) < 0.01 and C.digest(a) == C.digest(b) != C.digest(st)
       and not np.isin(np.round(a.raw, 6), np.round(y, 6)).any())
    g = np.concatenate([e.y_sim(q["x"], np.array([e.theta_s(th[q["rows"]]).mean()]))[0] for q in a.batches])
    ok("... not at the batch's mean theta", np.abs(res - (np.concatenate([q["y"] for q in a.batches]) - g)).max() > 1e-3)
    ok("... the runner gets them, batch by batch", M.run("C-E", "prior", A, a)["theta"] != M.run("C-E", "prior", A, st)["theta"])
    ok("... no run with true boundaries on it, no comparison with s13", refused(lambda: M.run("C-E", "matched", A, st), "has no boundaries to give") and M.same_as_saved(q, st) == 0 and q["precision_at2"] is None and M.answers(q, [], q["theta"]) == [])


def _quiet(f) -> bool:
    try:
        f()
    except AssertionError:
        return False
    return True


# ------------------------------------------------------------------------------------------------ noise
@contextlib.contextmanager
def spied(log: list):
    """Every update of a particle filter: (filter, theta before, log weights before, y, x, sigma, log likelihoods, resampled)."""
    import calib.pf as PF
    real, lik, keep, alive = PF.ParticleFilter.step_batch, PF.loglik_and_grads, {}, {}

    def ll(*a, **k):
        out = lik(*a, **k)
        keep.setdefault("ll", out["loglik"].detach().numpy().copy())
        return out

    def step(self, X, Y, emulator, delta, rho, sigma, **k):
        th, w = self.particles.theta.detach().numpy()[:, 0].copy(), self.particles.logw.detach().numpy().copy()
        keep.clear()
        alive[id(self)] = self                           # or a later filter could get the number of one that is gone
        out = real(self, X, Y, emulator, delta, rho, sigma, **k)
        log.append((id(self), th, w, Y.numpy().copy(), X.numpy().copy(), float(sigma), keep["ll"], bool(out["resampled"]), self.particles.logw.detach().numpy().copy()))
        return out
    with patched((PF.ParticleFilter, "step_batch", step), (PF, "loglik_and_grads", ll)):
        yield


def t_noise():
    (emu, sets, _), R = standins(), C.runner()
    st = stream("R4_s9600_k900", batches=30)
    sh = F.Shared(st.batches, emu)
    sh.arrive(29)
    s2 = {k: M.scales(sets.get(k, k), st.batches) for k in (A, AC, E1, E2)}
    ok("the scale s_t^2: our filter's own, bit for bit, for A, both ensembles, and Ac = A", all(same(s2[k], sh.s2[k]) for k in (A, E1, E2)) and s2[AC] == s2[A])
    g = std(np.linspace(1, 30, 1201))
    hand = [max(0.01, min(np.mean((b["y"] - f) ** 2) for f in emu.at(b["x"], g)[E1])) for b in st.batches]
    ok("... by hand: max(0.10^2, smallest SSE / N on the 1,201 points)", near(hand, s2[E1], 1e-9) and max(hand) > 0.0101 and min(hand) == 0.01 and s2[E1] != s2[E2])
    for method in M.METHODS:
        log: list = []
        with spied(log):
            r = M.run(method, "matched", sets[E1], st)
        want, y = [math.sqrt(v) for v in s2[E1]], {b["y"].tobytes(): i for i, b in enumerate(st.batches)}
        at = [y[q[3].tobytes()] for q in log]
        ok(f"{method}, matched: the particles of every expert are weighted with the noise of the batch", r["noise"] == want and all(q[5] == want[i] for q, i in zip(log, at)) and {*at} == {*range(30)})
        lls = [np.abs(q[6] - (-0.5 * ((q[3][None] - emu.at(q[4], q[1])[E1]) ** 2).sum(1) / s2[E1][i] - 0.5 * len(q[3]) * math.log(2 * math.pi * s2[E1][i]))).max() for q, i in zip(log[::5], at[::5])]
        ups = [np.abs((q[8] - q[8].max()) - ((q[2] + q[6]) - (q[2] + q[6]).max())).max() for q in log if not q[7]]
        ok("... by hand from E's curves: log likelihood and the weights it moves", max(lls) < 1e-6 and max(ups) < 1e-9 and len(ups) > 5, f"{max(lls)} {max(ups)}")
    short, seen = stream("R4_s9600_k900", batches=16), []
    facts = C.particle_facts
    with patched((C, "particle_facts", lambda ex, *a: (seen.append([getattr(e.delta_state, "obs_noise_var", None) for e in ex]), facts(ex, *a))[1])):
        M.run("B-E", "matched", A, short)
    vs = [math.sqrt(v) ** 2 for v in M.scales(A, short.batches)]
    ok("B-E: the discrepancy of every expert has the batch's noise too, also those born in an earlier batch", all({*q} <= {None, vs[i // 2]} for i, q in enumerate(seen)) and max(len(q) for q in seen) > 2
       and len({*vs}) > 2, str(seen[:6]))
    for method in M.METHODS:
        a = M.run(method, "matched", sets[E2], short, [C.SIG ** 2] * 16)
        with patched((M, "ADAPTIVE", "none")):
            b = M.run(method, "fixed", sets[E2], short)
        c = M.run(method, "both", sets[E2], short)
        ok(f"{method}: a scale of 0.10 in every batch is the runner's own option 0.10, bit for bit, and not 0.05", (a["theta"], a["sd"]) == (b["theta"], b["sd"]) and a["theta"] != c["theta"]
           and {*b["noise"]} == {0.10} and {*c["noise"]} == {0.05})
    ok("a scale for every batch or none", refused(lambda: M.run("C-E", "matched", A, short, [0.01] * 15), "one noise scale per batch"))


# ------------------------------------------------------------------------------------------------ the paper's methods
def t_saved():
    """s13 again, the quick part of it: all of C-E, B-E on the paper's stream (the whole reproduction: a launch with --plant)."""
    n = 0
    for name in ("PAPER_p2", "R4_s1080_k401"):
        st = stream(name, True)
        for cell in ("published", "boundaries", "prior", "both", "fixed"):
            r = M.run("C-E", cell, A, st)
            n += M.same_as_saved(r, st)
    b = M.run("B-E", "both", A, stream("PAPER_p2", True))
    n += M.same_as_saved(b, stream("PAPER_p2", True))
    ok(f"A through the adapter is s13 bit for bit: {n:,} values", n > 3000)
    st, bad = stream("R4_s1080_k401", True), []
    for k, v in (("theta", [r["theta"][0] + 1e-14, *r["theta"][1:]]), ("sd", r["sd"][:-1]), ("restarts", r["restarts"][:-1]), ("restarts", [[t, "x"] for t, _ in r["restarts"]])):
        bad.append(refused(lambda: M.same_as_saved(dict(r, **{k: v}), st), "not s13's numbers"))
    ok("... one value in the last digit, a missing one, a missing or another alarm: stops", all(bad), str(bad))
    ok("... and another stream or particle seed", refused(lambda: M.same_as_saved(r, SimpleNamespace(**dict(vars(st), batches=st.batches[1:]))), "another stream"))
    ok("... nothing to compare: the adaptive noise, artificial responses", M.same_as_saved(dict(r, cell="matched"), st) == 0 and M.same_as_saved(r, stream("R4_s9600_k900")) == 0)
    ok("... a run that s13 does not hold stops, it is not skipped", refused(lambda: M.same_as_saved(r, SimpleNamespace(**dict(vars(st), unit=st.unit._replace(split=409, particle=409)))), "s13 has no"))


def t_lean():
    (_, sets, _), R, out = standins(), C.runner(), {}
    st = stream("P20_s9600_k900", batches=24)
    real = M.watched
    for u in (A, AC, sets[E1]):
        for cell in ("boundaries", "matched"):
            a = M.run("C-E", cell, u, st)
            with patched((M, "watched", lambda R_, s2, lean, log, knobs: real(R_, s2, False, log, knobs))):
                b = M.run("C-E", cell, u, st)
            out[str(u if isinstance(u, str) else u.name), cell] = all(a[k] == b[k] for k in ("theta", "sd", "restarts", "low", "high", "outside", "noise")) and (a["rows"] is None or a["rows"]["asked"] < b["rows"]["asked"])
    ok("C-E with true boundaries without its discrepancy and score: the same run bit for bit, for A, Ac and E", all(out.values()), str(out))
    lean = {}
    for m, c in (("C-E", "published"), ("C-E", "prior"), ("C-E", "both"), ("B-E", "both"), ("RRA", "both")):
        with patched((M, "watched", lambda R_, s2, l, log, knobs: (lean.__setitem__((m, c), l), real(R_, s2, l, log, knobs))[1])):
            M.run(m, c, A, stream("P20_s9600_k900", batches=3))
    ok("... only there: not with its detector, not for B-E and RRA", [k for k, v in lean.items() if v] == [("C-E", "both")], str(lean))


def t_runs():
    """The configurations, the masses outside, the guard."""
    (_, sets, rec), st, seen = standins(), stream("P20_s9600_k900", batches=12), {}
    real = C.run_brpc

    def spy(method, seed, st_, prior, restart, **k):
        seen["call"] = (method, seed, prior, restart, k["batch"], k["sigma_eps_s"])
        return real(method, seed, st_, prior, restart, **k)
    calls = []
    with patched((C, "run_brpc", spy)):
        for cell in M.CELLS:
            M.run("C-E", cell, A, st)
            calls.append((cell, *seen["call"]))
    ok("the eight configurations: prior, boundaries, noise; the particle seed is the unit's", calls == [
        ("published", "C-E", 900, "paper", "detect", 20, None), ("boundaries", "C-E", 900, "paper", "oracle", 20, None), ("prior", "C-E", 900, "ours", "detect", 20, None),
        ("both", "C-E", 900, "ours", "oracle", 20, None), ("fixed", "C-E", 900, "ours", "oracle", 20, 0.10), ("matched", "C-E", 900, "ours", "oracle", 20, None),
        ("prior fixed", "C-E", 900, "ours", "detect", 20, 0.10), ("prior matched", "C-E", 900, "ours", "detect", 20, None)] and M.ENDPOINTS == ("published", "matched"), str(calls))
    # what a job must not let pass: change points given to a run that is to find them, others than the true ones, another particle seed
    plain, one, two = C.run_brpc, stream("PAPER_p1", batches=16), stream("P20_s9600_k900", batches=16)
    given = lambda method, seed, st_, prior, restart, **k: plain(method, seed, st_, prior, "oracle", **k)
    with patched((C, "run_brpc", given)):
        bad = [(m, c) for m, c in (("C-E", "published"), ("C-E", "prior matched"), ("C-E", "warm-up 1"), ("RRA", "constant hazard 0.02, adaptive noise")) if not refused(lambda: M.run(m, c, A, two), f"{m}, {c}, P20_s9600_k900: it was given true change points")]
        ok("a run with its own detector that was given the true change points stops at the job: the cells and the detectors' settings", not bad and M.run("C-E", "both", A, two)["restarts"] == [[int(s["tau"]), "oracle"] for s in two.segments[1:]], str(bad))
    ok("... every configuration is told what its name says, by the restarts of the run", [c for c in M.CELLS if M.CELLS[c][1] == "oracle"] == list(M.TOLD) and not set(M.TOLD) & {*M.OWN, *(c for v in M.SETTINGS.values() for c in v)})
    late = lambda f: lambda *a, **k: (lambda r: dict(r, restarts=f(r["restarts"])))(plain(*a, **k))
    for what, f in (("detected ones", lambda v: [[t, "wcusum"] for t, _ in v]), ("one missing", lambda v: v[1:]), ("one batch late", lambda v: [[t + 1, k] for t, k in v]), ("one of the detector beside them", lambda v: [*v, [15, "full"]])):
        with patched((C, "run_brpc", late(f))):
            ok(f"... a run that is told the change points and has {what} instead: stops", refused(lambda: M.run("C-E", "both", A, two), "not at every true change point, and there alone"))
    for name, st_, seed in (("PAPER", one, 0), ("a redraw", two, 0), ("a redraw, the first split's", stream("R4_s1081_k411", True, 8), 410)):
        with patched((C, "run_brpc", lambda method, s_, *a, seed=seed, **k: plain(method, seed, *a, **k))):
            ok(f"... another particle seed than the design's stops at the job: {name}", refused(lambda: M.run("C-E", "prior", A, st_), f"drawn with particle seed {seed}"))
    third = stream("R4_s1081_k411", True, 8)
    ok("... and the design's own passes, on a second split too", len(M.run("C-E", "prior", A, third)["theta"]) == 8 and third.unit.particle == 411)
    odd = copy.copy(two)
    odd.unit = two.unit._replace(particle=0)
    ok("... on a redraw the particle seed is the split id, whatever the unit says", refused(lambda: M.run("C-E", "prior", A, odd), "drawn with particle seed 0"))
    facts, log = C.particle_facts, []

    def by_loops(ex, mu, sd, lo, hi):
        if (lo, hi) == (1.0, 30.0):
            tot = out = 0.0
            for e in ex:
                for t, w in zip(e.pf.particles.theta[:, 0].tolist(), e.pf.particles.weights().tolist()):
                    m = w * math.exp(e.log_mass)
                    tot, out = tot + m, out + m * (not 1.0 <= mu + sd * t <= 30.0)
            log.append(out / tot)
        return facts(ex, mu, sd, lo, hi)
    with patched((C, "particle_facts", by_loops)):
        r = M.run("B-E", "published", A, st)
    ok("the posterior mass outside [1, 30] min after every batch, by loops over particles and experts, with the prior [3, 21] too", len(r["outside"]) == 12 and near(r["outside"], log, 1e-12) and max(log) > 0
       and all(lo < hi for lo, hi in zip(r["low"], r["high"])), str(r["outside"]))
    e, plant = sets[E1], SimpleNamespace(real=True)
    good = dict(rec, development=False, name="freeze")
    flip = lambda f: dict(f, networks={k: dict(v, sha256="0" * 64) if k == "E_9452" else v for k, v in f["networks"].items()})
    bare = copy.copy(e)
    bare.nets = [n._replace(kind=n.kind) for n in e.nets]
    words = "no network of E meets the plant's responses"
    ok("E on responses of the plant: only as files that a study's freeze record names; a development record, none, another digest, networks without one: refused", all(refused(lambda f=f, u=u: M.admitted(u, plant, f), words) for u, f in (
        (e, rec), (e, None), (e, dict(good, name="x")), (e, flip(good)), (e, dict(good, networks={})), (bare, good))) and stops(lambda: M.admitted(e, plant, good)) == "" and stops(lambda: M.admitted(A, plant, None)) == "")
    ok("... and run asks it first, before any response is used", refused(lambda: M.run("C-E", "both", e, SimpleNamespace(real=True, batches=[], unit=None)), words))


def t_settings():
    """The settings of the methods' own detectors, of the published code and of the study's grid."""
    st, R = stream("P20_s9600_k900", batches=16), C.runner()
    ok("own detectors: four configurations of each method, four further settings of C-E, six of B-E, two of RRA; on MODE0 the published prior and the wide one", M.OWN == ("published", "prior", "prior fixed", "prior matched") and M.DRIFTING == ("published", "prior")
       and {m: len(v) for m, v in M.SETTINGS.items()} == {"C-E": 4, "B-E": 6, "RRA": 2} and all(M.configuration(m, c)[:2] == ("ours", "detect") for m, v in M.SETTINGS.items() for c in v))
    pub = dict(hazard_type="geometric", hazard_lambda=200.0, restart_margin=1.0, restart_cooldown=10, controller_wcusum_warmup_batches=3, controller_wcusum_window=4, controller_wcusum_threshold=0.25, controller_wcusum_kappa=0.25)
    # written out from the specification's second and third amendment, not taken from the code
    want = {("C-E", "warm-up 1"): (dict(controller_wcusum_warmup_batches=1), 0.05), ("C-E", "warm-up 1, threshold 0.10, kappa 0.10"): (dict(controller_wcusum_warmup_batches=1, controller_wcusum_threshold=0.10, controller_wcusum_kappa=0.10), 0.05),
            ("C-E", "warm-up 2"): (dict(controller_wcusum_warmup_batches=2), 0.05), ("C-E", "warm-up 1, noise 0.10"): (dict(controller_wcusum_warmup_batches=1), 0.10),
            ("B-E", "lambda 20"): (dict(hazard_lambda=20.0), 0.05), ("B-E", "margin 0, cooldown 0"): (dict(restart_margin=0.0, restart_cooldown=0), 0.05),
            ("B-E", "lambda 20, margin 0, cooldown 0"): (dict(hazard_lambda=20.0, restart_margin=0.0, restart_cooldown=0), 0.05), ("B-E", "lambda 20, margin 0, cooldown 0, noise 0.10"): (dict(hazard_lambda=20.0, restart_margin=0.0, restart_cooldown=0), 0.10),
            **{(m, "constant hazard 0.02" + t): (dict(hazard_type="constant", hazard_lambda=50.0), n) for m in ("B-E", "RRA") for t, n in (("", 0.05), (", adaptive noise", "s_t"))}}
    ok("... under these names", set(want) == {(m, c) for m, v in M.SETTINGS.items() for c in v})
    import calib.restart_bocpd_hybrid_260319_gpytorch as HY
    haz, bad, th = {}, [], {}
    for (m, c), (knobs, noise) in [*want.items(), *(((m, "published"), ({}, 0.05)) for m in M.METHODS)]:
        cls, spy = next(k for k in HY.BOCPD.__mro__ if "_hazard" in k.__dict__), []
        look = lambda self, rl, spy=spy, real=cls._hazard: (spy.append((rl, real(self, rl))), spy[-1][1])[1]
        with patched((cls, "_hazard", look)):
            r = M.run(m, c, A, st)
        haz[m, c], th[m, c] = spy, r["theta"]
        full_ = dict(pub, **knobs)
        used = {0.05: [0.05] * 16, 0.10: [0.10] * 16}.get(noise) or [math.sqrt(v) for v in M.scales(A, st.batches)]
        bad += [(m, c, r["detector"], full_)] * (any(r["detector"][k] != full_[k] for k in full_ if m == "C-E" or "wcusum" not in k) or r["noise"] != used)
    ok("... every run had them, as the runner's detector read them, everything else as published, and the noise of its name", not bad, str(bad[:2]))
    law = lambda lam: lambda n: 1 / (lam + n)
    form = {"published": law(200), "lambda 20": law(20), "lambda 20, margin 0, cooldown 0": law(20), "constant hazard 0.02": lambda n: 0.02}
    bad = [(m, c, n, h) for (m, c), v in haz.items() if m != "C-E" and c in form for n, h in v if abs(h - form[c](n)) > 1e-9]
    ok("the hazard inside the runner: 1 / (lambda + run length in rows), lambda = 200 or 20; the constant one is 0.02 for every run length", not bad and all(len({n for n, _ in haz[m, c]}) > 5 for m, c in haz if m != "C-E" and c in form), str(bad[:3]))
    ok("... and afterwards the runner's own settings are back", M.run("B-E", "published", A, st)["theta"] == th["B-E", "published"] != M.run("B-E", "constant hazard 0.02", A, st)["theta"])
    keep = M.detector
    with patched((M, "detector", lambda knobs: keep({}))):
        ok("... settings that do not reach the detector stop the run", refused(lambda: M.run("C-E", "warm-up 1", A, st), "did not have the settings"))
    ok("... a setting of another method is refused", refused(lambda: M.run("RRA", "warm-up 1", A, st), "has no configuration"))


def t_targets():
    """The projected target: the theta in [1, 30] with the smallest squared error over all rows of a level."""
    (_, sets, _), e = standins(), D.emulator()
    bad, st = [], stream("R4_s9600_k900")
    x, y, level = S.rows(st)
    ok("all 1,200 rows of mode 1, 200 per level, with the stream's kind of responses", len(y) == 1200 and all((level == L).sum() == 200 for L in X.LEVELS) and near(S.rows(stream("R4_s1080_k400", True))[1], e.y_s(D.plant_frame(1)["NetRevenue"].to_numpy(float)), 1e-12)
       and near(y[np.concatenate([b["rows"] for b in st.batches])], np.concatenate([b["y"] for b in st.batches]), 1e-6))      # artificial ones went through the runner's single precision
    out = {k: M.targets(u, st) for k, u in ((A, A), (AC, AC), (E1, sets[E1]))}
    for k, u in ((A, A), (E1, sets[E1])):
        for L in X.LEVELS:
            m = np.linspace(1, 30, 2901)
            sse = ((y[level == L][None] - M.curves(u, x[level == L], std(m))) ** 2).sum(1)
            bad += [(k, L, out[k][str(L)], m[sse.argmin()])] * bool(abs(out[k][str(L)] - m[sse.argmin()]) > 0.011)
    ok("... by hand: the best of 2,901 points of [1, 30] min, for A and an ensemble", not bad, str(bad))
    ok("... Ac's are A's; none outside [1, 30]; not simply the levels", out[A] == out[AC] and all(1 <= v <= 30 for q in out.values() for v in q.values()) and set(out[A]) == {str(L) for L in X.LEVELS} and max(abs(out[E1][str(L)] - L) for L in X.LEVELS) > 0.05)


def t_answers():
    seg = [dict(tau=0, len=4), dict(tau=4, len=5), dict(tau=9, len=3), dict(tau=12, len=4), dict(tau=16, len=2)]
    r = dict(method="B-E", cell="prior", restarts=[[0, "full"], [3, "full"], [4, "full"], [6, "full"], [9, "delta_only"], [11, "full"], [12, "delta_only"], [17, "full"]], theta=[float(t) for t in range(18)])
    got = M.answers(r, seg, [10.0] * 18)
    ok("every true change once: a restart of theta in its batch, later in the segment, or never; one just before it, one of the discrepancy alone and the stream's start are none; the error is that of the change batch",
       got == [("at once", -6.0), ("later", -1.0), ("never", 2.0), ("later", 6.0)], str(got))
    c = X.cases([*got, ("later", 3.0)])
    ok("... counted and scored by case", [c[k]["n"] for k in M.CASES] == [1, 3, 1] and near([c[k]["share"] for k in M.CASES], [0.2, 0.6, 0.2], 1e-12) and near([c["later"]["rmse"], c["later"]["mae"], c["never"]["rmse"]], [math.sqrt(46 / 3), 10 / 3, 2.0], 1e-12)
       and X.pool({("R4", "C-E prior", A): [1], ("R4", "C-E prior", AC): [2, 3], ("R4", "C-E prior", "E 1"): [4], ("R4", "C-E prior", "E 2"): [5, 6], ("P20", "RRA prior", A): [7]}, list) == {"R4": {"C-E prior": {A: [1], AC: [2, 3], "E": [4, 5, 6]}}, "P20": {"RRA prior": {A: [7]}}}
       and X.cases([("later", 1.0)])["never"]["n"] == 0 and math.isnan(X.cases([("later", 1.0)])["never"]["rmse"]))


def t_alarms():
    st = stream("R4_s1080_k400", True, 96)
    rec = lambda *k: dict(method="B-E", cell="prior", restarts=[[t, w] for t, w in k])
    ok("alarms of theta: full and wcusum, not the renewal of the discrepancy alone", M.alarms(rec((3, "full"), (5, "delta_only"), (9, "wcusum"), (11, "full"))) == [3, 9, 11] and M.alarms(rec()) == [])
    ok("... another word stops, and so does a run without a detector", refused(lambda: M.alarms(rec((3, "sr_cs"))), "unknown kinds") and refused(lambda: M.alarms(dict(rec(), cell="both")), "without a detector"))
    for method, kind in (("B-E", "full"), ("C-E", "wcusum"), ("RRA", "full")):
        log: list = []
        with spied(log):
            r = M.run(method, "prior", A, st)
        at = {b["y"].tobytes(): i for i, b in enumerate(st.batches)}
        first, last = {}, {}
        for q in log:
            first.setdefault(q[0], at[q[3].tobytes()])
            last[q[0]] = at[q[3].tobytes()]
        al = M.alarms(r)
        fresh = all(min(np.ptp(q[2]) for q in log if at[q[3].tobytes()] == t) == 0 and all(at[q[3].tobytes()] != t or len({w[0] for w in log if at[w[3].tobytes()] == t}) == 1 for q in log) for t in al)
        ok(f"{method}: {len(al)} alarms of theta; from each on there is one expert, new, and the batch of the alarm is the first it sees", len(al) >= 2 and fresh and {k for _, k in r["restarts"]} <= {kind, "delta_only"}, str(r["restarts"]))
        if method == "C-E":
            ok("... C-E: with no earlier batch, so the segment begins with that batch and not with the next", sorted(first.values())[1:] == al or sorted({*first.values()} - {0}) == al, f"{sorted(first.values())} {al}")
    ok("segments: the stream's start and every alarm, to the end", O.segments_from([7, 3, 20], 24) == [(0, 3), (3, 4), (7, 13), (20, 4)] and O.segments_from([], 5) == [(0, 5)] and O.segments_from([0, 2], 5) == [(0, 2), (2, 3)])
    ok("... none outside the stream", refused(lambda: O.segments_from([24], 24), "outside") and refused(lambda: O.segments_from([-1], 24), "outside"))


# ------------------------------------------------------------------------------------------------ our filters
# ------------------------------------------------------------------------------------------------ our particle filter
class Toy:
    """y = theta x + noise on theta in [0, 3] (v5.17's toy)."""
    dth, dx, sigma_floor, err_scale, err_zero, lo, hi = 1, 1, 0.5, 1.0, 0.0, np.zeros(1), np.full(1, 3.0)

    def ysim(self, X, TH):
        return np.asarray(TH, float).reshape(-1, 1) * np.asarray(X, float).reshape(1, -1)


def toy(truth=(), m: int = 64, share: float = PF.SHARE, seed: int = 0) -> PF.Filter:
    """The filter on the toy with one batch of four rows per entry of truth."""
    r, x, prob = np.random.default_rng(5), np.array([0.4, 0.6, 0.8, 1.0]), Toy()
    sh = SimpleNamespace(prob=prob, S=dict(q=0.05, h=0.02), xy=[(x[:, None], th * x + 0.5 * r.standard_normal(4)) for th in truth], s2={A: [0.25] * len(truth)})
    return PF.Filter(sh, A, None, (seed, 1), m, share)


def t_share():
    """One step, the evidence and the smoother against the grid: the redrawn share is a proposal, the model stays."""
    n, r, g = 20000, np.random.default_rng(1), np.random.default_rng(2)
    fine = TG.Grid(0.0, 3.0, 1201)
    dyn = TG.Dynamics(fine, 0.05, 0.02)
    at = np.sort(r.choice(1201, 64, replace=False))
    at[:2], w, pf = (0, 3), r.dirichlet(np.full(64, 0.5)), toy()
    law = np.full(1201, -np.inf)
    law[at] = np.log(w)
    want = np.add.reduceat(np.exp(dyn.predict(law)), np.arange(0, 1200, 100))
    count, got, bad = np.zeros(64), [], 0
    edge = fine.x[np.arange(0, 1201, 100)] - 0.5 * (fine.x[1] - fine.x[0])                # the grid's masses are those of cells around its points
    edge[0], edge[-1] = 0.0, 3.0
    for _ in range(n):
        th, v = pf.step(fine.x[at][:, None], w, g)
        k = pf.redrawn
        count[k] += 1
        strata = np.sort((th[k, 0] * len(k) / 3.0).astype(int))
        bad += len(k) != 16 or list(strata) != list(range(16)) or np.abs(np.exp(v) - np.where(np.isin(np.arange(64), k), 0.02 / 0.25, 0.98 / 0.75)).max() > 1e-12 or abs(np.exp(v).sum() - 64) > 1e-9
        got.append(np.histogram(th[:, 0], edge, weights=np.exp(v) / 64)[0])
    ok("every step redraws exactly a quarter of the particles, one in each of as many equal strata of the box; weights h / p and (1 - h) / (1 - p), which add up to M", not bad)
    z = (count - n / 4) / math.sqrt(n * 3 / 16)
    ok(f"... every particle with probability 1/4 (largest |z| of 64: {np.abs(z).max():.1f})", np.abs(z).max() < 4.5)
    got = np.array(got)
    z = (got.mean(0) - want) / (got.std(0, ddof=1) / math.sqrt(n))
    ok(f"resample, move and weigh from 64 weighted particles: the mass in twelve parts of the box is the grid's transition of the same law, on average over {n:,} steps (largest |z| {np.abs(z).max():.1f}, largest error "
       f"{np.abs(got.mean(0) - want).max():.0e})", np.abs(z).max() < 4.5 and near(want.sum(), 1.0, 1e-9) and np.abs(got.mean(0) - want).max() < 2e-3, str(z.round(1)))
    pf, kept = toy(m=1024), []
    for _ in range(300):
        th, v = pf.step(np.full((1024, 1), 1.0), np.full(1024, 1 / 1024), g)
        k = pf.redrawn
        kept.append(np.corrcoef(k, th[k, 0])[0, 1])
        bad += len(k) != 256
    ok(f"1,024 particles: 256 redrawn, handed out in random order (mean correlation of number and place {np.mean(kept):+.3f})", not bad and abs(np.mean(kept)) < 4 * np.std(kept) / math.sqrt(300))
    ok("a transition without its weights is refused, and a share below h", "without its weights" in stops(lambda: pf.move(None, None)) and "no share" in stops(lambda: toy(share=0.01)))
    # the evidence: unbiased, flat and borrowing, over a closed segment and four batches with an unmarked jump
    truth, runs = (0.8,) * 6 + (0.9, 0.9, 1.9, 1.9), 6000
    fine = TG.Grid(0.0, 3.0, 4801)
    pf = toy(truth)
    pf.close_segment(0, 5)
    dyn, LL = TG.Dynamics(fine, pf.q[0], pf.h), [pf.loglik(t, fine.x[:, None]) for t in range(6, 10)]
    exact, b = float(np.exp(TG.log_z(dyn.run(fine.U, LL)))), np.ones(4801)
    for l in LL[:0:-1]:                                  # E[L_7 L_8 L_9 | theta_6], backwards on the grid, read off at the stored particles
        v = b * np.exp(l)
        b = (1 - pf.h) * (fine.kernel(pf.q[0]) @ v) + pf.h * (fine.w @ v)
    x, w = pf.smo[0]
    want = dict(flat=exact, borrowing=0.25 * exact + 0.75 * float(w @ np.interp(x[:, 0], fine.x, np.exp(LL[0]) * b)))
    for what, sel in (("flat", None), ("borrowing", (np.array([0]), np.ones(1)))):
        v = np.array([math.exp(sum(u for u, in PF.Run(pf, [i, 9]).upto(6, 9, sel, 0.25).steps)) for i in range(runs)]) / want[what]
        ok(f"{what}: the mean of {runs} evidence estimates from 64 particles over four batches with an unmarked jump is the grid's value ({v.mean():.4f} +- {v.std() / math.sqrt(runs):.4f} of it; one run's sd {v.std():.2f})",
           abs(v.mean() - 1) < 4 * v.std() / math.sqrt(runs) and v.std() / math.sqrt(runs) < 0.01)
    # the smoother: a closed segment with a jump inside
    truth = (0.8,) * 4 + (2.0,) * 4
    LL = [toy(truth).loglik(t, fine.x[:, None]) for t in range(8)]
    laws, got = [np.exp(a - a.max()) for a in dyn.stored(LL)], []
    mom = lambda x, w: (float(w @ x / w.sum()), float(w @ x ** 2 / w.sum()))
    for i in range(60):
        pf = toy(truth, 512, seed=i)
        pf.close_segment(0, 7)
        got.append([mom(pf.smo[t][0][:, 0], pf.smo[t][1]) for t in range(8)])
    got, want = np.array(got), np.array([mom(fine.x, w) for w in laws])
    z = np.abs(got.mean(0) - want) / (got.std(0, ddof=1) / math.sqrt(60))
    ok(f"the smoothed laws of a closed segment with an unmarked jump: first and second moments of 60 runs around the grid's stored laws (largest |z| of 16: {z.max():.1f}; one run's sd {got[..., 0].std(0).max():.3f}, "
       f"largest error {np.abs(got.mean(0) - want).max():.3f})", z.max() < 4.5 and np.abs(got.mean(0) - want).max() < 0.02)


def t_share_v517():
    """With p = h the filter is v5.17's particle arm with its scheme "redraws", number for number; and one stream has one pair of seeds."""
    st, (emu, _, rec) = stream("R4_s9600_k900"), standins()
    v = S.seen(st)
    sh = O.Ours(v, emu, rec).sh
    stream_ = PF.key(v.part, v.seed, v.split)
    arms = dict(ours=PF.Arm(sh, A, None, stream_, share=sh.S["h"]), old=GA.ParticleArm(sh, 1024, "redraws", *stream_), quarter=PF.Arm(sh, A, None, stream_))
    rows, _ = GA.run(sh, v.segments, arms)
    a, b, c = ([q["out"][k] for q in rows] for k in arms)
    ok(f"p = h: flat and borrowing (mean, sd, interval), the veto's evidence and both effective sample sizes at all {len(rows)} queries are v5.17's, bit for bit", all(
        p[k] == q[k] for p, q in zip(a, b) for k in ("flat", "borrow", "ev", "ess")) and all(p.get("ess_b") == q.get("ess_b") for p, q in zip(a, b)) and sum(p["borrow"] is not None for p in a) > 100)
    p, q = arms["ours"].pf.smo, arms["old"].pf.smo
    ok(f"... and the stored laws of the {len(p)} closed batches", set(p) == set(q) and len(p) == len(v.theta) - v.segments[-1][1] and all(same(p[t][0], q[t][0]) and same(p[t][1], q[t][1]) for t in p))
    ok("... with p = 0.25 other numbers, except where no step has been made (flat at n = 1)", all((x["flat"] == y["flat"]) == (r["n"] == 1) for r, x, y in zip(rows, a, c)))
    keys = {}
    for u in S.units():
        q = S.seen(S.make(u, True))
        keys[u.name] = PF.key(q.part, q.seed, q.split, q.repetition)
        assert keys[u.name] == PF.key(u.arm, u.seed, u.split, u.particle if u.arm in ("PAPER", "MODE0") else 0)
    ok("the seeds: a pair of its own for every one of the 38 runs, the stream's seed in it: ten on PAPER and on MODE0, by the particle seed of the paper's methods, one on every redraw", len(set(keys.values())) == 38
       and all(k[0] == (u.seed or 0) for k, u in zip(keys.values(), S.units())) and PF.key("R4", 1080, 400, 1) != PF.key("R4", 1080, 400) == keys["R4_s1080_k400"])
    seen = []
    with patched((PF, "Arm", lambda sh_, name, net, key, _k=PF.Arm: (seen.append((name, key)), _k(sh_, name, net, key))[1])):
        short = S.seen(stream("R4_s9600_k900", batches=8))
        O.Ours(short, emu, rec).run(short.segments, False)
        O.Ours(short, emu, rec).run([(0, 3), (3, 5)], False, only=[E2])
        p1 = copy.copy(stream("PAPER_p1"))
        p1.batches, p1.segments = p1.batches[:10], [dict(p1.segments[0], tau=0, len=10)]
        O.Ours(S.seen(p1), emu, rec).run([(0, 10)], False, only=[A])
    ok("... the same for every emulator, for true and for detected boundaries, in every job of a stream; on PAPER that of the particle seed", seen == [*((k, stream_) for k in (A, E1, E2, E2)), (A, PF.key("PAPER", None, 899, 1))])


def t_share_grid():
    """Four repetitions of the filter against the grid, by all batches of a stream: true, late and missed boundaries, A and an ensemble."""
    emu, _, rec = standins()
    for k, n in ((A, 288), (E1, 96)):
        v = S.seen(stream("R4_s9600_k900", batches=n))
        o, ch = O.Ours(v, emu, rec), [t for t, _ in v.segments[1:]]
        rm = lambda x: float(np.sqrt(np.mean(np.square(x))))
        for cond, begin in (("true", ch), ("late", [t + 2 for t in ch]), ("missed", ch[1::2])):              # two batches late; every other one missed (v5.16's)
            told = O.segments_from(begin, n)
            reps = [o.run(told, False, only=[k], repetition=i)[k] for i in range(4)]
            for w in ("flat", "veto"):
                g = np.array(reps[0][f"{w} grid"])
                d = np.array([q[w] for q in reps]) - g
                ratio = np.mean(d.mean(0) ** 2) / (np.mean(d.var(0, ddof=1)) / 4)          # 1 if the filter's error is Monte Carlo error alone
                score = [rm(np.array(q[w]) - v.theta) - rm(g - v.theta) for q in reps]
                ok(f"{k}, {cond} boundaries, {w}: {n} estimates, {rm(d):.3f} min from the grid's (at most {np.abs(d).max():.2f}); the mean of four repetitions is as near as Monte Carlo error alone allows (ratio "
                   f"{ratio:.2f}); RMSE minus the grid's {min(score):+.4f} to {max(score):+.4f}", rm(d) < 0.05 and ratio < 2.0 and max(map(abs, score)) < 0.015 and len({tuple(q[w]) for q in reps}) == 4
                   and all(q[f"{w} grid"] == list(g) for q in reps), f"{rm(d)} {ratio} {score}")
            if k == A and cond == "missed":
                old = PF.Arm(o.sh, A, None, PF.key(v.part, v.seed, v.split), share=o.sh.S["h"])
                rows, _ = GA.run(o.sh, told, {"old": old})
                far = rm(np.array([q["out"]["old"]["flat"][0] for q in rows]) - np.array(reps[0]["flat grid"]))
                ok(f"... where redraws of h alone leave the filter {far:.3f} min away", far > 2 * rm(np.array(reps[0]["flat"]) - np.array(reps[0]["flat grid"])), str(far))


def t_free():
    """No change point given: free and free-q, on the grid by hand, with particles against the grid."""
    emu, sets, rec = standins()
    v = S.seen(stream("P20_s9600_k900", batches=30))
    o, T_ = O.Ours(v, emu, rec), len(v.theta)
    r = o.free()
    ok("free and free-q, particles and grid, for every emulator, one estimate per batch, three weights each", set(r) == {A, E1, E2} and all(set(q) == {*O.FREE, "weights", "weights grid"} for q in r.values()) and all(
        len(q[w]) == T_ for q in r.values() for w in O.FREE) and all(np.shape(q[w]) == (3, T_) for q in r.values() for w in ("weights", "weights grid")) and O.STEPS == (0.05, None, 2.0))
    e, x = D.emulator(), np.linspace(1, 30, 1201)        # by hand in minutes, dense matrices, nothing of the package or of recall_grid
    d = x[1] - x[0]
    cell = np.r_[0.5, np.ones(1199), 0.5] * d / 29.0
    from scipy.stats import norm
    for k, u in ((A, A), (E1, sets[E1])):
        LL = []
        for b in v.batches:
            sse = ((b["y"][None] - M.curves(u, b["x"], e.theta_s(x))) ** 2).sum(1)
            LL.append(-0.5 * sse / max(0.01, sse.min() / len(b["y"])))
        means, z = [], []
        for q in (0.05, 0.4833, 2.0):
            K_ = norm.pdf(x[None, :], x[:, None], q) * (cell * 29.0)[None, :]
            K_ = 0.98 * K_ / K_.sum(1, keepdims=True) + 0.02 * cell[None, :]
            p, mq, zq = cell.copy(), [], []
            for t, l in enumerate(LL):
                w = (p @ K_ if t else p) * np.exp(l - l.max())
                zq.append(math.log(w.sum()) + l.max())
                p = w / w.sum()
                mq.append(float(p @ x))
            means.append(mq)
            z.append(zq)
        W = np.empty((3, T_))
        for t in range(T_):                              # every past evidence, the batch's own included, equal prior weights, nothing forgotten
            s = [sum(z[i][:t + 1]) for i in range(3)]
            W[:, t] = np.exp(np.array(s) - max(s)) / sum(math.exp(a - max(s)) for a in s)
        mix = [sum(W[i, t] * means[i][t] for i in range(3)) for t in range(T_)]
        far = [np.abs(np.subtract(a, b)).max() for a, b in ((means[1], r[k]["free grid"]), (mix, r[k]["free-q grid"]), (W, r[k]["weights grid"]))]
        ok(f"{k}, on the grid by hand in minutes from the definitions: free (q 0.4833 alone), the weights, free-q; largest differences {far[0]:.4f}, {far[1]:.4f} min and {far[2]:.4f}", far[0] < 0.01 and far[1] < 0.02 and far[2] < 0.01
           and np.abs(np.subtract(mix, means[1])).max() > 0.02)
    ok("the weights by loops: they start from the first batch's evidence, add up to 1 and are not one step's", near(O.weights([[1.0, 2.0], [0.0, 5.0]]), [[math.e / (math.e + 1), math.exp(3) / (math.exp(3) + math.exp(5))],
       [1 / (math.e + 1), math.exp(5) / (math.exp(3) + math.exp(5))]], 1e-12) and near(np.sum(r[A]["weights"], 0), np.ones(T_), 1e-12) and near(O.weights([[-9e4, -9e4], [-9e4 - 1, -9e4]])[0], [math.e / (math.e + 1)] * 2, 1e-9))
    rm = lambda a, b: float(np.sqrt(np.mean(np.square(np.subtract(a, b)))))
    reps = {k: [o.free([k], i, grid=False)[k] for i in range(n)] for k, n in ((A, 4), (E1, 2))}
    for k in (A, E1):
        for w in O.FREE[:2]:
            g = np.array(r[k][f"{w} grid"])
            dd = np.array([q[w] for q in reps[k]]) - g
            score = [rm(q[w], v.theta) - rm(g, v.theta) for q in reps[k]]
            ok(f"{k}, {w}: {len(dd)} repetitions of the particle filter are {rm(dd, 0):.3f} min from the grid's estimates (at most {np.abs(dd).max():.2f}), RMSE minus the grid's {min(score):+.4f} to {max(score):+.4f}", rm(dd, 0) < 0.08 and max(map(abs, score)) < 0.02
               and len({tuple(q[w]) for q in reps[k]}) == len(dd), f"{rm(dd, 0)} {score}")
    ok("... the stream's own repetition is the first; free is the second of free-q's filters", reps[A][0] == {w: r[A][w] for w in ("free", "free-q", "weights")} and list(reps[A][0]) == ["free", "free-q", "weights"])
    whole_ = [PF.Whole(o.sh, E1, sets[E1], PF.key(v.part, v.seed, v.split, 0), T_, i, q) for i, q in enumerate(O.STEPS)]
    ok("... three filters with random numbers of their own, q in minutes, 1,024 particles, evidence of every step", whole_[1].mean == r[E1]["free"] and near((O.weights([p.z for p in whole_]) * np.array([p.mean for p in whole_])).sum(0), r[E1]["free-q"], 1e-12)
       and len({p.mean[0] for p in whole_}) == 3 and all(len(p.z) == T_ for p in whole_))
    dz = np.abs(np.subtract([p.z for p in whole_], z)).max(1)                      # z: by hand above, of the same emulator, the last of the loop
    ok("... their log evidence of every batch is that by hand on the grid, at the changes too, where a filter that starts again would be log 50 = 3.9 higher",
       k == E1 and [int(a) for a, _ in v.segments] == [0, 10, 20] and dz.max() < 1.0, str(dz))
    L0 = [o.sh.L[E1][t] for t in (0, 7)]
    pf = PF.Filter(o.sh, E1, sets[E1], (1, 2))
    pts = GA.grid_of(o.sh.prob, 1201).x
    ok("... a particle's likelihood is the grid's at the same theta", all(near(pf.loglik(t, pts[:, None]), l, 1e-7) for t, l in zip((0, 7), L0)) and float(PF.Filter(o.sh, A, None, (1, 2), q=2.0).q[0]) * o.sh.prob.err_scale == 2.0
       and abs(float(pf.q[0]) * o.sh.prob.err_scale - 0.4833) < 5e-5 and pf.h == 0.02)
    b = O.Ours(v, emu, rec)
    ok("... no boundaries go in: the same without the stream's segments, levels and visits", b.free([E2]) == {E2: r[E2]} and O.Ours(SimpleNamespace(**dict(vars(v), segments=[], level=None, visits=[], theta=np.zeros(T_))), emu, rec).free([E2]) == {E2: r[E2]})
    ok("... and the seconds of each are counted, those of the three filters under free-q", set(b.seconds) == {(E2, w) for w in O.FREE} and b.seconds[E2, "free-q"] > 1.5 * b.seconds[E2, "free"] > 0)
    w = S.seen(stream("MODE0_p1", batches=20))
    m = O.Ours(w, emu, rec).free([A, E1])
    ok("... on MODE0 too, with another repetition for another particle seed and the same grid", all(len(m[k][q]) == 20 for k in m for q in O.FREE) and (lambda n: n["free"] != m[A]["free"] and n["free grid"] == m[A]["free grid"])(O.Ours(S.seen(stream("MODE0_p0", batches=20)), emu, rec).free([A])[A])
       and all(abs(rm(m[k][q], w.theta) - rm(m[k][f"{q} grid"], w.theta)) < 0.05 for k in m for q in ("free", "free-q")))


def law_by_hand(LL: np.ndarray, x: np.ndarray) -> float:
    """Mean, minutes, of the density proportional to exp(sum of LL) on [1, 30] with a uniform prior, trapezoid rule."""
    e = D.emulator()
    s = LL.sum(0)
    p = np.exp(s - s.max())
    w = np.r_[0.5, np.ones(len(x) - 2), 0.5]
    return float((w * p * (x * e.theta_sd + e.theta_mu)).sum() / (w * p).sum())


def t_ours():
    (emu, _, rec), st = standins(), stream("R4_s9600_k900", batches=108)       # nine visits of twelve batches, three of them to a level seen before
    v = S.seen(st)
    ours = O.Ours(v, emu, rec)
    r = ours.run(v.segments, constant=True)
    a, _ = F.record(v, emu)
    l = SC.laws(emu.names, a)
    ok("the grid beside our filter is v5.21's bit for bit, for A and every ensemble: flat, veto, noise, where the rule fired", all(same(r[k]["flat grid"], l[k][0][:, 0]) and same(r[k]["veto grid"], l[k][1][:, 0])
                                                                                                                  and same(r[k]["fired"], a["fired"]) for k in emu.names) and all(same(ours.s2[k], s) for k, s in zip(emu.names, a["s2"])))
    ok("... and history is used, not always, and with the emulator's own evidence", all(0 < sum(r[E1][u]) < len(v.theta) and r[E1][u] != r[A][u] and not any(r[E1][u][:12]) for u in ("used", "used grid")))
    arm = lambda k, net: PF.Arm(ours.sh, k, net, PF.key(v.part, v.seed, v.split))
    rows, _ = GA.run(ours.sh, v.segments, {A: arm(A, None), E1: arm(E1, standins()[1][E1])})
    bad = []
    for k in (A, E1):
        use = {}
        for i, q in enumerate(rows):                     # by loops: the history goes in where the rule fires and lam > 1/3; from n = 7 on what n = 6 has decided
            o = q["out"][k]
            use[q["seg"]] = (o["borrow"] is not None and o["ev"] > 1 / 3) if q["n"] <= 6 else use[q["seg"]]
            bad += [i] * ([r[k]["flat"][i], r[k]["veto"][i], r[k]["used"][i]] != [o["flat"][0], (o["borrow"] if use[q["seg"]] else o["flat"])[0], use[q["seg"]]])
    ok("our filters are the particle filter, one seed per stream; the veto by hand from its own evidence, the choice of n = 6 kept", not bad and r[E1]["flat"] != r[E1]["flat grid"] and r[A]["veto"] != r[A]["veto grid"], str(bad[:5]))
    far = max(np.abs(np.subtract(r[k][w], r[k][f"{w} grid"])).max() for k in emu.names for w in ("flat", "veto") for m in [np.equal(r[k]["used"], r[k]["used grid"])] if m.all() or w == "flat")
    ok("... within the Monte Carlo error of the grid's", far < 0.5, str(far))
    x, bad = GA.grid_of(GA.C.context().prob, 1201).x, []
    for k in (A, E1):
        for tau, n in v.segments[:3]:
            LL = np.array([ours.sh.L[k][t] for t in range(tau, tau + n)])
            bad += [abs(law_by_hand(LL[:i + 1], x) - r[k]["constant"][tau + i]) for i in range(n)]
    ok("constant theta by hand: uniform prior at the segment's first batch, the product of its batches' likelihoods up to now", max(bad) < 1e-9, str(max(bad)))
    first = [tau for tau, _ in v.segments]
    ok("... so it is the grid's flat at every first batch, and another number afterwards", all(near([r[k]["constant"][t] for t in first], [r[k]["flat grid"][t] for t in first], 1e-12) for k in emu.names)
       and np.abs(np.subtract(r[A]["constant"], r[A]["flat grid"])).max() > 0.1)
    again = ours.run(O.segments_from(first, len(v.theta)), constant=True)
    ok("alarms at the true changes give the filters with known boundaries, from the same object", again == r)
    at = [t + 2 for t in first[1:]]
    d = ours.run(O.segments_from(at, len(v.theta)), constant=False)
    t = at[0]
    LL = ours.sh.L[E1]
    for w, tol in (("flat", 0.03), ("flat grid", 1e-9)):
        ok(f"alarms two batches late, {w}: until the alarm the old segment goes on, unchanged; at the alarm the filter starts from the prior with that batch alone", d[E1][w][:first[1]] == r[E1][w][:first[1]]
           and abs(d[E1][w][t] - law_by_hand(LL[t][None], x)) < tol and abs(d[E1][w][t - 1] - law_by_hand(LL[t - 1][None], x)) > 0.05 and "constant" not in d[E1])
    one = O.Ours(v, N.Emulators())
    ok("... a run for some of the emulators gives the same numbers", ours.run(v.segments, True, only=[E2])[E2] == r[E2] and list(ours.run(v.segments, True, only=[E2])) == [E2] and one.run(v.segments, True)[A] == r[A])
    late = F.Shared(v.batches, N.Emulators())
    rows, _ = GA.run(late, v.segments, {"grid": F.Arm(late, A, v.theta), "particles": PF.Arm(late, A, None, PF.key(v.part, v.seed, v.split))})
    ok("... and handing them the batches one by one too", all([q["out"][k]["flat"][0] for q in rows] == r[A][w] for k, w in (("grid", "flat grid"), ("particles", "flat"))))
    ok("the seconds of every emulator and filter are counted", set(ours.seconds) == {(k, w) for k in emu.names for w in ("particles", "grid", "constant")} and min(ours.seconds.values()) > 0)
    w = SimpleNamespace(**dict(vars(v), real=True))
    ok("E on responses of the plant only with the freeze record of a study", refused(lambda: O.Ours(w, emu, rec), "no network of E meets") and refused(lambda: O.Ours(w, emu), "no network of E meets"))
    ok("a filter with another emulator's name is refused", refused(lambda: PF.Arm(ours.sh, E2, standins()[1][E1], (1, 2)), "not that emulator") and refused(lambda: PF.Arm(ours.sh, E2, None, (1, 2)), "not that emulator"))
    with patched((EM, "HIGH", 29.0)):
        ok("a grid that is not inside the clipping is noticed", refused(O.same_grid, "not inside"))


def t_plant():
    """Our filters with A on the plant's responses: constant theta against the diagnosis of consultation 30."""
    err = {}
    for u in (u for u in S.units() if u.arm == "P20"):
        st = S.make(u, True)
        r = O.Ours(S.seen(st), N.Emulators()).run(S.seen(st).segments, True)[A]
        s = json.loads((C.ROOT / C.OUT / "runs" / f"ours_P20_s{u.seed}_k{u.split}.json").read_text())
        err[u.name] = np.abs(np.subtract(r["flat"], s["theta"]["flat"])).max(), abs(X.score(r["flat"], s["truth"], s["segments"], s["truth"])["rmse"] - C.metrics(s["theta"]["flat"], s["truth"], s["segments"])["rmse"])
    ok("flat with A on P20 is s13's particle filter up to the Monte Carlo noise of both", max(v[0] for v in err.values()) < 0.6 and max(v[1] for v in err.values()) < 0.03, str(err))
    for name, want in (("PAPER_p0", (0.695, 0.692)), ("MODE0_p0", (0.872, 0.769))):                              # the exact grid of the independent review, from other code
        v = S.seen(stream(name, True))
        r = O.Ours(v, N.Emulators()).free()[A]
        got = [float(np.sqrt(np.mean(np.square(np.subtract(r[f"{w} grid"], v.theta))))) for w in ("free", "free-q")]
        ok(f"free and free-q with A on {v.part}, the grid: {got[0]:.4f} and {got[1]:.4f} min, the independent review's {want[0]} and {want[1]} to its last digit", max(abs(a - b) for a, b in zip(got, want)) < 0.00051, str(got))


def t_study():
    """E as the study loads it, on the plant's responses, against v5.21's own filter for the same stream."""
    if not all((V.ROOT / V.R.FOLDERS[0] / f).is_file() for f in ("report.json", "report.md", "freeze.json", "E_52100.npz")):
        print("SKIP  t_study: v5.21 has not ended here")
        return
    count = lambda plan: ([len(V.jobs(p, plan)) for p in V.PARTS], sum(len(V.job_of(n, plan)[3]) * len(G.cells(p, V.job_of(n, plan)[1], plan["stage"])) for p in V.PARTS[1:-1] for n in V.jobs(p, plan)))
    plan, src = V.launch(dict(stage=1), True)
    ok("the study's stage 1: no ensemble and no source, 26 runs of a method, 201 jobs, 888 runs of the paper's methods", plan["ensembles"] == plan["all_cells"] == [] and src == {} and len(plan["units"]) == 26 and count(plan) == ([26, 48, 48, 30, 48, 1], 888) and plan["plant"] and plan["tables"])
    plan, src = V.launch(dict(stage=2), True)
    ok("... stage 2: the five ensembles, 12 runs of a method, 265 jobs, 882 runs of the paper's methods", plan["ensembles"] == plan["all_cells"] == [f"E {v}" for v in (52100, 52120, 52140, 52160, 52180)] and len(plan["units"]) == 12 and count(plan) == ([12, 108, 0, 36, 108, 1], 882)
       and plan["plant"] is True and plan["tables"] and len(src["networks"]) == 25)
    use, n, far = [plan["ensembles"][0], plan["ensembles"][-1]], 0, []
    emu, sets, rec = V.loaded(dict(source=src, seeds=plan), use)
    theirs = N.Emulators(V.R.load_networks(V.ROOT / V.R.FOLDERS[0], rec, (N.NINE,)))
    for name in ("PAPER_p0", "P20_s1080_k400", "R4_s1080_k400"):
        st = stream(name, True)
        v = S.seen(st)
        o, (a, _) = O.Ours(v, emu, rec), F.record(v, theirs, rec)
        r, l = o.run(v.segments, True), SC.laws(theirs.names, a)
        n += sum(4 * len(v.theta) * all(same(p, q) for p, q in ((r[k]["flat grid"], l[k][0][:, 0]), (r[k]["veto grid"], l[k][1][:, 0]), (o.s2[k], a["s2"][i]), (r[k]["fired"], a["fired"]))) for i, k in enumerate(theirs.names))
        far += [float(np.sqrt(np.mean(np.square(np.subtract(r[k]["flat"], r[k]["flat grid"]))))) for k in use]
    ok(f"flat, veto, noise and firing with E on the grid are v5.21's own filter on s13's streams bit for bit: {n:,} values", n == 4 * 3 * (60 + 60 + 288))
    ok(f"... and our particle filter with E keeps to that grid: root mean square distance at most {max(far):.3f} min over a stream", len(far) == 6 and max(far) < 0.06, str(far))
    w = RS.make("P20", 1080, 400, True)
    v = S.seen(stream("P20_s1080_k400", True))
    ok("... P20 is v5.21's stream too, made by its own function", all(same(p["x"], q["x"]) and same(p["y"], q["y"]) for p, q in zip(w.batches, v.batches)) and len(w.batches) == len(v.batches) and w.segments == v.segments
       and same(w.theta, v.theta) and list(w.visits) == list(v.visits))
    short, e = stream("P20_s1080_k400", True, 6), sets[use[0]]
    q = M.run("C-E", "matched", e, short, M.scales(e, short.batches), rec)
    ok("the paper's runner takes E to the plant's responses with the study's record, and not without it", len(q["theta"]) == 6 and q["emulator"] == use[0] and refused(lambda: M.run("C-E", "matched", e, short), "no network of E meets"))


# ------------------------------------------------------------------------------------------------ scores
def made(seed: int = 5, arms=("PAPER", "R4"), ens=("E 1", "E 2", "E 3", "E 4", "E 5"), shift=None, stage: int = 3) -> tuple:
    """(book, plan) of a small design with made-up errors on the true segments of the streams."""
    r = np.random.default_rng(seed)
    plan = dict(stage=stage, tables=True, plant=False, units=[list(u) for u in DEV if u.arm in arms] + [["R4", 9601, 910, 910], ["R4", 9601, 911, 911], ["R4", 9600, 901, 901]] * ("R4" in arms) + [["P20", 9601, 910, 910], ["P20", 9602, 920, 920]] * ("P20" in arms), arms=list(arms), methods=list(M.METHODS),
                ensembles=list(ens), all_cells=list(ens[::2] if stage == 3 else ens))
    book = {}
    for arm, laws in U.wanted(plan).items():
        for law, emus in laws.items():
            for e, runs in emus.items():
                for run in sorted(runs, key=str):
                    v = {k: float(x) for k, x in zip(X.keys(arm), r.uniform(0.5, 1.5, len(X.keys(arm))))}
                    if shift:
                        v["rmse"] = shift(arm, law, e, run)
                    book.setdefault(arm, {}).setdefault(law, {}).setdefault(e, {})[run] = v
    return book, plan


def apart_of(book: dict) -> dict:
    """Made-up distances of our particle filter's trajectories from the grid's, for scores.references."""
    return {(a, w, e): {k: 0.01 * (i + 1) for i, k in enumerate(sorted(runs, key=str))} for a, laws in book.items() for w, es in laws.items() if X.on_grid(w) in laws and "grid" not in w for e, runs in es.items()}


def t_scores():
    st = stream("R4_s9600_k900")
    seg, tr = C.segments_of(st), C.truth_minutes(st)
    est = tr + np.random.default_rng(8).normal(0.2, 1, len(tr))
    goal = tr + np.array([{5: 0.4, 10: -0.3, 15: 0.1, 20: 0.7, 25: -0.2, 30: -1.0}[int(round(v))] for v in tr])
    q, err = X.score(est, tr, seg, goal), est - tr
    first, rev, n = [], [], 0
    for i, s in enumerate(seg):
        for j in range(min(3, s["len"])):
            (rev if s["revisit"] else first if i else []).append(abs(err[s["tau"] + j]))
    mid = [e for e, t in zip(err, tr) if 9.9 < t < 25.1]
    lv = [e for e, t in zip(err, tr) if abs(t - 15) < 0.1]
    ok("the scores of a run by loops: RMSE and MAE over all batches; the first three batches of new and of returning levels, without the first segment; 10-25 min; a level", near(
        [q[k] for k in ("rmse", "mae", "first", "rev", "rmse 10-25", "mae 10-25", "rmse 15", "mae 15", "bias 15")],
        [math.sqrt(np.mean(err ** 2)), np.mean(np.abs(err)), np.mean(first), np.mean(rev), math.sqrt(np.mean(np.square(mid))), np.mean(np.abs(mid)), math.sqrt(np.mean(np.square(lv))), np.mean(np.abs(lv)), np.mean(lv)], 1e-12)
       and set(q) == set(X.KEYS))
    bins, pb = {k: [] for k in X.SINCE}, {k: [] for k in X.SINCE}
    for i, s in enumerate(seg):
        for j in range(s["len"]):
            t = s["tau"] + j
            k = "start" if i == 0 else str(j + 1) if j < 3 else "4+"
            bins[k].append(err[t] ** 2)
            pb[k].append((est[t] - goal[t]) ** 2)
    ok("... by batch since the change by loops: first, second, third, fourth and later, the stream's first segment apart; they add up to the whole", near([q[f"rmse n {k}"] for k in X.SINCE], [math.sqrt(np.mean(bins[k])) for k in X.SINCE], 1e-12)
       and [len(bins[k]) for k in X.SINCE] == [seg[0]["len"], *[len(seg) - 1] * 3, len(tr) - seg[0]["len"] - 3 * (len(seg) - 1)] and near(sum(map(sum, bins.values())) / len(tr), q["rmse"] ** 2, 1e-12))
    pe = est - goal
    ok("... and all of it against the projected target of every batch's level", near([q["projected rmse"], q["projected mae"], *(q[f"projected rmse n {k}"] for k in X.SINCE)], [math.sqrt(np.mean(pe ** 2)), np.mean(np.abs(pe)), *(math.sqrt(np.mean(pb[k])) for k in X.SINCE)], 1e-12)
       and near([q["projected first"], q["projected rev"]], [np.mean([abs(pe[s["tau"] + j]) for i, s in enumerate(seg) for j in range(min(3, s["len"])) if i and not s["revisit"]]), np.mean([abs(pe[s["tau"] + j]) for s in seg for j in range(min(3, s["len"])) if s["revisit"]])], 1e-12))
    ok("... a stream without segments: RMSE, MAE and bias against the batch's truth alone", X.score([3.0, 5.0], [2.0, 8.0], [], None) == dict(rmse=math.sqrt(5), mae=2.0, bias=-1.0) and X.keys("MODE0") == X.DRIFT_KEYS and X.keys("PAPER") == X.KEYS)
    ok("the runs' names: PAPER and MODE0 by particle seed, the others by stream seed and split", [X.run_of(unit(n)) for n in ("PAPER_p1", "MODE0_p1", "R4_s9600_k900")] == [(None, None, 1), (None, None, 1), (9600, 900, 900)])
    d = {(1080, 400, 400): 1.0, (1080, 401, 401): 3.0, (1081, 410, 410): 10.0}
    ok("splits within a stream seed first, then the stream seeds, all alike; on PAPER the particle seeds", X.mean(d) == 6.0 and X.mean({(1080 + i, 400 + 10 * i, 400 + 10 * i): float(3 ** i) for i in range(3)}) == 13 / 3 and X.mean({(None, None, k): float(k) for k in range(4)}) == 1.5)
    book, plan = made()
    ens, five = plan["ensembles"], plan["all_cells"]
    g = X.gains(book, "PAPER", "RRA matched", ens, "rmse")
    pairs = {e: [book["PAPER"]["RRA matched"][A][(None, None, p)]["rmse"] - book["PAPER"]["RRA matched"][e][(None, None, p)]["rmse"] for p in (0, 1)] for e in ens}
    m = [np.mean(v) for v in pairs.values()]
    ok("the gain of E over A, paired by particle seed: mean, SD, range and number above 0 over the ensembles", near([g["E"][k] for k in ("mean", "sd", "min", "max")], [np.mean(m), np.std(m, ddof=1), min(m), max(m)], 1e-12)
       and g["E"]["above"] == sum(v > 0 for v in m) and g["E"]["n"] == 5 and near([g["each"][e] for e in ens], m, 1e-12))
    ok("... and apart from it the SD between the particle seeds inside an ensemble, of the paired differences", near(g["inside"], math.sqrt(np.mean([np.var(v, ddof=1) for v in pairs.values()])), 1e-12) and AC in g["each"] and A not in g["each"])
    odd = copy.deepcopy(book)
    odd["PAPER"]["RRA matched"]["E 2"][(None, None, 7)] = odd["PAPER"]["RRA matched"]["E 2"].pop((None, None, 1))
    ok("... runs that are not the same are no pairs", refused(lambda: X.gains(odd, "PAPER", "RRA matched", ens, "rmse"), "not on the same runs"))
    for part, (a, b) in dict(whole=("C-E matched", "veto"), filter=("C-E matched", "flat"), recall=("flat", "veto")).items():
        v = X.gaps(book, "R4", "C-E", part, ens, "rmse")
        val = lambda law, e: np.mean([np.mean([w["rmse"] for (s, *_), w in book["R4"][law][e].items() if s == seed]) for seed in (9600, 9601)])
        gap = {e: val(a, e) - val(b, e) for e in (A, AC, *ens)}
        ok(f"{part}: {a} - {b} under every emulator, and its change against A", near([v["gap"]["each"][e] for e in gap], list(gap.values()), 1e-12) and near([v["interaction"]["each"][e] for e in (AC, *ens)], [gap[e] - gap[A] for e in (AC, *ens)], 1e-12)
           and near(v["interaction"]["E"]["mean"], np.mean([gap[e] - gap[A] for e in ens]), 1e-12))
    c = X.chain(book, "PAPER", "B-E", five, "rmse")
    v = lambda law, e: np.mean([w["rmse"] for w in book["PAPER"][law][e].values()])
    ok("on PAPER our particle filter's runs are paired with the methods' of the same particle seed, and the one run of constant theta stands beside each", len(book["PAPER"]["veto"][A]) == 2 and set(book["PAPER"]["constant"][A]) == {X.ONE}
       and X.difference(book, "PAPER", [(1, "B-E matched", A), (-1, "veto", A)], "mae") == {(None, None, p): book["PAPER"]["B-E matched"][A][None, None, p]["mae"] - book["PAPER"]["veto"][A][None, None, p]["mae"] for p in (0, 1)}
       and X.difference(book, "PAPER", [(1, "veto", A), (-1, "constant", A)], "mae") == {(None, None, p): book["PAPER"]["veto"][A][None, None, p]["mae"] - book["PAPER"]["constant"][A][X.ONE]["mae"] for p in (0, 1)})
    for order, cells in (("boundaries first", ("published", "boundaries", "both", "fixed", "matched")), ("prior first", ("published", "prior", "both", "fixed", "matched"))):
        laws = [*(f"B-E {k}" for k in cells), "flat", "veto"]
        ok(f"the chain, {order}: every step, and together published - veto", all(near(s["each"][e], v(p, e) - v(q_, e), 1e-12) for s, p, q_ in zip(c[order], laws, laws[1:]) for e in (A, AC, *five)) and len(c[order]) == 6
           and near(sum(s["each"][A] for s in c[order]), v("B-E published", A) - v("veto", A), 1e-12))
    ok("... the steps are called what they are", [s["step"] for s in c["boundaries first"][:4]] == ["detected -> true boundaries", "prior [3, 21] -> [1, 30]", "noise 0.05 -> 0.10", "noise 0.10 -> adaptive"]
       and [s["step"] for s in c["prior first"][:2]] == ["prior [3, 21] -> [1, 30]", "detected -> true boundaries"])
    ok("... crossed: what the boundaries bring second minus what they bring first, the same for the prior", all(near(c["crossed"]["each"][e], (v("B-E prior", e) - v("B-E both", e)) - (v("B-E published", e) - v("B-E boundaries", e)), 1e-12)
                                                                                                    and near(c["crossed"]["each"][e], c["prior first"][1]["each"][e] - c["boundaries first"][0]["each"][e], 1e-12)
                                                                                                    and near(c["crossed"]["each"][e], c["boundaries first"][1]["each"][e] - c["prior first"][0]["each"][e], 1e-12) for e in (A, *five)))
    e5 = X.ends(book, "PAPER", "B-E", five, "rmse")
    ok("contrasts between endpoints on the ensembles that have all cells", e5["published -> matched"]["E"]["n"] == 3 and near(e5["published -> matched"]["E"]["mean"], np.mean([v("B-E published", e) - v("B-E matched", e) for e in five]), 1e-12)
       and near(e5["matched -> flat"]["each"][A], v("B-E matched", A) - v("flat", A), 1e-12) and near(e5["published -> veto"]["each"][A], v("B-E published", A) - v("veto", A), 1e-12)
       and near(e5["constant -> flat"]["each"][A], v("constant", A) - v("flat", A), 1e-12))
    dt = X.detected(book, "PAPER", "RRA", five, "rmse")
    ok("ours with their alarms: against their own run with these alarms, and against the known boundaries", near(dt["RRA - veto"]["each"][A], v("RRA prior", A) - v("veto @RRA", A), 1e-12) and near(dt["flat: alarms - known"]["each"][A], v("flat @RRA", A) - v("flat", A), 1e-12))
    ok("the three outcomes: a direction needs the mean and 16 of 20 ensembles", X.label([-1.0] * 16 + [0.1] * 4) == "theirs larger" and X.label([-1.0] * 15 + [0.1] * 5) == "gains alike" and X.label([1.0] * 16 + [-0.1] * 4) == "ours larger"
       and X.label([-0.1] * 16 + [9.0] * 4) == "gains alike" and X.label([0.0] * 20) == "gains alike")
    want = U.wanted(plan)
    X.complete(book, want)
    less, more, no = copy.deepcopy(book), copy.deepcopy(book), copy.deepcopy(book)
    less["R4"]["veto @C-E"]["E 3"].popitem()
    more["R4"]["C-E both"]["E 2"] = more["R4"]["C-E both"]["E 1"]
    no["PAPER"]["flat"][A][None, None, 1].pop("rev")
    ok("the book has to be the design's: a run less, an ensemble more, a score less, a stream less", refused(lambda: X.complete(less, want), "R4, veto @C-E under E 3") and refused(lambda: X.complete(more, want), "more laws or emulators")
       and refused(lambda: X.complete(no, want), "PAPER, flat under A") and refused(lambda: X.complete({"R4": book["R4"]}, want), "PAPER"))
    runs = [dict(outside=[0.0, 0.02, 0.5], low=[3, 2, -1], high=[9, 31, 20]), dict(outside=[0.0, 0.0, 0.005], low=[4, 4, 4], high=[8, 8, 8])]
    o = X.outside(runs, [[5, 5, 30], [5, 5, 30]])
    ok("the masses outside by hand", near([o[k] for k in ("mean", "worst", "share", "low", "high")], [0.525 / 6, 0.5, 2 / 6, -1, 31], 1e-12) and near([o["level"]["5"], o["level"]["30"]], [0.005, 0.2525], 1e-12))


def t_nobody():
    """No change point given: the limit against the grid, the best setting, what may be set against ours."""
    book, plan = made(arms=("PAPER", "R4", "MODE0"))
    ens, five = plan["ensembles"], plan["all_cells"]
    for arm, laws in book.items():                       # our particles within the limit of the grid, on average over the runs, not in every run
        for w in [w for w in laws if X.on_grid(w) in laws and "grid" not in w]:
            for e, runs in laws[w].items():
                g = laws[X.on_grid(w)][e]
                for i, (k, x) in enumerate(sorted(runs.items(), key=str)):
                    x["rmse"] = (g[X.ONE] if X.ONE in g else g[k])["rmse"] + (0.03 if i % 2 else -0.03) * (len(runs) > 1) + 0.0199
                    if len(runs) % 2:
                        x["rmse"] -= 0.0100
    same_, bad = X.withheld(book)
    ok("particles against grid: by the mean over the runs, not run by run; within 0.02 min nothing is withheld", bad == [] and same_ == book and X.LIMIT == 0.02, str(bad[:3]))
    off = copy.deepcopy(book)
    for x in off["PAPER"]["free"]["E 3"].values():
        x["rmse"] += 0.0002
    for x in off["R4"]["veto @C-E"][A].values():
        x["rmse"] -= 0.06
    keep = copy.deepcopy(off)
    cut, bad = X.withheld(off)
    ok("... above it in either direction, all numbers of that law, stream and emulator are, and no others; the book stays as it is", [b[:3] for b in bad] == [["PAPER", "free", "E 3"], ["R4", "veto @C-E", A]] and near([bad[0][3]], [0.0201], 1e-9) and bad[1][3] < -0.02 and off == keep
       and all(math.isnan(x) for a, w, e in (("PAPER", "free", "E 3"), ("R4", "veto @C-E", A)) for q in cut[a][w][e].values() for x in q.values())
       and all(cut[a][w][e] == off[a][w][e] for a in off for w in off[a] for e in off[a][w] if [a, w, e] not in [b[:3] for b in bad]))
    apart = apart_of(off)
    r = X.results(off, apart, plan["arms"], ens, five)
    n, q = r["PAPER"]["nobody"], r["PAPER"]
    ok("... then every mean and difference with them is open, the others are not; the reference keeps its numbers", all(math.isnan(v) for v in (n["values"]["free"]["rmse"]["E"]["mean"], n["against"]["free"]["B-E prior"]["rmse"]["E"]["mean"], n["known"]["free - flat"]["mae"]["each"]["E 3"]))
       and math.isfinite(n["values"]["free"]["rmse"]["each"][A]) and math.isfinite(n["against"]["free-q"]["B-E prior"]["rmse"]["E"]["mean"]) and near([q["reference"]["free"]["rmse"]["difference"]["each"]["E 3"]], [0.0201], 1e-9) and q["withheld"] == [["free", "E 3", bad[0][3]]]
       and r["MODE0"]["withheld"] == [])
    ok("... an outcome that needs them is not decided", X.label([-1.0] * 19 + [math.nan]) == "not decided" and X.label([-1.0] * 20) == "theirs larger")
    v = lambda arm, law, e, k="rmse": X.mean({p: x[k] for p, x in book[arm][law][e].items()})
    own = [w for w in book["R4"] if w.split(" ", 1)[0] in M.METHODS and w.split(" ", 1)[1] in {*M.OWN, *(c for s in M.SETTINGS.values() for c in s)}]
    ok("the configurations with their own detectors: four of three methods, and twelve settings", sorted(own) == sorted(X.unaided()) and len(own) == 24 and not any(w in own for w in ("B-E boundaries", "B-E both", "C-E fixed", "RRA matched")))
    for arm in ("PAPER", "R4"):
        top = X.best(book, arm, five)
        by = {A: {w: v(arm, w, A) for w in own}, AC: {w: v(arm, w, AC) for w in own if w.split(" ", 1)[1] in M.OWN}, "E": {w: np.mean([v(arm, w, e) for e in five]) for w in own if w.split(" ", 1)[1] in M.OWN}}
        ok(f"{arm}: the best of ALL configurations by the mean RMSE, RRA included, and the best of every method: A has 24, Ac and the five ensembles 12", all(top[who]["all"] == min(x, key=x.get) and all(top[who][m] == min((w for w in x if w.startswith(m)), key=x.get)
                                                                                                                                                     for m in M.METHODS) for who, x in by.items()) and [len(x) for x in by.values()] == [24, 12, 12])
    clean_ = X.results(book, apart, plan["arms"], ens, five)
    ok("on PAPER the published settings and every other cell with an own detector are set against ours, on R4 the best alone", set(M_ := clean_["PAPER"]["nobody"]["against"]["free"]) >= set(X.laws(M.OWN)) and set(clean_["R4"]["nobody"]["against"]["free"])
       == {x["all"] for x in clean_["R4"]["nobody"]["best"].values()} and X.DIRECT == ("PAPER", "P20") and list(clean_["PAPER"]["nobody"]["against"]) == ["free", "free-q"] and len(M_) <= 12 + 3)
    n = clean_["PAPER"]["nobody"]
    ok("theirs minus ours, paired by particle seed; free against flat with known changes; free-q against free", near([n["against"]["free-q"]["RRA prior matched"]["mae"]["each"]["E 3"]], [np.mean([book["PAPER"]["RRA prior matched"]["E 3"][None, None, p]["mae"] - book["PAPER"]["free-q"]["E 3"][None, None, p]["mae"]
        for p in (0, 1)])], 1e-12) and near([n["known"]["free - flat"]["rmse"]["each"][A], n["known"]["free-q - free"]["rmse"]["each"][AC]], [v("PAPER", "free", A) - v("PAPER", "flat", A), v("PAPER", "free-q", AC) - v("PAPER", "free", AC)], 1e-12)
       and n["against"]["free"]["B-E prior"]["rmse"]["E"]["n"] == len(five))
    t = X.unaided()[-1]
    ok("... a setting that ran with A alone has no mean over ensembles and no Ac", n["values"][t]["rmse"]["E"] is None and list(n["values"][t]["rmse"]["each"]) == [A] and math.isfinite(n["values"][t]["rmse"]["each"][A]))
    m = clean_["MODE0"]
    ok("MODE0: ours without boundaries against the published prior and the wide one, nothing else", set(m["values"]) == {"free", "free-q", *(f"{k} {c}" for k in M.METHODS for c in ("published", "prior"))} and set(m) == {"values", "against", "known", "reference", "withheld"}
       and near([m["against"]["free-q"]["C-E published"]["rmse"]["each"][A]], [v("MODE0", "C-E published", A) - v("MODE0", "free-q", A)], 1e-12) and set(m["reference"]) == {"free", "free-q"} and "rmse n 1" not in m["reference"]["free"])
    f = clean_["R4"]["reference"]["flat @RRA"]
    ok("the reference: RMSE, first batch after a change, and the mean distance of the trajectories", set(f) == {"rmse", "rmse n 1", "distance"} and near([f["distance"]["each"][A], f["rmse n 1"]["difference"]["each"][A]], [X.mean(apart["R4", "flat @RRA", A]),
       v("R4", "flat @RRA", A, "rmse n 1") - v("R4", "flat grid @RRA", A, "rmse n 1")], 1e-12) and f["distance"]["E"]["n"] == len(five))


# ------------------------------------------------------------------------------------------------ the report
def t_report():
    def shift(arm, law, e, run):                         # whole gap, change with E: B-E theirs larger, C-E alike, RRA ours larger
        k = 0 if e in (A, AC) else int(e[2:])
        return {"B-E matched": 1.0 - 0.3 * bool(k), "C-E matched": 0.9 - 0.1 * bool(k) + (0.05 if k % 2 else -0.05) * bool(k), "RRA matched": 1.2 - 0.02 * bool(k), "veto": 0.7 - 0.1 * bool(k), "flat": 0.75 - 0.1 * bool(k),
                "flat grid": 0.74 - 0.1 * bool(k) + 0.001 * k, "veto grid": 0.702 - 0.1 * bool(k), "free": 0.85 - 0.1 * bool(k) + 0.001 * k, "free grid": 0.845 - 0.1 * bool(k), "free-q": 0.81 - 0.1 * bool(k), "free-q grid": 0.811 - 0.1 * bool(k),
                "C-E warm-up 2": 1.2, "RRA prior matched": 1.3 - 0.2 * bool(k)}.get(law, 1.4 + 0.001 * k + 0.1 * len(law.split()[-1])) + 0.02 * (e == AC) * ("ours" not in P.names(law) and "grid" not in law and "@" not in law and law not in X.OURS)
    book, plan = made(arms=("PAPER", "R4", "MODE0"), ens=tuple(f"E {i}" for i in range(1, 11)), shift=shift)
    for arm, laws in book.items():                       # as in real runs, no revisits on PAPER
        for law in laws.values():
            for runs in law.values():
                for v in runs.values() if arm != "MODE0" else ():
                    v["rev"], v["projected rev"] = (math.nan, math.nan) if arm == "PAPER" else (v["rev"], v["projected rev"])
    ens, five, apart, arms = plan["ensembles"], plan["all_cells"], apart_of(book), ("PAPER", "R4")
    r = X.results(book, apart, plan["arms"], ens, five)
    one = dict(mean=0.01, worst=0.4, share=0.2, low=-2.0, high=33.0, level={str(v): 0.01 for v in X.LEVELS})
    case = {c: dict(n=5 + i, share=(5 + i) / 18, rmse=0.4 + i, mae=0.3 + i) for i, c in enumerate(M.CASES)}
    who = lambda w: (A, AC, "E") if w.split(" ", 1)[1] in M.CELLS else (A,)
    more = dict(mass={a: {w: {e: dict(one, level=None if a == "MODE0" else one["level"]) for e in (A, AC, "E")} for w in (X.laws(M.DRIFTING) if a == "MODE0" else dict.fromkeys((*X.laws(), *X.unaided())))} for a in plan["arms"]},
                alarms={a: {w: {e: 4.0 + 0.2 * (e == "E") + i / 10 for e in who(w)} for i, w in enumerate(X.unaided())} for a in arms}, cases={a: {w: {e: case for e in who(w)} for w in X.unaided()} for a in arms}, true=dict(PAPER=5, R4=23, MODE0=0),
                cost={("ours", "PAPER", w, k): [t, t + 0.2, t + 9.0] for w, t0 in (("free", 1.0), ("free-q", 3.0)) for k, t in ((A, t0), ("E", 10 * t0))},
                shares={a: {w: {A: [0.6, 0.35, 0.05], "E": [0.5, 0.3, 0.2]} for w in ("weights", "weights grid")} for a in plan["arms"]}, targets={a: {e: {str(v): v - 0.3 + 0.01 * i for v in X.LEVELS} for i, e in enumerate((A, *ens))} for a in arms})
    text = P.report(book, r, ens, five, more, 12345, {"responses": "x"}, True)
    ok("the report is whole, every table's rows as long as its head, no nan", whole(text) and "nan" not in text and "None" not in text)
    alike, theirs, ours = X.SENTENCES["gains alike"], "a better emulator helps this method of theirs more than ours", "a better emulator helps ours more than this method of theirs"
    ok("the outcome sentences: gains alike is the specification's word for word; the others say who is helped, not recall", f"Gains alike: {alike}" in V.spec() and X.SENTENCES == {"gains alike": alike, "theirs larger": theirs, "ours larger": ours} and "recall" not in str(X.SENTENCES) + str(X.MOVES))
    say = lambda word, a, e: X.sentence(dict(label=word, gap=dict(each={A: a}, E=dict(mean=e))))
    ok("... narrows and widens our advantage only where ours is ahead under A and under E", [say("theirs larger", *v) for v in ((0.3, 0.1), (0.3, -0.1), (-0.3, -0.4), (0.0, 0.1))] == [f"{theirs}; it narrows our advantage under matched information.", *[f"{theirs}."] * 3]
       and [say("ours larger", *v) for v in ((0.1, 0.3), (-0.1, 0.3), (-0.4, -0.3))] == [f"{ours}; it widens our advantage under matched information.", *[f"{ours}."] * 2] and say("gains alike", 1, 1) == alike)
    part = text[text.index("## What the outcome"):text.index("\n## PAPER")]
    ok("... one per stream and method, named, with the interaction and its components", all(f"- {a}, {m} against veto, matched, both told the change points: **{k.capitalize()}: {v}** Gap {P.g(z['each'][A])} min under A and {P.g(z['E']['mean'])} under E" in part for a in ("PAPER", "R4")
                                                                                     for m, k, v in (("B-E", "theirs larger", f"{theirs}; it narrows our advantage under matched information."), ("C-E", "gains alike", alike),
                                                                                                     ("RRA", "ours larger", f"{ours}; it widens our advantage under matched information.")) for z in [r[a]["gaps"][m]["whole"]["rmse"]["gap"]]) and part.count("filter part") == 6
       and not re.search(r"advantage of (the filter with )?recall", text), part)
    other = copy.deepcopy(r)
    for m in M.METHODS:
        for p in ("filter", "recall"):
            other["R4"]["gaps"][m][p]["rmse"]["label"] = "gains alike"
    lines = P.outcome(other, "R4")
    ok("... the sentence is the whole gap's: other outcomes of its two parts stand beside it and change nothing in it", [v.split("** Gap")[0] for v in lines] == [v.split("** Gap")[0] for v in P.outcome(r, "R4")] and all(v.count("(gains alike)") == 2 for v in lines))
    ok("what has to stay visible comes first: no confirmation, RRA's Table 1, B-E's median, the experts' masses, the count of the reproduction, the development banner", all(
        v in text[:text.index("## No change point")] for v in ("nothing here is a confirmation", "not to be set against published numbers", "Table 1 of the paper: 1.048", C.MASSNOTE, "12,345", "**DEVELOPMENT RUN")))
    real = P.report(book, r, ens, five, more, 1, {}, False)
    ok("... in a study with its words", "**RRA's Table 1 mean is not reproduced.**" in real and "reproduced only in the median" in real and "DEVELOPMENT" not in real)
    ok("the paper's published numbers stand beside A alone, before the tables", text.count("Table 1 of the paper: ") == 3 and "Table 1" not in text[text.index("## What the outcome"):]
       and text.count("Table 1 of the paper, Drifting: B-E 0.800, C-E 0.809, RRA 0.788.") == 1 and all("emulator A" in v for v in text.splitlines() if "Drifting:" in v))
    ok("headline streams first, each on its own; every ensemble has its row", text.index("\n## PAPER") < text.index("\n## R4") < text.index("\n## Every ensemble") and all(f"| {e} |" in text[text.index("## Every ensemble"):] for e in ens))
    ok("every arm that is given the change points is marked so, in every table", marks(text) == [] and len(marks(text.replace(P.TOLD, ""))) > 100, str(marks(text)[:5]))
    if os.environ.get("BRPC_V522_TEXT"):
        Path(os.environ["BRPC_V522_TEXT"]).write_text(text)
    ok("both orders and the crossed part are there, the early errors at revisits only where levels come back", text.count("| crossed: boundaries second minus first |") == 6 and text.count("**early MAE, revisits**") == 1 == text.count("| early MAE, revisits |") and text.count("| prior first |") == 12)
    def row(head: str, *start: str) -> list:
        """The cells of the first row under a heading whose first cells are these."""
        return next(c for v in text[text.index(head):].splitlines() for c in [[w.strip() for w in v.strip("|").split("|")]] if v.startswith("|") and all(a == b for a, b in zip(c, start)))
    q, name = r["PAPER"], P.names("B-E matched")
    v, g, w = q["values"]["B-E matched"]["rmse"], q["gains"]["B-E matched"]["rmse"], q["gaps"]["B-E"]["whole"]["rmse"]
    ok("... the numbers of a row are the results': the values", row("### PAPER, methods inside", name)[1:] == [f"{v['each'][A]:.3f}", f"{v['each'][AC]:.3f}", f"{v['E']['mean']:.3f}", f"{v['E']['sd']:.3f}", f"{v['E']['min']:.3f} to {v['E']['max']:.3f}"]
       and v["each"][A] != v["each"][AC])
    ok("... the gains", row("### PAPER, emulators inside", name)[1:] == [f"{g['each'][AC]:+.3f}", f"{g['E']['mean']:+.3f}", f"{g['E']['sd']:.3f}", f"{g['E']['min']:+.3f} to {g['E']['max']:+.3f}", "10 of 10", f"{g['inside']:.3f}"])
    c = row("### PAPER, the gap between them", "B-E", "whole gap, B-E - veto, both told the change points")
    ok("... the gaps and interactions", (c[2], c[3], c[7], c[8]) == (f"{w['gap']['each'][A]:+.3f}", f"{w['gap']['each'][AC]:+.3f}", f"{w['interaction']['each'][AC]:+.3f}", "theirs larger") and c[4] == P.spread(w["gap"]["E"], True)
       and c[5] == P.spread(w["interaction"]["E"], True) and c[6] == "10 of 10", str(c))
    c = row("### PAPER, the gap between them", "ours", "recall part, flat - veto, both told the change points")
    ok("... where nothing changes at all, no ensemble is above or below 0", (c[2], c[6], c[8]) == ("+0.050", "0 of 10", "gains alike") and "recall part +0.000 (gains alike)" in part, str(c))
    c, v5 = row("### PAPER, all configurations", P.names("C-E matched")), q["values"]["C-E matched"]["rmse"]
    ok("... the endpoints also over the ensembles that have all cells", c[3] == f"{np.mean([v5['each'][e] for e in five]):.3f}" != f"{v5['E']['mean']:.3f}" and c[5] == "10" and row("### PAPER, all configurations", P.names("B-E both"))[5] == "5", str(c))
    ch = q["chains"]["RRA"]["rmse"]
    ok("... the steps, both orders", all(row("### PAPER, from published", "RRA", o, P.contrast(s["step"]))[3:5] == [f"{s['each'][A]:+.3f}", f"{s['each'][AC]:+.3f}"] for o in X.ORDERS for s in ch[o][:2 if o == "prior first" else None])
       and row("### PAPER, from published", "RRA", "both")[3] == f"{ch['crossed']['each'][A]:+.3f}")
    dt = q["detected"]["C-E"]["rmse"]
    ok("... the replay", row("### PAPER, secondary", "C-E", AC)[2:] == [f"{more['alarms']['PAPER']['C-E prior'][AC]:.1f}", *(f"{dt[k]['each'][AC]:.3f}" for k in ("C-E prior", "flat @C-E", "veto @C-E", "flat", "veto")), f"{dt['C-E - veto']['each'][AC]:+.3f}", f"{dt['veto: alarms - known']['each'][AC]:+.3f}"])
    rf = q["reference"]["flat"]["rmse"]
    n1, far = q["reference"]["flat"]["rmse n 1"]["difference"], q["reference"]["flat"]["distance"]
    rng = lambda s, h: f"{h(s['mean'])} ({h(s['min'])} to {h(s['max'])})"
    ok("... the numerical reference: particles, grid, difference, distance of the trajectories, first batch after a change, under A and over the ensembles", row("### PAPER, numerical reference", P.names("flat"), A)[2:] == ["0.750", "0.740", "+0.010", "0.015", P.g(n1["each"][A])]
       and row("### PAPER, numerical reference", P.names("flat"), "E")[2:] == ["0.650", f"{rf['grid']['E']['mean']:.3f}", rng(rf["difference"]["E"], P.g), "0.015 (0.015 to 0.015)", rng(n1["E"], P.g)] and near(rf["difference"]["each"]["E 3"], 0.75 - 0.743, 1e-12) and near(far["each"][A], 0.015, 1e-12),
       str(row("### PAPER, numerical reference", P.names("flat"), "E")))
    rf = q["reference"]["veto @RRA"]["rmse"]
    ok("... for the replays too, on their own ensembles, and for free and free-q", len(q["reference"]) == 10 and rf["difference"]["E"]["n"] == len(five) and near(rf["difference"]["each"][A], np.mean([book["PAPER"]["veto @RRA"][A][k]["rmse"] - x["rmse"] for k, x in book["PAPER"][
        "veto grid @RRA"][A].items()]), 1e-12))
    other = copy.deepcopy(book)
    for laws in other.values():
        for law in laws:
            for x in (x for runs in laws[law].values() if "grid" in law for x in runs.values()):
                x["rmse"] += 0.001
    r2 = X.results(other, apart, plan["arms"], ens, five)
    cut = lambda res: json.dumps(U.clean({a: {k: v for k, v in x.items() if k != "reference"} for a, x in res.items()}))
    ok("the grid enters its own table and nothing else: no value, gain, gap, step, outcome or contrast", cut(r2) == cut(r) and r2["R4"]["reference"] != r["R4"]["reference"] and not any("grid" in w for w in r["R4"]["values"]))
    ok("what our filter is stands before the tables: 1,024 particles, a quarter redrawn, ten seeds on PAPER and MODE0 and one on a redraw; the grid a reference", all(v in text[:text.index("## No change point")] for v in ("1,024 particles", "redraws 25 %",
       "2 particle seeds on PAPER and MODE0, paired with those of the paper's methods, one on every redraw", "a numerical reference that no gap, step or outcome uses", "RMSE is that of a run, then the mean over runs", "Eq. 30")))
    _free(book, r, text, row, more, five, (ens, plan, apart))


def _free(book, r, text, row, more, five, rest):
    """The part of the report without change points."""
    head = text[text.index("## No change point"):text.index("### PAPER, no change point given: RMSE")]
    ok("nobody is given the change points: this part comes first, with what may be said of it", text.index("## No change point") < text.index("## What the outcome") and all(v in head for v in (
        "with their approximate result known", "they do not confirm", "evidence for recall", "pseudo-likelihood score", "It is chosen on the scored rows, so it favours the paper's methods", "outside its design", "1 / (lambda + run length in rows)",
        "They can restart in the batch that raises the alarm")))
    ok("... what free-q costs, from the runs' own seconds", "free-q costs three times what free does" in head and "A 1.2 and 3.2; E 10.2 and 30.2." in head, head[-1500:])
    ok("no text says that the paper's methods have to wait a batch, and MODE0 is nowhere the paper's main setting", not any(v in text.lower() for v in ("wait one batch", "have to wait", "one batch late", "main setting", "main stream")) and "the paper's drifting mode" in text)
    s = [v for v in head.splitlines() if v.startswith(("- PAPER", "- R4"))]
    val = lambda a, w: np.mean([np.mean([x["rmse"] for x in book[a][w][e].values()]) for e in five])
    ok("two sentences a stream, under A and under E; on R4 the lowest configuration alone, on PAPER the published settings too", len(s) == 4 and "as published" in s[0] and "as published" in s[1] and not any("as published" in v or "with prior" in v for v in s[2:]) and all(
        "Lowest of their 24 configurations: C-E, detector, prior [1, 30]: warm-up 2, noise 0.05, 1.200, that is +0.350 against free and +0.390 against free-q." in v and "free 0.850, free-q 0.810" in v for v in (s[0], s[2])) and all(
        f"Lowest of their 12 configurations: RRA, detector, prior [1, 30], adaptive noise, 1.100, that is {1.1 - val(a, 'free'):+.3f} against free and +0.390 against free-q." in v and f"free {val(a, 'free'):.3f}, free-q 0.710" in v for a, v in (("PAPER", s[1]), ("R4", s[3]))), "\n".join(s))
    gap = lambda a: text[text.index(f"### {a}, no change point given: theirs minus ours"):text.index(f"### {a}, {'every' if a in X.DIRECT else 'the lowest'} configuration with its own detector")]
    ok("... so do the tables of differences", gap("R4").count("\n| ") == 1 + 2 + 1 + 2 and gap("PAPER").count("\n| ") == 1 + 2 * 13 + 1 + 2 and "nothing but the lowest is set against ours" in gap("R4") and "nothing but" not in gap("PAPER") and all(P.names(f"{m} published") not in gap("R4") for m in M.METHODS))
    n = r["PAPER"]["nobody"]
    q, name = n["values"]["B-E prior fixed"]["rmse"], P.names("B-E prior fixed")
    ok("the numbers of a row are the results': values", row("### PAPER, no change point given: RMSE", name)[1:] == [P.f(q["each"][A]), P.f(q["each"][AC]), P.f(q["E"]["mean"]), P.f(q["E"]["sd"]), P.span(q["E"])] and q["each"][A] != q["each"][AC])
    q, d = n["against"]["free"]["B-E prior fixed"]["rmse"], [book["PAPER"]["B-E prior fixed"][A][None, None, p]["rmse"] - book["PAPER"]["free"][A][None, None, p]["rmse"] for p in (0, 1)]
    ok("... differences", row("### PAPER, no change point given: theirs minus ours", name, "free")[2:] == [P.g(q["each"][A]), P.f(np.std(d, ddof=1) / math.sqrt(2) * 2), "2 of 2", P.g(q["each"][AC]), P.spread(q["E"], True), f"{q['E']['above']} of {q['E']['n']}"] and q["each"][A] > 0)
    b = row("### PAPER, no change point given: theirs minus ours", "**lowest configuration of each column**", "free-q")
    ok("... the lowest of each column under its own emulator", [b[2], b[5]] == ["+0.390", P.g(n["against"]["free-q"][n["best"][AC]["all"]]["rmse"]["each"][AC])] and b[6].startswith("+0.390") and n["best"][A]["all"] == "C-E warm-up 2" and n["best"]["E"]["all"] == "RRA prior matched")
    c, t = row("### PAPER, every configuration", P.names("C-E warm-up 2") + " **"), text[text.index("### PAPER, every configuration"):text.index("### PAPER, by batch since")]
    ok("... all 24 configurations under A with their alarms, the lowest of every method and of all marked", c[1] == "1.200" and c[4] == f"{more['alarms']['PAPER']['C-E warm-up 2'][A]:.1f}" and t.count(" ** |") == 1 and t.count(" * |") == 2 and t.count("\n| ") == 25)
    q = n["values"]["RRA prior matched"]
    ok("... by batch since the change", row("### PAPER, by batch since the change", P.names("RRA prior matched"))[1:] == [f"{P.f(q[f'rmse n {k}']['each'][A])} / {P.f(q[f'rmse n {k}']['E']['mean'])}" for k in X.SINCE] and row("### PAPER, by batch since the change", P.names("C-E warm-up 2"))[1].endswith("/ -"))
    ok("... the change batches: at once, later, never, with the error of each", row("### PAPER, the change batch", P.names("B-E published"), "E")[2:] == ["28", "0.400", "33", "1.400", "39", "2.400"])
    q = {**n["values"], **r["PAPER"]["values"]}
    ok("... against the projected target: ours, constant theta, all cells and settings; the targets themselves", row("### PAPER, against the projected", P.names("veto"))[1:] == [f"{P.f(q['veto'][f'projected {k}']['each'][A])} / {P.f(q['veto'][f'projected {k}']['E']['mean'])}" for k in ("rmse", "mae", "first")]
       and row("### PAPER, against the projected", "A, Ac")[1:] == ["4.70", "9.70", "14.70", "19.70", "24.70", "29.70"] and row("### PAPER, against the projected", "E, mean of 10 (range)")[6] == f"{sum(29.7 + 0.01 * i for i in range(1, 11)) / 10:.2f} (29.71 to 29.80)"
       and len([v for v in text[text.index("### PAPER, against the projected"):].split("\n### ")[0].splitlines() if v.startswith("|")]) == 2 + 2 + 3 + 8 * 3 + 12 + 2 + 2)
    d = text[text.index("## MODE0"):text.index("## What the outcome")]
    x = r["MODE0"]["values"]["C-E prior"]["rmse"]
    ok("MODE0: its own section, values, differences, masses, the reference", row("## MODE0", P.names("C-E prior"))[1:4] == [P.f(x["each"][A]), P.f(x["each"][AC]), P.f(x["E"]["mean"])] and "### MODE0, theirs minus ours" in d and "### MODE0, numerical reference" in d and "### MODE0, posterior mass" in d
       and row("### MODE0, posterior mass", P.names("RRA prior"), A)[-2:] == ["-", "-"] and "MODE0" not in text[text.index("## What the outcome"):text.index("## Every ensemble")])
    ok("the mean weights of the three step sizes, particles and grid", "A 0.60 / 0.60, 0.35 / 0.35, 0.05 / 0.05; E 0.50 / 0.50, 0.30 / 0.30, 0.20 / 0.20." in text)
    bad, (ens, plan, apart) = copy.deepcopy(book), rest
    for k in bad["PAPER"]["free"]["E 5"].values():
        k["rmse"] += 0.05
    for w in ("veto", "free-q"):
        for k in bad["R4"][w][A].values():
            k["rmse"] += 0.05
    r3 = X.results(bad, apart, plan["arms"], ens, five)
    t = P.report(bad, r3, ens, five, more, 1, {}, False)
    row3 = lambda head, *start: next(c for v in t[t.index(head):].splitlines() for c in [[w.strip() for w in v.strip("|").split("|")]] if v.startswith("|") and all(a == b for a, b in zip(c, start)))
    ok("a particle filter that is not to be used: the stream says so in bold, its numbers and what needs them are a dash, no outcome is drawn, the reference shows them", whole(t) and "nan" not in t and t.count("**PAPER: our particle filter is more than 0.02 min from the grid and is not used: ours, free") == 2
       and row3("### PAPER, no change point given: RMSE", P.names("free"))[1:] == ["0.850", "0.850", "-", "-", "-"] and row3("### PAPER, no change point given: theirs minus ours", P.names("B-E prior"), "free")[6:] == ["-", "-"] and "R4, B-E against veto, matched, both told the change points: **not decided" in t
       and "PAPER, B-E against veto, matched, both told the change points: **Theirs larger" in t and row3("### R4, numerical reference", P.names("veto"), A)[2:5] == ["0.750", "0.702", "+0.048"] and row3("### R4, no change point given: RMSE", P.names("free-q"))[1] == "-",
       str(row3("### PAPER, no change point given: RMSE", P.names("free"))))


# ------------------------------------------------------------------------------------------------ stages 1 and 2: the rule and the text
def t_rule():
    """The rule of the fourth amendment on examples made by hand."""
    runs = lambda *v: {(9600 + i, 900, 900): x for i, x in enumerate(v)}
    words = {k: X.judge(runs(*v))["word"] for k, v in dict(
        ours=(0.10, 0.12, 0.08), theirs=(-0.10, -0.12, -0.08), one_run_against=(0.30, 0.30, -0.01), one_run_zero=(0.30, 0.30, 0.0), small=(0.041, 0.042, 0.043), wide=(0.01, 0.01, 0.16), level=(0.01, -0.01, 0.02),
        level_below=(-0.018, -0.019, -0.020), wide_near_0=(0.10, -0.10, 0.0), between=(0.03, 0.03, 0.03), single=(0.3,), missing=(0.3, 0.3, math.nan), nothing=(0.0, 0.0, 0.0)).items()}
    ok("one stream: clear needs 0.05 min, every run on that side and two standard errors; level needs 0.02 min and two standard errors of 0.05; else unclear, also a single run or a number that is not used", words == dict(
        ours="clear for ours", theirs="clear for theirs", one_run_against="unclear", one_run_zero="unclear", small="unclear", wide="unclear", level="level", level_below="level", wide_near_0="unclear", between="unclear", single="unclear", missing="unclear", nothing="level"), str(words))
    q = X.judge({(None, None, p): v for p, v in enumerate((0.2, 0.4, 0.3, 0.1, 0.5, 0.3, 0.3, 0.2, 0.4, -0.1))})
    ok("... D is the mean over the runs, two standard errors are 2 SD (n - 1) / root n, and the runs on D's side are counted", near([q["D"], q["errors"]], [0.26, 2 * np.std((0.2, 0.4, 0.3, 0.1, 0.5, 0.3, 0.3, 0.2, 0.4, -0.1), ddof=1) / math.sqrt(10)], 1e-12) and (q["side"], q["runs"], q["word"]) == (9, 10, "unclear"))
    for side, half in ((0.10 - 1e-9, "clear for ours"), (0.10 + 1e-9, "unclear")):      # runs D - s, D, D + s: two standard errors are 2 s / root 3
        s = side * math.sqrt(3) / 2
        ok(f"... two standard errors {'just below' if half != 'unclear' else 'just above'} D: {half}", X.judge(runs(0.10 - s, 0.10, 0.10 + s))["word"] == half)
    book = {"P20": {w: {e: {(9600 + i, 900 + 10 * i, 900 + 10 * i): dict(rmse=x) for i, x in enumerate(v)} for e, v in es.items()} for w, es in {
        "B-E prior": {A: (1.0, 1.1, 1.2), "E 1": (1.0, 1.0, 1.0), "E 2": (1.1, 1.0, 1.0), "E 3": (0.9, 0.9, 0.9), "E 4": (1.0, 1.1, 1.2), "E 5": (1.0, 1.0, 1.0)},
        "free": {A: (0.8, 0.9, 1.1), "E 1": (0.9, 0.9, 0.9), "E 2": (0.8, 0.9, 0.9), "E 3": (1.0, 0.9, 1.0), "E 4": (0.9, 0.9, 1.0), "E 5": (0.6, 0.9, 0.9)}}.items()}}
    q, five = X.paired(book, "P20", "B-E prior", "free", "E", [f"E {i}" for i in range(1, 6)]), X.paired(book, "P20", "B-E prior", "free", A, [])
    ok("under E the D of a run is the mean over the five, and the ensembles with a D of their own on that side are counted: here four", near([q["D"], five["D"]], [np.mean([0.16, 0.10, 0.08]), 0.5 / 3], 1e-12) and near(q["errors"], 2 * np.std([0.16, 0.10, 0.08], ddof=1) / math.sqrt(3), 1e-12)
       and (q["on"], q["of"], q["side"], q["word"]) == (4, 5, 3, "clear for ours") and (five["on"], five["of"], five["word"]) == (1, 1, "clear for ours"), str(q))
    v = lambda word, on=1, of=1, D=0.1: dict(word=word, on=on, of=of, D=D)
    o, t, lv, un = "clear for ours", "clear for theirs", "level", "unclear"
    under = lambda *w: dict(zip(S.HEADLINE, (v(x) for x in w)))
    e5 = lambda *w: dict(zip(S.HEADLINE, (v(x, n, 5) for x, n in w)))
    say = lambda a, e: X.overall(a, e)["word"]
    ok("overall: clear only if the three streams agree under A and under E, there with at least four of the five", say(under(o, o, o), e5((o, 5), (o, 4), (o, 5))) == o and say(under(t, t, t), e5((t, 4), (t, 4), (t, 5))) == t and say(under(o, o, o), e5((o, 5), (o, 3), (o, 5))) == un
       and say(under(o, o, o), e5((o, 5), (un, 5), (o, 5))) == un and say(under(o, o, o), e5((t, 5), (t, 5), (t, 5))) == un and say(under(lv, lv, lv), e5((lv, 5), (lv, 5), (lv, 5))) == un)
    ok("... streams that disagree are unclear, whatever their size, with every stream's word as the reason", X.overall(under(o, t, o), e5((o, 5), (t, 5), (o, 5))) == dict(word=un, why=[
        "PAPER under A: clear for ours", "PAPER under E: clear for ours, with 5 of 5 ensembles on that side", "P20 under A: clear for theirs", "P20 under E: clear for theirs, with 5 of 5 ensembles on that side", "R4 under A: clear for ours",
        "R4 under E: clear for ours, with 5 of 5 ensembles on that side"]))
    lost = dict(under(o, o, o), P20=v(un, 0, 1, math.nan))
    ok("... a stream that did not run, and a filter that is not used because it is too far from the grid, are named", X.overall({k: x for k, x in under(o, o, o).items() if k != "R4"}, e5((o, 5), (o, 5), (o, 5))) == dict(word=un, why=["R4 did not run"])
       and "P20 under A: free is not within 0.02 min of the grid" in X.overall(lost, e5((o, 5), (o, 5), (o, 5)))["why"])


def staged(stage: int, side: dict, seed: int = 1) -> tuple:
    """(book, results, what the text needs besides) of a small stage 1 or 2: side {stream: D of the lowest of theirs under A, under E}."""
    ens = tuple(f"E {i}" for i in range(1, 6)) if stage == 2 else ()
    own = lambda e: "C-E prior fixed" if e in ens else "B-E lambda 20" if stage == 1 else "C-E prior"

    def shift(arm, law, e, run):
        at, wave = side.get(arm, (0.3, 0.3))[e in ens], 0.001 * (sum(v or 0 for v in run) % 7) + (0.002 * int(e[2:]) if e in ens else 0)
        if law.startswith("free"):
            return 0.8 + wave + 0.002 * ("grid" in law) + 0.01 * ("-q" in law)
        return 0.8 + at + wave * 1.5 if law == own(e) else 2.0 + 0.01 * (zlib.crc32(law.encode()) % 40) + wave + 0.05 * (e == AC)
    book, plan = made(seed, ("PAPER", "P20", "R4", "MODE0"), ens, shift, stage)
    apart, who = apart_of(book), lambda w: (A, AC, *("E",) * (stage == 2))
    r, laws = X.results(book, apart, plan["arms"], ens, ens), [w for w in X.unaided() if w in book["PAPER"]]
    one, case = dict(mean=0.01, worst=0.4, share=0.2, low=-2.0, high=33.0, level={str(v): 0.01 for v in X.LEVELS}), {c: dict(n=5 + i, share=(5 + i) / 18, rmse=0.4 + i, mae=0.3 + i) for i, c in enumerate(M.CASES)}
    arms = [a for a in plan["arms"] if a != "MODE0"]
    more = dict(mass={a: {w: {e: dict(one, level=None if a == "MODE0" else one["level"]) for e in who(w)} for w in (X.laws(M.DRIFTING) if a == "MODE0" else laws)} for a in plan["arms"]},
                alarms={a: {w: {e: 4.0 for e in who(w)} for w in laws} for a in arms}, cases={a: {w: {e: case for e in who(w)} for w in laws} for a in arms}, true=dict(PAPER=5, P20=5, R4=23, MODE0=0),
                cost={("ours", "PAPER", w, k): [t] for w, t in (("free", 1.0), ("free-q", 3.0)) for k in (A, *("E",) * (stage == 2))}, shares={a: {w: {e: [0.6, 0.35, 0.05] for e in (A, *("E",) * (stage == 2))} for w in ("weights", "weights grid")} for a in plan["arms"]},
                targets={a: {e: {str(v): v - 0.3 for v in X.LEVELS} for e in (A, *ens)} for a in arms})
    return book, r, more, list(ens)


def tables_of(text: str) -> list:
    """The cells of every table's rows, each with the text of its row."""
    return [[c.strip().strip("*").strip() for c in v.strip("|").split("|")] for v in text.splitlines() if v.startswith("|") and not v.startswith("|-") and not v.startswith("|:")]


def t_text():
    """The text of stages 1 and 2, and the marks of the arms that are told the change points."""
    clear = dict(PAPER=(0.3, 0.2), P20=(0.25, 0.2), R4=(0.4, 0.3))
    book1, r1, more1, _ = staged(1, clear)
    book2, r2, more2, five = staged(2, clear)
    judge = lambda r1_, r2_: X.overall({a: r1_[a]["verdicts"][A] for a in S.HEADLINE}, {a: r2_[a]["verdicts"]["E"] for a in S.HEADLINE})
    one = P.stage_report(book1, r1, 1, [], more1, 123, {"stage": 1}, False)
    two = P.stage_report(book2, r2, 2, five, more2, 123, {"stage": 2}, False, r1, judge(r1, r2))
    for n, t in ((1, one), (2, two)):
        if os.environ.get("BRPC_V522_TEXT"):
            Path(os.environ["BRPC_V522_TEXT"] + f"_stage{n}.md").write_text(t)
        ok(f"stage {n}: the text is whole, no nan, no word on recall or borrowing", whole(t) and "nan" not in t and "None" not in t and not re.search("recall|borrow|remember|memory", t, re.I), str(re.findall(".{30}(?:recall|borrow).{30}", t)[:3]))
        top = t[:t.index("## What this is")]
        ok("... the column Ac - A stands before any sentence", "| Ac - A |" in top and all(not v or v.startswith(("#", "|")) for v in top.splitlines()) and "## Verdicts" not in top)
        ok("... no arm in it is told a change point, and none is called so", P.TOLD not in t and not any(X.told(w) for b in (book1, book2) for a in b.values() for w in a))
        ok("... what has to stay visible: no confirmation, Table 1, the masses, the published code, one physical stream, the same factory's rows, MODE0 decides nothing", all(v in t for v in ("nothing here is a confirmation", "**RRA's Table 1 mean is not reproduced.**", "reproduced only in the median",
            C.MASSNOTE, "Eq. 30", "its standard error is particle noise only", 'rows of the same factory: "clear" means clear on these rows', "enters no verdict", "It is chosen on the scored rows, so it favours the paper's methods")))
    cell = lambda t, *start: next(c for c in tables_of(t) if c[:len(start)] == list(start))
    q = r1["R4"]["verdicts"][A]
    ok("stage 1: the verdict of each stream with its numbers; the lowest is chosen among 24, under Ac too; overall stays open", all(f"- **{a}, emulator A: clear for ours on these rows.** Lowest of their 24 configurations: {P.names('B-E lambda 20')}" in one for a in S.HEADLINE)
       and cell(one, "R4", "A") == ["R4", "A", P.names("B-E lambda 20"), "24", P.f(q["theirs"]), P.f(q["ours"]), P.g(q["D"]), P.f(q["errors"]), f"{q['runs']} of {q['runs']}", "-", "clear for ours"] and [r1[a]["verdicts"][w]["among"] for a in S.HEADLINE for w in (A, AC)] == [24] * 6
       and "**Overall: open.**" in one and one.count("Overall:") == 1 and "E, mean" not in one and near(q["D"], X.mean({k: v["rmse"] - book1["R4"]["free"][A][k]["rmse"] for k, v in book1["R4"]["B-E lambda 20"][A].items()}), 1e-12))
    e = r2["P20"]["verdicts"]["E"]
    ok("stage 2: A's verdict is stage 1's, with ten seeds and 24 configurations, this stage's A and Ac beside E's, which are among 12; then the overall verdict", "- **P20, emulator A, stage 1: clear for ours on these rows.** Lowest of their 24" in two
       and "- **P20, E, mean of the 5 ensembles: clear for ours on these rows.** Lowest of their 12 configurations: C-E, detector, prior [1, 30], noise 0.10" in two and [c[1] for c in tables_of(two) if c[0] == "P20" and len(c) == 11] == ["A, stage 1", "A, these runs", "Ac", "E, mean of 5"]
       and cell(two, "P20", "E, mean of 5")[3:] == ["12", P.f(e["theirs"]), P.f(e["ours"]), P.g(e["D"]), P.f(e["errors"]), f"{e['runs']} of {e['runs']}", "5 of 5", "clear for ours"] and "**Overall: clear for ours on these rows.**" in two and cell(two, "P20", "A, stage 1")[2] == P.names("B-E lambda 20"))
    ok("... on PAPER the standard error is called particle noise, on the others not; published and prior are printed on PAPER and P20, not on R4", all(("particle noise only: one physical stream" in v) == ("**PAPER" in v) and ("as published B-E" in v and "with prior [1, 30] B-E" in v) == ("**R4" not in v)
       for t in (one, two) for v in t.splitlines() if v.startswith("- **")) and len([v for v in two.splitlines() if v.startswith("- **")]) == 6)
    for what, side1, side2, words in (("streams that disagree", dict(clear, P20=(-0.3, -0.2)), dict(clear, P20=(-0.3, -0.2)), ("P20 under A: clear for theirs", "PAPER under A: clear for ours")), ("E on the other side", clear, dict(clear, R4=(0.4, -0.3)), ("R4 under E: clear for theirs",)),
                                      ("level everywhere", {a: (0.0, 0.0) for a in S.HEADLINE}, {a: (0.0, 0.0) for a in S.HEADLINE}, ("PAPER under A: level", "Level everywhere is no clear result for one side"))):
        (b1, s1, m1, _), (b2, s2, m2, _) = staged(1, side1), staged(2, side2)
        t = P.stage_report(b2, s2, 2, five, m2, 1, {}, True, s1, judge(s1, s2))
        ok(f"... {what}: overall unclear, with the reasons, and stage 3 needs an amendment", "**Overall: unclear.**" in t and all(w in t for w in words) and "Stage 3 would need a new amendment" in t and "Overall: clear" not in t and "DEVELOPMENT RUN" in t[:400] and ("Level everywhere" in t) == ("level" in what))
    for n, t, r in ((1, one, r1), (2, two, r2)):
        inner = t[t.index("\n## R4"):t.index("\n## MODE0")]
        beside = [P.names(w) for w in X.unaided() if w in r["R4"]["nobody"]["values"]]
        got = [c for c in tables_of(inner) for w in beside if c[0].rstrip("* ") == w]
        rest = t[t.find("## The other configurations"):t.index("## Run")]
        ok(f"stage {n}: on R4 the lowest configurations alone stand beside free, the others are in one table at the end, each once", {c[0].rstrip("* ") for c in got} == {P.names(w) for w in P.low(r["R4"])} and sorted(c[1] for c in tables_of(rest)[1:]) == sorted(set(beside) - {P.names(w) for w in P.low(r["R4"])})
           and all(c[0] == "R4" for c in tables_of(rest)[1:]) and t.find("## The other configurations") > t.index("## MODE0") and [c[1] for c in tables_of(t[:t.index("## What this is")]) if c[0] == "R4"] == [P.names(w) for w in P.beside(r["R4"], "R4")] and len(P.low(r["R4"])) == n)
    ok("the paper's published numbers stand beside emulator A alone", all([("Table 1 of the paper, Drifting" in v, ", emulator A:" in v) for v in t.splitlines() if v.startswith("- MODE0")] == [(True, True), *[(False, False)] * (n - 1)] for n, t in ((1, one), (2, two))))
    c = cell(one, "PAPER", P.names("RRA published"))
    v = lambda e: r1["PAPER"]["nobody"]["values"]["RRA published"]["rmse"]["each"][e]
    ok("the table of the clipping: A, Ac and their difference, of every configuration on PAPER and P20, of the lowest on R4, of the four on MODE0", c[2:] == [P.f(v(A)), P.f(v(AC)), P.g(v(AC) - v(A))] and abs(v(AC) - v(A)) > 0.04 and len(tables_of(one[:one.index("## What this is")])) == 1 + 24 + 24 + 1 + 6)
    # the marks, in the full design's text
    book, plan = made(arms=("PAPER", "R4"))
    marked = {w: P.TOLD in P.names(w) for w in (*X.laws(), *X.unaided(), *X.OURS, *X.FREE, *(f"{w} @{m}" for w in ("flat", "veto") for m in M.METHODS))}
    ok("an arm that is given the change points says so in its name and at the head of its column; no other does", {w for w, v in marked.items() if v} == {*X.OURS, *(f"{m} {c}" for m in M.METHODS for c in ("boundaries", "both", "fixed", "matched"))} and all((P.TOLD in P.short(w)) == v for w, v in marked.items() if "@" not in w))


def marks(text: str) -> list:
    """The cells of the tables that name an arm which is given the change points and do not say so."""
    arm = re.compile(r"\b(flat|veto|constant theta)\b|\bmatched\b(?<!prior matched)|true boundaries, prior")
    return [c for row in tables_of(text) for c in row if arm.search(c) and P.TOLD not in c and "alarms" not in c]


# ------------------------------------------------------------------------------------------------ the runner
def t_spec():
    both = lambda: stops(V.precheck) or stops(U.precheck)                    # of the runs and of the summary
    ok("the constants of the code are those of the specification", both() == "")
    bad = []
    for obj, name, v in ((S, "SPLITS", dict(S.SPLITS, R4=1)), (S, "SPLITS", dict(S.SPLITS, P20=1, R20=2)), (V, "EVERY", 5), (EM, "HIGH", 29.0), (M, "DEFAULT_NOISE", 0.1), (S, "PARTICLES", tuple(range(9))), (X, "MIDDLE", (5, 25)),
                         (C, "SIG", 0.2), (C, "EARLY", 2), (S, "HEADLINE", ("PAPER", "R4")), (PF, "SHARE", 0.5), (PF, "M", 2048), (O, "STEPS", (0.05, None, 1.0)), (O, "STEPS", (None, None, 2.0)),
                         (X, "LIMIT", 0.05), *((X, "RULE", dict(X.RULE, **{k: v})) for k, v in (("least", 0.04), ("errors", 1), ("level", 0.05), ("narrow", 0.02))), (SC, "LIMITS", dict(SC.LIMITS, networks=0.6)),
                         *((V, "STAGES", {**G.STAGES, k: dict(G.STAGES[k], **w)}) for k, w in ((1, dict(particles=3)), (2, dict(particles=10)), (1, dict(splits=S.SPLITS)), (1, dict(splits=dict(G.FIRST, R20=1))), (2, dict(splits=dict(G.FIRST, R4=2))),
                                                                                                   (1, dict(settings=())), (2, dict(settings=(A,))), (1, dict(ensembles="five")), (2, dict(ensembles="all")))),
                         (G, "REST", ("prior", "prior matched")), (X, "DIRECT", ("PAPER", "P20", "R20")), (M, "CONSTANT", dict(hazard_type="constant", hazard_lambda=20.0)), (M, "CELLS", dict(M.CELLS, **{"prior fixed": ("ours", "detect", 0.05)})),
                         (M, "CELLS", dict(M.CELLS, **{"prior matched": ("ours", "detect", 0.10)})), *((M, "SETTINGS", dict(M.SETTINGS, **{m: dict(M.SETTINGS[m], **{c: v})})) for m, c, v in (
                             ("C-E", "warm-up 2", (M.CUSUM(warmup_batches=3), None)), ("C-E", "warm-up 1, threshold 0.10, kappa 0.10", (M.CUSUM(warmup_batches=1, threshold=0.10, kappa=0.25), None)), ("C-E", "warm-up 1, noise 0.10", (M.CUSUM(warmup_batches=1), None)),
                             ("B-E", "lambda 20", (dict(hazard_lambda=200.0), None)), ("B-E", "margin 0, cooldown 0", (dict(restart_margin=0.0, restart_cooldown=10), None)), ("B-E", "lambda 20, margin 0, cooldown 0, noise 0.10", (dict(M.ROWS, hazard_lambda=20.0), None)),
                             ("RRA", "constant hazard 0.02, adaptive noise", (M.CONSTANT, None))))):
        with patched((obj, name, v)):
            bad += [f"{name} {v}"] * (both() == "")
    ok("... another split, share of ensembles, range, noise, seed, level, number of particles, share of redraws, step size, limit, hazard or setting of a detector is noticed", not bad, str(bad))


def study_plan(n: int = 20) -> dict:
    ens = [f"E {v}" for v in range(52100, 52100 + 5 * n, 5)]
    return dict(stage=3, tables=True, plant=True, units=[list(u) for u in S.units()], arms=[*S.ARMS, "MODE0"], methods=list(M.METHODS), ensembles=ens, all_cells=ens[::V.EVERY])


def t_design():
    plan = study_plan()
    ok("the five with all cells: the first, fifth, ninth, thirteenth and seventeenth", plan["all_cells"] == ["E 52100", "E 52120", "E 52140", "E 52160", "E 52180"])
    asked, order = {p: [] for p in ("ends", "settings", "drift", "cells")}, {}
    for part in asked:
        names = V.jobs(part, plan)
        for i, n in enumerate(names):
            p, method, u, emus = V.job_of(n, plan)
            asked[part] += [(method, u.name, e) for e in emus]
            order[n] = i
            assert p == part
        ok(f"{part}: {len(names)} jobs, no name twice", len(set(names)) == len(names))
    us, drift = [u for u in S.units() if u.arm != "MODE0"], [u for u in S.units() if u.arm == "MODE0"]
    full = {(m, u.name, e) for m in M.METHODS for u in us for e in (A, AC, *plan["ensembles"])}
    five = {(m, u.name, e) for m in M.METHODS for u in us for e in (A, AC, *plan["all_cells"])}
    ok("every method on every run with every emulator, once: the endpoints with A, Ac and twenty, the other cells with A, Ac and five", len(asked["ends"]) == len(full) and {*asked["ends"]} == full and len(asked["cells"]) == len(five) and {*asked["cells"]} == five)
    ok("... the settings of the detectors once on every run with changes, with A alone; the drift with A, Ac and five", asked["settings"] == [*dict.fromkeys(asked["settings"])] and {*asked["settings"]} == {(m, u.name, A) for m in M.METHODS for u in us}
       and len(asked["drift"]) == 3 * 10 * 7 and {*asked["drift"]} == {(m, u.name, e) for m in M.METHODS for u in drift for e in (A, AC, *plan["all_cells"])})
    ok("... each part its own configurations", [G.cells(p, "B-E", 3) for p in V.PARTS[1:-1]] == [("published", "matched"), tuple(M.SETTINGS["B-E"]), ("published", "prior"), ("boundaries", "prior", "both", "fixed", "prior fixed", "prior matched")])
    ends = V.jobs("ends", plan)
    ok("the endpoints come before the other cells, our filters before both; A and Ac first, then the five, then the others", V.PARTS == ("ours", "ends", "settings", "drift", "cells", "summary") and all(n.endswith("_A") for n in ends[:84]) and not any(n.endswith("_A") for n in ends[84:])
       and [v for v in dict.fromkeys(n.rsplit("_", 1)[1] for n in ends if n.startswith("ends_RRA"))][:7] == ["A", "E52100", "E52120", "E52140", "E52160", "E52180", "E52105"] and ends[84].startswith("ends_RRA_P4"))
    ok("our filters once for every run: ten particle seeds on PAPER and MODE0, every redraw", V.jobs("ours", plan) == [f"ours_{u.name}" for u in S.units()] and len(V.jobs("ours", plan)) == 38)
    w = U.wanted(plan)
    n = lambda arm, law, e: len(w[arm][law].get(e, ()))
    ok("the book that the summary asks for: particles ten times on PAPER and MODE0, the grid and constant theta once; free and free-q under seven emulators, flat and veto under 22; settings with A", [n("PAPER", q, "E 52100") for q in ("flat", "veto", "free", "free-q", "constant", "flat grid", "free grid")]
       == [10, 10, 10, 10, 1, 1, 1] and [n("MODE0", q, A) for q in ("free", "free-q grid", "RRA prior")] == [10, 1, 10] and n("R4", "free", "E 52100") == 6 and len(w["R4"]["free-q"]) == 7 and len(w["R4"]["veto"]) == 22 and set(w["R4"]["B-E lambda 20"]) == {A}
       and "flat" not in w["MODE0"] and "B-E matched" not in w["MODE0"] and n("PAPER", "veto @C-E", AC) == 10)
    us, key = S.units(splits=dict(S.SPLITS, R4=3)), lambda u: PF.key(u.arm, u.seed, u.split, u.particle if u.arm in ("PAPER", "MODE0") else 0)
    ok("our filter draws other random numbers on every run: stream, stream seed, split and, where a stream has ten runs, particle seed", len({json.dumps(key(u)) for u in us}) == len(us) == 41 and key(us[-1]) == PF.key("MODE0", None, None, 9))
    # stages 1 and 2, written out from the fourth amendment
    five = ["E 52100", "E 52120", "E 52140", "E 52160", "E 52180"]
    for stage, seeds, ens, counts in ((1, 10, [], [26, 48, 48, 30, 48, 1]), (2, 3, five, [12, 108, 0, 36, 108, 1])):
        us = [("PAPER", None, None, i) for i in range(seeds)] + [(a, 1080 + i, 400 + 10 * i, 400 + 10 * i) for a in ("P20", "R4") for i in range(3)] + [("MODE0", None, None, i) for i in range(seeds)]
        plan = dict(stage=stage, tables=True, plant=True, units=[list(u) for u in us], arms=["PAPER", "P20", "R4", "MODE0"], methods=list(M.METHODS), ensembles=ens, all_cells=ens)
        ran = [(m, c, u.name, e) for p in V.PARTS[1:-1] for n_ in V.jobs(p, plan) for _, m, u, es in [V.job_of(n_, plan)] for e in es for c in G.cells(p, m, stage)]
        named = [S.Unit(*u).name for u in us]
        cells_ = lambda m: ("published", "prior", "prior fixed", "prior matched", *(M.SETTINGS[m] if stage == 1 else ()))
        want_ = [(m, c, u, e) for m in M.METHODS for u in named for c in (("published", "prior") if u.startswith("MODE0") else cells_(m)) for e in (A, AC, *ens)]
        ok(f"stage {stage}: {len(ran)} runs of the paper's methods in {sum(counts)} jobs, each once: their own detectors under A and Ac" + (", all settings of these too, no ensemble" if stage == 1 else " and the five ensembles, no other settings") + "; none is told a change point",
           [len(V.jobs(p, plan)) for p in V.PARTS] == counts and len(ran) == len(set(ran)) and set(ran) == set(want_) and not any(X.told(f"{m} {c}") for m, c, _, _ in ran))
        w = U.wanted(plan)
        asked_ = {(law, u, e) for a, laws in w.items() for law, es in laws.items() if law.split(" ", 1)[0] in M.METHODS for e, runs in es.items() for r_ in runs for u in named if X.run_of(S.Unit(*us[named.index(u)])) == r_ and u.split("_")[0] == a}
        ok("... the summary asks for these, for free and free-q on every run and for their grids, and for nothing that knows a change point", asked_ == {(f"{m} {c}", u, e) for m, c, u, e in want_} and all({k for k in w[a] if k.split(" ", 1)[0] not in M.METHODS} == {*X.FREE, *X.FREE_GRID} and set(w[a]["free"]) == {A, AC, *ens}
           and {len(v) for v in w[a]["free-q"].values()} == {seeds if a in ("PAPER", "MODE0") else 3} and {len(v) for v in w[a]["free grid"].values()} == {1 if a in ("PAPER", "MODE0") else 3} for a in plan["arms"]))
    ok("... A and Ac come first in each part, then all methods at about the same ensemble", [v for v in dict.fromkeys(n_.rsplit("_", 1)[1] for n_ in V.jobs("ends", plan))] == ["A", "E52100", "E52120", "E52140", "E52160", "E52180"] and all(n_.endswith("_A") for n_ in V.jobs("cells", plan)[:27]))


def t_launch():
    d, words = str(folder()), lambda f: stops(f)
    plan, src = V.launch(dict(networks=d, streams=[9600, 9601], particles=2), False)
    ok("a development launch with networks: their folder's ensembles, artificial responses, development seeds and splits", plan["plant"] is False and plan["ensembles"] == [E1, E2] and plan["all_cells"] == [E1] and {u.seed for u in V.units(plan)} == {None, 9600, 9601}
       and {u.split for u in V.units(plan)} == {899, 900, 910} and len(src["networks"]) == 10 and sum(u.arm == "PAPER" for u in V.units(plan)) == 2 == sum(u.arm == "MODE0" for u in V.units(plan)))
    p2, s2 = V.launch(dict(plant=True, methods=["C-E"], arms=["R4"]), False)
    ok("one with the plant's responses has no network of E", p2["plant"] is True and p2["ensembles"] == [] and s2 == {} and [u.name for u in V.units(p2)] == [u.name for u in S.units() if u.arm == "R4"] and p2["methods"] == ["C-E"] and V.jobs("drift", p2) == [])
    p1, s1 = V.launch(dict(stage=1, streams=[9600, 9601], particles=2), False)
    p1n, s1n = V.launch(dict(stage=1, streams=[9600, 9601], particles=2, networks=d), False)
    p2_, src2 = V.launch(dict(stage=2, streams=[9600, 9601], networks=d), False)
    names = lambda p: [u.name for u in V.units(p)]
    ok("stage 1 in development: no ensemble, with or without a folder of networks; PAPER, MODE0, the first split of P20 and R4; there is something to compare", p1 == p1n and s1 == s1n == {} and p1["ensembles"] == p1["all_cells"] == [] and p1["arms"] == ["PAPER", "P20", "R4", "MODE0"]
       and names(p1) == ["PAPER_p0", "PAPER_p1", "P20_s9600_k900", "P20_s9601_k910", "R4_s9600_k900", "R4_s9601_k910", "MODE0_p0", "MODE0_p1"] and p1["tables"] and not p1["plant"])
    ok("... stage 2: every fourth ensemble, three particle seeds, the same redraws; its source names these networks alone", p2_["ensembles"] == p2_["all_cells"] == [E1] and names(p2_) == ["PAPER_p0", "PAPER_p1", "PAPER_p2", "P20_s9600_k900", "P20_s9601_k910", "R4_s9600_k900", "R4_s9601_k910", "MODE0_p0", "MODE0_p1", "MODE0_p2"]
       and len(src2["networks"]) == 5 and all(k in src["networks"] for k in src2["networks"]))
    pl = V.launch(dict(stage=1, plant=True, splits=2), False)[0]
    ok("... with the plant's responses the study's own runs of the stage and no tables; --splits, development alone, on the redraws the stage has", names(V.launch(dict(stage=1, plant=True), False)[0]) == [*(f"PAPER_p{i}" for i in range(10)), *(f"{a}_s{1080 + i}_k{400 + 10 * i}" for a in ("P20", "R4") for i in range(3)),
       *(f"MODE0_p{i}" for i in range(10))] and not pl["tables"] and [n for n in names(pl) if n.startswith("R4")] == [f"R4_s{1080 + i}_k{400 + 10 * i + j}" for i in range(3) for j in range(2)] and not any(n.startswith(("R20", "P4_")) for n in names(pl)))
    both = "needs either --plant, or --streams and, unless it is stage 1, --networks"
    ok("never the two together, nor seeds of others", all(w in words(lambda g=g: V.launch(g, False)) for g, w in ((dict(networks=d, streams=[9600], plant=True), both), ({}, both), (dict(networks=d), both), (dict(plant=True, streams=[9600]), both), (dict(plant=True, networks=d), both),
                                                                                                    (dict(networks=d, streams=[1080]), "development streams"), (dict(networks=d, streams=[9600, 9600]), "none twice"), (dict(plant=True, particles=11), "--particles: 1 to 10"), (dict(plant=True, splits=11), "--splits: 1 to 10"),
                                                                                                    (dict(streams=[9600]), both), (dict(streams=[9600], stage=2), both), (dict(networks=d, stage=1), both), (dict(plant=True, stage=4), "--stage: 1, 2, 3"), (dict(plant=True, stage=1, arms=["R20"]), "no run on these streams"))))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        with patched((V, "ROOT", root)):
            (root / V.R.FOLDERS[0]).mkdir(parents=True)
            a = words(lambda: V.launch(dict(stage=1), True))
            (root / V.R.FOLDERS[0] / "report.json").write_text("x")
            b = words(lambda: V.launch(dict(stage=2), True))
        (root / V.R.FOLDERS[0] / "report.md").write_text("x")
        ok("the study waits for v5.21's report: without its record or its text no launch and no job", "v5.21 is not over (report.json, report.md" in a and "v5.21 is not over (report.md" in b and words(lambda: V.over(root / V.R.FOLDERS[0])) == "")
    with patched((V, "over", lambda _: None), (K, "ensembles", lambda f, real: (_ for _ in ()).throw(SystemExit(f"asked {f} {real}")))):
        ok("... stage 2 then takes v5.21's folder, by the check that the companion makes of it; stage 1 has no network", words(lambda: V.launch(dict(stage=2), True)) == "asked figs/recall/s21 True" and V.launch(dict(stage=1), True)[1] == {})
        ok("... the study takes a stage, 1 or 2, and nothing else", all("the study takes --stage 1 or --stage 2 and no other setting" in words(lambda g=g: V.launch(g, True)) for g in ({}, dict(stage=3), dict(plant=True), dict(stage=1, splits=1), dict(stage=2, particles=3), dict(stage=1, arms=["PAPER"]))))
    ok("folders: a development run not into a study's, a stage of the study into its own alone", all("may not write to" in words(lambda f=f: V.check_launch(V.ROOT / f, False)) for f in ("figs/recall/s22", "figs/recall/s22/stage1", "figs/recall/s21", "figs/recall/s13/brpc_compare"))
       and "stage 1 of the study writes to figs/recall/s22/stage1 only" in words(lambda: V.check_launch(_TD.name, True, 1)) and "stage 2 of the study writes to figs/recall/s22/stage2 only" in words(lambda: V.check_launch(V.ROOT / V.DIR / "stage1", True, 2)) and "no other setting" in words(lambda: V.check_launch(V.ROOT / V.DIR, True, 3))
       and words(lambda: V.check_launch(_TD.name, False)) == "")
    with patched((V.R, "uncommitted", lambda root=None, paths=(): [f"asked {Path(root) == V.ROOT} {'tools/recall_compare' in paths} {V.LAUNCHER in paths} {V.SPEC in paths} {'calib' in paths} {'tools/compare_brpc_plantsim.py' in paths}"])):
        ok("... and from committed files only: this package, the launcher, the specification, calib, s13's tool", "asked True True True True True True" in words(lambda: V.check_launch(V.ROOT / V.DIR / "stage2", True, 2)))


def t_manifest():
    given = dict(networks=str(folder()), streams=[9600], arms=["P20"])
    with tempfile.TemporaryDirectory() as td:
        m = V.make_manifest(td, given, False)
        ok("the manifest names what was given, code, data, networks, s13's records, versions and jobs", m["development"] is True and m["given"] == given and all(f"tools/recall_compare/{f}.py" in m["code"] for f in V.OWN) and V.LAUNCHER in m["code"]
           and "tools/compare_brpc_plantsim.py" in m["code"] and "calib/**/*.py" in m["code"] and V.S13 in m["data"] and "nn_std.bundle.joblib" in m["data"] and "gpytorch" in m["versions"] and len(m["source"]["networks"]) == 10 and V.SPEC in m["specs"]
           and m["jobs"][0] == "ours_P20_s9600_k900" and m["jobs"][-1] == "summary")
        ok("... the same launch again finds it, another is refused", V.make_manifest(td, given, False) == m and "manifest of other runs" in stops(lambda: V.make_manifest(td, dict(given, arms=["R4"]), False)) and V.read_manifest(td, False) == m
           and "that of a development folder" in stops(lambda: V.read_manifest(td, True)))
        f, seen = Path(td) / "manifest.json", []
        for path, v in ((("code", "tools/recall_compare/methods.py"), "0"), (("data", V.S13), "0"), (("source", "freeze"), "0"), (("versions", "gpytorch"), "0"), (("design", "floor"), 0.2), (("specs", V.SPEC), "0")):
            c = copy.deepcopy(m)
            c[path[0]][path[1]] = v
            f.write_text(json.dumps(c))
            seen.append("changed since the launch" in stops(lambda: V.read_manifest(td, False)) and path[1] in stops(lambda: V.read_manifest(td, False)))
        ok("... and a job stops if code, s13, the networks, a library, a constant or the specification is not as it says", all(seen), str(seen))
    ok("this process has imported nothing of the repository that the manifest would not name, but for the checks", all(Path(p).name.startswith(("test_", "gen_", "faults_")) for p in V.unlisted()), str(V.unlisted()))
    ok("all modules of the package are named: in the key of the runs, or as the summary's", {p.stem for p in Path(V.__file__).parent.glob("*.py")} - {"__init__", "test_v522", "faults_v522"} == {*V.OWN, *(Path(p).stem for p in V.SUMMARY)} and not {*V.SUMMARY} & {*V.CODE, *m["code"]})


def t_jobs():
    """The jobs of a small launch in this process, on a stream of the first 4 batches of each of the six levels and one of the first 12 of MODE0, and what the summary refuses."""
    short, drift = copy.copy(stream("P20_s9600_k900")), copy.copy(stream("MODE0_p0"))
    drift.batches = drift.batches[:12]
    short.batches = [b for s in short.segments for b in short.batches[int(s["tau"]):int(s["tau"]) + 4]]
    short.segments = [dict(s, tau=4 * i, len=4) for i, s in enumerate(short.segments)]
    paper = copy.copy(stream("PAPER_p0"))
    paper.batches = [b for s in paper.segments[:2] for b in paper.batches[int(s["tau"]):int(s["tau"]) + 6]]
    paper.segments = [dict(s, tau=6 * i, len=6) for i, s in enumerate(paper.segments[:2])]

    def make(u, real):
        st = copy.copy({"P20": short, "MODE0": drift, "PAPER": paper}[u.arm])
        st.unit = u
        return st
    with patched((S, "make", make)):
        _jobs()


def _jobs():
    plan, src = V.launch(dict(networks=str(folder()), streams=[9600], arms=["P20", "MODE0"], particles=1), False)
    m = dict(seeds=plan, source=src, key="k", development=True, commit="0" * 40)
    with tempfile.TemporaryDirectory() as td:
        out, (u, u0) = Path(td), V.units(plan)
        put = lambda n, r: V.write_json(out / f"{n}.json", dict(r, name=n, manifest="k", development=True, version=V.VERSION))
        grid = V.ours_job(f"ours_{u.name}", out, m)
        emu, sets, _ = standins()
        st = S.make(u, False)
        ok("a job of our filters: flat and veto, the grid beside them and constant theta, of all emulators; free and free-q of A and the five (here one); noise, projected targets, the seeds", set(grid["laws"]) == {A, E1, E2} and all(set(v) == {*O.LAWS, "used", "used grid", "fired"} for v in grid["laws"].values()) and grid["key"] == PF.key("P20", 9600, 900) and len(grid["seconds"]) == 9 + 8 and set(grid["free"]) == {A, E1} and grid["free"] == O.Ours(S.seen(st), emu).free([A, E1]) and grid["targets"] == {A: M.targets(A, st), E1: M.targets(sets[E1], st), E2: M.targets(sets[E2], st)} and grid["s2"][E2] == M.scales(sets[E2], st.batches)
           and grid["laws"][E1] == O.Ours(S.seen(st), emu).run(S.seen(st).segments, True)[E1])
        put(f"ours_{u.name}", grid)
        slow = V.ours_job(f"ours_{u0.name}", out, m)
        ok("... on MODE0 free and free-q alone, no targets", slow["laws"] == slow["targets"] == {} and set(slow["free"]) == {A, E1} and slow["segments"] == [] and slow["key"] == PF.key("MODE0", None, 899, 0) and set(slow["s2"]) == {A, E1})
        put(f"ours_{u0.name}", slow)
        third = u0._replace(particle=1)
        p1 = V.ours_job(f"ours_{third.name}", out, dict(m, seeds=dict(plan, units=[*plan["units"], list(third)])))
        ok("... with another particle seed the same grid and noise, but other draws: those of the filter with that seed", p1["free"] == O.Ours(S.seen(S.make(third, False)), standins()[0]).free([A, E1], 1) and p1["key"] == PF.key("MODE0", None, 899, 1)
           and all(p1["free"][e][w] != slow["free"][e][w] and p1["free"][e][f"{w} grid"] == slow["free"][e][f"{w} grid"] for e in (A, E1) for w in X.FREE) and p1["s2"] == slow["s2"])
        p3 = S.Unit("PAPER", None, 899, 3)
        put("ours_PAPER_p3", dict(S.about(S.make(p3, False)), s2={A: [0.01] * 12}))
        found = lambda method, cell, under, st_, s2=None, freeze=None: dict(method=method, cell=cell, emulator=under if isinstance(under, str) else under.name, theta=[9.0] * 12, sd=[1.0] * 12, restarts=[[0, "wcusum"], [4, "wcusum"]], low=[2.0] * 12, high=[29.0] * 12, outside=[0.0] * 12)
        with patched((M, "run", found)):
            q = V.paper_job("cells_C-E_PAPER_p3_A", out, dict(m, seeds=dict(plan, units=[*plan["units"], list(p3)])))["replays"]
        by = lambda k: O.Ours(S.seen(S.make(p3, False)), emu).run([(0, 4), (4, 8)], False, [A], k)[A]
        ok("ours with their alarms draws with the particle seed of their run", all(x[w] == by(3)[w] != by(0)[w] for x in q for w in ("flat", "veto")) and [x["alarms"] for x in q] == [[0, 4]] * 2 and [x["emulator"] for x in q] == [A, AC])
        (out / "ours_PAPER_p3.json").unlink()
        m2, asked = dict(m, seeds=dict(plan, stage=2, ensembles=[E1], tables=True)), []
        put(f"ours_{u.name}", V.ours_job(f"ours_{u.name}", out, m2))
        o2 = json.loads((out / f"ours_{u.name}.json").read_text())
        with patched((M, "run", lambda method, cell, *a, **k: (asked.append(cell), found(method, cell, *a, **k))[1])):
            q = V.paper_job(f"cells_C-E_{u.name}_E9450", out, m2)
        ok("in stages 1 and 2 no job gives a change point to anybody: ours is free and free-q alone, theirs run with their own detectors, and no alarm is replayed", o2["laws"] == {} and o2["free"] == grid["free"] and set(o2["targets"]) == set(o2["s2"]) == {A, E1} and "replays" not in q
           and asked == ["prior", "prior fixed", "prior matched"])
        put(f"ours_{u.name}", grid)
        real, seen, held = M.run, [], []
        with patched((M, "same_as_saved", lambda r, st_: (held.append((r["emulator"], r["cell"])), 7)[1]), (M, "run", lambda method, cell, under, st_, s2=None, freeze=None: (seen.append((cell, under if isinstance(under, str) else under.name, s2 == grid["s2"].get(under if isinstance(under, str) else under.name, grid["s2"][A]))),
                                                                                       real("C-E", cell, under, st_, s2, freeze))[1])):
            a, e = (V.paper_job(f"ends_C-E_{u.name}_{k}", out, m) for k in ("A", "E9450"))
            c = V.paper_job(f"cells_C-E_{u.name}_E9450", out, m)
            ca = V.paper_job(f"cells_C-E_{u.name}_A", out, m)
            n_ = len(seen)
            k_, k0 = V.paper_job(f"settings_C-E_{u.name}_A", out, m), V.paper_job(f"drift_C-E_{u0.name}_E9450", out, m)
            seen, more_ = seen[:n_], seen[n_:]
            held = held[:-6 + 2] if len(held) == 14 else held
        ok("the jobs of a method: endpoints of A and Ac, of the ensembles of the group; the other cells of the first alone; each with the noise that our filters' job found for its emulator", seen == [
            *((q, w, True) for w in (A, AC, E1, E2) for q in M.ENDPOINTS), *((q, E1, True) for q in M.OTHERS), *((q, w, True) for w in (A, AC) for q in M.OTHERS)], str(seen))
        ok("... a job of the detector's settings, all of the method with A; one of MODE0, as published and with the wide prior; neither with replays", [q[:2] for q in more_] == [*((q, A) for q in M.SETTINGS["C-E"]), ("published", E1), ("prior", E1)] and "replays" not in k_ and "replays" not in k0
           and all(len(q["theta"]) == 12 and q["emulator"] == E1 for q in k0["runs"]) and [q["detector"]["controller_wcusum_warmup_batches"] for q in k_["runs"]] == [1, 1, 2, 1])
        ok("... every run with A, and no other, is held against s13, and the record says how many values were the same", held == [(A, q) for q in (*M.ENDPOINTS, *M.OTHERS, *M.SETTINGS["C-E"])] and [r_["same_as_s13"] for r_ in (a, e, c, ca, k_, k0)] == [14, 0, 0, 42, 28, 0])
        (r,), pr = c["replays"], next(q for q in c["runs"] if q["cell"] == "prior")
        want = O.Ours(S.seen(st), emu).run(O.segments_from(M.alarms(pr), len(st.batches)), False)[E1]
        ok("... and ours with the alarms of the run with prior [1, 30] and noise 0.05, under the same emulator", r["alarms"] == M.alarms(pr) and r["emulator"] == E1 and all(r[w] == want[w] for w in X.REPLAYED) and len(r["alarms"]) > 0)
        x = {q["emulator"]: q for q in ca["replays"]}
        ok("... Ac with its own alarms and A's curves", set(x) == {A, AC} and x[AC]["alarms"] == M.alarms(next(q for q in ca["runs"] if q["cell"] == "prior" and q["emulator"] == AC)))
        fake = lambda r_, method: dict(r_, method=method, runs=[dict(q, method=method) for q in r_["runs"]])
        for method in M.METHODS:
            groups = G.groups(plan, method, "ends")
            for g, emus in groups.items():
                src_ = {**{q["emulator"]: [] for r_ in (a, e) for q in r_["runs"]}}
                for r_ in (a, e):
                    for q in r_["runs"]:
                        src_[q["emulator"]].append(q)
                put(f"ends_{method}_{u.name}_{g}", fake(dict(a, runs=[q for w in emus for q in src_[w]]), method))
            put(f"cells_{method}_{u.name}_A", fake(ca, method))
            put(f"cells_{method}_{u.name}_E9450", fake(c, method))
            put(f"settings_{method}_{u.name}_A", dict(k_, method=method, runs=[dict(k_["runs"][i % 4], method=method, cell=q, noise=[math.sqrt(x) for x in grid["s2"][A]] if "adaptive" in q else [0.05] * 24) for i, q in enumerate(M.SETTINGS[method])]))
            for g, emus in G.groups(plan, method, "drift").items():
                put(f"drift_{method}_{u0.name}_{g}", dict(k0, method=method, runs=[dict(q, method=method, emulator=w) for w in emus for q in k0["runs"]]))
        s = V.summary_job("summary", out, m)
        book = s["book"]
        got = dict(laws=set(book["P20"]) == {*X.laws(), *X.unaided(), *X.OURS, *X.GRID, *X.FREE, *X.FREE_GRID, *(f"{w} @{k}" for w in X.REPLAYED for k in M.METHODS)} and set(book["MODE0"]) == {*X.FREE, *X.FREE_GRID, *X.laws(M.DRIFTING)},
                   text=whole(s["markdown"]) and "nan" not in s["markdown"], score=book["P20"]["C-E matched"][E2]["9600 900 900"]["rmse"] == X.score(e["runs"][3]["theta"], a["truth"], a["segments"], a["truth"])["rmse"], clipped=book["P20"]["veto"][AC] == book["P20"]["veto"][A],
                   counted=s["same_as_s13"] == sum(json.loads(f.read_text()).get("same_as_s13", 0) for f in out.glob("*.json") if not f.name.startswith("summary")) > 0,
                   replays=all(book["P20"][f"{w} @RRA"][E1]["9600 900 900"]["rmse"] == X.score(want[w], a["truth"], a["segments"], a["truth"])["rmse"] for w in X.REPLAYED), times=len([v for v in s["times"] if v[0] == "ours"]) == 6 + 8 + 8, json=json.dumps(s, allow_nan=False) != "")
        ok("the summary of a whole launch: every law, the scores of the records, a whole text", all(got.values()), str(got))
        goal = [grid["targets"][E2][str(int(round(v)))] for v in a["truth"]]
        ok("... every emulator's estimates against its own projected targets, Ac's against A's; free under its own name", book["P20"]["C-E matched"][E2]["9600 900 900"]["projected rmse"] == X.score(e["runs"][3]["theta"], a["truth"], a["segments"], goal)["projected rmse"]
           and book["P20"]["C-E matched"][AC]["9600 900 900"]["projected rmse"] == X.score(a["runs"][3]["theta"], a["truth"], a["segments"], [grid["targets"][A][str(int(round(v)))] for v in a["truth"]])["projected rmse"]
           and all(book["P20"][w][E1]["9600 900 900"]["rmse"] == X.score(grid["free"][E1][w], a["truth"], a["segments"], a["truth"])["rmse"] for w in (*X.FREE, *X.FREE_GRID)) and book["MODE0"]["free-q"][AC] == book["MODE0"]["free-q"][A]
           and book["MODE0"]["free"][E1]["None None 0"] == X.score(slow["free"][E1]["free"], slow["truth"], [], None) and list(book["MODE0"]["free grid"][E1]) == ["None None None"])
        cs, al = s["cases"]["P20"]["C-E prior"]["E"], M.answers(pr, a["segments"], a["truth"])
        ok("... the change batches of every configuration with its own detector", set(s["cases"]) == {"P20"} and set(s["cases"]["P20"]) == set(X.unaided()) and [cs[k]["n"] for k in M.CASES] == [sum(q[0] == k for q in al) for k in M.CASES] and sum(cs[k]["n"] for k in M.CASES) == 5)
        n1, n2 = f"ends_C-E_{u.name}_E9450", f"cells_RRA_{u.name}_E9450"
        r1, r2 = (json.loads((out / f"{n}.json").read_text()) for n in (n1, n2))
        bad = []
        flip = lambda r_, k, f: dict(r_, runs=[f(q) if i == k else q for i, q in enumerate(r_["runs"])])
        for n, r_, w in ((n1, dict(r1, manifest="other"), "is not that job of this launch"), (n1, dict(r1, digest="0"), "not on its stream (digest)"), (n1, dict(r1, truth=[*r1["truth"][:-1], r1["truth"][0]]), "not on its stream (truth)"),
                         (n1, dict(r1, unit=["P20", 9600, 900, 901]), "not on its stream (unit)"), (n1, flip(r1, 1, lambda q: dict(q, noise=[0.1] * len(q["noise"]))), "is not that of our filter"),
                         (n1, flip(r1, 1, lambda q: dict(q, emulator=E2)), "not the runs of the design"), (n2, dict(r2, replays=[]), "P20, flat @RRA"), (n2, flip(r2, 5, lambda q: dict(q, noise=[0.1] * len(q["noise"]))), "is not that of our filter"), (n1, flip(r1, 0, lambda q: dict(q, theta=q["theta"][:-1])), "not one estimate per batch")):
            V.write_json(out / f"{n}.json", r_)
            w_ = stops(lambda: V.summary_job("summary", out, m))
            bad += [f"{w}: {w_[:80]}"] * (w not in w_)
            V.write_json(out / f"{n}.json", {n1: r1, n2: r2}[n])
        ok("... it stops at a record of another launch, stream, truth, particle seed, noise, emulator, without replays or with a batch less", not bad, str(bad))
        with patched((V, "read_manifest", lambda *_: m)):
            (out / f"cells_RRA_{u.name}_A.json").unlink()
            ok("a part does not start while a job of an earlier one is missing; names of no job are refused", "summary comes after ours, ends, settings, drift, cells: 1 jobs are not there yet" in stops(lambda: V.job("summary", out, False)) and "not a job of this launch" in stops(
                lambda: V.job("ends_C-E_x_A", out, False)))
        g = dict(grid, digest="0")
        put(f"ours_{u.name}", g)
        ok("... nor a method's job on another stream than our filters' job", "not on the same stream" in stops(lambda: V.paper_job(n1, out, m)))


def fill(out, m: dict) -> tuple:
    """Made-up records of every job but the summary: ({(arm, law, emulator, run): RMSE}, {the same for our particles: distance from the grid}, {unit: S.about}).  Every estimate follows
    from its stream, law, emulator and particle seed alone, so two launches with the same run have the same numbers."""
    plan, want, far = m["seeds"], {}, {}
    us, ens, five = V.units(plan), plan["ensembles"], plan["all_cells"]
    put = lambda n, d: V.write_json(Path(out) / f"{n}.json", dict(d, name=n, manifest=m["key"], development=True, version=V.VERSION))
    rng = lambda *k: np.random.default_rng(zlib.crc32(" ".join(map(str, k)).encode()))
    info = {u: S.about(S.make(u, False)) for u in us}
    err = lambda t, k: float(np.sqrt(np.mean((np.array(t) - info[k]["truth"]) ** 2)))
    bare = lambda u: (u.seed, None if u.arm in ("PAPER", "MODE0") else u.split, u.particle)

    def draw(u, *k):
        g = rng(u.stream, *k)
        return (np.array(info[u]["truth"]) + g.normal(g.uniform(-1, 1), 1, len(info[u]["truth"]))).tolist()
    close = lambda x, *k: (np.array(x) + rng("near", *k).normal(0, 0.01, len(x))).tolist()                # our particles near the grid, so that nothing is withheld
    sharp = lambda n, *k: (lambda z: (z / z.sum(0)).tolist())(rng("w", *k).uniform(0.1, 1, (3, n)))
    s2 = {}
    for u in us:
        n_, drift, full = len(info[u]["truth"]), u.arm == "MODE0", plan["stage"] == 3 and u.arm != "MODE0"
        o = dict(s2={e: rng("s2", u.stream, e).uniform(0.01, 0.02, n_).tolist() for e in (A, *(five if drift else ens))}, targets={} if drift else {e: {str(L): L + rng("t", u.arm, L, e).uniform(-0.4, 0.4) for L in X.LEVELS} for e in (A, *ens)},
                 laws={e: {w: draw(u, w, e) for w in ("flat grid", "veto grid", "constant")} for e in (A, *ens)} if full else {},
                 free={e: dict({w: draw(u, w, e) for w in ("free grid", "free-q grid")}, **{"weights grid": sharp(n_, u.stream, e)}) for e in (A, *five)})
        s2[u.stream] = o["s2"]
        for part_, ws in (("laws", ("flat", "veto")), ("free", ("free", "free-q"))):
            for e, v in o[part_].items():
                v.update({w: close(v[f"{w} grid"], u.name, w, e) for w in ws})
                for w in v:
                    for who in (e, AC) if e == A else (e,):
                        if "weights" not in w:
                            want[u.arm, w, who, X.ONE if u.arm in ("PAPER", "MODE0") and ("grid" in w or w == "constant") else bare(u)] = err(v[w], u)
                        if w in ws:
                            far[u.arm, w, who, bare(u)] = float(np.sqrt(np.mean(np.square(np.array(v[w]) - v[f"{w} grid"]))))
        for e, v in o["free"].items():
            v["weights"] = sharp(n_, u.name, e)
        put(f"ours_{u.name}", dict(info[u], **o, seconds=[[e, w, 1.0] for e in o["free"] for w in ("free", "free-q")]))
    for p in V.PARTS[1:-1]:
        for name in V.jobs(p, plan):
            _, method, u, emus = V.job_of(name, plan)
            T_, key = len(info[u]["truth"]), bare(u)
            runs = [dict(method=method, cell=c, emulator=e, theta=draw(u, u.particle, method, c, e), noise=[math.sqrt(v) for v in s2[u.stream][A if e == AC else e]] if M.configuration(method, c)[2] == M.ADAPTIVE else [0.05] * T_, outside=[0.0] * T_, low=[2.0] * T_,
                         high=[29.0] * T_, seconds=1.0, restarts=[] if M.configuration(method, c)[1] == "oracle" else [[t, "full"] for t in [0, 5, 9][:1 + u.particle % 3]]) for e in emus for c in G.cells(p, method, plan["stage"])]
            again = [(lambda g: dict(g, emulator=e, alarms=[0, 5, 9][:1 + u.particle % 3], **{w: close(g[f"{w} grid"], u.name, w, method, e) for w in ("flat", "veto")}))({w: draw(u, u.particle, w, method, e) for w in ("flat grid", "veto grid")})
                     for e in emus] if p == "cells" and plan["stage"] == 3 else []
            put(name, dict(info[u], unit=list(u), method=method, runs=runs, same_as_s13=0, **({"replays": again} if again else {})))
            want.update({(u.arm, f"{method} {q['cell']}", q["emulator"], key): err(q["theta"], u) for q in runs})
            want.update({(u.arm, f"{w} @{method}", q["emulator"], key): err(q[w], u) for q in again for w in X.REPLAYED})
    return want, far, info


def t_gather():
    """The summary from made-up records of a design with several particle seeds, splits and stream seeds: every estimate under its own stream, law, emulator and run."""
    us = [S.Unit("PAPER", None, 899, 0), S.Unit("PAPER", None, 899, 1), S.Unit("PAPER", None, 899, 2), S.Unit("R4", 9600, 900, 900), S.Unit("R4", 9600, 901, 901), S.Unit("R4", 9601, 910, 910),
          S.Unit("MODE0", None, 899, 0), S.Unit("MODE0", None, 899, 1)]
    ens = [f"E {i}" for i in range(1, 6)]
    plan = dict(stage=3, tables=True, plant=False, units=[list(u) for u in us], arms=["PAPER", "R4", "MODE0"], methods=list(M.METHODS), ensembles=ens, all_cells=ens[::V.EVERY])
    m, five = dict(seeds=plan, key="k", development=True, commit="0" * 40, source=dict(freeze="0" * 64)), ens[::V.EVERY]
    with tempfile.TemporaryDirectory() as td:
        out = Path(td)
        want, far, info = fill(out, m)
        err = lambda t, k: float(np.sqrt(np.mean((np.array(t) - info[k]["truth"]) ** 2)))
        book, _, facts = U.gather(out, m)
        alarms = facts["alarms"]
        got = {(a, w, e, k): v["rmse"] for a, x in book.items() for w, y in x.items() for e, z in y.items() for k, v in z.items()}
        ok(f"every record of a design with several particle seeds and splits is under its own stream, law, emulator and run: {len(want)} scores", set(got) == set(want) and all(abs(got[k] - want[k]) < 1e-12 for k in want))
        ok("... an alarm at batch 0 is the start and is not counted", alarms["PAPER", "B-E prior", A] == [0, 1, 2] and alarms["R4", "RRA prior matched", "E 1"] == [0, 1, 1] and alarms["MODE0", "RRA published", "E 1"] == [0, 1]
           and not any(k[1].endswith((" boundaries", " matched")) and "prior" not in k[1] or k[1].endswith((" both", " fixed")) and "prior" not in k[1] for k in alarms))
        got = {(*k, r_): v for k, d in facts["apart"].items() for r_, v in d.items() if "@" not in k[1]}
        ok("... how far our particles are from the grid, run by run", set(got) == set(far) and all(abs(got[k] - far[k]) < 1e-12 for k in far) and len([k for k in facts["apart"] if "@" in k[1]]) == 2 * 2 * 3 * (2 + len(five)))
        s = V.summary_job("summary", out, m)
        g1 = np.mean([err(json.loads((out / f"ours_PAPER_p{i}.json").read_text())["free"]["E 1"]["free"], us[i]) - err(next(q for q in json.loads((out / f"cells_RRA_PAPER_p{i}_E1.json").read_text())["runs"] if q["cell"] == "prior fixed")["theta"], us[i]) for i in range(3)])
        ok("... theirs minus ours without change points, paired by particle seed, from the records", abs(s["results"]["PAPER"]["nobody"]["against"]["free"]["RRA prior fixed"]["rmse"]["each"]["E 1"] + g1) < 1e-12 and s["results"]["MODE0"]["withheld"] == [])
        n1 = "ours_PAPER_p1"
        r1 = json.loads((out / f"{n1}.json").read_text())
        bad = []
        for k, f in (("s2", lambda q: q["s2"][A].__setitem__(3, 0.5)), ("targets", lambda q: q["targets"]["E 2"].__setitem__("15", 15.5)), ("grid", lambda q: q["free"]["E 1"]["free grid"].__setitem__(0, 15.5)), ("constant", lambda q: q["laws"][A]["constant"].__setitem__(0, 15.5))):
            c = copy.deepcopy(r1)
            f(c)
            V.write_json(out / f"{n1}.json", c)
            bad += [k] * ("another noise, target, grid or constant theta" not in stops(lambda: U.gather(out, m)))
        V.write_json(out / f"{n1}.json", r1)
        ok("... two particle seeds of one stream with another noise, target, grid or constant theta are not of one launch: stops", not bad, str(bad))
        bad = []
        for n_, get in ((n1, lambda q: q["free"]["E 1"]), (n1, lambda q: q["laws"][A]), ("ends_RRA_PAPER_p1_A", lambda q: q["runs"][1]), ("cells_B-E_PAPER_p1_E1", lambda q: q["replays"][0]), ("drift_C-E_MODE0_p1_A", lambda q: q["runs"][0])):
            keep, first = (json.loads((out / f"{k}.json").read_text()) for k in (n_, n_.replace("_p1", "_p0")))
            c = copy.deepcopy(keep)
            get(c).update({k: v for k, v in get(first).items() if k in ("free", "free-q", "veto", "theta")})
            V.write_json(out / f"{n_}.json", c)
            said = stops(lambda: U.gather(out, m))
            bad += [n_] * ("particle seeds 0 and 1 gave the same estimates" not in said)
            V.write_json(out / f"{n_}.json", keep)
        ok("... nor may two particle seeds have the same estimates, of ours, of theirs or of a replay: nothing random was drawn twice", not bad, str(bad))
        res = s["results"]["R4"]["values"]["veto"]["rmse"]["each"]["E 2"]
        ok("... and the summary's means follow from them, the text is whole", abs(res - np.mean([np.mean([want["R4", "veto", "E 2", (9600, k, k)] for k in (900, 901)]), want["R4", "veto", "E 2", (9601, 910, 910)]])) < 1e-12 and whole(s["markdown"]))


def t_stages():
    """Stage 1 and then stage 2, with their own manifests and made-up records: what stage 2 waits for, where each verdict comes from, and a summary that is made again by other code."""
    with tempfile.TemporaryDirectory() as td, patched((V, "unlisted", lambda: [])):
        one, two = Path(td) / "stage1", Path(td) / "stage2"
        given, more = dict(stage=1, streams=[9600, 9601, 9602], particles=3), dict(stage=2, streams=[9600, 9601, 9602], particles=2, networks=str(folder()))
        launch = lambda out, g: stops(lambda: V.make_manifest(out, g, False))
        a = launch(two, more)
        m1 = V.make_manifest(one, given, False)
        w1 = fill(one, m1)[0]
        b = launch(two, more)
        s1 = V.job("summary", one, False)
        text = (one / V.TEXT).read_text()
        ok("stage 2 starts only when stage 1 is over beside it, with its text", "stage 2 comes after stage 1" in a and "has no manifest.json" in a and "which is not over: summary.json, tables.md" in b and launch(two, more) == "", f"{a} | {b}")
        ok("... on the same streams, and the redraws may not be others", f"{one} is not a stage 1 with the streams of this stage 2" in launch(Path(td) / "x", dict(more, streams=[9603])) and "is not a stage 1" in launch(Path(td) / "x", dict(more, particles=4)) and "is not a stage 1" in launch(Path(td) / "x", dict(more, arms=["P20"])))
        ok("the summary of stage 1: its text is whole, the overall verdict open; the record names the three files that made it, which the manifest does not", whole(text) and "**Overall: open.**" in text and s1["verdict"] is None and set(s1["made_by"].get("code", ())) == {"scores.py", "report.py", "summary.py"}
           and all(s1["made_by"]["code"][Path(p).name] == V.sha256(V.ROOT / p) and p not in m1["code"] for p in V.SUMMARY) and f"scores.py {s1['made_by']['code']['scores.py'][:12]}" in text and s1["made_by"]["commit"][:12] in text)
        m2 = V.read_manifest(two, False)
        w2 = fill(two, m2)[0]
        s2 = V.job("summary", two, False)
        text2 = (two / V.TEXT).read_text()
        own = lambda m, stage: [f"{m} {c}" for c in ("published", "prior", "prior fixed", "prior matched", *(M.SETTINGS[m] if stage == 1 else ()))]

        def by_hand(w, arm, emus, stage):
            """(law, D of every run) from the records' errors: the lowest of theirs by the mean over runs and emulators, minus free."""
            runs = sorted({k[3] for k in w if k[:3] == (arm, "free", A)})
            m = {law: np.mean([w[arm, law, e, r_] for e in emus for r_ in runs]) for n in M.METHODS for law in own(n, stage)}
            low_ = min(m, key=m.get)
            return low_, [np.mean([w[arm, low_, e, r_] - w[arm, "free", e, r_] for e in emus]) for r_ in runs]
        bad = []
        for arm in S.HEADLINE:
            for res, w, who, emus, stage, n in ((s1, w1, A, [A], 1, 24), (s1, w1, AC, [AC], 1, 24), (s2, w2, A, [A], 2, 12), (s2, w2, "E", [E1], 2, 12)):
                q, (low_, d) = res["results"][arm]["verdicts"][who], by_hand(w, arm, emus, stage)
                se = 2 * np.std(d, ddof=1) / math.sqrt(len(d))
                word = ("clear for ours" if d[0] > 0 else "clear for theirs") if abs(np.mean(d)) >= 0.05 and (min(d) > 0 or max(d) < 0) and abs(np.mean(d)) >= se else "level" if abs(np.mean(d)) <= 0.02 and se <= 0.05 else "unclear"
                bad += [(arm, who, stage)] * (not (q["law"] == low_ and near([q["D"], q["errors"]], [np.mean(d), se], 1e-9) and (q["word"], q["among"], q["runs"]) == (word, n, len(d))))
        ok("the verdicts of both stages by hand from the records: the lowest of 24 under A and Ac, of 12 under A and E, its difference to free run by run", not bad and len(by_hand(w1, "PAPER", [A], 1)[1]) == 3 and len(by_hand(w2, "PAPER", [A], 2)[1]) == 2, str(bad))
        a1, e2 = ({a_: x["results"][a_]["verdicts"][w_] for a_ in S.HEADLINE} for x, w_ in ((s1, A), (s2, "E")))
        ok("... the overall one is made of stage 1's under A and stage 2's under E", s2["verdict"] == json.loads(json.dumps(X.overall(a1, e2))) and f"**Overall: {s2['verdict']['word']}" in text2 and all(v in text2 for v in s2["verdict"]["why"]))
        seen, real = {}, X.overall
        with patched((X, "overall", lambda a_, e_: (seen.update(a=a_, e=e_), real(a_, e_))[1])):
            V.job("summary", two, False)
        ok("... not of this stage's own A, which has fewer runs and configurations", U.clean(seen["a"]) == a1 and U.clean(seen["e"]) == e2 and all(seen["a"][k]["D"] != s2["results"][k]["verdicts"][A]["D"] for k in S.HEADLINE))
        common = sum(len(X.keys(k[0])) for k in w2 if k[2] in (A, AC))
        ok("... A and Ac, which ran in both, have the same numbers: every one is compared, and the text says how many", {k: v for k, v in w2.items() if k[2] in (A, AC)}.items() <= w1.items() and f"that are equal in both stages: {common:,}" in text2 and "made by other code" not in text2)
        n = f"ends_RRA_P20_s9601_k910_A"
        keep = (two / f"{n}.json").read_text()
        r = json.loads(keep)
        r["runs"][1]["theta"][5] += 1e-9
        (two / f"{n}.json").write_text(json.dumps(r))
        ok("... a run of stage 2 that differs from stage 1's in the ninth digit stops the summary", "P20, RRA published under Ac, run (9601, 910, 910): stage 1 has other numbers for the same run" in stops(lambda: V.job("summary", two, False)))
        (two / f"{n}.json").write_text(keep)
        real = V.sha256
        other = lambda name: lambda p: "f" * 64 if str(p).endswith(f"recall_compare/{name}.py") else real(p)
        for name in ("scores", "report", "summary"):
            with patched((V, "sha256", other(name)), (U, "sha256", other(name))):
                ok(f"after a change of {name}.py the runs stay valid", V.read_manifest(one, False) == m1 and U.made_by()["code"][f"{name}.py"] == "f" * 64)
        with patched((V, "sha256", other("scores")), (U, "sha256", other("scores"))):
            s3 = V.job("summary", two, False)
            t3 = (two / V.TEXT).read_text()
        ok("... the summary is made again without a new run, says by which code, and that stage 1's own text was made by other code", s3["made_by"]["code"]["scores.py"] == "f" * 64 and s3["results"] == s2["results"] and s3["manifest"] == s2["manifest"] and "scores.py ffffffffffff" in t3
           and "its own text was made by other code than this one: make it again" in t3)
        for name in ("stages", "methods", "streams", "ours", "run_v522", "particles", "emulators"):
            with patched((V, "sha256", other(name))):
                ok(f"... after a change of {name}.py no job runs, nor the summary", f"code tools/recall_compare/{name}.py" in stops(lambda: V.read_manifest(one, False)) and "changed since the launch" in stops(lambda: V.job("summary", two, False)))
        (one / V.TEXT).unlink()
        ok("... stage 2 stops again when stage 1's text is gone", "which is not over: tables.md" in launch(two, more))
    code = "import sys; import tools.recall_compare.run_v522 as V; print(V.unlisted(), sorted(m for m in sys.modules if m.split('.')[-1] in ('scores', 'report', 'summary') and 'recall_compare' in m))"
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, cwd=V.ROOT, env=dict(os.environ, PYTHONPATH=os.pathsep.join([str(Path(V.__file__).resolve().parents[2]), os.environ.get("PYTHONPATH", "")])))
    ok("a job of a run imports none of the summary's files, nor anything the manifest does not hold", r.stdout.strip().splitlines()[-1:] == ["[] []"], r.stdout + r.stderr[-500:])


STUB = """#!/bin/bash
line=$(printf '%s|' "$@"); echo "$line" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$5" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; echo x > "$out/manifest.json"; exit 0 ;;
  jobs) [ "$6" = "$STUB_LOST" ] && exit 1
        case "$6" in ours) echo ours_1; echo ours_2 ;; ends) for i in 1 2 3 4 5; do echo "ends_$i"; done ;; settings) echo settings_1 ;; drift) [ -z "$STUB_EMPTY" ] && echo drift_1 || echo ;; cells) echo cells_1; echo cells_2 ;; *) echo "$6" ;; esac; exit 0 ;;
esac
[ "$6" = "$STUB_FAIL" ] && exit 3
echo "end|$6" >> "$STUB_LOG"
echo x > "$out/$6.json"
[ "$6" = summary ] && [ -z "$STUB_CUT" ] && echo x > "$out/tables.md"
exit 0
"""


def t_launcher():
    every_, mod = ["ours_1", "ours_2", *(f"ends_{i}" for i in range(1, 6)), "settings_1", "drift_1", "cells_1", "cells_2", "summary"], ["-W", "ignore::FutureWarning", "-m", "tools.recall_compare.run_v522"]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        for f in (root / ".venv/Scripts", root / Path(V.LAUNCHER).parent):
            f.mkdir(parents=True)
        shutil.copy(V.ROOT / V.LAUNCHER, root / V.LAUNCHER)
        py, calls, out, log = root / ".venv/Scripts/python", root / "calls", root / V.DIR / "stage1", root / "figs/recall/logs/s22_v522_stage1.log"
        py.write_text(STUB)
        py.chmod(0o755)

        def go(fail="", no="", cut="", empty="", lost="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_CUT=cut, STUB_EMPTY=empty, STUB_LOST=lost, STUB_LOG=str(calls))
            env = {k: v for k, v in dict(dict(STAGE="1"), **env).items() if v}
            return subprocess.run(["/bin/bash", str(root / V.LAUNCHER)], capture_output=True, text=True, env=dict(base, **{f"BRPC_V522_{k}": v for k, v in env.items()}))
        said = lambda n0=0: [v.rstrip("|").split("|") for v in calls.read_text().splitlines()[n0:]]
        there = lambda d=out: {p.stem for p in d.glob("*.json")} - {"manifest"}
        r = go(fail="ends_3", WORKERS="2")
        ok("the launcher: a failed job is logged and MISSING, exit code 1, the other jobs of its part are there, no later part starts", r.returncode == 1 and there() == {*every_[:7]} - {"ends_3"} and "DONE ends_3 rc=3" in log.read_text()
           and "MISSING ends_3" in log.read_text() and "PART settings" not in log.read_text(), r.stderr)
        n0 = len(said())
        r = go()
        new = said(n0)
        ok("... the same command again runs what is missing alone; 6 workers; every job with --study into the study's folder, the manifest first", r.returncode == 0 and there() == {*every_} and [c[5] for c in new if c[4:5] == ["run"]][0] == "ends_3"
           and sorted(c[5] for c in new if c[4:5] == ["run"]) == ["cells_1", "cells_2", "drift_1", "ends_3", "settings_1", "summary"] and new[0] == [*mod, "manifest", "--out", f"{V.DIR}/stage1", "--stage", "1", "--study"] and all(c == [*mod, "run", c[5], "--out", f"{V.DIR}/stage1", "--study"] for c in new if c[4:5] == ["run"])
           and "workers 6 stage 1" in log.read_text().splitlines()[-9:][0] + log.read_text() and "DEVELOPMENT" not in log.read_text())
        (out / "tables.md").unlink()
        n0, r1 = len(said()), go(cut="1")
        a = [c[5] for c in said(n0) if c[4:5] == ["run"]], r1.returncode
        n0, r2 = len(said()), go()
        ok("... a summary without its text is not there: made again, alone", a == (["summary"], 1) and [c[5] for c in said(n0) if c[4:5] == ["run"]] == ["summary"] and r2.returncode == 0)
        n0, r = len(said()), go(STAGE="2")
        new = said(n0)
        ok("... stage 2: its own folder and log, beside stage 1's", r.returncode == 0 and there(root / V.DIR / "stage2") == {*every_} == there() and new[0] == [*mod, "manifest", "--out", f"{V.DIR}/stage2", "--stage", "2", "--study"] and all(c[6:] == ["--out", f"{V.DIR}/stage2", "--study"] for c in new if c[4:5] == ["run"])
           and "stage 2" in (root / "figs/recall/logs/s22_v522_stage2.log").read_text().splitlines()[0])
        dev, n0 = root / "dev/stage2", len(said())
        r = go(DEV="--networks /a/folder --streams 9600 --arms PAPER", OUT=str(root / "dev"), WORKERS="1", STAGE="2")
        new = said(n0)
        done = [c[1] for c in new if c[0] == "end"]
        ok("... a development launch: its settings and folder, no --study, marked; the parts in their order", r.returncode == 0 and there(dev) == {*every_} and new[0] == [*mod, "manifest", "--out", str(dev), "--stage", "2", "--networks", "/a/folder", "--streams", "9600", "--arms", "PAPER"]
           and not any("--study" in c for c in new) and "DEVELOPMENT --networks" in (dev / "s22_v522_stage2.log").read_text() and done == every_, r.stderr)
        e1, n0 = root / "empty/stage3", len(said())
        r, r2 = go(DEV="--networks /a --streams 9600 --arms PAPER", OUT=str(root / "empty"), empty="1", STAGE="3"), go(DEV="--networks /a --streams 9600", OUT=str(root / "lost"), lost="drift")
        text = (root / "lost/stage1/s22_v522_stage1.log").read_text()
        ok("... a part without jobs, as the drift of a launch without MODE0, is passed over; one whose jobs cannot be asked for stops the launch", r.returncode == 0 and there(e1) == {*every_} - {"drift_1"} and "PART drift 0 jobs" in (e1 / "s22_v522_stage3.log").read_text() and r2.returncode == 1
           and "MISSING the jobs of drift" in text and "PART cells" not in text and not any(c[4:6] == ["run", ""] for c in said(n0)), r.stderr + r2.stderr)
        n0 = len(said())
        ok("... half of its settings, workers that are no number, a refused manifest, no stage or none there is: nothing started", all(q.returncode == 1 and "Nothing started" in q.stderr for q in (go(DEV="--plant"), go(OUT=str(dev)), go(WORKERS="0"), go(WORKERS="x"), go(no="1"),
            go(STAGE=""), go(STAGE="4"), go(STAGE="1 2")))
           and not any(c[4:5] == ["run"] for c in said(n0)))


def t_smoke():
    for var, plant in (("BRPC_V522_SMOKE", False), ("BRPC_V522_SMOKE_PLANT", True)):
        ds = sorted(Path(os.environ[var]).glob("stage*")) if os.environ.get(var) else []
        if not ds:
            print(f"SKIP  t_smoke: set {var} to the folder with the stage folders of finished development launches{' with --plant' * plant}")
        for d in ds:
            _smoke(d, plant)


def _smoke(d: Path, plant: bool):
    m = V.read_manifest(d, False)
    rec = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}
    ok(f"a development launch, {'the plant and A alone' if plant else 'stand-ins and artificial responses'}: {len(rec)} jobs, each in a process of its own", m["seeds"]["plant"] is plant and all(r["development"] for r in rec.values())
       and all(r["real"] is plant for n, r in rec.items() if n != "summary") and (not plant or m["seeds"]["ensembles"] == []))
    text = (d / V.TEXT).read_text()
    ok("... its tables are whole", whole(text) and "nan" not in text)
    if plant:
        held = sum(r["same_as_s13"] for n, r in rec.items() if n.startswith(("ends", "cells")))
        ok(f"... {held:,} values of A's runs are s13's", held == rec["summary"]["same_as_s13"] > 0)
        ok("... they compare nothing, so there is no text of a stage", "a part of the design, no comparison" in text)
    elif m["seeds"]["stage"] in G.RUN:
        v = rec["summary"]["verdict"]
        ok("... stage 1 leaves the verdict open, stage 2 gives one", v is None and "**Overall: open.**" in text if m["seeds"]["stage"] == 1 else f"**Overall: {v['word']}" in text)
    log = (d / f"s22_v522_{d.name}.log").read_text().splitlines()
    ok("... the log and the jobs' words hold no result", all(v.split()[0] in ("START", "PART", "DONE", "MISSING", "ALLDONE") for v in log) and all(re.fullmatch(rf"{re.escape(V.VERSION)}: \S+, [\d.]+ s", (d / f"{n}.txt").read_text().strip()) for n in m["jobs"]))


TESTS = (t_emulators, t_torch, t_cache, t_paths, t_streams, t_drift, t_noise, t_saved, t_lean, t_runs, t_settings, t_targets, t_answers, t_alarms, t_share, t_share_v517, t_share_grid, t_free, t_ours, t_plant, t_study, t_scores, t_nobody, t_report, t_rule, t_text, t_spec, t_design, t_launch, t_manifest, t_jobs, t_gather, t_stages, t_launcher, t_smoke)


def main(argv=None) -> int:
    torch.set_num_threads(1)
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not asked else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
