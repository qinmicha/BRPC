"""The runner of v5.54, theta-only adaptation of entrance recall (docs/notes/v554_spec.md).

    python -m tools.recall_plantold.run_v554 jobs --out FOLDER [--trial] [--missing]
    python -m tools.recall_plantold.run_v554 run JOB --out FOLDER [--trial]
    python -m tools.recall_plantold.run_v554 report --out FOLDER [--trial]

One job a stream, <paper or replay>_<seed>.  Every record has the key of what made it, the imported files of the project and the four data files; the report refuses records with different keys."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from calib.recall.dim_screen import write_json_atomic

from . import arms as A
from . import fail
from . import streams as S

ROOT, DIR = Path(__file__).resolve().parents[2], "figs/recall/s54"
DATA = ("physical_data.csv", "factory_aggregated.npz", "nn_std.bundle.joblib", "figs/recall/s02/v4o/tuned_v4o.json")
TRIALS = {"paper": S.TRIAL[:1], "replay": S.TRIAL[1:3]}


def jobs(trial: bool) -> dict:
    return {f"{k}_{s}": (k, s) for k, seeds in (TRIALS if trial else S.SEEDS).items() for s in seeds}


def files() -> dict:
    """{path: digest}; the report's own files do not make a record"""
    own = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    code = [p.relative_to(ROOT).as_posix() for p in own if p.suffix == ".py" and p.is_file() and ROOT in p.parents and not any(x.startswith(".") for x in p.relative_to(ROOT).parts)]
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sorted({*code, *DATA})}


def run(name: str, out: Path, trial: bool) -> None:
    import torch
    torch.set_num_threads(1)
    t0 = time.process_time()
    kind, seed = jobs(trial).get(name) or fail(f"{name}: no job")
    if not trial and out.resolve() != (ROOT / DIR).resolve() or trial and ROOT in out.resolve().parents:
        fail(f"the study writes to {DIR}, a trial outside the repository")
    r = A.test(S.make(kind, seed, trial))
    f = files()
    r.update(name=name, kind=kind, seed=seed, trial=trial, setting=[A.EPS, A.BETA, A.M], files=f, key=hashlib.sha256(json.dumps(f).encode()).hexdigest(), seconds=time.process_time() - t0)
    write_json_atomic(str(out / f"{name}.json"), r)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("jobs", "run", "report"))
    p.add_argument("job", nargs="?")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--trial", action="store_true")
    p.add_argument("--missing", action="store_true")
    a = p.parse_args()
    there = lambda n: (a.out / f"{n}.json").is_file()
    if a.what == "jobs":
        print("\n".join(n for n in jobs(a.trial) if not (a.missing and there(n))))
    elif a.what == "run":
        run(a.job, a.out, a.trial)
    else:
        from . import report
        if not all(map(there, jobs(a.trial))):
            fail("report: jobs are missing")
        records = [json.loads((a.out / f"{n}.json").read_text()) for n in jobs(a.trial)]
        (a.out / "report.md").write_text(report.text(records))


if __name__ == "__main__":
    main()
