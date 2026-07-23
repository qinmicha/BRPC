from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calib.run_plantSim_v3_std import _relative_error_denom, summarize_metrics


ROOT = Path("figs/paper_markov_q_rerun_20260527")
METHOD_SOURCES = {
    "B-BRPC-E-new-k3e-02": ROOT / "plantsim_seed5_bs20",
    "C-BRPC-E-new-k3e-02": ROOT / "plantsim_seed5_bs20",
    "B-BRPC-RRA": ROOT / "plantsim_seed5_bs20_brrpc_rra",
    "BC": ROOT / "plantsim_seed5_bs20_bc80_da",
    "DA": ROOT / "plantsim_seed5_bs20_wardpf_tuned",
}


def load_result(run_dir: Path, seed: int, mode: int, method: str) -> dict:
    path = run_dir / "seed_runs" / f"seed{seed:02d}" / f"plantSim_results_mode{mode}.pt"
    payload = torch.load(path, map_location="cpu", weights_only=False)
    return payload[method]


def main() -> None:
    rows = []
    for mode in (0, 1, 2):
        for method, run_dir in METHOD_SOURCES.items():
            for seed in range(5):
                result = load_result(run_dir, seed, mode, method)
                metrics = summarize_metrics(result)
                y_true = np.asarray(result["y_true_hist"], dtype=float).reshape(-1)
                y_pred = np.asarray(result["y_pred_hist"], dtype=float).reshape(-1)
                n = min(y_true.size, y_pred.size)
                err = y_pred[:n] - y_true[:n]
                denom = _relative_error_denom(y_true[:n])
                rows.append(
                    {
                        "mode": mode,
                        "seed": seed,
                        "method": method,
                        "n": n,
                        "summary_y_rmse_batchmean": metrics["y_rmse"],
                        "pointwise_y_rmse": float(np.sqrt(np.mean(err**2))),
                        "summary_y_rel_rmse": metrics["y_rel_rmse"],
                        "global_rms_normalized_rmse": float(
                            np.sqrt(np.mean(err**2)) / np.sqrt(np.mean(y_true[:n] ** 2))
                        ),
                        "mean_abs_y": float(np.mean(np.abs(y_true[:n]))),
                        "rms_y": float(np.sqrt(np.mean(y_true[:n] ** 2))),
                        "err_weighted_by_inv_y": float(np.sqrt(np.mean((err / denom) ** 2))),
                    }
                )
    df = pd.DataFrame(rows)
    out = (
        df.groupby(["mode", "method"], as_index=False)
        .agg(
            n=("n", "mean"),
            batchmean_y_rmse=("summary_y_rmse_batchmean", "mean"),
            pointwise_y_rmse=("pointwise_y_rmse", "mean"),
            pointwise_y_rmse_std=("pointwise_y_rmse", "std"),
            pointwise_rel_rmse=("summary_y_rel_rmse", "mean"),
            global_rms_norm_rmse=("global_rms_normalized_rmse", "mean"),
            mean_abs_y=("mean_abs_y", "mean"),
            rms_y=("rms_y", "mean"),
        )
        .sort_values(["mode", "method"])
    )
    out_path = ROOT / "plantsim_seed5_bs20" / "y_metric_consistency_check.csv"
    out.to_csv(out_path, index=False)
    print(out.to_csv(index=False))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
