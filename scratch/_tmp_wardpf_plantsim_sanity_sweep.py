from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calib.run_plantSim_v3_std import init_pipeline, run_plantSim, summarize_metrics


OUT_DIR = Path("figs/paper_markov_q_rerun_20260527/wardpf_sanity_seed02_bs20")


def main() -> None:
    gt, _, _, _, _ = init_pipeline()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # Existing WardPF exposes only move/sigma/design knobs through the runner.
    # Values below are in raw-theta minutes, converted to standardized theta units.
    methods = {
        "DA-old": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=0.15 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
        ),
        "DA-move1.0": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=1.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
        ),
        "DA-move1.0-sig0.1": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=1.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
            paper_pf_sigma_obs_var=0.10 ** 2,
        ),
        "DA-move2.0-sig0.1": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=2.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
            paper_pf_sigma_obs_var=0.10 ** 2,
        ),
        "DA-move2.0-sig0.1-l1.0": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=2.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
            paper_pf_sigma_obs_var=0.10 ** 2,
            paper_pf_prior_l_median=1.0,
            paper_pf_l_min=0.20,
            paper_pf_l_max=6.0,
        ),
        "DA-move2.0-sig0.2-l1.0": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=2.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
            paper_pf_sigma_obs_var=0.20 ** 2,
            paper_pf_prior_l_median=1.0,
            paper_pf_l_min=0.20,
            paper_pf_l_max=6.0,
        ),
        "DA-move3.0-sig0.2-l1.0": dict(
            type="paper_pf",
            num_particles=128,
            paper_pf_design_x_points=24,
            paper_pf_design_theta_points=7,
            paper_pf_move_theta_std_s=3.0 / gt.theta_sd,
            paper_pf_move_logl_std=0.10,
            paper_pf_sigma_obs_var=0.20 ** 2,
            paper_pf_prior_l_median=1.0,
            paper_pf_l_min=0.20,
            paper_pf_l_max=6.0,
        ),
    }

    for mode in (2,):
        max_batches = None
        results = run_plantSim(
            mode=mode,
            methods=methods,
            batch_size=20,
            seed=2,
            max_batches=max_batches,
        )
        for method, result in results.items():
            metrics = summarize_metrics(result)
            row = {
                "mode": int(mode),
                "seed": 2,
                "batch_size": 20,
                "method": method,
                "theta_rmse": float(metrics["theta_rmse"]),
                "theta_crps": float(metrics["theta_crps"]),
                "y_rmse": float(metrics["y_rmse"]),
                "y_crps": float(metrics["y_crps"]),
                "y_rel_rmse": float(metrics["y_rel_rmse"]),
                "y_rel_crps": float(metrics["y_rel_crps"]),
                "runtime_sec": float(metrics["runtime_sec"]),
            }
            rows.append(row)
            print(row)

    out_csv = OUT_DIR / "wardpf_sanity_seed02_bs20.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out_csv}")


if __name__ == "__main__":
    main()
