#!/usr/bin/env python3
"""Set up Bridge Commander: Remastered as a second copy of the game.

Usage: python3 setup-remastered.py [path/to/mod.zip]

Reads ~/.wine-stbc and never changes it. Creates:
  ~/.wine-stbc-remastered                               the modded copy
  ~/bin/stbc-remastered-launch.sh                       its launcher
  ~/.local/share/applications/stbc-remastered.desktop   its menu entry
Delete those three to undo everything.
"""
import hashlib, os, re, shutil, struct, subprocess, sys, zipfile
from pathlib import Path

HOME = Path.home()
SRC = HOME / ".wine-stbc"
DST = HOME / ".wine-stbc-remastered"
TMP = HOME / ".wine-stbc-remastered.partial"
BASE_LAUNCHER = HOME / "bin/stbc-launch.sh"
LAUNCHER = HOME / "bin/stbc-remastered-launch.sh"
DESKTOP = HOME / ".local/share/applications/stbc-remastered.desktop"
# v1.2 as listed by GameFront
KNOWN_SHA256 = "bfbfa402b49f1dce51fe88aa7c0564acd7bffdea5de5804a66369809debd3634"
REPLACED = ("data", "scripts", "sfx")
GB = 1024 ** 3


def stop(msg):
    sys.exit(f"\nSTOPPED: {msg}\nYour original game has not been changed.")


def child(folder, name):
    """Find name in folder ignoring upper/lower case, as Windows does."""
    if folder.is_dir():
        for p in folder.iterdir():
            if p.name.lower() == name.lower():
                return p
    return folder / name


def find_zip(given=None):
    if given:
        z = Path(given).expanduser()
    else:
        found = [p for p in (HOME / "Downloads").glob("*")
                 if p.suffix.lower() == ".zip" and "remaster" in p.name.lower()]
        if not found:
            stop("no Remastered .zip found in ~/Downloads. Is the download finished?")
        if len(found) > 1:
            stop("several Remastered zips found. Add the right one to the command:\n  "
                 + "\n  ".join(map(str, found)))
        z = found[0]
    if not z.is_file():
        stop(f"{z} does not exist.")
    if not zipfile.is_zipfile(z):
        stop(f"{z.name} is not a complete zip file. Try downloading it again.")
    return z


def plan(zf):
    """Return [(zip entry, path parts below the mod's own top folder)]."""
    files = []
    for i in zf.infolist():
        name = i.filename.replace("\\", "/")
        if name.endswith("/"):
            continue
        parts = [p for p in name.split("/") if p not in ("", ".")]
        if ".." in parts or name.startswith("/") or ":" in name:
            stop(f"the zip contains an unsafe path: {i.filename}")
        files.append((i, parts))
    children = {}
    for _, parts in files:
        for n in range(len(parts) - 1):
            children.setdefault(tuple(parts[:n]), set()).add(parts[n].lower())
    roots = [k for k, v in children.items() if set(REPLACED) <= v]
    if not roots:
        stop("could not find the mod's data, scripts and sfx folders in the zip.")
    root = min(roots, key=len)
    return [(i, p[len(root):]) for i, p in files if tuple(p[:len(root)]) == root]


def set_4gb_flag(exe):
    """Set the 'large address aware' bit, which is all the 4GB patch does."""
    with open(exe, "r+b") as f:
        if f.read(2) != b"MZ":
            stop("stbc.exe is not a Windows program.")
        f.seek(0x3C)
        pe = struct.unpack("<I", f.read(4))[0]
        f.seek(pe)
        if f.read(4) != b"PE\0\0":
            stop("stbc.exe has an unexpected layout.")
        f.seek(pe + 22)
        flags = struct.unpack("<H", f.read(2))[0]
        f.seek(pe + 22)
        f.write(struct.pack("<H", flags | 0x20))


def fix_zoom_keys(game):
    """Stop = and - from changing ship speed as well as zooming, which cancels tactical orders."""
    f = child(child(game, "scripts"), "KeyboardBinding.py")
    if not f.is_file():
        return False
    lines = f.read_bytes().splitlines(keepends=True)
    kept = [l for l in lines
            if not re.match(rb"\s*App\.g_kKeyboardBinding\.BindKey\((61|45), "
                            rb"App\.TGKeyboardEvent\.\w+, (8389083|8389084),", l)]
    if len(kept) == len(lines):
        return False
    f.with_name("KeyboardBinding.before-zoom-fix").write_bytes(b"".join(lines))
    f.write_bytes(b"".join(kept))
    return True


def add_mod(zf, files, game):
    """Replace the game's data, scripts and sfx with the mod's. Return the files kept as they were."""
    for name in REPLACED:
        old = child(game, name)
        if old.is_dir():
            shutil.rmtree(old)

    print(f"Adding the mod ({len(files)} files)...")
    skipped, cache = [], {}
    for info, parts in files:
        folder = game
        for n, part in enumerate(parts[:-1]):
            key = tuple(x.lower() for x in parts[:n + 1])
            if key not in cache:
                cache[key] = child(folder, part)
                cache[key].mkdir(exist_ok=True)
            folder = cache[key]
        target = folder / parts[-1]
        if len(parts) == 1:
            target = child(game, parts[-1])
            # Keep the working screen settings, and the known stbc.exe and DLLs
            if target.exists() and target.suffix.lower() in (".cfg", ".exe", ".dll"):
                skipped.append(parts[-1])
                target = target.with_name(target.name + ".from-mod")
        with zf.open(info) as a, open(target, "wb") as b:
            shutil.copyfileobj(a, b, 1 << 20)
    return skipped


def write_launcher():
    LAUNCHER.write_text(
        "#!/usr/bin/env bash\n"
        "# Starts the Remastered copy using the normal Bridge Commander launcher\n"
        'export WINEPREFIX="$HOME/.wine-stbc-remastered"\n'
        'exec bash "$HOME/bin/stbc-launch.sh"\n')
    LAUNCHER.chmod(0o755)
    DESKTOP.parent.mkdir(parents=True, exist_ok=True)
    DESKTOP.write_text(
        "[Desktop Entry]\nType=Application\nName=Bridge Commander Remastered\n"
        f"Exec={LAUNCHER}\nIcon=applications-games\nTerminal=false\n"
        "Categories=Game;\nStartupNotify=false\n")


def check_version(z):
    h = hashlib.sha256()
    with open(z, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    if h.hexdigest() == KNOWN_SHA256:
        print("Checksum: matches GameFront's v1.2 file")
    else:
        print(f"Checksum: differs from GameFront's v1.2 file ({h.hexdigest()})")
        print("          Expected if it came from ModDB or Nexus.")


def main():
    if DST.exists():
        stop(f"{DST} already exists. To start over, delete it first:\n  rm -rf {DST}")
    if not BASE_LAUNCHER.is_file():
        stop(f"{BASE_LAUNCHER} is missing.")
    if 'WINEPREFIX="${WINEPREFIX:-' not in BASE_LAUNCHER.read_text():
        stop(f"{BASE_LAUNCHER} is a different version from the one expected.")
    exes = [p for p in (SRC / "drive_c").rglob("*") if p.name.lower() == "stbc.exe"]
    if len(exes) != 1:
        stop(f"expected one stbc.exe in {SRC}, found {len(exes)}.")

    z = find_zip(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"Mod file: {z}")
    check_version(z)

    with zipfile.ZipFile(z) as zf:
        files = plan(zf)
        used = sum(p.lstat().st_size for p in SRC.rglob("*") if not p.is_dir())
        need = used + sum(i.file_size for i, _ in files) + GB
        if shutil.disk_usage(HOME).free < need:
            stop(f"not enough free space, about {need / GB:.1f} GB is needed.")

        # A copy taken while Wine is running could be incomplete
        try:
            subprocess.run(["wineserver", "-w"], timeout=20, check=False,
                           env={**os.environ, "WINEPREFIX": str(SRC)})
        except subprocess.TimeoutExpired:
            stop("the game still seems to be running. Close it and try again.")
        except FileNotFoundError:
            stop("Wine was not found.")

        if TMP.exists():
            shutil.rmtree(TMP)
        print("Copying the game...")
        shutil.copytree(SRC, TMP, symlinks=True)
        game = TMP / exes[0].relative_to(SRC).parent

        # Old saves refer to the original scripts and ships
        saves = child(game, "saves")
        if saves.is_dir():
            saves.rename(game / "saves-original-game")
            saves.mkdir()
        skipped = add_mod(zf, files, game)
        set_4gb_flag(game / exes[0].name)
        zoom_fixed = fix_zoom_keys(game)

    write_launcher()
    TMP.rename(DST)

    # Wine can't read the Pi's graphics memory size and assumes 128 MB. The mod's textures
    # don't fit in that, so the game reloads them all the time and drops to about 5 fps.
    try:
        ok = subprocess.run(
            ["wine", "reg", "add", r"HKCU\Software\Wine\AppDefaults\stbc.exe\Direct3D",
             "/v", "VideoMemorySize", "/d", "1024", "/f"],
            env={**os.environ, "WINEPREFIX": str(DST)},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    except OSError:
        ok = False
    print("Graphics memory setting: " + ("1024 MB" if ok else "FAILED, expect heavy stutter"))

    print("Zoom keys: " + ("= and - now only zoom" if zoom_fixed
                           else "nothing to fix yet, run fix-zoom-keys.py if zooming cancels orders"))
    if skipped:
        print("Kept your version, saved the mod's as *.from-mod: " + ", ".join(skipped))
    cfg = child(DST / exes[0].relative_to(SRC).parent, "options.cfg")
    if cfg.is_file():
        for line in cfg.read_text(errors="replace").splitlines():
            if line.startswith(("Display Width", "Display Height")):
                print("Setting: " + line)
    print("\nDONE. Start it from Menu > Games > Bridge Commander Remastered.")


if __name__ == "__main__":
    main()
