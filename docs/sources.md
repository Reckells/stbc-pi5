# Sources

People and projects that shared the fixes used here. Most of these pages were found after the setup was already working, so each entry says whether we worked from it or it describes the same fix independently. All were checked on 24 December 2026.

No public write-up of Bridge Commander running on a Raspberry Pi turned up in the search.

## Sound cutting out: `PULSE_LATENCY_MSEC=60`

We already knew this setting from earlier use, and didn't note where it first came from. These people shared the same fix, with the same value:

- [Fix crackling audio in some games in WINE](https://blog.psy-q.ch/blog/2017/04/07/fix-crackling-audio-in-some-games-in-wine/), Psy-Q, 7 April 2017.
- [Comment 60 on Wine bug 28282, "Sound constantly crackling in lot of games"](https://www.winehq.org/pipermail/wine-bugs/2016-August/448707.html), John, 15 August 2016.

## Small logos and cutscenes: `EmulateModeset`

We worked this one out by recreating the problem with the same Wine version and testing Wine's own setting. No earlier post applying it to Bridge Commander turned up.

- [Wine source code, `sysparams.c`](https://github.com/wine-mirror/wine/blob/wine-11.4/dlls/win32u/sysparams.c), the Wine developers. This is where Wine reads the setting, including the per-game version used here.

## Filling the screen: switching the display to 1280x1024

Our launcher was written from scratch. These people solved the same problem in the same way:

- [BridgeLaunch](https://github.com/SophiaDetavex/BridgeLaunch), SophiaDetavex. A Windows script for Bridge Commander itself. It changes the desktop resolution, runs the game, then changes it back.
- [Restoring the desktop resolution after a game closes](https://www.linuxquestions.org/questions/linux-games-33/i-would-like-my-desktop-resolution-to-revert-back-after-closing-game-from-script-4175677439/), Krackerjak1, June 2020. The same idea on Linux with Wine, for RollerCoaster Tycoon.

## 4K page size kernel

We switched because the Pi-Apps installer recommended it. These pages explain why:

- [Box86 issue 912](https://github.com/ptitSeb/box86/issues/912), where Box64's author ptitSeb wrote in December 2023 that Wine would not work with 16K pages. Newer versions may differ, and we didn't test the game on the 16K kernel.
- [Changing to a 4k Page Size on the Raspberry Pi](https://pimylifeup.com/raspberry-pi-page-size/), Emmet at Pi My Life Up, 25 August 2024.

## Faster NVMe: `dtparam=pciex1_gen=3`

- [Raspberry Pi documentation on PCIe](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/computers/raspberry-pi/pcie.adoc), which gives the warning that the Pi 5 isn't certified for Gen 3.0 speeds.
- [Forcing PCI Express Gen 3.0 speeds on the Pi 5](https://www.jeffgeerling.com/blog/2023/forcing-pci-express-gen-30-speeds-on-pi-5/), Jeff Geerling, 11 October 2023.
