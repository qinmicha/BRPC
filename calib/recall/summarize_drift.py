"""Tables for the slow-drift scenario of P2 step 2 (profile p2s2d).

    python -m calib.recall.summarize_drift --dir figs/recall/s02/drift --ref figs/recall/s02/step2b

``--dir``: folder written by ``--profile p2s2d`` (every regime's a2 moves with global time, see MRConfig.drift).
``--ref``: folder written by ``--profile p2s2b``: the same heads on the same streams without drift (same
segment order, segment lengths, batch designs and noise draws).  Writes <dir>/summary/drift_tables.md,
drift_seg.csv (one row per stream, true revisit segment and method) and drift_paired.csv.

Question: does history go stale?  Every true revisit segment has a gap, the number of batches between the
end of the previous visit of the same regime and its own first batch.  The gain from borrowing history in a
segment is the method's score minus the restart baseline's score on the same forecasts.  It is reported by
gap, without and with drift, and as the paired difference "with drift minus without" (the same segment of
the same seed).  Order of averaging: forecasts of a segment, then the segments of a gap group within a seed,
then seeds (mean and 95% t-interval over seeds).  Tau sources and phase modes are never pooled.

Scores per segment:
  rmse3   rmse_f, mean over the first three forecasts made after the first batch of the revisit was observed
          (batches 2 to 4 of the segment; the second metric fixed in advance for the main experiment)
  ls3     ls_joint, mean over the same forecasts
  ls_seg  ls_joint, mean over all forecasts of the segment
  rmse3a  rmse_f, mean over those of the three rmse3 forecasts that were made after the local learner had
          restarted on the revisit (n_det <= n_true); a segment without such a forecast is left out.  With
          oracle tau it equals rmse3.
"""
from __future__ import annotations

import argparse
import glob
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

from calib.recall.analysis import ci95
from calib.recall.multiregime import MRConfig, drift_shift, drift_signs, sample_regimes
from calib.recall.summarize import to_md
from calib.recall.summarize_s2 import TS, parse_method

GAP_EDGES = [32, 71, 144]            # quartiles of the gap over the revisits of the 30 test streams (2,100 revisits)
GAP_NAMES = ["gap <= 32", "32 < gap <= 71", "71 < gap <= 144", "gap > 144"]
SHIFT_EDGES = [0.1, 0.3, 0.6]        # a2 shift of the regime since the end of its previous visit
SHIFT_NAMES = ["shift <= 0.1", "0.1 < shift <= 0.3", "0.3 < shift <= 0.6", "shift > 0.6"]
GAIN_SCORES = ["rmse3", "ls3", "ls_seg", "rmse3a"]        # scores whose gain against the restart baseline is tabulated
SCORES = GAIN_SCORES + ["on3", "pi3"]


def seg_file(arg) -> pd.DataFrame:
    path, label = arg
    cols = ["method", "seed", "phase", "tau_source", "t", "seg", "reg", "seg_len", "n_true", "n_det", "revisit", "ls_joint", "rmse_f",
            "recall_on", "pi_rec", "drift"]
    df = pd.read_csv(path, usecols=lambda c: c in cols)
    ts = str(df.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    seed, phase = int(df.seed.iloc[0]), str(df.phase.iloc[0])
    rate = float(df.drift.iloc[0]) if "drift" in df.columns else 0.0
    # segment table from the stream itself (segments are contiguous; batch 0 has no forecast row)
    sg = df[df.method == df.method.iloc[0]].drop_duplicates("seg")[["seg", "reg", "seg_len", "revisit"]].sort_values("seg").reset_index(drop=True)
    sg["tau"] = sg.seg_len.cumsum() - sg.seg_len
    cfg = MRConfig(drift=rate)
    regs = sample_regimes(cfg, np.random.default_rng([seed, 11]))          # the regimes of the stream (first draws of make_stream)
    signs = drift_signs(seed, regs)
    last_end, gap, shift = {}, [], []
    for r in sg.itertuples():
        if r.reg in last_end:
            te = last_end[r.reg]
            gap.append(r.tau - te - 1)
            shift.append(abs(drift_shift(cfg, regs[r.reg], float(signs[r.reg]), int(r.tau))
                             - drift_shift(cfg, regs[r.reg], float(signs[r.reg]), int(te))))
        else:
            gap.append(-1); shift.append(np.nan)
        last_end[r.reg] = r.tau + r.seg_len - 1
    sg["gap"], sg["shift"] = gap, shift
    sg = sg[(sg.revisit == 1) & (sg.gap >= 0)]
    x = df[df.seg.isin(sg.seg)]
    e3 = x[(x.n_true >= 2) & (x.n_true <= 4)]
    a = e3.groupby(["method", "seg"]).agg(rmse3=("rmse_f", "mean"), ls3=("ls_joint", "mean"), on3=("recall_on", "mean"),
                                         pi3=("pi_rec", "mean"), n3=("t", "size"))
    a["ls_seg"] = x.groupby(["method", "seg"]).ls_joint.mean()
    a["rmse3a"] = e3[e3.n_det <= e3.n_true].groupby(["method", "seg"]).rmse_f.mean()      # NaN when none of the three is after the restart
    a = a.reset_index().merge(sg[["seg", "reg", "seg_len", "gap", "shift", "tau"]], on="seg")
    vh = [parse_method(mm, ts) for mm in a.method]
    a["head"] = [h for _, h in vh]
    a = a[[v == "plain" for v, _ in vh]].copy()
    a["seed"], a["phase"], a["tau_source"], a["run"], a["rate"] = seed, phase, ts, label, rate
    return a


def retr_seg_file(arg) -> pd.DataFrame:
    """Per true revisit segment and head: search steps with a match, number of pooled entrances, weight on the regime."""
    path, label = arg
    r = pd.read_csv(path)
    if r.empty or "sel_corr_w" not in r.columns:
        return pd.DataFrame()
    if "event" in r.columns:
        r = r[r.event.isna()]
    ts = str(r.tau_source.iloc[0])
    if ts not in TS:
        return pd.DataFrame()
    r = r[r.revisit == 1]
    spec = dict(borrowed=("Qsize", lambda v: float((v > 0).mean())), n_sel=("n_sel", "mean"), corr_w=("sel_corr_w", "mean"), steps=("n", "size"))
    if "sel_Dtrue" in r.columns:
        spec.update(sel_Dtrue=("sel_Dtrue", "mean"), min_Dtrue=("min_Dtrue", "mean"), mean_Dtrue=("mean_Dtrue", "mean"), sel_age=("sel_age", "mean"))
    g = r.groupby(["head", "seg_true_start"]).agg(**spec).reset_index()
    vh = [parse_method(h, ts) for h in g["head"]]
    g["head"] = [h for _, h in vh]
    g = g[[v == "plain" for v, _ in vh]].copy()
    g = g.rename(columns={"seg_true_start": "tau"})
    g["seed"], g["phase"], g["tau_source"], g["run"] = int(r.seed.iloc[0]), str(r.phase.iloc[0]), ts, label
    return g


def _cell(v, digits, signed=True) -> str:
    mean, lo, hi, _ = ci95(np.asarray(v, float))
    f = f"+.{digits}f" if signed else f".{digits}f"
    return f"{mean:{f}} [{lo:{f}}, {hi:{f}}]"


def by_group(d: pd.DataFrame, value: str, group: str, names: List[str], digits: int, signed: bool = True, rows=None) -> str:
    """d: one row per (tau_source, phase, seed, group value, row label ``col``) with the per-seed mean in ``value``.
    ``rows``: order of the row labels within a tau source and phase mode."""
    recs = []
    for (ts, ph, col, g), x in d.groupby(["tau_source", "phase", "col", group], observed=True):
        recs.append(dict(tau_source=ts, phase=ph, col=col, group=g, cell=_cell(x[value].dropna(), digits, signed)))
    if not recs:
        return "_no data_"
    t = pd.DataFrame(recs)
    piv = t.pivot_table(index=["tau_source", "phase", "col"], columns="group", values="cell", aggfunc="first", sort=False)
    piv = piv.reindex(columns=[n for n in names if n in piv.columns])
    rank = {"oracle": 0, "wcusum": 1, "bocpd": 2}
    pos = {r: i for i, r in enumerate(rows or [])}
    order = sorted(range(len(piv)), key=lambda i: (rank.get(piv.index[i][0], 9), str(piv.index[i][1]), pos.get(piv.index[i][2], 99), str(piv.index[i][2])))
    return to_md(piv.iloc[order])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="folder written by --profile p2s2d (with drift)")
    ap.add_argument("--ref", required=True, help="folder written by --profile p2s2b (same streams without drift)")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    root, ref = Path(a.dir), Path(a.ref)
    out = root / "summary"
    out.mkdir(parents=True, exist_ok=True)
    prof = json.loads((root / "profile.json").read_text()) if (root / "profile.json").exists() else {}
    tuned = prof.get("tuned", {})
    strict = (tuned.get("alt") or [{"name": "e0.45"}])[0]["name"]
    jobs = [(f, "drift") for f in sorted(glob.glob(str(root / "raw" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    jobs += [(f, "nodrift") for f in sorted(glob.glob(str(ref / "raw" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    rjobs = [(f, "drift") for f in sorted(glob.glob(str(root / "retr" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    rjobs += [(f, "nodrift") for f in sorted(glob.glob(str(ref / "retr" / "*.csv.gz"))) if "_PS-" in Path(f).name]
    if a.workers > 1:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            parts = list(ex.map(seg_file, jobs, chunksize=8))
            rparts = list(ex.map(retr_seg_file, rjobs, chunksize=8))
    else:
        parts, rparts = [seg_file(j) for j in jobs], [retr_seg_file(j) for j in rjobs]
    S = pd.concat([p for p in parts if len(p)], ignore_index=True)
    # keep the streams present in both runs
    both = S.groupby(["tau_source", "phase", "seed"]).run.nunique()
    both = both[both == 2].reset_index()[["tau_source", "phase", "seed"]]
    S = S.merge(both, on=["tau_source", "phase", "seed"])
    S["gap_group"] = pd.Categorical.from_codes(np.searchsorted(GAP_EDGES, S.gap.to_numpy(), side="left"), GAP_NAMES, ordered=True)
    S.to_csv(out / "drift_seg.csv", index=False)
    rate = float(S[S.run == "drift"].rate.iloc[0])
    key = ["tau_source", "phase", "seed", "seg"]
    ps = S[S["head"] == "PS"].set_index(["run"] + key)[GAIN_SCORES]
    heads_m1 = ["M1", f"{strict}:M1", "nomatch:M1", "rand:M1", f"{strict}:rand:M1"]
    heads_m0 = ["M0", f"{strict}", "nomatch", "rand", f"{strict}:rand"]

    # gain of every head against the restart baseline, per segment and run
    G = S[S["head"] != "PS"].copy()
    base = ps.reindex(pd.MultiIndex.from_frame(G[["run"] + key])).to_numpy()
    for i, sc in enumerate(GAIN_SCORES):
        G["g_" + sc] = G[sc].to_numpy() - base[:, i]
    gd, gn = G[G.run == "drift"], G[G.run == "nodrift"]
    # paired at segment level: the same segment of the same seed with and without drift
    PD_ = gd.merge(gn[key + ["head"] + ["g_" + sc for sc in GAIN_SCORES] + ["on3", "pi3"]], on=key + ["head"], suffixes=("", "_nd"))
    for sc in GAIN_SCORES:
        PD_["dd_" + sc] = PD_["g_" + sc] - PD_["g_" + sc + "_nd"]
    PD_["shift_group"] = pd.Categorical.from_codes(np.searchsorted(SHIFT_EDGES, PD_["shift"].to_numpy(), side="left"), SHIFT_NAMES, ordered=True)
    n_seg = S[(S.run == "drift") & (S["head"] == "PS")].groupby("gap_group", observed=True).size()
    sh = S[(S.run == "drift") & (S["head"] == "PS") & (S.tau_source == S.tau_source.iloc[0]) & (S.phase == S.phase.iloc[0])]
    shq = sh.groupby("gap_group", observed=True)["shift"].quantile([0.1, 0.5, 0.9]).unstack().round(3)

    def per_seed(frame, value, group, heads):
        x = frame[frame["head"].isin(heads)]
        d = x.groupby(["tau_source", "phase", "seed", "head", group], observed=True)[value].mean().reset_index()
        return d.rename(columns={"head": "col"})

    def block(title, frame, value, heads, digits, group="gap_group", names=GAP_NAMES, signed=True):
        d = per_seed(frame, value, group, heads)
        return [f"### {title}", "", by_group(d, value, group, names, digits, signed, rows=heads), ""]

    md: List[str] = [f"# Slow-drift scenario: summary tables for `{root.as_posix()}`", "",
                     f"Drift: every regime's a2 moves by {rate} per 1000 batches of global time (direction per regime at random, reflected "
                     f"into the range of b0). Reference without drift: `{ref.as_posix()}` (same segment order, lengths, designs and noise "
                     f"draws). Streams in both runs: {len(both)} (tau source x phase mode x seed); true revisit segments per stream group "
                     f"and gap: {', '.join(f'{k}: {int(v)}' for k, v in n_seg.items())} (all tau sources and phase modes together).", "",
                     "Cells: mean over seeds [95% t-interval]. Gain = method minus restart baseline on the same forecasts (rmse: negative "
                     "is better; log score: positive is better). `drift - no drift` is the difference of the two gains for the same "
                     "segment of the same seed.", "",
                     "a2 shift of a regime since the end of its previous visit, by gap (10%, median, 90%):", "", to_md(shq), ""]
    for sc, name, digits in (("rmse3", "rmse_f on the first three forecasts after the first batch of a revisit", 4),
                             ("ls3", "ls_joint on the same three forecasts", 3), ("ls_seg", "ls_joint on all forecasts of the revisit segment", 3),
                             ("rmse3a", "rmse_f on those of the three forecasts made after the restart on the revisit", 4)):
        md += [f"## {name}", ""]
        for heads, kind in ((heads_m1, "M1 mixture"), (heads_m0, "hard decision")):
            md += block(f"gain by gap, without drift ({kind}): {sc}", gn, "g_" + sc, heads, digits)
            md += block(f"gain by gap, with drift ({kind}): {sc}", gd, "g_" + sc, heads, digits)
            md += block(f"gain with drift minus gain without drift, by gap ({kind}): {sc}", PD_, "dd_" + sc, heads, digits)
        md += block(f"gain by a2 shift since the previous visit, with drift (M1 mixture): {sc}", PD_, "g_" + sc, heads_m1, digits, "shift_group", SHIFT_NAMES)
        md += block(f"gain with drift minus gain without drift, by a2 shift (M1 mixture): {sc}", PD_, "dd_" + sc, heads_m1, digits, "shift_group", SHIFT_NAMES)
        # contrasts between methods under drift, by gap
        W = gd.pivot_table(index=key + ["gap_group"], columns="head", values="g_" + sc, observed=True)
        Wn = gn.pivot_table(index=key + ["gap_group"], columns="head", values="g_" + sc, observed=True)
        cons = [("M1 - rand:M1", "M1", "rand:M1"), (f"{strict}:M1 - {strict}:rand:M1", f"{strict}:M1", f"{strict}:rand:M1"),
                ("M1 - nomatch:M1", "M1", "nomatch:M1"), (f"{strict}:M1 - nomatch:M1", f"{strict}:M1", "nomatch:M1"),
                (f"{strict}:M1 - M1", f"{strict}:M1", "M1")]
        for lab, w in (("with drift", W), ("without drift", Wn)):
            fr = []
            for cname, A, B in cons:
                if A in w.columns and B in w.columns:
                    z = (w[A] - w[B]).dropna().reset_index(name="v")
                    z["head"] = cname
                    fr.append(z)
            if fr:
                z = pd.concat(fr, ignore_index=True)
                md += block(f"contrasts between methods by gap, {lab}: {sc}", z, "v", [c[0] for c in cons], digits)
        # the whole stream of revisits (no gap split)
        allg = []
        for lab, fr_ in (("no drift", gn), ("drift", gd)):
            z = fr_[fr_["head"].isin(heads_m1 + heads_m0)].groupby(["tau_source", "phase", "seed", "head"])["g_" + sc].mean().reset_index()
            z["grp"] = lab
            allg.append(z.rename(columns={"g_" + sc: "v"}))
        z = PD_[PD_["head"].isin(heads_m1 + heads_m0)].groupby(["tau_source", "phase", "seed", "head"])["dd_" + sc].mean().reset_index()
        z["grp"] = "drift - no drift"
        allg.append(z.rename(columns={"dd_" + sc: "v"}))
        z = pd.concat(allg, ignore_index=True).rename(columns={"head": "col"})
        md += [f"### gain over all true revisit segments: {sc}", "",
               by_group(z, "v", "grp", ["no drift", "drift", "drift - no drift"], digits, rows=heads_m1 + heads_m0), ""]

    md += ["## How much is borrowed, by gap", "",
           "`on3`: share of the first three forecasts after the first batch of a revisit that were made with recall on. `pi3`: mean "
           "weight of the recalled learner in the M1 mixture on those forecasts.", ""]
    for lab, fr_ in (("without drift", S[S.run == "nodrift"]), ("with drift", S[S.run == "drift"])):
        md += block(f"recall on (first three forecasts), {lab}", fr_, "on3", [h for h in heads_m0 if "rand" not in h], 3, signed=False)
        md += block(f"mixture weight of the recalled learner (first three forecasts), {lab}", fr_, "pi3", heads_m1, 3, signed=False)
    R = pd.concat([p for p in rparts if len(p)], ignore_index=True) if any(len(p) for p in rparts) else pd.DataFrame()
    if len(R):
        # the retrieval rows carry the true start of their segment; attach the gap group of that segment
        seg_tab = S[S["head"] == "PS"][["run", "tau_source", "phase", "seed", "tau", "gap_group"]]
        R = R.merge(seg_tab, on=["run", "tau_source", "phase", "seed", "tau"])
        md += ["Search steps in true revisit segments (`retr/`): `borrowed` = share of search steps with a match; `n_sel` = number "
               "of pooled entrances per search step (0 when nothing is borrowed); `corr_w` = weight on entrances of the current true "
               "regime; `sel_Dtrue` = distance between the noiseless curves of the pooled entrances and of the current segment "
               "(weighted by the pooling weights; search steps with a match), `min_Dtrue` / `mean_Dtrue` = the same for the closest "
               "/ the average available entrance; `sel_age` = weighted number of batches between the pooled entrances and the start "
               "of the current detected segment. Rows `rand` and `nomatch`: the random-history control and the pool without matching.", ""]
        vals = [("borrowed", 3), ("n_sel", 2), ("corr_w", 3)] + [(c, 1 if c == "sel_age" else 3) for c in ("sel_Dtrue", "min_Dtrue", "mean_Dtrue", "sel_age") if c in R.columns]
        for value, digits in vals:
            for lab in ("nodrift", "drift"):
                fr_ = R[R.run == lab]
                name = "without drift" if lab == "nodrift" else "with drift"
                md += block(f"{value} by gap, {name}", fr_, value, ["M0", f"{strict}", "rand", f"{strict}:rand", "nomatch"], digits, signed=False)
    pd.concat([gd, gn], ignore_index=True).to_csv(out / "drift_gain.csv", index=False)
    PD_.to_csv(out / "drift_paired.csv", index=False)
    (out / "drift_tables.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", out / "drift_tables.md")


if __name__ == "__main__":
    main()
