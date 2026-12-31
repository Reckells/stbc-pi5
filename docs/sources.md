# Sources

The people and projects behind the fixes used here. Pages were checked on 24 December 2026 unless noted.

## Sound cutting out: `PULSE_LATENCY_MSEC=60`

- [Fix crackling audio in some games in WINE](https://blog.psy-q.ch/blog/2017/04/07/fix-crackling-audio-in-some-games-in-wine/), Psy-Q, 7 April 2017.
- [Comment 60 on Wine bug 28282, "Sound constantly crackling in lot of games"](https://www.winehq.org/pipermail/wine-bugs/2016-August/448707.html), John, 15 August 2016.

## Small logos and cutscenes: `EmulateModeset`

- [Wine source code, `sysparams.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/win32u/sysparams.c), the Wine developers. This is where Wine reads the setting, including the per-game version used here.

## Cursor rubber-banding: `GrabPointer`

- [Wine source code, `sysparams.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/win32u/sysparams.c) and [`input.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/win32u/input.c), the Wine developers. These are where Wine reads the setting and skips capturing the mouse. Checked on 30 December 2026.
- [Wine bug 27267, "Star Trek Bridge Commander: Mouse is erratic since wine 1.3.20"](https://www.winehq.org/pipermail/wine-bugs/2011-May/277872.html), May 2011. An earlier report of mouse trouble in the same game, though not necessarily the same fault. Checked on 30 December 2026.

## Filling the screen: switching the display to 1280x1024

- [BridgeLaunch](https://github.com/SophiaDetavex/BridgeLaunch), SophiaDetavex. A Windows script for Bridge Commander that changes the desktop resolution, runs the game, then changes it back.
- [Restoring the desktop resolution after a game closes](https://www.linuxquestions.org/questions/linux-games-33/i-would-like-my-desktop-resolution-to-revert-back-after-closing-game-from-script-4175677439/), Krackerjak1, June 2020. The same idea on Linux with Wine, for RollerCoaster Tycoon.

## 4K page size kernel

- [Box86 issue 912](https://github.com/ptitSeb/box86/issues/912), where Box64's author ptitSeb wrote in December 2023 that Wine would not work with 16K pages.
- [Changing to a 4k Page Size on the Raspberry Pi](https://pimylifeup.com/raspberry-pi-page-size/), Emmet at Pi My Life Up, 25 August 2024.

## Faster NVMe: `dtparam=pciex1_gen=3`

- [Raspberry Pi documentation on PCIe](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/computers/raspberry-pi/pcie.adoc), which gives the warning that the Pi 5 isn't certified for Gen 3.0 speeds.
- [Forcing PCI Express Gen 3.0 speeds on the Pi 5](https://www.jeffgeerling.com/blog/2023/forcing-pci-express-gen-30-speeds-on-pi-5/), Jeff Geerling, 11 October 2023.

## Remastered mod

- [Bridge Commander: Remastered](https://www.gamefront.com/games/bridge-commander/file/bridge-commander-remastered), VonFrank. The mod itself, with the author's installation advice and known issues. Checked on 30 December 2026.
- [Wine source code, `wined3d_main.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/wined3d/wined3d_main.c), the Wine developers. This is where Wine reads the `VideoMemorySize` setting used for the stutter fix. Checked on 30 December 2026.
- [Wine source code, `unix_wgl.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/opengl32/unix_wgl.c), the Wine developers. This is where Wine turns off `GL_ARB_buffer_storage` for 32-bit games. Checked on 31 December 2026.
- [STBC-Reverse-Engineering](https://github.com/SandboxServers/STBC-Reverse-Engineering), SandboxServers. Its copy of the original game's scripts showed that manual speed changes cancel tactical orders.
- [stbc-decomp](https://github.com/Belorisa/stbc-decomp), Belorisa. A reconstruction of the game's code, used to study how the game plays videos and draws each frame.

## Crash and exit code research

- [stbc-decomp](https://github.com/Belorisa/stbc-decomp), Belorisa. A reconstruction of the game's code from the same `stbc.exe`, with a list of the original game's bugs. Checked on 29 December 2026.
- [STBC-Reverse-Engineering](https://github.com/SandboxServers/STBC-Reverse-Engineering), SandboxServers. A separate decompilation, used to cross-check the findings. Checked on 29 December 2026.
