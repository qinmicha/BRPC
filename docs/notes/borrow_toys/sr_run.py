"""Runs the arms of the standing-rows toy on the cells of one or more seeds and writes one record a (seed, cell, rows).  The gate is in method3_gate.md.

Arms on a cell: sr2, sr0 and sr1 with the main number of standing rows (4 of 20, 2 of 4), sr2 with the side number (2 of 20, 1 of 4), and, where asked (cells E and F), the present filter
`mix learned` of the repository on random rows only.
Usage: python sr_run.py first_seed seeds cells(comma) rows(comma) [pf] [noside]"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import sr_filter as F                                     # noqa: E402
import sr_streams as S                                    # noqa: E402

OUT = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/sr_out"
MAIN, SIDE = {20: 4, 4: 2}, {20: 2, 4: 1}


def present(w: S.World, cell: str, rows: int) -> tuple:
    from tools.recall_noise import filters as N
    from tools.recall_several import streams as S5
    from tools.recall_several.filters import Settings
    r = N.run(N.Several(w.stream(cell, rows), Settings(), 0), "mix", "learned", S5.NOISE ** 2)
    return r.mean, r.seconds, int(r.changes)


def main(first: int, seeds: int, cells: list, rows_list: list, pf: bool, side: bool) -> None:
    os.makedirs(OUT, exist_ok=True)
    for seed in range(first, first + seeds):
        t0 = time.process_time()
        w = S.World(seed)
        print(f"seed {seed}: world built in {time.process_time() - t0:.0f} s", flush=True)
        for cell in cells:
            t0 = time.process_time()
            w.regimes(cell)
            built = time.process_time() - t0
            for rows in rows_list:
                if cell == "B" and rows != 20:
                    continue
                rec, line = {}, []
                for arm, version, P in (("sr2", "sr2", MAIN[rows]), ("sr0", "sr0", MAIN[rows]), ("sr1", "sr1", MAIN[rows]), ("side", "sr2", SIDE[rows])):
                    if arm == "side" and not side:
                        continue
                    d = w.data(cell, rows, P)
                    r = F.run(d, version, seed)
                    rec.update({f"{arm}_mean": r["mean"], f"{arm}_online": r["online"], f"{arm}_change": r["change"], f"{arm}_labels": r["labels"], f"{arm}_diag": r["diag"],
                                f"{arm}_seconds": r["seconds"], f"{arm}_samples": r["samples"]})
                    e = np.sqrt(((r["mean"] - d["theta"]) ** 2).mean())
                    er = np.sqrt(((r["mean"] - d["theta"]) ** 2)[d["ret"]].mean()) if d["ret"].any() else float("nan")
                    line.append(f"{arm} {e:.3f}/{er:.3f} ({r['seconds']:.0f} s, {int(r['change'][1:].sum())} ch)")
                if pf and cell in ("E", "F", "N2"):
                    m, sec, ch = present(w, cell, rows)
                    rec.update(pf_mean=m, pf_seconds=sec, pf_changes=ch)
                    e = np.sqrt(((m - d["theta"]) ** 2).mean())
                    er = np.sqrt(((m - d["theta"]) ** 2)[d["ret"]].mean()) if d["ret"].any() else float("nan")
                    line.append(f"pf {e:.3f}/{er:.3f} ({sec:.0f} s)")
                np.savez(f"{OUT}/{cell}_{rows}_{seed}.npz", theta=d["theta"], ret=d["ret"], msk=d["msk"], names=np.array(d["names"]), built=built, **rec)
                print(f"   {cell:4s} rows {rows:2d} (regimes drawn in {built:.0f} s): ALL/RET " + "; ".join(line), flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(int(a[1]), int(a[2]), a[3].split(","), [int(x) for x in a[4].split(",")], "pf" in a[5:], "noside" not in a[5:])
