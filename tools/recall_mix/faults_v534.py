"""Faults injected on purpose into v5.34, in the reading, the report and the mapping of the arms: every one must make a check of test_v534.py fail.  Run from the repository root:

    python -m tools.recall_mix.faults_v534

As v5.32's, one after another: each fault is an edit of a temporary copy of this package (everything else is linked), whose text must occur exactly once; first the unchanged copy has to pass."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.recall_prior import faults_v532 as B

P = "tools/recall_mix/"
ST, AR, RE, RP = (f"{P}{f}.py" for f in ("streams", "arms", "readings", "report"))
FAULTS = [
    ("`both` runs the law of `ours`", "t_arms", (AR, "filters.Several(st, a, rep), arm)", "filters.Several(st, a, rep), \"ours\" if arm == \"both\" else arm)")),
    ("`both` runs the pooled law", "t_arms", (AR, "filters.Several(st, a, rep), arm)", "filters.Several(st, a, rep), \"pooled\" if arm == \"both\" else arm)")),
    ("`pooled` and `reset` are exchanged", "t_arms", (AR, "filters.Several(st, a, rep), arm)", "filters.Several(st, a, rep), dict(pooled=\"reset\", reset=\"pooled\").get(arm, arm))")),
    ("no large runs of `both`", "t_arms", (AR, "MANY = (\"ours\", \"both\")", "MANY = (\"ours\", \"pooled\")")),
    ("the large runs are ordinary ones", "t_arms", (AR, "settings._replace(**large)", "settings")),
    ("the large runs repeat the ordinary random numbers", "t_arms", (AR, "REPETITIONS + i)", "i)")),
    ("(a) allows 5 % too", "t_readings", (RE, "g[\"high\"] < 1.0 if part", "g[\"high\"] < MARGIN if part")),
    ("(b) needs a gain", "t_readings", (RE, "g[\"high\"] <= MARGIN", "g[\"high\"] < 1.0")),
    ("(b) looks at the ratio's lower end", "t_readings", (RE, "g[\"high\"] <= MARGIN", "g[\"low\"] <= MARGIN")),
    ("the margin is 1.10", "t_readings", (RE, "MARGIN = 1.05", "MARGIN = 1.10")),
    ("(a) and (b) are exchanged", "t_readings", (RE, "part == PARTS[0]", "part != PARTS[0]")),
    ("one kind of runs is enough", "t_readings", (RE, "HELD if a and b else", "HELD if a or b else")),
    ("the large runs are not asked", "t_readings", (RE, "keeps(part, ordinary), keeps(part, large)", "keeps(part, ordinary), keeps(part, ordinary)")),
    ("a missing interval passes", "t_readings", (RE, "return NOTHING", "return HELD")),
    ("WITHHELD counts as held", "t_readings", (RE, "if words[c, s] != HELD]", "if words[c, s] not in (HELD, WITHHELD)]")),
    ("K is not a part", "t_readings", (RE, "(\"C\", \"RET\"), (\"K\", \"RET\"))", "(\"C\", \"RET\"))")),
    ("(b) is read on ALL", "t_readings", (RE, "(\"K\", \"RET\"))", "(\"K\", \"ALL\"))")),
    ("the recommendation is turned round", "t_readings", (RE, "return KEEP, f", "return SWITCH, f")),
    ("the ratio is turned round", "t_readings", (RE, "PAIR = (\"both\", \"ours\")", "PAIR = (\"ours\", \"both\")")),
    ("the report's large column is the ordinary one", "t_report", (RP, "large=T.contrast(theta, c, \"large\", X.PAIR, s)", "large=T.contrast(theta, c, \"ordinary\", X.PAIR, s)")),
    ("the report reads another score", "t_report", (RP, "ordinary=T.contrast(theta, c, \"ordinary\", X.PAIR, s)", "ordinary=T.contrast(theta, c, \"ordinary\", X.PAIR, \"ALL\")")),
    ("fewer streams than planned get a reading", "t_report", (RP, "r[w][\"n\"] != planned.get(r[\"cell\"], 0)", "r[w][\"n\"] > planned.get(r[\"cell\"], 0)")),
    ("the levels of K are those of C", "t_streams", (ST, "dict(levels=0)) if u.cell == \"C\"", "dict(levels=0)) if u.cell in \"CK\"")),
    ("development may build the study's streams", "t_streams", (ST, "        if not real:\n            fail(\"a stream of the study is built by the study alone\")\n", "")),
]


def check(root: Path, tests: str) -> tuple:
    """(passed, failed or crashed; the words) of the checks on a copy, which comes first on the path."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BRPC_", "PYTHONPATH"))}
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "tools.recall_mix.test_v534", *tests.split()], cwd=root, capture_output=True, text=True, timeout=900,
                       env=dict(env, OMP_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(root)))
    said = [v[6:] for v in r.stdout.splitlines() if v.startswith("FAIL")]
    return ("passed", "") if r.returncode == 0 else ("failed", said[0]) if said else ("crashed", (r.stderr.strip().splitlines() or ["no words"])[-1])


def main() -> int:
    B.P, B.SP, B.LA, bad = P, "docs/notes/v534_spec.md", "figs/recall/logs/s34_v534_run.sh", []             # for B.copy: which files are copies
    with tempfile.TemporaryDirectory() as td:
        home = Path(td).resolve()
        B.copy(home / "clean")
        wrong = [f"{what}: {v}" for what, _, e in FAULTS for v in B.look(home / "clean", [e])]
        kind, words = ("not run", "; ".join(wrong)) if wrong else check(home / "clean", " ".join(sorted({t for _, t, _ in FAULTS})))
        print(f"the unchanged copy: {kind} {words}", flush=True)
        if kind != "passed":
            return 1
        for k, (what, tests, (f, old, new)) in enumerate(FAULTS, 1):
            B.copy(home / f"f{k}")
            at = home / f"f{k}" / f
            at.write_text(at.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
            kind, words = check(home / f"f{k}", tests)
            shutil.rmtree(home / f"f{k}")
            bad += [k] * (kind != "failed")
            print(f"{'caught' if kind == 'failed' else 'NOT CAUGHT':10s} {k:3d} {what}  [{tests}: {kind}] {words[:150]}", flush=True)
    print(f"{len(FAULTS) - len(bad)} of {len(FAULTS)} faults caught" + f"; NOT caught: {bad}" * bool(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
