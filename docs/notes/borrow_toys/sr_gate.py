"""Tables of the standing-rows toy from the records of sr_run.py, and the gate of method3_gate.md.
Usage: python sr_gate.py [first_seed last_seed]"""
import glob
import math
import sys

import numpy as np
from scipy.stats import t as student

OUT = "/private/tmp/claude-501/s/202570774666/scratchpad/borrow/sr_out"
LO, HI = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (43100, 43189)
CELLS = ("E", "N0.5", "N1", "N2", "F", "M", "B")
ARMS = ("sr2", "sr0", "sr1", "side", "pf")


def load(cell, rows):
    out = []
    for f in sorted(glob.glob(f"{OUT}/{cell}_{rows}_*.npz")):
        if LO <= int(f.split("_")[-1].split(".")[0]) <= HI:
            out.append(np.load(f))
    return out


def rmse(z, arm, mask=None):
    se = (z[f"{arm}_mean"] - z["theta"]) ** 2
    return math.sqrt(se.mean() if mask is None else se[mask].mean())


def ratio(zs, a, b, which):
    """(geometric mean, low, high, streams below 1, streams) of rmse(a) / rmse(b) on the batches `which`."""
    d = []
    for z in zs:
        if f"{a}_mean" not in z or f"{b}_mean" not in z:
            continue
        m = None if which == "ALL" else z["ret"] if which == "RET" else z["msk"]
        if m is not None and not m.any():
            continue
        d.append(math.log(rmse(z, a, m) / rmse(z, b, m)))
    if not d:
        return None
    d = np.array(d)
    half = student.ppf(0.975, len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
    return math.exp(d.mean()), math.exp(d.mean() - half), math.exp(d.mean() + half), int((d < 0).sum()), len(d)


def show(r):
    return "      -      " if r is None else f"{r[0]:.3f} [{r[1]:.3f}, {r[2]:.3f}] {r[3]}/{r[4]}"


def recognition(z, arm):
    """(false changes, missed changes, returns named right at their first batch, returns) of an arm: online, by the best history of the time."""
    ch, on, names = z[f"{arm}_change"], z[f"{arm}_online"], z["names"]
    true = np.arange(len(ch)) % 10 == 0
    false, missed = int((ch & ~true).sum()), int((~ch & true)[10:].sum())
    right = total = 0
    for i in range(1, 15):
        prev = [j for j in range(i) if names[j] == names[i]]
        if prev:
            total += 1
            right += int(on[10 * i] == np.bincount(on[10 * prev[-1]:10 * prev[-1] + 10]).argmax() and ch[10 * i])
    return false, missed, right, total


def main():
    gate = {}
    for rows in (20, 4):
        print(f"\n=================== {rows} rows a batch ===================")
        for cell in CELLS:
            zs = load(cell, rows)
            if not zs:
                continue
            arms = [a for a in ARMS if any(f"{a}_mean" in z for z in zs)]
            has = {a: [z for z in zs if f"{a}_mean" in z] for a in arms}
            print(f"\n{cell}, {len(zs)} streams" + (f" (pf on {len(has['pf'])})" if "pf" in has and len(has["pf"]) < len(zs) else "") + ".  RMSE of theta, mean over streams, ALL / RET" + (" / MSK" if cell == "M" else "") + ":  " +
                  "  ".join(f"{a} {np.mean([rmse(z, a) for z in has[a]]):.3f}/{np.mean([rmse(z, a, z['ret']) for z in has[a] if z['ret'].any()] or [float('nan')]):.3f}" +
                            (f"/{np.mean([rmse(z, a, z['msk']) for z in has[a]]):.3f}" if cell == "M" else "") for a in arms))
            for a, b in (("sr2", "sr0"), ("sr2", "sr1"), ("sr2", "pf"), ("side", "sr2"), ("sr1", "sr0"), ("sr0", "pf"), ("side", "pf")):
                rs = {w: ratio(zs, a, b, w) for w in ("ALL", "RET", "MSK")}
                if rs["ALL"] is None:
                    continue
                print(f"   {a:4s}/{b:4s}  ALL {show(rs['ALL'])}   RET {show(rs['RET'])}" + (f"   MSK {show(rs['MSK'])}" if cell == "M" else ""))
                gate[cell, rows, a, b] = rs
            rec = {a: np.array([recognition(z, a) for z in zs]).sum(0) for a in ("sr2", "sr0", "sr1", "side") if f"{a}_change" in zs[0]}
            print("   online, summed over streams (false changes, missed changes, returns named right at once / returns): " + "; ".join(f"{a} {v[0]}, {v[1]}, {v[2]}/{v[3]}" for a, v in rec.items()))
            d = np.array([z["sr2_diag"][-1] for z in zs])
            print(f"   sr2 at the last batch, mean over streams: sigma {d[:, 0].mean():.3f}, omega {d[:, 1].mean():.3f}, tau_d {d[:, 2].mean():.3f};  seconds a run: " +
                  ", ".join(f"{a} {np.mean([float(z[f'{a}_seconds']) for z in has[a]]):.0f}" for a in arms))

    def g(cell, rows, a, b, which):
        r = gate.get((cell, rows, a, b), {}).get(which)
        return None if r is None else r[0]

    print("\n=================== the gate ===================")
    lines = [("G1 E RET sr2/sr0 <= 0.50 (20 rows)", g("E", 20, "sr2", "sr0", "RET"), 0.50), ("G1 E RET sr2/sr0 <= 0.70 (4 rows)", g("E", 4, "sr2", "sr0", "RET"), 0.70)]
    for cell, a20, a4 in (("N0.5", 0.70, 0.80), ("N1", 0.85, 0.90), ("N2", 1.00, 1.00)):
        lines += [(f"G2 {cell} RET sr2/sr0 <= {a20:.2f} (20 rows)", g(cell, 20, "sr2", "sr0", "RET"), a20), (f"G2 {cell} RET sr2/sr0 <= {a4:.2f} (4 rows)", g(cell, 4, "sr2", "sr0", "RET"), a4)]
    lines.append(("G2 N2 RET sr2/sr1 <= 0.90 (20 rows)", g("N2", 20, "sr2", "sr1", "RET"), 0.90))
    for cell in ("E", "N0.5", "N1", "N2", "F", "B", "M"):
        for rows in (20, 4):
            lim = 1.05 if cell == "M" else 1.03
            lines.append((f"G3 {cell} ALL sr2/sr0 <= {lim:.2f} ({rows} rows)", g(cell, rows, "sr2", "sr0", "ALL"), lim))
    lines += [("G3 M MSK sr2/sr0 <= 1.15 (20 rows)", g("M", 20, "sr2", "sr0", "MSK"), 1.15), ("G3 M MSK sr2/sr0 <= 1.15 (4 rows)", g("M", 4, "sr2", "sr0", "MSK"), 1.15),
              ("G4 E RET sr2/sr1 <= 1.50 (20 rows)", g("E", 20, "sr2", "sr1", "RET"), 1.50), ("G4 E ALL sr2/sr1 <= 1.15 (20 rows)", g("E", 20, "sr2", "sr1", "ALL"), 1.15),
              ("G5 B ALL sr2/sr1 <= 0.90", g("B", 20, "sr2", "sr1", "ALL"), 0.90), ("G5 B RET sr2/sr0 <= 0.60", g("B", 20, "sr2", "sr0", "RET"), 0.60),
              ("G6 E ALL sr2/pf <= 0.80 (20 rows)", g("E", 20, "sr2", "pf", "ALL"), 0.80), ("G6 E ALL sr2/pf <= 0.90 (4 rows)", g("E", 4, "sr2", "pf", "ALL"), 0.90),
              ("G6 F ALL sr2/pf <= 1.10 (20 rows)", g("F", 20, "sr2", "pf", "ALL"), 1.10), ("G6 F ALL sr2/pf <= 1.25 (4 rows)", g("F", 4, "sr2", "pf", "ALL"), 1.25)]
    for name, value, limit in lines:
        print(f"   {name:42s} {'not run' if value is None else f'{value:.3f}  ' + ('pass' if value <= limit else 'FAIL')}")


if __name__ == "__main__":
    main()
