#!/usr/bin/env python3
"""Remove what install.py set up, to free the space or to start from nothing again.

Usage: python3 uninstall.py

It shows what it found and asks before each part:
  1. the Remastered game, older copies of it, its launchers and its logs
  2. Wine and Box64, and Pi-Apps if you don't use it for anything else
  3. the 4K page size kernel setting

It never touches your Downloads folder, USB drives or an original game in ~/.wine-stbc.
"""
import os, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
import install
from install import CONFIG, HOME, KERNEL, MANAGE, output, reboot, step, stop, write_config, yes

GB = 1024 ** 3
SHORTCUTS = HOME / ".local/share/applications"
BUILDS = (".wine-stbc-remastered", ".wine-stbc-remastered.partial", "stbc-fresh-build")
EXTRAS = (".local/share/stbc-remastered", "stbc-logs", "stbc-log.txt")


def size(top):
    if top.is_symlink() or not top.is_dir():
        return top.lstat().st_size
    return sum(os.lstat(os.path.join(d, f)).st_size for d, _, fs in os.walk(top) for f in fs)


def remove(p):
    if p.is_dir() and not p.is_symlink():
        shutil.rmtree(p)                              # doesn't follow links out of the folder
    else:
        p.unlink()


def offer(title, paths, question):
    """List paths and delete them if the answer is yes. Return True if they're gone."""
    paths = [p for p in paths if os.path.lexists(p)]
    if not paths:
        print(f"{title}: nothing found.")
        return True
    print(f"{title}:")
    for p in paths:
        print(f"  {size(p) / GB:6.2f} GB  {p}")
    if not yes(question):
        print("Kept.")
        return False
    for p in paths:
        remove(p)
    print("Deleted.")
    return True


def games():
    original = HOME / ".wine-stbc"
    paths = [HOME / n for n in BUILDS] + sorted(HOME.glob("stbc-remastered-old-*"))
    paths += [HOME / n for n in EXTRAS] + [SHORTCUTS / "stbc-remastered.desktop"]
    paths += sorted((HOME / "bin").glob("stbc-remastered-launch.sh*"))
    if original.exists():
        print(f"{original} is the original game. It stays. To move it to a USB drive, use archive-original.py.\n")
    else:
        paths += sorted((HOME / "bin").glob("stbc-launch.sh*")) + [SHORTCUTS / "stbc.desktop"]
    if (HOME / "stbc-set-aside").exists():
        print("~/stbc-set-aside stays too, because it may hold your original saves.\n")
    offer("Bridge Commander Remastered", paths, "Delete all of these, saves included?")


def programs():
    if not any(shutil.which(c) for c in ("wine", "box64")) and not MANAGE.is_file():
        print("Not installed.")
        return
    if not MANAGE.is_file():
        print("Wine or Box64 is installed, but Pi-Apps isn't, so this can't remove them. They stay.")
        return
    here = [app for app, command in (("Wine (x64)", "wine"), ("Box64", "box64")) if shutil.which(command)]
    if here:
        remove_programs(here)
        if any(shutil.which(c) for c in ("wine", "box64")):
            return
    remove_leftovers()


def remove_programs(here):
    others = sorted(p for p in HOME.glob(".wine*") if p.is_dir())
    if others:
        print("NOTE: these Wine folders are still here, and programs in them won't start without Wine:\n  "
              + "\n  ".join(map(str, others)))
    if not yes(f"Uninstall {' and '.join(here)}?"):
        print("Kept.")
        return
    for app in here:
        if subprocess.run([str(MANAGE), "uninstall", app], cwd=HOME).returncode:
            stop(f"Pi-Apps couldn't uninstall {app}. Look at its messages above.")
    left = [c for c in ("wine", "box64") if shutil.which(c)]
    if left:
        stop(f"these are still installed: {', '.join(left)}.")
    print()


def remove_leftovers():
    default = HOME / ".wine"
    if default.is_dir():
        found = {p.name for d in ("Program Files", "Program Files (x86)", "GOG Games")
                 for p in (default / "drive_c" / d).glob("*") if p.is_dir()}
        usual = {"Common Files", "Internet Explorer", "Windows Media Player", "Windows NT"}
        print("Programs in it: " + (", ".join(sorted(found - usual)) or "none beyond what Wine comes with"))
        offer("Wine's default folder", [default], "Delete it?")
        print()

    folder = MANAGE.parent
    status = folder / "data/status"
    apps = sorted(p.name for p in status.glob("*") if p.is_file() and p.read_text().strip() == "installed") \
        if status.is_dir() else []
    if apps:
        print("Pi-Apps stays, because you also installed these with it: " + ", ".join(apps))
    elif yes("Uninstall Pi-Apps too?"):
        subprocess.run([str(folder / "uninstall")], cwd=HOME)
        shutil.rmtree(folder)
        print("Deleted.")
    else:
        print("Kept.")


def kernel():
    if not CONFIG.is_file() or KERNEL not in CONFIG.read_text().splitlines():
        print("Not set.")
        return
    if shutil.which("wine"):
        print("Kept, because Wine is still installed and needs it.")
        return
    if not yes("Go back to the Pi's normal kernel? Only needed if you want to test the whole setup. It needs a reboot."):
        print("Kept.")
        return
    lines = CONFIG.read_text().split("\n")
    if not write_config("\n".join(l for l in lines if l != KERNEL)):
        stop(f"couldn't change {CONFIG}. The old one is saved next to it as config.txt.before-stbc.")
    reboot("The normal kernel starts after a reboot.")


def main():
    if len(sys.argv) > 1:
        sys.exit(__doc__)
    if os.getuid() == 0:
        stop("run this without sudo.")
    for d in Path("/proc").glob("[0-9]*/comm"):
        try:
            if d.read_text().strip().lower() in ("stbc.exe", "wineserver"):
                stop("the game or another Windows program is still running. Close it, wait ten seconds "
                     "and try again. Nothing was changed.")
        except OSError:
            pass
    step("Files for setting it up again")
    folder = install.downloads_folder()
    for title, test in (("Game installer", install.is_game), ("Mod", install.is_mod)):
        found = [p.name for p in folder.glob("*") if test(p) and install.size(p)] if folder.is_dir() else []
        print(f"{title}: " + (", ".join(found) or f"NOT in {folder}, so you'd have to download it again"))
    step("The game")
    games()
    step("Wine, Box64 and Pi-Apps")
    programs()
    step("The 4K page size kernel")
    kernel()
    print("\nDONE.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped.")
