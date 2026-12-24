#!/usr/bin/env bash
# pi5-sysinfo.sh - Read-only system report for the STBC-on-Pi-5 project
# (Star Trek: Bridge Commander via Box64 + Wine on Raspberry Pi OS Trixie).
#
# Usage:   bash pi5-sysinfo.sh [output-file]
# Default: ~/pi5-sysinfo-YYYYMMDD-HHMMSS.txt
#
# Changes nothing on the system. Needs no sudo. Missing tools are reported
# as "not found" instead of stopping the script.

set -u
export LC_ALL=C

OUT="${1:-$HOME/pi5-sysinfo-$(date +%Y%m%d-%H%M%S).txt}"

have() { command -v "$1" >/dev/null 2>&1; }

section() {
  printf '\n==================================================================\n'
  printf '== %s\n' "$1"
  printf '==================================================================\n'
}

# kv "Label" "value"
kv() { printf '%-26s %s\n' "$1:" "${2:-<none>}"; }

# run "Label" cmd args...   -> prints output, or a note if the tool is missing
run() {
  local label="$1"; shift
  printf -- '--- %s\n' "$label"
  if ! have "$1"; then
    printf '    (%s not found)\n' "$1"
    return
  fi
  local out
  out="$(timeout 15 "$@" 2>&1)" || true
  if [ -z "$out" ]; then printf '    (no output)\n'; else printf '%s\n' "$out" | sed 's/^/    /'; fi
}

# show_file "Label" path  -> prints a file if readable
show_file() {
  printf -- '--- %s (%s)\n' "$1" "$2"
  if [ -r "$2" ]; then sed 's/^/    /' "$2"; else printf '    (not readable / not present)\n'; fi
}

# first line of "cmd --version", or "not found"
ver() {
  if have "$1"; then
    timeout 10 "$@" 2>&1 | head -n 1
  else
    echo "not found"
  fi
}

report() {

section "Report header"
kv "Generated" "$(date -Is)"
kv "Hostname" "$(hostname)"
kv "User" "$(id -un) (uid $(id -u))"
kv "Groups" "$(id -nG)"
kv "Uptime" "$(uptime -p 2>/dev/null || uptime)"

# -------------------------------------------------------------------------
section "OS, kernel and page size"
if [ -r /etc/os-release ]; then
  . /etc/os-release
  kv "OS" "${PRETTY_NAME:-?}"
  kv "Debian codename" "${VERSION_CODENAME:-?}"
fi
[ -r /etc/debian_version ] && kv "Debian version" "$(cat /etc/debian_version)"
[ -r /etc/rpi-issue ] && kv "RPi image build" "$(head -n 1 /etc/rpi-issue)"
kv "Kernel" "$(uname -r)"
kv "Kernel build" "$(uname -v)"
kv "Architecture (uname -m)" "$(uname -m)"
have dpkg && kv "dpkg architecture" "$(dpkg --print-architecture)"
kv "Userland bitness" "$(getconf LONG_BIT 2>/dev/null) bit"
PAGESIZE="$(getconf PAGESIZE 2>/dev/null)"
kv "Page size" "${PAGESIZE:-?} bytes"
case "$PAGESIZE" in
  16384) echo "    NOTE: 16K page kernel (Pi 5 default, kernel_2712.img). Box64 works, but some"
         echo "          Wine/x86 games need 4K pages. If STBC crashes, try kernel=kernel8.img." ;;
  4096)  echo "    NOTE: 4K page kernel in use (most compatible with Box64/Wine)." ;;
esac

CONFIG=""
for f in /boot/firmware/config.txt /boot/config.txt; do
  [ -r "$f" ] && { CONFIG="$f"; break; }
done
if [ -n "$CONFIG" ]; then
  kv "config.txt location" "$CONFIG"
  KLINE="$(grep -E '^[[:space:]]*kernel=' "$CONFIG" | tail -n 1)"
  kv "kernel= in config.txt" "${KLINE:-<not set - firmware default (kernel_2712.img on Pi 5)>}"
  echo "--- Active (non-comment) config.txt lines"
  grep -vE '^[[:space:]]*(#|$)' "$CONFIG" | sed 's/^/    /'
else
  kv "config.txt" "not found"
fi
[ -r /boot/firmware/cmdline.txt ] && show_file "Kernel command line file" /boot/firmware/cmdline.txt
show_file "Running kernel command line" /proc/cmdline
echo "--- Kernel images in /boot/firmware"
if compgen -G '/boot/firmware/kernel*.img' >/dev/null; then ls -l /boot/firmware/kernel*.img | sed 's/^/    /'; else echo "    (none found)"; fi

# -------------------------------------------------------------------------
section "Hardware: model, CPU, RAM"
[ -r /proc/device-tree/model ] && kv "Model" "$(tr -d '\0' < /proc/device-tree/model)"
REV="$(awk -F': ' '/^Revision/{print $2}' /proc/cpuinfo 2>/dev/null)"
kv "Board revision" "${REV:-?}"
SERIAL="$(awk -F': ' '/^Serial/{print $2}' /proc/cpuinfo 2>/dev/null)"
[ -n "$SERIAL" ] && kv "Serial (last 4)" "...${SERIAL: -4}"
if have lscpu; then
  lscpu | grep -E '^(Model name|CPU\(s\)|CPU max MHz|CPU min MHz|Flags)' | sed 's/^/    /'
else
  echo "    (lscpu not found)"
fi
echo "--- Memory"
free -h 2>/dev/null | sed 's/^/    /'
show_file "Swap devices" /proc/swaps
[ -r /etc/dphys-swapfile ] && grep -vE '^[[:space:]]*(#|$)' /etc/dphys-swapfile | sed 's/^/    dphys: /'
have zramctl && run "zram" zramctl

# -------------------------------------------------------------------------
section "Storage: NVMe, PCIe, boot order"
run "Block devices" lsblk -o NAME,MODEL,SIZE,TYPE,FSTYPE,MOUNTPOINTS,TRAN
kv "Root filesystem device" "$(findmnt -no SOURCE / 2>/dev/null)"
kv "Boot filesystem device" "$(findmnt -no SOURCE /boot/firmware 2>/dev/null)"
for n in /sys/class/nvme/nvme*; do
  [ -d "$n" ] || continue
  echo "--- $(basename "$n")"
  for a in model firmware_rev; do
    [ -r "$n/$a" ] && printf '    %-14s %s\n' "$a:" "$(tr -s ' ' < "$n/$a")"
  done
  PCIDEV="$(readlink -f "$n/device" 2>/dev/null)"
  if [ -n "$PCIDEV" ] && [ -r "$PCIDEV/current_link_speed" ]; then
    printf '    %-14s %s (x%s)\n' "link now:" "$(cat "$PCIDEV/current_link_speed")" "$(cat "$PCIDEV/current_link_width" 2>/dev/null)"
    printf '    %-14s %s (x%s)\n' "link max:" "$(cat "$PCIDEV/max_link_speed")" "$(cat "$PCIDEV/max_link_width" 2>/dev/null)"
    echo "    (2.5 GT/s = PCIe Gen 1, 5.0 GT/s = Gen 2, 8.0 GT/s = Gen 3)"
  fi
done
compgen -G '/sys/class/nvme/nvme*' >/dev/null || echo "    No NVMe controller visible in /sys/class/nvme"
if [ -n "$CONFIG" ]; then
  echo "--- PCIe settings in config.txt"
  grep -iE 'pcie|nvme' "$CONFIG" | grep -vE '^[[:space:]]*#' | sed 's/^/    /' \
    || echo "    (none - Gen 2 default; dtparam=pciex1_gen=3 enables Gen 3)"
fi
have lspci && run "PCI devices" lspci
echo "--- Bootloader EEPROM"
if have rpi-eeprom-config; then
  timeout 15 rpi-eeprom-config 2>&1 | sed 's/^/    /'
  BO="$(timeout 15 rpi-eeprom-config 2>/dev/null | awk -F= '/^BOOT_ORDER/{print $2}')"
  [ -n "$BO" ] && echo "    BOOT_ORDER=$BO  (read right to left: 1=SD 4=USB 6=NVMe 2=network f=restart)"
else
  echo "    (rpi-eeprom-config not found)"
fi
have rpi-eeprom-update && run "EEPROM update status" rpi-eeprom-update
have vcgencmd && run "Bootloader version" vcgencmd bootloader_version

# -------------------------------------------------------------------------
section "Temperature, throttling, clocks, power"
if have vcgencmd; then
  kv "SoC temp" "$(vcgencmd measure_temp 2>&1)"
  T="$(vcgencmd get_throttled 2>&1)"
  kv "Throttle state" "$T"
  HEX="${T#*=}"
  if [[ "$HEX" =~ ^0x[0-9a-fA-F]+$ ]]; then
    V=$((HEX))
    if [ "$V" -eq 0 ]; then
      echo "    OK: no undervoltage or throttling since boot"
    else
      (( V & 0x1 ))     && echo "    NOW:   undervoltage detected"
      (( V & 0x2 ))     && echo "    NOW:   ARM frequency capped"
      (( V & 0x4 ))     && echo "    NOW:   currently throttled"
      (( V & 0x8 ))     && echo "    NOW:   soft temperature limit active"
      (( V & 0x10000 )) && echo "    SINCE BOOT: undervoltage has occurred"
      (( V & 0x20000 )) && echo "    SINCE BOOT: ARM frequency capping has occurred"
      (( V & 0x40000 )) && echo "    SINCE BOOT: throttling has occurred"
      (( V & 0x80000 )) && echo "    SINCE BOOT: soft temperature limit has occurred"
    fi
  fi
  for c in arm core v3d isp hevc; do
    kv "Clock $c" "$(vcgencmd measure_clock $c 2>&1)"
  done
  for v in core sdram_c sdram_i sdram_p; do
    kv "Volt $v" "$(vcgencmd measure_volts $v 2>&1)"
  done
  kv "GPU memory split" "$(vcgencmd get_mem gpu 2>&1)"
  echo "--- PMIC power readings (pmic_read_adc)"
  timeout 10 vcgencmd pmic_read_adc 2>&1 | grep -E 'EXT5V|VDD_CORE' | sed 's/^/    /'
  echo "--- Firmware config (power/fan/overclock related)"
  timeout 10 vcgencmd get_config int 2>&1 | grep -Ei 'arm_freq|gpu_freq|over_voltage|usb_max_current|fan|temp|total_mem|pciex' | sed 's/^/    /'
  run "Firmware version" vcgencmd version
else
  echo "    (vcgencmd not found)"
fi
for z in /sys/class/thermal/thermal_zone*/temp; do
  [ -r "$z" ] && kv "$(basename "$(dirname "$z")")" "$(( $(cat "$z") / 1000 )) C"
done
CPUF=/sys/devices/system/cpu/cpu0/cpufreq
if [ -d "$CPUF" ]; then
  kv "CPU governor" "$(cat $CPUF/scaling_governor 2>/dev/null)"
  kv "CPU freq now/min/max" "$(cat $CPUF/scaling_cur_freq 2>/dev/null) / $(cat $CPUF/scaling_min_freq 2>/dev/null) / $(cat $CPUF/scaling_max_freq 2>/dev/null) kHz"
fi
FAN="$(ls /sys/devices/platform/cooling_fan/hwmon/*/fan1_input 2>/dev/null | head -n 1)"
[ -n "$FAN" ] && kv "Fan speed" "$(cat "$FAN") RPM"
if [ -r /proc/device-tree/chosen/power/max_current ]; then
  MC=$(od -An -tu4 --endian=big /proc/device-tree/chosen/power/max_current 2>/dev/null | tr -d ' ')
  kv "PSU max current (PD)" "${MC:-?} mA  (5000 = official 27W PSU)"
fi
kv "Load average" "$(cut -d' ' -f1-3 /proc/loadavg)"

# -------------------------------------------------------------------------
section "Display session"
kv "XDG_SESSION_TYPE" "${XDG_SESSION_TYPE:-<unset>}"
kv "XDG_CURRENT_DESKTOP" "${XDG_CURRENT_DESKTOP:-<unset>}"
kv "WAYLAND_DISPLAY" "${WAYLAND_DISPLAY:-<unset>}"
kv "DISPLAY" "${DISPLAY:-<unset>}"
echo "--- Compositor / window manager processes"
ps -eo comm= 2>/dev/null | grep -E '^(labwc|wayfire|Xwayland|Xorg|openbox|lxsession|lxpanel|wf-panel-pi|mutter|kwin)' | sort -u | sed 's/^/    /' || echo "    (none matched)"
if [ -r /etc/lightdm/lightdm.conf ]; then
  echo "--- LightDM session setting"
  grep -E '^(user-session|autologin-session|autologin-user)' /etc/lightdm/lightdm.conf | sed 's/^/    /'
fi
have wlr-randr && run "Outputs (wlr-randr)" wlr-randr
have xrandr && [ -n "${DISPLAY:-}" ] && run "Outputs (xrandr)" xrandr --current
echo "--- DRM connectors"
for c in /sys/class/drm/card*-*; do
  [ -r "$c/status" ] || continue
  printf '    %-28s %s  %s\n' "$(basename "$c")" "$(cat "$c/status")" "$(head -n 1 "$c/modes" 2>/dev/null)"
done

# -------------------------------------------------------------------------
section "GPU, Mesa, OpenGL, Vulkan"
echo "--- DRM devices"
ls -l /dev/dri/ 2>/dev/null | sed 's/^/    /' || echo "    (no /dev/dri)"
if have dpkg-query; then
  echo "--- Mesa packages"
  dpkg-query -W -f='    ${Package} ${Version} ${Architecture}\n' \
    'libgl1-mesa-dri*' 'mesa-vulkan-drivers*' 'libegl-mesa0*' 'libglx-mesa0*' 'mesa-utils*' 'vulkan-tools*' 2>/dev/null \
    || echo "    (none matched)"
fi
if have glxinfo; then
  echo "--- glxinfo -B"
  timeout 15 glxinfo -B 2>&1 | grep -E 'renderer|OpenGL (core|compat|ES)?.*version|direct rendering|Accelerated|Video memory|Device' | sed 's/^/    /'
else
  echo "    glxinfo not found (sudo apt install mesa-utils to get it)"
fi
have es2_info && { echo "--- es2_info"; timeout 15 es2_info 2>&1 | grep -E 'GL_VERSION|GL_RENDERER' | sed 's/^/    /'; }
if have vulkaninfo; then
  echo "--- vulkaninfo --summary"
  timeout 20 vulkaninfo --summary 2>&1 | grep -E 'Vulkan Instance Version|apiVersion|driverName|driverInfo|deviceName|deviceType' | sed 's/^/    /'
else
  echo "    vulkaninfo not found (sudo apt install vulkan-tools to get it)"
fi
have glmark2-es2-wayland && kv "glmark2" "glmark2-es2-wayland installed"

# -------------------------------------------------------------------------
section "Audio"
have pactl && run "Audio server" sh -c "pactl info | grep -E 'Server Name|Server Version|Default Sink|Default Source'"
have wpctl && run "PipeWire status (wpctl)" wpctl status
have aplay && run "ALSA playback devices" aplay -l
have pactl && run "Sinks" pactl list short sinks

# -------------------------------------------------------------------------
section "Box64 / Box86 / Wine / Pi-Apps"
kv "box64" "$(command -v box64 || echo 'not found')"
have box64 && kv "box64 version" "$(timeout 10 box64 -v 2>&1 | grep -m1 -i 'box64')"
kv "box86" "$(command -v box86 || echo 'not found')"
have box86 && kv "box86 version" "$(timeout 10 box86 -v 2>&1 | grep -m1 -i 'box86')"
for w in wine wine64 winecfg wineserver winetricks; do
  kv "$w" "$(command -v $w || echo 'not found')"
done
have wine && kv "wine --version" "$(timeout 20 wine --version 2>&1 | tail -n 1)"
have winetricks && kv "winetricks --version" "$(timeout 20 winetricks --version 2>&1 | tail -n 1)"
[ -d "$HOME/wine" ] && kv "~/wine (Pi-Apps Wine dir)" "present"
echo "--- Box64 config files"
for f in /etc/box64.box64rc "$HOME/.box64rc" /etc/box86.box86rc "$HOME/.box86rc"; do
  [ -e "$f" ] && printf '    %s (%s bytes)\n' "$f" "$(stat -c %s "$f")"
done
env | grep -E '^(BOX64|BOX86|WINE)' | sed 's/^/    env: /'
echo "--- Wine prefixes found under \$HOME"
find "$HOME" -maxdepth 3 -name system.reg -path '*/*' 2>/dev/null | while read -r reg; do
  pfx="$(dirname "$reg")"
  arch="$(grep -m1 '^#arch=' "$reg" 2>/dev/null | cut -d= -f2)"
  printf '    %s  (arch=%s, size=%s)\n' "$pfx" "${arch:-?}" "$(du -sh "$pfx" 2>/dev/null | cut -f1)"
done
if [ -d "$HOME/pi-apps" ]; then
  kv "Pi-Apps" "installed at ~/pi-apps"
  [ -d "$HOME/pi-apps/.git" ] && have git && kv "Pi-Apps commit" "$(git -C "$HOME/pi-apps" log -1 --format='%h %cs' 2>/dev/null)"
  echo "--- Pi-Apps installed apps"
  if [ -d "$HOME/pi-apps/data/status" ]; then
    grep -l '^installed$' "$HOME/pi-apps/data/status"/* 2>/dev/null | xargs -r -n1 basename | sed 's/^/    /'
  fi
else
  kv "Pi-Apps" "not installed"
fi
echo "--- Possible STBC install locations"
find "$HOME" -maxdepth 7 -iname 'stbc.exe' 2>/dev/null | sed 's/^/    /' | head -n 10

# -------------------------------------------------------------------------
section "Multiarch (armhf) status"
if have dpkg; then
  kv "Foreign architectures" "$(dpkg --print-foreign-architectures | tr '\n' ' ')"
  dpkg --print-foreign-architectures | grep -qx armhf \
    && echo "    armhf is enabled" \
    || echo "    armhf NOT enabled (box86 and 32-bit Wine need it on some setups)"
  kv "armhf packages installed" "$(dpkg -l 2>/dev/null | awk '$1=="ii" && $4=="armhf"' | wc -l)"
  kv "i386/amd64 packages" "$(dpkg -l 2>/dev/null | awk '$1=="ii" && ($4=="i386"||$4=="amd64")' | wc -l)"
fi
[ -e /lib/ld-linux-armhf.so.3 ] && kv "armhf loader" "/lib/ld-linux-armhf.so.3 present" || kv "armhf loader" "absent"

# -------------------------------------------------------------------------
section "Input devices"
echo "--- /proc/bus/input/devices (names)"
grep -E '^N: Name=' /proc/bus/input/devices 2>/dev/null | sed 's/^N: Name=/    /'
have lsusb && run "USB devices" lsusb
ls /dev/input/js* >/dev/null 2>&1 && kv "Joysticks" "$(ls /dev/input/js* | tr '\n' ' ')" || kv "Joysticks" "none"
kv "In 'input' group" "$(id -nG | grep -qw input && echo yes || echo no)"
have bluetoothctl && run "Paired Bluetooth devices" bluetoothctl devices Paired

# -------------------------------------------------------------------------
section "Disk space"
run "Filesystems" df -hT -x tmpfs -x devtmpfs -x squashfs -x overlay
kv "Home dir usage" "$(du -sh "$HOME" 2>/dev/null | cut -f1)"
for d in "$HOME/.wine" "$HOME/wine" "$HOME/pi-apps" "$HOME/Games" "$HOME/Downloads"; do
  [ -d "$d" ] && kv "  $d" "$(du -sh "$d" 2>/dev/null | cut -f1)"
done

# -------------------------------------------------------------------------
section "Network (brief)"
kv "IP addresses" "$(hostname -I 2>/dev/null)"
have iwgetid && kv "Wi-Fi SSID" "$(iwgetid -r 2>/dev/null)"
have nmcli && run "Connections" nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device

# -------------------------------------------------------------------------
section "Packages and updates"
have apt-cache && kv "Kernel package" "$(dpkg-query -W -f='${Package} ${Version}\n' 'linux-image-rpi-*' 2>/dev/null | tr '\n' ' ')"
if have apt; then
  UP="$(apt list --upgradable 2>/dev/null | grep -vc '^Listing')"
  kv "Upgradable packages" "$UP (from last 'apt update'; run sudo apt update to refresh)"
fi
[ -r /var/log/apt/history.log ] && kv "Last apt run" "$(grep -m1 -E '^Start-Date' <(tac /var/log/apt/history.log) | cut -d' ' -f2-)"

# -------------------------------------------------------------------------
section "Recent warnings (this boot, no sudo)"
if have journalctl; then
  timeout 20 journalctl -b -p warning -n 40 --no-pager 2>&1 | sed 's/^/    /'
  echo "    (if empty or 'no entries', you may need to be in the adm/systemd-journal group)"
fi
have dmesg && { echo "--- dmesg (tail, may need sudo)"; timeout 10 dmesg 2>&1 | grep -iE 'nvme|pcie|undervolt|throttl|v3d|error' | tail -n 20 | sed 's/^/    /'; }

section "End of report"
}

report > "$OUT" 2>&1
echo "Report written to: $OUT"
echo "Lines: $(wc -l < "$OUT")"
