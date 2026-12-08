"""Compare two output folders of calib.run_recall_multiregime job by job (same job keys).

    python -m calib.recall.compare_runs figs/recall/pilot figs/recall/speed_check/fast_noshare

Prints, per job: whether the per-forecast rows line up, whether the restart times are identical,
the largest absolute difference over all per-batch scores, and old/new timings.
"""
import glob, json, os, sys
import numpy as np, pandas as pd
A, B = sys.argv[1], sys.argv[2]
cols = ["ls_joint", "ls_point", "crps", "rmse_y", "rmse_f", "theta_hat", "pi_rec", "qmax", "Qsize", "recall_on"]
rows = []
for fb in sorted(glob.glob(os.path.join(B, "raw", "*.csv.gz"))):
    key = os.path.basename(fb)[:-7]
    fa = os.path.join(A, "raw", key + ".csv.gz")
    if not os.path.exists(fa):
        continue
    a = pd.read_csv(fa); b = pd.read_csv(fb)
    ma = json.load(open(os.path.join(A, "meta", key + ".json"))); mb = json.load(open(os.path.join(B, "meta", key + ".json")))
    same_shape = a.shape == b.shape and (a[["t", "method"]].values == b[["t", "method"]].values).all()
    d = {}
    if same_shape:
        for c in [c for c in cols if c in a.columns and c in b.columns]:
            x, y = a[c].to_numpy(float), b[c].to_numpy(float)
            ok = np.isfinite(x) | np.isfinite(y)
            d[c] = float(np.nanmax(np.abs(x[ok] - y[ok]))) if ok.any() and (np.isfinite(x) == np.isfinite(y)).all() else (0.0 if not ok.any() else float("inf"))
    rows.append(dict(key=key.replace("_K10_rho0.25", "").replace("_d0", ""), same_rows=same_shape,
                     same_taus=ma["detected_taus"] == mb["detected_taus"], maxdiff=max(d.values()) if d else float("nan"),
                     argmax=max(d, key=d.get) if d else "", wall_old=round(ma["wall"]), wall_new=round(mb["wall"]),
                     local_old=round(ma["timing"]["local"]), local_new=round(mb["timing"]["local"]),
                     heads_old=round(ma["timing"]["heads"]), heads_new=round(mb["timing"]["heads"]),
                     rss=round(mb.get("peak_rss_mb", float("nan"))), fits=mb.get("fast_fit", {}).get("calls"), fb=mb.get("fast_fit", {}).get("fallbacks")))
r = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
print(r.to_string(index=False))
print("jobs", len(r), "| all rows identical layout:", bool(r.same_rows.all()), "| all restart times identical:", bool(r.same_taus.all()), "| worst abs diff:", r.maxdiff.max())
print("wall sum old", r.wall_old.sum(), "new", r.wall_new.sum(), "| local old", r.local_old.sum(), "new", r.local_new.sum(), "| heads old", r.heads_old.sum(), "new", r.heads_new.sum())
