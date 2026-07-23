from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch


ROOT = Path("figs/paper_markov_q_rerun_20260527")
SEED = 2
SEED_LABEL = f"seed{SEED:02d}"
BATCH_SIZE = 20
OUT_DIR = ROOT / f"plantsim_tracking_{SEED_LABEL}_all_modes_bs{BATCH_SIZE}"

SOURCES = [
    (
        ROOT / "plantsim_seed5_bs20" / "seed_runs" / SEED_LABEL,
        {
            "B-BRPC-E-new-k1e-02": "B-BRPC",
            "C-BRPC-E-new-k3e-02": "C-BRPC",
        },
    ),
    (
        ROOT / "plantsim_seed5_bs20_brrpc_rra" / "seed_runs" / SEED_LABEL,
        {
            "B-BRPC-RRA": "B-BRPC-RRA",
        },
    ),
    (
        ROOT / "plantsim_seed5_bs20_wardpf_tuned" / "seed_runs" / SEED_LABEL,
        {
            "DA": "DA",
        },
    ),
    (
        ROOT / "plantsim_seed5_bs20_bc80_da" / "seed_runs" / SEED_LABEL,
        {
            "BC": "BC(80)",
        },
    ),
]

PLOT_ORDER = ["Truth", "BC(80)", "DA", "B-BRPC", "C-BRPC", "B-BRPC-RRA"]
COLORS = {
    "Truth": "#111111",
    "BC(80)": "#6b7280",
    "DA": "#8b5cf6",
    "B-BRPC": "#2563eb",
    "C-BRPC": "#dc2626",
    "B-BRPC-RRA": "#059669",
}


def _scalar(value) -> float:
    arr = np.asarray(value, dtype=float).reshape(-1)
    return float(arr[0]) if arr.size else float("nan")


def _restart_flags(rec: dict, n: int) -> list[bool]:
    hist = rec.get("restart_hist", None)
    if hist is None:
        hist = [bool(item.get("did_restart", False)) for item in rec.get("others", []) if isinstance(item, dict)]
    flags = [bool(x) for x in list(hist)]
    if len(flags) < n:
        flags.extend([False] * (n - len(flags)))
    return flags[:n]


def _load_mode(mode: int) -> tuple[list[dict], list[int]]:
    rows: list[dict] = []
    truth_written = False
    true_cp_batches: list[int] = []

    for source_dir, method_map in SOURCES:
        pt_path = source_dir / f"plantSim_results_mode{mode}.pt"
        if not pt_path.exists():
            raise FileNotFoundError(pt_path)
        payload = torch.load(pt_path, map_location="cpu", weights_only=False)

        for method_key, label in method_map.items():
            if method_key not in payload:
                raise KeyError(f"{method_key} not in {pt_path}")
            rec = payload[method_key]
            theta = [_scalar(v) for v in rec.get("theta_hist", [])]
            gt_theta = [_scalar(v) for v in rec.get("gt_theta_hist", [])]
            restarts = _restart_flags(rec, len(theta))

            if not truth_written and gt_theta:
                diffs = np.abs(np.diff(np.asarray(gt_theta, dtype=float)))
                true_cp_batches = [int(i + 1) for i, d in enumerate(diffs) if d > 4.0]
                cp_set = set(true_cp_batches)
                for i, value in enumerate(gt_theta):
                    rows.append(
                        {
                            "seed": SEED,
                            "mode": mode,
                            "batch_size": BATCH_SIZE,
                            "batch_idx": i,
                            "obs_start": i * BATCH_SIZE,
                            "series": "Truth",
                            "theta": value,
                            "is_true_cp": int(i in cp_set),
                            "did_restart": 0,
                        }
                    )
                truth_written = True

            true_cp_set = set(true_cp_batches)
            for i, value in enumerate(theta):
                rows.append(
                    {
                        "seed": SEED,
                        "mode": mode,
                        "batch_size": BATCH_SIZE,
                        "batch_idx": i,
                        "obs_start": i * BATCH_SIZE,
                        "series": label,
                        "theta": value,
                        "is_true_cp": int(i in true_cp_set),
                        "did_restart": int(restarts[i]) if i < len(restarts) else 0,
                    }
                )

    return rows, true_cp_batches


def _plot_mode(mode: int) -> None:
    rows, true_cp_batches = _load_mode(mode)
    df = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = OUT_DIR / f"theta_tracking_{SEED_LABEL}_mode{mode}_bs{BATCH_SIZE}.csv"
    wide_path = OUT_DIR / f"theta_tracking_{SEED_LABEL}_mode{mode}_bs{BATCH_SIZE}_wide.csv"
    png_path = OUT_DIR / f"theta_tracking_{SEED_LABEL}_mode{mode}_bs{BATCH_SIZE}.png"

    df.to_csv(csv_path, index=False)
    (
        df.pivot_table(index=["batch_idx", "obs_start"], columns="series", values="theta", aggfunc="first")
        .reset_index()
        .to_csv(wide_path, index=False)
    )

    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    for series in PLOT_ORDER:
        sub = df[df["series"] == series].sort_values("batch_idx")
        if sub.empty:
            continue
        kwargs = {"color": COLORS.get(series), "linewidth": 2.0}
        if series == "Truth":
            kwargs.update({"linestyle": "--", "linewidth": 2.4, "zorder": 5})
        ax.plot(sub["batch_idx"], sub["theta"], label=series, **kwargs)

    for cp in true_cp_batches:
        ax.axvline(cp, color="#111111", alpha=0.14, linewidth=1.1)

    for series in ["B-BRPC", "C-BRPC", "B-BRPC-RRA"]:
        sub = df[(df["series"] == series) & (df["did_restart"] > 0)].sort_values("batch_idx")
        if sub.empty:
            continue
        ax.scatter(
            sub["batch_idx"],
            sub["theta"],
            s=30,
            marker="o",
            facecolors="white",
            edgecolors=COLORS.get(series),
            linewidths=1.3,
            zorder=8,
        )

    ax.set_title(f"PlantSimulation theta tracking ({SEED_LABEL}, mode {mode}, batch size {BATCH_SIZE})")
    ax.set_xlabel("batch index")
    ax.set_ylabel("theta")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(png_path, dpi=250, bbox_inches="tight")
    plt.close(fig)

    print(f"wrote {png_path}")
    print(f"wrote {csv_path}")
    print(f"wrote {wide_path}")


def main() -> None:
    for mode in (0, 1, 2):
        _plot_mode(mode)


if __name__ == "__main__":
    main()
