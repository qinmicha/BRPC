"""Can the outer check of v5.19, stage 1, pass or fail through noise alone?  A simulation on made-up factories; nothing of the study is run or
changed, no simulator response is read, and it has no role in the study.  Run from the repository root:

    python -m tools.recall_emulator.noise_v519 run --out FOLDER --worlds 9300 9329 [--every 2 --from 0]     one JSON per world, existing ones skipped
    python -m tools.recall_emulator.noise_v519 table --out FOLDER                                            the summary
    python -m tools.recall_emulator.noise_v519 compare --worlds 9290 9291                                   the batched training against learners.py

A WORLD (a number from 9200 on) is a fresh design of 1,600 rows drawn as the real one is (Latin hypercube, rounded), responses of data.artificial with
fresh noise, fresh folds and fresh networks.  Its folds, measures, choice and outer check are the study's own functions (run_v519.outer_folds,
inner_folds, choice.*; theta grid 1 / 20 min instead of 1 / 50, for speed).

THE CANDIDATES HERE HAVE A KNOWN QUALITY.  Candidate 1 is the refitted recipe.  The others are made of three more refits h_1..3 of the same recipe
(other seeds, same rows) and the noise-free truth g of the world, on the common scale:

    f(x, t) = g(x, t) + a(t) [h(x, t) - g(x, t)]

  everywhere       three candidates, h = h_1, h_2, h_3, a(t) = a.  a = 1 is the null case: they are exchangeable with the network, and what passes does
                   so by luck.  With a < 1 every error of the emulator, and so d (up to the noise of the rows), is a times as large as the network's
  above 14 min     the same three with a(t) = 1 up to 14 min, a from 15 min on, linear between: better where the choice looks, merely EQUAL where only the
                   safeguards look
  ensemble         one candidate, h = the mean of h_1..3, a(t) as above 14 min: elsewhere it has the small advantage an average of networks has

THREE DESIGNS of the check, on the same worlds and networks; the specification does not say what the five seeds repeat:
  study        five seeds, each with its own five outer folds; in every outer fold the choice pools five four-fold cross-validations, as the final choice
               on all rows does; one refit.  This is what run_v519 does
  single       the same outer folds and refits, but every choice from one four-fold cross-validation: the procedure judged is a noisier one than the one
               that makes the final choice
  partition    the outer folds of the first seed only; the choice pools five cross-validations; five refits

The extra networks per fit are trained as learners.train_network trains one (same architecture, optimiser, batches, stopping rule), many at a time;
`compare` shows both on the same rows."""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from . import choice as C
from . import data as D
from . import learners as L
from . import run_v519 as RUN

TAG, REPEATS, OTHERS, STEPS, COARSE = 5193, 5, 3, 20, 5   # COARSE: a network is evaluated at every 5th grid point, linear between (as it nearly is)
KINDS = {"everywhere": (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.35), "above 14 min": (0.8, 0.6, 0.5, 0.35), "ensemble": (1.0, 0.8, 0.6, 0.5, 0.35)}
DESIGNS = dict(study=(REPEATS, REPEATS, 1), single=(REPEATS, 1, 1), partition=(1, REPEATS, REPEATS))      # partitions, repeats per choice, refits


def world(w: int) -> D.Rows:
    """The rows of a world."""
    g, n = np.random.default_rng([w, TAG]), D.N_TRAIN
    u = (g.permuted(np.tile(np.arange(n), (6, 1)), axis=1) + g.random((6, n))) / n
    low, wide = np.array([10.0, 50, 1, 1, 50, 1]), np.array([20.0, 100, 2, 2, 100, 29])
    v = np.rint(low + wide * u.T)
    return D.Rows(v[:, :5], v[:, 5], D.artificial(v[:, :5], v[:, 5], w), np.arange(n))


# ------------------------------------------------------------------------------------------------------------ many networks at a time
def train_many(fits: list, seed: list, epochs: int = 200) -> list:
    """[(Z, u), ..] of about equal size, one network each -> [(weights as learners.forward takes them, epochs run), ..]."""
    import torch
    torch.set_num_threads(1)
    g, M = torch.Generator().manual_seed(int(np.random.SeedSequence([TAG, *seed]).generate_state(1)[0])), len(fits)
    cut = [math.ceil(len(u) * L.VAL_SHARE) for _, u in fits]
    parts = [torch.randperm(len(u), generator=g).numpy() for _, u in fits]

    def stack(index):
        n = max(len(i) for i in index)
        Z, U, on = np.zeros((M, n, fits[0][0].shape[1]), np.float32), np.zeros((M, n), np.float32), np.zeros((M, n), bool)
        for m, i in enumerate(index):
            Z[m, :len(i)], U[m, :len(i)], on[m, :len(i)] = fits[m][0][i], fits[m][1][i], True
        return [torch.from_numpy(v) for v in (Z, U, on)]
    tr, va = stack([p[c:] for p, c in zip(parts, cut)]), stack([p[:c] for p, c in zip(parts, cut)])
    P, widths = [], (tr[0].shape[2], *L.HIDDEN, 1)
    for a, b in zip(widths[:-1], widths[1:]):            # PyTorch's default: uniform within 1 / sqrt(inputs), weights and biases
        P += [(2 * torch.rand(M, a, b, generator=g) - 1) / math.sqrt(a), (2 * torch.rand(M, 1, b, generator=g) - 1) / math.sqrt(a)]
    m1, m2, steps = [torch.zeros_like(p) for p in P], [torch.zeros_like(p) for p in P], torch.zeros(M, 1, 1)

    def net(P, h):
        for k in range(0, len(P), 2):
            h = torch.baddbmm(P[k + 1], h, P[k])
            if k < len(P) - 2:
                h = torch.relu(h)
        return h[..., 0]
    best, bad, kept, out, who = torch.full((M,), math.inf), torch.zeros(M, dtype=torch.long), [p.clone() for p in P], [None] * M, np.arange(M)
    for epoch in range(1, epochs + 1):
        Z, U, on = tr
        order = torch.argsort(torch.rand(U.shape, generator=g) + 2.0 * ~on, dim=1)                          # rows that only fill up come last
        for s in range(0, U.shape[1], L.BATCH):
            i = order[:, s:s + L.BATCH]
            ok, x, y = on.gather(1, i), Z.gather(1, i[..., None].expand(-1, -1, Z.shape[2])), U.gather(1, i)
            Q = [p.requires_grad_(True) for p in P]
            loss = (((net(Q, x) - y) ** 2 * ok).sum(1) / ok.sum(1).clamp(min=1)).sum()
            G = torch.autograd.grad(loss, Q)
            with torch.no_grad():
                a = (ok.sum(1) > 0).float()[:, None, None]
                steps += a
                b1, b2 = 1 - 0.9 ** steps.clamp(min=1), 1 - 0.999 ** steps.clamp(min=1)
                for p, q, r, d in zip(P, m1, m2, G):
                    p.requires_grad_(False)
                    p.mul_(1 - a * L.LR * L.DECAY)
                    q.add_(0.1 * a * (d - q))
                    r.add_(0.001 * a * (d * d - r))
                    p.sub_(a * L.LR * (q / b1) / ((r / b2).sqrt() + 1e-8))
        with torch.no_grad():
            v = ((net(P, va[0]) - va[1]) ** 2 * va[2]).sum(1) / va[2].sum(1)
            better = v < best - L.MARGIN
            best, bad = torch.where(better, v, best), torch.where(better, 0, bad + 1)
            for p, q in zip(P, kept):
                q[better] = p[better]
            stop = (bad >= L.PATIENCE) | (epoch == epochs)
            for m in torch.nonzero(stop)[:, 0].tolist():
                out[who[m]] = tuple((kept[k][m].numpy().T.copy(), kept[k + 1][m, 0].numpy().copy()) for k in range(0, len(kept), 2)), epoch
            if stop.any():
                go = ~stop
                if not go.any():
                    break
                who, best, bad, steps = who[go.numpy()], best[go], bad[go], steps[go]
                tr, va, P, m1, m2, kept = ([v_[go] for v_ in vs] for vs in (tr, va, P, m1, m2, kept))
    return out


def prepared(rows: D.Rows) -> tuple:
    """(Z, u, mean, sd, scale) of the recipe on these rows."""
    F, scale = L.features(rows.X, rows.theta)[:, :6], D.Scale.fit(rows.y)
    mean, sd = F.mean(0), F.std(0)
    return (F - mean) / sd, scale.of(rows.y), mean, sd, scale


def curves(weights, mean, sd, scale, common, X, minutes) -> np.ndarray:
    """[n, T] of one network on the common scale."""
    t, T = minutes[::COARSE], len(minutes)
    F = L.features(np.repeat(X, len(t), axis=0), np.tile(t, len(X)))[:, :6]
    v = scale.to(common, L.forward(weights, (F - mean) / sd)).reshape(len(X), len(t))
    k, w = np.divmod(np.arange(T), COARSE)
    k, w = np.minimum(k, len(t) - 2), np.where(k > len(t) - 2, 1.0, w / COARSE)
    return v[:, k] * (1 - w) + v[:, k + 1] * w


# ------------------------------------------------------------------------------------------------------------ one world
def errors(e, rows: D.Rows, common: D.Scale, truth) -> tuple:
    """e = h - g [n, T] at rows a fit has not seen -> (e at the rows' own theta [n]; S1, S2 [30, T]: weighted sums over the rows of a level of (y - g) e
    and e^2)"""
    y, w, level = common.of(rows.y), np.where(D.in_box(rows.X), L.IN_BOX_WEIGHT, 1.0)[:, None], np.searchsorted(D.LEVELS, rows.theta)
    S = np.zeros((2, len(D.LEVELS), e.shape[1]))
    np.add.at(S[0], level, w * (y[:, None] - truth) * e)
    np.add.at(S[1], level, w * e * e)
    return e[np.arange(len(y)), np.rint((rows.theta - 1) * STEPS).astype(int)], *S


def simulate(w: int) -> dict:
    """Every design, kind and factor on the networks of one world."""
    rows, minutes = world(w), C.minutes()
    common, n, T = D.Scale.fit(rows.y), len(rows.y), len(minutes)
    y, box, level = common.of(rows.y), D.in_box(rows.X), np.searchsorted(D.LEVELS, rows.theta)
    g = common.of(D.artificial(np.repeat(rows.X, T, axis=0), np.tile(minutes, n), w, noise=0.0)).reshape(n, T)
    at, S0 = g[np.arange(n), np.rint((rows.theta - 1) * STEPS).astype(int)], np.where(box, L.IN_BOX_WEIGHT, 1.0)[:, None] * (y[:, None] - g) ** 2
    sets = {}                                            # (partition o, repeat r, outer fold k, inner fold or INNER = a refit) -> rows (in, out)
    for o in range(REPEATS):
        outer = RUN.outer_folds(rows, 10 * w + o)
        for k in range(RUN.OUTER):
            inside = np.flatnonzero(outer != k)
            for r in range(REPEATS):
                fold = RUN.inner_folds(rows.take(inside), 10 * w + o, k, r)
                sets.update({(o, r, k, j): (inside[fold != j], inside[fold == j]) for j in range(RUN.INNER)})
                if r == 0 or o == 0:
                    sets[o, r, k, RUN.INNER] = inside, np.flatnonzero(outer == k)
    made = {}
    for refit in (False, True):                          # fits of about 960 and of 1,280 rows apart; every fit has 1 + OTHERS networks
        some = [s for s in sets if (s[3] == RUN.INNER) is refit]
        for part in range(0, len(some), 50):
            now = some[part:part + 50]
            pre = [prepared(rows.take(sets[s][0])) for s in now for _ in range(1 + OTHERS)]
            nets = train_many([p[:2] for p in pre], [w, int(refit), part])
            for m, s in enumerate(now):
                out, q0 = sets[s][1], m * (1 + OTHERS)
                e = [curves(nets[q][0], *pre[q][2:], common, rows.X[out], minutes) - g[out] for q in range(q0, q0 + 1 + OTHERS)]
                v = [errors(x, rows.take(out), common, g[out]) for x in (*e, np.mean(e[1:], axis=0))]
                made[s] = out, *(np.array(a) for a in zip(*v)), np.array([S0[out][level[out] == q].sum(0) for q in range(len(D.LEVELS))])
    rec = dict(world=w, in_box=int(box.sum()), cases=[])
    ratios = lambda c: [v["value"] / v["reference"] for v in c["conditions"]]
    for kind, factor in ((a, f) for a, b in KINDS.items() for f in b):
        who = [0, *range(1, 1 + OTHERS)] if kind != "ensemble" else [0, 1 + OTHERS]
        a = 1.0 + (factor - 1.0) * (np.ones(T) if kind == "everywhere" else np.clip(minutes - 14.0, 0.0, 1.0))
        curve = np.array([np.ones(T), *[a] * (len(who) - 1)])[:, None]
        own = np.array([np.ones(n), *[np.interp(rows.theta, minutes, a)] * (len(who) - 1)])

        def judged(s) -> tuple:                          # rows a fit has not seen, predictions there, squared errors of the curves
            m = made[s]
            return m[0], at[m[0]] + own[:, m[0]] * m[1][who], m[4] - 2.0 * curve * m[2][who] + curve ** 2 * m[3][who]

        def inner(o, r, k) -> dict:                      # the measures of one four-fold cross-validation
            p, total, inside = np.empty((len(who), n)), 0.0, np.concatenate([sets[o, r, k, j][1] for j in range(RUN.INNER)])
            for j in range(RUN.INNER):
                i, p[:, i], q = (lambda v: (v[0], v[1], v[2]))(judged((o, r, k, j)))
                total = total + q
            return C.measures(rows.X[inside], rows.theta[inside], y[inside], p[:, inside], total)
        own_cv = {(o, r, k): inner(o, r, k) for o in range(REPEATS) for r in range(REPEATS) for k in range(RUN.OUTER)}
        for design, (partitions, repeats, refits) in DESIGNS.items():
            picks, pairs, plain = [], [], []
            for o in range(partitions):
                mine = [C.choose(C.pool([own_cv[o, r, k] for r in range(repeats)]))["chosen"] for k in range(RUN.OUTER)]
                picks += mine
                for r in range(refits):
                    pred, total = np.empty((2, 2, n)), np.zeros((2, 2, len(D.LEVELS), T))  # (the procedure, candidate 2) x (it, the network)
                    for k in range(RUN.OUTER):
                        i, p, q = judged((o, r, k, RUN.INNER))
                        for v, c in enumerate((mine[k], 2)):
                            pred[v][:, i], total[v] = p[[c - 1, 0]], total[v] + q[[c - 1, 0]]
                    for v, to in enumerate((pairs, plain)):
                        to.append(C.measures(rows.X, rows.theta, y, pred[v], total[v]))
            check, fixed = C.outer_check(C.pool(pairs)), C.outer_check(C.pool(plain))
            rec["cases"].append(dict(design=design, kind=kind, factor=factor, ratios=ratios(check), ok=[v["ok"] for v in check["conditions"]],
                                     passed=check["passed"], picks=picks, fixed=ratios(fixed), fixed_ok=[v["ok"] for v in fixed["conditions"]],
                                     one=[ratios(C.outer_check(C.pool([v]))) for v in plain], network=[v["reference"] for v in check["conditions"]]))
    return dict(rec, conditions=[v["what"] for v in check["conditions"]])


# ------------------------------------------------------------------------------------------------------------ the three commands
def table(out) -> str:
    recs = [json.loads(f.read_text()) for f in sorted(Path(out).glob("world_*.json"))]
    names, cases = [w.replace("response RMSE, ", "").replace("RMS of ", "") for w in recs[0]["conditions"]], {}
    for r in recs:
        for c in r["cases"]:
            cases.setdefault((c["design"], c["kind"], c["factor"]), []).append(c)
    grid = lambda head, rows: "\n".join("| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows))
    share, null = lambda v: f"{100 * np.mean(v):.0f} %", cases["study", "everywhere", 1.0]
    rows, sd = [], lambda cs, k: np.log([c["fixed"][k] for c in cs]).std(ddof=1)
    for k, w in enumerate(names):
        row = [w]
        for kind in ("everywhere", "ensemble"):
            five, one = cases["study", kind, 1.0], cases["partition", kind, 1.0]
            row += [f"{math.exp(np.median(np.log([c['fixed'][k] for c in five]))):.2f}", f"{sd(five, k):.3f}",
                    share([not c["fixed_ok"][k] for c in five]), f"{sd(one, k):.3f}", share([not c["fixed_ok"][k] for c in one])]
        rows.append(row)
    head = [f"{a}: {b}" for a in ("equal", "ensemble") for b in ("median ratio", "sd of its log", "beyond the limit", "one partition: sd", "beyond")]
    lines = [f"{len(recs)} worlds; rows in the box {min(r['in_box'] for r in recs)}-{max(r['in_box'] for r in recs)}; the network, medians: "
             + "; ".join(f"{w} {np.median([c['network'][k] for c in null]):.3g}" for k, w in enumerate(names)), "",
             "Without any choice: a candidate of equal quality, and an ensemble of three, against the network", grid(["measure", *head], rows), "",
             "The whole procedure"]
    rows = []
    for (design, kind, factor), cs in sorted(cases.items(), key=lambda v: (list(DESIGNS).index(v[0][0]), list(KINDS).index(v[0][1]), -v[0][2])):
        v, ok = np.array([c["ratios"][0] for c in cs]), np.array([c["ok"] for c in cs])
        rows.append([design, kind, f"{factor:g}", f"{np.median(v):.2f}, {np.quantile(v, 0.1):.2f}-{np.quantile(v, 0.9):.2f}", share(ok[:, 0]),
                     share(~ok[:, 1:].all(1)), *(share(~ok[:, k]) for k in range(1, len(names))), share([c["passed"] for c in cs]),
                     share([p == 1 for c in cs for p in c["picks"]])])
    head = ["design", "the others", "factor", "ratio of d over 15-29: median, 10-90 %", "gain holds", "a safeguard fails", *names[1:], "passes",
            "the network chosen"]
    return "\n".join([*lines, grid(head, rows)]) + "\n"


def compare(worlds) -> str:
    """Networks of learners.train_network and of train_many on the same 1,280 rows, judged on the same 320."""
    lines, both = [], {}
    for w in worlds:
        rows, minutes = world(w), C.minutes()
        common, outer = D.Scale.fit(rows.y), RUN.outer_folds(rows, 10 * w)
        for k in range(RUN.OUTER):
            tr, te = rows.take(outer != k), rows.take(outer == k)
            pre, y, box = prepared(tr), common.of(te.y), D.in_box(te.X)
            ours = [L.train_network(pre[0], pre[1], L.seed_of((10 * w, k, 4), m), 200) for m in range(8)]
            sets = dict(one=[(a, b["epochs"]) for a, b in ours], many=train_many([pre[:2]] * 8, [w, 7, k]))
            for name, nets in sets.items():
                for net, epochs in nets:
                    f = curves(net, *pre[2:], common, te.X, minutes)
                    p = f[np.arange(len(y)), np.rint((te.theta - 1) * STEPS).astype(int)]
                    s = np.zeros((1, 30, len(minutes)))
                    np.add.at(s[0], np.searchsorted(D.LEVELS, te.theta), np.where(box, 4.0, 1.0)[:, None] * (y[:, None] - f) ** 2)
                    m = C.pool([C.measures(te.X, te.theta, y, p[None], s)])
                    both.setdefault(name, []).append([epochs, *np.sqrt(m["mse"][0]), C.rms(m["upper"][0], 15), C.rms(m["lower"][0], 14)])
    for name, v in both.items():
        v = np.log(np.array(v, float))
        lines.append(f"{name:5s} {len(v)} networks, geometric means (sd of the log, standard error of its mean) of epochs, RMSE 1-7, 8-14, 15-30, box, "
                     "d upper, d lower: " + "; ".join(f"{math.exp(a):.3g} ({b:.2f}, {b / math.sqrt(len(v)):.3f})"
                                                      for a, b in zip(v.mean(0), v.std(0, ddof=1))))
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "table", "compare"))
    ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, nargs=2, metavar=("FIRST", "LAST"))
    ap.add_argument("--every", type=int, default=1, help="only every n-th of these worlds (several processes)")
    ap.add_argument("--from", type=int, default=0, dest="start")
    a = ap.parse_args(argv)
    if a.cmd != "table" and (not a.worlds or a.worlds[0] < RUN.DEV_FROM):
        RUN.fail(f"--worlds needs numbers from {RUN.DEV_FROM} on")
    if a.cmd != "compare":
        if not a.out or RUN.in_folder(a.out, RUN.HOME):
            RUN.fail(f"--out: a folder outside {RUN.HOME}")
    C.STEPS = STEPS
    if a.cmd == "table":
        print(table(a.out), end="")
    elif a.cmd == "compare":
        print(compare(range(a.worlds[0], a.worlds[1] + 1)), end="")
    else:
        for w in range(a.worlds[0] + a.start, a.worlds[1] + 1, a.every):
            f = Path(a.out) / f"world_{w}.json"
            if not f.is_file():
                t0 = time.perf_counter()
                RUN.write_json(f, simulate(w))
                print(f"world {w}, {time.perf_counter() - t0:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    RUN.no_physical()
    sys.exit(main())
