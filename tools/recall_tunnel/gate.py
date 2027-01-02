"""The only way to a test file (docs/notes/wind_tunnel_split.md; docs/notes/v553_spec.md, Test).

    freeze()   after the choices on train: writes FREEZE, the sha256 of every file that the run depends on and of the choices.  A person commits it and sets the tag TAG on that commit
    opened()   1. refuses unless the tag is there, is an ancestor of HEAD, and every frozen file is the same on disk, in HEAD and under the tag
               2. refuses unless the zip has the sha256 of split.json: nothing is opened then and nothing is written
               3. refuses if the unpacked files are there, or OPENED of another freeze or another output folder: the test was opened before.  Writes OPENED, with O_EXCL, BEFORE the first byte of a test file is read
               4. unpacks the test files, and nothing else, into a folder beside INTO that gets the name INTO when all are there.  If this step is cut off, OPENED stays and `open` is given again: it unpacks anew.  No job can
                  have run in between, for a job reads INTO
    test()     a test recording, for the one run that OPENED names: same freeze, same output folder, and no report yet (closed() marks it).  So a run that was cut off goes on, and a second one is refused
A rehearsal is a COPY of this repository beside a zip made of TRAIN files under test names (test_v553.py); its split.json says "posing": true, its streams have development seeds, and it may not have the real zip."""
from __future__ import annotations

import functools
import hashlib
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Sequence

from . import data, fail

TAG, FREEZE, OPENED, REPORT = "v553-freeze", "docs/notes/v553_freeze.json", "docs/notes/v553_opened.json", "report.json"
CLOSED = "docs/notes/v553_closed.json"                    # written with the report
ROOT, ZIP = data.ROOT, data.ROOT.parent / "wind_tunnel" / "raw" / "wt_walks_v1.zip"
INTO = ZIP.parent.parent / "test"
PUBLISHED = "1ef92d39fff7645a9e6e8cd41311e708362606491590a1534c6a5135d207736e"          # the real zip


def digest(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _git(*a: str) -> bytes:
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True)
    if r.returncode:
        fail(f"test refused: git {' '.join(a)[:80]}: {r.stderr.decode().strip()[:200]}")
    return r.stdout


def posing() -> bool:
    return bool(data.split().get("posing"))


def proper() -> dict:
    s = data.split()
    if posing() == (s["sha256"] == PUBLISHED):
        fail("test refused: only a rehearsal has another zip than the published one, and it must have another")
    if {*s["train"]} & {*s["test"]}:
        fail("test refused: the split has a file on both sides")
    return s


def freeze(files: Sequence[str], choices: dict) -> dict:
    """Writes FREEZE; refused once it is there.  files: paths inside the repository."""
    path = ROOT / FREEZE
    if path.exists() or (ROOT / OPENED).exists():
        fail(f"{FREEZE} or {OPENED} is there already")
    record = dict(study="v5.53", posing=posing(), zip=proper()["sha256"], choices=choices, files={f: digest(ROOT / f) for f in sorted({*files, data.SPLIT})})
    path.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return record


@functools.lru_cache(1)
def frozen() -> tuple:
    """(the freeze record, the commit under the tag), if nothing has changed since: on disk, in HEAD, under the tag."""
    commit = _git("rev-parse", "--verify", f"refs/tags/{TAG}^{{commit}}").decode().strip()
    _git("merge-base", "--is-ancestor", commit, "HEAD")
    if not (ROOT / FREEZE).is_file():
        fail(f"test refused: no {FREEZE}")
    text = (ROOT / FREEZE).read_bytes()
    record = json.loads(text)
    for f, sha in {FREEZE: hashlib.sha256(text).hexdigest(), **record["files"]}.items():
        there = [digest(ROOT / f) if (ROOT / f).is_file() else None, *(hashlib.sha256(_git("show", f"{c}:{f}")).hexdigest() for c in (commit, "HEAD"))]
        if {*there} != {sha}:
            fail(f"test refused: {f} is not the frozen one")
    if proper()["sha256"] != record["zip"] or posing() != record["posing"]:
        fail("test refused: the freeze is of another split")
    return record, commit


def opened(out) -> Path:
    """Opens the test, once; a second call is for an unpacking that was cut off."""
    record, commit = frozen()
    path, part = ROOT / OPENED, INTO.with_name("test.part")
    if INTO.exists() or (ROOT / CLOSED).exists():
        fail("test refused: it was opened before")
    if digest(ZIP) != record["zip"]:
        fail("test refused: the zip is not the one of the split.  Nothing was opened")
    if path.exists():
        o = json.loads(path.read_text())
        if (o["out"], o["freeze"]) != (str(Path(out).resolve()), digest(ROOT / FREEZE)):
            fail("test refused: it was opened before, for another run")
    else:
        _mark(path, commit, out)
    wanted, inside = {f"{n}.csv" for n in proper()["test"]}, {}
    shutil.rmtree(part, ignore_errors=True)
    with zipfile.ZipFile(ZIP) as z:
        for m in z.namelist():
            if Path(m).name in wanted and "__MACOSX" not in m:
                inside.setdefault(Path(m).name, []).append(m)
        if {k: len(v) for k, v in inside.items()} != {k: 1 for k in wanted}:
            fail("test refused: a test file is missing in the zip, or twice there")
        part.mkdir()
        for name, (m,) in sorted(inside.items()):
            (part / name).write_bytes(z.read(m))
    part.rename(INTO)
    return INTO


def _mark(path: Path, commit: str, out) -> None:
    line = json.dumps(dict(study="v5.53", posing=posing(), tag=TAG, commit=commit, freeze=digest(ROOT / FREEZE), out=str(Path(out).resolve()), opened=time.strftime("%Y-%m-%d %H:%M:%S")), indent=1)
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY), "w") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())


def test(name: str, out) -> data.Recording:
    if not (ROOT / OPENED).is_file():
        fail("test refused: it has not been opened")
    o = json.loads((ROOT / OPENED).read_text())
    if o["out"] != str(Path(out).resolve()) or o["freeze"] != digest(ROOT / FREEZE):
        fail("test refused: it was opened for another run")
    if (Path(out) / REPORT).exists() or (ROOT / CLOSED).exists():
        fail("test refused: the run has its report; there is no second one")
    frozen()
    if name not in proper()["test"]:
        fail(f"{name} is no test file")
    return data.read(INTO / f"{name}.csv", name)


def closed(report: Path) -> None:
    """The run has its report: no test file is read any more."""
    (ROOT / CLOSED).write_text(json.dumps(dict(report=str(report), sha256=digest(report), closed=time.strftime("%Y-%m-%d %H:%M:%S"))) + "\n")
