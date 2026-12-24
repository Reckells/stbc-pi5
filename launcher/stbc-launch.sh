#!/usr/bin/env bash
# stbc-launch.sh - one-click launcher for Star Trek: Bridge Commander on Pi 5
#  - switches the TV to 1280x1024 so the game fills the screen
#  - runs the game in its own Wine prefix with a timestamped log
#  - ALWAYS puts the screen back afterwards (normal quit, crash, or Ctrl+C)
# Logs: ~/stbc-logs/   (newest 10 kept)

export WINEPREFIX="${WINEPREFIX:-$HOME/.wine-stbc}"
export PULSE_LATENCY_MSEC="${PULSE_LATENCY_MSEC:-60}"   # stops audio crackle/dropouts
GAME_MODE="1280x1024"
FALLBACK_OUTPUT="HDMI-A-2"
FALLBACK_RESTORE="1920x1080"
LOG_DIR="$HOME/stbc-logs"
KEEP_LOGS=10

mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/stbc-$(date +%Y%m%d-%H%M%S).log"
ln -sf "$LOG" "$HOME/stbc-log.txt"   # ~/stbc-log.txt always points at the latest run

say() { echo "[launcher] $*" | tee -a "$LOG"; }
oops() {
    say "ERROR: $*"
    command -v notify-send >/dev/null && notify-send "STBC launcher" "$*"
}

# Only one copy at a time (double-clicks happen)
exec 9>"${XDG_RUNTIME_DIR:-/tmp}/stbc-launch.lock"
if ! flock -n 9; then
    oops "Bridge Commander is already starting or running."
    exit 1
fi

# --- find the game ---------------------------------------------------------
GAME_EXE="$WINEPREFIX/drive_c/GOG Games/Star Trek Bridge Commander/stbc.exe"
if [ ! -f "$GAME_EXE" ]; then
    GAME_EXE="$(find "$WINEPREFIX/drive_c" -iname 'stbc.exe' -print -quit 2>/dev/null)"
fi
if [ -z "$GAME_EXE" ] || [ ! -f "$GAME_EXE" ]; then
    oops "Could not find stbc.exe inside $WINEPREFIX"
    exit 1
fi
GAME_DIR="$(dirname "$GAME_EXE")"

# --- find the screen ---------------------------------------------------------
# First enabled output from wlr-randr (prefers HDMI), plus its current mode.
OUTPUT=""; RESTORE_MODE=""
if command -v wlr-randr >/dev/null; then
    read -r OUTPUT RESTORE_MODE < <(wlr-randr 2>/dev/null | awk '
        /^[^ ]/ { name=$1; enabled=0; next }
        /Enabled: yes/ { enabled=1; next }
        enabled && /current/ { split($1, m, " "); print name, m[1]; exit }')
else
    oops "wlr-randr not found; cannot change resolution."
fi
OUTPUT="${OUTPUT:-$FALLBACK_OUTPUT}"
# Never "restore" to the game mode (e.g. if a previous run was killed hard)
if [ -z "$RESTORE_MODE" ] || [ "$RESTORE_MODE" = "$GAME_MODE" ]; then
    RESTORE_MODE="$FALLBACK_RESTORE"
fi

RESTORED=0
restore_screen() {
    [ "$RESTORED" = 1 ] && return
    RESTORED=1
    # Let Wine finish shutting down so it can't grab the display again
    if command -v wineserver >/dev/null; then
        timeout 15 wineserver -w 2>/dev/null
    fi
    say "Restoring $OUTPUT to $RESTORE_MODE"
    wlr-randr --output "$OUTPUT" --mode "$RESTORE_MODE" >>"$LOG" 2>&1 \
        || wlr-randr --output "$OUTPUT" --preferred >>"$LOG" 2>&1
    # Tidy old logs
    ls -1t "$LOG_DIR"/stbc-*.log 2>/dev/null | tail -n +$((KEEP_LOGS + 1)) | xargs -r rm -f
}
trap restore_screen EXIT
trap 'exit 130' INT TERM HUP

# --- go ----------------------------------------------------------------------
say "Game:   $GAME_EXE"
say "Screen: $OUTPUT  $RESTORE_MODE -> $GAME_MODE"
say "Prefix: $WINEPREFIX"
say "Audio:  PULSE_LATENCY_MSEC=$PULSE_LATENCY_MSEC"
wlr-randr --output "$OUTPUT" --mode "$GAME_MODE" >>"$LOG" 2>&1 \
    || oops "Could not switch $OUTPUT to $GAME_MODE (starting anyway)"
sleep 1   # give the TV a moment to resync

cd "$GAME_DIR" || exit 1
wine stbc.exe >>"$LOG" 2>&1
STATUS=$?
say "Game exited with code $STATUS"
exit "$STATUS"
