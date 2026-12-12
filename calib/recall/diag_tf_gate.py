"""Gated cell: the states in which the local learner holds only its prior, and theta_err on them.

    python -m calib.recall.diag_tf_gate --dir figs/recall/s02/v3/tf_H --out figs/recall/s02/v3/summary [--workers 4]

``--dir``: a fused-theta cell of design H with the gated local learner (method names with "-Gate", runner profile
``p2tfH``).  With the gate a batch whose inputs do not reach all four quarters of [0, 1] does not reweight the theta
particles of the local learner (ParticleFilter._x_gate_skip in calib/pf.py).  A state (the learners after batch s) is
"prior-only" when no batch from the last restart of the local learner up to s has passed the gate (the batch of the
restart is the first batch of the new learner; the stream starts with a new learner): the baseline's theta particles
are then still the prior sample.  Only the streams with tau source oracle or wcusum are read: there the local learner
is one expert.  With bocpd it is a mixture of experts that started at different batches, and "prior-only" is not a
property of the whole state.

theta_err, head names and intervals as in calib.recall.summarize_tf (theta_err from summarize_tf.rows): the row of
batch t holds the state after batch t - 1, its filtered estimate against theta* of batch t - 1, so the row belongs
to the prior-only states when the state after batch t - 1 is one.  Subset rev3 by the batch of the row, as there.
Writes ``tf_gate_prior.md``: the share of prior-only states and the part of the baseline's summed theta_err that
comes from them (all, rev3); theta_err of PS, tfflat, tf, tfflat:M1, tf:M1 and paired differences on the prior-only
states, on the other states and on all states.  Mean [95% t interval] over the seeds, per seed the mean over its
streams (phase mode x tau source).
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from calib.recall.summarize_tf import HEADS, ci, code_version, rows

LEVELS = ["PS", "tfflat", "tf", "tfflat:M1", "tf:M1"]
PAIRS = [("tf:M1", "PS"), ("tf:M1", "tfflat:M1"), ("tf", "PS"), ("tf", "tfflat")]
PARTS = ["prior-only states", "other states", "all states"]


def gate_skip(x, lo: float, hi: float) -> bool:
    """The rule of ParticleFilter._x_gate_skip for the inputs x of one batch: True when they do not reach all four
    quarters of [lo, hi] (the batch then leaves the theta particles as they are)."""
    q = np.clip(np.floor(4.0 * (np.asarray(x, float).reshape(-1) - lo) / (hi - lo)), 0, 3)
    return len(np.unique(q)) < 4


def prior_only(skip, taus) -> np.ndarray:
    """out[s]: no batch from the last restart at or before s up to s passes the gate (skip[b]: batch b does not pass;
    taus: the batches at which the local learner restarts; batch 0 starts the first learner)."""
    out, seen, taus = np.zeros(len(skip), bool), False, {0} | {int(t) for t in taus}
    for s in range(len(skip)):
        seen = (seen and s not in taus) or not skip[s]
        out[s] = not seen
    return out


def one(arg) -> dict:
    raw_path, meta_path = arg
    from calib.recall.local import X_RANGE
    from calib.recall.multiregime import MRConfig, make_stream
    meta = json.loads(Path(meta_path).read_text())
    j = meta["job"]
    st = make_stream(j["seed"], MRConfig(K=j["K"], rho_s=j["rho_s"], phase_mode=j["phase"], design=j["design"], n_segments=j["n_segments"],
                                         drift=float(j.get("drift", 0.0)), **({"batch_size": int(j["sbs"])} if j.get("sbs") else {}),
                                         **({"recur": float(j["recur"])} if j.get("recur") is not None else {}),
                                         lam=float(j["lam"]) if j.get("lam") is not None else 1.0))       # as the runner builds it
    T = int(meta["T"])
    po = prior_only([gate_skip(b["x"], *X_RANGE) for b in st.batches[:T]], meta["detected_taus"])
    df = rows(raw_path)
    df = df.assign(head=df["head"].map(HEADS))
    df = df[df["head"].isin(LEVELS)]
    ps = df[df["head"] == "PS"]
    t = ps.t.to_numpy()
    if not (np.array_equal(t, np.arange(1, T)) and np.allclose(ps.theta_star.to_numpy(), [b["th"] for b in st.batches[1:T]], rtol=0, atol=1e-12)):
        raise ValueError(f"{raw_path}: the rows of the baseline are not the batches 1 .. T - 1 of the stream rebuilt from the meta file")
    df = df[df.theta_err.notna()]                        # the scored states; the row of batch t holds the state after batch t - 1
    df = df.assign(po=po[df.t.to_numpy() - 1], rev3=((df.revisit == 1) & (df.n_true >= 2) & (df.n_true <= 4)).to_numpy())
    out = []
    for sub, d in (("all", df), ("rev3", df[df.rev3])):
        b = d[d["head"] == "PS"]
        out.append(dict(kind="share", sub=sub, head="PS", part="", v=float(b.po.mean()) if len(b) else np.nan))
        out.append(dict(kind="part", sub=sub, head="PS", part="", v=float(b.theta_err[b.po].sum() / b.theta_err.sum()) if len(b) else np.nan))
    for h, d in df.groupby("head"):
        e, p = d.theta_err.to_numpy(), d.po.to_numpy()
        for part, k in zip(PARTS, (p, ~p, np.ones(len(p), bool))):
            out.append(dict(kind="err", sub="all", head=h, part=part, v=float(e[k].mean()) if k.any() else np.nan))
    # the marking against the baseline's own estimate (theta_hat of the row of batch s + 1 = its estimate after batch
    # s, for every state that writes a row): it does not move from one prior-only state to the next of the same learner
    th, s = ps.theta_hat.to_numpy(), t - 1
    same = po[s][1:] & po[s][:-1] & ~np.isin(s[1:], meta["detected_taus"])
    chk = dict(n=int(po[s].sum()), sum=float(th[po[s]].sum()), pairs=int(same.sum()), still=int((th[1:] == th[:-1])[same].sum()))
    return dict(seed=int(j["seed"]), ts=str(j["tau_source"]), rows=out, chk=chk)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="gated cell (with raw/ and meta/)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    from calib.recall.local import GATE, THETA_RANGE
    d = Path(a.dir)
    try:
        keys = json.loads((d / "profile.json").read_text()).get("job_keys") or []
    except Exception:
        keys = []
    keys = keys or [f.name[:-len(".csv.gz")] for f in sorted((d / "raw").glob("*.csv.gz")) if ".tmp." not in f.name]
    miss = [k for k in keys if not ((d / "raw" / f"{k}.csv.gz").exists() and (d / "meta" / f"{k}.json").exists())]
    if miss or not keys:                                 # as summarize_tf.load: no table from a part of a run
        raise SystemExit(f"{d}: {len(miss)} of the {len(keys)} jobs have no raw or no meta file" + (f", e.g. {', '.join(miss[:3])}" if miss else ""))
    jobs, seeds = [], []
    for k in keys:
        j = json.loads((d / "meta" / f"{k}.json").read_text())["job"]
        if not str(j["local"]).endswith(GATE) or j.get("design") != "H" or j.get("env"):
            raise SystemExit(f"{d}: job {k} is not a design H stream with a gated local learner ({j['local']})")
        if j["tau_source"] in ("oracle", "wcusum"):
            jobs.append((str(d / "raw" / f"{k}.csv.gz"), str(d / "meta" / f"{k}.json"))); seeds.append(int(j["seed"]))
    n = pd.Series(seeds, dtype=int).value_counts()
    if n.nunique() != 1:
        raise SystemExit(f"{d}: the seeds do not all have the same number of oracle / wcusum streams ({len(jobs)} streams, {len(n)} seeds)")
    with ProcessPoolExecutor(max(1, min(a.workers, len(jobs)))) as ex:
        R = list(ex.map(one, jobs))
    A = pd.DataFrame([dict(r, seed=x["seed"]) for x in R for r in x["rows"]])

    def ser(kind, head, sub="all", part=""):
        x = A[(A.kind == kind) & (A["head"] == head) & (A["sub"] == sub) & (A.part == part)]
        return x.groupby("seed").v.mean().sort_index()
    c = {k: sum(x["chk"][k] for x in R) for k in ("n", "sum", "pairs", "still")}
    out = [f"Gated cell {d.as_posix()}: prior-only states of the local learner.  A state (after batch s) is prior-only when no batch from the last restart "
           "of the local learner up to s has passed the gate (inputs in all four quarters of [0, 1]): the baseline's theta particles are still the prior "
           "sample.  theta_err = |E[theta | batches up to s] - theta*_s| of the state after batch s, as in the fused-theta tables; subset rev3 = the "
           "states after 1 to 3 batches of a true revisit segment.  Mean [95% t interval] over seeds, per seed the mean over its streams.",
           f"Streams: {len(R)} (tau source " + ", ".join(f"{t}: {sum(x['ts'] == t for x in R)}" for t in ("oracle", "wcusum")) + f"; bocpd is not read), "
           f"seeds: {len(n)}.  Code version (profile.json): {code_version(str(d))}",
           f"Check of the marking: the baseline's theta_hat has mean {c['sum'] / max(c['n'], 1):.4f} over the {c['n']} prior-only states that write a row "
           f"(prior mean {sum(THETA_RANGE) / 2:g}) and is the same number in {c['still']} of the {c['pairs']} pairs of consecutive prior-only states of one learner.", "",
           "| | all | rev3 |", "|---|---|---|",
           "| share of prior-only states | " + " | ".join(ci(ser("share", "PS", s), False) for s in ("all", "rev3")) + " |",
           "| part of the baseline's summed theta_err that comes from them | " + " | ".join(ci(ser("part", "PS", s), False) for s in ("all", "rev3")) + " |", "",
           "## theta_err, subset all", "", "| | " + " | ".join(PARTS) + " |", "|---|" + "---|" * len(PARTS)]
    for h in LEVELS:
        out.append(f"| {h} (level) | " + " | ".join(ci(ser("err", h, part=p), False) for p in PARTS) + " |")
    for p, q in PAIRS:
        out.append(f"| {p} - {q} | " + " | ".join(ci(ser("err", p, part=x) - ser("err", q, part=x)) for x in PARTS) + " |")
    od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
    (od / "tf_gate_prior.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
