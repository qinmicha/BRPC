"""Checks of the exploratory studies v5.13 and v5.14 (tools/recall_explore; specifications docs/notes/v513_spec.md, v514_spec.md).  Run
from the repository root:

    python -m tools.recall_explore.test_recall_explore [t_equivalence ...]

Development seeds only; the study seeds 2300-2302 and 2400-2499 appear only in run lists and refusals, never in a filter run.
t_equivalence rebuilds two saved v5.8 runs (figs/recall/s08/v5.8, skipped where they are not there).  BRPC_EXPLORE_SMOKE13 and
BRPC_EXPLORE_SMOKE14 = folders of the launchers' development runs add t_smoke (every measure by loops over the raw records)."""
from __future__ import annotations

import copy
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from calib.recall import dim_borrow as B
from calib.recall import dim_real as R
from calib.recall import dim_screen as D
from calib.recall import summarize_v56 as S6
from calib.recall import summarize_v58 as S8

from . import common as M
from . import core as C
from . import gen_v513 as G3
from . import gen_v514 as G4
from . import run as RUN
from . import summarize_v513 as Z3
from . import summarize_v514 as Z4

SAVED = C.ROOT / "figs/recall/s08/v5.8"
L13, L14 = C.ROOT / "figs/recall/logs/s13_v513_run.sh", C.ROOT / "figs/recall/logs/s14_v514_run.sh"
L11 = C.ROOT / "figs/recall/logs/s11_v511_run.sh"
SMALL = 48                                       # particles of the checks that do not depend on their number
nan = float("nan")


def ok(what: str, cond, detail: str = "") -> None:
    print(("ok    " if cond else "FAIL  ") + what + (f"  [{detail}]" if detail and not cond else ""), flush=True)
    if not cond:
        raise SystemExit(1)


def refused(f, words: str) -> bool:
    try:
        with redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return words in str(e)
    return False


# ------------------------------------------------------------------------------------------------ equivalence
def t_equivalence():
    """Bank on a rebuilt v5.8 run = the saved record, bit for bit; the veto composed here = summarize_v58's own."""
    for arm, b in (("R4", 4), ("R20", 20)):
        p = SAVED / f"{arm}_s1080_k400.json"
        if not p.is_file():
            print(f"SKIP  {p} is not here (figs/ is not in the repository)")
            continue
        rec = json.loads(p.read_text(encoding="utf-8"))
        st = R.make_real_stream("plant1-replay", 1080, batch=b, row_split="both", split_id=400, response="real")
        bank = C.Bank(st.batches, [(s["tau"], s["len"]) for s in st.segments], 1080, D.stream_number(st.label, 1080, "real", ""))
        res, cal, Q = rec["borrow"]["res"][S8.V], rec["borrow"]["calib"]["res"][S8.V], rec["queries"]
        ents, i, bad = [], 0, []
        got = dict(n=[], flat=[], err=[], fired=[], lam=[], cf=[], co=[])
        low = lambda v: float(v.min()) if v.size else None
        for s in st.segments:
            for n in range(1, min(6, s["len"]) + 1) if ents else ():
                q, t = bank.query(s["tau"], n, ents, {"o": (0.45, 0.25), "r": (0.45, 0.02)}), s["tau"] + n - 1
                same = bank.reg[np.array(ents)] == bank.reg[t]
                o, r, f = q["rules"]["o"], q["rules"]["r"], q["loc"]
                same_num = {
                    "t": t == Q["t"][i], "distances": (low(q["D2"][same]), low(q["D2"][~same])) == (Q["d2_same_min"][i], Q["d2_diff_min"][i]),
                    "windows": (o["same"], o["win"] - o["same"], o["k"], len(q["D2"])) == (Q["n_same_in"][i], Q["n_diff_in"][i], Q["k"][i],
                                                                                         Q["n_cand"][i]),
                    "estimates": [float(x["est"][0]) for x in (f, o["run"], r["run"])] == [res[k]["est"][i][0] for k in ("flat", "original",
                                                                                                                      "wflat:0.02")],
                    "errors": [bank.err(x["est"], t) for x in (f, o["run"], r["run"])] == [res[k]["mae"][i] for k in ("flat", "original",
                                                                                                                   "wflat:0.02")],
                    "evidence": o["lam"] == res["mix:log:0"]["lam"][i],
                    "posteriors": [bank.law(x, t) for x in (f, o["run"])] == [{k: cal[c][k][i] for k in B.CALIB_KEYS} for c in ("flat", "original")]}
                bad += [f"query {i} {k}" for k, v in same_num.items() if not v]
                for k, v in zip(got, (n, bank.err(f["est"], t), bank.err(o["run"]["est"], t), o["fired"], o["lam"], bank.law(f, t),
                                      bank.law(o["run"], t))):
                    got[k].append(v)
                i += 1
            if s is not st.segments[-1]:
                ents += bank.close(s["tau"], s["tau"] + s["len"] - 1)
        ok(f"{arm} (seed 1080, split 400): distances, windows, estimates (flat, original, wflat:0.02), errors, evidence and saved "
           f"posteriors of all {i} queries = the v5.8 record, bit for bit", not bad and i == len(Q["t"]), "; ".join(bad[:4]))
        c = lambda k: {x: np.array([v[x] for v in got[k]], float) for x in B.CALIB_KEYS}
        z, w = M.compose(got["n"], got["flat"], got["err"], got["fired"], got["lam"], c("cf"), c("co")), S8.read_plant(rec)
        ok(f"{arm}: the veto composed here (borrow, error, posterior) = summarize_v58.read_plant's",
           (z.borrow == w.borrow).all() and (z.err[M.VETO] == w.err[S8.VETO]).all() and int(z.H.sum()) == int(w.H.sum()) > 0
           and all((z.cal[M.VETO][k] == w.cal[S8.VETO][k]).all() for k in B.CALIB_KEYS), f"{int(z.borrow.sum())} borrows")


def as_stream(batches, segs, label, seed):
    """A dim_screen stream of the given batches: segs = (first batch, length, regime)."""
    out, seen, sg = [], set(), []
    for k, (t, n, reg) in enumerate(segs):
        sg.append(dict(reg=reg, s0=0, len=n, tau=t, revisit=reg in seen))
        seen.add(reg)
        out += [dict(x, seg=k, reg=reg, n_in_seg=j + 1) for j, x in enumerate(batches[t:t + n])]
    return SimpleNamespace(seed=seed, fam=C.context().prob, batches=out, segments=sg, label=label, info={}, th_info={})


def screen(st, eps, extra=""):
    """dim_screen's own record of the stream with the v5.8 rules at another eps."""
    S = dict(C.context().S, eps=eps)
    return D.screen_stream(st, S, M=SMALL, horizon=6, s2_modes=("floor",), cov_modes=("none",), seed=st.seed, phase="real",
                           sid_extra=extra, sources=("flat",), borrow=B.Borrow(["flat", "original", "wflat:0.02", "mix:log:0"], calib=True))


def t_shapes():
    """The studies' own streams through dim_screen.screen_stream = Bank: v5.14's main stream; a v5.13 comparison as a stream of two
    segments, at every eps of the schedule (the evidence of each selection)."""
    lab4, lab3 = "v514[EXPLORATORY]", "v513[EXPLORATORY]"
    rec = G4.record(999, SMALL, [("discrepancy", 17.5, 3, 4, "down"), ("none", 12.5, 1, 10, "up")])
    q, bad, n = rec["queries"], [], 0
    xs, e = G4.draw(999)
    for arm, mid, gap, b, o in (("discrepancy", 17.5, 3, 4, "down"), ("none", 12.5, 1, 10, "up")):
        bs = G4.stream(xs, e, *G4.levels(mid, gap, o), b, G4.ARMS[arm])
        st = as_stream(bs, [(0, 12, 0), (12, 12, 1), (24, 6, 0)], lab4, 999)
        r = screen(st, 0.45)
        res, cal = r["borrow"]["res"][S8.V], r["borrow"]["calib"]["res"][S8.V]
        idx = [i for i in range(len(q["n"])) if (q["arm"][i], q["mid"][i], q["b"][i], q["stream"][i]) == (arm, mid, b, "main")]
        if r["sid"] != rec["sid"] or len(idx) != len(r["queries"]["t"]) or r["queries"]["visit"] != [q["visit"][i] for i in idx]:
            bad.append("layout")
        for j, i in enumerate(idx):
            x = [q["original_est"][i], q["flat_est"][i], q["reference_est"][i], q["lam"][i], q["original_err"][i], q["d2_diff_min"][i],
                 rec["calib"]["original"]["q975"][i], q["k"][i], q["fired"][i]]
            y = [res["original"]["est"][j][0], res["flat"]["est"][j][0], res["wflat:0.02"]["est"][j][0], res["mix:log:0"]["lam"][j],
                 res["original"]["mae"][j], r["queries"]["d2_diff_min"][j], cal["original"]["q975"][j], r["queries"]["k"][j],
                 res["original"]["fired"][j]]
            bad += [] if x == y else [f"{arm} query {j}"]
            n += 1
    ok(f"v5.14: the main stream through dim_screen.screen_stream gives the generator's {n} queries bit for bit", not bad and n == 24,
       "; ".join(bad[:3]))
    seed, j = 999, 3
    rw = G3.rows(seed, j)
    rec = G3.record(seed, j, SMALL, sizes=(4,), rw={l: rw[l] for l in (0, 1)})
    q, bad, n = rec["queries"], [], 0
    hist, query, _ = G3.batches(rw, 4)
    for l in (0, 1):                             # the query of 5 min sits at positions 12-14: a two-segment stream's
        st = as_stream(hist[l] + [query[12 + i] for i in range(3)], [(0, 12, l), (12, 3, 0)], lab3, seed)
        for eps in sorted({G3.eps_of(r, 4, 7, m) for r in G3.RULE_EPS for m in (1, 2, 3)}):
            r = screen(st, eps, f"r{j}")
            res = r["borrow"]["res"][S8.V]
            for i in range(len(q["n"])):
                if (q["config"][i], q["query"][i], q["hist"][i]) != ("K7of12", 5, C.LEVELS[l]):
                    continue
                k = q["n"][i] - 1
                for name, v in rec["rules"].items():
                    if v["eps"][i] == eps:
                        n += 1
                        x = [v["est"][i], v["lam"][i], v["fired"][i], v["k"][i], q["flat_est"][i], min(rec["d2"][i])]
                        y = [res["original"]["est"][k][0], res["mix:log:0"]["lam"][k], res["original"]["fired"][k], r["queries"]["k"][k],
                             res["flat"]["est"][k][0], np.fmin(*(nan if r["queries"][c][k] is None else r["queries"][c][k]
                                                                 for c in ("d2_same_min", "d2_diff_min")))]
                        bad += [] if x == y else [f"{name} hist {C.LEVELS[l]} n {k + 1}"]
        if r["sid"] != rec["sid"]:
            bad.append("stream number")
    ok(f"v5.13: K7of12 = dim_screen.screen_stream on the stream (twelve-batch history, query) with eps = the rule's: {n} selections "
       "(estimate, evidence, firing, windows, flat, smallest distance) bit for bit", not bad and n == 2 * 3 * 3, "; ".join(bad[:3]) + f" {n}")


# ------------------------------------------------------------------------------------------------ v5.13 generator
def t_rows():
    """Rows: disjoint blocks, nesting, the near-repeats' rows and responses, the duplicate."""
    d1, d0, bad = R.plant_frame(1), R.plant_frame(0), []
    m1, m0 = d1["CustomerLbd_min"].to_numpy(), d0["CustomerLbd_min"].to_numpy()
    eligible = {lv: {i for i in range(1200) if m1[i] == lv and 0.5 <= lv - m0[i] <= 2.0} for lv in (10, 15)}
    ok("eligible near-repeat rows: 24 at 10 min and 22 at 15 min (mode-0 theta 0.5-2 min lower at the same t)",
       [len(v) for v in eligible.values()] == [24, 22])
    for s in (997, 998, 999):
        for j in range(4):
            rw = G3.rows(s, j)
            seen = []
            for l, r in rw.items():
                lv, h, q = C.LEVELS[l], r["hist"], r["query"]
                near = [] if r["near"] is None else r["near"].tolist()
                a = h.ravel().tolist() + q.ravel().tolist() + near
                seen += a
                bad += [k for k, v in dict(shape=h.shape == (6, 20) and q.shape == (3, 20) and len(near) == (20 if lv in (10, 15) else 0),
                                           level=set(m1[a]) == {float(lv)}, disjoint=len(set(a)) == len(a), duplicate=179 not in a,
                                           near=set(near) <= eligible.get(lv, set()),
                                           history=not set(h.ravel().tolist()) & eligible.get(lv, set())).items() if not v]
            if len(set(seen)) != len(seen):
                bad.append("a row in two levels")
    ok("12 redraws: per level 6 x 20 history and 3 x 20 query rows of that level, disjoint, the duplicate (t = 180) out; the "
       "near-repeat's 20 rows among the eligible ones, no eligible row in a history", not bad, str(bad[:4]))
    ok("redraws differ, the same (seed, redraw) repeats", (G3.rows(999, 0)[0]["hist"] == G3.rows(999, 0)[0]["hist"]).all()
       and not (G3.rows(999, 0)[0]["hist"] == G3.rows(999, 1)[0]["hist"]).all()
       and not (G3.rows(999, 0)[0]["hist"] == G3.rows(998, 0)[0]["hist"]).all())
    rw, d = G3.rows(999, 0), G3.data()
    H = {b: G3.batches(rw, b) for b in (4, 10, 20)}
    bad = []
    for l, r in rw.items():
        for i in range(6):
            blk = r["hist"][i].tolist()
            rows = {b: H[b][0][l][i]["rows"] for b in H}
            bad += [] if (rows[4], rows[10], rows[20]) == (blk[:4], blk[:10], blk) else ["history nesting"]
            bad += [] if H[4][0][l][6 + i]["rows"] == blk[10:14] and H[10][0][l][6 + i]["rows"] == blk[10:] else ["unused ten rows"]
        for i in range(3):
            blk, t = r["query"][i].tolist(), 12 + 3 * l + i
            bad += [] if all(H[b][1][t]["rows"] == blk[:b] for b in H) else ["query nesting"]
        bad += [] if [len(H[b][0][l]) for b in H] == [12, 12, 6] else ["number of history batches"]
        for b in H:
            for x in H[b][0][l] + [H[b][1][12 + 3 * l]]:
                bad += [] if (x["y"] == d["y"][x["rows"]]).all() and (x["x"] == d["x"][x["rows"]]).all() and x["reg"] == l else ["arrays"]
    ok("batches nested: b = 4 in 10 in 20 (first rows of the block); the twelve-batch history = the six batches, then six from the "
       "unused ten rows of the same blocks (positions 10-13, 10-19); none at b = 20; measured responses", not bad, str(bad[:4]))
    emu, bad = R.emulator(), []
    for b in H:
        for (t, x), lv in zip(sorted(H[b][2].items()), (10, 15)):
            i = np.array(x["rows"])
            bad += [k for k, v in dict(
                rows=x["rows"] == rw[C.LEVELS.index(lv)]["near"][:b].tolist() and t == 30 + (lv == 15),
                inputs=(d0[list(R.X_COLS)].to_numpy()[i] == d1[list(R.X_COLS)].to_numpy()[i]).all() and (x["x"] == d["x"][i]).all(),
                responses=(x["y"] == emu.y_s(d0["NetRevenue"].to_numpy(float))[i]).all() and (x["y"] != d["y"][i]).all(),
                theta=abs(emu.theta_mu + emu.theta_sd * x["th"][0] - m0[i].mean()) < 1e-9 and 0.5 <= lv - m0[i].mean() <= 2.0,
                level=x["reg"] == C.LEVELS.index(lv)).items() if not v]
    ok("near-repeats: the reserved rows, mode 1's inputs, mode 0's responses and batch-mean theta (0.5-2 min below the level)", not bad,
       str(bad[:4]))


def row(rec, **kw):
    q = rec["queries"]
    return [i for i in range(len(q["n"])) if all(q[k][i] == v for k, v in kw.items())]


def vals(rec, i):
    return [rec["queries"][c][i] for c in ("dmin", "flat_est", "flat_err")] + [rec["d2"][i]] + [
        rec["rules"][r][c][i] for r in rec["rules"] for c in G3.RCOLS]


def t_isolation():
    """History isolation: a comparison reads its own history and nothing of another level."""
    d, rw = G3.data(), G3.rows(999, 2)
    base = G3.record(999, 2, SMALL, sizes=(4,))
    d2 = dict(d, y=d["y"].copy())
    d2["y"][rw[2]["hist"].ravel()] += 0.7        # the 15-min history's responses only
    new = G3.record(999, 2, SMALL, d=d2, sizes=(4,))
    q = base["queries"]
    other = [i for i in range(len(q["n"])) if q["hist"][i] != 15]
    mine = [i for i in range(len(q["n"])) if q["hist"][i] == 15]
    ok(f"another 15-min history: the {len(other)} comparisons against other histories unchanged bit for bit (15-min queries against 10 and "
       f"20 min too), the {len(mine)} against it changed", all(vals(base, i) == vals(new, i) for i in other)
       and len(row(base, query=15, hist=10)) == 9 and all(base["d2"][i] != new["d2"][i] for i in mine))
    ok("... and no flat number changed anywhere", q["flat_est"] == new["queries"]["flat_est"])
    d3 = dict(d, y=d["y"].copy())
    d3["y"][rw[2]["query"].ravel()] += 0.7       # the 15-min queries only
    new = G3.record(999, 2, SMALL, d=d3, sizes=(4,))
    keep = [i for i in range(len(q["n"])) if q["query"][i] != 15 or q["kind"][i] == "near"]
    ok("other 15-min query rows: every other query (and the near-repeats) unchanged",
       all(vals(base, i) == vals(new, i) for i in keep) and all(base["d2"][i] != new["d2"][i] for i in row(base, query=15, kind="exact")))
    d4 = dict(d, y0=d["y0"] + 0.7)
    new = G3.record(999, 2, SMALL, d=d4, sizes=(4,))
    ok("other mode-0 responses: only the near-repeats change", all((vals(base, i) == vals(new, i)) == (q["kind"][i] != "near")
                                                                   for i in range(len(q["n"]))))


def t_windows():
    """K = 1 against 7 on the identical history."""
    calls, keep = [], C.Bank.query

    def spy(self, tau, n, ents, rules, loc=None, cache=None):
        out = keep(self, tau, n, ents, rules, loc, cache)
        calls.append((id(self), len(self.pf.smo), tau, n, tuple(ents), self))
        return out
    C.Bank.query = spy
    try:
        rec = G3.record(998, 1, SMALL, sizes=(4, 20))
    finally:
        C.Bank.query = keep
    q = rec["queries"]
    one, seven, six = (row(rec, config=c, b=4) for c in ("K1of12", "K7of12", "K1"))
    lab = lambda i: [q[c][i] for c in ("kind", "hist", "query", "n")]
    ok("K1of12 and K7of12: the same comparisons, candidates the first entrance / all seven, the same Bank (one smoothing), K1's own "
       "six-batch smoothing", sorted(map(lab, one)) == sorted(map(lab, seven)) == sorted(map(lab, six))
       and [c[4] for c in calls if c[1] == 12][::2] == [(0,)] * len(one) and [c[4] for c in calls if c[1] == 12][1::2] == [tuple(range(7))] * len(seven)
       and all(a[0] == b[0] and a[2:4] == b[2:4] for a, b in zip([c for c in calls if c[1] == 12][::2], [c for c in calls if c[1] == 12][1::2]))
       and all(c[4] == (0,) for c in calls if c[1] == 6) and len(calls) == len(q["n"]))
    key = {tuple(lab(i)): i for i in seven}
    k6 = {tuple(lab(i)): i for i in six}
    ok("the first entrance's distance is the same number in K1, K1of12 and (first of seven) K7of12; the eps of the schedule is that of "
       "K = 1, 1, 7", all(rec["d2"][i] == [rec["d2"][key[tuple(lab(i))]][0]] == rec["d2"][k6[tuple(lab(i))]] for i in one)
       and all(rec["rules"]["schedule"]["eps"][i] == C.SCHEDULE[4, 1][q["n"][i] - 1] for i in one + six)
       and all(rec["rules"]["schedule"]["eps"][i] == C.SCHEDULE[4, 7][q["n"][i] - 1] for i in seven))
    hist, query, _ = G3.batches(G3.rows(998, 1), 4)
    n = 0
    for l in range(6):
        t = 12 + 3 * l
        bank = C.Bank(hist[l] + [None] * (t - 12) + [query[t]], [(0, 12), (t, 1)], 998, rec["sid"], SMALL)
        ents = bank.close(0, 11)
        d = np.sqrt(bank.dist2(ents, t, 1))
        eps = float(np.sort(d)[:2].mean())       # only the nearest window is within eps
        a, b = bank.query(t, 1, ents, {"x": (eps, 0.25)})["rules"]["x"], bank.query(t, 1, [ents[int(d.argmin())]], {"x": (eps, 0.25)})["rules"]["x"]
        n += (a["k"], b["k"]) == (1, 1) and (a["run"]["est"] == b["run"]["est"]).all() and a["lam"] == b["lam"] > 0
    ok("one window within eps: that window alone and all seven as candidates give the same estimate and evidence (6 levels)", n == 6, str(n))
    ok("b = 20: K1 only (no seven-window history there)", {q["config"][i] for i in row(rec, b=20)} == {"K1"})


def t_pairing():
    """Conditions share inputs, noise and random numbers."""
    rec = G3.record(999, 0, SMALL, sizes=(4, 10))
    q, by = rec["queries"], {}
    for i in range(len(q["n"])):
        by.setdefault((q["b"][i], q["kind"][i] == "near", q["query"][i], q["n"][i]), set()).add(q["flat_est"][i])
    ok("v5.13: one flat estimate per (b, query), whatever the history and the configuration", all(len(v) == 1 for v in by.values()))
    hist, query, near = G3.batches(G3.rows(999, 0), 4)
    cur = [query.get(i, near.get(i)) for i in range(32)]
    runs = [C.Bank(hist[l][:H] + cur[H:], [(0, H), (12, 3)], 999, rec["sid"], SMALL) for l, H in ((0, 12), (3, 6))]
    est = [float(b.flat(12, n)["est"][0]) for b in runs for n in (1, 2, 3)]
    want = [q["flat_est"][row(rec, b=4, query=5, n=n, kind="exact")[0]] for n in (1, 2, 3)] * 2
    ok("... which is what a bank with any history computes itself", est == want)
    xs, e = G4.draw(999)
    f, bad = R.emulator(), []
    ref = None
    for m in G4.MIDS:
        for g in G4.GAPS:
            for o in G4.ORDERS:
                a, bb = G4.levels(m, g, o)
                S = {(b, amp): G4.stream(xs, e, a, bb, b, amp) for b in G4.SIZES for amp in (0.0, 0.025)}
                for (b, amp), bs in S.items():
                    th = [a] * 12 + [bb] * 12 + [a] * 6
                    if len(bs) != 30 or any(x["reg"] != (12 <= j < 24) for j, x in enumerate(bs)):
                        bad.append("layout")
                    for j, x in enumerate(bs):
                        pos = np.arange(20 * j, 20 * j + b)
                        r = x["y"] - f.y_sim(xs[pos], [f.theta_s(th[j])])[0] - amp * float(R.h57(th[j]))
                        if not ((x["x"] == xs[pos]).all() and np.allclose(r, 0.10 * e[pos], rtol=0, atol=1e-6) and abs(x["th"][0] - f.theta_s(th[j])) < 1e-12):
                            bad.append((m, g, o, b, j))
                    if amp:
                        dy = np.concatenate([x["y"] - z["y"] for x, z in zip(bs, S[b, 0.0])])
                        want = np.repeat([0.025 * (v / 20) * min(max((v - 12) / 3, 0), 1) for v in th], b)
                        bad += [] if np.allclose(dy, want, atol=1e-12) else ["discrepancy"]
    ok("v5.14: every midpoint, gap, order, b and arm has the same inputs and noise at a position (b nested), y = y_sim(theta*) + 0.10 e, "
       "the discrepancy arm exactly 0.025 h(theta*) more", not bad, str(bad[:3]))
    x = G4.inputs()
    p = np.random.default_rng([514, 999, 0]).permutation(1192)
    ok("... inputs: 600 different ones of the 1,192 distinct combinations of mode 1, another permutation and noise per seed",
       x.shape == (1192, 5) and len({tuple(v) for v in xs}) == 600 and (xs == R.emulator().x_s(x[p[:600]])).all()
       and not (G4.draw(998)[0] == xs).all() and not (G4.draw(998)[1] == e).any())
    ok("... a stream of more than the 1,192 combinations stops the generator (60 batches of 20)",
       refused(lambda: G4.draw(999, 60), "there are 1192") and len(G4.draw(999, 59)[0]) == 1180)
    c = [("none", 22.5, 2, 4, "up")]
    rec = G4.record(999, SMALL, c)
    q, cal = rec["queries"], rec["calib"]
    bs = G4.stream(xs, e, *G4.levels(22.5, 2, "up"), 4, 0.0)
    bank = C.Bank(bs[:12] + [None] * 12 + bs[24:], [(0, 12), (24, 6)], 999, rec["sid"], SMALL)
    ents, bad = bank.close(0, 11), []
    for i in [i for i in range(len(q["n"])) if q["stream"][i] == "control"]:
        z = bank.query(24, q["n"][i], ents, G4.RULES)
        o, r = z["rules"]["original"], z["rules"]["reference"]
        t = 23 + q["n"][i]
        if [float(z["loc"]["est"][0]), float(o["run"]["est"][0]), float(r["run"]["est"][0]), o["lam"], bank.law(o["run"], t)] != [
                q["flat_est"][i], q["original_est"][i], q["reference_est"][i], q["lam"][i], {k: cal["original"][k][i] for k in B.CALIB_KEYS}]:
            bad.append(q["n"][i])
    ok("... the control = a stream in which B never happened (positions 12-23 empty, B never smoothed), bit for bit; its flat is the main "
       "stream's", not bad and [q["flat_est"][i] for i in range(12) if i >= 6 and q["stream"][i] == "main"]
       == [q["flat_est"][i + 1] for i in range(12) if i >= 6 and q["stream"][i] == "main"])
    other = G4.record(999, SMALL, [("none", 22.5, 2, 4, "down"), c[0]])["queries"]
    ok("... a condition's numbers do not depend on which others run", [v[18:] for v in (other["original_est"], other["lam"])]
       == [q["original_est"], q["lam"]] and len({C.sid_of("v514", 999), rec["sid"]}) == 1)


def t_schedule():
    text = (C.ROOT / "docs/notes/eps_batch_derivation.md").read_text(encoding="utf-8").split("## 6.")[1]
    rows = re.findall(r"^\| (\d+) \| ([123]) \| ([17]) \| \*\*(0\.\d+)\*\* \|", text, re.M)
    note = {(int(b), int(k), int(n)): float(e) for b, n, k, e in rows}
    ok("the schedule = the specification's line and section 6 of the derivation note, at every (b, K, n)", C.spec_schedule() == C.SCHEDULE
       and all(note[b, k, n + 1] == v for (b, k), e in C.SCHEDULE.items() for n, v in enumerate(e)) and len(C.SCHEDULE) == 5)
    ok("eps of the rules: 0.20 and 0.45 everywhere, the schedule by b, K and n", G3.eps_of("0.20", 4, 7, 2) == 0.2 and G3.eps_of("0.45", 20, 1, 3)
       == 0.45 and [G3.eps_of("schedule", 4, 7, n) for n in (1, 2, 3)] == [0.22, 0.26, 0.27] and C.precheck() is None)


# ------------------------------------------------------------------------------------------------ readings
def t_readings():
    """Every reading at its limits."""
    e = 5e-10
    for what, v, met in (("at", 1.02, True), ("within the tolerance", 1.02 + e, True), ("above", 1.02 + 1e-6, False), ("nan", nan, False)):
        X = fake3(ratio=v)
        ok(f"v5.13 reading 1, ratio {what} 1.02: {'met' if met else 'not met'}", Z3.readings(X)["operational"]["b4 K1"]["0.20"][0]["met"] is met)
    for ref, g, met in ((0.09, 0.06, True), (0.09, 0.06 - e, True), (0.09, 0.06 - 1e-6, False), (-0.05, 0.0, True), (-0.05, -e, True),
                        (-0.05, -1e-6, False), (0.0, 0.0, True), (0.09, nan, False), (nan, 0.05, False)):
        V = Z3.readings(fake3(gain=g, ref=ref))["operational"]["b10 K7of12"]["schedule + veto"]
        ok(f"v5.13 reading 2, reference gain {ref}, gain {g}: {'met' if met else 'not met'}", V[1]["met"] is met and V[0]["met"])
    for m, a, want in ((0.10, 0.05, (True, True)), (0.10 + e, 0.05 + e, (True, True)), (0.10 + 1e-6, 0.05 + 1e-6, (False, False))):
        t = Z3.readings(fake3(missed=m, admitted=a))["targets"]["b20 K1"]["0.45"]["2"]
        ok(f"v5.13 targets, missed {m}, admitted {a}: {want}", (t["missed"], t["admitted"]) == want)
    V = Z3.readings(fake3(ratio=1.03))
    ok("the 20-25 pair in words: almost exclusively from 90 % of the admissions on", "almost exclusively" in Z3.close_text(dict(close=840, admitted=867))
       and "partly" in Z3.close_text(dict(close=80, admitted=100)))
    ok("v5.13: no verdict on the readings and no adoption, no list of cells that meet both; the caveat counts the admissions at eps 0.45, those "
       "of the pair 20-25 min and the 5-min share of its gain", V["verdict"] == "exploratory: nothing is adopted and no verdict is drawn"
       and set(V) == {"verdict", "targets", "operational", "caveat"} and len(V["operational"]) == 7
       and V["caveat"] == dict(comparisons=7 * 8 * 60, admitted=7 * (2 * 9 + 6 * 1), close=7 * 2 * 9,
                               five_min_share={k: V["caveat"]["five_min_share"]["b4 K1"] for k in Z3.KEYS})
       and abs(V["caveat"]["five_min_share"]["b4 K1"] - 0.6) < 1e-12)
    for r, g, lim, loss, want in ((1.02, 0.06, 0.06, 0.02, "123"), (1.02 + e, 0.06 - e, 0.06, 0.02 + e, "123"), (1.02 + 1e-6, 0.06, 0.06, 0.02, "23"),
                                  (1.0, 0.06 - 1e-6, 0.06, 0.02, "13"), (1.0, 0.06, 0.06, 0.02 + 1e-6, "12"), (1.0, 0.0, 0.0, -0.1, "123"),
                                  (1.0, -1e-6, 0.0, 0.0, "13"), (nan, nan, 0.0, nan, "")):
        c = Z4.conditions("x", r, g, lim, loss)
        ok(f"v5.14 readings, ratio {r}, gain {g} (limit {lim}), coverage loss {loss}: met {want or 'none'}",
           "".join(v["reading"] for v in c if v["met"]) == want)
    Y = {Z4.skey(*x): dict(holds={"1": k % 2 == 0, "2": True, "3": k not in (0, 2, 3)}, cov=dict(
        loss=dict(mean=0.0 if k < 30 else 0.01), **{c: dict(both=0.9 + 0.002 * k) for c in ("flat", "original", "veto")}))
        for k, x in enumerate(Z4.SETTINGS)}
    w = Z4.weak_reading3(Y)
    ok("v5.14, how little reading 3 decides: settings where it fails, where it alone fails, the exact zero losses, the coverages; the sentence "
       "changes if it decides many", (w["fails"], w["decides"], w["one_and_two"], w["no_loss"]) == (3, 2, 18, 30)
       and abs(w["coverage"]["veto"]["high"] - 0.97) < 1e-12 and "rarely binds" in Z4.reading3_text(w) and "alone decides 2 " in Z4.reading3_text(w)
       and "more settings than expected" in Z4.reading3_text(dict(w, decides=4)))
    rng = np.random.default_rng(1)
    bad = []
    for k in range(200):
        d = np.round(rng.random(int(rng.integers(5, 60))), 2 if k % 2 else 6)
        lo, hi, g = Z3.eps_lo(d), Z3.eps_hi(d), np.unique(np.concatenate([d, d - 1e-9, d + 1e-9]))
        miss, adm = np.array([(d > x).mean() for x in g]), np.array([(d <= x).mean() for x in g])
        bad += [] if lo == g[miss <= 0.1 + 1e-12].min() and (adm[g < hi] <= 0.05 + 1e-12).all() and (adm[g >= hi] > 0.05).all() else [k]
    ok("feasible eps: lo = the smallest eps missing <= 10 %, hi = the bound below which <= 5 % are admitted (200 random samples, ties)", not bad,
       str(bad[:3]))


def fake3(ratio=1.0, gain=0.1, ref=0.1, missed=0.0, admitted=0.0) -> dict:
    """The measures the v5.13 readings read, ratio on eps 0.20 alone, gain on every cell but eps 0.45 (= ref)."""
    out = {}
    for b, c in Z3.CONF:
        out[f"b{b} {c}"] = dict(
            mae={x: dict(first=dict(ratio=ratio if x == "0.20" else 1.0), exact=dict(gain=dict(mean=ref if x == "0.45" else gain))) for x in Z3.CELLS},
            rates={x: {str(n): dict(missed=dict(mean=missed), admitted=dict(mean=admitted)) for n in Z3.NS} for x in Z3.CELLS},
            where={"0.45": {Z3.pname(p): {"queries": 60, "no veto": dict(used=9 if p in Z3.CLOSE else 1)} for p in Z3.PAIRS}},
            level_mae={"0.45": {str(v): dict(exact=dict(gain=dict(mean=g))) for v, g in zip((5, 10, 15, 20, 25), (0.3, 0.1, 0.05, 0.05, 0.0))}})
    return out


# ------------------------------------------------------------------------------------------------ the summaries on made-up records
def columns(rng, theta, dmin2, eps, spread=1.0) -> dict:
    """Made-up numbers of a rule that satisfy the records' identities."""
    p = C.context().prob
    fired = dmin2 <= np.asarray(eps) ** 2
    est = (theta + spread * rng.normal(size=len(theta)) - p.err_zero) / p.err_scale
    lam = np.where(fired, np.where(rng.random(len(theta)) < 0.1, S8.LAM_CUT, rng.random(len(theta))), 0.0)
    return dict(fired=fired, est=est, lam=lam)


def minutes(est):
    p = C.context().prob
    return p.err_zero + p.err_scale * np.asarray(est, float)


def made3(seed, redraw, key) -> dict:
    """A v5.13 record with the design's rows and labels and made-up numbers."""
    rng = np.random.default_rng([seed, redraw, 7])
    rw, d = G3.rows(seed, redraw), G3.data()
    lab = Z3.expected(rw)
    base = {(b, k, h, q, n): rng.random(7) ** 2 * (0.15 if k == "exact" else 0.6) for b, c, K, k, h, q, n in lab if c == "K1"}
    d2 = [base[(b, k, h, q, n)][:K].tolist() for b, c, K, k, h, q, n in lab]
    th = np.array([d["min0"][rw[C.LEVELS.index(q)]["near"][:b]].mean() if k == "near" else float(q) for b, c, K, k, h, q, n in lab])
    fl, cols = {}, {c: [] for c in G3.COLS}
    p = C.context().prob
    for x, t in zip(lab, th):
        f = fl.setdefault((x[0], x[3] == "near", x[5], x[6]), (t + rng.normal() - p.err_zero) / p.err_scale)
        for c, v in zip(G3.COLS, (x[0], x[1], x[2], x[3], x[4], x[5], x[6], t, math.sqrt(min(d2[len(cols["b"])])), f, abs(float(minutes(f)) - t))):
            cols[c].append(v)
    rules = {}
    for r in G3.RULE_EPS:
        eps = np.array([G3.eps_of(r, x[0], x[2], x[6]) for x in lab])
        z = columns(rng, th, np.array([min(v) for v in d2]), eps)
        est = np.where(z["fired"], z["est"], cols["flat_est"])
        win = [int(sum(a <= e ** 2 for a in v)) for v, e in zip(d2, eps)]
        rules[r] = dict(eps=eps.tolist(), fired=z["fired"].tolist(), k=win, win=win, est=est.tolist(),
                        err=np.where(z["fired"], np.abs(minutes(est) - th), cols["flat_err"]).tolist(), lam=z["lam"].tolist())
    return dict(version=G3.VERSION, study="v513", seed=seed, redraw=redraw, sid=int(C.sid_of("v513", seed, f"r{redraw}")), M=C.M_PART, W=0.25,
                rows={str(C.LEVELS[l]): dict(hist=r["hist"].tolist(), query=r["query"].tolist(), near=None if r["near"] is None else
                                             r["near"].tolist()) for l, r in rw.items()},
                queries=cols, d2=d2, rules=rules, manifest=key, development=True)


def made4(seed, key) -> dict:
    """A v5.14 record with the design's labels and made-up numbers."""
    rng = np.random.default_rng([seed, 8])
    lab = Z4.expected()
    N = len(lab)
    first, main = np.array([x[6] == "first" for x in lab]), np.array([x[5] == "main" for x in lab])
    th = np.array([G4.levels(x[1], x[2], x[4])[int(x[6] == "first")] for x in lab])
    ds, dd = rng.random(N) * 0.3, rng.random(N) * 0.5
    ds, dd = np.where(first, nan, ds), np.where(first | main, dd, nan)
    fe = (th + rng.normal(size=N) - C.context().prob.err_zero) / C.context().prob.err_scale
    rev = np.flatnonzero(~first)
    fe[rev[1::2]] = fe[rev[::2]]                 # the control's flat = the main stream's
    dm = np.fmin(ds, dd)
    o, r = columns(rng, th, dm, np.full(N, 0.45)), columns(rng, th, dm, np.full(N, 0.45))
    oe, re_ = np.where(o["fired"], o["est"], fe), np.where(o["fired"], r["est"], fe)
    err = lambda e: np.abs(minutes(e) - th)
    c = [None if isinstance(v, float) and math.isnan(v) else v for v in ds], [None if math.isnan(v) else v for v in dd]
    lit = lambda a: [x.item() if hasattr(x, "item") else x for x in a]
    q = {k: [x[i] for x in lab] for i, k in enumerate(("arm", "mid", "gap", "b", "order", "stream", "visit", "n"))}
    same = np.where(o["fired"] & ~first & (np.nan_to_num(ds, nan=9.0) <= 0.45 ** 2), 1, 0)
    q.update(theta=lit(th), n_cand=lit(np.where(~first & main, 14, 7)), d2_same_min=c[0], d2_diff_min=c[1],
             win=lit(np.where(o["fired"], 1 + same, 0)), same=lit(same), k=lit(o["fired"].astype(int)),
             wtrue=[None if not f else float(w) for f, w in zip(o["fired"], np.where(same, rng.random(N), 0.0))], fired=lit(o["fired"]),
             lam=lit(o["lam"]), flat_est=lit(fe), flat_err=lit(err(fe)), original_est=lit(oe), original_err=lit(np.where(o["fired"], err(oe), err(fe))),
             reference_est=lit(re_), reference_err=lit(np.where(o["fired"], err(re_), err(fe))))
    cal = {}
    w0 = rng.random(N) + 0.3
    w0[rev[1::2]] = w0[rev[::2]]
    for k, e, w in (("flat", fe, w0), ("original", oe, np.where(o["fired"], rng.random(N) + 0.3, w0))):
        m = np.round(minutes(e), 6)
        lo, hi = np.round(m - 2 * w, 6), np.round(m + 2 * w, 6)
        cal[k] = dict(mean=lit(m), sd=lit(np.round(w, 6)), q025=lit(lo), q975=lit(hi), pit=lit(np.round(0.5 + 0 * w, 6)),
                      cov=lit(((lo <= th) & (th <= hi)).astype(int)))
    return dict(version=G4.VERSION, study="v514", seed=seed, sid=int(C.sid_of("v514", seed)), M=C.M_PART, synthetic_response=True, queries=q,
                calib=cal, manifest=key, development=True)


def close_(a, b) -> bool:
    return (math.isnan(a) and math.isnan(b)) or abs(a - b) <= 1e-12 * max(1.0, abs(a))


def loops3(recs: dict, Y: dict) -> list:
    """Differences between the v5.13 measures Y and loops over the raw records."""
    bad = []
    L = lambda l: C.LEVELS[l]
    for b, c in Z3.CONF:
        k = f"b{b} {c}"
        T = {x: {} for x in Z3.CELLS}            # (cell) -> (kind, query, history, n) -> per redraw (used, err, flat, rule err, fired)
        dm = {}
        for u, rec in sorted(recs.items()):
            q = rec["queries"]
            for i in range(len(q["n"])):
                if (q["b"][i], q["config"][i]) != (b, c):
                    continue
                key = (q["kind"][i], q["query"][i], q["hist"][i], q["n"][i])
                dm.setdefault(key, []).append(q["dmin"][i])
                for r, v in rec["rules"].items():
                    use = v["fired"][i] and v["lam"][i] > 1.0 / 3.0
                    T[r].setdefault(key, []).append((v["fired"][i], v["err"][i], q["flat_err"][i], v["err"][i], v["fired"][i]))
                    T[r + " + veto"].setdefault(key, []).append((use, v["err"][i] if use else q["flat_err"][i], q["flat_err"][i], v["err"][i],
                                                                v["fired"][i]))
        ex = [("exact", x, x) for x in (5, 10, 15, 20, 25)]
        ad = [("adjacent", x, y) for x in (5, 10, 15, 20, 25) for y in (x - 5, x + 5) if 5 <= y <= 25]
        for cell, t in T.items():
            for n in (1, 2, 3):
                A = Y[k]["rates"][cell][str(n)]
                miss = [np.mean([not v[0] for v in t[(*x, n)]]) for x in ex]
                adm = [np.mean([v[0] for v in t[(*x, n)]]) for x in ad]
                want = [(A["missed"]["mean"], np.mean(miss)), (A["admitted"]["mean"], np.mean(adm)),
                        *((A["level"][str(x[1])], m) for x, m in zip(ex, miss)), *((A["pair"][f"{x[1]} <- {x[2]}"], m) for x, m in zip(ad, adm)),
                        (A["edge"]["missed"], np.mean([not v[0] for v in t["exact", 30, 30, n]])),
                        (A["edge"]["25 <- 30"], np.mean([v[0] for v in t["adjacent", 25, 30, n]])),
                        (A["edge"]["30 <- 25"], np.mean([v[0] for v in t["adjacent", 30, 25, n]])),
                        (A["counts"]["admitted"], sum(v[0] for x in ad for v in t[(*x, n)]))]
                pr = [1.0 * np.mean([t[(*x, n)][u][0] for x in ad]) for u in range(len(recs))]
                h = M._tq(len(pr) - 1) * np.std(pr, ddof=1) / math.sqrt(len(pr)) if len(pr) > 1 else nan
                want.append((A["admitted"]["hi"], np.mean(pr) + h))
                bad += [f"{k} {cell} n {n} rate {j}" for j, (x, y) in enumerate(want) if not close_(x, float(y))]
            al = [v for x in ad for n in (1, 2, 3) for v in t[(*x, n)]]
            xl = [v for x in ex for n in (1, 2, 3) for v in t[(*x, n)]]
            m = Y[k]["mae"][cell]
            lv = [[np.mean([v[j] for y in ad if y[1] == x for n in (1, 2, 3) for v in t[(*y, n)]]) for x in (5, 10, 15, 20, 25)] for j in (1, 2)]
            want = [(m["first"]["ratio"], sum(v[1] for v in al) / sum(v[2] for v in al)), (m["exact"]["gain"]["mean"], np.mean([v[2] - v[1] for v in xl])),
                    (m["first"]["ratio_by_query_level"], np.mean(lv[0]) / np.mean(lv[1])),
                    (m["first"]["by_n"]["2"]["mae"], np.mean([v[1] for x in ad for v in t[(*x, 2)]])),
                    (Y[k]["level_mae"][cell]["10"]["exact"]["gain"]["mean"], np.mean([v[2] - v[1] for n in (1, 2, 3) for v in t["exact", 10, 10, n]])),
                    (Y[k]["edge"][cell]["first"]["ratio"], sum(v[1] for y in ((25, 30), (30, 25)) for n in (1, 2, 3) for v in t[("adjacent", *y, n)])
                     / sum(v[2] for y in ((25, 30), (30, 25)) for n in (1, 2, 3) for v in t[("adjacent", *y, n)]))]
            bad += [f"{k} {cell} mae {j}" for j, (x, y) in enumerate(want) if abs(x - float(y)) > 1e-9]
            rule, name = cell.replace(" + veto", ""), "veto" if "veto" in cell else "no veto"
            for kind, z in (("adjacent", al), ("exact", xl)):
                h, d = Y[k]["harm"][rule][kind], [v[3] - v[2] for v in z]
                g = h[name]
                want = [(g["used"], sum(v[0] for v in z)), (g["harmful"], sum(v[0] and x > 1e-9 for v, x in zip(z, d))),
                        (g["beneficial"], sum(v[0] and x < -1e-9 for v, x in zip(z, d))), (g["excess"], np.mean([v[0] * max(x, 0) for v, x in zip(z, d)])),
                        (g["diff"], np.mean([v[0] * x for v, x in zip(z, d)]))]
                if name == "veto":
                    bl = [v[4] and not v[0] for v in z]
                    want += [(h["blocked"]["blocked"], sum(bl)), (h["blocked"]["lost"], sum(a and x < -1e-9 for a, x in zip(bl, d))),
                             (h["blocked"]["avoided"], sum(a and x > 1e-9 for a, x in zip(bl, d))),
                             (h["lost_min"], np.mean([a * max(-x, 0) for a, x in zip(bl, d)]))]
                bad += [f"{k} {cell} harm {kind} {j}" for j, (x, y) in enumerate(want) if abs(x - float(y)) > 1e-9]
            for lv in (10, 15):
                z, v = Y[k]["near"][str(lv)]["cells"][cell], t["near", lv, lv, 1]
                w = [x[1] - x[2] for x in v if x[0]]
                bad += [] if z["used"] == sum(x[0] for x in v) and abs(z["mae"] - np.mean([x[1] for x in v])) < 1e-9 \
                    and abs(z["diff"]["mean"] - np.mean([x[1] - x[2] for x in v])) < 1e-9 \
                    and (abs(z["where"] - np.mean(w)) < 1e-9 if w else math.isnan(z["where"])) else [f"{k} {cell} near {lv}"]
            for x in ad + [("adjacent", 25, 30), ("adjacent", 30, 25)]:      # only the comparisons that borrow
                o, v = Y[k]["where"][rule][f"{x[1]} <- {x[2]}"][name], [t[(*x, n)] for n in (1, 2, 3)]
                w = [y for z in v for y in z if y[0]]
                want = [(o["used"], len(w)), *((a, sum(y[0] for y in z)) for a, z in zip(o["by_n"], v))]
                if w:
                    d = [y[3] - y[2] for y in w]
                    per = [[z[u][3] - z[u][2] for z in v if z[u][0]] for u in range(len(recs))]      # per redraw
                    has = sum(bool(z) for z in per)
                    want += [(o["ratio"], sum(y[3] for y in w) / sum(y[2] for y in w)), (o["diff"], np.mean(d)), (o["worst"], max(d)),
                             (o["harmful"], sum(a > 1e-9 for a in d)), (o["beneficial"], sum(a < -1e-9 for a in d)),
                             (o["redraws"], has)]
                    if has > 1 and k == "b4 K7of12":                  # whole redraws resampled, the pooled mean of each resample
                        m = []
                        for c_ in M.boot_weights(len(recs), G3.TAG).astype(int):
                            y = [a for z, r_ in zip(per, c_) for a in z * r_]
                            m += [sum(y) / len(y)] if y else []
                        want += list(zip(o["ci"], np.quantile(m, (0.025, 0.975)))) + [(o["ci"][0] - 1e-9 <= o["diff"] <= o["ci"][1] + 1e-9, True)]
                    elif has == 1:
                        want += [(math.isnan(o["ci"][0]) and math.isnan(o["ci"][1]), True)]
                bad += [f"{k} {cell} where {x[1:]} {j}" for j, (a, b_) in enumerate(want) if abs(a - float(b_)) > 1e-9]
        for n in (1, 2, 3):
            F, s, a = Y[k]["feasible"][str(n)], sorted(v for x in ex for v in dm[(*x, n)]), sorted(v for x in ad for v in dm[(*x, n)])
            lo = next(v for v in s if sum(y > v for y in s) <= 0.1 * len(s) + 1e-9)
            hi = next(v for v in a if sum(y <= v for y in a) > 0.05 * len(a) + 1e-9)
            bad += [] if (F["lo"], F["hi"], F["feasible"]) == (lo, hi, lo < hi) else [f"{k} feasible {n}"]
    for b in (4, 10):
        for x in Z3.CELLS:
            a, z = Y[f"b{b} K1of12"]["mae"][x]["exact"]["mae"], Y[f"b{b} K7of12"]["mae"][x]["exact"]["mae"]
            bad += [] if abs(Y["K"][f"b{b} K7of12 - K1of12"][x]["exact"]["mean"] - (z - a)) < 1e-9 else [f"K effect {b} {x}"]
    return bad


def loops4(recs: dict, Y: dict) -> list:
    """Differences between the v5.14 measures Y and loops over the raw records."""
    bad, T = [], {}
    for s, rec in sorted(recs.items()):
        q, cal = rec["queries"], rec["calib"]
        for i in range(len(q["n"])):
            use = bool(q["fired"][i]) and q["lam"][i] > 1.0 / 3.0
            part = "control" if q["stream"][i] == "control" else q["visit"][i]
            T.setdefault((q["arm"][i], Z4.skey(q["mid"][i], q["gap"][i], q["b"][i]), part), []).append(dict(
                n=q["n"][i], seed=s, H=bool(q["fired"][i]), use=use, right=q["same"][i] > 0, w=q["wtrue"][i], flat=q["flat_err"][i], original=q["original_err"][i],
                veto=q["original_err"][i] if use else q["flat_err"][i], reference=q["reference_err"][i], co=cal["original"]["cov"][i],
                cv=cal["original" if use else "flat"]["cov"][i]))
    for (arm, k, part), v in T.items():
        z, e = Y[arm][k], [x for x in v if x["n"] <= 3]
        mae = lambda c, y=e: float(np.mean([x[c] for x in y]))
        want = [(z["by_n"][part][c][n - 1], mae(c, [x for x in v if x["n"] == n])) for c in Z4.CELLS for n in range(1, 7)]
        want += [(z["firing"][part]["veto"][n - 1], np.mean([x["use"] for x in v if x["n"] == n])) for n in range(1, 7)]
        c = z["counts"][part]
        want += [(c["H"], sum(x["H"] for x in e)), (c["borrow"], sum(x["use"] for x in e)), (c["blocked"], sum(x["H"] and not x["use"] for x in e)),
                 (c["avoided"], sum(x["H"] and not x["use"] and x["original"] - x["flat"] > 1e-9 for x in e)),
                 (c["lost"], sum(x["H"] and not x["use"] and x["original"] - x["flat"] < -1e-9 for x in e)),
                 (c["right"], sum(x["H"] and x["right"] for x in e)), (c["right_lost"], sum(x["H"] and x["right"] and not x["use"] for x in e)),
                 (c["other_blocked"], sum(x["H"] and not x["right"] and not x["use"] for x in e))]
        w = [x["original"] - x["flat"] for x in e if x["H"] and x["right"] and not x["use"]]
        want += [(c["right_lost_by_error"]["harmful"], sum(d > 1e-9 for d in w)), (c["right_lost_by_error"]["beneficial"], sum(d < -1e-9 for d in w)),
                 (sum(c["right_lost_by_error"].values()), c["right_lost"])]
        if part == "first":
            want += [(z["first"]["ratio"][c], mae(c) / mae("flat")) for c in ("veto", "original", "reference")]
            want += [(z["first"]["improvement"], (mae("original") - mae("veto")) / mae("flat"))]
        elif part == "rev":
            f = [x for x in T[arm, k, "first"] if x["n"] <= 3] + e
            lim = max(0.0, mae("flat") - mae("reference")) * 2 / 3
            want += [(z["rev"]["gain"][c]["mean"], mae("flat") - mae(c)) for c in ("veto", "original", "reference")]
            want += [(z["rev"]["limit"], lim), (z["cov"]["loss"]["mean"], np.mean([x["co"] for x in f]) - np.mean([x["cv"] for x in f]))]
            a = [x for x in T[arm, k, "first"] if x["n"] <= 3]
            r = float(np.mean([x["veto"] for x in a]) / np.mean([x["flat"] for x in a]))
            holds = [r <= 1.02 + 1e-9, mae("flat") - mae("veto") >= lim - 1e-9, want[-1][1] <= 0.02 + 1e-9]
            bad += [] if [z["holds"][x] for x in "123"] == holds and z["all"] == all(holds) else [f"{arm} {k} readings"]
            ds = [np.mean([x["veto"] - x["original"] for x in e if x["seed"] == s]) for s in sorted(recs)]
            if len(ds) > 1:
                want += [(z["rev"]["veto_original"]["hi"], np.mean(ds) + M._tq(len(ds) - 1) * np.std(ds, ddof=1) / math.sqrt(len(ds)))]
        else:
            want += [(z["control"]["gain"]["veto"]["mean"], mae("flat") - mae("veto"))]
        bad += [f"{arm} {k} {part} {j}: {x} {y}" for j, (x, y) in enumerate(want) if abs(x - float(y)) > 1e-9]
    return bad


def folder(td, study, seeds, recs, redraws=None) -> Path:
    p = Path(td)
    m = RUN.manifest(study, seeds, redraws)
    C.write_manifest(p, m)
    for n, r in recs(m["key"]).items():
        D.write_json_atomic(str(p / f"{n}.json"), r)
    return p


def quiet(f, *a):
    with redirect_stdout(io.StringIO()) as s:
        f(*a)
    return s.getvalue()


def stops(p: Path, name: str, change, main, words: str) -> bool:
    """main(--dir p --dev) stops with the words after change(record) of one file; the file is restored."""
    f = p / name
    old = f.read_bytes()
    rec = json.loads(old)
    change(rec)
    f.write_text(json.dumps(rec), encoding="utf-8")
    r = refused(lambda: main(["--dir", str(p), "--dev"]), words)
    f.write_bytes(old)
    return r


def t_summary513():
    with tempfile.TemporaryDirectory() as td:
        runs = G3.runs((998, 999), 2)
        p = folder(td, "v513", (998, 999), lambda key: {n: made3(s, j, key) for (s, j), n in runs.items()}, 2)
        out = quiet(Z3.main, ["--dir", str(p), "--dev"])
        recs = {k: json.loads((p / f"{n}.json").read_text()) for k, n in runs.items()}
        J = json.loads((p / "summary.json").read_text())
        X = {k: r for k, r in recs.items()}
        Y = Z3.measures(Z3.flatten(X))
        bad = loops3(recs, Y)
        n = sum(len(r["queries"]["n"]) for r in recs.values())
        ok(f"v5.13 summary on made-up records (2 x 2 redraws, {n} comparisons, lam at 1/3 included): rates by level and pair, feasible eps, "
           "ratios, gains, harm, blocked, near-repeats, K effects = loops over the raw records", not bad, "; ".join(bad[:4]))
        md = (p / "tables.md").read_text()
        ok("... tables and summary.json written, marked DEVELOPMENT SET; no headline on the readings", "**DEVELOPMENT SET (seeds 998 999)" in md
           and "Nothing here is adopted" in md and "meet both" not in md and "| both |" not in md and J["development"] and md in out and whole(md))
        at = [md.index(x) for x in ("- **Missed exact matches**", "- **Admitted adjacent levels**", "- **Harm where a wrong level is admitted**",
                                    "- **With 30 min**", "- **Near-repeats, nominal 15 min** (descriptive", "- **Near-repeats, nominal 10 min**",
                                    "### Missed exact matches by level", "### Admitted adjacent levels by ordered pair", "## 2. Harm where a wrong",
                                    "## 3. Diagnostic with 30 min", "## 4. Near-repeats (DESCRIPTIVE", "## 7. Readings 1 and 2", "**Read with care.**")]
        cv = J["readings"]["caveat"]
        ok("... in the asked order: misses and admissions by level and pair, harm where admitted, 30 min, near-repeats, the readings later with their "
           "caveat; the lines above come first", at == sorted(at) and J["readings"]["headlines"] == [x[2:] for x in md.splitlines() if x.startswith("- **")]
           and f"{cv['admitted']} of {cv['comparisons']} early comparisons are admitted, and at eps 0.45" in md and Z3.close_text(cv) in md
           and cv["admitted"] == sum(r["rules"]["0.45"]["fired"][i] for r in recs.values() for i in range(len(r["queries"]["n"]))
                                     if r["queries"]["kind"][i] == "adjacent" and 30 not in (r["queries"]["hist"][i], r["queries"]["query"][i])))
        def adm(ks, rs, pairs, veto):
            return sum(r["rules"][c]["fired"][i] and (not veto or r["rules"][c]["lam"][i] > 1 / 3) for r in recs.values() for c in rs
                       for i in range(len(r["queries"]["n"])) if r["queries"]["kind"][i] == "adjacent" and r["queries"]["config"][i] in ks
                       and (r["queries"]["query"][i], r["queries"]["hist"][i]) in pairs)
        near_, edge = ((25, 20), (20, 25)), ((25, 30), (30, 25))
        inner = [(a, b) for a in (5, 10, 15, 20, 25) for b in (a - 5, a + 5) if 5 <= b <= 25]
        every = ("K1", "K1of12", "K7of12")
        t = lambda ps, all_: (f"borrows in {adm(('K1',), ('0.45',), ps, True)} of the {adm(('K1',), ('0.45',), ps, False)} admissions these ratios are",
                              f": {adm(every, G3.RULE_EPS, all_, True)} of the {adm(every, G3.RULE_EPS, all_, False)}).")
        ok("... what the veto still borrows is counted over the admissions the ratios are taken over; the count over all rules, configurations and "
           "pairs is labelled as that", all(x in J["readings"]["headlines"][2] for x in t(near_, inner))
           and all(x in J["readings"]["headlines"][3] for x in t(edge, edge)))
        z = X[998, 0]["queries"]
        n15 = [(r, i) for r in recs.values() for i in range(len(r["queries"]["n"])) if r["queries"]["kind"][i] == "near" and r["queries"]["query"][i] == 15
               and r["queries"]["b"][i] == 20]
        v = [np.mean([r["rules"][c]["lam"][i] > 1 / 3 for r, i in n15]) for c in G3.RULE_EPS]
        ok("... the near-repeat line by b: the veto's borrow share at b 20, 15 min", len(n15) == 4 and len(z["n"]) == 350
           and f"b 20: the rules borrow" in J["readings"]["headlines"][4] and f"the veto lets {Z3.rng(v, True)} through" in J["readings"]["headlines"][4].split("b 20:")[1])
        Z = Z3.main
        q = lambda r: r["queries"]
        n0 = f"{runs[998, 0]}.json"

        def rows_(r): r["rows"]["10"]["hist"][0][0] += 1
        def key_(r): r["manifest"] = "0" * 64
        def seed_(r): r["redraw"] = 1
        def flat_(r): r["rules"]["0.45"]["err"][next(i for i, f in enumerate(r["rules"]["0.45"]["fired"]) if not f)] += 0.5
        def err_(r): r["rules"]["0.45"]["err"][next(i for i, f in enumerate(r["rules"]["0.45"]["fired"]) if f)] += 0.5
        def eps_(r): r["rules"]["schedule"]["eps"][0] += 0.01
        def fire_(r): r["rules"]["0.20"]["fired"][0] = not r["rules"]["0.20"]["fired"][0]
        def label_(r): q(r)["n"][0] = 2 if q(r)["n"][0] != 2 else 1
        def lam_(r): r["rules"]["0.45"]["lam"][next(i for i, f in enumerate(r["rules"]["0.45"]["fired"]) if f)] = 1.5
        def dist_(r): i = q(r)["config"].index("K1of12"); r["d2"][i][0] *= 0.5; q(r)["dmin"][i] = math.sqrt(r["d2"][i][0])
        for f, w in ((rows_, "rows, stream number or W"), (key_, "manifest not of this run"), (seed_, "seed or redraw not of this run"), (flat_, "is not flat"),
                     (err_, "are not |estimate"), (eps_, "eps not the rule's"), (fire_, "does not fire exactly"), (label_, "comparisons not those"),
                     (lam_, "lam outside"), (dist_, "first entrance's distance")):
            ok(f"... a record with a changed {f.__name__.strip('_')} stops the summary, named", stops(p, n0, f, Z, w), w)
        (p / n0).unlink()
        ok("... a missing run stops it", refused(lambda: Z(["--dir", str(p), "--dev"]), "1 of 4 runs missing"))
        ok("... a development folder is not the study's, and the other way round", refused(lambda: Z(["--dir", str(p)]), "asked: the study set"))
        for o in (G3.DIR, "figs/recall/s13/V5.13/dev", str(C.ROOT / G3.DIR)):
            ok(f"... a development summary into {o}: refused", refused(lambda: Z(["--dir", str(p), "--dev", "--out", o]), "study folder"))


def whole(md: str) -> bool:
    """Every table row has its header's number of cells."""
    n = None
    for line in md.splitlines():
        if line.startswith("|"):
            c = line.count("|")
            if n is not None and c != n:
                return False
            n = c
        else:
            n = None
    return True


def t_summary514():
    with tempfile.TemporaryDirectory() as td:
        runs = G4.runs((997, 998, 999))
        p = folder(td, "v514", (997, 998, 999), lambda key: {n: made4(s, key) for (s,), n in runs.items()})
        out = quiet(Z4.main, ["--dir", str(p), "--dev"])
        recs = {k: json.loads((p / f"{n}.json").read_text()) for k, n in runs.items()}
        Y = Z4.measures(Z4.flatten(recs))
        bad = loops4({k[0]: r for k, r in recs.items()}, Y)
        ok(f"v5.14 summary on made-up records (3 seeds, {3 * len(Z4.expected())} queries, lam at 1/3 included): errors by n, firing, wrong and right "
           "borrowing, ratios, gains, limits, coverage loss, readings in both arms = loops over the raw records", not bad, "; ".join(bad[:4]))
        md, J = (p / "tables.md").read_text(), json.loads((p / "summary.json").read_text())
        n = sum(Y["none"][k]["all"] for k in Y["none"])
        ok("... the map: per midpoint, gap and b, all three readings; the count of the verdict; the discrepancy arm marked diagnostic; tables whole",
           J["readings"]["none"]["n_hold"] == n and f"hold in {n} of 36 settings" in md and "DIAGNOSTIC, no role" in md
           and Z4.reading3_text(J["readings"]["none"]["reading3"]) in md and whole(md) and md in out
           and "SYNTHETIC RESPONSES" in md and Z4.NOTE_1 in md and "does not mean that the MAE, gain or coverage readings must fail" in md and len(J["measures"]["none"]) == 36
           and all(J["readings"]["none"]["holds"][f"{m:g}"][f"{g:g}"][str(b)] == Y["none"][Z4.skey(m, g, b)]["all"] for m, g, b in Z4.SETTINGS))
        mit = [k for k, z in Y["none"].items() if z["first"]["improvement"] >= 0.01 - 1e-9]
        ok("... mitigation separately, where the first ratio is at least 0.01 below the original's", J["readings"]["none"]["mitigation"] == mit)
        n0, fired = "s998.json", lambda r: next(i for i, f in enumerate(r["queries"]["fired"]) if f)
        idle = lambda r: next(i for i, f in enumerate(r["queries"]["fired"]) if not f)

        def key_(r): r["manifest"] = "x"
        def synthetic_(r): r["synthetic_response"] = False
        def theta_(r): r["queries"]["theta"][0] += 1
        def label_(r): r["queries"]["order"][0] = "down"
        def cand_(r): r["queries"]["n_cand"][0] = 14
        def err_(r): r["queries"]["original_err"][fired(r)] += 0.3
        def flat_(r): r["queries"]["reference_err"][idle(r)] += 0.3
        def fire_(r): r["queries"]["win"][fired(r)] = 0
        def cov_(r): r["calib"]["original"]["cov"][fired(r)] ^= 1
        def mean_(r): r["calib"]["original"]["mean"][fired(r)] += 0.1
        def control_(r):
            i = r["queries"]["stream"].index("control")
            r["queries"]["flat_err"][i] += 1e-7
        for f, w in ((key_, "manifest not of this run"), (synthetic_, "not marked synthetic"), (theta_, "theta* is not the level"), (label_, "queries not those"),
                     (cand_, "not seven entrances"), (err_, "are not |estimate"), (flat_, "is not flat"), (fire_, "does not fire exactly"),
                     (cov_, "coverage flags"), (mean_, "not its estimates"), (control_, "the control's flat")):
            ok(f"... a record with a changed {f.__name__.strip('_')} stops the summary, named", stops(p, n0, f, Z4.main, w), w)
        ok("... refused into the study folder", refused(lambda: Z4.main(["--dir", str(p), "--dev", "--out", G4.DIR + "/x"]), "study folder"))


# ------------------------------------------------------------------------------------------------ manifests, seeds, launchers
def t_manifest():
    a, b = RUN.manifest("v513", (999,), 2), RUN.manifest("v514", (999,))
    ok("separate manifests: study, design, runs; the runner and the study's own generator, calib's modules and the data by sha256", a["key"] != b["key"]
       and a["runs"] == ["s999_r00", "s999_r01"] and b["runs"] == ["s999"] and G3.GEN in a["code"] and G4.GEN not in a["code"] and G4.GEN in b["code"]
       and a["data"]["physical_data.csv"] == C.sha256(C.ROOT / "physical_data.csv") and a["development"] and a["spec"]["file"] == G3.SPEC)
    m3, m4 = RUN.manifest("v513", is_study=True), RUN.manifest("v514", is_study=True)
    ok("the studies: 30 runs (2300-2302 x 10 redraws) and 100 (2400-2499); the key does not depend on the seeds", len(m3["runs"]) == 30
       and len(m4["runs"]) == 100 and m3["runs"][0] == "s2300_r00" and m4["runs"][-1] == "s2499" and m3["key"] == a["key"] and not m3["development"])
    with tempfile.TemporaryDirectory() as td:
        C.write_manifest(td, a)
        C.write_manifest(td, RUN.manifest("v513", (999,), 2))
        old = copy.deepcopy(a)
        old["code"]["tools/recall_explore/core.py"] = "0" * 64
        ok("a resumed launch with the same design and code passes; another code, runs or kind is refused",
           refused(lambda: C.write_manifest(td, old), "code tools/recall_explore/core.py")
           and refused(lambda: C.write_manifest(td, RUN.manifest("v513", (999,), 3)), "different: runs")
           and refused(lambda: C.write_manifest(td, m3), "development") and json.loads((Path(td) / "manifest.json").read_text())["key"] == a["key"])
        j = str(Path(td) / "x.json")
        keep, rec3, rec4 = C.uncommitted, G3.record, G4.record

        def never(*a, **k):
            raise AssertionError("a filter run was started")
        G3.record = G4.record = never            # nothing below may start a run
        try:
            C.uncommitted = lambda root=None: []
            for argv, w in ((["v513", "--seed", "2301", "--redraw", "0", "--json", j], "is a study seed of v513"),
                            (["v514", "--seed", "2450", "--json", j], "is a study seed of v514"),
                            (["v513", "--seed", "2400", "--redraw", "0", "--json", j], "is a study seed of v514"),
                            (["v513", "--seed", "2499", "--redraw", "0", "--json", j], "is a study seed of v514"),
                            (["v514", "--seed", "2300", "--json", j], "is a study seed of v513"),
                            (["v514", "--seed", "2302", "--json", j], "is a study seed of v513"),
                            (["v513", "--seed", "999", "--redraw", "0", "--json", j, "--study"], "not one of the study's"),
                            (["v513", "--seed", "2400", "--redraw", "0", "--json", j, "--study"], "not one of the study's"),
                            (["v514", "--seed", "2300", "--json", j, "--study"], "not one of the study's"),
                            (["v513", "--seed", "2300", "--redraw", "10", "--json", j, "--study"], "no redraw 10"),
                            (["v514", "--seed", "1090", "--json", j], "is not for this study"),
                            (["v513", "--seed", "1092", "--redraw", "0", "--json", j], "is not for"),
                            (["manifest", "v514", "--out", td, "--seeds", "999", "2499"], "is a study seed of v514"),
                            (["manifest", "v514", "--out", td, "--seeds", "999", "2301"], "is a study seed of v513"),
                            (["manifest", "v513", "--out", td, "--seeds", "2455"], "is a study seed of v514"),
                            (["manifest", "v514", "--out", td], "needs --seeds"),
                            (["manifest", "v513", "--out", td, "--study", "--seeds", "999"], "takes no --seeds")):
                ok(f"run {' '.join(argv).replace(j, 'x').replace(td, 'DIR')}: refused ({w})", refused(lambda: RUN.main(argv), w) and not Path(j).exists())
            C.uncommitted = lambda root=None: [" M tools/recall_explore/core.py"]
            new = Path(td) / "study"
            for argv in (["v513", "--seed", "2300", "--redraw", "0", "--json", j, "--study"], ["v514", "--seed", "2400", "--json", j, "--study"],
                         ["manifest", "v513", "--out", str(new), "--study"], ["manifest", "v514", "--out", str(new), "--study"]):
                ok(f"uncommitted code: run {argv[0]}{' ' + argv[1] if argv[0] == 'manifest' else ''} --study refused, naming the file",
                   refused(lambda: RUN.main(argv), "only from committed code") and refused(lambda: RUN.main(argv), "tools/recall_explore/core.py")
                   and not new.exists() and not Path(j).exists())
            quiet(RUN.main, ["manifest", "v513", "--out", str(Path(td) / "dev"), "--seeds", "999", "--redraws", "1"])
            ok("... a development manifest does not ask for it", (Path(td) / "dev/manifest.json").is_file())
        finally:
            C.uncommitted, G3.record, G4.record = keep, rec3, rec4


def t_committed():
    """core.uncommitted on a temporary repository with the gitignored figs/ of this one."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ok("no repository: refused", C.uncommitted(root)[0].startswith("git status failed"))
        git = code_repo(root, add=False)
        ok("the launchers not added (figs/ is ignored, git status alone is empty): named as not in HEAD",
           git("status", "--porcelain").stdout == "" and C.uncommitted(root) == [f"not in HEAD: {p}" for p in C.LAUNCHERS])
        git("add", "-f", *C.LAUNCHERS)
        ok("... added but not committed: still refused", len(C.uncommitted(root)) == 4)
        git("commit", "-q", "-m", "launchers")
        ok("all of calib, tools/recall_explore and both launchers committed: nothing", C.uncommitted(root) == [])
        for name in ("docs/note.md", "tools/other.py", "tools/recall_explore/__pycache__/x.pyc", "figs/recall/s13/v5.13/s1.json"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text("x")
        ok("... other files, caches and outputs do not matter", C.uncommitted(root) == [])
        for name in ("calib/a.py", "tools/recall_explore/core.py", *C.LAUNCHERS):
            f = root / name
            old = f.read_text()
            f.write_text(old + "# changed")
            a = C.uncommitted(root)
            git("add", "-f", name)
            b = C.uncommitted(root)
            git("reset", "-q", "HEAD", "--", name)
            f.unlink()
            c = C.uncommitted(root)
            f.write_text(old)
            ok(f"... {name} changed, staged or deleted: named; restored: nothing", all(len(x) == 1 and name in x[0] for x in (a, b, c))
               and C.uncommitted(root) == [])
        (root / "tools/recall_explore/new.py").write_text("x")
        ok("... a new file in tools/recall_explore: named", C.uncommitted(root) == ["?? tools/recall_explore/new.py"])
    ok("run.py asks it of this repository (state now: " + (f"{len(C.uncommitted())} uncommitted" if C.uncommitted() else "committed") + ")",
       (refused(C.check_committed, "only from committed code")) if C.uncommitted() else C.check_committed() is None)


def code_repo(root: Path, add: bool = True):
    """A repository in root with .gitignore figs/, a calib and tools/recall_explore of one file each and both launchers; returns git."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
                                     *a], capture_output=True, text=True)
    for name, text in ((".gitignore", "figs/\n__pycache__/\n.venv/\ndev*/\ncalls\nlnk\n"), ("calib/a.py", "a"), ("tools/recall_explore/core.py", "c")):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    (root / "figs/recall/logs").mkdir(parents=True, exist_ok=True)
    for p in C.LAUNCHERS:
        shutil.copy(C.ROOT / p, root / p) if (C.ROOT / p).is_file() else (root / p).write_text("x")
    git("init", "-q")
    git("add", "-A")
    if add:
        git("add", "-f", *C.LAUNCHERS)
    git("commit", "-q", "-m", "sandbox")
    return git


STUB = '''#!/bin/bash
echo "$*" >> "$STUB_LOG"
case "$*" in *" manifest "*) [ -n "$STUB_NO" ] && { echo "manifest said no" >&2; exit 1; }; exit 0 ;; esac
case "$*" in *"$STUB_FAIL"*) exit 3 ;; esac
while [ $# -gt 0 ]; do [ "$1" = --json ] && f=$2; shift; done
echo x > "$f"
'''


def t_launchers():
    if not (L13.is_file() and L14.is_file()):
        print("SKIP  the launchers are not here (figs/ is not in the repository)")
        return
    if L11.is_file():
        fn = lambda t, n: re.search(rf"\n{n}\(\) \{{.*?\n\}}\n", t, re.S).group(0)
        t11 = L11.read_text(encoding="utf-8")
        ok("canon() and in_study() verbatim from s11_v511_run.sh in both launchers", all(fn(t11, f) == fn(x.read_text(encoding="utf-8"), f)
                                                                                      for x in (L13, L14) for f in ("canon", "in_study")))
    for study, L, g, lo, hi, small in (("v513", L13, G3, 2300, 2302, "2301"), ("v514", L14, G4, 2400, 2499, "2455")):
        V = f"BRPC_{study.upper()}_"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            git = code_repo(root)
            (root / ".venv/Scripts").mkdir(parents=True)
            py = root / ".venv/Scripts/python"
            py.write_text(STUB, encoding="utf-8")
            py.chmod(0o755)
            slog = root / "calls"

            def go(fail="no such run", no="", **env):
                base = {k: v for k, v in os.environ.items() if not k.startswith("BRPC_")}
                return subprocess.run(["/bin/bash", str(root / "figs/recall/logs" / L.name)], capture_output=True, text=True,
                                      env=dict(base, STUB_FAIL=fail, STUB_NO=no, STUB_LOG=str(slog), **env))
            head = git("rev-parse", "HEAD").stdout.strip()
            out, log = root / g.DIR, root / f"figs/recall/logs/{L.stem}.log"
            names = g.runs()
            broken = sorted(names.values())[4]
            r = go(fail=f"{broken}.json", **{V + "WORKERS": "3"})
            got = {p.stem for p in out.glob("*.json")}
            ok(f"{L.name}: a failed run is logged and MISSING, exit code 1", r.returncode == 1 and set(names.values()) - got == {broken}
               and f"DONE {broken} rc=3" in log.read_text() and log.read_text().count("MISSING") == 1, r.stderr)
            keep = (out / f"{sorted(names.values())[0]}.json").stat().st_mtime_ns
            r = go()
            T, calls = log.read_text(), slog.read_text().splitlines()
            cmd = [f"-m tools.recall_explore.run {study} --seed {k[0]}" + (f" --redraw {k[1]}" if study == "v513" else "")
                   + f" --study --json {g.DIR}/{n}.json" for k, n in names.items()]
            ok(f"... again: the {len(names)} runs of the specification (python's list), finished ones skipped, exit code 0; START with the commit "
               "and 0 uncommitted files", r.returncode == 0
               and {p.stem for p in out.glob("*.json")} == set(names.values()) and (out / f"{sorted(names.values())[0]}.json").stat().st_mtime_ns == keep
               and T.count(f"DONE {broken}") == 2 and f"commit {head} dirty 0 runs {len(names)} workers 3" in T
               and f"commit {head} dirty 0 runs {len(names)} workers 5" in T and "ALLDONE" in T and "DEVELOPMENT" not in T)
            ok("... each with --study, its seed and its JSON; the manifest of the study first",
               sorted(c for c in calls if " manifest " not in c) == sorted(cmd + [c for c in cmd if f"/{broken}." in c])
               and [c for c in calls if " manifest " in c] == [f"-m tools.recall_explore.run manifest {study} --out {g.DIR} --study"] * 2)
            nc = len(calls)
            other = root / next(p for p in C.LAUNCHERS if not p.endswith(L.name))
            for what, f in (("a new file in tools/recall_explore", root / "tools/recall_explore/new.py"), ("a changed file there", root / "tools/recall_explore/core.py"),
                            ("a new file in calib", root / "calib/new.py"), ("the other launcher changed", other)):
                old = f.read_text() if f.is_file() else None
                f.write_text((old or "") + "\n# x")
                r = go()
                if old is None:
                    f.unlink()
                else:
                    f.write_text(old)
                ok(f"... the study with {what}: refused, nothing started", r.returncode == 1 and "only from committed code" in r.stderr
                   and "(1 changed or new files" in r.stderr and "Nothing started" in r.stderr and log.read_text() == T
                   and len(slog.read_text().splitlines()) == nc)
            git("rm", "-q", "--cached", C.LAUNCHERS[0])
            git("commit", "-q", "-m", "without a launcher")
            r = go()
            ok("... the study with a launcher HEAD does not hold (ignored by git status): refused, nothing started", r.returncode == 1
               and "only from committed code" in r.stderr and "(0 changed" in r.stderr and log.read_text() == T)
            git("add", "-f", C.LAUNCHERS[0])
            git("commit", "-q", "-m", "again")
            (root / "tools/recall_explore/new.py").write_text("x")
            dev = root / "dev"
            extra = {V + "REDRAWS": "2"} if study == "v513" else {}
            r = go(**{V + "SEEDS": "999 0998", V + "OUT": str(dev)}, **extra)
            dn = g.runs((999, 998), 2) if study == "v513" else g.runs((999, 998))
            dl = (dev / f"{L.stem}.log").read_text()
            n0, m0 = len(calls), slog.read_text().splitlines()
            ok("... a development set (uncommitted code allowed, counted in START): its seeds and folder, no --study, its log there, marked DEVELOPMENT", r.returncode == 0
               and {p.stem for p in dev.glob("*.json")} == set(dn.values()) and "DEVELOPMENT seeds 999 0998" in dl and " dirty 1 runs" in dl and log.read_text() == T
               and not any("--study" in c for c in m0[n0:]) and any(c.endswith("--seeds 999 998") for c in m0[n0:]))
            ok_dev = {V + "SEEDS": "999", V + "OUT": str(root / "dev2")}
            state = lambda: (slog.read_text(), log.read_text(), sorted(p.name for p in root.iterdir()))

            def nothing(env, *words):
                s = state()
                r = go(**env)
                return r.returncode == 1 and all(w in r.stderr for w in (*words, "Nothing started")) and state() == s
            for env, w in (({V + "SEEDS": "999"}, "together"), ({V + "OUT": str(root / "dev2")}, "together"),
                           (dict(ok_dev, **{V + "SEEDS": str(lo)}), "study seeds"), (dict(ok_dev, **{V + "SEEDS": f"999 {hi}"}), "study seeds"),
                           (dict(ok_dev, **{V + "SEEDS": f"0{small}"}), "study seeds"),
                           *((dict(ok_dev, **{V + "SEEDS": x}), "study seeds") for x in (("2400", "999 2499", "02455") if study == "v513" else
                                                                                       ("2300", "999 2302", "02301"))), (dict(ok_dev, **{V + "SEEDS": "99x"}), "not a number"),
                           ({V + "WORKERS": "0"}, "WORKERS 0"), ({V + "WORKERS": "two"}, "WORKERS two"),
                           *((({V + "REDRAWS": "2"}, "development runs only"), (dict(ok_dev, **{V + "REDRAWS": "0"}), "REDRAWS 0")) if study == "v513" else ())):
                ok(f"... {' '.join(f'{k}={v}' for k, v in env.items()).replace(str(root), '.')}: refused, nothing started", nothing(env, w))
            r = go(**dict(ok_dev, **{V + "SEEDS": f"{lo - 1} {hi + 1}", V + "OUT": str(root / "dev3")}), **extra)
            ok(f"... {lo - 1} and {hi + 1} are not study seeds: that development run goes ahead", r.returncode == 0)
            (root / "tools/recall_explore/new.py").unlink()      # committed code again
            (root / "lnk").symlink_to(out.parent)
            for o in (g.DIR, g.DIR + "/", "./" + g.DIR + "/dev", str(out), f"lnk/{out.name}", g.DIR.upper(),
                      g.DIR.replace("/v5", "/../" + out.parent.name + "/V5")):
                ok(f"... a development run into the study folder ({o.replace(str(root), '.')}): refused, nothing started",
                   nothing(dict(ok_dev, **{V + "OUT": o}), "may not write to the study folder"))
            s = state()[1:]
            r = go(no="1")
            ok("... the precheck or manifest fails: its words shown, nothing started", r.returncode == 1 and "manifest said no" in r.stderr
               and "Nothing started" in r.stderr and state()[1:] == s)


# ------------------------------------------------------------------------------------------------ the smokes
def t_smoke():
    """The launchers' development runs: the summaries accept them and every measure = loops over the raw records."""
    done = False
    for var, Z, loops in (("BRPC_EXPLORE_SMOKE13", Z3, loops3), ("BRPC_EXPLORE_SMOKE14", Z4, loops4)):
        d = os.environ.get(var)
        if not d:
            continue
        done, t0 = True, time.perf_counter()
        m, X = M.load(d, Z.G.STUDY, Z.G, False, Z.check)
        Y = Z.measures(Z.flatten(X))
        bad = loops(X if Z is Z3 else {k[0]: r for k, r in X.items()}, Y)
        ok(f"{Z.G.STUDY} smoke ({len(X)} runs of {sum(len(r['queries']['n']) for r in X.values())} rows): every check passed; the measures = loops "
           f"over the raw records ({time.perf_counter() - t0:.0f} s)", not bad, "; ".join(bad[:4]))
    if not done:
        print("SKIP  t_smoke: set BRPC_EXPLORE_SMOKE13 / BRPC_EXPLORE_SMOKE14 to folders of the launchers' development runs")


def main(argv=None) -> int:
    t0, names = time.perf_counter(), list(sys.argv[1:] if argv is None else argv)
    for fn in (t_schedule, t_equivalence, t_shapes, t_rows, t_isolation, t_windows, t_pairing, t_readings, t_summary513, t_summary514, t_manifest,
               t_committed, t_launchers, t_smoke):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
