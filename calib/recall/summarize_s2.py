"""Tables for P2 step 2 (sigma_eps = 0.2; one factor at a time against step 1).

    python -m calib.recall.summarize_s2 --dir figs/recall/s02/step2 \
        --ref figs/recall/s02/step2b figs/recall/s02/step1 figs/recall/s02/step1b

``--dir`` is the folder written by ``--profile p2s2``; ``--ref`` are folders with other heads on the same
streams and seeds: the ``p2s2b`` folder (main-table heads, random-history control, interval diagnostics) and
the step 1 folders.  Writes <dir>/summary/tables.md, s2_agg.csv (per stream, method and subset: the mean of
every metric), s2_paired.csv, s2_retr.csv (retrieval accuracy per stream), s2_split.csv (strict minus tuned
threshold per stream, split by which of the two heads is borrowing) and s2_runs.csv.

Every method is named by a variant and a head:
  variant  plain | refl   (refl: local method name ends in "-Refl", theta random walk reflected into [0, 3])
  head     PS (restart baseline), M0 (recall, hard decision), M1, R2each, ctrl, nomatch, nomatch:M1, wseg,
           rand (random-history control), ... with the prefix "e0.45:" for the strict threshold.
All differences are paired within seed (same stream): the mean over the forecasts of the subset is taken
per seed and method, then the difference, then the mean over seeds with a 95% t-interval.  Phase modes and
tau sources are never pooled.  Subsets defined by the detection state (undetected, after_change,
after_false_alarm, det3...) are used only for heads whose passes have the same local learner.

Two metrics were fixed before the random-history control was run (2026-12-08):
  primary 1   ls_joint over all forecasts (next-batch joint log score per point);
  primary 2   rmse_f on the subset rev3: the first three forecasts made after the first batch of a true
              revisit has been observed (n_true = 2, 3, 4 in segments whose regime was visited before),
              counted whether or not recall was used.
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
GATE = "-Gate"               # local learner with the gated theta step (calib/recall/local.py); variant "gate"
LOW = 0.9                    # a forecast is "low" when theta_hat < LOW (as in diag_theta.py)
Z90 = 1.6448536269514722
TS = {"oracle": "Oracle", "wcusum": "C", "bocpd": "B"}
METR = ["ls_joint", "crps", "rmse_f", "rmse_y", "theta_err", "low", "recall_on", "pi_rec"]   # pi_rec: mixture weight of the recalled learner
METR_INT = ["sd_pred", "cov90", "cov50", "cov90_g", "cov50_g"]      # only in passes run with interval diagnostics
NEED = ["method", "seed", "phase", "tau_source", "t", "n_true", "n_det", "revisit", "theta_hat", "theta_star"]
TRUTH_SUBSETS = ["all", "revisit", "first", "pos1", "firstm", "late", "rev3", "first3"]
STATE_SUBSETS = ["undetected", "after_change", "after_false_alarm"]
RESTART_SUBSETS = ["det3", "det3_change", "det3_false", "det_late"]
REV3_SPLIT = ["rev3_before", "rev3_after"]   # rev3 forecasts made before / after the local learner restarted on the revisit
RETR_METR = ["share", "borrowed", "corr_w", "corr_w_borrowed", "top1_reg_ok", "n_sel"]


def parse_method(method: str, ts: str) -> Tuple[str, str]:
    """method name -> (variant, head); ("", "") for methods this summary does not use."""
    core = f"{TS[ts]}-BRPC-F"
    for variant, suf in (("refl", REFL), ("gate", GATE), ("plain", "")):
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
    want = set(NEED + METR + METR_INT)
    df = pd.read_csv(path, usecols=lambda c: c in want)
    ts = str(df.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    df["theta_err"] = (df.theta_hat - df.theta_star).abs()
    df["low"] = (df.theta_hat < LOW).astype(float)
    metr = [c for c in METR + METR_INT if c in df.columns]
    lag = (df.n_true - df.n_det).to_numpy()        # detected segment start minus true segment start
    nt, nd, rev = df.n_true.to_numpy(), df.n_det.to_numpy(), (df.revisit == 1).to_numpy()
    d3 = (nd >= 2) & (nd <= 4)                     # the first three forecasts after a restart of the local learner
    masks = {"all": np.ones(len(df), bool), "revisit": rev, "first": ~rev, "pos1": nt == 1,
             "firstm": (nt >= 2) & (nt <= m + 1), "late": nt >= 9,
             "rev3": rev & (nt >= 2) & (nt <= 4), "first3": ~rev & (nt >= 2) & (nt <= 4),
             "undetected": lag < 0, "after_change": (lag >= 0) & (lag <= 2), "after_false_alarm": lag > 2,
             "det3": d3, "det3_change": d3 & (lag >= 0) & (lag <= 2), "det3_false": d3 & (lag > 2), "det_late": nd >= 5}
    r3 = masks["rev3"]                             # primary 2 by detection state: before / after the restart on the revisit
    masks.update({"rev3_before": r3 & (lag < 0), "rev3_after": r3 & (lag >= 0)})
    out = []
    for name, mk in masks.items():
        x = df[mk]
        if x.empty:
            continue
        g = x.groupby("method")[metr].mean()
        g["n"] = x.groupby("method").size()
        g["subset"] = name
        out.append(g.reset_index())
    a = pd.concat(out, ignore_index=True)
    vh = [parse_method(mm, ts) for mm in a.method]
    a["variant"], a["head"] = [v for v, _ in vh], [h for _, h in vh]
    a = a[a.variant != ""].copy()
    a["seed"], a["phase"], a["tau_source"], a["src"] = int(df.seed.iloc[0]), str(df.phase.iloc[0]), ts, str(Path(path).parent.parent.as_posix())
    return a


def retr_file(arg) -> pd.DataFrame:
    """Retrieval accuracy of one stream, per head and group of search steps (true labels, evaluation only)."""
    path, m = arg
    r = pd.read_csv(path)
    if r.empty or "sel_corr_w" not in r.columns:
        return pd.DataFrame()
    if "event" in r.columns:
        r = r[r.event.isna()]                       # search-phase rows only (not the continued-recall rows)
    ts = str(r.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    out = []
    for head, x in r.groupby("head"):
        variant, hd = parse_method(head, ts)
        if not variant:
            continue
        rev, anyr = (x.revisit == 1).to_numpy(), (x.any_reg == 1).to_numpy()
        groups = {"revisit, correct history exists": rev & anyr, "revisit, no correct history": rev & ~anyr,
                  "first visit, no correct history": ~rev & ~anyr, "first visit, correct history exists": ~rev & anyr}
        steps = {"all": np.ones(len(x), bool), "n=1": (x.n == 1).to_numpy(), f"n={m}": (x.n == m).to_numpy()}
        for gname, gm in groups.items():
            for sname, sm in steps.items():
                y = x[gm & sm]
                if y.empty:
                    continue
                b = y[y.Qsize > 0]
                row = dict(variant=variant, head=hd, group=gname, step=sname, n_steps=len(y), share=len(y) / max(int(sm.sum()), 1),
                           borrowed=float((y.Qsize > 0).mean()), corr_w=float(y.sel_corr_w.mean()),
                           corr_w_borrowed=float(b.sel_corr_w.mean()) if len(b) else np.nan,
                           top1_reg_ok=float(y.top1_reg_ok.mean()), n_sel=float(b.n_sel.mean()) if len(b) else np.nan)
                if "sel_Dtrue" in y.columns:        # true distance and age of what is pooled (runs from 2026-12-08 on)
                    row.update(sel_Dtrue=float(b.sel_Dtrue.mean()) if len(b) else np.nan, min_Dtrue=float(y.min_Dtrue.mean()),
                               mean_Dtrue=float(y.mean_Dtrue.mean()), sel_age=float(b.sel_age.mean()) if len(b) else np.nan)
                out.append(row)
    a = pd.DataFrame(out)
    if a.empty:
        return a
    a["seed"], a["phase"], a["tau_source"] = int(r.seed.iloc[0]), str(r.phase.iloc[0]), ts
    return a


SPLIT_CLASSES = ["both borrow", "only tuned borrows", "only strict borrows", "neither borrows"]
SPLIT_VISITS = ["revisit", "first visit"]
SPLIT_METR = ["rmse_f", "ls_joint"]


def split_file(arg) -> pd.DataFrame:
    """Strict minus tuned threshold on one stream, split over the forecasts by which of the two heads forecasts with
    history (recall_on) and by first visit / revisit.  contribution = (forecasts in the cell / forecasts of the stream)
    x (mean difference in the cell), so the contributions of all cells sum to the difference over all forecasts.  A head
    that is not borrowing forecasts with the local learner, that is, it equals the restart baseline on that batch."""
    path, strict = arg
    want = {"method", "seed", "phase", "tau_source", "t", "revisit", "recall_on"} | set(SPLIT_METR)
    df = pd.read_csv(path, usecols=lambda c: c in want)
    ts = str(df.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    core = f"SR-{TS[ts]}-BRPC-F"
    have = set(df.method.unique())
    rows = []
    for pair, ms, mt in (("M1 mixture", f"{core}:{strict}:M1", f"{core}:M1"), ("hard decision", f"{core}:{strict}", core)):
        if not {ms, mt} <= have:
            continue
        w = df[df.method.isin([ms, mt])].pivot(index="t", columns="method", values=["recall_on"] + SPLIT_METR).dropna()
        rev = df.drop_duplicates("t").set_index("t").revisit.reindex(w.index) == 1
        on_s, on_t = w["recall_on"][ms] == 1, w["recall_on"][mt] == 1
        classes = dict(zip(SPLIT_CLASSES, (on_s & on_t, ~on_s & on_t, on_s & ~on_t, ~on_s & ~on_t)))
        N = len(w)
        for cname, cm in classes.items():
            for vname, vm in zip(SPLIT_VISITS, (rev, ~rev)):
                k = (cm & vm).to_numpy()
                row = dict(pair=pair, cls=cname, visit=vname, n=int(k.sum()), share=float(k.sum()) / N)
                for metric in SPLIT_METR:
                    d = (w[metric][ms] - w[metric][mt]).to_numpy()
                    row[f"contrib_{metric}"] = float(d[k].sum()) / N
                    row[f"mean_{metric}"] = float(d[k].mean()) if k.any() else np.nan
                rows.append(row)
        row = dict(pair=pair, cls="total", visit="all", n=N, share=1.0)
        for metric in SPLIT_METR:
            d = (w[metric][ms] - w[metric][mt]).to_numpy()
            row[f"contrib_{metric}"] = row[f"mean_{metric}"] = float(d.mean())
        rows.append(row)
    a = pd.DataFrame(rows)
    if a.empty:
        return a
    a["seed"], a["phase"], a["tau_source"] = int(df.seed.iloc[0]), str(df.phase.iloc[0]), ts
    return a


def split_table(sp: pd.DataFrame, pair: str, col: str, digits: int, signed: bool = True, min_share: float = 0.0) -> str:
    """rows (tau_source, phase); one column per cell (class, visit) and, for contributions, the total.  Cells: mean over
    seeds with a 95% t-interval.  Cells in which no stream has a forecast are left out."""
    x = sp[sp.pair == pair]
    if x.empty:
        return "_no data_"
    cols = [("total", "all")] if col.startswith("contrib") else []
    cols += [(c, v) for c in SPLIT_CLASSES for v in SPLIT_VISITS]
    keep = [cv for cv in cols if x[(x.cls == cv[0]) & (x.visit == cv[1])].n.sum() > 0]
    recs = []
    for (ts, ph), g in x.groupby(["tau_source", "phase"]):
        for c, v in keep:
            y = g[(g.cls == c) & (g.visit == v)][col].dropna().to_numpy()
            if not len(y):
                continue
            mean, lo, hi, _ = ci95(y)
            cell = _cell(mean, lo, hi, digits) if signed else f"{mean:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]"
            recs.append(dict(tau_source=ts, phase=ph, col="total" if c == "total" else f"{c}, {v}", cell=cell))
    piv = pd.DataFrame(recs).pivot_table(index=["tau_source", "phase"], columns="col", values="cell", aggfunc="first", sort=False)
    order = ["total" if c == "total" else f"{c}, {v}" for c, v in keep]
    return to_md(_ordered(piv.reindex(columns=[c for c in order if c in piv.columns])))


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
    """rows in the order oracle, wcusum, bocpd; then phase; then the remaining index levels"""
    rank = {"oracle": 0, "wcusum": 1, "bocpd": 2}
    keys = [k if isinstance(k, tuple) else (k,) for k in piv.index]
    order = sorted(range(len(keys)), key=lambda i: (rank.get(keys[i][0], 9),) + tuple(str(v) for v in keys[i][1:]))
    return piv.iloc[order]


def _cell(mean, lo, hi, digits) -> str:
    return f"{mean:+.{digits}f} [{lo:+.{digits}f}, {hi:+.{digits}f}]"


class Tables:
    def __init__(self, agg: pd.DataFrame):
        self.wide: Dict[str, pd.DataFrame] = {}
        for metric in METR + METR_INT:
            if metric in agg.columns and agg[metric].notna().any():
                self.wide[metric] = agg.pivot_table(index=["tau_source", "phase", "seed", "subset"], columns=["variant", "head"], values=metric)
        self.rows: List[dict] = []

    def pair(self, label: str, A: Tuple[str, str], B: Tuple[str, str], metric: str, subset: str, section: str) -> List[dict]:
        w = self.wide.get(metric)
        if w is None or A not in w.columns or B not in w.columns:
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

    def combo(self, label: str, terms: Sequence[Tuple[float, Tuple[str, str]]], metric: str, subset: str, section: str) -> List[dict]:
        """Per seed the linear combination sum_i c_i * method_i (for example a difference of two differences), then
        the mean over seeds with a 95% t-interval."""
        w = self.wide.get(metric)
        if w is None or any(m not in w.columns for _, m in terms):
            return []
        x = w.xs(subset, level="subset")
        val = sum(c * x[m] for c, m in terms).dropna()
        out = []
        for (ts, ph), g in val.groupby(level=["tau_source", "phase"]):
            mean, lo, hi, n = ci95(g.to_numpy())
            out.append(dict(section=section, cmp=label, A=" ".join(f"{c:+g}*{'/'.join(m)}" for c, m in terms), B="", metric=metric,
                            subset=subset, tau_source=ts, phase=ph, diff=mean, lo=lo, hi=hi, n_seeds=n, wins=int((g > 0).sum()),
                            A_mean=float("nan"), B_mean=float("nan")))
        self.rows += out
        return out

    def combo_table(self, combos: Sequence[tuple], metric: str, subset: str, section: str, digits: int = 3) -> str:
        """combos: (column label, [(coefficient, (variant, head)), ...])."""
        recs = [r for lab, terms in combos for r in self.combo(lab, terms, metric, subset, section)]
        if not recs:
            return "_no data_"
        t = pd.DataFrame(recs)
        t["cell"] = [_cell(r["diff"], r["lo"], r["hi"], digits) for _, r in t.iterrows()]
        piv = t.pivot_table(index=["tau_source", "phase"], columns="cmp", values="cell", aggfunc="first", sort=False)
        return to_md(_ordered(piv.reindex(columns=[c[0] for c in combos if c[0] in piv.columns])))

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
        t["cell"] = [_cell(r["diff"], r["lo"], r["hi"], digits) for _, r in t.iterrows()]
        idx = ["tau_source", "phase"] + (["variant"] if by_variant else [])
        piv = t.pivot_table(index=idx, columns="cmp", values="cell", aggfunc="first", sort=False)
        return to_md(_ordered(piv.reindex(columns=[p[0] for p in pairs if p[0] in piv.columns])))

    def levels(self, heads: Sequence[Tuple[str, str]], metric: str, subset: str = "all", digits: int = 3, ci: bool = False,
               scale: float = 1.0) -> str:
        w = self.wide.get(metric)
        if w is None:
            return "_no data_"
        w = w.xs(subset, level="subset")
        recs = []
        for vh in heads:
            if vh not in w.columns:
                continue
            for (ts, ph), g in w[vh].dropna().groupby(level=["tau_source", "phase"]):
                mean, lo, hi, _ = ci95(g.to_numpy() * scale)
                cell = f"{mean:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]" if ci else f"{mean:.{digits}f}"
                recs.append(dict(tau_source=ts, phase=ph, method="/".join(vh), cell=cell))
        if not recs:
            return "_no data_"
        t = pd.DataFrame(recs)
        piv = t.pivot_table(index=["tau_source", "phase"], columns="method", values="cell", aggfunc="first", sort=False)
        return to_md(_ordered(piv.reindex(columns=["/".join(vh) for vh in heads if "/".join(vh) in piv.columns])))


def retr_table(rt: pd.DataFrame, group: str, metric: str, heads: Sequence[str], steps: Sequence[str], digits: int = 3) -> str:
    x = rt[(rt.group == group) & (rt.variant == "plain") & rt["head"].isin(heads) & rt.step.isin(steps)]
    recs = []
    for (ts, ph, hd, stp), g in x.groupby(["tau_source", "phase", "head", "step"]):
        mean, lo, hi, _ = ci95(g[metric].to_numpy())
        recs.append(dict(tau_source=ts, phase=ph, step=stp, head=hd, cell=f"{mean:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]"))
    if not recs:
        return "_no data_"
    piv = pd.DataFrame(recs).pivot_table(index=["tau_source", "phase", "step"], columns="head", values="cell", aggfunc="first", sort=False)
    return to_md(_ordered(piv.reindex(columns=[h for h in heads if h in piv.columns])))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="folder written by --profile p2s2")
    ap.add_argument("--ref", nargs="*", default=[], help="folders with other heads on the same streams (p2s2b, step 1)")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    root = Path(a.dir)
    out = root / "summary"
    out.mkdir(parents=True, exist_ok=True)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    tuned = prof.get("tuned", {})
    m = int(tuned.get("m", 6))
    alts = [al["name"] for al in tuned.get("alt", [])]
    folders = [root] + [Path(r) for r in a.ref]
    files, rfiles = [], []
    for folder in folders:
        # only passes with a particle-specific local learner (plain or reflected) are used here
        files += [f for f in sorted(glob.glob(str(folder / "raw" / "*.csv.gz"))) if "_PS-" in Path(f).name]
        rfiles += [f for f in sorted(glob.glob(str(folder / "retr" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    strict = alts[0] if alts else "e0.45"
    sfiles = [f for f in files if not Path(f).name.endswith(f"{REFL}.csv.gz")]      # the split is made without reflection
    if a.workers > 1:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            parts = list(ex.map(agg_file, [(f, m) for f in files], chunksize=8))
            rparts = list(ex.map(retr_file, [(f, m) for f in rfiles], chunksize=8))
            sparts = list(ex.map(split_file, [(f, strict) for f in sfiles], chunksize=8))
    else:
        parts = [agg_file((f, m)) for f in files]
        rparts = [retr_file((f, m)) for f in rfiles]
        sparts = [split_file((f, strict)) for f in sfiles]
    agg = pd.concat([p for p in parts if len(p)], ignore_index=True)
    # the same (variant, head) can come from several folders: compare, then merge (first value present per column)
    key = ["tau_source", "phase", "seed", "subset", "variant", "head"]
    dup = agg[agg.duplicated(key, keep=False) & (agg.subset == "all")]
    spread = dup.groupby(key).ls_joint.agg(lambda v: v.max() - v.min()) if len(dup) else pd.Series(dtype=float)
    gap = float(spread.max()) if len(spread) else float("nan")
    dup_heads = sorted(set(dup["head"])) if len(dup) else []
    agg = agg.groupby(key, sort=False).first().reset_index()
    agg.to_csv(out / "s2_agg.csv", index=False)
    T = Tables(agg)
    n_seeds = agg.seed.nunique()
    P, R = "plain", "refl"
    have_int = "sd_pred" in T.wide
    md: List[str] = [f"# Step 2 summary tables for `{root.as_posix()}`", "",
                     f"Seeds: {n_seeds} | tuned: `{json.dumps(tuned)}` | cells: mean paired difference [95% t-interval] over seeds", "",
                     f"Other folders: {', '.join('`' + Path(r).as_posix() + '`' for r in a.ref) or 'none'}. Methods that occur in more than "
                     f"one folder ({', '.join(dup_heads) or 'none'}): {len(spread)} stream means compared, largest absolute difference in "
                     f"ls_joint {gap:.3g}.", "",
                     "Method names: `variant/head`. Variant `plain` = step 1 code path, `refl` = theta random walk reflected "
                     "into [0, 3] for every learner of the pass. Heads: `PS` restart baseline, `M0` recall with the hard decision, "
                     "`M1` recall in the M1 mixture, `wseg` = pool weighted by all batches of the current segment, `nomatch` = "
                     "history pool without matching, `rand` = random-history control (same batches, same number of entrances, same "
                     "weights, entrances drawn at random), `R2each`/`R2lab` continued recall, `ctrl` two restart learners in the "
                     f"mixture; the prefix `{strict}:` is the strict threshold.", "",
                     "Subsets: `rev3` / `first3` = forecasts of batches 2 to 4 of a true revisit / first visit; `pos1` = the first batch "
                     f"of a true segment; `firstm` = batches 2 to {m + 1}; `late` = batches 9 and later; `det3` = the first three "
                     "forecasts after a restart of the local learner (`det3_change` after a restart within 2 batches of a true change, "
                     "`det3_false` after a false alarm), `det_late` = the fourth forecast after a restart and later; `rev3_before` / "
                     "`rev3_after` = the `rev3` forecasts made before / after the local learner restarted on the revisit.", ""]
    DG = {"ls_joint": 3, "crps": 4, "rmse_f": 4, "rmse_y": 4, "theta_err": 4, "low": 3, "sd_pred": 4, "cov90": 3, "cov50": 3,
          "cov90_g": 3, "cov50_g": 3}

    # ------------------------------------------------------------------ 0. main table
    md += ["## 0. Main table: the two metrics fixed in advance", "",
           "Primary 1: joint log score per point over all forecasts. Primary 2: RMSE of the forecast mean against the noiseless "
           "curve on `rev3`. Without reflection (the step 1 code path).", ""]
    main_heads = ["M1", f"{strict}:M1", "nomatch:M1", "rand:M1", f"{strict}:rand:M1", "wseg:M1", f"{strict}:wseg:M1", "nomatch:wseg:M1"]
    hard_heads = ["M0", f"{strict}", "nomatch", "rand", f"{strict}:rand", "wseg", f"{strict}:wseg", "nomatch:wseg"]
    contrasts = [("M1 - rand:M1", "M1", "rand:M1"), (f"{strict}:M1 - {strict}:rand:M1", f"{strict}:M1", f"{strict}:rand:M1"),
                 ("M1 - nomatch:M1", "M1", "nomatch:M1"), (f"{strict}:M1 - nomatch:M1", f"{strict}:M1", "nomatch:M1"),
                 (f"{strict}:M1 - M1", f"{strict}:M1", "M1"), ("rand:M1 - nomatch:M1", "rand:M1", "nomatch:M1"),
                 (f"{strict}:rand:M1 - rand:M1", f"{strict}:rand:M1", "rand:M1")]
    hard_contrasts = [("M0 - rand", "M0", "rand"), (f"{strict} - {strict}:rand", f"{strict}", f"{strict}:rand"),
                      ("M0 - nomatch", "M0", "nomatch"), (f"{strict} - nomatch", f"{strict}", "nomatch"), (f"{strict} - M0", f"{strict}", "M0")]
    for metric, sname, title in (("ls_joint", "all", "primary 1, ls_joint over all forecasts"), ("rmse_f", "rev3", "primary 2, rmse_f on rev3")):
        md += [f"### main table, {title}: each method minus the restart baseline (M1 mixture)", "",
               T.table([(h, (P, h), (P, "PS")) for h in main_heads], metric, sname, "main: method - PS", DG[metric]), "",
               f"### main table, {title}: contrasts between methods (M1 mixture)", "",
               T.table([(c[0], (P, c[1]), (P, c[2])) for c in contrasts], metric, sname, "main: contrasts", DG[metric]), "",
               f"### main table, {title}: each method minus the restart baseline (hard decision)", "",
               T.table([(h, (P, h), (P, "PS")) for h in hard_heads], metric, sname, "main: method - PS, hard decision", DG[metric]), "",
               f"### main table, {title}: contrasts between methods (hard decision)", "",
               T.table([(c[0], (P, c[1]), (P, c[2])) for c in hard_contrasts], metric, sname, "main: contrasts, hard decision", DG[metric]), "",
               f"### main table, {title}: levels", "",
               T.levels([(P, h) for h in ["PS"] + main_heads], metric, sname, DG[metric], ci=True), ""]
    # primary 2 by detection state (secondary): with detected tau some rev3 forecasts are made before the restart
    nn = agg[(agg.variant == P) & (agg["head"] == "PS") & agg.subset.isin(["rev3"] + REV3_SPLIT)].pivot_table(
        index=["tau_source", "phase", "seed"], columns="subset", values="n").fillna(0.0)
    if "rev3" in nn.columns:
        recs = []
        for sub in REV3_SPLIT:
            if sub not in nn.columns:
                continue
            for (ts, ph), g in (nn[sub] / nn["rev3"]).groupby(level=["tau_source", "phase"]):
                mean, lo, hi, _ = ci95(g.to_numpy())
                recs.append(dict(tau_source=ts, phase=ph, subset=sub, cell=f"{mean:.3f} [{lo:.3f}, {hi:.3f}]"))
        if recs:
            piv = pd.DataFrame(recs).pivot_table(index=["tau_source", "phase"], columns="subset", values="cell", aggfunc="first", sort=False)
            md += ["### primary 2 by detection state: share of the rev3 forecasts made before and after the restart", "",
                   "`rev3_before`: the local learner has not restarted since the true change (the forecast is still made by the "
                   "learner of the previous segment); `rev3_after`: it has. With oracle tau every rev3 forecast is after the restart.", "",
                   to_md(_ordered(piv.reindex(columns=[c for c in REV3_SPLIT if c in piv.columns]))), ""]
    for sname in REV3_SPLIT:
        for metric in ("rmse_f", "ls_joint"):
            md += [f"### primary 2 by detection state, {metric} on {sname}: each method minus the restart baseline (M1 mixture)", "",
                   T.table([(h, (P, h), (P, "PS")) for h in main_heads], metric, sname, "main by detection state: method - PS", DG[metric]), "",
                   f"### primary 2 by detection state, {metric} on {sname}: contrasts between methods (M1 mixture)", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in contrasts], metric, sname, "main by detection state: contrasts", DG[metric]), ""]
        md += [f"### primary 2 by detection state, rmse_f on {sname}: each method minus the restart baseline (hard decision)", "",
               T.table([(h, (P, h), (P, "PS")) for h in hard_heads], "rmse_f", sname, "main by detection state: method - PS, hard decision", DG["rmse_f"]), ""]

    # ------------------------------------------------------------------ 0b. random-history control
    md += ["## 0b. Random-history control: the method minus its control", "",
           "The control pools, at every batch where the method pools k entrances with weights q, k entrances with the same weights "
           "drawn at random from all entrances available at that batch; where the method has no match the control has no recall. "
           "The mixture rule and its start weight are the same.", ""]
    ctl = [("M1 - rand:M1", "M1", "rand:M1"), (f"{strict}:M1 - {strict}:rand:M1", f"{strict}:M1", f"{strict}:rand:M1"),
           ("M0 - rand", "M0", "rand"), (f"{strict} - {strict}:rand", f"{strict}", f"{strict}:rand")]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low"):
        md += [f"### method minus random-history control, {metric} (all forecasts)", "",
               T.table([(c[0], (P, c[1]), (P, c[2])) for c in ctl], metric, "all", "random control: all", DG[metric]), ""]
    for sname in ["revisit", "first", "pos1", "rev3", "first3", "firstm", "late"] + STATE_SUBSETS + RESTART_SUBSETS + REV3_SPLIT:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### method minus random-history control, {metric}, subset {sname}", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in ctl], metric, sname, "random control: by subset", DG[metric]), ""]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err"):
        md += [f"### random-history control against the baseline and the pool without matching, {metric} (all forecasts)", "",
               T.table([("rand:M1 - PS", (P, "rand:M1"), (P, "PS")), (f"{strict}:rand:M1 - PS", (P, f"{strict}:rand:M1"), (P, "PS")),
                        ("rand:M1 - nomatch:M1", (P, "rand:M1"), (P, "nomatch:M1")),
                        (f"{strict}:rand:M1 - nomatch:M1", (P, f"{strict}:rand:M1"), (P, "nomatch:M1"))], metric, "all",
                       "random control: against PS and nomatch", DG[metric]), ""]

    # ------------------------------------------------------------------ 0c. strict against tuned threshold
    md += ["## 0c. Strict against tuned threshold: what the choice of entrances adds, and what the rest adds", "",
           f"Identity per seed: (`{strict}:M1` - `M1`) = [(`{strict}:M1` - `{strict}:rand:M1`) - (`M1` - `rand:M1`)] + (`{strict}:rand:M1` - "
           "`rand:M1`). The first part is how much more the choice of entrances by distance is worth at the strict threshold than "
           "at the tuned one. The second part is the difference between the two thresholds when both pool randomly drawn "
           "entrances: it holds what differs in when history is borrowed, how many entrances are pooled and how concentrated the "
           "weights are, with the content made uninformative.", ""]
    dec = [(f"{strict}:M1 - M1", [(1, (P, f"{strict}:M1")), (-1, (P, "M1"))]),
           ("choice of entrances", [(1, (P, f"{strict}:M1")), (-1, (P, f"{strict}:rand:M1")), (-1, (P, "M1")), (1, (P, "rand:M1"))]),
           ("when, how many, how concentrated", [(1, (P, f"{strict}:rand:M1")), (-1, (P, "rand:M1"))]),
           (f"{strict}:M1 - {strict}:rand:M1", [(1, (P, f"{strict}:M1")), (-1, (P, f"{strict}:rand:M1"))]),
           ("M1 - rand:M1", [(1, (P, "M1")), (-1, (P, "rand:M1"))])]
    dec0 = [(f"{strict} - M0", [(1, (P, f"{strict}")), (-1, (P, "M0"))]),
            ("choice of entrances", [(1, (P, f"{strict}")), (-1, (P, f"{strict}:rand")), (-1, (P, "M0")), (1, (P, "rand"))]),
            ("when, how many, how concentrated", [(1, (P, f"{strict}:rand")), (-1, (P, "rand"))]),
            (f"{strict} - {strict}:rand", [(1, (P, f"{strict}")), (-1, (P, f"{strict}:rand"))]),
            ("M0 - rand", [(1, (P, "M0")), (-1, (P, "rand"))])]
    for sname in ["all", "rev3", "revisit", "first3", "first", "pos1", "det3", "det_late", "undetected"] + REV3_SPLIT:
        for metric in ("rmse_f", "ls_joint"):
            md += [f"### strict against tuned threshold in two parts (M1 mixture), {metric}, subset {sname}", "",
                   T.combo_table(dec, metric, sname, "strict against tuned: two parts", DG[metric]), ""]
    for sname in ["all", "rev3", "first3"]:
        for metric in ("rmse_f", "ls_joint"):
            md += [f"### strict against tuned threshold in two parts (hard decision), {metric}, subset {sname}", "",
                   T.combo_table(dec0, metric, sname, "strict against tuned: two parts, hard decision", DG[metric]), ""]

    # the same difference split over the forecasts by which of the two heads is borrowing
    sp = pd.concat([p for p in sparts if len(p)], ignore_index=True) if any(len(p) for p in sparts) else pd.DataFrame()
    if len(sp):
        sp = sp.drop_duplicates(["tau_source", "phase", "seed", "pair", "cls", "visit"], keep="first")
        sp.to_csv(out / "s2_split.csv", index=False)
        md += ["### strict minus tuned threshold, split by which of the two is borrowing", "",
               "Every forecast is put into one cell by whether the strict head and the tuned head forecast with history at that "
               "batch (`recall_on`) and by whether the true segment is a revisit or a first visit. The contribution of a cell is "
               "(forecasts in the cell / forecasts of the stream) x (mean difference strict minus tuned in the cell); the "
               "contributions sum to the difference over all forecasts (`total`). A head that is not borrowing forecasts with the "
               "local learner, so in the cells \"only tuned borrows\" the strict head equals the restart baseline and the "
               "difference is the baseline minus the tuned head. Cells without any forecast are left out.", ""]
        for pair in ("M1 mixture", "hard decision"):
            md += [f"#### split by who borrows ({pair}): share of the forecasts", "", split_table(sp, pair, "share", 3, signed=False), ""]
            for metric in SPLIT_METR:
                md += [f"#### split by who borrows ({pair}): contribution to the difference in {metric}", "",
                       split_table(sp, pair, f"contrib_{metric}", DG[metric]), "",
                       f"#### split by who borrows ({pair}): mean difference in {metric} inside the cell", "",
                       split_table(sp, pair, f"mean_{metric}", DG[metric]), ""]

    # ------------------------------------------------------------------ 0d. intervals
    if have_int:
        md += ["## 0d. Prediction interval width and coverage", "",
               "`sd_pred`: predictive standard deviation per point, averaged over the points of a batch; the width of the central 90% "
               f"interval of the moment-matched Gaussian is {2 * Z90:.2f} x sd_pred. `cov90` / `cov50`: share of observed points "
               "inside the exact mixture's central 90% / 50% interval (from the exact marginal CDF at the observation). "
               "`cov90_g`: the same for the moment-matched Gaussian interval. Nominal values 0.90 and 0.50. Levels are the mean "
               "over seeds with a 95% t-interval.", ""]
        int_heads = ["PS", "M0", "M1", f"{strict}", f"{strict}:M1", "nomatch", "nomatch:M1", "rand:M1", f"{strict}:rand:M1"]
        for sname in ["det3", "det3_change", "det3_false", "det_late", "undetected", "all", "rev3", "first3", "pos1"]:
            md += [f"### intervals, subset {sname}: width of the 90% interval (moment-matched Gaussian)", "",
                   T.levels([(P, h) for h in int_heads], "sd_pred", sname, 3, ci=True, scale=2 * Z90), ""]
            for metric in ("cov90", "cov50", "cov90_g"):
                md += [f"### intervals, subset {sname}: {metric}", "", T.levels([(P, h) for h in int_heads], metric, sname, 3, ci=True), ""]
            for metric in ("sd_pred", "cov90"):
                md += [f"### intervals, subset {sname}: {metric}, each method minus the restart baseline", "",
                       T.table([(h, (P, h), (P, "PS")) for h in int_heads[1:]], metric, sname, "intervals: method - PS", DG[metric]), ""]
            for metric in ("ls_joint", "rmse_f"):
                md += [f"### intervals, subset {sname}: {metric}, each method minus the restart baseline", "",
                       T.table([(h, (P, h), (P, "PS")) for h in int_heads[1:]], metric, sname, "intervals: scores on the same subsets", DG[metric]), ""]

    # ------------------------------------------------------------------ 0e. retrieval accuracy
    rt = pd.concat([p for p in rparts if len(p)], ignore_index=True) if any(len(p) for p in rparts) else pd.DataFrame()
    if len(rt):
        rt = rt.drop_duplicates(["tau_source", "phase", "seed", "variant", "head", "group", "step"], keep="first")
        rt.to_csv(out / "s2_retr.csv", index=False)
        rh = ["M0", "rand", f"{strict}", f"{strict}:rand", "nomatch"]
        steps = ["n=1", f"n={m}", "all"]
        md += ["## 0e. Retrieval accuracy (true regime labels, used for evaluation only)", "",
               "One row per search step (a batch of the search phase with at least one entrance available). Heads are named by "
               f"their hard-decision head (`M0` = tuned threshold, `{strict}` = strict threshold); the M1 mixture uses the same "
               "search. `borrowed`: share of search steps with a match, that is, with a recalled learner built. `corr_w`: weight "
               "of the pooled entrances that belong to the current true regime, 0 when nothing is borrowed. `corr_w_borrowed`: the "
               "same over the steps with a match only. \"Correct history exists\": at least one available entrance belongs to the "
               "current true regime. A first visit can have correct history only when the local learner restarted inside it. "
               "`sel_Dtrue`: distance between the noiseless curves of the pooled entrances and of the current segment (weighted "
               "by the pooling weights; steps with a match); `min_Dtrue` / `mean_Dtrue`: the same for the closest / the average "
               "available entrance; `sel_age`: weighted number of batches between the pooled entrances and the start of the "
               "current detected segment.", ""]
        dist = [c for c in ("sel_Dtrue", "min_Dtrue", "mean_Dtrue", "sel_age") if c in rt.columns]
        for group, metrics in (("revisit, correct history exists", ["share", "borrowed", "corr_w", "corr_w_borrowed", "top1_reg_ok", "n_sel"] + dist),
                               ("first visit, no correct history", ["share", "borrowed", "n_sel"] + dist),
                               ("revisit, no correct history", ["share", "borrowed"]),
                               ("first visit, correct history exists", ["share", "borrowed", "corr_w"])):
            for metric in metrics:
                md += [f"### retrieval, {group}: {metric}", "",
                       retr_table(rt, group, metric, rh, steps, 2 if metric == "n_sel" else 1 if metric == "sel_age" else 3), ""]

    # ------------------------------------------------------------------ 1. reflection
    md += ["## 1. Factor: theta random walk reflected into [0, 3]", ""]
    heads1 = ["PS", "M0", "M1", f"{strict}", f"{strict}:M1", "nomatch:M1", "R2each", "ctrl"]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low"):
        md += [f"### reflection, each method against itself without reflection, {metric} (all forecasts)", "",
               T.table([(h, (R, h), (P, h)) for h in heads1], metric, "all", "refl: method against itself", DG[metric]), ""]
    for sname in ("revisit", "first", "pos1", "rev3", "firstm", "late"):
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
    for sname in STATE_SUBSETS + ["revisit", "first", "pos1", "rev3"]:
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
    for sname in ["revisit", "first", "pos1", "rev3", "first3", "firstm", "late"] + STATE_SUBSETS + RESTART_SUBSETS:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### wseg against the same head with the default weighting, {metric}, subset {sname} (without reflection)", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in cmp2 if ":M1" in c[0]], metric, sname, "wseg: head against itself, by subset",
                           DG[metric]), ""]
    cmp2b = [("wseg:M1 - PS", "wseg:M1", "PS"), (f"{strict}:wseg:M1 - PS", f"{strict}:wseg:M1", "PS"),
             ("nomatch:wseg:M1 - PS", "nomatch:wseg:M1", "PS"), ("wseg:M1 - nomatch:M1", "wseg:M1", "nomatch:M1"),
             ("nomatch:wseg:M1 - M1", "nomatch:wseg:M1", "M1"), (f"nomatch:wseg:M1 - {strict}:M1", "nomatch:wseg:M1", f"{strict}:M1"),
             (f"nomatch:wseg:M1 - {strict}:wseg:M1", "nomatch:wseg:M1", f"{strict}:wseg:M1"),
             ("nomatch:wseg:M1 - wseg:M1", "nomatch:wseg:M1", "wseg:M1")]
    for metric in ("ls_joint", "rmse_f", "crps", "theta_err"):
        md += [f"### wseg heads against the baseline and against the other pools, {metric} (all forecasts; both variants)", "",
               T.table(cmp2b, metric, "all", "wseg: against baseline and other pools", DG[metric], by_variant=True), ""]
    for sname in STATE_SUBSETS + ["rev3"]:
        for metric in ("ls_joint", "rmse_f"):
            md += [f"### wseg heads against the baseline and against the other pools, {metric}, subset {sname} (without reflection)", "",
                   T.table([(c[0], (P, c[1]), (P, c[2])) for c in cmp2b], metric, sname, "wseg: against baseline and other pools, by subset",
                           DG[metric]), ""]

    # ------------------------------------------------------------------ 3. levels
    md += ["## 3. Levels (mean over seeds of the per-stream mean, all forecasts)", ""]
    order = ["PS", "M0", "M1", "wseg", "wseg:M1", f"{strict}", f"{strict}:M1", f"{strict}:wseg", f"{strict}:wseg:M1", "nomatch", "nomatch:M1",
             "nomatch:wseg", "nomatch:wseg:M1", "rand", "rand:M1", f"{strict}:rand", f"{strict}:rand:M1", "R2each", f"{strict}:R2lab",
             f"{strict}:R2each", "ctrl"]
    for v in (P, R):
        for metric in ("ls_joint", "rmse_f", "crps", "theta_err", "low", "recall_on"):
            md += [f"### levels, {v}, {metric}", "", T.levels([(v, h) for h in order], metric, "all", 3 if metric in ("ls_joint", "low", "recall_on") else 4), ""]
    md += ["### share of forecasts made with recall on, by subset (without reflection)", ""]
    for sname in ("revisit", "first", "rev3", "first3"):
        md += [f"#### recall_on, subset {sname}", "",
               T.levels([(P, h) for h in ("M0", f"{strict}", "nomatch", "rand", f"{strict}:rand")], "recall_on", sname, 3, ci=True), ""]
    md += ["### weight of the recalled learner in the M1 mixture, by subset (without reflection)", "",
           "Mean of the mixture weight used for the forecast, over the forecasts made with a recalled learner in the mixture.", ""]
    for sname in ("revisit", "first", "rev3", "first3", "late"):
        md += [f"#### pi_rec, subset {sname}", "",
               T.levels([(P, h) for h in ("M1", f"{strict}:M1", "nomatch:M1", "rand:M1", f"{strict}:rand:M1")], "pi_rec", sname, 3, ci=True), ""]

    pd.DataFrame(T.rows).drop_duplicates().to_csv(out / "s2_paired.csv", index=False)

    # ------------------------------------------------------------------ 4. detection and cost
    runs = pd.DataFrame([r for folder in folders for r in run_rows(folder)])
    if len(runs):
        runs.to_csv(out / "s2_runs.csv", index=False)
        det = runs.groupby(["folder", "tau_source", "local", "phase"])[["n_true", "n_detected", "detected_within2", "false_alarm_share",
                                                                        "wall_s", "heads_s", "n_heads", "peak_rss_mb"]].mean().round(2)
        md += ["## 4. Detection and cost per stream (means over seeds)", "", to_md(det), ""]
        for folder in folders:
            here = runs[runs.folder == folder.as_posix()]
            if len(here):
                md += [f"Forecast-timing audit in `{folder.as_posix()}`: {int(here.n_scored.sum())} scored batches in {len(here)} streams, "
                       f"state changed only after scoring in every one: {bool(here.audit_ok.all())}.", ""]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", out / "tables.md")


if __name__ == "__main__":
    main()
