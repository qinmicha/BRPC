"""From the runs to the numbers of v5.22 (docs/notes/v522_spec.md, binding, "Aggregation and report" and the amendments): functions of numbers, no files.  Descriptive, nothing passes
or fails.  Not in the key of the runs (summary.py).

A SCORE belongs to one run (score): all batches of the run together, against the true thetas and the TRUE visits (compare_brpc_plantsim.metrics, s13's own):
    rmse, mae                 over all batches;   rmse L, mae L, bias L   at level L min;   rmse 10-25, mae 10-25   over the batches at 10, 15, 20 and 25 min
    first, rev                mean |error| of the first three batches of segments whose level is new (without the stream's first segment) / was seen before
    rmse n 1, 2, 3, 4+        over the first, second, third, later batches since a change;   rmse n start   over the stream's first segment, before any change
    projected rmse, ..        rmse, mae, first, rev and the rmse n .. against the projected target of the emulator under test (methods.targets) in the place of the true theta
MODE0 has no levels, visits and changes: rmse, mae, bias against the mean theta of the batch's rows (DRIFT_KEYS).

A LAW is a method in one configuration: "B-E matched" (methods.CELLS), "C-E warm-up 1" (methods.SETTINGS), "flat", "veto" (our particle filter, told the change points),
"free", "free-q" (told nothing), "constant" (true segments), "veto @B-E" (segments from B-E's alarms).
Book[arm][law][emulator][run] = scores, run = (stream seed, split id, particle seed); on PAPER and MODE0 our particle filter's runs are paired with the methods' of the same
particle seed.  What has no random numbers, the grid and constant theta, has ONE run there, (None, None, None), which stands beside every particle seed of the others.  "flat grid",
"free grid" and so on, and the grid's replays, "veto grid @B-E", are the numerical reference: they enter reference(), and no gap, step, outcome or gain.

PARTICLES AGAINST GRID (reference): the difference of the RMSE and of the RMSE of the first batch after a change, run by run, and the root mean square distance of the two
trajectories.  THE LIMIT (withheld): where the RMSE, mean over the runs of a stream, differ by more than 0.02 min under an emulator, the particle filter's numbers of that law,
stream and emulator are not used: they are nan in everything but reference(), and so is every mean and difference that needs them.

NO CHANGE POINT GIVEN (nobody, drifting): ours, free and free-q, and the methods with their own detectors.  best = of ALL these configurations of the paper's methods that ran on
the stream under the emulator (E: under each of the five), the one with the lowest RMSE, mean over the runs (E: over the five ensembles too); besides, the best of every method.  It is
chosen on the scored rows, which favours them.  On PAPER and P20 (DIRECT) every configuration with the published detector is set against ours, on R20, R4 and P4, where that detector is outside its
design, the best one alone.
THE RULE of the fourth amendment (RULE, judge, verdicts, overall).  D = RMSE of theirs - RMSE of free, run by run; theirs = best.  On one stream, D being the mean over the runs:
    clear for ours (theirs)   |D| >= 0.05 min, every run has D above (below) 0, |D| >= 2 standard errors over the runs (SD with n - 1, over the root of n)
    level                     |D| <= 0.02 min and 2 standard errors <= 0.05 min
    unclear                   anything else; also a single run, and a number of free that is not used (withheld)
Under E, D of a run is the mean over the five ensembles, and "on" counts the ensembles whose own D, mean over the runs, is on the side of that mean.  overall: clear for one side if
PAPER, P20 and R4 are clear for it under A and under E, there with at least four of the five; free within 0.02 min of the grid is part of it, because it is not used otherwise.
Anything else is unclear, with the reasons.  The rule has no overall "level": level on every stream is unclear too, and said so.  PAPER's runs are particle seeds of one physical
stream.  MODE0 enters no verdict, nor does Ac.
CHANGE BATCHES (cases): whether a method restarted theta in the change batch, later in the segment or never (methods.answers), the share of each and the errors of the change
batches, pooled over the runs of a stream, because one run may have none of a case.

AVERAGES (mean).  One convention: the RMSE of every run, then the mean over runs.  PAPER and MODE0: over the particle seeds, and then, for E, over the ensembles.  Other streams: over the splits of a stream seed, over the stream seeds, over the
ensembles.  Differences are taken run by run, same stream and same particle seed (paired), before any average.  Statistics over ensembles (across): mean, SD (n - 1), smallest,
largest, how many are above and below 0 (a difference of exactly 0 is neither: the recall part where no level comes back).  inside = the SD (n - 1) of the paired differences between the runs of one ensemble, on PAPER between particle seeds, pooled over the
ensembles (root mean square): it is no part of the ensembles' SD and is given beside it.  PAPER is one physical stream whatever the number of runs.

GAPS.  For M = B-E, C-E, RRA matched and emulator e:  whole = M - veto,  filter = M - flat,  recall = flat - veto  (positive: ours has the smaller error).
Interaction = gap under e minus gap under A, e an ensemble or Ac.  Below 0: the better emulator helped THEM more.
THE SPECIFICATION GIVES THREE OUTCOMES AND NO NUMBER that decides between them.  The rule here, fixed before any result (label): "theirs larger" or "ours larger" if the mean
interaction and at least 80 % of the ensembles (16 of 20, v5.21's share) have that sign, otherwise "gains alike".  It says nothing about size: the numbers stand beside it.
Its sentences (sentence) follow the fourth amendment: the whole gap is not called recall, and "widens" or "narrows our advantage" is said only where ours is ahead, the gap above 0,
under A and under E's mean.

DECOMPOSITION, published -> matched -> flat -> veto (chain), RMSE before minus after each step, in both orders of boundaries and prior:
    boundaries first:  published -> boundaries -> both -> fixed -> matched      prior first:  published -> prior -> both -> fixed -> matched
crossed = what the order changes: the step of the boundaries when it comes second minus when it comes first (the same number for the prior).  That part belongs to neither.
E here: the five ensembles that have all cells; the end-to-end contrasts are given for them and for all twenty."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence

import numpy as np

import tools.compare_brpc_plantsim as C
from tools.recall_refit import scores as SC

from . import methods as M
from . import streams as S
from .emulators import A, AC, fail

LEVELS = SC.S.LEVELS
MIDDLE = (10, 25)                                        # minutes
SINCE = ("start", "1", "2", "3", "4+")
AGAINST = ("rmse", "mae", "first", "rev", *(f"rmse n {s}" for s in SINCE))                  # also against the projected target
KEYS = ("rmse", "mae", "first", "rev", "rmse 10-25", "mae 10-25", *(f"{k} {L}" for k in ("rmse", "mae", "bias") for L in LEVELS), *(f"rmse n {s}" for s in SINCE),
        *(f"projected {k}" for k in AGAINST))
DRIFT_KEYS = ("rmse", "mae", "bias")
FEW = ("rmse", "mae", "projected rmse", *(f"rmse n {s}" for s in SINCE))                     # of the contrasts without boundaries
OURS = ("flat", "veto", "constant")
FREE = ("free", "free-q")
GRID = ("flat grid", "veto grid")                        # the numerical reference
FREE_GRID = ("free grid", "free-q grid")
LIMIT = 0.02                                             # minutes
DIRECT = ("PAPER", "P20")
REPLAYED = ("flat", "veto", *GRID)                       # with the methods' alarms
PARTS = {"whole": ("{M} matched", "veto"), "filter": ("{M} matched", "flat"), "recall": ("flat", "veto")}
ORDERS = {"boundaries first": ("published", "boundaries", "both", "fixed", "matched"), "prior first": ("published", "prior", "both", "fixed", "matched")}
STEPS = {("published", "boundaries"): "detected -> true boundaries", ("prior", "both"): "detected -> true boundaries", ("published", "prior"): "prior [3, 21] -> [1, 30]",
         ("boundaries", "both"): "prior [3, 21] -> [1, 30]", ("both", "fixed"): "noise 0.05 -> 0.10", ("fixed", "matched"): "noise 0.10 -> adaptive"}
SENTENCES = {"gains alike": "a better emulator improves all filters similarly and leaves their order largely as it was.",
             "theirs larger": "a better emulator helps this method of theirs more than ours", "ours larger": "a better emulator helps ours more than this method of theirs"}
MOVES = {"theirs larger": "it narrows our advantage under matched information", "ours larger": "it widens our advantage under matched information"}
RULE = dict(least=0.05, errors=2, level=0.02, narrow=0.05)                                  # of the fourth amendment, minutes and standard errors
OURS_CLEAR, THEIRS_CLEAR, LEVEL, UNCLEAR = "clear for ours", "clear for theirs", "level", "unclear"
ONE = (None, None, None)                                 # the run of the grid on PAPER and MODE0
UNDECIDED = "not decided"


# ------------------------------------------------------------------------------------------------------------ one run
def since(e, segments) -> Dict[str, float]:
    """The RMSE of the errors e by batch since the change (module text)."""
    n = np.concatenate([np.full(s["len"], 0) if i == 0 else np.minimum(np.arange(1, s["len"] + 1), 4) for i, s in enumerate(segments)])
    return {f"rmse n {s}": float(np.sqrt((e[n == i] ** 2).mean())) if (n == i).any() else math.nan for i, s in enumerate(SINCE)}


def score(theta, truth, segments, target) -> Dict[str, float]:
    """The scores of a run (module text).  segments: compare_brpc_plantsim.segments_of, the true ones; none (MODE0): DRIFT_KEYS.  target [batches]: the projected target, minutes."""
    if not segments:
        e = np.asarray(theta, float) - np.asarray(truth, float)
        return dict(rmse=float(np.sqrt((e ** 2).mean())), mae=float(np.abs(e).mean()), bias=float(e.mean()))
    m, e = C.metrics(theta, truth, segments), np.asarray(theta, float) - np.asarray(truth, float)
    on = (np.asarray(truth) >= MIDDLE[0] - 1e-9) & (np.asarray(truth) <= MIDDLE[1] + 1e-9)
    out = {k: m[k] for k in ("rmse", "mae", "first", "rev")}
    out.update({"rmse 10-25": float(np.sqrt((e[on] ** 2).mean())), "mae 10-25": float(np.abs(e[on]).mean())})
    out.update({f"{k} {L}": m["level"][str(L)][k] for k in ("rmse", "mae", "bias") for L in LEVELS}, **since(e, segments))
    d = np.asarray(theta, float) - np.asarray(target, float)
    m = C.metrics(theta, target, segments)
    out.update({f"projected {k}": m[k] for k in ("rmse", "mae", "first", "rev")}, **{f"projected {k}": v for k, v in since(d, segments).items()})
    return out


def run_of(u: S.Unit) -> tuple:
    return (u.seed, u.split if u.arm not in S.ONCE else None, u.particle)


def keys(arm: str) -> tuple:
    return DRIFT_KEYS if arm == S.DRIFT else KEYS


# ------------------------------------------------------------------------------------------------------------ averages
def mean(d: Dict[tuple, float]) -> float:
    """Over the splits (PAPER: the particle seeds) of a stream seed, then over the stream seeds."""
    by: Dict = {}
    for (seed, *_), v in d.items():
        by.setdefault(seed, []).append(v)
    return float(np.mean([np.mean(v) for v in by.values()]))


def difference(book: dict, arm: str, terms: Sequence[tuple], key: str) -> Dict[tuple, float]:
    """{run: sum of sign x score} over terms (sign, law, emulator), run by run (module text); a law with the single run ONE stands beside every run of the others."""
    got = [(s, {r: v[key] for r, v in book[arm][law][e].items()}) for s, law, e in terms]
    many = [set(d) for _, d in got if set(d) != {ONE}]
    runs = sorted(many[0]) if many else [ONE]
    if any(set(runs) != m for m in many):
        fail(f"{arm}: {', '.join(f'{law} under {e}' for _, law, e in terms)} are not on the same runs")
    return {r: float(sum(s * (d[ONE] if set(d) == {ONE} else d[r]) for s, d in got)) for r in runs}


def across(v: Sequence[float]) -> Dict[str, float]:
    v = np.asarray(v, float)
    return dict(n=len(v), mean=float(v.mean()), sd=float(v.std(ddof=1)) if len(v) > 1 else math.nan, min=float(v.min()), max=float(v.max()), above=int((v > 0).sum()), below=int((v < 0).sum()))


def inside(ds: Sequence[Dict[tuple, float]]) -> float:
    """The pooled SD between the runs of one emulator (module text)."""
    if any(len(d) < 2 for d in ds):
        return math.nan
    return float(np.sqrt(np.mean([np.var(list(d.values()), ddof=1) for d in ds])))


def contrast(book: dict, arm: str, make, ens: Sequence[str], key: str, others=(A, AC)) -> dict:
    """make(e) -> terms.  {"each": {emulator: value}, "E": statistics over the ensembles, None without any, "inside"}."""
    d = {e: difference(book, arm, make(e), key) for e in (*others, *ens)}
    each = {e: mean(v) for e, v in d.items()}
    return dict(each=each, E=across([each[e] for e in ens]) if ens else None, inside=inside([d[e] for e in ens]) if ens else math.nan, **({"inside A": inside([d[A]])} if A in d else {}))


def sentence(q: dict) -> str:
    """The sentence of an outcome on a whole gap, q = gaps of it (module text)."""
    word, ahead = q["label"], q["gap"]["each"][A] > 0 and q["gap"]["E"]["mean"] > 0
    if word not in MOVES:
        return SENTENCES[word]
    return SENTENCES[word] + (f"; {MOVES[word]}." if ahead else ".")


def label(v: Sequence[float]) -> str:
    """Which of the three outcomes the ensembles' interactions v are (module text); none if a number of our particle filter is not used."""
    v, n = np.asarray(v, float), len(v)
    if not np.isfinite(v).all():
        return UNDECIDED
    return "theirs larger" if v.mean() < 0 and (v < 0).sum() >= SC.needed(n) else "ours larger" if v.mean() > 0 and (v > 0).sum() >= SC.needed(n) else "gains alike"


# ------------------------------------------------------------------------------------------------------------ results
def complete(book: dict, want: Dict[str, Dict[str, Dict[str, set]]]) -> None:
    """Stops unless book holds exactly the runs of want {arm: {law: {emulator: runs}}}, each with every score."""
    for arm, laws in want.items():
        for law, emus in laws.items():
            for e, runs in emus.items():
                got = book.get(arm, {}).get(law, {}).get(e, {})
                if set(got) != runs or any(set(v) != set(keys(arm)) for v in got.values()):
                    fail(f"{arm}, {law} under {e}: {len(got)} of {len(runs)} runs")
        if set(book[arm]) != set(laws) or any(set(book[arm][law]) != set(laws[law]) for law in laws):
            fail(f"{arm}: more laws or emulators than the design has")
    if set(book) != set(want):
        fail("not the streams of the design")


def laws(cells: Sequence[str] = tuple(M.CELLS)) -> List[str]:
    return [f"{m} {c}" for c in cells for m in M.METHODS]


def unaided(book: Optional[dict] = None, arm: str = "") -> List[str]:
    """The laws of the paper's methods with their own detectors: the cells, then the settings; with a book those that ran on the stream."""
    return [w for w in (*laws(M.OWN), *(f"{m} {c}" for m in M.METHODS for c in M.SETTINGS[m])) if book is None or w in book[arm]]


def told(law: str) -> bool:
    """Is this arm given the true change points?"""
    return law in (*OURS, *GRID) or law.partition(" ")[2] in M.TOLD


def gains(book: dict, arm: str, law: str, ens: Sequence[str], key: str) -> dict:
    """The error under A minus that under e: above 0, e is better.  Paired by stream and particle seed."""
    return contrast(book, arm, lambda e: [(1, law, A), (-1, law, e)], ens, key, others=(AC,))


def gaps(book: dict, arm: str, method: str, part: str, ens: Sequence[str], key: str) -> dict:
    a, b = (v.format(M=method) for v in PARTS[part])
    gap = contrast(book, arm, lambda e: [(1, a, e), (-1, b, e)], ens, key)
    inter = contrast(book, arm, lambda e: [(1, a, e), (-1, b, e), (-1, a, A), (1, b, A)], ens, key, others=(AC,))
    return dict(gap=gap, interaction=inter, label=label([inter["each"][e] for e in ens]))


def chain(book: dict, arm: str, method: str, five: Sequence[str], key: str) -> dict:
    """The decomposition in both orders (module text), for A, Ac and the ensembles that have all cells."""
    step = lambda a, b: contrast(book, arm, lambda e: [(1, a, e), (-1, b, e)], five, key)
    law, out = (lambda c: f"{method} {c}"), {}
    for order, cells in ORDERS.items():
        out[order] = [dict(step=STEPS[a, b], **step(law(a), law(b))) for a, b in zip(cells, cells[1:])] + \
            [dict(step="rest of the filter (-> flat)", **step(law("matched"), "flat")), dict(step="recall (flat -> veto)", **step("flat", "veto"))]
    sign = dict(prior=1, both=-1, published=-1, boundaries=1)                       # (prior - both) - (published - boundaries)
    out["crossed"] = contrast(book, arm, lambda e: [(s, law(c), e) for c, s in sign.items()], five, key)
    return out


def ends(book: dict, arm: str, method: str, ens: Sequence[str], key: str) -> dict:
    """The contrasts between endpoints, for these ensembles."""
    law = lambda c: f"{method} {c}"
    pairs = {"published -> matched": (law("published"), law("matched")), "matched -> flat": (law("matched"), "flat"), "flat -> veto": ("flat", "veto"),
             "published -> veto": (law("published"), "veto"), "constant -> flat": ("constant", "flat"), "matched -> constant": (law("matched"), "constant")}
    return {k: contrast(book, arm, lambda e, a=a, b=b: [(1, a, e), (-1, b, e)], ens, key) for k, (a, b) in pairs.items()}


def detected(book: dict, arm: str, method: str, five: Sequence[str], key: str) -> dict:
    """Ours with the method's alarms: the values, the method's own run with these alarms minus ours, and what the known boundaries are worth to ours."""
    out = {w: contrast(book, arm, lambda e, w=w: [(1, w, e)], five, key) for w in (f"{method} prior", f"flat @{method}", f"veto @{method}", "flat", "veto")}
    for w in ("flat", "veto"):
        out[f"{method} - {w}"] = contrast(book, arm, lambda e, w=w: [(1, f"{method} prior", e), (-1, f"{w} @{method}", e)], five, key)
        out[f"{w}: alarms - known"] = contrast(book, arm, lambda e, w=w: [(1, f"{w} @{method}", e), (-1, w, e)], five, key)
    return out


def on_grid(law: str) -> str:
    """The grid's law beside one of the particle filter: "veto @B-E" -> "veto grid @B-E"."""
    w, at, m = law.partition(" @")
    return f"{w} grid{at}{m}"


def reference(book: dict, arm: str, law: str, who: Sequence[str], key: str) -> dict:
    """The grid's value, and the particle filter's minus the grid's of the same emulator, segments and run."""
    return dict(grid=contrast(book, arm, lambda e: [(1, on_grid(law), e)], who, key), difference=contrast(book, arm, lambda e: [(1, law, e), (-1, on_grid(law), e)], who, key))


def references(book: dict, apart: dict, arm: str, law: str, who: Sequence[str]) -> dict:
    """reference for the RMSE and that of the first batch after a change, and "distance": the root mean square distance of the trajectories, mean over the runs (module text).
    apart: {(arm, law, emulator): {run: distance}}"""
    far = {e: mean(apart[arm, law, e]) for e in (A, AC, *who)}
    many = across([far[e] for e in who]) if who else None
    return dict({k: reference(book, arm, law, who, k) for k in ("rmse", *(["rmse n 1"] if arm != S.DRIFT else []))}, distance=dict(each=far, E=many))


def withheld(book: dict) -> tuple:
    """(book with nan for the particle filter's numbers that are not to be used, [[arm, law, emulator, RMSE - the grid's]]) (module text)."""
    out, bad = {arm: {law: dict(emus) for law, emus in laws_.items()} for arm, laws_ in book.items()}, []
    for arm, laws_ in book.items():
        for law in laws_:
            if "grid" in law or on_grid(law) not in laws_:
                continue
            for e, runs in laws_[law].items():
                d = mean(difference(book, arm, [(1, law, e), (-1, on_grid(law), e)], "rmse"))
                if not abs(d) <= LIMIT:
                    bad.append([arm, law, e, d])
                    out[arm][law][e] = {r: {k: math.nan for k in v} for r, v in runs.items()}
    return out, bad


# ------------------------------------------------------------------------------------------------------------ no change point given
def has(book: dict, arm: str, law: str, five: Sequence[str]) -> tuple:
    """(which of A and Ac, the five ensembles or none) a law has on a stream."""
    got = book[arm][law]
    return tuple(e for e in (A, AC) if e in got), tuple(five) if set(five) <= set(got) else ()


def whose(five: Sequence[str]) -> tuple:
    return (A, AC, "E") if five else (A, AC)


def minus(book: dict, arm: str, a: str, b: str, five: Sequence[str], key: str) -> dict:
    """Law a - law b under the emulators that a has."""
    others, ens = has(book, arm, a, five)
    return contrast(book, arm, lambda e: [(1, a, e), (-1, b, e)], ens, key, others)


def best(book: dict, arm: str, five: Sequence[str]) -> Dict[str, Dict[str, str]]:
    """{"A", "Ac", "E" (with ensembles): {"all" and every method: the law with the lowest RMSE; "of": of how many}} (module text)."""
    out = {}
    for who in whose(five):
        rm = {}
        for law in unaided(book, arm):
            if set(five) <= set(book[arm][law]) if who == "E" else who in book[arm][law]:
                rm[law] = float(np.mean([mean({r: v["rmse"] for r, v in book[arm][law][e].items()}) for e in (five if who == "E" else [who])]))
        out[who] = dict({g: min((w for w in rm if g == "all" or w.startswith(f"{g} ")), key=rm.get) for g in ("all", *M.METHODS)}, of=len(rm))
    return out


def judge(d: Dict[tuple, float]) -> dict:
    """The rule on one stream and emulator (module text): D and 2 standard errors in minutes, how many of the runs are on D's side, the word."""
    v, m = np.array(list(d.values()), float), mean(d)
    se = float(v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else math.nan
    side, word = int((np.sign(v) == np.sign(m)).sum()) if m else 0, UNCLEAR
    if np.isfinite(v).all() and len(v) > 1:
        if abs(m) >= RULE["least"] and side == len(v) and abs(m) >= RULE["errors"] * se:
            word = OURS_CLEAR if m > 0 else THEIRS_CLEAR
        elif abs(m) <= RULE["level"] and RULE["errors"] * se <= RULE["narrow"]:
            word = LEVEL
    return dict(D=m, errors=RULE["errors"] * se, side=side, runs=len(v), word=word)


def paired(book: dict, arm: str, law: str, ours: str, who: str, five: Sequence[str]) -> dict:
    """judge on law - ours under "A", "Ac" or "E", where the D of a run is the mean over the ensembles; "on" of "of" ensembles have a D of their own on that side."""
    each = {e: difference(book, arm, [(1, law, e), (-1, ours, e)], "rmse") for e in (five if who == "E" else [who])}
    q = judge({r: float(np.mean([d[r] for d in each.values()])) for r in next(iter(each.values()))})
    return dict(q, on=int(sum(np.sign(mean(d)) == np.sign(q["D"]) != 0 for d in each.values())), of=len(each))


def verdicts(book: dict, arm: str, five: Sequence[str]) -> Dict[str, dict]:
    """{"A", "Ac", "E": judge of the lowest configuration of theirs against free, with its law, among how many it was chosen, and both RMSE} (module text)."""
    out = {}
    for who, top in best(book, arm, five).items():
        value = lambda law: float(np.mean([mean({r: v["rmse"] for r, v in book[arm][law][e].items()}) for e in (five if who == "E" else [who])]))
        out[who] = dict(paired(book, arm, top["all"], "free", who, five), law=top["all"], among=top["of"], theirs=value(top["all"]), ours=value("free"))
    return out


def overall(a: Dict[str, dict], e: Dict[str, dict]) -> dict:
    """The verdict on the three headline streams from verdicts under A and under E, {stream: verdict}: the word, and why it is not clear (module text)."""
    why = [f"{arm} did not run" for arm in S.HEADLINE if arm not in a or arm not in e]
    if not why:
        found = [(arm, t, q) for arm in S.HEADLINE for t, q in ((f"{arm} under A", a[arm]), (f"{arm} under E", e[arm]))]
        for word in (OURS_CLEAR, THEIRS_CLEAR):
            if all(q["word"] == word and q["on"] >= SC.needed(q["of"]) for _, _, q in found):
                return dict(word=word, why=[])
        why = [f"{t}: free is not within {LIMIT} min of the grid" if not math.isfinite(q["D"]) else f"{t}: {q['word']}" + (
            f", with {q['on']} of {q['of']} ensembles on that side" if q["of"] > 1 else "") for _, t, q in found]
    return dict(word=UNCLEAR, why=why)


def nobody(book: dict, arm: str, five: Sequence[str]) -> dict:
    """Everything without given change points on a stream with changes (module text).  known: only where our filter with the known changes ran."""
    top = best(book, arm, five)
    may = [*(laws(M.OWN) if arm in DIRECT else []), *(v["all"] for v in top.values())]
    value = lambda law: (lambda others, ens: {k: contrast(book, arm, lambda e: [(1, law, e)], ens, k, others) for k in KEYS})(*has(book, arm, law, five))
    return dict(best=top, values={law: value(law) for law in (*FREE, *unaided(book, arm))},
                paired={w: {law: {who: paired(book, arm, law, w, who, five) for who in whose(five) if (set(five) if who == "E" else {who}) <= set(book[arm][law])}
                            for law in dict.fromkeys(may)} for w in FREE},
                against={w: {law: {k: minus(book, arm, law, w, five, k) for k in FEW} for law in dict.fromkeys(may)} for w in FREE},
                known={f"{a} - {b}": {k: minus(book, arm, a, b, five, k) for k in FEW} for a, b in (("free", "flat"), ("free-q", "free")) if b in book[arm]})


def drifting(book: dict, apart: dict, five: Sequence[str]) -> dict:
    """The same on MODE0."""
    arm = S.DRIFT
    return dict(values={law: {k: contrast(book, arm, lambda e: [(1, law, e)], five, k) for k in DRIFT_KEYS} for law in (*FREE, *laws(M.DRIFTING))},
                against={w: {law: {k: minus(book, arm, law, w, five, k) for k in DRIFT_KEYS} for law in laws(M.DRIFTING)} for w in FREE},
                known={"free-q - free": {k: minus(book, arm, "free-q", "free", five, k) for k in DRIFT_KEYS}})


def cases(found: Sequence[tuple]) -> dict:
    """{case of methods.CASES: how many true changes, their share, RMSE and MAE of the change batch} of methods.answers, pooled over runs."""
    out = {}
    for c in M.CASES:
        e = np.array([v for k, v in found if k == c], float)
        out[c] = dict(n=len(e), share=len(e) / len(found) if found else math.nan, rmse=float(np.sqrt((e ** 2).mean())) if len(e) else math.nan, mae=float(np.abs(e).mean()) if len(e) else math.nan)
    return out


def pool(found: dict, make) -> dict:
    """{arm: {law: {"A", "Ac", "E": make(the values of found, {(arm, law, emulator): list}, those of all ensembles together)}}}"""
    res: dict = {}
    for (a, law, e), v in found.items():
        res.setdefault(a, {}).setdefault(law, {}).setdefault(e if e in (A, AC) else "E", []).extend(v)
    return {a: {law: {e: make(v) for e, v in es.items()} for law, es in ws.items()} for a, ws in res.items()}


def beside(by: dict, facts: dict, arms: Sequence[str]) -> dict:
    """What the report shows beside results, from summary.gather: mass, alarms, cases {arm: {law: {"A", "Ac", "E": ..}}}, true {arm: true changes}, cost, shares, targets."""
    weight = lambda a, w: {who: v for who in (A, "E") for v in [[x for (b, e, w2), xs in facts["shares"].items() if (b, w2) == (a, w) and (e == A) == (who == A) for x in xs]] if v}
    return dict(mass=pool(by, lambda q: outside(q, None if q[0]["level"] is None else [v["level"] for v in q])), alarms=pool(facts["alarms"], lambda v: float(np.mean(v))),
                cases=pool({k: v for k, v in facts["answers"].items() if k[0] != S.DRIFT}, lambda v: cases([x for run in v for x in run])), true=facts["true"], cost=facts["cost"],
                shares={a: {w: {who: np.mean(v, 0).tolist() for who, v in weight(a, w).items()} for w in ("weights", "weights grid")} for a in arms},
                targets={a: {e: {L: float(np.mean([g[L] for g in v])) for L in v[0]} for (b, e), v in facts["targets"].items() if b == a} for a in arms if a != S.DRIFT})


def results(full: dict, apart: dict, arms: Sequence[str], ens: Sequence[str], five: Sequence[str]) -> dict:
    """Everything the report shows but what is in beside, by stream; ens: all ensembles, five: those with all cells.  Where nobody was told the change points (stages 1 and 2): nobody,
    verdicts, reference, withheld alone.  apart: see references."""
    out, (book, bad) = {}, withheld(full)
    for arm in arms:
        if arm == S.DRIFT:
            out[arm] = dict(drifting(book, apart, five), reference={w: references(full, apart, arm, w, five) for w in FREE}, withheld=[v[1:] for v in bad if v[0] == arm])
            continue
        out[arm] = dict(nobody=nobody(book, arm, five), verdicts=verdicts(book, arm, five), withheld=[v[1:] for v in bad if v[0] == arm],
                        reference={w: references(full, apart, arm, w, five) for w in FREE})
        if "flat" not in book[arm]:
            continue
        end, rest = [*laws(M.ENDPOINTS), *OURS], [*laws(M.OTHERS), *(f"{w} @{m}" for m in M.METHODS for w in ("flat", "veto"))]
        value = lambda law, who, k: contrast(book, arm, lambda e: [(1, law, e)], who, k)
        out[arm].update(
            values={law: {k: value(law, who, k) for k in KEYS} for laws_, who in ((end, ens), (rest, five)) for law in laws_},
            reference={law: references(full, apart, arm, law, who) for law, who in [(w, five) for w in FREE] + [(w, ens) for w in OURS[:2]] + [(f"{w} @{m}", five) for m in M.METHODS for w in OURS[:2]]},
            gains={law: {k: gains(book, arm, law, who, k) for k in KEYS} for laws_, who in ((end, ens), (rest, five)) for law in laws_},
            gaps={m: {part: {k: gaps(book, arm, m, part, ens, k) for k in KEYS} for part in PARTS} for m in M.METHODS},
            chains={m: {k: chain(book, arm, m, five, k) for k in KEYS} for m in M.METHODS},
            ends={who: {m: {k: ends(book, arm, m, v, k) for k in KEYS} for m in M.METHODS} for who, v in (("all", ens), ("five", five))},
            detected={m: {k: detected(book, arm, m, five, k) for k in KEYS} for m in M.METHODS})
    return out


# ------------------------------------------------------------------------------------------------------------ the mass outside [1, 30] min
def outside(runs: Sequence[dict], level) -> dict:
    """Of the runs of one method, cell and emulator on one stream.  runs: outside, low, high per batch; level: per batch and run, None on MODE0."""
    m, lv = np.array([r["outside"] for r in runs], float), np.array(level) if level is not None else None
    return dict(mean=float(m.mean()), worst=float(m.max()), share=float((m > 0.01).mean()), low=float(min(min(r["low"]) for r in runs)),
                high=float(max(max(r["high"]) for r in runs)), level={str(L): float(m[lv == L].mean()) for L in LEVELS} if lv is not None else None)
