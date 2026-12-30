"""Has any earlier run used a seed of v5.40, 40000 to 40399 or 40900 to 40949 (docs/notes/v540_spec.md, Streams)?  Made once, before the study's manifest is written; by hand:

    python -m tools.recall_share.unused [another folder ...]

v5.32's search (tools/recall_prior/unused.py) with these numbers: a file's name, the head of a .json record (a manifest whole), code or a job list where the number stands as a seed.  In .md and .txt
files such a place is only NAMED.  range(40000), with one number, counts from 0 and names no seed (it stands in tools/recall_multi/test_v524.py)."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Dict, List

from tools.recall_prior.unused import HEAD, SKIP

ROOT = Path(__file__).resolve().parents[2]
OWN = ("tools/recall_share", "docs/notes/v540_spec.md", "figs/recall/logs/s40_v540_run.sh", "figs/recall/logs/s40_v540_run.log", "figs/recall/s40")
N = r"40(?:[0-3]\d\d|9[0-4]\d)(?!\d)"
NAME = re.compile(rf"(?:^|_)[skp]?{N}")
RECORD = re.compile(rf'"(?:seeds?|splits?|particles?|split_id|stream_seed)"\s*:\s*\[?[\d\s,]*(?<!\d){N}|\[\s*"[A-Z]+\d*"\s*,[\d\s,]*(?<!\d){N}|_[skp]?{N}')
CODE = re.compile(rf"(?:seed|split|particle|redraw|stream)s?\b[^\n]{{0,30}}?(?<![\d.]){N}|range\(\s*{N}\s*,|_[skp]?{N}", re.I)


def used(root=ROOT) -> Dict[str, List[str]]:
    """{"used": places that forbid the study, "named": places in notes, "files": how many were looked at}."""
    out, n, root = dict(used=[], named=[]), 0, Path(root)
    for folder, inside, files in os.walk(root):
        at = os.path.relpath(folder, root)
        path = lambda f: f if at == "." else f"{at}/{f}"
        inside[:] = [d for d in inside if d not in SKIP and path(d) not in OWN]
        for f in (f for f in files if path(f) not in OWN):
            n += 1
            if NAME.search(f):
                out["used"].append(f"{path(f)}: its name")
            kind = Path(f).suffix
            look = RECORD if kind == ".json" else CODE if kind in (".py", ".sh", ".jobs", ".cmd", ".md", ".txt") else None
            if look is None or not os.path.isfile(f"{folder}/{f}"):
                continue
            with open(f"{folder}/{f}", encoding="utf-8", errors="ignore") as g:
                hit = look.search(g.read(HEAD if kind == ".json" and f != "manifest.json" else -1))
            if hit:
                out["named" if kind in (".md", ".txt") else "used"].append(f"{path(f)}: {' '.join(hit.group(0).split())}")
    return dict(out, files=n)


if __name__ == "__main__":
    bad = 0
    for place in (ROOT, *sys.argv[1:]):
        r = used(place)
        bad += len(r["used"])
        print(f"{place}: {r['files']} files, {len(r['used'])} uses, {len(r['named'])} notes", *r["used"], *(f"(note) {v}" for v in r["named"]), sep="\n   ")
    sys.exit(int(bad > 0))
