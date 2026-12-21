"""Summary of v5.4, a frozen emulator intercept (PlantSim; specification docs/notes/v54_spec.md, binding).  Run from the
repository root:

    python -m calib.recall.summarize_v54 [--dir figs/recall/s04/v5.4] [--base figs/recall/s03/v5.3] [--out FOLDER, default --dir]

Input: the 150 JSONs of figs/recall/logs/s04_v54_run.sh (arms A3-A7 of v5.3 with --emu_intercept, <arm>_s<seed>_k<K>.json) and
their 150 pairs of the same names in the v5.3 set.  Stops if a run of either set is missing, is not the run of its name with the
settings of v5.3 (summarize_v53.check), lacks a query, a law or a value of its stream's design or holds an impossible value
(summarize_v53.contents), or repeats another run of its arm and set; if a v5.4 run lacks its intercept or holds another value than
dim_real.emu_intercept gives for its response and split (to TOL), or a v5.3 run holds one; or if a pair differs where the intercept
cannot act (stream number, label, real_info apart from the intercept, the queries with their retrieval, the true-curve distances) or
is the same run (flat's errors equal: no intercept applied).  Prints and writes <out>/tables.md; <out>/summary.json has every
number, also per seed.

Definitions (early = n <= 3; queries with history, as v5.3; minutes; scopes: "all" and the levels 5, 10, 25 min):
  MAE          early MAE of a rule over all visits of one run (revisits and first visits pooled); rev, first: of the revisits, of
               the first visits.  "all" = every level.
  gain         flat - rule of the early revisit MAE of one run (-D of v5.3; |D| < 1e-9 counts as 0).
  first ratio  early first-visit MAE(rule) / MAE(flat), both averaged over the splits and the seeds first (v5.3).
  calibration  coverage of the 95 % interval, mean PIT, bias (law mean - theta*) and sd of the posteriors after batch t (all n <= 6,
               both visits; rules of dim_borrow.CALIB_RULES) and of the entrance laws.  "all" = theta* < 30 (v5.3 amendment 1).
  v5.3, v5.4   the value of a set: per run, mean over a seed's splits, then mean over the 3 seeds.
  Delta        v5.4 - v5.3 of the same arm, rule and run (split; |Delta| < 1e-9 counts as 0), seed means, then over the seeds: mean,
               95 % t interval, sign-flip p (at least 0.25).  The ratio's Delta is the difference of the two ratios.
  projection bias  per level, b = g'r / g'g in minutes: g = d y_sim / d theta (per minute) at theta* (central difference, STEP =
               0.01 min), r = y_s - y_sim(x, theta*) over the level's 200 rows of mode 1; with c: r - c.  Real responses (c of the
               real arms), synthetic ones (the mean over the 30 split ids, each with its own responses and c).
Readings K1-K6 (docs/notes/v54_spec.md; primary rule wflat:0.25; every limit with the tolerance TOL = 1e-9 of summarize_v53: ">="
is >= x - TOL, "<=" is <= x + TOL; nan fails): the function kread, the conditions with the numbers they use.  Keep the intercept if
all six hold, else drop it.  original, flat, wflat:0.1 and sgate:8 are given beside, without a role.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from .summarize_v52 import EARLY, agg, f2, f4, table, untie

VERSION = "v5.4 summary"
DIR, BASE = "figs/recall/s04/v5.4", Z.DIR
ARMS = ("A3", "A4", "A5", "A6", "A7")                   # those of summarize_v53.ARMS, run again with the intercept
PRIMARY = "wflat:0.25"
BESIDE = ("original", "flat", "wflat:0.1", "sgate:8")   # reported beside, without a role
SCOPES = ("all", 5, 10, 25)
ERRS = ("mae", "rev", "first")
CAL = ("cov", "pit", "bias", "sd")
STEP = 0.01                                             # minutes: the central difference of g
LIMITS = dict(K1=0.90, K2=0.5, K3=0.10, K4_cov=0.93, K4_mae=0.02, K5_A5=0.078, K5_A3=0.0, K6=0.02)
NAN = float("nan")


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v54: {msg}")


# ------------------------------------------------------------------------------------------------------------ loading
def runs() -> Dict[tuple, str]:
    """{(arm, seed, K): file name without .json} of the specification's runs (both sets)."""
    return {k: n for k, n in Z.runs().items() if k[0] in ARMS}


_C: Dict[tuple, float] = {}


def expected_c(arm: str, K: int) -> float:
    """The intercept a run of the arm and split K must hold (dim_real.emu_intercept of its response)."""
    key = (Z.ARMS[arm][3], int(K))
    if key not in _C:
        _C[key] = R.emu_intercept(*key)[0]
    return _C[key]


def intercept(rec: dict, arm: str, K: int, want: bool) -> list:
    """What is wrong with a record's intercept: want (v5.4) = present, from the 24 rows, equal to expected_c to TOL; else absent."""
    ei = rec.get("real_info", {}).get("emu_intercept")
    if not want:
        return [] if ei is None else ["an emulator intercept (the v5.3 runs have none)"]
    c = ei.get("c") if isinstance(ei, dict) else None
    if not isinstance(c, (int, float)) or isinstance(c, bool) or not math.isfinite(c):
        return ["no emulator intercept"]
    e = expected_c(arm, K)
    return ([] if abs(c - e) <= Z.TOL and ei.get("rows") == 24 and ei.get("response") == Z.ARMS[arm][3]
            else [f"emulator intercept c {c} from {ei.get('rows')} rows, {ei.get('response')} (expected {e} from 24, "
                  f"{Z.ARMS[arm][3]})"])


def pair(new: dict, old: dict) -> list:
    """How a v5.4 record and its v5.3 pair differ where the intercept cannot act, or are the same run."""
    bad = [w for w, x, y in (
        ("stream number", new.get("sid"), old.get("sid")),
        ("real_info apart from the intercept", {k: v for k, v in new["real_info"].items() if k != "emu_intercept"},
         old["real_info"]),
        ("queries (retrieval)", new["queries"], old["queries"]),
        ("true-curve distances", new["borrow"].get("truth"), old["borrow"].get("truth"))) if x != y]
    f = [r["borrow"]["res"][Z.V]["flat"]["mae"] for r in (new, old)]
    return bad + (["flat's errors those of v5.3 (no intercept applied)"] if f[0] == f[1] else [])


def read(rec: dict) -> SimpleNamespace:
    """summarize_v53.read, plus bias (law mean - theta*) and sd of the posteriors."""
    q = Z.read(rec)
    c = rec["borrow"]["calib"]
    th = np.array(c["theta"], float)
    for r, x in c["res"][Z.V].items():
        q.cal[r].update(bias=np.array(x["mean"], float) - th, sd=np.array(x["sd"], float))
    return q


def load(d: str, base: str) -> tuple:
    """({arm: {(seed, K): read(v5.4 record)}}, the same of the v5.3 pairs), all checked (module text)."""
    want = runs()
    for f, tag in ((d, "v5.4"), (base, "v5.3")):
        miss = [n for n in want.values() if not (Path(f) / f"{n}.json").is_file()]
        if miss:
            _fail(f"{tag}: {len(miss)} of {len(want)} runs missing in {f}: {' '.join(miss[:12])}" + " ..." * (len(miss) > 12))
    X, Y, seen = {a: {} for a in ARMS}, {a: {} for a in ARMS}, {}
    for (a, s, k), n in want.items():
        new, old = (json.loads((Path(f) / f"{n}.json").read_text(encoding="utf-8")) for f in (d, base))
        for rec, tag in ((new, "v5.4"), (old, "v5.3")):
            bad = Z.check(rec, a, s, k) or Z.contents(rec, a, s) or intercept(rec, a, k, tag == "v5.4")
            if bad:
                _fail(f"{tag} {n}.json is not that run: " + "; ".join(bad))
        bad = pair(new, old)
        if bad:
            _fail(f"{n}.json, v5.4 and v5.3: " + "; ".join(bad))
        X[a][s, k], Y[a][s, k] = read(new), read(old)
        for tag, q in (("v5.4", X[a][s, k]), ("v5.3", Y[a][s, k])):
            o = seen.setdefault((tag, a, q.err["flat"].tobytes()), n)
            if o != n:
                _fail(f"{tag}: {o} and {n} are the same stream")
    return X, Y


# ------------------------------------------------------------------------------------------------------------ measures
def sel(q: SimpleNamespace, scope, kind: str) -> np.ndarray:
    """Mask of one run.  kind err: the early queries of the scope ("all": every level); post: every query of the scope (all n,
    both visits; "all": theta* < 30); ent: the entrance laws likewise."""
    lev = q.ent["lev"] if kind == "ent" else q.lev
    m = (lev == scope) if scope != "all" else (lev > 0) if kind == "err" else (lev != Z.EDGE)
    return m & (q.n <= EARLY) if kind == "err" else m


def value(q: SimpleNamespace, rule: str, scope, what: str) -> float:
    """The value of one run (split): a mean of the error measures or of the calibration numbers (module text); rule
    "entrance": the entrance laws; nan without such a query."""
    if what in ERRS:
        s = sel(q, scope, "err")
        s = s if what == "mae" else s & (q.rev if what == "rev" else ~q.rev)
        return Z._mean(q.err[rule][s])
    if what == "gain":
        return 0.0 - float(untie(value(q, rule, scope, "rev") - value(q, "flat", scope, "rev")))
    if rule == "entrance":
        return Z._mean(q.ent[what][sel(q, scope, "ent")])
    return Z._mean(q.cal[rule][what][sel(q, scope, "post")])


def cell(X: Dict[tuple, SimpleNamespace], Y: Dict[tuple, SimpleNamespace], f) -> dict:
    """f(run) -> value: v54, v53 = mean over the seeds of the seed means; d = the paired v5.4 - v5.3 per run over the seeds (agg);
    n = runs with both values."""
    a = {k: f(q) for k, q in X.items()}
    b = {k: f(Y[k]) for k in X}
    d = {k: float(untie(a[k] - b[k])) for k in X}
    return dict(v54=Z._mean(list(Z.per_seed(a).values())), v53=Z._mean(list(Z.per_seed(b).values())), d=agg(Z.per_seed(d)),
                n=int(sum(math.isfinite(v) for v in d.values())))


def ratio(X: Dict[tuple, SimpleNamespace], rule: str, scope) -> tuple:
    """(first ratio, per seed) of a set (summarize_v53.measure's)."""
    a, b = (Z.per_seed({k: Z.split_mae(q, r, scope, False) for k, q in X.items()}) for r in (rule, "flat"))
    return Z._mean(list(a.values())) / Z._mean(list(b.values())), {s: a[s] / b[s] for s in a}


def measures(X: dict, Y: dict) -> dict:
    """P[arm][rule or "entrance"][scope][measure] (module text); scopes as strings."""
    P = {}
    for a in ARMS:
        P[a] = {}
        for r in Z.RULES:
            P[a][r] = {}
            for s in SCOPES:
                e = {m: cell(X[a], Y[a], lambda q, m=m: value(q, r, s, m)) for m in ERRS}
                if r != "flat":
                    e["gain"] = cell(X[a], Y[a], lambda q: value(q, r, s, "gain"))
                    (r4, s4), (r3, s3) = ratio(X[a], r, s), ratio(Y[a], r, s)
                    e["ratio"] = dict(v54=r4, v53=r3, d=r4 - r3, seeds54=s4, seeds53=s3)
                if r in B.CALIB_RULES:
                    e.update({m: cell(X[a], Y[a], lambda q, m=m: value(q, r, s, m)) for m in CAL})
                P[a][r][str(s)] = e
        P[a]["entrance"] = {str(s): {m: cell(X[a], Y[a], lambda q, m=m, s=s: value(q, "entrance", s, m)) for m in CAL}
                            for s in SCOPES}
    return P


# ------------------------------------------------------------------------------------------------------------ projection bias
def row_sim(emu, x: np.ndarray, th: np.ndarray) -> np.ndarray:
    """y_sim of every row at its own theta (standardised)."""
    u, i = np.unique(th, return_inverse=True)
    return emu.y_sim(x, u)[i.reshape(-1), np.arange(len(x))]


def proj_bias(K=None, c: float = 0.0) -> dict:
    """{level: b, b_c (minutes), mean residual, rms of g (per minute)} over the level's 200 rows of mode 1 (module text);
    K None: the real responses, else the synthetic responses of split K (dim_real.emu_response, those of the runs)."""
    emu, d = R.emulator(), R.plant_frame(1)
    X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
    th = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
    y = emu.y_s(d["NetRevenue"].to_numpy(float)) if K is None else R.emu_response(K, X, th)
    h = STEP / emu.theta_sd
    g = (row_sim(emu, X, th + h) - row_sim(emu, X, th - h)) / (2.0 * STEP)
    r = y - row_sim(emu, X, th)
    out = {}
    for i, l0 in enumerate(range(0, len(d), 200)):
        s = slice(l0, l0 + 200)
        gg = float(g[s] @ g[s])
        out[str(Z.LEVELS[i])] = dict(b=float(g[s] @ r[s]) / gg, b_c=float(g[s] @ (r[s] - c)) / gg, r_mean=float(r[s].mean()),
                                     g_rms=math.sqrt(gg / 200.0))
    return out


def projection() -> dict:
    """The intercepts of the runs and the projection bias per level: real (with the real arms' c), synthetic (mean over the
    30 split ids of the study, each with its own c)."""
    ks = range(len(Z.SEEDS) * Z.SPLITS)
    cr, ce = expected_c("A3", 0), np.array([expected_c("A4", k) for k in ks])
    syn = [proj_bias(k, ce[k]) for k in ks]
    return dict(c=dict(real=cr, emu=dict(mean=float(ce.mean()), sd=float(ce.std(ddof=1)), min=float(ce.min()),
                                         max=float(ce.max()), n=int(len(ce)), splits=ce.tolist())),
                real=proj_bias(None, cr),
                emu={lv: {k: float(np.mean([x[lv][k] for x in syn])) for k in syn[0][lv]} for lv in syn[0]})


# ------------------------------------------------------------------------------------------------------------ readings
def cond(name: str, value: float, op: str, limit: float, **used) -> dict:
    """One condition of a reading: value op limit with the tolerance (summarize_v53.ge / le), and the numbers used."""
    return dict(name=name, value=value, op=op, limit=limit, met=(Z.ge if op == ">=" else Z.le)(value, limit), used=used)


def kread(P: dict, rule: str = PRIMARY) -> dict:
    """K1-K6 of a rule over all levels (theta* < 30 for the calibration): per reading its conditions (cond) and met = all of
    them (module text).  flat has no gain and no ratio: K5 and K6 empty, not met."""
    p = lambda a, m: P[a][rule]["all"][m]
    L = LIMITS
    cov, pit, mae = p("A3", "cov"), p("A3", "pit"), p("A3", "mae")
    x, y = abs(pit["v54"] - 0.5), abs(pit["v53"] - 0.5)
    K = dict(K1=[cond("A3 coverage, v5.4", cov["v54"], ">=", L["K1"], v53=cov["v53"])],
             K2=[cond("A3 abs(mean PIT - 0.5), v5.4 (limit: half of v5.3's)", x, "<=", L["K2"] * y, pit54=pit["v54"],
                      pit53=pit["v53"])],
             K3=[cond("A3 early MAE reduction, 1 - v5.4 / v5.3", 1.0 - mae["v54"] / mae["v53"], ">=", L["K3"], v54=mae["v54"],
                      v53=mae["v53"])],
             K4=[], K5=[], K6=[])
    for a in ("A4", "A6"):
        c, m = p(a, "cov"), p(a, "mae")
        K["K4"] += [cond(f"{a} coverage, v5.4", c["v54"], ">=", L["K4_cov"], v53=c["v53"]),
                    cond(f"{a} early MAE, v5.4 - v5.3", m["v54"] - m["v53"], "<=", L["K4_mae"], v54=m["v54"], v53=m["v53"])]
    if rule != "flat":
        for a, lim in (("A5", L["K5_A5"]), ("A3", L["K5_A3"])):
            g = p(a, "gain")
            K["K5"].append(cond(f"{a} revisit gain flat - rule, v5.4", g["v54"], ">=", lim, v53=g["v53"]))
        for a in ("A3", "A5", "A7"):
            r = p(a, "ratio")
            K["K6"].append(cond(f"{a} first ratio, v5.4 - v5.3", r["d"], "<=", L["K6"], v54=r["v54"], v53=r["v53"]))
    return {k: dict(conditions=v, met=bool(v) and all(c["met"] for c in v)) for k, v in K.items()}


def readings(P: dict) -> dict:
    """The verdict from K1-K6 of the primary rule; the same numbers of the rules beside (no role)."""
    k = kread(P, PRIMARY)
    return dict(rule=PRIMARY, K=k, verdict="keep the intercept" if all(x["met"] for x in k.values()) else "drop the intercept",
                beside={r: kread(P, r) for r in BESIDE})


# ------------------------------------------------------------------------------------------------------------ output
def dl(d: dict) -> str:
    """A paired Delta: mean [95% t interval] p."""
    return "-" if not d["n"] else f"{Z.sg(d['mean'])} [{Z.sg(d['lo'])}, {Z.sg(d['hi'])}] p={f2(d['p'])}"


def tables(P: dict, RD: dict, J: dict) -> str:
    yn = {True: "yes", False: "no"}
    md = ["# v5.4: a frozen emulator intercept (PlantSim)", "",
          f"{len(runs())} runs: arms {', '.join(ARMS)} of v5.3 with --emu_intercept, stream seeds {', '.join(map(str, Z.SEEDS))}, "
          f"{Z.SPLITS} splits each, paired with the {len(runs())} v5.3 runs of the same names (same rows, splits and random "
          "numbers). Specification docs/notes/v54_spec.md; definitions calib/recall/summarize_v54.py. Screening evidence: "
          "overlapping redraws of one physical data set, 3 seeds (smallest sign-flip p 0.25).", "",
          f"## Readings (primary rule {PRIMARY}; every limit with tolerance {Z.TOL:.0e})".replace("e-0", "e-"), "",
          f"- **{RD['verdict']}**: " + ", ".join(f"{k} {yn[x['met']]}" for k, x in RD["K"].items()) + "."]
    for k, x in RD["K"].items():
        md.append(f"- {k}: " + "; ".join(
            f"{c['name']} {f4(c['value'])} {c['op']} {f4(c['limit'])} ({', '.join(f'{u} {f4(v)}' for u, v in c['used'].items())}): "
            f"{yn[c['met']]}" for c in x["conditions"]) + ".")
    rows = []
    for k, x in RD["K"].items():
        for i, c in enumerate(x["conditions"]):
            rows.append([k, c["name"], f"{c['op']} {f4(c['limit'])}", f"{f4(c['value'])} {yn[c['met']]}"]
                        + [f4(RD["beside"][r][k]["conditions"][i]["value"]) if i < len(RD["beside"][r][k]["conditions"]) else "-"
                           for r in BESIDE])
    md += table(["K", "condition", "limit", PRIMARY] + [f"{r} (no role)" for r in BESIDE], rows)
    c = J["c"]
    md += ["## The intercept c", "",
           f"- Real responses (A3, A5, A7): c = {c['real']:+.6f}, the mean of y_s - y_sim(x, theta) over the 24 npz test rows inside "
           "the physical x box.",
           f"- Synthetic responses (A4, A6 [SYNTHETIC RESPONSE]): c of the {c['emu']['n']} split ids, synthetic calibration errors of "
           f"the same rows: mean {Z.sg(c['emu']['mean'])}, sd {f4(c['emu']['sd'])}, min {Z.sg(c['emu']['min'])}, max "
           f"{Z.sg(c['emu']['max'])}.", "",
           "## Local projection bias of the residual per level (minutes)", "",
           f"b = g'r / g'g, g = d y_sim / d theta at theta* (central difference {STEP} min), r = y_s - y_sim(x, theta*) over the "
           "level's 200 rows; with c: r - c. Synthetic: mean over the split ids, each with its own c."]
    md += table(["level", "real: b", "real: b with c", "real: mean residual", "synthetic: b", "synthetic: b with c",
                 "rms of g (per min)"],
                [[f"{lv} min", Z.sg(x["b"]), Z.sg(x["b_c"]), Z.sg(x["r_mean"]), Z.sg(J["emu"][lv]["b"]), Z.sg(J["emu"][lv]["b_c"]),
                  f4(x["g_rms"])] for lv, x in J["real"].items()])
    md += ["## Errors (early, n <= 3): v5.3 / v5.4 and Delta = v5.4 - v5.3", "",
           "Delta: mean over the seeds [95% t interval] sign-flip p of the seed means of the paired differences. gain = flat - rule "
           "at revisits; first ratio = MAE(rule) / MAE(flat) at first visits."]
    head = ["scope", "rule", "MAE v5.3", "MAE v5.4", "Delta MAE", "gain v5.3", "gain v5.4", "Delta gain", "first ratio v5.3 / v5.4"]
    for a in ARMS:
        rows = []
        for s in map(str, SCOPES):
            for r in Z.RULES:
                e = P[a][r][s]
                g, q = e.get("gain"), e.get("ratio")
                rows.append([s if s == "all" else f"{s} min", r + "*" * (r == "oracle-switch"), f4(e["mae"]["v53"]),
                             f4(e["mae"]["v54"]), dl(e["mae"]["d"])]
                            + ([Z.sg(g["v53"]), Z.sg(g["v54"]), dl(g["d"]), f"{f4(q['v53'])} / {f4(q['v54'])}"] if g else ["-"] * 4))
        md += ["", f"### {Z.title(a)} ({len(Z.SEEDS) * Z.SPLITS} runs; * ORACLE)"] + table(head, rows)
    md += ["## Calibration: posteriors after batch t (all n, both visits) and entrance laws", "",
           "scope all = theta* < 30 min. bias = law mean - theta* (minutes)."]
    head = ["scope", "law", "coverage v5.3", "coverage v5.4", "Delta coverage", "PIT v5.3", "PIT v5.4", "bias v5.3", "bias v5.4",
            "Delta bias", "sd v5.3 / v5.4"]
    for a in ARMS:
        rows = []
        for s in map(str, SCOPES):
            for r in [r for r in Z.RULES if r in B.CALIB_RULES] + ["entrance"]:
                e = P[a][r][s]
                rows.append([s if s == "all" else f"{s} min", r + " laws" * (r == "entrance"), f4(e["cov"]["v53"]),
                             f4(e["cov"]["v54"]), dl(e["cov"]["d"]), f4(e["pit"]["v53"]), f4(e["pit"]["v54"]),
                             Z.sg(e["bias"]["v53"]), Z.sg(e["bias"]["v54"]), dl(e["bias"]["d"]),
                             f"{f4(e['sd']['v53'])} / {f4(e['sd']['v54'])}"])
        md += ["", f"### {Z.title(a)}"] + table(head, rows)
    return "\n".join(md).rstrip() + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=DIR, help="folder of the 150 v5.4 JSONs")
    ap.add_argument("--base", default=BASE, help="folder of the v5.3 JSONs (their 150 pairs)")
    ap.add_argument("--out", default=None, help="output folder (default --dir)")
    a = ap.parse_args(argv)
    X, Y = load(a.dir, a.base)
    P = measures(X, Y)
    RD, J = readings(P), projection()
    md, out = tables(P, RD, J), Path(a.out or a.dir)
    D.write_json_atomic(str(out / "summary.json"), dict(version=VERSION, arms={k: Z.title(k) for k in ARMS}, seeds=Z.SEEDS,
                                                        limits=LIMITS, tol=Z.TOL, readings=RD, measures=P, projection=J))
    tmp = out / f"tables.md.tmp{os.getpid()}"
    tmp.write_text(md, encoding="utf-8")
    os.replace(tmp, out / "tables.md")
    print(md + f"\nwrote {out / 'tables.md'}, {out / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
