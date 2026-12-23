"""What the runners of v5.21 (run_v521.py) and of v5.12's companion (run_companion.py) share: manifest, guards, records, the command line.  v5.20's runner
(tools/recall_refit/run_v520.py) reads constants of its own module, so its functions are written again here with the study as an argument.

`me` is the module of a study:  STUDY, VERSION, SPEC, DIR, PARTS;  MODE0, whether its specification asks for the condition on mode 0;  SETTINGS {option of a development
launch: its type and number};  launch(given, real) -> (seeds, source), the seeds and what else a launch rests on, all of it checked;  noted(manifest) -> what the report shall
say of the launch but no job compares;  jobs(part, seeds) -> names;  design() -> constants;  precheck();  JOBS {part: function (name, folder, manifest) -> record}.

    manifest --out FOLDER (--study | the settings of a development launch)          FOLDER/manifest.json, or the check that the one there is the same
    jobs PART --out FOLDER                                                          the jobs of a part, one name per line
    run NAME --out FOLDER [--study]                                                 one job: FOLDER/NAME.json, written last: a job whose JSON exists has ended.  The
                                                                                    report has a text too, report.md, written after its record; both are taken away
                                                                                    when a report job starts, so no text stands without the record of a finished job
    precheck                                                                        the constants of the code are those of the specification

THE MANIFEST: what was given, the seeds, the source, the constants, the digests of every repository module a job imports (CODE, all of calib), of both launchers, of both
specifications and of the data, the versions of Python and of the libraries, the jobs.  Every job makes it again and compares, and stops at the end if it has imported
a repository module that is not in it.  Beside them, written once and never compared: the commit, and `noted`.  --study: committed files only (COMMITTED equal to HEAD;
Finder's .DS_Store files do not count), the study's own folder, no setting; checked at the launch and at every job.  Without it: a development run, in any folder outside the
two studies' own."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

import numpy as np

from tools.recall_emulator.run_v519 import read_json, sha256, write_bytes, write_json
from tools.recall_explore import common as M
from tools.recall_explore import core as C
from tools.recall_refit import filters as F
from tools.recall_refit import streams as S
from tools.recall_refit.run_v520 import BUNDLE, BUNDLE_SHA, versions

from . import report as P
from . import scores as X
from .networks import fail, load

ROOT = Path(__file__).resolve().parents[2]
SPECS = ("docs/notes/v521_spec.md", "docs/notes/v521_companion_spec.md")
LAUNCHERS = ("figs/recall/logs/s21_v521_run.sh", "figs/recall/logs/s21_companion_run.sh")
FOLDERS = ("figs/recall/s21", "figs/recall/s21_companion")
MODULES = dict(recall_nine=("networks", "streams", "scores", "report", "runner", "run_v521", "run_companion"),
               recall_refit=("networks", "streams", "filters", "scores", "report", "run_v520"),
               recall_emulator=("learners", "data", "choice", "frozen", "report", "variance", "run_v519"), recall_grid=("arms", "exact", "particles"),
               recall_const=("arms", "grid", "stress"), recall_explore=("core", "common", "disperse"))
CODE = tuple(f"tools/{p}/{f}.py" for p, files in MODULES.items() for f in ("__init__", *files))
COMMITTED = ("calib", *(f"tools/{p}" for p in MODULES), *LAUNCHERS, *SPECS, *C.DATA)


def split_ids(first: int, streams: Sequence[int], per: int) -> list:
    """Split ids per stream seed: first + 10 i + j, so j = the calibration block (split id mod 10)."""
    return [[first + 10 * i + j for j in range(per)] for i in range(len(streams))]


# ------------------------------------------------------------------------------------------------------------ digests
def code() -> Dict[str, str]:
    """"calib/**/*.py": one digest over everything calib holds."""
    files = sorted((ROOT / "calib").rglob("*.py"))
    calib = hashlib.sha256("".join(f"{p.relative_to(ROOT)} {sha256(p)}\n" for p in files).encode()).hexdigest()
    return {**{p: sha256(ROOT / p) for p in (*CODE, *LAUNCHERS)}, "calib/**/*.py": calib}


def specs() -> Dict[str, str]:
    return {p: sha256(ROOT / p) for p in SPECS}


def data() -> Dict[str, str]:
    d = {p: sha256(ROOT / p) for p in C.DATA}
    if not d[BUNDLE].startswith(BUNDLE_SHA):
        fail(f"{BUNDLE} is not the file in use ({BUNDLE_SHA}..)")
    return d


def unlisted() -> List[str]:
    """Repository modules this process has imported and the manifest does not hold.  (PyTorch names files that do not exist: torch.ops is "_ops.py".)"""
    seen = {os.path.relpath(os.path.realpath(f), ROOT) for f in (getattr(m, "__file__", None) for m in list(sys.modules.values())) if f and os.path.isfile(f)}
    return sorted(p for p in seen if not p.startswith(("..", "calib/", ".venv/")) and p not in CODE)


# ------------------------------------------------------------------------------------------------------------ guards
def uncommitted(root=None, paths: Sequence[str] = COMMITTED) -> List[str]:
    """What of these paths is not as in HEAD (changed, staged, deleted, new), and paths HEAD does not hold (figs/ is gitignored: git status alone would not name a file there
    that was never added).  Files called .DS_Store, and only they, are left out.  It takes no lock, so that a commit during a launch does not meet one."""
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT if root is None else root), "--no-optional-locks", *a], capture_output=True, text=True)
    st = git("status", "--porcelain", "--no-renames", "--untracked-files=all", "--", *paths)
    if st.returncode:
        return [f"git status failed: {st.stderr.strip()}"]
    lines, held = [v for v in st.stdout.splitlines() if v[3:].strip('"').split("/")[-1] != ".DS_Store"], set(git("ls-tree", "--name-only", "HEAD", "--", *paths).stdout.splitlines())
    return lines + [f"not in HEAD: {p}" for p in paths if p not in held]


def check_launch(me, out, real: bool) -> None:
    """The kind of the launch and its folder (module text)."""
    if not real:
        inside = [d for d in FOLDERS if M.in_folder(out, str(ROOT / d))]
        if inside:
            fail(f"a development run may not write to {inside[0]} or inside it")
        return
    if os.path.realpath(out) != os.path.realpath(ROOT / me.DIR):
        fail(f"the study writes to {me.DIR} only")
    bad = uncommitted()
    if bad:
        fail(f"the study runs only from committed files ({', '.join(COMMITTED)} equal to HEAD, file modes too): " + "; ".join(bad[:6]) + " ..." * (len(bad) > 6)
             + "; a launcher that was only made executable: chmod 644" * any(f in v for v in bad for f in LAUNCHERS))


def compare(me, want: dict, got: dict) -> None:
    """want, got {name: numbers}: the constants of the code against those of the specification."""
    bad = [k for k in want if len(want[k]) != len(got.get(k, ())) or not np.allclose(want[k], got[k], rtol=0, atol=1e-12)]
    if bad or want.keys() != got.keys():
        fail(f"the constants are not those of {me.SPEC}: {', '.join(bad) or 'names'}")


def spec_text(me) -> str:
    return " ".join((ROOT / me.SPEC).read_text(encoding="utf-8").split())


def numbers_in(me, patterns: Dict[str, str]) -> Dict[str, list]:
    """The numbers of the specification's sentences, words like "twenty" included."""
    text, word = spec_text(me), dict(twenty=20, five=5, six=6, nine=9, ten=10, eight=8, three=3, one=1)
    try:
        return {k: [float(word.get(v.lower(), v.replace(",", ""))) for v in re.search(p, text).groups()] for k, p in patterns.items()}
    except (AttributeError, ValueError):
        fail(f"{me.SPEC}: a constant was not found or is no number")


# ------------------------------------------------------------------------------------------------------------ manifest
def basis(me, given: dict, real: bool) -> dict:
    """What a record depends on; key = its digest."""
    seeds, source = me.launch(given, real)
    b = json.loads(json.dumps(dict(study=me.STUDY, development=not real, given=given, seeds=seeds, source=source, design=me.design(), versions=versions(), code=code(),
                                   data=data(), specs=specs())))
    return dict(b, key=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def changed(old: dict, now: dict) -> List[str]:
    """The names of what a manifest holds and is not so now."""
    parts = [(a, k) for a in ("source", "design", "versions", "code", "data", "specs") for k in sorted({*now[a], *old.get(a, {})})]
    return [k for k in ("study", "development", "given", "seeds", "jobs") if k in now and old.get(k) != now[k]] + \
        [f"{a} {k}" for a, k in parts if now[a].get(k) != old.get(a, {}).get(k)]


def advice(diff: Sequence[str]) -> str:
    """What to do when a library was updated between two jobs of a launch."""
    return "; a library was updated: bring back the versions that manifest.json names, then the same command again" * any(v.startswith("versions ") for v in diff)


def make_manifest(me, out, given: dict, real: bool) -> dict:
    """Writes the manifest, with what is only noted, or checks that the one there is this launch's."""
    m = basis(me, given, real)
    m.update(commit=C.git("rev-parse", "HEAD"), jobs=[n for p in me.PARTS for n in me.jobs(p, m["seeds"])])
    f = Path(out) / "manifest.json"
    if not f.is_file():
        m.update(noted=me.noted(m))
        write_json(f, m)
        return m
    old = read_json(f)
    diff = changed(old, m)
    if diff:
        fail(f"{f} is the manifest of other runs (different: {', '.join(diff)}); records of two versions are not mixed{advice(diff)}")
    return old


def read_manifest(me, out, real: bool) -> dict:
    """The folder's manifest, checked against this code and this kind of launch."""
    m = read_json(Path(out) / "manifest.json")
    if m.get("study") != me.STUDY or m.get("development") is not (not real):
        fail(f"{out}/manifest.json is that of a {'development' if m.get('development') else 'study'} folder of {m.get('study')}")
    now = basis(me, m["given"], real)
    diff = changed(m, now) or ["key"] * (m["key"] != now["key"])
    if diff:
        fail(f"{out}/manifest.json: changed since the launch: {', '.join(diff)}; records of two versions are not mixed{advice(diff)}")
    return m


# ------------------------------------------------------------------------------------------------------------ records
def own_record(me, out, name: str, m: dict) -> dict:
    """The record of a finished job of this launch."""
    r = read_json(Path(out) / f"{name}.json")
    bad = [k for k, v in dict(name=name, manifest=m["key"], development=m["development"], version=me.VERSION).items() if r.get(k) != v]
    if bad:
        fail(f"{name}.json is not that job of this launch ({', '.join(bad)})")
    return r


def load_networks(folder, record: dict, kinds: Sequence[str]) -> list:
    """The networks of these kinds, every file with the digest of the freeze record; they keep it."""
    return [load(Path(folder) / f"{k}.npz", v["sha256"]) for k, v in record["networks"].items() if v["kind"] in kinds]


def admitted(emu, freeze: dict) -> None:
    """Asks the guard that stands before every stream with responses of the plant (recall_refit.filters.frozen_in) beforehand: networks that it would turn away stop a launch, not
    each of its jobs."""
    if not F.frozen_in(freeze, emu):
        fail("the filter jobs would refuse these networks: by name and by the digests of their files they are not exactly those of the freeze record of a study")


def filter_run(name: str, out, st, emu, rec: dict, freeze: dict, digest: str) -> dict:
    """One stream under every emulator (recall_refit.filters.record, which compares freeze with what is loaded); the arrays go to NAME.npz."""
    a, seconds = F.record(st, emu, freeze)
    tmp = Path(out) / f"{name}.tmp{os.getpid()}.npz"
    np.savez(tmp, **a)
    os.replace(tmp, Path(out) / f"{name}.npz")
    return dict(part=st.part, seed=st.seed, split=st.split, real=st.real, names=emu.names, freeze=digest, arrays=sha256(Path(out) / f"{name}.npz"), corrections=rec,
                filter_seconds=seconds)


def load_run(me, name: str, out, m: dict, digest: str, st, names: Sequence[str]) -> tuple:
    """((part, seed, split), (names, arrays)) of a filter job, checked: this launch, this freeze record, the arrays it wrote, the design of its stream st (made again),
    the emulators it must have, laws that do not borrow are flat's, intervals in order and in the box."""
    rec, f = own_record(me, out, name, m), Path(out) / f"{name}.npz"
    want = dict(part=st.part, seed=st.seed, split=st.split, real=not m["development"], names=list(names), freeze=digest)
    bad = [k for k, v in want.items() if rec.get(k) != v] + ["arrays"] * (not f.is_file() or sha256(f) != rec.get("arrays"))
    if bad:
        fail(f"{name} is not that run ({', '.join(bad)})")
    with np.load(f, allow_pickle=False) as z:
        a = {k: z[k] for k in z.files}
    q, shape = S.queries(st), (len(names), len(F.FILTER_LAWS), len(a["n"]), len(F.STATS))
    bad = [k for k, v in q.items() if not np.array_equal(a[k], v)] + ["shape"] * (a["stat"].shape != shape or a["ev"].shape != (shape[0], shape[2]))
    if not bad:
        flat, borrow = a["stat"][:, 0], a["stat"][:, 1]
        lo, hi, pit = (a["stat"][..., F.STATS.index(k)] for k in ("lo", "hi", "pit"))
        bad += ["flat"] * (not np.array_equal(flat[:, ~a["fired"]], borrow[:, ~a["fired"]]) or not np.isneginf(a["ev"][:, ~a["fired"]]).all())
        bad += ["intervals"] * (not (np.isfinite(a["stat"]).all() and (lo <= hi).all() and lo.min() > 1 - 1e-6 and hi.max() < 30 + 1e-6))
        bad += ["pit"] * (not ((pit >= 0) & (pit <= 1 + 1e-12)).all()) + ["evidence"] * (not np.isfinite(a["ev"][:, a["fired"]]).all())
    if bad:
        fail(f"{name}.npz does not hold what this run writes ({', '.join(bad)})")
    return (st.part, st.seed, st.split), (list(names), a)


def report_record(me, m: dict, r: dict, digest: str, rests: Dict[str, str], fits: Optional[dict] = None) -> dict:
    """The record of the report job, and under "markdown" the text of report.md, which job writes after it.  Stops without a verdict unless the conditions are exactly the
    specification's, each with a number.  WHAT IS ASKED COMES FROM THE STUDY, mode 0 from its module and the number of ensembles from its manifest, not from the results."""
    bad = X.defects(r["main"]["conditions"], len(m["seeds"]["ensembles"]), me.MODE0)
    if bad:
        fail(f"not the conditions of the specification with their numbers, so no verdict: {'; '.join(bad[:4])}" + " ..." * (len(bad) > 4))
    text = P.report(r, m, rests, fits)
    clean = lambda x: {str(k): clean(v) for k, v in x.items()} if isinstance(x, dict) else [clean(v) for v in x] if isinstance(x, (list, tuple)) else \
        None if isinstance(x, float) and not math.isfinite(x) else x
    return dict(clean(r), passed=r["main"]["passed"], freeze=digest, text=hashlib.sha256(text.encode()).hexdigest(), markdown=text)


# ------------------------------------------------------------------------------------------------------------ jobs
def part_of(me, name: str, seeds: dict) -> str:
    for p in me.PARTS:
        if name in me.jobs(p, seeds):
            return p
    fail(f"{name}: not a job of this launch")


def check_order(me, out, part: str, seeds: dict) -> None:
    before = me.PARTS[:me.PARTS.index(part)]
    miss = [n for p in before for n in me.jobs(p, seeds) if not (Path(out) / f"{n}.json").is_file()]
    if miss:
        fail(f"{part} comes after {', '.join(before)}: {len(miss)} jobs are not there yet ({' '.join(miss[:4])}" + " ..." * (len(miss) > 4) + ")")


def job(me, name: str, out, real: bool) -> dict:
    import torch
    torch.set_num_threads(1)
    t0, m = time.perf_counter(), read_manifest(me, out, real)
    part = part_of(me, name, m["seeds"])
    check_order(me, out, part, m["seeds"])
    if part == "report":                                 # an earlier report does not outlive the start of a new one
        for f in ("report.md", "report.json"):
            (Path(out) / f).unlink(missing_ok=True)
    rec = me.JOBS[part](name, out, m)
    text, more = rec.pop("markdown", None), unlisted()
    if more:
        fail(f"imported, but not in the manifest: {', '.join(more)}")
    rec.update(version=me.VERSION, name=name, manifest=m["key"], development=m["development"], seconds=time.perf_counter() - t0)
    write_json(Path(out) / f"{name}.json", rec)          # last: a job whose JSON exists has ended
    if text is not None:
        write_bytes(Path(out) / "report.md", text.encode())          # ... but for the report's text: it never stands without the record
    return rec


def main(me, argv=None, more: Dict[str, Callable] = {}) -> int:
    """The command line (module text); more: commands of a study's own, without arguments."""
    ap = argparse.ArgumentParser(description=me.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k, v in me.SETTINGS.items():
        p.add_argument(f"--{k}", default=None, **v)
    p = sub.add_parser("jobs")
    p.add_argument("part", choices=me.PARTS)
    p.add_argument("--out", required=True)
    p = sub.add_parser("run")
    p.add_argument("name")
    p.add_argument("--out", required=True)
    p.add_argument("--study", action="store_true")
    for k in ("precheck", *more):
        sub.add_parser(k)
    a = ap.parse_args(argv)
    if a.cmd == "precheck":
        me.precheck()
    elif a.cmd in more:
        more[a.cmd]()
    elif a.cmd == "jobs":
        print("\n".join(me.jobs(a.part, read_json(Path(a.out) / "manifest.json")["seeds"])))
    elif a.cmd == "manifest":
        check_launch(me, a.out, a.study)
        given = {k: getattr(a, k) for k in me.SETTINGS if getattr(a, k) is not None}
        me.precheck()
        m = make_manifest(me, a.out, given, a.study)
        print(f"{a.out}/manifest.json: {len(m['jobs'])} jobs, key {m['key'][:12]}")
    else:
        check_launch(me, a.out, a.study)
        rec = job(me, a.name, a.out, a.study)
        print(f"{me.VERSION}: {a.name}, {rec['seconds']:.1f} s")                 # never a result
    return 0
