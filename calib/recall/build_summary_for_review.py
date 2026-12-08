"""Build the self-contained summary for outside readers (figs/recall/SUMMARY_FOR_REVIEW.md).

    python -m calib.recall.build_summary_for_review

The text is calib/recall/summary_for_review.tmpl.md (Chinese prose, technical terms in English).  No number
of a table is typed by hand: a marker ``@@T|<source>|<anchor>|<k>@@`` is replaced by the k-th table (counted
from 0) after the first line of the source file that contains ``<anchor>``; sources are ``s2``
(figs/recall/REPORT_P2S2.md) and ``pilot`` (figs/recall/s02/pilot/summary/pilot_tables.md).  ``@@LEVELS@@`` is
the baseline's level table, computed from figs/recall/s02/step2/summary/s2_agg.csv (mean over the 30 test seeds).
Column names of the pilot tables are shortened (``plain/wide1.5`` -> ``wide`` and so on).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

SOURCES = {"s2": "figs/recall/REPORT_P2S2.md", "pilot": "figs/recall/s02/pilot/summary/pilot_tables.md"}
RENAME = {"plain/PS": "PS", "plain/wide1.5": "wide", "plain/LW3": "local+wide", "plain/e0.45:M3w3": "loc+strict+wide",
          "plain/e0.45:M3p": "loc+strict+pool", "plain/nomatch:M1": "pool M1"}
CELLS = [("oracle", "random"), ("oracle", "reset"), ("wcusum", "random"), ("wcusum", "reset"), ("bocpd", "random"), ("bocpd", "reset")]


def table(lines, anchor: str, k: int, pilot: bool) -> str:
    hits = [i for i, l in enumerate(lines) if anchor in l]
    if not hits:
        raise ValueError(f"anchor not found: {anchor!r}")
    blocks, cur = [], []
    for line in lines[hits[0] + 1:]:
        if line.startswith("|"):
            cur.append(line)
        elif cur:
            blocks.append(cur)
            cur = []
            if len(blocks) > k:
                break
    if cur and len(blocks) <= k:
        blocks.append(cur)
    t = blocks[k]
    head = t[0]
    if pilot:
        for a, b in RENAME.items():
            head = head.replace(a, b)
        head = head.replace("plain/M1 ", "M1 eps1.5 ").replace("plain/e0.45:M1 ", "M1 eps0.45 ")
    return "\n".join([head.replace("plain/", "")] + t[1:])


def levels(agg_csv: Path) -> str:
    a = pd.read_csv(agg_csv)
    a = a[(a.variant == "plain") & (a["head"] == "PS")]

    def g(sub, met, ts, ph):
        return a[(a.subset == sub) & (a.tau_source == ts) & (a.phase == ph)].groupby("seed")[met].first().mean()

    out = ["| tau_source | phase | ls_joint | rmse_f | CRPS | theta error | 90% coverage | predictive sd | rmse_f on rev3 |",
           "|---|---|---|---|---|---|---|---|---|"]
    for ts, ph in CELLS:
        out.append(f"| {ts} | {ph} | {g('all', 'ls_joint', ts, ph):.3f} | {g('all', 'rmse_f', ts, ph):.3f} | "
                   f"{g('all', 'crps', ts, ph):.3f} | {g('all', 'theta_err', ts, ph):.3f} | {g('all', 'cov90', ts, ph):.3f} | "
                   f"{g('all', 'sd_pred', ts, ph):.3f} | {g('rev3', 'rmse_f', ts, ph):.3f} |")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default="calib/recall/summary_for_review.tmpl.md")
    ap.add_argument("--agg", default="figs/recall/s02/step2/summary/s2_agg.csv")
    ap.add_argument("--out", default="figs/recall/SUMMARY_FOR_REVIEW.md")
    a = ap.parse_args(argv)
    text = {k: Path(v).read_text(encoding="utf-8").split("\n") for k, v in SOURCES.items()}
    s = Path(a.template).read_text(encoding="utf-8").replace("@@LEVELS@@", levels(Path(a.agg)))
    s, n = re.subn(r"@@T\|(\w+)\|(.+?)\|(\d+)@@", lambda m: table(text[m.group(1)], m.group(2), int(m.group(3)), m.group(1) == "pilot"), s)
    if "@@" in s:
        raise ValueError("unresolved marker in the template")
    Path(a.out).write_text(s, encoding="utf-8", newline="\n")
    print(f"{n} tables -> {a.out} ({len(s.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
