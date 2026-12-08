"""Tables for P2 step 2 (sigma_eps = 0.2; one factor at a time against step 1).

    python -m calib.recall.summarize_s2 --dir figs/recall/s02/step2 --ref figs/recall/s02/step1 figs/recall/s02/step1b

``--dir`` is the folder written by ``--profile p2s2``; ``--ref`` are the step 1 folders that hold the heads
without the new options (same streams, same seeds).  Writes <dir>/summary/tables.md, s2_agg.csv (per stream,
method and subset: the mean of every metric), s2_paired.csv and s2_runs.csv.

Every method is named by a variant and a head:
  variant  plain | refl   (refl: local method name ends in "-Refl", theta random walk reflected into [0, 3])
  head     PS (restart baseline), M0 (recall, hard decision), M1, R2each, ctrl, nomatch, nomatch:M1, wseg, ...
           with the prefix "e0.45:" for the strict threshold.
All differences are paired within seed (same stream): the mean over the forecasts of the subset is taken
per seed and method, then the difference, then the mean over seeds with a 95% t-interval.  Phase modes and
tau sources are never pooled.  Subsets defined by the detection state (undetected, after_change,
after_false_alarm) are used only for two heads of the same pass or of passes with the same local learner.
"""
from __future__ import annotations

import argparse
import glob
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd

from calib.recall.analysis import ci95
from calib.recall.summarize import to_md

REFL = "-Refl"
LOW = 0.9                    # a forecast is "low" when theta_hat < LOW (as in diag_theta.py)
TS = {"oracle": "Oracle", "wcusum": "C", "bocpd": "B"}
METR = ["ls_joint", "crps", "rmse_f", "theta_err", "low", "recall_on"]
COLS = ["method", "seed", "phase", "tau_source", "t", "n_true", "n_det", "revisit", "ls_joint", "crps", "rmse_f",
        "theta_hat", "theta_star", "recall_on"]
TRUTH_SUBSETS = ["all", "revisit", "first", "pos1", "firstm", "late"]
STATE_SUBSETS = ["undetected", "after_change", "after_false_alarm"]


def parse_method(method: str, ts: str) -> Tuple[str, str]:
    """method name -> (variant, head); ("", "") for methods this summary does not use."""
    core = f"{TS[ts]}-BRPC-F"
    for variant, suf in (("refl", REFL), ("plain", "")):
        if method == f"PS-{core}{suf}":
            return variant, "PS"
        sr = f"SR-{core}{suf}"
        if method == sr:
            return variant, "M0"
        if method.startswith(sr + ":"):
            return variant, method[len(sr) + 1:]
    return "", ""


def agg_file(arg) -> pd.DataFrame:
    path, m = arg
    df = pd.read_csv(path, usecols=COLS)
    ts = str(df.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    df["theta_err"] = (df.theta_hat - df.theta_star).abs()
    df["low"] = (df.theta_hat < LOW).astype(float)
    lag = df.n_true - df.n_det
    masks = {"all": np.ones(len(df), bool), "revisit": (df.revisit == 1).to_numpy(), "first": (df.revisit == 0).to_numpy(),
             "pos1": (df.n_true == 1).to_numpy(), "firstm": ((df.n_true >= 2) & (df.n_true <= m + 1)).to_numpy(),
             "late": (df.n_true >= 9).to_numpy(), "undetected": (lag < 0).to_numpy(),
             "after_change": ((lag >= 0) & (lag <= 2)).to_numpy(), "after_false_alarm": (lag > 2).to_numpy()}
    out = []
    for name, mk in masks.items():
        x = df[mk]
        if x.empty:
            continue
        g = x.groupby("method")[METR].mean()
        g["n"] = x.groupby("method").size()
        g["subset"] = name
        out.append(g.reset_index())
    a = pd.concat(out, ignore_index=True)
    vh = [parse_method(mm, ts) for mm in a.method]
    a["variant"], a["head"] = [v for v, _ in vh], [h for _, h in vh]
    a = a[a.variant != ""].copy()
    a["seed"], a["phase"], a["tau_source"], a["src"] = int(df.seed.iloc[0]), str(df.phase.iloc[0]), ts, str(Path(path).parent.parent.as_posix())
    return a


def run_rows(folder: Path) -> List[dict]:
    rows = []
    for f in glob.glob(str(folder / "meta" / "*.json")):
        mm = json.loads(Path(f).read_text())
        j = mm["job"]
        if not j["local"].startswith("PS-"):
            continue
        det, tru = np.array(mm.get("detected_taus", []), float), np.array(mm["true_taus"], float)
        hit = np.array([np.min(det[det >= t] - t) if (det >= t).any() else np.nan for t in tru]) if det.size else np.full(len(tru), np.nan)
        near = np.array([np.min(np.abs(tru - x)) for x in det]) if det.size else np.array([])
        rows.append(dict(folder=folder.as_posix(), tau_source=j["tau_source"], local=j["local"], phase=j["phase"], seed=j["seed"],
                         n_true=len(tru), n_detected=len(det), detected_within2=float(np.mean(hit <= 2)) if len(tru) else np.nan,
                         false_alarm_share=float(np.mean(near > 2)) if det.size else np.nan, wall_s=mm["wall"],
                         heads_s=mm["timing"]["heads"], n_heads=len(mm.get("heads", [])), peak_rss_mb=mm.get("peak_rss_mb", np.nan),
                         audit_ok=mm["audit"]["n_scored"] == mm["audit"]["tag_changed"], n_scored=mm["audit"]["n_scored"]))
    return rows


def _ordered(piv: pd.DataFrame) -> pd.DataFrame:
    """rows in the order oracle, wcusum, bocpd; then phase; then variant"""
    rank = {"oracle": 0, "wcusum": 1, "bocpd": 2}
    keys = [k if isinstance(k, tuple) else (k,) for k in piv.index]
    order = sorted(range(len(keys)), key=lambda i: (rank.get(keys[i][0], 9),) + tuple(keys[i][1:]))
    return piv.iloc[order]


class Tables:
    def __init__(self, agg: pd.DataFrame):
        self.wide: Dict[str, pd.DataFrame] = {}
        for metric in METR:
            self.wide[metric] = agg.pivot_table(index=["tau_source", "phase", "seed", "subset"], columns=["variant", "head"], values=metric)
        self.rows: List[dict] = []

    def has(self, vh: Tuple[str, str]) -> bool:
        return vh in self.wide["ls_joint"].columns

    def pair(self, label: str, A: Tuple[str, str], B: Tuple[str, str], metric: str, subset: str, section: str) -> List[dict]:
        w = self.wide[metric]
        if A not in w.columns or B not in w.columns:
            return []
        x = w.xs(subset, level="subset")
        diff = (x[A] - x[B]).dropna()
        out = []
        for (ts, ph), g in diff.groupby(level=["tau_source", "phase"]):
            mean, lo, hi, n = ci95(g.to_numpy())
            out.append(dict(section=section, cmp=label, A="/".join(A), B="/".join(B), metric=metric, subset=subset, tau_source=ts,
                            phase=ph, diff=mean, lo=lo, hi=hi, n_seeds=n, wins=int((g > 0).sum()),
                            A_mean=float(x[A].loc[g.index].mean()), B_mean=float(x[B].loc[g.index].mean())))
        self.rows += out
        return out

    def table(self, pairs: Sequence[tuple], metric: str, subset: str, section: str, digits: int = 3, by_variant: bool = False) -> str:
        """pairs: (column label, A, B) or, with by_variant, (column label, head A, head B) run for both variants."""
        recs = []
        for p in pairs:
            if by_variant:
                for v in ("plain", "refl"):
                    for r in self.pair(p[0], (v, p[1]), (v, p[2]), metric, subset, section):
                        recs.append(dict(r, variant=v))
            else:
                recs += self.pair(p[0], p[1], p[2], metric, subset, section)
        if not recs:
            return "_no data_"
        t = pd.DataFrame(recs)
        t["cell"] = [f"{r['diff']:+.{digits}f} [{r['lo']:+.{digits}f}, {r['hi']:+.{digits}f}]" for _, r in t.iterrows()]
        idx = ["tau_source", "phase"] + (["variant"] if by_variant else [])
        piv = t.pivot_table(index=idx, columns="cmp", values="cell", aggfunc="first", sort=False)
        return to_md(_ordered(piv.reindex(columns=[p[0] for p in pairs if p[0] in piv.columns])))

    def levels(self, heads: Sequence[Tuple[str, str]], metric: str, subset: str = "all", digits: int = 3) -> str:
        w = self.wide[metric].xs(subset, level="subset")
        recs = []
        for vh in heads:
            if vh not in w.columns:
                continue
            for (ts, ph), g in w[vh].dropna().groupby(level=["tau_source", "phase"]):
                recs.append(dict(tau_source=ts, phase=ph, method="/".join(vh), cell=f"{g.mean():.{digits}f}"))
        if not recs:
            return "_no data_"
        t = pd.DataFrame(recs)
        piv = t.pivot_table(index=["tau_source", "phase"], columns="method", values="cell", aggfunc="first", sort=False)
        return to_md(_ordered(piv.reindex(columns=["/".join(vh) for vh in heads if "/".join(vh) in piv.columns])))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="folder written by --profile p2s2")
    ap.add_argument("--ref", nargs="*", default=[], help="step 1 folders with the heads that have no new option")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    root = Path(a.dir)
    out = root / "summary"
    out.mkdir(parents=True, exist_ok=True)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    tuned = prof.get("tuned", {})
    m = int(tuned.get("m", 6))
    alts = [al["name"] for al in tuned.get("alt", [])]
    files = []
    for folder in [root] + [Path(r) for r in a.ref]:
        # only passes with a particle-specific local learner (plain or reflected) are used here
        files += [f for f in sorted(glob.glob(str(folder / "raw" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    if a.workers > 1:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            parts = list(ex.map(agg_file, [(f, m) for f in files], chunksize=8))
    else:
        parts = [agg_file((f, m)) for f in files]
    agg = pd.concat([p for p in parts if len(p)], ignore_index=True)
    # the same (variant, head) can come from two folders (baseline and ":off" rows): check, then keep the first
    key = ["tau_source", "phase", "seed", "subset", "variant", "head"]
    dup = agg[agg.duplicated(key, keep=False) & (agg.subset == "all")]
    gap = float(dup.groupby(key).ls_joint.agg(lambda v: v.max() - v.min()).max()) if len(dup) else float("nan")
    n_dup = int(dup.groupby(key).ngroups) if len(dup) else 0
    agg = agg.drop_duplicates(key, keep="first")
    agg.to_csv(out / "s2_agg.csv", index=False)
    T = Tables(agg)
    n_seeds = agg.seed.nunique()
    md: List[str] = [f"# Step 2 summary tables for `{root.as_posix()}`", "",
                     f"Seeds: {n_seeds} | tuned: `{json.dumps(tuned)}` | cells: mean paired difference [95% t-interval] over seeds", "",
                     f"Reference folders: {', '.join('`' + Path(r).as_posix() + '`' for r in a.ref) or 'none'}. "
                     f"Baseline and `:off` rows that occur in two folders: {n_dup} stream means compared, largest absolute "
                     f"difference in ls_joint {gap:.3g}.", "",
                     "Method names: `variant/head`. Variant `plain` = step 1 code path, `refl` = theta random walk reflected "
                     "into [0, 3] for every learner of the pass. Heads: `PS` restart baseline, `M0` recall with the hard decision, "
                     "`M1` recall in the M1 mixture, `wseg` = pool weighted by all batches of the current segment, `nomatch` = "
                     "history pool without matching, `R2each`/`R2lab` continued recall, `ctrl` two restart learners in the mixture; "
                     f"the prefix `{alts[0] if alts else 'e0.45'}:` is the strict threshold.", ""]
    P, R = "plain", "refl"
    strict = alts[0] if alts else "e0.45"
    DG = {"ls_joint": 3, "crps": 4, "rmse_f": 4, "theta_err": 4, "low": 3}

    # ------------------------------------------------------------------ 1. reflection
    md += ["## 1. Factor: theta random walk reflected into [0, 3]", ""]
    heads1 = ["PS", "M0", "M1", f"{strict}", f"{strict}:M1", "nomatch:M1", "R2each", "ctrl"]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low"):
        md += [f"### reflection, each method against itself without reflection, {metric} (all forecasts)", "",
               T.table([(h, (R, h), (P, h)) for h in heads1], metric, "all", "refl: method against itself", DG[metric]), ""]
    for sname in ("revisit", "first", "pos1", "firstm", "late"):
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### reflection, each method against itself without reflection, {metric}, subset {sname}", "",
                   T.table([(h, (R, h), (P, h)) for h in ("PS", "M1", f"{strict}:M1", "nomatch:M1")], metric, sname,
                           "refl: method against itself, by subset", DG[metric]), ""]
    cmp1 = [("M0 - PS", "M0", "PS"), ("M1 - PS", "M1", "PS"), (f"{strict}:M1 - PS", f"{strict}:M1", "PS"),
            ("nomatch:M1 - PS", "nomatch:M1", "PS"), ("M1 - nomatch:M1", "M1", "nomatch:M1"),
            (f"{strict}:M1 - nomatch:M1", f"{strict}:M1", "nomatch:M1"), (f"{strict}:M1 - M1", f"{strict}:M1", "M1"),
            ("M1 - ctrl", "M1", "ctrl"), ("R2each - M1", "R2each", "M1"),
            (f"{strict}:R2lab - {strict}:M1", f"{strict}:R2lab", f"{strict}:M1"),
            (f"{strict}:R2each - {strict}:M1", f"{strict}:R2each", f"{strict}:M1")]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err"):
        md += [f"### the step 1 comparisons without and with reflection, {metric} (all forecasts)", "",
               T.table(cmp1, metric, "all", "step 1 comparisons by variant", DG[metric], by_variant=True), ""]
    for sname in STATE_SUBSETS + ["revisit", "first", "pos1"]:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### the step 1 comparisons without and with reflection, {metric}, subset {sname}", "",
                   T.table([c for c in cmp1 if c[0] in ("M1 - PS", f"{strict}:M1 - PS", "M1 - nomatch:M1", f"{strict}:M1 - nomatch:M1", "R2each - M1")],
                           metric, sname, "step 1 comparisons by variant and subset", DG[metric], by_variant=True), ""]

    # ------------------------------------------------------------------ 2. pool weighting
    md += ["## 2. Factor: pool weighted by all batches of the current segment (`wseg`)", ""]
    cmp2 = [("wseg - M0", "wseg", "M0"), ("wseg:M1 - M1", "wseg:M1", "M1"), (f"{strict}:wseg - {strict}", f"{strict}:wseg", f"{strict}"),
            (f"{strict}:wseg:M1 - {strict}:M1", f"{strict}:wseg:M1", f"{strict}:M1"),
            ("nomatch:wseg - nomatch", "nomatch:wseg", "nomatch"), ("nomatch:wseg:M1 - nomatch:M1", "nomatch:wseg:M1", "nomatch:M1")]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low"):
        md += [f"### wseg against the same head with the default weighting, {metric} (all forecasts; both variants)", "",
               T.table(cmp2, metric, "all", "wseg: head against itself", DG[metric], by_variant=True), ""]
    for sname in ["revisit", "first", "pos1", "firstm", "late"] + STATE_SUBSETS:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### wseg against the same head with the default weighting, {metric}, subset {sname} (without reflection)", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in cmp2 if ":M1" in c[0]], metric, sname, "wseg: head against itself, by subset",
                           DG[metric]), ""]
    cmp2b = [("wseg:M1 - PS", "wseg:M1", "PS"), (f"{strict}:wseg:M1 - PS", f"{strict}:wseg:M1", "PS"),
             ("nomatch:wseg:M1 - PS", "nomatch:wseg:M1", "PS"), ("wseg:M1 - nomatch:M1", "wseg:M1", "nomatch:M1"),
             ("nomatch:wseg:M1 - M1", "nomatch:wseg:M1", "M1"), (f"nomatch:wseg:M1 - {strict}:M1", "nomatch:wseg:M1", f"{strict}:M1"),
             (f"nomatch:wseg:M1 - {strict}:wseg:M1", "nomatch:wseg:M1", f"{strict}:wseg:M1")]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err"):
        md += [f"### wseg heads against the baseline and against the other pools, {metric} (all forecasts; both variants)", "",
               T.table(cmp2b, metric, "all", "wseg: against baseline and other pools", DG[metric], by_variant=True), ""]
    for sname in STATE_SUBSETS:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### wseg heads against the baseline and against the other pools, {metric}, subset {sname} (without reflection)", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in cmp2b], metric, sname, "wseg: against baseline and other pools, by subset",
                           DG[metric]), ""]

    # ------------------------------------------------------------------ 3. levels
    md += ["## 3. Levels (mean over seeds of the per-stream mean, all forecasts)", ""]
    order = ["PS", "M0", "M1", "wseg", "wseg:M1", f"{strict}", f"{strict}:M1", f"{strict}:wseg", f"{strict}:wseg:M1", "nomatch", "nomatch:M1",
             "nomatch:wseg", "nomatch:wseg:M1", "R2each", f"{strict}:R2lab", f"{strict}:R2each", "ctrl"]
    for v in (P, R):
        for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low", "recall_on"):
            md += [f"### levels, {v}, {metric}", "", T.levels([(v, h) for h in order], metric, "all", 3 if metric in ("ls_joint", "low", "recall_on") else 4), ""]

    pd.DataFrame(T.rows).drop_duplicates().to_csv(out / "s2_paired.csv", index=False)

    # ------------------------------------------------------------------ 4. detection and cost
    runs = pd.DataFrame([r for folder in [root] + [Path(r) for r in a.ref] for r in run_rows(folder)])
    if len(runs):
        runs.to_csv(out / "s2_runs.csv", index=False)
        det = runs.groupby(["folder", "tau_source", "local", "phase"])[["n_true", "n_detected", "detected_within2", "false_alarm_share",
                                                                        "wall_s", "heads_s", "n_heads", "peak_rss_mb"]].mean().round(2)
        here = runs[runs.folder == root.as_posix()]
        md += ["## 4. Detection and cost per stream (means over seeds)", "", to_md(det), "",
               f"Forecast-timing audit in `{root.as_posix()}`: {int(here.n_scored.sum())} scored batches, state changed only after "
               f"scoring in every one: {bool(here.audit_ok.all())}.", ""]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", out / "tables.md")


if __name__ == "__main__":
    main()
