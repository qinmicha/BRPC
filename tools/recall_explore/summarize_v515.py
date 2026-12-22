"""Summary of v5.15, between-visit dispersion of borrowed history (specification docs/notes/v515_spec.md, binding; records gen_v515.py,
prior and filter disperse.py).  Run from the repository root:

    python -m tools.recall_explore.summarize_v515 [--dir figs/recall/s15/v5.15] [--out FOLDER, default --dir]
    python -m tools.recall_explore.summarize_v515 --dir <runs> --dev        (a development set; never written to the study folder)

Exploratory.  The synthetic part has SYNTHETIC RESPONSES of our own emulator, the real parts reuse redraws and rows seen before; v5.12
is unchanged.
Input: the folder's manifest.json and one JSON per run.  Stops, naming the run, if one is missing, carries another manifest key or arms,
or: its queries are not the design's; the rule fires elsewhere than where a window is within eps; the numbers of a rule that does not
fire are not flat's; an error is not |estimate - theta*| or a saved mean not the estimate (2e-6 min); a coverage flag contradicts its
interval; component weights do not sum to 1 (1e-9), or U has not all of it where the rule does not fire; (near, R4, P4) flat, original
and reference are not the saved numbers of v5.13 (figs/recall/s13/v5.13) and v5.8 (figs/recall/s08/v5.8), where those are here.
Cells: flat; original = (eps, W) (0.45, 0.25); veto = v5.8's (summarize_v58.compose on original and its evidence); reference = (0.45,
0.02); fixed and mixture = the dispersed prior WHERE THE v5.8 VETO BORROWS, flat elsewhere (the decision is never the arm's own).
Aggregation.  syn: a setting = midpoint x gap x b, both orders and the queries n <= 3 equally weighted (v5.14's); first = B, rev = A' of
the main stream (with the neighbour), control = A' without B; unit of uncertainty = the seed.  near: v5.13's seven configurations; unit =
the redraw.  R4, P4: v5.8's (per run, seed means, over the seeds: summarize_v56).  Intervals (95 %): t over the paired units for
differences, percentiles of 2000 resamples of them for ratios and for the aggregates of the readings.  Readings use point values.
Excess = mean error - flat's (min).  Its positive part is taken per setting (per configuration in near) AFTER the averaging over seeds,
as in consultation 29's numbers (veto 0.141 on v5.14), then averaged over the settings with equal weight.  v5.13 called the mean of the
positive parts of the single comparisons "excess": printed beside it for near, without a role.
Readings, each new arm by itself, tolerance 1e-9 (nan fails); all four are required:
  1  nine settings gap 1-3, b 4, first visits: mean positive excess <= 1/2 the veto's, at n = 1 and at n <= 3;
  2  same settings, n <= 3: mean gain over flat >= 2/3 max(0, the veto's), on rev and on control;
  3  near, nominal 15 min: mean positive excess over the seven configurations <= 1/2 the veto's (10 min: beside it, no role);
  4  every gap-5 setting (three midpoints x b 4, 10, 20) in which the veto meets v5.14's three readings on these seeds meets them with the
     arm; R4 and P4: first ratio <= 1.02; R4: gain >= 2/3 max(0, the reference's); R4 and P4: coverage (theta* < 30, all visits, n <= 6:
     v5.8's reading) of the original rule minus the arm's <= 0.02.
v5.14's readings of a cell c: first ratio c / flat <= 1.02; gain of c on rev >= 2/3 max(0, the reference's); coverage of the 95 % interval
(first and rev together, n <= 3) of the original rule minus c's <= 0.02.
Decision (specification): both pass: fixed; one passes: that one; none: stop, no retuning.  A pass supports a mitigation claim only.
Neighbour mass (syn, queries where the rule fires): selection = the selection's weight on the other level (1 - wtrue), its prior mass =
0.75 of that; posterior = the final weight on the descendants of the other level's entrances (original: the tau = 0 filter).
Reopened: the v5.8 veto blocks, a veto recomputed from the arm's own evidence (lam > 1/3) would borrow; by the arm's error against flat's:
harmful / beneficial / tie (1e-9).  Closed: the reverse.  They change nothing in the cells."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Optional, Sequence

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8

from . import common as M
from . import core as C
from . import disperse as P
from . import gen_v513 as G3
from . import gen_v514 as G4
from . import gen_v515 as G
from . import run_v515 as RUN
from . import summarize_v514 as Z4
from .common import f4, sg, table, ti, untie, yn

VERSION = "v5.15 summary"
LIMITS = dict(harm=0.5, gain=2.0 / 3.0, first=1.02, cov=0.02)
NEW = tuple(P.ARMS)                              # fixed, mixture
CELLS = ("flat", "original", "veto", "reference", *NEW)
CAL = ("flat", "original", "veto", *NEW)         # the cells with a saved posterior
TESTED = ("veto", *NEW)                          # the cells v5.14's readings are taken of
SETTINGS, skey = Z4.SETTINGS, Z4.skey
CLOSE = tuple((m, g, 4) for m in G4.MIDS for g in (1, 2, 3))
FAR = tuple((m, 5, b) for m in G4.MIDS for b in G4.SIZES)
PARTS = Z4.PARTS                                 # first, rev, control
CONFIGS = tuple((b, c) for b in G3.SIZES for c in G3.CONFIGS[b])
NOMINAL = 15                                     # reading 3's level (min)
REAL = tuple(G.REAL)
SAVED = {"near": "figs/recall/s13/v5.13", "real": "figs/recall/s08/v5.8"}
ckey = lambda b, c: f"b{b} {c}"


# ------------------------------------------------------------------------------------------------------------ records
def expected(part: str, seed: int) -> list:
    """The labels of a record's queries (gen_v515.SYN_LABELS, NEAR_LABELS or REAL_LABELS, then n), in its order."""
    if part == "syn":
        return [(*c, *PARTS[p], n) for c in G.CONDITIONS for p, n in [("first", n) for n in range(1, G.NS + 1)]
                + [(p, n) for n in range(1, G.NS + 1) for p in ("rev", "control")]]
    if part == "near":
        return [(b, c, lv, 1) for b in G3.SIZES for lv in G3.NEAR for c in G3.CONFIGS[b]]
    return [(g, v, n) for g, n, v in S6.design(part, seed).queries]


LABELS = {"syn": G.SYN_LABELS, "near": G.NEAR_LABELS, **{a: G.REAL_LABELS for a in REAL}}


def saved_file(key: tuple) -> Path:
    """The saved run of the same stream: v5.13's redraw, v5.8's R4 or P4 (or v5.14's seed, for the tests)."""
    part, seed, j = key
    if part == "syn":
        return C.ROOT / G4.DIR / f"s{seed}.json"
    return C.ROOT / SAVED["near"] / f"s{seed}_r{j:02d}.json" if part == "near" else C.ROOT / SAVED["real"] / f"{G.name_of(*key)}.json"


def saved(key: tuple, rec: dict) -> Optional[list]:
    """The differences of flat, original and reference from the saved record of the same stream (v5.13's near-repeats; v5.8's R4, P4;
    v5.14's seeds, for the tests), or None where that file is not here."""
    part, f = key[0], saved_file(key)
    if not f.is_file():
        return None
    old, q, r, cal = json.loads(f.read_text(encoding="utf-8")), rec["queries"], rec["rules"], rec["calib"]
    mine = {(x, c): r[x][c] for x in ("flat", "original", "reference") for c in ("est", "err")}
    mine.update({("original", "lam"): r["original"]["lam"], **{("", c): q[c] for c in ("theta", "fired", "k")}})
    if part == "near":
        Q, z = old["queries"], old["rules"]["0.45"]
        at = {(Q["b"][i], Q["config"][i], Q["query"][i]): i for i in range(len(Q["n"])) if Q["kind"][i] == "near"}
        i = [at[k] for k in zip(q["b"], q["config"], q["level"])]
        want = {("flat", "est"): Q["flat_est"], ("flat", "err"): Q["flat_err"], ("", "theta"): Q["theta"], **{
            ("original", c): z[c] for c in ("est", "err", "lam")}, **{("", c): z[c] for c in ("fired", "k")}}
    elif part == "syn":
        Q = old["queries"]
        lab = list(zip(*(Q[c] for c in (*G.SYN_LABELS, "n", "arm"))))
        at = {k[:-1]: i for i, k in enumerate(lab) if k[-1] == "none"}
        i = [at[k] for k in zip(*(q[c] for c in (*G.SYN_LABELS, "n")))]
        want = {(x, c): Q[f"{x}_{c}"] for x in ("flat", "original", "reference") for c in ("est", "err")}
        want.update({("original", "lam"): Q["lam"], **{("", c): Q[c] for c in ("theta", "fired", "k")}})
        for x in ("flat", "original"):
            mine.update({(x, c): cal[x][c] for c in B.CALIB_KEYS})
            want.update({(x, c): old["calib"][x][c] for c in B.CALIB_KEYS})
    else:
        z, v = old["borrow"]["res"][S8.V], old["borrow"]["calib"]
        i = range(len(old["queries"]["n"]))
        name = {"flat": "flat", "original": "original", "reference": "wflat:0.02"}
        want = {(x, "est"): [e[0] for e in z[y]["est"]] for x, y in name.items()}
        want.update({(x, "err"): z[y]["mae"] for x, y in name.items()})
        want.update({("original", "lam"): z[S8.LAM]["lam"], ("", "theta"): v["theta"], ("", "fired"): z["original"]["fired"],
                     ("", "k"): old["queries"]["k"]})
        for x in ("flat", "original"):
            mine.update({(x, c): cal[x][c] for c in B.CALIB_KEYS})
            want.update({(x, c): v["res"][S8.V][x][c] for c in B.CALIB_KEYS})
    return [" ".join(k).strip() for k, w in want.items() if [w[n] for n in i] != list(mine[k])]


def check(rec: dict, key: tuple) -> list:
    """What is wrong with a record (module text)."""
    part, seed, j = key
    q, N = rec["queries"], len(expected(part, seed))
    lab = list(zip(*(q[c] for c in (*LABELS[part], "n"))))
    cols = [q[c] for c in q] + [v for r in rec["rules"].values() for v in r.values()] + [v for r in rec["calib"].values() for v in r.values()]
    if lab != expected(part, seed) or any(len(v) != N for v in cols + [v for r in rec["mass"].values() for v in r.values()]):
        return ["queries not those of the design"]
    if set(rec["rules"]) != set(CELLS) - {"veto"} or set(rec["calib"]) != set(CAL) - {"veto"} or set(rec["mass"]) != {"original", *NEW}:
        return ["rules not those of the design"]
    bad, a = [], M.arrays({c: q[c] for c in q if c not in LABELS[part]})
    fired, th, theta = a["fired"].astype(bool), a["theta"], None
    if part == "syn":
        sid, theta = C.sid_of(G4.STUDY, seed), [G4.levels(x[0], x[1], x[3])[int(x[5] == "first")] for x in lab]
        n_cand = [14 if x[4:6] == ("main", "rev") else 7 for x in lab]
        if any(s for s, x in zip(q["same"], lab) if x[5] == "first"):
            bad.append("a right-level window at a first visit")
        main = [i for i, x in enumerate(lab) if x[4:6] == ("main", "rev")]
        if any(rec["rules"]["flat"]["err"][i] != rec["rules"]["flat"]["err"][i + 1] for i in main):
            bad.append("the control's flat filter is not the main stream's")
    elif part == "near":
        rw, d = G3.rows(seed, j), G3.data()
        sid, n_cand = C.sid_of(G3.STUDY, seed, f"r{j}"), [G3.K_OF[x[1]] for x in lab]
        theta = [round(float(d["min0"][rw[C.LEVELS.index(x[2])]["near"][:x[0]]].mean()), 6) for x in lab]
        if rec.get("rows") != {str(lv): dict(hist=rw[l]["hist"].tolist(), near=rw[l]["near"].tolist())
                               for l, lv in enumerate(C.LEVELS) if lv in G3.NEAR}:
            bad.append("rows not those of its seed and redraw")
    else:
        w = S6.design(part, seed)
        name, b = G.REAL[part]
        sid = D.stream_number(name + "[SEMI-SYNTHETIC]" * (name != "plant1"), seed, "real", "")
        theta, n_cand = [float(C.LEVELS[w.labels[x[0]]]) for x in lab], [sum(g < x[0] for g, _, _ in w.laws) for x in lab]
        i = rec.get("info", {})
        if rec.get("labels") != w.labels or (i.get("name"), i.get("batch"), i.get("row_split"), i.get("split_id"), i.get("response")) != (
                name, b, "both", j, "real"):
            bad.append("not the stream of its name")
    if rec.get("sid") != sid or rec.get("synthetic_response") is not (part == "syn"):
        bad.append("stream number not its seed's, or the synthetic mark wrong")
    if np.abs(th - np.array(theta)).max() > M.ERR_TOL:
        bad.append("theta* is not the design's")
    if a["n_cand"].tolist() != n_cand:
        bad.append("candidates not those of the design")
    low = np.fmin(a["d2_same_min"].astype(float), a["d2_diff_min"].astype(float))
    if (fired != (a["win"] > 0)).any() or (fired != (low <= C.EPS ** 2)).any():
        bad.append("original does not fire exactly where a window is within eps")
    flat, p = rec["rules"]["flat"], C.context().prob
    for r in ("original", "reference", *NEW):
        z = rec["rules"][r]
        bad += M.rule_checks(r, flat["est"], flat["err"], th, z["est"], z["err"], fired, z["lam"])
    for r, z in rec["calib"].items():
        c = {k: np.array([M.NAN if v is None else v for v in z[k]], float) for k in z}
        if not all(np.isfinite(v).all() for v in c.values()):
            bad.append(f"posteriors of {r}: missing values")
            continue
        if (np.abs(c["mean"] - (p.err_zero + p.err_scale * np.array(rec["rules"][r]["est"], float))) > M.ERR_TOL).any():
            bad.append(f"saved posterior means of {r} are not its estimates")
        inside = np.minimum(th - c["q025"], c["q975"] - th)
        if (np.where(np.abs(inside) > 1e-6, inside > 0, c["cov"] > 0) != (c["cov"] > 0)).any():
            bad.append(f"coverage flags of {r} contradict its intervals")
        if any((c[k][~fired] != np.array(rec["calib"]["flat"][k], float)[~fired]).any() for k in c):
            bad.append(f"{r}'s posterior where the rule does not fire is not flat's")
    for r, z in rec["mass"].items():
        K = len(P.ARMS[r]) if r in NEW else 1
        u, x, y = np.array(z["U"], float), np.array(z["right"], float), np.array(z["other"], float)
        if x.shape != (N, K) or y.shape != (N, K) or not (np.abs(u + x.sum(1) + y.sum(1) - 1.0) <= 1e-9).all() or min(
                u.min(), x.min(), y.min()) < 0 or (u[~fired] != 1.0).any() or (x.sum(1)[np.array(q["same"]) == 0] != 0.0).any():
            bad.append(f"component weights of {r}: not shares of one posterior")
    if not bad and part != "syn":
        d = saved(key, rec)
        bad += [f"not the saved numbers of {SAVED['near' if part == 'near' else 'real']}: {', '.join(d[:4])}"] if d else []
    return bad


def load(folder, is_study: bool) -> tuple:
    """(manifest, {(part, seed, redraw or split id): record}) of a folder, every record checked."""
    m = C.read_manifest(folder)
    if m.get("study") != G.STUDY or m.get("development") is not (not is_study):
        C.fail(f"{folder}/manifest.json: a {'development' if m.get('development') else 'study'} manifest of {m.get('study')}; asked: the "
               f"{'study' if is_study else 'development'} set of {G.STUDY}")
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
                                                       development=not is_study, M=C.M_PART, taus={a: list(t) for a, t in P.ARMS.items()}).items()
               if rec.get(k) != v] or check(rec, key)
        if bad:
            C.fail(f"{n}.json is not that run: " + "; ".join(bad))
        out[key] = rec
    return m, out


def flatten(recs: Sequence[dict]) -> SimpleNamespace:
    """The queries of records joined (unit = the record), the veto and the dispersed arms composed: err and cal per cell, raw = the
    dispersed filters' own errors, again = a veto recomputed from their evidence, mass per rule (U [N], right and other [N, taus])."""
    arms = tuple(recs[0]["taus"])
    num = lambda v: np.array([M.NAN if x is None else x for x in v], float)
    col = lambda f, g=num: np.concatenate([g(f(r)) for r in recs])
    q = {c: col(lambda r, c=c: r["queries"][c], np.array) for c in recs[0]["queries"] if c not in ("wtrue", "d2_same_min", "d2_diff_min")}
    err = {r: col(lambda x, r=r: x["rules"][r]["err"]) for r in ("flat", "original", "reference", *arms)}
    lam = {r: col(lambda x, r=r: x["rules"][r]["lam"]) for r in ("original", *arms)}
    cal = {r: {k: col(lambda x, r=r, k=k: x["calib"][r][k]) for k in B.CALIB_KEYS} for r in ("flat", "original", *arms)}
    n, fired = q["n"].astype(int), q["fired"].astype(bool)
    z = M.compose(n, err["flat"], err["original"], fired, lam["original"], cal["flat"], cal["original"])
    use = z.borrow
    return SimpleNamespace(
        q=q, n=n, units=len(recs), H=z.H, borrow=use, lam=lam, wtrue=col(lambda r: r["queries"]["wtrue"]), raw={a: err[a] for a in arms},
        again={a: S8.veto_choice(n, fired, lam[a], range(len(n))) for a in arms},
        err=dict(flat=err["flat"], original=err["original"], veto=z.err[M.VETO], reference=err["reference"],
                 **{a: np.where(use, err[a], err["flat"]) for a in arms}),
        cal=dict(flat=cal["flat"], original=cal["original"], veto=z.cal[M.VETO],
                 **{a: {k: np.where(use, cal[a][k], cal["flat"][k]) for k in B.CALIB_KEYS} for a in arms}),
        mass={r: {k: np.concatenate([np.array(x["mass"][r][k], float) for x in recs]) for k in ("U", "right", "other")} for r in ("original", *arms)})


# ------------------------------------------------------------------------------------------------------------ measures
def reopened(R, i) -> dict:
    """Of the queries i: fired, blocked by the v5.8 veto, borrowed, and per new arm the decisions a recomputed veto would change."""
    i = np.asarray(i).ravel()
    H, use = R.H[i], R.borrow[i]
    out = dict(queries=int(i.size), fired=int(H.sum()), blocked=int((H & ~use).sum()), borrowed=int(use.sum()))
    for a in NEW:
        d, op = untie(R.raw[a][i] - R.err["flat"][i]), H & ~use & R.again[a][i]
        out[a] = dict(reopened=int(op.sum()), harmful=int((op & (d > 0)).sum()), beneficial=int((op & (d < 0)).sum()), tie=int((op & (d == 0)).sum()),
                      closed=int((use & ~R.again[a][i]).sum()))
    return out


def masses(R, i) -> dict:
    """Neighbour mass of the queries i where the rule fires (module text): selection, its prior mass, and per rule the posterior weight on
    the other level, the right one and U, the other level's share of the history, and (new arms) the weights by tau."""
    i = np.asarray(i).ravel()
    i = i[R.H[i]]
    if not i.size:
        return dict(queries=0)
    s = float((1.0 - R.wtrue[i]).mean())
    out = dict(queries=int(i.size), selection=s, prior=(1.0 - C.W25) * s)
    for r, z in R.mass.items():
        o, g, u = z["other"][i], z["right"][i], z["U"][i]
        h = float((o.sum(1) + g.sum(1)).mean())
        out[r] = dict(other=float(o.sum(1).mean()), right=float(g.sum(1).mean()), U=float(u.mean()), share=float(o.sum(1).mean()) / h if h else M.NAN,
                      tau_right=g.mean(0).tolist(), tau_other=o.mean(0).tolist())
    return out


def index(R) -> dict:
    """{(setting, part): row indices [orders, n, seeds]} of the syn part (every record has the design's queries in one order)."""
    lab, L = expected("syn", 0), {}
    for j, x in enumerate(lab):
        part = next(p for p, w in PARTS.items() if w == x[4:6])
        L.setdefault((x[:3], part), {})[x[3], x[6]] = j
    off = len(lab) * np.arange(R.units)
    return {k: np.array([[d[o, n] + off for n in range(1, G.NS + 1)] for o in G4.ORDERS]) for k, d in L.items()}


def readings514(name: str, ratio: float, gain: float, limit: float, loss: float) -> list:
    """v5.14's three readings of a cell in a setting (limit = 2/3 max(0, the reference's gain))."""
    return [M.cond("1", name, "first ratio", ratio, "<=", LIMITS["first"]), M.cond("2", name, "revisit gain", gain, ">=", limit),
            M.cond("3", name, "coverage loss", loss, "<=", LIMITS["cov"])]


def setting(R, I: dict, s: tuple, W: np.ndarray) -> dict:
    """The numbers of one syn setting: per cell v5.14's readings with their intervals; paired differences; error by n; coverage, width;
    neighbour mass; reopened decisions."""
    ix = {p: I[s, p] for p in PARTS}
    e = {p: {c: R.err[c][i] for c in CELLS} for p, i in ix.items()}                       # [orders, n, seeds]
    u = {p: {c: v.mean((0, 1)) for c, v in x.items()} for p, x in e.items()}              # per seed, n <= 3
    cov = {c: {p: R.cal[c]["cov"][ix[p]].mean((0, 1)) for p in PARTS} for c in CAL}
    both = {c: 0.5 * (v["first"] + v["rev"]) for c, v in cov.items()}
    gain = {p: {c: u[p]["flat"] - u[p][c] for c in CELLS[1:]} for p in ("rev", "control")}
    lim = M.gain_limit(float(gain["rev"]["reference"].mean()), LIMITS["gain"])
    out = dict(limit=lim, cells={}, pairs={a: {p: M.tint(u[p][a] - u[p]["veto"]) for p in PARTS} for a in NEW},
               reference=dict(gain=M.tint(gain["rev"]["reference"]), ratio=M.ratio(u["first"]["reference"], u["first"]["flat"])),
               by_n={p: {c: v.mean((0, 2)).tolist() for c, v in x.items()} for p, x in e.items()},
               coverage={c: dict({p: float(v.mean()) for p, v in x.items()}, both=float(both[c].mean())) for c, x in cov.items()},
               width={c: {p: float((R.cal[c]["q975"] - R.cal[c]["q025"])[i].mean()) for p, i in ix.items()} for c in CAL},
               mass={p: dict(masses(R, i), by_n=[masses(R, i[:, k]) for k in range(G.NS)]) for p, i in ix.items()},
               reopened={p: reopened(R, i) for p, i in ix.items()})
    for c in ("original", *TESTED):
        f, x = u["first"], both["original"] - both[c]
        cond = readings514(skey(*s), M.ratio(f[c], f["flat"]), float(gain["rev"][c].mean()), lim, float(x.mean()))
        out["cells"][c] = dict(
            ratio=cond[0]["value"], ratio_ci=M.boot(lambda w, c=c: (w @ f[c]) / (w @ f["flat"]), W), excess=M.tint(f[c] - f["flat"]),
            excess_1=M.tint((e["first"][c] - e["first"]["flat"])[:, 0].mean(0)), gain=M.tint(gain["rev"][c]), control=M.tint(gain["control"][c]),
            margin_ci=M.boot(lambda w, c=c: (w @ gain["rev"][c] - LIMITS["gain"] * np.maximum(w @ gain["rev"]["reference"], 0.0)) / R.units, W),
            loss=M.tint(x), holds={z["reading"]: z["met"] for z in cond}, all=all(z["met"] for z in cond))
    return out


def positive(d: Dict[str, np.ndarray], W: np.ndarray) -> dict:
    """{cell: excess [settings, units]} -> per cell the mean over the settings of the positive part of the setting's mean excess, its
    interval, that of the new arms' value minus half the veto's and over the veto's, and the settings' means."""
    n = W.sum(1)[:, None]
    f = lambda x: np.maximum(x.mean(1), 0.0).mean()
    g = lambda x: np.maximum(W @ x.T / n, 0.0).mean(1)
    v = g(d["veto"])
    out = {}
    for c, x in d.items():
        with np.errstate(invalid="ignore", divide="ignore"):
            out[c] = dict(value=float(f(x)), ci=M.boot(lambda _: g(x), W), settings=x.mean(1).tolist(), per_unit=float(np.maximum(x, 0.0).mean()),
                          margin_ci=M.boot(lambda _: g(x) - LIMITS["harm"] * v, W), of_veto=f(x) / f(d["veto"]) if f(d["veto"]) else M.NAN,
                          of_veto_ci=M.boot(lambda _: g(x) / v, W))
    return out


def average(d: Dict[str, np.ndarray], W: np.ndarray) -> dict:
    """{cell: gain [settings, units]} -> per cell the mean over settings and units (t interval over the units), the interval of the new
    arms' value minus 2/3 of the veto's positive one, and its share of the veto's."""
    n, v = W.sum(1), d["veto"].mean(0)
    out = {}
    for c, x in d.items():
        y = x.mean(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[c] = dict(M.tint(y), margin_ci=M.boot(lambda w: (w @ y - LIMITS["gain"] * np.maximum(w @ v, 0.0)) / n, W),
                          settings=x.mean(1).tolist(), of_veto=float(y.mean() / v.mean()) if v.mean() else M.NAN,
                          of_veto_ci=M.boot(lambda w: (w @ y) / (w @ v), W))
    return out


def syn(recs: Sequence[dict]) -> dict:
    """The syn part: every setting, and the aggregates of readings 1 and 2 over the nine close settings at b = 4."""
    R = flatten(recs)
    I, W = index(R), M.boot_weights(R.units, 515)
    d = lambda c, s, p, ns: (R.err[c] - R.err["flat"])[I[s, p][:, ns]].mean((0, 1))
    ex = lambda ns: positive({c: np.array([d(c, s, "first", ns) for s in CLOSE]) for c in ("original", "reference", *TESTED)}, W)
    return dict(settings={skey(*s): setting(R, I, s, W) for s in SETTINGS}, excess={"n = 1": ex(slice(0, 1)), "n <= 3": ex(slice(0, G.NS))},
                gain={p: average({c: np.array([-d(c, s, p, slice(0, G.NS)) for s in CLOSE]) for c in ("original", "reference", *TESTED)}, W)
                      for p in ("rev", "control")},
                reopened={p: reopened(R, np.concatenate([I[s, p].ravel() for s in SETTINGS])) for p in PARTS})


def near(recs: Sequence[dict]) -> dict:
    """The near-repeats per nominal level: every configuration, and the mean positive excess over them (reading 3 at 15 min)."""
    R = flatten(recs)
    W, out = M.boot_weights(R.units, 513), {}
    at = lambda lv, b, c: np.flatnonzero((R.q["level"] == lv) & (R.q["b"] == b) & (R.q["config"] == c))      # one per redraw, in order
    for lv in G3.NEAR:
        ix = {ckey(*k): at(lv, *k) for k in CONFIGS}
        if any(len(i) != R.units for i in ix.values()):
            C.fail("a near-repeat is missing in a redraw")
        out[str(lv)] = dict(
            configs={k: dict(theta=float(R.q["theta"][i].mean()), flat=float(R.err["flat"][i].mean()), fired=int(R.H[i].sum()),
                             borrowed=int(R.borrow[i].sum()), excess={c: M.tint(R.err[c][i] - R.err["flat"][i]) for c in CELLS[1:]},
                             mass=masses(R, i), reopened=reopened(R, i), coverage={c: float(R.cal[c]["cov"][i].mean()) for c in CAL})
                     for k, i in ix.items()},
            excess=positive({c: np.array([(R.err[c] - R.err["flat"])[i] for i in ix.values()]) for c in ("original", "reference", *TESTED)}, W),
            reopened=reopened(R, np.concatenate(list(ix.values()))))
    return out


def real(X: Dict[tuple, dict], part: str) -> dict:
    """R4 or P4 in v5.8's aggregation (summarize_v56.measure, paired, calibration) with the new cells; {(seed, split id): record}."""
    Q = {}
    for k, rec in X.items():
        r = flatten([rec])
        Q[k] = SimpleNamespace(n=r.n, rev=r.q["visit"] == "rev", lev=np.round(r.q["theta"]).astype(int), err=r.err, cal=r.cal, R=r)
    m = {c: S6.measure(Q, c) for c in CELLS}
    cal = {c: S6.calibration(Q, c) for c in CAL}
    R = flatten([X[k] for k in sorted(X)])
    rev, early = R.q["visit"] == "rev", R.n <= S6.EARLY
    by_n = {v: {c: [float(R.err[c][x & (R.n == n)].mean()) if (x & (R.n == n)).any() else M.NAN for n in range(1, S8.HORIZON + 1)] for c in CELLS}
            for v, x in (("first", ~rev), ("rev", rev))}
    return dict(cells=m, pairs={f"{a} - {b}": S6.paired(Q, a, b) for a in NEW for b in ("veto", "flat")}, by_n=by_n,
                coverage={c: {s: {v: cal[c][s][v]["cov"] for v in ("first", "rev", "all")} for s in cal[c]} for c in CAL},
                width={c: cal[c]["theta* < 30"]["all"]["width"] for c in CAL},
                early_coverage={c: float(R.cal[c]["cov"][early & (R.q["theta"] < S6.EDGE)].mean()) for c in CAL},
                mass={v: masses(R, np.flatnonzero(x & early)) for v, x in (("first", ~rev), ("rev", rev))},
                reopened={f"{v}, {w}": reopened(R, np.flatnonzero(x & y)) for v, x in (("first", ~rev), ("rev", rev))
                          for w, y in (("n <= 3", early), ("n <= 6", np.ones(len(rev), bool)))})


def measures(X: Dict[tuple, dict]) -> dict:
    part = lambda p: {k[1:]: X[k] for k in sorted(X, key=lambda k: (k[0], k[1], -1 if k[2] is None else k[2])) if k[0] == p}
    return dict(syn=syn(list(part("syn").values())), near=near(list(part("near").values())), **{a: real(part(a), a) for a in REAL})


# ------------------------------------------------------------------------------------------------------------ readings
def conditions(Y: dict, a: str) -> list:
    """The conditions of the four readings for the arm a (module text), each with its interval, seeds or settings beside it."""
    S, out = Y["syn"], []

    def add(reading, where, what, value, op, limit, **more):
        out.append(dict(M.cond(reading, where, what, value, op, limit), **more))

    def share(x):
        return dict(of_veto=x[a]["of_veto"], of_veto_ci=x[a]["of_veto_ci"])
    for w in ("n = 1", "n <= 3"):
        x = S["excess"][w]
        add("1", "syn gap 1-3, b 4", f"mean positive first-visit excess, {w} (1/2 the veto's)", x[a]["value"], "<=",
            LIMITS["harm"] * x["veto"]["value"], ci=x[a]["ci"], **share(x))
    for p, w in (("rev", "with the neighbour (main)"), ("control", "without it (control)")):
        x = S["gain"][p]
        add("2", "syn gap 1-3, b 4", f"mean revisit gain {w} (2/3 of the veto's)", x[a]["mean"], ">=",
            M.gain_limit(x["veto"]["mean"], LIMITS["gain"]), ci=[x[a]["lo"], x[a]["hi"]], **share(x))
    x = Y["near"][str(NOMINAL)]["excess"]
    add("3", f"near-repeats, nominal {NOMINAL} min", "mean positive excess (1/2 the veto's)", x[a]["value"], "<=",
        LIMITS["harm"] * x["veto"]["value"], ci=x[a]["ci"], **share(x))
    holds = lambda s, c: S["settings"][skey(*s)]["cells"][c]["all"]
    kept = [s for s in FAR if holds(s, "veto")]
    lost = [skey(*s) for s in kept if not holds(s, a)]
    add("4", "syn gap 5", "settings that hold with the veto and still hold", len(kept) - len(lost), ">=", len(kept),
        kept=[skey(*s) for s in kept], lost=lost)
    for r in REAL:
        f = Y[r]["cells"][a]["first"]
        add("4", r, "first ratio", f["ratio"], "<=", LIMITS["first"], seeds=f["ratio_seeds"])
    m = Y["R4"]["cells"]
    add("4", "R4", "revisit gain (2/3 of the reference's)", m[a]["gain"], ">=", M.gain_limit(m["reference"]["gain"], LIMITS["gain"]),
        seeds={s: m[a]["rev"]["flat_seeds"][s] - v for s, v in m[a]["rev"]["seeds"].items()})
    for r in REAL:
        c = {x: Y[r]["coverage"][x]["theta* < 30"]["all"] for x in ("original", a)}
        add("4", r, "coverage loss against the original rule (n <= 6, all visits, theta* < 30)", c["original"] - c[a], "<=", LIMITS["cov"], coverage=c[a])
    return out


def readings(Y: dict) -> dict:
    """Per new arm: the conditions, the four readings, pass; and the specification's decision."""
    arms, said = {}, []
    for a in NEW:
        c = conditions(Y, a)
        met = {r: all(x["met"] for x in c if x["reading"] == r) for r in "1234"}
        failed = [r for r in met if not met[r]]
        arms[a] = dict(conditions=c, met=met, passes=not failed, failed=failed)
        said.append(f"veto + {a} " + (f"fails reading{'s' * (len(failed) > 1)} {', '.join(failed)}" if failed else "passes all four readings"))
    ok = [a for a in NEW if arms[a]["passes"]]
    choice = None if not ok else ok[0] if len(ok) == 1 else "fixed"
    decision = ("stop: no retuning of tau, pi or W on these data" if not ok else
                choice + " (both pass: the specification prefers it)" * (len(ok) == 2) + "; a mitigation claim only")
    return dict(arms=arms, choice=choice, decision=decision, verdict="; ".join(said) + f". Decision: {decision}")


# ------------------------------------------------------------------------------------------------------------ output
iv = lambda v: f"[{f4(v[0])}, {f4(v[1])}]"
siv = lambda v: f"[{sg(v[0])}, {sg(v[1])}]"
pct = lambda v: "-" if v is None or not np.isfinite(v) else f"{100.0 * v:.0f} %"
row = lambda v: " ".join(f"{x:.3f}" if np.isfinite(x) else "-" for x in v)
NAME = {**{c: c for c in CELLS}, **{a: f"veto + {a}" for a in NEW}}
RULES = ("original", *NEW)                       # the rules with component weights
SHOWN = ("original", "veto", *NEW, "reference")


def cond_text(c: dict) -> str:
    """value [interval] and its share of the veto's [paired interval]; or the count of the gap-5 settings; the seeds' values; the coverage."""
    if "kept" in c:
        return f"{c['value']:.0f} of {len(c['kept'])}" + (f" (lost: {'; '.join(c['lost'])})" if c["lost"] else "")
    if "ci" in c:
        lo, hi = c["of_veto_ci"]
        return f"{sg(c['value'])} {siv(c['ci'])}, {pct(c['of_veto'])} [{pct(lo)}, {pct(hi)}] of the veto's"
    f = f4 if c["what"] == "first ratio" else sg
    return f"{f(c['value'])} " + (f"(seeds {', '.join(f(v) for v in c['seeds'].values())})" if "seeds" in c else f"(coverage {f4(c['coverage'])})")


def top(Y: dict, V: dict, dev: str, m: dict, same: str) -> list:
    """Verdict, what was run, the four readings, the aggregates for every cell."""
    n = {p: sum(RUN.parse(r)[0] == p for r in m["runs"]) for p in G.PARTS}
    S, N = Y["syn"], Y["near"]
    md = ["# v5.15: between-visit dispersion of borrowed history (exploratory)", "", (f"**{dev}** " if dev else "") + f"**{V['verdict']}.**", "",
          f"Runs: {n['syn']} synthetic seeds (v5.14's generator: SYNTHETIC RESPONSES of our emulator + N(0, 0.10^2)), {n['near']} near-repeat "
          f"redraws of v5.13, {n['R4']} + {n['P4']} redraws R4 + P4 of v5.8 (real rows seen before). Specification docs/notes/v515_spec.md; "
          f"definitions tools/recall_explore/summarize_v515.py. {same}", "",
          f"Arms: the stored law shifted once at entrance by N(0, tau^2) truncated to [1, 30] min; fixed tau = {P.TAU_FIXED:.3f} min; mixture "
          f"tau = {', '.join(f'{t:g}' for t in P.TAUS)} min, equal masses. Both borrow exactly where the v5.8 veto borrows and are flat elsewhere. "
          "veto = v5.8's; original = (0.45, 0.25); reference = (0.45, 0.02). Minutes; n <= 3 unless said; [95 % interval over the paired seeds or "
          "redraws].", "", "## Readings (all four required)", ""]
    for a, z in V["arms"].items():
        md.append(f"- veto + {a}: **{'pass' if z['passes'] else 'fail'}** (" + ", ".join(f"{r} {yn(k)}" for r, k in z["met"].items()) + ")")
    rows = []
    for x in zip(*(V["arms"][a]["conditions"] for a in NEW)):
        c = x[0]
        rows.append([c["reading"], c["setting"], c["what"], f"{c['op']} " + (f"{c['limit']:.0f}" if "kept" in c else f4(c["limit"]))]
                    + [t for z in x for t in (cond_text(z), yn(z["met"]))])
    md += table(["reading", "where", "what", "limit"] + [t for a in NEW for t in (NAME[a], "met")], rows)
    md += ["The positive part is taken per setting (configuration) after averaging over seeds (redraws), then averaged with equal weights. Point "
           "values decide.", "", "### The same aggregates for every cell"]
    role = lambda lv: "" if lv == str(NOMINAL) else " (no role)"
    levels = sorted(N, reverse=True)
    lines = [(f"first-visit positive excess, {w}", x) for w, x in S["excess"].items()]
    lines += [(f"near-repeats, nominal {lv} min, positive excess{role(lv)}", N[lv]["excess"]) for lv in levels]
    rows = [[t] + [f"{f4(x[c]['value'])} {iv(x[c]['ci'])}" for c in SHOWN] for t, x in lines]
    rows += [[f"near-repeats, nominal {lv} min, positive part per redraw (v5.13's excess, no role)"]
             + [f4(N[lv]["excess"][c]["per_unit"]) for c in SHOWN] for lv in levels]
    rows += [[f"revisit gain, {'main' if p == 'rev' else 'control'}"] + [ti(x[c]) for c in SHOWN] for p, x in S["gain"].items()]
    return md + table(["quantity"] + [NAME[c] for c in SHOWN], rows)


def settings514(st: dict) -> list:
    """v5.14's readings in the 36 settings for the veto and the new arms."""
    held = lambda z: "yes" if z["all"] else "fails " + ", ".join(r for r, v in z["holds"].items() if not v)
    no = lambda z, r: "" if z["holds"][r] else " (no)"
    each = lambda what: [f"{NAME[c]}: {what}" for c in TESTED]
    diff = [f"{NAME[a]} - veto" for a in NEW]
    md = ["## v5.14's readings in the 36 settings", "",
          "Per setting and cell: 1 first ratio to flat <= 1.02; 2 gain at revisits >= the limit (2/3 of the reference's positive gain); 3 coverage "
          "lost against the original rule <= 0.02.", "", "### Map: yes, or the failing readings (veto / fixed / mixture)"]
    rows = []
    for g in G4.GAPS:
        for b in G4.SIZES:
            rows.append([f"{g:g} min", str(b)] + [" / ".join(held(st[skey(x, g, b)]["cells"][c]) for c in TESTED) for x in G4.MIDS])
    md += table(["gap", "b"] + [f"{x:g} min" for x in G4.MIDS], rows)
    md += ["Settings where all three hold: " + ", ".join(f"{NAME[c]} {sum(z['cells'][c]['all'] for z in st.values())} of {len(st)}" for c in TESTED)
           + ".", "", "### Reading 1: first visits"]
    rows = []
    for k, z in st.items():
        c = [z["cells"][x] for x in TESTED]
        rows.append([k] + [f"{f4(x['ratio'])} {iv(x['ratio_ci'])}{no(x, '1')}" for x in c] + [ti(x["excess_1"]) for x in c]
                    + [ti(z["pairs"][a]["first"]) for a in NEW])
    md += table(["setting"] + each("ratio") + each("excess, n = 1") + diff, rows)
    md += ["### Reading 2: revisits (main), and the control's gain"]
    rows = []
    for k, z in st.items():
        c = [z["cells"][x] for x in TESTED]
        rows.append([k, f4(z["limit"])] + [f"{ti(x['gain'])}{no(x, '2')}" for x in c] + [ti(z["pairs"][a]["rev"]) for a in NEW]
                    + [ti(x["control"]) for x in c])
    md += table(["setting", "limit"] + each("gain") + [f"{x}, MAE" for x in diff] + each("control gain"), rows)
    md += ["### Reading 3: coverage lost against the original rule"]
    rows = [[k] + [f"{ti(z['cells'][c]['loss'])}{no(z['cells'][c], '3')}" for c in TESTED] for k, z in st.items()]
    return md + table(["setting"] + [NAME[c] for c in TESTED], rows)


def by_setting(st: dict) -> list:
    """Error by n, coverage and width, neighbour mass, weights by tau."""
    md = ["## Error by n (n = 1 2 3; minutes)"]
    md += table(["setting", "visit"] + [NAME[c] for c in CELLS],
                [[k, p] + [row(z["by_n"][p][c]) for c in CELLS] for k, z in st.items() for p in PARTS])
    md += ["## Coverage of the 95 % interval and its width (minutes)", "", "first / rev / both (width: first / rev)."]
    rows = []
    for k, z in st.items():
        rows.append([k] + [" / ".join(f4(z["coverage"][c][p]) for p in ("first", "rev", "both")) for c in CAL]
                    + [" / ".join(f"{z['width'][c][p]:.2f}" for p in ("first", "rev")) for c in CAL])
    md += table(["setting"] + [f"{NAME[c]}: coverage" for c in CAL] + [f"{NAME[c]}: width" for c in CAL], rows)
    md += ["## Neighbour mass", "", "Revisits (main) where the rule fires. selection = the selection's weight on the neighbouring level (its prior mass "
           "is 0.75 of that); posterior = the final weight on its entrances (n <= 3; in brackets n = 1 2 3), under the original prior and the "
           "dispersed ones. Last columns: first visits, the posterior weight on the history, all of it the neighbour's."]
    each = lambda z, r: " ".join(f"{x[r]['other']:.2f}" if x["queries"] else "-" for x in z["by_n"])
    two = [(k, z["mass"]["rev"], z["mass"]["first"]) for k, z in st.items() if z["mass"]["rev"]["queries"]]
    rows = [[k, str(x["queries"]), f4(x["selection"]), f4(x["prior"])] + [f"{f4(x[r]['other'])} ({each(x, r)})" for r in RULES]
            + [f4(y[r]["other"]) if y["queries"] else "-" for r in RULES] for k, x, y in two]
    md += table(["setting", "queries", "selection", "prior mass"] + [f"posterior: {r}" for r in RULES] + [f"first visits: {r}" for r in RULES], rows)
    md += [f"### Mixture: posterior weight by tau ({', '.join(f'{t:g}' for t in P.TAUS)} min; equal prior weights)"]
    tail = lambda z: [row(z["mixture"]["tau_other"]), f"{z['mixture']['U']:.3f}"] if z["queries"] else ["-", "-"]
    return md + table(["setting", "revisits: right level", "revisits: neighbour", "revisits: U", "first visits: neighbour", "first visits: U"],
                      [[k, row(x["mixture"]["tau_right"]), *tail(x), *tail(y)] for k, x, y in two])


def reopened_table(Y: dict) -> list:
    S, st = Y["syn"], Y["syn"]["settings"]

    def line(where, visit, z):
        o = [f"{z[a]['reopened']} ({z[a]['harmful']} / {z[a]['beneficial']} / {z[a]['tie']})" for a in NEW]
        return [where, visit, str(z["fired"]), str(z["blocked"]), *o, *(str(z[a]["closed"]) for a in NEW)]
    rows = [line("syn, all 36 settings", p, S["reopened"][p]) for p in PARTS]
    rows += [line(f"near, nominal {lv} min", "all configurations", z["reopened"]) for lv, z in Y["near"].items()]
    rows += [line(a, v, z) for a in REAL for v, z in Y[a]["reopened"].items() if z["queries"]]
    rows += [line(k, p, z["reopened"][p]) for k, z in st.items() for p in PARTS
             if z["reopened"][p]["blocked"] or any(z["reopened"][p][a]["closed"] for a in NEW)]
    return ["## Decisions a veto recomputed under dispersion would change (none is changed in the numbers above)", "",
            "blocked = fired and blocked by the v5.8 veto; reopened = of these, the recomputed veto borrows (harmful / beneficial / tie by the arm's "
            "error against flat's); closed = borrowed by the v5.8 veto, blocked by the recomputed one."] + table(
        ["where", "visit", "fires", "blocked"] + [f"reopened: {a}" for a in NEW] + [f"closed: {a}" for a in NEW], rows)


def real_tables(Y: dict) -> list:
    """The near-repeats by configuration, R4 and P4."""
    md = ["## Near-repeats (real mode-0 responses, n = 1)", "", "Error minus flat's over the redraws; borrowed = by the v5.8 veto; history = its "
          "posterior weight where the rule fires. Nominal 15 min is reading 3; 10 min has no role."]
    for lv in sorted(Y["near"], reverse=True):
        rows = []
        for k, z in Y["near"][lv]["configs"].items():
            rows.append([k, f"{z['theta']:.2f}", f4(z["flat"]), f"{z['borrowed']} of {z['excess']['veto']['n']}"] + [ti(z["excess"][c]) for c in SHOWN]
                        + [f4(z["mass"][r]["right"]) if z["mass"]["queries"] else "-" for r in RULES])
        md += [f"### Nominal {lv} min"] + table(["configuration", "theta*", "flat MAE", "borrowed"] + [NAME[c] for c in SHOWN]
                                                + [f"history: {r}" for r in RULES], rows)
    md += ["## R4 and P4 (v5.8's redraws and aggregation: seed means, then over the seeds)"]
    for a in REAL:
        z, rows = Y[a], []
        for c in CELLS:
            x, f = z["cells"][c], z["cells"][c]["first"]
            cov = [f4(z["coverage"][c]["theta* < 30"]["all"]), f4(z["early_coverage"][c]), f4(z["width"][c])] if c in CAL else ["-"] * 3
            rows.append([NAME[c], f"{f4(f['ratio'])} ({', '.join(f4(v) for v in f['ratio_seeds'].values())})", f4(f["mae"]), f4(x["rev"]["mae"]),
                         sg(x["gain"]), *cov, row(z["by_n"]["first"][c]), row(z["by_n"]["rev"][c])])
        md += [f"### {a}"] + table(["cell", "first ratio (seeds)", "MAE first", "MAE rev", "gain", "coverage (< 30 min, n <= 6)", "coverage n <= 3",
                                    "width", "first by n = 1..6", "rev by n = 1..6"], rows)
        md += ["Paired differences of the MAE, n <= 3 (seed means [95 % t interval over the seeds])"]
        md += table(["difference", "first visits", "revisits"], [[f"veto + {k}"] + [ti(x[v]) if x[v]["n"] else "-" for v in ("first", "rev")]
                                                                 for k, x in z["pairs"].items()])
    return md


def tables(Y: dict, V: dict, dev: str, m: dict, same: str) -> str:
    st = Y["syn"]["settings"]
    return "\n".join(top(Y, V, dev, m, same) + settings514(st) + by_setting(st) + reopened_table(Y) + real_tables(Y)).rstrip() + "\n"


def saved_text(X: dict) -> str:
    """How many of the real redraws were compared with the saved runs (a difference stops load)."""
    n = {p: [saved_file(k).is_file() for k in X if k[0] == p] for p in G.PARTS[1:]}
    if not any(any(v) for v in n.values()):
        return "Flat, original and reference of the real parts were not compared with saved runs (none is here)."
    return "Flat, original and reference are the saved numbers bit for bit: " + ", ".join(
        f"{sum(v)} of {len(v)} {'near-repeat redraws (v5.13)' if p == 'near' else p + ' redraws (v5.8)'}" for p, v in n.items()) + " (v5.13 saved no reference for the near-repeats)."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=G.DIR, help="folder of the runs and their manifest")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    ap.add_argument("--dev", action="store_true", help="a development set (marked as such)")
    a = ap.parse_args(argv)
    if a.dev and M.in_folder(a.out or a.dir, G.DIR):
        C.fail(f"a development summary may not write to the study folder {G.DIR} or inside it. Nothing written.")
    RUN.precheck()
    if not a.dev:
        RUN.check_committed()                    # the code that gives the verdict is HEAD's
    m, X = load(a.dir, not a.dev)
    seeds = sorted({k[1] for k in X if k[0] == "syn"})
    Y = measures(X)
    V = readings(Y)
    dev, same = M.dev_note(m, seeds), saved_text(X)
    M.write(Path(a.out or a.dir), tables(Y, V, dev, m, same),
            dict(version=VERSION, development=dev or None, manifest=m["key"], commit=m["commit"], seeds=seeds, runs=len(X), limits=LIMITS, tol=M.TOL,
                 lam_cut=S8.LAM_CUT, taus={x: list(t) for x, t in P.ARMS.items()}, saved=same, readings=V, measures=Y))
    return 0


if __name__ == "__main__":
    sys.exit(main())
