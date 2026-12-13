"""Summary tables of a v4.3 screen sweep (workdoc section "v4.3 screen"): one --grid kappa=... run of
quick_theta_screen per stream condition, the JSON files <dir>/<name>.json of the names in <dir>/jobs.txt.
    conda run -n BRPC python -m calib.recall.summarize_v43 figs/recall/s02/v4.3/screen3 \
        [--add figs/recall/s02/v4.3/screen3x figs/recall/s02/v4.3/screen3r ...]

Per condition and kappa value (rows; [ORACLE]: the row reads the truth: an oracle kappa (the config's oracle_gate) or an
oracle source (--source oracle-k etc.)): the source's MAE of theta over all queries, first visits and revisits (a query
where the source does not fire counts the local estimate), the coverage of theta*_t by its 90% interval over all queries
and the interval's mean width: means over seeds (each seed pools its phases) of the finite per-seed values ("(n=k)"
where only k seeds have one).  Paired differences against --ref (kappa = 4): value - value of the reference over the
seeds where both are finite, their mean with the paired 95% t interval of the same values (quick_theta_screen.tint;
with fewer than 3 such seeds no interval).  The intervals are not corrected for multiplicity; the count of intervals of
the online rules is printed.  Alpha statistics: the realised alpha of the batches that miss a quarter (mean, quartiles;
mean by interval type) as means over the streams of the per-stream numbers, the share of alpha 0 (gated), the engine
rules' fallback count, the share of batches whose pair estimate of tau^2 is negative (clipped at 0; files written
before that statistic: blank), and the query filters of alpha-match / alpha-cum (median alpha; "changed": the share of
window weights that differ from the stored alphas; blank in files written before that statistic).
Writes <dir>/summary.txt and <dir>/summary.json (no NaN in the JSON: null).
  --source P       the source whose numbers are tabled (default distance)
  --ref K          the reference kappa of the differences (default 4)
  --seeds S..      only these seeds of the runs
  --out DIR        folder of the summary files (default: dir); --name STEM: their stem (default summary)
  --add DIR..      sweeps of the same conditions run later: their kappa rows are added.  Every run of a condition (in
                   dir and in every DIR) must have the same stream configuration (seeds, phases, MRConfig options,
                   design, particles, horizon, tuned settings) and the source; a kappa row present in more than one
                   folder must have the same seeds and values (common random numbers); otherwise the summary stops
                   with an error.  A row present in several folders takes its alpha statistics from the last one.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from . import alpha_rules as AR
from .quick_theta_screen import src_info, tint

METRICS = (("mae_all", "all"), ("mae_all", "first"), ("mae_all", "rev"), ("cov90", "all"), ("width", "all"))
HEAD = ("MAE all", "MAE first", "MAE rev", "cov90", "width")
DIFF = (0, 1, 3)                     # paired differences: MAE all, MAE first, cov90
CONF_KEYS = ("seeds", "phases", "cfg", "design", "particles", "horizon")


def _f(x, w=8, d=4) -> str:
    return f"{x:>{w}.{d}f}" if x is not None and np.isfinite(x) else " " * (w - 3) + "nan"


def _ci(m, lo, hi, d=4) -> str:
    if not np.isfinite(m):
        return "nan"
    return f"{m:+.{d}f}" + (f" [{lo:+.{d}f}, {hi:+.{d}f}]" if np.isfinite(lo) else "")


def _num(x) -> float:
    return float("nan") if x is None else float(x)


def _clean(x):
    """JSON without NaN: non-finite floats become null."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return float(x) if math.isfinite(float(x)) else None
    if isinstance(x, np.integer):
        return int(x)
    return x


def run_config(r: dict, settings: dict) -> dict:
    """The stream configuration of a run (CONF_KEYS of its config and the tuned settings)."""
    c = r["config"]
    out = {k: c.get(k) for k in CONF_KEYS}
    out["settings"] = settings
    return out


def load(path: Path, src: str, only=None) -> tuple:
    """(kappa label -> dict(oracle, per-seed metric values, alpha statistics of every stream), stream configuration);
    only: these seeds.  Stops when the runs of the file differ in their stream configuration or miss the source."""
    d = json.loads(path.read_text(encoding="utf-8"))
    runs = d["grid"]["runs"] if "grid" in d else [d]
    out, conf = {}, None
    for r in runs:
        lab = r["config"].get("kappa")
        rc = run_config(r, d.get("settings") or r.get("settings"))
        if conf is None:
            conf = rc
        elif rc != conf:
            raise SystemExit(f"{path.as_posix()}: kappa {lab} has another stream configuration than the file's "
                             f"first run")
        if src not in r["config"].get("priors", []):
            raise SystemExit(f"{path.as_posix()}: kappa {lab}: source {src} not computed")
        seeds = sorted((s for s in r["seeds"] if only is None or int(s) in only), key=int)
        vals = []
        for key, visit in METRICS:
            vals.append([_num(r["seeds"][s][visit].get("priors", {}).get(src, {}).get(key)) for s in seeds])
        out[lab] = dict(oracle=bool(r["config"].get("oracle_gate")) or bool(src_info(src)[1]), seeds=seeds,
                        vals=vals, argv=d.get("argv"),
                        alpha=[s.get("alpha", {}) for s in r["streams"] if only is None or int(s["seed"]) in only])
    return out, conf


def _mean(xs) -> float:
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return float(np.mean(xs)) if xs else float("nan")


def _nfin(xs) -> int:
    return int(sum(1 for x in xs if x is not None and np.isfinite(x)))


def alpha_stats(A: list) -> dict:
    """Means over the streams of the per-stream alpha numbers (a statistic absent from a stream's file is left out)."""
    out = dict(mean=_mean([a.get("mean_partial") for a in A]), zero=_mean([a.get("zero_partial") for a in A]))
    if any("partial" in a for a in A):
        for q in ("q25", "q50", "q75", "min"):
            out[q] = _mean([a["partial"].get(q) for a in A])
        types = sorted({t for a in A for t in a.get("by_type", {})})
        out["by_type"] = {t: _mean([a["by_type"][t]["mean"] for a in A if t in a.get("by_type", {})]) for t in types}
    if any("fallback" in a for a in A):
        out["fallback"] = _mean([a["fallback"] for a in A])
        out["rows"] = _mean([a["pop"]["rows"] for a in A])
        out["theta_cur_err"] = _mean([a.get("theta_cur_err") for a in A])
    if any("clip" in a for a in A):
        out["clip"] = _mean([a["clip"].get("share") for a in A if "clip" in a])
    if any("rob" in a for a in A):
        out["rob_share_m2"] = _mean([a["rob"].get("share_m2") for a in A if "rob" in a])
    if any("s2_over_sigma2" in a for a in A):
        out["s2_ratio"] = _mean([a["s2_over_sigma2"].get("mean") for a in A if "s2_over_sigma2" in a])
    if any("query" in a for a in A):
        out["query_q50"] = _mean([a["query"]["partial"].get("q50") for a in A])
        out["query_mean"] = _mean([a["query"]["partial"].get("mean") for a in A])
        out["query_share_override"] = _mean([a["query"].get("share_override") for a in A])
        if all("share_changed" in a["query"] for a in A if "query" in a):
            out["query_changed"] = _mean([a["query"]["share_changed"] for a in A])
    return out


def summarize(name: str, opts: str, R: dict, ref: str) -> tuple:
    n_seeds = len(next(iter(R.values()))["seeds"])
    lines = [f"\n== {name} ({opts or 'design H'}): {n_seeds} seed(s), both phases pooled per seed; means over seeds; "
             f"d = value - value at kappa {ref} over the seeds where both are finite: mean [paired 95% t interval, "
             f"not corrected for multiplicity]"]
    wk = max(len(k) + (9 if R[k]["oracle"] else 0) for k in R) + 2
    lines.append(f"  {'kappa':<{wk}}" + "".join(f"{h:>10}" for h in HEAD) + "   " +
                 "".join(f"{'d ' + HEAD[i]:<30}" for i in DIFF))
    js, n_int = {}, dict(online=0, other=0)
    for lab, r in R.items():
        means = [_mean(v) for v in r["vals"]]
        nf = [_nfin(v) for v in r["vals"]]
        row = f"  {lab + (' [ORACLE]' if r['oracle'] else ''):<{wk}}" + "".join(_f(m, 10) for m in means)
        if any(k < len(r["seeds"]) for k in nf):
            row += f" (n={'/'.join(str(k) for k in nf)})"
        diffs = {}
        if lab != ref and ref in R and R[ref]["seeds"] == r["seeds"]:
            cells = []
            for i in DIFF:
                dv = np.array(r["vals"][i], float) - np.array(R[ref]["vals"][i], float)
                dv = dv[np.isfinite(dv)]
                m = float(dv.mean()) if dv.size else float("nan")
                lo, hi = tint(dv)
                diffs[HEAD[i]] = dict(mean=m, lo=lo, hi=hi, n=int(dv.size), per_seed=dv.tolist())
                if np.isfinite(lo) and not r["oracle"]:
                    n_int["online" if lab in AR.ONLINE else "other"] += 1
                cells.append(f"{_ci(m, lo, hi) + ('' if dv.size == len(r['seeds']) else f' (n={dv.size})'):<30}")
            row += "   " + "".join(cells)
        lines.append(row)
        js[lab] = dict(oracle=r["oracle"], means=dict(zip(HEAD, means)), n_finite=dict(zip(HEAD, nf)),
                       per_seed=dict(zip(HEAD, r["vals"])), diff_vs_ref=diffs, alpha=alpha_stats(r["alpha"]))
    # alpha statistics
    lines.append("  alpha of the batches that miss a quarter (means over streams of per-stream numbers; clip: share of "
                 "batches whose pair estimate is negative; changed: share of query-filter window weights that differ "
                 "from the stored ones):")
    types = sorted({t for v in js.values() for t in v["alpha"].get("by_type", {})})
    lines.append(f"  {'kappa':<{wk}}{'mean':>7}{'q25':>7}{'q50':>7}{'q75':>7}{'zero':>7}  " +
                 "".join(f"{t:>13}" for t in types) + f"{'fallback':>10}{'th_err':>8}{'clip':>7}{'query q50':>11}"
                 f"{'changed':>9}")
    for lab, v in js.items():
        a = v["alpha"]
        eng = "fallback" in a
        lines.append(f"  {lab + (' [ORACLE]' if v['oracle'] else ''):<{wk}}" + _f(a.get("mean"), 7, 3) +
                     "".join(_f(a.get(q, float("nan")), 7, 3) for q in ("q25", "q50", "q75")) + _f(a.get("zero"), 7, 3)
                     + "  " + "".join(_f(a.get("by_type", {}).get(t, float("nan")), 13, 3) for t in types)
                     + (_f(a["fallback"], 10, 1) if eng else " " * 10)
                     + (_f(a.get("theta_cur_err"), 8, 3) if eng else " " * 8)
                     + (_f(a["clip"], 7, 3) if "clip" in a else " " * 7)
                     + ((_f(a["query_q50"], 11, 3) + (_f(a["query_changed"], 9, 3) if "query_changed" in a
                                                       else " " * 9)) if "query_q50" in a else ""))
    return lines, js, n_int


def merge(name: str, d: Path, adds, src: str, only) -> tuple:
    """The rows of a condition from dir and every --add folder; stops on another stream configuration or a differing
    duplicate row.  Returns (rows, notes)."""
    R, conf = load(d / f"{name}.json", src, only)
    notes = []
    for extra in adds:
        q = Path(extra) / f"{name}.json"
        if not q.exists():
            notes.append(f"{Path(extra).as_posix()}: no {q.name}")
            continue
        R2, conf2 = load(q, src, only)
        if conf2 != conf:
            bad = [k for k in conf if conf[k] != conf2.get(k)]
            raise SystemExit(f"{name}: {q.as_posix()} has another stream configuration than {d.as_posix()}: {bad}")
        for lab, r in R2.items():
            if lab not in R:
                R[lab] = r
                continue
            same = R[lab]["seeds"] == r["seeds"] and np.array_equal(np.array(R[lab]["vals"], float),
                                                                     np.array(r["vals"], float), equal_nan=True)
            if not same:
                raise SystemExit(f"{name}: kappa {lab} of {q.as_posix()} differs from the row already read "
                                 f"(same stream configuration and common random numbers: the values must be equal)")
            R[lab] = dict(R[lab], alpha=r["alpha"])
            notes.append(f"kappa {lab} of {Path(extra).as_posix()}: identical to the row already read (alpha "
                         f"statistics from this folder)")
    return R, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--source", default="distance")
    ap.add_argument("--ref", default="4")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="only these seeds of the runs")
    ap.add_argument("--out", default=None, help="folder of the summary files (default: dir)")
    ap.add_argument("--name", default="summary", help="stem of the summary files (<name>.txt, <name>.json)")
    ap.add_argument("--add", nargs="+", default=[], metavar="DIR",
                    help="sweep folders with the same conditions run later (e.g. --grid kappa=4,<rule>): their kappa "
                         "rows are added; another stream configuration or a row present in two folders with other "
                         "values stops the summary")
    a = ap.parse_args(argv)
    d = Path(a.dir)
    od = Path(a.out) if a.out else d
    jobs = [ln.split("|", 2)[:2] for ln in (d / "jobs.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
    out_lines, out_js = [f"v4.3 screen summary: {d.as_posix()}; source {a.source}; reference kappa {a.ref}; online "
                         f"rules {', '.join(AR.ONLINE)}" + (f"; seeds {a.seeds}" if a.seeds else "")], {}
    n_int = dict(online=0, other=0)
    for name, opts in jobs:
        p = d / f"{name}.json"
        if not p.exists():
            out_lines.append(f"\n== {name}: no {p.name}")
            continue
        R, notes = merge(name, d, a.add, a.source, a.seeds)
        lines, js, k = summarize(name, opts.strip(), R, a.ref)
        n_int = {key: n_int[key] + k[key] for key in n_int}
        out_lines += lines + [f"  {n}" for n in notes]
        out_js[name] = dict(opts=opts.strip(), rows=js, add_checks=notes)
    out_lines.append(f"\npaired 95% t intervals against kappa {a.ref} (over the seeds, not corrected for "
                     f"multiplicity): "
                     f"{n_int['online']} of the online rules, {n_int['other']} of the other non-oracle rows")
    txt = "\n".join(ln.rstrip() for ln in out_lines) + "\n"
    print(txt, end="")
    (od / f"{a.name}.txt").write_text(txt, encoding="utf-8")
    (od / f"{a.name}.json").write_text(json.dumps(_clean(dict(tool="calib.recall.summarize_v43", source=a.source,
                                                              ref=a.ref, seeds=a.seeds, add=list(a.add),
                                                              intervals=n_int, conditions=out_js)),
                                                  indent=1, allow_nan=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
