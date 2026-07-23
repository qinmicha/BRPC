from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calib.run_plantSim_v3_std import _plantsim_event_stats, summarize_metrics


ROOT = Path("figs/paper_markov_q_rerun_20260527")
MAIN = ROOT / "plantsim_seed5_bs20"
BACKUP = MAIN / "backup_before_global_yrel_update"

SOURCE_BY_METHOD = {
    "B-BRPC-E-new-k3e-03": MAIN,
    "B-BRPC-E-new-k1e-02": MAIN,
    "B-BRPC-E-new-k3e-02": MAIN,
    "C-BRPC-E-new-k3e-03": MAIN,
    "C-BRPC-E-new-k1e-02": MAIN,
    "C-BRPC-E-new-k3e-02": MAIN,
    "B-BRPC-RRA": ROOT / "plantsim_seed5_bs20_brrpc_rra",
    "BC": ROOT / "plantsim_seed5_bs20_bc80_da",
    "DA": ROOT / "plantsim_seed5_bs20_wardpf_tuned",
}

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


def _load_payload(method: str, seed: int, mode: int) -> dict:
    run_dir = SOURCE_BY_METHOD[method]
    pt_path = run_dir / "seed_runs" / f"seed{seed:02d}" / f"plantSim_results_mode{mode}.pt"
    payload = torch.load(pt_path, map_location="cpu", weights_only=False)
    return payload[method]


def main() -> None:
    seed_path = MAIN / "plant_method_mode_seed_summary.csv"
    mean_path = MAIN / "plant_method_mode_summary.csv"
    mean_std_path = MAIN / "plant_method_mode_summary_mean_std.csv"

    BACKUP.mkdir(parents=True, exist_ok=True)
    for path in (seed_path, mean_path, mean_std_path):
        if path.exists():
            pd.read_csv(path).to_csv(BACKUP / path.name, index=False)

    template = pd.read_csv(seed_path)
    rows = []
    for _, base_row in template.iterrows():
        method = str(base_row["method"])
        seed = int(base_row["seed"])
        mode = int(base_row["mode"])
        result = _load_payload(method, seed, mode)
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
    first_cols = [
        "seed",
        "mode",
        "batch_size",
        "num_particles",
        "profile",
        "max_batches",
        "method",
    ]
    ordered_cols = first_cols + METRIC_COLS
    rest_cols = [c for c in df.columns if c not in ordered_cols]
    df = df[ordered_cols + rest_cols]

    df.to_csv(seed_path, index=False)
    print(f"updated {seed_path}")

    group_cols = ["mode", "batch_size", "num_particles", "profile", "max_batches", "method"]
    df_mean = df.groupby(group_cols, as_index=False, dropna=False)[METRIC_COLS].mean()
    df_mean.to_csv(mean_path, index=False)
    print(f"updated {mean_path}")

    df_mean_std = df.groupby(group_cols, as_index=False, dropna=False)[METRIC_COLS].agg(["mean", "std"])
    df_mean_std.columns = [
        col[0] if col[1] == "" else f"{col[0]}_{col[1]}"
        for col in df_mean_std.columns.to_flat_index()
    ]
    try:
        df_mean_std.to_csv(mean_std_path, index=False)
        print(f"updated {mean_std_path}")
    except PermissionError:
        alt = MAIN / "plant_method_mode_summary_mean_std_global_yrel.csv"
        df_mean_std.to_csv(alt, index=False)
        print(f"{mean_std_path} is locked; wrote {alt}")

    check = df_mean[df_mean["method"].isin(["B-BRPC-E-new-k3e-02", "C-BRPC-E-new-k3e-02", "DA"])][
        ["method", "mode", "y_rmse", "y_pointwise_rmse", "y_rel_rmse", "y_pointwise_rel_rmse"]
    ].sort_values(["mode", "method"])
    print(check.to_csv(index=False))
    print(f"backed up old tables under {BACKUP}")


if __name__ == "__main__":
    main()
