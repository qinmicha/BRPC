"""Summary of the v4.4 screen (workdoc section "v4.4 screen"; docs/notes/recall_versions.md).

Input: one or more folders of JSONs written by calib.recall.quick_theta_screen with --v44 --steps (the launcher
figs/recall/logs/s02_v44_run.sh writes one JSON per job and seed, named <condition>__<variant>__s<seed>.json; a JSON
may also hold several seeds, never a --grid).  Run from the repository root:

    python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/batch1
    python -m calib.recall.summarize_v44 --dir figs/recall/s02/v4.4/batch2_noise --seeds 1020 1021 1022 \
        --ref cov-len:4/floor --out figs/recall/s02/v4.4/batch2_noise/summary

Writes <out>/tables.md, <out>/summary.csv and <out>/seeds.csv (per-seed MAE and match rate of every condition,
variant, source and split; out: default <first dir>/summary).  --compare A:B (repeatable) adds paired differences
between two conditions run on the same streams (e.g. H_n0.1_sigtrue:H_n0.1_sig0.2, the method told the true noise
against 0.2): for every variant both have, A - B per seed for every source and split, mean, t interval, p, Holm over
the variants within (A:B, source, split).  The two sides must be the same streams: for every variant and seed both
have, the queries (phase, t, n, theta*) agree exactly, else the summary stops; stream options that differ while the
queries agree (e.g. the noise level: same theta path and noise draws, other observations) are named in the table.

Jobs check.  The launcher copies the jobs file to <dir>/jobs.txt and logs ALLDONE whatever the return codes; every
job x expected seed of that file must have its JSON <job>__s<seed>.json in the folders (a .json.part is a run in
progress), else the summary stops and names the missing ones (with --allow_missing: listed in tables.md and on
stdout).  --jobs FILE ... checks the given jobs files against all folders instead of each folder's jobs.txt.

Grouping.  Condition = the file-name prefix before the first "__" (the launcher's job name); variant = "<kappa>/<s2>"
of the run's config (kappa label of the screen, s2 = the fuser's likelihood scale mode).  Every run of the summary
(every seed, variant and condition, all folders) must have the same gate, oracle gate, v4.2 path, particles, horizon,
phases, sources and tuned settings (file and values; sigma_eps aside), else the summary stops and names the difference
(e.g. a leftover smoke JSON with 32 particles); every run of one condition must moreover have the same stream options,
design, sigma_eps, mean-curve sigma and noise sd (all but kappa and s2); the same (condition, variant, seed) twice also
stops it.  Expected seeds: --seeds (default: every seed found); a (condition, variant) without one of them
stops the summary unless --allow_missing (then every comparison uses the seeds both sides have, and every table cell
with fewer seeds than expected says how many entered, e.g. "(2/3 seeds)").

Metrics (theta error |estimate - theta*_t| of a query, the screen's queries n = 1..horizon of every segment with
candidates; a source that does not fire keeps the local estimate, as in the screen; local = flat):
  MAE level: per seed first (the queries of the seed's streams, both phases pooled), then the mean over seeds and the
    95% t interval of the per-seed MAEs (between seeds, not paired: it carries the seed-to-seed spread).
  differences (paired): per seed first, then the mean, the t interval of the per-seed differences and the two-sided
    one-sample t-test p value (p = 1 when every seed's difference is 0; none with fewer than 2 seeds).
  sources: distance (the method), all (all history), flat (= local, no history).
  differences: distance - flat and all - flat; every variant - the reference variant of the condition (--ref: the first
    of the listed variants that the condition has; default 4/floor, then cov-len:4/floor), for every source, on the same
    seeds.
  splits: all queries, first visits, revisits, short-lag and long-lag revisits (cycle streams: visit kind of the
    segment), n = 1, 2, 3 (all visit types).  Conditions without any revisit query (no_reuse, trend): also "sim" (a
    truly similar window exists: dtrue_all <= 0.45, the true-curve distance of the nearest aligned history window) and
    "nosim" (dtrue_all > 0.45).  Cycle conditions: also short_late / long_late (short- / long-lag revisits in the
    super-cycles after the first, seg >= G P R: the short-lag visits of the first super-cycle have little history), and
    a table of short - long per seed (paired by seed, not by query) on all super-cycles and after the first.
  match rate: share of queries where the grid rule retains an entrance (the method borrows).
  false matches: on first visits (in streams without recurrence: every query) the share matched, the error of
    distance and of local on the matched queries, their difference, and the true-curve window distance of the top
    retained entrance (dtrue_top); n_queries of the share = first-visit queries, of the others = matched first visits.
  n_queries in summary.csv: the queries the row's numbers come from (variant - reference and --compare: the queries of
    the variant's seeds paired with the other side).
  Holm adjustment within a family of tests over the variants: (condition, split) for distance - flat and for all - flat;
    (condition, source, split) for variant - reference; (condition, source, restriction) for short - long; (A:B, source,
    split) for --compare.  A test whose per-seed values are all exactly 0 leaves its family ("zero"); tests with
    bit-identical per-query inputs (the error vectors that enter them, on the same seeds) count once: the first in the
    variant order (the reference first, then file order) stays, the others get its adjusted p and the note "identical
    to <variant>".  Every table states its family sizes m; summary.csv has them in holm_m and the notes in holm_note.
    Variants whose per-query results are bit-identical in every source are also listed per condition.
  s_t^2 / noise variance: per (condition, variant) and batch size, the share below 0.25 (all batches of all streams of
    the expected seeds) and the mean over streams of the median; guard hits summed; also the alpha of the cov-* rules
    on full and partial windows (the streams of the expected seeds).
Numbers are printed with 4 decimals.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

SOURCES = ("distance", "all", "flat")
SPLITS = ("all", "first", "rev", "short", "long", "n1", "n2", "n3")
SIM_SPLITS = ("sim", "nosim")                 # conditions without revisits
LATE_SPLITS = ("short_late", "long_late")     # cycle conditions
ALL_SPLITS = SPLITS + SIM_SPLITS + LATE_SPLITS
DSIM = 0.45                                   # a truly similar window: dtrue_all <= DSIM (the no_reuse distance)
REF_DEFAULT = ("4/floor", "cov-len:4/floor")
LOW = 0.25


# ------------------------------------------------------------------------------------------------------------- loading
def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v44: {msg}")


RUN_KEYS = ("gate", "oracle_gate", "v42", "particles", "horizon", "phases", "priors")


def _tuned(settings: dict) -> dict:
    """The tuned settings of a run (all but sigma_eps and fp_sigma, its value in the mean-curve
    fit, set per condition), the tuned file as a posix path."""
    s = {k: settings.get(k) for k in sorted(settings) if k not in ("sigma_eps", "fp_sigma")}
    if s.get("tuned") is not None:
        s["tuned"] = Path(str(s["tuned"])).as_posix()
    return s


def run_key(conf: dict, settings: dict) -> dict:
    """What every run of a summary must share, across seeds, variants and conditions: gate, oracle gate, v4.2 path,
    particles, horizon, phases, sources and the tuned settings (file and values)."""
    return dict({k: conf.get(k) for k in RUN_KEYS}, settings=_tuned(settings))


def cond_key(conf: dict, settings: dict) -> str:
    """Everything of a run's configuration that must agree within a condition (all but kappa, s2 and the seeds)."""
    v = dict(conf.get("v44") or {})
    v.pop("s2", None)
    v.pop("kappa_kind", None)
    c = {k: conf.get(k) for k in ("cfg", "design") + RUN_KEYS}
    return json.dumps(dict(c, v44=v, settings=_tuned(settings), sigma_eps=settings.get("sigma_eps"),
                           fp_sigma=settings.get("fp_sigma")), sort_keys=True)


def stream_ident(streams: list) -> str:
    """Hash of the queries of a seed's streams: phase, then (t, n, theta*) of every query, in file order."""
    h = hashlib.sha1()
    for st in streams:
        h.update(f"|{st['phase']}|".encode())
        h.update(json.dumps([(q["t"], q["n"], q["theta_star"]) for q in st["steps"]]).encode())
    return h.hexdigest()


def load(dirs: List[str]) -> List[dict]:
    """One record per JSON; the query records are reduced to error arrays and masks (seed_data), the streams to the
    s_t^2 report and the alphas."""
    runs = []
    for d in dirs:
        files = sorted(Path(d).glob("*.json"))
        if not files:
            _fail(f"no JSON in {d}")
        for p in files:
            js = json.loads(p.read_text(encoding="utf-8"))
            if js.get("version") != "v4.4 screen":
                _fail(f"{p}: version {js.get('version')!r}, need a v4.4 screen JSON (--v44)")
            if "grid" in js:
                _fail(f"{p}: a --grid file; run one variant per file")
            conf = js["config"]
            if not js["streams"] or any("steps" not in st or not st["steps"] for st in js["streams"]):
                _fail(f"{p}: no query records (run with --steps)")
            if "seg" not in js["streams"][0]["steps"][0]:
                _fail(f"{p}: query records without the v4.4 fields")
            name = p.stem
            cond = name.split("__")[0] if "__" in name else "run"
            var = f"{conf.get('kappa')}/{conf['v44']['s2']}"
            per: Dict[int, list] = {}
            for st in js["streams"]:
                per.setdefault(int(st["seed"]), []).append(st)
            seeds = {}
            for s, sts in per.items():
                cyc = [st["v44"]["facts"].get("cycle") for st in sts if (st.get("v44") or {}).get("facts")]
                cyc = [c for c in cyc if c]
                sc = int(cyc[0]["P"]) * int(cyc[0]["R"]) * int(cyc[0]["G"]) if cyc else None
                steps = [q for st in sts for q in st["steps"]]
                seeds[s] = dict(data=seed_data(steps, sc), ident=stream_ident(sts),
                                streams=[dict(seed=int(st["seed"]), v44=st["v44"], alpha=st.get("alpha")) for st in sts])
            runs.append(dict(path=str(p), cond=cond, var=var, key=cond_key(conf, js["settings"]), seeds=seeds,
                             run=run_key(conf, js["settings"]),
                             opts=dict(cfg=conf.get("cfg"), noise_sd=conf["v44"].get("noise_sd"))))
    return runs


def check_runs(runs: List[dict]) -> None:
    """Every run (seed, variant, condition) must share run_key, else stop and name the first difference (e.g. a
    leftover smoke JSON with 32 particles)."""
    if not runs:
        return
    r0 = runs[0]
    for r in runs[1:]:
        if r["run"] != r0["run"]:
            a, b = r0["run"], r["run"]
            diff = [f"{k}: {a.get(k)!r} vs {b.get(k)!r}" for k in RUN_KEYS if a.get(k) != b.get(k)]
            diff += [f"settings {k}: {a['settings'].get(k)!r} vs {b['settings'].get(k)!r}"
                     for k in sorted(set(a["settings"]) | set(b["settings"]))
                     if a["settings"].get(k) != b["settings"].get(k)]
            _fail(f"run settings differ between {r0['path']} and {r['path']} ({'; '.join(diff)}); every run of a "
                  f"summary must have the same gate, particles, horizon, phases, sources and tuned settings")


def read_jobs(path: Path) -> List[str]:
    """Job names of a launcher jobs file (lines "name|options"; blank lines and lines starting with # skipped)."""
    names = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            names.append(ln.split("|", 1)[0].strip())
    return names


def jobs_check(checks: List[tuple], seeds: List[int]) -> dict:
    """checks = [(jobs file, [folders])]: every job x seed must have <job>__s<seed>.json in one of the folders."""
    out = dict(files=[], n_expected=0, missing=[], running=[])
    for jf, dirs in checks:
        jobs = read_jobs(Path(jf))
        have = {p.name for d in dirs for p in Path(d).glob("*.json")}
        part = {p.name for d in dirs for p in Path(d).glob("*.json.part")}
        out["files"].append(f"{jf} ({len(jobs)} jobs)")
        for j in jobs:
            for s in seeds:
                fn = f"{j}__s{s}.json"
                out["n_expected"] += 1
                if fn not in have:
                    out["missing"].append(fn)
                    if fn + ".part" in part:
                        out["running"].append(fn)
    return out


# ------------------------------------------------------------------------------------------------------------- metrics
def split_mask(steps: list, split: str, sc: Optional[int] = None) -> np.ndarray:
    """Queries of a split; sc = super-cycle length in segments (cycle streams) for short_late / long_late."""
    if split == "all":
        return np.ones(len(steps), bool)
    if split in ("first", "rev"):
        return np.array([s["visit"] == split for s in steps], bool)
    if split in ("short", "long"):
        return np.array([s.get("vkind") == split for s in steps], bool)
    if split in SIM_SPLITS:
        d = np.array([np.nan if s.get("dtrue_all") is None else s["dtrue_all"] for s in steps], float)
        ok = np.isfinite(d)
        return ok & (d <= DSIM) if split == "sim" else ok & (d > DSIM)
    if split in LATE_SPLITS:
        if sc is None:
            return np.zeros(len(steps), bool)
        k = split.split("_")[0]
        return np.array([s.get("vkind") == k and s["seg"] >= sc for s in steps], bool)
    n = int(split[1:])
    return np.array([s["n"] == n for s in steps], bool)


def errors(steps: list, src: str) -> np.ndarray:
    loc = np.array([s["err_local"] for s in steps], float)
    if src == "flat":
        return loc
    f = np.array([bool(s[src]["fired"]) for s in steps], bool)
    e = np.array([np.nan if s[src]["err"] is None else s[src]["err"] for s in steps], float)
    return np.where(f, e, loc)


def seed_data(steps: list, sc: Optional[int] = None) -> dict:
    """block: per split the number of queries, match rate, MAE of every source; false-match numbers on first visits.
    raw: the per-query error arrays, matched flags and split masks (for the identity of tests)."""
    out = {}
    E = {src: errors(steps, src) for src in SOURCES}
    matched = np.array([bool(s["matched"]) for s in steps], bool)
    masks = {sp: split_mask(steps, sp, sc) for sp in ALL_SPLITS}
    for sp in ALL_SPLITS:
        m = masks[sp]
        out[sp] = dict(n=int(m.sum()), match=float(matched[m].mean()) if m.any() else math.nan,
                       mae={src: float(E[src][m].mean()) if m.any() else math.nan for src in SOURCES})
    first = masks["first"]
    fm = first & matched
    dt = np.array([np.nan if s.get("dtrue_top") is None else s["dtrue_top"] for s in steps], float)
    out["false"] = dict(n_first=int(first.sum()), n_matched=int(fm.sum()),
                        share=float(fm.sum() / max(first.sum(), 1)),
                        err_dist=float(E["distance"][fm].mean()) if fm.any() else math.nan,
                        err_local=float(E["flat"][fm].mean()) if fm.any() else math.nan,
                        dtrue_top=float(np.nanmean(dt[fm])) if fm.any() else math.nan)
    out["false"]["diff"] = out["false"]["err_dist"] - out["false"]["err_local"]
    return dict(block=out, raw=dict(E=E, matched=matched, masks=masks, sc=sc))


def seed_block(steps: list, sc: Optional[int] = None) -> dict:
    return seed_data(steps, sc)["block"]


def stat(vals: Dict[int, float]) -> dict:
    """mean, 95% t interval, two-sided t-test p (against 0), seeds, zero (every value exactly 0)."""
    x = np.array([v for v in vals.values() if v is not None and math.isfinite(v)], float)
    out = dict(mean=float(x.mean()) if x.size else math.nan, lo=math.nan, hi=math.nan, p=math.nan, n=int(x.size),
               zero=bool(x.size and np.all(x == 0.0)))
    if x.size >= 2:
        from scipy.stats import t as tdist
        sd = float(x.std(ddof=1))
        if sd == 0.0:
            out.update(lo=out["mean"], hi=out["mean"], p=1.0 if out["mean"] == 0.0 else 0.0)
        else:
            se = sd / math.sqrt(x.size)
            h = float(tdist.ppf(0.975, x.size - 1)) * se
            out.update(lo=out["mean"] - h, hi=out["mean"] + h,
                       p=float(2.0 * tdist.sf(abs(out["mean"]) / se, x.size - 1)))
    return out


def holm(ps: List[float]) -> List[float]:
    """Holm step-down adjusted p values (nan stays nan; the family = the finite ones)."""
    idx = [i for i, p in enumerate(ps) if p is not None and math.isfinite(p)]
    out = [math.nan] * len(ps)
    order = sorted(idx, key=lambda i: ps[i])
    m, run = len(order), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i]))
        out[i] = run
    return out


def family(names: List[str], stats: Dict[str, dict], keys: Dict[str, str]) -> tuple:
    """Holm within a family of tests (one per name, in order).  A test whose per-seed values are all exactly 0 leaves
    the family (note "zero"); tests with the same key (bit-identical inputs) count once: the first stays, the others
    get its adjusted p and the note "identical to <first>".  Returns ({name: (p_holm, note)}, m, text)."""
    rep: Dict[str, str] = {}
    of: Dict[str, str] = {}
    members = []
    for n in names:
        if stats[n].get("zero"):
            continue
        if keys[n] in rep:
            of[n] = rep[keys[n]]
            continue
        rep[keys[n]] = n
        members.append(n)
    ph = dict(zip(members, holm([stats[n]["p"] for n in members])))
    m = sum(1 for n in members if math.isfinite(stats[n]["p"]))
    res = {}
    for n in names:
        if n in ph:
            res[n] = (ph[n], "")
        elif n in of:
            res[n] = (ph[of[n]], f"identical to {of[n]}")
        else:
            res[n] = (math.nan, "zero")
    idt = [f"{n} identical to {of[n]}" for n in names if n in of]
    zr = [n for n in names if res[n][1] == "zero"]
    text = f"m = {m}" + (f"; {'; '.join(idt)}" if idt else "") + (f"; zero (left out): {', '.join(zr)}" if zr else "")
    return res, m, text


def qkey(v: dict, srcs: tuple, sp: str, seeds) -> str:
    """Key of the per-query error vectors of the sources srcs in split sp on the given seeds (bit-exact)."""
    h = hashlib.sha1()
    for s in sorted(seeds):
        r = v["raw"][s]
        m = r["masks"][sp]
        h.update(f"|{s}|{sp}|".encode())
        for src in srcs:
            h.update(src.encode())
            h.update(np.ascontiguousarray(r["E"][src][m]).tobytes())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------- summary
def build(runs: List[dict], seeds_exp: Optional[List[int]], allow_missing: bool, refs: List[str]) -> dict:
    check_runs(runs)
    conds: Dict[str, dict] = {}
    for r in runs:
        c = conds.setdefault(r["cond"], dict(key=r["key"], first=r["path"], opts=r["opts"], vars={}))
        if c["key"] != r["key"]:
            _fail(f"condition {r['cond']!r}: {r['path']} has another configuration than {c['first']} (apart from kappa "
                  f"and s2); give the runs other condition names")
        v = c["vars"].setdefault(r["var"], dict(seeds={}, raw={}, ident={}, streams=[]))
        for s, sd in r["seeds"].items():
            if s in v["seeds"]:
                _fail(f"condition {r['cond']!r}, variant {r['var']!r}, seed {s} twice ({r['path']})")
            v["seeds"][s] = sd["data"]["block"]
            v["raw"][s] = sd["data"]["raw"]
            v["ident"][s] = sd["ident"]
            v["streams"].extend(sd["streams"])
    found = sorted({s for c in conds.values() for v in c["vars"].values() for s in v["seeds"]})
    exp = sorted(seeds_exp) if seeds_exp else found
    missing = []
    for cn, c in conds.items():
        for vn, v in c["vars"].items():
            miss = [s for s in exp if s not in v["seeds"]]
            extra = [s for s in v["seeds"] if s not in exp]
            if miss:
                missing.append(f"{cn} {vn}: missing seeds {miss}")
            for s in extra:              # seeds outside the expected list are left out
                for k in ("seeds", "raw", "ident"):
                    v[k].pop(s)
            v["streams"] = [st for st in v["streams"] if st["seed"] in v["seeds"]]
    if missing and not allow_missing:
        _fail("missing seeds (rerun the launcher, or --allow_missing):\n  " + "\n  ".join(missing))
    for cn, c in conds.items():
        c["ref"] = next((rv for rv in refs if rv in c["vars"]), None)
        raws = [r for v in c["vars"].values() for r in v["raw"].values()]
        c["norec"] = bool(raws) and not any(r["masks"]["rev"].any() for r in raws)
        scs = sorted({r["sc"] for r in raws if r["sc"] is not None})
        c["sc"] = scs[0] if scs else None
        c["splits"] = SPLITS + (SIM_SPLITS if c["norec"] else ()) + (LATE_SPLITS if c["sc"] else ())
    return dict(conds=conds, seeds=exp, missing=missing, jobs=None)


def var_order(c: dict) -> List[str]:
    """Variants of a condition: the reference first, then the others in file order (the first of identical tests
    stays in its Holm family)."""
    return ([c["ref"]] if c["ref"] else []) + [v for v in c["vars"] if v != c["ref"]]


def _fmt(nexp: int):
    def f4(v):
        return "-" if v is None or not math.isfinite(v) else f"{v:.4f}"

    def few(s):
        return f" ({s['n']}/{nexp} seeds)" if s["n"] < nexp else ""

    def ci(s):
        return (f"{f4(s['mean'])} [{f4(s['lo'])}, {f4(s['hi'])}]" if math.isfinite(s["lo"]) else f4(s["mean"])) + few(s)

    def pc(r):
        p, note = r
        if note == "zero":
            return "zero (left out)"
        return f4(p) + (f" ({note})" if note else "")

    return f4, few, ci, pc


def _row(cond, var, src, split, metric, s, res=(math.nan, ""), m=None, ref="", nq=None):
    return dict(condition=cond, variant=var, kappa=var.rsplit("/", 1)[0], s2=var.rsplit("/", 1)[1], source=src,
                split=split, metric=metric, mean=s["mean"], lo=s["lo"], hi=s["hi"], p=s.get("p", math.nan),
                p_holm=res[0], holm_m=m, holm_note=res[1], n_seeds=s["n"], n_queries=nq, ref=ref)


def tables(B: dict) -> tuple:
    """Rows of the CSV and the lines of tables.md."""
    rows, md = [], []
    conds = B["conds"]
    nexp = len(B["seeds"])
    f4, few, ci, pc = _fmt(nexp)
    md.append("# v4.4 screen summary\n")
    md.append(f"Seeds: {B['seeds']}." + (" MISSING (comparisons on the seeds both sides have; cells with fewer seeds say "
                                         "how many entered): " + "; ".join(B["missing"]) if B["missing"] else ""))
    J = B.get("jobs")
    if J:
        md.append(f"\nJobs check: {', '.join(J['files'])} x {nexp} seeds = {J['n_expected']} JSONs expected; "
                  + (f"MISSING {len(J['missing'])}: {', '.join(J['missing'])}"
                     + (f" (in progress, .part: {', '.join(J['running'])})" if J["running"] else "")
                     if J["missing"] else "all present") + ".")
    md.append("\nMAE = mean theta error per seed, then mean over seeds [95% t interval of the per-seed MAEs: between "
              "seeds, not paired].  Differences (paired) per seed, then mean [t interval of the per-seed differences] and "
              "Holm-adjusted p.  Holm families over the variants: (condition, split) for distance - flat and for all - "
              "flat; (condition, source, split) for variant - reference; m = family size; a test whose per-seed values "
              "are all exactly 0 leaves its family (zero); tests with bit-identical per-query inputs count once "
              "(identical to X: X's adjusted p).  A source that does not fire keeps the local estimate.  local = flat.\n")

    for cn, c in conds.items():
        vars_ = var_order(c)
        ref = c["ref"]
        V = c["vars"]
        md.append(f"\n## {cn}\n")
        md.append(f"Variants: {', '.join(vars_)}; reference: {ref or 'none of ' + '/'.join(REF_DEFAULT)}.")
        # variants with bit-identical per-query results in every source (same seeds)
        full = {vn: (tuple(sorted(V[vn]["seeds"])), qkey(V[vn], SOURCES, "all", V[vn]["seeds"])) for vn in vars_}
        same, seen = [], {}
        for vn in vars_:
            if full[vn] in seen:
                same.append(f"{vn} identical to {seen[full[vn]]}")
            else:
                seen[full[vn]] = vn
        md.append("Variants with bit-identical per-query results (every source, every seed): "
                  + ("; ".join(same) if same else "none") + ".")
        if c["norec"]:
            md.append(f"No revisit query (no_reuse / trend): splits sim (a truly similar window exists, dtrue_all <= "
                      f"{DSIM}) and nosim (dtrue_all > {DSIM}) below.")
        if c["sc"]:
            md.append(f"Cycle: super-cycle of {c['sc']} segments; short_late / long_late = short- / long-lag revisits in "
                      f"the super-cycles after the first (seg >= {c['sc']}); short - long table below.")
        md.append("")
        # ---- per split: MAE, distance - flat, all - flat, variant - reference
        for sp in c["splits"]:
            nq = {vn: sum(sb[sp]["n"] for sb in V[vn]["seeds"].values()) for vn in vars_}
            if not any(nq.values()):
                continue
            mae = {vn: {src: stat({s: sb[sp]["mae"][src] for s, sb in V[vn]["seeds"].items()}) for src in SOURCES}
                   for vn in vars_}
            match = {vn: stat({s: sb[sp]["match"] for s, sb in V[vn]["seeds"].items()}) for vn in vars_}
            fam = {}
            dfl = {}
            for dsrc in ("distance", "all"):
                dfl[dsrc] = {vn: stat({s: sb[sp]["mae"][dsrc] - sb[sp]["mae"]["flat"] for s, sb in V[vn]["seeds"].items()})
                             for vn in vars_}
                keys = {vn: qkey(V[vn], (dsrc, "flat"), sp, V[vn]["seeds"]) for vn in vars_}
                fam[dsrc] = family(vars_, dfl[dsrc], keys)
            dref, href, nqp = {}, {}, {}
            others = [vn for vn in vars_ if vn != ref]
            if ref is not None:
                R = V[ref]["seeds"]
                for vn in others:              # queries of the seeds paired with the reference
                    nqp[vn] = sum(sb[sp]["n"] for s, sb in V[vn]["seeds"].items() if s in R)
                for src in SOURCES:
                    keys = {}
                    for vn in others:
                        Vs = V[vn]["seeds"]
                        common = [s for s in Vs if s in R]
                        dref[(vn, src)] = stat({s: Vs[s][sp]["mae"][src] - R[s][sp]["mae"][src] for s in common})
                        keys[vn] = qkey(V[vn], (src,), sp, common)
                    href[src] = family(others, {vn: dref[(vn, src)] for vn in others}, keys)
            md.append(f"\n### {cn}: split {sp}\n")
            md.append("| variant | queries | match | MAE distance | MAE all | MAE flat | distance - flat | p Holm | "
                      "all - flat | p Holm |"
                      + (f" distance - ref ({ref}) | p Holm | flat - ref | p Holm |" if ref else ""))
            md.append("|---|---|---|---|---|---|---|---|---|---|" + ("---|---|---|---|" if ref else ""))
            for vn in vars_:
                line = (f"| {vn} | {nq[vn]} | {f4(match[vn]['mean'])}{few(match[vn])} | {ci(mae[vn]['distance'])} | "
                        f"{ci(mae[vn]['all'])} | {ci(mae[vn]['flat'])} | {ci(dfl['distance'][vn])} | "
                        f"{pc(fam['distance'][0][vn])} | {ci(dfl['all'][vn])} | {pc(fam['all'][0][vn])} |")
                if ref:
                    if vn == ref:
                        line += " (reference) | | | |"
                    else:
                        line += (f" {ci(dref[(vn, 'distance')])} | {pc(href['distance'][0][vn])} | "
                                 f"{ci(dref[(vn, 'flat')])} | {pc(href['flat'][0][vn])} |")
                md.append(line)
                for src in SOURCES:
                    rows.append(_row(cn, vn, src, sp, "mae", mae[vn][src], nq=nq[vn]))
                rows.append(_row(cn, vn, "distance", sp, "match", match[vn], nq=nq[vn]))
                for dsrc in ("distance", "all"):
                    rows.append(_row(cn, vn, f"{dsrc}-flat", sp, "diff_flat", dfl[dsrc][vn], fam[dsrc][0][vn],
                                     fam[dsrc][1], nq=nq[vn]))
                if ref and vn != ref:
                    for src in SOURCES:
                        rows.append(_row(cn, vn, src, sp, "diff_ref", dref[(vn, src)], href[src][0][vn], href[src][1],
                                         ref=ref, nq=nqp[vn]))
            if ref and others:
                md.append(f"\nall - ref: " + "; ".join(f"{vn} {ci(dref[(vn, 'all')])} (Holm {pc(href['all'][0][vn])})"
                                                      for vn in others))
            md.append(f"\nHolm families (split {sp}): distance - flat {fam['distance'][2]}. all - flat {fam['all'][2]}."
                      + ("".join(f" {src} - ref {href[src][2]}." for src in SOURCES) if ref and others else ""))
        # ---- cycle: short - long per seed, all super-cycles and after the first
        if c["sc"]:
            md.append(f"\n### {cn}: short-lag - long-lag revisits (per seed MAE short - MAE long, then mean [t interval], "
                      f"Holm over the variants within source and restriction)\n")
            md.append("| variant | restriction | short queries | long queries | distance | p Holm | all | p Holm | flat | "
                      "p Holm |")
            md.append("|---|---|---|---|---|---|---|---|---|---|")
            fams = []
            for label, a_, b_ in (("all super-cycles", "short", "long"),
                                  (f"after the first (seg >= {c['sc']})", "short_late", "long_late")):
                st_, res = {}, {}
                for src in SOURCES:
                    st_[src] = {vn: stat({s: sb[a_]["mae"][src] - sb[b_]["mae"][src] for s, sb in V[vn]["seeds"].items()})
                                for vn in vars_}
                    keys = {vn: qkey(V[vn], (src,), a_, V[vn]["seeds"]) + qkey(V[vn], (src,), b_, V[vn]["seeds"])
                            for vn in vars_}
                    res[src] = family(vars_, st_[src], keys)
                    fams.append(f"{label}, {src}: {res[src][2]}")
                for vn in vars_:
                    na = sum(sb[a_]["n"] for sb in V[vn]["seeds"].values())
                    nb = sum(sb[b_]["n"] for sb in V[vn]["seeds"].values())
                    md.append(f"| {vn} | {label} | {na} | {nb} | "
                              + " | ".join(f"{ci(st_[src][vn])} | {pc(res[src][0][vn])}" for src in SOURCES) + " |")
                    for src in SOURCES:
                        rows.append(_row(cn, vn, src, f"{a_}-{b_}", "diff_short_long", st_[src][vn], res[src][0][vn],
                                         res[src][1], nq=na + nb))
            md.append("\nHolm families: " + ". ".join(fams) + ".")
        # ---- false matches (first visits)
        md.append(f"\n### {cn}: matches at first visits (false matches; every query when the stream has no revisit)\n")
        md.append("| variant | first-visit queries | matched | share matched | err distance (matched) | err local "
                  "(matched) | distance - local (matched) | dtrue_top (matched) |")
        md.append("|---|---|---|---|---|---|---|---|")
        for vn in vars_:
            S_ = V[vn]["seeds"]
            st_ = {k: stat({s: sb["false"][k] for s, sb in S_.items()}) for k in ("share", "err_dist", "err_local",
                                                                                   "diff", "dtrue_top")}
            nf = sum(sb["false"]["n_first"] for sb in S_.values())
            nm = sum(sb["false"]["n_matched"] for sb in S_.values())
            md.append(f"| {vn} | {nf} | {nm} | {ci(st_['share'])} | {ci(st_['err_dist'])} | {ci(st_['err_local'])} | "
                      f"{ci(st_['diff'])} | {ci(st_['dtrue_top'])} |")
            for k, s in st_.items():   # share: of the first-visit queries; the others: of the matched ones
                rows.append(_row(cn, vn, "distance", "first", f"false_{k}", s, nq=nf if k == "share" else nm))
        # ---- s_t^2 / noise variance, cov alphas (streams of the expected seeds)
        md.append(f"\n### {cn}: s_t^2 / noise variance by batch size (share below {LOW}, mean of the stream medians), "
                  f"guard hits; alpha of the cov-* rules\n")
        md.append("| variant | sigma_eps^2 / noise var | by N: share < 0.25 / median | guard hits | alpha full windows "
                  "(share < 1) | alpha partial windows |")
        md.append("|---|---|---|---|---|---|")
        for vn in vars_:
            sts = [s for s in V[vn]["streams"] if s["seed"] in V[vn]["seeds"]]
            nse = len(V[vn]["seeds"])
            S2 = [s["v44"]["s2"] for s in sts]
            Ns = sorted({n for r in S2 for n in r["by_N"]}, key=lambda n: (n == "all", int(n) if n != "all" else 0))
            parts = []
            for n in Ns:
                blk = [r["by_N"][n] for r in S2 if n in r["by_N"] and r["by_N"][n]["n"]]
                tot = sum(b["n"] for b in blk)
                low = sum(b["below"] * b["n"] for b in blk) / tot if tot else math.nan
                med = float(np.mean([b["q50"] for b in blk])) if blk else math.nan
                parts.append(f"N={n}: {f4(low)} / {f4(med)}")
                rows.append(_row(cn, vn, "", f"N={n}", "s2_below_0.25", dict(mean=low, lo=math.nan, hi=math.nan, n=nse),
                                 nq=tot))
                rows.append(dict(rows[-1], metric="s2_median", mean=med))
            gh = sum(r["guard_hits"] for r in S2)
            sig = S2[0]["sigma_eps2_over_noise"] if S2 else math.nan
            cv = [s["alpha"]["cov"] for s in sts if s.get("alpha") and "cov" in s["alpha"]]
            if cv:
                fw = [x["full_window"]["alpha_mean"] for x in cv if x["full_window"]["alpha_mean"] is not None]
                fb = [x["full_window"]["alpha_below1"] for x in cv if x["full_window"]["alpha_below1"] is not None]
                pw = [x["partial_window"]["alpha_mean"] for x in cv if x["partial_window"]["alpha_mean"] is not None]
                ca = f"{f4(float(np.mean(fw)))} ({f4(float(np.mean(fb)))})" if fw else "- (no full window)"
                cp = f4(float(np.mean(pw))) if pw else "- (no partial window)"
                for met, xs in (("cov_alpha_full", fw), ("cov_alpha_full_below1", fb), ("cov_alpha_partial", pw)):
                    rows.append(_row(cn, vn, "", "all", met, dict(mean=float(np.mean(xs)) if xs else math.nan,
                                                                   lo=math.nan, hi=math.nan, n=nse), nq=len(xs)))
            else:
                ca = cp = "-"
            md.append(f"| {vn} | {f4(sig)} | {'; '.join(parts)} | {gh} | {ca} | {cp} |"
                      + (f" ({nse}/{nexp} seeds)" if nse < nexp else ""))
    return rows, md


def compare(B: dict, pairs: List[str]) -> tuple:
    """--compare A:B: paired differences between two conditions on the same streams (rows and markdown lines)."""
    rows, md = [], []
    conds = B["conds"]
    f4, few, ci, pc = _fmt(len(B["seeds"]))

    for pr in pairs:
        if ":" not in pr:
            _fail(f"--compare {pr!r}: A:B")
        a, b = pr.split(":", 1)
        if a not in conds or b not in conds:
            _fail(f"--compare {pr!r}: unknown condition (have {', '.join(conds)})")
        common = [v for v in var_order(conds[a]) if v in conds[b]["vars"]]
        if not common:
            _fail(f"--compare {pr!r}: no variant in common")
        for v in common:
            IA, IB = conds[a]["vars"][v]["ident"], conds[b]["vars"][v]["ident"]
            bad = [s for s in IA if s in IB and IA[s] != IB[s]]
            if bad:
                _fail(f"--compare {pr!r}: not the same streams (variant {v}, seeds {bad}: the queries' phase, t, n or "
                      f"theta* differ)")
        oa, ob = conds[a]["opts"], conds[b]["opts"]
        md.append(f"\n## {a} - {b} (paired on seeds both have; Holm over the variants within source and split)\n")
        md.append("Same streams: the queries (phase, t, n, theta*) agree for every variant and seed both have."
                  + ("" if oa == ob else f" Stream options differ ({a}: {json.dumps(oa, sort_keys=True)}; {b}: "
                                         f"{json.dumps(ob, sort_keys=True)}): same theta path and queries, other "
                                         f"observations.") + "\n")
        md.append("| split | source | " + " | ".join(f"{v} | p Holm" for v in common) + " | Holm family |")
        md.append("|---|---|" + "---|---|" * len(common) + "---|")
        splits = [sp for sp in ALL_SPLITS if sp in conds[a]["splits"] and sp in conds[b]["splits"]]
        for sp in splits:
            for src in SOURCES:
                st_, keys = {}, {}
                for v in common:
                    VA, VB = conds[a]["vars"][v], conds[b]["vars"][v]
                    A, Bs = VA["seeds"], VB["seeds"]
                    cs = [s for s in A if s in Bs]
                    st_[v] = stat({s: A[s][sp]["mae"][src] - Bs[s][sp]["mae"][src] for s in cs})
                    keys[v] = qkey(VA, (src,), sp, cs) + qkey(VB, (src,), sp, cs)
                if all(not math.isfinite(x["mean"]) for x in st_.values()):
                    continue
                res, m, text = family(common, st_, keys)
                cells = []
                for v in common:
                    x = st_[v]
                    cells.append(f"{ci(x)} | {pc(res[v])}")
                    A = conds[a]["vars"][v]["seeds"]
                    nqa = sum(A[s][sp]["n"] for s in A if s in conds[b]["vars"][v]["seeds"])
                    rows.append(dict(_row(f"{a}-{b}", v, src, sp, "diff_cond", x, res[v], m, nq=nqa), ref=b))
                md.append(f"| {sp} | {src} | " + " | ".join(cells) + f" | {text} |")
    return rows, md


def seed_rows(B: dict) -> List[dict]:
    out = []
    for cn, c in B["conds"].items():
        for vn, v in c["vars"].items():
            for s, sb in sorted(v["seeds"].items()):
                for sp in c["splits"]:
                    r = dict(condition=cn, variant=vn, seed=s, split=sp, n_queries=sb[sp]["n"], match=sb[sp]["match"])
                    r.update({f"mae_{src}": sb[sp]["mae"][src] for src in SOURCES})
                    out.append(r)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", nargs="+", required=True, help="folders of v4.4 screen JSONs")
    ap.add_argument("--seeds", type=int, nargs="*", default=None, help="expected seeds (default: every seed found)")
    ap.add_argument("--allow_missing", action="store_true",
                    help="go on when a (condition, variant) lacks a seed or a job x seed of the jobs file has no JSON")
    ap.add_argument("--ref", nargs="+", default=list(REF_DEFAULT),
                    help="reference variants <kappa>/<s2>, the first one a condition has is its reference")
    ap.add_argument("--out", default=None, help="output folder (default <first dir>/summary)")
    ap.add_argument("--compare", nargs="*", default=[], metavar="A:B",
                    help="paired differences condition A - condition B (same streams, e.g. other sigma_eps)")
    ap.add_argument("--jobs", nargs="*", default=None, metavar="FILE",
                    help="jobs files to check against all folders (default: each folder's jobs.txt, if there)")
    a = ap.parse_args(argv)
    B = build(load(a.dir), a.seeds, a.allow_missing, a.ref)
    if a.jobs:
        checks = [(j, a.dir) for j in a.jobs]
    else:
        checks = [(str(Path(d) / "jobs.txt"), [d]) for d in a.dir if (Path(d) / "jobs.txt").is_file()]
    if checks:
        B["jobs"] = jobs_check(checks, B["seeds"])
        if B["jobs"]["missing"] and not a.allow_missing:
            _fail(f"{len(B['jobs']['missing'])} of {B['jobs']['n_expected']} JSONs of the jobs file(s) missing (rerun "
                  f"the launcher, or --allow_missing):\n  " + "\n  ".join(B["jobs"]["missing"]))
    rows, md = tables(B)
    r2, m2 = compare(B, a.compare)
    rows += r2
    md += m2
    out = Path(a.out or Path(a.dir[0]) / "summary")
    out.mkdir(parents=True, exist_ok=True)
    (out / "tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    cols = ["condition", "variant", "kappa", "s2", "source", "split", "metric", "mean", "lo", "hi", "p", "p_holm",
            "holm_m", "holm_note", "n_seeds", "n_queries", "ref"]
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.4f}" if isinstance(r[k], float) and math.isfinite(r[k]) else
                            "" if isinstance(r[k], float) or r[k] is None else r[k]) for k in cols})
    sr = seed_rows(B)
    with open(out / "seeds.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sr[0]))
        w.writeheader()
        for r in sr:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) and math.isfinite(v) else "" if isinstance(v, float)
                            else v) for k, v in r.items()})
    J = B.get("jobs")
    print(f"summarize_v44: {len(B['conds'])} conditions, seeds {B['seeds']}"
          + (f", {len(B['missing'])} missing (allowed)" if B["missing"] else "")
          + (f"; jobs check: {len(J['missing'])} of {J['n_expected']} JSONs missing (allowed)"
             + (f", {len(J['running'])} in progress" if J["running"] else "") if J and J["missing"] else
             (f"; jobs check: all {J['n_expected']} JSONs present" if J else ""))
          + f"; wrote {out / 'tables.md'}, {out / 'summary.csv'} ({len(rows)} rows)")
    if J and J["missing"]:
        print("  missing: " + ", ".join(J["missing"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
