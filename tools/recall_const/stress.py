"""The stress streams of v5.16 and their segment boundaries (specification docs/notes/v516_spec.md, part Stress and its decisions 5-9).

Drifting streams, the paper's own (Appendix E) from the repository's generators, unchanged, 20 rows per batch, seed = the study's seed:
  slope   run_synthetic_slope_deltaCmp.ThetaDrivenSlopeDataStream as in that runner: 600 observations, theta* = 1.5 + s t, s = 0.0005 ..
          0.0025 per observation (setting), noise sd 0.2;  pure drift.
  mixed   run_synthetic_mixed_thetaCmp.MixedThetaDataStream with that runner's main profile: 600 observations, drift scale 0.009, jump
          scale 0.28 or 0.38 (setting), two jumps.
  mode0   v3_utils.StreamClass(0) on physical_data.csv: theta = 11.5 + 8.5 sin(2 pi t / 400) min, 1,200 rows;  pure drift.  One data set: a
          seed only moves the particles (the detector's and the reference filters').
  mode2   the same rows with run_plantSim_v3_std's jump plan (at most 5 jumps of more than 500 s, after 180-320 rows each, plan seed = the seed).
          Jumps fall inside batches, the last batch may be short, and a backward jump emits rows again that the stream has shown before.
Sudden stream with revisits (decision 9):
  R4      v5.8's redraws, the very streams of the study's part R4 (4 rows, 24 segments of 12 batches, every level four times; seed and
          split id): with their true boundaries they are that part, here only with wrong ones.
slope and mixed are the 1-D problem on [0, 3] (arms.toy), the others PlantSim on [1, 30] min (arms.plant).
One repair: the runners' map from theta* to the physical parameter starts at theta* = 1.087, but the mixed generator goes down to 1.02; below
1.087 the map gives -inf and the responses are nan (2 of 400 development streams).  phi2 adds LOWER nodes of the same spacing below the
runners' first one; from 1.087 on every value stays the runners' own, bit for bit.
Truth per batch, for scoring only: the L2 projection of the batch's response (AddSinFamily.theta_star, grid step 0.001; the runners' own
metric takes it on a 0.005 grid); the mean of the rows' theta.  True change = the batch that holds the first row after a jump.
Boundaries (first batches of the later segments), one set per stream and condition, the same for every arm:
  uninterrupted   none: one segment (pure drift only);
  detected        the alarms of the paper's C-BRPC-E run on the same stream by its own runner: windowed CUSUM of the batch log surprise (window 4,
                  threshold and kappa 0.25, 3 warm-up batches), 1,024 particles, seed = the seed.  An alarm at batch i uses the batches up to
                  i and starts a segment there, before any arm's estimate after i;
  delayed         every true change two batches late (streams with jumps);
  missed          every other true change missed, the first one included; the others on time (streams with jumps).
Scored from the first true change on (pure drift: from the first batch on), so later segments that borrow from a contaminated one count.
What wrong boundaries do to an arm.  The arms get the boundaries of the condition and nothing else.  A late one: the first two batches of a
level are filtered as the end of the segment before it and stored with it.  A missed one: nothing restarts, n runs on (13, 14, .. in R4),
so there is no new query and no retrieval at the new level, also where it is a revisit: selection and veto stay those of the merged
segment's first six batches.  Memory of a merged segment: one entrance per window of six batches, those across the missed change included
(R4: 19 windows); moving dynamics store the smoothed law of each window's first batch given all batches of both levels, constant ones a
single law for all of them, the flat-start posterior of both levels' batches together."""
from __future__ import annotations

import contextlib
import io
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_real
from tools.recall_explore import core as C

from . import arms as A

ROWS, TOTAL, NOISE = 20, 600, 0.2
THETA0, DRIFT, WIGGLE = 1.5, 0.009, 0.015        # slope's start; mixed: drift scale, sd of the smooth perturbation
SETTINGS = {"slope": (0.0005, 0.001, 0.0015, 0.002, 0.0025), "mixed": (0.28, 0.38), "mode0": (0.0,), "mode2": (0.0,)}
PLAN = dict(max_jumps=5, min_gap_theta=500.0, min_interval=180, max_interval=320, min_jump_span=40)      # run_plantSim, mode 2
CONDITIONS = {"slope": ("uninterrupted", "detected"), "mode0": ("uninterrupted", "detected"),
              "mixed": ("detected", "delayed", "missed"), "mode2": ("detected", "delayed", "missed"), "R4": ("delayed", "missed")}
REPLAY = ("plant1-replay", 4)                    # R4: stream and rows per batch
DELAY = 2
DETECTOR = "C-BRPC-E"
PHI2, LOWER = (3.0, 12.0, 300), 20                # the runners' grid of the physical parameter; the nodes added below it (module text)
CSV = C.ROOT / "physical_data.csv"
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
minutes = lambda p, th: float(p.err_zero + p.err_scale * float(np.asarray(th, float).reshape(-1)[0]))        # a truth in the saved unit
_PHI2 = None


# ------------------------------------------------------------------------------------------------------------ streams
def phi2():
    """The runners' map from theta* to the physical parameter, extended downwards (module text)."""
    global _PHI2
    if _PHI2 is None:
        from calib.run_synthetic_slope_deltaCmp import build_phi2_from_theta_star
        g = np.linspace(*PHI2)
        g = np.concatenate([g[0] - (g[1] - g[0]) * np.arange(LOWER, 0, -1), g])
        _PHI2 = build_phi2_from_theta_star(phi2_grid=g, theta_grid=np.linspace(0.0, 3.0, 600))[0]
    return _PHI2


def synthetic(kind: str, seed: int, setting: float):
    """The runner's stream object."""
    if kind == "slope":
        from calib.run_synthetic_slope_deltaCmp import ThetaDrivenSlopeDataStream
        return ThetaDrivenSlopeDataStream(total_T=TOTAL, batch_size=ROWS, noise_sd=NOISE, theta0=THETA0, theta_slope=setting, phi2_of_theta=phi2(),
                                          seed=int(seed))
    from calib.run_synthetic_mixed_thetaCmp import MixedThetaDataStream
    return MixedThetaDataStream(total_T=TOTAL, batch_size=ROWS, noise_sd=NOISE, phi2_of_theta=phi2(), drift_scale=DRIFT, jump_scale=setting,
                                theta_noise_sd=WIGGLE, seed=int(seed))


def plantsim(kind: str, seed: int):
    from calib.v3_utils import JumpPlan, StreamClass
    return StreamClass(0, csv_path=str(CSV), jump_plan=JumpPlan(**PLAN, seed=int(seed)) if kind == "mode2" else None)


def replay(seed: int, split: int, name: str = REPLAY[0], rows: int = REPLAY[1]):
    """A redraw of a v5.8 stream (dim_real.make_real_stream, --row_split both, real responses)."""
    return dim_real.make_real_stream(name, int(seed), batch=rows, row_split="both", split_id=int(split), response="real")


def make(kind: str, seed: int, setting: float) -> SimpleNamespace:
    """problem; batches (x, y as the filters take them; raw = the generator's own numbers); theta (truth per batch, in the problem's saved unit);
    changes (true change batches); source (the generator's object or, R4, dim_real's stream).  setting of R4: the split id."""
    batches, theta, changes = [], [], []
    if kind in ("slope", "mixed"):
        p, src = A.toy(), synthetic(kind, seed, setting)
        for _ in range(TOTAL // ROWS):
            x, y = (v.numpy().astype(np.float64) for v in src.next())
            phi = src.phi_history[-1]
            batches.append(dict(x=x.reshape(-1, 1), y=y.reshape(-1), raw=(x, y)))
            theta.append(float(p.prob.theta_star((phi[0], [phi[1]], phi[2]))[0][0]))
        changes = [int(c) for c in getattr(src, "cp_batches", ())]
    elif kind == "R4":
        p, src = A.plant(), replay(seed, setting)
        batches = [dict(x=b["x"], y=b["y"]) for b in src.batches]
        theta, changes = [minutes(src.fam, b["th"]) for b in src.batches], [int(s["tau"]) for s in src.segments[1:]]
    else:
        p, src, rows, jumps = A.plant(), plantsim(kind, seed), [], []
        emu = p.prob.emu
        while True:                              # row by row: the generator's state per row shows where it jumped
            before = src._jumps_done
            try:
                rows.append([v[0] for v in src.next(1)])
            except StopIteration:
                break
            jumps += [len(rows) - 1] * (src._jumps_done - before)
        for i in range(0, len(rows), ROWS):
            X, y, th = (np.array(v) for v in zip(*rows[i:i + ROWS]))
            batches.append(dict(x=emu.x_s(X), y=emu.y_s(y), raw=(X, y)))
            theta.append(float(th.mean()))
        changes = [j // ROWS for j in jumps]
    if not all(np.isfinite(b["y"]).all() for b in batches):
        raise AssertionError(f"v5.16: {kind} {setting:g} of seed {seed} has responses that are not finite")
    return SimpleNamespace(kind=kind, setting=setting, seed=int(seed), problem=p, batches=batches, theta=np.array(theta), changes=changes,
                           source=src)


# ------------------------------------------------------------------------------------------------------------ the detector
def detector_meta() -> dict:
    """C-BRPC-E as the paper's synthetic suite configures it (1,024 particles, lambda 2)."""
    from calib.run_synthetic_cpd_suite import build_method_specs
    return {s.method: s for s in build_method_specs(1024, 2.0)}[DETECTOR].meta


def detect(st: SimpleNamespace) -> list:
    """The batches at which C-BRPC-E restarts on the stream: its own runner with its published settings (PlantSim: prior [3, 21] min), checked to have
    seen this very stream.  Draws from the global generators, which nothing of the arms uses."""
    if st.kind in ("slope", "mixed"):
        from calib.run_synthetic_mixed_thetaCmp import run_one_mixed
        from calib.run_synthetic_slope_deltaCmp import run_one_slope
        go = dict(methods={DETECTOR: dict(detector_meta())}, batch_size=ROWS, seed=st.seed, total_T=TOTAL, phi2_of_theta=phi2())
        with quiet():
            r = (run_one_slope(slope=st.setting, mode=1, **go) if st.kind == "slope" else
                 run_one_mixed(drift_scale=DRIFT, jump_scale=st.setting, theta_noise_sd=WIGGLE, noise_sd=NOISE, **go))[0][DETECTOR]
        same = len(r["X_batches"]) == len(st.batches) and all(
            np.array_equal(np.asarray(a, float).reshape(-1), b["x"].reshape(-1)) and np.array_equal(np.asarray(c, float).reshape(-1), b["y"])
            for a, c, b in zip(r["X_batches"], r["Y_batches"], st.batches))
    else:
        from tools import compare_brpc_plantsim as CB
        R = CB.runner()
        with CB.patched(R, fast=True), quiet():
            r = R.run_plantSim(2 if st.kind == "mode2" else 0, {DETECTOR: dict(R.build_methods("cpd_ablation_plus")[DETECTOR], num_particles=1024)},
                               ROWS, csv_path=str(CSV), seed=st.seed)[DETECTOR]
        same = len(r["gt_theta_hist"]) == len(st.theta) and np.abs(np.array(r["gt_theta_hist"]) - st.theta).max() < 1e-9
    if not same:
        raise AssertionError(f"v5.16: the detector's stream is not {st.kind} {st.setting:g} of seed {st.seed}")
    return [i for i, m in enumerate(r["restart_mode_hist"]) if m != "none"]


# ------------------------------------------------------------------------------------------------------------ boundaries
def boundaries(condition: str, T: int, changes, alarms) -> list:
    """The first batches of the segments after the first one (module text)."""
    b = dict(uninterrupted=lambda: [], detected=lambda: alarms, delayed=lambda: [c + DELAY for c in changes],
             missed=lambda: changes[1::2])[condition]()
    b = [int(i) for i in b if 0 < i < T]
    if b != sorted(set(b)):
        raise AssertionError("v5.16: boundaries not in order")
    return b


def segments(b, T: int) -> list:
    """(first batch, length) of every segment."""
    e = [0, *b, int(T)]
    return [(i, j - i) for i, j in zip(e[:-1], e[1:])]
