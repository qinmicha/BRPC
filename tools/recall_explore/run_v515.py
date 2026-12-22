"""The runner of v5.15 (specification docs/notes/v515_spec.md; records gen_v515.py).  Run from the repository root:

    python -m tools.recall_explore.run_v515 manifest --out FOLDER [--study | --seeds S .. [--real N]]
    python -m tools.recall_explore.run_v515 jobs --out FOLDER                  the manifest's runs, one name per line, the long ones first
    python -m tools.recall_explore.run_v515 run NAME --out FOLDER [--study]    one run: FOLDER/NAME.json
    python -m tools.recall_explore.run_v515 precheck

NAME: syn_s<seed> (v5.14's generator), near_s<seed>_r<redraw> (v5.13's near-repeats), R4_s<seed>_k<split>, P4_s<seed>_k<split> (v5.8's
redraws).  manifest: v5.8's precheck, then FOLDER/manifest.json (design, sha256 of the code and data a record depends on, runs), or the
check that the one there is the same (a resumed launch).
--study: the 150 runs of the specification, and only from committed code: refused when calib, tools/recall_explore or the launcher
figs/recall/logs/s15_v515_run.sh differs from HEAD (the guard of v5.14), at the launch and at every run.  Without it a development
set: --seeds, each once in syn and N times (default 1) in near, R4 and P4 (split ids 950, 951, ..); the seeds of v5.8, v5.13, v5.14
and v5.15 are refused, so no development run previews a study run or shows the new arms on v5.14's seeds.  Seeds 1090-1092 and split ids
500-529 (v5.12) are refused always.  A development folder is never the study's or inside it.
Every run compares its own code, data and design with its folder's manifest before it starts and carries that key: an edit during a
launch stops the runs that have not started instead of leaving records of two versions (consultation 28)."""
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

from . import common as M
from . import core as C
from . import disperse as P
from . import gen_v515 as G

LAUNCHER = "figs/recall/logs/s15_v515_run.sh"
COMMITTED = ("calib", "tools/recall_explore", LAUNCHER)
CODE = tuple(f"tools/recall_explore/{f}.py" for f in ("core", "disperse", "gen_v513", "gen_v514", "gen_v515", "run_v515")) + tuple(
    p for p in C.CODE if p.startswith("calib/"))
SPLITS_V512 = range(500, 530)
TAKEN = {"v5.8": tuple(S8.SEEDS), "v5.13": C.STUDY_SEEDS["v513"], "v5.14": C.STUDY_SEEDS["v514"], "v5.15": G.SEEDS}


# ------------------------------------------------------------------------------------------------------------ runs
def parse(name: str) -> tuple:
    """(part, seed, redraw or split id or None) of a run's name."""
    m = re.fullmatch(r"(?:(syn)_s(\d+)|(near)_s(\d+)_r(\d+)|(R4|P4)_s(\d+)_k(\d+))", name)
    v = [x for x in m.groups() if x is not None] if m else []
    key = (v[0], int(v[1]), int(v[2]) if len(v) > 2 else None) if m else None
    if key is None or G.name_of(*key) != name:
        C.fail(f"{name}: not the name of a v5.15 run")
    return key


def check_run(key: tuple, is_study: bool) -> None:
    """Refuses a run that is not for this kind of launch (module text)."""
    part, seed, j = key
    if seed in C.RESERVED or (part in G.REAL and j in SPLITS_V512):
        C.fail(f"{G.name_of(*key)}: a seed or split id of the frozen v5.12")
    if is_study:
        if key not in G.runs():
            C.fail(f"{G.name_of(*key)}: not a run of the study")
        return
    for v, s in TAKEN.items():
        if seed in s:
            C.fail(f"{G.name_of(*key)}: seed {seed} is a study seed of {v}: not for a development run")
    if part in G.REAL and (part, j) in {(p, k) for p, _, k in G.runs()}:
        C.fail(f"{G.name_of(*key)}: split id {j} is the study's: not for a development run")


# ------------------------------------------------------------------------------------------------------------ guards
def uncommitted(root=None) -> list:
    """core.uncommitted for this study's paths: what of COMMITTED is not as in HEAD (changed, staged, deleted, new), and paths HEAD does
    not hold (the launcher sits in a gitignored folder: git status alone would not name an unadded one)."""
    git = lambda *a: subprocess.run(["git", "-C", str(C.ROOT if root is None else root), *a], capture_output=True, text=True)
    st = git("status", "--porcelain", "--untracked-files=all", "--", *COMMITTED)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    return st.stdout.splitlines() + [f"not in HEAD: {p}" for p in COMMITTED if not git("ls-tree", "HEAD", "--", p).stdout.strip()]


def check_committed() -> None:
    bad = uncommitted()
    if bad:
        C.fail("the study runs only from committed code (calib, tools/recall_explore and the launcher equal to HEAD): " + "; ".join(bad[:6])
               + " ..." * (len(bad) > 6))


def spec_numbers() -> dict:
    """The constants as the specification prints them."""
    t = " ".join((C.ROOT / G.SPEC).read_text(encoding="utf-8").split())
    f = lambda p: re.search(p, t)
    tau, seeds = f(r"mixture: tau = \(([^)]*)\) min, pi_k = 1/4"), f(r"seeds (\d+)-(\d+), 36 settings")
    fixed = f(r"one tau = sqrt\((1\.3125)\) = (1\.146) min")
    if not (tau and fixed and seeds):
        C.fail(f"{G.SPEC}: tau, the fixed tau or the seeds not found")
    return dict(taus=tuple(float(v) for v in tau.group(1).split(",")), var=float(fixed.group(1)), fixed=float(fixed.group(2)),
                seeds=(int(seeds.group(1)), int(seeds.group(2))), eps=float(f(r"Selection \(eps (0\.\d+)\)").group(1)),
                W=float(f(r"P_n = (0\.\d+) U").group(1)))


def precheck() -> None:
    """core.precheck (v5.8's configuration, the veto's cut) and the specification's numbers."""
    C.precheck()
    s = spec_numbers()
    if (s["taus"], s["eps"], s["W"], s["seeds"]) != (P.TAUS, C.EPS, C.W25, (G.SEEDS[0], G.SEEDS[-1])) or len(G.SEEDS) != 60 or len(
            G.CONDITIONS) != 72 or abs(P.TAU_FIXED ** 2 - s["var"]) > 1e-12 or round(P.TAU_FIXED, 3) != s["fixed"]:
        C.fail(f"tau, W, eps or the seeds are not those of {G.SPEC}")


# ------------------------------------------------------------------------------------------------------------ manifest
def basis() -> dict:
    """What a record depends on: design, sha256 of the code and data; key = their digest."""
    b = dict(study=G.STUDY, design=G.design(), code={p: C.sha256(C.ROOT / p) for p in CODE}, data={p: C.sha256(C.ROOT / p) for p in C.DATA})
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
    """The runs of a manifest in launch order: syn first (the long ones), then R4, P4, near."""
    return sorted(names, key=lambda n: (("syn", "R4", "P4", "near").index(parse(n)[0]), parse(n)[1:]))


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
