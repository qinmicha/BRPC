"""The runner of v5.12's companion, the frozen nine-feature ensembles on the delivered PlantSim panels (docs/notes/v521_companion_spec.md, binding).  Run from the
repository root; the command line and the guards are runner.py's:

    python -m tools.recall_nine.run_companion manifest --out FOLDER (--study | --networks FOLDER OF A DEVELOPMENT RUN OF v5.21 --panels FILE.csv --splits N)
    python -m tools.recall_nine.run_companion jobs PART --out FOLDER
    python -m tools.recall_nine.run_companion run NAME --out FOLDER [--study]
    python -m tools.recall_nine.run_companion precheck
    python -m tools.recall_nine.run_companion ready        at any time: would the study run now, but for the delivery and v5.12's launch?  Reads no result

The parts, in this order:
    filter   <R4 | R20 | P4 | P20>_s<panel's seed>_k<split id>      one stream of a panel under A, B and the twenty ensembles of E, <job>.npz
    report   report                                                 report.json, then report.md (read this one)

--study: folder figs/recall/s21_companion, and nothing to choose.  WHAT IT STARTS FROM (launch; checked at the launch and again by every job; anything else is refused):
    networks   figs/recall/s21/freeze.json, the freeze record of the v5.21 study.  Its digests of the code, of both specifications and of the data have to be those of now,
               and E's hundred network files those it names: this text, the networks and the code were frozen before v5.21 was scored and are the ones that run.  The record and
               E's files have to be in HEAD as they are here (kept), and the guard of the filter jobs has to admit the networks that are read from them
    panels     data/plantsim_v512/panels.csv alone, delivered, verified against v5.12's manifest and with v5.12's code and files as in its tag (calib/recall/panels_v512.py)
    order      v5.12 is frozen and launched first: when the companion's manifest is written, the log of v5.12's launcher has to hold the start of its FULL study (every arm and
               version, 1,080 runs) on this very file with the frozen code.  The line is noted for the report; the jobs compare v5.12's tag, its commit and the file's sha256,
               so the log may go on, be moved or begin anew
Library versions other than at the freeze do not stop it, since a network's digest is that of its file and not of a file written again; the report names them.

Otherwise a DEVELOPMENT run: the ensembles of a development folder of v5.21, a panel file that v5.12's generator wrote, with v5.12's development seeds, split ids from
900.  BLIND BY CONSTRUCTION: networks that have learned A's own curve + noise, responses made by A."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from calib.recall import panels_v512 as PV
from calib.recall import summarize_v512 as S12
from tools.recall_emulator.run_v519 import read_json, sha256
from tools.recall_explore import core as C
from tools.recall_refit import filters as F
from tools.recall_refit import scores as SC
from tools.recall_refit import streams as S

from . import networks as N
from . import run_v521 as V21
from . import runner as R
from . import scores as X
from . import streams as ST
from .networks import NINE, fail

ME = sys.modules[__name__]                               # what runner.py takes as `me`
STUDY, VERSION, SPEC, DIR = "v521_companion", "companion of v5.12", R.SPECS[1], R.FOLDERS[1]
PARTS = ("filter", "report")
MODE0 = False                                            # no mode 0, so no condition on it
SETTINGS = dict(networks=dict(), panels=dict(), splits=dict(type=int))
SPLITS = PV.SPLITS
DEV_PANELS = tuple(range(1190, 1193)) + tuple(range(1290, 1293)) + tuple(range(1390, 1393))          # v5.12's development seeds
DEV_SPLIT_FROM = V21.DEV_SPLIT_FROM
V512_LOG = "figs/recall/logs/s12_v512_run.log"
V512_FULL = (S12.njobs(), set(S12.ARMS), set(S12.VERSIONS))          # v5.12's study: 1,080 runs, all its arms, all its versions
V512_START = re.compile(r"START .+ panels (\S+) sha256 (\S+) runs (\d+) arms (.+) versions (.+) seeds .+ workers \d+ frozen (\S+) (\S+)")


# ------------------------------------------------------------------------------------------------------------ what a launch rests on
def kept() -> list:
    """What git has to hold of v5.21's folder: the freeze record and E's hundred network files."""
    return [f"{V21.DIR}/freeze.json", *(f"{V21.DIR}/{k}.npz" for k, v in V21.networks_of(V21.launch({}, True)[0]).items() if v[0] == NINE)]


def emulators(folder, frozen: dict, corrections=None) -> N.Emulators:
    """What a filter job evaluates: A, B's versions and the ensembles of E, read from the files that the freeze record, restricted to E, names."""
    return N.Emulators(R.load_networks(folder, frozen, (NINE,)), corrections)


def ensembles(folder, real: bool) -> tuple:
    """(the freeze record, its sha256) of v5.21 in this folder, after everything in it but F's files has been compared with what is there now; in the study it and E's files
    have to be in HEAD, and the guard of the filter jobs has to admit the networks (module text)."""
    rec = read_json(Path(folder) / "freeze.json")
    bad = [k for k, v in dict(name="freeze", version=V21.VERSION, development=not real).items() if rec.get(k) != v]
    if bad:
        fail(f"{folder}/freeze.json is not the freeze record of a {'study' if real else 'development run'} of v5.21 ({', '.join(bad)})")
    seeds = V21.launch({} if real else rec["given"], real)[0]
    bad = ["seeds"] * (rec["seeds"] != seeds) + V21.not_frozen(folder, rec, seeds, dict(code=R.code(), specs=R.specs(), data=R.data()), (NINE,))
    if bad:
        fail(f"not as v5.21 froze it: {', '.join(bad[:6])}" + " ..." * (len(bad) > 6))
    if real:
        bad, frozen = R.uncommitted(paths=kept()), N.only(rec, (NINE,))
        if bad:
            fail(f"v5.21's freeze record and E's network files have to be committed as they are here (git add -f {V21.DIR}/freeze.json {V21.DIR}/E_*.npz): " + "; ".join(bad[:4])
                 + " ..." * (len(bad) > 4))
        R.admitted(emulators(folder, frozen), frozen)
    return rec, sha256(Path(folder) / "freeze.json")


def started(panels: str, frozen: dict) -> str:
    """The first line with which v5.12's launcher noted the start of its FULL study on this panel file (sha256) with the frozen code: every arm and every version.  A launch of
    some of them (BRPC_V512_ARMS, BRPC_V512_VERSIONS) is none, nor is a development launch."""
    log = R.ROOT / V512_LOG
    for line in log.read_text(encoding="utf-8").splitlines() if log.is_file() else []:
        v = V512_START.fullmatch(line)
        if v and (v[1], v[2], (int(v[3]), set(v[4].split()), set(v[5].split())), v[6], v[7]) == (PV.DELIVERED, panels, V512_FULL, frozen["tag"], frozen["commit"]):
            return line
    fail(f"v5.12 comes first: {V512_LOG} holds no start of its full study ({V512_FULL[0]} runs, every arm and version) on this panel file with its frozen code")


def launch(given: dict, real: bool) -> tuple:
    """({ensembles, streams (the panels' seeds), splits}, source) (module text)."""
    if real and given:
        fail("the study takes no settings")
    if not real and (not given.get("networks") or not given.get("panels") or not 1 <= int(given.get("splits") or 0) <= SPLITS):
        fail(f"a development run needs --networks, --panels and --splits (1 to {SPLITS} per panel)")
    folder = V21.DIR if real else given["networks"]                 # from the repository root, or absolute
    if real:
        v512 = PV.frozen_check(PV.verify(PV.DELIVERED, "delivered"))          # its tag and commit
    else:
        v512 = {}
        if any(R.M.in_folder(folder, str(R.ROOT / d)) for d in R.FOLDERS):
            fail(f"a development run may not read networks from {folder}")
        PV.verify(given["panels"], "development")
    P = ST.panels(PV.DELIVERED if real else given["panels"])
    streams = sorted(P.seeds)
    if not real and not set(streams) <= set(DEV_PANELS):
        fail(f"development panels have v5.12's development seeds ({', '.join(map(str, DEV_PANELS))}), not {', '.join(map(str, streams))}")
    rec, digest = ensembles(R.ROOT / folder, real)
    splits = [PV.study_ids(s) for s in streams] if real else R.split_ids(DEV_SPLIT_FROM, streams, int(given["splits"]))
    return dict(ensembles=rec["seeds"]["ensembles"], streams=streams, splits=splits), dict(
        panels=dict(file=P.rel, sha256=P.key, kind=P.kind, ids={str(s): P.panel(s) for s in streams}, manifest=sha256(PV.manifest_path(P.path)),
                    generator=P.manifest.get("generator")), v512=v512,
        networks=dict(folder=folder, freeze=digest, commit=rec["commit"], versions=rec["versions"]))


def noted(m: dict) -> dict:
    """v5.12's start, for the report: asked for once, when the manifest is written, and never compared (module text)."""
    return {} if m["development"] else dict(v512=started(m["source"]["panels"]["sha256"], m["source"]["v512"]))


def ready() -> None:
    """Everything of the study's launch but the panels and v5.12's start."""
    R.check_launch(ME, R.ROOT / DIR, True)
    precheck()
    v512, (rec, digest), now = PV.frozen_code(), ensembles(R.ROOT / V21.DIR, True), R.versions()
    other = [f"{k} {v}, now {now.get(k)}" for k, v in rec["versions"].items() if now.get(k) != v]
    print(f"{VERSION}: the code, both specifications, the data files and E's networks are those of the freeze record {digest[:12]} (commit {rec['commit'][:12]}); the record and E's "
          f"{len(kept()) - 1} files are in HEAD, and the filter jobs would admit the networks read from them; v5.12's code is that of its tag {v512['tag']} ({v512['commit'][:12]}); "
          f"library versions: {'; '.join(other) or 'the same'}")


# ------------------------------------------------------------------------------------------------------------ jobs, constants
def jobs(part: str, seeds: dict) -> list:
    return [part] if part != "filter" else [f"{p}_s{s}_k{k}" for p in ("P4", "R4", "P20", "R20") for s, ids in zip(seeds["streams"], seeds["splits"]) for k in ids]


def names_of(seeds: dict) -> list:
    return ["A", *(f"B {v}" for v in S.VERSIONS), *(f"E {v}" for v in seeds["ensembles"])]


def design() -> dict:
    """v5.21's constants, and those of the panels' streams."""
    return dict(V21.design(), corrected=list(S.STREAMS), chunks={k: ST.R.V512_CHUNKS[S.GEOMETRY[k][:2]] for k in S.STREAMS}, screened=ST.R.V55_SCREEN)


def precheck() -> None:
    """v5.21's precheck, and: the code's constants are those of the companion's specification."""
    V21.precheck()
    ids, n = [k for s in PV.STUDY_SEEDS for k in PV.study_ids(s)], len(V21.SEEDS["ensembles"])
    want = dict(panels=[PV.N_PANELS, PV.STUDY_SEEDS[0], PV.STUDY_SEEDS[-1], ids[0], ids[-1], SPLITS, ST.R.V55_SCREEN], E=[n], resolution=[PV.N_PANELS, PV.N_PANELS, 2 * 0.5 ** PV.N_PANELS])
    R.compare(ME, want, R.numbers_in(ME, dict(
        panels=r"the (\w+) delivered, manifest-verified panels, seeds (\d+)-(\d+) \(one panel each\), split ids (\d+)-(\d+), (\w+) per panel: the panels, calibration rows and (\d+)-row screening "
               r"geometry of v5\.12, its P20 included\.",
        E=r"E, the SAME (\w+) ensembles as v5\.21, by digest, scores averaged over the ensembles, never their predictions\.",
        resolution=r"(\w+) panels are (\w+) independent replicates; unanimous improvement gives at best an exact two-sided sign-flip p of (0\.\d+)\.")))
    if MODE0 is not False or "Streams R4, R20, P4, P20, true boundaries. No mode 0." not in R.spec_text(ME) or "v5.21's four readings with their limits, without the mode 0 condition; all required; E against A." not in \
            R.spec_text(ME) or ids != list(range(ids[0], ids[-1] + 1)) or ST.R.V512_CHUNKS[S.GEOMETRY["P20"][:2]] != [(0, ST.R.V55_SCREEN)]:
        fail(f"the constants are not those of {SPEC}: streams, mode 0, readings, split ids or P20")


def frozen_of(m: dict) -> tuple:
    """(v5.21's freeze record with E's networks alone, its folder) of a launch whose source read_manifest has just checked."""
    folder = R.ROOT / m["source"]["networks"]["folder"]
    return N.only(read_json(folder / "freeze.json"), (NINE,)), folder


def stream(name: str, m: dict):
    part, s, k = name.split("_")
    return ST.make(part, int(s[1:]), int(k[1:]), PV.DELIVERED if not m["development"] else m["given"]["panels"])


def filter_job(name: str, out, m: dict) -> dict:
    frozen, folder = frozen_of(m)
    st = stream(name, m)
    probs, rec = ST.corrections(st)
    return dict(R.filter_run(name, out, st, emulators(folder, frozen, probs), rec, frozen, m["source"]["networks"]["freeze"]), panel=st.panels.panel(st.seed))


def report_job(name: str, out, m: dict) -> dict:
    src, digest, runs = m["source"], m["source"]["networks"]["freeze"], {}
    for n in jobs("filter", m["seeds"]):
        runs.update([R.load_run(ME, n, out, m, digest, stream(n, m), names_of(m["seeds"]))])
    r = X.results(X.tables(runs), [f"E {v}" for v in m["seeds"]["ensembles"]], ("B",), False, m["seeds"]["streams"])
    then, p, g = src["networks"]["versions"], src["panels"], src["panels"]["generator"]
    other = [f"{k} {v} then, {m['versions'].get(k)} now" for k, v in then.items() if m["versions"].get(k) != v]
    rests = {"panels": f"{p['file']}, {p['kind']}, sha256 {p['sha256'][:12]}; " + ", ".join(f"seed {s} = panel {v}" for s, v in p["ids"].items()),
             "v5.12": f"tag {src['v512']['tag']}, commit {src['v512']['commit'][:12]}; its full study launched before: {m['noted']['v512'].split(' commit ')[0]}" if src["v512"] else
             "not asked in a development run",
             "networks": f"E's from {src['networks']['folder']}, freeze record sha256 {digest[:12]}, commit {src['networks']['commit'][:12]}",
             "library versions at the freeze of the networks": "; ".join(other) or "the same",
             "responses": f"artificial, from v5.12's generator: A's curve{' + %g h(theta)' % g['inject'] if g['inject'] else ''} + noise with sd {g['noise']:g} on A's standardised response; the networks have "
                          "learned A's curve + noise" if g else "those of the delivered panels"}
    return R.report_record(ME, m, r, digest, rests)


JOBS = dict(filter=filter_job, report=report_job)

if __name__ == "__main__":
    sys.exit(R.main(ME, more=dict(ready=ready)))
