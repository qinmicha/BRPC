"""The emulators of v5.21 and of v5.12's companion (docs/notes/v521_spec.md and docs/notes/v521_companion_spec.md, both binding).

    A   the file in use, the reference
    B   A plus v5.7's correction, five versions (v5.21: recall_refit.streams.corrections, the companion: streams.corrections); descriptive
    E   primary: ensembles of five networks on v5.19's nine features.  ONE ENSEMBLE = five consecutive training seeds = one emulator, the mean prediction
        of its five networks, named by its first seed ("E 52100").  Its networks are trained by v5.20's own function (recall_refit.networks.fit)
    F   the same groups of training seeds with the first six of the nine inputs alone (W, R, M1, M2, Q, theta), otherwise the same; descriptive

THE INTERFACE is v5.20's Emulators: names, digests, refitted and at(x_s, theta_s) -> {name: [M, N]} on A's standardised response, so v5.20's filter
(recall_refit.filters.record) runs them as it is.  For E it gives recall_refit.networks.Nine's numbers bit for bit.

THE DIGEST OF A NETWORK is that of its FILE: the sha256 of the bytes it was read from (load).  It is never taken from a network that is written once more: another
version of Python or numpy writes other bytes for the same numbers.  Net.content is for writing a file, once, after the training.  A network that was built in memory has
no digest, and with one of them the filter's guard (recall_refit.filters.frozen_in) refuses every stream with responses of the plant, whatever a freeze record says.

F'S MATCH WITH E, network by network of the same training seed.  v5.19's train_network has one number for three things:
    the 160 validation rows   depend on the number alone: the same for both
    the initial weights       PyTorch's default for the layer's inputs, drawn first: six inputs instead of nine cannot give the same ones
    the order of the batches  drawn from the SAME generator afterwards.  A first layer of six inputs has taken 3 x 128 numbers fewer from it, so with nothing
                              but the same number F would see other batches than E.  batches() sets the generator, when the first epoch of F begins, to where
                              E's training has it: from there on every epoch has E's order.  F's initial weights stay the ones its training seed gives
    budget and precision      the same function: at most 200 epochs, the same stopping rule; both evaluated by learners.forward in double precision
fit keeps a digest of every epoch's order; unmatched compares F's with E's, for as many epochs as both have."""
from __future__ import annotations

import contextlib
import hashlib
from typing import Dict, List, Optional, Sequence

import numpy as np

from calib.recall import dim_real as R
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_refit import networks as N
from tools.recall_refit.networks import Net

NINE, SIX = N.NINE, "six"                                # the kinds of networks
LETTER = {NINE: "E", SIX: "F"}
WIDTH = {NINE: 9, SIX: 6}                                # inputs: the first ones of learners.features
MEMBERS = L.MEMBERS                                      # networks of an ensemble


def fail(msg: str) -> None:
    raise SystemExit(f"recall_nine: {msg}")


def groups(seeds: Sequence[int]) -> Dict[int, tuple]:
    """{first training seed: the five} of training seeds in consecutive groups of five.  Stops if a seed is there twice or five are not in a row."""
    seeds = [int(s) for s in seeds]
    if len(set(seeds)) != len(seeds):
        fail(f"a training seed twice: {', '.join(map(str, sorted({s for s in seeds if seeds.count(s) > 1})))}")
    five = [tuple(seeds[i:i + MEMBERS]) for i in range(0, len(seeds), MEMBERS)]
    bad = [v for v in five if v != tuple(range(v[0], v[0] + MEMBERS))]
    if bad:
        fail(f"no ensemble of {MEMBERS} consecutive training seeds: {', '.join(map(str, bad[0]))}")
    return {v[0]: v for v in five}


def name_of(kind: str, seed: int) -> str:
    """The name of a network's file and of its entry in the freeze record: E_52100."""
    return f"{LETTER[kind]}_{int(seed)}"


class Loaded(Net):
    """A network that was read from a file; digest = the sha256 of the bytes that were read.  What is made of it (_replace) is no file's any more and has none."""
    digest = None


def load(path, sha256: str) -> Loaded:
    """recall_refit.networks.load: the file, read once, whose bytes must have this digest.  Its arrays are closed for writing, so the digest stays that of what is evaluated."""
    n = Loaded(*N.load(path, sha256))
    n.digest = sha256
    for v in (*(v for layer in n.weights for v in layer), n.mean, n.sd):
        v.setflags(write=False)
    return n


# ------------------------------------------------------------------------------------------------------------ training
@contextlib.contextmanager
def batches(kind: str, seed: int):
    """Inside, a training of this kind and seed takes the rows of every epoch in the order E's training with this seed has (module text).  Gives the list
    of the orders taken, by digest."""
    real, seen = L.epoch_order, []

    def order(torch, n: int):
        if kind == SIX and not seen:
            torch.manual_seed(int(seed))
            for p, q in zip((WIDTH[NINE], *L.HIDDEN), (*L.HIDDEN, 1)):
                torch.nn.Linear(p, q)                    # draws the weights E's network begins with; they are not used
        i = real(torch, n)
        seen.append(hashlib.sha256(i.numpy().tobytes()).hexdigest()[:12])
        return i
    L.epoch_order = order
    try:
        yield seen
    finally:
        L.epoch_order = real


def fit(kind: str, seed: int, r: DA.Rows, u) -> tuple:
    """(Net, record of the training) of one network on the rows and their standardised responses."""
    with batches(kind, seed) as orders:
        if kind == NINE:
            net, rec = N.fit(NINE, seed, r, u)
        else:
            F, k = L.features(r.X, r.theta), WIDTH[kind]
            mean, sd = F.mean(0), F.std(0)
            w, rec = L.train_network(((F - mean) / sd)[:, :k], u, int(seed), N.EPOCHS)
            net, rec = Net(kind, int(seed), w, mean[:k], sd[:k]), dict(rec, split=int(seed))
    return net, dict(rec, orders=orders)


def unmatched(e: dict, f: dict) -> List[str]:
    """In what the training of F (its record f) differs from that of E with the same seed (e), of what has to be the same (module text)."""
    n = min(len(e["orders"]), len(f["orders"]))
    return [k for k in ("seed", "split", "validation_rows") if e[k] != f[k]] + ["order of the batches"] * (not n or e["orders"][:n] != f["orders"][:n])


# ------------------------------------------------------------------------------------------------------------ emulators
class Emulators:
    """What a filter job evaluates: A, B's versions (corrections {version: PlantProblem that holds the version's a}) and the ensembles of the networks given.
    The networks alone say which ensemble is which: every five consecutive training seeds of a kind (groups)."""

    def __init__(self, networks: Sequence[Net] = (), corrections: Optional[dict] = None):
        names = [name_of(n.kind, n.seed) for n in networks]
        twice = sorted({k for k in names if names.count(k) > 1})
        if twice:
            fail(f"a network twice, so its digest would stand for two: {', '.join(twice)}")
        self.b, self.sets = dict(corrections or {}), {}
        for kind, letter in LETTER.items():
            mine = {n.seed: n for n in networks if n.kind == kind}
            self.sets.update({f"{letter} {first}": [mine[s] for s in five] for first, five in groups(mine).items()})
        if networks:
            a = max(networks, key=lambda n: len(n.mean))
            self.mean, self.sd = a.mean, a.sd
            if any(len(n.mean) != WIDTH[n.kind] or not (np.array_equal(n.mean, a.mean[:len(n.mean)]) and np.array_equal(n.sd, a.sd[:len(n.sd)])) for n in networks):
                fail("the networks are not all on the same features")
        self.networks = dict(zip(names, networks))
        self.names = ["A", *(f"B {v}" for v in self.b), *self.sets]

    @property
    def refitted(self) -> bool:
        return bool(self.sets)

    @property
    def digests(self) -> Dict[str, str]:
        """{network: the digest of its file}, what the filter's guard compares with the freeze record.  Stops if one of them was not read from a file (module text)."""
        none = [k for k, n in self.networks.items() if getattr(n, "digest", None) is None]
        if none:
            fail(f"built in memory, not read from a file, so no freeze record can name them: {', '.join(none[:4])}" + " ..." * (len(none) > 4))
        return {k: n.digest for k, n in self.networks.items()}

    def at(self, x_s, theta_s) -> Dict[str, np.ndarray]:
        """{name: [M, N]}, x_s and theta_s standardised by A.  All ensembles share the features of the raw inputs (as in recall_refit.networks.Nine)."""
        e = R.emulator()
        out = {"A": e.y_sim(x_s, theta_s)}
        out.update({f"B {v}": out["A"] + p.corr(theta_s)[:, None] for v, p in self.b.items()})
        if self.sets:
            X = np.asarray(x_s, float).reshape(-1, 5) * e.xs.scale_ + e.xs.mean_
            t = np.clip(np.asarray(theta_s, float).reshape(-1) * e.theta_sd + e.theta_mu, DA.LEVELS[0], DA.LEVELS[-1])      # rounding at the ends
            Z = (L.features(np.tile(X, (len(t), 1)), np.repeat(t, len(X)))[:, :len(self.mean)] - self.mean) / self.sd
            Z = {k: Z[:, :k].copy() for k in {len(n.mean) for five in self.sets.values() for n in five}}
            for name, five in self.sets.items():
                out[name] = np.mean([L.forward(n.weights, Z[len(n.mean)]) for n in five], axis=0).reshape(len(t), len(X))
        return out


def only(freeze: Optional[dict], kinds: Sequence[str]) -> dict:
    """The freeze record with the networks of these kinds alone: what the filter's guard (recall_refit.filters.frozen_in) compares, by name and digest, with
    all networks that are loaded."""
    f = dict(freeze or {})
    if isinstance(f.get("networks"), dict):
        f["networks"] = {k: v for k, v in f["networks"].items() if v.get("kind") in kinds}
    return f
