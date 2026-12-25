"""Checks of v5.26 (docs/notes/v526_spec.md, "Checks before the scored run" as its amendment leaves them: 1-5; and hand-made examples of every reading and limit).  Run from the repository root:

    python -m tools.recall_inverse.test_v526 [t_ratio ...]

SIMULATOR ROWS AND ARTIFICIAL RESPONSES ONLY.  This process can build development streams alone (stream seeds 9600-9699, split ids 900-999), and the plant's responses are not there: plant_frame gives
"not a number" for them (_watch below, set before anything is imported that could read them), so a number that used one would be none.  Nor can it open a file of figs/recall/s26 or s22.
Networks are trained here for a few epochs: the checks are about the code, not about how good a network is.
BRPC_V526_SMOKE      the folder of a finished development launch of figs/recall/logs/s26_v526_run.sh: adds t_smoke
faults_v526.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.special import logsumexp

from calib.recall import dim_real as D

BUILT = []                                               # every stream this process has made: (name, seed, split)


def _watch() -> None:
    """Module text."""
    stream, frame = D.make_real_stream, D.plant_frame

    def make_real_stream(name, seed, *a, **k):
        split = k.get("split_id")
        if a or k.get("response") != "emu" or split not in range(900, 1000) or (int(seed) not in range(9600, 9700) if name != "plant1" else int(seed) != 0):
            raise SystemExit(f"FAIL  a check asked for {name}, stream seed {seed}, split {split}, {k.get('response', 'real')} responses")
        BUILT.append((name, int(seed), int(split)))
        return stream(name, seed, **k)

    def plant_frame(mode):
        d = frame(mode)
        d["NetRevenue"] = math.nan
        return d

    def opened(event, args):
        if event == "open" and isinstance(args[0], (str, bytes)) and re.search(r"figs/recall/s(26|22)/", os.fsdecode(args[0]).replace(os.sep, "/")):
            raise SystemExit(f"FAIL  a check opened {os.fsdecode(args[0])}")
    D.make_real_stream, D.plant_frame = make_real_stream, plant_frame
    sys.addaudithook(opened)


_watch()

from tools.recall_compare import particles as PF         # noqa: E402
from tools.recall_emulator import data as DA             # noqa: E402
from tools.recall_emulator import learners as L          # noqa: E402
from tools.recall_grid import arms as A                  # noqa: E402
from tools.recall_grid import exact as E                 # noqa: E402
from tools.recall_nine import networks as N9             # noqa: E402
from tools.recall_refit import networks as RN            # noqa: E402

from . import cross as CR                                # noqa: E402
from . import laws as LW                                 # noqa: E402
from . import networks as NW                             # noqa: E402
from . import report as RE                               # noqa: E402
from . import run_v526 as V                              # noqa: E402
from . import scores as X                                # noqa: E402
from . import streams as S                               # noqa: E402

EPOCHS = 4
PART = {S.PAPER: (S.Unit(S.PAPER, None, 900), 13), S.R4: (S.Unit(S.R4, 9600, 900), 14)}      # a development stream and its first batches, a change among them


# ------------------------------------------------------------------------------------------------------------ helpers
def ok(what: str, cond, detail: str = "") -> None:
    print(("ok    " if cond else "FAIL  ") + what + (f"  [{detail}]" if detail and not cond else ""), flush=True)
    if not cond:
        raise SystemExit(1)


def refused(f, words: str) -> bool:
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return words in str(e)
    return False


@contextlib.contextmanager
def patched(*items):
    """Attributes set for a while: (object, name, value) .."""
    old = [(o, k, getattr(o, k)) for o, k, _ in items]
    try:
        for o, k, v in items:
            setattr(o, k, v)
        yield
    finally:
        for o, k, v in old:
            setattr(o, k, v)


same = lambda a, b: np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True)
near = lambda a, b, tol=1e-12: np.allclose(np.asarray(a, float), np.asarray(b, float), rtol=0, atol=tol)


def theirs() -> SimpleNamespace:
    """v5.22's streams, filters and scores: to compare with, here alone.  Another version of them can fail a check and cannot touch the study, whose jobs do not import them."""
    from tools.recall_compare import ours, scores, streams
    return SimpleNamespace(O=ours, X=scores, S=streams)


@lru_cache(None)
def rows() -> tuple:
    return V.training_rows()


@lru_cache(None)
def networks(first: int = NW.FIRST[0], epochs: int = EPOCHS) -> dict:
    """The twenty networks of a draw, trained for a few epochs."""
    return {NW.name_of(k, s): NW.fit(k, s, *rows(), epochs)[0] for k in NW.KINDS for s in NW.seeds(first)}


@lru_cache(None)
def models() -> NW.Models:
    return NW.Models(networks(), NW.FIRST[:1])


@lru_cache(None)
def two() -> NW.Models:
    """Two training draws."""
    return NW.Models({**networks(), **networks(NW.FIRST[1])}, NW.FIRST[:2])


@lru_cache(None)
def whole(part: str) -> SimpleNamespace:
    return S.make(PART[part][0], False)


def cut(s: SimpleNamespace, n: int) -> SimpleNamespace:
    """The first n batches of a stream of streams.make."""
    seg = [(a, min(k, n - a)) for a, k in s.truth.segments if a < n]
    return SimpleNamespace(unit=s.unit, digest=s.digest, rows=s.rows[:n], seen=SimpleNamespace(**{**vars(s.seen), "xy": s.seen.xy[:n]}),
                           truth=SimpleNamespace(theta=s.truth.theta[:n], segments=seg, level=s.truth.level[:n]))


def other(s: SimpleNamespace, change) -> SimpleNamespace:
    """The same stream with the batches change(t, x, y)."""
    out = copy.copy(s)
    out.seen = SimpleNamespace(**{**vars(s.seen), "xy": [change(t, x.copy(), y.copy()) for t, (x, y) in enumerate(s.seen.xy)]})
    return out


@lru_cache(None)
def part(name: str) -> SimpleNamespace:
    """The part of a development stream with the arms on it and all their laws."""
    s = cut(whole(name), PART[name][1])
    s.seen.repetitions = s.seen.repetitions[:2]
    a = LW.Arms(s.seen, models())
    return SimpleNamespace(s=s, a=a, got=a.run())


# ------------------------------------------------------------------------------------------------------------ check 1: guards
def t_guards():
    u = S.Unit
    never = [u(S.R4, v, 900) for v in (1090, 1091, 1092)] + [u(S.R4, 9600, v) for v in (500, 515, 529)] + [u(S.PAPER, None, 500)]
    ok("stream seeds 1090-1092 and splits 500-529 are refused by name in both kinds of run", all(refused(lambda: S.make(v, k), "never used") for v in never for k in (True, False)))
    ok("the study has PAPER and R4 with splits 400, 410, 420 of stream seeds 1080-1082 and nothing else", S.units(True) == [u("PAPER", None, None), u("R4", 1080, 400), u("R4", 1081, 410), u("R4", 1082, 420)]
       and all(refused(lambda: S.make(v, True), "not a study stream") for v in (u(S.R4, 1080, 401), u(S.R4, 1081, 400), u(S.PAPER, None, 900), u(S.R4, 9600, 900), u("P20", 1080, 400))))
    ok("a development run has stream seeds 9600-9699 with split ids 900-999, and PAPER's rows with such a number", all(v.split in range(900, 1000) for v in S.units(False))
       and all(refused(lambda: S.make(v, False), "not a development stream") for v in (*S.units(True), u(S.R4, 1083, 900), u(S.R4, 9600, 400), u(S.R4, 9700, 900), u(S.PAPER, None, 899))))
    asked, st = [], D.make_real_stream("plant1", 0, batch=20, row_split="orig", split_id=900, response="emu")
    with patched((S.C, "rebuilt", lambda *a: (asked.append(a), st)[1])):
        real = [S.make(v, True).seen.real for v in S.units(True)]
    ok("the study's streams are the earlier comparison's, by its own code", asked == [("PAPER", 0, None), ("R4", 1080, 400), ("R4", 1081, 410), ("R4", 1082, 420)] and all(real) and whole(S.PAPER).seen.real is False, str(asked))
    with tempfile.TemporaryDirectory() as td:
        dev, inside = Path(td), str(V.ROOT / "figs/recall/x")
        ok("a development run may not write to figs/recall, the study writes to its own folder and from committed files alone", refused(lambda: V.check_launch(inside, False), "may not write") and V.check_launch(dev, False) is None
           and refused(lambda: V.check_launch(dev, True), "writes to figs/recall/s26 only"))
        with patched((V.R, "uncommitted", lambda root, paths: [" M tools/recall_inverse/laws.py"] if tuple(paths) == V.COMMITTED else [])):
            ok("... an uncommitted file stops it, and is named", refused(lambda: V.check_launch(V.ROOT / V.DIR, True), "tools/recall_inverse/laws.py"))
    need = {"calib", "tools/recall_inverse", *(f"tools/recall_compare/{f}.py" for f in ("__init__", "emulators", "particles")), "tools/compare_brpc_plantsim.py", "docs/notes/v526_spec.md", V.LAUNCHER,
            "physical_data.csv", "factory_aggregated.npz", "nn_std.bundle.joblib"}
    ok("... these files among them", need <= set(V.COMMITTED), str(need - set(V.COMMITTED)))
    met = []                                             # a network and the plant's responses: here artificial ones that are said to be the plant's
    with tempfile.TemporaryDirectory() as td:
        names = {}
        for k, n in networks().items():
            (Path(td) / f"{k}.npz").write_bytes(n.content())
            names[k] = dict(sha256=hashlib.sha256(n.content()).hexdigest())
        m = NW.Models({k: N9.load(Path(td) / f"{k}.npz", v["sha256"]) for k, v in names.items()}, NW.FIRST[:1])
        real = SimpleNamespace(**{**vars(whole(S.PAPER).seen), "real": True, "xy": whole(S.PAPER).seen.xy[:1]})
        good, some = dict(name="freeze", development=False, networks=names), next(iter(names))
        bad = dict(none=None, development=dict(good, development=True), another=dict(good, name="train_1"), fewer=dict(good, networks={k: v for k, v in names.items() if k != some}),
                   digest=dict(good, networks={**names, some: dict(sha256="0" * 64)}), more=dict(good, networks={**names, "INV0_1": dict(sha256="0" * 64)}))
        met = [k for k, f in bad.items() if not refused(lambda: LW.Arms(real, m, f), "freeze record")]
        ok("a network meets the plant's responses only if the study's freeze record names it, and no other, by the digest of its file", not met and LW.Arms(real, m, good) is not None
           and refused(lambda: LW.Arms(real, models(), good), "freeze record"), str(met))


# ------------------------------------------------------------------------------------------------------------ check 2: the plant's rows and the scale
def t_rows():
    import pandas as pd
    read, seen = pd.read_csv, []
    with patched((pd, "read_csv", lambda *a, **k: (lambda d: (seen.append(set(d.columns)), d)[1])(read(*a, **k)))):
        x = S.inputs()
    ok("the inputs of both modes, 1,200 rows each, without reading a response", [v.shape for v in x.values()] == [(1200, 5)] * 2 and len(seen) == 1 and "NetRevenue" not in seen[0], str(seen))
    ok("no row of the plant has the input vector of a simulator row: 2,400 against all 2,000", S.strangers() == dict(plant=2400, simulator=2000))
    r, u = rows()
    with np.load(DA.ROOT / DA.NPZ, allow_pickle=False) as z:
        X = z["X"].astype(float)
    apart = [i for i in range(len(X)) if i not in set(r.id.tolist())]                     # inputs alone of a row that nobody trains on
    ok("... a planted one stops it, also one of the 400 that nobody trains on", all(refused(lambda: S.strangers(np.vstack([x[1][:5], X[i]])), "1 rows of the plant") for i in (int(r.id[0]), apart[7])))
    e = D.emulator()
    S.on_scale(r, e.x_s(r.X), r.X, u, r.y)
    ok("the training rows on A's scale are the training transforms' to 1e-6; a difference of 1e-5 in one input or response stops it", all(refused(lambda: S.on_scale(r, *v), "not on the scale") for v in
       ((e.x_s(r.X) + 1e-5 * (np.arange(8000) == 7).reshape(-1, 5), r.X, u, r.y), (e.x_s(r.X), r.X, u + 1e-5 * (np.arange(1600) == 7), r.y))))
    s = whole(S.R4)
    ok("a development stream passes; with inputs moved by 1e-5 it does not", S.check(s, r) == dict(plant=2400, simulator=2000)
       and refused(lambda: S.check(other(s, lambda t, x, y: (x + 1e-5 * (t == 3), y)), r), "not on the scale"))
    frame, scale = D.plant_frame, DA.Scale.fit(r.y)
    made = np.zeros(1200)                                # responses in dollars that give the stream's artificial ones
    made[np.concatenate(s.rows)] = scale.dollars(np.concatenate([y for _, y in s.seen.xy]))
    with patched((D, "plant_frame", lambda mode: frame(mode).assign(NetRevenue=made))):
        real = lambda q: SimpleNamespace(**{**vars(q), "seen": SimpleNamespace(**{**vars(q.seen), "real": True})})
        ok("in the study the responses are compared too", S.check(real(s), r) == dict(plant=2400, simulator=2000) and refused(lambda: S.check(real(other(s, lambda t, x, y: (x, y + 1e-5 * (t == 3)))), r), "not on the scale"))


def t_streams():
    T, bad = theirs(), []
    for name, (u, _) in PART.items():
        s, v = whole(name), T.S.make(T.S.Unit(name, u.seed, u.split, 0 if name == S.PAPER else u.split), False)
        w = T.S.seen(v)
        bad += [f"{name} x"] * (not all(same(x, b["x"]) for (x, _), b in zip(s.seen.xy, v.batches))) + [f"{name} y"] * (not all(near(y, b["y"], 1e-6) for (_, y), b in zip(s.seen.xy, v.batches)))
        bad += [f"{name} {k}" for k, a, b in (("batches", len(s.seen.xy), len(v.batches)), ("truth", s.truth.theta, w.theta), ("level", s.truth.level, w.level), ("rows", np.concatenate(s.rows), np.concatenate([b["rows"] for b in v.batches])))
                if not same(a, b)]
        bad += [f"{name} segments"] * (s.truth.segments != w.segments) + [f"{name} key"] * (S.key(s.seen, 0) != PF.key(w.part, w.seed, w.split, w.repetition))
    ok("the streams are v5.22's: batches, truths, levels, segments and the key of the random numbers", not bad, str(bad))
    p, r = whole(S.PAPER), whole(S.R4)
    ok("PAPER: 60 batches of 20, six levels once, three particle seeds; R4: 288 of 4, every level four times, one", (len(p.seen.xy), len(p.truth.segments), p.seen.repetitions) == (60, 6, (0, 1, 2)) and (len(r.seen.xy), len(r.truth.segments), r.seen.repetitions) == (288, 24, (0,))
       and {len(y) for _, y in p.seen.xy} == {20} and {len(y) for _, y in r.seen.xy} == {4} and len({S.key(p.seen, k) for k in range(3)}) == 3)


# ------------------------------------------------------------------------------------------------------------ the training
class Watcher:
    """In the place of a network: keeps its inputs and answers with a function of them."""

    def __init__(self, f):
        self.f, self.seen = f, []

    def __call__(self, z):
        self.seen.append(z.numpy().copy())
        return self.f(z)


def t_training():
    import sklearn.model_selection as MS
    import torch
    r, u = rows()
    F = L.features(r.X, r.theta)
    mean, sd = F.mean(0), F.std(0)
    Z, ten = (F - mean) / sd, lambda v: torch.from_numpy(np.asarray(v, np.float32))
    z, t = ten(Z), ten(u)
    mine, rec = NW.train(9, lambda net, i, training: torch.nn.functional.mse_loss(net(z[i]).squeeze(-1), t[i]), len(u), 54003, EPOCHS)
    his, old = L.train_network(Z, u, 54003, EPOCHS)
    ok("the training loop is the recipe: with the squared error its weights are learners.train_network's bit for bit", all(same(a, b) for v, w in zip(mine, his) for a, b in zip(v, w)) and rec["best_epoch"] == old["best_epoch"]
       and rec["validation"] == old["validation_mse"])
    ok("the classes' shares: half a share at 1 and 30 min, one everywhere else, together 1", near(NW.PI, np.array([0.5] + [1.0] * 28 + [0.5]) / 29.0) and near(NW.PI.sum(), 1.0))
    i, f = torch.arange(100, 164), lambda z: torch.sin(3.0 * z[:, 5]) + z[:, 9] * z[:, 0] + 0.2 * z[:, 8]             # any function of the ten inputs
    ok("INV0 has no noise, INV10 0.10", NW.NOISE == {"INV0": 0.0, "INV10": 0.10})
    for kind, noise in (("INV0", 0.0), ("INV10", 0.10)):
        w, _ = NW.train(10, NW.ratio_loss(r, u, mean, sd, noise, 54002), len(u), 54002, 2)
        ok(f"{kind} is trained with noise {noise}: the weights of a fit are those of the loop with that loss, bit for bit", all(same(a, b) for v, q in zip(w, NW.fit(kind, 54002, r, u, 2)[0].weights) for a, b in zip(v, q)))
        loss, w = NW.ratio_loss(r, u, mean, sd, noise, 54001), Watcher(lambda z: f(z)[:, None])
        got = [loss(w, i, True).item(), loss(w, i, True).item(), loss(w, i, False).item(), loss(w, i, False).item()]
        z = [v.reshape(64, 30, 10) for v in w.seen]
        cand = (L.features(np.repeat(r.X[100:164], 30, 0), np.tile(np.arange(1.0, 31.0), 64)) - mean) / sd
        ok(f"{kind}: the inputs are every row's nine features at the 30 whole minutes, and its response", all(near(v[:, :, :9], cand.reshape(64, 30, 9), 1e-5) and np.ptp(v[:, :, 9], axis=1).max() == 0 for v in z))
        e = [v[:, 0, 9] - u[100:164] for v in z]

        def by_hand(v):
            g = f(torch.from_numpy(v.reshape(-1, 10))).numpy().reshape(64, 30).astype(float)
            own = (r.theta[100:164] - 1).astype(int)
            return -(np.log(NW.PI[own]) + g[np.arange(64), own] - np.log((NW.PI * np.exp(g)).sum(1))).mean()
        fixed = NW.FIXED if noise else 1
        ok(f"{kind}: its loss is -log(pi_k e^g(k) / sum pi_j e^g(j)) at the row's level k, for the validation rows the mean over {fixed} fixed draw(s)", len(z) == 2 + 2 * fixed
           and near(got, [by_hand(z[0]), by_hand(z[1]), np.mean([by_hand(v) for v in z[2:2 + fixed]]), np.mean([by_hand(v) for v in z[2 + fixed:]])], 1e-5), str(got))
        if noise:
            many = np.concatenate([[loss(w, torch.arange(1600), True), w.seen[-1].reshape(1600, 30, 10)[:, 0, 9] - u][1] for _ in range(3)])
            ok(f"{kind}: noise of sd 0.10, new in every minibatch, the same eight for the validation rows", NW.FIXED == 8 and abs(many.std() - 0.10) < 0.005 and abs(many.mean()) < 0.005 and not near(e[0], e[1], 1e-3) and got[2] == got[3]
               and all(same(a, b) for a, b in zip(e[2:10], e[10:])) and len({tuple(v) for v in e}) == 10 and abs(np.corrcoef(e[0], e[2])[0, 1]) < 0.4)
        else:
            ok(f"{kind}: the simulator's rows as they are", max(np.abs(v).max() for v in e) < 1e-6)
        moved = NW.ratio_loss(r._replace(theta=np.roll(r.theta, 7)), u, mean, sd, noise, 54001)
        w2 = Watcher(lambda z: f(z)[:, None])
        moved(w2, i, True)
        ok(f"{kind}: a row's own theta is the class of the loss and no input: with other thetas the inputs are the same", same(w2.seen[0], w.seen[0]))
    draws, split, out = [], MS.train_test_split, {}
    with patched((MS, "train_test_split", lambda *a, **k: (lambda v: (draws.append(v[1].tolist()), v)[1])(split(*a, **k)))):
        for kind in NW.KINDS:
            out[kind] = NW.fit(kind, 54002, r, u, 2)
    ok("the four kinds with one training seed have the same 160 validation rows, and the epochs given", len(draws) == 4 and all(v == draws[0] and len(v) == 160 for v in draws) and all(rec["epochs"] == 2 for _, rec in out.values()) and RN.EPOCHS == 200)
    with NW.budget(2):
        e52, _ = N9.fit(N9.NINE, 54002, r, u)
    ok("FWD is recall_nine's E with other training seeds, bit for bit", out["FWD"][0].content() == e52.content())
    w, _ = L.train_network(np.column_stack([(r.X - r.X.mean(0)) / r.X.std(0), u]), (r.theta - r.theta.mean()) / r.theta.std(), 54002, 2)
    ok("NAIVE is the recipe's network from six inputs, the response among them, to theta", all(near(a, b, 1e-6) for v, q in zip(w, out["NAIVE"][0].weights) for a, b in zip(v, q)))
    ok("INV0 and INV10 of a seed begin with the same weights and differ by the noise", not same(out["INV0"][0].weights[0][0], out["INV10"][0].weights[0][0]) and out["INV0"][0].weights[0][0].shape == (128, 10))


# ------------------------------------------------------------------------------------------------------------ check 4: the ratio
def t_ratio():
    r, u = rows()
    i = np.arange(40, 60)
    X, y, m, lv = r.X[i], u[i], models(), NW.LEVELS
    softmax = lambda g: np.exp(g + np.log(NW.PI) - logsumexp(g + np.log(NW.PI), axis=-1, keepdims=True))
    for kind in NW.INVERSE:
        q = m.inverse[kind, 1]
        each = np.exp(q.each(X, y, lv))
        ok(f"{kind}: the sum over the levels of pi r is 1 for every row and network, and for the ensemble", near((NW.PI * each).sum(2), 1.0, 1e-12) and near((NW.PI * np.exp(q.log_ratio(X, y, lv))).sum(1), 1.0, 1e-12) and each.shape == (5, 20, 30))
        g = np.array([L.forward(n.weights, np.column_stack([(L.features(np.repeat(X, 30, 0), np.tile(lv, 20)) - n.mean) / n.sd, np.repeat(y, 30)])).reshape(20, 30) for n in q.nets])
        ok(f"{kind}: at whole minutes the ensemble's law of a row is the mean of the five softmaxes", near(NW.PI * np.exp(q.log_ratio(X, y, lv)), softmax(g).mean(0), 1e-12))
        one = NW.PI * np.exp(q.log_lik(X[:1], y[:1], lv))
        ok(f"{kind}: one row, T = 1: its own posterior", near(one / one.sum(), softmax(g).mean(0)[0], 1e-12))
        at = np.array([1.0, 5.5, 17.03, 30.0])
        T = {20: 3.85, 4: 1.45, 1: 1.0} if kind == "INV0" else {20: 1.0, 4: 1.0, 1: 1.0}
        ok(f"{kind}: a batch of 20, 4 or 1 rows is the sum of its rows' log ratios over T_N = {T[20]}, {T[4]}, {T[1]}", all(near(q.log_lik(X[:n], y[:n], at) * t, sum(q.log_ratio(X[k:k + 1], y[k:k + 1], at)[0] for k in range(n)), 1e-10)
                                                                                                                  and near(NW.temper(q.rho, n), t) for n, t in T.items()))
        mix = np.random.default_rng(3).permutation(20)
        ok(f"{kind}: the order of the rows changes nothing; a value does not depend on the thetas asked with it", near(q.log_lik(X[mix], y[mix], at), q.log_lik(X, y, at), 1e-10) and same(q.log_ratio(X, y, at)[:, 1:2], q.log_ratio(X, y, at[1:2]))
           and not near(q.log_lik(X, y[mix], at), q.log_lik(X, y, at), 1e-3))
    n = m.naive[1]
    by_hand = np.mean([L.forward(v.weights, np.column_stack([(X - r.X.mean(0)) / r.X.std(0), y])) for v in n.nets], 0) * r.theta.std() + r.theta.mean()
    ok("NAIVE: the five networks' mean in minutes, averaged over the rows, cut to [1, 30]", near(n.rows(X, y), by_hand, 1e-9) and near(n.batch(X, y), np.clip(by_hand.mean(), 1, 30), 1e-9) and n.batch(X, y + 1e3) in (1.0, 30.0) and n.batch(X, y - 1e3) in (1.0, 30.0))
    five = m.inverse["INV0", 1].nets
    ok("five networks of one kind with consecutive seeds are an ensemble, nothing else is", all(refused(lambda: NW.Inverse("INV0", v), "not the five networks") for v in (five[:4], five[::-1], m.inverse["INV10", 1].nets, [*five[:4], five[4]._replace(seed=54009)]))
       and refused(lambda: NW.Models({k: v for k, v in networks().items() if k != "INV0_54000"}, NW.FIRST[:1]), "not the networks of the design"))
    ok("the draws: 54000-54024 in fives, the cross-fit 54100-54124", [s for f in NW.FIRST for s in NW.seeds(f)] == list(range(54000, 54025)) and [s for k in range(5) for s in NW.seeds(CR.first_seed(k))] == list(range(54100, 54125)))


def t_draws():
    """Every training draw is read with its own networks."""
    s = cut(whole(S.PAPER), 3)
    s.seen.repetitions = (0,)
    both, second = LW.Arms(s.seen, two()).run(), LW.Arms(s.seen, NW.Models(networks(NW.FIRST[1]), NW.FIRST[1:2])).run()
    bad = []
    for m in (*NW.INVERSE, "FWD", "FWD10"):
        for what in ("alone", "grid"):
            v = getattr(both, what)
            bad += [(m, what)] * (not same(v[m, 2], getattr(second, what)[m, 1]) or near(v[m, 2], v[m, 1], 1e-3))
        bad += [(m, "particles")] * (not same(both.particles[m, 2][0], second.particles[m, 1][0]) or near(both.particles[m, 2][0], both.particles[m, 1][0], 1e-3))
    bad += [m for m in NW.INVERSE if both.agree[m, 2] != second.agree[m, 1] or both.agree[m, 1] == both.agree[m, 2]]
    ok("draw 2 beside draw 1 has the laws, runs and ratios that its networks have by themselves, bit for bit, and not those of draw 1: all models, alone, on the grid and with particles", not bad, str(bad))
    ok("... and NAIVE's estimates and FWD's noise scales", both.naive[2] == second.naive[1] != both.naive[1] and both.s2[2] == second.s2[1] != both.s2[1] and both.s2[0] == second.s2[0])


# ------------------------------------------------------------------------------------------------------------ what an arm reads
def t_blind():
    p = SimpleNamespace(s=cut(whole(S.PAPER), 5))
    p.s.seen.repetitions = (0,)
    ok("what the arms are given holds no theta, level, segment or row number", sorted(vars(p.s.seen)) == ["part", "real", "repetitions", "seed", "split", "xy"] and all(len(b) == 2 and b[0].shape == (20, 5) and b[1].shape == (20,) for b in p.s.seen.xy))
    lie = SimpleNamespace(**{**vars(p.s), "truth": SimpleNamespace(theta=p.s.truth.theta[::-1] * 0.7 + 3.0, segments=[(0, 2), (2, 3)], level=p.s.truth.level[::-1])})
    a, b = (V.measured(q, models(), only=[("INV0", 1), ("INV10", 1), ("FWD", 1)]) for q in (p.s, lie))
    keep = lambda r: {m: {h: ({k: {f: w[f] for f in ("mean", "low", "high")} for k, w in v.items()} if h == "free" else {f: v[f] for f in ("mean", "low", "high")}) for h, v in d["1"].items()} for m, d in r["arms"].items()}
    ok("with other true thetas, levels and changes every estimate, interval and ratio is the same bit for bit; the log scores are not", keep(a) == keep(b) and a["naive"] == b["naive"] and a["agree"] == b["agree"]
       and a["arms"]["INV0"]["1"]["alone"]["log"] != b["arms"]["INV0"]["1"]["alone"]["log"])
    r, u = rows()
    test, nets = r.take(np.arange(30)), {k: [networks()[NW.name_of(k, s)] for s in NW.seeds(54000)] for k in NW.KINDS}
    a, b = CR.answers(nets, test, u[:30]), CR.answers(nets, test._replace(theta=test.theta[::-1].copy()), u[:30])
    ok("nor do the answers in the cross-fit depend on the rows' own thetas", all(same(a[k], b[k]) for k in a))


def t_alone():
    p, T = part(S.PAPER), theirs()
    t, rng = 6, np.random.default_rng(5)
    q = other(p.s, lambda i, x, y: (x, y) if i == t else (x[rng.permutation(20)][:, ::-1] * 0.3, rng.standard_normal(20)))
    a = LW.Arms(q.seen, models())
    got = {(m, d): LW.alone(a.g, a.table(m, d)) for m, d in a.names}
    ok("alone reads its batch and nothing else: with every other batch replaced the law of batch 6 is the same bit for bit, for all models", all(same(v[t], p.got.alone[k][t]) and not same(v[t + 1], p.got.alone[k][t + 1]) and not same(v[t - 1], p.got.alone[k][t - 1])
                                                                                                                                               for k, v in got.items()))
    ok("... and NAIVE's estimate", models().naive[1].batch(a.X[t], a.sh.xy[t][1]) == p.got.naive[1][t] and len(p.got.naive[1]) == 13)
    bad = []
    for name in (S.PAPER, S.R4):
        w = part(name)
        for m, e in (("A", "A"), ("FWD", models().emulator(1))):
            c = T.O.Constant(w.a.sh, e)
            for tau, _ in w.s.truth.segments:
                mean = E.stats(w.a.g, w.got.alone[m, 1 if m == "FWD" else 0][tau])[0]
                bad += [(name, m, tau)] * (w.a.sh.minutes((mean, 0, 0, 0))[0] != c.query(tau, 1, None, False)["flat"][T.O.MEAN])
    ok("alone with FWD and with A is v5.22's constant theta at the first batch of every segment, bit for bit", not bad, str(bad))
    i, U = 3, p.a.g.U
    X, (x, y) = p.a.X[i], p.s.seen.xy[i]
    f = models().forward.at(x, p.a.g.x)[models().emulator(1)]
    sse = ((y - f) ** 2).sum(1)
    want = {"FWD": -sse / (2 * max(0.01, sse.min() / 20)), "FWD10": -sse / 0.02, "INV0": models().inverse["INV0", 1].log_ratio(X, y, p.a.to_minutes(p.a.g.x)).sum(0) / 3.85,
            "INV10": models().inverse["INV10", 1].log_ratio(X, y, p.a.to_minutes(p.a.g.x)).sum(0)}
    ok("the law of a batch by hand: uniform x L with FWD's noise from the batch, FWD10's 0.10, INV0's 3.85 and INV10's 1", all(near(p.got.alone[m, 1][i], U + v, 1e-8) for m, v in want.items()) and sse.min() / 20 > 0.0101)
    ok("the largest mean log ratio of a batch, untempered", all(near(p.got.agree[m, 1][i], want[m].max() * (3.85 if m == "INV0" else 1.0) / 20, 1e-10) for m in NW.INVERSE))


# ------------------------------------------------------------------------------------------------------------ checks 3 and 5: the filter
def t_free():
    T, bad = theirs(), []
    for name in (S.PAPER, S.R4):
        p = part(name)
        for m, d, e in (("A", 0, "A"), ("FWD", 1, models().emulator(1))):
            net = None if m == "A" else LW.Ensemble(e, models().forward.sets[e])
            for k, v in p.got.particles[m, d].items():
                old = PF.Whole(p.a.sh, e, net, PF.key(name, p.s.seen.seed, p.s.seen.split, k), len(p.s.seen.xy), 1, None)
                bad += [(name, m, k)] * (old.mean != v[:, 0].tolist())
            grid, _ = T.O.Ours.whole(SimpleNamespace(sh=p.a.sh, v=SimpleNamespace(batches=p.s.seen.xy)), e, None)
            mine = [p.a.sh.minutes((E.stats(p.a.g, a)[0], 0, 0, 0))[0] for a in p.got.grid[m, d]]
            bad += [(name, m, "grid")] * (not near(grid, mine, 1e-9))
    ok("FWD free and A free are v5.22's filter without boundaries, bit for bit, and on the grid its grid filter", not bad, str(bad))
    p = part(S.PAPER)
    ok("two particle seeds are two runs", all(not same(v[0], v[1]) for v in p.got.particles.values()))
    with patched((PF.Whole, "__init__", lambda self, *a, **k: setattr(self, "mean", [0.0]))):
        ok("a run whose filter with A is not v5.22's stops", refused(lambda: LW.Arms(cut(p.s, 2).seen, models()).run([("A", 0)]), "not v5.22's"))
    t, rng, at = 7, np.random.default_rng(6), np.array([3, 400, 777, 1200])
    q = other(p.s, lambda i, x, y: (x, y) if i <= t else (x[::-1] * 0.5, rng.standard_normal(20)))
    b, seen = LW.Arms(q.seen, models()).run(), []
    for k in p.got.grid:
        seen += [k] * (not (same(b.grid[k][:t + 1], p.got.grid[k][:t + 1]) and all(same(b.particles[k][r][:t + 1], v[:t + 1]) for r, v in p.got.particles[k].items())) or same(b.grid[k][t + 1:], p.got.grid[k][t + 1:]))
    ok("no look-ahead: other batches from t + 1 on change no number up to t, on the grid and with particles, for all models", not seen, str(seen))
    bad = []
    for m, d in p.a.names:
        f = p.a.filter(m, d, (1, 2))
        bad += [m] * (not all(near(f.loglik(i, p.a.g.x[at][:, None]), p.a.table(m, d)[i][at], 1e-8) for i in (0, 9)))
    ok("the likelihood at the particles is the grid's at the same thetas, for all models", not bad, str(bad))
    run = PF.Run(p.a.filter("INV0", 1, (1, 2)), [1, 2, PF.TAG, 1]).first(0, None, A.W)
    o = np.argsort(run.th[:, 0])
    c, x = np.cumsum(run.w[o]), run.th[o, 0]
    want = p.a.sh.prob.err_zero + p.a.sh.prob.err_scale * np.array([run.w @ run.th[:, 0], x[np.searchsorted(c, 0.05)], x[np.searchsorted(c, 0.95)]])
    ok("a run's numbers: the weighted mean and the weighted 5 % and 95 % points of the particles", near(LW.free_run(p.a.filter("INV0", 1, (1, 2)), p.a.sh, (1, 2))[0], want, 1e-9))


def t_grid():
    s = cut(whole(S.PAPER), 25)
    fit = {k: [NW.fit(k, v, *rows(), 25)[0] for v in NW.seeds(54000)] for k in NW.INVERSE}
    m = copy.copy(models())
    m.inverse = {(k, 1): NW.Inverse(k, v) for k, v in fit.items()}
    a = LW.Arms(s.seen, m)
    got = a.run([(k, 1) for k in NW.INVERSE])
    for k in NW.INVERSE:
        grid = np.array([a.sh.minutes((E.stats(a.g, v)[0], 0, 0, 0))[0] for v in got.grid[k, 1]])
        rm = lambda v: float(np.sqrt(np.mean((v - s.truth.theta) ** 2)))
        far = np.mean([rm(v[:, 0]) - rm(grid) for v in got.particles[k, 1].values()])
        ok(f"{k}: the particles within v5.22's limit of the grid on 25 batches, 3 particle seeds (RMSE {far:+.4f} min)", abs(far) <= X.LIMIT and all(np.sqrt(np.mean((v[:, 0] - grid) ** 2)) < 0.15 for v in got.particles[k, 1].values()))


# ------------------------------------------------------------------------------------------------------------ the cross-fit
def t_cross():
    r, u = rows()
    of = CR.folds(r)
    ok("the folds are data.folds with seed 5260", same(of, DA.folds(r.X, r.theta, 5, np.random.default_rng(5260))) and np.bincount(of).min() > 300)
    asked, ready = [], {(k, i): networks()[NW.name_of(k, 54000 + i)] for k in NW.KINDS for i in range(5)}

    def fit(kind, seed, rr, uu, epochs):
        asked.append((kind, seed, set(rr.id.tolist()), same(uu, u[np.flatnonzero(of != 2)]), epochs))
        return ready[kind, seed % 5]._replace(seed=seed), dict(seed=seed)
    with patched((NW, "fit", fit)):
        rec = CR.fold(2, r, u, 7)
    held = set(r.id[of == 2].tolist())
    ok("fold 2: twenty networks with its own seeds, trained on the rows of the other folds and on none of its own", [(k, s) for k, s, *_ in asked] == [(k, s) for k in NW.KINDS for s in range(54110, 54115)] and all(not v & held and len(v) == 1600 - len(held) and good and e == 7 for *_, v, good, e in asked)
       and set(r.id[rec["rows"]].tolist()) == held)
    theta = r.theta[of == 2]
    found = {n: CR.batches(theta, n, 2) for n in CR.SIZES}
    per = len(found[4]) // CR.PARTITIONS
    ok("its batches: 4 rows of one level and of this fold, no row twice in a partition, as many as the levels have; none of 20", CR.SIZES == (4, 20) and all(len(set(theta[b])) == 1 and len(set(b.tolist())) == 4 for b in found[4])
       and all(len(np.unique(np.concatenate(found[4][p * per:(p + 1) * per]))) == 4 * per for p in range(CR.PARTITIONS)) and per == int((np.unique(theta, return_counts=True)[1] // 4).sum()) and found[20] == [] and len(rec["batches"]["20"]["level"]) == 0)
    test = r.take(np.flatnonzero(of == 2))
    a, i = CR.answers({k: [ready[k, j] for j in range(5)] for k in NW.KINDS}, test, u[of == 2]), found[4][11]
    e, arms = D.emulator(), LW.Arms(SimpleNamespace(part="PAPER", seed=None, split=900, real=False, repetitions=(0,), xy=[(e_x, u[of == 2][i]) for e_x in [D.emulator().x_s(test.X[i])]]), models())
    got = CR.of_batch(a, i)
    ok("the laws of a batch there are those of the arms alone on the same rows", all(near(got["laws"][m], LW.alone(arms.g, arms.table(m, 1))[0], 1e-6) for m in ("INV0", "INV10", "FWD", "FWD10")) and near(got["naive"], models().naive[1].batch(test.X[i], u[of == 2][i]), 1e-9))
    b = lambda level, mean, low, high, log: dict(level=level, models={**{m: dict(mean=mean, low=low, high=high, log=log) for m in CR.MODELS[:4]}, "NAIVE": dict(mean=mean)}, agree=dict(INV0=[1.0] * len(level), INV10=[2.0] * len(level)))
    none = b([], [], [], [], [])
    t = CR.table([dict(batches={"4": b([5.0, 30.0, 7.0], [6.0, 28.0, 7.0], [4.0, 27.0, 6.0], [5.5, 29.0, 8.0], [-1.0, -2.0, 9.0]), "20": none}), dict(batches={"4": b([5.0, 20.0], [8.0, 20.5], [6.0, 19.0], [9.0, 21.0], [-4.0, 1.0]), "20": none})])
    q = t["4"]["models"]["INV10"]
    ok("its table by hand: RMSE per level, over the six, 10-25 min and all; coverage at 5-25 min; the log score over the six levels", near([q["5"], q["30"], q["20"], q["six"], q["10-25"], q["all 30"], q["cover"], q["log"]],
       [math.sqrt(5), 2.0, 0.5, math.sqrt(14.25 / 4), 0.5, math.sqrt(14.25 / 5), 2 / 3, -1.5]) and math.isnan(q["10"]) and t["4"]["batches"] == 5 and t["20"]["batches"] == 0 and t["4"]["agree"]["INV10"] == [2.0] * 3 and "cover" not in t["4"]["models"]["NAIVE"])


# ------------------------------------------------------------------------------------------------------------ scores
def t_scores():
    prob = A.C.context().prob
    g = A.grid_of(prob, LW.F.POINTS)
    zero, unit = prob.err_zero, prob.err_scale
    d = X.describe(g, [g.U], [12.34], zero, unit)
    ok("the uniform law: mean 15.5 min, 90 % interval 2.45 to 28.55, log score log(1 / 29)", near([d["mean"][0], d["low"][0], d["high"][0], d["log"][0]], [15.5, 2.45, 28.55, -math.log(29)], 1e-9))
    x, a = zero + unit * g.x, np.full(1201, -np.inf)
    a[[300, 301]] = math.log(0.5)                        # density: a trapezoid of height h = 1 / (2 steps) between two points, falling to 0 at their neighbours
    step = x[1] - x[0]
    with np.errstate(all="ignore"):
        s = [X.log_score(g, a, (v - zero) / unit, unit) for v in (x[300], x[300] + 0.25 * step, x[299] + 0.5 * step, 25.0)]
    ok("a law between two points: 0.99 x its density per minute at the truth, linear between the points, + 0.01 / 29; far away log(0.01 / 29) = -7.97", near(s, [math.log(0.99 / (2 * step) + 0.01 / 29)] * 2 + [math.log(0.99 / (4 * step) + 0.01 / 29), math.log(0.01 / 29)], 1e-9)
       and round(s[-1], 2) == -7.97)
    truth = SimpleNamespace(theta=np.array([5.0] * 3 + [30.0] * 2 + [10.0] * 6), segments=[(0, 3), (3, 2), (5, 6)], level=np.array([5] * 3 + [30] * 2 + [10] * 6))
    e = np.array([1, -2, 2, 5, 1, 3, 0, -1, 2, 0, 4.0])
    q = X.score(truth.theta + e, truth)
    rm = lambda *v: math.sqrt(sum(k * k for k in v) / len(v))
    ok("the scores of a run by hand: all batches, 5, 10-25 and 30 min, the first, second, third and later batches after a change without the stream's first segment", near([q[k] for k in ("rmse", "rmse 5", "rmse 10-25", "rmse 10", "rmse 30", "rmse n 1", "rmse n 2", "rmse n 3", "rmse n 4+")],
       [rm(*e), rm(1, 2, 2), rm(3, 0, 1, 2, 0, 4), rm(3, 0, 1, 2, 0, 4), rm(5, 1), rm(5, 3), rm(1, 0), 1.0, rm(2, 0, 4)]) and math.isnan(q["rmse 15"]))
    T, w = theirs(), whole(S.R4)
    est = w.truth.theta + np.random.default_rng(1).standard_normal(288)
    seg = [dict(tau=a, len=n, reg=int(w.truth.level[a]) // 5 - 1, revisit=False) for a, n in w.truth.segments]
    old, new = T.X.score(est, w.truth.theta, seg, w.truth.theta), X.score(est, w.truth)
    ok("... they are v5.22's scores", all(near(new[k], old[k]) for k in new) and set(new) <= set(old))
    n = {k: int(v.sum()) for k, v in X.subsets(whole(S.PAPER).truth).items()}
    ok("the batches of PAPER: 46 judged, 55 without the first after a change, 10 at 30 min", n == {"judged": 46, "all": 60, "after first": 55, "5": 10, "10-25": 40, "30": 10}, str(n))
    v = dict(low=truth.theta - np.array([1, 1, -1, 1, 1, -1, 1, 1, -1, 1, 0]), high=truth.theta + 1.0, log=np.arange(11.0))
    c = X.uncertainty(v, truth)
    ok("coverage, width and log scores by hand", near([c["judged"]["cover"], c["all"]["cover"], c["after first"]["cover"], c["5"]["cover"], c["10-25"]["cover"], c["30"]["cover"], c["all"]["width"], c["judged"]["log"], c["all"]["median"]],
       [6 / 8, 8 / 11, 7 / 9, 2 / 3, 4 / 6, 1.0, 15 / 11, np.mean([0, 1, 2, 6, 7, 8, 9, 10]), 5.0]) and "log" not in X.uncertainty(dict(low=v["low"], high=v["high"]), truth)["all"])
    ok("honest: a coverage from 0.85 to 0.95, both ends in", [X.honest(k) for k in (0.849, 0.85, 0.9, 0.95, 0.951)] == [False, True, True, True, False])
    u = {1: {"p0": {"all": dict(cover=0.5)}, "p1": {"all": dict(cover=0.7)}}, 2: {"p0": {"all": dict(cover=0.9)}, "p1": {"all": dict(cover=0.9)}}}
    ok("averages: over the runs, then over the draws", near(X.pooled(u, "all", "cover"), 0.75) and X.pooled(u, "all", "log") is None
       and near(X.average({("INV0", "free"): {1: {"a": dict(rmse=1.0), "b": dict(rmse=2.0)}, 2: {"a": dict(rmse=4.0), "b": dict(rmse=4.0)}}}, ("INV0", "free")), 2.75))


# ------------------------------------------------------------------------------------------------------------ readings and limits
def t_limits():
    one = lambda *D: X.judge(np.array(D)[:, None], "first", "second")
    say = lambda q: (q["word"], q["who"])
    cases = {"0.05 on all five draws is clear, for the first arm": ((0.05,) * 5, ("clear", "first")), "-0.05: for the second": ((-0.05,) * 5, ("clear", "second")), "0.049 is unclear": ((0.049,) * 5, ("unclear", None)),
             "four of five draws are enough": ((0.1, 0.1, 0.1, 0.1, -0.01), ("clear", "first")), "... also for the second arm": ((-0.1, 0.01, -0.1, -0.1, -0.1), ("clear", "second")),
             "three of five are not": ((0.3, 0.3, 0.3, -0.01, -0.01), ("unclear", None)), "a draw at 0 is on no side": ((0.2, 0.2, 0.2, 0.0, 0.0), ("unclear", None)), "four draws against the sign of the mean do not count": ((-0.5, 0.01, 0.01, 0.01, 0.01), ("unclear", None)),
             "0.02 is level": ((0.02,) * 5, ("level", None)), "-0.02 too": ((-0.02,) * 5, ("level", None)), "a mean of 0 with draws on both sides too": ((0.4, -0.4, 0.2, -0.2, 0.0), ("level", None)), "0.021 is unclear": ((0.021,) * 5, ("unclear", None)),
             "a mean over 0.05 with three draws is unclear, not level": ((0.2, 0.2, 0.2, -0.1, -0.1), ("unclear", None))}
    bad = [f"{k}: {say(one(*D))}" for k, (D, want) in cases.items() if say(one(*D)) != want]
    ok(f"the limits on {len(cases)} hand-made examples", not bad, "; ".join(bad))
    ok("a number that is none stops the reading", refused(lambda: one(0.1, 0.1, 0.1, 0.1, math.nan), "not finite"))
    D = np.array([[0.1, 0.3, 0.2], [0.0, 0.2, 0.1], [0.2, 0.4, 0.3], [0.1, 0.3, 0.2], [0.1, 0.3, 0.2]])
    q = X.judge(D, "a", "b")
    ok("D_j are the means over the runs; the SD over the draws and the SD over the runs stand apart, n - 1; no standard error", near(q["each"], [0.2, 0.1, 0.3, 0.2, 0.2]) and near([q["D"], q["sd_draws"], q["sd_runs"]], [0.2, math.sqrt(0.02 / 4), 0.1]) and q["runs"] == 3
       and not any("se" == k or "error" in k for k in q) and math.isnan(one(0.1, 0.1, 0.1, 0.1, 0.1)["sd_runs"]))
    s = lambda **v: {k: dict(rmse=x) for k, x in v.items()}
    book = {("INV0", "free"): {d: s(p0=0.4, p1=0.5) for d in range(1, 6)}, ("FWD", "free"): {d: s(p0=0.5 + d / 10, p1=0.5) for d in range(1, 6)}, ("INV0", "alone"): {d: s(one=0.6) for d in range(1, 6)}, ("A", "free"): {0: s(p0=1.0, p1=1.2)},
            ("NAIVE", "alone"): {d: s(one=2.0) for d in range(1, 5)}}
    f = lambda a, b: X.differences(book, a, b)
    ok("D = the second arm's RMSE - the first's, by draw and run; a run without random numbers stands beside every particle seed, A beside every draw", near(f(("INV0", "free"), ("FWD", "free")), [[0.1 + d / 10, 0.0] for d in range(1, 6)])
       and near(f(("INV0", "alone"), ("FWD", "free")), [[d / 10 - 0.1, -0.1] for d in range(1, 6)]) and near(f(("INV0", "free"), ("A", "free")), [[0.6, 0.7]] * 5) and refused(lambda: f(("NAIVE", "alone"), ("FWD", "free")), "training draws"))


def book_of(values: dict, runs=("p0", "p1", "p2")) -> dict:
    """A book with these RMSE for every draw and run; alone and NAIVE have the single run."""
    keys = dict.fromkeys(X.RMSE, 1.0)
    return {(m, how): {d: {r: dict(keys, **{"rmse": v, "rmse 10-25": 2.0 * v}) for r in (runs if how == "free" else (X.ONE,))} for d in ((0,) if m == "A" else range(1, 6))}
            for (m, how), v in {**values, **{(m, "free grid"): v for (m, how), v in values.items() if how == "free"}}.items()}


BASE = {("INV0", "alone"): 0.60, ("INV0", "free"): 0.40, ("INV10", "alone"): 0.70, ("INV10", "free"): 0.50, ("FWD", "alone"): 0.62, ("FWD", "free"): 0.49, ("FWD10", "alone"): 0.80, ("FWD10", "free"): 0.45, ("A", "alone"): 1.0, ("A", "free"): 0.9, ("NAIVE", "alone"): 2.0}


def t_readings():
    q = X.readings(book_of(BASE))
    said = {k: [(v["first"], v["second"], round(v["D"], 6), v["word"]) for v in (*r["main"], *r["beside"])] for k, r in q.items()}
    want = {3: [("INV0 alone", "FWD free", -0.11, "clear"), ("INV10 alone", "FWD free", -0.21, "clear"), ("NAIVE alone", "FWD free", -1.51, "clear")],
            1: [("INV0 free", "FWD free", 0.09, "clear"), ("INV10 free", "FWD free", -0.01, "level"), ("INV10 free", "FWD10 free", -0.05, "clear")],
            2: [("INV0 alone", "FWD alone", 0.02, "level"), ("INV10 alone", "FWD alone", -0.08, "clear"), ("INV10 alone", "FWD10 alone", 0.10, "clear")],
            4: [("INV0 free", "INV0 alone", 0.20, "clear"), ("INV10 free", "INV10 alone", 0.20, "clear"), ("FWD free", "FWD alone", 0.13, "clear"), ("FWD10 free", "FWD10 alone", 0.35, "clear")]}
    ok("the four readings on a hand-made book, in the order 3, 1, 2, 4: their pairs, D and words; NAIVE and FWD10 stand beside", said == want and list(q) == [3, 1, 2, 4] and [len(r["main"]) for r in q.values()] == [2, 2, 2, 4], str(said))
    second = X.readings(book_of({**BASE, ("INV0", "free"): 0.45}), "rmse 10-25")
    ok("the second printing takes the RMSE over 10-25 min", near([v["D"] for v in second[1]["main"]], [0.08, -0.02], 1e-9))
    v = {k: X.verdict(k, r["main"]) for k, r in q.items()}
    ok("their sentences", v == {3: "The forward model with the filter is better than one batch alone with the inverse model: FWD free is clear against both INV0 alone and INV10 alone.", 1: "The inverse model INV0 is better: INV0 free against FWD free. INV10 free against FWD free: level.",
                               2: "INV0 alone against FWD alone: level. FWD alone is better than INV10 alone, but not than both inverse models.", 4: "the filter helps INV0; the filter helps INV10; the filter helps FWD; the filter helps FWD10."}, str(v))
    c = lambda first, word, who=None: dict(first=first, second="FWD free", word=word, who=who, grid=[])
    bad = []
    for a, b in itertools.product(("ahead", "behind", "level", "unclear"), repeat=2):
        kinds = lambda n, k: c(n, "clear", n if k == "ahead" else "FWD free") if k in ("ahead", "behind") else c(n, k)
        s = X.verdict(1, [kinds("INV0 free", a), kinds("INV10 free", b)])
        bad += [(a, b, s)] * (("The forward model is better" in s) != (a == b == "behind") or ("The inverse model INV0 is better" in s) != (a == "ahead") or ("The inverse model INV10 is better" in s) != (b == "ahead")
                              or not ("INV0" in s and "INV10" in s) or ("No clear difference" in s) != ({a, b} <= {"level", "unclear"}) or ("but not than both" in s) != ((a == "behind") != (b == "behind")))
    ok("\"The forward model is better\" only if it is clear against both, \"the inverse model is better\" names the variant, and every sentence names both", not bad, str(bad))
    bad, sides = [], ("one batch alone with the inverse model", "the forward model with the filter")
    for a, b in itertools.product(("ahead", "behind", "level", "unclear"), repeat=2):
        kinds = lambda n, k: c(n, "clear", n if k == "ahead" else "FWD free") if k in ("ahead", "behind") else c(n, k)
        s = X.verdict(3, [kinds("INV0 alone", a), kinds("INV10 alone", b)])
        bad += [(a, b, s)] * (not all(v in s.lower() for v in sides) or not all(all(v in t.lower() for v in sides) for t in re.split(r"(?<=\.) (?=[A-Z])", s)) or not ("INV0" in s and "INV10" in s) or "The forward model is better" in s or "The inverse model" in s
                              or ("One batch alone with the inverse model INV0 is better than the forward model with the filter" in s) != (a == "ahead") or ("than one batch alone with the inverse model:" in s) != (a == b == "behind"))
    ok("reading 3 compares without and with the filter: every sentence names one batch alone with the inverse model and the forward model with the filter", not bad and all(v in X.READINGS[3][0] for v in sides), str(bad[:3]))
    ok("reading 4 also says that the filter harms, or a word", X.verdict(4, [dict(c("INV0 free", "clear", "INV0 alone"), second="INV0 alone"), dict(c("INV10 free", "unclear"), second="INV10 alone")]) == "the filter harms INV0; INV10: unclear.")


def t_missed():
    """The second amendment: a draw whose particles miss the grid is read on the grid, for both arms."""
    book = book_of(BASE)

    def grid(model: str, d: int, v: float) -> None:
        book[model, "free grid"][d] = {X.ONE: dict(book[model, "free grid"][d][X.ONE], **{"rmse": v, "rmse 10-25": 3.0 * v})}
    grid("INV0", 2, 0.38), grid("INV0", 3, 0.3799), grid("FWD", 3, 0.475), grid("FWD", 4, 0.47)
    miss = X.missed(book)
    ok("0.02 min from the grid is within the limit, 0.0201 is not", [(m, d) for m, d, _ in miss] == [("INV0", 3)] and near(miss[0][2], 0.0201))
    q = X.readings(book, "rmse", miss)
    one, three, four = q[1]["main"], q[3]["main"], q[4]["main"]
    ok("that draw of INV0 free against FWD free is read on the grid for both arms, 0.475 - 0.3799, the other draws and the other arms on the particles", near(one[0]["each"], [0.09, 0.09, 0.0951, 0.09, 0.09]) and one[0]["grid"] == [3] and one[0]["word"] == "clear"
       and near(one[1]["each"], [-0.01] * 5) and one[1]["grid"] == [], str(one))
    ok("... so is INV0 free against INV0 alone; FWD, which does not miss, stays on its particles in the readings without INV0 free", near(four[0]["each"], [0.20, 0.20, 0.2201, 0.20, 0.20]) and four[0]["grid"] == [3] and near(three[0]["each"], [-0.11] * 5)
       and [v["grid"] for r in q.values() for v in (*r["main"], *r["beside"])].count([3]) == 2)
    ok("the second printing takes the grid's RMSE over 10-25 min in the draw that missed over all batches", near(X.readings(book, "rmse 10-25", miss)[1]["main"][0]["each"], [0.18, 0.18, 3 * 0.0951, 0.18, 0.18]))
    ok("the words: which draw of which comparison", X.on_grid(one[0]) == "draw 3: grid, not read with particles" and X.on_grid(one[1]) == "" and X.verdict(1, one) ==
       "The inverse model INV0 is better: INV0 free against FWD free. INV10 free against FWD free: level. (INV0 free against FWD free, draw 3: grid, not read with particles)", X.verdict(1, one))
    far = book_of({**BASE, ("INV0", "alone"): 12.2, ("INV0", "free"): 13.2})
    for d, v in ((2, 13.09), (5, 13.16)):
        far["INV0", "free grid"][d] = {X.ONE: dict.fromkeys(X.RMSE, v)}
    q = X.readings(far, "rmse", X.missed(far))
    ok("an arm 13 min behind whose particles miss the grid in two draws is clearly behind, in words too", (q[1]["main"][0]["word"], q[1]["main"][0]["who"], q[1]["main"][0]["grid"]) == ("clear", "FWD free", [2, 5]) and near(q[1]["main"][0]["each"], [-12.71, -12.60, -12.71, -12.71, -12.67])
       and X.verdict(1, q[1]["main"]) == "FWD free is better than INV0 free, but not than both inverse models. INV10 free against FWD free: level. (INV0 free against FWD free, draws 2, 5: grid, not read with particles)"
       and X.verdict(4, q[4]["main"]).startswith("the filter harms INV0; ") and X.verdict(4, q[4]["main"]).endswith(". (INV0 free against INV0 alone, draws 2, 5: grid, not read with particles)"), X.verdict(1, q[1]["main"]))
    a = X.gridded(book, ("INV0", "free"), ("A", "free"), [("A", 0, 0.1)])
    ok("a miss of A stands beside every draw; the arms alone and the grid have no particles to miss", a == [1, 2, 3, 4, 5] and X.gridded(book, ("INV0", "alone"), ("FWD", "alone"), [("INV0", 1, 1.0), ("FWD", 2, 1.0)]) == []
       and near(X.differences(book, ("INV0", "free"), ("A", "free"), "rmse", a)[2], 0.9 - 0.3799))
    r4 = {(m, how): {1: {"k1": dict(rmse=v), "k2": dict(rmse=v + 1)}} for (m, how), v in {("INV0", "free"): 5.0, ("INV0", "free grid"): 4.0, ("FWD", "free"): 1.0, ("FWD", "free grid"): 1.5}.items()}
    ok("on R4 every stream has its own grid", near(X.differences(r4, ("INV0", "free"), ("FWD", "free"), "rmse", [1]), [[-2.5, -2.5]]) and X.filled(r4, [("INV0", 1, 1.0)])["INV0", "free"] == {1: {"k1": dict(rmse=4.0), "k2": dict(rmse=5.0)}})
    full = X.filled(book, miss)
    ok("the main table has the grid's numbers in that draw alone", [full["INV0", "free"][d]["p1"]["rmse"] for d in range(1, 6)] == [0.40, 0.40, 0.3799, 0.40, 0.40] and book["INV0", "free"][3]["p1"]["rmse"] == 0.40 and full["FWD", "free"] == book["FWD", "free"])
    book = {("INV0", "free"): {1: {"p0": {"rmse": 0.5, "rmse n 1": 1.0}, "p1": {"rmse": 0.7, "rmse n 1": 1.4}}}, ("INV0", "free grid"): {1: {X.ONE: {"rmse": 0.55, "rmse n 1": 1.1}}}}
    tr = {("INV0", "free"): {1: {"p0": [1.0, 2.0], "p1": [1.0, 5.0]}}, ("INV0", "free grid"): {1: {X.ONE: [1.0, 2.0]}}}
    (m,) = X.reference(book, tr, "INV0")
    ok("the three measures by hand: the two differences of the RMSE, the distance of the trajectories", near([m["rmse"], m["first"], m["distance"]], [0.05, 0.1, (0 + math.sqrt(4.5)) / 2]))


# ------------------------------------------------------------------------------------------------------------ report and runner
def tables_of(text: str) -> list:
    out, now = [], []
    for line in [*text.splitlines(), ""]:
        if line.startswith("|"):
            now.append(line.count("|"))
        elif now:
            out.append(now)
            now = []
    return out


def fake(book: dict, truth, units: list) -> SimpleNamespace:
    """A stream type as run_v526.gathered makes it, with invented intervals."""
    u = {s: dict(cover=0.9, width=1.0, log=-1.0, median=-0.5) for s in X.SUBSETS}
    free = {s: dict(cover=0.8, width=1.1) for s in X.SUBSETS}
    runs = sorted({r for d in book["INV0", "free"].values() for r in d})
    return SimpleNamespace(units=units, book=book, uncertainty={a: {d: {r: free if a[1] == "free" else u for r in rs} for d, rs in v.items()} for a, v in book.items() if a[0] != "NAIVE"},
                           trajectories={a: {d: {r: truth.theta.tolist() for r in rs} for d, rs in v.items()} for a, v in book.items()}, agree={m: [0.5, 1.0, 1.5] for m in NW.INVERSE}, s2=dict(A=[0.01, 0.04], FWD=[0.01]), truth={r: truth for r in runs},
                           digest={r: "d" for r in runs}, seconds=1.0)


def t_report():
    types = {S.PAPER: fake(book_of(BASE), whole(S.PAPER).truth, ["PAPER"]), S.R4: fake({a: ({d: {"R4_s9600_k900": next(iter(v.values()))} for d, v in ds.items()}) for a, ds in book_of(BASE).items()}, whole(S.R4).truth, ["R4_s9600_k900"])}
    types[S.PAPER].book["FWD10", "free grid"][4][X.ONE]["rmse"] = 0.6
    b = dict(level=[5.0, 10.0], models={**{m: dict(mean=[5.0, 11.0], low=[4.0, 9.0], high=[6.0, 12.0], log=[0.0, 0.0]) for m in CR.MODELS[:4]}, "NAIVE": dict(mean=[1.0, 2.0])}, agree=dict(INV0=[1.0, 1.0], INV10=[1.0, 1.0]))
    none = dict(level=[], models={m: {f: [] for f in (CR.FIELDS if m != "NAIVE" else ("mean",))} for m in CR.MODELS}, agree=dict(INV0=[], INV10=[]))
    cross = json.loads(json.dumps(V.clean(CR.table([dict(batches={"4": b, "20": none})]))))
    seen, recs = {}, {"freeze": dict(crossfit=cross, networks={}), **{f"train_{d}": dict(seconds=1.0) for d in range(1, 6)}, **{f"fold_{k}": dict(seconds=1.0) for k in range(5)}}
    old = dict(same=["PAPER_p0"], files={}, rows={S.PAPER: {"RRA published": {"p0": dict.fromkeys(X.RMSE, 3.25), "p1": dict.fromkeys(X.RMSE, 3.35)}}})
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "freeze.json").write_text("{}")
        for dev in (True, False):
            m = dict(development=dev, commit="c", key="k", specs={V.SPEC: "s"}, code={}, seeds=V.plan(dict(streams=1, particles=3), False))
            with patched((V, "gathered", lambda out, m: types), (V, "own_record", lambda out, name, m: recs[name]), (V, "earlier", lambda folder, t: old if Path(folder) == V.ROOT / "figs/recall/s22/stage1" else None)):
                seen[dev] = V.report_job("report", td, m)
    text = seen[False]["markdown"]
    ok("tables.md: whole tables, no number that is none, a development run says so", all(len(set(t)) == 1 for v in seen.values() for t in tables_of(v["markdown"])) and "nan" not in text and "DEVELOPMENT RUN" in seen[True]["markdown"] and "DEVELOPMENT RUN" not in text and len(tables_of(text)) >= 15)
    json.dumps({k: v for k, v in seen[False].items()}, allow_nan=False)
    at = [text.index(f"### Reading {k}:") for k in (3, 1, 2, 4)]
    first = text[at[0]:at[1]]
    ok("the owner's question first, NAIVE beside it; PAPER decides, R4 is printed; INV0 and INV10 in every reading", at == sorted(at) and text.index("## The readings") < at[0] and "can the filter be dispensed with?" in first and "NAIVE alone against FWD free (beside)" in first and "PAPER (decides)" in first
       and "R4 (printed, decides nothing)" in first and all("INV0" in text[a:b] and "INV10" in text[a:b] for a, b in zip(at, [*at[1:], text.index("## The arms")])))
    line = next(v for v in text.splitlines() if v.startswith("| RRA published"))
    ok("the paper's methods stand under the main table with the words \"with emulator A\", no reading names them", "with emulator A" in line and "3.300" in line and "| 2 |" in line and "RRA" not in text[:text.index("## The arms")] and "no records on this stream yet" in text and "not looked for in a development run" in seen[True]["markdown"])
    line = next(v for v in text.splitlines() if "INV10 free against FWD10 free (beside)" in v)
    ok("a draw whose particles miss the grid is marked and named in every table, and its comparison is read on the grid", "FWD10 draw 4 (-0.150)" in text and "| FWD10 (forward, noise fixed at 0.10), free, on the grid | 0.480" in text and "| FWD10 (forward, noise fixed at 0.10), free * | 0.480" in text
       and "| level; draw 4: grid, not read with particles |" in line and "-0.050 -0.050 -0.050 +0.100 -0.050" in line and "| FWD10 free (particles; off the grid in draw 4) |" in text and re.search(r"\| PAPER \| FWD10 \| 4 \| -0\.150 \|[^\n]*\| grid \|", text) is not None
       and "(FWD10 free against FWD10 alone, draw 4: grid, not read with particles)" in text and "not used" not in text, line)
    ok("NAIVE's line names both sides", "One batch alone with NAIVE, one number per row and their mean, against the forward model with the filter (NAIVE alone against FWD free): PAPER clear (FWD free has the smaller error)" in first)
    ok("the cross-fit says that no fold has a batch of 20 rows", "Batches of 20 rows of one level from one fold: none exists." in text and "no fold has them" in text)


def t_records():
    """From the laws to a stream's record, and from the records to the tables: every number in its own place."""
    s = cut(whole(S.PAPER), 3)
    s.seen.repetitions = (0, 1)
    names = [("INV0", 2), ("INV10", 1), ("INV10", 2), ("FWD", 1), ("FWD", 2), ("FWD10", 2), ("A", 0)]
    a, rec, bad = LW.Arms(s.seen, two()), V.measured(s, two(), only=names), []

    def minutes(law) -> np.ndarray:                      # mean, 5 % and 95 % points of a law on the grid
        p = np.exp(law - logsumexp(law))
        return a.sh.prob.err_zero + a.sh.prob.err_scale * np.array([p @ a.g.x, *E.ends(a.g, law, (0.05, 0.95))])
    for m, d in names:
        L, r = a.table(m, d), rec["arms"][m][str(d)]
        want = {"alone": [minutes(a.g.U + v) for v in L], "free grid": [minutes(v) for v in LW.free_grid(a.g, a.dyn, L)]}
        bad += [(m, d, how) for how, v in want.items() if not near(np.array([r[how][k] for k in ("mean", "low", "high")]).T, v, 1e-9)] + [(m, d, "same laws")] * near(r["alone"]["mean"][1:], r["free grid"]["mean"][1:], 1e-9)
        for p in (0, 1):
            w = LW.free_run(a.filter(m, d, S.key(s.seen, p)), a.sh, S.key(s.seen, p))
            bad += [(m, d, p)] * (not same(np.array([r["free"][str(p)][k] for k in ("mean", "low", "high")]).T, w))
    ok("a stream's record: alone is the law of every batch by itself, free grid that of the filter on the grid, free every particle run, under their own model and draw", not bad, str(bad))
    plan, base, w = V.plan(dict(streams=2, particles=2), False), {}, lambda c: 1.5 * c
    todo = [(m, d) for m in LW.MODELS for d in ((0,) if m == "A" else range(1, 6))]

    def off(u, m, d, how, p=0) -> float:                 # the invented error of an arm on a stream, another one for each
        b = base.setdefault((u.name, m, d), 0.2 + 0.03 * len(base))
        return b + {"alone": 0.1, "free grid": 0.0, "free": 0.005 + 0.002 * p}[how]
    est = lambda th, c, log=True: dict(mean=(th + c).tolist(), low=(th + c - w(c)).tolist(), high=(th + c + w(c)).tolist(), **(dict(log=[-c] * len(th)) if log else {}))
    with tempfile.TemporaryDirectory() as td:
        out, m0 = Path(td), dict(key="k", development=True, commit="c", specs={V.SPEC: "s"}, code={}, seeds=plan)
        (out / "freeze.json").write_text("{}")
        for u in V.units(plan):
            st = S.make(u, False, 2)
            th = st.truth.theta
            arms = {m: {str(d): {"alone": est(th, off(u, m, d, "alone")), "free grid": est(th, off(u, m, d, "free grid")), "free": {str(p): est(th, off(u, m, d, "free", p), False) for p in st.seen.repetitions}} for k, d in todo if k == m} for m in LW.MODELS}
            r = dict(V.about(st), name=f"stream_{u.name}", manifest="k", development=True, version=V.VERSION, seconds=1.0, freeze=V.sha256(out / "freeze.json"), arms=arms, naive={str(d): (th - 2 - d).tolist() for d in range(1, 6)},
                     s2={str(d): [0.01 * (d + 1)] for d in range(6)}, agree={f"{m} {d}": [d + 10.0 * (m == "INV10")] for m in NW.INVERSE for d in range(1, 6)})
            (out / f"stream_{u.name}.json").write_text(json.dumps(r))
        types, bad = V.gathered(out, m0), []
        for u in V.units(plan):
            t, th = types[u.part], S.make(u, False, 2).truth.theta
            for m, d in todo:
                for how, p, run in [("alone", 0, u.name), ("free grid", 0, u.name), *(("free", p, f"p{p}" if u.part == S.PAPER else u.name) for p in ((0, 1) if u.part == S.PAPER else (0,)))]:
                    run, c = X.ONE if u.part == S.PAPER and how != "free" else run, off(u, m, d, how, p)
                    q = t.uncertainty[m, how][d][run]["judged"]
                    bad += [(u.name, m, d, how, p)] * (not (near([t.book[m, how][d][run][k] for k in ("rmse", "rmse 5", "rmse 10-25", "rmse 30")], c, 1e-9) and near(q["width"], 2 * w(c), 1e-9) and near(np.array(t.trajectories[m, how][d][run]) - th, c, 1e-9)
                                                               and (how == "free") == ("log" not in q) and (how == "free" or near(q["log"], -c, 1e-9))))
            bad += [(u.name, "NAIVE", d) for d in range(1, 6) if not near(t.book["NAIVE", "alone"][d][X.ONE if u.part == S.PAPER else u.name]["rmse"], 2 + d, 1e-9)]
        n = {S.PAPER: 1, S.R4: 2}
        bad += [part for part, t in types.items() if t.agree != dict(INV0=[1.0, 2.0, 3.0, 4.0, 5.0] * n[part], INV10=[11.0, 12.0, 13.0, 14.0, 15.0] * n[part]) or not near(sorted(t.s2["FWD"]), sorted([0.02, 0.03, 0.04, 0.05, 0.06] * n[part])) or t.s2["A"] != [0.01] * n[part]]
        ok("the records of the streams come back under their own model, way, draw and run: scores, intervals, log scores, trajectories; so do NAIVE, the noise scales and the largest ratios", not bad and set(types) == set(n), str(bad[:5]))
        none = {"4": dict(batches=0), "20": dict(batches=0)}
        recs = {"freeze": dict(crossfit=none, networks={}), **{f"train_{d}": dict(seconds=1.0) for d in range(1, 6)}, **{f"fold_{k}": dict(seconds=1.0) for k in range(5)}}
        with patched((V, "own_record", lambda o, name, m, real=V.own_record: recs[name] if name in recs else real(o, name, m))):
            text = V.report_job("report", td, m0)["markdown"]
        rows, bad = {}, []
        for v in re.split(r"\n### (?=PAPER: RMSE|R4: RMSE|PAPER: the central|R4: the central)", text)[1:]:
            rows[v.split(":")[0], "RMSE" in v.splitlines()[0]] = {c[1].strip(): [k.strip() for k in c[2:-1]] for c in (line.split("|") for line in v.split("log score:")[0].splitlines() if line.startswith("|"))}
        for part in n:
            for m in LW.MODELS:
                for how, words in RE.HOW.items():
                    at = lambda f: np.mean([np.mean([f(off(u, m, d, how, p)) for u in V.units(plan) if u.part == part for p in ((0, 1) if how == "free" and part == S.PAPER else (0,))]) for k, d in todo if k == m])
                    got = rows[part, True][f"{RE.NAMES[m]}, {words}"][0], rows[part, False][f"{m} {how}" + " (particles)" * (how == "free")][6]
                    bad += [(part, m, how, got)] * (got != (f"{at(lambda c: c):.3f}", f"{at(lambda c: 2 * w(c)):.3f}"))
        ok("... and the tables show the means of exactly these, for every arm alone, free and on the grid", not bad and len(rows) == 4, str(bad[:4]))


def t_earlier():
    truth = whole(S.PAPER).truth
    types = {S.PAPER: fake(book_of(BASE), truth, ["PAPER"]), S.R4: fake({a: {d: {"R4_s1080_k400": next(iter(v.values()))} for d, v in ds.items()} for a, ds in book_of(BASE).items()}, whole(S.R4).truth, ["R4_s1080_k400"])}
    types[S.PAPER].trajectories["A", "free"] = {0: {f"p{p}": (truth.theta + p).tolist() for p in range(3)}}
    base = dict(version="v5.22 two emulators", development=False, real=True, digest="d", truth=truth.theta.tolist())
    ours = lambda p, by=0.0: dict(base, free=dict(A=dict(free=(truth.theta + p + by).tolist())))
    runs = dict(base, runs=[dict(emulator="A", method="C-E", cell="published", theta=(truth.theta + 1).tolist()), dict(emulator="Ac", method="C-E", cell="published", theta=(truth.theta + 9).tolist())])

    def go(files: dict) -> dict:
        with tempfile.TemporaryDirectory() as td:
            for k, v in files.items():
                (Path(td) / f"{k}.json").write_text(json.dumps(v))
            return V.earlier(Path(td), types)
    got = go({"ours_PAPER_p0": ours(0), "ours_PAPER_p2": ours(2), "ours_PAPER_p7": ours(5), "ends_C-E_PAPER_p1_A": runs, "ends_C-E_PAPER_p8_A": runs, "ends_C-E_PAPER_p8_E52100": runs, "manifest": {}})
    ok("v5.22's records: free with A compared on the runs both have, the methods' rows with emulator A alone, over all its particle seeds", got["same"] == ["PAPER_p0", "PAPER_p2"] and list(got["rows"][S.PAPER]) == ["C-E published"]
       and {k: v["rmse"] for k, v in got["rows"][S.PAPER]["C-E published"].items()} == {"p1": 1.0, "p8": 1.0} and len(got["files"]) == 5, str(got["files"]))
    ok("... a free with A that is not ours number for number stops the report", refused(lambda: go({"ours_PAPER_p1": ours(1, 1e-13 * 50)}), "is not v5.22's"))
    ok("... so does a record of a development run, of artificial responses, another stream, other truths", all(refused(lambda: go({"ours_PAPER_p0": dict(ours(0), **v)}), "no record of v5.22's stage 1") for v in (dict(development=True), dict(real=False), dict(digest="x"), dict(truth=[1.0]), dict(version="v"))))
    ok("... no records, no rows", V.earlier(Path("/nowhere"), types) == dict(same=[], rows={}, files={}))


def t_spec():
    ok("the constants of the code and of our filter are the specification's", not refused(V.precheck, ""))
    todo = [(NW, "FIRST", tuple(range(54005, 54030, 5))), (NW, "NOISE", dict(INV0=0.0, INV10=0.2)), (NW, "FIXED", 4), (NW, "RHO", dict(INV0=0.10, INV10=0.0)), (NW, "RHO", dict(INV0=0.15, INV10=0.05)), (NW, "FOLD_SEED", 1), (NW, "CROSS", 54200), (LW, "FLOOR", 0.05), (LW, "ENDS", (0.025, 0.975)),
            (LW.PF, "SHARE", 0.5), (LW.PF, "M", 512), (S, "PARTICLES", 4), (S, "NEVER", dict(seeds=range(1090, 1092), splits=range(500, 530))), (S, "STUDY", S.STUDY[:3]), (X, "RULE", dict(X.RULE, clear=0.04)), (X, "RULE", dict(X.RULE, level=0.03)), (X, "RULE", dict(X.RULE, draws=3)), (X, "LIMIT", 0.03),
            (X, "UNIFORM", 0.02), (X, "HONEST", (0.8, 0.95)), (X, "JUDGED", (5, 30))]
    bad = []
    for o, k, v in todo:
        with patched((o, k, v)):
            bad += [(k, v)] * (not refused(V.precheck, "the constants are not those of"))
    ok(f"each of {len(todo)} changed ones is refused", not bad, str(bad))


def t_runner():
    with tempfile.TemporaryDirectory() as td:
        out, given = Path(td) / "a", dict(streams=1, particles=1, epochs=3)
        m = V.make_manifest(out, given, False)
        ok("the jobs in their order: cross-fit, training, freeze, streams, report", m["jobs"] == [*(f"fold_{k}" for k in range(5)), *(f"train_{d}" for d in range(1, 6)), "freeze", "stream_PAPER", "stream_R4_s9600_k900", "report"]
           and [n for p in V.PARTS for n in V.jobs(p, V.plan({}, True))][11:] == ["stream_PAPER", "stream_R4_s1080_k400", "stream_R4_s1081_k410", "stream_R4_s1082_k420", "report"])
        ok("the same launch again finds its manifest, another one is refused", V.make_manifest(out, given, False) == m and refused(lambda: V.make_manifest(out, dict(given, epochs=4), False), "other runs"))
        away, kept, bad = out / "manifest.json", (out / "manifest.json").read_text(), []
        away.unlink()
        (out / "fold_0.json").write_text("{}")
        ok("results without a manifest: no new one is made beside them, and no job starts", refused(lambda: V.make_manifest(out, given, False), "and no manifest.json") and not away.exists() and refused(lambda: V.job("fold_1", out, False), "manifest.json is missing"))
        (out / "fold_0.json").unlink()
        away.write_text(kept)
        for f in ("INV0_54000.npz", "fold_0.txt", "tables.md"):
            alone = Path(td) / f.replace(".", "_")
            alone.mkdir()
            (alone / f).write_text("x")
            bad += [f] * (not refused(lambda: V.make_manifest(alone, given, False), "and no manifest.json") or (alone / "manifest.json").exists())
        (Path(td) / "empty").mkdir()
        (Path(td) / "empty/s26_v526_run.log").write_text("START\n")
        ok("... also beside a network, a job's words or the tables alone; an empty folder, or one with a log, gets a new one", not bad and V.make_manifest(Path(td) / "empty", given, False)["key"] == m["key"] and V.make_manifest(out, given, False) == m, str(bad))
        ok("settings: none for the study, 1-3 streams and particle seeds and a number of epochs for a development run", refused(lambda: V.plan(given, True), "no settings") and all(refused(lambda: V.plan({**given, **v}, False), "a development launch needs") for v in (dict(streams=4), dict(particles=0), dict(epochs=0), dict(epochs=201), dict(streams=None))))
        did, stub = [], lambda name, out, m: (did.append(name), dict(answer=1))[1]
        with patched((V, "JOBS", dict.fromkeys(V.PARTS, stub)), (V, "no_physical", lambda: did.append("closed")), (V, "unlisted", list)):
            ok("a job does not start before the jobs of the earlier parts have ended", refused(lambda: V.job("train_1", out, False), "train comes after crossfit") and refused(lambda: V.job("stream_PAPER", out, False), "comes after") and not did and refused(lambda: V.job("fold_7", out, False), "not a job"))
            for n in m["jobs"][:-1]:
                V.job(n, out, False)
            ok("before a cross-fit or training job begins the plant's file is closed to its process", did[:4] == ["closed", "fold_0", "closed", "fold_1"] and did.count("closed") == 10 and did[did.index("train_5") + 1] == "freeze")
        r = V.own_record(out, "fold_0", m)
        ok("a record names its launch; one of another launch is refused", r["manifest"] == m["key"] and r["development"] is True and refused(lambda: V.own_record(out, "fold_0", dict(m, key="x")), "not that job"))
        with patched((V, "JOBS", dict(report=lambda *a: dict(markdown="text"))), (V, "unlisted", list)):
            (out / V.TEXT).write_text("old")
            V.job("report", out, False)
            ok("the report's text is written after its record", (out / V.TEXT).read_text() == "text" and "markdown" not in json.loads((out / "report.json").read_text()))
        with patched((V, "JOBS", dict(report=lambda *a: V.fail("no")))):
            refused(lambda: V.job("report", out, False), "no")
            ok("... an old one does not outlive the start of a new job", not (out / V.TEXT).exists() and not (out / "report.json").exists())
        with patched((V, "unlisted", lambda: ["tools/x.py"]), (V, "JOBS", dict(report=stub))):
            ok("a job that imported a module that is not in the manifest stops", refused(lambda: V.job("report", out, False), "tools/x.py"))
        with patched((X, "LIMIT", 0.03)):
            ok("a constant changed since the launch stops the jobs", refused(lambda: V.read_manifest(out, False), "design limit"))
        ok("a development folder is none of the study", refused(lambda: V.read_manifest(out, True), "development folder"))
        full, made = Path(td) / "b", {}                  # the freeze job on small networks: every draw of the design with one draw's weights
        full.mkdir()
        for d, f in enumerate(NW.FIRST, 1):
            nets = {}
            for k in NW.KINDS:
                for i, s in enumerate(NW.seeds(f)):
                    c = networks()[NW.name_of(k, 54000 + i)]._replace(seed=s).content()
                    (full / f"{NW.name_of(k, s)}.npz").write_bytes(c)
                    nets[NW.name_of(k, s)] = dict(kind=k, draw=d, seed=s, sha256=hashlib.sha256(c).hexdigest(), training={}, seconds=0.0)
            made[f"train_{d}"] = dict(networks=nets)
        with patched((V, "own_record", lambda out, name, m: made.get(name, {})), (CR, "table", lambda recs: dict(folds=len(recs)))):
            z = V.freeze_job("freeze", full, m)
            ok("the freeze record: 100 networks by the digests of their files, and the out-of-fold tables", len(z["networks"]) == 100 and z["crossfit"] == dict(folds=5) and all(v["sha256"] == V.sha256(full / f"{k}.npz") for k, v in z["networks"].items()))
            f = full / "INV10_54007.npz"
            f.write_bytes(f.read_bytes() + b" ")
            ok("... a network whose file has changed is refused", refused(lambda: V.freeze_job("freeze", full, m), "is not the file"))
    ok("numbers that are none are null in a record", V.clean({("INV0", 1): np.array([1.0, math.nan]), "a": np.float64(2.0)}) == {"INV0 1": [1.0, None], "a": 2.0})


def t_job():
    """A process of its own, as a job is: what it imports, and that a training job cannot open the plant's file."""
    code = ("from tools.recall_inverse import run_v526 as V\nprint(V.unlisted())\nV.no_physical()\nV.training_rows()\nfrom calib.recall import dim_real as D\n"
            "try:\n    D.plant_frame(1)\nexcept SystemExit:\n    print('closed')\n")
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], cwd=V.ROOT, capture_output=True, text=True)
    ok("once a training job has begun its process can read the simulator's rows and cannot open the plant's file", r.stdout.splitlines()[1:] == ["closed"], r.stderr[-300:])
    ok("a job imports no repository module that the manifest does not hold", r.stdout.splitlines()[0] == "[]", r.stdout)


def t_code():
    here = Path(S.__file__).parent
    files = {f"tools/recall_inverse/{p.name}" for p in here.glob("*.py")} - {f"tools/recall_inverse/{n}.py" for n in ("test_v526", "faults_v526")}
    ok("the manifest holds every file of the package", files == set(V.OWN))
    got = set()
    for f in V.OWN:
        for n in ast.walk(ast.parse((V.ROOT / f).read_text())):
            if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("tools.recall_compare"):
                got |= {f"{n.module}.{a.name}" if n.module == "tools.recall_compare" else n.module for a in n.names}
    ok("of tools/recall_compare the study imports the frozen particles.py and emulators.py alone", got == {"tools.recall_compare.particles", "tools.recall_compare.emulators"}, str(got))


STUB = """#!/bin/bash
echo "$*" >> "$STUB_LOG"
shift 4
cmd=$1; shift
[ "$cmd" = manifest ] && { [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$2"; echo '{}' > "$2/manifest.json"; exit 0; }
[ "$cmd" = jobs ] && { case $1 in crossfit) echo fold_0; echo fold_1;; train) echo train_1; echo train_2;; streams) echo stream_PAPER; echo stream_R4;; *) echo $1;; esac; exit 0; }
sleep 0.1
[ "$1" = "$STUB_FAIL" ] && exit 3
echo '{}' > "$3/$1.json"
[ "$1" = report ] && [ -z "$STUB_CUT" ] && echo text > "$3/tables.md"
echo "end $1" >> "$STUB_LOG"
exit 0
"""


def t_launcher():
    jobs = ["fold_0", "fold_1", "train_1", "train_2", "freeze", "stream_PAPER", "stream_R4", "report"]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td).resolve()
        for f in (root / ".venv/Scripts", root / Path(V.LAUNCHER).parent):
            f.mkdir(parents=True)
        shutil.copy(V.ROOT / V.LAUNCHER, root / V.LAUNCHER)
        py, calls, out, log = root / ".venv/Scripts/python", root / "calls", root / V.DIR, root / "figs/recall/logs/s26_v526_run.log"
        py.write_text(STUB)
        py.chmod(0o755)

        def go(fail="", no="", cut="", **env):
            base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_CUT=cut, STUB_LOG=str(calls))
            return subprocess.run(["/bin/bash", str(root / V.LAUNCHER)], capture_output=True, text=True, env=dict(base, **{f"BRPC_V526_{k}": v for k, v in env.items()}))
        said = lambda n=0: calls.read_text().splitlines()[n:] if calls.is_file() else []
        there = lambda d=out: {p.stem for p in d.glob("*.json")} - {"manifest"}
        ran = lambda lines: [v.split()[5] for v in lines if " run " in v and not v.startswith("end")]
        r = go(fail="freeze")
        ok("the launcher: a failed job is logged and MISSING, exit code 1, no later part starts: without a freeze record no stream", r.returncode == 1 and there() == set(jobs[:4]) and "DONE freeze rc=3" in log.read_text() and "MISSING freeze" in log.read_text() and "PART streams" not in log.read_text(), r.stderr)
        n = len(said())
        r = go()
        new = said(n)
        ok("... the same command again runs what is missing alone, two workers by default, every job with --study into the study's folder, the manifest first", r.returncode == 0 and there() == {*jobs} and sorted(ran(new)) == sorted(jobs[4:]) and new[0].endswith(f"manifest --out {V.DIR} --study")
           and all(v.endswith(f"--out {V.DIR} --study") for v in new if " run " in v) and "workers 2" in log.read_text() and "DEVELOPMENT" not in log.read_text())
        (out / "tables.md").unlink()
        n, r1 = len(said()), go(cut="1").returncode
        a, n, r2 = ran(said(n)), len(said()), go().returncode
        ok("... a report without its text is not there: made again, alone", a == ["report"] and (r1, r2) == (1, 0) and ran(said(n)) == ["report"])
        dev, n = root / "dev", len(said())
        r = go(DEV="--streams 1 --particles 1", OUT=str(dev), WORKERS="1")
        new = said(n)
        ok("... a development launch: its settings and folder, no --study, marked; the parts in their order", r.returncode == 0 and there(dev) == {*jobs} and new[0].endswith(f"manifest --out {dev} --streams 1 --particles 1") and not any("--study" in v for v in new)
           and "DEVELOPMENT --streams 1 --particles 1" in (dev / "s26_v526_run.log").read_text() and [v.split()[1] for v in new if v.startswith("end")] == jobs, r.stderr)
        n = len(said())
        ok("... half of its settings, workers that are no number or more than two, a refused manifest (uncommitted files): nothing started", all(q.returncode == 1 and "Nothing started" in q.stderr for q in (go(DEV="--streams 1"), go(OUT=str(dev)), go(WORKERS="0"), go(WORKERS="x"), go(WORKERS="3"), go(WORKERS="12"), go(no="1"))) and not ran(said(n)))


def t_smoke():
    d = os.environ.get("BRPC_V526_SMOKE")
    if not d:
        print("SKIP  t_smoke: set BRPC_V526_SMOKE to the folder of a finished development launch")
        return
    d = Path(d)
    m = json.loads((d / "manifest.json").read_text())
    rec = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}
    own = {k: V.sha256(V.ROOT / k) for k in (*V.OWN, *V.FILTER, V.LAUNCHER)}
    ok(f"a development launch of the launcher: {len(rec)} jobs, each in a process of its own, with the code as it is now", m["development"] is True and all(r["manifest"] == m["key"] for r in rec.values()) and all(m["code"][k] == v for k, v in own.items()), str([k for k, v in own.items() if m["code"].get(k) != v]))
    ok("the streams' records hold no response of the plant's: artificial ones alone, after the freeze", all(r["freeze"] == V.sha256(d / "freeze.json") and r["unit"][2] >= 900 for n, r in rec.items() if n.startswith("stream_")) and len(rec["freeze"]["networks"]) == 100)
    t = V.gathered(d, m)
    a = t[S.PAPER].trajectories["A", "free"][0]
    s = S.make(S.Unit(S.PAPER, None, 900), False)
    sh = LW.F.Shared([dict(x=x, y=y) for x, y in s.seen.xy], N9.Emulators())
    sh.arrive(59)
    ok("its free with A on PAPER is v5.22's filter, made again here", all(PF.Whole(sh, "A", None, PF.key("PAPER", None, 900, p), 60, 1).mean == a[f"p{p}"] for p in range(m["seeds"]["particles"])))
    text = (d / V.TEXT).read_text()
    ok("the tables are whole", all(len(set(v)) == 1 for v in tables_of(text)) and "nan" not in text and "DEVELOPMENT RUN" in text)
    ok("the log and the jobs' words hold no result", all(v.split()[0] in ("START", "PART", "DONE", "MISSING", "ALLDONE") for v in (d / "s26_v526_run.log").read_text().splitlines())
       and all(re.fullmatch(rf"{re.escape(V.VERSION)}: \S+, [\d.]+ s", (d / f"{n}.txt").read_text().strip().splitlines()[-1]) for n in rec))


TESTS = (t_guards, t_rows, t_streams, t_training, t_ratio, t_draws, t_blind, t_alone, t_free, t_grid, t_cross, t_scores, t_limits, t_readings, t_missed, t_report, t_records, t_earlier, t_spec, t_runner, t_job, t_code, t_launcher, t_smoke)


def main(argv=None) -> int:
    import torch
    torch.set_num_threads(1)
    t0, asked = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    if {*asked} - {f.__name__ for f in TESTS}:
        raise SystemExit(f"the checks are {', '.join(f.__name__ for f in TESTS)}")
    for fn in TESTS:
        if not asked or fn.__name__ in asked:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not asked else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s; {len(BUILT)} streams built, development ones alone)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
