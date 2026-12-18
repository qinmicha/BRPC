#!/bin/bash
# Apple Silicon (arm64) setup of the BRPC runtime, so the existing launchers in figs/recall/logs/ run unchanged on macOS.
#     bash tools/mac/setup_env.sh [--force] [--shims-only]
# Idempotent: rerun at any time, and after moving the repository.  Steps:
#   1. checks: macOS on arm64, this shell not under Rosetta, a conda for osx-arm64: the first found of $BRPC_CONDA,
#      conda on PATH ($CONDA_EXE, command -v conda), ~/miniforge3, ~/anaconda3, ~/miniconda3,
#      /opt/homebrew/Caskroom/miniforge/base, /opt/anaconda3 (a conda for another platform is skipped; $BRPC_CONDA not);
#   2. conda env $BRPC_ENV (default BRPC), conda-forge only (--override-channels: Anaconda's default channels and the
#      channels of ~/.condarc are not used): python=3.11 numpy pandas scipy scikit-learn matplotlib joblib tqdm pytorch
#      openpyxl pytest pip.  An existing env is kept as it is: only missing packages are added (--freeze-installed);
#   3. pip install gpytorch (constrained to the installed torch / numpy / scipy / scikit-learn / pandas, so pip never
#      replaces the conda builds), then pip install --no-deps -e . (fetches the build backend: needs the network);
#   4. shims .venv/Scripts/python and .venv/bin/python: small bash scripts that exec the env's python (the launchers call
#      .venv/Scripts/python, the Windows venv layout).  They hold the env's path, not the repository's.  An existing real
#      venv (.venv/pyvenv.cfg) is left alone unless --force, which moves it to .venv.bak.<time> first;
#   5. versions, BLAS in use, an import check of the recall code in the repository and from another folder; resume
#      agents (~/Library/LaunchAgents/com.brpc.resume.*.plist) that point to another checkout are listed.
# --shims-only: skip 2 and 3 (the env must exist), but redo pip install --no-deps -e . if the editable install points to
#   another folder (the repository was moved).  Shell rc files (.zshrc, .bash_profile, ...) are never touched.
# Environment: BRPC_ENV (env name), BRPC_CONDA (path of the conda executable to use).
cd "$(dirname "$0")/../.." || exit 1
REPO=$(pwd -P)
ENV_NAME=${BRPC_ENV:-BRPC}
FORCE=0
SHIMS_ONLY=0
for a in "$@"; do
  case "$a" in
    --force) FORCE=1 ;;
    --shims-only) SHIMS_ONLY=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option $a (see --help)" >&2; exit 2 ;;
  esac
done

say() { printf '\n== %s\n' "$*"; }
die() { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------------------------------- 1. checks
say "checks"
[ "$(uname -s)" = Darwin ] || die "this script is for macOS (uname -s = $(uname -s))"
if [ "$(sysctl -n sysctl.proc_translated 2>/dev/null)" = 1 ]; then
  die "this shell runs under Rosetta (x86_64 emulation).  Use a native arm64 shell: in Finder > Applications >
Utilities > Terminal > Get Info, untick 'Open using Rosetta', reopen Terminal, check that 'uname -m' says arm64."
fi
[ "$(uname -m)" = arm64 ] || die "not an Apple Silicon Mac (uname -m = $(uname -m)); this setup is for arm64 only"
echo "macOS $(sw_vers -productVersion 2>/dev/null) on arm64, native shell; repository $REPO"
(LC_ALL=C; case "$REPO" in *[!\ -~]*) exit 1 ;; esac) || die "the repository path has non-ASCII characters: $REPO
tools/mac/job.sh needs an ASCII-only path (macOS ps escapes the others for the resume agent, which would then start a
running job a second time).  Move or rename the folder, e.g. to ~/Projects/Online_Bayesian_Experiment/BRPC
(docs/notes/mac_setup.md, section 1), then rerun this script."
case "$REPO/" in
  "$HOME/Desktop/"*|"$HOME/Documents/"*|"$HOME/Downloads/"*|"$HOME/Library/Mobile Documents/"*)
    echo "WARNING: the repository is inside Desktop / Documents / Downloads / iCloud.  macOS privacy protection blocks"
    echo "         the resume agents (LaunchAgents) there, and iCloud may upload every output file.  Move it, e.g. to"
    echo "         ~/Projects/Online_Bayesian_Experiment/BRPC (docs/notes/mac_setup.md, section 1)." ;;
esac

conda_platform() {   # $1 = conda executable -> its platform (osx-arm64, osx-64, ...); empty if unreadable
  local p
  p=$("$1" info 2>/dev/null | awk -F: '$1 ~ /^[ \t]*platform[ \t]*$/ { gsub(/[ \t]/, "", $2); print $2; exit }')
  [ -n "$p" ] || p=$("$1" info --json 2>/dev/null | sed -n 's/^[[:space:]]*"platform":[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)
  echo "$p"
}
pick_conda() {   # sets CONDA and PLATFORM (the first osx-arm64 conda); FOUND lists every candidate tried
  local c p seen="|" unknown=""
  if [ -n "${BRPC_CONDA:-}" ]; then
    [ -x "$BRPC_CONDA" ] || die "BRPC_CONDA=$BRPC_CONDA is not an executable"
    CONDA=$BRPC_CONDA
    PLATFORM=$(conda_platform "$CONDA")
    return 0
  fi
  for c in "${CONDA_EXE:-}" "$(command -v conda 2>/dev/null)" "$HOME/miniforge3/bin/conda" "$HOME/anaconda3/bin/conda" \
           "$HOME/miniconda3/bin/conda" /opt/homebrew/Caskroom/miniforge/base/bin/conda /opt/anaconda3/bin/conda \
           "$HOME/mambaforge/bin/conda" /opt/miniforge3/bin/conda /opt/miniconda3/bin/conda; do
    [ -n "$c" ] && [ -x "$c" ] && [ ! -d "$c" ] || continue
    case "$seen" in *"|$c|"*) continue ;; esac
    seen="$seen$c|"
    p=$(conda_platform "$c")
    FOUND="$FOUND
    $c (${p:-platform unknown})"
    if [ "$p" = osx-arm64 ]; then CONDA=$c; PLATFORM=$p; return 0; fi
    [ -z "$p" ] && [ -z "$unknown" ] && unknown=$c
  done
  [ -n "$unknown" ] || return 1
  CONDA=$unknown                       # platform unreadable: the arm64 check of the env's python below decides
  PLATFORM=
}
MINIFORGE="to install Miniforge (arm64) without touching your shell profile:
    curl -fsSLo /tmp/Miniforge3.sh https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-MacOSX-arm64.sh
    bash /tmp/Miniforge3.sh -b -p \"\$HOME/miniforge3\"
then rerun:  bash tools/mac/setup_env.sh"
FOUND=""
if ! pick_conda; then
  [ -n "$FOUND" ] || die "no conda found; $MINIFORGE"
  die "no osx-arm64 conda, only:$FOUND
Point BRPC_CONDA at an arm64 conda, or $MINIFORGE"
fi
echo "conda: $CONDA (platform ${PLATFORM:-unknown})"
case "$PLATFORM" in
  osx-arm64) ;;
  "") echo "WARNING: could not read the platform of $CONDA; continuing" ;;
  *) die "$CONDA is a conda for $PLATFORM, not osx-arm64 (an Intel / Rosetta install).  Point BRPC_CONDA at an arm64
conda; $MINIFORGE" ;;
esac

env_prefix() {   # prefix of env $ENV_NAME, empty if it does not exist
  local p
  p=$("$CONDA" env list 2>/dev/null | awk -v e="$ENV_NAME" '$1 == e { sub(/^[ \t]*[^ \t]+[ \t]+([*+]+[ \t]+)*/, ""); print; exit }')
  [ -n "$p" ] && [ -x "$p/bin/python" ] && { echo "$p"; return 0; }
  p="$("$CONDA" info --base 2>/dev/null)/envs/$ENV_NAME"
  [ -x "$p/bin/python" ] && echo "$p"
}

# ---------------------------------------------------------------------------------------------------- 2. conda env
PKGS="numpy pandas scipy scikit-learn matplotlib joblib tqdm pytorch openpyxl pytest pip"
PREFIX=$(env_prefix)
if [ "$SHIMS_ONLY" = 1 ]; then
  [ -n "$PREFIX" ] || die "--shims-only: conda env $ENV_NAME does not exist (run without --shims-only)"
  echo "conda env $ENV_NAME at $PREFIX (--shims-only: not changed)"
elif [ -z "$PREFIX" ]; then
  say "creating conda env $ENV_NAME (conda-forge only)"
  # shellcheck disable=SC2086
  "$CONDA" create -y -n "$ENV_NAME" --override-channels -c conda-forge python=3.11 $PKGS || die "conda create failed"
  PREFIX=$(env_prefix)
  [ -n "$PREFIX" ] || die "env $ENV_NAME was created but its python was not found"
else
  say "conda env $ENV_NAME exists at $PREFIX: kept; adding missing packages only"
  # import name of each package; bash 3.2 mishandles here-documents inside $( ), hence -c
  MISSING=$("$PREFIX/bin/python" -c '
import importlib.util
mods = {"numpy": "numpy", "pandas": "pandas", "scipy": "scipy", "scikit-learn": "sklearn", "matplotlib": "matplotlib",
        "joblib": "joblib", "tqdm": "tqdm", "pytorch": "torch", "openpyxl": "openpyxl", "pytest": "pytest", "pip": "pip"}
print(" ".join(p for p, m in mods.items() if importlib.util.find_spec(m) is None))')
  if [ -n "$MISSING" ]; then
    echo "missing: $MISSING"
    # shellcheck disable=SC2086
    "$CONDA" install -y -n "$ENV_NAME" --override-channels -c conda-forge --freeze-installed $MISSING \
      || die "conda install failed.  --freeze-installed keeps the installed packages (numpy, scipy, torch, ...) as
they are; if you accept changes to them: $CONDA install -n $ENV_NAME --override-channels -c conda-forge $MISSING"
  else
    echo "all conda packages present"
  fi
fi
PY="$PREFIX/bin/python"
"$PY" -c 'import platform, sys; sys.exit(platform.machine() != "arm64")' \
  || die "$PY is not an arm64 python ($("$PY" -c 'import platform; print(platform.machine())'))"

# ---------------------------------------------------------------------------------------------------- 3. pip part
# exit status 0 if jump-brpc (pyproject.toml) is an editable install of the folder argv[1]; else the reason.  Run it
# from another folder: in the repository, python would find the build's jump_brpc.egg-info instead of the install
EDITABLE_CHECK='
import json, os, sys
from importlib.metadata import PackageNotFoundError, distribution
from urllib.parse import unquote, urlparse
try:
    info = json.loads(distribution("jump-brpc").read_text("direct_url.json") or "{}")
except PackageNotFoundError:
    sys.exit("not installed")
except Exception as e:
    sys.exit(f"unreadable install record ({e})")
url = urlparse(info.get("url", ""))
if url.scheme != "file" or not info.get("dir_info", {}).get("editable"):
    sys.exit("installed, but not as an editable install of a folder")
if os.path.realpath(unquote(url.path)) != os.path.realpath(sys.argv[1]):
    sys.exit("an editable install of " + unquote(url.path))
'
pip_editable() { "$PY" -m pip install --no-deps -e "$REPO" || die "pip install --no-deps -e . failed"; }
if [ "$SHIMS_ONLY" = 0 ]; then
  say "pip: gpytorch, then this repository (editable, no dependencies)"
  CONS=$(mktemp "${TMPDIR:-/tmp}/brpc_constraints.XXXXXX") || die "mktemp failed"
  "$PY" - > "$CONS" <<'EOF'
from importlib.metadata import PackageNotFoundError, version
for d in ("torch", "numpy", "scipy", "scikit-learn", "pandas"):
    try:
        print(f"{d}=={version(d)}")
    except PackageNotFoundError:
        pass
EOF
  echo "pip constraints (the conda builds stay): $(tr '\n' ' ' < "$CONS")"
  "$PY" -m pip install -c "$CONS" gpytorch || { rm -f "$CONS"; die "pip install gpytorch failed"; }
  rm -f "$CONS"
  pip_editable
elif WHY=$(cd / && "$PY" -c "$EDITABLE_CHECK" "$REPO" 2>&1); then
  echo "jump-brpc: editable install of $REPO (ok)"
else
  say "jump-brpc: $WHY; pip install --no-deps -e . for $REPO"
  pip_editable
fi

# ---------------------------------------------------------------------------------------------------- 4. shims
say "shims .venv/Scripts/python and .venv/bin/python -> $PY"
if [ -f .venv/pyvenv.cfg ]; then
  [ "$FORCE" = 1 ] || die ".venv is a real virtual environment (.venv/pyvenv.cfg).  Not touched.  Rerun with --force
to move it to .venv.bak.<time> and write the shims."
  BAK=".venv.bak.$(date +%Y%m%d_%H%M%S)"
  mv .venv "$BAK" || die "could not move .venv"
  echo "moved the real venv to $BAK"
fi
mkdir -p .venv/Scripts .venv/bin || die "cannot create .venv"
chmod +x tools/mac/bin/xargs tools/mac/*.sh     # in case a checkout lost the executable bits (PATH skips a non-executable xargs)
QPY=$(printf '%q' "$PY")
for f in .venv/Scripts/python .venv/bin/python; do
  rm -f "$f"                                     # never write through a symlink into a real interpreter
  cat > "$f" <<EOF
#!/bin/bash
# Written by tools/mac/setup_env.sh (macOS).  The launchers call .venv/Scripts/python (the Windows venv layout); this
# runs the python of the conda env $ENV_NAME instead.  Rerun tools/mac/setup_env.sh to rewrite it.
exec $QPY "\$@"
EOF
  chmod +x "$f"
done
.venv/Scripts/python -c 'import sys; print("shim ok:", sys.executable)' || die "the shim does not run"

# ---------------------------------------------------------------------------------------------------- 5. report
say "versions"
.venv/Scripts/python - <<'EOF' || die "the version / import check failed"
import platform, sys
print(f"python {sys.version.split()[0]} ({platform.machine()}) at {sys.executable}")
for m in ("numpy", "scipy", "pandas", "sklearn", "torch", "gpytorch", "matplotlib", "joblib"):
    try:
        mod = __import__(m)
        print(f"  {m:<11}{getattr(mod, '__version__', '?')}")
    except Exception as e:                          # report, do not stop
        print(f"  {m:<11}NOT IMPORTABLE: {e}")
import numpy as np
try:
    blas = np.show_config(mode="dicts")["Build Dependencies"]["blas"]
    print(f"numpy built with BLAS: {blas.get('name')} {blas.get('version', '')}")
except Exception:
    np.show_config()
try:
    from threadpoolctl import threadpool_info
    for d in threadpool_info():
        print(f"thread pool loaded: {d.get('internal_api')} {d.get('version') or ''} threads={d.get('num_threads')} ({d.get('filepath')})")
except Exception as e:
    print(f"threadpoolctl not available ({e})")
pins = ("2.4.6", "1.17.1")
import scipy
if (np.__version__, scipy.__version__) != pins:
    print(f"note: the pinned-digest checks in calib/recall/test_*.py were pinned with numpy {pins[0]}, scipy {pins[1]}; "
          "under other versions they skip with a note")
else:
    print("note: numpy / scipy are the pinned versions, but the pinned-digest checks in calib/recall/test_*.py still "
          "fail off the Windows machine (float bits differ by CPU and BLAS); docs/notes/mac_setup.md lists them")
import calib.recall.quick_theta_screen, calib.recall.dim_screen, calib.run_recall_multiregime  # noqa: F401
print("import check of calib.recall: ok")
EOF
OUTSIDE=$(cd / && "$PY" -c 'import importlib.util as u, os; s = u.find_spec("calib"); print(os.path.dirname(os.path.realpath(s.origin)) if s and s.origin else s)' 2>&1)
[ "$OUTSIDE" = "$REPO/calib" ] || die "from another folder, calib resolves to '$OUTSIDE', not $REPO/calib: the editable
install does not point here.  Rerun: bash tools/mac/setup_env.sh"
echo "import check from another folder: calib -> $OUTSIDE (ok)"

STALE=0
for f in "$HOME"/Library/LaunchAgents/com.brpc.resume.*.plist; do
  [ -f "$f" ] || continue
  old=$(sed -n 's:.*<string>\(.*/tools/mac/job\.sh\)</string>.*:\1:p' "$f" | head -n 1 \
        | sed -e 's/&lt;/</g' -e 's/&gt;/>/g' -e 's/&amp;/\&/g')
  [ "$old" = "$REPO/tools/mac/job.sh" ] && continue
  n=$(basename "$f" .plist); n=${n#com.brpc.resume.}
  [ $STALE = 1 ] || say "resume agents of another checkout (they would fail at the next login)"
  STALE=1
  echo "$f runs ${old:-?}"
  echo "    job continues here: bash tools/mac/job.sh install-resume $n   (rewrites it; also resumes the job now)"
  echo "    not wanted:         launchctl bootout gui/$(id -u)/com.brpc.resume.$n; rm '$f'"
done
say "done.  Next: bash tools/mac/smoke.sh   (guide: docs/notes/mac_setup.md)"
