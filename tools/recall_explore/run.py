"""The one runner of the exploratory studies v5.13 and v5.14.  Run from the repository root:

    python -m tools.recall_explore.run v513 --seed S --redraw J --json OUT [--study]     one redraw: every comparison
    python -m tools.recall_explore.run v514 --seed S --json OUT [--study]                one seed: every condition
    python -m tools.recall_explore.run manifest v513 --out FOLDER [--study | --seeds S .. --redraws J]
    python -m tools.recall_explore.run manifest v514 --out FOLDER [--study | --seeds S ..]
    python -m tools.recall_explore.run precheck

--study: the study's own seeds (2300-2302; 2400-2499), and only from committed code: refused when calib, tools/recall_explore or one of
the two launchers differs from HEAD (core.uncommitted), at the launch and at every run.  Without it a development run: the seeds
of BOTH studies are refused in either.  1090-1092 (v5.12) are refused always.  A
record carries the key of its study's manifest (design, code, data: core.make_manifest); the summaries refuse a record of another
key.  manifest writes <folder>/manifest.json, or checks the one there (a resumed launch).  The launchers
figs/recall/logs/s13_v513_run.sh and s14_v514_run.sh call this; summaries: tools/recall_explore/summarize_v513.py, summarize_v514.py."""
from __future__ import annotations

import argparse
import sys

from calib.recall import dim_screen as D

from . import core as C
from . import gen_v513, gen_v514

GENS = {"v513": gen_v513, "v514": gen_v514}


def manifest(study: str, seeds=None, redraws=None, is_study: bool = False) -> dict:
    """The manifest of a study (its seeds) or of a development set."""
    g = GENS[study]
    if is_study and (seeds or redraws):
        C.fail("--study takes no --seeds or --redraws")
    seeds = g.SEEDS if is_study else tuple(seeds or ())
    if not seeds:
        C.fail("a development manifest needs --seeds")
    for s in seeds:
        C.check_seed(study, s, is_study)
    if study == "v513":
        redraws = g.REDRAWS if redraws is None else int(redraws)
        if redraws < 1:
            C.fail("--redraws must be at least 1")
        r = g.runs(seeds, redraws)
    elif redraws is not None:
        C.fail("--redraws is for v513")
    else:
        r = g.runs(seeds)
    return C.make_manifest(study, g.design(), g.GEN, g.SPEC, r, not is_study)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for s in GENS:
        p = sub.add_parser(s)
        p.add_argument("--seed", type=int, required=True)
        if s == "v513":
            p.add_argument("--redraw", type=int, required=True)
        p.add_argument("--json", required=True)
        p.add_argument("--study", action="store_true")
    p = sub.add_parser("manifest")
    p.add_argument("name", choices=tuple(GENS))
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    p.add_argument("--seeds", type=int, nargs="+", default=None)
    p.add_argument("--redraws", type=int, default=None)
    sub.add_parser("precheck")
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        C.precheck()
        return 0
    if a.study:
        C.check_committed()
    if a.cmd == "manifest":
        C.precheck()
        m = manifest(a.name, a.seeds, a.redraws, a.study)
        C.write_manifest(a.out, m)
        print(f"{a.out}/manifest.json: {len(m['runs'])} runs, key {m['key'][:12]}")
        return 0
    g = GENS[a.cmd]
    C.check_seed(a.cmd, a.seed, a.study)
    if a.cmd == "v513" and not 0 <= a.redraw < (g.REDRAWS if a.study else 10 ** 6):
        C.fail(f"v513: no redraw {a.redraw}")
    key = C.make_manifest(a.cmd, g.design(), g.GEN, g.SPEC, {}, not a.study)["key"]
    rec = g.record(a.seed, a.redraw) if a.cmd == "v513" else g.record(a.seed)
    rec.update(manifest=key, development=not a.study, commit=C.git("rev-parse", "HEAD"))
    D.write_json_atomic(a.json, rec)
    print(f"{rec['version']}: seed {a.seed}" + (f" redraw {a.redraw}" if a.cmd == "v513" else "")
          + f", {len(rec['queries']['n'])} rows, {rec['seconds']:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
