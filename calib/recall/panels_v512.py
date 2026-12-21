"""The fresh PlantSim panels of v5.12 (docs/notes/v512_spec.md, preparation deliverables 1 and 4; the request is
docs/notes/plantsim_data_request.md): loader, schema / design / isolation checks, the manifest frozen on delivery, and a
generator of development panels from the repository's emulator.  Run from the repository root:

    python -m calib.recall.panels_v512 check CSV                 # the checks only (prints the facts; exit 1 on a problem)
    python -m calib.recall.panels_v512 freeze                    # on delivery: checks DELIVERED, writes its manifest (once)
    python -m calib.recall.panels_v512 verify [CSV] [--study | --development]     # file against its manifest, checks again
    python -m calib.recall.panels_v512 generate OUT.csv --seeds 1190 1191 1192 [--inject A] [--noise SD]   # development

The delivered file.  DELIVERED = data/plantsim_v512/panels.csv, its manifest beside it (manifest_path: the .csv suffix replaced by
.manifest.json).  Columns (any order; more columns are allowed, recorded and ignored): COLUMNS = panel_id, t, mode, W, R, M1, M2,
Q, NetRevenue, CustomerLbd_sec, CustomerLbd_min; panel_id read as text.  The raw header is checked first with the csv module
(header_problems; pandas would rename a duplicate): exact names, none twice, none empty.  Checks (check_frame; every problem is
listed):
  schema     the columns there (once each), no empty value, t / mode / W / R / M1 / M2 / Q whole numbers, NetRevenue,
             CustomerLbd_sec and CustomerLbd_min finite numbers, mode 1, CustomerLbd_min one of 5, 10, ..., 30 and
             CustomerLbd_sec = 60 CustomerLbd_min (to 1e-6), (panel_id, CustomerLbd_min, t) unique (t may run over the
             panel or restart at each level), a column row_id (if there) unique;
  design     exactly 3 panels, 200 rows at each of the six levels in each panel (1,200 rows), W 10-15, R 50-100, M1 and M2
             1-3, Q 50-100 (inclusive); R balanced within each panel and level: all 51 values of 50-100, four of them three
             times and the other 47 four times;
  isolation  (W, R, M1, M2, Q) distinct within each level over the three panels (fresh combinations, also across panels)
             and none equal to a row of physical_data.csv at the same CustomerLbd_min (any mode).
Panels and stream seeds: in the delivered file the panel ids in their order (as integers if all are whole numbers, else as
text) are the panels of the seeds 1090, 1091, 1092 (STUDY_SEEDS); a development panel's seed is that of its id DEV<seed>.  The
rows of a panel, sorted by CustomerLbd_min then t (t unique within a level, so the order is fixed whether t runs over the panel
or restarts at each level), have the ids 0..1199 (level index l = 0..5 for 5..30 min holds the ids 200 l .. 200 l + 199): the
row ids of dim_real.v512_rows.
Manifest (freeze; written once, never overwritten): kind "delivered", the file's name, bytes and sha256, rows, columns (extra
ones named), per panel its id, seed, rows and the sha256 of its rows (panel_digest), the facts of the checks, physical_data.csv's
sha256, the commit and the time, and frozen_code: the tag FROZEN_TAG = recall-v5.12-frozen and its commit.  freeze needs the
tag, and the working tree's FROZEN_PATHS (calib, the emulator files nn_std.bundle.joblib and factory_aggregated.npz,
physical_data.csv, the two tuned files, the launcher) equal to the tag's (frozen_code: no changed, deleted or new file).
verify: the manifest is there and of this file (name, bytes, sha256), physical_data.csv is the file its isolation checks used
(sha256), the checks pass again, the panels, seeds and digests are the manifest's; verify --study (the launcher) and the study's
summary also run frozen_check (the recorded tag still names the recorded commit, FROZEN_PATHS still those of the tag; a later
commit touching none of them, such as the data commit, is allowed); kind delivered: the file is DELIVERED, its seeds STUDY_SEEDS, no panel id
starting with DEV; kind development: every panel id DEV<seed> with that seed, no study seed, the file not in DELIVERED's folder.
load(path) = verify, cached by the file's path and sha256.  guard(P, seed, K): the seed is a panel of the file; with the
delivered file only the study's split ids of the seed (K = 500 + 10 (seed - 1090) + j, j = 0..9: STUDY_IDS 500-529); with a
development file never a study split id.
The delivery is reserved for the prespecified evaluation (no emulator training, no exploratory tuning): nothing here reads it
but the checks, and the screen reads it only through guard.

Development panels (generate; docs/notes/v512_spec.md deliverable 4; never the study seeds, never into DELIVERED's folder):
the same schema and design from the emulator (dim_real.emulator, the runner's transforms).  Panel of seed s, panel id DEV<s>,
generated in the order of the seeds with default_rng([GEN_TAG = 512, s]); per level in order: the R values (51 values permuted,
the first four three times, the others four times, then permuted), W, M1, M2, Q uniform integers in the box; a combination
equal to a physical row of the level or to one already drawn at the level (any panel) has W, M1, M2, Q drawn again (R kept);
t = 200 l + i + 1 (the staircase of mode 1).  Response in standardised units y_s = y_sim(x_s, theta_s) + A h(theta) + NOISE e, h
= dim_real.h57 (v5.7's shape), A = --inject (0: no discrepancy beyond the noise), the sd --noise (default NOISE = 0.10,
dim_real.SIGMA_PLANT; within-level residual sd of physical_data.csv in v5.7: about 0.02-0.04), e standard normal; NetRevenue =
the runner's transform inverted (signed expm1 of the de-standardised value times c), rounded to a whole number (as
physical_data.csv).  The manifest (kind development) records the generator (seeds, A, NOISE, tag, shape).
"""
from __future__ import annotations

import argparse
import csv as _csv
import datetime
import hashlib
import io
import json
import math
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
VERSION = "v5.12 panels manifest"
COLUMNS = ("panel_id", "t", "mode", "W", "R", "M1", "M2", "Q", "NetRevenue", "CustomerLbd_sec", "CustomerLbd_min")
X_COLS = ("W", "R", "M1", "M2", "Q")
INTS = ("t", "mode") + X_COLS
LEVELS = (5, 10, 15, 20, 25, 30)                         # minutes; level index l = 0..5
PER_LEVEL, N_PANELS, MODE = 200, 3, 1
LO = dict(W=10, R=50, M1=1, M2=1, Q=50)                  # the physical design box (inclusive), dim_real.DESIGN_LO / HI
HI = dict(W=15, R=100, M1=3, M2=3, Q=100)
R_VALUES = tuple(range(50, 101))                         # 51 values: four three times, 47 four times (200 rows)
R_COUNTS = [3] * 4 + [4] * 47
STUDY_SEEDS = (1090, 1091, 1092)                         # one panel each, in the order of the panel ids
STUDY_K0, SPLITS = 500, 10                               # K = 500 + 10 (seed - 1090) + j, j = 0..9
STUDY_IDS = tuple(range(STUDY_K0, STUDY_K0 + SPLITS * len(STUDY_SEEDS)))
DELIVERED = "data/plantsim_v512/panels.csv"
PHYSICAL = "physical_data.csv"
FROZEN_TAG = "recall-v5.12-frozen"                       # the tag of the frozen code (freeze procedure, workdoc v5.12)
FROZEN_PATHS = ("calib", "nn_std.bundle.joblib", "factory_aggregated.npz", PHYSICAL, "figs/recall/s06/tuned_v56_wflat0.25.json",
                "figs/recall/s02/v4o/tuned_v4o.json", "figs/recall/logs/s12_v512_run.sh")     # code and emulator artifacts
DEV_PREFIX = "DEV"
GEN_TAG = 512                                            # default_rng([512, seed]) of a development panel
NOISE = 0.10                                             # dim_real.SIGMA_PLANT
KINDS = ("delivered", "development")
SEC_TOL = 1e-6


def _fail(msg: str) -> None:
    raise SystemExit(f"panels_v512: {msg}")


def manifest_path(csv) -> Path:
    """The manifest of a panel file: beside it, the .csv suffix replaced by .manifest.json."""
    p = Path(csv)
    return p.with_name((p.name[:-4] if p.name.endswith(".csv") else p.name) + ".manifest.json")


def resolve(path) -> Path:
    """A path from the repository root (or absolute), resolved."""
    p = Path(path)
    return (p if p.is_absolute() else ROOT / p).resolve()


def rel(path) -> str:
    """The path from the repository root where it is inside it, else absolute."""
    p = resolve(path)
    try:
        return str(p.relative_to(ROOT.resolve()))
    except ValueError:
        return str(p)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(resolve(path), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def header_problems(path) -> list:
    """What is wrong with the raw header of a CSV (read with the csv module, before pandas, which renames duplicates): a name
    twice, an empty name, a required name (exact spelling) missing."""
    with open(resolve(path), newline="", encoding="utf-8-sig") as f:
        names = next(_csv.reader(f), [])
    bad = []
    dup = sorted({c for c in names if names.count(c) > 1})
    if dup:
        bad.append(f"header: columns more than once: {', '.join(dup)}")
    if "" in names:
        bad.append("header: an empty column name")
    miss = [c for c in COLUMNS if c not in names]
    if miss:
        bad.append(f"header: columns missing (exact names): {', '.join(miss)}")
    return bad


def read_csv(path):
    """The CSV as it is (panel_id as text, every other column as pandas reads it), after its raw header passes
    (header_problems) and pandas kept every name as written."""
    import pandas as pd
    bad = header_problems(path)
    if bad:
        _fail(f"{rel(path)}: " + "; ".join(bad))
    with open(resolve(path), newline="", encoding="utf-8-sig") as f:
        names = next(_csv.reader(f), [])
    d = pd.read_csv(resolve(path), dtype={"panel_id": str}, keep_default_na=True)
    if list(d.columns) != names:
        _fail(f"{rel(path)}: the columns read ({', '.join(map(str, d.columns))}) are not the header's")
    return d


def physical_rows() -> Dict[float, set]:
    """{CustomerLbd_min: set of (W, R, M1, M2, Q)} of every row of physical_data.csv (both modes)."""
    import pandas as pd
    d = pd.read_csv(ROOT / PHYSICAL)
    out: Dict[float, set] = {}
    for th, x in zip(d["CustomerLbd_min"].to_numpy(float), d[list(X_COLS)].to_numpy(float)):
        out.setdefault(float(th), set()).add(tuple(int(v) for v in x))
    return out


def panel_order(ids) -> list:
    """The panel ids in their order: as integers if every id is a whole number, else as text."""
    ids = sorted(set(str(i) for i in ids))
    try:
        return sorted(ids, key=lambda s: (int(s), s))
    except ValueError:
        return ids


def _whole(v: np.ndarray) -> bool:
    return bool(np.all(np.isfinite(v)) and np.all(v == np.round(v)))


def check_frame(d, physical: Dict[float, set] = None) -> tuple:
    """(problems, facts) of a panel table (module text: schema, design, isolation).  physical: physical_rows() (read if None)."""
    bad, facts = [], {}
    cols = list(d.columns)
    dup = sorted({c for c in cols if cols.count(c) > 1})
    miss = [c for c in COLUMNS if c not in cols]
    if dup:
        bad.append(f"columns more than once: {', '.join(dup)}")
    if miss:
        bad.append(f"columns missing: {', '.join(miss)}")
        return bad, facts
    facts["extra_columns"] = [c for c in cols if c not in COLUMNS]
    facts["rows"] = int(len(d))
    empty = [c for c in COLUMNS if d[c].isna().any()]
    if empty:
        bad.append(f"empty values in: {', '.join(empty)}")
        return bad, facts
    num = {}
    for c in COLUMNS[1:]:
        try:
            num[c] = np.asarray(d[c].to_numpy(), float)
        except (TypeError, ValueError):
            bad.append(f"{c}: not numbers")
    if bad:
        return bad, facts
    for c in INTS:
        if not _whole(num[c]):
            bad.append(f"{c}: not whole numbers")
    for c in ("NetRevenue", "CustomerLbd_sec", "CustomerLbd_min"):
        if not np.all(np.isfinite(num[c])):
            bad.append(f"{c}: not finite")
    if bad:
        return bad, facts
    pid = d["panel_id"].astype(str).to_numpy()
    lev, sec = num["CustomerLbd_min"], num["CustomerLbd_sec"]
    if not np.all(num["mode"] == MODE):
        bad.append(f"mode: not {MODE} in every row ({int((num['mode'] != MODE).sum())} rows)")
    if not np.all(np.isin(lev, LEVELS)):
        bad.append(f"CustomerLbd_min: values other than {', '.join(map(str, LEVELS))}")
    if not np.all(np.abs(sec - 60.0 * lev) <= SEC_TOL):
        bad.append("CustomerLbd_sec: not 60 x CustomerLbd_min")
    key = list(zip(pid, lev, num["t"].astype(np.int64)))
    if len(set(key)) != len(key):
        bad.append("(panel_id, CustomerLbd_min, t): not unique")
    if "row_id" in cols and d["row_id"].astype(str).duplicated().any():
        bad.append("row_id: not unique")
    order = panel_order(pid)
    facts["panels"] = order
    if len(order) != N_PANELS:
        bad.append(f"{len(order)} panels (expected {N_PANELS})")
    for c in X_COLS:
        if num[c].min() < LO[c] or num[c].max() > HI[c]:
            bad.append(f"{c}: outside {LO[c]}-{HI[c]}")
    counts = {}
    for p in order:
        mp = pid == p
        counts[p] = {f"{L:g}": int((mp & (lev == L)).sum()) for L in LEVELS}
        wrong = [f"{L}: {n}" for L, n in counts[p].items() if n != PER_LEVEL]
        if wrong or mp.sum() != PER_LEVEL * len(LEVELS):
            bad.append(f"panel {p}: {int(mp.sum())} rows, per level {', '.join(f'{L} {n}' for L, n in counts[p].items())} "
                       f"(expected {PER_LEVEL} at each level)")
        for L in LEVELS:
            m = mp & (lev == L)
            if not m.any():
                continue
            r = num["R"][m].astype(int)
            vals, cn = np.unique(r, return_counts=True)
            if list(vals) != list(R_VALUES) or sorted(cn.tolist()) != R_COUNTS:
                bad.append(f"panel {p}, {L} min: R not balanced (values {len(vals)} of {len(R_VALUES)}, counts "
                           f"{dict(zip(*np.unique(cn, return_counts=True)))})")
    facts["per_level"] = counts
    physical = physical_rows() if physical is None else physical
    X = np.stack([num[c] for c in X_COLS], 1).astype(np.int64)
    rep, phys = 0, 0
    for L in LEVELS:
        m = lev == L
        xs = [tuple(int(v) for v in row) for row in X[m]]
        rep += len(xs) - len(set(xs))
        ph = physical.get(float(L), set())
        phys += sum(x in ph for x in xs)
    if rep:
        bad.append(f"(W, R, M1, M2, Q) repeated within a level (over the panels): {rep} rows")
    if phys:
        bad.append(f"(W, R, M1, M2, Q) of a physical_data.csv row at the same CustomerLbd_min: {phys} rows")
    facts["repeated"], facts["physical_overlap"] = rep, phys
    y = num["NetRevenue"]
    facts["NetRevenue"] = dict(min=float(y.min()), max=float(y.max()), mean=float(y.mean()))
    return bad, facts


def panel_frames(d) -> Dict[str, object]:
    """{panel id: its rows sorted by CustomerLbd_min then t, index 0..1199 (the row ids), the columns of COLUMNS}."""
    out = {}
    for p in panel_order(d["panel_id"].astype(str)):
        x = d[d["panel_id"].astype(str) == p][list(COLUMNS)].copy()
        for c in INTS:
            x[c] = x[c].astype(np.int64)
        for c in ("NetRevenue", "CustomerLbd_sec", "CustomerLbd_min"):
            x[c] = x[c].astype(float)
        out[p] = x.sort_values(["CustomerLbd_min", "t"], kind="mergesort").reset_index(drop=True)
    return out


def panel_digest(frame) -> str:
    """sha256 of a panel's rows (panel_frames), written as text: the columns in COLUMNS order, numbers with repr."""
    s = io.StringIO()
    for row in frame.itertuples(index=False):
        s.write(",".join(str(v) if isinstance(v, str) else repr(float(v)) if isinstance(v, float) else str(int(v)) for v in row))
        s.write("\n")
    return hashlib.sha256(s.getvalue().encode()).hexdigest()


def _commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def dev_seed(panel_id: str):
    """The seed of a development panel id DEV<seed> (a whole number without sign or leading zero), else None."""
    x = str(panel_id)[len(DEV_PREFIX):]
    return int(x) if str(panel_id).startswith(DEV_PREFIX) and x.isdigit() and str(int(x)) == x else None


def build_manifest(csv, kind: str, seeds: Sequence[int] = None, generator: dict = None, frozen_code: dict = None) -> dict:
    """The manifest of a panel file (module text), after its checks pass; refuses otherwise.  Seeds: delivered, STUDY_SEEDS
    in the order of the panel ids; development, each panel's from its id DEV<seed> (seeds, if given, must be those)."""
    if kind not in KINDS:
        _fail(f"kind {kind!r}: one of {', '.join(KINDS)}")
    d = read_csv(csv)
    bad, facts = check_frame(d)
    if bad:
        _fail(f"{rel(csv)} fails its checks: " + "; ".join(bad))
    fr = panel_frames(d)
    if kind == "delivered":
        seeds = list(STUDY_SEEDS) if seeds is None else [int(x) for x in seeds]
    else:
        got = [dev_seed(q) for q in fr]
        if None in got:
            _fail(f"development panel ids are {DEV_PREFIX}<seed>, not {', '.join(q for q in fr if dev_seed(q) is None)}")
        if seeds is not None and sorted(int(x) for x in seeds) != sorted(got):
            _fail(f"seeds {' '.join(map(str, seeds))} are not those of the panel ids ({', '.join(fr)})")
        seeds = got
    if len(seeds) != len(fr):
        _fail(f"{len(seeds)} seeds for {len(fr)} panels")
    m = dict(version=VERSION, kind=kind, csv=resolve(csv).name, bytes=resolve(csv).stat().st_size, sha256=sha256_file(csv),
             rows=int(len(d)), columns=list(d.columns), extra_columns=facts["extra_columns"],
             panels=[dict(panel_id=p, seed=int(s), rows=int(len(x)), sha256=panel_digest(x)) for (p, x), s in zip(fr.items(), seeds)],
             checks=facts, physical=dict(file=PHYSICAL, sha256=sha256_file(ROOT / PHYSICAL)), commit=_commit(),
             frozen=datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    if generator is not None:
        m["generator"] = generator
    if frozen_code is not None:
        m["frozen_code"] = frozen_code
    _kind_rules(m, csv)
    return m


def _kind_rules(m: dict, csv) -> None:
    """The rules of a manifest's kind (module text)."""
    seeds = [p["seed"] for p in m["panels"]]
    if m["kind"] == "delivered":
        if resolve(csv) != resolve(DELIVERED):
            _fail(f"a delivered manifest is for {DELIVERED} only, not {rel(csv)}")
        if seeds != list(STUDY_SEEDS):
            _fail(f"the delivered panels are the seeds {' '.join(map(str, STUDY_SEEDS))}, not {' '.join(map(str, seeds))}")
        if any(p["panel_id"].startswith(DEV_PREFIX) for p in m["panels"]):
            _fail(f"a panel id starting with {DEV_PREFIX} (a development panel) in the delivered file")
    else:
        if any(dev_seed(p["panel_id"]) != p["seed"] for p in m["panels"]):
            _fail(f"a development panel's seed is not that of its id {DEV_PREFIX}<seed>")
        if set(seeds) & set(STUDY_SEEDS):
            _fail(f"development panels may not use the study seeds {' '.join(map(str, STUDY_SEEDS))}")
        if resolve(DELIVERED).parent in resolve(csv).parents:
            _fail(f"development panels may not be in the folder of the delivered file ({rel(resolve(DELIVERED).parent)})")


def write_manifest(csv, m: dict) -> Path:
    """Writes the manifest beside the file, never over an existing one (frozen)."""
    p = manifest_path(resolve(csv))
    if p.exists():
        _fail(f"{rel(p)} exists: a manifest is frozen, never overwritten")
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    os.link(tmp, p)                      # fails if p appeared meanwhile
    tmp.unlink()
    return p


def freeze(csv: str = None) -> Path:
    """On delivery: the checks of DELIVERED (csv None: DELIVERED), then its manifest (kind delivered, seeds STUDY_SEEDS),
    written once."""
    csv = DELIVERED if csv is None else csv
    if resolve(csv) != resolve(DELIVERED):
        _fail(f"freeze is for the delivered file {DELIVERED} only (development panels: generate)")
    if not resolve(csv).is_file():
        _fail(f"{DELIVERED} is not here")
    if manifest_path(resolve(csv)).exists():
        _fail(f"{rel(manifest_path(resolve(csv)))} exists: a manifest is frozen, never overwritten")
    fc = frozen_code()
    return write_manifest(csv, build_manifest(csv, "delivered", STUDY_SEEDS, frozen_code=fc))


def _git(root, *args) -> tuple:
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError as e:
        return 1, str(e)
    return r.returncode, r.stdout.strip()


def frozen_code(root=None, tag: str = None, commit: str = None) -> dict:
    """{tag, commit} of the frozen code, after checking (module text): the tag exists (and is the commit given, if one is), and
    the working tree's code and emulator artifacts (FROZEN_PATHS: changed, deleted or new files) are those of the tag; later
    commits that touch nothing of FROZEN_PATHS (the data commit) are allowed.  root: the repository (default ROOT)."""
    root, tag = ROOT if root is None else Path(root), FROZEN_TAG if tag is None else tag
    rc, c = _git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}")
    if rc or not c:
        _fail(f"the frozen tag {tag} does not exist (freeze procedure: commit the code, git tag {tag}, then freeze)")
    if commit is not None and c != commit:
        _fail(f"the tag {tag} is {c}, not the commit {commit} the panels were frozen with")
    rc1, changed = _git(root, "diff", "--name-only", c, "--", *FROZEN_PATHS)
    rc2, new = _git(root, "ls-files", "--others", "--exclude-standard", "--", *FROZEN_PATHS)
    if rc1 or rc2:
        _fail(f"git could not compare the tree with the tag {tag}")
    files = [x for x in (changed + "\n" + new).splitlines() if x.strip()]
    if files:
        _fail(f"code or emulator artifacts differ from the frozen tag {tag}: {' '.join(files[:8])}" + " ..." * (len(files) > 8))
    return dict(tag=tag, commit=c)


def frozen_check(m: dict, root=None) -> dict:
    """The study's provenance: the delivered manifest records the frozen tag and commit, and frozen_code holds for them."""
    fc = m.get("frozen_code")
    if m.get("kind") != "delivered" or not isinstance(fc, dict) or not fc.get("tag") or not fc.get("commit"):
        _fail("the manifest records no frozen code (tag and commit): not a manifest of the freeze procedure")
    return frozen_code(root, fc["tag"], fc["commit"])


def verify(csv, kind: str = None) -> dict:
    """The manifest of the file, after verifying it (module text); kind: the kind it must have (None: either)."""
    p, mp = resolve(csv), manifest_path(resolve(csv))
    if not p.is_file():
        _fail(f"{rel(p)} is not here")
    if not mp.is_file():
        _fail(f"{rel(p)} has no manifest ({rel(mp)})")
    try:
        m = json.loads(mp.read_text(encoding="utf-8"))
    except ValueError as e:
        _fail(f"{rel(mp)} is not readable JSON: {e}")
    if m.get("version") != VERSION or m.get("kind") not in KINDS:
        _fail(f"{rel(mp)} is not a v5.12 panels manifest")
    if kind is not None and m["kind"] != kind:
        _fail(f"{rel(p)} is {m['kind']} panels, not {kind}")
    got = dict(csv=p.name, bytes=p.stat().st_size, sha256=sha256_file(p))
    wrong = [f"{k} {got[k]} (manifest {m.get(k)})" for k in got if got[k] != m.get(k)]
    if wrong:
        _fail(f"{rel(p)} is not the file of its manifest: " + "; ".join(wrong))
    ph = sha256_file(ROOT / PHYSICAL)
    if (m.get("physical") or {}).get("sha256") != ph:
        _fail(f"{PHYSICAL} (sha256 {ph}) is not the file the manifest's isolation checks used "
              f"({(m.get('physical') or {}).get('sha256')})")
    d = read_csv(p)
    bad, _ = check_frame(d)
    if bad:
        _fail(f"{rel(p)} fails its checks: " + "; ".join(bad))
    fr = panel_frames(d)
    want = [(x["panel_id"], x["rows"], x["sha256"]) for x in m.get("panels", [])]
    if [(q, len(x), panel_digest(x)) for q, x in fr.items()] != want:
        _fail(f"{rel(p)}: panels, rows or digests not those of the manifest")
    _kind_rules(m, p)
    return m


_LOADED: dict = {}


def load(csv) -> SimpleNamespace:
    """The verified panels of a file (verify), cached by path and sha256: path, rel, kind, key (the file's sha256), manifest,
    seeds, ids {seed: panel id}, frames {seed: panel_frames' frame}; frame(seed) and panel(seed)."""
    p = resolve(csv)
    if not p.is_file():
        _fail(f"{rel(p)} is not here")
    key = (str(p), sha256_file(p))
    if key not in _LOADED:
        m = verify(p)
        fr = panel_frames(read_csv(p))
        ids = {int(x["seed"]): x["panel_id"] for x in m["panels"]}
        P = SimpleNamespace(path=p, rel=rel(p), kind=m["kind"], key=m["sha256"], manifest=m, seeds=tuple(ids), ids=ids,
                            frames={s: fr[q] for s, q in ids.items()})
        P.frame = lambda s, P=P: P.frames[_seed(P, s)].copy()
        P.panel = lambda s, P=P: P.ids[_seed(P, s)]
        _LOADED[key] = P
    return _LOADED[key]


def _seed(P: SimpleNamespace, s) -> int:
    s = int(s)
    if s not in P.ids:
        _fail(f"seed {s} is not a panel of {P.rel} (its seeds {' '.join(map(str, P.seeds))})")
    return s


def study_ids(seed: int) -> list:
    """The study's split ids of a study seed: K = 500 + 10 (seed - 1090) + j, j = 0..9."""
    return [STUDY_K0 + SPLITS * (int(seed) - STUDY_SEEDS[0]) + j for j in range(SPLITS)]


def guard(P: SimpleNamespace, seed: int, split_id) -> None:
    """Refuses a stream the panels may not give (module text)."""
    _seed(P, seed)
    if split_id is None:
        _fail("the panels need --split_id K")
    K = int(split_id)
    if P.kind == "delivered":
        if int(seed) not in STUDY_SEEDS or K not in study_ids(seed):
            _fail(f"the delivered panels give only the study's streams: seed {seed} with split ids "
                  f"{' '.join(map(str, study_ids(seed))) if int(seed) in STUDY_SEEDS else '(none)'}, not {K}")
    elif K in STUDY_IDS or int(seed) in STUDY_SEEDS:
        _fail(f"development panels may not use the study's seeds {' '.join(map(str, STUDY_SEEDS))} or split ids "
              f"{STUDY_IDS[0]}-{STUDY_IDS[-1]} (seed {seed}, K {K})")


# ------------------------------------------------------------------------------------------------------------ development
def h57(th):
    from .dim_real import h57 as h
    return h(th)


def y_raw(emu, y_s: np.ndarray) -> np.ndarray:
    """NetRevenue from standardised responses: the runner's transform (signed log1p over c, then standardised) inverted."""
    z = np.asarray(y_s, float) * float(emu.ys.scale_[0]) + float(emu.ys.mean_[0])
    return np.sign(z) * emu.c * np.expm1(np.abs(z))


def generate(out, seeds: Sequence[int], inject: float = 0.0, noise: float = NOISE) -> Path:
    """Development panels with the delivered schema and design from the emulator (module text); writes out and its manifest
    (kind development) and returns the manifest's path.  Refuses the study seeds, DELIVERED's folder and an existing file."""
    import pandas as pd
    from . import dim_real as R
    seeds = [int(s) for s in seeds]
    if len(seeds) != N_PANELS or len(set(seeds)) != N_PANELS:
        _fail(f"generate: {N_PANELS} distinct seeds")
    if set(seeds) & set(STUDY_SEEDS):
        _fail(f"generate: development panels may not use the study seeds {' '.join(map(str, STUDY_SEEDS))}")
    if min(seeds) < 0:
        _fail("generate: seeds >= 0 (the panel ids are DEV<seed>)")
    p = resolve(out)
    if resolve(DELIVERED).parent in p.parents or p == resolve(DELIVERED):
        _fail(f"generate: not into the folder of the delivered file ({rel(resolve(DELIVERED).parent)})")
    if p.exists() or manifest_path(p).exists():
        _fail(f"generate: {rel(p)} or its manifest exists")
    if not (math.isfinite(inject) and math.isfinite(noise) and noise >= 0.0):
        _fail("generate: --inject and the noise must be finite numbers, the noise >= 0")
    emu, phys = R.emulator(), physical_rows()
    used = {float(L): set(phys.get(float(L), set())) for L in LEVELS}
    rows = []
    for s in seeds:
        rng = np.random.default_rng([GEN_TAG, s])
        for l, L in enumerate(LEVELS):
            rv = rng.permutation(np.array(R_VALUES))
            r = rng.permutation(np.concatenate([np.repeat(rv[:4], 3), np.repeat(rv[4:], 4)]))
            X = np.zeros((PER_LEVEL, 5), np.int64)
            for i in range(PER_LEVEL):
                while True:
                    x = (int(rng.integers(LO["W"], HI["W"] + 1)), int(r[i]), int(rng.integers(LO["M1"], HI["M1"] + 1)),
                         int(rng.integers(LO["M2"], HI["M2"] + 1)), int(rng.integers(LO["Q"], HI["Q"] + 1)))
                    if x not in used[float(L)]:
                        break
                used[float(L)].add(x)
                X[i] = x
            ys = emu.y_sim(emu.x_s(X.astype(float)), emu.theta_s([float(L)]))[0]
            ys = ys + inject * float(h57(float(L))) + noise * rng.standard_normal(PER_LEVEL)
            y = np.round(y_raw(emu, ys))
            for i in range(PER_LEVEL):
                rows.append((f"{DEV_PREFIX}{s}", 200 * l + i + 1, MODE, *[int(v) for v in X[i]], float(y[i]), 60.0 * L, float(L)))
    d = pd.DataFrame(rows, columns=list(COLUMNS))
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    d.to_csv(tmp, index=False)
    os.replace(tmp, p)
    gen = dict(tag=GEN_TAG, seeds=seeds, inject=float(inject), noise=float(noise), shape="A h(theta), dim_real.h57",
               emulator="dim_real.emulator (nn_std.bundle.joblib, factory_aggregated.npz transforms)")
    return write_manifest(p, build_manifest(p, "development", seeds, gen))


# ------------------------------------------------------------------------------------------------------------ command line
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="the checks of a panel file (no manifest)")
    c.add_argument("csv")
    sub.add_parser("freeze", help=f"on delivery: the checks of {DELIVERED}, then its manifest (written once)")
    v = sub.add_parser("verify", help="a panel file against its manifest, and its checks again")
    v.add_argument("csv", nargs="?", default=DELIVERED)
    g = v.add_mutually_exclusive_group()
    g.add_argument("--study", action="store_true", help=f"the delivered file {DELIVERED} (kind delivered) and the "
                   f"frozen code (frozen_check: tag {FROZEN_TAG})")
    g.add_argument("--development", action="store_true", help="kind development")
    n = sub.add_parser("generate", help="development panels from the emulator")
    n.add_argument("out")
    n.add_argument("--seeds", type=int, nargs="+", required=True)
    n.add_argument("--inject", type=float, default=0.0, help="A of the injected discrepancy A h(theta) (default 0)")
    n.add_argument("--noise", type=float, default=NOISE, help=f"sd of the noise in standardised units (default {NOISE})")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        bad, facts = check_frame(read_csv(a.csv))
        print(json.dumps(facts, indent=1))
        if bad:
            print("PROBLEMS:\n  " + "\n  ".join(bad))
            return 1
        print(f"{rel(a.csv)}: all checks pass")
        return 0
    if a.cmd == "freeze":
        p = freeze()
        print(f"wrote {rel(p)} (sha256 {json.loads(p.read_text())['sha256']})")
        return 0
    if a.cmd == "verify":
        if a.study and resolve(a.csv) != resolve(DELIVERED):
            _fail(f"--study verifies {DELIVERED}, not {rel(a.csv)}")
        m = verify(a.csv, "delivered" if a.study else "development" if a.development else None)
        if a.study:
            fc = frozen_check(m)
            print(f"frozen code: tag {fc['tag']}, commit {fc['commit']}")
        print(f"{rel(a.csv)}: {m['kind']} panels, sha256 {m['sha256']}, " + ", ".join(
            f"{x['panel_id']} -> seed {x['seed']}" for x in m["panels"]) + ": verified")
        return 0
    p = generate(a.out, a.seeds, a.inject, a.noise)
    print(f"wrote {rel(a.out)} and {rel(p)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
