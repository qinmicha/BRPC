"""Tables of version v4o (retrieval diagnostics of the particle fused head; runner profiles p4o<cell>,
docs/notes/recall_versions.md, workdoc section "v4o").

    python -m calib.recall.summarize_v4o --cells S6=figs/recall/s02/v4o/S6 S=figs/recall/s02/v4o/S \
        H=figs/recall/s02/v4o/H Hn=figs/recall/s02/v4o/Hn --out figs/recall/s02/v4o/summary

One folder per cell, every job of version v4o (meta files), finished (meta, raw and retr files), with the same heads and
the columns the tables read (raw: o_same of the oracle / random heads, written on exactly their rows with recall, and
theta_filt, theta_hat, th_lo90, th_hi90; retr: the oracle diagnostics columns at ref's search steps); anything else stops
the script unless --allow_incomplete (then listed under NOTES).  A stream without search steps with candidates (no
retrieval rows) is valid: zero search steps, no retrieval statistics.  Only the jobs of the folder's job list
(profile.json) that the tables use enter any table (runtime included).

Heads are named from their settings in the meta files (HeadSpec fields), never from their names:
  PS                the restart baseline of the cell (the local learner);  off  the disabled head (no recall);
  ref               the particle fused head with the response (mean-curve) retrieval: theta prior and discrepancy from
                    the entrances the response rule retains (":e0.45:tfp", the method; the reference of every pair);
  flat              flat theta prior, discrepancy borrowed (":e0.45:tfpflat");
  oracle-th         DIAGNOSTIC ORACLE: theta prior from the k_t entrances nearest in the true theta (ret_theta otheta);
  oracle-dl         DIAGNOSTIC ORACLE: discrepancy from the k_t entrances nearest in the true discrepancy (odelta);
  oracle-th+dl      both;  "-top1" (ret_sel top1): the single nearest entrance instead of k_t;
  rnd               control: theta prior from k_t entrances drawn at random from all candidates (equal weights);
  hall              control: theta prior from all candidate entrances (equal weights);
  wend              control: window-end prior (the smoothed laws at the batches aligned with t, only batch t absorbed);
  ":M1"             mixture with the local learner (else hard decision).
Every oracle and control head searches as ref (the same Q_t, decisions, recall timing and M1 start weight) and uses its
random positions (common random numbers).  The theta of a hard particle head never reads its discrepancy: oracle-dl and
oracle-dl-top1 have ref's theta in every row (theta_filt, theta_hat, th_lo90 and th_hi90 compared directly; checks.md).
Metrics (row of batch t = the state after batch t - 1, summarize_v4): theta_err, th_cov90, th_w90, rmse_f, ls_joint,
cov90.  Subsets by the batch of the row: all | rev (true revisits) | rev3 (revisits, n_true 2-4: after 1 to 3 batches) |
first (first visits of a regime, segments after the first: no earlier segment of the true regime; its own earlier
batches can still be candidates when the detected boundaries differ from the true ones, e.g. after a spurious restart
inside the visit; retrieval.md gives the share of such search steps).
Levels and paired differences A - B (B = ref for the oracle and control heads, also rnd / hall / ref - flat and
ref - PS; the same with ":M1"): rows of A and B of the same stream and batch with a value of both; per stream the mean,
per seed the mean over its streams, then mean and 95% t interval over the seeds; pooled: per seed the mean over the
cells (summarize_v4.aggregate).  Split of a difference by the retrieval at the governing search step (raw column
o_same of the oracle / random head: the search step that built the recalled learner of the row): no recall (the head's
row has recall_on != 1) | sets identical (recall, o_same 1: the entrances and weights of theta prior and discrepancy
are the response rule's; for a hard head the row equals ref's) | different (recall, o_same 0); share of the rows and
mean [CI] per state.
Retrieval (retrieval.md; the oracle diagnostics columns of ref's retrieval rows, every search step with candidates,
and of the oracle / random heads' rows at the same step): share of the steps with a candidate of the current true
regime (retr column any_reg), disagreement of the response-nearest entrance with the true-theta- /
true-discrepancy-nearest (entrance, regime), true distances d_theta (theta units) and d_delta (L2 on [0, 1]) of the
response top 1, the best candidate, the q-weighted response set, the oracle set with the response weights, the random
set (rnd's theta-prior entrances; its d_delta from the evaluation-only column o_th_ddl) and all candidates; subsets
all | rev | rev3 (search steps at the batches n_true 1-3 of a revisit: they build the learners of the rev3 rows) |
first, at all steps with candidates and at the matched ones.
Decision (decision.md): oracle - ref for theta_err and rmse_f on rev3 (and all); ref - rnd ("response - random") and
ref - hall ("response - all-history"); call by the interval only: "gain" (upper end < 0: the first-named head is
better), "no gain" (lower end >= 0, or identical: 0 in every seed), "too wide" (contains 0).
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from calib.recall import summarize_v4 as S4
from calib.recall.summarize_tf import code_version

VERSION = "v4o"
METR = ["theta_err", "th_cov90", "th_w90", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3", "first"]
ORACLES = ["oracle-th", "oracle-dl", "oracle-th+dl", "oracle-th-top1", "oracle-dl-top1", "oracle-th+dl-top1"]
CTRLS = ["rnd", "hall"]
SRC = set(ORACLES) | set(CTRLS)            # heads with their own entrance sets (raw column o_same)
OSTATES = [("identical", "sets identical"), ("different", "sets different"), ("norecall", "no recall")]
RSUBS = ["all", "rev", "rev3", "first"]
RSTATS = [("matched", "match (k_t >= 1)"), ("k", "k_t (matched)"),
          ("any_reg", "a candidate of the current regime exists"),
          ("ne_th", "resp-nearest != theta-nearest"), ("ne_th_reg", "regime differs (theta)"),
          ("ne_dl", "resp-nearest != delta-nearest"), ("ne_dl_reg", "regime differs (delta)"),
          ("same_th", "oracle-th set = response set"), ("same_dl", "oracle-dl set = response set"),
          ("dth_resp1", "d_theta resp top1"), ("dth_best", "d_theta best"), ("dth_respq", "d_theta resp set (q)"),
          ("dth_oq", "d_theta oracle set"), ("dth_rnd", "d_theta random set"), ("dth_all", "d_theta all"),
          ("ddl_resp1", "d_delta resp top1"), ("ddl_best", "d_delta best"), ("ddl_respq", "d_delta resp set (q)"),
          ("ddl_oq", "d_delta oracle set"), ("ddl_rnd", "d_delta random set"), ("ddl_all", "d_delta all")]
OCOLS = ["n_true", "o_ne_th", "o_ne_th_reg", "o_ne_dl", "o_ne_dl_reg", "o_dth_resp1", "o_dth_best", "o_dth_respq", "o_dth_oq",
         "o_dth_all", "o_ddl_resp1", "o_ddl_best", "o_ddl_respq", "o_ddl_oq", "o_ddl_all"]
THCOLS = ["theta_filt", "theta_hat", "th_lo90", "th_hi90"]     # compared directly by the hard oracle-dl identity check


def esc(s) -> str:
    """Text of a markdown table cell (a pipe would end the cell)."""
    return str(s).replace("|", "\\|")


def head_label(h: dict):
    """Table label of a head from its HeadSpec fields (see the module text); None for a head outside these tables."""
    g = lambda k, d: h.get(k, d)
    if g("cont", "R1") != "R1" or g("ctrl", "none") != "none" or g("vague", "none") != "none" or g("widen", 1.0) != 1.0 \
            or g("pick", "dist") != "dist" or g("borrow", "both") != "both" or g("pool_w", "last") != "last" \
            or g("pf_gate", "none") != "none" or g("prior", "none") != "none" or g("mix", "M0") not in ("M0", "M1"):
        return None
    m1 = ":M1" if g("mix", "M0") == "M1" else ""
    if g("disabled", False):
        return "off" if not m1 else None
    if g("th_fuse", "none") not in ("hist", "flat") or g("tf_fc", "post") != "pred" or g("tf_rep", "grid") != "particle" \
            or (g("dist", "grid"), g("qw", "softmax"), g("tf_delta", "borrow"), g("tf_on", "match")) != ("grid", "softmax", "borrow", "match") \
            or g("tf_pseed", 0):
        return None
    rt, rd, rs, tp = g("ret_theta", "resp"), g("ret_delta", "resp"), g("ret_sel", "match"), g("tf_prior", "start")
    if g("th_fuse", "") == "flat":
        return "flat" + m1 if (rt, rd, rs, tp, bool(g("oracle", False))) == ("resp", "resp", "match", "start", False) else None
    if tp == "end":
        core = "wend"
    elif rt in ("random", "all"):
        core = "rnd" if rt == "random" else "hall"
        if rd != "resp":
            return None
    elif rt == "otheta" or rd == "odelta":
        if not g("oracle", False):
            return None
        core = "oracle-" + {(1, 0): "th", (0, 1): "dl", (1, 1): "th+dl"}[(int(rt == "otheta"), int(rd == "odelta"))]
        if rs == "top1":
            core += "-top1"
    else:
        core = "ref"
    return core + m1


def pairs_for(labs) -> list:
    """The paired differences of the tables, for the labels present: (name, A, B); B is the reference."""
    P, L = [], set(labs)
    for sfx in ("", ":M1"):
        def add(a, b):
            A, B = a + sfx, (b + sfx if b != "PS" else "PS")
            if A in L and B in L and (f"{A} - {B}", A, B) not in P:
                P.append((f"{A} - {B}", A, B))
        for o in ORACLES + CTRLS + ["wend"]:
            add(o, "ref")
        for c in CTRLS:
            add(c, "flat")
        add("ref", "flat")
        add("ref", "PS")
    return P


def _src(name: str):
    """For a pair X - ref with X an oracle or random head: X (its raw column o_same splits the difference); else None."""
    a, b = name.split(" - ")
    return a if a.replace(":M1", "") in SRC and b.replace(":M1", "") == "ref" else None


def _retr_rows(f: str) -> pd.DataFrame:
    g = Path(f).parent.parent / "retr" / Path(f).name
    try:
        q = pd.read_csv(g, low_memory=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()
    if "event" in q.columns:
        q = q[q.event.isna()]
    return q


def one_stream(arg):
    """Per stream: levels, paired differences (also by the retrieval state of the governing search step), retrieval
    statistics as (sum, n) per label / pair, metric and subset; identity checks (max |difference| or count); stream
    facts; notes (what --allow_incomplete let through: without it the same problems stop the script)."""
    f, cell, key, seed, labmap, pairs, eps, allow_incomplete = arg
    notes = []

    def bad(msg):
        if not allow_incomplete:
            raise SystemExit(msg + "  Stopped; --allow_incomplete makes the tables without it (listed under NOTES).")
        notes.append(msg)
    df = S4.stream_frame([f], labmap)
    o = pd.read_csv(f, usecols=lambda c: c in {"method", "t", "o_same", *THCOLS})
    srcl = sorted(l for l in set(df.lab) if l.replace(":M1", "") in SRC)    # heads with entrance sets of their own
    split = True                                                            # split by retrieval state possible
    if "o_same" not in o.columns:
        o["o_same"] = np.nan
        if srcl:
            bad(f"{f}: raw column o_same missing (heads with entrance sets of their own: {', '.join(srcl)}); the split by "
                f"retrieval state leaves this stream out.")
            split = False
    df = df.merge(o[["method", "t", "o_same"]], on=["method", "t"], how="left", validate="one_to_one")
    M = {k: v for k, v in S4.masks(df, eps).items() if k in SUBS}
    nan = float("nan")
    out, chk = [], []
    # o_same is written on exactly the rows with recall (recall_on = 1) of a head with entrance sets of its own
    for lab in (srcl if split else []):
        h = df[df.lab == lab]
        nb = int((h.o_same.notna() != (h.recall_on == 1)).sum())
        chk.append(dict(check="o_same on exactly the recall rows", pair=lab, metric="", n=int(len(h)), max_abs=float(nb)))
        if nb and split:
            bad(f"{f}: head {lab}: o_same and recall_on disagree on {nb} rows; the split by retrieval state leaves this "
                f"stream out.")
            split = False
    for sub, mk in M.items():
        for lab, h in df[mk].groupby("lab"):
            for met in METR:
                v = h[met].to_numpy(float)
                v = v[np.isfinite(v)]
                out.append(("level", lab, met, sub, float(v.sum()), len(v), nan))
    W = {met: df.pivot_table(index="t", columns="lab", values=met, aggfunc="first") for met in METR}
    OS = df.pivot_table(index="t", columns="lab", values="o_same", aggfunc="first", dropna=False)
    RO = df.pivot_table(index="t", columns="lab", values="recall_on", aggfunc="first", dropna=False)
    tsub = {sub: set(df.t[mk]) for sub, mk in M.items()}
    for name, a, b in pairs:
        src = _src(name) if split else None
        for met in METR:
            w = W[met]
            if a not in w.columns or b not in w.columns:
                continue
            d = (w[a] - w[b]).dropna()
            for sub, ts in tsub.items():
                v = d[d.index.isin(ts)]
                out.append(("diff", name, met, sub, float(v.sum()), len(v), nan))
                if src is None:
                    continue
                # state of A's row: no recall (recall_on != 1); else sets identical (o_same 1) or different (o_same 0)
                s = (OS[src] if src in OS.columns else pd.Series(nan, index=OS.index)).reindex(v.index).to_numpy(float)
                rec = ((RO[src] if src in RO.columns else pd.Series(nan, index=RO.index)).reindex(v.index) == 1).to_numpy()
                for cat, m in zip([c for c, _ in OSTATES], (rec & (s == 1), rec & (s == 0), ~rec)):
                    x = v.to_numpy(float)[m]
                    out.append(("diffon", name, met, f"{sub}|{cat}", float(x.sum()), len(x), len(v)))
                if sub == "all":
                    x = v.to_numpy(float)[rec & (s == 1)]
                    chk.append(dict(check="identical rows", pair=name, metric=met, n=len(x),
                                    max_abs=float(np.abs(x).max()) if len(x) else 0.0))
    # hard oracle-dl heads: their theta estimate and interval ends equal ref's in every row (compared themselves: equal
    # errors, coverage and widths would not show estimates on the two sides of theta*); a value on one side only counts
    # as inf
    hard = [a for a in ("oracle-dl", "oracle-dl-top1") if a in set(df.lab)]
    if hard and "ref" in set(df.lab):
        lack = [c for c in THCOLS if c not in o.columns]
        if lack:
            bad(f"{f}: raw columns {', '.join(lack)} missing (the hard oracle-dl identity check compares "
                f"{', '.join(THCOLS)} directly).")
        o["lab"] = o.method.map(dict(zip(df.method, df.lab)))
        for c in THCOLS:
            if c in lack:
                for a in hard:
                    chk.append(dict(check="hard oracle-dl theta = ref theta (all rows)", pair=f"{a} - ref", metric=c, n=0, max_abs=nan))
                continue
            P = o.pivot_table(index="t", columns="lab", values=c, aggfunc="first", dropna=False)
            for a in hard:
                x = P[a] if a in P.columns else pd.Series(np.nan, index=P.index)
                y = P["ref"] if "ref" in P.columns else pd.Series(np.nan, index=P.index)
                dd = (x - y).abs()
                mx = float("inf") if (x.isna() != y.isna()).any() else (float(dd.max()) if dd.notna().any() else 0.0)
                chk.append(dict(check="hard oracle-dl theta = ref theta (all rows)", pair=f"{a} - ref", metric=c, n=int(len(P)), max_abs=mx))
    # ---- retrieval statistics (ref's search steps with candidates; the oracle / random heads' rows at the same step).
    # A stream without search steps with candidates (no retrieval rows) has zero search steps: no retrieval statistics
    Q = _retr_rows(f)
    if len(Q) and "head" not in Q.columns:
        raise SystemExit(f"{f}: retrieval rows without the column 'head'")
    inv = {}
    for m_, l_ in labmap.items():
        inv.setdefault(l_, m_)
    if "ref" not in inv:
        raise SystemExit(f"{f}: no reference head (ref)")
    q = Q[Q["head"] == inv["ref"]] if len(Q) else pd.DataFrame(columns=["t", "n_ent", "n_sel"])
    q = q[q.n_ent > 0]
    if len(q):
        miss = [c for c in OCOLS if c not in q.columns]
        if miss:
            raise SystemExit(f"{f}: the reference head's retrieval rows lack the oracle diagnostics columns ({', '.join(miss)}); "
                             f"not a v4o run with oracle_diag?")
        s = q.set_index("t")
        other = {lab: Q[Q["head"] == inv[lab]].set_index("t") for lab in ("rnd", "oracle-th", "oracle-dl") if lab in inv}

        def col(lab, c):
            return other[lab][c].reindex(s.index).astype(float) if lab in other and c in other[lab] else nan
        st = pd.DataFrame(index=s.index)
        st["matched"] = (s.Qsize > 0).astype(float)
        st["k"] = s.n_sel.where(s.Qsize > 0).astype(float)
        st["any_reg"] = s["any_reg"].astype(float) if "any_reg" in s.columns else nan
        for c in ("ne_th", "ne_th_reg", "ne_dl", "ne_dl_reg", "dth_resp1", "dth_best", "dth_respq", "dth_oq", "dth_all",
                  "ddl_resp1", "ddl_best", "ddl_respq", "ddl_oq", "ddl_all"):
            st[c] = s["o_" + c].astype(float)
        st["dth_rnd"] = col("rnd", "o_th_dq")
        st["ddl_rnd"] = col("rnd", "o_th_ddl")
        st["same_th"] = col("oracle-th", "o_th_same")
        st["same_dl"] = col("oracle-dl", "o_dl_same")
        rev = (s.revisit == 1).to_numpy()
        nt = s.n_true.to_numpy(float)
        rm = {"all": np.ones(len(s), bool), "rev": rev, "rev3": rev & (nt >= 1) & (nt <= 3),
              "first": ((s.revisit == 0) & (s.seg_true_start > 0)).to_numpy()}
        mt = (s.Qsize > 0).to_numpy()
        for sub, mk in rm.items():
            for steps, mm in (("cand", mk), ("matched", mk & mt)):
                for c, _ in RSTATS:
                    v = st[c].to_numpy(float)[mm]
                    v = v[np.isfinite(v)]
                    out.append(("rstat", c, steps, sub, float(v.sum()), len(v), nan))
    if len(Q):
        # matched count and the same search as ref (checks; also when ref has no row: then every row of another head
        # counts as a violation)
        r = q.set_index("t")["n_sel"]
        for lab, c, ref_col in (("oracle-th", "o_th_n", "n_sel"), ("oracle-dl", "o_dl_n", "n_sel"), ("oracle-th+dl", "o_th_n", "n_sel"),
                                ("rnd", "o_th_n", "n_sel"), ("hall", "o_th_n", "n_ent")):
            if lab in inv:
                x = Q[(Q["head"] == inv[lab]) & (Q.n_sel > 0)]
                nb = int((x[c] != x[ref_col]).sum()) if c in x.columns else len(x)
                chk.append(dict(check=f"entrance count {c} = {ref_col}", pair=lab, metric="", n=len(x), max_abs=float(nb)))
                y = Q[(Q["head"] == inv[lab]) & (Q.n_ent > 0)].set_index("t")["n_sel"]
                chk.append(dict(check="k_t = ref's k_t at every search step", pair=lab, metric="", n=len(y),
                                max_abs=float((y.reindex(r.index) != r).sum() + abs(len(y) - len(r)))))
        if "wend" in inv:
            x = Q[Q["head"] == inv["wend"]]
            chk.append(dict(check="window-end batches clipped to the segment end", pair="wend", metric="", n=int((x.n_sel > 0).sum()),
                            max_abs=float(x["wend_clip"].fillna(0).sum()) if "wend_clip" in x.columns else nan))
    R = pd.DataFrame(out, columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"])
    R["cell"], R["key"], R["seed"] = cell, key, seed
    C = pd.DataFrame(chk)
    if len(C):
        C["cell"], C["key"], C["seed"] = cell, key, seed
    ps = df[df.lab == "PS"]
    segs = ps.drop_duplicates("seg") if "seg" in ps.columns else ps.iloc[:0]
    facts = dict(cell=cell, key=key, seed=seed, segments=int(len(segs)), revisits=int((segs.revisit == 1).sum()) if len(segs) else 0,
                 search_steps=int(len(q)))
    return R, C, facts, notes


def load_cell(cell: str, d: str, allow_incomplete: bool, notes: list):
    """Job list, label map and files of a cell (one folder); strict: every job finished, of version v4o, with the
    same heads (else SystemExit unless allow_incomplete)."""
    d = Path(d)
    man = json.loads((d / "profile.json").read_text())
    keys = list(man["job_keys"])
    labmaps, files, vers, miss = {}, {}, set(), []

    def bad(msg):
        if not allow_incomplete:
            raise SystemExit(msg + "  Stopped; --allow_incomplete makes the tables from what is there.")
        notes.append(msg)
    for x in keys:
        mf = d / "meta" / f"{x}.json"
        if not mf.exists() or not all((d / sub / f"{x}.csv.gz").exists() for sub in ("raw", "retr")):
            miss.append(x)
            continue
        m = json.loads(mf.read_text())
        v = str(m["job"].get("version", "before v4"))
        vers.add(v)
        if v != VERSION or not m["job"].get("oracle_diag"):
            bad(f"{cell} ({d}), job {x}: version {v!r}, oracle_diag {m['job'].get('oracle_diag')!r} (a v4o table needs "
                f"version {VERSION!r} with oracle_diag).")
            continue
        lm = {}
        for h in m["heads"]:
            lab = head_label(h)
            if lab is None:
                continue
            if lab in lm.values():
                raise SystemExit(f"{mf}: two heads have the label {lab!r}")
            lm[h["name"]] = lab
        labmaps[x] = lm
        files[x] = str(d / "raw" / f"{x}.csv.gz")
    if miss:
        bad(f"{cell} ({d}): {len(miss)} of {len(keys)} jobs not finished (meta, raw or retr file missing), e.g. {', '.join(miss[:3])}.")
    allhead = sorted(set(l for lm in labmaps.values() for l in lm.values()))
    for x, lm in labmaps.items():
        lack = [l for l in allhead if l not in lm.values()]
        if lack:
            bad(f"{cell}, job {x}: heads missing: {', '.join(lack)}.")
    if "ref" not in allhead:
        raise SystemExit(f"{cell} ({d}): no reference head (particle fused head with the response retrieval)")
    info = dict(cell=cell, dir=str(d), profile=man.get("profile"), code=code_version(str(d)), version=", ".join(sorted(vers)) or "unknown",
                jobs=len(keys), missing=len(miss))
    return keys, labmaps, files, info, allhead


def aggregate(R: pd.DataFrame, cells: list) -> pd.DataFrame:
    """summarize_v4.aggregate, one name at a time (its lines of a name read only that name's rows: the same result,
    without the cost of filtering every line against all rows)."""
    parts = [S4.aggregate(g, cells) for _, g in R.groupby("name", sort=True)]
    return pd.concat([p for p in parts if len(p)], ignore_index=True) if parts else pd.DataFrame()


def dcall(lo, hi, mean) -> str:
    """Call of a decision line by the interval only (A - B; "gain": A is lower, i.e. better, in every metric used)."""
    if mean == 0 and lo == 0 and hi == 0:
        return "no gain (identical: 0 in every seed)"
    if not np.isfinite(lo):
        return "n/a (< 2 seeds)"
    if hi < 0:
        return "gain"
    if lo >= 0:
        return "no gain"
    return "too wide"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="+", required=True, help="name=folder")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--eps", type=float, default=0.45, help="the heads' search threshold (summarize_v4.masks; not used by these subsets)")
    ap.add_argument("--allow_incomplete", action="store_true")
    a = ap.parse_args(argv)
    cells = {}
    for c in a.cells:
        name, d = c.split("=", 1)
        if "," in d:
            raise SystemExit(f"--cells {c}: one folder per cell")
        cells[name] = d
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    notes, infos, tasks, expected, used = [], [], [], {}, {}
    for cell, d in cells.items():
        keys, labmaps, files, info, allhead = load_cell(cell, d, a.allow_incomplete, notes)
        infos.append(info)
        expected[cell] = allhead
        used[cell] = [k for k in keys if k in labmaps]          # the jobs of the profile's list that the tables use
        for k in used[cell]:
            seed = int(k.split("_", 1)[0][1:])
            labs = ["PS"] + sorted(set(labmaps[k].values()))
            tasks.append((files[k], cell, k, seed, labmaps[k], pairs_for(labs), a.eps, a.allow_incomplete))
    if not tasks:
        raise SystemExit("no finished job")
    if a.workers > 1:
        with ProcessPoolExecutor(a.workers) as ex:
            parts = list(ex.map(one_stream, tasks))
    else:
        parts = [one_stream(t) for t in tasks]
    for p in parts:
        notes += p[3]
    R = pd.concat([p[0] for p in parts], ignore_index=True)
    C = pd.concat([p[1] for p in parts if len(p[1])], ignore_index=True) if any(len(p[1]) for p in parts) else pd.DataFrame()
    facts = pd.DataFrame([p[2] for p in parts])
    A = aggregate(R, list(cells))
    A.to_csv(od / "v4o_tables.csv", index=False)
    R.to_csv(od / "v4o_streams.csv.gz", index=False)
    seeds = sorted(R.seed.unique())
    head = ["# Version v4o (retrieval diagnostics; oracle heads are DIAGNOSTIC ORACLES that read the true regime quantities)", "",
            "Runs: " + "; ".join(f"{i['cell']}: {i['dir']} (profile {i['profile']}, version {i['version']}, code {i['code']}, "
                                 f"{i['jobs'] - i['missing']} of {i['jobs']} jobs)" for i in infos) + ".",
            f"Seeds: {', '.join(map(str, seeds))}.  Version line: v4o (docs/notes/recall_versions.md).", ""]
    if notes:
        head += ["NOTES (what --allow_incomplete let through: missing jobs, heads or columns, listed explicitly):", ""] + \
                [f"- {n}" for n in notes] + [""]
    else:
        head += ["Every job of every folder is finished, of version v4o, every job of a cell has the same heads, and every "
                 "stream has the columns the tables read.", ""]
    head += ["Heads in each cell: " + "; ".join(f"{c}: {', '.join(['PS'] + v)}" for c, v in expected.items()) + ".", ""]
    head += ["Heads are named " + __doc__.split("Heads are named", 1)[1].strip().replace("\n", " "), ""]
    lines = lambda r: f"{S4.fmt(r['mean'])} [{S4.fmt(r.lo)}, {S4.fmt(r.hi)}]"
    # ---- streams
    out = list(head) + ["## Streams (search steps: ref's search steps with candidates; a stream without any adds no "
                        "retrieval statistic)", "",
                        "| cell | streams | segments (mean) | revisits (mean) | search steps (mean) | streams without search steps |",
                        "|---|---|---|---|---|---|"]
    for cell, g in facts.groupby("cell", sort=False):
        out.append(f"| {esc(cell)} | {len(g)} | {g.segments.mean():.1f} | {g.revisits.mean():.1f} | {g.search_steps.mean():.1f} | "
                   f"{int((g.search_steps == 0).sum())} |")
    out.append("")
    # ---- levels
    out += ["## Levels: mean [95% t-CI] over seeds (n rows / streams / seeds)", ""]
    for met in METR:
        for sub in SUBS:
            L = A[(A.kind == "level") & (A.metric == met) & (A.subset == sub)]
            if not len(L):
                continue
            out += [f"### {met}, subset {sub}", "", "| head | cell | mean [95% CI] | n rows | n streams | n seeds |", "|---|---|---|---|---|---|"]
            for _, r in L.sort_values(["name", "cell"]).iterrows():
                out.append(f"| {esc(r['name'])} | {esc(r.cell)} | {lines(r)} | {r.n_rows} | {r.n_streams} | {esc(S4.seeds_txt(r))} |")
            out.append("")
    (od / "levels.md").write_text("\n".join(out), encoding="utf-8")
    # ---- differences, and their split by the retrieval state of the governing search step
    out = list(head) + ["## Paired differences A - B: mean [95% t-CI] over seeds; call = which side when the interval "
                        "excludes 0, \"too wide\" when it contains 0", ""]
    for met in METR:
        for sub in SUBS:
            Dd = A[(A.kind == "diff") & (A.metric == met) & (A.subset == sub)]
            if not len(Dd):
                continue
            out += [f"### {met}, subset {sub}", "", "| A - B | cell | mean [95% CI] | call | n rows | n streams | n seeds |",
                    "|---|---|---|---|---|---|---|"]
            for _, r in Dd.iterrows():
                aa, bb = r["name"].split(" - ")
                out.append(f"| {esc(r['name'])} | {esc(r.cell)} | {lines(r)} | {esc(S4.call(r.lo, r.hi, aa, bb, r['mean']))} | "
                           f"{r.n_rows} | {r.n_streams} | {esc(S4.seeds_txt(r))} |")
            out.append("")
    out += ["## The same differences split by the retrieval at the governing search step (raw column o_same of the oracle / "
            "random head): share of the rows; mean [95% t-CI] over the seeds with rows in the state; = identical (0 in every "
            "seed), < / > the interval excludes 0, ~ too wide.  No recall: the head's row has recall_on != 1; else sets "
            "identical (o_same 1): theta-prior and discrepancy entrances and weights equal the response rule's (a hard "
            "head's row then equals ref's; an M1 head's mixture weight carries the earlier batches of the segment), or "
            "different (o_same 0).", ""]
    sym = lambda lo, hi, m=np.nan: "=" if (m == 0 and lo == 0 and hi == 0) else \
        ("n/a" if not np.isfinite(lo) else (">" if lo > 0 else ("<" if hi < 0 else "~")))
    Don = A[A.kind == "diffon"] if "share" in A.columns else A.iloc[:0]
    for met in METR:
        for sub in SUBS:
            X = Don[(Don.metric == met) & Don.subset.str.startswith(sub + "|")]
            if not len(X):
                continue
            out += [f"### {met}, subset {sub}", "", "| A - B | cell | " + " | ".join(t for _, t in OSTATES) + " | n seeds |",
                    "|---|---|" + "---|" * len(OSTATES) + "---|"]
            for (name, cell), g in X.groupby(["name", "cell"], sort=False):
                cv = []
                for cat, _ in OSTATES:
                    r = g[g.subset == f"{sub}|{cat}"]
                    if not len(r):
                        cv.append("share 0")
                        continue
                    r = r.iloc[0]
                    cv.append(f"share {r.share:.2f}" + (f"; {lines(r)} {sym(r.lo, r.hi, r['mean'])}" if r.n_rows > 0 else ""))
                out.append(f"| {esc(name)} | {esc(cell)} | " + " | ".join(esc(x) for x in cv) + f" | {int(g.seeds_diff.max())} |")
            out.append("")
    (od / "differences.md").write_text("\n".join(out), encoding="utf-8")
    # ---- retrieval statistics
    Rs = A[A.kind == "rstat"]
    out = list(head) + ["## Retrieval at the search steps of ref (every step with candidates: \"cand\"; with k_t >= 1: "
                        "\"matched\"): mean [95% t-CI] over seeds of the per-stream means.  Disagreement: shares of the steps "
                        "whose response-nearest entrance (top of the response order) differs from the true-theta- / "
                        "true-discrepancy-nearest one, and whose regimes differ.  Distances: d_theta = sqrt(mean over the "
                        "aligned pairs of (theta* - theta*)^2), d_delta = sqrt(mean over the pairs of int_0^1 "
                        "(delta* - delta*)^2); \"set\" = weighted mean over the entrances of the set (response: q; oracle: "
                        "the response weights in oracle order; random: equal; all: equal); the random set is rnd's theta-prior "
                        "set (d_delta of it: evaluation only, rnd borrows the response set's discrepancy).  Subsets: rev = "
                        "steps in true revisit segments, rev3 = their batches n_true 1-3, first = first visits (no earlier "
                        "segment of the true regime; a candidate of the current regime exists only when the detected "
                        "boundaries differ from the true ones, e.g. after a spurious restart inside the visit: line \"a "
                        "candidate of the current regime exists\"; else the oracle takes other regimes' entrances).", ""]
    for steps in ("cand", "matched"):
        for sub in RSUBS:
            X = Rs[(Rs.metric == steps) & (Rs.subset == sub)]
            if not len(X):
                continue
            out += [f"### steps {steps}, subset {sub}", "", "| statistic | " + " | ".join(esc(c) for c in cells) +
                    (" | pooled |" if len(cells) > 1 else " |"), "|---|" + "---|" * (len(cells) + (len(cells) > 1))]
            for c, label in RSTATS:
                xs = X[X.name == c]
                if not len(xs):
                    continue
                vals = []
                for cell in list(cells) + (["pooled"] if len(cells) > 1 else []):
                    r = xs[xs.cell.str.startswith("pooled")] if cell == "pooled" else xs[xs.cell == cell]
                    vals.append(lines(r.iloc[0]) + f" (n {int(r.iloc[0].n_rows)})" if len(r) else "")
                out.append(f"| {esc(label)} | " + " | ".join(esc(v) for v in vals) + " |")
            out.append("")
    (od / "retrieval.md").write_text("\n".join(out), encoding="utf-8")
    # ---- decision
    D = []
    for sfx in ("", ":M1"):
        for o in ORACLES:
            for met in ("theta_err", "rmse_f"):
                for sub in ("rev3", "all"):
                    D.append(("oracle - response", f"{o}{sfx} - ref{sfx}", f"{o}{sfx} - ref{sfx}", met, sub, 1.0))
        for c, what in (("rnd", "response - random"), ("hall", "response - all-history")):
            for met in ("theta_err", "rmse_f"):
                for sub in ("rev3", "all"):
                    D.append((what, f"ref{sfx} - {c}{sfx}", f"{c}{sfx} - ref{sfx}", met, sub, -1.0))
    drows = []
    for block, shown, name, met, sub, sign in D:
        X = A[(A.kind == "diff") & (A.name == name) & (A.metric == met) & (A.subset == sub)]
        for _, r in X.iterrows():
            m, lo, hi = (r["mean"], r.lo, r.hi) if sign > 0 else (-r["mean"], -r.hi, -r.lo)
            m, lo, hi = (0.0 if v == 0 else v for v in (m, lo, hi))
            drows.append(dict(block=block, pair=shown, metric=met, subset=sub, cell=r.cell, mean=m, lo=lo, hi=hi,
                              call=dcall(lo, hi, m), n_rows=r.n_rows, n_streams=r.n_streams, n_seeds=r.n_seeds))
    Dt = pd.DataFrame(drows)
    Dt.to_csv(od / "decision.csv", index=False)
    out = list(head) + ["## Decision: mean [95% t-CI] over seeds; call by the interval only: gain (upper end < 0: the "
                        "first-named head is better), no gain (lower end >= 0, or identical), too wide (contains 0).  "
                        "Block 1: oracle - response (ref); block 2: response - random (ref - rnd) and response - all-history "
                        "(ref - hall).", ""]
    for block in ("oracle - response", "response - random", "response - all-history"):
        X = Dt[Dt.block == block] if len(Dt) else Dt
        if not len(X):
            continue
        out += [f"### {block}", "", "| pair | metric | subset | cell | mean [95% CI] | call | n rows | n seeds |",
                "|---|---|---|---|---|---|---|---|"]
        for _, r in X.iterrows():
            out.append(f"| {esc(r.pair)} | {r.metric} | {r.subset} | {esc(r.cell)} | {S4.fmt(r['mean'])} [{S4.fmt(r.lo)}, "
                       f"{S4.fmt(r.hi)}] | {esc(r.call)} | {r.n_rows} | {r.n_seeds} |")
        out.append("")
    (od / "decision.md").write_text("\n".join(out), encoding="utf-8")
    # ---- checks
    out = list(head) + ["## Checks (every stream; max |difference| or count of violations; expected 0)", ""]
    if len(C):
        C.to_csv(od / "checks.csv", index=False)
        G = C.groupby(["check", "pair", "metric", "cell"], sort=False).agg(n=("n", "sum"), max_abs=("max_abs", "max"),
                                                                           streams=("key", "nunique")).reset_index()
        out += ["| check | head / pair | metric | cell | rows or steps | streams | max |", "|---|---|---|---|---|---|---|"]
        for _, r in G.iterrows():
            out.append(f"| {esc(r.check)} | {esc(r.pair)} | {r.metric} | {esc(r.cell)} | {r.n} | {r.streams} | {r.max_abs:.3g} |")
        hard_bad = G[(G.check != "identical rows") | ~G.pair.str.contains(":M1")]
        hard_bad = hard_bad[hard_bad.max_abs > 0]
        out += ["", "Hard heads and counts: " + ("all 0." if not len(hard_bad) else f"{len(hard_bad)} line(s) not 0 (see above).  ") +
                "  M1 heads on identical rows: the mixture weight carries the earlier batches of the segment, not 0 in general.", ""]
    (od / "checks.md").write_text("\n".join(out), encoding="utf-8")
    # ---- runtime
    out = list(head) + ["## Runtime per stream (seconds, mean over the streams of the cell that the tables use: the jobs of "
                        "the folder's job list, finished and not left out): wall, local learner, and per head head_step + "
                        "head_forecast", ""]
    T = []
    for cell, d in cells.items():
        for k in used[cell]:
            m = json.loads((Path(d) / "meta" / f"{k}.json").read_text())
            lm = {h["name"]: head_label(h) for h in m["heads"]}
            r = dict(cell=cell, wall=m["wall"], local=m["timing"]["local"])
            for n, v in (m.get("timing_heads") or {}).items():
                r[lm.get(n) or n] = v[0] + v[1]
            T.append(r)
    if T:
        T = pd.DataFrame(T)
        cols = [c for c in T.columns if c not in ("cell", "wall", "local")]
        out += ["| cell | streams | wall | local | " + " | ".join(esc(c) for c in cols) + " |", "|---|---|---|---|" + "---|" * len(cols)]
        for cell, g in T.groupby("cell", sort=False):
            out.append(f"| {esc(cell)} | {len(g)} | {g.wall.mean():.0f} | {g.local.mean():.0f} | " +
                       " | ".join(f"{g[c].mean():.1f}" if g[c].notna().any() else "" for c in cols) + " |")
    (od / "runtime.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od)


if __name__ == "__main__":
    main()
