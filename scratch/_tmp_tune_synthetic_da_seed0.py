from __future__ import annotations

import csv
import sys
from pathlib import Path
from time import time

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calib.run_synthetic_cpd_suite import (
    _summarize_mixed_result,
    _summarize_slope_result,
    _summarize_sudden_result,
)
from calib.run_synthetic_mixed_thetaCmp import build_phi2_from_theta_star, run_one_mixed
from calib.run_synthetic_slope_deltaCmp import run_one_slope
from calib.run_synthetic_suddenCmp_tryThm import run_one_sudden


OUT_DIR = Path("figs/paper_markov_q_rerun_20260527/synthetic_da_tune_seed0")
SEED = 0
BATCH_SIZE = 20
NUM_PARTICLES = 512


def _meta(
    *,
    move: float,
    l_median: float,
    sigma_obs_var: float = 0.04,
    design_x: int = 7,
    design_theta: int = 9,
) -> dict:
    return dict(
        type="paper_pf",
        num_particles=NUM_PARTICLES,
        paper_pf_sigma_obs_var=float(sigma_obs_var),
        paper_pf_discrepancy_var=1.0 / (10.0 / 0.3),
        paper_pf_emulator_var=1.0,
        paper_pf_design_x_points=int(design_x),
        paper_pf_design_theta_points=int(design_theta),
        paper_pf_prior_l_median=float(l_median),
        paper_pf_prior_l_logsd=0.50,
        paper_pf_l_min=0.10,
        paper_pf_l_max=4.00,
        paper_pf_move_theta_std=float(move),
        paper_pf_move_logl_std=0.10,
    )


CANDIDATES = {
    "DA-oldlike": _meta(move=0.15, l_median=0.30, design_x=5, design_theta=7),
    "DA-move0.20-l0.75": _meta(move=0.20, l_median=0.75),
    "DA-move0.30-l0.75": _meta(move=0.30, l_median=0.75),
    "DA-move0.40-l0.75": _meta(move=0.40, l_median=0.75),
    "DA-move0.30-l1.00": _meta(move=0.30, l_median=1.00),
}


def _record(rows: list[dict], scenario: str, config: dict, result: dict, elapsed: float) -> None:
    for method, data in result.items():
        if scenario == "sudden":
            metrics = _summarize_sudden_result(data)
        elif scenario == "slope":
            metrics = _summarize_slope_result(data)
        elif scenario == "mixed":
            metrics = _summarize_mixed_result(data)
        else:
            raise ValueError(scenario)
        rows.append(
            dict(
                scenario=scenario,
                method=method,
                seed=SEED,
                batch_size=BATCH_SIZE,
                num_particles=NUM_PARTICLES,
                elapsed_sec=float(elapsed),
                **config,
                **metrics,
            )
        )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    methods = {name: dict(meta) for name, meta in CANDIDATES.items()}

    for magnitude in [0.5, 1.0, 2.0, 3.0]:
        for seg_len in [80, 120, 200]:
            t0 = time()
            res, _, _ = run_one_sudden(
                seg_len_L=int(seg_len),
                delta_mag=float(magnitude),
                methods=methods,
                batch_size=BATCH_SIZE,
                seed=SEED,
                out_dir=str(OUT_DIR / "sudden"),
            )
            _record(rows, "sudden", dict(magnitude=magnitude, seg_len=seg_len), res, time() - t0)

    phi2_grid = np.linspace(3.0, 12.0, 300)
    theta_grid = np.linspace(0.0, 3.0, 600)
    phi2_of_theta, _ = build_phi2_from_theta_star(phi2_grid=phi2_grid, theta_grid=theta_grid)
    for slope in [0.0005, 0.001, 0.0015, 0.002, 0.0025]:
        t0 = time()
        res, _, _ = run_one_slope(
            slope=float(slope),
            methods=methods,
            total_T=600,
            batch_size=BATCH_SIZE,
            seed=SEED,
            phi2_of_theta=phi2_of_theta,
            mode=1,
        )
        _record(rows, "slope", dict(slope=slope), res, time() - t0)

    for jump_scale in [0.28, 0.38, 0.58]:
        t0 = time()
        res, _, _, _, _ = run_one_mixed(
            drift_scale=0.008,
            jump_scale=float(jump_scale),
            methods=methods,
            batch_size=BATCH_SIZE,
            seed=SEED,
            total_T=600,
            phi2_of_theta=phi2_of_theta,
            num_particles=NUM_PARTICLES,
        )
        _record(rows, "mixed", dict(drift_scale=0.008, jump_scale=jump_scale), res, time() - t0)

    raw = pd.DataFrame(rows)
    raw.to_csv(OUT_DIR / "raw_seed0.csv", index=False)
    summary = (
        raw.groupby(["scenario", "method"], as_index=False)[["theta_rmse", "theta_crps", "y_rmse", "y_crps"]]
        .mean()
        .sort_values(["scenario", "theta_rmse", "y_rmse"])
    )
    overall = (
        raw.groupby(["method"], as_index=False)[["theta_rmse", "theta_crps", "y_rmse", "y_crps"]]
        .mean()
        .sort_values(["theta_rmse", "y_rmse"])
    )
    summary.to_csv(OUT_DIR / "scenario_summary_seed0.csv", index=False)
    overall.to_csv(OUT_DIR / "overall_summary_seed0.csv", index=False)
    print(summary.to_csv(index=False))
    print(overall.to_csv(index=False))
    with (OUT_DIR / "candidate_params.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["method", *next(iter(CANDIDATES.values())).keys()])
        writer.writeheader()
        for method, meta in CANDIDATES.items():
            writer.writerow({"method": method, **meta})


if __name__ == "__main__":
    main()
