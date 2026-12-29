"""Tables of v5.38 from the records in figs/recall/s38: python -m tools.recall_noise_plant.report > figs/recall/s38/report.md.  EXPLORATORY: ratios and their spread over redraws of the same rows, no intervals, no verdicts."""
from __future__ import annotations

import json
import math
import sys

import numpy as np

from tools.recall_range.scores import errors
from tools.recall_refit.streams import LEVELS

from .run_v538 import OUT

SCORES = ("RET", "LATE", "FIRST", "ALL")
geo = lambda v: math.exp(np.mean(np.log(v)))


def table(head, rows) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def load(tag: str) -> list:
    out = [json.loads(p.read_text()) for p in sorted(OUT.glob(f"{tag}_4*.json"))]
    for r in out:
        s = r["seen"]
        for k in ("residuals", "slope", "told", "rule", "least", "truth", "level"):
            s[k] = np.array(s[k])
        s["n"], s["old"], s["back"] = np.zeros(len(s["truth"]), int), np.zeros(len(s["truth"]), int), np.zeros(len(s["truth"]), int)
        done = []
        for a, n, l in s["segments"]:
            s["n"][a:a + n], s["old"][a:a + n], s["back"][a:a + n] = np.arange(1, n + 1), LEVELS[done[-1]] if done else 0, (1 if l in done else 2) if done else 0      # 1: a return, 2: new
            done.append(l)
        for v in r["runs"].values():
            v["theta"], v["noise"] = np.array(v["theta"]), np.array(v["noise"])
            v["e2"] = (v["theta"] - s["truth"]) ** 2
            v["found"] = np.where(s["n"] == 1, v["now"], v["before"])                         # in batches 1 and 2 of a visit: P(the regime began at the true change)
            v["score"] = errors([v["theta"][:, None].tolist()], s["truth"][:, None].tolist(), s["segments"])
        nc = OUT / f"nc_{tag}_{r['redraw']}.json"
        if nc.exists():
            q = json.loads(nc.read_text())
            th = np.array(q["theta"])
            r["nocarry"] = dict(e2=(th - s["truth"]) ** 2, noise=np.array(q["noise"]), found=np.where(s["n"] == 1, q["now"], q["before"]), changes=q["changes"])
    return out


def noise(R: list) -> None:
    print("### The residual at the true theta, and what the filters believe\n")
    print("Standardised units; all redraws together.  Alike: correlation of the residuals of two rows of a batch; the redraws shuffle the rows of a level, so it is zero by construction and says nothing about a plant.  sd(theta): minutes, of the least-squares theta from the 8 rows of two batches at that slope, with the true variance and with the floor.  Slope: root mean square, from differences that end at the bounds of the box.  Best fit: minutes, theta in [1, 30] that fits the redraw's rows of the level best, mean over the redraws: its distance from the level is an error that no number of rows removes.\n")
    rows = []
    for l in LEVELS:
        w = [r["seen"]["level"] == l for r in R]
        cat = lambda f: np.concatenate([f(r)[i] for r, i in zip(R, w)])
        e, sl = cat(lambda r: r["seen"]["residuals"]), cat(lambda r: r["seen"]["slope"])
        q, ms, se = cat(lambda r: r["runs"]["mix learned"]["noise"]), (e ** 2).mean(), math.sqrt((sl ** 2).mean())
        late = cat(lambda r: r["seen"]["n"]) > 2
        msb, msw = 4 * e.mean(1).var(ddof=1), e.var(1, ddof=1).mean()
        rows.append([l, f"{ms:.5f}", f"{ms / 0.01:.2f}", f"{e.mean():+.3f}", f"{((e / math.sqrt(ms)) ** 4).mean():.1f}", f"{(msb - msw) / (msb + 3 * msw):+.2f}", f"{100 * (cat(lambda r: r['seen']['rule']) <= 0.0100001).mean():.0f} %", f"{cat(lambda r: r['seen']['rule']).mean():.4f}",
                     f"{np.exp(np.log(q[late, 1]).mean()):.4f}", f"{np.exp(np.log(q[~late, 1]).mean()):.4f}", f"{se:.3f}", f"{math.sqrt(ms / 8) / se:.2f}", f"{0.1 / math.sqrt(8) / se:.2f}", f"{np.mean([r['seen']['fit'][str(l)] for r in R]):.2f}"])
    table(["level, min", "mean square", "/ floor", "mean", "4th moment (normal: 3)", "alike", "`rule` at its floor", "`rule`, mean", "`learned`, median, batch 3 on", "`learned`, batches 1-2", "slope per min", "sd(theta) true", "sd(theta) floor", "best fit"], rows)


def ratios(R: list) -> None:
    print("### Ratios of RMSE, geometric mean over the redraws (SD of the logarithm over the redraws; lowest to highest)\n")
    arms = list(R[0]["runs"])
    rows = [[f"`{a}`", *(f"{geo([r['runs'][a]['score'][s] for r in R]):.3f}" for s in SCORES)] for a in arms]
    table(["arm, RMSE in minutes", *SCORES], rows)
    rows = []
    for a in arms:
        b = a.split()[0] + " rule"
        if a != b:
            q = {s: np.array([r["runs"][a]["score"][s] / r["runs"][b]["score"][s] for r in R]) for s in SCORES}
            rows.append([f"`{a}` / `{b}`", *(f"{geo(v):.3f} ({np.log(v).std(ddof=1):.3f}; {v.min():.2f} to {v.max():.2f})" for v in q.values())])
    table(["ratio", *SCORES], rows)
    print("The same with and without level 30, the upper bound of the box.\n")
    cut = {"returns, batches 1-2": lambda s: (s["back"] == 1) & (s["n"] < 3), "all batches": lambda s: s["n"] > 0}
    rows = []
    for a in arms:
        b = a.split()[0] + " rule"
        if a in ("mix learned", "mix plug", "mix told", "mix told low", "reset learned"):
            f = lambda c, no: geo([math.sqrt(r["runs"][a]["e2"][w].mean() / r["runs"][b]["e2"][w].mean()) for r in R for w in [c(r["seen"]) & ~(no & (r["seen"]["level"] == 30))]])
            rows.append([f"`{a}` / `{b}`", *(f"{f(c, no):.3f}" for c in cut.values() for no in (False, True))])
    table(["ratio", *(f"{c}{x}" for c in cut for x in ("", ", without 30"))], rows)
    print("How far the mean of FOUR redraws moves: 5 % to 95 % of the geometric mean over 10,000 random fours of these redraws.\n")
    g, rows = np.random.default_rng(538), []
    for a in arms:
        b = a.split()[0] + " rule"
        if a in ("mix learned", "reset learned", "mix rule again"):
            rows.append([f"`{a}` / `{b}`", *(" to ".join(f"{x:.3f}" for x in np.exp(np.quantile(np.mean(np.log([r["runs"][a]["score"][s] / r["runs"][b]["score"][s] for r in R])[np.argsort(g.random((10000, len(R))), 1)[:, :4]], 1), (0.05, 0.95)))) for s in SCORES)])
    table(["ratio", *SCORES], rows)


def flat(R: list) -> None:
    print("### RMSE by level, minutes, pooled over the redraws: batches 1-2 of returns; batches 3-12 of returns\n")
    rows = []
    for a in R[0]["runs"]:
        f = lambda l, w: math.sqrt(np.concatenate([r["runs"][a]["e2"][(r["seen"]["back"] == 1) & (r["seen"]["level"] == l) & w(r["seen"]["n"])] for r in R]).mean())
        rows.append([f"`{a}`", *(f"{f(l, lambda n: n < 3):.2f}; {f(l, lambda n: n > 2):.2f}" for l in LEVELS)])
    table(["arm", *map(str, LEVELS)], rows)
    print("### Returns to 30 min, batch 1: the variance believed after it and the mean error (negative: too low), by the level before\n")
    rows = []
    for a in R[0]["runs"]:
        i = [(r["seen"]["back"] == 1) & (r["seen"]["n"] == 1) & (r["seen"]["level"] == 30) for r in R]
        cat = lambda f: np.concatenate([f(r)[x] for r, x in zip(R, i)])
        e, old, q, fo = cat(lambda r: r["runs"][a]["theta"] - r["seen"]["truth"]), cat(lambda r: r["seen"]["old"]), cat(lambda r: r["runs"][a]["noise"][:, 1]), cat(lambda r: r["runs"][a]["found"])
        rows.append([f"`{a}`", f"{e.mean():+.2f}", f"{math.sqrt((e ** 2).mean()):.2f}", f"{fo.mean():.3f}"] + [f"{e[w].mean():+.2f}, {np.exp(np.log(q[w]).mean()):.4f} ({w.sum()})" for w in ((old == 10), (old == 25), (old != 10) & (old != 25))])
    table(["arm", "mean error", "RMSE", "change found", "from 10: error, s^2 (visits)", "from 25", "from the others"], rows)
    d = np.concatenate([(r["runs"]["mix learned"]["e2"] - r["runs"]["mix rule"]["e2"])[(r["seen"]["back"] == 1) & (r["seen"]["n"] < 3)].reshape(-1, 2).sum(1) for r in R])
    print(f"`mix learned` - `mix rule` over the {len(d)} returns, batches 1 and 2: sum {d.sum():+.1f} min^2; the 5 visits with the largest loss make {np.sort(d)[-5:].sum():+.1f}, all others {np.sort(d)[:-5].sum():+.1f}; median of a visit {np.median(d):+.4f}; `learned` has the larger error in {100 * (d > 0).mean():.0f} % of the visits.\n")


def bound(R: list) -> None:
    print("### Is the pull at 30 min that of a normal law cut at the bound of the box?  Batch 1 of returns to 30, prior `reset`\n")
    print("Predicted: centre = best fit at level 30, sd = sqrt(believed s^2 / 4) / slope, cut at 30; it knows that the regime has changed.  Mean error, min.\n")
    s30 = math.sqrt(np.concatenate([r["seen"]["slope"][r["seen"]["level"] == 30] ** 2 for r in R]).mean())
    mu, rows = np.mean([r["seen"]["fit"]["30"] for r in R]), []
    pdf, cdf = lambda z: math.exp(-z * z / 2) / math.sqrt(2 * math.pi), lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
    for a in ("reset rule", "reset learned"):
        for name, w in (("10", lambda o: o == 10), ("25", lambda o: o == 25), ("the others", lambda o: (o != 10) & (o != 25))):
            i = [(r["seen"]["back"] == 1) & (r["seen"]["n"] == 1) & (r["seen"]["level"] == 30) & w(r["seen"]["old"]) for r in R]
            e = np.concatenate([(r["runs"][a]["theta"] - r["seen"]["truth"])[x] for r, x in zip(R, i)])
            q = math.exp(np.log(np.concatenate([r["runs"][a]["noise"][x, 1] for r, x in zip(R, i)])).mean())
            sd = math.sqrt(q / 4) / s30
            z = (30 - mu) / sd
            rows.append([f"`{a}`", name, len(e), f"{q / 0.01:.2f}", f"{sd:.2f}", f"{mu - sd * pdf(z) / cdf(z) - 30:+.2f}", f"{e.mean():+.2f}"])
    table(["arm", "level before", "visits", "believed s^2 / floor", "sd of the law", "predicted", "recorded"], rows)


def carry(R: list) -> None:
    if not all("nocarry" in r for r in R):
        return
    print("### `learned` without its carry-over (nocarry.py), prior `mix`: the reviewer's arm, one run a redraw, itself not reviewed\n")
    w = {"returns, batches 1-2": lambda s: (s["back"] == 1) & (s["n"] < 3), "the same without level 30": lambda s: (s["back"] == 1) & (s["n"] < 3) & (s["level"] != 30), "returns, later": lambda s: (s["back"] == 1) & (s["n"] > 2), "all batches": lambda s: s["n"] > 0}
    e = lambda r, a: r["nocarry"]["e2"] if a == "nocarry" else r["runs"][a]["e2"]
    table(["ratio to `mix rule`", *w], [[f"`{a}`", *(f"{geo([math.sqrt(e(r, a)[f(r['seen'])].mean() / e(r, 'mix rule')[f(r['seen'])].mean()) for r in R]):.3f}" for f in w.values())] for a in ("mix learned", "nocarry")])
    k = lambda f: np.concatenate([f(r)[(r["seen"]["back"] == 1) & (r["seen"]["n"] < 3)].reshape(-1, 2) for r in R])
    old, lev = k(lambda r: r["seen"]["old"])[:, 0], k(lambda r: r["seen"]["level"])[:, 0]
    d = {a: (k(lambda r: e(r, a)) - k(lambda r: e(r, "mix rule"))).sum(1) for a in ("mix learned", "nocarry")}
    p = {"mix rule": k(lambda r: r["runs"]["mix rule"]["found"])[:, 0], "mix learned": k(lambda r: r["runs"]["mix learned"]["found"])[:, 0], "nocarry": k(lambda r: r["nocarry"]["found"])[:, 0]}
    rows = [[n, int(i.sum()), *(f"{d[a][i].sum():+.1f}" for a in d), *(f"{p[a][i].mean():.3f}" for a in p)] for n, i in (("after 10 min, to 30 min", (old == 10) & (lev == 30)), ("after 10 min, to another level", (old == 10) & (lev != 30)), ("after another level, to 30 min", (old != 10) & (lev == 30)), ("all others", (old != 10) & (lev != 30)), ("all", old > 0))]
    table(["returns", "visits", "`mix learned` - `mix rule`, min^2", "without carry-over - `mix rule`", "change found after batch 1: `mix rule`", "`mix learned`", "without carry-over"], rows)
    i = (old == 10) & (lev != 30)
    print(f"After 10 min, to another level: the 4 visits with the largest loss of `mix learned` make {np.sort(d['mix learned'][i])[-4:].sum():+.1f} of {d['mix learned'][i].sum():+.1f}.\n")


def rows10(R: list) -> None:
    r = R[0]["seen"]
    e, w = np.sort((r["residuals"][r["level"] == 10] ** 2).ravel())[::-1], r["level"] == 10
    print(f"Level 10 in redraw {R[0]['redraw']}: {w.sum() * 4} rows; the 10 with the largest residuals make {100 * e[:10].sum() / e.sum():.0f} % of the sum of squares.\n")


def split(R: list) -> None:
    print("### Which returns make the difference to `rule`?  Batches 1 and 2 of all returns, summed over the redraws, min^2\n")
    print("Slow: P(the regime began at the true change) under `mix learned` below 0.9 after batch 1.\n")
    k = lambda f: np.concatenate([f(r)[(r["seen"]["back"] == 1) & (r["seen"]["n"] < 3)].reshape(-1, 2) for r in R])
    old, new, slow = k(lambda r: r["seen"]["old"])[:, 0], k(lambda r: r["seen"]["level"])[:, 0], k(lambda r: r["runs"]["mix learned"]["found"])[:, 0] < 0.9
    lev = np.array(LEVELS)[new] if new.max() < len(LEVELS) else new
    rows = []
    for name, w in (("after 10 min, to 30 min", (old == 10) & (lev == 30)), ("after 10 min, to another level", (old == 10) & (lev != 30)), ("after another level, to 30 min", (old != 10) & (lev == 30)), ("all others", (old != 10) & (lev != 30)), ("all", old > 0), ("of these, slow", slow), ("not slow", ~slow)):
        row = [name, int(w.sum())]
        for a, b in (("mix learned", "mix rule"), ("mix plug", "mix rule"), ("reset learned", "reset rule")):
            e, f = (k(lambda r: r["runs"][x]["e2"])[w].sum() for x in (a, b))
            row.append(f"{e - f:+.1f} ({math.sqrt(e / f):.3f})" if w.any() else "-")
        rows.append(row)
    table(["returns", "visits", "`mix learned` - `mix rule` (ratio of pooled RMSE)", "`mix plug` - `mix rule`", "`reset learned` - `reset rule`"], rows)


def where(R: list, a: str, b: str) -> None:
    print(f"### Where `{a}` loses to `{b}`: difference of the summed squared error per redraw, min^2, by level and batch of the visit\n")
    d = lambda r: r["runs"][a]["e2"] - r["runs"][b]["e2"]
    cut = {"return 1": lambda s: (s["back"] == 1) & (s["n"] == 1), "return 2": lambda s: (s["back"] == 1) & (s["n"] == 2), "return 3-4": lambda s: (s["back"] == 1) & (s["n"] > 2) & (s["n"] < 5), "return 5-12": lambda s: (s["back"] == 1) & (s["n"] > 4),
           "new 1-2": lambda s: (s["back"] == 2) & (s["n"] < 3), "new 3-12": lambda s: (s["back"] == 2) & (s["n"] > 2), "opening visit": lambda s: s["back"] == 0}
    of = lambda f, g=lambda s: True: np.mean([d(r)[f(r["seen"]) & g(r["seen"])].sum() for r in R])
    rows = [[l, *(f"{of(f, lambda s: s['level'] == l):+.2f}" for f in cut.values()), f"{of(lambda s: s['level'] == l):+.2f}"] for l in LEVELS]
    table(["level", *cut, "all"], rows + [["all", *(f"{of(f):+.2f}" for f in cut.values()), f"{of(lambda s: s['n'] > 0):+.2f}"], [f"`{b}` itself", *(f"{np.mean([r['runs'][b]['e2'][f(r['seen'])].sum() for r in R]):.2f}" for f in cut.values()), f"{np.mean([r['runs'][b]['e2'].sum() for r in R]):.2f}"]])
    print("The same over batches 1 and 2 of returns, by the level before (row) and the level now (column); in brackets how many visits.\n")
    rows = []
    for p in LEVELS:
        row = [f"from {p}"]
        for l in LEVELS:
            i = [(r["seen"]["back"] == 1) & (r["seen"]["n"] < 3) & (r["seen"]["old"] == p) & (r["seen"]["level"] == l) for r in R]
            m = sum(x.sum() for x in i) // 2
            row.append(f"{sum(d(r)[x].sum() for r, x in zip(R, i)) / m:+.2f} ({m})" if m else "-")
        rows.append(row)
    table(["a visit's difference, min^2", *(f"to {l}" for l in LEVELS)], rows)


def found(R: list) -> None:
    print("### Is the change found, and where does the estimate lie in batches 1 and 2 of returns?\n")
    print("Found: P(the regime began at the true change), after batch 1 and after batch 2; a birth one batch late does not count.  Then the share of visits whose estimate is more than 2.5 min off, split: nearer to the level BEFORE than to any other, or nearer to a THIRD level.  Last: the share of the summed squared error of batches 1 and 2 that these visits make.\n")
    L, rows = np.array(LEVELS), []
    for a in R[0]["runs"]:
        i = [(r["seen"]["back"] == 1) & (r["seen"]["n"] == k) for r in R for k in (1, 2)]
        at = lambda f, k: np.concatenate([f(r)[(r["seen"]["back"] == 1) & (r["seen"]["n"] == k)] for r in R])
        row = [f"`{a}`"]
        for k in (1, 2):
            row.append(f"{at(lambda r: r['runs'][a]['found'], k).mean():.3f}")
        bad = []
        for k in (1, 2):
            th, tr, old = (at(f, k) for f in (lambda r: r["runs"][a]["theta"], lambda r: r["seen"]["truth"], lambda r: r["seen"]["old"]))
            off, near = np.abs(th - tr) > 2.5, L[np.abs(th[:, None] - L[None]).argmin(1)]
            row.append(f"{100 * (off & (near == old)).mean():.1f} / {100 * (off & (near != old)).mean():.1f} %")
            bad.append((off, (th - tr) ** 2))
        row.append(f"{100 * sum((e[o]).sum() for o, e in bad) / sum(e.sum() for _, e in bad):.0f} %")
        rows.append(row + [f"{np.mean([r['runs'][a]['changes'] for r in R]):.1f}"])
    table(["arm", "found after 1", "after 2", "off after 1: before / third", "off after 2", "their share of the error", "recorded changes (23 true)"], rows)


def main() -> None:
    print("# v5.38: why learned noise gains nothing on the old plant rows.  EXPLORATORY, old rows, no verdict\n\nLaws: tools/recall_noise_plant/run_v538.py.  `told` and `told low` know the truth.\n")
    for tag, name in (("A", "A, the older single emulator"), ("E52100", "E 52100, one ensemble")):
        R = load(tag)
        if not R:
            continue
        print(f"## {name}: {len(R)} redraws, {R[0]['redraw']} to {R[-1]['redraw']}\n")
        noise(R)
        rows10(R)
        ratios(R)
        found(R)
        flat(R)
        split(R)
        bound(R)
        carry(R)
        for p in ("mix", "reset"):
            where(R, f"{p} learned", f"{p} rule")
        where(R, "mix told low", "mix rule")


if __name__ == "__main__":
    sys.exit(main())
