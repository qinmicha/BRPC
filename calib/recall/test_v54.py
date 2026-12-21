"""Checks of v5.4, the frozen emulator intercept (specification docs/notes/v54_spec.md): dim_screen --emu_intercept (dim_real.py,
dim_screen.lik_sim, dim_borrow.py), the launcher figs/recall/logs/s04_v54_run.sh and summarize_v54.py.  Run from the repository
root:

    python -m calib.recall.test_v54                  # or the named ones: ... t_paths t_readings

One line per check; exits 1 on the first failure.  t_defaults runs the code before v5.4 (commit 2a0bbed) beside this one: a copy
made with git archive, or the folder BRPC_V53_DIR.  The seed (999) and split ids (950 and up) are not the study's; the summary
checks use records made up here (no run of the study's seeds)."""
from __future__ import annotations

import ast
import copy
import json
import math
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from . import summarize_v54 as S
from . import test_v53 as T3
from .test_dim_borrow import ok
from .test_v53 import cli, refused

BEFORE = "2a0bbed"                    # the last commit before v5.4's code
V = Z.V
RP = "plant1-replay"
LAUNCHER = D.ROOT / "figs/recall/logs/s04_v54_run.sh"
RULES = " ".join(Z.RULES)
MAIN = "--real plant1-replay --real_batch 20 --seeds 999 --s2 floor --particles 96 --M_query 96 --horizon 6"
# every borrow path: the rules of v5.4, pred's densities, pmix's projections, mix's predictive values (sq: the simulator
# values), fc_se (a v5.2 rule in the run), and the retrieval-only ones (ugate's draws, accum-pool's pooled curves)
PATH_RULES = ["original", "flat", "wflat:0.25", "sgate:8", "oracle-switch", "pred", "pred:nodelta", "pred-chi:0.9", "pmix:1",
              "mix:sq:0.1", "mix:log:0", "last", "pooled", "ugate:0.5", "accum-pool:2"]


# ------------------------------------------------------------------------------------------------ old runs unchanged
def t_defaults():
    """Without --emu_intercept: streams, JSON and printed text of the code at BEFORE, also for the arms of v5.3 and for the
    borrow paths that now take the intercept (pred, pmix, mix, fc_se)."""
    T3.against(BEFORE, [MAIN + f" --row_split both --split_id 950 --response real --sources flat --borrow {RULES} --calib",
                        "--real plant1-replay --real_batch 4 --row_split both --split_id 951 --response emu --seeds 999 --s2 floor "
                        "--particles 64 --M_query 64 --horizon 6 --sources flat --borrow v52 --calib",
                        "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 64 --M_query 64 --horizon 6 --borrow all"],
               "BRPC_V53_DIR")


# ------------------------------------------------------------------------------------------------ the value of c
def t_value():
    emu = R.emulator()
    X, y, th = emu.test
    rows = [i for i in range(len(X)) if all(R.DESIGN_LO[j] <= X[i, j] <= R.DESIGN_HI[j] for j in range(5))]
    f = [float(emu.y_sim(emu.x_s(X[i:i + 1]), emu.theta_s(th[i:i + 1]))[0, 0]) for i in rows]
    r = [float(emu.y_s(y[i:i + 1])[0]) - v for i, v in zip(rows, f)]
    c, info = R.emu_intercept("real")
    ok("real responses: c = mean of y_s - y_sim(x, theta) over the npz test rows inside the physical x box, by a loop (24 rows, "
       "+0.0224; heldout_rms's number)", len(rows) == 24 and abs(c - sum(r) / 24) < 1e-12 and round(c, 4) == 0.0224
       and c == R.heldout_rms()["in_box"]["mean"] and (info["rows"], info["response"]) == (24, "real"), f"{c:+.6f}")
    good = True
    for K in (950, 951, 977):
        e = np.random.default_rng([55, K]).standard_normal(24)
        hand = sum((v + 0.10 * u) - v for v, u in zip(f, e)) / 24
        c, info = R.emu_intercept("emu", K)
        good &= abs(c - hand) < 1e-15 and abs(c - 0.10 * e.mean()) < 1e-15 and info["rng"] == [55, K] and info["rows"] == 24
        good &= abs(c - 0.10 * np.random.default_rng([54, K]).standard_normal(24).mean()) > 1e-6       # not the response noise
        good &= c != R.emu_intercept("emu", K + 1)[0]
    ok("synthetic responses: c = mean of the 24 errors y - y_sim, y = y_sim(x, theta) + 0.10 e of the same rows, e from "
       "default_rng([55, K]) (not [54, K], the responses' generator); another K, another c", good)
    cs = np.array([R.emu_intercept("emu", K)[0] for K in range(950, 1150)])
    ok("... its spread over 200 split ids: sd about 0.10 / sqrt(24) = 0.020, mean about 0", abs(cs.std() / (0.1 / math.sqrt(24)) - 1)
       < 0.15 and abs(cs.mean()) < 0.005, f"sd {cs.std():.4f}, mean {cs.mean():+.4f}")
    good = True
    for name, b, kw in ((RP, 20, dict(row_split="both", split_id=953, response="real")),
                        (RP, 4, dict(row_split="both", split_id=953, response="emu")), ("plant1", 4, {}), ("plant0", 4, {})):
        s0, s1 = (R.make_real_stream(name, 999, b, **kw, intercept=i) for i in (False, True))
        c = R.emu_intercept(kw.get("response", "real"), kw.get("split_id"))[0]
        good &= s1.fam.intercept == c and s1.info["emu_intercept"]["c"] == c and s0.fam.intercept == 0.0
        good &= "emu_intercept" not in s0.info and {k: v for k, v in s1.info.items() if k != "emu_intercept"} == s0.info
        good &= s1.label == s0.label and s1.segments == s0.segments and all(
            np.array_equal(p["x"], q["x"]) and np.array_equal(p["y"], q["y"]) and np.array_equal(p["th"], q["th"])
            for p, q in zip(s0.batches, s1.batches))
    ok("the stream: c on the problem and in info (response and split of the arm); label, segments, x, y and theta* unchanged; "
       "off: no intercept", good)
    ok("refused: --response emu without its split id; a response that is not one",
       refused(lambda: R.emu_intercept("emu"), "--split_id") and refused(lambda: R.emu_intercept("fake", 1), "real, emu"))


# ------------------------------------------------------------------------------------------------ where c acts
def shifted(prob, delta: float, c: float):
    """The problem with the simulator y_sim - delta (a known offset) and the intercept c; inner = the unshifted problem."""
    s = copy.copy(prob)
    s.inner, s.intercept = prob, float(c)
    s.ysim = lambda X, TH: prob.ysim(X, TH) - delta
    return s


@contextmanager
def inner_curves():
    """The mean curves (and their response scale) of a shifted problem on its unshifted simulator: retrieval as unbiased."""
    mc0, sc0 = D.MeanCurves, D.mc_scale_for
    D.MeanCurves = lambda prob, P, **kw: mc0(getattr(prob, "inner", prob), P, **kw)
    D.mc_scale_for = lambda prob, P, mode: sc0(getattr(prob, "inner", prob), P, mode)
    try:
        yield
    finally:
        D.MeanCurves, D.mc_scale_for = mc0, sc0


def screen(st, fam) -> dict:
    """The screen's record of the stream st with the problem fam, every borrow path (PATH_RULES), calibration, flat and carry."""
    st = copy.copy(st)
    st.fam = fam
    return D.screen_stream(st, D.load_settings(), M=48, horizon=6, s2_modes=("floor",), cov_modes=("none",), seed=999,
                           phase="real", sources=("flat", "carry"), M_query=48, borrow=B.Borrow(PATH_RULES, calib=True))


def close(a, b, tol: float = 1e-9) -> bool:
    """a and b equal as records: the same keys and lengths, numbers to tol (relative above 1), nan = nan; run times apart."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a if k != "seconds")
    if isinstance(a, np.ndarray):
        a = a.tolist()
    if isinstance(b, np.ndarray):
        b = b.tolist()
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)) or a is None or b is None or isinstance(a, str):
        return a == b
    a, b = float(a), float(b)
    return (math.isnan(a) and math.isnan(b)) or a == b or abs(a - b) <= tol * max(1.0, abs(a))


def sim_calls() -> dict:
    """{module: sorted names of the functions that call .ysim or .ysim32} of dim_screen, dim_borrow, dim_real (AST)."""
    out = {}
    for mod in (D, B, R):
        tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
        names = set()

        def walk(node, where):
            for ch in ast.iter_child_nodes(node):
                w = f"{where}.{ch.name}".strip(".") if isinstance(ch, (ast.FunctionDef, ast.ClassDef)) else where
                if isinstance(ch, ast.Call) and isinstance(ch.func, ast.Attribute) and ch.func.attr in ("ysim", "ysim32"):
                    names.add(where)
                walk(ch, w)
        walk(tree, "")
        out[mod.__name__.split(".")[-1]] = sorted(names)
    return out


def t_paths():
    st = R.make_real_stream(RP, 999, 20, row_split="both", split_id=954, response="emu")
    p0 = st.fam
    pc = copy.copy(p0)
    pc.intercept = 0.05
    b = st.batches[7]
    x, y = b["x"], b["y"]
    TH = np.linspace(p0.lo[0], p0.hi[0], 9)[:, None]
    ok("lik_sim = y_sim + c; without c the simulator's own array", np.allclose(D.lik_sim(pc, x, TH) - p0.ysim(x, TH), 0.05, rtol=0,
       atol=1e-12) and D.lik_sim(p0, x, TH).tobytes() == p0.ysim(x, TH).tobytes())
    good = True
    for prob, c in ((p0, 0.0), (pc, 0.05)):
        ys = p0.ysim(x, TH)                                                 # [theta, point]
        grid = np.linspace(p0.lo[0], p0.hi[0], 1201)
        yg = p0.ysim(x, grid[:, None])
        mse = min(sum((y[i] - yg[g, i] - c) ** 2 for i in range(len(y))) for g in range(len(grid)))
        good &= abs(D.min_sse(prob, x, y) - mse) < 1e-12 * max(1.0, mse)
        pf = D.ThetaPF(prob, prob.sigma_floor, "floor", M=8, seed=(1,))
        pf.add_batch(x, y, D.min_sse(prob, x, y), 1.0)
        s2 = max(prob.sigma_floor ** 2, mse / len(y))
        hand = [-0.5 * sum((y[i] - ys[j][i] - c) ** 2 for i in range(len(y))) / s2 for j in range(len(TH))]
        good &= np.allclose(pf.loglik(0, TH), hand, rtol=1e-12, atol=1e-12)
        ll, sv = B.Borrow._ll(pf, 0, TH)
        good &= np.array_equal(ll, pf.loglik(0, TH)) and np.allclose(sv, np.array(ys) + c, rtol=0, atol=1e-12)
    ok("min SSE (hence s_t^2) and the fuser's log likelihood with y_sim + c, by loops; the borrow filters' likelihood the same", good)
    P = p0.eval_points(64)
    cm = D.mc_scale_for(p0, P, "auto")[0]
    m0, m1 = D.MeanCurves(p0, P, scale=cm), D.MeanCurves(pc, P, scale=cm)
    ok("retrieval without c: response scale, mean curves, their GP, bit for bit with and without the intercept",
       D.mc_scale_for(pc, P, "auto") == D.mc_scale_for(p0, P, "auto") and all(
           m0.mean(c_["x"], c_["y"]).tobytes() == m1.mean(c_["x"], c_["y"]).tobytes() for c_ in st.batches[:12])
       and all(np.array_equal(B.gp_fit(m0, b["x"], b["y"])[k], B.gp_fit(m1, b["x"], b["y"])[k]) for k in ("mu", "C", "mbar")))
    calls = sim_calls()
    ok("the simulator is called outside lik_sim only by the mean curves (and their scale and GP), the true-curve distances "
       "(evaluation) and dim_real's printed facts", calls == {
           "dim_screen": ["MeanCurves.__init__", "MeanCurves.mean", "lik_sim", "response_S"],
           "dim_borrow": ["Borrow.setup", "gp_fit"], "dim_real": ["facts"]}, str(calls))
    # the whole screen: a simulator with a known offset delta, corrected by c = delta, against the unbiased simulator
    delta = 0.1
    u = screen(st, p0)
    with inner_curves():
        cor, bia = screen(st, shifted(p0, delta, delta)), screen(st, shifted(p0, delta, 0.0))
    ok(f"y_sim - {delta} with c = {delta} (retrieval on the unbiased curves) = the unbiased simulator: every estimate, posterior, "
       "entrance law, no_hist, pred, pmix, mix and fc_se number of the record (to 1e-9)", close(u, cor)
       and set(u["borrow"]["rules"]) == set(PATH_RULES) and len(u["borrow"]["calib"]["entrance"][V]["mean"]) > 0)
    bias = lambda r: np.mean(np.array(r["borrow"]["calib"]["res"][V]["flat"]["mean"]) - r["borrow"]["calib"]["theta"])
    ok("... the same offset without c biases the posteriors (flat's mean error moves by more than 0.5 min)",
       abs(bias(bia) - bias(u)) > 0.5 and abs(bias(cor) - bias(u)) < 1e-9, f"{bias(u):+.3f} -> {bias(bia):+.3f} min")
    r1 = screen(st, pc)
    rs = r1["borrow"]["res"][V]
    js = lambda x: json.dumps(D._clean(x))
    ok("c only (no offset): queries, true-curve distances and ugate's draws as without it; the selections of original, wflat, "
       "sgate, pooled, accum-pool and the acceptance sets of original, ugate, accum-pool too (pred's, from the likelihood, may "
       "move); the estimates not",
       js(u["queries"]) == js(r1["queries"]) and all(js(u["borrow"][k]) == js(r1["borrow"][k]) for k in ("truth", "ugate_diag"))
       and all(js(u["borrow"]["acc_bins"][n][r]) == js(r1["borrow"]["acc_bins"][n][r]) for n in u["borrow"]["acc_bins"]
               for r in ("original", "ugate:0.5", "accum-pool:2"))
       and all(js(u["borrow"]["res"][V][r][k]) == js(rs[r][k])
               for r in ("original", "wflat:0.25", "sgate:8", "pooled", "accum-pool:2") for k in ("k", "wtrue", "fired"))
       and u["res"][V]["flat"]["mae"] != r1["res"][V]["flat"]["mae"] and u["borrow"]["pred_diag"] != r1["borrow"]["pred_diag"])


def t_cli():
    base = MAIN + f" --row_split both --split_id 955 --response real --sources flat --calib --borrow {RULES}"
    (a, ta), (b, tb) = cli(base), cli(base + " --emu_intercept")
    c = R.emu_intercept("real")[0]
    ok("--emu_intercept: c in real_info (24 rows, response) and in the header; nothing of it without the flag",
       b["real_info"]["emu_intercept"]["c"] == c and b["real_info"]["emu_intercept"]["rows"] == 24
       and f"emulator intercept c {c:+.6f} (mean of y_s - y_sim(x, theta)" in tb.splitlines()[0] and "intercept" not in ta
       and "emu_intercept" not in a["real_info"])
    ok("... the pair of summarize_v54: label, stream number, real_info, queries (retrieval) and true-curve distances as without "
       "it, flat's errors not; its intercept accepted, none in the run without it",
       S.pair(b, a) == [] and b["label"] == a["label"] and S.intercept(b, "A3", 955, True) == []
       and S.intercept(a, "A3", 955, False) == [] and S.intercept(b, "A4", 955, True) != [] and S.intercept(a, "A3", 955, True)
       == ["no emulator intercept"] and S.intercept(b, "A3", 955, False) != [])
    e, te = cli(MAIN + " --row_split both --split_id 956 --response emu --sources flat --emu_intercept")
    c = R.emu_intercept("emu", 956)[0]
    ok("--response emu: the synthetic calibration's c, named with its generator, beside the SYNTHETIC RESPONSE flag",
       e["real_info"]["emu_intercept"]["c"] == c and "[SYNTHETIC RESPONSE], emulator intercept c" in te
       and "default_rng([55, 956])" in te.splitlines()[0])
    ok("refused: without --real (the synthetic family), with --retrieval_only", all(refused(lambda: D.main(x.split()), w) for x, w in (
        ("--emu_intercept", "PlantSim"), ("--dx 2 --dtheta 2 --emu_intercept", "PlantSim"),
        ("--real plant1 --retrieval_only --emu_intercept", "--retrieval_only"))))


# ------------------------------------------------------------------------------------------------ launcher
def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s04_v54_run.sh is not here (figs/ is not in the repository)")
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        out, log = root / S.DIR, root / "figs/recall/logs/s04_v54_run.log"
        rc = go(fail="A6_s1041_k17.json", BRPC_V54_ARMS="A3 A6").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (a, _, _), n in S.runs().items() if a in ("A3", "A6")}
        ok("BRPC_V54_ARMS: the runs of those arms; a failed run is logged MISSING and gives exit code 1",
           rc == 1 and want - got == {"A6_s1041_k17"} and got < want and "DONE A6_s1041_k17 rc=3" in log.read_text()
           and log.read_text().count("MISSING") == 1)
        keep = (out / "A3_s1040_k00.json").stat().st_mtime_ns
        rc = go().returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        ok("all arms: the 150 runs of the specification (the names of v5.3's A3-A7), finished ones skipped, exit code 0, nothing "
           "in the v5.3 folder", rc == 0 and set(got) == set(S.runs().values()) and len(got) == 150
           and (out / "A3_s1040_k00.json").stat().st_mtime_ns == keep and log.read_text().count("DONE A6_s1041_k17") == 2
           and not (root / Z.DIR).exists() and "workers 4" in log.read_text())
        bad = []
        for (a, s, k), n in S.runs().items():
            p, b, split, resp = Z.ARMS[a]
            w = (f"-m calib.recall.dim_screen --real {p} --real_batch {b} --row_split {split} --response {resp} --split_id {k} "
                 f"--seeds {s} --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow "
                 f"{RULES} --calib --emu_intercept --json {S.DIR}/{n}.json")
            bad += [n] if got[n].strip() != w else []
        ok("... each with its arm, seed, split id, the settings of v5.3 and --emu_intercept", not bad, " ".join(bad[:3]))
        r = go(BRPC_V54_ARMS="A3 A0")
        ok("an arm that is not one of v5.4 (A0): nothing started", r.returncode == 1 and "A0" in r.stderr
           and log.read_text().count("START") == 2)


# ------------------------------------------------------------------------------------------------ projection bias
def t_proj():
    emu, d = R.emulator(), R.plant_frame(1)
    X = emu.x_s(d[list(R.X_COLS)].to_numpy(float))
    th = emu.theta_s(d["CustomerLbd_min"].to_numpy(float))
    y = emu.y_s(d["NetRevenue"].to_numpy(float))
    h, good = 0.01 / emu.theta_sd, True
    for K, c, lv in ((None, 0.03, "10"), (958, -0.02, "25"), (None, 0.0, "5")):
        i0 = 200 * (int(lv) // 5 - 1)
        x, t = X[i0:i0 + 200], float(th[i0])
        yy = y[i0:i0 + 200] if K is None else R.emu_response(K, X, th)[i0:i0 + 200]
        f, up, dn = (emu.y_sim(x, [t + e])[0] for e in (0.0, h, -h))
        g = [(up[i] - dn[i]) / 0.02 for i in range(200)]
        r = [yy[i] - f[i] for i in range(200)]
        gg = sum(v * v for v in g)
        hand = (sum(a * b for a, b in zip(g, r)) / gg, sum(a * (b - c) for a, b in zip(g, r)) / gg)
        got = S.proj_bias(K, c)[lv]
        good &= abs(got["b"] - hand[0]) < 1e-9 and abs(got["b_c"] - hand[1]) < 1e-9 and (c != 0.0 or got["b"] == got["b_c"])
        good &= np.all(th[i0:i0 + 200] == t)
    ok("projection bias b = g'r / g'g and g'(r - c) / g'g, g per minute by a central difference of 0.01 min, by loops over a "
       "level's 200 rows; real and synthetic responses", good)
    J = S.projection()
    syn = [S.proj_bias(k, S.expected_c("A4", k))["15"]["b_c"] for k in range(30)]
    ok("the summary's numbers: the real arms' c, the synthetic split ids 0-29 each with its own c and responses",
       J["c"]["real"] == R.emu_intercept("real")[0] and J["real"] == S.proj_bias(None, J["c"]["real"])
       and abs(J["emu"]["15"]["b_c"] - np.mean(syn)) < 1e-12 and J["c"]["emu"]["splits"] == [R.emu_intercept("emu", k)[0]
                                                                                             for k in range(30)])


# ------------------------------------------------------------------------------------------------ summary
def fakes(a: str, s: int, k: int) -> tuple:
    """(v5.4 record, its v5.3 pair), with the fields the summary reads.  The v5.3 one: test_v53.fake with a stream number,
    retrieval numbers and true-curve distances; the v5.4 one the same stream with every rule's errors and the laws moved (by
    arm, rule and run) and its intercept (summarize_v54.expected_c)."""
    old = T3.fake(a, s, k)
    old["sid"] = 7 * s + k
    old["queries"]["k"] = [(i * 7 + k) % 5 for i in range(len(old["queries"]["n"]))]
    old["borrow"]["truth"] = dict(dtrue_all=[0.01 * i for i in range(len(old["queries"]["n"]))])
    new = copy.deepcopy(old)
    rng = np.random.default_rng([ord(a[1]), s, k, 54])
    b = new["borrow"]
    for i, r in enumerate(Z.RULES):
        b["res"][V][r]["mae"] = [x * (0.8 + 0.03 * i) + 0.05 * rng.random() for x in b["res"][V][r]["mae"]]
    for law in list(b["calib"]["res"][V].values()) + [b["calib"]["entrance"][V]]:
        law["mean"] = [m + 0.2 * rng.random() for m in law["mean"]]
        law["sd"] = [x * 1.5 for x in law["sd"]]
        law["cov"] = [int(c or rng.random() < 0.5) * (t < 30) for c, t in zip(law["cov"], law["q975"])]
        law["pit"] = [0.5 * p + 0.25 if t < 30 else 1.0 for p, t in zip(law["pit"], law["q975"])]
    new["real_info"]["emu_intercept"] = dict(c=S.expected_c(a, k), rows=24, response=Z.ARMS[a][3], source="made up")
    return new, old


def build() -> tuple:
    """(X, Y) = the read v5.4 and v5.3 fakes of every run, {arm: {(seed, K): read}}."""
    X, Y = {a: {} for a in S.ARMS}, {a: {} for a in S.ARMS}
    for a, s, k in S.runs():
        n, o = fakes(a, s, k)
        X[a][s, k], Y[a][s, k] = S.read(n), S.read(o)
    return X, Y


def by_loop(J: dict, a: str, rule: str, scope, what: str) -> dict:
    """{seed: [the run's value]} by loops over the records J {(arm, seed, K): record} (summarize_v54's definitions)."""
    out = {}
    for (a_, s, k), r in sorted(J.items()):
        if a_ != a:
            continue
        Q, lab, c = r["queries"], r["real_info"]["labels"], r["borrow"]["calib"]
        lev = [5 * lab[g] + 5 for g in Q["seg"]]
        inn = lambda L: L != 30 if scope == "all" else L == scope
        if what in ("mae", "rev", "first", "gain"):
            def m(rl, vis):
                x = r["borrow"]["res"][V][rl]["mae"]
                v = [x[i] for i in range(len(x)) if Q["n"][i] <= 3 and (scope == "all" or lev[i] == scope)
                     and vis in ("all", Q["visit"][i])]
                return sum(v) / len(v) if v else math.nan
            v = (m("flat", "rev") - m(rule, "rev") if what == "gain" else
                 m(rule, {"mae": "all", "rev": "rev", "first": "first"}[what]))
        elif rule == "entrance":
            L, x = c["laws"], c["entrance"][V][what if what != "bias" else "mean"]
            u = [x[i] - (L["theta"][i] if what == "bias" else 0) for i in range(len(x)) if inn(5 * L["reg"][i] + 5)]
            v = sum(u) / len(u) if u else math.nan
        else:
            x = c["res"][V][rule][what if what != "bias" else "mean"]
            u = [x[i] - (c["theta"][i] if what == "bias" else 0) for i in range(len(x)) if inn(lev[i])]
            v = sum(u) / len(u) if u else math.nan
        out.setdefault(s, []).append(v)
    return out


def t_summary():
    near = lambda x, y: (x is None and not math.isfinite(y)) or (x is not None and abs(x - y) < 1e-9)
    with tempfile.TemporaryDirectory() as td:
        d4, d3 = Path(td, "v54"), Path(td, "v53")
        d4.mkdir(), d3.mkdir()
        J4, J3 = {}, {}
        for (a, s, k), n in S.runs().items():
            J4[a, s, k], J3[a, s, k] = fakes(a, s, k)
            for dd, j in ((d4, J4), (d3, J3)):
                Path(dd, f"{n}.json").write_text(json.dumps(j[a, s, k]), encoding="utf-8")
        args = ["--dir", str(d4), "--base", str(d3), "--out", f"{td}/out"]

        def stops(where, n, f, *w) -> bool:
            """The summary with the JSON n of where (d4, d3) changed by f (None: away) stops with the words w; then as before."""
            p = Path(where, f"{n}.json")
            t = p.read_text(encoding="utf-8")
            if f is None:
                p.unlink()
            else:
                r = json.loads(t)
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            got = refused(lambda: S.main(args), *w)
            p.write_text(t, encoding="utf-8")
            return got
        ok("a missing run of either set stops the summary and is named", stops(d4, "A5_s1041_k13", None, "v5.4: 1 of 150 runs missing",
           "A5_s1041_k13") and stops(d3, "A7_s1040_k02", None, "v5.3: 1 of 150 runs missing", "A7_s1040_k02")
           and not Path(td, "out").exists())
        ei = lambda **kw: (lambda r: r["real_info"]["emu_intercept"].update(kw))
        ok("the intercept: absent, null, of another split, off by 1e-6, of the other response, from other rows; one in a v5.3 run",
           all(stops(d4, n, f, n, w) for n, f, w in (
               ("A3_s1040_k01", lambda r: r["real_info"].pop("emu_intercept"), "no emulator intercept"),
               ("A3_s1040_k01", ei(c=None), "no emulator intercept"),
               ("A4_s1041_k12", ei(c=S.expected_c("A4", 13)), "emulator intercept c"),
               ("A6_s1042_k25", ei(c=S.expected_c("A6", 25) + 1e-6), "emulator intercept c"),
               ("A5_s1040_k03", ei(c=S.expected_c("A4", 3), response="emu"), "expected"),
               ("A7_s1040_k03", ei(rows=400), "from 400 rows")))
           and stops(d3, "A3_s1040_k04", lambda r: r["real_info"].update(emu_intercept=dict(c=0.0224)), "v5.3 A3_s1040_k04",
                     "the v5.3 runs have none"))
        ok("... equal to 1e-12: accepted (tolerance 1e-9)", not stops(d4, "A6_s1042_k25", ei(c=S.expected_c("A6", 25) + 1e-12), "v5")
           and Path(td, "out/tables.md").is_file())
        twin = J4["A3", 1040, 1]
        ok("a pair that differs where the intercept cannot act, or is the same run, stops it", all(stops(d4, "A3_s1040_k00", f, w) for f, w in (
            (lambda r: r.update(sid=1), "stream number"), (lambda r: r["real_info"].update(extra=1), "real_info apart"),
            (lambda r: r["queries"]["k"].__setitem__(3, 9), "queries (retrieval)"),
            (lambda r: r["borrow"]["truth"]["dtrue_all"].__setitem__(0, 9.), "true-curve distances"),
            (lambda r: r["borrow"]["res"][V]["flat"].update(mae=J3["A3", 1040, 0]["borrow"]["res"][V]["flat"]["mae"]),
             "no intercept applied"))) and stops(d4, "A3_s1040_k00", lambda r: r["borrow"].update(res=twin["borrow"]["res"]),
                                                 "v5.4: A3_s1040_k00 and A3_s1040_k01 are the same stream"))
        ok("v5.3's checks in both sets: settings, particles, rules, a null or impossible value, a query gone", all(
            stops(dd, "A4_s1040_k05", f, w, "A4_s1040_k05") for dd in (d4, d3) for f, w in (
                (lambda r: r["settings"].update(wflat=0.1), "settings"), (lambda r: r.update(M=512), "M (512, 1024)"),
                (lambda r: r["borrow"]["rules"].pop(), "rules"),
                (lambda r: r["borrow"]["calib"]["res"][V]["wflat:0.25"]["pit"].__setitem__(2, None), "missing or non-finite"),
                (lambda r: r["borrow"]["calib"]["entrance"][V]["cov"].__setitem__(1, 0.5), "impossible"),
                (lambda r: [v.pop() for v in r["queries"].values()], "queries"))))
        out = io_main(args)
        js, md = (json.loads(Path(td, "out/summary.json").read_text(encoding="utf-8")),
                  Path(td, "out/tables.md").read_text(encoding="utf-8"))
    ok("tables.md is printed and written; A4 and A6 flagged in their titles", md in out and md.startswith("# v5.4")
       and all(md.count(f"### {a} [SYNTHETIC RESPONSE]") == 2 for a in ("A4", "A6")) and md.count("[SYNTHETIC RESPONSE]") >= 5)
    bad, P = [], js["measures"]
    for a in S.ARMS:
        for rule in ("wflat:0.25", "original", "flat", "entrance"):
            for scope in ("all", 5, 25):
                for what in (("cov", "pit", "bias") if rule == "entrance" else ("mae", "gain", "cov", "bias") if rule != "flat"
                             else ("mae", "rev", "pit")):
                    m = P[a][rule][str(scope)][what]
                    x, y = (by_loop(j, a, rule, scope, what) for j in (J4, J3))
                    dd = {s: [u - v for u, v in zip(x[s], y[s]) if math.isfinite(u - v)] for s in x}
                    sm = [np.mean(v) for v in dd.values() if v]
                    mean = lambda o: np.mean([np.mean([u for u in v if math.isfinite(u)]) for v in o.values()
                                              if any(math.isfinite(u) for u in v)] or [math.nan])
                    good = near(m["v54"], mean(x)) and near(m["v53"], mean(y)) and m["d"]["n"] == len(sm)
                    good &= not sm or (near(m["d"]["mean"], np.mean(sm)) and all(near(m["d"]["v"][str(s)], np.mean(v))
                                                                                for s, v in dd.items() if v)
                                       and near(m["d"]["hi"], np.mean(sm) + 4.302652729911275 * np.std(sm, ddof=1) / math.sqrt(3))
                                       and (m["d"]["p"] == 0.25) == (min(sm) > 0 or max(sm) < 0))
                    bad += [] if good else [(a, rule, scope, what)]
            if rule not in ("flat", "entrance"):
                for scope in ("all", 10):
                    r = P[a][rule][str(scope)]["ratio"]
                    q = [{s: np.mean(v) for s, v in by_loop(j, a, x, scope, "first").items()} for j in (J4, J3) for x in (rule, "flat")]
                    w = [np.mean(list(v.values())) for v in q]
                    if not (near(r["v54"], w[0] / w[1]) and near(r["v53"], w[2] / w[3]) and near(r["d"], w[0] / w[1] - w[2] / w[3])):
                        bad.append((a, rule, scope, "ratio"))
    ok("MAE, gain, ratio, coverage, PIT and bias of both sets, the paired Delta, its seed means, interval and p, per scope (all = "
       "theta* < 30 for the laws), the entrance laws: loops over the JSONs", not bad, str(bad[:4]) if bad else "5 arms, 4 rules")
    K = js["readings"]["K"]
    ok("the readings use these numbers: K1 coverage of A3, K3 its MAE, K5 the gain of A5, K6 the ratio of A7",
       near(K["K1"]["conditions"][0]["value"], P["A3"]["wflat:0.25"]["all"]["cov"]["v54"])
       and near(K["K3"]["conditions"][0]["value"], 1 - P["A3"]["wflat:0.25"]["all"]["mae"]["v54"] / P["A3"]["wflat:0.25"]["all"]["mae"]["v53"])
       and near(K["K5"]["conditions"][0]["value"], P["A5"]["wflat:0.25"]["all"]["gain"]["v54"])
       and near(K["K6"]["conditions"][2]["value"], P["A7"]["wflat:0.25"]["all"]["ratio"]["d"])
       and f"**{js['readings']['verdict']}**" in md and js["projection"]["c"]["real"] == R.emu_intercept("real")[0])


def io_main(args) -> str:
    """The printed text of summarize_v54.main(args)."""
    import io
    from contextlib import redirect_stdout
    with redirect_stdout(io.StringIO()) as out:
        S.main(args)
    return out.getvalue()


# ------------------------------------------------------------------------------------------------ readings
T10 = [.1, .2, -.3, .1, .2, -.3, .1, .2, -.3, 0.]       # over a seed's splits: 0 in exact arithmetic
PR = "wflat:0.25"


def comfortable(X: dict, Y: dict) -> None:
    """Every K holds with room: flat 0.6 at revisits, 0.5 at first visits; wflat:0.25 0.55 / 0.52 in v5.3, 0.45 / 0.46 in v5.4;
    its posteriors cover 0.8 / 0.96, mean PIT 0.8 / 0.55 (v5.3 / v5.4)."""
    for A, v4 in ((X, True), (Y, False)):
        for runs in A.values():
            for q in runs.values():
                q.err["flat"] = np.where(q.rev, 0.6, 0.5)
                q.err[PR] = np.where(q.rev, 0.45, 0.46) if v4 else np.where(q.rev, 0.55, 0.52)
                q.cal[PR]["cov"] = np.full(len(q.n), 0.96 if v4 else 0.8)
                q.cal[PR]["pit"] = np.full(len(q.n), 0.55 if v4 else 0.8)


def setting(X: dict, Y: dict, case: str, eps: float = 0.0) -> None:
    """One K moved to its limit (eps = 0: values whose aggregation lands on the wrong side of it by rounding), or eps beyond it
    (eps > 0: on the failing side, eps < 0: inside)."""
    off = dict(zip(Z.SEEDS, (.01, .02, -.03)))
    sets = {"K1": [(X, "A3", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.9 + 0.07 * T10[k % 10] - eps)))],
            "K2": [(X, "A3", lambda q, s, k: q.cal[PR].__setitem__("pit", np.full(len(q.n), 0.65 + eps))),
                   (Y, "A3", lambda q, s, k: q.cal[PR].__setitem__("pit", np.full(len(q.n), 0.8)))],
            "K3": [(X, "A3", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.45 + eps))),
                   (Y, "A3", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.5)))],
            "K4 coverage": [(X, "A4", lambda q, s, k: q.cal[PR].__setitem__("cov", np.full(len(q.n), 0.93 + off[s] - eps)))],
            "K4 MAE": [(X, "A6", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.52 + eps))),
                       (Y, "A6", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.5)))],
            "K5 A5": [(X, "A5", lambda q, s, k: (q.err.__setitem__("flat", np.full(len(q.n), 0.5)),
                                                 q.err.__setitem__(PR, np.where(q.rev, 0.422 + eps, 0.46))))],
            "K5 A3": [(X, "A3", lambda q, s, k: q.err.__setitem__(PR, np.where(q.rev, 0.6 + 0.07 * T10[k % 10] + eps, 0.3)))],
            "K6": [(X, "A7", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.56 + 0.5 * eps))),
                   (Y, "A7", lambda q, s, k: q.err.__setitem__(PR, np.full(len(q.n), 0.55)))]}
    for A, a, f in sets[case]:
        for (s, k), q in A[a].items():
            f(q, s, k)


def verdict(X: dict, Y: dict, tol=None) -> tuple:
    """(verdict, {K: met}) of the readings through the summary's aggregation; tol: summarize_v53.TOL for the call."""
    t = Z.TOL
    try:
        Z.TOL = Z.TOL if tol is None else tol
        R_ = S.readings(S.measures(X, Y))
    finally:
        Z.TOL = t
    return R_["verdict"], {k: x["met"] for k, x in R_["K"].items()}


def t_readings():
    X0, Y0 = build()
    comfortable(X0, Y0)
    fresh = lambda: (copy.deepcopy(X0), copy.deepcopy(Y0))
    v, m = verdict(X0, Y0)
    ok("every K with room: keep the intercept", v == "keep the intercept" and all(m.values()))
    cases = ("K1", "K2", "K3", "K4 coverage", "K4 MAE", "K5 A5", "K5 A3", "K6")
    res = {}
    for c in cases:
        out = []
        for eps, tol in ((0.0, None), (0.0, 0.0), (1e-6, None), (-1e-6, 0.0)):
            X, Y = fresh()
            setting(X, Y, c, eps)
            out.append(verdict(X, Y, tol))
        res[c] = out
    kk = lambda c: c.split()[0]
    ok("each K at its limit, through the aggregation over runs, splits and seeds: holds (keep) with the tolerance",
       all(r[0][0] == "keep the intercept" and all(r[0][1].values()) for r in res.values()))
    ok("... where rounding of the aggregation alone decides it without the tolerance (drop, that K alone)",
       all(r[1][0] == "drop the intercept" and [k for k, x in r[1][1].items() if not x] == [kk(c)] for c, r in res.items()))
    ok("... fails (drop, that K alone) 1e-6 beyond its limit, holds 1e-6 inside it without the tolerance",
       all(r[2][0] == "drop the intercept" and [k for k, x in r[2][1].items() if not x] == [kk(c)]
           and r[3][0] == "keep the intercept" for c, r in res.items()))
    X, Y = fresh()
    for q in X["A5"].values():
        q.err[PR] = np.where(q.rev, np.nan, q.err[PR])
    v, m = verdict(X, Y)
    ok("a number that cannot be computed (no revisit error in A5) fails its K: drop", v == "drop the intercept" and not m["K5"]
       and sum(m.values()) == 5)
    X, Y = fresh()
    for A, e, p in ((X, 9.0, 0.9), (Y, 8.0, 0.6)):
        for runs in A.values():
            for q in runs.values():
                q.err["original"], q.cal["original"]["cov"] = np.full(len(q.n), e), np.zeros(len(q.n))
                q.cal["original"]["pit"] = np.full(len(q.n), p)
    R_ = S.readings(S.measures(X, Y))
    ok("the rules beside have no role: original failing every K changes nothing", R_["verdict"] == "keep the intercept"
       and not any(x["met"] for x in R_["beside"]["original"].values()) and list(R_["beside"]) == list(S.BESIDE))
    c = S.cond("x", 1.0, ">=", 1.0 + 1e-12)
    ok("the limits: >= x - 1e-9 and <= x + 1e-9; nan fails both", c["met"] and S.cond("x", 1.0, "<=", 1.0 - 1e-12)["met"]
       and not S.cond("x", 1.0, ">=", 1.0 + 1e-6)["met"] and not any(S.cond("x", math.nan, o, 0.0)["met"] for o in (">=", "<=")))
    lim = {k: x for k, x in S.LIMITS.items()}
    ok("the limits of the specification", lim == dict(K1=0.90, K2=0.5, K3=0.10, K4_cov=0.93, K4_mae=0.02, K5_A5=0.078, K5_A3=0.0,
                                                    K6=0.02) and S.PRIMARY == "wflat:0.25" and Z.TOL == 1e-9)


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_value, t_paths, t_cli, t_proj, t_readings, t_summary, t_launcher, t_defaults):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
