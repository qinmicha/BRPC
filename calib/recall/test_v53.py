"""Checks of the v5.3 diagnostic (specification docs/notes/v53_spec.md): the row splits and synthetic responses of dim_real.py,
the calibration record of dim_borrow.py, the launcher and summarize_v53.py.  Run from the repository root:

    python -m calib.recall.test_v53                  # or the named ones: ... t_splits t_readings

One line per check; exits 1 on the first failure; about a minute.  t_defaults runs the code before v5.3 (commit 942ba24)
beside this one: a copy made with git archive, or the folder BRPC_V52_DIR.  The seeds (900 and up) and split ids are not the
study's."""
from __future__ import annotations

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

import numpy as np

from . import dim_borrow as B
from . import dim_real as R
from . import dim_screen as D
from . import summarize_v53 as Z
from .test_dim_borrow import ok
from .test_dim_borrow_v52 import strip

BEFORE = "942ba24"
V = "floor|none"
RP = "plant1-replay"
LAUNCHER = D.ROOT / "figs/recall/logs/s03_v53_run.sh"
MAIN = "--real plant1-replay --real_batch 20 --seeds 999 --s2 floor --particles 96 --M_query 96 --horizon 6"


def refused(f, *words) -> bool:
    """f() stops with a message that holds the words."""
    try:
        with redirect_stdout(io.StringIO()):
            f()
    except SystemExit as e:
        return all(w in str(e) for w in words)
    return False


def stream(name, B_rows, seed=999, **kw):
    return R.make_real_stream(name, seed, B_rows, **kw)


def cli(args: str) -> tuple:
    """(record, printed text) of a dim_screen command line."""
    with tempfile.TemporaryDirectory() as td, redirect_stdout(io.StringIO()) as out:
        D.main(args.split() + ["--json", f"{td}/r.json"])
        return json.loads(Path(td, "r.json").read_text(encoding="utf-8")), out.getvalue()


# ------------------------------------------------------------------------------------------------ old runs unchanged
def t_defaults():
    """Without the new options: every batch, the JSON and the printed text of the code at BEFORE (run times apart)."""
    against(BEFORE, [MAIN + " --borrow v52",
                     "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 96 --M_query 96 --horizon 3"], "BRPC_V52_DIR")


def against(before: str, jobs: list, env_dir: str) -> None:
    """The command lines jobs and five streams of seed 998 with the code at commit before (a copy made with git archive, or
    the folder named by the variable env_dir) and with this tree: batches, JSON and printed text equal (run times apart)."""
    code = ("import hashlib, json, sys\nfrom calib.recall import dim_real as R, dim_screen as D\nprint(D.__file__)\nh = []\n"
            "for n, b in (('plant0', 4), ('plant1', 4), ('plant1', 20), ('plant1-replay', 4), ('plant1-replay', 20)):\n"
            "    st = R.make_real_stream(n, 998, b)\n"
            "    f = lambda c: [c['x'].tobytes(), c['y'].tobytes(), c['th'].tobytes(), c['rows'], c['seg'], c['reg'], c['N'], c['n_in_seg']]\n"
            "    h.append(hashlib.sha256(repr([[f(c) for c in st.batches], st.segments, st.label, st.info]).encode()).hexdigest())\n"
            "print(json.dumps(h))\n"
            "for i, a in enumerate(json.loads(sys.argv[1])):\n    print('job', i); D.main(a.split() + ['--json', f'r{i}.json'])")
    with tempfile.TemporaryDirectory() as td:
        old = Path(os.environ[env_dir]) if os.environ.get(env_dir) else Path(td) / "tree"
        if not old.exists():
            old.mkdir()
            tar = subprocess.run(["git", "-C", str(D.ROOT), "archive", before, "calib", D.TUNED, "physical_data.csv",
                                  "factory_aggregated.npz", "nn_std.bundle.joblib"], stdout=subprocess.PIPE, check=True)
            subprocess.run(["tar", "-x", "-C", str(old)], input=tar.stdout, check=True)
        ps = []
        for nm, root in (("old", old), ("new", D.ROOT)):
            (Path(td) / nm).mkdir()
            ps.append(subprocess.Popen([sys.executable, "-c", code, json.dumps(jobs)], cwd=Path(td) / nm, text=True,
                                       stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE,
                                       env=dict(os.environ, PYTHONPATH=str(root), OMP_NUM_THREADS="1")))
        outs = [p.communicate() for p in ps]
        if any(p.returncode for p in ps):
            print("\n".join(e[-1500:] for _, e in outs))
        L = [o.splitlines() for o, _ in outs]
        ok("both codes ran, each from its own tree", not any(p.returncode for p in ps)
           and old.resolve() != D.ROOT.resolve()
           and [Path(x[0]).resolve().parents[2] for x in L] == [old.resolve(), D.ROOT.resolve()])
        ok(f"five streams: batches (x, y, theta, rows, labels), segments, label and info = the code at {before}, bit for bit",
           L[0][1] == L[1][1] and len(set(json.loads(L[0][1]))) == 5)
        for i, a in enumerate(jobs):
            x, y = (json.loads((Path(td) / w / f"r{i}.json").read_text(encoding="utf-8")) for w in ("old", "new"))
            ok(f"JSON of a default run ({' '.join(a.split()[:5])} ... {' '.join(a.split()[-4:])}) = the code at {before}, key "
               "order included", json.dumps(strip(x)) == json.dumps(strip(y)), f"{len(json.dumps(strip(x)))} characters")
        txt = [re.sub(r"(seconds |; )[\d.]+( s\))?", r"\1T\2", "\n".join(x[2:])) for x in L]
        ok("... and the printed text", txt[0] == txt[1] and txt[0].count("MAE") > 20)


# ------------------------------------------------------------------------------------------------ rows and responses
def positions(st) -> dict:
    """{(level, position in the level): row}, from the segments: the k-th visit of a level is its chunk k."""
    B_rows, name = st.info["batch"], st.info["name"]
    out, vis = {}, {}
    for s in st.segments:
        k = vis[s["reg"]] = vis.get(s["reg"], -1) + 1
        p0 = 0 if name == "plant1" else {20: (0, 120), 4: (0, 50, 100, 150)}[B_rows][k]
        rows = [r for b in st.batches[s["tau"]:s["tau"] + s["len"]] for r in b["rows"]]
        out.update({(s["reg"], p0 + i): r for i, r in enumerate(rows)})
    return out


def t_splits():
    K, o20, o4 = 901, stream(RP, 20), stream(RP, 4)
    P0 = positions(o20)
    ok("today's 20-row replay: position p of level l is row 200 l + p", len(P0) == 1200
       and all(r == 200 * l + p for (l, p), r in P0.items()))
    for split, a, b in (("hist", 0, 120), ("rev", 120, 200), ("both", 0, 200)):
        st = stream(RP, 20, row_split=split, split_id=K)
        P = positions(st)
        hand = {}
        for l in range(6):
            pm = np.random.default_rng([53, K, l]).permutation(b - a)
            hand.update({(l, p): 200 * l + (a + int(pm[p - a]) if a <= p < b else p) for p in range(200)})
        ok(f"{split}: positions {a}-{b - 1} of every level permuted by default_rng([53, K, level]), the others as today",
           P == hand
           and sum(P[k] != P0[k] for k in P) > 0.9 * 6 * (b - a))
        ok("... every row at most once, within its level; theta, segments, label unchanged",
           len(set(P.values())) == len(P) and all(r // 200 == l for (l, _), r in P.items()) and st.segments
           == o20.segments
           and st.label == o20.label and all(np.array_equal(x["th"], y["th"]) and x["reg"] == y["reg"]
                                             for x, y in zip(st.batches, o20.batches)))
        rev = [s["revisit"] for s in st.segments]
        same = [np.array_equal(x["x"], y["x"]) and np.array_equal(x["y"], y["y"])
                for x, y in zip(st.batches, o20.batches)]
        ok("... the batches of the first visits (chunk 0) / revisits (chunk 1) that stay as today, number for number",
           all(e == ((split == "rev") if not rev[x["seg"]] else (split == "hist")) for e, x in zip(same, st.batches)))
        X = R.plant_frame(1)[list(R.X_COLS)].to_numpy(float)
        ok("... x and y are those of the named rows", all(np.array_equal(b_["x"], R.emulator().x_s(X[b_["rows"]]))
                for b_ in st.batches)
           and {r: v for b_ in st.batches for r, v in zip(b_["rows"], b_["y"])}
           == {r: v for b_ in o20.batches for r, v in zip(b_["rows"], b_["y"])})
    P20, P4, N4 = (positions(stream(n, b, row_split="both", split_id=K)) for n, b in ((RP, 20), (RP, 4), ("plant1", 4)))
    ok("both: the same K gives the same permutation at 4 and 20 rows and for plant1", len(P4) == 1152 and len(N4) == 1200
       and all(P20[k] == r for k, r in P4.items()) and N4 == P20)
    ok("... whatever the stream seed; another K, another permutation", P20
       == positions(stream(RP, 20, seed=998, row_split="both", split_id=K))
       and sum(P20[k] != r for k, r in positions(stream(RP, 20, row_split="both", split_id=K + 1)).items()) > 1100)
    i = stream(RP, 4, row_split="both", split_id=K).info
    ok("info: split, id, response, no synthetic flag; nothing new in today's info",
       (i["row_split"], i["split_id"], i["response"], i["synthetic_response"]) == ("both", K, "real", False)
       and "row_split" not in o4.info)


def t_refusals():
    bad = [(RP, 4, dict(row_split="hist", split_id=1), "20 rows"), (RP, 10, dict(row_split="rev", split_id=1), "20 rows"),
           ("plant1", 20, dict(row_split="hist", split_id=1), "plant1-replay"),
           ("plant1", 4, dict(row_split="rev", split_id=1), "plant1-replay"),
           ("plant0", 4, dict(row_split="both", split_id=1), "plant0"),
           ("plant0", 4, dict(response="emu", split_id=1), "plant0"),
           (RP, 20, dict(row_split="both"), "--split_id"), (RP, 20, dict(response="emu"), "--split_id"),
           (RP, 20, dict(split_id=3), "--split_id"),
           (RP, 20, dict(row_split="both", split_id=-1), ">= 0"),
           (RP, 20, dict(row_split="all", split_id=1), "orig, hist, rev, both"),
           (RP, 20, dict(response="fake", split_id=1), "real, emu")]
    no = [x for x in bad if not refused(lambda: stream(x[0], x[1], **x[2]), x[3])]
    ok(f"{len(bad)} combinations without a meaning refused, each with its reason", not no, str(no) if no else "")
    ok("command line: --row_split / --response / --split_id without --real, --calib without --real or --borrow",
       all(refused(lambda: D.main(a.split()), w) for a, w in (
           ("--row_split both --split_id 1", "--real"), ("--response emu", "--real"), ("--split_id 1", "--real"),
           ("--calib --borrow original", "--calib"), ("--calib --real plant1", "--calib"))))


def t_emu():
    K, emu = 902, R.emulator()
    arms = [(RP, 20, "both"), (RP, 4, "both"), ("plant1", 4, "both"), (RP, 20, "hist"), (RP, 20, "orig")]
    Y, real = [], {r: v for b in stream("plant1", 4).batches for r, v in zip(b["rows"], b["y"])}
    for n, b, split in arms:
        st, ref = (stream(n, b, row_split=split, split_id=K, response=r) if (split, r) != ("orig", "real")
                   else stream(n, b) for r in ("emu", "real"))
        Y.append({r: v for c in st.batches for r, v in zip(c["rows"], c["y"])})
        good = all(np.array_equal(p["x"], q["x"]) and p["rows"] == q["rows"] and np.array_equal(p["th"], q["th"])
                   for p, q in zip(st.batches, ref.batches))
        e = np.concatenate([c["y"] - st.fam.ysim(c["x"], c["th"][None, :])[0] for c in st.batches])
        ok(f"emu, {n} {b} rows, {split}: x, theta*, rows and label of the real arm; y - y_sim(x, theta*) has mean 0, sd 0.10; flagged",
           good and st.label == ref.label and abs(e.mean()) < 0.01 and abs(e.std() - 0.10) < 0.006
           and st.info["synthetic_response"] is True,
           f"mean {e.mean():+.4f}, sd {e.std():.4f}")
    e = 0.10 * np.random.default_rng([54, K]).standard_normal(1200)
    th = R.plant_frame(1)["CustomerLbd_min"].to_numpy(float)
    x = emu.x_s(R.plant_frame(1)[list(R.X_COLS)].to_numpy(float))
    ok("a row has the same y in every arm, batch size and stream, number for number",
       all(v == Y[2][r] for y in Y for r, v in y.items()) and len(Y[2]) == 1200)
    ok("... = y_sim of that row alone + 0.10 x the row's draw of default_rng([54, K])",
       max(abs(Y[2][r] - emu.y_sim(x[r:r + 1], emu.theta_s(th[r:r + 1]))[0, 0] - e[r]) for r in range(0, 1200, 7)) < 1e-5)
    ok("... not the real response; another K, other noise", np.mean([abs(Y[2][r] - real[r]) for r in real]) > 0.05
       and Y[2] != {r: v for b in stream("plant1", 4, split_id=K + 1, response="emu").batches
                    for r, v in zip(b["rows"], b["y"])})


# ------------------------------------------------------------------------------------------------ calibration
def t_laws():
    """wquantile, pit and law_stats against loops over the particles."""
    rng, n = np.random.default_rng(1), 0
    for rep in range(300):
        M = int(rng.integers(1, 40))
        x = rng.normal(size=M).round(1 if rep % 2 else 8)                # every other set with ties
        w = np.where(rng.random(M) < 0.3, 0.0, rng.random(M)) + (np.arange(M) == 0) * 1e-3
        v = float(x[rng.integers(M)]) if rep % 3 else float(rng.normal())
        for q in (0.0, 0.025, 0.4, 0.975, 1.0):
            hand = next(a for a in sorted(x) if sum(u for u, b in zip(w, x) if b <= a) >= q * sum(w) - 1e-12)
            n += float(B.wquantile(x, w, q)) != hand and q > 0
        p = sum(u * (1.0 if a < v else 0.5 if a == v else 0.0) for a, u in zip(x, w)) / sum(w)
        m = sum(a * u for a, u in zip(x, w)) / sum(w)
        sd = math.sqrt(sum(u * (a - m) ** 2 for a, u in zip(x, w)) / sum(w))
        s = B.law_stats(x, 3.0 * w, v, scale=8.0, zero=15.0)
        lo, hi = (float(B.wquantile(x, w, q)) for q in (0.025, 0.975))
        n += abs(B.pit(x, w,
                       v) - p) > 1e-12 or abs(s["pit"] - p) > 1e-6 or abs(s["mean"] - 15 - 8 * m) > 2e-6 or abs(s["sd"] - 8 * sd) > 2e-6
        n += s["cov"] != int(lo <= v <= hi) or abs(s["q025"] - 15 - 8 * lo) > 1e-6 or abs(s["q975"] - 15 - 8 * hi) > 1e-6
    ok("weighted quantiles, PIT with half ties, mean, sd, coverage = loops over the particles (300 random sets, ties, zero weights)", n == 0)
    x, w = np.arange(1000) / 1000.0, np.full(1000, 1e-3)
    ok("equal weights: the 25th and the 975th of 1000 particles, whatever the rounding of the cumulative sum",
       B.wquantile(x, w, (0.025, 0.975)).tolist() == [0.024, 0.974])
    e = math.nextafter(1.0, 2.0)
    ok("a truth one rounding step off a particle is a tie", B.pit([0.0, 1.0], [0.5, 0.5], e) == 0.75
       and B.law_stats(np.array([0.0, 1.0]), [0.5, 0.5], e)["cov"] == 1)


def t_calib_run():
    rules = " --borrow " + " ".join(Z.RULES)
    (a, ta), (b, tb) = cli(MAIN + rules), cli(MAIN + rules + " --calib --sources flat")
    c = b["borrow"].pop("calib")
    a["borrow"].pop("seconds"), b["borrow"].pop("seconds")
    ok("--calib (with --sources flat) changes no estimate and no other number of the rules",
       json.dumps(a["borrow"]) == json.dumps(b["borrow"]) and a["queries"] == b["queries"] and a["res"][V]["flat"]
       == b["res"][V]["flat"])
    ok("no calibration record without --calib", "95% interval" in tb and "95% interval" not in ta and list(c["res"][V])
       == [r for r in Z.RULES if r in B.CALIB_RULES])
    n, res = len(b["queries"]["n"]), b["borrow"]["res"][V]
    ok("minutes: |law mean - theta*| is the rule's error, per query and rule", all(len(x["mean"]) == n and np.allclose(
        np.abs(np.array(x["mean"]) - c["theta"]), res[r]["mae"], atol=2e-6) for r, x in c["res"][V].items())
        and set(c["theta"]) <= {5., 10., 15., 20., 25., 30.})
    ok("... and at the queries without history", np.allclose(np.abs(np.array(c["no_hist"][V]["mean"]) - 5.0 * (1
            + b["real_info"]["labels"][0])),
                                                             b["borrow"]["no_hist"]["res"][V]["mae"], atol=2e-6))
    ok("where a rule does not fire its law is flat's", all(c["res"][V]["original"][k][i] == c["res"][V]["flat"][k][i]
       for i, f in enumerate(res["original"]["fired"]) if not f for k in B.CALIB_KEYS)
       and not all(res["original"]["fired"]))
    # the laws themselves, recomputed beside the screen
    S, st = D.load_settings(), stream(RP, 20)
    bw = B.Borrow(list(Z.RULES), calib=True)
    orig, log = bw.entrance_laws, []
    bw.entrance_laws = lambda fs, tau, ents: (orig(fs, tau, ents), log.append((fs, tau, list(ents))))[0]
    D.screen_stream(st, S, M=96, horizon=6, s2_modes=("floor",), cov_modes=("none",), seed=999, phase="real",
                    sources=("flat",), M_query=96, borrow=bw)
    ok("the entrance laws: every eligible batch of every closed segment (here the first batch of each first chunk), the level's truth",
       c["laws"]["pos"] == [0] * 6 and sorted(c["laws"]["reg"]) == list(range(6)) and c["laws"]["theta"]
       == [5.0 * (r + 1) for r in c["laws"]["reg"]]
       and [a for _, _, e in log for a in e] == [s["tau"] for s in st.segments if not s["revisit"]])
    pf, mu, sd, good = log[0][0][V][0], st.fam.emu.theta_mu, st.fam.emu.theta_sd, True
    for i, a_ in enumerate([a for _, _, e in log for a in e]):
        th, w = pf.smo[a_]
        t, x, e = st.batches[a_]["th"][0], th[:, 0], c["entrance"][V]
        good &= abs(e["mean"][i] - (mu
                                    + sd * float(w @ x))) < 2e-6 and abs(e["pit"][i] - float(w[x < t - 1e-12].sum())) < 2e-6
        good &= abs(e["q975"][i] - (mu + sd * next(v for v in np.sort(x) if w[x <= v].sum() >= 0.975 - 1e-12))) < 2e-6
    ok("... the fuser's smoothed laws, number for number", good)
    good = True
    for i in (0, n // 2, n - 1):
        tau, t = (b["queries"][k][i] for k in ("tau", "t"))
        rng = np.random.default_rng([999, b["sid"], t, D.T_FILTER])
        th, w, _ = pf.filter_from(pf.prior_sample([], [], S["wflat"], True, 96, rng), tau, t, rng)
        s = B.law_stats(th[:, 0], w, float(st.batches[t]["th"][0]), sd, mu)
        good &= all(s[k] == c["res"][V]["flat"][k][i] for k in B.CALIB_KEYS)
    ok("flat's law = the particles of the screen's flat filter after batch t", good)
    top = [i for i, v in enumerate(c["laws"]["theta"]) if v == 30.0]
    ok("theta* = 30 min is the upper edge of the box: its equal-tailed interval misses it",
       all(c["entrance"][V]["cov"][i] == 0
       and c["entrance"][V]["pit"][i] > 0.99 for i in top) and len(top) == 1 and abs(st.fam.prior_min[1] - 30.0) < 1e-12)
    # common random numbers: what an arm leaves alone stays number for number
    h, r = (cli(MAIN + rules + f" --calib --sources flat --row_split {x} --split_id 903")[0] for x in ("hist", "rev"))
    rev = np.array(b["queries"]["visit"]) == "rev"
    f = lambda x, rl: np.array(x["borrow"]["res"][V][rl]["mae"])
    ok("all arms share the random numbers of a seed: hist leaves flat's revisits, rev leaves the first visits and the entrance laws as today",
       h["sid"] == r["sid"] == b["sid"] and h["label"] == b["label"]
       and np.array_equal(f(h, "flat")[rev], f(b, "flat")[rev])
       and not np.array_equal(f(h, "original")[rev], f(b, "original")[rev])
       and np.array_equal(f(r, "flat")[~rev], f(b, "flat")[~rev])
       and r["borrow"]["calib"]["entrance"] == c["entrance"] and h["borrow"]["calib"]["entrance"] != c["entrance"])
    e, te = cli(MAIN + " --row_split both --split_id 904 --response emu --sources flat")
    ok("the printed header and real_info name split, id and the SYNTHETIC RESPONSE",
       "row split both, id 904, response emu [SYNTHETIC RESPONSE]" in te
       and e["real_info"]["synthetic_response"] is True and "row split" not in ta and e["label"] == b["label"])


# ------------------------------------------------------------------------------------------------ launcher
def sandbox(root: Path, launcher: Path):
    """The launcher in a copy of the folders under root with a stand-in for python that writes its arguments as the JSON and
    fails (exit 3) a run whose arguments hold $STUB_FAIL; returns go(fail, **env) -> the finished process."""
    (root / "figs/recall/logs").mkdir(parents=True), (root / ".venv/Scripts").mkdir(parents=True)
    shutil.copy(launcher, root / "figs/recall/logs")
    py = root / ".venv/Scripts/python"
    py.write_text('#!/bin/bash\n[ "$1" = -c ] && exit 0\ncase "$*" in *"$STUB_FAIL"*) exit 3 ;; esac\n'
                  'for a in "$@"; do f=$a; done\necho "$*" > "$f"\n', encoding="utf-8")
    py.chmod(0o755)

    def go(fail="no such run", **env):
        return subprocess.run(["/bin/bash", str(root / "figs/recall/logs" / launcher.name)], capture_output=True, text=True,
                              env=dict(os.environ, STUB_FAIL=fail, **env))
    return go


def t_launcher():
    """The launcher in a copy of the folders with a stand-in for python that writes its arguments as the JSON."""
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s03_v53_run.sh is not here (figs/ is not in the repository)")
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = sandbox(root, LAUNCHER)
        out, log = root / Z.DIR, root / "figs/recall/logs/s03_v53_run.log"
        rc = go(fail="A2_s1041_k17.json", BRPC_V53_ARMS="A0 A2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (a, _, _), n in Z.runs().items() if a in ("A0", "A2")}
        ok("BRPC_V53_ARMS: the runs of those arms; a failed run is logged MISSING and gives exit code 1",
           rc == 1 and want - got == {"A2_s1041_k17"} and got < want and "DONE A2_s1041_k17 rc=3" in log.read_text()
           and log.read_text().count("MISSING") == 1)
        keep = (out / "A0_s1040.json").stat().st_mtime_ns
        rc = go().returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        ok("all arms: the 213 runs of the specification, finished ones skipped, exit code 0", rc == 0 and set(got)
           == set(Z.runs().values())
           and len(got) == 213 and (out / "A0_s1040.json").stat().st_mtime_ns == keep
           and log.read_text().count("DONE A2_s1041_k17") == 2)
        bad = []
        for (a, s, k), n in Z.runs().items():
            p, b, split, resp = Z.ARMS[a]
            w = (f"-m calib.recall.dim_screen --real {p} --real_batch {b} --row_split {split} --response {resp} "
                 + (f"--split_id {k} " if k is not None
                 else "")
                 + f"--seeds {s} --s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --borrow "
                 + " ".join(Z.RULES) + f" --calib --json {Z.DIR}/{n}.json")
            bad += [n] if got[n].strip() != w else []
        ok("... each with its arm, seed, split id and the settings", not bad, " ".join(bad[:3]))
        r = go(BRPC_V53_ARMS="A3 A9")
        ok("an unknown arm: nothing started", r.returncode == 1 and "A9" in r.stderr and log.read_text().count("START")
           == 2)


# ------------------------------------------------------------------------------------------------ summary
def t_readings():
    sd = lambda *x: dict(zip(Z.SEEDS, x))
    g = [(sd(-.1, .05, .05), 0.0), (sd(-.1, .05, .04), -0.01 / 3), (sd(.1, .2, .3), 0.2), (sd(.1, -.01, .3), 0.13)]
    up, no = sd(.1, .2, .3), "the failure does not reproduce on these seeds"
    ok("Q1: not structural (mean D <= 0, also 0), structural (all seeds > 0), undecided",
       [Z.q1(d, up)["verdict"] for d, _ in g] == ["not structural", "not structural", "structural", "undecided"]
       and all(abs(Z.q1(d, up)["D"] - m) < 1e-9 for d, m in g) and Z.q1(sd(.1, 0., .3), up)["verdict"] == "undecided")
    ok("Q1 with a seed of A0 at D <= 0: the failure does not reproduce, for structural and not structural; undecided stays",
       all([Z.q1(d, a0)["verdict"] for d, _ in g] == [no, no, no, "undecided"] for a0 in (sd(.1, 0., .3), sd(.5, .5, -.01)))
       and [Z.q1(d, sd(.1, 0., .3))["a3"] for d, _ in g] == ["not structural"] * 2 + ["structural", "undecided"])
    one, src = (lambda x: sd(x, x, x)), lambda a, b, d0=sd(2., 3., 4.): Z.q1_source(d0, one(a), one(b))
    ok("Q1 source, E0 = 3: history driven (r1 <= 1/3, r2 >= 1/3 + r1), revisit driven (the mirror image), else both / undecided",
       [src(a, b)["verdict"][:3] for a, b in ((0., 3.), (.9, 2.), (.9, 1.8), (1.1, 3.), (-.6, .5), (-.6, .3), (3., 0.), (2., .9),
                                              (1.8, .9), (3., 1.1), (.5, -.6), (.3, -.6), (3., 3.), (0., 0.), (1.5, 1.5))]
       == ["his", "his", "bot", "bot", "his", "bot", "rev", "rev", "bot", "bot", "rev", "bot", "bot", "bot", "bot"])
    x = Z.q1_source(sd(2., 3., 4.), sd(0., .3, .6), sd(1., 2., 3.))
    ok("Q1 source: ratios of the means over the seeds; not readable with a seed of A0 at D <= 0 at 5 min",
       np.allclose([x["E0"], x["r1"], x["r2"]], [3, .1, 2 / 3]) and x["verdict"] == "history driven"
       and all(y["verdict"] == "not readable" and math.isnan(y["r1"]) and math.isnan(y["r2"])
               for y in (src(0., 3., sd(2., 0., 4.)), src(0., 3., sd(5., 5., -1.)))))
    ok("Q2: not read, the emulator's mismatch, the method itself, undecided", [Z.q2(d, x)["verdict"] for d, x in
       ((g[2][0], False), (g[1][0], True), (g[0][0], True), (g[2][0], True), (g[3][0], True))]
       == ["not read", "the emulator's mismatch", "the emulator's mismatch", "the method itself", "undecided"])
    ok("Q3: mismatch (A3 < 0.85, A4 >= 0.90), likelihood (both < 0.85), undecided (A4 in between), neither (A3 >= 0.85)",
       [Z.q3(a, b)[:5] for a, b in ((.84, .90), (.84, .84), (.84, .85), (.84, .8999), (.85, .95), (.85, .87), (.95, .80))]
       == ["misma", "the l", "undec", "undec", "neith", "neith", "neith"])
    m = lambda ratio, D_: dict(ratio=ratio, D=D_)
    base = {a: {"original": m(1.1, d), "sgate:8": m(1, 0), "wflat:0.1": m(1.02, 0), "wflat:0.25": m(1.02, 0)}
            for a, d in (("A3", .04), ("A5", -.09), ("A7", Z.NAN))}

    def but(**kw):                              # kw: A3_w1 = (ratio, D) of wflat:0.1, _w25 of wflat:0.25
        M = {a: dict(x) for a, x in base.items()}
        for k, v in kw.items():
            M[k[:2]]["wflat:0.1" if k.endswith("w1") else "wflat:0.25"] = m(*v)
        return Z.q4(M)
    x = but()["rules"]["wflat:0.1"]
    ok("Q4: five conditions, limits included (1.02, gain 0); original's gain 0.09 at 4 rows asks for 0.06, its loss at 20 rows "
       "for 0", [c[3] for c in x["conditions"]] == [True] * 4 + [False] and [round(c[2], 12) for c in x["conditions"]]
       == [1.02] * 3 + [0, 0.06] and (x["met"], x["a"], x["b"]) == (4, True, False))
    ok("Q4: D > 0 in A3 fails the gain condition there, once",
       [c[3] for c in but(A3_w1=(1, .001))["rules"]["wflat:0.1"]["conditions"]]
       == [True] * 3 + [False] * 2)
    y = [but(**{"A5_w1": (1, -.07), **k})["rules"]["wflat:0.1"] for k in (
        {}, dict(A3_w1=(1.03, 0)), dict(A5_w1=(1.03, -.07)), dict(A7_w1=(1.03, Z.NAN)), dict(A3_w1=(1, .001)), dict(A5_w1=(1, 0)))]
    ok("Q4: (a') is the three first ratios, (b') the two gains: each condition failed alone",
       [(z["met"], z["a"], z["b"]) for z in y] == [(5, True, True)] + [(4, False, True)] * 3 + [(4, True, False)] * 2)
    # the last case: 0.25 gains one condition (A5) and loses one (A3), so it meets as many
    ok("Q4: as many conditions: wflat:0.1; one more for 0.25: wflat:0.25; one more for 0.1: wflat:0.1",
       [but(**k)["verdict"] for k in ({}, dict(A5_w25=(1, -.06)), dict(A7_w1=(1.03, Z.NAN)), dict(A5_w1=(1, -.07)),
                                      dict(A3_w25=(1, .001)), dict(A3_w25=(1, .001), A5_w25=(1, -.06)))]
       == ["wflat:0.1", "wflat:0.25", "wflat:0.25", "wflat:0.1", "wflat:0.1", "wflat:0.1"])

    d = {"up": sd(.1, .2, .3), "down": sd(-.1, .05, .04), "mid": sd(.1, -.01, .3)}

    def R_(a3, a3_5, a0="up", a0_5="up", a1_5="down", a2_5="up", cov4=.95, edge4=.5):
        """The readings with the D seeds of original over all levels in A3, A0 and at 5 min in A3, A0, A1, A2; elsewhere "down",
        in A4 "down" over all levels, "up" at each.  Coverage on theta* < 30 A3 0.80 (flat 0.84), A4 cov4; all levels edge4."""
        of = {"A3": (a3, a3_5), "A0": (a0, a0_5), "A1": ("down", a1_5), "A2": ("down", a2_5)}

        def o(a):
            x, y = of.get(a, ("down", "up"))
            z = {"all": d[x], **{v: d[y if v == 5 else "down" if a in of else "up"] for v in Z.LEVELS}}
            return {v: dict(D=float(np.mean(list(u.values()))), ratio=1.0, D_seeds=u, sd=0.1, sd_within=0.1,
                            D_splits={s: [.05, .15, .25] for s in u}) for v, u in z.items()}

        def cov(a):
            c = {"theta* < 30": {"A4": cov4}.get(a, .8), "all six levels": {"A4": edge4}.get(a, .4)}
            return dict(level={k: dict(cov=x) for k, x in c.items()}, post={k: {r: {"all": {"all": dict(
                cov=.84 if (a, r, k) == ("A3", "flat", "theta* < 30") else x)}} for r in B.CALIB_RULES} for k, x in c.items()})
        return Z.readings({a: {r: o(a) for r in Z.RULES} for a in Z.ARMS}, {a: cov(a) for a in Z.ARMS})
    v = lambda r: (r["Q1"]["verdict"], r["Q2"]["all"]["verdict"], r["Q2"][5]["verdict"], r["Q2"][10]["verdict"])
    ok("Q2 is read unless A3's mean D is <= 0; at a level only where all its A3 seeds are > 0, whatever the overall reading",
       v(R_("down", "up")) == ("not structural", "not read", "the method itself", "not read") and v(R_("up", "mid"))
       == ("structural", "the emulator's mismatch", "not read", "not read") and v(R_("mid", "up"))[:2]
       == ("undecided", "the emulator's mismatch"))
    ok("... also where A0 does not reproduce the failure", v(R_("up", "up", a0="mid"))[:2] == (no, "the emulator's mismatch")
       and v(R_("down", "up", a0="mid"))[:2] == (no, "not read"))
    q = lambda **kw: R_("up", "up", **kw)["Q1"]
    ok("Q1 from the arms: A1 is the history, A2 the revisit, the gate at 5 min is A0's own, the one over all levels A0's overall D",
       [(q(**k)["verdict"], q(**k)["source"]["verdict"]) for k in
        ({}, dict(a1_5="up", a2_5="down"), dict(a1_5="up"), dict(a0_5="mid"), dict(a0="mid"))]
       == [("structural", "history driven"), ("structural", "revisit driven"), ("structural", "both / undecided"),
           ("structural", "not readable"), (no, "history driven")])
    ok("A0's rank among the splits of its seed: 1 + the splits with a larger D", list(q()["A0_rank"].values()) == [3, 2, 1])
    x = [R_("up", "up", cov4=c)["Q3"] for c in (.95, .8, .87)]
    ok("Q3: a verdict per law on theta* < 30; none, and no joint one, over all six levels",
       [[y["theta* < 30"][w]["verdict"][:5] for w in Z.Q3_LAWS] for y in x] == [["misma"] * 3, ["the l"] * 3, ["undec"] * 3]
       and all(set(y) == set(Z.SCOPES) and set(y["theta* < 30"]) == set(y["all six levels"]) == set(Z.Q3_LAWS)
               and all(set(u) == {"A3", "A4"} for u in y["all six levels"].values()) for y in x)
       and (x[0]["theta* < 30"]["flat"]["A3"], x[0]["all six levels"]["flat"]) == (.84, dict(A3=.4, A4=.5)))


def fake(arm, s, k) -> dict:
    """A record with the fields the summary reads.  Errors: flat 0.5; original at revisits by arm and level (D below), else
    equal to flat; the wflat rules, sgate and the switch a fixed share of original's excess."""
    p, b, split, resp = Z.ARMS[arm]
    rng = np.random.default_rng([ord(arm[1]), s, 0 if k is None else k + 1])
    w = Z.design(arm, s)
    lab = w.labels
    Q, err = dict(n=[], visit=[], seg=[]), {r: [] for r in Z.RULES}
    noise = rng.normal() * {"A1": 0.05, "A2": 0.1}.get(arm, 0.02)
    for g, n, v in w.queries:
        rev = v == "rev"
        Q["n"].append(n), Q["visit"].append(v), Q["seg"].append(g)
        f = 0.5 + 0.01 * rng.random()
        d = (0.0 if not rev else ({"A1": 0.03, "A4": -0.1, "A6": -0.1, "A5": -0.06}.get(arm, 0.3) + noise) * (lab[g] == 0)
             + 0.001 * rng.normal())
        d += 0.03 * (not rev) * (b == 4) * rng.random()
        for r, u in (("original", 1), ("flat", 0), ("wflat:0.1", 0.9), ("wflat:0.25", 0.7), ("wflat:0.5", 0.5),
                     ("sgate:8", 0.4), ("oracle-switch", 0)):
            err[r].append(f + u * d + (min(d, 0.0) if r == "oracle-switch" else 0.0))
    cv = {"A3": 0.6, "A4": 0.97}.get(arm, 0.9)
    law = lambda th: dict(mean=[t - 0.25 for t in th], sd=[0.5] * len(th), q025=[t - 1.0 for t in th], q975=[t + 1.0 for t in th],
                          cov=[int(t < 30 and rng.random() < cv) for t in th],
                          pit=[float(rng.random()) if t < 30 else 1.0 for t in th])
    th = [5.0 * (lab[g] + 1) for g in Q["seg"]]
    laws = dict(zip(("seg", "reg", "pos"), map(list, zip(*w.laws))), theta=[5.0 * (r + 1) for _, r, _ in w.laws])
    info = dict(labels=lab, **({} if arm == "A0" else dict(row_split=split, split_id=k, response=resp,
                                                           synthetic_response=resp == "emu")))
    return dict(version="v4.4 dim screen", label=p + "[SEMI-SYNTHETIC]" * (p != "plant1") + "[B20]" * (b == 20), seed=s,
                horizon=6, M=1024, M_query=1024, kappa=4.0, eval="sobol", n_eval=64, case=dict(problem=p, batch=b),
                mc_scale=dict(mode="auto"), settings=D.load_settings(),
                variants=[dict(name=V, s2="floor", cov="none", kappa=4.0)], real_info=info, queries=Q,
                borrow=dict(version="v5.2 borrow", rules=list(Z.RULES), res={V: {r: dict(mae=e) for r, e in err.items()}},
                            calib=dict(theta=th, laws=laws, res={V: {r: law(th) for r in B.CALIB_RULES}},
                                       entrance={V: law(laws["theta"])})))


def t_limits():
    """Values exactly at the limits, from runs through measure and calibration: rounding must not decide a reading."""
    X = {a: {} for a in Z.ARMS}
    for a, s, k in Z.runs():
        X[a][s, k] = Z.read(fake(a, s, k))
    t = [.1, .2, -.3, .1, .2, -.3, .1, .2, -.3, 0.]            # over the splits: 0
    n5 = {1040: 41, 1041: 46, 1042: 48}                        # entrance laws of A4 that cover, of 50 per seed: 135 of 150
    for a, Y in X.items():
        for (s, k), q in Y.items():
            z = 0.0 if k is None else t[k % 10]
            f, five = 0.85 if a == "A5" else 0.7, q.lev == 5
            at = {"A0": .3 * five, "A1": .1 * five, "A2": .2 * five, "A4": z, "A5": -.09,
                  "A3": z + .4 * five - .1 * (q.lev > 10)}.get(a, 0.0)
            rev = {"original": at, "wflat:0.1": {"A3": z, "A5": -.06}.get(a, 0.0), "wflat:0.25": -.2}
            for r in Z.RULES:
                first = f * 1.02 if r == "wflat:0.1" else f
                q.err[r] = np.where(q.rev, f + rev.get(r, 0.0), first)
            if a in ("A3", "A4"):
                in_, i = q.ent["lev"] < 30, 0 if k is None else k % 10
                c = 3 if a == "A3" else n5[s] // 10 + (i >= 10 - n5[s] % 10)
                q.ent["cov"] = np.zeros(len(in_))
                q.ent["cov"][np.flatnonzero(in_)[:c]] = 1.0
    M = {a: {r: {v: Z.measure(X[a], r, v) for v in ("all",) + Z.LEVELS} for r in Z.RULES} for a in Z.ARMS}
    C = {a: Z.calibration(X[a]) for a in Z.ARMS}

    M["A3"]["original"]["all"]["D_splits"] = {s: [M["A0"]["original"]["all"]["D_seeds"][s] + 1e-12] * 10 for s in Z.SEEDS}
    ok("A0's rank: a split equal to A0 to rounding is not above it", set(Z.readings(M, C)["Q1"]["A0_rank"].values()) == {1})

    def got():
        R_ = Z.readings(M, C)
        c = R_["Q4"]["rules"]["wflat:0.1"]["conditions"]
        return {"Q1 mean D = 0": R_["Q1"]["verdict"], "Q1 source 0.30, 0.10, 0.20": R_["Q1"]["source"]["verdict"],
                "Q2 mean D = 0 in A4": R_["Q2"][5]["verdict"], "Q2 D = 0 in A3": R_["Q2"][10]["verdict"],
                "Q3 135 of 150": R_["Q3"]["theta* < 30"]["entrance"]["verdict"][:8], "Q4 ratio 1.02": [x[3] for x in c[:3]],
                "Q4 D = 0": c[3][3], "Q4 gain 0.06": c[4][3], "Q4": R_["Q4"]["verdict"]}
    x, tol = got(), Z.TOL
    try:
        Z.TOL = 0.0
        y = got()
    finally:
        Z.TOL = tol
    ok("values at the limits, through the aggregation", x == {
        "Q1 mean D = 0": "not structural", "Q1 source 0.30, 0.10, 0.20": "history driven", "Q2 mean D = 0 in A4":
        "the emulator's mismatch", "Q2 D = 0 in A3": "not read", "Q3 135 of 150": "mismatch", "Q4 ratio 1.02": [True] * 3,
        "Q4 D = 0": True, "Q4 gain 0.06": True, "Q4": "wflat:0.1"})
    ok("... each of which rounding decides without the tolerance", all(x[k] != y[k] for k in x))
    e = 1e-12
    ok("the tolerance is the same at every limit of the branch functions, and 1e-6 beyond a limit still counts",
       [Z.q1(dict(a=v, b=v), dict(a=1))["verdict"] for v in (e, 1e-6)] == ["not structural", "structural"]
       and [Z.q1(dict(a=1), dict(a=v))["verdict"][:3] for v in (e, 1e-6)] == ["the", "str"]
       and [Z.q1_source(dict(a=v), dict(a=0), dict(a=v))["verdict"] for v in (e, 1e-6)] == ["not readable", "history driven"]
       and [Z.q2(dict(a=v, b=v), True)["verdict"][:7] for v in (e, 1e-6)] == ["the emu", "the met"]
       and [Z.q3(*v)[:5] for v in ((.85 - e, .95), (.85 - 1e-6, .95), (.8, .9 - e), (.8, .9 - 1e-6), (.8, .85 - e),
                                   (.8, .85 - 1e-6))] == ["neith", "misma", "misma", "undec", "undec", "the l"]
       and [f(dict(a=v, b=1, c=1))["verdict"][:5] for v in (e, 1e-6) for f in (lambda d: Z.q1(d, dict(a=1)), lambda d: Z.q2(d, True))]
       == ["undec", "undec", "struc", "the m"]
       and [Z.q1_source(*(dict(a=x) for x in v))["verdict"][:3] for u in (e, 1e-6) for v in (
           (1, 1 / 3 + u, 1), (1, .2, 1 / 3 + .2 - u), (1, 1, 1 / 3 + u), (1, 1 / 3 + .2 - u, .2))]
       == ["his", "his", "rev", "rev"] + ["bot"] * 4
       and not any(f(math.nan, 0.0) for f in (Z.le, Z.gt, Z.ge, Z.lt)))


def t_design():
    """The design the summary asks of a record against the streams themselves, and against records of the screen."""
    n = {"A0": (54, 6), "A1": (54, 6), "A2": (54, 6), "A3": (54, 6), "A4": (54, 6), "A5": (138, 161), "A6": (138, 161),
         "A7": (30, 225)}
    good = True
    for a, (p, b, _, _) in Z.ARMS.items():
        for s in (999, 1000, 1001) if a in ("A0", "A5", "A7") else (999,):
            w, g = Z.design(a, s), stream(p, b, s).segments
            good &= w.labels == [x["reg"] for x in g] and w.queries == [
                (i, m, "rev" if x["revisit"] else "first") for i, x in enumerate(g) if i for m in range(1, 7) if m <= x["len"]]
            good &= w.laws == [(i, x["reg"], j) for i, x in enumerate(g[:-1]) for j in range(x["len"]) if j + 6 <= x["len"]]
            good &= (len(w.queries), len(w.laws)) == n[a]
    ok("labels, queries and entrance laws of the design = the streams' segments; the same numbers for every seed", good,
       "54 and 6 at 20 rows, 138 and 161 at 4, 30 and 225 on plant1")
    ok("... of the study's seeds too (from the plan alone)", all((len(w.queries), len(w.laws)) == n[a]
       for a in Z.ARMS for w in [Z.design(a, s) for s in Z.SEEDS]))
    for a, k in (("A3", 905), ("A6", 906), ("A7", 907)):
        p, b, split, resp = Z.ARMS[a]
        r = cli(f"--real {p} --real_batch {b} --row_split {split} --split_id {k} --response {resp} --seeds 999 --s2 floor "
                f"--particles 48 --M_query 48 --horizon 6 --sources flat --calib --borrow {' '.join(Z.RULES)}")[0]
        ok(f"a record of the screen, {a}: complete; only its particles differ from the specification's run",
           Z.contents(r, a, 999) == [] and [x[:2] for x in Z.check(r, a, 999, k)] == ["M "]
           and bool(Z.contents(r, a, 1000)) == (p != "plant1"))


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        J = {}
        for (a, s, k), n in Z.runs().items():
            J[a, s, k] = fake(a, s, k)
            Path(td, f"{n}.json").write_text(json.dumps(J[a, s, k]), encoding="utf-8")

        def stops(n, f, *w) -> bool:
            """The summary with the JSON n changed by f (None: away) stops with the words w; then n is as before."""
            p = Path(td, f"{n}.json")
            t = p.read_text(encoding="utf-8")
            if f is None:
                p.unlink()
            else:
                r = json.loads(t)
                f(r)
                p.write_text(json.dumps(r), encoding="utf-8")
            got = refused(lambda: Z.main(["--dir", td, "--out", f"{td}/out"]), *w)
            p.write_text(t, encoding="utf-8")
            return got
        ok("a missing run stops the summary and is named", stops("A5_s1041_k13", None, "1 of 213 runs missing",
                "A5_s1041_k13") and not Path(td, "out").exists())
        ok("a JSON that is not the run of its name stops it: split id, split, response, seed, particles, calibration, batch, rules",
           all(stops("A4_s1040_k03", f, "A4_s1040_k03", w) for f, w in (
               (lambda r: r["real_info"].update(split_id=4), "K 4 (expected 3)"),
               (lambda r: r["real_info"].update(row_split="rev"), "split rev"),
               (lambda r: r["real_info"].update(response="real", synthetic_response=False), "response real"),
               (lambda r: r.update(seed=1041), "seed 1041"),
               (lambda r: r.update(M=512), "M (512, 1024)"), (lambda r: r["borrow"].pop("calib"), "calib []"),
               (lambda r: r["case"].update(batch=4), "'batch': 4"), (lambda r: r["borrow"]["rules"].pop(), "rules"))))
        S_ = lambda **kw: (lambda r: r["settings"].update(kw))
        ok("a stale JSON with other settings stops it: each number of the settings block, n_eval, M, M_query, horizon, kappa, "
           "mc_scale, variants, versions", all(stops("A3_s1042_k29", f, "A3_s1042_k29", w, "expected") for f, w in (
               *((S_(**{k: v}), f"settings {{") for k, v in dict(sigma_eps=.1, eps=1.5, beta=.3, m=5, q=.1, h=.002, wflat=.1,
                                                                alt="x", tuned="other.json").items()),
               (lambda r: r["settings"].pop("q"), "settings {"), (lambda r: r.pop("settings"), "settings None"),
               (lambda r: r.update(n_eval=32), "('sobol', 32)"), (lambda r: r.update(eval="mid"), "('mid', 64)"),
               (lambda r: r.update(M_query=512), "M (1024, 512)"), (lambda r: r.update(horizon=3), "horizon 3"),
               (lambda r: r.update(kappa=1.0), "kappa 1.0"), (lambda r: r["mc_scale"].update(mode="1"), "mc_scale 1"),
               (lambda r: r["variants"][0].update(s2="plug"), "variants"), (lambda r: r["variants"][0].update(kappa=2.), "variants"),
               (lambda r: r["variants"].append(dict(name="plug|none")), "variants"), (lambda r: r.update(version="v4.3"), "v4.3"),
               (lambda r: r["borrow"].update(version="v4.5 borrow"), "v4.5 borrow"),
               (lambda r: r["borrow"]["rules"].reverse(), "rules"))))
        E = lambda r: r["borrow"]["calib"]["entrance"][V]
        P = lambda r: r["borrow"]["calib"]["res"][V]["flat"]

        def put(g, k, v, i=2):                  # g(r)[k][i] = v
            return lambda r: g(r)[k].__setitem__(i, v)
        ok("a null, a missing and an impossible value stop it: entrance laws, posteriors, errors", all(
            stops(n, f, n, w) for n, g, w0 in (("A4_s1041_k12", E, "entrance laws"), ("A6_s1041_k12", E, "entrance laws"),
                                               ("A3_s1041_k12", P, "posteriors of flat")) for f, w in (
                *((put(g, k, None), f"{w0}: missing or non-finite") for k in B.CALIB_KEYS),
                (put(g, "pit", math.nan), f"{w0}: missing or non-finite"), (put(g, "cov", .5), f"{w0}: impossible"),
                (put(g, "pit", 1.2), f"{w0}: impossible"), (put(g, "pit", -.1), f"{w0}: impossible"),
                (put(g, "q025", 99.), f"{w0}: impossible"), (put(g, "sd", -1.), f"{w0}: impossible"),
                *((lambda r, k=k: g(r)[k].pop(), f"{w0}: ") for k in B.CALIB_KEYS),
                (lambda r: g(r).pop("cov"), f"{w0}: ")))
           and all(stops("A0_s1040", f, "A0_s1040", "errors of original: ") for f in (
               lambda r: r["borrow"]["res"][V]["original"]["mae"].pop(), lambda r: r["borrow"]["res"][V].pop("original"),
               put(lambda r: r["borrow"]["res"][V]["original"], "mae", None),
               put(lambda r: r["borrow"]["res"][V]["original"], "mae", -.1))))

        def fewer(law):                         # one entrance law, or one query, gone from every list
            def f(r):
                c, Q = r["borrow"]["calib"], r["queries"]
                for x in ([c["laws"], E(r)] if law else [Q, dict(t=c["theta"])] + list(c["res"][V].values())
                          + list(r["borrow"]["res"][V].values())):
                    for v in x.values():
                        v.pop()
            return f
        ok("a law or a query gone from every list stops it, by the count of the stream's design", all(
            stops(n, fewer(x), n, w) for n, x, w in (
                ("A3_s1040_k05", True, "entrance laws: 5 (expected 6)"), ("A5_s1040_k05", True, "entrance laws: 160 (expected 161)"),
                ("A7_s1040_k05", True, "entrance laws: 224 (expected 225)"), ("A3_s1040_k05", False, "queries: 53 (expected 54)"),
                ("A6_s1040_k05", False, "queries: 137 (expected 138)"), ("A7_s1040_k05", False, "queries: 29 (expected 30)"))))
        ok("... and another layout: the level order, a visit, a position, a true theta", all(
            stops("A2_s1041_k15", f, "A2_s1041_k15", w) for f, w in (
                (lambda r: r["real_info"]["labels"].reverse(), "segments: not"), (put(lambda r: r["queries"], "visit", "rev"),
                 "queries: not"), (put(lambda r: r["borrow"]["calib"]["laws"], "pos", 1), "entrance laws: not"),
                (put(lambda r: r["borrow"]["calib"], "theta", 7.), "true thetas of the queries: not"),
                (put(lambda r: r["borrow"]["calib"]["laws"], "theta", 7.), "true thetas of the entrance laws: not"))))
        twin = J["A3", 1040, 1]
        ok("the same stream twice stops it", stops("A3_s1040_k00",
                lambda r: r.update({k: twin[k] for k in ("queries", "borrow")}), "the same stream"))
        with redirect_stdout(io.StringIO()) as out:
            Z.main(["--dir", td, "--out", f"{td}/out"])
        js, md = json.loads(Path(td, "out/summary.json").read_text(encoding="utf-8")), Path(td,
                "out/tables.md").read_text(encoding="utf-8")
    ok("tables.md is printed and written", md in out.getvalue() and md.startswith("# v5.3")
       and not [x for x in md.split("\n") if re.search(r"\bA[46]\b(?! \[SYNTHETIC RESPONSE\]| conditions)", x)
                and not x.startswith("- Q2") or re.match(r"\| A[0-357] .*SYNTHETIC RESPONSE", x)]
       and all(sum(x.startswith(f"| {a} [SYNTHETIC RESPONSE]") for x in md.split("\n")) == 3 + 2 * 15 for a in ("A4", "A6")))

    def by_loop(a, rule, lev, rev):
        """{seed: [early MAE per split]} by loops over the JSONs."""
        o = {}
        for (a_, s, k), r in J.items():
            if a_ == a:
                Q, x = r["queries"], r["borrow"]["res"][V][rule]["mae"]
                v = [x[i] for i in range(len(x)) if Q["n"][i] <= 3 and (Q["visit"][i] == "rev") == rev
                     and (lev == "all" or r["real_info"]["labels"][Q["seg"][i]] * 5 + 5 == lev)]
                o.setdefault(s, []).append(sum(v) / len(v) if v else math.nan)
        return o
    bad = []
    near = lambda x, y: (x is None and not math.isfinite(y)) or (x is not None and abs(x - y) < 1e-9)
    for a in Z.ARMS:
        for rule in ("original", "wflat:0.25"):
            for lev in ("all", 5, 20):
                m = js["measures"][a][rule][str(lev)]
                r, f, p, q = (by_loop(a, x, lev, v) for v in (True, False) for x in (rule, "flat"))
                d = {s: [x - y for x, y in zip(r[s], f[s])] for s in r}
                fl = [x for v in d.values() for x in v if math.isfinite(x)]
                sm = [float(np.mean(v)) for v in d.values()]
                mean = lambda o: np.mean([np.mean(v) for v in o.values() if np.isfinite(v).all()]
                                         or [math.nan])   # a level may miss
                good = near(m["ratio"], float(mean(p) / mean(q)))
                good &= m["n_splits"] == len(fl) and (not fl or near(m["D"], np.mean(sm))
                        and near(m["sd"], np.std(fl, ddof=1))
                                                     and near(m["sd_within"], math.sqrt(np.mean(
                                                         [np.var(v, ddof=1) if len(v) > 1 else math.nan for v in d.values()])))
                                                     and all(near(x, y) for s in d for x, y in zip(m["D_splits"][str(s)], d[s]))
                                                     and near(m["share_pos"], np.mean(np.array(fl) > 0))
                                                     and near(m["q"]["q50"], np.median(fl))
                                                     and all(near(m["D_seeds"][str(s)], x) for s, x in zip(d, sm))
                                                     and near(m["t_hi"], np.mean(sm)
                                                             + 4.302652729911275 * np.std(sm, ddof=1) / math.sqrt(3))
                                                     and (m["p"] == 0.25 or not (min(sm) > 0 or max(sm) < 0)))
                bad += [] if good else [(a, rule, lev)]
    ok("D, its seed means, interval, p, sd, median, share > 0 and the first ratio = loops over the JSONs", not bad,
       str(bad) if bad else "8 arms, 2 rules, 3 levels")
    c = {}
    for (a, s, k), r in J.items():
        if a == "A3":
            x, t = r["borrow"]["calib"]["entrance"][V]["cov"], r["borrow"]["calib"]["laws"]["theta"]
            c.setdefault(s, []).append([np.mean(x), np.mean([u for u, v in zip(x, t) if v < 30])])
    c = np.mean([np.mean(v, 0) for v in c.values()], 0)
    q3 = js["readings"]["Q3"]
    ok("coverage of the entrance laws, with and without theta* = 30, per split, per seed, over the seeds",
       near(q3["all six levels"]["entrance"]["A3"], c[0]) and near(q3["theta* < 30"]["entrance"]["A3"], c[1]) and c[1] > c[0])
    good = []
    for k, top in (("theta* < 30", 30), ("all six levels", 31)):
        o = {}
        for (a, s, _), r in J.items():
            if a == "A3":
                y = r["borrow"]["calib"]
                o.setdefault(s, []).append([u for u, n, v, t in zip(y["res"][V]["flat"]["pit"], r["queries"]["n"],
                                            r["queries"]["visit"], y["theta"]) if n == 2 and v == "rev" and t < top])
        x = js["calibration"]["A3"]["post"][k]["flat"]["rev"]["2"]
        good.append(near(x["pit"], np.mean([np.mean([np.mean(v) for v in w if v]) for w in o.values()]))
                    and x["n"] == sum(len(v) for w in o.values() for v in w) > 0)
    ok("posteriors by visit and n, with and without theta* = 30, per split, per seed, over the seeds; both tables say which",
       all(good) and [x.split(": ")[1][:14] for x in md.split("\n") if x.startswith("### Posteriors after")]
       == ["theta* < 30", "all six levels"])
    x = js["readings"]
    top = {str(s): 1 + sum(y > js["measures"]["A0"]["original"]["all"]["D_seeds"][str(s)]
                           for y in js["measures"]["A3"]["original"]["all"]["D_splits"][str(s)]) for s in Z.SEEDS}
    line = {k: next(y for y in md.split("\n") if y.startswith(k)) for k in
            ["- Q1:", "- Q1, source", "- Q3, theta", "- Q3, all"] + [f"- Q2, {v}" for v in ("all", 5, 10, 15, 20, 25, 30)]}
    ok("Q1 in the tables: A0's seeds and its rank among the 10 A3 splits; the split sds without a role",
       x["Q1"]["A0_rank"] == top and f"smallest): {', '.join(map(str, top.values()))}." in line["- Q1:"]
       and "Without a role, split sd pooled / within seed: A1 " in line["- Q1, source"])
    ok("Q4 in the tables: of 5; three limits from above, two from below", "sgate:8 3 of 5 ((a') yes, (b') no)" in md
       and [y.split(" | ")[1][:2] for y in md.split("\n") if re.match(r"\| \([ab]'\)", y)] == ["<="] * 3 + [">="] * 2)
    ok("the caveat of Q2 stands on every line but that of 5 min",
       [k[6:] for k, y in line.items() if k[:4] == "- Q2" and "Not a pure mismatch contrast" not in y] == ["5"]
       and "residual sd of the real rows 0.193." in line["- Q2, 10"] and "0.123, 0.193, 0.039, 0.025" in line["- Q2, all"])
    ok("the notes under Q1's source, Q2 and Q3, each once and right after its question", all(md.count(x) == 1 for x in (
        "\n- Q1, source, note: which redraw reduces the excess more, not an exclusive cause.\n- Q2, all levels",
        "\n- Q2, note: A4 [SYNTHETIC RESPONSE] removes the emulator error AND replaces the residual distribution (sd 0.10, independent); a vanished "
        "excess is consistent with mismatch, it does not prove it as the only cause.\n- Q3, theta",
        "\n- Q3, note: coverage mixes bias and over-concentration; the inference model (moving theta, estimated s2) is approximate "
        "even under emu.\n- Q4")))
    ok("Q3 over all six levels: numbers only, no verdict in the tables or the JSON",
       "**" not in line["- Q3, all"] and "no reading" in line["- Q3, all"] and line["- Q3, theta"].count("**") == 6
       and all(set(y) == {"A3", "A4"} for y in q3["all six levels"].values()) and set(q3["all six levels"]) == set(Z.Q3_LAWS)
       and all("verdict" in y for y in q3["theta* < 30"].values()))
    ok("the verdicts of these runs: structural, history driven; the emulator's mismatch overall and at 5 min; mismatch per law",
       (x["Q1"]["verdict"], x["Q1"]["source"]["verdict"]) == ("structural", "history driven") and x["Q2"]["all"]["verdict"]
       == x["Q2"]["5"]["verdict"] == "the emulator's mismatch"
       and all(y["verdict"].startswith("mismatch") for y in q3["theta* < 30"].values())
       and x["Q4"]["verdict"] == "wflat:0.1" and all(f"**{v}**" in md
               for v in ("structural", "history driven", "the emulator's mismatch", "wflat:0.1")))
    L = js["lag1"]["5"]
    x = R.plant_frame(1)["Q"].to_numpy(float)[:200]
    x = x - x.mean()
    ok("lag-1 autocorrelation of the rows in their original order",
       near(round(L["Q"], 5), round(float((x[1:] * x[:-1]).sum() / (x * x).sum()), 5))
       and list(L) == list(R.X_COLS) + ["residual", "residual_mean", "residual_sd"] and len(js["lag1"]) == 6)


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_splits, t_refusals, t_emu, t_laws, t_calib_run, t_design, t_readings, t_limits, t_summary, t_launcher, t_defaults):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
