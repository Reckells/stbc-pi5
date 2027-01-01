#!/usr/bin/env python3
"""Switch Bridge Commander: Remastered between 1920x1080 and 1280x1024.

Usage: python3 widescreen.py          1920x1080
       python3 widescreen.py --undo   back to 1280x1024

Changes four things and nothing else:
  - Display Width and Display Height in the Remastered copy's options.cfg
  - the screen mode set by ~/bin/stbc-remastered-launch.sh
  - one line of ~/bin/stbc-launch.sh, so that it accepts a screen mode. The
    original game still starts at 1280x1024.
  - which version of the full screen videos the mod's scripts pick. At 1080
    lines or more they pick the 1080p ones, which crash: the game plays these
    videos on a 640x480 screen. The mod's own 480 versions are used instead.
"""
import re, shutil, subprocess, sys
from pathlib import Path

HOME = Path.home()
BASE = HOME / "bin/stbc-launch.sh"
REMASTERED = HOME / "bin/stbc-remastered-launch.sh"
OLD_LINE = 'GAME_MODE="1280x1024"'
NEW_LINE = 'GAME_MODE="${GAME_MODE:-1280x1024}"'

# The mod's scripts read the screen height only to choose between video versions
VIDEO_ON = re.compile(rb"(?m)^([ \t]*)resheight[ \t]*=[ \t]*App\.g_kIconManager\.GetScreenHeight[ \t]*\(\)")
VIDEO_OFF = b"resheight = 480 # widescreen fix"
VIDEO_USE = re.compile(rb"^\s*((el)?if\s*\(?\s*resheight\s*(<|>=)\s*1080\s*\)?\s*:|global\s+resheight)\s*(#.*)?$")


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


def video_edits(game, undo):
    """Return {script: new contents} and the scripts that need a look by hand."""
    edits, unknown = {}, []
    for p in sorted(game.rglob("*")):
        if p.suffix.lower() != ".py" or not p.is_file():
            continue
        data = p.read_bytes()
        code = b"\n".join(l for l in data.splitlines() if not l.lstrip().startswith(b"#"))
        if not re.search(rb"(?i)1080\.bik", code):
            continue
        if undo:
            if VIDEO_OFF in data:
                edits[p] = data.replace(VIDEO_OFF, b"resheight = App.g_kIconManager.GetScreenHeight()")
            continue
        new, n = VIDEO_ON.subn(rb"\1" + VIDEO_OFF, data)
        rest = [l for l in new.splitlines() if b"resheight" in l.split(b"#")[0] and VIDEO_OFF not in l]
        if (n or VIDEO_OFF in data) and all(VIDEO_USE.match(l) for l in rest):
            if n:
                edits[p] = new
        else:
            unknown.append(p)
    return edits, unknown


def main():
    args = sys.argv[1:]
    if args not in ([], ["--undo"]):
        stop("unknown option. Use --undo or nothing.")
    width, height = (1280, 1024) if args else (1920, 1080)
    if game_running():
        stop("the game is running, and it rewrites its settings. Close it first.")

    root = HOME / ".wine-stbc-remastered" / "drive_c"
    found = [p for p in root.rglob("*") if p.name.lower() == "options.cfg"]
    if len(found) != 1:
        stop(f"expected one options.cfg in {root}, found {len(found)}.")
    cfg = found[0]
    data = cfg.read_bytes()
    data, w = re.subn(rb"(?m)^Display Width\|\d+", b"Display Width|%d" % width, data)
    data, h = re.subn(rb"(?m)^Display Height\|\d+", b"Display Height|%d" % height, data)
    if (w, h) != (1, 1):
        stop("options.cfg doesn't have the expected width and height lines.")

    if not BASE.is_file() or not REMASTERED.is_file():
        stop("a launcher is missing from ~/bin.")
    base = BASE.read_text()
    if NEW_LINE not in base:
        if base.count(OLD_LINE) != 1:
            stop(f"{BASE} isn't the version expected.")
        base = base.replace(OLD_LINE, NEW_LINE)
    lines = [l for l in REMASTERED.read_text().splitlines() if not l.startswith("export GAME_MODE=")]
    at = next((i for i, l in enumerate(lines) if l.startswith("export WINEPREFIX=")), None)
    if at is None:
        stop(f"{REMASTERED} isn't the version expected.")
    lines.insert(at + 1, f"export GAME_MODE={width}x{height}")

    if not args:
        try:
            modes = subprocess.run(["wlr-randr"], capture_output=True, text=True).stdout
        except OSError:
            modes = ""
        if modes and not re.search(r"\b1920x1080\b", modes):
            stop("the screen doesn't list a 1920x1080 mode.")

    edits, unknown = video_edits(cfg.parent, bool(args))
    menu = [p for p in unknown if p.name.lower() == "mainmenu.py"]
    if menu:
        stop(f"{menu[0]} isn't the version expected.")

    # Keep the first version of each file
    for f in (cfg, BASE, REMASTERED, *edits):
        backup = f.with_name(f.name + ".before-widescreen")
        if not backup.exists():
            shutil.copy2(f, backup)
    BASE.write_text(base)
    REMASTERED.write_text("\n".join(lines) + "\n")
    cfg.write_bytes(data)
    for p, new in edits.items():
        p.write_bytes(new)
        print(f"Video choice {'restored' if args else 'fixed'} in {p.name}")
    for p in unknown:
        print(f"NOTE: {p.name} picks 1080p videos in a way this script doesn't know. The game may close when it plays one.")
    print(f"Remastered now runs at {width}x{height}. The original game, if you have it, stays at 1280x1024.")


main()
