from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch


ROOT = Path("figs/paper_markov_q_rerun_20260527")
PLANT_IN = ROOT / "plantsim_tracking_seed02_all_modes_bs20"
PLANT_OUT = ROOT / "plantsim_tracking_seed02_all_modes_bs20_tunedDA_pdf"
PLANT_PUB_OUT = ROOT / "plantsim_tracking_seed02_all_modes_bs20_tunedDA_publication"
SYN_RUN = ROOT / "synthetic_tracking_seed0_origDA_runs"
SYN_OUT = ROOT / "synthetic_tracking_seed0_origDA"
SYN_PUB_OUT = ROOT / "synthetic_tracking_seed0_origDA_publication"

SEED = 0
SYN_METHOD_MAP = {
    "BC": "BC(80)",
    "DA": "DA",
    "B-BRPC-E-new-k1e-02": "B-BRPC",
    "C-BRPC-E-new-k3e-02": "C-BRPC",
    "B-BRPC-RRA": "B-BRPC-RRA",
}
PLOT_ORDER = ["Truth", "BC(80)", "DA", "B-BRPC", "C-BRPC", "B-BRPC-RRA"]
COLORS = {
    "Truth": "#111111",
    "BC(80)": "#6b7280",
    "DA": "#8b5cf6",
    "B-BRPC": "#2563eb",
    "C-BRPC": "#dc2626",
    "B-BRPC-RRA": "#059669",
}


plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 12,
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "axes.linewidth": 1.0,
    }
)


def _style_axes(ax) -> None:
    ax.set_xlabel("batch index")
    ax.set_ylabel("theta")
    ax.grid(True, alpha=0.25, linewidth=0.8)
    ax.legend(frameon=False, ncol=3, fontsize=10, handlelength=2.4, columnspacing=1.0)


def _save_figure(fig, png_path: Path, pdf_path: Path) -> None:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(png_path, dpi=900, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {png_path}")
    print(f"wrote {pdf_path}")


def plot_plant_pdfs() -> None:
    PLANT_OUT.mkdir(parents=True, exist_ok=True)
    for mode in (0, 1, 2):
        csv_path = PLANT_IN / f"theta_tracking_seed02_mode{mode}_bs20.csv"
        if not csv_path.exists():
            raise FileNotFoundError(csv_path)
        df = pd.read_csv(csv_path)
        df.to_csv(PLANT_OUT / csv_path.name, index=False)
        PLANT_PUB_OUT.mkdir(parents=True, exist_ok=True)
        df.to_csv(PLANT_PUB_OUT / csv_path.name, index=False)
        wide = PLANT_IN / f"theta_tracking_seed02_mode{mode}_bs20_wide.csv"
        if wide.exists():
            pd.read_csv(wide).to_csv(PLANT_OUT / wide.name, index=False)
            pd.read_csv(wide).to_csv(PLANT_PUB_OUT / wide.name, index=False)

        fig, ax = plt.subplots(figsize=(11.0, 5.2))
        for series in PLOT_ORDER:
            sub = df[df["series"] == series].sort_values("batch_idx")
            if sub.empty:
                continue
            kwargs = {"color": COLORS.get(series), "linewidth": 2.4}
            if series == "Truth":
                kwargs.update({"linestyle": "--", "linewidth": 2.8, "zorder": 5})
            ax.plot(sub["batch_idx"], sub["theta"], label=series, **kwargs)

        cp_batches = sorted(df.loc[df["is_true_cp"] > 0, "batch_idx"].dropna().astype(int).unique())
        for cp in cp_batches:
            ax.axvline(cp, color="#111111", alpha=0.14, linewidth=1.1)

        for series in ["B-BRPC", "C-BRPC", "B-BRPC-RRA"]:
            sub = df[(df["series"] == series) & (df["did_restart"] > 0)].sort_values("batch_idx")
            if sub.empty:
                continue
            ax.scatter(
                sub["batch_idx"],
                sub["theta"],
                s=42,
                marker="o",
                facecolors="white",
                edgecolors=COLORS.get(series),
                linewidths=1.6,
                zorder=8,
            )

        ax.set_title(f"PlantSimulation theta tracking (seed02, mode {mode}, batch size 20)")
        _style_axes(ax)
        _save_figure(
            fig,
            PLANT_OUT / f"theta_tracking_seed02_mode{mode}_bs20.png",
            PLANT_OUT / f"theta_tracking_seed02_mode{mode}_bs20.pdf",
        )
        fig, ax = plt.subplots(figsize=(11.0, 5.2))
        for series in PLOT_ORDER:
            sub = df[df["series"] == series].sort_values("batch_idx")
            if sub.empty:
                continue
            kwargs = {"color": COLORS.get(series), "linewidth": 2.4}
            if series == "Truth":
                kwargs.update({"linestyle": "--", "linewidth": 2.8, "zorder": 5})
            ax.plot(sub["batch_idx"], sub["theta"], label=series, **kwargs)
        for cp in cp_batches:
            ax.axvline(cp, color="#111111", alpha=0.16, linewidth=1.2)
        for series in ["B-BRPC", "C-BRPC", "B-BRPC-RRA"]:
            sub = df[(df["series"] == series) & (df["did_restart"] > 0)].sort_values("batch_idx")
            if sub.empty:
                continue
            ax.scatter(
                sub["batch_idx"],
                sub["theta"],
                s=42,
                marker="o",
                facecolors="white",
                edgecolors=COLORS.get(series),
                linewidths=1.6,
                zorder=8,
            )
        ax.set_title(f"PlantSimulation theta tracking (seed02, mode {mode}, batch size 20)")
        _style_axes(ax)
        _save_figure(
            fig,
            PLANT_PUB_OUT / f"theta_tracking_seed02_mode{mode}_bs20_pub.png",
            PLANT_PUB_OUT / f"theta_tracking_seed02_mode{mode}_bs20_pub.pdf",
        )


def _as_1d(values) -> np.ndarray:
    arr = np.asarray(values, dtype=float).reshape(-1)
    return arr


def _restart_flags(data: dict, n: int) -> list[int]:
    hist = list(data.get("restart_mode_hist", []))
    if hist:
        flags = [0 if str(value) == "none" else 1 for value in hist]
    else:
        flags = [int(bool(item.get("did_restart", False))) for item in data.get("others", []) if isinstance(item, dict)]
    if len(flags) < n:
        flags.extend([0] * (n - len(flags)))
    return flags[:n]


def _cp_batches(data: dict) -> list[int]:
    bs = int(data.get("batch_size", 1))
    return sorted({int(v) // bs for v in data.get("cp_times", [])})


def _load_synthetic_payloads(scenario: str) -> dict[str, dict]:
    manifest = pd.read_csv(SYN_RUN / "summary" / "raw_payload_manifest.csv")
    sub = manifest[(manifest["scenario_family"] == scenario) & (manifest["seed"] == SEED)]
    payloads: dict[str, dict] = {}
    for method in SYN_METHOD_MAP:
        rows = sub[sub["method"] == method]
        if rows.empty:
            raise FileNotFoundError(f"missing {scenario} {method} seed {SEED} in {SYN_RUN}")
        raw_relpath = str(rows.iloc[0]["raw_relpath"])
        payloads[method] = torch.load(SYN_RUN / raw_relpath, map_location="cpu", weights_only=False)
    return payloads


def _synthetic_rows(scenario: str) -> pd.DataFrame:
    payloads = _load_synthetic_payloads(scenario)
    first = next(iter(payloads.values()))
    truth = _as_1d(first["theta_oracle"])
    cp_set = set(_cp_batches(first))
    rows: list[dict] = []
    for i, theta in enumerate(truth):
        rows.append(
            {
                "seed": SEED,
                "scenario": scenario,
                "batch_idx": i,
                "obs_start": i * int(first.get("batch_size", 1)),
                "series": "Truth",
                "theta": float(theta),
                "is_true_cp": int(i in cp_set),
                "did_restart": 0,
            }
        )

    for method, label in SYN_METHOD_MAP.items():
        data = payloads[method]
        theta = _as_1d(data["theta"])
        restarts = _restart_flags(data, len(theta))
        for i, value in enumerate(theta):
            rows.append(
                {
                    "seed": SEED,
                    "scenario": scenario,
                    "batch_idx": i,
                    "obs_start": i * int(data.get("batch_size", 1)),
                    "series": label,
                    "theta": float(value),
                    "is_true_cp": int(i in cp_set),
                    "did_restart": int(restarts[i]) if i < len(restarts) else 0,
                }
            )
    return pd.DataFrame(rows)


def plot_synthetic_tracking() -> None:
    SYN_OUT.mkdir(parents=True, exist_ok=True)
    for scenario in ("sudden", "slope", "mixed"):
        df = _synthetic_rows(scenario)
        csv_path = SYN_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}.csv"
        wide_path = SYN_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}_wide.csv"
        df.to_csv(csv_path, index=False)
        (
            df.pivot_table(index=["batch_idx", "obs_start"], columns="series", values="theta", aggfunc="first")
            .reset_index()
            .to_csv(wide_path, index=False)
        )

        fig, ax = plt.subplots(figsize=(11.0, 5.2))
        for series in PLOT_ORDER:
            sub = df[df["series"] == series].sort_values("batch_idx")
            if sub.empty:
                continue
            kwargs = {"color": COLORS.get(series), "linewidth": 2.4}
            if series == "Truth":
                kwargs.update({"linestyle": "--", "linewidth": 2.8, "zorder": 5})
            ax.plot(sub["batch_idx"], sub["theta"], label=series, **kwargs)

        cp_batches = sorted(df.loc[df["is_true_cp"] > 0, "batch_idx"].dropna().astype(int).unique())
        for cp in cp_batches:
            ax.axvline(cp, color="#111111", alpha=0.14, linewidth=1.1)

        for series in ["B-BRPC", "C-BRPC", "B-BRPC-RRA"]:
            sub = df[(df["series"] == series) & (df["did_restart"] > 0)].sort_values("batch_idx")
            if sub.empty:
                continue
            ax.scatter(
                sub["batch_idx"],
                sub["theta"],
                s=42,
                marker="o",
                facecolors="white",
                edgecolors=COLORS.get(series),
                linewidths=1.6,
                zorder=8,
            )

        ax.set_title(f"Synthetic theta tracking ({scenario}, seed {SEED})")
        _style_axes(ax)
        _save_figure(
            fig,
            SYN_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}.png",
            SYN_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}.pdf",
        )
        print(f"wrote {csv_path}")
        print(f"wrote {wide_path}")

        SYN_PUB_OUT.mkdir(parents=True, exist_ok=True)
        df.to_csv(SYN_PUB_OUT / csv_path.name, index=False)
        pd.read_csv(wide_path).to_csv(SYN_PUB_OUT / wide_path.name, index=False)
        fig, ax = plt.subplots(figsize=(11.0, 5.2))
        for series in PLOT_ORDER:
            sub = df[df["series"] == series].sort_values("batch_idx")
            if sub.empty:
                continue
            kwargs = {"color": COLORS.get(series), "linewidth": 2.4}
            if series == "Truth":
                kwargs.update({"linestyle": "--", "linewidth": 2.8, "zorder": 5})
            ax.plot(sub["batch_idx"], sub["theta"], label=series, **kwargs)
        for cp in cp_batches:
            ax.axvline(cp, color="#111111", alpha=0.16, linewidth=1.2)
        for series in ["B-BRPC", "C-BRPC", "B-BRPC-RRA"]:
            sub = df[(df["series"] == series) & (df["did_restart"] > 0)].sort_values("batch_idx")
            if sub.empty:
                continue
            ax.scatter(
                sub["batch_idx"],
                sub["theta"],
                s=42,
                marker="o",
                facecolors="white",
                edgecolors=COLORS.get(series),
                linewidths=1.6,
                zorder=8,
            )
        ax.set_title(f"Synthetic theta tracking ({scenario}, seed {SEED})")
        _style_axes(ax)
        _save_figure(
            fig,
            SYN_PUB_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}_pub.png",
            SYN_PUB_OUT / f"theta_tracking_seed{SEED:02d}_{scenario}_pub.pdf",
        )


def main() -> None:
    plot_plant_pdfs()
    plot_synthetic_tracking()


if __name__ == "__main__":
    main()
