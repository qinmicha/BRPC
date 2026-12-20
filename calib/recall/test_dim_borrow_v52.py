"""Checks of the v5.2 "negative transfer" rules in the dim screen (calib/recall/dim_borrow.py, --borrow v52; docs/notes/
v52_spec.md).  Run from the repository root:

    python -m calib.recall.test_dim_borrow_v52                  # or the named ones: ... t_pmix t_no_hist

One line per check; exits 1 on the first failure; about a minute.  The formulas of calib/recall/borrow_rules.py have
their own checks; here every rule's prior, trust weight and estimate is recomputed beside the screen, on short PlantSim
streams (dtheta = 1) and on a stream with a 2-D theta and partial windows (alpha_s < 1).  t_same_as_v51 runs the code of
the tag recall-v5.1 beside this one: a copy made with git archive, or the folder BRPC_V51_DIR.  The seeds (900 and up)
are neither the study's validation seeds nor its fresh ones."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from . import borrow_rules as BR
from . import dim_borrow as B
from . import dim_screen as D
from .dim_borrow_summarize import borrow_mismatch
from .test_dim_borrow import ok, short

SPEC = ("original flat pooled last wflat:0 wflat:0.02 wflat:0.1 wflat:0.25 wflat:0.5 wflat:0.51 wflat:0.75 wflat:1 "
        "mix:log:0 mix:log:0.1 mix:logpt:0.1 pmix:0.25 pmix:1 pmix:4 sgate:8 sgate:all oracle-switch oracle-cand").split()
ORACLES = ("oracle-switch", "oracle-cand")
PMIX = {"pmix:0.25": 0.25, "pmix:1": 1.0, "pmix:4": 4.0}
PLANT, ADDSIN = "floor|none", "floor|mean"


class Cap(B.Borrow):
    """Borrow that keeps, per query, the hook's arguments and every filter it ran by (flat weight, batches, weights)."""

    def __init__(self, rules, trace=False):
        super().__init__(rules)
        self.trace, self.log, self._runs = trace, [], {}

    def run(self, cache, pf, a, w, flat_only, tau, t, wf=None):
        out = super().run(cache, pf, a, w, flat_only, tau, t, wf=wf)
        k = ("loc",) if flat_only else (self.S["wflat"] if wf is None else wf, tuple(map(int, a)), tuple(map(float, w)))
        self._runs[k] = out
        return out

    def query(self, fusers, ents, n, tau, t, D2, g, same, th_star_t):
        self._runs = {}
        super().query(fusers, ents, n, tau, t, D2, g, same, th_star_t)
        self.log.append(dict(ents=ents.copy(), n=n, tau=tau, t=t, D2=D2.copy(), g=g, runs=self._runs))


def addsin(seed, nseg=7):
    fam = D.AddSinFamily(2, 2)
    st = D.make_dim_stream(seed, D.DimCfg(dx=2, dth=2, K=4, n_confusable=1, n_segments=nseg), fam)
    st.label = "addsin2x2_fixed20"
    return st


def screen(st, rules, M=128, Mq=None, horizon=6, sources=D.SOURCES, kappa=4.0, trace=False):
    """(record, Cap or None, {name: fuser}) of one stream; --cov none for PlantSim, mean for the 2-D family."""
    S = D.load_settings()
    bw = Cap(rules, trace=trace) if rules else None
    plant = st.fam.kind == "plant"
    if bw is not None:
        orig = bw.setup
        bw.setup = lambda **kw: (orig(**kw), setattr(bw, "fusers", kw["fusers"]))[0]
    rec = D.screen_stream(st, S, M=M, horizon=horizon, s2_modes=("floor",), cov_modes=("none",) if plant else ("mean",),
                          kappa=kappa, seed=st.seed, phase="real" if plant else "reset", sources=sources,
                          M_query=M if Mq is None else Mq, borrow=bw)
    return rec, bw


def col(b, v, rl, k):
    return np.array([np.nan if x is None else x for x in b["res"][v][rl][k]], float)


# ------------------------------------------------------------------------------------------------ rules
def t_rules():
    ok("--borrow v52 = the 22 rules of the specification, in its order", B.expand(["v52"]) == SPEC and len(SPEC) == 22)
    al = B.expand(["all"])
    ok("--borrow all keeps its 16 rules, none of v5.2", len(al) == 16 and not B.Borrow(["all"]).v52 and B.Borrow(["v52"]).v52)
    ok("v52 inside a comma list and beside all; each rule once",
       B.expand(["strict:0.30,v52"]) == ["original", "strict:0.30"] + SPEC[1:] and len(B.expand(["all", "v52"])) == 16 + 18)
    bad = []
    for s in ("wflat:1.01", "wflat:-0.1", "wflat:nan", "pmix:0", "pmix:-1", "sgate:0", "sgate:2.5", "pooled:1", "v53"):
        try:
            B.expand([s])
            bad.append(s)
        except ValueError:
            pass
    ok("unknown or out-of-range rules refused", not bad, " ".join(bad))
    ok("rules with lambda: mix:* and pmix:*", [r for r in SPEC if B.has_lambda(r)] == [r for r in SPEC if "mix:" in r])


# ------------------------------------------------------------------------------------------------ old runs unchanged
def strip(x):
    """A record without its run times."""
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k != "seconds"}
    return [strip(v) for v in x] if isinstance(x, list) else x


def t_same_as_v51():
    """The command line without a v5.2 rule: JSON and text of the code at tag recall-v5.1, apart from the run times."""
    jobs = [("no --borrow", "--real plant1-replay --real_batch 20 --seeds 901 --particles 96 --M_query 96 --horizon 3"),
            ("--borrow all", "--real plant1 --real_batch 20 --seeds 901 --s2 floor --particles 96 --M_query 96 --horizon 6 "
                             "--borrow all"),
            ("2-D theta, original mix:log:0 strict:0.30",
             "--dx 2 --dtheta 2 --n_segments 5 --seeds 901 --s2 floor --particles 96 --M_query 256 --horizon 4 "
             "--borrow original mix:log:0 strict:0.30")]
    code = ("import json, sys\nfrom calib.recall import dim_screen as D\nprint(D.__file__)\n"
            "for i, a in enumerate(json.loads(sys.argv[1])):\n"
            "    print('job', i); D.main(a.split() + ['--json', f'{sys.argv[2]}{i}.json'])")
    with tempfile.TemporaryDirectory() as td:
        old = Path(os.environ["BRPC_V51_DIR"]) if os.environ.get("BRPC_V51_DIR") else Path(td) / "v51"
        if not old.exists():
            old.mkdir()
            tar = subprocess.run(["git", "-C", str(D.ROOT), "archive", "recall-v5.1", "calib", D.TUNED, "physical_data.csv",
                                  "factory_aggregated.npz", "nn_std.bundle.joblib"], stdout=subprocess.PIPE, check=True)
            subprocess.run(["tar", "-x", "-C", str(old)], input=tar.stdout, check=True)
        one = dict.fromkeys(("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"), "1")
        ps = []
        for nm, root in (("old", old), ("new", D.ROOT)):       # the same arguments, so the same argv in the records
            (Path(td) / nm).mkdir()
            ps.append(subprocess.Popen([sys.executable, "-c", code, json.dumps([a for _, a in jobs]), "r"], cwd=Path(td) / nm,
                                       env=dict(os.environ, PYTHONPATH=str(root), **one), text=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        outs = [p.communicate() for p in ps]
        if any(p.returncode for p in ps):
            print("\n".join(e[-1500:] for _, e in outs))
        files = [o.splitlines()[0] if o else "" for o, _ in outs]
        ok("both codes ran, each from its own tree", not any(p.returncode for p in ps)
           and [Path(f).resolve().parents[2] for f in files] == [old.resolve(), D.ROOT.resolve()] and old.resolve() != D.ROOT.resolve())
        for i, (nm, _) in enumerate(jobs):
            a, b = (json.loads((Path(td) / w / f"r{i}.json").read_text(encoding="utf-8")) for w in ("old", "new"))
            ok(f"{nm}: JSON = the code at recall-v5.1 (key order included, run times apart)",
               json.dumps(strip(a)) == json.dumps(strip(b)) and "seconds" in a, f"{len(json.dumps(strip(a)))} characters")
        txt = [re.sub(r"(seconds |; )[\d.]+( s\))?", r"\1T\2", "\n".join(o.splitlines()[1:])) for o, _ in outs]
        ok("... and the printed text, run times apart", txt[0] == txt[1] and txt[0].count("MAE") > 20)


# ------------------------------------------------------------------------------------------------ identities
def t_identities():
    st = short("plant1-replay", 902, 4, 6)
    r0, _ = screen(st, None)
    r, bw = screen(st, ["v52"])
    r4, _ = screen(st, ["original", "mix:log:0", "mix:log:0.1", "mix:logpt:0.1"])
    b, v, n = r["borrow"], PLANT, np.array(r["queries"]["n"])
    src = {p: np.array(r["res"][v][p]["mae"], float) for p in D.SOURCES}
    js = lambda x: json.dumps(D._clean(dict(queries=x["queries"], res=x["res"])))
    ok("--borrow v52 leaves the sources and their query list unchanged", js(r0) == js(r))
    fired = {rl: np.array(b["res"][v][rl]["fired"], bool) for rl in SPEC}
    f = fired["original"]
    ok("the stream has queries with and without a match, revisits and first visits",
       0 < f.sum() < len(f) and len(set(r["queries"]["visit"])) == 2, f"{int(f.sum())} of {len(f)} fired")
    keys = ("est", "mae", "rmse", "fired", "k", "wtrue", "ess_end", "hmass", "fc_se")
    same = lambda a, c, ks: all(D._clean(b["res"][v][a][k]) == D._clean(b["res"][v][c][k]) for k in ks)
    ok("wflat:0.02 = original, every field", same("wflat:0.02", "original", keys + ("lam",)))
    est = ("est", "mae", "rmse", "ess_end", "fc_se")
    ok("wflat:1 = flat, every field: no history in its prior, so it never fires", same("wflat:1", "flat", keys + ("lam",)))
    qs = [q for q in bw.log if q["g"]]
    own = [B.Borrow.run(bw, {}, bw.fusers[v][0], q["ents"][q["g"]["pos"]], q["g"]["w"], False, q["tau"], q["t"], wf=1.0) for q in qs]
    ok("... and the prior (1 - W) history + W U at W = 1, sampled as such, gives those numbers",
       all(np.array_equal(o["est"], q["runs"][("loc",)]["est"]) for o, q in zip(own, qs)), f"{len(qs)} queries")
    ok("flat = the source flat; pooled = the source all-always; original = the source distance (flat without a match)",
       np.array_equal(col(b, v, "flat", "mae"), src["flat"]) and np.array_equal(col(b, v, "pooled", "mae"), src["all-always"])
       and np.array_equal(col(b, v, "original", "mae"), np.where(f, src["distance"], src["flat"])))
    old, num = r4["borrow"]["res"][v], lambda x: np.array(x, float)
    ok("original and mix:* as in a run without v5.2 rules (the new fields are added beside the old ones); mix:log:0, whose "
       "lambda is another sum there, up to rounding",
       all(D._clean(old[rl][k]) == D._clean(b["res"][v][rl][k])
           or rl == "mix:log:0" and np.allclose(num(old[rl][k]), num(b["res"][v][rl][k]), rtol=1e-9, atol=1e-12, equal_nan=True)
           for rl in r4["borrow"]["rules"] for k in old[rl])
       and r4["borrow"]["version"] == "v4.5 borrow" and "no_hist" not in r4["borrow"])
    always = ("pooled", "last", "sgate:8", "sgate:all", "oracle-cand")
    ok("firing: flat and wflat:1 never; pooled, last, sgate, oracle-cand always; the other wflat, mix, pmix with original",
       not fired["flat"].any() and all(fired[rl].all() for rl in always)
       and all(np.array_equal(fired[rl], f) for rl in SPEC if rl.split(":")[0] in ("wflat", "mix", "pmix") and rl != "wflat:1"))
    hm = {rl: col(b, v, rl, "hmass") for rl in SPEC}
    lam_max = 1.0 / (1.0 + math.exp(-0.45 ** 2))
    mixes = [rl for rl in SPEC if "mix:" in rl]
    ok("history mass: 0 where not fired, 1 - W for wflat:W, 0.49 for mix and pmix (the mixture prior's, as wflat:0.51), 0.98 "
       f"for original, pooled, last and the oracles, in (0, {lam_max:.4f}] for sgate",
       all(np.all(hm[rl][~fired[rl]] == 0.0) for rl in SPEC)
       and all(np.allclose(hm[rl][f], 1.0 - float(rl[6:]), atol=1e-15) for rl in SPEC if rl.startswith("wflat:"))
       and all(np.allclose(hm[rl], hm["wflat:0.51"], atol=1e-15) for rl in mixes)
       and all(np.allclose(hm[rl][fired[rl]], 0.98, atol=1e-15) for rl in SPEC if not rl.startswith(("wflat:", "sgate:"))
               and rl not in mixes)
       and all(np.all((hm[rl] > 0) & (hm[rl] <= lam_max + 1e-12)) for rl in ("sgate:8", "sgate:all")))
    lam = {rl: col(b, v, rl, "lam") for rl in SPEC}
    ok("lam: in [0, 1] for mix and pmix, 0 where rec does not fire; nan for every other rule",
       all((np.all((lam[rl] >= 0) & (lam[rl] <= 1)) and np.all(lam[rl][~f] == 0.0)) if "mix:" in rl
           else np.all(np.isnan(lam[rl])) for rl in SPEC))
    e_f, e_o = col(b, v, "flat", "mae"), col(b, v, "original", "mae")
    ok("oracle-switch: the smaller error of flat and original at every query, history used iff original is strictly better",
       np.array_equal(col(b, v, "oracle-switch", "mae"), np.minimum(e_f, e_o)) and np.array_equal(fired["oracle-switch"], e_o < e_f)
       and 0 < fired["oracle-switch"].sum() < f.sum(), f"original better at {int((e_o < e_f).sum())} of {int(f.sum())} fired")
    ok("sgate:8 and sgate:all differ where there are more than 8 candidates and agree otherwise",
       np.array_equal(np.array(b["res"][v]["sgate:8"]["k"]), np.minimum(8, r["queries"]["n_cand"]))
       and all((b["res"][v]["sgate:8"]["est"][q] == b["res"][v]["sgate:all"]["est"][q]) == (c <= 8)
               for q, c in enumerate(r["queries"]["n_cand"])))


class Loud(Cap):
    """Cap whose filters report their log predictive values 100 times as large: log odds that saturate and come back (at
    the true size they reach 39 on the stream below, and lambda rounds to 1 above 37)."""

    def _step(self, *a, **kw):
        return tuple(100.0 * x for x in super()._step(*a, **kw))


def t_unshared_mix():
    """mix:log:0 in a v5.2 run: lambda from accumulated log odds; a share, and a run without v5.2 rules, keep the recursion
    of lambda itself, which never leaves a lambda that has rounded to 1."""
    rec, loc = [(50.0,) * 3, (-60.0,) * 3], [(0.0,) * 3] * 2
    got = [B.lam_after(rec, loc, u, a, log_odds=o) for o in (False, True)
           for u, a in (("log", 0.0), ("logpt", 0.0), ("log", 0.1))]
    ok("log odds +50 then -60: the recursion stays at 1, the accumulated log odds give expit(-10); with a share the same",
       got[:2] == [1.0, 1.0] and np.allclose(got[3:5], 1 / (1 + math.exp(10.0)), rtol=1e-12) and got[2] == got[5] < 0.06,
       " ".join(f"{x:.3g}" for x in got))
    st, S, out = addsin(900, 12), D.load_settings(), {}
    for nm, rules in (("v5.2", ["mix:log:0", "mix:log:0.1", "flat"]), ("v4.5", ["mix:log:0", "mix:log:0.1"])):
        bw = Loud(rules)
        r = D.screen_stream(st, S, M=64, horizon=6, s2_modes=("floor",), cov_modes=("mean",), kappa=4.0, seed=st.seed,
                            phase="reset", M_query=64, borrow=bw)
        rows = []
        for i, q in enumerate(bw.log):
            if not q["g"]:
                continue
            a = q["runs"][(S["wflat"], tuple(map(int, q["ents"][q["g"]["pos"]])), tuple(map(float, q["g"]["w"])))]["steps"]
            z = q["runs"][("loc",)]["steps"]
            lo = sum(x[0] - y[0] for x, y in zip(a, z))
            path = [float(BR.lambda_path([x[0] for x in a], [y[0] for y in z], share=h)[-1]) for h in (0.0, 0.1)]
            rows.append([1 / (1 + math.exp(-lo)) if lo > -700 else 0.0, *path]
                        + [r["borrow"]["res"][ADDSIN][rl]["lam"][i] for rl in ("mix:log:0", "mix:log:0.1")])
        out[nm] = np.array(rows)
    new, old = out["v5.2"], out["v4.5"]
    stuck = np.abs(new[:, 0] - new[:, 1]) > 0.5
    ok("a run with a v5.2 rule: lam of mix:log:0 = expit(the summed log odds), also where the recursion sticks",
       np.allclose(new[:, 3], new[:, 0], rtol=1e-9, atol=1e-12) and stuck.any(), f"{stuck.sum()} of {len(new)} stuck")
    ok("mix:log:0.1 there, and both in a run without v5.2 rules: the recursion, to the last bit",
       np.array_equal(new[:, 4], new[:, 2]) and np.array_equal(old[:, 3:], old[:, 1:3]) and len(old) == len(new))


def t_mix_is_wflat():
    """Two independent routes to one law: without a share, mix:log mixes the filters of rec = 0.98 H + 0.02 U and of U
    (lambda_0 = 0.5), which is the filter of 0.49 H + 0.51 U = wflat:0.51 up to the particles' noise.  The gap falls
    with the particles; those to wflat:0.25 and to mix:log:0.1 (with a share) do not."""
    for mk, v, hz in ((lambda: short("plant1-replay", 902, 4, 6), PLANT, 2), (lambda: addsin(905), ADDSIN, 4)):
        gap = {}
        for Mq in (256, 16384):
            st = mk()
            b = screen(st, ["wflat:0.51", "wflat:0.25", "mix:log:0", "mix:log:0.1"], Mq=Mq, horizon=hz,
                       sources=("distance", "flat"))[0]["borrow"]
            f = np.array(b["res"][v]["original"]["fired"], bool)
            e = {rl: np.array(b["res"][v][rl]["est"])[f] for rl in b["rules"]}
            gap[Mq] = [float(np.abs(e["mix:log:0"] - e[rl]).mean()) * st.fam.err_scale
                       for rl in ("wflat:0.51", "wflat:0.25", "mix:log:0.1")]
        a, z = gap[256], gap[16384]
        ok(f"{st.label}: mix:log:0 -> wflat:0.51 as the particles grow, not -> wflat:0.25 or mix:log:0.1",
           z[0] < a[0] / 2.5 and z[0] < 0.6 * min(z[1:]), f"{int(f.sum())} fired queries, gaps at 256 / 16384 particles: "
           + ", ".join(f"{x:.5f} / {y:.5f}" for x, y in zip(a, z)))


# ------------------------------------------------------------------------------------------------ priors by hand
def by_hand(q, S, th, d_best):
    """Rule -> (batches, weights, flat weight) at one query from the distances alone (plain loops; None = local)."""
    D2, ents, n, tau, g = q["D2"], [int(a) for a in q["ents"]], q["n"], q["tau"], q["g"]
    out = {"last": ([tau - 1], [1.0], 0.02), "flat": None, "oracle-cand": ([ents[d_best]], [1.0], 0.02)}
    for K, lab in ((8, "sgate:8"), (len(ents), "sgate:all")):
        pos = sorted(range(len(ents)), key=lambda i: (D2[i], i))[:K]
        mean_k = sum(math.exp(-S["beta"] * D2[i]) for i in pos) / len(pos)
        lam = mean_k / (mean_k + math.exp(-S["beta"] * S["eps"] ** 2))
        om = [math.exp(-S["beta"] * n * D2[i]) for i in pos]
        out[lab] = ([ents[i] for i in pos], [o / sum(om) for o in om], 1.0 - lam)
    inQ = [i for i in range(len(ents)) if D2[i] <= S["eps"] ** 2]
    for W in (0, 0.1, 0.25, 0.5, 0.51, 0.75, 1):
        if not inQ:
            out[f"wflat:{W}"] = None
            continue
        om = np.array([math.exp(-S["beta"] * n * (D2[i] - min(D2))) for i in inQ])
        om /= om.sum()
        keep = [i for i in np.argsort(-om)[:32] if om[i] >= 1e-4]
        out[f"wflat:{W}"] = ([ents[inQ[i]] for i in keep], [om[i] / om[keep].sum() for i in keep], float(W))
    return out


def cand_by_truth(st, q):
    """oracle-cand by loops: the smallest mean over r of the summed squared distance; among ties (every window of the
    current regime on PlantSim) the candidate of smallest D_n, which is the response rank."""
    ds = []
    for a in q["ents"]:
        d = 0.0
        for r in range(q["n"]):
            x, y = st.batches[q["tau"] + r]["th"], st.batches[int(a) + r]["th"]
            d += sum((float(x[k]) - float(y[k])) ** 2 for k in range(len(x))) / q["n"]
        ds.append(d)
    return min((i for i, d in enumerate(ds) if d <= min(ds) + 1e-12), key=lambda i: (q["D2"][i], i))


def t_priors():
    """Every prior rebuilt by hand from the distances and run through the screen's own prior_sample and filter_from."""
    S = D.load_settings()
    for st, v, hz in ((short("plant1-replay", 902, 4, 6), PLANT, 6), (addsin(905), ADDSIN, 4)):
        rec, bw = screen(st, ["v52"], Mq=200, horizon=hz, sources=("distance", "flat"))
        pf, b, prob = bw.fusers[v][0], rec["borrow"], st.fam
        qs = [i for i in range(len(bw.log)) if i % 3 == 1 or bw.log[i]["n"] == hz]
        worst, cnt, nofire, hm = 0.0, 0, 0, 0.0
        ties = sum(sum(float(((np.array([st.batches[int(a) + r]["th"] for r in range(q["n"])], float)
                               - np.array([st.batches[q["tau"] + r]["th"] for r in range(q["n"])], float)) ** 2).sum()) == 0.0
                       for a in q["ents"]) > 1 for q in bw.log)
        for i in qs:
            q = bw.log[i]
            for rl, pr in by_hand(q, S, None, cand_by_truth(st, q)).items():
                rng, rf = (np.random.default_rng([st.seed, rec["sid"], q["t"], tag]) for tag in (D.T_FILTER, D.T_FLAT))
                a, w, wf = pr or ([], [], 1.0)
                th0, keys = pf.prior_sample(a, w, wf, pr is None, bw.Mq, rng, rng_flat=rf, return_keys=True)
                th, wt, _ = pf.filter_from(th0, q["tau"], q["t"], rng, keys=keys)
                worst = max(worst, float(np.abs(wt @ th - np.array(b["res"][v][rl]["est"][i])).max()))
                hm = max(hm, abs(b["res"][v][rl]["hmass"][i] - (1.0 - wf)))
                cnt += 1
                nofire += pr is None and rl != "flat"
        ok(f"{st.label}: last, sgate, wflat, oracle-cand (and no match -> local) rebuilt by hand = the screen's estimates",
           worst < 1e-12 and nofire > 0, f"{cnt} estimates of {len(qs)} queries, {len(b['res'][v]['flat']['est'][0])}-D theta, max diff "
           f"{worst:.1e}; several windows at the true theta, a tie for oracle-cand, at {ties} of {len(bw.log)} queries")
        ok(f"{st.label}: the recorded hmass = 1 - the flat weight of that prior", hm < 1e-12, f"max diff {hm:.1e}")


def t_exact_n1():
    """n = 1: the posterior mean of a prior by direct summation over the smoothed laws' atoms and a grid of the box,
    against the screen's 20000-particle estimate: the history mass and the weights enter the prior as defined."""
    st = short("plant1-replay", 902, 4, 6)
    S = D.load_settings()
    rec, bw = screen(st, ["sgate:8", "sgate:all", "wflat:0.5", "pooled", "last"], Mq=20000, horizon=1, sources=("distance", "flat"))
    pf, prob = bw.fusers[PLANT][0], st.fam
    grid = np.linspace(prob.lo[0], prob.hi[0], 20001)[:, None]
    worst, moved = 0.0, 0.0
    for i, q in enumerate(bw.log):
        x, y, s2, al = pf.data[q["t"]]
        like = lambda th: np.exp(-0.5 * al * ((y[None, :] - prob.ysim(x, th)) ** 2).sum(1) / s2)
        pri = by_hand(q, S, None, 0)
        pri["pooled"] = ([int(a) for a in q["ents"]], [1.0 / len(q["ents"])] * len(q["ents"]), 0.02)
        lg = like(grid)
        for rl in ("sgate:8", "sgate:all", "wflat:0.5", "pooled", "last"):
            a, w, wf = pri[rl] or ([], [], 1.0)
            num, den = wf * (lg @ grid[:, 0]) / len(grid), wf * lg.mean()
            for aj, wj in zip(a, w):
                th, ws = pf.smo[aj]
                l_ = like(th)
                num += (1 - wf) * wj * float((ws * l_) @ th[:, 0])
                den += (1 - wf) * wj * float(ws @ l_)
            e = rec["borrow"]["res"][PLANT][rl]["est"][i][0]
            worst = max(worst, abs(num / den - e) * prob.err_scale)
            moved = max(moved, abs(lg @ grid[:, 0] / lg.sum() - e) * prob.err_scale)
    ok("n = 1: sgate:8, sgate:all, wflat:0.5, pooled, last = the exact posterior mean of their priors (20000 particles)",
       worst < 0.05, f"max diff {worst:.4f} min; the rules are up to {moved:.2f} min from the flat prior's posterior mean")


def t_cache():
    """Filters are cached by flat weight, history batches and weights: equal priors share one, others never do."""
    st = short("plant1-replay", 902, 4, 4)
    rec, bw = screen(st, ["v52"], Mq=256)
    q = [x for x in bw.log if x["g"] and x["n"] == 2][0]
    pf, g, cache = bw.fusers[PLANT][0], q["g"], {}
    a, w = q["ents"][g["pos"]], g["w"]
    run = lambda a_, w_, **kw: B.Borrow.run(bw, cache, pf, a_, w_, False, q["tau"], q["t"], **kw)
    r0, r1, r2, r3 = run(a, w), run(a, w, wf=0.02), run(a, w, wf=0.5), run(a + 1, w)
    ok("the same history with another flat weight, or other batches with the same weights, is another filter",
       r0 is r1 and len(cache) == 3 and r0["est"][0] != r2["est"][0] and r0["est"][0] != r3["est"][0])


# ------------------------------------------------------------------------------------------------ pmix
def t_pmix():
    """pmix by loops over the kept particle sets: theta_j, L_j, s_s^2, alpha_s, the log odds, lambda and the estimate, for
    theta in 1-D (PlantSim, alpha = 1) and 2-D (partial windows: alpha = c^4; kappa inf: alpha = 0, no update)."""
    for st, v, kappa, hz in ((short("plant1-replay", 902, 4, 6), PLANT, 4.0, 4), (addsin(905), ADDSIN, 4.0, 4),
                             (addsin(905), ADDSIN, math.inf, 4)):
        rec, bw = screen(st, ["v52"], Mq=150, horizon=hz, sources=("distance", "flat"), kappa=kappa, trace=True)
        b, dg, prob = rec["borrow"], rec["borrow"]["pmix_diag"][v], st.fam
        worst, worst_d, seen, part, gated_all, sat = 0.0, 0.0, 0, 0, 0, []
        for i, q in enumerate(bw.log):
            full = all(x == 1.0 for x in (np.array(st.batches[q["t"]]["hi"]) - st.batches[q["t"]]["lo"])) if prob.kind != "plant" else True
            if (dg["c_t"][i] == 1.0) != full:
                ok("c_t = 1 iff the batch's window is the whole box", False)
            if not q["g"]:
                if not all(b["res"][v][rl]["lam"][i] == 0.0 and b["res"][v][rl]["est"][i] == b["res"][v]["flat"]["est"][i]
                           for rl in PMIX) or not all(math.isnan(x) for x in (dg["dL"][i], dg["de"][i], b["res"][v]["pmix:1"]["logit"][i])):
                    ok("pmix without a match is local, its diagnostics nan", False)
                continue
            rr = q["runs"][(0.02, tuple(int(a) for a in q["ents"][q["g"]["pos"]]), tuple(float(x) for x in q["g"]["w"]))]
            lo = q["runs"][("loc",)]
            sum_d, alphas = 0.0, []
            for s in range(q["tau"], q["t"] + 1):
                bt = st.batches[s]
                N = len(bt["y"])
                pre = [[sum(float(x) for x in tr[s - q["tau"]][:, k]) / len(tr[0]) for k in range(prob.dth)]
                       for tr in (rr["trace"], lo["trace"])]
                L = [sum((float(bt["y"][x]) - float(prob.ysim(bt["x"], np.array([p]))[0, x])) ** 2 for x in range(N)) / N for p in pre]
                c = 1.0 if bt["lo"] is None else float(np.mean(np.asarray(bt["hi"]) - np.asarray(bt["lo"])))
                al = 1.0 if c >= 1.0 else (0.0 if math.isinf(kappa) else c ** 4)
                alphas.append(al)
                s2 = max(prob.sigma_floor ** 2, D.min_sse(prob, bt["x"], bt["y"]) / N)
                sum_d += al * N * (L[0] - L[1]) / (2.0 * s2)
            for rl, C in PMIX.items():
                z = -C * sum_d
                lam = 1.0 / (1.0 + math.exp(-z)) if z > -700 else 0.0
                est = (1.0 - lam) * lo["est"] + lam * rr["est"]
                worst = max(worst, abs(lam - b["res"][v][rl]["lam"][i]), float(np.abs(est - b["res"][v][rl]["est"][i]).max()),
                            abs(z - b["res"][v][rl]["logit"][i]) / max(1.0, abs(z)))
            th = np.asarray(st.batches[q["t"]]["th"], float)
            e = [sum(abs(p[k] - th[k]) for k in range(prob.dth)) / prob.dth * prob.err_scale for p in pre]
            worst_d = max(worst_d, abs(dg["dL"][i] - (L[0] - L[1])), abs(dg["de"][i] - (e[0] - e[1])))
            seen += 1
            part += min(alphas) < 1.0
            if max(alphas) == 0.0:
                gated_all += 1
                if not all(b["res"][v][rl]["lam"][i] == 0.5 for rl in PMIX):
                    ok("only gated batches: lambda stays lambda_0 = 0.5", False)
            sat.append(b["res"][v]["pmix:1"]["lam"][i])
        tag = f"{st.label}, kappa {kappa:g}"
        ok(f"{tag}: lambda, its log odds and the estimate of pmix:0.25, 1, 4 = loops over the particle sets", worst < 1e-9 and seen >= 10
           and (prob.kind == "plant" or part > 3) and (not math.isinf(kappa) or gated_all > 0),
           f"{seen} fired queries, {part} with a partial batch, {gated_all} with gated batches only; max diff {worst:.1e}; "
           f"lambda of pmix:1 median {np.median(sat):.3f}")
        ok(f"{tag}: dL and de of batch t = loops", worst_d < 1e-9, f"max diff {worst_d:.1e}")
    st = short("plant1-replay", 902, 4, 6)
    a, b_ = (screen(st, r, horizon=3, sources=("distance", "flat"))[0]["borrow"]["res"][PLANT] for r in (["pmix:1"], ["v52"]))
    ok("pmix:1 alone = pmix:1 within v52", D._clean(a["pmix:1"]) == D._clean(b_["pmix:1"]))


# ------------------------------------------------------------------------------------------------ truth
def t_truth_scramble():
    """The truth permuted (true thetas across batches, regime labels, revisit flags): every rule but the two oracles
    keeps its estimates, firing, history, weights, forecasts and lambda; errors, diagnostics and the oracles move."""
    for mk, v, hz in ((lambda: short("plant1-replay", 902, 4, 6), PLANT, 5), (lambda: addsin(905), ADDSIN, 4)):
        st, st2 = mk(), mk()
        rng = np.random.default_rng(7)
        ths = [b["th"] for b in st2.batches]
        for b, k in zip(st2.batches, rng.permutation(len(ths))):
            b["th"], b["reg"] = ths[k], int(rng.integers(0, 9))
        for sg in st2.segments:
            sg["reg"], sg["revisit"] = int(rng.integers(0, 9)), bool(rng.integers(0, 2))
        (r1, b1), (r2, b2) = (screen(s, ["v52"], Mq=200, horizon=hz, sources=("distance", "flat")) for s in (st, st2))
        x1, x2 = r1["borrow"], r2["borrow"]
        free = [rl for rl in SPEC if rl not in ORACLES]
        data = ("est", "fired", "k", "lam", "hmass", "fc_se", "ess_end")
        eq = lambda a, c: D._clean(a) == D._clean(c)
        same = all(eq(x1["res"][v][rl][k], x2["res"][v][rl][k]) for rl in free for k in data + (("logit",) if rl in PMIX else ()))
        priors = lambda bw: [sorted(k for k in q["runs"] if k != ("loc",)) for q in bw.log]
        drop = [{(0.02, (int(q["ents"][cand_by_truth(s, q)]),), (1.0,)) for s in (st, st2)} for q in b1.log]      # oracle-cand's
        p1, p2 = ([set(k) - d for k, d in zip(priors(bw), drop)] for bw in (b1, b2))
        ok(f"{st.label}: truth scrambled, the 20 rules without truth unchanged (estimate, firing, priors, lambda, history "
           "mass, forecast), and no_hist's estimate", same and p1 == p2 and eq(x1["N_next"], x2["N_next"])
           and all(eq(x1["no_hist"]["res"][v][k], x2["no_hist"]["res"][v][k]) for k in ("est", "fc_se"))
           and eq(x1["pmix_diag"][v]["dL"], x2["pmix_diag"][v]["dL"]), f"{len(free)} rules, {len(b1.log)} queries")
        ok("... while the errors, de and both oracles move",
           all(not eq(x1["res"][v][rl]["mae"], x2["res"][v][rl]["mae"]) for rl in free)
           and all(not eq(x1["res"][v][rl]["est"], x2["res"][v][rl]["est"]) for rl in ORACLES)
           and not eq(x1["pmix_diag"][v]["de"], x2["pmix_diag"][v]["de"]))


# ------------------------------------------------------------------------------------------------ no history, forecasts
def recut(st, lens):
    """The stream's first batches cut into segments of the given lengths (labels and truth kept per batch)."""
    segs, t0 = [], 0
    for k, n in enumerate(lens):
        for b in st.batches[t0:t0 + n]:
            b["seg"] = k
        segs.append(dict(reg=st.batches[t0]["reg"], s0=0, len=n, tau=t0, revisit=k == 2))
        t0 += n
    st.segments, st.batches = segs, st.batches[:t0]
    return st


def t_no_hist():
    """Segments that start before any candidate exists: recorded apart with the local estimate; here three of them (4, 5
    and 8 batches: the first window of m = 6 batches closes with the third) before two with candidates."""
    st = recut(short("plant1-replay", 902, 4, 6), [4, 5, 8, 7, 9])
    r0, _ = screen(st, None)
    r, bw = screen(st, ["v52"])
    nh, Q = r["borrow"]["no_hist"], r["queries"]
    want = [(tau, n) for tau, ln in ((0, 4), (4, 5), (9, 8)) for n in range(1, min(6, ln) + 1)]
    q = nh["queries"]
    ok("no_hist: n = 1..min(6, length) of the three segments without a candidate, with their visit labels",
       list(zip(q["tau"], q["n"])) == want and q["t"] == [a + n - 1 for a, n in want]
       and q["seg"] == [0] * 4 + [1] * 5 + [2] * 6 and q["visit"] == ["first"] * 9 + ["rev"] * 6, f"{len(want)} queries")
    ok("... the record's own queries and sources as without --borrow, every segment in exactly one of the two lists",
       json.dumps(D._clean([r0["queries"], r0["res"]])) == json.dumps(D._clean([Q, r["res"]])) and set(Q["tau"]) == {17, 24}
       and not set(Q["tau"]) & set(q["tau"]) and len(r["borrow"]["N_next"]) == len(Q["n"]))
    pf, S, prob = bw.fusers[PLANT][0], bw.S, st.fam
    R, good = nh["res"][PLANT], True
    for i, (tau, n) in enumerate(want):
        t = tau + n - 1
        rng = np.random.default_rng([st.seed, r["sid"], t, D.T_FILTER])
        th, wt, _ = pf.filter_from(pf.prior_sample([], [], S["wflat"], True, bw.Mq, rng), tau, t, rng)
        e = float(abs((wt @ th)[0] - st.batches[t]["th"][0]) * prob.err_scale)
        last = t == {0: 3, 4: 8, 9: 16}[tau]
        fc = math.nan if last else float(((st.batches[t + 1]["y"] - prob.ysim(st.batches[t + 1]["x"], (wt @ th)[None, :])[0]) ** 2).sum())
        good &= R["est"][i] == [float((wt @ th)[0])] and abs(R["mae"][i] - e) < 1e-12 and R["rmse"][i] == R["mae"][i]
        good &= (math.isnan(R["fc_se"][i]) and math.isnan(q["N_next"][i])) if last else (abs(R["fc_se"][i] - fc) < 1e-12 and q["N_next"][i] == 4)
    ok("... the estimate is the screen's flat filter of that query; error and forecast recomputed", good)


def t_fc_se():
    """fc_se and N_next by loops over the next batch's points, unscaled; nan at a segment's last batch (the 20-row replay:
    revisits have 4 batches, first visits 6)."""
    from . import dim_real as R
    st = R.make_real_stream("plant1-replay", 900, 20)
    st2 = addsin(905)
    for s, v, hz in ((st, PLANT, 6), (st2, ADDSIN, 4)):
        rec, bw = screen(s, ["v52"], M=64, Mq=100, horizon=hz, sources=("distance", "flat"))
        b, prob = rec["borrow"], s.fam
        end = {sg["tau"]: sg["tau"] + sg["len"] - 1 for sg in s.segments}
        worst, n_end, n_mid = 0.0, 0, 0
        for i, q in enumerate(bw.log):
            if q["t"] == end[q["tau"]]:
                n_end += 1
                if not (math.isnan(b["N_next"][i]) and all(math.isnan(b["res"][v][rl]["fc_se"][i]) for rl in SPEC)):
                    ok("fc_se and N_next are nan at the last batch of a segment", False)
                continue
            nx = s.batches[q["t"] + 1]
            n_mid += 1
            if b["N_next"][i] != len(nx["y"]) or nx["seg"] != s.batches[q["t"]]["seg"]:
                ok("N_next = the points of the next batch of the same segment", False)
            for rl in (SPEC if i % 4 == 0 else ("flat", "pmix:1")):
                ys = prob.ysim(nx["x"], np.array([b["res"][v][rl]["est"][i]]))[0]
                worst = max(worst, abs(sum((float(y) - float(p)) ** 2 for y, p in zip(nx["y"], ys)) - b["res"][v][rl]["fc_se"][i]))
        ok(f"{s.label}: fc_se = the squared error sum of y_sim(x, est) on the next batch, in y's own units",
           worst < 1e-12 and n_mid > 10 and (n_end > 4) == (v == PLANT),
           f"{n_mid} queries, {n_end} at a segment's end (nan), max diff {worst:.1e}; mean-curve scale c {rec['mc_scale']['c']:.2f}")


# ------------------------------------------------------------------------------------------------ command line
def t_cli():
    """--borrow v52 through the command line for a 2-D theta with two coverage measures: the record layout."""
    with tempfile.TemporaryDirectory() as td:
        f = str(Path(td) / "r.json")
        D.main(["--dx", "2", "--dtheta", "2", "--n_segments", "6", "--seeds", "905", "--s2", "floor", "--cov", "vol", "mean",
                "--particles", "64", "--M_query", "256", "--horizon", "4", "--borrow", "v52", "--json", f])
        r = json.loads(Path(f).read_text(encoding="utf-8"))
    b, nq = r["borrow"], len(r["queries"]["n"])
    names = ["floor|vol", "floor|mean"]
    ok("record: version, rules, N_next, pmix_diag and no_hist; per rule the 8 earlier fields, hmass, fc_se, pmix also logit",
       b["version"] == "v5.2 borrow" and b["rules"] == SPEC and len(b["N_next"]) == nq and list(b["res"]) == names
       and all(list(b["res"][v][rl]) == ["fired", "est", "mae", "rmse", "k", "wtrue", "lam", "ess_end", "hmass", "fc_se"]
               + ["logit"] * (rl in PMIX)
               and all(len(x) == nq for x in b["res"][v][rl].values()) for v in names for rl in SPEC)
       and all(sorted(b["pmix_diag"][v]) == ["c_t", "dL", "de"] and len(b["pmix_diag"][v]["c_t"]) == nq for v in names)
       and list(b["no_hist"]["queries"]) == ["visit", "n", "t", "tau", "seg", "N_next"]
       and all(list(b["no_hist"]["res"][v]) == ["est", "mae", "rmse", "fc_se", "alias_of"] for v in names), f"{nq} queries")
    msg = borrow_mismatch(r, dict(borrow=["v52"], horizon="4"))
    ok("dim_borrow_summarize (v4.5 records only) refuses such a record by its version", len(msg) == 1
       and "'v5.2 borrow' vs 'v4.5 borrow'" in msg[0], "; ".join(msg))
    ok("the estimates are 2-D vectors, mae their mean absolute error",
       all(len(e) == 2 for rl in SPEC for e in b["res"][names[0]][rl]["est"]))
    cv, cm = (np.array(b["pmix_diag"][v]["c_t"]) for v in names)
    ok("c_t per coverage measure: 1 for full windows, 0.25 (vol) and 0.5 (mean) for partial ones",
       set(cv) == {1.0, 0.25} and set(cm) == {1.0, 0.5} and np.array_equal(cv == 1.0, cm == 1.0))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_rules, t_identities, t_unshared_mix, t_mix_is_wflat, t_priors, t_exact_n1, t_cache, t_pmix, t_truth_scramble,
               t_no_hist, t_fc_se, t_cli, t_same_as_v51):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
