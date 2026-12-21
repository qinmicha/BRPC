"""Checks of v5.6, the confirmation of the retrieval threshold eps = 0.20 (specification docs/notes/v56_spec.md): the W = 0.25
tuned file, the calibration record of strict:0.20 (dim_borrow.CALIB_RECORD), the launcher figs/recall/logs/s06_v56_run.sh and
summarize_v56.py.  Run from the repository root:

    python -m calib.recall.test_v56                  # or the named ones: ... t_readings t_summary

One line per check; exits 1 on the first failure.  t_defaults runs the code before v5.6 (commit cdcdf97) beside this one: a copy
made with git archive, or the folder BRPC_V56_BEFORE_DIR.  Runs use seed 999 and split ids 950 and up (not the study's); the
summary checks use records made up here from the streams of seeds 997-999 (no screen of the study's seeds is run)."""
from __future__ import annotations

import copy
import io
import itertools
import json
import math
import os
import re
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
from . import quick_theta_screen as QS
from . import summarize_v52 as S2
from . import summarize_v56 as S
from . import test_v53 as T3
from .test_dim_borrow import ok
from .test_dim_borrow_v52 import strip
from .test_v53 import cli, refused

BEFORE = "cdcdf97"                    # the last commit before v5.6's code (its specification: fb83e7c)
V = S.V
LAUNCHER = D.ROOT / "figs/recall/logs/s06_v56_run.sh"
LEV = S.LEVELS
SMALL = ("--real plant1-replay --real_batch 4 --row_split both --split_id 950 --response real --seeds 999 --s2 floor "
         "--particles 64 --M_query 64 --mc_scale auto --horizon 6 --sources flat --calib")
SMALL1 = ("--seeds 999 --design H --cfg partial_share=1.0 --kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full "
          "--n_segments 14 --particles 64 --horizon 3 --priors distance all flat --v44")
W25 = "--tuned " + S.TUNED_W25


# ------------------------------------------------------------------------------------------------ the tuned file
def t_tuned():
    ok("the W = 0.25 tuned file: the method's with tf.wflat = 0.25 and nothing else (check_tuned)", refused(S.check_tuned) is False)
    a, b = (json.loads((D.ROOT / p).read_text(encoding="utf-8")) for p in (D.TUNED, S.TUNED_W25))
    ok("... by hand: equal after tf.wflat is set back; 0.02 and 0.25", a["tf"]["wflat"] == 0.02 and b["tf"]["wflat"] == 0.25
       and a == dict(b, tf=dict(b["tf"], wflat=0.02)))
    for mod in (D, QS):
        x, y = mod.load_settings(), mod.load_settings(S.TUNED_W25)
        ok(f"{mod.__name__.split('.')[-1]}.load_settings: the two configurations differ in tuned and wflat only, = summarize_v56's "
           "settings blocks", {k for k in x if x[k] != y[k]} == {"tuned", "wflat"} and x == S.settings_of("w02")
           and y == S.settings_of("w25"))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for p in (D.TUNED, S.TUNED_W25):
            (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / D.TUNED).write_text(json.dumps(a), encoding="utf-8")
        for what, z in (("another wflat", dict(b, tf=dict(b["tf"], wflat=0.1))), ("also h", dict(b, tf=dict(b["tf"], h=0.03))),
                        ("also the search eps", dict(b, alt=[dict(b["alt"][0], eps=0.2)]))):
            (root / S.TUNED_W25).write_text(json.dumps(z), encoding="utf-8")
            ok(f"check_tuned refuses a W = 0.25 file with {what}", refused(lambda: S.check_tuned(root), S.TUNED_W25))


# ------------------------------------------------------------------------------------------------ old runs unchanged
def both(before: str, jobs: list, env_dir: str) -> list:
    """[(old record, new record, old text, new text)] of dim_screen command lines with the code at commit before (a copy made
    with git archive, or the folder env_dir) and with this tree, run side by side (test_v53.against, records kept)."""
    code = ("import json, sys\nfrom calib.recall import dim_screen as D\nprint(D.__file__)\n"
            "for i, a in enumerate(json.loads(sys.argv[1])):\n    print('job', i); D.main(a.split() + ['--json', f'r{i}.json'])")
    out = []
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
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       env=dict(os.environ, PYTHONPATH=str(root), OMP_NUM_THREADS="1")))
        res = [p.communicate() for p in ps]
        if any(p.returncode for p in ps):
            print("\n".join(e[-1500:] for _, e in res))
        L = [o.split("\njob ") for o, _ in res]
        ok("both codes ran, each from its own tree", not any(p.returncode for p in ps)
           and [Path(x[0].splitlines()[0]).resolve().parents[2] for x in L] == [old.resolve(), D.ROOT.resolve()])
        for i in range(len(jobs)):
            x, y = (json.loads((Path(td) / w / f"r{i}.json").read_text(encoding="utf-8")) for w in ("old", "new"))
            t = [re.sub(r"(seconds |; )[\d.]+( s\))?", r"\1T\2", z[i + 1]) for z in L]
            out.append((x, y, t[0], t[1]))
    return out


def t_defaults():
    """Runs without strict:0.20 in a --calib record: the JSON and printed text of the code at BEFORE (run times apart); with it,
    the same but for the record of strict:0.20's posteriors (and its line of text)."""
    jobs = [f"{SMALL} --borrow original flat wflat:0.1 wflat:0.25 wflat:0.5 sgate:8 oracle-switch",
            "--real plant1-replay --real_batch 20 --row_split v55 --split_id 951 --response real --seeds 999 --emu_corr V25 "
            "--s2 floor --particles 64 --M_query 64 --horizon 6 --sources flat --borrow original flat wflat:0.25 sgate:8 --calib",
            "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 64 --M_query 64 --horizon 6 --borrow all",
            f"{SMALL} --borrow flat original strict:0.20 strict:0.25"]
    res = both(BEFORE, jobs, "BRPC_V56_BEFORE_DIR")
    for (x, y, tx, ty), a in zip(res[:3], jobs):
        ok(f"JSON and text of a run without strict:0.20 under --calib ({' '.join(a.split()[:6])} ... {' '.join(a.split()[-5:])}) "
           f"= the code at {BEFORE}, key order included", json.dumps(strip(x)) == json.dumps(strip(y)) and tx == ty,
           f"{len(json.dumps(strip(x)))} characters")
    x, y, tx, ty = res[3]
    cy = y["borrow"]["calib"]["res"][V]
    law = cy.pop("strict:0.20", None)
    ok("with strict:0.20 under --calib: the code at BEFORE's JSON plus the posteriors of strict:0.20 (nothing else), after "
       "flat, original; strict:0.25 not recorded", json.dumps(strip(x)) == json.dumps(strip(y)) and law is not None
       and list(cy) == ["original", "flat"] and set(law) == set(B.CALIB_KEYS)
       and len(law["cov"]) == len(y["queries"]["n"]))
    ok("... its text: one more entry in the calibration line", [l for l in tx.splitlines() if "95% interval" not in l]
       == [l for l in ty.splitlines() if "95% interval" not in l] and "strict:0.20 " in ty and "strict:0.20 " not in
       [l for l in tx.splitlines() if "95% interval" in l][0])
    ok("CALIB_RULES (read by the v5.3-v5.5 summaries) unchanged; CALIB_RECORD = it + strict:0.20",
       B.CALIB_RULES == ("flat", "original", "wflat:0.1", "wflat:0.25", "sgate:8") and B.CALIB_RECORD == B.CALIB_RULES + ("strict:0.20",))


# ------------------------------------------------------------------------------------------------ the two configurations
def t_identity():
    """(0.45, 0.25) = original of a w25 run = wflat:0.25 of a w02 run, number for number; strict:0.45 of w25 = its original;
    the two configurations agree where W cannot act (summarize_v56.pair_plant, pair_1d)."""
    a, _ = cli(f"{SMALL} --borrow flat original strict:0.20 wflat:0.25")
    b, _ = cli(f"{SMALL} {W25} --borrow flat original strict:0.20 strict:0.15 strict:0.25 strict:0.45")
    ra, rb, ca, cb = a["borrow"]["res"][V], b["borrow"]["res"][V], a["borrow"]["calib"]["res"][V], b["borrow"]["calib"]["res"][V]
    ok("PlantSim: original of w25 = wflat:0.25 of w02 (errors, estimates, firing, k, history mass, forecasts, posteriors)",
       ra["wflat:0.25"] == rb["original"] and ca["wflat:0.25"] == cb["original"] and any(rb["original"]["fired"]))
    ok("... strict:0.45 of w25 = its original (strict:E keeps the configuration's W); strict:0.20 fires less",
       rb["strict:0.45"] == rb["original"] and sum(rb["strict:0.20"]["fired"]) < sum(rb["original"]["fired"]))
    ok("... history mass 0.75 (w25) and 0.98 (w02) where original fires", {h for h, f in zip(rb["original"]["hmass"],
                                                                                          rb["original"]["fired"]) if f} == {0.75}
       and {h for h, f in zip(ra["original"]["hmass"], ra["original"]["fired"]) if f} == {0.98})
    ok("... the two configurations agree where W cannot act (pair_plant)", S.pair_plant(a, b) == [])
    c = copy.deepcopy(b)
    c["borrow"]["res"][V]["original"]["k"][0] += 1
    c["borrow"]["calib"]["res"][V]["flat"]["pit"][0] += 0.01
    ok("... pair_plant names what differs", S.pair_plant(a, c) == ["posteriors_of_flat", "retrieval of original"])
    with tempfile.TemporaryDirectory() as td:
        js = []
        for i, extra in enumerate(("--borrow flat original strict:0.20 wflat:0.25", f"{W25} --borrow flat original strict:0.20 strict:0.45")):
            with redirect_stdout(io.StringIO()):
                QS.main(SMALL1.split() + extra.split() + ["--json", f"{td}/r{i}.json"])
            js.append(json.loads(Path(td, f"r{i}.json").read_text(encoding="utf-8")))
    x, y = js
    rx = [r for st in x["streams"] for r in st["borrow"]]
    ry = [r for st in y["streams"] for r in st["borrow"]]
    drop = lambda e: {k: v for k, v in e.items() if k != "acc_bins"}
    ok("1-D: original of w25 = wflat:0.25 of w02 at every record (acc_bins apart: original's own field), strict:0.45 = original",
       len(rx) == len(ry) and all(drop(p["wflat:0.25"]) == drop(q["original"]) and q["strict:0.45"] == q["original"]
                                  for p, q in zip(rx, ry)) and any(q["original"]["fired"] for q in ry))
    qa, qb = S.queries_1d(x), S.queries_1d(y)
    ok("... the two configurations agree where W cannot act (pair_1d)", S.pair_1d(qa, qb) == [])
    ok("... every phase of both runs holds its whole sequence of borrow records (layout_1d), frozen after n = 6",
       S.layout_1d(x) == [] and S.layout_1d(y) == [] and all(any(r["frozen"] for r in st["borrow"]) for st in x["streams"]))


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, p: str, s: int, k, c: str, out: str) -> str:
    """The command line of one run, written out from the specification (v5.3's PlantSim settings, v5.2's 1-D jobs)."""
    cfg = "--borrow flat original strict:0.20" if c == "w02" else f"{W25} --borrow flat original strict:0.20 strict:0.15 strict:0.25"
    if p in S.ARMS:
        a, b, r = S.ARMS[p]
        return (f"-m calib.recall.dim_screen --real {a} --real_batch {b} --response {r} --row_split both --split_id {k} --seeds {s} "
                f"--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib {cfg} "
                f"--json {out}/{n}.json")
    return (f"-m calib.recall.quick_theta_screen --seeds {s} {S.OPTS1[p]} --kappa cov-len:4 --s2 floor --borrow_horizon 6 "
            f"--borrow_full --particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44 {cfg} --json {out}/{n}.json.part")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s06_v56_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    jobs52 = {}
    for line in (D.ROOT / "figs/recall/logs/s02_v52.jobs").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#") and "covlen4" in line:
            nm, o = line.split("|")
            jobs52[nm.split("__")[0]] = o.replace(" --borrow v52", "")
    common = re.search(r'COMMON="([^"$]*)', (D.ROOT / "figs/recall/logs/s02_v44_run.sh").read_text(encoding="utf-8")).group(1).split()
    ok("1-D options = the eight v5.2 jobs (s02_v52.jobs without --borrow v52) and s02_v44_run.sh's common options",
       set(jobs52) == set(S.SET1) and all(sorted((S.OPTS1[k] + " --kappa cov-len:4 --s2 floor --borrow_horizon 6 --borrow_full")
                                                 .split()) == sorted(jobs52[k].split()) for k in S.SET1)
       and common == "--particles 1024 --horizon 3 --steps --priors distance all flat --by_n --v44".split())
    ok("defaults: 5 workers, the study's seeds, all fourteen parts", "WORKERS=${BRPC_V56_WORKERS:-5}" in text
       and "SEEDS=${BRPC_V56_SEEDS:-1060 1061 1062}" in text and 'PARTS=${BRPC_V56_PARTS:-$PLANT_PARTS $ONED_PARTS}' in text)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        out, log = root / S.DIR, root / "figs/recall/logs/s06_v56_run.log"
        names = S.runs()
        rc = go(fail="P20_s1061_k217_w25.json", BRPC_V56_PARTS="P20 H_nr10", BRPC_V56_WORKERS="2").returncode
        got = {p.stem for p in out.glob("*.json")}
        want = {n for (p, _, _, _), n in names.items() if p in ("P20", "H_nr10")}
        ok("BRPC_V56_PARTS: the runs of those parts (66); a failed run is logged MISSING and gives exit code 1", rc == 1
           and want - got == {"P20_s1061_k217_w25"} and got < want and len(want) == 66
           and "DONE P20_s1061_k217_w25 rc=3" in log.read_text() and log.read_text().count("MISSING") == 1)
        keep = (out / "H_nr10_s1060_w25.json").stat().st_mtime_ns
        rc = go(BRPC_V56_WORKERS="2").returncode
        got = {p.stem: p.read_text() for p in out.glob("*.json")}
        L = log.read_text()
        ok("all parts: the 408 runs of the specification, finished ones skipped, exit code 0, no .part left", rc == 0
           and set(got) == set(names.values()) and len(got) == 408 and (out / "H_nr10_s1060_w25.json").stat().st_mtime_ns == keep
           and L.count("DONE P20_s1061_k217_w25") == 2 and "runs 408 " in L and "workers 2" in L and not list(out.glob("*.part"))
           and "DEVELOPMENT" not in L)
        bad = [n for (p, s, k, c), n in names.items() if got[n].strip() != expected(n, p, s, k, c, S.DIR)]
        ok("... each with its part, seed, split id K = 200 + 10 (seed - 1060) + j, configuration and the settings (v5.3 PlantSim, "
           "v5.2 1-D)", not bad and sorted({k for _, _, k, _ in names if k is not None}) == list(range(200, 230)), " ".join(bad[:3]))
        dev = root / "dev"
        rc = go(BRPC_V56_SEEDS="999", BRPC_V56_IDS="950 951", BRPC_V56_OUT=str(dev), BRPC_V56_PARTS="R4 H",
                BRPC_V56_WORKERS="2").returncode
        got = {p.stem: p.read_text() for p in dev.glob("*.json")}
        dn = S.runs((999,), (950, 951))
        want = {n for (p, _, _, _), n in dn.items() if p in ("R4", "H")}
        ok("development set: BRPC_V56_SEEDS, _IDS, _OUT; its log in the folder, marked DEVELOPMENT", rc == 0 and set(got) == want
           and all(got[n].strip() == expected(n, p, s, k, c, str(dev)) for (p, s, k, c), n in dn.items() if n in want)
           and "DEVELOPMENT seeds 999 ids 950 951" in (dev / "s06_v56_run.log").read_text() and log.read_text().count("START") == 2)
        dv = dict(BRPC_V56_SEEDS="999", BRPC_V56_IDS="950", BRPC_V56_OUT=str(root / "dev2"))     # a valid development set

        def nothing(env, *words):
            """The launcher refuses with the words on stderr and starts nothing: no START in either log, no new folder, the
            study folder as it was."""
            r = go(**dict(dict(BRPC_V56_PARTS="R4"), **env))
            return (r.returncode == 1 and all(w in r.stderr for w in words) and log.read_text().count("START") == 2
                    and (dev / "s06_v56_run.log").read_text().count("START") == 1 and not (root / "dev2").exists()
                    and not (out / "dev").exists() and sorted(p.stem for p in out.glob("*.json")) == sorted(names.values()))
        for env, w in ((dict(BRPC_V56_PARTS="R4 A3"), "A3"), (dict(dv, BRPC_V56_SEEDS="99x"), "99x"),
                       (dict(dv, BRPC_V56_IDS="950 9a"), "9a")):
            ok(f"an unknown part, or (with all three development overrides) a seed or split id that is not a number ({w}): "
               "nothing started", nothing(env, w, "Nothing started"))
        for keys in [c for i in (1, 2) for c in itertools.combinations(dv, i)]:
            ok(f"development overrides incomplete ({' '.join(keys)} only): refused, nothing started",
               nothing({k: dv[k] for k in keys}, "BRPC_V56_SEEDS, BRPC_V56_IDS and BRPC_V56_OUT together"))
        for sd in ("1060", "999 1061", "01062"):
            ok(f"development run with a study seed ({sd}): refused, nothing started",
               nothing(dict(dv, BRPC_V56_SEEDS=sd), "may not use the study seeds"))
        for o in (S.DIR, S.DIR + "/", "./" + S.DIR, "figs/recall/s06/../s06//v5.6", str(root / S.DIR), S.DIR + "/dev"):
            ok(f"development run into the study folder ({o}): refused, nothing started",
               nothing(dict(dv, BRPC_V56_OUT=o), "may not write to the study folder"))
        r = go(**dict(dv, BRPC_V56_OUT="figs/recall/s06/v5.6-dev", BRPC_V56_PARTS="R4"))
        ok("... a folder beside it (figs/recall/s06/v5.6-dev) is not the study folder: the development run goes ahead",
           r.returncode == 0 and len(list((root / "figs/recall/s06/v5.6-dev").glob("*.json"))) == 2)
        py = root / ".venv/Scripts/python"
        py.write_text(py.read_text(encoding="utf-8").replace('[ "$1" = -c ] && exit 0',
                                                              '[ "$1" = -c ] && { echo "precheck said no" >&2; exit 1; }'),
                      encoding="utf-8")
        ok("the precheck fails (CALIB_RECORD, check_tuned): its stderr shown, nothing started",
           nothing({}, "precheck said no", "does not record strict:0.20", "Nothing started"))


# ------------------------------------------------------------------------------------------------ made-up records
DEV_SEEDS, DEV_IDS = (997, 998, 999), (950, 951)
_ST: dict = {}
PFIRE = {"original": 0.7, "strict:0.20": 0.35, "strict:0.15": 0.25, "strict:0.25": 0.45}


def stream_of(arm: str, s: int, k: int) -> tuple:
    if (arm, s, k) not in _ST:
        p, b, resp = S.ARMS[arm]
        st = R.make_real_stream(p, s, b, row_split="both", split_id=k, response=resp)
        _ST[arm, s, k] = (st.label, json.loads(json.dumps(st.info)), len(st.batches), [g["len"] for g in st.segments])
    return _ST[arm, s, k]


def law(rng, theta) -> dict:
    n = len(theta)
    mean = np.asarray(theta) + rng.normal(0, 2.0, n)
    sd = 0.5 + 2.0 * rng.random(n)
    lo, hi = mean - 1.96 * sd, mean + 1.96 * sd
    pit = rng.random(n) ** 2
    return dict(mean=mean.tolist(), sd=sd.tolist(), q025=lo.tolist(), q975=hi.tolist(), pit=pit.tolist(),
                cov=[int(a <= t <= b) for a, t, b in zip(lo, theta, hi)])


def fake_plant(arm: str, s: int, k: int) -> dict:
    """{configuration: record} with the fields the summary reads: the stream's info, the queries and laws of the design, errors
    and firing made up (the same retrieval in both configurations, flat equal), history mass 1 - W where fired."""
    label, info, T, _ = stream_of(arm, s, k)
    w = S.design(arm, s)
    rng = np.random.default_rng([list(S.ARMS).index(arm), s, k])
    nq = len(w.queries)
    th = [float(LEV[w.labels[g]]) for g, _, _ in w.queries]
    laws = dict(zip(("seg", "reg", "pos"), map(list, zip(*w.laws))), theta=[float(LEV[r]) for _, r, _ in w.laws])
    flat = 0.3 + 2.0 * rng.random(nq)
    fired = {r: rng.random(nq) < p for r, p in PFIRE.items()}
    kk = {r: (1 + rng.integers(0, 5, nq)) * fired[r] for r in PFIRE}
    common = dict(ent=law(rng, laws["theta"]), flat_law=law(rng, th), truth=dict(dtrue_all=rng.random(nq).tolist()),
                  N_next=[4.0] * nq)
    Q = dict(seg=[g for g, _, _ in w.queries], n=[n for _, n, _ in w.queries], visit=[x for _, _, x in w.queries])
    out = {}
    for c, W in (("w02", 0.02), ("w25", 0.25)):
        res = {"flat": dict(mae=flat.tolist(), fired=[False] * nq, hmass=[0.0] * nq, k=[0] * nq, wtrue=[None] * nq)}
        for r in S.CFGS[c]["rules"]:
            if r in ("flat", "original") or r in PFIRE:
                if r == "flat":
                    continue
                f = fired[r]
                e = np.where(f, flat * (0.5 + 0.9 * rng.random(nq)), flat)
                res[r] = dict(mae=e.tolist(), fired=f.tolist(), hmass=np.where(f, 1.0 - W, 0.0).tolist(), k=kk[r].tolist(),
                              wtrue=[0.5 if x else None for x in f])
        cal = {"flat": common["flat_law"], **{r: law(rng, th) for r in ("original", "strict:0.20")}}
        out[c] = dict(version="v4.4 dim screen", label=label, seed=s, sid=7 * s + k, T=T, horizon=6, M=1024, M_query=1024,
                      kappa=4.0, eval="sobol", n_eval=64, case=dict(problem=S.ARMS[arm][0], batch=S.ARMS[arm][1]),
                      mc_scale=dict(mode="auto"), sources=["flat"], settings=S.settings_of(c),
                      variants=[dict(name=V, s2="floor", cov="none", kappa=4.0)], real_info=info, queries=Q,
                      res={V: {"flat": dict(mae=flat.tolist())}},
                      borrow=dict(version="v5.2 borrow", rules=list(S.CFGS[c]["rules"]), dsim=0.45, res={V: res},
                                  truth=common["truth"], N_next=common["N_next"],
                                  no_hist=dict(queries=dict(n=[1, 2]), res={V: dict(mae=[0.1, 0.2])}),
                                  calib=dict(theta=th, laws=laws, res={V: cal}, entrance={V: common["ent"]}, no_hist={V: {}})))
    return out


def fake_1d(setting: str, s: int) -> dict:
    """{configuration: JSON} of a 1-D run: two phases of made-up borrow records (segments of 5-9 queries, the first without
    history; every batch t = 0..T-1 once, frozen after n = 6), flat = the local estimate, the same retrieval in both
    configurations."""
    out = {c: dict(tool="calib.recall.quick_theta_screen", version="v4.4 screen", settings=S.settings_of(c), streams=[],
                   config=dict(design="H", cfg=dict(design="H", **S2.CFG1[setting]), kappa="cov-len:4", particles=1024,
                               phases=["reset", "random"], seeds=[s],
                               v44=dict(s2="floor", borrow=list(S.CFGS[c]["rules"]), borrow_horizon=6,
                                        v52=dict(full=True, wflat=S.CFGS[c]["wflat"], eps=0.45))))
           for c in S.CFGS}
    for ip, ph in enumerate(("reset", "random")):
        rng = np.random.default_rng([S.SET1.index(setting), s, ip])
        recs = {c: [] for c in S.CFGS}
        t = 0
        for g in range(7):
            L = int(rng.integers(5, 10))
            visit = "first" if g == 0 or rng.random() < 0.4 else "rev"
            tau = t
            for n in range(1, L + 1):
                nh = g == 0
                loc = float(0.02 + 0.5 * rng.random())
                fired = {r: (not nh) and rng.random() < p for r, p in PFIRE.items()}
                kk = {r: int(1 + rng.integers(0, 4)) if fired[r] else 0 for r in PFIRE}
                base = dict(seg=g, visit=visit, n=n, len=L, tau=tau, t=t, theta_star=float(1 + rng.random()), no_hist=nh,
                            frozen=n > 6, err_local=loc, dtrue_all=None if nh else float(rng.random()))
                for c, W in (("w02", 0.02), ("w25", 0.25)):
                    rr = dict(base, flat=dict(err=loc, est=loc + 1.0, fired=False, hmass=0.0, k=0))
                    for r in S.CFGS[c]["rules"]:
                        if r != "flat":
                            f = fired[r]
                            e = float(loc * (0.4 + 1.0 * rng.random())) if f else loc
                            rr[r] = dict(err=e, est=e + 1.0, fired=f, hmass=1.0 - W if f else 0.0, k=kk[r])
                    recs[c].append(rr)
                t += 1
        for c in S.CFGS:
            out[c]["streams"].append(dict(seed=s, phase=ph, T=t, borrow=recs[c]))
    return out


def write_fakes(d: Path) -> dict:
    """Every made-up run of the development set in d; returns {(part, seed, K, configuration): record}."""
    J = {}
    for arm in S.ARMS:
        for s in DEV_SEEDS:
            for k in DEV_IDS:
                for c, r in fake_plant(arm, s, k).items():
                    J[arm, s, k, c] = r
    for x in S.SET1:
        for s in DEV_SEEDS:
            for c, r in fake_1d(x, s).items():
                J[x, s, None, c] = r
    names = S.runs(DEV_SEEDS, DEV_IDS)
    for key, r in J.items():
        (d / f"{names[key]}.json").write_text(json.dumps(r), encoding="utf-8")
    return J


# ------------------------------------------------------------------------------------------------ the summary by loops
TQ2 = 4.302652729911275                 # 0.975 quantile of t with 2 degrees of freedom


def flip(x) -> float:
    tot = abs(sum(x))
    pats = list(itertools.product((1, -1), repeat=len(x)))
    return sum(abs(sum(a * v for a, v in zip(p, x))) >= tot - 1e-9 * sum(abs(v) for v in x) for p in pats) / len(pats)


def mean(u) -> float:
    u = [v for v in u if v == v]
    return sum(u) / len(u) if u else math.nan


def queries(J: dict, p: str, s: int, k) -> list:
    """[(n, visit, level or None, {cell: (err, fired)}, {cell: law values})] of the history-eligible queries of one run, by
    loops over the two records."""
    out = []
    if p in S.ARMS:
        a = J[p, s, k, "w02"]
        Q, lab = a["queries"], a["real_info"]["labels"]
        for i in range(len(Q["n"])):
            cells, laws = {}, {}
            for x, (c, r) in S.CELLS.items():
                e = J[p, s, k, c]["borrow"]["res"][V][r]
                cells[x] = (e["mae"][i], e["fired"][i])
                if r in S.CALIB:
                    laws[x] = {w: v[i] for w, v in J[p, s, k, c]["borrow"]["calib"]["res"][V][r].items()}
            out.append((Q["n"][i], Q["visit"][i], LEV[lab[Q["seg"][i]]], cells, laws))
        return out
    recs = {c: [r for st in J[p, s, None, c]["streams"] for r in st["borrow"]] for c in S.CFGS}
    for i, r in enumerate(recs["w02"]):
        if not r["no_hist"]:
            out.append((r["n"], r["visit"], None, {x: (recs[c][i][rl]["err"], recs[c][i][rl]["fired"])
                                                   for x, (c, rl) in S.CELLS.items()}, {}))
    return out


def by_loop(J: dict, p: str, what: str, cell: str, vis: str = "all", lev=None, n=None, sc=None):
    """{seed: [value of each run]} of a measure (module text of summarize_v56), by loops."""
    out = {}
    ids = DEV_IDS if p in S.ARMS else (None,)
    for s in DEV_SEEDS:
        for k in ids:
            q = [x for x in queries(J, p, s, k) if vis in ("all", x[1]) and (lev is None or x[2] == lev)]
            early = [x for x in q if x[0] <= 3]
            if what == "mae":
                v = mean([x[3][cell][0] for x in early])
            elif what in ("ntr0", "ntr02", "excess"):
                d = [x[3][cell][0] - x[3]["flat"][0] for x in early]
                d = [0.0 if abs(z) < 1e-9 else z for z in d]
                v = mean([float(z > 0) if what == "ntr0" else float(z > 0.02) if what == "ntr02" else max(z, 0.0) for z in d])
            elif what == "fired":
                v = mean([float(x[3][cell][1]) for x in q if (x[0] <= 3 if n == "early" else x[0] == int(n))])
            else:                                  # calibration, n <= 6
                u = [x[4][cell] for x in q if (sc == "all levels" or x[2] != 30)]
                v = mean([{"pit_lo": float(z["pit"] < 0.025), "pit_hi": float(z["pit"] > 0.975),
                           "width": z["q975"] - z["q025"]}.get(what, z.get(what)) for z in u])
            out.setdefault(s, []).append(v)
    return out


def seedmean(v: dict) -> dict:
    return {s: mean(x) for s, x in v.items()}


def counts(J: dict, p: str, what: str, cell: str, vis: str, n=None) -> tuple:
    """(events, queries) of NTR_0 / NTR_0.02 (early queries) or firing (n, "early") pooled over every run, by loops."""
    ev = nq = 0
    for s in DEV_SEEDS:
        for k in (DEV_IDS if p in S.ARMS else (None,)):
            for x in queries(J, p, s, k):
                if vis not in ("all", x[1]) or not (x[0] <= 3 if n in (None, "early") else x[0] == int(n)):
                    continue
                if what == "fired":
                    ev += bool(x[3][cell][1])
                else:
                    z = x[3][cell][0] - x[3]["flat"][0]
                    ev += (0.0 if abs(z) < 1e-9 else z) > (0.0 if what == "ntr0" else 0.02)
                nq += 1
    return ev, nq


def t_summary():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        J = write_fakes(d)
        bad = []
        for arm in S.ARMS:
            for s in DEV_SEEDS:
                _, info, _, seglen = stream_of(arm, s, DEV_IDS[0])
                w = S.design(arm, s)
                if not (w.labels == info["labels"] and len(w.queries) == sum(min(6, L) for L in seglen[1:])
                        and len(w.laws) == sum(max(0, L - 5) for L in seglen[:-1])):
                    bad.append(f"{arm} {s}")
        ok("design (from the plan alone) = the streams of dim_real: labels, queries per segment, entrance laws", not bad,
           " ".join(bad))
        args = ["--dir", td, "--seeds", *map(str, DEV_SEEDS), "--ids", *map(str, DEV_IDS)]
        with redirect_stdout(io.StringIO()) as o:
            S.main(args)
        X = json.loads((d / "summary.json").read_text(encoding="utf-8"))
        ok("the made-up development set passes every check; marked DEVELOPMENT SET", "DEVELOPMENT SET" in o.getvalue()
           and X["development"] and X["seeds"] == list(DEV_SEEDS))
        bad = []

        def close(name, a, b, tol=1e-12):
            a = math.nan if a is None else a                # summary.json writes nan as null
            if not (a == b or (isinstance(a, float) and isinstance(b, float) and (abs(a - b) <= tol * max(1.0, abs(a))
                                                                                  or (a != a and b != b)))):
                bad.append(f"{name}: {a} / {b}")

        def fam(p):
            return X["plantsim"][p] if p in S.ARMS else X["one_d"][p]
        for p in list(S.ARMS) + list(S.SET1):
            for c in S.CELLS:
                for vis in S.VIS:
                    a, f = seedmean(by_loop(J, p, "mae", c, vis)), seedmean(by_loop(J, p, "mae", "flat", vis))
                    m = fam(p)["cells"][c][vis]
                    close(f"{p} {c} {vis} MAE", m["mae"], mean(list(a.values())))
                    close(f"{p} {c} {vis} ratio", m["ratio"], mean(list(a.values())) / mean(list(f.values()))
                          if mean(list(f.values())) == mean(list(f.values())) else math.nan)
                    for s in DEV_SEEDS:
                        close(f"{p} {c} {vis} ratio seed {s}", m["ratio_seeds"][str(s)], a[s] / f[s] if f[s] == f[s] else math.nan)
                a, f = seedmean(by_loop(J, p, "mae", c, "rev")), seedmean(by_loop(J, p, "mae", "flat", "rev"))
                close(f"{p} {c} gain", fam(p)["cells"][c]["gain"], mean(list(f.values())) - mean(list(a.values())))
            for a_, b_ in S.PAIRS:
                for vis in S.VIS:
                    x, y = by_loop(J, p, "mae", a_, vis), by_loop(J, p, "mae", b_, vis)
                    dd = [mean([0.0 if abs(u - v) < 1e-9 else u - v for u, v in zip(x[s], y[s])]) for s in DEV_SEEDS]
                    g = fam(p)["pairs"][f"{a_} - {b_}"][vis]
                    if all(z == z for z in dd):
                        m_, sd = mean(dd), math.sqrt(sum((z - mean(dd)) ** 2 for z in dd) / 2)
                        for i, z in enumerate((g["mean"], g["lo"], g["hi"], g["p"])):
                            close(f"{p} pair {a_} - {b_} {vis} [{i}]", z, (m_, m_ - TQ2 * sd / math.sqrt(3),
                                                                            m_ + TQ2 * sd / math.sqrt(3), flip(dd))[i], 1e-9)
                    else:
                        close(f"{p} pair {a_} - {b_} {vis} (none)", g["n"], 0)
            for c in [c for c in S.CELLS if c != "flat"]:
                for vis in S.VIS:
                    for w in ("ntr0", "ntr02", "excess"):
                        close(f"{p} {c} {vis} {w}", fam(p)["ntr"][c][vis][w]["mean"],
                              mean(list(seedmean(by_loop(J, p, w, c, vis)).values())))
                    for w in ("ntr0", "ntr02"):
                        x = fam(p)["ntr"][c][vis][w]
                        if (x["events"], x["queries"]) != counts(J, p, w, c, vis):
                            bad.append(f"{p} {c} {vis} {w} events / queries {x['events']}/{x['queries']}")
                for vis in ("first", "rev"):
                    for n in ["1", "2", "3", "4", "5", "6", "early"]:
                        x = fam(p)["firing"][c][vis][n]
                        close(f"{p} {c} fired {vis} {n}", x["mean"], mean(list(seedmean(by_loop(J, p, "fired", c, vis, n=n)).values())))
                        if (x["events"], x["queries"]) != counts(J, p, "fired", c, vis, n):
                            bad.append(f"{p} {c} fired {vis} {n} events / queries {x['events']}/{x['queries']}")
            if p in S.ARMS:
                for lv in LEV:
                    for c in S.CELLS:
                        a = mean(list(seedmean(by_loop(J, p, "mae", c, "first", lev=lv)).values()))
                        f = mean(list(seedmean(by_loop(J, p, "mae", "flat", "first", lev=lv)).values()))
                        close(f"{p} {lv} {c} harm", fam(p)["levels"][str(lv)][c]["harm_first"], a - f)
                for c in S.CAL_CELLS:
                    for sc in S.SCOPES:
                        for vis in S.VIS:
                            for w in ("cov", "pit", "pit_lo", "pit_hi", "width", "sd"):
                                close(f"{p} {c} {sc} {vis} {w}", fam(p)["calib"][c][sc][vis][w],
                                      mean(list(seedmean(by_loop(J, p, w, c, vis, sc=sc)).values())))
        ok("every measure by loops over the records: MAE, ratios (also per seed), gain, the three paired differences with t "
           "interval and sign-flip p, NTR_0, NTR_0.02 (and their events / queries), excess, firing by n (and its events / "
           "queries), per-level harm, coverage, PIT, tails, width, sd", not bad, "; ".join(bad[:4]))
        md = o.getvalue()
        def cells(head, skip):          # the cells of a table's rows after the first skip columns
            sec = md.split(head)[1].split("\n## ")[0]
            return [z for ln in sec.splitlines() if ln.startswith("| ") and not ln.startswith("| setting")
                    for z in ln.strip(" |").split(" | ")[skip:]]
        pat = r"(-|\d\.\d{4} \(\d+/\d+\))"
        nt, fi = cells("## Negative transfer", 2), cells("## Firing by n", 3)
        x = X["plantsim"]["R4"]["firing"][S.PRIMARY]["rev"]
        ok("tables: NTR_0 / NTR_0.02 and firing to 4 decimals with (events/queries), the excess to 4 decimals",
           len(nt) == 14 * 6 * 3 and len(fi) == 14 * 6 * 2 * 7 and all(re.fullmatch(f"{pat} / {pat} / (-|\\d\\.\\d{{4}})", z) for z in nt)
           and all(re.fullmatch(pat, z) for z in fi)
           and f"| R4 | {S.PRIMARY} | rev | " + " | ".join(f"{x[n]['mean']:.4f} ({x[n]['events']}/{x[n]['queries']})"
                                                           for n in ["1", "2", "3", "4", "5", "6", "early"]) + " |" in md,
           f"{len(nt)} NTR cells, {len(fi)} firing cells")
        ok("... a rare event stays visible: 1 in 2427 is 0.0004 (1/2427); no query: '-'",
           S.rate(dict(mean=1 / 2427, events=1, queries=2427)) == "0.0004 (1/2427)"
           and S.rate(dict(mean=math.nan, events=0, queries=0)) == "-")
        # the readings from the numbers by loops
        P, cm = X["plantsim"], lambda p, c: P[p]["calib"][c]["theta* < 30"]["all"]["cov"]
        fr = lambda F, p, c: F[p]["cells"][c]["first"]["ratio"]
        conds = [fr(P, k, S.PRIMARY) <= 1.02 + 1e-9 for k in S.REAL]
        conds += [P[k]["cells"][S.PRIMARY]["gain"] >= 2 / 3 * max(0.0, P[k]["cells"][S.ORIGINAL]["gain"]) - 1e-9 for k in S.REPLAY]
        m = {c: (fr(P, "R4", c) + fr(P, "P4", c)) / 2 for c in (S.PRIMARY, S.REF)}
        ms = {c: [(P["R4"]["cells"][c]["first"]["ratio_seeds"][str(s)] + P["P4"]["cells"][c]["first"]["ratio_seeds"][str(s)]) / 2
                  for s in DEV_SEEDS] for c in (S.PRIMARY, S.REF)}
        conds += [m[S.PRIMARY] <= m[S.REF] - 0.01 + 1e-9, sum(a < b - 1e-9 for a, b in zip(ms[S.PRIMARY], ms[S.REF])) >= 2]
        conds += [cm(k, S.PRIMARY) >= cm(k, S.REF) - 0.02 - 1e-9 for k in S.REPLAY]
        RR = X["readings"]
        ok("PlantSim readings 1-4 by hand from the summary's numbers: the same ten conditions and the verdict",
           [c["met"] for c in RR["plant"]] == conds and RR["verdict"] == (S.KEEP if all(conds) else S.DROP)
           and [(c["reading"], c["setting"]) for c in RR["plant"]] == [("1", k) for k in S.REAL] + [("2", k) for k in S.REPLAY]
           + [("3", "R4 + P4")] * 2 + [("4", k) for k in S.REPLAY], f"{conds}")
        O = X["one_d"]
        pc = [fr(O, k, S.PRIMARY) <= 1.02 + 1e-9 for k in S.SET1]
        pc += [O[k]["cells"][S.PRIMARY]["gain"] >= 2 / 3 * max(0.0, O[k]["cells"][S.ORIGINAL]["gain"]) - 1e-9 for k in ("H", "P")]
        r8 = {c: sum(O[k]["cells"][c]["all"]["ratio"] for k in S.SET1) / 8 for c in (S.PRIMARY, S.REF)}
        pc += [r8[S.PRIMARY] < r8[S.REF] - 1e-9]
        ok("1-D portability by hand: eleven conditions and the statement", [c["met"] for c in RR["portability"]] == pc
           and RR["portable"] == all(pc) and RR["general"] == S.readings(X["plantsim"], X["one_d"])["general"], f"{pc}")
        # the checks stop the summary
        names = S.runs(DEV_SEEDS, DEV_IDS)

        def tamper(key, f, *words):
            p = d / f"{names[key]}.json"
            keep = p.read_text(encoding="utf-8")
            r = json.loads(keep)
            f(r)
            p.write_text(json.dumps(r), encoding="utf-8")
            res = refused(lambda: S.main(args), *words)
            p.write_text(keep, encoding="utf-8")
            return res

        def put(path, v):
            def f(r):
                x = r
                for k in path[:-1]:
                    x = x[k]
                x[path[-1]] = v(x[path[-1]])
            return f
        res = ["borrow", "res", V]
        nf = lambda r, rl: next(i for i, f in enumerate(r["borrow"]["res"][V][rl]["fired"]) if not f)
        fi = lambda r, rl: next(i for i, f in enumerate(r["borrow"]["res"][V][rl]["fired"]) if f)
        ok("stops: a w25 run with the W of w02", tamper(("R4", 998, 950, "w25"), put(["settings", "wflat"], lambda v: 0.02),
                                                         "R4_s998_k950_w25", "settings"))
        ok("stops: other rules", tamper(("E20", 997, 951, "w02"), put(["borrow", "rules"], lambda v: v + ["strict:0.30"]),
                                       "E20_s997_k951_w02", "rules"))
        ok("stops: an emulator correction", tamper(("P4", 999, 950, "w02"), lambda r: r["real_info"].__setitem__("emu_corr", {}),
                                                   "P4_s999_k950_w02", "extra"))
        ok("stops: a query missing", tamper(("R20", 997, 950, "w02"), lambda r: [r["queries"][k].pop() for k in r["queries"]],
                                            "R20_s997_k950_w02", "queries"))
        ok("stops: a rule that does not fire is not the local estimate",
           tamper(("P20", 998, 951, "w25"), lambda r: r["borrow"]["res"][V]["strict:0.15"]["mae"].__setitem__(
               nf(r, "strict:0.15"), 9.0), "P20_s998_k951_w25", "strict:0.15 does not fire"))
        ok("stops: a history mass that is not 1 - W", tamper(("R4", 997, 951, "w25"), lambda r: r["borrow"]["res"][V][
            "original"]["hmass"].__setitem__(fi(r, "original"), 0.98), "R4_s997_k951_w25", "history mass"))
        ok("stops: the configurations differ in retrieval", tamper(("R4", 997, 951, "w25"), lambda r: r["borrow"]["res"][V][
            "strict:0.20"]["k"].__setitem__(fi(r, "strict:0.20"), 99), "R4_s997_k951_w25", "retrieval of strict:0.20"))
        ok("stops: the configurations differ in flat's posteriors", tamper(("E4", 999, 951, "w25"), lambda r: r["borrow"][
            "calib"]["res"][V]["flat"]["sd"].__setitem__(0, 7.0), "E4_s999_k951_w25", "posteriors_of_flat"))
        ok("stops: an impossible coverage", tamper(("E4", 999, 951, "w02"), lambda r: r["borrow"]["calib"]["res"][V][
            "strict:0.20"]["cov"].__setitem__(0, 2), "E4_s999_k951_w02", "posteriors of strict:0.20"))

        def same(r):
            o = json.loads((d / f"{names['R4', 997, 950, 'w02']}.json").read_text(encoding="utf-8"))
            r["borrow"]["res"][V]["flat"]["mae"] = o["borrow"]["res"][V]["flat"]["mae"]
            for rl in ("original", "strict:0.20"):
                for k_ in ("mae", "fired", "hmass"):
                    r["borrow"]["res"][V][rl][k_] = o["borrow"]["res"][V][rl][k_]
        ok("stops: a stream twice (both runs named)", tamper(("R4", 997, 951, "w02"), same, "R4_s997_k950_w02", "R4_s997_k951_w02",
                                                              "same stream"))
        ok("stops (1-D): another setting", tamper(("H_nr10", 998, None, "w02"), put(["config", "cfg", "n_segments"],
                                                                                     lambda v: 12), "H_nr10_s998_w02", "cfg"))
        ok("stops (1-D): the W of w02 in a w25 run", tamper(("P", 997, None, "w25"), put(["config", "v44", "v52", "wflat"],
                                                                                          lambda v: 0.02), "P_s997_w25", "wflat"))
        ok("stops (1-D): the configurations differ in flat", tamper(("H", 999, None, "w25"), lambda r: [
            x.__setitem__("err_local", x["err_local"] + 1.0) or x["flat"].__setitem__("err", x["err_local"])
            or [x[rl].__setitem__("err", x["err_local"]) for rl in S.CFGS["w25"]["rules"] if rl != "flat" and not x[rl]["fired"]]
            for st in r["streams"] for x in st["borrow"]], "H_s999_w25", "flat"))
        # truncated records: each phase of a 1-D run holds its whole sequence of borrow records (layout_1d), in memory
        j0 = J["H_nr18w", 998, None, "w25"]
        ok("layout_1d: the made-up records of every 1-D run are complete", S.layout_1d(j0) == []
           and not [k for k, r in J.items() if k[0] in S.SET1 and S.layout_1d(r)])
        ph = lambda r, p_: next(st for st in r["streams"] if st["phase"] == p_)
        rb = lambda r, p_: ph(r, p_)["borrow"]

        def cut_tail(r):                # the last record gone and T made to match: the last segment is short
            rb(r, "reset").pop()
            ph(r, "reset")["T"] -= 1

        def drop_seg(r, p_="random"):   # a middle segment gone, the later t, tau and seg moved down to close the gap
            R_ = rb(r, p_)
            g = R_[len(R_) // 2]["seg"]
            L = sum(x["seg"] == g for x in R_)
            R_[:] = [x for x in R_ if x["seg"] != g]
            for x in R_:
                if x["seg"] > g:
                    x.update(seg=x["seg"] - 1, t=x["t"] - L, tau=x["tau"] - L)
            ph(r, p_)["T"] -= L

        def swap(r):
            R_ = rb(r, "random")
            R_[3], R_[4] = R_[4], R_[3]

        def setrec(i, **kw):
            return lambda r: rb(r, "reset")[i].update(kw)
        cases = [("the last record of a phase", lambda r: rb(r, "random").pop(), "phase random", "truncated"),
                 ("the last segment of a phase", lambda r: [rb(r, "reset").pop() for _ in range(rb(r, "reset")[-1]["n"])],
                  "phase reset", "truncated"),
                 ("every record of a phase", lambda r: rb(r, "reset").clear(), "phase reset", "0 borrow records"),
                 ("a record in the middle", lambda r: rb(r, "reset").pop(12), "phase reset", "truncated"),
                 ("the borrow records of a phase (key)", lambda r: ph(r, "random").pop("borrow"), "phase random", "no list"),
                 ("T (key)", lambda r: ph(r, "reset").pop("T"), "phase reset", "no number of batches T"),
                 ("T one more than the records", lambda r: ph(r, "reset").__setitem__("T", ph(r, "reset")["T"] + 1),
                  "phase reset", "truncated"),
                 ("a record twice", lambda r: rb(r, "random").insert(6, copy.deepcopy(rb(r, "random")[6])), "phase random",
                  "once each"),
                 ("two records swapped", swap, "phase random", "out of order"),
                 ("the tail cut and T set to match", cut_tail, "phase reset", "not n = 1..len"),
                 ("a middle segment cut, everything after moved down", drop_seg, None, None),
                 ("a record in another segment", setrec(3, seg=1), "phase reset", "segment indices"),
                 ("a segment index skipped", lambda r: [x.update(seg=x["seg"] + 1) for x in rb(r, "reset") if x["seg"] >= 2],
                  "phase reset", "segment indices"),
                 ("n off by one", setrec(3, n=5), "phase reset", "not n = 1..len"),
                 ("tau of another segment", setrec(3, tau=1), "phase reset", "not n = 1..len"),
                 ("len one more", lambda r: [x.update(len=x["len"] + 1) for x in rb(r, "reset") if x["seg"] == 1], "phase reset",
                  "not n = 1..len"),
                 ("frozen before n = 6", setrec(2, frozen=True), "phase reset", "not n = 1..len"),
                 ("another visit within a segment", lambda r: rb(r, "reset")[-1].update(
                     visit="first" if rb(r, "reset")[-1]["visit"] == "rev" else "rev"), "phase reset", "not n = 1..len"),
                 ("the first segment with history", lambda r: [x.update(no_hist=False) for x in rb(r, "reset") if x["seg"] == 0],
                  "phase reset", "first segment has history")]
        bad = []
        for what, f, *words in cases:
            r = copy.deepcopy(j0)
            f(r)
            got = S.layout_1d(r)
            if words[0] is None:        # whole segments cut with every index moved down: a shorter stream, not detectable
                if got:
                    bad.append(f"{what}: {got}")
            elif not (len(got) == 1 and all(w in got[0] for w in words)):
                bad.append(f"{what}: {got}")
        ok("layout_1d refuses a phase with its last record, last segment, every record, a record in the middle, its records "
           "or T cut; T too large; a record twice; records swapped; the tail cut with T set to match; a record of another "
           "segment; a segment index skipped; n, tau, len, frozen, visit or no_hist out of step (a segment cut with every "
           "later index moved down is a consistent shorter stream: T is the run's)", not bad, "; ".join(bad[:3]))

        def tamper_both(key, f, *words):      # the same edit in both configurations of a stream (pair_1d / pair_plant agree)
            ps = [d / f"{names[key[:3] + (c,)]}.json" for c in S.CFGS]
            keep = [p_.read_text(encoding="utf-8") for p_ in ps]
            for p_, t_ in zip(ps, keep):
                r = json.loads(t_)
                f(r)
                p_.write_text(json.dumps(r), encoding="utf-8")
            res_ = refused(lambda: S.main(args), *words)
            for p_, t_ in zip(ps, keep):
                p_.write_text(t_, encoding="utf-8")
            return res_
        ok("stops (1-D): a phase truncated by one record in both configurations (the pair agrees; layout names the phase)",
           tamper_both(("P_nr10", 999, None), lambda r: rb(r, "random").pop(), "P_nr10_s999_w02", "phase random", "truncated"))
        ok("stops (1-D): both configurations cut after a whole segment, T set to match: the last segment is short",
           tamper_both(("H", 997, None), cut_tail, "H_s997_w02", "phase reset", "not n = 1..len"))

        def cut_plant(r):                     # every per-query list of a PlantSim record one query shorter
            for z in [r["queries"], r["borrow"]["truth"], r["borrow"]["calib"]] + list(r["borrow"]["res"][V].values()) + list(
                    r["borrow"]["calib"]["res"][V].values()):
                for k_ in [k_ for k_, v in z.items() if isinstance(v, list) and len(v) == len(r["queries"]["n"])]:
                    z[k_] = z[k_][:-1]
            r["borrow"]["N_next"] = r["borrow"]["N_next"][:-1]
        ok("stops (PlantSim): every per-query list one query short in both configurations (the design's queries)",
           tamper_both(("R20", 998, 951), cut_plant, "R20_s998_k951_w02", "queries", "expected"))
        ok("stops (PlantSim): an entrance law missing in both configurations",
           tamper_both(("P4", 997, 950), lambda r: [r["borrow"]["calib"]["laws"][k_].pop() for k_ in r["borrow"]["calib"]["laws"]]
                       + [r["borrow"]["calib"]["entrance"][V][k_].pop() for k_ in B.CALIB_KEYS], "P4_s997_k950_w02",
                       "entrance laws"))
        p_ = d / f"{names['E4', 999, 950, 'w02']}.json"
        keep = p_.read_text(encoding="utf-8")
        p_.write_text(keep[: len(keep) // 2], encoding="utf-8")
        ok("stops: a truncated file (not readable JSON), named", refused(lambda: S.main(args), "E4_s999_k950_w02", "not readable JSON"))
        p_.write_text(keep, encoding="utf-8")
        ok("... every file restored: the summary passes again", refused(lambda: S.main(args)) is False)
        (d / f"{names['H_stairs80', 997, None, 'w25']}.json").unlink()
        ok("stops: a run missing", refused(lambda: S.main(args), "1 of 120 runs missing", "H_stairs80_s997_w25"))


# ------------------------------------------------------------------------------------------------ readings at their limits
def comfortable() -> tuple:
    """(MP, M1) with every condition comfortably met (the fields readings() reads)."""
    cell = lambda fr, gain, allr, seeds=(0.95, 0.95, 0.95): dict(first=dict(ratio=fr, ratio_seeds=dict(zip(S.SEEDS, seeds))),
                                                                 gain=gain, all=dict(ratio=allr))
    MP = {}
    for k in S.ARMS:
        cells = {c: cell(1.0, 0.0, 1.0, (1.0, 1.0, 1.0)) for c in S.CELLS}
        cells[S.PRIMARY], cells[S.REF], cells[S.ORIGINAL] = cell(0.95, 0.10, 0.9), cell(1.10, 0.10, 0.9, (1.1, 1.1, 1.1)), \
            cell(1.20, 0.12, 0.9)
        MP[k] = dict(cells=cells, calib={c: {"theta* < 30": {"all": dict(cov=0.9)}} for c in S.CAL_CELLS})
    M1 = {}
    for k in S.SET1:
        cells = {c: cell(1.0, 0.0, 1.0) for c in S.CELLS}
        cells[S.PRIMARY], cells[S.REF], cells[S.ORIGINAL] = cell(0.95, 0.10, 0.80), cell(1.0, 0.1, 0.85), cell(1.0, 0.12, 0.9)
        M1[k] = dict(cells=cells)
    return MP, M1


def t_readings():
    MP, M1 = comfortable()
    r = S.readings(MP, M1)
    ok("comfortable numbers: keep, portable, eps 0.20 may replace 0.45 generally", r["verdict"] == S.KEEP and r["portable"]
       and r["general"].startswith("eps 0.20 (W 0.25) may replace") and len(r["plant"]) == 10 and len(r["portability"]) == 11)

    def run(edit, port=False):
        mp, m1 = copy.deepcopy(MP), copy.deepcopy(M1)
        edit(mp, m1)
        x = S.readings(mp, m1)
        return x["portable"] if port else x["verdict"] == S.KEEP, x

    def cellset(F, k, c, path, v):
        x = F[k]["cells"][c]
        for p in path[:-1]:
            x = x[p]
        x[path[-1]] = v
    eps = (0.0, 1e-10, 1e-6)                        # at the limit, within TOL, beyond it
    for k in S.REAL:
        res = [run(lambda mp, m1, e=e: cellset(mp, k, S.PRIMARY, ["first", "ratio"], 1.02 + e))[0] for e in eps]
        ok(f"reading 1, {k}: first ratio 1.02 keeps, 1.02 + 1e-10 keeps, 1.02 + 1e-6 drops", res == [True, True, False])
    for k in ("E4", "E20"):
        ok(f"reading 1 not read in the synthetic arm {k}", run(lambda mp, m1: cellset(mp, k, S.PRIMARY, ["first", "ratio"], 3.0))[0])
    for k in S.REPLAY:
        res = [run(lambda mp, m1, e=e: cellset(mp, k, S.PRIMARY, ["gain"], 2 / 3 * 0.12 - e))[0] for e in eps]
        ok(f"reading 2, {k}: gain (2/3) x 0.12 keeps, - 1e-10 keeps, - 1e-6 drops", res == [True, True, False])
        res = [run(lambda mp, m1, e=e: (cellset(mp, k, S.ORIGINAL, ["gain"], -0.3), cellset(mp, k, S.PRIMARY, ["gain"], -e)))[0]
               for e in eps]
        ok(f"reading 2, {k}: original's gain negative -> the limit is 0 (0 and -1e-10 keep, -1e-6 drops)", res == [True, True, False])
    ok("reading 2 not read in plant1 (no revisits)", run(lambda mp, m1: cellset(mp, "P4", S.PRIMARY, ["gain"], math.nan))[0])
    # reading 3: mean over R4 and P4 of the first ratio, against (0.45, 0.25) - 0.01
    for e in eps:
        k3 = run(lambda mp, m1, e=e: [cellset(mp, k, S.REF, ["first", "ratio"], 0.95 + 0.01 - e) for k in S.FOUR])
        ok(f"reading 3: mean ratio = (0.45, 0.25)'s - 0.01 + {e:g}: " + ("keep" if e < 1e-9 else "drop"), k3[0] == (e < 1e-9))
    ok("reading 3: the margin is read on the mean of the two settings (R20, P20 have no role)",
       run(lambda mp, m1: [cellset(mp, k, S.REF, ["first", "ratio"], 0.5) for k in ("R20", "P20")])[0]
       and not run(lambda mp, m1: (cellset(mp, "R4", S.REF, ["first", "ratio"], 0.90), cellset(mp, "P4", S.REF, ["first", "ratio"], 0.99)))[0])
    for seeds, want in (((0.95, 0.95, 1.2), True), ((0.95, 1.2, 1.2), False), ((0.95, 1.1, 1.1 - 1e-10), False),
                        ((0.95, 1.1 - 2e-9, 1.2), True)):
        x = run(lambda mp, m1, seeds=seeds: [cellset(mp, k, S.PRIMARY, ["first", "ratio_seeds"], dict(zip(S.SEEDS, seeds)))
                                             for k in S.FOUR])
        ok(f"reading 3, seeds: (0.20, 0.25) {seeds} against 1.1 in every seed -> lower in "
           f"{x[1]['plant'][7]['value']:.0f} -> {'keep' if want else 'drop'}", x[0] == want)
    ok("reading 3, seeds: the mean of the seed's two ratios (R4 lower, P4 higher, mean lower)",
       run(lambda mp, m1: (cellset(mp, "R4", S.PRIMARY, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (0.9, 0.9, 0.9)))),
                           cellset(mp, "P4", S.PRIMARY, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (1.25, 1.25, 1.25))))))[0])
    for k in S.REPLAY:
        res = [run(lambda mp, m1, e=e: mp[k]["calib"][S.PRIMARY]["theta* < 30"]["all"].__setitem__("cov", 0.88 - e))[0] for e in eps]
        ok(f"reading 4, {k}: coverage = (0.45, 0.25)'s - 0.02 keeps, - 1e-10 keeps, - 1e-6 drops", res == [True, True, False])
    ok("reading 4 not read in P4, E4 (coverage there has no role)",
       run(lambda mp, m1: [mp[k]["calib"][S.PRIMARY]["theta* < 30"]["all"].__setitem__("cov", 0.1) for k in ("P4", "E4")])[0])
    x = run(lambda mp, m1: (cellset(mp, "R4", S.PRIMARY, ["first", "ratio"], math.nan),
                            mp["R20"]["calib"][S.PRIMARY]["theta* < 30"]["all"].__setitem__("cov", math.nan)))
    ok("nan fails (reading 1 R4, reading 4 R20 named; reading 3 fails with the nan mean)", not x[0]
       and x[1]["failed"] == ["1 R4", "3 R4 + P4", "4 R20"])
    x = run(lambda mp, m1: cellset(mp, "(0.15, 0.25)", S.PRIMARY, ["first", "ratio"], 0.5) if False else
            [cellset(mp, k, c, ["first", "ratio"], 0.5) for k in S.REAL for c in S.SENS])
    ok("sensitivities have no role (cannot rescue, cannot fail)", x[0]
       and not run(lambda mp, m1: (cellset(mp, "R4", S.PRIMARY, ["first", "ratio"], 1.5),
                                   [cellset(mp, "R4", c, ["first", "ratio"], 0.5) for c in S.SENS]))[0])
    # 1-D portability
    for k in S.SET1:
        res = [run(lambda mp, m1, e=e: cellset(m1, k, S.PRIMARY, ["first", "ratio"], 1.02 + e), True)[0] for e in eps]
        ok(f"portability, reading 1 in {k}: 1.02 / + 1e-10 portable, + 1e-6 not", res == [True, True, False])
    for k in S.RECUR1:
        res = [run(lambda mp, m1, e=e: cellset(m1, k, S.PRIMARY, ["gain"], 0.08 - e), True)[0] for e in eps]
        ok(f"portability, reading 2 in {k}: (2/3) x 0.12 limit", res == [True, True, False])
    ok("portability, reading 2 not read in the non-recurring settings",
       run(lambda mp, m1: [cellset(m1, k, S.PRIMARY, ["gain"], -1.0) for k in S.SET1 if k not in S.RECUR1], True)[0])
    res = [run(lambda mp, m1, e=e: [cellset(m1, k, S.PRIMARY, ["all", "ratio"], 0.85 - e) for k in S.SET1], True)[0]
           for e in (2e-9, 0.0, 1e-10)]
    ok("portability, reading 3: strictly lower mean ratio (0.85 - 2e-9 portable; equal, or lower by 1e-10, not)",
       res == [True, False, False])
    x = run(lambda mp, m1: cellset(m1, "H", S.PRIMARY, ["first", "ratio"], 1.5))[1]
    ok("keep, not portable: 0.20 for PlantSim only", x["verdict"] == S.KEEP and not x["portable"]
       and x["general"] == "eps 0.20 (W 0.25) for PlantSim only; 0.45 stays the general default")
    x = run(lambda mp, m1: cellset(mp, "P20", S.PRIMARY, ["first", "ratio"], 1.5))[1]
    ok("drop (P20 named), portable: eps 0.45 stays, the 1-D reading has no role", x["verdict"] == S.DROP and x["portable"]
       and x["failed"] == ["1 P20"] and x["general"].startswith("eps 0.45 stays"))
    x = run(lambda mp, m1: [cellset(mp, k, S.PRIMARY, ["first", "ratio_seeds"], dict(zip(S.SEEDS, (1.2, 1.2, 1.2))))
                            or cellset(mp, k, S.REF, ["first", "ratio"], 1.0) or cellset(mp, k, S.PRIMARY, ["first", "ratio"], 1.01)
                            for k in S.FOUR])[1]
    ok("both conditions of reading 3 fail: named once", x["failed"] == ["3 R4 + P4"]
       and [c["met"] for c in x["plant"] if c["reading"] == "3"] == [False, False])
    ok("the limits, cells and settings of the specification", S.LIMITS == dict(first=1.02, gain=2 / 3, margin=0.01, seeds=2, cov=0.02)
       and S.TOL == 1e-9 and S.PRIMARY == "(0.20, 0.25)" and S.CELLS[S.PRIMARY] == ("w25", "strict:0.20")
       and S.CELLS[S.REF] == ("w25", "original") and S.CELLS[S.ORIGINAL] == ("w02", "original") and S.REAL == ("R4", "R20", "P4", "P20")
       and S.FOUR == ("R4", "P4") and S.REPLAY == ("R4", "R20") and S.RECUR1 == ("H", "P") and len(S.SET1) == 8
       and len(S.runs()) == 408 and S.SEEDS == (1060, 1061, 1062))


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    for fn in (t_tuned, t_readings, t_summary, t_launcher, t_identity, t_defaults):
        if not names or fn.__name__ in names:
            t1 = time.perf_counter()
            fn()
            print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
