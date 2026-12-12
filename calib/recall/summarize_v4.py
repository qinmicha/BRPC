"""Tables of version v4 (Phase 1 diagnostics; runner profiles p4<cell>, docs/notes/recall_versions.md).

    python -m calib.recall.summarize_v4 --cells S6=figs/recall/s02/v4/S6 S=figs/recall/s02/v4/S H=figs/recall/s02/v4/H \
        Hn=figs/recall/s02/v4/Hn S6r0=figs/recall/s02/v4/S6r0 Hr0=figs/recall/s02/v4/Hr0 --out figs/recall/s02/v4/summary

A cell may name several folders of the same streams (name=dirA,dirB: the head groups of one cell run into two folders);
their heads are joined on the job key, a head found in two folders must have the same rows there.

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:
  PS       the restart baseline of the cell (the local learner);
  old      theta and delta pooled from history, the particle-filter step (no fused theta; ":e0.45");
  both     fused theta with the history prior, delta borrowed (":e0.45:tfp", the method);
  thonly   fused theta with the history prior, delta not borrowed (tf_delta = "fresh");
  donly    flat theta prior, delta borrowed (":e0.45:tfpflat");
  neither  flat theta prior, delta not borrowed, after a match (same timing as the three above);
  loc      flat theta prior, delta not borrowed, at every batch (tf_on = "always": the fused estimator without history);
  modifiers ":uni" / ":top1" (retrieval weights), ":obs" (observed-input distance), ":grid" (grid posterior instead of
  particles), ":r<k>" (particle replicate), ":M1" (mixture with the local learner; else hard decision).
The theta of a hard particle head does not read its discrepancy: with the runner's common random numbers thonly = both
and neither = donly in theta_err, th_cov90 and th_w90 row by row; the discrepancy factor shows only in the forecast
metrics (and, for M1 heads, in theta through the mixture weights).  Not for the grid heads (":grid"): their theta draws
come from the torch generator after the borrowed discrepancy's labels, so theta differs slightly.
Metrics (row of batch t = the state after batch t - 1): theta_err = |E[theta | batches up to t - 1] - theta*_{t-1}|
(summarize_tf.rows); th_cov90 = 1 if theta*_{t-1} lies in the central 90% interval [th_lo90, th_hi90] of the same
filtered posterior, th_w90 = th_hi90 - th_lo90 (no value in the first row of a stream, as theta_err); rmse_f, ls_joint,
cov90 (predictive interval coverage) of the forecast of batch t.
Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4) | first (first visits of a
regime, segments after the first) | first3 (first visits, n_true 2-4) | first_near / first_far (first visits whose regime
has an earlier regime at mean-curve distance dmin_prev <= eps / > eps; --eps, default 0.45 = the search threshold of
the e0.45 heads).
Paired differences A - B (obs / uni / top1 - both; each ablation - both; thonly, donly - neither and - loc;
neither - loc; both - old; each head - PS; the same with ":M1"; B is the reference): rows of A and B of the same stream
and batch with a value of both; per stream the mean of the differences, per seed the mean over its streams, then mean
and 95% t interval over the seeds.  Levels likewise without pairing.  Pooled: per seed the mean over the cells (where
both heads exist) of the per-seed values; a seed without a value in one of those cells is dropped from the pooled line
and named there.  Every line gives n rows / n streams / n seeds; "call": A < B or A > B when the interval excludes 0,
"too wide" when it contains 0.
By recall state (differences_by_state.md; subsets all, rev, first): the rows of a difference split by whether each head
holds a recalled / fused learner (raw column recall_on; PS and off never): both on | reference on only | other on only |
both off, with the share of the rows; an effect of switching estimators (one head recalled, the other not) is then
apart from the effect of the factor when both run the same kind of estimator.  For X - loc (loc is on in every row) the
split is the split by X's recall_on.
Retrieval (retrieval.md): per head and cell, rows with recall on; at the search steps (retrieval rows with entrances
available) the share with a match (Q_t not empty; all, at revisits, at first visits), mean |Q_t| and the number of
retained entrances at matched steps; the weight of the retained entrances on the true regime at matched steps of
revisits and on other regimes at matched steps of first visits; first visits: rows with recall on (including a recalled
learner carried over from the previous segment until the change is detected) and segments with a false recall (a
matched search step with weight > 1/2 on other regimes; a match to the segment's own earlier batches after a spurious
change point is not one), split by dmin_prev <= eps / > eps.
Streams: recurrence rate, distribution of dmin_prev of the first visits; recurrence series (series.md): the cells of a
design ordered by recurrence rate (r0, r25, r50 and the base cell).
"""
from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from calib.recall.summarize_tf import code_version, rows

METR = ["theta_err", "th_cov90", "th_w90", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3", "first", "first3", "first_near", "first_far"]
ON_SUBS = ["all", "rev", "first"]
STATES = [("both_on", "both on"), ("ref_on_only", "reference on only"), ("other_on_only", "other on only"), ("both_off", "both off")]
CORES = ["old", "both", "thonly", "donly", "neither", "loc"]
RDIAG = [("on_rows", "recall on (rows)"), ("match", "match rate (search steps)"), ("match_rev", "match rate, revisits"),
         ("match_first", "match rate, first visits"), ("Qsize", "mean |Q_t|"), ("n_sel", "retained entrances (matched steps)"),
         ("truew_rev", "weight on the true regime (matched, revisits)"),
         ("wrongw_first", "weight on other regimes (matched, first visits)"),
         ("first_on_rows", "first-visit rows with recall on"), ("first_seg", "first-visit segments with false recall"),
         ("first_seg_near", "same, dmin_prev <= eps"), ("first_seg_far", "same, dmin_prev > eps")]
MIN_SEP = 0.25      # MRConfig.min_sep (separation of consecutive regimes)


def head_label(h: dict):
    """Table label of a head from its HeadSpec fields (see the module text); None for a head outside these tables."""
    g = lambda k, d: h.get(k, d)
    if g("cont", "R1") != "R1" or g("ctrl", "none") != "none" or g("vague", "none") != "none" or g("widen", 1.0) != 1.0 \
            or g("pick", "dist") != "dist" or g("borrow", "both") != "both" or g("pool_w", "last") != "last" \
            or g("pf_gate", "none") != "none" or g("prior", "none") != "none" or g("mix", "M0") not in ("M0", "M1"):
        return None
    if g("disabled", False):
        return "off" if g("mix", "M0") == "M0" else None
    if g("th_fuse", "none") == "none":
        core = "old"
    elif g("th_fuse", "none") not in ("hist", "flat") or g("tf_fc", "post") != "pred":
        return None                 # the fused heads of these tables forecast with the propagated posterior
    else:
        flat, fresh = g("th_fuse", "") == "flat", g("tf_delta", "borrow") == "fresh"
        core = "loc" if g("tf_on", "match") == "always" else {(0, 0): "both", (1, 0): "donly", (0, 1): "thonly", (1, 1): "neither"}[(flat, fresh)]
        if g("tf_rep", "grid") == "grid":
            core += ":grid"
        if g("tf_pseed", 0):
            core += f":r{int(g('tf_pseed', 0))}"
    if g("qw", "softmax") != "softmax":
        core += ":uni" if g("qw", "") == "uniform" else ":top1"
    if g("dist", "grid") == "obs":
        core += ":obs"
    return core + (":M1" if g("mix", "M0") == "M1" else "")


def pairs_for(labs) -> list:
    """The paired differences of the tables, for the labels present: (name, A, B); B is the reference."""
    P = []
    for sfx in ("", ":M1"):
        L = {l[:-len(sfx)] if sfx else l for l in labs if (l.endswith(":M1") == bool(sfx))}
        def add(a, b):
            if a in L and (b in L or b == "PS"):
                A, B = a + sfx, (b + sfx if b != "PS" else "PS")
                P.append((f"{A} - {B}", A, B))
        for v in ("both:obs", "both:uni", "both:top1"):        # observed-input distance, retrieval weights against
            add(v, "both")                                     # the grid distance with softmax weights
        for a in ("thonly", "donly", "neither", "loc"):        # 2 x 2 against the method
            add(a, "both")
        for a in ("thonly", "donly"):                          # 2 x 2 against "nothing from history" (both: the
            add(a, "neither")                                  # lines above with the sign turned)
            add(a, "loc")
        add("neither", "loc")
        add("both", "old")
        for a in sorted(L):                                    # everything against the baseline
            if a not in ("off", "PS"):
                add(a, "PS")
    seen, out = set(), []
    for p in P:
        if p[0] not in seen:
            seen.add(p[0]); out.append(p)
    return out


def _read(f: str) -> pd.DataFrame:
    df = rows(f)
    ext = pd.read_csv(f, usecols=lambda c: c in {"method", "t", "seg", "th_lo90", "th_hi90", "dmin_prev"})
    no_dup(ext, ["method", "t"], f)
    return df.merge(ext, on=["method", "t"], how="left", validate="one_to_one")      # recall_on: read by rows()


def no_dup(df: pd.DataFrame, keys: list, what: str):
    """Stop when a key appears in two rows (a damaged or concatenated file)."""
    d = df.duplicated(keys, keep=False)
    if d.any():
        ex = df.loc[d, keys].drop_duplicates().head(3).values.tolist()
        raise SystemExit(f"{what}: {int(d.sum())} rows share their key {keys} with another row, e.g. {ex}")


def same_rows(a: pd.DataFrame, b: pd.DataFrame, what: str, keys=("method", "t")):
    """Rows of the same methods (heads) read from two folders must be the same: the same key rows and every column of
    the union equal in every row (numbers exactly, NaN = NaN, a column missing in one file counts as NaN there; text
    equal).  Stops with the first difference (with the largest absolute difference of a numeric column)."""
    keys = list(keys)
    no_dup(a, keys, what + " (first)")
    no_dup(b, keys, what + " (second)")
    ka = set(map(tuple, a[keys].values.tolist()))
    kb = set(map(tuple, b[keys].values.tolist()))
    if ka != kb:
        d = sorted(ka ^ kb, key=str)[:3]
        raise SystemExit(f"{what}: methods present in both folders have other rows ({len(ka ^ kb)} rows in one only, e.g. {d})")
    cols = sorted((set(a.columns) | set(b.columns)) - set(keys))
    a = a.reindex(columns=keys + cols)
    b = b.reindex(columns=keys + cols)
    m = a.merge(b, on=keys, suffixes=("", "__2"), validate="one_to_one")
    for c in cols:
        x, y = m[c], m[c + "__2"]
        num = (pd.api.types.is_numeric_dtype(x) or x.isna().all()) and (pd.api.types.is_numeric_dtype(y) or y.isna().all())
        if num:
            xv, yv = x.to_numpy(float), y.to_numpy(float)
            eq = (xv == yv) | (np.isnan(xv) & np.isnan(yv))
        else:
            eq = ((x.astype(str) == y.astype(str)) | (x.isna() & y.isna())).to_numpy()
        if not eq.all():
            bad = m.loc[~eq, keys].head(3).values.tolist()
            big = ""
            if num:
                dd = np.abs(xv - yv)[~eq]
                big = f", largest absolute difference {np.nanmax(dd):.3g}" if np.isfinite(dd).any() else ", value against NaN"
            raise SystemExit(f"{what}: methods present in both folders differ in column {c!r} in {int((~eq).sum())} rows{big}, e.g. {bad}")


def stream_frame(fs: list, labmap: dict) -> pd.DataFrame:
    """Rows of the raw files of one job (one per folder of the cell) with label, metrics and subset flags; a method
    found in several files (the baseline, a head run twice) must have the same rows and the same values in every column
    of the files there (same_rows) and is kept once."""
    parts = [_read(f) for f in fs]
    df = parts[0]
    # every column of the files, read with exact float parsing, for the comparison only
    full = pd.read_csv(fs[0], float_precision="round_trip") if len(fs) > 1 else None
    for f, p in zip(fs[1:], parts[1:]):
        shared = set(df.method) & set(p.method)
        fo = pd.read_csv(f, float_precision="round_trip")
        if shared:
            same_rows(full[full.method.isin(shared)], fo[fo.method.isin(shared)], f"{', '.join(fs[:fs.index(f)])} / {f}")
        df = pd.concat([df, p[~p.method.isin(shared)]], ignore_index=True)
        full = pd.concat([full, fo[~fo.method.isin(shared)]], ignore_index=True)
    df = df.sort_values(["method", "t"], kind="stable").reset_index(drop=True)
    prev = df["theta_star"].groupby(df["method"]).shift(1)
    ok = df["t"].groupby(df["method"]).shift(1) == df["t"] - 1
    if "th_lo90" in df.columns:
        lo, hi, ts = df.th_lo90, df.th_hi90, prev.where(ok)
        df["th_cov90"] = np.where(ts.notna() & lo.notna(), ((lo <= ts) & (ts <= hi)).astype(float), np.nan)
        df["th_w90"] = (hi - lo).where(ts.notna())
    else:
        df["th_cov90"] = np.nan
        df["th_w90"] = np.nan
    if "recall_on" not in df.columns:
        df["recall_on"] = np.nan
    df["lab"] = ["PS" if m.startswith("PS-") else labmap.get(m) for m in df.method]
    df.loc[df.lab.isin(["PS", "off"]), "recall_on"] = 0.0
    return df[df.lab.notna()].reset_index(drop=True)


def masks(df: pd.DataFrame, eps: float) -> dict:
    nt, rev = df.n_true, df.revisit == 1
    first = (df.revisit == 0) & (df["seg"] > 0) if "seg" in df.columns else pd.Series(False, index=df.index)
    dm = df["dmin_prev"] if "dmin_prev" in df.columns else pd.Series(np.nan, index=df.index)
    return {"all": nt >= 0, "rev": rev, "rev3": rev & (nt >= 2) & (nt <= 4), "first": first, "first3": first & (nt >= 2) & (nt <= 4),
            "first_near": first & (dm <= eps), "first_far": first & (dm > eps)}


RETR_COLS = {"head", "t", "n", "n_ent", "Qsize", "n_sel", "sel_corr_w", "revisit"}


def retr_path(raw: str) -> Path:
    return Path(raw).parent.parent / "retr" / Path(raw).name


def _retr(fs: list) -> pd.DataFrame:
    """Retrieval rows (search steps) of one job, one file per folder of the cell.  A head whose method is in the raw
    files of two folders must have the same retrieval rows there (same_rows on every column, rows matched by their
    order within the head); the rows of the first folder are kept."""
    out, full, meths = [], None, set()
    for f in fs:
        g = retr_path(f)
        if not g.exists():                         # load_cell checks every file before; never skipped silently
            raise SystemExit(f"{g}: retrieval file missing")
        if len(fs) > 1:                            # comparison: every column, exact float parsing
            try:
                qf = pd.read_csv(g, float_precision="round_trip")
            except pd.errors.EmptyDataError:
                qf = pd.DataFrame(columns=["head"])
            if "head" not in qf.columns:
                qf = pd.DataFrame(columns=["head"])
            qf = qf.assign(_k=qf.groupby("head").cumcount())
            mf = set(pd.read_csv(f, usecols=["method"]).method)
            if full is None:
                full = qf
            else:
                shared = mf & meths
                if shared:
                    same_rows(full[full["head"].isin(shared)], qf[qf["head"].isin(shared)],
                              f"{', '.join(str(retr_path(x)) for x in fs[:fs.index(f)])} / {g}", keys=("head", "_k"))
                full = pd.concat([full, qf[~qf["head"].isin(shared)]], ignore_index=True)
            meths |= mf
        try:
            q = pd.read_csv(g, usecols=lambda c: c in RETR_COLS | {"event"})
        except pd.errors.EmptyDataError:           # a job without retrieval rows
            continue
        if not len(q):                             # header only: no retrieval rows
            continue
        if not RETR_COLS <= set(q.columns):
            raise SystemExit(f"{g}: retrieval rows without the columns {sorted(RETR_COLS - set(q.columns))}")
        if "event" in q.columns:                   # search steps only (no continuation events)
            q = q[q.event.isna()].drop(columns="event")
        out.append(q[~q["head"].isin(set().union(*[set(x["head"]) for x in out]) if out else set())])
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=sorted(RETR_COLS))


def one_stream(arg) -> pd.DataFrame:
    """Per stream: levels, paired differences (also by recall state) and retrieval diagnostics as (sum, n) per
    label / pair, metric and subset; stream facts."""
    fs, cell, key, seed, labmap, pairs, eps = arg
    df = stream_frame(fs, labmap)
    out = []
    M = masks(df, eps)
    nan = float("nan")
    for sub, mk in M.items():
        g = df[mk]
        for lab, h in g.groupby("lab"):
            for met in METR:
                v = h[met].to_numpy(float)
                v = v[np.isfinite(v)]
                out.append(("level", lab, met, sub, float(v.sum()), len(v), nan))
    W = {met: df.pivot_table(index="t", columns="lab", values=met, aggfunc="first") for met in METR}
    ON = df.pivot_table(index="t", columns="lab", values="recall_on", aggfunc="first")
    tsub = {sub: set(df.t[mk]) for sub, mk in M.items()}
    for name, a, b in pairs:
        for met in METR:
            w = W[met]
            if a not in w.columns or b not in w.columns:
                continue
            d = (w[a] - w[b]).dropna()
            for sub, ts in tsub.items():
                v = d[d.index.isin(ts)]
                out.append(("diff", name, met, sub, float(v.sum()), len(v), nan))
                if sub in ON_SUBS and a in ON.columns and b in ON.columns:    # no split for a head without recall_on
                    sa = (ON[a].reindex(v.index) == 1).to_numpy()
                    sb = (ON[b].reindex(v.index) == 1).to_numpy()
                    for cat, m in zip([c for c, _ in STATES], (sa & sb, ~sa & sb, sa & ~sb, ~sa & ~sb)):
                        x = v.to_numpy(float)[m]
                        out.append(("diffon", name, met, f"{sub}|{cat}", float(x.sum()), len(x), len(v)))
    # retrieval diagnostics (raw recall_on; retrieval rows of the leaders)
    ps = df[df.lab == "PS"]
    segs = ps.drop_duplicates("seg").set_index("seg") if "seg" in df.columns else None
    for lab, h in df.groupby("lab"):
        if lab in ("PS", "off"):
            continue
        on = h.recall_on.to_numpy(float)
        out.append(("rdiag", lab, "on_rows", "all", float(np.nansum(on)), int(np.isfinite(on).sum()), nan))
        f = M["first"][h.index].to_numpy()
        out.append(("rdiag", lab, "first_on_rows", "all", float(np.nansum(on[f])), int(f.sum()), nan))
    Q = _retr(fs)
    if len(Q) and segs is not None:
        Q["lab"] = Q["head"].map(labmap)
        Q["seg"] = Q.t.map(ps.set_index("t")["seg"])
        fsegs = segs[(segs.revisit == 0) & (segs.index > 0)]
        dm = fsegs["dmin_prev"] if "dmin_prev" in fsegs.columns else pd.Series(np.nan, index=fsegs.index)
        for lab, q in Q[Q.lab.notna()].groupby("lab"):
            s = q[q.n_ent > 0]
            mt = s.Qsize > 0
            rv, fv = s.revisit == 1, (s.revisit == 0) & (s.seg > 0)
            wrong = 1.0 - s.sel_corr_w.astype(float)
            out.append(("rdiag", lab, "match", "all", float(mt.sum()), len(s), nan))
            out.append(("rdiag", lab, "match_rev", "all", float((mt & rv).sum()), int(rv.sum()), nan))
            out.append(("rdiag", lab, "match_first", "all", float((mt & fv).sum()), int(fv.sum()), nan))
            out.append(("rdiag", lab, "Qsize", "all", float(s.Qsize.sum()), len(s), nan))
            out.append(("rdiag", lab, "n_sel", "all", float(s.n_sel[mt].sum()), int(mt.sum()), nan))
            x = s.sel_corr_w[mt & rv].to_numpy(float)
            x = x[np.isfinite(x)]
            out.append(("rdiag", lab, "truew_rev", "all", float(x.sum()), len(x), nan))
            x = wrong[mt & fv].to_numpy(float)
            x = x[np.isfinite(x)]
            out.append(("rdiag", lab, "wrongw_first", "all", float(x.sum()), len(x), nan))
            # false recall: a first-visit segment with a matched search step whose retained weight lies mostly on
            # entrances of other regimes (the regime has no entrance of its own before this segment)
            bad = set(s.seg[fv & mt & (wrong > 0.5)].astype(int))
            fl = np.array([g in bad for g in fsegs.index], bool)
            near, far = (dm <= eps).to_numpy(), (dm > eps).to_numpy()
            out.append(("rdiag", lab, "first_seg", "all", float(fl.sum()), len(fl), nan))
            out.append(("rdiag", lab, "first_seg_near", "all", float(fl[near].sum()), int(near.sum()), nan))
            out.append(("rdiag", lab, "first_seg_far", "all", float(fl[far].sum()), int(far.sum()), nan))
    R = pd.DataFrame(out, columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"])
    R["cell"], R["key"], R["seed"] = cell, key, seed
    # stream facts: recurrence and distance of the first visits to the nearest earlier regime
    facts = None
    if segs is not None and len(segs):
        fv = segs[(segs.revisit == 0) & (segs.index > 0)]
        dmv = fv["dmin_prev"].to_numpy(float) if "dmin_prev" in fv.columns else np.zeros(0)
        facts = dict(cell=cell, key=key, seed=seed, segments=int(len(segs)), revisits=int((segs.revisit == 1).sum()),
                     dmin_first=dmv.tolist())
    return R, facts


JOB_FILES = (("meta", ".json"), ("raw", ".csv.gz"), ("retr", ".csv.gz"))     # read by these tables, per job and folder


def load_cell(cell: str, dirs: list, allow_incomplete: bool, notes: list):
    """Job list, label map and files of a cell (one or several folders of the same jobs).  A job is used only when
    every folder of the cell has its meta, raw and retrieval files; otherwise the script stops and names the missing
    files, or with allow_incomplete skips the job in every folder (raw and retrieval alike) and lists it in notes."""
    keys, mans = None, []
    for d in dirs:
        d = Path(d)
        man = json.loads((d / "profile.json").read_text())
        k = list(man["job_keys"])
        keys = k if keys is None else keys
        if set(k) != set(keys):
            raise SystemExit(f"cell {cell}: {d} has another job list than {dirs[0]}")
        mans.append((d, man))
    lack = {x: [str(d / sub / f"{x}{ext}") for d, _ in mans for sub, ext in JOB_FILES if not (d / sub / f"{x}{ext}").exists()]
            for x in keys}
    lack = {x: v for x, v in lack.items() if v}
    if lack:
        allf = [f for v in lack.values() for f in v]
        files_txt = "; ".join(allf[:10]) + (f"; ... and {len(allf) - 10} more files" if len(allf) > 10 else "")
        if not allow_incomplete:
            raise SystemExit(f"cell {cell}: {len(lack)} of {len(keys)} jobs lack files: {files_txt}.  Stopped; "
                             "--allow_incomplete makes the tables without these jobs.")
        notes.append(f"{cell}: {len(lack)} of {len(keys)} jobs skipped (in every folder of the cell), missing files: {files_txt}")
    use = [x for x in keys if x not in lack]
    labmaps, files, info = {}, {}, []
    for d, man in mans:
        vers = set()
        for x in use:
            mf = d / "meta" / f"{x}.json"
            m = json.loads(mf.read_text())
            vers.add(str(m["job"].get("version", "before v4")))
            lm = {}
            for h in m["heads"]:
                lab = head_label(h)
                if lab is None:
                    continue
                if lab in lm.values():
                    raise SystemExit(f"{mf}: two heads have the label {lab!r}")
                lm[h["name"]] = lab
            labmaps.setdefault(x, {})
            for name, lab in lm.items():
                if lab in labmaps[x].values() and labmaps[x].get(name) != lab:
                    raise SystemExit(f"cell {cell}, job {x}: label {lab!r} in two folders under different names")
                labmaps[x][name] = lab
            files.setdefault(x, []).append(str(d / "raw" / f"{x}.csv.gz"))
        info.append(dict(dir=str(d), profile=man.get("profile"), code=code_version(str(d)), version=", ".join(sorted(vers)) or "unknown",
                         jobs=len(keys), missing=len(lack)))
    return keys, labmaps, files, info


def tval(v) -> tuple:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 2:
        return (float(v.mean()) if len(v) else np.nan, np.nan, np.nan, len(v))
    h = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v))
    return float(v.mean()), float(v.mean() - h), float(v.mean() + h), len(v)


def call(lo, hi, a, b, mean=np.nan) -> str:
    if mean == 0 and lo == 0 and hi == 0:
        return "identical (0 in every seed)"
    if not np.isfinite(lo):
        return "n/a (< 2 seeds)"
    if lo > 0:
        return f"{a} > {b}"
    if hi < 0:
        return f"{a} < {b}"
    return "too wide (CI contains 0)"


def aggregate(R: pd.DataFrame, cells: list) -> pd.DataFrame:
    """Per (kind, name, metric, subset, cell): stream means -> seed means -> t interval; pooled over the cells that
    have a value (a seed missing in one of them is dropped from the pooled line and listed in 'dropped').
    Kind 'diffon' (recall state s of the difference A - B on subset u): lines for the cells and seeds of the
    difference itself (kind diff, same name, metric, u) and, when that has a pooled line, for its pooled cells and
    seeds; share = per seed (rows of s) / (rows of the difference), averaged over the pooled cells, then over the seeds
    (a state without rows counts 0, so the four shares of a line sum to 1); mean [CI] over the seeds that have rows of
    s (pooled: per seed the mean over the pooled cells with rows of s); n_rows = 0 when the state has no row."""
    Z = None
    if (R.kind == "diffon").any():
        Z = R[R.kind == "diffon"].groupby(["name", "metric", "subset", "cell", "seed"]).agg(n=("n", "sum"), n_ref=("n_ref", "sum")).reset_index()
        Z["share"] = Z.n / Z.n_ref.where(Z.n_ref > 0)
    R = R[R.n > 0].copy()
    R["m"] = R["sum"] / R["n"]
    out, pooled = [], {}
    by_seed = R.groupby(["kind", "name", "metric", "subset", "cell", "seed"]).agg(m=("m", "mean"), n=("n", "sum"), streams=("key", "nunique")).reset_index()
    for (kind, name, met, sub), g in by_seed[by_seed.kind != "diffon"].groupby(["kind", "name", "metric", "subset"]):
        for cell in cells:
            x = g[g.cell == cell]
            if not len(x):
                continue
            mean, lo, hi, ns = tval(x.m)
            out.append(dict(kind=kind, name=name, metric=met, subset=sub, cell=cell, mean=mean, lo=lo, hi=hi,
                            n_rows=int(x.n.sum()), n_streams=int(x.streams.sum()), n_seeds=ns, dropped=""))
        if g.cell.nunique() > 1:
            p = g.groupby("seed").agg(m=("m", "mean"), n=("n", "sum"), streams=("streams", "sum"), cells=("cell", "nunique"))
            keep = p.cells == g.cell.nunique()
            dropped = sorted(int(s) for s in p.index[~keep])
            p = p[keep]
            mean, lo, hi, ns = tval(p.m)
            pc = [c for c in cells if c in set(g.cell)]
            out.append(dict(kind=kind, name=name, metric=met, subset=sub, cell="pooled(" + "+".join(pc) + ")",
                            mean=mean, lo=lo, hi=hi, n_rows=int(p.n.sum()), n_streams=int(p.streams.sum()), n_seeds=ns,
                            dropped=",".join(map(str, dropped))))
            if kind == "diff":
                pooled[(name, met, sub)] = (pc, set(p.index), ",".join(map(str, dropped)))
    if Z is not None:
        D = by_seed[by_seed.kind == "diffon"]
        Dd = by_seed[by_seed.kind == "diff"]
        nan = float("nan")
        for (name, met, sub), z in Z.groupby(["name", "metric", "subset"]):
            base = sub.split("|", 1)[0]
            g = D[(D.name == name) & (D.metric == met) & (D.subset == sub)]
            ref = Dd[(Dd.name == name) & (Dd.metric == met) & (Dd.subset == base)]
            lines = [(c, [c], set(ref.seed[ref.cell == c]), "") for c in cells if (ref.cell == c).any()]
            if (name, met, base) in pooled:
                pc, ps, dr = pooled[(name, met, base)]
                lines.append(("pooled(" + "+".join(pc) + ")", pc, ps, dr))
            for label, pc, ps, dr in lines:
                zz = z[z.cell.isin(pc) & z.seed.isin(ps)]
                share = float(zz.assign(share=zz.share.fillna(0.0)).groupby("seed").share.mean().mean()) if len(zz) else 0.0
                x = g[g.cell.isin(pc) & g.seed.isin(ps)]
                xs = x.groupby("seed").agg(m=("m", "mean"), n=("n", "sum"), streams=("streams", "sum"))
                mean, lo, hi, ns = tval(xs.m) if len(xs) else (nan, nan, nan, 0)
                out.append(dict(kind="diffon", name=name, metric=met, subset=sub, cell=label, mean=mean, lo=lo, hi=hi,
                                n_rows=int(xs.n.sum()), n_streams=int(xs.streams.sum()), n_seeds=ns, dropped=dr, share=share,
                                seeds_diff=len(ps)))
    return pd.DataFrame(out)


def md_head(cols: list) -> list:
    """Header and separator row of a Markdown table; a "|" inside a column name is escaped."""
    return ["| " + " | ".join(str(c).replace("|", "\\|") for c in cols) + " |", "|" + "---|" * len(cols)]


def fmt(x: float) -> str:
    if not np.isfinite(x):
        return "n/a"
    for nd in (3, 4, 5):
        s = f"{x:+.{nd}f}"
        if x == 0 or float(s) != 0:
            return s
    return s


def seeds_txt(r) -> str:
    d = r.get("dropped", "") if hasattr(r, "get") else ""
    return f"{r.n_seeds}" + (f" (dropped seed {d}: no value in every cell of the pool)" if isinstance(d, str) and d else "")


def family(cell: str) -> str:
    m = re.fullmatch(r"(.+?)r\d+", cell)
    return m.group(1) if m else cell


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="+", required=True, help="name=folder[,folder2]")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--eps", type=float, default=0.45, help="threshold of dmin_prev for the first-visit split (the heads' eps)")
    ap.add_argument("--allow_incomplete", action="store_true")
    a = ap.parse_args(argv)
    cells = {c.split("=", 1)[0]: c.split("=", 1)[1].split(",") for c in a.cells}
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    notes, infos, tasks, expected, used = [], [], [], {}, {}
    for cell, dirs in cells.items():
        keys, labmaps, files, info = load_cell(cell, dirs, a.allow_incomplete, notes)
        infos += [dict(i, cell=cell) for i in info]
        used[cell] = set(labmaps)
        allhead = sorted(set(l for lm in labmaps.values() for l in lm.values()))
        expected[cell] = allhead
        for k in keys:
            if k not in labmaps:
                continue
            missing = [l for l in allhead if l not in labmaps[k].values()]
            if missing:
                notes.append(f"{cell}, job {k}: heads missing: {', '.join(missing)}")
            seed = int(k.split("_", 1)[0][1:])
            labs = ["PS"] + sorted(set(labmaps[k].values()))
            tasks.append((files[k], cell, k, seed, labmaps[k], pairs_for(labs), a.eps))
    if not tasks:
        raise SystemExit("no finished job")
    with ProcessPoolExecutor(a.workers) as ex:
        parts = list(ex.map(one_stream, tasks))
    R = pd.concat([p[0] for p in parts], ignore_index=True)
    facts = pd.DataFrame([p[1] for p in parts if p[1] is not None])
    A = aggregate(R, list(cells))
    A.to_csv(od / "v4_tables.csv", index=False)
    R.to_csv(od / "v4_streams.csv.gz", index=False)
    seeds = sorted(R.seed.unique())
    head = ["# Version v4 (Phase 1 diagnostics): tables", "",
            "Runs: " + "; ".join(f"{i['cell']}: {i['dir']} (profile {i['profile']}, version {i['version']}, code {i['code']}, "
                                 f"{i['jobs'] - i['missing']} of {i['jobs']} jobs)" for i in infos) + ".",
            f"Seeds: {', '.join(map(str, seeds))}.  Version line: v4 (docs/notes/recall_versions.md); code commit(s) of the runs as above.  "
            f"First-visit split at dmin_prev = {a.eps:g}.", ""]
    if notes:
        head += ["NOTES (missing jobs or heads, listed explicitly):", ""] + [f"- {n}" for n in notes] + [""]
    else:
        head += ["Every job of every folder is finished and every job of a cell has the same heads.", ""]
    head += ["Heads in each cell: " + "; ".join(f"{c}: {', '.join(['PS'] + v)}" for c, v in expected.items()) + ".", ""]
    head += ["Heads are named " + __doc__.split("Heads are named", 1)[1].strip().replace("\n", " "), ""]
    # ---- stream facts
    out = list(head)
    rate = {}
    if len(facts):
        out += ["## Streams: segments, revisits (recurrence rate = revisits / (segments - 1)), distance dmin_prev of each first "
                f"visit's regime to the nearest earlier regime (min_sep = {MIN_SEP:g}, eps = {a.eps:g})", "",
                *md_head(["cell", "streams", "segments (mean)", "recurrence rate (mean)", "first visits", "share dmin_prev <= min_sep",
                          "share <= eps", "min", "10%", "25%", "median", "75%", "90%", "max"])]
        for cell, g in facts.groupby("cell", sort=False):
            dm = np.concatenate([np.asarray(x, float) for x in g.dmin_first]) if len(g) else np.zeros(0)
            dm = dm[np.isfinite(dm)]
            rate[cell] = float((g.revisits / (g.segments - 1)).mean())
            q = np.quantile(dm, [0, .1, .25, .5, .75, .9, 1]) if len(dm) else [np.nan] * 7
            out.append(f"| {cell} | {len(g)} | {g.segments.mean():.1f} | {rate[cell]:.3f} | {len(dm)} | "
                       f"{(dm <= MIN_SEP).mean() if len(dm) else np.nan:.3f} | {(dm <= a.eps).mean() if len(dm) else np.nan:.3f} | "
                       + " | ".join(f"{v:.3f}" for v in q) + " |")
        out.append("")
    # ---- levels
    out += ["## Levels: mean [95% t-CI] over seeds (n rows / streams / seeds)", ""]
    for met in METR:
        for sub in SUBS:
            L = A[(A.kind == "level") & (A.metric == met) & (A.subset == sub)]
            if not len(L):
                continue
            out += [f"### {met}, subset {sub}", "", *md_head(["head", "cell", "mean [95% CI]", "n rows", "n streams", "n seeds"])]
            for _, r in L.sort_values(["name", "cell"]).iterrows():
                out.append(f"| {r['name']} | {r.cell} | {fmt(r['mean'])} [{fmt(r.lo)}, {fmt(r.hi)}] | {r.n_rows} | {r.n_streams} | {seeds_txt(r)} |")
            out.append("")
    (od / "levels.md").write_text("\n".join(out), encoding="utf-8")
    # ---- differences
    out = list(head) + ["## Paired differences A - B: mean [95% t-CI] over seeds; call = which side when the interval "
                        "excludes 0, \"too wide\" when it contains 0", ""]
    for met in METR:
        for sub in SUBS:
            Dd = A[(A.kind == "diff") & (A.metric == met) & (A.subset == sub)]
            if not len(Dd):
                continue
            out += [f"### {met}, subset {sub}", "", *md_head(["A - B", "cell", "mean [95% CI]", "call", "n rows", "n streams", "n seeds"])]
            for _, r in Dd.iterrows():
                aa, bb = r["name"].split(" - ")
                out.append(f"| {r['name']} | {r.cell} | {fmt(r['mean'])} [{fmt(r.lo)}, {fmt(r.hi)}] | {call(r.lo, r.hi, aa, bb, r['mean'])} | "
                           f"{r.n_rows} | {r.n_streams} | {seeds_txt(r)} |")
            out.append("")
    want = sorted(set(A[A.kind == "diff"].name))
    lack = [(n, c) for n in want for c in cells if not ((A.kind == "diff") & (A.name == n) & (A.cell == c)).any()]
    if lack:
        out += ["## Differences without a value in a cell (a head of the pair is not in that cell)", ""] + \
               [f"- {n}: {c}" for n, c in lack] + [""]
    (od / "differences.md").write_text("\n".join(out), encoding="utf-8")
    # ---- differences by recall state
    out = list(head) + ["## Paired differences A - B by recall state (B = reference): share of the rows; mean [95% t-CI] over "
                        "seeds; call (<, >, ~ = too wide, = identical: 0 in every seed, n/a); the mean only for a state with rows; n seeds = "
                        "seeds of the difference", "",
                        "Both on: both heads hold a recalled / fused learner; reference on only: B does, A runs the local "
                        "learner; other on only: A does, B does not; both off: both run the local learner (equal forecasts "
                        "for heads of the same local learner).  For X - loc the split is X's recall_on (loc is on in every "
                        "row).", ""]
    sym = lambda lo, hi, m=np.nan: "=" if (m == 0 and lo == 0 and hi == 0) else \
        ("n/a" if not np.isfinite(lo) else (">" if lo > 0 else ("<" if hi < 0 else "~")))
    Don = A[A.kind == "diffon"]
    for met in METR:
        for sub in ON_SUBS:
            X = Don[(Don.metric == met) & Don.subset.str.startswith(sub + "|")]
            if not len(X):
                continue
            out += [f"### {met}, subset {sub}", "", *md_head(["A - B", "cell"] + [t for _, t in STATES] + ["n seeds"])]
            for (name, cell), g in X.groupby(["name", "cell"], sort=False):
                cellv = []
                for cat, _ in STATES:
                    r = g[g.subset == f"{sub}|{cat}"]
                    if not len(r):
                        cellv.append("share 0")
                        continue
                    r = r.iloc[0]
                    cellv.append(f"share {r.share:.2f}" + (f"; {fmt(r['mean'])} [{fmt(r.lo)}, {fmt(r.hi)}] {sym(r.lo, r.hi, r['mean'])}"
                                                         if r.n_rows > 0 else ""))
                ns = int(g.seeds_diff.max())
                dr = ",".join(sorted(set(x for x in g.dropped if isinstance(x, str) and x)))
                out.append(f"| {name} | {cell} | " + " | ".join(cellv) + f" | {ns}" + (f" (dropped seed {dr})" if dr else "") + " |")
            out.append("")
    (od / "differences_by_state.md").write_text("\n".join(out), encoding="utf-8")
    # ---- retrieval diagnostics
    out = list(head) + ["## Retrieval and recall per head and cell: mean over seeds of the per-stream values (95% t-CI in v4_tables.csv, "
                        "kind rdiag).  Search steps: retrieval rows with entrances available; M1 heads share the search of "
                        "their M0 head (no retrieval rows of their own).", "",
                        *md_head(["head", "cell"] + [t for _, t in RDIAG])]
    Rd = A[A.kind == "rdiag"]
    for (name, cell), g in Rd.groupby(["name", "cell"], sort=True):
        vals = {r.metric: r["mean"] for _, r in g.iterrows()}
        out.append(f"| {name} | {cell} | " + " | ".join(f"{vals[k]:.3f}" if k in vals and np.isfinite(vals[k]) else "" for k, _ in RDIAG) + " |")
    out.append("")
    (od / "retrieval.md").write_text("\n".join(out), encoding="utf-8")
    # ---- recurrence series
    out = list(head) + ["## Recurrence series: the cells of a design ordered by recurrence rate (r0: no exact recurrence, "
                        "but new regimes near earlier ones, see the dmin_prev distribution above; base cell: the original "
                        "streams)", ""]
    fams = {}
    for c in cells:
        fams.setdefault(family(c), []).append(c)
    sers = ["both - PS", "neither - both", "loc - both", "thonly - both", "donly - both", "both - old"]
    for fam, cs in fams.items():
        if len(cs) < 2:
            continue
        cs = sorted(cs, key=lambda c: rate.get(c, np.nan))
        for met in ("theta_err", "rmse_f", "ls_joint"):
            out += [f"### {fam}: {met}, subset all", "",
                    *md_head(["cell", "recurrence rate", "first visits with dmin_prev <= eps"]
                             + [f"{h} (level)" for h in ("PS", "both", "neither", "loc")] + sers)]
            for c in cs:
                fv = facts[facts.cell == c]
                dm = np.concatenate([np.asarray(x, float) for x in fv.dmin_first]) if len(fv) else np.zeros(0)
                lv = []
                for h in ("PS", "both", "neither", "loc"):
                    r = A[(A.kind == "level") & (A.name == h) & (A.metric == met) & (A.subset == "all") & (A.cell == c)]
                    lv.append(fmt(r["mean"].iloc[0]) if len(r) else "")
                dv = []
                for n in sers:
                    r = A[(A.kind == "diff") & (A.name == n) & (A.metric == met) & (A.subset == "all") & (A.cell == c)]
                    dv.append(f"{fmt(r['mean'].iloc[0])} [{fmt(r.lo.iloc[0])}, {fmt(r.hi.iloc[0])}] "
                              f"{sym(r.lo.iloc[0], r.hi.iloc[0], r['mean'].iloc[0])}" if len(r) else "")
                out.append(f"| {c} | {rate.get(c, np.nan):.3f} | {(dm <= a.eps).mean() if len(dm) else np.nan:.3f} | " + " | ".join(lv) + " | " + " | ".join(dv) + " |")
            out.append("")
    (od / "series.md").write_text("\n".join(out), encoding="utf-8")
    # ---- runtime
    out = list(head) + ["## Runtime per stream (seconds, mean over the streams of the cell): wall, local learner, and per head "
                        "head_step + head_forecast (particle heads include their diagnostics)", ""]
    T = []
    for cell, dirs in cells.items():
        for d in dirs:
            for mf in sorted((Path(d) / "meta").glob("*.json")):
                if mf.stem not in used[cell]:             # the jobs of the tables only
                    continue
                m = json.loads(mf.read_text())
                lm = {h["name"]: head_label(h) for h in m["heads"]}
                r = dict(cell=cell, dir=d, wall=m["wall"], local=m["timing"]["local"], T=m["T"])
                for n, v in (m.get("timing_heads") or {}).items():
                    r[lm.get(n) or n] = v[0] + v[1]
                T.append(r)
    if T:
        T = pd.DataFrame(T)
        cols = [c for c in T.columns if c not in ("cell", "dir", "wall", "local", "T")]
        out += md_head(["cell", "folder", "streams", "wall", "local"] + cols)
        for (cell, d), g in T.groupby(["cell", "dir"], sort=False):
            out.append(f"| {cell} | {d} | {len(g)} | {g.wall.mean():.0f} | {g.local.mean():.0f} | " +
                       " | ".join(f"{g[c].mean():.1f}" if g[c].notna().any() else "" for c in cols) + " |")
    (od / "runtime.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od)


if __name__ == "__main__":
    main()
