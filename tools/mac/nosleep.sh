#!/bin/bash
# Keep the Mac running with the lid closed: system sleep off / on (macOS, sudo pmset).  You run this yourself, once;
# tools/mac/job.sh never calls sudo.
#     bash tools/mac/nosleep.sh on       sudo pmset -a disablesleep 1: the Mac never sleeps, not even with the lid closed
#     bash tools/mac/nosleep.sh off      sudo pmset -a disablesleep 0: normal sleep again (when the jobs are done)
#     bash tools/mac/nosleep.sh status   the sleep settings and what holds the Mac awake now (read-only, no sudo)
# Not needed for the screen off or locked: job.sh runs every job under caffeinate -i -s, which stops idle sleep and
# lets the display sleep and the screen lock.  Needed only to close the lid without clamshell mode (external display +
# power + keyboard).  "on" stays in effect across reboots until "off".
die() { echo "nosleep.sh: $*" >&2; exit 1; }
usage() { sed -n '2,9p' "$0"; exit 2; }

[ $# -eq 1 ] || usage
[ "$(uname -s)" = Darwin ] || die "macOS only (pmset)"
command -v pmset >/dev/null 2>&1 || die "pmset not found"

sleep_disabled() { pmset -g 2>/dev/null | awk 'tolower($1) == "sleepdisabled" { print $2; exit }'; }
power_source() { pmset -g batt 2>/dev/null | sed -n "s/.*drawing from '\([^']*\)'.*/\1/p" | head -n 1; }

summary() {
  local src
  src=$(power_source)
  echo "power source: ${src:-unknown}"
  case "$src" in
    *Battery*) echo "    on battery: caffeinate -s does not apply (-i still stops idle sleep); a very low battery sleeps the Mac" ;;
  esac
  if [ "$(sleep_disabled)" = 1 ]; then
    echo "system sleep: OFF (nosleep.sh on): the Mac stays awake with the lid closed.  Undo: bash tools/mac/nosleep.sh off"
  else
    echo "system sleep: normal: closing the lid sleeps the Mac (caffeinate cannot stop that)"
  fi
  if [ "$(pmset -g 2>/dev/null | awk 'tolower($1) == "lowpowermode" { print $2; exit }')" = 1 ]; then
    echo "Low Power Mode is ON: jobs run slower.  Turn it off: System Settings > Battery > Low Power Mode"
  fi
}

case "$1" in
  on)
    cat <<'EOF'
Turning system sleep OFF (sudo pmset -a disablesleep 1; sudo asks for your password).
  - The Mac then stays awake with the lid closed, on AC power and on battery.
  - Do not put it in a bag or a closed sleeve while this is on: it keeps running and can overheat.
  - On battery it drains the battery; a very low battery still forces it to sleep.
  - The display still turns off and the screen still locks as usual.
  - It stays on across reboots until:  bash tools/mac/nosleep.sh off
EOF
    sudo pmset -a disablesleep 1 || die "sudo pmset failed; nothing changed (run it in a Terminal window on the Mac)"
    [ "$(sleep_disabled)" = 1 ] || die "pmset -g does not show SleepDisabled 1; check: bash tools/mac/nosleep.sh status"
    summary ;;
  off)
    echo "Turning system sleep back ON (sudo pmset -a disablesleep 0; sudo asks for your password)."
    sudo pmset -a disablesleep 0 || die "sudo pmset failed; nothing changed (run it in a Terminal window on the Mac)"
    [ "$(sleep_disabled)" = 1 ] && die "pmset -g still shows SleepDisabled 1; check: bash tools/mac/nosleep.sh status"
    summary ;;
  status)
    summary
    echo "-- pmset -g (sleep settings; SleepDisabled 1 = nosleep.sh on)"
    pmset -g | grep -i -E 'sleep|disablesleep'
    echo "-- pmset -g assertions (what holds the Mac awake; a running job shows caffeinate)"
    pmset -g assertions | grep -i -E 'caffeinate|PreventUserIdleSystemSleep|PreventSystemSleep'
    exit 0 ;;
  *) usage ;;
esac
