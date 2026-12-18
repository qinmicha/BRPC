"""Summary of the v4.5 borrow rules on the PlantSim streams (calib/recall/dim_borrow.py; workdoc "v4.5 borrow rules
(PlantSim)").  Run from the repository root:

    python -m calib.recall.dim_borrow_summarize --dir figs/recall/s02/v4.5/real --seeds 1020 1021 1022 \
        --out figs/recall/s02/v4.5/real/summary.md

Reads the records of the folder that carry the borrow rules.  Checks first: completeness against <folder>/jobs.txt
with dim_summarize.check_jobs (every job's JSON; version, seed, stream, rows per batch, label, M, M_query, scale and
variants of every record), plus the borrow version, the rule list and the horizon of every record against its job;
records load() discards are listed.  A stream with a failed check is INCOMPLETE: means only, no interval.
Per stream (label; [B20] = 20 rows per batch) and rule, per seed the mean over the queries, then over seeds:
  theta MAE in minutes at revisits and first visits (n <= 3; and n = 4..6, where the rules with lambda are the point),
  rule - original, rule - flat, rule - carry (paired per query); a rule that does not fire counts with flat;
  mismatch: share fired at first visits (no same-regime candidate exists) and, the mismatch rate proper, share fired
  at the queries without a truly similar window (nosim: the nearest candidate window's true-curve distance above eps =
  0.45; evaluation only, dim_borrow module text; some PlantSim levels have true curves within eps of each other, so a
  first visit can have a truly similar window), share fired at the queries with one (sim), and at revisits the weight
  of the retained set on other regimes (1 - wtrue, over the fired queries; for the rules with lambda also
  lambda (1 - wtrue), the weight the estimate gives to other regimes' history); the accepted share of the candidates
  by true-curve distance bin (per seed the sum of the accepted over the sum of the candidates of the bin, over the
  queries where the rule has an acceptance set; then the mean over seeds; all queries and nosim queries); lambda by n;
  the pred and pred-chi diagnostics (with the queries where pred-chi:L and pred-chi:L:sig coincide because the fuser's
  s2 equals sigma_fit^2 at every aligned batch, and the share where their decisions differ); the ugate acceptance.
Intervals: plant0 (drift example) and plant1 (non-recurring control) are fixed data, the seeds change only the
particle noise: means over seeds, no interval.  plant1-replay: paired 95% t interval over the seeds = over replay
orders of the same rows (SEMI-SYNTHETIC).  Negative differences = the rule has the smaller error.  Everything here is
a screen (few seeds, no multiplicity adjustment): DESCRIPTIVE.
"""
from __future__ import annotations

import argparse
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import dim_summarize as DS
from .dim_borrow import ALL_RULES, BORROW_VERSION, expand, has_lambda

REFS = ("original", "flat", "carry")
NSETS = (("n<=3", (1, 2, 3)), ("n=4..6", (4, 5, 6)))


def _arr(x):
    return np.array([np.nan if v is None else float(v) for v in x], float)


def borrow_mismatch(r, opt) -> list:
    """Borrow-specific differences between a record and its job."""
    msg = []
    b = r.get("borrow")
    if not isinstance(b, dict):
        return ["no borrow rules in the record"]
    if b.get("version") != BORROW_VERSION:
        msg.append(f"borrow version {b.get('version')!r} vs {BORROW_VERSION!r}")
    want = expand(opt.get("borrow") or [])
    if list(b.get("rules", [])) != want:
        msg.append(f"rules {b.get('rules')} vs job {want}")
    hz = int(DS._o(opt, "horizon", 3))
    if int(r.get("horizon", -1)) != hz:
        msg.append(f"horizon {r.get('horizon')} vs job {hz}")
    return msg


def check_borrow_jobs(dirs, seeds):
    """dim_summarize.check_jobs plus the borrow checks; (lines, bad labels)."""
    lines, expected, bad = DS.check_jobs(dirs, seeds)
    lines = list(lines or ["- no jobs.txt: completeness not checked"])
    for d in dirs:
        jf = Path(d) / "jobs.txt"
        if not jf.exists():
            continue
        for line in jf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            name, opt = DS._job_args(line)
            if seeds and not {int(v) for v in opt.get("seeds", [])} & set(seeds):
                continue
            f = Path(d) / f"{name}.json"
            if not f.exists() or f.stat().st_size == 0:
                continue
            try:
                import json
                obj = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                continue
            msg = sorted({m for r in obj.get("records", [obj]) for m in borrow_mismatch(r, opt)})
            if msg:
                lab = DS.job_label(opt)
                bad[lab].append(f"BORROW {name}: " + "; ".join(msg))
                lines.append(f"  - BORROW {name}: " + "; ".join(msg))
    return lines, expected, bad


def per_seed_arrays(rec, v):
    """Query arrays of one record for variant v: visit, n, nosim (no truly similar window; None in a record without
    the truth diagnostics), rule MAE (flat where not fired), fired, lambda, wtrue, estimates, and the reference
    sources."""
    Q = rec["queries"]
    out = dict(visit=np.array(Q["visit"]), n=_arr(Q["n"]), n_same=_arr(Q["n_same"]))
    tr = rec["borrow"].get("truth")
    out["nosim"] = (np.array(tr["dtrue_all"], float) > float(rec["borrow"].get("dsim", 0.45))
                    if tr and len(tr.get("dtrue_all", [])) == len(out["visit"]) else None)
    res = rec["res"][v]
    flat = _arr(res["flat"]["mae"])
    out["src"] = {}
    for p in ("flat", "carry", "distance"):
        if p in res:
            e = _arr(res[p]["mae"])
            out["src"][p] = np.where(np.isfinite(e), e, flat)
    br = rec["borrow"]["res"][v]
    out["rule"] = {}
    for rl, d in br.items():
        if not isinstance(d, dict):
            continue
        out["rule"][rl] = dict(mae=_arr(d["mae"]), fired=np.array(d["fired"], bool), lam=_arr(d["lam"]),
                               wtrue=_arr(d["wtrue"]), k=_arr(d["k"]), est=np.array(d["est"], float))
    return out


def _m(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if x.size else float("nan")


def f4(v):
    return "-" if v is None or not np.isfinite(v) else f"{v:.4f}"


def cell(vals, interval: bool) -> str:
    vals = np.asarray(vals, float)
    m = _m(vals)
    if not interval:
        return f4(m)
    lo, hi = DS.tint(vals)
    return f"{f4(m)} [{f4(lo)}, {f4(hi)}]" if np.isfinite(lo) else f4(m)


def summarize(recs, seeds, dirs) -> str:
    out = ["# v4.5 borrow rules: PlantSim streams", "",
           "theta MAE in minutes per query (a rule that does not fire counts with flat); per seed the mean over the "
           "queries, then the mean over seeds.  Negative differences = the rule has the smaller error.  plant0 and "
           "plant1 are fixed data (seeds = particle noise only): means, no interval.  plant1-replay (SEMI-SYNTHETIC): "
           "[95% t interval over the replay orders of the same rows] (one order per seed).  "
           f"{len(seeds)} seeds, a screen: everything here is DESCRIPTIVE.", "", "## checks", ""]
    lines, expected, bad = check_borrow_jobs(dirs, seeds)
    out += lines
    groups = defaultdict(lambda: defaultdict(list))
    for r in recs:
        if "borrow" in r:
            groups[r["label"]][int(r["seed"])].append(r)
    incomplete = {}
    for lab in sorted(set(groups) | set(expected)):
        have = {s for s in groups.get(lab, {})}
        want = set(seeds or []) | {s for s, _ in expected.get(lab, set())}
        why = []
        if bad.get(lab):
            why.append("failed job check")
        if want - have:
            why.append("missing seeds " + " ".join(map(str, sorted(want - have))))
        dup = [s for s, rs in groups.get(lab, {}).items() if len(rs) > 1]
        if dup:
            why.append("duplicate seeds " + " ".join(map(str, dup)))
        if why:
            incomplete[lab] = "; ".join(why)
            out.append(f"- INCOMPLETE {DS.md(lab)}: {'; '.join(why)} -> means only, no interval")
    if not incomplete:
        out.append("- every stream complete")
    for lab in sorted(groups):
        recs_l = [rs[0] for s, rs in sorted(groups[lab].items())]
        out += stream_section(lab, recs_l, interval=(DS.base_name(lab) == DS.REPLAY and lab not in incomplete),
                              incomplete=lab in incomplete)
    return "\n".join(out) + "\n"


def stream_section(lab, recs, interval: bool, incomplete: bool) -> list:
    r0 = recs[0]
    v_names = [v["name"] for v in r0["variants"]]
    rules = list(r0["borrow"]["rules"])
    seeds = [int(r["seed"]) for r in recs]
    out = ["", f"## {DS.md(lab)} ({DS.ROLE.get(DS.base_name(lab), '')}; rows per batch {r0.get('case', {}).get('batch')}; "
                f"seeds {' '.join(map(str, seeds))}" + ("; INCOMPLETE: no interval" if incomplete else "") + ")", ""]
    Q = r0["queries"]
    vis, nn = np.array(Q["visit"]), np.array(Q["n"])
    segs = r0.get("n_segments")
    out.append(f"{segs} segments, {r0['T']} batches; queries per seed: " + ", ".join(
        f"{s} n<=3 {int(((vis == s) & (nn <= 3)).sum())}, n=4..6 {int(((vis == s) & (nn >= 4)).sum())}"
        for s in ("rev", "first")) + f"; seconds per stream (all rules) {_m([r['seconds']['total'] for r in recs]):.1f} "
        f"(borrow rules {_m([r['borrow']['seconds'] for r in recs]):.1f})")
    tr = r0["borrow"].get("truth")
    if tr and len(tr.get("dtrue_all", [])) == len(vis):
        ns_ = np.array(tr["dtrue_all"], float) > float(r0["borrow"].get("dsim", 0.45))
        out.append("Queries without a truly similar window (nosim; true-curve distance of the nearest candidate window > "
                   f"eps, evaluation only): first visits {int((ns_ & (vis == 'first')).sum())} of "
                   f"{int((vis == 'first').sum())}, revisits {int((ns_ & (vis == 'rev')).sum())} of "
                   f"{int((vis == 'rev').sum())} (the first seed's record; the same stream for every seed except replay).")
    for v in v_names:
        A = [per_seed_arrays(r, v) for r in recs]
        for nlab, ns in NSETS:
            rows = []
            for rl in rules:
                if nlab != "n<=3" and not (has_lambda(rl) or rl == "original"):
                    continue
                row = [DS.md(rl)]
                for visit in ("rev", "first"):
                    sel = [(a["visit"] == visit) & np.isin(a["n"], ns) for a in A]
                    if not any(s.any() for s in sel):
                        row += ["-"] * 4
                        continue
                    row.append(cell([_m(a["rule"][rl]["mae"][s]) for a, s in zip(A, sel)], interval))
                    for ref in REFS:
                        if ref == "original":
                            vals = [_m(a["rule"][rl]["mae"][s] - a["rule"]["original"]["mae"][s]) if "original" in a["rule"]
                                    else float("nan") for a, s in zip(A, sel)]
                        else:
                            vals = [_m(a["rule"][rl]["mae"][s] - a["src"][ref][s]) if ref in a["src"] else float("nan")
                                    for a, s in zip(A, sel)]
                        row.append(cell(vals, interval and not (ref == rl == "original")))   # original - original = 0
                rows.append(row)
            if not rows:
                continue
            out += ["", f"### {DS.md(v)}, {nlab}: theta MAE (min) and differences", "",
                    "| rule | rev MAE | rev - original | rev - flat | rev - carry | first MAE | first - original | first - flat | first - carry |",
                    "|---|---|---|---|---|---|---|---|---|"]
            out += ["| " + " | ".join(r) + " |" for r in rows]
            ref_row = ["flat (reference)"]
            for visit in ("rev", "first"):
                sel = [(a["visit"] == visit) & np.isin(a["n"], ns) for a in A]
                ref_row += [cell([_m(a["src"]["flat"][s]) for a, s in zip(A, sel)], interval), "", "", ""]
            out.append("| " + " | ".join(ref_row) + " |")
            if "carry" in A[0]["src"]:
                c_row = ["carry (reference)"]
                for visit in ("rev", "first"):
                    sel = [(a["visit"] == visit) & np.isin(a["n"], ns) for a in A]
                    c_row += [cell([_m(a["src"]["carry"][s]) for a, s in zip(A, sel)], interval), "", "", ""]
                out.append("| " + " | ".join(c_row) + " |")
        out += ["", f"### {DS.md(v)}: mismatch, retained set, lambda (all n)", "",
                "| rule | fired at first visits | fired without a truly similar window (mismatch rate) | fired with one "
                "| fired at revisits | other-regime weight at revisits (1 - wtrue) | "
                "lambda (1 - wtrue) at revisits | retained k (fired) |",
                "|---|---|---|---|---|---|---|---|"]
        has_truth = all(a["nosim"] is not None for a in A)
        for rl in rules:
            f_first = cell([_m(a["rule"][rl]["fired"][a["visit"] == "first"]) for a in A], False)
            f_ns = cell([_m(a["rule"][rl]["fired"][a["nosim"]]) for a in A], False) if has_truth else "-"
            f_si = cell([_m(a["rule"][rl]["fired"][~a["nosim"]]) for a in A], False) if has_truth else "-"
            f_rev = cell([_m(a["rule"][rl]["fired"][a["visit"] == "rev"]) for a in A], False)
            ow = cell([_m(1.0 - a["rule"][rl]["wtrue"][(a["visit"] == "rev") & a["rule"][rl]["fired"]]) for a in A], False)
            lw = (cell([_m(a["rule"][rl]["lam"][(a["visit"] == "rev") & a["rule"][rl]["fired"]]
                           * (1.0 - a["rule"][rl]["wtrue"][(a["visit"] == "rev") & a["rule"][rl]["fired"]])) for a in A], False)
                  if has_lambda(rl) else "-")
            kk = cell([_m(a["rule"][rl]["k"][a["rule"][rl]["fired"]]) for a in A], False)
            out.append(f"| {DS.md(rl)} | {f_first} | {f_ns} | {f_si} | {f_rev} | {ow} | {lw} | {kk} |")
        lam_rules = [rl for rl in rules if has_lambda(rl)]
        if lam_rules:
            out += ["", f"### {DS.md(v)}: lambda after batch t by n (mean over the queries where rec fires)", "",
                    "| rule | visit | " + " | ".join(f"n={k}" for k in range(1, 7)) + " |",
                    "|---|---|" + "---|" * 6]
            for rl in lam_rules:
                for visit in ("rev", "first"):
                    cells = []
                    for k in range(1, 7):
                        vals = [_m(a["rule"][rl]["lam"][(a["visit"] == visit) & (a["n"] == k) & a["rule"][rl]["fired"]])
                                for a in A]
                        cells.append(f4(_m(vals)))
                    out.append(f"| {DS.md(rl)} | {visit} | " + " | ".join(cells) + " |")
            out += ["", f"### {DS.md(v)}: lambda where rec fires, by the retained set (truth: wtrue >= 0.5 right, < 0.5 "
                    "wrong; all n)", "", "| rule | right | wrong | queries right / wrong (per seed) |", "|---|---|---|---|"]
            for rl in lam_rules:
                rr, ww, nr, nw = [], [], [], []
                for a in A:
                    f = a["rule"][rl]["fired"]
                    wt, lm = a["rule"][rl]["wtrue"], a["rule"][rl]["lam"]
                    rr.append(_m(lm[f & (wt >= 0.5)])); ww.append(_m(lm[f & (wt < 0.5)]))
                    nr.append(int((f & (wt >= 0.5)).sum())); nw.append(int((f & (wt < 0.5)).sum()))
                out.append(f"| {DS.md(rl)} | {f4(_m(rr))} | {f4(_m(ww))} | {_m(nr):.1f} / {_m(nw):.1f} |")
        out += acc_section(recs, v, A) + pred_section(recs, v) + chi_section(recs, v, A) + ugate_section(recs, v)
    return out


def acc_section(recs, v, A) -> list:
    """Accepted share of the candidates by true-curve distance bin (evaluation only)."""
    ab = [r["borrow"].get("acc_bins", {}).get(v) for r in recs]
    tb = [r["borrow"].get("truth", {}).get("dtrue_bins") for r in recs]
    if not all(ab) or not all(tb):
        return []
    edges = list(recs[0]["borrow"].get("borrow_dtrue_bins", []))
    labs = [f"<= {edges[0]}"] + [f"{a}-{b}" for a, b in zip(edges, edges[1:])] + [f"> {edges[-1]}"]
    out = ["", f"### {DS.md(v)}: accepted share of the candidates by true-curve distance (all n; before the cap of 32)", "",
           "| rule | queries | " + " | ".join(labs) + " |", "|---|---|" + "---|" * len(labs)]
    for rl in ab[0]:
        for split in ("all", "nosim"):
            vals = []
            for a, acc, tot in zip(A, ab, tb):
                m = np.ones(len(tot), bool) if split == "all" else a["nosim"]
                ok = [i for i in range(len(tot)) if m[i] and acc[rl][i] is not None]
                if not ok:
                    vals.append(np.full(len(labs), np.nan))
                    continue
                sa = np.sum([acc[rl][i] for i in ok], 0).astype(float)
                st = np.sum([tot[i] for i in ok], 0).astype(float)
                with np.errstate(invalid="ignore", divide="ignore"):
                    vals.append(np.where(st > 0, sa / st, np.nan))
            V = np.array(vals)
            out.append(f"| {DS.md(rl)} | {split} | " + " | ".join(f4(_m(V[:, j])) for j in range(len(labs))) + " |")
    cnt = np.sum([np.sum(t, 0) for t in tb], 0)
    out.append("Candidates per bin (summed over the queries and seeds): " + ", ".join(f"{l}: {int(c)}" for l, c in zip(labs, cnt))
               + ".  accum-pool:K counts only its queries with n >= K.")
    return out


def chi_section(recs, v, A) -> list:
    """pred-chi diagnostic per rule and visit, and where pred-chi:L and pred-chi:L:sig coincide or differ."""
    cds = [r["borrow"].get("chi_diag", {}).get(v) for r in recs]
    if not all(cds) or not cds[0]:
        return []
    out = ["", f"### {DS.md(v)}: pred-chi diagnostic (all queries)", "",
           "| rule | visit | accepted | S < S0 | threshold / N_tot | z2 of the smallest S | min z2 | S0 | S min | "
           "aligned batches with s2 = sigma_fit^2 | queries with all of them (= the other variant) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for rl in cds[0]:
        for visit in ("rev", "first"):
            g = defaultdict(list)
            for r, cd in zip(recs, cds):
                sel = np.array(r["queries"]["visit"]) == visit
                if not sel.any():
                    continue
                for k, vals in cd[rl].items():
                    g[k].append(_m(_arr(vals)[sel]))
                g["all_eq"].append(_m((_arr(cd[rl]["s2_is_sig"]) == 1.0)[sel]))
            if not g:
                continue
            m = {k: _m(x) for k, x in g.items()}
            out.append(f"| {DS.md(rl)} | {visit} | {f4(m['n_acc'])} | {f4(m['n_below'])} | {f4(m['thr_pt'])} | "
                       f"{f4(m['z2_top'])} | {f4(m['z2_min'])} | {f4(m['S0'])} | {f4(m['S_min'])} | {f4(m['s2_is_sig'])} | "
                       f"{f4(m['all_eq'])} |")
    labs = list(cds[0])
    for a_ in labs:
        b_ = a_ + ":sig"
        if b_ in labs and a_ in A[0]["rule"] and b_ in A[0]["rule"]:
            df = [_m((A_["rule"][a_]["fired"] != A_["rule"][b_]["fired"])
                     | np.any(A_["rule"][a_]["est"] != A_["rule"][b_]["est"], axis=1)) for A_ in A]
            out.append(f"{a_} and {b_}: decisions or estimates differ at {f4(_m(df))} of the queries (mean over seeds); "
                       "they coincide wherever every aligned batch has the floor binding (s2 = sigma_fit^2).")
    return out


def pred_section(recs, v) -> list:
    pdg = [r["borrow"].get("pred_diag", {}).get(v) for r in recs]
    if not pdg or not all(pdg) or not any(len(p.get("S0", [])) for p in pdg):
        return []
    out = ["", f"### {DS.md(v)}: pred diagnostic (all queries; S = -mean log predictive density per point)", "",
           "| visit | retained (pred) | retained (nodelta) | S0 | S min | fit / log-var term, top | fit / log-var term, "
           "reference | rank corr S vs S with v = median | top-1 same | Jaccard retained | corr(v_a, S) | v retained / median "
           "| median v / mean s2 (density variance s2 + v) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for visit in ("rev", "first"):
        cols = defaultdict(list)
        for r, p in zip(recs, pdg):
            sel = np.array(r["queries"]["visit"]) == visit
            if not sel.any():
                continue
            for k, vals in p.items():
                cols[k].append(_m(_arr(vals)[sel]) if len(vals) == len(sel) else float("nan"))
        if not cols:
            continue
        g = {k: _m(x) for k, x in cols.items()}
        out.append(f"| {visit} | {f4(g.get('n_ret'))} | {f4(g.get('n_ret_nodelta'))} | {f4(g.get('S0'))} | {f4(g.get('Smin'))} | "
                   f"{f4(g.get('fit_top'))} / {f4(g.get('logvar_top'))} | {f4(g.get('fit_ref'))} / {f4(g.get('logvar_ref'))} | "
                   f"{f4(g.get('rank_corr_med'))} | {f4(g.get('top1_same_med'))} | {f4(g.get('jacc_med'))} | "
                   f"{f4(g.get('corr_v_S'))} | {f4(g.get('v_ret_over_med'))} | {f4(g.get('v_med'))} / {f4(g.get('s2_mean'))} |")
    out.append("corr(v_a, S) < 0 and v retained / median > 1: candidates with a wide discrepancy variance are favoured "
               "(their log-variance term is larger but the fit term smaller); a rank correlation near 1 with v = median: "
               "the ranking comes from the fit, not from v.")
    return out


def ugate_section(recs, v) -> list:
    ud = [r["borrow"].get("ugate_diag", {}).get(v) for r in recs]
    if not ud or not all(ud) or not any(len(u.get("pr_max", [])) for u in ud):
        return []
    out = ["", f"### {DS.md(v)}: ugate (Pr(D <= eps | data) from 200 posterior curve draws)", "",
           "| visit | accepted candidates | max Pr over candidates | E D^2 over draws - plug-in D^2 (median over candidates) |",
           "|---|---|---|---|"]
    for visit in ("rev", "first"):
        vals = defaultdict(list)
        for r, u in zip(recs, ud):
            sel = np.array(r["queries"]["visit"]) == visit
            for k in ("n_acc", "pr_max", "infl_med"):
                vals[k].append(_m(_arr(u[k])[sel]) if sel.any() else float("nan"))
        out.append(f"| {visit} | {f4(_m(vals['n_acc']))} | {f4(_m(vals['pr_max']))} | {f4(_m(vals['infl_med']))} |")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", nargs="+", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    disc = []
    recs = DS.load(a.dir, None, disc)
    recs = [r for r in recs if not a.seeds or int(r["seed"]) in a.seeds]
    txt = summarize(recs, a.seeds, a.dir)
    if disc:
        txt = txt.replace("## checks\n\n", "## checks\n\n- load() DISCARDS " + f"{len(disc)} record(s): "
                          + "; ".join(f"{Path(f).name} ({w})" for f, w in disc) + "\n", 1)
    nob = [r["_file"] for r in recs if "borrow" not in r]
    if nob:
        txt = txt.replace("## checks\n\n", f"## checks\n\n- {len(nob)} record(s) without borrow rules ignored: "
                          + ", ".join(Path(f).name for f in nob) + "\n", 1)
    if a.out:
        Path(a.out).write_bytes(txt.encode("utf-8"))
    sys.stdout.write(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
