"""Pick SR hyperparameters from validation runs (never from test seeds).

    python -m calib.recall.select --stage tune  --dir figs/recall/tune  --out figs/recall/tuned.json
    python -m calib.recall.select --stage tune2 --dir figs/recall/tune2 --out figs/recall/tuned.json
    python -m calib.recall.select --stage tune_eb --dir figs/recall/s02/tune --more figs/recall/s02/tune_ext --base figs/recall/s02/tuned_in.json --out figs/recall/s02/tuned.json

Criterion: mean over (seed, phase) units of ls_joint over all forecasts, paired against the head with recall off.
Stage ``tune_eb`` retunes eps and beta only, at the m, the mixture flags and the sigma_eps of ``--base``; the
criterion is the gain of the M1 mixture, averaged over the tau sources of the run (the hard decision's gain is
written next to it in <dir>/selection_eb.csv).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from calib.recall.analysis import load, ci95


def head_table(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["unit"] = d.seed.astype(str) + "_" + d.phase + "_" + d.tau_source
    sr = d[d.method.str.startswith("SR-")]
    w = sr.groupby(["unit", "method"]).ls_joint.mean().unstack()
    off = [c for c in w.columns if c.endswith(":off")]
    rows = []
    for c in w.columns:
        if c in off:
            continue
        o = [x for x in off if x.split(":")[0] == c.split(":")[0]][0]
        diff = (w[c] - w[o]).dropna()
        m, lo, hi, n = ci95(diff)
        rows.append(dict(method=c, gain=m, lo=lo, hi=hi, n=n, wins=int((diff > 0).sum())))
    return pd.DataFrame(rows).sort_values("gain", ascending=False)


def eb_table(d: pd.DataFrame) -> pd.DataFrame:
    """One row per (mix, eps, beta): paired gain over the head with recall off, in units of (seed, phase)
    after averaging the tau sources of the run."""
    d = d.copy()
    d["theta_err"] = (d.theta_hat - d.theta_star).abs()
    sr = d[d.method.str.startswith("SR-")].copy()
    sr["key"] = sr.method.str.split(":", n=1).str[1]
    rows = []
    for metric in ("ls_joint", "rmse_f", "theta_err"):
        for sub, x in (("all", sr), ("revisit", sr[sr.revisit == 1]), ("first", sr[sr.revisit == 0])):
            w = x.groupby(["seed", "phase", "tau_source", "key"])[metric].mean().unstack("key")
            diff = w.drop(columns="off").sub(w["off"], axis=0)
            unit = diff.groupby(level=["seed", "phase"]).mean()           # average the tau sources within a stream
            for key in unit.columns:
                mean, lo, hi, n = ci95(unit[key].dropna())
                mm = re.fullmatch(r"(W0|M1):m(\d+):e([\d.]+):b([\d.]+)", key)
                r = dict(mix="M0" if mm.group(1) == "W0" else "M1", m=int(mm.group(2)), eps=float(mm.group(3)), beta=float(mm.group(4)),
                         metric=metric, subset=sub, gain=mean, lo=lo, hi=hi, n=n)
                for ts, g in diff[key].groupby(level="tau_source"):
                    r[f"gain_{ts}"] = float(g.mean())
                rows.append(r)
    return pd.DataFrame(rows)


def select_eb(a) -> None:
    dirs = [a.dir] + list(a.more or [])
    t = pd.concat([eb_table(load(dd)).assign(run=Path(dd).name) for dd in dirs], ignore_index=True)
    t.to_csv(Path(a.dir) / "selection_eb.csv", index=False)
    main_t = t[(t.metric == "ls_joint") & (t.subset == "all")]
    pd.set_option("display.width", 200)
    for mix in ("M1", "M0"):
        x = main_t[main_t.mix == mix].sort_values("gain", ascending=False)
        print(f"--- {mix}: gain in joint log score per point over recall off (all forecasts)")
        print(x.drop(columns=["metric", "subset", "mix"]).head(20).round(4).to_string(index=False))
    tuned = json.loads(Path(a.base).read_text())
    tuned.pop("note", None)
    m1 = main_t[main_t.mix == "M1"].sort_values("gain", ascending=False)
    m0 = main_t[main_t.mix == "M0"].sort_values("gain", ascending=False)
    best = m1.iloc[0]
    se = float((best.hi - best.lo) / (2 * 2.093))                       # t(0.975, 19) = 2.093 for 20 units
    tuned.update(eps=float(best.eps), beta=float(best.beta), val_gain=float(best.gain), criterion="M1 gain, mean over tau sources",
                 best_M0=dict(eps=float(m0.iloc[0].eps), beta=float(m0.iloc[0].beta), val_gain=float(m0.iloc[0].gain)))
    alt = []
    if float(best.eps) != 0.45:          # the stricter (or looser) side setting carried along: eps = 0.45 at its best beta
        r = m1[m1.eps == 0.45].iloc[0]
        alt.append(dict(name="e0.45", m=int(r.m), eps=0.45, beta=float(r.beta), val_gain=float(r.gain),
                        within_1se_of_best=bool(r.gain >= best.gain - se)))
    tuned["alt"] = alt
    Path(a.out).write_text(json.dumps(tuned, indent=1))
    print("tuned ->", a.out, tuned)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["tune", "tune2", "tune_eb"], required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default=None, help="tune_eb: the settings file the run was started with (m, mixture flags, sigma_eps)")
    ap.add_argument("--more", nargs="*", default=None,
                    help="tune_eb: further run folders with other grid points (same seeds and tau sources); the selection is over all of them")
    a = ap.parse_args()
    if a.stage == "tune_eb":
        select_eb(a)
        return
    t = head_table(load(a.dir))
    t.to_csv(Path(a.dir) / "selection.csv", index=False)
    print(t.head(25).to_string(index=False))
    out = Path(a.out)
    tuned = json.loads(out.read_text()) if out.exists() else {}
    if a.stage == "tune":
        best = t.iloc[0].method
        mm = re.search(r":m(\d+):e([\d.]+):b([\d.]+)", best)
        tuned.update(m=int(mm.group(1)), eps=float(mm.group(2)), beta=float(mm.group(3)), sigma_eps=0.05,
                     gamma=0.5, kappa=1.0)   # W3 prior is fixed, not tuned
        # Stricter side settings, also fixed on validation seeds: for every grid eps below the tuned one, the
        # best (m, beta) at that eps.  The validation grid is flat within its standard error in ls_joint, while
        # theta error and the first-visit cost grow with eps (see <dir>/grid_all_metrics.csv), so P1 reports
        # these next to the argmax setting.
        g = t.assign(m=t.method.str.extract(r":m(\d+):")[0].astype(int),
                     eps=t.method.str.extract(r":e([\d.]+):")[0].astype(float),
                     beta=t.method.str.extract(r":b([\d.]+)$")[0].astype(float))
        se_best = float((t.iloc[0].hi - t.iloc[0].lo) / (2 * 2.093))        # t(0.975, 19) = 2.093 for 20 units
        alt = []
        for eps in sorted(g.eps.unique(), reverse=True):
            if eps >= tuned["eps"]:
                continue
            r = g[g.eps == eps].iloc[0]
            alt.append(dict(name=f"e{eps:g}", m=int(r.m), eps=float(eps), beta=float(r.beta), val_gain=float(r.gain),
                            within_1se_of_best=bool(r.gain >= t.iloc[0].gain - se_best)))
        tuned["alt"] = alt
        tuned["val_gain"] = float(t.iloc[0].gain)
    else:
        # mixing flags: best M1 and best M1T variant, averaged over tau sources
        t["src"] = t.method.str.split(":").str[0]
        agg = t.assign(key=t.method.str.split(":", n=1).str[1]).groupby("key").gain.mean().sort_values(ascending=False)
        m1 = [k for k in agg.index if k.startswith("M1:")][0]          # untempered fixed-share mixture
        tuned.update(alpha=float(m1.split(":")[1][1:]), pi_start=m1.split(":")[2])
        m1t = [k for k in agg.index if k.startswith("M1T:")]
        if m1t:                                                          # tempered mixture gets its own (alpha, start, eta)
            parts = m1t[0].split(":")
            tuned.update(alpha_T=float(parts[1][1:]), pi_start_T=parts[2], eta=float(parts[3][3:]))
        agg.to_csv(Path(a.dir) / "selection_by_variant.csv")
        print(agg.to_string())
    out.write_text(json.dumps(tuned, indent=1))
    print("tuned ->", out, tuned)


if __name__ == "__main__":
    main()
