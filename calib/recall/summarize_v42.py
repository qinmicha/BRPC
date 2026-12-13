"""Tables of version v4.2 full (the coverage gate set per head, HeadSpec.tf_kappa, and in the local learner; runner
profiles p42H, p42Hg, p42Hk, p42P, p42Pg, p42Pk; docs/notes/recall_versions.md, workdoc section "v4.2 full").

    python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H Hg=figs/recall/s02/v4.2/full/Hg \\
        Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P Pg=figs/recall/s02/v4.2/full/Pg \\
        Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary

Cells and families.  One folder per cell (one profile); every job of its job list (profile.json) finished (meta, raw and
retr files), of version "v4.2 full", with the same heads; the raw rows of every job cover every head of its meta file and
the local learner at every batch t = 1..T-1, once (checked before any table).  The jobs of a cell give its design
(partial_share: none = design H, 1 = every batch partial) and the gate of its local learner (method suffix: none = k0,
-Gate = kinf, -Gk<K> = k<K>; the same in every job of the cell).  The cells of one design form a family (H: p42H, p42Hg,
p42Hk; P: p42P, p42Pg, p42Pk) with one cell per local gate and the same streams (seed, phase, tau source) in every cell.
Families are never pooled with each other.  Anything else stops the script unless --allow_incomplete (then listed under
NOTES: a stream with incomplete raw rows is left out of every table; a stream missing in a cell of its family is left out
of the method-level lines that need that cell).

Heads are named from their HeadSpec fields in the meta files, never from their names: <type>@<gate>, with type
  ref     particle fused head, theta prior and discrepancy from the response retrieval (":e0.45:tfp", the method);
  ref:M1  its M1 twin (mixture with the local learner);
  flat    flat theta prior, discrepancy from the response retrieval (":e0.45:tfpflat");
  hall    theta prior from all candidates, discrepancy from the response set (":e0.45:tfp:hall"; all-history control);
  loc     improved local (":tfploc": flat theta prior, fresh discrepancy, at every batch; nothing from history);
and gate the head's tf_kappa (theta_fuse_pf.kappa_tag): k0 no gate, k4 tempered (alpha_t = (q_t / 4) ** 4), kinf the
binary gate; k2 and k8 for ref and ref:M1 only.  PS: the restart baseline (the cell's local learner).

Two comparisons.
1. Method level (the question: no gate, the tempered gate kappa = 4 or the binary gate, everywhere).  Method <type>@K =
   head <type>@K of the cell of the family whose local learner has the gate K (family H: k0 p42H, k4 p42Hk, kinf p42Hg;
   family P: k0 p42P, k4 p42Pk, kinf p42Pg); PS@K = that cell's local learner.  A difference A - B of methods from two cells pairs the rows of the same data stream (seed,
   phase, tau source; checked: the same truth in every cell) and batch: the learners of the two cells draw different
   random numbers (no common random numbers) and, under wcusum and bocpd, the local learners detect different change
   points; the difference is that of the whole method.  ref - loc / flat / hall at one gate K: both heads of the cell
   with the local gate K.  Change-point detection of the local learners (as summarize_s2.run_rows): detected change
   points per stream (n_detected), share of the true change points before the last batch detected within 2 batches
   (det_within2), share of the detections more than 2 batches from every true change point (false_alarm); tau sources
   wcusum and bocpd (oracle: the true change points).
2. Fuser gate only (one cell, local learner <g>): head <type>@K - <type>@K' of the same pass: the same stream, local
   learner, change points, archive and random numbers; only the head's theta likelihood differs (checked per stream:
   the same search steps and recall rows at every K).  Rows without recall and the M1 mixtures carry the cell's local
   learner and the borrowed discrepancy its archive, so such a line says what the fuser's gate does with all else fixed,
   not what the method does under that gate: its rmse_f, cov90 and M1 lines are marked "not method-level".
In a family whose batches are all partial (P, partial_share 1) the binary gate never updates theta (the kinf heads and the
local learner of p42Pg): kinf there is a prior-only floor, not a method; marked in every table.
Metrics (row of batch t = the state after batch t - 1; summarize_v4): theta_err = |E[theta | batches up to t - 1] -
theta*_{t-1}| (the theta MAE), th_cov90 and th_w90 (coverage and width of the central 90% theta interval), rmse_f
(forecast), ls_joint (joint log score), cov90 (coverage of the 90% predictive interval).  No discrepancy error: neither
the raw rows nor any earlier summary has one.  Subsets all | rev | rev3 (revisits, n_true 2-4) | first
(summarize_v4.masks).  Levels and paired differences: per stream the mean, per seed the mean over its streams, then the
mean and a 95% t interval over the seeds (>= 2 seeds; one seed: the mean alone, marked "1 seed, no interval").  Every
table per tau source (oracle, wcusum, bocpd: the streams of that source) and pooled over the tau sources (tau "all": per
seed the mean over all its streams); each cell and each family on its own.
"""
from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from calib.recall import summarize_v4 as S4
from calib.recall import summarize_v41a as V41
from calib.recall import summarize_v4o as SO
from calib.recall.local import GATE, split_tgate
from calib.recall.summarize_tf import code_version
from calib.recall.theta_fuse_pf import kappa_tag

VERSION = "v4.2 full"
METR = ["theta_err", "th_cov90", "th_w90", "rmse_f", "ls_joint", "cov90"]
DET = ["n_detected", "det_within2", "false_alarm"]
SUBS = ["all", "rev", "rev3", "first"]
TAUS = ["all", "oracle", "wcusum", "bocpd"]
TYPES = ["ref", "ref:M1", "flat", "hall", "loc"]
GATES = ["k0", "k4", "kinf"]                     # the gate settings of every head type
GATE_PAIRS = [("k4", "kinf"), ("k4", "k0"), ("kinf", "k0"), ("k8", "k4"), ("k2", "k4")]
QUEST = {("k4", "kinf"): "tempered gate (kappa 4) vs binary gate", ("k4", "k0"): "tempered gate (kappa 4) vs no gate",
         ("kinf", "k0"): "binary gate vs no gate", ("k8", "k4"): "kappa 8 vs kappa 4", ("k2", "k4"): "kappa 2 vs kappa 4"}
CONTROLS = (("loc", "the improved local"), ("flat", "the flat theta prior"), ("hall", "the all-history control"))
ANSWER_CELLS = [("theta_err", "all"), ("theta_err", "rev3"), ("rmse_f", "all"), ("th_cov90", "all"), ("cov90", "all")]
COVER = ("th_cov90", "cov90")                    # coverage: compared with the nominal 0.9, no "better" by sign
NOT_METHOD = ("rmse_f", "ls_joint", "cov90")     # fuser gate only lines that read the cell's archive and discrepancy
GATE_TABLE = [("theta_err", "rev3"), ("theta_err", "all"), ("rmse_f", "rev3"), ("rmse_f", "all"), ("th_cov90", "all"),
              ("cov90", "all")]
FLOOR = "prior-only floor"
esc = SO.esc


def head_label(h: dict):
    """Table label <type>@<gate> of a head from its HeadSpec fields (see the module text); None for a head outside these
    tables (also every head without tf_kappa)."""
    k = h.get("tf_kappa")
    if k is None or isinstance(k, bool):
        return None
    try:
        k = float(k)
    except (TypeError, ValueError):
        return None
    if math.isnan(k) or k < 0:
        return None
    base = {a: b for a, b in h.items() if a != "tf_kappa"}
    lab = V41.head_label(base)                     # ref, ref:M1, flat, hall, loc, ... of the head without tf_kappa
    if lab is None:
        return None
    core, m1 = (lab[:-3], ":M1") if lab.endswith(":M1") else (lab, "")
    if core not in ("ref", "flat", "hall", "loc") or (m1 and core != "ref"):
        return None
    return f"{core}{m1}@{kappa_tag(k)}"


def local_gate(local: str) -> str:
    """The gate tag of a local learner from its method name: k0 (no suffix), kinf (-Gate), k<K> (-Gk<K>)."""
    k = split_tgate(local)[1]
    if k is not None:
        return kappa_tag(k)
    return "kinf" if local.endswith(GATE) else "k0"


def family_of(ps) -> str:
    """Family name of a design: H (design H), P (every batch partial), else ps<share>."""
    if ps is None:
        return "H"
    return "P" if float(ps) == 1.0 else f"ps{float(ps):g}"


def is_floor(ps, gate) -> bool:
    """kinf where every batch is partial: the binary gate never updates theta (a prior-only floor)."""
    return gate == "kinf" and ps is not None and float(ps) >= 1.0


def split(lab: str):
    """(type, gate) of a label; (lab, None) for PS."""
    return tuple(lab.rsplit("@", 1)) if "@" in lab else (lab, None)


def gate_key(g: str) -> float:
    """Order of the gate tags: by kappa (kinf last)."""
    return float("inf") if g == "kinf" else float(g[1:])


def pairs_for(labs) -> list:
    """The within-cell paired differences, for the labels present: (name, A, B)."""
    P, L = [], set(labs)

    def add(a, b):
        if a in L and b in L and all(p[0] != f"{a} - {b}" for p in P):
            P.append((f"{a} - {b}", a, b))
    for t in ("ref", "ref:M1"):                    # the gate settings of the reference
        for ga, gb in GATE_PAIRS:
            add(f"{t}@{ga}", f"{t}@{gb}")
    for g in GATES:                                # within each gate setting: the method against its controls
        for x, _ in CONTROLS:
            add(f"ref@{g}", f"{x}@{g}")
    for x, _ in CONTROLS:                          # context: the gate settings of the controls
        for ga, gb in GATE_PAIRS[:3]:
            add(f"{x}@{ga}", f"{x}@{gb}")
    return P


def method_pairs(labs) -> list:
    """The method-level paired differences, for the labels present: every type (and PS) across the gates, and the method
    against its controls at each gate."""
    P, L = [], set(labs)

    def add(a, b):
        if a in L and b in L and all(p[0] != f"{a} - {b}" for p in P):
            P.append((f"{a} - {b}", a, b))
    for t in ["ref", "ref:M1", "PS", "flat", "hall", "loc"]:
        for ga, gb in GATE_PAIRS[:3]:
            add(f"{t}@{ga}", f"{t}@{gb}")
    for g in GATES:
        for x, _ in CONTROLS:
            add(f"ref@{g}", f"{x}@{g}")
    return P


def gate_checks(f: str, labmap: dict) -> list:
    """Per head type, every gate setting against the first one present (k0 when there): recall on the same raw rows, and
    (heads that search: every type but the M1 twins) the same search steps (retrieval rows: t, n, n_ent, Qsize, n_sel;
    for loc its build rows); count of rows that differ (0 expected: the response rule reads no learner)."""
    inv = {lab: m for m, lab in labmap.items()}
    by_type = {}
    for lab in inv:
        t, g = split(lab)
        by_type.setdefault(t, []).append(lab)
    raw = pd.read_csv(f, usecols=["method", "t", "recall_on"])
    Q = SO._retr_rows(f)
    cols = ["t", "n", "n_ent", "Qsize", "n_sel"]
    out = []
    for t, labs in sorted(by_type.items()):
        labs = sorted(labs, key=lambda l: gate_key(split(l)[1]))
        r0 = raw[raw.method == inv[labs[0]]].set_index("t").recall_on
        for lab in labs[1:]:
            r1 = raw[raw.method == inv[lab]].set_index("t").recall_on
            nb = int((r1.reindex(r0.index) != r0).sum()) + abs(len(r1) - len(r0))
            out.append(dict(check="recall on the same rows at every gate setting", pair=f"{lab} vs {labs[0]}", metric="",
                            n=int(len(r0)), max_abs=float(nb)))
        if t.endswith(":M1"):
            continue                               # an M1 twin follows its leader: no search of its own
        miss = [c for c in cols if len(Q) and c not in Q.columns]
        if miss:
            raise SystemExit(f"{f}: retrieval rows without the columns {miss}")

        def steps(lab):
            if not len(Q):
                return pd.DataFrame(columns=cols)
            x = Q[Q["head"] == inv[lab]]
            return x[cols].reset_index(drop=True).astype(float).fillna(-1.0)
        q0 = steps(labs[0])
        for lab in labs[1:]:
            q1 = steps(lab)
            m = min(len(q0), len(q1))
            nb = int((q0.iloc[:m].to_numpy() != q1.iloc[:m].to_numpy()).any(axis=1).sum()) + abs(len(q0) - len(q1))
            out.append(dict(check="the same search steps at every gate setting", pair=f"{lab} vs {labs[0]}", metric="",
                            n=int(len(q0)), max_abs=float(nb)))
    return out


def _levels_diffs(df: pd.DataFrame, pairs) -> list:
    """Per subset and label the level sums (finite values) and per pair the sums of the row-paired differences A - B
    (rows of the same batch t; a difference that is nan left out), with their row counts."""
    M = {k: v for k, v in S4.masks(df, 0.45).items() if k in SUBS}
    nan = float("nan")
    out = []
    for sub, mk in M.items():
        x = df[mk]
        for met in METR:
            v = x[met].to_numpy(float)
            fin = np.isfinite(v)
            g = pd.DataFrame({"lab": x["lab"].to_numpy(), "s": np.where(fin, v, 0.0), "c": fin.astype(int)}).groupby("lab").sum()
            out += [("level", lab, met, sub, float(r.s), int(r.c), nan) for lab, r in g.iterrows()]
    for met in METR:
        w = df.pivot_table(index="t", columns="lab", values=met, aggfunc="first")
        ok = [p for p in pairs if p[1] in w.columns and p[2] in w.columns]
        if not ok:
            continue
        D = w[[p[1] for p in ok]].to_numpy(float) - w[[p[2] for p in ok]].to_numpy(float)
        has = ~np.isnan(D)
        for sub, mk in M.items():
            on = np.isin(w.index.to_numpy(), df.t[mk].to_numpy())
            sm, cn = np.where(has[on], D[on], 0.0).sum(axis=0), has[on].sum(axis=0)
            out += [("diff", p[0], met, sub, float(sm[j]), int(cn[j]), nan) for j, p in enumerate(ok)]
    return out


def one_stream(arg):
    """Per stream of a cell: the raw coverage (a gap stops the script, or with --allow_incomplete leaves the stream out),
    levels, the within-cell paired differences, the gate checks and the stream facts."""
    f, cell, key, seed, labmap, pairs, allow, cover = arg
    prob = V41.coverage(f, *cover)
    if prob:
        msg = (f"{f}: the raw rows do not cover the heads and batches of the meta file ({len(prob)} method(s): "
               f"{'; '.join(prob[:4])}{'; ...' if len(prob) > 4 else ''}).")
        if not allow:
            raise SystemExit(msg + "  Stopped; --allow_incomplete leaves this stream out (listed under NOTES).")
        return None, None, None, [msg + "  This stream is left out of every table."]
    df = S4.stream_frame([f], labmap)
    R = pd.DataFrame(_levels_diffs(df, pairs), columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"])
    R["cell"], R["key"], R["seed"] = cell, key, seed
    C = pd.DataFrame(gate_checks(f, labmap))
    if len(C):
        C["cell"], C["key"], C["seed"] = cell, key, seed
    ps = df[df.lab == "PS"]
    segs = ps.drop_duplicates("seg") if "seg" in ps.columns else ps.iloc[:0]
    Q = SO._retr_rows(f)
    refs = sorted((l for l in labmap.values() if split(l)[0] == "ref"), key=lambda l: gate_key(split(l)[1]))
    inv = {lab: m for m, lab in labmap.items()}
    nss = int(((Q["head"] == inv[refs[0]]) & (Q.n_ent > 0)).sum()) if len(Q) and refs else 0
    facts = dict(cell=cell, key=key, seed=seed, segments=int(len(segs)), revisits=int((segs.revisit == 1).sum()) if len(segs) else 0,
                 search_steps=nss)
    return R, C, facts, []


TRUTH = ["theta_star", "n_true", "revisit", "seg"]


def method_stream(arg):
    """Per data stream of a family: the methods of its cells (head <type>@g and the local learner PS@g of the cell whose
    local gate is g), levels, the method-level differences (rows of the same batch across the cells), and the check that
    every cell has the same truth (theta*, n_true, revisit, segment) at every batch."""
    group, sid, seed, parts, pairs = arg
    frames = []
    for g, (f, lm) in sorted(parts.items(), key=lambda x: gate_key(x[0])):
        want = {m: lab for m, lab in lm.items() if split(lab)[1] == g}
        df = S4.stream_frame([f], want)
        df.loc[df.lab == "PS", "lab"] = f"PS@{g}"
        frames.append((g, df))
    out = []
    g0, d0 = frames[0]
    cols = [c for c in TRUTH if c in d0.columns]
    t0 = d0[d0.lab == f"PS@{g0}"].set_index("t")[cols]
    for g, d in frames[1:]:
        t1 = d[d.lab == f"PS@{g}"].set_index("t")[cols]
        a, b = t0.reindex(t1.index), t1
        nb = int((~((a == b) | (a.isna() & b.isna()))).any(axis=1).sum()) + abs(len(t0) - len(t1))
        out.append(dict(check="the same data stream in every cell of the family", pair=f"PS@{g} vs PS@{g0}", metric="",
                        n=int(len(t1)), max_abs=float(nb)))
    df = pd.concat([d for _, d in frames], ignore_index=True)
    R = pd.DataFrame(_levels_diffs(df, pairs), columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"])
    R["cell"], R["key"], R["seed"] = group, sid, seed
    C = pd.DataFrame(out)
    if len(C):
        C["cell"], C["key"], C["seed"] = group, sid, seed
    return R, C


def detection(meta: dict) -> dict:
    """Change-point detection of a job's local learner, as summarize_s2.run_rows (true change points before the job's last
    batch T): n_detected, det_within2 = share of the true change points detected within 2 batches after them,
    false_alarm = share of the detections more than 2 batches from every true change point (nan without detections)."""
    T = meta.get("T")
    tru = np.array([t for t in meta.get("true_taus", []) if T is None or t < T], float)
    det = np.array(meta.get("detected_taus", []), float)
    hit = np.array([np.min(det[det >= t] - t) if (det >= t).any() else np.nan for t in tru]) if det.size else np.full(len(tru), np.nan)
    near = np.array([np.min(np.abs(tru - x)) for x in det]) if det.size and tru.size else np.full(det.size, np.inf)
    return dict(n_detected=float(det.size), det_within2=float(np.mean(hit <= 2)) if len(tru) else float("nan"),
                false_alarm=float(np.mean(near > 2)) if det.size else float("nan"))


def load_cell(cell: str, d: str, allow_incomplete: bool, notes: list):
    """Job list, label maps, files, tau sources, design (partial_share), local gate, stream ids, detection and the methods
    and batch count the raw file of every job must cover; strict: every job finished (meta, raw and retr files), of
    version v4.2 full, with the same heads and the same local gate (else SystemExit unless allow_incomplete)."""
    d = Path(d)
    if not (d / "profile.json").exists():
        raise SystemExit(f"{cell} ({d}): no profile.json (not a run folder)")
    man = json.loads((d / "profile.json").read_text())
    keys = list(man["job_keys"])
    labmaps, files, taus, vers, miss, cover, pshare, gates, sids, det = {}, {}, {}, set(), [], {}, set(), set(), {}, {}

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
        if v != VERSION:
            bad(f"{cell} ({d}), job {x}: version {v!r} (a v4.2 full table needs version {VERSION!r}).")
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
        taus[x] = str(m["job"].get("tau_source"))
        pshare.add(m["job"].get("partial_share"))
        gates.add(local_gate(str(m["job"].get("local", ""))))
        sids[x] = f"s{int(m['job']['seed'])}_{m['job'].get('phase', '')}_{taus[x]}"
        det[x] = detection(m)
        cover[x] = ([str(m["job"]["local"])] if m["job"].get("local") else []) + [h["name"] for h in m["heads"]], m.get("T")
    if miss:
        bad(f"{cell} ({d}): {len(miss)} of {len(keys)} jobs not finished (meta, raw or retr file missing), e.g. {', '.join(miss[:3])}.")
    allhead = sorted(set(l for lm in labmaps.values() for l in lm.values()))
    for x, lm in labmaps.items():
        lack = [l for l in allhead if l not in lm.values()]
        if lack:
            bad(f"{cell}, job {x}: heads missing: {', '.join(lack)}.")
    if not any(split(l)[0] == "ref" for l in allhead):
        raise SystemExit(f"{cell} ({d}): no reference head (particle fused head with the response retrieval and tf_kappa)")
    bad_tau = sorted({t for t in taus.values() if t not in TAUS[1:]})
    if bad_tau:
        raise SystemExit(f"{cell} ({d}): unknown tau source(s) {bad_tau}")
    if len(pshare) > 1:
        raise SystemExit(f"{cell} ({d}): jobs with different partial_share {sorted(map(str, pshare))}")
    if len(gates) > 1:
        raise SystemExit(f"{cell} ({d}): local learners with different gates {sorted(gates)}")
    if len(set(sids.values())) != len(sids):
        raise SystemExit(f"{cell} ({d}): two jobs of the same stream (seed, phase, tau source)")
    ps = next(iter(pshare)) if pshare else None
    info = dict(cell=cell, dir=str(d), profile=man.get("profile"), code=code_version(str(d)), version=", ".join(sorted(vers)) or "unknown",
                jobs=len(keys), missing=len(miss), partial_share=ps, family=family_of(ps),
                gate=next(iter(gates)) if gates else None)
    return keys, labmaps, files, taus, info, allhead, cover, sids, det


def sort_labels(labs) -> list:
    """PS first, then by type (TYPES order) and gate (kappa)."""
    def k(l):
        t, g = split(l)
        t = "PS" if t == "PS" else t
        return (t != "PS", TYPES.index(t) if t in TYPES else len(TYPES), gate_key(g) if g else -1.0)
    return sorted(labs, key=k)


def fuser_kappa(key: str):
    """The kappa of a particle fuser from its key in the meta file's timing_tf (str of (q, h, M, pseed[, kappa])); None
    without one."""
    parts = [p.strip() for p in key.strip("()").split(",")]
    return float(parts[4]) if len(parts) > 4 else None


def _aggregate(R: pd.DataFrame, groups: list) -> pd.DataFrame:
    """Per group (a cell, or the method level of a family; no line pools two groups) and tau source (all: every stream
    of the group), as summarize_v4.aggregate: per stream the mean (sum / n, streams with n > 0), per seed the mean over
    its streams, then over the seeds with a finite mean the mean and a 95% t interval (>= 2 seeds)."""
    X = R[R.kind.isin(["level", "diff"]) & R.metric.isin(METR + DET) & R.subset.isin(SUBS) & R.cell.isin(groups) & (R.n > 0)]
    X = X.assign(m=X["sum"] / X["n"])
    keys = ["kind", "name", "metric", "subset", "cell"]
    A = []
    for tau in TAUS:
        Y = X if tau == "all" else X[X.tau == tau]
        if not len(Y):
            continue
        S = Y.groupby(keys + ["seed"], sort=False).agg(m=("m", "mean"), n=("n", "sum"), streams=("key", "nunique")).reset_index()
        S["m"] = S.m.where(np.isfinite(S.m))
        Z = S.groupby(keys, sort=False).agg(mean=("m", "mean"), sd=("m", "std"), n_seeds=("m", "count"), n_rows=("n", "sum"),
                                            n_streams=("streams", "sum")).reset_index()
        n = Z.n_seeds.to_numpy()
        h = np.full(len(Z), np.nan)
        ok = n >= 2
        h[ok] = stats.t.ppf(0.975, n[ok] - 1) * Z.sd.to_numpy()[ok] / np.sqrt(n[ok])
        Z["lo"], Z["hi"] = Z["mean"] - h, Z["mean"] + h
        A.append(Z.drop(columns="sd").assign(dropped="", tau=tau))
    return pd.concat(A, ignore_index=True) if A else pd.DataFrame()


def _gl(g: str, floor: bool) -> str:
    return f"{g} ({FLOOR})" if floor else g


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="+", required=True, help="name=folder")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--allow_incomplete", action="store_true")
    a = ap.parse_args(argv)
    cells = {}
    for c in a.cells:
        name, d = c.split("=", 1)
        if "," in d:
            raise SystemExit(f"--cells {c}: one folder per cell")
        if name in cells:
            raise SystemExit(f"--cells: cell {name!r} twice")
        cells[name] = d
    od = Path(a.out)
    od.mkdir(parents=True, exist_ok=True)
    notes, infos, tasks, expected, used, tau_of, sid_of, det_of = [], {}, [], {}, {}, {}, {}, {}
    for cell, d in cells.items():
        keys, labmaps, files, taus, info, allhead, cover, sids, det = load_cell(cell, d, a.allow_incomplete, notes)
        infos[cell] = dict(info, labmaps=labmaps, files=files)
        expected[cell] = allhead
        used[cell] = [k for k in keys if k in labmaps]
        for k in used[cell]:
            seed = int(k.split("_", 1)[0][1:])
            labs = ["PS"] + sorted(set(labmaps[k].values()))
            tau_of[(cell, k)] = taus[k]
            sid_of[(cell, k)] = sids[k]
            det_of[(cell, k)] = det[k]
            tasks.append((files[k], cell, k, seed, labmaps[k], pairs_for(labs), a.allow_incomplete, cover[k]))
    if not tasks:
        raise SystemExit("no finished job")
    # families: the cells of one design, one per local gate
    fams = {}
    for cell, i in infos.items():
        fams.setdefault(i["family"], {})
        if i["gate"] in fams[i["family"]]:
            raise SystemExit(f"family {i['family']}: the cells {fams[i['family']][i['gate']]} and {cell} have the same local "
                             f"gate {i['gate']}")
        fams[i["family"]][i["gate"]] = cell
    if a.workers > 1:
        with ProcessPoolExecutor(a.workers) as ex:
            parts = list(ex.map(one_stream, tasks))
    else:
        parts = [one_stream(t) for t in tasks]
    for p in parts:
        notes += p[3]
    out_ = {(t[1], t[2]) for t, p in zip(tasks, parts) if p[0] is None}     # streams left out (incomplete raw rows)
    for cell in used:
        used[cell] = [k for k in used[cell] if (cell, k) not in out_]
    parts = [p for p in parts if p[0] is not None]
    if not parts:
        raise SystemExit("no stream with complete raw rows")
    R = [p[0] for p in parts]
    C = [p[1] for p in parts if len(p[1])]
    facts = pd.DataFrame([p[2] for p in parts])
    # within-cell detection rows (the cell's local learner)
    nan = float("nan")
    for cell in used:
        for k in used[cell]:
            dt = det_of[(cell, k)]
            R.append(pd.DataFrame([("level", "PS", m, "all", dt[m], 1, nan) for m in DET if np.isfinite(dt[m])],
                                  columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"]).assign(
                cell=cell, key=k, seed=int(k.split("_", 1)[0][1:])))
    # method level, per family with at least two local gates
    mgroups, mtasks, mtau = {}, [], {}
    for fam, gm in fams.items():
        if len(gm) < 2:
            continue
        grp = f"{fam}: method level"
        mgroups[fam] = grp
        streams = {}
        for g, cell in gm.items():
            for k in used[cell]:
                streams.setdefault(sid_of[(cell, k)], {})[g] = (cell, k)
        incomplete = sorted(s for s, x in streams.items() if len(x) < len(gm))
        if incomplete:
            msg = (f"family {fam}: {len(incomplete)} stream(s) not in every cell of the family ({', '.join(sorted(gm))}), "
                   f"e.g. {', '.join(incomplete[:3])}.")
            if not a.allow_incomplete:
                raise SystemExit(msg + "  Stopped; --allow_incomplete leaves them out of the method-level lines that need "
                                       "the missing cells.")
            notes.append(msg + "  Left out of the method-level lines that need the missing cells.")
        for s, x in sorted(streams.items()):
            if len(x) < 2:
                continue
            seed = int(s.split("_", 1)[0][1:])
            prt = {g: (infos[c]["files"][k], infos[c]["labmaps"][k]) for g, (c, k) in x.items()}
            labs = [f"PS@{g}" for g in x] + [l for g, (c, k) in x.items() for l in infos[c]["labmaps"][k].values()
                                             if split(l)[1] == g]
            mtasks.append((grp, s, seed, prt, method_pairs(labs)))
            mtau[(grp, s)] = tau_of[next(iter(x.values()))]
            rows = []
            for g, (c, k) in x.items():
                dt = det_of[(c, k)]
                rows += [("level", f"PS@{g}", m, "all", dt[m], 1, nan) for m in DET if np.isfinite(dt[m])]
            for ga, gb in GATE_PAIRS[:3]:
                if ga in x and gb in x:
                    da, db = det_of[x[ga]], det_of[x[gb]]
                    rows += [("diff", f"PS@{ga} - PS@{gb}", m, "all", da[m] - db[m], 1, nan) for m in DET
                             if np.isfinite(da[m]) and np.isfinite(db[m])]
            R.append(pd.DataFrame(rows, columns=["kind", "name", "metric", "subset", "sum", "n", "n_ref"]).assign(
                cell=grp, key=s, seed=seed))
    if mtasks:
        if a.workers > 1:
            with ProcessPoolExecutor(a.workers) as ex:
                mparts = list(ex.map(method_stream, mtasks))
        else:
            mparts = [method_stream(t) for t in mtasks]
        R += [p[0] for p in mparts]
        C += [p[1] for p in mparts if len(p[1])]
    R = pd.concat([r for r in R if len(r)], ignore_index=True)
    R["tau"] = [tau_of.get((c, k)) or mtau.get((c, k)) for c, k in zip(R.cell, R.key)]
    C = pd.concat(C, ignore_index=True) if C else pd.DataFrame()
    cl = list(cells)
    groups = cl + [mgroups[f] for f in fams if f in mgroups]
    A = _aggregate(R, groups)
    fam_of = {c: infos[c]["family"] for c in cl}
    fam_of.update({g: f for f, g in mgroups.items()})
    ps_of = {c: infos[c]["partial_share"] for c in cl}
    ps_of.update({g: next(infos[c]["partial_share"] for c in fams[f].values()) for f, g in mgroups.items()})
    A["family"] = [fam_of[c] for c in A.cell]
    A["level"] = ["method" if c in mgroups.values() else "cell" for c in A.cell]
    A.to_csv(od / "v42_tables.csv", index=False)
    R.to_csv(od / "v42_streams.csv.gz", index=False)
    seeds = sorted(R.seed.unique())
    one = len(seeds) == 1
    head = ["# Version v4.2 full (the coverage gate set per head and in the local learner: no gate k0, tempered k4, binary "
            "gate kinf)", "",
            "Runs: " + "; ".join(f"{i['cell']}: {i['dir']} (profile {i['profile']}, family {i['family']}, local gate "
                                 f"{i['gate']}, version {i['version']}, code {i['code']}, {i['jobs'] - i['missing']} of "
                                 f"{i['jobs']} jobs, partial_share "
                                 f"{'design H' if i['partial_share'] is None else i['partial_share']})" for i in infos.values()) + ".",
            f"Seeds: {', '.join(map(str, seeds))}" + ("  (1 seed: means only, no interval)." if one else
                                                      " (mean [95% t interval over the seeds])."),
            "Families (never pooled with each other): " + "; ".join(
                f"{f}: " + ", ".join(f"{gm[g]} (local {g})" for g in sorted(gm, key=gate_key)) +
                ("" if f in mgroups else " (one local gate: no method-level lines)") for f, gm in fams.items()) + ".", ""]
    if any(is_floor(ps_of[c], "kinf") for c in groups):
        head += [f"kinf in family P (every batch partial) is a {FLOOR}: the binary gate never updates theta there (heads "
                 f"kinf; the local learner with -Gate).", ""]
    if notes:
        head += ["NOTES (what --allow_incomplete let through: missing jobs, heads or streams, listed explicitly):", ""] + \
                [f"- {n}" for n in notes] + [""]
    else:
        head += ["Every job of every folder is finished, of version v4.2 full, every job of a cell has the same heads and the "
                 "same local gate, its raw rows cover every head and the local learner at every batch, and every cell of a "
                 "family has the same streams.", ""]
    head += ["Heads in each cell: " + "; ".join(f"{c}: {', '.join(sort_labels(['PS'] + v))}" for c, v in expected.items()) + ".", ""]
    head += ["Heads are named " + " ".join(__doc__.split("Heads are named", 1)[1].split("Two comparisons.", 1)[0].split()), ""]
    head += ["Two comparisons: " + " ".join(__doc__.split("Two comparisons.", 1)[1].split("Metrics (row", 1)[0].split()), ""]
    head += ["Metrics (row " + " ".join(__doc__.split("Metrics (row", 1)[1].split()), ""]

    KEY = ["kind", "name", "metric", "subset", "tau", "cell"]
    REC = {tuple(r[k] for k in KEY): r for r in A.to_dict("records")}       # one line per key (lookups below)
    NAMES = {g: set(x.name) for g, x in A.groupby("cell")}

    def pick(kind, name, met, sub, tau, grp):
        r = REC.get((kind, name, met, sub, tau, grp))
        return None if r is None else pd.Series(r)

    def by_gate_table(grp, met, sub, tau, types, floor_ps, own=None, mark=False):
        """Rows = types (PS first), columns = gates (levels).  own: the gate of the cell's local learner (a cell's table:
        its PS under that column only); mark: the M1 row marked not method-level."""
        labs = NAMES.get(grp, set())
        gates = sorted({split(l)[1] for l in labs if split(l)[1]} | ({own} if own else set()), key=gate_key)
        if not gates:
            return []
        lines = S4.md_head(["head"] + [_gl(g, is_floor(floor_ps, g)) for g in gates])
        for t in types:
            vals = []
            for g in gates:
                nm = f"{t}@{g}" if t != "PS" or own is None else ("PS" if g == own else None)
                r = pick("level", nm, met, sub, tau, grp) if nm else None
                vals.append(esc(V41.val(r)) if r is not None else "")
            if any(vals):
                lab = f"PS (local learner {own})" if t == "PS" and own else (t + (" (not method-level)" if mark and t == "ref:M1" else ""))
                lines.append(f"| {esc(lab)} | " + " | ".join(vals) + " |")
        return lines + [""]
    # ---- method level (per family)
    out = list(head) + ["## Method level: no gate, tempered (kappa 4) and binary gate everywhere (each family on its own; "
                        "differences across cells paired by stream and batch, no common random numbers)", ""]
    if not mgroups:
        out += ["No family with two local gates: no method-level lines.", ""]
    for fam, grp in mgroups.items():
        gm = fams[fam]
        fps = ps_of[grp]
        out += [f"### Family {fam}: " + ", ".join(f"{g} = cell {gm[g]}" for g in sorted(gm, key=gate_key)), ""]
        for met, sub in GATE_TABLE:
            out += [f"#### Levels: {met}, subset {sub}, tau sources pooled", ""]
            out += by_gate_table(grp, met, sub, "all", ["PS"] + TYPES, fps)
        names = [p[0] for p in method_pairs(NAMES.get(grp, set()))]
        for met, sub in ANSWER_CELLS:
            rs = {nm: {tau: pick("diff", nm, met, sub, tau, grp) for tau in TAUS} for nm in names}
            rs = {nm: v for nm, v in rs.items() if any(r is not None for r in v.values())}
            if not rs:
                continue
            out += [f"#### Differences A - B: {met}, subset {sub}, per tau source", ""] + S4.md_head(["A - B"] + TAUS + ["n seeds"])
            for nm, v in rs.items():
                vals = ["" if r is None else V41.val(r) + f" {V41.sym(r)}" for r in v.values()]
                fl = any(is_floor(fps, split(x)[1]) for x in nm.split(" - "))
                out.append(f"| {esc(nm + (' [kinf: ' + FLOOR + ']' if fl else ''))} | " + " | ".join(esc(x) for x in vals) +
                           f" | {max(int(r.n_seeds) for r in v.values() if r is not None)} |")
            out.append("")
        D = A[(A.cell == grp) & A.metric.isin(DET) & A.tau.isin(["wcusum", "bocpd"])]
        if len(D):
            out += ["#### Change-point detection of the local learners (wcusum, bocpd; oracle: the true change points)", ""]
            out += S4.md_head(["line", "metric"] + ["wcusum", "bocpd"])
            for nm in sorted(set(D.name), key=lambda n: (" - " in n, n)):
                for m in DET:
                    vals = []
                    for tau in ("wcusum", "bocpd"):
                        r = D[(D.name == nm) & (D.metric == m) & (D.tau == tau)]
                        vals.append("" if not len(r) else V41.val(r.iloc[0]) + (f" {V41.sym(r.iloc[0])}" if " - " in nm else ""))
                    if any(vals):
                        out.append(f"| {esc(nm)} | {m} | " + " | ".join(esc(v) for v in vals) + " |")
            out.append("")
    (od / "method.md").write_text("\n".join(out), encoding="utf-8")
    # ---- fuser gate only (within each cell)
    out = list(head) + ["## Fuser gate only: the gate settings of the heads within one cell (levels; tau sources pooled; " +
                        ("mean, 1 seed, no interval" if one else "mean [95% t interval over the seeds]") + ")", ""]
    for cell in cl:
        g0, fps = infos[cell]["gate"], ps_of[cell]
        for met, sub in GATE_TABLE:
            out += [f"### {cell} (fuser gate only, local learner: {g0}): {met}, subset {sub}" +
                    (" (not method-level)" if met in NOT_METHOD else ""), ""]
            out += by_gate_table(cell, met, sub, "all", ["PS"] + TYPES, fps, own=g0, mark=True)
    (od / "gate.md").write_text("\n".join(out), encoding="utf-8")
    cols = cl

    def lab_floor(c, lab):
        t, g = split(lab)
        return is_floor(ps_of[c], infos[c]["gate"] if t == "PS" else g)

    def table(kind, met, sub, tau, names):
        nm_ = kind == "diff" and met in NOT_METHOD
        lines = []
        for nm in names:
            rs = [pick(kind, nm, met, sub, tau, c) for c in cols]
            if all(r is None for r in rs):
                continue
            vals = []
            for c, r in zip(cols, rs):
                fl = any(lab_floor(c, x) for x in nm.split(" - "))
                vals.append("" if r is None else (V41.val(r) + (f" {V41.sym(r)}" if kind == "diff" else "") + (f" [{FLOOR}]" if fl else "")))
            m1 = kind == "diff" and ":M1@" in nm
            lines.append(f"| {esc(nm + (' (not method-level)' if m1 else ''))} | " + " | ".join(esc(v) for v in vals) +
                         f" | {max(int(r.n_seeds) for r in rs if r is not None)} |")
        if not lines:
            return []
        return [f"### {met}, subset {sub}, tau source {tau}" + (" (not method-level)" if nm_ else ""), ""] + \
            S4.md_head(["A - B" if kind == "diff" else "head"] + cols + ["n seeds"]) + lines + [""]
    levels = sort_labels(A[(A.kind == "level") & A.cell.isin(cl) & A.metric.isin(METR)].name.unique())
    out = list(head) + ["## Streams (search steps: those of the reference at its first gate setting, with candidates)", "",
                        *S4.md_head(["cell", "streams", "segments (mean)", "revisits (mean)", "search steps (mean)"])]
    for cell, g in facts.groupby("cell", sort=False):
        out.append(f"| {esc(cell)} | {len(g)} | {g.segments.mean():.1f} | {g.revisits.mean():.1f} | {g.search_steps.mean():.1f} |")
    out += ["", "## Levels per cell: " + ("mean (1 seed, no interval)" if one else "mean [95% t interval over the seeds]") +
            "; columns = cells (each on its own)", ""]
    for tau in TAUS:
        for met in METR:
            for sub in SUBS:
                out += table("level", met, sub, tau, levels)
        out += table("level", "n_detected", "all", tau, ["PS"]) + table("level", "det_within2", "all", tau, ["PS"]) + \
            table("level", "false_alarm", "all", tau, ["PS"])
    (od / "levels.md").write_text("\n".join(out), encoding="utf-8")
    names = [p[0] for p in pairs_for(set(A[A.cell.isin(cl)].name) | {"PS"})]
    out = list(head) + ["## Fuser gate only: paired differences A - B within each cell (local learner of the cell): " +
                        ("mean (1 seed, no interval)" if one else "mean [95% t interval over the seeds]") + "; = identical "
                        "(0 in every seed), < / > the interval excludes 0 (A lower / higher), ~ the interval contains 0, "
                        "\"1 seed\" no interval.  Lower is better for theta_err, th_w90 and rmse_f, higher for ls_joint; "
                        "th_cov90 and cov90 against their nominal 0.9.  rmse_f, ls_joint, cov90 and the M1 lines read the "
                        "cell's local learner, archive and discrepancy: not method-level.", ""]
    for tau in TAUS:
        for met in METR:
            for sub in SUBS:
                out += table("diff", met, sub, tau, names)
    (od / "differences.md").write_text("\n".join(out), encoding="utf-8")
    # ---- answers: method level per family, then fuser gate only per cell (tau sources pooled)
    arows = []

    def answer(section, grp, where, q, name, met, sub, note=""):
        r = pick("diff", name, met, sub, "all", grp)
        if r is None:
            return
        a_, b_ = name.split(" - ")
        if met in COVER:
            la, lb = pick("level", a_, met, sub, "all", grp), pick("level", b_, met, sub, "all", grp)
            call = (f"nominal 0.9: {a_} {S4.fmt(la['mean']) if la is not None else 'n/a'}, "
                    f"{b_} {S4.fmt(lb['mean']) if lb is not None else 'n/a'}")
        else:
            call = V41.call(r)
        fl = [x for x in (a_, b_) if is_floor(ps_of[grp], split(x)[1])]
        notes_ = [n for n in (note, f"kinf: {FLOOR}" if fl else "") if n]
        arows.append(dict(section=section, family=fam_of[grp], cells=where, question=q, pair=name, metric=met, subset=sub,
                          mean=r["mean"], lo=r.lo, hi=r.hi, n_seeds=int(r.n_seeds), value=V41.val(r), call=call,
                          note="; ".join(notes_)))
    for fam, grp in mgroups.items():
        gm = fams[fam]
        for t in ["ref", "ref:M1", "PS", "flat", "hall", "loc"]:
            for ga, gb in GATE_PAIRS[:3]:
                if ga in gm and gb in gm:
                    for met, sub in ANSWER_CELLS:
                        answer("method level", grp, f"{gm[ga]} vs {gm[gb]}", QUEST[(ga, gb)] + ("" if t == "ref" else f" ({t})"),
                               f"{t}@{ga} - {t}@{gb}", met, sub)
        for g in GATES:
            if g in gm:
                for x, w in CONTROLS:
                    for met, sub in ANSWER_CELLS[:3]:
                        answer("method level", grp, gm[g], f"the method vs {w}, {g}", f"ref@{g} - {x}@{g}", met, sub)
    for cell in cl:
        g0 = infos[cell]["gate"]
        for t in ("ref", "ref:M1"):
            for ga, gb in GATE_PAIRS:
                for met, sub in ANSWER_CELLS:
                    nm_ = [n for n in (("not method-level" if met in NOT_METHOD or t == "ref:M1" else ""),) if n]
                    answer(f"fuser gate only (local learner: {g0})", cell, cell, QUEST[(ga, gb)] + ("" if t == "ref" else " (M1 twins)"),
                           f"{t}@{ga} - {t}@{gb}", met, sub, note="; ".join(nm_))
    Ans = pd.DataFrame(arows)
    Ans.to_csv(od / "answers.csv", index=False)
    out = list(head) + ["## Answers (tau sources pooled; theta_err and rmse_f: lower is better, call by the interval; "
                        "coverage: against the nominal 0.9).  Method level first (each family on its own), then fuser gate "
                        "only (each cell on its own).", ""] + \
        S4.md_head(["section", "family", "cells", "question", "A - B", "metric", "subset", "value", "call", "note"])
    for _, r in Ans.iterrows():
        out.append(f"| {esc(r.section)} | {esc(r.family)} | {esc(r['cells'])} | {esc(r.question)} | {esc(r.pair)} | {r.metric} | "
                   f"{r.subset} | {esc(r.value)} | {esc(r.call)} | {esc(r.note if isinstance(r.note, str) else '')} |")
    out.append("")
    D = A[(A.level == "method") & A.metric.isin(DET) & (A.kind == "diff")]
    if len(D):
        out += ["## Change-point detection, method level (local learners; wcusum and bocpd)", ""] + \
            S4.md_head(["family", "A - B", "metric", "tau source", "value"])
        for _, r in D[D.tau.isin(["wcusum", "bocpd"])].iterrows():
            out.append(f"| {esc(r.family)} | {esc(r['name'])} | {r.metric} | {r.tau} | {esc(V41.val(r))} {esc(V41.sym(r))} |")
        out.append("")
    (od / "answers.md").write_text("\n".join(out), encoding="utf-8")
    # ---- checks
    out = list(head) + ["## Checks (every stream; count of rows or search steps that differ; 0 expected)", ""]
    if len(C):
        C.to_csv(od / "checks.csv", index=False)
        G = C.groupby(["check", "pair", "cell"], sort=False).agg(n=("n", "sum"), max_abs=("max_abs", "max"),
                                                                 streams=("key", "nunique")).reset_index()
        out += S4.md_head(["check", "pair", "cell or family", "rows or steps", "streams", "max"])
        for _, r in G.iterrows():
            out.append(f"| {esc(r.check)} | {esc(r.pair)} | {esc(r.cell)} | {r.n} | {r.streams} | {r.max_abs:.3g} |")
        bad = G[G.max_abs > 0]
        out += ["", "All checks: " + ("0." if not len(bad) else f"{len(bad)} line(s) not 0 (see above)."), ""]
    (od / "checks.md").write_text("\n".join(out), encoding="utf-8")
    # ---- runtime (the jobs the tables use)
    out = list(head) + ["## Runtime per stream (seconds, mean over the streams of the cell that the tables use): wall, local "
                        "learner, the particle fusers per kappa (add_batch + close_segment), and per head head_step + "
                        "head_forecast", ""]
    T = []
    for cell, d in cells.items():
        for k in used[cell]:
            m = json.loads((Path(d) / "meta" / f"{k}.json").read_text())
            lm = {h["name"]: head_label(h) for h in m["heads"]}
            r = dict(cell=cell, wall=m["wall"], local=m["timing"]["local"], T=m.get("T"))
            for fk, sec in ((m.get("timing_tf") or {}).get("particle_fuser") or {}).items():
                kap = fuser_kappa(fk)
                r[f"fuser {kappa_tag(kap) if kap is not None else 'pass gate'}"] = sec
            for n, v in (m.get("timing_heads") or {}).items():
                r[lm.get(n) or n] = v[0] + v[1]
            T.append(r)
    if T:
        T = pd.DataFrame(T)
        fc = sorted([c for c in T.columns if c.startswith("fuser ")], key=lambda c: gate_key(c.split()[-1]) if c.split()[-1] != "gate" else -1)
        hc = sort_labels([c for c in T.columns if c not in ("cell", "wall", "local", "T") and c not in fc])
        out += S4.md_head(["cell", "streams", "batches", "wall", "local"] + fc + hc)
        for cell, g in T.groupby("cell", sort=False):
            out.append(f"| {esc(cell)} | {len(g)} | {g['T'].mean():.0f} | {g.wall.mean():.0f} | {g.local.mean():.0f} | " +
                       " | ".join(f"{g[c].mean():.1f}" if g[c].notna().any() else "" for c in fc + hc) + " |")
    (od / "runtime.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od)


if __name__ == "__main__":
    main()
