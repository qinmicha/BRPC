"""The runner of v5.53 (docs/notes/v553_spec.md).

    python -m tools.recall_tunnel.run_v553 jobs PART --out FOLDER [--missing] [--draws N --choice N --cells A,B]        PART: choice, pick, test, report
    python -m tools.recall_tunnel.run_v553 run JOB --out FOLDER [..]
    V553_STUDY=1 python -m tools.recall_tunnel.run_v553 freeze --out FOLDER          after pick, once, before the commit and the tag
    python -m tools.recall_tunnel.run_v553 open --out FOLDER            opens the test files, once (gate.py)

choice and pick read train files alone; only BRPC's configuration is chosen, the other methods have v5.52's settings.  test_<cell>_<seed> needs the opened test.  Seeds: of the study for the study, of development for everything else."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from . import arms as A
from . import fail, gate, report, scores
from . import streams as S

ROOT, TUNED = S.data.ROOT, A.A52.E.TUNED                  # TUNED: read by the early studies' specifications of their arms
SPEC, LAUNCHER, DIR = "docs/notes/v553_spec.md", "figs/recall/logs/s53_v553_run.sh", "figs/recall/s53"
START, ROUNDS, PLACE = tuple(A.walk.BY_NAME[f"B-BRPC-F 16384 h {h:.2f} noise {q}"].name for q in ("running", "0.25", "0.35") for h in (0.05, 0.1, 0.2)) + tuple(f"C-BRPC-F 16384 noise {q}" for q in ("running", "0.25", "0.35")), 4, "EARLY"
DRAWS, CHOICE = range(58000, 58010), range(58200, 58203)  # draws of rows: of the test recordings; of the train recordings for the choices
real = lambda: not gate.posing() and bool(os.environ.get("V553_STUDY"))


def write(path: Path, x) -> None:
    part = path.with_suffix(f".{os.getpid()}")
    part.write_text(json.dumps(x))
    try:
        os.link(part, path)                               # never over a record that is there
    except FileExistsError:
        fail(f"{path.name} is there already")
    finally:
        part.unlink()


def jobs(part: str, a) -> list:
    cells = a.cells.split(",") if a.cells else list(S.CELLS)
    if not {*cells} <= {*S.CELLS} or a.cells and real():
        fail(f"no cells {a.cells}; the study has them all")
    return dict(choice=[f"choice_{c}" for c in cells], pick=["pick"], test=[f"test_{c}_{s}" for s in seeds(a)[0] for c in cells], report=["report"])[part]


def seeds(a) -> tuple:
    return (DRAWS, CHOICE) if real() else (S.TRIAL[:a.draws], S.TRIAL[25:25 + a.choice])


def stream(cell: str, seed: int, out=None):
    """out: None for train recordings; else the folder of the one run that may read the test.  A test recording that fails a check is left out, alike for every method, draw and row count, and is named in info["left_out"]
    and in the report; without one left, the cell has no stream."""
    name, kept, left = S.CELLS[cell][0], [], {}
    S.guard(real(), seed)
    for n in S.SCENES[name].train if out is None else S.SCENES[name].test:
        try:
            r = S.data.train(n) if out is None else gate.test(n, out)
            S.usable(name, r)
            kept.append(r)
        except S.data.Unfit as e:
            if out is None:
                raise
            left[n] = str(e)
    if not kept:
        fail(f"{cell}: no recording passes the checks: {left}")
    st = S.built(cell, kept, seed)
    st.info["left_out"] = left
    return st


def mark(st) -> dict:
    return dict(digest=st.digest, segments=[list(map(int, v)) for v in st.info["segments"]])


def rebuilt(a, out: Path) -> None:
    """The choice was made on the streams that this code builds now."""
    for j in jobs("choice", a):
        if json.loads((out / f"{j}.json").read_text())["streams"] != {str(s): mark(stream(j[7:], s)) for s in seeds(a)[1]}:
            fail(f"{j} was made on other streams")


def chosen(cell: str, a) -> dict:
    """{seeds; streams: {seed: digest, segments}; reading: {table: the walk's, draws: {configuration: {seed: error}}, broke: {configuration: seeds}}} of BRPC in a cell.  The score is the report's own, the arithmetic mean at PLACE over segments and draws.
    A configuration that broke down on a draw is out and is named.  START, then the neighbours of the best, v5.45's walk, at most ROUNDS times."""
    sts, out = [stream(cell, s) for s in seeds(a)[1]], dict(seeds=list(seeds(a)[1]))
    out["streams"] = {str(st.seed): mark(st) for st in sts}
    at = lambda st, th: scores.by_segment(scores.errors(th, st.theta[:, 0]), st.info["kinds"], st.info["segments"])[PLACE]
    for reading in A.READINGS:
        table, draws, broke, k, todo = {}, {}, {}, 0, list(START)
        while todo and k <= ROUNDS:
            for c in todo:
                runs = [A.paper(st, c, st.seed, reading == A.GIVEN) for st in sts]
                errors = [at(st, r["theta"]) for st, r in zip(sts, runs)]
                draws[c], broke[c] = {st.seed: scores.mean([e]) for st, e in zip(sts, errors)}, [st.seed for st, r in zip(sts, runs) if r["broke"]]
                table[c] = {"posterior mean": {"all draws": float("nan") if broke[c] else scores.mean(errors)}}     # one number: the walk's geometric mean over streams has nothing to do
            k += 1
            todo = [c for c in A.walk.due(table, k) if c not in table]
        out[reading] = dict(table=table, draws=draws, broke={c: v for c, v in broke.items() if v})
    return out


def pick(a, out: Path) -> dict:
    """{cell: {reading: the configuration}}, from choice records that have exactly the intended draws."""
    got = {}
    for j in jobs("choice", a):
        r, want = json.loads((out / f"{j}.json").read_text()), list(seeds(a)[1])
        if r["seeds"] != want or any({*v} != {*map(str, want)} for w in A.READINGS for v in r[w]["draws"].values()) or any({*r[w]["draws"]} != {*r[w]["table"]} or not {*START} <= {*r[w]["table"]} for w in A.READINGS):
            fail(f"{j} is not the choice on the draws {want}")
        got[j[7:]] = {w: A.walk.picked(r[w]["table"])["winner"].rsplit(", ", 1)[0] for w in A.READINGS}
    return got


def one(job: str, a, out: Path):
    if job.startswith("choice_"):
        return chosen(job[7:], a)
    if job == "pick":
        return pick(a, out)
    if not gate.posing() and not real():
        fail("the test is run by the study's launcher alone")
    if job == "report":
        return report.make(out, [(j.split("_")[1], int(j.split("_")[2])) for j in jobs("test", a)], gate.frozen()[0]["choices"])
    m = re.fullmatch(r"test_([a-z]+\d+)_(\d+)", job) if job in jobs("test", a) else None
    if not m:
        fail(f"no job {job}")
    st, p = stream(m[1], int(m[2]), out), gate.frozen()[0]["choices"][m[1]]
    r = A.tests(st, p)
    return dict(cell=m[1], seed=int(m[2]), digest=st.digest, truth=st.theta[:, 0].tolist(), kinds=st.info["kinds"], segments=[list(map(int, v)) for v in st.info["segments"]], stretches=[list(map(int, v)) for v in st.info["stretches"]], recordings=st.info["recordings"], zero=st.info["zero"], zero_hatch=st.info["zero_hatch"], left_out=st.info["left_out"], regime=st.info["regime"].tolist(), pick=p, **r)


def dependencies() -> list:
    """Every file of the repository that this process has loaded, and the package, the specification, the launcher."""
    used = {str(Path(f).resolve().relative_to(ROOT)) for m in list(sys.modules.values()) for f in [getattr(m, "__file__", None)] if f and Path(f).is_file() and Path(f).resolve().is_relative_to(ROOT) and "site-packages" not in f and ".venv" not in f}
    return sorted({*used, *(str(p.relative_to(ROOT)) for p in Path(__file__).parent.glob("*.py")), SPEC, LAUNCHER, TUNED})


def main(argv=None) -> int:
    q = argparse.ArgumentParser()
    q.add_argument("what", choices=("jobs", "run", "freeze", "open"))
    q.add_argument("name", nargs="?")
    q.add_argument("--out", required=True)
    q.add_argument("--missing", action="store_true")
    q.add_argument("--draws", type=int, default=1)
    q.add_argument("--choice", type=int, default=1)
    q.add_argument("--cells", default="")
    a = q.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.what == "jobs":
        print("\n".join(j for j in jobs(a.name, a) if not a.missing or not (out / f"{j}.json").is_file()))
    elif a.what == "run":
        if (out / f"{a.name}.json").exists():
            fail(f"{a.name}.json is there already")
        began = time.time()
        r = one(a.name, a, out)
        write(out / f"{a.name}.json", r)
        if a.name == "report":
            gate.closed(out / "report.json")
        print(f"{a.name}: {time.time() - began:.0f} s")
    elif a.what == "freeze":
        choices = json.loads((out / "pick.json").read_text())
        if not gate.posing() and not real():
            fail("the study is frozen with V553_STUDY=1")
        if choices != pick(a, out):
            fail("pick.json is not what the choice records give")
        rebuilt(a, out)
        gate.freeze(dependencies(), choices)
        print(f"{gate.FREEZE} is written.  Commit it with every file that it names, set the tag {gate.TAG}, then: open")
    else:
        if not gate.posing() and not real():
            fail("the test is opened by the study's launcher alone")
        print(gate.opened(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
