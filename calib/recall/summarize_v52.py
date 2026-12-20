"""Summary of v5.2 "negative transfer" over both data families (specification docs/notes/v52_spec.md, binding; workdoc
section "v5.2 summary").  Run from the repository root:

    python -m calib.recall.summarize_v52 --dir1 figs/recall/s02/v5.2/borrow --dirp figs/recall/s02/v5.2/real \
        --seeds 1020 1021 1022 --out figs/recall/s02/v5.2/choice --choose
    python -m calib.recall.summarize_v52 --dir1 ... --dirp ... --seeds 1030 1031 1032 --out figs/recall/s02/v5.2/fresh \
        --frozen figs/recall/s02/v5.2/choice/frozen.json

Input: --dir1 the 1-D JSONs <condition>__<variant>__s<seed>.json (quick_theta_screen --borrow v52 --borrow_full, the ten
jobs of figs/recall/logs/s02_v52.jobs), --dirp the PlantSim JSONs <stream>_b<rows>_s<seed>.json (dim_screen --borrow v52,
figs/recall/logs/s02_v52_real_run.sh).  Files of other seeds in the folders are left alone.  Without --choose / --frozen
one folder is enough (an inspection).
Writes <out>/tables.md and <out>/summary.csv (every rule, setting, metric and per-seed value); --choose also
<out>/frozen.json.

Stops: a setting x seed without its JSON; a stream twice (same setting, seed and phase, or two seeds of a setting with the
same numbers); a file whose content is not what its name says; files that differ in rules, particles, horizon, phases or
tuned settings; a rule that does not fire and is not the local estimate; wflat:0.02 different from original or wflat:1 from
flat; seeds 1030-1032 without --frozen (the specification freezes the choice before anything of them is evaluated).
--choose and --frozen need both folders, --seeds and the specification's run settings (RULES_V52, 1024 particles, n <= 6,
full segments in 1-D, eps 0.45, beta 1, m 6, w_flat 0.02).  --choose never overwrites a frozen.json; --frozen refuses the
seeds of the choice, runs with other settings than the choice's, the choice's own output folder, a frozen.json whose W or
challenger is not the first smallest of its own scores, and for the seeds 1030-1032 one not chosen on 1020-1022.

Unit of inference: the seed.  Every number is computed per seed first (both phases pooled), then averaged over the seeds.
  queries    early = n <= 3; all n = every n of the records (1-D: the whole segment; PlantSim: n <= 6).  History-eligible
             queries only, except "all segments", which adds the segments without any history (every rule = flat there).
  splits     rev, first (visit), nosim (dtrue_all > 0.45: no truly similar window; evaluation only).
  mae        mean |estimate - theta*_t| (1-D: theta units; PlantSim: minutes).
  fcrmse     sqrt(sum fc_se / sum N_next): next batch of the same segment, y_sim at the estimate, no discrepancy (PlantSim:
             the response's own units).
  ntr0, ntr02, dpos   share of queries with Delta > 0, Delta > 0.02, and mean max(Delta, 0); Delta = err(rule) -
             err(flat) of the same query; ties (|Delta| < 1e-9) and non-firing queries stay in the denominator.
  fired      share of queries where the rule borrows; in nosim = false recall, in first = first-visit firing.
  hmass      prior history mass, mean over all queries of the split (0 where the rule does not fire).
  lam        posterior weight of rec, mean over the queries where it fires (mix, pmix only).
  differences  paired: MAE(rule) - MAE(reference) per seed; 95% t interval over the seeds; exact two-sided sign-flip p (all
             2^S sign patterns; 3 seeds: at least 0.25); |difference| < 1e-9 counts as 0.  Descriptive.  None for plant1 (fixed data: its seeds are
             particle noise).  plant1-replay: over random orders of the same rows.
Score = mean over the two families of the mean over the family's settings of MAE(rule) / MAE(flat), early queries, all
visits.  MAE(rule) / MAE(flat) is a ratio of means over seeds: numerator and denominator are each averaged per seed, then
over the seeds, then divided (not a mean of per-seed ratios).  The oracles have a score but no rank; the kappa 0 jobs
enter neither it nor the conditions (their own (a), (b) against their flat: a descriptive table).
Choice: the wflat rule and the challenger with the smallest score (ties: the specification's order).
Conditions on MAEs averaged per seed, then over seeds:
  (a) early first-visit MAE(rule) <= 1.02 MAE(flat), each setting;
  (b) early revisits: MAE(flat) - MAE(rule) >= (2/3) max(0, MAE(flat) - MAE(original)), each recurring setting;
  (c) score(rule) < score(the frozen W).
"""
from __future__ import annotations

import argparse
import csv
import datetime
import itertools
import json
import math
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import borrow_rules as BR

ROOT = Path(__file__).resolve().parents[2]
VERSION = "v5.2 summary"
# the settings of the specification: 1-D condition -> its stream options besides design H
_CFG = {"H": {}, "H_nr10": dict(no_reuse=0.45, n_segments=10),
        "H_nr18w": dict(no_reuse=0.45, n_segments=18, b0_lo=3.5, b0_hi=11.5), "H_stairs80": dict(trend="stairs")}
CFG1 = {d + k[1:]: dict(v, **x) for k, v in _CFG.items() for d, x in (("H", {}), ("P", dict(partial_share=1.0)))}
K0 = {"H_k0": "H", "P_k0": "P"}                              # the kappa 0 jobs: their flat = "Original BRPC"
SETP = {f"{p}_b{b}": (p, b) for b in (4, 20) for p in ("plant1-replay", "plant1")}
FAMILIES = {"1-D": tuple(CFG1), "PlantSim": tuple(SETP)}     # the settings of the score
RECURRING = ("H", "P", "plant1-replay_b4", "plant1-replay_b20")
FIXED = ("plant1_b4", "plant1_b20")                          # fixed data: no inference
VALIDATION, FRESH = (1020, 1021, 1022), (1030, 1031, 1032)
W_RULES = tuple(r for r in BR.RULES_V52 if r.startswith("wflat:"))
CHALLENGERS = ("mix:log:0.1", "mix:logpt:0.1", "pmix:0.25", "pmix:1", "pmix:4", "sgate:8")       # ties: this order
H1 = ("mix:log:0", "wflat:0.51")
SAME = {"wflat:0.02": "original", "wflat:1": "flat"}         # number for number (checked); one row in the long tables
EARLY, DSIM, DTOL, FIRST_TOL, GAIN = 3, 0.45, 0.02, 1.02, 2.0 / 3.0
NAME1 = (r"(.+)__s(\d+)", "<condition>__<variant>__s<seed>.json")                   # file names: pattern, in words
NAMEP = (r"(.+_b\d+)_s(\d+)", "<stream>_b<rows>_s<seed>.json")
TIE = 1e-9                                                   # |Delta| or |paired difference| below it: a tie (0)
TUNED = dict(eps=0.45, beta=1.0, m=6, wflat=0.02)            # the method's constants in the specification
SPLITS = ("all", "rev", "first", "nosim")
NAN = float("nan")
GLANCE = "<!-- at a glance -->"                              # its place in tables.md, filled when the verdict is known


def _fail(msg: str) -> None:
    raise SystemExit(f"summarize_v52: {msg}")


def oracle(rule: str) -> bool:
    return bool(BR.parse_rule(rule).get("oracle"))


# ------------------------------------------------------------------------------------------------------------ loading
def _arr(v) -> np.ndarray:
    return np.array(v, float)                                # None -> nan


def _files(d: str, pat: str, what: str, seeds: Optional[Sequence[int]]) -> List[tuple]:
    """(path, job name, seed) of the folder's JSONs of the wanted seeds (None: every seed)."""
    if not Path(d).is_dir():
        _fail(f"{d}: no such folder")
    out = []
    for p in sorted(Path(d).glob("*.json")):
        m = re.fullmatch(pat, p.stem)
        if not m:
            _fail(f"{p}: not named {what}")
        if seeds is None or int(m.group(2)) in seeds:
            out.append((p, m.group(1), int(m.group(2))))
    return out


def _queries_1d(recs: List[dict], rules: Sequence[str]) -> SimpleNamespace:
    def g(k):
        return _arr([r[k] for r in recs])
    R = {}
    for rl in rules:
        e = [r[rl] for r in recs]
        R[rl] = dict(err=_arr([x["err"] for x in e]), est=_arr([x["est"] for x in e]), fc=_arr([x["fc_se"] for x in e]),
                     fired=np.array([x["fired"] for x in e], bool), hmass=_arr([x["hmass"] for x in e]),
                     lam=_arr([x.get("lam") for x in e]))
    return SimpleNamespace(n=g("n"), visit=np.array([r["visit"] for r in recs]), loc=g("err_local"), dtrue=g("dtrue_all"),
                           elig=~np.array([r["no_hist"] for r in recs], bool), N=g("N_next"), ct=g("c_t"), dL=g("dL"),
                           de=g("de"), path=np.stack([g("t"), g("n"), g("theta_star")]), R=R)


def _queries_plant(rec: dict, rules: Sequence[str]) -> SimpleNamespace:
    """The record's queries, then those without history (every rule = the local estimate, nothing fires)."""
    b, v = rec["borrow"], rec["variants"][0]["name"]
    Q, nh, loc, dg = rec["queries"], b["no_hist"], b["no_hist"]["res"][v], b["pmix_diag"][v]
    k = len(nh["queries"]["n"])

    def est(x):
        a = _arr(x).reshape(len(x), -1)
        if a.size and a.shape[1] != 1:
            _fail("PlantSim records with more than one theta coordinate")
        return a.reshape(-1)

    def cat(a, pad):
        return np.concatenate([_arr(a), np.full(k, pad)])
    R = {}
    for rl in rules:
        e = b["res"][v][rl]
        R[rl] = dict(err=np.concatenate([_arr(e["mae"]), _arr(loc["mae"])]),
                     est=np.concatenate([est(e["est"]), est(loc["est"])]),
                     fc=np.concatenate([_arr(e["fc_se"]), _arr(loc["fc_se"])]),
                     fired=np.concatenate([np.array(e["fired"], bool), np.zeros(k, bool)]), hmass=cat(e["hmass"], 0.0),
                     lam=cat(e["lam"], NAN))
    return SimpleNamespace(n=np.concatenate([_arr(Q["n"]), _arr(nh["queries"]["n"])]),
                           visit=np.array(list(Q["visit"]) + list(nh["queries"]["visit"])),
                           loc=np.concatenate([_arr(rec["res"][v]["flat"]["mae"]), _arr(loc["mae"])]),
                           dtrue=cat(b["truth"]["dtrue_all"], NAN), elig=np.arange(len(Q["n"]) + k) < len(Q["n"]),
                           N=np.concatenate([_arr(b["N_next"]), _arr(nh["queries"]["N_next"])]), ct=cat(dg["c_t"], NAN),
                           dL=cat(dg["dL"], NAN), de=cat(dg["de"], NAN), path=None, R=R)


def _check(q: SimpleNamespace, p: Path) -> None:
    """The specification's identities in the records: equal queries for every rule, non-firing = local."""
    if not set(q.visit) <= {"rev", "first"}:
        _fail(f"{p}: visits {sorted(set(q.visit))}")
    if not np.isfinite(q.dtrue[q.elig]).all():
        _fail(f"{p}: a history-eligible query without dtrue_all")
    for rl, e in q.R.items():
        if not all(len(a) == len(q.n) for a in e.values()) or not np.isfinite(e["err"]).all():
            _fail(f"{p}: {rl}: missing or non-finite errors")
        if e["fired"][~q.elig].any() or (e["err"] != q.loc)[~e["fired"]].any():
            _fail(f"{p}: {rl}: fires without history, or does not fire and is not the local estimate")
    for a, b in {"flat": "flat", **SAME}.items():
        if a in q.R and (b == "flat" and q.R[a]["fired"].any() or (q.R[a]["err"] != q.R[b]["err"]).any()):
            _fail(f"{p}: {a} " + ("fires" if b == "flat" else f"is not {b}"))


def _same(info: dict, ref: Optional[tuple], p: Path) -> tuple:
    if ref is None:
        return info, p
    bad = {k: (info[k], ref[0][k]) for k in info if info[k] != ref[0][k]}
    if bad:
        _fail(f"{p} differs from {ref[1]}: " + "; ".join(f"{k} {a} / {b}" for k, (a, b) in bad.items()))
    return ref


def load_1d(d: str, seeds) -> tuple:
    """({setting: {seed: queries}}, run settings) of the 1-D folder."""
    data, ref = {}, None
    for p, name, s in _files(d, *NAME1, seeds):
        js = json.loads(p.read_text(encoding="utf-8"))
        c = js.get("config", {})
        v = c.get("v44") or {}
        if "v52" not in v or "grid" in js:
            _fail(f"{p}: not a quick_theta_screen JSON of a v5.2 run")
        cfg = {k: x for k, x in c["cfg"].items() if k != "design"}
        cond = next((k for k, x in CFG1.items() if x == cfg and c["design"] == "H"), None)
        setting = {"cov-len:4": cond, "0": f"{cond}_k0"}.get(str(c["kappa"]))
        if cond is None or v["s2"] != "floor" or setting not in {**CFG1, **K0}:
            _fail(f"{p}: not a setting of the specification (design {c['design']}, options {cfg}, kappa {c['kappa']}, "
                  f"s2 {v['s2']})")
        part = name.split("__")
        if len(part) != 2 or part[0] != cond or part[1].startswith("k0") != (setting in K0):
            _fail(f"{p}: the name says {name}, the run is {setting}")
        if any(v["v52"].get(k, js["settings"][k]) != js["settings"][k] for k in TUNED):
            _fail(f"{p}: {', '.join(TUNED)}: the settings {js['settings']} are not those of the rules {v['v52']}")
        info = dict(rules=list(v["borrow"]), horizon=int(v["borrow_horizon"]), particles=c["particles"],
                    full=bool(v["v52"]["full"]), phases=list(c["phases"]), settings=js["settings"], lam0=v["v52"]["lam0"])
        ref = _same(info, ref, p)
        got = [(int(st["seed"]), st["phase"]) for st in js["streams"]]
        if len(set(got)) < len(got) or s in data.get(setting, {}):
            _fail(f"{p}: {setting} seed {s}: a stream twice")
        if sorted(got) != sorted((s, ph) for ph in c["phases"]):
            _fail(f"{p}: streams {got}, expected seed {s} in the phases {c['phases']}")
        q = _queries_1d([r for st in js["streams"] for r in st["borrow"]], info["rules"])
        _check(q, p)
        data.setdefault(setting, {})[s] = q
    return data, ref[0] if ref else None


def load_plant(d: str, seeds) -> tuple:
    """({setting: {seed: queries}}, run settings) of the PlantSim folder."""
    data, ref = {}, None
    for p, name, s in _files(d, *NAMEP, seeds):
        js = json.loads(p.read_text(encoding="utf-8"))
        recs = js.get("records", [js])
        if len(recs) != 1 or (recs[0].get("borrow") or {}).get("version") != "v5.2 borrow" \
                or "pmix_diag" not in recs[0]["borrow"]:
            _fail(f"{p}: not one dim_screen record of a v5.2 run with a pmix rule")
        r = recs[0]
        case, vs = r.get("case", {}), [x["name"] for x in r["variants"]]
        setting = next((k for k, x in SETP.items() if x == (case.get("problem"), case.get("batch"))), None)
        label = None if setting is None else (SETP[setting][0] + "[SEMI-SYNTHETIC]" * ("replay" in setting)
                                              + "[B20]" * (SETP[setting][1] == 20))
        if setting is None or vs != ["floor|none"] or r["label"] != label:
            _fail(f"{p}: not a setting of the specification ({r['label']}, {case}, variants {vs})")
        if name != setting or int(r["seed"]) != s:
            _fail(f"{p}: the name says {name} seed {s}, the run is {setting} seed {r['seed']}")
        b = r["borrow"]
        if b.get("dsim", r["settings"]["eps"]) != r["settings"]["eps"]:
            _fail(f"{p}: eps {r['settings']['eps']} in the settings, {b['dsim']} in the borrow record")
        info = dict(rules=list(b["rules"]), horizon=int(r["horizon"]), particles=r["M"], M_query=r["M_query"],
                    mc_scale=r["mc_scale"]["mode"], settings=r["settings"], lam0=b["lam0"])
        ref = _same(info, ref, p)
        q = _queries_plant(r, info["rules"])
        _check(q, p)
        if s in data.get(setting, {}):
            _fail(f"{p}: {setting} seed {s}: a stream twice")
        data.setdefault(setting, {})[s] = q
    return data, ref[0] if ref else None


def load(dir1: Optional[str], dirp: Optional[str], seeds: Optional[List[int]]) -> SimpleNamespace:
    """Both folders with every completeness check; .data[setting][seed], .info[family], .seeds, .settings (in the order of
    the specification, the kappa 0 jobs last), .dev (how the runs differ from the specification)."""
    data, info = {}, {}
    for fam, d, f in (("1-D", dir1, load_1d), ("PlantSim", dirp, load_plant)):
        if d:
            x, info[fam] = f(d, seeds)
            if not x:
                _fail(f"{d}: no JSON" + (f" of the seeds {seeds}" if seeds else ""))
            data.update(x)
    seeds = sorted(seeds) if seeds else sorted({s for x in data.values() for s in x})
    want = [k for fam in info for k in FAMILIES[fam] + (tuple(K0) if fam == "1-D" else ())]
    miss = {k: [s for s in seeds if s not in data.get(k, {})] for k in want}
    if any(miss.values()):
        _fail("missing jobs x seeds: " + "; ".join(f"{k} {v}" for k, v in miss.items() if v))
    for k in want:
        seen = {}
        for s in seeds:
            o = seen.setdefault(data[k][s].loc.tobytes(), s)
            if o != s:
                _fail(f"{k}: the seeds {o} and {s} are the same stream")
        if k in K0 and any(not np.array_equal(data[k][s].path, data[K0[k]][s].path) for s in seeds):
            _fail(f"{k}: not the streams of {K0[k]}")
    if len(info) == 2:
        a, b = info.values()
        if a["rules"] != b["rules"] or any(a["settings"][x] != b["settings"][x] for x in TUNED):
            _fail("the two folders differ in their rules or in " + ", ".join(TUNED))
    rules = next(iter(info.values()))["rules"]
    if not {"flat", "original"} <= set(rules):
        _fail("the rules need flat and original")
    spec = dict(rules=list(BR.RULES_V52), horizon=6, particles=1024, M_query=1024, full=True, phases=["reset", "random"],
                mc_scale="auto", lam0=BR.LAM0)
    dev = [f"{fam}: {x} = {v[x]}" for fam, v in info.items() for x in spec if x in v and v[x] != spec[x]]
    dev += [f"{fam}: {x} = {v['settings'][x]}" for fam, v in info.items() for x in TUNED if v["settings"][x] != TUNED[x]]
    return SimpleNamespace(data=data, info=info, rules=rules, seeds=seeds, settings=want, dev=dev)


# ------------------------------------------------------------------------------------------------------------ metrics
def masks(q: SimpleNamespace) -> Dict[tuple, np.ndarray]:
    """Query positions per (window, split)."""
    win = {"early": q.n <= EARLY, "all": q.n > 0, **{f"n{k}": q.n == k for k in range(1, 7)}, "n7+": q.n > 6}
    sp = dict(all=q.elig, rev=q.elig & (q.visit == "rev"), first=q.elig & (q.visit == "first"),
              nosim=q.elig & (np.nan_to_num(q.dtrue, nan=0.0) > DSIM))
    out = {(w, s): np.flatnonzero(a & b) for w, a in win.items() for s, b in sp.items()
           if w in ("early", "all") or s != "nosim"}
    out[("all", "allseg")] = np.arange(len(q.n))
    return out


def untie(d: np.ndarray) -> np.ndarray:
    """Differences with the ties, |d| < TIE, set to 0 (rounding is not a difference)."""
    return np.where(np.abs(d) < TIE, 0.0, d)


def paired(x: Dict[int, float], y: Dict[int, float]) -> Dict[int, float]:
    """x - y per seed, ties at 0."""
    return {s: float(untie(x[s] - y[s])) for s in x}


def levels(q: SimpleNamespace, rule: str, M: Dict[tuple, np.ndarray]) -> Dict[tuple, float]:
    """The per-seed numbers of a rule: {(metric, window, split): value}; by n and over all segments only mae."""
    e, out = q.R[rule], {}
    d = untie(e["err"] - q.R["flat"]["err"])
    has_lam = np.isfinite(e["lam"]).any()
    for (w, s), i in M.items():
        if not i.size:
            continue
        out[("mae", w, s)] = float(e["err"][i].mean())
        if w not in ("early", "all") or s == "allseg":
            continue
        out[("ntr0", w, s)] = float((d[i] > 0.0).mean())
        out[("ntr02", w, s)] = float((d[i] > DTOL).mean())
        out[("dpos", w, s)] = float(np.maximum(d[i], 0.0).mean())
        out[("fired", w, s)] = float(e["fired"][i].mean())
        out[("hmass", w, s)] = float(e["hmass"][i].mean())
        j = i[np.isfinite(q.N[i])]
        if j.size:
            out[("fcrmse", w, s)] = math.sqrt(float(e["fc"][j].sum()) / float(q.N[j].sum()))
        if has_lam and e["fired"][i].any():
            out[("lam", w, s)] = float(e["lam"][i][e["fired"][i]].mean())
    return out


def signflip(x) -> float:
    """Exact two-sided sign-flip p of mean 0: the share of the 2^S sign patterns with |sum| >= |observed sum|."""
    x = np.asarray(x, float)
    if x.size < 2:
        return NAN
    s = np.array(list(itertools.product((1.0, -1.0), repeat=x.size))) @ x
    return float(np.mean(np.abs(s) >= abs(x.sum()) - 1e-9 * np.abs(x).sum()))


@lru_cache(None)
def _tq(df: int) -> float:
    from scipy.stats import t
    return float(t.ppf(0.975, df))


def agg(vals: Dict[int, float], infer: bool = True) -> dict:
    """Over the seeds: mean, 95% t interval, sign-flip p against 0 (infer False: mean only), v = the per-seed values."""
    x = np.array([v for v in vals.values() if math.isfinite(v)], float)
    out = dict(mean=float(x.mean()) if x.size else NAN, lo=NAN, hi=NAN, p=NAN, n=int(x.size), v=dict(vals))
    if infer and x.size >= 2:
        h = _tq(x.size - 1) * float(x.std(ddof=1)) / math.sqrt(x.size)
        out.update(lo=out["mean"] - h, hi=out["mean"] + h, p=signflip(x))
    return out


def _sm(L: dict, setting: str, rule: str, split: str, window: str = "early") -> float:
    """The mean over the seeds of the per-seed MAE."""
    v = L.get((setting, rule, "mae", window, split))
    return float(np.mean(list(v.values()))) if v else NAN


def scores(L: dict, rules: Sequence[str], settings: Sequence[str], seed: Optional[int] = None) -> Dict[str, dict]:
    """{rule: score, per family (its settings' mean ratio), ratio per setting} (module text); seed: of that seed alone."""
    out = {}
    for rl in rules:
        def m(k, r):
            return _sm(L, k, r, "all") if seed is None else L[(k, r, "mae", "early", "all")][seed]
        ratio = {k: m(k, rl) / m(k, "flat") for f in FAMILIES.values() for k in f if k in settings}
        fam = {f: float(np.mean([ratio[k] for k in ks])) for f, ks in FAMILIES.items() if ks[0] in ratio}
        out[rl] = dict(score=float(np.mean(list(fam.values()))), family=fam, ratio=ratio)
    return out


def choose(S: Dict[str, dict]) -> tuple:
    """(wflat rule, challenger) with the smallest score, ties to the earlier one; None where no rule of the kind ran."""
    return tuple(min([r for r in rs if r in S], key=lambda r: S[r]["score"], default=None) for rs in (W_RULES, CHALLENGERS))


def compare_ab(L: dict, rule: str, first: Sequence[str], rev: Sequence[str]) -> tuple:
    """The comparisons of (a) at the settings first and of (b) at the settings rev, each against the setting's own flat:
    two lists of dict(setting, ..., value, limit, ok)."""
    a, b = [], []
    for k in first:
        r, f = _sm(L, k, rule, "first"), _sm(L, k, "flat", "first")
        a.append(dict(setting=k, rule=r, flat=f, value=r / f, limit=FIRST_TOL, ok=bool(r <= FIRST_TOL * f)))
    for k in rev:
        r, f, o = (_sm(L, k, x, "rev") for x in (rule, "flat", "original"))
        need = GAIN * max(0.0, f - o)
        b.append(dict(setting=k, rule=r, flat=f, original=o, value=f - r, limit=need, ok=bool(f - r >= need)))
    return a, b


def conditions(L: dict, S: Dict[str, dict], rule: str, W: str, settings: Sequence[str]) -> Dict[str, list]:
    """(a), (b), (c) of the specification at its settings (never the kappa 0 jobs)."""
    a, b = compare_ab(L, rule, [k for f in FAMILIES.values() for k in f if k in settings], [k for k in RECURRING if k in settings])
    c = [dict(setting="", value=S[rule]["score"], limit=S[W]["score"], ok=bool(S[rule]["score"] < S[W]["score"]))]
    return dict(a=a, b=b, c=c)


def est_scale(q: SimpleNamespace) -> float:
    """Error units per unit of est (PlantSim estimates are standardized, errors are minutes): |err - err'| = scale
    |est - est'| where both estimates lie on the same side of theta*, less elsewhere, so the largest ratio."""
    best = 0.0
    for rl in q.R:
        x = np.abs(q.R[rl]["est"] - q.R["flat"]["est"])
        i = x > 1e-3
        if i.any():
            best = max(best, float((np.abs(q.R[rl]["err"] - q.R["flat"]["err"])[i] / x[i]).max()))
    return best if best > 0.0 else NAN


def h1_check(q: SimpleNamespace, M: Dict[tuple, np.ndarray], scale: float) -> Dict[str, float]:
    """mix:log:0 against wflat:0.51, query by query where history is borrowed (elsewhere both are the local estimate)."""
    a, b = (q.R[r] for r in H1)
    out = {}
    for w in ("early", "all"):
        i = M[(w, "all")]
        i = i[a["fired"][i]]
        if i.size:
            d = scale * np.abs(a["est"][i] - b["est"][i])
            out.update({f"absdiff_{w}": float(d.mean()), f"absdiff_gt02_{w}": float((d > DTOL).mean()),
                        f"abserrdiff_{w}": float(np.abs(a["err"][i] - b["err"][i]).mean()), f"n_{w}": int(i.size)})
    return out


def pmix_track(q: SimpleNamespace, window: np.ndarray, full: bool) -> Dict[str, float]:
    """Does the projected loss track the theta error?  Over the queries where original fires, by full (c_t = 1) / partial
    batch: Spearman(dL, de), the share of equal sign among the queries without a tie (dL = 0 or de = 0), the ties."""
    fb = q.ct >= 1.0 - 1e-9
    i = window[q.R["original"]["fired"][window]]
    i = i[(fb if full else ~fb)[i]]
    x, y = q.dL[i], q.de[i]
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        _fail("dL or de missing at a query where original fires")
    tie = (x == 0.0) | (y == 0.0)
    return dict(n=int(i.size), ties=int(tie.sum()), rho=BR.spearman(x, y),
                sign=float((np.sign(x) == np.sign(y))[~tie].mean()) if (~tie).any() else NAN)


# ------------------------------------------------------------------------------------------------------------ output
def f4(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.4f}"


def f2(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.2f}"


def dcell(s: dict) -> str:
    """mean [t interval] p (per-seed values)."""
    if not s or not s["n"]:
        return "-"
    x = f"{s['mean']:+.4f}"
    if math.isfinite(s["lo"]):
        x += f" [{s['lo']:+.4f}, {s['hi']:+.4f}] p={s['p']:.2f}"
    return x + " (" + ", ".join(f"{v:+.4f}" for v in s["v"].values()) + ")"


def table(head: Sequence[str], rows: List[Sequence[str]]) -> List[str]:
    return ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def _git(*a: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True, text=True).stdout.rstrip()
    except (OSError, subprocess.CalledProcessError) as e:
        _fail(f"git {' '.join(a)}: {e}")


def _read_frozen(path: str, seeds: List[int]) -> dict:
    try:
        fz = json.loads(Path(path).read_text(encoding="utf-8"))
        ok = fz["version"] == VERSION and fz["seeds"] and fz["runs"] and all(
            math.isfinite(fz["scores"][r]["score"]) for r in W_RULES + CHALLENGERS)
        best = choose(fz["scores"]) if ok else ()
        given = (fz["W"], fz["challenger"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        _fail(f"{path}: not a frozen choice ({e!r})")
    if not ok:
        _fail(f"{path}: not a frozen choice")
    if given != best:
        _fail(f"{path}: W and challenger {given} are not the smallest of its own scores, {best}")
    if set(seeds) & set(FRESH) and fz["seeds"] != list(VALIDATION):
        _fail(f"{path} was chosen on the seeds {fz['seeds']}: the fresh seeds need the choice of {list(VALIDATION)}")
    both = sorted(set(seeds) & set(fz["seeds"]))
    if both:
        _fail(f"{path} was chosen on the seeds {fz['seeds']}: not evaluated on {both}")
    return fz


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir1", default=None, help="folder of the 1-D JSONs")
    ap.add_argument("--dirp", default=None, help="folder of the PlantSim JSONs")
    ap.add_argument("--seeds", type=int, nargs="+", default=None, help="the seeds (default: every seed found)")
    ap.add_argument("--out", required=True, help="output folder")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--choose", action="store_true", help="freeze the fixed W and the challenger in <out>/frozen.json")
    g.add_argument("--frozen", default=None, metavar="FILE", help="evaluate the conditions for the frozen challenger")
    a = ap.parse_args(argv)
    out, seeds = Path(a.out), sorted(set(a.seeds)) if a.seeds else None
    if not (a.dir1 or a.dirp):
        _fail("--dir1 or --dirp")
    if (a.choose or a.frozen) and not (a.dir1 and a.dirp and seeds):
        _fail("--choose and --frozen need --dir1, --dirp and --seeds")
    if a.choose and (out / "frozen.json").exists():
        _fail(f"{out / 'frozen.json'} exists: the choice is made once")
    fz = _read_frozen(a.frozen, seeds) if a.frozen else None
    if fz and out.resolve() == Path(a.frozen).resolve().parent:
        _fail(f"--out {out}: the folder of the choice; its tables are kept")
    if seeds and not fz and set(seeds) & set(FRESH):
        _fail(f"fresh seeds {sorted(set(seeds) & set(FRESH))} only with --frozen (the choice comes first)")
    if not seeds:                                            # by the file names: nothing of the fresh seeds is read
        found = {s for d, nm in ((a.dir1, NAME1), (a.dirp, NAMEP)) if d for _, _, s in _files(d, *nm, None)} & set(FRESH)
        if found:
            _fail(f"fresh seeds {sorted(found)} in the folders: name the seeds with --seeds")
    D = load(a.dir1, a.dirp, seeds)
    if (a.choose or fz) and D.dev:
        _fail("not the specification's runs: " + "; ".join(D.dev))
    if fz and fz["runs"] != D.info:
        _fail(f"the runs differ from those of the choice: {D.info} / {fz['runs']}")
    rules, data, allset = D.rules, D.data, D.settings
    settings = [k for k in allset if k not in K0]
    plain = [r for r in rules if not oracle(r)]

    L: Dict[tuple, dict] = {}                                # (setting, rule, metric, window, split) -> {seed: value}
    M = {(k, s): masks(data[k][s]) for k in allset for s in D.seeds}
    for k in allset:
        for s in D.seeds:
            for rl in rules:
                for key, v in levels(data[k][s], rl, M[(k, s)]).items():
                    L.setdefault((k, rl) + key, {})[s] = v
    S = scores(L, rules, settings)
    S1 = {s: scores(L, rules, settings, s) for s in D.seeds}
    bestW, bestC = choose({r: S[r] for r in plain})
    W, C = (fz["W"], fz["challenger"]) if fz else (bestW, bestC)
    refs = [r for r in ("flat", "original", W) if r]
    rows: List[dict] = []

    def add(section, setting, rule, metric, window, split, st, ref="", limit=NAN, ok="", nq=""):
        fam = next((f for f, ks in FAMILIES.items() if K0.get(setting, setting) in ks), "")
        rows.append(dict(section=section, family=fam, setting=setting, rule=rule, ref=ref, metric=metric, window=window,
                         split=split, mean=st["mean"], t_lo=st["lo"], t_hi=st["hi"], p_signflip=st["p"], n_seeds=st["n"],
                         n_queries=nq, limit=limit, **{"pass": ok}, **{f"s{s}": st["v"].get(s, NAN) for s in D.seeds}))

    def point(v):
        return dict(mean=float(v), lo=NAN, hi=NAN, p=NAN, n=len(D.seeds), v={})

    for (k, rl, me, w, sp), v in L.items():
        st = agg(v, k not in FIXED)
        add("level", k, rl, me, w, sp, dict(st, p=NAN), nq=sum(M[(k, s)][(w, sp)].size for s in D.seeds))
    DF: Dict[tuple, dict] = {}                               # paired differences of the per-seed MAEs
    for k in allset:
        for rl in rules:
            for ref in refs:
                for w, sp in [(w, sp) for w in ("early", "all") for sp in SPLITS] + [("all", "allseg")]:
                    x, y = L.get((k, rl, "mae", w, sp)), L.get((k, ref, "mae", w, sp))
                    if rl != ref and x:
                        st = DF[(k, rl, ref, w, sp)] = agg(paired(x, y), k not in FIXED)
                        add("difference", k, rl, "mae", w, sp, st, ref=ref, nq=sum(M[(k, s)][(w, sp)].size for s in D.seeds))

    def lv(k, rl, me, sp="all", w="early"):
        v = L.get((k, rl, me, w, sp))
        return float(np.mean([x for x in v.values()])) if v else NAN

    # ---- head
    mode = ("CHOICE on these seeds" if a.choose else f"FRESH EVALUATION of the choice frozen on the seeds {fz['seeds']}" if fz
            else "INSPECTION (nothing is chosen or claimed)")
    jobs = ", ".join(f"{f}: {len(FAMILIES[f])} settings" + f" and the {len(K0)} kappa 0 jobs" * (f == "1-D") for f in D.info)
    md = ["# v5.2 negative transfer: summary", "",
          f"{mode}. Seeds {' '.join(map(str, D.seeds))}; {jobs}; {len(rules)} rules. Specification docs/notes/v52_spec.md; "
          "every definition: calib/recall/summarize_v52.py. Screening evidence.", "", GLANCE, "## Conventions", "",
          "- Every number: per seed first (both phases pooled), then the mean over the seeds. early = n <= 3, history-eligible "
          "queries. Errors: 1-D theta units, PlantSim minutes.",
          "- MAE(rule) / MAE(flat) is a ratio of seed-pooled means: numerator and denominator are each averaged per seed, then "
          "over the seeds, then divided.",
          "- Differences: mean [95% t interval] sign-flip p (per-seed values); negative = the rule has the smaller error. "
          "plant1: fixed data, descriptive only (no interval, no p). plant1-replay: random orders of the same rows.",
          "- summary.csv has every rule, split, window and per-seed value, also what is left out here."]
    if D.dev:
        md.append("- NOT the specification's run settings: " + "; ".join(D.dev) + ".")
    usual = FRESH if fz else VALIDATION
    other = D.seeds != list(usual)
    if other:
        md.append(f"- NOTE: not the specification's {'fresh' if fz else 'validation'} seeds {list(usual)}.")
    if len(D.info) < 2:
        md.append(f"- ONE FAMILY ONLY ({', '.join(D.info)}): the scores below are not the specification's score.")

    # ---- conditions
    def cond_rows(rl) -> Dict[str, list]:
        c = conditions(L, S, rl, W, settings)
        for nm, xs in c.items():
            for x in xs:
                add(f"condition_{nm}", x["setting"], rl, dict(a="first MAE / flat", b="rev gain over flat", c="score")[nm],
                    "early", dict(a="first", b="rev", c="all")[nm], point(x["value"]), ref=W if nm == "c" else "flat",
                    limit=x["limit"], ok="yes" if x["ok"] else "no")
        return c

    CO = {rl: cond_rows(rl) for rl in plain if rl != "flat"} if W else {}
    verdict = ""
    if fz:
        co = CO[C]
        ok = {nm: all(x["ok"] for x in xs) for nm, xs in co.items()}
        bad = {nm: [x["setting"] for x in xs if not x["ok"]] for nm, xs in co.items()}
        word = {True: "PASS", False: "FAIL"}
        line = {nm: f"({nm}) {word[ok[nm]]}" + (f" ({', '.join(bad[nm])})" if bad[nm] and nm != "c" else "") for nm in ok}
        verdict = "; ".join(line.values()) + f" -> {'SUCCESS' if all(ok.values()) else 'NO SUCCESS'}"
        md += ["", f"## Frozen challenger {C} against the frozen {W}", "",
               f"**{verdict}** (success needs all three; the only rule that may claim it).", "",
               f"(a) early first-visit MAE <= {FIRST_TOL} x flat in each setting: {word[ok['a']]}"]
        md += table(["setting", C, "flat", "ratio", "limit", "pass"],
                    [[x["setting"], f4(x["rule"]), f4(x["flat"]), f4(x["value"]), f4(x["limit"]), word[x["ok"]]]
                     for x in co["a"]])
        md += [f"(b) early revisits: flat - rule >= (2/3) max(0, flat - original) in each recurring setting: {word[ok['b']]}"]
        md += table(["setting", C, "flat", "original", "flat - rule", "needed", "pass"],
                    [[x["setting"], f4(x["rule"]), f4(x["flat"]), f4(x["original"]), f4(x["value"]), f4(x["limit"]),
                      word[x["ok"]]] for x in co["b"]])
        x = co["c"][0]
        md += [f"(c) score {C} {x['value']:.5f} < score {W} {x['limit']:.5f}: {word[ok['c']]}. Difference of the scores from "
               "each seed alone (descriptive): " + ", ".join(f"{S1[s][C]['score'] - S1[s][W]['score']:+.5f}" for s in D.seeds)
               + "."]
    elif a.choose:
        md += ["", f"## Choice: {W} and {C}", "",
               f"Frozen in frozen.json. Score {W} {S[W]['score']:.5f}, {C} {S[C]['score']:.5f}."]

    # ---- at a glance (the top of the file)
    def glance(k, r):
        return " / ".join(f4(lv(k, r, "mae", sp)) for sp in ("rev", "first")) if r in rules else "-"

    def best(k):
        out = []
        for sp in ("rev", "first"):
            v = [(lv(k, r, "mae", sp), r) for r in plain]
            x, r = min(v, key=lambda y: y[0])                # ties: the earlier rule
            out.append(f"{f4(x)} ({r})" if math.isfinite(x) else "-")
        return " / ".join(out)

    tag = "frozen" if fz else "chosen" if a.choose else "best here"
    top = ["## At a glance: early MAE (n <= 3), revisits / first visits", ""] + ([f"**{verdict}**", ""] if fz else [])
    top += ["best non-oracle rule: the smallest of each cell on these same seeds, picked after the fact (no rule achieves the "
            "column). oracle-switch reads the truth."]
    top += table(["setting", "flat", "original", f"W: {W} ({tag})", f"challenger: {C} ({tag})", "best non-oracle rule",
                  "oracle-switch"],
                 [[k] + [glance(k, r) for r in ("flat", "original", W, C)] + [best(k), glance(k, "oracle-switch")]
                  for k in settings]
                 + [["score (all visits)"] + [f4(S[r]["score"]) if r in S else "-" for r in ("flat", "original", W, C)]
                    + [(lambda r: f"{f4(S[r]['score'])} ({r})")(min(plain, key=lambda r: S[r]["score"]))]
                    + [f4(S["oracle-switch"]["score"]) if "oracle-switch" in S else "-"]])
    md[md.index(GLANCE):md.index(GLANCE) + 1] = top

    # ---- scores
    rank = sorted(plain, key=lambda r: S[r]["score"])
    md += ["", "## Score (early queries, all visits; smaller is better)", "",
           f"W = {W}, challenger = {C}" + (" (frozen)." if fz else " (smallest on these seeds).")
           + (f" Smallest on these seeds: {bestW}, {bestC} (post hoc)." if fz else "") + " Candidates of the choice: W = wflat "
           "grid, C = challenger. ORACLE: reads the truth, no rank."]
    fams = list(D.info)
    worst = {r: max(S[r]["ratio"], key=lambda k: S[r]["ratio"][k]) for r in rules}
    srow = []
    for i, r in enumerate(rank + [r for r in rules if oracle(r)]):
        add("score", "", r, "score", "early", "all", dict(point(S[r]["score"]), v={s: S1[s][r]["score"] for s in D.seeds}))
        for f in fams:
            add("score", f, r, "family mean ratio", "early", "all",
                dict(point(S[r]["family"][f]), v={s: S1[s][r]["family"][f] for s in D.seeds}))
        srow.append([str(i + 1) if not oracle(r) else "ORACLE", r + (" **<**" if r in (W, C) else ""),
                     "W" if r in W_RULES else "C" if r in CHALLENGERS else "", f"{S[r]['score']:.5f}"]
                    + [f4(S[r]["family"][f]) for f in fams] + [f"{f4(S[r]['ratio'][worst[r]])} ({worst[r]})"]
                    + [", ".join(f4(S1[s][r]["score"]) for s in D.seeds)])
    md += table(["rank", "rule", "role", "score"] + fams + ["largest ratio (setting)", "score from each seed alone"], srow)

    # ---- post hoc conditions
    if CO:
        md += ["", "## Conditions (a), (b), (c) for every other rule: POST HOC, NOT A CLAIM" if fz else
               "## Conditions (a), (b), (c) on these seeds: IN SAMPLE, NOT A CLAIM", "",
               f"(c) against {W}" + (" (frozen)." if fz else ", the best W on these same seeds.")]
        prow = []
        for r in [r for r in rank if r in CO and not (fz and r == C)]:
            ca, cb, cc = CO[r]["a"], CO[r]["b"], CO[r]["c"][0]
            fa, fb = ([x["setting"] for x in xs if not x["ok"]] for xs in (ca, cb))
            wa = max(ca, key=lambda x: x["value"])
            prow.append([r, f"{len(ca) - len(fa)}/{len(ca)}", f"{f4(wa['value'])} ({wa['setting']})", ", ".join(fa) or "-",
                         f"{len(cb) - len(fb)}/{len(cb)}", ", ".join(fb) or "-",
                         "reference" if r == W else f"{'yes' if cc['ok'] else 'no'} ({cc['value'] - cc['limit']:+.5f})",
                         "yes" if not fa and not fb and cc["ok"] else "no"])
        md += table(["rule", "(a) met", "largest first ratio", "(a) fails in", "(b) met", "(b) fails in",
                     "(c) (score - W's)", "all three"], prow)

    # ---- per setting
    md += ["", "## Per setting", "", "rev / first / nosim and rev / first: early queries of these kinds. overall: all n, "
           "history-eligible; all segments: also the segments without history. PlantSim: n <= 6. Delta = err(rule) - err(flat) "
           "of a query: NTR_d = share with Delta > d (ties and non-firing queries count in the denominator), Delta+ = mean "
           "max(Delta, 0). false recall = share fired at nosim (no truly similar window). hmass = prior history mass (0 where "
           "not fired); lam = posterior weight of rec where it fires. * ORACLE. Left out, number for number another row: "
           + ", ".join(f"{x} = {y}" for x, y in SAME.items() if x in rules) + "."]
    for k in settings:
        nq = {sp: sum(M[(k, s)][("early", sp)].size for s in D.seeds) for sp in SPLITS}
        md += ["", f"### {k} ({'recurring' if k in RECURRING else 'non-recurring'}; early queries over the seeds: {nq['rev']} "
               f"rev, {nq['first']} first, {nq['nosim']} nosim)"]
        md += table(["rule", "early rev", "early first", "overall", "all segments", "early fcRMSE", "NTR_0 rev/first/nosim",
                     "NTR_0.02", "Delta+", "false recall", "first fired", "hmass rev/first", "lam rev/first"],
                    [[r + ("*" if oracle(r) else ""), f4(lv(k, r, "mae", "rev")), f4(lv(k, r, "mae", "first")),
                      f4(lv(k, r, "mae", "all", "all")), f4(lv(k, r, "mae", "allseg", "all")), f4(lv(k, r, "fcrmse"))]
                     + [" / ".join(f(lv(k, r, m, sp)) for sp in ("rev", "first", "nosim"))
                        for m, f in (("ntr0", f2), ("ntr02", f2), ("dpos", f4))]
                     + [f2(lv(k, r, "fired", "nosim")), f2(lv(k, r, "fired", "first"))]
                     + [" / ".join(f2(lv(k, r, m, sp)) for sp in ("rev", "first")) for m in ("hmass", "lam")]
                     for r in rules if r not in SAME])

    # ---- differences
    focus = [r for r in dict.fromkeys(["original", W, *CHALLENGERS]) if r in rules and r not in SAME]
    drefs = [r for r in refs if r not in SAME]
    heads = [f"- {r}" for r in drefs]
    md += ["", f"## Differences of the early MAE (original, {W}, the challengers; the other rules in summary.csv)"]
    if W in SAME:
        md += ["", f"{W} = {SAME[W]}: no row or column of its own."]
    for k in settings:
        sps = ("all", "rev", "first") if k in RECURRING else ("all",)
        md += ["", f"### {k}" + ("" if k in RECURRING else " (every visit is a first visit)")
               + (" (fixed data: descriptive)" if k in FIXED else "")]
        md += table(["rule", "visits"] + heads,
                    [[r, sp] + ["" if r == ref else dcell(DF.get((k, r, ref, "early", sp))) for ref in drefs]
                     for r in focus for sp in sps])

    # ---- Original BRPC
    if any(k in allset for k in K0):
        md += ["", "## Original BRPC (the kappa 0 jobs: their flat, no coverage weighting) and flat with cov-len:4", "",
               "Same streams. Not in the score, the choice or the conditions."]
        krow = []
        for k, c in K0.items():
            for nm, me, w, sp in (("early rev MAE", "mae", "early", "rev"), ("early first MAE", "mae", "early", "first"),
                                  ("early MAE", "mae", "early", "all"), ("overall MAE", "mae", "all", "all"),
                                  ("all-segment MAE", "mae", "all", "allseg"), ("early fcRMSE", "fcrmse", "early", "all")):
                x, y = L.get((k, "flat", me, w, sp)), L.get((c, "flat", me, w, sp))
                if not x:
                    continue
                st = agg(paired(y, x))
                add("original_brpc", c, "flat", me, w, sp, st, ref=f"{k} flat")
                krow.append([c, nm, f4(lv(k, "flat", me, sp, w)), f4(lv(c, "flat", me, sp, w)), dcell(st)])
        md += table(["stream", "metric", "Original BRPC", "flat (cov-len:4)", "cov-len:4 - Original"], krow)
        md += ["### The comparisons of (a) and (b) at kappa 0: DESCRIPTIVE, no part of the conditions, the score or the choice",
               "", "Against the flat and the original of the same kappa 0 job. Every other rule: summary.csv (kappa0_a, kappa0_b)."]
        arow = []
        for r in [r for r in plain if r != "flat"]:
            for x, y in zip(*compare_ab(L, r, tuple(K0), tuple(K0))):
                k = x["setting"]
                add("kappa0_a", k, r, "first MAE / flat", "early", "first", point(x["value"]), ref="flat", limit=x["limit"],
                    ok="yes" if x["ok"] else "no")
                add("kappa0_b", k, r, "rev gain over flat", "early", "rev", point(y["value"]), ref="flat", limit=y["limit"],
                    ok="yes" if y["ok"] else "no")
                if r in ("original", W, C) and r not in SAME:
                    arow.append([k, r, f4(x["rule"]), f4(x["flat"]), f4(x["value"]), "yes" if x["ok"] else "no", f4(y["rule"]),
                                 f4(y["flat"]), f4(y["value"]), f4(y["limit"]), "yes" if y["ok"] else "no"])
        md += table(["job", "rule", "first MAE", "flat", "ratio", f"<= {FIRST_TOL}", "rev MAE", "flat", "flat - rule",
                     "(2/3) max(0, flat - original)", "reached"], sorted(arow, key=lambda x: x[0]))

    # ---- H1
    if set(H1) <= set(rules):
        md += ["", f"## H1 check: {H1[0]} against {H1[1]}", "", "One posterior under exact filtering, so any difference is "
               "particle noise. Per query: |difference of the two estimates| in error units, where history is borrowed "
               "(elsewhere both are the local estimate)."]
        hrow = []
        for k in allset:
            sc = {s: 1.0 if k not in SETP else est_scale(data[k][s]) for s in D.seeds}
            h = {s: h1_check(data[k][s], M[(k, s)], sc[s]) for s in D.seeds}
            st = agg(paired(*(L[(k, r, "mae", "early", "all")] for r in H1)), k not in FIXED)
            add("h1", k, H1[0], "mae", "early", "all", st, ref=H1[1])
            hm = {}
            for me, w in itertools.product(("absdiff", "absdiff_gt02", "abserrdiff"), ("early", "all")):
                v = agg({s: h[s].get(f"{me}_{w}", NAN) for s in D.seeds}, False)
                hm[f"{me}_{w}"] = v["mean"]
                add("h1", k, H1[0], me, w, "fired", v, ref=H1[1], nq=sum(h[s].get(f"n_{w}", 0) for s in D.seeds))
            hrow.append([k, f4(lv(k, H1[0], "mae")), f4(lv(k, H1[1], "mae")), dcell(st), f4(hm["absdiff_early"]),
                         f2(hm["absdiff_gt02_early"]), f4(hm["absdiff_all"])])
        md += table(["setting", f"early MAE {H1[0]}", f"early MAE {H1[1]}", "difference", 
                     "mean abs. difference per query, early", "share > 0.02", "mean abs. difference per query, all n"], hrow)

    # ---- pmix
    md += ["", "## pmix: does the projected loss track the theta error?", "", "dL = L_rec - L_loc at batch t, de = "
           "|theta_rec - theta*| - |theta_loc - theta*| of the same estimates before batch t; only queries where rec fires. "
           "rho = Spearman(dL, de), equal sign = share among the queries without a tie (dL = 0 or de = 0), both per seed, then "
           "averaged; queries and ties: sums over the seeds. full batch: c_t = 1."]
    prow = []
    for k in allset:
        for full in (True, False):
            cells = []
            for w in ("early", "all"):
                t = {s: pmix_track(data[k][s], M[(k, s)][(w, "all")], full) for s in D.seeds}
                nq, nt = (sum(x[y] for x in t.values()) for y in ("n", "ties"))
                if nq:
                    st = {y: agg({s: x[y] for s, x in t.items()}, False) for y in ("rho", "sign")}
                    for y, me in (("rho", "spearman_dL_de"), ("sign", "equal_sign")):
                        add("pmix_track", k, "pmix", me, w, "full" if full else "partial", st[y], nq=nq)
                    add("pmix_track", k, "pmix", "ties", w, "full" if full else "partial", point(nt), nq=nq)
                    cells += [f2(st["rho"]["mean"]), f2(st["sign"]["mean"]), f"{nq} / {nt}"]
                else:
                    cells += ["-"] * 3
            if set(cells) != {"-"} and k not in K0:
                prow.append([k, "full" if full else "partial"] + cells)
    md += table(["setting", "batch", "early: rho", "equal sign", "queries / ties", "all n: rho", "equal sign", "queries / ties"],
                prow)

    # ---- by n
    ns = [f"n{i}" for i in range(1, 7)] + (["n7+"] if any(("n7+" in x[3]) for x in L) else [])
    byr = [r for r in dict.fromkeys(["flat", "original", W, C, "pooled", "oracle-switch"]) if r in rules and r not in SAME]
    md += ["", "## MAE by n (history-eligible queries; rev / first; the other rules in summary.csv)"]
    md += table(["setting", "rule"] + [n.replace("n", "n = ", 1) if n != "n7+" else "n > 6" for n in ns],
                [[k, r + ("*" if oracle(r) else "")]
                 + [" / ".join(f4(lv(k, r, "mae", sp, n)) for sp in ("rev", "first")[k not in RECURRING:]) for n in ns]
                 for k in settings for r in byr])

    # ---- files
    out.mkdir(parents=True, exist_ok=True)
    if a.choose:
        dirty = _git("status", "--porcelain", "--", "calib", "brpc", "docs/notes/v52_spec.md").splitlines()
        rec = dict(version=VERSION, W=W, challenger=C, seeds=D.seeds,
                   scores={r: S[r] for r in rank + [r for r in rules if oracle(r)]},
                   git_commit=_git("rev-parse", "HEAD"), git_uncommitted=dirty, runs=D.info,
                   dirs=dict(dir1=str(a.dir1), dirp=str(a.dirp)), written=datetime.datetime.now().isoformat(timespec="seconds"))
        with open(out / "frozen.json", "x", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
        if dirty:
            print(f"summarize_v52: WARNING: {len(dirty)} uncommitted files in the working tree; the commit in "
                  "frozen.json is not the code of this choice")
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if not math.isfinite(v) else f"{v:.6g}") if isinstance(v, float) else v for k, v in r.items()})
    (out / "tables.md").write_text(re.sub(r"\n{3,}", "\n\n", "\n".join(md)) + "\n", encoding="utf-8")
    if other and (a.choose or fz):
        print(f"summarize_v52: NOTE: the seeds {D.seeds} are not the specification's {list(usual)}")
    print(f"summarize_v52: {mode}; seeds {D.seeds}; W {W}, challenger {C}" + (f"; {verdict}" if fz else ""))
    print(f"wrote {out / 'tables.md'}, {out / 'summary.csv'}" + (f", {out / 'frozen.json'}" if a.choose else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
