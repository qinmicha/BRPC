"""Summary of v5.16, constant theta inside a segment (specification docs/notes/v516_spec.md, binding; records gen_v516.py, arms arms.py,
filter grid.py, stress streams and boundaries stress.py).  Run from the repository root:

    python -m tools.recall_const.summarize_v516 [--dir figs/recall/s16/v5.16] [--out FOLDER, default --dir]
    python -m tools.recall_const.summarize_v516 --dir <runs> --dev        (a development set; never written to the study folder)

Exploratory.  syn has SYNTHETIC RESPONSES of our own emulator, the real parts reuse redraws and rows seen before; v5.12 is unchanged.
Input: the folder's manifest.json and one JSON per run.  Stops if the specification is not the text of the launch (its sha256 is in the
manifest).  Stops, naming the run, if one is missing, carries another manifest key, or: its queries, truths or stream numbers are not the
design's; the rule fires elsewhere than where a window is within eps; a filter that does not borrow is not its flat one; values are missing;
a coverage flag contradicts its interval; (real parts) the particle filters are not the saved ones of the comparison
(figs/recall/s13/brpc_compare: every batch), v5.8 (evidence) and v5.13, bit for bit, where those are here; R4 under wrong boundaries (part
R4bounds) differs from part R4 in any number of any filter before the first true change.
Arms = dynamics + rule: moving | constant with flat, veto, veto + fixed, veto + mixture; hazard flat; pf flat, pf veto (the existing filter).
The vetoes are composed here from each filter's own evidence (arms.borrows; pf: v5.8's lam > 1/3), a dispersed arm keeps its dynamics'
veto; where a veto does not borrow the arm is its own dynamics' flat.  Reference = moving veto; excess, gain and first ratio of an arm are
against its own dynamics' flat.  Minutes (slope, mixed: theta units), errors of the posterior mean.
Aggregation.  Real parts: per run, seed means, over the three stream seeds (v5.8's).  RMSE: all batches of a run, n and first segment
included; at 10-25 min: its batches at those levels.  first / rev: mean absolute error of n <= 3 at first visits (without the stream's first
segment) and at revisits.  Coverage of the 95 % interval: all batches at 5-25 min; early n <= 3, late n > 3.  syn: a setting = midpoint x gap,
both orders and n equally weighted; first = B, rev = A' with the neighbour, control = A' without; unit = the seed.  near: v5.13's seven
configurations; unit = the redraw.  stress: RMSE per stream from the first true change on (pure drift: all batches), mean over the
settings of a kind; unit = the seed (R4: the 30 redraws); a family = stream kind x boundary condition, twelve in all.  Positive excess:
the positive part of a setting's (configuration's) mean excess after averaging over seeds (redraws), then the plain mean over settings
(v5.15's definition).
Readings of each constant borrowing arm c, tolerance 1e-9 (nan fails), point values; all four are required:
  1  R4 RMSE, over all levels and at 10-25 min: below constant flat, and <= 0.98 x moving veto;
  2  first ratio <= 1.02 in R4, R20, P4 and P20; gain at revisits in R4 and R20 >= 2/3 max(0, moving veto's);
  3  positive excess <= 1/2 moving veto's: syn at gaps 1-3 (nine settings), n = 1 and n <= 3; near at nominal 15 min; gain in the same nine
     settings, n <= 3, >= 2/3 max(0, moving veto's), on rev and on control;
  4  coverage (all batches, 5-25 min) of moving veto minus c's <= 0.02 in each of R4, R20, P4, P20 (early and late beside it, no role).
They use R4 with its true boundaries only; R4 under late and missed boundaries enters the general claim and nothing else.
Decision: the first that passes in the order veto, fixed, mixture; none: stop without retuning.  General tracking claim of an arm: RMSE <=
1.05 x moving veto in every stress family (same boundaries for both); otherwise adoption is limited to known stationary segments.
Precondition (decision 4): the moving grid agrees with the particle filter up to Monte Carlo error.  Posterior means, grid minus particle
filter, flat and veto: |mean difference| <= 0.005 min over all batches of each real part and of syn; in each of R4, R20, P4 and P20 at least
95 % of the batches with a true level of 10-30 min within 0.05 min; and in each real part and syn 97 % of the vetoes equal among the fired
queries with n <= 6 (without firing there is no veto, and later batches keep the one of n = 6; a part without such a query is named and does
not fail).  Where it does not hold the verdict says so first, no reading counts and no arm is chosen.
No role, only printed: the sd at 10-30 min, at 5 min and over all.  Where the posterior has several modes one run of 1,024 particles is
itself off: sd between runs 0.48 min at a batch at 5 min, 1.7 min at a rare one at 10 min (modes at 9.8 and 17.3 min).  One run's root mean
square error on ten development splits: at 10-30 min 0.015-0.025 min in R4 and P4, but 0.045-0.13 on the two splits with such a batch, and
0.008-0.009 in R20 and P20; at 5 min 0.015-0.21.  A few such batches make a large sd without any fault of the grid (chances in the workdoc).
Intervals (95 %): t over the paired units for differences, percentiles of 2000 resamples of them for ratios and for the aggregates of
reading 3 and the stress families.  Three stream seeds, and R4's 30 redraws, share the same rows: no independent replication.
Reopened / closed: queries n <= 6 where a veto recomputed from the dispersed law's own evidence would borrow and the arm's does not /
the reverse; reopened ones by the arm's error against flat's: harmful / beneficial / tie (1e-9).  They change nothing."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore import gen_v513 as G3
from tools.recall_explore import gen_v514 as G4
from tools.recall_explore.common import f4, sg, table, ti, untie, yn

from . import arms as A
from . import gen_v516 as G
from . import run_v516 as RUN
from . import stress as T

VERSION = "v5.16 summary"
LIMITS = dict(rmse=0.98, first=1.02, gain=2.0 / 3.0, harm=0.5, cov=0.02, general=1.05)
# decision 4: |mean difference|, minutes, all batches; at least share of the batches with true level >= LOW within so many minutes; equal vetoes
AGREE = dict(mean=0.005, share=0.95, within=0.05, same=0.97)
LOW = 10                                         # minutes
STRESSED = ("stress", "R4bounds")                # the parts of the stress families
CELLS = A.RAW                                    # the arms carry the names of the filters they borrow from
CAND = ("constant veto", "constant fixed", "constant mixture")               # the candidates in the order of preference
REF, FLAT = "moving veto", "constant flat"
FLATS = ("pf flat", "moving flat", "hazard flat", "constant flat")
BORROWING = tuple(c for c in CELLS if not c.endswith("flat"))
base = lambda c: c.split()[0] + " flat"          # an arm's own flat filter
NAME = {c: c.replace(" fixed", " veto + fixed").replace(" mixture", " veto + mixture") for c in CELLS}
REAL, REPLAY = tuple(G.REAL), ("R4", "R20")
LEVELS, MID, EDGE, EARLY = C.LEVELS, (10, 15, 20, 25), S6.EDGE, S6.EARLY
SETTINGS = tuple((m, g) for m in G4.MIDS for g in G4.GAPS)
CLOSE = tuple(s for s in SETTINGS if s[1] < 5)
SYN = ("first", "rev", "control")
CONFIGS = tuple((b, c) for b in G3.SIZES for c in G3.CONFIGS[b])
NOMINAL = 15
FAMILIES = tuple((k, c) for k, cs in T.CONDITIONS.items() for c in cs)
SAVED = {"near": "figs/recall/s13/v5.13", "real": "figs/recall/s13/brpc_compare/runs", "lam": "figs/recall/s08/v5.8"}
skey = lambda m, g: f"{m:g} min, gap {g:g}"
ckey = lambda b, c: f"b{b} {c}"
fkey = lambda k, c: f"{k}, {c}"


# ------------------------------------------------------------------------------------------------------------ records
def expected(part: str, seed: int, streams: Sequence[dict] = ()) -> list:
    """The labels of a record's queries (gen_v516.LABELS, then n), in its order; stress, R4bounds: from the record's own batches and
    boundaries."""
    if part == "syn":
        return [(*c, s, v, n) for c in G.CONDITIONS for s, v in (("main", "first"), ("main", "rev"), ("control", "rev"))
                for n in range(1, G4.HORIZON + 1)]
    if part == "near":
        return [(b, c, lv, 1) for b in G3.SIZES for lv in G3.NEAR for c in G3.CONFIGS[b]]
    if part in STRESSED:
        out = []
        for f in streams:
            start = f["changes"][0] if f["changes"] else 0
            for c in T.CONDITIONS[f["kind"]]:
                for g, (tau, length) in enumerate(T.segments(f["boundaries"][c], f["batches"])):
                    out += [(f["kind"], f["setting"], c, g, tau + i, int(tau + i >= start), i + 1) for i in range(length)]
        return out
    name, b = G.REAL[part]
    w = S6.design(part, seed)
    chunk = S6.REPLAY_CHUNKS[b] if name != "plant1" else [(0, 200)]
    order = S6.replay_order(seed, len(LEVELS), len(chunk)) if name != "plant1" else [(r, 0) for r in range(len(LEVELS))]
    return [(g, "start" if not g else "rev" if r in w.labels[:g] else "first", n) for g, (r, c) in enumerate(order)
            for n in range(1, chunk[c][1] // b + 1)]


def saved(key: tuple, rec: dict) -> Optional[list]:
    """The differences of the particle filters from the saved runs of the same streams (module text; syn: v5.14's seeds, for the tests), or
    None where no file is here."""
    part, seed, j = key
    q, post, p = rec["queries"], rec["post"], C.context().prob
    mine = dict(flat=post["pf flat"]["mean"], original=post["pf veto"]["mean"], lam=q["lam"], fired=q["fired"])
    to_min = lambda v: (p.err_zero + p.err_scale * np.array(v, float)).tolist()
    want, read = {}, lambda f: json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
    if part in REAL:
        a, b = read(C.ROOT / SAVED["real"] / f"ours_{G.name_of(*key)}.json"), read(C.ROOT / SAVED["lam"] / f"{G.name_of(*key)}.json")
        if a:
            use = S8.veto_choice(q["n"], q["fired"], q["lam"], q["seg"])
            mine["veto"] = np.where(use, mine["original"], mine["flat"]).tolist()
            want.update(a["theta"], fired=a["fired"])
        if b:
            at = [i for i, (n, v) in enumerate(zip(q["n"], q["visit"])) if v != "start" and n <= C.M_WIN]
            mine["evidence"], want["evidence"] = [q["lam"][i] for i in at], b["borrow"]["res"][S8.V][S8.LAM]["lam"]
    else:
        old = read(C.ROOT / (SAVED["near"] + f"/s{seed}_r{j:02d}.json" if part == "near" else G4.DIR + f"/s{seed}.json"))
        if old and part == "near":
            Q, z = old["queries"], old["rules"]["0.45"]
            at = {(Q["b"][i], Q["config"][i], Q["query"][i]): i for i in range(len(Q["n"])) if Q["kind"][i] == "near"}
            i = [at[k] for k in zip(q["b"], q["config"], q["level"])]
            want = dict(flat=to_min([Q["flat_est"][k] for k in i]), original=to_min([z["est"][k] for k in i]), lam=[z["lam"][k] for k in i],
                        fired=[z["fired"][k] for k in i])
        elif old:
            Q = old["queries"]
            at = {x[1:]: i for i, x in enumerate(zip(*(Q[c] for c in ("arm", *G.LABELS["syn"], "n")))) if x[0] == "none"}
            i = [at[k] for k in zip(*(q[c] for c in (*G.LABELS["syn"], "n")))]
            want = dict(flat=to_min([Q["flat_est"][k] for k in i]), original=to_min([Q["original_est"][k] for k in i]),
                        lam=[Q["lam"][k] for k in i], fired=[Q["fired"][k] for k in i])
    return [k for k, v in want.items() if list(v) != list(mine[k])] if want else None


def check(rec: dict, key: tuple) -> list:
    """What is wrong with a record (module text)."""
    part, seed, j = key
    q, streams = rec["queries"], rec.get("streams", [])
    if part in STRESSED:
        design = [("R4", j)] if part == "R4bounds" else [(k, s) for k, v in T.SETTINGS.items() for s in v]
        if [(f["kind"], f["setting"]) for f in streams] != design:
            return ["streams not those of the design"]
        for f in streams:
            own = r4_sid(seed) if part == "R4bounds" else C.sid_of(G.STUDY, seed, f"{f['kind']} {f['setting']:g}")
            if f["sid"] != own or f["boundaries"] != {
                    c: T.boundaries(c, f["batches"], f["changes"], f["alarms"]) for c in T.CONDITIONS[f["kind"]]}:
                return [f"{f['kind']} {f['setting']:g}: stream number or boundaries not those of its changes and alarms"]
        made = {(f["kind"], f["setting"]): T.make(f["kind"], seed, f["setting"]) for f in streams}
        if any((st.changes, len(st.batches)) != (f["changes"], f["batches"]) for f, st in zip(streams, made.values())):
            return ["true changes not those of the streams"]
    want = expected(part, seed, streams)
    N, cols = len(want), [*q.values(), *(v for z in rec["lz"].values() for v in z.values()), *(v for z in rec["post"].values() for v in z.values())]
    if any(len(v) != N for v in cols) or list(zip(*(q[c] for c in (*G.LABELS[part], "n")))) != want:
        return ["queries not those of the design"]
    if set(rec["post"]) != set(CELLS) or {d: set(z) for d, z in rec["lz"].items()} != {d: set(A.TAUS) for d in A.STORED}:
        return ["filters not those of the design"]
    bad, fired, n, th = [], np.array(q["fired"], bool), np.array(q["n"]), np.array(q["theta"], float)
    sid, theta = None, None
    if part == "syn":
        sid, theta = C.sid_of(G4.STUDY, seed), [G4.levels(x[0], x[1], x[3])[int(x[5] == "first")] for x in want]
    elif part == "near":
        rw, d = G3.rows(seed, j), G3.data()
        sid = C.sid_of(G3.STUDY, seed, f"r{j}")
        theta = [float(d["min0"][rw[LEVELS.index(x[2])]["near"][:x[0]]].mean()) for x in want]
        if rec.get("rows") != {str(lv): dict(hist=rw[l]["hist"].tolist(), near=rw[l]["near"].tolist())
                               for l, lv in enumerate(LEVELS) if lv in G3.NEAR}:
            bad.append("rows not those of its seed and redraw")
    elif part in REAL:
        name, b = G.REAL[part]
        sid = D.stream_number(name + "[SEMI-SYNTHETIC]" * (name != "plant1") + "[B20]" * (b == 20), seed, "real", "")
        theta = [float(LEVELS[S6.design(part, seed).labels[x[0]]]) for x in want]
    else:
        theta = [made[x[0], x[1]].theta[x[4]] for x in want]
        sid = r4_sid(seed) if part == "R4bounds" else None
    if part in G.SPLIT:
        i, of = rec.get("info", {}), "R4" if part == "R4bounds" else part
        if rec.get("labels") != S6.design(of, seed).labels or [i.get(k) for k in ("name", "batch", "row_split", "split_id", "response")] != [
                *G.REAL[of], "both", j, "real"]:
            bad.append("not the stream of its name")
    if rec.get("sid") != sid or rec.get("synthetic_response") is not (part == "syn"):
        bad.append("stream number not its seed's, or the synthetic mark wrong")
    if np.abs(th - np.array(theta)).max() > M.ERR_TOL:
        bad.append("theta* is not the design's")
    d2, seg = np.array([M.NAN if v is None else v for v in q["d2"]], float), segment_keys(rec)
    on = np.array([v is not None for v in q["d2"]])
    if (fired[on] != (d2[on] <= C.EPS ** 2)).any() or (fired[on] != (np.array(q["win"])[on] > 0)).any() or (
            A.frozen(n, np.where(on, fired, False), seg) != fired).any():
        bad.append("the rule does not fire exactly where a window is within eps")
    for z in rec["lz"].values():
        if any([v is None for v in x] != [not f for f in fired] or not np.isfinite([v for v in x if v is not None]).all() for x in z.values()):
            bad.append("evidence missing, or present where the rule does not fire")
            break
    lam = np.array(q["lam"], float)
    if not ((0 <= lam) & (lam <= 1)).all() or lam[~fired].any():
        bad.append("lam outside [0, 1], or not 0 where the rule does not fire")
    for c, z in rec["post"].items():
        v = {k: np.array([M.NAN if x is None else x for x in z[k]], float) for k in G.POST}
        if not all(np.isfinite(x).all() for x in v.values()):
            bad.append(f"{c}: missing values")
            continue
        if any((v[k][~fired] != np.array(rec["post"][base(c)][k], float)[~fired]).any() for k in v):
            bad.append(f"{c}: does not borrow and is not flat")
        inside = np.minimum(th - v["q025"], v["q975"] - th)
        if (np.where(np.abs(inside) > 2e-6, inside > 0, v["cov"] > 0) != (v["cov"] > 0)).any() or (v["q025"] > v["q975"]).any():
            bad.append(f"{c}: coverage flags contradict the intervals")
    if not bad and part in ("near", *REAL):
        d = saved(key, rec)
        bad += [f"the particle filters are not the saved ones: {', '.join(d[:4])}"] if d else []
    return bad


def r4_sid(seed: int) -> int:
    """R4's stream number (v5.8's), also that of R4bounds."""
    return D.stream_number(G.REAL["R4"][0] + "[SEMI-SYNTHETIC]", seed, "real", "")


def apart(rec: dict, r4: dict) -> list:
    """The filters in which a record of R4bounds differs from R4's record of the same redraw before the first true change: up to there the
    boundaries are the same, so every filter must have the same numbers."""
    f = rec["streams"][0]
    c, at = f["changes"][0], {(k, t): i for i, (k, t) in enumerate(zip(rec["queries"]["condition"], rec["queries"]["t"]))}
    return [x for x, z in rec["post"].items() if any(z[k][at[cond, t]] != r4["post"][x][k][t] for cond in f["boundaries"] for t in range(c)
                                                     for k in G.POST)]


def load(folder, is_study: bool) -> tuple:
    """(manifest, {(part, seed, redraw or split id): record}) of a folder, every record checked."""
    m = C.read_manifest(folder)
    if m.get("study") != G.STUDY or m.get("development") is not (not is_study):
        C.fail(f"{folder}/manifest.json: a {'development' if m.get('development') else 'study'} manifest of {m.get('study')}; asked: the "
               f"{'study' if is_study else 'development'} set of {G.STUDY}")
    if (m.get("spec") or {}).get("sha256") != C.sha256(C.ROOT / G.SPEC):
        C.fail(f"{G.SPEC} is not the text of the launch (sha256 in {folder}/manifest.json): the verdict is given by the specification the runs were "
               "started with")
    if m.get("design") != json.loads(json.dumps(G.design())):
        C.fail(f"{folder}/manifest.json: the design is not this code's")
    if is_study and m["runs"] != sorted(G.runs().values()):
        C.fail(f"{folder}/manifest.json does not list the study's runs")
    miss = [n for n in m["runs"] if not (Path(folder) / f"{n}.json").is_file()]
    if miss:
        C.fail(f"{len(miss)} of {len(m['runs'])} runs missing in {folder}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    out = {}
    for n in m["runs"]:
        try:
            rec = json.loads((Path(folder) / f"{n}.json").read_text(encoding="utf-8"))
        except ValueError as e:
            C.fail(f"{n}.json is not readable JSON: {e}")
        key = RUN.parse(n)
        bad = [f"{k} not of this run" for k, v in dict(study=G.STUDY, version=G.VERSION, part=key[0], seed=key[1], draw=key[2], manifest=m["key"],
                                                       development=not is_study, M=C.M_PART).items() if rec.get(k) != v] or check(rec, key)
        if bad:
            C.fail(f"{n}.json is not that run: " + "; ".join(bad))
        out[key] = rec
    for (part, s, j), rec in out.items():
        bad = apart(rec, out["R4", s, j]) if part == "R4bounds" else []
        if bad:
            C.fail(f"{G.name_of(part, s, j)}.json and {G.name_of('R4', s, j)}.json differ before the first true change: {', '.join(bad[:4])}")
    return m, out


# ------------------------------------------------------------------------------------------------------------ the arms
def segment_keys(rec: dict) -> list:
    """One key per query segment of a record (the veto freezes within it)."""
    q = rec["queries"]
    return list(zip(*(q[c] for c in G.LABELS[rec["part"]] if c not in ("t", "scored", "visit" if rec["part"] in REAL else ""))))


def compose(rec: dict) -> SimpleNamespace:
    """The arms of one record (module text): e [error], cov, width per arm; use {dynamics: the veto borrows}; raw errors and again = a veto
    recomputed from a dispersed law's own evidence, for the reopened and closed decisions."""
    q, seg = rec["queries"], segment_keys(rec)
    n, th, fired = np.array(q["n"], int), np.array(q["theta"], float), np.array(q["fired"], bool)
    lz = {d: {a: np.array([-np.inf if v is None else v for v in x], float) for a, x in z.items()} for d, z in rec["lz"].items()}
    use = {d: A.borrows(n, fired, z["veto"], seg) for d, z in lz.items()}
    use["pf"] = S8.veto_choice(n, fired, q["lam"], seg)
    p = {c: {k: np.array(v, float) for k, v in z.items()} for c, z in rec["post"].items()}
    pick = lambda c, k: np.where(use[c.split()[0]], p[c][k], p[base(c)][k]) if c in BORROWING else p[c][k]
    err = {c: np.abs(z["mean"] - th) for c, z in p.items()}
    return SimpleNamespace(q=q, n=n, theta=th, fired=fired, use=use, raw=err, lz=lz,
                           e={c: np.abs(pick(c, "mean") - th) for c in CELLS}, est={c: pick(c, "mean") for c in CELLS},
                           cov={c: pick(c, "cov") for c in CELLS}, width={c: pick(c, "q975") - pick(c, "q025") for c in CELLS},
                           again={(d, a): fired & (z[a] > A.CUT) for d, z in lz.items() for a in A.TAUS if a != "veto"})


def decisions(Rs: Sequence[SimpleNamespace], masks: Sequence) -> dict:
    """Of the queries of the masks: per dynamics how many fire, are borrowed by its veto, and per dispersed arm the reopened and closed
    decisions of n <= 6; both = borrowed by the moving and by the constant veto."""
    cat = lambda f: np.concatenate([np.asarray(f(R))[m] for R, m in zip(Rs, masks)]) if Rs else np.zeros(0)
    fired, ref = cat(lambda R: R.fired), cat(lambda R: R.n <= C.M_WIN)
    out = dict(queries=int(fired.size), fired=int(fired.sum()), both=int(cat(lambda R: R.use["moving"] & R.use["constant"]).sum()))
    for d in (*A.STORED, "pf"):
        out[d] = dict(borrowed=int(cat(lambda R: R.use[d]).sum()))
    for d in A.STORED:
        use = cat(lambda R: R.use[d])
        for a in ("fixed", "mixture"):
            again, x = cat(lambda R: R.again[d, a]), untie(cat(lambda R: R.raw[f"{d} {a}"] - R.raw[f"{d} flat"]))
            o = ref & fired & ~use & again
            out[d][a] = dict(reopened=int(o.sum()), harmful=int((o & (x > 0)).sum()), beneficial=int((o & (x < 0)).sum()),
                             tie=int((o & (x == 0)).sum()), closed=int((ref & use & ~again).sum()))
    return out


# ------------------------------------------------------------------------------------------------------------ measures
def over(v: Dict[tuple, float]) -> dict:
    """{(seed, split id): value of a run} -> seed means and their mean."""
    s = S6.per_seed(v)
    return dict(value=S6.over(s), seeds=s)


def paired(a: dict, b: dict) -> dict:
    """a - b per stream seed with the t interval."""
    return M.tint([a["seeds"][s] - b["seeds"][s] for s in a["seeds"]])


def real(X: Dict[tuple, dict], part: str) -> dict:
    """R4, R20, P4 or P20 (module text); X {(seed, split id): record}."""
    Rs = {k: compose(X[k]) for k in sorted(X)}
    lev = {k: np.round(R.theta).astype(int) for k, R in Rs.items()}
    vis = {k: np.array(R.q["visit"]) for k, R in Rs.items()}
    mean = lambda x: float(x.mean()) if x.size else M.NAN
    each = lambda f: over({k: f(k, R) for k, R in Rs.items()})
    sets = {"all": lambda l: l > 0, "10-25": lambda l: np.isin(l, MID), **{str(v): (lambda l, v=v: l == v) for v in LEVELS}}
    when = {"all": lambda n: n > 0, "early": lambda n: n <= EARLY, "late": lambda n: n > EARLY}
    ns = {**{str(i): (lambda n, i=i: n == i) for i in range(1, C.M_WIN + 1)}, "> 6": lambda n: n > C.M_WIN}
    out = dict(runs=len(Rs), cells={})
    for c in CELLS:
        z = dict(rmse={s: each(lambda k, R: float(np.sqrt(mean(R.e[c][f(lev[k])] ** 2)))) for s, f in sets.items()},
                 **{v: each(lambda k, R: mean(R.e[c][(vis[k] == v) & (R.n <= EARLY)])) for v in ("first", "rev")},
                 coverage={w: each(lambda k, R: mean(R.cov[c][f(R.n) & (lev[k] < EDGE)])) for w, f in when.items()},
                 width={w: each(lambda k, R: mean(R.width[c][f(R.n) & (lev[k] < EDGE)])) for w, f in when.items()},
                 cov_level={str(v): each(lambda k, R: mean(R.cov[c][lev[k] == v]))["value"] for v in LEVELS},
                 by_n={v: {w: each(lambda k, R: mean(R.e[c][f(R.n) & (vis[k] == v)]))["value"] for w, f in ns.items()} for v in ("first", "rev")})
        out["cells"][c] = z
    for c, z in out["cells"].items():
        b, r = out["cells"][base(c)], out["cells"][REF]
        div = lambda a, b: a / b if b else M.NAN
        z["ratio"] = dict(value=div(z["first"]["value"], b["first"]["value"]),
                          seeds={s: div(v, b["first"]["seeds"][s]) for s, v in z["first"]["seeds"].items()})
        z["gain"] = dict(value=b["rev"]["value"] - z["rev"]["value"], seeds={s: b["rev"]["seeds"][s] - v for s, v in z["rev"]["seeds"].items()})
        z["pairs"] = {s: dict(flat=paired(z["rmse"][s], b["rmse"][s]), ref=paired(z["rmse"][s], r["rmse"][s])) for s in ("all", "10-25")}
    rows = list(Rs.values())
    out["decisions"] = {v: decisions(rows, [vis[k] == v for k in Rs]) for v in ("first", "rev")}
    out["pf"] = {c: agreement(rows, c) for c in ("flat", "veto")}
    return out


def agreement(Rs: Sequence[SimpleNamespace], c: str) -> dict:
    """The moving grid minus the particle filter (decision 4), posterior means.  With a limit: mean over all batches; close of the high batches
    with a true level of 10-30 min within AGREE["within"]; same of the fired queries with n <= 6 have equal vetoes.  Without: q95, the difference
    that 95 % of the high batches stay within, sd over them, at 5 min and over all, largest (nan: no such batch)."""
    cat = lambda f: np.concatenate([f(R) for R in Rs])
    d, high = cat(lambda R: R.est[f"moving {c}"] - R.est[f"pf {c}"]), cat(lambda R: R.theta > LOW - 1e-6)
    asked, same = cat(lambda R: R.fired & (R.n <= C.M_WIN)), cat(lambda R: R.use["moving"] == R.use["pf"])
    sd = lambda x: float(x.std()) if x.size else M.NAN
    return dict(batches=int(d.size), mean=float(d.mean()), high=int(high.sum()), close=int((np.abs(d[high]) <= AGREE["within"] + M.TOL).sum()),
                fired=int(asked.sum()), same=int((asked & same).sum()), q95=float(np.quantile(np.abs(d[high]), 0.95)) if high.any() else M.NAN,
                sd=sd(d[high]), sd_5=sd(d[~high]), sd_all=sd(d), largest=float(np.abs(d).max()))


def disagreement(Y: dict) -> tuple:
    """(what fails of the precondition, the parts without a fired query at n <= 6, where equal vetoes cannot be asked)."""
    bad, none, short = [], [], lambda k, share, n: not k >= share * n - M.TOL
    for a in (*REAL, "syn"):
        for c, x in Y[a]["pf"].items():
            bad += [f"{a} {c}: mean {sg(x['mean'])}"] * (not abs(x["mean"]) <= AGREE["mean"])
            bad += [f"{a} {c}: {x['close']} of {x['high']} batches at {LOW}-30 min within {AGREE['within']} min"] * (
                a in REAL and short(x["close"], AGREE["share"], x["high"]))
        x = Y[a]["pf"]["veto"]
        bad += [f"{a}: {x['same']} of {x['fired']} vetoes equal"] * short(x["same"], AGREE["same"], x["fired"])
        none += [a] * (not x["fired"])
    return bad, none


def positive(d: Dict[str, np.ndarray], W: np.ndarray) -> dict:
    """{arm: excess [settings, units]} -> the mean over the settings of the positive part of the setting's mean excess, its interval, its
    share of the reference's with the paired interval, and the settings' means."""
    n, f = W.sum(1)[:, None], lambda x: float(np.maximum(x.mean(1), 0.0).mean())
    g = lambda x: np.maximum(W @ x.T / n, 0.0).mean(1)
    v, out = g(d[REF]), {}
    for c, x in d.items():
        with np.errstate(invalid="ignore", divide="ignore"):
            out[c] = dict(value=f(x), ci=M.boot(lambda _: g(x), W), of_ref=f(x) / f(d[REF]) if f(d[REF]) else M.NAN,
                          of_ref_ci=M.boot(lambda _: g(x) / v, W), settings=x.mean(1).tolist())
    return out


def average(d: Dict[str, np.ndarray], W: np.ndarray) -> dict:
    """{arm: gain [settings, units]} -> its mean over settings and units with the t interval over the units, and its share of the reference's."""
    v, out = d[REF].mean(0), {}
    for c, x in d.items():
        y = x.mean(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[c] = dict(M.tint(y), value=float(y.mean()), of_ref=float(y.mean() / v.mean()) if v.mean() else M.NAN,
                          of_ref_ci=M.boot(lambda w: (w @ y) / (w @ v), W), settings=x.mean(1).tolist())
    return out


def syn(recs: Sequence[dict]) -> dict:
    """The synthetic part: every setting, and the aggregates of reading 3 (and over all twelve settings, no role)."""
    Rs, lab = [compose(r) for r in recs], expected("syn", 0)
    W, at = M.boot_weights(len(Rs), 516), {}
    for i, x in enumerate(lab):
        at.setdefault((x[:2], "control" if x[4] == "control" else x[5]), {})[x[3], x[6]] = i
    ix = {k: np.array([[v[o, n] for n in range(1, G4.HORIZON + 1)] for o in G4.ORDERS]) for k, v in at.items()}        # rows [orders, n]
    stack = {what: {c: np.array([getattr(R, what)[c] for R in Rs]) for c in CELLS} for what in ("e", "cov", "width")}    # [seeds, rows]
    val = lambda what, c, s, p, ns: stack[what][c][:, ix[s, p][:, ns]].mean((1, 2))                                      # per seed
    e = slice(0, EARLY)
    diff = lambda c, s, p, ns: val("e", c, s, p, ns) - val("e", base(c), s, p, ns)
    ex = lambda ns, S: positive({c: np.array([diff(c, s, "first", ns) for s in S]) for c in BORROWING}, W)
    gain = lambda p, S: average({c: np.array([-diff(c, s, p, e) for s in S]) for c in BORROWING}, W)
    both = lambda S: dict(excess={"n = 1": ex(slice(0, 1), S), "n <= 3": ex(e, S)}, gain={p: gain(p, S) for p in ("rev", "control")})
    out = dict(both(CLOSE), seeds=len(Rs), all_settings=both(SETTINGS), settings={},
               decisions={p: decisions(Rs, [np.concatenate([ix[s, p].ravel() for s in SETTINGS])] * len(Rs)) for p in SYN},
               pf={c: agreement(Rs, c) for c in ("flat", "veto")})
    for s in SETTINGS:
        flat = {c: float(val("e", base(c), s, "first", e).mean()) for c in CELLS}
        out["settings"][skey(*s)] = dict(
            cells={c: dict(ratio=float(val("e", c, s, "first", e).mean()) / flat[c], excess=M.tint(diff(c, s, "first", e)),
                           excess_1=M.tint(diff(c, s, "first", slice(0, 1))), **{p: M.tint(-diff(c, s, p, e)) for p in ("rev", "control")})
                           for c in BORROWING},
            by_n={p: {c: [float(val("e", c, s, p, slice(k, k + 1)).mean()) for k in range(G4.HORIZON)] for c in CELLS} for p in SYN},
            coverage={p: {c: float(val("cov", c, s, p, e).mean()) for c in CELLS} for p in SYN},
            width={p: {c: float(val("width", c, s, p, e).mean()) for c in CELLS} for p in SYN},
            decisions={p: decisions(Rs, [ix[s, p].ravel()] * len(Rs)) for p in SYN})
    return out


def near(recs: Sequence[dict]) -> dict:
    """The near-repeats per nominal level: every configuration, and the mean positive excess over them (reading 3 at 15 min)."""
    Rs, lab = [compose(r) for r in recs], expected("near", 0)
    W, out = M.boot_weights(len(Rs), 513), {}
    for lv in G3.NEAR:
        ix = {ckey(b, c): lab.index((b, c, lv, 1)) for b, c in CONFIGS}
        d = {c: {k: np.array([R.e[c][i] - R.e[base(c)][i] for R in Rs]) for k, i in ix.items()} for c in BORROWING}
        out[str(lv)] = dict(
            excess=positive({c: np.array(list(v.values())) for c, v in d.items()}, W),
            configs={k: dict(theta=float(np.mean([R.theta[i] for R in Rs])), flat={c: float(np.mean([R.e[c][i] for R in Rs])) for c in FLATS},
                             excess={c: M.tint(d[c][k]) for c in BORROWING}, coverage={c: float(np.mean([R.cov[c][i] for R in Rs])) for c in CELLS},
                             decisions=decisions(Rs, [np.array([i])] * len(Rs))) for k, i in ix.items()},
            decisions=decisions(Rs, [np.array(list(ix.values()))] * len(Rs)))
    return out


def stress(drifting: Sequence[dict], redraws: Sequence[dict]) -> dict:
    """Every stress family: RMSE per arm (module text), by setting too, ratio to the reference with its interval; what the boundaries were.
    drifting: the seeds of part stress; redraws: those of R4bounds (one setting, the redraw itself, per record)."""
    groups, out = {}, {}
    for recs, kinds, tag in ((drifting, T.SETTINGS, 516), (redraws, ("R4",), 1080)):
        groups.update(dict.fromkeys(kinds, (recs, [compose(r) for r in recs], M.boot_weights(len(recs), tag))))
    for kind, cond in FAMILIES:
        (recs, Rs, W), sets = groups[kind], T.SETTINGS.get(kind, (None,))
        v = np.zeros((len(CELLS), len(sets), len(Rs)))                            # [arm, setting, seed or redraw]
        masks = []
        for u, R in enumerate(Rs):
            q = R.q
            on = (np.array(q["kind"]) == kind) & (np.array(q["condition"]) == cond) & (np.array(q["scored"]) == 1)
            masks.append(on)
            for i, s in enumerate(sets):
                w = on if s is None else on & (np.array(q["setting"], float) == s)
                v[:, i, u] = [np.sqrt((R.e[c][w] ** 2).mean()) for c in CELLS]
        per, r = v.mean(1), CELLS.index(REF)
        facts = [f for x in recs for f in x["streams"] if f["kind"] == kind]
        late = [min([b - c for b in f["alarms"] if b >= c], default=None) for f in facts for c in f["changes"]]
        out[fkey(kind, cond)] = dict(
            cells={c: dict(rmse=float(per[i].mean()), ratio=float(per[i].mean() / per[r].mean()),
                           ci=M.boot(lambda w, i=i: (w @ per[i]) / (w @ per[r]), W), diff=M.tint(per[i] - per[r]),
                           settings=v[i].mean(1).tolist()) for i, c in enumerate(CELLS)},
            settings=[s for s in sets if s is not None], streams=len(facts), decisions=decisions(Rs, masks),
            facts=dict(batches=float(np.mean([f["batches"] for f in facts])), changes=float(np.mean([len(f["changes"]) for f in facts])),
                       boundaries=float(np.mean([len(f["boundaries"][cond]) for f in facts])),
                       within2=float(np.mean([x is not None and x <= 2 for x in late])) if late and cond == "detected" else M.NAN))
    return out


def measures(X: Dict[tuple, dict]) -> dict:
    part = lambda p: {k[1:]: X[k] for k in sorted(X, key=lambda k: (k[0], k[1], -1 if k[2] is None else k[2])) if k[0] == p}
    return dict(**{a: real(part(a), a) for a in REAL}, syn=syn(list(part("syn").values())), near=near(list(part("near").values())),
                stress=stress(list(part("stress").values()), list(part("R4bounds").values())))


# ------------------------------------------------------------------------------------------------------------ readings
def conditions(Y: dict, c: str) -> list:
    """The conditions of the four readings for the candidate c (module text), each with its seeds or interval beside it."""
    out = []

    def add(reading, where, what, value, op, limit, **more):
        out.append(dict(M.cond(reading, where, what, value, op, limit), **more))
    z = Y["R4"]["cells"]
    for s, w in (("all", "all levels"), ("10-25", "10-25 min")):
        x, d = z[c]["rmse"][s], z[c]["pairs"][s]
        add("1", "R4", f"RMSE, {w}: below constant flat", x["value"], "<", z[FLAT]["rmse"][s]["value"], diff=d["flat"], seeds=x["seeds"])
        add("1", "R4", f"RMSE, {w}: 2 % below moving veto", x["value"], "<=", LIMITS["rmse"] * z[REF]["rmse"][s]["value"], diff=d["ref"],
            seeds=x["seeds"])
    for a in REAL:
        x = Y[a]["cells"][c]["ratio"]
        add("2", a, "first-visit ratio to constant flat", x["value"], "<=", LIMITS["first"], seeds=x["seeds"])
    for a in REPLAY:
        x, r = (Y[a]["cells"][k]["gain"] for k in (c, REF))
        add("2", a, "revisit gain (2/3 of moving veto's)", x["value"], ">=", M.gain_limit(r["value"], LIMITS["gain"]), seeds=x["seeds"])
    share = lambda x: dict(of_ref=x[c]["of_ref"], of_ref_ci=x[c]["of_ref_ci"])
    harm = [("syn, gaps 1-3", f"positive first-visit excess, {w}", x) for w, x in Y["syn"]["excess"].items()]
    for where, what, x in harm + [(f"near, nominal {NOMINAL} min", "positive excess", Y["near"][str(NOMINAL)]["excess"])]:
        add("3", where, f"{what} (1/2 moving veto's)", x[c]["value"], "<=", LIMITS["harm"] * x[REF]["value"], ci=x[c]["ci"], **share(x))
    for p, w in (("rev", "with the neighbour"), ("control", "without it")):
        x = Y["syn"]["gain"][p]
        add("3", "syn, gaps 1-3", f"revisit gain {w} (2/3 of moving veto's)", x[c]["value"], ">=", M.gain_limit(x[REF]["value"], LIMITS["gain"]),
            ci=[x[c]["lo"], x[c]["hi"]], **share(x))
    for a in REAL:
        v = {w: {k: Y[a]["cells"][k]["coverage"][w]["value"] for k in (REF, c)} for w in ("all", "early", "late")}
        add("4", a, "coverage lost against moving veto, 5-25 min", v["all"][REF] - v["all"][c], "<=", LIMITS["cov"], coverage=v)
    return out


def readings(Y: dict) -> dict:
    """Per candidate: conditions, the four readings, pass, the stress families above 1.05; the precondition, the decision, the general claim."""
    arms, said = {}, []
    for c in CAND:
        k = conditions(Y, c)
        met = {r: all(x["met"] for x in k if x["reading"] == r) for r in "1234"}
        g = [M.cond("general", f, "RMSE over moving veto's", z["cells"][c]["ratio"], "<=", LIMITS["general"]) for f, z in Y["stress"].items()]
        failed, above = [r for r in met if not met[r]], [x["setting"] for x in g if not x["met"]]
        arms[c] = dict(conditions=k, met=met, passes=not failed, failed=failed, general=g, above=above,
                       general_holds=len(g) == len(FAMILIES) and not above)
        said.append(f"{NAME[c]} " + (f"fails reading{'s' * (len(failed) > 1)} {', '.join(failed)}" if failed else "passes all four readings"))
    apart, none = disagreement(Y)
    warn = f"PRECONDITION FAILS, no reading counts: the moving grid does not agree with the particle filter ({'; '.join(apart)}). " if apart else ""
    warn += f"Equal vetoes not asked in {', '.join(none)}: no fired query with n <= 6. " if none else ""
    choice = None if apart else next((c for c in CAND if arms[c]["passes"]), None)
    if apart:
        decision = "none, because no reading counts"
    elif choice is None:
        decision = "stop without retuning"
    else:
        x = arms[choice]
        decision = f"{NAME[choice]} (first of the passing arms in the order undispersed, fixed, mixture); " + (
            "the general tracking claim holds too" if x["general_holds"] else
            f"for known stationary segments only: above 1.05 times moving veto in {len(x['above'])} of {len(x['general'])} stress families")
    return dict(arms=arms, choice=choice, decision=decision, grid_agrees=not apart, apart=apart, vetoes_not_asked=none,
                verdict=warn + "; ".join(said) + f". Decision: {decision}")


# ------------------------------------------------------------------------------------------------------------ output
iv = lambda v: f"[{f4(v[0])}, {f4(v[1])}]"
pct = lambda v: "-" if v is None or not np.isfinite(v) else f"{100.0 * v:.0f} %"
row = lambda v: " ".join(f"{x:.3f}" if np.isfinite(x) else "-" for x in v)
per = lambda v, f=f4: ", ".join(f(x) for x in v.values())
heads = lambda cs: [NAME[c] for c in cs]


def cond_text(c: dict) -> str:
    """The value with what stands beside it: difference and seeds, interval and share of the reference's, or early and late coverage."""
    f = f4 if c["what"].startswith(("RMSE", "first")) else sg
    v = f(c["value"])
    if "diff" in c:
        return f"{v} (difference {ti(c['diff'])}; seeds {per(c['seeds'])})"
    if "seeds" in c:
        return f"{v} (seeds {per(c['seeds'], f)})"
    if "ci" in c:
        lo, hi = c["of_ref_ci"]
        return f"{v} [{sg(c['ci'][0])}, {sg(c['ci'][1])}], {pct(c['of_ref'])} [{pct(lo)}, {pct(hi)}] of moving veto's"
    return f"{v} (coverage {f4(c['coverage']['all'][REF])} -> " + "; ".join(
        f"{w} {' -> '.join(f4(x) for x in z.values())}" if w != "all" else f4(list(z.values())[1]) for w, z in c["coverage"].items()) + ")"


def top(Y: dict, V: dict, dev: str, m: dict, same: str) -> list:
    """Verdict, what was run, the readings, the general claim, the aggregates for every arm."""
    n = {p: sum(RUN.parse(r)[0] == p for r in m["runs"]) for p in G.PARTS}
    md = ["# v5.16: constant theta inside a segment (exploratory)", "", (f"**{dev}** " if dev else "") + f"**{V['verdict']}.**", "",
          f"Runs: {', '.join(f'{n[a]} {a}' for a in REAL)} redraws of v5.8 (real rows seen before, every batch), {n['near']} near-repeat "
          f"redraws of v5.13, {n['syn']} synthetic seeds (v5.14's generator at 4 rows: SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2)), "
          f"{n['stress']} seeds of the drifting streams, {n['R4bounds']} redraws of R4 under wrong boundaries. Specification {G.SPEC}; "
          f"definitions tools/recall_const/summarize_v516.py. {same}", "",
          "Arms: filters on a 1,201-point grid. moving = the existing transition; constant = theta fixed inside a segment; hazard = uniform "
          "redraws only; pf = the existing particle filter. veto borrows 0.75 history + 0.25 flat where its own evidence ratio exceeds 1/3; "
          "+ fixed, + mixture shift the borrowed law once by v5.15's scales and keep that decision. Minutes; excess, gain and first ratio "
          "against the same dynamics' flat.", "",
          "## Readings (all four required; point values decide)", ""]
    for c, z in V["arms"].items():
        md.append(f"- {NAME[c]}: **{'pass' if z['passes'] else 'fail'}** (" + ", ".join(f"{r} {yn(k)}" for r, k in z["met"].items())
                  + f"); general claim {yn(z['general_holds'])}")
    rows = []
    for x in zip(*(V["arms"][c]["conditions"] for c in CAND)):
        rows.append([x[0]["reading"], x[0]["setting"], x[0]["what"], f"{x[0]['op']} {f4(x[0]['limit'])}"]
                    + [t for z in x for t in (cond_text(z), yn(z["met"]))])
    md += table(["reading", "where", "what", "limit"] + [t for c in CAND for t in (NAME[c], "met")], rows)
    md += ["## General claim: RMSE over moving veto's in every stress family (limit 1.05)", "",
           "Common boundaries for every arm; scored from the first true change on (pure drift: every batch). R4 here has every boundary two "
           "batches late, or every other one missed (the first included); the readings above use its true ones. Known stationary segments do "
           "not need this claim. Under uninterrupted drift no arm has memory, and on slope with detected boundaries almost none is used (the rule "
           "hardly ever fires, see The vetoes): those families compare the flat filters."]
    rows = [[f, f4(z["cells"][REF]["rmse"])] + [t for c in CAND for t in (f"{f4(z['cells'][c]['ratio'])} {iv(z['cells'][c]['ci'])}", yn(
        next(x for x in V["arms"][c]["general"] if x["setting"] == f)["met"]))] for f, z in Y["stress"].items()]
    md += table(["family", "moving veto, RMSE"] + [t for c in CAND for t in (NAME[c], "met")], rows)
    md += ["## The aggregates of the readings for every borrowing arm"]
    S, N = Y["syn"], Y["near"]
    lines = [(f"syn, gaps 1-3: positive first-visit excess, {w}", x) for w, x in S["excess"].items()]
    lines += [(f"syn, all gaps: positive first-visit excess, {w} (no role)", x) for w, x in S["all_settings"]["excess"].items()]
    lines += [(f"near, nominal {lv} min: positive excess" + " (no role)" * (lv != str(NOMINAL)), N[lv]["excess"]) for lv in sorted(N, reverse=True)]
    rows = [[t] + [f"{f4(x[c]['value'])} {iv(x[c]['ci'])}" for c in BORROWING] for t, x in lines]
    rows += [[f"syn, {w}: revisit gain, {'with' if p == 'rev' else 'without'} the neighbour" + " (no role)" * (w == "all gaps")]
             + [ti(x[p][c]) for c in BORROWING] for w, x in (("gaps 1-3", S["gain"]), ("all gaps", S["all_settings"]["gain"])) for p in x]
    return md + table(["quantity"] + heads(BORROWING), rows)


def real_tables(Y: dict) -> list:
    """RMSE, per level, first visits and revisits, by n, coverage."""
    md = ["## Real redraws: RMSE (all batches), first visits, revisits", "",
          "Seed means, then over the three stream seeds (in brackets). first ratio and gain: "
          "n <= 3, against the arm's own flat."]
    for a in REAL:
        rows = []
        for c, z in Y[a]["cells"].items():
            r, own = z["rmse"], c in BORROWING
            rows.append([NAME[c], f"{f4(r['all']['value'])} ({per(r['all']['seeds'])})", f4(r["10-25"]["value"]), f4(z["first"]["value"]),
                         f4(z["ratio"]["value"]) if own else "-", f4(z["rev"]["value"]), sg(z["gain"]["value"]) if own else "-"])
        md += [f"### {a} ({Y[a]['runs']} redraws)"] + table(["arm", "RMSE (seeds)", "RMSE, 10-25 min", "MAE first", "first ratio", "MAE rev",
                                                            "gain"], rows)
    md += ["## RMSE by level (minutes)"]
    md += table(["part", "arm"] + [f"{v} min" for v in LEVELS],
                [[a, NAME[c]] + [f4(z["rmse"][str(v)]["value"]) for v in LEVELS] for a in REAL for c, z in Y[a]["cells"].items()])
    md += ["## Error by n (mean absolute error, n = 1 2 3 4 5 6, then all later batches)"]
    md += table(["part", "visit"] + heads(CELLS), [[a, v] + [row(Y[a]["cells"][c]["by_n"][v].values()) for c in CELLS] for a in REAL
                                                   for v in ("first", "rev") if np.isfinite(Y[a]["cells"][REF]["by_n"][v]["1"])])
    md += ["## Coverage of the 95 % interval, 5-25 min, and its width (minutes)", "", "all batches / n <= 3 / n > 3."]
    md += table(["part", "what"] + heads(CELLS), [[a, k] + [" / ".join(f4(x["value"]) for x in Y[a]["cells"][c][k].values()) for c in CELLS]
                                                  for a in REAL for k in ("coverage", "width")])
    md += ["### Coverage by level (all batches; at 30 min, the edge of the box, 0 by construction)"]
    return md + table(["part", "arm"] + [f"{v} min" for v in LEVELS],
                      [[a, NAME[c]] + [f4(x) for x in z["cov_level"].values()] for a in REAL for c, z in Y[a]["cells"].items()])


def bridge(Y: dict) -> list:
    """The hazard-only bridge between the four flat filters."""
    md = ["## Hazard-only bridge: the flat filters", "",
          "pf -> moving: numerics; moving -> hazard: the diffusion q; hazard -> constant: the uniform redraws h. "
          "Differences: the step's effect on the number to its left (negative = better)."]
    lines = [(a, f"RMSE, {w}", {c: Y[a]["cells"][c]["rmse"][s]["value"] for c in FLATS})
             for a in REAL for s, w in (("all", "all levels"), ("10-25", "10-25 min"))]
    lines += [(a, f"MAE n <= 3, {w}", {c: Y[a]["cells"][c][v]["value"] for c in FLATS})
              for a in REAL for v, w in (("first", "first visits"), ("rev", "revisits"))]
    lines += [("syn", f"MAE n <= 3, {p}, 12 settings", {
        c: float(np.mean([z["by_n"][p][c][:EARLY] for z in Y["syn"]["settings"].values()])) for c in FLATS}) for p in ("first", "rev")]
    lines += [(f, "RMSE", {c: z["cells"][c]["rmse"] for c in FLATS}) for f, z in Y["stress"].items()]
    rows = [[a, w, f4(v[FLATS[0]])] + [f"{f4(v[y])} ({sg(v[y] - v[x])})" for x, y in zip(FLATS, FLATS[1:])]
            for a, w, v in lines if np.isfinite(v[FLATS[0]])]
    return md + table(["part", "what"] + list(FLATS), rows)


def syn_tables(Y: dict) -> list:
    st, show = Y["syn"]["settings"], (REF, *CAND)
    md = ["## Synthetic streams by setting (b = 4, n <= 3)", "",
          "First visits: ratio to the arm's own flat; excess at n = 1. Revisits: gain with the neighbour / without it."]
    md += table(["setting"] + [f"{NAME[c]}: first ratio" for c in show] + [f"{NAME[c]}: excess, n = 1" for c in show],
                [[k] + [f4(z["cells"][c]["ratio"]) for c in show] + [ti(z["cells"][c]["excess_1"]) for c in show] for k, z in st.items()])
    md += table(["setting"] + [f"{NAME[c]}: gain" for c in show] + [f"{NAME[c]}: control gain" for c in show],
                [[k] + [ti(z["cells"][c][p]) for p in ("rev", "control") for c in show] for k, z in st.items()])
    md += ["### Error by n (n = 1..6)"]
    md += table(["setting", "visit"] + heads(CELLS), [[k, p] + [row(z["by_n"][p][c]) for c in CELLS] for k, z in st.items() for p in SYN])
    md += ["### Coverage of the 95 % interval (first / rev / control) and its width"]
    show = (*FLATS[1:], *show)
    return md + table(["setting"] + [f"{NAME[c]}{w}" for w in (": coverage", ": width") for c in show], [
        [k] + [" / ".join(f"{z[w][p][c]:.{d}f}" for p in SYN) for w, d in (("coverage", 3), ("width", 2)) for c in show] for k, z in st.items()])


def near_tables(Y: dict) -> list:
    md = ["## Near-repeats (real mode-0 responses, n = 1): error minus the arm's own flat's"]
    for lv in sorted(Y["near"], reverse=True):
        rows = []
        for k, z in Y["near"][lv]["configs"].items():
            d = z["decisions"]
            rows.append([k, f"{z['theta']:.2f}", f"{f4(z['flat']['moving flat'])} / {f4(z['flat'][FLAT])}",
                         f"{d['moving']['borrowed']} / {d['constant']['borrowed']} of {d['queries']}"] + [ti(z["excess"][c]) for c in BORROWING])
        md += [f"### Nominal {lv} min" + " (no role)" * (lv != str(NOMINAL))] + table(
            ["configuration", "theta*", "flat MAE, moving / constant", "borrowed, moving / constant"] + heads(BORROWING), rows)
    return md


def stress_tables(Y: dict) -> list:
    md = ["## Stress families: RMSE", "",
          "slope, mixed: theta units on [0, 3]; mode0, mode2, R4: minutes. Mean over the settings of a kind, then over the seeds (R4: over the "
          "redraws). A late boundary leaves two batches of the new level in the old segment and in its stored law; at a missed one nothing "
          "restarts and nothing is retrieved, and the two levels are stored as one segment."]
    rows = []
    for f, z in Y["stress"].items():
        x = z["facts"]
        found = f" ({pct(x['within2'])} of the changes found within 2 batches)" if np.isfinite(x["within2"]) else ""
        rows.append([f, str(z["streams"]), f"{x['batches']:.0f}", f"{x['changes']:.1f}", f"{x['boundaries']:.1f}{found}"]
                    + [f4(z["cells"][c]["rmse"]) for c in CELLS])
    md += table(["family", "streams", "batches", "true changes", "boundaries"] + heads(CELLS), rows)
    md += ["### By setting (slope: drift per observation; mixed: jump scale)"]
    show = ("moving flat", REF, FLAT, *CAND)
    rows = [[f, f"{v:g}"] + [f4(z["cells"][c]["settings"][i]) for c in show]
            for f, z in Y["stress"].items() if len(z["settings"]) > 1 for i, v in enumerate(z["settings"])]
    return md + table(["family", "setting"] + heads(show), rows)


def decision_tables(Y: dict) -> list:
    """What the vetoes do, and what recomputed ones would change."""
    lines = [(a, v, Y[a]["decisions"][v]) for a in REAL for v in ("first", "rev")] + [("syn, 12 settings", p, Y["syn"]["decisions"][p]) for p in SYN]
    lines += [(f"near, nominal {lv} min", "all configurations", z["decisions"]) for lv, z in Y["near"].items()]
    lines += [(f"stress: {f}", "scored batches", z["decisions"]) for f, z in Y["stress"].items()]
    lines = [x for x in lines if x[2]["queries"]]
    rows = [[a, v, str(z["queries"]), str(z["fired"]), *(str(z[d]["borrowed"]) for d in ("pf", "moving", "constant")), str(z["both"])]
            for a, v, z in lines]
    md = ["## The vetoes (every batch; from n = 7 on the decision of n = 6)"] + table(
        ["where", "visit", "queries", "rule fires", "pf veto borrows", "moving veto borrows", "constant veto borrows", "moving and constant"], rows)
    md += ["## Decisions a veto recomputed under dispersion would change (n <= 6; none is changed in the numbers above)", "",
           "reopened = the arm's veto blocks, the recomputed one borrows (harmful / beneficial / tie by the arm's error against flat's); closed = "
           "the reverse."]
    cell = lambda x: f"{x['reopened']} ({x['harmful']} / {x['beneficial']} / {x['tie']}); {x['closed']}"
    rows = [[a, v] + [cell(z[d][x]) for d in A.STORED for x in ("fixed", "mixture")] for a, v, z in lines]
    md += table(["where", "visit"] + [f"{NAME[f'{d} {x}']}: reopened; closed" for d in A.STORED for x in ("fixed", "mixture")], rows)
    md += ["## The moving grid against the particle filter it replaces", "",
           "Posterior means, grid minus particle filter, minutes. Precondition of the readings (decision 4): mean difference over all batches "
           f"within {AGREE['mean']} in every row; in R4, R20, P4 and P20 at least {pct(AGREE['share'])} of the batches with a true level of "
           f"{LOW}-30 min within {AGREE['within']}; in every part {pct(AGREE['same'])} of the vetoes equal among the fired queries with n <= "
           f"{C.M_WIN}. The other columns have no role. Where the posterior has several modes (often at 5 min, on rare batches above it) one run "
           "of 1,024 particles is itself off by 0.5 min and more; a few such batches make a large sd without any fault of the grid."]
    votes = lambda x: f"{x['same']} of {x['fired']}" if x["fired"] else "none fired: not asked"
    near_ = lambda a, x: f"{x['close']} of {x['high']}, {100 * x['close'] / x['high']:.1f} %" + " (no role)" * (a == "syn") if x["high"] else "-"
    rows = [[a, c, str(x["batches"]), sg(x["mean"]), near_(a, x), votes(x) if c == "veto" else "-",
             *(f4(x[k]) for k in ("q95", "sd", "sd_5", "sd_all", "largest"))] for a in (*REAL, "syn") for c, x in Y[a]["pf"].items()]
    return md + table(["part", "filter", "batches", "mean difference", f"{LOW}-30 min: within {AGREE['within']} min", f"equal vetoes, fired, n <= "
                       f"{C.M_WIN}", f"95 % within, {LOW}-30 min (no role)", f"sd, {LOW}-30 min (no role)", "sd, 5 min (no role)",
                       "sd, all (no role)", "largest (no role)"], rows)


def tables(Y: dict, V: dict, dev: str, m: dict, same: str) -> str:
    parts = (real_tables, bridge, syn_tables, near_tables, stress_tables, decision_tables)
    return "\n".join(top(Y, V, dev, m, same) + [line for f in parts for line in f(Y)]).rstrip() + "\n"


def saved_text(X: dict) -> str:
    """How many of the real redraws were compared with the saved particle filter runs (a difference stops load)."""
    n = {p: [saved(k, X[k]) is not None for k in X if k[0] == p] for p in ("near", *REAL)}
    if not any(any(v) for v in n.values()):
        return "The particle filters of the real parts were not compared with saved runs (none is here)."
    return "The particle filters of the real parts are the saved ones bit for bit: " + ", ".join(
        f"{sum(v)} of {len(v)} {p}" for p, v in n.items()) + "."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=G.DIR, help="folder of the runs and their manifest")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--dev", action="store_true", help="a development set (marked as such)")
    a = ap.parse_args(argv)
    if a.dev and M.in_folder(a.out or a.dir, G.DIR):
        C.fail(f"a development summary may not write to the study folder {G.DIR} or inside it. Nothing written.")
    precheck()
    if not a.dev:
        RUN.check_committed()                    # the code that gives the verdict is HEAD's
    m, X = load(a.dir, not a.dev)
    seeds = sorted({k[1] for k in X if k[0] == "syn"})
    Y = measures(X)
    V = readings(Y)
    dev, same = M.dev_note(m, seeds), saved_text(X)
    M.write(Path(a.out or a.dir), tables(Y, V, dev, m, same),
            dict(version=VERSION, development=dev or None, manifest=m["key"], commit=m["commit"], seeds=seeds, runs=len(X), limits=LIMITS, tol=M.TOL,
                 cut=A.CUT, taus={k: list(v) for k, v in A.TAUS.items()}, saved=same, readings=V, measures=Y))
    return 0


def precheck() -> None:
    """The runner's precheck, and the limits of the readings, the precondition and the decisions as the specification prints them."""
    RUN.precheck()
    t = RUN.spec_text()
    a = re.search(r"\|mean difference\| > (0\.\d+) min over all batches, under (\d+) % of the batches with true level (\d+)-30 min within "
                  r"(0\.\d+) min, or under (\d+) % equal vetoes among the fired queries with n <= (\d)", t)
    if not a or [float(x) for x in a.groups()] != [AGREE["mean"], 100 * AGREE["share"], LOW, AGREE["within"], 100 * AGREE["same"], C.M_WIN]:
        C.fail(f"the precondition's numbers are not those of {G.SPEC}")
    if f"1. {G.design()['masses'].capitalize()} masses." not in t:
        C.fail(f"the masses of the grid are not those of {G.SPEC}")
    for w in ("at least 2 % below moving-grid veto", "Every real first-visit ratio <= 1.02", "gains >= 2/3 of the positive moving-veto gains",
              "at most half the moving veto's, at n = 1 and at n <= 3", "synthetic revisit gain >= 2/3 of the positive moving-veto gain",
              "loss <= 0.02 against moving veto", "RMSE <= 1.05 times moving veto in every stress family", "undispersed, fixed, mixture",
              "Every other true change is missed, the first included", "R4 with boundaries two batches late and with missed jumps",
              "Two more families of the general claim; the four readings do not change", "The 95 % is asked of R4, R20, P4 and P20",
              "The sd at 10-30 min, the sd at 5 min and the pooled sd are printed without a role"):
        if w not in t:
            C.fail(f"{G.SPEC} does not say: {w}")


if __name__ == "__main__":
    sys.exit(main())
