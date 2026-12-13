"""Tables of version v4.2 full (the coverage gate set per head, HeadSpec.tf_kappa, and in the local learner; runner
profiles p42H, p42Hg, p42Hk, p42P, p42Pg, p42Pk; docs/notes/recall_versions.md, workdoc section "v4.2 full").

    conda run -n BRPC python -m calib.recall.summarize_v42 --cells H=figs/recall/s02/v4.2/full/H \\
        Hg=figs/recall/s02/v4.2/full/Hg Hk=figs/recall/s02/v4.2/full/Hk P=figs/recall/s02/v4.2/full/P \\
        Pg=figs/recall/s02/v4.2/full/Pg Pk=figs/recall/s02/v4.2/full/Pk --out figs/recall/s02/v4.2/full/summary \\
        [--workers 4] [--allow_incomplete]

Cells and families.  One folder per cell (one profile); every job of its job list (profile.json) finished (meta, raw and
retr files), of version "v4.2 full", with the same heads; the raw rows of every job cover every head of its meta file and
the local learner at every batch t = 1..T-1, once.  The jobs of a cell give its design (partial_share: none = design H,
1 = every batch partial) and the gate of its local learner (method suffix: none = k0, -Gate = kinf, -Gk<K> = k<K>; the
same in every job of the cell), and have the same stream settings but for seed, phase and tau source.  The cells of one
design form a family (H: p42H, p42Hg, p42Hk; P: p42P, p42Pg, p42Pk) with one cell per local gate and the same streams
(seed, phase, tau source) in every cell.  Families are never pooled with each other.  Anything else stops the script
unless --allow_incomplete (then listed under NOTES: a stream with incomplete raw rows is left out of every table; a
stream missing in a cell of its family is left out of every method-level line of the family).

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
   family P: k0 p42P, k4 p42Pk, kinf p42Pg); PS@K = that cell's local learner.  A difference A - B of methods from two
   cells pairs the rows of the same data stream (seed, phase, tau source; checked before the tables: the same stream
   settings and truth in every cell) and batch: the learners of the two cells draw different random numbers (no common
   random numbers) and, under wcusum and bocpd, the local learners detect different change points; the difference is
   that of the whole method.  ref - loc / flat / hall at one gate K: both heads of the cell with the local gate K.
   Change-point detection of the local learners (as summarize_s2.run_rows): detected change points per stream
   (n_detected), share of the true change points before the last batch detected within 2 batches (det_within2), share of
   the detections more than 2 batches from every true change point (false_alarm); tau sources wcusum and bocpd (oracle:
   the true change points).
2. Fuser gate only (one cell, local learner <g>): head <type>@K - <type>@K' of the same pass: the same stream, local
   learner, change points, archive and random numbers; only the head's theta likelihood differs (checked per stream:
   the same search steps and recall rows at every K).  Rows without recall and the M1 mixtures carry the cell's local
   learner and the borrowed discrepancy its archive, so such a line says what the fuser's gate does with all else fixed,
   not what the method does under that gate: its rmse_f, ls_joint, cov90 and M1 lines are marked "not method-level".
Prior-only lines (every batch partial, family P; tagged in every table and answer, column note of the CSV files):
"prior-only floor": the binary gate in the head's fuser and in the local learner (the kinf heads of cell Pg, hence
method kinf of family P): theta never updates, the line is the prior, not a method; "fuser prior-only": the binary gate
in the head's fuser only (the kinf heads of cells P and Pk): the fuser never updates theta (recall rows: the history
prior), but the local learner updates theta on the rows without recall and the M1 twin mixes it; "local learner
prior-only": the binary gate in the local learner only (cell Pg: PS and its change detection, and every head's rows
without recall, M1 mixture and archive; the heads' fusers with k0 to k8 update theta).

Checks before any table.  A failure stops the script, with or without --allow_incomplete, before any file is written.
(a) Stream settings: for every data stream (seed, phase, tau source) the jobs of the cells of a family have the same
stream configuration (stream_config: the seed and every MRConfig field as the runner builds them from the job: design,
phase, K, rho_s, n_segments, drift, batch size, recur, partial_share, lam and the defaults), the same other job fields
but the profile and the local learner's gate suffix (the same controller), the same batch count T, true change points
and stream summary (meta "stream": visits, transitions, regime distances); within a cell every job has the same
settings but seed, phase and tau source.  (b) Truth: within a job every method has the truth of the local learner
(theta*, n_true, revisit, seg) at every batch, and every cell of a family has the same truth at every batch of a stream.
The raw rows store no y or x: the truth columns and the stream summary stand for them.  The subsets are defined from the
truth only, so they are the same batches in every cell and for every head.

Metrics (row of batch t = the state after batch t - 1; summarize_v4): theta_err = |E[theta | batches up to t - 1] -
theta*_{t-1}| (the theta MAE), th_cov90 and th_w90 (coverage and width of the central 90% theta interval), rmse_f
(forecast), ls_joint (joint log score), cov90 (coverage of the 90% predictive interval).  No discrepancy error: neither
the raw rows nor any earlier summary has one.  Subsets all | rev | rev3 (revisits, n_true 2-4) | first
(summarize_v4.masks of the truth).  Every table per tau source (oracle, wcusum, bocpd: the streams of that source) and
pooled over the tau sources (tau "all": per seed the mean over all its streams); each cell and each family on its own.

Rows, streams and seeds.  A level of label L uses the rows of the subset where L has a finite value, a difference A - B
the rows where A and B both have a finite value (a row with a value of one of the two only is "unmatched"); per stream
the mean over those rows (a stream without such a row is dropped from the line), per seed the mean over its streams (a
seed without such a stream is dropped), then the mean and a 95% t interval over the seeds (>= 2 seeds; one seed: the
mean alone, marked "1 seed, no interval").  Detection: one value per stream (undefined: false_alarm without detections,
det_within2 without true change points before T); a difference needs both values.  Every line reports its rows (used;
dropped = rows of the subset not used, of which unmatched), streams (used, dropped) and seeds (used, missing = seeds of
its group without a value); a line with a value but without every seed of its group is flagged ("!seeds" in the tables,
"SEEDS DIFFER" in the answers, listed in checks.md); a line without any value reads "no defined value" (n seeds 0;
counted in checks.md).
"""
from __future__ import annotations

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from calib.recall import summarize_v4 as S4
from calib.recall import summarize_v41a as V41
from calib.recall import summarize_v4o as SO
from calib.recall.local import GATE, split_gate, split_tgate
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
NOTE_FLOOR = "prior-only floor"                  # family P: the binary gate in the head's fuser and the local learner
NOTE_FUSER = "fuser prior-only"                  # family P: the binary gate in the head's fuser only
NOTE_LOCAL = "local learner prior-only"          # family P: the binary gate in the local learner only
TAGS = {NOTE_FLOOR: "[prior-only floor]", NOTE_FUSER: "[fuser prior-only]", NOTE_LOCAL: "[local learner prior-only]"}
TRUTH = ["theta_star", "n_true", "revisit", "seg"]
JOB_FREE = ("profile", "local")                  # job fields that differ between the cells of a family (local: its gate)
ENV_KEYS = ("bs", "L", "mag", "total_T", "drift", "jump", "cycles", "sid")    # settings of an environment stream
REC = ["kind", "name", "metric", "subset", "sum", "n", "n_drop", "n_unm"]
CNT_HEAD = ["n seeds", "rows dropped (unmatched)", "streams dropped"]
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


def split(lab: str):
    """(type, gate) of a label; (lab, None) for PS."""
    return tuple(lab.rsplit("@", 1)) if "@" in lab else (lab, None)


def gate_key(g: str) -> float:
    """Order of the gate tags: by kappa (kinf last)."""
    return float("inf") if g == "kinf" else float(g[1:])


def note_of(ps, local_g, lab: str) -> str:
    """The prior-only note of a label (module text): ps the partial share of its design, local_g the gate of the local
    learner behind it (in a cell: the cell's; method level: the label's own gate)."""
    if ps is None or float(ps) < 1.0:
        return ""
    t, g = split(lab)
    loc = local_g == "kinf"
    if t == "PS":
        return NOTE_LOCAL if loc else ""
    fus = g == "kinf"
    return NOTE_FLOOR if (loc and fus) else NOTE_LOCAL if loc else NOTE_FUSER if fus else ""


def line_note(ps, local_of, name: str) -> str:
    """The prior-only note of a line: of the label, or of each side of A - B that has one (named)."""
    sides = name.split(" - ")
    out = []
    for x in sides:
        n = note_of(ps, local_of(x), x)
        if n:
            out.append(n if len(sides) == 1 else f"{x}: {n}")
    return "; ".join(out)


def tags(note) -> str:
    """The table tags of a note."""
    note = note if isinstance(note, str) else ""
    return " ".join(t for n, t in TAGS.items() if n in note)


def pairs_for(labs) -> list:
    """The within-cell paired differences, for the labels given: (name, A, B)."""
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
    """The method-level paired differences, for the labels given: every type (and PS) across the gates, and the method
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


# ------------------------------------------------------------------------------------- stream settings and truth
def stream_config(job: dict) -> dict:
    """The data stream of a job: its seed and the settings the runner builds from the job (run_recall_multiregime.run_job):
    every MRConfig field, or the settings of an environment stream (calib/recall/yx_streams)."""
    if job.get("env"):
        return dict(seed=int(job["seed"]), env=job["env"], **{k: job[k] for k in ENV_KEYS if k in job})
    from calib.recall.multiregime import MRConfig
    try:
        cfg = MRConfig(K=job["K"], rho_s=job["rho_s"], phase_mode=job["phase"], design=job["design"],
                       n_segments=job["n_segments"], drift=float(job.get("drift", 0.0)),
                       **({"batch_size": int(job["sbs"])} if job.get("sbs") else {}),
                       **({"recur": float(job["recur"])} if job.get("recur") is not None else {}),
                       **({"partial_share": float(job["partial_share"])} if job.get("partial_share") is not None else {}),
                       lam=float(job["lam"]) if job.get("lam") is not None else 1.0)
    except KeyError as e:
        raise SystemExit(f"job {job.get('seed')}/{job.get('phase')}/{job.get('tau_source')}: no stream setting {e}")
    return dict(seed=int(job["seed"]), **json.loads(json.dumps(asdict(cfg), default=str)))


def stream_facts(m: dict) -> dict:
    """What must be the same for a data stream in every cell of a family (checks before any table, (a)): stream_config,
    the other job fields but the profile and the local learner (whose name must agree without its gate suffix), the
    batch count T, the true change points and the stream summary of the meta file."""
    job = m["job"]
    return dict(stream=stream_config(job), job={k: v for k, v in job.items() if k not in JOB_FREE},
                local=split_gate(split_tgate(str(job.get("local", "")))[0])[0], T=m.get("T"),
                true_taus=m.get("true_taus"), summary=m.get("stream"))


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, default=str)


def _short(x) -> str:
    s = _canon(x)
    return s if len(s) <= 60 else s[:57] + "..."


def facts_diff(a: dict, b: dict) -> list:
    """The fields (part.key) in which two stream descriptions differ, with both values."""
    out = []
    for part in sorted(set(a) | set(b)):
        x, y = a.get(part), b.get(part)
        if isinstance(x, dict) and isinstance(y, dict):
            for k in sorted(set(x) | set(y)):
                u, v = x.get(k, "<absent>"), y.get(k, "<absent>")
                if _canon(u) != _canon(v):
                    out.append(f"{part}.{k} ({_short(u)} against {_short(v)})")
        elif _canon(x) != _canon(y):
            out.append(f"{part} ({_short(x)} against {_short(y)})")
    return out


def truth_of(df: pd.DataFrame, what: str) -> pd.DataFrame:
    """The truth of a stream at every batch (index t, columns TRUTH) from the rows of the local learner; every other
    method's rows must have the same truth at their batches (else SystemExit)."""
    miss = [c for c in TRUTH if c not in df.columns]
    if miss:
        raise SystemExit(f"{what}: raw rows without the truth column(s) {miss}")
    ps = df[df.lab.astype(str).str.startswith("PS")]
    if ps.empty:
        raise SystemExit(f"{what}: no rows of the local learner")
    T0 = ps.drop_duplicates("t").set_index("t")[TRUTH].sort_index()
    X = df[TRUTH].to_numpy(float)
    Y = T0.reindex(df.t.to_numpy()).to_numpy(float)
    ok = df.t.isin(T0.index).to_numpy() & ((X == Y) | (np.isnan(X) & np.isnan(Y))).all(axis=1)
    if not ok.all():
        ex = df.loc[~ok, ["method", "t"]].head(3).values.tolist()
        raise SystemExit(f"{what}: {int((~ok).sum())} rows whose truth ({', '.join(TRUTH)}) is not that of the local "
                         f"learner at the same batch, e.g. {ex}")
    return T0


def truth_diff(a: pd.DataFrame, b: pd.DataFrame):
    """None when two truth tables are the same (batches and values, NaN = NaN), else what differs."""
    if not a.index.equals(b.index):
        return f"other batches ({len(a)} against {len(b)})"
    X, Y = a[TRUTH].to_numpy(float), b[TRUTH].to_numpy(float)
    eq = (X == Y) | (np.isnan(X) & np.isnan(Y))
    if eq.all():
        return None
    i, j = np.argwhere(~eq)[0]
    return (f"{int((~eq.all(axis=1)).sum())} batch(es) with another truth, the first t = {a.index[i]} "
            f"({TRUTH[j]} {X[i, j]!r} against {Y[i, j]!r})")


def subset_masks(truth: pd.DataFrame) -> dict:
    """The subsets as boolean masks over the batches of the truth table (summarize_v4.masks of the truth only)."""
    M = S4.masks(truth.reset_index(), 0.45)
    return {k: np.asarray(M[k], bool) for k in SUBS}


def _levels_diffs(df: pd.DataFrame, truth: pd.DataFrame, labels: list, pairs: list) -> list:
    """Records of one stream: per subset (from the truth: the same batches for every label) and label the level over the
    finite values; per pair A - B the difference over the batches where both are finite.  Each record: sum, rows used
    (n), rows of the subset not used (n_drop) and rows with a value of one side only (n_unm, differences)."""
    ts = truth.index.to_numpy()
    S = subset_masks(truth)
    col = {lab: j for j, lab in enumerate(labels)}
    ia = np.array([col[p[1]] for p in pairs], int)
    ib = np.array([col[p[2]] for p in pairs], int)
    out = []
    for met in METR:
        w = df.pivot(index="t", columns="lab", values=met)
        V = w.reindex(index=ts, columns=labels).to_numpy(float)
        F = np.isfinite(V)
        Z = np.where(F, V, 0.0)
        if len(pairs):
            both = F[:, ia] & F[:, ib]
            D = np.where(both, Z[:, ia] - Z[:, ib], 0.0)
            U = F[:, ia] ^ F[:, ib]
        for sub, mk in S.items():
            ns = int(mk.sum())
            cn, sm = F[mk].sum(axis=0), Z[mk].sum(axis=0)
            out += [("level", lab, met, sub, float(sm[j]), int(cn[j]), ns - int(cn[j]), 0) for j, lab in enumerate(labels)]
            if len(pairs):
                cb, sd, un = both[mk].sum(axis=0), D[mk].sum(axis=0), U[mk].sum(axis=0)
                out += [("diff", p[0], met, sub, float(sd[j]), int(cb[j]), ns - int(cb[j]), int(un[j]))
                        for j, p in enumerate(pairs)]
    return out


def one_stream(arg):
    """Per stream of a cell: the raw coverage (a gap stops the script, or with --allow_incomplete leaves the stream out),
    the truth, the records of the levels and the within-cell paired differences (every label of the cell), the gate
    checks and the stream facts."""
    f, cell, key, seed, labmap, labels, pairs, allow, cover = arg
    prob = V41.coverage(f, *cover)
    if prob:
        msg = (f"{f}: the raw rows do not cover the heads and batches of the meta file ({len(prob)} method(s): "
               f"{'; '.join(prob[:4])}{'; ...' if len(prob) > 4 else ''}).")
        if not allow:
            raise SystemExit(msg + "  Stopped; --allow_incomplete leaves this stream out (listed under NOTES).")
        return None, None, None, [msg + "  This stream is left out of every table."], None
    df = S4.stream_frame([f], labmap)
    truth = truth_of(df, f)
    R = pd.DataFrame(_levels_diffs(df, truth, labels, pairs), columns=REC)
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
    return R, C, facts, [], truth


def method_stream(arg):
    """Per data stream of a family (in every cell of it): the methods (head <type>@g and the local learner PS@g of the
    cell whose local gate is g), the records of the levels and the method-level differences (rows of the same batch
    across the cells; subsets from the truth, which must be the same in every cell)."""
    group, sid, seed, parts, labels, pairs = arg
    frames, truths = [], {}
    for g, (f, lm) in sorted(parts.items(), key=lambda x: gate_key(x[0])):
        want = {m: lab for m, lab in lm.items() if split(lab)[1] == g}
        df = S4.stream_frame([f], want)
        truths[g] = truth_of(df, f)
        df.loc[df.lab == "PS", "lab"] = f"PS@{g}"
        frames.append(df)
    g0 = min(truths, key=gate_key)
    for g, t in truths.items():
        d = truth_diff(truths[g0], t)
        if d:
            raise SystemExit(f"{group}, stream {sid}: the truth of the cells with the local gates {g0} and {g} differs: {d}")
    df = pd.concat(frames, ignore_index=True)
    R = pd.DataFrame(_levels_diffs(df, truths[g0], labels, pairs), columns=REC)
    R["cell"], R["key"], R["seed"] = group, sid, seed
    return R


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


def _det_rec(kind, name, a, b=None) -> list:
    """Detection records of one stream: the level of a, or the difference a - b (rows: 1 when defined, else dropped;
    unmatched when one side only is defined)."""
    out = []
    for m in DET:
        if b is None:
            ok = np.isfinite(a[m])
            out.append((kind, name, m, "all", float(a[m]) if ok else 0.0, int(ok), int(not ok), 0))
        else:
            fa, fb = np.isfinite(a[m]), np.isfinite(b[m])
            ok = fa and fb
            out.append((kind, name, m, "all", float(a[m] - b[m]) if ok else 0.0, int(ok), int(not ok), int(fa != fb)))
    return out


def load_cell(cell: str, d: str, allow_incomplete: bool, notes: list) -> dict:
    """Job list, label maps, files, tau sources, design (partial_share), local gate, stream ids and settings, detection
    and the methods and batch count the raw file of every job must cover; strict: every job finished (meta, raw and retr
    files), of version v4.2 full, with the same heads and the same local gate (else SystemExit unless allow_incomplete);
    every job with the same stream settings but seed, phase and tau source (else SystemExit)."""
    d = Path(d)
    if not (d / "profile.json").exists():
        raise SystemExit(f"{cell} ({d}): no profile.json (not a run folder)")
    man = json.loads((d / "profile.json").read_text())
    keys = list(man["job_keys"])
    labmaps, files, taus, vers, miss, cover, pshare, gates, sids, det, facts = {}, {}, {}, set(), [], {}, set(), set(), {}, {}, {}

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
        try:
            g = local_gate(str(m["job"].get("local", "")))
            facts[x] = stream_facts(m)
        except ValueError as e:
            raise SystemExit(f"{mf}: {e}")
        labmaps[x] = lm
        files[x] = str(d / "raw" / f"{x}.csv.gz")
        taus[x] = str(m["job"].get("tau_source"))
        pshare.add(m["job"].get("partial_share"))
        gates.add(g)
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
    const = {x: dict(stream={k: v for k, v in f["stream"].items() if k not in ("seed", "phase_mode")},
                     job={k: v for k, v in f["job"].items() if k not in ("seed", "phase", "tau_source")})
             for x, f in facts.items()}
    if const:
        x0 = next(iter(const))
        for x, c in const.items():
            dd = facts_diff(const[x0], c)
            if dd:
                raise SystemExit(f"{cell} ({d}): the jobs {x0} and {x} have other stream settings ({'; '.join(dd[:6])}); "
                                 f"the jobs of a cell differ only in seed, phase and tau source.")
    ps = next(iter(pshare)) if pshare else None
    info = dict(cell=cell, dir=str(d), profile=man.get("profile"), code=code_version(str(d)), version=", ".join(sorted(vers)) or "unknown",
                jobs=len(keys), missing=len(miss), partial_share=ps, family=family_of(ps),
                gate=next(iter(gates)) if gates else None)
    return dict(keys=keys, labmaps=labmaps, files=files, taus=taus, info=info, allhead=allhead, cover=cover, sids=sids,
                det=det, facts=facts)


def sort_labels(labs) -> list:
    """PS first, then by type (TYPES order) and gate (kappa)."""
    def k(l):
        t, g = split(l)
        return (t != "PS", TYPES.index(t) if t in TYPES else len(TYPES), gate_key(g) if g else -1.0)
    return sorted(labs, key=k)


def fuser_kappa(key: str):
    """The kappa of a particle fuser from its key in the meta file's timing_tf (str of (q, h, M, pseed[, kappa])); None
    without one."""
    parts = [p.strip() for p in key.strip("()").split(",")]
    return float(parts[4]) if len(parts) > 4 else None


def _aggregate(R: pd.DataFrame, groups: list, seeds_of: dict) -> pd.DataFrame:
    """Per group (a cell, or the method level of a family; no line pools two groups), tau source (all: every stream of
    the group) and line: per stream the mean over its rows (streams with rows used), per seed the mean over its streams,
    then over the seeds with a value the mean and a 95% t interval (>= 2 seeds); with the rows, streams and seeds used
    and dropped (seeds_of[(group, tau)]: the seeds of the group's streams)."""
    X = R[R.kind.isin(["level", "diff"]) & R.metric.isin(METR + DET) & R.subset.isin(SUBS) & R.cell.isin(groups)]
    n = X["n"].to_numpy()
    X = X.assign(m=np.where(n > 0, X["sum"].to_numpy() / np.maximum(n, 1), np.nan), used=(n > 0).astype(int),
                 sdrop=((n == 0) & (X["n_drop"].to_numpy() > 0)).astype(int))
    allseeds = sorted({int(s) for s in X.seed} | {int(s) for v in seeds_of.values() for s in v})
    bit = {s: 1 << i for i, s in enumerate(allseeds)}
    dec = {}

    def seeds_txt(b):
        if b not in dec:
            dec[b] = ",".join(str(s) for s in allseeds if b & bit[s])
        return dec[b]
    keys = ["kind", "name", "metric", "subset", "cell"]
    A = []
    for tau in TAUS:
        Y = X if tau == "all" else X[X.tau == tau]
        if not len(Y):
            continue
        S = Y.groupby(keys + ["seed"], sort=False).agg(m=("m", "mean"), n=("n", "sum"), nd=("n_drop", "sum"), nu=("n_unm", "sum"),
                                                       st=("used", "sum"), sd=("sdrop", "sum")).reset_index()
        S["m"] = S.m.where(np.isfinite(S.m))
        S["b"] = np.where(S.m.notna(), S.seed.map(bit), 0).astype(np.int64)
        Z = S.groupby(keys, sort=False).agg(mean=("m", "mean"), sdv=("m", "std"), n_seeds=("m", "count"), n_rows=("n", "sum"),
                                            n_rows_dropped=("nd", "sum"), n_unmatched=("nu", "sum"), n_streams=("st", "sum"),
                                            n_streams_dropped=("sd", "sum"), bits=("b", "sum")).reset_index()
        k_ = Z.n_seeds.to_numpy()
        h = np.full(len(Z), np.nan)
        ok = k_ >= 2
        h[ok] = stats.t.ppf(0.975, k_[ok] - 1) * Z.sdv.to_numpy()[ok] / np.sqrt(k_[ok])
        Z["lo"], Z["hi"] = Z["mean"] - h, Z["mean"] + h
        exp = Z.cell.map({c: sum(bit[s] for s in seeds_of.get((c, tau), ())) for c in Z.cell.unique()}).astype(np.int64)
        Z["seeds"] = [seeds_txt(int(b)) for b in Z.bits]
        Z["seeds_missing"] = [seeds_txt(int(e) & ~int(b)) for b, e in zip(Z.bits, exp)]
        Z["dropped"] = [f"rows {int(a)}" + (f" ({int(u)} unmatched)" if u else "") + f", streams {int(s)}" +
                        (f", seeds {m}" if m else "")
                        for a, u, s, m in zip(Z.n_rows_dropped, Z.n_unmatched, Z.n_streams_dropped, Z.seeds_missing)]
        A.append(Z.drop(columns=["sdv", "bits"]).assign(tau=tau))
    return pd.concat(A, ignore_index=True) if A else pd.DataFrame()


# ------------------------------------------------------------------------------------- table text
def _val(r) -> str:
    """mean [95% CI] (>= 2 seeds), the mean alone marked as one seed, or "no defined value"."""
    n = int(r["n_seeds"])
    if n == 0:
        return "no defined value"
    if n == 1:
        return f"{S4.fmt(r['mean'])} (1 seed, no interval)"
    return f"{S4.fmt(r['mean'])} [{S4.fmt(r['lo'])}, {S4.fmt(r['hi'])}]"


def _identical(r) -> bool:
    return r["mean"] == 0 and (int(r["n_seeds"]) == 1 or (r["lo"] == 0 and r["hi"] == 0))


def _sym(r) -> str:
    """= identical (0 in every seed), < / > (interval below / above 0), ~ (contains 0), "1 seed" (no interval)."""
    n = int(r["n_seeds"])
    if n == 0:
        return ""
    if _identical(r):
        return "="
    if n == 1 or not np.isfinite(r["lo"]):
        return "1 seed"
    return ">" if r["lo"] > 0 else ("<" if r["hi"] < 0 else "~")


def _call(r) -> str:
    """Call of an answer line A - B (lower is better for theta_err and rmse_f)."""
    n = int(r["n_seeds"])
    if n == 0:
        return "no defined value"
    if _identical(r):
        return "identical (0 in every seed)"
    if n == 1 or not np.isfinite(r["lo"]):
        return "1 seed, no interval"
    a, b = r["name"].split(" - ")
    if r["hi"] < 0:
        return f"{a} better"
    if r["lo"] > 0:
        return f"{b} better"
    return "too wide (interval contains 0)"


def _vtx(r, diff=False) -> str:
    """A table value: mean [interval] (and the call of a difference), "!seeds" when seeds of its group are missing, and
    the prior-only tags."""
    if r is None:
        return ""
    s = _val(r) + (f" {_sym(r)}" if diff and _sym(r) else "")
    if r["seeds_missing"] and int(r["n_seeds"]) > 0:
        s += f" !seeds (missing {r['seeds_missing']})"
    t = tags(r["note"])
    return s + (f" {t}" if t else "")


def _counts(rs) -> list:
    """The trailing columns of a table line, one entry per value column: seeds, rows dropped (unmatched), streams dropped."""
    ns = ", ".join("-" if r is None else str(int(r["n_seeds"])) for r in rs)
    rd = ", ".join("-" if r is None else str(int(r["n_rows_dropped"])) +
                   (f" ({int(r['n_unmatched'])})" if int(r["n_unmatched"]) else "") for r in rs)
    sd = ", ".join("-" if r is None else str(int(r["n_streams_dropped"])) for r in rs)
    return [ns, rd, sd]


def _doc(a: str, b=None) -> str:
    """The text of the module docstring from marker a to marker b (one line)."""
    s = __doc__.split(a, 1)[1]
    return " ".join((s.split(b, 1)[0] if b else s).split())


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
    notes, L = [], {}
    for cell, d in cells.items():
        L[cell] = load_cell(cell, d, a.allow_incomplete, notes)
    infos = {c: dict(x["info"], labmaps=x["labmaps"], files=x["files"]) for c, x in L.items()}
    cl = list(cells)
    # families: the cells of one design, one per local gate
    fams = {}
    for cell, i in infos.items():
        fams.setdefault(i["family"], {})
        if i["gate"] in fams[i["family"]]:
            raise SystemExit(f"family {i['family']}: the cells {fams[i['family']][i['gate']]} and {cell} have the same local "
                             f"gate {i['gate']}")
        fams[i["family"]][i["gate"]] = cell
    # checks before any table, (a): the stream settings of every data stream in every cell of its family
    errs, n_cmp = [], 0
    for fam, gm in fams.items():
        streams = {}
        for g in sorted(gm, key=gate_key):
            c = gm[g]
            for k in L[c]["labmaps"]:
                streams.setdefault(L[c]["sids"][k], []).append((c, k))
        for sid, x in sorted(streams.items()):
            c0, k0 = x[0]
            for c, k in x[1:]:
                n_cmp += 1
                dd = facts_diff(L[c0]["facts"][k0], L[c]["facts"][k])
                if dd:
                    errs.append(f"family {fam}, stream {sid}: the cells {c0} and {c} differ in " + "; ".join(dd[:6]) +
                                ("; ..." if len(dd) > 6 else ""))
    if errs:
        raise SystemExit(f"REFUSED, nothing written: {len(errs)} data stream(s) with other settings in two cells of a family "
                         f"(the cells of a family must run the same streams; workdoc section \"v4.2 full\"):\n" +
                         "\n".join(errs[:20]) + (f"\n... ({len(errs) - 20} more)" if len(errs) > 20 else ""))
    # per-stream records of every cell
    tasks, used, tau_of, sid_of, det_of, expected = [], {}, {}, {}, {}, {}
    for cell in cl:
        x = L[cell]
        expected[cell] = x["allhead"]
        labels = ["PS"] + sort_labels(x["allhead"])
        pairs = pairs_for(labels)
        used[cell] = [k for k in x["keys"] if k in x["labmaps"]]
        for k in used[cell]:
            seed = int(k.split("_", 1)[0][1:])
            tau_of[(cell, k)] = x["taus"][k]
            sid_of[(cell, k)] = x["sids"][k]
            det_of[(cell, k)] = x["det"][k]
            tasks.append((x["files"][k], cell, k, seed, x["labmaps"][k], labels, pairs, a.allow_incomplete, x["cover"][k]))
    if not tasks:
        raise SystemExit("no finished job")
    if a.workers > 1:
        with ProcessPoolExecutor(a.workers) as ex:
            parts = list(ex.map(one_stream, tasks))
    else:
        parts = [one_stream(t) for t in tasks]
    for p in parts:
        notes += p[3]
    out_ = {(t[1], t[2]) for t, p in zip(tasks, parts) if p[0] is None}     # streams left out (incomplete raw rows)
    truths = {(t[1], t[2]): p[4] for t, p in zip(tasks, parts) if p[0] is not None}
    for cell in used:
        used[cell] = [k for k in used[cell] if (cell, k) not in out_]
    parts = [p for p in parts if p[0] is not None]
    if not parts:
        raise SystemExit("no stream with complete raw rows")
    R = [p[0] for p in parts]
    C = [p[1] for p in parts if len(p[1])]
    facts = pd.DataFrame([p[2] for p in parts])
    # checks before any table, (b): the truth of every stream in every cell of its family; the method-level streams
    errs, chk, mgroups, complete = [], [], {}, {}
    for fam, gm in fams.items():
        streams = {}
        for g in sorted(gm, key=gate_key):
            c = gm[g]
            for k in used[c]:
                streams.setdefault(sid_of[(c, k)], {})[g] = (c, k)
        for sid, x in sorted(streams.items()):
            (g0, (c0, k0)), rest = next(iter(x.items())), list(x.items())[1:]
            for g, (c, k) in rest:
                dd = truth_diff(truths[(c0, k0)], truths[(c, k)])
                chk.append(dict(check="the same data stream in every cell of the family (settings and truth; checked "
                                      "before the tables)", pair=f"{c} vs {c0}", metric="", n=int(len(truths[(c0, k0)])),
                                max_abs=0.0 if dd is None else 1.0, cell=f"{fam}: method level", key=sid,
                                seed=int(sid.split("_", 1)[0][1:])))
                if dd:
                    errs.append(f"family {fam}, stream {sid}: the cells {c0} and {c}: {dd}")
        if len(gm) >= 2:
            mgroups[fam] = f"{fam}: method level"
            complete[fam] = {s: x for s, x in streams.items() if len(x) == len(gm)}
            lack = sorted(s for s, x in streams.items() if len(x) < len(gm))
            if lack:
                msg = (f"family {fam}: {len(lack)} stream(s) not in every cell of the family ({', '.join(sorted(gm))}), "
                       f"e.g. {', '.join(lack[:3])}.")
                if not a.allow_incomplete:
                    raise SystemExit(msg + "  Stopped; --allow_incomplete leaves them out of every method-level line of the "
                                           "family.")
                notes.append(msg + "  Left out of every method-level line of the family.")
    if errs:
        raise SystemExit(f"REFUSED, nothing written: {len(errs)} data stream(s) with another truth in two cells of a family "
                         f"(the subsets and the pairing need the same stream):\n" + "\n".join(errs[:20]) +
                         (f"\n... ({len(errs) - 20} more)" if len(errs) > 20 else ""))
    C += [pd.DataFrame(chk)] if chk else []
    # within-cell detection rows (the cell's local learner)
    for cell in cl:
        for k in used[cell]:
            R.append(pd.DataFrame(_det_rec("level", "PS", det_of[(cell, k)]), columns=REC).assign(
                cell=cell, key=k, seed=int(k.split("_", 1)[0][1:])))
    # method level, per family with at least two local gates: the streams in every cell of the family
    mtasks, mtau, mlabels = [], {}, {}
    for fam, grp in mgroups.items():
        gm = fams[fam]
        labs = [f"PS@{g}" for g in gm] + [l for g, c in gm.items() for l in expected[c] if split(l)[1] == g]
        mlabels[fam] = sort_labels(labs)
        mp = method_pairs(mlabels[fam])
        for s, x in sorted(complete[fam].items()):
            seed = int(s.split("_", 1)[0][1:])
            prt = {g: (infos[c]["files"][k], infos[c]["labmaps"][k]) for g, (c, k) in x.items()}
            mtasks.append((grp, s, seed, prt, mlabels[fam], mp))
            mtau[(grp, s)] = tau_of[next(iter(x.values()))]
            rows = []
            for g, ck in x.items():
                rows += _det_rec("level", f"PS@{g}", det_of[ck])
            for ga, gb in GATE_PAIRS[:3]:
                if ga in x and gb in x:
                    rows += _det_rec("diff", f"PS@{ga} - PS@{gb}", det_of[x[ga]], det_of[x[gb]])
            R.append(pd.DataFrame(rows, columns=REC).assign(cell=grp, key=s, seed=seed))
    if mtasks:
        if a.workers > 1:
            with ProcessPoolExecutor(a.workers) as ex:
                R += list(ex.map(method_stream, mtasks))
        else:
            R += [method_stream(t) for t in mtasks]
    R = pd.concat([r for r in R if len(r)], ignore_index=True)
    R["tau"] = [tau_of.get((c, k)) or mtau.get((c, k)) for c, k in zip(R.cell, R.key)]
    C = pd.concat(C, ignore_index=True) if C else pd.DataFrame()
    # the seeds of every group and tau source (the reference of "seeds missing")
    seeds_of = {}
    for cell in cl:
        for k in used[cell]:
            for t in ("all", tau_of[(cell, k)]):
                seeds_of.setdefault((cell, t), set()).add(int(k.split("_", 1)[0][1:]))
    for fam, grp in mgroups.items():
        for s in complete[fam]:
            for t in ("all", mtau[(grp, s)]):
                seeds_of.setdefault((grp, t), set()).add(int(s.split("_", 1)[0][1:]))
    groups = cl + [mgroups[f] for f in fams if f in mgroups]
    A = _aggregate(R, groups, seeds_of)
    fam_of = {c: infos[c]["family"] for c in cl}
    fam_of.update({g: f for f, g in mgroups.items()})
    ps_of = {c: infos[c]["partial_share"] for c in cl}
    ps_of.update({g: next(infos[c]["partial_share"] for c in fams[f].values()) for f, g in mgroups.items()})
    local_of = {c: (lambda lab, g=infos[c]["gate"]: g) for c in cl}
    local_of.update({g: (lambda lab: split(lab)[1]) for g in mgroups.values()})
    A["family"] = [fam_of[c] for c in A.cell]
    A["level"] = ["method" if c in mgroups.values() else "cell" for c in A.cell]
    A["note"] = [line_note(ps_of[c], local_of[c], nm) for c, nm in zip(A.cell, A.name)]
    flagged = A[(A.seeds_missing != "") & (A.n_seeds > 0)]        # a value, but not from every seed of the group
    undefined = A[A.n_seeds == 0]
    unmatched = A[A.n_unmatched > 0]
    # ---- every check passed: the tables
    od.mkdir(parents=True, exist_ok=True)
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
                                                      " (mean [95% t interval over the seeds]).") +
            ("" if len({tuple(sorted(seeds_of.get((g, "all"), ()))) for g in groups}) <= 1 else
             "  SEEDS DIFFER between the groups: " + "; ".join(
                 f"{g}: {', '.join(map(str, sorted(seeds_of.get((g, 'all'), ()))))}" for g in groups) + "."),
            "Families (never pooled with each other): " + "; ".join(
                f"{f}: " + ", ".join(f"{gm[g]} (local {g})" for g in sorted(gm, key=gate_key)) +
                ("" if f in mgroups else " (one local gate: no method-level lines)") for f, gm in fams.items()) + ".", "",
            f"Checked before the tables (a difference stops the script): the stream settings ({n_cmp} stream(s) compared "
            f"across cells) and the truth of every stream in every cell of its family, the truth of every method of a job.", ""]
    if (A.note != "").any():
        head += ["Prior-only lines " + _doc("Prior-only lines", "Checks before any table."), ""]
    if notes:
        head += ["NOTES (what --allow_incomplete let through: missing jobs, heads or streams, listed explicitly):", ""] + \
                [f"- {n}" for n in notes] + [""]
    else:
        head += ["Every job of every folder is finished, of version v4.2 full, every job of a cell has the same heads and the "
                 "same local gate, its raw rows cover every head and the local learner at every batch, and every cell of a "
                 "family has the same streams.", ""]
    head += [f"Lines with a value but without every seed of their group (flagged !seeds; listed in checks.md): "
             f"{len(flagged)}.  Lines with unmatched rows (a value of one side only; counted in \"rows dropped\"): "
             f"{len(unmatched)}.  Lines without any defined value: {len(undefined)}.", ""]
    head += ["Heads in each cell: " + "; ".join(f"{c}: {', '.join(sort_labels(['PS'] + v))}" for c, v in expected.items()) + ".", ""]
    head += ["Heads are named " + _doc("Heads are named", "Two comparisons."), ""]
    head += ["Two comparisons: " + _doc("Two comparisons.", "Prior-only lines"), ""]
    head += ["Metrics (row " + _doc("Metrics (row", "Rows, streams and seeds."), ""]
    head += ["Rows, streams and seeds. " + _doc("Rows, streams and seeds."), ""]

    KEY = ["kind", "name", "metric", "subset", "tau", "cell"]
    RECS = {tuple(r[k] for k in KEY): r for r in A.to_dict("records")}       # one line per key (lookups below)
    NAMES = {g: set(x.name) for g, x in A.groupby("cell")}

    def pick(kind, name, met, sub, tau, grp):
        return RECS.get((kind, name, met, sub, tau, grp))

    def by_gate_table(grp, met, sub, tau, types, own=None, mark=False):
        """Rows = types (PS first), columns = gates (levels).  own: the gate of the cell's local learner (a cell's table:
        its PS under that column only); mark: the M1 row marked not method-level."""
        labs = NAMES.get(grp, set())
        gates = sorted({split(l)[1] for l in labs if split(l)[1]} | ({own} if own else set()), key=gate_key)
        if not gates:
            return []
        lines = S4.md_head(["head"] + gates + CNT_HEAD)
        for t in types:
            rs = []
            for g in gates:
                nm = f"{t}@{g}" if t != "PS" or own is None else ("PS" if g == own else None)
                rs.append(pick("level", nm, met, sub, tau, grp) if nm else None)
            if any(r is not None for r in rs):
                lab = f"PS (local learner {own})" if t == "PS" and own else (t + (" (not method-level)" if mark and t == "ref:M1" else ""))
                lines.append(f"| {esc(lab)} | " + " | ".join(esc(_vtx(r)) for r in rs) + " | " +
                             " | ".join(esc(x) for x in _counts(rs)) + " |")
        return lines + [""]
    # ---- method level (per family)
    out = list(head) + ["## Method level: no gate, tempered (kappa 4) and binary gate everywhere (each family on its own; "
                        "differences across cells paired by stream and batch, no common random numbers)", ""]
    if not mgroups:
        out += ["No family with two local gates: no method-level lines.", ""]
    for fam, grp in mgroups.items():
        gm = fams[fam]
        out += [f"### Family {fam}: " + ", ".join(f"{g} = cell {gm[g]}" for g in sorted(gm, key=gate_key)), ""]
        for met, sub in GATE_TABLE:
            out += [f"#### Levels: {met}, subset {sub}, tau sources pooled", ""]
            out += by_gate_table(grp, met, sub, "all", ["PS"] + TYPES)
        names = [p[0] for p in method_pairs(NAMES.get(grp, set()))]
        for met, sub in ANSWER_CELLS:
            rs = {nm: [pick("diff", nm, met, sub, tau, grp) for tau in TAUS] for nm in names}
            rs = {nm: v for nm, v in rs.items() if any(r is not None for r in v)}
            if not rs:
                continue
            out += [f"#### Differences A - B: {met}, subset {sub}, per tau source", ""] + S4.md_head(["A - B"] + TAUS + CNT_HEAD)
            for nm, v in rs.items():
                out.append(f"| {esc(nm)} | " + " | ".join(esc(_vtx(r, diff=True)) for r in v) + " | " +
                           " | ".join(esc(x) for x in _counts(v)) + " |")
            out.append("")
        D = [n_ for n_ in sorted(NAMES.get(grp, set()), key=lambda n: (" - " in n, n)) if n_.startswith("PS@")]
        lines = []
        for nm in D:
            for m in DET:
                v = [pick("diff" if " - " in nm else "level", nm, m, "all", tau, grp) for tau in ("wcusum", "bocpd")]
                if any(r is not None for r in v):
                    lines.append(f"| {esc(nm)} | {m} | " + " | ".join(esc(_vtx(r, diff=" - " in nm)) for r in v) + " | " +
                                 " | ".join(esc(x) for x in _counts(v)) + " |")
        if lines:
            out += ["#### Change-point detection of the local learners (wcusum, bocpd; oracle: the true change points)", ""]
            out += S4.md_head(["line", "metric", "wcusum", "bocpd"] + CNT_HEAD) + lines + [""]
    (od / "method.md").write_text("\n".join(out), encoding="utf-8")
    # ---- fuser gate only (within each cell)
    out = list(head) + ["## Fuser gate only: the gate settings of the heads within one cell (levels; tau sources pooled; " +
                        ("mean, 1 seed, no interval" if one else "mean [95% t interval over the seeds]") + ")", ""]
    for cell in cl:
        g0 = infos[cell]["gate"]
        for met, sub in GATE_TABLE:
            out += [f"### {cell} (fuser gate only, local learner: {g0}): {met}, subset {sub}" +
                    (" (not method-level)" if met in NOT_METHOD else ""), ""]
            out += by_gate_table(cell, met, sub, "all", ["PS"] + TYPES, own=g0, mark=True)
    (od / "gate.md").write_text("\n".join(out), encoding="utf-8")
    cols = cl

    def table(kind, met, sub, tau, names):
        nm_ = kind == "diff" and met in NOT_METHOD
        lines = []
        for nm in names:
            rs = [pick(kind, nm, met, sub, tau, c) for c in cols]
            if all(r is None for r in rs):
                continue
            m1 = kind == "diff" and ":M1@" in nm
            lines.append(f"| {esc(nm + (' (not method-level)' if m1 else ''))} | " +
                         " | ".join(esc(_vtx(r, diff=kind == "diff")) for r in rs) + " | " +
                         " | ".join(esc(x) for x in _counts(rs)) + " |")
        if not lines:
            return []
        return [f"### {met}, subset {sub}, tau source {tau}" + (" (not method-level)" if nm_ else ""), ""] + \
            S4.md_head(["A - B" if kind == "diff" else "head"] + cols + CNT_HEAD) + lines + [""]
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
        for m in DET:
            out += table("level", m, "all", tau, ["PS"])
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
            call = _call(r)
        differ = r["seeds_missing"] and int(r["n_seeds"]) > 0
        nts = [x for x in (note, r["note"], f"SEEDS DIFFER (missing {r['seeds_missing']})" if differ else "") if x]
        arows.append(dict(section=section, family=fam_of[grp], cells=where, question=q, pair=name, metric=met, subset=sub,
                          mean=r["mean"], lo=r["lo"], hi=r["hi"], n_seeds=int(r["n_seeds"]), seeds=r["seeds"],
                          seeds_missing=r["seeds_missing"], n_rows=int(r["n_rows"]), n_rows_dropped=int(r["n_rows_dropped"]),
                          n_unmatched=int(r["n_unmatched"]), n_streams=int(r["n_streams"]),
                          n_streams_dropped=int(r["n_streams_dropped"]), value=_val(r), call=call, note="; ".join(nts)))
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
                    nm_ = "not method-level" if met in NOT_METHOD or t == "ref:M1" else ""
                    answer(f"fuser gate only (local learner: {g0})", cell, cell, QUEST[(ga, gb)] + ("" if t == "ref" else " (M1 twins)"),
                           f"{t}@{ga} - {t}@{gb}", met, sub, note=nm_)
    Ans = pd.DataFrame(arows)
    Ans.to_csv(od / "answers.csv", index=False)
    out = list(head) + ["## Answers (tau sources pooled; theta_err and rmse_f: lower is better, call by the interval; "
                        "coverage: against the nominal 0.9).  Method level first (each family on its own), then fuser gate "
                        "only (each cell on its own).", ""] + \
        S4.md_head(["section", "family", "cells", "question", "A - B", "metric", "subset", "value", "call", "n seeds",
                    "dropped", "note"])
    for r in arows:
        dr = f"rows {r['n_rows_dropped']}" + (f" ({r['n_unmatched']} unmatched)" if r["n_unmatched"] else "") + \
            f", streams {r['n_streams_dropped']}"
        out.append(f"| {esc(r['section'])} | {esc(r['family'])} | {esc(r['cells'])} | {esc(r['question'])} | {esc(r['pair'])} | "
                   f"{r['metric']} | {r['subset']} | {esc(r['value'])} | {esc(r['call'])} | {r['n_seeds']} | {esc(dr)} | "
                   f"{esc(r['note'])} |")
    out.append("")
    Dl = A[(A.level == "method") & A.metric.isin(DET) & (A.kind == "diff") & A.tau.isin(["wcusum", "bocpd"])]
    if len(Dl):
        out += ["## Change-point detection, method level (local learners; wcusum and bocpd)", ""] + \
            S4.md_head(["family", "A - B", "metric", "tau source", "value", "n seeds", "dropped", "note"])
        for r in Dl.to_dict("records"):
            out.append(f"| {esc(r['family'])} | {esc(r['name'])} | {r['metric']} | {r['tau']} | {esc(_vtx(r, diff=True))} | "
                       f"{int(r['n_seeds'])} | {esc(r['dropped'])} | {esc(r['note'])} |")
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
    out += [f"## Lines without any defined value (no defined value, n seeds 0; for example an empty subset): "
            f"{len(undefined)}", ""]
    out += [f"## Lines with a value but without every seed of their group (flagged !seeds): {len(flagged)}", ""]
    if len(flagged):
        out += S4.md_head(["group", "tau", "kind", "line", "metric", "subset", "seeds", "missing"])
        for r in flagged.to_dict("records"):
            out.append(f"| {esc(r['cell'])} | {r['tau']} | {r['kind']} | {esc(r['name'])} | {r['metric']} | {r['subset']} | "
                       f"{r['seeds'] or '-'} | {r['seeds_missing']} |")
        out.append("")
    out += [f"## Lines with unmatched rows (a value of one side only; counted in rows dropped): {len(unmatched)}", ""]
    if len(unmatched):
        out += S4.md_head(["group", "tau", "line", "metric", "subset", "rows used", "rows unmatched"])
        for r in unmatched.to_dict("records"):
            out.append(f"| {esc(r['cell'])} | {r['tau']} | {esc(r['name'])} | {r['metric']} | {r['subset']} | {int(r['n_rows'])} | "
                       f"{int(r['n_unmatched'])} |")
        out.append("")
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
