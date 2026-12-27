"""Checks of v5.34 (docs/notes/v534_spec.md).  Run from the repository root:

    python -m tools.recall_mix.test_v534 [t_arms ...]

The filter, its laws and scores are v5.32's and are checked there (tools/recall_prior/test_v532.py); here: streams, arms, reading, report, launcher.  On development streams and made-up records alone:
streams.guard refuses the study's seeds while CHECKS is set, and numpy's generator is replaced here by one that refuses them too.  faults_v534.py puts faults into a copy and expects these checks to fail."""
from __future__ import annotations

import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from tools.recall_prior import arms as A32
from tools.recall_prior import streams as S32
from tools.recall_several import streams as S5
from tools.recall_several.filters import Settings

from . import arms as A
from . import readings as X
from . import report as T
from . import run_v534 as V
from . import streams as S
from . import unused as U

STUDY, ASKED, TRUE_RNG = range(34000, 34300), [], np.random.default_rng                 # written out: not what streams.py says


def watched(key=None):
    if key is not None and any(int(v) in STUDY for v in np.atleast_1d(key).ravel()):
        ASKED.append(key)
        raise SystemExit("a generator was asked for a stream of the study by a check")
    return TRUE_RNG(key)


np.random.default_rng = watched
os.environ[S.CHECKS] = "1"


def ok(what: str, holds) -> None:
    print(f"{'ok  ' if holds else 'FAIL'}  {what}", flush=True)
    if not holds:
        raise AssertionError(what)


def refused(f, *words) -> bool:
    try:
        f()
    except SystemExit as e:
        return all(w in str(e) for w in words)
    return False


def t_streams():
    count = {c: [u.seed for u in S.units(True) if u.cell == c] for c in "CKN"}
    ok("48, 140 and 36 streams, no seed twice, all in the block", [len(v) for v in count.values()] == [48, 140, 36] and len({*sum(count.values(), [])}) == 224 and {*sum(count.values(), [])} <= {*STUDY})
    for c in "CKN":
        a, b = S.make(S.Unit(c, 31000)), S32.make(S32.Unit(c, 31000))
        ok(f"{c}: v5.32's stream number for number", all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("X", "Y", "theta", "s2", "order")) and a.digest == b.digest and a.info["segments"] == b.info["segments"])
    ok("no stream of the study in development or while checks run", refused(lambda: S.make(S.Unit("K", 34100)), "by the study alone") and refused(lambda: S.make(S.Unit("K", 34100), True), "while the checks run")
       and refused(lambda: S.make(S.Unit("K", 34899)), "not a stream") and refused(lambda: S.make(S.Unit("K", 34900), True), "not a stream"))


def t_arms():
    """The right law under every name: v5.32's runs number for number, and what is asked for."""
    u, small, large = S.Unit("K", 31000), Settings(stay=512, jump=128, start=512, floor=32), dict(stay=1024, start=1024)
    st = S5.cut(S.make(u), 45)
    a, b = A.several(st, u, small, large), A32.several(st, u, small, large, A.ARMS)
    theta = lambda v: [r["theta"] for r in v]
    ok("ordinary runs: each arm is v5.32's of that name", list(a["runs"]) == ["ours", "both", "pooled", "reset"] and all(theta(a["runs"][k]) == theta(b["runs"][k]) for k in a["runs"]))
    ok("... and no two are the same", len({json.dumps(theta(v)) for v in a["runs"].values()}) == 4)
    ok("large runs: `ours` is v5.32's", list(a["large"]) == ["ours", "both"] and theta(a["large"]["ours"]) == theta(b["large"]["ours"]))
    asked, true = [], A.filters.run

    def seen(world, arm):
        asked.append((arm, world.a.stay, world.a.start))
        return true(world, arm)
    A.filters.run = seen
    try:
        c = A.several(st, u, small, large)
    finally:
        A.filters.run = true
    ok("two ordinary runs of four arms, two large ones of `ours` and `both`", asked == [(k, 512, 512) for k in ("ours", "both", "pooled", "reset") for _ in range(2)] + [(k, 1024, 1024) for k in ("ours", "both") for _ in range(2)])
    ok("the four runs of an arm have different random numbers", all(len({r["theta"][0][0] for r in (*c["runs"][k], *c["large"][k])}) == 4 for k in ("ours", "both")))


def gain(high: float, low: float = 0.5) -> dict:
    return dict(high=high, low=low)


def t_readings():
    a, b = ("N", "ALL"), ("K", "RET")
    ok("the parts: ALL in N, RET in C and in K; `both` over `ours`", X.PARTS == (("N", "ALL"), ("C", "RET"), ("K", "RET")) and X.PAIR == ("both", "ours"))
    ok("(a): wholly below 1", [X.word(a, gain(h), gain(h)) for h in (0.999, 1.0, 1.04)] == ["HELD", "FAILED", "FAILED"])
    ok("(b): the upper end at most 1.05", all([X.word(c, gain(h), gain(h)) for h in (0.99, 1.05, 1.051)] == ["HELD", "HELD", "FAILED"] for c in (b, ("C", "RET"))))
    ok("(c): one kind of runs alone is WITHHELD", {X.word(p, gain(h), gain(g)) for p in (a, b) for h, g in ((0.9, 1.2), (1.2, 0.9))} == {"WITHHELD"})
    ok("no interval, no reading", X.word(a, gain(math.nan), gain(0.9)) == X.word(a, gain(0.9), gain(math.nan)) == "no reading")
    for w in itertools.product(("HELD", "FAILED", "WITHHELD", "no reading"), repeat=3):
        said, why = X.answer(dict(zip(X.PARTS, w)))
        good = all(v == "HELD" for v in w)
        if (said == "RECOMMENDED: switch to the mixed prior") != good or (not good and (said != "RECOMMENDED: keep the present prior" or [f"{s} in {c} ({v})" in why for (c, s), v in zip(X.PARTS, w)] != [v != "HELD" for v in w])):
            ok(f"the answer to {w}: {said} {why}", False)
    ok("switch only if all three hold, else keep, with the parts that failed and no others (64 cases)", True)


def t_report():
    """Made-up records with known ratios, from files to words."""
    def records(d, factor, large):
        """factor, large {cell: (ratio both / ours at returns, elsewhere)}"""
        m = dict(V.basis({"streams": "3"}, False), commit="0" * 40)
        for name, u in V.jobs("ours", m["plan"]).items():
            r, seg = np.random.default_rng([5, u.seed, ord(u.cell)]), [(0, 4, 0), (4, 4, 1), (8, 4, 0 if u.cell != "N" else 2)]
            truth, off = np.ones((12, 5)), 0.1 * (1 + 0.01 * r.random())

            def one(arm, way):
                f = np.full(12, 1.0 if arm == "ours" else 2.0 if arm != "both" else way[u.cell][1])
                if arm == "both" and u.cell != "N":
                    f[8:10] = way[u.cell][0]
                return dict(theta=(truth + off * (1 + 0.001 * r.random()) * f[:, None]).tolist(), brier=0.1, which=None, label=None, estimate=dict(first=[], **{"return": []}), hazard_bins=None, change_bins=None, return_bins=None)
            rec = dict(unit=list(u), digest=name, truth=truth.tolist(), segments=seg, runs={k: [one(k, factor)] * 2 for k in A.ARMS}, large={k: [one(k, large)] * 2 for k in A.MANY}, job_seconds=1.0, name=name, manifest=m["key"], version=V.VERSION)
            Path(d, f"{name}.json").write_text(json.dumps(rec))
        return T.make(d, m, {})
    good = dict(C=(1.02, 0.9), K=(0.8, 1.0), N=(1.0, 0.7))
    with tempfile.TemporaryDirectory() as d:
        r = records(d, good, good)
        ok("the ratios: `both` over `ours`, the right cell and score", all(abs(p[w]["ratio"] - v) < 0.005 for p, v in zip(r["parts"], (0.7, 1.02, 0.8)) for w in ("ordinary", "large")))
        ok("switch, in the first lines of the text", r["answer"][0] == X.SWITCH and f"**{X.SWITCH}.**" in r["markdown"][:700] and "owner's decision" in r["markdown"] and "DEVELOPMENT" in r["markdown"])
        r = records(d, good, dict(good, K=(1.2, 1.0)))
        ok("large runs against it in K: keep, and K is named", r["answer"][0] == X.KEEP and "RET in K (WITHHELD)" in r["answer"][1] and "in C" not in r["answer"][1] and "in N" not in r["answer"][1])
        r = records(d, dict(good, N=(1.0, 1.3)), dict(good, N=(1.0, 1.3)))
        ok("worse where nothing returns: keep, and N is named", r["answer"][0] == X.KEEP and "ALL in N (FAILED)" in r["answer"][1])
        m = dict(V.basis({"streams": "3"}, False), commit="0" * 40)
        f = next(Path(d).glob("ours_C_*.json"))
        whole = f.read_text()
        for what, change in (("one large repetition", lambda q: q["large"]["both"].pop()), ("a batch missing", lambda q: q["runs"]["ours"][0]["theta"].pop()), ("an estimate that is not finite", lambda q: q["large"]["ours"][1]["theta"][3].__setitem__(2, None))):
            q = json.loads(whole)
            change(q)
            f.write_text(json.dumps(q))
            ok(f"{what}: no reading", refused(lambda: T.make(d, m, {}), "no reading"))
        f.write_text(whole)
        theta = T.gather(Path(d), m)[0]
        ok("a stream fewer than planned: no reading", refused(lambda: T.judged(theta, dict(C=3, K=4, N=3)), "RET in K", "no reading") and T.judged(theta, dict(C=3, K=3, N=3))[1][0] == X.KEEP)
        ok("a study with other streams than the specification's: no reading", refused(lambda: T.make(d, dict(m, development=False), {}), "no reading"))
        f.write_text(f.read_text().replace(V.VERSION, "v5.32"))
        ok("a record of another launch is refused", refused(lambda: T.gather(Path(d), dict(V.basis({"streams": "3"}, False))), "not that job"))


def t_unused():
    with tempfile.TemporaryDirectory() as d:
        for f, text in {"a/ours_K_34150.json": "{}", "b/x.py": "seed = 34260", "c/y.json": '{"seed": 34901}', "d/n.md": "stream seeds 34100 to 34229", "e/z.py": "seed = 34350\nn = 34120", "figs/recall/s33/q.json": '{"seed": 34100}',
                        "figs/recall/s33/ours_34000.json": "{}", "figs/recall/s34/ours_C_34000.json": "{}"}.items():
            Path(d, f).parent.mkdir(parents=True, exist_ok=True)
            Path(d, f).write_text(text)
        r = U.used(d)
        ok("a name, code and a record are found, a note is named, other numbers are not; of s33 only names are read",
           sorted(v.split(":")[0] for v in r["used"]) == ["a/ours_K_34150.json", "b/x.py", "c/y.json", "figs/recall/s33/ours_34000.json"] and [v.split(":")[0] for v in r["named"]] == ["d/n.md"])


def launcher(out, dev: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, BRPC_V534_DEV=dev, BRPC_V534_OUT=str(out), BRPC_V534_WORKERS="1", PATH=f"{V.ROOT}/tools/mac/bin:{os.environ['PATH']}")
    return subprocess.run(["/bin/bash", str(V.ROOT / V.LAUNCHER)], env=env, capture_output=True, text=True, cwd=V.ROOT)


def t_launch():
    V.precheck()
    ok("the study is 224 streams and takes no settings", len(V.jobs("ours", V.launch({}, True))) == 224 and refused(lambda: V.launch({"streams": "1"}, True), "specification"))
    ok("development may not write into a study's folder, the study not elsewhere", refused(lambda: V.check_launch(V.ROOT / "figs/recall/s33/x", False), "may not write") and refused(lambda: V.check_launch("/tmp/x", True), "writes to"))
    code = {*V.basis({"streams": "1"}, False)["code"]}
    ok("the key has the files that make a record, v5.32's filter among them, and none that only reads them", {*V.RUNS, "tools/recall_prior/filters.py", "tools/recall_prior/laws.py", "tools/recall_several/filters.py"} <= code and not {*V.SUMMARY} & code)
    with tempfile.TemporaryDirectory() as d:
        dev, name, log = "--streams 1 --cells N --batches 15", "ours_N_34900", lambda: Path(d, "s34_v534_run.log").read_text()
        Path(d, f"{name}.json").mkdir()                  # the record cannot be written
        r = launcher(d, dev)
        ok("a failed job ends the launcher with 1, and there is no report", r.returncode == 1 and f"DONE {name} rc=1" in log() and f"MISSING {name}" in log() and not Path(d, "report.json").exists())
        Path(d, f"{name}.json").rmdir()
        ok("the same command resumes: record, report, exit code 0", launcher(d, dev).returncode == 0 and "DEVELOPMENT, no result" in Path(d, "report.md").read_text())
        at = Path(d, f"{name}.json").stat().st_mtime_ns
        ok("... and again: nothing is made twice", launcher(d, dev).returncode == 0 and Path(d, f"{name}.json").stat().st_mtime_ns == at)
        ok("other settings are refused in the same folder", "other runs" in launcher(d, dev.replace("15", "16")).stderr)
        m = json.loads(Path(d, "manifest.json").read_text())
        m["code"]["tools/recall_prior/laws.py"] = "0" * 64
        Path(d, "manifest.json").write_text(json.dumps(m))
        ok("changed code is refused", refused(lambda: V.read_manifest(d, False), "changed since the launch", "tools/recall_prior/laws.py"))


TESTS = [t_streams, t_arms, t_readings, t_report, t_unused, t_launch]


def main(names) -> int:
    known = {f.__name__: f for f in TESTS}
    for f in [known[n] for n in names] or TESTS:
        t0 = time.perf_counter()
        print(f"---- {f.__name__}", flush=True)
        f()
        print(f"     {time.perf_counter() - t0:.0f} s", flush=True)
    ok("nobody asked for a stream of the study", not ASKED)
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
