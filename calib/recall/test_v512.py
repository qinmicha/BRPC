"""Checks of v5.12's preparation (docs/notes/v512_spec.md deliverables 1-4): the panel loader and its manifest
(calib/recall/panels_v512.py), the panel streams of dim_real (--row_split v512 --panels), the summary
(calib/recall/summarize_v512.py) and the launcher (figs/recall/logs/s12_v512_run.sh).  Development panels only (seeds 1190-1192
and 1290-1292, split ids 950-951), generated here from the emulator into a temporary folder.  Run from the repository root:

    python -m calib.recall.test_v512 [t_defaults t_loader t_manifest t_rows t_isolation t_correction t_cli t_launcher
                                      t_verdict t_summary]

  t_defaults    existing configurations (v5.7's correction runs, v5.8's configuration, a default PlantSim run): streams, JSON
                and printed text of the code at BEFORE, bit for bit (run times apart);
  t_loader      the checks of a panel file: the raw header (duplicate, misspelled, empty names; a BOM passes); a generated file passes; each kind of problem (schema, design, R balance, a
                combination repeated across panels, a combination of physical_data.csv) is found; row order does not matter;
  t_manifest    freeze / verify / load: no manifest, a changed file, the wrong kind, a manifest never overwritten, the kind
                rules (delivered: its path, the study seeds, no DEV ids; development: no study seed, not in the delivered
                folder), guard (delivered: the study's split ids of each seed only; development: never a study id), the
                generator's refusals;
  t_frozen      frozen_code / frozen_check in a temporary repository: the tag's commit; a later data commit allowed; a
                changed, new or deleted file of the code or emulator artifacts, code committed after the tag, a missing tag or
                another commit refused;
  t_rows        v512_rows = the specification (summarize_v512.geometry); the ten calibration blocks partition each upper level;
                calibration and screened rows disjoint; the streams' rows = stream_rows; P20 has 9 batches per level; the
                versions and the arms of the same rows are paired (same rows, same label);
  t_isolation   a change to another panel (and the order of the file's rows) leaves a panel's stream, residuals and
                correction unchanged; a change to the panel changes them;
  t_correction  the correction of the panel = v5.7's estimator by loops on the residuals computed by hand; summarize_v57.estimate
                with the panel's residuals agrees; injected discrepancy (A = 0.05) detected (a > 0) under real responses in
                every panel and version, not under synthetic responses; zero discrepancy: b within 3.5 tau;
  t_cli         dim_screen's refusals of --panels / --row_split v512 misuse;
  t_launcher    the launcher with a stand-in python: the study refused without the delivered file and manifest (nothing
                started), 1,080 study runs with their command lines (stand-in verification), development overrides all or none,
                no study seed, id, folder or delivered file, a development set's runs; with the real verification a changed
                development file is refused;
  t_verdict     the decision by hand: decide's truth table, K names, the arms of the readings, K2's precision flag; and an
                independent recomputation from the JSONs alone (hand: no summary code) of every K1-K7 and readings 1-4 condition
                (value, limit, met), reading 3 without 30 min, the decision, the interaction and the excess, on the small runs;
  t_summary     36 + 36 small runs (64 particles, one panel, one split) of injected and zero development panels: the summary
                reads them, the decision is the conjunction of its conditions, the injected correction is detected; changed
                records stop it (correction, rows, panel, settings, a missing run); the summary's refusals.
"""
from __future__ import annotations

import io
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from . import dim_real as R
from . import dim_screen as D
from . import panels_v512 as PV
from . import summarize_v512 as S
from . import summarize_v57 as S57
from . import summarize_v58 as S58
from . import test_v53 as T3
from . import test_v57 as T57
from .test_dim_borrow import ok
from .test_v53 import refused

BEFORE = "9d92925"                    # the last commit before v5.12's code (its specification: a3d65a8)
LAUNCHER = D.ROOT / "figs/recall/logs/s12_v512_run.sh"
TUNED = "figs/recall/s06/tuned_v56_wflat0.25.json"
RULES = "--borrow flat original wflat:0.02 mix:log:0 sgate:8 pmix:1"
SET = "--s2 floor --particles 1024 --M_query 1024 --mc_scale auto --horizon 6 --sources flat --calib"
SEEDS_A, SEEDS_B = (1190, 1191, 1192), (1290, 1291, 1292)
A_INJ = 0.05
ARM = {"R4": "--real plant1-replay --real_batch 4 --response real", "R20": "--real plant1-replay --real_batch 20 --response real",
       "P4": "--real plant1 --real_batch 4 --response real", "P20": "--real plant1 --real_batch 20 --response real",
       "E4": "--real plant1-replay --real_batch 4 --response emu", "E20": "--real plant1-replay --real_batch 20 --response emu"}
_TD = tempfile.TemporaryDirectory(prefix="test_v512_")
TD = Path(_TD.name)
_GEN: dict = {}


def panels(name: str, seeds=SEEDS_A, inject: float = 0.0) -> Path:
    """Development panels generated once per name (in a temporary folder)."""
    if name not in _GEN:
        p = TD / name / "panels.csv"
        PV.generate(p, seeds, inject)
        _GEN[name] = p
    return _GEN[name]


def frame_of(csv: Path):
    return PV.read_csv(csv)


def write_dev(d, path: Path, seeds=SEEDS_A) -> Path:
    """A changed panel table as a development file with its manifest (the checks must pass)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(path, index=False)
    PV.write_manifest(path, PV.build_manifest(path, "development", seeds))
    return path


def problems(d) -> list:
    return PV.check_frame(d)[0]


def has(d, *words) -> bool:
    b = problems(d)
    return any(all(w in x for w in words) for x in b)


def stream(arm: str, seed: int, K: int, csv, version=None):
    p, b, r = S.ARMS[arm]
    return R.make_real_stream(p, seed, b, row_split="v512", split_id=K, response=r, corr=version,
                              corr_form="v57" if version else "v55", panels=str(csv))


def by_level(st) -> dict:
    out = {}
    for c in st.batches:
        out.setdefault(c["reg"], set()).update(int(r) for r in c["rows"])
    return out


def bat(st) -> list:
    return [[c["x"].tobytes(), c["y"].tobytes(), c["th"].tobytes(), list(c["rows"]), c["seg"], c["reg"], c["N"]]
            for c in st.batches]


# ------------------------------------------------------------------------------------------------ old runs unchanged
def t_defaults():
    """Without --row_split v512: v5.7's correction runs (real, synthetic), v5.8's configuration (R4, P20) and a default
    PlantSim run: streams, JSON and printed text of the code at BEFORE, bit for bit (run times apart)."""
    small = "--s2 floor --particles 64 --M_query 64 --mc_scale auto --horizon 6 --sources flat --calib"
    tuned = f"--tuned {D.ROOT / TUNED} {RULES}"
    T3.against(BEFORE, [f"--real plant1-replay --real_batch 20 --row_split v55 --response real --split_id 950 --seeds 999 "
                        f"--emu_corr V25 --emu_corr_form v57 {small} --borrow original flat wflat:0.25 sgate:8",
                        f"--real plant1-replay --real_batch 4 --row_split v55 --response emu --split_id 951 --seeds 999 "
                        f"--emu_corr Vall --emu_corr_form v57 {small} --borrow original flat wflat:0.25",
                        f"--real plant1-replay --real_batch 4 --row_split both --split_id 950 --response real --seeds 999 {small} "
                        f"{tuned}",
                        f"--real plant1 --real_batch 20 --row_split both --split_id 951 --response real --seeds 999 {small} {tuned}",
                        "--real plant1 --real_batch 20 --seeds 999 --s2 floor --particles 64 --M_query 64 --horizon 6 --borrow all"],
               "BRPC_V512_BEFORE_DIR")


# ------------------------------------------------------------------------------------------------ the loader's checks
def t_loader():
    p = panels("zero")
    d = frame_of(p)
    bad, facts = PV.check_frame(d)
    ok("generated development panels: every check passes (3 panels, 200 rows per level, R balanced, no repeated combination, "
       "no physical_data.csv combination)", not bad and facts["panels"] == [f"DEV{s}" for s in SEEDS_A] and facts["rows"] == 3600
       and facts["repeated"] == 0 and facts["physical_overlap"] == 0, "; ".join(bad))
    for col, what in (("Q", "columns missing: Q"), ("CustomerLbd_sec", "columns missing: CustomerLbd_sec")):
        ok(f"a column missing ({col}) is found", has(d.drop(columns=[col]), what))
    x = d.copy()
    x["extra"] = 1
    ok("a further column is allowed and recorded", not problems(x) and PV.check_frame(x)[1]["extra_columns"] == ["extra"])
    cases = []
    x = d.copy(); x.loc[5, "NetRevenue"] = np.nan; cases.append(("an empty value", x, ("empty values in: NetRevenue",)))
    x = d.copy().astype({"R": object}); x.loc[5, "R"] = "fifty"; cases.append(("a number that is not one", x, ("R: not numbers",)))
    x = d.copy().astype({"W": float}); x.loc[5, "W"] = 10.5; cases.append(("a fractional W", x, ("W: not whole numbers",)))
    x = d.copy(); x.loc[5, "NetRevenue"] = np.inf; cases.append(("an infinite response", x, ("NetRevenue: not finite",)))
    x = d.copy(); x.loc[5, "mode"] = 2; cases.append(("a row of mode 2", x, ("mode: not 1",)))
    x = d.copy(); x.loc[5, ["CustomerLbd_min", "CustomerLbd_sec"]] = [7.0, 420.0]; cases.append(("a level 7 min", x, ("values other",)))
    x = d.copy(); x.loc[5, "CustomerLbd_sec"] += 1.0; cases.append(("seconds not 60 x minutes", x, ("CustomerLbd_sec: not 60",)))
    x = d.copy(); x.loc[5, "t"] = x.loc[6, "t"]; cases.append(("a time step twice in a panel and level", x,
                                                               ("(panel_id, CustomerLbd_min, t): not unique",)))
    x = d.copy(); x["row_id"] = np.arange(len(x)); x.loc[5, "row_id"] = 6; cases.append(("row_id twice", x, ("row_id: not unique",)))
    x = d[d["panel_id"] != "DEV1192"].copy(); cases.append(("two panels", x, ("2 panels (expected 3)",)))
    x = d.copy(); x.loc[5, "W"] = 16; cases.append(("W outside the box", x, ("W: outside 10-15",)))
    x = d.drop(index=[5]).copy(); cases.append(("a row missing", x, ("panel DEV1190: 1199 rows", "expected 200 at each level")))
    for name, x, words in cases:
        ok(f"{name}: found", has(x, *words), "; ".join(problems(x))[:200])
    lev, R_ = d["CustomerLbd_min"].to_numpy(), d["R"].to_numpy()
    m = (d["panel_id"] == "DEV1190").to_numpy() & (lev == 15)
    i, j = np.flatnonzero(m)[:2]
    k = np.flatnonzero(m & (R_ != R_[i]))[0]
    x = d.copy(); x.loc[i, "R"] = int(R_[k])
    ok("R not balanced in a panel and level (one R changed): found", has(x, "panel DEV1190, 15 min: R not balanced"))
    i = np.flatnonzero((d["panel_id"] == "DEV1190").to_numpy() & (lev == 20))[0]
    j = np.flatnonzero((d["panel_id"] == "DEV1191").to_numpy() & (lev == 20) & (R_ == R_[i]))[0]
    x = d.copy(); x.loc[j, ["W", "M1", "M2", "Q"]] = d.loc[i, ["W", "M1", "M2", "Q"]].to_numpy()
    ok("a combination of one panel repeated in another at the same level: found (R balance kept)",
       has(x, "repeated within a level", "1 rows") and not has(x, "not balanced"))
    x = d.copy(); x.loc[j, ["W", "M1", "M2", "Q"]] = d.loc[i, ["W", "M1", "M2", "Q"]].to_numpy()
    x.loc[j, ["CustomerLbd_min", "CustomerLbd_sec"]] = [25.0, 1500.0]
    ok("... the same combination at another level is not a repeat (the level counts)", not has(x, "repeated within a level"))
    ph = PV.physical_rows()
    L = next(L for L in PV.LEVELS if ph.get(float(L)))
    w = sorted(ph[float(L)])[0]
    i = np.flatnonzero((d["panel_id"] == "DEV1192").to_numpy() & (lev == L) & (R_ == w[1]))
    x = d.copy()
    if len(i):
        x.loc[i[0], ["W", "M1", "M2", "Q"]] = [w[0], w[2], w[3], w[4]]
    ok(f"a combination of physical_data.csv at the same level ({L} min): found", len(i) > 0
       and has(x, "of a physical_data.csv row at the same CustomerLbd_min: 1 rows"))
    y = d.sample(frac=1.0, random_state=3)
    f0, f1 = PV.panel_frames(d), PV.panel_frames(y)
    ok("the order of the file's rows does not matter: the same panels, row ids and digests",
       list(f0) == list(f1) and all(PV.panel_digest(f0[q]) == PV.panel_digest(f1[q]) for q in f0))
    ok("panel order: integers as numbers (2 < 10), else as text", PV.panel_order(["10", "2", "3", "2"]) == ["2", "3", "10"]
       and PV.panel_order(["b", "a", "c"]) == ["a", "b", "c"])
    z = d.copy()
    z["t"] = z["t"] - 200 * (z["CustomerLbd_min"].astype(int) // 5 - 1)
    fz = PV.panel_frames(z)
    ok("t restarting at each level (1..200 per level) passes as well as t running over the panel (1..1200), and gives the "
       "same rows in the same order (the same row ids)", not problems(z) and sorted(set(z["t"])) == list(range(1, 201))
       and sorted(set(d["t"])) == list(range(1, 1201))
       and all(f0[q].drop(columns="t").equals(fz[q].drop(columns="t")) for q in f0))
    w = z.copy(); w.loc[5, "t"] = w.loc[6, "t"]
    ok("... with per-level t: a time step twice in a panel and level is found; the same t at another level is not a repeat",
       has(w, "(panel_id, CustomerLbd_min, t): not unique") and not has(z, "not unique"))
    w = z.sample(frac=1.0, random_state=5)
    fw = PV.panel_frames(w)
    ok("... and the file's row order does not matter there either", all(fz[q].equals(fw[q]) for q in fz))
    lines = p.read_text(encoding="utf-8").splitlines(True)
    hd = TD / "hdr"
    hd.mkdir()
    for nm, head, rows, words in (
            ("two NetRevenue columns (the first zeros)", "NetRevenue," + lines[0], ["0," + x for x in lines[1:]],
             "header: columns more than once: NetRevenue"),
            ("a misspelled name", lines[0].replace("NetRevenue", "Netrevenue"), lines[1:],
             "header: columns missing (exact names): NetRevenue"),
            ("a name with a space", lines[0].replace("NetRevenue", " NetRevenue"), lines[1:],
             "header: columns missing (exact names): NetRevenue"),
            ("an empty name", lines[0].rstrip("\n") + ",\n", [x.rstrip("\n") + ",1\n" for x in lines[1:]],
             "header: an empty column name")):
        f = hd / f"{len(list(hd.iterdir()))}.csv"
        f.write_text(head + "".join(rows), encoding="utf-8")
        ok(f"raw header: {nm}: refused before pandas (read_csv, check, build_manifest)",
           refused(lambda: PV.read_csv(f), words) and refused(lambda: PV.main(["check", str(f)]), words)
           and refused(lambda: PV.build_manifest(f, "development"), words))
    f = hd / "bom.csv"
    f.write_text("\ufeff" + "".join(lines), encoding="utf-8")
    ok("raw header: a UTF-8 byte order mark is not part of the first name (the file passes)",
       not PV.header_problems(f) and not problems(PV.read_csv(f)))


# ------------------------------------------------------------------------------------------------ manifest
def t_manifest():
    p = panels("zero")
    m = PV.verify(p, "development")
    ok("a generated file verifies (development) and its manifest records the generator, seeds and panel digests",
       m["kind"] == "development" and [x["seed"] for x in m["panels"]] == list(SEEDS_A) and m["generator"]["inject"] == 0.0
       and m["sha256"] == PV.sha256_file(p))
    ok("... not as delivered panels", refused(lambda: PV.verify(p, "delivered"), "is development panels, not delivered"))
    q = TD / "m1" / "panels.csv"
    q.parent.mkdir()
    shutil.copy(p, q)
    ok("a file without its manifest: refused", refused(lambda: PV.verify(q), "has no manifest"))
    shutil.copy(PV.manifest_path(p), PV.manifest_path(q))
    ok("a copy with the manifest: verifies (the name, bytes and sha256 are those of the copy)", PV.verify(q)["sha256"] == m["sha256"])
    b = q.read_bytes()
    q.write_bytes(b.replace(b",", b",", 1)[:-2] + (b"1\n" if b[-2:-1] != b"1" else b"2\n"))
    ok("one character of the file changed: refused", refused(lambda: PV.verify(q), "is not the file of its manifest", "sha256"))
    ok("... and load refuses it", refused(lambda: PV.load(q), "is not the file of its manifest"))
    q.write_bytes(b)
    ok("... the original bytes: verified again", PV.verify(q)["sha256"] == m["sha256"])
    ok("a manifest is never overwritten (write_manifest, generate into an existing file)",
       refused(lambda: PV.write_manifest(q, m), "frozen, never overwritten")
       and refused(lambda: PV.generate(q, SEEDS_B), "or its manifest exists"))
    mm = json.loads(PV.manifest_path(q).read_text())
    for edit, words in ((lambda x: x["panels"][0].update(seed=1090), "seed is not that of its id"),
                        (lambda x: x["panels"][1].update(sha256="0" * 64), "digests not those of the manifest"),
                        (lambda x: x.update(kind="other"), "not a v5.12 panels manifest"),
                        (lambda x: x.update(kind="delivered"), "is for data/plantsim_v512/panels.csv only")):
        y = json.loads(json.dumps(mm))
        edit(y)
        PV.manifest_path(q).write_text(json.dumps(y))
        ok(f"a changed manifest ({words}): refused", refused(lambda: PV.verify(q), words))
    PV.manifest_path(q).write_text(json.dumps(mm))
    ok("generate refuses the study seeds, two seeds, the delivered folder",
       refused(lambda: PV.generate(TD / "g1.csv", (1090, 1191, 1192)), "may not use the study seeds")
       and refused(lambda: PV.generate(TD / "g2.csv", (1190, 1191)), "3 distinct seeds")
       and refused(lambda: PV.generate(PV.ROOT / "data/plantsim_v512/dev.csv", SEEDS_B), "not into the folder of the delivered")
       and not (PV.ROOT / "data/plantsim_v512/dev.csv").exists())
    ok("freeze is for the delivered file only", refused(lambda: PV.freeze(str(q)), "freeze is for the delivered file"))
    for seeds in ((1392, 1390, 1391), (999, 1000, 77)):
        g = TD / f"g_{seeds[0]}" / "panels.csv"
        PV.generate(g, seeds)
        mg, P = PV.verify(g, "development"), PV.load(g)
        st = stream("R4", seeds[1], 950, g)
        ok(f"development seeds {' '.join(map(str, seeds))}: each panel's seed is that of its id (panel order "
           f"{', '.join(x['panel_id'] for x in mg['panels'])}); the stream of seed {seeds[1]} reads DEV{seeds[1]}",
           all(PV.dev_seed(x["panel_id"]) == x["seed"] for x in mg["panels"]) and sorted(P.seeds) == sorted(seeds)
           and all(P.panel(x) == f"DEV{x}" for x in seeds) and st.info["v512"]["panels"]["panel_id"] == f"DEV{seeds[1]}"
           and np.array_equal(R.panel_arrays(P, seeds[1])[3],
                              R.emulator().y_s(frame_of(g).query(f"panel_id == 'DEV{seeds[1]}'").sort_values(
                                  ["CustomerLbd_min", "t"])["NetRevenue"].to_numpy(float))))
    y = json.loads(PV.manifest_path(g).read_text())
    y["panels"][0]["seed"], y["panels"][1]["seed"] = y["panels"][1]["seed"], y["panels"][0]["seed"]
    PV.manifest_path(g).write_text(json.dumps(y))
    ok("a development manifest whose seeds are not those of the ids: refused", refused(lambda: PV.verify(g), "seed is not that of its id"))
    x = frame_of(p)
    x["panel_id"] = x["panel_id"].map({"DEV1190": "A", "DEV1191": "B", "DEV1192": "C"})
    h = TD / "ids" / "panels.csv"
    h.parent.mkdir()
    x.to_csv(h, index=False)
    x["panel_id"] = x["panel_id"].map({"A": "DEV1090", "B": "DEV1191", "C": "DEV1192"})
    h2 = TD / "ids" / "study.csv"
    x.to_csv(h2, index=False)
    x["panel_id"] = x["panel_id"].map({"DEV1090": "A", "DEV1191": "B", "DEV1192": "C"})
    ok("development panels need ids DEV<seed>, no study seed among them; given seeds must be those of the ids",
       refused(lambda: PV.build_manifest(h, "development"), "development panel ids are DEV<seed>")
       and refused(lambda: PV.build_manifest(h2, "development"), "may not use the study seeds")
       and refused(lambda: PV.build_manifest(p, "development", (1190, 1191, 1193)), "are not those of the panel ids")
       and [x["seed"] for x in PV.build_manifest(p, "development", (1192, 1190, 1191))["panels"]] == list(SEEDS_A))
    if not PV.resolve(PV.DELIVERED).exists():
        ok("freeze without the delivered file: refused", refused(PV.freeze, "is not here"))
    # the delivered kind, with DELIVERED pointed at a temporary folder
    old, real_fc, old_tag = PV.DELIVERED, PV.frozen_code, PV.FROZEN_TAG
    fake = dict(tag="recall-v5.12-test-no-such-tag", commit="0" * 40)
    try:
        PV.DELIVERED = str(TD / "deliv" / "plantsim_v512" / "panels.csv")
        PV.FROZEN_TAG = fake["tag"]
        PV.frozen_code = lambda *a, **k: dict(fake)            # stand-in: the frozen code holds (t_frozen tests the real one)
        dv = Path(PV.DELIVERED)
        dv.parent.mkdir(parents=True)
        d = frame_of(p)
        d.to_csv(dv, index=False)
        ok("delivered: development panel ids (DEV...) refused at freeze", refused(PV.freeze, "starting with DEV")
           and not PV.manifest_path(dv).exists())
        d["panel_id"] = d["panel_id"].map({"DEV1190": "7", "DEV1191": "12", "DEV1192": "9"})
        d.to_csv(dv, index=False)
        PV.frozen_code = real_fc
        ok("delivered: freeze without the frozen tag: refused, no manifest",
           refused(PV.freeze, f"the frozen tag {fake['tag']} does not exist") and not PV.manifest_path(dv).exists())
        PV.frozen_code = lambda *a, **k: dict(fake)
        PV.freeze()                       # the default: DELIVERED (here the temporary one)
        PV.frozen_code = real_fc
        mv = PV.verify(dv, "delivered")
        ok("delivered: frozen once; panels in numeric order 7, 9, 12 -> seeds 1090, 1091, 1092; the manifest records the frozen "
           "code (tag and commit)", [(x["panel_id"], x["seed"]) for x in mv["panels"]] == [("7", 1090), ("9", 1091), ("12", 1092)]
           and refused(PV.freeze, "exists: a manifest is frozen") and mv["frozen_code"] == fake)
        ok("delivered: the study's summary and verify --study refuse without the frozen code (the recorded tag is missing)",
           refused(lambda: S.main(["--dir", str(TD / "no_runs")]), f"the frozen tag {fake['tag']} does not exist")
           and refused(lambda: PV.main(["verify", str(dv), "--study"]), f"the frozen tag {fake['tag']} does not exist")
           and refused(lambda: PV.frozen_check({k: v for k, v in mv.items() if k != "frozen_code"}), "records no frozen code"))
        keep_m = PV.manifest_path(dv).read_text()
        y = json.loads(keep_m)
        y["physical"]["sha256"] = "f" * 64
        PV.manifest_path(dv).write_text(json.dumps(y))
        ok("verify checks the recorded physical_data.csv digest", refused(lambda: PV.verify(dv), "physical_data.csv (sha256",
                                                                          "is not the file the manifest's isolation checks used"))
        PV.manifest_path(dv).write_text(keep_m)
        P = PV.load(dv)
        okk = [K for s in PV.STUDY_SEEDS for K in range(490, 540) if not refused(lambda s=s, K=K: PV.guard(P, s, K))]
        ok("delivered: guard gives each seed its ten study split ids only (500-509, 510-519, 520-529)",
           okk == list(range(500, 530)) and refused(lambda: PV.guard(P, 1190, 950), "is not a panel of"))
        ok("development panels in the delivered folder: refused",
           refused(lambda: PV.generate(dv.parent / "dev.csv", SEEDS_B), "not into the folder of the delivered"))
        Pd = PV.load(p)
        ok("development: guard refuses every study split id and the study seeds",
           all(refused(lambda K=K: PV.guard(Pd, 1190, K), "may not use the study") for K in PV.STUDY_IDS)
           and not refused(lambda: PV.guard(Pd, 1190, 950)) and not refused(lambda: PV.guard(Pd, 1190, 530)))
    finally:
        PV.DELIVERED, PV.frozen_code, PV.FROZEN_TAG = old, real_fc, old_tag


def flip_cov(r: dict) -> None:
    """Original's coverage flag 1 -> 0 at the first query whose truth is well inside its saved interval."""
    c = r["borrow"]["calib"]
    x = c["res"]["floor|none"]["original"]
    i = next(i for i, t in enumerate(c["theta"]) if x["cov"][i] == 1 and x["q025"][i] + 1e-3 < t < x["q975"][i] - 1e-3)
    x["cov"][i] = 0


def t_frozen():
    """panels_v512.frozen_code / frozen_check in a temporary repository holding stand-ins of FROZEN_PATHS."""
    with tempfile.TemporaryDirectory() as td:
        g = Path(td)

        def git(*a):
            return subprocess.run(["git", "-C", str(g), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                                  capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        for f in PV.FROZEN_PATHS:
            q = g / f / "recall" / "x.py" if f == "calib" else g / f
            q.parent.mkdir(parents=True, exist_ok=True)
            q.write_text(f"{f}\n")
        git("add", "-A")
        git("commit", "-q", "-m", "code")
        git("tag", "tagx")
        head = git("rev-parse", "HEAD")
        ok("frozen code: the tag's commit when the tree's code and artifacts are the tag's",
           PV.frozen_code(g, "tagx") == dict(tag="tagx", commit=head))
        (g / "data/plantsim_v512").mkdir(parents=True)
        (g / "data/plantsim_v512/panels.csv").write_text("x\n")
        git("add", "-A")
        git("commit", "-q", "-m", "data")
        ok("... a later commit of the data only is allowed", PV.frozen_code(g, "tagx", head)["commit"] == head)
        for f, how in (("calib/recall/x.py", "changed"), ("nn_std.bundle.joblib", "changed"), ("calib/recall/y.py", "new"),
                       ("physical_data.csv", "deleted")):
            q = g / f
            q.unlink() if how == "deleted" else q.write_text("other\n")
            ok(f"... a {how} {f}: refused, naming it", refused(lambda: PV.frozen_code(g, "tagx"), "differ from the frozen tag", f))
            if how == "new":
                q.unlink()
            else:
                git("checkout", "--", f)
        (g / "calib/recall/x.py").write_text("committed later\n")
        git("commit", "-q", "-am", "code after the tag")
        ok("... code committed after the tag (a clean tree): refused", refused(lambda: PV.frozen_code(g, "tagx"), "calib/recall/x.py"))
        git("reset", "-q", "--hard", "HEAD~1")
        ok("... the tag missing, or not the recorded commit: refused",
           refused(lambda: PV.frozen_code(g, "tagy"), "the frozen tag tagy does not exist")
           and refused(lambda: PV.frozen_code(g, "tagx", "0" * 40), "not the commit"))
        ok("frozen_check: the manifest's tag and commit; refused for a manifest without them",
           PV.frozen_check(dict(kind="delivered", frozen_code=dict(tag="tagx", commit=head)), g)["commit"] == head
           and refused(lambda: PV.frozen_check(dict(kind="delivered"), g), "records no frozen code"))


# ------------------------------------------------------------------------------------------------ rows, pairing, assembly
def t_rows():
    p = panels("zero")
    for s in SEEDS_A[:2]:
        blocks = {L: [] for L in S.UPPER}
        for K in range(950, 960):
            v, g = R.v512_rows(s, K), S.geometry(s, K)
            ok(f"seed {s}, K {K}: v512_rows = the specification (geometry), calibration and screening ids disjoint",
               all(v[l][0].tolist() == g[L][0] and v[l][1].tolist() == g[L][1] for l, L in enumerate(S.LEVELS))
               and all(not set(g[L][0]) & set(g[L][1]) and len(g[L][1]) == 180 for L in S.LEVELS)) if K in (950, 959) else None
            for L in S.UPPER:
                blocks[L].append(set(g[L][0]))
                if set(g[L][0]) | set(g[L][1]) != set(range(200 * (L // 5 - 1), 200 * (L // 5))):
                    ok(f"seed {s} K {K} {L} min: calibration and screening = the level's 200 ids", False)
        ok(f"seed {s}: the ten calibration blocks (K = 950..959) partition each upper level's 200 ids (20 each, rotating)",
           all(len(set().union(*b)) == 200 and sum(map(len, b)) == 200 for b in blocks.values()))
    s, K = SEEDS_A[0], 951
    st = {a: stream(a, s, K, p) for a in S.ARMS}
    ok("each arm's rows = stream_rows of the specification; no calibration row screened; P20: 9 batches per level (54)",
       all(st[a].info["v512"]["rows"] == S.stream_rows(a, s, K) == [r for c in st[a].batches for r in c["rows"]] for a in S.ARMS)
       and all(not set(st[a].info["v512"]["rows"]) & {r for L in S.UPPER for r in S.geometry(s, K)[L][0]} for a in S.ARMS)
       and st["P20"].info["n_batches"] == 54 and [x["len"] for x in st["P20"].segments] == [9] * 6)
    lv = {a: by_level(st[a]) for a in S.ARMS}
    scr = {l: set(S.geometry(s, K)[L][1]) for l, L in enumerate(S.LEVELS)}
    ok("rows per level: P4, P20, R20, E20 all 180 screened ids; R4 and E4 176 of them (v5.5's chunks of 44)",
       all(lv[a] == scr for a in ("P4", "P20", "R20", "E20")) and all(lv[a][l] < scr[l] and len(lv[a][l]) == 176
                                                                     for a in ("R4", "E4") for l in scr))
    ok("paired arms: R20 and E20 the same rows and inputs in the same order (responses differ), R4 and E4 too",
       [c["rows"] for c in st["R20"].batches] == [c["rows"] for c in st["E20"].batches]
       and all(np.array_equal(a["x"], b["x"]) for a, b in zip(st["R4"].batches, st["E4"].batches))
       and not all(np.array_equal(a["y"], b["y"]) for a, b in zip(st["R4"].batches, st["E4"].batches)))
    v = {x: stream("R20", s, K, p, x) for x in ("V0", "V25", "Vall")}
    ok("paired versions: the same batches and label for every version (common random numbers); only fam.corr_a differs",
       bat(v["V0"]) == bat(v["V25"]) == bat(v["Vall"]) == bat(st["R20"]) and len({x.label for x in v.values()}) == 1
       and v["V0"].fam.corr_a == 0.0)
    ok("the designs of the summary match the streams (labels, number of batches)",
       all(S.design(a, s).labels == st[a].info["labels"] and S.design(a, s).T == st[a].info["n_batches"] for a in S.ARMS))
    ok("runs and njobs: 6 arms x 3 panels x 10 splits x 6 versions = 1,080 for the study; ids 500-529",
       S.njobs() == 1080 and len(S.runs()) == 1080 and sorted({k for _, _, k, _ in S.runs()}) == list(range(500, 530))
       and S.njobs((1190,), (950,)) == 36)


# ------------------------------------------------------------------------------------------------ isolation
def t_isolation():
    p = panels("zero")
    d = frame_of(p)
    x = d.copy()
    m = (x["panel_id"] == "DEV1191").to_numpy()
    x.loc[m, "NetRevenue"] = x.loc[m, "NetRevenue"] + 5000.0
    x = x.sample(frac=1.0, random_state=11)
    q = write_dev(x, TD / "iso" / "panels.csv")
    s0, s1 = SEEDS_A[0], SEEDS_A[1]
    for a in ("R20", "E4", "P20"):
        u, w = stream(a, s0, 950, p, "Vall"), stream(a, s0, 950, q, "Vall")
        ok(f"{a}: another panel's responses changed and the file's rows shuffled: this panel's batches, rows and correction "
           "unchanged (the file's sha256 differs)", bat(u) == bat(w) and u.info["emu_corr"]["a"] == w.info["emu_corr"]["a"]
           and u.info["emu_corr"]["b"] == w.info["emu_corr"]["b"] and u.info["v512"]["rows"] == w.info["v512"]["rows"]
           and u.info["v512"]["panels"]["sha256"] != w.info["v512"]["panels"]["sha256"])
    ok("... and the residuals of the panel equal; those of the changed panel differ",
       np.array_equal(R.panel_residuals(str(p), s0), R.panel_residuals(str(q), s0))
       and not np.array_equal(R.panel_residuals(str(p), s1), R.panel_residuals(str(q), s1)))
    u, w = stream("R20", s1, 950, p, "Vall"), stream("R20", s1, 950, q, "Vall")
    ok("the changed panel's stream: other responses, the same rows", bat(u) != bat(w) and u.info["v512"]["rows"] == w.info["v512"]["rows"])
    P = PV.load(p)
    X, TH, TH_s, Y = R.panel_arrays(P, s0)
    f = P.frame(s0)
    ok("panel arrays: row id i = the i-th row of the panel sorted by level then t; 200 per level",
       np.array_equal(TH, f["CustomerLbd_min"].to_numpy(float)) and all((TH[200 * l:200 * l + 200] == L).all() for l, L in enumerate(S.LEVELS))
       and (np.diff(f["t"].to_numpy())[np.diff(TH) == 0] > 0).all())


# ------------------------------------------------------------------------------------------------ the correction
def t_correction():
    pz, pi = panels("zero"), panels("inj", SEEDS_B, A_INJ)
    emu = R.emulator()
    P = PV.load(pi)
    s, K = SEEDS_B[0], 950
    f = P.frame(s)
    X = emu.x_s(f[list(PV.X_COLS)].to_numpy(float))
    TH = f["CustomerLbd_min"].to_numpy(float)
    Y = emu.y_s(f["NetRevenue"].to_numpy(float))
    hand = np.array([Y[i] - emu.y_sim(X[i:i + 1], emu.theta_s([TH[i]]))[0, 0] for i in range(len(Y))])
    res = R.panel_residuals(P, s)
    ok("panel residuals (real) = y_s - y_sim(x, theta*) row by row (to 1e-6: the emulator's single precision, one row against "
       "all rows at a level)", np.allclose(hand, res, atol=1e-6, rtol=0), f"max {np.abs(hand - res).max():.1e}")
    g = S.geometry(s, K)
    for v in ("V15", "V25", "Vall"):
        a, rec = R.emu_corr_v512(v, P, s, K, "real")
        rows = sorted(r for L in S.FIT[v] for r in g[L][0])
        hand = T57.est_hand([float(res[r]) for r in rows], [float(TH[r]) for r in rows])
        ok(f"{v}: the record's estimate = v5.7's estimator by loops on the residuals of the calibration rows; "
           "summarize_v57.estimate with the panel's residuals agrees",
           rec["rows"] == rows and T57.same_est(rec, hand, 1e-9) and T57.same_est(S57.estimate(rows, "real", K, res=res), hand, 1e-9)
           and a == rec["a"], f"a {rec['a']:+.4f} b {rec['b']:+.4f} tau {rec['tau']:.4f}")
    det, emu_a, zero = [], [], []
    for sb in SEEDS_B:
        for v in ("V15", "V20", "V25", "V30", "Vall"):
            det.append(R.emu_corr_v512(v, P, sb, 951, "real")[1])
            emu_a.append(R.emu_corr_v512(v, P, sb, 951, "emu")[1])
    for sa in SEEDS_A:
        for v in ("V15", "Vall"):
            zero.append(R.emu_corr_v512(v, PV.load(pz), sa, 951, "real")[1])
    ok(f"injected A = {A_INJ}: detected (a > 0) under real responses in every panel and version",
       all(r["a"] > 0 for r in det), " ".join(f"{r['a']:+.3f}" for r in det))
    ok("... not under synthetic responses (|b| within 3.5 tau in every panel and version: noise)",
       all(abs(r["b"]) <= 3.5 * r["tau"] for r in emu_a), " ".join(f"{r['b']:+.3f}/{r['tau']:.3f}" for r in emu_a))
    ok("zero discrepancy: |b| within 3.5 tau under real responses", all(abs(r["b"]) <= 3.5 * r["tau"] for r in zero),
       " ".join(f"{r['b']:+.3f}/{r['tau']:.3f}" for r in zero))
    a0, r0 = R.emu_corr_v512("V0", P, s, 951, "real")
    ok("V0: no rows, a = 0, b and tau none", a0 == 0.0 and r0["rows"] == [] and r0["b"] is None and r0["N"] == 0)


# ------------------------------------------------------------------------------------------------ command line
def t_cli():
    p = str(panels("zero"))
    base = (f"--real plant1-replay --real_batch 20 --response real --seeds 1190 --split_id 950 {SET.replace('1024', '64')} "
            f"--tuned {TUNED} {RULES}")
    run = lambda extra: (lambda: D.main((base + " " + extra).split() + ["--json", str(TD / "cli.json")]))
    for extra, words in (("--panels " + p, ("--panels is for --row_split v512 only",)),
                         ("--row_split v55 --panels " + p, ("--panels is for --row_split v512 only",)),
                         ("--row_split v512", ("needs --panels CSV",)),
                         ("--row_split v512 --panels " + p + " --emu_corr V25", ("v5.12 uses v5.7's estimator",)),
                         ("--row_split v512 --panels " + p + " --emu_intercept", ("keeps the intercept off",)),
                         ("--row_split v512 --panels " + PV.DELIVERED + " --emu_corr V25 --emu_corr_form v57", ("is not here",)),
                         ("--row_split v512 --panels " + str(TD / "nothing.csv"), ("is not here",))):
        ok(f"dim_screen {extra.replace(str(TD), 'TMP')}: refused", refused(run(extra), *words))
    for seed, K, words in ((1090, 950, "is not a panel of"), (1190, 515, "may not use the study"), (1290, 950, "is not a panel of")):
        ok(f"development panels, seed {seed}, K {K}: refused", refused(
            lambda: D.main(base.replace("--seeds 1190", f"--seeds {seed}").replace("--split_id 950", f"--split_id {K}").split()
                           + ["--row_split", "v512", "--panels", p, "--json", str(TD / "cli.json")]), words))
    ok("plant0 has no v5.12 rows", refused(lambda: D.main(base.replace("plant1-replay", "plant0").split()
                                                         + ["--row_split", "v512", "--panels", p]), "--row_split v512 is for"))


# ------------------------------------------------------------------------------------------------ the launcher
def expected(n: str, a: str, s: int, k: int, v: str, panels_: str, out: str) -> str:
    return (f"-m calib.recall.dim_screen {ARM[a]} --row_split v512 --panels {panels_} --split_id {k} --seeds {s} --emu_corr {v} "
            f"--emu_corr_form v57 {SET} --tuned {TUNED} {RULES} --json {out}/{n}.json")


def t_launcher():
    if not LAUNCHER.is_file():
        print("SKIP  the launcher figs/recall/logs/s12_v512_run.sh is not here (figs/ is not in the repository)")
        return
    text = LAUNCHER.read_text(encoding="utf-8")
    ok("defaults: 4 workers, the study's seeds, arms and versions, the delivered file, the study folder",
       "WORKERS=${BRPC_V512_WORKERS:-4}" in text and "SEEDS=${BRPC_V512_SEEDS:-1090 1091 1092}" in text
       and "ARMS=${BRPC_V512_ARMS:-R4 R20 P4 P20 E4 E20}" in text and "VERSIONS=${BRPC_V512_VERSIONS:-V0 V15 V20 V25 V30 Vall}" in text
       and f"DELIVERED={PV.DELIVERED}" in text and f"STUDY={S.DIR}" in text)
    r = subprocess.run(["/bin/bash", str(LAUNCHER), "--count"], capture_output=True, text=True)
    ok("--count: 1080 jobs = 6 arms x 30 (panel, split) pairs (3 panels) x 6 versions, without the data",
       r.returncode == 0 and "1080 jobs = 6 arms x 30 (panel, split) pairs (3 panels) x 6 versions" in r.stdout, r.stdout.strip())
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        out, log = root / S.DIR, root / "figs/recall/logs/s12_v512_run.log"
        deliv = root / PV.DELIVERED

        def nothing(env, *words):
            r = go(**env)
            return (r.returncode == 1 and all(w in r.stderr for w in words) and "Nothing started" in r.stderr
                    and not out.exists() and not (log.exists() and "START" in log.read_text()))
        ok("the study without the delivered file: refused, nothing started", nothing({}, "are not here", "freeze"))
        deliv.parent.mkdir(parents=True)
        deliv.write_text("placeholder\n")
        ok("the delivered file without its manifest: refused, nothing started", nothing({}, "are not here"))
        dev = root / "dev"
        dv = dict(BRPC_V512_SEEDS="1190", BRPC_V512_IDS="950 951", BRPC_V512_OUT=str(dev), BRPC_V512_PANELS=str(root / "d.csv"))
        for keys in [c for i in (1, 2, 3) for c in itertools.combinations(dv, i)]:
            ok(f"development overrides incomplete ({' '.join(keys)} only): refused, nothing started",
               nothing({k: dv[k] for k in keys}, "together"))
        for env, w in ((dict(dv, BRPC_V512_SEEDS="1090"), "may not use the study seeds"),
                       (dict(dv, BRPC_V512_SEEDS="1190 01091"), "may not use the study seeds"),
                       (dict(dv, BRPC_V512_IDS="950 529"), "may not use the study split ids 500-529"),
                       (dict(dv, BRPC_V512_IDS="0500"), "may not use the study split ids 500-529"),
                       (dict(dv, BRPC_V512_OUT=S.DIR + "/dev"), "may not write to the study folder"),
                       (dict(dv, BRPC_V512_OUT="./figs/recall/s12//v5.12"), "may not write to the study folder"),
                       (dict(dv, BRPC_V512_OUT="data/plantsim_v512/dev"), "may not write to the delivered folder"),
                       (dict(dv, BRPC_V512_OUT="./data//plantsim_v512"), "may not write to the delivered folder"),
                       (dict(dv, BRPC_V512_PANELS=PV.DELIVERED), "may not read the delivered panels"),
                       (dict(dv, BRPC_V512_PANELS="data/plantsim_v512/other.csv"), "may not read the delivered panels"),
                       (dict(dv, BRPC_V512_SEEDS="11x0"), "is not a number"),
                       (dict(BRPC_V512_ARMS="R4 X9"), "no arm X9"), (dict(BRPC_V512_VERSIONS="V0 V35"), "no version V35"),
                       (dict(BRPC_V512_WORKERS="0"), "not a positive number")):
            if "WORKERS" in str(env):
                PV.manifest_path(deliv).write_text("{}\n")
            ok(f"{' '.join(f'{k}={v}' for k, v in env.items() if v != dv.get(k))}: refused, nothing started",
               nothing(env, w))
        PV.manifest_path(deliv).write_text("{}\n")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        (root / "calib").mkdir()
        (root / "calib/x.py").write_text("x = 1\n")
        ok("the study from a tree with a changed or new file under calib: refused, nothing started",
           nothing({}, "only from committed code: 1 changed or new files under calib"))
        shutil.rmtree(root / "calib")
        t0 = time.time()
        rc = go(BRPC_V512_WORKERS="4").returncode
        got = {p.stem: p.read_text().strip() for p in out.glob("*.json")}
        L = log.read_text()
        names = S.runs()
        ok(f"the study (stand-in verification): the 1,080 runs of the specification, exit code 0 ({time.time() - t0:.0f} s)",
           rc == 0 and set(got) == set(names.values()) and len(got) == 1080 and "runs 1080 " in L and "workers 4" in L
           and "ALLDONE" in L and "DEVELOPMENT" not in L and f"panels {PV.DELIVERED} sha256 " in L)
        bad = [n for (a, s, k, v), n in names.items() if got[n] != expected(n, a, s, k, v, PV.DELIVERED, S.DIR)]
        ok("... each with its arm, seed, split id K = 500 + 10 (seed - 1090) + j, version, the delivered panels, the W = 0.25 "
           "tuned file, the rules and v5.3's settings", not bad, " ".join(bad[:3]))
        keep = (out / "R4_s1090_k500_V0.json").stat().st_mtime_ns
        rc = go(fail="P20_s1091_k512_V25.json").returncode
        ok("rerun: finished runs skipped", rc == 0 and (out / "R4_s1090_k500_V0.json").stat().st_mtime_ns == keep
           and log.read_text().count("START") == 2)
        dv["BRPC_V512_PANELS"] = str(panels("zero"))
        rc = go(**dict(dv, BRPC_V512_ARMS="R4 E20")).returncode
        got = {p.stem: p.read_text().strip() for p in dev.glob("*.json")}
        want = {n: k for k, n in S.runs((1190,), (950, 951)).items() if k[0] in ("R4", "E20")}
        ok("a development set: its runs (24), its log in its folder, marked DEVELOPMENT", rc == 0 and set(got) == set(want)
           and all(got[n] == expected(n, *k, dv["BRPC_V512_PANELS"], str(dev)) for n, k in want.items())
           and "DEVELOPMENT seeds 1190 ids 950 951" in (dev / "s12_v512_run.log").read_text())
    with tempfile.TemporaryDirectory() as td:     # the real verification (the stand-in passes python -c to this python)
        root = Path(td)
        go = T3.sandbox(root, LAUNCHER)
        py = root / ".venv/Scripts/python"
        py.write_text(f'#!/bin/bash\nif [ "$1" = -c ]; then PYTHONPATH="{D.ROOT}" exec "{sys.executable}" "$@"; fi\n'
                      'for a in "$@"; do f=$a; done\necho "$*" > "$f"\n', encoding="utf-8")
        src = panels("zero")
        for nm, change in (("good", None), ("changed", 1)):
            q = root / nm / "panels.csv"
            q.parent.mkdir()
            shutil.copy(src, q)
            shutil.copy(PV.manifest_path(src), PV.manifest_path(q))
            if change:
                q.write_bytes(q.read_bytes()[:-3] + b"9\n" if q.read_bytes()[-3:-2] != b"9" else q.read_bytes()[:-3] + b"8\n")
            env = dict(BRPC_V512_SEEDS="1190", BRPC_V512_IDS="950", BRPC_V512_OUT=str(root / f"out_{nm}"),
                       BRPC_V512_PANELS=str(q), BRPC_V512_ARMS="R4")
            r = go(**env)
            if change:
                ok("real verification: a development file changed after its manifest is refused, nothing started",
                   r.returncode == 1 and "is not the file of its manifest" in r.stderr and "Nothing started" in r.stderr
                   and not (root / f"out_{nm}").exists())
            else:
                ok("real verification: a verified development file goes ahead (6 runs)",
                   r.returncode == 0 and len(list((root / f"out_{nm}").glob("*.json"))) == 6, r.stderr[-300:])


# ------------------------------------------------------------------------------------------------ the decision by hand
def t_verdict():
    KR = lambda met: dict(met=met, failed=[] if met else ["K3"])
    VR = lambda met: dict(met=met, failed=[] if met else ["1 P20"])
    I3 = lambda met: dict(met=met)
    tt = {(k, v, i): S.decide(KR(k), VR(v), I3(i)) for k, v, i in itertools.product((True, False), repeat=3)}
    ok("decide: pass iff K1-K7 and readings 1-4 hold; broad claim iff pass and reading 3 without 30 min",
       all(x["passed"] == (k and v) and x["broad"] == (k and v and i) and x["verdict"] == (S.PASS if k and v else S.FAIL)
           and x["broad_statement"] == (S.BROAD if k and v and i else S.NARROW) for (k, v, i), x in tt.items())
       and tt[False, False, True]["failed"] == ["K3", "1 P20"])
    K = S._rename({"K1": dict(conditions=[dict(name="B3 coverage, corrected")]), "K4": dict(conditions=[dict(name="B4 and B6 x")])})
    ok("K names: B3 -> R20 (B3), B4 -> E20 (B4), B6 -> E4 (B6)", K["K1"]["conditions"][0]["name"] == "R20 (B3) coverage, corrected"
       and K["K4"]["conditions"][0]["name"] == "E20 (B4) and E4 (B6) x")
    ok("arms of the readings: reading 1 over R4 R20 P4 P20 (the monotone P20 included), 2 and 4 over R4 R20, 3 over R4 + P4",
       S58.REAL == ("R4", "R20", "P4", "P20") and S58.REPLAY == ("R4", "R20") and S58.FOUR == ("R4", "P4")
       and S.K_ARMS == {"B3": "R20", "B4": "E20", "B5": "R4", "B6": "E4", "B7": "P4"})
    base = dict(K={k: dict(met=True, conditions=[dict(value=0.0, limit=0.0)]) for k in ("K1", "K2", "K3")}, met=True, failed=[])
    for margin, near in ((5e-7, True), (-7.5e-7, True), (1e-6, False), (-2e-6, False)):
        KR = json.loads(json.dumps(base))
        KR["K"]["K2"]["conditions"][0].update(value=0.1 + margin, limit=0.1)
        KR["K"]["K2"]["met"] = margin <= 0
        KR["met"], KR["failed"] = KR["K"]["K2"]["met"], [] if margin <= 0 else ["K2"]
        x = S.k2_precision(KR, dict(met=True, failed=[]), dict(met=True))
        ok(f"K2 precision: margin {margin:+.1e} -> borderline {near}; the verdict with K2 the other way "
           f"{'fail' if margin <= 0 else 'pass'}", x["borderline"] == near and (x["flag"] is not None) == near
           and x["verdict_if_flipped"] == (S.FAIL if margin <= 0 else S.PASS))
    for nm in ("inj", "zero"):
        d, _, seed, J, _ = small_set(nm)
        H = hand(d, (seed,), (950,))
        got = [(c["name"], c["value"], c["limit"], c["met"]) for x in J["K"]["K"].values() for c in x["conditions"]]
        rd = [(f"{c['reading']} {c['setting']}", c["value"], c["limit"], c["met"]) for c in J["readings"]["conditions"]
              + J["interior3"]["conditions"]]
        bad = [f"{g[0]}: {g[1]:.9f} / {g[2]:.9f} {g[3]} by hand {h[1]:.9f} / {h[2]:.9f} {h[3]}"
               for g, h in zip(got + rd, H["K"] + H["readings"])
               if not (math.isclose(g[1], h[1], abs_tol=1e-9) and math.isclose(g[2], h[2], abs_tol=1e-9) and g[3] == h[3])]
        ok(f"{nm}: K1-K7 and readings 1-4 (and reading 3 without 30 min) recomputed by hand from the JSONs: every value, limit "
           f"and met of the summary ({len(got)} + {len(rd)} conditions); the decision the same "
           f"({'pass' if H['passed'] else 'fail'})", not bad and len(got) == len(H["K"]) and len(rd) == len(H["readings"])
           and J["decision"]["passed"] == H["passed"] and sorted(J["K"]["failed"]) == H["k_failed"]
           and J["interior3"]["met"] == H["interior3"], "; ".join(bad[:3]))
        ok(f"{nm}: interaction (every arm and visit) and the veto's absolute first-visit excess recomputed by hand",
           all(not math.isfinite(H["interaction"][a, v])
               or math.isclose(J["interaction"][a][v]["interaction"]["mean"], H["interaction"][a, v], abs_tol=1e-9)
               for a in S.ARMS for v in ("first", "rev", "all"))
           and all(math.isclose(J["excess"][a]["veto"][w]["excess"], H["excess"][a, w], abs_tol=1e-9)
                   for a in S.ARMS for w in ("base", "cor")))


# ------------------------------------------------------------------------------------------------ the decision by hand
HAND_LEV = (5, 10, 15, 20, 25, 30)
HAND_HELD = {5: "Vall", 10: "Vall", 15: "V15", 20: "V20", 25: "V25", 30: "V30"}   # the corrected assembly; baseline: V0


def hand_run(d: Path, a: str, s: int, k: int, v: str) -> dict:
    """One record read without the summaries: queries (n, revisit, level), early errors of flat, fixed = original, W 0.02 and
    the veto (original where it fires and lam of mix:log:0 > 1/3, else flat), coverage and PIT of flat, fixed and veto."""
    r = json.loads((d / f"{a}_s{s}_k{k:03d}_{v}.json").read_text(encoding="utf-8"))
    q, res, cal = r["queries"], r["borrow"]["res"]["floor|none"], r["borrow"]["calib"]["res"]["floor|none"]
    lab = np.array(HAND_LEV)[np.array(r["real_info"]["labels"], int)]
    use = np.array(res["original"]["fired"], bool) & (np.array(res["mix:log:0"]["lam"], float) > 1.0 / 3.0)
    o = dict(n=np.array(q["n"], int), rev=np.array(q["visit"]) == "rev", lev=lab[np.array(q["seg"], int)])
    fl, fx, w2 = (np.array(res[c]["mae"], float) for c in ("flat", "original", "wflat:0.02"))
    o["err"] = dict(flat=fl, fixed=fx, w02=w2, veto=np.where(use, fx, fl))
    for m in ("cov", "pit"):
        f0, f1 = np.array(cal["flat"][m], float), np.array(cal["original"][m], float)
        o[m] = dict(flat=f0, fixed=f1, veto=np.where(use, f1, f0))
    return o


def hand_assemble(d: Path, a: str, s: int, k: int, plan: dict) -> dict:
    rs = {v: hand_run(d, a, s, k, v) for v in set(plan.values())}
    b = next(iter(rs.values()))
    o = dict(n=b["n"], rev=b["rev"], lev=b["lev"])
    for g in ("err", "cov", "pit"):
        o[g] = {}
        for c in b[g]:
            x = np.full(len(b["n"]), np.nan)
            for L, v in plan.items():
                m = b["lev"] == L
                x[m] = rs[v][g][c][m]
            o[g][c] = x
    return o


def hand(d: Path, seeds, Ks) -> dict:
    """The conditions of K1-K7 (docs/notes/v55_spec.md; arms B3 = R20, B4 = E20, B5 = R4, B6 = E4, B7 = P4), of readings 1-4
    and of reading 3 without 30 min (docs/notes/v58_spec.md) in the summary's order, as (name, value, limit, met), from the
    JSONs alone: per run, then the mean over a seed's splits, then over the seeds; ratios of those means."""
    arms = ("R4", "R20", "P4", "P20", "E4", "E20")
    COR = {a: {(s, k): hand_assemble(d, a, s, k, HAND_HELD) for s in seeds for k in Ks} for a in arms}
    BAS = {a: {(s, k): hand_assemble(d, a, s, k, {L: "V0" for L in HAND_LEV}) for s in seeds for k in Ks} for a in arms}

    def per_seed(X, f):
        return {s: float(np.nanmean([f(q) for (z, _), q in X.items() if z == s])) for s in seeds}

    def A(X, f):
        return float(np.mean(list(per_seed(X, f).values())))

    def mae(c, vis="all", lev=None, no30=False):
        def f(q):
            m = q["n"] <= 3
            m = m & (~q["rev"] if vis == "first" else q["rev"] if vis == "rev" else True)
            m = m & (True if lev is None else q["lev"] == lev) & ((q["lev"] != 30) if no30 else True)
            return float(q["err"][c][m].mean()) if m.any() else float("nan")
        return f

    def cal(g, c, lev=None):
        def f(q):
            m = (q["lev"] != 30) if lev is None else (q["lev"] == lev)
            return float(q[g][c][m].mean()) if m.any() else float("nan")
        return f
    le = lambda v, lim: v <= lim + 1e-9
    ge = lambda v, lim: v >= lim - 1e-9
    gain = lambda X, c: A(X, lambda q: mae("flat", "rev")(q) - mae(c, "rev")(q))
    ratio = lambda X, c, **kw: A(X, mae(c, "first", **kw)) / A(X, mae("flat", "first", **kw))
    K = []
    v = A(COR["R20"], cal("cov", "veto"))
    K.append(("K1", v, 0.90, ge(v, 0.90)))
    v, lim = abs(A(COR["R20"], cal("pit", "veto")) - 0.5), 0.5 * abs(A(BAS["R20"], cal("pit", "veto")) - 0.5)
    K.append(("K2", v, lim, le(v, lim)))
    v = 1.0 - A(COR["R20"], mae("veto")) / A(BAS["R20"], mae("veto"))
    K.append(("K3", v, 0.10, ge(v, 0.10)))
    for a in ("E20", "E4"):
        v = A(COR[a], cal("cov", "veto"))
        K.append(("K4", v, 0.93, ge(v, 0.93)))
        v = A(COR[a], mae("veto")) - A(BAS[a], mae("veto"))
        K.append(("K4", v, 0.02, le(v, 0.02)))
    for a, lim in (("R4", 0.078), ("R20", 0.0)):
        v = gain(COR[a], "veto")
        K.append(("K5", v, lim, ge(v, lim)))
    for a in ("R20", "R4", "P4"):
        v = ratio(COR[a], "veto") - ratio(BAS[a], "veto")
        K.append(("K6", v, 0.02, le(v, 0.02)))
    for a in ("R20", "R4"):
        for L in HAND_LEV:
            v = A(COR[a], mae("veto", lev=L)) - A(BAS[a], mae("veto", lev=L))
            K.append(("K7", v, 0.02, le(v, 0.02)))
        for L in HAND_LEV[:-1]:
            v = A(COR[a], cal("cov", "veto", L)) - A(BAS[a], cal("cov", "veto", L))
            K.append(("K7", v, -0.05, ge(v, -0.05)))
    RD = []
    for a in ("R4", "R20", "P4", "P20"):
        v = ratio(COR[a], "veto")
        RD.append((f"1 {a}", v, 1.02, le(v, 1.02)))
    for a in ("R4", "R20"):
        v, lim = gain(COR[a], "veto"), 2.0 / 3.0 * max(0.0, gain(COR[a], "w02"))
        RD.append((f"2 {a}", v, lim, ge(v, lim)))
    three = []
    for kw in ({}, dict(no30=True)):
        v = float(np.mean([ratio(COR[a], "veto", **kw) for a in ("R4", "P4")]))
        lim = float(np.mean([ratio(COR[a], "fixed", **kw) for a in ("R4", "P4")])) - 0.01
        sr = lambda c: {s: np.mean([per_seed(COR[a], mae(c, "first", **kw))[s] / per_seed(COR[a], mae("flat", "first", **kw))[s]
                                    for a in ("R4", "P4")]) for s in seeds}
        lv, lf = sr("veto"), sr("fixed")
        low = float(sum(lv[s] < lf[s] - 1e-9 for s in seeds))
        three.append([("3 R4 + P4" if not kw else "3 (theta* < 30) R4 + P4", v, lim, le(v, lim)),
                      ("3 R4 + P4" if not kw else "3 (theta* < 30) R4 + P4", low, 2.0, low >= 2)])
    RD += three[0]
    for a in ("R4", "R20"):
        v, lim = A(COR[a], cal("cov", "veto")), A(COR[a], cal("cov", "fixed")) - 0.02
        RD.append((f"4 {a}", v, lim, ge(v, lim)))
    RD += three[1]
    kmet = all(x[3] for x in K)
    rmet = all(x[3] for x in RD[:-2])
    inter = {(a, vis): float(np.mean([np.mean([(mae("veto", vis)(COR[a][s, k]) - mae("fixed", vis)(COR[a][s, k]))
                                               - (mae("veto", vis)(BAS[a][s, k]) - mae("fixed", vis)(BAS[a][s, k]))
                                               for k in Ks]) for s in seeds])) for a in arms for vis in ("first", "rev", "all")}
    exc = {(a, w): A(X[a], mae("veto", "first")) - A(X[a], mae("flat", "first")) for a in arms for w, X in (("base", BAS),
                                                                                                          ("cor", COR))}
    return dict(K=K, readings=RD, passed=kmet and rmet, k_failed=sorted({x[0] for x in K if not x[3]}),
                interior3=all(x[3] for x in RD[-2:]), interaction=inter, excess=exc)


# ------------------------------------------------------------------------------------------------ end to end
def small_runs(csv: Path, out: Path, seed: int, K: int) -> float:
    t0 = time.time()
    out.mkdir(parents=True)
    for a in S.ARMS:
        for v in S.VERSIONS:
            n = f"{a}_s{seed}_k{K:03d}_{v}"
            args = (f"{ARM[a]} --row_split v512 --panels {csv} --split_id {K} --seeds {seed} --emu_corr {v} --emu_corr_form v57 "
                    f"{SET.replace('1024', '64')} --tuned {TUNED} {RULES} --json {out}/{n}.json")
            with redirect_stdout(io.StringIO()):
                D.main(args.split())
    return time.time() - t0


def summ(d: Path, csv: Path, seed: int, K: int, out: Path = None) -> dict:
    with redirect_stdout(io.StringIO()):
        S.main(["--dir", str(d), "--seeds", str(seed), "--ids", str(K), "--panels", str(csv), "--particles", "64"]
               + (["--out", str(out)] if out else []))
    return json.loads(((out or d) / "summary.json").read_text())


_SETS: dict = {}


def small_set(nm: str) -> tuple:
    """(runs folder, panels, seed, summary.json, seconds) of the 36 small runs (64 particles, K 950) of the injected (inj: seeds
    1290-1292, A = 0.05) or zero (seeds 1190-1192) development panels, made once."""
    if nm not in _SETS:
        csv, seed = (panels("inj", SEEDS_B, A_INJ), SEEDS_B[0]) if nm == "inj" else (panels("zero"), SEEDS_A[0])
        d = TD / f"runs_{nm}"
        sec = small_runs(csv, d, seed, 950)
        _SETS[nm] = (d, csv, seed, summ(d, csv, seed, 950), sec)
    return _SETS[nm]


def t_summary():
    res = {}
    for nm in ("inj", "zero"):
        d, csv, seed, J, sec = small_set(nm)
        res[nm] = (d, csv, seed, J)
        DC = J["decision"]
        conj = J["K"]["met"] and J["readings"]["met"]
        ok(f"{nm}: 36 runs ({sec:.0f} s) read and checked; the decision = the conjunction of K1-K7 and readings 1-4 "
           f"({'pass' if DC['passed'] else 'fail: ' + ', '.join(DC['failed'])})",
           DC["passed"] == conj and J["K"]["met"] == all(x["met"] for x in J["K"]["K"].values())
           and J["readings"]["met"] == all(c["met"] for c in J["readings"]["conditions"]) and DC["broad"] == (conj and J["interior3"]["met"])
           and J["development"].startswith("DEVELOPMENT SET") and J["runs"] == 36
           and DC["verdict"] == (S.PASS_DEV if DC["passed"] else S.FAIL_DEV) and DC["broad"] is False)
        md = (d / "tables.md").read_text()
        ok(f"{nm}: development wording (no confirmation, no claim) and its own resolution (1 panel, 1 split)",
           md.startswith("# v5.12 development check") and "confirmed on the three" not in md and "the ten splits" not in md
           and "1 independent panel (exact sign-flip p >= 1); the 1 split per panel" in md
           and "36 runs = 6 arms x 1 (panel, split) pairs (1 panels x 1 splits) x 6 versions" in md)
        st = J["estimates"]
        ok(f"{nm}: a per version in the tables (real and synthetic responses); V0 a = 0",
           set(st) == {"real", "emu"} and st["real"]["stats"]["V0"]["mean"] == 0.0)
    sr, se = res["inj"][3]["estimates"]["real"]["stats"], res["inj"][3]["estimates"]["emu"]["stats"]
    ok("injected panels: the correction is detected in the summary (a > 0 in every real run and version), not under synthetic "
       "responses", all(sr[v]["min"] > 0 and sr[v]["zero"] == 0 for v in ("V15", "V20", "V25", "V30", "Vall"))
       and all(abs(se[v]["mean"]) < sr[v]["mean"] for v in ("V15", "Vall")),
       " ".join(f"{v} {sr[v]['mean']:+.3f}/{se[v]['mean']:+.3f}" for v in ("V15", "V25", "Vall")))
    J = res["inj"][3]
    x = J["interaction"]["R4"]["first"]
    c = x["cells"]
    ok("interaction (one panel, one split): = (cor veto - cor fixed) - (base veto - base fixed) of the cell means",
       math.isclose(x["interaction"]["mean"], (c["cor veto"] - c[f"cor {S.FIXED}"]) - (c["base veto"] - c[f"base {S.FIXED}"]),
                    abs_tol=1e-9))
    e = J["excess"]["R20"][S.VETO]
    ok("excess: corrected - baseline change = the difference of the two excesses (one run)",
       math.isclose(e["change"]["mean"], e["cor"]["excess"] - e["base"]["excess"], abs_tol=1e-9)
       and math.isclose(e["cor"]["excess"], e["cor"]["first"] - e["cor"]["flat"], abs_tol=1e-12))
    lw = J["levelwise"]["R4"]["veto"]
    ok("levelwise calibration at 5-25 min, baseline and corrected; 5 and 10 min the same version (V0 / Vall)",
       list(lw["levels"]) == ["5", "10", "15", "20", "25"] and lw["levels"]["5"]["base"]["n"] > 0)
    d, csv, seed, _ = res["inj"]
    run = d / f"R20_s{seed}_k950_V25.json"
    keep = run.read_text()
    for edit, words in ((lambda r: r["real_info"]["emu_corr"].update(a=r["real_info"]["emu_corr"]["a"] + 1e-6), "a "),
                        (lambda r: r["real_info"]["emu_corr"]["rows"].reverse(), "correction rows"),
                        (lambda r: r["real_info"]["v512"]["rows"].reverse(), "row ids of the batches"),
                        (lambda r: r["real_info"]["v512"]["panels"].update(sha256="0" * 64), "panel sha256"),
                        (lambda r: r["real_info"]["v512"].update(cal_block=3), "cal_block"),
                        (lambda r: r.update(M=1024), "M "),
                        (flip_cov, "coverage flags not those of the saved 95% interval"),
                        (lambda r: r["real_info"].update(prior_min=[1.0, 35.0]), "prior "),
                        (lambda r: r["real_info"].update(sigma_floor=0.05), "noise ")):
        rec = json.loads(keep)
        edit(rec)
        run.write_text(json.dumps(rec))
        ok(f"a changed record ({words.strip()}) stops the summary, naming the run",
           refused(lambda: summ(d, csv, seed, 950, TD / "sx"), f"R20_s{seed}_k950_V25.json is not that run", words))
    run.unlink()
    ok("a missing run stops the summary", refused(lambda: summ(d, csv, seed, 950, TD / "sx"), "1 of 36 runs missing"))
    run.write_text(keep)
    other = res["zero"][1]
    ok("runs read against other panels: stopped", refused(lambda: summ(d, other, seed, 950, TD / "sx"), "is not a panel of"))
    ok("the summary: a development set may not use the study's seeds or ids; the study reads only the delivered file",
       refused(lambda: S.main(["--dir", str(d), "--seeds", "1090", "--ids", "950", "--panels", str(csv)]), "study's seeds")
       and refused(lambda: S.main(["--dir", str(d), "--seeds", str(seed), "--ids", "505", "--panels", str(csv)]), "study's seeds")
       and refused(lambda: S.main(["--dir", str(d), "--panels", str(csv)]), "the study reads the delivered panels")
       and refused(lambda: S.main(["--dir", str(d), "--seeds", str(seed)]), "go together")
       and (PV.resolve(PV.DELIVERED).exists() or refused(lambda: S.main(["--dir", str(d)]), "is not here")))
    lnk = TD / "lnk"
    lnk.symlink_to(D.ROOT / "figs/recall")
    dv = ["--seeds", str(seed), "--ids", "950", "--panels", str(csv)]
    there = [(D.ROOT / x).exists() for x in ("figs/recall/s12", "data")]
    for w, f, words in (("--out", S.DIR, S.DIR), ("--out", S.DIR + "/x", S.DIR), ("--out", "FIGS/Recall/S12/V5.12/x", S.DIR),
                        ("--out", str(lnk / "s12/v5.12/y"), S.DIR), ("--dir", "data/plantsim_v512", "data/plantsim_v512"),
                        ("--out", "./data//plantsim_v512/../plantsim_v512/z", "data/plantsim_v512")):
        args = (["--dir", str(d), "--out", f] if w == "--out" else ["--dir", f]) + dv
        ok(f"development summary {w} {f.replace(str(TD), 'TMP')}: refused (the study or the delivered folder), nothing written",
           refused(lambda: S.main(args), f"may not read or write {w}", words)
           and [(D.ROOT / x).exists() for x in ("figs/recall/s12", "data")] == there)
    J = res["inj"][3]
    ok("K2 precision reported (v5.7's flag): margin = value - limit, border 7.5e-7, no flag here",
       math.isclose(J["decision"]["k2_precision"]["margin"], J["K"]["K"]["K2"]["conditions"][0]["value"]
                    - J["K"]["K"]["K2"]["conditions"][0]["limit"], abs_tol=1e-15)
       and J["decision"]["k2_precision"]["border"] == 7.5e-7 and J["decision"]["flags"] == []
       and "K2 precision (PITs recorded to six decimals)" in (res["inj"][0] / "tables.md").read_text())


def main(argv=None) -> int:
    """All checks, or the named ones."""
    t0 = time.perf_counter()
    names = list(sys.argv[1:] if argv is None else argv)
    try:
        for fn in (t_loader, t_manifest, t_frozen, t_rows, t_isolation, t_correction, t_cli, t_verdict, t_launcher, t_summary,
                   t_defaults):
            if not names or fn.__name__ in names:
                t1 = time.perf_counter()
                fn()
                print(f"      {fn.__name__} {time.perf_counter() - t1:.0f} s", flush=True)
    finally:
        _TD.cleanup()
    print(f"{'all' if not names else 'the named'} checks passed ({time.perf_counter() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
