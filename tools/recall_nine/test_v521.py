"""Checks of v5.21 and of v5.12's companion (networks.py, streams.py, scores.py, report.py, runner.py, run_v521.py, run_companion.py and the two launchers;
specifications docs/notes/v521_spec.md and docs/notes/v521_companion_spec.md).  Run from the repository root:

    python -m tools.recall_nine.test_v521 [t_recipe ...]

Development seeds only: training seeds 9400 .., stream seeds 9500 .., split ids 900 .., and panels that v5.12's generator writes for its development seeds 1190-1192.
Every network here has learned A's own curve + noise and meets artificial responses only, also where a stream calls itself real; no check computes an error of a new
network on the plant's responses.  Loops and helpers come from v5.20's checks (tools/recall_refit/test_v520.py), which know nothing of this package.
BRPC_V521_SMOKE = the folder of a development launch of s21_v521_run.sh and BRPC_V521C_SMOKE = one of s21_companion_run.sh add t_smoke.
faults_v521.py injects faults into the code and expects these checks to fail."""
from __future__ import annotations

import ast
import copy
import csv as csvlib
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
from collections import Counter
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real as D5
from calib.recall import dim_screen as DS
from calib.recall import panels_v512 as PV
from calib.recall import summarize_v512 as S12
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_emulator.test_v519 import near, ok, patched, quiet, recipe, whole
from tools.recall_explore import core as C
from tools.recall_refit import filters as F
from tools.recall_refit import networks as N20
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as S
from tools.recall_refit import test_v520 as T20
from tools.recall_refit.test_v520 import _changed, _flip, _record, _without, close, cut, equal, laws_by_loops, made_run, mean, refused, same, score_by_loops, stops

from . import networks as N
from . import report as P
from . import run_companion as CO
from . import run_v521 as V
from . import runner as R
from . import scores as X
from . import streams as ST
from .networks import NINE, SIX

GROUP, SEED, SPLIT, PANELS = range(9400, 9405), 9500, 900, (1190, 1191, 1192)
LAWS, STREAMS = ("flat", "veto"), ("R4", "R20", "P4", "P20")
E = D5.emulator
_TD = tempfile.TemporaryDirectory(prefix="test_v521_")


# ------------------------------------------------------------------------------------------------ networks
artificial = T20.artificial                                # the 1,600 simulator rows, A's curve + noise as responses


@lru_cache(None)
def trained() -> dict:
    """{(kind, seed): (network, record)} of one group of training seeds, the whole recipe."""
    r, u = artificial()
    return {(k, s): N.fit(k, s, r, u) for s in GROUP for k in (NINE, SIX)}


@lru_cache(None)
def short() -> dict:
    """{(kind, first seed): five networks}, trained for a moment on 320 rows: for checks of what is done with them."""
    r, u = artificial()
    with patched((N20, "EPOCHS", 12)):
        return {(k, f): [N.fit(k, s, r.take(np.arange(320)), u[:320])[0] for s in range(f, f + 5)] for k in (NINE, SIX) for f in (9400, 9405)}


every = lambda: [n for five in short().values() for n in five]
other_writer = lambda: patched((np, "savez", np.savez_compressed))          # other bytes for the same numbers, as np.savez of another Python or numpy


def stored(nets, folder: str = "networks") -> list:
    """The same networks read from files by the package's own function, as the runners read them."""
    d, out = Path(_TD.name) / folder, []
    d.mkdir(exist_ok=True)
    for n in nets:
        f = d / f"{N.name_of(n.kind, n.seed)}.npz"
        f.write_bytes(n.content())
        out.append(N.load(f, hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def points(seed: int = 1) -> tuple:
    """(raw inputs, minutes, both as A takes them)"""
    g = np.random.default_rng([521, 9, seed])
    X_ = np.column_stack([g.uniform(10, 15, 7), g.uniform(50, 100, 7), g.integers(1, 4, 7), g.integers(1, 4, 7), g.uniform(50, 100, 7)])
    m = np.r_[1.0, g.uniform(1, 30, 30), 12.0, 15.0, 30.0]
    return X_, m, E().x_s(X_), E().theta_s(m)


def t_recipe():
    """E = v5.20's nine-feature ensemble; F = the recorded training code (calib/run_plantSim_v3_std.py) on six inputs, with E's batches."""
    mod, _ = recipe()
    import torch
    r, u = artificial()
    got, old = trained(), {s: N20.fit(N20.NINE, s, r, u) for s in GROUP}
    ok("E, five training seeds, 1,600 rows: network for network the bytes and the training record of v5.20's nine-feature ensemble", all(
        got[NINE, s][0].content() == old[s][0].content() and {k: v for k, v in got[NINE, s][1].items() if k != "orders"} == old[s][1] for s in GROUP))
    _, _, x, t = points()
    a, b = N.Emulators([got[NINE, s][0] for s in GROUP]).at(x, t), N20.Emulators(nine=[old[s][0] for s in GROUP]).at(x, t)
    ok("... and the ensemble predicts what v5.20's arm E predicts, and A what A predicts, bit for bit", same(a["E 9400"], b["E"]) and same(a["A"], b["A"]) and not near(a["E 9400"], a["A"], .01))

    def theirs(Z, seed, nine):
        torch.set_num_threads(1)
        torch.manual_seed(seed)

        def model(k, real=mod.MLP, **q):
            m = real(k, **q)                                   # its initial weights
            if nine:                                           # the generator as E's training has it when its first epoch begins
                torch.manual_seed(seed)
                real(9, **q)
            return m
        with patched((mod, "MLP", model)):
            n = mod.NNModelTorchStd(input_dim=Z.shape[1], device="cpu")
            n.fit(Z, u, epochs=200, seed=seed, verbose_every=0)
        return [p.detach().numpy() for p in n.model.parameters()]
    f9 = L.features(r.X, r.theta)
    Z = (f9 - f9.mean(0)) / f9.std(0)
    is_ = lambda net, p: len(p) == 8 and all(np.array_equal(a, b) for a, b in zip([v for wb in net.weights for v in wb], p))
    for s in (9400, 9403):
        ok(f"training seed {s}: E's network is NNModelTorchStd.fit on the nine standardised features; F's is it on the first six of them, with the six-input initial weights of the seed and, "
           "from the first epoch on, the random numbers of E's training", is_(got[NINE, s][0], theirs(Z, s, False)) and is_(got[SIX, s][0], theirs(Z[:, :6], s, True))
           and got[SIX, s][0].weights[0][0].shape == (128, 6) and got[NINE, s][0].weights[0][0].shape == (128, 9))
        ok("... which the same number alone does not give", not is_(got[SIX, s][0], theirs(Z[:, :6], s, False)))
    again = N.fit(SIX, 9402, r, u)
    ok("the same training twice: the same bytes and record", again[0].content() == got[SIX, 9402][0].content() and again[1] == got[SIX, 9402][1])


def t_match():
    """F against E, training seed by training seed; the draws are recorded where scikit-learn and PyTorch make them."""
    import sklearn.model_selection as ms
    import torch
    r, u = artificial()
    r, u = r.take(np.arange(480)), u[:480]

    def seen(f):
        orders, splits, given = [], [], []
        perm, split, train = torch.randperm, ms.train_test_split, L.train_network
        keep = lambda to, v, form: (to.append(form(v)), v)[1]
        with patched((torch, "randperm", lambda *a, **k: keep(orders, perm(*a, **k), lambda v: v.numpy().copy())),
                     (ms, "train_test_split", lambda *a, **k: keep(splits, split(*a, **k), lambda v: [q.copy() for q in v])),
                     (L, "train_network", lambda Z, w, seed, epochs: (given.append((Z.copy(), w.copy(), seed, epochs)), train(Z, w, seed, epochs))[1])):
            _, rec = f()
        return SimpleNamespace(rec=rec, orders=orders, split=splits, given=given)
    for s in (9400, 9404, 9407):
        e, f = seen(lambda: N.fit(NINE, s, r, u)), seen(lambda: N.fit(SIX, s, r, u))
        n = min(len(e.orders), len(f.orders))
        ok(f"training seed {s}: the same 48 validation rows of 480; the same order of the 432 others in each of the {n} epochs both have ({len(e.orders)} and {len(f.orders)}), every epoch another",
           n >= 31 and len(e.split) == len(f.split) == 1 and all(same(a, b) for a, b in zip(e.split[0], f.split[0])) and len(e.split[0][1]) == 48
           and all(same(a, b) for a, b in zip(e.orders[:n], f.orders[:n])) and len({v.tobytes() for v in e.orders}) == len(e.orders))
        ok("... the same responses, seed and budget of 200 epochs; F's inputs are the first six standardised columns of E's; the records match", len(e.given) == len(f.given) == 1
           and same(e.given[0][1], f.given[0][1]) and e.given[0][2:] == f.given[0][2:] == (s, 200) and same(f.given[0][0], e.given[0][0][:, :6]) and e.given[0][0].shape[1] == 9
           and N.unmatched(e.rec, f.rec) == [] and [len(v.rec["orders"]) for v in (e, f)] == [len(e.orders), len(f.orders)] == [e.rec["epochs"], f.rec["epochs"]])
        plain = seen(lambda: L.train_network(e.given[0][0][:, :6], u, s, 3))
        ok("... without the exchange of the generator the first epoch would already be another", not same(plain.orders[0], e.orders[0]) and same(plain.split[0][1], e.split[0][1]))
    e, f = e.rec, f.rec
    other = [dict(f, seed=1), dict(f, split=1), dict(f, validation_rows=47), dict(f, orders=[*f["orders"][:5], "x", *f["orders"][6:]]), dict(f, orders=f["orders"][1:]), dict(f, orders=[])]
    ok("a training of F with another seed, other validation rows or another order in any epoch is told", [N.unmatched(e, v) for v in other]
       == [["seed"], ["split"], ["validation_rows"], *[["order of the batches"]] * 3])
    real = L.epoch_order

    def broken():
        with N.batches(SIX, 9400):
            raise SystemExit("x")
    ok("the exchange is undone, also after a failure", L.epoch_order is real and refused(broken, "x") and L.epoch_order is real)


def t_emulators():
    X_, minutes, x, t = points(2)
    nets, probs = short(), T20.amplitudes(S.make("R20", SEED, SPLIT, False))
    emu = N.Emulators(every(), probs)
    out = emu.at(x, t)
    ok("one interface: A, B's versions, one entry per ensemble of E and F, named by its first training seed; [thetas, inputs]", list(out) == emu.names == [
        "A", *(f"B {v}" for v in ("V15", "V20", "V25", "V30", "Vall")), "E 9400", "E 9405", "F 9400", "F 9405"] and all(v.shape == (34, 7) and v.dtype == np.float64 for v in out.values())
        and emu.refitted and not N.Emulators().refitted and N.Emulators().names == ["A"])
    v20 = N20.Emulators(nine=nets[NINE, 9405], corrections=probs).at(x, t)
    ok("... A, B and an ensemble of E: v5.20's numbers, bit for bit", all(same(out[k], v20[k]) for k in v20 if k != "E") and len(v20) == 7 and same(out["E 9405"], v20["E"]))
    nf = lambda q, m: [*q, m, 100 / m, 10 * q[0] / (q[2] * m), 10 * q[0] / (q[3] * m)]
    f9 = L.features(artificial()[0].X[:320], artificial()[0].theta[:320])
    mu, sd = f9.mean(0), f9.std(0)
    for kind, letter, k in ((NINE, "E", 9), (SIX, "F", 6)):
        for first in (9400, 9405):
            five = nets[kind, first]
            want = np.array([[mean([L.forward(n.weights, [((np.array(nf(q, m)) - mu) / sd)[:k]])[0] for n in five]) for q in X_] for m in minutes])
            avg = tuple((np.mean([n.weights[i][0] for n in five], axis=0), np.mean([n.weights[i][1] for n in five], axis=0)) for i in range(4))
            other = np.array([[L.forward(avg, [((np.array(nf(q, m)) - mu) / sd)[:k]])[0] for q in X_] for m in minutes])
            ok(f"{letter} {first} = the mean prediction of its five networks, in double precision, on the first {k} of (W, R, M1, M2, Q, theta, 100 / theta, 10 W / (M1 theta), 10 W / (M2 theta)) of the "
               "raw inputs; not a network with mean weights", near(out[f"{letter} {first}"], want, 2e-5) and not near(out[f"{letter} {first}"], other, 1e-3)
               and all(same(n.mean, mu[:k]) and same(n.sd, sd[:k]) for n in five))
    ok("... every ensemble its own", all(not near(out[a], out[b], 1e-3) for i, a in enumerate(emu.names) for b in emu.names[:i]))
    files, d = stored(every()), Path(_TD.name) / "networks"
    fromf = N.Emulators(files, probs)
    want = {f"{'E' if n.kind == NINE else 'F'}_{n.seed}": R.sha256(d / f"{'E' if n.kind == NINE else 'F'}_{n.seed}.npz") for n in every()}
    ok("the digests: one per network, under the name of its file, and it is that of the file's bytes; the networks read from files give the numbers of those in memory, bit for bit", fromf.digests == want
       and len(want) == 20 and all(same(v, out[k]) for k, v in fromf.at(x, t).items()))
    with other_writer():
        again = N.Emulators([N.load(d / f"{k}.npz", v) for k, v in want.items()], probs)
        ok("... also where another writer gives every one of these networks other bytes: neither the digests nor a number moves", all(hashlib.sha256(n.content()).hexdigest() != want[k]
           for k, n in again.networks.items()) and again.digests == want == fromf.digests and all(same(v, out[k]) for k, v in again.at(x, t).items()))
    words = "built in memory, not read from a file, so no freeze record can name them: "
    ok("a network that was built in memory has no digest, nor has one that was made of a loaded one; one of them is enough: the digests are refused in words that name it", refused(lambda: emu.digests, f"{words}E_9400, E_9401, ")
       and refused(lambda: N.Emulators([*files[:4], files[4]._replace(seed=files[4].seed)]).digests, f"{words}E_9404") and refused(lambda: N.Emulators([*files[:4], every()[4]]).digests, f"{words}E_9404")
       and N.Emulators().digests == {})

    def write(v):
        try:
            v[...] = 0
        except ValueError:
            return False
        return True
    ok("... and a loaded one cannot be changed: its arrays are closed for writing", not any(write(v) for n in files for v in (*(v for layer in n.weights for v in layer), n.mean, n.sd)))
    ok("a file with other bytes than the digest asked for is not read", refused(lambda: N.load(d / "E_9400.npz", want["E_9401"]), "is not the file with sha256") and refused(
        lambda: N.load(d / "E_1.npz", want["E_9400"]), "is missing"))
    five = nets[NINE, 9400]
    clash = [*five[:4], five[4]._replace(seed=9400)]
    ok("two networks under one training seed: refused, whether equal or not, because one digest would stand for both (v5.20's map would hold one of them)", refused(
        lambda: N.Emulators([*five, five[2]]), "a network twice") and refused(lambda: N.Emulators(clash), "a network twice, so its digest would stand for two: E_9400")
        and len(N20.Emulators(nine=clash).digests) == 4 and refused(lambda: N.Emulators([*every(), nets[SIX, 9405][0]]), "a network twice, so its digest would stand for two: F_9405"))
    ok("networks that are not five consecutive training seeds of a kind are no ensemble", all(refused(lambda: N.Emulators(v), "no ensemble of 5 consecutive") for v in (
        five[:4], five[1:], [*five, nets[NINE, 9405][0]], [*five[:4], nets[NINE, 9405][0]], [*five[::-1]])) and refused(lambda: N.Emulators([*five[:4], nets[SIX, 9400][4]]), "no ensemble"))
    ok("... nor are networks on other features", all(refused(lambda: N.Emulators(v), "not all on the same features") for v in (
        [*five[:4], five[4]._replace(sd=five[4].sd * 2)], [*five, *nets[SIX, 9400][:4], nets[SIX, 9400][4]._replace(mean=nets[SIX, 9400][4].mean + 1)],
        [*five[:4], five[4]._replace(mean=five[4].mean[:6], sd=five[4].sd[:6])])))
    ok("groups of training seeds: fives in a row, none twice", N.groups([5, 6, 7, 8, 9, 0, 1, 2, 3, 4]) == {5: (5, 6, 7, 8, 9), 0: (0, 1, 2, 3, 4)} and refused(lambda: N.groups([0, 1, 2, 3, 4, 4]), "twice: 4")
       and all(refused(lambda: N.groups(v), "no ensemble") for v in ([0, 1, 2, 3], [0, 1, 2, 3, 5], [0, 1, 2, 4, 3])))
    fz = dict(name="freeze", networks={k: dict(kind=NINE if k[0] == "E" else SIX, sha256=v) for k, v in want.items()})
    ok("a freeze record restricted to a kind", set(N.only(fz, (NINE,))["networks"]) == {k for k in want if k[0] == "E"} and len(fz["networks"]) == 20 and N.only(None, (NINE,)) == {})


# ------------------------------------------------------------------------------------------------ the filter
def t_filter():
    """The filter is v5.20's own function; here: what it gives with this package's emulators."""
    nets, e = short(), E()
    for part, segments, batches in (("R20", 6, None), ("R4", 7, None), ("P4", 1, 20), ("P20", 1, 6), (S.MODE0, 1, 8)):
        st = S.make(part, SEED, None if part == S.MODE0 else SPLIT, False)
        st = cut(st, segments) if batches is None else _first(st, batches)
        probs = T20.amplitudes(st)
        emu, old = N.Emulators([*nets[NINE, 9400], *nets[SIX, 9405]], probs), N20.Emulators(nine=nets[NINE, 9400], corrections=probs)
        a, b = F.record(st, emu)[0], F.record(st, old)[0]
        i = [emu.names.index("E 9400" if k == "E" else k) for k in old.names]
        ok(f"{part}, {len(st.batches)} batches: arm A, B's versions and an ensemble of E give v5.20's laws, evidence, noise variances and retrieval, bit for bit", all(
            same(a[k][i], b[k]) for k in ("stat", "ev", "s2")) and all(same(a[k], b[k]) for k in ("fired", "win", "k", "d2", "t", "n", "seg", "visit", "level", "theta"))
            and (part[0] != "R" or a["fired"].any()) and not same(a["stat"][emu.names.index("F 9405")], a["stat"][emu.names.index("E 9400")]))
        if part == "R20":
            raw = lambda x: np.asarray(x) * e.xs.scale_ + e.xs.mean_

            def curve(five, k):
                def f(x, m):
                    z = np.array([L.features(raw(x), np.full(len(x), v)) for v in m])
                    return np.mean([L.forward(n.weights, ((z[..., :k] - n.mean) / n.sd).reshape(-1, k)).reshape(len(m), len(x)) for n in five], axis=0)
                return f
            want = T20.by_hand(st, {"E": curve(nets[NINE, 9400], 9), "F": curve(nets[SIX, 9405], 6)})
            j, fired = [emu.names.index(k) for k in ("E 9400", "F 9405")], want["fired"]
            off = np.abs(a["stat"][j] - want["stat"]).max((0, 1, 2))
            ok("... an ensemble of E and one of F = the filter written once more with plain matrices from their own curves and A's distances", same(a["fired"], fired) and fired.sum() > 5
               and near(a["s2"][j], want["s2"], 1e-7) and (off < [2e-5, 2e-5, 5e-5, 5e-5, 2e-5]).all() and near(a["ev"][j][:, fired], want["ev"][:, fired], 1e-4), str(off))
            alone = F.record(st, N.Emulators())[0]
            ok("... A in a job with the others = A alone", all(same(a[k][0], alone[k][0]) for k in ("stat", "ev", "s2")))
            swap = [*nets[SIX, 9405][:4], nets[SIX, 9400][4]._replace(seed=9409)]
            c = F.record(st, N.Emulators([*nets[NINE, 9400], *swap], probs))[0]
            ok("... another network in an ensemble moves that ensemble alone", [k for q, k in enumerate(emu.names) if not same(a["stat"][q], c["stat"][q])] == ["F 9405"]
               and all(same(a[k], c[k]) for k in ("fired", "win", "k", "d2")))


def _first(st, n: int) -> SimpleNamespace:
    """The first n batches of the first segment."""
    out = copy.copy(st)
    out.batches, out.segments, out.theta, out.level, out.visits = st.batches[:n], [(0, n)], st.theta[:n], st.level[:n], st.visits[:1]
    return out


def t_real():
    """New networks never meet the plant's responses outside the studies: shown with artificial responses that only call themselves real."""
    st = _first(S.make("R20", SEED, SPLIT, False), 3)
    st.real, nets, words = True, stored(every()), "only in the study, after the freeze"
    emu = N.Emulators(nets)
    good = dict(development=False, name="freeze", networks={k: dict(kind=NINE if k[0] == "E" else SIX, sha256=v) for k, v in emu.digests.items()})
    nine = N.Emulators([n for n in nets if n.kind == NINE])
    ok("ensembles on a stream marked real: refused without a freeze record, with a development run's, with a manifest, and when one network is missing, one more or another", all(
        refused(lambda: F.record(st, emu, z), words) for z in (None, {}, dict(good, development=True), dict(good, name="manifest"), dict(good, networks={k: v for k, v in good["networks"].items() if k != "F_9407"}),
                                                               dict(good, networks={**good["networks"], "E_9410": dict(kind=NINE, sha256="0")}),
                                                               dict(good, networks={**good["networks"], "E_9403": dict(kind=NINE, sha256="0" * 64)}))))
    a = F.record(st, emu, good)[0]
    ok("... accepted with the record of these networks; for E's ensembles alone with the record restricted to E's, not with the whole one and not with F's", a["stat"].shape[0] == 5
       and same(F.record(st, nine, N.only(good, (NINE,)))[0]["stat"], a["stat"][:3]) and refused(lambda: F.record(st, nine, good), words)
       and refused(lambda: F.record(st, nine, N.only(good, (SIX,))), words) and F.record(st, N.Emulators())[0]["stat"].shape[0] == 1)
    with other_writer():
        ok("... accepted too where the writer of network files gives other bytes, with the same arrays; the guard asked beforehand (runner.admitted) says the same each time", same(F.record(st, emu, good)[0]["stat"], a["stat"])
           and stops(lambda: R.admitted(emu, good)) == "" == stops(lambda: R.admitted(nine, N.only(good, (NINE,)))) and all(refused(lambda: R.admitted(*v), "the filter jobs would refuse these networks") for v in (
               (nine, good), (nine, N.only(good, (SIX,))), (emu, dict(good, development=True)), (emu, None), (emu, dict(good, networks={**good["networks"], "E_9403": dict(kind=NINE, sha256="0" * 64)})))))
    memory, forged = N.Emulators(every()), lambda f: dict(good, networks={k: dict(v, sha256=f(k)) for k, v in good["networks"].items()})
    mixed = N.Emulators([*nets[:-1], every()[-1]])
    ok("networks built in memory: refused on a stream marked real whatever the record says, their own contents' digests, none at all, or only one of them not from a file", all(
        refused(lambda: F.record(st, e, z), "built in memory, not read from a file") and refused(lambda: R.admitted(e, z), "built in memory, not read from a file")
        for e, z in ((memory, good), (memory, forged(lambda k: None)), (mixed, good), (mixed, forged(lambda k: None if k == "F_9409" else good["networks"][k]["sha256"])))) and refused(
            lambda: F.record(st, memory), words) and good["networks"]["F_9409"]["sha256"] == hashlib.sha256(every()[-1].content()).hexdigest())


# ------------------------------------------------------------------------------------------------ the companion's streams
@lru_cache(None)
def dev_panels() -> Path:
    """A panel file of v5.12's generator with its development seeds."""
    p = Path(_TD.name).resolve() / "dev" / "panels.csv"
    PV.generate(p, PANELS)
    return p


def raw_panel(csv, panel: str) -> list:
    """The rows of a panel by the csv module, in the order of level and t: ({column: text}) .."""
    with open(csv, newline="") as f:
        rows = [q for q in csvlib.DictReader(f) if q["panel_id"] == panel]
    return sorted(rows, key=lambda q: (float(q["CustomerLbd_min"]), int(q["t"])))


def t_panels():
    csv, e = dev_panels(), E()
    of = dict(V15=(20, 25, 30), V20=(15, 25, 30), V25=(15, 20, 30), V30=(15, 20, 25), Vall=(15, 20, 25, 30))
    for part, seed, split in (("R4", 1191, 903), ("R20", 1190, 917), ("P4", 1192, 920), ("P20", 1191, 903), ("P20", 1192, 928)):
        st, raw, geo = ST.make(part, seed, split, csv), raw_panel(csv, f"DEV{seed}"), S12.geometry(seed, split)
        d, (name, batch, _) = S12.design(part, seed), S12.ARMS[part]
        rows = [i for b in st.batches for i in b["rows"]]
        ok(f"{part}, panel {seed}, split {split}: the rows of every batch are those of v5.12's own geometry (summarize_v512, from its specification), {len(st.batches)} batches of {batch}",
           rows == S12.stream_rows(part, seed, split) and {len(b["rows"]) for b in st.batches} == {batch} and len(st.batches) == d.T and len(set(rows)) == len(rows))
        x = [[float(raw[i][k]) for k in ("W", "R", "M1", "M2", "Q")] for i in rows]
        ok("... inputs, responses and theta are those of these rows in the file", near(np.concatenate([b["x"] for b in st.batches]), e.x_s(np.array(x)), 1e-12) and near(
            np.concatenate([b["y"] for b in st.batches]), e.y_s(np.array([float(raw[i]["NetRevenue"]) for i in rows])), 1e-12) and near(np.repeat(st.theta, batch), [
                float(raw[i]["CustomerLbd_min"]) for i in rows], 1e-9) and np.repeat(st.level, batch).tolist() == [int(float(raw[i]["CustomerLbd_min"])) for i in rows] and st.real is False)
        q = S.queries(st)
        visits = [(int(g), int(n), {1: "first", 2: "rev"}[int(v)]) for g, n, v in zip(q["seg"], q["n"], q["visit"]) if g > 0 and n <= 6]
        ok("... segments, first visits and revisits are v5.12's; the stream's first segment is neither", visits == [tuple(v) for v in d.queries] and st.visits[0] == S.START
           and [S.LEVELS[v] for v in d.labels] == [int(st.level[tau]) for tau, _ in st.segments])
        probs, rec = ST.corrections(st)
        good = []
        for v, levels in of.items():
            own = D5.make_real_stream(name, seed, batch, row_split="v512", split_id=split, response="real", corr=v, corr_form="v57", panels=str(csv))
            cal = sorted(i for w in levels for i in geo[w][0])
            good.append(len(own.batches) == len(st.batches) and all(same(a["x"], b["x"]) and same(a["y"], b["y"]) and list(a["rows"]) == list(b["rows"]) and same(a["th"], b["th"]) for a, b in zip(
                own.batches, D5.make_real_stream(name, seed, batch, row_split="v512", split_id=split, response="real", panels=str(csv)).batches)) and all(
                    same(a["x"], b["x"]) and same(a["y"], b["y"]) for a, b in zip(own.batches, st.batches)) and own.fam.corr_a == probs[v].corr_a == rec[v]["a"]
                        and own.fam.corr_form == probs[v].corr_form == "v57" and sorted(own.info["emu_corr"]["rows"]) == cal and len(cal) == rec[v]["N"] == 20 * len(levels) and not set(cal) & set(rows))
            theta = np.linspace(1, 30, 40)
            good.append(same(N.Emulators(corrections=probs).at(st.batches[0]["x"], e.theta_s(theta))[f"B {v}"], DS.lik_sim(own.fam, st.batches[0]["x"], e.theta_s(theta)[:, None])))
        ok("... the stream of v5.12's own run of every version, batch for batch and bit for bit; B's five amplitudes and its simulator are that run's; its calibration rows are those of "
           "the split's block at the version's levels, none of them in the stream", all(good), str(good))
    st = ST.make("P20", 1191, 903, csv)
    per = Counter(st.level.tolist())
    ok("P20 of the companion: 9 batches of 20 per level on the 180 screened rows, levels in order, B defined (in v5.21: 10 batches on all 200 rows, B not defined)", per == {v: 9 for v in S.LEVELS}
       and st.level.tolist() == sorted(st.level.tolist()) and set(ST.corrections(st)[0]) == set(of) and Counter(S.make("P20", SEED, SPLIT, False).level.tolist()) == {v: 10 for v in S.LEVELS})
    ok("another split of the same panel has other rows, the same split of another panel other ones too", len({tuple(i for b in ST.make("R20", s, k, csv).batches for i in b["rows"])
                                                                                                              for s, k in ((1191, 903), (1191, 904), (1191, 913), (1190, 903))}) == 4)
    with patched((D5, "emu_corr_v512", lambda *a: (0.5, dict(a=0.5, b=0, tau=0, N=1, levels=[], rows=[st.batches[0]["rows"][0]])))):
        ok("a calibration row in the stream stops the job", refused(lambda: ST.corrections(st), "are missing or in the stream"))
    ok("a development file gives none of the study's splits, no panel it does not hold, and none of the study's seeds", refused(lambda: ST.make("R4", 1190, 500, csv), "may not use the study")
       and refused(lambda: ST.make("R4", 1190, 529, csv), "may not use the study") and refused(lambda: ST.make("R4", 1290, 900, csv), "not a panel of")
       and refused(lambda: ST.make("R4", 1090, 500, csv), "not a panel of"))
    other = Path(_TD.name).resolve() / "foreign" / "panels.csv"
    if not other.is_file():
        other.parent.mkdir(parents=True)
        shutil.copy(csv, other)
        PV.write_manifest(other, PV.build_manifest(other, "development", PANELS))
    ok("a development file that v5.12's generator did not write is refused: its responses could be a plant's", refused(lambda: ST.panels(other), "generator did not write")
       and ST.panels(csv).kind == "development")


# ------------------------------------------------------------------------------------------------ readings, by loops
def made(firsts, g, change=None, companion: bool = False) -> dict:
    """v5.20's made-up averages that meet every condition (test_v520.made_table: three stream seeds, ten splits, noise that averages to zero), its networks as
    ensembles of E.  change {(who, part, law, score): value}, who = A, B, E (all of its ensembles) or one of them, E <seed>.  The companion: B on P20 too, no mode 0."""
    T_ = T20.made_table(list(firsts), g, {(("C" + k[0][1:]) if k[0][0] == "E" else k[0], *k[1:]): v for k, v in (change or {}).items()})
    out = {(("E" + k[0][1:]) if k[0][0] == "C" else k[0], *k[1:]): v for k, v in T_.items() if k[0] not in ("D", "E")}
    if companion:
        out = {k: v for k, v in out.items() if k[1] != S.MODE0}
        out.update({("B", "P20", *k[2:]): v + .01 for k, v in out.items() if k[:2] == ("B", "P4")})
    return out


def with_f(T_, g, worse: float = .1) -> dict:
    """The same with F's ensembles: E's averages, the RMSE higher by `worse` and a little noise."""
    return {**T_, **{("F" + k[0][1:], *k[1:]): v + worse * k[3].startswith("rmse") + g.normal(0, .01) for k, v in T_.items() if k[0][0] == "E"}}


def loops(T_, who, mode0: bool = True) -> list:
    """The conditions by v5.20's loops over the specification's words (test_v520.by_loops), which v5.21 has with E for C: (reading, setting, value, op, limit, met)."""
    back = {(("C" + k[0][1:]) if k[0][0] == "E" else k[0], *k[1:]): v for k, v in T_.items() if k[0][0] != "F"}
    if not mode0:
        back.update({(a, S.MODE0, "flat", "rmse"): np.ones((1, 1)) for a in ("A", *(f"C {e[2:]}" for e in who))})
    return [w for w in T20.by_loops(back, [e[2:] for e in who]) if mode0 or w[1] != "mode 0"]


firsts20 = [5 * i for i in range(20)]
names = lambda firsts, letter="E": [f"{letter} {v}" for v in firsts]


def t_conditions():
    g = np.random.default_rng([521, 9, 5])
    for companion, count in ((False, {"1": 26, "2": 64, "3": 4, "4": 2}), (True, {"1": 25, "2": 64, "3": 4, "4": 2})):
        what, mode0, E20 = "the companion" if companion else "v5.21", not companion, names(firsts20)
        T_ = made(firsts20, g, companion=companion)
        r, want = X.readings(T_, E20, mode0), loops(T_, E20, mode0)
        ok(f"{what}, a made-up table that meets everything: PASS; {len(want)} conditions with the values and limits of loops over the specification's words", r["passed"] and T20.agree(r, want)
           and {k: sum(w[0] == k for w in want) for k in "1234"} == count and r["failed"] == [])
        bad = []
        for i, w in enumerate(want):
            asked = firsts20 if w[1] == "all eight" else firsts20[:3]
            for eps in (1e-6, -1e-6, 1e-10):                                   # beyond, inside, within the tolerance
                change = {(("E" + k[0][1:]) if k[0][0] == "C" else k[0], *k[1:]): v for k, v in T20.knob(i + (companion and w[0] == "2"), w, eps, asked).items()}
                T_ = made(asked, g, change, companion)
                r, ref = X.readings(T_, names(asked), mode0), loops(T_, names(asked), mode0)
                missed = [j for j, c in enumerate(r["conditions"]) if not c["met"]]
                good = missed == [i] and not r["passed"] and r["failed"] == [w[0]] if eps == 1e-6 else missed == [] and r["passed"]
                bad += [(i, w[1], eps, missed)] * (not good or not T20.agree(r, ref)) if T20.where_exact(w, eps) else []
        ok("... every condition alone just beyond its limit: it alone is missed, its reading fails, the verdict is FAIL; just inside or within 1e-9: PASS", not bad, str(bad[:3]))
        for a, e, limit in ((1.0, .9, 0.0), (1.2, .9, 0.0), (1.2, 1.05, 0.0), (.4, .5, .4)):
            T_ = made(firsts20[:2], g, {("A", "R4", "veto", "rev"): a, ("E", "R4", "veto", "rev"): e}, companion)
            c = next(c for c in X.readings(T_, E20[:2], mode0)["conditions"] if c["reading"] == "4")
            ok(f"... the revisit gain where A's is {1 - a:+.1f} and E's {1 - e:+.2f}: asked is {limit:.1f}", near(c["limit"], limit, 1e-9) and c["met"] is (e < 1))
        bad, seen = 0, set()
        for k in range(12):                                                    # everything moves, near the limits
            few = firsts20[:20 if k < 1 else (5, 2)[k % 2]]
            change = {(w, p, law, q): v + g.normal(0, s) for w, m in (("A", 0), ("E", 1)) for p in (*STREAMS, S.MODE0) for law in LAWS for q, v, s in (
                ("rmse", (1, .93)[m], .02), ("rmse 5", (.5, .54)[m], .02), ("rmse 10", (.5, .54)[m], .02), ("coverage", (.93, .915)[m], .01), ("score", (2.5, 2.49)[m], .02), ("first", 1.0, .02),
                ("rev", (1.0, .9)[m] - .3 * (law == "veto"), .05), *((f"coverage {v}", (.93, .89)[m], .02) for v in (5, 10, 15, 20, 25)))}
            T_, E_ = made(few, g, change, companion), names(few)
            for e in E_:                                                       # ensembles that differ
                for p in STREAMS:
                    T_[e, p, "flat", "rmse"] += g.normal(0, .15)
            r = X.readings(T_, E_, mode0)
            bad += not T20.agree(r, loops(T_, E_, mode0))
            seen |= {(i, c["met"]) for i, c in enumerate(r["conditions"])}
            sp, b = X.spread(T_, E_, mode0), X.better(T_, E_)
            bad += any(not T20.agree(sp["alone"][e], loops(T_, [e], mode0)) or not T20.agree(sp["left_out"][e], loops(T_, [q for q in E_ if q != e], mode0)) for e in E_)
            rows = [[w[2] for w in loops(T_, [e], mode0)] for e in E_]
            for i, x in enumerate(sp["each"]):
                v = [q[i] for q in rows]
                m = mean(v)
                bad += not (close(x["mean"], m) and close(x["sd"], math.sqrt(sum((q - m) ** 2 for q in v) / (len(v) - 1)), 1e-8) and close(x["low"], min(v)) and close(x["high"], max(v))
                            and x["met"] == sum(loops(T_, [e], mode0)[i][5] for e in E_))
            one = lambda who, p, law: mean([mean(list(v)) for v in T_[who, p, law, "rmse"]])
            for e in E_:
                wins = [one(e, p, law) - one("A", p, law) for p in STREAMS for law in LAWS]
                bad += (b[e]["average"], b[e]["separately"]) != (mean(wins) < 0, sum(w < 0 for w in wins))
        ok("... 12 random tables of 20, 5 and 2 ensembles: conditions, readings and verdict of all, of each alone and with each left out; mean, sd, range and number that meet a condition; "
           "the ensembles better than A on average and in each of the eight, by loops", not bad and len(seen) > 120, f"{bad} {len(seen)}")
    g = np.random.default_rng([521, 9, 6])
    old = T20.made_table(firsts20, g)
    new = {(("E" + k[0][1:]) if k[0][0] == "C" else k[0], *k[1:]): v for k, v in old.items() if k[0] not in ("D", "E")}
    said = lambda c: dict(c, what=c["what"].replace("networks (", "ensembles (").replace(", C / A", ", E / A").replace("C - A", "E - A").replace("A - C", "A - E").replace("min, C", "min, E").replace("of C,", "of E,"))
    ok("written again with E for C, every condition is v5.20's: reading, setting, text, value, limit", X.conditions(new, names(firsts20), True) == [said(c) for c in SC.conditions(old, firsts20)])
    ok("16 of 20, of 19 too; the lower bound for the share of draws: 0.60 for 16 of 20, 0.86 for 20, 0 for none", [SC.needed(n) for n in (20, 19)] == [16, 16] and near(X.share(16, 20), _bound(16, 20), 1e-6)
       and round(X.share(16, 20), 2) == .6 and near(X.share(20, 20), .05 ** .05, 1e-9) and X.share(0, 20) == 0)
    ok("one ensemble has no verdict without itself", X.spread(made([5], g), ["E 5"], True)["left_out"] == {})


def _bound(k: int, n: int) -> float:
    """The share p for which k or more of n have probability 0.05, by bisection."""
    a, b = 0.0, 1.0
    for _ in range(60):
        p = (a + b) / 2
        a, b = (p, b) if sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1)) < .05 else (a, p)
    return a


def t_required():
    """The second limitation of consultation 44: the exact set of the conditions, by setting and text, not their number."""
    g = np.random.default_rng([521, 9, 7])
    for companion, n in ((False, 96), (True, 95)):
        mode0, E20 = not companion, names(firsts20)
        T_ = made(firsts20, g, companion=companion)
        rows, want = X.conditions(T_, E20, mode0), X.required(20, mode0)
        ok(f"{'the companion' if companion else 'v5.21'}: {n} required conditions, each once, with the readings, settings and directions of the loops over the specification's words", len(want) == n == len(set(want))
           and Counter((r, s, op) for r, s, _, op in want) == Counter((w[0], w[1], w[3]) for w in loops(T_, E20, mode0)))
        ok("... the conditions of the readings are these and no others, for 20 ensembles, for 19 and for one", all(X.defects(X.conditions(T_, v, mode0), len(v), mode0) == [] for v in (E20, E20[1:], E20[:1])))
        at = lambda s, w: next(i for i, c in enumerate(rows) if c["setting"] == s and c["what"] == w)
        i, j = at("R20 veto", "coverage at 10 min, A - E"), at("P20 flat", "RMSE, E / A")
        put = lambda i, **change: [dict(c, **change) if k == i else c for k, c in enumerate(rows)]
        name = "R20 veto, coverage at 10 min, A - E (reading 2, <=)"
        cases = {"one less": ([c for k, c in enumerate(rows) if k != i], [f"missing: {name}"]),
                 "one twice": ([*rows, rows[i]], [f"2 times: {name}"]),
                 "one twice in the place of another": ([rows[i] if k == j else c for k, c in enumerate(rows)], ["missing: P20 flat, RMSE, E / A (reading 1, <=)", f"2 times: {name}"]),
                 "another setting": (put(i, setting="R20 flat"), [f"missing: {name}", "2 times: R20 flat, coverage at 10 min, A - E (reading 2, <=)"]),
                 "another text": (put(i, what="coverage at 10 min, A - F"), [f"missing: {name}", "not in the specification: R20 veto, coverage at 10 min, A - F (reading 2, <=)"]),
                 "another direction": (put(i, op=">="), [f"missing: {name}", "not in the specification: R20 veto, coverage at 10 min, A - E (reading 2, >=)"]),
                 "another reading": (put(i, reading="1"), [f"missing: {name}", "not in the specification: R20 veto, coverage at 10 min, A - E (reading 1, <=)"]),
                 "no value": (put(i, value=math.nan), ["no number: R20 veto, coverage at 10 min, A - E"]), "no limit": (put(j, limit=math.inf), ["no number: P20 flat, RMSE, E / A"]),
                 "none": ([], [f"missing: {s}, {w} (reading {r}, {op})" for r, s, w, op in want]),
                 "the other study's": (X.conditions(made(firsts20, g), E20, companion), ["not in the specification: mode 0, RMSE, E / A (reading 1, <=)"] if companion else ["missing: mode 0, RMSE, E / A (reading 1, <=)"])}
        bad = [k for k, (v, words) in cases.items() if X.defects(v, 20, mode0) != words]
        ok(f"... {len(cases)} lists that are not these conditions, with the number of them or without: each defect named by setting and text", not bad, str(bad))
        ok("... the number of ensembles is part of the text", X.defects(rows, 19, mode0) != [] and len(X.defects(rows, 19, mode0)) == 2)
        with patched((P, "report", lambda *a: "a verdict")):
            me, m, r = CO if companion else V, dict(seeds=dict(ensembles=firsts20)), X.results(dict(all=T_, no30=T_), E20, ("B",), mode0)
            job = lambda r, m=m: stops(lambda: R.report_record(me, m, r, "", {}))
            no = lambda words: f"recall_nine: not the conditions of the specification with their numbers, so no verdict: {'; '.join(words[:4])}" + " ..." * (len(words) > 4)
            bad = [k for k, (v, words) in cases.items() if job(dict(r, main=dict(r["main"], conditions=v))) != no(words)] + ["these conditions"] * (job(r) != "")
            ok("... none of them ends as a verdict: the report job stops with these words", not bad, str(bad))
            S_ = made(firsts20, g)                             # with mode 0
            wrong = X.results(dict(all=S_, no30=S_), E20, ("B",), companion)
            ok(f"... what is asked comes from the study, not from the results: results that are whole in themselves but were made {'with' if companion else 'without'} mode 0 are refused", (S.MODE0 in wrong["parts"]) == companion
               and X.defects(wrong["main"]["conditions"], 20, S.MODE0 in wrong["parts"]) == [] and job(wrong) == no([f"{'not in the specification' if companion else 'missing'}: mode 0, RMSE, E / A (reading 1, <=)"]))
            few = X.results(dict(all=T_, no30=T_), E20[:19], ("B",), mode0)
            ok("... and results of 19 ensembles, whole in themselves, where the manifest has twenty", X.defects(few["main"]["conditions"], 19, mode0) == [] and "ensembles" in job(few) and job(few).startswith(no(["missing"]))
               and job(few, dict(seeds=dict(ensembles=firsts20[:19]))) == "")


# ------------------------------------------------------------------------------------------------ E against F and B, by loops
def against_by_loops(T_, who, other) -> tuple:
    """(case, ratio, lower, higher, combinations separately at most 0.95) from the words of the module text of scores.py."""
    mate = lambda e: "F " + e[2:] if other == "F" else "B"
    cells = [(p, law) for p in STREAMS for law in LAWS if (mate(who[0]), p, law, "rmse") in T_]
    one = lambda a, p, law: mean([mean(list(v)) for v in T_[a, p, law, "rmse"]])
    mine, his = [mean([one(e, *c) for c in cells]) for e in who], [mean([one(mate(e), *c) for c in cells]) for e in who]
    ratio, low, high = mean(mine) / mean(his), sum(a < b for a, b in zip(mine, his)), sum(a > b for a, b in zip(mine, his))
    asked = next(k for k in range(len(who) + 1) if 5 * k >= 4 * len(who))
    each = {f"{p} {law}": mean([one(e, p, law) for e in who]) / mean([one(mate(e), p, law) for e in who]) for p, law in cells}
    case = "better" if ratio <= .95 + 1e-9 and low >= asked else "worse" if mean(his) / mean(mine) <= .95 + 1e-9 and high >= asked else "not separated"
    return case, ratio, low, high, sum(v <= .95 + 1e-9 for v in each.values()), max(each, key=each.get), len(cells)


def flat_table(mine, his, other, companion=False) -> dict:
    """Every RMSE of E's ensembles and of their partners as given, one number per ensemble."""
    T_ = {}
    for i, (a, b) in enumerate(zip(mine, his)):
        for p in (*STREAMS, S.MODE0):
            for law in LAWS:
                for what in ("rmse", "coverage", "score"):
                    T_[f"E {i}", p, law, what] = np.full((3, 10), a)
                    if other == "F" or p in S.CORRECTED or (companion and p == "P20"):
                        T_[f"F {i}" if other == "F" else "B", p, law, what] = np.full((3, 10), b)
    return T_


def t_against():
    g, seen = np.random.default_rng([521, 9, 8]), Counter()
    bad = []
    for k in range(60):
        few, companion = firsts20[:(20, 5, 2)[k % 3]], k % 2 == 1
        T_ = with_f(made(few, g, {("E", p, law, "rmse"): 1 + g.normal(0, .12) for p in STREAMS for law in LAWS}, companion), g, worse=g.normal(0, .15))
        for key in list(T_):
            if key[0][0] in "EFB" and key[3] == "rmse":
                T_[key] = T_[key] + g.normal(0, .08)
            if key[0] == "B" and key[3] == "rmse":
                T_[key] = T_[key] + g.normal(.0, .1)
        for other in ("F", "B"):
            r, w = X.against(T_, names(few), other), against_by_loops(T_, names(few), other)
            bad += [(k, other)] * ((r["case"], r["lower"], r["higher"], r["separately"], r["largest"], len(r["cells"])) != (w[0], *w[2:]) or not close(r["ratio"], w[1]) or r["words"] != X.WORDS[other, w[0]]
                                   or len(r["cells"]) != (8 if other == "F" or companion else 6))
            seen[other, w[0]] += 1
            one = lambda a, *c: mean([mean(list(v)) for v in T_[(a, *c)]])
            mate = lambda e: "F " + e[2:] if other == "F" else "B"
            for c, v in r["cells"].items():
                p, law = c.split()
                bad += [(k, other, c)] * (not (close(v["coverage"], mean([one(e, p, law, "coverage") - one(mate(e), p, law, "coverage") for e in names(few)])) and close(v["score"], mean([
                    one(e, p, law, "score") - one(mate(e), p, law, "score") for e in names(few)])) and v["lower"] == sum(one(e, p, law, "rmse") < one(mate(e), p, law, "rmse") for e in names(few))))
    ok(f"60 random tables of 20, 5 and 2 ensembles: E against F over the eight combinations and against B over six (v5.21) or eight (companion), by loops; every case is there {dict(seen)}", not bad
       and len(seen) == 6 and min(seen.values()) > 2, str(bad[:4]))
    case = lambda mine, his, other="F", **k: X.against(flat_table(mine, his, other, **k), [f"E {i}" for i in range(len(mine))], other)["case"]
    lead = lambda k, a, b, n=20: ([a] * k + [1.0 + 1e-6] * (n - k), [1.0] * n)
    ok("the rule at its edges: a ratio of 0.95 with 16 of 20 lower is better, 15 of 20 or a ratio of 0.95001 is not; the mirror image is worse; equal numbers are not separated", all((
        case([.95] * 20, [1.0] * 20) == "better", case([.95001] * 20, [1.0] * 20) == "not separated", case(*lead(16, .5, 0)) == "better", case(*lead(15, .5, 0)) == "not separated",
        case([1.0] * 20, [.95] * 20) == "worse", case([1.0] * 20, [.95001] * 20) == "not separated", case(*lead(16, .5, 0)[::-1]) == "worse", case(*lead(15, .5, 0)[::-1]) == "not separated",
        case([1.0] * 20, [1.0] * 20) == "not separated", case([.95] * 16 + [1.0] * 4, [1.0] * 20) == "not separated", case([.9] * 20, [1.0] * 20, "B") == "better", case([1.0] * 20, [.9] * 20, "B", companion=True) == "worse")))
    r = X.against(flat_table([1.0] * 3 + [.5], [1.0] * 4, "F"), names(range(4)), "F")
    ok("... an equal number is neither lower nor higher", (r["lower"], r["higher"]) == (1, 0) and all(v["lower"] == 1 for v in r["cells"].values()))
    ok("... the sentence of a case says who does better, and that the rule which does not separate shows no equality", all(X.WORDS[k].startswith(v) for k, v in {
        ("F", "better"): "the nine features do better than the six inputs", ("F", "worse"): "the six inputs do better than the nine features", ("F", "not separated"): "this rule does not separate",
        ("B", "better"): "E does better than the file with v5.7's correction", ("B", "worse"): "the file with v5.7's correction does better than E", ("B", "not separated"): "this rule does not separate"}.items())
       and all("which does not show that" in X.WORDS[o, "not separated"] for o in "FB") and len(X.WORDS) == 6)
    T_ = flat_table([.9] * 20, [1.0] * 20, "F")
    for i in range(20):
        T_[f"F {i}", S.MODE0, "flat", "rmse"] = np.full((3, 10), .5)
    r = X.against(T_, names(range(20)), "F")
    ok("... mode 0 stands beside and does not count; the pairs are those of the same training seeds", near(r["mode0"], 1.8, 1e-12) and r["case"] == "better" and near(r["ratio"], .9, 1e-12)
       and X.partner("E 52105", "F") == "F 52105" and X.partner("E 52105", "B") == "B" and math.isnan(X.against(flat_table([1.] * 2, [1.] * 2, "B"), names(range(2)), "B")["mode0"]))
    d = X.against(flat_table([.8, .9, 1.1, .7], [1.0, 1.0, 1.0, 1.0], "F"), names(range(4)), "F")["difference"]
    ok("... the difference in the pairs: mean, sd with n - 1, range", near([d["mean"], d["sd"], d["low"], d["high"]], [-.125, np.std([-.2, -.1, .1, -.3], ddof=1), -.3, .1], 1e-12))
    T_["F 3", "P4", "veto", "rmse"] = np.full((3, 10), np.nan)
    ok("... no conclusion from a RMSE that is no number", refused(lambda: X.against(T_, names(range(20)), "F"), "no number, so no conclusion"))
    text = " ".join(X.__doc__.split())
    ok("the rule stands in the module text of scores.py: what is compared, what is better, how it is worded", all(w in text for w in (
        "the RMSE of theta over all batches, averaged over the splits, the stream seeds and then the stream-rule combinations", "at most 0.95 times the other's", "at least 16 of the 20 ensembles (80 %)",
        "worse if this holds with the two exchanged", "otherwise the two are not separated", "written before any number")))


# ------------------------------------------------------------------------------------------------ from runs to results
def made_runs(companion: bool = False) -> dict:
    """{(part, stream seed, split): (names, arrays)} with made-up numbers: two stream seeds of three splits, two ensembles of E and of F."""
    who = ["A", *(f"B {v}" for v in S.VERSIONS), "E 0", "E 5", *(["F 0", "F 5"] * (not companion))]
    runs = {}
    for i, (p, s, k) in enumerate([*((p, s, 10 * s + k) for p in STREAMS for s in (2, 1) for k in (2, 0, 1)), *[(S.MODE0, 1, None)] * (not companion)]):
        on = [n for n in who if n[0] != "B" or p in S.CORRECTED or (companion and p == "P20")]
        a = made_run(who, 300 + i, moving=p == S.MODE0)
        at = [who.index(n) for n in on]
        runs[p, s, k] = on, dict(a, stat=a["stat"][at], ev=a["ev"][at])
    return runs


def tables_by_loops(runs, without=()) -> dict:
    """{(emulator, part, law, score): [[splits] of every stream seed]}"""
    T_ = {}
    for (p, s, k), (who, a) in sorted(runs.items(), key=lambda v: (v[0][0], v[0][1], v[0][2] or 0)):
        for name, z in laws_by_loops(who, a).items():
            for law in LAWS:
                for what, v in score_by_loops(a, z[law], without).items():
                    T_.setdefault((name, p, law, what), {}).setdefault(s, []).append(v)
    return {k: list(v.values()) for k, v in T_.items()}


def results_by_loops(r, runs, who, others, mode0, panels=()) -> list:
    """What of scores.results(..) is not what loops over the runs give."""
    bad = []
    arms = {"A": ["A"], "B": ["B"], "E": who, **({"F": ["F " + e[2:] for e in who]} if "F" in others else {})}
    num = lambda v: math.nan if v is None else v
    plain = lambda q: dict(q, conditions=[dict(c, value=num(c["value"]), limit=num(c["limit"])) for c in q["conditions"]])
    of = lambda T_, a, *k: mean([mean([mean(v) for v in T_[(n, *k)]]) for n in arms[a]]) if (arms[a][0], *k) in T_ else math.nan
    for scope, tail, without in (("all", "", ()), ("no30", "_no30", (30,))):
        T_ = tables_by_loops(runs, without)
        bad += [(scope, a, p, law, w) for a in arms for p in (*STREAMS, *[S.MODE0] * mode0) for law in LAWS for w, v in r["values"][scope][a][p][law].items() if not close(num(v), of(T_, a, p, law, w))]
        bad += [f"main{tail}"] * (not T20.agree(plain(r[f"main{tail}"]), loops(T_, who, mode0)))
        for e in who:
            x = r[f"spread{tail}"]
            bad += [(scope, e)] * (not T20.agree(plain(x["alone"][e]), loops(T_, [e], mode0)) or (len(who) > 1 and not T20.agree(plain(x["left_out"][e]), loops(T_, [q for q in who if q != e], mode0))))
        for o in others:
            x, w = r[f"against{tail}"][o], against_by_loops(T_, who, o)
            bad += [(scope, o)] * ((x["case"], x["lower"], x["higher"], x["separately"], x["largest"], len(x["cells"])) != (w[0], *w[2:]) or not close(x["ratio"], w[1]))
    if [str(k) for k in r.get("panels", ())] != [str(s) for s in panels]:
        return [*bad, "the panels alone"]
    for s in panels:
        T_, x = tables_by_loops({k: v for k, v in runs.items() if k[1] == s}), next(v for k, v in r["panels"].items() if str(k) == str(s))
        bad += [("panel", s)] * (not T20.agree(plain(x), loops(T_, who, mode0)))
        bad += [("panel", s, a, p, law, w) for a in arms for p in STREAMS for law in LAWS for w in ("rmse", "coverage", "score") if not close(num(x["values"][a][p][law][w]), of(T_, a, p, law, w))]
    return bad


def t_aggregate():
    who = ["E 0", "E 5"]
    runs = made_runs()
    r = X.results(X.tables(dict(sorted(runs.items(), key=lambda v: str(v[0])[::-1]))), who, ("F", "B"), True)
    bad = results_by_loops(r, runs, who, ("F", "B"), True)
    ok("v5.21 from 25 made-up runs: every run scored, splits averaged within a stream seed, then stream seeds, then ensembles; all scores of A, B, E and F, the readings, every ensemble alone and left "
       "out, E against F and B, with and without 30 min, by loops, whatever the order of the runs", not bad and r["arms"] == ["A", "B", "E", "F"] and all(math.isnan(r["values"]["all"]["B"][p]["flat"]["rmse"])
                                                                                                                                                     for p in ("P20", S.MODE0)), str(bad[:4]))
    runs = made_runs(True)
    r = X.results(X.tables(runs), who, ("B",), False, (2, 1))
    bad = results_by_loops(r, runs, who, ("B",), False, (1, 2))
    ok("the companion from 24: the same, B on P20 too, and every panel alone, ascending", not bad and list(r["panels"]) == [1, 2] and r["arms"] == ["A", "B", "E"] and r["parts"] == list(STREAMS)
       and math.isfinite(r["values"]["all"]["B"]["P20"]["flat"]["rmse"]), str(bad[:4]))
    T_ = X.tables(runs)["all"]
    v = lambda a, law, w: X.value(T_, a, "R4", law, w)
    c = {(q["setting"], q["what"]): q["value"] for q in r["main"]["conditions"]}
    each = [v(e, "veto", "first") / v(e, "flat", "first") for e in who]
    ok("... ratios last: of the averages, not averages of ratios", near(c["R4", "early first-visit MAE of E, veto / flat"], v(who, "veto", "first") / v(who, "flat", "first"), 1e-12)
       and near(c["R4 flat", "RMSE, E / A"], mean([v(e, "flat", "rmse") for e in who]) / v("A", "flat", "rmse"), 1e-12) and abs(mean(each) - v(who, "veto", "first") / v(who, "flat", "first")) > 1e-5)
    ok("... one stream seed with fewer splits is refused", refused(lambda: X.tables({k: q for k, q in runs.items() if k != ("R4", 1, 11)}), "equally many splits"))


def mode0_by_loops(got, who, a) -> tuple:
    """(what of scores.mode0_parts(..) is not what loops over the arrays give, the number of batches below 5 min)"""
    bad, below = [], 0
    for region, on in (("all batches", lambda th: True), ("below 5 min", lambda th: th < 5 - 1e-9), ("from 5 min on", lambda th: th >= 5 - 1e-9)):
        at = [t for t in range(len(a["theta"])) if on(a["theta"][t])]
        below += len(at) if region[0] == "b" else 0
        for arm in "AEF":
            z = [[a["stat"][i][0][t] for t in at] for i, n in enumerate(who) if n[0] == arm]
            th = [a["theta"][t] for t in at]
            rm = [math.sqrt(mean([(q[0] - v) ** 2 for q, v in zip(one, th)])) for one in z]
            want = dict(rmse=mean(rm), low=min(rm), high=max(rm), bias=mean([mean([q[0] - v for q, v in zip(one, th)]) for one in z]), width=mean([mean([q[3] - q[2] for q in one]) for one in z]),
                        coverage=mean([mean([q[2] - 1e-9 <= v <= q[3] + 1e-9 for q, v in zip(one, th)]) for one in z]), pit=mean([mean([q[4] for q in one]) for one in z]))
            x = got[region]
            bad += [(region, arm, k) for k, v in want.items() if x["arms"][arm][k] is None or not close(x["arms"][arm][k], v)] + [region] * (x["batches"] != len(at) or set(x["arms"]) != {"A", "E", "F"})
    return bad, below


def t_mode0():
    bad, few = [], 0
    for seed in range(8):
        who = ["A", "E 0", "E 5", "F 0", "F 5"]
        a = made_run(who, 400 + seed, moving=True)
        a["theta"][0], a["theta"][1] = 5.0 - 5e-10, 5.0 - 2e-9                  # on the edge, to 1e-9, and below it
        b, n = mode0_by_loops(X.mode0_parts((who, a), X.arms_of(["E 0", "E 5"], ("F", "B"))), who, a)
        bad, few = bad + b, few + n
    ok("mode 0 by theta: all batches, those below 5 min and the others; RMSE with the range over the ensembles, signed error, coverage, width, PIT, by loops", not bad and few >= 8, str(bad[:4]))
    ok("... mode 0 has batches below 5 min", (S.make(S.MODE0, SEED, None, False).theta < 5).sum() == 12)



# ------------------------------------------------------------------------------------------------ the report
f4, sg = "{:.4f}".format, "{:+.4f}".format
is_ = lambda cell, v, tol=5.1e-5: (cell == "-" and math.isnan(v)) or (cell != "-" and abs(float(cell) - v) < tol)          # the rounding of the last digit


def made_report(T_, T30, firsts, companion: bool = False, development: bool = False) -> tuple:
    """(results, the text of the report) of made-up averages; mode 0 by theta from a made-up run, three stream seeds 7, 8, 9."""
    who, others, streams = names(firsts), ("B",) if companion else ("F", "B"), [7, 8, 9]
    r, fits = X.results(dict(all=T_, no30=T30), who, others, not companion, streams if companion else ()), None
    if not companion:
        every_ = ["A", *who, *names(firsts, "F")]
        r["mode0"] = X.mode0_parts((every_, made_run(every_, 77, moving=True)), X.arms_of(who, others))
        fits = {e: [dict(epochs=60 + i + 5 * j, best_epoch=30 + i + 5 * j, validation_mse=(.01 + .001 * i + .002 * j) ** 2) for j in range(5)] for i, e in enumerate(every_[1:])}
    m = dict(study=(CO if companion else V).STUDY, development=development, commit="c" * 40, key="k" * 64, versions=dict(python="3", torch="2"), specs={v: "s" * 64 for v in R.SPECS},
             data=dict(x="d" * 64), seeds=dict(ensembles=firsts, streams=streams, splits=[[70, 71], [80, 81], [90, 91]]))
    return r, P.report(r, m, {"what it rests on": "f" * 12, "responses": "whose they are"}, fits)


SAID = {False: (V, dict(passed=["with fresh training seeds and redrawn streams the recipe lowers the filter's theta error on these rows, with honest intervals and the memory's value kept"],
                        failed=["the joint claim is not established"], one=["the gain in point estimation is a property of the recipe on these rows and not of one draw"],
                        both=["either outcome is physical replication: the rows are the same, and twenty training draws are no twenty plants (16 of 20 gives a one-sided 95 % lower bound of 0.60 for the "
                              "share of draws). Neither changes v5.12", "No rescue arm, no retuning"])),
        True: (CO, dict(passed=["A pass is confirmation on new rows of the same simulator in that sense, no more"], failed=[], one=[], both=[
            "hree panels are three independent replicates; unanimous improvement gives at best an exact two-sided sign-flip p of 0.25", "both verdicts are published whatever they are",
            "neither is selected or changed because of the other"]))}


def in_panels(T_, who) -> list:
    """Per panel, by loops: is E's RMSE, averaged over the eight combinations and the ensembles, lower than A's?"""
    one = lambda a, i: mean([mean(list(T_[a, p, law, "rmse"][i])) for p in STREAMS for law in LAWS])
    return [mean([one(e, i) for e in who]) < one("A", i) for i in range(3)]


def t_report():
    g = np.random.default_rng([521, 9, 10])
    for companion in (False, True):
        study, says = SAID[companion]
        what, mode0, total, spec = "the companion" if companion else "v5.21", not companion, 95 if companion else 96, R.spec_text(study)
        ok(f"{what}: the sentences the report has for an outcome are the specification's", all(w in spec for v in says.values() for w in v), str([w for v in says.values() for w in v if w not in spec]))
        for case, change, readings, words in (
                ("everything met", {}, [], "**PASS: all four readings hold for E, the 20 "),
                ("one reading missed", {("E", "P4", "veto", "first"): 1.05}, ["3"], "**FAIL: reading 3 (first visits not harmed by the memory) of four does not hold for E, the 20 "),
                ("three missed", {("E", "R4", "flat", "rmse"): 1.2, ("E", "P20", "veto", "coverage"): .8, ("E", "R20", "veto", "rev"): .85, **{("A", p, "veto", "first"): .9 for p in STREAMS},
                                  ("E 10", "P4", "flat", "rmse 5"): 3.0}, ["1", "2", "4"], "**FAIL: readings 1 (theta error), 2 (honest intervals), 4 (the memory's gain at revisits kept) of four do not hold")):
            T_, T30 = (made(firsts20, g, c, companion) for c in (change, {**change, ("E", "R4", "flat", "rmse"): .5}))
            for (who, p, law, q), v in list(T_.items()):                       # ensembles that differ
                if who == "E 20" and q == "rmse":
                    T_[who, p, law, q] = v + .5
            if not companion:
                T_, T30 = with_f(T_, g), with_f(T30, g, -.2)
            r, text = made_report(T_, T30, firsts20, companion)
            line, want, want30 = text.split("\n"), loops(T_, names(firsts20), mode0), loops(T30, names(firsts20), mode0)
            low = line[2].lower()
            has = lambda k: all(w.lower() in low for w in says[k])
            ok(f"{what}, {case}: the report begins with the verdict, which names the readings that fail, and says what the specification says it means", line[0].startswith("# ")
               and line[2].startswith(words) and f"({total} conditions)" * (not readings) in line[2] and has("both") and has("passed") == (not readings) and has("failed") == (bool(readings) or companion)
               and ("Reading 1 holds" in line[2]) == (bool(readings) and "1" not in readings) and (has("one") or "1" in readings or not readings)
               and f"({sum(not w[5] for w in want)} of {total} conditions missed)" * bool(readings) in line[2] and "DEVELOPMENT" not in text and "artificial" not in text)
            if companion:
                ok("... of a reading 1 that holds although others fail it says no more than that it holds on the average of the three panels, in the sense of the specification", (
                    "Reading 1 holds: averaged over the three panels the gain in point estimation is there on the new rows, in that sense, no more." in line[2]) == (readings == ["3"]))
            said = next((v for v in line if v.startswith("Missed: ")), "")
            over, told = [w for w in want if not w[5]], [v.rsplit(", limit ", 1) for v in said[len("Missed: "):-1].split("; ")] if readings else []
            of_ = lambda s, v: abs(float(s) - v) <= 1e-3 * abs(v) + 1e-12
            ok("... then every miss with its value, limit and excess", len(told) == len(over) and all(a.startswith(f"{w[1]}, ") and of_(a.rsplit(": ", 1)[1], w[2]) and b.split()[0] == w[3]
               and of_(b.split()[1].strip(","), w[4]) and of_(b.split("excess ")[1], abs(w[2] - w[4])) for (a, b), w in zip(told, over)) and (readings != [] or said == "Missed: none."), said[:300])
            t = T20.tables(text)
            alone, less = ([loops(T_, v, mode0) for v in sets] for sets in ([[e] for e in names(firsts20)], [[q for q in names(firsts20) if q != e] for e in names(firsts20)]))
            holds = lambda ws, k: all(w[5] for w in ws if w[0] == k)
            ok("... the four readings: conditions, missed, holds; without a role for how many ensembles alone, with how many left out, and without 30 min", [
                (v["reading"], v["conditions"], v["missed"], v["holds"], *list(v.values())[5:]) for v in t[0][1]] == [
                (k, str(sum(w[0] == k for w in want)), str(sum(w[0] == k and not w[5] for w in want)), "no" if k in readings else "yes", f"{sum(holds(a, k) for a in alone)} of 20",
                 f"{sum(holds(a, k) for a in less)} of 20", "yes" if holds(want30, k) else "no") for k in "1234"], str(t[0][1]))
            num_ = lambda v, w: v == str(int(w)) or v in (f4(w), sg(w))
            bad = [i for i, (v, w, w30) in enumerate(zip(t[1][1], want, want30)) if not (
                (v["reading"], v["setting"]) == w[:2] and num_(v["value"], w[2]) and v["holds"] == ("yes" if w[5] else "no") and v["limit"].split()[0] == w[3] and is_(v["limit"].split()[1], w[4])
                and v["ensembles that meet it alone"] == str(sum(a[i][5] for a in alone)) and is_(v["smallest"], min(a[i][2] for a in alone)) and is_(v["largest"], max(a[i][2] for a in alone))
                and is_(v["sd over the ensembles"], np.std([a[i][2] for a in alone], ddof=1)) and is_(v["value without 30 min"], w30[2]))]
            ok(f"... all {total} conditions with value, limit, yes or no; sd, range and number of single ensembles that meet it; its value without 30 min", len(t[1][1]) == total and not bad, str(bad[:3]))
        named = {}
        for h, v in t:
            named.setdefault(h, []).append(v)
        every_ = names(firsts20)
        one = lambda T_, a, *k: mean([mean(list(v)) for v in T_[(a, *k)]])
        val = lambda a, *k, T_=T_: mean([one(T_, f"{a} {s}", *k) for s in firsts20]) if a in "EF" else one(T_, a, *k)
        at = lambda c: ("mode0", "flat") if c == "mode 0" else tuple(c.split())
        lines8 = [f"{p} {law}" for p in STREAMS for law in LAWS]
        has_b = lambda c: companion or not c.startswith(("P20", "mode"))
        arms = "ABE" if companion else "ABEF"
        on = lambda cells: [(c, a) for c in cells for a in arms if a != "B" or has_b(c)]
        net, out = named["Every ensemble alone"][0], named["The verdict with every ensemble left out"][0]
        ok("... every ensemble alone: ratios to A, lower on average and in how many of the eight, its readings; the one that is worse shown as such", [v["ensemble"] for v in net] == every_ and all(
            v["lower than A averaged over the eight"] == ("no" if v["ensemble"] == "E 20" else "yes") and all(is_(v[f"RMSE / A's, {c}"], w[2], 5.1e-4) for c, w in zip([*lines8, *["mode 0"] * mode0], [
                w for w in a if w[0] == "1" and w[4] in (.95, 1.05)])) and v["all four"] == ("yes" if all(w[5] for w in a) else "no") and all(
                    v[f"reading {k} (missed)"] == f"{'yes' if holds(a, k) else 'no'} ({sum(w[0] == k and not w[5] for w in a)})" for k in "1234") for v, a in zip(net, alone))
            and net[4]["lower separately in"] == "0 of 8" and f"{sum(all(one(T_, e, *at(c), 'rmse') < one(T_, 'A', *at(c), 'rmse') for c in lines8) for e in every_)} have a lower one in each of the eight separately" in text
            and "19 of 20 ensembles have a lower RMSE than A; one-sided 95 % lower bound for the share of training draws 0.78" in text)
        turned = lambda b: [i for i, (x, y) in enumerate(zip(want, b)) if x[5] != y[5]]
        ok("... the verdict with every ensemble left out, 16 of 19 asked, and the conditions that turn", [v["left out"] for v in out] == every_ and all(
            v["verdict"] == ("PASS" if all(w[5] for w in b) else "FAIL") and v["conditions missed"] == str(sum(not w[5] for w in b)) and v["conditions that turn"].count(": ") == len(turned(b))
            for v, b in zip(out, less)) and "asked of 16 of the 19 ensembles left" in text)
        T16 = made(firsts20, g, None, companion)               # exactly 16 ensembles better than A: without one of them the condition turns
        for e in every_[16:]:
            for c in lines8:
                T16[(e, *at(c), "rmse")] = T16[("A", *at(c), "rmse")] + 1e-6
        T16 = T16 if companion else with_f(T16, g)
        turns = {v["left out"]: v["conditions that turn"] for v in dict(T20.tables(made_report(T16, T16, firsts20, companion)[1]))["The verdict with every ensemble left out"]}
        ok("... the number of better ensembles is among the conditions that can turn", all(("ensembles" in turns[e]) == (i < 16) for i, e in enumerate(every_)), str(turns))
        rm = named["RMSE"][0]
        ok(f"... RMSE of {', '.join(arms)} per stream and rule and the ratios to A's", [v[""] for v in rm] == [*lines8, *["mode 0"] * mode0] and all(
            is_(v[a], val(a, *at(v[""]), "rmse")) and (a == "A" or is_(v[f"{a} / A"], val(a, *at(v[""]), "rmse") / val("A", *at(v[""]), "rmse"), 5.1e-4)) if a != "B" or has_b(v[""]) else v[a] == "-"
            for v in rm for a in arms) and ("B is not defined for P20" in text) == mode0)
        lev = {h: named[h][0] for h in ("Mean signed error by level", "RMSE by level", "Coverage by level")}
        ok("... signed error, RMSE and coverage by level", all([(v[""], v["emulator"]) for v in rows] == on(lines8) and all(is_(v[f"{L_} min"], val(v["emulator"], *at(v[""]), f"{q} {L_}"))
                                                                                                                                  for v in rows for L_ in S.LEVELS)
                                                               for rows, q in zip(lev.values(), ("bias", "rmse", "coverage"))))
        iv = named["Intervals and PIT at 5-25 min"][0]
        ok("... coverage early and late, width, interval score, PIT", [(v[""], v["emulator"]) for v in iv] == on([*lines8, *["mode 0"] * mode0]) and all(is_(v[c], val(v["emulator"], *at(v[""]), q)) for v in iv for c, q in (
            ("coverage", "coverage"), ("early (n <= 3)", "coverage early"), ("late", "coverage late"), ("width, min", "width"), ("interval score", "score"), ("interval score, all levels", "score all"),
            ("mean PIT", "pit"), ("PIT < 0.1", "pit low"), ("PIT > 0.9", "pit high"))))

        def early(rows, T_):
            v_ = lambda v, law, q: val(v["emulator"], v[""], law, q, T_=T_)
            return [(v[""], v["emulator"]) for v in rows] == on(STREAMS) and all(is_(v["excess (veto - flat)"], v_(v, "veto", "first") - v_(v, "flat", "first")) and is_(
                v["gain (flat - veto)"], v_(v, "flat", "rev") - v_(v, "veto", "rev")) and is_(v["veto / flat"], v_(v, "veto", "first") / v_(v, "flat", "first"), 5.1e-4) and is_(
                    v["first visits, flat"], v_(v, "flat", "first")) and is_(v["revisits, flat"], v_(v, "flat", "rev")) for v in rows)
        n30 = named["Without 30 min"]
        ok("... early first visits with their ratio and absolute excess, revisit gain, for every emulator", early(next(v[0] for h, v in named.items() if h.startswith("Early batches")), T_))
        ok("... without 30 min: RMSE, early batches, every ensemble alone", len(n30) == 3 and all(is_(v["E"], val("E", *at(v[""]), "rmse", T_=T30)) for v in n30[0]) and early(n30[1], T30)
           and all(is_(v["RMSE / A's, R4 flat"], one(T30, v["ensemble"], "R4", "flat", "rmse") / one(T30, "A", "R4", "flat", "rmse"), 5.1e-4) for v in n30[2]) and len(n30[2]) == 20
           and f"The readings would be missed: {some_([k for k in '1234' if not holds(want30, k)])};" in text)
        for o in "B" if companion else "FB":
            w, w30, rows = against_by_loops(T_, every_, o), against_by_loops(T30, every_, o), named[f"E against {o}"][0]
            body = text.split(f"### E against {o}\n")[1].split("\n### ")[0]
            mate = lambda e: "F " + e[2:] if o == "F" else "B"
            pair = lambda c, q: mean([one(T_, e, *at(c), q) - one(T_, mate(e), *at(c), q) for e in every_])
            ok(f"... E against {o} ({w[0]}): the rule's sentence, ratio, pairs, difference, the combinations separately; the same without 30 min; the rule in words; no part in the verdict", body.strip().startswith(
                f"**{w[0].capitalize()}:** {X.WORDS[o, w[0]]}. E's RMSE, averaged over the {w[6]} stream-rule combinations, is {w[1]:.3f} times {o}'s")
                and f"{w[2]} of 20 ensembles have the lower one of their pair, {w[3]} the higher one (asked: 16)" in body and f"at most 0.95 in {w[4]} of {w[6]}, the largest is" in body and f"({w[5]})" in body
                and all(is_(v["RMSE of E"], val("E", *at(v[""]), "rmse")) and is_(v[f"RMSE of {o}"], val(o, *at(v[""]), "rmse")) and is_(v[f"coverage at 5-25 min, E - {o}"], pair(v[""], "coverage"))
                        and is_(v[f"interval score, E - {o}"], pair(v[""], "score")) for v in rows) and len(rows) == w[6] and ("in mode 0, which the rule leaves out, it is" in body) == (o == "F")
                and f"E against {o}: {w30[0]}, ratio {w30[1]:.3f}, {w30[2]} of 20 pairs lower." in text and "Neither conclusion has a part in the verdict" in text
                and "The rule, written down before any of these numbers was seen: E is better if" in text)
        if companion:
            seen = []
            for up in ((), (1,), (0, 2), (0, 1, 2)):               # the panels in which E is made worse
                Tk = {k: np.array([np.array(list(x)) + 2.0 * (i in up) for i, x in enumerate(v)]) if k[0][0] == "E" and k[3] == "rmse" else v for k, v in T_.items()}
                low, said = in_panels(Tk, every_), made_report(Tk, Tk, firsts20, True)[1]
                n, rows = sum(low), dict(T20.tables(said))["Every panel alone"]
                seen.append([bool(v) for v in low] == [i not in up for i in range(3)] and f"lower than A's in {n or 'none'} of the 3 panels{', so the improvement is not unanimous' * (n in (1, 2))}. Three panels are" in said
                            and said.count("unanimous") == 1 + (n in (1, 2)))
            ok("... it says in how many of the three panels E's RMSE, averaged over the eight and the ensembles, is the lower one, and claims no unanimity that is not there", all(seen), str(seen))
            ok("... the panels one by one: is E's RMSE there the lower one", [v["E's RMSE, averaged over the eight and the ensembles, lower than A's"] for v in named["Every panel alone"][0]] == [
                "yes" if v else "no" for v in in_panels(T_, every_)])
            first, scores, rows = named["Every panel alone"]
            by = [loops({k: v[i:i + 1] for k, v in T_.items()}, every_, False) for i in range(3)]
            ok("... every panel alone: its readings, every condition with a mark where it is missed, its scores", [v["panel (stream seed)"] for v in first] == ["7", "8", "9"] and all(
                v["conditions met"] == f"{sum(w[5] for w in b)} of 95" and v["readings that fail"] == (some_([k for k in "1234" if not holds(b, k)])) for v, b in zip(first, by)) and len(rows) == 95 and all(
                    v[s].endswith(" !") == (not b[i][5]) and num_(v[s].removesuffix(" !"), b[i][2]) for i, v in enumerate(rows) for s, b in zip("789", by)) and len(scores) == 24 and all(
                        is_(v[f"{q} of {a}"], mean([mean(list(T_[(n, *at(v[""]), k)][int(v["panel"]) - 7])) for n in (every_ if a == "E" else [a])])) for v in scores for a in arms for q, k in (
                            ("RMSE", "rmse"), ("coverage", "coverage"), ("interval score", "score"))))
        else:
            m0, fit = (named.get(k, [()])[0] for k in ("Mode 0, below 5 min apart", "The training, simulator rows only"))
            ok("... mode 0 with the batches below 5 min apart, and the training of every ensemble", [(v["mode 0"], v["emulator"]) for v in m0] == [(q, a) for q in ("all batches", "below 5 min", "from 5 min on")
                                                                                                                                                 for a in "AEF"]
               and all(is_(v[c], r["mode0"][v["mode 0"]]["arms"][v["emulator"]][q]) for v in m0 for c, q in (("RMSE", "rmse"), ("mean signed error", "bias"), ("coverage", "coverage"), ("mean PIT", "pit")))
               and [v["ensemble"] for v in fit] == [*every_, *names(firsts20, "F")] and all((v["epochs"], v["best epoch"]) == (f"{60 + i}-{80 + i}", f"{30 + i}-{50 + i}") and is_(
                   v["RMSE of the validation rows, mean of its networks"], .014 + .001 * i) and is_(v["largest"], .018 + .001 * i) for i, v in enumerate(fit)))
        rows = named["Every condition for every ensemble alone (! = missed)"][0]
        ok("... every condition for every ensemble at the end; every table whole; ensembles, seeds, commit, versions, digests of both specifications", len(rows) == total and all(
            c[e].endswith(" !") == (not a[i][5]) and num_(c[e].removesuffix(" !"), a[i][2]) for i, c in enumerate(rows) for e, a in zip(every_, alone)) and whole(
                text.replace("unanimous", ""))
            and all(w in text for w in ("E 0, E 5, E 10", "7, 8, 9", "70, 71, 80, 81, 90, 91", "c" * 40, "k" * 12, "\n- what it rests on: " + "f" * 12, "\n- responses: whose they are\n", "torch 2", *R.SPECS,
                                        "s" * 12)))
        dev = made_report(T_, T30, firsts20, companion, True)[1]
        first, _, said, *_ = dev.split("\n")
        ok("... a development run says in the title and before anything else that it says nothing about the plant, and of its training that the responses are artificial", "artificial responses" in first
           and said.startswith("**DEVELOPMENT RUN ON ARTIFICIAL RESPONSES, nothing about the plant or the ensembles.**") and "v5.12" not in said and "recipe" not in said and "simulator rows only" not in dev
           and ("### The training, artificial responses at the inputs of the simulator's rows\n" in dev) == mode0 == ("### The training, simulator rows only\n" in text))
        m = dict(study=study.STUDY, development=False, commit="c", key="k", versions={}, specs={}, data={}, seeds=dict(ensembles=firsts20, streams=[7], splits=[[7]]))
        rec = R.report_record(study, m, r, "f" * 64, {})
        ok("... the record of the report job: every number, none that JSON does not know, the verdict, the freeze record, the text and its digest", json.loads(json.dumps(rec, allow_nan=False)) == rec
           and rec["passed"] is False and rec["freeze"] == "f" * 64 and rec["markdown"] == P.report(r, m, {}) and rec["text"] == hashlib.sha256(rec["markdown"].encode()).hexdigest()
           and rec["values"]["all"]["B"]["P20"]["flat"]["rmse"] == (None if not companion else r["values"]["all"]["B"]["P20"]["flat"]["rmse"]) and len(rec["main"]["conditions"]) == total)


some_ = lambda v: ", ".join(map(str, v)) if v else "none"


# ------------------------------------------------------------------------------------------------ specifications and seeds
def t_spec():
    for what, m in (("v5.21", V), ("the companion", CO)):
        words = stops(m.precheck)
        ok(f"{what}: the constants of the code are the specification's", words == "", words)
    lim = lambda **k: (SC, "LIMITS", dict(SC.LIMITS, **k))
    seeds = lambda **k: (V, "SEEDS", dict(V.SEEDS, **k))
    other = [seeds(ensembles=tuple(range(52100, 52195, 5))), seeds(ensembles=tuple(range(52105, 52205, 5))), seeds(ensembles=(*range(52100, 52190, 5), 52195, 52190)), seeds(streams=(3701, 3702, 3703)),
             seeds(streams=(3700, 3702)), (V, "SPLITS", 9), (V, "SPLIT_FROM", 820), (N, "MEMBERS", 4), (N, "WIDTH", {NINE: 9, SIX: 5}), (F, "POINTS", 4801), (SC, "EARLY", 2), (SC, "INSIDE", (5, 30)),
             (SC, "PENALTY", 20.0), (SC, "LOW", (5, 15)), (X, "CELLS", X.CELLS[:6]), (S, "NEVER", dict(seeds=(1090, 1091), splits=range(500, 530))), (S, "NEVER", dict(seeds=S.NEVER["seeds"], splits=range(500, 520))),
             (DA, "N_TRAIN", 1500), (S, "GEOMETRY", dict(S.GEOMETRY, P20=("plant1", 20, "v55"))), (V, "MODE0", False),
             *(lim(**{k: v}) for k, v in dict(rmse=.97, low=.1, mode0=1.1, networks=15 / 20, coverage=.85, lost=.03, lost_level=.1, score=.1, first=1.05, gain=.5).items())]
    mine = [(PV, "STUDY_SEEDS", (1090, 1091)), (PV, "STUDY_SEEDS", (1190, 1191, 1192)), (PV, "STUDY_K0", 510), (PV, "SPLITS", 9), (CO, "SPLITS", 9), (F, "POINTS", 4801), lim(first=1.05), (PV, "N_PANELS", 4), (D5, "V55_SCREEN", 200), (CO, "MODE0", True),
            (D5, "V512_CHUNKS", {**D5.V512_CHUNKS, S.GEOMETRY["P20"][:2]: [(0, 200)]}), seeds(ensembles=tuple(range(52100, 52195, 5)))]
    bad = [f"{o[1]} {str(o[2])[:60]}" for m, some__ in ((V, other), (CO, mine)) for o in some__ if not _with([o], lambda: refused(m.precheck, "the constants are not those"))]
    ok(f"{len(other)} other constants in v5.21's code and {len(mine)} in the companion's: every one refused", not bad, str(bad))
    with patched((R, "BUNDLE_SHA", "d66ba37b83c1")):
        ok("another weight file than the one in use: no manifest, so no job", refused(lambda: R.basis(V, dict(ensembles=[9400], streams=[9500], splits=1), False), "is not the file in use"))
    edits = {V: [("Twenty disjoint ensembles", "Ten disjoint ensembles"), ("of five networks on v5.19's nine", "of six networks on v5.19's nine"), ("v5.19's nine features, recipe", "v5.19's eight features, recipe"),
                 ("52100-52199 in", "52100-52198 in"), ("52100-52199 in", "52000-52199 in"), ("consecutive groups of five", "consecutive groups of six"), ("of its five networks is", "of its six networks is"),
                 ("F: twenty ensembles", "F: ten ensembles"), ("ensembles of five with the six", "ensembles of six with the six"), ("with the six inputs alone", "with the five inputs alone"),
                 ("the first six of the nine", "the first five of the nine"), ("the first six of the nine", "the first six of the eight"), ("1,600 training rows only", "1,500 training rows only"),
                 ("1,201-point", "601-point"), ("q 0.05", "q 0.04"), ("h 0.02", "h 0.03"), ("eps 0.45", "eps 0.40"), ("W 0.25", "W 0.5"), ("six-batch", "five-batch"), ("180-row", "200-row"),
                 ("v5.8's 200-row", "v5.8's 180-row"), ("3700-3702", "3700-3703"), ("ten paired splits", "nine paired splits"), ("830-859", "830-858"), ("60 batches of 20", "30 batches of 40"),
                 ("seeds 1090-1092 or", "seeds 1090-1093 or"), ("splits 500-529", "splits 500-539"), ("early = n <= 3", "early = n <= 2"), ("RMSE ratio <= 0.95;", "RMSE ratio <= 0.90;"),
                 ("at 5 and at 10 min", "at 5 and at 15 min"), ("0.05 min worse", "0.10 min worse"), ("Mode 0: ratio <= 1.05", "Mode 0: ratio <= 1.10"), ("At least 16 of 20", "At least 15 of 20"),
                 ("averaged over the eight;", "averaged over the six;"), ("central 95 %", "central 90 %"), ("5-25 min >= 0.90", "5-25 min >= 0.85"), ("at most 0.02 overall", "at most 0.03 overall"),
                 ("0.05 at any level", "0.10 at any level"), ("interval score at 5-25 min", "interval score at 5-30 min"), ("veto / flat <= 1.02", "veto / flat <= 1.05"), ("2/3 of A's", "1/2 of A's"),
                 ("else >= 0.", "else >= 1."), ("(16 of 19)", "(15 of 19)"), ("lower bound of 0.60", "lower bound of 0.70"), ("(16 of 20 gives", "(17 of 20 gives")],
             CO: [("the three delivered", "the six delivered"), ("seeds 1090-1092 (one", "seeds 1090-1093 (one"), ("500-529, ten per panel", "500-528, ten per panel"), ("500-529, ten per panel", "500-529, nine per panel"),
                  ("180-row screening", "200-row screening"), ("the SAME twenty ensembles", "the SAME ten ensembles"), ("three panels are three", "six panels are three"), ("three panels are three", "three panels are six"),
                  ("sign-flip p of 0.25", "sign-flip p of 0.125"), ("true boundaries. No mode 0.", "true boundaries. Mode 0."), ("without the mode 0 condition", "with the mode 0 condition"),
                  ("Streams R4, R20, P4, P20", "Streams R4, R20, P4"), ("required; E against A.", "required; E against B.")]}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "spec.md"
        for m, those in edits.items():
            bad, text = [], R.spec_text(m)
            for old, new_ in those:
                f.write_text(text.replace(old, new_, 1), encoding="utf-8")
                bad += [f"{new_} ({text.count(old)} times)"] * (text.count(old) < 1 or not _with([(m, "SPEC", str(f))], lambda: refused(m.precheck, "")))
            f.write_text(text, encoding="utf-8")
            ok(f"{len(those)} other numbers or words in {m.SPEC}: every one refused, the text itself not", not bad and _with([(m, "SPEC", str(f))], lambda: stops(m.precheck)) == "", str(bad))


def _with(items, f):
    with patched(*items):
        return f()


def t_seeds():
    good = dict(ensembles=[9400, 9405], streams=[9500, 9599], splits=3)
    go = lambda **k: V.launch(dict(good, **k), False)
    ok("a development launch: ensembles by their first training seed, stream seeds, split ids 900 + 10 i + j", go() == (dict(ensembles=[9400, 9405], streams=[9500, 9599], splits=[[900, 901, 902], [910, 911, 912]]), {})
       and R.split_ids(830, [1, 2, 3], 10) == [list(range(v, v + 10)) for v in (830, 840, 850)] and go(ensembles=[9495])[0]["ensembles"] == [9495])
    forbidden = [dict(ensembles=[v]) for v in (52100, 52150, 52195, 52000, 52020, 9396, 9399, 9496, 9499, 9500, 3600, 1090)] + [dict(ensembles=[9400, 52100])] \
        + [dict(streams=[v, 9500]) for v in (3700, 3701, 3702, 3610, 3611, 3612, 1090, 1091, 1092, 9499, 9600)] + [dict(ensembles=[]), dict(streams=[]), dict(ensembles=None), dict(streams=None)]
    ok("... the study's training seeds 52100-52199, v5.20's, the study's and v5.20's stream seeds, v5.12's 1090-1092, any other seed and none are refused; also an ensemble that only ends outside", all(
        refused(lambda: go(**v), "with seeds from 9") for v in forbidden))
    ok("... ensembles that share a training seed, a seed twice, splits other than 1 to 10, more than ten stream seeds", refused(lambda: go(ensembles=[9400, 9403]), "a training seed twice: 9403, 9404")
       and refused(lambda: go(ensembles=[9400, 9400]), "a training seed twice") and refused(lambda: go(streams=[9500, 9500]), "a stream seed twice")
       and all(refused(lambda: go(splits=v), "--splits") for v in (0, 11, -1, None)) and refused(lambda: go(streams=list(range(9500, 9511))), "at most ten stream seeds"))
    m, src = V.launch({}, True)
    ok("the study's: twenty ensembles 52100, 52105, .., 52195, stream seeds 3700-3702, splits 830-839, 840-849, 850-859; it takes no others", m == dict(ensembles=list(range(52100, 52200, 5)), streams=[
        3700, 3701, 3702], splits=[list(range(v, v + 10)) for v in (830, 840, 850)]) and src == {} and refused(lambda: V.launch(good, True), "has the specification's seeds"))
    n = {p: V.jobs(p, m) for p in V.PARTS}
    ok("... parts and jobs in order: 20 fits, one freeze, 4 x 3 x 10 streams and mode 0, one report; every name once", V.PARTS == ("fit", "freeze", "filter", "report")
       and n["fit"] == [f"fit_{s}" for s in range(52100, 52200, 5)] and n["freeze"] == ["freeze"] and n["report"] == ["report"] and len(n["filter"]) == 121 and n["filter"][-1] == "mode0"
       and set(n["filter"][:-1]) == {f"{p}_s{s}_k{k}" for p in STREAMS for s, a in ((3700, 830), (3701, 840), (3702, 850)) for k in range(a, a + 10)})
    ok("... a name gives its stream back; what is no job is refused", [V.stream_of(v, m) for v in ("R20_s3701_k847", "P4_s3702_k850", "mode0")] == [("R20", 3701, 847), ("P4", 3702, 850), ("mode0", 3700, None)]
       and all(refused(lambda: R.part_of(V, v, m), "not a job") for v in ("fit_52101", "fit_52200", "R4_s3700_k840", "R4_s3703_k830", "mode1", "", "manifest"))
       and [R.part_of(V, v, m) for v in ("fit_52195", "freeze", "mode0", "report")] == list(V.PARTS))
    ens = [f"{x} {s}" for x in "EF" for s in range(52100, 52200, 5)]
    ok("... the emulators of a stream: A, B's five versions but for P20 and mode 0, twenty ensembles of E and of F", V.names_of("P20", m) == ["A", *ens] == V.names_of(S.MODE0, m)
       and V.names_of("R4", m) == ["A", *(f"B {v}" for v in ("V15", "V20", "V25", "V30", "Vall")), *ens])
    nets = V.networks_of(m)
    ok("... 200 networks: training seeds 52100-52199 for each kind, every ensemble five in a row", len(nets) == 200 and all(sorted(s for k, s, _ in nets.values() if k == kind) == list(range(52100, 52200))
       for kind in (NINE, SIX)) and all(name == f"{'E' if k == NINE else 'F'}_{s}" and e <= s < e + 5 and (e - 52100) % 5 == 0 for name, (k, s, e) in nets.items()))
    m = dict(ensembles=m["ensembles"], streams=[1090, 1091, 1092], splits=[PV.study_ids(s) for s in (1090, 1091, 1092)])
    n = {p: CO.jobs(p, m) for p in CO.PARTS}
    ok("the companion's: panels 1090-1092 with splits 500-509, 510-519, 520-529; 4 x 3 x 10 streams, no mode 0, one report; A, B and E on every stream, no F", CO.PARTS == ("filter", "report")
       and len(n["filter"]) == 120 and n["report"] == ["report"] and set(n["filter"]) == {f"{p}_s{s}_k{k}" for p in STREAMS for s, a in ((1090, 500), (1091, 510), (1092, 520)) for k in range(a, a + 10)}
       and CO.names_of(m) == ["A", *(f"B {v}" for v in ("V15", "V20", "V25", "V30", "Vall")), *ens[:20]])


def reached(*start) -> set:
    """The files under tools/ that the import statements of these files reach, one file after the other, wherever the statement stands."""
    todo, seen = list(start), set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        here, found = Path(f).parts[:-1], []
        for node in ast.walk(ast.parse((R.ROOT / f).read_bytes())):
            if isinstance(node, ast.Import):
                found += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = ".".join((*here[:len(here) + 1 - node.level] * bool(node.level), *filter(None, [node.module])))
                found += [base, *(f"{base}.{a.name}" for a in node.names)]
        for v in (v.split(".") for v in found if v.startswith("tools.")):
            todo += [p for p in ("/".join(v) + ".py", *("/".join(v[:k]) + "/__init__.py" for k in range(1, len(v) + 1))) if (R.ROOT / p).is_file()]
    return seen


def t_code():
    by_hand = hashlib.sha256()
    for p in sorted((R.ROOT / "calib").rglob("*.py")):
        by_hand.update(f"{p.relative_to(R.ROOT)} {hashlib.sha256(p.read_bytes()).hexdigest()}\n".encode())
    ok("the digests of the manifest: every file's sha256, calib's from the names and digests of all its modules", R.code()["calib/**/*.py"] == by_hand.hexdigest() and all(
        v == hashlib.sha256((R.ROOT / k).read_bytes()).hexdigest() for part in (R.code(), R.specs(), R.data()) for k, v in part.items() if "*" not in k) and set(R.data()) == set(C.DATA)
       and set(R.specs()) == {"docs/notes/v521_spec.md", "docs/notes/v521_companion_spec.md"})
    ok("the manifest's code: this package but its checks, every module of the others it uses, both launchers, calib as a whole; the same list is what has to be committed", set(R.code()) == {
        *R.CODE, *R.LAUNCHERS, "calib/**/*.py"} and {p.name for p in (R.ROOT / "tools/recall_nine").glob("*.py")} - {f"{f}.py" for f in ("__init__", *R.MODULES["recall_nine"])} <= {
            "test_v521.py", "faults_v521.py"} and set(R.COMMITTED) == {"calib", *(f"tools/{p}" for p in R.MODULES), *R.LAUNCHERS, *R.SPECS, *C.DATA} and all((R.ROOT / p).exists() for p in R.COMMITTED))
    away = reached("tools/recall_nine/run_v521.py", "tools/recall_nine/run_companion.py") - {"tools/compare_brpc_plantsim.py"} ^ set(R.CODE)
    ok(f"... exactly the {len(R.CODE)} files that the import statements of the two runners reach under tools/, but for one that v5.16's detector alone would import (recall_const.stress.detect): both studies "
       "have the true boundaries, and a job that called it would end without its record", not away, str(away))
    code = "import sys\nfrom tools.recall_nine import run_v521, run_companion, runner as R\nimport torch, sklearn.model_selection, scipy.stats\nprint(R.unlisted())\n" \
           "import tools.recall_refit.test_v520\nprint(R.unlisted())\nR.CODE = tuple(p for p in R.CODE if 'recall_nine/streams' not in p)\nprint('tools/recall_nine/streams.py' in R.unlisted())"
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, cwd=R.ROOT, env=dict(os.environ, PYTHONPATH=f"{R.ROOT}:{C.ROOT}"))
    ok("... a process with both studies has imported nothing of the repository that is not in it (PyTorch's modules that name files which do not exist do not count); a module that is not there is named",
       r.stdout.splitlines()[::2] == ["[]", "True"] and "test_v520.py" in r.stdout.splitlines()[1] or r.stdout.splitlines() == ["[]", "[]", "True"], r.stdout + r.stderr[-600:])



# ------------------------------------------------------------------------------------------------ the runner, both studies
class Small:
    """Both studies with stand-ins: development seeds, folders of their own under `home`, everything committed, networks of three epochs that learn artificial responses, a grid
    of 301 points and short streams that call themselves real but carry artificial responses.  delivery: v5.12's constants stand for a delivery made of development panels, whose
    seeds then are the reserved ones everywhere (core.RESERVED, recall_refit.streams.NEVER; of the splits 901 and 902, because v5.21's own small study has 900).  No study seed, no
    study split and no response of the plant is used."""

    def __init__(self, home, delivery: bool = True):
        self.home, self.calls = Path(home).resolve(), []
        self.out, self.out2, self.csv, self.log = self.home / "s21", self.home / "s21_companion", self.home / "delivery" / "panels.csv", self.home / "s12.log"
        self.delivery = delivery

    def _cut(self, st, real):
        st = _first(st, 15) if st.part == S.MODE0 else cut(st, dict(R20=7, R4=3).get(st.part, 2))
        st.real = real
        return st

    def __enter__(self):
        r, u = artificial()
        on, note = np.arange(320), self.calls.append
        log = lambda name, f: (lambda *a, **k: (note((name, *a)), f(*a, **k))[1])
        full, made, blind, known = X.defects, ST.make, S.corrections, set(R.unlisted())          # known: what these checks have imported themselves
        items = [(V, "SEEDS", dict(ensembles=(9400, 9405), streams=(SEED, SEED + 1))), (V, "SPLITS", 1), (V, "SPLIT_FROM", SPLIT), (V, "DIR", str(self.out)), (CO, "DIR", str(self.out2)),
                 (R, "FOLDERS", (str(self.out), str(self.out2))), (R, "uncommitted", lambda root=None, paths=None: []), (V, "precheck", lambda: note(("precheck",))),
                 (CO, "precheck", lambda: note(("precheck",))), (N20, "EPOCHS", 3), (F, "POINTS", 301), (N20, "same_transforms", lambda r: note(("transforms",))),
                 (S, "make", lambda part, seed, split, real, f=S.make: (note(("make", part, seed, split, real)), self._cut(f(part, seed, split, False), real))[1]),
                 (S, "corrections", lambda st: blind(SimpleNamespace(**{**vars(st), "real": False}))), (N20, "rows", lambda number=None: (note(("rows", number)), (r.take(on), u[on]))[1]),
                 (N, "fit", log("fit", N.fit)), (V, "no_physical", lambda: note(("no_physical",))),
                 (ST, "make", lambda part, seed, split, csv: (note(("panel", part, seed, split, str(csv))), self._cut(q := made(part, seed, split, csv), q.real))[1]),
                 (X, "defects", lambda rows, n, mode0: (note(("defects", len(rows), n, mode0)), [v for v in full(rows, n, mode0) if not v.startswith("no number")])[1]),     # short streams lack levels
                 (R, "unlisted", lambda f=R.unlisted: [v for v in f() if v not in known])]
        if self.delivery:
            items += [(PV, "DELIVERED", str(self.csv)), (PV, "STUDY_SEEDS", PANELS), (PV, "STUDY_K0", SPLIT), (PV, "SPLITS", 1), (PV, "STUDY_IDS", (900, 901, 902)), (CO, "SPLITS", 1),
                      (C, "RESERVED", PANELS), (S, "NEVER", dict(seeds=PANELS, splits=(901, 902))),
                      (CO, "V512_LOG", str(self.log)), (PV, "frozen_code", lambda root=None, tag=None, commit=None: dict(tag="recall-v5.12-frozen", commit="a" * 40))]
        self.p = patched(*items)
        self.p.__enter__()
        return self

    def __exit__(self, *a):
        self.p.__exit__(*a)

    def frozen(self, out=None, *given) -> None:
        """v5.21 up to its freeze record."""
        where = ["--out", str(out or self.out), *([] if given else ["--study"])]
        quiet(R.main, V, ["manifest", *where, *map(str, given)])
        for n in V.jobs("fit", R.read_json(Path(out or self.out) / "manifest.json")["seeds"]) + ["freeze"]:
            quiet(R.main, V, ["run", n, *where])


def t_runner():
    go = lambda *v: R.main(V, [str(x) for x in v])
    with tempfile.TemporaryDirectory() as td, Small(td) as small:
        out = small.out
        run = lambda n, where=out: go("run", n, "--out", where, "--study")
        quiet(go, "manifest", "--out", out, "--study")
        m = json.loads((out / "manifest.json").read_text())
        jobs = {p: V.jobs(p, m["seeds"]) for p in V.PARTS}
        streams = [f"{p}_s{s}_k{k}" for p in ("P4", "R4", "P20", "R20") for s, k in ((SEED, 900), (SEED + 1, 910))]
        ok("v5.21 as a small study with stand-ins: its jobs, the constants checked at the launch", m["jobs"] == ["fit_9400", "fit_9405", "freeze", *streams, "mode0", "report"]
           and small.calls == [("precheck",)] and not m["development"] and quiet(go, "jobs", "filter", "--out", out).split() == [*streams, "mode0"])
        early = [n for n in ("freeze", "mode0", *streams[:2], "report") if not refused(lambda: run(n), "comes after fit")]
        said = [quiet(run, "fit_9400")]
        early += [n for n, w in (("freeze", "1 jobs are not there yet (fit_9405)"), ("mode0", "2 jobs are not there yet (fit_9405 freeze)")) if not refused(lambda: run(n), w)]
        small.calls.clear()
        with patched((N, "fit", lambda kind, seed, r, u, f=N.fit: (lambda n, rec: (n, dict(rec, orders=rec["orders"][::-1]) if (kind, seed) == (SIX, 9407) else rec))(*f(kind, seed, r, u)))):
            ok("... a fit job stops if a network of F had not the batches of E's", refused(lambda: run("fit_9405"), "training seed 9407: F is not matched to E (order of the batches)")
               and not (out / "fit_9405.json").exists())
        small.calls.clear()
        said.append(quiet(run, "fit_9405"))
        ok("... it shuts out the plant's files before it reads a row or trains; then E's and F's network of each of its five training seeds", [c[:3] for c in small.calls] == [
            ("no_physical",), ("rows", None), ("transforms",), *(("fit", k, s) for s in range(9405, 9410) for k in (NINE, SIX))])
        early += [n for n in ("mode0", "R4_s9500_k900", "report") if not refused(lambda: run(n), "comes after fit, freeze")]
        ok("... order of the parts: no freeze before every network is there, no filter job before the freeze record, no report before both", not early, str(early))
        _freeze_guards(out, run)
        small.calls.clear()
        said.append(quiet(run, "freeze"))
        fz, fit = json.loads((out / "freeze.json").read_text()), {n: json.loads((out / f"{n}.json").read_text()) for n in jobs["fit"]}
        want = {f"{x}_{s}": dict(kind=k, seed=s, ensemble=v, sha256=R.sha256(out / f"{x}_{s}.npz")) for v in (9400, 9405) for s in range(v, v + 5) for x, k in (("E", NINE), ("F", SIX))}
        ok("... the freeze record: every network with kind, training seed, ensemble and digest, which five are an ensemble, the digests of the records of the training, of the data, the code, both "
           "specifications (the companion's too) and both launchers, versions, seeds and commit", fz["networks"] == want and fz["records"] == {n: R.sha256(out / f"{n}.json") for n in jobs["fit"]}
           and fz["ensembles"] == {f"{x} {v}": [f"{x}_{s}" for s in range(v, v + 5)] for x in "EF" for v in (9400, 9405)} and all(fz[k] == m[k] for k in ("code", "specs", "data", "versions", "seeds", "commit"))
           and set(fz["specs"]) == set(R.SPECS) and all(v == R.sha256(R.ROOT / k) for part in ("specs", "data") for k, v in fz[part].items()) and set(R.LAUNCHERS) < set(fz["code"])
           and "tools/recall_nine/run_companion.py" in fz["code"] and fz["development"] is False and small.calls == [("no_physical",)])
        nets = {k: N.load(out / f"{k}.npz", v["sha256"]) for k, v in want.items()}
        ok("... the networks are saved as they were trained: each file = the training repeated; its record too", all(N.fit(v["kind"], v["seed"], *N20.rows())[0].content() == nets[k].content() for k, v in want.items())
           and all(fit[f"fit_{v['ensemble']}"]["networks"][k]["training"] == N.fit(v["kind"], v["seed"], *N20.rows())[1] for k, v in want.items()))
        ok("... after the freeze no network is fitted again", refused(lambda: run("fit_9400"), "none is fitted again"))
        _digest_guards(out, run)
        ok("... no report while a filter job is missing", refused(lambda: run("report"), "9 jobs are not there yet"))
        small.calls.clear()
        said += [quiet(run, n) for n in jobs["filter"]]
        ok("... the filter jobs take the real streams of their names, in development artificial ones", [c for c in small.calls if c[0] == "make"] == [
            ("make", *V.stream_of(n, m["seeds"]), True) for n in jobs["filter"]])
        ok("... once a filter job is there no freeze: a new freeze record is refused", _without(out / "freeze.json", lambda: refused(lambda: run("freeze"), "has already left files")))
        small.calls.clear()
        said.append(quiet(run, "report"))
        ok("... the report compares its conditions with the specification's before it writes anything: 96, two ensembles, mode 0", [c for c in small.calls if c[0] == "defects"] == [("defects", 96, 2, True)])
        ok("... what the jobs print names no result", all(v.startswith("v5.21 nine-feature ensembles: ") and v.strip().endswith(" s") and len(v.split()) == 6 for v in said))
        recs = {n: json.loads((out / f"{n}.json").read_text()) for n in jobs["filter"]}
        ok("... every filter record names the freeze record, its arrays, its stream and its emulators", all(v["freeze"] == R.sha256(out / "freeze.json") and v["arrays"] == R.sha256(out / f"{n}.npz")
           and v["manifest"] == m["key"] and v["real"] is True and v["names"] == V.names_of(v["part"], m["seeds"]) for n, v in recs.items()) and set(recs["R4_s9500_k900"]["corrections"]) == set(S.VERSIONS)
           and recs["mode0"]["corrections"] == {} == recs["P20_s9500_k900"]["corrections"])
        st = S.make("R20", SEED, 900, real=True)
        probs = S.corrections(st)[0]
        a, z = F.record(st, N.Emulators([nets[k] for k in want], probs), fz)[0], np.load(out / "R20_s9500_k900.npz")
        ok("... the arrays of a job = its stream filtered once more with the frozen networks, bit for bit", set(z.files) == set(a) and all(same(a[k], z[k]) for k in a) and a["fired"].any())
        _report_guards(out, V, run, m, ("F", "B"), True)
        text = (out / "report.md").read_text()
        ok("... it says that the responses are the plant's", "\n- responses: the plant's\n" in text and "artificial" not in text and "### The training, simulator rows only\n" in text)
        _order_of_report(out, run, "R20_s9500_k900")
        _tampered(out, V, go, run, m, "R20_s9500_k900", ("fit_9400", "freeze", "mode0", "report"))
    with tempfile.TemporaryDirectory() as td, Small(td) as small:
        dev = Path(td).resolve() / "dev"
        given = ("--ensembles", 9410, "--streams", SEED, "--splits", 1)
        small.frozen(dev, *given)
        for n in (*V.jobs("filter", R.read_json(dev / "manifest.json")["seeds"]), "report"):
            quiet(go, "run", n, "--out", dev)
        ok("a development run: artificial rows numbered by its first ensemble, artificial streams, never the real ones; marked in every record", {c[1] for c in small.calls if c[0] == "rows"} == {9410}
           and {c[-1] for c in small.calls if c[0] == "make"} == {False} and all(json.loads((dev / f"{n}.json").read_text())["development"] is True for n in ("fit_9410", "freeze", "P20_s9500_k900", "report")))
        text = (dev / "report.md").read_text()
        ok("... its report says so of the training and of the streams", "\n- responses: artificial, A's own curve + noise: those that the networks have learned and those of the streams\n" in text
           and "### The training, artificial responses at the inputs of the simulator's rows\n" in text and "the plant's" not in text and "simulator rows only" not in text)
        small.frozen()
        ok("... its folder is no study folder and the study's no development folder", refused(lambda: R.read_manifest(V, dev, True), "that of a development folder")
           and refused(lambda: R.read_manifest(V, small.out, False), "that of a study folder") and refused(lambda: go("run", "mode0", "--out", dev, "--study"), "writes to")
           and all(refused(lambda: go("manifest", "--out", d, *given), "may not write") for d in (small.out / "x", small.out, small.out2, small.out2 / "y"))
           and refused(lambda: go("manifest", "--out", small.out, "--study", "--splits", 1), "has the specification's seeds"))


def _freeze_guards(out, run) -> None:
    f, freeze = out / "E_9406.npz", lambda words: (lambda: refused(lambda: run("freeze"), words))
    r = dict(flipped=_changed(f, _flip(f), freeze("is not the file with sha256")), other=_changed(out / "F_9406.npz", (out / "F_9407.npz").read_bytes(), freeze("is not the file with sha256")),
             missing=_without(f, freeze("is missing")), manifest=_record(out, "fit_9405", freeze("not that job of this launch (manifest)"), manifest="0"),
             development=_record(out, "fit_9405", freeze("not that job of this launch (development)"), development=True), version=_record(out, "fit_9405", freeze("(version)"), version="v5.20"))
    nets = json.loads((out / "fit_9405.json").read_text())["networks"]
    r["one less"] = _record(out, "fit_9405", freeze("no ensemble of 5 consecutive"), networks={k: v for k, v in nets.items() if k != "F_9409"})
    twice = {**nets, "F_9409b": dict(nets["F_9409"])}
    (out / "F_9409b.npz").write_bytes((out / "F_9409.npz").read_bytes())
    r["twice"] = _record(out, "fit_9405", freeze("a network twice"), networks=twice)
    (out / "F_9409b.npz").unlink()
    ok("... the freeze refuses a network file that is not the one its job wrote, a missing one, records of another launch, ensembles that are not five in a row and a network that is there twice",
       all(r.values()) and not (out / "freeze.json").exists(), str(r))
    (out / "R4_s9500_k900.npz").write_bytes(b"x")
    a = refused(lambda: run("freeze"), "has already left files")
    (out / "R4_s9500_k900.npz").rename(out / "mode0.json")
    b = refused(lambda: run("freeze"), "has already left files")
    (out / "mode0.json").unlink()
    ok("... and a folder in which a filter job has left anything", a and b)


def _altered(fz) -> dict:
    """{what: (changes of a freeze record, the word the refusal names)}"""
    net = lambda k, **change: dict(networks={**fz["networks"], k: dict(fz["networks"][k], **change)})
    return {"digest": (net("E_9400", sha256="0"), "E_9400"), "one less": (dict(networks={k: v for k, v in fz["networks"].items() if k != "E_9407"}), "networks"),
            "one more": (dict(networks={**fz["networks"], "E_9410": dict(kind=NINE, seed=9410, ensemble=9410, sha256="0")}), "networks"), "seed": (net("E_9400", seed=9401), "networks"),
            "kind": (net("E_9400", kind=SIX), "networks"), "ensemble": (net("E_9400", ensemble=9405), "networks"),
            "exchanged": (dict(ensembles={**fz["ensembles"], "E 9400": fz["ensembles"]["E 9405"]}), "ensembles"), "code": (dict(code={**fz["code"], "tools/recall_nine/scores.py": "0"}), "code tools/recall_nine/scores.py"),
            "calib": (dict(code={**fz["code"], "calib/**/*.py": "0"}), "code calib/**/*.py"), "a file less": (dict(code={k: v for k, v in fz["code"].items() if "streams" not in k}), "code tools/recall_nine/streams.py"),
            "specification": (dict(specs={**fz["specs"], R.SPECS[1]: "0"}), f"specs {R.SPECS[1]}"), "data": (dict(data={**fz["data"], R.BUNDLE: "0" * 64}), f"data {R.BUNDLE}"), "seeds": (dict(seeds={}), "seeds")}


def _digest_guards(out, run) -> None:
    """Every filter job compares every file of the freeze record with its digest before it starts."""
    job, fz = "P20_s9500_k900", json.loads((out / "freeze.json").read_text())
    stop = lambda words, n=job: (lambda: refused(lambda: run(n), words))
    f = lambda k: out / f"{k}.npz"
    r = {k: _changed(f(k), _flip(f(k)), stop(f"not as frozen: {k}", n)) for k, n in (("E_9400", job), ("E_9409", "mode0"), ("F_9400", job), ("F_9407", "R4_s9500_k900"))}
    r.update(other=_changed(f("E_9400"), f("E_9401").read_bytes(), stop("not as frozen: E_9400")), missing=_without(f("F_9400"), stop("not as frozen: F_9400")),
             record=_record(out, "fit_9405", stop("not as frozen: fit_9405"), seconds=0))
    for what, (change, words) in {**_altered(fz), "commit": (dict(commit="0"), "commit"), "versions": (dict(versions={}), "versions"), "given": (dict(given=dict(splits=1)), "given"),
                                  "manifest": (dict(manifest="0"), "manifest"), "development": (dict(development=True), "development"), "name": (dict(name="x"), "name")}.items():
        r[what] = _changed(out / "freeze.json", json.dumps(dict(fz, **change)).encode(), stop(words))
    ok("... a filter job refuses to start when a network's file, a record of the training, or anything of the freeze record (digests, seeds, kinds, ensembles, code, data, both specifications, versions) is "
       "not as frozen, or without the record", all(r.values()) and _without(out / "freeze.json", stop("comes after fit, freeze")) and not (out / f"{job}.json").exists() and not (out / f"{job}.npz").exists(), str(r))


def _runs(me, out, m) -> dict:
    """{(part, seed, split): (names, arrays)} read directly."""
    files = {n: json.loads((out / f"{n}.json").read_text()) for n in me.jobs("filter", m["seeds"])}
    return {(v["part"], v["seed"], v["split"]): (v["names"], dict(np.load(out / f"{n}.npz"))) for n, v in files.items()}


def _report_guards(out, me, run, m, others, mode0, panels=()) -> None:
    got, runs, who = json.loads((out / "report.json").read_text()), _runs(me, out, m), [f"E {v}" for v in m["seeds"]["ensembles"]]
    bad = results_by_loops(got, runs, who, others, mode0, panels)
    ok("... report.json = laws, scores, averages, readings, verdict, every ensemble alone and left out, the comparisons, from the arrays of the filter jobs by loops, with and without 30 min", not bad
       and got["ensembles"] == who, str(bad[:4]))
    if mode0:
        ok("... mode 0 by theta too", mode0_by_loops(got["mode0"], *runs[next(k for k in runs if k[0] == S.MODE0)])[0] == [])
    text = (out / "report.md").read_text()
    ok("... report.md begins with the verdict of report.json, holds its digest and the freeze record's", text.split("\n")[2].startswith(
        "**DEVELOPMENT" if m["development"] else "**PASS" if got["passed"] else "**FAIL") and whole(text.replace("nan", "")) and got["text"] == hashlib.sha256(text.encode()).hexdigest()
        and got["freeze"][:12] in text and got["passed"] == got["main"]["passed"])


def _order_of_report(out, run, job) -> list:
    """The report's text never stands without the record of a finished report job.  Returns what the last report job printed."""
    text, rec, wrote = out / "report.md", out / "report.json", []
    note = lambda name: (R, name, lambda f, v, g=getattr(R, name): (wrote.append(Path(f).name), g(f, v))[1])

    def cut_off(f, v):
        raise KeyboardInterrupt
    with patched(note("write_json"), note("write_bytes")):
        quiet(run, "report")
    first, old = wrote == ["report.json", "report.md"] and text.exists() and rec.exists(), text.read_bytes()
    seen = {}
    for what, stop in (("cut off before the record", (R, "write_json", cut_off)), ("cut off between the two", (R, "write_bytes", cut_off))):
        with patched(stop):
            try:
                quiet(run, "report")
            except KeyboardInterrupt:
                seen[what] = (rec.exists(), text.exists())
    said = quiet(run, "report")
    again = text.read_bytes() == old
    seen["refused"] = _record(out, job, lambda: refused(lambda: run("report"), "(manifest)") and (rec.exists(), text.exists()), manifest="0")
    ok("... the report's text is written after its record, and a report job begins by taking an earlier report away: cut off before the record, between the two, or refused, it leaves no text; made again it is the "
       "same text", first and again and seen == {"cut off before the record": (False, False), "cut off between the two": (True, False), "refused": (False, False)}, f"{wrote} {again} {seen}")
    return [said, quiet(run, "report")]


def _tampered(out, me, go, run, m, job, others) -> None:
    stop = lambda words, n="report": (lambda: refused(lambda: run(n), words))
    f, last = out / f"{job}.npz", me.jobs("filter", m["seeds"])[-1]
    r = dict(manifest=_record(out, job, stop("(manifest)"), manifest="0"), name=_record(out, job, stop("(name)"), name="x"), version=_record(out, job, stop("(version)"), version="x"),
             freeze=_record(out, job, stop("(freeze)"), freeze="0"), split=_record(out, job, stop("(split)"), split=909), seed=_record(out, job, stop("(seed)"), seed=1), part=_record(out, job, stop("(part)"), part="R4"),
             real=_record(out, job, stop("(real)"), real=False), names=_record(out, job, stop("(names)"), names=["A"]), arrays=_changed(f, _flip(f), stop("(arrays)")), missing=_without(f, stop("(arrays)")),
             gone=_without(out / f"{last}.json", stop(f"1 jobs are not there yet ({last})")))
    order = json.loads((out / f"{job}.json").read_text())["names"]
    r["order"] = _record(out, job, stop("(names)"), names=[*order[:-2], order[-1], order[-2]])
    z = dict(np.load(f))
    on, off = np.flatnonzero(z["fired"])[0], np.flatnonzero(~z["fired"])[0]

    def put(k, at, v, word=None):
        a = {q: np.array(w) for q, w in z.items()}
        a[k][at] = v
        buffer = io.BytesIO()
        np.savez(buffer, **a)
        content = buffer.getvalue()
        return _changed(f, content, lambda: _record(out, job, stop(f"does not hold what this run writes ({word or k})"), arrays=hashlib.sha256(content).hexdigest()))
    r.update(theta=put("theta", 3, 5.5), level=put("level", 0, 7), visit=put("visit", 7, 9), n=put("n", 2, 1), nan=put("stat", (1, 0, on, 0), np.nan, "intervals"),
             order_=put("stat", (2, 0, on, 2), 29.9, "intervals"), above=put("stat", (2, 0, on, 3), 31.0, "intervals"), below=put("stat", (2, 1, on, 2), 0.5, "intervals"),
             pit=put("stat", (0, 0, on, 4), 1.5, "pit"), flat=put("stat", (0, 1, off, 0), 3.0, "flat"), quiet=put("ev", (0, off), 0.0, "flat"), evidence=put("ev", (0, on), np.nan, "evidence"))
    ok("the report refuses records of another launch, freeze, stream or list of emulators, arrays that are not the ones written, and arrays with another design, borrowed laws where the rule does not "
       "fire, intervals out of order or outside the box, a PIT or evidence that is none", all(r.values()), str([k for k, v in r.items() if not v]))
    mf = out / "manifest.json"
    old, r = json.loads(mf.read_text()), {}
    for part, name in (("code", "tools/recall_nine/scores.py"), ("code", "tools/recall_refit/filters.py"), ("code", "calib/**/*.py"), ("code", R.LAUNCHERS[1]), ("data", R.BUNDLE), ("data", "physical_data.csv"),
                       ("specs", R.SPECS[0]), ("specs", R.SPECS[1]), ("versions", "torch"), ("versions", "pandas"), ("design", "limits"), ("design", "network")):
        new = json.dumps({**old, part: {**old[part], name: "0"}}).encode()
        way = "; a library was updated: bring back the versions that manifest.json names, then the same command again" * (part == "versions")
        r[name] = _changed(mf, new, lambda: refused(lambda: go("manifest", "--out", out, "--study"), f"{part} {name}") and refused(lambda: run(last), f"{part} {name}")
                           and refused(lambda: run("report"), "changed since the launch") and all(stops(f).endswith(f"records of two versions are not mixed{way}") for f in (
                               lambda: run(last), lambda: go("manifest", "--out", out, "--study"))))
    r["key"] = _changed(mf, json.dumps({**old, "key": "0" * 64}).encode(), stop("changed since the launch: key"))
    r["jobs"] = _changed(mf, json.dumps({**old, "jobs": old["jobs"][1:]}).encode(), lambda: refused(lambda: go("manifest", "--out", out, "--study"), "different: jobs"))
    ok("an edit of code, data, constants, either specification or either launcher, or another library, stops the jobs that have not started and a later launch; for a library the way back is said", all(
        r.values()), str(r))
    before = mf.stat().st_mtime_ns
    quiet(go, "manifest", "--out", out, "--study")
    ok("... a resumed launch finds its manifest and leaves it", mf.stat().st_mtime_ns == before)
    for name, more in (("tools/recall_nine/scores.py", ""), (R.LAUNCHERS[0], "; a launcher that was only made executable: chmod 644")):
        with patched((R, "uncommitted", lambda root=None, paths=None: [f" M {name}"])):
            ok(f"--study with uncommitted files, {name}: refused at the launch and at every job" + ", with the way back for a launcher that was made executable" * bool(more), all(
                stops(lambda: go(*v, "--out", out, "--study")).endswith(f"equal to HEAD, file modes too):  M {name}{more}") for v in (("manifest",), *(("run", n) for n in others))))
    with patched((R, "unlisted", lambda: ["tools/recall_nine/extra.py"])):
        ok("... a job that has imported a module the manifest does not hold ends without its record", _without(out / f"{last}.json", lambda: refused(lambda: run(last), "not in the manifest: tools/recall_nine/extra.py")
           and not (out / f"{last}.json").exists()))
    ok("... and in another folder than the study's", refused(lambda: go("manifest", "--out", out.parent / "x", "--study"), "writes to") and refused(lambda: run(last, out.parent / "x"), "writes to"))


# ------------------------------------------------------------------------------------------------ the companion as a study
def deliver(csv) -> None:
    """Development panels as a delivery would look: panel ids that are numbers, not in the order of the seeds."""
    with open(dev_panels(), newline="") as f:
        rows = list(csvlib.reader(f))
    i, ids = rows[0].index("panel_id"), dict(DEV1190="12", DEV1191="7", DEV1192="9")
    csv.parent.mkdir(parents=True, exist_ok=True)
    with open(csv, "w", newline="") as f:
        csvlib.writer(f).writerows([rows[0], *([*r[:i], ids[r[i]], *r[i + 1:]] for r in rows[1:])])


def start_line(csv, log, dev: str = "", **env) -> str:
    """The START line that v5.12's own launcher writes for this file: its definitions of a launch (arms, versions, seeds, the list of the jobs) and its two lines, run by bash.
    env: its BRPC_V512_ARMS and BRPC_V512_VERSIONS, a launch of a part; dev: its variable of that name."""
    text = (R.ROOT / "figs/recall/logs/s12_v512_run.sh").read_text()
    lines, has = text.splitlines(), lambda *w: [v for v in lines if v.startswith(w)]
    own, two = has("ARMS=", "VERSIONS=", "SEEDS=", "IDS="), has("sha=$(shasum", 'echo "START ')
    what = [*own, text[text.index("ids_of() {"):text.index('\nif [ "${1:-}" = --one ]; then')], *two]
    r = subprocess.run(["/bin/bash", "-c", "\n".join(what)], cwd=R.ROOT, capture_output=True, text=True, env=dict(
        {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, PANELS=str(csv), LOG=str(log), WORKERS="4", dev=dev or f" frozen recall-v5.12-frozen {'a' * 40}", **env))
    assert len(own) == 4 and len(two) == 2 and r.returncode == 0, r.stderr
    return Path(log).read_text().splitlines()[-1]


def t_companion():
    go = lambda *v: R.main(CO, [str(x) for x in v], more=dict(ready=CO.ready))
    dev_panels()                                           # made before v5.12's constants are exchanged
    with tempfile.TemporaryDirectory() as td, Small(td) as small:
        out, src, csv, log = small.out2, small.out, small.csv, small.log
        man = lambda: go("manifest", "--out", out, "--study")
        steps = [refused(man, "panels.csv is not here")]
        deliver(csv)
        steps.append(refused(man, "has no manifest"))
        PV.freeze()
        steps += [refused(man, "freeze.json is missing"), refused(lambda: go("ready"), "freeze.json is missing")]
        small.frozen()
        steps.append(refused(man, "v5.12 comes first"))
        log.write_text("")
        sha, bad = R.sha256(csv), []
        for dev, words in ((f" DEVELOPMENT seeds 1090 ids 0 out x frozen recall-v5.12-frozen {'a' * 40}", "a development launch"), (f" frozen recall-v5.12-frozen {'b' * 40}", "another commit"),
                           (f" frozen other {'a' * 40}", "another tag"), (" ", "no frozen code")):
            start_line(csv, log, dev)
            bad += [words] * (not refused(man, "v5.12 comes first"))
        other = small.home / "other.csv"
        other.write_text("x")
        line = start_line(csv, log)
        for text, words in ((line.replace(sha, R.sha256(other)), "another file's digest"), (line.replace(str(csv), str(other)), "another file"), ("DONE" + line[5:], "no START line")):
            log.write_text(text + "\n")
            bad += [words] * (not refused(man, "v5.12 comes first"))
        ok("the companion's study: refused without the delivered file, v5.12's manifest of it or v5.21's freeze record, and before v5.12 has started on it; a development launch of v5.12, one of another file, with another "
           "frozen commit or tag, is no start", all(steps) and not bad, f"{steps} {bad}")
        full, words = "R4 R20 P4 P20 E4 E20", "holds no start of its full study (1080 runs, every arm and version)"
        ok("... v5.12's launcher itself writes the START line of the full study: 1,080 runs, six arms, six versions", f" runs 1080 arms {full} versions V0 V15 V20 V25 V30 Vall seeds 1090 1091 1092 workers 4 frozen " in line)
        log.write_text("")
        part = [start_line(csv, log, BRPC_V512_ARMS="R4 R20"), start_line(csv, log, BRPC_V512_VERSIONS="V0 V15"), start_line(csv, log, BRPC_V512_ARMS="R4 R4 R4 R4 R4 R4")]
        steps = [[v.split(" runs ")[1].split()[0] for v in part] == ["360", "360", "1080"], refused(man, words)]
        for old, new in ((full, "R4 R20 P4 P20 E4"), ("V0 V15 V20 V25 V30 Vall", "V0 V15 V20 V25 V30"), ("runs 1080", "runs 1079"), ("runs 1080", "runs 10800")):
            log.write_text(line.replace(old, new) + "\n")
            steps.append(line.count(old) == 1 and refused(man, words))
        ok("... a launch of some of v5.12's arms or versions is no start either, nor a line in which only the number of runs, the arms or the versions are the full study's", all(steps), str(steps))
        log.write_text("\n".join(part) + "\n")
        start_line(csv, log)
        fz = json.loads((src / "freeze.json").read_text())
        r = {}
        for what, (change, words) in _altered(fz).items():
            r[what] = _changed(src / "freeze.json", json.dumps(dict(fz, **change)).encode(), lambda: refused(man, words) and refused(lambda: go("ready"), words))
        for what, change in (("development", dict(development=True)), ("version", dict(version="v5.20 ordinary refits")), ("name", dict(name="manifest"))):
            r[what] = _changed(src / "freeze.json", json.dumps(dict(fz, **change)).encode(), lambda: refused(man, f"is not the freeze record of a study of v5.21 ({what})"))
        r["file"] = _changed(src / "E_9407.npz", _flip(src / "E_9407.npz"), lambda: refused(man, "not as v5.21 froze it: E_9407"))
        r["missing"] = _without(src / "E_9400.npz", lambda: refused(man, "not as v5.21 froze it: E_9400"))
        ok("... refused unless v5.21's freeze record is a study's, with the code, both specifications, the data, the networks and the ensembles as they are now, and every file of E the one it names; "
           "`ready` says the same before the delivery", all(r.values()), str(r))
        asked, words = [], "v5.21's freeze record and E's network files have to be committed as they are here (git add -f "
        with patched((R, "uncommitted", lambda root=None, paths=None: [] if paths is None else (asked.append(list(paths)), [f"not in HEAD: {paths[0]}", f" M {paths[-1]}"])[1])):
            r = [stops(f) for f in (man, lambda: go("ready"))]
        ok("... refused, by `ready` too, unless git holds the freeze record and every file of E as they are here; F's files are not asked for", asked == [
            [f"{src}/{k}" for k in ("freeze.json", *(f"E_{s}.npz" for s in range(9400, 9410)))]] * 2 and all(words in v and v.endswith(f": not in HEAD: {src}/freeze.json;  M {src}/E_9409.npz") for v in r)
            and not out.exists(), f"{asked[:1]} {r}")
        with patched((R, "load", N20.load)):
            r = [stops(f) for f in (man, lambda: go("ready"))]
        with patched((F, "frozen_in", lambda freeze, emu: False)):
            r += [stops(f) for f in (man, lambda: go("ready"))]
        ok("... the launch and `ready` read the network files and ask the guard of the filter jobs: networks without the digest of a file, or that this guard would not admit, are refused there and not in "
           "every job", all("built in memory, not read from a file" in v for v in r[:2]) and all("the filter jobs would refuse these networks" in v for v in r[2:]) and not out.exists(), str(r))
        mp = PV.manifest_path(csv)
        old = json.loads(mp.read_text())
        r = dict(changed=_changed(csv, csv.read_bytes().replace(b"\n", b" \n", 1), lambda: refused(man, "is not the file of its manifest")),
                 kind=_changed(mp, json.dumps(dict(old, kind="development")).encode(), lambda: refused(man, "is development panels, not delivered")),
                 unfrozen=_changed(mp, json.dumps({k: v for k, v in old.items() if k != "frozen_code"}).encode(), lambda: refused(man, "records no frozen code")))
        with patched((PV, "frozen_code", lambda *a: PV._fail("code or emulator artifacts differ from the frozen tag"))):
            r["tag"] = refused(man, "differ from the frozen tag") and refused(lambda: go("ready"), "differ from the frozen tag")
        r["settings"] = all(refused(lambda: go("manifest", "--out", out, "--study", *v), "takes no settings") for v in (("--panels", csv), ("--networks", src), ("--splits", 1)))
        r["folder"] = refused(lambda: go("manifest", "--out", src, "--study"), "writes to")
        ok("... refused with a changed file, one that is not marked delivered, a manifest without v5.12's frozen code or with other code, any setting, another folder", all(r.values()) and not out.exists(), str(r))
        said = _without(src / "F_9400.npz", lambda: quiet(go, "ready"))
        with other_writer():
            got = [N20.load(src / "E_9400.npz", fz["networks"]["E_9400"]["sha256"]).content() != (src / "E_9400.npz").read_bytes()]
            words = stops(lambda: got.append(quiet(go, "ready")))
            ok("... `ready` says the same where the writer of network files gives other bytes than at the fit", words == "" and got == [True, said], f"{words} {got}")
        small.calls.clear()
        said2 = quiet(man)
        m = json.loads((out / "manifest.json").read_text())
        s = m["source"]
        ok("with all of it there: launched, F's files not asked for; 4 streams x 3 panels x the splits, no mode 0, a report; the manifest names the file, its digest and panels, v5.12's tag and commit, v5.21's "
           "freeze record, and beside what is compared the first START line of v5.12's full study", "are those of the freeze record" in said and "the record and E's 10 files are in HEAD, and the filter jobs would admit the networks read from them" in said
           and "that of its tag recall-v5.12-frozen (aaaaaaaaaaaa); library versions: the same" in said and "13 jobs" in said2 and m["jobs"] == [*(f"{p}_s{q}_k{k}" for p in ("P4", "R4", "P20", "R20")
                                                                                                                                                         for q, k in zip(PANELS, (900, 901, 902))), "report"]
           and s["panels"] == dict(file=PV.rel(csv), sha256=sha, kind="delivered", ids={"1190": "7", "1191": "9", "1192": "12"}, manifest=R.sha256(mp), generator=None) and s["v512"] == dict(
               tag="recall-v5.12-frozen", commit="a" * 40) and m["noted"] == dict(v512=log.read_text().splitlines()[-1]) and len(log.read_text().splitlines()) == 4 and s["networks"]["freeze"] == R.sha256(src / "freeze.json") and m["seeds"] == dict(
                   ensembles=[9400, 9405], streams=list(PANELS), splits=[[900], [901], [902]]) and m["development"] is False and small.calls == [("precheck",)])
        run = lambda n, where=out: go("run", n, "--out", where, "--study")
        jobs = CO.jobs("filter", m["seeds"])
        ok("... no report before the filter jobs", refused(lambda: run("report"), "report comes after filter: 12 jobs are not there yet"))
        job = "R20_s1191_k901"
        log_ = log.read_bytes()
        r = {"network": _changed(src / "E_9400.npz", _flip(src / "E_9400.npz"), lambda: refused(lambda: run(job), "not as v5.21 froze it: E_9400")),
             "freeze record": _changed(src / "freeze.json", (src / "freeze.json").read_bytes() + b" ", lambda: refused(lambda: run(job), "changed since the launch: source networks")),
             "panels": _changed(csv, csv.read_bytes() + b"\n", lambda: refused(lambda: run(job), "is not the file of its manifest")),
             "panels' manifest": _changed(mp, mp.read_bytes() + b" ", lambda: refused(lambda: run(job), "changed since the launch: source panels")),
             "v5.12's tag": _with([(PV, "frozen_code", lambda *a: dict(tag="recall-v5.12-frozen", commit="b" * 40))], lambda: refused(lambda: run(job), "changed since the launch: source v512")),
             "v5.21's record in git": _with([(R, "uncommitted", lambda root=None, paths=None: [] if paths is None else [f" M {paths[0]}"])], lambda: refused(lambda: run(job), words)
                                            and refused(lambda: run("report"), words))}
        ok("... every job checks its sources again: a network, the freeze record and its place in git, the panels, their manifest, v5.12's tag and commit", all(r.values()), str(r))
        said, words, before = [], [], (out / "manifest.json").read_bytes()
        for text in (None, b"", line.replace("START ", "START later ").encode() + b"\n" + log_, log_ + b"DONE x\n" + log_):
            log.unlink() if text is None else log.write_bytes(text)
            (out / f"{job}.json").unlink(missing_ok=True)
            words += [stops(lambda: quiet(man)), stops(lambda: said.append(quiet(run, job)))]
        ok("... but not v5.12's log: gone, empty, with another START line before or a resumed launch after it, it stops neither a job nor a resumed launch, and the manifest stays", words == [""] * 8
           and len(said) == 4 and (out / "manifest.json").read_bytes() == before, str(words))
        small.calls.clear()
        said += [quiet(run, n) for n in jobs if n != job]
        ok("... the filter jobs take their streams from the delivered file and no other response", [c for c in small.calls if c[0] in ("panel", "make")] == [
            ("panel", n.split("_")[0], int(n.split("_")[1][1:]), int(n.split("_")[2][1:]), str(csv)) for n in jobs if n != job])
        ok("... whose seeds and splits every other study refuses, as it does v5.12's", all(refused(lambda: S.make("R4", s, k, False), "kept for v5.12") for s, k in ((1190, 910), (1192, 910), (SEED, 901)))
           and refused(lambda: C.check_seed("v514", 1191, False), "is not for this study"))
        recs = {n: json.loads((out / f"{n}.json").read_text()) for n in jobs}
        ok("... their records: A, B's five versions and both ensembles of E on every stream, P20 too, no F; real; the panel's id; v5.21's freeze record", all(
            v["names"] == ["A", *(f"B {k}" for k in S.VERSIONS), "E 9400", "E 9405"] and v["real"] is True and v["freeze"] == s["networks"]["freeze"] and set(v["corrections"]) == set(S.VERSIONS)
            and v["panel"] == {1190: "7", 1191: "9", 1192: "12"}[v["seed"]] for v in recs.values()))
        nets = [N.load(src / f"E_{q}.npz", fz["networks"][f"E_{q}"]["sha256"]) for q in range(9400, 9410)]
        st = cut(ST_MAKE("R20", 1191, 901, csv), 7)
        probs = {v: copy.copy(C.context().prob) for v in S.VERSIONS}
        for v, q in probs.items():
            q.corr_form, q.corr_a = "v57", D5.emu_corr_v512(v, PV.load(csv), 1191, 901, "real")[0]
        a, z = F.record(st, N.Emulators(nets, probs), N.only(fz, (NINE,)))[0], np.load(out / f"{job}.npz")
        ok("... the arrays of a job = its stream filtered once more with v5.21's files and v5.12's corrections, bit for bit; the panel is the file's, by its id", set(z.files) == set(a)
           and all(same(a[k], z[k]) for k in a) and a["fired"].any() and same(ST_MAKE("R20", 1191, 901, csv).batches[0]["y"], _y(csv, "9", ST_MAKE("R20", 1191, 901, csv).batches[0]["rows"])))
        small.calls.clear()
        said.append(quiet(run, "report"))
        ok("... the report compares its conditions with the specification's: 95, two ensembles, no mode 0; what the jobs print names no result", [c for c in small.calls if c[0] == "defects"] == [
            ("defects", 95, 2, False)] and all(v.startswith("companion of v5.12: ") and v.strip().endswith(" s") and len(v.split()) == 6 for v in said))
        _order_of_report(out, run, job)
        _report_guards(out, CO, run, m, ("B",), False, PANELS)
        text = (out / "report.md").read_text()
        ok("... it names the panels, v5.12's tag and start, the networks' freeze record and that the library versions are the same", all(w in text for w in (
            f"sha256 {sha[:12]}", "seed 1190 = panel 7, seed 1191 = panel 9, seed 1192 = panel 12", "tag recall-v5.12-frozen", f"its full study launched before: {m['noted']['v512'].split(' commit ')[0]}\n",
            "library versions at the freeze of the networks: the same", s["networks"]["freeze"][:12], "### Every panel alone", "\n- responses: those of the delivered panels\n")) and "artificial" not in text)
        first = json.loads((out / "report.json").read_text()), {n: dict(np.load(out / f"{n}.npz")) for n in jobs}
        _tampered(out, CO, go, run, m, job, ("P4_s1190_k900", "report"))
        now = dict(R.versions(), numpy="0.0", torch="9.9")
        with patched((R, "versions", lambda: now)), other_writer():
            shutil.rmtree(out)
            said = quiet(go, "ready")
            quiet(man)
            m = json.loads((out / "manifest.json").read_text())
            for n in m["jobs"]:
                quiet(run, n)
            text, then = (out / "report.md").read_text(), json.loads((out / "report.json").read_text())
        ok("library versions that are not those of the freeze, with a writer that gives other bytes for the networks, do not stop the companion; `ready` and the report name the versions", all(
            f"{k} {fz['versions'][k]}, now {now[k]}" in said and f"{k} {fz['versions'][k]} then, {now[k]} now" in text for k in ("numpy", "torch")))
        ok("... every job has the same arrays, bit for bit, and the report the same numbers", all(set(z := dict(np.load(out / f"{n}.npz"))) == set(a) and all(same(a[k], z[k]) for k in a) for n, a in first[1].items())
           and {k: v for k, v in then.items() if k not in ("text", "manifest", "seconds")} == {k: v for k, v in first[0].items() if k not in ("text", "manifest", "seconds")})
    with tempfile.TemporaryDirectory() as td, Small(td, delivery=False) as small:
        dev, out, home = small.home / "dev", small.home / "devc", small.home
        small.frozen(dev, "--ensembles", 9400, "--streams", SEED, "--splits", 1)
        small.frozen()
        given = dict(networks=dev, panels=dev_panels(), splits=1)
        man = lambda where=out, **k: go("manifest", "--out", where, *(str(x) for q, v in dict(given, **k).items() if v is not None for x in (f"--{q}", v)))
        far = home / "far" / "panels.csv"
        PV.generate(far, (7, 8, 9))
        with patched((PV, "DELIVERED", str(home / "x" / "panels.csv")), (PV, "STUDY_SEEDS", PANELS)):
            deliver(home / "x" / "panels.csv")
            PV.write_manifest(home / "x" / "panels.csv", PV.build_manifest(home / "x" / "panels.csv", "delivered", frozen_code=dict(tag="t", commit="c")))
        r = dict(networks=refused(lambda: man(networks=small.out), "may not read networks from"), within=refused(lambda: man(networks=small.out / "x"), "may not read networks from"),
                 study=refused(lambda: _changed(dev / "freeze.json", (small.out / "freeze.json").read_bytes(), man), "is not the freeze record of a development run of v5.21 (development)"),
                 none=refused(lambda: man(networks=home), "freeze.json is missing"), seeds=refused(lambda: man(panels=far), "v5.12's development seeds"),
                 delivered=refused(lambda: man(panels=home / "x" / "panels.csv"), "is delivered panels, not development"),
                 missing=all(refused(lambda: man(**{k: None}), "needs --networks, --panels and --splits") for k in given),
                 splits=all(refused(lambda: man(splits=v), "needs --networks") for v in (0, 11)), folder=all(refused(lambda: man(d), "may not write") for d in (small.out, small.out2 / "x")),
                 code=refused(lambda: _changed(dev / "freeze.json", json.dumps({**(q := json.loads((dev / "freeze.json").read_text())), "code": {**q["code"], "tools/recall_nine/report.py": "0"}}).encode(), man),
                              "not as v5.21 froze it: code tools/recall_nine/report.py"))
        ok("a development launch: refused with the study's networks or freeze record, the delivered panels or panels of other seeds, networks frozen with other code, a setting missing, more than ten splits, "
           "the studies' folders", all(r.values()), str(r))
        quiet(man)
        small.calls.clear()
        quiet(go, "run", "P20_s1192_k920", "--out", out)
        rec = json.loads((out / "P20_s1192_k920.json").read_text())
        ok("... artificial responses from v5.12's generator, split ids from 900; marked in every record; it takes nothing for the study's", rec["development"] is True and rec["real"] is False
           and [c for c in small.calls if c[0] in ("panel", "make")] == [("panel", "P20", 1192, 920, str(dev_panels()))] and R.read_json(out / "manifest.json")["source"]["v512"] == {}
           and refused(lambda: R.read_manifest(CO, out, True), "that of a development folder") and refused(lambda: R.read_manifest(V, out, False), "folder of v521_companion"))
        for n in (*(v for v in CO.jobs("filter", R.read_json(out / "manifest.json")["seeds"]) if v != "P20_s1192_k920"), "report"):
            quiet(go, "run", n, "--out", out)
        text = (out / "report.md").read_text()
        ok("... its report says where its responses come from", "\n- responses: artificial, from v5.12's generator: A's curve + noise with sd 0.1 on A's standardised response; the networks have learned A's curve + "
           "noise\n" in text and "### The training" not in text and "those of the delivered panels" not in text and R.read_json(out / "manifest.json")["noted"] == {})
        ok("... and never a study's panel or split: 1090-1092 and 500-529 are not development's", not {1090, 1091, 1092} & set(CO.DEV_PANELS) and refused(lambda: ST_MAKE("R4", 1190, 505, dev_panels()), "may not use the study"))


ST_MAKE = ST.make


def _y(csv, panel, rows) -> np.ndarray:
    raw = raw_panel(csv, panel)
    return E().y_s(np.array([float(raw[i]["NetRevenue"]) for i in rows]))


def t_physical():
    """A fit job and the freeze in a process of their own: no file of physical rows or panels can be opened from before the training on.  Two processes save the same bytes."""
    code = ("import sys, json\nfrom pathlib import Path\nfrom tools.recall_nine import networks as N, run_v521 as V, runner as R\nfrom tools.recall_refit import networks as N20\nN20.EPOCHS = 2\n"
            "out = Path(sys.argv[1])\nm = dict(seeds=dict(ensembles=[9400], streams=[9500], splits=[[900]]), development=True, key='k', code={}, specs={}, data={}, commit='c', versions={}, given={})\n"
            "(out / 'panels.csv').write_text('x')\nopen('physical_data.csv').close(), open(out / 'panels.csv').close()\nseen, fit, load = [], N.fit, R.load_networks\n\ndef shut():\n    said = []\n"
            "    for f in ('physical_data.csv', out / 'panels.csv'):\n        try:\n            open(f).close()\n            said.append('open')\n        except SystemExit as e:\n"
            "            said.append('shut' if 'no physical row' in str(e) else 'other')\n    return ' '.join(said)\n\n"
            "if sys.argv[2] == 'fit':\n    N.fit = lambda *a: (seen.append(shut()), fit(*a))[1]\n    r = V.fit_job('fit_9400', out, m)\n"
            "    (out / 'fit_9400.json').write_text(json.dumps(dict(r, name='fit_9400', manifest='k', development=True, version=V.VERSION)))\nelse:\n"
            "    R.load_networks = lambda *a: (seen.append(shut()), load(*a))[1]\n    V.freeze_job('freeze', out, m)\nprint(len(seen), sorted(set(seen)), shut())")
    with tempfile.TemporaryDirectory() as td:
        env, got, bytes_ = dict(os.environ, PYTHONPATH=f"{R.ROOT}:{C.ROOT}"), [], []
        for part in ("fit", "fit", "freeze"):
            got.append(subprocess.run([sys.executable, "-W", "ignore", "-c", code, td, part], capture_output=True, text=True, cwd=R.ROOT, env=env))
            bytes_.append([p.read_bytes() for p in sorted(Path(td).glob("[EF]_*.npz"))])
    ok("a fit job cannot open the plant's file or a panel file from before the training to its end, nor the freeze from before it loads a network; two processes save the same ten files", [
        v.stdout.strip() for v in got] == ["10 ['shut shut'] shut shut"] * 2 + ["1 ['shut shut'] shut shut"] and bytes_[0] == bytes_[1] and len(bytes_[0]) == 10, got[0].stdout + got[0].stderr[-600:] + got[2].stderr[-600:])



# ------------------------------------------------------------------------------------------------ committed files and the launchers
GUARDED = ("calib/recall/dim_real.py", *(f"tools/{p}/{f[0]}.py" for p, f in R.MODULES.items()), *R.SPECS, *C.DATA)


def sandbox(root: Path, add: bool = True):
    """A repository with small stand-ins for the guarded files and the launchers in a gitignored figs/; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\n"), *((f, "x") for f in GUARDED)):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    for f in R.LAUNCHERS:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(R.ROOT / f, root / f)
    git("init", "-q")
    git("config", "core.excludesFile", "/dev/null")        # nothing depends on what this machine ignores everywhere
    git("add", "-A")
    git("add", "-f", *(f for f in GUARDED if f.startswith("figs/")), *[*R.LAUNCHERS] * add)
    git("commit", "-q", "-m", "sandbox")
    return git


def t_committed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", R.uncommitted(root)[0].startswith("git status failed"))
        git = sandbox(root, add=False)
        ok("launchers that are not added (figs/ is ignored, git status alone is empty): both named as not in HEAD", git("status", "--porcelain").stdout == "" and R.uncommitted(root) == [
            f"not in HEAD: {f}" for f in R.LAUNCHERS])
        git("add", "-f", *R.LAUNCHERS)
        git("commit", "-q", "-m", "launchers")
        (root / "docs/notes/other.md").write_text("x")
        ok("everything guarded committed: nothing, whatever else is new", R.uncommitted(root) == [])
        for name in (*GUARDED, *R.LAUNCHERS):
            f = root / name
            old, mode, seen = f.read_text(), f.stat().st_mode, []
            f.write_text(old + "# x")
            seen.append(R.uncommitted(root))
            f.unlink()
            seen.append(R.uncommitted(root))
            f.write_text(old)
            f.chmod(mode)
            ok(f"... {name} changed or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in seen) and R.uncommitted(root) == [])
        for f in ("new.py", "x.DS_Store", ".DS_Store.py", ".DS_Store"):
            (root / "tools/recall_nine" / f).write_text("x")
        ok("... new files in the package are named, Finder's .DS_Store alone is left out", sorted(R.uncommitted(root)) == sorted(f"?? tools/recall_nine/{f}" for f in ("new.py", "x.DS_Store", ".DS_Store.py")))
        for f in ("new.py", "x.DS_Store", ".DS_Store.py", ".DS_Store"):
            (root / "tools/recall_nine" / f).unlink()
        f = root / R.LAUNCHERS[0]
        f.chmod(0o755)
        a = R.uncommitted(root)
        f.chmod(0o644)
        ok("... a launcher that was only made executable is named; chmod 644 undoes it", a == [f" M {R.LAUNCHERS[0]}"] and R.uncommitted(root) == [])
        keep, folder = CO.kept(), root / V.DIR
        ok("what git has to hold of v5.21 for the companion: the freeze record and the files of its hundred networks of E", keep == [f"figs/recall/s21/{k}" for k in ("freeze.json", *(f"E_{s}.npz" for s in range(52100, 52200)))])
        folder.mkdir(parents=True)
        for k in (*keep, *(k.replace("/E_", "/F_") for k in keep[1:])):
            (root / k).write_text(f"made up {k}")
        steps = [R.uncommitted(root, keep) == [f"not in HEAD: {k}" for k in keep] and git("status", "--porcelain", "--", "figs").stdout == ""]
        git("add", "-f", *keep)
        steps.append(sorted(R.uncommitted(root, keep)) == sorted([*(f"A  {k}" for k in keep), *(f"not in HEAD: {k}" for k in keep)]))
        git("commit", "-q", "-m", "freeze")
        steps.append(R.uncommitted(root, keep) == [])
        for k in (keep[0], keep[1], keep[-1]):
            f = root / k
            old = f.read_text()
            f.write_text(old + " ")
            steps.append(R.uncommitted(root, keep) == [f" M {k}"])
            git("add", "-f", k)
            steps.append(R.uncommitted(root, keep) == [f"M  {k}"])
            f.unlink()
            steps.append([v[1:] for v in R.uncommitted(root, keep)] == [f"D {k}"])
            f.write_text(old)
            git("add", "-f", k)
            steps.append(R.uncommitted(root, keep) == [])
        (root / keep[1].replace("/E_", "/F_")).write_text("another")
        ok("... not added, added and not committed, committed, then changed, staged, deleted or restored: each is told apart; F's files do not count", all(steps) and R.uncommitted(root, keep) == [], str(steps))
        index, lock = root / ".git/index", root / ".git/index.lock"
        os.utime(root / keep[2], (1, 1))                   # the same file with another time, which git status would note in the index, under its lock
        old = index.stat()
        steps = [R.uncommitted(root, keep) == [] == R.uncommitted(root), (index.stat().st_mtime_ns, index.stat().st_ino) == (old.st_mtime_ns, old.st_ino)]
        lock.write_text("")
        steps.append(R.uncommitted(root, keep) == [])
        lock.unlink()
        git("status")
        ok("... the question neither takes git's lock nor waits for it, so a commit during a launch meets none", all(steps) and index.stat().st_mtime_ns != old.st_mtime_ns, str(steps))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        shutil.copy(R.ROOT / ".gitignore", root / ".gitignore")
        for f in PV.FROZEN_PATHS:
            f = root / (f"{f}/recall/x.py" if f == "calib" else f)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x")
        git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a], capture_output=True, text=True).stdout.strip()
        for v in (("init", "-q"), ("config", "core.excludesFile", "/dev/null"), ("add", "-f", *PV.FROZEN_PATHS, ".gitignore"), ("commit", "-q", "-m", "x"), ("tag", PV.FROZEN_TAG)):
            git(*v)
        now = lambda: _with([(PV, "_fail", lambda s: (_ for _ in ()).throw(SystemExit(s)))], lambda: stops(lambda: PV.frozen_code(root)))
        good, want, got = now(), dict(tag=PV.FROZEN_TAG, commit=git("rev-parse", "HEAD")), []
        for d in ("calib", "calib/recall"):
            (root / d / ".DS_Store").write_text("x")
        with_, status = stops(lambda: got.append(PV.frozen_code(root))), git("status", "--porcelain", "--", "calib")
        (root / "calib/recall/new.py").write_text("x")
        new = now()
        (root / "calib/recall/new.py").unlink()
        text = (root / ".gitignore").read_text()
        (root / ".gitignore").write_text(text.replace(".DS_Store\n", ""))
        ok("Finder's .DS_Store files under calib/ stop neither v5.12's own comparison with its tag nor its launcher's count of uncommitted files, because .gitignore names them; without that line they would, and a "
           "new module does", good == with_ == status == "" and got == [want] and "differ from the frozen tag" in new and "calib/recall/new.py" in new and "calib/.DS_Store" in now(), f"{good} {with_} {new} {now()}")
    for f in R.LAUNCHERS:
        listed = (R.ROOT / f).read_text().split('CODE="')[1].split('"')[0].replace("$SELF", f).split()
        ok(f"{Path(f).name} counts uncommitted files of the same list as the runner", sorted(listed) == sorted(R.COMMITTED))


STUB = """#!/bin/bash
line=$(printf '%s|' "$@"); echo "$line" >> "$STUB_LOG"
out=""; a=("$@"); for ((i = 0; i < $#; i++)); do [ "${a[$i]}" = --out ] && out=${a[$((i + 1))]}; done
case "$5" in
  manifest) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; mkdir -p "$out"; echo x > "$out/manifest.json"; exit 0 ;;
  jobs) case "$6" in fit) for i in 1 2 3 4 5 6 7 8; do echo "fit_$i"; done ;; filter) for p in P4 R4 P20 R20; do for k in 1 2 3; do echo "${p}_s1_k$k"; done; done ;; *) echo "$6" ;; esac; exit 0 ;;
esac
[ "$6" = "$STUB_FAIL" ] && exit 3
sleep 0.02
echo "end|$6" >> "$STUB_LOG"
echo x > "$out/$6.json"
[ "$6" = report ] && [ -z "$STUB_CUT" ] && echo x > "$out/report.md"
exit 0
"""


def t_launcher():
    streams = [f"{p}_s1_k{k}" for p in ("P4", "R4", "P20", "R20") for k in (1, 2, 3)]
    for me, launcher, var, parts, kind in (
            (V, R.LAUNCHERS[0], "BRPC_V521_", [[f"fit_{i}" for i in range(1, 9)], ["freeze"], streams, ["report"]], dict(ENSEMBLES="9400 9405", STREAMS="9500", SPLITS="3")),
            (CO, R.LAUNCHERS[1], "BRPC_V521C_", [streams, ["report"]], dict(NETWORKS="a folder/of networks", PANELS="panels of/a file.csv", SPLITS="3"))):
        every_, stem = [n for p in parts for n in p], Path(launcher).stem
        given = [v for k, w in kind.items() for v in (f"--{k.lower()}", *(w.split() if me is V else [w]))]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            git = sandbox(root)
            (root / ".venv/Scripts").mkdir(parents=True)
            py = root / ".venv/Scripts/python"
            py.write_text(STUB, encoding="utf-8")
            py.chmod(0o755)
            calls = root / "calls"

            def go(fail="", no="", cut="", **env):
                base = dict({k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}, STUB_FAIL=fail, STUB_NO=no, STUB_CUT=cut, STUB_LOG=str(calls))
                return subprocess.run(["/bin/bash", str(root / launcher)], capture_output=True, text=True, env=dict(base, **{f"{var}{k}": v for k, v in env.items()}))
            out, log, mod = root / me.DIR, root / f"figs/recall/logs/{stem}.log", ["-W", "ignore::FutureWarning", "-m", f"tools.recall_nine.{Path(me.__file__).stem}"]
            there, said = (lambda d=None: {p.stem for p in (d or out).glob("*.json")} - {"manifest"}), lambda n0=0: [v.rstrip("|").split("|") for v in calls.read_text().splitlines()[n0:]]
            for fail, stay, left in ((parts[0][2], {*parts[0]} - {parts[0][2]}, f"PART {me.PARTS[1]}"), *[("freeze", {*parts[0]}, "PART filter"), ("R20_s1_k2", {*every_} - {"R20_s1_k2", "report"}, "PART report")] * (me is V)):
                r = go(fail=fail, WORKERS="3")
                ok(f"{stem}: {fail} fails: logged, MISSING, exit code 1; the other jobs of its part are there, no later part starts", r.returncode == 1 and there() == stay and f"DONE {fail} rc=3" in log.read_text()
                   and log.read_text().count("MISSING") == 1 and left not in log.read_text(), r.stderr)
                log.unlink()
            t, n0 = (out / f"{parts[0][0]}.json").stat().st_mtime_ns, len(said())
            r = go()
            text, new = log.read_text(), said(n0)
            ok("... launched again: only what is missing runs, exit code 0; START with commit, 0 uncommitted files, 6 workers by default", r.returncode == 0 and there() == set(every_)
               and (out / f"{parts[0][0]}.json").stat().st_mtime_ns == t and [c[5] for c in new if c[4:5] == ["run"]] == [fail, "report"]
               and f"commit {git('rev-parse', 'HEAD').stdout.strip()} dirty 0 workers 6" in text and "DEVELOPMENT" not in text and text.count("ALLDONE") == 1)
            ok("... every job with --study into the study's folder, the manifest first", new[0] == [*mod, "manifest", "--out", me.DIR, "--study"]
               and all(c == [*mod, "run", c[5], "--out", me.DIR, "--study"] for c in new if c[4:5] == ["run"]))
            rj, rm, seen = out / "report.json", out / "report.md", []
            for less, cut, want in (((rm,), "", (0, ["report"], 0, True)), ((rj,), "", (0, ["report"], 0, True)), ((), "", (0, [], 0, True)), ((rj, rm), "1", (1, ["report"], 1, False)), ((), "1", (1, ["report"], 1, False)),
                                    ((), "", (0, ["report"], 0, True))):
                for f in less:
                    f.unlink()
                n0, before = len(said()), log.read_text()
                r = go(cut=cut)
                seen.append((r.returncode, [c[5] for c in said(n0) if c[4:5] == ["run"]], log.read_text()[len(before):].count("MISSING report"), rj.exists() and rm.exists()) == want)
            text = log.read_text()
            ok("... a report has ended when its record and its text are there: without either the same command makes it again and nothing else; a report cut off between the two is MISSING, exit code 1", all(seen), str(seen))
            dev = root / "dev"
            n0 = len(said())
            (root / "tools/recall_nine/new.py").write_text("x")
            (root / "tools/recall_nine/.DS_Store").write_text("x")
            r = go(**kind, OUT=str(dev), WORKERS="4")
            new = said(n0)
            starts, ends = {c[5]: i for i, c in enumerate(new) if c[4:5] == ["run"]}, {c[1]: i for i, c in enumerate(new) if c[0] == "end"}
            dlog = (dev / f"{stem}.log").read_text()
            ok("a development launch: its settings (paths with blanks too), folder and log, no --study, marked DEVELOPMENT, uncommitted files counted; a part starts after the last job of the part before has "
               "ended", r.returncode == 0 and there(dev) == set(every_) and all(max(ends[n] for n in a) < min(starts[n] for n in b) for a, b in zip(parts, parts[1:]))
               and new[0] == [*mod, "manifest", "--out", str(dev), *given] and not any("--study" in c for c in new) and log.read_text() == text and "dirty 1 workers 4 DEVELOPMENT " + " ".join(
                   f"{k.lower()} {v}" for k, v in kind.items()) in dlog and [v.split()[1] for v in dlog.splitlines() if v.startswith("PART")] == list(me.PARTS), r.stderr + dlog)
            state = lambda: (log.read_text(), sorted(p.name for p in root.iterdir()), sum(c[4:5] == ["run"] for c in said()))
            s0, whole_ = state(), dict(kind, OUT=str(dev))
            bad = [env for env, w in (*(({q: v for q, v in whole_.items() if q != k}, "together") for k in whole_), (dict(OUT=str(root / "dev2")), "together"), (dict(WORKERS="0"), "WORKERS 0"),
                                      (dict(WORKERS="two"), "WORKERS two")) if not (lambda r: r.returncode == 1 and w in r.stderr and "Nothing started" in r.stderr and state() == s0)(go(**env))]
            ok("... with one of its four settings missing, the folder alone, or a number of workers that is none: refused, nothing started", not bad, str(bad))
            r = go(no="1")
            ok("... a refusal of the manifest step (seeds, sources, folder, committed files, constants, other code): its words shown, nothing started", r.returncode == 1 and "manifest said no" in r.stderr
               and "Nothing started" in r.stderr and state() == s0)


def t_smoke():
    """Development launches of the two launchers, made before and named by the environment."""
    for me, var, others, mode0 in ((V, "BRPC_V521_SMOKE", ("F", "B"), True), (CO, "BRPC_V521C_SMOKE", ("B",), False)):
        d = os.environ.get(var)
        if not d:
            print(f"SKIP  t_smoke: set {var} to the folder of a development launch of {Path(R.LAUNCHERS[me is CO]).name}")
            continue
        d, m = Path(d), R.read_manifest(me, d, False)
        rec, words = {n: json.loads((d / f"{n}.json").read_text()) for n in m["jobs"]}, {n: (d / f"{n}.txt").read_text() for n in m["jobs"]}
        ok(f"a development launch of {me.VERSION}: {len(rec)} jobs there, each in a process of its own that imported nothing the manifest does not hold, all on artificial responses", all(
            r["development"] and r["version"] == me.VERSION for r in rec.values()) and not any(rec[n]["real"] for n in me.jobs("filter", m["seeds"])))
        if me is V:
            s = m["seeds"]["ensembles"][-1] + 3
            rows = N20.rows(m["seeds"]["ensembles"][0])
            ok("... two trainings again: the same bytes", all(N.fit(k, s, *rows)[0].content() == (d / f"{x}_{s}.npz").read_bytes() for k, x in ((NINE, "E"), (SIX, "F"))))
        _report_guards(d, me, None, m, others, mode0, () if me is V else m["seeds"]["streams"])
        text = (d / "report.md").read_text()
        ok("... its report is whole, without a number that is none, and says that and how its responses are artificial", whole(text) and text.split("\n")[2].startswith("**DEVELOPMENT RUN")
           and text.count("\n- responses: artificial, ") == 1 and "the plant's" not in text and "simulator rows only" not in text and ("### The training, artificial responses at" in text) == (me is V))
        log = (d / f"{Path(R.LAUNCHERS[me is CO]).stem}.log").read_text().splitlines()
        ok("... the log and the jobs' words hold no number of a result", all(v.split()[0] in ("START", "PART", "DONE", "ALLDONE") for v in log) and all(
            len(v.split()) == 6 and v.startswith(f"{me.VERSION}: ") for v in words.values()))


TESTS = (t_recipe, t_match, t_emulators, t_filter, t_real, t_panels, t_conditions, t_required, t_against, t_aggregate, t_mode0, t_report, t_spec,
         t_seeds, t_code, t_runner, t_companion, t_physical, t_committed, t_launcher, t_smoke)


def main(argv=None) -> int:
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
