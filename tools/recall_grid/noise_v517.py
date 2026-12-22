"""Could a reading of v5.17 fail through noise alone?  Estimated from development records before the study (v5.16's first precondition failed that
way).  Run from the repository root:

    python -m tools.recall_grid.noise_v517 FILE.json [FILE.json ...] [--sims 4000]

Files: records of gen_v517.record for the fresh parts on development seeds (a development launch's four_s*.json and drift_s*.json, or partial
records with some of the arms; files of one part and seed are merged).  Study seeds are refused.
What it must not tell: how the grid compares with the particle arms in accuracy.  So nothing signed about them is computed for printing: every
difference is centred over the development seeds and every ratio is rescaled to a stated hypothetical value before it is used, and only the
scatter that is left is printed.
How: a simulated study = 24 development seeds drawn with replacement with all their scores (paired), and for every seed and particle arm the mean
of 4 repetitions drawn with replacement from its own.  The particles' noise so enters twice, through the seeds and through the repetitions: on
the safe side, and a rare repetition that went astray gets its chance to appear.  Chance of a failure = share of the simulated studies.
  reading 1  grid against grid, so its values may be shown.  Vetoes: how often the two grids' evidence straddles the cut, from the density of the
             evidence at the cut and the difference between the grids there.
  reading 2  true boundaries, if the grid is exactly as accurate as the standard filter is on average (difference 0), and if it is worse by 0.005.
  reading 3  mean ratio and upper end of its interval, if every family's true ratio is the stated one.  Best arm, a minimum over six noisy
             means, under two assumptions about the true RMSE:
               limit   the grid has that of the filter with 4,096 particles, whose limit it is, and every particle arm its own as the
                       development seeds give it, with the uncertainty of that estimate (particles against particles only; not printed);
               equal   the grid and all six arms have the same (the worst case for a minimum).
             Beside each: the same with the grid 1 % worse.
Reading 4 has no part here: the spread of the ratio over the repeats is in the summary."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, Sequence

import numpy as np

from tools.recall_const import arms as A16
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore.common import table

from . import gen_v517 as G
from . import run_v517 as RUN
from . import summarize_v517 as Z

N = len(G.SEEDS)                                 # stream seeds of the study
RATIOS = (0.88, 0.90, 0.92, 0.93, 0.94, 0.95)
pc = lambda v: "-" if not np.isfinite(v) else f"{100 * v:.1f} %"


def merged(files: Sequence) -> Dict[tuple, Z.Cells]:
    """{(part, seed): Cells} of the files (module text)."""
    recs = {}
    for f in files:
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        if r.get("study") != G.STUDY or r.get("part") not in ("four", "drift"):
            continue
        RUN.check_run((r["part"], r["seed"], None), False)
        old = recs.setdefault((r["part"], r["seed"]), r)
        if old["queries"]["theta"] != r["queries"]["theta"] or old["queries"]["fired"] != r["queries"]["fired"]:
            C.fail(f"{f}: not the stream of the other records of its seed")
        old["grid"].update(r["grid"])
        old["pf"].update(r["pf"])
    return {k: Z.Cells(r) for k, r in recs.items()}


def numbers(X: Dict[tuple, Z.Cells], arms: Sequence[str]) -> tuple:
    """(seeds that have all these arms in both parts, {(setting, law, score, arm): [seeds, repetitions]})."""
    seeds = sorted({s for p, s in X if all((q, s) in X and set(arms) <= set(X[q, s].use) for q in ("four", "drift"))})
    v = {}
    for f in Z.FRESH:
        z = [X[f[0], s].score(f[1]) for s in seeds]
        v.update({(f, law, k, a): np.array([x[a, law, k] for x in z]) for law in Z.LAWS for k in Z.SCORES for a in arms})
    return seeds, v


class Draw:
    """Simulated studies (module text)."""

    def __init__(self, seeds: int, sims: int, r):
        self.r, self.pick = r, r.integers(seeds, size=(sims, N))

    def __call__(self, x: np.ndarray) -> np.ndarray:
        """[studies, 24]: the scores x [seeds, repetitions] of the drawn seeds, each the mean of 4 repetitions drawn from its own."""
        if x.shape[1] == 1:
            return x[self.pick, 0]
        return x[self.pick[..., None], self.r.integers(x.shape[1], size=(*self.pick.shape, G.REPS))].mean(2)


def straddle(X: Dict[tuple, Z.Cells], width: float = 0.25) -> dict:
    """Vetoes the two grids decide differently: seen, and expected in a study (module text)."""
    a, b, n = [], [], 0
    for (p, _), R in X.items():
        if p == "four" and {Z.CAND, Z.REF} <= set(R.use):
            m = R.q["fired"].astype(bool) & (R.q["n"] <= C.M_WIN)
            a, b, n = [*a, *R.aux[Z.CAND, "ev"][0, m]], [*b, *R.aux[Z.REF, "ev"][0, m]], n + 1
    a, b = np.array(a), np.array(b)
    d, near = np.abs(a - b), np.abs(b - A16.CUT) < width
    density = near.mean() / (2 * width)
    return dict(queries=len(a), seeds=n, differ=int(((a > A16.CUT) != (b > A16.CUT)).sum()), largest=float(d.max()),
                expected=float(density * d[near].mean() * len(a) / n * N) if near.any() else 0.0)


def reading2(v: dict, draw: Draw) -> list:
    """Rows: law, score, standard error of the study's difference, of it from the particles, chance of a failure at a true difference of 0 and 0.005;
    the last row: any of the eight."""
    rows, fails = [], {0.0: [], 0.005: []}
    for law in Z.LAWS:
        for k in Z.SCORES:
            g, p = v[Z.TRUE, law, k, Z.CAND], v[Z.TRUE, law, k, Z.STANDARD]
            x = (draw(g - g.mean()) - draw(p - p.mean())).mean(1)
            lim = Z.LIMITS["coverage" if k == "coverage" else "worse"]
            for true, z in fails.items():
                z.append(x + true > lim + M.TOL)
            mc = math.sqrt(p.var(1, ddof=1).mean() / G.REPS / N)
            rows.append([law, k, f"{x.std():.5f}", f"{mc:.5f}"] + [pc(z[-1].mean()) for z in fails.values()])
    return rows + [["any", "", "", ""] + [pc(np.any(z, axis=0).mean()) for z in fails.values()]]


def reading3(v: dict, law: str, draw: Draw, W: np.ndarray, ratios: Sequence[float] = RATIOS) -> tuple:
    """(standard error of the mean ratio relative to it, rows: true ratio, chance that the point value fails, that the upper end fails, that
    either does)."""
    x = {a: [v[f, law, "rmse", a] for f in Z.FAMILIES] for a in (Z.CAND, Z.STANDARD)}
    p_ = np.array([draw(p) for p in x[Z.STANDARD]])                              # [families, studies, 24]
    g_ = np.array([draw(g * (p.mean() / g.mean())) for g, p in zip(x[Z.CAND], x[Z.STANDARD])])         # every family's ratio of means = 1
    T = (g_.sum(2) / p_.sum(2)).mean(0)
    upper = np.array([np.quantile(((g_[:, i] @ W.T) / (p_[:, i] @ W.T)).mean(0), 0.975) for i in range(T.size)])
    rows = []
    for rho in ratios:                           # both scale with the common true ratio
        a, b = rho * T > Z.LIMITS["ratio"] + M.TOL, ~(rho * upper < Z.LIMITS["upper"] - M.TOL)
        rows.append([f"{rho:.2f}", pc(a.mean()), pc(b.mean()), pc((a | b).mean())])
    return float(T.std()), rows


LIMIT = "pf4096"                                 # the particle arm nearest to the exact filter


def best(v: dict, law: str, draw: Draw) -> list:
    """Rows per family: the chances that the grid is above 1.02 times the best particle arm (module text): limit, limit and 1 % worse, equal, equal
    and 1 % worse; the standard errors of the grid's ratio to each arm (all brought to the same mean)."""
    rows, cases = [], [(own, worse) for own in (True, False) for worse in (1.0, 1.01)]
    fails = {c: [] for c in cases}
    for f in Z.FAMILIES:
        x = {a: v[f, law, "rmse", a] for a in (Z.CAND, *Z.PARTICLES)}
        rel = {a: draw(z / z.mean()).mean(1) for a, z in x.items()}
        again = Draw(len(x[LIMIT]), len(draw.pick), draw.r)                      # the development estimate of an arm's level, drawn anew
        level = {a: x[a].mean() / x[LIMIT].mean() * again(x[a] / x[a].mean()).mean(1) for a in Z.PARTICLES}
        for own, worse in cases:
            low = np.min([rel[a] * (level[a] if own else 1.0) for a in Z.PARTICLES], axis=0)
            fails[own, worse].append(rel[Z.CAND] * worse * (level[LIMIT] if own else 1.0) / low > Z.LIMITS["best"] + M.TOL)
        rows.append([law, Z.skey(f), *(pc(fails[c][-1].mean()) for c in cases),
                     " ".join(f"{(rel[Z.CAND] / rel[a]).std():.4f}" for a in Z.PARTICLES)])
    return rows + [[law, "any family", *(pc(np.any(fails[c], axis=0).mean()) for c in cases), ""]]


def report(X: Dict[tuple, Z.Cells], sims: int) -> str:
    md, r = ["# v5.17: could a reading fail through noise alone?", ""], np.random.default_rng([517, 0])
    grids = {k: R for k, R in X.items() if {Z.CAND, Z.REF} <= set(R.use)}
    if grids:
        n, s = Z.numerics(grids, Z.FRESH), straddle(grids)
        md += [f"## Reading 1 ({s['seeds']} development seeds; limits {Z.LIMITS['mean']}, {Z.LIMITS['ends']}, {Z.LIMITS['vetoes']})"]
        md += table(["law", "batches", "means: RMS, min", "interval ends: 99 %, min"],
                    [[law, str(n[law]["batches"]), f"{n[law]['rms']:.6f}", f"{n[law]['ends']:.5f}"] for law in Z.LAWS])
        md += [f"Vetoes decided differently: {s['differ']} of {s['queries']}; largest difference of the log evidence ratio {s['largest']:.1e}; "
               f"expected number in a study {s['expected']:.4f}.", ""]
    seeds, v = numbers(X, (Z.CAND, Z.STANDARD))
    if len(seeds) > 2:
        W = r.multinomial(N, np.full(N, 1.0 / N), size=400).astype(float)
        md += [f"## Reading 2 ({len(seeds)} development seeds, {sims} simulated studies of {N})"]
        md += table(["law", "score", "standard error, min", "of it the particles'", "fails if the true difference is 0", "if it is 0.005"],
                    reading2(v, Draw(len(seeds), sims, r)))
        md += ["## Reading 3: mean ratio and its interval"]
        for law in Z.LAWS:
            se, rows = reading3(v, law, Draw(len(seeds), sims, r), W)
            md += [f"### {law} (standard error of the mean ratio: {pc(se)} of it)"]
            md += table(["true ratio of every family", "point value fails", "upper end fails", "either"], rows)
    seeds, v = numbers(X, (Z.CAND, *Z.PARTICLES))
    if len(seeds) > 2:
        md += [f"## Reading 3: each family against its best particle arm ({len(seeds)} development seeds)"]
        md += table(["law", "family", "fails: grid = limit of many particles", "and 1 % worse", "fails: all equal", "and 1 % worse",
                     f"standard errors of the grid's ratio to {', '.join(Z.PARTICLES)}"],
                    [x for law in Z.LAWS for x in best(v, law, Draw(len(seeds), sims, r))])
    return "\n".join(md)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--sims", type=int, default=4000)
    a = ap.parse_args(argv)
    X = merged(a.files)
    if not X:
        C.fail("no record of a fresh part among the files")
    print(report(X, a.sims))
    return 0


if __name__ == "__main__":
    sys.exit(main())
