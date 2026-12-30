"""Tables beside the gate, from the records alone: where the error of SR2 and of the present filter sits (first visits, returns), what missed changes cost, and what SR2 learned.
Usage: python sr_more.py"""
import glob
import math

import numpy as np

OUT = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/sr_out"


def load(cell, rows):
    return [np.load(f) for f in sorted(glob.glob(f"{OUT}/{cell}_{rows}_4310[0-5].npz"))]


def rm(z, arm, m):
    return math.sqrt(((z[f"{arm}_mean"] - z["theta"]) ** 2)[m].mean())


def gm(x):
    return math.exp(np.mean(np.log(x)))


t = np.arange(150)
later, lag = t >= 10, t % 10
print("Where the error sits: RMSE of theta, mean over streams, on FIRST (first visits after the opening one) and RET (return visits), by the batch's place: batches 1-2 / 3-10")
for rows in (20, 4):
    for cell in ("E", "N2", "F", "B"):
        zs = load(cell, rows)
        if not zs:
            continue
        arms = [a for a in ("sr2", "sr0", "sr1", "pf") if any(f"{a}_mean" in z for z in zs)]
        out = []
        for a in arms:
            za = [z for z in zs if f"{a}_mean" in z]
            f1 = np.mean([rm(z, a, later & ~z["ret"] & (lag < 2)) for z in za])
            f2 = np.mean([rm(z, a, later & ~z["ret"] & (lag >= 2)) for z in za])
            r = [(rm(z, a, z["ret"] & (lag < 2)), rm(z, a, z["ret"] & (lag >= 2))) for z in za if z["ret"].any()]
            out.append(f"{a} FIRST {f1:.3f}/{f2:.3f}" + (f" RET {np.mean([x[0] for x in r]):.3f}/{np.mean([x[1] for x in r]):.3f}" if r else ""))
        print(f"   {cell:3s} {rows:2d} rows: " + ";  ".join(out))
        if "pf" in arms:
            zs = [z for z in zs if "pf_mean" in z]
            line = f"        sr2 / pf, geometric mean over streams: FIRST {gm([rm(z, 'sr2', later & ~z['ret']) / rm(z, 'pf', later & ~z['ret']) for z in zs]):.3f}"
            if zs[0]["ret"].any():
                line += f", RET {gm([rm(z, 'sr2', z['ret']) / rm(z, 'pf', z['ret']) for z in zs]):.3f}"
            print(line + f";  pf's recorded changes {[int(z['pf_changes']) for z in zs]} (14 true)")

print("\nMissed changes (online, the best history of the time did not begin a visit at a true change) and what they cost: SR2's RMSE on the batches of visits whose start it missed, against the others")
for rows in (20, 4):
    for cell in ("E", "N0.5", "N1", "N2", "F", "B", "M"):
        zs = load(cell, rows)
        if not zs:
            continue
        miss, hit, n, total = [], [], 0, 0
        for z in zs:
            ch = z["sr2_change"]
            se = ((z["sr2_mean"] - z["theta"]) ** 2).mean(1)
            for i in range(1, 15):
                total += 1
                if ch[10 * i]:
                    hit.append(se[10 * i:10 * i + 10])
                else:
                    n += 1
                    miss.append(se[10 * i:10 * i + 10])
        false = sum(int((z["sr2_change"] & (t % 10 != 0)).sum()) for z in zs)
        print(f"   {cell:4s} {rows:2d} rows: missed {n} of {total}, false changes {false};  RMSE on visits whose start was missed {math.sqrt(np.mean(miss)) if miss else float('nan'):.3f}, on the others {math.sqrt(np.mean(hit)):.3f}")

print("\nWhat SR2 learned by the last batch (mean over streams): sigma (true 0.2), omega (true 0 but in B: 0.2), tau_d; and at return visits the mean weight of the fresh prior, P(exact), blur t")
for rows in (20, 4):
    for cell in ("E", "N0.5", "N1", "N2", "B", "M"):
        zs = load(cell, rows)
        if not zs:
            continue
        d = np.array([z["sr2_diag"] for z in zs])                                                    # [streams, T, 6]
        ret = np.array([z["ret"] for z in zs])
        named = d[:, :, 4] + d[:, :, 5] > 0                                                           # the best history took the visit for a return
        print(f"   {cell:4s} {rows:2d} rows: sigma {d[:, -1, 0].mean():.3f}, omega {d[:, -1, 1].mean():.3f}, tau_d {d[:, -1, 2].mean():.3f};  of the batches of return visits, taken for a return "
              f"{(named & ret).sum() / max(ret.sum(), 1):.2f};  there: fresh {d[:, :, 3][named & ret].mean():.2f}, P(exact) {d[:, :, 4][named & ret].mean():.2f}, t {np.sqrt(d[:, :, 5][named & ret]).mean():.3f};  "
              f"batches of first visits taken for a return {(named & ~ret).sum() / max((~ret).sum(), 1):.3f}")
