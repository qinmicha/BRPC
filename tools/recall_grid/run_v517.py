"""The runner of v5.17 (specification docs/notes/v517_spec.md; records gen_v517.py, timing timing.py).  Run from the repository root:

    python -m tools.recall_grid.run_v517 manifest --out FOLDER [--study | --seeds S ..]
    python -m tools.recall_grid.run_v517 jobs --out FOLDER                  the manifest's runs without the timing, the long ones first
    python -m tools.recall_grid.run_v517 run NAME --out FOLDER [--study]    one run: FOLDER/NAME.json
    python -m tools.recall_grid.run_v517 timing --out FOLDER [--study]      reading 4, alone and last: FOLDER/timing.json
    python -m tools.recall_grid.run_v517 precheck

NAME: four_s<seed>, drift_s<seed>, mode0_s<seed>, R4_ R20_ P4_ P20_s<seed>_k<split>.
manifest: v5.8's precheck, the numbers of the specification, then FOLDER/manifest.json (design, sha256 of the code and data a record depends
on, runs), or the check that the one there is the same (a resumed launch).
--study: the 79 runs of the specification, and only from committed code: refused when one of COMMITTED (calib, tools/recall_explore,
tools/recall_const, this package, the launcher, the specification) differs from HEAD, at the launch and at every run.  Without it a
development set: --seeds, each once in every part (split ids 950, 951, ..); the study seeds of v5.8 and v5.13-v5.17 are refused.  Seeds
1090-1092 and split ids 500-529 (v5.12) are refused always.  A development folder is never the study's or inside it.  Every run compares its
own code, data and design with its folder's manifest before it starts and carries that key.  The manifest also holds the specification's
sha256, beside the key: the summary refuses another text.
timing: refused while a run is going on on this machine (timing.py), and before every other run of the manifest is there."""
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
from tools.recall_const import gen_v516 as G16
from tools.recall_const import grid
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_explore import gen_v515 as G5

from . import exact as E
from . import gen_v517 as G
from . import timing as TM

LAUNCHER = "figs/recall/logs/s17_v517_run.sh"
COMMITTED = ("calib", "tools/recall_explore", "tools/recall_const", "tools/recall_grid", LAUNCHER, G.SPEC)
CODE = (*(f"tools/recall_grid/{f}.py" for f in ("arms", "exact", "gen_v517", "particles", "run_v517", "timing")),
        *(f"tools/recall_const/{f}.py" for f in ("arms", "grid", "stress")),
        *(f"tools/recall_explore/{f}.py" for f in ("core", "disperse", "gen_v514")),
        *(p for p in C.CODE if p.startswith("calib/")), "calib/v3_utils.py")
SPLITS_V512 = range(500, 530)
TAKEN = {"v5.8": tuple(S8.SEEDS), "v5.13": C.STUDY_SEEDS["v513"], "v5.14": C.STUDY_SEEDS["v514"], "v5.15": G5.SEEDS, "v5.16": G16.SEEDS,
         "v5.17": (*G.SEEDS, *G.SEEDS_H)}
TAKEN_SPLITS = {"v5.8 and v5.16": tuple(k for s in S8.SEEDS for k in S8.split_ids(s)), "v5.17": G.SPLITS_H}
TIMING = "timing"


# ------------------------------------------------------------------------------------------------------------ runs
def parse(name: str) -> tuple:
    """(part, seed, split id or None) of a run's name."""
    m = re.fullmatch(r"(?:(four|drift|mode0)_s(\d+)|(R4|R20|P4|P20)_s(\d+)_k(\d+))", name)
    v = [x for x in m.groups() if x is not None] if m else []
    key = (v[0], int(v[1]), int(v[2]) if len(v) > 2 else None) if m else None
    if key is None or G.name_of(*key) != name:
        C.fail(f"{name}: not the name of a v5.17 run")
    return key


def check_run(key: tuple, is_study: bool) -> None:
    """Refuses a run that is not for this kind of launch (module text)."""
    part, seed, split = key
    if seed in C.RESERVED or split in SPLITS_V512:
        C.fail(f"{G.name_of(*key)}: a seed or split id of the frozen v5.12")
    if is_study:
        if key not in G.runs():
            C.fail(f"{G.name_of(*key)}: not a run of the study")
        return
    for v, s in TAKEN.items():
        if seed in s:
            C.fail(f"{G.name_of(*key)}: seed {seed} is a study seed of {v}: not for a development run")
    for v, s in TAKEN_SPLITS.items():
        if split in s:
            C.fail(f"{G.name_of(*key)}: split id {split} is a study's ({v}): not for a development run")


def timed(m: dict) -> list:
    """The seeds of the timing: the first ones of the manifest's fresh runs."""
    return sorted(parse(n)[1] for n in m["runs"] if n.startswith("four_"))[:TM.TIMED]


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
        return dict(
            points=f(r"Grid with ([\d,]+) points \(candidate\); ([\d,]+) points \(numerical reference\)"),
            h=f(r"with h = (0\.\d+) and 1,024 particles")[0],
            cut=f(r"Z\(H\)/Z\(U\) > (\d)/(\d)"),
            four=f(r"Fresh, four rows: (\d+) seeds (\d+)-(\d+), v5\.14's emulator-plus-noise generator \(N\(0, (0\.\d+)\^2\)\)"),
            levels=f(r"eight (\d+)-batch segments, a random permutation of the levels (\d+), (\d+), (\d+), (\d+) min repeated twice"),
            drift=f(r"(\d+) uninterrupted batches of (\d+) rows, theta_t = (\d+\.\d) \+ (\d+\.\d) sin\(2 pi t / (\d+) \+ phi\)"),
            history=f(r"seeds (\d+)-(\d+) paired with splits (\d+)-(\d+)"),
            particles=f(r"systematic resampling: (\d+), ([\d,]+) \(standard\), ([\d,]+), ([\d,]+) particles"),
            variants=f(r"At ([\d,]+) also")[0])
    except AttributeError:
        C.fail(f"{G.SPEC}: a constant of the runs was not found")


def precheck() -> None:
    """core.precheck (v5.8's configuration, the veto's cut) and the specification's numbers."""
    C.precheck()
    s, S = spec_numbers(), C.context().S
    want = dict(points=list(E.POINTS), h=S["h"], cut=[1.0, 3.0], four=[len(G.SEEDS), G.SEEDS[0], G.SEEDS[-1], G.NOISE],
                levels=[G.LENGTH, *G.LEVELS], drift=[G.DRIFT, G.ROWSD, G.MID, G.AMP, G.PERIOD],
                history=[G.SEEDS_H[0], G.SEEDS_H[-1], G.SPLITS_H[0], G.SPLITS_H[-1]],
                particles=[G.ARMS[a][0] for a in ("pf512", "pf1024", "pf1201", "pf4096")], variants=1024)
    if s != want or grid.POINTS != E.POINTS[0]:
        C.fail(f"the constants are not those of {G.SPEC}: {s}")
    if [G.ARMS[a] for a in G.ARMS if a.startswith("pf1024")] != [(1024, x) for x in ("systematic", "ancestors", "redraws")] or len(G.ARMS) != 6:
        C.fail(f"the particle arms are not those of {G.SPEC}")
    for w in ("every one two batches late; every other one missed, the first included",
              "Four independent repetitions of every particle arm per stream", "R4 also late and missed; uninterrupted mode 0",
              "randomised rounding of M h, randomised assignment, transition marginals kept"):
        if w not in spec_text():
            C.fail(f"{G.SPEC} does not say: {w}")
    if G.T.DELAY != 2 or G.REPS != 4:
        C.fail(f"the delay or the repetitions are not those of {G.SPEC}")


# ------------------------------------------------------------------------------------------------------------ manifest
def design() -> dict:
    return dict(G.design(), timing=dict(seeds=TM.TIMED, repeats=TM.REPEATS, settings=[list(x) for x in TM.SETTINGS],
                                        implementations=list(TM.IMPLEMENTATIONS)))


def basis() -> dict:
    """What a record depends on: design, sha256 of the code and data; key = their digest.  "calib/**/*.py": one digest over everything calib holds,
    since importing any part of it loads much of the rest."""
    files = sorted((C.ROOT / "calib").rglob("*.py"))
    calib = hashlib.sha256("".join(f"{p.relative_to(C.ROOT)} {C.sha256(p)}\n" for p in files).encode()).hexdigest()
    b = dict(study=G.STUDY, design=design(), code={**{p: C.sha256(C.ROOT / p) for p in CODE}, "calib/**/*.py": calib},
             data={p: C.sha256(C.ROOT / p) for p in C.DATA})
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def manifest(seeds: Sequence[int] = None, is_study: bool = False) -> dict:
    """The manifest of the study (is_study) or of a development set: basis(), its runs, and beside the key the specification and commit."""
    if is_study and seeds:
        C.fail("--study takes no --seeds")
    if not is_study and not seeds:
        C.fail("a development manifest needs --seeds")
    if seeds and len(set(seeds)) != len(seeds):
        C.fail("--seeds: a seed twice")
    r = G.runs(None if is_study else seeds)
    for k in r:
        check_run(k, is_study)
    return dict(basis(), spec=dict(file=G.SPEC, sha256=C.sha256(C.ROOT / G.SPEC)), commit=C.git("rev-parse", "HEAD"), development=not is_study,
                runs=sorted([*r.values(), TIMING]))


def ordered(names: Sequence[str]) -> list:
    """The runs of a manifest in launch order, without the timing: the long ones first (gen_v517.PARTS)."""
    return sorted((n for n in names if n != TIMING), key=lambda n: (G.PARTS.index(parse(n)[0]), *(-1 if x is None else x for x in parse(n)[1:])))


def check_folder(out, name: str, is_study: bool, key: str) -> dict:
    """The run belongs to its folder's manifest (returned), whose code, data and design are the present ones (module text)."""
    m = C.read_manifest(out)
    if m.get("study") != G.STUDY or m.get("development") is not (not is_study) or name not in m["runs"]:
        C.fail(f"{name} is not a run of {out}/manifest.json" + " (a development set)" * bool(m.get("development")))
    if m["key"] != key:
        C.fail(f"{out}/manifest.json: the code, data or design changed since the launch; records of two versions are not mixed")
    return m


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=None)
    p = sub.add_parser("jobs")
    p.add_argument("--out", required=True)
    p = sub.add_parser("run")
    p.add_argument("name")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    p = sub.add_parser(TIMING)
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
        precheck()
        m = manifest(a.seeds, a.study)
        C.write_manifest(a.out, m)
        print(f"{a.out}/manifest.json: {len(m['runs'])} runs, key {m['key'][:12]}")
        return 0
    name = TIMING if a.cmd == TIMING else a.name
    k = None if a.cmd == TIMING else parse(name)
    if k:
        check_run(k, a.study)
    key = basis()["key"]
    m = check_folder(a.out, name, a.study, key)
    if k:
        rec = G.record(*k)
    else:
        miss = [n for n in m["runs"] if n != TIMING and not (Path(a.out) / f"{n}.json").is_file()]
        if miss:
            C.fail(f"the timing comes after the runs: {len(miss)} are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")
        rec = TM.record(timed(m))
    rec.update(manifest=key, development=not a.study, commit=C.git("rev-parse", "HEAD"))
    D.write_json_atomic(str(Path(a.out) / f"{name}.json"), rec)
    print(f"{rec['version']}: {name}, " + (f"{len(rec['queries']['n'])} queries, " if k else "") + f"{rec['seconds']:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
