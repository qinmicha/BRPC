"""The report of v5.39 (docs/notes/v539_spec.md, binding): from the records to report.json and report.md.  Not in the key of the runs."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from . import arms as A
from . import readings as X
from . import run_v539 as V
from . import streams as S

SCORES = dict(END="batches 1-2 of returns to the end level", STEP="batches 1-2 at 12 min directly after 10 min", OTHER="batches 1-2 of the other returns", FIRST="batches 1-2 of the other first visits, without the opening one",
              AFTER="batches 1-2 after the 10 min level", ALL="all batches")
PLACES = ("END", "STEP", "OTHER", "FIRST", "ALL")         # of HARM and of the cost; Q1 leaves FIRST to them
TARGETS = dict(truth="the truth", best="the best fit in the box")
RULE, LEARNED, RESET, RESET_L = "mix rule", "mix learned", "reset rule", "reset learned"
PAIRS = ((LEARNED, RULE), (RULE, RESET), (LEARNED, RESET_L))
DISCLOSED = """This is the design after two development launches and one review; every number of theirs is from seeds 39900 to 39949 and is no evidence.
- The first launch (8 seeds) had 15 min as the third level.  Every change was found at once, so Q3 could not have failed.
- 11, 12 and 13 min were then probed on six seeds.  11 was taken, where the slowing was largest.  The second launch (8 seeds) had it and showed: `mix learned` / `mix rule` at a flat 30 min 1.09 (mixed) and 1.04 (quiet), at 27 min 1.01 and 1.01; `mix rule` / `reset rule` 0.63 and 0.92; P(found at once) 0.17 lower for `mix learned` than for `mix rule`.  The authors knew this when the present readings were written.
- After the review the level is 12 min, because 10 to 12 is the step in the levels proposed for the plant, and not for its result.  The probe had shown the slowing there too, smaller.
- Q3 was narrowed after the first launch from all changes after 10 min to this one step.
- Q2 for mixed noise was added after the first launch.
- A line that said which noise law the study speaks for was changed after the second launch, from all batches alone to a loss anywhere, and was dropped after the review, with the line on 27 min.
- The box to 36 min, the second target and the exclusive outcomes came with the review.
- A third launch (8 seeds) had the present design and showed at a flat 30 min `mix learned` / `mix rule` 1.09 (mixed) and 1.05 (quiet) with the box to 30, 1.00 and 0.98 with the box to 36; `mix rule` / `reset rule` 0.63 and 0.90; P(found at once) 0.15 lower after noise for `mix learned` and 0.08 for `mix rule`; the error at the step 1.6 to 1.7 times larger for `mix learned`.  After it nothing changed but the number of seeds, 40 in place of 48, for the time, and that Q3 names the error at the step."""
num = lambda v, d=3: "-" if v is None or not math.isfinite(v) else f"{v:.{d}f}"
table = lambda head, rows: ["| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows)] + [""]
span = lambda g, d=3: f"{num(g.get('ratio', g.get('mean')), d)} [{num(g['low'], d)}, {num(g['high'], d)}]"
both = lambda p, d=3: f"{span(p['ordinary'], d)}; {span(p['large'], d)} {p['word']}"


def plain(x):
    if isinstance(x, dict):
        return {" | ".join(map(str, k)) if isinstance(k, tuple) else str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    x = x.item() if isinstance(x, np.generic) else x
    return None if isinstance(x, float) and not math.isfinite(x) else x


def masks(segments, T: int) -> dict:
    """{score: batches}, and START: the first batches of STEP.  END, STEP, OTHER and FIRST share no batch."""
    m, seen = {k: np.zeros(T, bool) for k in (*SCORES, "START")}, []
    m["ALL"][:] = True
    for i, (a, n, l) in enumerate(segments):
        early = slice(a, a + min(2, n))
        if i:
            step = segments[i - 1][2] == S.NOISY and l == S.NEAR
            m["STEP" if step else "FIRST" if l not in seen else "END" if l == S.LAST else "OTHER"][early] = True
            m["START"][a] = step
            if segments[i - 1][2] == S.NOISY:
                m["AFTER"][early] = True
        seen.append(l)
    return m


def gather(out, m: dict) -> tuple:
    """({(target, cell, arm, score): {kind: {seed: RMSE, minutes}}}, {(cell, arm): {kind: {seed: P(found at once) at the step}}}, {(cell, arm): [mean error at END, s^2 / truth, coverage, changes]}, about)"""
    err, found, acts, digests, rows, seconds = {}, {}, {}, set(), {}, 0.0
    for name, u in V.jobs("test", m["plan"]).items():
        r = V.record(out, name, m)
        if r["unit"] != list(u) or any(list(r[k]) != list(A.ARMS) for k in X.KINDS):
            V.fail(f"{name}: not the runs of this job")
        if r["digest"] in digests:
            V.fail("two units are the same stream")
        digests.add(r["digest"])
        if u.cell[0] != "I" and rows.setdefault((u.cell[1:], u.seed), r["observed"]) != r["observed"]:
            V.fail(f"{name}: the two boxes did not see the same observations")
        seconds += r["job_seconds"]
        aim, w = {k: np.array(r[k], float) for k in TARGETS}, masks(r["segments"], len(r["truth"]))
        for k in X.KINDS:
            for arm, v in r[k].items():
                th = np.array(v["theta"], float)
                if th.shape != aim["truth"].shape or not np.isfinite(th).all():
                    V.fail(f"{name}: an estimate of {arm} is not a number")
                for s in SCORES:
                    for g in TARGETS if w[s].any() else ():
                        err.setdefault((g, u.cell, arm, s), {q: {} for q in X.KINDS})[k][u.seed] = math.sqrt(((th - aim[g])[w[s]] ** 2).mean())
                if w["START"].any():
                    found.setdefault((u.cell, arm), {q: {} for q in X.KINDS})[k][u.seed] = float(np.array(v["change"])[w["START"]].mean())
                if k == "ordinary":
                    q, told = np.array(v["noise"], float), np.array(r["told"], float)
                    acts.setdefault((u.cell, arm), []).append([float((th - aim["truth"])[w["END"]].mean()) if w["END"].any() else math.nan, float(np.log(q[:, 1] / told).mean()), float(((q[:, 0] <= told) & (told <= q[:, 2])).mean()), v["recorded"]])
    return err, found, acts, dict(streams=len(digests), seeds=len({u.seed for u in V.jobs("test", m["plan"]).values()}), hours=seconds / 3600)


def values(err: dict, g: str, cell: str, arm: str, s: str) -> dict:
    return err.get((g, cell, arm, s), {k: {} for k in X.KINDS})


def pair(err, g, cell, s, a, b) -> dict:
    p, q = values(err, g, cell, a, s), values(err, g, cell, b, s)
    return X.paired(*({k: [v[k][i] for i in p[k]] for k in X.KINDS} for v in (p, q)))


def shift(err, g, one, two, s, a, b) -> dict:
    """(a / b in cell one) / (a / b in cell two), paired by seed."""
    of = lambda c, k: {i: v / values(err, g, c, b, s)[k][i] for i, v in values(err, g, c, a, s)[k].items()}
    p, q = ({k: of(c, k) for k in X.KINDS} for c in (one, two))
    return X.paired(*({k: [v[k][i] for i in p[k]] for k in X.KINDS} for v in (p, q)))


def noisy(found: dict, arms) -> dict:
    """P(found at once) at the step from 10 to 12 min, mixed cells minus quiet ones, summed with the signs of the arms [(arm, sign)], mean over the five geometries of a seed."""
    return X.mean({k: [np.mean([sum(sa * sn * found[c[:2] + n, a][k][i] for a, sa in arms for n, sn in (("M", 1), ("Q", -1))) for c in S.CELLS if c[2] == "Q"]) for i in next(iter(found.values()))[k]] for k in X.KINDS})


def answers(err: dict, found: dict) -> dict:
    out = {}
    r = lambda g, c, s, a=LEARNED, b=RULE: pair(err, g, c, s, a, b)
    o = lambda p: span(p["ordinary"])
    for n, text in (("Q", "Q1: the residual below the floor everywhere: does `mix learned` lose to `mix rule`?"), ("M", "Q1: above the floor at the 10 min level alone, below it elsewhere: does it lose?")):
        word, more = {}, {}
        for g in TARGETS:
            word[g], more[g] = X.q1({f"{c} {s}": r(g, c, s) for c in S.CELLS if c[2] == n for s in ("END", "STEP", "OTHER", "ALL")})
        out[text] = word["truth"], f"{more['truth']}  Against the best fit in the box, no claim: {word['best']}."
    for n, state in (("M", "mixed"), ("Q", "quiet")):
        word, parts = {}, {}
        for g in TARGETS:
            e = r(g, "BF" + n, "END"), shift(err, g, "BF" + n, "WF" + n, "END", LEARNED, RULE), r(g, "WF" + n, "END")
            word[g], parts[g] = X.q2(*e), f"box to 30 {o(e[0])}, the same observations with the box to 36 {o(e[2])}, their ratio {both(e[1])}"
        t = lambda one, two: o(shift(err, "truth", one + n, two + n, "END", LEARNED, RULE))
        out[f"Q2, {state} cells: does the loss of `mix learned` at a flat 30 min need the bound?"] = word["truth"], (
            f"{parts['truth'][0].upper()}{parts['truth'][1:]}.  Beside it, no claim: against the best fit {word['best']} ({parts['best']}); steep 30 min, box to 30 {o(r('truth', 'BS' + n, 'END'))}, to 36 {o(r('truth', 'WS' + n, 'END'))}, their ratio {t('BS', 'WS')}; "
            f"flat against steep, box to 30 {t('BF', 'BS')}, to 36 {t('WF', 'WS')}; end level 27 min in place of 30, flat {o(r('truth', 'IF' + n, 'END'))}.")
    own = {a: noisy(found, ((a, 1),)) for a in A.ARMS}
    against = noisy(found, ((LEARNED, 1), (RULE, -1)))
    out["Q3: does noise at 10 min slow the recognition of the step to 12 min under `mix learned`?"] = X.q3(own[LEARNED], against), (
        f"P(found at once), after noisy minus after quiet batches: {'; '.join(f'`{a}` {both(own[a])}' for a in (LEARNED, RULE, RESET_L, RESET))}.  `mix learned` minus `mix rule` {both(against)}; `reset learned` minus `reset rule` {both(noisy(found, ((RESET_L, 1), (RESET, -1))))}.  "
        f"The error at that step after noise, `mix learned` / `mix rule`, no claim: {'; '.join(f'''{c} {both(r('truth', c, 'STEP'))}''' for c in S.CELLS if c[2] == 'M')}.")
    for a, b in ((RULE, RESET), (LEARNED, RESET_L)):
        word, parts = {}, {}
        for g in TARGETS:
            e = r(g, "BFQ", "END", a, b), shift(err, g, "BFQ", "WFQ", "END", a, b), r(g, "WFQ", "END", a, b)
            word[g], parts[g] = X.q4(*e), f"box to 30 {both(e[0])}, to 36 {both(e[2])}, their ratio {both(e[1])}"
        out[f"Q4: does `{a}` gain on `{b}` at returns to a flat 30 min, and more with the bound than without it?"] = word["truth"], (
            f"Against the truth: {parts['truth']}.  Against the best fit in the box: {word['best']}; {parts['best']}.  The simulator's error moves the best fit 0.36 min off the truth at every visit, which no history removes, so against the truth part of a gain is hidden where the bound does not cut that shift off.  "
            f"27 min in place of 30: against the truth {o(r('truth', 'IFQ', 'END', a, b))}, against the best fit {o(r('best', 'IFQ', 'END', a, b))}.")
    places = {(c, s): r("truth", c, s) for c in S.CELLS for s in PLACES}
    top, safe, rest = X.cost(places)
    minutes = lambda a: float(np.mean(list(values(err, "truth", top[0], a, top[1])["ordinary"].values())))
    out["The cost of `mix learned` against `mix rule`"] = ("none shown" if top is None else f"at most {places[top]['ordinary']['ratio']:.2f} times the error, at {top[0]} {top[1]}"), (
        (f"There {both(places[top])}, {minutes(RULE):.2f} to {minutes(LEARNED):.2f} min.  " if top else "") + f"On all batches a loss above 5 % is excluded in {', '.join(safe) or 'no cell'}; not excluded in {', '.join(rest) or 'none'}.  "
        "By design most residuals here lie below the floor: the study shows what learning the noise costs and not what it gains, and has to be read with v5.36 and v5.37.")
    out["HARM: every place where the error is larger"] = X.harm({f"{c} {s} `{a}` / `{b}`": r("truth", c, s, a, b) for a, b in PAIRS for c in S.CELLS for s in PLACES})
    return out


def text(m, err, found, acts, about, said, edited) -> str:
    mean = lambda v: float(np.mean(list(v.values()))) if v else math.nan
    out = [f"# {V.VERSION}: a residual below the floor, and a level at the bound of the box", "", f"{'DEVELOPMENT, NOT EVIDENCE.  ' if m['development'] else ''}Specification: {V.SPEC}.  Commit {m['commit'][:12]}, key {m['key'][:12]}.  {about['streams']} streams of {about['seeds']} seeds, "
           f"{about['hours']:.1f} processor hours.  Synthetic, one parameter, 4 rows a batch, theta alone.", ""]
    out += [f"Changed since the launch (none of them makes a record): {', '.join(edited)}.", ""] if edited else []
    out += ["## The answers", ""] + ([x for q, (w, t) in said.items() for x in (f"**{q}** {w}.  {t}".rstrip(), "")] or ["None: too few seeds.", ""])
    out += ["Ratios below 1 favour the first arm; 95 % intervals over seeds, ordinary runs; large runs.  A word needs both.  Claims are on the truth.  Q2 and Q4 are asked in a fixed order, and only that order holds the 5 %; every other interval is unadjusted, and of the places of HARM about one in 40 is "
            "expected where nothing differs, fewer since the large runs must agree.", "",
            "Cells: Bound, end level 30 min and box to 30; Wide, the same observations and box to 36; Inside, end level 27 and box to 30.  Response there Flat or Steep; noise Quiet or Mixed (the 10 min level above the floor).  " + "; ".join(f"{k}: {v}" for k, v in SCORES.items()) + ".", "",
            "## Chosen after looking at development data", "", DISCLOSED, ""]
    for g in TARGETS:
        for a, b in (*PAIRS, (RESET_L, RESET)):
            out += [f"## `{a}` / `{b}`, against {TARGETS[g]}", "", *table(["cell", *SCORES], [[c, *(both(pair(err, g, c, s, a, b)) if len(values(err, g, c, a, s)["ordinary"]) > 1 else "-" for s in SCORES)] for c in S.CELLS])]
    out += ["## RMSE, minutes, mean over the seeds (ordinary runs)", "", *table(["cell", "arm", *SCORES, "END against the best fit", "mean error at END", "believed s^2 / truth", "truth in its 90 % interval", "recorded changes (16 true)", "P(found at once), 10 to 12 min"], [
        [c, f"`{a}`", *(num(mean(values(err, "truth", c, a, s)["ordinary"]), 2) for s in SCORES), num(mean(values(err, "best", c, a, "END")["ordinary"]), 2), num(float(np.nanmean([v[0] for v in acts[c, a]])), 2), num(math.exp(np.mean([v[1] for v in acts[c, a]])), 2),
         f"{100 * np.mean([v[2] for v in acts[c, a]]):.0f} %" if a.endswith("learned") else "-", num(float(np.mean([v[3] for v in acts[c, a]])), 1), num(mean(found.get((c, a), {}).get("ordinary", {})), 3)] for c in S.CELLS for a in A.ARMS])]
    out += ["## What may not be said", "", "Nothing about a real plant: the response, the levels, the size of the simulator's error and the normal noise were chosen here.  Which noise law to take, or which levels to ask for, does not follow from this study alone.  Ratios say nothing about where most of what borrowing saves arises.  "
            "The box to 36 min answers what the bound does in this filter, not what a plant does beyond 30 min.  A step of 2 min is just wider than the radius of 1.45 min within which the archive takes two regimes for one, so nothing follows for smaller steps.", ""]
    return "\n".join(out)


def make(out, m: dict, edited: dict) -> dict:
    err, found, acts, about = gather(Path(out), m)
    said = answers(err, found) if about["seeds"] > 1 and not m["plan"]["batches"] else {}
    keep = {(g, c, s, a, b): pair(err, g, c, s, a, b) for g in TARGETS for c in S.CELLS for s in SCORES for a, b in (*PAIRS, (RESET_L, RESET)) if len(values(err, g, c, a, s)["ordinary"]) > 1}
    return dict(plain(dict(answers=said, comparisons=keep, errors=err, found=found, whole=about, edited=edited)), markdown=text(m, err, found, acts, about, said, edited))
