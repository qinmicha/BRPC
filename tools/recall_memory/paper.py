"""The paper's own methods in v5.25 (docs/notes/v525_spec.md, "Arms and the paper's methods"): B-E, C-E and RRA through tools/compare_brpc_plantsim.py, prediction on.

    six configurations   method x noise: 0.05 = as published (the runner's default, nothing is set), 0.10 = its option sigma_eps_s
    prior                [1, 30] min; TRUE boundaries (the experts are emptied before the first batch of every segment, the detector is off); particle seed = the split id, as in s13
A run is runner(), method_meta, patched(R, st, "ours", the segment starts, fast False, log), R.run_plantSim(1, meta, batch, csv_path, seed).  The runner asks predict_batch(inputs of batch t + 1)
before step_batch(t + 1): its forecast too comes from the old segment's state when a segment begins.

KEPT: the runner's one-batch-ahead means in raw NetRevenue (y_pred_hist), its variances divided by the squared scale of its response scaler (standardised), theta_hist, and its own summary of
the responses (summarize_metrics: y_rmse is the mean over the batches of the batch RMSE, y_rel_rmse the RMSE over all rows divided by the root mean square of the responses).
INTERVAL: mean +- 1.645 sd on the standardised scale.

CHECKED IN EVERY RUN: FedStream compares every batch with ours, element by element; y_true_hist must be our rows' responses.  Where s13 has a run of the same configuration on the same stream (18 R4
and 9 R20 streams), its whole theta trajectory must be ours exactly: turning the prediction on changes no theta.
PRE-FLIGHT, before anything else of a launch: the same comparison for all six configurations on the paper's own stream, one particle seed (preflight).  It looks at theta alone."""
from __future__ import annotations

import contextlib
import io
import json
import math
import time
from pathlib import Path
from typing import Optional

import numpy as np

import tools.compare_brpc_plantsim as C

from . import streams as S
from .streams import fail, to_raw, to_std

METHODS = ("B-E", "C-E", "RRA")
NOISE = {"0.05": None, "0.10": C.SIG}                    # what is set as sigma_eps_s
CONFIGURATIONS = tuple(f"{m} {v}" for m in METHODS for v in NOISE)
WIDTH = 1.645                                            # standard deviations on either side
S13 = f"{C.OUT}/runs"


@contextlib.contextmanager
def fed(s):
    """Inside, the runner is handed the responses of a Stream that does not have the plant's (the look-ahead check)."""
    keep = C.FedStream

    class Fed(keep):
        def __init__(self, st, R):
            super().__init__(st, R)
            self.y = s.raw
    try:
        if not s.plant:
            C.FedStream = Fed
        yield
    finally:
        C.FedStream = keep


def configuration(R, method: str, noise: str) -> dict:
    """The runner's settings of a method; stops if "published" is not noise 0.05."""
    meta = C.method_meta(R, method)
    for m in meta.values():
        if "sigma_eps_s" in m or float(R._default_sigma_eps_s()) != 0.05:
            fail(f"{method}: its published noise is not the runner's default 0.05")
        if NOISE[noise] is not None:
            m["sigma_eps_s"] = float(NOISE[noise])
    return meta


def run(s, method: str, noise: str) -> dict:
    """One configuration on a Stream (module text): point, low, high raw and standardised, theta [batches] in minutes, the runner's summary of the responses."""
    R, t0, log = C.runner(), time.perf_counter(), []
    with fed(s), C.patched(R, s.st, "ours", {a for a, _ in s.segments}, False, log), contextlib.redirect_stdout(io.StringIO()):
        res = R.run_plantSim(1, configuration(R, method, noise), len(s.rows[0]), csv_path=str(C.ROOT / "physical_data.csv"), seed=int(s.unit.split))
    (r,) = res.values()
    rows, theta = np.concatenate(s.rows[1:]), np.asarray(r["theta_hist"], float)
    if not np.array_equal(np.asarray(r["y_true_hist"], float), s.raw[rows]) or len(theta) != len(s.rows):
        fail(f"{method} {noise} on {s.unit.name}: the runner's responses are not those of our rows")
    if np.abs(np.asarray(r["gt_theta_hist"], float) - s.truth.theta).max() > 1e-9:
        fail(f"{method} {noise} on {s.unit.name}: the runner's true thetas are not the stream's")
    raw, sd = np.asarray(r["y_pred_hist"], float), np.sqrt(np.asarray(r["y_var_hist"], float)) / float(R.gt.y_scaler.scale_[0])
    m, own = to_std(raw), R.summarize_metrics(r)
    std = np.vstack([m, m - WIDTH * sd, m + WIDTH * sd])
    if not np.isfinite(std).all() or not (sd > 0).all():
        fail(f"{method} {noise} on {s.unit.name}: a forecast or its variance is no number")
    return dict(std=std, raw=np.vstack([raw, to_raw(std[1:])]), sd=sd, theta=theta, runner={k: float(own[k]) for k in ("y_rmse", "y_rel_rmse", "y_pointwise_rmse", "theta_rmse")},
                seconds=time.perf_counter() - t0)


def saved(unit, method: str, noise: str, folder=None) -> Optional[Path]:
    """s13's file with this configuration on this stream, if there is one."""
    part = "brpc" if NOISE[noise] is None or method == "C-E" else "sigma"
    which = f"s{unit.seed:02d}" if unit.arm == "PAPER" else f"s{unit.seed}_k{unit.split:03d}"
    f = Path(C.ROOT / S13 if folder is None else folder) / f"{part}_{unit.arm}_{method}_{which}.json"
    return f if f.is_file() else None


def chosen(record: dict, noise: str) -> dict:
    """The one configuration of a record of s13 with prior [1, 30], true boundaries and this noise."""
    got = [c for c in record["configs"] if (c["prior"], c["restart"], c["sigma_eps_s"]) == ("ours", "oracle", NOISE[noise])]
    if len(got) != 1:
        fail(f"a record of s13 has {len(got)} configurations with prior [1, 30], true boundaries and noise {noise}")
    return got[0]


def same_as_saved(s, method: str, noise: str, theta: np.ndarray, folder=None) -> bool:
    """Compares the whole theta trajectory with s13's, exactly (module text); False: s13 has no such run."""
    f = saved(s.unit, method, noise, folder)
    if f is None:
        return False
    record = json.loads(f.read_text(encoding="utf-8"))
    old = np.asarray(chosen(record, noise)["theta"], float)
    if record["digest"] != C.digest(s.st) or record["method"] != method:
        fail(f"{f.name}: not this method on this stream")
    if not np.array_equal(old, theta):
        far = np.abs(old - theta).max() if old.shape == np.shape(theta) else math.inf
        fail(f"{method} {noise} on {s.unit.name}: theta is not that of the saved run in s13 (largest difference {far:.3g} min): the prediction may change no theta")
    return True


def preflight(configurations=CONFIGURATIONS, folder=None) -> dict:
    """{configuration: batches and seconds} of the runs on the paper's own stream whose theta is that of s13's record in every batch, bit for bit; stops at the first that is not, or that s13 does not have."""
    s, out = S.paper(), {}
    for c in configurations:
        method, noise = c.split(" ")
        r = run(s, method, noise)
        if not same_as_saved(s, method, noise, r["theta"], folder):
            fail(f"pre-flight: s13 has no record of {c} on the paper's own stream")
        out[c] = dict(batches=len(r["theta"]), seconds=r["seconds"])
    return out
