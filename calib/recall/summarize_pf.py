"""Tables of the particle side experiment: fused theta with the posterior held by weighted particles
(HeadSpec.tf_rep = "particle", calib/recall/theta_fuse_pf.py) against the grid version (the method).

    python -m calib.recall.summarize_pf --cells S6=figs/recall/pf/tf_S6 S=figs/recall/pf/tf_S H=figs/recall/pf/tf_H \
        Hn=figs/recall/pf/tf_Hn [--reps S6=figs/recall/pf/rep_S6 H=figs/recall/pf/rep_H] --out figs/recall/pf/summary

Writes overview.md (compact: differences by cell), theta_err.md, forecast.md, runtime.md, diagnostics.md and the
per-stream values agg_pf.csv, timing_pf.csv (agg_pf_reps.csv with --reps); every job of a folder must be finished.

Heads: PS = restart baseline of the cell; tf / tfflat = fused theta on the grid (history prior / flat prior);
tfp / tfpflat = the same with M weighted particles; ":M1" = mixture with the local learner (else hard decision).
Metrics and subsets as calib/recall/summarize_tf.py: theta_err = |E[theta | batches up to s] - theta*_s| (in the row
of batch s + 1), rmse_f, ls_joint, cov90; subsets all | rev (true revisits) | rev3 (revisits, n_true 2-4).  Per seed
the mean over its streams (2 phase modes x 3 tau sources); mean and 95% t interval over the seeds.  Pooled over cells:
per seed the mean over the cells of the per-seed means, t interval over the seeds.
Diagnostics (pfdiag/<job>.csv.gz, rows of the particle heads): "search" = search step with a match (particle posterior
after the filter over tau..t from the prior mixture), "step" = later batch (the learner's particles reweighted by L_t,
before the resampling), "smooth" = history (FFBSm marginal of a completed segment); every row holds the grid posterior
of the same batches and decisions (mean_g, sd_g) and the W1 distance to it.  err_p - err_g = |mean_p - theta*_t| -
|mean_g - theta*_t| on the same rows: the particle-vs-grid difference of the filtered error without the forecast.
"""
from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from scipy.stats import t as t_dist

from calib.recall.summarize_tf import ci, code_version, rows


def run_version(d) -> str:
    """Version name and code commit of the runs of folder d (profile.json; meta job field "version" for v4 runs)."""
    v = "v3p (particle side experiment, before v4)"
    try:
        man = json.loads((Path(d) / "profile.json").read_text())
        k = man["job_keys"][0]
        j = json.loads((Path(d) / "meta" / f"{k}.json").read_text())["job"]
        if j.get("version"):
            v = str(j["version"])
    except Exception:
        pass
    return f"version {v}, code {code_version(str(d))}"

HEADS_PF = {"PS": "PS", ":e0.45": "both", ":e0.45:M1": "both:M1", ":e0.45:tf": "tf", ":e0.45:tf:M1": "tf:M1",
            ":e0.45:tfflat": "tfflat", ":e0.45:tfflat:M1": "tfflat:M1", ":e0.45:tfp": "tfp", ":e0.45:tfp:M1": "tfp:M1",
            ":e0.45:tfpflat": "tfpflat", ":e0.45:tfpflat:M1": "tfpflat:M1"}
METR = ["theta_err", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3"]
PAIRS_TH = [("tfp - tf", "tfp", "tf"), ("tfp - tfflat", "tfp", "tfflat"), ("tfp - tfpflat", "tfp", "tfpflat"),
            ("tfpflat - tfflat", "tfpflat", "tfflat"), ("tfp - PS", "tfp", "PS"), ("tf - PS", "tf", "PS")]
PAIRS_FC = [("tfp - tf", "tfp", "tf"), ("tfp - PS", "tfp", "PS")]
GRID_HEADS = ("tf", "tf:M1", "tfflat", "tfflat:M1")
PART_HEADS = ("tfp", "tfp:M1", "tfpflat", "tfpflat:M1")


def label(method_tail: str):
    """Table label of a head from its name (the method name without the local learner), None for a head not in the
    tables.  Only a fallback for a job without a readable meta file: the tables label heads by their settings
    (label_spec)."""
    if method_tail in HEADS_PF:
        return HEADS_PF[method_tail]
    m = re.fullmatch(r":e0\.45:tfp:r(\d+)", method_tail)
    return f"tfp:r{m.group(1)}" if m else None


def label_spec(h: dict):
    """Table label of a head from its settings (a HeadSpec as stored in the meta file), None for a head not in the
    tables: both = theta and delta pooled (th_fuse "none", eps 0.45); tf / tfflat = fused theta on the grid with the
    history / flat prior (tf_fc "pred"); tfp / tfpflat = the same with particles (tf_rep "particle"); tfp:r<k> = particle replicate
    tf_pseed = k of the hard head; ":M1" = mixture.  Heads with any other option (v4 options included) are left out."""
    g = lambda k, d: h.get(k, d)
    if g("disabled", False) or g("cont", "R1") != "R1" or g("ctrl", "none") != "none" or g("vague", "none") != "none" \
            or g("widen", 1.0) != 1.0 or g("pick", "dist") != "dist" or g("borrow", "both") != "both" or g("pool_w", "last") != "last" \
            or g("pf_gate", "none") != "none" or g("mix", "M0") not in ("M0", "M1") or abs(float(g("eps", 0)) - 0.45) > 1e-12 \
            or (g("dist", "grid"), g("qw", "softmax"), g("tf_delta", "borrow"), g("tf_on", "match")) != ("grid", "softmax", "borrow", "match"):
        return None
    sfx = ":M1" if g("mix", "M0") == "M1" else ""
    tf = g("th_fuse", "none")
    if tf == "none":
        return "both" + sfx
    if tf not in ("hist", "flat") or g("tf_fc", "post") != "pred":
        return None             # the fused heads of these tables forecast with the propagated posterior (tf_fc "pred")
    if g("tf_rep", "grid") == "grid":
        return ("tf" if tf == "hist" else "tfflat") + sfx
    k = int(g("tf_pseed", 0))
    if k:
        return f"tfp:r{k}" + sfx if tf == "hist" else None
    return ("tfp" if tf == "hist" else "tfpflat") + sfx


def _meta(f):
    """The meta file of the job of a raw / pfdiag file (None if missing)."""
    mf = Path(f).parent.parent / "meta" / (Path(f).name[:-len(".csv.gz")] + ".json")
    return json.loads(mf.read_text()) if mf.exists() else None


def labels_of(meta) -> dict:
    """Head name -> table label from the job's HeadSpecs; a label given to two heads of one job is an error."""
    out = {}
    for h in meta["heads"]:
        lab = label_spec(h)
        if lab is None:
            continue
        if lab in out.values():
            raise SystemExit(f"job {meta.get('key')}: two heads have the table label {lab!r}")
        out[h["name"]] = lab
    return out


def particle_M(meta) -> dict:
    """Head name -> particle count M of its fuser (HeadSpec.tf_M, 0 = the learner's 1024 particles), and replicate
    index -> M for the history rows of the fusers."""
    heads = {h["name"]: int(h.get("tf_M", 0) or 1024) for h in meta["heads"] if h.get("tf_rep", "grid") == "particle"}
    by_pseed = {}
    for h in meta["heads"]:
        if h.get("tf_rep", "grid") == "particle":
            by_pseed.setdefault(int(h.get("tf_pseed", 0)), set()).add(int(h.get("tf_M", 0) or 1024))
    return dict(heads=heads, pseed={k: (v.pop() if len(v) == 1 else np.nan) for k, v in by_pseed.items()})


def tail(method: str) -> str:
    return ("PS" if method.startswith("PS-") else method.split("BRPC-F", 1)[1]).replace("-Gate", "")


def one_stream(arg) -> pd.DataFrame:
    f, cell = arg
    df = rows(f)
    m = _meta(f)
    if m is not None:
        lm = labels_of(m)
        df["lab"] = ["PS" if h == "PS" else lm.get(mt) for h, mt in zip(df["head"], df["method"])]
    else:
        df["lab"] = df["head"].map(label)
    df = df[df["lab"].notna()]
    nt, rev = df.n_true, df.revisit == 1
    out = []
    for name, mk in {"all": nt >= 0, "rev": rev, "rev3": rev & (nt >= 2) & (nt <= 4)}.items():
        g = df[mk].groupby("lab")[METR + ["recall_on"]].mean().reset_index().rename(columns={"lab": "head"})
        g["subset"], g["seed"], g["ts"], g["phase"] = name, int(df.seed.iloc[0]), str(df.tau_source.iloc[0]), str(df.phase.iloc[0])
        g["cell"], g["key"] = cell, Path(f).name[:-len(".csv.gz")]
        out.append(g)
    return pd.concat(out, ignore_index=True)


def one_meta(arg) -> dict:
    f, cell = arg
    m = json.loads(Path(f).read_text())
    th, tt = m.get("timing_heads", {}), m.get("timing_tf", {})
    lm = labels_of(m)
    sec = {lm[n]: v[0] + v[1] for n, v in th.items() if lm.get(n)}
    diag = {lm[n]: v for n, v in tt.get("diag", {}).items() if not n.startswith("_") and lm.get(n)}
    j = m["job"]
    r = dict(cell=cell, key=m["key"], seed=int(j["seed"]), ts=j["tau_source"], phase=j["phase"], T=int(m["T"]), wall=float(m["wall"]),
             peak_rss_mb=m.get("peak_rss_mb"), fuser_grid=float(tt.get("grid_fuser", np.nan)),
             fuser_part=float(sum(tt.get("particle_fuser", {}).values())) if tt else np.nan,
             diag_total=float(sum(tt.get("diag", {}).values())) if tt else np.nan)
    r["grid"] = sum(sec.get(h, 0.0) for h in GRID_HEADS) + r["fuser_grid"]
    r["particle"] = sum(sec.get(h, 0.0) - diag.get(h, 0.0) for h in PART_HEADS) + r["fuser_part"]
    for h in GRID_HEADS + PART_HEADS:
        r[f"sec_{h}"] = sec.get(h, np.nan) - diag.get(h, 0.0)
    return r


def one_diag(arg) -> pd.DataFrame:
    f, cell = arg
    try:
        d = pd.read_csv(f)
    except pd.errors.EmptyDataError:
        d = pd.DataFrame()
    if "head" not in d.columns or d.empty:
        # an empty diagnostics file (no particle head had a match; a v4 job writes the column names without rows):
        # nothing to tabulate; load() lists the job
        return pd.DataFrame()
    m = _meta(f)
    lm = labels_of(m) if m is not None else {}
    d["lab"] = [(lm.get(n) if m is not None else label(tail(n))) if isinstance(n, str) and n else "history" for n in d["head"]]
    # particle count of the row's fuser (ess / M): from the HeadSpec, history rows by their replicate index
    pm = particle_M(m) if m is not None else dict(heads={}, pseed={})
    d["M"] = [pm["heads"].get(n, np.nan) if isinstance(n, str) and n else pm["pseed"].get(int(ps) if ps == ps else 0, np.nan)
              for n, ps in zip(d["head"], d["pseed"] if "pseed" in d.columns else [0] * len(d))]
    d["cell"], d["key"] = cell, Path(f).name[:-len(".csv.gz")]
    # design H: the input window of every batch (full [0, 1] or a half window, the batches the gate neutralises),
    # from the regenerated stream (same seed and configuration as the job)
    d["half"] = np.nan
    j = m["job"] if m is not None else {}
    if j.get("design") == "H":
        from calib.recall.multiregime import MRConfig, make_stream
        st = make_stream(int(j["seed"]), MRConfig(K=j["K"], rho_s=j["rho_s"], n_segments=j["n_segments"],
                                                  phase_mode=j["phase"], design="H",
                                                  **({"recur": float(j["recur"])} if j.get("recur") is not None else {})))
        half = np.array([float(not (b["lo"] == 0.0 and b["hi"] == 1.0)) for b in st.batches])
        th = np.array([float(b["th"]) for b in st.batches])
        tt = d.t.to_numpy(int)
        if np.allclose(th[tt], d.theta_star.to_numpy(float), atol=1e-9):      # the regenerated stream is the job's
            d["half"] = half[tt]
        else:
            print(f"WARNING {f}: the regenerated stream does not match theta*; no window split for this job")
    for c in ("mean_g", "sd_g", "w1"):            # rows without the grid comparison
        if c not in d.columns:
            d[c] = np.nan
    d["dmean"] = d.mean_p - d.mean_g
    d["err_p"] = (d.mean_p - d.theta_star).abs()
    d["err_g"] = (d.mean_g - d.theta_star).abs()
    return d


PF_NOTES: list = []      # jobs of particle heads without (or with an empty) diagnostics file, listed in diagnostics.md


def load(cells: dict, workers: int):
    S, Mt, D = [], [], []
    for cell, d in cells.items():
        d = Path(d)
        keys = json.loads((d / "profile.json").read_text())["job_keys"]
        miss = [k for k in keys if not (d / "meta" / f"{k}.json").exists()]
        if miss:
            raise SystemExit(f"{d}: {len(miss)} of {len(keys)} jobs not finished, e.g. {miss[:3]}")
        # a job with particle heads must have written its diagnostics file: a missing one is listed, not skipped silently
        part = [k for k in keys if any(h.get("tf_rep", "grid") == "particle" and h.get("th_fuse", "none") != "none"
                                       for h in json.loads((d / "meta" / f"{k}.json").read_text())["heads"])]
        nodiag = [k for k in part if not (d / "pfdiag" / f"{k}.csv.gz").exists()]
        if nodiag:
            PF_NOTES.append(f"{cell} ({d}): {len(nodiag)} of the {len(part)} jobs with particle heads have no pfdiag file, e.g. {', '.join(nodiag[:3])}")
            print("WARNING " + PF_NOTES[-1], flush=True)
        with ProcessPoolExecutor(workers) as ex:
            S += list(ex.map(one_stream, [(str(d / "raw" / f"{k}.csv.gz"), cell) for k in keys]))
            Mt += list(ex.map(one_meta, [(str(d / "meta" / f"{k}.json"), cell) for k in keys]))
            dd = list(ex.map(one_diag, [(str(d / "pfdiag" / f"{k}.csv.gz"), cell) for k in part if k not in nodiag]))
        empty = [k for k, x in zip([k for k in part if k not in nodiag], dd) if x.empty]
        if empty:
            PF_NOTES.append(f"{cell} ({d}): {len(empty)} jobs with particle heads have an empty pfdiag file (no particle head had a match), e.g. {', '.join(empty[:3])}")
        D += [x for x in dd if not x.empty]
    return pd.concat(S, ignore_index=True), pd.DataFrame(Mt), (pd.concat(D, ignore_index=True) if D else pd.DataFrame())


def per_seed(X: pd.DataFrame, head: str, met: str, sub: str, cell=None) -> pd.Series:
    """Per-seed mean over the streams of one cell; cell None: per seed the mean over the cells of the per-seed means."""
    x = X[(X["head"] == head) & (X.subset == sub)]
    if cell is not None:
        return x[x.cell == cell].groupby("seed")[met].mean().sort_index()
    return x.groupby(["cell", "seed"])[met].mean().groupby("seed").mean().sort_index()


def per_seed_diff(X: pd.DataFrame, a: str, b: str, met: str, sub: str, cell=None) -> pd.Series:
    """Paired difference a - b: per stream (job) the difference of the two heads' stream means (streams where both
    have a value), then per seed the mean over its streams; cell None: per seed the mean over the cells."""
    x = X[X.subset == sub]
    if cell is not None:
        x = x[x.cell == cell]
    xa = x[x["head"] == a].set_index(["cell", "key"])[[met, "seed"]]
    xb = x[x["head"] == b].set_index(["cell", "key"])[[met]]
    j = xa.join(xb, rsuffix="_b", how="inner")
    j["d"] = j[met] - j[met + "_b"]
    j = j[np.isfinite(j["d"])].reset_index()
    s = j.groupby(["cell", "seed"])["d"].mean()
    return (s.droplevel(0) if cell is not None else s.groupby("seed").mean()).sort_index()


def diff_table(out, X, cells, pairs, met, m1: bool):
    sfx = ":M1" if m1 else ""
    out.extend([f"### {met}, {'M1 (mixture)' if m1 else 'hard decision'}: paired differences, mean [95% t-CI] over seeds", "",
                "| difference | cell | " + " | ".join(SUBS) + " |", "|---|---|" + "---|" * len(SUBS)])
    for lab, a, b in pairs:
        a2 = a + sfx if a != "PS" else a
        b2 = b + sfx if b != "PS" else b
        for cell in list(cells) + [None]:
            vals = [ci(per_seed_diff(X, a2, b2, met, s, cell)) for s in SUBS]
            out.append(f"| {a2} - {b2} | {cell or 'pooled'} | " + " | ".join(vals) + " |")
    out.append("")


def level_table(out, X, cells, met, heads):
    out.extend([f"### {met}: levels, mean [95% t-CI] over seeds", "", "| head | cell | " + " | ".join(SUBS) + " |", "|---|---|" + "---|" * len(SUBS)])
    for h in heads:
        for cell in list(cells) + [None]:
            out.append(f"| {h} | {cell or 'pooled'} | " + " | ".join(ci(per_seed(X, h, met, s, cell), False) for s in SUBS) + " |")
    out.append("")


def seed_table(out, X, cells, pairs, met, subs=("all", "rev3")):
    seeds = sorted(X.seed.unique())
    out.extend([f"### {met}: per-seed values of the differences (mean over the streams of the seed)", "",
                "| difference | cell | subset | " + " | ".join(str(s) for s in seeds) + " |", "|---|---|---|" + "---|" * len(seeds)])
    for a, b in pairs:
        for cell in list(cells) + [None]:
            for s in subs:
                v = per_seed_diff(X, a, b, met, s, cell)
                out.append(f"| {a} - {b} | {cell or 'pooled'} | {s} | " + " | ".join(f"{v.get(k, np.nan):+.4f}" for k in seeds) + " |")
    out.append("")


def overview(X, cells, head_txt: str) -> list:
    """Compact tables: one row per difference (hard decision, then M1), one column per cell and pooled."""
    cols = list(cells) + [None]
    hdr = "| | " + " | ".join(c or "pooled" for c in cols) + " |"
    sep = "|---|" + "---|" * len(cols)
    out = ["# Particle fused theta: overview (mean [95% t-CI] over seeds; per-cell and pooled as in theta_err.md)", "",
           head_txt, ""]
    for sub in SUBS:
        out.extend([f"## theta_err, subset {sub}: levels", "", hdr, sep])
        for h in ["PS", "tf", "tfp", "tfflat", "tfpflat", "tf:M1", "tfp:M1", "tfflat:M1", "tfpflat:M1"]:
            out.append(f"| {h} | " + " | ".join(ci(per_seed(X, h, "theta_err", sub, c), False) for c in cols) + " |")
        out.extend(["", f"## theta_err, subset {sub}: paired differences", "", hdr, sep])
        for sfx in ("", ":M1"):
            for _, a, b in PAIRS_TH:
                a2, b2 = (a + sfx if a != "PS" else a), (b + sfx if b != "PS" else b)
                out.append(f"| {a2} - {b2} | " + " | ".join(ci(per_seed_diff(X, a2, b2, "theta_err", sub, c)) for c in cols) + " |")
        out.append("")
    for met in ("rmse_f", "ls_joint", "cov90"):
        for sub in SUBS:
            out.extend([f"## {met}, subset {sub}: paired differences (levels in forecast.md)", "", hdr, sep])
            for sfx in ("", ":M1"):
                for _, a, b in PAIRS_FC:
                    a2, b2 = (a + sfx if a != "PS" else a), (b + sfx if b != "PS" else b)
                    out.append(f"| {a2} - {b2} | " + " | ".join(ci(per_seed_diff(X, a2, b2, met, sub, c)) for c in cols) + " |")
            out.append("")
    return out


def qs(v) -> str:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if not v.size:
        return "n/a"
    return f"{np.mean(v):.4g} / {np.median(v):.4g} / {np.quantile(v, 0.99):.4g} / {v.max():.4g}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="+", required=True, help="name=folder")
    ap.add_argument("--reps", nargs="*", default=[], help="name=folder of the replicate runs (Monte Carlo reference)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    cells = dict(c.split("=", 1) for c in a.cells)
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    X, Mt, D = load(cells, a.workers)
    X.to_csv(od / "agg_pf.csv", index=False)
    Mt.to_csv(od / "timing_pf.csv", index=False)
    seeds = sorted(X.seed.unique())
    head_txt = (f"Seeds {', '.join(map(str, seeds))}; cells {', '.join(f'{c} ({p})' for c, p in cells.items())}; streams per seed and cell: "
                + ", ".join(f"{c} {X[(X.cell == c)].groupby('seed').key.nunique().min()}" for c in cells) + ".  "
                + "Code of the runs: " + "; ".join(f"{c}: {run_version(p)}" for c, p in cells.items()) + ".")
    doc = __doc__.split("Heads:", 1)[1].strip().replace("\n", " ")
    (od / "overview.md").write_text("\n".join(overview(X, cells, head_txt)), encoding="utf-8")
    # ---------------------------------------------------------------- theta
    out = ["# Particle fused theta: theta error", "", head_txt, "", "Heads: " + doc, ""]
    level_table(out, X, cells, "theta_err", ["PS", "tf", "tfflat", "tfp", "tfpflat", "tf:M1", "tfflat:M1", "tfp:M1", "tfpflat:M1"])
    for m1 in (False, True):
        diff_table(out, X, cells, PAIRS_TH, "theta_err", m1)
    seed_table(out, X, cells, [("tfp", "tf"), ("tfp:M1", "tf:M1"), ("tfpflat", "tfflat")], "theta_err")
    (od / "theta_err.md").write_text("\n".join(out), encoding="utf-8")
    # ---------------------------------------------------------------- forecast metrics
    out = ["# Particle fused theta: forecast metrics", "", head_txt, ""]
    for met in ("rmse_f", "ls_joint", "cov90"):
        level_table(out, X, cells, met, ["PS", "tf", "tfp", "tf:M1", "tfp:M1"])
        for m1 in (False, True):
            diff_table(out, X, cells, PAIRS_FC, met, m1)
    seed_table(out, X, cells, [("tfp", "tf"), ("tfp:M1", "tf:M1")], "rmse_f")
    (od / "forecast.md").write_text("\n".join(out), encoding="utf-8")
    # ---------------------------------------------------------------- runtime
    out = ["# Runtime per stream (seconds; mean over streams, by cell)", "",
           "grid = head_step + head_forecast seconds of tf, tf:M1, tfflat, tfflat:M1 + the grid fuser (add_batch, close_segment); "
           "particle = the same for tfp, tfp:M1, tfpflat, tfpflat:M1 (without their diagnostics) + the particle fuser "
           "(add_batch, close_segment with the FFBSm history).  wall = the whole job (all heads, diagnostics included).", "",
           "| cell | streams | T (mean) | wall | grid | particle | particle / grid | grid fuser | particle fuser | tf | tfp | tfflat | tfpflat | diagnostics | peak RSS MB (max) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for cell in cells:
        m = Mt[Mt.cell == cell]
        out.append(f"| {cell} | {len(m)} | {m['T'].mean():.0f} | {m.wall.mean():.0f} | {m.grid.mean():.1f} | {m.particle.mean():.1f} | "
                   f"{(m.particle / m.grid).mean():.2f} | {m.fuser_grid.mean():.1f} | {m.fuser_part.mean():.1f} | {m['sec_tf'].mean():.1f} | "
                   f"{m['sec_tfp'].mean():.1f} | {m['sec_tfflat'].mean():.1f} | {m['sec_tfpflat'].mean():.1f} | {m.diag_total.mean():.1f} | "
                   f"{pd.to_numeric(m.peak_rss_mb, errors='coerce').max():.0f} |")
    out.extend(["", "By tau source (all cells):", "", "| tau source | grid | particle | particle / grid |", "|---|---|---|---|"])
    for ts, m in Mt.groupby("ts"):
        out.append(f"| {ts} | {m.grid.mean():.1f} | {m.particle.mean():.1f} | {(m.particle / m.grid).mean():.2f} |")
    (od / "runtime.md").write_text("\n".join(out), encoding="utf-8")
    # ---------------------------------------------------------------- diagnostics
    out = ["# Diagnostics of the particle posterior against the grid posterior (same batches, same decisions)", "",
           "Values: mean / median / 99th percentile / max over the rows.  ess = effective sample size of the weights before "
           "the resampling divided by M, the particle count of the row's fuser (HeadSpec.tf_M; 0 = the learner's 1024) (search: at the last batch of the filter; ess_min: smallest over the filter run); "
           "jump_frac = share of the particles that came from the uniform jump of the last move; jump_w = posterior weight "
           "of those particles; W1 = Wasserstein-1 distance to the grid posterior; |dmean| = |mean_p - mean_g|; "
           "sd_p / sd_g = ratio of the standard deviations; err_p - err_g = |mean_p - theta*_t| - |mean_g - theta*_t|.", ""]
    if PF_NOTES:
        out.extend(["MISSING OR EMPTY DIAGNOSTICS FILES (listed, not skipped silently):", ""] + [f"- {n}" for n in PF_NOTES] + [""])
    if len(D):
        out.extend(["| cell | head | kind | rows | ess / M | ess_min / M | jump_frac | jump_w | W1 | abs dmean | sd_p / sd_g | err_p - err_g |",
                    "|---|---|---|---|---|---|---|---|---|---|---|---|"])
        for (cell, lab, kind), g in D.groupby(["cell", "lab", "kind"], sort=False):
            out.append(f"| {cell} | {lab} | {kind} | {len(g)} | {qs(g.ess / g.M)} | {qs(g.ess_min / g.M) if 'ess_min' in g else 'n/a'} | "
                       f"{qs(g.jump_frac) if 'jump_frac' in g else 'n/a'} | {qs(g.jump_w) if 'jump_w' in g else 'n/a'} | {qs(g.w1)} | "
                       f"{qs(g.dmean.abs())} | {qs(g.sd_p / g.sd_g)} | {np.nanmean(g.err_p - g.err_g):+.5f} |")
        out.extend(["", "## Tails: share of the rows with a large particle-vs-grid difference, and their part of the mean err_p - err_g", "",
                    "big = |mean_p - mean_g| > 0.05.  part = (sum of err_p - err_g over the big rows) / (all rows): the mean "
                    "err_p - err_g is part + the rest.  low ess = ess / M < 0.05 before the resampling; jump-led = jump_w > 0.5 "
                    "(most posterior weight on particles that came from the uniform jump of the last move); wide = sd_g > 0.1 "
                    "(the grid posterior itself is wide or multimodal); closer = share of the big rows in which the particle "
                    "mean is closer to theta*_t than the grid mean.", "",
                    "| cell | head | kind | rows | abs dmean > 0.01 | > 0.05 | > 0.1 | low ess | jump-led | mean err_p - err_g | part from big rows | big rows with low ess or jump-led | big rows wide | big rows: particle closer |",
                    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"])
        for (cell, lab, kind), g in D.groupby(["cell", "lab", "kind"], sort=False):
            big = g.dmean.abs() > 0.05
            low = g.ess / g.M < 0.05
            jl = g.jump_w > 0.5 if "jump_w" in g else pd.Series(False, index=g.index)
            de = (g.err_p - g.err_g).to_numpy()
            gb = g[big]
            out.append(f"| {cell} | {lab} | {kind} | {len(g)} | {(g.dmean.abs() > 0.01).mean():.4f} | {big.mean():.4f} | "
                       f"{(g.dmean.abs() > 0.1).mean():.4f} | {low.mean():.4f} | {jl.mean():.4f} | {np.nanmean(de):+.5f} | "
                       f"{np.nansum(de[big.to_numpy()]) / len(g):+.5f} | {((low | jl) & big).sum()} of {int(big.sum())} | "
                       f"{int((gb.sd_g > 0.1).sum())} of {len(gb)} | {(gb.err_p < gb.err_g).mean() if len(gb) else float('nan'):.2f} |")
        out.extend(["", "## err_p - err_g, mean over rows per stream, then per seed (mean over streams), mean [95% t-CI] over seeds", "",
                    "| head | kind | " + " | ".join(list(cells) + ["pooled"]) + " |", "|---|---|" + "---|" * (len(cells) + 1)])
        D["derr"] = D.err_p - D.err_g
        S = D.groupby(["cell", "lab", "kind", "key"]).derr.mean().reset_index()
        S["seed"] = S.key.str.extract(r"^s(\d+)_")[0].astype(int)
        for (lab, kind), g in S[S.kind != "smooth"].groupby(["lab", "kind"]):
            ps = {c: g[g.cell == c].groupby("seed").derr.mean() for c in cells}
            pooled = pd.concat(ps.values(), axis=1).mean(axis=1)
            out.append(f"| {lab} | {kind} | " + " | ".join(ci(ps[c]) for c in cells) + f" | {ci(pooled)} |")
        out.append("")
        if D["half"].notna().any():
            out.extend(["## Design H: rows by the input window of their batch (full [0, 1] or a half window [c, c + 0.5]; "
                        "the gate of the gated cell neutralises exactly the half-window batches: L_t = 1)", "",
                        "big = |mean_p - mean_g| > 0.05; contribution = (sum of err_p - err_g over the rows of that window) / "
                        "(all rows of the head and kind): the two contributions add up to the mean err_p - err_g of the "
                        "first table; closer = share of the big rows in which the particle mean is closer to theta*_t.", "",
                        "| cell | head | kind | window | rows | big | mean err_p - err_g | contribution | closer |",
                        "|---|---|---|---|---|---|---|---|---|"])
            for (cell, lab, kind), g in D[D.half.notna()].groupby(["cell", "lab", "kind"], sort=False):
                for win, w in (("full", g[g.half == 0]), ("half", g[g.half == 1])):
                    de = (w.err_p - w.err_g).to_numpy(float)
                    big = w[w.dmean.abs() > 0.05]
                    out.append(f"| {cell} | {lab} | {kind} | {win} | {len(w)} | {len(big) / max(len(w), 1):.4f} | "
                               f"{np.nanmean(de) if len(w) else float('nan'):+.5f} | {np.nansum(de) / len(g):+.5f} | "
                               f"{(big.err_p < big.err_g).mean() if len(big) else float('nan'):.2f} |")
            out.append("")
    # ---------------------------------------------------------------- replicates (Monte Carlo reference)
    if a.reps:
        reps = dict(r.split("=", 1) for r in a.reps)
        R, _, RD = load(reps, a.workers)
        R.to_csv(od / "agg_pf_reps.csv", index=False)
        rl = sorted(h for h in R["head"].unique() if h.startswith("tfp:r"))
        out.extend(["## Monte Carlo reference: independent particle replicates of the hard head (tf_pseed = k: other draws "
                    "everywhere, history included), same streams and decisions", "",
                    "theta_err differences, mean [95% t-CI] over the seeds of the replicate runs; the spread of r_k - tfp is the "
                    "Monte Carlo noise of a difference between two particle runs.", "",
                    "| difference | cell | " + " | ".join(SUBS) + " |", "|---|---|" + "---|" * len(SUBS)])
        for cell in reps:
            for r in rl:
                out.append(f"| {r} - tfp | {cell} | " + " | ".join(ci(per_seed_diff(R, r, 'tfp', 'theta_err', s, cell)) for s in SUBS) + " |")
            out.append(f"| tfp - tf | {cell} | " + " | ".join(ci(per_seed_diff(R, 'tfp', 'tf', 'theta_err', s, cell)) for s in SUBS) + " |")
            for r in rl:
                out.append(f"| {r} - tf | {cell} | " + " | ".join(ci(per_seed_diff(R, r, 'tf', 'theta_err', s, cell)) for s in SUBS) + " |")
        out.append("")
        if len(RD):
            out.extend(["Per batch: the posterior means of the particle runs (heads tfp, tfp:r<k>, not the flat control; history: the particle fusers "
                        "with tf_pseed 0, 1, ...) against the grid posterior of the same rows (the same for all runs: the decisions do "
                        "not depend on theta).  sd = standard deviation of the posterior mean over the runs; abs dmean = "
                        "|mean_p - mean_g| of the run tfp (history: tf_pseed 0) alone; avg = the mean of the runs; z = (avg - "
                        "mean_g) / (sd / sqrt(runs)).  If the particle-vs-grid differences were Monte Carlo noise (independent, unbiased, "
                        "normal) |z| > the 97.5% t quantile with runs - 1 degrees of freedom (3.18 for 4 runs) in about 5% of the rows and abs(avg - mean_g) would be about half of "
                        "abs dmean; a larger share marks a difference of the algorithm (finite M included) that more runs do not "
                        "remove.  Values: mean / median / 99th percentile / max over the rows.", "",
                        "| cell | kind | rows | sd over runs | abs dmean (one run) | abs(avg - mean_g) | share abs z > t quantile |",
                        "|---|---|---|---|---|---|---|"])
            for (cell, kind), g in RD.groupby(["cell", "kind"]):
                col, idx = ("pseed", ["key", "tau", "t"]) if kind == "smooth" else ("lab", ["key", "t"])
                if kind != "smooth":
                    # the replicate runs only: the hard head tfp and its replicates tfp:r<k> (not the flat control)
                    g = g[g.lab.astype(str).str.fullmatch(r"tfp(:r\d+)?")]
                w = g.pivot_table(index=idx, columns=col, values="mean_p").dropna()
                if w.shape[1] < 2:
                    continue
                zq = float(t_dist.ppf(0.975, w.shape[1] - 1))        # 95% t quantile with runs - 1 degrees of freedom
                mg = g.groupby(idx).mean_g.first().reindex(w.index).to_numpy(float)
                one = w[0 if kind == "smooth" else "tfp"].to_numpy(float)
                sd = w.std(axis=1, ddof=1).to_numpy(float)
                avg = w.mean(axis=1).to_numpy(float)
                with np.errstate(divide="ignore", invalid="ignore"):
                    z = np.abs(avg - mg) / (sd / np.sqrt(w.shape[1]))
                z = np.where(np.isfinite(mg), z, np.nan)
                out.append(f"| {cell} | {kind} | {len(w)} ({w.shape[1]} runs) | {qs(sd)} | {qs(np.abs(one - mg))} | "
                           f"{qs(np.abs(avg - mg))} | {np.mean(z[np.isfinite(mg)] > zq):.4f} (t quantile {zq:.3f}) |")
            out.append("")
    (od / "diagnostics.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od)


if __name__ == "__main__":
    main()
