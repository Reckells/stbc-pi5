#!/usr/bin/env python3
"""Make zooming in Bridge Commander: Remastered stop cancelling tactical orders.

Usage: python3 fix-zoom-keys.py [--wheel-zoom | --undo]

In the Remastered copy, = and - are set to change ship speed as well as zoom.
This removes the speed part. With --wheel-zoom the mouse wheel zooms too,
instead of changing speed. --undo restores the key settings saved by the first
run. The original game in ~/.wine-stbc is never touched.
"""
import re, shutil, sys
from pathlib import Path

ZOOM, FASTER, SLOWER = b"8389177", b"8389083", b"8389084"
BIND = re.compile(rb"^\s*App\.g_kKeyboardBinding\.BindKey\((\d+), "
                  rb"App\.TGKeyboardEvent\.(\w+), (\d+), [^\r\n]*\)\s*$")


def stop(msg):
    sys.exit(f"STOPPED: {msg} Nothing was changed.")


def game_running():
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            if any(a.endswith(b"stbc.exe") for a in p.read_bytes().lower().split(b"\0")):
                return True
        except OSError:
            pass
    return False


def main():
    args = sys.argv[1:]
    if args not in ([], ["--wheel-zoom"], ["--undo"]):
        stop("unknown option. Use --wheel-zoom, --undo or nothing.")
    if game_running():
        stop("the game is running, and it rewrites this file. Close it first.")
    root = Path.home() / ".wine-stbc-remastered" / "drive_c"
    found = [p for p in root.rglob("*") if p.name.lower() == "keyboardbinding.py"]
    if len(found) != 1:
        stop(f"expected one KeyboardBinding.py in {root}, found {len(found)}.")
    f = found[0]
    backup = f.with_name("KeyboardBinding.before-zoom-fix")

    if args == ["--undo"]:
        if not backup.exists():
            stop("there is no saved copy to restore.")
        shutil.copyfile(backup, f)
        print("Restored the key settings saved before the fix.")
        return

    out, removed, wheel, zoom = [], 0, 0, set()
    for line in f.read_bytes().splitlines(keepends=True):
        m = BIND.match(line)
        if m:
            key, state, event = m.groups()
            if key in (b"61", b"45") and event in (FASTER, SLOWER):
                removed += 1
                continue
            if key in (b"61", b"45") and event == ZOOM:
                zoom.add(key)
            if (args == ["--wheel-zoom"] and key in (b"57491", b"57492")
                    and event in (FASTER, SLOWER)):
                step = b"0.250000" if key == b"57491" else b"-0.250000"
                line = (b"\tApp.g_kKeyboardBinding.BindKey(" + key
                        + b", App.TGKeyboardEvent." + state + b", " + ZOOM
                        + b", App.KeyboardBinding.GET_FLOAT_EVENT, " + step
                        + b")\r\n")
                wheel += 1
        out.append(line)
    if len(zoom) != 2:
        stop("= and - are not both set to zoom in this file, so it isn't as expected.")
    if not removed and not wheel:
        print("Already fixed, nothing to change.")
        return
    if not backup.exists():
        shutil.copyfile(f, backup)
    f.write_bytes(b"".join(out))
    if removed:
        print("= and - now only zoom.")
    if wheel:
        print("The mouse wheel now zooms instead of changing speed.")
    print(f"Old settings saved as {backup.name}. To go back, run this with --undo.")


main()
