# Star Trek: Bridge Commander on a Raspberry Pi 5

The full single-player campaign of *Star Trek: Bridge Commander* (2002, GOG release), played from start to finish on a Raspberry Pi 5 using Box64 and Wine.

This repository holds the setup steps, a one-click launcher and the problems found along the way. It contains no game files, so you need your own copy of the game.

![A battle in Bridge Commander running on the Pi 5 at 1280x1024](images/battle.png)

## Tested setup

| Part | Used here |
| --- | --- |
| Board | Raspberry Pi 5, 8 GB |
| Storage | 1 TB Kingston NVMe drive (SNV2S1000G) |
| System | Raspberry Pi OS 64-bit (Trixie), labwc desktop on Wayland |
| Kernel | 6.18, 4K page size (`kernel8.img`) |
| Graphics driver | Mesa 26.2.7 |
| Box64 | 0.4.5 |
| Wine | 11.4 |
| Game | GOG offline installer, unmodded for the campaign |
| Input | Keyboard and mouse |

Versions were recorded on 2 December 2026. The campaign was finished on 24 December 2026.

## Quick setup: Remastered only

This sets up the [Remastered mod](docs/remastered.md) with every fix on this page and in its guide, as the only copy of the game. Open a terminal on the Pi's desktop and run:

```bash
git clone https://github.com/Reckells/stbc-pi5 ~/stbc-pi5
python3 ~/stbc-pi5/install.py
```

It uses the GOG offline installer and the mod's zip from your `Downloads` folder. If one is missing, it opens the page to get it from, waits for the download to finish and carries on. It can't download them without you, because GOG needs your sign-in. After that it works by itself:

- installs Box64 and Wine through Pi-Apps if they're missing, after asking. If the Pi needs the 4K page size kernel, it sets that first, offers to reboot, and carries on when you run the same command again. If Pi-Apps has moved on from the tested Wine 11.4, it says so and asks first.
- installs the game and the mod in `~/.wine-stbc-remastered`
- applies the video, cursor, stutter, zoom key, widescreen and speed fixes
- sets the graphics to HIGH and makes the mouse wheel zoom
- adds **Bridge Commander Remastered** to **Menu > Games**

`python3 ~/stbc-pi5/install.py --help` lists the options, such as `--1280x1024` and `--wheel-speed`. With `--start-over` it builds a new copy and moves the old one aside.

**What has been tested:** on 31 December 2026 the games, Wine and Box64 were removed from this Pi with `uninstall.py` and set up again with this script, and the game worked. In the copy the script had built just before that, the game opened at 1920x1080 with the graphics on HIGH, the mouse wheel zoomed without cancelling the Destroy order, and a battle with eight ships felt smooth. Two parts aren't proven yet:

- **The Wine download.** Box64 installed through the script, but the connection was too slow for Wine's 454 MB download, so Wine was put back from a saved copy. If the download stops partway, run the script again. Pi-Apps starts that download from the beginning.
- **The kernel step.** It has only been tested with stand-ins.

To remove it all again, run `python3 ~/stbc-pi5/uninstall.py`. It shows what it found and asks before removing the game, Wine and Box64, and the kernel setting. It keeps your `Downloads` folder and an original game in `~/.wine-stbc`.

To set up the original game, or to do each step yourself, use the steps below.

## Setup

### 1. Install Box64 and Wine

Install [Pi-Apps](https://github.com/Botspot/pi-apps):

```bash
wget -qO- https://raw.githubusercontent.com/Botspot/pi-apps/master/install | bash
```

Open Pi-Apps, go to **Tools > Emulation**, and install **Box64** and then **Wine (x64)**. When it offers to switch to the 4K page size kernel, accept, then reboot.

Check the result:

```bash
getconf PAGESIZE    # should print 4096
box64 --version
wine --version
```

### 2. Install the game

Bridge Commander gets its own Wine folder, so its settings can't affect other games. Download the GOG offline installer to `~/Downloads`, then run:

```bash
WINEPREFIX=~/.wine-stbc wineboot
WINEPREFIX=~/.wine-stbc wine ~/Downloads/setup_*.exe
```

If you have other GOG installers in that folder, type the full file name instead of `setup_*.exe`. Keep the default install path, skip any DirectX extras, and choose **Exit** instead of **Launch** at the end.

### 3. Install the launcher

Download this repository:

```bash
git clone https://github.com/Reckells/stbc-pi5 ~/stbc-pi5
```

Then run these from its folder:

```bash
cd ~/stbc-pi5
mkdir -p ~/bin ~/.local/share/applications
install -m 755 launcher/stbc-launch.sh ~/bin/
sed "s|@HOME@|$HOME|" launcher/stbc.desktop.in > ~/.local/share/applications/stbc.desktop
```

**Bridge Commander** then appears under **Menu > Games**. If it doesn't, log out and back in.

### 4. Make the videos fill the screen

The game plays its logos and cutscenes at 640x480, and the Pi's desktop leaves that picture in the top-left corner. This setting makes Wine enlarge it. Close the game and run it once:

```bash
WINEPREFIX=~/.wine-stbc wine reg add 'HKCU\Software\Wine\AppDefaults\stbc.exe\X11 Driver' /v EmulateModeset /d Y /f
```

| Before | After |
| --- | --- |
| ![Startup logo in the top-left corner](images/startup-before.png) | ![Startup logo filling the width of the screen](images/startup-after.png) |

Thin black bars above and below the videos are normal, because the videos are 4:3 and the screen mode is 5:4.

To undo it:

```bash
WINEPREFIX=~/.wine-stbc wine reg delete 'HKCU\Software\Wine\AppDefaults\stbc.exe\X11 Driver' /v EmulateModeset /f
```

### 5. Stop the cursor rubber-banding

With Wine 11.4, the in-game cursor can keep jumping backwards as you move the mouse. It starts at the first click, when Wine captures the mouse for the full-screen game. This setting stops Wine capturing it. Close the game and run it once:

```bash
WINEPREFIX=~/.wine-stbc wine reg add 'HKCU\Software\Wine\AppDefaults\stbc.exe\X11 Driver' /v GrabPointer /d N /f
```

It only affects Bridge Commander. There is one [minor cosmetic issue](docs/known-issues.md#wrong-cursor-picture-during-alttab) with the cursor picture during Alt+Tab. If the mouse misbehaves, undo the setting:

```bash
WINEPREFIX=~/.wine-stbc wine reg delete 'HKCU\Software\Wine\AppDefaults\stbc.exe\X11 Driver' /v GrabPointer /f
```

### 6. Set the in-game graphics

In the game, open **Configure** and set the resolution to **1280x1024** and **Color depth** to **HIGH**. 1280x1024 is the highest resolution used here. Widescreen hasn't been tried with the original game, but it works with the [Remastered mod](docs/remastered.md#optional-widescreen-at-1920x1080).

## What the launcher does

[`stbc-launch.sh`](launcher/stbc-launch.sh):

- switches the display to 1280x1024 so the game fills the screen, then restores the previous resolution, even after a crash
- sets `PULSE_LATENCY_MSEC=60` for the game, to stop the sound cutting out
- finds the display and `stbc.exe` by itself
- saves a log of each run in `~/stbc-logs/`, keeping the newest 10
- refuses to start a second copy

## If something goes wrong

- **The screen stays black after Alt+Tab.** Check that you've done [step 4](#4-make-the-videos-fill-the-screen). With that setting on, the picture came back every time in testing. If it doesn't, close the game with `WINEPREFIX=~/.wine-stbc wineserver -k`. Save before switching away during a mission, just in case.
- **The sound still cuts out.** Change `60` to `90` in `~/bin/stbc-launch.sh`.
- **The desktop is stuck at 1280x1024.** Run `wlr-randr` to see your display's name, then `wlr-randr --output HDMI-A-2 --mode 1920x1080` with your own name and resolution.
- **The game crashes.** The newest log is always at `~/stbc-log.txt`. See [known issues](docs/known-issues.md) for which messages are harmless.

[`scripts/pi5-sysinfo.sh`](scripts/pi5-sysinfo.sh) writes a report on the Pi's hardware, drivers, Box64 and Wine to your home folder. It changes nothing and doesn't need `sudo`. **Read the report before posting it anywhere:** it includes your username, hostname, IP address and Wi-Fi name.

## Optional: the Remastered mod

The Bridge Commander: Remastered mod also runs on the Pi 5, as a second copy that leaves your original game alone. The [Remastered guide](docs/remastered.md) has a setup script, fixes for heavy stutter and for zooming cancelling the Destroy order, and scripts for widescreen at 1920x1080 and faster battles.

## Optional: move the original game to a USB drive

If you only play Remastered, this packs the original game and its saves into one file on a USB drive, next to whatever is already there:

```bash
python3 ~/stbc-pi5/archive-original.py
```

It checks every stored file against the original, then asks before deleting the game from the Pi. It also prints the command that brings it back. Remastered doesn't need the original game once it's set up. Storing the game worked on this Pi with an exFAT drive. Bringing it back has only been tested with stand-in files.

## Optional: faster NVMe

The Pi 5 runs NVMe drives at PCIe Gen 2 by default. Adding this line under `[all]` at the end of `/boot/firmware/config.txt` and rebooting switches to Gen 3:

```ini
dtparam=pciex1_gen=3
```

It worked on this Pi, but the Pi 5 isn't certified for Gen 3 speeds. If the Pi won't boot or shows disk errors, remove the line. The game doesn't need it.

## Credits

[Box64](https://github.com/ptitSeb/box64), [Wine](https://www.winehq.org/) and [Pi-Apps](https://github.com/Botspot/pi-apps) do the heavy lifting. [Sources](docs/sources.md) credits the people behind the fixes used here.

This is an unofficial fan project. Star Trek and Bridge Commander belong to their respective owners, and the screenshots are shown only to document the setup.

## License

The launcher, scripts and write-up are available under the [MIT License](LICENSE). It doesn't cover Bridge Commander, the Remastered mod, the Star Trek name and trademarks, or the screenshots of the game.
