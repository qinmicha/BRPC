"""The runner of v5.55 (docs/notes/v555_spec.md).

    python -m tools.recall_why.run_v555 jobs --out FOLDER [--trial STREAMS] [--missing]
    python -m tools.recall_why.run_v555 run JOB --out FOLDER [--trial STREAMS]
    python -m tools.recall_why.run_v555 report --out FOLDER [--trial STREAMS]

    python -m tools.recall_why.run_v555 choose CELL --out FOLDER        BRPC's choice in a cell, on development streams, outside the repository
    python -m tools.recall_why.run_v555 freeze --out FOLDER             writes tools/recall_why/brpc_choice.json from them, before the study

One job a stream of a cell, <cell>_<seed>.  Every record has the key of what made it, the imported files of the project, the tuned constants and BRPC's frozen choice; the report refuses records with different keys."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from calib.recall.dim_screen import write_json_atomic
from tools.recall_matched.entrance import TUNED

from . import arms as A
from . import brpc as B
from . import fail
from . import streams as S

ROOT, DIR, FROZEN = Path(__file__).resolve().parents[2], "figs/recall/s55", "tools/recall_why/brpc_choice.json"
CAUSES, MAP = 30, 12                                      # streams of a cell of part A, with all its arms, and of a cell that only the map has


def jobs(trial: int) -> dict:
    """{name: (cell, seed, part A's arms too?)}, in the order they run: a stream of every cell, then the next."""
    first, (causes, only) = (S.TRIAL[0], (trial, trial)) if trial else (S.BLOCK[0], (CAUSES, MAP))
    return {f"{c}_{first + i}": (c, first + i, c in S.CAUSES) for i in range(max(causes, only)) for c in S.CELLS if i < (causes if c in S.CAUSES else only)}


def files() -> dict:
    """{path: digest}"""
    own = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    code = [p.relative_to(ROOT).as_posix() for p in own if p.suffix == ".py" and p.is_file() and ROOT in p.parents and not any(x.startswith(".") for x in p.relative_to(ROOT).parts)]
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sorted({*code, TUNED, FROZEN})}


def run(name: str, out: Path, trial: int) -> None:
    import torch
    torch.set_num_threads(1)
    t0 = time.process_time()
    cell, seed, why = jobs(trial).get(name) or fail(f"{name}: no job")
    if not trial and out.resolve() != (ROOT / DIR).resolve() or trial and ROOT in out.resolve().parents:
        fail(f"the study writes to {DIR}, a trial outside the repository")
    r = A.test(cell, seed, why, not trial)
    f = files()
    r.update(name=name, trial=bool(trial), files=f, key=hashlib.sha256(json.dumps(f).encode()).hexdigest(), seconds=time.process_time() - t0)
    write_json_atomic(str(out / f"{name}.json"), r)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("jobs", "run", "report", "choose", "freeze"))
    p.add_argument("job", nargs="?")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--trial", type=int, default=0, help="a trial of so many streams a cell")
    p.add_argument("--missing", action="store_true")
    a = p.parse_args()
    there = lambda n: (a.out / f"{n}.json").is_file()
    if a.what == "jobs":
        print("\n".join(n for n in jobs(a.trial) if not (a.missing and there(n))))
    elif a.what == "run":
        run(a.job, a.out, a.trial)
    elif a.what == "choose":
        if ROOT in a.out.resolve().parents:
            fail("a choice is written outside the repository")
        write_json_atomic(str(a.out / f"choice_{a.job}.json"), B.choose(a.job))
    elif a.what == "freeze":
        if (ROOT / DIR).exists():
            fail("the study has begun")
        write_json_atomic(str(ROOT / FROZEN), B.freeze([json.loads((a.out / f"choice_{c}.json").read_text()) for c in S.CAUSES]))
    else:
        from . import report
        if not all(map(there, jobs(a.trial))):
            fail("report: jobs are missing")
        (a.out / "report.md").write_text(report.text(report.read(a.out, jobs(a.trial))))


if __name__ == "__main__":
    main()
