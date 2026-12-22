"""The runner of v5.16 (specification docs/notes/v516_spec.md; records gen_v516.py).  Run from the repository root:

    python -m tools.recall_const.run_v516 manifest --out FOLDER [--study | --seeds S .. [--real N]]
    python -m tools.recall_const.run_v516 jobs --out FOLDER                  the manifest's runs, one name per line, the long ones first
    python -m tools.recall_const.run_v516 run NAME --out FOLDER [--study]    one run: FOLDER/NAME.json
    python -m tools.recall_const.run_v516 precheck

NAME: stress_s<seed>, syn_s<seed>, near_s<seed>_r<redraw>, R4_ R20_ P4_ P20_ R4bounds_s<seed>_k<split>.
manifest: v5.8's precheck, the numbers of the specification, then FOLDER/manifest.json (design, sha256 of the code and data a record depends
on, runs), or the check that the one there is the same (a resumed launch).
--study: the 260 runs of the specification, and only from committed code: refused when one of COMMITTED (calib, tools/recall_explore, this
package, the wrapper of the paper's runner, the launcher, the specification) differs from HEAD, at the launch and at every run.  Without it
a development set: --seeds, each once in stress and syn and N times (default 1) in every real part (split ids 950, 951, ..); the seeds of
v5.8, v5.13, v5.14, v5.15 and v5.16 are refused.  Seeds 1090-1092 and split ids 500-529 (v5.12) are refused always.  A development folder is
never the study's or inside it.  Every run compares its own code, data and design with its folder's manifest before it starts and carries
that key.  The manifest also holds the specification's sha256, beside the key: the summary refuses another text."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from calib.recall import dim_screen as D
from calib.recall import summarize_v58 as S8
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore import gen_v514 as G4
from tools.recall_explore import gen_v515 as G5
from tools.recall_explore import run_v515 as RUN5

from . import arms as A
from . import gen_v516 as G
from . import grid

LAUNCHER = "figs/recall/logs/s16_v516_run.sh"
WRAPPER = "tools/compare_brpc_plantsim.py"       # runs the paper's PlantSim runner for the detector
COMMITTED = ("calib", "tools/recall_explore", "tools/recall_const", WRAPPER, LAUNCHER, G.SPEC)
CODE = tuple(f"tools/recall_const/{f}.py" for f in ("arms", "gen_v516", "grid", "run_v516", "stress")) + tuple(
    f"tools/recall_explore/{f}.py" for f in ("core", "disperse", "gen_v513", "gen_v514")) + tuple(
    p for p in C.CODE if p.startswith("calib/")) + (WRAPPER,)
SPLITS_V512 = range(500, 530)
TAKEN = {"v5.8": tuple(S8.SEEDS), "v5.13": C.STUDY_SEEDS["v513"], "v5.14": C.STUDY_SEEDS["v514"], "v5.15": G5.SEEDS, "v5.16": G.SEEDS}


# ------------------------------------------------------------------------------------------------------------ runs
def parse(name: str) -> tuple:
    """(part, seed, redraw or split id or None) of a run's name."""
    m = re.fullmatch(r"(?:(stress|syn)_s(\d+)|(near)_s(\d+)_r(\d+)|(R4bounds|R4|R20|P4|P20)_s(\d+)_k(\d+))", name)
    v = [x for x in m.groups() if x is not None] if m else []
    key = (v[0], int(v[1]), int(v[2]) if len(v) > 2 else None) if m else None
    if key is None or G.name_of(*key) != name:
        C.fail(f"{name}: not the name of a v5.16 run")
    return key


def check_run(key: tuple, is_study: bool) -> None:
    """Refuses a run that is not for this kind of launch (module text)."""
    part, seed, j = key
    if seed in C.RESERVED or (part in G.SPLIT and j in SPLITS_V512):
        C.fail(f"{G.name_of(*key)}: a seed or split id of the frozen v5.12")
    if is_study:
        if key not in G.runs():
            C.fail(f"{G.name_of(*key)}: not a run of the study")
        return
    for v, s in TAKEN.items():
        if seed in s:
            C.fail(f"{G.name_of(*key)}: seed {seed} is a study seed of {v}: not for a development run")
    if part in G.SPLIT and j in {k for p, _, k in G.runs() if p == part}:
        C.fail(f"{G.name_of(*key)}: split id {j} is the study's: not for a development run")


# ------------------------------------------------------------------------------------------------------------ guards
def uncommitted(root=None) -> list:
    """What of COMMITTED is not as in HEAD (changed, staged, deleted, new), and paths HEAD does not hold (the launcher sits in a gitignored
    folder: git status alone would not name an unadded one)."""
    git = lambda *a: subprocess.run(["git", "-C", str(C.ROOT if root is None else root), *a], capture_output=True, text=True)
    st = git("status", "--porcelain", "--untracked-files=all", "--", *COMMITTED)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    return st.stdout.splitlines() + [f"not in HEAD: {p}" for p in COMMITTED if not git("ls-tree", "HEAD", "--", p).stdout.strip()]


def check_committed() -> None:
    bad = uncommitted()
    if bad:
        C.fail(f"the study runs only from committed code and specification ({', '.join(COMMITTED)} equal to HEAD): " + "; ".join(bad[:6])
               + " ..." * (len(bad) > 6))


def spec_text() -> str:
    return " ".join((C.ROOT / G.SPEC).read_text(encoding="utf-8").split())


def spec_numbers() -> dict:
    """The constants of the runs as the specification prints them."""
    t, f = spec_text(), lambda p: [float(x.replace(",", "")) for x in re.search(p, t).groups()]
    try:
        return dict(points=f(r"on a ([\d,]+)-point grid of \[1, 30\] min")[0], h=f(r"hazard h = (0\.\d+)")[0],
                    eps=f(r"Selection D_n\^2 <= (0\.\d+)\^2")[0], cut=f(r"Z_n\(H_n\) / Z_n\(U\) > (\d)/(\d)"),
                    seeds=f(r"Synthetic: seeds (\d+)-(\d+), v5\.14's (\d+) settings with b = (\d+)"))
    except AttributeError:
        C.fail(f"{G.SPEC}: a constant of the runs was not found")


def precheck() -> None:
    """core.precheck (v5.8's configuration, the veto's cut), the specification's numbers and v5.15's dispersion scales."""
    C.precheck()
    s, s5, S = spec_numbers(), RUN5.spec_numbers(), C.context().S
    want = dict(points=grid.POINTS, h=S["h"], eps=C.EPS, cut=[1.0, 3.0],
                seeds=[G.SEEDS[0], G.SEEDS[-1], len(G.CONDITIONS) / len(G4.ORDERS), G.ROWS_B])
    if s != want or len(G.SEEDS) != 40 or abs(A.CUT + 1.0986122886681098) > 1e-12:
        C.fail(f"the constants are not those of {G.SPEC}: {s}")
    if A.TAUS["mixture"] != s5["taus"] or round(A.TAUS["fixed"][0], 3) != s5["fixed"] or C.W25 != s5["W"]:
        C.fail("the dispersion scales are not v5.15's")


# ------------------------------------------------------------------------------------------------------------ manifest
def basis() -> dict:
    """What a record depends on: design, sha256 of the code and data; key = their digest.  "calib/*.py": one digest over the paper's modules,
    which run the detector."""
    paper = hashlib.sha256("".join(f"{p.name} {C.sha256(p)}\n" for p in sorted((C.ROOT / "calib").glob("*.py"))).encode()).hexdigest()
    b = dict(study=G.STUDY, design=G.design(), code={**{p: C.sha256(C.ROOT / p) for p in CODE}, "calib/*.py": paper},
             data={p: C.sha256(C.ROOT / p) for p in C.DATA})
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def manifest(seeds: Sequence[int] = None, real: int = 1, is_study: bool = False) -> dict:
    """The manifest of the study (is_study) or of a development set: basis(), its runs, and beside the key the specification and commit."""
    if is_study and seeds:
        C.fail("--study takes no --seeds")
    if not is_study and not seeds:
        C.fail("a development manifest needs --seeds")
    if int(real) < 1:
        C.fail("--real must be at least 1")
    r = G.runs(None if is_study else seeds, real)
    for k in r:
        check_run(k, is_study)
    return dict(basis(), spec=dict(file=G.SPEC, sha256=C.sha256(C.ROOT / G.SPEC)), commit=C.git("rev-parse", "HEAD"), development=not is_study,
                runs=sorted(r.values()))


def ordered(names: Sequence[str]) -> list:
    """The runs of a manifest in launch order: the long ones first (gen_v516.PARTS)."""
    return sorted(names, key=lambda n: (G.PARTS.index(parse(n)[0]), *(-1 if x is None else x for x in parse(n)[1:])))


def check_folder(out, name: str, is_study: bool, key: str) -> None:
    """The run belongs to its folder's manifest, whose code, data and design are the present ones (module text)."""
    m = C.read_manifest(out)
    if m.get("study") != G.STUDY or m.get("development") is not (not is_study) or name not in m["runs"]:
        C.fail(f"{name} is not a run of {out}/manifest.json" + " (a development set)" * bool(m.get("development")))
    if m["key"] != key:
        C.fail(f"{out}/manifest.json: the code, data or design changed since the launch; records of two versions are not mixed")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=None)
    p.add_argument("--real", type=int, default=None)
    p = sub.add_parser("jobs")
    p.add_argument("--out", required=True)
    p = sub.add_parser("run")
    p.add_argument("name")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    sub.add_parser("precheck")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        precheck()
        return 0
    if a.cmd == "jobs":
        print("\n".join(ordered(C.read_manifest(a.out)["runs"])))
        return 0
    if a.study:
        check_committed()
    elif M.in_folder(a.out, G.DIR):
        C.fail(f"a development run may not write to the study folder {G.DIR} or inside it")
    if a.cmd == "manifest":
        if a.study and a.real is not None:
            C.fail("--study takes no --real")
        precheck()
        m = manifest(a.seeds, 1 if a.real is None else a.real, a.study)
        C.write_manifest(a.out, m)
        print(f"{a.out}/manifest.json: {len(m['runs'])} runs, key {m['key'][:12]}")
        return 0
    k = parse(a.name)
    check_run(k, a.study)
    key = basis()["key"]
    check_folder(a.out, a.name, a.study, key)
    rec = G.record(*k)
    rec.update(manifest=key, development=not a.study, commit=C.git("rev-parse", "HEAD"))
    D.write_json_atomic(str(Path(a.out) / f"{a.name}.json"), rec)
    print(f"{rec['version']}: {a.name}, {len(rec['queries']['n'])} queries, {rec['seconds']:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
