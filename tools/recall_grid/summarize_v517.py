"""Summary of v5.17, numerical audit of the moving grid filter (specification docs/notes/v517_spec.md, binding; records gen_v517.py, arms arms.py,
timing timing.py).  Run from the repository root:

    python -m tools.recall_grid.summarize_v517 [--dir figs/recall/s17/v5.17] [--out FOLDER, default --dir]
    python -m tools.recall_grid.summarize_v517 --dir <runs> --dev        (a development set; never written to the study folder, not printed)

Exploratory.  Fresh streams with SYNTHETIC RESPONSES of our own emulator; the historical rows were seen before and have no role in a reading.
Input: the folder's manifest.json, one JSON per run, timing.json.  Stops if the specification is not the text of the launch, or, naming the
run, if one is missing, carries another manifest key, or: its queries, truths or stream numbers are not the design's; the rule fires elsewhere
than where a window is within eps; a law that does not borrow is not flat's; values are missing; a coverage flag contradicts its interval; the
standard arm is not the existing implementation in every number of every repetition at n <= 6; an arm differs between two boundary conditions
of a stream before the first true change.
Arms: grid1201 (the candidate), grid4801 (numerical reference), the particle filters gen_v517.ARMS (pf1024 = the standard) and existing.  Laws:
flat; veto = 0.75 history + 0.25 flat where the rule fires and the arm's own evidence lets it (grid: Z(H) / Z(U) > 1/3; particles: v5.8's lam >
1/3), decided at n = 1 .. 6 and then kept, else flat.
Settings: part x boundary condition.  Fresh: four true, four delayed, four missed, drift; the last three are the families of reading 3.
Scores of one repetition on one stream (posterior mean against the truth, minutes):  RMSE over the scored batches (from the first true change on
where boundaries are late or missed, v5.16's rule; otherwise all);  early first / revisit MAE: n <= 3 of the segments whose level is new
(without the stream's first segment) / was seen before (true boundaries only);  coverage: share of the scored batches at 5-25 min whose truth
is in the 95 % interval.  Always: score each repetition, average the repetitions, then the stream seeds.
Readings, flat and veto separately, tolerance 1e-9 (nan fails), point values; all four are required:
  1  grid1201 against grid4801, fresh settings pooled (every batch):  root mean square difference of the posterior means <= 0.005 min;  99th
     percentile of the absolute differences of the interval ends (both ends pooled) <= 0.01 min;  equal vetoes at >= 99.5 % of the fired
     queries (n <= 6: later batches keep that decision).  veto: each grid with its own decisions.
  2  four true against the standard:  RMSE, early first-visit MAE and early revisit MAE higher by at most 0.01 min; coverage lower by <= 0.01.
  3  T = mean over the three families of [mean RMSE of the grid / mean RMSE of the standard] <= 0.95;  the upper end of its 95 % interval < 1
     (percentiles over resamples of the stream seeds, the same seeds for both arms and for all families);  in each family the grid's mean
     RMSE <= 1.02 x the lowest one of the six particle arms.
  4  time of the grid / time of the efficient 1,024 filter <= 1 (timing.py: sum over the timed streams of all four fresh settings).
What the outcome means (specification): 1 fails: the numerical comparison is invalid; another one fails: the grid stays a reference only; no
retuning.  All four hold: the grid is supported as the scalar implementation of the same filter in new code, no more.
Share of the gap closed by another particle arm a: (1 - T_a) / (1 - T); no limit in the specification, so no verdict.
Without a role: recovery by lag after a change (root mean square error over streams, changes and repetitions), redraws, effective sample
size, vetoes against the grid's, latency, memory, every historical setting."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, Sequence

import numpy as np

from calib.recall import dim_screen as D
from calib.recall import summarize_v58 as S8
from tools.recall_const import arms as A16
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore.common import f4, sg, table, ti, yn

from . import exact as E
from . import gen_v517 as G
from . import run_v517 as RUN
from . import timing as TM

VERSION = "v5.17 summary"
LIMITS = dict(mean=0.005, ends=0.01, vetoes=0.995, worse=0.01, coverage=0.01, ratio=0.95, upper=1.0, best=1.02, time=1.0)
EARLY = 3
CAND, REF, STANDARD, EXISTING = "grid1201", "grid4801", G.STANDARD, G.EXISTING
PARTICLES = tuple(G.ARMS)
CELLS = (CAND, REF, *PARTICLES, EXISTING)
LAWS = ("flat", "veto")
TRUE = ("four", "true")
FAMILIES = (("four", "delayed"), ("four", "missed"), ("drift", "uninterrupted"))
FRESH = (TRUE, *FAMILIES)
HISTORICAL = tuple((p, c) for p in ("R4", "R20", "P4", "P20", "mode0") for c in G.CONDITIONS[p])
SCORES = ("rmse", "first", "rev", "coverage")
NAME = {CAND: "grid 1,201", REF: "grid 4,801", "pf512": "PF 512", "pf1024": "PF 1,024 (standard)", "pf1201": "PF 1,201", "pf4096": "PF 4,096",
        "pf1024 ancestors": "PF 1,024, stratified ancestors", "pf1024 redraws": "PF 1,024, stratified redraws", EXISTING: "existing, 1,024"}
skey = lambda f: f"{f[0]}, {f[1]}"


# ------------------------------------------------------------------------------------------------------------ records
def check(rec: dict, key: tuple) -> list:
    """What is wrong with a record (module text)."""
    part, seed, split = key
    st, q = G.make(part, seed, split), rec["queries"]
    want = {c: [] for c in ("condition", "seg", "visit", "t", "n", "theta", "scored", "lag", "told")}
    cut = {}
    for cond in G.CONDITIONS[part]:
        segs, lab = G.labels(st, cond)
        cut[cond] = [t for t, _ in segs[1:]]
        for x in lab:
            for c in want:
                want[c].append(x[c])
    N = len(want["t"])
    if set(q) != set(G.COLS) or any(len(v) != N for v in q.values()) or any(q[c] != v for c, v in want.items() if c != "theta"):
        return ["queries not those of the design"]
    if np.abs(np.array(q["theta"]) - np.array(want["theta"])).max() > M.ERR_TOL:
        return ["theta* is not the design's"]
    laws = lambda z: [z["flat"], z["borrow"]]
    if set(rec["grid"]) != {str(p) for p in E.POINTS} or set(rec["pf"]) != {*G.ARMS, EXISTING} or any(len(v) != G.REPS for v in rec["pf"].values()):
        return ["arms or repetitions not those of the design"]
    cells = {f"grid{p}": [z] for p, z in rec["grid"].items()}
    cells.update(rec["pf"])
    if any(len(v) != N for reps in cells.values() for z in reps for w in laws(z) for v in w.values()):
        return ["queries not those of the design"]
    bad = []
    if (rec["sids"], rec["changes"], rec["boundaries"]) != (G.sids(part, seed, getattr(st, "label", None)), st.changes, cut):
        bad.append("stream numbers, changes or boundaries not the design's")
    if rec["synthetic_response"] is not (part in ("four", "drift")) or rec["facts"] != json.loads(json.dumps(D._clean(st.facts))):
        bad.append("not the stream of its name")
    fired, n, th, seg = np.array(q["fired"], bool), np.array(q["n"]), np.array(q["theta"]), segment_keys(q)
    d2, on = np.array([M.NAN if v is None else v for v in q["d2"]], float), np.array([v is not None for v in q["d2"]])
    if (fired[on] != (d2[on] <= C.EPS ** 2)).any() or (fired[on] != (np.array(q["win"])[on] > 0)).any() or (
            A16.frozen(n, np.where(on, fired, False), seg) != fired).any():
        bad.append("the rule does not fire exactly where a window is within eps")
    for a, reps in cells.items():
        for r, z in enumerate(reps):
            f, b = ({k: np.array([M.NAN if x is None else x for x in w[k]], float) for k in G.STATS} for w in laws(z))
            who = f"{a}" + f", repetition {r}" * (len(reps) > 1)
            if not all(np.isfinite(v).all() for w in (f, b) for v in w.values()):
                bad.append(f"{who}: missing values")
                continue
            if any((b[k][~fired] != f[k][~fired]).any() for k in G.STATS):
                bad.append(f"{who}: does not borrow and is not flat")
            if [v is None for v in z["borrow"]["ev"]] != (~fired).tolist():
                bad.append(f"{who}: evidence missing, or present where the rule does not fire")
            for w in (f, b):
                inside = np.minimum(th - w["q025"], w["q975"] - th)
                if (np.where(np.abs(inside) > 2e-6, inside > 0, w["cov"] > 0) != (w["cov"] > 0)).any() or (w["q025"] > w["q975"]).any():
                    bad.append(f"{who}: coverage flags contradict the intervals")
                    break
    six = [i for i in range(N) if n[i] <= C.M_WIN]
    if any(z[law][k][i] != o[law][k][i] for z, o in zip(rec["pf"][STANDARD], rec["pf"][EXISTING]) for law in ("flat", "borrow")
           for k in o[law] for i in six):
        bad.append("the standard arm is not the existing implementation at n <= 6")
    if st.changes:
        at = {(c, t): i for i, (c, t) in enumerate(zip(q["condition"], q["t"]))}
        first = [[at[c, t] for t in range(st.changes[0])] for c in G.CONDITIONS[part]]
        if any([v[i] for i in ix] != [v[i] for i in first[0]] for ix in first[1:] for reps in cells.values() for z in reps for w in laws(z)
               for v in w.values()):
            bad.append("an arm differs between boundary conditions before the first true change")
    return bad


def segment_keys(q: dict) -> list:
    """One key per query segment (the veto freezes within it)."""
    return list(zip(q["condition"], q["seg"]))


def load(folder, is_study: bool) -> tuple:
    """(manifest, {(part, seed, split id): record}, timing) of a folder, everything checked (module text)."""
    m = C.read_manifest(folder)
    if m.get("study") != G.STUDY or m.get("development") is not (not is_study):
        C.fail(f"{folder}/manifest.json: a {'development' if m.get('development') else 'study'} manifest of {m.get('study')}; asked: the "
               f"{'study' if is_study else 'development'} set of {G.STUDY}")
    if (m.get("spec") or {}).get("sha256") != C.sha256(C.ROOT / G.SPEC):
        C.fail(f"{G.SPEC} is not the text of the launch (sha256 in {folder}/manifest.json): the verdict is given by the specification the runs were "
               "started with")
    if m.get("design") != json.loads(json.dumps(RUN.design())):
        C.fail(f"{folder}/manifest.json: the design is not this code's")
    if is_study and m["runs"] != sorted([*G.runs().values(), RUN.TIMING]):
        C.fail(f"{folder}/manifest.json does not list the study's runs")
    miss = [n for n in m["runs"] if not (Path(folder) / f"{n}.json").is_file()]
    if miss:
        C.fail(f"{len(miss)} of {len(m['runs'])} runs missing in {folder}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out, timing = {}, None
    for n in m["runs"]:
        try:
            rec = json.loads((Path(folder) / f"{n}.json").read_text(encoding="utf-8"))
        except ValueError as e:
            C.fail(f"{n}.json is not readable JSON: {e}")
        same = dict(study=G.STUDY, version=G.VERSION, manifest=m["key"], development=not is_study)
        if n == RUN.TIMING:
            timing = rec
            bad = [f"{k} not of this run" for k, v in dict(same, part=RUN.TIMING, seeds=RUN.timed(m), repeats=TM.REPEATS).items() if rec.get(k) != v]
            bad = bad or check_timing(rec)
        else:
            key = RUN.parse(n)
            bad = [f"{k} not of this run" for k, v in dict(same, part=key[0], seed=key[1], split=key[2], reps=G.REPS).items() if rec.get(k) != v]
            bad = bad or check(rec, key)
            out[key] = rec
        if bad:
            C.fail(f"{n}.json is not that run: " + "; ".join(bad))
    return m, out, timing


def check_timing(t: dict) -> list:
    keys = [f"{p} {c} s{s}" for s in t["seeds"] for p, c in TM.SETTINGS]
    bad = ["passes missing"] * any(sorted(z.get(i, {})) != sorted(keys) or any(len(v) != t["repeats"] or min(v) <= 0 for v in z[i].values())
                                   for z in (t["wall"], t["cpu"]) for i in TM.IMPLEMENTATIONS)
    th = t["threads"]
    return bad + ["more than one thread"] * (th["torch"] != 1 or any(th[k] != "1" for k in TM.THREADS))


# ------------------------------------------------------------------------------------------------------------ scores
class Cells:
    """The laws of one record (module text): est, lo, hi, cov, err [repetitions, queries] per (arm, law); law "borrow" = as if every veto let it;
    use[arm] = its vetoes; ess and redraws of the particle arms; the query columns as arrays."""

    def __init__(self, rec: dict):
        q = rec["queries"]
        num = lambda v: np.array([M.NAN if x is None else x for x in v], float)
        self.q = {c: np.array(v) if c in ("condition", "visit", "fired") else num(v) for c, v in q.items()}
        self.z, self.use, self.aux = {}, {}, {}
        seg, n, fired = segment_keys(q), self.q["n"].astype(int), self.q["fired"].astype(bool)
        cells = {**{f"grid{p}": [z] for p, z in rec["grid"].items()}, **rec["pf"]}
        for a, reps in cells.items():
            grid = a.startswith("grid")
            ev = [[(-np.inf if grid else 0.0) if v is None else v for v in z["borrow"]["ev"]] for z in reps]
            self.use[a] = np.array([A16.borrows(n, fired, e, seg) if grid else S8.veto_choice(n, fired, e, seg) for e in ev])
            self.aux[a, "ev"] = np.array(ev, float)
            for k in ("ess", "redraws", "near"):
                for law in ("flat", "borrow"):
                    if k in reps[0][law]:
                        self.aux[a, k, law] = np.array([num(z[law][k]) for z in reps])
            for k, s in dict(est="mean", lo="q025", hi="q975", cov="cov").items():
                f, b = (np.array([num(z[law][s]) for z in reps]) for law in ("flat", "borrow"))
                self.z[a, "flat", k], self.z[a, "borrow", k], self.z[a, "veto", k] = f, b, np.where(self.use[a], b, f)
        for a in cells:
            for law in ("flat", "borrow", "veto"):
                self.z[a, law, "err"] = np.abs(self.z[a, law, "est"] - self.q["theta"])

    def score(self, cond: str) -> dict:
        """{(arm, law, score): one value per repetition} of a boundary condition."""
        on, q = self.q["condition"] == cond, self.q
        s, early = on & (q["scored"] == 1), on & (q["n"] <= EARLY)
        sets = dict(first=early & (q["visit"] == "first"), rev=early & (q["visit"] == "rev"), coverage=s & (q["theta"] >= 5) & (q["theta"] <= 25))
        mean, out = lambda x: x.mean(1) if x.shape[1] else np.full(len(x), M.NAN), {}
        for a in self.use:
            for law in LAWS:
                e = self.z[a, law, "err"]
                out[a, law, "rmse"] = np.sqrt(mean(e[:, s] ** 2))
                for k in ("first", "rev"):
                    out[a, law, k] = mean(e[:, sets[k]])
                out[a, law, "coverage"] = mean(self.z[a, law, "cov"][:, sets["coverage"]])
        return out


def scores(X: Dict[tuple, Cells], setting: tuple) -> dict:
    """{(arm, law, score): [stream seeds]} of a setting: every repetition scored, then averaged."""
    part, cond = setting
    each = [X[k].score(cond) for k in sorted(k for k in X if k[0] == part)]
    return {k: np.array([z[k].mean() for z in each]) for k in each[0]}


# ------------------------------------------------------------------------------------------------------------ measures
def numerics(X: Dict[tuple, Cells], settings: Sequence[tuple]) -> dict:
    """grid1201 against grid4801 over the settings (reading 1): per law; "borrow": the borrowing filters where the rule fires, whatever the vetoes."""
    here = [(R, R.q["condition"] == c) for p, c in settings for k, R in X.items() if k[0] == p]
    fired, out = [m & R.q["fired"].astype(bool) for R, m in here], {}
    for law in ("flat", "veto", "borrow"):
        on = fired if law == "borrow" else [m for _, m in here]
        diff = lambda k: np.concatenate([(R.z[CAND, law, k] - R.z[REF, law, k])[0, m] for (R, _), m in zip(here, on)])
        d, e = diff("est"), np.abs(np.concatenate([diff("lo"), diff("hi")]))
        out[law] = dict(batches=int(d.size), **(dict(rms=float(np.sqrt((d ** 2).mean())), largest=float(np.abs(d).max()),
                                                     ends=float(np.quantile(e, 0.99)), ends_largest=float(e.max())) if d.size else
                                                dict.fromkeys(("rms", "largest", "ends", "ends_largest"), M.NAN)))
    same = np.concatenate([(R.use[CAND] == R.use[REF])[0, m & (R.q["n"] <= C.M_WIN)] for (R, _), m in zip(here, fired)])
    out["vetoes"] = dict(fired=int(same.size), equal=int(same.sum()), share=float(same.mean()) if same.size else M.NAN)
    return out


def setting(X: Dict[tuple, Cells], f: tuple, W) -> dict:
    """Every arm's scores in a setting, with its difference and ratio to the standard (paired over the stream seeds)."""
    s, out = scores(X, f), {}
    for law in LAWS:
        for a in CELLS:
            z = {}
            for k in SCORES:
                x, r = s[a, law, k], s[STANDARD, law, k]
                z[k] = dict(value=float(x.mean()), streams=x.tolist(), diff=M.tint(x - r))
            x, r = s[a, law, "rmse"], s[STANDARD, law, "rmse"]
            z["ratio"] = dict(value=float(x.mean() / r.mean()), ci=M.boot(lambda w: (w @ x) / (w @ r), W))
            out.setdefault(law, {})[a] = z
    return dict(streams=len(s[STANDARD, "flat", "rmse"]), laws=out)


def families(S: Dict[str, dict], W) -> dict:
    """Reading 3 and the share of the gap closed: T of every arm with its interval; per family the best particle arm."""
    out = {}
    for law in LAWS:
        x = {a: np.array([S[skey(f)]["laws"][law][a]["rmse"]["streams"] for f in FAMILIES]) for a in CELLS}                      # [families, seeds]
        T = lambda a, w: ((x[a] @ w.T) / (x[STANDARD] @ w.T)).mean(0)
        one = np.ones((1, x[CAND].shape[1]))
        z = {a: dict(value=float(T(a, one)[0]), ci=M.boot(lambda w, a=a: T(a, w), W)) for a in CELLS}
        share = lambda a, w: (1.0 - T(a, w)) / (1.0 - T(CAND, w))
        with np.errstate(invalid="ignore", divide="ignore"):
            for a in CELLS:
                z[a]["closed"] = dict(value=float(share(a, one)[0]), ci=M.boot(lambda w, a=a: share(a, w), W))
        best = {}
        for i, f in enumerate(FAMILIES):
            low = min(PARTICLES, key=lambda a: x[a][i].mean())
            best[skey(f)] = dict(arm=low, rmse=float(x[low][i].mean()), ratio=float(x[CAND][i].mean() / x[low][i].mean()))
        out[law] = dict(arms=z, best=best)
    return out


LAGS = (0, 1, 2, 3, 4, 5)


def recovery(X: Dict[tuple, Cells], f: tuple, told: int) -> dict:
    """Root mean square error by lag after the true changes with this mark (told 1: given to the arms, in time or late; 0: missed), and the share of
    the standard's extra squared error over the grid's that falls in the first two batches."""
    part, cond = f
    Rs, out = [R for k, R in sorted(X.items(), key=lambda v: str(v[0])) if k[0] == part], {}
    for law in LAWS:
        z = {}
        for a in CELLS:
            sq = lambda m: np.concatenate([(R.z[a, law, "err"] ** 2)[:, (R.q["condition"] == cond) & (R.q["told"] == told) & m(R.q["lag"])].ravel()
                                           for R in Rs])
            v = [sq(lambda g, i=i: g == i) for i in LAGS] + [sq(lambda g: g > LAGS[-1])]
            z[a] = dict(rms=[float(np.sqrt(x.mean())) if x.size else M.NAN for x in v], sums=[float(x.sum()) / len(Rs[0].use[a]) for x in v])
        extra = np.array(z[STANDARD]["sums"]) - np.array(z[CAND]["sums"])
        out[law] = dict(arms={a: x["rms"] for a, x in z.items()}, first_two=float(extra[:2].sum() / extra.sum()) if extra.sum() else M.NAN)
    return out


def sampling(X: Dict[tuple, Cells], f: tuple) -> dict:
    """Redraws and effective sample sizes of the particle arms (flat; ess_borrow: the borrowing filter where the rule fires) over all transitions,
    and over those into the first batch after a change the arm was not told in time."""
    part, cond = f
    here = [(R, R.q["condition"] == cond) for k, R in X.items() if k[0] == part]
    moved, jump = [m & (R.q["n"] > 1) for R, m in here], [m & (R.q["n"] > 1) & (R.q["lag"] == 0) for R, m in here]
    fired, out = [m & R.q["fired"].astype(bool) for R, m in here], {}
    q = lambda v, p: float(np.quantile(v, p)) if v.size else M.NAN
    mean = lambda v: float(v.mean()) if v.size else M.NAN
    for a in PARTICLES:
        cat = lambda k, law, on: np.concatenate([R.aux[a, k, law][:, m].ravel() for (R, _), m in zip(here, on)])
        ess = cat("ess", "flat", moved)
        out[a] = dict(redraws=mean(cat("redraws", "flat", moved)), none=mean(cat("near", "flat", moved) == 0),
                      none_jump=mean(cat("near", "flat", jump) == 0), ess=q(ess, 0.5), ess_low=q(ess, 0.05),
                      ess_jump=q(cat("ess", "flat", jump), 0.5), ess_borrow=q(cat("ess", "borrow", fired), 0.5))
    return out


def empty(arm: str) -> float:
    """The chance that a transition puts no redrawn particle into a given minute of the box (away from its edges).  Independent redraws:
    (1 - h / 29)^M.  K stratified ones: strata of s = 29 / K minutes; 1 - 1 / s if the minute lies in one stratum, on average over its position
    1 - 1 / s + 1 / (6 s^3)."""
    m, scheme = G.ARMS[arm]
    h, box = C.context().S["h"], 29.0
    if scheme != "redraws":
        return (1.0 - h / box) ** m
    k = math.floor(m * h)
    one = lambda s: 1.0 - 1.0 / s + 1.0 / (6.0 * s ** 3)
    return one(box / k) + (m * h - k) * (one(box / (k + 1)) - one(box / k))


def vetoes(X: Dict[tuple, Cells], f: tuple) -> dict:
    """Fired queries n <= 6 of a setting, how many the grid borrows, and per arm the share decided as the grid does."""
    part, cond = f
    here = [(R, (R.q["condition"] == cond) & R.q["fired"].astype(bool) & (R.q["n"] <= C.M_WIN)) for k, R in X.items() if k[0] == part]
    n = sum(int(m.sum()) for _, m in here)
    equal = lambda a: float(np.concatenate([(R.use[a] == R.use[CAND])[:, m].ravel() for R, m in here]).mean()) if n else M.NAN
    return dict(fired=n, borrowed=sum(int(R.use[CAND][0, m].sum()) for R, m in here), equal={a: equal(a) for a in CELLS})


def clock(t: dict) -> dict:
    """The sums of timing.py per implementation, by setting and in all, and the ratios to the efficient filter."""
    med = lambda z: {k: float(np.median(v)) for k, v in z.items()}
    by = lambda z, p, c: sum(v for k, v in z.items() if k.startswith(f"{p} {c} s"))
    out = {}
    for i in TM.IMPLEMENTATIONS:
        w, u = med(t["wall"][i]), med(t["cpu"][i])
        each = [sum(v[r] for v in t["wall"][i].values()) for r in range(t["repeats"])]
        out[i] = dict(seconds=sum(w.values()), cpu=sum(u.values()), settings={skey(f): by(w, *f) for f in TM.SETTINGS}, repeats=each)
    r = out[TM.READ[1]]
    for z in out.values():
        z["ratio"] = z["seconds"] / r["seconds"]
        z["ratios"] = {k: v / r["settings"][k] for k, v in z["settings"].items()}
        z["ratio_repeats"] = [a / b for a, b in zip(z["repeats"], r["repeats"])]
    return out


def measures(X: Dict[tuple, dict], timing: dict) -> dict:
    Y = {k: Cells(r) for k, r in X.items()}
    seeds = {p: len([k for k in Y if k[0] == p]) for p in G.PARTS}
    W = {p: M.boot_weights(n, 517) for p, n in seeds.items()}                   # the same resamples in every fresh part: the seeds are the same
    if [k[1] for k in sorted(k for k in Y if k[0] == "four")] != [k[1] for k in sorted(k for k in Y if k[0] == "drift")]:
        C.fail("the fresh parts do not have the same seeds")
    S = {skey(f): setting(Y, f, W[f[0]]) for f in (*FRESH, *HISTORICAL)}
    lag = {f"{skey(f)}: {w}": recovery(Y, f, t) for f, t, w in ((("four", "delayed"), 1, "every change"), (("four", "missed"), 0, "missed changes"),
                                                               (("four", "missed"), 1, "told changes"))}
    return dict(streams=seeds, numerics=dict(fresh=numerics(Y, FRESH), **{skey(f): numerics(Y, [f]) for f in (*FRESH, *HISTORICAL)}),
                settings=S, families=families(S, W["four"]), recovery=lag, sampling={skey(f): sampling(Y, f) for f in FRESH},
                vetoes={skey(f): vetoes(Y, f) for f in (*FRESH, *HISTORICAL)}, time=clock(timing))


# ------------------------------------------------------------------------------------------------------------ readings
def conditions(Y: dict) -> list:
    """The conditions of the four readings in order (module text)."""
    out, L = [], LIMITS
    add = lambda r, law, what, v, op, lim, **more: out.append(dict(M.cond(r, law, what, v, op, lim), **more))
    N = Y["numerics"]["fresh"]
    for law in LAWS:
        z = N[law]
        add("1", law, "RMS difference of the posterior means, min", z["rms"], "<=", L["mean"])
        add("1", law, "99th percentile of the interval-end differences, min", z["ends"], "<=", L["ends"])
    add("1", "veto", "equal vetoes among the fired queries, n <= 6", N["vetoes"]["share"], ">=", L["vetoes"])
    for law in LAWS:
        z = Y["settings"][skey(TRUE)]["laws"][law][CAND]
        for k, what in (("rmse", "RMSE"), ("first", "early first-visit MAE"), ("rev", "early revisit MAE")):
            add("2", law, f"{what}, true boundaries: grid minus standard, min", z[k]["diff"]["mean"], "<=", L["worse"], diff=z[k]["diff"])
        d = z["coverage"]["diff"]
        add("2", law, "coverage, 5-25 min, true boundaries: standard minus grid", -d["mean"], "<=", L["coverage"],
            diff=dict(d, mean=-d["mean"], lo=-d["hi"], hi=-d["lo"]))
    for law in LAWS:
        z = Y["families"][law]
        t = z["arms"][CAND]
        add("3", law, "mean RMSE ratio to the standard over the three families", t["value"], "<=", L["ratio"], ci=t["ci"])
        add("3", law, "upper end of its 95 % interval", t["ci"][1], "<", L["upper"])
        for f, b in z["best"].items():
            add("3", law, f"RMSE over the best particle arm's, {f}", b["ratio"], "<=", L["best"], best=b["arm"])
    t = Y["time"][TM.READ[0]]
    add("4", "both", "time over the efficient 1,024 filter's, all fresh settings", t["ratio"], "<=", L["time"], repeats=t["ratio_repeats"])
    return out


def readings(Y: dict) -> dict:
    k = conditions(Y)
    met = {r: all(x["met"] for x in k if x["reading"] == r) for r in "1234"}
    failed = [r for r in met if not met[r]]
    if "1" in failed:
        said = "reading 1 fails: the numerical comparison is invalid" + (f" (readings {', '.join(failed[1:])} fail too)" if failed[1:] else "")
    elif failed:
        said = f"reading{'s' * (len(failed) > 1)} {', '.join(failed)} fail{'s' * (len(failed) == 1)}: the grid stays a reference only"
    else:
        said = ("all four readings hold: the grid is supported as the scalar implementation of the same filter in new code; nothing follows about "
                "retrieval, several calibration parameters, or v5.12, which keeps its particle filter")
    return dict(conditions=k, met=met, failed=failed, passes=not failed, verdict=said + ". No retuning.")


# ------------------------------------------------------------------------------------------------------------ output
iv = lambda v: f"[{f4(v[0])}, {f4(v[1])}]"
pct = lambda v: "-" if v is None or not np.isfinite(v) else f"{100.0 * v:.0f} %"
five = lambda v: "-" if not np.isfinite(v) else f"{v:.5f}"
three = lambda v: "-" if not np.isfinite(v) else f"{v:.3f}"
ratio = lambda x: f"{f4(x['value'])} {iv(x['ci'])}"


def cond_text(c: dict) -> str:
    """The value with what stands beside it: paired interval over the stream seeds, bootstrap interval, best arm, repeats."""
    v = five(c["value"]) if c["reading"] == "1" else sg(c["value"]) if c["reading"] == "2" else f4(c["value"])
    if "diff" in c:
        return f"{v} [{sg(c['diff']['lo'])}, {sg(c['diff']['hi'])}]"
    if "ci" in c:
        return f"{v} {iv(c['ci'])}"
    if "best" in c:
        return f"{v} (best: {NAME[c['best']]})"
    return v + (f" (single repeats {', '.join(f4(x) for x in c['repeats'])})" if "repeats" in c else "")


def closed(Y: dict, law: str) -> str:
    z = Y["families"][law]["arms"]
    return ", ".join(f"{NAME[a]} {pct(z[a]['closed']['value'])}" for a in ("pf1024 ancestors", "pf1024 redraws", "pf4096"))


def top(Y: dict, V: dict, dev: str, m: dict) -> list:
    """Verdict, what was run, the readings, their scope, who gets the credit."""
    n, said = Y["streams"], V["verdict"][0].upper() + V["verdict"][1:]
    md = ["# v5.17: numerical audit of the moving grid filter (exploratory)", "", (f"**{dev}** " if dev else "") + f"**{said}**", "",
          f"Runs: {n['four']} fresh seeds (four rows per batch under three kinds of boundaries, and a drifting stream of 20 rows per batch: "
          f"SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2)); historical rows, no role: {', '.join(f'{n[a]} {a}' for a in G.REAL)}, "
          f"{n['mode0']} times mode 0 (one data set). {G.REPS} repetitions of every particle arm. Specification {G.SPEC}; definitions "
          "tools/recall_grid/summarize_v517.py.", "",
          "One model, several implementations. Minutes. flat = no history; veto = 0.75 history + 0.25 flat where the arm's own evidence lets it. "
          "Every repetition is scored, then averaged, then the stream seeds.", "", "## Readings (all four required; point values decide)", "",
          "- " + ", ".join(f"reading {r}: **{yn(k)}**" for r, k in V["met"].items())]
    md += table(["reading", "law", "what", "limit", "value", "met"],
                [[c["reading"], c["setting"], c["what"], f"{c['op']} {c['limit']:g}", cond_text(c), yn(c["met"])] for c in V["conditions"]])
    alone = Y["time"][TM.READ[0]]["ratios"][skey(FAMILIES[2])]
    return md + [
        "In brackets: 95 % intervals over the stream seeds (readings 2 and 3), the single repeats (reading 4). They have no role except the upper "
        "end in reading 3. Reading 2 is asked of the fresh streams with true boundaries, the only such setting with a role; the historical ones "
        "are at the end. Reading 4 is asked of the four fresh settings together; in the drifting stream alone, without memory, the ratio is "
        f"{f4(alone)}.", "",
        "Share of the grid's gain over the standard that other particle filters reach (no limit, no verdict): " + "; ".join(
            f"{law}: {closed(Y, law)}" for law in LAWS) + ". What stratification reaches is credited to the finite-particle approximation, not to "
        "the grid as such (specification)."]


def fresh_tables(Y: dict) -> list:
    S = Y["settings"]
    md = ["## Fresh families without a (timely) boundary: RMSE", "",
          "Ratio to the standard with its interval over the stream seeds; the last columns: mean ratio over the three families, share of the grid's "
          "gain."]
    for law in LAWS:
        rows = []
        for a in CELLS:
            z, t = [S[skey(f)]["laws"][law][a] for f in FAMILIES], Y["families"][law]["arms"][a]
            lo, hi = t["closed"]["ci"]
            rows.append([NAME[a], *(f"{f4(x['rmse']['value'])}; {ratio(x['ratio'])}" for x in z), ratio(t),
                         f"{pct(t['closed']['value'])} [{pct(lo)}, {pct(hi)}]"])
        md += [f"### {law}"] + table(["arm", *(skey(f) for f in FAMILIES), "mean ratio", "gain reached"], rows)
    md += ["## Fresh, true boundaries", "", "In brackets: difference to the standard and its interval over the stream seeds."]
    for law in LAWS:
        rows = [[NAME[a], *(f"{f4(z[k]['value'])} ({ti(z[k]['diff'])})" for k in SCORES)] for a, z in S[skey(TRUE)]["laws"][law].items()]
        md += [f"### {law}"] + table(["arm", "RMSE", "MAE first, n <= 3", "MAE rev, n <= 3", "coverage, 5-25 min"], rows)
    return md


def recovery_tables(Y: dict) -> list:
    md = ["## Recovery by lag after a change (fresh, no role)", "",
          "Root mean square error at the batch of the change (lag 0), the next ones, and all later ones. Two batches late: the boundary comes at lag "
          "2. First two: the share of the standard's extra squared error over the grid's that falls at lags 0 and 1."]
    for law in LAWS:
        rows = [[k, NAME[a], *(f4(x) for x in v), pct(z[law]["first_two"]) if a == STANDARD else ""]
                for k, z in Y["recovery"].items() for a, v in z[law]["arms"].items()]
        md += [f"### {law}"] + table(["changes", "arm", *(f"lag {i}" for i in LAGS), f"> {LAGS[-1]}", "first two"], rows)
    return md


def sampling_tables(Y: dict) -> list:
    md = ["## Redraws and effective sample size (fresh, no role)", "",
          f"Flat filter. none: share of the transitions without a redrawn particle within {G.NEAR} min of the truth (expected: from the scheme "
          "alone); at a change: of the transitions into a new level that carry no boundary. Effective sample size as a share of the particles: "
          "median, 5 % point, median at such a change; borrowing filter: median where the rule fires."]
    rows = [[f, NAME[a], f"{x['redraws']:.1f}", pct(x["none"]), pct(x["none_jump"]), pct(empty(a)),
             *(three(x[k]) for k in ("ess", "ess_low", "ess_jump", "ess_borrow"))] for f, z in Y["sampling"].items() for a, x in z.items()]
    return md + table(["setting", "arm", "redraws", "none", "none, at a change", "expected", "ess", "ess, 5 %", "ess, at a change", "ess, borrowing"],
                      rows)


def numeric_tables(Y: dict) -> list:
    md = ["## 1,201 against 4,801 points", "",
          "Reading 1 is asked of flat and veto in the first block (fresh, pooled). borrow: the borrowing filters where the rule fires, whatever the "
          "vetoes say (no role)."]
    same = lambda z, law: f"{z['vetoes']['equal']} of {z['vetoes']['fired']}" if law == "veto" else ""
    rows = [[k, law, str(z[law]["batches"]), *(five(z[law][x]) for x in ("rms", "largest", "ends", "ends_largest")), same(z, law)]
            for k, z in Y["numerics"].items() for law in ("flat", "veto", "borrow") if z[law]["batches"]]
    md += table(["setting", "law", "batches", "means: RMS", "largest", "interval ends: 99 %", "largest", "equal vetoes"], rows)
    md += ["## Vetoes (fired queries, n <= 6): share decided as grid 1,201 does (no role)"]
    rows = [[k, str(z["fired"]), str(z["borrowed"]), *(f"{100 * z['equal'][a]:.2f} %" for a in CELLS[1:])]
            for k, z in Y["vetoes"].items() if z["fired"]]
    return md + table(["setting", "fired", "grid borrows", *(NAME[a] for a in CELLS[1:])], rows)


def time_tables(Y: dict, t: dict) -> list:
    load = [x[0] for x in t["load"]]
    md = ["## Time, latency, memory", "",
          f"{len(t['seeds'])} fresh seeds, {t['repeats']} passes, one thread, measured alone after the runs (load of the machine {load[0]:.1f} "
          f"before, {load[1]:.1f} after). Reading 4 compares the first two rows. The grid evaluates its own likelihoods although the min-SSE search "
          "has evaluated the same points (grid shared saves that); pf1024 is the fastest valid form of the standard filter."]
    rows = [[i, f"{x['seconds']:.2f}", f"{x['cpu']:.2f}", f4(x["ratio"]), *(f"{x['settings'][k]:.2f}; {f4(v)}" for k, v in x["ratios"].items())]
            for i, x in Y["time"].items()]
    md += table(["implementation", "seconds", "processor s", "ratio to pf1024", *(f"{skey(f)}: s; ratio" for f in TM.SETTINGS)], rows)
    ms = lambda x: "-" if x is None else f"{x['median']:.1f} / {x['q95']:.1f} / {x['largest']:.1f}"
    rows = [[i, *(f"{t['parts'][i][k]:.2f}" for k in ("shared", "filters", "smoothing")), *(ms(t["latency_ms"][i][k]) for k in ("batch", "close"))]
            for i in TM.IMPLEMENTATIONS]
    md += table(["implementation", "retrieval and noise scale, s", "filters, s", "smoothing, s", "one batch, ms: median / 95 % / largest",
                 "closing a segment, ms"], rows)
    old, new = sum(t["existing"].values()), sum(float(np.median(t["wall"][TM.READ[1]][k])) for k in t["existing"])
    peak = "; ".join(f"{i}: " + ", ".join(f"{k} {v:.0f}" for k, v in x.items()) for i, x in t["memory_mb"].items())
    kept = ", ".join(f"{i} {v:.1f} kB" for i, v in t["stored_kb_per_batch"].items())
    return md + [f"existing (every query replayed, first seed, one pass): {old:.1f} s against {new:.1f} s of pf1024. Building the grid's transition "
                 f"matrix, once: {1e3 * t['kernel_seconds']:.0f} ms. Peak of the arrays of a pass, MB: {peak}. Kept per closed batch: {kept}."]


def historical_tables(Y: dict) -> list:
    md = ["## Historical rows (seen before; descriptive, no role)", "",
          "RMSE; ratio to the standard with its interval over the streams (mode 0: one data set, the interval holds the particles' noise only)."]
    S, head = Y["settings"], [skey(f) for f in HISTORICAL]
    for law in LAWS:
        z = {k: S[k]["laws"][law] for k in head}
        md += [f"### {law}"] + table(["arm", *head], [[NAME[a], *(f"{f4(z[k][a]['rmse']['value'])}; {ratio(z[k][a]['ratio'])}" for k in head)]
                                                      for a in CELLS])
    md += ["### True boundaries: the measures of reading 2, difference to the standard"]
    rows = [[k, law, NAME[a], *(f"{f4(z[x]['value'])} ({sg(z[x]['diff']['mean'])})" for x in SCORES[1:])]
            for k in head if k.endswith("true") for law in LAWS for a, z in S[k]["laws"][law].items()]
    return md + table(["setting", "law", "arm", "MAE first, n <= 3", "MAE rev, n <= 3", "coverage, 5-25 min"], rows)


def tables(Y: dict, V: dict, t: dict, dev: str, m: dict) -> str:
    md = top(Y, V, dev, m) + [""]
    for f in (fresh_tables, recovery_tables, sampling_tables, numeric_tables):
        md += f(Y)
    return "\n".join(md + time_tables(Y, t) + [""] + historical_tables(Y)).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=G.DIR, help="folder of the runs and their manifest")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--dev", action="store_true", help="a development set (marked as such, written but not printed)")
    a = ap.parse_args(argv)
    if a.dev and M.in_folder(a.out or a.dir, G.DIR):
        C.fail(f"a development summary may not write to the study folder {G.DIR} or inside it. Nothing written.")
    precheck()
    if not a.dev:
        RUN.check_committed()                    # the code that gives the verdict is HEAD's
    m, X, t = load(a.dir, not a.dev)
    Y = measures(X, t)
    V = readings(Y)
    seeds = sorted({k[1] for k in X if k[0] == "four"})
    dev, to = M.dev_note(m, seeds), Path(a.out or a.dir)
    out = dict(version=VERSION, development=dev or None, manifest=m["key"], commit=m["commit"], seeds=seeds, runs=len(m["runs"]), limits=LIMITS,
               tol=M.TOL, readings=V, measures=Y, timing=t)
    show = contextlib.redirect_stdout(io.StringIO()) if a.dev else contextlib.nullcontext()
    with show:
        M.write(to, tables(Y, V, t, dev, m), out)
    if a.dev:
        print(f"wrote {to / 'tables.md'} and summary.json: a development set, not printed (its fresh families are not to be read before the study)")
    return 0


def precheck() -> None:
    """The runner's precheck, and the limits of the readings as the specification prints them."""
    RUN.precheck()
    t = RUN.spec_text()
    f = lambda p: [float(x) for x in (re.search(p, t) or C.fail(f"{G.SPEC}: a limit of the readings was not found: {p}")).groups()]
    got = dict(mean=f(r"RMS difference of posterior means <= (0\.\d+) min")[0],
               ends=f(r"99th percentile of interval-end differences <= (0\.\d+) min")[0],
               vetoes=f(r">= (99\.5) % equal vetoes among fired queries")[0] / 100,
               worse=f(r"early revisit MAE worse by at most (0\.\d+) min")[0],
               coverage=f(r"coverage of the 95 % interval, 5-25 min, lower by at most (0\.\d+)\.")[0],
               ratio=f(r"mean RMSE ratio to the standard 1,024 <= (0\.\d+)")[0],
               upper=f(r"upper end of its paired 95 % bootstrap interval < (1)")[0],
               best=f(r"each family <= (1\.\d+) times its best particle arm")[0], time=1.0)
    if any(abs(got[k] - v) > 1e-12 for k, v in LIMITS.items()) or f(r"early \(n <= (\d)\) first-visit MAE")[0] != EARLY:
        C.fail(f"the limits of the readings are not those of {G.SPEC}: {got}")
    for w in ("End-to-end time not above the efficient 1,024 filter's, smoothing and likelihood included",
              "Fresh late, missed and drift families, equally weighted", "Asked of flat and of veto separately",
              "Each repetition is scored first, then averaged. The bootstrap resamples stream seeds", "Historical, descriptive",
              "1 fails: the numerical comparison is invalid. 2, 3 or 4 fails: the grid stays a reference only"):
        if w not in t:
            C.fail(f"{G.SPEC} does not say: {w}")


if __name__ == "__main__":
    sys.exit(main())
