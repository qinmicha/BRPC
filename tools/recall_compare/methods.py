"""The paper's methods B-E, C-E and RRA in v5.22 (docs/notes/v522_spec.md, binding): s13's harness (compare_brpc_plantsim.run_brpc) around the paper's own runner, with
the emulator under test (emulators.installed) and, new here, a noise scale per batch.  Everything else, discrepancy, detector, particles, random numbers, is the runner's.
So the results hold for the authors' published code.  It is not the paper's algorithm in every point: the runner takes the mass of a new expert from the existing experts'
predictive likelihoods, the paper's Eq. 30 from the new expert's own.

CELLS {name: (prior, boundaries, noise)}: prior "paper" [3, 21] or "ours" [1, 30] min; boundaries "detect" = the method's detector, "oracle" = the true ones, detector off
(s13's words); noise None = the runner's 0.05, 0.10, or ADAPTIVE:

    published   as published                        ENDPOINT
    boundaries  true boundaries alone               prior   the wide prior alone               both    the two together
    fixed       both, noise 0.10
    matched     both, noise s_t                     ENDPOINT
    prior fixed, prior matched                      the method's own detector, the wide prior, noise 0.10 and s_t (third amendment)

SETTINGS {method: {name: (settings of the runner, noise)}}: other settings of the methods' own detectors, prior [1, 30].  The runner's hazard is 1 / (lambda + run
length in rows), as published with lambda = 200: "lambda 20" is what the specification calls hazard 1/20.  "constant hazard 0.02" is 0.02 for every batch, whatever the run length.
OWN = the cells with the method's own detector; TOLD = the cells that are given the true change points; DRIFTING = the cells on MODE0, which has no boundaries to give.
A run stops (told) unless its restarts are what its name says: s13's harness calls a restart at a given boundary "oracle", and a cell of TOLD has these, at every true boundary, and
no others, any other configuration none.  It stops too unless the harness drew with the particle seed of the design: on a redraw the split id.

ADAPTIVE NOISE.  s_t^2 = max(0.10^2, min over the 1,201 points of [1, 30] of SSE_t / N), from the emulator under test (scales): the scale of our filter
(recall_refit.filters.Shared.s2), bit for bit.  The runner builds one ModelConfig per run and hands it to every update; all it computes with the noise reads
model.sigma_eps at that moment: the particles' weights and moves, the experts' predictive masses, C-E's score.  So Watch, a subclass of the runner's calibrator, sets
model.sigma_eps = s_t before batch t is processed.  One copy is made earlier: the exact discrepancy of B-E (and of C-E) keeps the noise variance of the batch its expert was
born in (obs_noise_var, "sigma_eps" in the runner's settings); Watch brings it to s_t^2 too, so that a batch has one noise everywhere.  With a constant scale of 0.10 this
is the runner's own option sigma_eps_s = 0.10 bit for bit.  RRA's discrepancy fits its own noise.

ALARMS (alarms): the batches where a run with the method's detector began a new posterior of theta from the prior: B-E and RRA "full", C-E "wcusum".  In both the new
expert processes the batch of the alarm, so the new segment BEGINS WITH THAT BATCH, and a method that raises its alarm in the first batch of a new level estimates that batch from
the prior and this batch alone.  "delta_only" (B-E: the discrepancy alone is renewed, the particles stay) is no alarm of theta.  Any other word stops the run.
answers: for every true change, whether such an alarm came in that batch ("at once"), in a later batch of the same segment ("later") or not at all ("never").

PROJECTED TARGETS (targets): for every level the theta in [1, 30] min that minimises the squared error of the emulator under test over all 200 rows of the level, on 291 points
0.1 min apart and then on 201 points 0.001 min apart around the best of them.  Ac's are A's.

C-E WITH TRUE BOUNDARIES has one expert, no detector, and its particles never use the discrepancy: its discrepancy and its score change no estimate and draw no random number
(s13's finding).  They are left out there (lean), which gives the same numbers.

MASS OUTSIDE [1, 30] min after every batch, for every cell (s13 recorded that outside the prior)."""
from __future__ import annotations

import contextlib
import math
from typing import Dict, List, Optional, Sequence

import numpy as np

import tools.compare_brpc_plantsim as C
from calib.recall import dim_real as D
from calib.recall import dim_screen as DS
from tools.recall_explore import core
from tools.recall_grid import arms as G
from tools.recall_refit import filters as F

from . import emulators as EM
from . import streams as S
from .emulators import fail

METHODS = C.MAIN                                         # B-E, C-E, RRA
ADAPTIVE = "adaptive"
CONSTANT = dict(hazard_type="constant", hazard_lambda=50.0)
CELLS = {"published": ("paper", "detect", None), "boundaries": ("paper", "oracle", None), "prior": ("ours", "detect", None), "both": ("ours", "oracle", None),
         "fixed": ("ours", "oracle", C.SIG), "matched": ("ours", "oracle", ADAPTIVE),
         "prior fixed": ("ours", "detect", C.SIG), "prior matched": ("ours", "detect", ADAPTIVE)}
ENDPOINTS, OTHERS = ("published", "matched"), ("boundaries", "prior", "both", "fixed", "prior fixed", "prior matched")
OWN, DRIFTING = ("published", "prior", "prior fixed", "prior matched"), ("published", "prior")
TOLD = ("boundaries", "both", "fixed", "matched")
HELD = ("published", "boundaries", "prior", "both", "fixed")                                 # s13 has these
CUSUM, ROWS = (lambda **k: {f"controller_wcusum_{a}": b for a, b in k.items()}), dict(restart_margin=0.0, restart_cooldown=0)
SETTINGS = {
    "C-E": {"warm-up 1": (CUSUM(warmup_batches=1), None), "warm-up 1, threshold 0.10, kappa 0.10": (CUSUM(warmup_batches=1, threshold=0.10, kappa=0.10), None),
            "warm-up 2": (CUSUM(warmup_batches=2), None), "warm-up 1, noise 0.10": (CUSUM(warmup_batches=1), C.SIG)},
    "B-E": {"lambda 20": (dict(hazard_lambda=20.0), None), "margin 0, cooldown 0": (ROWS, None), "lambda 20, margin 0, cooldown 0": (dict(ROWS, hazard_lambda=20.0), None),
            "lambda 20, margin 0, cooldown 0, noise 0.10": (dict(ROWS, hazard_lambda=20.0), C.SIG), "constant hazard 0.02": (CONSTANT, None),
            "constant hazard 0.02, adaptive noise": (CONSTANT, ADAPTIVE)},
    "RRA": {"constant hazard 0.02": (CONSTANT, None), "constant hazard 0.02, adaptive noise": (CONSTANT, ADAPTIVE)}}
KNOBS = ("hazard_type", "hazard_lambda", "restart_margin", "restart_cooldown", *CUSUM(warmup_batches=0, window=0, threshold=0, kappa=0))
CASES = ("at once", "later", "never")
THETA_ALARMS, DELTA_ALARMS = ("full", "wcusum"), ("delta_only",)


def configuration(method: str, cell: str) -> tuple:
    """(prior, boundaries, noise, the detector's settings) of a cell or of one of the method's SETTINGS."""
    if cell in CELLS:
        return (*CELLS[cell], {})
    if cell not in SETTINGS[method]:
        fail(f"{method} has no configuration {cell}")
    knobs, noise = SETTINGS[method][cell]
    return "ours", "detect", noise, knobs


# ------------------------------------------------------------------------------------------------------------ noise
def curves(under, x_s, theta_s) -> np.ndarray:
    """[M, N]: the predictions of the emulator under test at every theta and input, on the standardised response."""
    x_s, theta_s = np.asarray(x_s, float).reshape(-1, 5), np.asarray(theta_s, float).reshape(-1)
    if isinstance(under, EM.Ensemble):
        X = np.column_stack([np.tile(x_s, (len(theta_s), 1)), np.repeat(theta_s, len(x_s))])
        return under.predict_y_s_from_Xfull_s(X).reshape(len(theta_s), len(x_s))
    e = D.emulator()
    return e.y_sim(x_s, theta_s if under == EM.A else EM.clip_s(theta_s, e.theta_mu, e.theta_sd))


def scales(under, batches: Sequence[dict]) -> List[float]:
    """s_t^2 of every batch (module text)."""
    prob = core.context().prob
    points = G.grid_of(prob, F.POINTS).x
    return [float(DS.s2_value("floor", ((np.asarray(b["y"], float)[None, :] - curves(under, b["x"], points)) ** 2).sum(1).min(), len(b["y"]), 1, prob.sigma_floor ** 2))
            for b in batches]


def targets(under, st) -> Dict[str, float]:
    """{level: projected target, minutes} on the stream's kind of responses (module text)."""
    (x, y, level), e, out = S.rows(st), D.emulator(), {}
    lo, hi = EM.LOW, EM.HIGH
    for L in np.unique(level):
        a, b = x[level == L], y[level == L]
        best = lambda m: float(m[((b[None, :] - curves(under, a, e.theta_s(m))) ** 2).sum(1).argmin()])
        near = best(np.linspace(lo, hi, 291))
        out[str(L)] = best(np.clip(near + np.linspace(-0.1, 0.1, 201), lo, hi))
    return out


# ------------------------------------------------------------------------------------------------------------ one run
def told(cell: str, r: dict, st) -> None:
    """Stops unless the run r of the harness was given the change points if, and only if, its cell says so, and drew with its own particle seed (module text)."""
    given = [int(t) for t, k in r["restarts"] if k == "oracle"]
    if given != ([int(s["tau"]) for s in st.segments if int(s["tau"])] if cell in TOLD else []) or (cell in TOLD and len(given) != len(r["restarts"])):
        fail(f"{r['method']}, {cell}, {st.unit.name}: " + ("not at every true change point, and there alone" if cell in TOLD else "it was given true change points"))
    if r["seed"] != (st.unit.particle if st.unit.arm in S.ONCE else st.unit.split):
        fail(f"{r['method']}, {cell}, {st.unit.name}: drawn with particle seed {r['seed']}")


@contextlib.contextmanager
def watched(R, s2: Optional[Sequence[float]], lean: bool, log: list, knobs: dict):
    """The runner's calibrator for one run: noise per batch, C-E's shortcut, the mass outside [1, 30] into log, the detector's settings as it has them into knobs (module text)."""
    keep = R.OnlineBayesCalibrator

    class Watch(keep):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._batch = 0
            knobs.update({k: getattr(self.bocpd.config, k) for k in KNOBS})
            if lean:
                none = dict(raw=math.nan, clipped=math.nan, mean_logpred=math.nan, calibration_gap=math.nan)
                self.bocpd._pre_update_score_batch = lambda *_: dict(none)
                self.bocpd._update_delta_after_batch = lambda *_: None

        def step_batch(self, X, Y, verbose=False):
            if s2 is not None:
                self.cfg.model.sigma_eps = math.sqrt(s2[self._batch])
                for e in self.bocpd.experts:
                    if getattr(e.delta_state, "obs_noise_var", None) is not None:
                        e.delta_state.obs_noise_var = self.cfg.model.sigma_eps ** 2
            rec = super().step_batch(X, Y, verbose=verbose)
            self._batch += 1
            log.append((*C.particle_facts(self.bocpd.experts, R.gt.theta_mu, R.gt.theta_sd, EM.LOW, EM.HIGH)[:3], float(self.cfg.model.sigma_eps)))
            return rec
    R.OnlineBayesCalibrator = Watch
    try:
        yield
    finally:
        R.OnlineBayesCalibrator = keep


@contextlib.contextmanager
def detector(knobs: dict):
    """Inside, the runner's settings of a method with these in the place of its own."""
    keep = C.method_meta
    C.method_meta = lambda R, method: {name: dict(m, **knobs) for name, m in keep(R, method).items()}
    try:
        yield
    finally:
        C.method_meta = keep


def admitted(under, st, freeze: Optional[dict]) -> None:
    """A network of E meets responses of the plant only as a file that a study's freeze record names by its digest."""
    if not (st.real and isinstance(under, EM.Ensemble)):
        return
    f = freeze or {}
    named = {k: v.get("sha256") for k, v in (f.get("networks") or {}).items()}
    if f.get("development") is not False or f.get("name") != "freeze" or any(getattr(n, "digest", None) is None or named.get(EM.N.name_of(n.kind, n.seed)) != n.digest
                                                                             for n in under.nets):
        fail(f"{under.name}: no network of E meets the plant's responses without the freeze record of the study it comes from")


def run(method: str, cell: str, under, st, s2: Optional[Sequence[float]] = None, freeze: Optional[dict] = None) -> dict:
    """One run.  s2: scales(under, st.batches) if they are there already.  theta, sd [batches] in minutes; restarts [[batch, kind]]; low, high, outside [batches]: smallest
    and largest particle and the posterior mass outside [1, 30] min; noise [batches]."""
    prior, restart, noise, knobs = configuration(method, cell)
    admitted(under, st, freeze)
    if restart == "oracle" and not st.segments:
        fail(f"{method}, {cell}: {st.unit.name} has no boundaries to give")
    R, log, T, has = C.runner(), [], len(st.batches), {}
    if noise == ADAPTIVE:
        s2 = scales(under, st.batches) if s2 is None else s2
        if len(s2) != T:
            fail("one noise scale per batch")
    with EM.installed(R, under) as emu, watched(R, s2 if noise == ADAPTIVE else None, method == "C-E" and restart == "oracle", log, has), detector(knobs), S.fed():
        r = C.run_brpc(method, st.unit.particle, st, prior, restart, batch=int(st.batches[0]["N"]), sigma_eps_s=None if noise == ADAPTIVE else noise)
    if len(r["theta"]) != T or len(log) != T or np.abs(np.array(r["truth"]) - C.truth_minutes(st)).max() > 1e-9:
        fail(f"{method}, {cell}: not one estimate per batch of this stream")
    told(cell, r, st)
    if not np.isfinite([r["theta"], r["sd"]]).all():
        fail(f"{method}, {cell}: an estimate is not finite")
    low, high, outside, used = (list(v) for v in zip(*log))
    if used != ([math.sqrt(v) for v in s2] if noise == ADAPTIVE else [noise or DEFAULT_NOISE] * T):
        fail(f"{method}, {cell}: the runner did not work with the noise of this cell")
    if any(has[k] != v for k, v in knobs.items()):
        fail(f"{method}, {cell}: the detector did not have the settings of this cell")
    if not st.segments:                                  # the runner's precision and recall are about jumps
        r.update(precision_at2=None, recall_at2=None)
    return dict(method=method, cell=cell, emulator=under if isinstance(under, str) else under.name, theta=r["theta"], sd=r["sd"], restarts=r["restarts"], low=low, high=high,
                outside=outside, noise=used, detector=has, precision_at2=r["precision_at2"], recall_at2=r["recall_at2"], experts=r["n_experts"], seconds=r["seconds"],
                rows=dict(asked=emu.asked, evaluated=emu.evaluated) if hasattr(emu, "asked") else None)


DEFAULT_NOISE = 0.05                                     # the runner's sigma_eps


def alarms(r: dict) -> List[int]:
    """The batches with which a new posterior of theta begins, of a run with the method's detector (module text)."""
    if configuration(r["method"], r["cell"])[1] != "detect":
        fail(f"{r['cell']}: a run without a detector has no alarms")
    odd = {k for _, k in r["restarts"]} - {*THETA_ALARMS, *DELTA_ALARMS}
    if odd:
        fail(f"unknown kinds of restart: {', '.join(sorted(odd))}")
    return [int(t) for t, k in r["restarts"] if k in THETA_ALARMS]


def answers(r: dict, segments: Sequence[dict], truth: Sequence[float]) -> List[tuple]:
    """[(case of CASES, error of the change batch in minutes)], one per true change (module text)."""
    at, out = alarms(r), []
    for s in segments[1:]:
        a, b = int(s["tau"]), int(s["tau"]) + int(s["len"])
        case = "at once" if a in at else "later" if any(a < t < b for t in at) else "never"
        out.append((case, float(r["theta"][a] - truth[a])))
    return out


# ------------------------------------------------------------------------------------------------------------ the saved runs of s13
def saved_file(method: str, cell: str, u: S.Unit):
    """The record of s13 that holds this run: the noise of 0.10 is a part of its own for B-E and RRA."""
    part = "sigma" if cell == "fixed" and method != "C-E" else "brpc"
    tail = f"s{u.particle:02d}" if u.arm == S.PAPER else f"s{u.seed}_k{u.split:03d}"
    return C.ROOT / C.OUT / "runs" / f"{part}_{u.arm}_{method}_{tail}.json"


def same_as_saved(r: dict, st) -> int:
    """The number of values of a run with A that were compared with s13's record and are the same: theta, sd, alarms, batch by batch; stops at any other.  0: s13 has no
    such run (another noise or setting, MODE0, or artificial responses)."""
    import json
    if r["cell"] not in HELD or not st.real or st.unit.arm not in S.ARMS:
        return 0
    f = saved_file(r["method"], r["cell"], st.unit)
    if not f.is_file():
        fail(f"s13 has no {f.name}")
    s = json.loads(f.read_text(encoding="utf-8"))
    (c,) = [c for c in s["configs"] if (c["prior"], c["restart"], c["sigma_eps_s"]) == CELLS[r["cell"]]]
    if s["digest"] != C.digest(st) or c["seed"] != st.unit.particle:
        fail(f"{f.name}: another stream or particle seed")
    bad = [k for k in ("theta", "sd", "restarts") if c[k] != r[k]]
    if bad:
        fail(f"{r['method']}, {r['cell']}, {st.unit.name}: not s13's numbers ({', '.join(bad)})")
    return len(r["theta"]) + len(r["sd"]) + len(r["restarts"])
