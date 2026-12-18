"""Summary of v4.4 dim screen runs (calib/recall/dim_screen.py; docs fragment "v4.4 dim screen").  Run from the
repository root:

    python -m calib.recall.dim_summarize --dir figs/recall/s02/v4.4dim --out figs/recall/s02/v4.4dim/summary.md
    python -m calib.recall.dim_summarize --dir <folder> --seeds 1020 1021 1022 --phase reset

Reads every *.json record of the folder (one stream each).  Checks first:
  * completeness against the launcher's job list (<folder>/jobs.txt, lines "name|arguments"): every job's JSON exists
    and EVERY record in it matches the job: version, (seed, phase), problem (dx, dtheta, batch rule, batch size and
    segments; or the real stream's name and rows per batch), label, M, M_query, response scale and variants; records
    that load() discards (other version, unreadable file) are listed;
  * expected (seed, phase) of every case (the job list's, and the expected seeds x the case's phases), duplicates;
  * consistency of the settings inside every case (version, M, M_query, horizon, kappa, evaluation set, tuned
    settings, variants, sources, response scale, segments) and of the tuned settings over all cases.
A case that fails a check is INCOMPLETE: its means are shown, but no interval, no p value and no Holm entry (the Holm
family is then the complete cases only, and says so).
Variants that are aliases of one another in EVERY record of a case (identical likelihoods: alias_of) are one row.
Retrieval-only records (no variants) give the retrieval table only.
Per seed first: the queries of the seed's streams (both phase modes unless --phase) are pooled; a source that does not
fire counts with the flat (local) estimate.

Analysis fixed before the runs (synthetic family):
  primary    revisit queries (all n), variant floor | mean, MAE difference distance - flat: mean over seeds, paired
             95% t interval and paired t test over seeds (seeds - 1 degrees of freedom), Holm across the cases;
  secondary  the same for distance - all (Holm across the cases).
Everything else is DESCRIPTIVE (labelled so): other variants, first visits, n splits, RMSE, all-always, retrieval,
ESS, the real streams.  Real streams: plant0 (drift example, not a recall test) and plant1 (non-recurring control) are
fixed data, the seeds change only the particle noise: means over seeds, no interval and no p value, and the
per-segment differences; plant1-replay (recurrence test, SEMI-SYNTHETIC): intervals over replay orders of the same rows
(the seeds).  Negative differences = distance has the smaller error.  All numbers with 4 decimals.
"""
from __future__ import annotations

import argparse
import json
import math
import shlex
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SOURCES = ("distance", "all", "all-always", "flat", "carry")
DIFFS = (("distance", "flat"), ("distance", "all"), ("distance", "all-always"), ("distance", "carry"),
         ("carry", "flat"))
VISITS = ("all", "first", "rev")
NS = ("all", 1, 2, 3)
PRIMARY_VARIANT = "floor|mean"
TESTS = (("primary", ("distance", "flat")), ("secondary", ("distance", "all")))
FIXED_REAL = ("plant0", "plant1")          # fixed data: no intervals
REPLAY = "plant1-replay"
ROLE = {"plant0": "drift example (not a recall test)", "plant1": "non-recurring control",
        "plant1-replay": "recurrence test [SEMI-SYNTHETIC]"}
VERSION = "v4.4 dim screen"


def _num(v):
    if v is None:
        return float("nan")
    return float(v)


def load(dirs, phase=None, discarded=None):
    """Records of the folders.  discarded (a list): gets (file, reason) for every unreadable file and every record of
    another version (records outside --phase are not listed: that is a selection)."""
    recs = []
    for d in dirs:
        for p in sorted(Path(d).glob("*.json")):
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                print(f"skip {p}: {e}", file=sys.stderr)
                if discarded is not None:
                    discarded.append((str(p), f"unreadable: {e}"))
                continue
            for r in obj.get("records", [obj]):
                if not isinstance(r, dict) or r.get("version") != VERSION:
                    if discarded is not None:
                        discarded.append((str(p), f"version {r.get('version') if isinstance(r, dict) else None!r}"))
                    continue
                if phase and r.get("phase") not in (phase, "real"):
                    continue
                r["_file"] = str(p)
                recs.append(r)
    return recs


def md(x) -> str:
    """A Markdown table cell: '|' escaped (variant names such as floor|mean)."""
    return str(x).replace("|", "\\|")


def arr(x):
    return np.array([_num(v) for v in x], float)


def base_name(label: str) -> str:
    """Real stream name of a label (plant1-replay[SEMI-SYNTHETIC][unscaled] -> plant1-replay); else the label."""
    return label.split("[")[0]


def is_real(label: str) -> bool:
    return base_name(label) in ROLE


# ---------------------------------------------------------------------------------------------------- checks
def _job_args(line: str):
    name, _, args = line.partition("|")
    toks = shlex.split(args)
    opt = {}
    i = 0
    while i < len(toks):
        if toks[i].startswith("--"):
            vals = []
            j = i + 1
            while j < len(toks) and not toks[j].startswith("--"):
                vals.append(toks[j]); j += 1
            opt[toks[i][2:]] = vals
            i = j
        else:
            i += 1
    return name.strip(), opt


M_QUERY_HD = 65536          # dim_screen's --M_query auto for dtheta >= 2 (M for dtheta = 1)


def _o(opt, key, default):
    v = opt.get(key)
    return v[0] if v else default


def job_label(opt) -> str:
    """The record label dim_screen.main writes for a job's arguments."""
    if "real" in opt:
        name = _o(opt, "real", "")
        lab = name + ("[SEMI-SYNTHETIC]" if name == REPLAY else "")
        rb = int(_o(opt, "real_batch", 4))
        if rb != 4:                               # dim_real labels other batch sizes [B<rows>] (v4.5)
            lab += f"[B{rb}]"
        sc = _o(opt, "mc_scale", "auto")
        if sc != "auto" and float(sc) == 1.0:
            lab += "[unscaled]"
        return lab
    dx, dt = int(_o(opt, "dx", 1)), int(_o(opt, "dtheta", 1))
    b = _o(opt, "batch", "fixed")
    N = int(_o(opt, "batch_size", 20)) * (dx if b == "grow" else 1)
    return f"addsin{dx}x{dt}_{b}{N}"


def job_mismatch(r, opt) -> list:
    """Differences between one record and its job (empty = the record is the job's)."""
    msg = []
    if r.get("version") != VERSION:
        msg.append(f"version {r.get('version')!r} (load() discards it)")
    case = r.get("case")
    if not isinstance(case, dict):
        return msg + ["no case information"]
    want = job_label(opt)
    if r.get("label") != want:
        msg.append(f"label {r.get('label')!r} vs job {want!r}")
    if "real" in opt:
        name = _o(opt, "real", "")
        if case.get("problem") != name or base_name(str(r.get("label", ""))) != name:
            msg.append(f"real stream {case.get('problem')!r} vs job {name!r}")
        if int(case.get("batch", -1)) != int(_o(opt, "real_batch", 4)):
            msg.append(f"rows per batch {case.get('batch')} vs job {_o(opt, 'real_batch', 4)}")
    else:
        dx, dt = int(_o(opt, "dx", 1)), int(_o(opt, "dtheta", 1))
        b = _o(opt, "batch", "fixed")
        N = int(_o(opt, "batch_size", 20)) * (dx if b == "grow" else 1)
        got = (case.get("problem"), r.get("dx"), r.get("dth"), case.get("batch"), case.get("N"), case.get("n_segments"))
        exp = ("addsin", dx, dt, b, N, int(_o(opt, "n_segments", 80)))
        if tuple(got) != exp:
            msg.append(f"problem (family, dx, dtheta, batch rule, N, segments) {got} vs job {exp}")
    M = int(_o(opt, "particles", 1024))
    if int(r.get("M", -1)) != M:
        msg.append(f"M {r.get('M')} vs job {M}")
    mq = _o(opt, "M_query", "auto")
    dth = int(r.get("dth", 1))
    mq = (M_QUERY_HD if dth >= 2 else M) if mq == "auto" else int(mq)
    if int(r.get("M_query", r.get("M", -1))) != mq:
        msg.append(f"M_query {r.get('M_query')} vs job {mq}")
    sc = _o(opt, "mc_scale", "auto")
    ms = r.get("mc_scale", {}) or {}
    c = float(ms.get("c", float("nan")))
    if sc == "auto":
        ref = (float(ms.get("S_1D", float("nan"))) / float(ms.get("S_problem", float("nan")))) if "real" in opt else 1.0
    else:
        ref = float(sc)
    if not (abs(c - ref) <= 1e-9 * max(1.0, abs(ref))):
        msg.append(f"scale c {c} vs job {sc} ({ref})")
    if "s2" in opt or "cov" in opt:
        s2 = opt.get("s2") or ["floor", "nofloor", "nofloor-df"]
        cov = opt.get("cov") or (["none"] if "real" in opt else ["vol", "mean"])
        want_v = [f"{a}|{b}" for a in s2 for b in cov]
        got_v = [v.get("name") for v in r.get("variants", [])]
        if got_v != want_v:
            msg.append(f"variants {got_v} vs job {want_v}")
    return msg


def check_jobs(dirs, seeds=None, phase=None):
    """Completeness check against <dir>/jobs.txt: (lines or None without a job list, expected (seed, phase) per label,
    failures per label)."""
    out, found = [], False
    expected, bad_by_label = defaultdict(set), defaultdict(list)
    for d in dirs:
        jf = Path(d) / "jobs.txt"
        if not jf.exists():
            continue
        found = True
        n_ok, bad = 0, []
        for line in jf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            name, opt = _job_args(line)
            js = [int(v) for v in opt.get("seeds", [])]
            jp = opt.get("phase", ["real"] if "real" in opt else ["reset"])
            if seeds and not set(js) & set(seeds):
                continue
            if phase and "real" not in opt and phase not in jp:
                continue
            lab = job_label(opt)
            want = {(s, "real" if "real" in opt else p) for s in js for p in jp
                    if (not seeds or s in seeds) and (not phase or "real" in opt or p == phase)}
            expected[lab] |= want
            f = Path(d) / f"{name}.json"
            problem = None
            if not f.exists() or f.stat().st_size == 0:
                problem = f"MISSING {name} (seeds {' '.join(map(str, js))}, phase {' '.join(jp)})"
            else:
                try:
                    obj = json.loads(f.read_text(encoding="utf-8"))
                except ValueError as e:
                    obj = None
                    problem = f"UNREADABLE {name}: {e}"
                if obj is not None:
                    recs = obj.get("records", [obj])
                    have = {(int(r.get("seed", -1)), r.get("phase")) for r in recs}
                    full = {(s, "real" if "real" in opt else p) for s in js for p in jp}
                    if have != full or len(recs) != len(full):
                        problem = f"WRONG (seed, phase) in {name}: {sorted(have)} vs job {sorted(full)}"
                    else:
                        msg = sorted({m for r in recs for m in job_mismatch(r, opt)})
                        if msg:
                            problem = f"NOT THE JOB'S RECORD {name}: " + "; ".join(msg)
            if problem:
                bad.append(problem)
                bad_by_label[lab].append(problem)
            else:
                n_ok += 1
        out.append(f"- {d}/jobs.txt: {n_ok} jobs complete" + (f", {len(bad)} NOT: " if bad else " (all)"))
        out += [f"  - {b}" for b in bad]
    return (out if found else None), expected, bad_by_label


SETTING_KEYS = ("version", "M", "M_query", "horizon", "kappa", "eval", "n_eval", "n_segments_cfg", "settings",
                "variants", "sources", "scale_c")


def _fingerprint(r):
    case = r.get("case", {})
    return dict(version=r.get("version"), M=r.get("M"), M_query=r.get("M_query", r.get("M")), horizon=r.get("horizon"),
                kappa=str(r.get("kappa")), eval=r.get("eval"), n_eval=r.get("n_eval"),
                n_segments_cfg=case.get("n_segments", r.get("n_segments") if is_real(r["label"]) else None),
                settings=json.dumps(r.get("settings"), sort_keys=True),
                variants=" ".join(v["name"] for v in r.get("variants", [])),
                sources=" ".join(r.get("sources", [])), scale_c=round(float(r.get("mc_scale", {}).get("c", 1.0)), 10))


def check_settings(groups):
    out = []
    tuned = set()
    for label in sorted(groups):
        fps = [(_fingerprint(r), r) for rs in groups[label].values() for r in rs]
        diff = []
        for k in SETTING_KEYS:
            vals = sorted({str(fp[k]) for fp, _ in fps})
            if len(vals) > 1:
                diff.append(f"{k}: {' / '.join(v[:60] for v in vals)}")
        tuned |= {fp["settings"] for fp, _ in fps}
        fp0 = fps[0][0]
        out.append(f"- {label}: {len(fps)} records, M {fp0['M']}, M_query {fp0['M_query']}, scale c {fp0['scale_c']:.4f}, "
                   f"sources {fp0['sources']}: " + ("consistent" if not diff else "INCONSISTENT " + "; ".join(diff)))
    out.append("- tuned settings over all cases: " + ("identical" if len(tuned) == 1 else f"DIFFER ({len(tuned)} versions)"))
    return out


def alias_groups(recs):
    """Merged variant rows of a case: [(name shown, representative variant)] -- merged only when aliased in every
    record."""
    common = set.intersection(*[{v["name"] for v in r.get("variants", [])} for r in recs]) if recs else set()
    names = [v["name"] for v in recs[0].get("variants", []) if v["name"] in common]
    target = {}
    for v in names:
        ts = {recs_i["res"][v].get("alias_of") or v for recs_i in recs}
        target[v] = ts.pop() if len(ts) == 1 else v
    rows, seen = [], set()
    for v in names:
        t = target[v]
        if t in seen:
            continue
        seen.add(t)
        members = [u for u in names if target[u] == t]
        rows.append((" = ".join([t] + [u for u in members if u != t]), t, members))
    return rows


# ---------------------------------------------------------------------------------------------------- metrics
def per_seed(recs, variant):
    """Pooled query arrays of a seed's records for one variant."""
    Q = defaultdict(list)
    E = {p: defaultdict(list) for p in SOURCES}
    for r in recs:
        q = r["queries"]
        for k, v in q.items():
            Q[k].extend(v)
        res = r["res"][variant]
        for p in SOURCES:
            if p not in res:
                continue
            for k in ("mae", "rmse", "ess0", "ess_end"):
                E[p][k].extend(res[p][k])
    Q = {k: (np.array(v) if k == "visit" else arr(v)) for k, v in Q.items()}
    out = {}
    flat = {k: arr(E["flat"][k]) for k in ("mae", "rmse")}
    for p in SOURCES:
        if not E[p]["mae"]:
            continue
        out[p] = {}
        for k in ("mae", "rmse"):
            e = arr(E[p][k])
            out[p][k] = np.where(np.isfinite(e), e, flat[k])
        out[p]["fired"] = np.isfinite(arr(E[p]["mae"]))
        out[p]["ess0"] = arr(E[p]["ess0"])
        out[p]["ess_end"] = arr(E[p]["ess_end"])
    return Q, out


def pooled_queries(recs):
    """Pooled query arrays of a seed's records (variant-free: retrieval)."""
    Q = defaultdict(list)
    for r in recs:
        for k, v in r["queries"].items():
            Q[k].extend(v)
    return {k: (np.array(v) if k == "visit" else arr(v)) for k, v in Q.items()}


def _m(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def select(Q, visit, n, seg=None):
    sel = np.ones(len(Q["n"]), bool)
    if visit != "all":
        sel &= Q["visit"] == visit
    if n != "all":
        sel &= Q["n"] == n
    if seg is not None:
        sel &= Q["seg"] == seg
    return sel


def metrics(Q, E, sel):
    out = dict(nq=int(sel.sum()))
    if not sel.any():
        return out
    for p in E:
        out[f"mae_{p}"] = _m(E[p]["mae"][sel])
        out[f"rmse_{p}"] = _m(E[p]["rmse"][sel])
        out[f"ess0_{p}"] = _m(E[p]["ess0"][sel])
        out[f"ess_end_{p}"] = _m(E[p]["ess_end"][sel])
    for a, b in DIFFS:
        if a in E and b in E:
            out[f"d_mae_{a}-{b}"] = _m(E[a]["mae"][sel] - E[b]["mae"][sel])
            out[f"d_rmse_{a}-{b}"] = _m(E[a]["rmse"][sel] - E[b]["rmse"][sel])
    k = Q["k"][sel]
    out["match"] = _m(k > 0)
    out["wtrue"] = _m(Q["wtrue"][sel][k > 0]) if (k > 0).any() else float("nan")
    ns, nsi = Q["n_same"][sel], Q["n_same_in"][sel]
    nd = Q["n_cand"][sel] - ns
    out["same_in_Q"] = float(nsi.sum() / ns.sum()) if ns.sum() > 0 else float("nan")
    out["diff_in_Q"] = float(Q["n_diff_in"][sel].sum() / nd.sum()) if nd.sum() > 0 else float("nan")
    return out


def tint(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return float("nan"), float("nan")
    from scipy.stats import t as tdist
    h = float(tdist.ppf(0.975, x.size - 1) * x.std(ddof=1) / math.sqrt(x.size))
    return float(x.mean() - h), float(x.mean() + h)


def tpval(x):
    """Two-sided paired t test of mean 0 over seeds."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return float("nan")
    sd = x.std(ddof=1)
    if sd == 0:
        return 0.0 if x.mean() != 0 else 1.0
    from scipy.stats import t as tdist
    tt = x.mean() / (sd / math.sqrt(x.size))
    return float(2 * tdist.sf(abs(tt), x.size - 1))


def holm(p):
    p = np.asarray(p, float)
    out = np.full(p.shape, np.nan)
    ok = np.isfinite(p)
    idx = np.flatnonzero(ok)
    if not idx.size:
        return out
    order = idx[np.argsort(p[idx], kind="stable")]
    m = len(order)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (m - i) * p[j]))
        out[j] = run
    return out


def f4(v):
    return f"{v:.4f}" if isinstance(v, (int, float)) and math.isfinite(v) else "-"


def fci(vals, interval=True):
    m = _m(vals)
    if not interval:
        return f4(m)
    lo, hi = tint(vals)
    return f4(m) + (f" [{lo:+.4f}, {hi:+.4f}]" if math.isfinite(lo) else "")


# ---------------------------------------------------------------------------------------------------- summary
def summarize(recs, seeds_expected=None, dirs=None, phase=None):
    groups = defaultdict(lambda: defaultdict(list))        # label -> seed -> records
    for r in recs:
        groups[r["label"]][int(r["seed"])].append(r)
    head = ["# v4.4 dim screen summary", "",
            "Negative differences = distance has the smaller error.  MAE over coordinates per query, mean over the "
            "queries of a seed (both phase modes pooled), then over seeds; [lo, hi] = paired 95% t interval over seeds.",
            "Primary and secondary comparisons were fixed before the runs; every other table is DESCRIPTIVE.  An "
            "INCOMPLETE case gets means only: no interval, no p value, no Holm entry.", "",
            "## checks", ""]
    jl, expected, bad = check_jobs(dirs or [], seeds_expected, phase)
    head += jl if jl is not None else ["- no jobs.txt in the folder(s): completeness against a job list not checked"]
    discarded = []
    if dirs:
        load(dirs, phase, discarded)
    if discarded:
        head.append(f"- load() DISCARDS {len(discarded)} record(s): "
                    + "; ".join(f"{Path(f).name} ({why})" for f, why in discarded))
    incomplete = defaultdict(list)
    for lab, probs in bad.items():
        incomplete[lab].append(f"{len(probs)} job(s) not complete")
    for lab in sorted(set(expected) - set(groups)):
        incomplete[lab].append("no record")
        head.append(f"- {lab}: NO RECORD (expected (seed, phase) {' '.join(f'{s}/{p}' for s, p in sorted(expected[lab]))})")
    for label in sorted(groups):
        by_seed = groups[label]
        grid = sorted({(s, r["phase"]) for s, rs in by_seed.items() for r in rs})
        phases_c = sorted({p for _, p in grid})
        want = set(expected.get(label, set())) | {(s, p) for s in (seeds_expected or []) for p in phases_c}
        miss_sp = sorted(want - set(grid))
        miss = [s for s in (seeds_expected or []) if s not in by_seed]
        dup = [k for k in grid if sum(1 for rs in by_seed.values() for r in rs if (int(r["seed"]), r["phase"]) == k) > 1]
        if miss_sp:
            incomplete[label].append("missing (seed, phase) " + " ".join(f"{s}/{p}" for s, p in miss_sp))
        if dup:
            incomplete[label].append(f"duplicate (seed, phase) {dup}")
        head.append(f"- {label}: (seed, phase) {' '.join(f'{s}/{p}' for s, p in grid)}"
                    + (f"; MISSING seeds {' '.join(map(str, miss))}" if miss else "")
                    + (f"; MISSING (seed, phase) {' '.join(f'{s}/{p}' for s, p in miss_sp)}" if miss_sp else "")
                    + (f"; DUPLICATE {dup}" if dup else ""))
    head += check_settings(groups)
    for lab in sorted(incomplete):
        head.append(f"- INCOMPLETE {lab}: {'; '.join(incomplete[lab])} -> means only, no interval, p value or Holm entry")

    data, lines, retr, essrows, timing = {}, [], [], [], []
    for label in sorted(groups):
        by_seed = groups[label]
        seeds = sorted(by_seed)
        allrecs = [r for rs in by_seed.values() for r in rs]
        rows = alias_groups(allrecs)
        real = is_real(label)
        fixed = real and base_name(label) in FIXED_REAL
        inc = label in incomplete
        interval = not fixed and not inc
        unit = allrecs[0].get("unit", "theta")
        phases = sorted({r["phase"] for r in allrecs})
        secs = [r["seconds"]["total"] for r in allrecs]
        timing.append(f"| {label} | {len(secs)} | {f4(float(np.mean(secs)))} | {f4(float(np.max(secs)))} |")
        role = f", role: {ROLE[base_name(label)]}" if real else ""
        # retrieval (variant-free; also for retrieval-only records)
        R = {s: {} for s in seeds}
        for s in seeds:
            Qs = pooled_queries(by_seed[s])
            for vis in ("rev", "first"):
                for n in NS:
                    R[s][(vis, n)] = metrics(Qs, {}, select(Qs, vis, n))
        for vis in ("rev", "first"):
            for n in NS:
                ms = [R[s][(vis, n)] for s in seeds]
                if not any(m.get("nq") for m in ms):
                    continue
                g = lambda k: [m.get(k, float("nan")) for m in ms]
                retr.append(f"| {label} | {vis} | {n} | {f4(_m(g('match')))} | {f4(_m(g('same_in_Q')))} | {f4(_m(g('diff_in_Q')))} | "
                            f"{f4(_m(g('wtrue')))} |")
        if not rows:
            lines.append(f"\n## DESCRIPTIVE: {label}{role} | retrieval only (no variants) | seeds {' '.join(map(str, seeds))}")
            continue
        srcs = [p for p in SOURCES if all(p in r["res"][rows[0][1]] for r in allrecs)]
        diffs = [(a, b) for a, b in DIFFS if a in srcs and b in srcs]
        for shown, vname, members in rows:
            M = {s: {} for s in seeds}
            for s in seeds:
                Q, E = per_seed(by_seed[s], vname)
                E = {p: E[p] for p in srcs if p in E}
                for vis in VISITS:
                    for n in NS:
                        M[s][(vis, n)] = metrics(Q, E, select(Q, vis, n))
            data[(label, vname)] = M
            for v in members:
                data[(label, v)] = M
            lines.append(f"\n## DESCRIPTIVE: {label}{role} | variant {shown} | unit {unit} | seeds "
                         f"{' '.join(map(str, seeds))} | phases {' '.join(phases)}"
                         + (f" | INCOMPLETE ({'; '.join(incomplete[label])}): means only" if inc else ""))
            if not fixed:
                lines.append("\n### per seed (MAE over coordinates; differences a - b)\n")
                cols = [f"MAE {p}" for p in srcs] + [f"{a} - {b}" for a, b in diffs] + ["RMSE distance - flat"]
                lines.append("| seed | visit | n | queries | match | " + " | ".join(cols) + " | wtrue | same in Q | diff in Q |")
                lines.append("|" + "---|" * (8 + len(cols)))
                for s in seeds:
                    for vis in VISITS:
                        for n in NS:
                            m = M[s][(vis, n)]
                            if not m.get("nq"):
                                continue
                            vals = ([f4(m.get(f"mae_{p}")) for p in srcs] + [f4(m.get(f"d_mae_{a}-{b}")) for a, b in diffs]
                                    + [f4(m.get("d_rmse_distance-flat"))])
                            lines.append("| " + " | ".join([str(s), vis, str(n), str(m["nq"]), f4(m["match"])] + vals
                                                           + [f4(m["wtrue"]), f4(m["same_in_Q"]), f4(m["diff_in_Q"])]) + " |")
            if fixed:
                lines.append(f"\n### mean over {len(seeds)} seeds (fixed data: the seeds change only the particle noise; "
                             "no interval, no p value)\n")
            elif inc:
                lines.append(f"\n### mean over {len(seeds)} seeds (INCOMPLETE case: no interval)\n")
            elif base_name(label) == REPLAY:
                lines.append(f"\n### mean over seeds, 95% t interval over replay orders of the same rows ({len(seeds)} "
                             "orders = seeds)\n")
            else:
                lines.append(f"\n### mean over seeds, paired 95% t interval over {len(seeds)} seeds\n")
            cols = [f"MAE {p}" for p in srcs] + [f"{a} - {b}" for a, b in diffs] + ["RMSE distance - flat", "match"]
            lines.append("| visit | n | queries | " + " | ".join(cols) + " |")
            lines.append("|" + "---|" * (3 + len(cols)))
            for vis in VISITS:
                for n in NS:
                    ms = [M[s][(vis, n)] for s in seeds]
                    if not any(m.get("nq") for m in ms):
                        continue
                    g = lambda k: [m.get(k, float("nan")) for m in ms]
                    vals = ([f4(_m(g(f"mae_{p}"))) for p in srcs] + [fci(g(f"d_mae_{a}-{b}"), interval) for a, b in diffs]
                            + [fci(g("d_rmse_distance-flat"), interval), f4(_m(g("match")))])
                    lines.append("| " + " | ".join([vis, str(n), str(sum(m.get("nq", 0) for m in ms))] + vals) + " |")
            if fixed:
                lines += per_segment(by_seed, seeds, vname, srcs, diffs)
            ms = [M[s][("all", "all")] for s in seeds]
            hist = [r["res"][vname]["hist_ess"].get("mean") for r in allrecs]
            essrows.append(f"| {label} | {md(shown)} | {allrecs[0]['M']} | {allrecs[0].get('M_query', allrecs[0]['M'])} | "
                           f"{f4(_m([_num(h) for h in hist]))} | "
                           + " | ".join(f"{f4(_m([m.get(f'ess0_{p}') for m in ms]))} / {f4(_m([m.get(f'ess_end_{p}') for m in ms]))}"
                                        for p in ("distance", "all-always", "flat", "carry")) + " |")

    # primary / secondary (synthetic cases)
    syn = sorted(l for l in set(groups) | set(expected) if not is_real(l))
    n_complete = sum(1 for l in syn if l not in incomplete)
    head += ["", "## primary and secondary comparisons (fixed before the runs)", "",
             f"Revisit queries (all n), variant {md(PRIMARY_VARIANT)}, MAE; per-seed differences, mean over seeds, paired 95% t "
             f"interval and paired t test over seeds; Holm across the {n_complete} COMPLETE synthetic cases of the "
             f"{len(syn)} present or expected within each comparison"
             + (" (incomplete cases get no interval, p value or Holm entry; the Holm family is smaller than planned, so "
                "these adjusted p values are provisional)." if n_complete < len(syn) else "."), ""]
    for tname, (a, b) in TESTS:
        rows_t, ps = [], []
        for label in syn:
            M = data.get((label, PRIMARY_VARIANT))
            if M is None:
                rows_t.append((label, None, None, float("nan"))); ps.append(float("nan")); continue
            seeds = sorted(M)
            d = [M[s][("rev", "all")].get(f"d_mae_{a}-{b}", float("nan")) for s in seeds]
            ps.append(float("nan") if label in incomplete else tpval(d))
            rows_t.append((label, d, M, ps[-1]))
        ph = holm(ps)
        head += [f"### {tname}: {a} - {b}", "",
                 "| case | seeds | revisit queries | per-seed differences | mean [95% t interval] | p (paired t) | p Holm |",
                 "|---|---|---|---|---|---|---|"]
        for (label, d, M, p), pa in zip(rows_t, ph):
            if d is None:
                why = (f"INCOMPLETE ({'; '.join(incomplete[label])})" if label in incomplete
                       else f"variant {md(PRIMARY_VARIANT)} absent")
                head.append(f"| {label} | - | - | {why} | - | - | - |")
                continue
            nq = sum(M[s][("rev", "all")].get("nq", 0) for s in M)
            if label in incomplete:
                head.append(f"| {label} | {len(d)} | {nq} | {' '.join(f'{v:+.4f}' for v in d)} | {f4(_m(d))} INCOMPLETE "
                            f"({md('; '.join(incomplete[label]))}): no interval | - | - |")
                continue
            head.append(f"| {label} | {len(d)} | {nq} | {' '.join(f'{v:+.4f}' for v in d)} | {fci(d)} | {f4(p)} | {f4(pa)} |")
        head.append("")
    head += real_side_by_side(groups, data, incomplete)
    head += ["## DESCRIPTIVE: retrieval at eps (variant-free; evaluation only)", "",
             "| case | visit | n | match rate | same-regime windows in Q | other-regime windows in Q | wtrue |", "|" + "---|" * 7] + retr
    head += ["", "## DESCRIPTIVE: effective sample size / particle count", "",
             "| case | variant | M history | M query | history filter ESS/M (mean) | distance: after tau / after t | "
             "all-always | flat | carry |", "|" + "---|" * 9] + essrows
    head += ["", "## seconds per stream (all variants of a stream)", "", "| case | streams | mean | max |", "|---|---|---|---|"] + timing
    return "\n".join(head + lines) + "\n"


def real_side_by_side(groups, data, incomplete=None):
    """PlantSim streams: scaled (primary) and unscaled mean curves side by side, per variant and visit."""
    out = []
    incomplete = incomplete or {}
    for base in ROLE:
        lab = [l for l in groups if base_name(l) == base and "[unscaled]" not in l]
        if not lab:
            continue
        ls, lu = lab[0], lab[0] + "[unscaled]"
        fixed = base in FIXED_REAL
        inc = [l for l in (ls, lu) if l in incomplete]
        out += [f"## DESCRIPTIVE: {base}, role: {ROLE[base]}: scaled mean curves (primary) | unscaled", "",
                ("Means over seeds (fixed data: no interval)." if fixed else
                 "Means over seeds; [lo, hi] = 95% t interval over replay orders of the same rows (the seeds).")
                + (f"  INCOMPLETE {', '.join(inc)}: no interval there." if inc else ""), "",
                "| variant | visit | queries | match | other-regime windows in Q | MAE distance | distance - flat | "
                "distance - carry | carry - flat |", "|---|---|---|---|---|---|---|---|---|"]
        variants = [v["name"] for v in next(iter(groups[ls].values()))[0].get("variants", [])]
        for v in variants:
            for vis in ("rev", "first"):
                cells = []
                nq = None
                for key in ("match", "diff_in_Q", "mae_distance", "d_mae_distance-flat", "d_mae_distance-carry",
                            "d_mae_carry-flat"):
                    pair = []
                    for l in (ls, lu):
                        M = data.get((l, v))
                        if M is None:
                            pair.append("-"); continue
                        ms = [M[sd][(vis, "all")] for sd in sorted(M)]
                        if nq is None:
                            nq = sum(m.get("nq", 0) for m in ms)
                        vals = [m.get(key, float("nan")) for m in ms]
                        pair.append(fci(vals, (not fixed) and l not in incomplete and key.startswith("d_")))
                    cells.append(" / ".join(pair))
                if nq:
                    out.append(f"| {md(v)} | {vis} | {nq} | " + " | ".join(cells) + " |")
        out.append("")
    return out


def per_segment(by_seed, seeds, vname, srcs, diffs):
    """Fixed real data: per segment, means over seeds (no interval)."""
    out = ["\n### per segment, mean over seeds (fixed data; no interval)\n"]
    cols = [f"MAE {p}" for p in srcs] + [f"{a} - {b}" for a, b in diffs]
    out.append("| segment | label | visit | queries/seed | " + " | ".join(cols) + " |")
    out.append("|" + "---|" * (4 + len(cols)))
    per = {}
    for s in seeds:
        Q, E = per_seed(by_seed[s], vname)
        info = by_seed[s][0].get("real_info", {})
        labs = info.get("labels", [])
        for g in sorted(set(int(v) for v in Q["seg"])):
            sel = select(Q, "all", "all", g)
            per.setdefault(g, []).append((metrics(Q, E, sel), labs[g] if g < len(labs) else "-",
                                          Q["visit"][sel][0] if sel.any() else "-"))
    for g in sorted(per):
        ms = [m for m, _, _ in per[g]]
        lab, vis = per[g][0][1], per[g][0][2]
        gg = lambda k: [m.get(k, float("nan")) for m in ms]
        out.append("| " + " | ".join([str(g), str(lab), str(vis), str(ms[0].get("nq", 0))]
                                     + [f4(_m(gg(f"mae_{p}"))) for p in srcs]
                                     + [f4(_m(gg(f"d_mae_{a}-{b}"))) for a, b in diffs]) + " |")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", nargs="+", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=[1020, 1021, 1022], help="expected seeds (missing ones listed)")
    ap.add_argument("--phase", default=None, help="reset or random only (default both)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    recs = load(a.dir, a.phase)
    if a.seeds:
        recs = [r for r in recs if int(r["seed"]) in set(a.seeds)]
    if not recs:
        print("no v4.4 dim screen records found", file=sys.stderr)
        return 1
    txt = summarize(recs, a.seeds, a.dir, a.phase)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(txt, encoding="utf-8", newline="\n")
    sys.stdout.write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
