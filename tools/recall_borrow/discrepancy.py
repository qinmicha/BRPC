"""The forecasts of v5.29 (docs/notes/v529_spec.md, "Method", 4-6, and "Arms"), one batch ahead, from the laws of v5.28's filter (laws.py) and v5.25's discrepancy (recall_memory.kernel).

After batch t, for the inputs x* of batch t + 1.  b: a birth batch with more than BIRTH of the posterior mass (these masses rescaled to 1: W_b); f_b = the emulator's mean over the law of theta given b;
D = the rows of the batches b .. t, for the store k with its rows before them; C = c(X_D, X_D) + rho I

    mu(b, k) = f_b(x*) + c(x*, X_D) C^-1 (y_D - f_b(X_D))                k = none ("new"): D = the regime's own rows alone
    recall   sum_b W_b [ P(new | b) mu(b, none) + sum_k P(k | b) mu(b, k) ]              P: laws.returned; a store with SMALL or less counts as "new"
    own      sum_b W_b mu(b, none)                    simulator   sum_b W_b f_b(x*)
    shifted  recall with the rows of the next store in the place of k's (the last one's: the first's), the probabilities unchanged: the control
mu is v5.25's point forecast: there the mean over the particles of f(x*, theta) + a'(y_D - f(X_D, theta)), which is linear in f.  The scale tau^2 is a factor of the whole law and does not enter.
A MODULAR forecast: theta (inside f_b) and the store (P(k | b)) are averaged separately given b, and the discrepancy changes neither; their dependence is lost, so this is not the exact Bayesian predictive mean.
A forecast reads the responses of batches up to t and the inputs of t + 1; no level, boundary or label.  THE REPEATED OBSERVATION (rows COPIES, equal in inputs and response) counts once in what is borrowed: a copy whose
twin is an own row or a row to forecast is dropped, and of two in the history the earlier stays (history).  Own rows stay as they came: the paper's code sees them too.
told (reference, reads the truth): the rows of the true segment so far and those of all earlier segments of its true level, with the filter's whole law of theta."""
from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np
from scipy.linalg import cho_factor, cho_solve

from tools.recall_memory import kernel as K
from tools.recall_memory import streams as MS

from . import fail, laws

BIRTH, SMALL = 0.01, 0.001
ARMS = ("recall", "own", "simulator", "shifted")


def gp(x: np.ndarray, D: np.ndarray, residual: np.ndarray, new: np.ndarray, k: K.Kernel) -> np.ndarray:
    """c(x*, X_D) C^-1 r."""
    C = K.c(x[D], x[D], k)
    C[np.diag_indices(len(D))] += k.rho
    return K.c(x[new], x[D], k) @ cho_solve(cho_factor(C, lower=True, overwrite_a=True), residual)


def history(held: np.ndarray, own: np.ndarray, new: np.ndarray) -> np.ndarray:
    """The borrowed rows, in stream order, with the repeated observation at most once in them and in none if its twin is near (module text)."""
    held = MS.without_copies(held, own, new)
    twice = np.flatnonzero(np.isin(held, MS.COPIES))
    return np.delete(held, twice[1:])


def mixture(kept: laws.Kept, table: np.ndarray, x: np.ndarray, y: np.ndarray, rows: Sequence[np.ndarray], t: int, new: np.ndarray, k: K.Kernel) -> Dict[str, np.ndarray]:
    """{arm: forecast of the rows `new`} after batch t, standardised.  table [points, rows of the plant]: the emulator."""
    mass = {b: float(v.sum()) for b, v in kept.births[t].items()}
    births = [b for b, v in mass.items() if v > BIRTH]
    if not births:
        fail(f"batch {t}: no birth batch has more than {BIRTH} of the mass")
    total, out = sum(mass[b] for b in births), {a: np.zeros(len(new)) for a in ARMS}
    for b in births:
        W, law = mass[b] / total, kept.births[t][b]
        f = law / law.sum() @ table
        own, r, memo = np.concatenate(rows[b:t + 1]), y - f, {}

        def mu(store):
            if store not in memo:
                D = own
                if store is not None:
                    if any(last >= b for _, last in kept.stores[store].regimes):
                        fail("a store holds rows of the running regime")
                    held = np.concatenate([rows[s] for first, last in kept.stores[store].regimes for s in range(first, last + 1)])
                    D = np.concatenate([history(held, own, new), own])
                if len({*D.tolist(), *new.tolist()}) != len(D) + len(new):
                    fail("a row is used twice in one forecast")
                memo[store] = f[new] + gp(x, D, r[D], new, k)
            return memo[store]
        back = {i: p for i, p in laws.returned(kept, b, law).items() if p > SMALL}
        served = kept.served[b]
        follows = dict(zip(served, served[1:] + served[:1]))
        out["simulator"] += W * f[new]
        out["own"] += W * mu(None)
        for arm, of in (("recall", lambda i: i), ("shifted", follows.get)):
            rest = 1.0 - sum(back.values())
            out[arm] += W * (rest * mu(None) if back else mu(None))
            for i, p in back.items():
                out[arm] += W * p * mu(of(i))
    return out


def forecasts(kept: laws.Kept, table: np.ndarray, x: np.ndarray, y: np.ndarray, rows: List[np.ndarray], k: K.Kernel) -> Dict[str, np.ndarray]:
    """{arm: forecasts of the rows of the batches 1 .. T - 1 in stream order}, standardised."""
    got = [mixture(kept, table, x, y, rows, t, rows[t + 1], k) for t in range(len(rows) - 1)]
    return {a: np.concatenate([g[a] for g in got]) for a in ARMS}


def told(kept: laws.Kept, table: np.ndarray, x: np.ndarray, y: np.ndarray, rows: List[np.ndarray], segments: Sequence[dict], k: K.Kernel) -> np.ndarray:
    """The reference that is told boundaries and levels (module text)."""
    out = []
    for i, s in enumerate(segments):
        before = [rows[q] for v in segments[:i] if v["reg"] == s["reg"] for q in range(v["tau"], v["tau"] + v["len"])]
        for t in range(s["tau"], min(s["tau"] + s["len"], len(rows) - 1)):
            law = sum(kept.births[t].values())
            f, own, new = law / law.sum() @ table, np.concatenate(rows[s["tau"]:t + 1]), rows[t + 1]
            D = np.concatenate([history(np.concatenate(before), own, new), own]) if before else own
            out.append(f[new] + gp(x, D, (y - f)[D], new, k))
    return np.concatenate(out)


def facts(kept: laws.Kept, segments: Sequence[dict]) -> dict:
    """What the filter knew, against the truth; for the report alone.  Per batch: posterior mass of the true birth batch, of a store of the true level (most of its batches), of another one, of "new"; per
    store: the share of its batches that are of its commonest level."""
    level = np.concatenate([[s["reg"]] * s["len"] for s in segments])
    start = np.concatenate([[s["tau"]] * s["len"] for s in segments])
    of = [np.bincount(np.concatenate([level[a:z + 1] for a, z in s.regimes])) for s in kept.stores]
    out = dict(birth=[], right=[], wrong=[], new=[])
    for t, births in enumerate(kept.births):
        total = sum(float(v.sum()) for v in births.values())
        right = wrong = 0.0
        for b, law in births.items():
            for i, p in laws.returned(kept, b, law).items():
                share = p * float(law.sum()) / total
                right, wrong = (right + share, wrong) if of[i].argmax() == level[t] else (right, wrong + share)
        own = births.get(int(start[t]))
        for name, v in zip(out, (0.0 if own is None else float(own.sum()) / total, right, wrong, 1.0 - right - wrong)):
            out[name].append(v)
    return dict(out, purity=[float(c.max() / c.sum()) for c in of])
