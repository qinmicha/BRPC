"""Checks of calib/recall/summarize_v52.py (specification docs/notes/v52_spec.md; workdoc section "v5.2 summary").
    python -m calib.recall.test_summarize_v52 [test ...]          (under a minute; names: only those)

1. metrics: every per-seed number of a seven-query seed worked out by hand (ties, rounding, non-firing, no history, nosim,
   segment end, n > 6);
2. inference: sign-flip p by listing the patterns, the t interval, differences of rounding size as ties;
3. score: the ratio of seed-pooled means (not the mean of the seeds' ratios), equal family weight, no oracle or kappa 0 in the
   choice, ties to the specification's order;
4. conditions: the settings of the specification written out; (a), (b), (c) at and next to their limits;
5. diagnostics: Spearman / equal sign / ties by batch type, the H1 differences and the unit of PlantSim estimates;
6. plant_layout: a PlantSim record by hand, its queries without history appended;
7. end_to_end: synthetic folders of every job: --choose, then --frozen on seed sets where only (a), only (b), only (c) fails,
   or none, and on one whose own best W and challenger are others than the frozen ones; the files written; no inference for
   the two plant1 settings; the kappa 0 jobs outside the conditions;
8. guards: the stops that protect the choice (frozen.json, fresh seeds, run settings) and the comparison (missing, double,
   mislabelled or unequal runs, records against the specification); not the plain input errors (unreadable JSON, git);
9. screens: tiny runs of the two real screens are read, and their numbers equal a plain loop over the raw JSON.
"""
from __future__ import annotations

import csv
import io
import json
import math
import shutil
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from . import borrow_rules as BR
from . import summarize_v52 as Z

RULES = list(BR.RULES_V52)
SET = dict(eps=0.45, beta=1.0, m=6, wflat=0.02, q=0.05)


def near(a, b, tol=1e-12) -> bool:
    return abs(a - b) <= tol * max(1.0, abs(b))


def stops(f, *words) -> None:
    """f() stops the summary with a message that holds the words."""
    try:
        with redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        assert all(w in str(e) for w in words), (words, str(e))
        return
    raise AssertionError(f"not refused: {words}")


# ------------------------------------------------------------------------------------------------ synthetic records
def query(n, visit, loc, hist=True, dtrue=0.1, ct=1.0, N=2, dL=None, de=None, t=0, **R) -> dict:
    """One query; R: rule -> dict(err, hmass, lam, fc); the rules that are not named keep the local estimate."""
    return dict(n=n, visit=visit, loc=loc, hist=hist, dtrue=dtrue if hist else None, ct=ct, N=N, dL=dL, de=de, t=t,
                R={k.replace("__", ":").replace("_", "-"): v for k, v in R.items()})


def entry(q: dict, rule: str) -> dict:
    e = q["R"].get(rule)
    lam = BR.parse_rule(rule)["kind"] in ("mix", "pmix")
    if e is None:
        d = dict(err=q["loc"], est=1.0 + q["loc"], fired=False, hmass=0.0, lam=0.0 if lam else None, fc=q["loc"])
    else:
        d = dict(dict(est=1.0 + e["err"], fired=True, hmass=0.98, lam=0.5 if lam else None, fc=1.0), **e)
    return dict(d, fc=None if q["N"] is None else d["fc"])


def recs_1d(qs) -> list:
    out = []
    for q in qs:
        r = dict(n=q["n"], visit=q["visit"], err_local=q["loc"], dtrue_all=q["dtrue"], no_hist=not q["hist"], N_next=q["N"],
                 c_t=q["ct"], dL=q["dL"], de=q["de"], t=q["t"], theta_star=1.0)
        for rl in RULES:
            e = entry(q, rl)
            r[rl] = dict(err=e["err"], est=e["est"], fc_se=e["fc"], fired=e["fired"], hmass=e["hmass"],
                         **({} if e["lam"] is None else dict(lam=e["lam"])))
        out.append(r)
    return out


def json_1d(setting: str, seed: int, phases: dict) -> dict:
    cond = Z.K0.get(setting, setting)
    return dict(config=dict(design="H", cfg=dict(design="H", **Z.CFG1[cond]), kappa="0" if setting in Z.K0 else "cov-len:4",
                            particles=1024, phases=["reset", "random"],
                            v44=dict(s2="floor", borrow=RULES, borrow_horizon=6, v52=dict({k: SET[k] for k in Z.TUNED}, full=True, lam0=0.5))),
                settings=SET, streams=[dict(seed=seed, phase=ph, borrow=recs_1d(q)) for ph, q in phases.items()])


def rec_plant(setting: str, seed: int, qs) -> dict:
    p, b = Z.SETP[setting]
    h, nh = [q for q in qs if q["hist"]], [q for q in qs if not q["hist"]]
    E = {rl: [entry(q, rl) for q in h] for rl in RULES}
    v = "floor|none"

    def col(x, k):
        return [q[k] for q in x]
    res = {rl: dict(mae=col(x, "err"), est=[[y] for y in col(x, "est")], fc_se=col(x, "fc"), fired=col(x, "fired"),
                    hmass=col(x, "hmass"), lam=col(x, "lam")) for rl, x in E.items()}
    none = dict(queries=dict(n=col(nh, "n"), visit=col(nh, "visit"), N_next=col(nh, "N")),
                res={v: dict(est=[[1.0 + y] for y in col(nh, "loc")], mae=col(nh, "loc"), fc_se=col(nh, "loc"))})
    return dict(label=p + "[SEMI-SYNTHETIC]" * ("replay" in p) + "[B20]" * (b == 20), case=dict(problem=p, batch=b), seed=seed,
                horizon=6, M=1024, M_query=1024, mc_scale=dict(mode="auto"), settings=SET, variants=[dict(name=v)],
                queries=dict(n=col(h, "n"), visit=col(h, "visit")), res={v: dict(flat=dict(mae=col(h, "loc")))},
                borrow=dict(version="v5.2 borrow", rules=list(RULES), lam0=0.5, dsim=0.45, truth=dict(dtrue_all=col(h, "dtrue")),
                            N_next=col(h, "N"), res={v: dict(res, alias_of=None)}, no_hist=none,
                            pmix_diag={v: dict(dL=col(h, "dL"), de=col(h, "de"), c_t=col(h, "ct"))}))


SEVEN = [query(1, "first", 0.9, hist=False, N=2),
       query(1, "first", 0.5, dtrue=1.0, N=2, pmix__1=dict(err=0.6, lam=0.8, hmass=0.49, fc=4.0)),
       query(1, "rev", 0.4, dtrue=0.1, N=2, pmix__1=dict(err=0.1, lam=0.9, hmass=0.49, fc=1.0)),
       query(2, "rev", 0.3, dtrue=0.5, N=None, pmix__1=dict(err=0.31, lam=0.5, hmass=0.49)),
       query(3, "rev", 0.2, dtrue=0.2, N=4),
       query(4, "rev", 0.1, dtrue=0.2, N=2, pmix__1=dict(err=0.3, lam=0.2, hmass=0.49, fc=1.0)),
       query(8, "rev", 0.2, dtrue=0.2, N=None, pmix__1=dict(err=0.2 + 2e-10, lam=0.2, hmass=0.49))]     # Delta 2e-10: a tie
# pmix:1 by hand.  Delta = 0.1, -0.3, 0.01, 0 (not fired) at the four early queries with history
BY_HAND = {("mae", "early", "rev"): (0.1 + 0.31 + 0.2) / 3, ("mae", "early", "first"): 0.6,
           ("mae", "early", "all"): (0.6 + 0.1 + 0.31 + 0.2) / 4, ("mae", "all", "all"): (0.6 + 0.1 + 0.31 + 0.2 + 0.3 + 0.2 + 2e-10) / 6,
           ("mae", "all", "allseg"): (0.9 + 0.6 + 0.1 + 0.31 + 0.2 + 0.3 + 0.2 + 2e-10) / 7, ("mae", "n7+", "rev"): 0.2 + 2e-10,
           ("mae", "early", "nosim"): (0.6 + 0.31) / 2,
           ("mae", "n4", "rev"): 0.3, ("fcrmse", "early", "all"): math.sqrt((4 + 1 + 0.2) / (2 + 2 + 4)),
           ("ntr0", "early", "all"): 2 / 4, ("ntr0", "early", "rev"): 1 / 3, ("ntr02", "early", "all"): 1 / 4,
           ("ntr02", "early", "rev"): 0.0, ("ntr0", "all", "all"): 3 / 6, ("dpos", "all", "rev"): (0.01 + 0.2) / 5, ("dpos", "early", "all"): 0.11 / 4,
           ("dpos", "early", "nosim"): 0.11 / 2, ("fired", "early", "nosim"): 1.0, ("fired", "early", "first"): 1.0,
           ("fired", "early", "rev"): 2 / 3, ("hmass", "early", "rev"): 0.98 / 3, ("lam", "early", "all"): (0.8 + 0.9 + 0.5) / 3}


def test_metrics() -> dict:
    q = Z._queries_1d(recs_1d(SEVEN), RULES)
    Z._check(q, Path("seven"))
    got = Z.levels(q, "pmix:1", Z.masks(q))
    for k, v in BY_HAND.items():
        assert near(got[k], v), (k, got[k], v)
    assert ("mae", "n4", "first") not in got and ("mae", "n4", "nosim") not in got and ("mae", "n5", "all") not in got
    f = Z.levels(q, "flat", Z.masks(q))
    assert f[("ntr0", "early", "all")] == f[("dpos", "all", "all")] == f[("fired", "early", "nosim")] == 0.0
    assert near(f[("mae", "all", "allseg")], 2.6 / 7) and not any(k[0] == "lam" for k in f)
    return dict(numbers=len(BY_HAND))


def test_inference() -> dict:
    assert Z.signflip([1.0, 2.0, 3.0]) == 0.25 and Z.signflip([-1e-9, -2e-9, -3e-9]) == 0.25
    assert Z.signflip([1.0, 2.0, -3.0]) == 1.0 and Z.signflip([0.0, 0.0, 0.0]) == 1.0
    assert Z.signflip([1.0, 1.0, -0.5]) == 0.5               # |sums| 1.5, 2.5, 0.5, 0.5, each twice: 4 of 8 >= 1.5
    assert Z.signflip([1.0, 1.0, 1.0, 1.0]) == 0.125 and math.isnan(Z.signflip([1.0]))
    st = Z.agg({1: 1.0, 2: 2.0, 3: 3.0})
    h = 4.302652729911275 / math.sqrt(3.0)                   # t(0.975, 2), standard deviation 1
    assert st["mean"] == 2.0 and near(st["lo"], 2.0 - h, 1e-9) and near(st["hi"], 2.0 + h, 1e-9) and st["p"] == 0.25
    st = Z.agg({1: 1.0, 2: 2.0, 3: 3.0}, infer=False)
    assert st["mean"] == 2.0 and all(math.isnan(st[k]) for k in ("lo", "hi", "p"))
    d = Z.paired({1: 0.3, 2: 0.5 + 9e-10, 3: 0.7 - 9e-10}, {1: 0.3, 2: 0.5, 3: 0.7})         # rounding: three ties
    st = Z.agg(d)
    assert d == {1: 0.0, 2: 0.0, 3: 0.0} and (st["lo"], st["hi"], st["p"]) == (0.0, 0.0, 1.0)
    d = Z.paired({1: 0.3 + 2e-9, 2: 0.2}, {1: 0.3, 2: 0.5})
    assert 1.9e-9 < d[1] < 2.1e-9 and near(d[2], -0.3)
    return {}


def _L(val) -> dict:
    """Per-seed early MAEs {(setting, rule, mae, early, split): {seed: value}} from val(setting, rule, split, seed)."""
    return {(k, r, "mae", "early", sp): {s: val(k, r, sp, s) for s in (1, 2)}
            for k in [*Z.CFG1, *Z.SETP] for r in RULES for sp in ("all", "rev", "first")}


def test_score() -> dict:
    settings = [*Z.CFG1, *Z.SETP]

    def val(k, r, sp, s):
        if k == "H":
            return {1: 1.0, 2: 3.0}[s] if r == "flat" else 1.0            # pooled ratio 2 / 4; mean of ratios (1 + 1/3) / 2
        return s * (1.0 if r == "flat" or k in Z.CFG1 else 0.8)
    S = Z.scores(_L(val), RULES, settings)["pmix:1"]
    assert S["ratio"]["H"] == 0.5 and near(S["family"]["1-D"], 7.5 / 8) and near(S["family"]["PlantSim"], 0.8)
    assert near(S["score"], (7.5 / 8 + 0.8) / 2)
    one = Z.scores(_L(val), RULES, settings, 2)["pmix:1"]
    assert near(one["ratio"]["H"], 1 / 3) and near(one["score"], ((7 + 1 / 3) / 8 + 0.8) / 2)
    s = {r: dict(score=0.5 if r.startswith(("mix", "pmix", "sgate", "wflat")) else 0.1) for r in RULES}
    assert Z.choose(s) == ("wflat:0", "mix:log:0.1")                      # ties; original, pooled, the oracles never chosen
    s["pmix:4"]["score"] = s["sgate:8"]["score"] = 0.4
    s["wflat:0.51"]["score"] = 0.3
    assert Z.choose(s) == ("wflat:0.51", "pmix:4")
    assert Z.CHALLENGERS == ("mix:log:0.1", "mix:logpt:0.1", "pmix:0.25", "pmix:1", "pmix:4", "sgate:8")
    assert Z.W_RULES == tuple(f"wflat:{w}" for w in ("0", "0.02", "0.1", "0.25", "0.5", "0.51", "0.75", "1"))
    return {}


def test_conditions() -> dict:
    settings = ["H", "P", "H_nr10", "P_nr10", "H_nr18w", "P_nr18w", "H_stairs80", "P_stairs80",
                "plant1-replay_b4", "plant1_b4", "plant1-replay_b20", "plant1_b20"]
    recurring = ["H", "P", "plant1-replay_b4", "plant1-replay_b20"]
    spec = (Z.ROOT / "docs" / "notes" / "v52_spec.md").read_text(encoding="utf-8")
    assert "(b) in each recurring setting (H, P, replay 4 and 20 rows)" in spec and list(Z.RECURRING) == recurring
    assert [*Z.FAMILIES["1-D"], *Z.FAMILIES["PlantSim"]] == settings and Z.FIXED == ("plant1_b4", "plant1_b20")
    assert (Z.VALIDATION, Z.FRESH) == ((1020, 1021, 1022), (1030, 1031, 1032))
    assert Z.TUNED == dict(eps=0.45, beta=1.0, m=6, wflat=0.02)
    x = {}

    def val(k, r, sp, s):
        return x.get((k, r, sp), x.get((r, sp), 1.0))
    x.update({("original", "rev"): 0.25, ("pmix:1", "rev"): 0.5, ("pmix:1", "first"): 1.02})          # at the limits
    L = _L(val)
    S = {"pmix:1": dict(score=0.5), "wflat:0.5": dict(score=0.5)}
    c = Z.conditions(L, S, "pmix:1", "wflat:0.5", settings)
    assert [y["setting"] for y in c["a"]] == settings and [y["setting"] for y in c["b"]] == recurring
    assert all(y["ok"] for y in c["a"] + c["b"]) and not c["c"][0]["ok"]                  # an equal score is not smaller
    x.update({("P_nr10", "pmix:1", "first"): 1.0201, ("P", "pmix:1", "rev"): 0.5001,
              ("H", "original", "rev"): 1.5, ("H", "pmix:1", "rev"): 1.0})                # original worse than flat: 0 needed
    S["pmix:1"]["score"] = 0.4999
    c = Z.conditions(_L(val), S, "pmix:1", "wflat:0.5", settings)
    assert [y["setting"] for y in c["a"] if not y["ok"]] == ["P_nr10"] and c["c"][0]["ok"]
    assert [y["setting"] for y in c["b"] if not y["ok"]] == ["P"] and c["b"][0]["limit"] == 0.0 and c["b"][0]["ok"]
    x[("H", "pmix:1", "rev")] = 1.0001
    assert not Z.conditions(_L(val), S, "pmix:1", "wflat:0.5", settings)["b"][0]["ok"]
    return {}


def test_diagnostics() -> dict:
    d = [(1.0, 0.1, 1.0), (2.0, 0.3, 1.0), (3.0, 0.2, 1.0), (4.0, 0.4, 1.0),                  # ranks 1 2 3 4 / 1 3 2 4: 0.8
         (-1.0, 0.2, 0.5), (1.0, 0.1, 0.5), (0.0, 0.1, 0.5), (-2.0, 0.0, 0.5)]                # partial: 1 of 2 signs, 2 ties
    qs = [query(1 + i % 3, "rev", 0.3, ct=c, dL=a, de=b, original=dict(err=0.2)) for i, (a, b, c) in enumerate(d)]
    qs.append(query(1, "rev", 0.3))                                                       # original does not fire: left out
    q = Z._queries_1d(recs_1d(qs), RULES)
    w = Z.masks(q)[("early", "all")]
    full, part = Z.pmix_track(q, w, True), Z.pmix_track(q, w, False)
    assert full["n"] == 4 and full["ties"] == 0 and near(full["rho"], 0.8) and full["sign"] == 1.0
    assert part["n"] == 4 and part["ties"] == 2 and part["sign"] == 0.5
    # estimates in units of 1 / 2 error unit, theta* = 0: differences 0.25 and 0 over the two firing queries
    qs = [query(1, "rev", 0.5, mix__log__0=dict(err=0.25, est=0.125), wflat__0=dict(err=0.5, est=-0.25)),
          query(1, "first", 0.5, mix__log__0=dict(err=1.0, est=0.5)), query(1, "first", 0.5)]
    for x in qs:
        for rl in RULES:
            if rl not in x["R"]:
                x["R"][rl] = dict(err=0.5, est=0.25, fired=rl == "wflat:0.51" and x is not qs[2])
        x["R"]["mix:log:0"].setdefault("fired", True)
    q = Z._queries_1d(recs_1d(qs), RULES)
    h = Z.h1_check(q, Z.masks(q), Z.est_scale(q))
    assert Z.est_scale(q) == 2.0 and h["n_early"] == 2
    assert h["absdiff_early"] == (0.25 + 0.5) / 2 and h["absdiff_gt02_early"] == 1.0
    return {}


def test_plant_layout() -> dict:
    q = Z._queries_plant(rec_plant("plant1_b4", 1, SEVEN), RULES)
    Z._check(q, Path("plant"))
    got = Z.levels(q, "pmix:1", Z.masks(q))
    assert all(near(got[k], v) for k, v in BY_HAND.items()) and list(q.elig) == [True] * 6 + [False]
    r = rec_plant("plant1_b4", 1, SEVEN)
    r["borrow"]["res"]["floor|none"]["flat"]["est"] = [[1.0, 2.0]] * 6
    stops(lambda: Z._queries_plant(r, RULES), "more than one theta coordinate")
    return {}


# ------------------------------------------------------------------------------------------------ whole folders
FACTOR = {**{r: 0.9 for r in RULES}, "flat": 1.0, "wflat:1": 1.0, "original": 0.7, "wflat:0.02": 0.7, "wflat:0.25": 0.6,
          "pmix:1": 0.55, "sgate:8": 0.8, "oracle-switch": 0.1, "oracle-cand": 0.1}


def stream(setting: str, seed: int, factor) -> list:
    """Queries with the flat error f = 0.1 seed (seeds from 1020 on: 1, 2, ...; kappa 0: 0.5 seed) and err(rule) =
    factor(setting, visit, rule) f, at n = 8 (1-D only) twice that."""
    seed -= 1019 * (seed > 1019)
    f = (0.5 if setting in Z.K0 else 0.1) * seed
    out = [query(1, "first", f, hist=False, t=0)]
    rev = setting in Z.RECURRING or setting in Z.K0
    late = [(8, "first")] * (setting not in Z.SETP)
    for t, (n, visit) in enumerate([(1, "first"), (4, "first")] + [(2, "rev"), (5, "rev")] * rev + late, 1):
        q = query(n, visit, f, t=t, dtrue=1.0 if visit == "first" else 0.1, dL=-1.0, de=-0.1)
        q["R"] = {r: dict(err=factor(setting, visit, r) * f * (1 + (n > 6))) for r in RULES if r not in ("flat", "wflat:1")}
        if seed == 1:
            q["R"]["sgate:8"]["err"] = 0.5 * f                           # the best challenger on seed 1 alone
        out.append(q)
    return out


def write(root: Path, seeds, factor) -> tuple:
    d1, dp = root / "d1", root / "dp"
    d1.mkdir(parents=True, exist_ok=True), dp.mkdir(exist_ok=True)
    for s in seeds:
        for k in [*Z.CFG1, *Z.K0]:
            q = stream(k, s, factor)
            name = f"{Z.K0[k]}__k0_floor" if k in Z.K0 else f"{k}__covlen4_floor"
            (d1 / f"{name}__s{s}.json").write_text(json.dumps(json_1d(k, s, dict(reset=q, random=q))), encoding="utf-8")
        for k in Z.SETP:
            (dp / f"{k}_s{s}.json").write_text(json.dumps(rec_plant(k, s, stream(k, s, factor))), encoding="utf-8")
    return str(d1), str(dp)


def base(setting, visit, rule) -> float:
    return 0.01 if setting in Z.K0 and rule == "pmix:4" else FACTOR[rule]                 # kappa 0 must not enter the choice


def but(**kw):
    """base with other factors; keys <rule>, or <visit>__<setting>__<rule> (: as _, - as X)."""
    ch = {tuple(y.replace("X", "-") for y in k.split("__")): v for k, v in kw.items()}

    def f(setting, visit, rule):
        r = rule.replace(":", "_").replace(".", "p")
        return ch.get((visit, setting, r), ch.get((r,), base(setting, visit, rule)))
    return f


def run(*a) -> str:
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert Z.main([str(x) for x in a]) == 0
    return buf.getvalue()


def _setup(root: Path) -> tuple:
    """Folders with the seeds 1-3 (choice: wflat:0.25 and pmix:1) and 4-6 (pmix:1 is 1.05 x flat at the first visits of
    H_nr10)."""
    d = write(root, (1, 2, 3), base)
    write(root, (4, 5, 6), but(first__H_nr10__pmix_1=1.05))
    return d


def test_end_to_end() -> dict:
    root = Path(tempfile.mkdtemp())
    d1, dp = _setup(root)
    c, common = root / "choice", ["--dir1", d1, "--dirp", dp, "--seeds"]
    run(*common, 1, 2, 3, "--out", c, "--choose")
    fz = json.loads((c / "frozen.json").read_text(encoding="utf-8"))
    assert (fz["W"], fz["challenger"], fz["seeds"]) == ("wflat:0.25", "pmix:1", [1, 2, 3]) and len(fz["git_commit"]) == 40
    want = dict(FACTOR, **{"sgate:8": (0.5 * 0.1 + 0.8 * 0.2 + 0.8 * 0.3) / (0.1 + 0.2 + 0.3)})            # 0.75, not 0.7
    assert set(fz["scores"]) == set(RULES) and all(near(v["score"], want[r], 1e-9) for r, v in fz["scores"].items())
    assert len(fz["scores"]["pmix:1"]["ratio"]) == 12
    txt = (c / "tables.md").read_text(encoding="utf-8")
    assert "IN SAMPLE, NOT A CLAIM" in txt and "Original BRPC" in txt and "ratio of seed-pooled means" in txt
    assert "### H_nr10 (" in txt and "### H_k0" not in txt
    # rows of the csv by hand: flat f = 0.1, 0.2, 0.3; pmix:1 - flat = -0.045, -0.09, -0.135
    rows = list(csv.DictReader((c / "summary.csv").open(encoding="utf-8")))

    def row(**kw):
        x = [r for r in rows if all(r[k] == v for k, v in kw.items())]
        assert len(x) == 1, (kw, len(x))
        return x[0]
    r = row(section="difference", setting="H", rule="pmix:1", ref="flat", window="early", split="rev")
    want = dict(mean=-0.09, s1=-0.045, s2=-0.09, s3=-0.135, p_signflip=0.25)
    assert all(near(float(r[k]), v, 1e-5) for k, v in want.items())
    h = 4.302652729911275 * 0.045 / math.sqrt(3.0)
    assert near(float(r["t_lo"]), -0.09 - h, 1e-5) and near(float(r["t_hi"]), -0.09 + h, 1e-5) and r["n_queries"] == "6"
    cond = [r for r in rows if r["section"].startswith("condition")]
    assert cond and not [r for r in cond if r["rule"].startswith("oracle") or r["setting"] in Z.K0]
    for k in Z.SETP:                                          # no inference on the fixed data, inference on the replay
        r = row(section="difference", setting=k, rule="pmix:1", ref="flat", window="early", split="first")
        assert near(float(r["mean"]), -0.09, 1e-5)
        assert [r[x] == "" for x in ("t_lo", "t_hi", "p_signflip")] == [k in ("plant1_b4", "plant1_b20")] * 3, k
        assert not [x for x in rows if x["setting"] == k and x["t_lo"] + x["p_signflip"] and k in ("plant1_b4", "plant1_b20")]
    # overall MAE with the n = 8 record: (4 x 0.55 + 2 x 0.55) / 5 = 0.66 of f, f = 0.2 on average; without it 0.55
    r = row(section="level", setting="H", rule="pmix:1", metric="mae", window="all", split="all")
    assert near(float(r["mean"]), 0.66 * 0.2, 1e-5) and "| pmix:1 | 0.1100 | 0.1100 | 0.1320 |" in txt
    # kappa 0: f = 1 on average; described, outside the conditions
    r = row(section="kappa0_b", setting="P_k0", rule="pmix:1")
    assert near(float(r["mean"]), 1.0 - 0.55, 1e-5) and near(float(r["limit"]), 2 / 3 * 0.3, 1e-5) and r["pass"] == "yes"
    assert near(float(row(section="kappa0_a", setting="H_k0", rule="pmix:4")["mean"]), 0.01, 1e-5)
    assert "at kappa 0: DESCRIPTIVE" in txt
    assert "| H_k0 | pmix:1 | 0.5500 | 1.0000 | 0.5500 | yes | 0.5500 | 1.0000 | 0.4500 | 0.2000 | yes |" in txt
    # at a glance: at the top, at most 30 lines
    g = txt.split("## At a glance")[1].split("## Conventions")[0]
    assert txt.index("## At a glance") < 600 and len(g.strip().splitlines()) <= 28
    assert "| H | 0.2000 / 0.2000 | 0.1400 / 0.1400 | 0.1200 / 0.1200 | 0.1100 / 0.1100 | 0.1100 (pmix:1) / 0.1100 (pmix:1) " \
           "| 0.0200 / 0.0200 |" in g and "| H_nr10 | - / 0.2000 | " in g and "| score (all visits) | 1.0000 | 0.7000 | 0.6000 |" in g
    r = row(section="original_brpc", setting="H", metric="mae", window="early", split="all")
    assert near(float(r["mean"]), 0.2 - 1.0, 1e-5)
    r = row(section="level", setting="H_k0", rule="flat", metric="mae", window="early", split="all")
    assert near(float(r["mean"]), 1.0, 1e-5)
    # the frozen choice on other seeds
    s = run(*common, 4, 5, 6, "--out", root / "f1", "--frozen", c / "frozen.json")
    assert "(a) FAIL (H_nr10); (b) PASS; (c) PASS -> NO SUCCESS" in s, s
    txt = (root / "f1" / "tables.md").read_text(encoding="utf-8")
    assert "Frozen challenger pmix:1 against the frozen wflat:0.25" in txt and "POST HOC, NOT A CLAIM" in txt
    assert "(c) score pmix:1 0.58125 < score wflat:0.25 0.60000: PASS." in txt          # ((7 x 0.55 + 1.05) / 8 + 0.55) / 2
    assert "| H_nr10 | 0.5250 | 0.5000 | 1.0500 | 1.0200 | FAIL |" in txt          # f = 0.4, 0.5, 0.6
    assert "| H | 0.2750 | 0.5000 | 0.3500 | 0.2250 | 0.1000 | PASS |" in txt
    post = txt.split("POST HOC")[1].split("## Per setting")[0]
    assert "| pmix:1 |" not in post and "oracle" not in post
    assert all(f"| {x} |" in post for x in RULES if not x.startswith("oracle") and x not in ("flat", "pmix:1"))

    def fresh(name, factor, *words) -> str:
        """The verdict of the frozen choice on the seeds 7-9 drawn with other factors; its tables."""
        write(root, (7, 8, 9), factor)
        s = run(*common, 7, 8, 9, "--out", root / name, "--frozen", c / "frozen.json")
        t = (root / name / "tables.md").read_text(encoding="utf-8")
        assert all(w in s for w in words) and all(w in t for w in words), s
        return t
    fresh("all", base, "(a) PASS; (b) PASS; (c) PASS -> SUCCESS")
    fresh("b", but(rev__plant1Xreplay_b20__pmix_1=0.9), "(a) PASS; (b) FAIL (plant1-replay_b20); (c) PASS -> NO SUCCESS")
    fresh("c", but(pmix_1=0.65), "(a) PASS; (b) PASS; (c) FAIL -> NO SUCCESS")
    # others are best there: wflat:0.5 (beats pmix:1: (c) would fail) and pmix:4 (worse than flat at the first visits of P_nr10:
    # (a) would fail); the verdict is that of the frozen pair
    t = fresh("best", but(wflat_0p5=0.5, pmix_4=0.3, first__P_nr10__pmix_4=1.05), "(a) PASS; (b) PASS; (c) PASS -> SUCCESS")
    assert "Smallest on these seeds: wflat:0.5, pmix:4 (post hoc)." in t and "(c) against wflat:0.25 (frozen)." in t
    assert "## Frozen challenger pmix:1 against the frozen wflat:0.25" in t
    assert "(c) score pmix:1 0.55000 < score wflat:0.25 0.60000: PASS." in t
    post = t.split("POST HOC")[1].split("## Per setting")[0]
    assert "| wflat:0.25 | 12/12 | 0.6000 (H) | - | 4/4 | - | reference | no |" in post
    assert "| wflat:0.5 | 12/12 | 0.5000 (H) | - | 4/4 | - | yes (-0.10000) | yes |" in post and "| pmix:4 | 11/12 |" in post
    rows = list(csv.DictReader((root / "best" / "summary.csv").open(encoding="utf-8")))
    assert {r["ref"] for r in rows if r["section"] == "condition_c"} == {"wflat:0.25"}
    assert row(section="condition_c", rule="pmix:1")["pass"] == "yes"
    # one folder alone: an inspection
    s = run("--dirp", dp, "--seeds", 1, 2, 3, "--out", root / "i")
    assert "INSPECTION" in s and "ONE FAMILY ONLY (PlantSim)" in (root / "i" / "tables.md").read_text(encoding="utf-8")
    shutil.rmtree(root)
    return dict(rows=len(rows))


def test_guards() -> dict:
    root = Path(tempfile.mkdtemp())
    d1, dp = _setup(root)
    A, c = ["--dir1", d1, "--dirp", dp, "--seeds", "1", "2", "3"], root / "choice"
    run(*A, "--out", c, "--choose")
    fz = ["--frozen", c / "frozen.json"]
    other = ["--dir1", d1, "--dirp", dp, "--seeds", "4", "5", "6"]
    n = [0]

    def bad(args, *words):
        stops(lambda: Z.main([str(x) for x in args]), *words)
        n[0] += 1

    bad(A + ["--out", c, "--choose"], "exists: the choice is made once")
    bad(A + ["--out", root / "x", *fz], "was chosen on the seeds [1, 2, 3]")
    bad(["--dir1", d1, "--dirp", dp, "--seeds", "3", "4", "--out", root / "x", *fz], "not evaluated on [3]")
    bad(other + ["--out", c, *fz], "the folder of the choice")
    bad(A[2:] + ["--out", root / "x", "--choose"], "need --dir1, --dirp and --seeds")
    bad(A[:4] + ["--out", root / "x", "--choose"], "need --dir1, --dirp and --seeds")
    bad(A[:4] + ["--seeds", "1030", "--out", root / "x"], "only with --frozen")
    bad(A[:4] + ["--seeds", "1030", "--out", root / "x", "--choose"], "only with --frozen")
    bad(A + ["4", "10", "--out", root / "x"], "missing jobs x seeds", "H_k0 [10]", "plant1_b20 [10]")
    bad(["--out", root / "x"], "--dir1 or --dirp")

    def mutate(folder, name, f, *words, args=A, mode=()):
        """The run stops when f changed the JSON (None: the file is gone)."""
        p = Path(folder) / name
        old = p.read_text(encoding="utf-8")
        js = json.loads(old)
        if f is None:
            p.unlink()
        else:
            f(js)
            p.write_text(json.dumps(js), encoding="utf-8")
        bad(args + ["--out", root / "x", *mode], *words)
        p.write_text(old, encoding="utf-8")

    H2, R2 = "H__covlen4_floor__s2.json", "plant1-replay_b20_s2.json"
    mutate(d1, "P_nr18w__covlen4_floor__s3.json", None, "missing jobs x seeds: P_nr18w [3]")
    mutate(dp, R2, None, "missing jobs x seeds: plant1-replay_b20 [2]")
    mutate(d1, H2, lambda j: j["streams"].append(j["streams"][0]), "a stream twice")
    mutate(d1, H2, lambda j: j["streams"].pop(), "in the phases")
    mutate(d1, H2, lambda j: [s.update(seed=1) for s in j["streams"]], "expected seed 2")
    mutate(dp, R2, lambda j: j.update(seed=1), "the run is plant1-replay_b20 seed 1")
    twin = json.loads((Path(dp) / "plant1_b4_s1.json").read_text(encoding="utf-8"))
    mutate(dp, "plant1_b4_s2.json", lambda j: (j.clear(), j.update(twin, seed=2)), "the seeds 1 and 2 are the same stream")
    mutate(d1, H2, lambda j: j["config"].update(particles=512), "particles 512 / 1024")
    mutate(dp, R2, lambda j: j["borrow"]["rules"].pop(), "rules")
    mutate(d1, H2, lambda j: j["config"]["cfg"].update(no_reuse=0.3), "not a setting of the specification")
    mutate(d1, H2, lambda j: j["config"].update(kappa="0"), "the run is H_k0")
    mutate(dp, R2, lambda j: j["case"].update(batch=4), "not a setting of the specification")
    mutate(d1, H2, lambda j: j["streams"][0]["borrow"][0]["pooled"].update(err=0.1), "pooled", "is not the local estimate")
    mutate(d1, H2, lambda j: j["streams"][0]["borrow"][1]["wflat:0.02"].update(err=0.1), "wflat:0.02 is not original")
    mutate(d1, H2, lambda j: j["streams"][0]["borrow"][1]["pmix:1"].update(err=None), "non-finite")
    mutate(d1, "H__k0_floor__s2.json", lambda j: j["streams"][0]["borrow"][1].update(theta_star=2.0),
           "H_k0: not the streams of H")
    shutil.copy(Path(d1) / H2, Path(d1) / "H__again__s2.json")
    bad(A + ["--out", root / "x"], "H seed 2: a stream twice")
    (Path(d1) / "H__again__s2.json").unlink()
    # every run with 512 particles: an inspection names it, a choice and a frozen evaluation refuse it
    for p in list(Path(d1).glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        j["config"]["particles"] = 512
        p.write_text(json.dumps(j), encoding="utf-8")
    run(*A, "--out", root / "insp")
    txt = (root / "insp" / "tables.md").read_text(encoding="utf-8")
    assert "NOT the specification's run settings: 1-D: particles = 512" in txt
    bad(A + ["--out", root / "x", "--choose"], "not the specification's runs")
    bad(other + ["--out", root / "x", *fz], "not the specification's runs")
    # the method's constants, set alike in every place a file records them
    def retune(folder, pattern, key, value):
        for p in Path(folder).glob(pattern):
            j = json.loads(p.read_text(encoding="utf-8"))
            j["settings"][key] = value
            if key in Z.TUNED and "config" in j:
                j["config"]["v44"]["v52"][key] = value
            elif key == "eps":
                j["borrow"]["dsim"] = value
            p.write_text(json.dumps(j), encoding="utf-8")

    d1, dp = _setup(root / "again")
    other[1], other[3] = d1, dp
    one = ["--dir1", d1, "--dirp", dp, "--seeds", "1", "--out", root / "x"]
    for k, v, old in (("eps", 0.4, 0.45), ("beta", 2.0, 1.0), ("m", 5, 6), ("wflat", 0.1, 0.02)):
        retune(d1, "*__s1.json", k, v)
        bad(one, "the two folders differ")
        retune(dp, "*_s1.json", k, v)
        bad(one + ["--choose"], "not the specification's runs", f"1-D: {k} = {v}", f"PlantSim: {k} = {v}")
        retune(d1, "*__s1.json", k, old), retune(dp, "*_s1.json", k, old)
    mutate(d1, H2, lambda j: j["config"]["v44"]["v52"].update(wflat=0.1), "are not those of the rules", args=other[:4] + ["--seeds", "2"])
    mutate(dp, R2, lambda j: j["borrow"].update(dsim=0.4), "eps 0.45 in the settings, 0.4 in", args=other[:4] + ["--seeds", "2"])
    retune(d1, "*_s[456].json", "q", 0.1), retune(dp, "*_s[456].json", "q", 0.1)      # another constant than at the choice
    bad(other + ["--out", root / "x", *fz], "differ from those of the choice")
    # a frozen.json that is not the choice of its own scores
    good = json.loads((c / "frozen.json").read_text(encoding="utf-8"))

    def forged(words, f, seeds=("4", "5", "6")):
        j = json.loads(json.dumps(good))
        f(j)
        (root / "forged.json").write_text(json.dumps(j), encoding="utf-8")
        bad(other[:5] + [*seeds, "--out", root / "x", "--frozen", root / "forged.json"], *words)
    no = ["are not the smallest of its own scores"]
    forged(no, lambda j: j.update(W="wflat:0.5"))
    forged(no, lambda j: j.update(challenger="pmix:4"))
    forged(no, lambda j: j["scores"]["mix:log:0.1"].update(score=j["scores"]["pmix:1"]["score"]))      # a tie: the earlier one
    forged(no, lambda j: j["scores"]["wflat:0.1"].update(score=0.1))
    forged(["not a frozen choice"], lambda j: j["scores"].pop("sgate:8"))
    # the fresh seeds (synthetic files under their numbers)
    f1, fp = write(root / "new", (1020, 1021, 1022, 1030, 1031, 1032), base)
    N = ["--dir1", f1, "--dirp", fp]
    load, Z.load = Z.load, None                                                     # refused before a file is read
    bad(N + ["--out", root / "x"], "fresh seeds [1030, 1031, 1032] in the folders: name the seeds")
    bad(N[2:] + ["--out", root / "x"], "fresh seeds [1030, 1031, 1032] in the folders: name the seeds")
    Z.load = load
    bad(N + ["--seeds", "1030", "1031", "1032", "--out", root / "x", *fz], "the fresh seeds need the choice of [1020, 1021, 1022]")
    run(*N, "--seeds", 1020, 1021, "--out", root / "two", "--choose")
    bad(N + ["--seeds", "1030", "1031", "1032", "--out", root / "x", "--frozen", root / "two" / "frozen.json"],
        "chosen on the seeds [1020, 1021]", "the fresh seeds need the choice")
    run(*N, "--seeds", 1020, 1021, 1022, "--out", root / "val", "--choose")
    s = run(*N, "--seeds", 1030, 1031, 1032, "--out", root / "fresh", "--frozen", root / "val" / "frozen.json")
    assert "-> SUCCESS" in s and "NOTE" not in s + (root / "fresh" / "tables.md").read_text(encoding="utf-8")
    # files that are something else
    A = ["--dir1", f1, "--dirp", fp, "--seeds", "1020"]
    H0, R0 = "H__covlen4_floor__s1020.json", "plant1-replay_b20_s1020.json"
    mutate(f1, H0, lambda j: j["config"]["v44"].pop("v52"), "not a quick_theta_screen JSON of a v5.2 run", args=A)
    mutate(fp, R0, lambda j: j["borrow"].update(version="v4.5 borrow"), "not one dim_screen record of a v5.2 run", args=A)
    mutate(f1, H0, lambda j: j["streams"][0]["borrow"][1]["flat"].update(fired=True), "flat fires", args=A)
    mutate(f1, H0, lambda j: j["streams"][0]["borrow"][1].update(dtrue_all=None), "without dtrue_all", args=A)
    bad(["--dir1", root / "none", "--out", root / "x"], "no such folder")
    (Path(fp) / "notes.json").write_text("{}", encoding="utf-8")
    bad(A + ["--out", root / "x"], "notes.json: not named")
    (root / "no.json").write_text('{"version": "v5.2 summary"}', encoding="utf-8")
    bad(other + ["--out", root / "x", "--frozen", root / "no.json"], "not a frozen choice")
    assert not (root / "x").exists()                                                # a stopped run writes nothing
    shutil.rmtree(root)
    return dict(refusals=n[0])


# ------------------------------------------------------------------------------------------------ the screens themselves
def test_screens() -> dict:
    """Few particles, the real programs: the files are read, and the numbers are those of a loop over the raw JSON."""
    from . import dim_screen, quick_theta_screen
    root = Path(tempfile.mkdtemp())
    a, b = root / "P_nr10__covlen4_floor__s10.json", root / "plant1_b20_s10.json"
    with redirect_stdout(io.StringIO()):
        quick_theta_screen.main(("--seeds 10 --design H --cfg partial_share=1.0 no_reuse=0.45 --n_segments 10 --kappa cov-len:4 "
                                 "--s2 floor --v44 --steps --priors distance all flat --particles 16 --borrow v52 "
                                 "--borrow_horizon 6 --borrow_full --json").split() + [str(a)])
        dim_screen.main(("--real plant1 --real_batch 20 --seeds 10 --s2 floor --particles 32 --M_query 32 --mc_scale auto "
                         "--horizon 6 --borrow v52 --json").split() + [str(b)])
    (root / "p").mkdir()
    b = b.rename(root / "p" / b.name)
    q1 = Z.load_1d(str(root), [10])[0]["P_nr10"][10]
    qp = Z.load_plant(str(root / "p"), None)[0]["plant1_b20"][10]
    recs = [r for st in json.loads(a.read_text(encoding="utf-8"))["streams"] for r in st["borrow"]]
    rec = json.loads(b.read_text(encoding="utf-8"))
    br, Q = rec["borrow"], rec["queries"]
    for rl in RULES:
        g, gp = Z.levels(q1, rl, Z.masks(q1)), Z.levels(qp, rl, Z.masks(qp))
        e = [r for r in recs if r["n"] <= 3 and not r["no_hist"]]
        fc = [r for r in e if r["N_next"] is not None]
        ns = [r for r in e if r["dtrue_all"] > 0.45]
        want = {("mae", "early", "all"): sum(r[rl]["err"] for r in e) / len(e),
                ("mae", "all", "allseg"): sum(r[rl]["err"] for r in recs) / len(recs),
                ("ntr02", "early", "all"): sum(r[rl]["err"] - r["err_local"] > 0.02 for r in e) / len(e),
                ("fcrmse", "early", "all"): math.sqrt(sum(r[rl]["fc_se"] for r in fc) / sum(r["N_next"] for r in fc)),
                ("fired", "early", "nosim"): sum(r[rl]["fired"] for r in ns) / len(ns)}
        assert all(near(g[k], v, 1e-9) for k, v in want.items()), rl
        R = br["res"]["floor|none"]
        i = [j for j, n in enumerate(Q["n"]) if n <= 3]
        nh = br["no_hist"]["res"]["floor|none"]["mae"]
        want = {("mae", "early", "all"): sum(R[rl]["mae"][j] for j in i) / len(i),
                ("mae", "all", "allseg"): (sum(R[rl]["mae"]) + sum(nh)) / (len(Q["n"]) + len(nh)),
                ("ntr0", "early", "all"): sum(R[rl]["mae"][j] > R["flat"]["mae"][j] for j in i) / len(i),
                ("hmass", "early", "first"): sum(R[rl]["hmass"][j] for j in i) / len(i)}
        assert all(near(gp[k], v, 1e-9) for k, v in want.items()), rl
    shutil.rmtree(root)
    return dict(queries_1d=len(recs), queries_plant=len(Q["n"]) + len(nh), minutes_per_unit=round(Z.est_scale(qp), 3))


TESTS = (test_metrics, test_inference, test_score, test_conditions, test_diagnostics, test_plant_layout, test_end_to_end,
         test_guards, test_screens)

if __name__ == "__main__":
    names = [a if a.startswith("test_") else "test_" + a for a in sys.argv[1:]]
    unknown = set(names) - {f.__name__ for f in TESTS}
    if unknown:
        sys.exit(f"unknown tests {sorted(unknown)}: {', '.join(f.__name__ for f in TESTS)}")
    for f in TESTS:
        if names and f.__name__ not in names:
            continue
        t0 = time.time()
        r = f()
        print(f"{f.__name__}: ok ({time.time() - t0:.0f}s)", r if r else "", flush=True)
