"""Stage gain of recall along a segment (v4.4 track; workdoc section "v4.4 track"; docs/notes/recall_versions.md).

Input: folders of JSONs written by calib.recall.quick_theta_screen with --track (a v4.4 run; the launcher
figs/recall/logs/s02_v44_run.sh track writes one JSON per job and seed, <condition>__<variant>__s<seed>.json).
Run from the repository root:

    python -m calib.recall.plot_stage_gain --dir figs/recall/s02/v4.4/track --seeds 1020 1021 1022

Writes into --out (default <first dir>/stage): for every (condition, variant) and visit type (rev = revisits, the main
figure; first = first visits, a figure of its own) <condition>__<variant>__<visit>.png (200 dpi) and .pdf; curves.csv
(every n); stages.csv and stages.md (every stage).  Condition = the file-name prefix before the first "__"; variant =
"<kappa>/<s2>" of the run's config.

Definitions.  A record of the stream field "track" is one (segment with candidates, batch n of it); the error of a
source is |estimate - theta*_t| after batch t = tau + n - 1 (a source that does not fire keeps the local estimate, as in
the screen; flat = local).  Retrieval is refreshed at every batch up to the freeze point F (config v44 track_freeze,
the dashed line) and frozen after it (quick_theta_screen.track_segment).
  per seed s, visit type, batch n and source p: MAE_s = mean of the errors of the seed's records (both phases pooled);
    RMSE_s = sqrt(mean of the squared errors) over the same records;
  levels: mean over seeds, band = 95% t interval of the per-seed values (between seeds, not paired; drawn with >= 3
    seeds);
  gains (paired by seed): distance - flat and distance - all of MAE_s and of RMSE_s, mean over seeds, band = 95% t
    interval of the per-seed differences (negative = recall has the smaller error);
  segments at n: the records at n of all seeds and phases (one per segment that lasts at least n batches); the x axis
    stops at the last n with at least --min_share (default 1/3) of the segments at n = 1, and the figure says so;
  stages: early n = 1-3, middle n = 4-8, late n >= 9 (to the end of the segment or N_MAX); per seed MAE and RMSE over
    the seed's records of the stage (pooled over its segments and n), then the mean over seeds with the 95% t interval
    (levels between seeds, differences paired) and the two-sided one-sample t-test p of the differences (p = 1 when
    every seed's difference is 0; no multiplicity adjustment).
Colours (colour-blind-safe reference slots): distance blue, all orange, flat aqua; a gain line takes the colour and
marker of the source it is compared with.  The stage table and curves.csv are the table view of the figures.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from .summarize_v44 import stat

SOURCES = ("distance", "all", "flat")
GAINS = (("distance", "flat"), ("distance", "all"))
VISITS = (("rev", "revisits"), ("first", "first visits"))
STAGES = (("early", 1, 3), ("middle", 4, 8), ("late", 9, None))
MIN_SHARE = 1.0 / 3.0
COLOR = {"distance": "#257de0", "all": "#f47230", "flat": "#00b894"}
MARKER = {"distance": "o", "all": "s", "flat": "^"}
INK, INK2, GRID = "#191919", "#666666", "#e3e3e3"


def _fail(msg: str) -> None:
    raise SystemExit(f"plot_stage_gain: {msg}")


# ------------------------------------------------------------------------------------------------------------- loading
def load(dirs: List[str], seeds_exp: Optional[List[int]], allow_missing: bool) -> Dict[tuple, dict]:
    """{(condition, variant): dict(seeds={seed: [records]}, track=(N_MAX, F), first=path)}; each record gets its phase."""
    groups: Dict[tuple, dict] = {}
    for d in dirs:
        files = sorted(Path(d).glob("*.json"))
        if not files:
            _fail(f"no JSON in {d}")
        for p in files:
            js = json.loads(p.read_text(encoding="utf-8"))
            conf = js.get("config", {})
            v44 = conf.get("v44") or {}
            if js.get("version") != "v4.4 screen" or "grid" in js or "track" not in v44:
                _fail(f"{p}: not a v4.4 screen JSON with --track (one run per file)")
            if any("track" not in st for st in js["streams"]):
                _fail(f"{p}: a stream without track records")
            cond = p.stem.split("__")[0] if "__" in p.stem else "run"
            var = f"{conf.get('kappa')}/{v44.get('s2')}"
            key = (cond, var)
            trk = (int(v44["track"]), int(v44["track_freeze"]))
            g = groups.setdefault(key, dict(seeds={}, track=trk, first=str(p), M=conf.get("particles")))
            if g["track"] != trk or g["M"] != conf.get("particles"):
                _fail(f"{cond} {var}: {p} has track / freeze / particles {trk + (conf.get('particles'),)}, "
                      f"{g['first']} has {g['track'] + (g['M'],)}")
            for st in js["streams"]:
                s = int(st["seed"])
                recs = [dict(r, phase=st["phase"]) for r in st["track"]]
                if s in g["seeds"] and any(r["phase"] == st["phase"] for r in g["seeds"][s]):
                    _fail(f"{cond} {var}: seed {s} phase {st['phase']} twice ({p})")
                g["seeds"].setdefault(s, []).extend(recs)
    found = sorted({s for g in groups.values() for s in g["seeds"]})
    exp = sorted(seeds_exp) if seeds_exp else found
    missing = []
    for (cond, var), g in groups.items():
        miss = [s for s in exp if s not in g["seeds"]]
        if miss:
            missing.append(f"{cond} {var}: seeds {miss}")
        for s in [s for s in g["seeds"] if s not in exp]:
            g["seeds"].pop(s)
    if missing and not allow_missing:
        _fail("missing seeds (or --allow_missing):\n  " + "\n  ".join(missing))
    for g in groups.values():
        g["expected"] = exp
    return groups


# ------------------------------------------------------------------------------------------------------------- metrics
def seed_metrics(recs: List[dict]) -> dict:
    """MAE and RMSE of every source over the records (one seed), and their number."""
    out = dict(n=len(recs))
    for p in SOURCES:
        e = np.array([r[p]["err"] for r in recs], float)
        out[p] = dict(mae=float(e.mean()) if e.size else math.nan,
                      rmse=float(math.sqrt(float((e * e).mean()))) if e.size else math.nan)
    return out


def select(recs: List[dict], visit: str, lo: int, hi: Optional[int]) -> List[dict]:
    return [r for r in recs if r["visit"] == visit and r["n"] >= lo and (hi is None or r["n"] <= hi)]


def summary(g: dict, visit: str, lo: int, hi: Optional[int]) -> dict:
    """Per seed metrics of the records with lo <= n <= hi, then for each metric the level of every source and the gains
    over seeds (stat: mean, t interval, p, seeds)."""
    per = {s: seed_metrics(select(recs, visit, lo, hi)) for s, recs in sorted(g["seeds"].items())}
    per = {s: m for s, m in per.items() if m["n"]}
    out = dict(per=per, n_records=sum(m["n"] for m in per.values()))
    for met in ("mae", "rmse"):
        out[met] = {p: stat({s: m[p][met] for s, m in per.items()}) for p in SOURCES}
        for a, b in GAINS:
            out[met][f"{a}-{b}"] = stat({s: m[a][met] - m[b][met] for s, m in per.items()})
    return out


def curves(g: dict, visit: str, min_share: float = MIN_SHARE) -> dict:
    """Every n = 1..N_MAX: summary of the records at n; count = records at n (segments); cut = the last n with at least
    min_share of the segments at n = 1."""
    nmax = g["track"][0]
    C = {n: summary(g, visit, n, n) for n in range(1, nmax + 1)}
    count = {n: C[n]["n_records"] for n in C}
    c1 = count.get(1, 0)
    cut = max([n for n in C if c1 and count[n] >= min_share * c1] or [0])
    return dict(C=C, count=count, cut=cut, min_share=float(min_share))


# ------------------------------------------------------------------------------------------------------------- figures
def _style(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK, labelsize=8)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def _stage_marks(ax, cut: int, F: int, top: bool) -> None:
    for x in (3.5, 8.5):
        if x < cut:
            ax.axvline(x, color=INK2, linewidth=0.6, linestyle=":")
    if F < cut:
        ax.axvline(F + 0.5, color=INK2, linewidth=0.9, linestyle="--")
    if top:
        tr = ax.get_xaxis_transform()
        for name, lo, hi in STAGES:
            h = cut if hi is None else min(hi, cut)
            if lo <= cut:
                ax.text((lo + h) / 2.0, 1.01, name, transform=tr, ha="center", va="bottom", fontsize=8, color=INK2)


def plot(cond: str, var: str, visit: str, vname: str, g: dict, cv: dict, out: Path) -> List[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cut, F = cv["cut"], g["track"][1]
    ns = list(range(1, cut + 1))
    nseed = len(g["seeds"])
    fig = plt.figure(figsize=(10.0, 8.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[3.0, 3.0, 1.25], hspace=0.42, wspace=0.22)
    axes = {}
    for i, met in enumerate(("mae", "rmse")):
        ax = fig.add_subplot(gs[0, i])
        axes[("lvl", met)] = ax
        for p in SOURCES:
            st = [cv["C"][n][met][p] for n in ns]
            m = np.array([s["mean"] for s in st])
            ax.plot(ns, m, color=COLOR[p], marker=MARKER[p], markersize=4, linewidth=2, label=p)
            if nseed >= 3:
                ax.fill_between(ns, [s["lo"] for s in st], [s["hi"] for s in st], color=COLOR[p], alpha=0.15,
                                linewidth=0)
        ax.set_title(f"{met.upper()} of theta", fontsize=10, color=INK, loc="left", pad=14)
        ax.set_ylabel(f"{met.upper()} (theta units)", fontsize=9, color=INK)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        ax.set_ylim(bottom=0)
        _style(ax)
        _stage_marks(ax, cut, F, True)
        ax2 = fig.add_subplot(gs[1, i], sharex=ax)
        axes[("gain", met)] = ax2
        ax2.axhline(0.0, color=INK2, linewidth=0.8)
        for a, b in GAINS:
            st = [cv["C"][n][met][f"{a}-{b}"] for n in ns]
            ax2.plot(ns, [s["mean"] for s in st], color=COLOR[b], marker=MARKER[b], markersize=4, linewidth=2,
                     label=f"{a} - {b}")
            if nseed >= 3:
                ax2.fill_between(ns, [s["lo"] for s in st], [s["hi"] for s in st], color=COLOR[b], alpha=0.15,
                                 linewidth=0)
        ax2.set_title(f"Gain in {met.upper()} (below 0: recall better)", fontsize=10, color=INK, loc="left")
        ax2.set_ylabel(f"difference of {met.upper()}", fontsize=9, color=INK)
        ax2.legend(frameon=False, fontsize=8, loc="lower right")
        _style(ax2)
        _stage_marks(ax2, cut, F, False)
    axc = fig.add_subplot(gs[2, :])
    cnt = [cv["count"][n] for n in ns]
    axc.bar(ns, cnt, width=0.6, color="#9c9c9c", linewidth=0)
    c1 = cv["count"].get(1, 0)
    axc.axhline(cv["min_share"] * c1, color=INK2, linewidth=0.8, linestyle="--")
    axc.set_ylabel("segments", fontsize=9, color=INK)
    axc.set_xlabel("batch n within the segment", fontsize=9, color=INK)
    _style(axc)
    _stage_marks(axc, cut, F, False)
    nx = cv["count"].get(cut + 1, 0)
    axc.set_title(f"Segments with a record at n (all seeds and phases).  The x axis stops at n = {cut}: after it fewer "
                  f"than {cv['min_share']:.0%} of the {c1} segments remain ({nx} at n = {cut + 1}).\nDashed vertical: "
                  f"retrieval frozen after n = {F}; dotted: stages early 1-3, middle 4-8, late >= 9.", fontsize=8,
                  color=INK2, loc="left")
    for ax in list(axes.values()) + [axc]:
        ax.set_xlim(0.5, cut + 0.5)
        ax.set_xticks(ns)
    band = (f"bands: 95% t interval over {nseed} seeds (levels between seeds, gains paired by seed)" if nseed >= 3
            else f"{nseed} seed(s): no band")
    fig.suptitle(f"{cond} ({var}), {vname}: theta error after batch n of a segment\nseeds {sorted(g['seeds'])}, "
                 f"{g['M']} particles; {band}", fontsize=10, color=INK, x=0.06, ha="left")
    out.mkdir(parents=True, exist_ok=True)
    base = out / f"{cond}__{var.replace('/', '_').replace(':', '')}__{visit}"
    fig.savefig(str(base) + ".png", dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(str(base) + ".pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return [Path(str(base) + ".png"), Path(str(base) + ".pdf")]


# ------------------------------------------------------------------------------------------------------------- tables
def _f4(v) -> str:
    return "-" if v is None or not math.isfinite(v) else f"{v:.4f}"


def _ci(s: dict, nexp: int) -> str:
    x = f"{_f4(s['mean'])} [{_f4(s['lo'])}, {_f4(s['hi'])}]" if math.isfinite(s["lo"]) else _f4(s["mean"])
    return x + (f" ({s['n']}/{nexp} seeds)" if s["n"] < nexp else "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", nargs="+", required=True, help="folders of v4.4 screen JSONs written with --track")
    ap.add_argument("--seeds", type=int, nargs="*", default=None, help="expected seeds (default: every seed found)")
    ap.add_argument("--allow_missing", action="store_true", help="go on when a (condition, variant) lacks a seed")
    ap.add_argument("--min_share", type=float, default=MIN_SHARE,
                    help="the x axis stops at the last n with at least this share of the segments at n = 1")
    ap.add_argument("--out", default=None, help="output folder (default <first dir>/stage)")
    ap.add_argument("--no_plot", action="store_true", help="tables only")
    a = ap.parse_args(argv)
    if not 0.0 < a.min_share <= 1.0:
        _fail(f"--min_share {a.min_share}: in (0, 1]")
    groups = load(a.dir, a.seeds, a.allow_missing)
    out = Path(a.out or Path(a.dir[0]) / "stage")
    out.mkdir(parents=True, exist_ok=True)
    crow, srow, md, figs = [], [], ["# Stage gain of recall (v4.4 track)\n"], []
    md.append("Per seed MAE / RMSE over the seed's records of the stage (both phases, all segments and n of the stage), "
              "then mean over seeds [95% t interval: between seeds for levels, paired by seed for differences]; p = "
              "two-sided one-sample t test of the differences, no multiplicity adjustment.  Error of a source that does "
              "not fire = local.  Stages: early n = 1-3, middle n = 4-8, late n >= 9.\n")
    for (cond, var), g in sorted(groups.items()):
        nexp = len(g["expected"])
        md.append(f"\n## {cond} ({var})\n")
        md.append(f"Seeds {sorted(g['seeds'])} of {g['expected']}; track N_MAX = {g['track'][0]}, retrieval frozen after "
                  f"n = {g['track'][1]}; {g['M']} particles.\n")
        for visit, vname in VISITS:
            if not any(r["visit"] == visit for recs in g["seeds"].values() for r in recs):
                continue
            cv = curves(g, visit, a.min_share)
            for n, C in cv["C"].items():
                for met in ("mae", "rmse"):
                    for qn, s in C[met].items():
                        crow.append(dict(condition=cond, variant=var, visit=visit, n=n, metric=met, quantity=qn,
                                         mean=s["mean"], lo=s["lo"], hi=s["hi"], p=s["p"], n_seeds=s["n"],
                                         n_segments=cv["count"][n], shown=n <= cv["cut"]))
            md.append(f"\n### {cond}: {vname} (figure x axis to n = {cv['cut']}: the last n with at least "
                      f"{a.min_share:.0%} of the {cv['count'].get(1, 0)} segments at n = 1)\n")
            md.append("| stage | n | records | metric | distance | all | flat | distance - flat | p | distance - all | p |")
            md.append("|---|---|---|---|---|---|---|---|---|---|---|")
            for name, lo, hi in STAGES:
                S = summary(g, visit, lo, hi)
                if not S["n_records"]:
                    continue
                for met in ("mae", "rmse"):
                    L = S[met]
                    md.append(f"| {name} | {f'{lo}-{hi}' if hi else f'>= {lo}'} | {S['n_records']} | {met.upper()} | "
                              + " | ".join(_ci(L[p], nexp) for p in SOURCES) + " | "
                              + " | ".join(f"{_ci(L[f'{x}-{y}'], nexp)} | {_f4(L[f'{x}-{y}']['p'])}" for x, y in GAINS)
                              + " |")
                    for qn, s in L.items():
                        srow.append(dict(condition=cond, variant=var, visit=visit, stage=name, n_lo=lo,
                                         n_hi="" if hi is None else hi, metric=met, quantity=qn, mean=s["mean"],
                                         lo=s["lo"], hi=s["hi"], p=s["p"], n_seeds=s["n"], n_records=S["n_records"]))
            if not a.no_plot and cv["cut"] >= 1:
                figs += plot(cond, var, visit, vname, g, cv, out)

    def wcsv(path: Path, rows: List[dict]) -> None:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            for r in rows:
                w.writerow({k: (f"{v:.6f}" if isinstance(v, float) and math.isfinite(v) else "" if isinstance(v, float)
                                else v) for k, v in r.items()})

    if not crow:
        _fail("no records")
    wcsv(out / "curves.csv", crow)
    wcsv(out / "stages.csv", srow)
    (out / "stages.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"plot_stage_gain: {len(groups)} (condition, variant); wrote {out / 'stages.md'}, {out / 'stages.csv'}, "
          f"{out / 'curves.csv'}" + (f" and {len(figs)} figure files" if figs else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
