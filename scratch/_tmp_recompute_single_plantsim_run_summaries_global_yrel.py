from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calib.run_plantSim_v3_std import _plantsim_event_stats, summarize_metrics


ROOT = Path("figs/paper_markov_q_rerun_20260527")
RUN_DIRS = [
    ROOT / "plantsim_seed5_bs20_brrpc_rra",
    ROOT / "plantsim_seed5_bs20_bc80_da",
    ROOT / "plantsim_seed5_bs20_wardpf_tuned",
]

METRIC_COLS = [
    "theta_rmse",
    "theta_crps",
    "y_rmse",
    "y_crps",
    "y_pointwise_rmse",
    "y_rel_rmse",
    "y_rel_crps",
    "y_pointwise_rel_rmse",
    "y_pointwise_rel_crps",
    "restart_count",
    "precision_at2",
    "recall_at2",
    "f1_at2",
    "mean_delay_at2",
    "num_true_cp",
    "num_restart",
    "runtime_sec",
]


def recompute_run(run_dir: Path) -> None:
    seed_path = run_dir / "plant_method_mode_seed_summary.csv"
    if not seed_path.exists():
        return
    backup = run_dir / "backup_before_global_yrel_update"
    backup.mkdir(parents=True, exist_ok=True)
    for name in (
        "plant_method_mode_seed_summary.csv",
        "plant_method_mode_summary.csv",
        "plant_method_mode_summary_mean_std.csv",
    ):
        path = run_dir / name
        if path.exists():
            pd.read_csv(path).to_csv(backup / name, index=False)

    template = pd.read_csv(seed_path)
    rows = []
    for _, base_row in template.iterrows():
        method = str(base_row["method"])
        seed = int(base_row["seed"])
        mode = int(base_row["mode"])
        pt_path = run_dir / "seed_runs" / f"seed{seed:02d}" / f"plantSim_results_mode{mode}.pt"
        payload = torch.load(pt_path, map_location="cpu", weights_only=False)
        result = payload[method]
        metrics = summarize_metrics(result)
        event_metrics = _plantsim_event_stats(result, mode=mode, theta_jump_threshold=4.0)
        row = base_row.to_dict()
        row.update(
            theta_rmse=float(metrics["theta_rmse"]),
            theta_crps=float(metrics["theta_crps"]),
            y_rmse=float(metrics["y_rmse"]),
            y_crps=float(metrics["y_crps"]),
            y_pointwise_rmse=float(metrics["y_pointwise_rmse"]),
            y_rel_rmse=float(metrics["y_rel_rmse"]),
            y_rel_crps=float(metrics["y_rel_crps"]),
            y_pointwise_rel_rmse=float(metrics["y_pointwise_rel_rmse"]),
            y_pointwise_rel_crps=float(metrics["y_pointwise_rel_crps"]),
            restart_count=float(metrics["restart_count"]),
            precision_at2=float(event_metrics["precision_at2"]),
            recall_at2=float(event_metrics["recall_at2"]),
            f1_at2=float(event_metrics["f1_at2"]),
            mean_delay_at2=float(event_metrics["mean_delay_at2"]),
            num_true_cp=float(event_metrics["num_true_cp"]),
            num_restart=float(event_metrics["num_restart"]),
            runtime_sec=float(metrics["runtime_sec"]),
        )
        rows.append(row)

    df = pd.DataFrame(rows)
    first_cols = ["seed", "mode", "batch_size", "num_particles", "profile", "max_batches", "method"]
    ordered_cols = first_cols + METRIC_COLS
    rest_cols = [c for c in df.columns if c not in ordered_cols]
    df = df[ordered_cols + rest_cols]
    df.to_csv(seed_path, index=False)

    group_cols = ["mode", "batch_size", "num_particles", "profile", "max_batches", "method"]
    df_mean = df.groupby(group_cols, as_index=False, dropna=False)[METRIC_COLS].mean()
    df_mean.to_csv(run_dir / "plant_method_mode_summary.csv", index=False)

    df_mean_std = df.groupby(group_cols, as_index=False, dropna=False)[METRIC_COLS].agg(["mean", "std"])
    df_mean_std.columns = [
        col[0] if col[1] == "" else f"{col[0]}_{col[1]}"
        for col in df_mean_std.columns.to_flat_index()
    ]
    df_mean_std.to_csv(run_dir / "plant_method_mode_summary_mean_std.csv", index=False)
    print(f"updated {run_dir}")


def main() -> None:
    for run_dir in RUN_DIRS:
        recompute_run(run_dir)


if __name__ == "__main__":
    main()
