"""The networks of v5.26 (docs/notes/v526_spec.md, its amendment wins), all trained on data.training(), the emulator's 1,600 simulator rows, by the recipe of learners.train_network.

    INV0, INV10   g(x, y, theta) -> one number, on learners.features(x, theta) and the standardised response y.  The classes are the simulator's 30 whole minutes: the loss of a row at
                  level k is -log(pi_k e^g(k) / sum_j pi_j e^g(j)).  INV10: y + 0.10 e, e new for every row of every minibatch, eight fixed draws for the validation rows; INV0: y as it is
    NAIVE         (W, R, M1, M2, Q, y) -> theta, squared error, by learners.train_network itself
    FWD           recall_nine.networks.fit, v5.21's E with other training seeds: the emulator, theta as an input, the response as the output
A DRAW is five consecutive training seeds, the same for the four kinds; the 160 rows that stop a training are drawn by the seed alone, so they are the same rows for the four.

WHAT AN INVERSE NETWORK GETS at prediction: a row's inputs, its response and candidate values of theta, which the caller takes from a grid or from particles.  It is never told the
row's own theta; in training that value is the class of the loss and no input (the inputs hold all 30 candidates of every row).

    r(theta | row) = e^g(theta) / sum_j pi_j e^g(j)      q / pi, the likelihood ratio of the row; at every theta in [1, 30]: between whole minutes an interpolation learned by the network
    ensemble       = the mean of the five networks' r
    log L(theta)   = (1 / T_N) sum over the batch's N rows of log r(theta | row),   T_N = 1 + (N - 1) rho,   rho 0.15 (INV0), 0 (INV10): empirical tempering, constants of the pilot
SCALES: x and y are A's standardised inputs and response, for the training rows as for the streams (recall_refit.networks.rows, same_transforms); the raw inputs come back as in
recall_nine.networks.Emulators.at.  In the cross-fit the features' means and sds are those of the fold's training rows, and y keeps A's scale: three constants of all 1,600 rows."""
from __future__ import annotations

import contextlib
import math
from typing import Dict, Optional, Sequence

import numpy as np
from scipy.special import logsumexp

from calib.recall import dim_real as D
from tools.recall_emulator import data as DA
from tools.recall_emulator import learners as L
from tools.recall_nine import networks as N9
from tools.recall_refit import networks as RN

INV0, INV10, NAIVE, FWD = "INV0", "INV10", "NAIVE", "FWD"
KINDS, INVERSE = (INV0, INV10, NAIVE, FWD), (INV0, INV10)
NOISE, RHO = {INV0: 0.0, INV10: 0.10}, {INV0: 0.15, INV10: 0.0}
MEMBERS = L.MEMBERS                                      # networks of an ensemble
FIRST = tuple(range(54000, 54025, MEMBERS))              # the first training seeds of the five draws
FOLDS, FOLD_SEED, CROSS = 5, 5260, 54100                 # the cross-fit: folds of data.folds, their seed, the first of its 25 training seeds
LEVELS = DA.LEVELS.astype(float)                         # whole minutes, 1 .. 30
LOW, HIGH = float(LEVELS[0]), float(LEVELS[-1])
PI = np.where((LEVELS == LOW) | (LEVELS == HIGH), 0.5, 1.0) / (len(LEVELS) - 1)            # shares of a uniform law on [1, 30] rounded to minutes
FIXED = 8                                                # draws of the validation rows' noise
BLOCK = 512                                              # rows evaluated at once (recall_compare.emulators.BLOCK)


def fail(msg: str) -> None:
    raise SystemExit(f"recall_inverse: {msg}")


def seeds(first: int) -> tuple:
    return tuple(range(int(first), int(first) + MEMBERS))


def name_of(kind: str, seed: int) -> str:
    """The name of a network's file and of its entry in the freeze record."""
    return f"{kind}_{int(seed)}"


def temper(rho: float, n: int) -> float:
    """T_N (module text)."""
    return 1.0 + (int(n) - 1) * rho


def generator(torch, seed: int, what: int):
    """The noise's own random numbers: 1 of the minibatches, 2 of the validation rows; PyTorch's global ones stay the recipe's."""
    return torch.Generator().manual_seed(int(np.random.SeedSequence([526, int(seed), what]).generate_state(1)[0]))


# ------------------------------------------------------------------------------------------------------------ training
def train(width: int, loss, n: int, seed: int, epochs: int) -> tuple:
    """learners.train_network with another loss: loss(net, rows, training) of a network with `width` inputs on n rows.  With that function's squared error it gives its weights bit for bit (tested)."""
    import torch
    from sklearn.model_selection import train_test_split
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    a, b = (torch.from_numpy(v) for v in train_test_split(np.arange(n), test_size=L.VAL_SHARE, random_state=seed, shuffle=True))
    torch.manual_seed(seed)
    layers, widths = [], (width, *L.HIDDEN, 1)
    for p, q in zip(widths[:-1], widths[1:]):
        layers += [torch.nn.Linear(p, q), torch.nn.ReLU()]
    net = torch.nn.Sequential(*layers[:-1])
    opt = torch.optim.AdamW(net.parameters(), lr=L.LR, weight_decay=L.DECAY)
    best, best_epoch, kept, bad = math.inf, 0, None, 0
    for epoch in range(1, epochs + 1):
        for i in L.epoch_order(torch, len(a)).split(L.BATCH):
            opt.zero_grad()
            loss(net, a[i], True).backward()
            opt.step()
        with torch.no_grad():
            v = loss(net, b, False).item()
        if v < best - L.MARGIN:
            best, best_epoch, bad = v, epoch, 0
            kept = [p.detach().numpy().copy() for p in net.parameters()]
        else:
            bad += 1
        if bad >= L.PATIENCE:
            break
    if kept is None:
        fail("a network's validation loss is not a finite number")
    return tuple(zip(kept[0::2], kept[1::2])), dict(seed=int(seed), epochs=epoch, best_epoch=best_epoch, validation=best, validation_rows=len(b))


def ratio_loss(r: DA.Rows, u, mean, sd, noise: float, seed: int):
    """The loss of INV0 and INV10 (module text).  The inputs hold every candidate minute of every row; the row's own theta is the class alone."""
    import torch
    ten, n, k = (lambda v: torch.from_numpy(np.asarray(v, np.float32))), len(u), len(LEVELS)
    C = ten((L.features(np.repeat(r.X, k, axis=0), np.tile(LEVELS, n)) - mean) / sd).reshape(n, k, -1)
    y, own, share, gen = ten(u), torch.from_numpy(np.searchsorted(LEVELS, r.theta).astype(np.int64)), ten(np.log(PI)), generator(torch, seed, 1)
    fixed = noise * torch.randn(FIXED if noise else 1, n, generator=generator(torch, seed, 2))

    def one(net, i, e):
        z = torch.cat([C[i], (y[i] + e)[:, None, None].expand(-1, k, 1)], 2)
        return torch.nn.functional.cross_entropy(net(z.reshape(-1, z.shape[2])).reshape(-1, k) + share, own[i])

    def loss(net, i, training: bool):
        if training:
            return one(net, i, noise * torch.randn(len(i), generator=gen))
        return torch.stack([one(net, i, e[i]) for e in fixed]).mean()
    return loss


@contextlib.contextmanager
def budget(epochs: Optional[int]):
    """Inside, a training has at most this many epochs; None: the recipe's 200.  Development runs alone have another number."""
    keep = RN.EPOCHS
    RN.EPOCHS = keep if epochs is None else int(epochs)
    try:
        yield RN.EPOCHS
    finally:
        RN.EPOCHS = keep


def fit(kind: str, seed: int, r: DA.Rows, u, epochs: Optional[int] = None) -> tuple:
    """(Net, record of the training) of one network on the rows r and their standardised responses u.  Net.mean, sd: of the nine features (NAIVE: of the first six, theta the sixth)."""
    with budget(epochs) as most:
        if kind == FWD:
            return N9.fit(N9.NINE, int(seed), r, u)
        F = L.features(r.X, r.theta)
        mean, sd = F.mean(0), F.std(0)
        if kind == NAIVE:
            Z = (F[:, :6] - mean[:6]) / sd[:6]
            w, rec = L.train_network(np.column_stack([Z[:, :5], u]), Z[:, 5], int(seed), most)
            return RN.Net(kind, int(seed), w, mean[:6], sd[:6]), rec
        w, rec = train(F.shape[1] + 1, ratio_loss(r, u, mean, sd, NOISE[kind], int(seed)), len(u), int(seed), most)
        return RN.Net(kind, int(seed), w, mean, sd), rec


# ------------------------------------------------------------------------------------------------------------ prediction
def raw(x_s) -> np.ndarray:
    """W, R, M1, M2, Q from A's standardised inputs."""
    e = D.emulator()
    return np.asarray(x_s, float).reshape(-1, 5) * e.xs.scale_ + e.xs.mean_


def five(kind: str, nets: Sequence[RN.Net]) -> list:
    """The networks of one ensemble; stops unless they are five of the kind with consecutive seeds on the same scaling."""
    nets = list(nets)
    if [n.seed for n in nets] != list(seeds(nets[0].seed)) or any(n.kind != kind or not (np.array_equal(n.mean, nets[0].mean) and np.array_equal(n.sd, nets[0].sd)) for n in nets):
        fail(f"these are not the five networks of a draw of {kind}")
    return nets


class Inverse:
    """The ratio of an ensemble of INV0 or INV10 (module text).  X: raw inputs [N, 5]; y: standardised responses [N]; minutes: candidates [T] in [1, 30]."""

    def __init__(self, kind: str, nets: Sequence[RN.Net]):
        self.kind, self.nets, self.rho = kind, five(kind, nets), RHO[kind]

    def g(self, X, y, minutes) -> np.ndarray:
        """[networks, N, T]"""
        X, m = np.asarray(X, float), np.asarray(minutes, float)
        F = L.features(np.repeat(X, len(m), axis=0), np.tile(m, len(X)))
        Z = np.column_stack([(F - self.nets[0].mean) / self.nets[0].sd, np.repeat(np.asarray(y, float), len(m))])
        return np.array([L.forward(n.weights, Z, BLOCK).reshape(len(X), len(m)) for n in self.nets])

    def each(self, X, y, minutes) -> np.ndarray:
        """log r of every network [networks, N, T]"""
        return self.g(X, y, minutes) - logsumexp(self.g(X, y, LEVELS) + np.log(PI), axis=2, keepdims=True)

    def log_ratio(self, X, y, minutes) -> np.ndarray:
        """log r of the ensemble [N, T]"""
        return logsumexp(self.each(X, y, minutes), axis=0) - math.log(len(self.nets))

    def log_lik(self, X, y, minutes) -> np.ndarray:
        """log L of the batch [T]"""
        return self.log_ratio(X, y, minutes).sum(0) / temper(self.rho, len(X))


class Naive:
    """The ensemble of NAIVE."""

    def __init__(self, nets: Sequence[RN.Net]):
        self.nets = five(NAIVE, nets)

    def rows(self, X, y) -> np.ndarray:
        """Minutes [N]: the mean of the five."""
        m, sd = self.nets[0].mean, self.nets[0].sd
        Z = np.column_stack([(np.asarray(X, float) - m[:5]) / sd[:5], np.asarray(y, float)])
        return np.mean([L.forward(n.weights, Z) for n in self.nets], axis=0) * sd[5] + m[5]

    def batch(self, X, y) -> float:
        """The batch's estimate: the mean over its rows, cut to [1, 30]."""
        return float(np.clip(self.rows(X, y).mean(), LOW, HIGH))


class Models:
    """The networks of the draws in the form the arms ask for.  nets {name: Net}; names of draws: 1, 2, .. in the order of their first seeds."""

    def __init__(self, nets: Dict[str, RN.Net], first: Sequence[int] = FIRST):
        want = [name_of(k, s) for f in first for k in KINDS for s in seeds(f)]
        if sorted(nets) != sorted(want):
            fail("not the networks of the design")
        take = lambda k, f: [nets[name_of(k, s)] for s in seeds(f)]
        self.nets, self.draws = dict(nets), {d: int(f) for d, f in enumerate(first, 1)}
        self.inverse = {(k, d): Inverse(k, take(k, f)) for k in INVERSE for d, f in self.draws.items()}
        self.naive = {d: Naive(take(NAIVE, f)) for d, f in self.draws.items()}
        self.forward = N9.Emulators([n for f in first for n in take(FWD, f)])              # names: "A" and "E 54000" ..

    def emulator(self, d: int) -> str:
        """The name of draw d's FWD in recall_nine's Emulators."""
        return f"{N9.LETTER[N9.NINE]} {self.draws[d]}"

    @property
    def digests(self) -> Dict[str, Optional[str]]:
        """{network: the digest of the file it was read from; None: built in memory}"""
        return {k: getattr(n, "digest", None) for k, n in self.nets.items()}


def frozen_in(freeze: Optional[dict], models: Models) -> bool:
    """Is this the freeze record of the study, and does it name exactly these networks by the digests of their files?"""
    f, got = freeze or {}, models.digests
    named = {k: v.get("sha256") for k, v in f["networks"].items()} if isinstance(f.get("networks"), dict) else None
    return f.get("name") == "freeze" and f.get("development") is False and None not in got.values() and named == got
