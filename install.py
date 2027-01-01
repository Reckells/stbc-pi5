#!/usr/bin/env python3
"""Set up Bridge Commander: Remastered on a Raspberry Pi 5, from nothing to ready to play.

Usage: python3 install.py [options]

  --game FILE       the GOG installer, if it isn't found in your Downloads folder
  --mod FILE        the Remastered zip, if it isn't found in your Downloads folder
  --1280x1024       don't use widescreen
  --wheel-speed     leave the mouse wheel changing speed (it zooms otherwise)
  --start-over      move an existing Remastered copy aside and build a new one

The game and the mod can't be downloaded without you: GOG needs your sign-in, and the mod
comes from its own download page. If a file isn't in your Downloads folder yet, this opens the
right page, waits for the download to finish and carries on by itself.

It makes one copy of the game, in ~/.wine-stbc-remastered. If you already have the
original game in ~/.wine-stbc, it isn't used or changed.
"""
import argparse, importlib.util, os, re, shutil, subprocess, sys, threading, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
_spec = importlib.util.spec_from_file_location("setup_remastered", HERE / "remastered/setup-remastered.py")
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

DST, TMP = mod.DST, HOME / ".wine-stbc-remastered.partial"
GAME = Path("drive_c/GOG Games/Star Trek Bridge Commander")
WIN_DIR = r"C:\GOG Games\Star Trek Bridge Commander"
GOG_PAGE = "https://www.gog.com/account"
MOD_PAGE = "https://www.gamefront.com/games/bridge-commander/file/bridge-commander-remastered"
PI_APPS = "https://raw.githubusercontent.com/Botspot/pi-apps/master/install"
GB = 1024 ** 3
APP = r"HKCU\Software\Wine\AppDefaults\stbc.exe"
WINE_SETTINGS = (                                     # what each one is for is in the README
    (APP + r"\X11 Driver", "EmulateModeset", "Y"),    # videos fill the screen
    (APP + r"\X11 Driver", "GrabPointer", "N"),       # no cursor rubber-banding
    (APP + r"\Direct3D", "VideoMemorySize", "1024"),  # no heavy stutter
)
# Everything on HIGH, in the game's own settings file
HIGH = {
    b"General Options": {b"Enhanced Glows": b"|1", b"Specular Maps": b"|1", b"Motion Blur": b"|1",
                         b"Glow Maps": b"|1", b"Space Dust": b"|1", b"Game Path": b"=" + WIN_DIR.encode()},
    b"Graphics Options": {b"Texture Detail": b"|2", b"Number of Lights": b"|8", b"MipMaps": b"|1",
                          b"LOD Skip": b"|0", b"Visible Damage": b"|3", b"Effect Detail": b"|3",
                          b"Display Depth": b"|32", b"Display Width": b"|1280", b"Display Height": b"|1024",
                          b"Fullscreen Mode": b"|1"},
}


def stop(msg):
    sys.exit(f"\nSTOPPED: {msg}")


def step(msg):
    print(f"\n== {msg}", flush=True)


def yes(question):
    try:
        return input(f"{question} [y/n] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def output(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout
    except OSError:
        return ""


# --- Wine and Box64 ---------------------------------------------------------

CONFIG = Path("/boot/firmware/config.txt")
KERNEL = "kernel=kernel8.img"
MANAGE = HOME / "pi-apps/manage"
WINE_RECIPE = HOME / "pi-apps/apps/Wine (x64)/install-64"
TESTED_WINE = "11.4"


def write_config(text):
    """Replace the Pi's config.txt, keeping a copy of the one before. Return True if it worked."""
    new = HOME / ".stbc-config.new"
    new.write_text(text)
    backup = CONFIG.with_name("config.txt.before-stbc")
    ok = (subprocess.run(["sudo", "cp", str(CONFIG), str(backup)]).returncode == 0
          and subprocess.run(["sudo", "cp", str(new), str(CONFIG)]).returncode == 0
          and CONFIG.read_text() == text)
    new.unlink()
    subprocess.run(["sync"])
    return ok


def reboot(after):
    print(after)
    if yes("Reboot now? Save anything you have open first."):
        subprocess.run(["sudo", "reboot"])
    sys.exit()


def missing_programs():
    return [c for c in ("box64", "wine", "wineserver", "wineboot") if not shutil.which(c)]


def check_system():
    """Install Box64 and Wine through Pi-Apps if they're missing."""
    if os.sysconf("SC_PAGESIZE") != 4096:
        again = "After the reboot, run the same command again to carry on."
        if not CONFIG.is_file():
            stop("Wine needs the 4K page size kernel. See step 1 of the README.")
        text = CONFIG.read_text()
        if KERNEL in text.splitlines():
            reboot(f"The 4K page size kernel is set, but it only starts after a reboot. {again}")
        if not yes(f"Wine needs the Pi's other kernel, the one with 4K page size.\nAdd '{KERNEL}' to {CONFIG}?"):
            stop("nothing was changed.")
        if not write_config(text.rstrip("\n") + f"\n\n[pi5]\n{KERNEL}\n"):
            stop(f"couldn't change {CONFIG}. The old one is saved next to it as config.txt.before-stbc.")
        reboot(f"The kernel is set. {again}")
    missing = missing_programs()
    if not missing:
        return
    print("Missing: " + ", ".join(missing))
    if not yes("Install Box64 and Wine with Pi-Apps now? It downloads about 600 MB and asks for your password."):
        stop("Box64 and Wine are needed. See step 1 of the README.")
    if subprocess.run(["sudo", "-v"]).returncode:
        stop("your password is needed to install them.")
    done = threading.Event()

    def keep_password():
        while not done.wait(60):
            subprocess.run(["sudo", "-n", "-v"], stderr=subprocess.DEVNULL)

    threading.Thread(target=keep_password, daemon=True).start()
    try:
        install_programs(missing)
    finally:
        done.set()


def install_programs(missing):
    if not MANAGE.is_file():
        step("Installing Pi-Apps")
        script = output("wget", "-qO-", PI_APPS)
        if not script.startswith("#!"):
            stop("couldn't download Pi-Apps. Is the Pi online?")
        subprocess.run(["bash", "-c", script, "bash"], cwd=HOME)
        if not MANAGE.is_file():
            stop("Pi-Apps didn't install. Look at its messages above, then run this again.")
    found = re.search(r"(?m)^version=(\S+)", WINE_RECIPE.read_text()) if WINE_RECIPE.is_file() else None
    if "wine" in missing and (not found or found[1] != TESTED_WINE):
        print(f"\nPi-Apps now offers Wine {found[1] if found else '(version unknown)'}, but this was tested with "
              f"{TESTED_WINE}.\nThe game may still work, but the fix that speeds up battles most won't.")
        if not yes("Carry on with this version?"):
            stop("Wine wasn't installed.")
    for app, needed in (("Box64", "box64"), ("Wine (x64)", "wine")):
        # Wine's own entry can bring in Box64, so look again before each one
        if needed not in missing_programs() and not (needed == "wine" and missing_programs()):
            continue
        step(f"Installing {app}. This can take a while.")
        if subprocess.run([str(MANAGE), "install", app], cwd=HOME).returncode:
            stop(f"Pi-Apps couldn't install {app}. Look at its messages above, then run this again.")
    if missing_programs():
        stop(f"Pi-Apps finished, but these are still missing: {', '.join(missing_programs())}.")
    print("Installed " + output("box64", "--version").strip().splitlines()[-1]
          + " and " + output("wine", "--version").strip().splitlines()[-1])


# --- the two downloads ------------------------------------------------------

def downloads_folder():
    d = output("xdg-user-dir", "DOWNLOAD").strip()
    return Path(d) if d and Path(d) != HOME and Path(d).is_dir() else HOME / "Downloads"


def is_game(p):
    n = p.name.lower()
    return n.startswith("setup_") and n.endswith(".exe") and "bridge" in n


def is_mod(p):
    return p.suffix.lower() == ".zip" and "remaster" in p.name.lower()


def size(p):
    try:
        return p.stat().st_size if p.is_file() else 0
    except OSError:
        return 0


def state(p, sizes):
    """Return "ready", "growing" (or not looked at twice yet) or "broken" for a file."""
    before, sizes[p] = sizes.get(p), size(p)
    if before != sizes[p]:
        return "growing"
    if p.suffix.lower() == ".zip":
        good = zipfile.is_zipfile(p)
    else:
        with open(p, "rb") as f:
            good = f.read(2) == b"MZ"
    return "ready" if good else "broken"


def get_files(game, zipped):
    """Return the two files, opening the download pages and waiting for whichever is missing."""
    folder = downloads_folder()
    wanted = [["the game", game, is_game, GOG_PAGE, "--game",
               "Sign in, open Bridge Commander, and download the Windows offline installer, not Galaxy."],
              ["the mod", zipped, is_mod, MOD_PAGE, "--mod", "Click Download and leave the file zipped."]]
    sizes, told = {}, set()
    for w in wanted:
        if w[1]:
            w[1] = Path(w[1]).expanduser().resolve()
            if not w[1].is_file():
                stop(f"{w[1]} doesn't exist.")
    while True:
        news = False
        for w in wanted:
            title, found, test, page, option, how = w
            if found:
                continue
            files = sorted(p for p in folder.glob("*") if test(p) and size(p)) if folder.is_dir() else []
            if len(files) > 1:
                stop(f"there are several files for {title}. Run this again with one of them:\n"
                     + "\n".join(f'  {option} "{p}"' for p in files))
            if files:
                now = state(files[0], sizes)
                if now == "ready":
                    w[1] = files[0]
                    print(f"Found {title}: {files[0].name}", flush=True)
                elif now == "broken" and files[0] not in told:
                    told.add(files[0])
                    print(f"{files[0].name} isn't complete. If it isn't still downloading, delete it and "
                          f"download it again from {page}", flush=True)
            elif title not in told:
                told.add(title)
                news = True
                print(f"\nDownload {title} from {page}\n  {how}", flush=True)
                if shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", page], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
        if all(w[1] for w in wanted):
            return wanted[0][1], wanted[1][1]
        if news:
            print(f"\nWaiting for the download to arrive in {folder}. You can leave this running.\n"
                  "Press Ctrl+C to stop. Running it again later carries on from here.", flush=True)
        time.sleep(3)


# --- building the game ------------------------------------------------------

def wine(prefix, *args, timeout=None, quiet=True):
    env = {**os.environ, "WINEPREFIX": str(prefix), "WINEDEBUG": "-all", "BOX64_NOBANNER": "1", "BOX64_LOG": "0"}
    out = subprocess.DEVNULL if quiet else None
    return subprocess.run(args, env=env, stdout=out, stderr=out, timeout=timeout).returncode


def find_exe(prefix):
    found = [p for p in (prefix / "drive_c").rglob("*") if p.name.lower() == "stbc.exe"]
    return found[0] if len(found) == 1 else None


def install_game(setup):
    if wine(TMP, "wineboot", "-i"):
        stop("Wine couldn't make its folder for the game.")
    wine(TMP, "wineserver", "-w")
    flags = ("/SP-", "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={WIN_DIR}")
    wine(TMP, "wine", str(setup), *flags)
    wine(TMP, "wineserver", "-k")
    wine(TMP, "wineserver", "-w")
    if not find_exe(TMP):
        print("The installer wouldn't run by itself, so it's opening its normal window.\n"
              "Keep the suggested folder, skip any DirectX extras, and choose Exit at the end, not Launch.",
              flush=True)
        wine(TMP, "wine", str(setup))
        wine(TMP, "wineserver", "-k")
        wine(TMP, "wineserver", "-w")
    exe = find_exe(TMP)
    if not exe:
        stop("the game didn't install, because stbc.exe isn't there.")
    return exe


def set_options(data, wanted):
    """Change settings in options.cfg, adding any that are missing. Names can hold two-byte text."""
    lines = data.split(b"\r\n")
    for section, values in wanted.items():
        head = b"[" + section + b"]"
        if head not in lines:
            while lines and not lines[-1]:
                lines.pop()
            lines += [b"", head, b""] if lines else [head, b""]
        start = lines.index(head) + 1
        for key, value in values.items():
            end = next((i for i in range(start, len(lines)) if not lines[i] or lines[i].startswith(b"[")), len(lines))
            at = next((i for i in range(start, end) if re.match(re.escape(key) + rb"[|=-]", lines[i])), None)
            if at is None:
                lines.insert(end, key + value)
            else:
                lines[at] = key + value
    if lines[-1]:
        lines.append(b"")
    return b"\r\n".join(lines)


def install_launcher():
    """Install the shared launcher, keeping one that already works with the other scripts."""
    source, target = HERE / "launcher/stbc-launch.sh", mod.BASE_LAUNCHER
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        text = target.read_text()
        if 'WINEPREFIX="${WINEPREFIX:-' in text and re.search(r'(?m)^GAME_MODE="(1280x1024|\$\{GAME_MODE:-1280x1024\})"$', text):
            return
        shutil.copy2(target, target.with_name(target.name + ".before-install"))
    shutil.copyfile(source, target)
    target.chmod(0o755)


def build(setup, zipped, old):
    with zipfile.ZipFile(zipped) as zf:
        files = mod.plan(zf)
        need = sum(i.file_size for i, _ in files) + 5 * GB
        if shutil.disk_usage(HOME).free < need:
            stop(f"not enough free space, about {need / GB:.0f} GB is needed.")
        if TMP.exists():                              # left by a run that didn't finish
            wine(TMP, "wineserver", "-k")
            shutil.rmtree(TMP)
        step("Installing the game. A progress window should appear. Leave it alone and it closes by itself.")
        exe = install_game(setup)
        game = exe.parent

        step("Adding the mod")
        mod.add_mod(zf, files, game)
    mod.set_4gb_flag(exe)
    zoom = mod.fix_zoom_keys(game)
    cfg = mod.child(game, "options.cfg")
    if not cfg.is_file():
        stop("the game's settings file, options.cfg, is missing.")
    cfg.write_bytes(set_options(cfg.read_bytes(), HIGH))
    for key, name, value in WINE_SETTINGS:
        if wine(TMP, "wine", "reg", "add", key, "/v", name, "/d", value, "/f"):
            stop(f"Wine couldn't save its {name} setting.")
    wine(TMP, "wineserver", "-w")
    if old:                                           # only now that the new copy is ready
        DST.rename(old)
    TMP.rename(DST)
    install_launcher()
    mod.write_launcher()
    return zoom


def extras(wide, wheel):
    """Run the same scripts as in the guide. Each one is safe to run again. Return those that failed."""
    todo = [["widescreen.py"]] if wide else []
    todo += [["skip-wait.py"], ["skip-wait-battle.py"], ["fast-buffers.py"]]
    if wheel:
        todo.append(["fix-zoom-keys.py", "--wheel-zoom"])
    failed = []
    for name, *args in todo:
        print(f"\n{name}:", flush=True)
        if subprocess.run([sys.executable, str(HERE / "remastered" / name), *args]).returncode:
            failed.append(" ".join(["python3", f"remastered/{name}", *args]))
    return failed


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                usage=argparse.SUPPRESS)
    a.add_argument("--game", help=argparse.SUPPRESS)
    a.add_argument("--mod", help=argparse.SUPPRESS)
    a.add_argument("--1280x1024", dest="small", action="store_true", help=argparse.SUPPRESS)
    a.add_argument("--wheel-speed", action="store_true", help=argparse.SUPPRESS)
    a.add_argument("--start-over", action="store_true", help=argparse.SUPPRESS)
    args = a.parse_args()
    if os.getuid() == 0:
        stop("run this without sudo.")
    if not os.environ.get("DISPLAY"):
        stop("run this in a terminal on the Pi's own desktop, not over SSH.")
    if DST.exists() and not args.start_over:
        stop(f"Remastered is already set up in {DST}.\nTo build it again, add --start-over. "
             "That moves the old copy aside, saves included, and doesn't delete it.")

    step("Checking Box64 and Wine")
    check_system()
    step("Looking for the game and the mod")
    setup, zipped = get_files(args.game, args.mod)
    mod.check_version(zipped)
    modes = output("wlr-randr")
    wide = not args.small and bool(re.search(r"\b1920x1080\b", modes))
    if not args.small and not wide:
        print("No 1920x1080 screen was found, so the game will use 1280x1024.")
    old = None
    if DST.exists():
        try:
            wine(DST, "wineserver", "-w", timeout=20)
        except subprocess.TimeoutExpired:
            stop("the game still seems to be running. Close it and try again. Nothing was changed.")
        old = HOME / time.strftime("stbc-remastered-old-%Y%m%d-%H%M%S")
    zoom = build(setup, zipped, old)

    step("Applying the fixes")
    failed = extras(wide, not args.wheel_speed)
    print("\n" + "=" * 60)
    if not zoom:
        print("NOTE: the mod's zoom keys weren't as expected, so zooming may cancel orders.")
    if failed:
        print("The game is installed, but these didn't work. See their messages above, then try them again:\n  "
              + "\n  ".join(failed))
    else:
        print("DONE.")
    print("Start it from Menu > Games > Bridge Commander Remastered.")
    if old:
        print(f"Your old copy and its saves are in {old}. Delete it when you no longer need it.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped.")
