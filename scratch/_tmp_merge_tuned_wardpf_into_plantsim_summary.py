from __future__ import annotations

from pathlib import Path

import pandas as pd


MAIN = Path("figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20")
TUNED = Path("figs/paper_markov_q_rerun_20260527/plantsim_seed5_bs20_wardpf_tuned")
BACKUP = MAIN / "legacy_DA_before_wardpf_tuned_replacement"


def replace_da(filename: str) -> None:
    main_path = MAIN / filename
    tuned_path = TUNED / filename
    df_main = pd.read_csv(main_path)
    df_tuned = pd.read_csv(tuned_path)

    BACKUP.mkdir(parents=True, exist_ok=True)
    df_main[df_main["method"] == "DA"].to_csv(BACKUP / filename, index=False)

    df_out = pd.concat(
        [df_main[df_main["method"] != "DA"], df_tuned[df_tuned["method"] == "DA"]],
        ignore_index=True,
    )
    sort_cols = [c for c in ["mode", "batch_size", "method", "seed"] if c in df_out.columns]
    df_out = df_out.sort_values(sort_cols, kind="stable").reset_index(drop=True)
    try:
        df_out.to_csv(main_path, index=False)
        print(f"updated {main_path}")
    except PermissionError:
        alt_path = main_path.with_name(main_path.stem + "_tuned_DA.csv")
        df_out.to_csv(alt_path, index=False)
        print(f"{main_path} is locked; wrote {alt_path}")


def main() -> None:
    for filename in (
        "plant_method_mode_seed_summary.csv",
        "plant_method_mode_summary.csv",
        "plant_method_mode_summary_mean_std.csv",
    ):
        replace_da(filename)
    print(f"legacy DA rows backed up under {BACKUP}")


if __name__ == "__main__":
    main()
