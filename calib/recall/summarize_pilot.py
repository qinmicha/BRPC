"""Summary of the pilot (profile p2w): widened baseline, mixtures with a vague component, and the
2 x 2 ablation of what is borrowed (theta particles x discrepancy).

    python -m calib.recall.summarize_pilot --dir figs/recall/s02/pilot --val figs/recall/s02/pilot_val --ref figs/recall/s02/step2b

--val  the same profile on validation seeds; only this folder is used to choose the factor c of each family
       (":wide<c>", ":LW<c>", ":e0.45:M3w<c>"): the c with the best next-batch joint log score, averaged over the
       six tau source x phase cells.
--ref  folders with other heads on the same test streams (":M1", ":rand:M1" of p2s2b); only the seeds of --dir
       are used.  Heads present in both are compared (reproduction check).

Tables go to <dir>/summary/pilot_tables.md, paired differences to pilot_paired.csv.  All differences are paired
by seed with a 95% t-interval; subsets and metrics are those of summarize_s2 (primary 1: ls_joint on "all";
primary 2: rmse_f on "rev3").
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from calib.recall.summarize import to_md
from calib.recall.summarize_s2 import Tables, _ordered, agg_file

P = "plain"
FAMILIES = {"wide": r"wide([\d.]+)$", "LW": r"LW([\d.]+)$", "M3w": r"e0\.45:M3w([\d.]+)$"}
TEMPLATE = {"wide": "wide{c}", "LW": "LW{c}", "M3w": "e0.45:M3w{c}"}


def load(folder: Path, m: int, workers: int, seeds=None) -> pd.DataFrame:
    files = [f for f in sorted(glob.glob(str(folder / "raw" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    if seeds is not None:
        files = [f for f in files if int(re.match(r"s(\d+)_", Path(f).name).group(1)) in seeds]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            parts = list(ex.map(agg_file, [(f, m) for f in files], chunksize=4))
    else:
        parts = [agg_file((f, m)) for f in files]
    return pd.concat([p for p in parts if len(p)], ignore_index=True)


def choose(val: pd.DataFrame):
    """Validation choice of c per family; returns ({family: c string}, markdown table of the validation scores)."""
    a = val[(val.subset == "all") & (val.variant == P)]
    cell = a.groupby(["head", "tau_source", "phase"]).ls_joint.mean().reset_index()
    macro = cell.groupby("head").ls_joint.mean()
    chosen, recs = {}, []
    for fam, pat in FAMILIES.items():
        best = None
        for head, v in macro.items():
            mm = re.match(pat, head)
            if not mm:
                continue
            recs.append(dict(family=fam, c=mm.group(1), ls_joint=v))
            if best is None or v > best[1]:
                best = (mm.group(1), v)
        if best:
            chosen[fam] = best[0]
    t = pd.DataFrame(recs)
    t["c_num"] = t.c.astype(float)
    piv = t.sort_values("c_num").pivot_table(index="family", columns="c", values="ls_joint", sort=False)
    piv = piv[sorted(piv.columns, key=float)].map(lambda v: "" if pd.isna(v) else f"{v:.3f}")
    base = macro.get("PS", float("nan"))
    return chosen, to_md(piv) + f"\n\nBaseline (PS) on the same validation streams: {base:.3f}."


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--val", required=True)
    ap.add_argument("--ref", nargs="*", default=[])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    root = Path(a.dir)
    out = root / "summary"
    out.mkdir(parents=True, exist_ok=True)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    m = int(prof.get("tuned", {}).get("m", 6))
    val = load(Path(a.val), m, a.workers)
    chosen, val_md = choose(val)
    agg = load(root, m, a.workers)
    seeds = [int(s) for s in sorted(agg.seed.unique())]
    agg["src_rank"] = 0
    for i, r in enumerate(a.ref):
        x = load(Path(r), m, a.workers, set(seeds))
        x["src_rank"] = i + 1
        agg = pd.concat([agg, x], ignore_index=True)
    key = ["tau_source", "phase", "seed", "subset", "variant", "head"]
    dup = agg[agg.duplicated(key, keep=False) & (agg.subset == "all")]
    spread = dup.groupby(key).ls_joint.agg(lambda v: v.max() - v.min()) if len(dup) else pd.Series(dtype=float)
    agg = agg.sort_values("src_rank").groupby(key, sort=False).first().reset_index()
    T = Tables(agg)
    W, LW, M3W = (TEMPLATE[f].format(c=chosen[f]) for f in ("wide", "LW", "M3w"))
    h = lambda name: (P, name)
    PS = h("PS")
    md = [f"# Pilot: widened baseline, vague mixture component, theta x delta borrowing ({len(seeds)} test seeds: {seeds})", ""]
    md += ["All cells: mean paired difference over seeds [95% t-interval].  Log score: higher is better; RMSE: lower is better.", ""]
    md += ["## 0. Choice of the factor c on validation seeds", "",
           f"Validation seeds: {[int(s) for s in sorted(val.seed.unique())]}.  Next-batch joint log score, mean over the six cells.", "", val_md, "",
           f"Chosen: widened baseline c = {chosen['wide']}; local + wide mixture c = {chosen['LW']}; "
           f"local + strict recall + wide mixture c = {chosen['M3w']}.", ""]
    if len(spread):
        md += [f"Reproduction check: heads present in both this folder and the reference folders "
               f"({', '.join(sorted(set(dup['head'])))}) differ by at most {float(spread.max()):.2e} in ls_joint per stream.", ""]

    vs_ps = [("wide", h(W), PS), ("local+wide", h(LW), PS), ("M1 eps1.5", h("M1"), PS), ("M1 eps0.45", h("e0.45:M1"), PS),
             ("pool M1", h("nomatch:M1"), PS), ("random M1", h("e0.45:rand:M1"), PS),
             ("loc+strict+wide", h(M3W), PS), ("loc+strict+pool", h("e0.45:M3p"), PS)]
    vs_w = [("M1 eps1.5 - wide", h("M1"), h(W)), ("M1 eps0.45 - wide", h("e0.45:M1"), h(W)), ("pool M1 - wide", h("nomatch:M1"), h(W)),
            ("loc+strict+wide - wide", h(M3W), h(W)), ("loc+strict+pool - wide", h("e0.45:M3p"), h(W))]
    vs_lw = [("M1 eps0.45 - (local+wide)", h("e0.45:M1"), h(LW)), ("pool M1 - (local+wide)", h("nomatch:M1"), h(LW)),
             ("loc+strict+wide - (local+wide)", h(M3W), h(LW)), ("loc+strict+pool - (local+wide)", h("e0.45:M3p"), h(LW)),
             ("loc+strict+pool - pool M1", h("e0.45:M3p"), h("nomatch:M1")), ("loc+strict+wide - M1 eps0.45", h(M3W), h("e0.45:M1"))]
    md += ["## 1. Widened baseline and vague component: log score", "",
           "### 1.1 Against the baseline (ls_joint, all forecasts)", "", T.table(vs_ps, "ls_joint", "all", "1.1"), "",
           "### 1.2 History mixtures against the widened baseline (ls_joint, all forecasts)", "", T.table(vs_w, "ls_joint", "all", "1.2"), "",
           "### 1.3 Against the local + wide mixture, and three components against two (ls_joint, all forecasts)", "",
           T.table(vs_lw, "ls_joint", "all", "1.3"), "",
           "### 1.4 The same as 1.3 on the first three forecasts after a restart (ls_joint, det3)", "", T.table(vs_lw, "ls_joint", "det3", "1.4"), ""]
    rm = [("M1 eps1.5", h("M1"), PS), ("M1 eps0.45", h("e0.45:M1"), PS), ("pool M1", h("nomatch:M1"), PS),
          ("random M1", h("e0.45:rand:M1"), PS), ("loc+strict+wide", h(M3W), PS), ("loc+strict+pool", h("e0.45:M3p"), PS),
          ("loc+strict+wide - M1 eps0.45", h(M3W), h("e0.45:M1")), ("loc+strict+pool - M1 eps0.45", h("e0.45:M3p"), h("e0.45:M1"))]
    md += ["## 2. Point accuracy (the widened baseline and local + wide have the baseline's mean, difference 0)", "",
           "### 2.1 rmse_f on rev3 (primary 2), against the baseline unless a pair is named", "", T.table(rm, "rmse_f", "rev3", "2.1"), "",
           "### 2.2 rmse_f on rev3 after the restart", "", T.table(rm, "rmse_f", "rev3_after", "2.2"), "",
           "### 2.3 rmse_f over all forecasts", "", T.table(rm, "rmse_f", "all", "2.3"), ""]
    lev = [PS, h(W), h(LW), h("M1"), h("e0.45:M1"), h("nomatch:M1"), h(M3W), h("e0.45:M3p")]
    md += ["## 3. Intervals (levels)", "",
           "### 3.1 Coverage of the central 90% interval, all forecasts", "", T.levels(lev, "cov90", "all"), "",
           "### 3.2 Coverage of the central 90% interval, first three forecasts after a restart", "", T.levels(lev, "cov90", "det3"), "",
           "### 3.3 Mean predictive sd, all forecasts", "", T.levels(lev, "sd_pred", "all"), ""]

    B, TH, DL = "e0.45", "e0.45:thonly", "e0.45:donly"
    for tag, suf in (("hard decision (the recalled learner replaces the local one)", ""), ("M1 mixture with the local learner", ":M1")):
        ab = [("theta+delta", h(B + suf), PS), ("theta only", h(TH + suf), PS), ("delta only", h(DL + suf), PS),
              ("delta only - both", h(DL + suf), h(B + suf)), ("theta only - both", h(TH + suf), h(B + suf))]
        n = "4" if not suf else "5"
        md += [f"## {n}. Ablation, {tag}: what is borrowed at eps = 0.45", "",
               "Columns 1-3 against the baseline (borrow nothing); columns 4-5 against borrowing both.", "",
               f"### {n}.1 ls_joint, all forecasts", "", T.table(ab, "ls_joint", "all", f"{n}.1"), "",
               f"### {n}.2 rmse_f on rev3 (primary 2)", "", T.table(ab, "rmse_f", "rev3", f"{n}.2"), "",
               f"### {n}.3 rmse_f on rev3 after the restart", "", T.table(ab, "rmse_f", "rev3_after", f"{n}.3"), "",
               f"### {n}.4 rmse_f, all forecasts", "", T.table(ab, "rmse_f", "all", f"{n}.4"), "",
               f"### {n}.5 theta error |theta_hat - theta*|, all forecasts", "", T.table(ab, "theta_err", "all", f"{n}.5"), ""]
    md += ["## 6. Levels of the ablation heads", "",
           "### 6.1 ls_joint, all forecasts", "",
           T.levels([PS, h(B), h(TH), h(DL), h(B + ":M1"), h(TH + ":M1"), h(DL + ":M1")], "ls_joint", "all"), "",
           "### 6.2 rmse_f on rev3", "",
           T.levels([PS, h(B), h(TH), h(DL), h(B + ":M1"), h(TH + ":M1"), h(DL + ":M1")], "rmse_f", "rev3"), "",
           "### 6.3 Share of forecasts made with a recalled learner", "", T.levels([h(B), h(TH), h(DL)], "recall_on", "all"), ""]
    (out / "pilot_tables.md").write_text("\n".join(md), encoding="utf-8")
    pd.DataFrame(T.rows).to_csv(out / "pilot_paired.csv", index=False)
    (out / "pilot_chosen.json").write_text(json.dumps(dict(chosen=chosen, val_seeds=[int(s) for s in sorted(val.seed.unique())],
                                                         test_seeds=[int(s) for s in seeds]), indent=1))
    print("chosen", chosen, "->", out / "pilot_tables.md")


if __name__ == "__main__":
    main()
