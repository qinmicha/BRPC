"""Tables of version v4.1a (controls of the particle fused head that replace more than the theta prior's source; runner
profiles p41a<cell>, docs/notes/recall_versions.md, workdoc section "v4.1a").

    python -m calib.recall.summarize_v41a --cells S6=figs/recall/s02/v4.1/a/S6 S=figs/recall/s02/v4.1/a/S \
        H=figs/recall/s02/v4.1/a/H Hn=figs/recall/s02/v4.1/a/Hn --out figs/recall/s02/v4.1/a/summary

One folder per cell; every job of its job list (profile.json) finished (meta, raw and retr files), of version v4.1a with
oracle_diag, with the same heads; the raw rows of every job cover every head of its meta file and the local learner at
every batch t = 1..T-1, once (checked before any table); with several cells, at least one seed common to every cell (the
pooled lines are per-seed means over the cells); hallA not on the reference's random positions (there it was written by
the code before the v4.1a fix, its sets in the response order: rerun such jobs); anything else stops the script unless
--allow_incomplete (then listed under NOTES: a stream with incomplete raw rows is left out of every table, pooled lines
without a common seed read "no common seeds", a hallA written before the fix is left out of its job).  The per-stream
work is summarize_v4o.one_stream (levels, paired differences, its checks and retrieval statistics), plus the checks of
the new heads below.

Heads are named from their HeadSpec fields in the meta files, never from their names:
  PS      the restart baseline of the cell (the local learner);  off  the disabled head;
  ref     particle fused head, theta prior and discrepancy from the response retrieval (":e0.45:tfp", the method);
  flat    flat theta prior, discrepancy from the response retrieval (":e0.45:tfpflat");
  rnd     v4o theta-only control: theta prior from k_t candidates drawn at random, discrepancy from the response set;
  hall    v4o theta-only control: theta prior from all candidates, discrepancy from the response set;
  loc     improved local (":tfploc": flat theta prior, fresh discrepancy, at every batch; nothing from history);
  rnd2    theta prior AND discrepancy from the same k_t random candidates (the entrances of rnd), equal weights;
  hall2   theta prior from all candidates, discrepancy from all candidates (at most dl_cap of them, a uniform random
          subset; the cap is printed in the header), equal weights;
  hallA   as hall2 at every search step with candidates: no response distance anywhere (its sets in the order of the
          entrance index; M1 start weight 1/2);
  top1th  theta prior from the response-nearest entrance alone (weight 1), discrepancy from the response set;
  ":M1"   mixture with the local learner (else hard decision).
rnd2, hall2 and top1th search as ref (same trigger, k_t and M1 start weight) on ref's random positions (common random
numbers); hallA recalls also where ref does not and draws on random positions of its own (independent).  The theta of a
hard particle head never reads its discrepancy: rnd2 has rnd's theta and hall2 hall's theta in every row (checked), so
rnd2 - rnd and hall2 - hall are 0 in theta for the hard heads and show the discrepancy source in the forecast metrics.
Metrics (row of batch t = the state after batch t - 1): theta_err, th_cov90, rmse_f, ls_joint, cov90; subsets all | rev |
rev3 | first (summarize_v4o).  Paired differences A - B: rows of A and B of the same stream and batch; per stream the
mean, per seed the mean over its streams, then the mean and a 95% t interval over the seeds (>= 2 seeds); with one seed
the mean alone, marked "1 seed, no interval".  Pooled over cells: per seed the mean over the cells.  Every table is given
pooled over the tau sources (tau "all": every stream of the seed) and per tau source (oracle, wcusum, bocpd: the streams
of that source).
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from calib.recall import summarize_v4 as S4
from calib.recall import summarize_v4o as SO
from calib.recall.summarize_tf import code_version

VERSION = "v4.1a"
METR = ["theta_err", "th_cov90", "rmse_f", "ls_joint", "cov90"]
SUBS = ["all", "rev", "rev3", "first"]
TAUS = ["all", "oracle", "wcusum", "bocpd"]
NEW = ["rnd2", "hall2", "hallA", "top1th"]
TWIN = [("rnd2", "rnd"), ("hall2", "hall"), ("hallA", "hall2")]      # each new head against its counterpart
THCOLS = SO.THCOLS
ANSWERS = [("random theta prior and discrepancy vs the response retrieval", "rnd2 - ref"),
           ("discrepancy from the random set vs from the response set (same random theta prior)", "rnd2 - rnd"),
           ("all-history theta prior and discrepancy vs the response retrieval", "hall2 - ref"),
           ("discrepancy from all history vs from the response set (all-history theta prior)", "hall2 - hall"),
           ("recall at every search step, no distance vs the response trigger (both all-history)", "hallA - hall2"),
           ("unconditional historical prior (no retrieval mechanism) vs the method", "hallA - ref"),
           ("theta prior from the response top 1 alone vs the response set", "top1th - ref"),
           ("the method vs the improved local (nothing from history)", "ref - loc")]
ANSWER_CELLS = [("theta_err", "all"), ("theta_err", "rev3"), ("rmse_f", "all")]
esc = SO.esc


def head_label(h: dict):
    """Table label of a head from its HeadSpec fields (see the module text); None for a head outside these tables."""
    g = lambda k, d: h.get(k, d)
    rt, rd, ro, cap = g("ret_theta", "resp"), g("ret_delta", "resp"), g("ret_on", "match"), int(g("dl_cap", 0) or 0)
    if g("tf_on", "match") == "always":
        lab = S4.head_label(h)                           # the improved local: "loc" (particle, flat prior, fresh delta)
        ok = (rt, rd, g("ret_sel", "match"), bool(g("oracle", False)), g("tf_prior", "start"), ro, cap) == \
            ("resp", "resp", "match", False, "start", "match", 0) and g("tf_rep", "grid") == "particle"
        return lab if ok and lab in ("loc", "loc:M1") else None
    if (rt, rd, ro, cap) == ("random", "same", "match", 0):
        core, base, want = "rnd2", dict(h, ret_delta="resp"), "rnd"
    elif (rt, rd, ro) == ("all", "same", "match"):
        core, base, want = "hall2", dict(h, ret_delta="resp", dl_cap=0), "hall"
    elif (rt, rd, ro) == ("all", "same", "cand"):
        core, base, want = "hallA", dict(h, ret_delta="resp", dl_cap=0, ret_on="match"), "hall"
    elif (rt, rd, ro, cap) == ("top1", "resp", "match", 0):
        core, base, want = "top1th", dict(h, ret_theta="resp"), "ref"
    elif (ro, cap) == ("match", 0) and rt not in ("top1",) and rd != "same":
        return SO.head_label(h)                          # ref, flat, rnd, hall (and the v4o labels)
    else:
        return None
    lab = SO.head_label(base)                            # the rest of the spec: the particle fused head of v4o
    if lab is None or lab.replace(":M1", "") != want:
        return None
    return core + (":M1" if lab.endswith(":M1") else "")


def pairs_for(labs) -> list:
    """The paired differences of the tables for the labels present: (name, A, B)."""
    P, L = [], set(labs)
    for sfx in ("", ":M1"):
        def add(a, b):
            A, B = a + sfx, b + sfx
            if A in L and B in L and all(p[0] != f"{A} - {B}" for p in P):
                P.append((f"{A} - {B}", A, B))
        for x in NEW:
            add(x, "ref")
        for x in NEW:
            add(x, "flat")
        for a, b in TWIN:
            add(a, b)
        add("ref", "loc")
        for x in ("rnd", "hall"):                        # context: the v4o theta-only controls against ref
            add(x, "ref")
    return P


def new_checks(f: str, labmap: dict, caps: dict) -> list:
    """Checks of the new heads in one stream (max |difference| or count of violations; 0 expected):
    o_same written on exactly the recall rows; hard rnd2 theta = rnd theta and hard hall2 theta = hall theta (theta_filt,
    theta_hat, th_lo90, th_hi90 compared themselves; a value on one side only counts as inf); at the search steps
    (retrieval rows with candidates): k_t = ref's k_t, entrance counts of the theta and discrepancy sets, hallA built
    (tf_err written) at every step with candidates and the others exactly at the steps with k_t >= 1."""
    inv = {}
    for m_, l_ in labmap.items():
        inv.setdefault(l_, m_)
    out = []
    raw = pd.read_csv(f, usecols=lambda c: c in {"method", "t", "recall_on", "o_same", *THCOLS})
    for lab in sorted(l for l in inv if l.replace(":M1", "") in NEW):
        h = raw[raw.method == inv[lab]]
        nb = len(h) if "o_same" not in h.columns else int((h.o_same.notna() != (h.recall_on == 1)).sum())
        out.append(dict(check="o_same on exactly the recall rows", pair=lab, metric="", n=int(len(h)), max_abs=float(nb)))
    for a, b in (("rnd2", "rnd"), ("hall2", "hall")):
        if a not in inv or b not in inv:
            continue
        x, y = raw[raw.method == inv[a]].set_index("t"), raw[raw.method == inv[b]].set_index("t")
        for c in THCOLS:
            if c not in raw.columns or not x.index.equals(y.index):
                out.append(dict(check="hard theta = counterpart theta (all rows)", pair=f"{a} - {b}", metric=c, n=0, max_abs=float("inf")))
                continue
            u, v = x[c], y[c]
            mx = float("inf") if (u.isna() != v.isna()).any() else (float((u - v).abs().max()) if u.notna().any() else 0.0)
            out.append(dict(check="hard theta = counterpart theta (all rows)", pair=f"{a} - {b}", metric=c, n=int(len(u)), max_abs=mx))
    Q = SO._retr_rows(f)
    if not len(Q) or "ref" not in inv:
        return out
    ref = Q[(Q["head"] == inv["ref"]) & (Q.n_ent > 0)].set_index("t")
    for lab in [l for l in NEW if l in inv]:
        x = Q[(Q["head"] == inv[lab]) & (Q.n_ent > 0)].set_index("t")
        out.append(dict(check="k_t = ref's k_t at every search step", pair=lab, metric="", n=int(len(x)),
                        max_abs=float((x.n_sel.reindex(ref.index) != ref.n_sel).sum() + abs(len(x) - len(ref)))))
        on = (x.n_ent > 0) if lab == "hallA" else (x.n_sel > 0)        # steps at which the head recalls
        built = x["tf_err"].notna() if "tf_err" in x.columns else pd.Series(False, index=x.index)
        out.append(dict(check="recall exactly at its trigger steps (tf_err written)", pair=lab, metric="", n=int(len(x)),
                        max_abs=float((built != on).sum())))
        cap = int(caps.get(lab, 0) or 0)
        want_th = {"rnd2": x.n_sel, "hall2": x.n_ent, "hallA": x.n_ent, "top1th": pd.Series(1, index=x.index)}[lab]
        want_dl = {"rnd2": x.n_sel, "top1th": x.n_sel}.get(lab, np.minimum(x.n_ent, cap) if cap else x.n_ent)
        for c, want in (("o_th_n", want_th), ("o_dl_n", want_dl)):
            nb = int((x.loc[on, c] != want[on]).sum()) if c in x.columns else int(on.sum())
            out.append(dict(check=f"entrance count {c}", pair=lab, metric="", n=int(on.sum()), max_abs=float(nb)))
        if lab == "rnd2" and "rnd" in inv:
            # the same random entrances as rnd (one selection generator seed, the same calls): equal weighted distances
            y = Q[(Q["head"] == inv["rnd"]) & (Q.n_sel > 0)].set_index("t")
            for c in ("o_th_dq", "o_th_ddl", "o_th_corr_w"):
                if c in x.columns and c in y.columns:
                    u, v = x.loc[x.n_sel > 0, c].reindex(y.index), y[c]
                    out.append(dict(check="rnd2 theta set = rnd theta set (same columns)", pair="rnd2 - rnd", metric=c,
                                    n=int(len(v)), max_abs=float((u - v).abs().max()) if len(v) else 0.0))
    return out


def coverage(f: str, methods, T) -> list:
    """The raw rows of a job against its meta file: every method (each head of the meta file and the local learner) with
    exactly one row per batch t = 1..T-1 (T: the meta file's batch count; without it, the batches the file has).
    Returns the problems (empty: complete)."""
    r = pd.read_csv(f, usecols=["method", "t"])
    want = set(range(1, int(T))) if T is not None else set(r.t.astype(int))
    out = []
    for m_ in methods:
        t = r.t[r.method == m_].astype(int)
        if not len(t):
            out.append(f"{m_}: no row")
        elif t.duplicated().any() or set(t) != want:
            out.append(f"{m_}: {t.nunique()} of {len(want)} batches" + (", duplicated rows" if t.duplicated().any() else ""))
    return out


def one_stream(arg):
    """The raw coverage of the stream (coverage; a gap stops the script, or with --allow_incomplete leaves the stream
    out: returns None tables), then summarize_v4o.one_stream (levels, differences, its checks and retrieval statistics)
    plus the checks of the new heads."""
    f, cell, key, seed, labmap, pairs, eps, allow, caps, cover = arg
    prob = coverage(f, *cover)
    if prob:
        msg = (f"{f}: the raw rows do not cover the heads and batches of the meta file ({len(prob)} method(s): "
               f"{'; '.join(prob[:4])}{'; ...' if len(prob) > 4 else ''}).")
        if not allow:
            raise SystemExit(msg + "  Stopped; --allow_incomplete leaves this stream out (listed under NOTES).")
        return None, None, None, [msg + "  This stream is left out of every table."]
    R, C, facts, notes = SO.one_stream((f, cell, key, seed, labmap, pairs, eps, allow))
    X = pd.DataFrame(new_checks(f, labmap, caps))
    if len(X):
        X["cell"], X["key"], X["seed"] = cell, key, seed
        C = pd.concat([C, X], ignore_index=True) if len(C) else X
    return R, C, facts, notes


def load_cell(cell: str, d: str, allow_incomplete: bool, notes: list):
    """Job list, label map, files, tau source of every job, the discrepancy caps of a cell (one folder) and the methods and
    batch count the raw file of every job must cover (one_stream checks them); strict: every job finished (meta, raw and
    retr files), of version v4.1a with oracle_diag, with the same heads (else SystemExit unless allow_incomplete)."""
    d = Path(d)
    if not (d / "profile.json").exists():
        raise SystemExit(f"{cell} ({d}): no profile.json (not a run folder)")
    man = json.loads((d / "profile.json").read_text())
    keys = list(man["job_keys"])
    labmaps, files, taus, caps, vers, miss, cover = {}, {}, {}, {}, set(), [], {}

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
            bad(f"{cell} ({d}), job {x}: version {v!r}, oracle_diag {m['job'].get('oracle_diag')!r} (a v4.1a table needs "
                f"version {VERSION!r} with oracle_diag).")
            continue
        lab_of = {h["name"]: head_label(h) for h in m["heads"]}
        rix = {lab_of[h["name"]]: h.get("rng_index") for h in m["heads"] if lab_of[h["name"]] in ("ref", "hallA")}
        # the v4.1a fix moved hallA off the reference's random positions (and ordered its sets by the entrance index):
        # a hallA on them was written before the fix
        pre_fix = rix.get("hallA") is not None and rix.get("hallA") == rix.get("ref")
        if pre_fix:
            bad(f"{cell} ({d}), job {x}: hallA on the reference's random positions ({rix['ref']}): written before the "
                f"v4.1a fix (its sets in the response order); rerun the job with this code (the runner redoes it); "
                f"--allow_incomplete leaves hallA out of this job.")
        lm = {}
        for h in m["heads"]:
            lab = lab_of[h["name"]]
            if lab is None or (pre_fix and lab.replace(":M1", "") == "hallA"):
                continue
            if lab in lm.values():
                raise SystemExit(f"{mf}: two heads have the label {lab!r}")
            lm[h["name"]] = lab
            if lab.replace(":M1", "") in ("hall2", "hallA"):
                caps.setdefault(lab, set()).add(int(h.get("dl_cap", 0) or 0))
        labmaps[x] = lm
        files[x] = str(d / "raw" / f"{x}.csv.gz")
        taus[x] = str(m["job"].get("tau_source"))
        # every head of the meta file and the local learner (the restart baseline PS), at every batch of the pass
        cover[x] = ([str(m["job"]["local"])] if m["job"].get("local") else []) + [h["name"] for h in m["heads"]], m.get("T")
    if miss:
        bad(f"{cell} ({d}): {len(miss)} of {len(keys)} jobs not finished (meta, raw or retr file missing), e.g. {', '.join(miss[:3])}.")
    allhead = sorted(set(l for lm in labmaps.values() for l in lm.values()))
    for x, lm in labmaps.items():
        lack = [l for l in allhead if l not in lm.values()]
        if lack:
            bad(f"{cell}, job {x}: heads missing: {', '.join(lack)}.")
    if "ref" not in allhead:
        raise SystemExit(f"{cell} ({d}): no reference head (particle fused head with the response retrieval)")
    bad_tau = sorted({t for t in taus.values() if t not in TAUS[1:]})
    if bad_tau:
        raise SystemExit(f"{cell} ({d}): unknown tau source(s) {bad_tau}")
    for lab, s in caps.items():
        if len(s) > 1:
            raise SystemExit(f"{cell} ({d}): head {lab} with several dl_cap values {sorted(s)}")
    info = dict(cell=cell, dir=str(d), profile=man.get("profile"), code=code_version(str(d)), version=", ".join(sorted(vers)) or "unknown",
                jobs=len(keys), missing=len(miss), caps={k: min(v) for k, v in caps.items()})
    return keys, labmaps, files, taus, info, allhead, cover


def val(r) -> str:
    """mean [95% CI] (>= 2 seeds), the mean alone marked as one seed, or "no common seeds" (a pooled line without a seed
    in every cell)."""
    if int(r.n_seeds) == 0:
        return "no common seeds"
    if int(r.n_seeds) == 1:
        return f"{S4.fmt(r['mean'])} (1 seed, no interval)"
    return f"{S4.fmt(r['mean'])} [{S4.fmt(r.lo)}, {S4.fmt(r.hi)}]"


def identical(r) -> bool:
    """A difference that is 0 in every seed: mean 0 with the interval [0, 0], or mean 0 with one seed (no interval)."""
    return r["mean"] == 0 and (int(r.n_seeds) == 1 or (r.lo == 0 and r.hi == 0))


def sym(r) -> str:
    """Call of a difference by its interval: = identical (0 in every seed), < / > (interval below / above 0), ~ (contains
    0), "1 seed" (no interval); empty without a common seed (val says so)."""
    if int(r.n_seeds) == 0:
        return ""
    if identical(r):
        return "="
    if int(r.n_seeds) == 1 or not np.isfinite(r.lo):
        return "1 seed"
    return ">" if r.lo > 0 else ("<" if r.hi < 0 else "~")


def call(r) -> str:
    """Call of an answer line A - B (lower is better for theta_err and rmse_f)."""
    if int(r.n_seeds) == 0:
        return "no common seeds"
    if identical(r):
        return "identical (0 in every seed)"
    if int(r.n_seeds) == 1 or not np.isfinite(r.lo):
        return "1 seed, no interval"
    a, b = r["name"].split(" - ")
    if r.hi < 0:
        return f"{a} better"
    if r.lo > 0:
        return f"{b} better"
    return "too wide (interval contains 0)"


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
    notes, infos, tasks, expected, used, tau_of = [], [], [], {}, {}, {}
    for cell, d in cells.items():
        keys, labmaps, files, taus, info, allhead, cover = load_cell(cell, d, a.allow_incomplete, notes)
        infos.append(info)
        expected[cell] = allhead
        used[cell] = [k for k in keys if k in labmaps]
        for k in used[cell]:
            seed = int(k.split("_", 1)[0][1:])
            labs = ["PS"] + sorted(set(labmaps[k].values()))
            tau_of[(cell, k)] = taus[k]
            tasks.append((files[k], cell, k, seed, labmaps[k], pairs_for(labs), a.eps, a.allow_incomplete, info["caps"], cover[k]))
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
    for cell in used:
        used[cell] = [k for k in used[cell] if (cell, k) not in out_]
    parts = [p for p in parts if p[0] is not None]
    if not parts:
        raise SystemExit("no stream with complete raw rows")
    R = pd.concat([p[0] for p in parts], ignore_index=True)
    R["tau"] = [tau_of[(c, k)] for c, k in zip(R.cell, R.key)]
    C = pd.concat([p[1] for p in parts if len(p[1])], ignore_index=True) if any(len(p[1]) for p in parts) else pd.DataFrame()
    facts = pd.DataFrame([p[2] for p in parts])
    cl = list(cells)
    # pooled lines (several cells): per seed the mean over the cells, so only the seeds present in every cell enter them
    seeds_of = {c: sorted({int(s) for s in R.seed[R.cell == c]}) for c in cl}
    common = sorted(set.intersection(*(set(v) for v in seeds_of.values()))) if len(cl) > 1 else seeds_of[cl[0]]
    if len(cl) > 1 and not common:
        msg = ("no common seeds: " + "; ".join(f"{c}: {', '.join(map(str, v)) or 'none'}" for c, v in seeds_of.items()) +
               " (a pooled line is the per-seed mean over the cells: it needs seeds present in every cell).")
        if not a.allow_incomplete:
            raise SystemExit(msg + "  Stopped; --allow_incomplete makes the tables of the cells (pooled lines read "
                                   "\"no common seeds\").")
        notes.append(msg + "  The pooled lines read \"no common seeds\".")
    A = []
    for tau in TAUS:
        X = R if tau == "all" else R[R.tau == tau]
        X = X[X.kind.isin(["level", "diff"]) & X.metric.isin(METR) & X.subset.isin(SUBS)]
        if len(X):
            A.append(SO.aggregate(X.drop(columns="tau"), cl).assign(tau=tau))
    A = pd.concat(A, ignore_index=True)
    A.to_csv(od / "v41a_tables.csv", index=False)
    R.to_csv(od / "v41a_streams.csv.gz", index=False)
    seeds = sorted(R.seed.unique())
    pooled = [c for c in A.cell.unique() if str(c).startswith("pooled")]
    cols = cl + sorted(set(pooled), key=len)
    one = len(seeds) == 1
    caps = sorted({f"{k}: {v}" for i in infos for k, v in i["caps"].items()})
    head = ["# Version v4.1a (controls that replace more than the theta prior's source; no head reads the truth)", "",
            "Runs: " + "; ".join(f"{i['cell']}: {i['dir']} (profile {i['profile']}, version {i['version']}, code {i['code']}, "
                                 f"{i['jobs'] - i['missing']} of {i['jobs']} jobs)" for i in infos) + ".",
            f"Seeds: {', '.join(map(str, seeds))}" + ("  (1 seed: means only, no interval)." if one else
                                                      " (mean [95% t interval over the seeds])."),
            *([("Seeds per cell: " + "; ".join(f"{c}: {', '.join(map(str, v))}" for c, v in seeds_of.items()) +
                ".  Pooled lines: the seeds of every cell, " + (", ".join(map(str, common)) if common else "none (no common seeds)") +
                ".")] if len(cl) > 1 else []),
            "Discrepancy cap (dl_cap) of hall2 / hallA: " + (", ".join(caps) if caps else "none") +
            " (0 = every candidate; n = a uniform random subset of n candidates when there are more).", ""]
    if notes:
        head += ["NOTES (what --allow_incomplete let through: missing jobs, heads or columns, listed explicitly):", ""] + \
                [f"- {n}" for n in notes] + [""]
    else:
        head += ["Every job of every folder is finished, of version v4.1a with oracle_diag, every job of a cell has the same "
                 "heads, its raw rows cover every head and the local learner at every batch, and every stream has the "
                 "columns the tables read.", ""]
    head += ["Heads in each cell: " + "; ".join(f"{c}: {', '.join(['PS'] + v)}" for c, v in expected.items()) + ".", ""]
    head += ["Heads are named " + " ".join(__doc__.split("Heads are named", 1)[1].split("Metrics (row", 1)[0].split()), ""]

    def table(kind, met, sub, tau, names):
        X = A[(A.kind == kind) & (A.metric == met) & (A.subset == sub) & (A.tau == tau)]
        if not len(X):
            return []
        lines = [f"### {met}, subset {sub}, tau source {tau}", ""] + S4.md_head(["A - B" if kind == "diff" else "head"] + cols + ["n seeds"])
        for nm in names:
            g = X[X.name == nm]
            if not len(g):
                continue
            vals = []
            for c in cols:
                r = g[g.cell == c]
                vals.append("" if not len(r) else (val(r.iloc[0]) + (f" {sym(r.iloc[0])}" if kind == "diff" else "")))
            lines.append(f"| {esc(nm)} | " + " | ".join(esc(v) for v in vals) + f" | {int(g.n_seeds.max())} |")
        return lines + [""]
    levels = sorted(A[A.kind == "level"].name.unique(), key=lambda s: (s.endswith(":M1"), s))
    out = list(head) + ["## Streams (search steps: ref's search steps with candidates)", "",
                        *S4.md_head(["cell", "streams", "segments (mean)", "revisits (mean)", "search steps (mean)"])]
    for cell, g in facts.groupby("cell", sort=False):
        out.append(f"| {esc(cell)} | {len(g)} | {g.segments.mean():.1f} | {g.revisits.mean():.1f} | {g.search_steps.mean():.1f} |")
    out += ["", "## Levels: " + ("mean (1 seed, no interval)" if one else "mean [95% t interval over the seeds]") +
            "; columns = cells, pooled = per seed the mean over the cells", ""]
    for tau in TAUS:
        for met in METR:
            for sub in SUBS:
                out += table("level", met, sub, tau, levels)
    (od / "levels.md").write_text("\n".join(out), encoding="utf-8")
    names = [p[0] for p in pairs_for(set(A.name) | {"PS"})]
    out = list(head) + ["## Paired differences A - B: " + ("mean (1 seed, no interval)" if one else "mean [95% t interval over "
                        "the seeds]") + "; = identical (0 in every seed), < / > the interval excludes 0 (A lower / higher), ~ "
                        "the interval contains 0, \"1 seed\" no interval.  Lower is better for theta_err and rmse_f, higher "
                        "for ls_joint; th_cov90 and cov90 against their nominal 0.9.", ""]
    for tau in TAUS:
        for met in METR:
            for sub in SUBS:
                out += table("diff", met, sub, tau, names)
    (od / "differences.md").write_text("\n".join(out), encoding="utf-8")
    # ---- answers: the decisive pairs, pooled over the cells (or the one cell) and over the tau sources
    pc = max(pooled, key=lambda s: (s.count("+"), s)) if pooled else cl[0]
    arows = []
    for sfx in ("", ":M1"):
        for q, nm in ANSWERS:
            a_, b_ = nm.split(" - ")
            name = f"{a_}{sfx} - {b_}{sfx}"
            for met, sub in ANSWER_CELLS:
                X = A[(A.kind == "diff") & (A.name == name) & (A.metric == met) & (A.subset == sub) & (A.tau == "all") & (A.cell == pc)]
                if not len(X):
                    continue
                r = X.iloc[0]
                arows.append(dict(question=q, pair=name, metric=met, subset=sub, cell=pc, mean=r["mean"], lo=r.lo, hi=r.hi,
                                  n_seeds=int(r.n_seeds), value=val(r), call=call(r)))
    Ans = pd.DataFrame(arows)
    Ans.to_csv(od / "answers.csv", index=False)
    out = list(head) + [f"## Answers (cell {pc}, tau sources pooled; lower is better in both metrics; call by the interval)", ""] + \
        S4.md_head(["question", "A - B", "metric", "subset", "value", "call"])
    for _, r in Ans.iterrows():
        out.append(f"| {esc(r.question)} | {esc(r.pair)} | {r.metric} | {r.subset} | {esc(r.value)} | {esc(r.call)} |")
    out.append("")
    (od / "answers.md").write_text("\n".join(out), encoding="utf-8")
    # ---- checks
    out = list(head) + ["## Checks (every stream; max |difference| or count of violations; expected 0 for the hard heads and "
                        "the counts; M1 heads on identical rows are not 0 in general)", ""]
    if len(C):
        C.to_csv(od / "checks.csv", index=False)
        G = C.groupby(["check", "pair", "metric", "cell"], sort=False).agg(n=("n", "sum"), max_abs=("max_abs", "max"),
                                                                           streams=("key", "nunique")).reset_index()
        out += S4.md_head(["check", "head / pair", "metric", "cell", "rows or steps", "streams", "max"])
        for _, r in G.iterrows():
            out.append(f"| {esc(r.check)} | {esc(r.pair)} | {esc(r.metric)} | {esc(r.cell)} | {r.n} | {r.streams} | {r.max_abs:.3g} |")
        bad = G[((G.check != "identical rows") | ~G.pair.astype(str).str.contains(":M1")) & (G.max_abs > 0)]
        out += ["", "Hard heads and counts: " + ("all 0." if not len(bad) else f"{len(bad)} line(s) not 0 (see above)."), ""]
    (od / "checks.md").write_text("\n".join(out), encoding="utf-8")
    # ---- runtime (the jobs the tables use)
    out = list(head) + ["## Runtime per stream (seconds, mean over the streams of the cell that the tables use): wall, local "
                        "learner, and per head head_step + head_forecast", ""]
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
        hc = [c for c in T.columns if c not in ("cell", "wall", "local")]
        out += S4.md_head(["cell", "streams", "wall", "local"] + hc)
        for cell, g in T.groupby("cell", sort=False):
            out.append(f"| {esc(cell)} | {len(g)} | {g.wall.mean():.0f} | {g.local.mean():.0f} | " +
                       " | ".join(f"{g[c].mean():.1f}" if g[c].notna().any() else "" for c in hc) + " |")
    (od / "runtime.md").write_text("\n".join(out), encoding="utf-8")
    print("->", od)


if __name__ == "__main__":
    main()
