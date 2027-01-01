#!/usr/bin/env python3
"""Move the original Bridge Commander, saves included, to a USB drive for storage.

Usage: python3 archive-original.py [drive folder]   move it to the drive
       python3 archive-original.py --restore FILE   bring it back from the drive

It packs ~/.wine-stbc and its menu entry into one file, because most USB drives can't
store a Wine folder as it is. Then it reads the whole file back from the drive, compares it
with the original, and asks before it deletes anything from the Pi.

The Remastered copy doesn't need the original game and isn't changed.
"""
import hashlib, os, shutil, stat, subprocess, sys, tarfile, time
from pathlib import Path

HOME = Path.home()
GAME = ".wine-stbc"
ITEMS = (GAME, "bin/stbc-launch.sh", ".local/share/applications/stbc.desktop")
DELETED = (GAME, ".local/share/applications/stbc.desktop")    # Remastered uses the launcher too
GB = 1024 ** 3


def stop(msg):
    sys.exit(f"\nSTOPPED: {msg}")


def need_closed():
    try:
        subprocess.run(["wineserver", "-w"], timeout=20, env={**os.environ, "WINEPREFIX": str(HOME / GAME)})
    except subprocess.TimeoutExpired:
        stop("the game still seems to be running. Close it and try again. Nothing was changed.")
    except FileNotFoundError:
        pass


def find_drive(given):
    if given:
        drive = Path(given).expanduser().resolve()
        if not drive.is_dir():
            stop(f"{drive} isn't a folder.")
    else:
        found = [d for root in (Path("/media") / HOME.name, Path("/run/media") / HOME.name) if root.is_dir()
                 for d in root.iterdir() if os.path.ismount(d)]
        if not found:
            stop("no USB drive found. Plug it in, open it in the file manager, and try again.")
        if len(found) > 1:
            stop("several drives found. Add the right one to the command:\n"
                 + "\n".join(f'  "{d}"' for d in found))
        drive = found[0]
    if drive.stat().st_dev == HOME.stat().st_dev:
        stop(f"{drive} is on the same drive as your home folder, not on a USB drive.")
    return drive


def entries():
    """Return {name: path} for everything to store, without following links."""
    out = {}
    for item in ITEMS:
        top = HOME / item
        if not os.path.lexists(top):
            continue
        out[item] = top
        if top.is_dir() and not top.is_symlink():
            for folder, dirs, files in os.walk(top):
                for n in dirs + files:
                    p = Path(folder) / n
                    out[str(p.relative_to(HOME))] = p
    return out


def describe(mode, link, stream):
    """What must match between the Pi and the drive for one entry."""
    if stat.S_ISLNK(mode):
        return "link", link
    if stat.S_ISDIR(mode):
        return "folder", ""
    h = hashlib.sha256()
    while b := stream.read(1 << 20):
        h.update(b)
    return "file", h.hexdigest()


def on_pi(p):
    mode = p.lstat().st_mode
    if stat.S_ISREG(mode):
        with open(p, "rb") as f:
            return describe(mode, "", f)
    return describe(mode, os.readlink(p) if stat.S_ISLNK(mode) else "", None)


def check(archive, wanted):
    """Read the archive back and compare every entry with the one on the Pi. Return the problems."""
    left, bad = dict(wanted), []
    with tarfile.open(archive, "r|gz") as tar:
        for m in tar:
            p = left.pop(m.name, None)
            if p is None:
                bad.append(f"unexpected: {m.name}")
                continue
            there = (("link", m.linkname) if m.issym() else ("folder", "") if m.isdir()
                     else describe(stat.S_IFREG, "", tar.extractfile(m)))
            if there != on_pi(p):
                bad.append(f"different: {m.name}")
    return bad + [f"missing: {n}" for n in left]


def archive_game(given):
    if not (HOME / GAME).is_dir():
        stop(f"there is no original game in ~/{GAME}.")
    if (HOME / "stbc-set-aside" / GAME).exists():
        stop("your working games and saves are still in ~/stbc-set-aside from the fresh build test, so "
             f"~/{GAME} isn't the copy with your saves.\nRun this first: python3 ~/Downloads/fresh-test.py put-back")
    drive = find_drive(given)
    need_closed()
    wanted = entries()
    odd = [n for n, p in wanted.items() if not (p.is_symlink() or p.is_dir() or p.is_file())]
    for n in odd:                                     # sockets and the like can't be stored
        del wanted[n]
    saves = [p for p in wanted.values() if p.is_file() and "saves" in [x.lower() for x in p.relative_to(HOME).parts[:-1]]]
    total = sum(p.lstat().st_size for p in wanted.values() if p.is_file() and not p.is_symlink())
    print(f"Original game: {total / GB:.1f} GB, {len(saves)} files in its saves folder")
    if not saves and not yes("No saves were found in this copy. Store it anyway?"):
        stop("nothing was changed.")
    if shutil.disk_usage(drive).free < total:
        stop(f"{drive} doesn't have {total / GB:.1f} GB free.")

    final = drive / time.strftime("bridge-commander-original-%Y%m%d-%H%M%S.tar.gz")
    partial = final.with_name(final.name + ".partial")
    print(f"Packing it into {final}\nThis can take several minutes...", flush=True)
    try:
        # Hard links are stored as separate files, so each entry can be checked by itself
        with open(partial, "wb") as f:
            with tarfile.open(fileobj=f, mode="w|gz", format=tarfile.PAX_FORMAT, compresslevel=1) as tar:
                for name, p in wanted.items():
                    tar.inodes.clear()
                    tar.add(p, arcname=name, recursive=False)
            f.flush()
            os.fsync(f.fileno())
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)   # so the check reads the drive
        print("Checking it against the original...", flush=True)
        bad = check(partial, wanted)
    except (OSError, tarfile.TarError) as e:
        partial.unlink(missing_ok=True)
        stop(f"couldn't store it: {e}\nIf the drive is formatted as FAT32, no file can be over 4 GB. "
             "Your game hasn't been changed.")
    if bad:
        partial.unlink(missing_ok=True)
        stop("the stored copy doesn't match, so it was removed. Your game hasn't been changed.\n  "
             + "\n  ".join(bad[:10]))
    partial.rename(final)
    shutil.copyfile(Path(__file__).resolve(), drive / "archive-original.py")
    os.sync()
    print(f"Every file matches. Stored {final.stat().st_size / GB:.1f} GB.")
    print(f'To bring it back later: python3 "{drive}/archive-original.py" --restore "{final}"')
    if not yes("\nDelete the original game from the Pi now? Remastered stays."):
        print("Kept. The game is now on both the Pi and the drive.")
        return
    shutil.rmtree(HOME / GAME)
    for name in DELETED[1:]:
        (HOME / name).unlink(missing_ok=True)
    print("DONE. The original game is now only on the drive. Eject the drive before unplugging it.")


def yes(question):
    try:
        return input(f"{question} [y/n] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def restore(given):
    archive = Path(given).expanduser()
    if not archive.is_file():
        stop(f"{archive} doesn't exist.")
    if os.path.lexists(HOME / GAME):
        stop(f"~/{GAME} already exists. Nothing was changed.")
    temp = HOME / ".stbc-restore.partial"
    if temp.exists():
        shutil.rmtree(temp)
    temp.mkdir()
    print("Unpacking...", flush=True)
    try:
        with tarfile.open(archive, "r|gz") as tar:
            # Only the names this script stores. Wine's own links point outside its folder.
            tar.extractall(temp, filter=lambda m, _: m if any(
                m.name == i or m.name.startswith(i + "/") for i in ITEMS) and ".." not in m.name.split("/") else None)
    except (OSError, EOFError, tarfile.TarError) as e:
        shutil.rmtree(temp)
        stop(f"couldn't unpack it: {e}\nNothing was changed.")
    if not (temp / GAME).is_dir():
        shutil.rmtree(temp)
        stop("the game isn't in that file. Nothing was changed.")
    for item in ITEMS:
        if os.path.lexists(temp / item) and not os.path.lexists(HOME / item):
            (HOME / item).parent.mkdir(parents=True, exist_ok=True)
            (temp / item).rename(HOME / item)
    shutil.rmtree(temp)
    print("DONE. Start it from Menu > Games > Bridge Commander.")


def main():
    args = sys.argv[1:]
    if os.getuid() == 0 and not os.environ.get("STBC_TEST"):
        stop("run this without sudo.")
    if len(args) == 2 and args[0] == "--restore":
        return restore(args[1])
    if len(args) > 1 or (args and args[0].startswith("-")):
        sys.exit(__doc__)
    archive_game(args[0] if args else None)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. If it was still packing, delete the .partial file on the drive.")
