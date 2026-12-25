"""Checks of paper_arms.py.  Run from the repository root:

    python -m tools.recall_multi.test_paper_arms [pytest options]

1. The runner itself (calib/run_synthetic_highdim_projected_diag.run_one_method) on its own problem against run() on the same rows, bit for bit.
2. The simulator: AddSinFamily.ysim for many parameter vectors at once against one at a time, bit for bit, in single calls and in whole runs; and
   against the same simulator written once more in torch, called particle by particle by the paper's own DeterministicSimulator.
3. Theta of the arms without a detector against a plain particle filter written here, with restarts, noise per batch and mass outside the box.
4. No run leaves a trace in a later one: the same results before and after other methods, other settings and a run that failed, and in a new process.
5. Faults put into a copy of paper_arms.py: the named check has to fail, by an assertion and not by a crash.
Development seeds 9800-9809 only."""
from __future__ import annotations

import contextlib
import math
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pytest
import torch

import calib.pf
import calib.restart_bocpd_debug_260115_gpytorch as base
import tools.recall_multi.paper_arms as P
from calib import run_synthetic_highdim_projected_diag as R
from calib.delta_gp import SharedExactOnlineBPCDeltaState, SharedFixedSupportOnlineBPCDeltaState
from calib.emulator import DeterministicSimulator
from calib.recall.dim_screen import AddSinFamily

SEED = 9800
RUNNER = ("B-BRPC-E", "C-BRPC-E", "B-BRPC-RRA", "BRPC-E", "BRPC-F", "B-BRPC-F", "C-BRPC-F")
SMALL = dict(particles=200)


def same(a: dict, b: dict, keys) -> None:
    for k in keys:
        assert np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == "f"), k


def stream(d: int = 3, visits: int = 3, length: int = 4, rows: int = 20, seed: int = SEED) -> dict:
    """Exact AddSin responses with noise 0.2, a new theta every `length` batches; the thetas reach the edge of the box."""
    fam, rng = AddSinFamily(8, d), np.random.default_rng([seed, d])
    theta = np.repeat(rng.uniform(0.0, 3.0, (visits, d)), length, 0)
    theta[-length:, 0] = 2.98
    X = rng.random((len(theta), rows, 8))
    Y = np.array([fam.ysim(x, th[None])[0] for x, th in zip(X, theta)]) + 0.2 * rng.standard_normal((len(theta), rows))
    return dict(X=X, Y=Y, f=fam.ysim, box=(np.zeros(d), np.full(d, 3.0)), change=np.arange(len(theta)) % length == 0, theta=theta)


def noises(s: dict) -> np.ndarray:
    return np.random.default_rng(1).uniform(0.15, 0.8, len(s["X"]))


# ------------------------------------------------------------------------------------------------------------ 1. the runner itself
def ridge(X, TH):
    """The runner's simulator for run(): called as the runner calls it, one parameter vector at a time."""
    x, th = torch.tensor(X), torch.tensor(TH)
    return torch.stack([R.additive_ridge_simulator_torch(x, th[i:i + 1])[:, 0] for i in range(len(th))]).numpy()


def check_runner(method: str, spec: dict, config: dict, seed: int) -> dict:
    """run() against run_one_method.  The runner sets no seed for its particles, so the check does."""
    spec = R.HighDimDiagSpec(data_mode="physical_projected", projection_ref_size=2000, sudden_jump_scale=1.2, **spec)
    c = P.Config(noise=spec.noise_sd, forecast=True, **config)
    with tempfile.TemporaryDirectory() as tmp, torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        row = R.run_one_method("sudden", seed, Path(tmp), spec, c.particles, c.lambda_delta, c.support, method)
        ref = torch.load(Path(tmp) / row["raw_relpath"], weights_only=False)
    r = P.run(method, c, dict(X=ref["X_batches"], Y=ref["Y_batches"], f=ridge, box=(np.full(5, -2.0), np.full(5, 2.0))), seed)
    same(r, dict(theta=ref["theta"], var=ref["theta_var_diag"], restart=np.array(ref["restart_mode_hist"]), forecast_mean=np.array(ref["pred_mu_batches"]),
                 forecast_var=np.array(ref["pred_var_batches"])), ("theta", "var", "restart", "forecast_mean", "forecast_var"))
    assert row["restart_count"] == (r["restart"] != "none").sum()
    return r


@pytest.mark.parametrize("method", RUNNER)
def test_runner_small(method):
    seed = SEED + 2 * (method == "C-BRPC-F")                 # it raises no alarm on the runner's problem of seed 9800
    r = check_runner(method, dict(total_batches=16, batch_size=20), dict(particles=200, support=32, lambda_delta=2.0), seed)
    if method[1] == "-":
        assert r["restarted"].any()                          # else the check would say nothing about restarts


@pytest.mark.parametrize("method", ("BRPC-F", "C-BRPC-F", "B-BRPC-F"))
def test_runner_published(method):
    check_runner(method, dict(total_batches=8, batch_size=32), {}, SEED + 1)


def test_published_settings():
    c = P.settings("B-BRPC-F", P.Config())
    assert (c.pf.num_particles, c.model.delta_inducing_num_points, c.model.delta_bpc_lambda, c.model.sigma_eps) == (1024, 128, 1.0, 0.05)
    b = c.bocpd
    assert (b.hazard_type, b.hazard_lambda, b.restart_margin, b.restart_cooldown, b.max_experts) == ("geometric", 200.0, 1.0, 10, 5)
    b = P.settings("C-BRPC-E", P.Config()).bocpd
    assert (b.controller_wcusum_window, b.controller_wcusum_threshold, b.controller_wcusum_kappa, b.controller_wcusum_sigma_floor,
            b.controller_wcusum_warmup_batches, b.controller_stat) == (4, 0.25, 0.25, 0.25, 3, "log_surprise_mean")


# ------------------------------------------------------------------------------------------------------------ 2. the simulator
def addsin_torch(fam: AddSinFamily):
    """AddSinFamily's simulator from its formula (module text of calib/recall/dim_screen.py), as the paper's code wants it: [rows, 1] for one theta."""
    def f(x, theta):
        z = 5.0 * theta[0]
        s = torch.where(z.abs() > 1e-12, (1.0 - torch.cos(z)) / torch.where(z.abs() > 1e-12, z, torch.ones_like(z)), torch.zeros_like(z))
        y = torch.zeros(len(x), dtype=torch.float64)
        for j in range(fam.dx):
            k = j % fam.dth
            y = y + (torch.sin(z[k] * x[:, j]) + 5.0 * x[:, j]) / math.sqrt(fam.dx) + (1.0 / fam.dx - 1.0 / math.sqrt(fam.dx)) * (s[k] + 2.5)
        return y[:, None]
    return f


class OneByOne(DeterministicSimulator):
    """The paper's own emulator class in the place of P.Simulator."""
    evals = points = 0


@pytest.mark.parametrize("d", (3, 5))
def test_simulator_calls(d):
    fam, rng = AddSinFamily(8, d), np.random.default_rng(SEED + d)
    for M, N in ((8192, 20), (1024, 20), (1024, 200), (37, 20), (1, 20)):
        X, TH = rng.random((N, 8)), rng.uniform(-0.5, 3.5, (M, d))
        TH[0, 0] = 0.0
        A = fam.ysim(X, TH)
        assert np.array_equal(A, np.concatenate([fam.ysim(X, th[None]) for th in TH]))
        B = DeterministicSimulator(addsin_torch(fam)).predict(torch.tensor(X), torch.tensor(TH))[0].numpy().T
        assert np.abs(A - B).max() < 1e-13 * 100


@pytest.mark.parametrize("method", tuple(P.METHODS))
def test_simulator_runs(method, monkeypatch):
    s, fam = stream(), AddSinFamily(8, 3)
    c = P.Config(noise=0.2, **SMALL)
    r = P.run(method, c, s, SEED)
    monkeypatch.setattr(P, "Simulator", lambda f, d: OneByOne(lambda x, th: torch.tensor(f(x.numpy(), th.numpy())[0])))
    same(r, P.run(method, c, s, SEED), ("theta", "var", "restart", "outside", "mass", "support"))
    monkeypatch.setattr(P, "Simulator", lambda f, d: OneByOne(addsin_torch(fam)))
    q = P.run(method, c, s, SEED)
    same(r, q, ("restart", "support"))
    assert np.abs(r["theta"] - q["theta"]).max() < 1e-8


# ------------------------------------------------------------------------------------------------------------ 3. the arms' own additions
def plain_filter(s: dict, noise, change, seed: int, M: int, scale: float = 0.08):
    """(mean, mass outside the box) after every batch: weights by the likelihood without discrepancy, systematic resampling below M / 2, then a
    random walk; at a change a new cloud from the box."""
    g = torch.Generator().manual_seed(seed)
    lo, hi = s["box"]
    fresh = lambda: (lo + (hi - lo) * torch.rand(M, len(lo), dtype=torch.float64, generator=g).numpy(), np.full(M, 1.0 / M))
    mean, out = [], []
    for t, (X, y) in enumerate(zip(s["X"], s["Y"])):
        if t == 0 or change[t]:
            th, w = fresh()
        l = -0.5 * ((y - s["f"](X, th)) ** 2).sum(1) / noise[t] ** 2
        w = w * np.exp(l - l.max())
        w = w / w.sum()
        if 1.0 / (w ** 2).sum() < M / 2:
            u = float(torch.rand(1, generator=g)) / M + np.arange(M) / M
            th = th[np.minimum(np.searchsorted(np.cumsum(w), u), M - 1)] + scale * torch.randn(M, len(lo), dtype=torch.float64, generator=g).numpy()
            w = np.full(M, 1.0 / M)
        mean.append(w @ th)
        out.append(w[((th < lo) | (th > hi)).any(1)].sum())
    return np.array(mean), np.array(out)


def check_plain(method: str = "BRPC-F true", d: int = 3, particles: int = SMALL["particles"]) -> None:
    s = stream(d)
    noise, change = noises(s), s["change"] if P.METHODS[method][1] else np.zeros(len(s["X"]), bool)
    r = P.run(method, P.Config(noise=noise, particles=particles), s, SEED)
    mean, out = plain_filter(s, noise, change, SEED, particles)
    assert np.abs(r["theta"] - mean).max() < 1e-8
    assert np.abs(r["outside"] - out).max() < 1e-10
    assert out.max() > (0.05 if change.any() else 0.0)       # there is mass outside to compare
    assert np.array_equal(r["restarted"], change & (np.arange(len(change)) > 0)) and set(r["restart"][r["restarted"]]) <= {"given"}
    assert np.array_equal(r["noise"], noise) and np.array_equal(r["theta"], r["theta_norm"])


@pytest.mark.parametrize("method", ("BRPC-F true", "BRPC-E true", "BRPC-F", "BRPC-E"))
def test_plain_filter(method):
    check_plain(method)


@pytest.mark.parametrize("method", ("BRPC-F true", "BRPC-F"))
def test_plain_filter_equal_cost(method):
    """Configuration 3 of Amendment 1: 8,192 particles, five parameters."""
    check_plain(method, 5, 8192)


def check_alarms_given(kind: str = "E") -> None:
    """The boundaries of an arm C- given to the arm with true boundaries: the same run, discrepancy included."""
    s = stream(visits=4)
    c = P.Config(noise=0.2, **SMALL)
    a = P.run(f"C-BRPC-{kind}", c, s, SEED)
    b = P.run(f"BRPC-{kind} true", c, dict(s, change=a["restarted"]), SEED)
    assert a["restarted"].sum() >= 2
    same(a, b, ("theta", "var", "outside", "support", "noise_delta", "restarted"))


@pytest.mark.parametrize("kind", ("E", "F"))
def test_alarms_given(kind):
    check_alarms_given(kind)


def check_noise(method: str = "B-BRPC-F") -> None:
    """What the paper's code computes with, at the places where it computes: the noise of the batch and nothing else."""
    s = stream()
    noise, used, now = noises(s), [], []
    keep = calib.pf.loglik_and_grads, base.loglik_and_grads, SharedExactOnlineBPCDeltaState._effective_obs_noise, SharedFixedSupportOnlineBPCDeltaState._effective_obs_noise
    f = lambda X, TH: (now.append(X[0, 0]), s["f"](X, TH))[1]                  # the batch the code is at (every request here is for the rows of one batch)

    def likelihood(*a, **k):
        out = keep[0](*a, **k)
        used.append(("likelihood", now[-1], a[6]))
        return out

    def kept(i):
        def g(self, *a, **k):
            v = keep[i](self, *a, **k)
            used.append(("discrepancy", now[-1], math.sqrt(v)))
            return v
        return g
    try:
        calib.pf.loglik_and_grads = base.loglik_and_grads = likelihood
        SharedExactOnlineBPCDeltaState._effective_obs_noise, SharedFixedSupportOnlineBPCDeltaState._effective_obs_noise = kept(2), kept(3)
        r = P.run(method, P.Config(noise=noise, refresh=False, **SMALL), dict(s, f=f), SEED)
    finally:
        (calib.pf.loglik_and_grads, base.loglik_and_grads, SharedExactOnlineBPCDeltaState._effective_obs_noise,
         SharedFixedSupportOnlineBPCDeltaState._effective_obs_noise) = keep
    of = {x[0, 0]: v for x, v in zip(s["X"], noise)}
    assert {u[0] for u in used} == {"likelihood", "discrepancy"} and {u[1] for u in used} == set(of)
    assert max(abs(v - of[x]) for _, x, v in used) < 1e-12
    assert np.abs(r["noise_delta"] - noise).max() < 1e-12


@pytest.mark.parametrize("method", ("B-BRPC-F", "B-BRPC-E", "C-BRPC-F", "C-BRPC-E"))
def test_noise(method):
    check_noise(method)


@pytest.mark.parametrize("method", ("B-BRPC-E", "C-BRPC-F", "B-BRPC-RRA"))
def test_noise_constant(method):
    s = stream()
    a, b = (P.run(method, P.Config(noise=v, **SMALL), s, SEED) for v in (0.2, np.full(len(s["X"]), 0.2)))
    same(a, b, ("theta", "var", "restart"))


def check_hazard(hazard=0.02) -> None:
    s, seen = stream(), []
    keep = base.BOCPD._hazard

    def spy(self, r):
        seen.append((r, keep(self, r)))
        return seen[-1][1]
    try:
        base.BOCPD._hazard = spy
        P.run("B-BRPC-F", P.Config(noise=0.2, hazard=hazard, **SMALL), s, SEED)
    finally:
        base.BOCPD._hazard = keep
    assert max(r for r, _ in seen) >= 40
    assert max(abs(h - (1.0 / (200 + r) if hazard is None else hazard)) for r, h in seen) < 1e-15


@pytest.mark.parametrize("hazard", (0.02, None))
def test_hazard(hazard):
    check_hazard(hazard)


def check_seed() -> None:
    s, c = stream(visits=2), P.Config(noise=0.2, **SMALL)
    torch.manual_seed(77)
    a = P.run("C-BRPC-F", c, s, SEED)
    after = float(torch.rand(1))
    torch.manual_seed(77)
    assert after == float(torch.rand(1))                     # the caller's generator is where it was
    torch.manual_seed(78)
    same(a, P.run("C-BRPC-F", c, s, SEED), ("theta", "var"))
    assert not np.array_equal(a["theta"], P.run("C-BRPC-F", c, s, SEED + 1)["theta"])


def test_seed():
    check_seed()


def test_records():
    """Counts, masses, words and the switches of the B- arms on a run with several experts; the forecast changes no estimate."""
    s = stream(visits=4, length=8)
    work = []
    f = lambda X, TH: (work.append((len(TH), len(TH) * len(X))), s["f"](X, TH))[1]
    c = P.Config(noise=0.2, **SMALL)
    r = P.run("B-BRPC-F", c, dict(s, f=f), SEED)
    assert r["evals"].sum() == sum(a for a, _ in work) and r["points"].sum() == sum(b for _, b in work) and (r["evals"] > 0).all()
    assert r["experts"].max() == 5 and r["mass"].min() < 1.0 and np.allclose(r["theta_norm"] * r["mass"][:, None], r["theta"], rtol=1e-14)
    assert (r["mass"] <= 1 + 1e-9).all() and (r["mass"] > 0.9).all() and "cusum_refresh" in r["restart"]
    assert r["support"][0] == 20 and r["support"].max() > 20
    q = P.run("B-BRPC-F", P.Config(noise=0.2, refresh=False, partial_restart=False, **SMALL), s, SEED)
    assert set(q["restart"]) <= {"none", "full"} and (q["support"] == 20).all()
    w = P.run("B-BRPC-F", P.Config(noise=0.2, forecast=True, **SMALL), s, SEED)
    assert np.abs(w["theta"] - r["theta"]).max() < 1e-10 and np.isfinite(w["forecast_mean"][1:]).all()


def test_no_detector_no_discrepancy():
    """-E and -F differ in the discrepancy alone, which never reaches theta without a detector."""
    s, c = stream(d=5), P.Config(noise=0.2, **SMALL)
    for a, b in (("BRPC-E", "BRPC-F"), ("BRPC-E true", "BRPC-F true")):
        a, b = P.run(a, c, s, SEED), P.run(b, c, s, SEED)
        same(a, b, ("theta", "var", "outside"))
        assert a["support"].max() > b["support"].max()


def test_refusals():
    s = stream(visits=1)
    for bad in (dict(s, f=lambda X, TH: s["f"](X, TH).T), dict(s, change=s["change"][:-1]), dict(s, Y=s["Y"][:-1])):
        with pytest.raises(ValueError):
            P.run("BRPC-F true", P.Config(**SMALL), bad, SEED)
    with pytest.raises(ValueError):
        P.run("BRPC-F", P.Config(noise=np.ones(3), **SMALL), s, SEED)


# ------------------------------------------------------------------------------------------------------------ 4. no trace of earlier runs
TRACED = ("B-BRPC-F", "C-BRPC-E", "B-BRPC-E")


def traced(method: str) -> dict:
    r = P.run(method, P.Config(noise=0.2, **SMALL), stream(), SEED)
    assert r["restarted"].any()
    return {k: v for k, v in r.items() if k != "cpu"}


def others() -> None:
    """Every method with every setting changed, and a run that stops in the middle."""
    s = stream(d=5, visits=2, seed=SEED + 3)
    c = P.Config(particles=300, support=16, lambda_delta=2.0, noise=noises(s), hazard=0.02, partial_restart=False, refresh=False, forecast=True)
    for m in P.METHODS:
        P.run(m, c, s, SEED + 3)
    left = [30]

    def f(X, TH):
        left[0] -= 1
        if left[0] < 0:
            raise KeyboardInterrupt
        return s["f"](X, TH)
    with pytest.raises(KeyboardInterrupt):
        P.run("B-BRPC-F", c, dict(s, f=f), SEED + 3)


def check_no_trace() -> None:
    before = {m: traced(m) for m in TRACED}
    others()
    for m in TRACED:
        same(before[m], traced(m), before[m])


def paper_code() -> dict:
    """{(module or class of calib/, name): object}: what a wrapper would replace."""
    mods = [m for n, m in list(sys.modules.items()) if n.split(".")[0] == "calib"]
    classes = {c for m in mods for c in vars(m).values() if isinstance(c, type) and c.__module__.split(".")[0] == "calib"}
    return {(o, k): v for o in (*mods, *classes) for k, v in vars(o).items() if not (k.startswith("__") and k.endswith("__"))}


def changed(before: dict) -> list:
    now = paper_code()
    return [key for key in {**before, **now} if before.get(key, now) is not now.get(key, before)]


@contextlib.contextmanager
def put_back():
    """Undoes whatever a fault leaves in the paper's code."""
    before = paper_code()
    try:
        yield
    finally:
        for o, k in changed(before):
            setattr(o, k, before[o, k]) if (o, k) in before else delattr(o, k)


def test_no_trace():
    before, kind = paper_code(), torch.get_default_dtype()
    check_no_trace()
    assert not changed(before) and torch.get_default_dtype() == kind and torch.is_grad_enabled()


@pytest.mark.parametrize("method", TRACED)
def test_new_process(method, tmp_path):
    """The first run of a new process: nothing at all came before it."""
    code = "import sys, numpy; from tools.recall_multi import test_paper_arms as Q; numpy.savez(sys.argv[1], **Q.traced(sys.argv[2]))"
    subprocess.run([sys.executable, "-W", "ignore", "-c", code, str(tmp_path / "r.npz"), method], check=True, cwd=Path(__file__).resolve().parents[2])
    with np.load(tmp_path / "r.npz") as z:
        first = {k: z[k] for k in z.files}
    same(first, traced(method), first)


# ------------------------------------------------------------------------------------------------------------ 5. faults
MADE = "            calib = OnlineBayesCalibrator(settings(method, config), sim, box_prior(lo, hi))\n"
STEP = "            word = event(calib.step_batch(x, y))\n            r = state(calib, lo, hi)\n"
FAULTS = {
    "the boundary one batch late": ("forced = bool(change[t]) and t > 0", "forced = t > 1 and bool(change[t - 1])", check_plain),
    "the boundary one batch early": ("forced = bool(change[t]) and t > 0", "forced = 0 < t < T - 1 and bool(change[t + 1])", check_plain),
    "boundaries given, detection merely off": ("            if forced:\n", "            if False:\n", check_plain),
    "a restart that keeps the particles": ("dx, log_mass=0.0)]", "dx, log_mass=0.0)] if not b.experts else b.experts", check_plain),
    "a restart that keeps the discrepancy": ("    b._reset_detector_state()\n", "    b._reset_detector_state()\n    b.experts[0].delta_state = calib.kept\n", check_alarms_given),
    "the noise of the batch before": ("set_noise(calib, noise[t])", "set_noise(calib, noise[max(t - 1, 0)])", check_plain),
    "the first batch's noise throughout": ("set_noise(calib, noise[t])", "set_noise(calib, noise[0])", check_plain),
    "the noise's square": ("calib.cfg.model.sigma_eps = float(sd)", "calib.cfg.model.sigma_eps = float(sd) ** 2", check_plain),
    "the noise kept in the discrepancy not renewed": ("            e.delta_state.obs_noise_var = ", "            _ = ", check_noise),
    "the estimate from before the batch": (STEP, "            r = state(calib, lo, hi) if t else None\n            word = event(calib.step_batch(x, y))\n"
                                                 "            r = r or state(calib, lo, hi)\n", check_plain),
    "another seed": ("torch.manual_seed(int(seed))", "torch.manual_seed(int(seed) + 1)", check_plain),
    "no seed, as in the runner": ("        torch.manual_seed(int(seed))\n", "", check_seed),
    "the caller's generator disturbed": ("    with torch.random.fork_rng(devices=[]):\n", "    with contextlib.nullcontext():\n", check_seed),
    "the runner's box for the prior": ("return lambda n: lo + (hi - lo) *", "return lambda n: -2.0 + 4.0 *", check_plain),
    "outside only if every coordinate is": (".any(1)]", ".all(1)]", check_plain),
    "the hazard in rows": ("1.0 / float(config.hazard)", "20.0 / float(config.hazard)", check_hazard),
    "a wrapper of the hazard not taken off": (MADE, MADE + "        if config.hazard is not None:\n"
                                                           "            type(calib.bocpd)._hazard = lambda self, r: config.hazard\n", check_no_trace),
    "a detector switched off for good": (MADE, MADE + "        if method.startswith('BRPC'):\n"
                                                      "            type(calib.bocpd)._wcusum_update_and_check = lambda self, score: dict(alarm=False, stat=0.0, "
                                                      "baseline_mean=0.0, baseline_sigma=1.0, segment_batches_seen=0)\n", check_no_trace)}


def faulty(old: str, new: str):
    text = Path(P.__file__).read_text(encoding="utf-8")
    assert text.count(old) == 1, f"the text to change is not there exactly once: {old}"
    m = types.ModuleType("paper_arms_with_a_fault")
    m.__file__ = P.__file__
    sys.modules[m.__name__] = m                              # dataclasses look their module up
    exec(compile(text.replace(old, new), m.__name__, "exec"), m.__dict__)
    return m


@pytest.mark.parametrize("name", tuple(FAULTS))
def test_fault_is_caught(name, monkeypatch):
    old, new, check = FAULTS[name]
    check()
    m = faulty(old, new)
    if "calib.kept" in new:                                  # the discrepancy the restart should have dropped
        real = m.restart
        m.restart = lambda c, dx: (setattr(c, "kept", c.bocpd.experts[0].delta_state), real(c, dx))[1]
    monkeypatch.setattr(sys.modules[__name__], "P", m)
    with put_back(), pytest.raises(AssertionError):
        check()


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q", "-p", "no:cacheprovider", *sys.argv[1:]]))
