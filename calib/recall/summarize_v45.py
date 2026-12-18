"""Summary of the v4.5 borrow rules in the fast theta screen (workdoc section "v4.5 borrow rules (screen)";
docs/notes/recall_versions.md "v4.5").

Input: folders of JSONs written by calib.recall.quick_theta_screen with --borrow (a v4.4 run; the launcher
figs/recall/logs/s02_v44_run.sh borrow writes <condition>__<variant>__s<seed>.json).  Run from the repository root:

    python -m calib.recall.summarize_v45 --dir figs/recall/s02/v4.5/borrow --seeds 1020 1021 1022

Writes <out>/tables.md, <out>/summary.csv and <out>/seeds.csv (out: default <first dir>/summary).  Condition = the
file-name prefix before the first "__"; variant = "<kappa>/<s2>".  Every file must have the same rules, borrow horizon,
horizon and particles; the same (condition, variant, seed, phase) twice stops the summary; a missing expected seed
(--seeds) or a job x seed of a folder's jobs.txt without its JSON stops it unless --allow_missing.

Queries: the records of the stream field "borrow" (one per segment with candidates and n = 1..min(length, H)); the
level and difference tables use n = 1..--nmax (default: the run's --horizon, 3: the queries of the v4.4 screen); the
by-n tables every n up to H.  A rule that does not fire keeps the local estimate (local = flat).  Comparators beside
the rules: local (flat) and pop-fallback (the population comparator of the same query in the stream's "steps", n up to
the run's --horizon; a pop-fallback that does not fire keeps the local estimate, as there).
  splits: all, first (first visits), rev (revisits), sim (a truly similar window exists: dtrue_all <= 0.45, the
    true-curve distance of the nearest aligned history window; evaluation only), nosim (dtrue_all > 0.45).
  per seed first (the seed's queries of the split, both phases pooled), then over seeds:
    mae            mean |estimate - theta*_t|; mean over seeds, 95% t interval between seeds;
    minus_original MAE(rule) - MAE(original) of the same queries; paired by seed: mean, t interval, two-sided t-test p;
    minus_flat     MAE(rule) - MAE(local);
    minus_pop      MAE(rule) - MAE(pop-fallback) (queries with a pop-fallback value only: n <= the run's --horizon);
    beats local    (tables.md, a line per condition) the seeds with MAE(rule) < MAE(local) at nosim, of the seeds;
    fired          share of the queries where the rule borrows: in nosim and first = the mismatch rate (borrowing
                   although no truly similar window / no earlier visit exists), in rev = the match rate;
    wtrue          mean weight of the retained set on the query's true regime, queries where the rule fires;
    lam / lam_fired  mix rules: mean lambda after batch t over the queries (0 where rec does not fire) / over the
                   queries where it fires;
    lam_right / lam_wrong  mix rules (truth-based diagnostic): mean lambda over the queries where rec fires and its
                   retained set puts weight >= 0.5 (right) / < 0.5 (wrong) on the query's true regime (wtrue);
    acc_b<j>       (rules with acc_bins: original, strict, pred, pred-chi, ugate; evaluation only) the share of the
                   candidates in true-distance bin j that the rule accepts (before the cap of 32): per seed the sum of
                   accepted over the sum of candidates of the bin (the split's queries), then over seeds; bins
                   (0, 0.45], (0.45, 0.7], (0.7, 1.0], (1.0, 1.5], above 1.5 (config borrow_dtrue_bins);
    pred_*         pred (with the discrepancy): rho = Spearman correlation over the candidates between the mean
                   v_a and S (negative: candidates with a wide v_a get the smaller S), top1_same (the best candidate
                   unchanged when v_a is replaced by its median), jaccard (retained sets with v_a and with the median),
                   dSvar / dSfit (log-variance / fit term of S per point: the top candidate minus the median candidate);
    by n (suffix _n<n>, every split): mae, minus_original, minus_flat, minus_pop, fired, lam.
  No multiplicity adjustment (a screen: three seeds, trends only).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from .summarize_v44 import stat

SPLITS = ("all", "first", "rev", "sim", "nosim")
DSIM = 0.45
POP = "pop-fallback"            # the population comparator (from the steps)
DT_BINS = (0.45, 0.7, 1.0, 1.5)  # default true-distance bins of acc_bins (when the config does not name them)
BY_N = ("mae", "minus_original", "minus_flat", "minus_pop", "fired", "lam")
PRED_Q = (("pred_rho", "rho_vS"), ("pred_top1_same", "top1_same"), ("pred_jaccard", "jaccard"))


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v45: {msg}")


def load(dirs: List[str], seeds_exp: Optional[List[int]], allow_missing: bool) -> tuple:
    groups: Dict[tuple, dict] = {}
    ref = None
    for d in dirs:
        files = sorted(Path(d).glob("*.json"))
        if not files:
            _fail(f"no JSON in {d}")
        for p in files:
            js = json.loads(p.read_text(encoding="utf-8"))
            conf = js.get("config", {})
            v44 = conf.get("v44") or {}
            if js.get("version") != "v4.4 screen" or "grid" in js or "borrow" not in v44:
                _fail(f"{p}: not a v4.4 screen JSON with --borrow (one run per file)")
            key = (tuple(v44["borrow"]), int(v44["borrow_horizon"]), int(conf.get("horizon")), conf.get("particles"),
                   tuple(v44.get("borrow_dtrue_bins", DT_BINS)))
            if ref is None:
                ref = (key, str(p))
            elif key != ref[0]:
                _fail(f"{p}: rules / borrow horizon / horizon / particles {key} differ from {ref[1]}: {ref[0]}")
            cond = p.stem.split("__")[0] if "__" in p.stem else "run"
            var = f"{conf.get('kappa')}/{v44.get('s2')}"
            g = groups.setdefault((cond, var), dict(seeds={}))
            for st in js["streams"]:
                s, ph = int(st["seed"]), st["phase"]
                if "borrow" not in st:
                    _fail(f"{p}: a stream without borrow records")
                if (s, ph) in g.setdefault("seen", set()):
                    _fail(f"{cond} {var}: seed {s} phase {ph} twice ({p})")
                g["seen"].add((s, ph))
                pop = {(q["seg"], q["n"]): (q[POP]["err"] if q[POP]["fired"] else q["err_local"])
                       for q in st.get("steps", []) if q.get(POP) is not None}
                for q in st["borrow"]:
                    if (q["seg"], q["n"]) in pop:
                        q["err_pop"] = pop[(q["seg"], q["n"])]
                g["seeds"].setdefault(s, []).extend(st["borrow"])
        jf = Path(d) / "jobs.txt"
        if jf.is_file() and seeds_exp:
            jobs = [x.split("|")[0] for x in jf.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
            miss = [f"{j}__s{s}" for j in jobs for s in seeds_exp if not (Path(d) / f"{j}__s{s}.json").is_file()]
            if miss and not allow_missing:
                _fail(f"{d}: jobs without their JSON (or --allow_missing): {miss}")
    exp = sorted(seeds_exp) if seeds_exp else sorted({s for g in groups.values() for s in g["seeds"]})
    miss = [f"{c} {v}: {[s for s in exp if s not in g['seeds']]}" for (c, v), g in groups.items()
            if any(s not in g["seeds"] for s in exp)]
    if miss and not allow_missing:
        _fail("missing seeds (or --allow_missing): " + "; ".join(miss))
    for g in groups.values():
        for s in [s for s in g["seeds"] if s not in exp]:
            g["seeds"].pop(s)
    rules, H, horizon, M, bins = ref[0]
    return groups, list(rules), H, horizon, M, exp, bins


def _mask(q: dict, split: str) -> bool:
    return (split == "all" or (split in ("first", "rev") and q["visit"] == split)
            or (split == "sim" and q["dtrue_all"] <= DSIM) or (split == "nosim" and q["dtrue_all"] > DSIM))


def _err(q: dict, rule: str) -> float:
    return q["err_local"] if rule == "local" else q["err_pop"] if rule == POP else q[rule]["err"]


def per_seed(recs: List[dict], rule: str, split: str, ns) -> dict:
    """The per-seed numbers of a rule on the queries of the split with n in ns (empty dict without queries; for
    pop-fallback also when a query has no pop-fallback value)."""
    qs = [q for q in recs if q["n"] in ns and _mask(q, split)]
    if not qs:
        return {}
    has_pop = all("err_pop" in q for q in qs)
    if rule == POP and not has_pop:
        return {}
    e = np.array([_err(q, rule) for q in qs])
    out = dict(n_q=len(qs), mae=float(e.mean()),
               minus_original=float(e.mean() - np.mean([_err(q, "original") for q in qs])),
               minus_flat=float(e.mean() - np.mean([q["err_local"] for q in qs])))
    if has_pop and rule != POP:
        out["minus_pop"] = float(e.mean() - np.mean([q["err_pop"] for q in qs]))
    if rule in ("local", POP):
        return out
    out["fired"] = float(np.mean([q[rule]["fired"] for q in qs]))
    fq = [q for q in qs if q[rule]["fired"]]
    out["n_fired"] = len(fq)
    out["wtrue"] = float(np.mean([q[rule]["wtrue"] for q in fq])) if fq else math.nan
    if "lam" in qs[0][rule]:
        out["lam"] = float(np.mean([q[rule]["lam"] for q in qs]))
        out["lam_fired"] = float(np.mean([q[rule]["lam"] for q in fq])) if fq else math.nan
        for k, sel in (("lam_right", [q for q in fq if q[rule]["wtrue"] >= 0.5]),
                       ("lam_wrong", [q for q in fq if q[rule]["wtrue"] < 0.5])):
            out[k] = float(np.mean([q[rule]["lam"] for q in sel])) if sel else math.nan
            out["n_" + k] = len(sel)
    if "acc_bins" in qs[0][rule]:
        acc = np.sum([q[rule]["acc_bins"] for q in qs], 0)
        tot = np.sum([q["dtrue_bins"] for q in qs], 0)
        for j in range(len(tot)):
            out[f"acc_b{j}"] = float(acc[j] / tot[j]) if tot[j] else math.nan
    if "rho_vS" in qs[0][rule]:
        for k, f in PRED_Q:
            v = np.array([float(q[rule][f]) if q[rule][f] is not None else math.nan for q in qs], float)
            out[k] = float(np.nanmean(v)) if np.isfinite(v).any() else math.nan
        out["pred_dSvar"] = float(np.mean([q[rule]["Svar_top"] - q[rule]["Svar_med"] for q in qs]))
        out["pred_dSfit"] = float(np.mean([q[rule]["Sfit_top"] - q[rule]["Sfit_med"] for q in qs]))
    return out


def _f4(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.4f}"


def _ci(s: dict, nexp: int, p: bool = False) -> str:
    if not s or s.get("n", 0) == 0:
        return "-"
    x = f"{_f4(s['mean'])} [{_f4(s['lo'])}, {_f4(s['hi'])}]" if math.isfinite(s["lo"]) else _f4(s["mean"])
    if p and math.isfinite(s.get("p", math.nan)):
        x += f" p={s['p']:.3f}"
    return x + (f" ({s['n']}/{nexp} seeds)" if s["n"] < nexp else "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", nargs="+", required=True, help="folders of v4.4 screen JSONs written with --borrow")
    ap.add_argument("--seeds", type=int, nargs="*", default=None, help="expected seeds (default: every seed found)")
    ap.add_argument("--allow_missing", action="store_true", help="go on when a seed or a job's JSON is missing")
    ap.add_argument("--nmax", type=int, default=None, help="queries n = 1..NMAX in the level and difference tables "
                                                            "(default: the run's --horizon)")
    ap.add_argument("--out", default=None, help="output folder (default <first dir>/summary)")
    a = ap.parse_args(argv)
    groups, rules, H, horizon, M, exp, bins = load(a.dir, a.seeds, a.allow_missing)
    nmax = horizon if a.nmax is None else int(a.nmax)
    if not 1 <= nmax <= H:
        _fail(f"--nmax {nmax}: in 1..{H} (the borrow horizon)")
    out = Path(a.out or Path(a.dir[0]) / "summary")
    out.mkdir(parents=True, exist_ok=True)
    rows, srows = [], []
    md = ["# v4.5 borrow rules (screen)\n",
          f"Rules {', '.join(rules)}; borrow horizon {H}; level and difference tables on n = 1..{nmax}; {M} particles; "
          f"expected seeds {exp}.  Per seed first (both phases pooled), then mean over seeds [95% t interval: between "
          f"seeds for levels, paired by seed for differences]; p = two-sided t test of the paired differences; no "
          f"multiplicity adjustment.  A rule that does not fire keeps the local estimate (local = flat).  nosim: no "
          f"truly similar window (dtrue_all > {DSIM}); fired in nosim / first = mismatch rate, in rev = match rate.  "
          f"pop = {POP} of the same query (from the steps; n <= {horizon}).\n"]
    allrules = ["local", POP] + rules
    res: Dict[tuple, dict] = {}
    for (cond, var), g in sorted(groups.items()):
        for rule in allrules:
            for split in SPLITS:
                for nk, ns in [("", range(1, nmax + 1))] + [(f"_n{n}", [n]) for n in range(1, H + 1)]:
                    per = {s: per_seed(recs, rule, split, set(ns)) for s, recs in sorted(g["seeds"].items())}
                    per = {s: v for s, v in per.items() if v}
                    if not per:
                        continue
                    qs = [k for k in dict.fromkeys(k for v in per.values() for k in v)
                          if k not in ("n_q", "n_fired") and not k.startswith("n_lam_")]
                    for qn in qs:
                        if nk and qn not in BY_N:
                            continue
                        vals = {s: v.get(qn, math.nan) for s, v in per.items()}
                        st = stat(vals)
                        nq = sum(v["n_fired"] if qn in ("wtrue", "lam_fired") else v.get("n_" + qn, 0)
                                 if qn in ("lam_right", "lam_wrong") else v["n_q"] for v in per.values())
                        res[(cond, var, rule, split, qn + nk)] = st
                        if qn == "minus_flat" and not nk:
                            res[(cond, var, rule, split, "beats_local")] = dict(
                                k=sum(1 for v in vals.values() if math.isfinite(v) and v < 0.0),
                                n=sum(1 for v in vals.values() if math.isfinite(v)))
                        rows.append(dict(condition=cond, variant=var, rule=rule, split=split, quantity=qn + nk,
                                         mean=st["mean"], lo=st["lo"], hi=st["hi"], p=st["p"], n_seeds=st["n"],
                                         n_queries=nq))
                        for s, v in vals.items():
                            srows.append(dict(condition=cond, variant=var, rule=rule, split=split, quantity=qn + nk,
                                              seed=s, value=v))
    nexp = len(exp)

    def R(cond, var, rule, split, q):
        return res.get((cond, var, rule, split, q), {})

    nqd = {(r["condition"], r["variant"], r["rule"], r["split"], r["quantity"]): r["n_queries"] for r in rows}

    def res_n(cond, var, rule, q):
        return nqd.get((cond, var, rule, "all", q), 0)

    def cells(cond, var, rule, sp):
        return [_ci(R(cond, var, rule, sp, "mae"), nexp), _ci(R(cond, var, rule, sp, "minus_original"), nexp, True),
                _ci(R(cond, var, rule, sp, "minus_flat"), nexp, True), _ci(R(cond, var, rule, sp, "minus_pop"), nexp, True),
                _ci(R(cond, var, rule, sp, "fired"), nexp)]

    for (cond, var), g in sorted(groups.items()):
        md.append(f"\n## {cond} ({var})\n")
        md.append(f"### Primary: no truly similar window (nosim) and revisits, n = 1..{nmax}\n")
        md.append("| rule | nosim MAE | - original | - flat | - pop | fired (mismatch) | rev MAE | - original | - flat | "
                  "- pop | fired (match) |")
        md.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for rule in allrules:
            md.append(f"| {rule} | " + " | ".join(cells(cond, var, rule, "nosim") + cells(cond, var, rule, "rev")) + " |")
        bl = [(rule, R(cond, var, rule, "nosim", "beats_local")) for rule in [POP] + rules]
        md.append(f"\nBeats local at nosim (seeds with MAE(rule) < MAE(local), n = 1..{nmax}): "
                  + ", ".join(f"{rule} {b['k']} of {b['n']}" for rule, b in bl if b) + ".\n")
        md.append(f"### First visits, n = 1..{nmax}\n")
        md.append("| rule | first MAE | - original | - flat | - pop | fired (mismatch) |")
        md.append("|---|---|---|---|---|---|")
        for rule in allrules:
            md.append(f"| {rule} | " + " | ".join(cells(cond, var, rule, "first")) + " |")
        md.append(f"\n### MAE by split, n = 1..{nmax}\n")
        md.append("| rule | " + " | ".join(SPLITS) + " |")
        md.append("|---|" + "---|" * len(SPLITS))
        for rule in allrules:
            md.append(f"| {rule} | " + " | ".join(_ci(R(cond, var, rule, sp, "mae"), nexp) for sp in SPLITS) + " |")
        md.append(f"\n### rule - original and rule - flat (all queries, first visits), n = 1..{nmax}\n")
        md.append("| rule | all: - original | all: - flat | first: - original | first: - flat | wtrue (all) |")
        md.append("|---|---|---|---|---|---|")
        for rule in rules:
            md.append(f"| {rule} | " + " | ".join(_ci(R(cond, var, rule, sp, q), nexp, True) for sp in ("all", "first")
                                                    for q in ("minus_original", "minus_flat"))
                      + f" | {_ci(R(cond, var, rule, 'all', 'wtrue'), nexp)} |")
        md.append(f"\n### By n (all queries): rule - original / lambda (mix rules)\n")
        md.append("| rule | " + " | ".join(f"n = {n}" for n in range(1, H + 1)) + " |")
        md.append("|---|" + "---|" * H)
        for rule in rules:
            md.append(f"| {rule} | " + " | ".join(_f4(R(cond, var, rule, "all", f"minus_original_n{n}").get("mean"))
                                                    + (f" / {_f4(R(cond, var, rule, 'all', f'lam_n{n}').get('mean'))}"
                                                       if R(cond, var, rule, "all", f"lam_n{n}") else "")
                                                    for n in range(1, H + 1)) + " |")
        mixr = [r for r in rules if R(cond, var, r, "all", "lam")]
        if mixr:
            md.append(f"\n### lambda by split (0 where rec does not fire / where it fires), n = 1..{nmax}; where rec "
                      f"fires with a right / wrong retained set (truth: wtrue >= 0.5 / < 0.5), all queries\n")
            md.append("| rule | " + " | ".join(SPLITS) + " | right set | wrong set |")
            md.append("|---|" + "---|" * (len(SPLITS) + 2))
            for rule in mixr:
                rw = [R(cond, var, rule, "all", q) for q in ("lam_right", "lam_wrong")]
                md.append(f"| {rule} | " + " | ".join(f"{_f4(R(cond, var, rule, sp, 'lam').get('mean'))} / "
                                                        f"{_f4(R(cond, var, rule, sp, 'lam_fired').get('mean'))}"
                                                        for sp in SPLITS)
                          + " | " + " | ".join(_ci(x, nexp) + (f" ({res_n(cond, var, rule, q)} q.)" if x else "")
                                               for x, q in zip(rw, ("lam_right", "lam_wrong"))) + " |")
        if mixr:
            md.append("\n### lambda by n (0 where rec does not fire): all / sim / nosim queries\n")
            md.append("| rule | " + " | ".join(f"n = {n}" for n in range(1, H + 1)) + " |")
            md.append("|---|" + "---|" * H)
            for rule in mixr:
                md.append(f"| {rule} | " + " | ".join(" / ".join(_f4(R(cond, var, rule, sp, f"lam_n{n}").get("mean"))
                                                                for sp in ("all", "sim", "nosim"))
                                                       for n in range(1, H + 1)) + " |")
        ar = [r for r in rules if R(cond, var, r, "all", "acc_b0")]
        if ar:
            lab = [f"<= {bins[0]}"] + [f"{lo}-{hi}" for lo, hi in zip(bins[:-1], bins[1:])] + [f"> {bins[-1]}"]
            md.append(f"\n### Accepted share of the candidates by true distance (before the cap; evaluation only), "
                      f"n = 1..{nmax}: all / nosim queries\n")
            md.append("| rule | " + " | ".join(lab) + " |")
            md.append("|---|" + "---|" * len(lab))
            for rule in ar:
                md.append(f"| {rule} | " + " | ".join(" / ".join(_f4(R(cond, var, rule, sp, f"acc_b{j}").get("mean"))
                                                                for sp in ("all", "nosim"))
                                                       for j in range(len(lab))) + " |")
        pr = [r for r in rules if R(cond, var, r, "all", "pred_rho")]
        if pr:
            md.append(f"\n### pred diagnostic (all queries, n = 1..{nmax}): wide v_a favoured?\n")
            md.append("| rule | rho(v_a, S) | top-1 unchanged at median v | Jaccard of retained sets | "
                      "Svar top - median | Sfit top - median |")
            md.append("|---|---|---|---|---|---|")
            for rule in pr:
                md.append(f"| {rule} | " + " | ".join(_ci(R(cond, var, rule, "all", q), nexp) for q in
                                                        ("pred_rho", "pred_top1_same", "pred_jaccard", "pred_dSvar",
                                                         "pred_dSfit")) + " |")
        md.append(f"\nQueries (all seeds and phases, n <= {nmax}): nosim {sum(1 for s in g['seeds'].values() for q in s if q['n'] <= nmax and q['dtrue_all'] > DSIM)}, "
                  f"rev {sum(1 for s in g['seeds'].values() for q in s if q['n'] <= nmax and q['visit'] == 'rev')}, "
                  f"all {sum(1 for s in g['seeds'].values() for q in s if q['n'] <= nmax)}.")

    def wcsv(path: Path, rr: List[dict]) -> None:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0]))
            w.writeheader()
            for r in rr:
                w.writerow({k: (f"{v:.6f}" if isinstance(v, float) and math.isfinite(v) else "" if isinstance(v, float)
                                else v) for k, v in r.items()})

    if not rows:
        _fail("no queries")
    wcsv(out / "summary.csv", rows)
    wcsv(out / "seeds.csv", srows)
    (out / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"summarize_v45: {len(groups)} (condition, variant), {len(rules)} rules; wrote {out / 'tables.md'}, "
          f"{out / 'summary.csv'}, {out / 'seeds.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
