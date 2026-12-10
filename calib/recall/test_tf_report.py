"""Checks of the fused-theta report chain.   python -m calib.recall.test_tf_report

1. summarize_tf.one: theta_err of a row = |theta_filt of the row - theta_star of the previous row| (the filtered
   estimate of the state that writes the row against the truth of its last batch); no value in the first row and after
   a gap in t; theta_err_fc = |theta_hat - theta_star| of the row; subsets are sets of rows (rev3: revisit and n_true
   2-4); a file without theta_filt uses theta_hat and gives the ":tfp" heads no value; a file without pi_rec_filt
   gets the ":M1" rows rebuilt with the filtered weights (first row with recall on between two restarts, later
   rows, rows with recall off; alpha from the meta file), and no value when a part is not in the file;
2. summarize_tf.load: a job of the manifest without raw file, unequal numbers of streams per seed and an empty folder
   stop the summary; allow_incomplete turns the first two into a WARNING line, drops nothing and names the folder,
   the counts and the seeds with fewer streams in a line below the header of the tables of both main programs;
   summarize_tf.main writes the code version;
3. summarize_tf.ci: an interval bound that rounds to zero keeps its sign, a dropped seed is marked, fewer than two
   values give "n/a"; summarize_tf.code_version reads the launches of a manifest;
4. predictive: theta_filt of a component travels through Frozen, stats, finish, mix_stats, mix, widen and
   freeze_calibrator(substitute=...);
5. driver.head_forecast, M1 mixture: theta_hat is mixed with the forecast weights (after the fixed share), theta_filt
   with the filtered weights (before it); pi_rec_filt; every other value of the row is that of the forecast mixture;
6. RecalledLearner.fuse_forecast keeps the weighted posterior mean, and a step clears it;
7. diag_tf_gate: gate_skip is the rule of ParticleFilter._x_gate_skip; prior_only marks the states from a restart to
   the first batch that passes the gate.
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

# one synthetic stream: the rows of batches 1-4 and 6-8 (the row of batch 5 is missing, so the row of batch 6 has no
# previous batch).  Row k is written by the state after the batch before it.
T_ROW = [1, 2, 3, 4, 6, 7, 8]
N_TRUE = [2, 3, 1, 2, 4, 5, 1]
N_DET = [2, 3, 4, 5, 2, 3, 4]
REVISIT = [0, 0, 1, 1, 1, 1, 0]
STAR = [1.1, 1.2, 1.3, 1.4, 1.6, 1.7, 1.8]              # theta* of the row's batch
HAT = [0.9, 1.0, 1.25, 1.35, 1.45, 1.75, 1.9]           # fused head: theta of the forecast
FILT = [0.95, 1.05, 1.15, 1.5, 1.55, 1.65, 1.85]        # fused head: filtered estimate of the state that writes the row
BASE = [1.0, 1.15, 1.2, 1.2, 1.5, 1.9, 1.6]             # baseline: forecast theta = filtered estimate
REV3 = [3, 4]                                           # rows with revisit == 1 and n_true in 2..4
# an M1 head on these rows.  t - n_det + 1 = 0 in rows 0-3 and 5 in rows 4-6: two stretches between restarts of the
# local learner.  Row 0: no recalled learner; rows 1 and 4: first forecast of the mixture in its stretch (start
# weights); rows 2, 3, 6: later ones; row 5: the recalled learner is gone for one batch (the weights are not touched)
M1, HARD, LOC = "SR-B-BRPC-F:e0.45:tf:M1", "SR-B-BRPC-F:e0.45:tf", "PS-B-BRPC-F"
NAN = float("nan")
M1_ON = [0, 1, 1, 1, 1, 0, 1]
M1_PF = [NAN, 0.6, 0.1, 0.9, 0.3, NAN, 0.75]            # filtered weight of the recalled learner


def _m1(alpha: float, parts, with_pf: bool = False):
    """(theta_hat, theta_filt, columns) of the M1 head as a file before commit d3d7253 holds them: both mixed with the
    forecast weights pi_rec = (1 - alpha) filtered + alpha / 2 (start weights in rows 1 and 4); parts = the hard
    head's (theta_hat, theta_filt).  with_pf: as written now, theta_filt under the filtered weights and pi_rec_filt."""
    pr = [pf if k in (1, 4) else (1.0 - alpha) * pf + alpha / 2.0 for k, pf in enumerate(M1_PF)]
    hat, filt = ([b if not on else w * x + (1.0 - w) * b for on, w, x, b in zip(M1_ON, wts, part, BASE)]
                 for wts, part in ((pr, parts[0]), (M1_PF if with_pf else pr, parts[1])))
    return hat, filt, dict(recall_on=M1_ON, pi_rec=pr, **(dict(pi_rec_filt=M1_PF) if with_pf else {}))


def _raw(path: Path, seed: int = 0, methods=None, with_filt: bool = True, rows=range(7)) -> None:
    """A raw file with the columns summarize_tf.one reads; methods: name -> (theta_hat, theta_filt) or (theta_hat,
    theta_filt, {column: values of the method's rows}).  rmse_f = 2^k and cov90 = 1 on the rev3 rows identify the rows
    of a subset from its means."""
    methods = methods or {"PS-B-BRPC-F": (BASE, BASE), "SR-B-BRPC-F:e0.45:tf": (HAT, FILT)}
    out = []
    for k in rows:                                      # as the runner writes: batch by batch, all methods of a batch
        for m, (hat, filt, *more) in methods.items():
            r = dict(seed=seed, t=T_ROW[k], n_true=N_TRUE[k], n_det=N_DET[k], revisit=REVISIT[k], theta_star=STAR[k], tau_source="bocpd",
                     local="PS-B-BRPC-F", method=m, recall_on=int(not m.startswith("PS-")), ls_joint=-0.5, rmse_f=2.0 ** k,
                     theta_hat=hat[k], cov90=float(k in REV3), phase="reset")
            if with_filt:
                r["theta_filt"] = filt[k]
            r.update({c: v[k] for c, v in (more[0] if more else {}).items()})
            out.append(r)
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out).to_csv(path, index=False)


def _val(a: pd.DataFrame, head: str, sub: str, met: str) -> float:
    x = a[(a["head"] == head) & (a.subset == sub)]
    assert len(x) == 1, (head, sub, len(x))
    return float(x[met].iloc[0])


def _exits(f) -> str:
    try:
        f()
    except SystemExit as e:
        return str(e.code)
    raise AssertionError("no SystemExit")


def test_one_alignment():
    from calib.recall.summarize_tf import one

    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "raw" / "s0_a.csv.gz"
        _raw(f)
        a = one((str(f), "cell"))
        assert set(a["head"]) == {"PS", "tf"} and set(a.subset) == {"all", "rev", "rev3", "revdet3"}
        # fused head, row by row: |FILT[k] - STAR[k - 1]|; nothing in the first row and in the row after the gap
        #   k:      0    1     2     3    4    5     6
        #   value:  -   0.05  0.05  0.2   -   0.05  0.15
        assert abs(_val(a, "tf", "all", "theta_err") - (0.05 + 0.05 + 0.2 + 0.05 + 0.15) / 5) < 1e-12
        assert abs(_val(a, "tf", "rev", "theta_err") - (0.05 + 0.2 + 0.05) / 3) < 1e-12          # rows 2, 3, 4, 5
        assert abs(_val(a, "tf", "rev3", "theta_err") - 0.2) < 1e-12        # rows 3, 4: |FILT[3] - STAR[2]| (row 2 is not rev3), none
        assert abs(_val(a, "tf", "revdet3", "theta_err") - 0.05) < 1e-12    # rows 2, 4, 5
        # forecast-time error of the same rows: |HAT[k] - STAR[k]| = 0.2 0.2 0.05 0.05 0.15 0.05 0.1
        assert abs(_val(a, "tf", "all", "theta_err_fc") - 0.8 / 7) < 1e-12
        assert abs(_val(a, "tf", "rev3", "theta_err_fc") - (0.05 + 0.15) / 2) < 1e-12
        assert abs(_val(a, "tf", "revdet3", "theta_err_fc") - (0.05 + 0.15 + 0.05) / 3) < 1e-12
        # baseline (theta_filt = theta_hat): |BASE[k] - STAR[k - 1]| = - 0.05 0 0.1 - 0.3 0.1
        assert abs(_val(a, "PS", "all", "theta_err") - 0.55 / 5) < 1e-12 and abs(_val(a, "PS", "rev3", "theta_err") - 0.1) < 1e-12
        assert abs(_val(a, "PS", "all", "theta_err_fc") - (0.1 + 0.05 + 0.1 + 0.2 + 0.1 + 0.2 + 0.2) / 7) < 1e-12
        # subset membership, read from rmse_f = 2^k and cov90 = 1 on rows 3 and 4
        for h in ("PS", "tf"):
            assert _val(a, h, "all", "rmse_f") == 127.0 / 7 and _val(a, h, "rev", "rmse_f") == (4 + 8 + 16 + 32) / 4
            assert _val(a, h, "rev3", "rmse_f") == (8 + 16) / 2 and _val(a, h, "rev3", "cov90") == 1.0
            assert _val(a, h, "revdet3", "rmse_f") == (4 + 16 + 32) / 3 and _val(a, h, "all", "cov90") == 2.0 / 7
        assert int(a.seed.iloc[0]) == 0 and a.ts.iloc[0] == "bocpd" and a.src.iloc[0] == "cell"

        # without a gap (rows 0-3): the pairs (estimate after batch s, theta* of batch s), s = 1, 2, 3
        g = Path(tmp) / "raw" / "s0_b.csv.gz"
        _raw(g, rows=range(4))
        b = one((str(g), "cell"))
        assert abs(_val(b, "tf", "all", "theta_err") - (abs(FILT[1] - STAR[0]) + abs(FILT[2] - STAR[1]) + abs(FILT[3] - STAR[2])) / 3) < 1e-12

        # a file without theta_filt: theta_hat is the filtered estimate, except for the heads that forecast with the
        # propagated posterior (":tfp"), which get no value
        o = Path(tmp) / "raw" / "s0_old.csv.gz"
        _raw(o, methods={"PS-B-BRPC-F": (BASE, None), "SR-B-BRPC-F:e0.45:tf": (HAT, None), "SR-B-BRPC-F:e0.45:tfp": (HAT, None)}, with_filt=False)
        c = one((str(o), "cell"))
        assert set(c["head"]) == {"PS", "tf", "tfp"}
        # |HAT[k] - STAR[k - 1]| = - 0.1 0.05 0.05 - 0.15 0.2
        assert abs(_val(c, "tf", "all", "theta_err") - 0.55 / 5) < 1e-12 and abs(_val(c, "tf", "rev3", "theta_err") - 0.05) < 1e-12
        assert abs(_val(c, "PS", "all", "theta_err") - 0.55 / 5) < 1e-12
        assert all(math.isnan(_val(c, "tfp", s, "theta_err")) for s in ("all", "rev", "rev3", "revdet3"))
        assert abs(_val(c, "tfp", "all", "theta_err_fc") - 0.8 / 7) < 1e-12


def test_m1_rebuild():
    from calib.recall.summarize_tf import ALPHA_M1, m1_filt_weight, one, rows

    def want(part, alpha_used, alpha_file):
        """theta_err of the M1 rows by the rule, when the file was written with alpha_file and is read with alpha_used"""
        pr = _m1(alpha_file, (part, part))[2]["pi_rec"]
        pf = [w if k in (1, 4) else (w - alpha_used / 2.0) / (1.0 - alpha_used) for k, w in enumerate(pr)]
        v = [BASE[k] if not M1_ON[k] else pf[k] * part[k] + (1.0 - pf[k]) * BASE[k] for k in range(7)]
        return [NAN if k in (0, 4) else abs(v[k] - STAR[k - 1]) for k in range(7)]          # first row, row after the gap

    def got(f):
        r = rows(str(f))
        return r[r.method == M1].theta_err.to_numpy()

    def same(a, b):
        return all((math.isnan(x) and math.isnan(y)) or abs(x - y) < 1e-12 for x, y in zip(a, b)) and len(a) == len(b)

    assert ALPHA_M1 == 0.2
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        # (A) neither theta_filt nor pi_rec_filt (the runs before the forecast option): theta_hat of the parts is
        # their filtered estimate; no meta file, so alpha = ALPHA_M1
        hat, filt, cols = _m1(0.2, (HAT, HAT))
        heads = {LOC: (BASE, BASE), HARD: (HAT, HAT), M1: (hat, filt, cols)}
        _raw(raw / "s0_a.csv.gz", methods=heads, with_filt=False)
        g = pd.read_csv(raw / "s0_a.csv.gz")
        g = g[g.method == M1].sort_values("t")
        assert same(m1_filt_weight(g, 0.2), M1_PF)
        e = want(HAT, 0.2, 0.2)
        assert same(got(raw / "s0_a.csv.gz"), e)
        # row 1 = start weights (0.6, not (0.6 - 0.1) / 0.8), row 5 = the local value, and the stored theta_hat (mixed
        # with the forecast weights) is another value in the later rows 2, 3, 6
        assert abs(e[1] - abs(0.6 * HAT[1] + 0.4 * BASE[1] - STAR[0])) < 1e-12 and abs(e[5] - abs(BASE[5] - STAR[4])) < 1e-12
        assert all(abs(abs(hat[k] - STAR[k - 1]) - e[k]) > 1e-3 for k in (2, 3, 6)) and abs(abs(hat[1] - STAR[0]) - e[1]) < 1e-12
        a = one((str(raw / "s0_a.csv.gz"), "cell"))
        assert abs(_val(a, "tf:M1", "all", "theta_err") - sum(e[k] for k in (1, 2, 3, 5, 6)) / 5) < 1e-12
        assert abs(_val(a, "tf:M1", "rev3", "theta_err") - e[3]) < 1e-12 and abs(_val(a, "tf:M1", "rev", "theta_err") - (e[2] + e[3] + e[5]) / 3) < 1e-12
        assert abs(_val(a, "tf:M1", "all", "theta_err_fc") - sum(abs(hat[k] - STAR[k]) for k in range(7)) / 7) < 1e-12       # theta_hat as stored
        assert abs(_val(a, "tf", "all", "theta_err") - 0.55 / 5) < 1e-12 and abs(_val(a, "PS", "all", "theta_err") - 0.55 / 5) < 1e-12   # the parts: as before
        # (B) theta_filt without pi_rec_filt (written between the two changes): the parts' theta_filt is mixed
        hat, filt, cols = _m1(0.2, (HAT, FILT))
        heads = {LOC: (BASE, BASE), HARD: (HAT, FILT), M1: (hat, filt, cols)}
        _raw(raw / "s0_b.csv.gz", methods=heads)
        assert same(got(raw / "s0_b.csv.gz"), want(FILT, 0.2, 0.2)) and not same(want(FILT, 0.2, 0.2), e)
        # alpha comes from the meta file of the job when there is one: a file written with alpha = 0.5
        hat5, filt5, cols5 = _m1(0.5, (HAT, FILT))
        _raw(raw / "s0_c.csv.gz", methods={LOC: (BASE, BASE), HARD: (HAT, FILT), M1: (hat5, filt5, cols5)})
        assert same(got(raw / "s0_c.csv.gz"), want(FILT, 0.2, 0.5)) and not same(want(FILT, 0.2, 0.5), want(FILT, 0.5, 0.5))
        (Path(tmp) / "meta").mkdir()
        (Path(tmp) / "meta" / "s0_c.json").write_text(json.dumps(dict(heads=[dict(name=HARD, alpha=0.05), dict(name=M1, alpha=0.5)])))
        assert same(got(raw / "s0_c.csv.gz"), want(FILT, 0.5, 0.5)) and same(want(FILT, 0.5, 0.5), want(FILT, 0.2, 0.2))
        # (C) a file with pi_rec_filt is not touched: theta_filt as stored (here a value that no rebuild gives)
        hat, filt, cols = _m1(0.2, (HAT, FILT), with_pf=True)
        odd = [x + 0.25 for x in filt]
        _raw(raw / "s0_d.csv.gz", methods={LOC: (BASE, BASE), HARD: (HAT, FILT), M1: (hat, odd, cols)})
        assert same(got(raw / "s0_d.csv.gz"), [NAN if k in (0, 4) else abs(odd[k] - STAR[k - 1]) for k in range(7)])
        _raw(raw / "s0_e.csv.gz", methods={LOC: (BASE, BASE), HARD: (HAT, FILT), M1: (hat, filt, cols)})
        assert same(got(raw / "s0_e.csv.gz"), want(FILT, 0.2, 0.2))          # and the value written now is the rebuilt one
        # no value where the file lacks a part: no hard head; a row of the hard head missing; no column pi_rec
        hat, filt, cols = _m1(0.2, (HAT, HAT))
        _raw(raw / "s0_f.csv.gz", methods={LOC: (BASE, BASE), M1: (hat, filt, cols)}, with_filt=False)
        b = one((str(raw / "s0_f.csv.gz"), "cell"))
        assert all(math.isnan(_val(b, "tf:M1", s, "theta_err")) for s in ("all", "rev", "rev3", "revdet3"))
        assert abs(_val(b, "tf:M1", "all", "theta_err_fc") - sum(abs(hat[k] - STAR[k]) for k in range(7)) / 7) < 1e-12
        assert abs(_val(b, "PS", "all", "theta_err") - 0.55 / 5) < 1e-12
        _raw(raw / "s0_g.csv.gz", methods={LOC: (BASE, BASE), HARD: (HAT, HAT), M1: (hat, filt, cols)}, with_filt=False)
        d = pd.read_csv(raw / "s0_g.csv.gz")
        d[~((d.method == HARD) & (d.t == 3))].to_csv(raw / "s0_g.csv.gz", index=False)
        assert all(math.isnan(x) for x in got(raw / "s0_g.csv.gz"))
        d.drop(columns="pi_rec").to_csv(raw / "s0_h.csv.gz", index=False)
        assert all(math.isnan(x) for x in got(raw / "s0_h.csv.gz"))
        # the M1 head of a ":tfp" head in a file without theta_filt: the hard head's filtered estimate is not there
        _raw(raw / "s0_i.csv.gz", methods={LOC: (BASE, BASE), HARD + "p": (HAT, HAT), HARD + "p:M1": (hat, filt, cols)}, with_filt=False)
        c = one((str(raw / "s0_i.csv.gz"), "cell"))
        assert all(math.isnan(_val(c, h, "all", "theta_err")) for h in ("tfp", "tfp:M1")) and abs(_val(c, "PS", "all", "theta_err") - 0.55 / 5) < 1e-12


def test_load_guard():
    from calib.recall.summarize_tf import incomplete_line, load

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "cell"
        keys = ["s0_reset_x", "s0_random_x", "s1_reset_x", "s1_random_x"]
        for k in keys[:3]:                               # the last job of the manifest has no raw file
            _raw(d / "raw" / f"{k}.csv.gz", seed=int(k[1]))
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys, launches=[])))
        msg = _exits(lambda: load(str(d), "c", 1))
        assert str(d) in msg and "1 of the 4 jobs" in msg and "s1_random_x" in msg, msg
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            X = load(str(d), "c", 1, allow_incomplete=True)
        assert buf.getvalue().startswith("WARNING") and "s1_random_x" in buf.getvalue(), buf.getvalue()
        assert len(X[(X["head"] == "tf") & (X.subset == "all")]) == 3 and sorted(int(s) for s in X.seed.unique()) == [0, 1]
        # the same text for the caller's header: folder, counts, and the seed with fewer streams (nothing is dropped)
        notes = []
        with contextlib.redirect_stdout(io.StringIO()):
            X2 = load(str(d), "c", 1, allow_incomplete=True, notes=notes)
        assert len(notes) == 1 and notes[0].startswith(f"c ({d}): 1 of the 4 jobs") and "s1_random_x" in notes[0], notes
        assert notes[0].endswith("seeds with fewer streams than the others (most: 2): seed 1: 1"), notes
        assert X2.equals(X) and incomplete_line([]) == []
        line = incomplete_line(notes + ["x"])
        assert len(line) == 1 and line[0].startswith("INCOMPLETE") and notes[0] in line[0] and line[0].endswith("; x")
        # a seed of the manifest without any file is named as well
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys + ["s2_reset_x", "s2_random_x"], launches=[])))
        notes = []
        with contextlib.redirect_stdout(io.StringIO()):
            load(str(d), "c", 1, allow_incomplete=True, notes=notes)
        assert "3 of the 6 jobs" in notes[0] and notes[0].endswith("(most: 2): seed 1: 1, seed 2: 0"), notes
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys, launches=[])))
        # with a pattern the manifest is not used: every seed must have the same number of streams (seed 0: 2, seed 1: 1)
        msg = _exits(lambda: load(str(d), "c", 1, "s*_x.csv.gz"))
        assert str(d) in msg and "different numbers of streams" in msg and "seed 1: 1" in msg, msg
        notes = []
        with contextlib.redirect_stdout(io.StringIO()):
            load(str(d), "c", 1, "s*_x.csv.gz", allow_incomplete=True, notes=notes)
        assert len(notes) == 1 and "different numbers of streams" in notes[0] and "seed 1: 1" in notes[0], notes
        # a complete folder leaves no note
        notes = []
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys[:3], launches=[])))
        assert len(load(str(d), "c", 1, allow_incomplete=True, notes=notes)) == len(X) and notes == []
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys, launches=[])))
        # no raw file at all
        (Path(tmp) / "empty" / "raw").mkdir(parents=True)
        assert "no raw file" in _exits(lambda: load(str(Path(tmp) / "empty"), "c", 1))
        assert "no raw file" in _exits(lambda: load(str(Path(tmp) / "nowhere"), "c", 1))
        assert "no raw file" in _exits(lambda: load(str(d), "c", 1, "s7_*.csv.gz", allow_incomplete=True))


def test_incomplete_header():
    """The tables of both main programs: the line INCOMPLETE below the header exactly when a folder is incomplete and
    allow_incomplete is given; the code version in the header of summarize_tf.main."""
    from calib.recall import summarize_tf, summarize_tf_cells

    def run(main, argv):
        with contextlib.redirect_stdout(io.StringIO()):
            main(argv)

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "tf_S6"                           # the cell "full, batch 6" of summarize_tf_cells
        keys = ["s0_reset_x", "s0_random_x", "s1_reset_x", "s1_random_x"]
        for k in keys[:3]:
            _raw(d / "raw" / f"{k}.csv.gz", seed=int(k[1]))
        launches = [dict(time="x", git=dict(commit="687f763f6e6cf730172320ae3688d1222a3090fb", uncommitted_changes=False))]
        (d / "profile.json").write_text(json.dumps(dict(job_keys=keys, launches=launches)))
        o = Path(tmp) / "out"
        for main, argv, name in ((summarize_tf_cells.main, ["--root", tmp], "tf_cells.md"), (summarize_tf.main, ["--S", str(d)], "tf_tables.md")):
            argv = argv + ["--out", str(o), "--workers", "1"]
            assert "1 of the 4 jobs" in _exits(lambda: run(main, argv)) and not (o / name).exists()
            run(main, argv + ["--allow_incomplete"])
            top = (o / name).read_text(encoding="utf-8").split("\n")[:8]
            inc = [x for x in top if x.startswith("INCOMPLETE")]
            assert len(inc) == 1 and "1 of the 4 jobs" in inc[0] and "seed 1: 1" in inc[0] and str(d) in inc[0], top
            assert ("full, batch 6 (" if main is summarize_tf_cells.main else "S (") in inc[0], inc
            assert top[top.index(inc[0]) - 1].startswith("Code version per cell (profile.json): ") and top[top.index(inc[0]) + 1] == "", top
        assert (o / "tf_tables.md").read_text(encoding="utf-8").split("\n")[1] == "Code version per cell (profile.json): S: 687f763"
        # the folder complete: no such line, with or without the flag
        _raw(d / "raw" / f"{keys[3]}.csv.gz", seed=1)
        for main, argv, name in ((summarize_tf_cells.main, ["--root", tmp], "tf_cells.md"), (summarize_tf.main, ["--S", str(d)], "tf_tables.md")):
            for flag in ([], ["--allow_incomplete"]):
                run(main, argv + ["--out", str(o), "--workers", "1"] + flag)
                text = (o / name).read_text(encoding="utf-8")
                assert "INCOMPLETE" not in text and "Code version per cell (profile.json): " in text.split("\n\n")[0], text[:400]


def test_ci_format():
    from calib.recall.summarize_tf import ci, code_version

    assert ci([0.1, 0.2, 0.3]) == "+0.200 [-0.048, +0.448]" and ci([0.1, 0.2, 0.3], False) == "0.200 [-0.048, 0.448]"     # as before
    # a bound that rounds to zero at 3 decimals: 4 decimals, then 5; the mean keeps 3
    assert ci([0.001, 0.003, 0.002]) == "+0.002 [-0.0005, +0.004]" and ci([0.001, 0.003, 0.002], False) == "0.002 [-0.0005, 0.004]"
    assert ci([0.0001, 0.0003, 0.0002]) == "+0.000 [-0.00005, +0.0004]"
    assert ci([1e-7, 3e-7, 2e-7]) == "+0.000 [-0.00000, +0.00000]"       # still zero at 5 decimals: the sign remains
    assert ci([0.0, 0.0, 0.0]) == "+0.000 [+0.000, +0.000]" and ci([0.0, 0.0, 0.0], False) == "0.000 [0.000, 0.000]"      # exactly zero
    # values that are not finite are left out, and the number of seeds used is shown
    assert ci([0.1, 0.2, 0.3, float("nan")]) == "+0.200 [-0.048, +0.448] (n=3)" and ci([0.1, float("inf"), 0.2, 0.3], False) == "0.200 [-0.048, 0.448] (n=3)"
    d = pd.Series({0: 1.0, 1: 2.0, 2: 3.0}) - pd.Series({0: 0.5, 1: 1.0})          # seed 2 has no partner
    assert ci(d).endswith(" (n=2)") and ci(d).startswith("+0.750 [")
    assert ci([0.1, float("nan"), float("nan")]) == "n/a" and ci([]) == "n/a" and ci([0.3]) == "n/a" and ci([float("nan")] * 3) == "n/a"

    with tempfile.TemporaryDirectory() as tmp:
        A, B = "687f763f6e6cf730172320ae3688d1222a3090fb", "1587c54" + "0" * 33
        cases = [([dict(commit=A, uncommitted_changes=False)], "687f763"),
                 ([dict(commit=A, uncommitted_changes=False)] * 2, "687f763"),
                 ([dict(commit=A, uncommitted_changes=True)], "687f763 + uncommitted changes"),
                 ([dict(commit=A, uncommitted_changes=False), dict(commit=A, uncommitted_changes=True)], "several: 687f763, 687f763 + uncommitted changes"),
                 ([dict(commit=B, uncommitted_changes=False), dict(commit=A, uncommitted_changes=False)], "several: 1587c54, 687f763"),
                 ([dict(commit=None, uncommitted_changes=None)], "unknown"), ([], "unknown")]
        for i, (gits, want) in enumerate(cases):
            d = Path(tmp) / f"c{i}"
            d.mkdir()
            (d / "profile.json").write_text(json.dumps(dict(launches=[dict(time="x", git=g) for g in gits])))
            assert code_version(str(d)) == want, (code_version(str(d)), want)
        assert code_version(str(Path(tmp) / "no_manifest")) == "unknown"


class _Emu:
    def predict(self, X, theta):
        import torch
        return torch.sin(5.0 * X[:, :1] * theta[:, 0][None, :]) + 5.0 * X[:, :1], None


def _parts():
    """Two components on 5 points: ``a`` holds posterior particles (mean 1.3), ``b`` forecast particles (mean 1.4) of
    a state whose filtered mean is 1.7."""
    import torch
    from calib.recall.predictive import freeze_expert

    X = torch.linspace(0.05, 0.95, 5, dtype=torch.float64)[:, None]
    Y = torch.sin(5.0 * 1.2 * X[:, 0]) + 5.0 * X[:, 0] + 0.1
    lw = torch.log(torch.tensor([0.25, 0.75], dtype=torch.float64))
    a = freeze_expert(torch.tensor([[1.0], [1.4]], dtype=torch.float64), lw, None, X, _Emu(), 1.0, 0.2)
    b = freeze_expert(torch.tensor([[1.1], [1.5]], dtype=torch.float64), lw, None, X, _Emu(), 1.0, 0.2, theta_filt=1.7)
    return X, Y, lw, a, b


def test_predictive_theta_filt():
    import torch
    from calib.recall.predictive import Component, Frozen, finish, freeze_calibrator, mix, mix_stats, stats, widen

    X, Y, lw, a, b = _parts()
    assert a.theta_filt is None and b.theta_filt == 1.7 and abs(a.theta_mean - 1.3) < 1e-12 and abs(b.theta_mean - 1.4) < 1e-12

    def comp(c, we):
        return Component(log_we=math.log(we), logw=c.logw, mu=c.mu, groups=c.groups, diag=c.diag, theta_mean=c.theta_mean, theta_filt=c.theta_filt)
    fr = Frozen(comps=[comp(a, 0.4), comp(b, 0.6)])
    assert abs(fr.theta_mean() - (0.4 * 1.3 + 0.6 * 1.4)) < 1e-12 and abs(fr.theta_filt() - (0.4 * 1.3 + 0.6 * 1.7)) < 1e-12
    st = stats(fr, Y)
    assert st["theta"] == fr.theta_mean() and st["theta_filt"] == fr.theta_filt() and "theta_filt" not in stats(fr, Y, joint_only=True)
    sc = finish(st, Y)
    assert sc["theta_hat"] == st["theta"] and sc["theta_filt"] == st["theta_filt"]
    assert finish({k: v for k, v in st.items() if k != "theta_filt"}, Y)["theta_filt"] == st["theta"]      # a part without the key
    # copies keep the field
    w = widen(fr, 2.0)
    assert w.comps[0].theta_filt is None and w.comps[1].theta_filt == 1.7 and stats(w, Y)["theta_filt"] == st["theta_filt"] and stats(w, Y)["theta"] == st["theta"]
    m = mix([fr], [0.0])
    assert m.comps[0].theta_filt is None and m.comps[1].theta_filt == 1.7 and abs(m.theta_filt() - fr.theta_filt()) < 1e-12
    # mixture of two normalised parts: mix_stats = stats of the mixed components
    fa, fb = Frozen(comps=[a]), Frozen(comps=[b])
    sa, sb = stats(fa, Y), stats(fb, Y)
    assert sa["theta_filt"] == sa["theta"] and abs(sb["theta"] - 1.4) < 1e-12 and abs(sb["theta_filt"] - 1.7) < 1e-12
    ms = mix_stats([(0.3, sa), (0.7, sb)])
    full = stats(mix([fa, fb], [math.log(0.3), math.log(0.7)]), Y)
    assert abs(ms["theta"] - (0.3 * 1.3 + 0.7 * 1.4)) < 1e-12 and abs(ms["theta_filt"] - (0.3 * 1.3 + 0.7 * 1.7)) < 1e-12
    assert abs(ms["theta"] - full["theta"]) < 1e-12 and abs(ms["theta_filt"] - full["theta_filt"]) < 1e-12 and abs(ms["lp"] - full["lp"]) < 1e-9
    old = {k: v for k, v in sb.items() if k != "theta_filt"}
    assert abs(mix_stats([(0.3, sa), (0.7, old)])["theta_filt"] - (0.3 * 1.3 + 0.7 * 1.4)) < 1e-12        # a part without the key
    # the recalled learner in place of a calibrator's expert (experts with masses 0.2 and 0.8; stubs of what is read)

    def expert(th, mass):
        return SimpleNamespace(log_mass=math.log(mass), delta_state=None,
                               pf=SimpleNamespace(particles=SimpleNamespace(theta=torch.tensor(th, dtype=torch.float64)[:, None], logw=lw)))
    cal = SimpleNamespace(bocpd=SimpleNamespace(experts=[expert([0.5, 0.9], 0.2), expert([2.0, 2.4], 0.8)]))
    base = freeze_calibrator(cal, X, _Emu(), 1.0, 0.2)
    assert all(c.theta_filt is None for c in base.comps) and base.theta_filt() == base.theta_mean()
    for kw in ({}, dict(base=base)):
        sub = freeze_calibrator(cal, X, _Emu(), 1.0, 0.2, substitute=(1, b), **kw)
        assert sub.comps[0].theta_filt is None and sub.comps[1].theta_filt == 1.7 and abs(sub.comps[1].log_we - math.log(0.8)) < 1e-12
        assert abs(sub.theta_mean() - (0.2 * 0.8 + 0.8 * 1.4)) < 1e-12 and abs(sub.theta_filt() - (0.2 * 0.8 + 0.8 * 1.7)) < 1e-12


def test_m1_filtered_weights():
    """Two forecasts of an M1 head through driver.head_forecast (the recalled learner's forecast is put into the
    leader's cache, so no learner is needed)."""
    from calib.recall.driver import Head, HeadSpec, head_forecast
    from calib.recall.predictive import Frozen, finish, mix_stats, stats

    X, Y, _, a, b = _parts()
    F = Y - 0.1
    fr_loc = Frozen(comps=[a])
    st_l, st_r = stats(fr_loc, Y), stats(Frozen(comps=[b]), Y)
    fr_loc._stats = st_l
    alpha = 0.2
    L = Head(HeadSpec("hard", eps=0.45, beta=1.0, m=6), rng_seed=1)
    h = Head(HeadSpec("hard:M1", eps=0.45, beta=1.0, m=6, mix="M1", alpha=alpha), rng_seed=2, leader=L)
    assert h.pi is None and h.pi_filt is None

    def row(head):
        return head_forecast(head, None, fr_loc, 0, X, Y, F, None, 1.0, 0.2)
    r = row(h)                                           # no recalled learner: the local forecast
    assert r["recall_on"] == 0 and r["theta_filt"] == st_l["theta_filt"] and math.isnan(r["pi_rec"]) and math.isnan(r["pi_rec_filt"])
    L.learner = object()
    L._fc = dict(key=fr_loc, stats=st_r, full=finish(st_r, Y, F))
    h.pi = np.array([0.3, 0.7])                          # start weights of the segment
    hard = row(L)
    assert hard["recall_on"] == 1 and hard["theta_hat"] == st_r["theta"] and hard["theta_filt"] == st_r["theta_filt"] and math.isnan(hard["pi_rec_filt"])
    assert abs(hard["theta_hat"] - 1.4) < 1e-12 and abs(hard["theta_filt"] - 1.7) < 1e-12

    def bayes(pr):                                       # P(recalled | batch) from the forecast weight pr
        return pr * math.exp(st_r["lp"]) / ((1.0 - pr) * math.exp(st_l["lp"]) + pr * math.exp(st_r["lp"]))
    pr, pf = 0.7, 0.7                                    # forecast and filtered weight of the recalled learner
    for step in range(3):
        pi = h.pi.copy()
        r = row(h)
        want = finish(mix_stats([(float(pi[0]), st_l), (float(pi[1]), st_r)]), Y, F)        # the forecast mixture, as before the change
        assert all(r[k] == v for k, v in want.items() if k != "theta_filt"), step
        assert r["recall_on"] == 1 and r["pi_rec"] == pi[1] and abs(r["pi_rec"] - pr) < 1e-12 and abs(r["pi_rec_filt"] - pf) < 1e-12, step
        assert abs(r["theta_hat"] - ((1.0 - pr) * 1.3 + pr * 1.4)) < 1e-12, step
        assert abs(r["theta_filt"] - ((1.0 - pf) * 1.3 + pf * 1.7)) < 1e-12, step
        if step:                                         # after an update the two weights differ, and so do the two mixtures
            assert abs(pf - pr) > 1e-3 and abs(r["theta_filt"] - want["theta_filt"]) > 1e-4, step
        else:
            assert r["pi_rec_filt"] == r["pi_rec"] and abs(r["theta_filt"] - want["theta_filt"]) < 1e-12
        pf = bayes(pr)                                   # the update of this batch ...
        pr = (1.0 - alpha) * pf + alpha / 2.0            # ... and the fixed share for the next forecast
        assert abs(h.pi_filt[1] - pf) < 1e-12 and abs(h.pi[1] - pr) < 1e-12 and abs(h.pi_filt.sum() - 1.0) < 1e-12, step
    h.reset_segment()
    assert h.pi is None and h.pi_filt is None


def test_fuse_forecast_mean():
    import torch
    from calib.particles import ParticleSet
    from calib.recall.learner import RecalledLearner

    g = torch.Generator().manual_seed(3)
    th = torch.rand(50, generator=g, dtype=torch.float64) * 3.0
    lw = torch.randn(50, generator=g, dtype=torch.float64)                 # unequal weights, not normalised
    w = torch.softmax(lw, 0)
    post = float((w * th).sum())
    obj = RecalledLearner.__new__(RecalledLearner)
    obj.pf = SimpleNamespace(particles=ParticleSet(theta=th[:, None].clone(), logw=lw.clone()))
    draws = torch.rand(50, generator=g, dtype=torch.float64) * 3.0
    obj.fuse_forecast(draws)
    new = obj.pf.particles.theta[:, 0]
    assert abs(obj.theta_post_mean - post) < 1e-12 and abs(post - float(th.mean())) > 1e-3         # the weighted mean
    assert torch.equal(torch.sort(new).values, torch.sort(draws).values) and abs(float((w * new).sum()) - post) > 1e-3
    assert torch.allclose(obj.pf.particles.weights(), w)                    # the weights are not touched
    # a step makes a new posterior: the kept mean is cleared, and only a fuse_forecast after the step sets it again
    seen = []
    obj.delta_state = SimpleNamespace(append=lambda X, Y, theta, emulator: seen.append(theta))
    obj.skip_pf_once = True
    obj.step(None, None, None, 1.0, 0.2)
    assert obj.theta_post_mean is None and len(seen) == 1
    obj.fuse_forecast(draws)
    assert abs(obj.theta_post_mean - float((w * new).sum())) < 1e-12
    assert RecalledLearner(obj.pf, obj.delta_state).theta_post_mean is None        # from construction


def test_gate_marking():
    import torch
    from calib.pf import ParticleFilter
    from calib.recall.diag_tf_gate import gate_skip, prior_only

    pf = SimpleNamespace(config=SimpleNamespace(theta_gate_x=(0.0, 1.0)))
    rng = np.random.default_rng(0)
    xs = [rng.uniform(lo, lo + w, n) for lo, w, n in zip(rng.uniform(0, 0.6, 200), rng.uniform(0.3, 1.0, 200), rng.choice([6, 10, 20, 40], 200))]
    xs = [np.clip(x, 0.0, 1.0) for x in xs] + [np.array([0.0, 0.25, 0.5, 0.75]), np.array([0.1, 0.3, 0.6, 1.0]), np.array([0.0, 0.2499, 0.5, 1.0]),
                                                 np.array([0.1, 0.3, 0.6, 0.7499])]
    got = [gate_skip(x, 0.0, 1.0) for x in xs]
    assert got == [ParticleFilter._x_gate_skip(pf, torch.tensor(x, dtype=torch.float64)[:, None]) for x in xs]
    assert got[-4:] == [False, False, True, True] and 40 < sum(got) < 180          # both outcomes occur among the random batches
    #            batch  0  1  2  3  4  5  6  7  8  9      restarts at 4 and 7; batch 0 starts the first learner
    skip = np.array([1, 1, 0, 1, 1, 1, 0, 0, 1, 0], bool)
    assert prior_only(skip, [4, 7]).tolist() == [True, True, False, False, True, True, False, False, False, False]
    assert prior_only(skip, []).tolist() == [True, True] + [False] * 8 and prior_only(skip, [8]).tolist() == [True, True] + [False] * 6 + [True, False]


if __name__ == "__main__":
    test_one_alignment()
    print("theta_err is state-aligned; first row and gap without value; subsets; fallback without theta_filt")
    test_m1_rebuild()
    print("file without pi_rec_filt: M1 rows rebuilt with the filtered weights (start, later, recall off; alpha); no value without the parts")
    test_load_guard()
    print("load stops on a missing job, on unequal streams per seed and on an empty folder; allow_incomplete warns and notes")
    test_incomplete_header()
    print("both main programs write the line INCOMPLETE below the header only for an incomplete folder; code version in the header")
    test_ci_format()
    print("ci: bounds near zero keep their sign, dropped seeds are marked; code_version reads the launches")
    test_predictive_theta_filt()
    print("theta_filt travels through Frozen, stats, finish, mix_stats, mix, widen and freeze_calibrator(substitute)")
    test_m1_filtered_weights()
    print("M1 rows: theta_hat with the forecast weights, theta_filt with the filtered weights; pi_rec_filt")
    test_fuse_forecast_mean()
    print("fuse_forecast keeps the weighted posterior mean; a step clears it")
    test_gate_marking()
    print("diag_tf_gate: the gate rule of the particle filter; prior-only states from a restart to the first batch that passes")
