"""Tables and figures for the recall experiments (P1 layout; also works on the pilot / P2 folders).

    python -m calib.recall.summarize --dir figs/recall/p1

Writes <dir>/summary/*.csv, <dir>/summary/*.png and <dir>/summary/tables.md.
All differences are paired within seed (same stream), averaged over the forecasts of the named
subset, and reported as mean over seeds with a 95% t-interval.  Phase modes are never pooled.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
from typing import Dict, List, Sequence

import numpy as np
import pandas as pd

from calib.recall.analysis import METRICS, ci95, load, subset

SRC = {"oracle": ("SR-Oracle-BRPC-F", "PS-Oracle-BRPC-F", "Oracle-BRPC-F"),
       "wcusum": ("SR-C-BRPC-F", "PS-C-BRPC-F", "C-BRPC-F"),
       "bocpd": ("SR-B-BRPC-F", "PS-B-BRPC-F", "B-BRPC-F")}
SUBSETS = ["all", "revisit", "first", "firstk", "firstk_revisit", "firstk_first", "confusable", "structured", "uniform"]
CLIP = -30.0          # floor for the tail-robust copy of the joint log score (ls_joint_clip)
ALLM = METRICS + ["ls_joint_clip"]
# heads added for P2 step 1 (continued recall after n = m, control heads without recall)
R2_HEADS = ("R2each", "R2lab", "R2orc")
CTRL_HEADS = ("ctrl", "ctrlA")
KINDS = ["undetected", "after_change", "after_false_alarm"]


def add_columns(d: pd.DataFrame, m: int) -> pd.DataFrame:
    d = d.copy()
    lag = d["n_true"] - d["n_det"]          # detected segment start minus true segment start
    d["det_kind"] = np.where(lag < 0, "undetected", np.where(lag <= 2, "after_change", "after_false_alarm"))
    d["firstm"] = (d["n_true"] >= 2) & (d["n_true"] <= m + 1)
    d["ls_joint_clip"] = d["ls_joint"].clip(lower=CLIP)
    return d


def sub(d: pd.DataFrame, name: str) -> pd.DataFrame:
    if name == "firstk_first":
        return d[d.firstk & (d.revisit == 0)]
    if name == "firstm":
        return d[d.firstm]
    if name in ("undetected", "after_change", "after_false_alarm"):
        return d[d.det_kind == name]
    if name in ("undetected_pos1", "undetected_later"):   # before detection: the change batch itself / later batches
        u = d[d.det_kind == "undetected"]
        return u[u.n_true == 1] if name == "undetected_pos1" else u[u.n_true >= 2]
    if name in ("late_revisit", "late_first"):          # positions 9 and later of the true segment
        return d[(d.n_true >= 9) & (d.revisit == (1 if name == "late_revisit" else 0))]
    if name in ("pos1_revisit", "pos1_first"):          # the first batch of a true segment (forecast made before any restart)
        return d[(d.n_true == 1) & (d.revisit == (1 if name == "pos1_revisit" else 0))]
    if name == "none_pred":
        return d[d.pred_type == "none"]
    return subset(d, name)


def seed_means(d: pd.DataFrame, methods: Sequence[str], metric: str) -> pd.DataFrame:
    x = d[d.method.isin(methods)]
    return x.groupby(["phase", "seed", "method"])[metric].mean().unstack("method")


def paired_rows(d: pd.DataFrame, a: str, b: str, metrics=ALLM, subsets=SUBSETS, extra: Dict = None) -> List[dict]:
    out = []
    for sname in subsets:
        x = sub(d, sname)
        if x.empty:
            continue
        for metric in metrics:
            w = seed_means(x, [a, b], metric)
            if a not in w or b not in w:
                continue
            w = w.dropna()
            for phase, g in w.groupby(level="phase"):
                diff = g[a] - g[b]
                mean, lo, hi, n = ci95(diff)
                out.append(dict(extra or {}, phase=phase, subset=sname, metric=metric, A=a, B=b, diff=mean, lo=lo, hi=hi,
                                n_seeds=n, A_mean=float(g[a].mean()), B_mean=float(g[b].mean()),
                                wins=int((diff > 0).sum())))
    return out


def level_rows(d: pd.DataFrame, methods: Sequence[str], metrics=ALLM, subsets=("all", "revisit", "first", "firstk")) -> List[dict]:
    out = []
    for sname in subsets:
        x = sub(d, sname)
        for metric in metrics:
            w = seed_means(x, methods, metric)
            for meth in w.columns:
                for phase, g in w[meth].dropna().groupby(level="phase"):
                    mean, lo, hi, n = ci95(g)
                    out.append(dict(phase=phase, subset=sname, metric=metric, method=meth, mean=mean, lo=lo, hi=hi, n_seeds=n))
    return out


def to_md(df, index: bool = True) -> str:
    """Small markdown table writer (pandas.to_markdown needs the optional tabulate package)."""
    if isinstance(df, pd.Series):
        df = df.to_frame()
    if index:
        df = df.reset_index()
    cols = [" / ".join(str(x) for x in c) if isinstance(c, tuple) else str(c) for c in df.columns]

    def cell(v) -> str:
        if isinstance(v, float):
            return "" if np.isnan(v) else f"{v:g}"
        return "" if v is None else str(v)

    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(cell(v) for v in row) + " |")
    return "\n".join(lines)


def fmt(mean, lo, hi, digits=3) -> str:
    return f"{mean:+.{digits}f} [{lo:+.{digits}f}, {hi:+.{digits}f}]"


def md_table(df: pd.DataFrame, index: List[str], col: str, digits=3) -> str:
    df = df.copy()
    df["cell"] = [fmt(r["diff"], r["lo"], r["hi"], digits) for _, r in df.iterrows()]
    piv = df.pivot_table(index=index, columns=col, values="cell", aggfunc="first", sort=False)
    return to_md(piv)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--no_fig", action="store_true")
    ap.add_argument("--more", nargs="*", default=[],
                    help="folders with extra heads run on the same streams (same local learners); their forecasts are "
                         "added after checking that the baseline rows they share with --dir are identical")
    a = ap.parse_args(argv)
    root = Path(a.dir)
    out = root / "summary"
    out.mkdir(parents=True, exist_ok=True)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    m = int(prof.get("tuned", {}).get("m", 4))
    d = load(str(root))
    more_note = []
    for extra in a.more:
        e = load(str(extra))
        key = ["method", "tau_source", "phase", "seed", "t"]
        both = d.merge(e, on=key, suffixes=("", "_x"))
        gap = float((both["ls_joint"] - both["ls_joint_x"]).abs().max()) if len(both) else float("nan")
        new = e[~e.method.isin(set(d.method))]
        more_note.append(f"`{Path(extra).as_posix()}`: {new.method.nunique()} added methods on {new.seed.nunique()} seeds; "
                         f"{len(both)} forecasts shared with `{root.as_posix()}` (baseline and `:off` rows), "
                         f"largest absolute difference in ls_joint on them {gap:.3g}")
        d = pd.concat([d, new], ignore_index=True)
    d = add_columns(d, m)
    retr = load(str(root), "retr")
    labs = load(str(root), "labels")
    md: List[str] = [f"# Summary tables for `{root.as_posix()}`", "",
                     f"Seeds: {d.seed.nunique()} | tuned: `{json.dumps(prof.get('tuned', {}))}` | cells: mean paired difference [95% t-interval] over seeds", ""]

    if more_note:
        md += ["Added from other folders (same streams and local learners): " + "; ".join(more_note), ""]
    alts = [al["name"] for al in prof.get("tuned", {}).get("alt", [])]
    eps_of = {"default": prof.get("tuned", {}).get("eps")}
    eps_of.update({al["name"]: al["eps"] for al in prof.get("tuned", {}).get("alt", [])})

    # ------------------------------------------------------------------ Exp 0
    rows = []
    for ts, (sr, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        if x.empty:
            continue
        rows += paired_rows(x, sr, ps, extra=dict(tau_source=ts, cmp="SR - PS restart", setting="default"))
        for al in alts:
            for suffix, lab in (("", "M0"), (":M1", "M1")):
                if f"{sr}:{al}{suffix}" in set(x.method):
                    rows += paired_rows(x, f"{sr}:{al}{suffix}", ps, subsets=["all", "revisit", "first", "firstk", "firstk_first", "confusable"],
                                        extra=dict(tau_source=ts, cmp=f"SR[{lab}] - PS restart, by setting", setting=al))
        for suffix, lab in (("", "M0"), (":M1", "M1")):
            if f"{sr}{suffix}" in set(x.method):
                rows += paired_rows(x, f"{sr}{suffix}", ps, subsets=["all", "revisit", "first", "firstk", "firstk_first", "confusable"],
                                    extra=dict(tau_source=ts, cmp=f"SR[{lab}] - PS restart, by setting", setting="default"))
        rows += paired_rows(x, f"{sr}:off", ps, subsets=["all"], extra=dict(tau_source=ts, cmp="SR(off) - PS restart"))
        pos_sub = ["pos1_revisit", "pos1_first", "firstk_revisit", "firstk_first", "late_revisit", "late_first"]
        rows += paired_rows(x, sr, ps, metrics=["ls_joint", "ls_joint_clip", "rmse_f"], subsets=pos_sub, extra=dict(tau_source=ts, cmp="by position: M0"))
        if f"{sr}:M1" in set(x.method):
            rows += paired_rows(x, f"{sr}:M1", ps, metrics=["ls_joint", "ls_joint_clip", "rmse_f"], subsets=pos_sub, extra=dict(tau_source=ts, cmp="by position: M1"))
        rows += paired_rows(x, sr, sh, extra=dict(tau_source=ts, cmp="SR - shared restart"))
        if f"{sr}:M1" in set(x.method):
            rows += paired_rows(x, f"{sr}:M1", sh, extra=dict(tau_source=ts, cmp="SR:M1 - shared restart"))
            rows += paired_rows(x, f"{sr}:M1", ps, subsets=["undetected", "after_change", "after_false_alarm"],
                                extra=dict(tau_source=ts, cmp="SR:M1 - PS restart"))
        rows += paired_rows(x, ps, sh, subsets=["all", "revisit", "first", "firstk"], extra=dict(tau_source=ts, cmp="PS - shared restart"))
        if "BRPC-F" in set(d.method):
            y = pd.concat([x, d[d.method == "BRPC-F"]])
            rows += paired_rows(y, sr, "BRPC-F", subsets=["all", "revisit", "first", "firstk"], extra=dict(tau_source=ts, cmp="SR - BRPC-F (no CPD)"))
        if True:   # with oracle tau, "undetected" is the forecast of each segment's first batch (made before the restart)
            rows += paired_rows(x, sr, ps, subsets=["undetected", "after_change", "after_false_alarm"],
                                extra=dict(tau_source=ts, cmp="SR - PS restart"))
    e0 = pd.DataFrame(rows)
    e0.to_csv(out / "exp0_paired.csv", index=False)
    lev_tails = tuple(f"BRPC-F:{v}" for v in ("M1", "nomatch:M1") + R2_HEADS + CTRL_HEADS)
    lev = pd.DataFrame(level_rows(d, [mm for mm in d.method.unique() if ":" not in mm or mm.endswith(lev_tails)]))
    lev.to_csv(out / "levels.csv", index=False)
    if not e0.empty:
        md += ["## Exp 0. SR (default: W0, M0) minus the particle-specific restart baseline, joint log score per point", ""]
        t = e0[(e0.cmp == "SR - PS restart") & (e0.metric == "ls_joint")]
        md += [md_table(t, ["tau_source", "phase"], "subset"), ""]
        for metric in ("ls_joint_clip", "ls_point", "crps", "rmse_f", "theta_err"):
            t = e0[(e0.cmp == "SR - PS restart") & (e0.metric == metric) & e0.subset.isin(["all", "revisit", "first", "firstk", "confusable"])]
            md += [f"### same comparison, {metric}", "", md_table(t, ["tau_source", "phase"], "subset", 4), ""]
        bs = e0[e0.cmp.str.contains("by setting")].copy()
        if not bs.empty and alts:
            bs["mix"] = bs.cmp.str.extract(r"\[(M\d)\]")[0]
            bs["setting"] = bs.setting.map(lambda v: f"{v} (eps={eps_of.get(v)})")
            md += ["### strictness of recall: argmax setting vs the stricter side settings (all fixed on validation seeds)", ""]
            for metric, dg in (("ls_joint", 3), ("ls_joint_clip", 3), ("theta_err", 4), ("rmse_f", 4), ("crps", 4)):
                t = bs[(bs.metric == metric) & bs.subset.isin(["all", "revisit", "first"])]
                md += [f"#### {metric}: SR minus PS restart", "", md_table(t, ["tau_source", "phase", "setting", "mix"], "subset", dg), ""]
        t = e0[e0.cmp.str.startswith("by position")].copy()
        if not t.empty:
            t["mix"] = t.cmp.str[-2:]
            for metric, dg in (("ls_joint", 2), ("ls_joint_clip", 2), ("rmse_f", 4)):
                tt = t[t.metric == metric]
                md += [f"### gain over PS restart by position in the true segment, {metric}", "",
                       "pos1 = the segment's first batch (forecast made before any learner can react); firstk = positions 2 to k+1; late = positions 9 and later.", "",
                       md_table(tt, ["tau_source", "phase", "mix"], "subset", dg), ""]
        # detected tau: where the gain comes from (forecast made before the change was detected, after a
        # restart that follows a true change, or after a false alarm)
        kinds = ["undetected", "after_change", "after_false_alarm"]
        base_m = d[d.method.isin([v[1] for v in SRC.values()])]
        share = (base_m.groupby(["tau_source", "phase", "seed"]).det_kind.value_counts(normalize=True)
                 .groupby(["tau_source", "phase", "det_kind"]).mean())
        t = e0[e0.subset.isin(kinds) & (e0.metric.isin(["ls_joint", "ls_joint_clip", "rmse_f"])) & e0.cmp.isin(["SR - PS restart", "SR:M1 - PS restart"])].copy()
        if not t.empty:
            t["col"] = t.cmp.str.replace(" - PS restart", "", regex=False).str.replace("SR:M1", "M1").str.replace("SR", "M0") + " " + t.metric
            t["cell"] = [fmt(r["diff"], r["lo"], r["hi"], 4 if r["metric"] == "rmse_f" else 2) for _, r in t.iterrows()]
            piv = t.pivot_table(index=["tau_source", "phase", "subset"], columns="col", values="cell", aggfunc="first", sort=False)
            piv = piv[[c for c in ("M0 ls_joint", "M1 ls_joint", "M0 ls_joint_clip", "M1 ls_joint_clip", "M0 rmse_f", "M1 rmse_f") if c in piv.columns]]
            piv.insert(0, "share of forecasts", [f"{share.get((a_, b_, c_), float('nan')):.3f}" for a_, b_, c_ in piv.index])
            md += ["### detected tau: gain over PS restart by detection state of the forecast", "",
                   "undetected = the true regime has changed but the local learner has not restarted yet; after_change = the current "
                   "detected segment started within 2 batches of a true change; after_false_alarm = it started later inside a true segment.", "",
                   to_md(piv), ""]
        for cmp_ in ("SR - shared restart", "SR:M1 - shared restart"):
            for metric, dg in (("ls_joint", 3), ("ls_joint_clip", 3), ("crps", 4), ("rmse_f", 4), ("theta_err", 4)):
                t = e0[(e0.cmp == cmp_) & (e0.metric == metric) & e0.subset.isin(["all", "revisit", "first", "firstk", "confusable"])]
                if not t.empty:
                    md += [f"### {cmp_} (the repository's shared-discrepancy variant with the same tau source), {metric}", "",
                           md_table(t, ["tau_source", "phase"], "subset", dg), ""]
        md += ["### other comparisons, joint log score (all forecasts)", ""]
        t = e0[(e0.metric == "ls_joint") & (e0.subset == "all") & ~e0.cmp.str.contains("by setting")]
        md += [md_table(t, ["cmp", "phase"], "tau_source"), ""]
        order = ["BRPC-F"] + [mm for ts_ in SRC for mm in (SRC[ts_][2], SRC[ts_][1], SRC[ts_][0], SRC[ts_][0] + ":M1")
                              + tuple(f"{SRC[ts_][0]}:{v}" for v in R2_HEADS + CTRL_HEADS)]
        dgs = {"ls_joint": 2, "ls_joint_clip": 2, "crps": 4, "rmse_f": 4, "theta_err": 3}
        for phase in ("reset", "random"):
            t = lev[(lev.subset == "all") & (lev.phase == phase)]
            if t.empty:
                continue
            piv = t.pivot_table(index="method", columns="metric", values="mean", aggfunc="first")
            piv = piv.reindex([mm for mm in order if mm in piv.index])[list(dgs)]
            for c, dg in dgs.items():
                piv[c] = [f"{v:.{dg}f}" for v in piv[c]]
            md += [f"### levels by method, phase {phase} (all forecasts; mean over seeds)", "", to_md(piv), ""]
        for metric, dg in (("ls_joint", 3), ("ls_joint_clip", 3), ("crps", 4), ("rmse_f", 4), ("theta_err", 4)):
            md += [f"### levels, {metric} (all forecasts; mean over seeds [95% t-interval])", ""]
            t = lev[(lev.metric == metric) & (lev.subset == "all")].copy()
            t["cell"] = [f"{r['mean']:.{dg}f} [{r['lo']:.{dg}f}, {r['hi']:.{dg}f}]" for _, r in t.iterrows()]
            md += [to_md(t.pivot_table(index="method", columns="phase", values="cell", aggfunc="first")), ""]

    # ------------------------------------------------------------------ score distribution (tail check)
    rows = []
    for ts, (sr, ps, sh) in SRC.items():
        for meth in (sh, ps, sr, f"{sr}:M1"):
            x = d[(d.tau_source == ts) & (d.method == meth)]
            for phase, g in x.groupby("phase"):
                v = g.ls_joint.values
                q = np.quantile(v, [0.01, 0.1, 0.5, 0.9])
                rows.append(dict(tau_source=ts, phase=phase, method=meth, mean=v.mean(), q01=q[0], q10=q[1], median=q[2], q90=q[3],
                                 share_below_clip=float((v < CLIP).mean()),
                                 share_of_total_from_worst_1pct=float(np.sort(v)[: max(1, len(v) // 100)].sum() / v.sum())))
    dist = pd.DataFrame(rows)
    dist.to_csv(out / "score_distribution.csv", index=False)
    if not dist.empty:
        md += [f"## Distribution of the per-forecast joint log score per point (pooled over seeds; clip floor {CLIP:g})", "",
               to_md(dist.round(3), index=False), ""]

    # ------------------------------------------------------------------ Exp 2
    rows = []
    for ts, (sr, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        for v in ("M1", "M1T", "M2"):
            if f"{sr}:{v}" not in set(x.method):
                continue
            rows += paired_rows(x, f"{sr}:{v}", sr, extra=dict(tau_source=ts, variant=v, cmp="mix - M0"))
            rows += paired_rows(x, f"{sr}:{v}", ps, extra=dict(tau_source=ts, variant=v, cmp="mix - PS restart"))
    e2 = pd.DataFrame(rows)
    e2.to_csv(out / "exp2_paired.csv", index=False)
    if not e2.empty:
        md += ["## Exp 2. Soft mixture: variant minus hard decision (M0), joint log score per point", ""]
        t = e2[(e2.cmp == "mix - M0") & (e2.metric == "ls_joint") & e2.subset.isin(["all", "revisit", "first", "firstk_first", "confusable"])]
        md += [md_table(t, ["tau_source", "phase", "variant"], "subset"), ""]
        md += ["### variant minus the particle-specific restart baseline", ""]
        t = e2[(e2.cmp == "mix - PS restart") & (e2.metric == "ls_joint") & e2.subset.isin(["all", "revisit", "first", "firstk_first", "confusable"])]
        md += [md_table(t, ["tau_source", "phase", "variant"], "subset"), ""]
        for metric in ("ls_joint_clip", "crps", "rmse_f", "theta_err"):
            t = e2[(e2.cmp == "mix - PS restart") & (e2.metric == metric) & e2.subset.isin(["all", "revisit", "first"])]
            md += [f"### variant minus PS restart, {metric}", "", md_table(t, ["tau_source", "phase", "variant"], "subset", 4), ""]

    # ------------------------------------------------------------------ Exp 1 (reduced)
    rows = []
    e1_subsets = ["all", "firstm", "structured", "uniform", "revisit", "first"]
    for ts, (sr, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        for v in ("W1", "W3est", "W3oracle"):
            if f"{sr}:{v}" not in set(x.method):
                continue
            rows += paired_rows(x, f"{sr}:{v}", sr, metrics=["ls_joint", "rmse_f", "theta_err"], subsets=e1_subsets,
                                extra=dict(tau_source=ts, variant=v, cmp="variant - W0"))
            for pt in ("structured", "uniform"):
                xx = x[(x.pred_type == pt)]
                rows += paired_rows(xx, f"{sr}:{v}", sr, metrics=["ls_joint"], subsets=["firstm", "revisit"],
                                    extra=dict(tau_source=ts, variant=v, cmp=f"variant - W0 | after {pt} source"))
    e1 = pd.DataFrame(rows)
    e1.to_csv(out / "exp1_paired.csv", index=False)
    if not e1.empty:
        md += ["## Exp 1 (reduced). Variant minus W0, joint log score per point", ""]
        t = e1[(e1.cmp == "variant - W0") & (e1.metric == "ls_joint")]
        md += [md_table(t, ["tau_source", "phase", "variant"], "subset"), ""]
        t = e1[e1.cmp.str.contains("after") & (e1.metric == "ls_joint")].copy()
        t["col"] = t.cmp.str.replace("variant - W0 | ", "", regex=False) + ", " + t.subset
        md += ["### by predecessor type (first m forecasts after the change; revisits)", "", md_table(t, ["tau_source", "phase", "variant"], "col"), ""]

    r2ev = pd.DataFrame()
    if not retr.empty and "event" in retr.columns:        # rows written by the continued search (R2) are summarised separately
        r2ev = retr[retr.event == "r2"].copy()
        retr = retr[retr.event.isna()]
    # ------------------------------------------------------------------ W1 against W0 by detection state
    rows = []
    for ts, (sr, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        for name, a_, b_ in (("W1 - W0 (hard decision)", f"{sr}:W1", sr), ("W1 - W0 (M1 mixture)", f"{sr}:W1:M1", f"{sr}:M1")):
            if a_ in set(x.method) and b_ in set(x.method):
                rows += paired_rows(x, a_, b_, metrics=["ls_joint", "ls_joint_clip", "rmse_f"], subsets=["all"] + KINDS,
                                    extra=dict(tau_source=ts, cmp=name))
    w1 = pd.DataFrame(rows)
    w1.to_csv(out / "w1_by_detection_state.csv", index=False)
    if not w1.empty:
        md += ["## W1 minus W0 by detection state of the forecast", "",
               "undetected = the true regime has changed but the local learner has not restarted yet; after_change = the current "
               "detected segment started within 2 batches of a true change; after_false_alarm = it started later inside a true segment. "
               "With oracle tau every restart is a true change.", ""]
        for metric, dg in (("ls_joint", 3), ("ls_joint_clip", 3), ("rmse_f", 4)):
            t = w1[w1.metric == metric]
            md += [f"### W1 minus W0, {metric}", "", md_table(t, ["tau_source", "phase", "cmp"], "subset", dg), ""]

    # ------------------------------------------------------------------ P2 step 1: continued recall and control heads
    rows = []
    s1_sub = ["all", "revisit", "first", "firstk", "late_revisit", "late_first", "undetected_pos1", "undetected_later"] + KINDS
    for ts, (sr0, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        have = set(x.method)
        for setting in ["default"] + alts:
            sr = sr0 if setting == "default" else f"{sr0}:{setting}"
            if not any(f"{sr}:{v}" in have for v in R2_HEADS + CTRL_HEADS):
                continue
            pairs = [("M0 - PS", sr, ps), ("M1 - PS", f"{sr}:M1", ps), ("M1 - M0", f"{sr}:M1", sr)]
            for v in R2_HEADS:
                pairs += [(f"{v} - PS", f"{sr}:{v}", ps), (f"{v} - M1", f"{sr}:{v}", f"{sr}:M1")]
            for v in CTRL_HEADS:
                pairs += [(f"{v} - PS", f"{sr}:{v}", ps), (f"M1 - {v}", f"{sr}:M1", f"{sr}:{v}")]
            for name, a_, b_ in pairs:
                if a_ in have and b_ in have:
                    rows += paired_rows(x, a_, b_, subsets=s1_sub, extra=dict(tau_source=ts, cmp=name, setting=setting))
    s1 = pd.DataFrame(rows)
    s1.to_csv(out / "step1_paired.csv", index=False)
    if not s1.empty:
        vs_ps = ["M0 - PS", "M1 - PS"] + [f"{v} - PS" for v in R2_HEADS + CTRL_HEADS]
        iso = [f"{v} - M1" for v in R2_HEADS] + [f"M1 - {v}" for v in CTRL_HEADS]
        md += ["## Step 1. Restart baseline, recall for n <= m, continued recall and the control heads", "",
               "PS = the particle-specific restart baseline (no recall). M0 = recall for n <= m with the hard decision; M1 = the same "
               "recalled learner in the M1 mixture with the local learner (R1). R2each / R2lab / R2orc = M1 plus continued recall after "
               "n = m (a new recalled expert at every batch with a match / only for an estimated regime label not yet in the mixture / "
               "the same with true labels). ctrl / ctrlA = the M1 mixture of the local learner with a second restart learner and no "
               "recall (entering when the recalled learner would / always on).", ""]
        base_m = d[d.method.isin([v[1] for v in SRC.values()])]
        share = (base_m.groupby(["tau_source", "phase", "seed"]).det_kind.value_counts(normalize=True)
                 .groupby(["tau_source", "phase", "det_kind"]).mean())
        for setting in ["default"] + alts:
            ss = s1[s1.setting == setting]
            if ss.empty:
                continue
            tag = f"setting {setting} (eps={eps_of.get(setting)})"
            for metric, dg in (("ls_joint", 3), ("crps", 4), ("rmse_f", 4), ("theta_err", 4)):
                t = ss[(ss.metric == metric) & (ss.subset == "all")]
                md += [f"### step 1, {tag}: against the restart baseline, {metric} (all forecasts)", "",
                       md_table(t[t.cmp.isin(vs_ps)], ["tau_source", "phase"], "cmp", dg), "",
                       f"### step 1, {tag}: what continued recall adds and what recall adds over averaging, {metric} (all forecasts)", "",
                       md_table(t[t.cmp.isin(iso)], ["tau_source", "phase"], "cmp", dg), ""]
            for metric, dg in (("ls_joint", 3), ("rmse_f", 4), ("theta_err", 4)):
                t = ss[(ss.metric == metric) & ss.cmp.isin(iso + ["M1 - PS", "ctrl - PS"]) & ss.subset.isin(["revisit", "first", "firstk", "late_revisit", "late_first"])]
                md += [f"### step 1, {tag}: by subset, {metric}", "", md_table(t, ["tau_source", "phase", "cmp"], "subset", dg), ""]
            for metric, dg in (("ls_joint", 3), ("rmse_f", 4)):
                t = ss[(ss.metric == metric) & ss.subset.isin(KINDS) & ss.cmp.isin(["M0 - PS", "M1 - PS", "R2each - M1", "R2lab - M1", "M1 - ctrl", "ctrl - PS"])].copy()
                t["cell"] = [fmt(r["diff"], r["lo"], r["hi"], dg) for _, r in t.iterrows()]
                piv = t.pivot_table(index=["tau_source", "phase", "subset"], columns="cmp", values="cell", aggfunc="first", sort=False)
                piv.insert(0, "share of forecasts", [f"{share.get((a_, b_, c_), float('nan')):.3f}" for a_, b_, c_ in piv.index])
                md += [f"### step 1, {tag}: by detection state of the forecast, {metric}", "", to_md(piv), ""]
            und = base_m[base_m.det_kind == "undetected"]
            sh_u = (und.assign(pos1=und.n_true == 1).groupby(["tau_source", "phase", "seed"]).pos1.mean().groupby(["tau_source", "phase"]).mean())
            for metric, dg in (("ls_joint", 3), ("rmse_f", 4)):
                t = ss[(ss.metric == metric) & ss.subset.isin(["undetected_pos1", "undetected_later"])
                       & ss.cmp.isin(["M1 - PS", "R2each - M1", "R2lab - M1", "R2orc - M1", "M1 - ctrl"])].copy()
                if t.empty:
                    continue
                t["cell"] = [fmt(r["diff"], r["lo"], r["hi"], dg) for _, r in t.iterrows()]
                piv = t.pivot_table(index=["tau_source", "phase", "subset"], columns="cmp", values="cell", aggfunc="first", sort=False)
                piv.insert(0, "share of undetected forecasts", [f"{(sh_u.get((a_, b_), float('nan')) if c_ == 'undetected_pos1' else 1 - sh_u.get((a_, b_), float('nan'))):.3f}"
                                                                 for a_, b_, c_ in piv.index])
                md += [f"### step 1, {tag}: forecasts before detection, the change batch against later batches, {metric}", "",
                       "undetected_pos1 = the forecast of the first batch of a new true regime (nothing from it has been seen); "
                       "undetected_later = later batches of the new regime, still before the restart.", "", to_md(piv), ""]
    # ------------------------------------------------------------------ P2 step 1 control: history pool without matching
    rows = []
    nm_sub = ["all", "revisit", "first", "firstk", "late_revisit", "late_first"] + KINDS
    for ts, (sr0, ps, sh) in SRC.items():
        x = d[d.tau_source == ts]
        have = set(x.method)
        if f"{sr0}:nomatch:M1" not in have:
            continue
        pairs = [("nomatch (hard decision) - PS", f"{sr0}:nomatch", ps), ("nomatch:M1 - PS", f"{sr0}:nomatch:M1", ps),
                 ("M1 - PS", f"{sr0}:M1", ps), ("M1 - nomatch:M1", f"{sr0}:M1", f"{sr0}:nomatch:M1")]
        for al in alts:
            pairs += [(f"{al}:M1 - PS", f"{sr0}:{al}:M1", ps), (f"{al}:M1 - nomatch:M1", f"{sr0}:{al}:M1", f"{sr0}:nomatch:M1")]
        for name, a_, b_ in pairs:
            if a_ in have and b_ in have:
                rows += paired_rows(x, a_, b_, metrics=["ls_joint", "crps", "rmse_f", "theta_err"], subsets=nm_sub,
                                    extra=dict(tau_source=ts, cmp=name))
    nm = pd.DataFrame(rows)
    nm.to_csv(out / "nomatch_paired.csv", index=False)
    if not nm.empty:
        md += ["## Step 1 control: the M1 mixture with a history pool that uses no matching", "",
               "nomatch = the recalled learner is built for n <= m from every past entrance with equal weight (no distance threshold, "
               "no distance weighting, no cap on the pool) and then used exactly as in R1. M1 - nomatch:M1 is what matching adds over "
               "starting from the pooled history.", ""]
        for metric, dg in (("ls_joint", 3), ("crps", 4), ("rmse_f", 4), ("theta_err", 4)):
            t = nm[(nm.metric == metric) & (nm.subset == "all")]
            md += [f"### no-matching control, {metric} (all forecasts)", "", md_table(t, ["tau_source", "phase"], "cmp", dg), ""]
        for metric, dg in (("ls_joint", 3), ("rmse_f", 4)):
            t = nm[(nm.metric == metric) & nm.subset.isin(["revisit", "first", "firstk", "late_revisit", "late_first"]) & (nm.cmp != "nomatch (hard decision) - PS")]
            md += [f"### no-matching control by subset, {metric}", "", md_table(t, ["tau_source", "phase", "cmp"], "subset", dg), ""]
            t = nm[(nm.metric == metric) & nm.subset.isin(KINDS) & (nm.cmp != "nomatch (hard decision) - PS")]
            md += [f"### no-matching control by detection state of the forecast, {metric}", "", md_table(t, ["tau_source", "phase", "cmp"], "subset", dg), ""]
    if not r2ev.empty:
        r2ev["variant"] = r2ev["head"].str.split(":", n=1).str[1]
        r2ev["state"] = np.where(r2ev.seg_true_start > r2ev.tau, "change not detected yet", "inside the detected regime")
        g = r2ev.groupby(["tau_source", "phase", "variant", "seed"]).agg(
            searches=("t", "size"), Q_nonempty=("Qsize", lambda v: float((v > 0).mean())), spawns=("spawned", "sum"),
            drops=("dropped", lambda v: float((v >= 0).sum())), n_rec=("n_rec", "mean"))
        md += ["## Continued search after n = m: how often it runs, finds a match and starts a new recalled expert (per stream, mean over seeds)", "",
               to_md(g.groupby(["tau_source", "phase", "variant"]).mean().round(2)), ""]
        sp_ = r2ev[r2ev.spawned == 1]
        g = sp_.groupby(["tau_source", "phase", "variant", "state"]).agg(
            spawns=("t", "size"), top_entrance_in_true_regime=("top1_reg_ok", "mean"), weight_on_true_regime=("corr_label_w", "mean"),
            true_regime_already_in_mixture=("rep_true", "mean"), revisit=("revisit", "mean"))
        md += ["### new recalled experts by state (pooled over seeds)", "",
               "top_entrance_in_true_regime: the top-weight entrance comes from the regime the stream is in; weight_on_true_regime: "
               "retrieval weight of Q_t on that regime; true_regime_already_in_mixture: a live recalled expert already came from it.", "",
               to_md(g.round(3)), ""]
        r2ev.to_csv(out / "r2_events.csv.gz", index=False)

    # ------------------------------------------------------------------ retrieval diagnostics
    if not retr.empty:
        retr = retr.copy()
        retr["variant"] = retr["head"].str.split(":", n=1).str[1].fillna("W0")
        retr["true_change"] = (retr.tau - retr.seg_true_start).between(0, 2)
        g = retr[retr.revisit == 1].groupby(["tau_source", "phase", "variant", "n", "seed"]).agg(
            corr_w=("corr_label_w", "mean"), top1=("top1_match", "mean"), auc=("auc", "mean"), Q_nonempty=("Qsize", lambda v: float((v > 0).mean())))
        rr = g.groupby(["tau_source", "phase", "variant", "n"]).mean().reset_index()
        rr.to_csv(out / "retrieval_revisits.csv", index=False)
        g = retr[(retr.revisit == 0) & retr.true_change].groupby(["tau_source", "phase", "variant", "n", "seed"]).agg(
            Q_nonempty=("Qsize", lambda v: float((v > 0).mean())), Qsize=("Qsize", "mean"))
        fr = g.groupby(["tau_source", "phase", "variant", "n"]).mean().reset_index()
        fr.to_csv(out / "retrieval_first_visits.csv", index=False)
        md += ["## Retrieval at n = 1 (search phase), revisited segments", "",
               to_md(rr[rr.n == 1].round(3), index=False), "",
               "## False recall: share of first visits (restart within 2 batches of the true change) with a nonempty Q", "",
               to_md(fr[fr.n.isin([1, m])].round(3), index=False), ""]
        for pt in ("structured", "uniform"):
            g = retr[(retr.revisit == 1) & (retr.pred_type == pt) & (retr.n == 1)].groupby(["tau_source", "phase", "variant", "seed"]).corr_label_w.mean()
            t = g.groupby(["tau_source", "phase", "variant"]).mean().unstack("variant")
            md += [f"### correct-label weight at n = 1, revisits after a {pt} source", "", to_md(t.round(3)), ""]
    if not labs.empty:
        labs = labs.copy()
        labs["variant"] = labs["head"].str.split(":", n=1).str[1].fillna("W0")
        labs = labs[labs.variant != "off"]       # with recall off every segment gets a new label (trivially correct)
        la = labs.groupby(["tau_source", "phase", "variant", "seed"]).correct.mean().groupby(["tau_source", "phase", "variant"]).mean().unstack("variant")
        la.to_csv(out / "label_accuracy.csv")
        md += ["## Estimated-label accuracy (share of detected segments labelled consistently with their true regime)", "", to_md(la.round(3)), ""]

    # ------------------------------------------------------------------ recall usage, detection, cost
    h = d[d.method.str.startswith("SR-") & ~d.method.str.endswith(":off")]
    if not h.empty:
        use = h.groupby(["tau_source", "phase", "method"])[["recall_on", "Qsize", "qmax", "pi_rec"]].mean().round(3)
        use.to_csv(out / "recall_usage.csv")
        md += ["## Recall diagnostics (mean over forecasts)", "", to_md(use), ""]
    metas = [json.loads(Path(f).read_text()) for f in glob.glob(str(root / "meta" / "*.json"))]
    if metas:
        rows = []
        for mm in metas:
            j = mm["job"]
            det, tru = np.array(mm.get("detected_taus", []), float), np.array(mm["true_taus"], float)
            hit = [np.min(det[det >= t] - t) if (det >= t).any() else np.nan for t in tru] if det.size else [np.nan] * len(tru)
            hit = np.array(hit)
            near = np.array([np.min(np.abs(tru - x)) if tru.size else np.nan for x in det]) if det.size else np.array([])
            rows.append(dict(tau_source=j["tau_source"], local=j["local"], phase=j["phase"], seed=j["seed"], T=mm["T"],
                             n_true=len(tru), n_detected=len(det), detected_within2=float(np.mean(hit <= 2)) if len(tru) else np.nan,
                             false_alarm_share=float(np.mean(near > 2)) if det.size else np.nan,
                             wall_s=mm["wall"], local_s=mm["timing"]["local"], heads_s=mm["timing"]["heads"], n_heads=len(mm.get("heads", [])),
                             archive_mb=mm["archive_bytes"] / 2 ** 20, kb_per_checkpoint=mm["archive_bytes"] / 1024.0 / max(mm["T"], 1),
                             peak_rss_mb=mm.get("peak_rss_mb", np.nan),
                             audit_ok=mm["audit"]["n_scored"] == mm["audit"]["tag_changed"], n_scored=mm["audit"]["n_scored"]))
        mt = pd.DataFrame(rows)
        mt.to_csv(out / "runs.csv", index=False)
        det = mt.groupby(["tau_source", "local", "phase"])[["n_true", "n_detected", "detected_within2", "false_alarm_share", "wall_s", "local_s", "heads_s", "n_heads", "archive_mb", "kb_per_checkpoint", "peak_rss_mb"]].mean().round(2)
        md += ["## Detection and cost per stream (means over seeds)", "", to_md(det), "",
               f"Forecast-timing audit: {int(mt.n_scored.sum())} scored batches, state changed after scoring in every one: {bool(mt.audit_ok.all())}.", ""]

    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", out / "tables.md")
    if not a.no_fig:
        try:
            figures(d, e0, e2, out, m)
        except Exception as ex:      # figures are a convenience; never lose the tables
            print("figure step failed:", repr(ex))


def figures(d: pd.DataFrame, e0: pd.DataFrame, e2: pd.DataFrame, out: Path, m: int) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = {"oracle": "oracle τ", "wcusum": "wCUSUM τ", "bocpd": "BOCPD τ"}
    # 1. gain by position after the true change, revisits vs first visits
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.2), sharex=True)
    for j, (ts, (sr, ps, sh)) in enumerate(SRC.items()):
        for i, phase in enumerate(("reset", "random")):
            ax = axes[i, j]
            x = d[(d.tau_source == ts) & (d.phase == phase) & (d.n_true <= 14)]
            for meth, sty in ((sr, "-"), (f"{sr}:M1", "--")):
                if meth not in set(x.method):
                    continue
                for rv, colr in ((1, "C0"), (0, "C3")):
                    y = x[x.revisit == rv]
                    w = y[y.method.isin([meth, ps])].groupby(["n_true", "seed", "method"]).ls_joint.mean().unstack("method")
                    dd = (w[meth] - w[ps]).groupby(level="n_true")
                    mean = dd.mean(); se = dd.std(ddof=1) / np.sqrt(dd.count())
                    ax.plot(mean.index, mean.values, sty, color=colr, label=f"{'revisit' if rv else 'first visit'}, {'M0' if meth == sr else 'M1'}")
                    if sty == "-":
                        ax.fill_between(mean.index, (mean - 1.96 * se).values, (mean + 1.96 * se).values, color=colr, alpha=0.15)
            ax.axhline(0, color="k", lw=0.6)
            ax.set_title(f"{names[ts]}, phase {phase}", fontsize=10)
            if i == 1:
                ax.set_xlabel("position of the forecast batch in its true segment")
            if j == 0:
                ax.set_ylabel("joint log score gain over PS restart")
    axes[0, 0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(out / "gain_by_position.png", dpi=150); plt.close(fig)

    # 2. per-segment gains by predecessor type
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharey=False)
    for j, (ts, (sr, ps, sh)) in enumerate(SRC.items()):
        ax = axes[j]
        x = d[(d.tau_source == ts) & d.firstk & d.method.isin([sr, ps])]
        w = x.groupby(["phase", "seed", "seg", "pred_type", "revisit", "method"]).ls_joint.mean().unstack("method")
        w["gain"] = w[sr] - w[ps]
        w = w.reset_index()
        data, labels = [], []
        for phase in ("reset", "random"):
            for pt in ("structured", "uniform"):
                for rv in (1, 0):
                    v = w[(w.phase == phase) & (w.pred_type == pt) & (w.revisit == rv)].gain.values
                    data.append(v); labels.append(f"{phase[:3]}\n{pt[:6]}\n{'rev' if rv else 'first'}")
        ax.boxplot(data, showfliers=False)
        ax.set_xticks(range(1, len(labels) + 1)); ax.set_xticklabels(labels, fontsize=7)
        ax.axhline(0, color="k", lw=0.6); ax.set_title(f"{names[ts]}: per-segment gain, first k forecasts", fontsize=10)
    fig.tight_layout(); fig.savefig(out / "segment_gain_by_predecessor.png", dpi=150); plt.close(fig)

    # 3. theta tracking with recall weights (one seed per tau source, random phase)
    seed = int(sorted(d.seed.unique())[0])
    fig, axes = plt.subplots(3, 1, figsize=(13, 8.5))
    for j, (ts, (sr, ps, sh)) in enumerate(SRC.items()):
        ax = axes[j]
        x = d[(d.tau_source == ts) & (d.phase == "random") & (d.seed == seed) & (d.t < 400)]
        if x.empty:
            continue
        base = x[x.method == ps]
        ax.plot(base.t, base.theta_star, "k-", lw=1.2, label="θ*")
        ax.plot(base.t, base.theta_hat, color="C7", lw=0.9, label="PS restart")
        for meth, colr in ((sr, "C0"), (f"{sr}:M1", "C1")):
            y = x[x.method == meth]
            if not y.empty:
                ax.plot(y.t, y.theta_hat, color=colr, lw=0.9, label=meth.split("BRPC-F")[-1] or "SR (M0)")
        y = x[x.method == f"{sr}:M1"]
        if not y.empty:
            ax2 = ax.twinx()
            ax2.fill_between(y.t, 0, y.pi_rec.fillna(0), color="C1", alpha=0.18, step="mid")
            ax2.set_ylim(0, 4); ax2.set_yticks([0, 1]); ax2.set_ylabel("π recall (M1)", fontsize=8)
        for tt in base.t[base.n_true == 1]:
            ax.axvline(tt, color="k", lw=0.3, alpha=0.4)
        ax.set_title(f"{names[ts]}, seed {seed}, phase random: θ tracking", fontsize=10)
        ax.legend(fontsize=7, ncol=4, loc="upper right")
    fig.tight_layout(); fig.savefig(out / "theta_tracking.png", dpi=150); plt.close(fig)

    # 4. Exp 2 trade-off: revisit gain vs first-visit cost
    if not e2.empty:
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
        for i, phase in enumerate(("reset", "random")):
            ax = axes[i]
            for ts, (sr, ps, sh) in SRC.items():
                pts = {"M0": e0[(e0.cmp == "SR - PS restart") & (e0.tau_source == ts)]}
                for v in ("M1", "M1T", "M2"):
                    pts[v] = e2[(e2.cmp == "mix - PS restart") & (e2.tau_source == ts) & (e2.variant == v)]
                for v, t in pts.items():
                    t = t[(t.metric == "ls_joint") & (t.phase == phase)]
                    a_ = t[t.subset == "revisit"]; b_ = t[t.subset == "first"]
                    if a_.empty or b_.empty:
                        continue
                    ax.errorbar(b_["diff"].iloc[0], a_["diff"].iloc[0],
                                xerr=[[b_["diff"].iloc[0] - b_["lo"].iloc[0]], [b_["hi"].iloc[0] - b_["diff"].iloc[0]]],
                                yerr=[[a_["diff"].iloc[0] - a_["lo"].iloc[0]], [a_["hi"].iloc[0] - a_["diff"].iloc[0]]],
                                fmt={"oracle": "o", "wcusum": "s", "bocpd": "^"}[ts],
                                color={"M0": "C0", "M1": "C1", "M1T": "C2", "M2": "C3"}[v], capsize=2,
                                label=f"{v}, {names[ts]}")
            ax.axvline(0, color="k", lw=0.6); ax.axhline(0, color="k", lw=0.6)
            ax.set_xlabel("gain on first visits (false-recall cost if negative)"); ax.set_ylabel("gain on revisits")
            ax.set_title(f"phase {phase}: joint log score gain over PS restart", fontsize=10)
        axes[0].legend(fontsize=6, ncol=2)
        fig.tight_layout(); fig.savefig(out / "exp2_tradeoff.png", dpi=150); plt.close(fig)
    print("wrote figures to", out)


if __name__ == "__main__":
    main()
