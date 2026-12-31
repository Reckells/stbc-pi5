#!/usr/bin/env python3
"""Keep the faster drawing on whenever Bridge Commander: Remastered starts.

Usage: python3 fast-buffers.py            turn it on
       python3 fast-buffers.py --check    did the last run use it?
       python3 fast-buffers.py --undo     turn it off again

Wine 11.4 hides a graphics feature (GL_ARB_buffer_storage) from 32-bit games, which
makes the game wait many times a frame. This saves a copy of one Wine file with that
removed in ~/.local/share/stbc-remastered, and adds a few lines to
~/bin/stbc-remastered-launch.sh so that only the Remastered copy sees it. Wine itself,
the game files and the original game are not changed. If Wine is ever updated, the
launcher notices and starts the game the normal way.
"""
import hashlib, os, re, shutil, subprocess, sys
from pathlib import Path

HOME = Path.home()
LAUNCHER = HOME / "bin/stbc-remastered-launch.sh"
COPY = HOME / ".local/share/stbc-remastered/opengl32.so"
TARGET = Path("/opt/wine-11.4/lib/wine/x86_64-unix/opengl32.so")
SHA = "768b9ed6894a13feba6a45db4fcf801f2b929244635a3115ba788d5944d9fe65"
OFFSET, OLD, NEW = 0xE1680, b"GL_ARB_buffer_storage\0", b"GL_ARB_buffer_storagX\0"
START, END = "# >>> faster drawing (fast-buffers.py --undo removes this)", "# <<< faster drawing"
LAST = 'exec bash "$HOME/bin/stbc-launch.sh"\n'
BLOCK = re.compile(re.escape(START) + r"\n.*?" + re.escape(END) + r"\n", re.S)


def block(copy_sha):
    return f"""{START}
fast="$HOME/.local/share/stbc-remastered/opengl32.so"
wine_file="{TARGET}"
if printf '%s  %s\\n' {SHA} "$wine_file" {copy_sha} "$fast" | sha256sum -c --status 2>/dev/null \\
        && unshare --user --map-root-user --mount sh -c \\
            'mount --bind "$1" "$2" && exec unshare --map-user=1 true' sh "$fast" "$wine_file" 2>/dev/null; then
    exec unshare --user --map-root-user --mount sh -c \\
        'mount --bind "$1" "$2" && exec unshare --map-user="$3" --map-group="$4" bash "$5"' \\
        sh "$fast" "$wine_file" "$(id -u)" "$(id -g)" "$HOME/bin/stbc-launch.sh"
fi
{END}
"""


def stop(message):
    sys.exit(f"Stopped: {message} Nothing was changed.")


def save(text):
    new = LAUNCHER.with_name(LAUNCHER.name + ".new")
    new.write_text(text)
    shutil.copymode(LAUNCHER, new)
    new.replace(LAUNCHER)


def check():
    try:
        log = (HOME / "stbc-log.txt").read_bytes()
    except OSError:
        sys.exit("There is no log of a run yet.")
    if b".wine-stbc-remastered" not in log:
        sys.exit("The last run was the original game. Play Remastered first, then check again.")
    if b"fixme:d3d" not in log and b"fixme:opengl" not in log:
        sys.exit("Can't tell from the last run. Start Remastered, get to the main menu, quit and check again.")
    print("Faster drawing was OFF in the last run." if b"Disabling GL_ARB_buffer_storage" in log
          else "Faster drawing was ON in the last run.")


def main():
    args = sys.argv[1:]
    if args not in ([], ["--undo"], ["--check"]):
        sys.exit(__doc__)
    if os.getuid() == 0:
        stop("run this without sudo.")
    if args == ["--check"]:
        return check()
    if not LAUNCHER.is_file():
        stop(f"{LAUNCHER} is missing.")
    text = LAUNCHER.read_text()
    plain = BLOCK.sub("", text)
    if args:
        if plain != text:
            save(plain)
        if COPY.exists():
            COPY.unlink()
        print("Faster drawing is off. Remastered starts the normal way again.")
        return
    if START in plain or plain.count(LAST) != 1:
        stop(f"{LAUNCHER} isn't the version expected.")
    if not TARGET.is_file():
        stop(f"{TARGET} is missing.")
    data = TARGET.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA or data[OFFSET:OFFSET + len(OLD)] != OLD:
        stop("your Wine file isn't the version this was made for.")
    data = data[:OFFSET] + NEW + data[OFFSET + len(OLD):]
    COPY.parent.mkdir(parents=True, exist_ok=True)
    COPY.write_bytes(data)
    COPY.chmod(0o755)
    save(plain.replace(LAST, block(hashlib.sha256(data).hexdigest()) + LAST))
    if subprocess.run(["bash", "-n", str(LAUNCHER)]).returncode:
        save(text)
        sys.exit("Stopped: the new launcher has a mistake in it, so the old one was put back.")
    print("Faster drawing is on for Remastered. Start it from the menu as usual.")


main()
