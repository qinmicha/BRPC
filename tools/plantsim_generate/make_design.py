"""Writes the inputs of the 3,600 requested Plant Simulation runs (docs/notes/plantsim_data_request.md).  Needs the repository
and numpy / pandas; run once, from the repository root.  Not needed on the Plant Simulation PC.

    .venv/Scripts/python tools/plantsim_generate/make_design.py          # writes the three files; if they exist, checks them

design.csv        run, panel_id, t, mode, W, R, M1, M2, Q, CustomerLbd_sec, CustomerLbd_min: the inputs in run order, no response
verify_rows.csv   twelve rows of physical_data.csv mode 1 (two per level) with their recorded NetRevenue
design_meta.json  design seed and random streams, checks, sha256 of the two files (line ends as LF) and of physical_data.csv

Design.  Panels 1, 2, 3, each 200 rows at each of 5, 10, ..., 30 minutes, drawn independently with default_rng([SEED, panel]).
Per level: R takes its 51 values four times each except four random values three times, in random order; W, M1, M2, Q uniform
integers in their ranges.  A combination of any physical_data.csv row of the level (any mode), or one already drawn at the level
in any panel, gets W, M1, M2, Q drawn again (R kept, so R stays balanced).  Run order: one random permutation of all 3,600 rows,
default_rng([SEED, 0]), so a drift of the machine falls on all levels and panels alike; t = 1..1200 is a row's place within its
panel in the run order.  Verification rows: default_rng([SEED, 9]).

Checks: calib.recall.panels_v512's own (read_csv, check_frame) on a temporary copy with NetRevenue = 0 in every row, deleted
afterwards; no placeholder response is kept.
"""
import csv
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from calib.recall import panels_v512 as P  # noqa: E402

SEED = 20261221
PANELS = (1, 2, 3)
ORDER_STREAM, VERIFY_STREAM = 0, 9
X = ("W", "R", "M1", "M2", "Q")
FREE = ("W", "M1", "M2", "Q")                    # drawn again when a combination is not new
DESIGN_COLS = ("run", "panel_id", "t", "mode") + X + ("CustomerLbd_sec", "CustomerLbd_min")


def draw_panel(panel: int, taken: dict) -> list:
    """The rows of a panel, (level, (W, R, M1, M2, Q)); taken = {level: combinations not allowed}, extended here."""
    rng = np.random.default_rng([SEED, panel])
    rows = []
    for level in P.LEVELS:
        values = rng.permutation(np.arange(P.LO["R"], P.HI["R"] + 1))
        r = rng.permutation(np.repeat(values, [3] * 4 + [4] * 47))
        x = {c: rng.integers(P.LO[c], P.HI[c] + 1, size=len(r)) for c in FREE}
        for i in range(len(r)):
            combo = tuple(int(r[i]) if c == "R" else int(x[c][i]) for c in X)
            while combo in taken[level]:
                combo = tuple(int(r[i]) if c == "R" else int(rng.integers(P.LO[c], P.HI[c] + 1)) for c in X)
            taken[level].add(combo)
            rows.append((level, combo))
    return rows


def design_rows() -> list:
    physical = P.physical_rows()
    taken = {level: set(physical.get(float(level), ())) for level in P.LEVELS}
    rows = [(p,) + row for p in PANELS for row in draw_panel(p, taken)]
    order = np.random.default_rng([SEED, ORDER_STREAM]).permutation(len(rows))
    out, t = [], dict.fromkeys(PANELS, 0)
    for run, i in enumerate(order, 1):
        p, level, combo = rows[i]
        t[p] += 1
        out.append((run, p, t[p], P.MODE) + combo + (60.0 * level, float(level)))
    return out


def verify_rows() -> tuple:
    """(columns, rows) of physical_data.csv, as text: two mode 1 rows of each level."""
    with open(ROOT / P.PHYSICAL, newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    rng, out = np.random.default_rng([SEED, VERIFY_STREAM]), []
    for level in P.LEVELS:
        rows = [d for d in data if d["mode"] == str(P.MODE) and float(d["CustomerLbd_min"]) == level]
        out += [rows[i] for i in sorted(rng.choice(len(rows), 2, replace=False))]
    return list(data[0]), [list(d.values()) for d in out]


def text(columns, rows) -> str:
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(columns)
    w.writerows(rows)
    return s.getvalue()


def check(rows) -> dict:
    """The facts of panels_v512's checks of the design (placeholder response, temporary file); stops on a problem."""
    table = [dict(zip(DESIGN_COLS, r), NetRevenue=0.0) for r in rows]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "placeholder.csv"
        f.write_text(text(P.COLUMNS, [[r[c] for c in P.COLUMNS] for r in table]), encoding="utf-8")
        bad, facts = P.check_frame(P.read_csv(f))
    if bad:
        raise SystemExit("make_design: the design fails its checks: " + "; ".join(bad))
    return {k: facts[k] for k in ("rows", "panels", "per_level", "repeated", "physical_overlap")}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def build() -> dict:
    """{file name: content} of the three files."""
    rows = design_rows()
    facts = check(rows)
    design, verify = text(DESIGN_COLS, rows), text(*verify_rows())
    meta = dict(design_seed=SEED, generator=f"numpy {np.__version__} default_rng",
                streams={**{f"panel {p}": [SEED, p] for p in PANELS}, "run order": [SEED, ORDER_STREAM],
                         "verification rows": [SEED, VERIFY_STREAM]},
                rows=len(rows), sha256={"design.csv": sha(design), "verify_rows.csv": sha(verify)},
                physical_data_sha256=P.sha256_file(ROOT / P.PHYSICAL), checks=facts)
    return {"design.csv": design, "verify_rows.csv": verify, "design_meta.json": json.dumps(meta, indent=1) + "\n"}


def same(name: str, content: str) -> bool:
    """The file here has this content (the numpy version noted in design_meta.json may differ)."""
    if not (HERE / name).exists():
        return False
    here = (HERE / name).read_text(encoding="utf-8")
    if name.endswith(".json"):
        return dict(json.loads(here), generator="") == dict(json.loads(content), generator="")
    return here == content


def main() -> None:
    files = build()
    if any((HERE / n).exists() for n in files):
        differ = [n for n in files if not same(n, files[n])]
        if differ:
            raise SystemExit(f"make_design: {', '.join(differ)} missing or not what this script gives; nothing written (the "
                             "design is fixed: remove all three files yourself if a new one is really wanted)")
        print("make_design: the three files are here and are what this script gives; checks passed")
        return
    for n, s in files.items():
        with open(HERE / n, "w", encoding="utf-8", newline="") as f:
            f.write(s)
    print(f"make_design: wrote {', '.join(files)} (design seed {SEED}); checks passed")


if __name__ == "__main__":
    main()
