"""From the records to the report of a stage.  Outside the manifest's key: nothing here makes a record.  The report names every file of this kind that has changed since the launch."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from . import arms as A
from . import readings, report
from . import run_v527 as V
from .scores import Cell

NUMBERS = ("mean", "clipped", "response", "shown_to")


def one(out: Path, name: str, m: dict) -> dict:
    r = V.read_json(out / f"{name}.json")
    if r.get("name") != name or r.get("manifest") != m["key"] or r.get("version") != V.VERSION:
        V.fail(f"{out}/{name}.json is not a record of this launch")
    return {k: np.array(v, float) if k in NUMBERS else v for k, v in r.items()}


def load(out: Path, m: dict, only: Optional[tuple] = None) -> Dict[str, Dict[int, dict]]:
    """{cell: {seed: {arm: record}}} of a stage's folder, every file there and checked: this manifest."""
    names = [f for p in V.PARTS[:-1] for j in V.jobs(p, m) if not only or V.parse(j)[0] in only for f in V.files_of(j, m["decisions"])]
    gone = [f for f in names if not (out / f"{f}.json").is_file()]
    if gone:
        V.fail(f"the report comes last: {len(gone)} result files are not there yet ({' '.join(gone[:4])} ..)")
    rec: Dict[str, Dict[int, dict]] = {}
    for f in names:
        cell, seed, arm = V.parse(f)
        rec.setdefault(cell, {}).setdefault(seed, {})[arm] = one(out, f, m)
    return rec


def joined(a: Dict[int, dict], b: Dict[int, dict]) -> Dict[int, dict]:
    """The records of one cell from both folders."""
    return {s: {**a[s], **b.get(s, {})} for s in a}


def cell_of(name: str, by: Dict[int, dict]) -> Cell:
    """One and the same stream under every arm."""
    for s, arms in by.items():
        if len({r["stream"] for r in arms.values()}) != 1:
            V.fail(f"{name}_{s}: the arms did not run on the same stream")
    return Cell(name, {s: v["stream"] for s, v in by.items()}, {s: {a: r for a, r in v.items() if a != "stream"} for s, v in by.items()})


def report_job(out: Path, m: dict) -> None:
    for f in ("report.md", "report.json"):               # an earlier report does not outlive the start of a new one
        (out / f).unlink(missing_ok=True)
    stage, rec, borrowed = m["stage"], load(out, m), {}
    if stage == 2:
        first, old = V.folder(out.parent, 1), V.before(out, m)
        borrowed = load(first, old, (A.MAIN, "V5_00", *V.AGAIN))
        for c in V.AGAIN:
            rec[c] = joined(borrowed[c], rec[c])
    cells = {c: cell_of(c, by) for c, by in rec.items()}
    if stage == 1:
        r = readings.stage1(cells, m["decisions"])
        said = readings.outcome1(r)
    else:
        read = V.read_json(first / "report.json")["readings"]["readings"]      # stage 1's verdicts on N, as its report has them (V.before: that report is this manifest's)
        met = read["N"]["met"] if "N" in read else {f: False for f in readings.FILTERS}        # not read behind a failed gate, which only a development launch gets past: nobody may claim it
        r = readings.stage2(cells, cell_of(A.MAIN, borrowed[A.MAIN]), cell_of("V5_00", borrowed["V5_00"]), m["decisions"], met)
        said = readings.outcome2(r)
    V.write_json(out / "report.json", dict(name="report", version=V.VERSION, stage=stage, manifest=m["key"], development=m["development"], outcome=said, rules_changed=list(report.CHANGED), corrected=list(report.CORRECTED), readings=r, changed=since(m)))
    V.write(out / "report.md", report.write(r, cells, said, notes(m), stage))


def since(m: dict) -> List[str]:
    """Files that only read records and are not as they were at the launch."""
    now = V.digests(m["summary"])
    return [p for p, v in m["summary"].items() if now[p] != v]


def notes(m: dict) -> List[str]:
    d = m["decisions"]
    out = [f"Specification {V.SPEC}; commit {m['commit'][:12]}, manifest {m['key'][:12]}; {sum(len(v) for v in m['cells'].values())} streams.  From v5.24: candidate {d['CANDIDATE']}, further paper "
           f"configurations {', '.join(A.label(e[0], e[1], hazard=(*e, None)[2]) for e in d['EXTRA_PAPER']) or 'none'}."]
    if since(m):
        out.append(f"\n**Changed since the launch (they read records, they do not make them): {', '.join(since(m))}.**")
    if m["development"]:
        out.insert(0, f"**DEVELOPMENT RUN, design {m['given']}: it tests the machinery and decides nothing.**\n")
    return out
