"""The present filter (`mix learned`) on cell B at 20 rows, random rows only: added to the records that sr_run.py wrote (exploratory, no gate; see method3_gate.md).
Usage: python sr_pfB.py seed [seed ...]"""
import sys

import numpy as np

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import sr_run as RUN                                      # noqa: E402
import sr_streams as S                                    # noqa: E402

for seed in map(int, sys.argv[1:]):
    w = S.World(seed)
    m, sec, ch = RUN.present(w, "B", 20)
    f = f"{RUN.OUT}/B_20_{seed}.npz"
    z = dict(np.load(f))
    z.update(pf_mean=m, pf_seconds=sec, pf_changes=ch)
    np.savez(f, **z)
    e, er = np.sqrt(((m - z["theta"]) ** 2).mean()), np.sqrt(((m - z["theta"]) ** 2)[z["ret"]].mean())
    print(f"B rows 20 seed {seed}: pf ALL/RET {e:.3f}/{er:.3f} ({sec:.0f} s, {ch} changes recorded); sr2 {np.sqrt(((z['sr2_mean'] - z['theta']) ** 2).mean()):.3f}", flush=True)
