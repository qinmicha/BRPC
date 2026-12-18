#!/bin/bash
# Detached jobs on macOS: a run keeps going when the terminal, SSH or Remote Control session closes, the Mac does not
# idle-sleep while it runs, and after a reboot it resumes at the next login.  Usage (from anywhere):
#   bash tools/mac/job.sh start <name> [--no-resume] [--force] -- <command...>
#   bash tools/mac/job.sh resume <name>            relaunch unless done or running (safe to call any number of times)
#   bash tools/mac/job.sh status [<name>]          one job in detail, or every job
#   bash tools/mac/job.sh list                     every job, one line each
#   bash tools/mac/job.sh stop <name>              kill the job (all its processes) and remove its resume agent
#   bash tools/mac/job.sh install-resume <name>    resume agent on (it also runs "resume" once right away)
#   bash tools/mac/job.sh uninstall-resume <name>  resume agent off
# <name>: letters, digits, . _ -.  The command runs in the folder start was called from (saved relative to the repository
# root), with tools/mac/bin first on PATH (the xargs shim) and OMP / MKL / OPENBLAS / NUMEXPR / VECLIB_MAXIMUM_THREADS
# = 1 where not set.  Exported variables named V44_* BRPC_* OMP_* MKL_* OPENBLAS_* NUMEXPR_* VECLIB_* at start are
# saved, and every run of the job (resume after a reboot included) gets exactly those (V44_P=4 job.sh start ...; or
# job.sh start <name> -- env V44_P=4 <command...>).  The repository path must be ASCII (ps escapes other characters).
# Files: figs/recall/logs/mac_jobs/<name>/ (gitignored): cmd (the command, shell-quoted), cwd, env (those variables,
# shell-quoted), pid, log (START / EXIT rc=<code> / STOPPED lines of this script, and the command's output), done
# (written when the command exits with rc 0: says nothing about the streams a runner catches errors of; status counts
# the log's rc=[1-9] / ERROR lines), launchd.log (output of the resume agent).
# How it is detached: nohup <setsid> caffeinate -i -s /bin/bash job.sh _run <name> &, stdin /dev/null, disown.  Each
#   stage execs the next in the same pid, the one in the pid file.  On macOS (seen on 14.6) caffeinate also execs its
#   utility in that pid, so the pid file names the bash runner "job.sh _run <name>", and it forks a child
#   "caffeinate -i -s ..." (same command line, same process group) that holds the power assertion on behalf of the
#   runner pid.  A caffeinate that runs the utility as its child instead (the test stand-ins on Linux) stays the pid
#   file's process, with the runner below it.  Either way the pid file's process leads the job's process group.
#   nohup + its own session (setsid via the env's python, else perl): closing the terminal / SSH does not kill it, and
#   "stop" can kill the whole process group (xargs workers, python pool workers, caffeinate);
#   caffeinate -i -s while it runs: -i no idle system sleep (on AC and on battery), -s no system sleep (on AC only).
#   The display may sleep and the screen may lock: the job keeps running.  No -d (the display may go off) and no -m
#   (disk idle sleep never pauses a process; the internal SSD does not spin down).  On battery only -i applies, and a
#   very low battery sleeps the Mac anyway.  Closing the lid sleeps it whatever caffeinate says, unless clamshell mode
#   (external display + power + keyboard) or system sleep is off: bash tools/mac/nosleep.sh on (sudo pmset; the user
#   runs it, this script never calls sudo).  status shows the power source and that setting (pmset -g, read-only).
# What survives what: screen off or locked: yes.  Terminal / SSH / Remote Control closed: yes.  Lid closed: pauses
#   (sleep) unless nosleep.sh on or clamshell mode.  Logout: no (macOS ends the user's processes).
# Reboot: only through the resume agent, ~/Library/LaunchAgents/com.brpc.resume.<name>.plist (RunAtLoad), which runs
#   "job.sh resume <name>" at the next login of this user.  With FileVault the user must log in once after a reboot
#   (automatic login is optional: System Settings > Users & Groups; not possible with FileVault on).  The agent removes
#   itself when the job is done.  A resumed launcher skips its finished JSONs; the full runner skips finished jobs.
CALLER_PWD=$(pwd -P)                           # where start was called: the job runs there
cd "$(dirname "$0")/../.." || exit 1
REPO=$(pwd -P)
SELF="$REPO/tools/mac/job.sh"
JOBS_DIR="$REPO/figs/recall/logs/mac_jobs"
AGENTS_DIR="$HOME/Library/LaunchAgents"
PY_SETSID='import os, signal, sys; signal.signal(signal.SIGHUP, signal.SIG_IGN); os.setsid() if os.getpgrp() != os.getpid() else None; os.execvp(sys.argv[1], sys.argv[1:])'
# shellcheck disable=SC2016   # perl code: no shell expansion wanted
PERL_SETSID='use POSIX (); $SIG{HUP} = "IGNORE"; POSIX::setsid() unless getpgrp() == $$; exec { $ARGV[0] } @ARGV or die "exec $ARGV[0]: $!\n"'

die() { echo "job.sh: $*" >&2; exit 1; }
stamp() { date '+%Y-%m-%d %H:%M:%S'; }
usage() { sed -n '2,10p' "$SELF"; exit 2; }
is_mac() { [ "$(uname -s)" = Darwin ]; }
ascii_only() { (LC_ALL=C; case "$1" in *[!\ -~]*) exit 1 ;; esac); }   # printable ASCII, byte by byte in any locale
job_var() {   # true for the names of the variables start saves for the job
  case "$1" in V44_*|BRPC_*|OMP_*|MKL_*|OPENBLAS_*|NUMEXPR_*|VECLIB_*) return 0 ;; esac
  return 1
}
job_env() {   # the exported job variables, one shell-quoted "export NAME=value" line each, sorted
  local v
  for v in $(compgen -e | LC_ALL=C sort); do
    job_var "$v" || continue
    if [ -n "${!v}" ]; then printf 'export %s=%q\n' "$v" "${!v}"; else printf "export %s=''\n" "$v"; fi
  done
}

set_job() {   # $1 = name -> NAME, DIR, LABEL, PLIST
  # is_running finds the runner by its path in ps output; macOS ps escapes non-ASCII bytes (vis) under the C locale
  # (launchd sets no LANG), so with such a path a resume at login would not see the job running and start it twice
  ascii_only "$REPO" || die "the repository path has non-ASCII characters: $REPO
  job.sh needs an ASCII-only path (macOS ps escapes the others, so a running job would not be recognised).  Move or
  rename the folder, e.g. to ~/Projects/Online_Bayesian_Experiment/BRPC (docs/notes/mac_setup.md, section 1)."
  case "$1" in
    ''|.*|*[!A-Za-z0-9._-]*) die "invalid job name '$1' (letters, digits, . _ -; not starting with .)" ;;
  esac
  NAME=$1
  DIR="$JOBS_DIR/$NAME"
  LABEL="com.brpc.resume.$NAME"
  PLIST="$AGENTS_DIR/$LABEL.plist"
}
need_job() { set_job "$1"; [ -f "$DIR/cmd" ] || die "no job '$1' (no $DIR/cmd)"; }
show_env() {   # the saved variables on one line
  if [ -s "$DIR/env" ]; then sed 's/^export //' "$DIR/env" | tr '\n' ' '; echo
  elif [ -f "$DIR/env" ]; then echo "none"
  else echo "not saved (job started by an older job.sh: the runner inherits the caller's)"; fi
}

runs_job() {   # true if pid $1 has the command line of the job's runner (each stage of the launch ends with these words).
  # ps under LC_ALL=C: the same output whoever calls (Terminal with LANG set, or the resume agent without), and set_job
  # keeps non-ASCII paths out
  local c
  c=$(LC_ALL=C ps -ww -o command= -p "$1" 2>/dev/null)
  c=${c%"${c##*[![:space:]]}"}
  case "$c" in *"$SELF _run $NAME") return 0 ;; esac
  return 1
}

is_running() {   # true if the job's runner is alive; sets RUN_PID.  Several processes can match runs_job: the runner,
  # the "caffeinate -i -s ..." child macOS caffeinate leaves (it keeps caffeinate's command line), the runner below a
  # caffeinate that runs it as its child, a subshell of the runner.  RUN_PID is the outermost, whose parent does not
  # match: the one launch writes to the pid file, which leads the process group stop kills.  A caffeinate with no
  # match below it is not a running job: the macOS child that outlives its runner by a moment after the job ends.
  local c p pp m found=
  RUN_PID=$(cat "$DIR/pid" 2>/dev/null)
  case "$RUN_PID" in
    ''|*[!0-9]*) ;;
    *)
      if kill -0 "$RUN_PID" 2>/dev/null && runs_job "$RUN_PID"; then
        pp=$(ps -o ppid= -p "$RUN_PID" 2>/dev/null | tr -d ' ')
        { [ -n "$pp" ] && runs_job "$pp"; } || return 0
      fi ;;
  esac
  # pid file stale, missing or not the outermost: look for the runner among all processes
  while read -r p pp c; do   # found: " pid:ppid:c" for a caffeinate, " pid:ppid:r" for any other match
    c=${c%"${c##*[![:space:]]}"}
    case "$c" in
      "caffeinate "*"$SELF _run $NAME") found="$found $p:$pp:c" ;;
      *"$SELF _run $NAME") found="$found $p:$pp:r" ;;
    esac
  done <<EOF
$(LC_ALL=C ps -A -ww -o pid= -o ppid= -o command= 2>/dev/null)
EOF
  for m in $found; do
    p=${m%%:*}; pp=${m#*:}; pp=${pp%:*}
    case "$found " in *" $pp:"*) continue ;; esac                                 # its parent matches too
    case "$m" in *:c) case "$found" in *":$p:"*) ;; *) continue ;; esac ;; esac   # caffeinate, no match below it
    RUN_PID=$p
    return 0
  done
  RUN_PID=
  return 1
}

lock() {   # mutual exclusion of start / resume of one job (mkdir is atomic); a lock older than 2 minutes is stale
  # Known race, left as is: two callers that find the same stale lock (left by a killed start / resume) at the same
  # moment both remove it, and the later rmdir may remove the lock the other one has just taken.  No simple fix in
  # bash; it needs two start / resume of one job within the same fraction of a second after such a crash.
  local i=0
  mkdir -p "$DIR"
  until mkdir "$DIR/.lock" 2>/dev/null; do
    if [ -n "$(find "$DIR/.lock" -maxdepth 0 -mmin +2 2>/dev/null)" ]; then rmdir "$DIR/.lock" 2>/dev/null; continue; fi
    i=$((i + 1))
    [ $i -ge 40 ] && return 1
    sleep 0.5
  done
}
unlock() { rmdir "$DIR/.lock" 2>/dev/null; }

launch() {   # start the runner detached; the caller holds the lock
  local i
  local -a nh pre caf
  nh=(nohup)
  pre=()
  caf=()
  if ! nohup true </dev/null >/dev/null 2>&1; then   # macOS nohup can refuse ("can't detach from console")
    echo "WARNING: nohup does not work here; SIGHUP is ignored by the session helper instead"
    nh=()
  fi
  if [ -x "$REPO/.venv/bin/python" ] && "$REPO/.venv/bin/python" -c 'import os' >/dev/null 2>&1; then
    pre=("$REPO/.venv/bin/python" -c "$PY_SETSID")
  elif command -v perl >/dev/null 2>&1; then
    pre=(perl -e "$PERL_SETSID")
  elif command -v setsid >/dev/null 2>&1; then
    pre=(setsid)
  else
    echo "WARNING: no python / perl / setsid to give the job its own session; stop kills its process tree instead"
  fi
  if command -v caffeinate >/dev/null 2>&1; then
    caf=(caffeinate -i -s)
  elif is_mac; then
    echo "WARNING: caffeinate not found; the Mac may idle-sleep during the run"
  fi
  rm -f "$DIR/pid"
  "${nh[@]}" "${pre[@]}" "${caf[@]}" /bin/bash "$SELF" _run "$NAME" </dev/null >>"$DIR/log" 2>&1 &
  echo $! > "$DIR/pid"
  disown $! 2>/dev/null
  for i in 1 2 3 4; do                         # let it get past nohup / setsid, so status and resume recognise it
    sleep 0.5
    is_running && break
  done
  if is_running; then
    if [ "$(ps -o pgid= -p "$RUN_PID" 2>/dev/null | tr -d ' ')" = "$RUN_PID" ]; then i="its own process group"; else i="no process group of its own"; fi
    echo "$NAME: running, pid $RUN_PID ($i), log ${DIR#"$REPO"/}/log"
  elif [ -f "$DIR/done" ]; then
    echo "$NAME: already finished (rc 0), log ${DIR#"$REPO"/}/log"
  else
    echo "$NAME: NOT running after launch; last lines of ${DIR#"$REPO"/}/log:"
    tail -n 5 "$DIR/log" 2>/dev/null | sed 's/^/    /'
    return 1
  fi
}

xml_escape() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }

install_resume() {
  if ! is_mac; then
    echo "$NAME: not macOS, no resume agent (resume by hand: bash tools/mac/job.sh resume $NAME)"
    return 0
  fi
  case "$REPO/" in
    "$HOME/Desktop/"*|"$HOME/Documents/"*|"$HOME/Downloads/"*|"$HOME/Library/Mobile Documents/"*)
      echo "WARNING: the repository is inside Desktop / Documents / Downloads / iCloud; macOS privacy protection"
      echo "         usually stops a LaunchAgent from reading it.  See docs/notes/mac_setup.md." ;;
  esac
  mkdir -p "$AGENTS_DIR" || die "cannot create $AGENTS_DIR"
  local tmp="$PLIST.tmp.$$" uid
  uid=$(id -u)
  # ProcessType Interactive: without it launchd applies light CPU / IO limits to the agent, and the job inherits them
  cat > "$tmp" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$(xml_escape "$SELF")</string>
    <string>resume</string>
    <string>$NAME</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>AbandonProcessGroup</key>
  <true/>
  <key>ProcessType</key>
  <string>Interactive</string>
  <key>StandardOutPath</key>
  <string>$(xml_escape "$DIR/launchd.log")</string>
  <key>StandardErrorPath</key>
  <string>$(xml_escape "$DIR/launchd.log")</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
  </dict>
</dict>
</plist>
EOF
  if command -v plutil >/dev/null 2>&1 && ! plutil -lint "$tmp" >/dev/null; then
    rm -f "$tmp"
    die "the generated plist does not validate (plutil -lint)"
  fi
  mv -f "$tmp" "$PLIST" || die "cannot write $PLIST"
  launchctl bootout "gui/$uid/$LABEL" >/dev/null 2>&1          # an older copy, if loaded
  if launchctl bootstrap "gui/$uid" "$PLIST" 2>/dev/null || launchctl load -w "$PLIST" 2>/dev/null; then
    echo "$NAME: resume agent installed and loaded ($PLIST); it resumes the job at every login until it is done"
  else
    echo "$NAME: resume agent installed ($PLIST) but not loaded now: no GUI login session (SSH only), or bash is"
    echo "    switched off in System Settings > General > Login Items & Extensions.  launchd loads it at the next login"
    echo "    if allowed there.  To run the job now: bash tools/mac/job.sh resume $NAME"
  fi
}

uninstall_resume() {   # the plist goes first: bootout may end this very process when the agent itself calls it
  is_mac || return 0
  local had=0
  [ -f "$PLIST" ] && had=1
  rm -f "$PLIST"
  launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || launchctl remove "$LABEL" >/dev/null 2>&1
  [ $had = 1 ] && echo "$NAME: resume agent removed"
  return 0
}

state() {   # one-word state and a detail
  if is_running; then
    echo "running pid $RUN_PID"
  elif [ -f "$DIR/done" ]; then
    echo "done $(cat "$DIR/done")"
  else
    local last
    last=$(grep -E '^\[job\.sh\] (START|EXIT|STOPPED|KILLED)' "$DIR/log" 2>/dev/null | tail -n 1)
    case "$last" in
      *EXIT*|*STOPPED*|*KILLED*) echo "not-running (${last#\[job.sh\] })" ;;
      *START*) echo "not-running (no exit recorded: killed, logout or reboot; resume relaunches it)" ;;
      *) echo "not-started" ;;
    esac
  fi
}

agent_state() {
  is_mac || { echo "n/a (not macOS)"; return; }
  if [ -f "$PLIST" ]; then
    if launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1; then echo "installed, loaded"; else echo "installed (loads at next login)"; fi
  else
    echo "none"
  fi
}

sleep_disabled() { pmset -g 2>/dev/null | awk 'tolower($1) == "sleepdisabled" { print $2; exit }'; }

power_state() {   # read-only (pmset -g): power source, and whether closing the lid sleeps the Mac
  is_mac || { echo "n/a (not macOS)"; return; }
  local src lid
  src=$(pmset -g batt 2>/dev/null | sed -n "s/.*drawing from '\([^']*\)'.*/\1/p" | head -n 1)
  case "$src" in
    *Battery*) src="$src (only caffeinate -i applies; a very low battery sleeps the Mac)" ;;
    '') src="power source unknown" ;;
  esac
  if [ "$(sleep_disabled)" = 1 ]; then
    lid="system sleep off (nosleep.sh on): runs on with the lid closed; nosleep.sh off when done"
  else
    lid="closing the lid sleeps the Mac (keep it open, or bash tools/mac/nosleep.sh on)"
  fi
  echo "$src; $lid"
}

descendants() {   # every descendant pid of $1
  local table frontier next p out=""
  table=$(ps -A -o pid= -o ppid= 2>/dev/null)
  frontier=$1
  while [ -n "$frontier" ]; do
    next=""
    for p in $frontier; do
      next="$next $(printf '%s\n' "$table" | awk -v p="$p" '$2 == p { print $1 }')"
    done
    # shellcheck disable=SC2086,SC2116   # word splitting trims and joins the pid list
    next=$(echo $next)
    out="$out $next"
    frontier=$next
  done
  # shellcheck disable=SC2086
  echo $out
}

# ---------------------------------------------------------------------------------------------------- subcommands
cmd_start() {
  local resume=1 force=0 rel here newcmd newenv
  [ $# -ge 1 ] || usage
  set_job "$1"; shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --no-resume) resume=0 ;;
      --force) force=1 ;;
      --) shift; break ;;
      *) die "start: unknown option '$1' (the command goes after --)" ;;
    esac
    shift
  done
  [ $# -gt 0 ] || die "start: no command (bash tools/mac/job.sh start <name> -- <command...>)"
  here=$CALLER_PWD
  case "$here/" in
    "$REPO/"*) rel=${here#"$REPO"}; rel=${rel#/}; [ -n "$rel" ] || rel=. ;;
    *) rel=$here ;;
  esac
  newcmd=$(printf '%q ' "$@"); newcmd=${newcmd% }
  newenv=$(job_env)
  if [ -f "$DIR/cmd" ] && [ $force = 0 ] && { [ "$(cat "$DIR/cmd")" != "$newcmd" ] || [ "$(cat "$DIR/cwd" 2>/dev/null)" != "$rel" ] \
       || [ "$(cat "$DIR/env" 2>/dev/null)" != "$newenv" ]; }; then
    die "job $NAME exists with another command, folder or environment:
    $(cat "$DIR/cmd")   (in $(cat "$DIR/cwd" 2>/dev/null); variables: $(show_env))
  use another name, 'resume $NAME', or start --force to replace it"
  fi
  lock || die "another start / resume of $NAME holds $DIR/.lock"
  if is_running; then unlock; die "$NAME is already running (pid $RUN_PID)"; fi
  printf '%s\n' "$newcmd" > "$DIR/cmd"
  printf '%s\n' "$rel" > "$DIR/cwd"
  { [ -z "$newenv" ] || printf '%s\n' "$newenv"; } > "$DIR/env"
  rm -f "$DIR/done"
  echo "$NAME: $newcmd   (in $rel)"
  echo "$NAME: variables for this run and its resumes: $(show_env)"
  launch; local rc=$?
  unlock
  [ $rc = 0 ] || exit 1
  if [ $resume = 1 ]; then install_resume; else echo "$NAME: no resume agent (--no-resume)"; fi
  if is_mac && [ "$(sleep_disabled)" != 1 ]; then
    echo "screen off or locked: the job keeps running.  Lid closed: the Mac sleeps (prevent: bash tools/mac/nosleep.sh on)"
  fi
  echo "status: bash tools/mac/job.sh status $NAME    stop: bash tools/mac/job.sh stop $NAME"
}

cmd_resume() {
  [ $# -eq 1 ] || usage
  need_job "$1"
  if [ -f "$DIR/done" ]; then
    echo "$(stamp) $NAME: done ($(cat "$DIR/done")); nothing to resume"
    uninstall_resume
    return 0
  fi
  lock || { echo "$(stamp) $NAME: another start / resume holds the lock; nothing done"; return 0; }
  if is_running; then
    unlock
    echo "$(stamp) $NAME: already running (pid $RUN_PID)"
    return 0
  fi
  echo "[job.sh] RESUME $(stamp)" >> "$DIR/log"
  echo "$(stamp) $NAME: resuming"
  launch; local rc=$?
  unlock
  return $rc
}

cmd_run() {   # internal: the detached runner (its output is the job log)
  local cwd v rc
  need_job "$1"
  cwd=$(cat "$DIR/cwd" 2>/dev/null)
  case "$cwd" in /*) ;; ''|.) cwd=$REPO ;; *) cwd="$REPO/$cwd" ;; esac
  export PATH="$REPO/tools/mac/bin:$PATH"
  if [ -f "$DIR/env" ]; then   # exactly the variables saved at start, also from launchd's empty environment after a reboot
    for v in $(compgen -e); do job_var "$v" && unset "$v"; done
    # shellcheck disable=SC1091   # written by cmd_start
    . "$DIR/env" || { echo "[job.sh] EXIT rc=126 $(stamp) (cannot read $DIR/env)"; exit 126; }
  fi
  for v in OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS NUMEXPR_NUM_THREADS VECLIB_MAXIMUM_THREADS; do
    [ -n "${!v}" ] || export "$v=1"
  done
  trap 'echo "[job.sh] STOPPED by a signal $(stamp)"; exit 143' TERM INT
  echo "[job.sh] START $(stamp) pid $$ on $(hostname -s 2>/dev/null): $(cat "$DIR/cmd")   (in $cwd)"
  cd "$cwd" || { echo "[job.sh] EXIT rc=126 $(stamp) (cannot cd to $cwd)"; exit 126; }
  eval "set -- $(cat "$DIR/cmd")"
  "$@"
  rc=$?
  echo "[job.sh] EXIT rc=$rc $(stamp)"
  if [ $rc = 0 ]; then
    stamp > "$DIR/done"
    uninstall_resume
  fi
  exit $rc
}

cmd_stop() {
  local pgid pids i alive p
  [ $# -eq 1 ] || usage
  need_job "$1"
  uninstall_resume
  if ! is_running; then echo "$NAME: not running"; return 0; fi
  echo "[job.sh] STOP requested $(stamp)" >> "$DIR/log"
  pgid=$(ps -o pgid= -p "$RUN_PID" 2>/dev/null | tr -d ' ')
  pids=$(descendants "$RUN_PID")              # before the kill: orphans are re-parented
  [ "$pgid" = "$RUN_PID" ] && kill -TERM -- "-$RUN_PID" 2>/dev/null
  # shellcheck disable=SC2086
  kill -TERM "$RUN_PID" $pids 2>/dev/null
  i=0
  while [ $i -lt 30 ]; do
    i=$((i + 1))
    alive=0
    { [ "$pgid" = "$RUN_PID" ] && kill -0 -- "-$RUN_PID" 2>/dev/null; } && alive=1
    for p in $RUN_PID $pids; do kill -0 "$p" 2>/dev/null && alive=1; done
    [ $alive = 0 ] && break
    sleep 1
  done
  if [ $alive = 1 ]; then
    [ "$pgid" = "$RUN_PID" ] && kill -KILL -- "-$RUN_PID" 2>/dev/null
    # shellcheck disable=SC2086
    kill -KILL "$RUN_PID" $pids 2>/dev/null
    echo "[job.sh] KILLED (did not stop within 30 s) $(stamp)" >> "$DIR/log"
  fi
  echo "$NAME: stopped.  To continue later: bash tools/mac/job.sh resume $NAME   (auto-resume again: install-resume $NAME)"
}

cmd_status() {
  local nerr
  if [ $# -eq 0 ]; then cmd_list; return; fi
  need_job "$1"
  nerr=$(grep -cE 'rc=[1-9]|ERROR' "$DIR/log" 2>/dev/null)
  echo "job      $NAME"
  echo "state    $(state)"
  echo "command  $(cat "$DIR/cmd")"
  echo "folder   $(cat "$DIR/cwd" 2>/dev/null)   (relative to $REPO)"
  echo "env      $(show_env)"
  echo "resume   $(agent_state)"
  echo "power    $(power_state)"
  echo "errors   ${nerr:-0} line(s) of the log with rc=[1-9] or ERROR (done only means rc 0"
  echo "         of the command; also check the launcher's log: docs/notes/mac_setup.md, section 4)"
  echo "log      ${DIR#"$REPO"/}/log; last lines:"
  tail -n 12 "$DIR/log" 2>/dev/null | sed 's/^/    /'
}

cmd_list() {
  local f n=0
  for f in "$JOBS_DIR"/*/cmd; do
    [ -f "$f" ] || continue
    case "$(basename "$(dirname "$f")")" in .*|*[!A-Za-z0-9._-]*) continue ;; esac
    set_job "$(basename "$(dirname "$f")")"
    printf '%-18s %-60s agent: %s\n' "$NAME" "$(state | cut -c1-60)" "$(agent_state)"
    printf '%-18s %s\n' "" "$(cut -c1-100 "$DIR/cmd")"
    n=$((n + 1))
  done
  [ $n -gt 0 ] || echo "no jobs in ${JOBS_DIR#"$REPO"/}"
  if is_mac; then echo "power: $(power_state)"; fi
}

sub=$1
[ $# -gt 0 ] && shift
case "$sub" in
  start) cmd_start "$@" ;;
  resume) cmd_resume "$@" ;;
  _run) cmd_run "$@" ;;
  stop) cmd_stop "$@" ;;
  status) cmd_status "$@" ;;
  list) [ $# -eq 0 ] || usage; cmd_list ;;
  install-resume) [ $# -eq 1 ] || usage; need_job "$1"; install_resume ;;
  uninstall-resume) [ $# -eq 1 ] || usage; need_job "$1"; uninstall_resume ;;
  *) usage ;;
esac
