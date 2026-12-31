#!/usr/bin/env python3
"""Stop Bridge Commander: Remastered copying the picture back in space scenes.

Usage: python3 skip-wait-battle.py          switch it off
       python3 skip-wait-battle.py --undo   switch it back on

Goes with skip-wait.py, which removed the same step from the bridge and setup screens.
Before drawing a space scene the game locks its picture, only to wait for the
graphics card, and unlocks it without using it. Under Wine that copies the whole
picture from the graphics chip to memory. The game already has a path without
this step. This makes it always take that path, by changing one jump (two bytes)
in the Remastered copy's stbc.exe. The original game is not touched. It changes
nothing unless the code around the jump looks as expected.
"""
import os, re, shutil, struct, sys
from pathlib import Path

PREFIX = Path.home() / ".wine-stbc-remastered" / "drive_c"
START, END = 0x411800, 0x411A00            # part of SetClass::Render
RENDERER = b"\x88\x01\0\0"               # the camera's renderer, tested by the second jump
LOCK, UNLOCK = re.compile(rb"\xff[\x50-\x57]\x64"), re.compile(rb"\xff[\x90-\x97]\x80\0\0\0")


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


def offset(data, address):
    """Place in the file of a memory address."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        stop("stbc.exe has an unexpected layout.")
    count, opt = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    rva = address - struct.unpack_from("<I", data, pe + 24 + 28)[0]
    for i in range(count):
        size, va, raw_size, raw = struct.unpack_from("<4I", data, pe + 24 + opt + 40 * i + 8)
        if va <= rva < va + min(size, raw_size):
            return raw + rva - va
    stop("stbc.exe has an unexpected layout.")


def find_jump(code):
    """Return (position, already changed) of the jump that skips the lock, or None."""
    found = []
    for ref in re.finditer(re.escape(RENDERER), code):
        # The game skips the lock with two jumps to one place, either side of this
        for m in re.finditer(rb"(?s)(?=(\x0f\x85|\x90\xe9)(.{4}))", code[max(0, ref.start() - 28):ref.start()]):
            at = max(0, ref.start() - 28) + m.start()
            target = at + 6 + struct.unpack("<i", m[2])[0]
            for n in re.finditer(rb"(?s)(?=\x0f\x84(.{4}))", code[ref.end():ref.end() + 22]):
                second = ref.end() + n.start()
                if second + 6 + struct.unpack("<i", n[1])[0] != target or not second < target <= len(code):
                    continue
                skipped = code[second + 6:target]
                if len(LOCK.findall(skipped)) == 1 and len(UNLOCK.findall(skipped)) == 1:
                    found.append((at, m[1] == b"\x90\xe9"))
    return found[0] if len(found) == 1 else None


def main():
    args = sys.argv[1:]
    if args not in ([], ["--undo"]):
        stop("unknown option. Use --undo or nothing.")
    if game_running():
        stop("the game is running. Close it first.")
    found = [Path(d) / f for d, _, fs in os.walk(PREFIX) for f in fs if f.lower() == "stbc.exe"]
    if len(found) != 1:
        stop(f"expected one stbc.exe in {PREFIX}, found {len(found)}.")
    exe = found[0]
    data = bytearray(exe.read_bytes())
    start = offset(data, START)
    code = bytes(data[start:start + END - START])
    jump = find_jump(code)
    if jump is None:
        stop("this part of stbc.exe isn't as expected, so it may be a different version.")
    at, changed = jump
    backup = exe.with_name(exe.name + ".before-skip-wait2")
    if args:
        if not changed:
            print("Nothing to undo: stbc.exe still has the original code.")
            return
    elif changed:
        print("Already done. Nothing needed changing.")
        return
    else:
        shutil.copy2(exe, backup)
    data[start + at:start + at + 2] = b"\x0f\x85" if args else b"\x90\xe9"
    new = exe.with_name(exe.name + ".new")
    new.write_bytes(data)
    shutil.copymode(exe, new)
    os.replace(new, exe)
    if args:
        print("Undone. This step is back on.")
        return
    print(f"Done (changed 2 bytes at {START + at:#x}). Undo with --undo.")


main()
